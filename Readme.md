# Memora — Modular AI Knowledge OS for Enterprise (RAG → Agents → Multi‑Agent)

English | [简体中文](./language/README.zh-CN.md)

Memora is a modular, extensible AI system for enterprise knowledge management and intelligent dialogue. It spans from foundational RAG-based Q&A to advanced multi-agent collaboration, built as a pnpm monorepo with a NestJS backend and a React + Vite frontend.

## Feasibility & Plan Adjustments
- Feasible overall: the staged approach (RAG → Agents → Multi‑Agent) is practical. Start with a solid monorepo baseline (Milestone 0) to reduce later friction.
- Make each milestone deliverable-driven with clear acceptance criteria and non‑functional targets (latency, accuracy, observability, security).
- De‑risk early: choose a pluggable vector store (pgvector as default; Qdrant/Milvus supported later), and abstract LLM providers. Add an evaluation harness from day one.
- Enterprise guardrails from MVP: basic RBAC, data isolation, PII scrubbing, audit logs and rate limits.

## Monorepo Layout
```
Memora/
├── apps/
│   ├── backend/          # NestJS API & services
│   └── frontend/         # React + Vite web app
├── packages/
│   └── utils/            # Shared TypeScript utilities
├── package.json          # workspace scripts (pnpm)
└── pnpm-workspace.yaml   # workspace definition
```

## Quick Start (Windows / PowerShell)
Prereqs: a recent Node.js (LTS recommended) and pnpm 10. Ensure you have workspace dependencies installed.

```powershell
pnpm install

# Run backend and frontend in parallel
pnpm dev

# Or run individually
pnpm dev:backend
pnpm dev:frontend

# Build all
pnpm build
```

## Tech Stack
- Backend: NestJS (TypeScript), modular features (`rag`, `agent`, `mcp`, `multiagent`, `users`).
- Frontend: React + Vite (TypeScript).
- Shared: `packages/utils` for common utilities.
- Retrieval: pluggable vector store (pgvector recommended initially; Qdrant/Milvus optional).
- Reranking: BGE/Cohere‐style rerankers (pluggable).
- Knowledge Graph (Milestone 2+): Neo4j or Postgres property‑graph approach.
- Agents & Tools: Agent layer with MCP adapters; orchestrator for multi‑agent flows.

## Architecture (High‑Level)
- Ingestion pipeline: upload → parse → chunk → embed → store (vector DB and docs store).
- Retrieval & QA: hybrid search (BM25 + dense) → rerank → grounded answer with citations.
- Knowledge Graph (opt‑in): entity/relation extraction → graph store → graph‑aware retrieval.
- Agent layer (MCP): tool execution (search, CRUD, notifications), short/long‑term memory.
- Multi‑Agent: role templates, dispatcher/orchestrator, review loops, audit trail.

## Roadmap & Milestones

### Milestone 0 — Monorepo Foundation
- Goals: pnpm workspaces, consistent tsconfig/eslint/prettier, shared utils package, env management.
- Deliverables: `pnpm dev` runs both apps; `pnpm build` builds all; basic CI skeleton (lint/build).
- Acceptance: fresh clone can install, dev, and build successfully; utils imported from apps.

### Milestone 1 — Internal Wiki RAG MVP
- Goals: upload docs and answer questions via semantic search.
- Deliverables:
	- Upload API (PDF/Markdown) with parsing + chunking, async embedding job.
	- Vector store with metadata (source, path, section, timestamp, ACL hints).
	- Retrieval + QA endpoint with citations; minimal admin UI to upload/manage.
	- Basic RBAC (viewer/uploader), audit logs for Q/A.
- Acceptance:
	- Typical Q&A latency under ~3s on small corpora; top‑k contains correct chunk(s) for curated set.
	- Idempotent ingestion; re‑ingest updates versions without duplication.

### Milestone 2 — RAG Optimization & Knowledge Graph
- Goals: improve search accuracy and structural understanding of knowledge.
- Deliverables:
	- Hybrid search (BM25 + dense) and reranking; metadata filtering; document linking.
	- Entity/relation extraction pipeline; graph store integration; graph‑aware retrieval fallback.
	- Feedback capture for hard queries and offline evaluation dashboard.
- Acceptance:
	- Offline eval shows uplift vs MVP (e.g., NDCG@10 / Recall@5); error analysis reports.
	- Admin can browse graph (entities/relations) and trace answers to sources.

### Milestone 3 — Agent + MCP Assistant
- Goals: beyond Q&A, proactively help employees complete tasks with tools.
- Deliverables:
	- MCP tool execution layer (e.g., doc search, task notes, notifications, simple CRUD).
	- Agent memory (short‑term context + long‑term knowledge hooks to RAG/graph).
	- Chat UI with tool traces, citations, and guardrails (allowlist, rate limits).
- Acceptance:
	- Agent resolves a curated set of templated tasks end‑to‑end; safety checks enforced.

### Milestone 4 — Multi‑Agent Collaboration
- Goals: multiple agents collaborate to curate knowledge and generate content.
- Deliverables:
	- Orchestrator/dispatcher with role libraries (Researcher, Editor, Reviewer, Operator).
	- Workflow templates (ingest → draft → review → publish) with human‑in‑the‑loop.
	- Long‑running jobs with checkpoints and audit logs.
- Acceptance:
	- Team workflows complete reliably with rollback/compensation on failed steps.

## Internationalization
This repository offers bilingual documentation. Prefer English here, or switch to [简体中文](./README.zh-CN.md). To add more languages, copy this README and link it here.

## Contributing
- Use pnpm workspaces. Run `pnpm install` at the root.
- Conventional Commits are recommended for clarity.
- Lint/build before PRs: `pnpm -r build` and project‑specific lint scripts.

## License
UNLICENSED
