"use client";

import { useEffect, useRef, useState } from "react";
import {
  apiKeys,
  createWidgetChat,
  knowledgeBases,
  streamMessage,
  KnowledgeBase,
  Citation,
} from "@/lib/api";
import { Card } from "@/components/card";
import { Button } from "@/components/button";
import { Input } from "@/components/input";
import { ChatMessage } from "@/components/chat-message";

interface DisplayMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  pending?: boolean;
}

export default function PlaygroundPage() {
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [selectedKb, setSelectedKb] = useState<string>("");
  const [sessionKey, setSessionKey] = useState<string>("");
  const [chatId, setChatId] = useState<string>("");
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    knowledgeBases
      .list()
      .then((list) => {
        setKbs(list);
        if (list.length > 0) setSelectedKb(list[0].id);
      })
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!selectedKb) return;
    setMessages([]);
    setChatId("");
    setStatus("Provisioning a temporary test session…");
    setError("");

    (async () => {
      try {
        const key = await apiKeys.create({
          kb_id: selectedKb,
          name: `Playground session ${new Date().toISOString()}`,
          allowed_origins: ["*"],
        });
        setSessionKey(key.key);
        const chat = await createWidgetChat(key.key, selectedKb, "playground-admin");
        setChatId(chat.id);
        setStatus("");
      } catch (e) {
        setError(e instanceof Error ? e.message : "Could not start a session");
        setStatus("");
      }
    })();
  }, [selectedKb]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    if (!input.trim() || !chatId || busy) return;
    const question = input;
    setInput("");
    setMessages((m) => [...m, { role: "user", content: question }, { role: "assistant", content: "", pending: true }]);
    setBusy(true);

    try {
      for await (const event of streamMessage(sessionKey, chatId, question)) {
        if (event.type === "token") {
          setMessages((m) => {
            const copy = [...m];
            const last = copy[copy.length - 1];
            copy[copy.length - 1] = { ...last, content: last.content + event.text, pending: false };
            return copy;
          });
        } else if (event.type === "done") {
          setMessages((m) => {
            const copy = [...m];
            copy[copy.length - 1] = {
              role: "assistant",
              content: event.full_text,
              citations: event.citations,
              pending: false,
            };
            return copy;
          });
        } else if (event.type === "error") {
          setError(event.message);
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "The assistant failed to respond");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl text-ink-100">Playground</h1>
          <p className="text-sm text-ink-500 mt-1">
            Test the exact pipeline your website visitors will use — hybrid retrieval, reranking, grounded
            generation, and citations.
          </p>
        </div>
        <select
          value={selectedKb}
          onChange={(e) => setSelectedKb(e.target.value)}
          className="rounded-md border border-base-600 bg-base-800 px-3 py-2 text-sm text-ink-100"
        >
          {kbs.map((kb) => (
            <option key={kb.id} value={kb.id}>
              {kb.name}
            </option>
          ))}
        </select>
      </div>

      <Card className="mt-6 flex-1 flex flex-col overflow-hidden">
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-5 space-y-3">
          {status && <div className="text-center text-xs text-ink-500 font-mono">{status}</div>}
          {error && <div className="text-center text-xs text-red-400 font-mono">{error}</div>}
          {messages.length === 0 && !status && (
            <div className="text-center text-sm text-ink-500 py-12">
              Ask a question about a document you&apos;ve uploaded to this knowledge base.
            </div>
          )}
          {messages.map((m, i) => (
            <ChatMessage key={i} role={m.role} content={m.content} citations={m.citations} pending={m.pending} />
          ))}
        </div>
        <div className="border-t border-base-700 p-3 flex gap-2">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Ask a question…"
            disabled={!chatId || busy}
          />
          <Button onClick={send} disabled={!chatId || busy}>
            Send
          </Button>
        </div>
      </Card>
    </div>
  );
}
