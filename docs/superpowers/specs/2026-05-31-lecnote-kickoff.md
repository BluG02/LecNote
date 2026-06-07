# LecNote — 구현 킥오프 가이드 (다음 주용)

> 작성일: 2026-05-31 | 짝꿍 문서: `2026-05-31-lecnote-design.md`
> 목적: 다음 주에 이 문서를 위에서부터 따라가면 막힘 없이 시작할 수 있게 한다.

---

## ✅ STEP 0 — 코딩 시작 전, 미리 해둘 것 (대기시간 있는 것부터!)

| 할 일 | 이유 | 비고 |
|-------|------|------|
| ☐ CLOVA Studio(HyperCLOVA X) **사용 신청** | 승인에 시간 걸릴 수 있음 (위험 R1) | 가장 먼저! |
| ☐ CLOVA Speech 도메인 생성 + invoke URL/secret 발급 | STT 핵심 | 콘솔 → CLOVA Speech |
| ☐ NCP Object Storage 버킷 생성 (비공개) | 파일 저장 | 버킷명 메모 |
| ☐ Cloud DB for MySQL 인스턴스 생성 (최소 사양) | DB | 접속 정보 메모 |
| ☐ 테스트용 **샘플 데이터 준비** | 즉시 테스트 가능하게 | 강의 음성 1~3분 + 그 PDF 1개 |
| ☐ NCP API 인증키(Access Key/Secret) 확인 | Object Storage SDK 인증 | |

> 💡 샘플은 **반드시 짧게**(1~3분) 먼저. 긴 강의로 바로 돌리면 비용·시간 둘 다 손해 (R3).

---

## ✅ STEP 1 — NCP 인프라 셋업 (흔한 함정 주의)

1. ☐ 서버 `s4-g3a` 생성 (Ubuntu), **공인 IP 할당**
2. ☐ **ACG(방화벽) 규칙 추가** ← 가장 많이 막히는 부분 (R2)
   - 인바운드: `22`(SSH), `80`(HTTP), `443`(HTTPS), `8000`(개발용)
   - DB 접속: 서버 → Cloud DB `3306` 허용
3. ☐ 서버 SSH 접속 확인
4. ☐ Python 3.11+, pip, venv 설치
5. ☐ Cloud DB 접속 테스트 (서버에서 `mysql` 클라이언트로)

> 함정 체크: 접속이 안 되면 90%는 ACG/서브넷 설정. 포트 먼저 확인.

---

## ✅ STEP 2 — 단계별 빌드 순서 (작동하는 것부터)

> 각 Phase가 끝나면 **눈으로 동작 확인** 후 다음으로. 한 번에 다 만들지 말 것.

### Phase A — 뼈대 (반나절)
- ☐ FastAPI 프로젝트 구조 + `.env` + `.gitignore`
- ☐ SQLAlchemy로 4개 테이블 생성 (users/lectures/notes/questions)
- ☐ 회원가입/로그인(JWT) + Jinja2 기본 페이지 5개 라우팅
- **완료 기준**: 로그인 후 빈 대시보드가 뜬다

### Phase B — 업로드 & 저장 (반나절)
- ☐ 업로드 폼 → 파일 형식/용량 검증 → Object Storage 업로드
- ☐ lecture 레코드 생성 (status=pending)
- **완료 기준**: 업로드한 파일이 Object Storage에 보인다

### Phase C — STT 연동 (핵심, 1일)
- ☐ CLOVA Speech에 Object Storage URL 제출 → 폴링 → 결과 수신
- ☐ 먼저 **독립 스크립트**로 1분 샘플 STT 성공시키기 (R7 인증 확인)
- ☐ 그 다음 BackgroundTasks에 통합
- **완료 기준**: 업로드 → 잠시 후 transcript+타임스탬프가 DB에 저장

### Phase D — PDF 매칭 (1일)
- ☐ PyMuPDF로 슬라이드별 텍스트 추출 (이미지면 CLOVA OCR 폴백)
- ☐ 단조 정렬 + TF-IDF 매칭 → notes 섹션 생성
- ☐ 매칭 안 된 구간 → "기타 설명"
- **완료 기준**: 콘솔에 "슬라이드 N ↔ 구간 mm:ss~mm:ss" 가 출력

### Phase E — 요약 & 문제생성 (반나절)
- ☐ HyperCLOVA X로 섹션별 요약 → notes.summary
- ☐ 연습문제 생성 → questions 저장
- ☐ (HyperCLOVA X 막히면 Claude API 폴백)
- **완료 기준**: 결과 페이지에 요약 + 문제가 보인다

### Phase F — 결과 UI & 복습 (반나절)
- ☐ 섹션별 노트 렌더링
- ☐ 연습문제 정답 토글 + 채점 + 틀린 문제 복습
- ☐ 처리중 polling 화면 + 실패 시 재시도 버튼
- **완료 기준**: 업로드부터 복습까지 전체 흐름이 끊김 없이 동작

### Phase G — 배포 & 마무리 (반나절)
- ☐ Uvicorn + Nginx + systemd 등록
- ☐ (선택) 도메인 + Let's Encrypt SSL
- ☐ 보안 체크리스트 점검 (설계문서 8번)
- ☐ README: 아키텍처 다이어그램 + 스크린샷 + "쓴 NCP 서비스와 이유"

---

## ✅ STEP 3 — 포트폴리오 마감 포인트
- ☐ 아키텍처 다이어그램 (어떤 NCP 서비스를 어디에 썼는지)
- ☐ 데모 영상 또는 라이브 데모 URL
- ☐ "왜 이 기술을 선택했나" 한 문단씩 (특히 NCP API 활용 강조)
- ☐ 한계와 향후 개선점 솔직하게 (매칭 정확도 등)

---

## 🚨 다음 주에 막히면 우선 의심할 것 (Top 5)
1. **접속/연결 안 됨** → ACG 포트 설정 (R2)
2. **CLOVA Speech 인증 실패** → 별도 invoke URL/secret 맞는지 (R7)
3. **HyperCLOVA X 못 씀** → 사용 신청 승인됐는지 / Claude 폴백 (R1)
4. **매칭 결과 없음** → PDF가 이미지형인지 → OCR 폴백 (R4)
5. **비용 걱정** → 짧은 샘플로만 반복 테스트 (R3)

---

## 다음 단계 (✅ 완료됨)
`/superpowers:writing-plans` 로 Phase별 상세 구현 계획서 작성 완료.
→ 결과물: `../plans/2026-05-31-lecnote.md` (Task 0~14, TDD 스텝 단위)
다음 주 실행 순서는 `START_HERE.md` 참고.
