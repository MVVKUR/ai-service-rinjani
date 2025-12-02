"""
AI Data Analysis API - Main Application

A flexible API backbone for AI-powered data analysis services using Ollama.
"""

from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import time

from .core.config import settings
from .core.exceptions import APIError
from .api import v1_router
from .services.redis_client import redis_client

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events"""
    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"API Prefix: {settings.api_prefix}")
    logger.info(f"Ollama: {settings.ollama_base_url} (model: {settings.ollama_model})")
    logger.info(f"Redis: {settings.redis_host}:{settings.redis_port}")
    logger.info(f"Debug mode: {settings.debug}")

    # Connect to Redis
    try:
        await redis_client.connect()
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}. Some features may be limited.")

    yield

    # Shutdown
    logger.info("Shutting down...")
    await redis_client.disconnect()


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
## AI Data Analysis API

A flexible API backbone for AI-powered data analysis using local LLM inference with Ollama.

### Features

- **Multiple Analysis Types**: Summarization, anomaly detection, trend analysis, correlation, sentiment, and more
- **Batch Processing**: Process multiple analyses asynchronously with webhook notifications
- **Pipeline Support**: Chain multiple analysis steps with dependencies
- **Local AI**: Privacy-preserving analysis using Ollama (no data leaves your infrastructure)
- **Flexible Input**: Support for statistics, file uploads, and database queries

### Quick Start

1. **Single Analysis**: `POST /api/v1/analyze`
2. **Batch Analysis**: `POST /api/v1/analyze/batch`
3. **Pipeline**: `POST /api/v1/analyze/pipeline`
4. **Check Available Tasks**: `GET /api/v1/tasks`
    """,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler for API errors
@app.exception_handler(APIError)
async def api_error_handler(request: Request, exc: APIError):
    """Handle custom API errors"""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict(),
    )


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time header to responses"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(round(process_time * 1000, 2))
    return response


# Include API routers
app.include_router(v1_router, prefix=settings.api_prefix)


# Root endpoint (outside versioned API)
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - service information"""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "api": settings.api_prefix,
    }


# ============================================================
# Legacy endpoints for backward compatibility with v1.0 API
# ============================================================

from .schemas.requests import LegacySummarizeRequest
from .schemas.responses import LegacySummarizeResponse
from .api.v1.analyze import analyze
from .schemas.requests import AnalyzeRequest, DataInput, BatchAnalyzeRequest, BatchAnalysisItem


@app.post("/api/ai/summarize", response_model=LegacySummarizeResponse, tags=["Legacy"])
async def legacy_summarize_endpoint(request: LegacySummarizeRequest):
    """
    Legacy summarize endpoint for backward compatibility.

    This endpoint maintains compatibility with the v1.0 API.
    New integrations should use POST /api/v1/analyze instead.
    """
    # Convert legacy request to new format
    analyze_request = request.to_analyze_request()

    # Execute using new endpoint
    response = await analyze(analyze_request)

    # Convert to legacy response
    return LegacySummarizeResponse.from_analyze_response(response)


@app.post("/api/ai/batch-analyze", tags=["Legacy"])
async def legacy_batch_analyze(request: dict, background_tasks: BackgroundTasks):
    """Legacy batch analyze endpoint"""
    from .api.v1.analyze import batch_analyze

    # Convert legacy format
    analyses = []
    for viz in request.get("visualizations", []):
        analyses.append(BatchAnalysisItem(
            id=viz.get("id", f"viz_{len(analyses)}"),
            task="summarize",
            input=DataInput(
                format="statistics",
                statistics=viz.get("statistics", {}),
            ),
        ))

    batch_request = BatchAnalyzeRequest(
        analyses=analyses,
        metadata=request.get("metadata"),
    )

    return await batch_analyze(batch_request, background_tasks)


@app.get("/api/ai/batch-status/{job_id}", tags=["Legacy"])
async def legacy_batch_status(job_id: str):
    """Legacy batch status endpoint"""
    from .api.v1.jobs import get_job_status
    return await get_job_status(job_id)


@app.post("/api/ai/batch-cancel/{job_id}", tags=["Legacy"])
async def legacy_batch_cancel(job_id: str):
    """Legacy batch cancel endpoint"""
    from .api.v1.jobs import cancel_job
    return await cancel_job(job_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=settings.debug,
    )
