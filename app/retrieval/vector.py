"""
Vector similarity search using pgvector.
"""
from typing import List, Optional, Tuple
from sqlmodel import Session, select
from sqlalchemy import text
from app.models import Clause

def vector_search(session: Session, query_embedding: List[float], document_id: Optional[int] = None, limit: int = 20) -> List[Tuple[Clause, float]]:
    """
    Perform vector cosine similarity search on clauses.
    Note: pgvector <=> operator returns cosine distance.
    Cosine similarity = 1 - cosine distance.
    """
    sql = """
        SELECT id, 1 - (embedding <=> :emb) AS similarity
        FROM clauses
    """
    params = {"emb": str(query_embedding)}
    
    if document_id is not None:
        sql += " WHERE document_id = :doc_id"
        params["doc_id"] = document_id
        
    sql += " ORDER BY embedding <=> :emb LIMIT :limit"
    params["limit"] = limit
    
    rows = session.exec(text(sql), params=params).all()
    
    clause_ids = [row[0] for row in rows]
    if not clause_ids:
        return []
        
    clauses = session.exec(select(Clause).where(Clause.id.in_(clause_ids))).all()
    clause_map = {c.id: c for c in clauses}
    
    results = []
    for row in rows:
        c_id, sim = row[0], row[1]
        c = clause_map.get(c_id)
        if c:
            results.append((c, float(sim)))
            
    return results
