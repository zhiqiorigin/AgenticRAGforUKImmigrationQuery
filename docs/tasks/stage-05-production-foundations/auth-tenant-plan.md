# Stage 05 Authentication and Tenant Isolation Plan

Status: Deferred to Stage 05 Round 3. Do not start these workstreams during the
active observability and monitoring round.

## Approach

Implement one provider-neutral authentication and ownership boundary first,
then connect a selected OIDC provider at the transport edge. Keep Python policy
reasoning unchanged and keep user identity enforcement in the BFF.

## Workstream 1: Freeze the security contract

Files likely touched:

- `apps/backend-bff/src/auth/*`
- `apps/backend-bff/src/common/*`

Define the verified principal, claim mapping, role source, error model,
development fallback rule and public/protected route matrix. Add a fake verifier
for deterministic tests before selecting a provider SDK.

## Workstream 2: Durable users and ownership

Files likely touched:

- `apps/backend-bff/src/users/*`
- `apps/backend-bff/src/database/migrations/*`
- `apps/backend-bff/src/cases/*`
- `apps/backend-bff/src/conversations/*`
- `apps/backend-bff/src/chat/*`

Persist users/preferences, map `(issuer, subject)` to the internal user id, and
enforce the same owner scope on every resource path including SSE and downloads.
Define how existing development-user records are claimed or migrated.

## Workstream 3: Frontend session workflow

Files likely touched:

- `apps/frontend/src/views/public/login/*`
- `apps/frontend/src/views/public/register/*`
- `apps/frontend/src/routes/router.tsx`
- `apps/frontend/src/api/*`
- `apps/frontend/src/store/*`

Connect login/register/logout/session restore, add a protected workspace layout,
attach access tokens through one API boundary, and handle 401 without losing the
intended destination or unsaved local cache.

## Workstream 4: Privacy and security verification

Remove request/response body logging, add allowlisted auth audit metadata, and
exercise cross-user denial across cases, conversations, chat streams, files and
exports. Persistent audit and production telemetry remain later Stage 05 slices.

## Verification Plan

```powershell
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test -- --runInBand
pnpm --filter ./apps/frontend build
```

Run a browser smoke with two distinct test users after the provider adapter is
connected. Python tests are only required if the BFF-to-Python identity or
conversation contract changes.

## Recommended First Task

Implement and test a `TokenVerifier` interface, verified-principal contract and
production fail-closed guard using a fake verifier. Do not start by wiring the
static login form directly to a vendor SDK.
