from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.core import signing
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.http import Http404
from rest_framework.exceptions import ValidationError

from apps.cashbook.models import CashSession, CashTransaction
from apps.tenants.models import GymMembership, Permission, Role

_SESSION_SALT = "cash-session-list"
_TRANSACTION_SALT = "cash-transaction-list"
_CURSOR_MAX_AGE = 24 * 60 * 60
_RECEPTION_KEY = "RECEPTIONIST"


def holds_protected_role(*, gym_id: UUID, membership_id: UUID, role_key: str) -> bool:
    """True when an active assignment is the protected template for ``role_key``."""

    return Role.objects.filter(
        gym_id=gym_id,
        is_active=True,
        key=role_key,
        source_template__key=role_key,
        gymmembershiprole__gym_id=gym_id,
        gymmembershiprole__gym_membership_id=membership_id,
    ).exists()


def reception_record_scope_applies(*, gym_id: UUID, membership_id: UUID) -> bool:
    """True when reception limits hide other people's rows and posted or void rows.

    A protected owner or manager keeps the gym-wide read, including when that
    membership also holds the protected receptionist role.
    """

    if not holds_protected_role(
        gym_id=gym_id, membership_id=membership_id, role_key=_RECEPTION_KEY
    ):
        return False
    return not (
        holds_protected_role(gym_id=gym_id, membership_id=membership_id, role_key="OWNER")
        or holds_protected_role(gym_id=gym_id, membership_id=membership_id, role_key="MANAGER")
    )


def restricts_to_own_sessions(
    *,
    gym_id: UUID,
    membership_id: UUID,
    permission_code: str,
) -> bool:
    """True when a receptionist may only close or adjust a till they opened.

    Viewing a cash session is gym-wide for anyone with ``cashbook.view``.
    A protected owner or manager may close any open till in the gym, including
    when that membership also holds the receptionist role. A receptionist
    without owner or manager may close only the till they opened. Manual
    adjustment stays on that own till. A protected owner may adjust any open
    till, so ``cashbook.adjust`` does not apply this limit to the owner.
    """

    if permission_code in ("", "cashbook.view"):
        return False
    if not holds_protected_role(
        gym_id=gym_id,
        membership_id=membership_id,
        role_key=_RECEPTION_KEY,
    ):
        return False
    if permission_code == "cashbook.reconcile" and (
        holds_protected_role(gym_id=gym_id, membership_id=membership_id, role_key="OWNER")
        or holds_protected_role(gym_id=gym_id, membership_id=membership_id, role_key="MANAGER")
    ):
        return False
    return not (
        permission_code == "cashbook.adjust"
        and holds_protected_role(
            gym_id=gym_id,
            membership_id=membership_id,
            role_key="OWNER",
        )
    )


def membership_has_permission(*, membership: GymMembership, code: str) -> bool:
    return Permission.objects.filter(
        code=code,
        is_active=True,
        rolepermission__gym_id=membership.gym_id,
        rolepermission__role__is_active=True,
        rolepermission__role__gymmembershiprole__gym_membership=membership,
    ).exists()


def cash_activity_exists() -> Q:
    """True when money outside an empty closed till still points at the session."""

    from apps.expenses.models import Expense
    from apps.members.models import Payment
    from apps.salaries.models import StaffSalaryLine
    from apps.sales.models import RetailReturn
    from apps.trainers.models import PTCommissionPayment

    session_id = OuterRef("pk")
    gym_id = OuterRef("gym_id")
    return (
        Exists(CashTransaction.objects.filter(gym_id=gym_id, cash_session_id=session_id))
        | Exists(Payment.objects.filter(gym_id=gym_id, cash_session_id=session_id))
        | Exists(Expense.objects.filter(gym_id=gym_id, cash_session_id=session_id))
        | Exists(RetailReturn.objects.filter(gym_id=gym_id, cash_session_id=session_id))
        | Exists(StaffSalaryLine.objects.filter(gym_id=gym_id, cash_session_id=session_id))
        | Exists(PTCommissionPayment.objects.filter(gym_id=gym_id, cash_session_id=session_id))
    )


def annotate_cash_activity(queryset: QuerySet[CashSession]) -> QuerySet[CashSession]:
    return queryset.annotate(has_cash_activity=cash_activity_exists())


