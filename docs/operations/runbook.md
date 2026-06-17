# Production Operations Runbook

## Quick Reference

| Service | Port | Health Check |
|---------|------|--------------|
| Backend API | 8000 | `GET /api/v1/health` |
| Frontend | 3000 | `GET /` |
| PostgreSQL | 5432 | `pg_isready` |

## Starting Services

```bash
# Full stack
docker compose up --build

# Backend only (local Postgres)
cd backend && uvicorn app.main:app --reload

# Frontend only (requires backend)
cd frontend && npm run dev
```

## Scheduler

APScheduler runs 3 recurring sync jobs automatically:

| Job | Interval | Source | Limit |
|-----|----------|--------|-------|
| CapitolExposed | 6 hours | Senate disclosures | 500 |
| House Disclosures | 12 hours | House PDFs | 50 |
| CapitolTrades | 24 hours | CapitolTrades API | 200 |

Check scheduler status:
```bash
curl -s http://localhost:8000/api/v1/system/ingestion-metrics \
  -H "X-API-Key: admin-key" | jq .scheduler_status
```

## Source Health Monitoring

Alert levels: `ok` → `warning` → `critical` → `informational`

| Source | Warning Threshold | Critical Threshold | Notes |
|--------|-------------------|-------------------|-------|
| CapitolExposed | 24 hours | 72 hours | Primary Senate source |
| House Disclosure | 72 hours | 168 hours | PDF parsing, slower |
| CapitolTrades | N/A | N/A | Informational only (stale) |

Check health:
```bash
curl -s http://localhost:8000/api/v1/system/ingestion-metrics \
  -H "X-API-Key: admin-key" | jq .source_health
```

## Manual Sync

```bash
# CapitolExposed (Senate, fresh)
curl -X POST "http://localhost:8000/api/v1/ingestion/sync?source=capitol_exposed&limit=500"

# House Disclosures (House, PDFs)
curl -X POST "http://localhost:8000/api/v1/ingestion/sync?source=house&limit=75"

# CapitolTrades (both chambers, stale)
curl -X POST "http://localhost:8000/api/v1/ingestion/sync?source=capitol&limit=200"
```

## Canonicalization Verification

```bash
# CLI verification
cd backend && python -m scripts.verify_rebuild

# API verification (deterministic hash comparison)
curl -X POST http://localhost:8000/api/v1/system/verify-canonicalization \
  -H "X-API-Key: admin-key"
```

## Database Migrations

```bash
cd backend && python -m scripts.migrate_add_columns
```

Current steps: 1-18 (source_coverage health columns added in step 18).

## Troubleshooting

### Backend won't start
- Check PostgreSQL connection: `pg_isready -h localhost -p 5432`
- Check DATABASE_URL in `.env`
- Run migrations: `python -m scripts.migrate_add_columns`

### Sync returns 0 records
- CapitolTrades: API stale (last update 2026-01-29), informational alert
- House Disclosure: pymupdf parser working, check logs for PDF errors
- CapitolExposed: Check API endpoint is reachable

### Scheduler not running
- Check logs: `docker compose logs backend | grep "Scheduler"`
- Verify APScheduler installed: `pip show apscheduler`
- Restart backend container

### Canonicalization tests failing
- Run locally: `cd backend && python -m pytest tests/ -v`
- All 14 tests should pass

## Monitoring Endpoints

| Endpoint | Auth | Description |
|----------|------|-------------|
| `GET /api/v1/health` | None | Health check |
| `GET /api/v1/system/ingestion-metrics` | X-API-Key | Full ingestion metrics + scheduler status |
| `POST /api/v1/system/verify-canonicalization` | X-API-Key | Deterministic rebuild verification |

## Key Files

| File | Purpose |
|------|---------|
| `app/services/ingestion_scheduler.py` | APScheduler job definitions |
| `app/services/source_health_service.py` | Alert levels, staleness detection |
| `app/services/sync_service.py` | Live sync orchestration |
| `app/services/canonicalization_service.py` | Canonical linking, rebuild, verification |
| `app/api/v1/ingestion_metrics.py` | Metrics + verification endpoints |
| `scripts/verify_rebuild.py` | CLI rebuild verification |
| `scripts/migrate_add_columns.py` | Schema migrations (steps 1-18) |
