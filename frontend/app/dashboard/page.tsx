"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Activity, ArrowUpRight, BrainCircuit, Layers, Server } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import type { Asset, LiveTick, Prediction } from "@/types";

export default function DashboardPage() {
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [wsTicks, setWsTicks] = useState<Record<string, LiveTick>>({});

  const { data: assets = [], isLoading: loadingAssets } = useQuery<Asset[]>({
    queryKey: ["assets"],
    queryFn: () => apiFetch("/api/assets"),
  });

  const { data: liveTicks = [] } = useQuery<LiveTick[]>({
    queryKey: ["live-market"],
    queryFn: () => apiFetch("/api/market/live"),
    refetchInterval: 5000,
  });

  const { data: history = [] } = useQuery<Prediction[]>({
    queryKey: ["recent-predictions"],
    queryFn: () => apiFetch("/api/predictions/history?limit=6"),
    refetchInterval: 10000,
  });

  const { data: marketStatus } = useQuery<{ providers: Array<{ name: string; health_status: string; is_mock: boolean }> }>({
    queryKey: ["market-status"],
    queryFn: () => apiFetch("/api/market/status"),
  });

  useEffect(() => {
    const wsBase =
      process.env.NEXT_PUBLIC_WS_URL ||
      (typeof window !== "undefined" &&
      window.location.hostname !== "localhost" &&
      window.location.hostname !== "127.0.0.1"
        ? "wss://trademind-ai-backend-6o5n.onrender.com"
        : "ws://localhost:8000");
    const wsUrl = wsBase + "/ws/market";
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(wsUrl);
      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === "market_ticks" && Array.isArray(msg.ticks)) {
          const map: Record<string, LiveTick> = {};
          msg.ticks.forEach((t: LiveTick) => {
            map[t.symbol] = t;
          });
          setWsTicks(map);
        }
      };
    } catch {
      // fallback to polling
    }
    return () => {
      ws?.close();
    };
  }, []);

  const tickMap: Record<string, LiveTick> = { ...wsTicks };
  liveTicks.forEach((t) => {
    if (!tickMap[t.symbol]) tickMap[t.symbol] = t;
  });

  const categories = ["all", ...Array.from(new Set(assets.map((a) => a.category_name).filter(Boolean)))];
  const filteredAssets =
    selectedCategory === "all"
      ? assets
      : assets.filter((a) => a.category_name === selectedCategory);

  const healthyProviders = marketStatus?.providers.filter((p) => p.health_status === "healthy").length || 0;

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Quantitative Market Terminal</h1>
            <p className="text-sm text-tm-muted">
              Live market feeds, multi-asset status, and recent probabilistic forecasts.
            </p>
          </div>
          <Link
            href="/signals"
            className="inline-flex items-center gap-2 rounded-lg bg-tm-primary px-4 py-2 text-sm font-medium text-white hover:bg-tm-primary/90"
          >
            <BrainCircuit className="h-4 w-4" /> Generate AI Forecast
          </Link>
        </div>

        {/* Top Stats */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <div className="flex items-center justify-between text-xs text-tm-muted">
              <span>Available Assets</span>
              <Layers className="h-4 w-4 text-tm-primary" />
            </div>
            <p className="mt-2 text-2xl font-bold">{assets.length}</p>
            <p className="mt-1 text-xs text-tm-muted">
              {assets.filter((a) => a.forecasting_enabled).length} forecasting enabled
            </p>
          </div>
          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <div className="flex items-center justify-between text-xs text-tm-muted">
              <span>Active Horizons</span>
              <Activity className="h-4 w-4 text-tm-bull" />
            </div>
            <p className="mt-2 text-2xl font-bold">1m • 2m • 5m</p>
            <p className="mt-1 text-xs text-tm-muted">Calibrated directional heads</p>
          </div>
          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <div className="flex items-center justify-between text-xs text-tm-muted">
              <span>Recent Predictions</span>
              <BrainCircuit className="h-4 w-4 text-tm-primary" />
            </div>
            <p className="mt-2 text-2xl font-bold">{history.length}</p>
            <p className="mt-1 text-xs text-tm-muted">Paper-forecasting records</p>
          </div>
          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <div className="flex items-center justify-between text-xs text-tm-muted">
              <span>Data Provider Health</span>
              <Server className="h-4 w-4 text-tm-bull" />
            </div>
            <p className="mt-2 text-2xl font-bold">{healthyProviders} Online</p>
            <p className="mt-1 text-xs text-tm-muted">
              {marketStatus?.providers.some((p) => p.is_mock && p.health_status === "healthy")
                ? "Dev Mock Provider Active"
                : "Live Providers Active"}
            </p>
          </div>
        </div>

        {/* Category Filter */}
        <div className="flex flex-wrap gap-2">
          {categories.map((cat) => (
            <button
              key={cat as string}
              onClick={() => setSelectedCategory(cat as string)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                selectedCategory === cat
                  ? "bg-tm-primary text-white"
                  : "border border-tm-border bg-tm-card text-tm-muted hover:text-tm-text"
              }`}
            >
              {cat === "all" ? "All Markets" : cat}
            </button>
          ))}
        </div>

        {/* Live Market Grid */}
        <div>
          <h2 className="text-lg font-semibold mb-3">Live Market Overview</h2>
          {loadingAssets ? (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="h-32 animate-pulse rounded-xl border border-tm-border bg-tm-card" />
              ))}
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {filteredAssets.map((asset) => {
                const tick = tickMap[asset.symbol];
                return (
                  <Link
                    key={asset.id}
                    href={`/assets/${asset.id}`}
                    className="group rounded-xl border border-tm-border bg-tm-card p-4 transition-colors hover:border-tm-primary/60"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-tm-text">{asset.symbol}</span>
                      <ArrowUpRight className="h-4 w-4 text-tm-muted group-hover:text-tm-primary" />
                    </div>
                    <p className="text-xs text-tm-muted truncate mt-0.5">{asset.name}</p>
                    <div className="mt-4 flex items-baseline justify-between">
                      <span className="text-xl font-mono font-bold">
                        {tick ? tick.price.toFixed(asset.quote_precision) : "—"}
                      </span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                          asset.forecasting_enabled
                            ? "bg-tm-bull/15 text-tm-bull"
                            : "bg-tm-warn/15 text-tm-warn"
                        }`}
                      >
                        {asset.is_otc ? "OTC Unverified" : asset.market_status.toUpperCase()}
                      </span>
                    </div>
                    {tick?.is_mock && (
                      <p className="mt-2 text-[10px] text-tm-warn">DEV MOCK DATA</p>
                    )}
                  </Link>
                );
              })}
            </div>
          )}
        </div>

        {/* Recent Predictions */}
        <div className="rounded-xl border border-tm-border bg-tm-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Recent AI Forecasts</h2>
            <Link href="/history" className="text-xs text-tm-primary hover:underline">
              View All →
            </Link>
          </div>
          {history.length === 0 ? (
            <p className="text-sm text-tm-muted py-6 text-center">
              No forecasts generated yet. Visit AI Signals to run your first prediction.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-tm-border text-xs text-tm-muted">
                    <th className="py-2 pr-4">Asset</th>
                    <th className="py-2 pr-4">Horizon</th>
                    <th className="py-2 pr-4">Forecast</th>
                    <th className="py-2 pr-4">Calibrated Prob</th>
                    <th className="py-2 pr-4">Ref Price</th>
                    <th className="py-2">Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-tm-border/60">
                  {history.map((p) => (
                    <tr key={p.id}>
                      <td className="py-2.5 pr-4 font-medium">{p.symbol}</td>
                      <td className="py-2.5 pr-4">{p.horizon_minutes}m</td>
                      <td className="py-2.5 pr-4">
                        <span
                          className={`rounded px-2 py-0.5 text-xs font-semibold ${
                            p.direction === "UP"
                              ? "bg-tm-bull/15 text-tm-bull"
                              : p.direction === "DOWN"
                              ? "bg-tm-bear/15 text-tm-bear"
                              : "bg-tm-warn/15 text-tm-warn"
                          }`}
                        >
                          {p.direction}
                        </span>
                      </td>
                      <td className="py-2.5 pr-4 font-mono">{(p.calibrated_confidence * 100).toFixed(1)}%</td>
                      <td className="py-2.5 pr-4 font-mono">{p.reference_price}</td>
                      <td className="py-2.5 text-xs text-tm-muted">{p.outcome}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
