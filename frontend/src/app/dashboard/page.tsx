"use client";

import { useEffect, useState } from "react";
import { analytics, Overview } from "@/lib/api";
import { StatCard } from "@/components/stat-card";
import { Card } from "@/components/card";

export default function OverviewPage() {
  const [data, setData] = useState<Overview | null>(null);
  const [recent, setRecent] = useState<{ id: string; title: string; created_at: string }[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([analytics.overview(), analytics.recentChats()])
      .then(([overview, chats]) => {
        setData(overview);
        setRecent(chats);
      })
      .catch((err) => setError(err.message));
  }, []);

  const maxCount = data ? Math.max(1, ...data.chats_by_day.map((d) => d.count)) : 1;

  return (
    <div>
      <h1 className="font-display text-2xl text-ink-100">Overview</h1>
      <p className="text-sm text-ink-500 mt-1">Usage and quality metrics across every knowledge base.</p>

      {error && (
        <Card className="mt-6 p-4 border-red-900 text-red-400 text-sm">
          Couldn&apos;t load analytics: {error}
        </Card>
      )}

      {data && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
            <StatCard label="Documents" value={data.documents} />
            <StatCard label="Chunks embedded" value={data.chunks} />
            <StatCard label="Conversations" value={data.chats} />
            <StatCard label="Avg response time" value={`${Math.round(data.avg_response_latency_ms)} ms`} mono />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
            <StatCard label="Assistant messages" value={data.assistant_messages} />
            <StatCard label="👍 Helpful" value={data.thumbs_up} />
            <StatCard label="👎 Not helpful" value={data.thumbs_down} />
          </div>

          <Card className="mt-6 p-5">
            <div className="text-xs uppercase tracking-wider text-ink-500 mb-4">
              Conversations · last 14 days
            </div>
            {data.chats_by_day.length === 0 ? (
              <div className="text-sm text-ink-500 py-8 text-center">
                No conversations yet. Once your widget is live, activity shows up here.
              </div>
            ) : (
              <div className="flex items-end gap-1.5 h-32">
                {data.chats_by_day.map((d) => (
                  <div key={d.date} className="flex-1 flex flex-col items-center gap-1.5 group">
                    <div className="text-[10px] font-mono text-ink-500 opacity-0 group-hover:opacity-100">
                      {d.count}
                    </div>
                    <div
                      className="w-full bg-wire/70 rounded-sm hover:bg-wire transition-colors"
                      style={{ height: `${Math.max(4, (d.count / maxCount) * 96)}px` }}
                    />
                    <div className="text-[10px] text-ink-500 font-mono rotate-0">
                      {d.date.slice(5)}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card className="mt-4 p-5">
            <div className="text-xs uppercase tracking-wider text-ink-500 mb-3">Recent conversations</div>
            {recent.length === 0 ? (
              <div className="text-sm text-ink-500 py-4">Nothing yet.</div>
            ) : (
              <div className="divide-y divide-base-700">
                {recent.map((c) => (
                  <div key={c.id} className="py-2.5 flex items-center justify-between text-sm">
                    <span className="text-ink-100">{c.title}</span>
                    <span className="text-ink-500 font-mono text-xs">
                      {new Date(c.created_at).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
