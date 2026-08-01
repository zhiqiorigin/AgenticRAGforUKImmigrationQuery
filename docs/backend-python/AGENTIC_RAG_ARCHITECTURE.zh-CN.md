# Agentic RAG 架构评估与演进计划

本文总结原始架构图的问题、当前系统定位、推荐目标架构，以及从论文系统演进到商业系统的路线。

> 当前实现基线：2026-06-22。运行实现以 `apps/backend-python/app/core/agent_v2/`
> 为准；后文 two-agent 和商业化内容属于历史设计与演进目标。

## 当前已落地架构

当前系统是由 LangGraph 编排的三 Agent Policy Evidence 工作流。三个 Agent 是受控职责
边界，不进行自由对话：

| Agent | 职责 |
| --- | --- |
| Agent 1：Query & Retrieval | 理解问题、选择工具、检索并执行 Evidence Gate。 |
| Agent 2：Evidence Answer | 根据 `EvidencePack` 生成带引用的结构化答案。 |
| Agent 3：Critic | 执行确定性检查和受限语义反思，决定通过、修订或拒答。 |

当前实现不是单纯的 `Generator -> Evaluator -> Generator` 循环，而是
**Agentic RAG with Evidence Review and Critic-Based Answer Revision**。它包含
Evaluator-Optimizer 的思想：`EvidenceAnswerNode` 负责生成草稿，`CriticNode`
负责评估并给出修订反馈；同时在生成前增加了 Evidence Review Gate，用来在证据不足
时触发一次定向检索重试。

```mermaid
flowchart LR
    U[User Query] --> API[FastAPI<br/>/api/chat/agentic]
    API --> MEM[Conversation Memory]
    MEM --> SCOPE[Scope Decision]

    SCOPE -->|out of scope / clarify| FINAL[Final Response]
    SCOPE -->|continue| PLAN[Query Understanding<br/>intent / route / facts]

    PLAN --> DISPATCH[Tool Planning + Dispatch]
    DISPATCH --> TOOLS[Tools<br/>Fee Rule / GOV.UK Retrieval]
    TOOLS --> BUNDLE[Retrieval Bundle<br/>evidence + citations]

    BUNDLE --> REVIEW{Evidence Review Gate}
    REVIEW -->|missing user facts| FINAL
    REVIEW -->|no evidence / refuse| FINAL
    REVIEW -->|insufficient evidence| RETRY[Prepare Retrieval Retry]
    RETRY --> PLAN

    REVIEW -->|accepted evidence| ANSWER[Evidence Answer Agent<br/>draft answer]
    ANSWER --> CRITIC{Critic / Reflection Agent}
    CRITIC -->|revise once| REVISION[Prepare Answer Revision]
    REVISION --> ANSWER
    CRITIC -->|approve / partial / refuse| FINAL

    FINAL --> RESP[Response<br/>answer + citations + agent_state]
```

与经典 Evaluator-Optimizer 图的对应关系：

| Evaluator-Optimizer 概念 | 当前代码中的对应模块 |
| --- | --- |
| Query | `POST /api/chat/agentic` 用户问题 |
| Generator | `EvidenceAnswerNode` |
| Evaluator | `CriticNode` |
| Feedback | `CriticDecision.revision_instruction` |
| Retry generation | `prepare_answer_revision -> evidence_answer` |
| Extra retrieval loop | `evidence_review -> prepare_retrieval_retry -> query_understanding` |
| Accepted response | `FinalResponseNode` |

下面这张图可替代早期的 Advisor Agent / Retrieval Agent / Reflection Agent 分层图。
它更贴近当前 `apps/backend-python/app/core/agent_v2` 的真实实现：

