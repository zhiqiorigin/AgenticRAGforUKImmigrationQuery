# Stage 03 Agent 1 Conditional Rewrite Result

Run ID: `agent1_rewrite_conditional_v1`

The rewrite contract now treats no-op as valid for retrieval-ready questions,
preserves GOV.UK-like wording, rejects directory-scope injection and limits
unnecessary expansion. These are route-independent controls derived from the
frozen D1 failure set.

| Metric | Previous | Conditional rewrite |
| --- | ---: | ---: |
| Route accuracy | 0.9500 | 0.9500 |
| Route macro-F1 | 0.9507 | 0.9507 |
| Rewrite MRR gain | -0.0437 | 0.0042 |
| Rewrite harm rate | 0.1375 (11/80) | 0.0375 (3/80) |
| Output schema validity | 0.9875 (79/80) | 0.9750 (78/80) |

The remaining schema failures are two route tool calls that proposed the
non-existent slug `travelling-to-the-uk`; they are unrelated to rewrite policy
and were recovered by the existing route fallback. The runtime retrieval plan
continues to include both the rewritten and original question, so a residual
standalone rewrite rank loss does not remove the original retrieval signal.
