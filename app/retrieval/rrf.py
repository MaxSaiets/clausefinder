"""
Reciprocal Rank Fusion (RRF) algorithm.
"""
from typing import List, Tuple, Dict

def rrf_fuse(rankings: List[List[int]], k: int = 60) -> List[Tuple[int, float]]:
    """
    Fuses multiple ranked lists using Reciprocal Rank Fusion.
    
    Args:
        rankings: A list of ranked lists of item IDs. Each inner list is ordered from most to least relevant.
        k: The RRF constant (default 60).
        
    Returns:
        A list of tuples (item_id, fused_score) sorted by fused_score in descending order.
    """
    scores: Dict[int, float] = {}
    
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            if item_id not in scores:
                scores[item_id] = 0.0
            scores[item_id] += 1.0 / (k + rank)
            
    # Sort by score descending
    sorted_fused = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    
    return sorted_fused
