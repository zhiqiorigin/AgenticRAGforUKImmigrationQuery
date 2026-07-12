# UKImmigrationCompass Agentic RAG Backend

FastAPI backend for UKImmigrationCompass policy-answer behavior. This service owns
GOV.UK immigration document ingestion, vector retrieval, Agentic RAG routing,
fee/rule lookup, citations, conversation memory, and evaluation utilities.

The backend supports direct local development and also acts as the Python API
that the NestJS BFF will proxy during integration work.

## Current Architecture

```text
app/
  main.py                         FastAPI app, CORS, startup database init
  config.py                       Environment-backed application settings
  database.py                     SQLAlchemy engine/session and pgvector setup
  api/                            Current FastAPI routes
    chat.py                       Simple chat, standard RAG, Agentic RAG
    documents.py                  Imported GOV.UK document read APIs
    knowledge_base.py             Knowledge-base metadata APIs
    import_runs.py                GOV.UK import run read APIs
    health.py                     Health endpoint
  core/
    agent_v2/                     LangGraph agents, tools, policies, prompts,
                                   contracts, runtime context, and tracing
    rag/                          Retrieval-augmented answer generation
    retrieval/                    Vector retrieval service
    embedding/                    OpenAI/Ollama embedding providers
    llm/                          OpenAI/Ollama/DeepSeek LLM providers
    vectorization/                Text cleaning, chunking, token counting
  domain/immigration/             Route/category and missing-fact logic
  ingestion/govuk/                GOV.UK extraction, normalization, import
  evaluation/                     Smoke/dev evaluation scripts and cases
  models/                         SQLAlchemy persistence models
  schemas/                        Pydantic request/response schemas
```

Agentic requests flow through:

1. `app.api.chat.agentic_query`
2. `AgentV2Service`
3. `ConversationMemoryService`
4. LangGraph query understanding and typed tool planning
5. One of:
   - clarification response when required facts are missing;
   - deterministic fee/rule lookup via `FeeRuleService`;
   - vector retrieval and answer generation via `RAGService`;
6. Evidence Answer and Critic nodes
7. persisted conversation state and a `RAGQueryResponse`.

The current agentic workflow is not a simple two-node
generator/evaluator loop. It uses the evaluator-optimizer pattern inside a
larger evidence-controlled RAG workflow: evidence is reviewed before answer
generation, weak evidence can trigger one targeted retrieval retry, and the
critic can trigger one answer revision before the final response.

```mermaid
flowchart LR
    U[User Query] --> API[FastAPI<br/>/api/chat/agentic]
    API --> MEM[Conversation Memory]
    MEM --> SCOPE[Scope Decision]

    SCOPE -->|out of scope / clarify| FINAL[Final Response]
    SCOPE -->|continue| PLAN[Query Understanding<br/>intent / route / facts]

    PLAN --> DISPATCH[Tool Planning + Dispatch]
    DISPATCH --> TOOLS[Tools<br/>Fee Rule / GOV.UK Retrieval]
    TOOLS --> BUNDLE[Retrieval Bundle<br/>evidence + citations]

    BUNDLE --> REVIEW{Evidence Review Gate}
    REVIEW -->|missing user facts| FINAL
    REVIEW -->|no evidence / refuse| FINAL
    REVIEW -->|insufficient evidence| RETRY[Prepare Retrieval Retry]
    RETRY --> PLAN

    REVIEW -->|accepted evidence| ANSWER[Evidence Answer Agent<br/>draft answer]
    ANSWER --> CRITIC{Critic / Reflection Agent}
    CRITIC -->|revise once| REVISION[Prepare Answer Revision]
    REVISION --> ANSWER
    CRITIC -->|approve / partial / refuse| FINAL

    FINAL --> RESP[Response<br/>answer + citations + agent_state]
```

Evaluator-optimizer mapping:

| Pattern concept | UKImmigrationCompass implementation |
| --- | --- |
| Query | `POST /api/chat/agentic` user question |
| Generator | `EvidenceAnswerNode` |
| Evaluator | `CriticNode` |
| Feedback | `CriticDecision.revision_instruction` |
| Retry generation | `prepare_answer_revision -> evidence_answer` |
| Extra retrieval loop | `evidence_review -> prepare_retrieval_retry -> query_understanding` |
| Accepted response | `FinalResponseNode` |

Policy-answer behavior should stay in `apps/backend-python`. The NestJS BFF
should proxy or normalize this service instead of duplicating RAG logic.

## Requirements

- Python 3.11 or newer is recommended.
- PostgreSQL with the `pgvector` extension available.
- One supported LLM provider:
  - Ollama for local development;
  - OpenAI;
  - DeepSeek.
- One supported embedding provider:
  - Ollama;
  - OpenAI.

## Setup

Run commands from `apps/backend-python` unless noted otherwise.

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` for your local database and model providers.

The application currently initializes the `vector` extension and SQLAlchemy
tables on startup through `app.database.init_db()`. Alembic is configured, but
there are currently no versioned migration files under `alembic/versions`.
If versioned migrations are added later, run:

```powershell
alembic upgrade head
```

Start the API:

```powershell
uvicorn app.main:app --reload --port 8000
```

Useful URLs:

- API root: `http://localhost:8000/`
- Health: `http://localhost:8000/health`
- OpenAPI docs: `http://localhost:8000/docs`

## Environment Variables

