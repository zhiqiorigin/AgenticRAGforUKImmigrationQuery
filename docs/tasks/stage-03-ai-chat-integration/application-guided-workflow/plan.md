# Application Guided Workflow Plan

## Workstream 1: Schema

- Add a typed, versioned application-flow contract.
- Add `student.json` as the first route template.
- Add a route-based template resolver with lightweight runtime validation.

## Workstream 2: Renderer

- Build an independent `ApplicationFlowRenderer` with a typed control registry.
- Replace the primary application tab with an ordered stage navigator.
- Render configured fields through the existing field editor.
- Render configured materials with file selection and readiness controls.
- Provide review and official-submission guidance stages.

## Workstream 3: Compatibility

- Keep proposals, history, export, and BFF synchronization intact.
- Keep the previous profile layout as the fallback for routes without JSON.
- Retain old deep-linked management tabs temporarily, but remove them from the
  primary navigation.

## Verification

```powershell
pnpm --filter ./apps/frontend lint
pnpm --filter ./apps/frontend build
```
