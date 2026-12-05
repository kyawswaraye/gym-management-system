from __future__ import annotations

import logging
from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException, ErrorDetail
from rest_framework.response import Response

from apps.common.api.error_catalog import (
    translate_error_fields,
    translate_error_text,
    wants_myanmar,
)

logger = logging.getLogger(__name__)


class CodedAPIException(APIException):
    status_code: int = status.HTTP_400_BAD_REQUEST
    default_code = "INVALID_REQUEST"
    default_detail = "The request could not be processed."


class AuthenticationFailed(CodedAPIException):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_code = "AUTHENTICATION_FAILED"
    default_detail = "Authentication credentials are invalid."


class AccessTokenExpired(AuthenticationFailed):
    default_code = "ACCESS_TOKEN_EXPIRED"
    default_detail = "The access token has expired."


class MemberGoogleLoginRejected(CodedAPIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "MEMBER_SIGN_IN_REJECTED"
    default_detail = "This Google account cannot sign in to the member app."


class GoogleSignInNotConfigured(MemberGoogleLoginRejected):
    default_code = "GOOGLE_SIGN_IN_NOT_CONFIGURED"
    default_detail = "Google sign-in is not configured."


class MemberAccountMissing(MemberGoogleLoginRejected):
    default_code = "MEMBER_NOT_FOUND"
    default_detail = "No member account uses this Google email."


class MemberAccountInactive(MemberGoogleLoginRejected):
    default_code = "MEMBER_NOT_ACTIVE"
    default_detail = "This member account is not active."


class MemberAccountAmbiguous(MemberGoogleLoginRejected):
    default_code = "MEMBER_SIGN_IN_AMBIGUOUS"
    default_detail = "This Google email matches more than one active member."


class MemberAccountLinkedElsewhere(MemberGoogleLoginRejected):
    default_code = "MEMBER_ALREADY_LINKED"
    default_detail = "This member account is already linked to a different login."


class GoogleAccountAlreadyLinked(MemberGoogleLoginRejected):
    default_code = "GOOGLE_ACCOUNT_ALREADY_LINKED"
    default_detail = "This Google account is already linked to another member."


class MemberSignInUnavailable(MemberGoogleLoginRejected):
    default_code = "MEMBER_SIGN_IN_UNAVAILABLE"
    default_detail = "This Google account cannot sign in to the member app."


class AppleSignInNotConfigured(MemberGoogleLoginRejected):
    default_code = "APPLE_SIGN_IN_NOT_CONFIGURED"
    default_detail = "Apple sign-in is not configured."


class AppleMemberAccountMissing(MemberAccountMissing):
    default_detail = "No member account uses this Apple email."


class AppleMemberAccountInactive(MemberAccountInactive):
    default_detail = "This member account is not active."


class AppleMemberAccountAmbiguous(MemberAccountAmbiguous):
    default_detail = "This Apple email matches more than one active member."


class AppleMemberAccountLinkedElsewhere(MemberAccountLinkedElsewhere):
    default_detail = "This member account is already linked to a different login."


class AppleAccountAlreadyLinked(GoogleAccountAlreadyLinked):
    default_code = "APPLE_ACCOUNT_ALREADY_LINKED"
    default_detail = "This Apple account is already linked to another member."


class AppleMemberSignInUnavailable(MemberSignInUnavailable):
    default_detail = "This Apple account cannot sign in to the member app."


class RequestRejected(CodedAPIException):
    """Stable 400 for a serializer or query allowlist failure."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "INVALID_REQUEST"
    default_detail = "The request could not be processed."

    def __init__(self, fields: dict[str, list[str]] | None = None) -> None:
        self.error_fields = fields or {}
        super().__init__()


def _flatten_fields(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {}
    return {str(key): value for key, value in data.items()}


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    from rest_framework.views import exception_handler

    response = exception_handler(exc, context)
    request = context.get("request")
    request_id = getattr(request, "request_id", "req_unknown")
    myanmar = wants_myanmar(request)
    if response is None:
        logger.exception("Unhandled API exception", extra={"request_id": request_id}, exc_info=exc)
        return Response(
            {
                "success": False,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": translate_error_text("An internal error occurred.", myanmar=myanmar),
                    "fields": {},
                },
                "request_id": request_id,
            },
            status=500,
        )
    code = "INVALID_REQUEST"
    message = "The request could not be processed."
    fields: dict[str, Any] = {}
    if isinstance(exc, APIException):
        code = str(exc.get_codes())
        if isinstance(exc.detail, ErrorDetail):
            code = str(exc.detail.code).upper()
            message = str(exc.detail)
            extra_fields = getattr(exc, "error_fields", None)
            if isinstance(extra_fields, dict):
                fields = extra_fields
        else:
            fields = _flatten_fields(response.data)
    if myanmar:
        message = translate_error_text(message, myanmar=True)
        fields = translate_error_fields(fields, myanmar=True)
    return Response(
        {
            "success": False,
            "error": {"code": code, "message": message, "fields": fields},
            "request_id": request_id,
        },
        status=response.status_code,
        headers=_exception_headers(exc, response),
    )


def _exception_headers(exc: Exception, response: Response) -> dict[str, str]:
    """Copy DRF headers, then emit Retry-After only for a present integer wait."""

    headers = {str(key): str(value) for key, value in response.headers.items()}
    wait = getattr(exc, "wait", None)
    if isinstance(wait, bool) or (isinstance(wait, int) and wait < 0):
        return {key: value for key, value in headers.items() if key.lower() != "retry-after"}
    if isinstance(wait, int):
        headers = {key: value for key, value in headers.items() if key.lower() != "retry-after"}
        headers["Retry-After"] = str(wait)
    return headers
