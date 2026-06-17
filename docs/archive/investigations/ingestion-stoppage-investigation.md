# Deep Investigation: Ingestion Stopped at 2026-06-08

**Date:** 2026-06-14
**Scope:** CapitolTrades and CapitolExposed sources
**Status:** Complete

---

## Executive Summary

Ingestion stopped at 2026-06-08 due to **three independent failures**, each blocking data acquisition:

1. **CapitolTrades API is stale** — last updated 2026-01-29 (137 days ago). External, cannot fix.
2. **CapitolExposed not in startup command** — fresh data through 2026-06-10 exists but is never synced. Our bug.
3. **No scheduler** — syncs only run at container startup. Our bug.

House Disclosure also has a known PDF parsing failure (pdfplumber garbles newer PDFs), limiting it to 2026-06-08.

---

## Root Cause #1: CapitolTrades API — Stale (External)

### Evidence

| Metric | Value |
|--------|-------|
| Latest disclosure_date in API | **2026-01-29** |
| Days since last update | **137 days** |
| Total records in API | 10,057 |
| Records in our DB | 7,926 |
| Startup sync result | **0 ingested, 76 skipped (all duplicates)** |

### API Freshness Check

```
Page 1:  Katie Britt | JPM   | disc:2026-01-29
Page 5:  Jefferson Shreve | JP | disc:2025-12-30
Page 10: Markwayne Mullin | BSX | disc:2026-01-16
```

### What Happened

The startup command runs `python -m scripts.sync_live --source capitol --limit 100`. This calls `CapitolTradesSource.fetch_transactions(limit=100)`, which fetches page 1 of the API (100 records). The API returns trades sorted newest-first. All 100 records on page 1 have disclosure dates ≤ 2026-01-29. Every single one already exists in our DB (7,926 records), so all 76 normalized trades are deduped and skipped.

### Root Cause

The `trades.telep.io` API stopped updating around 2026-01-29. This is an upstream issue — the CapitolTrades service is no longer fetching new disclosures. We cannot fix this.

### Impact

CapitolTrades contributes 0 new records since Jan 29. The API has historical data (10,057 records back to 2024) but no recent disclosures.

---

## Root Cause #2: CapitolExposed — Not in Startup Command (Our Bug)

### Evidence

| Metric | Value |
|--------|-------|
| Latest disclosure_date in API | **2026-06-10** |
| Total records in API | 32,297 |
| Records in our DB | **0** |
| Unique trades with disc >= June 9 | **13** |
| Included in docker-compose.yml | **NO** |

### CapitolExposed Trades Missing (June 9-12, 2026)

| Politician | Ticker | Type | Tx Date | Disc Date | Has Source URL |
|------------|--------|------|---------|-----------|----------------|
| John J. McGuire III | DELL | sale | 2026-06-04 | 2026-06-10 | Y |
| John J. McGuire III | META | purchase | 2026-06-04 | 2026-06-10 | Y |
| Sheri Biggs | None | purchase | 2026-05-29 | 2026-06-09 | Y |
| Sheri Biggs | None | purchase | 2026-05-27 | 2026-06-09 | Y |
| Sheri Biggs | None | purchase | 2026-05-01 | 2026-06-09 | Y |
| Sheri Biggs | None | purchase | 2026-04-28 | 2026-06-09 | Y |
| Suzan K. DelBene | None | purchase | 2026-05-28 | 2026-06-11 | Y |
| Mike Kelly | None | purchase | 2026-05-27 | 2026-06-11 | Y |
| Mike Kelly | CMCSA | sale | 2026-05-07 | 2026-06-11 | Y |
| Mike Kelly | BMY | sale | 2026-05-07 | 2026-06-11 | Y |
| Gary C. Peters | KHC | purchase | 2026-05-21 | 2026-06-12 | N |
| Gary C. Peters | KHC | purchase | 2026-05-21 | 2026-06-11 | N |
| Chip Roy | AESI | sale | 2026-05-13 | 2026-06-10 | Y |
| Thomas R. Suozzi | None | purchase | 2026-05-08 | 2026-06-09 | Y |

**None of these exist in our database.**

### What Happened

The `docker-compose.yml` startup command is:
```yaml
command: >
  sh -c "python -m scripts.migrate_add_columns &&
  python -m scripts.seed_sector_mapping &&
  python -m scripts.sync_live --source capitol --limit 100 &&
  python -m scripts.sync_live --source house_disclosures --limit 50 --lookback-days 90 &&
  uvicorn app.main:app --host 0.0.0.0 --port 8000"
```

