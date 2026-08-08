# Frontend UI Checklist

## Read First

- `apps/frontend/src`
- existing layouts under `apps/frontend/src/layouts`
- relevant views under `apps/frontend/src/views`
- relevant feature modules under `apps/frontend/src/features`

## Implementation Checks

- Use existing layout, spacing, typography, and component patterns.
- Keep UI copy concise and action-oriented.
- Ensure text fits in buttons, nav items, cards, and sidebars.
- Make loading, error, empty, and retry states explicit.
- Keep keyboard and screen-reader behavior reasonable for controls.

## Verification

```powershell
pnpm --filter ./apps/frontend build
```

Use browser verification for significant visual or interaction changes.

