# DisclosureTrack

Production-oriented financial transparency platform tracking stock trades from **politicians** and **corporate insiders** via public disclosures.

Not a brokerage or investment advisor — a disclosure analytics and intelligence dashboard.

## Architecture

```
StockTracker/
├── backend/          # FastAPI + SQLAlchemy + PostgreSQL
│   ├── app/
│   │   ├── api/v1/       # REST endpoints
│   │   ├── analytics/    # ROI, win-rate, lag, portfolio math
│   │   ├── ingestion/    # ETL pipeline + SEC EDGAR adapter
│   │   ├── models/       # Normalized schema
│   │   └── services/     # Business logic
│   └── scripts/seed.py   # Demo data
├── frontend/         # Next.js 14 + Tailwind + Recharts
└── docker-compose.yml
```

## Features (MVP)

| Feature | Status |
|---------|--------|
| Trade tracking (buy/sell/options) | ✅ |
| Portfolio snapshots & sector exposure | ✅ |
| Disclosure lag analytics | ✅ |
| Post-trade performance (7d–1y) | ✅ |
| Win-rate & transparency scores | ✅ |
| Trade feed with filters | ✅ |
| Individual profiles | ✅ |
| Analytics dashboard | ✅ |
| SEC EDGAR ingestion adapter | ✅ (stub + rate limit) |
| Dark/light mode | ✅ |

## Quick Start (Docker)

See **[SETUP.md](SETUP.md)** for Windows install steps (Docker + Node + live data sync).

```bash
docker compose up --build
```

- **Frontend:** http://localhost:3000
- **API docs:** http://localhost:8000/docs
- **Health:** http://localhost:8000/api/v1/health

## Local Development

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
cp .env.example .env
# Start PostgreSQL (or use docker compose up db -d)
python -m scripts.seed
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1`.

## API Examples

```bash
# Overview
curl http://localhost:8000/api/v1/overview

# Trades (filtered)
curl "http://localhost:8000/api/v1/trades?person_type=politician&transaction_type=buy"

# Individual profile
curl http://localhost:8000/api/v1/individuals/nancy-pelosi

# Analytics
curl http://localhost:8000/api/v1/analytics/overview
```

## Database Schema

Core tables: `individuals`, `organizations`, `assets`, `sectors`, `trades`, `filings`, `price_history`, `portfolio_snapshots`, `trade_performance`.

Indexed for time-series queries, filtering by person/ticker/sector, and deduplication via `source_hash`.

## Security

- Input validation (Pydantic)
- Rate limiting (SlowAPI)
- CORS allowlist
- SQL injection prevention (ORM)
- No hardcoded secrets (env vars)
- Global error handler (no stack traces to clients)

## Deployment

| Component | Suggested host |
|-----------|----------------|
| Frontend | Vercel |
| Backend | Railway / Render |
| Database | Supabase / managed PostgreSQL |

1. Set `DATABASE_URL`, `CORS_ORIGINS`, secrets in host dashboards.
2. Run migrations / `scripts.seed` once for initial data.
3. Schedule ingestion jobs (cron / worker) calling `IngestionPipeline`.

## Testing

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

## Live Data Sources (Connected)

| Source | Module | CLI |
|--------|--------|-----|
| House Stock Watcher JSON | `house_stock_watcher.py` | `--source house` |
| Senate Stock Watcher JSON | `senate_stock_watcher.py` | `--source senate` |
| SEC EDGAR Form 4 | `sec_edgar.py` | `--source sec` |

```bash
python -m scripts.sync_live --source house --limit 100
curl -X POST "http://localhost:8000/api/v1/ingestion/sync?source=all&limit=50"
```

Set `SEC_USER_AGENT` with your email per [SEC developer policy](https://www.sec.gov/os/webmaster-faq#developers).

## Roadmap (Phase 5–6)

- [ ] Alembic migrations
- [ ] Auth (JWT / OAuth)
- [ ] Redis caching & job queue
- [ ] Live EDGAR + Congress scrapers
- [ ] PDF/OCR parsing for disclosure PDFs
- [ ] Monitoring (Sentry, Prometheus)

## Disclaimer

Uses public disclosure data for transparency and research. Not investment advice.
