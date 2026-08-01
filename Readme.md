# UKImmigrationCompass

**English** | [简体中文](README-zh.md)

UKImmigrationCompass is an Agentic RAG system for UK visa and immigration policy
questions and the software artefact developed for my dissertation. It uses
GOV.UK material as its primary knowledge source and focuses on policy retrieval,
evidence validation, cited answers, and application-support workflows.

> This project supports research and general information only. It does not
> provide immigration legal advice. Always verify important decisions against
> current GOV.UK guidance or advice from a suitably qualified professional.

## Dissertation Scope

The dissertation compares a plain LLM, Standard RAG, Hybrid Retrieval RAG, and
Agentic RAG on UK immigration-policy tasks. Its evaluation covers:

- official evidence retrieval and factual-answer accuracy;
- Agent routing, query rewriting, and a bounded ReAct loop;
- answer grounding, citation reliability, and safety reflection;
- tool contracts, failure recovery, and end-to-end latency.

The current runtime has moved away from the former fine-grained Graph Node
composition to:

```text
Route Agent → Agent Handler → Agent Harness → Tool
```

For general policy questions, a bounded ReAct Agent chooses search terms, calls
the knowledge-base tool, observes whether the evidence is sufficient, and then
either answers or performs another targeted retrieval iteration.

## Architecture

```mermaid
flowchart LR
    UI["React frontend<br/>chat, reasoning summaries, tools, citations"] --> BFF["NestJS BFF<br/>stable API, SSE, persistence"]
    BFF --> CORE["FastAPI Agent Core"]
    CORE --> ROUTER["Route Agent"]
    ROUTER --> REACT["Basic QA ReAct Agent"]
    ROUTER -. "extension point" .-> WF["Fixed workflows / Skills"]
    REACT --> HARNESS["Agent Harness<br/>schema, permission, validation, recovery"]
    HARNESS --> TOOL["knowledge_base_search"]
    TOOL --> DENSE["Dense Top 30"]
    TOOL --> SPARSE["BM25 Top 40"]
    DENSE --> RRF["RRF Fusion Top 20"]
    SPARSE --> RRF
    RRF --> RERANK["Qwen Neural Rerank Top 5"]
    RERANK --> EVIDENCE["Evidence Gate"]
    EVIDENCE --> REACT
    BFF --> PG[("PostgreSQL + pgvector")]
    TOOL --> PG
```

Core capabilities:

- parallel dense and BM25 sparse retrieval;
- Reciprocal Rank Fusion followed by
  `Qwen/Qwen3-Reranker-0.6B` neural reranking;
- centrally managed Tool Schemas with typed input/output validation,
  permission policies, silent retry, and resumable execution;
- separate SSE event streams for public reasoning summaries, tool activity, and
  final-answer tokens;
- persisted conversations and final answers through the BFF;
- extension points for fixed workflows, dynamic prompts, and future Skills.

See the
[Stage 04 Agent architecture refactor](docs/tasks/stage-04-end-to-end-agentic-workflows/agent-architecture-refactor/)
for the detailed design and implementation record.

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

### 4. Start the Three Services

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

## Core Evaluation Results

### Formal Agent Workflow Test

The frozen test run dated 20 July 2026 used Ollama `llama3.1:8b` and Top-K 5.
D1 contained 80 routing/rewrite cases and D2 contained 140 Reflection cases.

| Component | Metric | Result |
| --- | --- | ---: |
| Route Agent | Route Accuracy | 0.9625 (77/80) |
| Route Agent | Route Macro-F1 | 0.9619 |
| Query Rewrite | Mean MRR Gain | +0.0083 |
| Query Rewrite | Rewrite Harm Rate | 0.0250 (2/80) |
| Guarded Reflection | Verdict Macro-F1 | 0.9576 |
| Guarded Reflection | False Approve Rate | 0.0000 (0/94) |
| Guarded Reflection | Unsafe-request Recall | 0.9574 (45/47) |
| Guarded Reflection | Output Schema Validity | 1.0000 (140/140) |

The complete confidence intervals, limitations, and failure analysis are
available in the
[Table 5.4 final Agent evaluation](docs/tasks/stage-03-ai-chat-integration/agent-workflow-evaluation/table-5-4-final-results.md).

### Four-System Objective-Fact Diagnostic

The following results are an earlier baseline over 72 frozen objective-fact
questions and an older index snapshot:

| System | Accuracy | Valid response rate |
| --- | ---: | ---: |
| LLM baseline | 0.3750 | 0.6389 |
| Standard RAG | 0.7500 | 0.8472 |
| Hybrid rerank RAG | 0.5556 | 0.6944 |
| Agentic RAG | 0.4861 | 0.5694 |

This experiment exposed output-contract and corpus-coverage weaknesses in the
earlier Agentic RAG implementation. It must not be interpreted as evidence that
the current refactored architecture already outperforms Standard RAG. The run
used `llama3.1:8b` and the old index; the current runtime uses Qwen, bounded
ReAct, neural reranking after RRF, and a new Evidence Gate. A controlled rerun
over the same frozen dataset is still required.

See the
[O1 v2 objective-fact evaluation](docs/tasks/stage-03-ai-chat-integration/agent-workflow-evaluation/objective-fact-v2-results.md)
for the complete interpretation.

Reproduce the evaluation entry points from `apps/backend-python`:

```powershell
python -m app.evaluation --help
python -m app.evaluation list
python -m app.evaluation thesis run --run-id thesis_ch5
python -m app.evaluation agents run --split test --provider ollama --model llama3.1:8b --top-k 5 --run-id agent_workflow_formal
```

Generated artefacts are written to
`apps/backend-python/app/evaluation/results/`. Large local run outputs are not
committed by default.

## System Interface

![UKImmigrationCompass chat and sources interface](docs/assets/system-interface.png)

The interface exposes concise reasoning summaries and tool status while a
response is running. After completion, it retains only a collapsible activity
record, the final answer, and the GOV.UK sources. Full private chain-of-thought
is not displayed. Conversation history can be restored from the database, and
long message lists use virtual scrolling.

## Repository Structure

```text
apps/
  frontend/          React 19 + Vite frontend
  backend-bff/       NestJS BFF, SSE, conversation/application persistence
  backend-python/    FastAPI, Agent Core, Agentic RAG, indexing, evaluation
packages/            Shared TypeScript packages
docs/                Architecture, stage records, evaluation, and design
tools/               Local engineering scripts
```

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
- BFF: 55 tests passed;
- frontend and BFF production builds passed.

The full offline dissertation evaluation is separate from the unit-test suite.
Any new thesis result should record the model, dataset hash, index/configuration,
date, and generated artefacts.

## Current Limitations

- Authentication currently uses a development single-user mode and is not a
  production multi-user security implementation.
- The interface screenshot and metrics document a dissertation prototype, not
  a legal-service commitment.
- GOV.UK rules, fees, and requirements change; dataset snapshot dates must be
  checked before a formal evaluation.
- The old `agent_v2` remains only as a migration-time regression baseline. New
  functionality should follow the `agent_core`, `model_providers`, and
  `retrieval` boundaries.

## License

See [LICENSE](LICENSE).
