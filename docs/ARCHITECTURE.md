# Architecture

## Why hybrid retrieval instead of pure vector search

Dense embeddings are excellent at semantic similarity ("refund" ≈
"money back") but weak on exact terms — product codes, error messages,
proper nouns. Sparse keyword search is the opposite. Running both and
fusing the results with Reciprocal Rank Fusion (RRF) gets the benefit of
each without needing to calibrate two incomparable score scales against
each other. See `backend/app/rag/hybrid_retriever.py`.

RRF score for a chunk = `weight / (k + rank)` summed across whichever
signal(s) it appears in, where `k=60` is the standard smoothing constant
from the RRF literature. A chunk ranked #1 in both dense and sparse search
outranks a chunk ranked #1 in only one — which is the correct behavior:
agreement between two independent signals is real evidence.

## Why a separate reranking pass

Hybrid search is optimized for recall over a large corpus cheaply. A
cross-encoder reranker (`cross-encoder/ms-marco-MiniLM-L-6-v2`) jointly
scores each (query, candidate) pair, which is far more accurate but too
slow to run over an entire knowledge base. So: cast a wide net with hybrid
search (`top_k * 2` per signal), then spend the expensive model only on the
~16 candidates that survive fusion.

## Why citations are extracted, not asserted

The LLM is instructed to cite `[n]` inline. The backend then regex-scans
the actual output for which `[n]` markers appear and resolves *only those*
back to source chunks (`rag_service.py::_resolve_citations`). This means:

- An answer that doesn't cite anything returns an empty citation list,
  rather than the whole retrieved set (which would overstate how grounded
  the answer actually is).
- A citation the model didn't use never shows up, even though the model saw
  the passage.

This is a real (if imperfect) guard against a common RAG failure mode:
citing everything that was retrieved regardless of whether the model used it.

## Why every external dependency degrades instead of failing

- Reranker model unavailable (offline/air-gapped) → falls back to the
  RRF-fused order instead of a 500.
- Redis unavailable → rate limiter fails open instead of taking the API down
  over a non-critical dependency.
- Query rewrite LLM call fails → falls back to the raw user message instead
  of failing the whole turn.
- No relevant chunks retrieved → the assistant says it doesn't know, instead
  of the LLM being handed an empty context and asked to improvise.

This pattern shows up more than any single feature does, and is the actual
argument for calling this "production-shaped": a demo optimizes for the
happy path; a system meant to run unattended optimizes for what happens
when a dependency isn't there.

## Multi-tenancy model

Every row that matters is scoped by `org_id`. Knowledge bases belong to an
org; documents and chunks inherit `org_id` from their knowledge base at
write time (denormalized deliberately, so a hybrid search query never needs
to join up to `organizations` to enforce the tenant boundary — it's a single
indexed `WHERE org_id = :org_id` on the `chunks` table itself).

API keys are scoped to a single knowledge base, not an org, so a company
embedding the widget on a public marketing site can't accidentally expose
an internal knowledge base through the same key.

## Embedding/LLM provider abstraction

`EmbeddingService` and `LLMService` are the only two places that import a
provider SDK. Everything else — ingestion, retrieval, the RAG orchestrator —
calls those interfaces. Swapping `EMBEDDING_PROVIDER=local` to `openai`, or
`LLM_PROVIDER=openai` to `ollama`, is a config change. This is also why the
whole platform can run with zero external API keys: local embeddings
(sentence-transformers) + Ollama.
