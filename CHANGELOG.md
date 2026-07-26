# Changelog

All notable changes to this project are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [1.0.0] — Initial release

### Added
- JWT auth with multi-tenant org/user model
- Document ingestion pipeline (PDF/DOCX/TXT/MD/CSV → chunk → embed → pgvector)
- Hybrid retrieval (dense + sparse) fused with Reciprocal Rank Fusion
- Cross-encoder reranking
- Streaming grounded generation with citation extraction
- Admin dashboard: knowledge base management, analytics, API key issuance
- Framework-free embeddable widget
- Docker Compose deployment, CI pipeline, seed script

See [docs/ROADMAP.md](docs/ROADMAP.md) for what's intentionally out of scope.
