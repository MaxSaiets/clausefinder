"""
Regex patterns and normalization for clause numbering.
"""
import re
from typing import Optional, Tuple

# Matches common clause numbering formats:
# "7.", "7.2", "7.2.1"
# "Article IV", "ARTICLE 4"
# "Section 3(a)", "Section 3.1"
# "§ 12"
# "(a)", "(i)" (often subsections)

# We want to match at the BEGINNING of a string.
CLAUSE_RE = re.compile(
    r"^(?:"
    r"(?:Article\s+|Section\s+|§\s*)?(?P<num>\d+(?:\.\d+)*)\.?\s|"      # 7., 7.2.1, Section 3
    r"(?:Article\s+|Section\s+)(?P<roman>[IVXLCDM]+)\.?\s|"              # Article IV
    r"(?:Section\s+)?(?P<num_paren>\d+\([a-z]\))\.?\s|"                  # Section 3(a)
    r"§\s*(?P<symbol>\d+)\.?\s"                                        # § 12
    r")",
    re.IGNORECASE
)

# For nested lists like (a), (b), (i), (ii)
LIST_ITEM_RE = re.compile(r"^\((?P<letter>[a-z]+|[ivx]+)\)\s", re.IGNORECASE)

def normalize_clause_number(match: re.Match) -> Tuple[str, int]:
    """
    Normalizes a matched clause number and determines its hierarchy level.
    Returns (normalized_string, depth_level).
    Level 1: Article IV, 1.
    Level 2: 1.1, Section 3(a) (if nested)
    Level 3: 1.1.1
    """
    if match.group("roman"):
        return match.group("roman").upper(), 1
        
    if match.group("num"):
        num = match.group("num")
        depth = len(num.split("."))
        return num, depth
        
    if match.group("num_paren"):
        # e.g., 3(a) -> depth 2 conceptually
        return match.group("num_paren"), 2
        
    if match.group("symbol"):
        return match.group("symbol"), 1

    return "", 1

def extract_clause_number(text: str) -> Optional[Tuple[str, int]]:
    """Extracts and normalizes the clause number from the beginning of text."""
    text = text.lstrip()
    match = CLAUSE_RE.match(text)
    if match:
        return normalize_clause_number(match)
    return None
