# Backend Python 快速启动

所有命令默认从 `apps/backend-python` 执行。

## 安装依赖

```powershell
cd apps/backend-python
python -m pip install -r requirements.txt
```

## 配置环境

```powershell
Copy-Item .env.example .env
```

至少检查：

```text
DATABASE_URL
LLM_PROVIDER
LLM_MODEL
LLM_BASE_URL
LLM_API_KEY
EMBEDDING_PROVIDER
EMBEDDING_MODEL
EMBEDDING_BASE_URL
CORS_ORIGINS
```

## 本地数据库

使用 Docker 启动 pgvector PostgreSQL：

```powershell
docker run -d `
  --name rag-postgres `
  -e POSTGRES_PASSWORD=postgres `
  -e POSTGRES_DB=rag_db `
  -p 5432:5432 `
  ankane/pgvector
```

迁移数据库：

```powershell
alembic upgrade head
```

## 启动 API

```powershell
uvicorn app.main:app --reload --port 8000
```

API docs：

```text
http://localhost:8000/docs
```

## Ollama 本地模型

```powershell
ollama pull llama3.1:8b
ollama pull nomic-embed-text
```

默认 Ollama 地址：

```text
http://localhost:11434
```

## 常用接口

Agentic RAG：

```powershell
curl -X POST "http://localhost:8000/api/chat/agentic" `
  -H "Content-Type: application/json" `
  -d '{ "question": "How much is a spouse visa from outside the UK?", "top_k": 5 }'
```

Standard RAG：

```powershell
curl -X POST "http://localhost:8000/api/chat/rag" `
  -H "Content-Type: application/json" `
  -d '{ "question": "What documents do I need for a Student visa?", "top_k": 5 }'
```

Direct agentic CLI：

```powershell
python -m app.scripts.agentic_chat
```

## 测试与评估

```powershell
python -m pytest
python -m app.evaluation.run_agent_system_eval
```

如果本地没有可用模型、embedding provider 或 vector data，评估可能无法完整运行，应在任务记录中说明 blocker。
