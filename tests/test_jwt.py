#unit tests for token create/verify

import pytest
from datetime import timedelta
from jose import JWTError
from app.core.jwt import (
    create_access_token, create_refresh_token,
    decode_token, verify_token_type,
)
 
 
def test_create_access_token_contains_subject():
    token = create_access_token(subject=42)
    payload = decode_token(token)
    assert payload["sub"] == "42"
    assert payload["type"] == "access"
 
 
def test_create_refresh_token_contains_subject():
    token = create_refresh_token(subject=99)
    payload = decode_token(token)
    assert payload["sub"] == "99"
    assert payload["type"] == "refresh"
 
 
def test_verify_access_token_returns_subject():
    token = create_access_token(subject=7)
    result = verify_token_type(token, "access")
    assert result == "7"
 
 
def test_verify_wrong_type_returns_none():
    access = create_access_token(subject=1)
    assert verify_token_type(access, "refresh") is None
 
 
def test_verify_expired_token_returns_none():
    token = create_access_token(subject=1, expires_delta=timedelta(seconds=-1))
    assert verify_token_type(token, "access") is None
 
 
def test_decode_invalid_token_raises():
    with pytest.raises(JWTError):
        decode_token("not.a.valid.token")