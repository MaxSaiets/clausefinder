"""
Embedding generator for clauses.
"""
from typing import List
from app.core.llm import LlmClient
import structlog

logger = structlog.get_logger(__name__)
BATCH_SIZE = 64

def embed_texts(llm_client: LlmClient, texts: List[str]) -> List[List[float]]:
    """
    Generate embeddings for a list of texts in batches to avoid API limits.
    Returns a list of embedding vectors.
    """
    if not texts:
        return []
        
    all_embeddings = []
    
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        logger.info("embedding_batch", start=i, end=i+len(batch), total=len(texts))
        
        try:
            batch_embeddings = llm_client.embed_texts(batch, purpose="embed_ingest")
            all_embeddings.extend(batch_embeddings)
        except Exception as e:
            logger.error("embedding_failed", error=str(e), start=i)
            raise
            
    return all_embeddings
