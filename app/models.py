from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime


# ===== Request Models =====

class CardInfo(BaseModel):
    """Card/Question metadata"""
    id: Optional[int] = None
    name: Optional[str] = None
    display: Optional[str] = None
    description: Optional[str] = None


class ColumnMetadata(BaseModel):
    """Column metadata"""
    name: str
    type: str
    semanticType: Optional[str] = None
    source: Optional[str] = None


class DatasetMetadata(BaseModel):
    """Dataset metadata"""
    columnCount: int
    rowCount: int
    columns: List[ColumnMetadata]


class NumericStatistics(BaseModel):
    """Statistics for numeric columns"""
    type: Literal["numeric"]
    count: int
    min: float
    max: float
    mean: float
    median: float
    q1: float
    q3: float
    stdDev: float
    range: float
    trend: Optional[Literal["increasing", "decreasing", "stable"]] = None


class CategoricalStatistics(BaseModel):
    """Statistics for categorical columns"""
    type: Literal["categorical"]
    count: int
    uniqueCount: int
    topValues: List[Dict[str, Any]]
    distribution: Literal["uniform", "skewed", "concentrated"]


class TemporalStatistics(BaseModel):
    """Statistics for temporal columns"""
    type: Literal["temporal"]
    count: int
    minDate: str
    maxDate: str
    timeSpan: str
    granularity: Literal["second", "minute", "hour", "day", "month", "year"]


class TrendInfo(BaseModel):
    """Trend information"""
    column: str
    direction: Literal["increasing", "decreasing", "stable"]
    changePercent: str
    strength: Literal["strong", "moderate", "weak"]


class SummarizeRequest(BaseModel):
    """Request for single visualization analysis"""
    card: Optional[CardInfo] = None
    metadata: DatasetMetadata
    statistics: Dict[str, Any]
    insights: Optional[List[Dict[str, Any]]] = None
    trends: Optional[List[TrendInfo]] = None
    prompt: Optional[str] = None


class VisualizationData(BaseModel):
    """Single visualization data for batch processing"""
    id: str = Field(..., description="Unique ID for this visualization")
    card: Optional[CardInfo] = None
    metadata: DatasetMetadata
    statistics: Dict[str, Any]
    insights: Optional[List[Dict[str, Any]]] = None
    trends: Optional[List[TrendInfo]] = None
    prompt: Optional[str] = None


class BatchAnalyzeRequest(BaseModel):
    """Request for batch analysis"""
    visualizations: List[VisualizationData]
    webhook_url: Optional[str] = Field(None, description="URL to POST results when complete")
    priority: Literal["low", "normal", "high"] = "normal"
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


# ===== Response Models =====

class SummarizeResponse(BaseModel):
    """Response for single analysis"""
    summary: str
    processingTime: Optional[float] = Field(None, description="Processing time in seconds")


class VisualizationResult(BaseModel):
    """Result for single visualization in batch"""
    id: str
    summary: Optional[str] = None
    error: Optional[str] = None
    completed: bool = False
    completedAt: Optional[datetime] = None


class BatchAnalyzeResponse(BaseModel):
    """Immediate response for batch request"""
    job_id: str
    status: Literal["queued", "processing", "completed", "failed"]
    total_visualizations: int
    status_url: str
    webhook_url: Optional[str] = None


class BatchStatusResponse(BaseModel):
    """Status of batch job"""
    job_id: str
    status: Literal["queued", "processing", "completed", "failed", "cancelled"]
    progress: int = Field(..., description="Number of completed visualizations")
    total: int = Field(..., description="Total number of visualizations")
    results: List[VisualizationResult]
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class BatchWebhookPayload(BaseModel):
    """Payload sent to webhook when batch completes"""
    job_id: str
    status: Literal["completed", "failed"]
    total_visualizations: int
    successful: int
    failed: int
    results: List[VisualizationResult]
    completed_at: datetime
    metadata: Optional[Dict[str, Any]] = None
