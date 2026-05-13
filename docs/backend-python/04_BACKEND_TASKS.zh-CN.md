# Backend Python 任务清单

项目：英国移民 Agentic RAG 后端  
后端角色：面向研究的 FastAPI 后端，用于 GOV.UK 移民 RAG、Agentic RAG、引用和评估。

## 当前方向

该后端不应发展成通用的企业知识库平台。它应当是一个面向英国移民政策语料库的领域特定、研究友好的后端。

关键决策：

- 使用 Python FastAPI 作为主要 MSc 后端。
- 保留之前 NestJS 后端的模块化设计风格。
- 保留 AI 模型 provider/factory 设计，用于管理 LLM 和 embedding 模型。
- 针对 GOV.UK 移民数据使用领域特定的知识库设计。
- 第一版不实现完整任务队列。
- 使用轻量级 `ImportRun` 模型追踪 GOV.UK 语料导入。
- 先构建标准 RAG，再构建 Agentic RAG。

## 里程碑概览

| 里程碑 | 目标 | 产出 | 状态 |
| --- | --- | --- | --- |
| B0 | 后端架构对齐 | 最终后端设计文档 | 已完成 |
| B1 | 项目结构重构 | 模块化 FastAPI 文件夹结构 | 已完成 |
| B2 | 领域数据模型 | KnowledgeBase、SourceDocument、DocumentChunk、ImportRun | 进行中 |
| B3 | AI 模型管理 | LLM 和 embedding provider/factory 层 | 已完成 |
| B4 | GOV.UK 导入器 | 将清洗后的 GOV.UK 数据导入语料库 | 进行中 |
| B5 | 向量化流水线 | 清洗、分块、embedding 并存储 chunk | 进行中 |
| B6 | 标准 RAG 基线 | 带引用的 RAG endpoint | 进行中 |
| B7 | 会话支持 | 会话和消息持久化 | 进行中 |
| B8 | Agentic RAG | Planner、clarification、verifier | 进行中 |
| B8.5 | Agent 路由的混合检索 | namespace 路由、结构化规则查询、引用验证器 | 未开始 |
| B9 | 评估支持 | 基线对比和结果存储 | 未开始 |

## B0：后端架构对齐

目标：在实现前最终确定后端设计。

- [x] 决定使用 Python FastAPI 作为主要后端。
- [x] 决定保留 NestJS 风格的模块化 service 设计。
- [x] 决定第一版不使用完整 Job 模型。
- [x] 决定使用轻量级 `ImportRun`。
- [x] 决定知识库应针对英国移民领域。
- [x] Review 当前 `apps/backend-python/app` 实现。
- [x] 决定哪些当前文件可以复用。
- [x] 决定哪些当前文件应在重构时替换。

验收标准：

- 后端设计足够清晰，可以开始实现。
- 架构支持 RAG、Agentic RAG、引用展示和评估。

## B1：项目结构重构

目标：将当前简单后端重构为模块化后端。

目标结构：

```text
app/
  main.py
  config.py
  database.py

  common/
  api/
  domain/
  models/
  schemas/
  services/
  core/
  ingestion/
  scripts/
```

任务：

- [x] 创建 `app/common`。
- [x] 创建 `app/api`。
- [x] 创建 `app/domain/immigration`。
- [x] 创建 `app/models`。
- [x] 创建 `app/schemas`。
- [x] 创建 `app/services`。
- [x] 创建 `app/core/llm`。
- [x] 创建 `app/core/embedding`。
- [x] 创建 `app/core/vectorization`。
- [x] 创建 `app/core/retrieval`。
- [x] 创建 `app/core/rag`。
- [x] 创建 `app/core/agent`。
- [x] 创建 `app/ingestion/govuk`。
- [x] 将现有 router 逻辑移动到 `app/api`。
- [x] 将现有 service 逻辑移动到 `app/core` 或 `app/services`。
- [x] 保持 import 清晰，避免循环依赖。

验收标准：

- App 仍可通过 `uvicorn app.main:app --reload --port 8000` 启动。
- API route 注册集中在 `main.py`。
- API route 函数中不直接放置业务逻辑。

## B2：领域数据模型

目标：创建适配版本化 GOV.UK 移民语料库的数据模型。

