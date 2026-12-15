"""Pytest configuration and isolated test database fixture."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(PROJECT_DIR))

os.environ["DATABASE_URL"] = f"sqlite:///{BACKEND_DIR / 'test_trademind.db'}"
os.environ["USE_IN_MEMORY_CACHE"] = "true"
os.environ["ENABLE_MOCK_PROVIDER"] = "true"
os.environ["TWELVE_DATA_API_KEY"] = ""

from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.services.seed_service import seed_initial_data


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield
    test_db = BACKEND_DIR / "test_trademind.db"
    if test_db.exists():
        test_db.unlink()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
