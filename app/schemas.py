"""
Pydantic schemas for API requests and responses.
"""
from pydantic import BaseModel, Field
from typing import List, Optional

class Citation(BaseModel):
    clause_id: int
    clause_number: Optional[str]
    breadcrumb: str
    quote: str
    page: int

class QueryRequest(BaseModel):
    question: str
    document_id: Optional[int] = None
    strict: bool = True

class QueryResponse(BaseModel):
    answer: Optional[str] = None
    citations: List[Citation] = []
    status: str = Field(..., description="'answered' or 'not_found'")
    cost_usd: float

class UploadResponse(BaseModel):
    document_id: int
    filename: str
    message: str
