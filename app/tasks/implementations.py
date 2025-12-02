"""Concrete implementations of analysis tasks"""

from typing import Dict, Any, Optional, List
from .base import AnalysisTask, TaskOption
from .prompts import get_system_prompt


class SummarizeTask(AnalysisTask):
    """Generate insights and summary from data statistics"""

    @property
    def task_type(self) -> str:
        return "summarize"

    @property
    def name(self) -> str:
        return "Data Summarization"

    @property
    def description(self) -> str:
        return "Generate natural language insights and summary from statistical data"

    @property
    def supported_data_types(self) -> List[str]:
        return ["statistics", "aggregated", "time_series"]

    @property
    def options(self) -> List[TaskOption]:
        return [
            TaskOption(
                name="language",
                type="string",
                description="Response language",
                default="id",
                enum=["id", "en"],
            ),
            TaskOption(
                name="detail_level",
                type="string",
                description="Level of detail in the summary",
                default="standard",
                enum=["brief", "standard", "detailed"],
            ),
            TaskOption(
                name="focus_areas",
                type="array",
                description="Specific aspects to focus on",
                default=[],
            ),
        ]

    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        opts = options or {}
        prompt_parts = []

        # Context information
        context = data.get("context", {})
        if context:
            if context.get("name"):
                prompt_parts.append(f"**Visualization:** {context['name']}")
            if context.get("type"):
                prompt_parts.append(f"**Chart Type:** {context['type']}")
            if context.get("description"):
                prompt_parts.append(f"**Description:** {context['description']}")
            prompt_parts.append("")

        # Metadata
        metadata = data.get("metadata", {})
        if metadata:
            prompt_parts.append(f"**Dataset:** {metadata.get('row_count', 'N/A')} rows, {metadata.get('column_count', 'N/A')} columns")

            if metadata.get("time_range"):
                tr = metadata["time_range"]
                prompt_parts.append(f"**Time Range:** {tr.get('start', 'N/A')} to {tr.get('end', 'N/A')}")

            prompt_parts.append("")

            # Columns
            if metadata.get("columns"):
                prompt_parts.append("**Columns:**")
                for col in metadata["columns"]:
                    col_info = f"- {col.get('name', 'Unknown')} ({col.get('type', 'unknown')})"
                    if col.get("semantic_type"):
                        col_info += f" [{col['semantic_type']}]"
                    prompt_parts.append(col_info)
                prompt_parts.append("")

        # Statistics
        statistics = data.get("statistics", {})
        if statistics:
            prompt_parts.append("**Statistics:**")
            for col_name, stats in statistics.items():
                stats_type = stats.get("type", "unknown")

                if stats_type == "numeric":
                    prompt_parts.append(f"\n**{col_name}** (Numeric):")
                    prompt_parts.append(f"  - Count: {stats.get('count', 'N/A')}")
                    prompt_parts.append(f"  - Range: {stats.get('min', 'N/A')} to {stats.get('max', 'N/A')}")
                    prompt_parts.append(f"  - Mean: {stats.get('mean', 'N/A')}")
                    prompt_parts.append(f"  - Median: {stats.get('median', 'N/A')}")
                    prompt_parts.append(f"  - Std Dev: {stats.get('std_dev', 'N/A')}")
                    if stats.get("trend"):
                        prompt_parts.append(f"  - Trend: {stats['trend']}")

                elif stats_type == "categorical":
                    prompt_parts.append(f"\n**{col_name}** (Categorical):")
                    prompt_parts.append(f"  - Total: {stats.get('count', 'N/A')}")
                    prompt_parts.append(f"  - Unique Values: {stats.get('unique_count', 'N/A')}")
                    if stats.get("top_values"):
                        prompt_parts.append("  - Top Values:")
                        for val in stats["top_values"][:5]:
                            prompt_parts.append(f"    - {val.get('value')}: {val.get('count')} ({val.get('percentage', 0):.1f}%)")

                elif stats_type == "temporal":
                    prompt_parts.append(f"\n**{col_name}** (Temporal):")
                    prompt_parts.append(f"  - Count: {stats.get('count', 'N/A')}")
                    prompt_parts.append(f"  - From: {stats.get('min', 'N/A')}")
                    prompt_parts.append(f"  - To: {stats.get('max', 'N/A')}")
                    prompt_parts.append(f"  - Granularity: {stats.get('granularity', 'N/A')}")

            prompt_parts.append("")

        # Trends
        trends = data.get("trends", [])
        if trends:
            prompt_parts.append("**Trends:**")
            for trend in trends:
                trend_str = f"- {trend.get('column', 'Unknown')}: {trend.get('direction', 'N/A')}"
                if trend.get("change_percent"):
                    trend_str += f" ({trend['change_percent']}% change)"
                if trend.get("confidence"):
                    trend_str += f" [confidence: {trend['confidence']:.0%}]"
                prompt_parts.append(trend_str)
            prompt_parts.append("")

        # Correlations
        correlations = data.get("correlations", [])
        if correlations:
            prompt_parts.append("**Correlations:**")
            for corr in correlations:
                cols = corr.get("columns", [])
                if len(cols) >= 2:
                    prompt_parts.append(f"- {cols[0]} ↔ {cols[1]}: {corr.get('coefficient', 'N/A')} ({corr.get('relationship', 'N/A')})")
            prompt_parts.append("")

        # Analysis request based on detail level
        detail_level = opts.get("detail_level", "standard")
        focus_areas = opts.get("focus_areas", [])

        prompt_parts.append("**Analysis Request:**")
        if detail_level == "brief":
            prompt_parts.append("Provide a brief summary (2-3 key points).")
        elif detail_level == "detailed":
            prompt_parts.append("Provide a comprehensive analysis including:")
            prompt_parts.append("1. Executive summary")
            prompt_parts.append("2. Key insights and patterns")
            prompt_parts.append("3. Notable trends or anomalies")
            prompt_parts.append("4. Detailed breakdown by metric")
            prompt_parts.append("5. Actionable recommendations")
        else:
            prompt_parts.append("Provide a standard analysis including:")
            prompt_parts.append("1. Key insights and patterns")
            prompt_parts.append("2. Notable trends")
            prompt_parts.append("3. Actionable recommendations")

        if focus_areas:
            prompt_parts.append(f"\nFocus particularly on: {', '.join(focus_areas)}")

        return "\n".join(prompt_parts)

    def get_system_prompt(self, language: str = "id") -> str:
        return get_system_prompt("summarize", language)


