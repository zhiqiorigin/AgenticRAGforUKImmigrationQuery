# Stage 02 Upload Notes

## Recommended Branch

`stage-02-backend-rebuild`

## Recommended Commit Message

`feat(stage-02): harden retrieval and evaluation pipeline`

## Suggested PR Title

`Stage 02: Retrieval and evaluation hardening checkpoint`

## Suggested PR Summary

- Record this as an in-progress Stage 02 improvement, not Stage 02 completion.
- Add BM25-assisted retrieval, structure-aware Markdown chunking, and stronger
  citation support for GOV.UK-backed answers.
- Add RAGAS-style evaluation exports, report generation, expanded final cases,
  and updated Chinese evaluation guidance.
- Keep remaining Stage 02 scope focused on calibration, broader route coverage,
  imported data validation, and final comparison notes.

## Verification

Latest recorded backend verification:

```powershell
cd apps/backend-python
python -m pytest
```

Result: `99 passed`, `21 warnings`.

Agentic RAG smoke evaluation was attempted but blocked by local PostgreSQL:

```powershell
cd apps/backend-python
python -m app.evaluation.run_agent_system_eval
```

Result: PostgreSQL connection refused on `localhost:5432`; recorded as an
environment blocker rather than a policy-behavior failure.

## Known Follow-Up

- Calibrate LLM-as-judge scores against a small human blind-review sample.
- Add broader route cases for graduate, health and care worker, dependants, IHS
  surcharge, priority service, settlement/ILR, refusals, and misleading
  assumptions.
- Add reflection-specific approve/revise/clarify/refuse evaluation cases.
- Run Agentic RAG evaluation when local model/vector data are available.
- Validate imported `document_chunks.category` values against router
  namespaces.
- Stage 03 should build the NestJS BFF interface to the stable Python backend.
- Stage 04 should connect frontend workflows to the BFF interface.
- Streaming can move to Stage 03 if Stage 02 only locks the non-streaming
  contract.
- Browser QA should wait until real backend responses are wired through the UI.
