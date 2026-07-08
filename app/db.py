"""
Database connection and session management.
"""
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import text
from app.config import settings

engine = create_engine(settings.database_url, echo=False)

def init_db():
    """Ensure pgvector extension exists before creating tables."""
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()

def get_session():
    """FastAPI dependency for database sessions."""
    with Session(engine) as session:
        yield session
