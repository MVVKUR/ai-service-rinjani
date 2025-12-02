# AI Data Analysis API Specification

> **Version:** 2.0.0
> **Base URL:** `http://localhost:8000/api/v1`
> **LLM Provider:** Ollama (Local)

---

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Core Endpoints](#core-endpoints)
4. [Data Models](#data-models)
5. [Error Handling](#error-handling)
6. [Webhooks](#webhooks)

---

## Overview

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      API Gateway                             │
│                   (FastAPI + Uvicorn)                        │
├─────────────────────────────────────────────────────────────┤
│  /analyze    /tasks    /jobs    /data    /models   /health  │
└──────┬──────────┬────────┬────────┬─────────┬─────────┬─────┘
       │          │        │        │         │         │
       ▼          ▼        ▼        ▼         ▼         ▼
┌──────────┐ ┌────────┐ ┌──────┐ ┌──────┐ ┌───────┐ ┌───────┐
│Task      │ │Task    │ │Job   │ │Data  │ │Model  │ │Health │
│Executor  │ │Registry│ │Queue │ │Layer │ │Manager│ │Check  │
└────┬─────┘ └────────┘ └──┬───┘ └──┬───┘ └───┬───┘ └───────┘
     │                     │        │         │
     ▼                     ▼        ▼         ▼
┌─────────────────────────────────────────────────────────────┐
│                         Redis                                │
│              (Job Queue + Cache + Results)                   │
└─────────────────────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────────────────────┐
│                    Ollama (Local LLM)                        │
│         llama3.2 | llama3.3 | mistral | codellama           │
└─────────────────────────────────────────────────────────────┘
```

### Supported Analysis Tasks

| Task Type | Description | Use Case |
|-----------|-------------|----------|
| `summarize` | Generate insights from data statistics | Dashboard summaries |
| `anomaly_detection` | Identify outliers and unusual patterns | Fraud detection, QA |
| `trend_analysis` | Analyze trends and forecast directions | Sales forecasting |
| `correlation` | Find relationships between variables | Feature analysis |
| `classification` | Categorize data into groups | Customer segmentation |
| `sentiment` | Analyze text sentiment | Review analysis |
| `comparison` | Compare multiple datasets | A/B testing |
| `recommendation` | Generate actionable recommendations | Business insights |

---

## Authentication

### API Key Authentication

```http
X-API-Key: your-api-key-here
```

### Request Headers

| Header | Required | Description |
|--------|----------|-------------|
| `X-API-Key` | Yes | API authentication key |
| `X-Request-ID` | No | Client-generated request tracking ID |
| `Accept-Language` | No | Response language (default: `id` Indonesian) |
| `Content-Type` | Yes | `application/json` |

---

## Core Endpoints

### Health & Status

#### `GET /health`

System health check with component status.

**Response 200:**
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "timestamp": "2025-01-21T10:30:00Z",
  "components": {
    "api": {
      "status": "healthy"
    },
    "redis": {
      "status": "healthy",
      "latency_ms": 2
    },
    "ollama": {
      "status": "healthy",
      "model": "llama3.3",
      "latency_ms": 150
    }
  }
}
```

---

### Task Registry

#### `GET /tasks`

List all available analysis task types.

**Response 200:**
```json
{
  "tasks": [
    {
      "type": "summarize",
      "name": "Data Summarization",
      "description": "Generate natural language insights from statistical data",
      "supported_data_types": ["statistics", "aggregated", "time_series"],
      "options": {
        "language": {
          "type": "string",
          "default": "id",
          "enum": ["id", "en"]
        },
        "detail_level": {
          "type": "string",
          "default": "standard",
          "enum": ["brief", "standard", "detailed"]
        },
        "focus_areas": {
          "type": "array",
          "items": "string",
          "description": "Specific aspects to focus on"
        }
      },
      "estimated_time_seconds": {
        "min": 2,
        "max": 15
      }
    },
    {
      "type": "anomaly_detection",
      "name": "Anomaly Detection",
      "description": "Identify outliers and unusual patterns in data",
      "supported_data_types": ["statistics", "time_series", "raw"],
      "options": {
        "sensitivity": {
          "type": "string",
          "default": "medium",
          "enum": ["low", "medium", "high"]
        },
        "method": {
          "type": "string",
          "default": "auto",
          "enum": ["auto", "statistical", "ml_based"]
        }
      },
      "estimated_time_seconds": {
        "min": 3,
        "max": 20
      }
    },
    {
      "type": "trend_analysis",
      "name": "Trend Analysis",
      "description": "Analyze temporal patterns and forecast directions",
      "supported_data_types": ["time_series", "statistics"],
      "options": {
        "forecast_periods": {
          "type": "integer",
          "default": 3,
          "min": 1,
          "max": 12
        },
        "seasonality": {
          "type": "boolean",
          "default": true
        }
      },
      "estimated_time_seconds": {
        "min": 3,
        "max": 25
      }
    },
    {
      "type": "correlation",
      "name": "Correlation Analysis",
      "description": "Find relationships between variables",
      "supported_data_types": ["statistics", "raw"],
      "options": {
        "min_correlation": {
          "type": "number",
          "default": 0.5,
          "min": 0,
          "max": 1
        },
        "include_weak": {
          "type": "boolean",
          "default": false
        }
      },
      "estimated_time_seconds": {
        "min": 2,
        "max": 15
      }
    },
    {
      "type": "sentiment",
      "name": "Sentiment Analysis",
      "description": "Analyze text sentiment and emotional tone",
      "supported_data_types": ["text", "raw"],
      "options": {
        "granularity": {
          "type": "string",
          "default": "document",
          "enum": ["document", "sentence", "aspect"]
        }
      },
      "estimated_time_seconds": {
        "min": 2,
        "max": 10
      }
    },
    {
      "type": "comparison",
      "name": "Data Comparison",
      "description": "Compare multiple datasets or time periods",
      "supported_data_types": ["statistics", "aggregated"],
      "options": {
        "comparison_type": {
          "type": "string",
          "default": "absolute",
          "enum": ["absolute", "percentage", "ranking"]
        }
      },
      "estimated_time_seconds": {
        "min": 3,
        "max": 20
      }
    },
    {
      "type": "recommendation",
      "name": "Recommendation Generation",
      "description": "Generate actionable business recommendations",
      "supported_data_types": ["statistics", "aggregated", "analysis_results"],
      "options": {
        "max_recommendations": {
          "type": "integer",
          "default": 5,
          "min": 1,
          "max": 10
        },
        "priority_focus": {
          "type": "string",
          "default": "balanced",
          "enum": ["growth", "efficiency", "risk", "balanced"]
        }
      },
      "estimated_time_seconds": {
        "min": 5,
        "max": 30
      }
    }
  ]
}
```

#### `GET /tasks/{task_type}`

Get detailed information about a specific task type.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `task_type` | string | The task type identifier |

**Response 200:**
```json
{
  "type": "summarize",
  "name": "Data Summarization",
  "description": "Generate natural language insights from statistical data",
  "supported_data_types": ["statistics", "aggregated", "time_series"],
  "options": { ... },
  "examples": [
    {
      "description": "Basic sales data summary",
      "request": {
        "task": "summarize",
        "input": {
          "format": "statistics",
          "data": {
            "columns": ["revenue", "orders"],
            "statistics": {
              "revenue": {"mean": 50000, "trend": "increasing"}
            }
          }
        }
      }
    }
  ]
}
```

---

### Analysis Endpoints

#### `POST /analyze`

Execute a single analysis task (synchronous).

**Request Body:**
```json
{
  "task": "summarize",
  "input": {
    "format": "statistics",
    "context": {
      "name": "Monthly Sales Dashboard",
      "type": "line_chart",
      "description": "Revenue trends for Q4 2024"
    },
    "metadata": {
      "row_count": 90,
      "column_count": 4,
      "time_range": {
        "start": "2024-10-01",
        "end": "2024-12-31"
      },
      "columns": [
        {
          "name": "date",
          "type": "datetime",
          "semantic_type": "temporal"
        },
        {
          "name": "revenue",
          "type": "float",
          "semantic_type": "currency",
          "unit": "IDR"
        },
        {
          "name": "orders",
          "type": "integer",
          "semantic_type": "count"
        },
        {
          "name": "region",
          "type": "string",
          "semantic_type": "category"
        }
      ]
    },
    "statistics": {
      "revenue": {
        "type": "numeric",
        "count": 90,
        "min": 15000000,
        "max": 85000000,
        "mean": 45000000,
        "median": 42000000,
        "std_dev": 18000000,
        "q1": 30000000,
        "q3": 58000000,
        "trend": "increasing",
        "trend_strength": 0.72
      },
      "orders": {
        "type": "numeric",
        "count": 90,
        "min": 120,
        "max": 890,
        "mean": 450,
        "median": 420,
        "trend": "increasing",
        "trend_strength": 0.68
      },
      "region": {
        "type": "categorical",
        "unique_count": 5,
        "top_values": [
          {"value": "Jakarta", "count": 25, "percentage": 27.8},
          {"value": "Surabaya", "count": 20, "percentage": 22.2},
          {"value": "Bandung", "count": 18, "percentage": 20.0}
        ]
      }
    },
    "trends": [
      {
        "column": "revenue",
        "direction": "increasing",
        "change_percent": 23.5,
        "period": "quarter",
        "confidence": 0.89
      }
    ],
    "correlations": [
      {
        "columns": ["revenue", "orders"],
        "coefficient": 0.92,
        "relationship": "strong_positive"
      }
    ]
  },
  "options": {
    "language": "id",
    "detail_level": "detailed",
    "focus_areas": ["growth_opportunities", "regional_performance"]
  },
  "model": "llama3.3"
}
```

**Response 200:**
```json
{
  "id": "anlys_7f3d8a2b1c4e",
  "task": "summarize",
  "status": "completed",
  "result": {
    "summary": "## Ringkasan Performa Q4 2024\n\nDashboard penjualan bulanan menunjukkan **tren pertumbuhan yang kuat** dengan peningkatan revenue sebesar 23.5% selama kuartal ini.\n\n### Temuan Utama:\n\n1. **Revenue Performance**: Rata-rata revenue mencapai Rp 45 juta dengan median Rp 42 juta, menunjukkan distribusi yang sedikit right-skewed dengan beberapa hari penjualan sangat tinggi.\n\n2. **Korelasi Kuat**: Terdapat korelasi sangat kuat (0.92) antara revenue dan jumlah orders, mengindikasikan konsistensi average order value.\n\n3. **Distribusi Regional**: Jakarta memimpin dengan 27.8% dari total transaksi, diikuti Surabaya (22.2%) dan Bandung (20.0%).\n\n### Rekomendasi:\n- Fokus ekspansi di region dengan pertumbuhan tinggi\n- Investigasi faktor yang mendorong penjualan pada hari-hari peak (max Rp 85 juta)",
    "insights": [
      {
        "type": "trend",
        "title": "Strong Revenue Growth",
        "description": "23.5% quarter-over-quarter increase",
        "importance": "high"
      },
      {
        "type": "correlation",
        "title": "Revenue-Orders Alignment",
        "description": "Strong positive correlation indicates stable AOV",
        "importance": "medium"
      }
    ],
    "confidence": 0.87
  },
  "processing_time_ms": 3420,
  "model_used": "llama3.3",
  "tokens": {
    "input": 850,
    "output": 420
  },
  "created_at": "2025-01-21T10:30:00Z"
}
```

---

#### `POST /analyze/batch`

Submit multiple analyses as a batch job (asynchronous).

**Request Body:**
```json
{
  "analyses": [
    {
      "id": "viz_sales_001",
      "task": "summarize",
      "input": { ... },
      "options": { ... }
    },
    {
      "id": "viz_inventory_002",
      "task": "anomaly_detection",
      "input": { ... },
      "options": { ... }
    },
    {
      "id": "viz_forecast_003",
      "task": "trend_analysis",
      "input": { ... },
      "options": { ... }
    }
  ],
  "options": {
    "parallel": true,
    "max_concurrent": 3,
    "fail_fast": false
  },
  "webhook": {
    "url": "https://your-app.com/api/webhooks/analysis",
    "headers": {
      "Authorization": "Bearer webhook-secret"
    },
    "events": ["completed", "failed"]
  },
  "metadata": {
    "dashboard_id": "dash_123",
    "user_id": "user_456",
    "trigger": "scheduled"
  }
}
```

**Response 202:**
```json
{
  "job_id": "job_8a4f2c1d3b5e",
  "status": "queued",
  "total_analyses": 3,
  "created_at": "2025-01-21T10:30:00Z",
  "estimated_completion": "2025-01-21T10:31:30Z",
  "links": {
    "status": "/api/v1/jobs/job_8a4f2c1d3b5e",
    "cancel": "/api/v1/jobs/job_8a4f2c1d3b5e/cancel"
  }
}
```

---

#### `POST /analyze/pipeline`

Execute a multi-step analysis pipeline.

**Request Body:**
```json
{
  "input": {
    "format": "statistics",
    "data": { ... }
  },
  "steps": [
    {
      "id": "step_1",
      "task": "anomaly_detection",
      "options": {
        "sensitivity": "high"
      }
    },
    {
      "id": "step_2",
      "task": "trend_analysis",
      "depends_on": ["step_1"],
      "options": {
        "exclude_anomalies": true
      }
    },
    {
      "id": "step_3",
      "task": "summarize",
      "depends_on": ["step_1", "step_2"],
      "options": {
        "include_previous_results": true,
        "detail_level": "detailed"
      }
    },
    {
      "id": "step_4",
      "task": "recommendation",
      "depends_on": ["step_3"],
      "options": {
        "max_recommendations": 5
      }
    }
  ],
  "options": {
    "return_intermediate": true
  }
}
```

**Response 200:**
```json
{
  "pipeline_id": "pipe_9b5e3d2a1c4f",
  "status": "completed",
  "steps": [
    {
      "id": "step_1",
      "task": "anomaly_detection",
      "status": "completed",
      "result": {
        "anomalies_found": 3,
        "anomaly_indices": [12, 45, 78],
        "anomaly_details": [...]
      },
      "processing_time_ms": 2100
    },
    {
      "id": "step_2",
      "task": "trend_analysis",
      "status": "completed",
      "result": {
        "trend_direction": "increasing",
        "trend_strength": 0.75,
        "forecast": [...]
      },
      "processing_time_ms": 3200
    },
    {
      "id": "step_3",
      "task": "summarize",
      "status": "completed",
      "result": {
        "summary": "...",
        "insights": [...]
      },
      "processing_time_ms": 4100
    },
    {
      "id": "step_4",
      "task": "recommendation",
      "status": "completed",
      "result": {
        "recommendations": [
          {
            "title": "Investigate Q3 Anomalies",
            "description": "Three anomalous data points detected...",
            "priority": "high",
            "action_items": [...]
          }
        ]
      },
      "processing_time_ms": 5200
    }
  ],
  "total_processing_time_ms": 14600,
  "created_at": "2025-01-21T10:30:00Z",
  "completed_at": "2025-01-21T10:30:15Z"
}
```

---

### Job Management

#### `GET /jobs`

List all jobs with filtering and pagination.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `status` | string | all | Filter by status: `queued`, `processing`, `completed`, `failed`, `cancelled` |
| `limit` | integer | 20 | Results per page (max: 100) |
| `offset` | integer | 0 | Pagination offset |
| `sort` | string | `-created_at` | Sort field (prefix `-` for descending) |

**Response 200:**
```json
{
  "jobs": [
    {
      "job_id": "job_8a4f2c1d3b5e",
      "status": "completed",
      "type": "batch",
      "total_analyses": 3,
      "completed": 3,
      "failed": 0,
      "created_at": "2025-01-21T10:30:00Z",
      "completed_at": "2025-01-21T10:31:25Z"
    }
  ],
  "pagination": {
    "total": 45,
    "limit": 20,
    "offset": 0,
    "has_more": true
  }
}
```

#### `GET /jobs/{job_id}`

Get detailed job status and results.

**Response 200:**
```json
{
  "job_id": "job_8a4f2c1d3b5e",
  "status": "processing",
  "type": "batch",
  "progress": {
    "total": 3,
    "completed": 1,
    "failed": 0,
    "pending": 2,
    "percentage": 33.3
  },
  "results": [
    {
      "id": "viz_sales_001",
      "status": "completed",
      "result": { ... },
      "processing_time_ms": 3200,
      "completed_at": "2025-01-21T10:30:45Z"
    },
    {
      "id": "viz_inventory_002",
      "status": "processing",
      "started_at": "2025-01-21T10:30:46Z"
    },
    {
      "id": "viz_forecast_003",
      "status": "pending"
    }
  ],
  "metadata": {
    "dashboard_id": "dash_123",
    "user_id": "user_456"
  },
  "created_at": "2025-01-21T10:30:00Z",
  "started_at": "2025-01-21T10:30:02Z",
  "estimated_completion": "2025-01-21T10:31:30Z"
}
```

#### `POST /jobs/{job_id}/cancel`

Cancel a queued or processing job.

**Response 200:**
```json
{
  "job_id": "job_8a4f2c1d3b5e",
  "status": "cancelled",
  "cancelled_at": "2025-01-21T10:30:30Z",
  "completed_before_cancel": 1,
  "message": "Job cancelled successfully. 1 analysis was completed before cancellation."
}
```

#### `DELETE /jobs/{job_id}`

Delete a job and its results.

**Response 204:** No content

---

### Data Management

#### `POST /data/upload`

Upload data files for analysis.

**Request:** `multipart/form-data`

| Field | Type | Description |
|-------|------|-------------|
| `file` | file | Data file (CSV, JSON, Parquet, Excel) |
| `name` | string | Display name for the dataset |
| `description` | string | Optional description |
| `options` | json | Parsing options |

**Options Schema:**
```json
{
  "delimiter": ",",
  "encoding": "utf-8",
  "has_header": true,
  "date_columns": ["date", "created_at"],
  "date_format": "%Y-%m-%d"
}
```

**Response 201:**
```json
{
  "file_id": "file_3c2a1b4d5e6f",
  "name": "sales_q4_2024",
  "original_filename": "sales_data.csv",
  "format": "csv",
  "size_bytes": 245890,
  "row_count": 5420,
  "column_count": 12,
  "columns": [
    {
      "name": "date",
      "type": "datetime",
      "non_null_count": 5420,
      "sample_values": ["2024-10-01", "2024-10-02"]
    },
    {
      "name": "revenue",
      "type": "float",
      "non_null_count": 5418,
      "statistics": {
        "min": 10000,
        "max": 950000,
        "mean": 125000
      }
    }
  ],
  "preview": {
    "rows": [
      {"date": "2024-10-01", "revenue": 125000, ...},
      {"date": "2024-10-02", "revenue": 132000, ...}
    ]
  },
  "expires_at": "2025-01-22T10:30:00Z",
  "links": {
    "analyze": "/api/v1/analyze",
    "statistics": "/api/v1/data/file_3c2a1b4d5e6f/statistics",
    "delete": "/api/v1/data/file_3c2a1b4d5e6f"
  }
}
```

#### `GET /data/{file_id}`

Get uploaded file metadata.

#### `GET /data/{file_id}/statistics`

Generate statistics for uploaded data.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `columns` | string | Comma-separated column names (default: all) |
| `include_correlations` | boolean | Include correlation matrix |
| `include_distributions` | boolean | Include value distributions |

**Response 200:**
```json
{
  "file_id": "file_3c2a1b4d5e6f",
  "generated_at": "2025-01-21T10:35:00Z",
  "row_count": 5420,
  "statistics": {
    "revenue": {
      "type": "numeric",
      "count": 5418,
      "null_count": 2,
      "min": 10000,
      "max": 950000,
      "mean": 125000,
      "median": 98000,
      "std_dev": 85000,
      "q1": 65000,
      "q3": 165000,
      "skewness": 1.2,
      "kurtosis": 2.8
    }
  },
  "correlations": [
    {
      "columns": ["revenue", "units_sold"],
      "coefficient": 0.89
    }
  ],
  "distributions": {
    "category": {
      "Electronics": 1250,
      "Clothing": 980,
      "Food": 1890
    }
  }
}
```

#### `POST /data/query`

Execute a query against connected data sources.

**Request Body:**
```json
{
  "source": {
    "type": "postgresql",
    "connection_id": "conn_pg_main"
  },
  "query": {
    "type": "aggregate",
    "table": "sales",
    "columns": ["region", "product_category"],
    "aggregations": [
      {"column": "revenue", "function": "sum", "alias": "total_revenue"},
      {"column": "revenue", "function": "avg", "alias": "avg_revenue"},
      {"column": "id", "function": "count", "alias": "order_count"}
    ],
    "filters": [
      {"column": "date", "operator": ">=", "value": "2024-01-01"},
      {"column": "status", "operator": "=", "value": "completed"}
    ],
    "group_by": ["region", "product_category"],
    "order_by": [{"column": "total_revenue", "direction": "desc"}],
    "limit": 100
  },
  "options": {
    "timeout_seconds": 30,
    "generate_statistics": true
  }
}
```

**Response 200:**
```json
{
  "query_id": "qry_1a2b3c4d",
  "source": "postgresql:conn_pg_main",
  "row_count": 45,
  "execution_time_ms": 234,
  "columns": [
    {"name": "region", "type": "string"},
    {"name": "product_category", "type": "string"},
    {"name": "total_revenue", "type": "float"},
    {"name": "avg_revenue", "type": "float"},
    {"name": "order_count", "type": "integer"}
  ],
  "statistics": {
    "total_revenue": {
      "min": 50000,
      "max": 2500000,
      "mean": 450000
    }
  },
  "data": [
    {
      "region": "Jakarta",
      "product_category": "Electronics",
      "total_revenue": 2500000,
      "avg_revenue": 125000,
      "order_count": 20
    }
  ],
  "cached": false,
  "cache_key": "qry_hash_abc123"
}
```

#### `DELETE /data/{file_id}`

Delete uploaded file.

**Response 204:** No content

---

### Model Management

#### `GET /models`

List available Ollama models.

**Response 200:**
```json
{
  "models": [
    {
      "name": "llama3.3",
      "display_name": "Llama 3.3 70B",
      "size_gb": 40.2,
      "parameter_count": "70B",
      "quantization": "Q4_K_M",
      "capabilities": ["text_generation", "analysis", "summarization", "reasoning"],
      "languages": ["en", "id", "multi"],
      "context_length": 8192,
      "status": "ready",
      "is_default": true,
      "performance": {
        "avg_tokens_per_second": 25,
        "avg_latency_ms": 2500
      }
    },
    {
      "name": "llama3.2",
      "display_name": "Llama 3.2 8B",
      "size_gb": 4.7,
      "parameter_count": "8B",
      "quantization": "Q4_K_M",
      "capabilities": ["text_generation", "analysis", "summarization"],
      "languages": ["en", "id", "multi"],
      "context_length": 8192,
      "status": "ready",
      "is_default": false,
      "performance": {
        "avg_tokens_per_second": 85,
        "avg_latency_ms": 800
      }
    },
    {
      "name": "mistral",
      "display_name": "Mistral 7B",
      "size_gb": 4.1,
      "parameter_count": "7B",
      "capabilities": ["text_generation", "analysis"],
      "languages": ["en", "multi"],
      "context_length": 8192,
      "status": "ready",
      "is_default": false
    },
    {
      "name": "codellama",
      "display_name": "Code Llama 13B",
      "size_gb": 7.4,
      "parameter_count": "13B",
      "capabilities": ["code_generation", "code_analysis"],
      "languages": ["en"],
      "context_length": 16384,
      "status": "available",
      "is_default": false
    }
  ],
  "default_model": "llama3.3"
}
```

#### `GET /models/{model_name}`

Get detailed model information.

#### `POST /models/{model_name}/pull`

Download/update a model from Ollama registry.

**Response 202:**
```json
{
  "model": "llama3.3",
  "status": "downloading",
  "progress": {
    "total_bytes": 43200000000,
    "downloaded_bytes": 0,
    "percentage": 0
  },
  "links": {
    "status": "/api/v1/models/llama3.3/status"
  }
}
```

#### `GET /models/{model_name}/status`

Get model download/status progress.

#### `DELETE /models/{model_name}`

Remove a model from local storage.

---

### Connections (Data Sources)

#### `GET /connections`

List configured data source connections.

**Response 200:**
```json
{
  "connections": [
    {
      "id": "conn_pg_main",
      "name": "Main PostgreSQL",
      "type": "postgresql",
      "host": "db.example.com",
      "database": "analytics",
      "status": "connected",
      "last_used": "2025-01-21T09:00:00Z"
    },
    {
      "id": "conn_metabase",
      "name": "Metabase API",
      "type": "metabase",
      "host": "metabase.example.com",
      "status": "connected"
    }
  ]
}
```

#### `POST /connections`

Create a new data source connection.

**Request Body:**
```json
{
  "name": "Analytics Database",
  "type": "postgresql",
  "config": {
    "host": "db.example.com",
    "port": 5432,
    "database": "analytics",
    "username": "readonly_user",
    "password": "secret",
    "ssl_mode": "require"
  }
}
```

#### `POST /connections/{connection_id}/test`

Test a connection.

#### `DELETE /connections/{connection_id}`

Remove a connection.

---

## Data Models

### Input Formats

#### Statistics Format (Recommended)
Pre-aggregated statistics - most efficient and privacy-preserving.

```json
{
  "format": "statistics",
  "context": {
    "name": "Chart Title",
    "type": "visualization_type",
    "description": "Optional description"
  },
  "metadata": {
    "row_count": 1000,
    "column_count": 5,
    "time_range": {
      "start": "2024-01-01",
      "end": "2024-12-31"
    },
    "columns": [
      {
        "name": "column_name",
        "type": "float|integer|string|datetime|boolean",
        "semantic_type": "currency|percentage|count|category|temporal",
        "unit": "optional_unit"
      }
    ]
  },
  "statistics": {
    "numeric_column": {
      "type": "numeric",
      "count": 1000,
      "null_count": 5,
      "min": 0,
      "max": 100,
      "mean": 50,
      "median": 48,
      "std_dev": 15,
      "q1": 35,
      "q3": 65,
      "skewness": 0.2,
      "kurtosis": -0.5,
      "trend": "increasing|decreasing|stable",
      "trend_strength": 0.75
    },
    "categorical_column": {
      "type": "categorical",
      "count": 1000,
      "unique_count": 10,
      "null_count": 0,
      "top_values": [
        {"value": "Category A", "count": 350, "percentage": 35.0},
        {"value": "Category B", "count": 280, "percentage": 28.0}
      ],
      "distribution_entropy": 2.1
    },
    "temporal_column": {
      "type": "temporal",
      "count": 1000,
      "min": "2024-01-01T00:00:00Z",
      "max": "2024-12-31T23:59:59Z",
      "granularity": "daily|hourly|monthly",
      "gaps_detected": false
    }
  },
  "trends": [
    {
      "column": "revenue",
      "direction": "increasing",
      "change_percent": 15.5,
      "period": "month|quarter|year",
      "confidence": 0.92,
      "seasonality": {
        "detected": true,
        "period": "weekly",
        "strength": 0.6
      }
    }
  ],
  "correlations": [
    {
      "columns": ["revenue", "marketing_spend"],
      "coefficient": 0.78,
      "p_value": 0.001,
      "relationship": "strong_positive"
    }
  ]
}
```

#### File Reference Format
Reference previously uploaded files.

```json
{
  "format": "file_ref",
  "file_id": "file_3c2a1b4d5e6f",
  "columns": ["date", "revenue", "region"],
  "filters": [
    {"column": "date", "operator": ">=", "value": "2024-01-01"}
  ]
}
```

#### Query Format
Execute query against connected data source.

```json
{
  "format": "query",
  "connection_id": "conn_pg_main",
  "query": {
    "type": "aggregate",
    "table": "sales",
    "aggregations": [...],
    "group_by": [...],
    "filters": [...]
  }
}
```

### Response Format

All successful responses follow this structure:

```json
{
  "id": "unique_identifier",
  "status": "completed|processing|failed",
  "result": {
    // Task-specific result data
  },
  "processing_time_ms": 3420,
  "model_used": "llama3.3",
  "tokens": {
    "input": 850,
    "output": 420
  },
  "created_at": "2025-01-21T10:30:00Z",
  "completed_at": "2025-01-21T10:30:03Z"
}
```

---

## Error Handling

### Error Response Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable error message",
    "details": {
      "field": "input.statistics.revenue",
      "issue": "Missing required field 'mean'"
    },
    "request_id": "req_1a2b3c4d",
    "timestamp": "2025-01-21T10:30:00Z",
    "documentation_url": "https://docs.example.com/errors/VALIDATION_ERROR"
  }
}
```

### Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `VALIDATION_ERROR` | 400 | Invalid request body or parameters |
| `INVALID_TASK` | 400 | Unknown or unsupported task type |
| `INVALID_INPUT_FORMAT` | 400 | Unsupported input data format |
| `AUTHENTICATION_REQUIRED` | 401 | Missing or invalid API key |
| `PERMISSION_DENIED` | 403 | Insufficient permissions |
| `NOT_FOUND` | 404 | Resource not found |
| `FILE_NOT_FOUND` | 404 | Referenced file does not exist |
| `JOB_NOT_FOUND` | 404 | Job ID not found |
| `MODEL_NOT_AVAILABLE` | 404 | Requested model not loaded |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
| `FILE_TOO_LARGE` | 413 | Uploaded file exceeds size limit |
| `PROCESSING_ERROR` | 500 | Error during analysis |
| `MODEL_ERROR` | 500 | Ollama model error |
| `CONNECTION_ERROR` | 502 | Cannot connect to Ollama |
| `TIMEOUT` | 504 | Analysis timed out |

---

## Webhooks

### Webhook Payload

When a batch job or pipeline completes:

```json
{
  "event": "job.completed",
  "timestamp": "2025-01-21T10:31:30Z",
  "data": {
    "job_id": "job_8a4f2c1d3b5e",
    "status": "completed",
    "type": "batch",
    "summary": {
      "total": 3,
      "completed": 3,
      "failed": 0
    },
    "results": [
      {
        "id": "viz_sales_001",
        "status": "completed",
        "result": { ... }
      }
    ],
    "total_processing_time_ms": 12500,
    "metadata": {
      "dashboard_id": "dash_123",
      "user_id": "user_456"
    }
  }
}
```

### Webhook Events

| Event | Description |
|-------|-------------|
| `job.queued` | Job has been queued |
| `job.started` | Job processing started |
| `job.progress` | Job progress update (configurable interval) |
| `job.completed` | Job completed successfully |
| `job.failed` | Job failed with error |
| `job.cancelled` | Job was cancelled |

### Webhook Security

Include signature verification:

```http
X-Webhook-Signature: sha256=abc123...
X-Webhook-Timestamp: 1705832400
```

Verify with:
```python
import hmac
import hashlib

expected = hmac.new(
    webhook_secret.encode(),
    f"{timestamp}.{body}".encode(),
    hashlib.sha256
).hexdigest()

assert hmac.compare_digest(f"sha256={expected}", signature)
```

---

## Rate Limits

| Endpoint | Limit | Window |
|----------|-------|--------|
| `POST /analyze` | 60 requests | 1 minute |
| `POST /analyze/batch` | 10 requests | 1 minute |
| `POST /analyze/pipeline` | 20 requests | 1 minute |
| `POST /data/upload` | 30 requests | 1 minute |
| `GET /*` | 300 requests | 1 minute |

Rate limit headers:
```http
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1705832460
```

---

## Pagination

List endpoints support cursor-based pagination:

**Request:**
```
GET /jobs?limit=20&offset=40
```

**Response includes:**
```json
{
  "data": [...],
  "pagination": {
    "total": 150,
    "limit": 20,
    "offset": 40,
    "has_more": true,
    "next_offset": 60
  }
}
```

---

## SDK Examples

### Python

```python
from ai_analysis import Client

client = Client(
    base_url="http://localhost:8000/api/v1",
    api_key="your-api-key"
)

# Single analysis
result = client.analyze(
    task="summarize",
    input={
        "format": "statistics",
        "statistics": {
            "revenue": {"mean": 50000, "trend": "increasing"}
        }
    },
    options={"language": "id"}
)

print(result.summary)

# Batch analysis
job = client.analyze_batch([
    {"id": "viz1", "task": "summarize", "input": {...}},
    {"id": "viz2", "task": "anomaly_detection", "input": {...}}
])

# Poll for results
while job.status != "completed":
    job = client.get_job(job.job_id)
    time.sleep(1)

for result in job.results:
    print(f"{result.id}: {result.summary}")
```

### JavaScript/TypeScript

```typescript
import { AIAnalysisClient } from '@your-org/ai-analysis';

const client = new AIAnalysisClient({
  baseUrl: 'http://localhost:8000/api/v1',
  apiKey: 'your-api-key'
});

// Single analysis
const result = await client.analyze({
  task: 'summarize',
  input: {
    format: 'statistics',
    statistics: {
      revenue: { mean: 50000, trend: 'increasing' }
    }
  },
  options: { language: 'id' }
});

console.log(result.summary);

// With webhook
const job = await client.analyzeBatch({
  analyses: [...],
  webhook: {
    url: 'https://your-app.com/webhook',
    events: ['completed']
  }
});
```

---

## Changelog

### v2.0.0 (Current)
- Unified `/analyze` endpoint for all task types
- Pipeline support for multi-step analysis
- File upload and data query capabilities
- Enhanced statistics input format
- Webhook improvements with signature verification

### v1.0.0
- Initial release with summarization support
- Batch processing with Redis queue
- Basic webhook notifications
