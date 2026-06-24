# UKVisaCompass：基于三 Agent 工作流的英国移民政策问答系统

> 当前实现基线：2026-06-22
> 核心代码：`apps/backend-python/app/core/agent_v2/`

## 1. 背景

英国移民政策问答不是普通的知识问答。一个看似简单的问题，往往同时涉及签证路线、
申请位置、个人事实、费用规则、政策时效和 GOV.UK 证据。

如果直接让大模型生成答案，系统主要面临三个问题。

### 政策知识复杂且持续变化

**核心矛盾：模型生成能力很强，但模型记忆不是可靠的政策来源。**

同一签证路线可能分散在多个 GOV.UK 页面，不同路线之间又存在大量相似表述。只依赖
语义相似度，容易检索到“内容相近但路线错误”的页面；本地知识库缺页时，模型还可能
使用已有记忆补全答案。

### 专家判断难以稳定复制

**核心困境：高质量回答依赖路线识别、条件判断和证据审查，这些能力很难通过一个
Prompt 稳定完成。**

人工专家会先确认用户情况，再判断适用路线，之后查找政策依据并检查例外条件。单次
LLM 调用把这些步骤混在一起，容易出现路线正确但证据错误、证据正确但答案遗漏等问题。

### 安全与回答能力存在冲突

**核心制约：系统既不能无证据回答，也不能因为检索不完美而大量拒答。**

过度放宽证据标准会增加错误政策结论；过度收紧则会把原本可以回答的问题变成
no-evidence。系统需要区分用户事实不足、检索失败、知识库缺页和真实无证据，而不是
统一拒答。

## 2. 整体方案

UKVisaCompass 采用“确定性工作流外壳 + Agent 智能节点 + GOV.UK 知识体系”的混合架构。

```text
工作流外壳：LangGraph 状态、条件路由、循环上限、Evidence Gate
智能节点：问题理解、证据化生成、语义反思
知识体系：GOV.UK 文档、结构化规则、混合检索、会话事实
```

系统不追求开放式多 Agent 自治，而是把政策专家的工作过程拆成三个职责明确的 Agent：

| Agent | 核心职责 |
| --- | --- |
| Agent 1：Query & Retrieval | 理解问题、规划工具、检索并审核证据。 |
| Agent 2：Evidence Answer | 只根据审核后的证据生成答案。 |
| Agent 3：Critic | 验证答案是否完整、准确且被证据支持。 |

整体能力分为三个部分：

- **运行态**：处理当前问题，完成理解、检索、生成、验证和安全降级；
- **知识态**：导入和向量化 GOV.UK 内容，维护规则、route metadata 与检索索引；
- **研发态**：通过测试集、自动指标、RAGAS 和 LLM judge 定位系统问题并回归验证。

## 3. 流程设计

在设计 Agent 之前，先看人工政策顾问会怎样处理一个问题。

### 3.1 人工处理步骤

**Step 1：判断问题属于哪条签证路线和哪类任务。**

先识别用户问的是费用、资格、材料、申请流程还是申诉，并确认是否属于英国移民政策范围。

**Step 2：提取已知事实并找出缺失事实。**

申请地点、签证类型、申请阶段和家庭成员等信息可能改变答案。缺少关键事实时，应先询问用户，而不是假设。

**Step 3：确定需要回答的政策要点。**

把宽泛问题拆成若干 answer points，例如资格、居住年限、薪资要求和所需材料。

**Step 4：查找规则和 GOV.UK 证据。**

明确费用优先查结构化规则；政策解释则查找当前路线和目标 section 的 GOV.UK 页面。

**Step 5：组织答案并复核。**

逐项确认答案是否覆盖问题、引用是否支持结论、条件是否被过度概括；证据不足时明确缩小回答范围或拒答。

当前三 Agent 架构就是对以上专家流程的工程化拆解。

### 3.2 Agent 工作流

```mermaid
flowchart TD
    U[用户问题] --> API[FastAPI /api/chat/agentic]
    API --> M[加载会话事实]
    M --> A1[Agent 1<br/>理解 + 规划 + 检索]

    A1 --> G{Evidence Gate}
    G -->|缺少关键事实| C[澄清问题]
    G -->|证据缺口可恢复| R[同路线重试一次]
    R --> A1
    G -->|仍无直接证据| N[No-evidence]
    G -->|证据可用| A2[Agent 2<br/>证据化生成]

    A2 --> A3[Agent 3<br/>确定性验证 + 语义反思]
    A3 -->|可修复| A2
    A3 -->|通过 / 部分回答 / 拒答| F[最终响应]

    C --> F
    N --> F
    F --> O[Answer + Citations + Agent State + Trace]
```

系统最多进行一次检索重试和一次答案修订，避免 Agent 进入不可控循环。

## 4. 三个 Agent 如何协作

### 4.1 Agent 1：Query & Retrieval

Agent 1 相当于政策分析员。它不直接写最终答案，而是建立可供后续推理的结构化中间
结果。

```text
输入：
  question + category + conversation facts + retrieval context

处理：
  route/intent 识别
  -> facts 与 missing facts
  -> answer points
  -> RetrievalPlan 与工具队列
  -> rule/retrieval execution
  -> Evidence Gate

输出：
  QueryPlan + RetrievalPlan + RetrievalBundle
  + EvidencePack + EvidenceGateDecision
```

Evidence Gate 只允许四种结果：

| 结果 | 系统动作 |
| --- | --- |
| `accept` | 证据可以进入答案生成。 |
| `retry` | 存在明确证据缺口，同路线重试一次。 |
| `clarify` | 缺少会改变答案的用户事实。 |
| `no_evidence` | 没有足够直接证据，停止生成。 |

