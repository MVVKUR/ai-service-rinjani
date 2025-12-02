"""Request schemas for API endpoints"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal, Union
from .common import DataContext, DataMetadata, TrendInfo, CorrelationInfo


class DataInput(BaseModel):
    """Input data for analysis"""
    format: Literal["statistics", "file_ref", "query"] = Field(
        "statistics",
        description="Input format type"
    )
    context: Optional[DataContext] = Field(None, description="Context about the data")
    metadata: Optional[DataMetadata] = Field(None, description="Dataset metadata")
    statistics: Optional[Dict[str, Any]] = Field(None, description="Column statistics")
    trends: Optional[List[TrendInfo]] = Field(None, description="Trend information")
    correlations: Optional[List[CorrelationInfo]] = Field(None, description="Correlation data")

    # For file_ref format
    file_id: Optional[str] = Field(None, description="Reference to uploaded file")

    # For query format
    connection_id: Optional[str] = Field(None, description="Database connection ID")
    query: Optional[Dict[str, Any]] = Field(None, description="Query specification")


class AnalysisOptions(BaseModel):
    """Common analysis options"""
    language: Literal["id", "en"] = Field("id", description="Response language")
    detail_level: Literal["brief", "standard", "detailed"] = Field(
        "standard",
        description="Level of detail"
    )
    focus_areas: Optional[List[str]] = Field(None, description="Specific areas to focus on")


class AnalyzeRequest(BaseModel):
    """Request for single analysis"""
    task: str = Field(..., description="Analysis task type")
    input: DataInput = Field(..., description="Input data")
    options: Optional[Dict[str, Any]] = Field(None, description="Task-specific options")
    model: Optional[str] = Field(None, description="Model to use (default: configured model)")


class BatchAnalysisItem(BaseModel):
    """Single item in batch analysis"""
    id: str = Field(..., description="Unique identifier for this analysis")
    task: str = Field(..., description="Analysis task type")
    input: DataInput = Field(..., description="Input data")
    options: Optional[Dict[str, Any]] = Field(None, description="Task-specific options")


class WebhookConfig(BaseModel):
    """Webhook configuration for async operations"""
    url: str = Field(..., description="Webhook URL")
    headers: Optional[Dict[str, str]] = Field(None, description="Custom headers")
    events: Optional[List[Literal[
        "queued", "started", "progress", "completed", "failed", "cancelled"
    ]]] = Field(
        ["completed", "failed"],
        description="Events to notify"
    )


class BatchOptions(BaseModel):
    """Options for batch processing"""
    parallel: bool = Field(True, description="Process in parallel")
    max_concurrent: int = Field(3, ge=1, le=10, description="Max concurrent analyses")
    fail_fast: bool = Field(False, description="Stop on first failure")


class BatchAnalyzeRequest(BaseModel):
    """Request for batch analysis"""
    analyses: List[BatchAnalysisItem] = Field(
        ...,
        min_length=1,
        max_length=50,
        description="List of analyses to perform"
    )
    options: Optional[BatchOptions] = Field(None, description="Batch processing options")
    webhook: Optional[WebhookConfig] = Field(None, description="Webhook configuration")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Custom metadata")


class PipelineStep(BaseModel):
    """Single step in analysis pipeline"""
    id: str = Field(..., description="Step identifier")
    task: str = Field(..., description="Analysis task type")
    depends_on: Optional[List[str]] = Field(None, description="Dependencies on other steps")
    options: Optional[Dict[str, Any]] = Field(None, description="Task-specific options")


class PipelineOptions(BaseModel):
    """Options for pipeline execution"""
    return_intermediate: bool = Field(False, description="Return intermediate results")


class PipelineRequest(BaseModel):
    """Request for pipeline analysis"""
    input: DataInput = Field(..., description="Input data")
    steps: List[PipelineStep] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Pipeline steps"
    )
    options: Optional[PipelineOptions] = Field(None, description="Pipeline options")


# ============================================================
# Lead Analysis Request (for sales/marketing dashboards)
# ============================================================

class LeadStats(BaseModel):
    """Lead statistics"""
    total: int = Field(..., description="Total assigned leads")
    on_progress: int = Field(0, description="Leads in progress")
    berminat: int = Field(0, description="Interested leads")
    tidak_berminat: int = Field(0, description="Not interested leads")


class LeadAnalysisRequest(BaseModel):
    """Request for lead/sales analysis"""
    average_movement_distance: Optional[float] = Field(None, description="Average movement distance in km")
    leads: LeadStats = Field(..., description="Lead statistics")

    # Optional additional context
    period: Optional[str] = Field(None, description="Analysis period (e.g., 'January 2025', 'Q1 2025')")
    region: Optional[str] = Field(None, description="Region or area name")
    team: Optional[str] = Field(None, description="Sales team name")
    target: Optional[int] = Field(None, description="Target number of leads")
    additional_metrics: Optional[Dict[str, Any]] = Field(None, description="Any additional metrics")

    # Analysis options
    language: Literal["id", "en"] = Field("id", description="Response language")
    focus: Optional[List[str]] = Field(
        None,
        description="Focus areas: conversion, efficiency, performance, recommendation"
    )


class LeadAnalysisResponse(BaseModel):
    """Response for lead analysis"""
    summary: str = Field(..., description="AI-generated analysis summary")
    insights: Optional[List[Dict[str, Any]]] = Field(None, description="Key insights")
    recommendations: Optional[List[str]] = Field(None, description="Action recommendations")
    metrics: Dict[str, Any] = Field(..., description="Calculated metrics")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")


# Legacy support - map old model names to new ones
class LegacySummarizeRequest(BaseModel):
    """Legacy request format for backward compatibility"""
    card: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any]
    statistics: Dict[str, Any]
    insights: Optional[List[Dict[str, Any]]] = None
    trends: Optional[List[Dict[str, Any]]] = None
    prompt: Optional[str] = None

    def to_analyze_request(self) -> AnalyzeRequest:
        """Convert to new AnalyzeRequest format"""
        context = None
        if self.card:
            context = DataContext(
                name=self.card.get("name"),
                type=self.card.get("display"),
                description=self.card.get("description"),
            )

        # Convert metadata
        from .common import DataMetadata, ColumnInfo

        columns = None
        if self.metadata.get("columns"):
            columns = [
                ColumnInfo(
                    name=col.get("name", ""),
                    type=col.get("type", "string"),
                    semantic_type=col.get("semanticType"),
                )
                for col in self.metadata["columns"]
            ]

        metadata = DataMetadata(
            row_count=self.metadata.get("rowCount"),
            column_count=self.metadata.get("columnCount"),
            columns=columns,
        )

        # Convert trends
        trends = None
        if self.trends:
            trends = [
                TrendInfo(
                    column=t.get("column", ""),
                    direction=t.get("direction", "stable"),
                    change_percent=float(t.get("changePercent", 0)) if t.get("changePercent") else None,
                )
                for t in self.trends
            ]

        data_input = DataInput(
            format="statistics",
            context=context,
            metadata=metadata,
            statistics=self.statistics,
            trends=trends,
        )

        options = {}
        if self.prompt:
            options["custom_prompt"] = self.prompt

        return AnalyzeRequest(
            task="summarize",
            input=data_input,
            options=options if options else None,
        )
