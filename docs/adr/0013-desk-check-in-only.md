# ADR 0013: Desk check-in only

- **Status:** Accepted
- **Decision date:** 2026-12-23
- **Applies from:** Production QR check-in disable

## Context

Gyms in this deployment check members in at the front desk. Rotating QR display, member-self scan, trainer scan, and display-device challenge issuance added a second admission path that staff no longer want on screen. Historical `method=QR` rows, NFC and biometric ingest, MFA authenticator QR codes, and profile-photo capture stay. A schema change would make rollback depend on a migration. Old member apps may still call the scan route, so a missing route or `CHECK_IN_CODE_INVALID` would show the wrong recovery text.

## Decision

Check-in is desk-only. The member app has no QR scanner and no self check-in. After the front desk opens a visit, the member may check that visit out in the app, and staff may still check it out at the desk.

These published routes stay reachable and, after the existing authentication and authorization checks, return `403 CHECK_IN_QR_DISABLED` with message `Check in at the front desk.`:

- `POST /api/v1/check-in-challenges/`
- `POST /api/v1/device/check-in-challenges/`
- `POST /api/v1/member/check-ins/scan/`
- `POST /api/v1/trainer/check-ins/scan/`
- display-device enroll, rotate, and revoke

Unauthenticated callers still receive the previous `401` or `403`. A trainer-only membership that holds `checkins.challenge.issue` still receives `404` on staff challenge issue. Display-device list remains a read. An already issued `ACTIVE` challenge is not redeemed. `CHECK_IN_CODE_INVALID` is not used for this denial.

`POST /api/v1/check-ins/`, `POST /api/v1/check-ins/{id}/check-out/`, and `POST /api/v1/member/check-ins/{id}/check-out/` stay unchanged. NFC and biometric ingest at `POST /api/v1/device/check-ins/` stay unchanged. Gym settings PATCH still accepts `check_in_challenge_ttl_seconds` and `check_in_challenge_max_uses`; the staff settings screen hides those fields and omits them from save. No table, RLS policy, or permission catalog row is removed.

The staff Check-ins page shows the desk only. `/check-ins/display` redirects to `/check-ins`. The browser BFF does not forward challenge issue or trainer scan. Login MFA setup still renders an authenticator QR. The member Check-in tab tells the member to use the front desk and, when a visit is open, offers Check out through the existing member check-out route.

## Consequences

Deploy the API first, then a new web image, then the member app. A runtime environment change does not remove QR UI already compiled into the web client. Rollback is an image rollback; no schema rollback is required. Old member apps that still scan receive the desk message. Until the new member app is installed, members check out with the previous app check-out control or at the desk.
