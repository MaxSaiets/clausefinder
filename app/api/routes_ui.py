"""
API routes for the HTMX UI.
"""
from fastapi import APIRouter, Request, Depends, Form, File, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from app.db import get_session
from app.models import Document
from app.answer.orchestrator import generate_answer
from app.schemas import QueryRequest
from app.api.routes_documents import upload_document

router = APIRouter(tags=["ui"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
async def index(request: Request, session: Session = Depends(get_session)):
    docs = session.exec(select(Document).order_by(Document.created_at.desc())).all()
    return templates.TemplateResponse("index.html", {"request": request, "documents": docs})

@router.post("/ui/upload", response_class=HTMLResponse)
async def ui_upload(request: Request, file: UploadFile = File(...), session: Session = Depends(get_session)):
    try:
        result = await upload_document(request, file, session)
        return HTMLResponse(
            content=f'<div class="card" style="border-left:4px solid #28a745;"><strong>✅ {result.message}</strong><br/><small>Document ID: {result.document_id}</small></div>'
        )
    except Exception as e:
        return HTMLResponse(
            content=f'<div class="card" style="border-left:4px solid #dc3545;"><strong>❌ Upload failed:</strong> {str(e)}</div>'
        )

from typing import Optional

@router.post("/ui/query", response_class=HTMLResponse)
async def ui_query(request: Request, question: str = Form(...), document_id: Optional[str] = Form(None), session: Session = Depends(get_session)):
    doc_id_val = int(document_id) if document_id and document_id.isdigit() else None
    response = generate_answer(session, question, doc_id_val, strict=True)
    
    if response.status == "answered":
        return templates.TemplateResponse("partials/answer.html", {"request": request, "response": response})
    else:
        return templates.TemplateResponse("partials/not_found.html", {"request": request, "response": response})
