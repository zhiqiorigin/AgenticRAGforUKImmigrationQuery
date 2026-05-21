# Stage 02 Backend Requirements

## Goal

Prepare `apps/backend-python` for reliable product integration by stabilizing
the Agentic RAG backend, documenting its Python API contracts, and creating a
repeatable verification path.

## Functional Requirements

- The backend must expose a stable Agentic RAG endpoint for chat workflows.
- Responses must include answer text, citations, retrieval count, agent state,
  and conversation id where applicable.
- The agent must ask clarifying questions when required facts are missing.
- Structured fee answers must use deterministic fee rules with GOV.UK-backed
  citations.
- Vector retrieval answers must remain GOV.UK-grounded and include citations
  when evidence is available.
- Conversation memory must support multi-turn clarification reuse.
- Existing document, import-run, and knowledge-base APIs must remain available.

## Integration Requirements

- Document the expected Python backend contract for `/api/chat/agentic` so
  Stage 03 can wire the BFF and frontend against it.
- Define error responses for invalid and missing `conversation_id`.
- Define citation fields expected by the UI.
- Define how the UI should interpret `agent_state.needs_clarification`,
  `next_question`, `verification_status`, and `unsupported_claims`.
- Decide whether streaming belongs in Stage 02 or Stage 03; if deferred,
  record the contract placeholder.

## Data Requirements

- Document local GOV.UK ingestion setup.
- Confirm how knowledge bases and document chunks are created.
- Add or document database migration baseline.
- Keep generated local datasets, secrets, and private data out of commits.

## Evaluation Requirements

- Keep existing unit tests passing.
- Run Agentic RAG smoke evaluation when local model/vector data is available.
- Expand evaluation cases enough to cover the supported route categories.
- Separate regression smoke cases from larger dev/final evaluation sets.

## Documentation Requirements

- Replace mojibake backend docs with readable UTF-8 or English docs.
- Document setup, environment variables, startup, ingestion, evaluation, and
  troubleshooting.
- Record residual risks before moving to frontend-backend integration.
