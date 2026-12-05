"""Gemini request budget. These tests do not call the network or a database."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from uuid import uuid4

import pytest
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.assistant.configuration import ProviderFailure
from apps.assistant.dispatch import tool_contracts
from apps.assistant.provider import FunctionCall, ModelTurn, ProviderCallError
from apps.assistant.turns import _model_declarations, _reply

_OFFERED = frozenset(
    {
        "search_sales",
        "search_class_occurrences",
        "search_bookings",
        "search_members",
        "search_payments",
        "create_member",
        "create_payment",
        "approve_payment",
    }
)


def _message(role: str, body: str) -> SimpleNamespace:
    return SimpleNamespace(role=role, body=body)


def _saved(**kwargs: object) -> SimpleNamespace:
    body = kwargs["body"]
    assert isinstance(body, str)
    return SimpleNamespace(
        id=uuid4(),
        role=kwargs["role"],
        body=body,
        created_at=datetime.now(UTC),
    )


def _call(name: str, arguments: dict[str, object] | None = None, text: str = "") -> ModelTurn:
    args = arguments or {}
    parts: list[dict[str, object]] = []
    if text:
        parts.append({"text": text})
    parts.append({"functionCall": {"name": name, "args": args}})
    return ModelTurn(text, (FunctionCall(name, args),), tuple(parts))


def _text(body: str) -> ModelTurn:
    return ModelTurn(body, (), ({"text": body},))


def _names(declarations: object) -> set[str]:
    assert isinstance(declarations, list)
    return {
        item["name"]
        for item in declarations
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }


def _responses(contents: object) -> list[dict[str, object]]:
    found: list[dict[str, object]] = []
    if not isinstance(contents, list):
        return found
    for item in contents:
        if not isinstance(item, dict):
            continue
        parts = item.get("parts")
        if not isinstance(parts, list):
            continue
        for part in parts:
            if isinstance(part, dict) and "functionResponse" in part:
                found.append(part)
    return found


def _install(
    monkeypatch: pytest.MonkeyPatch,
    *,
    staff_text: str,
    generate: object,
    handle: object | None = None,
) -> None:
    history = [_message("staff", staff_text)]
    monkeypatch.setattr("apps.assistant.turns._waiting", lambda *_args, **_kwargs: None)
    monkeypatch.setattr("apps.assistant.turns._history", lambda *_args, **_kwargs: history)
    monkeypatch.setattr("apps.assistant.turns._offered", lambda _request: _OFFERED)
    monkeypatch.setattr(
        "apps.assistant.turns.assistant_context",
        lambda *_args, **_kwargs: "Live gym brief\nGym: Test.",
    )
    monkeypatch.setattr("apps.assistant.turns.assistant_full_access", lambda _request: False)
    monkeypatch.setattr("apps.assistant.turns.append_message", _saved)
    monkeypatch.setattr("apps.assistant.turns.load_state", lambda *_args, **_kwargs: {})
    monkeypatch.setattr(
        "apps.assistant.turns.remember_sale_package", lambda *_args, **_kwargs: None
    )
    monkeypatch.setattr("apps.assistant.turns.save_state", lambda *_args, **_kwargs: None)
    monkeypatch.setattr("apps.assistant.turns.generate_content", generate)
    if handle is not None:
        monkeypatch.setattr("apps.assistant.turns._handle_call", handle)


def _run() -> dict[str, object]:
    return _reply(
        request=cast(Request, SimpleNamespace(permission_codes=frozenset())),
        view=APIView(),
        gym=cast(object, SimpleNamespace(id=uuid4(), currency="THB")),  # type: ignore[arg-type]
        actor=cast(object, SimpleNamespace(id=uuid4())),  # type: ignore[arg-type]
        conversation=cast(object, SimpleNamespace(id=uuid4())),  # type: ignore[arg-type]
        instruction="You are the gym assistant.",
        cue="",
        provider_fallback="The assistant is unavailable.",
    )


def test_a_lookup_still_offers_write_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[set[str]] = []

    def generate(**kwargs: object) -> ModelTurn:
        seen.append(_names(kwargs["declarations"]))
        if _responses(kwargs["contents"]):
            return _text("I still need the member and the amount.")
        return _call("create_payment")

    def handle(**kwargs: object) -> tuple[None, dict[str, object]]:
        assert kwargs["name"] == "create_payment"
        return None, {"error": "missing_fields", "fields": ["amount"]}

    _install(monkeypatch, staff_text="List payments", generate=generate, handle=handle)
    result = _run()

    assert seen
    assert seen[0] == {"select_workflow", "cancel_pending_confirmation"}
    assert "create_payment" in seen[-1]
    assert "search_payments" in seen[-1]
    assert result["pending_confirmation"] is None
    assert result["message"]["body"] == "What amount?"


def test_a_write_request_keeps_write_declarations_and_the_confirmation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[set[str]] = []

    def generate(**kwargs: object) -> ModelTurn:
        seen.append(_names(kwargs["declarations"]))
        if not _responses(kwargs["contents"]):
            return _call("search_members", {"query": "Ada"})
        return _call(
            "create_member",
            {"first_name": "Ada", "last_name": "Lovelace"},
            text="Review the change before confirming.",
        )

    def handle(**kwargs: object) -> tuple[dict[str, object] | None, dict[str, object]]:
        name = kwargs["name"]
        if name == "search_members":
            return None, {"result": {"results": [{"member_number": "MEM-1", "status": "ACTIVE"}]}}
        if name == "create_member":
            return (
                {
                    "summary": "Create a member.",
                    "tool_name": "Create a member",
                    "step_id": "step",
                    "goal_id": "goal",
                },
                {"status": "confirmation_required", "summary": "Create a member."},
            )
        return None, {"error": "unknown_tool"}

    _install(monkeypatch, staff_text="Add Ada Lovelace", generate=generate, handle=handle)
    result = _run()

    assert len(seen) == 2
    assert "create_member" in seen[1]
    assert "search_members" in seen[1]
    assert result["pending_confirmation"] is not None
    assert result["message"]["body"] == (
        "Review the change before confirming. That change is not saved until you confirm."
    )
    folded = str(result["message"]["body"]).casefold()
    assert "not saved" in folded
    assert "is saved" not in folded
    assert "was saved" not in folded


def test_a_saved_change_follow_up_still_receives_write_declarations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[set[str]] = []

    def generate(**kwargs: object) -> ModelTurn:
        seen.append(_names(kwargs["declarations"]))
        instruction = kwargs["system_instruction"]
        assert isinstance(instruction, str)
        assert "previous change is saved" in instruction
        return _text("The member is saved.")

    _install(monkeypatch, staff_text="Add Ada Lovelace", generate=generate)
    monkeypatch.setattr(
        "apps.assistant.turns.load_state",
        lambda *_args, **_kwargs: {"active_workflows": "member_registration"},
    )
    result = _reply(
        request=cast(Request, SimpleNamespace(permission_codes=frozenset())),
        view=APIView(),
        gym=cast(object, SimpleNamespace(id=uuid4(), currency="THB")),  # type: ignore[arg-type]
        actor=cast(object, SimpleNamespace(id=uuid4())),  # type: ignore[arg-type]
        conversation=cast(object, SimpleNamespace(id=uuid4())),  # type: ignore[arg-type]
        instruction="You are the gym assistant. The previous change is saved.",
        cue="The change is saved. Continue only if a different step is still required.",
        provider_fallback=None,
        saved=("create_member", {"first_name": "Ada"}),
    )

    assert result is not None
    assert seen and "create_member" in seen[0]
    assert result["message"]["body"] == "The member is saved."
    assert len(seen) == 1


def test_gemini_phrases_a_list_from_the_tool_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"count": 0}

    def generate(**kwargs: object) -> ModelTurn:
        calls["count"] += 1
        if _responses(kwargs["contents"]):
            return _text("One posted sale for 10.00 on 2026-11-12.")
        return _call("search_sales")

    def handle(**kwargs: object) -> tuple[None, dict[str, object]]:
        assert kwargs["name"] == "search_sales"
        return None, {
            "result": {
                "results": [
                    {"status": "POSTED", "total_amount": "10.00", "business_date": "2026-11-12"}
                ]
            }
        }

    _install(monkeypatch, staff_text="List sales", generate=generate, handle=handle)
    result = _run()

    assert calls["count"] == 2
    assert result["message"]["body"] == "One posted sale for 10.00 on 2026-11-12."
    assert result["pending_confirmation"] is None


def test_gemini_combines_several_reads_before_answering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []

    def generate(**kwargs: object) -> ModelTurn:
        answered = _responses(kwargs["contents"])
        if len(answered) >= 2:
            return _text("Yoga is SCHEDULED. MEM-000101 is BOOKED.")
        if not answered:
            calls.append("search_class_occurrences")
            return _call("search_class_occurrences")
        calls.append("search_bookings")
        return _call("search_bookings")

    def handle(**kwargs: object) -> tuple[None, dict[str, object]]:
        name = kwargs["name"]
        if name == "search_class_occurrences":
            return None, {"result": {"results": [{"name": "Yoga", "status": "SCHEDULED"}]}}
        if name == "search_bookings":
            return None, {
                "result": {
                    "results": [{"member_number": "MEM-000101", "status": "BOOKED"}],
                }
            }
        return None, {"error": "unknown_tool"}

    _install(monkeypatch, staff_text="List classes and bookings", generate=generate, handle=handle)
    result = _run()

    assert calls == ["search_class_occurrences", "search_bookings"]
    assert result["message"]["body"] == "Yoga is SCHEDULED. MEM-000101 is BOOKED."


def test_a_single_record_read_still_asks_the_model_to_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"count": 0}

    def generate(**kwargs: object) -> ModelTurn:
        calls["count"] += 1
        if _responses(kwargs["contents"]):
            return _text("MEM-000101 is active.")
        return _call("search_members", {"query": "MEM-000101"})

    def handle(**_kwargs: object) -> tuple[None, dict[str, object]]:
        return None, {"result": {"results": [{"member_number": "MEM-000101", "status": "ACTIVE"}]}}

    _install(
        monkeypatch,
        staff_text="What is member MEM-000101's phone",
        generate=generate,
        handle=handle,
    )
    result = _run()

    assert calls["count"] == 2
    assert result["message"]["body"] == "MEM-000101 is active."


def test_declarations_keep_authorized_reads_and_writes() -> None:
    contracts = tool_contracts()
    modules = frozenset({"payments", "members", "retail", "classes", "finance"})
    lookup = _names(_model_declarations(_OFFERED, contracts, modules))
    change = _names(_model_declarations(_OFFERED, contracts, modules))
    assert lookup == change
    assert "search_payments" in lookup
    assert "create_payment" in lookup
    assert "approve_payment" in lookup
    assert "create_member" in lookup
    assert "search_members" in lookup


def test_a_skipped_read_is_not_run_and_an_invention_is_not_shown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called: list[str] = []

    def generate(**_kwargs: object) -> ModelTurn:
        return _text("Hla Hla paid 99999 on 1999-01-01.")

    def handle(**kwargs: object) -> tuple[None, dict[str, object]]:
        name = kwargs["name"]
        assert isinstance(name, str)
        called.append(name)
        return None, {"result": {"results": [{"total_amount": "10.00", "status": "POSTED"}]}}

    _install(monkeypatch, staff_text="List payments", generate=generate, handle=handle)
    result = _run()

    assert called == []
    body = str(result["message"]["body"])
    assert body == "No stored record matches that."
    assert "99999" not in body
    assert "Hla" not in body
    assert "1999-01-01" not in body
    assert result["pending_confirmation"] is None


def test_invented_person_with_no_matching_rows_is_not_shown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invented = "Invented Person paid 99999 on 1999-01-01."

    def generate(**kwargs: object) -> ModelTurn:
        if _responses(kwargs["contents"]):
            return _text(invented)
        return _call("search_members", {})

    def handle(**_kwargs: object) -> tuple[None, dict[str, object]]:
        return None, {"result": {"results": []}}

    _install(monkeypatch, staff_text="Search members.", generate=generate, handle=handle)
    english = str(_run()["message"]["body"])
    assert english == "No stored record matches that."
    for hidden in ("Invented Person", "99999", "1999-01-01"):
        assert hidden not in english

    _install(monkeypatch, staff_text="အဖွဲ့ဝင် စာရင်း ရှာ", generate=generate, handle=handle)
    burmese = str(_run()["message"]["body"])
    assert burmese == "သိမ်းထားတဲ့ မှတ်တမ်း မတွေ့ပါ။"
    assert "Invented Person" not in burmese
    assert "99999" not in burmese
    assert "1999-01-01" not in burmese


def test_a_benefit_question_does_not_dump_the_member_list(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def generate(**kwargs: object) -> ModelTurn:
        if _responses(kwargs["contents"]):
            return _text("အကျိုးက 99999 ဖြစ်ပြီး 1999-01-01 က စတယ်။")
        return _call("search_members", {})

    def handle(**_kwargs: object) -> tuple[None, dict[str, object]]:
        return None, {
            "result": {
                "results": [
                    {
                        "first_name": "Aung",
                        "last_name": "Aung",
                        "join_date": "2026-12-02",
                        "member_number": "MEM-000008",
                        "status": "ACTIVE",
                    }
                ]
            }
        }

    _install(monkeypatch, staff_text="ဘာအကျိုးရလဲ?", generate=generate, handle=handle)
    body = str(_run()["message"]["body"])

    assert "သိမ်းထားတဲ့ မှတ်တမ်း" not in body
    assert "MEM-000008" not in body
    assert "99999" not in body
    assert "plan" in body


def test_a_registration_request_asks_for_the_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def generate(**kwargs: object) -> ModelTurn:
        if _responses(kwargs["contents"]):
            return _text("Hla Hla ကို 1999-01-01 မှာ သွင်းမယ်။")
        return _call("search_members", {})

    def handle(**_kwargs: object) -> tuple[None, dict[str, object]]:
        return None, {"result": {"results": []}}

    for staff_text in ("အသစ်သွင်းပေး", "member စာရင်းသွင်းပေး"):
        _install(monkeypatch, staff_text=staff_text, generate=generate, handle=handle)
        body = str(_run()["message"]["body"])
        assert "မတွေ့ပါ" not in body
        assert "နာမည်" in body
        assert "Hla" not in body
        assert "1999-01-01" not in body


def test_a_provider_failure_does_not_run_a_keyword_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called: list[str] = []

    def generate(**_kwargs: object) -> ModelTurn:
        raise ProviderCallError(ProviderFailure.PROVIDER)

    def handle(**kwargs: object) -> tuple[None, dict[str, object]]:
        name = kwargs["name"]
        assert isinstance(name, str)
        called.append(name)
        return None, {"result": {"results": [{"total_amount": "10.00"}]}}

    _install(monkeypatch, staff_text="List payments", generate=generate, handle=handle)
    result = _run()

    assert called == []
    body = str(result["message"]["body"])
    assert "10.00" not in body
    assert "unavailable" in body.casefold()


def test_the_step_limit_stops_without_claiming_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"count": 0}

    def generate(**_kwargs: object) -> ModelTurn:
        calls["count"] += 1
        return _call("search_members", {"query": "Ada"})

    def handle(**_kwargs: object) -> tuple[None, dict[str, object]]:
        return None, {"result": {"results": [{"member_number": "MEM-1", "status": "ACTIVE"}]}}

    _install(monkeypatch, staff_text="Find Ada", generate=generate, handle=handle)
    monkeypatch.setattr("apps.assistant.turns.max_steps", lambda: 4)
    result = _run()

    assert calls["count"] == 5
    body = str(result["message"]["body"])
    assert "MEM-1" in body
    assert "ACTIVE" in body
    assert result["pending_confirmation"] is None
    assert "saved" not in body.casefold()
