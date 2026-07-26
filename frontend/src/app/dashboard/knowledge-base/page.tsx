"use client";

import { useEffect, useRef, useState } from "react";
import { knowledgeBases, KnowledgeBase, DocumentItem } from "@/lib/api";
import { Card } from "@/components/card";
import { Button } from "@/components/button";
import { Input } from "@/components/input";

const STATUS_STYLES: Record<string, string> = {
  ready: "text-emerald-400 bg-emerald-950/60 border-emerald-900",
  processing: "text-wire bg-wire/10 border-wire/30",
  pending: "text-ink-500 bg-base-800 border-base-600",
  failed: "text-red-400 bg-red-950/60 border-red-900",
};

export default function KnowledgeBasePage() {
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [newKbName, setNewKbName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const loadKbs = async () => {
    const list = await knowledgeBases.list();
    setKbs(list);
    if (!selected && list.length > 0) setSelected(list[0].id);
  };

  const loadDocs = async (kbId: string) => {
    const res = await knowledgeBases.listDocuments(kbId);
    setDocs(res.items);
  };

  useEffect(() => {
    loadKbs().catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!selected) return;
    loadDocs(selected).catch((e) => setError(e.message));

    // Poll while any document is still processing, so status updates without a manual refresh.
    if (pollRef.current) clearInterval(pollRef.current);
    pollRef.current = setInterval(() => {
      loadDocs(selected).catch(() => {});
    }, 3000);
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [selected]);

  const handleCreateKb = async () => {
    if (!newKbName.trim()) return;
    const kb = await knowledgeBases.create({ name: newKbName, description: "" });
    setNewKbName("");
    await loadKbs();
    setSelected(kb.id);
  };

  const handleUpload = async (files: FileList | null) => {
    if (!files || !selected) return;
    setUploading(true);
    setError("");
    try {
      for (const file of Array.from(files)) {
        await knowledgeBases.uploadDocument(selected, file);
      }
      await loadDocs(selected);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  };

  return (
    <div>
      <h1 className="font-display text-2xl text-ink-100">Knowledge base</h1>
      <p className="text-sm text-ink-500 mt-1">
        Upload documents. Each one is parsed, chunked, embedded, and made searchable automatically.
      </p>

      <div className="grid grid-cols-[220px_1fr] gap-6 mt-6">
        <Card className="p-3 h-fit">
          <div className="text-xs uppercase tracking-wider text-ink-500 px-2 mb-2">Knowledge bases</div>
          <div className="space-y-1">
            {kbs.map((kb) => (
              <button
                key={kb.id}
                onClick={() => setSelected(kb.id)}
                className={`w-full text-left px-2.5 py-2 rounded-md text-sm transition-colors ${
                  selected === kb.id ? "bg-wire/15 text-wire" : "text-ink-300 hover:bg-base-800"
                }`}
              >
                {kb.name}
                <span className="block text-[11px] text-ink-500 font-mono">
                  {kb.document_count} doc{kb.document_count !== 1 ? "s" : ""}
                </span>
              </button>
            ))}
          </div>
          <div className="mt-3 pt-3 border-t border-base-700 flex gap-1.5">
            <Input
              placeholder="New KB name"
              value={newKbName}
              onChange={(e) => setNewKbName(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleCreateKb()}
              className="text-xs"
            />
            <Button variant="secondary" onClick={handleCreateKb} className="px-2.5">
              +
            </Button>
          </div>
        </Card>

        <div>
          {error && (
            <Card className="p-3 mb-4 border-red-900 text-red-400 text-sm">{error}</Card>
          )}

          {selected ? (
            <>
              <Card className="p-6 border-dashed">
                <input
                  ref={fileInput}
                  type="file"
                  multiple
                  accept=".pdf,.docx,.txt,.md,.csv"
                  className="hidden"
                  onChange={(e) => handleUpload(e.target.files)}
                />
                <div className="text-center py-6">
                  <div className="text-sm text-ink-300">
                    Drop PDF, DOCX, TXT, Markdown, or CSV files, or
                  </div>
                  <Button
                    variant="secondary"
                    className="mt-3"
                    onClick={() => fileInput.current?.click()}
                    disabled={uploading}
                  >
                    {uploading ? "Uploading…" : "Browse files"}
                  </Button>
                </div>
              </Card>

              <Card className="mt-4">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs uppercase tracking-wider text-ink-500 border-b border-base-700">
                      <th className="px-4 py-3 font-normal">Document</th>
                      <th className="px-4 py-3 font-normal">Type</th>
                      <th className="px-4 py-3 font-normal">Chunks</th>
                      <th className="px-4 py-3 font-normal">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {docs.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="px-4 py-8 text-center text-ink-500">
                          No documents yet.
                        </td>
                      </tr>
                    ) : (
                      docs.map((d) => (
                        <tr key={d.id} className="border-b border-base-800 last:border-0">
                          <td className="px-4 py-3 text-ink-100">{d.title}</td>
                          <td className="px-4 py-3 font-mono text-xs text-ink-500 uppercase">
                            {d.file_type}
                          </td>
                          <td className="px-4 py-3 font-mono text-xs text-ink-300">{d.chunk_count}</td>
                          <td className="px-4 py-3">
                            <span
                              className={`inline-block px-2 py-0.5 rounded-full text-xs border ${STATUS_STYLES[d.status]}`}
                              title={d.error_message || undefined}
                            >
                              {d.status}
                            </span>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </Card>
            </>
          ) : (
            <Card className="p-8 text-center text-sm text-ink-500">
              Create a knowledge base to start uploading documents.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
