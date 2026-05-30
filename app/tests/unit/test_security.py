"""Unit tests for security utilities."""
import pytest
from jose import JWTError

from app.core.security import (
    create_access_token,
    create_email_verification_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    plain = "SecurePass1!"
    hashed = hash_password(plain)
    assert hashed != plain
    assert verify_password(plain, hashed)
    assert not verify_password("WrongPass", hashed)


def test_create_and_decode_access_token():
    token = create_access_token("user-123", extra={"role": "shop_owner"})
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"
    assert payload["role"] == "shop_owner"
    assert "jti" in payload
    assert "exp" in payload


def test_create_and_decode_refresh_token():
    token = create_refresh_token("user-456")
    payload = decode_token(token)
    assert payload["sub"] == "user-456"
    assert payload["type"] == "refresh"


def test_email_verification_token():
    token = create_email_verification_token("user@example.com")
    payload = decode_token(token)
    assert payload["sub"] == "user@example.com"
    assert payload["type"] == "email_verification"
    assert payload["purpose"] == "email_verification"


def test_password_reset_token():
    token = create_password_reset_token("reset@example.com")
    payload = decode_token(token)
    assert payload["sub"] == "reset@example.com"
    assert payload["type"] == "password_reset"


def test_decode_invalid_token_raises():
    with pytest.raises(JWTError):
        decode_token("invalid.token.here")


def test_tokens_are_unique():
    t1 = create_access_token("user-1")
    t2 = create_access_token("user-1")
    p1 = decode_token(t1)
    p2 = decode_token(t2)
    assert p1["jti"] != p2["jti"]
