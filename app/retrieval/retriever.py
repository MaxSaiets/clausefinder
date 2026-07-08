"""
Unified retrieval pipeline combining FTS and Vector search with RRF.
"""
from typing import List, Optional
from sqlmodel import Session
from app.models import Clause
from app.retrieval.fulltext import fts_search
from app.retrieval.vector import vector_search
from app.retrieval.rrf import rrf_fuse
from app.core.llm import LlmClient
from app.config import settings
import structlog

logger = structlog.get_logger(__name__)

class RetrievedClause:
    def __init__(self, clause: Clause, fts_rank: Optional[int], vec_rank: Optional[int], rrf_score: float):
        self.clause = clause
        self.fts_rank = fts_rank
        self.vec_rank = vec_rank
        self.rrf_score = rrf_score

def retrieve(session: Session, llm_client: LlmClient, query: str, document_id: Optional[int] = None) -> List[RetrievedClause]:
    """
    Execute full-text search and vector search, then fuse using RRF.
    Returns top-20 clauses.
    """
    logger.info("retrieval_start", query=query, doc_id=document_id)
    
    # 1. Full-text search
    fts_results = fts_search(session, query, document_id, limit=settings.topn_candidates)
    fts_clause_ids = [c.id for c, _ in fts_results]
    
    # 2. Vector search
    # Get embedding for the query
    query_embeddings = llm_client.embed_texts([query], purpose="embed_query")
    if query_embeddings:
        query_embedding = query_embeddings[0]
        vec_results = vector_search(session, query_embedding, document_id, limit=settings.topn_candidates)
    else:
        logger.warning("vector_search_skipped", reason="embedding generation failed")
        vec_results = []
        
    vec_clause_ids = [c.id for c, _ in vec_results]
    
    # 3. RRF Fusion
    rankings = []
    if fts_clause_ids:
        rankings.append(fts_clause_ids)
    if vec_clause_ids:
        rankings.append(vec_clause_ids)
        
    if not rankings:
        return []
        
    fused_scores = rrf_fuse(rankings, k=settings.rrf_k)
    
    # Build result list mapping back to Clause objects
    # We need a map of all fetched clauses
    clause_map = {}
    for c, _ in fts_results:
        clause_map[c.id] = c
    for c, _ in vec_results:
        clause_map[c.id] = c
        
    fts_rank_map = {cid: idx+1 for idx, cid in enumerate(fts_clause_ids)}
    vec_rank_map = {cid: idx+1 for idx, cid in enumerate(vec_clause_ids)}
    
    top_candidates = fused_scores[:settings.topn_candidates]
    
    retrieved = []
    for c_id, score in top_candidates:
        c = clause_map.get(c_id)
        if c:
            retrieved.append(RetrievedClause(
                clause=c,
                fts_rank=fts_rank_map.get(c_id),
                vec_rank=vec_rank_map.get(c_id),
                rrf_score=score
            ))
            
    logger.info("retrieval_complete", candidates_found=len(retrieved))
    return retrieved
