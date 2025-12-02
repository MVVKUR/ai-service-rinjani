"""Task registry for managing analysis task types"""

import logging
from enum import Enum
from typing import Dict, Optional, Type, List

from .base import AnalysisTask, TaskDefinition
from .implementations import (
    SummarizeTask,
    AnomalyDetectionTask,
    TrendAnalysisTask,
    CorrelationTask,
    SentimentTask,
    ComparisonTask,
    RecommendationTask,
    ALL_TASKS,
)

logger = logging.getLogger(__name__)


class TaskType(str, Enum):
    """Enum of available task types"""
    SUMMARIZE = "summarize"
    ANOMALY_DETECTION = "anomaly_detection"
    TREND_ANALYSIS = "trend_analysis"
    CORRELATION = "correlation"
    SENTIMENT = "sentiment"
    COMPARISON = "comparison"
    RECOMMENDATION = "recommendation"


class TaskRegistry:
    """Registry for analysis tasks"""

    def __init__(self):
        self._tasks: Dict[str, Type[AnalysisTask]] = {}
        self._instances: Dict[str, AnalysisTask] = {}

        # Register default tasks
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register all default task types"""
        for task_class in ALL_TASKS:
            instance = task_class()
            self.register(instance.task_type, task_class)

    def register(self, task_type: str, task_class: Type[AnalysisTask]) -> None:
        """Register a task type"""
        self._tasks[task_type] = task_class
        logger.info(f"Registered task: {task_type}")

    def get(self, task_type: str) -> AnalysisTask:
        """
        Get a task instance.

        Args:
            task_type: Task type identifier

        Returns:
            AnalysisTask instance

        Raises:
            ValueError: If task type not found
        """
        if task_type not in self._tasks:
            available = list(self._tasks.keys())
            raise ValueError(f"Unknown task type: '{task_type}'. Available: {available}")

        # Use cached instance
        if task_type not in self._instances:
            self._instances[task_type] = self._tasks[task_type]()

        return self._instances[task_type]

    def list_tasks(self) -> List[TaskDefinition]:
        """List all registered tasks with their definitions"""
        return [self.get(task_type).get_definition() for task_type in self._tasks.keys()]

    def get_task_types(self) -> List[str]:
        """Get list of available task types"""
        return list(self._tasks.keys())

    def is_valid_task(self, task_type: str) -> bool:
        """Check if task type is valid"""
        return task_type in self._tasks


# Global registry instance
task_registry = TaskRegistry()


def get_task(task_type: str) -> AnalysisTask:
    """Convenience function to get a task"""
    return task_registry.get(task_type)
