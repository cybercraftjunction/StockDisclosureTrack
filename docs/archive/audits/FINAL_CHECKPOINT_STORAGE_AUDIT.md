# FINAL CHECKPOINT STORAGE AUDIT

**Date:** 2026-06-12
**Status:** PASS

---

## AUDIT OBJECTIVES

Identify the actual checkpoint storage mechanism.

---

## FINDINGS

### 1. The `sync_checkpoints` Table EXISTS

**Database evidence:**
```sql
SELECT * FROM sync_checkpoints;
-- source=capitol_trades, last_page=1, last_transaction_date=2026-01-28, last_sync_at=2026-06-12 21:30:18, total_records_synced=0
```

**Model definition:**
```python
# entities.py:281-292
class SyncCheckpoint(Base):
    __tablename__ = "sync_checkpoints"
    source: Mapped[str] = mapped_column(String(64), primary_key=True)
    last_page: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_transaction_date: Mapped[date | None] = mapped_column(Date)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime)
    total_records_synced: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, ...)
```

### 2. How the Table Gets Created

| Path | File | Line | When It Runs |
|------|------|------|--------------|
| Docker startup migration | `scripts/migrate_add_columns.py` | 42 | Docker container start |
| FastAPI app startup | `app/main.py` | 43 | Every app boot |
| Dedicated sync migration | `scripts/migrate_sync_tables.py` | 30 | Manual (redundant) |

**Key:** `migrate_add_columns.py` calls `Base.metadata.create_all(engine)` which creates ALL tables defined in `entities.py`, including `sync_checkpoints`.

### 3. Checkpoint Lifecycle

```
Load checkpoint
  ↓ (sync_service.py:117-120)
  Query SyncCheckpoint by source='capitol_trades'
  watermark = cp.last_transaction_date (2026-01-28)
  ↓
Determine watermark
  ↓ (sync_service.py:141-143)
  if tx_date <= watermark: stop_fetching = True
  ↓
Fetch records
  ↓ (capitol_trades.py:fetch_page)
  API returns newest-first
  ↓
Update checkpoint
  ↓ (sync_service.py:155-156)
  max_date_seen = max(tx_date seen)
  ↓
Persist checkpoint
  ↓ (sync_service.py:163-171)
  Upsert SyncCheckpoint row
  cp.last_transaction_date = max_date_seen
  db.commit()
```

### 4. Code Evidence

**Loading checkpoint:**
```python
# sync_service.py:117-120
cp = self.db.query(SyncCheckpoint).filter(SyncCheckpoint.source == source_name).first()
watermark = cp.last_transaction_date if cp else None
```

**Saving checkpoint:**
```python
# sync_service.py:163-171
if max_date_seen:
    if not cp:
        cp = SyncCheckpoint(source=source_name)
        self.db.add(cp)
    cp.last_transaction_date = max_date_seen
    cp.last_sync_at = datetime.now(timezone.utc)
    cp.total_records_synced = (cp.total_records_synced or 0) + ingested
    self.db.commit()
```

**Stopping condition:**
```python
# sync_service.py:141-143
if watermark and tx_date and tx_date <= watermark:
    logger.info("Reached older records (watermark=%s), stopping.", watermark)
    stop_fetching = True
    break
```

### 5. Restart Validation

- Checkpoint stored in SQLite database (`disclosure.db`)
- Database persists on disk
- Application restart does not affect checkpoint
- Next incremental sync loads checkpoint from DB

### 6. Alternative State Persistence

- No JSON/YAML/pickle files
- No environment variables for state
- No in-memory-only state
- Checkpoint is always DB-backed

---

## RESOLUTION OF CONTRADICTION

The hardening audit's claim ("Checkpoint table `sync_checkpoints` does NOT exist in database") was **factually wrong**.

**Root cause:** The audit author likely checked the table before `migrate_sync_tables.py` was run, or checked a fresh database. However:
1. `migrate_add_columns.py` (which Docker actually runs) already creates the table
2. `migrate_sync_tables.py` is redundant — never run by Docker
3. The audit conflated "this specific migration script hasn't been run" with "the table doesn't exist"

---

## VERDICT: **PASS**

| Check | Status | Evidence |
|-------|--------|----------|
| Table exists | PASS | `sync_checkpoints` has 1 row |
| Checkpoint persists | PASS | Watermark `2026-01-28` stored in DB |
| Survives restart | PASS | Checkpoint in DB, not memory |
| Incremental sync loads state | PASS | `sync_service.py:117-120` queries DB |
| Historical records not reprocessed | PASS | Watermark stops fetching |
| No alternative state persistence | PASS | DB-only, no files/env vars |
