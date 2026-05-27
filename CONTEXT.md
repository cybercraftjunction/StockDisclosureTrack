## DisclosureTrack Context

**Project name:** DisclosureTrack (`StockTracker` workspace)  
**Goal:** Transparency and research platform for public stock-trade disclosures (politicians + insiders), not a brokerage or advisor.

### High-level architecture

- **Backend (`backend/`)**: FastAPI + SQLAlchemy + PostgreSQL
  - `app/api/v1/`: REST endpoints (`trades`, `individuals`, `overview`, `analytics`, `ingestion`)
  - `app/services/`: Business logic and aggregation (`trade_service`, `individual_service`, `analytics_service`, `sync_service`)
  - `app/models/`: ORM entities (`Individual`, `Trade`, `Asset`, `PriceHistory`, `TradePerformance`, etc.)
  - `app/analytics/`: Pure analytics functions (lag, transparency scores, performance, portfolio metrics)
  - `app/ingestion/`: Ingestion pipeline + source adapters (House/Senate Stock Watcher, SEC EDGAR)
  - `scripts/seed.py`: Demo data generator (thousands of trades, multi-year history)
  - `scripts/sync_live.py`: CLI for live sync (house/senate/sec/all)

- **Frontend (`frontend/`)**: Next.js 14 + React + Tailwind + Recharts
  - `src/app/page.tsx`: Market overview dashboard
  - `src/app/trades/page.tsx`: Trade feed with filters + pagination
  - `src/app/analytics/page.tsx`: Analytics view (lag, performance, sector breakdowns)
  - `src/app/people/*.tsx`: People list and profile pages
  - `src/components/*`: Charts, cards, layout, theme switcher

- **DevOps**
  - `docker-compose.yml`: `db` (Postgres), `backend`, `frontend`
  - `.github/workflows/ci.yml`: Backend seed + health check, frontend build

### Data model (simplified)

- **Individuals**: Politicians and insiders, including Pelosi, Crenshaw, Gottheimer, Trump, Aschenbrenner, Jacobs, Fields, Trump Jr’s firm 1789 Capital, Tony Wied, John Fetterman, and others.
- **Assets**: Tickers and metadata (sector, market cap).
- **Trades**: Core fact table with transaction/disclosure dates, amount ranges, deduped via `source_hash`.
- **PriceHistory**: Daily close prices per asset (synthetic in seed).
- **TradePerformance**: 7d–365d returns + win/loss flag.
- **PortfolioSnapshot**: Per-individual weights per asset on a snapshot date.

### Seeds and demo data

- `scripts/seed.py`:
  - Creates sectors, organizations, individuals, assets, and price history.
  - Generates **> 1000 trades** by repeating trade templates over many weeks, giving **multi-year trade execution history**.
  - Computes disclosure lag, transparency scores, and performance metrics for each trade.
  - Builds portfolio snapshots for all tracked individuals (including the additional names requested).

Run:

```bash
cd backend
python -m scripts.seed
```

### Live ingestion and House 403 behavior

- `LiveSyncService.sync_house()` uses `HouseStockWatcherSource` to pull House Stock Watcher JSON.
- `HouseStockWatcherSource.fetch_transactions()`:
  - Sends a real `User-Agent`, throttled requests.
  - On HTTP **401/403/404**, logs a warning and **returns an empty list**, allowing the rest of the pipeline and app to stay healthy even if the House S3 feed is blocked.
- Senate and SEC sources follow similar patterns but are less battle-tested.

### How to extend

- **New individuals/assets**: Add to `INDIVIDUALS` and `ASSETS` in `scripts/seed.py`, plus optional trade templates and portfolio weights.
- **New sources**: Implement a `Source` class in `app/ingestion/sources/` and wire it into `LiveSyncService` and `scripts/sync_live.py`.
- **New analytics**: Add pure functions under `app/analytics/` and expose via `analytics_service` + `api/v1/analytics.py`.

