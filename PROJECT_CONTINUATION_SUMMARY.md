# PROJECT OVERVIEW

**Project name:** DisclosureTrack (workspace folder: `StockTracker`)  
**Product type:** Financial transparency / public disclosure intelligence platform (NOT a brokerage, NOT investment advice)

## Purpose
Track, normalize, analyze, and visualize stock trades and portfolio-related activity of:
1. **Selected politicians** (House/Senate financial disclosures)
2. **Selected corporate insiders** (SEC Form 4 and similar)

The platform aggregates **public financial disclosures** into a Bloomberg-inspired dashboard for transparency, accountability, and research-driven insight (including post-disclosure performance analytics).

## Target users (from `STracker.txt`)
- Retail investors
- Journalists
- Researchers
- Financial analysts
- Political transparency advocates
- Data-driven traders

## Core problem
Public disclosure data is fragmented (House PTR, Senate EFD, SEC EDGAR), inconsistent in format, delayed relative to trade execution, and hard to compare across individuals/sectors. DisclosureTrack centralizes this into queryable APIs and a dashboard.

## Product vision
A **production-oriented fintech transparency platform** with:
- Trade feed with filters
- Individual profiles (holdings, lag, win-rate)
- Analytics dashboard (transparency rankings, sector concentration, performance leaderboards)
- Live ingestion pipelines respecting rate limits and source policies
- Clean, data-first UI (dark/light, terminal aesthetic)

## Intended features (from master spec `STracker.txt`)
| Area | Spec requirement |
|------|------------------|
| Trade tracking | Buy/sell/partial/options, amounts, lag, sector, market cap |
| Portfolio | Snapshots, sector exposure, concentration/diversification |
| Lag analytics | Per-person lag, transparency scores |
| Performance | 7d–365d returns, benchmarks, win rates |
| Sector analytics | Breakdowns, comparisons |
| Data quality | Dedup, normalization, provenance, anomaly flags |
| Security | Validation, rate limits, CORS, no hardcoded secrets |
| Infra | Docker, CI, Vercel/Railway/Supabase deployment path |

## Monetization
**Not discussed or implemented** in this conversation. Platform is positioned as transparency/research tooling.

## Business logic (high level)
1. Ingest disclosure records → normalize → deduplicate via `source_hash`
2. Link trades to `Individual` + `Asset` + optional `Filing`
3. Compute `disclosure_lag_days`, update individual `transparency_score` and `win_rate`
4. Compute `TradePerformance` from `PriceHistory` when prices exist
5. Expose REST API; Next.js SSR fetches API for pages

## Technical goals
- Modular monorepo: `backend/` + `frontend/` + `docker-compose.yml`
- API-first FastAPI backend
- PostgreSQL in Docker; SQLite default for local config fallback
- MVP with seed data + partial live ingestion
- AI-assisted development friendly (clear modules, minimal over-engineering per user rules)

---

# ORIGINAL DEVELOPMENT STARTING POINT

## How the project started
The user provided a single master build prompt: `STracker.txt` (612 lines) instructing a senior fintech team to build the entire platform in phases. The workspace initially contained **only** `STracker.txt` — no code, no git repo.

## First actions (this conversation)
1. Read `STracker.txt` and treat it as the full product spec
2. Implement Phases 1–4 MVP in one pass:
   - Backend (FastAPI, SQLAlchemy, PostgreSQL schema)
   - Analytics engine modules
   - Ingestion pipeline stubs + seed data
   - Next.js frontend (all main pages)
   - Docker Compose + CI + README + SETUP.md

## Initial architecture decisions
- **Monorepo** at `c:\Users\chromeworld\Desktop\StockTracker`
- **Separated frontend/backend** (spec requirement)
- **REST API v1** under `/api/v1`
- **Service layer** pattern: `api/` → `services/` → `models/`
- **Deterministic analytics** in `app/analytics/` (testable pure functions)
- **ETL** in `app/ingestion/` with source adapters

