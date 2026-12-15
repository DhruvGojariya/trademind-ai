# Deployment Guide

## Production Stack
`docker-compose.yml` provisions:
1. `postgres` (`timescale/timescaledb:latest-pg16`) with `init-timescale.sql`
2. `redis` (`redis:7-alpine`) for caching and Celery broker/backend
3. `backend` (FastAPI + Alembic auto-migration)
4. `celery_worker` (async model training and expiry evaluation)
5. `frontend` (Next.js production build)

## Environment Checklist
- Set a strong 64+ character `SECRET_KEY` in `.env`
- Set `ENVIRONMENT=production`, `DEBUG=false`, `ENABLE_MOCK_PROVIDER=false`
- Configure `DATABASE_URL` to PostgreSQL/TimescaleDB and `USE_IN_MEMORY_CACHE=false`
- Configure `TWELVE_DATA_API_KEY` / `BINANCE_API_KEY` for live market feeds
- Restrict `CORS_ORIGINS` to your production domain(s)
