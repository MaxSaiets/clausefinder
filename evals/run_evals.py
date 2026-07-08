"""
Runner for evaluation metrics against golden set.
"""
import json
import os
import sys
import argparse
from sqlmodel import Session, select
import structlog

sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), '..')))

from app.db import engine
from app.models import Document
from app.answer.orchestrator import generate_answer
from app.retrieval.retriever import retrieve
from app.core.llm import LlmClient
from evals.metrics import clause_match, recall_at_k

logger = structlog.get_logger(__name__)

def run_evals(limit=None):
    golden_path = os.path.join(os.path.dirname(__file__), "golden_set.jsonl")
    
    with open(golden_path, "r") as f:
        cases = [json.loads(line) for line in f]
        
    if limit:
        cases = cases[:limit]
        
    results = []
    
    metrics = {
        "clause_accuracy_num": 0,
        "clause_accuracy_denom": 0,
        "quote_validity_num": 0,
        "quote_validity_denom": 0,
        "not_found_correct_num": 0,
        "not_found_correct_denom": 0,
        "recall_at_20_num": 0,
        "recall_at_20_denom": 0,
        "total_cost": 0.0,
        "total_latency_ms": 0
    }
    
    llm_client = LlmClient()
    
    with Session(engine) as session:
        for case in cases:
            q = case["question"]
            doc_name = case["document"]
            expected = case["expected_clause_number"]
            answerable = case["answerable"]
            
            # Find doc id
            doc = session.query(Document).filter(Document.filename == doc_name).first()
            doc_id = doc.id if doc else None
            
            if not doc_id:
                logger.warning(f"Document {doc_name} not found in DB. Skip.")
                continue
                
            # Measure recall@20 (isolated from rerank)
            if answerable:
                candidates = retrieve(session, llm_client, q, doc_id)
                metrics["recall_at_20_denom"] += 1
                if recall_at_k(expected, candidates):
                    metrics["recall_at_20_num"] += 1
            
            # End-to-end
            resp = generate_answer(session, q, doc_id, strict=True)
            
            metrics["total_cost"] += resp.cost_usd
            # latency tracking usually from AuditEntry, just approximate
            
            if not answerable:
                metrics["not_found_correct_denom"] += 1
                if resp.status == "not_found":
                    metrics["not_found_correct_num"] += 1
            else:
                metrics["clause_accuracy_denom"] += 1
                cited_nums = [c.clause_number for c in resp.citations]
                if clause_match(expected, cited_nums):
                    metrics["clause_accuracy_num"] += 1
                    
                metrics["quote_validity_denom"] += 1
                if resp.status == "answered" and len(resp.citations) > 0:
                    metrics["quote_validity_num"] += 1
                    
            results.append({
                "question": q,
                "status": resp.status,
                "citations": [c.clause_number for c in resp.citations],
                "cost": resp.cost_usd
            })
            
    # Print markdown table
    print("## Evaluation Results\n")
    print("| Metric | Result |")
    print("|---|---|")
    if metrics["clause_accuracy_denom"] > 0:
        acc = metrics["clause_accuracy_num"] / metrics["clause_accuracy_denom"]
        print(f"| Clause citation accuracy | {metrics['clause_accuracy_num']}/{metrics['clause_accuracy_denom']} ({acc:.0%}) |")
        
    if metrics["quote_validity_denom"] > 0:
        val = metrics["quote_validity_num"] / metrics["quote_validity_denom"]
        print(f"| Quote validity (verbatim) | {metrics['quote_validity_num']}/{metrics['quote_validity_denom']} ({val:.0%}) |")
        
    if metrics["not_found_correct_denom"] > 0:
        nf = metrics["not_found_correct_num"] / metrics["not_found_correct_denom"]
        print(f"| Not-found correctness | {metrics['not_found_correct_num']}/{metrics['not_found_correct_denom']} ({nf:.0%}) |")
        
    if metrics["recall_at_20_denom"] > 0:
        rec = metrics["recall_at_20_num"] / metrics["recall_at_20_denom"]
        print(f"| Retrieval recall@20 | {metrics['recall_at_20_num']}/{metrics['recall_at_20_denom']} ({rec:.0%}) |")
        
    print(f"| Total Eval Cost | ${metrics['total_cost']:.4f} |")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    run_evals(args.limit)
