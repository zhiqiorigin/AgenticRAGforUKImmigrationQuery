# UKImmigrationCompass

UKImmigrationCompass is an AI assistant for understanding UK visa and immigration
policy. It helps users interpret GOV.UK guidance, fees, document requirements,
eligibility factors, and application workflows. It does not replace professional
legal advice.

The project is a monorepo. The current core is a Python FastAPI backend that
combines Standard RAG and Agentic RAG over GOV.UK policy content. The system
identifies visa categories, user intent, missing facts, and suitable tools. When
the available information is insufficient, it should ask clarifying questions
instead of guessing.

## Current Focus

- GOV.UK-backed policy Q&A with citations.
- Agentic routing for visa category, intent, missing facts, and tool selection.
- Namespace-aware retrieval to reduce cross-route policy confusion.
- Structured rule lookup for fees and other deterministic policy data.
- Offline evaluation comparing Standard RAG and Agentic RAG behavior.

## Repository Structure

```text
UKImmigrationCompass/
|-- apps/
|   |-- backend-python/      # FastAPI RAG / Agentic RAG backend
|   |-- backend/             # NestJS BFF layer
|   `-- frontend/            # Vite + React frontend
|-- packages/
|   |-- doc-parser/          # Document parsing package
|   `-- utils/               # Shared TypeScript utilities
|-- docs/                    # Project documentation
|-- language/                # Early translation notes
|-- docker-compose.yml
|-- package.json
`-- pnpm-workspace.yaml
```

## Workspace Commands

```powershell
pnpm install
pnpm dev
pnpm build
pnpm dev:frontend
pnpm dev:backend
pnpm build:frontend
pnpm build:backend
```

## Python Backend

```powershell
cd apps/backend-python
python -m pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API docs:

```text
http://localhost:8000/docs
```

Common endpoints:

```text
GET  /api/health
POST /api/chat/rag
POST /api/chat/agentic
POST /api/chat/query
GET  /api/documents
GET  /api/knowledge-base
GET  /api/import-runs
```

## Evaluation

```powershell
cd apps/backend-python
python -m app.evaluation.run_agentic_rag_eval
```

Results are written under:

```text
apps/backend-python/app/evaluation/results/<timestamp>/
```

## Tests

Python backend:

```powershell
cd apps/backend-python
python -m pytest
```

NestJS BFF:

```powershell
pnpm --filter ./apps/backend test
```

Frontend:

```powershell
pnpm --filter ./apps/frontend build
```

## License

See `LICENSE`.
