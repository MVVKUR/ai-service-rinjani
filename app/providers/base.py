from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel


class ProviderConfig(BaseModel):
    """Base configuration for AI providers"""
    name: str
    display_name: str
    is_available: bool = True


class ProviderResponse(BaseModel):
    """Standard response from AI providers"""
    content: str
    model: str
    tokens_input: Optional[int] = None
    tokens_output: Optional[int] = None
    processing_time_ms: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class AIProvider(ABC):
    """Abstract base class for AI providers"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier"""
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human-readable provider name"""
        pass

    @abstractmethod
    async def analyze(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        task_type: str = "general",
        options: Optional[Dict[str, Any]] = None
    ) -> ProviderResponse:
        """
        Execute analysis with the AI provider.

        Args:
            prompt: The user prompt/data to analyze
            system_prompt: Optional system instructions
            task_type: Type of analysis task
            options: Provider-specific options

        Returns:
            ProviderResponse with the analysis result
        """
        pass

    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        Check provider health and availability.

        Returns:
            Dict with status, latency_ms, and optional details
        """
        pass

    @abstractmethod
    async def list_models(self) -> list:
        """
        List available models for this provider.

        Returns:
            List of available model configurations
        """
        pass

    @abstractmethod
    async def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific model.

        Args:
            model_name: Name of the model

        Returns:
            Model information dict or None if not found
        """
        pass
