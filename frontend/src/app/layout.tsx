import type { Metadata } from "next";
import "./globals.css";

// Deliberately NOT using next/font/google: it fetches font files from
// Google's CDN at build time, which fails in network-restricted CI
// runners and air-gapped Docker builds. System font stacks (defined in
// tailwind.config.ts) give distinct display/body/mono personalities
// without that build-time dependency -- see docs/ROADMAP.md for the
// self-hosted-webfont upgrade path.

export const metadata: Metadata = {
  title: "Chatbase-lite — AI Website Chatbot Platform",
  description: "Deploy a RAG-powered support assistant trained on your own docs, on any website.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-body antialiased min-h-screen">{children}</body>
    </html>
  );
}
