# LecNote — 강의 자동 정리 서비스 설계 문서

> 작성일: 2026-05-31 | 상태: 승인됨 (3라운드 자체검증 + 종합 위험 재검토 반영)
> 구현 예정: 다음 주 — 이 문서와 `2026-05-31-lecnote-kickoff.md`를 함께 보고 시작할 것

---

## 1. 서비스 개요

강의 녹음 파일(MP3/WAV)과 수업 자료(PDF)를 함께 업로드하면,
**CLOVA Speech(STT)** 로 음성을 텍스트+타임스탬프로 변환하고,
PDF 슬라이드 내용과 매칭해 **섹션별 정리 노트 + 연습문제**를 자동 생성해주는 웹 서비스.

**목적**: NCP 기반 포트폴리오 프로젝트. CLOVA API + NCP 인프라를 핵심으로 활용.

**핵심 설계 원칙**: 무거운 연산(STT·요약·문제생성)은 전부 CLOVA API 서버가 처리한다.
내 서버(s4-g3a, 4vCPU/8GB)는 업로드 중계 + PDF 파싱 + 매칭만 하는 **오케스트레이터**다.

---

## 2. 인프라 & 기술 스택

| 레이어 | 기술 | 비고 |
|--------|------|------|
| 서버 | NCP Server `s4-g3a` (4 vCPU / 8GB, Ubuntu) | 오케스트레이터 역할이라 충분 |
| 백엔드 | Python + FastAPI | |
| 템플릿 | Jinja2 (서버사이드 렌더링) | |
| 인증 | JWT (python-jose) + bcrypt | |
| DB | NCP Cloud DB for MySQL (최소 사양) | 텍스트만 저장 → 가벼움 |
| ORM | SQLAlchemy (파라미터 바인딩 → SQL 인젝션 방지) | |
| 파일 저장 | NCP Object Storage | 음성/PDF 원본 (DB와 분리) |
| STT | **CLOVA Speech (장문 인식)** | 타임스탬프·구간·화자분리 지원 확인됨 |
| 요약·문제생성 | **CLOVA Studio (HyperCLOVA X)** ⭐ | NCP 완결 → 가산점. Claude API는 백업 |
| OCR 폴백 | **CLOVA OCR** | 이미지형 PDF일 때만 |
| PDF 파싱 | PyMuPDF | 텍스트형 PDF |
| 웹서버 | Uvicorn + Nginx (reverse proxy) | systemd로 자동 재시작 |

### 선택형 확장 (시간 남으면)
| API | 용도 |
|-----|------|
| CLOVA Voice (TTS) | 요약 노트 음성 읽기 (복습/접근성) |
| Papago | 정리 노트 다국어 번역 (유학생) |

---

## 3. 핵심 기능

| 기능 | 설명 |
|------|------|
| 회원가입 / 로그인 | JWT 기반 인증 |
| 강의 업로드 | 음성(MP3/WAV) + PDF 동시 업로드 |
| 자동 처리 | STT(비동기) → PDF 매칭 → 요약 → 문제생성 |
| 처리 상태 확인 | polling으로 진행 상태 표시 |
| 노트 열람 | 슬라이드 섹션별 요약 노트 |
| 연습문제 | 객관식/단답형 + 정답 토글 |
| 복습 모드 | 문제 채점 + 틀린 문제 다시 보기 |
| 강의 목록 | 내 강의 전체 목록, 재열람 |

---

## 4. 사용자 플로우 & 페이지

```
[회원가입/로그인] → [대시보드: 내 강의 목록]
        ↓
[새 강의 업로드: 제목 + 음성 + PDF]
        ↓
[처리 중 화면: 백그라운드 진행 polling]
        ↓
[결과 화면]
  ├── 섹션별 정리 노트
  └── 연습문제 (정답 숨김 → 클릭 공개 → 채점 → 복습)
```

| 경로 | 설명 |
|------|------|
| `/` | 랜딩 / 로그인 |
| `/register` | 회원가입 |
| `/dashboard` | 내 강의 목록 |
| `/upload` | 강의 업로드 |
| `/lecture/{id}` | 결과 노트 + 연습문제 |

---

## 5. 데이터 모델

### users
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | INT PK | 자동 증가 |
| email | VARCHAR(255) UNIQUE | 이메일 |
| password | VARCHAR(255) | bcrypt 해시 |
| name | VARCHAR(100) | 이름 |
| created_at | DATETIME | 가입일 |

### lectures
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | INT PK | 자동 증가 |
| user_id | INT FK | users.id |
| title | VARCHAR(255) | 강의 제목 |
| audio_url | VARCHAR(500) | Object Storage 경로 |
| pdf_url | VARCHAR(500) | Object Storage 경로 |
| status | ENUM | pending / processing / done / failed |
| error_msg | VARCHAR(500) | 실패 시 사유 (재시도 UX용) |
| created_at | DATETIME | 업로드일 |

### notes
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | INT PK | 자동 증가 |
| lecture_id | INT FK | lectures.id |
| section_index | INT | 슬라이드 번호 (기타설명은 -1) |
| section_title | VARCHAR(255) | 슬라이드 제목 |
| transcript | TEXT | 해당 구간 STT 원문 |
| summary | TEXT | 요약 결과 |

