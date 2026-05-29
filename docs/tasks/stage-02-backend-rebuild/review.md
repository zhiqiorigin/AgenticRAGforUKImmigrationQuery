# Stage 02 Review And Checkpoints

This file is the running stage record for Stage 02. New implementation notes,
verification results, and residual risks should be appended here as dated
checkpoints instead of creating a new markdown file for every small result.

## Checkpoint 2026-05-21: Planning Baseline

Stage 02 scope was narrowed to the thesis-stage backend rebuild:

```text
Policy Evidence Agent -> Reflection Agent -> revise / clarify / refuse / return
```

Python-BFF integration is deferred to Stage 03, and frontend-BFF integration is
deferred to Stage 04.

## Checkpoint 2026-05-23: Reflection Metadata Slice

Implemented a first bounded Reflection Agent slice:

- additive `agent_state` fields for `reflection_verdict`,
  `reflection_checks`, `revision_instructions`, `reflection_attempt_count`,
  `evidence_sufficiency`, and `next_action`;
- deterministic Reflection Agent verdicts: `approve`, `revise`,
  `ask_clarification`, and `refuse_no_evidence`;
- current `AgentService` response paths now build `EvidencePack` and
  `CandidateAnswer`, then record reflection metadata;
- deterministic fee-rule answers keep a no-revise path when rule exactness and
  citation checks pass.

`CitationVerifier` is kept as a lower-level deterministic checker under the
Reflection Agent boundary. It verifies citation presence, matched fee-rule
citation identity, and expected fee amount presence. Reflection stays bounded
and records verdicts; it does not become an open-ended debate agent.

## Checkpoint 2026-05-23: Policy Evidence Boundary

`AgentService` remains the API-facing compatibility layer, but routing now goes
through the Stage 02 component boundary:

```text
ConversationMemoryService
  -> AgentStateBuilder
  -> PolicyEvidenceAgent
  -> PolicyTaskPlanner
  -> AgentToolPolicy
```

Current Policy Evidence Agent responsibilities:

- receive working state assembled from request and conversation memory;
- plan route, intent, extracted facts, and missing facts;
- isolate selected-tool policy;
- leave tool execution, answer generation, evidence packaging, and reflection
  as explicit downstream boundaries.

## Checkpoint 2026-05-23: Python API Contract

`POST /api/chat/agentic` remains the Stage 03 BFF integration target.

Request fields:

- `question`;
- `top_k`;
- `knowledge_base_id`;
- `conversation_id`;
- `category`;
- `known_facts`;
- `prior_intent`;
- `system_prompt`.

Response fields:

- `question`;
- `answer`;
- `citations`;
- `retrieval_count`;
- `agent_state`;
- `conversation_id`.

Citation fields:

- `source_id`;
- `title`;
- `url`;
- `category`;
- `section_title`;
- `snippet`;
- `score`.

Important `agent_state` fields:

- routing and clarification: `needs_clarification`, `intent`,
  `selected_categories`, `selected_namespace`, `selected_tool`,
  `matched_rule_id`, `extracted_facts`, `missing_facts`,
  `asked_missing_facts`, `asked_missing_fact_keys`, `next_question`;
- verification: `verification_status`, `verification_checks`,
  `unsupported_claims`;
- reflection: `reflection_verdict`, `reflection_checks`,
  `revision_instructions`, `reflection_attempt_count`,
  `evidence_sufficiency`, `next_action`.

Persistence semantics:

- the full `agent_state`, citations, user message, assistant answer, and
  conversation visa category are persisted on assistant turns;
- future routing currently reuses `selected_categories`, `intent`,
  `extracted_facts`, `asked_missing_facts`, and `asked_missing_fact_keys`;
- verification and reflection fields are diagnostic/evaluation-oriented for now.

Error contract:

- invalid `conversation_id`: HTTP `400`, detail `Invalid conversation_id`;
- valid UUID not found: HTTP `404`, detail `Conversation not found`.

