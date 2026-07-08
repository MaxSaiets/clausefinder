"""
Tests for quote validation.
"""
from app.answer.quote_validator import validate_quote

def test_exact_quote():
    clause_text = "The quick brown fox jumps over the lazy dog."
    quote = "fox jumps over the lazy"
    assert validate_quote(quote, clause_text) is True

def test_typographic_quotes():
    clause_text = 'The term "Confidential Information" means...'
    quote = 'term “Confidential Information” means'
    assert validate_quote(quote, clause_text) is True

def test_whitespace_normalization():
    clause_text = "Line one.\nLine two."
    quote = "Line one. Line two."
    assert validate_quote(quote, clause_text) is True

def test_paraphrased_quote():
    clause_text = "The vendor shall deliver within 30 days."
    quote = "Vendor must deliver in 30 days."
    assert validate_quote(quote, clause_text) is False

def test_too_short_quote():
    clause_text = "The vendor shall deliver within 30 days."
    quote = "The vendor" # 10 chars
    assert validate_quote(quote, clause_text) is False
