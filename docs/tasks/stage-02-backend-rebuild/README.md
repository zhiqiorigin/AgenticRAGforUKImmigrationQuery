# Stage 02: Backend Python RAG Rebuild

Date: 2026-05-21

## Stage Goal

Improve `apps/backend-python` as the thesis-stage policy-answer backend before
later integration work. This stage should focus only on the thesis-stage
bounded two-agent Agentic RAG architecture:

```text
Policy Evidence Agent
  -> Reflection Agent
  -> revise / clarify / refuse / return
```

The goal is not open-ended multi-agent collaboration. The goal is a testable
Agentic RAG workflow with structured tool use, GOV.UK grounding, bounded
reflection feedback, and evaluation metrics that can support the thesis.

## Current Status

Status: retrieval and evaluation hardening checkpoint active; Stage 02 remains
in progress.

## Branch

`stage-02-backend-rebuild`

The backend already contains a substantial Agentic RAG implementation:

- FastAPI app with health, chat, document, import-run, and knowledge-base APIs.
- Standard RAG query path with vector retrieval and citation building.
- Agentic query path with router, fact extraction, tool selection, structured
  fee rules, citation verification, and conversation memory.
- GOV.UK ingestion/extraction modules and import scripts.
- Evaluation scripts for LLM baseline, RAG baseline, Agentic RAG, comparison,
  and blind human review set generation.
- Focused unit tests for routing, fee rules, citation verification,
  conversation memory, endpoint behavior, and evaluation summaries.

## Verified Baseline

Command run from `apps/backend-python`:

```powershell
python -m pytest
```

Latest recorded result after the retrieval, chunking, citation, and evaluation
hardening pass: 99 passed, 21 warnings.

Warnings to handle during this stage:

- Pydantic class-based `Config` is deprecated.
- FastAPI `@app.on_event` startup/shutdown is deprecated in favor of lifespan.
- SQLAlchemy datetime defaults use `datetime.utcnow`, which is deprecated in
  Python 3.12 guidance.

## Current Position

The main Stage 02 architecture pass is now implemented and documented:

- `AgentService` remains the API-facing compatibility layer.
- Policy Evidence Agent boundaries now cover state building, planning, tool
  policy, and tool execution coordination.
- Reflection Agent returns bounded structured verdicts:
  `approve`, `revise`, `ask_clarification`, and `refuse_no_evidence`.
- The revise loop is bounded to one revision pass.
- `agent_state` now carries additive reflection, evidence, and next-action
  diagnostics for evaluation and later BFF/frontend integration.
- Core reusable services for memory, verification, and deterministic rules have
  been moved out of the agent package.

Remaining Stage 02 work is mostly evaluation and data hardening:

- fix or replace mojibake evaluation documentation and generated-output text;
- add reflection-specific evaluation metrics;
- split evaluation cases into smoke/dev/final sets;
- add `gold_sources`, `gold_answer_points`, and multi-turn labels;
- validate category/namespace filters against actual imported data;
- decide whether LLM-as-judge belongs in this stage or remains optional;
- expand deterministic fee/rule coverage only after evaluation shows the next
  highest-value routes.

## Workstreams

### 1. Documentation and setup

Rewrite the backend docs so setup, environment variables, ingestion, tests, and
evaluation are readable and match the current Agentic RAG implementation.

### 2. Agentic RAG architecture

The first architecture pass is complete. Future work in this stream should be
driven by evaluation failures rather than broad refactoring.

Implemented direction:

- clearer separation between Policy Evidence Agent responsibilities and
  Reflection Agent responsibilities;
- Policy Evidence Agent covers state builder, policy task planner, tool policy,
  tool execution, evidence pack, and grounded answer generation;
- Reflection Agent covers candidate answer inspection, citation support, rule
  exactness, evidence sufficiency, missing facts, unsupported claims, and
  structured verdict;
- explicit data contracts for CandidateAnswer, EvidencePack, ReflectionVerdict,
  and additive `agent_state` fields;
- clear implementation decision for Reflection Agent: deterministic checks
  first, optional LLM critique later, or a hybrid approach;
- clear relationship between the current `CitationVerifier` and the new
  Reflection Agent, so existing citation tests can evolve instead of being
  discarded;
- safer handling of underspecified user facts;
- better coordination between deterministic rule answers and retrieval;
- bounded revise loop: generate -> reflect -> revise once -> return,
  clarify, or refuse;
- more useful `agent_state` for diagnosis and later BFF/UI integration,
  including reflection verdict and checks.

### 3. Evaluation methodology and metrics

Evaluation is the active remaining workstream. The current automatic metrics are
useful as regression and diagnostic signals, but final thesis-quality evidence
still needs richer labels, reflection metrics, and a calibrated human or judge
review workflow.

Candidate final dimensions:

- correctness;
- completeness;
- groundedness;
- citation support;
- clarification quality;
- unsupported-risk control;
- fee/rule exactness.
- reflection decision accuracy;
- revise success rate;
- false approve rate;
- no-evidence fallback correctness.
- thesis comparison evidence for Standard RAG vs Agentic RAG without Reflection
  vs Agentic RAG with Reflection.

### 4. Lightweight Python API notes

Document enough of `/api/chat/agentic`, citations, `agent_state`, errors, and
conversation reuse for later integration. Do not implement integration work in
this stage.

### 5. Persistence, ingestion, and route coverage

Decide the migration policy, document PostgreSQL/pgvector setup, verify GOV.UK
ingestion/retrieval, and expand route/rule coverage after architecture and
evaluation priorities are clear.

## Stage Deliverables

- Updated backend setup and evaluation documentation.
- Improved Agentic RAG architecture plan and targeted implementation changes.
- Thesis-stage two-agent implementation notes and focused tests for reflection
  verdict paths.
- CandidateAnswer, EvidencePack, ReflectionVerdict, and `agent_state` contract
  notes.
- Evaluation metric selection notes grounded in relevant papers.
- Expanded evaluation cases and a metric workflow that can feed back into
  Agentic RAG improvements.
- Lightweight Python backend API notes for Stage 03 Python-BFF integration.
- Database migration baseline or a clearly documented migration decision.
- Hardened Agentic RAG behavior for current supported visa categories.
- Expanded smoke/dev evaluation cases for backend regression.
- Verification record covering unit tests and, when practical, Agentic RAG
  evaluation.

## Implementation Checkpoint

The first implementation slice adds bounded deterministic Reflection Agent
metadata to the existing Agentic RAG response path without changing the
API-facing compatibility role of `AgentService`.

Completed in this slice:

- additive `agent_state` fields for reflection verdict, checks, revision
  instructions, attempt count, evidence sufficiency, and next action;
- deterministic Reflection Agent verdicts for `approve`, `revise`,
  `ask_clarification`, and `refuse_no_evidence`;
- `CandidateAnswerFactory` and `EvidencePackBuilder` wiring from the current
  clarification, fee-rule, and vector-retrieval paths;
- focused tests for Reflection Agent verdict paths and fee-rule reflection
  metadata.

Later implementation checkpoints in `review.md` record the bounded revise loop,
agent package reorganization, core reusable service moves, Python API contract,
retrieval coverage review, GOV.UK chunking/retrieval hardening, RAGAS-style
evaluation outputs, and the latest `99 passed` pytest result.

## Next Stage

After this stage, proceed to Stage 03 planning. Stage 02 ends when the
thesis-stage two-agent Agentic RAG backend is documented, implemented, tested,
and evaluated enough to support the dissertation experiment.
