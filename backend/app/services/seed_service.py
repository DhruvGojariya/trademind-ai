"""Idempotent database seeding for initial roles, users, categories, assets, and models."""

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.market_data.mock_provider import MOCK_ASSET_CATALOG
from app.models import (
    AIModel,
    Asset,
    AssetCategory,
    DataProvider,
    ProviderAsset,
    Role,
    User,
)


def seed_initial_data(db: Session) -> None:
    # 1. Roles
    roles_map = {}
    for role_name, desc in [("user", "Standard Market Researcher"), ("admin", "Platform Administrator")]:
        role = db.query(Role).filter(Role.name == role_name).first()
        if not role:
            role = Role(name=role_name, description=desc)
            db.add(role)
            db.flush()
        roles_map[role_name] = role

    # 2. Default Users (development convenience)
    if not db.query(User).filter(User.email == "admin@trademind.ai").first():
        db.add(
            User(
                email="admin@trademind.ai",
                full_name="TradeMind Admin",
                hashed_password=get_password_hash("Admin123!"),
                role_id=roles_map["admin"].id,
                is_active=True,
                is_verified=True,
            )
        )
    if not db.query(User).filter(User.email == "researcher@trademind.ai").first():
        db.add(
            User(
                email="researcher@trademind.ai",
                full_name="Quant Researcher",
                hashed_password=get_password_hash("Research123!"),
                role_id=roles_map["user"].id,
                is_active=True,
                is_verified=True,
            )
        )

    # 3. Asset Categories
    categories_spec = [
        ("Forex", "forex", "Major and minor foreign exchange currency pairs"),
        ("Gold & Silver", "metals", "Precious metals spot markets"),
        ("Cryptocurrency", "crypto", "Digital assets and crypto pairs"),
        ("Commodities", "commodities", "Energy and commodity benchmarks"),
    ]
    cat_map = {}
    for name, slug, desc in categories_spec:
        cat = db.query(AssetCategory).filter(AssetCategory.slug == slug).first()
        if not cat:
            cat = AssetCategory(name=name, slug=slug, description=desc)
            db.add(cat)
            db.flush()
        cat_map[name] = cat

    # 4. Data Providers
    providers_spec = [
        ("twelve_data", "live", False, bool(settings.TWELVE_DATA_API_KEY), "healthy" if settings.TWELVE_DATA_API_KEY else "standby"),
        ("binance_public", "live", False, True, "standby"),
        ("mock_dev_provider", "mock", True, settings.ENABLE_MOCK_PROVIDER, "healthy" if settings.ENABLE_MOCK_PROVIDER else "disabled"),
    ]
    prov_map = {}
    for pname, ptype, is_mock, active, health in providers_spec:
        prov = db.query(DataProvider).filter(DataProvider.name == pname).first()
        if not prov:
            prov = DataProvider(
                name=pname,
                provider_type=ptype,
                is_mock=is_mock,
                is_active=active,
                health_status=health,
                last_heartbeat=datetime.now(timezone.utc),
            )
            db.add(prov)
            db.flush()
        prov_map[pname] = prov

    # 5. Assets
    for sym, meta in MOCK_ASSET_CATALOG.items():
        asset = db.query(Asset).filter(Asset.symbol == sym).first()
        if not asset:
            asset = Asset(
                symbol=sym,
                name=meta["name"],
                category_id=cat_map[meta["category"]].id,
                is_otc=False,
                is_active=True,
                forecasting_enabled=True,
                quote_precision=meta["prec"],
                typical_spread=meta["spread"],
                supported_horizons=[1, 2, 5],
                market_status="open",
            )
            db.add(asset)
            db.flush()
            db.add(
                ProviderAsset(
                    provider_id=prov_map["mock_dev_provider"].id,
                    asset_id=asset.id,
                    external_symbol=sym,
                    is_primary=True,
                    is_otc_authorized=False,
                )
            )

    # Unauthorized OTC example (demonstrates strict OTC protection: disabled until authorized feed exists)
    if not db.query(Asset).filter(Asset.symbol == "EUR/USD-OTC").first():
        db.add(
            Asset(
                symbol="EUR/USD-OTC",
                name="Euro / US Dollar (OTC - Unauthorized Feed)",
                category_id=cat_map["Forex"].id,
                is_otc=True,
                is_active=True,
                forecasting_enabled=False,
                quote_precision=5,
                typical_spread=0.00025,
                supported_horizons=[1, 2, 5],
                market_status="unavailable",
            )
        )

    # 6. AI Models (separate models for 1m, 2m, 5m)
    for horizon in (1, 2, 5):
        for algo in ("xgboost", "lightgbm", "random_forest", "logistic_regression"):
            mname = f"{algo}_{horizon}m"
            if not db.query(AIModel).filter(AIModel.name == mname).first():
                db.add(
                    AIModel(
                        name=mname,
                        algorithm=algo,
                        horizon_minutes=horizon,
                        is_active=(algo in ("xgboost", "lightgbm")),
                        description=f"{algo.upper()} directional probability model for {horizon}-minute expiry",
                    )
                )

    db.commit()