### KnowledgeBase

- [x] 添加 `KnowledgeBase` SQLAlchemy 模型。
- [x] 添加 Pydantic schemas。
- [x] 添加 create、get active、list service 方法。
- [ ] 添加 update 方法。
- [x] 包含 embedding 和 retrieval 配置字段。

必需字段：

```text
id
name
domain
source
source_base_url
version_label
embedding_provider
embedding_model
embedding_dimensions
chunking_strategy
chunk_size
chunk_overlap
retrieval_strategy
top_k
is_active
created_at
updated_at
```

### SourceDocument

- [x] 添加 `SourceDocument` SQLAlchemy 模型。
- [x] 添加 Pydantic schemas。
- [x] 将 document 关联到 `KnowledgeBase`。
- [x] 存储 GOV.UK 页面身份和来源 metadata。

必需字段：

```text
id
knowledge_base_id
title
url
category
subcategory
page_type
content_hash
last_crawled_at
last_updated_at
metadata
created_at
updated_at
```

### DocumentChunk

- [x] 添加 `DocumentChunk` SQLAlchemy 模型。
- [x] 添加 pgvector embedding 列。
- [x] 将 chunk 关联到 `SourceDocument` 和 `KnowledgeBase`。
- [x] 存储适合引用展示的 metadata。

必需字段：

```text
id
knowledge_base_id
document_id
chunk_index
section_title
content
content_hash
embedding
token_count
url
category
metadata
created_at
```

### ImportRun

- [x] 添加 `ImportRun` SQLAlchemy 模型。
- [x] 添加 create、complete、fail import run 的 service 方法。
- [x] 用它追踪 GOV.UK 语料导入状态。

必需字段：

```text
id
knowledge_base_id
source_file
corpus_version
status
document_count
chunk_count
skipped_count
error_message
started_at
finished_at
```

验收标准：

- Alembic migration 可以创建新表。
- 模型支持引用、评估和语料版本化。
- 第一版不需要完整 Job 模型。

## B3：AI 模型管理

目标：保留 NestJS 后端中较强的 provider/factory 设计。

### LLM 层

- [x] 定义 `LLMProvider` protocol/interface。
- [x] 实现 `LLMFactory`。
- [x] 实现 `LLMService`。
- [x] 添加 Ollama provider。
- [x] 添加 OpenAI provider。
- [x] 添加 DeepSeek provider。
- [x] 支持普通生成。
- [ ] 如果前端需要，后续支持 streaming。

建议接口：

```python
class LLMProvider(Protocol):
    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        ...
```

### Embedding 层

- [x] 定义 `EmbeddingProvider` protocol/interface。
- [x] 实现 `EmbeddingFactory`。
- [x] 实现 `EmbeddingService`。
- [x] 添加 Ollama embeddings provider。
- [x] 添加 OpenAI embeddings provider。
- [x] 保持 dimensions 可配置。

建议接口：

```python
class EmbeddingProvider(Protocol):
    async def embed_query(self, text: str) -> list[float]:
        ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        ...
```

环境变量：

```env
LLM_PROVIDER=ollama
LLM_MODEL=qwen2.5:14b
LLM_BASE_URL=http://localhost:11434

EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIMENSIONS=768
```

验收标准：

- LLM provider 可以通过 `.env` 切换。
- Embedding provider 可以通过 `.env` 切换。
- RAG 代码不直接依赖某一个模型供应商。

## B4：GOV.UK 导入器

目标：将清洗后的 GOV.UK 移民数据导入后端。

任务：

- [x] 确认 cleaned data 文件路径。
- [x] 确认 cleaned data schema。
- [x] 实现 `GovUkNormalizer`。
- [x] 实现 `GovUkImporter`。
- [x] 创建默认 `KnowledgeBase`，用于 GOV.UK immigration。
- [x] 导入 source documents。
- [x] 使用 `content_hash` 跳过重复 documents。
- [x] 创建 `ImportRun` record。
- [x] 报告 import counts 和 skipped counts。
- [x] 添加 import 的 script entry point。
- [x] 针对 cleaned GOV.UK test corpus 运行 importer。
- [x] 通过 `/api/documents` 验证导入 document 数量。
- [ ] 针对完整 cleaned GOV.UK corpus 运行 importer。
- [ ] 改进/验证 imported documents 的 category inference。
- [x] 重新向量化完整 123-document test corpus。

