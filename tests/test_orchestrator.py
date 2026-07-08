"""
Tests for orchestrator and strict-quote loop.
"""
import pytest
from app.models import Document, Clause, AuditEntry
from app.answer.orchestrator import generate_answer
from tests.conftest import FakeLlm
import json

def test_orchestrator_valid_quote(session, monkeypatch):
    # Setup test DB data
    doc = Document(filename="test.pdf", sha256="123", parser_used="test")
    session.add(doc)
    session.commit()
    
    clause = Clause(
        document_id=doc.id,
        clause_number="1.1",
        breadcrumb="Doc > 1.1",
        text="The vendor shall deliver in 30 days.",
        page_start=1,
        page_end=1,
        embedding=[0.1]*1536,
        tsv="vendor deliver 30 days" # Mock TSV
    )
    session.add(clause)
    session.commit()
    
    # Mock LLM Client in orchestrator
    # Reranker asks for JSON: {"top": [clause.id]}
    # Answer asks for JSON: {"found": true, "answer": "...", "citations": [...]}
    rerank_response = json.dumps({"top": [clause.id]})
    answer_response = json.dumps({
        "found": True,
        "answer": "Delivery is 30 days.",
        "citations": [{"clause_id": clause.id, "quote": "shall deliver in 30 days"}] # >= 15 chars, exact match
    })
    
    mock_llm = FakeLlm([rerank_response, answer_response])
    
    import app.answer.orchestrator
    monkeypatch.setattr(app.answer.orchestrator, "LlmClient", lambda: mock_llm)
    
    # Needs monkeypatching retrieval or it will use vector search which needs pgvector
    # Since we use SQLite in tests, vector search will crash. We must mock retrieve().
    from app.retrieval.retriever import RetrievedClause
    def mock_retrieve(*args, **kwargs):
        return [RetrievedClause(clause, 1, 1, 1.0)]
        
    monkeypatch.setattr(app.answer.orchestrator, "retrieve", mock_retrieve)
    
    resp = generate_answer(session, "When to deliver?", strict=True)
    
    assert resp.status == "answered"
    assert len(resp.citations) == 1
    assert resp.citations[0].quote == "shall deliver in 30 days"
    
    # Check audit log
    audit = session.query(AuditEntry).first()
    assert audit is not None
    assert audit.status == "answered"
    assert audit.total_cost_usd > 0
