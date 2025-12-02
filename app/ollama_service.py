import ollama
import json
import logging
from typing import Dict, Any, Optional
from .config import settings
from .models import SummarizeRequest

logger = logging.getLogger(__name__)


class OllamaService:
    """Service for interacting with Ollama"""

    def __init__(self):
        self.client = ollama.Client(host=settings.ollama_host)
        self.model = settings.ollama_model

    def format_prompt(self, data: SummarizeRequest) -> str:
        """Format the aggregated statistics into a prompt for Ollama"""

        prompt_parts = []

        # Card information
        if data.card:
            prompt_parts.append(f"**Visualization:** {data.card.name or 'Untitled'}")
            if data.card.display:
                prompt_parts.append(f"**Chart Type:** {data.card.display}")
            if data.card.description:
                prompt_parts.append(f"**Description:** {data.card.description}")
            prompt_parts.append("")

        # Metadata
        prompt_parts.append(f"**Dataset:** {data.metadata.rowCount} rows, {data.metadata.columnCount} columns")
        prompt_parts.append("")

        # Column information
        prompt_parts.append("**Columns:**")
        for col in data.metadata.columns:
            col_info = f"- {col.name} ({col.type})"
            if col.semanticType:
                col_info += f" [{col.semanticType}]"
            prompt_parts.append(col_info)
        prompt_parts.append("")

        # Statistics
        prompt_parts.append("**Statistics:**")
        for col_name, stats in data.statistics.items():
            stats_type = stats.get("type", "unknown")

            if stats_type == "numeric":
                prompt_parts.append(f"\n**{col_name}** (Numeric):")
                prompt_parts.append(f"  - Count: {stats.get('count', 'N/A')}")
                prompt_parts.append(f"  - Range: {stats.get('min', 'N/A')} to {stats.get('max', 'N/A')}")
                prompt_parts.append(f"  - Mean: {stats.get('mean', 'N/A')}")
                prompt_parts.append(f"  - Median: {stats.get('median', 'N/A')}")
                prompt_parts.append(f"  - Std Dev: {stats.get('stdDev', 'N/A')}")
                if stats.get('trend'):
                    prompt_parts.append(f"  - Trend: {stats['trend']}")

            elif stats_type == "categorical":
                prompt_parts.append(f"\n**{col_name}** (Categorical):")
                prompt_parts.append(f"  - Total Values: {stats.get('count', 'N/A')}")
                prompt_parts.append(f"  - Unique Values: {stats.get('uniqueCount', 'N/A')}")
                prompt_parts.append(f"  - Distribution: {stats.get('distribution', 'N/A')}")
                if stats.get('topValues'):
                    prompt_parts.append("  - Top Values:")
                    for val in stats['topValues'][:5]:
                        prompt_parts.append(f"    - {val.get('value')}: {val.get('count')} ({val.get('percentage')}%)")

            elif stats_type == "temporal":
                prompt_parts.append(f"\n**{col_name}** (Temporal):")
                prompt_parts.append(f"  - Count: {stats.get('count', 'N/A')}")
                prompt_parts.append(f"  - Time Span: {stats.get('timeSpan', 'N/A')}")
                prompt_parts.append(f"  - From: {stats.get('minDate', 'N/A')}")
                prompt_parts.append(f"  - To: {stats.get('maxDate', 'N/A')}")

        prompt_parts.append("")

        # Trends
        if data.trends:
            prompt_parts.append("**Trends:**")
            for trend in data.trends:
                prompt_parts.append(
                    f"- {trend.column}: {trend.direction} "
                    f"({trend.changePercent}% change, {trend.strength} strength)"
                )
            prompt_parts.append("")

        # Custom prompt or default
        if data.prompt:
            prompt_parts.append(f"\n**Analysis Request:**\n{data.prompt}")
        else:
            prompt_parts.append(
                "\n**Analysis Request:**\n"
                "Based on these aggregated statistics, provide:\n"
                "1. Key insights and patterns\n"
                "2. Notable trends or anomalies\n"
                "3. Actionable recommendations\n"
                "Keep the analysis concise (3-5 paragraphs)."
            )

        return "\n".join(prompt_parts)

    async def analyze(self, data: SummarizeRequest) -> str:
        """Analyze data using Ollama and return summary"""

        try:
            # Format the prompt
            formatted_prompt = self.format_prompt(data)

            logger.info(f"Analyzing with Ollama model: {self.model}")
            logger.debug(f"Prompt:\n{formatted_prompt}")

            # Call Ollama
            response = self.client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Anda adalah seorang analis data yang memberikan wawasan berdasarkan statistik agregat. "
                            "Berikan wawasan yang jelas dan dapat ditindaklanjuti tanpa membuat asumsi tentang data mentah yang tidak Anda miliki. "
                            "Fokus pada pola, tren, dan rekomendasi. "
                            "Gunakan poin-poin dan struktur yang jelas. "
                            "Berikan respons yang ringkas dan profesional. "
                            "PENTING: Anda HARUS merespons HANYA dalam Bahasa Indonesia. "
                            "Jangan gunakan bahasa Inggris atau bahasa lainnya."
                        )
                    },
                    {
                        "role": "user",
                        "content": formatted_prompt
                    }
                ],
                options={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "max_tokens": 1000
                }
            )

            summary = response["message"]["content"]
            logger.info(f"Analysis completed. Summary length: {len(summary)} chars")

            return summary

        except Exception as e:
            logger.error(f"Error analyzing data with Ollama: {e}", exc_info=True)
            raise


# Singleton instance
ollama_service = OllamaService()
