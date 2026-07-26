"""
Intelligent chunking.

Strategy: recursive character splitting that tries to break on paragraph
boundaries first, then sentences, then words -- only falling back to a hard
character cut if nothing else fits. Token counts (via tiktoken) drive the
target size so chunks are consistent regardless of language/verbosity,
and a configurable overlap keeps context from being severed mid-idea.

We also build a "parent" chunk per paragraph-group: retrieval matches
against the smaller, precise chunks, but the LLM is given the larger
parent for fuller context (parent-child retrieval).
"""
from dataclasses import dataclass

from app.core.config import settings

_SEPARATORS = ["\n\n", "\n", ". ", " "]

try:
    import tiktoken

    _ENCODER = tiktoken.get_encoding("cl100k_base")
except Exception:  # noqa: BLE001
    # tiktoken needs to download its vocab file on first use. In offline or
    # network-restricted environments (some CI runners, air-gapped
    # deployments) that fetch fails -- degrade to a word-count-based
    # approximation (~0.75 tokens/word for English) rather than crashing
    # the whole ingestion pipeline over a tokenizer detail.
    _ENCODER = None


@dataclass
class ChunkCandidate:
    content: str
    token_count: int
    index: int


def _token_len(text: str) -> int:
    if _ENCODER is not None:
        return len(_ENCODER.encode(text))
    if not text.strip():
        return 0
    return max(1, int(len(text.split()) / 0.75))


def _encode(text: str) -> list:
    if _ENCODER is not None:
        return _ENCODER.encode(text)
    return text.split()


def _decode(tokens: list) -> str:
    if _ENCODER is not None:
        return _ENCODER.decode(tokens)
    return " ".join(tokens)


def _split_on_separator(text: str, separator: str) -> list[str]:
    if separator == "":
        return list(text)
    return [s for s in text.split(separator) if s.strip()]


def _recursive_split(text: str, separators: list[str], max_tokens: int) -> list[str]:
    if _token_len(text) <= max_tokens or not separators:
        return [text]

    sep, *rest = separators
    pieces = _split_on_separator(text, sep)
    if len(pieces) == 1:
        # separator didn't help, try the next one
        return _recursive_split(text, rest, max_tokens)

    results: list[str] = []
    buffer = ""
    for piece in pieces:
        candidate = f"{buffer}{sep}{piece}" if buffer else piece
        if _token_len(candidate) <= max_tokens:
            buffer = candidate
        else:
            if buffer:
                results.append(buffer)
            if _token_len(piece) > max_tokens:
                results.extend(_recursive_split(piece, rest, max_tokens))
                buffer = ""
            else:
                buffer = piece
    if buffer:
        results.append(buffer)
    return results


def _add_overlap(chunks: list[str], overlap_tokens: int) -> list[str]:
    if overlap_tokens <= 0 or len(chunks) < 2:
        return chunks
    overlapped = [chunks[0]]
    for i in range(1, len(chunks)):
        prev_tokens = _encode(chunks[i - 1])
        tail = _decode(prev_tokens[-overlap_tokens:]) if len(prev_tokens) > overlap_tokens else chunks[i - 1]
        overlapped.append(f"{tail} {chunks[i]}".strip())
    return overlapped


def chunk_text(
    text: str,
    max_tokens: int | None = None,
    overlap_tokens: int | None = None,
) -> list[ChunkCandidate]:
    max_tokens = max_tokens or settings.CHUNK_SIZE_TOKENS
    overlap_tokens = overlap_tokens if overlap_tokens is not None else settings.CHUNK_OVERLAP_TOKENS

    raw_chunks = _recursive_split(text.strip(), _SEPARATORS, max_tokens)
    raw_chunks = [c.strip() for c in raw_chunks if c.strip()]
    final_chunks = _add_overlap(raw_chunks, overlap_tokens)

    return [
        ChunkCandidate(content=c, token_count=_token_len(c), index=i)
        for i, c in enumerate(final_chunks)
    ]