class AnomalyDetectionTask(AnalysisTask):
    """Detect anomalies and outliers in data"""

    @property
    def task_type(self) -> str:
        return "anomaly_detection"

    @property
    def name(self) -> str:
        return "Anomaly Detection"

    @property
    def description(self) -> str:
        return "Identify outliers and unusual patterns in data"

    @property
    def supported_data_types(self) -> List[str]:
        return ["statistics", "time_series", "raw"]

    @property
    def options(self) -> List[TaskOption]:
        return [
            TaskOption(
                name="sensitivity",
                type="string",
                description="Detection sensitivity",
                default="medium",
                enum=["low", "medium", "high"],
            ),
            TaskOption(
                name="method",
                type="string",
                description="Detection method",
                default="auto",
                enum=["auto", "statistical", "ml_based"],
            ),
        ]

    @property
    def estimated_time(self) -> Dict[str, int]:
        return {"min": 3, "max": 20}

    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        opts = options or {}
        sensitivity = opts.get("sensitivity", "medium")

        prompt_parts = [
            "**Anomaly Detection Analysis**",
            f"Sensitivity Level: {sensitivity}",
            ""
        ]

        # Add statistics
        statistics = data.get("statistics", {})
        if statistics:
            prompt_parts.append("**Data Statistics:**")
            for col_name, stats in statistics.items():
                if stats.get("type") == "numeric":
                    prompt_parts.append(f"\n**{col_name}:**")
                    prompt_parts.append(f"  - Mean: {stats.get('mean', 'N/A')}")
                    prompt_parts.append(f"  - Std Dev: {stats.get('std_dev', 'N/A')}")
                    prompt_parts.append(f"  - Min: {stats.get('min', 'N/A')}")
                    prompt_parts.append(f"  - Max: {stats.get('max', 'N/A')}")
                    prompt_parts.append(f"  - Q1: {stats.get('q1', 'N/A')}")
                    prompt_parts.append(f"  - Q3: {stats.get('q3', 'N/A')}")

                    # Calculate IQR bounds if available
                    if stats.get("q1") and stats.get("q3"):
                        iqr = stats["q3"] - stats["q1"]
                        lower_bound = stats["q1"] - 1.5 * iqr
                        upper_bound = stats["q3"] + 1.5 * iqr
                        prompt_parts.append(f"  - IQR Bounds: [{lower_bound:.2f}, {upper_bound:.2f}]")

        prompt_parts.append("")
        prompt_parts.append("**Task:**")
        prompt_parts.append("1. Identify potential anomalies based on statistical measures")
        prompt_parts.append("2. Explain why each identified value is considered anomalous")
        prompt_parts.append("3. Assess the severity and potential impact")
        prompt_parts.append("4. Recommend actions for investigation")

        return "\n".join(prompt_parts)

    def get_system_prompt(self, language: str = "id") -> str:
        return get_system_prompt("anomaly_detection", language)


