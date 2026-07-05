# Agentic RAG Redesign Documents

This folder contains the working documents for the Agentic RAG redesign and
evaluation work.

## Document Map

| Document | Use |
| --- | --- |
| `architecture.md` | System architecture and Agentic RAG workflow design. |
| `evaluation-upgrade-framework.md` | Final recommended evaluation scheme for the thesis: baselines, metrics, tables, execution commands, and interpretation rules. |
| `limitations-and-next-plan.md` | Current evaluation findings, limitations, and prioritized engineering improvement plan. |

## Current Recommended Reading Order

1. Read `evaluation-upgrade-framework.md` to understand how the project should be evaluated.
2. Read `limitations-and-next-plan.md` to understand current weaknesses and the next implementation priorities.
3. Use `architecture.md` when explaining the system design in the dissertation.

## Current Evaluation Position

The project should use the existing 250-case benchmark as a fixed AI-assisted
synthetic evaluation set. The dataset does not need more cases. The main
evaluation should separate:

- retrieval-only performance;
- final answer quality;
- grounding and citation quality;
- agentic process diagnostics;
- latency and token cost.

The core thesis comparison is Standard RAG vs Agentic RAG, supported by
retrieval baselines such as BM25, dense, hybrid, and hybrid + rerank.
