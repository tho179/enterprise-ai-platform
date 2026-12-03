# ADR 0012 — Accounts are given by the administrator

- Status: accepted (2026-11-29)
- Related: `AuthService.register`, `UserService` (`createUser`, `updateDetails`,
  `resetPassword`), `ProfileService`, `MeController`, `PasswordPolicy`,
  `JwtAuthenticationFilter`, Flyway `V11__user_profile.sql`; frontend
  `ProfilePage`, `ChangePasswordPage`, `UsersPage` (account drawer), `RequireAuth`

## Context

`POST /api/auth/register` was public (`/api/auth/**` is `permitAll`) and created
an active `EMPLOYEE` account at once. The UI had no sign-up page, so nobody saw
it, but anyone who could reach the server could create an account and ask the
assistant about every document an employee may read. EAKWP is an internal
knowledge system: who may read company documents is decided by the company,
not by the person asking.

At the same time there was no way for a person to change their password, no
way for an administrator to reset one, and no job title or department on an
account.

## Decision

1. **No self-registration.** `register` answers `403` "Hệ thống không cho tự đăng
   ký. Tài khoản do quản trị viên cấp." unless `app.self-registration=true`
   (env `SELF_REGISTRATION`, default `false`). The login page says accounts come
   from the administrator or IT.
2. **The administrator gives a temporary password.** `createUser` checks it with
   `PasswordPolicy` and sets `must_change_password`. `POST /api/users/{id}/reset-password`
   generates a 10-character temporary password (letters and digits, no
   look-alike characters), returns it once, stores only the BCrypt hash, sets
   `must_change_password` and `password_changed_at`.
3. **The temporary password is replaced before anything else.** While
   `must_change_password` is true, `JwtAuthenticationFilter` lets the token reach
   only `/api/me` and `/api/auth/**`; every other API answers
   `403 {"code":"PASSWORD_CHANGE_REQUIRED"}`. The frontend sends the person to
   `/change-password` (from the login response, and from that 403).
4. **A password change ends older sessions.** `PATCH /api/me/password` needs the
   current password, applies the policy (≥ 8 characters, letters and digits, no
   space at either end, different from the current one), sets
   `password_changed_at` and returns a fresh token. The filter refuses any token
   whose `iat` (whole seconds) is before `password_changed_at`. An admin reset
   does the same, so a leaked password stops working everywhere.
5. **Who edits what.** The person edits only the phone (`PATCH /api/me`). Name,
   position and department are HR data: only the administrator edits them
   (`PATCH /api/users/{id}`), together with role, status and resets.
6. **Demo accounts are unchanged.** `must_change_password` defaults to `false`, so
   the six seeded accounts sign in with `Demo@123` as before; V11 only gives
   them positions and departments.

## Consequences

- An account can be created only by an `ADMIN`; there is no path from the
  network to an account.
- The administrator must pass the temporary password on through a safe
  channel; the system shows it once and cannot show it again.
- Stateless JWTs can still be ended early: the check costs nothing because the
  filter already loads the user on every request (for role and lock status).
- The user table in the UI no longer uses a dropdown for row actions: a
  "Quản lý" button opens a drawer (a dropdown closes on any stray mousedown,
  which some browser extensions send).

## Verification

- `AccountProvisioningTest` (10 cases) and three new cases in
  `SecurityConfigTest`: register off, temporary password flagged, weak passwords
  refused, reset password works and ends sessions, change needs the current
  password, stale token refused, pending account limited to `/api/me`.
- Frontend `Account.test.tsx` (6 cases): login flag, redirect to
  `/change-password`, form validation, new token kept.
- `docs/thesis/submission/tools/ui_account_flow.cjs`: the whole flow in the
  running app (admin creates, first sign-in forced to change, profile, admin
  reset, old session sent to `/login`).

## Amendment (2026-12-03): "Quên mật khẩu"

A person who forgot their password asks from the sign-in page instead of being
told to "contact IT". The request goes to the administrators, who already give
temporary passwords; no e-mail is sent, so no mail server is needed and a leaked
mailbox does not hand over the account.

- `POST /api/auth/forgot-password` (public) always answers `202` with the same
  text. Only a request for an active account is stored
  (`password_reset_requests`, migration V3), at most 3 per account per hour; one
  open request per person, a repeat only refreshes it. The administrators are told
  through `notification.requested`.
- `GET /api/users/password-reset-requests`, `POST .../{id}/reject` (ADMIN). The
  administrator checks who is asking outside the system (the phone on file, in
  person), then uses the existing "Đặt lại mật khẩu", which closes the request, or
  rejects it. The temporary password must be changed at the next sign-in, and
  sessions opened with the old password end (as above).
- Self-service reset by e-mail link and single sign-on stay future work.

## Amendment (2026-12-03): company e-mails, and changing one

An account was created as `duchl224@congty.com` by mistake and could not be
corrected. Now:

- A sign-in e-mail must belong to `app.allowed-email-domains` (comma separated,
  default `congty.vn`); `EmailPolicy` refuses any other domain on creation.
- `PATCH /api/users/{id}/email` (ADMIN) changes it: company domain only, not used
  by another account. The person's sessions end (`password_changed_at`), and
  `user.email-changed` lets assistant-service move the conversations and
  document-service the documents they own; `ai_audit_logs` keep the address used
  at the time.
