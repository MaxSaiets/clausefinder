import csv
from io import StringIO
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select
from app.db import get_session
from app.audit.audit_log import list_audit, get_audit_detail
from app.models import AuditEntry

router = APIRouter(prefix="/audit", tags=["audit"])

@router.get("/")
def get_audit_list(limit: int = 50, offset: int = 0, session: Session = Depends(get_session)):
    entries = list_audit(session, limit, offset)
    return entries

@router.get("/export")
def export_audit_csv(session: Session = Depends(get_session)):
    entries = session.exec(select(AuditEntry).order_by(AuditEntry.created_at.desc())).all()
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Question", "Status", "Latency_ms", "Total_Cost_USD", "Created_At"])
    
    for e in entries:
        writer.writerow([e.id, e.question, e.status, e.latency_ms, e.total_cost_usd, e.created_at])
        
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=audit_export.csv"}
    )

@router.get("/{audit_id}")
def get_audit(audit_id: int, session: Session = Depends(get_session)):
    entry = get_audit_detail(session, audit_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Audit entry not found")
    return entry