## Frameworks/libraries chosen (and why)
| Layer | Choice | Reason |
|-------|--------|--------|
| Backend | FastAPI | Spec; async-ready, OpenAPI docs |
| ORM | SQLAlchemy 2.0 | Spec; typed models |
| DB | PostgreSQL (Docker) | Spec; production target |
| Frontend | Next.js 14 App Router | Spec |
| UI | Tailwind + custom components | Spec mentioned shadcn/ui; implemented lightweight Card/Badge instead of full shadcn install |
| Charts | Recharts | Spec |
| HTTP client | httpx | Ingestion + SEC |
| Rate limit | slowapi | Spec security |
| Container | Docker Compose | Spec Phase 5 |

## Original folder structure (created)
```
StockTracker/
├── STracker.txt              # Master spec (source of truth for requirements)
├── README.md
├── SETUP.md
├── docker-compose.yml
├── .gitignore
├── .github/workflows/ci.yml
├── scripts/install-prerequisites.ps1
├── backend/
│   ├── app/                  # FastAPI application
│   ├── scripts/              # seed.py, sync_live.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements*.txt
└── frontend/
    ├── src/app/              # Next.js pages
    ├── src/components/
    ├── src/lib/api.ts
    └── Dockerfile
```

## Database choice
- **Production path:** PostgreSQL 16 via Docker (`disclosuretrack` DB, user `disclosure`)
- **Local dev default in code:** `sqlite:///./disclosure.db` in `config.py` (overridden by Docker env)

## API strategy
- Versioned prefix: `/api/v1`
- OpenAPI at `/docs`
- Paginated list endpoints via `PaginatedResponse`
- Query-param filters on trades
- `POST /api/v1/ingestion/sync` for manual live sync (dev; gated in production via `allow_public_sync`)

## Frontend/backend setup
- Frontend production build in Docker (`npm run build` + `npm start`)
- Server Components fetch backend on SSR
- Client uses `/api/proxy` rewrite to backend

## Authentication
- **Not implemented** (spec lists as future: JWT/OAuth)
- `allow_public_sync` flag exists but no auth middleware

## Deployment goals (documented, not executed)
- Frontend → Vercel
- Backend → Railway/Render
- DB → Supabase/managed Postgres
- CI → GitHub Actions (backend smoke + frontend build)

---

# TECH STACK

## Frontend
- **Next.js 14.2.18** (App Router, Server Components, `dynamic = "force-dynamic"` on data pages)
- **React 18.3**
- **TypeScript 5.6**
- **Tailwind CSS 3.4**
- **Recharts 2.13** (sector bar chart, allocation pie chart)
- **next-themes** (dark/light)
- **lucide-react** (icons)
- **clsx** (class names)
- **Note:** shadcn/ui was specified in `STracker.txt` but not fully installed; UI uses custom `Card`, `Badge`, `Navbar`

## Backend
- **Python 3.12** (Docker image `python:3.12-slim`)
- **FastAPI 0.115.6**
- **Uvicorn 0.32.1**
- **SQLAlchemy 2.0.36**
- **psycopg2-binary 2.9.10** (PostgreSQL driver — required for `postgresql://` URLs)
- **Pydantic 2.10 + pydantic-settings**
- **httpx 0.28.1** (ingestion HTTP)
- **slowapi 0.1.9** (rate limiting)
- **python-dotenv**

## Database
- **PostgreSQL 16 Alpine** (Docker Compose service `db`)
- Volume: `pgdata`

## ORM / models
- SQLAlchemy declarative `Base` in `app/database.py`
- `create_all` on seed (no Alembic migrations yet)

