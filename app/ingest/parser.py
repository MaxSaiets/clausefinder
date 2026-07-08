"""
PDF Parser for ClauseFinder.
Attempts to use unstructured first, falls back to pypdf.
"""
from dataclasses import dataclass
from typing import List, Literal
import io
import logging

try:
    from unstructured.partition.pdf import partition_pdf
    from unstructured.documents.elements import Title, NarrativeText, Table, ListItem
    UNSTRUCTURED_AVAILABLE = True
except ImportError:
    UNSTRUCTURED_AVAILABLE = False

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

@dataclass
class ParsedElement:
    kind: Literal["Title", "NarrativeText", "Table", "ListItem"]
    text: str
    page: int

@dataclass
class ParsedDoc:
    elements: List[ParsedElement]
    parser_used: Literal["unstructured", "pypdf"]

class PdfParseError(Exception):
    def __init__(self, reason: str, message: str = ""):
        self.reason = reason
        super().__init__(f"PDF Parse Error: {reason}. {message}")

def parse_pdf(data: bytes) -> ParsedDoc:
    """Main entry point to parse a PDF from bytes."""
    if not data:
        raise PdfParseError(reason="empty", message="Provided PDF data is empty")
        
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise PdfParseError(reason="encrypted", message="PDF is encrypted and cannot be parsed")
    except PdfReadError as e:
        raise PdfParseError(reason="invalid", message=str(e))
        
    if UNSTRUCTURED_AVAILABLE:
        try:
            elements = _parse_unstructured(data)
            if len(elements) >= 5:
                return ParsedDoc(elements=elements, parser_used="unstructured")
            else:
                logger.warning("Unstructured returned fewer than 5 elements. Falling back to pypdf.")
        except Exception as e:
            logger.warning(f"Unstructured parsing failed: {e}. Falling back to pypdf.")
    
    # Fallback
    elements = _parse_pypdf_fallback(data)
    if not elements:
        raise PdfParseError(reason="empty_text", message="No text could be extracted. Possibly a scanned document requiring OCR.")
        
    return ParsedDoc(elements=elements, parser_used="pypdf")

def _parse_unstructured(data: bytes) -> List[ParsedElement]:
    """Parse using unstructured."""
    elements = partition_pdf(file=io.BytesIO(data), strategy="fast")
    parsed_elements = []
    
    for el in elements:
        text = el.text.strip()
        if not text:
            continue
            
        kind = "NarrativeText"
        if isinstance(el, Title):
            kind = "Title"
        elif isinstance(el, Table):
            kind = "Table"
        elif isinstance(el, ListItem):
            kind = "ListItem"
            
        page = 1
        if hasattr(el, 'metadata') and el.metadata and el.metadata.page_number:
            page = el.metadata.page_number
            
        parsed_elements.append(ParsedElement(kind=kind, text=text, page=page))
        
    return parsed_elements

def _parse_pypdf_fallback(data: bytes) -> List[ParsedElement]:
    """Parse using pypdf."""
    reader = PdfReader(io.BytesIO(data))
    parsed_elements = []
    
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            text = text.strip()
            if text:
                # In fallback, we just treat each page as one big NarrativeText block
                parsed_elements.append(ParsedElement(
                    kind="NarrativeText",
                    text=text,
                    page=i + 1
                ))
                
    return parsed_elements
