# BFF Checklist

- Confirm whether the change belongs in `apps/backend` or
  `apps/backend-python`.
- Keep BFF routes stable for frontend consumers.
- Validate DTOs at the BFF boundary when accepting frontend input.
- Preserve Python backend response fields unless normalization is intentional.
- Ensure downstream Python backend errors become predictable HTTP responses.
- Cover changed controller/client behavior with focused tests.
- Run:

```powershell
pnpm --filter ./apps/backend build
pnpm --filter ./apps/backend test
```

