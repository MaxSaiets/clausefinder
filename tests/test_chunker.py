"""
Tests for chunker and hierarchical building.
"""
from app.ingest.parser import ParsedElement
from app.ingest.chunker import build_tree

def test_build_tree_hierarchy():
    elements = [
        ParsedElement(kind="Title", text="7. Liability", page=1),
        ParsedElement(kind="NarrativeText", text="7.1 Intro text", page=1),
        ParsedElement(kind="NarrativeText", text="7.2 Cap. In no event shall...", page=1)
    ]
    
    chunks = build_tree(elements, doc_title="Doc")
    
    assert len(chunks) == 3
    assert chunks[0].clause_number == "7"
    assert chunks[1].clause_number == "7.1"
    assert chunks[2].clause_number == "7.2"
    
    assert chunks[2].breadcrumb == "Doc > 7. Liability > 7.2 Cap. In no event shall..."

def test_build_tree_table_attachment():
    elements = [
        ParsedElement(kind="NarrativeText", text="3.5 SLA Table below:", page=1),
        ParsedElement(kind="Table", text="| Severity | SLA |", page=1)
    ]
    
    chunks = build_tree(elements)
    assert len(chunks) == 1
    assert chunks[0].clause_number == "3.5"
    assert "| Severity | SLA |" in chunks[0].text
    
def test_false_positive_clause():
    elements = [
        ParsedElement(kind="NarrativeText", text="This is effective as of 3.14.2025.", page=1)
    ]
    chunks = build_tree(elements)
    assert len(chunks) == 1
    # Should not pick up 3.14.2025 as a clause number
    assert chunks[0].clause_number is None
