"""Common schemas shared across requests and responses"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime


class TopValue(BaseModel):
    """Top value in categorical distribution"""
    value: str
    count: int
    percentage: Optional[float] = None


class ColumnInfo(BaseModel):
    """Column metadata"""
    name: str
    type: str = Field(..., description="Data type: string, integer, float, datetime, boolean")
    semantic_type: Optional[str] = Field(None, description="Semantic type: currency, percentage, count, category, temporal, text")
    unit: Optional[str] = Field(None, description="Unit of measurement")


class DataContext(BaseModel):
    """Context information about the data"""
    name: Optional[str] = Field(None, description="Name/title of the visualization or dataset")
    type: Optional[str] = Field(None, description="Type of visualization (line_chart, bar_chart, etc.)")
    description: Optional[str] = Field(None, description="Description of the data")


class TimeRange(BaseModel):
    """Time range specification"""
    start: Optional[str] = None
    end: Optional[str] = None


class DataMetadata(BaseModel):
    """Metadata about the dataset"""
    row_count: Optional[int] = Field(None, description="Number of rows")
    column_count: Optional[int] = Field(None, description="Number of columns")
    time_range: Optional[TimeRange] = Field(None, description="Time range of the data")
    columns: Optional[List[ColumnInfo]] = Field(None, description="Column definitions")


class NumericStatistics(BaseModel):
    """Statistics for numeric columns"""
    type: Literal["numeric"] = "numeric"
    count: Optional[int] = None
    null_count: Optional[int] = None
    min: Optional[float] = None
    max: Optional[float] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    std_dev: Optional[float] = None
    q1: Optional[float] = None
    q3: Optional[float] = None
    skewness: Optional[float] = None
    kurtosis: Optional[float] = None
    trend: Optional[Literal["increasing", "decreasing", "stable"]] = None
    trend_strength: Optional[float] = Field(None, ge=0, le=1)


class CategoricalStatistics(BaseModel):
    """Statistics for categorical columns"""
    type: Literal["categorical"] = "categorical"
    count: Optional[int] = None
    unique_count: Optional[int] = None
    null_count: Optional[int] = None
    top_values: Optional[List[TopValue]] = None
    distribution_entropy: Optional[float] = None


class TemporalStatistics(BaseModel):
    """Statistics for temporal columns"""
    type: Literal["temporal"] = "temporal"
    count: Optional[int] = None
    min: Optional[str] = None
    max: Optional[str] = None
    granularity: Optional[Literal["hourly", "daily", "weekly", "monthly", "yearly"]] = None
    gaps_detected: Optional[bool] = None


class Seasonality(BaseModel):
    """Seasonality information"""
    detected: bool = False
    period: Optional[str] = None
    strength: Optional[float] = None


class TrendInfo(BaseModel):
    """Trend information for a column"""
    column: str
    direction: Literal["increasing", "decreasing", "stable"]
    change_percent: Optional[float] = None
    period: Optional[str] = None
    confidence: Optional[float] = Field(None, ge=0, le=1)
    seasonality: Optional[Seasonality] = None


class CorrelationInfo(BaseModel):
    """Correlation between two columns"""
    columns: List[str] = Field(..., min_length=2, max_length=2)
    coefficient: float = Field(..., ge=-1, le=1)
    p_value: Optional[float] = None
    relationship: Optional[Literal[
        "strong_positive", "moderate_positive", "weak_positive",
        "none",
        "weak_negative", "moderate_negative", "strong_negative"
    ]] = None


class Pagination(BaseModel):
    """Pagination information"""
    total: int
    limit: int
    offset: int
    has_more: bool
    next_offset: Optional[int] = None
