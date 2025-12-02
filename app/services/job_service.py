"""Job service for managing batch and pipeline jobs"""

import logging
import uuid
import time
import httpx
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple

from .redis_client import redis_client
from ..core.config import settings
from ..tasks import get_task, task_registry
from ..providers import get_provider
from ..schemas.requests import BatchAnalyzeRequest, BatchAnalysisItem
from ..schemas.responses import (
    JobStatusResponse,
    JobResultItem,
    JobProgress,
    AnalysisResult,
)

logger = logging.getLogger(__name__)

# Redis key prefixes
JOB_PREFIX = "job:"
JOB_LIST_KEY = "jobs:list"


class BatchJob:
    """Represents a batch analysis job"""

    def __init__(
        self,
        job_id: str,
        analyses: List[BatchAnalysisItem],
        webhook_config: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.job_id = job_id
        self.analyses = analyses
        self.webhook_config = webhook_config
        self.metadata = metadata
        self.status = "queued"
        self.results: List[JobResultItem] = []
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.error: Optional[str] = None
        self._cancelled = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage"""
        return {
            "job_id": self.job_id,
            "status": self.status,
            "analyses": [a.model_dump() for a in self.analyses],
            "webhook_config": self.webhook_config,
            "metadata": self.metadata,
            "results": [r.model_dump() for r in self.results],
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BatchJob":
        """Create from dictionary"""
        job = cls(
            job_id=data["job_id"],
            analyses=[BatchAnalysisItem(**a) for a in data.get("analyses", [])],
            webhook_config=data.get("webhook_config"),
            metadata=data.get("metadata"),
        )
        job.status = data.get("status", "queued")
        job.results = [JobResultItem(**r) for r in data.get("results", [])]
        job.created_at = datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.utcnow()
        job.started_at = datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None
        job.completed_at = datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None
        job.error = data.get("error")
        return job


class JobService:
    """Service for managing analysis jobs"""

    def __init__(self):
        self._jobs: Dict[str, BatchJob] = {}
        self._ttl_seconds = settings.job_ttl_hours * 3600

    async def create_batch_job(self, request: BatchAnalyzeRequest) -> BatchJob:
        """Create a new batch job"""
        job_id = f"job_{uuid.uuid4().hex[:12]}"

        job = BatchJob(
            job_id=job_id,
            analyses=request.analyses,
            webhook_config=request.webhook.model_dump() if request.webhook else None,
            metadata=request.metadata,
        )

        # Initialize results
        job.results = [
            JobResultItem(id=analysis.id, status="pending")
            for analysis in request.analyses
        ]

        # Store in memory and Redis
        self._jobs[job_id] = job
        await self._save_job(job)

        # Add to job list
        await redis_client.lpush(JOB_LIST_KEY, job_id)

        logger.info(f"Created batch job: {job_id}")
        return job

    async def process_batch_job(self, job_id: str) -> None:
        """Process a batch job"""
        job = await self._get_job(job_id)
        if not job:
            logger.error(f"Job not found: {job_id}")
            return

        job.status = "processing"
        job.started_at = datetime.utcnow()
        await self._save_job(job)

        # Send webhook notification if configured
        await self._send_webhook(job, "started")

        provider = get_provider("ollama")

        for i, analysis in enumerate(job.analyses):
            # Check if cancelled
            if job._cancelled:
                job.status = "cancelled"
                break

            result_item = job.results[i]
            result_item.status = "processing"
            result_item.started_at = datetime.utcnow()
            await self._save_job(job)

            start_time = time.time()

            try:
                # Get task
                task = get_task(analysis.task)

                # Prepare input
                input_data = analysis.input.model_dump(exclude_none=True)
                options = analysis.options or {}
                language = options.get("language", settings.default_language)

                # Format prompt
                formatted_prompt = task.format_prompt(input_data, options)
                system_prompt = task.get_system_prompt(language)

                # Execute analysis
                response = await provider.analyze(
                    prompt=formatted_prompt,
                    system_prompt=system_prompt,
                    task_type=analysis.task,
                    options=options
                )

                processing_time = int((time.time() - start_time) * 1000)

                result_item.status = "completed"
                result_item.result = AnalysisResult(
                    summary=response.content,
                    raw_output=response.content,
                )
                result_item.processing_time_ms = processing_time
                result_item.completed_at = datetime.utcnow()

                logger.info(f"Job {job_id}: Completed analysis {analysis.id} in {processing_time}ms")

            except Exception as e:
                logger.error(f"Job {job_id}: Failed analysis {analysis.id}: {e}")
                result_item.status = "failed"
                result_item.error = str(e)
                result_item.processing_time_ms = int((time.time() - start_time) * 1000)
                result_item.completed_at = datetime.utcnow()

            await self._save_job(job)

            # Send progress webhook
            await self._send_webhook(job, "progress")

        # Finalize job
        if not job._cancelled:
            failed_count = sum(1 for r in job.results if r.status == "failed")
            job.status = "completed" if failed_count == 0 else "failed"

        job.completed_at = datetime.utcnow()
        await self._save_job(job)

        # Send completion webhook
        await self._send_webhook(job, "completed" if job.status == "completed" else "failed")

        logger.info(f"Job {job_id} finished with status: {job.status}")

    async def get_job(self, job_id: str) -> Optional[JobStatusResponse]:
        """Get job status"""
        job = await self._get_job(job_id)
        if not job:
            return None

        # Calculate progress
        completed = sum(1 for r in job.results if r.status == "completed")
        failed = sum(1 for r in job.results if r.status == "failed")
        pending = sum(1 for r in job.results if r.status == "pending")
        total = len(job.results)

        return JobStatusResponse(
            job_id=job.job_id,
            status=job.status,
            type="batch",
            progress=JobProgress(
                total=total,
                completed=completed,
                failed=failed,
                pending=pending,
                percentage=round((completed + failed) / total * 100, 1) if total > 0 else 0,
            ),
            results=job.results,
            metadata=job.metadata,
            created_at=job.created_at,
            started_at=job.started_at,
            completed_at=job.completed_at,
            error=job.error,
        )

    async def list_jobs(
        self,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
        sort: str = "-created_at",
    ) -> Tuple[List[Dict[str, Any]], int]:
        """List all jobs"""
        # Get job IDs from Redis
        job_ids = await redis_client.lrange(JOB_LIST_KEY, 0, -1)

        jobs = []
        for job_id in job_ids:
            job = await self._get_job(job_id)
            if job:
                if status and job.status != status:
                    continue

                completed = sum(1 for r in job.results if r.status == "completed")
                failed = sum(1 for r in job.results if r.status == "failed")

                jobs.append({
                    "job_id": job.job_id,
                    "status": job.status,
                    "type": "batch",
                    "total_analyses": len(job.analyses),
                    "completed": completed,
                    "failed": failed,
                    "created_at": job.created_at.isoformat(),
                    "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                })

        # Sort
        reverse = sort.startswith("-")
        sort_key = sort.lstrip("-")
        if sort_key in ["created_at", "completed_at"]:
            jobs.sort(key=lambda x: x.get(sort_key) or "", reverse=reverse)

        total = len(jobs)
        jobs = jobs[offset:offset + limit]

        return jobs, total

    async def cancel_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Cancel a job"""
        job = await self._get_job(job_id)
        if not job:
            return None

        if job.status in ["completed", "failed", "cancelled"]:
            return None

        job._cancelled = True
        job.status = "cancelled"
        job.completed_at = datetime.utcnow()
        await self._save_job(job)

        completed_count = sum(1 for r in job.results if r.status == "completed")

        logger.info(f"Cancelled job: {job_id}")
        return {"completed_count": completed_count}

    async def delete_job(self, job_id: str) -> bool:
        """Delete a job"""
        # Remove from memory
        if job_id in self._jobs:
            del self._jobs[job_id]

        # Remove from Redis
        deleted = await redis_client.delete(f"{JOB_PREFIX}{job_id}")

        logger.info(f"Deleted job: {job_id}")
        return deleted

    async def _get_job(self, job_id: str) -> Optional[BatchJob]:
        """Get job from memory or Redis"""
        # Check memory first
        if job_id in self._jobs:
            return self._jobs[job_id]

        # Load from Redis
        data = await redis_client.get_json(f"{JOB_PREFIX}{job_id}")
        if data:
            job = BatchJob.from_dict(data)
            self._jobs[job_id] = job
            return job

        return None

    async def _save_job(self, job: BatchJob) -> None:
        """Save job to Redis"""
        self._jobs[job.job_id] = job
        await redis_client.set_json(
            f"{JOB_PREFIX}{job.job_id}",
            job.to_dict(),
            ttl_seconds=self._ttl_seconds,
        )

    async def _send_webhook(self, job: BatchJob, event: str) -> None:
        """Send webhook notification"""
        if not job.webhook_config:
            return

        webhook_url = job.webhook_config.get("url")
        if not webhook_url:
            return

        # Check if event is in the subscribed events
        events = job.webhook_config.get("events", ["completed", "failed"])
        if event not in events:
            return

        # Build payload
        completed = sum(1 for r in job.results if r.status == "completed")
        failed = sum(1 for r in job.results if r.status == "failed")

        payload = {
            "event": f"job.{event}",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "job_id": job.job_id,
                "status": job.status,
                "summary": {
                    "total": len(job.analyses),
                    "completed": completed,
                    "failed": failed,
                },
                "results": [r.model_dump() for r in job.results] if event in ["completed", "failed"] else None,
                "metadata": job.metadata,
            }
        }

        # Send webhook with retries
        headers = job.webhook_config.get("headers", {})
        headers["Content-Type"] = "application/json"

        for attempt in range(settings.webhook_retry_attempts):
            try:
                async with httpx.AsyncClient(timeout=settings.webhook_timeout) as client:
                    response = await client.post(
                        webhook_url,
                        json=payload,
                        headers=headers,
                    )
                    response.raise_for_status()
                    logger.info(f"Webhook sent for job {job.job_id}: {event}")
                    return
            except Exception as e:
                logger.warning(f"Webhook attempt {attempt + 1} failed: {e}")
                if attempt < settings.webhook_retry_attempts - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff

        logger.error(f"Failed to send webhook for job {job.job_id} after {settings.webhook_retry_attempts} attempts")


# Import asyncio for webhook retries
import asyncio

# Global instance
job_service = JobService()
