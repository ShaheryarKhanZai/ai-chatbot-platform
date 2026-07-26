import Link from "next/link";
import { Button } from "@/components/button";
import { Card } from "@/components/card";

const PIPELINE = [
  { label: "Question", detail: "Visitor asks anything, in their own words" },
  { label: "Rewrite", detail: "Pronouns and context resolved against the thread" },
  { label: "Hybrid search", detail: "Dense + keyword retrieval, fused by rank" },
  { label: "Rerank", detail: "Cross-encoder scores the real candidates" },
  { label: "Grounded answer", detail: "LLM cites only what it retrieved" },
];

export default function LandingPage() {
  return (
    <div>
      <header className="max-w-5xl mx-auto px-6 py-6 flex items-center justify-between">
        <div className="font-display text-lg text-ink-100">Chatbase-lite</div>
        <div className="flex gap-2">
          <Link href="/login">
            <Button variant="ghost">Sign in</Button>
          </Link>
          <Link href="/register">
            <Button>Get started</Button>
          </Link>
        </div>
      </header>

      <section className="max-w-5xl mx-auto px-6 pt-16 pb-20">
        <div className="max-w-2xl">
          <div className="text-xs font-mono text-signal mb-4">Retrieval Augmented Generation</div>
          <h1 className="font-display text-4xl md:text-5xl text-ink-100 leading-tight">
            A support chatbot that only says what your docs actually say.
          </h1>
          <p className="mt-5 text-ink-300 leading-relaxed">
            Upload your documentation, drop one script tag on your site, and visitors get grounded
            answers with inline citations — not confident guesses. Hybrid search, reranking, and
            citation-checked generation, running end to end.
          </p>
          <div className="mt-8 flex gap-3">
            <Link href="/register">
              <Button>Deploy your assistant</Button>
            </Link>
            <a href="https://github.com/ShaheryarKhanZai/ai-chatbot-platform" target="_blank" rel="noreferrer">
              <Button variant="secondary">View source</Button>
            </a>
          </div>
        </div>
      </section>

      <section className="max-w-5xl mx-auto px-6 pb-24">
        <Card className="p-8">
          <div className="text-xs uppercase tracking-wider text-ink-500 mb-6">What happens on every message</div>
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            {PIPELINE.map((step, i) => (
              <div key={step.label} className="relative">
                <div className="font-mono text-xs text-signal mb-2">{String(i + 1).padStart(2, "0")}</div>
                <div className="text-sm text-ink-100 font-medium">{step.label}</div>
                <div className="text-xs text-ink-500 mt-1 leading-relaxed">{step.detail}</div>
                {i < PIPELINE.length - 1 && (
                  <div className="hidden md:block absolute top-1 -right-2 text-base-600">→</div>
                )}
              </div>
            ))}
          </div>
        </Card>
      </section>
    </div>
  );
}
