from app.security import (
    hash_password, verify_password,
    create_access_token, decode_token,
)


def test_password_hash_roundtrip():
    h = hash_password("secret123")
    assert h != "secret123"
    assert verify_password("secret123", h) is True
    assert verify_password("wrong", h) is False


def test_jwt_roundtrip():
    token = create_access_token({"sub": "42"})
    payload = decode_token(token)
    assert payload["sub"] == "42"


def test_jwt_invalid_returns_none():
    assert decode_token("not.a.token") is None
