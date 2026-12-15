"""Candlestick Pattern Recognition Engine with historical predictive validation."""

from datetime import datetime
from typing import Any, Dict, List
import pandas as pd


def _candle_metrics(row: pd.Series) -> Dict[str, float]:
    o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
    rng = max(h - l, 1e-9)
    body = abs(c - o)
    upper_wick = h - max(o, c)
    lower_wick = min(o, c) - l
    return {
        "body": body,
        "range": rng,
        "body_ratio": round(body / rng, 4),
        "upper_wick_ratio": round(upper_wick / rng, 4),
        "lower_wick_ratio": round(lower_wick / rng, 4),
        "is_bull": c > o,
        "is_bear": c < o,
    }


def detect_candlestick_patterns(df: pd.DataFrame, lookback: int = 80) -> List[Dict[str, Any]]:
    """Detect single and multi-candle patterns and compute historical occurrence stats."""
    if len(df) < 5:
        return []

    work = df.tail(max(lookback, 20)).reset_index(drop=True)
    detected: List[Dict[str, Any]] = []
    pattern_stats: Dict[str, Dict[str, int]] = {}

    def record(idx: int, name: str, direction: str, m: Dict[str, float], strength: float):
        # Measure next-candle outcome in historical window (excluding last bar)
        stats = pattern_stats.setdefault(name, {"occurrences": 0, "wins": 0})
        stats["occurrences"] += 1
        confirmed = "unconfirmed"
        if idx + 1 < len(work):
            next_close = float(work.iloc[idx + 1]["close"])
            curr_close = float(work.iloc[idx]["close"])
            if direction == "bullish" and next_close > curr_close:
                stats["wins"] += 1
                confirmed = "confirmed"
            elif direction == "bearish" and next_close < curr_close:
                stats["wins"] += 1
                confirmed = "confirmed"

        detected.append(
            {
                "idx": idx,
                "pattern_name": name,
                "direction": direction,
                "timestamp": work.iloc[idx]["timestamp"],
                "body_ratio": m["body_ratio"],
                "upper_wick_ratio": m["upper_wick_ratio"],
                "lower_wick_ratio": m["lower_wick_ratio"],
                "strength_score": round(strength, 2),
                "confirmation_status": confirmed,
            }
        )

    for i in range(2, len(work)):
        c0 = work.iloc[i - 2]
        c1 = work.iloc[i - 1]
        c2 = work.iloc[i]

        m0 = _candle_metrics(c0)
        m1 = _candle_metrics(c1)
        m2 = _candle_metrics(c2)

        # Single candle patterns on c2
        if m2["body_ratio"] <= 0.1:
            record(i, "Doji", "neutral", m2, 0.55)
        elif m2["lower_wick_ratio"] >= 0.6 and m2["upper_wick_ratio"] <= 0.15 and m2["body_ratio"] <= 0.35:
            if float(c2["close"]) < float(c1["close"]):
                record(i, "Hammer", "bullish", m2, 0.72)
            else:
                record(i, "Hanging Man", "bearish", m2, 0.65)
        elif m2["upper_wick_ratio"] >= 0.6 and m2["lower_wick_ratio"] <= 0.15 and m2["body_ratio"] <= 0.35:
            if float(c2["close"]) < float(c1["close"]):
                record(i, "Inverted Hammer", "bullish", m2, 0.64)
            else:
                record(i, "Shooting Star", "bearish", m2, 0.72)
        elif m2["body_ratio"] >= 0.85:
            record(i, "Marubozu", "bullish" if m2["is_bull"] else "bearish", m2, 0.78)
        elif 0.1 < m2["body_ratio"] <= 0.3 and m2["upper_wick_ratio"] >= 0.25 and m2["lower_wick_ratio"] >= 0.25:
            record(i, "Spinning Top", "neutral", m2, 0.45)

        # Two-candle patterns (c1, c2)
        if m1["is_bear"] and m2["is_bull"] and float(c2["open"]) <= float(c1["close"]) and float(c2["close"]) >= float(c1["open"]):
            record(i, "Bullish Engulfing", "bullish", m2, 0.82)
        elif m1["is_bull"] and m2["is_bear"] and float(c2["open"]) >= float(c1["close"]) and float(c2["close"]) <= float(c1["open"]):
            record(i, "Bearish Engulfing", "bearish", m2, 0.82)

        if m1["is_bear"] and m2["is_bull"] and float(c2["open"]) > float(c1["close"]) and float(c2["close"]) < float(c1["open"]) and m2["body"] < m1["body"] * 0.6:
            record(i, "Bullish Harami", "bullish", m2, 0.66)
        elif m1["is_bull"] and m2["is_bear"] and float(c2["open"]) < float(c1["close"]) and float(c2["close"]) > float(c1["open"]) and m2["body"] < m1["body"] * 0.6:
            record(i, "Bearish Harami", "bearish", m2, 0.66)

        if m1["is_bear"] and m2["is_bull"] and float(c2["open"]) < float(c1["low"]) and float(c2["close"]) > (float(c1["open"]) + float(c1["close"])) / 2:
            record(i, "Piercing Pattern", "bullish", m2, 0.74)
        elif m1["is_bull"] and m2["is_bear"] and float(c2["open"]) > float(c1["high"]) and float(c2["close"]) < (float(c1["open"]) + float(c1["close"])) / 2:
            record(i, "Dark Cloud Cover", "bearish", m2, 0.74)

        if float(c2["high"]) <= float(c1["high"]) and float(c2["low"]) >= float(c1["low"]):
            record(i, "Inside Bar", "neutral", m2, 0.55)
        elif float(c2["high"]) > float(c1["high"]) and float(c2["low"]) < float(c1["low"]):
            record(i, "Outside Bar", "bullish" if m2["is_bull"] else "bearish", m2, 0.70)

        tol = m1["range"] * 0.05
        if abs(float(c1["high"]) - float(c2["high"])) <= tol and m1["is_bull"] and m2["is_bear"]:
            record(i, "Tweezer Top", "bearish", m2, 0.68)
        elif abs(float(c1["low"]) - float(c2["low"])) <= tol and m1["is_bear"] and m2["is_bull"]:
            record(i, "Tweezer Bottom", "bullish", m2, 0.68)

        # Three-candle patterns (c0, c1, c2)
        if m0["is_bear"] and m1["body_ratio"] < 0.35 and m2["is_bull"] and float(c2["close"]) > (float(c0["open"]) + float(c0["close"])) / 2:
            record(i, "Morning Star", "bullish", m2, 0.85)
        elif m0["is_bull"] and m1["body_ratio"] < 0.35 and m2["is_bear"] and float(c2["close"]) < (float(c0["open"]) + float(c0["close"])) / 2:
            record(i, "Evening Star", "bearish", m2, 0.85)

        if m0["is_bull"] and m1["is_bull"] and m2["is_bull"] and float(c2["close"]) > float(c1["close"]) > float(c0["close"]):
            record(i, "Three White Soldiers", "bullish", m2, 0.84)
        elif m0["is_bear"] and m1["is_bear"] and m2["is_bear"] and float(c2["close"]) < float(c1["close"]) < float(c0["close"]):
            record(i, "Three Black Crows", "bearish", m2, 0.84)

    # Attach historical occurrence stats & return most recent first
    for item in detected:
        st = pattern_stats[item["pattern_name"]]
        occ = st["occurrences"]
        item["occurrences"] = occ
        item["historical_win_rate"] = round(st["wins"] / occ, 4) if occ > 0 else None
        item.pop("idx", None)

    return list(reversed(detected))
