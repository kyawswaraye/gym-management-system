import time
from types import SimpleNamespace

import pytest
from django.test import override_settings

from apps.common.api.exceptions import RequestRejected
from apps.tenants.exceptions import MFARequired
from apps.users.mfa import (
    begin_enrollment,
    decrypt_secret,
    encrypt_secret,
    generate_totp_secret,
    session_mfa_recent,
    verify_totp,
)
from apps.users.permissions import RequiresRecentMFA


@override_settings(MFA_ENCRYPTION_KEY="unit-test-encryption-key")
def test_mfa_secret_is_encrypted_and_round_trips() -> None:
    secret = generate_totp_secret()
    encrypted = encrypt_secret(secret)

    assert encrypted != secret
    assert secret not in encrypted
    assert decrypt_secret(encrypted) == secret


def test_totp_accepts_only_current_bounded_window() -> None:
    from apps.users.mfa import _totp

    secret = generate_totp_secret()
    now = int(time.time())
    current = _totp(secret, now // 30)
    stale = _totp(secret, now // 30 - 3)

    assert verify_totp(secret, current, at_time=now)
    assert not verify_totp(secret, stale, at_time=now)
    assert not verify_totp(secret, "not-a-code", at_time=now)


def test_wrong_enrollment_password_is_a_field_error(monkeypatch: pytest.MonkeyPatch) -> None:
    user = SimpleNamespace(
        id="user-id",
        has_usable_password=lambda: True,
        check_password=lambda raw: False,
    )
    monkeypatch.setattr("apps.users.mfa.User.objects.get", lambda **kwargs: user)

    with pytest.raises(RequestRejected) as raised:
        begin_enrollment(user=user, current_password="not-the-password")

    assert raised.value.error_fields == {
        "current_password": ["Current password is incorrect."]
    }


def test_local_development_skips_step_up() -> None:
    request = SimpleNamespace(user=SimpleNamespace(mfa_enabled=False), refresh_session=None)
    with override_settings(MFA_ENFORCED=False):
        assert session_mfa_recent(None) is True
        assert RequiresRecentMFA().has_permission(request, object()) is True


def test_step_up_stays_required_when_mfa_is_enforced() -> None:
    request = SimpleNamespace(user=SimpleNamespace(mfa_enabled=False), refresh_session=None)
    with override_settings(MFA_ENFORCED=True):
        assert session_mfa_recent(None) is False
        with pytest.raises(MFARequired):
            RequiresRecentMFA().has_permission(request, object())
