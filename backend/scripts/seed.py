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
    {
        "slug": "donald-trump",
        "full_name": "Donald Trump",
        "person_type": PersonType.politician,
        "title": "Former President",
        "party": "R",
        "state": "FL",
        "org": "U.S. Government (Executive)",
        "bio": "Former U.S. President with widely scrutinized financial disclosures.",
    },
    {
        "slug": "leopold-aschenbrenner",
        "full_name": "Leopold Aschenbrenner",
        "person_type": PersonType.insider,
        "title": "Fund Manager",
        "party": None,
        "state": "CA",
        "org": "Independent / AI-focused fund",
        "bio": "AI-focused fund manager and public commentator on technology and security.",
    },
    {
        "slug": "sara-jacobs",
        "full_name": "Sara Jacobs",
        "person_type": PersonType.politician,
        "title": "Representative",
        "party": "D",
        "state": "CA",
        "org": "U.S. House of Representatives",
        "bio": "Member of Congress with public financial disclosures.",
    },
    {
        "slug": "cleo-fields",
        "full_name": "Cleo Fields",
        "person_type": PersonType.politician,
        "title": "Representative",
        "party": "D",
        "state": "LA",
        "org": "U.S. House of Representatives",
        "bio": "Louisiana representative with historical financial disclosure activity.",
    },
    {
        "slug": "1789-capital",
        "full_name": "1789 Capital",
        "person_type": PersonType.insider,
        "title": "Investment Firm",
        "party": None,
        "state": "FL",
        "org": "1789 Capital",
        "bio": "Investment firm associated with Donald Trump Jr. and public market activity.",
    },
    {
        "slug": "tony-wied",
        "full_name": "Tony Wied",
        "person_type": PersonType.politician,
        "title": "Representative",
        "party": "R",
        "state": "WI",
        "org": "U.S. House of Representatives",
        "bio": "Midwestern political figure with disclosed trading activity.",
    },
    {
        "slug": "john-fetterman",
        "full_name": "John Fetterman",
        "person_type": PersonType.politician,
        "title": "Senator",
        "party": "D",
        "state": "PA",
        "org": "U.S. Senate",
        "bio": "U.S. Senator with publicly reported investments and disclosures.",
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
    ("TSLA", "Tesla, Inc.", "Consumer", "mid", 200.0),
    ("META", "Meta Platforms, Inc.", "Technology", "mega", 300.0),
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
    ("donald-trump", "XOM", "buy", 60, 500000, 2000000),
    ("donald-trump", "TSLA", "buy", 90, 250000, 1000000),
    ("leopold-aschenbrenner", "NVDA", "buy", 20, 100000, 500000),
    ("leopold-aschenbrenner", "MSFT", "buy", 35, 150000, 600000),
    ("sara-jacobs", "META", "buy", 25, 50000, 200000),
    ("cleo-fields", "JPM", "buy", 30, 25000, 150000),
    ("1789-capital", "TSLA", "buy", 15, 300000, 1200000),
    ("1789-capital", "NVDA", "buy", 22, 400000, 1500000),
    ("tony-wied", "XOM", "buy", 18, 20000, 100000),
    ("john-fetterman", "UNH", "buy", 40, 50000, 250000),
]


