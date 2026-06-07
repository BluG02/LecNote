# LecNote — CLAUDE.md

> Claude Code가 이 프로젝트에서 작업할 때 반드시 읽어야 할 안내서.
> **코드를 수정하기 전에 이 파일 전체를 읽을 것.**

---

## 1. 프로젝트 한 줄 설명

강의 음성(MP3/WAV)과 수업 자료(PDF)를 업로드하면, CLOVA Speech로 STT 변환 후 슬라이드와 자동 매칭하여 **섹션별 정리 노트 + 연습문제**를 생성해주는 웹 서비스.

> 입력(음성·PDF)은 **한국어 또는 영어**일 수 있으며, 출력(요약 노트·연습문제)은 사용자가 **한국어/영어 중 선택**할 수 있다. (입력 언어와 출력 언어는 독립 — 예: 영어 강의 → 한국어 노트)

---

## 2. 대상 사용자와 핵심 기능

**대상 사용자**: 강의 복습이 필요한 학생

| 기능 | 설명 |
|------|------|
| 강의 업로드 | 음성(MP3/WAV) + PDF 동시 업로드, **출력 언어(한/영) 선택** |
| STT 변환 | CLOVA Speech로 음성 → 텍스트 + 타임스탬프 (**한국어/영어 입력 지원**) |
| PDF 매칭 | 슬라이드 텍스트 ↔ STT 구간 자동 매칭 (단조 정렬 + TF-IDF) |
| 요약 노트 생성 | CLOVA Studio(HyperCLOVA X)로 섹션별 요약, **선택한 언어로 출력** |
| 연습문제 생성 | 객관식 / 단답형 문제 + 정답 자동 생성, **선택한 언어로 출력** |
| 출력 언어 선택 | 업로드 시 노트·문제 생성 언어를 **한국어/영어** 중 선택 (입력 언어와 무관) |
| 복습 모드 | 정답 토글 → 채점 → 틀린 문제 다시 보기 |
| 회원 인증 | JWT 기반 로그인 / 회원가입 |

---

## 3. 기술 스택과 실행 명령

| 레이어 | 기술 |
|--------|------|
| 백엔드 | Python 3.11+ / FastAPI |
| 템플릿 | Jinja2 (서버사이드 렌더링) |
| ORM | SQLAlchemy (파라미터 바인딩 필수 — SQL 인젝션 방지) |
| 인증 | JWT (python-jose) + bcrypt |
| 웹서버 | Uvicorn + Nginx (reverse proxy) / systemd 자동 재시작 |
| PDF 파싱 | pypdf (텍스트 추출) + pypdfium2 (페이지 이미지 렌더링) |
| 의존성 관리 | pip + venv (`requirements.txt`) |

### 로컬 개발 실행 명령
```bash
# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt

# 환경변수 로드 후 서버 실행
cp .env.example .env            # 실제 값은 직접 채울 것
uvicorn app.main:app --reload --port 8000
```

### DB 마이그레이션
```bash
# SQLAlchemy create_all (개발) 또는 Alembic (운영)
python -m app.db.init_db
```

---

## 4. NCloud AI / 인프라 서비스와 역할

| 서비스 | 역할 | 비고 |
|--------|------|------|
| **CLOVA Speech** (장문 인식) | 음성 → 텍스트 + 타임스탬프 STT | 비동기 작업 제출 + 폴링 구조. invoke URL / secret은 NCP 콘솔에서 별도 발급 (API GW 키와 다름). **언어 파라미터 지정 필요 (`ko`/`en`)** |
| **CLOVA Studio** (HyperCLOVA X) | 섹션별 요약 + 연습문제 생성 | 사용 신청 승인 필요. 미승인 시 Claude API 폴백. **출력 언어는 프롬프트로 지정 (한/영)** |
| **CLOVA OCR** | 이미지형 PDF 텍스트 추출 폴백 | PyMuPDF 추출 결과가 빈 경우에만 호출 |
| **Object Storage** | 음성/PDF 원본 파일 저장 | 버킷 비공개 + presigned URL로만 접근 |
| **NCP Server** `s4-g3a` | FastAPI 오케스트레이터 (4vCPU/8GB, Ubuntu) | STT/요약은 CLOVA 서버가 처리, 내 서버는 중계만 |
| **Cloud DB for MySQL** | 텍스트 데이터 저장 (users / lectures / notes / questions) | 원본 파일은 Object Storage에 분리 저장. **`lectures`에 `source_lang`(입력 추정) / `output_lang`(선택값) 컬럼 포함** |

