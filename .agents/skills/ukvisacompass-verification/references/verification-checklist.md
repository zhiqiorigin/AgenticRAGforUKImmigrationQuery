# Verification Checklist

## Frontend

- Build passes.
- Relevant UI path is visually checked when layout or interaction changed.
- Markdown and citation rendering remain safe.

## BFF

- Build passes.
- Relevant tests pass when API behavior changed.
- API response shape remains compatible with frontend expectations.

## Python Backend

- Relevant tests pass.
- RAG behavior changes run evaluation when practical.
- New config is documented in `.env.example`.

## Docs Only

- No build is required unless docs include generated examples or commands that
  should be checked.

