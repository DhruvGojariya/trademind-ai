"use client";

import React, { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Bell,
  BrainCircuit,
  Radio,
  Search,
  ShieldAlert,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { Asset, Prediction } from "@/types";

export default function SignalsPage() {
  const { addToast } = useAppStore();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [horizon, setHorizon] = useState<1 | 2 | 5>(1);
  const [algorithm, setAlgorithm] = useState("xgboost");
  const [latestPredictions, setLatestPredictions] = useState<Record<number, Prediction>>({});

  // Auto-Watch & Phone Notification state
  const [autoWatch, setAutoWatch] = useState(false);
  const [watchAssetId, setWatchAssetId] = useState<number>(1);
  const [intervalSec, setIntervalSec] = useState<number>(30);
  const [ntfyTopic, setNtfyTopic] = useState<string>("");
  const lastNotifiedKey = useRef<string>("");

  useEffect(() => {
    if (typeof window !== "undefined" && typeof window.localStorage !== "undefined") {
      const saved = window.localStorage.getItem("tm_ntfy_topic");
      if (saved) setNtfyTopic(saved);
    }
  }, []);

  const { data: assets = [] } = useQuery<Asset[]>({
    queryKey: ["assets"],
    queryFn: () => apiFetch("/api/assets"),
  });

  async function notifyPhoneAndBrowser(pred: Prediction) {
    if (pred.direction !== "UP" && pred.direction !== "DOWN") return;
    const key = `${pred.symbol}-${pred.horizon_minutes}-${pred.direction}-${pred.prediction_timestamp.slice(0, 16)}`;
    if (lastNotifiedKey.current === key) return;
    lastNotifiedKey.current = key;

    const title = `TradeMind AI: ${pred.symbol} ${pred.direction} (${pred.horizon_minutes}m)`;
    const body = `Confidence: ${(pred.calibrated_confidence * 100).toFixed(1)}% | Ref: ${pred.reference_price}`;

    // 1. Browser Notification
    if (typeof window !== "undefined" && "Notification" in window && Notification.permission === "granted") {
      new Notification(title, { body });
    }

    // 2. Phone Push Notification via ntfy.sh (free iOS/Android app)
    const topic = ntfyTopic.trim();
    if (topic) {
      try {
        await fetch(`https://ntfy.sh/${encodeURIComponent(topic)}`, {
          method: "POST",
          headers: {
            Title: title,
            Priority: "high",
            Tags: pred.direction === "UP" ? "chart_with_upwards_trend" : "chart_with_downwards_trend",
          },
          body,
        });
      } catch {
        // ignore network error on push
      }
    }
  }

  const generateMutation = useMutation({
    mutationFn: ({ assetId, h, algo }: { assetId: number; h: number; algo: string }) =>
      apiFetch<Prediction>(`/api/predictions/generate?algorithm=${algo}`, {
        method: "POST",
        body: JSON.stringify({ asset_id: assetId, horizon_minutes: h }),
      }),
    onSuccess: (pred) => {
      setLatestPredictions((prev) => ({ ...prev, [pred.asset_id]: pred }));
      addToast(`${pred.symbol} (${pred.horizon_minutes}m): ${pred.direction}`, "success");
      notifyPhoneAndBrowser(pred);
    },
    onError: (err: any) => addToast(err.message || "Prediction failed", "error"),
  });

  // Auto-Watch Interval Loop
  useEffect(() => {
    if (!autoWatch || !watchAssetId) return;
    generateMutation.mutate({ assetId: watchAssetId, h: horizon, algo: algorithm });
    const timer = setInterval(() => {
      generateMutation.mutate({ assetId: watchAssetId, h: horizon, algo: algorithm });
    }, intervalSec * 1000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoWatch, watchAssetId, horizon, algorithm, intervalSec]);

  function handleToggleAutoWatch() {
    if (!autoWatch && typeof window !== "undefined" && "Notification" in window) {
      if (Notification.permission === "default") {
        Notification.requestPermission();
      }
    }
    setAutoWatch((v) => !v);
  }

  function handleTopicChange(val: string) {
    setNtfyTopic(val);
    if (typeof window !== "undefined" && typeof window.localStorage !== "undefined") {
      window.localStorage.setItem("tm_ntfy_topic", val);
    }
  }

  const filtered = assets.filter((a) => {
    const matchCat = category === "all" || a.category_name === category;
    const matchSearch =
      a.symbol.toLowerCase().includes(search.toLowerCase()) ||
      a.name.toLowerCase().includes(search.toLowerCase());
    return matchCat && matchSearch;
  });

  const categories = ["all", ...Array.from(new Set(assets.map((a) => a.category_name).filter(Boolean)))];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">AI Probabilistic Signals</h1>
            <p className="text-sm text-tm-muted">
              Select an asset and expiry horizon (1m, 2m, 5m) for calibrated directional probabilities.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {([1, 2, 5] as const).map((h) => (
              <button
                key={h}
                onClick={() => setHorizon(h)}
                className={`rounded-lg px-4 py-2 text-xs font-semibold transition-colors ${
                  horizon === h
                    ? "bg-tm-primary text-white"
                    : "border border-tm-border bg-tm-card text-tm-muted hover:text-tm-text"
                }`}
              >
                {h} Minute
              </button>
            ))}
            <select
              value={algorithm}
              onChange={(e) => setAlgorithm(e.target.value)}
              className="rounded-lg border border-tm-border bg-tm-card px-3 py-2 text-xs text-tm-text"
            >
              <option value="xgboost">XGBoost (Primary)</option>
              <option value="lightgbm">LightGBM (Comparison)</option>
              <option value="random_forest">Random Forest</option>
              <option value="logistic_regression">Logistic Regression</option>
            </select>
          </div>
        </div>

        {/* Auto-Watch & Phone Alert Bar */}
        <div className="rounded-xl border border-tm-border bg-tm-card p-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2.5">
              <Radio className={`h-4 w-4 ${autoWatch ? "text-tm-bull animate-pulse" : "text-tm-muted"}`} />
              <div>
                <p className="text-xs font-semibold">Auto-Watch &amp; Phone Push Alerts</p>
                <p className="text-[11px] text-tm-muted">
                  Automatically scans selected asset and alerts your phone only when UP or DOWN triggers.
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <select
                value={watchAssetId}
                onChange={(e) => setWatchAssetId(Number(e.target.value))}
                className="rounded-lg border border-tm-border bg-tm-bg px-2.5 py-1.5 text-xs text-tm-text"
              >
                {assets.filter((a) => a.forecasting_enabled).map((a) => (
                  <option key={a.id} value={a.id}>{a.symbol}</option>
                ))}
              </select>

              <select
                value={intervalSec}
                onChange={(e) => setIntervalSec(Number(e.target.value))}
                className="rounded-lg border border-tm-border bg-tm-bg px-2.5 py-1.5 text-xs text-tm-text"
              >
                <option value={15}>Every 15s</option>
                <option value={30}>Every 30s (Recommended)</option>
                <option value={60}>Every 60s</option>
              </select>

              <div className="relative">
                <Bell className="absolute left-2.5 top-2 h-3.5 w-3.5 text-tm-muted" />
                <input
                  type="text"
                  placeholder="ntfy.sh topic (e.g. trademind-dhruv)"
                  value={ntfyTopic}
                  onChange={(e) => handleTopicChange(e.target.value)}
                  className="rounded-lg border border-tm-border bg-tm-bg pl-8 pr-3 py-1.5 text-xs text-tm-text w-56 focus:border-tm-primary focus:outline-none"
                />
              </div>

              <button
                onClick={handleToggleAutoWatch}
                className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold text-white transition-colors ${
                  autoWatch ? "bg-tm-bear hover:bg-tm-bear/90" : "bg-tm-bull hover:bg-tm-bull/90"
                }`}
              >
                {autoWatch ? "Stop Auto-Watch" : "Start Auto-Watch"}
              </button>
            </div>
          </div>
        </div>

        {/* Search & Category */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-tm-muted" />
            <input
              type="text"
              placeholder="Search symbol or asset name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-tm-border bg-tm-card pl-9 pr-3 py-2 text-sm text-tm-text focus:border-tm-primary focus:outline-none"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            {categories.map((c) => (
              <button
                key={c as string}
                onClick={() => setCategory(c as string)}
                className={`rounded-lg px-3 py-2 text-xs font-medium ${
                  category === c
                    ? "bg-tm-primary/20 text-tm-primary border border-tm-primary/40"
                    : "border border-tm-border bg-tm-card text-tm-muted"
                }`}
              >
                {c === "all" ? "All" : c}
              </button>
            ))}
          </div>
        </div>

        {/* Signal Cards */}
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((asset) => {
            const pred = latestPredictions[asset.id];
            const isGenerating =
              generateMutation.isPending && generateMutation.variables?.assetId === asset.id;

            return (
              <div key={asset.id} className="rounded-xl border border-tm-border bg-tm-card p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="text-lg font-bold">{asset.symbol}</h3>
                      <p className="text-xs text-tm-muted">{asset.category_name}</p>
                    </div>
                    <button
                      onClick={() =>
                        generateMutation.mutate({ assetId: asset.id, h: horizon, algo: algorithm })
                      }
                      disabled={isGenerating}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-tm-primary px-3 py-1.5 text-xs font-semibold text-white hover:bg-tm-primary/90 disabled:opacity-50"
                    >
                      <BrainCircuit className="h-3.5 w-3.5" />
                      {isGenerating ? "Analyzing..." : `Analyze ${horizon}m`}
                    </button>
                  </div>

                  {pred ? (
                    <div className="mt-4 space-y-3 border-t border-tm-border pt-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-tm-muted">Forecast Direction</span>
                        <span
                          className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-bold ${
                            pred.direction === "UP"
                              ? "bg-tm-bull/15 text-tm-bull"
                              : pred.direction === "DOWN"
                              ? "bg-tm-bear/15 text-tm-bear"
                              : "bg-tm-warn/15 text-tm-warn"
                          }`}
                        >
                          {pred.direction === "UP" && <ArrowUpRight className="h-3.5 w-3.5" />}
                          {pred.direction === "DOWN" && <ArrowDownRight className="h-3.5 w-3.5" />}
                          {pred.direction === "NO_TRADE" && <ShieldAlert className="h-3.5 w-3.5" />}
                          {pred.direction}
                        </span>
                      </div>

                      <div className="space-y-1.5 text-xs">
                        <div className="flex justify-between">
                          <span className="text-tm-bull">UP Probability</span>
                          <span className="font-mono font-semibold">{(pred.prob_up * 100).toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 w-full rounded-full bg-tm-bg overflow-hidden">
                          <div className="h-full bg-tm-bull" style={{ width: `${pred.prob_up * 100}%` }} />
                        </div>
                        <div className="flex justify-between pt-1">
                          <span className="text-tm-bear">DOWN Probability</span>
                          <span className="font-mono font-semibold">{(pred.prob_down * 100).toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 w-full rounded-full bg-tm-bg overflow-hidden">
                          <div className="h-full bg-tm-bear" style={{ width: `${pred.prob_down * 100}%` }} />
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-[11px] text-tm-muted pt-2 border-t border-tm-border/60">
                        <div>
                          <span className="block">Model Confidence</span>
                          <span className="font-mono text-tm-text">{(pred.calibrated_confidence * 100).toFixed(1)}%</span>
                        </div>
                        <div>
                          <span className="block">Data Quality</span>
                          <span className="text-tm-text">{pred.data_quality} ({pred.is_mock_data ? "MOCK" : "LIVE"})</span>
                        </div>
                        <div>
                          <span className="block">Model Version</span>
                          <span className="truncate block text-tm-text">{pred.model_version}</span>
                        </div>
                        <div>
                          <span className="block">Ref Price</span>
                          <span className="font-mono text-tm-text">{pred.reference_price}</span>
                        </div>
                      </div>

                      <p className="text-[11px] text-tm-muted bg-tm-bg/60 rounded p-2">
                        {pred.decision_reason}
                      </p>
                    </div>
                  ) : (
                    <div className="mt-6 rounded-lg border border-dashed border-tm-border p-4 text-center text-xs text-tm-muted">
                      {asset.is_otc && !asset.forecasting_enabled ? (
                        <span className="inline-flex items-center gap-1 text-tm-warn">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          OTC feed unauthorized — forecasting disabled
                        </span>
                      ) : (
                        `Click "Analyze ${horizon}m" to compute calibrated forecast.`
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </AppShell>
  );
}
