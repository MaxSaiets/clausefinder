"""
Tests for FastAPI routes.
"""
from app.models import AuditEntry

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_query_rate_limit(client):
    # Depending on how slowapi tracks in-memory for testing, this might need 11 requests
    # to hit the 10/minute limit.
    for _ in range(11):
        resp = client.post("/query/", json={"question": "Test", "strict": True})
        if resp.status_code == 429:
            break
    
    assert resp.status_code == 429

def test_audit_endpoints(client, session):
    # Seed an audit entry
    entry = AuditEntry(question="Q", answer="A", status="answered", latency_ms=100, total_cost_usd=0.01)
    session.add(entry)
    session.commit()
    
    # List
    response = client.get("/audit/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["question"] == "Q"
    
    # Detail
    response = client.get(f"/audit/{entry.id}")
    assert response.status_code == 200
    assert response.json()["id"] == entry.id
