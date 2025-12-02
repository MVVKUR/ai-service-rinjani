"""Response schemas for API endpoints"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime


class Insight(BaseModel):
    """Individual insight from analysis"""
    type: str = Field(..., description="Type of insight (trend, anomaly, correlation, etc.)")
    title: str = Field(..., description="Short title")
    description: str = Field(..., description="Detailed description")
    importance: Literal["high", "medium", "low"] = Field("medium", description="Importance level")


class Recommendation(BaseModel):
    """Actionable recommendation"""
    title: str = Field(..., description="Recommendation title")
    description: str = Field(..., description="Detailed explanation")
    priority: Literal["high", "medium", "low"] = Field("medium", description="Priority level")
    action_items: Optional[List[str]] = Field(None, description="Concrete action items")


class AnalysisResult(BaseModel):
    """Result of an analysis"""
    summary: Optional[str] = Field(None, description="Natural language summary")
    insights: Optional[List[Insight]] = Field(None, description="Extracted insights")
    recommendations: Optional[List[Recommendation]] = Field(None, description="Recommendations")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Confidence score")
    anomalies: Optional[List[Dict[str, Any]]] = Field(None, description="Detected anomalies")
    raw_output: Optional[str] = Field(None, description="Raw model output")


class TokenUsage(BaseModel):
    """Token usage information"""
    input: Optional[int] = None
    output: Optional[int] = None


class AnalyzeResponse(BaseModel):
    """Response for single analysis"""
    model_config = ConfigDict(protected_namespaces=())

    id: str = Field(..., description="Analysis ID")
    task: str = Field(..., description="Task type executed")
    status: Literal["completed", "failed"] = Field(..., description="Status")
    result: Optional[AnalysisResult] = Field(None, description="Analysis result")
    error: Optional[str] = Field(None, description="Error message if failed")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    model_used: str = Field(..., description="Model used for analysis")
    tokens: Optional[TokenUsage] = Field(None, description="Token usage")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class JobProgress(BaseModel):
    """Progress information for batch jobs"""
    total: int
    completed: int
    failed: int
    pending: int
    percentage: float


class JobResultItem(BaseModel):
    """Result for single item in batch job"""
    id: str = Field(..., description="Item identifier")
    status: Literal["pending", "processing", "completed", "failed"]
    result: Optional[AnalysisResult] = None
    error: Optional[str] = None
    processing_time_ms: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class BatchAnalyzeResponse(BaseModel):
    """Immediate response for batch analysis request"""
    job_id: str = Field(..., description="Job identifier")
    status: Literal["queued"] = "queued"
    total_analyses: int = Field(..., description="Total number of analyses")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
    links: Dict[str, str] = Field(..., description="Related links")


class JobStatusResponse(BaseModel):
    """Status response for batch job"""
    job_id: str
    status: Literal["queued", "processing", "completed", "failed", "cancelled"]
    type: Literal["batch", "pipeline"] = "batch"
    progress: JobProgress
    results: List[JobResultItem]
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    error: Optional[str] = None


class JobCancelResponse(BaseModel):
    """Response for job cancellation"""
    job_id: str
    status: Literal["cancelled"] = "cancelled"
    cancelled_at: datetime = Field(default_factory=datetime.utcnow)
    completed_before_cancel: int = Field(..., description="Items completed before cancel")
    message: str


class PipelineStepResult(BaseModel):
    """Result for single pipeline step"""
    id: str
    task: str
    status: Literal["pending", "processing", "completed", "failed", "skipped"]
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    processing_time_ms: Optional[int] = None


class PipelineResponse(BaseModel):
    """Response for pipeline execution"""
    pipeline_id: str
    status: Literal["completed", "failed", "partial"]
    steps: List[PipelineStepResult]
    final_result: Optional[AnalysisResult] = None
    total_processing_time_ms: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class ErrorDetail(BaseModel):
    """Error detail information"""
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    documentation_url: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standard error response"""
    error: ErrorDetail


class ComponentHealth(BaseModel):
    """Health status of a component"""
    status: Literal["healthy", "unhealthy", "degraded"]
    latency_ms: Optional[int] = None
    message: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class HealthResponse(BaseModel):
    """System health response"""
    status: Literal["healthy", "degraded", "unhealthy"]
    version: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    components: Dict[str, ComponentHealth]


class TaskListResponse(BaseModel):
    """Response for task list endpoint"""
    tasks: List[Dict[str, Any]]


class ModelInfo(BaseModel):
    """Information about an AI model"""
    name: str
    display_name: str
    size_gb: Optional[float] = None
    parameter_count: Optional[str] = None
    capabilities: Optional[List[str]] = None
    languages: Optional[List[str]] = None
    context_length: Optional[int] = None
    status: Literal["ready", "downloading", "available", "error"]
    is_default: bool = False


class ModelListResponse(BaseModel):
    """Response for model list endpoint"""
    models: List[ModelInfo]
    default_model: str


# Legacy response support
class LegacySummarizeResponse(BaseModel):
    """Legacy response format for backward compatibility"""
    summary: str
    processingTime: Optional[float] = None

    @classmethod
    def from_analyze_response(cls, response: AnalyzeResponse) -> "LegacySummarizeResponse":
        """Convert from new response format"""
        summary = ""
        if response.result:
            summary = response.result.summary or response.result.raw_output or ""

        return cls(
            summary=summary,
            processingTime=response.processing_time_ms / 1000 if response.processing_time_ms else None,
        )
