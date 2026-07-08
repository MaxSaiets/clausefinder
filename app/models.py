"""
Database models for ClauseFinder using SQLModel.
"""
from typing import Optional, List
from datetime import datetime
from sqlmodel import SQLModel, Field, Relationship, Column, Computed, String
from sqlalchemy import func
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import TSVECTOR

class Document(SQLModel, table=True):
    """Represents an uploaded document."""
    __tablename__ = "documents"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    filename: str
    sha256: str = Field(index=True)
    parser_used: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    clauses: List["Clause"] = Relationship(back_populates="document", cascade_delete=True)

class Clause(SQLModel, table=True):
    """Represents a single parsed clause or chunk from a document."""
    __tablename__ = "clauses"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    document_id: int = Field(foreign_key="documents.id", index=True)
    clause_number: Optional[str] = Field(default=None, index=True)
    breadcrumb: str
    text: str
    page_start: int
    page_end: int
    
    # 1536 is the dimension for text-embedding-3-small
    embedding: Optional[List[float]] = Field(default=None, sa_column=Column(Vector(1536)))
    
    # Generated full-text search column
    tsv: Optional[str] = Field(
        default=None,
        sa_column=Column(
            TSVECTOR,
            Computed("to_tsvector('english', text)", persisted=True)
        )
    )
    
    document: Document = Relationship(back_populates="clauses")

class AuditEntry(SQLModel, table=True):
    """Immutable audit log for each query."""
    __tablename__ = "audit_entries"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    question: str
    answer: Optional[str] = None
    status: str # "answered" or "not_found"
    latency_ms: int
    total_cost_usd: float
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    citations: List["AuditCitation"] = Relationship(back_populates="audit_entry", cascade_delete=True)
    llm_calls: List["LlmCall"] = Relationship(back_populates="audit_entry", cascade_delete=True)

class AuditCitation(SQLModel, table=True):
    """Specific verbatim quote cited in an answer."""
    __tablename__ = "audit_citations"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    audit_id: int = Field(foreign_key="audit_entries.id", index=True)
    clause_id: int = Field(foreign_key="clauses.id")
    quote: str
    
    audit_entry: AuditEntry = Relationship(back_populates="citations")

class LlmCall(SQLModel, table=True):
    """Cost and token tracking per individual LLM call within a query."""
    __tablename__ = "llm_calls"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    audit_id: int = Field(foreign_key="audit_entries.id", index=True)
    purpose: str # "embed", "rerank", "answer"
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    
    audit_entry: AuditEntry = Relationship(back_populates="llm_calls")
