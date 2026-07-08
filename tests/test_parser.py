"""
Tests for PDF parser.
"""
import pytest
from app.ingest.parser import parse_pdf, PdfParseError

def test_parse_empty_bytes():
    with pytest.raises(PdfParseError) as exc:
        parse_pdf(b"")
    assert "encrypted or invalid" in str(exc.value)

def test_parse_pypdf_fallback_on_unstructured_failure(monkeypatch):
    # Mock unstructured to fail
    def mock_partition(*args, **kwargs):
        raise ValueError("Mock failure")
        
    import unstructured.partition.pdf
    monkeypatch.setattr(unstructured.partition.pdf, "partition_pdf", mock_partition)
    
    # Needs a valid small PDF bytes to test pypdf fallback.
    # We will just mock pypdf too to avoid needing a real PDF file here.
    import pypdf
    class MockPdfReader:
        def __init__(self, stream):
            self.pages = [type('Page', (), {'extract_text': lambda self: 'Fallback text'})()]
            
    monkeypatch.setattr(pypdf, "PdfReader", MockPdfReader)
    
    doc = parse_pdf(b"%PDF-1.4\n%EOF")
    assert doc.parser_used == "pypdf"
    assert len(doc.elements) == 1
    assert doc.elements[0].text == "Fallback text"
