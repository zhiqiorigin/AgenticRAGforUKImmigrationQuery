# LangChain Agent Architecture Requirements

Date: 2026-06-20

## Goal

Replace the hand-written `agent_v2` orchestration and tool-selection machinery
with LangChain/LangGraph primitives while preserving the public Agentic RAG
contract and the existing policy-answer safety controls.

## Functional Requirements

- Use LangGraph state and conditional edges for the bounded agent workflow.
- Use LangChain tools with explicit input schemas for retrieval and rule lookup.
- Preserve complete LangChain messages, including `AIMessage.tool_calls` and
  matching `ToolMessage` results, during an agent run.
- Keep Query/Retrieval, Evidence/Answer, and Critic responsibilities explicit.
- Limit retrieval retry and answer revision to one pass each.
- Require clarification when high-risk facts are missing.
- Prefer deterministic fee rules over generated policy conclusions.
- Refuse a policy answer when adequate GOV.UK evidence is unavailable.

## Integration Requirements

- Keep `POST /chat/agentic` request and `RAGQueryResponse` response shapes stable.
- Keep `AgentState` diagnostics, citations, and conversation persistence stable.
- Support configured OpenAI, DeepSeek, and Ollama providers when their selected
  model supports tool calling.
- Do not expose SQLAlchemy sessions or internal service objects in model-visible
  tool schemas.

## Engineering Requirements

- Centralize LangChain model creation and tool binding in `core/llm`.
- Inject request-scoped dependencies into tool closures or runtime context.
- Validate all model-selected tool arguments with typed schemas.
- Record tool calls and failures in the existing trace contract.
- Retain deterministic guards around model-selected actions.

## Verification Requirements

- Existing Python tests continue to pass or are intentionally migrated.
- Add focused tests for tool schemas, tool-call/result correlation, graph routes,
  retry limits, revision limits, clarification, fee rules, and no-evidence refusal.
- Run `python -m pytest` from `apps/backend-python`.
- Run the Agentic RAG smoke evaluation when database/model services are available.

