"""Technical indicator, candlestick pattern, and feature store ORM models."""

from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IndicatorValue(Base):
    __tablename__ = "indicator_values"
    __table_args__ = (Index("ix_indicator_asset_tf_ts", "asset_id", "timeframe", "timestamp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    values: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CandlePattern(Base):
    __tablename__ = "candle_patterns"
    __table_args__ = (Index("ix_pattern_asset_tf_ts", "asset_id", "timeframe", "timestamp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    pattern_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)  # bullish, bearish, neutral
    strength_score: Mapped[float] = mapped_column(Float, nullable=False)
    confirmation_status: Mapped[str] = mapped_column(String(32), default="unconfirmed")
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class MarketFeature(Base):
    __tablename__ = "market_features"
    __table_args__ = (Index("ix_features_asset_tf_ts", "asset_id", "timeframe", "timestamp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    feature_version: Mapped[str] = mapped_column(String(32), default="v1")
    features: Mapped[dict] = mapped_column(JSON, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
