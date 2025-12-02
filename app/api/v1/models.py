"""Model management endpoints"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any
import logging

from ...providers import get_provider
from ...providers.ollama import OllamaProvider
from ...schemas.responses import ModelListResponse, ModelInfo
from ...core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=ModelListResponse)
async def list_models():
    """
    List all available Ollama models.

    Returns models with their:
    - Name and display name
    - Size information
    - Parameter count
    - Status (ready, downloading, available)
    - Whether it's the default model
    """
    try:
        provider: OllamaProvider = get_provider("ollama")
        models_data = await provider.list_models()

        models = []
        for model_data in models_data:
            models.append(ModelInfo(
                name=model_data.get("name", ""),
                display_name=model_data.get("display_name", model_data.get("name", "")),
                size_gb=model_data.get("size_gb"),
                parameter_count=model_data.get("parameter_count"),
                capabilities=["text_generation", "analysis", "summarization"],
                languages=["en", "id", "multi"],
                context_length=8192,  # Default for most models
                status=model_data.get("status", "ready"),
                is_default=model_data.get("is_default", False),
            ))

        return ModelListResponse(
            models=models,
            default_model=settings.ollama_model,
        )

    except Exception as e:
        logger.error(f"Failed to list models: {e}", exc_info=True)
        raise HTTPException(
            status_code=502,
            detail={
                "code": "PROVIDER_ERROR",
                "message": f"Failed to list models: {str(e)}",
            }
        )


@router.get("/{model_name}")
async def get_model_info(model_name: str) -> Dict[str, Any]:
    """
    Get detailed information about a specific model.

    Includes:
    - Model configuration
    - Template information
    - License details
    """
    try:
        provider: OllamaProvider = get_provider("ollama")
        model_info = await provider.get_model_info(model_name)

        if not model_info:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "MODEL_NOT_AVAILABLE",
                    "message": f"Model '{model_name}' not found",
                }
            )

        return model_info

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get model info for {model_name}: {e}", exc_info=True)
        raise HTTPException(
            status_code=502,
            detail={
                "code": "PROVIDER_ERROR",
                "message": f"Failed to get model info: {str(e)}",
            }
        )


@router.post("/{model_name}/pull")
async def pull_model(
    model_name: str,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Download/update a model from Ollama registry.

    This operation runs asynchronously. Use /models/{model_name}/status
    to check progress.
    """
    try:
        provider: OllamaProvider = get_provider("ollama")

        # Start pull in background
        background_tasks.add_task(provider.pull_model, model_name)

        return {
            "model": model_name,
            "status": "downloading",
            "message": f"Started downloading model '{model_name}'",
            "links": {
                "status": f"/api/v1/models/{model_name}/status",
            }
        }

    except Exception as e:
        logger.error(f"Failed to pull model {model_name}: {e}", exc_info=True)
        raise HTTPException(
            status_code=502,
            detail={
                "code": "PROVIDER_ERROR",
                "message": f"Failed to pull model: {str(e)}",
            }
        )


@router.get("/{model_name}/status")
async def get_model_status(model_name: str) -> Dict[str, Any]:
    """
    Get model download/loading status.
    """
    try:
        provider: OllamaProvider = get_provider("ollama")

        # Check if model exists
        model_info = await provider.get_model_info(model_name)

        if model_info:
            return {
                "model": model_name,
                "status": "ready",
                "message": f"Model '{model_name}' is ready",
            }
        else:
            return {
                "model": model_name,
                "status": "not_found",
                "message": f"Model '{model_name}' not found. Use /models/{model_name}/pull to download.",
            }

    except Exception as e:
        logger.error(f"Failed to get model status for {model_name}: {e}", exc_info=True)
        raise HTTPException(
            status_code=502,
            detail={
                "code": "PROVIDER_ERROR",
                "message": f"Failed to get model status: {str(e)}",
            }
        )


@router.delete("/{model_name}")
async def delete_model(model_name: str) -> Dict[str, Any]:
    """
    Remove a model from local storage.
    """
    try:
        # Prevent deleting default model
        if model_name == settings.ollama_model:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": f"Cannot delete the default model '{model_name}'",
                }
            )

        provider: OllamaProvider = get_provider("ollama")
        deleted = await provider.delete_model(model_name)

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "MODEL_NOT_AVAILABLE",
                    "message": f"Model '{model_name}' not found",
                }
            )

        return {
            "model": model_name,
            "status": "deleted",
            "message": f"Model '{model_name}' has been deleted",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete model {model_name}: {e}", exc_info=True)
        raise HTTPException(
            status_code=502,
            detail={
                "code": "PROVIDER_ERROR",
                "message": f"Failed to delete model: {str(e)}",
            }
        )
