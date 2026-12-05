"""Member sign-in from a verified Sign in with Apple identity token.

The email is taken only after Apple signature checks. Account matching is the
same email link used for Google. A Hide My Email address that is not the gym
contact email does not match a member.
"""

from __future__ import annotations

from typing import Any, NoReturn

import jwt
from django.conf import settings
from jwt.exceptions import PyJWKClientError

from apps.common.api.exceptions import (
    AppleAccountAlreadyLinked,
    AppleMemberAccountAmbiguous,
    AppleMemberAccountInactive,
    AppleMemberAccountLinkedElsewhere,
    AppleMemberAccountMissing,
    AppleMemberSignInUnavailable,
    AppleSignInNotConfigured,
    AuthenticationFailed,
    GoogleAccountAlreadyLinked,
    MemberAccountAmbiguous,
    MemberAccountInactive,
    MemberAccountLinkedElsewhere,
    MemberAccountMissing,
    MemberGoogleLoginRejected,
    MemberSignInUnavailable,
)
from apps.members.normalization import normalize_member_email

_APPLE_KEYS = "https://appleid.apple.com/auth/keys"
_APPLE_ISSUER = "https://appleid.apple.com"
_jwk_client: jwt.PyJWKClient | None = None

_APPLE_ERRORS: dict[type[MemberGoogleLoginRejected], type[MemberGoogleLoginRejected]] = {
    MemberAccountMissing: AppleMemberAccountMissing,
    MemberAccountInactive: AppleMemberAccountInactive,
    MemberAccountAmbiguous: AppleMemberAccountAmbiguous,
    MemberAccountLinkedElsewhere: AppleMemberAccountLinkedElsewhere,
    GoogleAccountAlreadyLinked: AppleAccountAlreadyLinked,
    MemberSignInUnavailable: AppleMemberSignInUnavailable,
}


def _signing_key(token: str) -> Any:
    global _jwk_client
    if _jwk_client is None:
        _jwk_client = jwt.PyJWKClient(_APPLE_KEYS, cache_keys=True, lifespan=3600)
    return _jwk_client.get_signing_key_from_jwt(token).key


def raise_as_apple_sign_in_error(exc: MemberGoogleLoginRejected) -> NoReturn:
    """Re-raise a shared email-link failure with Apple wording and the same code."""

    mapped = _APPLE_ERRORS.get(type(exc))
    if mapped is None:
        raise exc
    raise mapped() from exc


def verify_apple_id_token(token: str) -> str:
    """Return the lowercase email from an Apple identity token for this app."""

    audience = str(settings.APPLE_SIGN_IN_AUDIENCE).strip()
    if not audience:
        raise AppleSignInNotConfigured()
    try:
        claims = jwt.decode(
            token,
            _signing_key(token),
            algorithms=["RS256"],
            audience=audience,
            issuer=_APPLE_ISSUER,
            leeway=30,
            options={"require": ["exp", "iat", "aud", "iss", "sub", "email"]},
        )
    except (jwt.PyJWTError, PyJWKClientError) as exc:
        raise AuthenticationFailed() from exc
    verified = claims.get("email_verified")
    if verified is not True and verified != "true":
        raise AuthenticationFailed()
    email = normalize_member_email(str(claims.get("email", "")))
    if email is None or email.count("@") != 1:
        raise AuthenticationFailed()
    return email
