from fastapi import Header, HTTPException

from app.config import settings


async def require_admin_key(x_api_key: str = Header(...)):
    """Validate admin API key for write endpoints."""
    if not settings.admin_api_key:
        raise HTTPException(
            status_code=503,
            detail="Admin API key not configured",
        )
    if x_api_key != settings.admin_api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key",
        )
