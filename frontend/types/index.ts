export interface AssetCategory {
  id: number;
  name: string;
  slug: string;
  description: string;
}

export interface Asset {
  id: number;
  symbol: string;
  name: string;
  category_id: number;
  category_name?: string;
  is_otc: boolean;
  is_active: boolean;
  forecasting_enabled: boolean;
  quote_precision: number;
  typical_spread: number;
  supported_horizons: number[];
  market_status: string;
}

export interface Candle {
  timestamp: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number | null;
  tick_count: number;
  data_quality: string;
  is_mock: boolean;
}

export interface LiveTick {
  symbol: string;
  price: number;
  bid?: number | null;
  ask?: number | null;
  volume?: number | null;
  timestamp: string;
  source: string;
  data_quality: string;
  is_mock: boolean;
}

export interface Prediction {
  id: number;
  asset_id: number;
  symbol: string;
  category: string;
  horizon_minutes: number;
  direction: "UP" | "DOWN" | "NO_TRADE";
  prob_up: number;
  prob_down: number;
  prob_tie: number;
  calibrated_confidence: number;
  reference_price: number;
  model_version: string;
  data_source: string;
  data_quality: string;
  is_mock_data: boolean;
  decision_reason: string;
  technical_summary: Record<string, any>;
  prediction_timestamp: string;
  expiry_timestamp: string;
  actual_expiry_price?: number | null;
  outcome: string;
}

export interface BacktestReport {
  run_id: number;
  asset_symbol: string;
  horizon_minutes: number;
  model_algorithm: string;
  is_mock_data: boolean;
  total_signals: number;
  trade_signals: number;
  directional_accuracy: number;
  up_accuracy: number;
  down_accuracy: number;
  brier_score: number;
  log_loss: number;
  precision: number;
  recall: number;
  expected_value: number;
  max_drawdown: number;
  confusion_matrix: Record<string, number>;
  calibration_curve: Array<{ bin_prob: number; actual_freq: number }>;
  equity_curve: Array<{ step: number; timestamp: string; equity: number }>;
  disclaimer: string;
}

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_verified: boolean;
}
