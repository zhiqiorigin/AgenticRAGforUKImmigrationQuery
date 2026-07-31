# Stage 04 System Milestone Upload Notes

日期：2026-08-01

## Branch

`codex/stage-04-agent-architecture-refactor`

## Commit Message

`feat(stage-04): checkpoint agentic rag system milestone`

## Suggested PR Title

`Stage 04: Agentic RAG system milestone`

## Suggested PR Summary

- Replace the production-compatible basic QA path with the new Agent Core and bounded ReAct loop.
- Add dense/sparse parallel retrieval, RRF fusion and Qwen neural reranking.
- Stream safe reasoning summaries, tool activity and final answer tokens through Python, BFF and React.
- Persist conversations and application state for the fixed development user.
- Complete the application workspace, policy navigator and bilingual chat reliability UI.
- Record Stage 05 production-hardening boundaries explicitly.

## Verification

- Frontend build passed.
- BFF build passed.
- BFF tests: 18 suites, 55 tests passed.
- Python tests: 514 passed.

## Known Follow-Up

- Rewrite the repository root README around thesis positioning, reproducible startup, architecture,
  traceable evaluation results and verified system screenshots.
- Run and archive the full thesis evaluation suite before publishing final headline metrics.
- Continue Stage 05 authentication, multi-user isolation, persistent runtime stores and observability.
