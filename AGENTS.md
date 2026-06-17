# AGENTS.md

## Stack

- **Backend**: FastAPI + SQLAlchemy + PostgreSQL (port 8000)
- **Frontend**: Next.js 14 + Tailwind + Recharts (port 3000)
- **Dev workflow**: Docker Compose for full stack; local dev requires Python 3.12 (not 3.14 — many wheels missing)

## Running the app

```bash
# Full stack (syncs CapitolExposed + House Disclosures on first start)
docker compose up --build

# Backend only (local Postgres required)
cd backend
cp .env.example .env
python -m scripts.migrate_add_columns
python -m scripts.sync_live --source capitol --limit 100
uvicorn app.main:app --reload

# Frontend only (requires backend on port 8000)
cd frontend
cp .env.example .env.local
npm run dev
```

## Key scripts

| Command | Location | Purpose |
|---------|----------|---------|
| `python -m scripts.migrate_add_columns` | backend/ | Add new DB columns (steps 1-18) |
| `python -m scripts.sync_live --source capitol --limit 100` | backend/ | Pull live CapitolTrades API |
| `python -m scripts.sync_live --source house --limit 75` | backend/ | Pull House Disclosure PDFs (pymupdf) |
| `python -m scripts.sync_live --source capitol_exposed --limit 500` | backend/ | Pull CapitolExposed API |
| `python -m scripts.seed_sector_mapping` | backend/ | Seed ticker→sector mapping table (~500 common tickers) |
| `python -m scripts.backfill_sectors` | backend/ | Enrich existing assets with sector data (local + Yahoo Finance) |
| `python -m scripts.rebuild_analytics_metrics` | backend/ | Rebuild denormalized metrics (avg_lag, transparency_score) for all individuals |
| `python -m scripts.verify_rebuild` | backend/ | Verify canonicalization rebuild consistency |
| `curl -X POST "http://localhost:8000/api/v1/ingestion/sync?source=capitol"` | backend/ | Trigger sync via API |
| `pytest tests/ -v` | backend/ | Run unit tests (no DB needed, pure analytics) |

## Docker startup behavior

The `backend` container runs this chain on every start:
```
python -m scripts.sync_live --source capitol --limit 100 || true && uvicorn app.main:app
```
The `|| true` means a failed CapitolTrades sync does not crash the container.

## Scheduler

APScheduler AsyncIOScheduler runs 3 recurring jobs:
- **CapitolExposed sync**: Every 6 hours, first run at startup, limit 500
- **House Disclosures sync**: Every 12 hours, limit 50, lookback 90 days
- **CapitolTrades sync**: Every 24 hours, limit 200

Scheduler settings in `app/config.py`:
- `SYNC_CAPITOL_EXPOSED_ENABLED` (default: true)
- `SYNC_CAPITOL_EXPOSED_HOURS` (default: 6)
- `SYNC_HOUSE_DISCLOSURES_ENABLED` (default: true)
- `SYNC_HOUSE_DISCLOSURES_HOURS` (default: 12)
- `SYNC_CAPITOL_TRADES_ENABLED` (default: true)
- `SYNC_CAPITOL_TRADES_HOURS` (default: 24)
- `SYNC_CHECK_ON_START` (default: true)

Scheduler failures never prevent the API from serving requests.

## Data sources

| Source | Status | Records | Primary | Authority | Notes |
|--------|--------|---------|---------|-----------|-------|
| CapitolExposed | Active | 500+ | Senate | Yes | Fresh, 0-1 day lag |
| House Disclosures | Active | 200+ | House | Yes | PDFs, pymupdf parser |
| CapitolTrades | Stale | 8000+ | Both | Yes | Last updated 2026-01-29 |
| SEC EDGAR | Limited | 2 | Both | Yes | Tim Cook, Satya Nadella |

Source hierarchy: `capitol_exposed` > `house_disclosure` > `capitol_trades` > `sec_edgar`

## Position inference

The platform uses disclosure-based position inference (not portfolio estimation):
- **InferredPosition**: Tracks likely exposure with 5-level status (VERY_LIKELY_ACTIVE, LIKELY_ACTIVE, UNCERTAIN, LIKELY_EXITED, PRESUMED_EXITED)
- **PositionEvidence**: Links each inference to source disclosures
- **Confidence score**: 0-100, computed from recency (+40), buy frequency (+30), sell activity (-30), latest signal (+20), persistence (+15)
- **Algorithm version**: v1.0

## Canonicalization

Two-source canonical linking with deterministic verification:
- **Fingerprint**: `SHA256(politician_slug:ticker:transaction_date:transaction_type:amount_min)`
- **Relaxed fingerprint**: `SHA256(politician_slug:ticker:transaction_date:transaction_type)` (excludes amount)
- **Scoring**: max 5.75 (politician_identity 1.0, asset_name 1.0, disclosure_date 1.0, amount_relationship 1.0, source_url 0.25, owner 0.5, disclosure_lag 0.5, source_hash 0.5)
- **Classification**: EXACT≥4.5, PROBABLE≥3.5, AMBIGUOUS≥2.5, NON_MATCH<2.5
- **Verification**: `POST /api/v1/system/verify-canonicalization` computes deterministic hash

## Source health monitoring

Source health service tracks freshness and alert levels:
- **OK**: Data fresh, no action needed
- **Warning**: Data getting stale, monitor closely
- **Critical**: Data stale, manual intervention needed
- **Informational**: External issue, not blocking

Alert thresholds:
- CapitolExposed: 24h warning, 72h critical
- House Disclosure: 72h warning, 168h critical
- CapitolTrades: 168h informational

## API prefix

All endpoints are under `/api/v1` (e.g., `/api/v1/trades`, `/api/v1/politicians/nancy-pelosi/positions`).

## CI

- **Backend CI**: seeds DB, then runs a FastAPI smoke test (`TestClient` health check)
- **Frontend CI**: `npm install && npm run build` (no lint/typecheck configured)

## Environment variables

- `DATABASE_URL`: PostgreSQL connection string
- `SEC_USER_AGENT`: Required for SEC EDGAR (per their policy, use real email)
- `NEXT_PUBLIC_API_URL`: Browser-side frontend API URL (set to `http://localhost:8000/api/v1` locally)

## Directories

- `backend/app/api/v1/` — REST endpoints
- `backend/app/services/` — Business logic (position_inference_engine.py, sync_service.py, trade_service.py, sector_enrichment.py, canonicalization_service.py, source_health_service.py, ingestion_scheduler.py)
- `backend/app/analytics/` — Pure analytics (lag, performance, portfolio)
- `backend/app/ingestion/` — ETL pipeline + source adapters
- `backend/app/ingestion/sources/` — Data sources (capitol_trades.py, house_disclosure.py, capitol_exposed.py, sec_edgar.py)
- `backend/scripts/` — seed.py, sync_live.py, migrate_add_columns.py, verify_rebuild.py
- `frontend/src/app/` — Next.js 14 App Router pages

## Operational runbook

See `docs/operations/runbook.md` for production operations guide.
