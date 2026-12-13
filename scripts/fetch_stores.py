#!/usr/bin/env python3
"""소상공인시장진흥공단 상가(상권)정보 API로 전국 음식점을 받아 시군구별 파일로 저장.

- 키: 환경변수 DATA_GO_KR_KEY (깃허브 Secrets에 저장)
- 결과: data/regions.json (시도→시군구→동 목록), data/s/<시군구코드>.json (가게 목록)
- 한 번에 MAX_CALLS 호출까지만 쓰고, 오래된 시도부터 차례로 갱신 (하루 호출 한도 대비)
"""
import csv, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timezone

BASE = "https://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong"
KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
MAX_CALLS = int(os.environ.get("MAX_CALLS", "900"))
STALE_DAYS = int(os.environ.get("STALE_DAYS", "30"))
ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
STATE = os.path.join(ROOT, "state.json")
# 시도 코드 (강원·전북은 특별자치도 전환으로 두 코드 모두 시도)
SIDO = [("11",), ("26",), ("27",), ("28",), ("29",), ("30",), ("31",), ("36",), ("41",),
        ("51", "42"), ("43",), ("44",), ("52", "45"), ("46",), ("47",), ("48",), ("50",)]
SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주",
         "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기", "강원특별자치도": "강원",
         "강원도": "강원", "충청북도": "충북", "충청남도": "충남", "전북특별자치도": "전북", "전라북도": "전북",
         "전라남도": "전남", "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주"}
calls = 0
T0 = time.time()
TIME_LIMIT = int(os.environ.get("TIME_LIMIT", "2400"))  # 40분 넘으면 멈추고 다음 실행에서 이어받기


class Budget(Exception):
    pass


def api(key, lcls, page):
    global calls
    if calls >= MAX_CALLS or time.time() - T0 > TIME_LIMIT:
        raise Budget()
    sk = KEY if "%" in KEY else urllib.parse.quote(KEY, safe="")
    q = urllib.parse.urlencode({"divId": "ctprvnCd", "key": key, "indsLclsCd": lcls,
                                "numOfRows": 1000, "pageNo": page, "type": "json"})
    url = f"{BASE}?serviceKey={sk}&{q}"
    for t in range(4):
        calls += 1
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                raw = r.read().decode("utf-8", "replace")
            if raw.lstrip().startswith("<"):
                # 키 오류·트래픽 초과는 XML로 옴
                m = re.search(r"<returnAuthMsg>(.*?)</returnAuthMsg>|<resultMsg>(.*?)</resultMsg>", raw)
                msg = (m.group(1) or m.group(2)) if m else raw[:200]
                if "LIMITED" in msg or "EXCEEDS" in msg:
                    raise Budget()
                if "NO_DATA" in msg or "데이터가 없" in msg:
                    return 0, []
                raise RuntimeError(msg)
            j = json.loads(raw)
            hd = j.get("header", {})
            if str(hd.get("resultCode", "00")) not in ("00", "0"):
                if str(hd.get("resultCode")) == "03":  # NODATA
                    return 0, []
                raise RuntimeError(hd.get("resultMsg"))
            b = j.get("body") or {}
            items = b.get("items") or []
            if isinstance(items, dict):
                items = items.get("item", [])
            return int(b.get("totalCount") or 0), items
        except (Budget, RuntimeError):
            raise
        except Exception as e:  # 네트워크 오류는 재시도
            print("retry", key, page, e, file=sys.stderr)
            time.sleep(5 * (t + 1))
    raise RuntimeError("API 응답 없음")


PART = os.path.join(ROOT, ".partial.json")


def fetch_sido(codes, state):
    """한 시도를 끝까지 받음. 중간에 한도에 걸리면 받은 데까지 저장하고 Budget을 다시 던짐."""
    part = state.get("partial")
    if part and part.get("sido") == codes[0] and os.path.exists(PART):
        rows = json.load(open(PART, encoding="utf-8"))
        key, lcls, total, page = part["key"], part["lcls"], part["total"], part["page"]
    else:
        rows, key, lcls, total, page = [], None, None, 0, 1
        for k in codes:
            for lc in ("I2", "Q"):  # I2: 2023 개편 이후 '음식', Q: 이전 코드
                t, items = api(k, lc, 1)
                if t:
                    key, lcls, total, rows, page = k, lc, t, list(items), 2
                    break
            if key:
                break
        if not key:
            return []
    try:
        while page <= (total + 999) // 1000:
            rows += api(key, lcls, page)[1]
            page += 1
    except Budget:
        json.dump(rows, open(PART, "w", encoding="utf-8"), ensure_ascii=False)
        state["partial"] = {"sido": codes[0], "key": key, "lcls": lcls, "total": total, "page": page}
        raise
    state.pop("partial", None)
    if os.path.exists(PART):
        os.remove(PART)
    print(f"{key} {lcls}: {len(rows)}/{total}")
    return rows


def f6(x):
    try:
        return round(float(x), 6)
    except (TypeError, ValueError):
        return None


