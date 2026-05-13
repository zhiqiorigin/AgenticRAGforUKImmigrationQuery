# Agentic RAG 系统设计

本文档是 Agentic RAG 文档入口。当前 05 系列整理为 5 个文件：

```text
05_AGENTIC_RAG_SYSTEM.zh-CN.md
05a_AGENTIC_RAG_OVERVIEW.zh-CN.md
05b_AGENTIC_RAG_ROUTER_AND_TOOLS.zh-CN.md
05c_AGENTIC_RAG_TARGET_AND_EVALUATION.zh-CN.md
05d_AGENTIC_RAG_ROADMAP.zh-CN.md
05e_AGENTIC_RAG_NEXT_TASKS.zh-CN.md
```

基础后端和 Standard RAG 的阶段化实现见：

```text
02_BASIC_BACKEND_PHASES.zh-CN.md
```

## 推荐阅读顺序

1. [05a_AGENTIC_RAG_OVERVIEW.zh-CN.md](05a_AGENTIC_RAG_OVERVIEW.zh-CN.md)  
   当前定位、总体流程、已支持能力、`agent_state` 和系统边界。

2. [05b_AGENTIC_RAG_ROUTER_AND_TOOLS.zh-CN.md](05b_AGENTIC_RAG_ROUTER_AND_TOOLS.zh-CN.md)  
   Router、fact extraction、tool selection、clarification、fee rule 和 vector retrieval。

3. [05c_AGENTIC_RAG_TARGET_AND_EVALUATION.zh-CN.md](05c_AGENTIC_RAG_TARGET_AND_EVALUATION.zh-CN.md)  
   目标架构、未来 agent 分层、runtime evaluation 和离线 evaluation。

4. [05d_AGENTIC_RAG_ROADMAP.zh-CN.md](05d_AGENTIC_RAG_ROADMAP.zh-CN.md)  
   已完成迭代、实现记录、测试覆盖和下一阶段建议。

5. [05e_AGENTIC_RAG_NEXT_TASKS.zh-CN.md](05e_AGENTIC_RAG_NEXT_TASKS.zh-CN.md)  
   后续 Agentic Agents 构建计划，包括 Router Agent、Policy QA Agent、Content Generation Agent 和 Runtime Evaluation Agent。

## 快速判断

- 想理解当前系统：看 `05a`。
- 想改 router / tool / clarification：看 `05b`。
- 想写论文架构或评估设计：看 `05c`。
- 想查已完成能力和测试覆盖：看 `05d`。
- 想继续构建后续 agentic agents：看 `05e`。
