"""Member-self QR scan. Staff and platform tokens are not accepted."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.schema import ErrorEnvelopeSerializer
from apps.members.exceptions import reject_qr_check_in
from apps.members.serializers import (
    CheckInEnvelopeSerializer,
    MemberCheckInScanSerializer,
    TrainerCheckInScanSerializer,
)
from apps.users.authentication import MemberJWTAuthentication
from apps.users.permissions import RequiresEntitlements, RequiresPermission
from apps.users.throttling import (
    MemberCheckInScanThrottle,
    TrainerCheckInScanIPThrottle,
    TrainerCheckInScanThrottle,
)


class MemberCheckInScanView(APIView):
    authentication_classes = [MemberJWTAuthentication]
    permission_classes = [IsAuthenticated]
    throttle_classes = [MemberCheckInScanThrottle]

    @extend_schema(
        operation_id="member_check_in_scan",
        request=MemberCheckInScanSerializer,
        responses={
            201: CheckInEnvelopeSerializer,
            400: ErrorEnvelopeSerializer,
            401: ErrorEnvelopeSerializer,
            403: ErrorEnvelopeSerializer,
            409: ErrorEnvelopeSerializer,
            429: ErrorEnvelopeSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        if request.headers.get("Idempotency-Key"):
            raise ValidationError(
                {"Idempotency-Key": ["Idempotency-Key is not accepted for a member check-in scan."]}
            )
        serializer = MemberCheckInScanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reject_qr_check_in()


class RequiresProtectedTrainer(BasePermission):
    """Allow only an active membership that holds the protected TRAINER role.

    A custom role with a similar name does not qualify. Owner or manager on
    the same membership does not replace this requirement.
    """

    def has_permission(self, request: Request, view: APIView) -> bool:
        from apps.trainers.selectors import holds_protected_role

        membership = getattr(request, "gym_membership", None)
        gym = getattr(request, "gym", None)
        if membership is None or gym is None or membership.status != membership.Status.ACTIVE:
            return False
        return bool(
            holds_protected_role(gym_id=gym.id, membership_id=membership.id, role_key="TRAINER")
        )


class TrainerCheckInScanView(APIView):
    permission_classes = [
        IsAuthenticated,
        RequiresPermission,
        RequiresEntitlements,
        RequiresProtectedTrainer,
    ]
    throttle_classes = [TrainerCheckInScanThrottle, TrainerCheckInScanIPThrottle]
    required_permission = "checkins.create"
    required_features = ("members", "memberships")

    @extend_schema(
        operation_id="trainer_check_in_scan",
        request=TrainerCheckInScanSerializer,
        responses={
            201: CheckInEnvelopeSerializer,
            400: ErrorEnvelopeSerializer,
            401: ErrorEnvelopeSerializer,
            403: ErrorEnvelopeSerializer,
            404: ErrorEnvelopeSerializer,
            409: ErrorEnvelopeSerializer,
            429: ErrorEnvelopeSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        if request.headers.get("Idempotency-Key"):
            raise ValidationError(
                {
                    "Idempotency-Key": [
                        "Idempotency-Key is not accepted for a trainer check-in scan."
                    ]
                }
            )
        serializer = TrainerCheckInScanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reject_qr_check_in()
