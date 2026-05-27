from fastapi import APIRouter

from app.api.v1 import analytics, health, individuals, ingestion, overview, trades

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(overview.router, tags=["overview"])
api_router.include_router(trades.router, prefix="/trades", tags=["trades"])
api_router.include_router(individuals.router, prefix="/individuals", tags=["individuals"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
