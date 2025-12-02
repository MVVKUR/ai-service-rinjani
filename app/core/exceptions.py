from typing import Optional, Dict, Any


class APIError(Exception):
    """Base API exception"""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to API error response format"""
        response = {
            "error": {
                "code": self.code,
                "message": self.message,
            }
        }
        if self.details:
            response["error"]["details"] = self.details
        return response


class ValidationError(APIError):
    """Request validation error"""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=400,
            details=details,
        )


class NotFoundError(APIError):
    """Resource not found error"""

    def __init__(self, resource: str, identifier: str):
        super().__init__(
            code="NOT_FOUND",
            message=f"{resource} '{identifier}' not found",
            status_code=404,
            details={"resource": resource, "identifier": identifier},
        )


class ProcessingError(APIError):
    """Analysis processing error"""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="PROCESSING_ERROR",
            message=message,
            status_code=500,
            details=details,
        )


class ProviderError(APIError):
    """AI provider error"""

    def __init__(self, provider: str, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            code="PROVIDER_ERROR",
            message=f"Provider '{provider}' error: {message}",
            status_code=502,
            details={"provider": provider, **(details or {})},
        )


class RateLimitError(APIError):
    """Rate limit exceeded error"""

    def __init__(self, retry_after: int = 60):
        super().__init__(
            code="RATE_LIMIT_EXCEEDED",
            message="Too many requests. Please try again later.",
            status_code=429,
            details={"retry_after": retry_after},
        )


class FileTooLargeError(APIError):
    """File size exceeded error"""

    def __init__(self, max_size_mb: int):
        super().__init__(
            code="FILE_TOO_LARGE",
            message=f"File exceeds maximum size of {max_size_mb}MB",
            status_code=413,
            details={"max_size_mb": max_size_mb},
        )


class InvalidTaskError(APIError):
    """Invalid task type error"""

    def __init__(self, task_type: str, available_tasks: list):
        super().__init__(
            code="INVALID_TASK",
            message=f"Unknown task type: '{task_type}'",
            status_code=400,
            details={"task_type": task_type, "available_tasks": available_tasks},
        )


class JobNotFoundError(NotFoundError):
    """Job not found error"""

    def __init__(self, job_id: str):
        super().__init__("Job", job_id)
        self.code = "JOB_NOT_FOUND"


class FileNotFoundError(NotFoundError):
    """File not found error"""

    def __init__(self, file_id: str):
        super().__init__("File", file_id)
        self.code = "FILE_NOT_FOUND"


class ModelNotAvailableError(APIError):
    """Model not available error"""

    def __init__(self, model_name: str):
        super().__init__(
            code="MODEL_NOT_AVAILABLE",
            message=f"Model '{model_name}' is not available",
            status_code=404,
            details={"model": model_name},
        )