## External APIs / data sources
| Source | URL / API | Status |
|--------|-----------|--------|
| House Stock Watcher S3 JSON | `https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json` | **403 Forbidden** (blocked) |
| Senate Stock Watcher S3 | `https://senate-stock-watcher-data.s3-us-west-2.amazonaws.com/aggregate/all_transactions.json` | Implemented, not verified live |
| SEC EDGAR | `https://data.sec.gov/submissions/CIK{cik}.json` | Partial (Cook/Nadella CIKs); Form 4 XML parse best-effort |
| Seed/synthetic prices | Generated in `scripts/seed.py` | Working |

## Hosting (planned)
- Vercel, Railway/Render, Supabase — documented in README only

## AI services
- **None in application code**
- Development was **AI-assisted** (Cursor); `STracker.txt` is an AI build prompt, not runtime AI

## Authentication
- None implemented

## Scraping / ingestion tools
- **httpx** (not Playwright/BeautifulSoup in active `requirements.txt`)
- `requirements-ingestion.txt` lists pandas, beautifulsoup4, playwright — **optional, not in main Docker build**

## Analytics (in-app, not external)
- `app/analytics/lag.py` — disclosure lag, transparency score
- `app/analytics/performance.py` — post-trade returns 7d–365d
- `app/analytics/portfolio.py` — HHI concentration, diversification, sector exposure
- `app/analytics/win_rate.py` — win rate, simplified Sharpe-like ratio

## Queues / caching
- **Not implemented** (spec Phase 6: Redis, job queue)
- Next.js `fetch` uses `revalidate: 60` on API calls

## Testing
- `backend/tests/test_analytics.py` — unit tests for analytics functions
- CI runs seed + TestClient health check

## DevOps
- `docker-compose.yml` (db, backend, frontend)
- `.github/workflows/ci.yml`
- `scripts/install-prerequisites.ps1` (winget: Docker, Node, Python 3.12)

## Monitoring
- Logging via Python `logging` in `main.py` global exception handler
- Docker healthchecks on db, backend
- No Sentry/Prometheus

---

# DEVELOPMENT TIMELINE

## Phase A — Spec execution (initial build)
1. Parsed `STracker.txt`; workspace empty except spec
2. Created full backend structure: models, schemas, services, API routers, analytics, ingestion pipeline
3. Created `scripts/seed.py` with 5 individuals, 8 tickers, 12 trades, 400-day synthetic `PriceHistory`, portfolio snapshots
4. Created Next.js frontend: Home, Trades, Analytics, People list, People `[slug]` profile
5. Added `docker-compose.yml`, Dockerfiles, README, `.gitignore`, CI workflow

## Phase B — User environment issues
6. Attempted local pip install on **Python 3.14** → failed (no wheels for pydantic-core, pandas, psycopg2 build issues)
7. Attempted `npm install` → npm not in PATH initially
8. Docker not installed → installed via winget (`Docker.DockerDesktop`, `OpenJS.NodeJS.LTS`)

## Phase C — Backend dependency fix
9. **`ModuleNotFoundError: No module named 'psycopg2'`** during `docker compose up --build`
   - Cause: `requirements.txt` had `psycopg[binary]` (v3) but SQLAlchemy defaults to psycopg2 for `postgresql://`
   - Fix: Restored `psycopg2-binary==2.9.10`
   - Verified: `docker compose build backend` succeeded

## Phase D — Frontend “API Unavailable” (multiple iterations)
10. User: backend health OK (`http://localhost:8000/api/v1/health`), frontend shows “API Unavailable”
11. **Root cause 1:** SSR inside frontend container used `localhost:8000` → points to self, not backend
12. **Attempted fix:** `API_URL` env + `getApiBase()` split browser vs server
13. **Root cause 2 (actual blocker):** `/api/v1/analytics/overview` returned **500**; homepage uses `Promise.all([getOverview(), getAnalytics()])` and catches any error → shows “API Unavailable”
14. **Analytics bug:** `_lag_summary` in `analytics_service.py` — `TypeError: 'int' object is not subscriptable` at `flat = [x[0] for x in lags]` because `query(Trade.disclosure_lag_days)` returns scalars, not tuples
15. **Fix:** `flat = [row[0] for row in db.query(Trade.disclosure_lag_days)...]`
16. **Networking fix:** Next.js `rewrites` in `next.config.mjs` — `/api/proxy/:path*` → `http://backend:8000/api/v1/:path*`
17. **Frontend Dockerfile:** `ARG API_URL=http://backend:8000/api/v1` at build time for rewrites
18. **api.ts:** Browser → `/api/proxy`; server → `process.env.API_URL` or `http://backend:8000/api/v1`
19. Rebuilt containers; verified homepage contains “Market Overview”

