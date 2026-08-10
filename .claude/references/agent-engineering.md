# Agent Application Engineering Checklist

Use applicable sections when designing, implementing, or reviewing an Agent.

## Prompt Contract

- Define role, task, success criteria, context, constraints, output schema,
  examples, uncertainty, refusal, and failure behavior.
- Delimit trusted instructions from untrusted user, retrieved, or tool data.
- Keep deterministic rules in code or structured policy data.
- Version material prompt changes and connect them to evaluation cases.

## Tool and Function Calling Contract

For each tool, define:

- one responsibility and a precise tool-selection description;
- typed input/output and schema evolution expectations;
- type, domain, authorization, and cross-field validation;
- success, retryable error, terminal error, and partial-result models;
- timeout, retry/backoff, cancellation, rate limit, and concurrency behavior;
- side effects, idempotency key, deduplication, audit, and confirmation needs;
- least-required credentials and permissions.

Return structured errors to orchestration code. Do not let the model bypass
authorization or invariants by inventing corrected arguments.

## Run State Machine

```text
run: queued -> running -> waiting | succeeded | failed | cancelled | timed_out
step: planned -> executing -> completed | failed | skipped
toolCall: proposed -> validated -> authorized -> running -> succeeded | failed
```

Define transitions and persistence semantics. Add step, token, time, and cost
budgets; repeated-call detection; cancellation propagation; retry ownership; and
a terminal condition independent of the model's willingness to stop.

## Context and Memory

- Short-term context: current turn and smallest useful recent history.
- Summary: bounded facts and unresolved goals with provenance.
- Long-term memory: consented facts with scope, retention, update, and deletion.
- Retrieval: task-specific external knowledge with filters, scores, and citations.
- Resolve contradictions by authority and freshness; never silently merge them.
- Keep memory and retrieved content in data channels, not instruction authority.

## Cost and Latency

Measure and optimize five layers:

1. Input: remove duplication, bound history, use stable summaries.
2. Retrieval: filter early, tune top-k, deduplicate, compress evidence.
3. Model: route by complexity and use the smallest validated model.
4. Output: constrain schemas, verbosity, loops, and retry amplification.
5. Cache: use safe, versioned keys with explicit invalidation.

Track cost and latency per run, step, model call, retrieval, and tool call.

## Runtime Safety

- Separate instructions from user, retrieved, memory, and tool data.
- Enforce least privilege in code and confirm consequential actions.
- Redact secrets and personal data from prompts, logs, traces, and errors.
- Bound steps, tokens, time, retries, concurrency, and external spend.
- Audit decisions and side effects with correlation IDs and provenance.
- Define safe fallback behavior for model, retrieval, and tool failures.
