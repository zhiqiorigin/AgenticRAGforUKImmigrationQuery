# LangChain Agent Architecture Analysis

Date: 2026-06-20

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

