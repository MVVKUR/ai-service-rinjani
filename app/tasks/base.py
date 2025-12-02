from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from pydantic import BaseModel


class TaskOption(BaseModel):
    """Definition of a task option"""
    name: str
    type: str  # string, number, boolean, array
    description: str
    default: Any = None
    enum: Optional[List[str]] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None


class TaskDefinition(BaseModel):
    """Task type definition"""
    type: str
    name: str
    description: str
    supported_data_types: List[str]
    options: List[TaskOption] = []
    estimated_time_min: int = 2
    estimated_time_max: int = 15


class AnalysisTask(ABC):
    """Base class for analysis tasks"""

    @property
    @abstractmethod
    def task_type(self) -> str:
        """Task type identifier"""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable task name"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Task description"""
        pass

    @property
    def supported_data_types(self) -> List[str]:
        """Supported input data types"""
        return ["statistics", "aggregated"]

    @property
    def options(self) -> List[TaskOption]:
        """Available task options"""
        return []

    @property
    def estimated_time(self) -> Dict[str, int]:
        """Estimated processing time in seconds"""
        return {"min": 2, "max": 15}

    def get_definition(self) -> TaskDefinition:
        """Get task definition"""
        return TaskDefinition(
            type=self.task_type,
            name=self.name,
            description=self.description,
            supported_data_types=self.supported_data_types,
            options=self.options,
            estimated_time_min=self.estimated_time["min"],
            estimated_time_max=self.estimated_time["max"],
        )

    @abstractmethod
    def format_prompt(self, data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> str:
        """
        Format the input data into a prompt for the AI provider.

        Args:
            data: Input data (statistics, metadata, etc.)
            options: Task-specific options

        Returns:
            Formatted prompt string
        """
        pass

    @abstractmethod
    def get_system_prompt(self, language: str = "id") -> str:
        """
        Get the system prompt for this task.

        Args:
            language: Response language code

        Returns:
            System prompt string
        """
        pass

    def validate_input(self, data: Dict[str, Any]) -> bool:
        """
        Validate input data for this task.

        Args:
            data: Input data to validate

        Returns:
            True if valid

        Raises:
            ValidationError if invalid
        """
        return True

    def post_process(self, result: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Post-process the AI response.

        Args:
            result: Raw AI response
            options: Task options

        Returns:
            Processed result dict
        """
        return {"summary": result}