建议命令：

```bash
python -m app.scripts.import_govuk --file data/extraction/text/govuk_pages_full_text.jsonl
```

验收标准：

- Cleaned GOV.UK 数据可以重复导入。
- 重复导入不会创建重复 documents。
- Import result 可通过 `ImportRun` 查看。

## B5：向量化流水线

目标：将导入的 GOV.UK documents 转换为可搜索的向量 chunks。

流水线：

```text
SourceDocument
  -> TextCleaner
  -> Chunker
  -> TokenCounter
  -> EmbeddingService
  -> DocumentChunk store
```

任务：

- [x] 实现或复用 `TextCleaner`。
- [x] 实现 chunking strategy。
- [x] 在 chunk metadata 中保留 `title`、`url`、`category` 和 `section_title`。
- [x] 通过 `EmbeddingService` 生成 embeddings。
- [x] 将 chunks 存储到 `DocumentChunk`。
- [ ] 添加 pgvector vector index 支持。
- [ ] 添加测试，验证 chunk metadata preservation。
- [x] 向量化一个导入的 GOV.UK family visa document 作为 smoke test。

验收标准：

- Imported documents 被切分为 chunks。
- 每个 chunk 都有 content、embedding、URL、category 和 section title。
- Vector search 可以检索相关 chunks。

## B6：标准 RAG 基线

目标：构建 MSc 评估所需的基线系统。

调用链：

```text
Chat API
  -> RAGService
      -> RetrievalService
          -> EmbeddingService
          -> DocumentChunk vector search
      -> CitationBuilder
      -> LLMService
      -> response with citations
```

任务：

- [x] 实现 `RetrievalService`。
- [x] 实现 vector similarity search。
- [x] 添加 optional category filtering。
- [x] 实现 `CitationBuilder`。
- [x] 实现 `RAGService`。
- [x] 添加 source-grounded RAG prompt。
- [x] 添加 endpoint `POST /api/chat/rag`。
- [x] 返回带 citations 的 answer。
- [x] 添加 insufficient evidence fallback。
- [x] 验证 no-evidence RAG fallback response。
- [x] 针对 vectorized imported data 运行 RAG 并验证 citation response。
- [x] 针对更广泛的 vectorized corpus 运行 RAG，并验证 family、work、student、visitor categories 的 citation behavior。
- [ ] 构建 formal evaluation set，用于 answer quality scoring。

响应结构：

```json
{
  "answer": "...",
  "citations": [
    {
      "source_id": "chunk-id",
      "title": "Skilled Worker visa",
      "url": "https://www.gov.uk/skilled-worker-visa",
      "category": "work-visas",
      "section_title": "Eligibility",
      "snippet": "...",
      "score": 0.82
    }
  ],
  "agent_state": {
    "mode": "rag",
    "needs_clarification": false,
    "selected_categories": []
  }
}
```

验收标准：

- Standard RAG 可以回答事实型英国移民问题。
- 每个 answer 都返回 GOV.UK citations。
- 该 baseline 可用于后续实验。

## B7：会话支持

目标：在构建 Agentic RAG 之前支持多轮对话。

任务：

- [x] 添加 `Conversation` 模型。
- [x] 添加 `Message` 模型。
- [ ] 存储 user messages。
- [ ] 存储 assistant messages。
- [ ] 在 assistant messages 上存储 citations。
- [ ] 在 assistant messages 上存储 lightweight agent state。
- [ ] 添加 conversation APIs。

建议 APIs：

```text
POST /api/conversations
GET /api/conversations/{id}
POST /api/conversations/{id}/messages
```

验收标准：

- Multi-turn chat 可以持久化。
- Agentic clarification 可以使用之前的用户回答。

## B8：Agentic RAG

目标：在标准 RAG baseline 稳定后添加 agentic 行为。

Agent flow：

```text
User query
  -> AgentRouter
       -> detect category
       -> detect intent
       -> extract user facts
       -> check missing facts
       -> select tool
  -> Clarification response or RAGService
  -> Final response + agent_state
```

任务：

