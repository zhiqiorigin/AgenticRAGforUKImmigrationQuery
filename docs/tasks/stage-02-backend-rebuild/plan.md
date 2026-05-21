# Stage 02 Backend Plan

## Approach

Stage 02 should be a stabilization and hardening stage, not a rewrite. The
current Agentic RAG implementation already has the correct main components.
Work should focus on making the Python backend reproducible, contract-safe, and
ready for BFF/frontend integration in Stage 03.

## Workstream 1: Documentation And Setup

Update backend documentation first so the remaining work has a reliable source
of truth.

Files likely touched:

- `apps/backend-python/README.md`
- `apps/backend-python/app/evaluation/README.zh-CN.md` or replacement docs
- `.env.example`
- `docs/tasks/stage-02-backend-rebuild/*`

Expected outcome:

- Clean setup docs.
- Clear command list.
- Clear model/provider/database assumptions.
- Clear evaluation workflow.

## Workstream 2: API Contract

Document and, where needed, adjust the Agentic RAG API contract.

Files likely touched:

- `apps/backend-python/app/api/chat.py`
- `apps/backend-python/app/schemas/chat.py`
- `apps/backend-python/app/schemas/citation.py`
- `apps/backend-python/tests/test_chat_agentic_endpoint.py`
- contract notes under `docs/`

Expected outcome:

- Stage 03 BFF/frontend work can rely on stable Python request/response shapes.
- Error handling is explicit.
- Agent state semantics are documented.

## Workstream 3: Persistence And Migrations

Decide whether Stage 02 should add an Alembic baseline migration or explicitly
keep local `create_all` for prototype development.

Files likely touched:

- `apps/backend-python/alembic/*`
- `apps/backend-python/app/database.py`
- `apps/backend-python/app/models/*`
- `apps/backend-python/README.md`

Expected outcome:

- Repeatable database setup.
- No hidden reliance on undeclared model state.

## Workstream 4: Agentic RAG Hardening

Extend and harden the current routing, fact extraction, fee-rule, and citation
behavior.

Files likely touched:

- `apps/backend-python/app/domain/immigration/categories.py`
- `apps/backend-python/app/core/agent/fact_extractor.py`
- `apps/backend-python/app/core/agent/router.py`
- `apps/backend-python/app/core/agent/tool_selector.py`
- `apps/backend-python/app/core/agent/fee_rules.json`
- `apps/backend-python/app/core/agent/fee_rule_service.py`
- `apps/backend-python/app/core/agent/citation_verifier.py`
- related tests

Expected outcome:

- More complete coverage for supported categories.
- Safer clarification behavior.
- Less risk of wrong fee or unsupported policy claims.

## Workstream 5: Retrieval And Ingestion Verification

Verify that the GOV.UK ingestion and retrieval path can be reproduced locally.

Files likely touched:

- `apps/backend-python/app/ingestion/govuk/*`
- `apps/backend-python/app/scripts/*`
- `apps/backend-python/app/core/retrieval/service.py`
- `apps/backend-python/app/core/rag/*`
- related tests or evaluation cases

Expected outcome:

- Documented ingestion command path.
- Known retrieval quality baseline.
- Category/namespace filters verified against current data.

## Workstream 6: Evaluation Expansion

Expand from smoke tests toward a useful dev benchmark.

Files likely touched:

- `apps/backend-python/app/evaluation/cases/*.jsonl`
- `apps/backend-python/app/evaluation/*.py`
- `apps/backend-python/tests/test_agentic_eval_summary.py`

Expected outcome:

- Smoke set remains fast.
- Dev set covers broader routes and edge cases.
- Final set strategy is documented but not tuned during development.

## Verification Plan

Minimum verification:

```powershell
cd apps/backend-python
python -m pytest
```

When local model, embedding provider, database, and GOV.UK data are available:

```powershell
cd apps/backend-python
python -m app.evaluation.run_agent_system_eval
```

Stage 03 should define and verify the NestJS BFF and frontend integration
commands separately.
