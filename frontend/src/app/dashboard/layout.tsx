"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { clearToken } from "@/lib/api";
import { useRequireAuth } from "@/hooks/use-require-auth";

const NAV = [
  { href: "/dashboard", label: "Overview", icon: "◱" },
  { href: "/dashboard/knowledge-base", label: "Knowledge base", icon: "▤" },
  { href: "/dashboard/playground", label: "Playground", icon: "▷" },
  { href: "/dashboard/api-keys", label: "API keys & embed", icon: "◈" },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const ready = useRequireAuth();
  const pathname = usePathname();
  const router = useRouter();

  if (!ready) {
    return (
      <div className="flex min-h-screen items-center justify-center text-ink-500 text-sm">
        Checking session…
      </div>
    );
  }

  return (
    <div className="flex min-h-screen">
      <aside className="w-60 shrink-0 border-r border-base-700 bg-base-900/40 flex flex-col">
        <div className="px-5 py-5 border-b border-base-700">
          <div className="font-display text-lg text-ink-100 tracking-tight">Chatbase-lite</div>
          <div className="text-[11px] text-ink-500 font-mono mt-0.5">admin console</div>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-2.5 rounded-md px-3 py-2 text-sm transition-colors ${
                  active
                    ? "bg-wire/15 text-wire border border-wire/30"
                    : "text-ink-300 hover:bg-base-800 hover:text-ink-100 border border-transparent"
                }`}
              >
                <span className="text-xs w-4 text-center">{item.icon}</span>
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="px-3 py-4 border-t border-base-700">
          <button
            onClick={() => {
              clearToken();
              router.replace("/login");
            }}
            className="w-full text-left text-sm text-ink-500 hover:text-ink-100 px-3 py-2 rounded-md hover:bg-base-800"
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-5xl mx-auto px-8 py-8">{children}</div>
      </main>
    </div>
  );
}