## Phase E — Live data integration
20. Implemented `house_stock_watcher.py`, `senate_stock_watcher.py`, improved `sec_edgar.py`
21. Implemented `sync_service.py`, `scripts/sync_live.py`, `POST /api/v1/ingestion/sync`
22. Docker startup runs `sync_live --source house --limit 75 || true` (non-fatal on failure)

## Phase F — Live sync failure (current blocker)
23. User ran: `docker compose exec backend python -m scripts.sync_live --source house --limit 200`
24. **`httpx.HTTPStatusError: 403 Forbidden`** for House S3 JSON URL
25. **Not fixed in conversation** — no alternate URL, mirror, or fallback implemented yet

## Phase G — Documentation requests (not completed as files)
26. User requested `CONTEXT.md` — **file does NOT exist** in repo (glob returned 0)
27. User requested full continuation summary (this document)

---

# FEATURES IMPLEMENTED

## 1. Trade tracking API
- **Status:** Complete (seed data)
- **Endpoints:** `GET /api/v1/trades`, `GET /api/v1/trades/{id}`
- **Files:** `api/v1/trades.py`, `services/trade_service.py`, `schemas/trade.py`, `models/entities.py` (`Trade`)
- **Filters:** search, individual_id, ticker, sector, transaction_type, person_type, date_from/to, sort, pagination
- **Logic:** Joins Individual, Asset, Sector; maps to `TradeSummary` / `TradeDetail`
- **Limitation:** Live House data not loading due to 403

## 2. Individual profiles API
- **Status:** Complete (seed data)
- **Endpoints:** `GET /api/v1/individuals`, `GET /api/v1/individuals/{slug}`, `GET /api/v1/individuals/{slug}/trades`
- **Files:** `api/v1/individuals.py`, `services/individual_service.py`
- **Logic:** Top holdings from latest `PortfolioSnapshot`, sector exposure via `analytics/portfolio.sector_exposure`, concentration/diversification scores

## 3. Market overview API
- **Status:** Complete
- **Endpoint:** `GET /api/v1/overview`
- **Returns:** recent_trades, largest_trades, trending_individuals, trades_last_7_days

## 4. Analytics overview API
- **Status:** Working after lag bug fix
- **Endpoint:** `GET /api/v1/analytics/overview`
- **Returns:** totals, leaderboards, transparency rankings, sector breakdown, lag summary
- **Files:** `services/analytics_service.py`

## 5. Analytics engine (deterministic)
- **Status:** Complete + unit tested
- **Files:** `app/analytics/*.py`, `tests/test_analytics.py`
- **Functions:** lag, transparency score, trade returns (buy/sell inverted for sells), win rate, HHI concentration

## 6. Ingestion pipeline
- **Status:** Partially working
- **Files:** `ingestion/pipeline.py`, `services/sync_service.py`
- **Logic:** upsert sector/asset, dedupe by `source_hash`, compute lag, optional `TradePerformance`, `refresh_individual_metrics`
- **Limitation:** House source blocked; SEC XML parsing fragile

## 7. Live sync CLI + API
- **Status:** Implemented, House sync broken
- **CLI:** `python -m scripts.sync_live --source {house|senate|sec|all} --limit N`
- **API:** `POST /api/v1/ingestion/sync?source=house&limit=50`