### questions
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | INT PK | 자동 증가 |
| lecture_id | INT FK | lectures.id |
| question | TEXT | 문제 |
| options | JSON | 객관식 보기 (단답형이면 null) |
| answer | TEXT | 정답 |

> DB는 텍스트만 저장 → 최소 사양 Cloud DB로 충분. 원본 파일은 Object Storage.

---

## 6. 핵심 처리 파이프라인 (수정 반영)

### 처리 단계 (백그라운드 + 비동기 폴링)
```
1. 업로드 파일을 Object Storage에 저장 (서버 메모리에 들고 있지 않음)
2. CLOVA Speech에 Object Storage URL 전달 → 작업 제출(비동기)
3. 작업 상태 폴링 → 완료 시 텍스트 + 타임스탬프(segment) 수신
4. PDF 파싱(PyMuPDF). 텍스트가 비면 → CLOVA OCR 폴백
5. 매칭: 슬라이드 텍스트 ↔ STT 구간 (아래 알고리즘)
6. CLOVA Studio(HyperCLOVA X)로 섹션별 요약 + 연습문제 생성
7. DB 저장 → status: done (실패 시 failed + error_msg)
```

### 매칭 알고리즘
- 슬라이드는 **순서대로** 제시된다는 점을 이용한 **단조 정렬(monotonic alignment)**:
  슬라이드 i의 구간은 슬라이드 i-1 구간 이후에서 찾는다(순서 뒤섞임 방지).
- 유사도: 슬라이드 텍스트 키워드 ↔ 시간창 transcript 의 **TF-IDF 코사인 유사도**.
- MVP 폴백: 키워드 단순 겹침(overlap) 점수.
- 매칭 안 된 STT 구간(판서·구두 설명) → `section_index = -1` "기타 설명" 으로 묶어 요약.

---

## 7. 위험 요소 & 대응 ⚠️ (종합 재검토)

| # | 위험 | 영향 | 대응 |
|---|------|------|------|
| R1 | **CLOVA Studio 사용 신청 승인 대기** | HyperCLOVA X 못 씀 | 다음 주 시작 **전에 미리 신청**. 안 되면 Claude API 폴백 |
| R2 | **NCP ACG(방화벽) 설정 누락** | 서버 접속/DB 연결 불가 | 포트 22/80/443/8000 + DB 3306 명시적 허용 (가장 흔한 함정) |
| R3 | **CLOVA 비용 누적** | 과금 폭탄 | 1분짜리 짧은 샘플로 먼저 테스트. 무료 한도/단가 콘솔에서 확인 |
| R4 | **이미지형 PDF** | 텍스트 추출 0 → 매칭 전멸 | CLOVA OCR 폴백 (설계 반영됨) |
| R5 | **장문 STT 비동기 처리** | 동기 호출 가정 시 타임아웃 | 작업 제출 후 폴링 구조 (설계 반영됨) |
| R6 | **대용량 업로드 메모리** | 8GB 서버 부담 | Object Storage 경유 + 동시 처리 1~2건 제한 |
| R7 | **CLOVA Speech 인증 혼동** | 연동 실패 | CLOVA Speech는 콘솔에서 발급한 **별도 invoke URL + secret** 사용 (NCP API GW 키와 다름) |
| R8 | **파일 업로드 보안** | 악성 파일 | 확장자+MIME 검증, 허용 형식만(mp3/wav/pdf), 용량 제한 |
| R9 | **Object Storage 버킷 공개** | 음성/PDF 유출 | 버킷 비공개 + 서명 URL(presigned) 로만 접근 |
| R10 | **매칭 정확도 한계** | 기대 미달 | "대략 구간 연결 + 기타 섹션" 으로 포지셔닝 (완벽 매칭 아님) |

---

## 8. 보안 체크리스트
- [ ] `.env`로 비밀키 관리, git에 커밋 금지(`.gitignore`)
- [ ] NCP/CLOVA API 키, JWT secret, DB 비번 전부 환경변수
- [ ] 비밀번호 bcrypt 해시 (평문 저장 금지)
- [ ] SQLAlchemy 파라미터 바인딩 (SQL 인젝션 방지)
- [ ] 업로드 파일 형식/용량 검증
- [ ] Object Storage 버킷 비공개 + presigned URL
- [ ] 본인 강의만 조회 가능하도록 user_id 권한 체크

---

## 9. 비용 고려 (다음 주 확인 필요)
- CLOVA Speech: 음성 길이 기준 과금 → 짧은 샘플로 먼저 검증
- CLOVA Studio: 토큰 기준 과금
- Object Storage: 저장 용량 + 전송량
- Server: 24시간 과금 → 데모 안 할 땐 정지 고려
> 정확한 단가/무료 한도는 NCP 콘솔·요금표에서 직접 확인 (이 문서에 임의 수치 기재 안 함)

---

## 10. 테스트 전략
- CLOVA Speech 연동 확인용 독립 스크립트 (1분 샘플)
- PDF 파싱 + 매칭 결과 콘솔 출력 검증
- 실제 강의 샘플로 엔드투엔드 흐름 확인
- 텍스트형/이미지형 PDF 둘 다 테스트 (OCR 폴백 확인)

---

## 11. 범위 밖 (YAGNI — 지금 안 함)
- 강의 전문 검색, 태그, 공유 기능
- 다중 사용자 협업
- 모바일 앱
> 포트폴리오 완성 후 여유 있으면 확장
