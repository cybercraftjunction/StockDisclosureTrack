import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.v1 import api_router
from app.config import settings
from app.database import Base, engine
from app.services.ingestion_scheduler import IngestionScheduler

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

scheduler = IngestionScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables verified")

    if settings.scheduler_enabled:
        scheduler.start()
    else:
        logger.info("Scheduler disabled via SCHEDULER_ENABLED=false")

    logger.info("Application startup complete, accepting requests")
    yield

    if settings.scheduler_enabled:
        scheduler.shutdown()
    else:
        logger.debug("Scheduler was not started, skipping shutdown")


limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit])

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    docs_url=None if settings.environment == "production" else "/docs",
    redoc_url=None if settings.environment == "production" else "/redoc",
    openapi_url=None if settings.environment == "production" else "/openapi.json",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.state.scheduler = scheduler
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/")
def root():
    return {"message": settings.app_name, "docs": "/docs", "api": settings.api_v1_prefix}
