"""
API routes for document upload and retrieval.
"""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlmodel import Session, select
from typing import List
import hashlib
from app.db import get_session
from app.models import Document, Clause
from app.schemas import UploadResponse
from app.ingest.parser import parse_pdf
from app.ingest.chunker import build_tree
from app.ingest.embedder import embed_texts
from app.core.llm import LlmClient
from app.core.rate_limit import limiter
from fastapi import Request

router = APIRouter(prefix="/documents", tags=["documents"])

@router.post("/", response_model=UploadResponse)
@limiter.limit("5/minute")
async def upload_document(request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    data = await file.read()
    sha256 = hashlib.sha256(data).hexdigest()
    
    existing = session.query(Document).filter(Document.sha256 == sha256).first()
    if existing:
        return UploadResponse(document_id=existing.id, filename=existing.filename, message="Document already exists.")
        
    try:
        parsed_doc = parse_pdf(data)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))
        
    chunks = build_tree(parsed_doc.elements, doc_title=file.filename.replace(".pdf", ""))
    
    llm_client = LlmClient()
    texts_to_embed = [c.text for c in chunks]
    embeddings = embed_texts(llm_client, texts_to_embed)
    
    doc = Document(filename=file.filename, sha256=sha256, parser_used=parsed_doc.parser_used)
    session.add(doc)
    session.commit()
    session.refresh(doc)
    
    for chunk, emb in zip(chunks, embeddings):
        clause = Clause(
            document_id=doc.id,
            clause_number=chunk.clause_number,
            breadcrumb=chunk.breadcrumb,
            text=chunk.text,
            page_start=chunk.page_start,
            page_end=chunk.page_end,
            embedding=emb
        )
        session.add(clause)
        
    session.commit()
    return UploadResponse(document_id=doc.id, filename=doc.filename, message=f"Ingested {len(chunks)} clauses.")

@router.get("/")
def list_documents(session: Session = Depends(get_session)):
    docs = session.exec(select(Document).order_by(Document.created_at.desc())).all()
    return docs

@router.get("/{document_id}/clauses")
def get_document_clauses(document_id: int, session: Session = Depends(get_session)):
    clauses = session.exec(select(Clause).where(Clause.document_id == document_id).order_by(Clause.id)).all()
    if not clauses:
        raise HTTPException(status_code=404, detail="Document not found or has no clauses.")
    return clauses
