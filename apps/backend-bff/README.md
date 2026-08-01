# UKImmigrationCompass BFF

This NestJS app is the Backend-for-Frontend layer for UKImmigrationCompass.

It does not own RAG, Agentic RAG, embeddings, document retrieval, or citation logic. Those responsibilities live in the Python FastAPI backend under `apps/backend-python`.

The BFF provides a stable frontend-facing API and proxies requests to the Python backend.

## Environment

```env
PORT=3001
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
PYTHON_BACKEND_URL=http://localhost:8000
PYTHON_BACKEND_TIMEOUT_MS=120000
DEV_SINGLE_USER_MODE=true
DEFAULT_USER_ID=00000000-0000-4000-8000-000000000001
```

In development single-user mode, the BFF ignores client-supplied identity
headers and injects `DEFAULT_USER_ID` for every request. Set
`DEV_SINGLE_USER_MODE=false` only after a token-based identity provider is
configured; until then protected requests fail with `401 Unauthorized`.

`CORS_ORIGINS` is a comma-separated allowlist. The development defaults allow
the Vite frontend on both `localhost:5173` and `127.0.0.1:5173`.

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
