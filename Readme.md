# UKImmigrationCompass

**English** | [简体中文](README-zh.md)

UKImmigrationCompass is a **pnpm monorepo** for a full-stack UK visa and
immigration AI assistant. It combines a React product interface, a NestJS
Backend-for-Frontend (BFF), and a FastAPI Agentic RAG service in one versioned
workspace. GOV.UK material is the primary knowledge source for policy retrieval,
evidence validation, cited answers, and application-support workflows.

> This project is for research and general information only. It does not provide
> immigration legal advice. Always verify important decisions against current
> GOV.UK guidance or advice from a suitably qualified professional.

## Architecture

```text
apps/
  frontend/          React 19 + Vite product UI
  backend-bff/       NestJS BFF, public API, SSE relay, auth boundary,
                     application/conversation persistence
  backend-python/    FastAPI Agent Core, RAG, retrieval, GOV.UK ingestion,
                     citations, evaluation
packages/
  utils/             Shared TypeScript utilities
  doc-parser/        Shared document-parsing package
docs/
  project/           Long-lived project documentation
  research/          Research and evaluation records
  tasks/             Stage requirements, plans, reviews, and checkpoints
tools/               Local maintenance and evaluation helper scripts
language/            Additional language-specific project notes
docker-compose.yml   PostgreSQL + pgvector + OTel stack
```

The TypeScript workspaces are declared in `pnpm-workspace.yaml`. Python uses its
own `requirements.txt`, pytest suite, and evaluation CLI. PostgreSQL is shared
infrastructure: the BFF owns product data, while the Python backend owns the
GOV.UK knowledge base and vector retrieval.

## System Architecture

The production entry point resolves to `AgentCoreService`. The former
fine-grained `agent_v2` graph remains only as a characterization and evaluation
baseline; it is not the main policy-question runtime.

```mermaid
flowchart LR
    UI["React frontend<br/>chat, applications, policy navigation"] --> BFF["NestJS BFF<br/>stable API, SSE, ownership, persistence"]
    BFF --> CORE["FastAPI AgentCoreService"]
    BFF --> APPDB[("PostgreSQL<br/>cases, conversations, artifacts")]
    CORE --> ROUTER["Route Agent"]
    ROUTER --> REGISTRY["Handler Registry"]
    REGISTRY --> REACT["Bounded policy QA ReAct handler"]
    REGISTRY -. "extension boundary" .-> WORKFLOW["Fixed workflows / Skills"]
    REACT --> HARNESS["Agent Harness<br/>schema, authorization, budget, retry, recovery"]
    HARNESS --> TOOL["knowledge_base_search"]
    TOOL --> DENSE["Dense retrieval"]
    TOOL --> SPARSE["BM25 sparse retrieval"]
    DENSE --> RRF["Deterministic RRF fusion"]
    SPARSE --> RRF
    RRF --> RERANK["Neural Top-N reranking"]
    RERANK --> LEDGER["Evidence Ledger + Final Gate"]
    LEDGER --> REACT
    TOOL --> KB[("PostgreSQL + pgvector<br/>GOV.UK corpus")]
    CORE -. "typed public events" .-> BFF
```

Current runtime capabilities:

- provider-neutral chat, embedding, and rerank adapters;
- parallel dense and BM25 sparse retrieval, deterministic RRF fusion, and
  replaceable neural reranking;
- a centralized Tool Catalog and Agent Harness with typed validation,
  authorization modes, budgets, idempotency, bounded retries, and checkpoints;
- separated trusted instructions, bounded conversation memory, confirmed case
  facts, working state, and retrieved evidence;
- typed SSE events for safe reasoning summaries, tool/retrieval activity,
  answer deltas, citations, terminal states, and replay;
- PostgreSQL-backed applications, workflow versions, materials, exports,
  conversations, and final answers;
- extension boundaries for route-specific handlers, fixed workflows, and
  controlled Skills.

See the
[Stage 04 Agent Core implementation record](docs/tasks/stage-04-end-to-end-agentic-workflows/agent-architecture-refactor/implementation.md)
for the detailed module map, compatibility contract, and residual risks.

## Quick Start

### 1. Prerequisites

