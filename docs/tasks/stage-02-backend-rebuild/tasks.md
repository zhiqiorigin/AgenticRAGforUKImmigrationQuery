# Stage 02 Backend Rebuild Tasks

Overall task: implement the thesis-stage two-agent Agentic RAG architecture in
`apps/backend-python`: a Policy Evidence Agent with structured tool use and a
Reflection Agent that returns bounded verification feedback before Stage 03
Python-BFF integration.

## Current Baseline

- [x] Inspect Stage 01 records and next-stage notes.
- [x] Inspect `apps/backend-python` structure and key RAG/agent files.
- [x] Run Python backend tests.
- [x] Record current progress and Stage 02 plan.
- [x] Audit Stage 02 scope and defer BFF work to Stage 03.
- [x] Create Stage 02 development branch: `stage-02-backend-rebuild`.
- [x] Prepare Stage 02 planning checkpoint for upload.

## Recommended Execution Order

1. Clean the backend README enough that setup, tests, and current architecture
   are understandable.
2. Audit the current Agentic RAG flow without changing behavior.
3. Prepare the backend-python agent package structure for thesis-stage
   two-agent development.
4. Lock the thesis-stage target architecture:
   `Policy Evidence Agent -> Reflection Agent -> revise / clarify / refuse /
   return`.
5. Select evaluation metrics from relevant RAG/LLM evaluation literature.
6. Run or record the current evaluation baseline.
7. Implement Policy Evidence Agent state, planning, tool policy, and evidence
   pack behavior.
8. Implement bounded Reflection Agent verdicts and at most one revise loop.
9. Expand route/rule/retrieval coverage only after metrics and the first
   architecture priorities are clear.
10. Write lightweight Python API notes for Stage 03 Python-BFF integration.
11. Run verification gates and record residual risks.

## Documentation And Setup

- [x] Rewrite `apps/backend-python/README.md` so it matches the current
      Agentic RAG backend.
- [x] Fix or replace mojibake evaluation documentation and generated-output
      text as the next Stage 02 hardening task.
- [x] Document `.env` requirements for database, LLM, embedding provider, CORS,
      and ports.
- [x] Document local startup, direct Agentic RAG chat, ingestion, test, and
      evaluation commands.
- [x] Document generated-data and secrets rules for backend work.

## Agentic RAG Core Architecture

- [x] Review the current agent flow across router, fact extractor, tool
      selector, agent service, RAG service, citation verifier, and conversation
      memory.
- [x] Identify architecture weak points that can cause wrong route selection,
      missing clarification, unsupported claims, or wrong fee/rule answers.
- [x] Define the target agent flow for routing, clarification, structured rule
      lookup, retrieval fallback, citation verification, and response state.
- [x] Update backend architecture docs to define thesis-stage two-agent
      Agentic RAG with Policy Evidence Agent and Reflection Agent.
- [x] Prepare package skeleton for thesis-stage agent architecture:
      `contracts.py`, `policy_evidence.py`, `reflection.py`, `evidence.py`,
      and `orchestrator.py`.
- [x] Split thesis-stage agent package into component boundaries:
      `state.py`, `planner.py`, `tool_policy.py`, `candidate.py`,
      `evidence.py`, `reflection.py`, `policy_evidence.py`, and
      `orchestrator.py`.
- [x] Define the Policy Evidence Agent responsibilities in code terms:
      state builder, policy task planner, tool policy, tool execution,
      evidence pack, grounded answer generation.
- [x] Define the Reflection Agent responsibilities in code terms:
      candidate answer inspection, citation support, rule exactness, evidence
      sufficiency, unsupported claims, and structured verdict.
- [x] Prioritize the first architecture implementation pass using current
      baseline failures and selected diagnostic metrics.
- [x] Implement the highest-priority two-agent architecture improvements.
- [x] Add focused tests for changed agent behavior.

## Thesis Two-Agent Implementation

