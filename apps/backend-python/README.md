# UKVisaCompass RAG Backend - Simple Version

基于 FastAPI 的简化 RAG 系统，专注于核心功能：文档管理、向量化、智能问答。

## 设计理念

这是一个轻量级的 RAG 系统，适合用于特定领域的智能助手（如移民咨询、法律建议等）。

**核心功能：**
- 📄 文档上传与管理
- 🔍 自动向量化和索引
- 💬 基于上下文的智能问答
- 🎯 支持多种 LLM 提供商（OpenAI、Ollama、DeepSeek）


## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

```bash
cp .env.example .env
# 编辑 .env 设置数据库和 LLM 配置
```

### 3. 初始化数据库

```bash
# 创建数据库迁移
alembic revision --autogenerate -m "init"

# 执行迁移
alembic upgrade head
```

### 4. 启动服务

```bash
uvicorn app.main:app --reload --port 8000
```

API 文档: http://localhost:8000/docs

## 项目结构

```
backend-python/
├── app/
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理
│   ├── database.py          # 数据库连接
│   │
│   ├── models/              # 数据模型（只有 Document）
│   │   └── document.py
│   │
│   ├── services/            # 业务逻辑
│   │   ├── llm.py          # LLM 服务
│   │   ├── vectorization.py # 向量化服务
│   │   └── rag.py          # RAG 工作流
│   │
│   ├── routers/            # API 路由
│   │   ├── documents.py    # 文档管理
│   │   └── chat.py         # 问答接口
│   │
│   └── utils/              # 工具函数
│       └── file_parser.py  # 文件解析
│
├── alembic/                # 数据库迁移
├── uploads/                # 文件上传目录
├── .env
├── requirements.txt
└── README.md
```

## API 端点

### 文档管理
- `POST /api/documents/upload` - 上传文档
- `GET /api/documents` - 获取文档列表
- `DELETE /api/documents/{id}` - 删除文档

### 问答
- `POST /api/chat/query` - RAG 问答
- `POST /api/chat/simple` - 简单对话（无 RAG）

## 使用示例

### 1. 上传文档

```bash
curl -X POST "http://localhost:8000/api/documents/upload" \
  -F "file=@immigration_guide.pdf"
```

### 2. 提问

```bash
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "申请英国工作签证需要什么条件？",
    "top_k": 5
  }'
```

## 环境变量说明

```env
# 数据库
DATABASE_URL=postgresql://user:pass@localhost:5432/rag_db

# LLM 配置
LLM_PROVIDER=ollama          # openai, ollama, deepseek
LLM_MODEL=qwen2.5:14b
LLM_BASE_URL=http://localhost:11434

# 向量模型
EMBEDDING_MODEL=nomic-embed-text
```

## 技术栈

- **FastAPI**: Web 框架
- **SQLAlchemy**: ORM
- **PostgreSQL + pgvector**: 向量数据库
- **LangChain**: AI 工具链
- **Pydantic**: 数据验证

## License

MIT
