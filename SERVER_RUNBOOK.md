# LecNote — 서버 운영 런북

> 서버 주소, 계정명, 키 경로, 비밀번호, API 키는 이 파일에 직접 쓰지 않는다.
> 실제 접속 정보는 로컬 `.env` 또는 보안 채널에서 관리한다.

---

## 서버 구성

| 항목 | 내용 |
|------|------|
| 인프라 | NCP Server `s4-g3a` (4vCPU / 8GB, Ubuntu) |
| 앱 포트 | **8000** (uvicorn) |
| 리버스 프록시 | Nginx (80 / 443 → 8000) |
| DB | Cloud DB for MySQL (포트 3306, VPC 내부) |
| 프로세스 관리 | systemd (`lecnote.service`) |
| 앱 경로 | `/home/ubuntu/lecnote` (서버 기준) |

---

## ACG 포트 확인 목록

배포 전 NCP 콘솔 > ACG에서 인바운드 규칙 확인:

| 포트 | 용도 | 필수 여부 |
|------|------|-----------|
| 22 | SSH | ✅ 필수 |
| 80 | HTTP (Nginx) | ✅ 필수 |
| 443 | HTTPS (Nginx) | 권장 |
| 8000 | uvicorn (직접 접근, 개발용) | 개발 시만 |
| 3306 | MySQL (VPC 내부 → 외부 불필요) | ❌ 외부 차단 |

---

## 서버 환경변수 목록 (`.env` 기준)

서버 배포 시 아래 변수가 모두 서버 `.env`에 설정되어 있어야 한다.

```
# DB — 서버에서는 반드시 MySQL URL 사용 (SQLite 아님)
DATABASE_URL=mysql+pymysql://...

# 인증
JWT_SECRET=
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# NCP Object Storage
NCP_ACCESS_KEY=
NCP_SECRET_KEY=
OBJECT_STORAGE_ENDPOINT=https://kr.object.ncloudstorage.com
OBJECT_STORAGE_REGION=kr-standard
OBJECT_STORAGE_BUCKET=lecnote

# CLOVA Speech
CLOVA_SPEECH_INVOKE_URL=
CLOVA_SPEECH_SECRET=

# CLOVA Studio (HyperCLOVA X)
CLOVA_STUDIO_API_KEY=
CLOVA_STUDIO_REQUEST_ID=

# CLOVA OCR (이번 배포 신규 추가)
CLOVA_OCR_INVOKE_URL=
CLOVA_OCR_SECRET=

# 파일 크기 제한
MAX_AUDIO_MB=100
MAX_PDF_MB=20
```

> ⚠️ `DATABASE_URL`이 SQLite로 남아 있으면 재시작 시 데이터 유실. 반드시 MySQL로 확인.

---

## 배포 절차

### 1. SSH 접속
```bash
ssh -i [키파일경로] ubuntu@[공인IP]
```

### 2. 앱 디렉터리 이동
```bash
cd /home/ubuntu/lecnote
```

### 3. 코드 업데이트
```bash
git pull origin master
```

### 4. 서버 `.env` 확인 (신규 변수 추가 여부)
```bash
# 이번 배포 추가 항목 확인
grep CLOVA_OCR .env
# 없으면 nano .env 로 직접 추가
```

### 5. 의존성 설치
```bash
.venv/bin/pip install -r requirements.txt
# 또는 venv 활성화 후: pip install -r requirements.txt
```

### 6. 서비스 재시작
```bash
sudo systemctl restart lecnote
sudo systemctl status lecnote    # active (running) 확인
```

### 7. 로그 확인
```bash
sudo journalctl -u lecnote -n 50 --no-pager
```

---

## 롤백 절차

```bash
cd /home/ubuntu/lecnote
git log --oneline -5            # 이전 커밋 해시 확인
git checkout [이전커밋해시]
sudo systemctl restart lecnote
sudo systemctl status lecnote
```

---

## DB 마이그레이션

신규 테이블/컬럼 추가 시:
```bash
cd /home/ubuntu/lecnote
.venv/bin/python -m app.db.init_db
```

> `create_all`은 기존 테이블을 건드리지 않음 — 새 컬럼은 Alembic 또는 수동 ALTER 필요.

---

## 배포 전 체크리스트

- [ ] 로컬 테스트 통과 확인
- [ ] `.env`에 비밀값 하드코딩 없음 확인
- [ ] ACG 포트 정상 오픈 확인 (22 / 80 / 443)
- [ ] 서버 `.env`에 `DATABASE_URL` = MySQL (SQLite 아님)
- [ ] 서버 `.env`에 신규 변수 추가: `CLOVA_OCR_INVOKE_URL`, `CLOVA_OCR_SECRET`
- [ ] DB 신규 컬럼 마이그레이션 (최초 배포 시):
  ```sql
  ALTER TABLE notes ADD COLUMN slide_text TEXT;
  ALTER TABLE notes ADD COLUMN slide_image_key VARCHAR(500) DEFAULT '';
  ALTER TABLE notes ADD COLUMN memo TEXT;
  ```
- [ ] `pypdfium2` 의존성 설치 확인 (`pip install -r requirements.txt`)
- [ ] `git pull` 후 `systemctl status lecnote` → active 확인
- [ ] 브라우저로 `/` 접속 → 로그인 화면 렌더링 확인