```mermaid
flowchart TB
    subgraph UI["User / Product Layer"]
        USER[User Query]
        FRONTEND[Frontend / BFF Client]
    end

    subgraph API["Python API Layer"]
        CHAT[FastAPI<br/>POST /api/chat/agentic]
        SERVICE[AgentV2Service]
    end

    subgraph MEMORY["Conversation Memory"]
        CM[ConversationMemoryService]
        CONV[(Conversation / Message Tables)]
    end

    subgraph GRAPH["LangGraph Agentic RAG State Machine"]
        SCOPE[ScopeDecisionNode<br/>scope / safety / unsupported]
        UNDERSTAND[QueryUnderstandingNode<br/>intent / route / facts / plan]
        DISPATCH[ToolDispatchNode]
        EXECUTE[ToolExecutionNode]
        ADVANCE[advance_tool_queue]
        ASSEMBLE[assemble_retrieval_bundle]
        REVIEW[EvidenceReviewNode<br/>pre-generation evidence gate]
        RETRY[prepare_retrieval_retry]
        ANSWER[EvidenceAnswerNode<br/>grounded draft answer]
        CRITIC[CriticNode<br/>citation checks + semantic reflection]
        REVISE[prepare_answer_revision]
        FINAL[FinalResponseNode<br/>answer + citations + agent_state]
    end

    subgraph TOOLS["Typed Tools"]
        SEARCH[AgentV2SearchTools<br/>route_search / section_lookup / hybrid_search]
        RULES[AgentV2RuleTools<br/>fee_rule_lookup]
    end

    subgraph RAG["Retrieval / RAG Services"]
        RETRIEVAL[RetrievalService<br/>vector + BM25 + route filters]
        RERANK[Reranker / route support]
        CITE[Citation Builder / CitationTools]
        RAGSVC[RAGService<br/>standard RAG path]
    end

    subgraph DATA["Policy Data Layer"]
        GOVUK[(GOV.UK Source Documents)]
        CHUNKS[(DocumentChunk<br/>PostgreSQL + pgvector)]
        FEES[(Structured Fee Rules)]
    end

    subgraph EVAL["Offline Evaluation Layer"]
        SYSTEMS[System Output Freezing]
        RAGAS[RAGAS<br/>context precision / recall / faithfulness / relevancy]
        JUDGE[LLM-as-Judge + deterministic scoring]
        REPORT[Chapter 5 tables / reports]
    end

    USER --> FRONTEND --> CHAT --> SERVICE
    SERVICE <--> CM
    CM <--> CONV
    SERVICE --> SCOPE

    SCOPE -->|continue| UNDERSTAND
    SCOPE -->|stop / clarify / refuse| FINAL
    UNDERSTAND --> DISPATCH --> EXECUTE --> ADVANCE
    ADVANCE -->|more tools| DISPATCH
    ADVANCE -->|done| ASSEMBLE --> REVIEW
    REVIEW -->|insufficient evidence| RETRY --> UNDERSTAND
    REVIEW -->|missing facts / no evidence / refuse| FINAL
    REVIEW -->|accepted evidence| ANSWER --> CRITIC
    CRITIC -->|revise once| REVISE --> ANSWER
    CRITIC -->|approve / partial / refuse| FINAL

    EXECUTE --> SEARCH
    EXECUTE --> RULES
    SEARCH --> RETRIEVAL --> RERANK --> CHUNKS
    SEARCH --> CITE
    RULES --> FEES
    RAGSVC --> RETRIEVAL
    GOVUK --> CHUNKS

    FINAL --> SERVICE
    SERVICE --> CHAT
    SERVICE --> SYSTEMS
    SYSTEMS --> RAGAS --> REPORT
    SYSTEMS --> JUDGE --> REPORT
```

相对原图的关键修改：

- `Advisor Agent` 改为 `AgentV2Service + LangGraph State Machine`，因为当前不是单个自由 advisor agent。
- `Retrieval Agent` 改为 `ToolDispatchNode / ToolExecutionNode + AgentV2SearchTools`，检索是工具和服务，不是独立对话 agent。
- `Reflection Agent` 改为 `CriticNode`，它只输出结构化 verdict 和 revision instruction，不直接写最终答案。
- `Policy Monitor` 不在实时主链路中；政策更新属于 GOV.UK ingestion / offline maintenance。
- `Document Generator` 不是当前 Agentic RAG 主链路能力，应从论文阶段主图中移除。
- `Knowledge Graph` 不是当前运行依赖；当前数据层主要是 PostgreSQL、pgvector、source documents、document chunks 和 fee rules。
- `Evaluation` 是离线层，不参与每次在线回答；RAGAS 和 judge 用来评估系统版本，不直接驱动单次 reflection。

```text
QueryPlan -> RetrievalPlan -> Tool Results -> RetrievalBundle
-> EvidencePack -> DraftAnswer -> CriticDecision -> RAGQueryResponse
```

