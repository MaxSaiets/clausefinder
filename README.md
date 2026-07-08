# ClauseFinder

ClauseFinder is a question-answering system for legal and compliance documents. Instead of paraphrasing, every answer is backed by a **verbatim quote** that is programmatically verified against the source contract text before being shown to the user — if a quote cannot be verified, the answer is rejected outright rather than shown with a caveat.

The problem this addresses: in a legal context, a fluent but fabricated answer (e.g. "the liability cap is typically $1M") is worse than no answer, because it looks authoritative. ClauseFinder's citation layer is a hard gate, not a suggestion — a Python substring check, not a prompt instruction the model can ignore.

## Badges

![Python](https://img.shields.io/badge/python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![pgvector](https://img.shields.io/badge/pgvector-enabled-4B8BBE)
![License](https://img.shields.io/badge/license-MIT-green)

## Features

- **Hierarchical, clause-aware chunking** — PDFs are parsed into a tree of clauses (e.g. "Section 7.2") with breadcrumbs, not fixed-size text windows, so retrieval and citations map to a document's actual legal structure.
- **Hybrid retrieval (full-text + vector + RRF)** — full-text search (PostgreSQL `tsvector`) captures exact terms, proper nouns, and clause numbers that embeddings miss; vector search (`pgvector`, cosine distance) captures paraphrase and synonymy that keyword search misses. Results from both are merged with Reciprocal Rank Fusion so a candidate has to rank reasonably well in *both* signals, not just one.
- **LLM reranking** — a second pass narrows the top-20 hybrid candidates down to the most relevant handful before an answer is drafted, reducing noise in the final context window.
- **Strict verbatim quote validation, fail-closed** — every cited quote is checked with a normalized substring match against the original clause text. If any citation in a response fails validation, the *entire response* is discarded and retried once with a stricter prompt; if it still fails, the system returns "not found" instead of guessing. Nothing partially-verified is ever shown to the user.
- **Audit trail** — every question, answer, citation, and underlying model call is logged (with token counts and cost) to PostgreSQL and exportable as CSV, so answers can be traced back to their source clause and the exact quote match.
- **Duplicate detection** — uploaded documents are hashed (SHA-256) so re-uploading the same file is detected instantly instead of re-ingested.

## Tech Stack

| Technology | Role |
|---|---|
| FastAPI | Async web framework, request handling, validation |
| PostgreSQL 16 | Primary datastore — documents, clauses, audit log |
| pgvector | Vector similarity search (cosine distance, HNSW-capable) |
| SQLModel | ORM + schema layer (SQLAlchemy + Pydantic in one class) |
| HTMX + Jinja2 | Server-rendered UI, no frontend build step |
| unstructured / pypdf | PDF parsing (structure-aware primary, plain-text fallback) |
| slowapi | Per-IP rate limiting |
| structlog | Structured JSON logging |
| uv | Dependency management |
| Docker Compose | Local orchestration (app + database) |

## Architecture

```
Upload (PDF) ──► Parse ──► Clause-tree chunking ──► Embed ──► PostgreSQL
                                                                (text + tsvector + embedding)

Question ──► Embed question
              │
              ├─► Full-text search (tsvector)   ─┐
              ├─► Vector search (pgvector)       ─┼─► Reciprocal Rank Fusion ─► top-N candidates
              │                                   ┘
              ├─► LLM rerank (top-N → top-5)
              ├─► Draft answer with citations
              ├─► Verbatim quote validation (Python substring match)
              │     ├─ pass ──► return answer
              │     └─ fail ──► retry once with stricter prompt ──► still fails ──► "not found"
              └─► Write audit entry (question, answer, citations, cost, latency)
```

## Getting Started

**Requirements:** Docker Desktop, an OpenAI-compatible API key (used for embeddings and chat completions).

```bash
# 1. Configure environment
cp .env.example .env
# edit .env and set OPENAI_API_KEY

# 2. Start services
docker compose up -d --build

# 3. Generate demo contracts and ingest them
docker compose exec app python scripts/generate_demo_pdfs.py
docker compose exec app python scripts/seed.py

# 4. Open the app
# http://localhost:8000
```

Useful commands:

```bash
docker compose logs -f app                           # tail application logs
docker compose exec app python evals/run_evals.py     # run the evaluation suite
curl http://localhost:8000/audit/export -o audit.csv  # export audit log
docker compose down -v                                 # stop and wipe all data
```

## Evaluation Results

The evaluation suite runs against `evals/golden_set.jsonl`, which currently contains **30 test cases**: 22 answerable questions covering the substantive clauses of both demo documents, plus 8 explicitly unanswerable questions used to check that the system correctly returns "not found" rather than guessing.

**Not measured in this environment.** Producing real numbers requires a valid `OPENAI_API_KEY` and a running, seeded Postgres + pgvector instance, neither of which is available here — the table below intentionally shows no fabricated results.

| Metric | Result |
|---|---|
| Clause citation accuracy | not measured — requires `OPENAI_API_KEY` |
| Quote validity (verbatim) | not measured — requires `OPENAI_API_KEY` |
| Negative rejection rate | not measured — requires `OPENAI_API_KEY` |
| Retrieval recall@20 | not measured — requires `OPENAI_API_KEY` |

To populate this table, run `docker compose exec app python evals/run_evals.py` against a live key and seeded database; it prints a markdown table with measured `num/denom (pct%)` values that can replace the placeholders above.

A note on sample size: even with a completed run, n=30 is small for a legal-domain benchmark. A single wrong answer shifts any per-metric accuracy by roughly 3–14 percentage points, and the 95% confidence interval on a measured proportion at this sample size is approximately ±15–18 points. Results at this scale should be read as directional signal, not a certified accuracy guarantee — meaningful confidence would require growing the golden set toward 50–100 cases, ideally with a second reviewer checking the expected answers.

## Project Structure

```
clausefinder/
├── app/
│   ├── main.py              # FastAPI app factory, startup/shutdown
│   ├── config.py            # Settings (reads .env)
│   ├── db.py                # Engine, session management
│   ├── models.py            # SQLModel tables: Document, Clause, AuditEntry, ...
│   ├── schemas.py            # API request/response schemas
│   ├── api/                 # HTTP routes (UI, documents, query, audit)
│   ├── ingest/               # PDF parsing, clause chunking, embedding
│   ├── retrieval/            # Full-text search, vector search, RRF, reranking
│   ├── answer/                # Answer drafting, quote validation, orchestration
│   ├── audit/                 # Audit log read/write
│   ├── core/                  # LLM client, rate limiting, logging config
│   └── templates/             # Jinja2 + HTMX templates
├── alembic/                  # Database migrations
├── scripts/                  # Demo document generation, seeding
├── evals/                    # Golden set, metrics, evaluation runner
├── tests/                    # Unit and integration tests
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml
```

## Limitations

- **No OCR** — scanned PDFs (image-only text) are not parsed; the fallback parser returns empty text for them.
- **No authentication** — uploaded documents and query results are accessible to anyone with access to the deployment URL.
- **No vector index by default** — tables are created without an explicit HNSW index, which is fine at small scale but should be added before production use with larger corpora.
- **Single-tenant** — all documents share one pool; there is no per-user or per-organization isolation.
- **Small evaluation set** — 30 golden-set cases give directional signal, not a statistically robust accuracy guarantee (see Evaluation Results).

## License

MIT — see [LICENSE](LICENSE).