There is no streaming Agentic RAG endpoint in Stage 02.

## Checkpoint 2026-05-23: Persistence And Ingestion

Migration policy:

- keep current local `create_all` initialization for Stage 02;
- `app.database.init_db()` creates the PostgreSQL `vector` extension and then
  creates missing SQLAlchemy tables;
- Alembic is configured, but no version files exist under
  `apps/backend-python/alembic/versions`;
- do not add an Alembic baseline until a production-like or shared integration
  database requires repeatable schema promotion.

PostgreSQL/pgvector expectations:

- PostgreSQL on `localhost:5432`;
- database `uk_immigration_rag_db`;
- extension `vector`;
- default `.env.example` connection:
  `postgresql://postgres:postgres@localhost:5432/uk_immigration_rag_db`.

Datetime risk:

- models still use `datetime.utcnow`;
- this causes Python 3.12 deprecation warnings;
- timezone-aware datetime work should be paired with migration policy.

GOV.UK extraction/import commands:

```powershell
cd apps/backend-python
python -m app.scripts.extract_govuk --raw-output data\govuk_raw.jsonl --text-output data\govuk_text.jsonl
python -m app.scripts.import_govuk --file data\govuk_text.jsonl --replace-existing-url
```

Use `--no-vectorize` for metadata-only import.

Generated data rule:

- keep crawl outputs, import JSONL, vectorized chunks, uploads, and evaluation
  result folders local unless a task explicitly asks for sanitized artifacts.

## Checkpoint 2026-05-23: Retrieval And Route Coverage

Chunk and citation metadata:

- `SourceDocument` stores title, URL, category, subcategory, page type, content,
  content hash, crawl/update timestamps, and metadata JSON;
- `DocumentChunk` stores document id, knowledge base id, chunk index, section
  title, content, content hash, embedding, token count, URL, category, and
  metadata JSON;
- citations are built from source title, chunk URL, category, section title,
  content snippet, and retrieval score.

Namespace behavior:

- family: `family-visas`;
- student: `student-visas`;
- work: `work-visas`;
- visitor: `tourist-short-stay-visas`;
- unknown category: no category filter.

Remaining database-backed check:

- inspect actual `document_chunks.category` values after import and confirm
  they match router namespaces.

Title boost review:

- current boosts cover Family Visa, Student Visa, Skilled Worker, Seasonal
  Worker, Standard Visitor, and visitor-visa wording toward Standard Visitor;
- family permit titles are penalized for family visa queries;
- targeted unit tests cover these heuristics without requiring a live vector DB.

Structured fee-rule coverage:

- family partner/parent/child outside the UK;
- family partner/parent/child inside the UK;
- Standard Visitor up to 6 months;
- Student visa main applicant or dependant.

Known gaps:

- Skilled Worker, Health and Care Worker, Graduate, dependants beyond current
  Student wording, IHS, priority services, settlement/ILR, and nationality fees.

Fact extraction currently covers:

- family relationship, application location, sponsor status;
- work sponsor/job offer, salary, occupation code;
- student CAS;
- visitor purpose and duration.

Known fact gaps:

- dependants as first-class facts;
- IHS surcharge context;
- priority/super-priority service facts;
- ILR/settlement facts;
- family financial requirement facts.

Clarification behavior:

- uses category/intent missing facts;
- records asked questions and fact keys in conversation memory;
- skips already asked fact keys before repeating;
- visitor general/eligibility asks one fact at a time;
- family fees ask relationship before location.

## Checkpoint 2026-05-23: Verification

Full Python backend tests:

```powershell
cd apps/backend-python
python -m pytest
```

Latest result after bounded revise loop:

- `54 passed`;
- `17 warnings`.

Warnings:

- Pydantic class-based `Config` deprecation;
- FastAPI `@app.on_event` deprecation;
- SQLAlchemy `datetime.utcnow` deprecation.

Agentic RAG smoke evaluation was attempted:

