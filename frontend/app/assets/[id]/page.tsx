"use client";

import React, { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { BrainCircuit } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { CandlestickChart } from "@/components/CandlestickChart";
import { apiFetch } from "@/services/api";
import type { Asset, Candle, Prediction } from "@/types";

export default function AssetDetailPage() {
  const params = useParams();
  const assetId = Number(params.id);
  const [timeframe, setTimeframe] = useState("1m");
  const [forecasts, setForecasts] = useState<Record<number, Prediction>>({});

  const { data: asset } = useQuery<Asset>({
    queryKey: ["asset", assetId],
    queryFn: () => apiFetch(`/api/assets/${assetId}`),
    enabled: !!assetId,
  });

  const { data: candles = [] } = useQuery<Candle[]>({
    queryKey: ["candles", assetId, timeframe],
    queryFn: () => apiFetch(`/api/market/candles?asset_id=${assetId}&timeframe=${timeframe}&limit=200`),
    enabled: !!assetId,
  });

  const { data: indicators } = useQuery<{ indicators: Record<string, number | null>; is_mock_data: boolean }>({
    queryKey: ["indicators", assetId, timeframe],
    queryFn: () => apiFetch(`/api/analysis/indicators?asset_id=${assetId}&timeframe=${timeframe}`),
    enabled: !!assetId,
  });

  const { data: patterns = [] } = useQuery<Array<{ pattern_name: string; direction: string; strength_score: number; confirmation_status: string; historical_win_rate?: number }>>({
    queryKey: ["patterns", assetId, timeframe],
    queryFn: () => apiFetch(`/api/analysis/patterns?asset_id=${assetId}&timeframe=${timeframe}`),
    enabled: !!assetId,
  });

  const { data: trend } = useQuery<{ trend: string; strength: number; support_levels: number[]; resistance_levels: number[]; price_action_signals: string[]; volatility_regime: string }>({
    queryKey: ["trend", assetId, timeframe],
    queryFn: () => apiFetch(`/api/analysis/trend?asset_id=${assetId}&timeframe=${timeframe}`),
    enabled: !!assetId,
  });

  const forecastMutation = useMutation({
    mutationFn: (h: number) =>
      apiFetch<Prediction>("/api/predictions/generate", {
        method: "POST",
        body: JSON.stringify({ asset_id: assetId, horizon_minutes: h }),
      }),
    onSuccess: (pred) => setForecasts((prev) => ({ ...prev, [pred.horizon_minutes]: pred })),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">{asset?.symbol || "Asset Terminal"}</h1>
            <p className="text-xs text-tm-muted">
              {asset?.name} • {asset?.category_name} {indicators?.is_mock_data ? "• DEV MOCK FEED" : ""}
            </p>
          </div>
          <div className="flex gap-2">
            {["1m", "2m", "5m", "15m", "1h"].map((tf) => (
              <button
                key={tf}
                onClick={() => setTimeframe(tf)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                  timeframe === tf ? "bg-tm-primary text-white" : "border border-tm-border bg-tm-card text-tm-muted"
                }`}
              >
                {tf}
              </button>
            ))}
          </div>
        </div>

        {/* Candlestick Chart */}
        <CandlestickChart candles={candles} height={420} />

        {/* 1m, 2m, 5m AI Forecasts */}
        <div className="grid gap-4 md:grid-cols-3">
          {[1, 2, 5].map((h) => {
            const p = forecasts[h];
            return (
              <div key={h} className="rounded-xl border border-tm-border bg-tm-card p-4">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-sm">{h}-Minute AI Forecast</span>
                  <button
                    onClick={() => forecastMutation.mutate(h)}
                    className="inline-flex items-center gap-1 rounded bg-tm-primary/20 px-2.5 py-1 text-xs font-medium text-tm-primary hover:bg-tm-primary/30"
                  >
                    <BrainCircuit className="h-3.5 w-3.5" /> Run
                  </button>
                </div>
                {p ? (
                  <div className="mt-3 text-xs space-y-1">
                    <p className="text-base font-bold">{p.direction} ({(p.calibrated_confidence * 100).toFixed(1)}%)</p>
                    <p className="text-tm-muted">UP: {(p.prob_up * 100).toFixed(1)}% | DOWN: {(p.prob_down * 100).toFixed(1)}%</p>
                    <p className="text-tm-muted">{p.decision_reason}</p>
                  </div>
                ) : (
                  <p className="mt-3 text-xs text-tm-muted">Click Run to compute calibrated {h}m forecast.</p>
                )}
              </div>
            );
          })}
        </div>

        {/* Technical Indicators + Trend + Patterns */}
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <h2 className="font-semibold mb-3">Technical Indicators</h2>
            <div className="grid grid-cols-2 gap-2 text-xs">
              {indicators &&
                Object.entries(indicators.indicators)
                  .slice(0, 14)
                  .map(([k, v]) => (
                    <div key={k} className="flex justify-between rounded bg-tm-bg/60 px-2.5 py-1.5">
                      <span className="text-tm-muted uppercase">{k}</span>
                      <span className="font-mono">{v !== null ? Number(v).toFixed(4) : "N/A"}</span>
                    </div>
                  ))}
            </div>
          </div>

          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <h2 className="font-semibold mb-3">Price Action &amp; Levels</h2>
            {trend && (
              <div className="space-y-3 text-xs">
                <div className="flex justify-between">
                  <span className="text-tm-muted">Market Trend</span>
                  <span className="font-semibold uppercase text-tm-primary">{trend.trend} ({trend.strength})</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-tm-muted">Volatility Regime</span>
                  <span className="uppercase">{trend.volatility_regime}</span>
                </div>
                <div>
                  <span className="text-tm-muted block mb-1">Support Levels</span>
                  <p className="font-mono">{trend.support_levels.join(", ") || "—"}</p>
                </div>
                <div>
                  <span className="text-tm-muted block mb-1">Resistance Levels</span>
                  <p className="font-mono">{trend.resistance_levels.join(", ") || "—"}</p>
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {trend.price_action_signals.map((s) => (
                    <span key={s} className="rounded bg-tm-primary/15 px-2 py-0.5 text-[11px] text-tm-primary">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-tm-border bg-tm-card p-5">
            <h2 className="font-semibold mb-3">Candlestick Patterns</h2>
            <div className="space-y-2 text-xs max-h-64 overflow-y-auto">
              {patterns.length === 0 ? (
                <p className="text-tm-muted">No recent patterns detected.</p>
              ) : (
                patterns.slice(0, 8).map((pt, idx) => (
                  <div key={idx} className="flex items-center justify-between rounded bg-tm-bg/60 px-3 py-2">
                    <div>
                      <p className="font-medium">{pt.pattern_name}</p>
                      <p className="text-[11px] text-tm-muted">
                        {pt.direction} • {pt.confirmation_status}
                      </p>
                    </div>
                    <span className="font-mono text-tm-muted">
                      {pt.historical_win_rate != null ? `${(pt.historical_win_rate * 100).toFixed(0)}% hist` : "—"}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
