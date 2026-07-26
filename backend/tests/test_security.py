import uuid

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", hashed)
    assert not verify_password("wrong-password", hashed)


def test_password_hash_is_salted_and_not_plaintext():
    hashed = hash_password("hunter2")
    assert hashed != "hunter2"
    assert hash_password("hunter2") != hashed  # different salt each time


def test_access_token_roundtrip_carries_org_and_role():
    user_id, org_id = uuid.uuid4(), uuid.uuid4()
    token = create_access_token(user_id, org_id, "admin")
    claims = decode_token(token)
    assert claims is not None
    assert claims["sub"] == str(user_id)
    assert claims["org_id"] == str(org_id)
    assert claims["role"] == "admin"
    assert claims["type"] == "access"


def test_refresh_token_has_refresh_type():
    claims = decode_token(create_refresh_token(uuid.uuid4()))
    assert claims["type"] == "refresh"


def test_tampered_token_fails_to_decode():
    token = create_access_token(uuid.uuid4(), uuid.uuid4(), "member")
    tampered = token[:-4] + "abcd"
    assert decode_token(tampered) is None


def test_garbage_token_returns_none():
    assert decode_token("not-a-real-jwt") is None
