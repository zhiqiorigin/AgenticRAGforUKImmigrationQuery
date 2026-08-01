# UKImmigrationCompass Project Status & Roadmap
## 0. 项目目录结构 (Project Structure)

> *融合现有目录结构与演进方向的完整视图。此结构旨在实现“厚平台(Core)、薄应用(Features)”的设计目标。*

```text
src/
├── common/             # 通用基础模块
├── core/               # AI 核心能力层 (Infrastructure & Engine)
│   ├── llm/            # [Done] 模型供应商适配
│   ├── vectorization/  # [Done] 文本向量化流水线 (Text Embedding)
│   ├── deepdoc/        # [Evolution] 深度文档理解 (Layout/Formula/Table) -> 论文解析核心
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

- [x] **1.2 容错与清洗 (Robustness & Cleaning)** [PRIORITY: HIGH]
  - 增加 `TextCleaner` 用于去除不可见字符与乱码 (Pre-processing).
  - 增加 Job 失败重试机制 (Resilience).

- [x] **1.3 存储层重构 (Storage Refactoring)** [PRIORITY: HIGH]
  - **背景**: 当前所有文件平铺在 `uploads` 根目录，缺乏用户/租户隔离，存在安全隐患。
  - **任务**:
    - [x] 实现 `Key-Based Storage`: 实现 `user_id/kb_id/filename` 层级结构，并在 Controller 层适配 CurrentUser 隔离。
    - [ ] 接入对象存储适配器 (S3/MinIO/OSS)，为未来上云做准备。

### Phase 1.5: 深度研读能力 (Deep Research Capabilities) [NEW FOCUS]
**Target**: 针对学术论文(PDF)进行深度解析，还原人类阅读体验。
- [ ] **1.5.1 复杂版面分析 (Layout Analysis)**
  - **Column Detection**: 识别并正确排序双栏/多栏排版，防止跨栏阅读导致的语义错乱。
  - **Artifact Removal**: 自动剔除页眉、页脚、页码，减少噪声对检索的干扰。
  - **技术选型**: 调研集成 `Nougat` (Meta) 或 Microsoft `LayoutLM`。
- [ ] **1.5.2 结构化提取 (Structured Extraction)**
  - **Table Parsing**: 识别 PDF 中的表格并转换为 Markdown/HTML 格式，保留行列表头语义。
  - **Formula Preservation**: 识别行内与块级数学公式，转换为 LaTeX 格式，避免 OCR 为乱码。
- [ ] **1.5.3 元数据增强 (Metadata Enrichment)**
  - **Auto-Tagging**: 利用 LLM 或正则自动提取论文的核心元数据 (Title, Authors, Publish Year, Journal/Conference)。
  - **External API**: (Optional) 对接 CrossRef/ArXiv/Semantic Scholar API 补全引用格式 (BibTeX)。
  - **解决**: 用户上传 "1234.pdf" 后能自动重命名为 "Attention Is All You Need.pdf"，并归档到正确年份。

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

#### 2.3 精确引用与溯源 (Visual Citation)
- [ ] **Citation Schema**:
  - 统一 RAG 返回格式，携带 `citations` 数组 (含 Metadata, PageNum, FileID)。
- [ ] **Visual Grounding (视觉定位)**:
  - 在解析阶段记录文本块的 Bounding Box (坐标)。
  - 支持前端在 PDF 预览中高亮显示答案来源段落 (Highlighting)。

### Phase 2.5: RAG 精度极致优化 (Accuracy Optimization) [DEEP DIVE]
**Target**: 通过引入“重排序”与“查询重写”等高阶技巧，突破单纯向量检索的精度天花板。
- [ ] **2.5.1 重排序 (Re-ranking)** [CRITICAL]
  - **背景**: 向量检索(Bi-encoder)计算速度快但精度一般，容易召回“似是而非”的内容。
  - **任务**: 引入 Cross-Encoder (如 `bge-reranker` 或 `Cohere`) 对初步召回的 Top-50 结果进行二次精细打分，最终只取 Top-8 给 LLM。**这是提升 RAG 准确率最有效的单一手段。**
- [ ] **2.5.2 高级切片策略 (Advanced Chunking)**
  - **Parent-Child Indexing**: "小块索引，大块召回"。对句子级(Small Chunk)进行向量化以提高检索灵敏度，但召回时返回其所属的父文档块(Large Chunk)以提供完整上下文。
  - **Semantic Chunking**: 摒弃固定字符数切分，基于 Embedding 相似度的突变点进行自然断句，避免把一个完整的论证逻辑切碎。
- [ ] **2.5.3 查询增强 (Query Transformation)**
  - **Query Expansion**: 针对学术场景，利用 LLM 将用户的短问题扩展为包含同义词、专业术语的丰富查询（e.g. 搜 "Attention机制" -> 扩展为 "Self-Attention", "Transformer Architecture"）。
  - **HyDE (Hypothetical Document Embeddings)**: 面对抽象问题，先让 LLM 生成一个“假设性答案”，再用这个答案去检索文档，大幅提升语义匹配度。

### Phase 3: 智能体与工具链 (Agents & Tools)
**Target**: 从单纯的 RAG 问答进化为能够自主执行任务的 Agent。
- [ ] **3.0 会话记忆与上下文 (Contextual Memory)** [FOUNDATION]
  - **Session Persistence**: 实现基于 `ConversationID` 的会话持久化，区分“单文档模式”与“全库模式”。
  - **Context Optimization**: 引入滑动窗口 (Sliding Window) 与摘要记忆 (Summary Memory)，支持长篇研读场景下的连续追问。
- [ ] **3.1 科研智能体 (Research Agents)**
  - **Literature Review Agent**: 给定主题，自动从知识库中综合多篇论文生成综述。
  - **Contrast Agent**: 针对两篇或多篇论文的方法、数据、结论进行表格化对比。
- [ ] **3.2 引用图谱 (Citation Graph)**
  - 自动提取 PDF 的参考文献列表 (References)。
  - 构建论文引用网络，推荐相关联的已读/未读文献。
- [ ] **3.3 多语言翻译服务 (Multilingual Service)** [MATCH FRONTEND 3.4]
  - **Document Translation**: 实现“全文翻译”异步任务，将解析后的 Markdown 逐段翻译并保留原文结构。
  - **Translation Cache**: 缓存翻译结果 (Translated Markdown)，支持前端“沉浸式双语”模式的秒级切换。
  - **Terminology Consistency**: (进阶) 维护文档级的术语一致性词典，避免同一个术语在不同段落翻译不同。

### Phase 4: 运维与监控 (Ops & Observability)
- [ ] **4.1 链路追踪 (Tracing)**
  - 接入 LangSmith 或 Jaeger，追踪 LLM Token 消耗与耗时。
- [ ] **4.2 缓存层 (Caching)**
  - 引入 Redis 缓存高频 Embedding 结果。
- [ ] **4.3 实时网关 (Real-time Gateway)** [MATCH FRONTEND 2.3]
  - **WebSocket / SSE**: 建立双向通信通道，实时推送 `File Parsing` 和 `Translation Job` 的进度与状态。
  - **Event Bus**: 内部集成 Redis Pub/Sub，解耦任务执行器与前端通知服务。
