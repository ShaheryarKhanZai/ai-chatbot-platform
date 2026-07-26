"use client";

import { useEffect, useState } from "react";
import { apiKeys, knowledgeBases, KnowledgeBase, API_URL } from "@/lib/api";
import { Card } from "@/components/card";
import { Button } from "@/components/button";
import { Input } from "@/components/input";

interface KeyRow {
  id: string;
  name: string;
  key_prefix: string;
  kb_id: string;
  is_active: boolean;
}

export default function ApiKeysPage() {
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [keys, setKeys] = useState<KeyRow[]>([]);
  const [selectedKb, setSelectedKb] = useState("");
  const [keyName, setKeyName] = useState("Website widget");
  const [newRawKey, setNewRawKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const refresh = async () => {
    const [kbList, keyList] = await Promise.all([knowledgeBases.list(), apiKeys.list()]);
    setKbs(kbList);
    setKeys(keyList);
    if (!selectedKb && kbList.length > 0) setSelectedKb(kbList[0].id);
  };

  useEffect(() => {
    refresh();
  }, []);

  const handleCreate = async () => {
    if (!selectedKb) return;
    const key = await apiKeys.create({ kb_id: selectedKb, name: keyName, allowed_origins: [] });
    setNewRawKey(key.key);
    await refresh();
  };

  const handleRevoke = async (id: string) => {
    await apiKeys.revoke(id);
    await refresh();
  };

  const embedSnippet = newRawKey
    ? `<script src="${typeof window !== "undefined" ? window.location.origin : ""}/widget.js" async></script>
<website-chatbot
  api-key="${newRawKey}"
  api-url="${API_URL}"
  kb-id="${selectedKb}">
</website-chatbot>`
    : "";

  return (
    <div>
      <h1 className="font-display text-2xl text-ink-100">API keys &amp; embed</h1>
      <p className="text-sm text-ink-500 mt-1">
        Each key is scoped to one knowledge base. Drop the embed snippet into any site to go live.
      </p>

      <Card className="mt-6 p-5">
        <div className="text-xs uppercase tracking-wider text-ink-500 mb-3">Create a new key</div>
        <div className="flex gap-2 items-end flex-wrap">
          <div className="flex-1 min-w-[160px]">
            <label className="text-xs text-ink-500 block mb-1">Knowledge base</label>
            <select
              value={selectedKb}
              onChange={(e) => setSelectedKb(e.target.value)}
              className="w-full rounded-md border border-base-600 bg-base-800 px-3 py-2 text-sm text-ink-100"
            >
              {kbs.map((kb) => (
                <option key={kb.id} value={kb.id}>
                  {kb.name}
                </option>
              ))}
            </select>
          </div>
          <div className="flex-1 min-w-[160px]">
            <label className="text-xs text-ink-500 block mb-1">Key name</label>
            <Input value={keyName} onChange={(e) => setKeyName(e.target.value)} />
          </div>
          <Button onClick={handleCreate} disabled={!selectedKb}>
            Generate key
          </Button>
        </div>

        {newRawKey && (
          <div className="mt-5 rounded-md border border-signal/30 bg-signal/10 p-4">
            <div className="text-xs text-signal font-medium mb-2">
              Copy this now — it won&apos;t be shown again.
            </div>
            <code className="block text-xs font-mono text-ink-100 break-all bg-base-950 rounded p-2 mb-3">
              {newRawKey}
            </code>
            <div className="text-xs text-ink-500 mb-2">Embed on your website:</div>
            <pre className="text-xs font-mono text-ink-300 bg-base-950 rounded p-3 overflow-x-auto whitespace-pre-wrap">
              {embedSnippet}
            </pre>
            <Button
              variant="secondary"
              className="mt-2"
              onClick={() => {
                navigator.clipboard.writeText(embedSnippet);
                setCopied(true);
                setTimeout(() => setCopied(false), 1500);
              }}
            >
              {copied ? "Copied ✓" : "Copy snippet"}
            </Button>
          </div>
        )}
      </Card>

      <Card className="mt-4">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-ink-500 border-b border-base-700">
              <th className="px-4 py-3 font-normal">Name</th>
              <th className="px-4 py-3 font-normal">Prefix</th>
              <th className="px-4 py-3 font-normal">Status</th>
              <th className="px-4 py-3 font-normal"></th>
            </tr>
          </thead>
          <tbody>
            {keys.length === 0 ? (
              <tr>
                <td colSpan={4} className="px-4 py-8 text-center text-ink-500">
                  No keys yet.
                </td>
              </tr>
            ) : (
              keys.map((k) => (
                <tr key={k.id} className="border-b border-base-800 last:border-0">
                  <td className="px-4 py-3 text-ink-100">{k.name}</td>
                  <td className="px-4 py-3 font-mono text-xs text-ink-500">{k.key_prefix}…</td>
                  <td className="px-4 py-3">
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full border ${
                        k.is_active
                          ? "text-emerald-400 bg-emerald-950/60 border-emerald-900"
                          : "text-ink-500 bg-base-800 border-base-600"
                      }`}
                    >
                      {k.is_active ? "active" : "revoked"}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    {k.is_active && (
                      <Button variant="danger" onClick={() => handleRevoke(k.id)} className="text-xs px-2 py-1">
                        Revoke
                      </Button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
