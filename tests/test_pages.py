from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)


def test_landing_page():
    assert c.get("/").status_code == 200


def test_register_page():
    assert c.get("/register").status_code == 200


def test_upload_page():
    assert c.get("/upload").status_code == 200
