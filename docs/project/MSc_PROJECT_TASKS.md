# MSc Project Task Board

Project: UK Immigration Agentic RAG Assistant  
Current focus: Build a research-oriented Agentic RAG system using cleaned GOV.UK immigration data.

## Project Positioning

This project develops an Agentic RAG system for UK immigration advice. The system uses official GOV.UK immigration guidance as its knowledge source and aims to help non-expert users understand visa and immigration requirements through grounded answers, citations, clarification questions, and application-stage support.

The project should demonstrate whether Agentic RAG improves answer accuracy, source traceability, and practical usefulness compared with a general-purpose LLM and a standard non-agentic RAG baseline.

## Current Status

| Area | Status | Notes |
| --- | --- | --- |
| GOV.UK data crawling | Done | Immigration-related GOV.UK pages have been collected. |
| GOV.UK data cleaning | Done | Cleaned data is ready for downstream use. |
| Python backend | In progress | FastAPI backend exists and should become the main research backend. |
| NestJS backend | Legacy/reference | Keep as architecture reference, but avoid expanding it for the MSc core. |
| Frontend | Not started | Current React app is still close to the default Vite template. |
| Evaluation | Not started | Need baseline comparison and test question set. |
| Dissertation | In progress | Scoping document exists and should be expanded into the final dissertation. |

## Milestone Overview

| Milestone | Goal | Target Output | Status |
| --- | --- | --- | --- |
| M0 | Project rename and scope alignment | Updated README and architecture docs | Not started |
| M1 | Knowledge base import | Clean GOV.UK data searchable in Python backend | Not started |
| M2 | Standard RAG baseline | Working RAG API with citations | Not started |
| M3 | Agentic RAG | Clarification, retrieval planning, and answer verification | Not started |
| M4 | Frontend prototype | Chat UI with evidence panel | Not started |
| M5 | Evaluation | LLM vs RAG vs Agentic RAG results | Not started |
| M6 | Dissertation and demo | Final report, screenshots, demo script | Not started |

## Phase 0: Project Scope and Documentation

Goal: Convert the repository identity from a generic memory / enterprise knowledge system into a UK immigration Agentic RAG research project.

- [ ] Rename project description to `UK Immigration Agentic RAG Assistant`.
- [ ] Update root `Readme.md`.
- [ ] Update `apps/backend-python/README.md`.
- [ ] Update or create architecture documentation for the new immigration-focused system.
- [ ] Add legal and ethical disclaimer: this system provides information support, not formal legal advice.
- [ ] Document official data source: GOV.UK immigration pages.
- [ ] Document research comparison: general LLM vs standard RAG vs Agentic RAG.
- [ ] Mark NestJS backend as legacy/reference in documentation.

Acceptance criteria:

- A new reader can understand the MSc topic within 2 minutes of opening the README.
- The README clearly explains the research goal, system architecture, data source, and evaluation plan.

## Phase 1: Knowledge Base Import

Goal: Load the cleaned GOV.UK data into the Python RAG backend and make it searchable.

- [x] Crawl GOV.UK immigration data.
- [x] Clean GOV.UK immigration data.
- [ ] Confirm final cleaned data file path.
- [ ] Define canonical data schema.
- [ ] Ensure each record contains `title`, `url`, `category`, `content`, and source metadata.
- [ ] Create or update import script for cleaned JSONL/text data.
- [ ] Store documents and chunks in the Python backend database.
- [ ] Generate embeddings for all imported chunks.
- [ ] Verify pgvector similarity search works on imported GOV.UK data.
- [ ] Add basic import logs and error reporting.

Recommended canonical schema:

```json
{
  "id": "unique-page-or-section-id",
  "title": "Skilled Worker visa",
  "url": "https://www.gov.uk/skilled-worker-visa",
  "category": "work-visas",
  "section": "Eligibility",
  "content": "Main cleaned text content...",
  "metadata": {
    "source": "GOV.UK",
    "crawled_at": "YYYY-MM-DD",
    "content_type": "guidance"
  }
}
```

Acceptance criteria:

- At least 3-4 target visa categories are searchable.
- Retrieval returns relevant chunks with title and source URL.
- The import process can be repeated without corrupting the database.

## Phase 2: Standard RAG Baseline

Goal: Build a stable non-agentic RAG baseline for later comparison.

- [ ] Implement or confirm basic RAG endpoint.
- [ ] Support user question input.
- [ ] Embed the user query.
- [ ] Retrieve top-k relevant GOV.UK chunks.
- [ ] Generate an answer using retrieved context.
- [ ] Return citations with every RAG answer.
- [ ] Include source title, URL, category, chunk content, and similarity score.
- [ ] Add category filtering, such as student, work, family, and visitor visas.
- [ ] Add fallback behavior when sources are insufficient.
- [ ] Add system prompt requiring source-grounded answers only.

