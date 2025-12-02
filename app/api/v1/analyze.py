"""Analysis endpoints"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from datetime import datetime, timedelta
import logging
import time
import uuid
from typing import Dict, Any

from ...core.config import settings
from ...core.exceptions import InvalidTaskError, ProcessingError
from ...tasks import task_registry, get_task
from ...providers import get_provider
from ...schemas.requests import (
    AnalyzeRequest,
    BatchAnalyzeRequest,
    PipelineRequest,
    LegacySummarizeRequest,
    LeadAnalysisRequest,
    LeadAnalysisResponse,
)
from ...schemas.responses import (
    AnalyzeResponse,
    AnalysisResult,
    BatchAnalyzeResponse,
    PipelineResponse,
    PipelineStepResult,
    LegacySummarizeResponse,
)
from ...services.job_service import job_service

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest):
    """
    Execute a single analysis task (synchronous).

    Supports all task types:
    - summarize: Generate insights from data statistics
    - anomaly_detection: Identify outliers
    - trend_analysis: Analyze temporal patterns
    - correlation: Find variable relationships
    - sentiment: Analyze text sentiment
    - comparison: Compare datasets
    - recommendation: Generate recommendations

    Response time: 2-30 seconds depending on task complexity
    """
    start_time = time.time()
    analysis_id = f"anlys_{uuid.uuid4().hex[:12]}"

    try:
        # Validate task type
        if not task_registry.is_valid_task(request.task):
            available = task_registry.get_task_types()
            raise InvalidTaskError(request.task, available)

        # Get task and provider
        task = get_task(request.task)
        provider = get_provider("ollama")

        # Get options with defaults
        options = request.options or {}
        language = options.get("language", settings.default_language)

        # Format prompt
        input_data = request.input.model_dump(exclude_none=True)
        formatted_prompt = task.format_prompt(input_data, options)
        system_prompt = task.get_system_prompt(language)

        logger.info(f"Executing {request.task} analysis: {analysis_id}")
        logger.debug(f"Prompt length: {len(formatted_prompt)} chars")

        # Execute analysis
        model = request.model or settings.ollama_model
        response = await provider.analyze(
            prompt=formatted_prompt,
            system_prompt=system_prompt,
            task_type=request.task,
            options={"model": model, **options}
        )

        processing_time = int((time.time() - start_time) * 1000)

        # Build result
        result = AnalysisResult(
            summary=response.content,
            raw_output=response.content,
            confidence=0.85,  # Default confidence
        )

        logger.info(f"Analysis {analysis_id} completed in {processing_time}ms")

        return AnalyzeResponse(
            id=analysis_id,
            task=request.task,
            status="completed",
            result=result,
            processing_time_ms=processing_time,
            model_used=response.model,
            tokens={
                "input": response.tokens_input,
                "output": response.tokens_output,
            } if response.tokens_input else None,
            created_at=datetime.utcnow(),
        )

    except InvalidTaskError as e:
        raise HTTPException(status_code=400, detail=e.to_dict()["error"])
    except Exception as e:
        logger.error(f"Analysis {analysis_id} failed: {e}", exc_info=True)
        processing_time = int((time.time() - start_time) * 1000)

        return AnalyzeResponse(
            id=analysis_id,
            task=request.task,
            status="failed",
            error=str(e),
            processing_time_ms=processing_time,
            model_used=request.model or settings.ollama_model,
            created_at=datetime.utcnow(),
        )


@router.post("/batch", response_model=BatchAnalyzeResponse)
async def batch_analyze(
    request: BatchAnalyzeRequest,
    background_tasks: BackgroundTasks
):
    """
    Submit multiple analyses as a batch job (asynchronous).

    Returns immediately with a job_id. Use /jobs/{job_id} to check status.

    Supports webhook notifications for:
    - queued, started, progress, completed, failed, cancelled
    """
    try:
        # Validate all task types
        for item in request.analyses:
            if not task_registry.is_valid_task(item.task):
                available = task_registry.get_task_types()
                raise HTTPException(
                    status_code=400,
                    detail={
                        "code": "INVALID_TASK",
                        "message": f"Unknown task type: '{item.task}' in item '{item.id}'",
                        "available_tasks": available,
                    }
                )

        # Create job
        job = await job_service.create_batch_job(request)

        logger.info(f"Created batch job: {job.job_id} with {len(request.analyses)} analyses")

        # Start processing in background
        background_tasks.add_task(
            job_service.process_batch_job,
            job.job_id
        )

        # Calculate estimated completion
        avg_time_per_analysis = 5  # seconds
        total_time = len(request.analyses) * avg_time_per_analysis
        estimated_completion = datetime.utcnow() + timedelta(seconds=total_time)

        return BatchAnalyzeResponse(
            job_id=job.job_id,
            status="queued",
            total_analyses=len(request.analyses),
            created_at=datetime.utcnow(),
            estimated_completion=estimated_completion,
            links={
                "status": f"/api/v1/jobs/{job.job_id}",
                "cancel": f"/api/v1/jobs/{job.job_id}/cancel",
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create batch job: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "PROCESSING_ERROR",
                "message": f"Failed to create batch job: {str(e)}",
            }
        )


@router.post("/pipeline", response_model=PipelineResponse)
async def pipeline_analyze(request: PipelineRequest):
    """
    Execute a multi-step analysis pipeline (synchronous).

    Steps can depend on each other. Results from previous steps
    are available to subsequent steps.
    """
    start_time = time.time()
    pipeline_id = f"pipe_{uuid.uuid4().hex[:12]}"

    logger.info(f"Starting pipeline: {pipeline_id} with {len(request.steps)} steps")

    step_results = []
    previous_results: Dict[str, Any] = {}

    # Get base input data
    input_data = request.input.model_dump(exclude_none=True)

    for step in request.steps:
        step_start = time.time()

        try:
            # Validate task
            if not task_registry.is_valid_task(step.task):
                step_results.append(PipelineStepResult(
                    id=step.id,
                    task=step.task,
                    status="failed",
                    error=f"Unknown task type: {step.task}",
                ))
                continue

            # Check dependencies
            if step.depends_on:
                for dep_id in step.depends_on:
                    dep_result = previous_results.get(dep_id)
                    if not dep_result or dep_result.get("status") != "completed":
                        step_results.append(PipelineStepResult(
                            id=step.id,
                            task=step.task,
                            status="skipped",
                            error=f"Dependency '{dep_id}' not completed",
                        ))
                        continue

            # Prepare input with previous results
            step_input = {**input_data}
            if step.depends_on and request.options and request.options.return_intermediate:
                step_input["previous_results"] = {
                    dep_id: previous_results.get(dep_id, {}).get("result")
                    for dep_id in step.depends_on
                }

            # Execute step
            task = get_task(step.task)
            provider = get_provider("ollama")

            options = step.options or {}
            language = options.get("language", settings.default_language)

            formatted_prompt = task.format_prompt(step_input, options)
            system_prompt = task.get_system_prompt(language)

            response = await provider.analyze(
                prompt=formatted_prompt,
                system_prompt=system_prompt,
                task_type=step.task,
                options=options
            )

            step_time = int((time.time() - step_start) * 1000)

            result = {
                "summary": response.content,
                "model": response.model,
            }

            step_results.append(PipelineStepResult(
                id=step.id,
                task=step.task,
                status="completed",
                result=result,
                processing_time_ms=step_time,
            ))

            previous_results[step.id] = {
                "status": "completed",
                "result": result,
            }

            logger.info(f"Pipeline step {step.id} completed in {step_time}ms")

        except Exception as e:
            logger.error(f"Pipeline step {step.id} failed: {e}")
            step_time = int((time.time() - step_start) * 1000)

            step_results.append(PipelineStepResult(
                id=step.id,
                task=step.task,
                status="failed",
                error=str(e),
                processing_time_ms=step_time,
            ))

            previous_results[step.id] = {"status": "failed", "error": str(e)}

    total_time = int((time.time() - start_time) * 1000)

    # Determine overall status
    completed_count = sum(1 for r in step_results if r.status == "completed")
    failed_count = sum(1 for r in step_results if r.status == "failed")

    if failed_count == 0:
        status = "completed"
    elif completed_count == 0:
        status = "failed"
    else:
        status = "partial"

    # Get final result from last completed step
    final_result = None
    for result in reversed(step_results):
        if result.status == "completed" and result.result:
            final_result = AnalysisResult(
                summary=result.result.get("summary"),
                raw_output=result.result.get("summary"),
            )
            break

    logger.info(f"Pipeline {pipeline_id} completed: {status} in {total_time}ms")

    return PipelineResponse(
        pipeline_id=pipeline_id,
        status=status,
        steps=step_results,
        final_result=final_result,
        total_processing_time_ms=total_time,
        created_at=datetime.utcnow(),
        completed_at=datetime.utcnow(),
    )


# ============================================================
# Lead Analysis Endpoint (for sales/marketing dashboards)
# ============================================================

@router.post("/leads", response_model=LeadAnalysisResponse)
async def analyze_leads(request: LeadAnalysisRequest):
    """
    Analyze lead/sales performance data.

    Accepts:
    - Average movement distance
    - Lead statistics (total, on_progress, berminat, tidak_berminat)
    - Optional context (period, region, team, target)

    Returns AI-generated insights about sales performance.
    """
    start_time = time.time()

    try:
        provider = get_provider("ollama")

        # Calculate metrics
        total = request.leads.total
        on_progress = request.leads.on_progress
        berminat = request.leads.berminat
        tidak_berminat = request.leads.tidak_berminat
        processed = berminat + tidak_berminat
        unprocessed = total - processed - on_progress

        # Calculate rates
        conversion_rate = (berminat / processed * 100) if processed > 0 else 0
        rejection_rate = (tidak_berminat / processed * 100) if processed > 0 else 0
        progress_rate = (processed / total * 100) if total > 0 else 0
        target_achievement = (berminat / request.target * 100) if request.target and request.target > 0 else None

        metrics = {
            "total_leads": total,
            "on_progress": on_progress,
            "berminat": berminat,
            "tidak_berminat": tidak_berminat,
            "unprocessed": unprocessed,
            "conversion_rate": round(conversion_rate, 2),
            "rejection_rate": round(rejection_rate, 2),
            "progress_rate": round(progress_rate, 2),
            "average_distance_km": request.average_movement_distance,
        }

        if target_achievement is not None:
            metrics["target_achievement"] = round(target_achievement, 2)

        # Build prompt for AI analysis
        prompt_parts = [
            "**Data Performa Sales/Lead**",
            "",
            f"**Periode:** {request.period or 'Tidak ditentukan'}",
        ]

        if request.region:
            prompt_parts.append(f"**Region:** {request.region}")
        if request.team:
            prompt_parts.append(f"**Tim:** {request.team}")

        prompt_parts.extend([
            "",
            "**Statistik Lead:**",
            f"- Total Lead Ditugaskan: {total}",
            f"- Sedang Diproses (On Progress): {on_progress}",
            f"- Berminat: {berminat}",
            f"- Tidak Berminat: {tidak_berminat}",
            f"- Belum Diproses: {unprocessed}",
            "",
            "**Metrik Performa:**",
            f"- Tingkat Konversi: {conversion_rate:.1f}%",
            f"- Tingkat Penolakan: {rejection_rate:.1f}%",
            f"- Progress Keseluruhan: {progress_rate:.1f}%",
        ])

        if request.average_movement_distance is not None:
            prompt_parts.append(f"- Rata-rata Jarak Pergerakan: {request.average_movement_distance:.2f} km")

        if request.target:
            prompt_parts.extend([
                "",
                f"**Target:** {request.target} leads berminat",
                f"**Pencapaian Target:** {target_achievement:.1f}%" if target_achievement else "",
            ])

        if request.additional_metrics:
            prompt_parts.extend([
                "",
                "**Metrik Tambahan:**",
            ])
            for key, value in request.additional_metrics.items():
                prompt_parts.append(f"- {key}: {value}")

        # Add focus areas if specified
        if request.focus:
            prompt_parts.extend([
                "",
                f"**Fokus Khusus:** {', '.join(request.focus)}",
            ])

        formatted_prompt = "\n".join(prompt_parts)

        # System prompt based on language
        if request.language == "id":
            system_prompt = (
                "WAJIB: Seluruh respons HARUS dalam BAHASA INDONESIA. Dilarang menggunakan Bahasa Inggris.\n\n"
                "Anda adalah seorang Kepala Cabang Sales yang TEGAS, ANALITIS, dan berorientasi pada HASIL. "
                "Tugas Anda adalah menganalisis data kinerja mingguan tim dan menghasilkan output yang SANGAT SINGKAT, LUGAS, dan PROFESIONAL.\n\n"
                "Fokus Analisis: Perbaikan efisiensi dan peningkatan konversi.\n\n"
                "Format Output:\n"
                "1. **Insight** (Max 2 Poin): Tuliskan temuan terpenting, WAJIB kaitkan rata-rata jarak jalan sales dengan hasil leads dan tingkat penolakan.\n"
                "2. **Target** (Max 2 Target): Tuliskan target SPESIFIK dan TERUKUR (pakai angka/persentase) yang perlu dipertimbangkan.\n"
                "3. Gaya Bahasa: SINGKAT, LUGAS, PROFESIONAL (mirip memo internal). BAHASA INDONESIA SAJA. Jangan pakai istilah asing."
            )
        else:
            system_prompt = (
                "You are a FIRM, ANALYTICAL, and RESULTS-oriented Sales Branch Head. "
                "Your task is to analyze weekly team performance data and produce VERY BRIEF, DIRECT, and PROFESSIONAL output.\n\n"
                "Analysis Focus: Efficiency improvement and conversion increase.\n\n"
                "Absolute Output Instructions:\n"
                "1. Critical Analysis (Max 2 Points): Write the most important analysis points, MUST correlate average movement distance with completed leads and rejection rate.\n"
                "2. Action Targets (Max 2 Targets): Write SPECIFIC, MEASURABLE (using percentages/numbers), efficiency-oriented follow-up targets for next week.\n"
                "3. Language Style: Must be BRIEF, DIRECT, and PROFESSIONAL (like an internal memo)."
            )

        # Call AI provider
        logger.info("Analyzing lead performance data")
        response = await provider.analyze(
            prompt=formatted_prompt,
            system_prompt=system_prompt,
            task_type="lead_analysis",
            options={"model": settings.ollama_model}
        )

        processing_time = int((time.time() - start_time) * 1000)

        logger.info(f"Lead analysis completed in {processing_time}ms")

        return LeadAnalysisResponse(
            summary=response.content,
            insights=None,  # Could parse from response if needed
            recommendations=None,  # Could parse from response if needed
            metrics=metrics,
            processing_time_ms=processing_time,
        )

    except Exception as e:
        logger.error(f"Lead analysis failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "PROCESSING_ERROR",
                "message": f"Lead analysis failed: {str(e)}",
            }
        )


# Legacy endpoint for backward compatibility
@router.post("/summarize", response_model=LegacySummarizeResponse, include_in_schema=False)
async def legacy_summarize(request: LegacySummarizeRequest):
    """Legacy summarize endpoint for backward compatibility"""
    # Convert to new format
    analyze_request = request.to_analyze_request()

    # Execute analysis
    response = await analyze(analyze_request)

    # Convert back to legacy format
    return LegacySummarizeResponse.from_analyze_response(response)
