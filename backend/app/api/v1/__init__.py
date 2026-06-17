from fastapi import APIRouter

from app.api.v1 import analytics, exposures, health, individuals, ingestion, ingestion_metrics, overview, politicians, system, trades

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(overview.router, tags=["overview"])
api_router.include_router(trades.router, prefix="/trades", tags=["trades"])
api_router.include_router(individuals.router, prefix="/individuals", tags=["individuals"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(exposures.router, prefix="/exposures", tags=["exposures"])
api_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
api_router.include_router(politicians.router, prefix="/politicians", tags=["politicians"])
api_router.include_router(system.router, tags=["system"])
api_router.include_router(ingestion_metrics.router, prefix="/system", tags=["system"])