Suggested API:

```text
POST /api/chat/rag
POST /api/chat/simple
GET /api/documents
GET /api/sources/{id}
```

Acceptance criteria:

- The system can answer representative factual UK immigration questions.
- Each answer includes visible and inspectable GOV.UK citations.
- The system says it cannot answer when retrieved evidence is insufficient.

## Phase 3: Agentic RAG

Goal: Extend the standard RAG baseline into an Agentic RAG system with planning, clarification, and verification.

### 3.1 Agent Workflow

- [ ] Design the Agentic RAG workflow.
- [ ] Implement intent classification.
- [ ] Implement missing information detection.
- [ ] Implement retrieval planning.
- [ ] Implement answer generation with citations.
- [ ] Implement answer verification against retrieved evidence.
- [ ] Return structured agent state to the frontend.

Suggested workflow:

```text
User query
  -> Intent classifier
  -> Missing information checker
  -> Retrieval planner
  -> GOV.UK retrieval tool
  -> Answer generator
  -> Citation verifier
  -> Final response
```

### 3.2 Clarification Agent

- [ ] Detect underspecified immigration questions.
- [ ] Ask follow-up questions when required.
- [ ] Track multi-turn user answers.
- [ ] Continue retrieval only after required information is available.

Example clarification targets:

- Visa category
- Nationality
- Current location
- Sponsor status
- Salary
- Relationship status
- Study level
- Intended duration of stay

### 3.3 Retrieval Planner

- [ ] Map user intent to visa categories.
- [ ] Select relevant GOV.UK sections before retrieval.
- [ ] Support multi-hop retrieval for scenario questions.
- [ ] Log selected categories and retrieval steps.

### 3.4 Citation Verifier

- [ ] Identify key claims in generated answers.
- [ ] Check whether each key claim is supported by retrieved evidence.
- [ ] Downgrade or remove unsupported claims.
- [ ] Add uncertainty language when evidence is incomplete.

Acceptance criteria:

- Agentic RAG asks useful clarification questions for ambiguous scenarios.
- Agentic RAG gives more grounded answers than standard RAG in multi-turn cases.
- The agent workflow is simple enough to explain clearly in the dissertation.

## Phase 4: Frontend Prototype

Goal: Build a frontend that makes the system usable, inspectable, and strong as a portfolio project.

### 4.1 App Foundation

- [ ] Replace default Vite page.
- [ ] Create application layout.
- [ ] Add API client for Python backend.
- [ ] Add loading, error, and empty states.
- [ ] Add responsive layout for desktop and mobile.

### 4.2 Chat Assistant

- [ ] Build chat interface.
- [ ] Support multi-turn conversation.
- [ ] Display user messages and assistant responses.
- [ ] Show clarification questions clearly.
- [ ] Show answer confidence or uncertainty state.
- [ ] Add legal information disclaimer.

### 4.3 Evidence Panel

- [ ] Display retrieved GOV.UK sources beside the answer.
- [ ] Show title, URL, category, and relevant snippet.
- [ ] Allow users to open original GOV.UK page.
- [ ] Highlight which source supports which answer.
- [ ] Distinguish retrieved source text from generated explanation.

### 4.4 Application Checklist

- [ ] Add visa category selection.
- [ ] Show application-stage checklist.
- [ ] Include eligibility, documents, application, fees/timeline, and after-submission stages.
- [ ] Link checklist items to GOV.UK evidence when possible.

### 4.5 Evaluation Demo View

- [ ] Add a small demo page for fixed evaluation questions.
- [ ] Let user run or view outputs from LLM, RAG, and Agentic RAG.
- [ ] Display citations and differences clearly.

Acceptance criteria:

- The user can ask an immigration question and inspect the evidence without leaving the app.
- The UI clearly communicates uncertainty, citations, and disclaimers.
- The app is polished enough to use in a dissertation demo.

## Phase 5: Evaluation

Goal: Produce research evidence that the Agentic RAG system improves over baselines.

### 5.1 Evaluation Dataset

- [ ] Create factual question set.
- [ ] Create scenario-based question set.
- [ ] Create ambiguous or underspecified question set.
- [ ] Define expected answer points or expected source URLs.
- [ ] Store evaluation questions in a structured file.

Recommended dataset:

| Question Type | Count | Purpose |
| --- | ---: | --- |
| Factual single-turn | 40 | Test direct policy retrieval |
| Scenario-based | 20 | Test reasoning over user circumstances |
| Ambiguous questions | 20 | Test clarification behavior |

### 5.2 Baselines

- [ ] Run general LLM without retrieval.
- [ ] Run standard RAG.
- [ ] Run Agentic RAG.
- [ ] Store outputs consistently for comparison.

### 5.3 Metrics