```powershell
cd apps/backend-python
python -m app.evaluation.run_agent_system_eval
```

Result:

- loaded 12 cases;
- failed 12/12 due to environment, not policy assertions;
- blocker: PostgreSQL connection refused on `localhost:5432`;
- output directory:
  `apps/backend-python/app/evaluation/results/agent_system/20260523_102608`.

Targeted regression coverage now includes:

- Reflection Agent approve/revise/ask-clarification/refuse-no-evidence paths;
- wrong-fee guard for mismatched fee-rule citation;
- no-evidence vector candidate guard;
- retrieval title-boost heuristics for named-route and similar-route cases.

## Checkpoint 2026-05-23: Bounded Revise Loop

Implemented the first bounded revise loop in `AgentService`:

```text
candidate answer
  -> Reflection Agent
  -> approve: return
  -> ask_clarification: return clarification
  -> refuse_no_evidence: return no-evidence fallback
  -> revise: revise once from attached evidence, then reflect again
```

Behavioral constraints:

- deterministic fee-rule answers do not enter the revise loop when rule
  exactness and citation checks pass;
- vector retrieval answers can revise at most once;
- if the revised answer still receives a `revise` or `refuse_no_evidence`
  verdict, the final answer becomes a no-evidence fallback;
- no-evidence and low-evidence vector answers no longer only record diagnostic
  metadata; they return a refusal-style answer instead of unsupported policy
  claims.

Evidence handling changes:

- `EvidencePackBuilder` now marks evidence as `insufficient`, `low`, or
  `sufficient`;
- citations with extremely low retrieval scores are treated as low evidence;
- Reflection Agent treats both `insufficient` and `low` evidence as not enough
  to support a policy answer.

Focused tests added:

- uncited vector answer returns no-evidence fallback;
- low-evidence vector answer returns no-evidence fallback;
- `revise` verdict triggers exactly one bounded revision pass and then returns
  when the second reflection approves.

Verification:

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_service_reflection_loop.py tests/test_reflection_agent.py tests/test_fee_rule_service.py
```

Result: `20 passed`, `8 warnings`.

## Checkpoint 2026-05-23: Agent Package Refactor

Refactored `app/core/agent` to reduce file-level confusion and keep
`AgentService` thin.

Behavioral intent:

- no policy behavior changes;
- preserve `/api/chat/agentic` API response compatibility;
- preserve existing test compatibility for `AgentService.rag_service` and
  `AgentService.reflection_agent`.

New package responsibilities:

- `service.py`: API-facing compatibility layer. It now only loads conversation
  memory, calls `AgentOrchestrator`, persists the response, and exposes
  compatibility proxies.
- `orchestrator.py`: main two-agent flow coordinator.
- `tool_executor.py`: executes clarification, fee-rule, and vector-retrieval
  tools and builds draft responses.
- `response_finalizer.py`: applies reflection metadata, no-evidence fallback,
  and bounded revise-once behavior.
- `README.md`: explains the purpose of each file under `app/core/agent`.

Verification:

```powershell
cd apps/backend-python
python -m pytest
```

Result: `54 passed`, `17 warnings`.

## Checkpoint 2026-05-23: Agent Folder Reorganization

Reorganized `app/core/agent` into subpackages that match the wider backend core
architecture.

Final agent package layout:

```text
app/core/agent/
  service.py              API-facing load/call/persist compatibility layer
  orchestrator.py         Policy Evidence -> tool execution -> Reflection flow
  components/             state, router, planner, policy-evidence boundary
  tools/                  tool selector, tool executor, fee rules, verifier
  reflection/             contracts, evidence pack, candidate, reflection,
                          response finalizer
  memory/                 conversation memory persistence adapter
  README.md               package map and dependency boundaries
```

Core package boundaries were documented in `app/core/README.md`:

```text
agent
  -> rag
      -> retrieval
          -> embedding
      -> llm
      -> citation_builder

