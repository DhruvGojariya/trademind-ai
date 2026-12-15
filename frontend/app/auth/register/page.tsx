"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { TrendingUp } from "lucide-react";
import { apiFetch } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";

export default function RegisterPage() {
  const router = useRouter();
  const { addToast } = useAppStore();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, email, password }),
      });
      addToast("Account created! Please sign in.", "success");
      router.push("/auth/login");
    } catch (err: any) {
      setError(err.message || "Registration failed");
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
          <span className="text-xl font-bold">Create Account</span>
        </div>

        {error && (
          <div className="mb-4 rounded-lg border border-tm-bear/40 bg-tm-bear/10 p-3 text-xs text-red-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs text-tm-muted mb-1">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
              className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm text-tm-text focus:border-tm-primary focus:outline-none"
            />
          </div>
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
            <label className="block text-xs text-tm-muted mb-1">Password (min 8 chars)</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
              className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm text-tm-text focus:border-tm-primary focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-tm-primary py-2.5 text-sm font-semibold text-white hover:bg-tm-primary/90 disabled:opacity-50"
          >
            {loading ? "Creating account..." : "Register"}
          </button>
        </form>

        <div className="mt-6 text-center text-xs text-tm-muted">
          Already have an account?{" "}
          <Link href="/auth/login" className="text-tm-primary hover:underline">Sign In</Link>
        </div>
      </div>
    </div>
  );
}
