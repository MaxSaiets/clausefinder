"""
Seed script to ingest demo PDFs.
"""
import os
import sys
import hashlib
from sqlmodel import Session

sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), '..')))

from app.db import engine, init_db
from app.models import Document, Clause, SQLModel
from app.ingest.parser import parse_pdf
from app.ingest.chunker import build_tree
from app.ingest.embedder import embed_texts
from app.core.llm import LlmClient
import structlog

logger = structlog.get_logger(__name__)

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def seed_db():
    init_db()
    # Ensure all tables exist (idempotent: safe to re-run)
    SQLModel.metadata.create_all(engine)
    
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data", "demo")
    files_to_ingest = ["MSA_AcmeCorp_v3.pdf", "NDA_Mutual_2026.pdf"]
    
    llm_client = LlmClient()
    
    with Session(engine) as session:
        for filename in files_to_ingest:
            filepath = os.path.join(data_dir, filename)
            if not os.path.exists(filepath):
                logger.error(f"Demo file not found: {filepath}. Run generate_demo_pdfs.py first.")
                continue
                
            with open(filepath, "rb") as f:
                data = f.read()
                
            file_hash = sha256_bytes(data)
            existing = session.query(Document).filter(Document.sha256 == file_hash).first()
            if existing:
                logger.info(f"Document {filename} already ingested.")
                continue
                
            logger.info(f"Parsing {filename}...")
            parsed_doc = parse_pdf(data)
            
            logger.info(f"Chunking {filename}...")
            chunks = build_tree(parsed_doc.elements, doc_title=filename.replace(".pdf", ""))
            
            logger.info(f"Embedding {filename} ({len(chunks)} chunks)...")
            texts_to_embed = [c.text for c in chunks]
            embeddings = embed_texts(llm_client, texts_to_embed)
            
            # Save to DB
            doc = Document(filename=filename, sha256=file_hash, parser_used=parsed_doc.parser_used)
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
            logger.info(f"Finished ingesting {filename}")
            
    total_cost = sum(r.cost_usd for r in llm_client.records)
    logger.info("Seed completed", total_cost_usd=round(total_cost, 4))

if __name__ == "__main__":
    seed_db()