### 환경변수 목록 (`.env.example` 참고)
```
NCP_ACCESS_KEY=
NCP_SECRET_KEY=
CLOVA_SPEECH_INVOKE_URL=
CLOVA_SPEECH_SECRET=
CLOVA_STUDIO_API_KEY=
CLOVA_OCR_API_URL=
CLOVA_OCR_SECRET=
OBJECT_STORAGE_BUCKET=
DB_URL=
JWT_SECRET=
```
> **값은 절대 이 파일 또는 코드에 직접 쓰지 않는다.** `.env` 파일에서만 관리.

---

## 5. 화면 목록과 디자인 톤

| 경로 | 화면 | 설명 |
|------|------|------|
| `/` | 랜딩 / 로그인 | 서비스 소개 + 로그인 폼 |
| `/register` | 회원가입 | 이메일 / 비밀번호 / 이름 |
| `/dashboard` | 내 강의 목록 | 카드형 목록, 처리 상태 배지 |
| `/upload` | 강의 업로드 | 음성 + PDF 드래그앤드롭, 제목 입력, **출력 언어(한/영) 선택** |
| `/lecture/{id}` | 결과 노트 + 연습문제 | 섹션별 노트 / 문제 탭 / 복습 모드 (**선택 언어로 표시**) |

**디자인 톤**
- 깔끔하고 학습 집중형 UI (과도한 색상 지양)
- 처리 중 화면: 단계별 진행 표시 (polling)
- 데스크탑 우선 (모바일 대응 불필요)
- Jinja2 서버사이드 렌더링 — 프레임워크 없이 순수 HTML/CSS/JS

### Claude Design 참고

| 항목 | 내용 |
|------|------|
| 주요 사용자 | 강의 복습이 필요한 학생 (기술 비전문가 포함) |
| 첫 화면에서 바로 보여야 하는 것 | 서비스 한 줄 설명 + 로그인/회원가입 버튼 |
| 입력 화면에 필요한 필드 | 강의 제목 (텍스트), 음성 파일 업로드 (MP3/WAV), PDF 업로드, **출력 언어 선택 (한국어/영어)**, 제출 버튼 |
| 결과 화면에 필요한 정보 | 섹션별 요약 노트 / 연습문제 탭 / 정답 토글 / 복습 모드 진입 버튼 (모두 **선택한 출력 언어로 표시**) |
| 로딩 상태 | 처리 단계 표시 (STT 중 → 매칭 중 → 요약 중) + 예상 소요 안내 |
| 오류 상태 | 실패 원인 한 줄 + 재시도 버튼 노출 |
| 빈 상태 | 대시보드에 강의 없을 때 "첫 강의를 업로드해보세요" 안내 |
| 피해야 할 디자인 | 과한 장식 / 읽기 어려운 색상 대비 / 실제 데이터처럼 보이는 더미 개인정보 |

---

## 6. Sub Agent 호출 규칙

처리 파이프라인을 역할별 Agent로 분리한다. 각 Agent는 독립적으로 테스트 가능하며 mock 데이터로 CLOVA 키 없이 개발할 수 있다.

### Agent 구성

| Agent | 파일 위치 | 입력 | 출력 |
|-------|-----------|------|------|
| **STT Agent** | `app/agents/stt_agent.py` | Object Storage 음성 URL, **`lang`(ko/en)** | `List[Segment]` (text, start_ms, end_ms) |
| **PDF Agent** | `app/agents/pdf_agent.py` | Object Storage PDF URL | `List[Slide]` (index, title, text) |
| **Matching Agent** | `app/agents/matching_agent.py` | segments + slides | `List[Section]` (slide_index, segments) |
| **Summary Agent** | `app/agents/summary_agent.py` | `List[Section]`, **`output_lang`(ko/en)** | `List[NoteSummary]` (section_index, summary) |
| **Question Agent** | `app/agents/question_agent.py` | `List[Section]`, **`output_lang`(ko/en)** | `List[Question]` (question, options, answer) |

