# ☕ 카페맛집모여

내 주변의 카페를 검색하고, 지도에서 위치를 확인할 수 있는 카페 추천 웹사이트입니다.

카카오 로컬 API를 활용하여 실제 등록된 카페 정보를 검색하고, 카카오맵으로 연결해 상세정보를 확인할 수 있습니다.

## 📌 주요 기능

### 1. 카페 검색
- 카카오 로컬 API 기반 카페 검색
- 검색어를 통한 카페 찾기
- 현재 위치 기반 주변 카페 검색
- 광주 중심 좌표를 기본 검색 위치로 제공

### 2. 지도 기능
- 카카오맵을 활용한 카페 위치 표시
- 지도 마커 클릭 시 카카오맵 상세 페이지 연결
- 현재 위치로 지도 이동
- 위치 확인 중 로딩 표시

### 3. 검색 설정
- 검색 반경 설정
  - 500m
  - 1km
  - 2km
  - 3km
  - 5km
- 카페 종류별 필터링
- 브랜드별 필터링
- 검색 설정 초기화

### 4. 카페 정보
- 카페명
- 카테고리
- 주소
- 전화번호
- 위치 정보
- 카카오맵 상세 페이지 연결

### 5. 데이터 관리
- SQLite 데이터베이스 활용
- 검색한 카페 정보 자동 저장
- 카카오 장소 ID를 기준으로 중복 데이터 관리

## 🛠️ 기술 스택

| 구분 | 기술 |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Database | SQLite |
| Map | Kakao Maps JavaScript API |
| Data API | Kakao Local REST API |
| Environment | Python dotenv |

## 📂 프로젝트 구조

```text
cafe_site/
├── app.py
├── database.py
├── cafes.db
├── requirements.txt
├── .env
├── README.md
├── index.html
└── static/
    └── client.js
```

## ⚙️ 실행 방법

### 1. 저장소 복제

```bash
git clone https://github.com/vv1108/cafe-site.git
cd cafe-site
```

### 2. 가상환경 생성 및 활성화

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

### 3. 패키지 설치

```bash
pip install -r requirements.txt
```

### 4. 환경변수 설정

프로젝트 최상위 폴더에 `.env` 파일을 생성합니다.

```env
KAKAO_REST_API_KEY=카카오_REST_API_키
KAKAO_JAVASCRIPT_KEY=카카오_JavaScript_키
ADMIN_PASSWORD=관리자_비밀번호
```

※ 실제 API 키와 비밀번호는 GitHub에 공개하지 않습니다.

### 5. 서버 실행

```bash
python app.py
```

브라우저에서 접속합니다.

```text
http://127.0.0.1:5000/
```

## 🔑 API 발급

카카오 개발자 사이트에서 애플리케이션을 생성하고 필요한 API 키를 발급받아야 합니다.

- [Kakao Developers](https://developers.kakao.com/)

## 📝 개발 방향

- 실제 카카오 장소 데이터를 기반으로 정확한 카페 정보 제공
- 불필요하거나 확인할 수 없는 정보는 표시하지 않음
- 카페 상세정보는 카카오맵에서 확인하도록 연결
- 사용자 위치를 기반으로 주변 카페를 편리하게 검색할 수 있도록 개선

## 📄 License

개인 프로젝트입니다.