## 8. Seed script
- **Status:** Complete
- **File:** `scripts/seed.py`
- **Idempotent:** skips if individuals already exist
- **Seeded people:** Nancy Pelosi, Dan Crenshaw, Josh Gottheimer, Tim Cook, Satya Nadella

## 9. Frontend — Homepage
- **Status:** Working after fixes
- **File:** `src/app/page.tsx`
- **Shows:** stats cards, recent trades, sector chart, trending, top performers, largest trades
- **Error UI:** “API Unavailable” if either overview or analytics fetch fails

## 10. Frontend — Trade feed
- **Status:** Complete
- **File:** `src/app/trades/page.tsx`
- **Features:** GET form filters, pagination links

## 11. Frontend — Analytics dashboard
- **Status:** Complete (depends on fixed analytics API)
- **File:** `src/app/analytics/page.tsx`

## 12. Frontend — People list + profile
- **Status:** Complete
- **Files:** `src/app/people/page.tsx`, `src/app/people/[slug]/page.tsx`
- **Charts:** AllocationChart, trade history table

## 13. Dark/light theme
- **Status:** Complete
- **Files:** `theme-provider.tsx`, `layout.tsx`, `globals.css`, `navbar.tsx`

## 14. Docker Compose stack
- **Status:** Working on user's machine (after installs)
- **Services:** db, backend, frontend with healthchecks and depends_on

## 15. CI pipeline
- **Status:** Defined in `.github/workflows/ci.yml`
- **Jobs:** backend seed + health TestClient; frontend `npm run build`

## NOT implemented (from spec)
- Alembic migrations
- JWT/OAuth authentication
- Playwright/PDF OCR ingestion (listed in spec, not in active requirements)
- shadcn/ui full component library
- Redis/caching/queue (Phase 6)
- Real benchmark comparison (field exists, not populated from external index)
- 13F ingestion
- Production deployment to Vercel/Railway
- `CONTEXT.md` file

---

# DATABASE & DATA MODEL

## Schema approach
- Normalized relational schema via SQLAlchemy ORM
- `Base.metadata.create_all()` in seed script (no migration history)

## Tables / models (`backend/app/models/entities.py`)

| Table | Purpose |
|-------|---------|
| `organizations` | House, Senate, companies |
| `sectors` | GICS-style sector names |
| `individuals` | Politicians + insiders; slug, transparency_score, win_rate, avg_disclosure_lag_days |
| `assets` | ticker, company_name, sector_id, market_cap_category |
| `filings` | external_id, filing_type, source, source_url, raw_payload |
| `trades` | Core fact table; unique constraint on dedup fields + source_hash |
| `price_history` | Daily close per asset (synthetic in seed) |
| `portfolio_snapshots` | weight_pct per individual/asset/date |
| `trade_performance` | return_7d..365d, is_winner |

## Enums
- `PersonType`: politician, insider
- `TransactionType`: buy, sell, partial_sale, option, exchange
- `MarketCapCategory`: mega, large, mid, small, micro

## Relationships
- Individual → Organization (optional FK)
- Trade → Individual, Asset, Filing (optional)
- Trade → TradePerformance (1:1)
- Asset → Sector
- PortfolioSnapshot → Individual, Asset

## Indexing
- `ix_trades_transaction_date`, `ix_trades_disclosure_date`
- `ix_trades_individual_asset`
- `uq_trade_dedup` (individual_id, asset_id, transaction_date, transaction_type, amount_min, source_hash)
- `uq_price_asset_date`

## Migrations
- **None** — schema changes require manual DB reset or future Alembic setup

## Data flow
```
External JSON/SEC → Source adapter.normalize_row()
  → LiveSyncService._ingest_rows() / ingest_trade_record()
  → PostgreSQL
  → trade_service / individual_service / analytics_service
  → FastAPI JSON
  → Next.js SSR (API_URL or /api/proxy)
  → Browser
```

## Important queries
- Trade list with filters (trade_service.list_trades)
- Analytics aggregations (group by sector, individual performance averages)
- Trending: max disclosure_date per individual

