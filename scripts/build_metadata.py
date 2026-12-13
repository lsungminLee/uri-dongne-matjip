"""data/metadata.json 만들기: 시도별 가게 수·마지막 성공 날짜·이번 실행 오류·지난 기록.
fetch_stores.py 가 끝날 때 부르고, 혼자 실행해도 됨: python scripts/build_metadata.py
"""
import json, os
from datetime import datetime, timezone, timedelta

ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
META = os.path.join(ROOT, "metadata.json")
KST = timezone(timedelta(hours=9))


def build(errors=None, api_calls=None):
    old = {}
    try:
        old = json.load(open(META, encoding="utf-8"))
    except Exception:
        pass
    state = {}
    try:
        state = json.load(open(os.path.join(ROOT, "state.json"), encoding="utf-8"))
    except Exception:
        pass
    sido = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, "s"))):
        if not fn.endswith(".json"):
            continue
        v = json.load(open(os.path.join(ROOT, "s", fn), encoding="utf-8"))
        code = fn[:2]
        o = sido.setdefault(code, {"name": v.get("p"), "count": 0, "files": 0, "data_date": None})
        o["count"] += len(v.get("d", []))
        o["files"] += 1
        u = v.get("u")
        if u and (not o["data_date"] or u < o["data_date"]):
            o["data_date"] = u  # 이 시도에서 가장 오래된 갱신일
    for code, o in sido.items():
        o["last_ok"] = state.get(code)
        prev = (old.get("sido") or {}).get(code, {}).get("count")
        o["prev_count"] = prev if prev is not None else o["count"]
    now = datetime.now(KST)
    same = old.get("sido") and {k: {kk: vv for kk, vv in v.items() if kk != "prev_count"} for k, v in old["sido"].items()} == \
        {k: {kk: vv for kk, vv in v.items() if kk != "prev_count"} for k, v in sido.items()}
    if same and not errors and not (old.get("last_run") or {}).get("errors"):
        print("metadata.json: 바뀐 것 없음 (그대로 둠)")
        return
    total = sum(o["count"] for o in sido.values())
    hist = [h for h in (old.get("history") or []) if h.get("date") != now.date().isoformat()]
    hist.append({"date": now.date().isoformat(), "total": total})
    meta = {
        "source": "소상공인시장진흥공단 상가(상권)정보",
        "generated": now.isoformat(timespec="seconds"),
        "total": total,
        "sido": sido,
        "last_run": {"at": now.isoformat(timespec="seconds"), "errors": errors or [], "api_calls": api_calls},
        "history": hist[-30:],
    }
    tmp = META + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    os.replace(tmp, META)
    print("metadata.json:", total, "곳,", len(sido), "개 시도 코드")


if __name__ == "__main__":
    build()
