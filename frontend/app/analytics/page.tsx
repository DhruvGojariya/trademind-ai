"use client";

import React, { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Play } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAppStore } from "@/store/useAppStore";
import type { Asset, BacktestReport } from "@/types";

export default function AnalyticsPage() {
  const { addToast } = useAppStore();
  const [assetId, setAssetId] = useState<number>(1);
  const [horizon, setHorizon] = useState<number>(1);
  const [algorithm, setAlgorithm] = useState<string>("xgboost");
  const [payoutRatio, setPayoutRatio] = useState<number>(0.82);
  const [report, setReport] = useState<BacktestReport | null>(null);

  const { data: assets = [] } = useQuery<Asset[]>({
    queryKey: ["assets"],
    queryFn: () => apiFetch("/api/assets"),
  });

  const { data: summary } = useQuery<any>({
    queryKey: ["performance-summary"],
    queryFn: () => apiFetch("/api/performance/summary"),
  });

  const backtestMutation = useMutation({
    mutationFn: () =>
      apiFetch<BacktestReport>("/api/backtesting/run", {
        method: "POST",
        body: JSON.stringify({
          asset_id: assetId,
          horizon_minutes: horizon,
          model_algorithm: algorithm,
          payout_ratio: payoutRatio,
          confidence_threshold: 0.56,
          lookback_candles: 350,
        }),
      }),
    onSuccess: (data) => {
      setReport(data);
      addToast(`Walk-forward backtest completed for ${data.asset_symbol}`, "success");
    },
    onError: (err: any) => addToast(err.message || "Backtest failed", "error"),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Performance Analytics &amp; Walk-Forward Backtesting</h1>
          <p className="text-sm text-tm-muted">
            Live paper-forecast performance, dev mock runs, and historical backtests are strictly separated.
          </p>
        </div>

        {/* Separated Performance Scopes */}
        {summary && (
          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-tm-border bg-tm-card p-5">
              <p className="text-xs text-tm-muted">Live Paper-Forecast Performance</p>
              <p className="mt-2 text-2xl font-bold">
                {(summary.live_paper_performance.directional_accuracy * 100).toFixed(1)}%
              </p>
              <p className="text-xs text-tm-muted mt-1">
                {summary.live_paper_performance.evaluated} evaluated live forecasts
              </p>
            </div>
            <div className="rounded-xl border border-tm-border bg-tm-card p-5">
              <p className="text-xs text-tm-muted">Dev Mock Paper Performance (Isolated)</p>
              <p className="mt-2 text-2xl font-bold">
                {(summary.dev_mock_paper_performance.directional_accuracy * 100).toFixed(1)}%
              </p>
              <p className="text-xs text-tm-muted mt-1">
                {summary.dev_mock_paper_performance.evaluated} evaluated mock forecasts
              </p>
            </div>
            <div className="rounded-xl border border-tm-border bg-tm-card p-5">
              <p className="text-xs text-tm-muted">Historical Backtest Avg Accuracy</p>
              <p className="mt-2 text-2xl font-bold">
                {(summary.historical_backtest_summary.avg_directional_accuracy * 100).toFixed(1)}%
              </p>
              <p className="text-xs text-tm-muted mt-1">
                {summary.historical_backtest_summary.runs_completed} completed walk-forward runs
              </p>
            </div>
          </div>
        )}

        {/* Walk-Forward Backtest Runner */}
        <div className="rounded-xl border border-tm-border bg-tm-card p-6 space-y-4">
          <h2 className="text-lg font-semibold">Run Chronological Walk-Forward Backtest</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div>
              <label className="block text-xs text-tm-muted mb-1">Asset</label>
              <select
                value={assetId}
                onChange={(e) => setAssetId(Number(e.target.value))}
                className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm"
              >
                {assets.filter((a) => a.forecasting_enabled).map((a) => (
                  <option key={a.id} value={a.id}>{a.symbol}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-tm-muted mb-1">Horizon</label>
              <select
                value={horizon}
                onChange={(e) => setHorizon(Number(e.target.value))}
                className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm"
              >
                <option value={1}>1 Minute</option>
                <option value={2}>2 Minutes</option>
                <option value={5}>5 Minutes</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-tm-muted mb-1">Model</label>
              <select
                value={algorithm}
                onChange={(e) => setAlgorithm(e.target.value)}
                className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm"
              >
                <option value="xgboost">XGBoost</option>
                <option value="lightgbm">LightGBM</option>
                <option value="random_forest">Random Forest</option>
                <option value="logistic_regression">Logistic Regression</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-tm-muted mb-1">Payout Assumption</label>
              <input
                type="number"
                step="0.01"
                min="0.5"
                max="1.0"
                value={payoutRatio}
                onChange={(e) => setPayoutRatio(Number(e.target.value))}
                className="w-full rounded-lg border border-tm-border bg-tm-bg px-3 py-2 text-sm"
              />
            </div>
            <div className="flex items-end">
              <button
                onClick={() => backtestMutation.mutate()}
                disabled={backtestMutation.isPending}
                className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-tm-primary px-4 py-2 text-sm font-semibold text-white hover:bg-tm-primary/90 disabled:opacity-50"
              >
                <Play className="h-4 w-4" />
                {backtestMutation.isPending ? "Running..." : "Run Backtest"}
              </button>
            </div>
          </div>
        </div>

        {/* Backtest Report */}
        {report && (
          <div className="rounded-xl border border-tm-border bg-tm-card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-lg font-bold">
                Backtest Report #{report.run_id} — {report.asset_symbol} ({report.horizon_minutes}m, {report.model_algorithm})
              </h3>
              {report.is_mock_data && (
                <span className="rounded bg-tm-warn/15 px-2.5 py-1 text-xs font-medium text-tm-warn">
                  DEVELOPMENT MOCK DATASET
                </span>
              )}
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 text-sm">
              <div className="rounded-lg bg-tm-bg/60 p-4">
                <p className="text-xs text-tm-muted">Directional Accuracy</p>
                <p className="text-xl font-bold mt-1">{(report.directional_accuracy * 100).toFixed(2)}%</p>
              </div>
              <div className="rounded-lg bg-tm-bg/60 p-4">
                <p className="text-xs text-tm-muted">Brier Score / Log Loss</p>
                <p className="text-xl font-bold mt-1">{report.brier_score} / {report.log_loss}</p>
              </div>
              <div className="rounded-lg bg-tm-bg/60 p-4">
                <p className="text-xs text-tm-muted">Expected Value (per unit)</p>
                <p className="text-xl font-bold mt-1">{report.expected_value.toFixed(4)}</p>
              </div>
              <div className="rounded-lg bg-tm-bg/60 p-4">
                <p className="text-xs text-tm-muted">Max Simulated Drawdown</p>
                <p className="text-xl font-bold mt-1 text-tm-bear">{(report.max_drawdown * 100).toFixed(2)}%</p>
              </div>
            </div>

            <p className="text-xs text-tm-muted">{report.disclaimer}</p>
          </div>
        )}
      </div>
    </AppShell>
  );
}
