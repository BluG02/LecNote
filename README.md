# LecNote

강의 음성(MP3/WAV)과 수업 자료(PDF)를 업로드하면 **섹션별 정리 노트 + 연습문제**를 자동으로 생성해주는 웹 서비스.

CLOVA Speech로 STT 변환 후 슬라이드와 자동 매칭하고, HyperCLOVA X로 요약·문제를 생성합니다.  
출력 언어(한국어/영어)는 입력 언어와 무관하게 선택 가능합니다.

---

## 화면

| 로그인 | 회원가입 |
|--------|---------|
| ![](<docs/screenshots/로그인폼이 보이는상태.png>) | ![](<docs/screenshots/회원가입창.png>) |

| 강의 업로드 | 처리 중 |
|------------|--------|
| ![](<docs/screenshots/업로드 폼.png>) | ![](<docs/screenshots/파일처리중.png>) |

| 요약 노트 | 연습문제 |
|----------|---------|
| ![](<docs/screenshots/요약노트탭.png>) | ![](<docs/screenshots/연습문제탭.png>) |

---

## 주요 기능

| 기능 | 설명 |
|------|------|
| 강의 업로드 | 음성(MP3/WAV) + PDF 동시 업로드, 출력 언어 선택 |
| STT 변환 | CLOVA Speech — 한국어·영어 음성 지원, 타임스탬프 포함 |
| PDF 파싱 | PyPDF 텍스트 추출, 이미지형 PDF는 CLOVA OCR 폴백 |
| 슬라이드 매칭 | DP 기반 단조 최적 매칭으로 STT 구간 ↔ 슬라이드 자동 매핑 |
| 요약 노트 생성 | HyperCLOVA X — 섹션별 핵심 요약, 선택 언어로 출력 |
| 연습문제 생성 | 객관식·단답형 문제 + 정답 자동 생성 |
| 복습 모드 | 정답 토글 |
| 회원 인증 | JWT 기반 로그인/회원가입 |

---

## 기술 스택

| 레이어 | 기술 |
|--------|------|
| 백엔드 | Python 3.11 / FastAPI / Uvicorn |
| 템플릿 | Jinja2 (서버사이드 렌더링) |
| ORM | SQLAlchemy + PyMySQL |
| 인증 | JWT (python-jose) + bcrypt |
| AI | CLOVA Speech · CLOVA Studio HyperCLOVA X · CLOVA OCR |
| 인프라 | NCP Server · Object Storage · Cloud DB for MySQL |

---

## 화면 구성

| 경로 | 화면 |
|------|------|
| `/` | 랜딩 / 로그인 |
| `/register` | 회원가입 |
| `/dashboard` | 내 강의 목록 |
| `/upload` | 강의 업로드 (언어 선택 포함) |
| `/lecture/{id}` | 결과 노트 + 연습문제 |

---

## 처리 파이프라인

```
업로드 완료 (Object Storage 저장)
    │
    ├─ STT Agent    ← CLOVA Speech 비동기 폴링
    └─ PDF Agent    ← PyPDF 파싱 / CLOVA OCR 폴백
    │
    ↓ 완료 후
    Matching Agent  ← DP 기반 단조 최적 매칭 (불용어 필터 + 최소 임계값)
    │
    ├─ Summary Agent    ← HyperCLOVA X 요약
    └─ Question Agent   ← HyperCLOVA X 문제 생성
    │
    ↓
    DB 저장 → status: done
```

---

## 로컬 실행

```bash
# 1. 가상환경 생성 및 패키지 설치
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt

# 2. 환경변수 설정
cp .env.example .env
# .env 파일을 열어 각 항목의 실제 값을 입력

# 3. 서버 실행
uvicorn app.main:app --reload --port 8000
```

## 환경변수 (`.env.example` 참고)

| 변수 | 설명 |
|------|------|
| `DATABASE_URL` | MySQL 또는 SQLite 연결 문자열 |
| `JWT_SECRET` | JWT 서명 시크릿 (랜덤 문자열) |
| `NCP_ACCESS_KEY` / `NCP_SECRET_KEY` | NCP IAM 키 |
| `OBJECT_STORAGE_BUCKET` | Object Storage 버킷 이름 |
| `CLOVA_SPEECH_INVOKE_URL` | CLOVA Speech 장문 인식 invoke URL |
| `CLOVA_SPEECH_SECRET` | CLOVA Speech 시크릿 |
| `CLOVA_STUDIO_API_KEY` | HyperCLOVA X API 키 |
| `CLOVA_STUDIO_REQUEST_ID` | HyperCLOVA X Request ID |
| `CLOVA_OCR_INVOKE_URL` | CLOVA OCR invoke URL |
| `CLOVA_OCR_SECRET` | CLOVA OCR 시크릿 |

---

## 테스트

```bash
pytest tests/ -q
```
