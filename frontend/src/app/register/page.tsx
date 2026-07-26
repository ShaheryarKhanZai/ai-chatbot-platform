"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { auth, setToken } from "@/lib/api";
import { Card } from "@/components/card";
import { Button } from "@/components/button";
import { Input } from "@/components/input";

export default function RegisterPage() {
  const [orgName, setOrgName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const tokens = await auth.register({ org_name: orgName, email, password, full_name: fullName });
      setToken(tokens.access_token);
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <Card className="w-full max-w-sm p-7">
        <div className="font-display text-xl text-ink-100 mb-1">Create your workspace</div>
        <div className="text-sm text-ink-500 mb-6">You&apos;ll be the first admin.</div>
        <form onSubmit={handleSubmit} className="space-y-3">
          <Input placeholder="Company name" value={orgName} onChange={(e) => setOrgName(e.target.value)} required />
          <Input placeholder="Your name" value={fullName} onChange={(e) => setFullName(e.target.value)} />
          <Input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <Input
            type="password"
            placeholder="Password (min. 8 characters)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            required
          />
          {error && <div className="text-xs text-red-400">{error}</div>}
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Creating…" : "Create workspace"}
          </Button>
        </form>
        <div className="text-xs text-ink-500 mt-5 text-center">
          Already have an account? <Link href="/login" className="text-wire">Sign in</Link>
        </div>
      </Card>
    </div>
  );
}