## Data sources (current)
1. **Seed script** — primary data users see today
2. **House Stock Watcher** — intended live; **403 blocked**
3. **Senate Stock Watcher** — code ready, untested in prod
4. **SEC EDGAR** — limited insider map (`tim-cook`, `satya-nadella`)

---

# AI / AUTOMATION LOGIC

## Runtime AI
**None.** No LLM calls, embeddings, or agents in the codebase.

## Development process
- Built from `STracker.txt` master AI build prompt via Cursor AI assistant

## Automation pipelines
- `IngestionPipeline` — ETL class
- `LiveSyncService` — orchestrates house/senate/sec sources
- Docker startup: seed → optional house sync → uvicorn

## Ranking/scoring (deterministic, not ML)
- `transparency_score_from_lag()` — 0–100 from avg lag days
- Performance leaderboard — avg 30d return from `TradePerformance`
- Win rate — % of trades with positive 30d return

---

# BUGS, ERRORS & DEBUGGING HISTORY

## 1. Empty workspace → full implementation
- **Symptom:** Only `STracker.txt` existed
- **Resolution:** Built entire monorepo per spec

## 2. Python 3.14 local pip failures
- **Symptom:** `pydantic-core` build needs Rust; `pandas` Meson failure; SSL cert errors on urllib
- **Cause:** Bleeding-edge Python without prebuilt wheels on Windows
- **Resolution:** Documented use Python 3.12 or Docker; created `requirements-minimal.txt`
- **Files:** README, SETUP.md

## 3. `ModuleNotFoundError: No module named 'psycopg2'`
- **Symptom:** Docker backend crash on startup
- **Cause:** `psycopg[binary]` v3 installed but SQLAlchemy expects psycopg2 for `postgresql://`
- **Resolution:** `psycopg2-binary==2.9.10` in `requirements.txt`
- **Files:** `backend/requirements.txt`

## 4. `docker` / `npm` not recognized
- **Symptom:** Commands failed on Windows PATH
- **Resolution:** installed via winget (Docker Desktop + Node LTS)

## 5. Frontend “API Unavailable” (misleading message)
- **Symptom:** `http://localhost:8000/api/v1/health` OK; `http://localhost:3000` shows error
- **Cause A:** SSR fetch to `localhost:8000` from inside frontend container hits wrong host
- **Cause B (primary):** `GET /api/v1/analytics/overview` → 500
- **Fix A:** `API_URL`, Next rewrites `/api/proxy`, Dockerfile build args
- **Fix B:** `_lag_summary` scalar query bug
- **Files:** `frontend/src/lib/api.ts`, `next.config.mjs`, `docker-compose.yml`, `analytics_service.py`

## 6. `TypeError: 'int' object is not subscriptable`
- **Location:** `analytics_service.py` line ~166 in `_lag_summary`
- **Cause:** `flat = [x[0] for x in lags]` but query results were not in expected shape
- **Fix:** query returns tuples; use `[row[0] for row in ...]`

## 7. House Stock Watcher 403 Forbidden — **UNRESOLVED**
- **Symptom:**
```
httpx.HTTPStatusError: Client error '403 Forbidden' for url 'https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/403
```
- **Command:** `docker compose exec backend python -m scripts.sync_live --source house --limit 200`
- **Impact:** No live politician trades ingested; seed data only; docker startup sync also fails silently (`|| true`)
- **Files:** `house_stock_watcher.py`, `sync_service.py`, `docker-compose.yml`

## 8. SSL certificate errors (local Python)
- **Symptom:** `CERTIFICATE_VERIFY_FAILED` when fetching House JSON from host Python 3.14
- **Workaround:** Run sync inside Docker or fix Windows cert store

## 9. `CONTEXT.md` requested but never created
- **Status:** Missing from repo

---

# IMPORTANT DECISIONS TAKEN