ingestion/govuk
  -> vectorization
  -> source/document chunk tables
  -> retrieval
```

Design decision:

- `agent` owns orchestration and policy-answer control flow;
- `rag` owns prompt/context answer generation;
- `retrieval` owns vector search and reranking;
- `embedding` and `llm` own provider abstractions;
- `vectorization` owns chunking/vector creation;
- GOV.UK ingestion stays outside `agent` and only populates data consumed by
  retrieval.

Verification:

```powershell
cd apps/backend-python
python -m pytest
```

Result: `54 passed`, `17 warnings`.

## Checkpoint 2026-05-23: Core-Level Reusable Services

Moved reusable services out of `agent/` so the package boundaries match the
broader backend architecture.

Moved modules:

```text
app/core/agent/memory/conversation_memory.py
  -> app/core/memory/conversation_memory.py

app/core/agent/tools/citation_verifier.py
  -> app/core/verification/citation_verifier.py

app/core/agent/tools/fee_rule_service.py
app/core/agent/tools/fee_rules.json
  -> app/core/rules/
```

Remaining under `agent/tools/`:

- `tool_selector.py`: agent tool names and selection constants;
- `tool_executor.py`: agent-specific adapter that calls rules, verification,
  and RAG services.

Reasoning:

- memory, verification, and deterministic rules are reusable backend
  capabilities;
- agent owns orchestration and tool calling, not the implementation of every
  reusable capability;
- RAG, retrieval, embedding, LLM, and vectorization remain in their existing
  core packages.

Verification:

```powershell
cd apps/backend-python
python -m pytest
```

Result: `54 passed`, `17 warnings`.

## Current Residual Risks

Evaluation methodology is intentionally pending. It should be jointly agreed
before implementation because it affects thesis claims and comparison design.

Pending evaluation decisions:

- final answer-quality dimensions;
- internal Reflection Agent diagnostics;
- labels required in evaluation cases;
- comparison design for Standard RAG, Agentic RAG without Reflection, and
  Agentic RAG with Reflection;
- which automatic checks are regression signals versus thesis-quality evidence.

Implementation risks:

- low-quality or weakly related citations above the current low-score threshold
  can still be treated as sufficient;
- deterministic fee-rule coverage is intentionally narrow;
- no Alembic baseline migration exists;
- datetime defaults are not timezone-aware;
- database-backed retrieval namespace validation is still pending;
- Stage 03 still needs to decide which `agent_state` diagnostics are exposed
  through the BFF and frontend.

## Deferred Gaps Folder

Known shortcomings that should not be implemented immediately are tracked under
`docs/tasks/stage-02-backend-rebuild/gaps/`.

The first deferred item is Query Understanding / Query Rewrite. It is important
for vague, informal, incomplete, or multi-turn questions, but it is intentionally
not implemented in the current pass. The future design should preserve the
original user question and produce internal fields such as normalized question,
retrieval query, detected category, detected intent, extracted facts, and
ambiguity/missing-fact hints.

## Checkpoint 2026-05-24: Documentation Drift Cleanup

Updated the Stage 02 task documents so they match the implementation checkpoints
already recorded in this review:

- Stage 02 is now described as an architecture checkpoint with evaluation
  hardening still active, not as a planning-only checkpoint.
- The bounded revise loop is recorded as implemented and intentionally limited
  to one revision pass.
- The Alembic decision now matches the persistence checkpoint: keep local
  `create_all` for Stage 02 and do not add a baseline migration until a
  production-like or shared integration database requires it.
- Upload notes now describe the backend architecture checkpoint and current
  evaluation follow-up work instead of the original planning PR.

No code behavior changed in this documentation cleanup.

## Checkpoint 2026-05-24: Evaluation Pipeline Hardening

Upgraded the Stage 02 evaluation pipeline so it can support thesis-stage
Agentic RAG comparison and Reflection Agent diagnostics.

Completed:

- rewrote evaluation docs to remove mojibake and document the three-step
  `step1_generate_system_outputs` -> `step2_score_outputs` ->
  `step3_judge_outputs` workflow;
- split cases into `agentic_rag_smoke.jsonl`, `agentic_rag_dev.jsonl`, and
  `agentic_rag_final.jsonl`;
- added case labels for `gold_answer_points`, `gold_sources`, `expected_tool`,
  `expected_reflection_verdict`, `expected_next_action`, and multi-turn
  `expected_carried_facts`;
- made Agentic RAG evaluation execute `turns` sequentially with
  `conversation_id` reuse;
- kept RAG baseline single-turn and gave LLM baseline a user-turn transcript
  for multi-turn cases;
- added export sanitization for common fee and apostrophe mojibake such as
  `拢`, `Â£`, `鈥檙`, and `â€™`;
- added Reflection Agent automatic metrics for decision accuracy, next-action
  accuracy, revise success, false approve, false refusal, no-evidence fallback,
  and carried-fact recall;
- updated chart generation to avoid mojibake and include reflection diagnostics.

Verification:

```powershell
cd apps/backend-python
python -m py_compile app/evaluation/pipelines/system_outputs.py app/evaluation/pipelines/score_outputs.py
python -m pytest tests/test_research_evaluation.py
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/current --output-dir app/evaluation/results/_tmp_score_check
```

Results:

- `py_compile` passed;
- `7 passed`, `1 warning` for `tests/test_research_evaluation.py`;
- scoring existing outputs completed successfully and generated a temporary
  scored-output directory, which was removed after verification.

Remaining:

- run fresh `step1_generate_system_outputs` on the new smoke/dev/final sets
  when local PostgreSQL/pgvector, embeddings, and LLM configuration are
  available;
- use `step3_judge_outputs` after Step 2 has produced scored outputs.

## Checkpoint 2026-05-24: Judge Pipeline And Package Layout

Added a separate Judge / Evaluation Agent stage without changing the production
answer path or the three evaluated systems.

Package layout now keeps top-level `app/evaluation/` focused on CLI entry
points, docs, cases, and results:

```text
app/evaluation/
  step1_generate_system_outputs.py
  step2_score_outputs.py
  step3_judge_outputs.py

  cases/
  results/
  pipelines/