```text
namespace-scoped vector + namespace-scoped lexical
+ bounded exact GOV.UK route-title candidates
-> BM25 / metadata rerank -> evidence budget and source diversity
```

关键边界：

- 缺少关键用户事实时先澄清；证据不足时最多检索重试一次。
- 费用和明确规则优先走 rule tools；政策解释使用 GOV.UK 检索。
- 不启用全局语义 fallback；精确标题检索只用于修复 taxonomy 错位。
- Evidence Gate 在生成前拦截弱证据，Critic 在生成后检查答案与引用。
- 当前主要限制是部分 GOV.UK 页面缺失、route identity 不完整及 Critic 的有限模型波动。

## 核心结论

论文题目是“基于 Agentic RAG 的英国移民政策回答助手”，因此当前主线应聚焦：

```text
Policy Evidence Agentic RAG
```

也就是先把“政策回答”做可靠，而不是过早实现复杂多 agent 或完整材料准备系统。

论文阶段可以采用两个 agent 的受控 Agentic RAG：

```text
Policy Evidence Agent
  -> Reflection Agent
  -> revise / clarify / refuse / return
```

长期商业化可以扩展为：

```text
Task Orchestrator
  -> Policy Evidence Agent
  -> Application Readiness Agent
  -> Evidence Hub
  -> Response Verification Gate
```

## 参考依据

| 方向 | 参考 | 对本项目的启发 |
| --- | --- | --- |
| RAG | Lewis et al., Retrieval-Augmented Generation, https://arxiv.org/abs/2005.11401 | 政策回答应依赖 GOV.UK 外部知识，而不是模型记忆。 |
| ReAct | Yao et al., ReAct, https://arxiv.org/abs/2210.03629 | Agentic RAG 应显式结合推理、工具调用和状态。 |
| Tool use | Toolformer, https://arxiv.org/abs/2302.04761 | 费用、规则、检索、文档生成应建模为工具。 |
| Self-checking RAG | Self-RAG, https://arxiv.org/abs/2310.11511 | 生成前后需要检索判断和 verification。 |
| Corrective RAG | CRAG, https://arxiv.org/abs/2401.15884 | 检索质量不足时应修正、降级或拒答。 |
| Long context risk | Lost in the Middle, https://arxiv.org/abs/2307.03172 | 不应把大量 GOV.UK 和用户材料直接塞进上下文。 |
| RAG evaluation | RAGAS, https://arxiv.org/abs/2309.15217 | 可参考 faithfulness、answer relevance、context precision/recall。 |
| RAG evaluation | ARES, https://arxiv.org/abs/2311.09476 | 应分别评估 context relevance、answer faithfulness 和 answer relevance。 |

## 重新评估结论

当前设计方向总体合理，但需要分清 **论文阶段的研究可解释性** 和 **商业阶段的产品可靠性**。

论文阶段应避免过度商业化，不应把材料准备、用户工作区、人工审核、复杂多 agent 都放进主实验。更合理的是构建一个可评估的 **two-agent Agentic RAG**：

```text
Policy Evidence Agent
  -> Reflection Agent
  -> final answer / revise / clarify / refuse
```

商业阶段则不应只停留在双 agent，需要加入任务编排、用户 case state、审计、监控、人工复核和后台政策更新：

```text
Task Orchestrator
  -> Policy Evidence Agent
  -> Application Readiness Agent
  -> Reflection Agent
  -> Response Verification Gate
  -> Human Review / Audit / Monitoring
```

关键修改建议：

1. 论文阶段保留两个 agent，但限制 Reflection Agent 的自由度。
2. Reflection Agent 必须输出结构化 verdict，而不是长篇自由评论。
3. 只允许有限 revise loop，避免 agent 循环失控。
4. Evidence Hub 要作为共享服务，不作为自由 agent。
5. 商业阶段把部分 Reflection 检查固化成 deterministic Response Verification Gate。
6. Application Readiness Agent 放到商业阶段，不作为论文主实验。

## 架构图速览

### 论文阶段：Two-Agent Agentic RAG

