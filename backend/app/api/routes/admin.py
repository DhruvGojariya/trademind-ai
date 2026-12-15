"""Admin Panel and Notification routes."""

from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.cache import cache
from app.core.config import settings
from app.core.database import get_db
from app.market_data.pipeline import market_pipeline
from app.models import (
    AIModel,
    Asset,
    AuditLog,
    DataProvider,
    ModelTrainingJob,
    ModelVersion,
    Notification,
    Role,
    SystemLog,
    User,
)
from app.schemas.auth import UserAdminUpdate, UserOut
from app.services.prediction_service import get_asset_candles
from ml.training.trainer import train_and_evaluate_model

router = APIRouter(tags=["Admin & Notifications"])


@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db)):
    rows = db.query(Notification).order_by(Notification.created_at.desc()).limit(30).all()
    return [
        {
            "id": n.id,
            "category": n.category,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.get("/admin/users", response_model=List[UserOut])
def admin_list_users(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.id).all()
    return [
        UserOut(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            role=u.role.name if u.role else "user",
            is_active=u.is_active,
            is_verified=u.is_verified,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.patch("/admin/users/{user_id}")
def admin_update_user(
    user_id: int,
    payload: UserAdminUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.role_name:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if not role:
            raise HTTPException(status_code=400, detail="Invalid role")
        user.role_id = role.id
    db.add(AuditLog(user_id=admin.id, action="admin.update_user", resource=f"users/{user_id}"))
    db.commit()
    return {"status": "updated"}


@router.patch("/admin/assets/{asset_id}/toggle")
def admin_toggle_asset(
    asset_id: int,
    forecasting_enabled: bool,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    if asset.is_otc and forecasting_enabled:
        raise HTTPException(status_code=400, detail="Cannot enable OTC forecasting without an authorized data source")
    asset.forecasting_enabled = forecasting_enabled
    db.add(AuditLog(user_id=admin.id, action="admin.toggle_asset", resource=f"assets/{asset_id}"))
    db.commit()
    return {"asset_id": asset.id, "forecasting_enabled": asset.forecasting_enabled}


@router.get("/admin/providers")
def admin_providers(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    statuses = {s.name: s for s in market_pipeline.get_provider_statuses()}
    rows = db.query(DataProvider).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "provider_type": p.provider_type,
            "is_mock": p.is_mock,
            "is_active": p.is_active,
            "health_status": "healthy" if (statuses.get(p.name) and statuses[p.name].healthy) else "standby",
            "message": statuses[p.name].message if p.name in statuses else p.health_status,
        }
        for p in rows
    ]


@router.get("/admin/models")
def admin_models(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    models = db.query(AIModel).order_by(AIModel.horizon_minutes, AIModel.id).all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "algorithm": m.algorithm,
            "horizon_minutes": m.horizon_minutes,
            "is_active": m.is_active,
            "versions": [
                {
                    "id": v.id,
                    "version_tag": v.version_tag,
                    "is_approved": v.is_approved,
                    "is_production": v.is_production,
                    "validation_metrics": v.validation_metrics,
                    "trained_at": v.trained_at,
                }
                for v in m.versions
            ],
        }
        for m in models
    ]


@router.post("/admin/models/train")
def admin_train_model(
    asset_id: int,
    horizon_minutes: int = 1,
    algorithm: str = "xgboost",
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    _, df, _ = get_asset_candles(asset, timeframe="1m", limit=400)
    if df.empty:
        raise HTTPException(status_code=400, detail="No training data available for asset")

    ai_model = db.query(AIModel).filter(AIModel.name == f"{algorithm}_{horizon_minutes}m").first()
    if not ai_model:
        raise HTTPException(status_code=404, detail="Model definition not found")

    job = ModelTrainingJob(
        model_id=ai_model.id,
        status="running",
        started_at=datetime.now(timezone.utc),
        config={"asset": asset.symbol, "horizon": horizon_minutes, "algorithm": algorithm},
    )
    db.add(job)
    db.flush()

    res = train_and_evaluate_model(
        df=df,
        horizon_minutes=horizon_minutes,
        algorithm=algorithm,
        category=asset.category.name if asset.category else "Forex",
        spread=asset.typical_spread,
        models_dir=settings.ML_MODELS_DIR,
    )

    mv = ModelVersion(
        model_id=ai_model.id,
        version_tag=res["version_tag"],
        artifact_path=res["artifact_path"],
        calibration_method=res["calibration_method"],
        validation_metrics=res["metrics"],
        is_approved=True,
        is_production=True,
    )
    db.add(mv)
    job.status = "completed"
    job.metrics = res["metrics"]
    job.completed_at = datetime.now(timezone.utc)
    db.add(AuditLog(user_id=admin.id, action="admin.train_model", resource=ai_model.name, details=res["metrics"]))
    db.commit()
    return {"job_id": job.id, "version_tag": res["version_tag"], "metrics": res["metrics"]}


@router.get("/admin/system")
def admin_system_status(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    logs = db.query(SystemLog).order_by(SystemLog.created_at.desc()).limit(20).all()
    return {
        "api": "healthy",
        "database": "healthy",
        "cache": cache.health(),
        "environment": settings.ENVIRONMENT,
        "recent_logs": [
            {"id": l.id, "level": l.level, "component": l.component, "message": l.message, "created_at": l.created_at}
            for l in logs
        ],
    }
