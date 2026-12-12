#!/usr/bin/env python3
"""상가(상권)정보 시도별 CSV 파일(공공데이터포털 파일데이터)로 data/ 를 채움.
사용: python scripts/import_csv.py <CSV 파일들...>
API로 받기 어려울 때 쓰는 방법. 처리한 시도는 state.json에 오늘 날짜로 기록해 API 로봇이 30일 동안 다시 받지 않게 함."""
import csv, json, os, sys
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
import fetch_stores as fs

MAP = {"상가업소번호": "bizesId", "상호명": "bizesNm", "지점명": "brchNm", "상권업종소분류명": "indsSclsNm",
       "상권업종중분류명": "indsMclsNm", "시도명": "ctprvnNm", "시군구코드": "signguCd", "시군구명": "signguNm",
       "행정동명": "adongNm", "법정동명": "ldongNm", "도로명주소": "rdnmAdr", "지번주소": "lnoAdr", "경도": "lon", "위도": "lat"}


def read(path):
    with open(path, "rb") as f:
        head = f.read(4096)
    enc = "utf-8-sig"
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as e:
        if e.start < len(head) - 4:  # 끝에서 잘린 글자는 무시
            enc = "cp949"
    with open(path, encoding=enc, errors="replace", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("상권업종대분류명") == "음식":
                yield {v: r.get(k, "") for k, v in MAP.items()}, r.get("시도코드", "")


def main(paths):
    os.makedirs(os.path.join(fs.ROOT, "s"), exist_ok=True)
    state = json.load(open(fs.STATE, encoding="utf-8")) if os.path.exists(fs.STATE) else {}
    alias = {c[-1]: c[0] for c in fs.SIDO}
    for p in paths:
        rows, codes = [], set()
        for row, sd in read(p):
            rows.append(row)
            codes.add(sd)
        by = fs.save_sido(rows)
        for sd in codes:
            state[alias.get(sd, sd)] = date.today().isoformat()
        print(os.path.basename(p), "음식점", len(rows), "곳, 시군구", len(by))
    state.pop("partial", None)
    json.dump(state, open(fs.STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fs.baeknyeon()
    fs.build_regions()


if __name__ == "__main__":
    main(sys.argv[1:])
