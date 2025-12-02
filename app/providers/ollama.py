import httpx
import logging
import time
import re
from typing import Dict, Any, Optional, List

from .base import AIProvider, ProviderResponse
from ..core.config import settings

logger = logging.getLogger(__name__)


class OllamaProvider(AIProvider):
    """Ollama AI provider for local LLM inference"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.host = config.get("host", settings.ollama_base_url) if config else settings.ollama_base_url
        self.default_model = config.get("model", settings.ollama_model) if config else settings.ollama_model
        self.timeout = settings.ollama_timeout

        # Default generation options (optimized for fast response)
        self.default_options = {
            "temperature": 0.7,
            "top_p": 0.9,
            "num_predict": 1024,  # Lower for faster response
        }

    @property
    def name(self) -> str:
        return "ollama"

    @property
    def display_name(self) -> str:
        return "Ollama (Local)"

    async def analyze(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        task_type: str = "general",
        options: Optional[Dict[str, Any]] = None
    ) -> ProviderResponse:
        """Execute analysis using Ollama via raw HTTP (preserves thinking tags)"""

        start_time = time.time()
        opts = options or {}

        # Get model from options or use default
        model = opts.pop("model", self.default_model)

        # Merge generation options
        gen_options = {**self.default_options}
        if "temperature" in opts:
            gen_options["temperature"] = opts.pop("temperature")
        if "top_p" in opts:
            gen_options["top_p"] = opts.pop("top_p")
        if "max_tokens" in opts:
            gen_options["num_predict"] = opts.pop("max_tokens")

        # Build messages
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        # Build request payload
        payload = {
            "model": model,
            "messages": messages,
            "options": gen_options,
            "stream": False,
        }

        try:
            logger.info(f"Ollama analyzing with model: {model}")
            logger.debug(f"Prompt length: {len(prompt)} chars")

            # Use raw HTTP to preserve thinking tags
            # Configure timeout: 30s connect, unlimited read for long thinking
            timeout_config = httpx.Timeout(
                connect=30.0,
                read=self.timeout,
                write=30.0,
                pool=30.0
            )
            async with httpx.AsyncClient(timeout=timeout_config) as client:
                response = await client.post(
                    f"{self.host}/api/chat",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

            processing_time = int((time.time() - start_time) * 1000)
            content = data.get("message", {}).get("content", "")

            # Strip thinking tags for clean output
            content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL).strip()

            # Extract token counts if available
            tokens_input = data.get("prompt_eval_count")
            tokens_output = data.get("eval_count")

            logger.info(f"Ollama analysis completed in {processing_time}ms")

            return ProviderResponse(
                content=content,
                model=model,
                tokens_input=tokens_input,
                tokens_output=tokens_output,
                processing_time_ms=processing_time,
                metadata={
                    "provider": self.name,
                    "host": self.host,
                }
            )

        except httpx.TimeoutException as e:
            logger.error(f"Ollama request timed out after {self.timeout}s: {e}")
            raise
        except Exception as e:
            logger.error(f"Ollama analysis failed: {e}", exc_info=True)
            raise

    async def health_check(self) -> Dict[str, Any]:
        """Check Ollama service health"""
        start_time = time.time()

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{self.host}/api/tags")
                response.raise_for_status()
                data = response.json()

            latency = int((time.time() - start_time) * 1000)

            return {
                "status": "healthy",
                "latency_ms": latency,
                "host": self.host,
                "model": self.default_model,
                "available_models": len(data.get("models", [])),
            }
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "host": self.host,
            }

    async def list_models(self) -> List[Dict[str, Any]]:
        """List available Ollama models"""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(f"{self.host}/api/tags")
                response.raise_for_status()
                data = response.json()

            models = []
            for model in data.get("models", []):
                model_info = {
                    "name": model.get("name", "").split(":")[0],
                    "full_name": model.get("name"),
                    "display_name": model.get("name", "").split(":")[0].title(),
                    "size_bytes": model.get("size", 0),
                    "size_gb": round(model.get("size", 0) / (1024**3), 2),
                    "modified_at": model.get("modified_at"),
                    "digest": model.get("digest"),
                    "status": "ready",
                    "is_default": model.get("name", "").startswith(self.default_model),
                }

                # Add parameter count estimation based on name
                name_lower = model.get("name", "").lower()
                if "70b" in name_lower:
                    model_info["parameter_count"] = "70B"
                elif "32b" in name_lower:
                    model_info["parameter_count"] = "32B"
                elif "13b" in name_lower:
                    model_info["parameter_count"] = "13B"
                elif "8b" in name_lower:
                    model_info["parameter_count"] = "8B"
                elif "7b" in name_lower:
                    model_info["parameter_count"] = "7B"
                elif "3b" in name_lower:
                    model_info["parameter_count"] = "3B"
                else:
                    model_info["parameter_count"] = "Unknown"

                models.append(model_info)

            return models

        except Exception as e:
            logger.error(f"Failed to list Ollama models: {e}")
            return []

    async def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific model"""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"{self.host}/api/show",
                    json={"name": model_name}
                )
                response.raise_for_status()
                data = response.json()

            return {
                "name": model_name,
                "modelfile": data.get("modelfile"),
                "parameters": data.get("parameters"),
                "template": data.get("template"),
                "details": data.get("details", {}),
                "license": data.get("license"),
                "status": "ready",
            }

        except Exception as e:
            logger.error(f"Failed to get model info for {model_name}: {e}")
            return None

    async def pull_model(self, model_name: str) -> Dict[str, Any]:
        """Pull/download a model from Ollama registry"""
        try:
            logger.info(f"Pulling model: {model_name}")

            async with httpx.AsyncClient(timeout=3600) as client:  # Long timeout for download
                response = await client.post(
                    f"{self.host}/api/pull",
                    json={"name": model_name, "stream": False}
                )
                response.raise_for_status()

            return {
                "model": model_name,
                "status": "completed",
                "message": f"Model {model_name} pulled successfully"
            }

        except Exception as e:
            logger.error(f"Failed to pull model {model_name}: {e}")
            return {
                "model": model_name,
                "status": "failed",
                "error": str(e)
            }

    async def delete_model(self, model_name: str) -> bool:
        """Delete a model from local storage"""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.delete(
                    f"{self.host}/api/delete",
                    json={"name": model_name}
                )
                response.raise_for_status()

            logger.info(f"Deleted model: {model_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete model {model_name}: {e}")
            return False


# Default instance
ollama_provider = OllamaProvider()
