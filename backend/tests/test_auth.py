import pytest

from app.services.auth import hash_password, verify_password


def test_password_hash_is_not_plaintext_and_verifies():
    password = "correct-horse-battery"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong-password", hashed)


def test_password_minimum_length():
    with pytest.raises(ValueError):
        hash_password("short")