CapitolExposed is never called. The `sync_live.py` script supports `--source capitol_exposed`, but it's not in the startup chain.

### Why CapitolExposed Is Critical

- CapitolExposed is the **only source with recent Senate data** (CapitolTrades is stale)
- CapitolExposed has House data too (32K total records vs CapitolTrades' 10K)
- The API is live, fresh (timestamp: 2026-06-14T20:14:03), and returns clean JSON
- Already has `source_url` links to House Clerk PDFs for most trades

---

## Root Cause #3: No Scheduler (Our Bug)

### Evidence

| Check | Result |
|-------|--------|
| Cron jobs | None found |
| APScheduler | Not installed |
| Celery/Redis | Not installed |
| Background tasks | None |
| Sync trigger | Only at `docker compose up` |

### What Happened

The system relies entirely on `docker compose up` to trigger syncs. Once the backend container starts, no recurring syncs occur. Even if CapitolTrades recovered or new House Clerk PDFs were published, the system would never pick them up without a manual container restart.

### Impact

- No mechanism to recover from transient failures
- No mechanism to pick up new disclosures as they're published
- CapitolExposed data (if added to startup) would only sync once per container restart

---

## House Disclosure — PDF Parsing Failure (Known)

| Metric | Value |
|--------|-------|
| Latest disclosure in DB | 2026-06-08 |
| Filings June 9-11 | 9 exist in XML index |
| Successfully parsed | 0 |
| Root cause | `pdfplumber` produces garbled Unicode for newer PDFs |
| Fix | Switch to `pymupdf` in `_parse_ptr_pdf()` |

This was investigated in a previous session. The fix (switching to pymupdf) is documented but not yet implemented.

---

## Startup Log Evidence

```
Syncing CapitolTrades API...
{'source': 'capitol_trades', 'fetched': 76, 'ingested': 0, 'skipped': 76}

Syncing House Clerk disclosures...
{'source': 'house_disclosure', 'fetched': 62, 'ingested': 57, 'skipped': 5}
```

CapitolTrades: 76 fetched, **0 ingested** (all duplicates).
House Disclosure: 62 fetched, **57 ingested** (5 failed PDF parsing).
CapitolExposed: **not called**.

---

## Database State After Docker Rebuild

| Source | Count | Earliest | Latest |
|--------|-------|----------|--------|
| capitol_trades | 7,926 | 2024-04-20 | 2026-01-29 |
| house_disclosure | 57 | 2026-05-13 | 2026-06-08 |
| capitol_exposed | 0 | — | — |
| sec_edgar | 0 | — | — |

sync_checkpoints: **empty** (lost during rebuild)
sync_runs: **empty** (lost during rebuild)

---

## Fixes Required

### Fix 1: Add CapitolExposed to Startup (Immediate)

**File:** `docker-compose.yml`

Add `python -m scripts.sync_live --source capitol_exposed --limit 500` to the startup chain.

This immediately recovers 13+ missing trades from June 9-12.

### Fix 2: Add APScheduler for Recurring Syncs

**Files:**
- `backend/app/scheduler.py` (new)
- `backend/app/main.py` (add startup/shutdown hooks)

Schedule:
- CapitolExposed: every 6 hours
- House Disclosures: every 12 hours
- CapitolTrades: every 24 hours (stale, low priority)

### Fix 3: Switch pdfplumber → pymupdf for House Disclosure

**File:** `backend/app/ingestion/sources/house_disclosure.py`

Replace `_parse_ptr_pdf()` to use `pymupdf` instead of `pdfplumber`. This fixes the garbled Unicode issue for newer PDFs.

### Fix 4: CapitolTrades Staleness Alert (Optional)

Add a staleness check: if `max(disclosure_date)` in CapitolTrades API is > 7 days old, log a warning and skip the sync (avoid wasted API calls).

---

## Priority Order

1. **Fix 1** (CapitolExposed in startup) — immediate data recovery, 5 minutes of work
2. **Fix 2** (APScheduler) — prevents future gaps, 30 minutes of work
3. **Fix 3** (pymupdf) — fixes House Disclosure parsing, 15 minutes of work
4. **Fix 4** (staleness alert) — optional, reduces noise
