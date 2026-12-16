"use client";

import React, { useEffect, useRef } from "react";
import { createChart, ColorType, IChartApi, Time } from "lightweight-charts";
import type { Candle } from "@/types";

interface Props {
  candles: Candle[];
  height?: number;
  showEma9?: boolean;
  showEma21?: boolean;
}

function calcEma(values: number[], period: number): number[] {
  const k = 2 / (period + 1);
  const out: number[] = [];
  values.forEach((v, i) => {
    if (i === 0) out.push(v);
    else out.push(v * k + out[i - 1] * (1 - k));
  });
  return out;
}

export function CandlestickChart({
  candles,
  height = 420,
  showEma9 = true,
  showEma21 = true,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current || candles.length === 0) return;

    const chart: IChartApi = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#172033" },
        textColor: "#94A3B8",
      },
      grid: {
        vertLines: { color: "#1E293B" },
        horzLines: { color: "#1E293B" },
      },
      width: containerRef.current.clientWidth,
      height,
      localization: {
        timeFormatter: (time: number) =>
          new Date(time * 1000).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
            hour12: false,
          }),
      },
      timeScale: {
        timeVisible: true,
        secondsVisible: false,
        borderColor: "#263247",
        tickMarkFormatter: (time: number) =>
          new Date(time * 1000).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
            hour12: false,
          }),
      },
      rightPriceScale: {
        borderColor: "#263247",
      },
    });

    const candleSeries = chart.addCandlestickSeries({
      upColor: "#16A34A",
      downColor: "#EF4444",
      borderVisible: false,
      wickUpColor: "#16A34A",
      wickDownColor: "#EF4444",
    });

    const formatted = candles.map((c) => ({
      time: Math.floor(new Date(c.timestamp).getTime() / 1000) as Time,
      open: c.open,
      high: c.high,
      low: c.low,
      close: c.close,
    }));
    candleSeries.setData(formatted);

    const closes = candles.map((c) => c.close);
    if (showEma9) {
      const ema9 = calcEma(closes, 9);
      const s9 = chart.addLineSeries({ color: "#6366F1", lineWidth: 1, title: "EMA 9" });
      s9.setData(formatted.map((d, i) => ({ time: d.time, value: ema9[i] })));
    }
    if (showEma21) {
      const ema21 = calcEma(closes, 21);
      const s21 = chart.addLineSeries({ color: "#F59E0B", lineWidth: 1, title: "EMA 21" });
      s21.setData(formatted.map((d, i) => ({ time: d.time, value: ema21[i] })));
    }

    chart.timeScale().fitContent();

    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", handleResize);
    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
    };
  }, [candles, height, showEma9, showEma21]);

  if (candles.length === 0) {
    return (
      <div
        style={{ height }}
        className="flex items-center justify-center rounded-xl border border-tm-border bg-tm-card text-sm text-tm-muted"
      >
        No market candle data available for this asset.
      </div>
    );
  }

  return <div ref={containerRef} className="w-full rounded-xl overflow-hidden border border-tm-border" />;
}
