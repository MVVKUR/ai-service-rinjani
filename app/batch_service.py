import json
import logging
import asyncio
import httpx
from datetime import datetime
from typing import Dict, List, Optional
import uuid

from .config import settings
from .models import (
    BatchAnalyzeRequest,
    BatchStatusResponse,
    VisualizationResult,
    BatchWebhookPayload,
    SummarizeRequest,
)
from .ollama_service import ollama_service
from .redis_client import redis_client

logger = logging.getLogger(__name__)


class BatchJob:
    """Represents a batch analysis job"""

    def __init__(
        self,
        job_id: str,
        request: BatchAnalyzeRequest,
    ):
        self.job_id = job_id
        self.request = request
        self.status = "queued"
        self.created_at = datetime.now()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.results: List[VisualizationResult] = []
        self.error: Optional[str] = None


class BatchService:
    """Service for managing batch analysis jobs"""

    def __init__(self):
        self.jobs: Dict[str, BatchJob] = {}

    async def create_job(self, request: BatchAnalyzeRequest) -> BatchJob:
        """Create a new batch job"""
        job_id = str(uuid.uuid4())

        # Initialize results
        results = [
            VisualizationResult(
                id=viz.id,
                summary=None,
                error=None,
                completed=False,
            )
            for viz in request.visualizations
        ]

        job = BatchJob(job_id=job_id, request=request)
        job.results = results

        # Store in memory and Redis
        self.jobs[job_id] = job
        await self._save_job_to_redis(job)

        logger.info(f"Created batch job {job_id} with {len(request.visualizations)} visualizations")
        return job

    async def process_job(self, job_id: str):
        """Process all visualizations in a batch job"""
        job = self.jobs.get(job_id)

        if not job:
            logger.error(f"Job {job_id} not found")
            return

        try:
            job.status = "processing"
            job.started_at = datetime.now()
            await self._save_job_to_redis(job)

            logger.info(f"Starting batch job {job_id}")

            # Process each visualization
            for idx, viz_data in enumerate(job.request.visualizations):
                try:
                    logger.info(f"Processing visualization {idx + 1}/{len(job.request.visualizations)}: {viz_data.id}")

                    # Convert VisualizationData to SummarizeRequest
                    summarize_req = SummarizeRequest(
                        card=viz_data.card,
                        metadata=viz_data.metadata,
                        statistics=viz_data.statistics,
                        insights=viz_data.insights,
                        trends=viz_data.trends,
                        prompt=viz_data.prompt,
                    )

                    # Analyze with Ollama
                    summary = await ollama_service.analyze(summarize_req)

                    # Update result
                    job.results[idx].summary = summary
                    job.results[idx].completed = True
                    job.results[idx].completedAt = datetime.now()

                    logger.info(f"Completed visualization {viz_data.id}")

                except Exception as e:
                    logger.error(f"Error processing visualization {viz_data.id}: {e}", exc_info=True)
                    job.results[idx].error = str(e)
                    job.results[idx].completed = True
                    job.results[idx].completedAt = datetime.now()

                # Save progress after each visualization
                await self._save_job_to_redis(job)

            # Mark job as completed
            job.status = "completed"
            job.completed_at = datetime.now()
            await self._save_job_to_redis(job)

            logger.info(f"Batch job {job_id} completed")

            # Send webhook notification if configured
            if job.request.webhook_url:
                await self._send_webhook_notification(job)

        except Exception as e:
            logger.error(f"Error processing batch job {job_id}: {e}", exc_info=True)
            job.status = "failed"
            job.error = str(e)
            job.completed_at = datetime.now()
            await self._save_job_to_redis(job)

            # Send webhook notification even on failure
            if job.request.webhook_url:
                await self._send_webhook_notification(job)

    async def get_job_status(self, job_id: str) -> Optional[BatchStatusResponse]:
        """Get status of a batch job"""
        # Try memory first
        job = self.jobs.get(job_id)

        # Fallback to Redis
        if not job:
            job = await self._load_job_from_redis(job_id)

        if not job:
            return None

        # Calculate progress
        progress = sum(1 for r in job.results if r.completed)

        return BatchStatusResponse(
            job_id=job.job_id,
            status=job.status,
            progress=progress,
            total=len(job.results),
            results=job.results,
            created_at=job.created_at,
            started_at=job.started_at,
            completed_at=job.completed_at,
            error=job.error,
        )

    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a batch job"""
        job = self.jobs.get(job_id)

        if not job:
            job = await self._load_job_from_redis(job_id)

        if not job or job.status in ["completed", "failed", "cancelled"]:
            return False

        job.status = "cancelled"
        job.completed_at = datetime.now()
        await self._save_job_to_redis(job)

        logger.info(f"Cancelled batch job {job_id}")
        return True

    async def _save_job_to_redis(self, job: BatchJob):
        """Save job state to Redis"""
        try:
            job_data = {
                "job_id": job.job_id,
                "status": job.status,
                "created_at": job.created_at.isoformat(),
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                "error": job.error,
                "webhook_url": job.request.webhook_url,
                "metadata": job.request.metadata,
                "results": [
                    {
                        "id": r.id,
                        "summary": r.summary,
                        "error": r.error,
                        "completed": r.completed,
                        "completedAt": r.completedAt.isoformat() if r.completedAt else None,
                    }
                    for r in job.results
                ],
            }

            await redis_client.set(
                f"batch_job:{job.job_id}",
                json.dumps(job_data),
                ex=86400,  # Expire after 24 hours
            )

        except Exception as e:
            logger.error(f"Error saving job to Redis: {e}", exc_info=True)

    async def _load_job_from_redis(self, job_id: str) -> Optional[BatchJob]:
        """Load job state from Redis"""
        try:
            data = await redis_client.get(f"batch_job:{job_id}")

            if not data:
                return None

            job_data = json.loads(data)

            # Reconstruct job (simplified - doesn't restore full request)
            job = BatchJob(
                job_id=job_id,
                request=BatchAnalyzeRequest(visualizations=[], webhook_url=job_data.get("webhook_url")),
            )

            job.status = job_data["status"]
            job.created_at = datetime.fromisoformat(job_data["created_at"])
            job.started_at = (
                datetime.fromisoformat(job_data["started_at"]) if job_data.get("started_at") else None
            )
            job.completed_at = (
                datetime.fromisoformat(job_data["completed_at"]) if job_data.get("completed_at") else None
            )
            job.error = job_data.get("error")

            job.results = [
                VisualizationResult(
                    id=r["id"],
                    summary=r.get("summary"),
                    error=r.get("error"),
                    completed=r["completed"],
                    completedAt=(
                        datetime.fromisoformat(r["completedAt"]) if r.get("completedAt") else None
                    ),
                )
                for r in job_data["results"]
            ]

            return job

        except Exception as e:
            logger.error(f"Error loading job from Redis: {e}", exc_info=True)
            return None

    async def _send_webhook_notification(self, job: BatchJob):
        """Send webhook notification when job completes"""
        if not job.request.webhook_url:
            return

        try:
            # Calculate stats
            successful = sum(1 for r in job.results if r.completed and not r.error)
            failed = sum(1 for r in job.results if r.error)

            # Create payload
            payload = BatchWebhookPayload(
                job_id=job.job_id,
                status="completed" if job.status == "completed" else "failed",
                total_visualizations=len(job.results),
                successful=successful,
                failed=failed,
                results=job.results,
                completed_at=job.completed_at or datetime.now(),
                metadata=job.request.metadata,
            )

            # Send webhook with retries
            async with httpx.AsyncClient(timeout=settings.webhook_timeout) as client:
                for attempt in range(settings.webhook_retry_attempts):
                    try:
                        logger.info(
                            f"Sending webhook notification (attempt {attempt + 1}/{settings.webhook_retry_attempts})"
                        )

                        response = await client.post(
                            job.request.webhook_url,
                            json=payload.dict(),
                            headers={"Content-Type": "application/json"},
                        )

                        response.raise_for_status()
                        logger.info(f"Webhook sent successfully to {job.request.webhook_url}")
                        return

                    except Exception as e:
                        logger.warning(f"Webhook attempt {attempt + 1} failed: {e}")

                        if attempt < settings.webhook_retry_attempts - 1:
                            await asyncio.sleep(2 ** attempt)  # Exponential backoff

                logger.error(f"Failed to send webhook after {settings.webhook_retry_attempts} attempts")

        except Exception as e:
            logger.error(f"Error sending webhook notification: {e}", exc_info=True)


# Singleton instance
batch_service = BatchService()