`.env.example` contains the current local defaults.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection string. The app rewrites `postgresql://` to `postgresql+psycopg2://` internally. |
| `LLM_PROVIDER` | `ollama`, `openai`, or `deepseek`. |
| `LLM_MODEL` | Model name passed to the selected LLM provider. |
| `LLM_BASE_URL` | Provider base URL, commonly `http://localhost:11434` for Ollama. |
| `LLM_API_KEY` | API key for hosted providers. Leave empty for local Ollama. |
| `EMBEDDING_PROVIDER` | `ollama` or `openai`. |
| `EMBEDDING_MODEL` | Embedding model name. |
| `EMBEDDING_BASE_URL` | Embedding provider base URL. |
| `EMBEDDING_API_KEY` | API key for hosted embedding providers. |
| `EMBEDDING_DIMENSIONS` | Vector dimension expected by storage and embedding output. |
| `DEFAULT_TOP_K` | Default retrieval count. |
| `DEFAULT_CHUNK_SIZE` | Default chunk size for vectorization. |
| `DEFAULT_CHUNK_OVERLAP` | Default chunk overlap for vectorization. |
| `DEBUG` | Enables verbose SQL/logging and reload-oriented local behavior. |
| `PORT` | Default port used when running `python app/main.py`. |
| `UPLOAD_DIR` | Local upload/generated file directory. |
| `MAX_FILE_SIZE` | Maximum upload size in bytes. |
| `CORS_ORIGINS` | Comma-separated frontend origins, for example `http://localhost:5173,http://localhost:3000`. |

Do not commit real API keys, credentials, private user data, or local generated
datasets.

Local generated data rules:

- keep GOV.UK crawl outputs, import JSONL files, vectorized chunks, and
  evaluation result folders local unless a task explicitly asks for sanitized
  artifacts;
- do not commit `.env`, provider API keys, database passwords, user uploads, or
  private case notes;
- prefer documenting commands and output locations over committing generated
  datasets;
- when sharing evaluation outputs, remove credentials, private questions, and
  any local-only paths that are not useful to reproduce the result.

## API Surface

Main chat endpoints:

- `POST /api/chat/simple`: direct LLM response with no retrieval.
- `POST /api/chat/rag`: standard vector RAG response.
- `POST /api/chat/query`: legacy alias for standard RAG.
- `POST /api/chat/agentic`: Agentic RAG response with routing, clarification,
  fee/rule lookup, retrieval fallback, citation verification, and conversation
  memory.

`POST /api/chat/agentic` accepts:

```json
{
  "question": "How much is a Skilled Worker visa from outside the UK?",
  "top_k": 5,
  "knowledge_base_id": null,
  "conversation_id": null,
  "category": null,
  "known_facts": {},
  "prior_intent": null,
  "system_prompt": null
}
```

It returns `question`, `answer`, `citations`, `retrieval_count`,
`conversation_id`, and `agent_state`. `agent_state` reports routing and safety
signals such as `needs_clarification`, `intent`, `selected_tool`,
`matched_rule_id`, `missing_facts`, `next_question`, `verification_status`, and
`unsupported_claims`.

Other current endpoints:

- `GET /health`
- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `GET /api/knowledge-base`
- `POST /api/knowledge-base`
- `POST /api/knowledge-base/default`
- `GET /api/import-runs`

## GOV.UK Ingestion

Extract and convert GOV.UK immigration guidance to cleaned JSONL:

```powershell
python -m app.scripts.extract_govuk --raw-output data\govuk_raw.jsonl --text-output data\govuk_text.jsonl
```

Import cleaned JSONL into PostgreSQL and vectorize chunks:

```powershell
python -m app.scripts.import_govuk --file data\govuk_text.jsonl --replace-existing-url
```

Use `--no-vectorize` when you only want to import source document metadata and
text. Generated crawl/import data can be large and should remain local unless a
task explicitly asks to publish sanitized artifacts.

## Tests And Evaluation

For direct manual testing without FastAPI or the NestJS BFF, run the Agentic
RAG service from Python:

```powershell
python -m app.scripts.agentic_chat
```

Run one question and print the full response JSON:

```powershell
python -m app.scripts.agentic_chat --question "How much does a Student visa cost?" --json
```

Use `--no-db` for quick deterministic fee-rule or clarification checks when a
local PostgreSQL database is not available:

```powershell
python -m app.scripts.agentic_chat --no-db --question "How much does a Student visa cost?"
```

Run the Python test suite:

```powershell
python -m pytest
```

Run the current Agentic RAG evaluation smoke path:

```powershell
python -m app.evaluation.run_agent_system_eval --limit 5
```

Useful evaluation files:

- `app/evaluation/cases/agentic_rag_smoke.jsonl`
- `app/evaluation/run_agent_system_eval.py`
- `app/evaluation/run_rag_baseline_eval.py`
- `app/evaluation/run_llm_baseline_eval.py`
- `app/evaluation/compare_eval_outputs.py`
- `app/evaluation/summarize_human_review.py`

Evaluation commands may require a populated PostgreSQL database, vector data,
and reachable LLM/embedding providers. Record those blockers when they are not
available locally.

## Development Notes

- Prefer GOV.UK-backed answers with citations where supported.
- Ask clarifying questions when user facts are insufficient for fees,
  eligibility, documents, or route-specific policy answers.
- Prefer deterministic structured rule lookup for exact fee/rule answers before
  falling back to vector retrieval.
- Keep citation verification and `agent_state` meaningful when changing answer
  generation, retrieval, routing, or fee rules.
- Add or update tests and evaluation cases for behavior changes that affect
  router decisions, retrieval, citations, fees, or unsupported-claim handling.
