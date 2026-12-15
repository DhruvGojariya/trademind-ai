"""WebSocket endpoint for live market ticks and status streaming."""

import asyncio
from datetime import datetime, timezone
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.database import SessionLocal
from app.market_data.pipeline import market_pipeline
from app.models import Asset

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/market")
async def websocket_market_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            db = SessionLocal()
            try:
                assets = (
                    db.query(Asset)
                    .filter(Asset.is_active.is_(True), Asset.forecasting_enabled.is_(True))
                    .all()
                )
                payload = []
                for asset in assets:
                    provider = market_pipeline.select_provider(asset.symbol, is_otc=asset.is_otc)
                    if not provider:
                        continue
                    for t in provider.get_live_ticks([asset.symbol]):
                        payload.append(
                            {
                                "symbol": t.symbol,
                                "price": t.price,
                                "bid": t.bid,
                                "ask": t.ask,
                                "timestamp": t.timestamp.isoformat(),
                                "source": t.source,
                                "is_mock": t.is_mock,
                            }
                        )
            finally:
                db.close()

            await websocket.send_json(
                {
                    "type": "market_ticks",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "ticks": payload,
                }
            )
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return
