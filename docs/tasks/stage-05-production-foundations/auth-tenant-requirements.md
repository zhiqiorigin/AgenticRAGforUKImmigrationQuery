# Stage 05 Authentication and Tenant Isolation Requirements

Date activated: 2026-08-01.

Status: Deferred to Stage 05 Round 3. Round 1 completed the Application Agent
Proposal Workflow; Round 2 delivers observability and continues to use the
fixed development user.

## Goal

Replace the fixed development identity with a real authenticated session and
make every user-owned product resource enforce the same tenant boundary.

## Functional Requirements

- A user can sign in, register through the selected identity provider, sign out,
  restore a session after reload, and recover from an expired session.
- `/workspace/*` requires an authenticated session and preserves the intended
  destination across a sign-in redirect.
- The BFF derives user identity from a verified token, never from a client-sent
  user id, email, role, case owner, or conversation owner.
- Development single-user mode is opt-in and cannot be enabled accidentally in
  a production environment.
- Existing development data has a documented mapping or migration path to an
  authenticated user; it must not become globally visible.

## API and Security Requirements

- Keep `CurrentUser` provider-neutral and map only allowlisted verified claims.
- Validate issuer, audience, signature, expiry and not-before claims.
- Normalize missing, malformed, expired and unverifiable tokens into stable 401
  errors; valid users without permission receive 403.
- Apply owner checks to cases, workflow versions, materials, exports,
  conversations, messages, chat case context and SSE runs.
- Never accept roles or plans directly from browser claims unless the server
  explicitly trusts and maps that claim namespace.
- Do not log access tokens, authorization headers, email addresses, message
  bodies, prompts, answers or uploaded file content.

## Data Requirements

- Persist users and preferences in PostgreSQL with an immutable external subject
  key scoped by issuer.
- Keep application and conversation `userId` relations consistent and indexed.
- Define deletion/deactivation behavior without silently orphaning user-owned
  cases or conversations.

## Verification Requirements

- AuthGuard unit tests cover valid, missing, malformed, expired, wrong-issuer and
  wrong-audience tokens plus explicit development fallback behavior.
- API integration tests prove user A cannot list, read, mutate, stream, download
  or delete user B resources.
- Frontend tests or browser smoke cover sign-in, reload, sign-out, protected
  redirect, expired session and retry.
- BFF build/tests and frontend build pass; a real-provider smoke is recorded
  separately from fake-verifier contract tests.

## Out of Scope

- Building a password database or custom identity provider in the BFF.
- Billing, subscription checkout and fine-grained organization administration.
- Persistent audit storage, OpenTelemetry and alerting beyond the auth events
  needed to validate this slice.