- [x] 添加 immigration domain category config。
- [x] 实现 intent/category planner。
- [x] 实现 missing information checker。
- [x] 实现 clarification question generation。
- [x] 实现 planned retrieval。
- [x] 为 family fee、skilled worker eligibility、student documents 和 visitor purpose questions 添加领域特定 clarification rules。
- [ ] 实现 citation verifier。
- [x] 添加 endpoint `POST /api/chat/agentic`。
- [x] 返回 agent state，供前端展示。
- [x] 拆分 `AgentRouter`、`UserFactExtractor` 和 `ToolSelector`。
- [x] 在 `agent_state` 中返回 `intent`、`selected_tool` 和 `extracted_facts`。

Clarification 示例：

```text
Skilled Worker:
- Do you already have a job offer from a UK licensed sponsor?
- Do you know the occupation code and salary?
- Are you applying from inside or outside the UK?

Student visa:
- Have you received a CAS from a licensed student sponsor?
- What course level are you applying for?
- Are you applying from inside or outside the UK?
```

验收标准：

- Agent 会针对信息不足的场景提出 clarification questions。
- Agent 会在检索前选择相关 immigration categories。
- 当 citations 较弱时，Agent 避免做无依据声明。

## B8.5：Agent 路由的混合检索

目标：将当前 category-filtered dense retrieval 升级为更可靠的领域特定 hybrid retrieval 架构。

当前 retrieval 状态：

```text
Dense vector retrieval
+ category filtering
+ title-aware embedding text
+ lightweight title lexical boost
```

这还不是严格意义上的 hybrid retrieval。规划设计为：

```text
Agentic Router
  -> select category namespace
  -> detect intent
  -> extract user facts
  -> choose retrieval tool

Retrieval tools:
  1. Vector retrieval for general explanation
  2. Title/category boosted retrieval for named routes
  3. Structured rule lookup for fee and requirement questions
  4. Citation verifier before final answer
```

任务：

- [ ] 在 documents/chunks 或 knowledge-base config 中添加 `vector_namespace` 概念。
- [ ] 将 immigration categories 映射到稳定的 retrieval namespaces。
- [ ] 让 `AgentService` 在 `agent_state` 中返回 selected namespace。
- [x] 为常见 GOV.UK fee tables 添加最小结构化 `FeeRule` config 或 model。
- [x] 添加 `UserFactExtractor`，提取 relationship、application location、CAS 和 visit purpose/duration 等事实。
- [x] 添加 `ToolSelector`，当前支持 `clarification`、`vector_retrieval` 和最小 `fee_rule` 路由。
- [x] 添加 `FeeRuleService.match()`，用于确定性 fee lookup。
- [x] 将支持的 family fee questions 在 normal RAG generation 之前路由到 structured rule lookup。
- [ ] 保留 RAG 作为 supporting explanation 和 citation context。
- [ ] 添加 citation verifier，检查 answer claims 是否由 sources 支持。
- [ ] 添加 retrieval comparison tests：dense only vs namespace routed vs structured rule lookup。

验收标准：

- Fee questions 不再只依赖 chunk similarity。
- 相似 visa routes 的混淆概率降低。
- 系统可以解释选择了哪个 retrieval tool。
- 架构可以作为 `Standard RAG` vs `Agentic RAG` vs `Agentic Hybrid RAG` 进行评估。

推荐推进主线：

```text
1. 强化 Router
2. 引入 Structured Tools
3. 加入 Namespace-Aware Retrieval
4. 扩展 Evaluation
5. 添加 Citation Verifier
6. 支持 Multi-turn Clarification Memory
```

这个顺序的原因是：

- 先保证 agent 决策正确。
- 再把高风险问题从 RAG 猜测改成结构化工具。
- 然后提升 retrieval 隔离度。
- 最后再补 verifier 和多轮记忆，减少错误累积。

## B9：评估支持

目标：支持 dissertation experiments，对比 general LLM、standard RAG 和 Agentic RAG。

任务：

- [ ] 定义 evaluation question schema。
- [ ] 添加 evaluation data file 支持。
- [ ] 实现 script 运行 general LLM baseline。
- [ ] 实现 script 运行 standard RAG baseline。
- [ ] 实现 script 运行 Agentic RAG。
- [ ] 一致地存储 outputs。
- [ ] 添加 manual evaluation 的 scoring fields。
- [ ] 导出 results 到 CSV 或 JSON。

