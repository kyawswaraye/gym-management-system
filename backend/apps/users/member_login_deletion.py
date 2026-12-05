"""Remove the app login for one member without deleting gym records.

The member row, payments, and check-ins stay. Refresh sessions for this member
are revoked and the link is cleared. A passwordless user created for that
login is retired in place when it has no staff membership and no remaining
member link. Platform audit still points at that user, so the row is kept
with a new email and is inactive.
"""

from __future__ import annotations

import uuid

from django.db import connection, transaction

from apps.audit.models import Outcome
from apps.audit.services import write_platform_audit
from apps.common.db.tenant_context import set_gym_context
from apps.members.models import Member
from apps.tenants.models import Gym
from apps.users.member_sessions import revoke_member_sessions
from apps.users.models import User
from apps.users.services import revoke_all_user_sessions


def _retire_passwordless_user(user_id: uuid.UUID) -> bool:
    with connection.cursor() as cursor:
        cursor.execute("SELECT app_retire_passwordless_member_login(%s)", [user_id])
        row = cursor.fetchone()
    return bool(row and row[0])


@transaction.atomic
def delete_member_login(
    *,
    gym: Gym,
    member_id: uuid.UUID,
    request_id: str,
    ip_address: str | None,
    user_agent: str,
) -> None:
    """Unlink this member's login. Gym operational rows are not deleted."""

    set_gym_context(gym_id=gym.id)
    member = Member.objects.select_for_update().get(id=member_id, gym_id=gym.id)
    user_id = member.linked_user_id
    if user_id is None:
        return
    user = User.objects.get(pk=user_id)
    member.linked_user = None
    member.authz_version += 1
    member.save(update_fields=["linked_user", "authz_version", "updated_at"])
    revoke_member_sessions(
        gym_id=gym.id,
        member_id=member.id,
        reason="MEMBER_LOGIN_DELETED",
    )
    write_platform_audit(
        actor=user,
        action="member_auth.login_deleted",
        target_type="Member",
        target_id=member.id,
        target_gym=gym,
        request_id=request_id,
        outcome=Outcome.SUCCESS,
        details={"gym_id": str(gym.id)},
        ip_address=ip_address,
        user_agent=user_agent,
    )
    if _retire_passwordless_user(user_id):
        revoke_all_user_sessions(user_id, reason="MEMBER_LOGIN_DELETED")