```

Implementation modules now live under `app/evaluation/pipelines/`:

```text
system_outputs.py
score_outputs.py
judge_outputs.py
```

Judge stage behavior:

- reads a `scored_outputs/<run_id>` directory;
- builds blind payloads without exposing system names to the judge prompt;
- calls the configured `LLMService` only during judge scoring;
- supports `--dry-run` to inspect blind payloads without model calls;
- writes `judge_scores.json`, `judge_scores.jsonl`, `judge_summary.json`,
  `judge_review.csv`, `judge_blind_payloads.json`,
  `judge_blind_payloads.jsonl`, `judge_blind_key.json`, `judge_prompt.md`,
  `config.json`, and `summary.md`.

Verification:

```powershell
cd apps/backend-python
python -m py_compile app/evaluation/step1_generate_system_outputs.py app/evaluation/step2_score_outputs.py app/evaluation/step3_judge_outputs.py app/evaluation/pipelines/system_outputs.py app/evaluation/pipelines/score_outputs.py app/evaluation/pipelines/judge_outputs.py
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py
python -m app.evaluation.step3_judge_outputs --input-dir app/evaluation/results/scored_outputs/20260523_164655 --output-dir app/evaluation/results/_tmp_judge_check --dry-run --limit 2
```

Results:

- `py_compile` passed;
- `12 passed`, `1 warning`;
- judge dry-run wrote the expected temporary output and it was removed after
  verification.

## Checkpoint 2026-05-25: Dev Evaluation Improvement Schedule

Reviewed the latest 17-case development evaluation run generated from
`app/evaluation/cases/agentic_rag_dev.jsonl`.

Recorded follow-up work in:

```text
docs/tasks/stage-02-backend-rebuild/evaluation-improvement-schedule-2026-05-25.md
```

Key findings:

- Agentic RAG is directionally stronger than the baselines on clarification,
  citation precision/recall, high-risk proxy rate, tool selection, and
  reflection diagnostics.
- Judge scores still show only a modest correctness margin over Standard RAG,
  so answer-quality work remains important.
- The highest-priority failure is the no-evidence case
  `insufficient_evidence_wrong_route`, where Agentic RAG approved a response
  with irrelevant settlement citations instead of returning the expected
  `refuse_no_evidence` path.
- Clarification answers need to surface the specific missing facts already
  present in `agent_state`.
- `mean_missing_fact_recall` is likely undercounted because scoring compares
  required fact keys against natural-language missing-fact text instead of
  structured keys.
- Vector-retrieval citations need deduplication and stronger intent-aware
  filtering.
- Multi-turn eligibility generation needs to stay focused on the original user
  task while using carried facts.
- Judge output validation needs hardening because two Agentic RAG records were
  dropped from the judge summary due to invalid numeric fields.

No code behavior changed in this documentation update.

## Checkpoint 2026-05-26: Layered RAGAS-Style Evaluation Proxies

Improved the Stage 02 Step 2 scoring pipeline using the RAG evaluation notes in
`docs/Learning/ragevaluation.md`.

Changed evaluation behavior:

- kept Step 2 focused on trace-based layered metrics from the saved RAG run:
  context precision, context recall, context hit rate, context MRR, answer
  point recall, latency, cost, and runtime errors;
- added rule-based failure attribution across retrieval, generation, agent,
  reflection, and system stages;
- removed generated HTML charts so outputs stay file-based and easier to
  inspect through `summary.md`, JSON, JSONL, and CSV;
- exported `ragas_dataset.jsonl` and `ragas_dataset.csv` with `user_input`,
  `response`, `retrieved_contexts`, `reference`, `reference_contexts`, and
  metadata for Step 4 RAGAS runs.

Verification:

```powershell
cd apps/backend-python
python -m py_compile app/evaluation/pipelines/score_outputs.py
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/current --output-dir app/evaluation/results/_tmp_ragas_score_check
```

Results:

- `py_compile` passed;
- `17 passed`, `1 warning`;
- Step 2 regenerated scored outputs, human review files, and the new
  RAGAS-compatible export files from existing system outputs.

## Checkpoint 2026-05-26: Step 4 RAGAS Adapter And 0-1 Score Normalization

Added real RAGAS framework integration after the deterministic Step 2 scoring
stage. Step 4 is now the main semantic comparison stage; Step 3 judge remains
an optional scenario-specific review layer.

Changed evaluation behavior:

- added `step4_run_ragas_scores.py` and `pipelines/ragas_outputs.py`;
- Step 4 reads Step 2 `ragas_dataset.jsonl`;
- default RAGAS metrics are `context_precision`, `context_recall`,
  `faithfulness`, and `answer_relevancy`;
- Step 4 writes `ragas_scores.json`, `ragas_scores.jsonl`,
  `ragas_summary.json`, `ragas_review.csv`, and `summary.md`;
- Step 4 supports `--dry-run` to verify inputs without calling RAGAS / LLM;
- Step 3 judge outputs use the 0 / 0.5 / 1 rubric from the RAG evaluation
  notes and remain useful for optional UK visa scenario review;
- `ragas` and `datasets` were added to Python backend requirements.

Verification:

```powershell
cd apps/backend-python
python -m pip install ragas datasets
python -m py_compile app/evaluation/pipelines/score_outputs.py app/evaluation/pipelines/judge_outputs.py app/evaluation/pipelines/ragas_outputs.py app/evaluation/step4_run_ragas_scores.py
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py tests/test_ragas_outputs.py
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/current --output-dir app/evaluation/results/_tmp_norm_score_check
python -m app.evaluation.step4_run_ragas_scores --input-dir app/evaluation/results/_tmp_norm_score_check/current --output-dir app/evaluation/results/_tmp_ragas_step4_check --dry-run --limit 2
```

Results:

- installed `ragas 0.4.3`;
- `py_compile` passed;
- `20 passed`, `1 warning`;
- Step 2 generated normalized scoring output and RAGAS export;
- Step 4 dry-run generated RAGAS output files from the Step 2 export.

Residual risk:

- installing RAGAS upgraded `rich` to `14.3.4`, while the current global
  environment has `streamlit 1.37.1` requiring `rich<14`. This did not break
  the backend evaluation tests above, but the environment conflict should be
  isolated with a virtual environment if Streamlit tools are used in the same
  Python environment.
## Checkpoint 2026-05-25: Dev Evaluation Improvement Tasks Implemented

Implemented the first-pass fixes from the Stage 02 evaluation improvement
schedule.

Changed behavior:

- clarification responses now include the concrete next missing-fact question;
- Agentic vector retrieval deduplicates citations and caps exposed citations to
  the strongest distinct GOV.UK sources;
- reflection treats answers that admit insufficient GOV.UK evidence as
  `refuse_no_evidence` and clears irrelevant citations;
- multi-turn Student and Skilled Worker eligibility follow-ups use focused
  retrieval queries built from carried facts;
- missing-fact recall scoring maps configured missing questions back to
  structured fact keys before falling back to text matching;
- judge score validation repairs numeric strings and decimal values when they
  can be safely coerced into the expected integer range.

Verification:

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_service_reflection_loop.py tests/test_research_evaluation.py tests/test_judge_outputs.py
python -m app.evaluation.step1_generate_system_outputs --cases app/evaluation/cases/agentic_rag_dev.jsonl --top-k 5
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/current
python -m app.evaluation.step3_judge_outputs --input-dir app/evaluation/results/scored_outputs/current
```

