from fastapi import APIRouter

from app.config import settings

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "ok", "service": settings.app_name, "environment": settings.environment}
