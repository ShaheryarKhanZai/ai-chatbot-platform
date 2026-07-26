# Chatbase-lite — AI Website Chatbot Platform

A production-shaped Retrieval-Augmented Generation (RAG) platform: upload your
docs, get an embeddable chat widget that answers questions **only from what
you gave it**, with inline citations back to the source.

This is a portfolio-scale build of a real product category (Chatbase, Intercom
Fin, Drift). It is not a toy demo with a hard-coded prompt — the retrieval,
reranking, and grounding pipeline is real and runs end to end. It is also
not a 40-feature SaaS clone; see [`docs/ROADMAP.md`](docs/ROADMAP.md) for an
honest list of what's deliberately out of scope for this build and why.

## What's actually here

| Layer | What it does |
|---|---|
| **Auth** | JWT-based, multi-tenant (org → users), admin/member roles |
| **Ingestion** | PDF / DOCX / TXT / Markdown / CSV → parse → token-aware chunk (with overlap) → embed → store |
| **Retrieval** | Hybrid search: pgvector cosine (dense) + Postgres full-text (sparse), fused with Reciprocal Rank Fusion |
| **Reranking** | Cross-encoder (`ms-marco-MiniLM-L-6-v2`) re-scores the fused candidates before they reach the LLM |
| **Generation** | Query rewriting (resolves pronouns/context from chat history) → grounded, streamed answer → citation extraction mapped back to source chunks |
| **Chat** | SSE streaming, markdown rendering, inline citation chips, thumbs up/down feedback, conversation history |
| **Admin dashboard** | Knowledge base + document management with live ingestion status, usage analytics, API key issuance |
| **Widget** | Framework-free custom element (`<website-chatbot>`), Shadow DOM isolated, one `<script>` tag to embed |
| **Ops** | Structured JSON logging with request IDs, Redis-backed rate limiting, health/readiness probes, Docker Compose |

## Architecture

```mermaid
flowchart LR
    subgraph Client
        W[Embedded Widget] 
        D[Admin Dashboard]
    end

    subgraph API["FastAPI Backend"]
        AUTH[Auth]
        ING[Ingestion Service]
        RAG[RAG Pipeline]
    end

    subgraph Data
        PG[(Postgres + pgvector)]
        RD[(Redis)]
    end

    LLM[LLM Provider<br/>OpenAI / Ollama]
    EMB[Embedding Provider<br/>local / OpenAI]

    D -- JWT --> AUTH
    W -- API key --> RAG
    D -- upload --> ING
    ING --> EMB
    ING --> PG
    RAG -- hybrid search --> PG
    RAG -- rerank + generate --> LLM
    API -- rate limit --> RD
```

### The RAG pipeline, per message

```mermaid
sequenceDiagram
    participant U as Visitor
    participant API as Chat API (SSE)
    participant R as Query Rewriter
    participant H as Hybrid Retriever
    participant X as Reranker
    participant L as LLM

    U->>API: "does it work with the older model?"
    API->>R: rewrite using chat history
    R-->>API: "Is [Product] compatible with the previous hardware generation?"
    API->>H: dense (pgvector) + sparse (full-text) search
    H-->>API: RRF-fused candidate chunks
    API->>X: cross-encoder rerank
    X-->>API: top-N passages
    API->>L: grounded prompt (cite [n])
    L-->>API: streamed tokens
    API-->>U: tokens + resolved citations
```

### Data model

```mermaid
erDiagram
    ORGANIZATION ||--o{ USER : has
    ORGANIZATION ||--o{ KNOWLEDGE_BASE : owns
    ORGANIZATION ||--o{ API_KEY : issues
    KNOWLEDGE_BASE ||--o{ DOCUMENT : contains
    DOCUMENT ||--o{ CHUNK : "splits into"
    CHUNK ||--o| CHUNK : "parent of"
    KNOWLEDGE_BASE ||--o{ CHAT : scopes
    CHAT ||--o{ MESSAGE : contains
    MESSAGE ||--o{ FEEDBACK : receives
```

## Quick start

```bash
git clone <this-repo>
cd ai-chatbot-platform
cp .env.example .env      # fill in OPENAI_API_KEY, or set LLM_PROVIDER=ollama
docker compose up --build
```

- Backend API + docs: http://localhost:8000/docs
- Admin dashboard: http://localhost:3000
- Widget demo page: open `widget/demo.html` directly in a browser

Seed a demo org with sample documents already ingested:

```bash
docker compose exec backend python -m scripts.seed_demo_data
# admin@acme-demo.test / demo-password-123
```

### Running without Docker (local dev)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# requires a local Postgres with pgvector and a local Redis — see docker-compose.yml
python -m app.db_init
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

### Running with zero API keys / zero cost

Set `EMBEDDING_PROVIDER=local` (default) and `LLM_PROVIDER=ollama` with a
running [Ollama](https://ollama.com) instance — the whole pipeline runs
without ever calling an external API.

## Testing

```bash
cd backend
pytest tests/ -v          # 16 tests: chunker, JWT/password security, RRF fusion logic

cd frontend
npx tsc --noEmit && npm run build   # typecheck + production build
```

## Project structure

```
backend/app/
  core/          config, db session, JWT/password hashing, structured logging, rate limiting
  models/        SQLAlchemy ORM (org, user, kb, document, chunk, chat, message, feedback, api_key)
  schemas/       Pydantic request/response models
  rag/           parsers, chunker, hybrid retriever, reranker, prompts
  services/      embedding service, LLM provider abstraction, RAG orchestrator, ingestion, auth
  api/v1/        REST routers
  tests/         pytest unit tests

frontend/src/
  app/           Next.js App Router pages (landing, auth, dashboard)
  components/    shared UI primitives
  lib/api.ts     typed API client + SSE stream parser

widget/          framework-free embeddable widget + standalone demo page
docs/            architecture notes and roadmap
```

## Design notes worth knowing about

- **RRF over score-blending**: dense cosine similarity and sparse `ts_rank`
  scores live on incomparable scales. Reciprocal Rank Fusion combines them by
  rank position instead of raw score — the standard approach in production
  hybrid search, and the reason `hybrid_retriever.py` has a pure, unit-tested
  `fuse_rrf()` function.
- **Everything degrades, nothing hard-crashes**: reranker model unavailable →
  fall back to hybrid order. Redis down → rate limiter fails open. No
  relevant chunks → the assistant says so instead of hallucinating. This is
  what "production-grade" means more than any individual feature does.
- **Citations are extracted, not asserted**: the LLM is prompted to cite
  `[n]` markers; the backend parses which markers actually appear in the
  output and resolves *only those* back to source chunks. An answer that
  cites nothing returns no citations, rather than a canned list.

## License

MIT — see [LICENSE](LICENSE).
