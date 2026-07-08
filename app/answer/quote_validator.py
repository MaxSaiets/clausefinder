"""
Quote validation logic to ensure strict verbatim quoting.
"""
import re

def normalize(text: str) -> str:
    """
    Normalizes text for substring comparison.
    - Replaces multiple spaces/newlines with a single space.
    - Normalizes typographic quotes to standard ASCII quotes.
    - Normalizes en/em dashes to standard hyphen.
    - Lowercases.
    """
    if not text:
        return ""
        
    t = text.lower()
    
    # Replace whitespace sequences with a single space
    t = re.sub(r'\s+', ' ', t)
    
    # Normalize quotes
    t = t.replace('“', '"').replace('”', '"')
    t = t.replace('‘', "'").replace('’', "'")
    
    # Normalize dashes
    t = t.replace('–', '-').replace('—', '-')
    
    return t.strip()

def validate_quote(quote: str, clause_text: str) -> bool:
    """
    Validates that a quote is an exact substring of the clause_text (after normalization).
    Also requires the quote to be at least 15 characters long to prevent trivial matches.
    """
    if not quote or not clause_text:
        return False
        
    norm_quote = normalize(quote)
    norm_text = normalize(clause_text)
    
    if len(norm_quote) < 15:
        return False
        
    return norm_quote in norm_text