### 4.2 Agent 2：Evidence Answer

Agent 2 相当于答案撰写者。它只能使用 Agent 1 审核后的 `EvidencePack`。

```text
EvidencePack + answer points
  -> grounded generation
  -> claim/citation mapping
  -> DraftAnswer
```

它不能重新选择路线、调用检索工具或使用 rejected evidence。如果证据只覆盖部分问题，
它必须输出有边界的部分答案，而不是补写缺失政策。

### 4.3 Agent 3：Critic

Agent 3 相当于复核人员，由两层检查组成。

**确定性检查**负责验证：

- 引用是否来自当前 EvidencePack；
- route 和 citation 是否一致；
- 核心 answer point 是否覆盖；
- 高风险结论是否有直接证据；
- claim 是否能对应 citation。

**语义反思**只负责判断：

- 是否遗漏已有证据支持的重要内容；
- 条件性规定是否被写成无条件结论；
- 回答是否偏离用户问题。

语义判断必须指向当前 requirement 或草稿中的具体 claim，并且不能覆盖确定性安全失败。

```text
approve -> 返回答案
partial -> 返回明确范围的部分答案
revise  -> 将结构化反馈交给 Agent 2，最多一次
refuse  -> 高风险或无证据时安全终止
```

## 5. 知识体系

英国移民政策问答高度依赖上下文。同一句问题在不同签证路线、申请地点和个人状态下，
答案可能完全不同。因此知识体系不是简单的“文档集合”，而是为 Agent 提供三类上下文。

### 政策上下文

GOV.UK 页面经过清洗、按 Markdown heading 分块和 embedding 后存入 `DocumentChunk`。
chunk 保留 title、URL、category、topic、section path 等 metadata，使证据能够回溯。

### 路线上下文

namespace、route identity、title marker 和 support registry 用于判断页面是否真正支持当前
签证路线，避免相邻路线因为文本相似进入答案。

### 用户上下文

会话记忆保存 category、known facts、prior intent 和已经询问过的缺失事实。只有当前路线
与历史路线一致时才复用，避免跨路线污染。

换句话说：

> 知识库不只是让系统“找到文字”，而是让系统知道这些文字属于哪条路线、支持哪个结论，
> 以及是否适用于当前用户。

## 6. 检索策略

```text
expanded query
  -> namespace-scoped vector candidates
  + namespace-scoped lexical candidates
  + bounded exact GOV.UK route-title candidates
  -> deduplicate
  -> BM25 + metadata/route-aware rerank
  -> evidence budget + per-URL diversity
  -> EvidencePack
```

普通 vector 和 lexical retrieval 始终受 namespace 限制。精确标题通道只处理已知 GOV.UK
页面 taxonomy 错位，并有候选数量上限，不是全局 semantic fallback。

费用等明确事实优先走 deterministic rule tools。本地索引缺少目标页面时，系统将其记录
为 ingestion coverage 问题，而不是降低证据标准。

## 7. 状态与可观测性

LangGraph 通过结构化状态连接三个 Agent：

```text
QueryPlan -> RetrievalPlan -> Tool Results -> RetrievalBundle
-> EvidencePack -> DraftAnswer -> CriticDecision -> RAGQueryResponse
```

数据库 session、检索服务和规则服务通过 runtime context 注入，不进入模型可见参数。

最终 `agent_state` 记录 query/retrieval plan、tool calls、候选证据、Evidence Gate、
Critic verdict、重试次数、节点耗时和 token usage。这使每个失败案例都能定位到理解、
检索、证据、生成或反思阶段。

## 8. Standard RAG 与 Agentic RAG

| 能力 | Standard RAG | Agentic RAG v2 |
| --- | --- | --- |
| 流程 | 单次检索生成 | 有状态工作流 |
| 用户事实 | 不主动规划 | 检测缺失事实并澄清 |
| 工具 | 固定检索 | rule、retrieval、clarification |
| 生成前控制 | Evidence Guard | Evidence Gate |
| 生成后控制 | 无 | Critic |
| 重试 | 无 | 检索和修订各最多一次 |
| 可观测性 | answer + citations | plans + tools + evidence + verdict + trace |

## 9. 评估体系

系统评估不只看答案是否“像是正确”，而是分别验证：

- route、intent、tool 和 response type；
- answer-point coverage；
- correctness 和 completeness；
- faithfulness、context precision 和 context recall；
- citation support、错误费用和高风险回答；
- Evidence Gate、Critic、retry 和 revision 是否正确。

评估输出保留完整 `agent_state`，便于从失败结果反查具体节点。Expected clarification 和
no-evidence 案例不进入普通 RAGAS 聚合，避免指标适用范围错误。

## 10. 工程实现

```text
app/core/agent_v2/
  service.py                 API、记忆加载与持久化
  graph/builder.py           LangGraph 拓扑
  graph/state.py             共享状态
  graph/nodes/
    query_understanding.py   Agent 1：理解与计划
    tool_dispatch.py         工具调度
    tool_execution.py        工具执行与证据组装
    evidence_review.py       Evidence Gate
    evidence_answer.py       Agent 2：答案生成
    critic.py                Agent 3：验证与反思
    final_response.py        最终响应

app/core/retrieval/
  service.py                 混合召回与 rerank
  pipeline.py                证据预算和来源多样性
  namespaces.py              namespace 约束
  support_registry.py        route/intent 支持判断
```

`AgentV2Service -> graph/builder.py` 是 canonical runtime path。
`supervisor.py`、`workflow.py` 和 `agents/*` 仅作为兼容入口。

当前不足与后续计划见 [limitations-and-next-plan.md](./limitations-and-next-plan.md)。
