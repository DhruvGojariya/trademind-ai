"""Asset discovery and favourites routes."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Asset, AssetCategory, User, UserFavourite
from app.schemas.market import AssetCategoryOut, AssetOut

router = APIRouter(prefix="/assets", tags=["Assets"])


@router.get("/categories", response_model=List[AssetCategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(AssetCategory).order_by(AssetCategory.id).all()


@router.get("", response_model=List[AssetOut])
def list_assets(
    category: Optional[str] = None,
    search: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    q = db.query(Asset).join(AssetCategory)
    if active_only:
        q = q.filter(Asset.is_active.is_(True))
    if category:
        q = q.filter(AssetCategory.slug == category)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((Asset.symbol.ilike(like)) | (Asset.name.ilike(like)))
    rows = q.order_by(Asset.id).all()
    return [
        AssetOut(
            id=a.id,
            symbol=a.symbol,
            name=a.name,
            category_id=a.category_id,
            category_name=a.category.name if a.category else None,
            is_otc=a.is_otc,
            is_active=a.is_active,
            forecasting_enabled=a.forecasting_enabled,
            quote_precision=a.quote_precision,
            typical_spread=a.typical_spread,
            supported_horizons=a.supported_horizons,
            market_status=a.market_status,
        )
        for a in rows
    ]


@router.get("/{asset_id}", response_model=AssetOut)
def get_asset(asset_id: int, db: Session = Depends(get_db)):
    a = db.query(Asset).filter(Asset.id == asset_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Asset not found")
    return AssetOut(
        id=a.id,
        symbol=a.symbol,
        name=a.name,
        category_id=a.category_id,
        category_name=a.category.name if a.category else None,
        is_otc=a.is_otc,
        is_active=a.is_active,
        forecasting_enabled=a.forecasting_enabled,
        quote_precision=a.quote_precision,
        typical_spread=a.typical_spread,
        supported_horizons=a.supported_horizons,
        market_status=a.market_status,
    )


@router.post("/{asset_id}/favourite")
def toggle_favourite(
    asset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fav = (
        db.query(UserFavourite)
        .filter(UserFavourite.user_id == current_user.id, UserFavourite.asset_id == asset_id)
        .first()
    )
    if fav:
        db.delete(fav)
        db.commit()
        return {"favourited": False}
    db.add(UserFavourite(user_id=current_user.id, asset_id=asset_id))
    db.commit()
    return {"favourited": True}
