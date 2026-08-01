# Stage 05 Authentication and Tenant Isolation Analysis

## Scope Inspected

- Stage 04 checkpoint and Agent Core substage records.
- Stage 05 persistence records and migrations.
- BFF auth, users, cases, conversations, chat, audit, monitoring and database code.
- Frontend login/register routes, API client, application store and workspace routes.
- Python conversation memory and Agent Core context contracts.

## Existing Project Shape

### Identity

The BFF has a global `AuthGuard`, provider-neutral `CurrentUser` and controller
decorator. The guard does not verify tokens: it creates one development admin.
When `DEV_SINGLE_USER_MODE` is false it always returns
`token_auth_not_configured`. Login and registration screens prevent form
submission and workspace routes are public.

### Persistence and ownership

Applications, workflow versions, material/export metadata, conversations and
messages are in PostgreSQL. Cases and artifacts require `userId`; conversation
queries accept a user scope. Users and preferences remain in an in-memory Map.
There is no database foreign-key relationship to a durable users table.

### Product proposals

The frontend converts extracted facts from one assistant response into a local
`WorkflowProposal`, requires user review, and saves it inside the full workflow
JSONB. There is no server-owned rolling conversation summary or proposal
service, so this contract remains a separate product follow-up.

### Audit and monitoring

Audit entries and traffic metrics are in memory. Current logging interceptors
include request bodies and response data, which conflicts with the Stage 05
privacy requirement and must be corrected before production auth is enabled.

## Progress Assessment

The system is beyond the old Stage 05 persistence plan but is not multi-user.
The next coherent vertical slice is authentication plus tenant isolation; doing
only a login SDK integration would create a false security boundary.

## Main Risks

- Provider choice can leak into controllers or frontend domain state unless the
  token-verifier boundary is frozen first.
- Existing fixed-user rows need an explicit ownership migration policy.
- SSE and download endpoints can bypass ordinary REST checks if they are not in
  the protected-route matrix.
- Logs currently risk retaining sensitive request/response content.
- Python conversation ids and BFF conversation ids must not allow cross-user
  association through an untrusted request.

## Verification Baseline

The repository records a 2026-08-01 checkpoint of 514 Python tests, 55 BFF tests,
and successful frontend/BFF builds. This kickoff did not rerun the suites because
it changes documentation only. Implementation gates are listed in
`auth-tenant-plan.md` and `tasks.md`.
