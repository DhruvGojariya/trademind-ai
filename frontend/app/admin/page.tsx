"use client";

import React from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { Asset, UserProfile } from "@/types";

export default function AdminPage() {
  const { token, user, addToast } = useAppStore();
  const queryClient = useQueryClient();

  const isAdmin = user?.role === "admin";

  const { data: users = [] } = useQuery<UserProfile[]>({
    queryKey: ["admin-users"],
    queryFn: () => apiFetch("/api/admin/users", {}, token),
    enabled: !!token && isAdmin,
  });

  const { data: providers = [] } = useQuery<any[]>({
    queryKey: ["admin-providers"],
    queryFn: () => apiFetch("/api/admin/providers", {}, token),
    enabled: !!token && isAdmin,
  });

  const { data: models = [] } = useQuery<any[]>({
    queryKey: ["admin-models"],
    queryFn: () => apiFetch("/api/admin/models", {}, token),
    enabled: !!token && isAdmin,
  });

  const { data: system } = useQuery<any>({
    queryKey: ["admin-system"],
    queryFn: () => apiFetch("/api/admin/system", {}, token),
    enabled: !!token && isAdmin,
  });

  const { data: assets = [] } = useQuery<Asset[]>({
    queryKey: ["admin-assets"],
    queryFn: () => apiFetch("/api/assets?active_only=false"),
    enabled: !!token && isAdmin,
  });

  const toggleAssetMutation = useMutation({
    mutationFn: ({ assetId, enabled }: { assetId: number; enabled: boolean }) =>
      apiFetch(`/api/admin/assets/${assetId}/toggle?forecasting_enabled=${enabled}`, {
        method: "PATCH",
      }, token),
    onSuccess: () => {
      addToast("Asset status updated", "success");
      queryClient.invalidateQueries({ queryKey: ["admin-assets"] });
      queryClient.invalidateQueries({ queryKey: ["assets"] });
    },
    onError: (err: any) => addToast(err.message || "Update failed", "error"),
  });

  const trainMutation = useMutation({
    mutationFn: ({ horizon, algorithm }: { horizon: number; algorithm: string }) =>
      apiFetch(`/api/admin/models/train?asset_id=1&horizon_minutes=${horizon}&algorithm=${algorithm}`, {
        method: "POST",
      }, token),
    onSuccess: (res: any) => {
      addToast(`Trained ${res.version_tag}`, "success");
      queryClient.invalidateQueries({ queryKey: ["admin-models"] });
    },
    onError: (err: any) => addToast(err.message || "Training failed", "error"),
  });

  if (!token || !isAdmin) {
    return (
      <AppShell>
        <div className="rounded-xl border border-tm-border bg-tm-card p-8 text-center max-w-lg mx-auto mt-12">
          <h1 className="text-xl font-bold mb-2">Admin Access Required</h1>
          <p className="text-sm text-tm-muted mb-4">
            Sign in with an administrator account (admin@trademind.ai / Admin123!) to manage users,
            data providers, AI model training, and system health.
          </p>
          <Link
            href="/auth/login"
            className="inline-block rounded-lg bg-tm-primary px-4 py-2 text-sm font-semibold text-white"
          >
            Go to Sign In
          </Link>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Admin &amp; Model Governance Terminal</h1>
          <p className="text-sm text-tm-muted">System health, data providers, user RBAC, and model training.</p>
        </div>

        {/* System Status */}
        {system && (
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-tm-border bg-tm-card p-4">
              <p className="text-xs text-tm-muted">API Status</p>
              <p className="text-lg font-bold text-tm-bull mt-1 uppercase">{system.api}</p>
            </div>
            <div className="rounded-xl border border-tm-border bg-tm-card p-4">
              <p className="text-xs text-tm-muted">Database</p>
              <p className="text-lg font-bold text-tm-bull mt-1 uppercase">{system.database}</p>
            </div>
            <div className="rounded-xl border border-tm-border bg-tm-card p-4">
              <p className="text-xs text-tm-muted">Cache Backend</p>
              <p className="text-lg font-bold mt-1 uppercase">{system.cache?.backend}</p>
            </div>
            <div className="rounded-xl border border-tm-border bg-tm-card p-4">
              <p className="text-xs text-tm-muted">Environment</p>
              <p className="text-lg font-bold mt-1 uppercase">{system.environment}</p>
            </div>
          </div>
        )}

        {/* Providers & Users */}
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <h2 className="font-semibold mb-3">Data Providers</h2>
            <div className="space-y-2 text-xs">
              {providers.map((p) => (
                <div key={p.id} className="flex items-center justify-between rounded bg-tm-bg/60 p-3">
                  <div>
                    <p className="font-semibold">{p.name}</p>
                    <p className="text-tm-muted">{p.message}</p>
                  </div>
                  <span className="rounded bg-tm-primary/15 px-2 py-0.5 text-tm-primary uppercase">
                    {p.health_status}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <h2 className="font-semibold mb-3">Registered Users ({users.length})</h2>
            <div className="space-y-2 text-xs max-h-60 overflow-y-auto">
              {users.map((u) => (
                <div key={u.id} className="flex items-center justify-between rounded bg-tm-bg/60 p-3">
                  <div>
                    <p className="font-semibold">{u.full_name}</p>
                    <p className="text-tm-muted">{u.email}</p>
                  </div>
                  <span className="rounded bg-tm-card border border-tm-border px-2 py-0.5 uppercase">
                    {u.role}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Asset Management */}
        <div className="rounded-xl border border-tm-border bg-tm-card p-5">
          <h2 className="font-semibold mb-3">Asset &amp; Pair Controls (Enable / Disable Forecasting)</h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {assets.map((a) => (
              <div key={a.id} className="flex items-center justify-between rounded-lg border border-tm-border bg-tm-bg/60 p-3">
                <div>
                  <p className="font-bold">{a.symbol}</p>
                  <p className="text-tm-muted">{a.category_name}</p>
                </div>
                <button
                  onClick={() =>
                    toggleAssetMutation.mutate({ assetId: a.id, enabled: !a.forecasting_enabled })
                  }
                  disabled={a.is_otc || toggleAssetMutation.isPending}
                  className={`rounded px-3 py-1 font-semibold text-white ${
                    a.is_otc
                      ? "bg-tm-muted/30 cursor-not-allowed"
                      : a.forecasting_enabled
                      ? "bg-tm-bull hover:bg-tm-bull/80"
                      : "bg-tm-bear hover:bg-tm-bear/80"
                  }`}
                >
                  {a.is_otc ? "OTC Locked" : a.forecasting_enabled ? "Active (Disable)" : "Disabled (Enable)"}
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* AI Models */}
        <div className="rounded-xl border border-tm-border bg-tm-card p-5">
          <h2 className="font-semibold mb-3">AI Model Registry &amp; Training</h2>
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3 text-xs">
            {models.map((m) => (
              <div key={m.id} className="rounded-lg border border-tm-border bg-tm-bg/60 p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold">{m.name}</span>
                  <button
                    onClick={() => trainMutation.mutate({ horizon: m.horizon_minutes, algorithm: m.algorithm })}
                    disabled={trainMutation.isPending}
                    className="rounded bg-tm-primary px-2.5 py-1 text-[11px] font-medium text-white hover:bg-tm-primary/90"
                  >
                    Train New Version
                  </button>
                </div>
                <p className="text-tm-muted">Horizon: {m.horizon_minutes}m • Algo: {m.algorithm}</p>
                <p className="text-tm-muted">Versions: {m.versions?.length || 0}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
