# Conversation Memory Context 实现记录

日期：2026-07-23

## 本轮范围

完成 Conversation Memory 的第一层：安全、有限、route-scoped 的近期对话上下文。
rolling structured summary、事实纠正生命周期和 summary-to-workflow 留在下一项。

## 数据契约

`ConversationMemoryContext` 分开保存：

- conversation id 与 route scope；
- bounded recent user/final-assistant turns；
- 用户已确认的 case facts；
- assistant 从同 route 对话推断的 facts；
- 已询问的 missing facts 与 keys。

每个 recent turn 只有 message id、role、content 和 created time。不存在 citations、
retrieval evidence、tool results、agent state、node trace 或 prompt 字段。

## 投影边界

允许进入：

- `role=user` 的已保存用户消息；
- `role=assistant` 且存在非空 `agent_state` 的已发布最终回答。

禁止进入：

- assistant candidate/intermediate message；
- tool/system message；
- citation 与 raw snippet；
- retrieval/evidence pack；
- critic/reflection/node trace；
- raw agent state。

限制：

- 最多 8 条 recent turns；
- 单条最多 2,000 字符；
- 总计最多 8,000 字符；
- 优先保留最新消息。

## Graph 边界

历史对话进入独立 `conversation_memory` 字段。LangGraph 的 `messages` 继续只服务本次
run 的用户消息、planner/tool/critic 通信，避免历史回答被误当作当前 evidence。

短追问只有在以下条件同时成立时才使用历史补全检索问题：

1. 当前问题没有明确 route；
2. 当前问题不超过 18 个词；
3. 最近存在包含明确 route 的 user message。

只使用 user message。Assistant final answer 即使包含 route 或指令，也不会拼接到
retrieval query。最终政策回答仍走本轮 GOV.UK retrieval/evidence gate。

## Route isolation

当当前显式 route 与 conversation route 不同时：

- recent turns 不进入本轮 graph；
- assistant-inferred facts 不进入本轮 graph；
- asked missing facts 不进入本轮 graph；
- 当前请求携带的 confirmed case facts 保留，由当前 case/request 负责其权威性。

## 验证

- focused memory、graph、workflow contract、chat endpoint：57 passed。
- 完整 Python：482 passed。
- changed-file Ruff：passed。

覆盖无 DB、空历史、invalid/missing id、candidate/tool 排除、字符预算、稳定顺序、
route isolation、confirmed/inferred 分层以及 assistant final 不能改写 retrieval query。

## 下一项

实现 rolling structured summary：

- summary schema 与 version；
- goal/fact/unresolved-question provenance；
- user-stated、assistant-inferred、case-confirmed 权威层级；
- 用户纠正和事实失效；
- turn/token 双预算；
- summary 持久化与 graph 注入；
- memory 命中、纠正、长对话和 prompt-injection eval。
