# DEDUPLICATION VALIDATION TEST — EXECUTION PLAN

**Date:** 2026-06-12
**Status:** PENDING EXECUTION

---

## Current State

| Metric | Value |
|--------|-------|
| Checkpoint | `last_transaction_date = 2026-01-28` |
| Total trades in DB | 8,603 |
| Trades with `transaction_date > 2025-12-01` | 104 |
| Unique fingerprints | 8,603 |
| Duplicate fingerprints | 0 |

---

## Test Steps

### Step 1: Record current state

```sql
-- Checkpoint
SELECT * FROM sync_checkpoints WHERE source = 'capitol_trades';
-- Expected: last_transaction_date = 2026-01-28

-- DB count
SELECT COUNT(*) FROM trades;
-- Expected: 8,603
```

### Step 2: Move checkpoint back

```sql
UPDATE sync_checkpoints 
SET last_transaction_date = '2025-12-01' 
WHERE source = 'capitol_trades';
```

### Step 3: Run incremental sync

```bash
cd /mnt/c/Users/chromeworld/Desktop/StockTracker/backend
python -m scripts.sync_live --source capitol --incremental --max-pages 2
```

Capture output:
- `pages_processed`
- `ingested`
- `skipped`

### Step 4: Verify results

```sql
-- DB count unchanged
SELECT COUNT(*) FROM trades;
-- Expected: 8,603

-- Checkpoint updated to max date seen
SELECT last_transaction_date FROM sync_checkpoints WHERE source = 'capitol_trades';
```

### Step 5: Restore checkpoint

```sql
UPDATE sync_checkpoints 
SET last_transaction_date = '2026-01-28' 
WHERE source = 'capitol_trades';
```

### Step 6: Write final report

Save results to `FINAL_DEDUPLICATION_VALIDATION.md`

---

## Expected Outcome

| Metric | Expected |
|--------|----------|
| `pages_processed` | 2 |
| `ingested` | 0 |
| `skipped` | ~104 |
| DB count before | 8,603 |
| DB count after | 8,603 |
| Checkpoint restored | `2026-01-28` |

---

## Verification Checklist

| Check | Status |
|-------|--------|
| Records reach dedup layer | Pending |
| Existing disclosures detected | Pending |
| `ingest_trade_record()` returns None | Pending |
| `skipped > 0` | Pending |
| `ingested = 0` | Pending |
| DB count unchanged | Pending |
| Checkpoint restored | Pending |

---

## Verdict

**PENDING** — Awaiting execution

If:
- `ingested = 0`
- `skipped > 0`
- Database count unchanged

Then mark:
- DEDUPLICATION = PASS
- INGESTION SUBSYSTEM: FULLY VALIDATED
- PRODUCTION READY
