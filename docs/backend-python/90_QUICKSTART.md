# 快速启动脚本

## Windows (PowerShell)

```powershell
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境
cp .env.example .env
# 编辑 .env 文件

# 3. 启动数据库（如果使用 Docker）
docker run -d `
  --name rag-postgres `
  -e POSTGRES_PASSWORD=postgres `
  -e POSTGRES_DB=rag_db `
  -p 5432:5432 `
  ankane/pgvector

# 4. 初始化数据库
alembic upgrade head

# 5. 启动服务
uvicorn app.main:app --reload --port 8000
```

## Linux/Mac

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境
cp .env.example .env
# 编辑 .env 文件

# 3. 启动数据库（如果使用 Docker）
docker run -d \
  --name rag-postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=rag_db \
  -p 5432:5432 \
  ankane/pgvector

# 4. 初始化数据库
alembic upgrade head

# 5. 启动服务
uvicorn app.main:app --reload --port 8000
```

## 使用 Ollama 作为 LLM

```bash
# 安装 Ollama
# 访问 https://ollama.ai

# 拉取模型
ollama pull qwen2.5:14b
ollama pull nomic-embed-text

# Ollama 会在 http://localhost:11434 提供服务
```

## API 使用示例

### 上传文档
```bash
curl -X POST "http://localhost:8000/api/documents/upload" \
  -F "file=@your_document.pdf" \
  -F "title=文档标题" \
  -F "description=文档描述"
```

### 查询问答
```bash
curl -X POST "http://localhost:8000/api/chat/query" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "你的问题？",
    "top_k": 5
  }'
```

### 简单对话
```bash
curl -X POST "http://localhost:8000/api/chat/simple" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "你好"
  }'
```

访问 API 文档：http://localhost:8000/docs
