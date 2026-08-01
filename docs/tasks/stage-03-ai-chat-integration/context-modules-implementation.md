# Stage 03 BFF Context Modules Implementation

## Scope

This update completes the remaining minimal Stage 03 BFF context modules:

- `auth`
- `users`
- `cases`
- `audit`

These modules are intentionally lightweight and in-memory for Stage 03. They
stabilize the frontend-facing BFF contract without moving user, case, or audit
concerns into the Python AI service.

## Implemented Modules

### auth

Added `src/auth` with:

- `CurrentUser` type
- `CurrentUserContext` decorator
- development-friendly `AuthGuard`
- `AuthModule`

Stage 03 behavior:

- BFF owns current user identity.
- Python does not receive auth tokens or full user profiles.
- Development requests fall back to `dev-user-1`.
- `x-user-id`, `x-user-email`, and `x-user-name` can seed a lightweight user
  context during local integration.

### users

Added `src/users` with:

- `GET /api/users/me`
- `PATCH /api/users/me/preferences`
- in-memory user profile and preferences storage

The user model is product-layer context for frontend, monitoring, audit, and
future authorization. It is not passed through to Python except for allowed
minimal context decisions inside BFF.

### cases

Added `src/cases` with:

- `POST /api/cases`
- `GET /api/cases`
- `GET /api/cases/:id`
- `PATCH /api/cases/:id`

The case model stores:

- route
- nationality
- location
- stage
- dependants
- known facts
- missing facts

`ChatService` now loads an authorized case by `caseId`, merges case
`knownFacts` with request `known_facts`, and sends only that minimal merged
context to Python. Request facts override stored case facts for the current
question. After the final AI response, extracted facts and missing facts are
synced back to the case.

### audit

Added `src/audit` with:

- `AuditLogService.record()`
- bounded in-memory event storage
- metadata sanitization for sensitive fields such as `question`, `answer`,
  `prompt`, `system_prompt`, and `token`

`ChatService` records:

- `chat.agentic.started`
- `chat.agentic.completed`
- `chat.agentic.failed`

The audit module does not expose a public controller in Stage 03.

## Chat Integration Changes

`ChatService` now accepts optional current user context:

```text
ChatController
  -> CurrentUserContext
  -> ChatService
  -> CasesService.getForUser()
  -> PythonAgentClient.agentic()
  -> ChatResponseMapper
  -> ConversationsService.saveAgenticExchange()
  -> CasesService.mergeAgentState()
  -> AuditLogService.record()
```

The Python request remains minimal:

```ts
{
  question,
  conversation_id,
  top_k,
  knowledge_base_id,
  category,
  known_facts,
  prior_intent
}
```

No user profile, auth token, billing information, role list, prompt, or raw
trace is forwarded to Python.

## Verification

Commands run:

```powershell
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test
```

Result:

- build passed
- 12 Jest suites passed
- 29 tests passed

## Remaining Risks

- `users`, `cases`, `conversations`, `monitoring`, and `audit` are still
  in-memory. They are suitable for Stage 03 integration and local demos, not
  production persistence.
- `AuthGuard` is development-friendly and not a real authentication provider.
  Production auth can replace this module without changing the Python contract.
- `audit` is not durable yet. A database-backed audit store should be added
  before relying on it for compliance or incident investigation.