```mermaid
flowchart TD
    U[User Question] --> API[FastAPI /api/chat/agentic]
    API --> MEM[Conversation Memory]
    MEM --> PEA[Policy Evidence Agent]

    PEA --> PLAN[Policy Task Planner<br/>route / intent / facts / missing facts]
    PLAN --> TOOL{Tool Policy}

    TOOL -->|missing facts| CLARIFY[Clarification Question]
    TOOL -->|fees or exact rules| RULE[Structured Rule Lookup]
    TOOL -->|policy explanation| RETRIEVE[GOV.UK Retrieval]
    TOOL -->|unsupported| NOANSWER[No-answer / Refusal]

    RETRIEVE --> EVIDENCE[Evidence Pack<br/>chunks / citations / scores]
    RULE --> EVIDENCE
    EVIDENCE --> DRAFT[Grounded Candidate Answer]

    DRAFT --> REFLECT[Reflection Agent]
    REFLECT --> VERDICT{Structured Verdict}

    VERDICT -->|approve| FINAL[Final Answer + Citations + agent_state]
    VERDICT -->|revise once| REVISE[Policy Evidence Agent Revises]
    REVISE --> FINAL
    VERDICT -->|ask_clarification| CLARIFY
    VERDICT -->|refuse_no_evidence| NOANSWER

    CLARIFY --> FINAL
    NOANSWER --> FINAL
```

核心理解：

- `Policy Evidence Agent` 负责规划、工具选择、检索/规则调用和候选答案。
- `Reflection Agent` 负责检查候选答案和证据，并输出结构化 verdict。
- 论文阶段最多允许一次 revise，保证可控和可评估。

### 商业阶段：Product Agent Architecture

```mermaid
flowchart TD
    UI[Frontend Workspace] --> BFF[NestJS BFF]
    BFF --> API[Python Policy Backend]

    API --> ORCH[Task Orchestrator]
    ORCH -->|policy question| PEA[Policy Evidence Agent]
    ORCH -->|application preparation| ARA[Application Readiness Agent]
    ORCH -->|mixed request| MIXED[Policy first, readiness second]

    PEA --> HUB[Evidence Hub]
    ARA --> HUB
    MIXED --> PEA
    MIXED --> ARA

    HUB --> RULES[Structured Rule Service]
    HUB --> RAG[GOV.UK Retrieval + Reranker]
    HUB --> CITE[Citation Builder]

    API --> STATE[State and Storage]
    STATE --> CASE[Case Fact Store]
    STATE --> WORKSPACE[Application Workspace]
    STATE --> DOCS[Document Store]
    STATE --> AUDIT[Audit Log]

    PEA --> REFLECT[Reflection Agent]
    ARA --> REFLECT
    REFLECT --> GATE[Response Verification Gate]

    GATE -->|approved| OUT[Answer / Checklist / Draft]
    GATE -->|needs human review| HUMAN[Human Review Escalation]
    GATE -->|unsupported| FALLBACK[Clarify / Refuse / No-evidence fallback]

    OUT --> BFF
    HUMAN --> BFF
    FALLBACK --> BFF

    MON[Evaluation and Monitoring] --> API
    POLICY[Policy Update Pipeline] --> HUB
```

核心理解：

- 商业阶段必须先由 `Task Orchestrator` 判断任务类型。
- `Policy Evidence Agent` 专注政策证据回答。
- `Application Readiness Agent` 专注材料准备，但政策要求必须来自 `Evidence Hub` 或 `Policy Evidence Agent`。
- `Response Verification Gate` 固化高风险检查；必要时进入人工复核。

## 原始架构图评估

原图的优点：

- 有 Agent Layer、Tool、RAG Pipeline、Knowledge Base、Memory、Evaluation 分层；
- 意识到需要 retriever、reranker、context builder；
- 把 citation accuracy、hallucination detection、legal compliance 放入 evaluation；
- 尝试区分 advisor、retrieval、reflection 职责。

主要问题：

1. **一条主链路覆盖不了两个任务**  
   政策回答和签证材料准备是不同任务。政策回答需要 evidence grounding；材料准备需要 case facts、checklist、缺口分析和下一步计划。

2. **Advisor Agent 职责过宽**  
   它不应同时负责路由、政策回答、材料规划、工具选择和最终生成。

3. **Retrieval Agent 不应是自由 agent**  
   检索更适合作为 Evidence Hub 的服务能力，而不是独立 agent。

4. **Reflection Agent 必须受约束**  
   可以保留 Reflection Agent，但它不应只是“再让模型想一遍”。它必须基于 candidate answer、citations、rule match、evidence pack 和 missing facts 给出结构化反馈。

