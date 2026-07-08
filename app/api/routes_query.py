from fastapi import APIRouter, Depends, Request
from sqlmodel import Session
from typing import List
from app.db import get_session
from app.schemas import QueryRequest, QueryResponse
from app.answer.orchestrator import generate_answer
from app.core.rate_limit import limiter
from pydantic import BaseModel

router = APIRouter(prefix="/query", tags=["query"])

class BatchQueryRequest(BaseModel):
    questions: List[str]
    document_id: int
    strict: bool = True

@router.post("/", response_model=QueryResponse)
@limiter.limit("10/minute")
async def query_documents(request: Request, body: QueryRequest, session: Session = Depends(get_session)):
    return generate_answer(session, body.question, body.document_id, body.strict)

@router.post("/batch", response_model=List[QueryResponse])
@limiter.limit("5/minute")
async def batch_query_documents(request: Request, body: BatchQueryRequest, session: Session = Depends(get_session)):
    results = []
    for q in body.questions:
        resp = generate_answer(session, q, body.document_id, body.strict)
        results.append(resp)
    return results