def visible_sessions(
    *,
    gym_id: UUID,
    actor: GymMembership,
    permission_code: str,
) -> QuerySet[CashSession]:
    queryset = CashSession.objects.filter(gym_id=gym_id)
    if restricts_to_own_sessions(
        gym_id=gym_id,
        membership_id=actor.id,
        permission_code=permission_code,
    ):
        queryset = queryset.filter(opened_by_membership_id=actor.id)
    return annotate_cash_activity(queryset)


def get_visible_session(
    *,
    gym_id: UUID,
    actor: GymMembership,
    session_id: UUID,
    permission_code: str,
) -> CashSession:
    session = (
        visible_sessions(
            gym_id=gym_id,
            actor=actor,
            permission_code=permission_code,
        )
        .filter(id=session_id)
        .first()
    )
    if session is None:
        raise Http404
    return session


def page_cash_sessions(
    *,
    gym_id: UUID,
    actor: GymMembership,
    status: str,
    register_code: str,
    business_date: date | None,
    limit: int,
    after: str,
) -> tuple[list[CashSession], dict[str, Any]]:
    scope = {
        "gym_id": str(gym_id),
        "actor_membership_id": str(actor.id),
        "status": status,
        "register_code": register_code,
        "business_date": "" if business_date is None else business_date.isoformat(),
        "limit": str(limit),
        "ordering": "created_at DESC, id DESC",
    }
    queryset = visible_sessions(
        gym_id=gym_id,
        actor=actor,
        permission_code="cashbook.view",
    )
    if status:
        queryset = queryset.filter(status=status)
    if register_code:
        queryset = queryset.filter(register_code=register_code)
    if business_date is not None:
        queryset = queryset.filter(business_date=business_date)
    queryset = queryset.order_by("-created_at", "-id")
    return _page_time(
        queryset,
        after=after,
        limit=limit,
        scope=scope,
        salt=_SESSION_SALT,
        time_attr="created_at",
    )


def page_cash_transactions(
    *,
    gym_id: UUID,
    actor: GymMembership,
    cash_session_id: UUID | None,
    business_date: date | None,
    source_type: str,
    direction: str,
    sort: str,
    search: str = "",
    limit: int,
    after: str,
) -> tuple[list[CashTransaction], dict[str, Any]]:
    if cash_session_id is not None:
        get_visible_session(
            gym_id=gym_id,
            actor=actor,
            session_id=cash_session_id,
            permission_code="cashbook.view",
        )
    scope = {
        "gym_id": str(gym_id),
        "actor_membership_id": str(actor.id),
        "cash_session_id": "" if cash_session_id is None else str(cash_session_id),
        "business_date": "" if business_date is None else business_date.isoformat(),
        "source_type": source_type,
        "direction": direction,
        "sort": "amount" if sort == "amount" else "recent",
        "search": search,
        "limit": str(limit),
        "ordering": "amount DESC, id DESC" if sort == "amount" else "occurred_at DESC, id DESC",
    }
    visible = visible_sessions(gym_id=gym_id, actor=actor, permission_code="cashbook.view")
    queryset = CashTransaction.objects.filter(gym_id=gym_id, cash_session__in=visible)
    if cash_session_id is not None:
        queryset = queryset.filter(cash_session_id=cash_session_id)
    if business_date is not None:
        queryset = queryset.filter(business_date=business_date)
    if source_type:
        queryset = queryset.filter(source_type=source_type)
    if direction:
        queryset = queryset.filter(direction=direction)
    if search:
        from apps.members.models import Payment
        from apps.members.normalization import member_lookup_q

        text = search.strip()
        matched_payments = Payment.objects.filter(gym_id=gym_id).filter(
            member_lookup_q(search, prefix="member")
        )
        queryset = queryset.filter(
            Q(description__icontains=text)
            | Q(reason__icontains=text)
            | Q(
                source_type=CashTransaction.SourceType.PAYMENT,
                source_id__in=matched_payments.values("id"),
            )
        )
    if sort == "amount":
        queryset = queryset.order_by("-amount", "-id")
        page, meta = _page_amount(
            queryset, after=after, limit=limit, scope=scope, salt=_TRANSACTION_SALT
        )
    else:
        queryset = queryset.order_by("-occurred_at", "-id")
        page, meta = _page_time(
            queryset,
            after=after,
            limit=limit,
            scope=scope,
            salt=_TRANSACTION_SALT,
            time_attr="occurred_at",
        )
    _attach_payers(gym_id, page)
    return page, meta


