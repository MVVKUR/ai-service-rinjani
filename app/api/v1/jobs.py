"""Job management endpoints"""

from fastapi import APIRouter, HTTPException, Query
from datetime import datetime
from typing import Optional, Literal
import logging

from ...schemas.responses import (
    JobStatusResponse,
    JobCancelResponse,
    JobProgress,
)
from ...services.job_service import job_service
from ...core.exceptions import JobNotFoundError

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("")
async def list_jobs(
    status: Optional[Literal["queued", "processing", "completed", "failed", "cancelled"]] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    sort: str = Query("-created_at", description="Sort field (prefix - for descending)"),
):
    """
    List all jobs with filtering and pagination.

    Query parameters:
    - status: Filter by job status
    - limit: Results per page (max 100)
    - offset: Pagination offset
    - sort: Sort field (prefix - for descending)
    """
    try:
        jobs, total = await job_service.list_jobs(
            status=status,
            limit=limit,
            offset=offset,
            sort=sort,
        )

        return {
            "jobs": jobs,
            "pagination": {
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_more": offset + limit < total,
                "next_offset": offset + limit if offset + limit < total else None,
            }
        }

    except Exception as e:
        logger.error(f"Failed to list jobs: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={"code": "PROCESSING_ERROR", "message": str(e)}
        )


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """
    Get detailed job status and results.

    Returns:
    - Job status (queued, processing, completed, failed, cancelled)
    - Progress information
    - Individual results for each analysis
    - Timing information
    """
    try:
        job = await job_service.get_job(job_id)

        if not job:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "JOB_NOT_FOUND",
                    "message": f"Job '{job_id}' not found",
                }
            )

        return job

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get job {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={"code": "PROCESSING_ERROR", "message": str(e)}
        )


@router.post("/{job_id}/cancel", response_model=JobCancelResponse)
async def cancel_job(job_id: str):
    """
    Cancel a queued or processing job.

    Returns information about items completed before cancellation.
    """
    try:
        result = await job_service.cancel_job(job_id)

        if not result:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "JOB_NOT_FOUND",
                    "message": f"Job '{job_id}' not found or already completed",
                }
            )

        return JobCancelResponse(
            job_id=job_id,
            status="cancelled",
            cancelled_at=datetime.utcnow(),
            completed_before_cancel=result.get("completed_count", 0),
            message=f"Job cancelled. {result.get('completed_count', 0)} analyses completed before cancellation.",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel job {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={"code": "PROCESSING_ERROR", "message": str(e)}
        )


@router.delete("/{job_id}", status_code=204)
async def delete_job(job_id: str):
    """
    Delete a job and its results.

    This permanently removes the job from storage.
    """
    try:
        deleted = await job_service.delete_job(job_id)

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "JOB_NOT_FOUND",
                    "message": f"Job '{job_id}' not found",
                }
            )

        return None

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete job {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={"code": "PROCESSING_ERROR", "message": str(e)}
        )
