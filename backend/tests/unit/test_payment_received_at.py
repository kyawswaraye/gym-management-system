from __future__ import annotations

from datetime import date, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from rest_framework.exceptions import ValidationError

from apps.members.payment_services import _received_at

_ZONE = ZoneInfo("Asia/Bangkok")
_GYM = SimpleNamespace(timezone="Asia/Bangkok")
_SEVENTH = datetime(2026, 12, 7, 10, 0, tzinfo=_ZONE)


def _freeze_now(monkeypatch: pytest.MonkeyPatch, moment: datetime) -> None:
    monkeypatch.setattr("apps.members.payment_services.timezone.now", lambda: moment)


def test_a_december_6_payment_saved_on_december_7_is_received_at_noon(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _freeze_now(monkeypatch, _SEVENTH)

    received_at = _received_at(gym=_GYM, fields={"business_date": date(2026, 12, 6)})

    assert received_at == datetime(2026, 12, 6, 12, 0, tzinfo=_ZONE)


def test_a_payment_dated_today_keeps_the_current_time(monkeypatch: pytest.MonkeyPatch) -> None:
    _freeze_now(monkeypatch, _SEVENTH)

    received_at = _received_at(gym=_GYM, fields={"business_date": date(2026, 12, 7)})

    assert received_at == _SEVENTH


def test_a_future_business_date_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _freeze_now(monkeypatch, _SEVENTH)

    with pytest.raises(ValidationError) as raised:
        _received_at(gym=_GYM, fields={"business_date": date(2026, 12, 8)})

    assert "business_date" in raised.value.detail
