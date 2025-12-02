from fastapi import APIRouter

from .health import router as health_router
from .tasks import router as tasks_router
from .analyze import router as analyze_router
from .jobs import router as jobs_router
from .models import router as models_router

# Create main v1 router
router = APIRouter()

# Include all sub-routers
router.include_router(health_router, tags=["Health"])
router.include_router(tasks_router, prefix="/tasks", tags=["Tasks"])
router.include_router(analyze_router, prefix="/analyze", tags=["Analysis"])
router.include_router(jobs_router, prefix="/jobs", tags=["Jobs"])
router.include_router(models_router, prefix="/models", tags=["Models"])

__all__ = ["router"]