5. **Policy Monitor 不应放在实时主链路**  
   它更适合作为 GOV.UK ingestion/update pipeline 的后台任务。

## 推荐命名

| 名称 | 类型 | 职责 |
| --- | --- | --- |
| Task Orchestrator | workflow coordinator | 判断请求属于政策回答、材料准备、混合任务、澄清或 unsupported。 |
| Policy Evidence Agent | agent workflow | 基于 GOV.UK、structured rules 和 citations 回答政策问题。 |
| Application Readiness Agent | agent workflow | 生成材料清单、缺口列表、准备计划和草稿。 |
| Evidence Hub | shared service layer | 统一 structured rules、retrieval、reranking、evidence pack、citations。 |
| Reflection Agent | verifier agent | 检查引用、规则、证据充分性和 unsupported claims，并反馈 revise/clarify/refuse/return。 |
| Response Verification Gate | service/gate | 商业阶段可把 Reflection Agent 的部分检查固化为规则型 gate。 |

## 当前代码映射

当前系统是三职责 Agent、单 LangGraph 状态机的 Policy Evidence workflow：

```text
POST /api/chat/agentic
  -> AgentV2Service
  -> ConversationMemoryService
  -> AgentV2Graph
     -> Agent 1: query understanding / tools / retrieval / evidence gate
     -> Agent 2: evidence-grounded structured answer
     -> Agent 3: deterministic verification / bounded semantic critic
     -> bounded retrieval retry or answer revision
  -> RAGQueryResponse
```

| 职责 | 当前代码 |
| --- | --- |
| API workflow facade / memory | `app/core/agent_v2/service.py` |
| canonical graph topology | `app/core/agent_v2/graph/builder.py`、`graph/routes.py` |
| shared typed graph state | `app/core/agent_v2/graph/state.py`、`contracts/` |
| route/category/intent/answer points | `app/core/agent_v2/graph/nodes/query_understanding.py` |
| fact extraction | `app/core/agent_v2/policies/fact_extraction.py` |
| tool selection and execution | `app/core/agent_v2/graph/nodes/tool_dispatch.py`、`tool_execution.py` |
| structured fee rules | `app/core/rules/fee_rule_service.py` |
| GOV.UK hybrid retrieval/rerank | `app/core/retrieval/service.py`、`pipeline.py` |
| pre-generation Evidence Gate | `app/core/agent_v2/graph/nodes/evidence_review.py` |
| grounded answer generation | `app/core/agent_v2/graph/nodes/evidence_answer.py` |
| post-generation Critic | `app/core/agent_v2/graph/nodes/critic.py` |
| citations and tool adapters | `app/core/agent_v2/tools/` |
| node/run observability | `app/core/agent_v2/runtime/tracing.py` |
| conversation memory | `app/core/memory/conversation_memory.py` |

## 论文阶段架构

论文阶段可以采用 **两个 agent 的受控 Agentic RAG**。这里不是开放式多 agent 协作，而是一个生成 agent 加一个反思/验证 agent：

```text
Policy Evidence Agent = 规划、工具选择、检索/规则调用、生成候选答案
Reflection Agent      = 检查候选答案、证据和引用，并反馈下一步动作
```

这样比单一 workflow 更能体现 Agentic RAG，同时仍然保持可解释和可评估。

```text
User question
  -> Policy Evidence Agent
       -> State Builder
          - load conversation memory
          - merge known facts
          - track asked_missing_fact_keys

       -> Policy Task Planner
          - detect route/category
          - detect intent
          - extract facts
          - identify missing facts
          - decide next action

       -> Tool Policy
          - clarification
          - structured rule lookup
          - GOV.UK retrieval
          - unsupported / no-answer

       -> Tool Execution
          - ask targeted clarification
          - run FeeRuleService / future RuleService
          - run RetrievalService + reranking
          - build evidence pack

       -> Grounded Answer Generator
           - answer only from rule/evidence pack
           - cite GOV.UK sources

  -> Reflection Agent
       -> inspect candidate answer
       -> inspect citations and evidence pack
       -> inspect matched structured rule
       -> check unsupported policy claims
       -> decide:
          - approve
          - revise
          - ask_clarification
          - refuse_no_evidence

  -> Policy Evidence Agent
       -> revise answer, ask clarification, refuse, or return final answer
```