- [x] Decide the implementation shape for Reflection Agent:
      deterministic checks first, optional LLM critique later, or hybrid.
- [x] Define file-level implementation slices for the two-agent flow:
      schemas, reflection service, agent service orchestration, RAG/evidence
      packaging, tests, and evaluation updates.
- [x] Keep `AgentService` as the API-facing compatibility layer while moving
      thesis-stage behavior into componentized agent modules.
- [x] Implement `AgentStateBuilder` integration with `ConversationMemoryService`
      without moving persistence logic into the agent core.
- [x] Implement `PolicyTaskPlanner` as the wrapper around router/fact extraction
      before adding new planning behavior.
- [x] Implement `AgentToolPolicy` so selected-tool decisions stay testable
      outside orchestration.
- [x] Implement `CandidateAnswerFactory` and `EvidencePackBuilder` as the
      boundary between answer generation and reflection.
- [x] Define initial candidate answer and evidence-pack data contracts before adding
      reflection logic.
- [x] Add or extend schemas for Reflection Agent verdict:
      `approve`, `revise`, `ask_clarification`, `refuse_no_evidence`.
- [x] Add structured reflection checks for citation support, rule exactness,
      evidence sufficiency, missing facts, and unsupported claims.
- [x] Store reflection decision, checks, unsupported claims, and revision
      instructions in `agent_state`.
- [x] Decide whether `CitationVerifier` is renamed, wrapped, or kept as a
      lower-level checker under Reflection Agent.
- [x] Add a bounded revise loop: generate -> reflect -> revise once ->
      return/clarify/refuse.
- [x] Add a clear no-revise path for deterministic rule answers that are
      already approved by rule exactness and citation checks.
- [x] Ensure Reflection Agent cannot override deterministic fee/rule answers
      without rule-based evidence.
- [x] Ensure no-evidence and low-evidence cases return a refusal or
      clarification instead of unsupported policy claims.
- [x] Keep the Reflection Agent bounded and structured, not an open-ended
      agent-to-agent debate.
- [x] Add unit tests for approve, revise, ask-clarification, and
      refuse-no-evidence verdict paths.
- [x] Add regression tests for wrong-fee prevention after reflection.
- [x] Add regression tests for vector retrieval answers that lack sufficient
      citation support.

## Data Contracts And State

- [x] Extend `AgentState` with thesis-stage fields:
      `reflection_verdict`, `reflection_checks`, `revision_instructions`,
      `reflection_attempt_count`, `evidence_sufficiency`, and `next_action`.
- [x] Define an initial internal `CandidateAnswer` contract carrying answer text,
      citations, selected tool, matched rule, evidence pack, and extracted
      facts.
- [x] Define an initial internal `EvidencePack` contract carrying retrieved chunks,
      rule matches, citations, scores, source URLs, and missing evidence notes.
- [x] Extend `CandidateAnswer` and `EvidencePack` as implementation reveals
      missing fields for reflection and evaluation.
- [x] Ensure API response compatibility: new fields should be additive and not
      break existing frontend/BFF consumers.
- [x] Document which fields are persisted in conversation memory and which are
      only diagnostic for evaluation.

## Evaluation Methodology And Metrics

- [x] Review relevant RAG/LLM evaluation papers and extract candidate metrics.
- [x] Decide which metrics are final answer-quality metrics and which are only
      agent-internal diagnostic metrics.
- [x] Define final evaluation dimensions for correctness, completeness,
      groundedness, citation support, clarification quality, unsupported risk,
      and fee/rule exactness.
- [x] Add Reflection Agent metrics: reflection decision accuracy, revise
      success rate, false approve rate, false refusal rate, and no-evidence
      fallback correctness.
- [x] Define labels required in evaluation cases for reflection expected
      decision, expected unsupported claims, expected citations, and expected
      next action.
- [x] Add comparison dimensions for thesis reporting:
      LLM baseline vs Standard RAG vs Agentic RAG, with citation metrics limited
      to RAG-capable systems.