- Node.js 22 and pnpm 10;
- Python 3.11 or newer;
- Docker for PostgreSQL with pgvector;
- a local [Ollama](https://ollama.com/) installation;
- Hugging Face access on the first retrieval run so the reranker can be
  downloaded and cached.

Pull the local language and embedding models:

```powershell
ollama pull qwen3.5:9b
ollama pull nomic-embed-text
```

### 2. Install Dependencies

From the repository root:

```powershell
pnpm install

cd apps/backend-python
python -m pip install -r requirements.txt
cd ../..
```

### 3. Start the Database and Configure the Services

```powershell
docker compose up -d db

Copy-Item apps/backend-python/.env.example apps/backend-python/.env
Copy-Item apps/backend-bff/.env.example apps/backend-bff/.env
```

For local development, connect both backends to the Compose database. Set the
following value in `apps/backend-bff/.env`:

```dotenv
DATABASE_URL=postgres://postgres:postgres@localhost:5432/uk_immigration_rag_db
```

Run the BFF migrations:

```powershell
pnpm --filter ./apps/backend-bff db:migrate
```

The Python service retains an Alembic entry point. There are currently no
versioned Python migrations to apply:

```powershell
cd apps/backend-python
alembic upgrade head
cd ../..
```

### 4. Start the Services

Open three terminals.

Python Agent and RAG backend:

```powershell
cd apps/backend-python
uvicorn app.main:app --reload --port 8000
```

NestJS BFF:

```powershell
pnpm --filter ./apps/backend-bff start:dev
```

React frontend:

```powershell
pnpm --filter ./apps/frontend dev
```

Service URLs:

| Service | URL |
| --- | --- |
| Application | `http://localhost:5173/workspace/assistant` |
| BFF API | `http://localhost:3001/api` |
| Python OpenAPI | `http://localhost:8000/docs` |
| Python health check | `http://localhost:8000/health` |

If port `3001` reports `EADDRINUSE`, a BFF instance is already running and
should not be started again.

## Docker Deployment

A full production-style stack is available via Docker Compose:

```powershell
docker compose --env-file .env.docker up -d
```

This starts the frontend (Nginx + SSR), BFF, Python backend, PostgreSQL, and the
OpenTelemetry observability stack (Collector, Prometheus, Tempo, Grafana).

## Evaluation

The project includes a comprehensive evaluation framework comparing LLM-only,
Standard RAG, Hybrid Retrieval RAG, and Agentic RAG on UK immigration-policy
questions. Evaluation covers retrieval accuracy, factual answer quality, answer
grounding, citation reliability, tool contracts, failure recovery, and
end-to-end latency.

A result is only comparable when its dataset, model, prompt/output contract,
retrieval index, and runtime revision are frozen together.

### Retrieval

Hybrid retrieval achieved the strongest ranking and coverage on the GOV.UK
evidence set:

| Method | Precision@5 | Recall@5 | MRR | NDCG@5 | Hit@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.1793 | 0.2426 | 0.2643 | 0.1842 | 0.2066 |
| Dense | 0.5164 | 0.7136 | 0.7022 | 0.5114 | 0.5739 |
| Hybrid | **0.5521** | **0.7606** | **0.7168** | **0.5451** | **0.6137** |

### Objective Answer Accuracy

The objective evaluation uses the O1-MC-150 set (`n = 150`), a
development-derived project dataset.

| System | Llama 3.1:8B | Qwen 3.5:9B | Qwen 3:14B |
| --- | ---: | ---: | ---: |
| LLM-only | 55.33% | 42.00% | 50.67% |
| Standard RAG | 73.33% | 72.67% | 72.67% |
| Advanced RAG | 86.67% | 84.00% | 83.33% |
| Agentic RAG | **90.00%** | **84.00%** | **85.33%** |

Retrieval produced the largest improvement overall. Agentic RAG added additional
gains over Advanced RAG, though the improvement magnitude varies by model.

### Grounding, Agent Behaviour, and Cost

- Agentic RAG produced the most balanced RAGAS grounding profile. Its strongest
  values were 0.8379 Context Precision (Qwen 3:14B), 0.8105 Context Recall and
  0.7631 Faithfulness (Qwen 3.5:9B), and 0.8259 Answer Relevancy (Llama 3.1:8B).
- Query Planning reached 0.9625 Route Accuracy and 0.9619 Macro-F1.
- Guarded Reflection improved verdict Macro-F1 from 0.8260 to 0.9576 and observed
  zero false approvals among 94 defective fixtures.
- Agentic RAG averaged 8,910.59 ms, 2.77 model calls, and 3,633.61 total tokens
  per question, compared with 4,771.17 ms, one call, and 802.14 tokens for
  Advanced RAG.

Advanced RAG offers a strong latency-quality balance for straightforward factual
questions, while the Agentic workflow is more defensible for ambiguous,
multi-evidence, or safety-sensitive questions.

### Running Evaluations

Reproduce evaluations from `apps/backend-python`:

```powershell
python -m app.evaluation --help
python -m app.evaluation list
python -m app.evaluation agents run --split test --provider ollama --model llama3.1:8b --top-k 5 --run-id agent_workflow_formal
```

Generated artefacts are written to `apps/backend-python/app/evaluation/results/`.
Large local run outputs are not committed by default.

## Verification

```powershell
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test

cd apps/backend-python
python -m pytest
```

Results at this checkpoint:

- Python: 514 tests passed;
- BFF: 83 tests passed;
- Frontend and BFF production builds passed.

The full evaluation pipeline is separate from the unit-test suite. Any new
evaluation result should record the model, dataset hash, index/configuration,
date, and generated artefacts.

## Current Limitations

- Authentication currently uses a development single-user mode and is not a
  production multi-user security implementation.
- The system is a research prototype, not a legal-service commitment.
- GOV.UK rules, fees, and requirements change; dataset snapshot dates must be
  checked before a formal evaluation.
- The old `agent_v2` remains only as a migration-time regression baseline. New
  functionality should follow the `agent_core`, `model_providers`, and
  `retrieval` boundaries.

## License

See [LICENSE](LICENSE).
