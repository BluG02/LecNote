from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db


def _client():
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
    return TestClient(app)


def test_register_then_login():
    c = _client()
    r = c.post("/api/register", json={"email": "a@b.com",
                                      "password": "pw123", "name": "Kim"})
    assert r.status_code == 200

    r2 = c.post("/api/login", json={"email": "a@b.com", "password": "pw123"})
    assert r2.status_code == 200
    assert "access_token" in r2.json()


def test_login_wrong_password():
    c = _client()
    c.post("/api/register", json={"email": "x@y.com", "password": "pw", "name": "n"})
    r = c.post("/api/login", json={"email": "x@y.com", "password": "WRONG"})
    assert r.status_code == 401
