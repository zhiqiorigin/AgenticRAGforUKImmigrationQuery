# Stage 02 Upload Notes

## Recommended Branch

`stage-02-backend-rebuild`

## Recommended Commit Message

`docs(stage): checkpoint backend-python stage 02`

## Suggested PR Title

`Stage 02: Backend Python architecture checkpoint`

## Suggested PR Summary

- Record the Stage 02 Agentic RAG architecture checkpoint.
- Summarize the implemented Policy Evidence Agent and bounded Reflection Agent
  flow.
- Document the Python API contract, persistence decision, retrieval coverage,
  residual risks, and latest backend verification result.
- Keep remaining Stage 02 scope focused on evaluation hardening and imported
  data validation before Stage 03 Python-BFF integration.

## Verification

Latest recorded backend verification:

```powershell
cd apps/backend-python
python -m pytest
```

Result: `54 passed`, `17 warnings`.

Agentic RAG smoke evaluation was attempted but blocked by local PostgreSQL:

```powershell
cd apps/backend-python
python -m app.evaluation.run_agent_system_eval
```

Result: PostgreSQL connection refused on `localhost:5432`; recorded as an
environment blocker rather than a policy-behavior failure.

## Known Follow-Up

- Fix or replace mojibake evaluation documentation and generated-output text.
- Add reflection-specific metrics and complete the smoke/dev/final evaluation
  case split.
- Validate imported `document_chunks.category` values against router
  namespaces.
- Stage 03 should build the NestJS BFF interface to the stable Python backend.
- Stage 04 should connect frontend workflows to the BFF interface.
- Streaming can move to Stage 03 if Stage 02 only locks the non-streaming
  contract.
- Browser QA should wait until real backend responses are wired through the UI.
