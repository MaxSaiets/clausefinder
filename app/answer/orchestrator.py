"""
Main orchestrator for answering legal questions with strict quotes.
"""
import time
import json
import structlog
from typing import List, Optional
from sqlmodel import Session
from app.schemas import QueryResponse, Citation
from app.models import AuditEntry, AuditCitation, LlmCall, Clause
from app.core.llm import LlmClient
from app.retrieval.retriever import retrieve
from app.retrieval.reranker import LlmReranker
from app.answer.prompts import SYSTEM_ANSWER, RETRY_STRICTER
from app.answer.quote_validator import validate_quote
from app.audit.audit_log import write_audit

logger = structlog.get_logger(__name__)

def generate_answer(session: Session, question: str, document_id: Optional[int] = None, strict: bool = True) -> QueryResponse:
    start_time = time.time()
    llm_client = LlmClient()
    
    # 1. Retrieve & Rerank
    candidates = retrieve(session, llm_client, question, document_id)
    reranker = LlmReranker(llm_client)
    top_ids = reranker.rerank(question, candidates)
    
    # Get actual Clause objects for the top IDs
    top_clauses = []
    for c in candidates:
        if c.clause.id in top_ids:
            top_clauses.append(c.clause)
            
    # Build context string
    context_text = ""
    clause_map = {}
    for c in top_clauses:
        clause_map[c.id] = c
        context_text += f"--- Clause ID {c.id} ---\n{c.text}\n\n"

    status = "not_found"
    answer_text = None
    final_citations = []
    
    if not top_clauses:
        logger.info("no_clauses_retrieved")
    else:
        # 2. First Attempt
        messages = [
            {"role": "system", "content": SYSTEM_ANSWER},
            {"role": "user", "content": f"Context clauses:\n{context_text}\n\nQuestion: {question}"}
        ]
        
        try:
            content, _ = llm_client.chat(messages, purpose="answer_attempt_1", response_format={"type": "json_object"})
            parsed = json.loads(content)
            
            is_valid, parsed_answer, valid_citations = _validate_and_extract(parsed, clause_map, strict)
            
            if is_valid:
                status = "answered"
                answer_text = parsed_answer
                final_citations = valid_citations
            else:
                # 3. Retry with stricter prompt
                logger.warning("strict_quote_failed_retrying")
                messages.append({"role": "assistant", "content": content})
                messages.append({"role": "user", "content": RETRY_STRICTER})
                
                content_retry, _ = llm_client.chat(messages, purpose="answer_retry_1", response_format={"type": "json_object"})
                parsed_retry = json.loads(content_retry)
                
                is_valid_retry, parsed_answer_retry, valid_citations_retry = _validate_and_extract(parsed_retry, clause_map, strict)
                
                if is_valid_retry:
                    status = "answered"
                    answer_text = parsed_answer_retry
                    final_citations = valid_citations_retry
                else:
                    logger.warning("strict_quote_failed_after_retry")
                    
        except Exception as e:
            logger.error("llm_answer_failed", error=str(e))
    
    latency_ms = int((time.time() - start_time) * 1000)
    total_cost = sum(r.cost_usd for r in llm_client.records)
    
    # 4. Write Audit Log
    audit_entry = AuditEntry(
        question=question,
        answer=answer_text,
        status=status,
        latency_ms=latency_ms,
        total_cost_usd=total_cost
    )
    
    audit_citations = []
    for c in final_citations:
        # We have the exact clause_id on the Citation object now
        audit_citations.append(AuditCitation(
            clause_id=c.clause_id,
            quote=c.quote
        ))
        
    db_llm_calls = [
        LlmCall(
            purpose=r.purpose, 
            model=r.model, 
            tokens_in=r.tokens_in, 
            tokens_out=r.tokens_out, 
            cost_usd=r.cost_usd
        ) for r in llm_client.records
    ]
    
    write_audit(session, audit_entry, audit_citations, db_llm_calls)
    
    return QueryResponse(
        answer=answer_text,
        citations=final_citations,
        status=status,
        cost_usd=total_cost
    )

def _validate_and_extract(parsed: dict, clause_map: dict, strict: bool) -> tuple[bool, Optional[str], List[Citation]]:
    """Returns (is_valid, answer_text, list_of_citations)"""
    found = parsed.get("found", False)
    if not found:
        return True, None, [] # Valid "not found" response
        
    answer = parsed.get("answer", "")
    citations_data = parsed.get("citations", [])
    
    if strict and not citations_data:
        return False, None, [] # Answered but provided no citations
        
    valid_citations = []
    for c_data in citations_data:
        c_id = c_data.get("clause_id")
        quote = c_data.get("quote", "")
        
        clause = clause_map.get(c_id)
        if not clause:
            if strict: return False, None, []
            continue
            
        if strict and not validate_quote(quote, clause.text):
            return False, None, []
            
        cit = Citation(
            clause_id=c_id,
            clause_number=clause.clause_number,
            breadcrumb=clause.breadcrumb,
            quote=quote,
            page=clause.page_start
        )
        valid_citations.append(cit)
        
    return True, answer, valid_citations
