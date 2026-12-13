# 골목가게 (시제품, 옛 이름: 우리동네 맛집)

헛걸음 없는 우리 동네 가게 찾기. 휴대폰 위치(GPS)는 쓰지 않고, 시·도 → 시·군·구 → 동을 골라 찾습니다.

## 구성
- `index.html` : 앱 화면 (한 파일)
- `scripts/fetch_stores.py` : 소상공인시장진흥공단 상가(상권)정보 API로 전국 음식점을 받아 `data/` 에 시군구별로 저장
- `.github/workflows/update-data.yml` : 하루 2번(새벽 3시 17분, 오후 3시 17분) 자동 실행 (하루 호출 한도 안에서 오래된 시도부터 갱신, 30일마다 다시 받음)
- `data/raw/` : 백년가게 CSV를 넣으면 노포 표시가 붙음

## 처음 설정
1. Settings → Secrets and variables → Actions → New repository secret
   - Name: `DATA_GO_KR_KEY`, Secret: 공공데이터포털 일반 인증키
2. Actions 탭 → "음식점 자료 갱신" → Run workflow
3. Settings → Pages → Branch: `main` / `(root)` → Save

`data/regions.json` 이 생기기 전에는 예시 가게로 보입니다.

출처: 소상공인시장진흥공단 상가(상권)정보 (공공데이터포털)

## 광고(동네 가게 광고) 넣는 법
`data/ads.json`에 동네별로 적어요. 키는 `"시도|시군구|동"` 또는 `"시도|시군구"`(그 시군구 전체)예요.
```json
{"경기|부천시 원미구|역곡1동": [{"n":"가게 이름","c":"국밥","menu":"순대국","msg":"한 줄 소개","tel":"032-000-0000","addr":"도로명 주소","h":"07:00-21:00","b":null,"off":[0],"until":"2027-01-31"}]}
```
광고 페이지에 더 넣을 수 있는 칸: `"title"`(한 줄 제목), `"menus":[{"name","desc","price"}]`(추천 음식), `"deals":[{"what","time":"15:00-17:00","dk":"food|drink"}]`(할인, 술은 성인 확인 후·가격 적지 않기), `"extra":["주차 가능"]`.
`until`이 지나면 자동으로 안 보여요. 화면에는 늘 '광고' 표시가 붙어요.
필수 칸: `n`(가게 이름), `addr`(주소), `until`(끝나는 날 YYYY-MM-DD). 고친 뒤 `python scripts/validate_data.py`로 검사하세요. 깃허브에 올리면 '자료 검사'가 자동으로 돌고, 틀리면 빨간 X가 떠요. 자동 갱신 봇도 검사를 통과해야만 저장해요.

## 화면 갱신(서비스워커)
`sw.js`는 화면(HTML)과 `data/*.json`을 항상 서버에서 새로 받아요(인터넷이 끊겼을 때만 저장본). 배포할 때 버전 숫자를 올릴 필요가 없어요.
