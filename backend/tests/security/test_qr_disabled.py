from __future__ import annotations

import os
from uuid import UUID

import pytest
from django.db import transaction
from django.test import override_settings
from rest_framework.test import APIClient

from apps.common.db.tenant_context import set_gym_context
from apps.members.challenge_services import issue_staff_check_in_challenge
from apps.members.device_services import enroll_display_device
from apps.members.models import CheckIn, CheckInChallenge
from apps.members.services import gym_today, link_member_identity
from apps.tenants.models import Gym, GymMembership, Permission, Role, RolePermission
from apps.users.models import User
from tests.security.test_gym_provisioning import enable_recent_mfa
from tests.security.test_memberships import _enable_memberships, _member, _plan, _sale
from tests.security.test_tenant_gym_settings import (
    BFF_SECRET,
    PASSWORD,
    add_staff,
    auth_headers,
    jwt_settings,
    platform_token,
    provision,
    staff_token,
)

pytestmark = [
    pytest.mark.postgresql,
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(
        os.environ.get("RUN_POSTGRESQL_TESTS") != "1",
        reason="Set RUN_POSTGRESQL_TESTS=1 with PostgreSQL migration credentials",
    ),
]


def _staff() -> APIClient:
    client = APIClient()
    client.defaults["HTTP_X_GYM_BFF_SECRET"] = BFF_SECRET
    return client


def _assert_qr_disabled(response: object, *hidden: str) -> None:
    assert response.status_code == 403, response.content
    error = response.json()["error"]
    assert error["code"] == "CHECK_IN_QR_DISABLED"
    assert error["message"] == "Check in at the front desk."
    rendered = response.content.decode()
    for value in hidden:
        assert value not in rendered


def _issue_service(gym: Gym, owner: GymMembership) -> str:
    with transaction.atomic():
        set_gym_context(gym_id=gym.id)
        issued = issue_staff_check_in_challenge(
            gym=gym,
            actor=owner,
            display_location="Front door",
            request_id="qr-disabled-issue",
            ip_address=None,
            user_agent="",
        )
    return issued.payload