建议 question types：

| 类型 | 目的 |
| --- | --- |
| factual | 直接政策查询 |
| scenario | 用户特定移民情境 |
| ambiguous | 测试 clarification behavior |

验收标准：

- Evaluation outputs 可以直接用于 dissertation tables。
- Experiments 可复现。

## 即时实现顺序

开始编码时使用该顺序：

1. 重构项目结构。
2. 添加数据模型和 migrations。
3. 实现 AI provider/factory 层。
4. 实现 GOV.UK importer。
5. 实现 vectorization pipeline。
6. 实现带 citations 的 standard RAG。
7. 添加 conversation persistence。
8. 添加 Agentic RAG。
9. 添加 agent-routed hybrid retrieval 和 structured rule lookup。
10. 添加 evaluation scripts。

## 实现日志

| 日期 | 更新 | 验证 |
| --- | --- | --- |
| 2026-04-22 | 添加模块化后端结构、领域模型、AI provider/factory 层、GOV.UK importer skeleton、vectorization pipeline、retrieval/RAG services 和初始 agentic endpoint。 | `python -m compileall app`、`python -c "import app.main"`、`pytest -q` 以及 FastAPI `/health` TestClient 检查均通过。 |
| 2026-04-22 | 澄清后端 retrieval 架构：当前系统是带 title boost 的 category-filtered dense retrieval，目标是带 structured rule lookup 的 agent-routed hybrid retrieval。 | 更新 `03_BACKEND_ARCHITECTURE.md` 并添加 B8.5 实现任务。 |

## 当前验证状态

- [x] Python syntax compilation 通过。
- [x] `app.main` 成功 import。
- [x] Pytest placeholder 通过。
- [x] `/health` route 通过 FastAPI TestClient 返回 HTTP 200。
- [x] `/api/chat/agentic` clarification path 返回 HTTP 200，且不需要 retrieval。
- [x] 当 `LLM_MODEL` 临时设置为已安装的本地 Ollama model（`llama3.1:8b`）时，`/api/chat/simple` 可工作。
- [ ] 本地环境仍似乎将 `LLM_MODEL` 覆盖为 `qwen2.5:14b`；该 model 未安装在本地 Ollama。
- [x] 默认后端数据库已改为 `uk_immigration_rag_db`。
- [x] 新的 clean database `uk_immigration_rag_db` 已创建。
- [x] 表已通过 `init_db()` 成功初始化。
- [x] DB-backed endpoints 在新的 clean database 上通过。
- [x] GOV.UK test corpus import without vectorization 成功。
- [ ] Database migration 尚未生成。
- [x] PostgreSQL/pgvector vectorized smoke test 针对一个 GOV.UK family visa document 通过。
- [x] 完整 123-document GOV.UK test corpus 已向量化为 520 chunks。
- [x] RAG smoke tests 针对 family、student、visitor 和 Seasonal Worker examples 通过。
- [ ] Full production corpus vectorized import 尚未测试。

## 接口测试日志

