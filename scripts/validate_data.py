"""data/ 폴더 자료 검사. 문제가 있으면 오류로 끝나서 자동 저장(커밋)이 막힘.
- 모든 .json 이 문법에 맞는지
- data/regions.json: 시도가 1개 이상, 각 시군구에 c(파일 코드)가 있고 그 파일이 있는지
- data/s/*.json: d 가 목록이고 각 줄이 [id, 이름, 업종, 동, 주소, 위도, 경도]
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

if err:
    print("자료 검사 실패:")
    print("\n".join(" - " + e for e in err[:50]))
    sys.exit(1)
print("자료 검사 통과")
