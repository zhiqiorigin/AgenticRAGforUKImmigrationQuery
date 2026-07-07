# Retrieval And Evidence Evaluation Requirements

Split Chapter 5 RAG comparison into retrieval-only, evidence-selection, and
end-to-end answer tables.

- Keep existing answer-level judge metrics as the end-to-end answer table.
- Add retrieval-only metrics for BM25, Dense Vector, and Hybrid retrieval.
- Add Hybrid evidence-selection metrics that show gold-source retention from
  candidate stages to final selected evidence.
- Preserve existing report generation when retrieval-only artifacts are absent.
- Add Hybrid RAG retrieval trace to frozen outputs for diagnosis.

