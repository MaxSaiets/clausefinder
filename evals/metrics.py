"""
Metrics calculation for evals.
"""
def clause_match(expected: str, cited: list[str]) -> bool:
    """Checks if expected clause number is in the cited list."""
    if not expected:
        return False
    # Simple match for now, can be expanded to handle normalizations
    return expected in cited

def recall_at_k(expected_clause: str, retrieved_clauses: list) -> bool:
    """Checks if expected clause is in retrieved list (top-k)."""
    if not expected_clause:
        return False
    retrieved_nums = [c.clause.clause_number for c in retrieved_clauses if c.clause.clause_number]
    return expected_clause in retrieved_nums
