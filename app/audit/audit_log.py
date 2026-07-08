"""
Audit logging for compliance tracking.
"""
from typing import List, Tuple
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload
from app.models import AuditEntry, AuditCitation, LlmCall
import structlog

logger = structlog.get_logger(__name__)

def write_audit(session: Session, entry: AuditEntry, citations: List[AuditCitation], llm_calls: List[LlmCall]):
    """
    Writes the audit log (entry, citations, llm_calls) in a single transaction.
    Failures here are caught so they don't break the user experience.
    """
    try:
        session.add(entry)
        session.flush() # get entry.id
        
        for c in citations:
            c.audit_id = entry.id
            session.add(c)
            
        for call in llm_calls:
            call.audit_id = entry.id
            session.add(call)
            
        session.commit()
    except Exception as e:
        session.rollback()
        logger.error("audit_write_failed", error=str(e))

def list_audit(session: Session, limit: int = 50, offset: int = 0) -> List[AuditEntry]:
    """Returns a paginated list of audit entries sorted by newest first."""
    stmt = select(AuditEntry).order_by(AuditEntry.created_at.desc()).offset(offset).limit(limit)
    return session.exec(stmt).all()

def get_audit_detail(session: Session, audit_id: int) -> AuditEntry:
    """Returns detailed audit entry including citations and LLM calls."""
    stmt = select(AuditEntry).where(AuditEntry.id == audit_id).options(
        selectinload(AuditEntry.citations),
        selectinload(AuditEntry.llm_calls)
    )
    return session.exec(stmt).first()
