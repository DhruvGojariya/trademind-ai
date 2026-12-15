"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { TrendingUp } from "lucide-react";
import { apiFetch } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { UserProfile } from "@/types";

export default function LoginPage() {
  const router = useRouter();
  const { setAuth, addToast } = useAppStore();
  const [email, setEmail] = useState("researcher@trademind.ai");
  const [password, setPassword] = useState("Research123!");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const tokens = await apiFetch<{ access_token: string; refresh_token: string }>(
        "/api/auth/login",
        {
          method: "POST",
          body: JSON.stringify({ email, password }),
        }
      );
      const user = await apiFetch<UserProfile>("/api/auth/me", {}, tokens.access_token);
      setAuth(tokens.access_token, tokens.refresh_token, user);
      addToast("Signed in to TradeMind AI", "success");
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-tm-bg flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-tm-border bg-tm-card p-8">
        <div className="flex items-center gap-2.5 mb-6">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-tm-primary/20 text-tm-primary">
            <TrendingUp className="h-5 w-5" />
          </div>
          <span className="text-xl font-bold">TradeMind AI</span>
        </div>
        <h1 className="text-lg font-semibold mb-1">Sign in to your terminal</h1>
        <p className="text-xs text-tm-muted mb-6">
          Demo Researcher: researcher@trademind.ai / Research123! <br />
          Demo Admin: admin@trademind.ai / Admin123!
        </p>

        {error && (
          <div className="mb-4 rounded-lg border border-tm-bear/40 bg-tm-bear/10 p-3 text-xs text-red-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs text-tm-muted mb-1">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm text-tm-text focus:border-tm-primary focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs text-tm-muted mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm text-tm-text focus:border-tm-primary focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-tm-primary py-2.5 text-sm font-semibold text-white hover:bg-tm-primary/90 disabled:opacity-50"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <div className="mt-6 flex items-center justify-between text-xs text-tm-muted">
          <Link href="/auth/register" className="hover:text-tm-text">Create an account</Link>
          <Link href="/dashboard" className="hover:text-tm-text">Continue to Dashboard →</Link>
        </div>
      </div>
    </div>
  );
}
