# Application Portfolio Management

Date activated: 2026-07-27.

## Goal

Allow a user to manage more than one visa application without rewriting the
route of an existing workflow. The application experience should resemble the
conversation switcher: list recent applications, open one, start a new one, and
remove an obsolete one from the active list.

## Current State

- The BFF already supports creating, listing, reading, updating, and archiving
  user-owned cases.
- The frontend only persists one current `CaseWorkflow`.
- Changing the route of the current workflow would mix incompatible fields,
  materials, versions, and conversation context.
- The BFF cases service is currently in-memory, so process restarts still remove
  server case summaries.

## Product Decisions

- A different visa route is a new application, not an edit to the current
  application's route.
- “Delete application” archives the BFF case in this stage. Permanent deletion
  and retention policy belong to the production persistence stage.
- The frontend keeps a per-case workflow cache so switching applications does
  not discard local workflow details that are not yet stored by the BFF.
- If the current application is archived, switch to the next active
  application; if none remains, show the application creation flow.

## Implementation

- Extend the application store with active case summaries, per-case workflow
  cache, list loading, switching, new-application, and archive actions.
- Add an application manager drawer with current state, route, stage, updated
  time, new application, switch, and archive-delete actions.
- Add a visible “切换申请” entry to the application header.
- Preserve the existing schema-driven Student, Skilled Worker, and Family
  creation flow.

## Verification

```powershell
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test -- cases.service.spec.ts
```

Browser smoke:

1. Open the application manager.
2. Start a new application and choose another route.
3. Switch between applications without field/material crossover.
4. Archive a non-current and current application with confirmation.
5. Confirm empty state after archiving the final active application.