@override_settings(**jwt_settings())
def test_qr_routes_reject_after_auth_and_desk_checkout_still_works() -> None:
    client, platform_access = platform_token("qr-off-platform@example.test")
    gym_payload = provision(
        client, platform_access, code="QROFF", owner_email="qr-off-owner@example.test"
    )
    gym = Gym.objects.get(id=gym_payload["gym"]["id"])
    owner = GymMembership.objects.select_related("user").get(
        id=gym_payload["owner"]["gym_membership"]["id"]
    )
    owner.user.set_password(PASSWORD)
    owner.user.save(update_fields=["password"])
    _enable_memberships(gym)
    trainer = add_staff(gym, email="qr-off-trainer@example.test", role_key="TRAINER")
    receptionist = add_staff(gym, email="qr-off-desk@example.test", role_key="RECEPTIONIST")
    api = _staff()
    token = staff_token(owner)
    headers = auth_headers(token)
    member_id = _member(api, headers, first_name="Ada")
    plan_id = _plan(api, headers, code="QROFF", duration_value=14, duration_unit="DAY")
    sale = _sale(
        api,
        headers,
        member_id=member_id,
        plan_id=plan_id,
        start_date=gym_today(gym).isoformat(),
    )
    assert sale.status_code == 201, sale.content
    user = User.objects.create_user("qr-off-ada@example.test", PASSWORD)
    link_member_identity(gym=gym, member_id=UUID(member_id), user=user)
    login = APIClient().post(
        "/api/v1/member-auth/login/",
        {"email": "qr-off-ada@example.test", "password": PASSWORD},
        format="json",
    )
    assert login.status_code == 200, login.content
    member_token = str(login.json()["data"]["access_token"])
    payload = _issue_service(gym, owner)

    anonymous_issue = APIClient().post(
        "/api/v1/check-in-challenges/",
        {"display_location": "Front door"},
        format="json",
    )
    assert anonymous_issue.status_code in {401, 403}
    assert anonymous_issue.json()["error"]["code"] != "CHECK_IN_QR_DISABLED"

    reception_issue = api.post(
        "/api/v1/check-in-challenges/",
        {"display_location": "Front door"},
        format="json",
        **auth_headers(staff_token(receptionist)),
    )
    assert reception_issue.status_code == 403
    assert reception_issue.json()["error"]["code"] == "PERMISSION_DENIED"

    with transaction.atomic():
        set_gym_context(gym_id=gym.id)
        RolePermission.objects.create(
            gym=gym,
            role=Role.objects.get(gym=gym, key="TRAINER"),
            permission=Permission.objects.get(code="checkins.challenge.issue"),
            created_by_membership_id=owner.id,
        )
    trainer_issue = api.post(
        "/api/v1/check-in-challenges/",
        {"display_location": "Front door"},
        format="json",
        **auth_headers(staff_token(trainer)),
    )
    assert trainer_issue.status_code == 404

    owner_issue = api.post(
        "/api/v1/check-in-challenges/",
        {"display_location": "Front door"},
        format="json",
        **headers,
    )
    _assert_qr_disabled(owner_issue, payload)

    member_scan_anon = APIClient().post(
        "/api/v1/member/check-ins/scan/",
        {"payload": payload},
        format="json",
    )
    assert member_scan_anon.status_code in {401, 403}
    assert member_scan_anon.json()["error"]["code"] != "CHECK_IN_QR_DISABLED"
    staff_scan = _staff().post(
        "/api/v1/member/check-ins/scan/",
        {"payload": payload},
        format="json",
        HTTP_AUTHORIZATION=f"Bearer {staff_token(owner)}",
    )
    assert staff_scan.status_code == 401
    member_scan = APIClient().post(
        "/api/v1/member/check-ins/scan/",
        {"payload": payload},
        format="json",
        HTTP_AUTHORIZATION=f"Bearer {member_token}",
    )
    _assert_qr_disabled(member_scan, payload)

    trainer_scan = api.post(
        "/api/v1/trainer/check-ins/scan/",
        {"payload": payload, "member_id": member_id},
        format="json",
        **auth_headers(staff_token(trainer)),
    )
    _assert_qr_disabled(trainer_scan, payload)

    enable_recent_mfa(api, token)
    headers = auth_headers(token)
    display_enroll = api.post(
        "/api/v1/check-in-display-devices/",
        {"label": "Front door", "location": "Lobby"},
        format="json",
        **headers,
    )
    _assert_qr_disabled(display_enroll)

    with transaction.atomic():
        set_gym_context(gym_id=gym.id)
        enrolled = enroll_display_device(
            gym=gym,
            actor=owner,
            label="Front door",
            location="Lobby",
            request_id="qr-disabled-enroll",
            ip_address=None,
            user_agent="",
        )
    listed = api.get("/api/v1/check-in-display-devices/", **headers)
    assert listed.status_code == 200, listed.content
    rotate = api.post(
        f"/api/v1/check-in-display-devices/{enrolled.device.id}/rotate-credential/",
        {},
        format="json",
        **headers,
    )
    _assert_qr_disabled(rotate, enrolled.credential)
    revoke = api.post(
        f"/api/v1/check-in-display-devices/{enrolled.device.id}/revoke/",
        {},
        format="json",
        **headers,
    )
    _assert_qr_disabled(revoke, enrolled.credential)

    unknown_device = APIClient().post(
        "/api/v1/device/check-in-challenges/",
        {},
        format="json",
        HTTP_AUTHORIZATION="Device gms-device:v1:" + ("a" * 24) + "." + ("b" * 43),
    )
    assert unknown_device.status_code == 401
    device_issue = APIClient().post(
        "/api/v1/device/check-in-challenges/",
        {},
        format="json",
        HTTP_AUTHORIZATION=f"Device {enrolled.credential}",
    )
    _assert_qr_disabled(device_issue, enrolled.credential, payload)

    opened = api.post(
        "/api/v1/check-ins/",
        {"member_id": member_id, "note": "desk"},
        format="json",
        **headers,
        HTTP_IDEMPOTENCY_KEY="qr-off-desk-open-0001",
    )
    assert opened.status_code == 201, opened.content
    visit_id = opened.json()["data"]["id"]
    assert opened.json()["data"]["method"] == "MANUAL"
    closed = APIClient().post(
        f"/api/v1/member/check-ins/{visit_id}/check-out/",
        {},
        format="json",
        HTTP_AUTHORIZATION=f"Bearer {member_token}",
    )
    assert closed.status_code == 200, closed.content
    assert closed.json()["data"]["status"] == "CHECKED_OUT"

    with transaction.atomic():
        set_gym_context(gym_id=gym.id)
        assert CheckIn.objects.filter(gym=gym, method=CheckIn.Method.QR).count() == 0
        assert CheckInChallenge.objects.filter(gym=gym).count() == 1
        assert CheckIn.objects.get(id=visit_id).check_out_at is not None