class TrendAnalysisTask(AnalysisTask):
    """Analyze trends and forecast directions"""

    @property
    def task_type(self) -> str:
        return "trend_analysis"

    @property
    def name(self) -> str:
        return "Trend Analysis"

    @property
    def description(self) -> str:
        return "Analyze temporal patterns and forecast directions"

    @property
    def supported_data_types(self) -> List[str]:
        return ["time_series", "statistics"]

    @property
    def options(self) -> List[TaskOption]:
        return [
            TaskOption(
                name="forecast_periods",
                type="integer",
                description="Number of periods to forecast",
                default=3,
                min_value=1,
                max_value=12,
            ),
            TaskOption(
                name="seasonality",
                type="boolean",
                description="Consider seasonality",
                default=True,
            ),
        ]

    @property
    def estimated_time(self) -> Dict[str, int]:
        return {"min": 3, "max": 25}

    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        opts = options or {}
        forecast_periods = opts.get("forecast_periods", 3)
        seasonality = opts.get("seasonality", True)

        prompt_parts = [
            "**Trend Analysis**",
            f"Forecast Periods: {forecast_periods}",
            f"Consider Seasonality: {'Yes' if seasonality else 'No'}",
            ""
        ]

        # Add time range info
        metadata = data.get("metadata", {})
        if metadata.get("time_range"):
            tr = metadata["time_range"]
            prompt_parts.append(f"**Time Range:** {tr.get('start')} to {tr.get('end')}")
            prompt_parts.append("")

        # Add trend information
        trends = data.get("trends", [])
        if trends:
            prompt_parts.append("**Observed Trends:**")
            for trend in trends:
                prompt_parts.append(f"- {trend.get('column')}: {trend.get('direction')} ({trend.get('change_percent', 0)}% change)")
                if trend.get("seasonality"):
                    s = trend["seasonality"]
                    prompt_parts.append(f"  Seasonality: {s.get('period', 'N/A')} (strength: {s.get('strength', 'N/A')})")
            prompt_parts.append("")

        # Add statistics
        statistics = data.get("statistics", {})
        if statistics:
            prompt_parts.append("**Statistics:**")
            for col_name, stats in statistics.items():
                if stats.get("type") == "numeric":
                    prompt_parts.append(f"- {col_name}: mean={stats.get('mean')}, trend={stats.get('trend', 'N/A')}")

        prompt_parts.append("")
        prompt_parts.append("**Task:**")
        prompt_parts.append("1. Analyze the overall trend direction and strength")
        prompt_parts.append("2. Identify any cyclical or seasonal patterns")
        prompt_parts.append("3. Note any significant changes or inflection points")
        prompt_parts.append(f"4. Provide a forecast outlook for the next {forecast_periods} periods")
        prompt_parts.append("5. State confidence level in the predictions")

        return "\n".join(prompt_parts)

    def get_system_prompt(self, language: str = "id") -> str:
        return get_system_prompt("trend_analysis", language)


