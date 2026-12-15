"""Technical Analysis Engine: Trend, Momentum, Volatility, Volume, and Price Action."""

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd


def compute_ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def compute_macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    ema_fast = compute_ema(close, fast)
    ema_slow = compute_ema(close, slow)
    macd_line = ema_fast - ema_slow
    signal_line = compute_ema(macd_line, signal)
    hist = macd_line - signal_line
    return pd.DataFrame({"macd": macd_line, "macd_signal": signal_line, "macd_hist": hist})


def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift(1)).abs()
    low_close = (df["low"] - df["close"].shift(1)).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean().bfill()


def compute_bollinger_bands(close: pd.Series, period: int = 20, std_mult: float = 2.0) -> pd.DataFrame:
    mid = close.rolling(period, min_periods=1).mean()
    std = close.rolling(period, min_periods=1).std().fillna(0.0)
    upper = mid + std_mult * std
    lower = mid - std_mult * std
    width = (upper - lower) / mid.replace(0, np.nan)
    return pd.DataFrame(
        {"bb_upper": upper, "bb_middle": mid, "bb_lower": lower, "bb_width": width.fillna(0.0)}
    )


def compute_stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> pd.DataFrame:
    low_min = df["low"].rolling(k_period, min_periods=1).min()
    high_max = df["high"].rolling(k_period, min_periods=1).max()
    denom = (high_max - low_min).replace(0, np.nan)
    k = 100.0 * (df["close"] - low_min) / denom
    k = k.fillna(50.0)
    d = k.rolling(d_period, min_periods=1).mean()
    return pd.DataFrame({"stoch_k": k, "stoch_d": d})


def compute_stoch_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    rsi = compute_rsi(close, period)
    min_rsi = rsi.rolling(period, min_periods=1).min()
    max_rsi = rsi.rolling(period, min_periods=1).max()
    denom = (max_rsi - min_rsi).replace(0, np.nan)
    return (100.0 * (rsi - min_rsi) / denom).fillna(50.0)


def compute_adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    up_move = df["high"].diff()
    down_move = -df["low"].diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    atr = compute_atr(df, period).replace(0, np.nan)
    plus_di = 100.0 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr
    minus_di = 100.0 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr
    dx = 100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = dx.ewm(alpha=1 / period, adjust=False).mean().fillna(20.0)
    return pd.DataFrame({"adx": adx, "plus_di": plus_di.fillna(20.0), "minus_di": minus_di.fillna(20.0)})


def compute_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
    atr = compute_atr(df, period)
    hl2 = (df["high"] + df["low"]) / 2.0
    upper_band = hl2 + multiplier * atr
    lower_band = hl2 - multiplier * atr
    direction = np.ones(len(df), dtype=int)
    supertrend = np.zeros(len(df), dtype=float)

    for i in range(len(df)):
        if i == 0:
            supertrend[i] = lower_band.iloc[i]
            continue
        if df["close"].iloc[i] > upper_band.iloc[i - 1]:
            direction[i] = 1
        elif df["close"].iloc[i] < lower_band.iloc[i - 1]:
            direction[i] = -1
        else:
            direction[i] = direction[i - 1]
        supertrend[i] = lower_band.iloc[i] if direction[i] == 1 else upper_band.iloc[i]

    return pd.DataFrame(
        {"supertrend": supertrend, "supertrend_dir": direction},
        index=df.index,
    )


