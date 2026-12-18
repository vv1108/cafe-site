# 카페맛집모여: 카카오맵 연동 버전

## API 키 준비
1. https://developers.kakao.com/ 에서 앱 생성.
2. 앱의 카카오맵 API를 활성화하고 JavaScript SDK 도메인에 `http://localhost:5000` 등록.
3. JavaScript 키와 REST API 키를 확인.

## VS Code PowerShell 실행
```powershell
$env:KAKAO_JAVASCRIPT_KEY="본인의_JavaScript_키"
$env:KAKAO_REST_API_KEY="본인의_REST_API_키"
pip install -r requirements.txt
python app.py
```
브라우저에서 http://localhost:5000 접속.

## 구현 기능
- 실제 카카오 로컬 API의 카페 카테고리(CE7) 검색
- 기본 위치 광주광역시, 브라우저 위치 권한을 통한 내 주변 검색
- 반경 500m/1km/2km/3km/5km 선택, 거리순 정렬, 페이지 더 보기
- 카카오맵 지도 및 검색 결과 마커, 매장 상세 링크
- 검색어를 입력하면 반경 내 카페 키워드 검색

## 제약
- 검색 결과는 카카오 API 페이지·쿼터 제한을 따르며 모든 카페를 보장하지 않습니다.
- 영업시간, 배달/포장/예약, 메뉴, 분위기, 평점, 신규 오픈, 블루리본, 내부 사진, 좌석 수는 로컬 API 응답에 없어 비활성화했습니다. 매장 데이터베이스를 별도로 구축해야 합니다.
- REST API 키는 서버 환경변수에만 두세요. GitHub에 키를 올리지 마세요.
- 지도 키 도메인 등록은 접속 주소와 일치해야 합니다.
