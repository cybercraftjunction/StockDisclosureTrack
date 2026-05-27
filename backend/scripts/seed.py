"""
Seed database with representative politicians, insiders, trades, and price history.
Run: python -m scripts.seed
"""
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.analytics.lag import compute_disclosure_lag, transparency_score_from_lag
from app.analytics.performance import compute_trade_returns, is_winning_trade
from app.database import Base, SessionLocal, engine
from app.models.entities import (
    Asset,
    Individual,
    MarketCapCategory,
    Organization,
    PersonType,
    PortfolioSnapshot,
    PriceHistory,
    Sector,
    Trade,
    TradePerformance,
    TransactionType,
)
from app.services.trade_service import make_source_hash

SECTORS = [
    "Technology",
    "Healthcare",
    "Financials",
    "Energy",
    "Industrials",
    "Consumer",
    "Defense",
]

INDIVIDUALS = [
    {
        "slug": "nancy-pelosi",
        "full_name": "Nancy Pelosi",
        "person_type": PersonType.politician,
        "title": "Former Speaker",
        "party": "D",
        "state": "CA",
        "org": "U.S. House of Representatives",
        "bio": "Senior congressional leader with extensive disclosed technology and options activity.",
    },
    {
        "slug": "dan-crenshaw",
        "full_name": "Dan Crenshaw",
        "person_type": PersonType.politician,
        "title": "Representative",
        "party": "R",
        "state": "TX",
        "org": "U.S. House of Representatives",
        "bio": "House member with diversified public disclosure portfolio.",
    },
    {
        "slug": "josh-gottheimer",
        "full_name": "Josh Gottheimer",
        "person_type": PersonType.politician,
        "title": "Representative",
        "party": "D",
        "state": "NJ",
        "org": "U.S. House of Representatives",
        "bio": "Active trader across financial and technology sectors per public filings.",
    },
    {
        "slug": "tim-cook",
        "full_name": "Tim Cook",
        "person_type": PersonType.insider,
        "title": "CEO",
        "party": None,
        "state": "CA",
        "org": "Apple Inc.",
        "bio": "Apple CEO with recurring Form 4 stock sale disclosures.",
    },
    {
        "slug": "satya-nadella",
        "full_name": "Satya Nadella",
        "person_type": PersonType.insider,
        "title": "CEO",
        "party": None,
        "state": "WA",
        "org": "Microsoft Corporation",
        "bio": "Microsoft CEO with scheduled equity compensation sales.",
    },
]

ASSETS = [
    ("NVDA", "NVIDIA Corporation", "Technology", "mega", 120.0),
    ("AAPL", "Apple Inc.", "Technology", "mega", 220.0),
    ("MSFT", "Microsoft Corporation", "Technology", "mega", 420.0),
    ("JPM", "JPMorgan Chase & Co.", "Financials", "large", 195.0),
    ("UNH", "UnitedHealth Group", "Healthcare", "large", 520.0),
    ("XOM", "Exxon Mobil Corporation", "Energy", "large", 115.0),
    ("LMT", "Lockheed Martin Corporation", "Defense", "large", 450.0),
    ("GOOGL", "Alphabet Inc.", "Technology", "mega", 175.0),
]

TRADE_TEMPLATES = [
    ("nancy-pelosi", "NVDA", "buy", 30, 500000, 1000000),
    ("nancy-pelosi", "AAPL", "buy", 45, 250000, 500000),
    ("dan-crenshaw", "XOM", "buy", 20, 15000, 50000),
    ("dan-crenshaw", "LMT", "sell", 25, 50000, 250000),
    ("josh-gottheimer", "JPM", "buy", 15, 100000, 250000),
    ("josh-gottheimer", "MSFT", "partial_sale", 22, 50000, 150000),
    ("tim-cook", "AAPL", "sell", 10, 1000000, 5000000),
    ("tim-cook", "AAPL", "sell", 35, 500000, 2500000),
    ("satya-nadella", "MSFT", "sell", 12, 2000000, 10000000),
    ("satya-nadella", "MSFT", "option", 18, 100000, 500000),
    ("nancy-pelosi", "GOOGL", "buy", 28, 100000, 500000),
    ("josh-gottheimer", "UNH", "buy", 40, 75000, 200000),
]


