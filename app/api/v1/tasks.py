"""Task registry endpoints"""

from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import logging

from ...tasks import task_registry, TaskType
from ...schemas.responses import TaskListResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=TaskListResponse)
async def list_tasks():
    """
    List all available analysis task types.

    Returns task definitions including:
    - Task type identifier
    - Human-readable name
    - Description
    - Supported data types
    - Available options
    - Estimated processing time
    """
    tasks = task_registry.list_tasks()

    return TaskListResponse(
        tasks=[task.model_dump() for task in tasks]
    )


@router.get("/{task_type}")
async def get_task_details(task_type: str) -> Dict[str, Any]:
    """
    Get detailed information about a specific task type.

    Includes examples and full option specifications.
    """
    if not task_registry.is_valid_task(task_type):
        available = task_registry.get_task_types()
        raise HTTPException(
            status_code=404,
            detail={
                "code": "INVALID_TASK",
                "message": f"Unknown task type: '{task_type}'",
                "available_tasks": available,
            }
        )

    task = task_registry.get(task_type)
    definition = task.get_definition()

    # Add examples based on task type
    examples = _get_task_examples(task_type)

    return {
        **definition.model_dump(),
        "examples": examples,
    }


def _get_task_examples(task_type: str) -> List[Dict[str, Any]]:
    """Get example requests for a task type"""

    examples = {
        "summarize": [
            {
                "description": "Basic sales data summary",
                "request": {
                    "task": "summarize",
                    "input": {
                        "format": "statistics",
                        "context": {
                            "name": "Monthly Sales",
                            "type": "line_chart"
                        },
                        "metadata": {
                            "row_count": 90,
                            "column_count": 2
                        },
                        "statistics": {
                            "revenue": {
                                "type": "numeric",
                                "mean": 50000000,
                                "min": 20000000,
                                "max": 85000000,
                                "trend": "increasing"
                            }
                        }
                    },
                    "options": {
                        "language": "id",
                        "detail_level": "standard"
                    }
                }
            }
        ],
        "anomaly_detection": [
            {
                "description": "Detect outliers in transaction data",
                "request": {
                    "task": "anomaly_detection",
                    "input": {
                        "format": "statistics",
                        "statistics": {
                            "amount": {
                                "type": "numeric",
                                "mean": 100000,
                                "std_dev": 25000,
                                "min": 5000,
                                "max": 500000,
                                "q1": 80000,
                                "q3": 120000
                            }
                        }
                    },
                    "options": {
                        "sensitivity": "high"
                    }
                }
            }
        ],
        "trend_analysis": [
            {
                "description": "Analyze quarterly trends",
                "request": {
                    "task": "trend_analysis",
                    "input": {
                        "format": "statistics",
                        "metadata": {
                            "time_range": {
                                "start": "2024-01-01",
                                "end": "2024-12-31"
                            }
                        },
                        "trends": [
                            {
                                "column": "revenue",
                                "direction": "increasing",
                                "change_percent": 15.5,
                                "confidence": 0.85
                            }
                        ]
                    },
                    "options": {
                        "forecast_periods": 3
                    }
                }
            }
        ],
        "correlation": [
            {
                "description": "Find variable relationships",
                "request": {
                    "task": "correlation",
                    "input": {
                        "format": "statistics",
                        "correlations": [
                            {
                                "columns": ["marketing_spend", "revenue"],
                                "coefficient": 0.78,
                                "relationship": "strong_positive"
                            },
                            {
                                "columns": ["price", "quantity"],
                                "coefficient": -0.45,
                                "relationship": "moderate_negative"
                            }
                        ]
                    },
                    "options": {
                        "min_correlation": 0.3
                    }
                }
            }
        ],
        "recommendation": [
            {
                "description": "Generate business recommendations",
                "request": {
                    "task": "recommendation",
                    "input": {
                        "format": "statistics",
                        "context": {
                            "name": "Q4 Performance Review"
                        },
                        "statistics": {
                            "revenue": {
                                "type": "numeric",
                                "mean": 45000000,
                                "trend": "increasing"
                            },
                            "churn_rate": {
                                "type": "numeric",
                                "mean": 0.05,
                                "trend": "stable"
                            }
                        }
                    },
                    "options": {
                        "max_recommendations": 5,
                        "priority_focus": "growth"
                    }
                }
            }
        ],
    }

    return examples.get(task_type, [])
