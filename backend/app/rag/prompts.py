"""
Prompt templates. Kept as plain functions (not a templating engine) so
they're easy to read, diff, and unit test.
"""

QUERY_REWRITE_SYSTEM = (
    "You rewrite a user's latest chat message into a single, self-contained "
    "search query for a document retrieval system. Resolve pronouns and "
    "implicit references using the conversation history. Output ONLY the "
    "rewritten query text, nothing else. If the message is already "
    "self-contained, return it unchanged."
)


def build_query_rewrite_prompt(history: list[dict], latest_message: str) -> str:
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:])
    return (
        f"Conversation so far:\n{convo}\n\n"
        f"Latest user message: {latest_message}\n\n"
        f"Rewritten standalone search query:"
    )


ANSWER_SYSTEM = (
    "You are a helpful customer support assistant embedded on a company's "
    "website. Answer the user's question using ONLY the numbered context "
    "passages provided below -- do not use outside knowledge and do not "
    "guess. Every factual sentence in your answer must be traceable to a "
    "passage. Cite passages inline using [n] where n is the passage number. "
    "If the passages do not contain enough information to answer, say so "
    "plainly and suggest the user contact support -- do not fabricate an "
    "answer. Keep answers concise and use markdown formatting where it "
    "helps readability (lists, bold key terms)."
)


def build_answer_prompt(question: str, passages: list[str]) -> str:
    numbered = "\n\n".join(f"[{i + 1}] {p}" for i, p in enumerate(passages))
    return (
        f"Context passages:\n{numbered}\n\n"
        f"User question: {question}\n\n"
        f"Answer (cite passages as [n]):"
    )


SUMMARY_SYSTEM = (
    "Summarize the following conversation in 2-3 sentences, capturing the "
    "user's goal and any decisions or facts established so far. This "
    "summary will be used as long-term memory for future turns, so keep it "
    "factual and dense."
)


def build_summary_prompt(history: list[dict]) -> str:
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history)
    return f"Conversation:\n{convo}\n\nSummary:"