def generate_prices(base: float, days: int = 400) -> list[tuple[date, Decimal]]:
    prices = []
    price = Decimal(str(base))
    start = date.today() - timedelta(days=days)
    for i in range(days):
        d = start + timedelta(days=i)
        drift = Decimal("0.0008") if i % 7 != 0 else Decimal("-0.002")
        price = (price * (1 + drift)).quantize(Decimal("0.0001"))
        prices.append((d, price))
    return prices


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Individual).count() > 0:
            print("Database already seeded.")
            return

        sectors = {name: Sector(name=name) for name in SECTORS}
        for s in sectors.values():
            db.add(s)
        db.flush()

        orgs = {}
        for ind in INDIVIDUALS:
            org_name = ind["org"]
            if org_name not in orgs:
                orgs[org_name] = Organization(name=org_name, org_type="government" if "House" in org_name or "Senate" in org_name else "corporate")
                db.add(orgs[org_name])
        db.flush()

        individuals = {}
        for data in INDIVIDUALS:
            person = Individual(
                slug=data["slug"],
                full_name=data["full_name"],
                person_type=data["person_type"],
                title=data["title"],
                party=data["party"],
                state=data["state"],
                bio=data["bio"],
                organization_id=orgs[data["org"]].id,
            )
            db.add(person)
            individuals[data["slug"]] = person
        db.flush()

        assets = {}
        for ticker, name, sector, cap, base in ASSETS:
            asset = Asset(
                ticker=ticker,
                company_name=name,
                sector_id=sectors[sector].id,
                market_cap_category=MarketCapCategory(cap),
            )
            db.add(asset)
            db.flush()
            assets[ticker] = asset
            for d, p in generate_prices(base):
                db.add(PriceHistory(asset_id=asset.id, price_date=d, close_price=p, volume=1000000))
        db.flush()

        today = date.today()
        for slug, ticker, tx_type, lag_days, amin, amax in TRADE_TEMPLATES:
            ind = individuals[slug]
            asset = assets[ticker]
            tx_date = today - timedelta(days=lag_days + 60)
            disc_date = tx_date + timedelta(days=lag_days)
            est = Decimal(str((amin + amax) / 2))
            tx_enum = TransactionType(tx_type)
            sh = make_source_hash(ind.id, ticker, tx_date, tx_enum.value, amin)
            trade = Trade(
                individual_id=ind.id,
                asset_id=asset.id,
                transaction_type=tx_enum,
                amount_min=Decimal(str(amin)),
                amount_max=Decimal(str(amax)),
                estimated_value=est,
                transaction_date=tx_date,
                disclosure_date=disc_date,
                disclosure_lag_days=compute_disclosure_lag(tx_date, disc_date),
                source_url=f"https://disclosures.example/filing/{sh}",
                source_hash=sh,
            )
            db.add(trade)
            db.flush()
            prices = {p.price_date: p.close_price for p in db.query(PriceHistory).filter(PriceHistory.asset_id == asset.id).all()}
            returns = compute_trade_returns(tx_enum.value, tx_date, prices)
            db.add(
                TradePerformance(
                    trade_id=trade.id,
                    return_7d=returns.get("return_7d"),
                    return_30d=returns.get("return_30d"),
                    return_90d=returns.get("return_90d"),
                    return_180d=returns.get("return_180d"),
                    return_365d=returns.get("return_365d"),
                    is_winner=is_winning_trade(returns.get("return_30d")),
                )
            )

        snapshot_date = today - timedelta(days=5)
        portfolio_weights = {
            "nancy-pelosi": [("NVDA", 35), ("AAPL", 25), ("GOOGL", 20), ("MSFT", 20)],
            "dan-crenshaw": [("XOM", 40), ("LMT", 35), ("JPM", 25)],
            "josh-gottheimer": [("JPM", 30), ("MSFT", 30), ("UNH", 40)],
            "tim-cook": [("AAPL", 95), ("MSFT", 5)],
            "satya-nadella": [("MSFT", 90), ("NVDA", 10)],
        }
        for slug, holdings in portfolio_weights.items():
            ind = individuals[slug]
            for ticker, weight in holdings:
                db.add(
                    PortfolioSnapshot(
                        individual_id=ind.id,
                        asset_id=assets[ticker].id,
                        snapshot_date=snapshot_date,
                        weight_pct=Decimal(str(weight)),
                        estimated_value=Decimal(str(weight * 10000)),
                    )
                )

        for ind in individuals.values():
            lags = [
                t.disclosure_lag_days
                for t in db.query(Trade).filter(Trade.individual_id == ind.id).all()
                if t.disclosure_lag_days
            ]
            if lags:
                avg = sum(lags) / len(lags)
                ind.avg_disclosure_lag_days = round(avg, 2)
                ind.transparency_score = transparency_score_from_lag(avg)
            rets = [
                float(p.return_30d)
                for p in db.query(TradePerformance)
                .join(Trade)
                .filter(Trade.individual_id == ind.id, TradePerformance.return_30d.isnot(None))
                .all()
            ]
            if rets:
                ind.win_rate = round(sum(1 for r in rets if r > 0) / len(rets) * 100, 2)

        db.commit()
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
