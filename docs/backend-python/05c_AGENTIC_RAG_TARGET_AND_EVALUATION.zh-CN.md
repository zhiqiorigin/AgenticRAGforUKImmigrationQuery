# Agentic RAG 目标架构与评估

## 目标架构

当前系统目标是先把 Policy QA 做可靠，再逐步演进为：

```text
Router Agent
  -> Policy QA Agent
  -> Content Generation Agent
  -> Runtime Evaluation Agent
```

现阶段已实现的是 Policy QA 型 Agentic RAG。Content Generation Agent 和 Runtime Evaluation Agent 暂不作为当前主线。

## 当前架构

```text
User question
  -> ConversationMemoryService
  -> AgentRouter
  -> ToolSelector
  -> clarification / fee_rule / vector_retrieval
  -> CitationVerifier
  -> answer + citations + agent_state
```

这可以描述为：

```text
Agent-routed hybrid retrieval for UK immigration policy QA
```

## 未来分层

### Router Agent

判断用户请求属于：

```text
policy_qa
content_generation
clarification
unsupported
```

### Policy QA Agent

回答必须依赖政策依据的问题：

- 费用。
- 资格。
- 材料要求。
- 是否可以转换签证。
- 某项规则是否适用。

原则：

```text
信息不足 -> 先澄清
能查规则 -> 查规则
需要解释 -> 检索 GOV.UK
没有 evidence -> 不给确定答案
```

### Content Generation Agent

生成申请准备相关内容：

- 待办清单。
- 时间线。
- 邮件或说明信草稿。
- 材料整理计划。

如果内容中涉及政策事实，应转交 Policy QA 或调用 policy-grounded tool。

### Runtime Evaluation Agent

最终返回前的可靠性闸门：

```text
candidate answer
+ citations
+ agent_state
+ evidence
-> approved / needs_revision / needs_clarification / unsupported
```

当前 `CitationVerifier` 是它的基础，但还不是完整 Evaluation Agent。

## 离线 Evaluation

入口：

```bash
cd apps/backend-python
python -m app.evaluation.run_agent_system_eval
```

输出：

```text
app/evaluation/results/<timestamp>/results.json
app/evaluation/results/<timestamp>/results.csv
app/evaluation/results/<timestamp>/summary.json
app/evaluation/results/<timestamp>/summary.svg
```

当前 summary 覆盖：

- category accuracy。
- intent accuracy。
- namespace accuracy。
- tool selection accuracy。
- clarification accuracy。
- missing facts / next question accuracy。
- fact extraction accuracy。
- rule match accuracy。
- verification status accuracy。
- citation accuracy。
- answer contains accuracy。
- wrong-fee rate。
- multi-turn turn count / sequence accuracy。

## 评估重点

Agentic RAG 的成功不看回答是否更像 agent，而看错误是否减少：

- 模糊问题是否先澄清。
- 明确问题是否不过度澄清。
- 检索范围是否更准确。
- 费用是否少答错。
- citations 是否支撑回答。
- 多轮 facts 是否正确累积。
- 已问过的问题是否避免重复追问。

## 对比实验建议

```text
1. General LLM
2. Standard RAG
3. Agentic RAG
4. Agentic RAG + structured rule lookup
5. Agentic RAG + namespace-aware retrieval
6. Agentic RAG + verifier / evaluation gate
```
