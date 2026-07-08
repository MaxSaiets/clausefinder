"""
Tests for Reciprocal Rank Fusion.
"""
from app.retrieval.rrf import rrf_fuse

def test_rrf_identical_rankings():
    list1 = [1, 2, 3]
    list2 = [1, 2, 3]
    
    result = rrf_fuse([list1, list2], k=60)
    
    # Order should be preserved
    assert len(result) == 3
    assert result[0][0] == 1
    assert result[1][0] == 2
    assert result[2][0] == 3
    
    # Score for item 1 should be 2 * (1 / 61)
    expected_score = 2.0 / 61.0
    assert abs(result[0][1] - expected_score) < 1e-6

def test_rrf_document_in_only_one_list():
    list1 = [1, 2]
    list2 = [3, 4]
    
    result = rrf_fuse([list1, list2], k=60)
    
    assert len(result) == 4
    # 1 is rank 1 in list 1, 3 is rank 1 in list 2
    # They should have the same score
    scores = {item_id: score for item_id, score in result}
    assert abs(scores[1] - scores[3]) < 1e-6
    assert abs(scores[2] - scores[4]) < 1e-6
    assert scores[1] > scores[2]

def test_rrf_varying_k():
    list1 = [1, 2, 3]
    list2 = [3, 2, 1]
    
    # With a large k, the rank penalty is smaller, but multiple occurrences boost the score.
    # 2 is rank 2 in both.
    # 1 is rank 1 and 3.
    # 3 is rank 3 and 1.
    result_k60 = rrf_fuse([list1, list2], k=60)
    scores = {item_id: score for item_id, score in result_k60}
    
    score_2 = 2.0 / 62.0  # 1/(60+2) + 1/(60+2)
    score_1 = (1.0 / 61.0) + (1.0 / 63.0)
    
    assert abs(scores[2] - score_2) < 1e-6
    assert abs(scores[1] - score_1) < 1e-6