def save_sido(rows):
    by = {}
    for r in rows:
        sg = r.get("signguCd") or ""
        if not sg:
            continue
        by.setdefault(sg, {"p": SHORT.get(r.get("ctprvnNm"), r.get("ctprvnNm")), "n": r.get("signguNm"), "d": []})
        name = (r.get("bizesNm") or "") + (" " + r["brchNm"] if r.get("brchNm") else "")
        by[sg]["d"].append([r.get("bizesId"), name.strip(), r.get("indsSclsNm") or r.get("indsMclsNm") or "",
                            r.get("adongNm") or r.get("ldongNm") or "", r.get("rdnmAdr") or r.get("lnoAdr") or "",
                            f6(r.get("lat")), f6(r.get("lon"))])
    today = date.today().isoformat()
    for sg, v in by.items():
        v["u"] = today
        v["d"].sort(key=lambda x: (x[3], x[1]))
        path = os.path.join(ROOT, "s", sg + ".json")
        # 보호: 새 자료가 기존의 절반도 안 되면 API 일시 오류로 보고 기존 파일을 그대로 둠
        try:
            old = len(json.load(open(path, encoding="utf-8")).get("d", []))
        except Exception:
            old = 0
        if old and len(v["d"]) < old * 0.5:
            print(f"건너뜀 {sg}: 새 {len(v['d'])}곳 < 기존 {old}곳의 절반 (기존 파일 유지)")
            continue
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)  # 다 쓴 뒤에 한 번에 바꿈(쓰다 끊겨도 기존 파일 안 깨짐)
    return by


def build_regions():
    reg = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, "s"))):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(ROOT, "s", fn), encoding="utf-8") as f:
            v = json.load(f)
        dongs = {}
        for x in v["d"]:
            if x[3]:
                dongs[x[3]] = dongs.get(x[3], 0) + 1
        reg.setdefault(v["p"], {})[v["n"]] = {"c": fn[:-5], "k": dict(sorted(dongs.items())), "u": v.get("u")}
    with open(os.path.join(ROOT, "regions.json"), "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, separators=(",", ":"))


def baeknyeon():
    """data/raw/ 안의 백년가게 CSV가 있으면 시군구 파일에 '노포' 표시를 붙임."""
    raw = os.path.join(ROOT, "raw")
    files = [f for f in os.listdir(raw) if f.lower().endswith(".csv")] if os.path.isdir(raw) else []
    if not files:
        return
    rows = []
    for fn in files:
        data = open(os.path.join(raw, fn), "rb").read()
        for enc in ("utf-8-sig", "cp949"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        rows += list(csv.DictReader(text.splitlines()))
    norm = lambda s: re.sub(r"[\s()\[\]·.-]", "", s or "")
    lst = []
    for r in rows:
        nm = r.get("업체명") or r.get("상호") or ""
        ad = r.get("업체주소") or r.get("주소") or ""
        if nm:
            lst.append([norm(nm), nm.strip(), ad.strip(), (r.get("연락처") or "").strip()])
    hit = 0
    for fn in os.listdir(os.path.join(ROOT, "s")):
        p = os.path.join(ROOT, "s", fn)
        with open(p, encoding="utf-8") as f:
            v = json.load(f)
        names = {}
        for i, x in enumerate(v["d"]):
            names.setdefault(norm(x[1]), []).append(i)
        flagged = []
        for n, nm, ad, tel in lst:
            sg = (v["n"] or "").split()[0] if v.get("n") else ""
            key = sg[:-1] if len(sg) > 2 and sg[-1] in "시군구" else sg
            if key and key in ad and n in names:
                flagged += names[n]
        v["np"] = sorted(set(flagged))
        hit += len(v["np"])
        with open(p, "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, separators=(",", ":"))
    print("백년가게 매칭:", hit, "/", len(lst))


def main():
    os.makedirs(os.path.join(ROOT, "s"), exist_ok=True)
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    if not KEY:
        print("DATA_GO_KR_KEY 가 없습니다. 깃허브 Settings → Secrets 에 키를 넣어 주세요.")
        sys.exit(1)
    today = date.today()
    pend = (state.get("partial") or {}).get("sido")
    errors = []
    todo = sorted(SIDO, key=lambda c: (c[0] != pend, state.get(c[0], "0000-00-00")))
    for codes in todo:
        last = state.get(codes[0])
        if last and (today - date.fromisoformat(last)).days < STALE_DAYS:
            continue
        try:
            rows = fetch_sido(codes, state)
        except Budget:
            json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("오늘 호출 한도에 도달: 다음 실행에서 이어서 받습니다.")
            break
        except Exception as e:  # 한 시도가 실패해도 다른 시도와 기존 파일은 그대로
            print(f"실패 {codes[0]}: {e} (기존 파일 유지, 다음 실행에서 다시 시도)")
            errors.append(f"{codes[0]}: {str(e)[:200]}")
            continue
        if not rows:
            print(f"자료 없음 {codes[0]}: 기존 파일 유지, 갱신 날짜도 그대로")
            continue
        save_sido(rows)
        state[codes[0]] = today.isoformat()
        json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    baeknyeon()
    build_regions()
    try:
        sys.path.insert(0, os.path.dirname(__file__))
        import build_metadata
        build_metadata.build(errors=errors, api_calls=calls)
    except Exception as e:
        print("metadata.json 만들기 실패:", e)
    print("API 호출:", calls, datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    main()
