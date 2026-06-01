# AGENTS.md

## Stack

- **Backend**: FastAPI + SQLAlchemy + PostgreSQL (port 8000)
- **Frontend**: Next.js 14 + Tailwind + Recharts (port 3000)
- **Dev workflow**: Docker Compose for full stack; local dev requires Python 3.12 (not 3.14 — many wheels missing)

## Running the app

```bash
# Full stack (seeds + syncs 75 House trades on first start)
docker compose up --build

# Backend only (local Postgres required)
cd backend
cp .env.example .env
python -m scripts.seed
uvicorn app.main:app --reload

# Frontend only (requires backend on port 8000)
cd frontend
cp .env.example .env.local
npm run dev
```

## Key scripts

| Command | Location | Purpose |
|---------|----------|---------|
| `python -m scripts.seed` | backend/ | Generate demo data (1000+ trades, multi-year history) |
| `python -m scripts.sync_live --source house --limit 75` | backend/ | Pull live House trades |
| `curl -X POST "http://localhost:8000/api/v1/ingestion/sync?source=house"` | backend/ | Trigger sync via API |
| `pytest tests/ -v` | backend/ | Run unit tests (no DB needed, pure analytics) |

## Docker startup behavior

The `backend` container runs this chain on every start:
```
python -m scripts.seed && python -m scripts.sync_live --source house --limit 75 || true && uvicorn app.main:app
```
The `|| true` means a failed House sync does not crash the container.

## House Stock Watcher 403 handling

`HouseStockWatcherSource.fetch_transactions()` returns an empty list on HTTP 401/403/404. The pipeline continues gracefully — do not treat a 403 as a fatal error.

## API prefix

All endpoints are under `/api/v1` (e.g., `/api/v1/trades`, `/api/v1/individuals/nancy-pelosi`).

## CI

- **Backend CI**: seeds DB, then runs a FastAPI smoke test (`TestClient` health check)
- **Frontend CI**: `npm install && npm run build` (no lint/typecheck configured)

## Environment variables

- `DATABASE_URL`: PostgreSQL connection string
- `SEC_USER_AGENT`: Required for SEC EDGAR (per their policy, use real email)
- Edge ingestion sources (SEC EDGAR, Senate) require `pip install -r requirements-ingestion.txt` (adds pandas, beautifulsoup4, playwright)
- `NEXT_PUBLIC_API_URL`: Browser-side frontend API URL (set to `http://localhost:8000/api/v1` locally)

## Directories

- `backend/app/api/v1/` — REST endpoints
- `backend/app/services/` — Business logic
- `backend/app/analytics/` — Pure analytics (lag, performance, portfolio)
- `backend/app/ingestion/` — ETL pipeline + source adapters
- `backend/scripts/` — seed.py, sync_live.py
- `frontend/src/app/` — Next.js 14 App Router pages