"""
Backfill sector data for all assets with NULL sector_id.

Uses the sector enrichment service (local mapping + Yahoo Finance fallback).
Run seed_sector_mapping.py first to populate the local mapping table.

Run with: python -m scripts.backfill_sectors
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.models.entities import Asset, Sector
from app.services.sector_enrichment import lookup_sector_with_fallback


def main():
    db = SessionLocal()
    try:
        assets_without_sector = (
            db.query(Asset).filter(Asset.sector_id.is_(None)).all()
        )
        print(f"Found {len(assets_without_sector)} assets without sector data")

        enriched = 0
        failed = 0
        for i, asset in enumerate(assets_without_sector, 1):
            sector_name = lookup_sector_with_fallback(db, asset.ticker)
            if sector_name:
                # Upsert the sector
                sector = db.query(Sector).filter(Sector.name == sector_name).first()
                if not sector:
                    sector = Sector(name=sector_name)
                    db.add(sector)
                    db.flush()
                asset.sector_id = sector.id
                enriched += 1
                print(f"  [{i}/{len(assets_without_sector)}] {asset.ticker} -> {sector_name}")
            else:
                failed += 1
                print(f"  [{i}/{len(assets_without_sector)}] {asset.ticker} -> UNKNOWN")

        db.commit()
        print(f"\nDone. Enriched: {enriched}, Unknown: {failed}")

        # Summary
        total = db.query(Asset).count()
        with_sector = db.query(Asset).filter(Asset.sector_id.isnot(None)).count()
        print(f"Assets with sector: {with_sector}/{total}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