> **언어 처리 원칙**: `output_lang`은 업로드 시 사용자가 선택한 값으로, 오케스트레이터가 Summary/Question Agent에 그대로 전달한다. STT의 `lang`은 입력 음성 언어 설정값이며 출력 언어와 별개다. 요약/문제 프롬프트는 `output_lang`에 따라 한국어/영어 지시문을 분기한다.

### 오케스트레이터 실행 순서

```
업로드 완료 (Object Storage)
    │
    ├─[병렬]─ STT Agent (비동기 폴링)
    └─[병렬]─ PDF Agent
    │
    ↓ (둘 다 완료 후)
    Matching Agent
    │
    ├─[병렬]─ Summary Agent   ← 섹션 N개를 동시에 처리
    └─[병렬]─ Question Agent
    │
    ↓
    DB 저장 → status: done
```

> STT + PDF는 업로드 직후 **동시 시작**한다 (의존관계 없음).
> Summary + Question은 **같은 매칭 결과**를 입력으로 받아 **동시 실행**한다.

### 실패 / 폴백 규칙

| 상황 | 처리 |
|------|------|
| PDF 텍스트 추출 결과가 빈 문자열 | CLOVA OCR Agent 폴백 호출 |
| CLOVA Studio 미승인 또는 오류 | Claude API 폴백 (`app/agents/summary_agent.py` 내 `_chat` 함수 교체) |
| STT 폴링 타임아웃 (30분 초과) | status: failed, error_msg 저장, 재시도 버튼 노출 |
| 매칭 안 된 STT 구간 | `section_index = -1` "기타 설명" 섹션으로 묶어 요약 |

### Agent 개발 원칙

- 각 Agent는 `async def run(...)` 단일 진입점을 가진다
- 외부 API 의존은 인터페이스로 추상화 → 테스트 시 mock 주입 가능
- Agent끼리 직접 호출 금지 — 오케스트레이터(`app/pipeline.py`)가 조율

---

## 7. SSH 서버 반영 규칙

- SSH 또는 배포 관련 요청은 반드시 계획부터 시작한다.
- 서버 주소, 계정명, 키 경로, 비밀번호, API 키는 CLAUDE.md에 직접 쓰지 않는다.
- 먼저 `SERVER_RUNBOOK.md`에 실행 위치, 포트, 환경변수, 실행 명령, 롤백 방법을 정리한다.
- 실제 반영 전에는 로컬 실행 / 비밀값 노출 검사 / 발표 데모 흐름을 확인한다.
- 서버에서 명령을 실행하기 전에는 어떤 명령을 왜 실행하는지 사용자에게 설명한다.

---

- **로컬에서 테스트 통과 후** NCP 서버에 반영한다
- 서버 접속: `ssh -i [키파일] ubuntu@[공인IP]` (키파일 경로는 로컬 `.env`에서 관리)
- 배포 절차:
  ```bash
  git pull origin main
  pip install -r requirements.txt
  sudo systemctl restart lecnote
  sudo systemctl status lecnote    # 정상 확인
  ```
- **ACG 포트 확인 필수** (가장 흔한 함정): 22 / 80 / 443 / 8000 / DB 3306
- 서버에서 `.env` 파일은 직접 편집 (`nano .env`) — git에 커밋하지 않음

---

## 8. 금지사항

다음 항목은 코드, 문서, 커밋 메시지 어디에도 **절대 직접 작성 금지**:

- NCP Access Key / Secret Key
- CLOVA Speech invoke URL / secret
- CLOVA Studio API 키
- JWT secret
- DB 비밀번호 / 접속 문자열
- SSH 개인키 내용
- 실제 사용자 개인정보 (이름, 이메일, 학번 등)
- 실제 금융 데이터

