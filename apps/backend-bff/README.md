# UKImmigrationCompass BFF

This NestJS app is the Backend-for-Frontend layer for UKImmigrationCompass.

It does not own RAG, Agentic RAG, embeddings, document retrieval, or citation logic. Those responsibilities live in the Python FastAPI backend under `apps/backend-python`.

The BFF provides a stable frontend-facing API and proxies requests to the Python backend.

## Environment

```env
PORT=3001
PYTHON_BACKEND_URL=http://localhost:8000
PYTHON_BACKEND_TIMEOUT_MS=30000
```

## Run

```bash
pnpm dev
```

or from the repository root:

```bash
pnpm dev:backend
```

## Proxied Routes

With the global `/api` prefix, the BFF exposes:

```text
GET  /api/health
GET  /api/bff/health
GET  /api/bff/metrics

POST /api/chat/simple
POST /api/chat/rag
POST /api/chat/agentic
POST /api/chat/query

GET  /api/documents
GET  /api/documents/:id

GET  /api/knowledge-base
POST /api/knowledge-base
POST /api/knowledge-base/default

GET  /api/import-runs
```

## Request Flow

```text
Frontend
  -> NestJS BFF
  -> Python FastAPI backend
  -> GOV.UK RAG / Agentic RAG services
```

## Tests

```bash
pnpm test
```

## Docs

See:

```text
../../docs/backend-bff/ARCHITECTURE.md
```
