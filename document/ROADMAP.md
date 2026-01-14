# Memora Project Status & Roadmap
## 0. 项目目录结构 (Project Structure)

> *融合现有目录结构与演进方向的完整视图。此结构旨在实现“厚平台(Core)、薄应用(Features)”的设计目标。*

```text
src/
├── common/             # 通用基础模块
├── core/               # AI 核心能力层 (Infrastructure & Engine)
│   ├── llm/            # [Done] 模型供应商适配
│   ├── vectorization/  # [Done] 文本向量化流水线 (Text Embedding)
│   ├── deepdoc/        # [Evolution] 深度文档理解 (Visual/Layout/OCR) -> 补充 vectorization
│   ├── retrieval/      # [Evolution] 独立检索内核 (Hybrid Search) -> 从 rag 模块解耦
│   ├── workflow/       # [Evolution] 推理编排引擎 (Decision Graph) -> 替代硬编码的 RAG 流程
│   ├── agent/          # [Pending] 智能体运行时 (Runtime & Tools)
│   └── chat/           # [Done] 会话与上下文管理 (用户交互入口/RAG 调用方)
└── features/           # 业务应用层 (Domain Logic)
    ├── files/          # [Done] 原始文件资产管理
    ├── jobs/           # [Done] 数据处理流水线 (ETL Jobs)
    └── knowledgeBase/  # [Done] 知识库策略配置
```

## 1. 后端架构设计与现状 (Backend Architecture & Status)

基于 NestJS 构建的 Clean Architecture 风格 RAG 后端，遵循 **Data (Assets) -> Policy (KB) -> Execution (Jobs)** 的核心设计理念。

8
### 1.1 核心模块完成度 (Core Modules Status)

#### 🧠 Knowledge Base (策略容器)
> *RAG 系统的“大脑”，定义数据如何被理解及存储。*
- [x] **策略隔离**: 每个 KB 拥有独立的 `vectorNamespace` (对应独立数据库表)。
- [x] **配置锁定**: 数据写入后自动锁定 Embedding 配置，防止维度混淆。
- [x] **策略定义**: 支持自定义 Embedding 模型与 Chunk 参数。

#### 📄 Files (原始资产)
> *系统的“原材料”，不可变的原始数据。*
- [x] **状态追踪**: 记录 Uploaded / Deleted 状态，不耦合向量化状态。
- [x] **归属绑定**: 严格归属于特定 KB，确立数据边界。
- [x] **存储抽象**: 实现 StorageService 接口。

#### ⚙️ Jobs (执行引擎)
> *连接“原材料”与“策略”的动态执行过程。*
- [x] **配置快照 (Snapshot)**: 任务创建时复制 KB 配置，保证任务执行的确定性（不受后续 KB 配置修改影响）。
- [x] **异步状态机**: 完整管理 Created -> Queued -> Processing -> Done/Failed 状态流转。
- [x] **错误追踪**: 记录详细的执行日志与失败原因。

### 1.3 AI 基础设施 (AI Infrastructure)

#### 🔄 Vectorization Pipeline (向量化流水线)
> *从非结构化文档到高维向量的 ETL 管道。*
- [x] **Multi-format Loader**: 重构为策略模式，支持 PDF, DOCX, PPTX, TXT 等多格式解析。
- [x] **Pipeline**: 实现了 Loader (加载) -> Chunker (切分) -> Embedding (向量化) 的自动化流转。
- [x] **VectorStore**: 封装了基于 `pgvector` 的 CRUD 与相似度搜索操作。

#### 🤖 AI Engine (智能引擎)
- [x] **LLM Factory**: 统一适配 OpenAI / Ollama / DeepSeek 等多模型供应商，支持 SSE 流式输出。
- [x] **RAG Flow**: 实现了 Retrieve (检索) -> Augment (增强) -> Generate (生成) 的标准闭环。

---

## 2. 核心开发任务 (Core Development Roadmap)

### Phase 1: 数据底座与内容解析 (Data Ingestion & Parsing)
**Target**: 让系统能够理解所有主流格式，并保留关键的版面信息（如页码）。
- [x] **1.1 多格式加载器 (Multi-format Loader)**
  - 集成 `@langchain/community` 生态。
  - 实现 `DocxLoader`, `PPTXLoader`, `TextLoader`。
  - 重构 `FileLoader`: 实现策略模式，统一返回 `Document` 结构。

- [ ] **1.2 容错与清洗 (Robustness & Cleaning)** [PRIORITY: HIGH]
  - 增加 `TextCleaner` 用于去除不可见字符与乱码 (Pre-processing).
  - 增加 Job 失败重试机制 (Resilience).

上述已经完成

现在发现问题，  上传的时候物理文件都在upload里面了，然后这个存储方式无法实现不同用户之间的隔离

### Phase 2: 混合检索增强 (Hybrid Search & Retrieval) [NEXT SPRINT]
**Target**: 引入关键词检索，解决向量检索“对专有名词不敏感”的问题。

#### 2.1 Postgres 全文检索 (Full-Text Search)
- [ ] **Schema Migration**:
  - 由于使用 LangChain `PGVectorStore`，需要通过 raw query 修改表结构。
  - 添加 `tsvector` 列与 `GIN Index`。
  - 创建 Trigger 自动将新增文档内容同步到 `tsvector`。
- [ ] **Keyword Query Implementation**:
  - 实现基于 `plainto_tsquery` 或 `websearch_to_tsquery` 的 SQL 查询方法。

#### 2.2 混合检索策略 (Hybrid Strategy)
- [ ] **Weighted Search (加权融合)**:
  - 实现公式: $Score = \alpha \cdot VectorScore + (1-\alpha) \cdot KeywordScore$。
- [ ] **RRF (Reciprocal Rank Fusion)**:
  - (进阶) 使用倒数排名融合算法，无需归一化分数，效果更稳健。
  - 公式: $RRFscore(d) = \sum_{r \in R} \frac{1}{k + r(d)}$

#### 2.3 引用溯源 (Citation)
- [ ] **Citation Schema**:
  - 统一 RAG 返回格式，携带 `citations` 数组 (含 Metadata, PageNum, FileID)。

### Phase 3: 智能体与工具链 (Agents & Tools)
**Target**: 从单纯的 RAG 问答进化为能够自主执行任务的 Agent。
- [ ] **3.1 智能体会话管理 (Agent Session)**
  - 区分 `SimpleChat` (纯对话) 和 `AgentChat` (带思考)。
- [ ] **3.2 工具注册机制 (Tool Registry)**
  - 实现 `@Tool()` 装饰器，方便注册 Backend Service 为 LLM 工具。
  - 预置工具: `WebSearch`, `Calculator`, `DatabaseQuery`.

### Phase 4: 运维与监控 (Ops & Observability)
- [ ] **4.1 链路追踪 (Tracing)**
  - 接入 LangSmith 或 Jaeger，追踪 LLM Token 消耗与耗时。
- [ ] **4.2 缓存层 (Caching)**
  - 引入 Redis 缓存高频 Embedding 结果。