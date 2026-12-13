"""data/ 폴더 자료 검사. 문제가 있으면 오류로 끝나서 자동 저장(커밋)이 막힘.
- 모든 .json 이 문법에 맞는지
- data/regions.json: 시도가 1개 이상, 각 시군구에 c(파일 코드)가 있고 그 파일이 있는지
- data/s/*.json: d 가 목록이고 각 줄이 [id, 이름, 업종, 동, 주소, 위도, 경도]
- 전국: regions.json 에 시도 16곳(전남광주통합특별시 포함)이 모두 있는지
- data/s: 같은 파일 안 가게 id 중복, 좌표가 한국 범위(위도 33~39, 경도 124~132) 밖인 줄 (5% 넘으면 오류, 아니면 경고)
- data/metadata.json: 시도 가게 수가 지난번의 절반 아래로 줄면 오류(자료 급감)
- data/ads.json: { "시도|시군구|동": [ {n:가게이름(필수), addr:주소(필수), until:YYYY-MM-DD(필수), tel:선택} ] }
"""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
err = []

def load(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception as e:
        err.append(f"{os.path.relpath(p, ROOT)}: JSON 문법 오류 - {e}")
        return None

for dp, _, fs in os.walk(ROOT):
    for f in fs:
        if f.endswith(".json") and f != "ads.json":
            load(os.path.join(dp, f))

reg = load(os.path.join(ROOT, "regions.json"))
if isinstance(reg, dict):
    if not reg:
        err.append("regions.json: 시도가 하나도 없음")
    for p, gs in reg.items():
        for g, v in (gs or {}).items():
            c = v.get("c") if isinstance(v, dict) else None
            if not c:
                err.append(f"regions.json: {p} {g} 에 파일 코드(c) 없음")
            elif not os.path.exists(os.path.join(ROOT, "s", c + ".json")):
                err.append(f"regions.json: {p} {g} 의 파일 data/s/{c}.json 없음")

NEED = ["서울", "부산", "대구", "인천", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "경북", "경남", "제주"]
warn = []
if isinstance(reg, dict):
    miss = [p for p in NEED if p not in reg]
    if not any(("광주" in p or "전남" in p) for p in reg):
        miss.append("광주·전남")
    if miss:
        err.append("regions.json: 빠진 시도 " + ", ".join(miss))

sdir = os.path.join(ROOT, "s")
if os.path.isdir(sdir):
    for f in os.listdir(sdir):
        if not f.endswith(".json"):
            continue
        j = load(os.path.join(sdir, f))
        if j is None:
            continue
        d = j.get("d") if isinstance(j, dict) else None
        if not isinstance(d, list):
            err.append(f"s/{f}: d 목록 없음")
            continue
        bad = [i for i, x in enumerate(d) if not (isinstance(x, list) and len(x) >= 5 and x[1])]
        if bad:
            err.append(f"s/{f}: 형식이 틀린 줄 {len(bad)}개 (예: {bad[:3]})")
            continue
        ids = [x[0] for x in d if x[0]]
        dup = len(ids) - len(set(ids))
        out = 0
        for x in d:
            la, lo = (x[5], x[6]) if len(x) >= 7 else (None, None)
            if la is None or lo is None:
                continue
            try:
                if not (33 <= float(la) <= 39 and 124 <= float(lo) <= 132):
                    out += 1
            except (TypeError, ValueError):
                out += 1
        for name, cnt in (("id 중복", dup), ("한국 밖 좌표", out)):
            if cnt:
                (err if d and cnt > len(d) * 0.05 else warn).append(f"s/{f}: {name} {cnt}개")

mp = os.path.join(ROOT, "metadata.json")
if os.path.exists(mp):
    meta = load(mp)
    for code, o in ((meta or {}).get("sido") or {}).items():
        c, pc = o.get("count") or 0, o.get("prev_count") or 0
        if pc and c < pc * 0.5:
            err.append(f"metadata.json: 시도 {code} 가게 수 급감 {pc} → {c}")

ap = os.path.join(ROOT, "ads.json")
if os.path.exists(ap):
    ads = load(ap)
    if ads is not None:
        if not isinstance(ads, dict):
            err.append("ads.json: 맨 바깥은 { } 이어야 함")
        else:
            for k, L in ads.items():
                if len(k.split("|")) not in (2, 3):
                    err.append(f"ads.json: 키 '{k}' 는 '시도|시군구' 또는 '시도|시군구|동' 형태여야 함")
                if not isinstance(L, list):
                    err.append(f"ads.json: '{k}' 값은 [ ] 목록이어야 함")
                    continue
                for i, a in enumerate(L):
                    w = f"ads.json: '{k}' {i+1}번째"
                    if not isinstance(a, dict):
                        err.append(w + " 는 { } 이어야 함"); continue
                    for need in ("n", "addr", "until"):
                        if not a.get(need):
                            err.append(f"{w}: 필수 칸 '{need}' 없음")
                    if a.get("until") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(a["until"])):
                        err.append(f"{w}: until 은 2027-01-31 형태여야 함")
                    if a.get("tel") and not re.fullmatch(r"[0-9-]{8,14}", str(a["tel"])):
                        err.append(f"{w}: tel 은 숫자와 - 만")

if warn:
    print("경고(저장은 함):")
    print("\n".join(" - " + w for w in warn[:30]))
if err:
    print("자료 검사 실패:")
    print("\n".join(" - " + e for e in err[:50]))
    sys.exit(1)
print("자료 검사 통과")
