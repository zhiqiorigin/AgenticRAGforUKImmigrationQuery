# RAG 环境设置脚本 (Windows PowerShell)

Write-Host "🚀 开始设置 RAG 环境..." -ForegroundColor Green

# 环境配置
$ENV_NAME = "rag-env"
$PYTHON_VERSION = "3.11"

# 检查 conda 是否安装
Write-Host "`n📋 检查 Conda..." -ForegroundColor Cyan
try {
    conda --version
    Write-Host "✅ Conda 已安装" -ForegroundColor Green
} catch {
    Write-Host "❌ 未找到 Conda，请先安装 Anaconda 或 Miniconda" -ForegroundColor Red
    Write-Host "下载地址: https://docs.conda.io/en/latest/miniconda.html" -ForegroundColor Yellow
    exit 1
}

# 创建环境
Write-Host "`n🔨 创建虚拟环境: $ENV_NAME" -ForegroundColor Cyan
conda create -n $ENV_NAME python=$PYTHON_VERSION -y

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ 环境创建失败" -ForegroundColor Red
    exit 1
}

Write-Host "✅ 环境创建成功" -ForegroundColor Green

# 激活环境并安装依赖
Write-Host "`n📦 安装依赖..." -ForegroundColor Cyan

# 安装 Jupyter
Write-Host "安装 Jupyter..." -ForegroundColor Yellow
conda install -n $ENV_NAME jupyter ipykernel -y

# 安装 Python 包
Write-Host "安装 LangChain..." -ForegroundColor Yellow
conda run -n $ENV_NAME pip install langchain langchain-ollama langchain-community langchain-text-splitters

Write-Host "安装向量数据库..." -ForegroundColor Yellow
conda run -n $ENV_NAME pip install chromadb

Write-Host "安装文档处理..." -ForegroundColor Yellow
conda run -n $ENV_NAME pip install pypdf2 python-docx

Write-Host "安装 Sentence Transformers..." -ForegroundColor Yellow
conda run -n $ENV_NAME pip install sentence-transformers

# 注册 Jupyter kernel
Write-Host "`n🔧 注册 Jupyter kernel..." -ForegroundColor Cyan
conda run -n $ENV_NAME python -m ipykernel install --user --name=$ENV_NAME --display-name="Python ($ENV_NAME)"

Write-Host "`n✅ 环境设置完成！" -ForegroundColor Green
Write-Host "`n下一步:" -ForegroundColor Cyan
Write-Host "  1. 激活环境: conda activate $ENV_NAME" -ForegroundColor Yellow
Write-Host "  2. 启动 Ollama 并下载模型:" -ForegroundColor Yellow
Write-Host "     ollama pull qwen2.5:7b" -ForegroundColor Gray
Write-Host "     ollama pull nomic-embed-text" -ForegroundColor Gray
Write-Host "  3. 在 VS Code 中打开 Notebook 并选择 'Python ($ENV_NAME)' 内核" -ForegroundColor Yellow
Write-Host "  4. 或者启动 Jupyter: jupyter notebook" -ForegroundColor Yellow