- [x] Update evaluation docs to explain metric choice and limitations.
- [x] Update evaluation scripts or summaries so selected metrics can identify
      weak cases.
- [x] Use evaluation outputs to prioritize Policy Evidence Agent,
      Reflection Agent, rule, or retrieval improvements.
- [x] Add optional LLM-as-judge evaluation stage that scores saved outputs
      using a blind, structured rubric while preserving deterministic metrics
      as the primary regression signal.
- [x] Add judge output files:
      `judge_scores.json`, `judge_summary.json`, `judge_review.csv`,
      `judge_blind_payloads.json`, `judge_blind_key.json`, `judge_prompt.md`,
      and `config.json`.
- [x] Keep evaluation outputs file-based and omit generated HTML charts.
- [ ] Calibrate LLM-as-judge scores against a small human blind-review sample.
- [x] Add an evaluation next-steps guide describing the required sequence,
      outputs, judge-agent design, and rerun rules.

## Lightweight Python API Notes

- [x] Document `POST /api/chat/agentic` request and response contract.
- [x] Document citation fields and how the UI should display them.
- [x] Document `agent_state` semantics for clarification, selected tool,
      verification status, and unsupported claims.
- [x] Document Reflection Agent fields in `agent_state`, including verdict,
      checks, revision instructions, and whether a revise loop occurred.
- [x] Confirm error contract for invalid and missing `conversation_id`.
- [x] Record that streaming endpoint scope is outside the thesis-stage Stage 02
      implementation unless explicitly reprioritized.

## Persistence And Migrations

- [x] Decide migration policy: Alembic baseline migration vs local-only
      `create_all`.
- [x] Decide not to add an Alembic baseline migration in Stage 02 unless a
      production-like or shared integration database requires it.
- [x] Confirm PostgreSQL + pgvector setup instructions.
- [x] Check model defaults for timezone-aware datetime use.

## Route And Rule Coverage

- [ ] Expand fee rules beyond the current first set where product scope needs
      deterministic answers.
- [ ] Add tests for any new fee rules.
- [x] Review fact extraction coverage for family, student, work, visitor,
      dependants, IHS, priority service, and ILR/settlement.
- [x] Harden clarification ordering so repeated questions are avoided.
- [x] Review citation verifier behavior for vector retrieval answers, not only
      fee-rule answers.
- [x] Keep wrong-fee regression checks in evaluation summaries.

## Retrieval And GOV.UK Ingestion

- [x] Run or document GOV.UK extraction/import flow.
- [x] Verify document chunks include title, URL, category, section title, and
      source snippets needed by citations.
- [ ] Design a structure-aware GOV.UK chunking pipeline that uses the original
      HTML hierarchy instead of only flattening pages to plain text before
      vectorization.
      Basic architecture idea:
      keep the crawler's `.govuk-govspeak` / `main` HTML as the source of
      structure; parse `h1`, `h2`, `h3`, paragraphs, lists, tables, and GOV.UK
      step/process blocks into ordered content nodes; build chunks around
      semantic sections rather than arbitrary character windows; carry the
      heading breadcrumb into each chunk, for example
      `page title > h2 > h3`; preserve list/table boundaries when possible so
      document requirements, fee rows, eligibility conditions, and exceptions do
      not get split away from their headings.
- [ ] Define a structured chunk contract for GOV.UK pages:
      `page_title`, `section_title`, `heading_path`, `heading_level`,
      `content_type`, `ordinal_path`, `url`, optional fragment anchor,
      `category`, `page_type`, `token_count`, and original text. Use this
      metadata both in embedding text and in citations.
- [ ] Add a semantic chunker under `core/vectorization` or
      `ingestion/govuk` that first packs content by section and only uses
      recursive text splitting inside oversized sections.
- [ ] Update embedding text construction so embeddings include the structural
      context, for example page title, category, heading path, content type,
      and then section content.
- [ ] Keep a compatibility fallback to the current plain-text chunker for
      imported records that do not include HTML structure.