### Reflection Agent 约束

Reflection Agent 可以参考 Self-RAG 的 critique 思路，但不能变成自由讨论 agent。它应只接收：

```text
question
candidate_answer
citations
evidence_pack
matched_rule
agent_state
```

并输出结构化 verdict：

```json
{
  "decision": "approve | revise | ask_clarification | refuse_no_evidence",
  "checks": {
    "citation_supported": true,
    "rule_exact": true,
    "evidence_sufficient": true,
    "missing_facts_resolved": true,
    "unsupported_claims_found": false
  },
  "unsupported_claims": [],
  "revision_instructions": null,
  "clarification_question": null
}
```

论文阶段建议最多允许一次 revise loop：

```text
generate -> reflect -> revise once -> reflect/final
```

如果第二次仍然不通过，应返回澄清问题或 no-evidence fallback。这样可以体现 agentic feedback，同时避免无限循环和不可控成本。

这比 Standard RAG 多了以下 agentic 能力：

| 能力 | Standard RAG | Policy Evidence Agentic RAG |
| --- | --- | --- |
| 状态记忆 | 通常无或很弱 | 使用 conversation memory 和 known facts。 |
| 任务规划 | 直接检索生成 | 先判断 route、intent、missing facts 和 next action。 |
| 工具选择 | 只有 retrieval | 在 clarification、rule lookup、retrieval、no-answer 之间选择。 |
| 澄清机制 | 通常直接回答 | 用户事实不足时先追问。 |
| 结构化规则 | 通常无 | 费用/明确规则优先走 deterministic rule。 |
| 证据质量控制 | 检索到就生成 | evidence insufficient 时降级、追问或拒答。 |
| 输出验证 | 通常无 | Reflection Agent 检查 citations、rule exactness、unsupported claims。 |
| 可解释状态 | 通常只返回答案 | 返回 `agent_state` 解释决策路径。 |

论文中可以把它定义为：

```text
A two-agent policy-evidence Agentic RAG workflow with planning,
tool selection, clarification, structured rule lookup, retrieval-grounded
generation, reflection-based verification, and revision/refusal feedback.
```

论文阶段优先实现：

- 明确 `agent_state`；
- 增加 `next_action` / `selected_tool` / `verification_status` 的可解释性；
- 增加 Reflection Agent 的结构化 verdict；
- 限制 revise loop 次数；
- 扩展 structured fee/rule lookup；
- 强化 clarification；
- 强化 citation verification；
- 增加 Reflection Agent 对 candidate answer 的反馈结果；
- 增加 unsupported claim 标记；
- 增加 retrieval/evidence insufficiency 的 fallback；
- 建立 evaluation metrics；
- 对比 General LLM、Standard RAG、Agentic RAG、Agentic RAG + rules/verifier。

论文阶段不优先：

- 完整多 agent 协作；
- 开放式 agent-to-agent 自由辩论；
- 长链路 autonomous planning；
- Application Readiness full implementation；
- Knowledge Graph；
- LangGraph 全量迁移；
- 商业级权限、审计、人工复核。

## 商业化目标架构

```text
Frontend / BFF
  -> Python Policy Backend
       -> Task Orchestrator
          -> Policy Evidence Agent
          -> Application Readiness Agent
       -> Evidence Hub
       -> Memory Store
       -> Reflection Agent
       -> Response Verification Gate
       -> Human Review Escalation
       -> Evaluation and Monitoring
```

商业化新增能力：

- Case Fact Store：保存 route、申请位置、国籍、担保人信息、dependants、申请阶段等用户确认事实；
- Application Workspace：保存 checklist、上传材料、缺失证据、草稿和 review notes；
- Application Readiness Agent：把 Policy Evidence 的政策要求转成清单、缺口和准备计划；
- Audit Log：记录 route、tool、model、retrieved chunks、rule id、verification decision；
- Policy Update Pipeline：监控和导入 GOV.UK 政策变化。

商业阶段的合理性修改：

1. **Task Orchestrator 必须成为显式入口**  
   商业产品会同时出现政策问答、材料准备、文档草稿、账户/案件状态等请求。入口必须先判断 `task_type`，不能让 Policy Evidence Agent 处理所有任务。

