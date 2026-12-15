"""ML pipeline, leakage-free chronological training, prediction, and backtesting tests."""

import pandas as pd

from app.backtesting.engine import run_walk_forward_backtest
from app.market_data.mock_provider import MockMarketDataProvider
from ml.features.pipeline import FEATURE_COLUMNS, build_features, create_horizon_labels
from ml.training.trainer import train_and_evaluate_model


def test_ml_chronological_training_and_calibration(tmp_path):
    provider = MockMarketDataProvider()
    candles = provider.get_historical_candles("EUR/USD", timeframe="1m", limit=350)
    df = pd.DataFrame(
        [
            {"timestamp": c.timestamp, "open": c.open, "high": c.high, "low": c.low, "close": c.close, "volume": c.volume}
            for c in candles
        ]
    )

    feats = build_features(df, category="Forex")
    assert list(feats.columns) == FEATURE_COLUMNS
    assert not feats.isna().any().any()

    labels, mask = create_horizon_labels(df, horizon_steps=1, spread=0.00012)
    assert len(labels) == len(df)
    assert mask.sum() > 200

    res = train_and_evaluate_model(
        df=df,
        horizon_minutes=1,
        algorithm="xgboost",
        category="Forex",
        models_dir=str(tmp_path),
    )
    assert 0.0 <= res["metrics"]["out_of_sample_accuracy"] <= 1.0
    assert 0.0 <= res["metrics"]["brier_score"] <= 1.0


def test_prediction_api_and_otc_safety(client):
    assets_resp = client.get("/api/assets")
    assert assets_resp.status_code == 200
    assets = assets_resp.json()
    eur = next(a for a in assets if a["symbol"] == "EUR/USD")
    otc = next(a for a in assets if a["symbol"] == "EUR/USD-OTC")

    # Generate 1m prediction on EUR/USD
    pred_resp = client.post("/api/predictions/generate", json={"asset_id": eur["id"], "horizon_minutes": 1})
    assert pred_resp.status_code == 200, pred_resp.text
    pred = pred_resp.json()
    assert pred["direction"] in ("UP", "DOWN", "NO_TRADE")
    assert abs((pred["prob_up"] + pred["prob_down"] + pred["prob_tie"]) - 1.0) < 0.02
    assert pred["is_mock_data"] is True

    # Unauthorized OTC asset MUST return NO_TRADE
    otc_resp = client.post("/api/predictions/generate", json={"asset_id": otc["id"], "horizon_minutes": 1})
    assert otc_resp.status_code == 200
    assert otc_resp.json()["direction"] == "NO_TRADE"


def test_walk_forward_backtest_api(client):
    assets = client.get("/api/assets").json()
    eur = next(a for a in assets if a["symbol"] == "EUR/USD")

    bt = client.post(
        "/api/backtesting/run",
        json={
            "asset_id": eur["id"],
            "horizon_minutes": 1,
            "model_algorithm": "lightgbm",
            "payout_ratio": 0.82,
            "confidence_threshold": 0.55,
            "lookback_candles": 300,
        },
    )
    assert bt.status_code == 200, bt.text
    data = bt.json()
    assert data["total_signals"] > 0
    assert "brier_score" in data
    assert "equity_curve" in data
    assert "not a guarantee" in data["disclaimer"].lower()