| 日期 | 测试 | 结果 | 备注 |
| --- | --- | --- | --- |
| 2026-04-22 | `GET /health` | 通过 | 返回 HTTP 200 和 model configuration。 |
| 2026-04-22 | `GET /` | 通过 | 返回 backend service metadata。 |
| 2026-04-22 | `POST /api/chat/agentic`，使用信息不足的 Skilled Worker question | 通过 | 返回 clarification state 和 follow-up question。 |
| 2026-04-22 | `POST /api/chat/simple`，使用 default config | 阻塞 | Local Ollama 没有 `qwen2.5:14b`。 |
| 2026-04-22 | `POST /api/chat/simple`，临时设置 `LLM_MODEL=llama3.1:8b` | 通过 | 返回 `Hello!`。 |
| 2026-04-22 | DB-backed endpoints，使用 default config | 阻塞 | Default config 指向 `rag_db`，与 Docker Compose 不匹配。 |
| 2026-04-22 | DB-backed endpoints，临时设置 `DATABASE_URL=.../memora_db` | 阻塞 | 现有 database 有旧表；缺少 `knowledge_bases.domain`。 |
| 2026-04-22 | 创建 clean database `uk_immigration_rag_db` | 通过 | 避免旧 `memora_db` schema 冲突。 |
| 2026-04-22 | 对 `uk_immigration_rag_db` 运行 `init_db()` | 通过 | Tables 和 pgvector extension 初始化成功。 |
| 2026-04-22 | `POST /api/knowledge-base/default` | 通过 | 创建/读取默认 GOV.UK Immigration Knowledge Base。 |
| 2026-04-22 | `GET /api/knowledge-base` | 通过 | 返回默认 knowledge base。 |
| 2026-04-22 | Import 前 `GET /api/documents` | 通过 | 返回 empty list。 |
| 2026-04-22 | Import 前 `GET /api/import-runs` | 通过 | 返回 empty list。 |
| 2026-04-22 | Vectorized data 前 `POST /api/chat/rag` | 通过 | 返回 insufficient-evidence fallback。 |
| 2026-04-22 | 使用 `--no-vectorize` 导入 GOV.UK test JSONL | 通过 | 导入 123 source documents，并创建一个 completed `ImportRun`。 |
| 2026-04-22 | Import 后 `GET /api/documents?limit=3` | 通过 | 返回 imported GOV.UK documents；total = 123。 |
| 2026-04-22 | Import 后 `GET /api/import-runs?limit=3` | 通过 | 返回 completed import run；documents = 123，chunks = 0。 |
| 2026-04-22 | 向量化一个导入的 family visa document | 通过 | 生成 5 条 `DocumentChunk` rows，带 embeddings。 |
| 2026-04-22 | 检索 family visa cost | 通过 | 返回 3 个相关 chunks，scores 约 0.72-0.79。 |
| 2026-04-22 | 针对 family visa cost 调用 `POST /api/chat/rag` | 通过 | 返回 answer 和 3 个 GOV.UK citations。 |
| 2026-04-22 | 针对 spouse family visa cost 调用 `POST /api/chat/agentic` | 通过 | heuristic fix 后，跳过不必要 clarification，选择 `family-visas`，返回带 citations 的 answer。 |
| 2026-04-22 | 向量化前 20 个 additional documents | 通过 | Total chunks 增加到 74。 |
| 2026-04-22 | 向量化 student、visitor 和 Seasonal Worker target documents | 通过 | Total chunks 增加到 140。 |
| 2026-04-22 | 使用 title-aware embedding text 重新向量化全部 123 test documents | 通过 | 创建 520 chunks。 |
| 2026-04-22 | RAG multi-category smoke test | 先 mixed 后 improved | Family、student、visitor 工作；Seasonal Worker 最初检索到相似 worker visas。 |
| 2026-04-22 | 添加 title-aware embedding 和 title lexical boost | 通过 | Seasonal Worker query 现在将 Seasonal Worker citations 排在顶部。 |
| 2026-04-22 | 添加 intent-aware clarification rules | 通过 | Ambiguous family fee 会询问 relationship/location；Skilled Worker eligibility 会询问 job offer 和 salary/occupation code。 |
| 2026-04-22 | 添加 family partner fee grounding hint | 通过 | Spouse/outside-UK family visa fee 现在从正确 GOV.UK fee row 返回 GBP 1,938。 |
| 2026-04-22 | Domain unit tests | 通过 | 6 个 tests 覆盖 category detection、intent detection 和 missing fact logic。 |

## 已知检索问题

- Agentic RAG 现在会将 ambiguous family visa fee questions 路由到 clarification，而不是直接生成。
- Family visa spouse/outside-UK fee questions 使用 grounding hint 来匹配正确的 GOV.UK fee row，避免 adult-dependent-relative fee 泄漏。
- Retrieval 现在使用 title-aware embeddings 和轻量级 title lexical boost，但后续应与 hybrid search 或 reranking 进行 dissertation 对比。

## 暂时避免的事项

- [ ] 暂不构建完整 async Job queue。
- [ ] 暂不构建 multi-user RBAC。
- [ ] 暂不继续扩展 NestJS 后端。
- [ ] 暂不优先构建通用 file-upload knowledge platform。
- [ ] 暂不在 standard RAG evaluation 前实现复杂 multi-agent collaboration。