class CorrelationTask(AnalysisTask):
    """Analyze correlations between variables"""

    @property
    def task_type(self) -> str:
        return "correlation"

    @property
    def name(self) -> str:
        return "Correlation Analysis"

    @property
    def description(self) -> str:
        return "Find relationships between variables"

    @property
    def options(self) -> List[TaskOption]:
        return [
            TaskOption(
                name="min_correlation",
                type="number",
                description="Minimum correlation threshold to report",
                default=0.5,
                min_value=0,
                max_value=1,
            ),
            TaskOption(
                name="include_weak",
                type="boolean",
                description="Include weak correlations",
                default=False,
            ),
        ]

    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        opts = options or {}
        min_corr = opts.get("min_correlation", 0.5)

        prompt_parts = [
            "**Correlation Analysis**",
            f"Minimum Threshold: {min_corr}",
            ""
        ]

        # Add correlations
        correlations = data.get("correlations", [])
        if correlations:
            prompt_parts.append("**Correlation Matrix:**")
            for corr in correlations:
                cols = corr.get("columns", [])
                coef = corr.get("coefficient", 0)
                if len(cols) >= 2 and abs(coef) >= min_corr:
                    prompt_parts.append(f"- {cols[0]} ↔ {cols[1]}: {coef:.3f}")
            prompt_parts.append("")

        # Add statistics for context
        statistics = data.get("statistics", {})
        if statistics:
            prompt_parts.append("**Variable Statistics:**")
            for col_name, stats in statistics.items():
                if stats.get("type") == "numeric":
                    prompt_parts.append(f"- {col_name}: mean={stats.get('mean')}, std={stats.get('std_dev')}")

        prompt_parts.append("")
        prompt_parts.append("**Task:**")
        prompt_parts.append("1. Analyze the strength and direction of correlations")
        prompt_parts.append("2. Identify the most significant relationships")
        prompt_parts.append("3. Discuss potential causal relationships (with caveats)")
        prompt_parts.append("4. Suggest variables that might be driving others")

        return "\n".join(prompt_parts)

    def get_system_prompt(self, language: str = "id") -> str:
        return get_system_prompt("correlation", language)


class SentimentTask(AnalysisTask):
    """Analyze sentiment in text data"""

    @property
    def task_type(self) -> str:
        return "sentiment"

    @property
    def name(self) -> str:
        return "Sentiment Analysis"

    @property
    def description(self) -> str:
        return "Analyze text sentiment and emotional tone"

    @property
    def supported_data_types(self) -> List[str]:
        return ["text", "raw"]

    @property
    def options(self) -> List[TaskOption]:
        return [
            TaskOption(
                name="granularity",
                type="string",
                description="Analysis granularity",
                default="document",
                enum=["document", "sentence", "aspect"],
            ),
        ]

    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        opts = options or {}
        granularity = opts.get("granularity", "document")

        prompt_parts = [
            "**Sentiment Analysis**",
            f"Granularity: {granularity}",
            ""
        ]

        # Add text statistics if available
        statistics = data.get("statistics", {})
        for col_name, stats in statistics.items():
            if stats.get("type") == "categorical":
                prompt_parts.append(f"**{col_name} Distribution:**")
                for val in stats.get("top_values", [])[:10]:
                    prompt_parts.append(f"- {val.get('value')}: {val.get('count')} ({val.get('percentage', 0):.1f}%)")
                prompt_parts.append("")

        prompt_parts.append("**Task:**")
        prompt_parts.append("1. Determine overall sentiment (positive/negative/neutral)")
        prompt_parts.append("2. Identify emotional tones and nuances")
        prompt_parts.append("3. Extract main themes and topics")
        prompt_parts.append("4. Provide sentiment distribution if applicable")

        return "\n".join(prompt_parts)

    def get_system_prompt(self, language: str = "id") -> str:
        return get_system_prompt("sentiment", language)


