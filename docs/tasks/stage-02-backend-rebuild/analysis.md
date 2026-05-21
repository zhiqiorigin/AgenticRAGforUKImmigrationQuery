# Stage 02 Backend Analysis

## Scope Inspected

Primary area:

- `apps/backend-python`

Supporting task records:

- `docs/tasks/README.md`
- `docs/tasks/stage-01-frontend-foundation/*`

## Existing Backend Shape

### FastAPI Application

`app/main.py` creates the FastAPI application and registers:

- health API;
- chat API;
- documents API;
- import-runs API;
- knowledge-base API.

The startup hook calls `init_db()`, logs model/provider settings, and keeps the
service self-initializing for local development.

### Chat API

`app/api/chat.py` exposes:

- `POST /api/chat/simple` for direct LLM chat;
- `POST /api/chat/rag` for standard RAG;
- `POST /api/chat/agentic` for Agentic RAG;
- `POST /api/chat/query` as legacy RAG alias.

The Agentic endpoint persists conversation memory and returns a shared
`RAGQueryResponse`.

### Agentic RAG Core

`app/core/agent/service.py` coordinates:

- route detection;
- known fact merge from conversation memory;
- clarification handling;
- structured fee rule lookup;
- vector retrieval fallback;
- citation verification;
- persistence of user and assistant messages.

`app/core/agent/router.py` combines category detection, intent detection, fact
extraction, required fact checks, namespace selection, and tool selection.

`app/core/agent/fee_rule_service.py` loads deterministic fee rules from
`fee_rules.json` and returns rule-backed answers with citations.

`app/core/agent/citation_verifier.py` checks citation presence and validates
structured fee answers against the matched rule and expected amount.

`app/core/agent/conversation_memory.py` stores and reloads latest agent state so
multi-turn clarification can continue.

### Standard RAG Core

`app/core/rag/service.py` uses vector retrieval, builds GOV.UK citations, and
generates an LLM answer from grounded context.

`app/core/retrieval/service.py` embeds the query, filters by knowledge base and
category/namespace, ranks vector results, and applies title/visa phrase boosts.

### Ingestion And Data

The backend contains GOV.UK extraction, normalization, import, source document,
document chunk, knowledge base, and import run models/services. This indicates
the intended data flow is already present, but Stage 02 should verify the
end-to-end ingestion command and document it.

### Evaluation

The evaluation package includes separate runners for:

- LLM baseline;
- RAG baseline;
- Agentic RAG;
- comparison;
- blind human review set generation;
- human review summary.

Current stored evaluation outputs show an Agentic RAG smoke evaluation and a
comparison run from 2026-05-06. The smoke set contains single-turn and
multi-turn cases for family, student, work, and visitor routes.

## Current Progress Assessment

The backend is past a skeleton phase. The most valuable parts are already
implemented:

- deterministic fee-rule layer for high-risk fee questions;
- clarification-first routing for underspecified eligibility/fee questions;
- namespace/category constrained retrieval;
- conversation memory for multi-turn clarification;
- citation state and verification metadata;
- regression-oriented evaluation harness.

The next work is not to start from scratch. The next work is to harden,
document, and stabilize the Python backend so it can support frontend/BFF
integration and repeatable evaluation in Stage 03.

## Risks

- Database setup is not production-repeatable until migrations are added or a
  clear migration policy is documented.
- Some documentation is unreadable because of mojibake, which can cause setup
  and evaluation mistakes.
- API response contracts are not yet documented for frontend/BFF consumers.
- Fee rules are manually curated and small; without a structured update path,
  fee answers can drift when GOV.UK fees change.
- Retrieval quality depends on local data state and may not be reproducible
  across machines without a documented ingestion checkpoint.
- Current eval cases are useful smoke tests but not enough for final answer
  quality claims.

## Verification Baseline

`python -m pytest` currently passes all 44 tests.
