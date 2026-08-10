import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, documents, health, import_runs, knowledge_base, policy_graph
from app.config import settings
from app.core.agent_core.service import get_agent_core_service
from app.database import init_db
from app.observability import configure_observability

logging.basicConfig(
    level=logging.INFO if settings.debug else logging.WARNING,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="UK Immigration Agentic RAG Backend",
    description="FastAPI backend for GOV.UK immigration RAG, Agentic RAG, citations, and evaluation.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)
configure_observability(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    logger.info("Starting UK Immigration Agentic RAG Backend...")
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as exc:
        logger.error("Database initialization failed: %s", exc)

    # Fail fast for duplicate/invalid tool definitions and unsafe policy
    # combinations before the API accepts Agent runs.
    agent_core = get_agent_core_service()
    agent_core.catalog.validate()
    await agent_core.initialize_persistence()

    logger.info("LLM Provider: %s", settings.llm_provider)
    logger.info("LLM Model: %s", settings.llm_model)
    logger.info("Embedding Provider: %s", settings.embedding_provider)
    logger.info("Embedding Model: %s", settings.embedding_model)


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down UK Immigration Agentic RAG Backend...")
    await get_agent_core_service().shutdown_persistence()


app.include_router(health.router)
app.include_router(chat.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(import_runs.router, prefix="/api")
app.include_router(knowledge_base.router, prefix="/api")
app.include_router(policy_graph.router, prefix="/api")


@app.get("/")
async def root():
    return {
        "name": "UK Immigration Agentic RAG Backend",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.debug,
    )
