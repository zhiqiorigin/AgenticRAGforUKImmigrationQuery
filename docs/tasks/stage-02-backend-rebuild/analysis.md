# LangChain Agent Architecture Analysis

Date: 2026-06-21

## Existing Shape

- `AgentV2Service` loads and persists conversation memory.
- `AgentV2Supervisor` directly invokes three Python classes and branches on a
  custom `CriticDecision`.
- `QueryRetrievalAgent` selects Python tool methods with hand-written conditionals.
- `EvidenceAnswerAgent` calls `LLMService.generate()` and receives only text.
- `CriticAgent` is deterministic and returns a custom decision dataclass.
- `ToolCallTrace` records application calls but is not an LLM function-call record.

## Available Framework Capability

The active environment contains LangChain 1.2.15, LangChain Core 1.3.0,
LangChain OpenAI 1.1.16, LangChain Ollama 1.1.0, and LangGraph 1.1.9.
`ChatOpenAI.bind_tools`, `ChatOllama.bind_tools`, LangChain `create_agent`, and
LangChain structured tools are available.

## Main Gaps

- The provider abstraction collapses `AIMessage` to `str`, losing tool calls.
- Existing tool methods do not expose LangChain schemas.
- Agent-to-agent state is custom dataclasses rather than graph state/messages.
- Revision instructions are recorded but not supplied to the answer revision.
- Dependency constraints specify broad minimums and do not document the tested
  LangChain/LangGraph compatibility range.

## Risks

- Tool support varies by configured model even when its provider class exposes
  `bind_tools`.
- Fully autonomous tool choice could bypass required clarification or fee rules.
- Database sessions must remain runtime-only and absent from tool JSON schemas.
- A framework migration can silently change API diagnostics or citation behavior.
- Evaluation quality may regress even when control-flow tests pass.

## Decision

Use a LangGraph state machine with LangChain messages and tools. Keep policy
gates and bounded transitions deterministic. This meets the framework goal
without delegating legal-policy safety boundaries to unconstrained model choice.

## 2026-06-21 Quality Increment Findings

- `QueryUnderstandingNode` already selects a policy-approved tool request. The
  current `ToolPlanningNode` forces the model to call that exact tool, then
  discards model arguments. It adds latency and a failure point without making
  a planning decision.
- The current retrieval action space is too weak: fee lookup and generic hybrid
  search are useful, but `govuk_section_lookup` is currently another call to the
  same retrieval service with global scope rather than an exact page/section
  operation.
- Scoped retrieval failure currently leads to a global fallback. This can
  improve recall but also mixes adjacent visa routes, matching observed
  Global Talent, Graduate, right-to-rent, and Ukraine failure modes.
- `tool_results` uses an additive state reducer. Retry results are combined with
  earlier results, so rejected or adjacent-route evidence can re-enter the next
  answer pass unless retrieval attempts are isolated explicitly.
- Evidence sufficiency is checked after a draft has already been generated.
  This spends generation latency before deciding that the route or section is
  wrong and makes retry instructions less precise.
- Prompt-only changes cannot recover evidence that the tools did not retrieve.
  The primary quality lever is therefore tool semantics and orchestration;
  prompting is a constrained final layer.

## Revised Architecture Decision

Keep deterministic safety and fee rules, but replace the nominal tool-calling
step with a bounded retrieval-control loop:

```text
Query Router
  -> Retrieval Controller
  -> typed tool execution
  -> Evidence Reviewer
       -> sufficient: Answer Generator
       -> same page incomplete: expand once
       -> wrong section: scoped section lookup once
       -> missing facts: clarification
       -> no direct evidence: safe no-evidence response
  -> Answer Verifier
  -> Final Response
```

Do not introduce an open-ended ReAct loop. Tool choice, namespace, retry count,
and public response behavior remain bounded by application policy.
