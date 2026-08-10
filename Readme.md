# UK Immigration Compass

[简体中文](language/README-zh.md) | **English**

UK Immigration Compass is an AI assistant for understanding UK visas and immigration. It turns questions about routes, eligibility, fees, documents, and application steps into clear answers grounded in GOV.UK guidance.

## Run locally

The quickest way to start the full local stack is Docker Compose:

```powershell
Copy-Item .env.docker .env
# Configure a real LLM and embedding provider in .env.
docker compose up -d --build
```

Open `http://localhost:3001` when the services are ready.

For local development, install Node.js 22+, pnpm 10+, Python 3.11+, and Docker. Service-specific setup is available in the READMEs under `apps/`.

## Agentic RAG for UK immigration guidance

UK immigration information is spread across many long, frequently updated pages. A direct LLM answer can miss the relevant rule or make a claim without a verifiable source.

This project uses **Agentic RAG** to turn a policy question into an evidence-backed answer:

```text
Question → plan and select tools → retrieve GOV.UK evidence → check evidence → answer with citations
```

The Agentic RAG backend owns the agent workflow, hybrid retrieval, evidence checks, and citations. The NestJS BFF provides a stable product API, while the React frontend presents the answer, sources, and case context to the user.

## Reports

Architecture, implementation, and evaluation reports are organised in [docs/reports/](docs/reports/README.md). The directory is the single starting point for the project's technical reports. See the consolidated [evaluation report](docs/reports/evaluation-report.md) for completed results.

## Frontend

The product provides four connected workspaces:

| Overview | Policy assistant |
| --- | --- |
| ![Application overview](docs/assets/screenshots/workspace-overview.png) | ![Policy assistant with GOV.UK sources](docs/assets/screenshots/assistant-with-sources.png) |
| Manage application progress, next actions, and recent activity. | Review answers and their supporting GOV.UK sources in the conversation. |

| Policy Navigator | Operations |
| --- | --- |
| ![Policy Navigator graph](docs/assets/screenshots/policy-navigator.png) | ![Operations overview](docs/assets/screenshots/operations-overview.png) |
| Explore the UK immigration policy structure as a relationship graph. | Monitor frontend telemetry, API health, and streaming status. |

## Tech stack

- React 19 + Vite
- NestJS Backend-for-Frontend
- FastAPI + Agentic RAG
- PostgreSQL + pgvector
- GOV.UK as the primary policy knowledge source

## License

See [LICENSE](LICENSE).