class ComparisonTask(AnalysisTask):
    """Compare multiple datasets or time periods"""

    @property
    def task_type(self) -> str:
        return "comparison"

    @property
    def name(self) -> str:
        return "Data Comparison"

    @property
    def description(self) -> str:
        return "Compare multiple datasets or time periods"

    @property
    def options(self) -> List[TaskOption]:
        return [
            TaskOption(
                name="comparison_type",
                type="string",
                description="Type of comparison",
                default="absolute",
                enum=["absolute", "percentage", "ranking"],
            ),
        ]

    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        opts = options or {}
        comparison_type = opts.get("comparison_type", "absolute")

        prompt_parts = [
            "**Comparative Analysis**",
            f"Comparison Type: {comparison_type}",
            ""
        ]

        # Add statistics
        statistics = data.get("statistics", {})
        if statistics:
            prompt_parts.append("**Data Summary:**")
            for col_name, stats in statistics.items():
                prompt_parts.append(f"\n**{col_name}:**")
                for key, value in stats.items():
                    if key != "type":
                        prompt_parts.append(f"  - {key}: {value}")

        prompt_parts.append("")
        prompt_parts.append("**Task:**")
        prompt_parts.append("1. Compare the datasets/periods systematically")
        prompt_parts.append("2. Identify significant differences")
        prompt_parts.append("3. Highlight similarities")
        prompt_parts.append("4. Provide context for the changes observed")

        return "\n".join(prompt_parts)

    def get_system_prompt(self, language: str = "id") -> str:
        return get_system_prompt("comparison", language)


class RecommendationTask(AnalysisTask):
    """Generate actionable recommendations"""

    @property
    def task_type(self) -> str:
        return "recommendation"

    @property
    def name(self) -> str:
        return "Recommendation Generation"

    @property
    def description(self) -> str:
        return "Generate actionable business recommendations"

    @property
    def supported_data_types(self) -> List[str]:
        return ["statistics", "aggregated", "analysis_results"]

    @property
    def options(self) -> List[TaskOption]:
        return [
            TaskOption(
                name="max_recommendations",
                type="integer",
                description="Maximum number of recommendations",
                default=5,
                min_value=1,
                max_value=10,
            ),
            TaskOption(
                name="priority_focus",
                type="string",
                description="Priority focus area",
                default="balanced",
                enum=["growth", "efficiency", "risk", "balanced"],
            ),
        ]

    @property
    def estimated_time(self) -> Dict[str, int]:
        return {"min": 5, "max": 30}

    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        opts = options or {}
        max_recs = opts.get("max_recommendations", 5)
        focus = opts.get("priority_focus", "balanced")

        prompt_parts = [
            "**Recommendation Generation**",
            f"Maximum Recommendations: {max_recs}",
            f"Priority Focus: {focus}",
            ""
        ]

        # Add all available data
        context = data.get("context", {})
        if context:
            prompt_parts.append(f"**Context:** {context.get('name', 'N/A')}")
            prompt_parts.append("")

        statistics = data.get("statistics", {})
        if statistics:
            prompt_parts.append("**Key Metrics:**")
            for col_name, stats in statistics.items():
                if stats.get("type") == "numeric":
                    prompt_parts.append(f"- {col_name}: mean={stats.get('mean')}, trend={stats.get('trend', 'N/A')}")

        trends = data.get("trends", [])
        if trends:
            prompt_parts.append("\n**Trends:**")
            for trend in trends:
                prompt_parts.append(f"- {trend.get('column')}: {trend.get('direction')} ({trend.get('change_percent', 0)}%)")

        prompt_parts.append("")
        prompt_parts.append("**Task:**")
        prompt_parts.append(f"Generate up to {max_recs} actionable recommendations with:")
        prompt_parts.append("1. Clear, specific recommendation title")
        prompt_parts.append("2. Detailed explanation and rationale")
        prompt_parts.append("3. Priority level (high/medium/low)")
        prompt_parts.append("4. Concrete action items")
        prompt_parts.append(f"5. Focus on {focus} as the priority area")

        return "\n".join(prompt_parts)

    def get_system_prompt(self, language: str = "id") -> str:
        return get_system_prompt("recommendation", language)


# Export all task classes
ALL_TASKS = [
    SummarizeTask,
    AnomalyDetectionTask,
    TrendAnalysisTask,
    CorrelationTask,
    SentimentTask,
    ComparisonTask,
    RecommendationTask,
]