| Decision | Why | Rejected alternative |
|----------|-----|----------------------|
| Monorepo backend + frontend | Spec; clear separation | Single Next.js full-stack |
| PostgreSQL in Docker | Spec; production-like | SQLite-only |
| `create_all` + seed vs Alembic | Faster MVP | Migrations first |
| psycopg2-binary not psycopg3 | SQLAlchemy default driver compatibility | Changing all URLs to `postgresql+psycopg://` |
| Seed data for demo | Unblocks UI without live APIs | Empty DB until scrape works |
| Synthetic PriceHistory in seed | Enables performance metrics | External market data API |
| Next.js `/api/proxy` rewrites | Same-origin for browser; build-time backend URL | Client-only CORS calls |
| `sync_live ... || true` on startup | Don't block API if House 403 | Fail container start |

---

# CURRENT PROJECT STATE

## Fully working (verified)
- Docker Compose: Postgres + backend + frontend
- `GET /api/v1/health` OK
- `GET /api/v1/overview`, trades, individuals, analytics (after fixes)
- Frontend pages render from seed data

## Partially working / placeholders
- Live ingestion: Senate/SEC adapters coded but not fully verified
- SEC Form 4 parsing best-effort
- Performance metrics are synthetic

## Broken / blocked
- **House Stock Watcher fetch** — 403 Forbidden (primary live data path)

## Technical debt
- No Alembic migrations
- No auth on ingestion
- Observability minimal

---

# CURRENT FILE/FOLDER STATUS

See repository tree:
- `backend/app/*` (API, services, models, analytics, ingestion)
- `backend/scripts/*` (`seed.py`, `sync_live.py`)
- `frontend/src/*` (pages, charts, UI)
- `docker-compose.yml`, `README.md`, `SETUP.md`

---

# ACTIVE TASKS IN PROGRESS

1. Fix House Stock Watcher 403 (primary blocker for live politician data)
2. Create `CONTEXT.md` (requested previously, not present)

---

# NEXT DEVELOPMENT PRIORITIES

1. **Fix House data ingestion 403**
   - Validate URL, headers, rate limiting, and whether source moved/blocked
   - Add fallback source (mirror or alternate API)
2. Add resilient homepage loading (don’t blank page when analytics fails)
3. Add Alembic migrations
4. Protect ingestion endpoint (API key / JWT)
5. Add real price data ingestion

---

# KNOWN RISKS & WARNINGS

- Third-party S3 feeds may change or block (403 already happening)
- SEC policy requires real `User-Agent` contact email
- Next.js rewrites depend on `API_URL` at build time (rebuild needed if backend URL changes)
- No migrations; schema changes require DB reset

---

# DEVELOPMENT CONTEXT FOR NEXT AI

- Keep API-first architecture: `api/` → `services/` → `models/` + pure `analytics/`
- Don’t over-engineer; follow existing patterns and naming
- Don’t remove seed path; it’s the demo fallback
- Primary continuation task: resolve House 403 (or switch data source)

---

# EXACT TERMINAL ERRORS (currently debugging)

## House sync 403 (UNRESOLVED)
```
c:\Users\chromeworld\Desktop\StockTracker>docker compose exec backend python -m scripts.sync_live --source house --limit 200
Syncing House Stock Watcher...
Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "/app/scripts/sync_live.py", line 51, in <module>
    main()
  File "/app/scripts/sync_live.py", line 37, in main
    results.append(sync.sync_house(limit=args.limit))
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/services/sync_service.py", line 52, in sync_house
    rows = source.fetch_transactions(limit=limit)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/ingestion/sources/house_stock_watcher.py", line 84, in fetch_transactions
    resp.raise_for_status()
  File "/usr/local/lib/python3.12/site-packages/httpx/_models.py", line 829, in raise_for_status
    raise HTTPStatusError(message, request=request, response=self)
httpx.HTTPStatusError: Client error '403 Forbidden' for url 'https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json'
For more information check: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/403
```