def generate_prices(base: float, days: int = 1500) -> list[tuple[date, Decimal]]:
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
        # Idempotent seed: safe to run multiple times.
        # We upsert reference data, then ensure at least MIN_TRADES trades exist.
        MIN_TRADES = 1200

        # Sectors (upsert by name)
        sectors: dict[str, Sector] = {}
        for name in SECTORS:
            s = db.query(Sector).filter(Sector.name == name).first()
            if not s:
                s = Sector(name=name)
                db.add(s)
                db.flush()
            sectors[name] = s

        # Organizations (upsert by name)
        orgs: dict[str, Organization] = {}
        for ind in INDIVIDUALS:
            org_name = ind["org"]
            org = db.query(Organization).filter(Organization.name == org_name).first()
            if not org:
                org = Organization(
                    name=org_name,
                    org_type="government"
                    if "House" in org_name or "Senate" in org_name
                    else "corporate",
                )
                db.add(org)
                db.flush()
            orgs[org_name] = org

        # Individuals (upsert by slug)
        individuals: dict[str, Individual] = {}
        for data in INDIVIDUALS:
            slug = data["slug"]
            person = db.query(Individual).filter(Individual.slug == slug).first()
            if not person:
                person = Individual(
                    slug=slug,
                    full_name=data["full_name"],
                    person_type=data["person_type"],
                    title=data["title"],
                    party=data["party"],
                    state=data["state"],
                    bio=data["bio"],
                    organization_id=orgs[data["org"]].id,
                )
                db.add(person)
            else:
                # Keep seed data authoritative for demo fields
                person.full_name = data["full_name"]
                person.person_type = data["person_type"]
                person.title = data["title"]
                person.party = data["party"]
                person.state = data["state"]
                person.bio = data["bio"]
                person.organization_id = orgs[data["org"]].id
            individuals[slug] = person
        db.flush()

        # Assets + price history (upsert by ticker)
        assets: dict[str, Asset] = {}
        for ticker, name, sector, cap, base in ASSETS:
            asset = db.query(Asset).filter(Asset.ticker == ticker).first()
            if not asset:
                asset = Asset(
                    ticker=ticker,
                    company_name=name,
                    sector_id=sectors[sector].id,
                    market_cap_category=MarketCapCategory(cap),
                )
                db.add(asset)
            else:
                asset.company_name = name
                asset.sector_id = sectors[sector].id
                asset.market_cap_category = MarketCapCategory(cap)
            if asset.id is None:
                db.flush()
            assets[ticker] = asset
            # Backfill any missing price dates; rely on unique constraint to prevent duplicates
            for d, p in generate_prices(base):
                exists = (
                    db.query(PriceHistory.id)
                    .filter(PriceHistory.asset_id == asset.id, PriceHistory.price_date == d)
                    .first()
                )
                if not exists:
                    db.add(
                        PriceHistory(
                            asset_id=asset.id,
                            price_date=d,
                            close_price=p,
                            volume=1000000,
                        )
                    )
        db.flush()

        today = date.today()
        # Ensure minimum trade count; only add missing trades.
        existing_trade_count = db.query(Trade).count()
        if existing_trade_count < MIN_TRADES:
            needed = MIN_TRADES - existing_trade_count
            added = 0
            i = 0
            while added < needed:
                for slug, ticker, tx_type, lag_days, amin, amax in TRADE_TEMPLATES:
                    if added >= needed:
                        break
                    ind = individuals[slug]
                    asset = assets[ticker]
                    tx_date = today - timedelta(days=lag_days + 60 + 7 * i)
                    disc_date = tx_date + timedelta(days=lag_days)
                    est = Decimal(str((amin + amax) / 2))
                    tx_enum = TransactionType(tx_type)
                    sh = make_source_hash(ind.id, ticker, tx_date, tx_enum.value, amin)

                    # Skip if already exists (cheap existence check)
                    exists = (
                        db.query(Trade.id)
                        .filter(
                            Trade.individual_id == ind.id,
                            Trade.asset_id == asset.id,
                            Trade.transaction_date == tx_date,
                            Trade.transaction_type == tx_enum,
                            Trade.amount_min == Decimal(str(amin)),
                            Trade.source_hash == sh,
                        )
                        .first()
                    )
                    if exists:
                        continue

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

                    prices = {
                        p.price_date: p.close_price
                        for p in db.query(PriceHistory)
                        .filter(PriceHistory.asset_id == asset.id)
                        .all()
                    }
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
                    added += 1
                i += 1

        snapshot_date = today - timedelta(days=5)
        portfolio_weights = {
            "nancy-pelosi": [("NVDA", 35), ("AAPL", 25), ("GOOGL", 20), ("MSFT", 20)],
            "dan-crenshaw": [("XOM", 40), ("LMT", 35), ("JPM", 25)],
            "josh-gottheimer": [("JPM", 30), ("MSFT", 30), ("UNH", 40)],
            "tim-cook": [("AAPL", 95), ("MSFT", 5)],
            "satya-nadella": [("MSFT", 90), ("NVDA", 10)],
            "donald-trump": [("XOM", 40), ("TSLA", 30), ("JPM", 30)],
            "leopold-aschenbrenner": [("NVDA", 50), ("MSFT", 30), ("META", 20)],
            "sara-jacobs": [("META", 40), ("AAPL", 30), ("UNH", 30)],
            "cleo-fields": [("JPM", 50), ("XOM", 30), ("LMT", 20)],
            "1789-capital": [("TSLA", 50), ("NVDA", 30), ("META", 20)],
            "tony-wied": [("XOM", 60), ("JPM", 20), ("TSLA", 20)],
            "john-fetterman": [("UNH", 40), ("MSFT", 30), ("GOOGL", 30)],
        }
        for slug, holdings in portfolio_weights.items():
            ind = individuals[slug]
            for ticker, weight in holdings:
                asset_id = assets[ticker].id
                exists = (
                    db.query(PortfolioSnapshot.id)
                    .filter(
                        PortfolioSnapshot.individual_id == ind.id,
                        PortfolioSnapshot.asset_id == asset_id,
                        PortfolioSnapshot.snapshot_date == snapshot_date,
                    )
                    .first()
                )
                if not exists:
                    db.add(
                        PortfolioSnapshot(
                            individual_id=ind.id,
                            asset_id=asset_id,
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
