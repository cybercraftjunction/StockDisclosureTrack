"""Senate Stock Watcher aggregate JSON (senator disclosures)."""

from app.ingestion.sources.house_stock_watcher import HouseStockWatcherSource

SENATE_TRANSACTIONS_URL = (
    "https://senate-stock-watcher-data.s3-us-west-2.amazonaws.com/aggregate/all_transactions.json"
)


class SenateStockWatcherSource(HouseStockWatcherSource):
    def normalize_row(self, row: dict) -> dict | None:
        record = super().normalize_row(row)
        if not record:
            return None
        record["title"] = "Senator"
        record["organization_name"] = "U.S. Senate"
        record["filing_type"] = "Senate PTR"
        record["source"] = "senate_stock_watcher"
        if record.get("filing_external_id"):
            record["filing_external_id"] = record["filing_external_id"].replace("house-", "senate-")
        return record

    def __init__(self, url: str = SENATE_TRANSACTIONS_URL, **kwargs):
        super().__init__(url=url, **kwargs)
