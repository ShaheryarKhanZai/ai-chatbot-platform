import { Card } from "./card";

export function StatCard({ label, value, mono = false }: { label: string; value: string | number; mono?: boolean }) {
  return (
    <Card className="p-4">
      <div className="text-xs uppercase tracking-wider text-ink-500">{label}</div>
      <div className={`mt-1 text-2xl font-display ${mono ? "font-mono" : ""} text-ink-100`}>{value}</div>
    </Card>
  );
}
