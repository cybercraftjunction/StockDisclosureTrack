"""
Migration: Add source_fingerprint to trades, confidence_breakdown to inferred_positions.
Creates missing tables and columns for both SQLite (local dev) and Postgres (Docker).

Run with: python -m scripts.migrate_add_columns
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import engine
from app.models.entities import Base
from sqlalchemy import text, inspect


def column_exists(conn, table: str, column: str) -> bool:
    """Check if a column exists in a table."""
    try:
        inspector = inspect(conn)
        columns = [c["name"] for c in inspector.get_columns(table)]
        return column in columns
    except Exception:
        return False


def table_exists(conn, table: str) -> bool:
    """Check if a table exists."""
    try:
        inspector = inspect(conn)
        return table in inspector.get_table_names()
    except Exception:
        return False


def migrate():
    print("=== DisclosureTrack Migration ===\n")

    # Step 1: Create all missing tables from SQLAlchemy models
    print("Step 1: Creating missing tables...")
    try:
        Base.metadata.create_all(engine)
        print("  All tables created/verified")
    except Exception as e:
        print(f"  Error creating tables: {e}")

    # Step 2: Add denormalized columns to trades
    print("\nStep 2: Adding denormalized columns to trades...")
    denorm_cols = [
        ("politician_slug", "VARCHAR(128)"),
        ("politician_name", "VARCHAR(255)"),
        ("asset_name", "VARCHAR(255)"),
        ("source_system", "VARCHAR(64)"),
        ("source_fingerprint", "VARCHAR(128)"),
    ]
    with engine.begin() as conn:
        for col_name, col_type in denorm_cols:
            if not column_exists(conn, "trades", col_name):
                try:
                    conn.execute(text(f"ALTER TABLE trades ADD COLUMN {col_name} {col_type}"))
                    print(f"  Added {col_name}")
                except Exception as e:
                    print(f"  Error adding {col_name}: {e}")
            else:
                print(f"  {col_name} already exists")

    # Step 3: Add indexes and fix constraints
    print("\nStep 3: Adding indexes and fixing constraints...")
    with engine.begin() as conn:
        for idx_col in ["source_fingerprint", "source_system", "politician_slug"]:
            try:
                conn.execute(text(
                    f"CREATE INDEX IF NOT EXISTS ix_trades_{idx_col} ON trades ({idx_col})"
                ))
                print(f"  Created index on {idx_col}")
            except Exception as e:
                print(f"  Index {idx_col} note: {e}")

        # Drop old unique constraint that uses source_hash (now use source_fingerprint)
        try:
            conn.execute(text("ALTER TABLE trades DROP CONSTRAINT uq_trade_dedup"))
            print("  Dropped old uq_trade_dedup constraint")
        except Exception as e:
            # SQLite doesn't support DROP CONSTRAINT — need to recreate table
            if "no such constraint" in str(e).lower() or "not supported" in str(e).lower():
                print("  Note: Cannot drop constraint in SQLite (skip if first run)")
            else:
                print(f"  Constraint drop note: {e}")

    # Step 4: Add confidence_breakdown to inferred_positions
    print("\nStep 4: Adding confidence_breakdown to inferred_positions...")
    with engine.begin() as conn:
        if table_exists(conn, "inferred_positions"):
            if not column_exists(conn, "inferred_positions", "confidence_breakdown"):
                try:
                    # Use JSON for SQLite, JSONB for Postgres
                    db_url = str(engine.url)
                    col_type = "JSONB" if "postgresql" in db_url else "JSON"
                    conn.execute(text(
                        f"ALTER TABLE inferred_positions ADD COLUMN confidence_breakdown {col_type}"
                    ))
                    print("  Added confidence_breakdown column")
                except Exception as e:
                    print(f"  Error: {e}")
            else:
                print("  confidence_breakdown already exists")
        else:
            print("  inferred_positions table not found (will be created by create_all)")

    # Step 5: Add position_id to position_evidence
    print("\nStep 5: Adding position_id to position_evidence...")
    with engine.begin() as conn:
        if table_exists(conn, "position_evidence"):
            if not column_exists(conn, "position_evidence", "position_id"):
                try:
                    db_url = str(engine.url)
                    if "postgresql" in db_url:
                        conn.execute(text(
                            "ALTER TABLE position_evidence ADD COLUMN position_id INTEGER REFERENCES inferred_positions(id)"
                        ))
                    else:
                        conn.execute(text(
                            "ALTER TABLE position_evidence ADD COLUMN position_id INTEGER"
                        ))
                    print("  Added position_id column")
                except Exception as e:
                    print(f"  Error: {e}")
            else:
                print("  position_id already exists")
        else:
            print("  position_evidence table not found (will be created by create_all)")

    # Step 5.5: Backfill position_id from inferred_positions
    print("\nStep 5.5: Backfilling position_id...")
    with engine.begin() as conn:
        if table_exists(conn, "position_evidence") and table_exists(conn, "inferred_positions"):
            try:
                if "postgresql" in str(engine.url):
                    result = conn.execute(text("""
                        UPDATE position_evidence pe
                        SET position_id = ip.id
                        FROM inferred_positions ip
                        WHERE pe.politician_id = ip.politician_id
                          AND pe.ticker = ip.ticker
                          AND pe.position_id IS NULL
                    """))
                else:
                    # SQLite doesn't support UPDATE FROM, use subquery
                    result = conn.execute(text("""
                        UPDATE position_evidence
                        SET position_id = (
                            SELECT ip.id FROM inferred_positions ip
                            WHERE ip.politician_id = position_evidence.politician_id
                              AND ip.ticker = position_evidence.ticker
                            LIMIT 1
                        )
                        WHERE position_id IS NULL
                    """))
                print(f"  Backfilled {result.rowcount} position_id values")
            except Exception as e:
                print(f"  Backfill error: {e}")
        else:
            print("  Tables not found, skipping backfill")

    # Step 6: Purge synthetic data
    print("\nStep 6: Purging synthetic data...")
    # Only purge if source_system column exists (indicates old schema)
    with engine.begin() as check_conn:
        has_source_sys = column_exists(check_conn, "trades", "source_system")

    if has_source_sys:
        # Delete in FK-safe order, each in its own transaction
        purge_steps = [
            ("position_evidence", "DELETE FROM position_evidence WHERE disclosure_id IN (SELECT id FROM trades WHERE source_system IS NULL)"),
            ("position_evidence (orphan)", "DELETE FROM position_evidence WHERE politician_id IN (SELECT id FROM individuals WHERE id NOT IN (SELECT DISTINCT individual_id FROM trades WHERE source_system IS NOT NULL))"),
            ("trade_performance", "DELETE FROM trade_performance WHERE trade_id IN (SELECT id FROM trades WHERE source_system IS NULL)"),
            ("trades", "DELETE FROM trades WHERE source_system IS NULL"),
            ("individuals", "DELETE FROM individuals WHERE id NOT IN (SELECT DISTINCT individual_id FROM trades)"),
            ("organizations", "DELETE FROM organizations WHERE id NOT IN (SELECT DISTINCT organization_id FROM individuals WHERE organization_id IS NOT NULL)"),
        ]
        for label, sql in purge_steps:
            try:
                with engine.begin() as conn:
                    result = conn.execute(text(sql))
                    print(f"  Purged {result.rowcount} from {label}")
            except Exception as e:
                print(f"  Note: {label}: {e}")
        else:
            print("  source_system column missing — skipping purge (first run)")

    # Step 7: Add unique constraint on source_fingerprint + individual_id
    print("\nStep 7: Adding unique constraint on source_fingerprint...")
    with engine.begin() as conn:
        try:
            db_url = str(engine.url)
            if "postgresql" in db_url:
                conn.execute(text(
                    "ALTER TABLE trades ADD CONSTRAINT uq_trade_source_fingerprint "
                    "UNIQUE (source_fingerprint, individual_id)"
                ))
            else:
                # SQLite: check if constraint exists, skip if not supported
                try:
                    conn.execute(text(
                        "CREATE UNIQUE INDEX IF NOT EXISTS uq_trade_source_fingerprint "
                        "ON trades (source_fingerprint, individual_id)"
                    ))
                except Exception:
                    print("  Note: SQLite constraint already exists or not supported")
            print("  Added unique constraint on (source_fingerprint, individual_id)")
        except Exception as e:
            if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                print("  Constraint already exists")
            else:
                print(f"  Constraint note: {e}")

    # Step 8: Drop deprecated tables
    print("\nStep 8: Dropping deprecated tables...")
    deprecated_tables = ["holding_changes", "portfolio_summary_snapshots", "portfolio_holdings", "estimated_positions"]
    with engine.begin() as conn:
        for tbl in deprecated_tables:
            if table_exists(conn, tbl):
                try:
                    conn.execute(text(f"DROP TABLE IF EXISTS {tbl}"))
                    print(f"  Dropped {tbl}")
                except Exception as e:
                    print(f"  Drop {tbl} note: {e}")
            else:
                print(f"  {tbl} not found (already dropped)")

    # Step 9: Add last_disclosure_date to sync_checkpoints
    print("\nStep 9: Adding last_disclosure_date to sync_checkpoints...")
    with engine.begin() as conn:
        if table_exists(conn, "sync_checkpoints"):
            if not column_exists(conn, "sync_checkpoints", "last_disclosure_date"):
                try:
                    conn.execute(text(
                        "ALTER TABLE sync_checkpoints ADD COLUMN last_disclosure_date DATE"
                    ))
                    print("  Added last_disclosure_date column")
                except Exception as e:
                    print(f"  Error: {e}")
            else:
                print("  last_disclosure_date already exists")
        else:
            print("  sync_checkpoints table not found (will be created by create_all)")

    print("\n=== Migration complete! ===")


def migrate_canonicalization():
    """Phase 1: Add canonicalization columns and source_authority table."""
    print("\n=== Canonicalization Migration ===\n")

    # Step 10: Add canonicalization columns to trades
    print("Step 10: Adding canonicalization columns to trades...")
    canon_cols = [
        ("canonical_trade_id", "INTEGER REFERENCES trades(id)"),
        ("candidate_fingerprint", "VARCHAR(128)"),
    ]
    with engine.begin() as conn:
        for col_name, col_type in canon_cols:
            if not column_exists(conn, "trades", col_name):
                try:
                    conn.execute(text(
                        f"ALTER TABLE trades ADD COLUMN {col_name} {col_type}"
                    ))
                    print(f"  Added {col_name}")
                except Exception as e:
                    print(f"  Error adding {col_name}: {e}")
            else:
                print(f"  {col_name} already exists")

    # Step 11: Create source_authority table
    print("\nStep 11: Creating source_authority table...")
    with engine.begin() as conn:
        if not table_exists(conn, "source_authority"):
            try:
                db_url = str(engine.url)
                if "postgresql" in db_url:
                    conn.execute(text("""
                        CREATE TABLE source_authority (
                            source_system VARCHAR(64) PRIMARY KEY,
                            authority_rank INTEGER NOT NULL,
                            source_type VARCHAR(32) NOT NULL,
                            description TEXT,
                            is_active BOOLEAN DEFAULT TRUE
                        )
                    """))
                else:
                    conn.execute(text("""
                        CREATE TABLE source_authority (
                            source_system VARCHAR(64) PRIMARY KEY,
                            authority_rank INTEGER NOT NULL,
                            source_type VARCHAR(32) NOT NULL,
                            description TEXT,
                            is_active INTEGER DEFAULT 1
                        )
                    """))
                print("  Created source_authority table")
            except Exception as e:
                print(f"  Error creating source_authority: {e}")
        else:
            print("  source_authority already exists")

        # Seed source_authority data
        seed_data = [
            ("house_disclosure", 100, "government", "House Clerk XML+PDF filings"),
            ("capitol_exposed", 100, "government", "Senate disclosure aggregator"),
            ("capitol_trades", 50, "enrichment", "CapitolTrades API (both chambers)"),
            ("sec_edgar", 25, "third_party", "SEC EDGAR Form 4 (insiders only)"),
        ]
        for source, rank, stype, desc in seed_data:
            try:
                if "postgresql" in str(engine.url):
                    conn.execute(text(
                        "INSERT INTO source_authority "
                        "(source_system, authority_rank, source_type, description, is_active) "
                        "VALUES (:source, :rank, :stype, :desc, TRUE) "
                        "ON CONFLICT (source_system) DO UPDATE SET "
                        "authority_rank = :rank, source_type = :stype, description = :desc"
                    ), {"source": source, "rank": rank, "stype": stype, "desc": desc})
                else:
                    conn.execute(text(
                        "INSERT OR REPLACE INTO source_authority "
                        "(source_system, authority_rank, source_type, description, is_active) "
                        "VALUES (:source, :rank, :stype, :desc, 1)"
                    ), {"source": source, "rank": rank, "stype": stype, "desc": desc})
            except Exception as e:
                print(f"  Note seeding {source}: {e}")
        print("  Seeded source_authority with 4 sources")

    # Step 12: Add indexes on canonicalization columns
    print("\nStep 12: Adding indexes on canonicalization columns...")
    with engine.begin() as conn:
        for idx_col in ["candidate_fingerprint", "canonical_trade_id"]:
            try:
                conn.execute(text(
                    f"CREATE INDEX IF NOT EXISTS ix_trades_{idx_col} ON trades ({idx_col})"
                ))
                print(f"  Created index on {idx_col}")
            except Exception as e:
                print(f"  Index {idx_col} note: {e}")

    print("\n=== Canonicalization migration complete! ===")


def migrate_cross_source_matches():
    """Phase 2: Create cross_source_matches table for validation."""
    print("\n=== Cross-Source Matches Migration ===\n")

    # Step 13: Create cross_source_matches table
    print("Step 13: Creating cross_source_matches table...")
    with engine.begin() as conn:
        if not table_exists(conn, "cross_source_matches"):
            try:
                db_url = str(engine.url)
                if "postgresql" in db_url:
                    conn.execute(text("""
                        CREATE TABLE cross_source_matches (
                            id SERIAL PRIMARY KEY,
                            trade_a_id INTEGER NOT NULL REFERENCES trades(id),
                            trade_b_id INTEGER NOT NULL REFERENCES trades(id),
                            source_a VARCHAR(64) NOT NULL,
                            source_b VARCHAR(64) NOT NULL,
                            relaxed_fingerprint VARCHAR(128) NOT NULL,
                            match_score FLOAT NOT NULL,
                            classification VARCHAR(32) NOT NULL,
                            signal_breakdown TEXT,
                            validation_status VARCHAR(32) DEFAULT 'pending_validation',
                            decision_reason TEXT,
                            reviewed_by VARCHAR(128),
                            review_timestamp TIMESTAMP WITH TIME ZONE,
                            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                            validated_at TIMESTAMP WITH TIME ZONE
                        )
                    """))
                else:
                    conn.execute(text("""
                        CREATE TABLE cross_source_matches (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            trade_a_id INTEGER NOT NULL REFERENCES trades(id),
                            trade_b_id INTEGER NOT NULL REFERENCES trades(id),
                            source_a VARCHAR(64) NOT NULL,
                            source_b VARCHAR(64) NOT NULL,
                            relaxed_fingerprint VARCHAR(128) NOT NULL,
                            match_score REAL NOT NULL,
                            classification VARCHAR(32) NOT NULL,
                            signal_breakdown TEXT,
                            validation_status VARCHAR(32) DEFAULT 'pending_validation',
                            decision_reason TEXT,
                            reviewed_by VARCHAR(128),
                            review_timestamp TIMESTAMP,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            validated_at TIMESTAMP
                        )
                    """))
                print("  Created cross_source_matches table")
            except Exception as e:
                print(f"  Error creating cross_source_matches: {e}")
        else:
            print("  cross_source_matches already exists")

    # Step 14: Add indexes on cross_source_matches
    print("\nStep 14: Adding indexes on cross_source_matches...")
    with engine.begin() as conn:
        indexes = [
            ("ix_cross_source_matches_relaxed_fp", "relaxed_fingerprint"),
            ("ix_cross_source_matches_classification", "classification"),
            ("ix_cross_source_matches_validation_status", "validation_status"),
        ]
        for idx_name, idx_col in indexes:
            try:
                conn.execute(text(
                    f"CREATE INDEX IF NOT EXISTS {idx_name} ON cross_source_matches ({idx_col})"
                ))
                print(f"  Created index on {idx_col}")
            except Exception as e:
                print(f"  Index {idx_col} note: {e}")

    print("\n=== Cross-Source Matches migration complete! ===")


def migrate_merge_operations():
    """Create merge_operations table for deployment-scoped rollback."""
    print("\n=== Migrating merge_operations table... ===")
    
    # Step 15: Create merge_operations table
    print("\nStep 15: Creating merge_operations table...")
    with engine.begin() as conn:
        if not table_exists(conn, "merge_operations"):
            try:
                conn.execute(text("""
                    CREATE TABLE merge_operations (
                        id SERIAL PRIMARY KEY,
                        deployment_id VARCHAR(128) NOT NULL,
                        merge_batch_id VARCHAR(128) NOT NULL,
                        trade_id INTEGER NOT NULL REFERENCES trades(id),
                        canonical_trade_id INTEGER NOT NULL REFERENCES trades(id),
                        source_system VARCHAR(64) NOT NULL,
                        match_score REAL NOT NULL,
                        classification VARCHAR(32) NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                print("  Created merge_operations table")
            except Exception as e:
                print(f"  Error creating merge_operations: {e}")
        else:
            print("  merge_operations already exists")

    # Step 16: Add indexes on merge_operations
    print("\nStep 16: Adding indexes on merge_operations...")
    with engine.begin() as conn:
        indexes = [
            ("ix_merge_operations_deployment_id", "deployment_id"),
            ("ix_merge_operations_merge_batch_id", "merge_batch_id"),
        ]
        for idx_name, idx_col in indexes:
            try:
                conn.execute(text(
                    f"CREATE INDEX IF NOT EXISTS {idx_name} ON merge_operations ({idx_col})"
                ))
                print(f"  Created index on {idx_col}")
            except Exception as e:
                print(f"  Index {idx_col} note: {e}")

    print("\n=== Merge Operations migration complete! ===")


def migrate_source_coverage_health():
    """Step 17: Add health tracking columns to source_coverage."""
    print("\n=== Source Coverage Health Migration ===")

    health_columns = [
        ("last_successful_sync", "TIMESTAMP"),
        ("last_attempted_sync", "TIMESTAMP"),
        ("newest_disclosure_date", "DATE"),
        ("records_fetched", "INTEGER DEFAULT 0"),
        ("records_ingested", "INTEGER DEFAULT 0"),
        ("records_skipped", "INTEGER DEFAULT 0"),
        ("failure_count", "INTEGER DEFAULT 0"),
        ("last_error", "TEXT"),
        ("is_stale", "BOOLEAN DEFAULT FALSE"),
        ("stale_threshold_days", "INTEGER DEFAULT 7"),
    ]

    print("\nStep 17: Adding health columns to source_coverage...")
    with engine.begin() as conn:
        for col_name, col_type in health_columns:
            if not column_exists(conn, "source_coverage", col_name):
                try:
                    conn.execute(text(
                        f"ALTER TABLE source_coverage ADD COLUMN {col_name} {col_type}"
                    ))
                    print(f"  Added {col_name}")
                except Exception as e:
                    print(f"  {col_name} note: {e}")
            else:
                print(f"  {col_name} already exists")

    print("\n=== Source Coverage Health migration complete! ===")


def migrate_source_coverage_extended():
    """Step 18: Add extended health tracking columns to source_coverage."""
    print("\n=== Source Coverage Extended Migration ===")

    extended_columns = [
        ("newest_transaction_date", "DATE"),
        ("parser_failure_count", "INTEGER DEFAULT 0"),
        ("last_parser_error", "TEXT"),
        ("last_sync_duration_seconds", "NUMERIC(10,2)"),
        ("warning_threshold_hours", "INTEGER"),
        ("critical_threshold_hours", "INTEGER"),
        ("alert_level", "VARCHAR(32)"),
    ]

    print("\nStep 18: Adding extended health columns to source_coverage...")
    with engine.begin() as conn:
        for col_name, col_type in extended_columns:
            if not column_exists(conn, "source_coverage", col_name):
                try:
                    conn.execute(text(
                        f"ALTER TABLE source_coverage ADD COLUMN {col_name} {col_type}"
                    ))
                    print(f"  Added {col_name}")
                except Exception as e:
                    print(f"  {col_name} note: {e}")
            else:
                print(f"  {col_name} already exists")

    print("\n=== Source Coverage Extended migration complete! ===")


if __name__ == "__main__":
    migrate()
    migrate_canonicalization()
    migrate_cross_source_matches()
    migrate_merge_operations()
    migrate_source_coverage_health()
    migrate_source_coverage_extended()
