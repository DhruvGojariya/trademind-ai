"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import type { Prediction } from "@/types";

export default function HistoryPage() {
  const [horizonFilter, setHorizonFilter] = useState<string>("all");
  const [outcomeFilter, setOutcomeFilter] = useState<string>("all");
  const [search, setSearch] = useState("");

  const queryParams = new URLSearchParams({ limit: "100" });
  if (horizonFilter !== "all") queryParams.set("horizon", horizonFilter);
  if (outcomeFilter !== "all") queryParams.set("outcome", outcomeFilter);

  const { data: rows = [], isLoading } = useQuery<Prediction[]>({
    queryKey: ["prediction-history", horizonFilter, outcomeFilter],
    queryFn: () => apiFetch(`/api/predictions/history?${queryParams.toString()}`),
  });

  const filtered = rows.filter(
    (r) =>
      r.symbol.toLowerCase().includes(search.toLowerCase()) ||
      r.category.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Prediction History</h1>
          <p className="text-sm text-tm-muted">
            Auditable log of generated probabilistic forecasts, model versions, and expiry outcomes.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <input
            type="text"
            placeholder="Filter by symbol or category..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="rounded-lg border border-tm-border bg-tm-card px-3 py-2 text-sm text-tm-text min-w-[220px]"
          />
          <select
            value={horizonFilter}
            onChange={(e) => setHorizonFilter(e.target.value)}
            className="rounded-lg border border-tm-border bg-tm-card px-3 py-2 text-sm text-tm-text"
          >
            <option value="all">All Horizons</option>
            <option value="1">1 Minute</option>
            <option value="2">2 Minutes</option>
            <option value="5">5 Minutes</option>
          </select>
          <select
            value={outcomeFilter}
            onChange={(e) => setOutcomeFilter(e.target.value)}
            className="rounded-lg border border-tm-border bg-tm-card px-3 py-2 text-sm text-tm-text"
          >
            <option value="all">All Outcomes</option>
            <option value="CORRECT">CORRECT</option>
            <option value="INCORRECT">INCORRECT</option>
            <option value="TIE">TIE</option>
            <option value="PENDING">PENDING</option>
            <option value="NO_TRADE">NO TRADE</option>
          </select>
        </div>

        <div className="rounded-xl border border-tm-border bg-tm-card overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-tm-border text-tm-muted bg-tm-sidebar/50">
                <th className="p-3">Asset</th>
                <th className="p-3">Category</th>
                <th className="p-3">Horizon</th>
                <th className="p-3">Window</th>
                <th className="p-3">Direction</th>
                <th className="p-3">UP Prob</th>
                <th className="p-3">DOWN Prob</th>
                <th className="p-3">Ref Price</th>
                <th className="p-3">Expiry Price</th>
                <th className="p-3">Outcome</th>
                <th className="p-3">Model</th>
                <th className="p-3">Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-tm-border/60">
              {isLoading ? (
                <tr>
                  <td colSpan={11} className="p-6 text-center text-tm-muted">Loading prediction history...</td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={11} className="p-6 text-center text-tm-muted">No matching prediction records found.</td>
                </tr>
              ) : (
                filtered.map((p) => (
                  <tr key={p.id} className="hover:bg-tm-bg/40">
                    <td className="p-3 font-semibold">{p.symbol}</td>
                    <td className="p-3 text-tm-muted">{p.category}</td>
                    <td className="p-3">{p.horizon_minutes}m</td>
                    <td className="p-3 font-mono text-tm-muted">
                      {new Date(new Date(p.expiry_timestamp).getTime() - p.horizon_minutes * 60_000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false })}
                      {" → "}
                      {new Date(p.expiry_timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false })}
                    </td>
                    <td className="p-3 font-semibold">{p.direction}</td>
                    <td className="p-3 font-mono">{(p.prob_up * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono">{(p.prob_down * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono">{p.reference_price}</td>
                    <td className="p-3 font-mono">{p.actual_expiry_price ?? "—"}</td>
                    <td className="p-3">
                      <span
                        className={`rounded px-2 py-0.5 font-medium ${
                          p.outcome === "CORRECT"
                            ? "bg-tm-bull/15 text-tm-bull"
                            : p.outcome === "INCORRECT"
                            ? "bg-tm-bear/15 text-tm-bear"
                            : "bg-tm-warn/15 text-tm-warn"
                        }`}
                      >
                        {p.outcome}
                      </span>
                    </td>
                    <td className="p-3 text-tm-muted">{p.model_version}</td>
                    <td className="p-3 text-tm-muted">
                      {p.data_source} {p.is_mock_data ? "(MOCK)" : ""}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
