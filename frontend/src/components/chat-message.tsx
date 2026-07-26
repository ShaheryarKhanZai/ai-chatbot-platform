"use client";

import ReactMarkdown from "react-markdown";
import { Citation } from "@/lib/api";

interface ChatMessageProps {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  pending?: boolean;
}

function renderWithCitations(content: string, citations: Citation[]) {
  const parts = content.split(/(\[\d+\])/g);
  return parts.map((part, i) => {
    const match = part.match(/^\[(\d+)\]$/);
    if (!match) return <span key={i}>{part}</span>;
    const idx = parseInt(match[1], 10);
    const citation = citations[idx - 1];
    if (!citation) return <span key={i}>{part}</span>;
    return (
      <span key={i} className="citation-chip" title={`${citation.document_title}: ${citation.snippet}`}>
        {idx}
      </span>
    );
  });
}

export function ChatMessage({ role, content, citations = [], pending }: ChatMessageProps) {
  const isUser = role === "user";
  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[80%] rounded-lg px-4 py-2.5 text-sm leading-relaxed ${
          isUser ? "bg-wire text-white" : "bg-base-800 text-ink-100 border border-base-700"
        }`}
      >
        {pending && content === "" ? (
          <span className="inline-flex gap-1 py-1">
            <span className="w-1.5 h-1.5 rounded-full bg-ink-500 animate-pulseDot" />
            <span className="w-1.5 h-1.5 rounded-full bg-ink-500 animate-pulseDot [animation-delay:0.15s]" />
            <span className="w-1.5 h-1.5 rounded-full bg-ink-500 animate-pulseDot [animation-delay:0.3s]" />
          </span>
        ) : isUser ? (
          content
        ) : (
          <div className="prose-chat">
            {citations.length > 0 ? (
              <div className="whitespace-pre-wrap">{renderWithCitations(content, citations)}</div>
            ) : (
              <ReactMarkdown>{content}</ReactMarkdown>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