def _attach_payers(gym_id: UUID, rows: list[CashTransaction]) -> None:
    from apps.members.models import Payment

    payment_ids = [
        row.source_id
        for row in rows
        if row.source_type == CashTransaction.SourceType.PAYMENT and row.source_id is not None
    ]
    payments = {
        payment.id: payment
        for payment in Payment.objects.select_related("member").filter(
            gym_id=gym_id,
            id__in=payment_ids or [uuid.UUID(int=0)],
        )
    }
    for row in rows:
        payment = payments.get(row.source_id) if row.source_id is not None else None
        member = None if payment is None else payment.member
        row.payer_name = "" if member is None else member.display_name  # type: ignore[attr-defined]
        row.payer_number = "" if member is None else member.member_number  # type: ignore[attr-defined]


def _page_amount(
    queryset: QuerySet[Any],
    *,
    after: str,
    limit: int,
    scope: dict[str, str],
    salt: str,
) -> tuple[list[Any], dict[str, Any]]:
    if after:
        loaded = _decode_cursor_fields(after, scope=scope, salt=salt, field="amount")
        try:
            amount = Decimal(str(loaded["amount"]))
        except (ArithmeticError, ValueError) as exc:
            raise ValidationError({"after": ["Invalid cursor."]}) from exc
        row_id = loaded["id"]
        queryset = queryset.filter(Q(amount__lt=amount) | Q(amount=amount, id__lt=row_id))
    rows = list(queryset[: limit + 1])
    has_more = len(rows) > limit
    page = rows[:limit]
    next_after = None
    if has_more and page:
        last = page[-1]
        next_after = signing.dumps(
            {"amount": format(last.amount, "f"), "id": str(last.id), **scope},
            salt=salt,
            compress=True,
        )
    return page, {"has_more": has_more, "next_after": next_after}


def _decode_cursor_fields(
    token: str, *, scope: dict[str, str], salt: str, field: str
) -> dict[str, Any]:
    try:
        loaded = signing.loads(token, salt=salt, max_age=_CURSOR_MAX_AGE)
        if not isinstance(loaded, dict):
            raise signing.BadSignature
        if set(loaded) != set(scope) | {field, "id"}:
            raise signing.BadSignature
        if any(loaded.get(key) != value for key, value in scope.items()):
            raise signing.BadSignature
        loaded["id"] = uuid.UUID(str(loaded["id"]))
    except (signing.BadSignature, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValidationError({"after": ["Invalid cursor."]}) from exc
    return loaded


def _page_time(
    queryset: QuerySet[Any],
    *,
    after: str,
    limit: int,
    scope: dict[str, str],
    salt: str,
    time_attr: str,
) -> tuple[list[Any], dict[str, Any]]:
    if after:
        moment, row_id = _decode_cursor(after, scope=scope, salt=salt)
        queryset = queryset.filter(
            Q(**{f"{time_attr}__lt": moment}) | Q(**{time_attr: moment, "id__lt": row_id})
        )
    rows = list(queryset[: limit + 1])
    has_more = len(rows) > limit
    page = rows[:limit]
    next_after = None
    if has_more and page:
        last = page[-1]
        moment = getattr(last, time_attr)
        next_after = signing.dumps(
            {time_attr: moment.isoformat(), "id": str(last.id), **scope},
            salt=salt,
            compress=True,
        )
    return page, {"has_more": has_more, "next_after": next_after}


def _decode_cursor(token: str, *, scope: dict[str, str], salt: str) -> tuple[datetime, UUID]:
    try:
        loaded = signing.loads(token, salt=salt, max_age=_CURSOR_MAX_AGE)
        if not isinstance(loaded, dict):
            raise signing.BadSignature
        position = {key for key in loaded if key not in {"id"} and key not in scope}
        if set(loaded) != set(scope) | position | {"id"} or len(position) != 1:
            raise signing.BadSignature
        if any(loaded.get(key) != value for key, value in scope.items()):
            raise signing.BadSignature
        time_key = next(iter(position))
        raw_time = loaded[time_key]
        if not isinstance(raw_time, str):
            raise TypeError
        moment = datetime.fromisoformat(raw_time)
        if moment.tzinfo is None:
            raise ValueError
        row_id = uuid.UUID(str(loaded["id"]))
    except (signing.BadSignature, KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValidationError({"after": ["Invalid cursor."]}) from exc
    return moment, row_id
