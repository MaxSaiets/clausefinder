"""
Fixtures for tests.
"""
import pytest
from sqlmodel import Session, create_engine
from fastapi.testclient import TestClient
from typing import List, Tuple, Dict, Any

from app.db import SQLModel
from app.main import create_app
from app.models import Clause
from app.core.llm import LlmClient, CallRecord

# Use SQLite in-memory for fast DB tests
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False}
)

@pytest.fixture(name="session")
def session_fixture():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)

@pytest.fixture(name="client")
def client_fixture(session: Session):
    app = create_app()
    
    # Override dependency
    from app.db import get_session
    def get_session_override():
        return session
        
    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

class FakeLlm(LlmClient):
    """A fake LLM client for testing orchestrator without network calls."""
    def __init__(self, responses: List[str] = None, embeddings: List[List[float]] = None):
        super().__init__()
        # We will pop responses for chat()
        self._responses = responses or []
        self._embeddings = embeddings or [[0.1] * 1536]
        
    def embed_texts(self, texts: List[str], purpose: str = "embed") -> List[List[float]]:
        # Return a fake embedding for each text
        emb = self._embeddings[0] if self._embeddings else [0.1] * 1536
        self.records.append(CallRecord(purpose, "fake-model", 10, 0, 0.001))
        return [emb for _ in texts]
        
    def chat(self, messages: List[Dict[str, str]], purpose: str, model: str = None, **kwargs) -> Tuple[str, Any]:
        if not self._responses:
            return "{}", None
        content = self._responses.pop(0)
        self.records.append(CallRecord(purpose, "fake-model", 100, 50, 0.005))
        return content, None
