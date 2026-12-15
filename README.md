# TradeMind AI — Multi-Asset Market Analysis & Forecasting Platform

TradeMind AI is an independent quantitative market research and paper-forecasting platform supporting 1-minute, 2-minute, and 5-minute directional probability estimation across Forex, Gold & Silver, Cryptocurrency, and Commodities.

> **Disclaimer:** TradeMind AI is a research and paper-forecasting platform only. It does not execute real-money trades, connect to broker accounts, or guarantee future market outcomes.

## Architecture

- **Frontend:** Next.js 15 (App Router), React, TypeScript, Tailwind CSS, TradingView Lightweight Charts, TanStack Query, Zustand, Lucide Icons.
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic migrations, JWT + RBAC authentication, WebSockets.
- **ML & Quant Engine:** Pandas, NumPy, Scikit-learn, XGBoost, LightGBM, Platt probability calibration, chronological walk-forward backtesting.
- **Database & Infrastructure:** PostgreSQL + TimescaleDB, Redis, Celery, Docker Compose (with zero-dependency SQLite + in-memory cache fallback for local development).

## Local Quickstart

### 1. Backend
```bash
cd trademind-ai/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=.:.. alembic upgrade head
PYTHONPATH=.:.. uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### 2. Frontend
```bash
cd trademind-ai/frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Docker Compose (PostgreSQL + TimescaleDB + Redis + Celery)
```bash
cd trademind-ai
cp .env.example .env
docker compose up --build
```

## Demo Credentials (Development Seed)
- **Researcher:** `researcher@trademind.ai` / `Research123!`
- **Admin:** `admin@trademind.ai` / `Admin123!`

## Running Automated Tests
```bash
# Backend & ML Tests
cd trademind-ai/backend
PYTHONPATH=.:.. .venv/bin/pytest -v

# Frontend Tests & Production Build
cd trademind-ai/frontend
npm test && npm run build
```
