"""
Full-text search using PostgreSQL tsvector and GIN indexes.
"""
from typing import List, Optional, Tuple
from sqlmodel import Session, select
from sqlalchemy import text
from app.models import Clause
from app.ingest.clause_patterns import extract_clause_number

def fts_search(session: Session, query: str, document_id: Optional[int] = None, limit: int = 20) -> List[Tuple[Clause, float]]:
    """
    Perform full-text search on clauses.
    If the query contains a specific clause number, prioritizes returning that exact clause.
    """
    results = []
    
    # 1. Exact clause number fast-path
    clause_info = extract_clause_number(query)
    if clause_info:
        clause_num, _ = clause_info
        
        stmt = select(Clause).where(Clause.clause_number == clause_num)
        if document_id is not None:
            stmt = stmt.where(Clause.document_id == document_id)
            
        exact_matches = session.exec(stmt).all()
        # Give exact matches a highly artificial rank
        for match in exact_matches:
            results.append((match, 100.0))
            
        # We might already have our limit
        if len(results) >= limit:
            return results[:limit]
            
    # 2. Standard full-text search
    sql = """
        SELECT id, ts_rank_cd(tsv, websearch_to_tsquery('english', :q)) AS rank
        FROM clauses
        WHERE tsv @@ websearch_to_tsquery('english', :q)
    """
    params = {"q": query}
    
    if document_id is not None:
        sql += " AND document_id = :doc_id"
        params["doc_id"] = document_id
        
    sql += " ORDER BY rank DESC LIMIT :limit"
    params["limit"] = limit
    
    rows = session.exec(text(sql), params=params).all()
    
    # Fetch Clause objects
    clause_ids = [row[0] for row in rows]
    if not clause_ids:
        return results
        
    clauses = session.exec(select(Clause).where(Clause.id.in_(clause_ids))).all()
    clause_map = {c.id: c for c in clauses}
    
    # Merge and preserve rank order
    for row in rows:
        c_id, rank = row[0], row[1]
        c = clause_map.get(c_id)
        if c:
            # Avoid duplicates from exact match path
            if not any(r[0].id == c.id for r in results):
                results.append((c, float(rank)))
                
    # Re-sort just in case exact matches were added first
    results.sort(key=lambda x: x[1], reverse=True)
    return results[:limit]