- [ ] Answer correctness.
- [ ] Citation accuracy.
- [ ] Evidence groundedness.
- [ ] Hallucination rate.
- [ ] Clarification effectiveness.
- [ ] Response completeness.
- [ ] Response clarity.
- [ ] Latency.

Suggested 1-5 scoring rubric:

| Metric | 1 | 3 | 5 |
| --- | --- | --- | --- |
| Correctness | Mostly wrong | Partially correct | Correct and specific |
| Citation accuracy | Unsupported | Some relevant evidence | Fully supported by sources |
| Groundedness | Many unsupported claims | Mixed support | Claims grounded in retrieved text |
| Clarification | No useful follow-up | Some follow-up | Asks necessary and targeted questions |
| Clarity | Confusing | Understandable | Clear and structured |

### 5.4 Analysis

- [ ] Create comparison tables.
- [ ] Create charts for main metrics.
- [ ] Analyze typical success cases.
- [ ] Analyze failure cases.
- [ ] Discuss limitations.

Acceptance criteria:

- The dissertation can show clear experimental comparison between three systems.
- Results include both quantitative scores and qualitative error analysis.

## Phase 6: Dissertation and Demo

Goal: Convert the system and evaluation into a coherent MSc dissertation.

- [ ] Expand background and related work from the scoping document.
- [ ] Write requirements section.
- [ ] Write system design section.
- [ ] Write implementation section.
- [ ] Write evaluation methodology.
- [ ] Add results tables and charts.
- [ ] Add discussion and limitations.
- [ ] Add ethical considerations.
- [ ] Prepare screenshots.
- [ ] Prepare final demo script.
- [ ] Freeze code before final writing.

Suggested dissertation structure:

```text
1. Introduction
2. Background and Related Work
3. Requirements and System Design
4. Implementation
5. Evaluation Methodology
6. Results and Discussion
7. Limitations and Ethical Considerations
8. Conclusion and Future Work
```

Acceptance criteria:

- The dissertation tells one clear story: Agentic RAG for trustworthy UK immigration information support.
- Implementation and evaluation are aligned with the original research aim.

## Immediate Sprint

Recommended next sprint: 7 days.

| Day | Task | Status |
| --- | --- | --- |
| Day 1 | Update README and project positioning | Not started |
| Day 2 | Confirm cleaned GOV.UK data schema and file path | Not started |
| Day 3 | Build or update data import script | Not started |
| Day 4 | Import data into Python backend and generate embeddings | Not started |
| Day 5 | Run standard RAG query with citations | Not started |
| Day 6 | Create 20-30 initial evaluation questions | Not started |
| Day 7 | Document baseline results and design Agentic workflow | Not started |

## Priority Backlog

### High Priority

- [ ] Update project README.
- [ ] Import cleaned GOV.UK data into Python backend.
- [ ] Complete standard RAG endpoint.
- [ ] Return citations with source URLs.
- [ ] Create initial evaluation question set.
- [ ] Design Agentic RAG workflow.
- [ ] Replace default frontend with real assistant UI.

### Medium Priority

- [ ] Add category filtering.
- [ ] Add application checklist.
- [ ] Add evaluation demo page.
- [ ] Add answer verification step.
- [ ] Add structured logs for retrieval and agent decisions.

### Low Priority

- [ ] Add authentication.
- [ ] Add complex admin dashboard.
- [ ] Add multi-agent collaboration.
- [ ] Add full document upload workflow for non-GOV.UK documents.
- [ ] Add knowledge graph.

## Decisions Log

| Date | Decision | Reason |
| --- | --- | --- |
| 2026-04-22 | Use Python FastAPI as the main MSc backend | Easier for RAG experiments, evaluation scripts, and dissertation evidence. |
| 2026-04-22 | Keep NestJS backend as legacy/reference | Avoid splitting effort across two backend implementations. |
| 2026-04-22 | Use GOV.UK immigration data as the official knowledge source | Public, authoritative, suitable for citation-based evaluation. |
| 2026-04-22 | Compare LLM, standard RAG, and Agentic RAG | Gives the dissertation a clear experimental structure. |

## Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Project scope becomes too large | Delays implementation and evaluation | Limit MVP to 3-4 visa categories first. |
| Agentic system becomes too complex | Hard to explain and debug | Use a simple planner/checker/verifier workflow. |
| Citations are inaccurate | Weakens research claims | Add citation verifier and manual evaluation. |
| Frontend consumes too much time | Reduces evaluation time | Build chat + evidence panel first, checklist second. |
| Evaluation starts too late | Dissertation lacks evidence | Build question set before full Agentic implementation. |

## Notes

- The system must avoid presenting itself as a qualified immigration adviser.
- All generated answers should be grounded in official GOV.UK sources where possible.
- If evidence is insufficient, the system should explicitly say so.
- The strongest dissertation story is not that the system knows everything, but that it is more accurate, transparent, and careful than a general-purpose LLM.

