from __future__ import annotations

import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from apps.common.api.exceptions import AppleSignInNotConfigured, AuthenticationFailed
from apps.users.apple_login import verify_apple_id_token

AUDIENCE = "com.gymplatform.member"


def _token(private_key: object, **claims: object) -> str:
    now = int(time.time())
    payload: dict[str, object] = {
        "iss": "https://appleid.apple.com",
        "aud": AUDIENCE,
        "sub": "apple-subject",
        "email": "Ada@Example.test",
        "email_verified": "true",
        "iat": now,
        "exp": now + 300,
    }
    payload.update(claims)
    encoded = jwt.encode(payload, private_key, algorithm="RS256")
    assert isinstance(encoded, str)
    return encoded


def test_apple_token_returns_the_verified_lowercase_email(
    settings: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings.APPLE_SIGN_IN_AUDIENCE = AUDIENCE  # type: ignore[attr-defined]
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(
        "apps.users.apple_login._signing_key",
        lambda token: private_key.public_key(),
    )
    assert verify_apple_id_token(_token(private_key)) == "ada@example.test"
    assert verify_apple_id_token(_token(private_key, email_verified=True)) == "ada@example.test"


def test_apple_token_rejects_an_unverified_or_wrong_audience(
    settings: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings.APPLE_SIGN_IN_AUDIENCE = AUDIENCE  # type: ignore[attr-defined]
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(
        "apps.users.apple_login._signing_key",
        lambda token: private_key.public_key(),
    )
    with pytest.raises(AuthenticationFailed):
        verify_apple_id_token(_token(private_key, email_verified="false"))
    with pytest.raises(AuthenticationFailed):
        verify_apple_id_token(_token(private_key, aud="com.other.app"))
    with pytest.raises(AuthenticationFailed):
        verify_apple_id_token(_token(private_key, iss="https://appleid.example"))


def test_apple_token_does_not_fetch_keys_when_sign_in_is_not_configured(
    settings: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings.APPLE_SIGN_IN_AUDIENCE = ""  # type: ignore[attr-defined]

    def fail(token: str) -> object:
        raise AssertionError(token)

    monkeypatch.setattr("apps.users.apple_login._signing_key", fail)
    with pytest.raises(AppleSignInNotConfigured):
        verify_apple_id_token("header.payload.signature-value")