2. **Reflection Agent 与 Response Verification Gate 分工**  
   Reflection Agent 可以处理语义层面的 critique；Response Verification Gate 应固化高风险规则，例如 fee exactness、citation required、unsupported fallback、professional advice boundary。

3. **Application Readiness Agent 不能直接生成政策要求**  
   它只能把 Policy Evidence Agent 或 Structured Rule Service 给出的政策要求转成 checklist、missing evidence 和 next actions。

4. **Evidence Hub 必须服务化**  
   rules、retrieval、reranking、evidence pack、citations 应作为稳定服务，供两个 agent 共用，避免每个 agent 各自检索和解释证据。

5. **Human review 是商业系统的必要出口**  
   对高风险、低证据、用户强依赖结果的回答，应支持升级到人工复核或明确提示无法可靠回答。

6. **Audit 和 evaluation 必须常态化**  
   每次回答应记录 model、tool、rule id、retrieved chunks、reflection verdict、verification result 和最终 decision，支撑回归测试、投诉处理和系统改进。

## LangChain 与 LangGraph 定位

```text
LangChain = component library
LangGraph = optional workflow orchestration
Custom services = domain logic and safety boundary
```

LangChain 适合 LLM/embedding wrapper、document loader、text splitter、retriever abstraction、output parser 和 tool interface。

LangChain 不应直接接管 UK immigration route/rule logic、fee exactness、missing fact policy、citation verification、application readiness state 或 audit/compliance logic。

LangGraph 可在中后期引入，用于显式状态转移、clarification loop、retrieval retry、Reflection Agent 反馈后的 revise/refuse、Policy Evidence 到 Application Readiness 的 handoff、human-in-the-loop 和 workflow trace。

论文阶段继续使用当前自研 Python workflow 更容易解释、测试和修改。

## 分阶段计划

### Stage 02：稳固 Policy Evidence

```text
Policy Evidence Agentic RAG
  -> state builder and memory semantics
  -> policy task planner
  -> tool policy and selected_tool contract
  -> clarification loop
  -> structured rule expansion
  -> evidence pack and retrieval fallback
  -> reflection agent feedback
  -> revise/refuse loop
  -> evaluation metrics
  -> API notes for Stage 03
```

### Stage 03/04：集成 BFF 和前端

```text
BFF/frontend integration
  -> task_type display
  -> citations display
  -> agent_state display
  -> case facts input
  -> application readiness workspace prototype
```

### 商业扩展阶段

```text
Commercial architecture
  -> Application Readiness Agent
  -> Case Fact Store
  -> Application Workspace
  -> audit/monitoring/evaluation dashboard
  -> LangGraph orchestration candidate
  -> human review workflow
```

## Evaluation 方向

Policy Evidence Evaluation：

- route/category accuracy；
- intent accuracy；
- tool selection accuracy；
- clarification quality；
- rule exactness；
- answer correctness；
- answer completeness；
- groundedness / faithfulness；
- citation support；
- unsupported claim rate；
- wrong-fee rate。

Application Readiness Evaluation：

- checklist completeness；
- required vs optional classification；
- checklist item source support；
- missing fact detection；
- personalized relevance；
- unsafe policy claim rate；
- cross-turn case fact consistency。

Workflow Evaluation：

- task routing accuracy；
- mixed task decomposition；
- handoff correctness；
- reflection decision accuracy；
- revise success rate；
- no-evidence fallback correctness；
- verification decision accuracy；
- human review pass rate。

## 最终建议

当前项目应把已有 Agentic RAG 演进为 **two-agent Policy Evidence Agentic RAG**。这比单 agent 更符合论文中的 agentic 特征，也比开放式多 agent 更可控。

最合理路线是：

```text
1. 论文阶段：
   Policy Evidence Agent + Reflection Agent
   -> structured tool use
   -> retrieval-grounded generation
   -> reflection verdict
   -> revise / clarify / refuse / return

2. 商业 MVP：
   Task Orchestrator
   -> Policy Evidence Agent
   -> Application Readiness Agent
   -> Evidence Hub
   -> Response Verification Gate

3. 商业扩展：
   LangGraph orchestration
   -> audit
   -> human review
   -> monitoring
   -> policy update pipeline
```

这样既能在论文中体现 Agentic RAG 的规划、工具选择、反思和修正，也能为后续商业化留下清晰的产品扩展点。
