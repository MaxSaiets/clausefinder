"""
FastAPI application entry point.
"""
from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.db import init_db, engine
from app.models import SQLModel

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure pgvector extension exists, then auto-create all tables.
    # This is idempotent — safe to run on every startup.
    init_db()
    SQLModel.metadata.create_all(engine)
    yield

from app.core.rate_limit import setup_rate_limiting
from app.api import routes_documents, routes_query, routes_audit, routes_ui

def create_app() -> FastAPI:
    app = FastAPI(
        title="ClauseFinder API",
        description="Legal RAG with strict quote citations.",
        version="0.1.0",
        lifespan=lifespan
    )
    
    setup_rate_limiting(app)
    
    app.include_router(routes_documents.router)
    app.include_router(routes_query.router)
    app.include_router(routes_audit.router)
    app.include_router(routes_ui.router)
    
    @app.get("/health")
    def health():
        return {"status": "ok"}
        
    return app
