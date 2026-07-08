"""
Hierarchical chunking of parsed PDF elements.
"""
from dataclasses import dataclass
from typing import List, Optional
import tiktoken
from app.ingest.parser import ParsedElement
from app.ingest.clause_patterns import extract_clause_number

@dataclass
class ClauseChunk:
    clause_number: Optional[str]
    breadcrumb: str
    text: str
    page_start: int
    page_end: int

# Use the tokenizer for the default embed model (text-embedding-3-small uses cl100k_base)
TOKENIZER = tiktoken.get_encoding("cl100k_base")
MAX_TOKENS = 1200

def build_tree(elements: List[ParsedElement], doc_title: str = "Document") -> List[ClauseChunk]:
    """
    Builds a hierarchical tree from a flat list of parsed elements and returns leaf chunks.
    """
    chunks = []
    
    # State tracking
    current_text_blocks = []
    current_clause_num = None
    current_breadcrumb_path = [doc_title]
    current_depth = 0
    start_page = 1
    end_page = 1
    
    def flush_current_chunk():
        if not current_text_blocks:
            return
            
        full_text = "\n\n".join(current_text_blocks)
        breadcrumb = " > ".join(current_breadcrumb_path)
        
        # Check token limit and split if necessary
        tokens = TOKENIZER.encode(full_text)
        if len(tokens) > MAX_TOKENS:
            split_chunks = split_long_clause(
                full_text, 
                current_clause_num, 
                breadcrumb, 
                start_page, 
                end_page,
                tokens
            )
            chunks.extend(split_chunks)
        else:
            chunks.append(ClauseChunk(
                clause_number=current_clause_num,
                breadcrumb=breadcrumb,
                text=full_text,
                page_start=start_page,
                page_end=end_page
            ))
            
        current_text_blocks.clear()

    for el in elements:
        # If it's a table, we always append it to the current chunk
        if el.kind == "Table":
            current_text_blocks.append(el.text)
            end_page = max(end_page, el.page)
            continue
            
        # Try to extract a new clause number
        clause_info = extract_clause_number(el.text)
        
        # If it's a Title or we found a new clause number, we might start a new chunk
        if el.kind == "Title" or clause_info:
            flush_current_chunk()
            
            start_page = el.page
            end_page = el.page
            current_text_blocks.append(el.text)
            
            if clause_info:
                current_clause_num, depth = clause_info
                
                # Update breadcrumb path based on depth
                # Ensure path length matches the depth
                if depth > len(current_breadcrumb_path) - 1:
                    current_breadcrumb_path.append(el.text[:50] + ("..." if len(el.text) > 50 else ""))
                else:
                    current_breadcrumb_path = current_breadcrumb_path[:depth]
                    current_breadcrumb_path.append(el.text[:50] + ("..." if len(el.text) > 50 else ""))
            else:
                # Title without a clause number (like Preamble)
                current_clause_num = None
                current_breadcrumb_path = [doc_title, el.text[:50]]
        else:
            # Just continuation of the current chunk
            if not current_text_blocks:
                # First element didn't match a clause
                start_page = el.page
                current_clause_num = None
                current_breadcrumb_path = [doc_title, "Preamble"]
                
            current_text_blocks.append(el.text)
            end_page = max(end_page, el.page)

    flush_current_chunk()
    return chunks

def split_long_clause(text: str, clause_num: Optional[str], breadcrumb: str, p_start: int, p_end: int, tokens: List[int]) -> List[ClauseChunk]:
    """Splits a long clause into smaller chunks under the same clause_number."""
    chunks = []
    
    # Simple split by paragraphs first
    paragraphs = text.split("\n\n")
    
    current_part_text = ""
    part_num = 1
    
    for p in paragraphs:
        if not current_part_text:
            current_part_text = p
            continue
            
        test_text = current_part_text + "\n\n" + p
        if len(TOKENIZER.encode(test_text)) > MAX_TOKENS:
            # Flush current
            chunks.append(ClauseChunk(
                clause_number=clause_num,
                breadcrumb=f"{breadcrumb} (part {part_num})",
                text=current_part_text,
                page_start=p_start,
                page_end=p_end
            ))
            current_part_text = p
            part_num += 1
        else:
            current_part_text = test_text
            
    if current_part_text:
        chunks.append(ClauseChunk(
            clause_number=clause_num,
            breadcrumb=f"{breadcrumb} (part {part_num})" if part_num > 1 else breadcrumb,
            text=current_part_text,
            page_start=p_start,
            page_end=p_end
        ))
        
    return chunks