def compute_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute full technical indicator suite on an OHLC(V) DataFrame."""
    out = df.copy()
    close = out["close"]

    for p in (9, 21, 50, 100, 200):
        out[f"ema_{p}"] = compute_ema(close, p)

    out["rsi_14"] = compute_rsi(close, 14)
    out["roc_10"] = close.pct_change(10).fillna(0.0) * 100.0
    out["atr_14"] = compute_atr(out, 14)
    out["hist_vol_20"] = close.pct_change().rolling(20, min_periods=2).std().fillna(0.0) * np.sqrt(252)

    macd_df = compute_macd(close)
    bb_df = compute_bollinger_bands(close)
    stoch_df = compute_stochastic(out)
    adx_df = compute_adx(out)
    st_df = compute_supertrend(out)
    out["stoch_rsi"] = compute_stoch_rsi(close, 14)

    out = pd.concat([out, macd_df, bb_df, stoch_df, adx_df, st_df], axis=1)

    # Volume indicators ONLY when valid non-null volume exists
    if "volume" in out.columns and out["volume"].notna().any():
        vol = out["volume"].fillna(0.0)
        out["volume_sma_20"] = vol.rolling(20, min_periods=1).mean()
        direction = np.sign(close.diff().fillna(0.0))
        out["obv"] = (direction * vol).cumsum()
    else:
        out["volume_sma_20"] = np.nan
        out["obv"] = np.nan

    return out


def analyze_price_action(df: pd.DataFrame) -> Dict[str, Any]:
    """Detect Higher Highs/Lows, Support/Resistance, Breakouts, and Trend Regime."""
    if len(df) < 20:
        return {
            "trend": "neutral",
            "strength": 0.0,
            "support_levels": [],
            "resistance_levels": [],
            "price_action_signals": [],
            "volatility_regime": "normal",
        }

    ind = compute_all_indicators(df)
    recent = ind.tail(30)
    last = ind.iloc[-1]

    # Swing highs/lows
    highs = recent["high"].values
    lows = recent["low"].values
    signals: List[str] = []

    if len(highs) >= 6:
        if highs[-1] > highs[-4] and lows[-1] > lows[-4]:
            signals.extend(["Higher High", "Higher Low"])
        elif highs[-1] < highs[-4] and lows[-1] < lows[-4]:
            signals.extend(["Lower High", "Lower Low"])

    # Support & Resistance via recent local extrema
    support_levels = sorted(set(round(float(v), 5) for v in recent["low"].nsmallest(3).tolist()))
    resistance_levels = sorted(set(round(float(v), 5) for v in recent["high"].nlargest(3).tolist()))

    prev_res = float(recent["high"].iloc[:-1].max())
    prev_sup = float(recent["low"].iloc[:-1].min())
    close_val = float(last["close"])
    open_val = float(last["open"])

    if close_val > prev_res:
        signals.append("Bullish Breakout")
    elif float(last["high"]) > prev_res and close_val < prev_res:
        signals.append("False Breakout (Bearish Rejection)")

    if close_val < prev_sup:
        signals.append("Bearish Breakdown")
    elif float(last["low"]) < prev_sup and close_val > prev_sup:
        signals.append("False Breakdown (Bullish Rejection)")

    # Trend classification
    ema9 = float(last["ema_9"])
    ema21 = float(last["ema_21"])
    ema50 = float(last["ema_50"])
    adx = float(last["adx"])

    if ema9 > ema21 > ema50 and adx >= 20:
        trend = "bullish"
    elif ema9 < ema21 < ema50 and adx >= 20:
        trend = "bearish"
    elif adx < 18:
        trend = "ranging"
        signals.append("Range Consolidation")
    else:
        trend = "bullish" if ema9 > ema21 else "bearish"

    # Reversal check
    if len(ind) >= 3:
        prev_st = int(ind["supertrend_dir"].iloc[-2])
        curr_st = int(last["supertrend_dir"])
        if prev_st != curr_st:
            signals.append("Trend Reversal (Supertrend Flip)")

    # Volatility regime
    atr_ratio = float(last["atr_14"]) / max(close_val, 1e-9)
    if atr_ratio > 0.015:
        vol_regime = "high"
    elif atr_ratio < 0.002:
        vol_regime = "low"
    else:
        vol_regime = "normal"

    return {
        "trend": trend,
        "strength": round(min(100.0, adx * 1.5), 2),
        "support_levels": support_levels,
        "resistance_levels": resistance_levels,
        "price_action_signals": signals,
        "volatility_regime": vol_regime,
    }