> 위 값이 필요한 위치에는 반드시 환경변수명(`os.getenv("VAR_NAME")`)으로만 참조한다.
> `.env.example`에는 키 이름만 나열하고 값은 빈 칸으로 둔다.

---

## 9. 요청 말투별 작업 규칙

| 말투 예시 | Claude 행동 |
|-----------|-------------|
| "가볍게 봐줘", "오탈자만 봐줘" | 메인 Claude가 혼자 확인한다 |
| "반영해줘", "한 화면 수정해줘" | 파일을 먼저 읽고 작은 수정 계획을 세운 뒤 진행한다 |
| "회의해줘", "토론해줘", "깊게 검토해줘" | 필요한 역할만 불러 의견을 모은다 (2~5개 역할) |
| "서버", "배포", "보안", "비밀값"이 포함된 요청 | 바로 수정하지 않고 먼저 점검표와 계획을 만든다 |
| "STT 돌려줘", "요약 생성해줘" 등 CLOVA API 호출이 필요한 요청 | 실제 API 호출 전에 샘플 데이터(1~3분 음성)로 먼저 확인한다. 비용 발생 가능성을 먼저 안내한다 |

- 외부 확인이 필요한 내용은 `/mcp`와 `/skills`를 먼저 확인한다.
- 확인 도구가 없으면 추정하지 말고 "확인이 필요함"을 남긴다.
- 모든 역할을 자동으로 부르지 말고, 요청에 맞는 2~5개 역할만 고른다.

---

## 10. 기획 회의 결론 (2026-06-06)

구현 시작 전 확인된 결정 사항. 코딩 전에 반드시 점검할 것.

### 구현 전 선행 조건
- [ ] NCP 콘솔에서 **CLOVA Studio(HyperCLOVA X) 승인 상태** 확인 — 미승인 시 Claude API 폴백 경로 먼저 준비
- [ ] CLOVA Speech 도메인 생성 + **invoke URL / secret 발급** 확인
- [ ] `.env.example` 파일 먼저 만들고 코딩 시작 (비밀값 하드코딩 방지)

### 준비해야 할 샘플 데이터 3종
| 파일 | 사양 | 용도 |
|------|------|------|
| 음성 샘플 | MP3/WAV, **1~3분** | STT 테스트 |
| 텍스트형 PDF | 슬라이드 텍스트 선택 가능 | PyMuPDF 파싱 테스트 |
| 이미지형 PDF | 슬라이드가 이미지로만 구성 | CLOVA OCR 폴백 테스트 |

> 이 3종 없이는 Task 4·5·7을 실질적으로 검증할 수 없다.
> **언어 검증용 추가 샘플**: 영어 음성 1종 + 영어 PDF 1종(짧게)도 준비해, "영어 입력 → 한/영 출력" 분기를 확인한다.

### UX 결정 사항
- 처리 중 화면에 **단계 표시 + 예상 소요 시간 안내** 추가 (STT 대기가 가장 긴 구간)
- 결과 화면 상단에 **"AI 매칭이므로 구간이 정확하지 않을 수 있습니다"** 한 줄 안내
- `section_index = -1` "기타 설명" 섹션이 의도대로 생성되는지 명시적 테스트 케이스 필요
- **출력 언어 선택(한/영)**: 업로드 화면에 토글/셀렉트 추가. 입력(음성·PDF)이 영어일 수 있고, 노트·문제는 입력 언어와 무관하게 선택 언어로 생성한다. (기본값: 한국어)
  - 영어 입력 → 한국어 출력 같은 교차 케이스를 테스트 케이스로 둔다.

---

## 참고 문서

| 문서 | 경로 |
|------|------|
| 설계 + 위험 분석 | `docs/superpowers/specs/2026-05-31-lecnote-design.md` |
| 인프라 킥오프 가이드 | `docs/superpowers/specs/2026-05-31-lecnote-kickoff.md` |
| TDD 구현 계획서 | `docs/superpowers/plans/2026-05-31-lecnote.md` |
| 실행 메모 | `START_HERE.md` |
