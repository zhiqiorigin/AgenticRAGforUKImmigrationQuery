# 项目架构与当前任务精简版

## 项目架构

本项目是一个面向英国移民政策问答的 FastAPI 后端，使用 GOV.UK 官方移民页面作为知识来源，支持标准 RAG、初步 Agentic RAG、引用展示和后续评估实验。

核心架构分为四层：

```text
GOV.UK JSONL 数据
  -> SourceDocument
  -> DocumentChunk
  -> pgvector

用户问题
  -> 检索相关 chunks
  -> LLM 生成基于来源的回答
  -> 返回 GOV.UK citations

Agentic RAG
  -> 识别签证类别和问题意图
  -> 必要时先提澄清问题
  -> 按类别执行 RAG 检索

未来扩展
  -> 结构化规则查询
  -> 精确处理费用、资格、材料清单等条件型问题
```

主要模块：

```text
apps/backend-python/app/
  api/              FastAPI routes
  core/             LLM、embedding、retrieval、RAG、agent 核心逻辑
  domain/           英国移民领域配置，如签证类别
  ingestion/        GOV.UK 数据导入和标准化
  models/           SQLAlchemy 数据模型
  schemas/          Pydantic 请求/响应结构
  services/         业务服务层
  scripts/          导入脚本
```

主要技术：

```text
FastAPI
PostgreSQL
pgvector
SQLAlchemy
Pydantic
Ollama / OpenAI / DeepSeek
```

## 当前已完成

- 已搭建模块化 FastAPI 后端结构。
- 已实现 GOV.UK 数据模型：
  - `KnowledgeBase`
  - `SourceDocument`
  - `DocumentChunk`
  - `ImportRun`
  - `Conversation`
  - `Message`
- 已实现 LLM provider/factory：
  - Ollama
  - OpenAI
  - DeepSeek
- 已实现 embedding provider/factory：
  - Ollama
  - OpenAI
- 已实现 GOV.UK JSONL 导入器。
- 已实现文档清洗、分块、embedding 和 pgvector 存储。
- 已实现标准 RAG endpoint：
  - `POST /api/chat/rag`
- 已实现初步 Agentic RAG endpoint：
  - `POST /api/chat/agentic`
- 已支持：
  - 类别识别
  - 意图识别
  - 信息缺失检测
  - 澄清问题生成
  - 按类别检索
  - GOV.UK citations 返回

## 当前状态

已经验证：

- 123 个 GOV.UK 测试文档已导入。
- 生成 520 个向量 chunks。
- RAG 可以回答 family、student、visitor、work visa 相关问题。
- Agentic RAG 可以对信息不足的问题先提出澄清。
- Family visa fee 问题已加入 grounding hint，减少错误费用引用。

当前检索方式是：

```text
带类别过滤的 dense vector retrieval
+ title-aware embedding
+ title lexical boost
```

严格来说，它还不是完整 hybrid retrieval。

## 当前主要任务

优先任务：

1. 添加 `vector_namespace`，让不同签证类别有更稳定的检索命名空间。
2. 让 `AgentService` 在返回结果中包含 selected namespace。
3. 添加结构化 `FeeRule` 配置或模型。
4. 添加 `UserFactExtractor`，提取用户关系、申请地点、签证路线等事实。
5. 实现 `FeeRuleService.match()`。
6. 将费用类问题优先路由到结构化规则查询。
7. 添加 citation verifier，检查回答是否被来源支持。
8. 添加 conversation APIs，实现多轮对话持久化。
9. 生成 Alembic migration。
10. 构建 evaluation dataset 和评估脚本。

## 独立评估入口

项目现在提供一个不经过 FastAPI 接口的 Python 评估入口，用于直接调用后端模块评估 RAG 和 Agentic RAG：

```bash
cd apps/backend-python
python -m app.evaluation.run_agent_system_eval
```

默认题集位于：

```text
app/evaluation/cases/agentic_rag_smoke.jsonl
```

默认输出：

```text
app/evaluation/results/<timestamp>/results.json
app/evaluation/results/<timestamp>/results.csv
app/evaluation/results/<timestamp>/summary.json
app/evaluation/results/<timestamp>/summary.svg
```

这个模块用于检查 Agentic RAG 是否能够正确识别类别、判断是否需要澄清、返回合适 citations，并用 SVG 图表总结通过率、平均引用数、澄清次数和延迟。

## 一句话总结

当前系统是一个基于 FastAPI 的英国移民 Agentic RAG 后端，已经支持 GOV.UK 数据导入、向量检索、带引用回答和初步澄清式 Agent；下一步重点是升级为 agent-routed hybrid retrieval，并加入结构化规则查询与评估体系。