Results:

- targeted tests: `23 passed`, `1 warning`;
- full 17-case dev run completed for `llm_baseline`, `rag_baseline`, and
  `agentic_rag`;
- Agentic RAG automatic high-risk proxy rate improved to `0.0`;
- Agentic RAG no-evidence fallback accuracy improved to `1.0`;
- Agentic RAG false approve rate improved to `0.0`;
- Agentic RAG missing-fact recall improved to `1.0`;
- Agentic RAG citation precision improved to `0.9167` with citation recall
  remaining `1.0`;
- judge scoring completed with `judged_count: 51` and `error_count: 0`.

Residual risk:

- LLM-as-judge still gives Standard RAG slightly higher mean correctness and
  groundedness on this run, while Agentic RAG leads on completeness,
  clarification quality, safety, and fee/rule exactness. The next work should
  focus on answer wording and citation usefulness, not just automatic safety
  controls.

## Checkpoint 2026-05-25: Structure-Aware Chunking Idea Added

Recorded a Stage 02 follow-up architecture idea for improving GOV.UK retrieval
quality by using the original HTML hierarchy during chunking.

Current issue:

- crawler storage keeps GOV.UK page HTML, but the conversion step flattens
  `.govuk-govspeak` / `main` into plain text;
- vectorization then applies recursive character splitting to the cleaned text;
- this can separate headings from list items, fee rows, document requirements,
  exceptions, and eligibility conditions, which weakens retrieval and citation
  usefulness.

Proposed direction:

- parse GOV.UK HTML into ordered structural nodes for headings, paragraphs,
  lists, tables, and process blocks;
- chunk by semantic section first, then only split oversized sections;
- carry heading breadcrumbs and content type into both `DocumentChunk`
  metadata and embedding text;
- keep the current text chunker as a fallback for records without HTML
  structure;
- compare against the current pipeline using citation precision, citation
  usefulness, groundedness, and difficult document/eligibility/no-evidence
  cases.

No code behavior changed in this documentation update.
