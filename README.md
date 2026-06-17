# DisclosureTrack

[![CI](https://github.com/cybercraftjunction/StockDisclosureTrack/actions/workflows/ci.yml/badge.svg)](https://github.com/cybercraftjunction/StockDisclosureTrack/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Congressional stock trade disclosure tracking and exposure inference engine. Tracks politician and corporate insider trades via public disclosures.

**Not a brokerage or investment advisor — a disclosure analytics and intelligence dashboard.**

## Design Principles

- **Immutable source records** — Raw disclosures are never modified; canonicalization links via foreign keys
- **Deterministic canonicalization** — Rebuilds produce identical results from the same input data
- **Complete provenance** — Every canonical record traces back to its source disclosures
- **Full auditability** — All merge operations are logged with before/after state
- **Multi-source reconciliation** — Same economic event identified across different disclosure systems
- **Disclosure-based inference** — Position status derived from disclosure timing and content, not portfolio estimation
- **Rebuildable canonical state** — Canonical layer can be fully regenerated from source records

## Features

- **Multi-source ingestion** — CapitolExposed, CapitolTrades, House Disclosures (PDF), SEC EDGAR
- **Position inference** — Confidence scoring based on disclosure recency, buy frequency, and sell activity
- **Canonicalization** — Two-stage matching to identify same economic event across sources
- **Source health monitoring** — Staleness detection with configurable alert levels
- **Automated scheduling** — APScheduler with recurring sync jobs
- **Analytics dashboard** — Disclosure lag, performance metrics, sector exposure
- **Production-ready** — Docker Compose, systemd deployment, operational runbook

## Quick Start

### Docker (Recommended)

```bash
docker compose up --build
```

- **Frontend:** http://localhost:3000
- **API docs:** http://localhost:8000/docs
- **Health:** http://localhost:8000/api/v1/health

### Local Development

See [SETUP.md](SETUP.md) for detailed installation instructions.

## Architecture

```
StockTracker/
├── backend/                    # FastAPI + SQLAlchemy + PostgreSQL
│   ├── app/
│   │   ├── api/v1/             # REST endpoints
│   │   ├── analytics/          # Lag, performance metrics
│   │   ├── ingestion/          # ETL pipeline + source adapters
│   │   │   └── sources/        # CapitolExposed, CapitolTrades, House, SEC
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/            # Pydantic schemas
│   │   └── services/           # Business logic
│   ├── scripts/                # Migration, sync, rebuild utilities
│   └── tests/                  # Unit tests
├── frontend/                   # Next.js 14 + Tailwind + Recharts
├── docs/                       # Documentation
│   ├── operations/             # Runbook, production signoff
│   ├── archive/                # Historical documents
│   └── systemd/                # Linux deployment
└── docker-compose.yml          # Full stack deployment
```

## Disclosure Sources

| Source | Description | Sync Interval |
|--------|-------------|---------------|
| CapitolExposed | Senate financial disclosures | 6 hours |
| House Disclosures | HouseMember financial disclosure PDFs | 12 hours |
| CapitolTrades | Combined congressional trading data | 24 hours |
| SEC EDGAR | Corporate insider Form 4 filings | Enrichment |

## Canonical Trade Model

The platform maintains a canonical trade layer that links records across multiple disclosure sources:

- **Candidate fingerprint** — Groups records by politician, ticker, date, type, and amount
- **Relaxed fingerprint** — Groups records excluding amount for cross-source matching
- **Two-stage matching** — Strict fingerprint matching followed by relaxed matching
- **Classification levels** — EXACT, PROBABLE, AMBIGUOUS, NON_MATCH based on signal scoring

### Provenance Preservation

Every canonical record maintains links to its source disclosures:
- `source_system` — Originating data source
- `source_url` — Direct link to disclosure
- `source_hash` — Content hash for deduplication
- `raw_payload` — Original API response

### Evidence Inflation Prevention

The canonicalization system prevents double-counting:
- Source records are never deleted or modified
- Canonical links use foreign keys only
- Rebuilds regenerate the canonical layer from immutable source records

## Position Inference

Disclosure-based position tracking with confidence scoring:

| Status | Description |
|--------|-------------|
| VERY_LIKELY_ACTIVE | Recent buy activity, no contrary evidence |
| LIKELY_ACTIVE | Buy activity with some age, no sells observed |
| UNCERTAIN | Mixed signals or stale data |
| LIKELY_EXITED | Sell activity detected |
| PRESUMED_EXITED | Strong exit evidence |

Confidence scores are derived from:
- Recency of most recent activity
- Buy frequency over time
- Sell activity presence
- Latest signal direction

## Scheduler

APScheduler runs recurring sync jobs automatically:

| Job | Interval | Description |
|-----|----------|-------------|
| CapitolExposed | 6 hours | Senate disclosures |
| House Disclosures | 12 hours | House PDFs |
| CapitolTrades | 24 hours | Combined trades |

## Source Health Monitoring

The platform monitors data source freshness with configurable alert levels:

| Level | Description |
|-------|-------------|
| ok | Data fresh, no action needed |
| warning | Data getting stale, monitor closely |
| critical | Data stale, manual intervention needed |
| informational | External issue, not blocking |

## API Endpoints

### Public (No Auth)

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/health` | Health check |
| `GET /api/v1/trades` | Trade feed with filters |
| `GET /api/v1/individuals` | Politician/insider profiles |
| `GET /api/v1/analytics/*` | Analytics endpoints |
| `GET /api/v1/exposures/*` | Exposure data |

### Admin (Requires X-API-Key)

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/ingestion/sync` | Trigger data sync |
| `GET /api/v1/system/ingestion-metrics` | Scheduler + health metrics |
| `POST /api/v1/system/verify-canonicalization` | Verify rebuild integrity |
| `GET /api/v1/system/data-health` | Data health status |

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `ADMIN_API_KEY` | Yes | API key for admin endpoints |
| `SEC_USER_AGENT` | Yes | SEC EDGAR user agent (per policy) |
| `CORS_ORIGINS` | No | Allowed origins (default: localhost) |
| `LOG_LEVEL` | No | Logging level (default: INFO) |

## Deployment

See [docs/operations/runbook.md](docs/operations/runbook.md) for production operations.

### Docker Compose

```bash
# Development
docker compose up --build

# Production
docker compose -f docker-compose.prod.yml up -d
```

### Systemd (Linux)

See [docs/systemd/](docs/systemd/) for systemd timer/service configuration.

## Testing

```bash
cd backend
python -m pytest tests/ -v
```

## Documentation

- [SETUP.md](SETUP.md) — Installation guide
- [docs/operations/runbook.md](docs/operations/runbook.md) — Production operations
- [docs/operations/production-signoff.md](docs/operations/production-signoff.md) — Production signoff
- [AGENTS.md](AGENTS.md) — Development guidelines
- [CHANGELOG.md](CHANGELOG.md) — Release notes

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## Security

For security vulnerabilities, please see [SECURITY.md](SECURITY.md).

## Disclaimer

Uses public disclosure data for transparency and research. Not investment advice.
