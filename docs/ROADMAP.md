# Roadmap & scope notes

The original brief for this project listed roughly 40 features across auth,
RAG, a web crawler, an admin dashboard, multi-tenant billing, voice I/O, OCR,
Slack/WhatsApp/Discord integration, A/B testing, and Kubernetes manifests.
Building all of that for real, without placeholders, is a multi-month effort
for a team — not something that belongs in one repository pretending to be
"done." This document is the honest map of what's real, what's simplified,
and what's genuinely not here.

## Built and real (not stubbed)

- JWT auth, multi-tenant org/user model, role-based access
- Document upload (PDF/DOCX/TXT/MD/CSV) → parse → chunk → embed → pgvector
- Hybrid retrieval (dense + sparse) with real Reciprocal Rank Fusion
- Cross-encoder reranking
- Streaming, grounded generation with citation extraction
- Conversation history + rolling summary field (short/long-term memory)
- Feedback capture (thumbs up/down)
- Admin dashboard with live analytics (not mock numbers)
- API key issuance/revocation scoped to a knowledge base
- Embeddable widget, framework-free, Shadow DOM isolated
- Redis-backed rate limiting, structured logging with request IDs, health/readiness probes
- Docker Compose for the full stack
- Unit tests that actually run and pass (chunker, security, RRF fusion)
- CI (GitHub Actions): backend tests, frontend typecheck + build, Docker image builds

## Deliberately simplified — documented tradeoffs, not oversights

| Area | What's here | What production would add |
|---|---|---|
| **Background jobs** | FastAPI `BackgroundTasks` for document ingestion | Celery + a broker, for retries, horizontal scaling, and job visibility. The ingestion function is already side-effect-isolated and idempotent per document, so this is a drop-in swap, not a rewrite. |
| **Migrations** | `Base.metadata.create_all()` on boot, idempotent | Alembic versioned migrations, for zero-downtime schema changes and rollback safety |
| **Reindexing** | `reindex_document()` exists but isn't wired to a scheduler | Cron/Celery-beat triggered recrawl and reindex on a schedule |
| **Rate limiting** | Fixed-window counter in Redis | Sliding-window or token-bucket, for smoother throttling under bursty traffic |
| **Long-term memory** | A `summary` field on each chat, ready for a summarization job to populate | Automatic periodic summarization + retrieval over past conversations per visitor |

## Not built

These were in the original brief and are not in this repository. Each is a
real subsystem in its own right, not a config flag:

- **Website crawler** (crawl a URL, dedupe, strip nav/footer, chunk). The
  ingestion pipeline downstream of "clean text in" is identical to document
  upload — `SourceType.WEBSITE` already exists in the schema for this reason
  — but the crawler itself (fetch, dedupe, boilerplate stripping) isn't built.
- **Kubernetes manifests**
- **Multi-provider billing / usage quotas / cost tracking**
- **Voice input/output, OCR for scanned PDFs, image understanding**
- **Multilingual-specific tuning** (the pipeline works in any language the
  embedding/LLM models support, but there's no language detection, routing,
  or multilingual eval)
- **Prompt playground / A/B testing for prompts**
- **Human handoff, Slack/Discord/WhatsApp/email integrations, webhooks**
- **End-to-end browser tests** (Playwright/Cypress). Backend unit tests and a
  frontend production build are covered; there's no automated click-through
  test of the full user journey.

## If you're evaluating this as a portfolio piece

The parts worth actually reading closely: `backend/app/rag/hybrid_retriever.py`
(RRF fusion, unit tested), `backend/app/services/rag_service.py` (the full
pipeline orchestration with graceful degradation at every stage), and
`backend/app/rag/chunker.py` (recursive token-aware splitting with an offline
fallback tokenizer — found and fixed during testing, not designed in from the
start, which is a more honest signal than if it had never come up).
