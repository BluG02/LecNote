import io
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.routers import lectures as lec_router


def _client(monkeypatch):
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TS = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override():
        db = TS()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    monkeypatch.setattr(lec_router.storage, "upload_fileobj", lambda f, k: k)
    monkeypatch.setattr(lec_router, "_enqueue", lambda lid: None)
    return TestClient(app)


def _auth(c):
    c.post("/api/register", json={"email": "a@b.com", "password": "pw", "name": "n"})
    t = c.post("/api/login", json={"email": "a@b.com", "password": "pw"}).json()["access_token"]
    return {"Authorization": f"Bearer {t}"}


def test_upload_creates_pending_lecture(monkeypatch):
    c = _client(monkeypatch)
    h = _auth(c)
    r = c.post("/api/lectures", headers=h,
               data={"title": "OS"},
               files={"audio": ("a.mp3", io.BytesIO(b"x"), "audio/mpeg"),
                      "pdf": ("p.pdf", io.BytesIO(b"%PDF"), "application/pdf")})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "pending"

    s = c.get(f"/api/lectures/{body['id']}/status", headers=h)
    assert s.json()["status"] == "pending"


def test_upload_rejects_wrong_audio_type(monkeypatch):
    c = _client(monkeypatch)
    h = _auth(c)
    r = c.post("/api/lectures", headers=h,
               data={"title": "OS"},
               files={"audio": ("a.txt", io.BytesIO(b"x"), "text/plain"),
                      "pdf": ("p.pdf", io.BytesIO(b"%PDF"), "application/pdf")})
    assert r.status_code == 400
