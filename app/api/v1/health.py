"""Health check endpoints"""

from fastapi import APIRouter
from datetime import datetime
import logging

from ...core.config import settings
from ...providers import get_provider
from ...schemas.responses import HealthResponse, ComponentHealth
from ...services.redis_client import redis_client

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Detailed health check endpoint.

    Returns status of all system components including:
    - API server
    - Redis connection
    - Ollama LLM service
    """
    components = {}
    overall_status = "healthy"

    # Check API (always healthy if we get here)
    components["api"] = ComponentHealth(
        status="healthy",
        details={"version": settings.app_version}
    )

    # Check Redis
    try:
        redis_healthy = await redis_client.health_check()
        if redis_healthy:
            components["redis"] = ComponentHealth(
                status="healthy",
                details={"host": f"{settings.redis_host}:{settings.redis_port}"}
            )
        else:
            components["redis"] = ComponentHealth(
                status="unhealthy",
                message="Redis connection failed"
            )
            overall_status = "degraded"
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        components["redis"] = ComponentHealth(
            status="unhealthy",
            message=str(e)
        )
        overall_status = "degraded"

    # Check Ollama
    try:
        provider = get_provider("ollama")
        ollama_health = await provider.health_check()

        if ollama_health.get("status") == "healthy":
            components["ollama"] = ComponentHealth(
                status="healthy",
                latency_ms=ollama_health.get("latency_ms"),
                details={
                    "model": ollama_health.get("model"),
                    "host": ollama_health.get("host"),
                }
            )
        else:
            components["ollama"] = ComponentHealth(
                status="unhealthy",
                message=ollama_health.get("error", "Unknown error")
            )
            overall_status = "degraded"
    except Exception as e:
        logger.error(f"Ollama health check failed: {e}")
        components["ollama"] = ComponentHealth(
            status="unhealthy",
            message=str(e)
        )
        overall_status = "degraded"

    return HealthResponse(
        status=overall_status,
        version=settings.app_version,
        timestamp=datetime.utcnow(),
        components=components,
    )


@router.get("/")
async def root():
    """Root endpoint - basic health check"""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
    }