- [ ] Add retrieval/evaluation checks comparing current text-only chunks with
      structure-aware chunks on document, eligibility, fee, and no-evidence
      cases, with attention to citation precision, citation usefulness, and
      answer groundedness.
- [ ] Validate category/namespace filters against actual imported data.
- [x] Review title boost heuristics for similar visa routes.
- [x] Add targeted retrieval tests where mocks can cover ranking/filtering
      behavior without requiring a live vector database.

## Evaluation

- [x] Keep the fast smoke set for regression.
- [x] Split evaluation cases into smoke/dev/final sets.
- [x] Review the 17-case `agentic_rag_dev.jsonl` run and record the next
      evaluation improvement schedule in
      `evaluation-improvement-schedule-2026-05-25.md`.
- [x] Fix no-evidence fallback after the dev run exposed a false approve on
      `insufficient_evidence_wrong_route`.
- [x] Make clarification answers surface the specific missing facts instead of
      returning only a generic clarification placeholder.
- [x] Update missing-fact recall scoring to prefer structured keys such as
      `asked_missing_fact_keys` before falling back to natural-language
      matching.
- [x] Deduplicate and filter vector-retrieval citations so document,
      eligibility, and general-route answers expose only directly supporting
      GOV.UK sources.
- [x] Improve multi-turn eligibility answer focus so final answers use carried
      facts to answer the original task rather than drifting to a retrieved
      subtopic.
- [x] Harden judge output validation, repair, or retry behavior so invalid
      numeric fields do not silently remove cases from system-level summaries.
- [ ] Add broader dev cases for graduate, health and care worker, dependants,
      IHS surcharge, priority service, settlement/ILR, refusals, and misleading
      assumptions.
- [ ] Add reflection-specific cases where the first candidate answer should be
      approved, revised, clarified, or refused.
- [ ] Add insufficient-evidence cases to verify no-evidence fallback behavior.
- [x] Fix GOV.UK text encoding issues where `£` and apostrophes appear as
      mojibake in answers and citation snippets.
- [x] Add `gold_sources` to RAG/Agentic RAG evaluation cases so citation
      precision and recall become interpretable.
- [x] Add `gold_answer_points` for fee, eligibility, and document cases so
      answer correctness can be checked beyond behavior proxies.
- [x] Add multi-turn intent/fact carry-over cases for family fees, Student CAS,
      Skilled Worker sponsor/salary, and visitor purpose/duration.
- [x] Improve automatic answer-type classification for mixed direct answers
      with follow-up questions.
- [ ] Run Agentic RAG evaluation when local model/vector data are available.
- [ ] Generate/update comparison notes after evaluation.
- [ ] Keep blind human review workflow for final answer-quality evidence.
- [ ] Treat automatic metrics as regression and diagnostic evidence unless the
      chosen evaluation methodology says otherwise.
- [x] Add RAGAS-style layered evaluation proxies and RAGAS-compatible exports
      so retrieval quality, answer coverage, context quality, and failure
      attribution can be inspected before running external judge/RAGAS tools.
- [x] Promote Step 4 RAGAS framework scoring over Step 2 exports as the main
      semantic comparison stage, with Step 3 judge kept as optional review.
- [ ] Update stale deferred-gap notes so they match the implemented bounded
      revise loop and current evaluation-first priority.

## Verification Gates

- [x] `python -m pytest` passes from `apps/backend-python`.
- [x] Agentic RAG smoke evaluation runs or blocker is documented.
- [x] Backend docs are readable and current.
- [x] Selected evaluation metrics are documented with paper-backed rationale and
      connected to the final smoke/dev/final case split.
- [x] Reflection Agent verdict paths are covered by focused tests.
- [x] Revise loop is bounded and covered by tests.
- [x] Evaluation outputs can guide Agentic RAG improvement priorities.
- [x] Python API notes are ready for Stage 03 Python-BFF integration.
- [x] Residual risks are recorded before Stage 03.
