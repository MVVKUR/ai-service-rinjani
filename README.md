# AI Analysis Service

AI-powered analysis service for Metabase visualizations using Ollama. Processes aggregated statistics to generate insights without exposing raw data.

## Features

- **Immediate Analysis**: Synchronous API for single visualization analysis (2-10s response)
- **Batch Processing**: Asynchronous processing of multiple visualizations
- **Webhook Support**: Optional webhook notifications when batch jobs complete
- **Polling Endpoint**: Alternative to webhooks for checking job status
- **Secure**: Only processes aggregated statistics, never raw data
- **Local AI**: Uses Ollama for privacy-preserving local inference

## Architecture

```
┌─────────────────┐
│   Metabase      │
│   Frontend      │
└────────┬────────┘
         │
         │ POST /api/ai/summarize (immediate)
         │ POST /api/ai/batch-analyze (async)
         ▼
┌─────────────────┐      ┌─────────────────┐
│   FastAPI       │─────▶│     Ollama      │
│   Backend       │      │   (llama3.2)    │
└────────┬────────┘      └─────────────────┘
         │
         │ Job Queue
         ▼
┌─────────────────┐
│     Redis       │
│  (Job Storage)  │
└─────────────────┘
```

## Prerequisites

- Docker and Docker Compose
- OR: Python 3.11+, Redis, Ollama

## Quick Start (Docker)

### 1. Clone and Configure

```bash
cd python-backend

# Copy environment template
cp .env.example .env

# Edit configuration if needed
nano .env
```

### 2. Start Services

```bash
# Start all services (API, Redis, Ollama)
docker-compose up -d

# View logs
docker-compose logs -f api
```

### 3. Pull Ollama Model

```bash
# Enter Ollama container
docker exec -it ai-analysis-ollama bash

# Pull model (inside container)
ollama pull llama3.2

# Exit container
exit
```

### 4. Test the API

```bash
# Health check
curl http://localhost:8000/health

# Test immediate analysis
curl -X POST http://localhost:8000/api/ai/summarize \
  -H "Content-Type: application/json" \
  -d '{
    "metadata": {
      "columnCount": 2,
      "rowCount": 100,
      "columns": [
        {"name": "date", "type": "type/DateTime"},
        {"name": "revenue", "type": "type/Float"}
      ]
    },
    "statistics": {
      "revenue": {
        "type": "numeric",
        "count": 100,
        "min": 1000,
        "max": 5000,
        "mean": 3000,
        "median": 2900,
        "q1": 2000,
        "q3": 4000,
        "stdDev": 800,
        "range": 4000,
        "trend": "increasing"
      }
    }
  }'
```

## Manual Setup (Without Docker)

### 1. Install Dependencies

```bash
# Install Redis
# macOS: brew install redis
# Ubuntu: sudo apt-get install redis-server

# Install Ollama
# Visit: https://ollama.ai/download

# Install Python dependencies
pip install -r requirements.txt
```

### 2. Start Services

```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Ollama
ollama serve

# Terminal 3: Pull model
ollama pull llama3.2

# Terminal 4: Start API
python -m app.main
```

## API Endpoints

### Immediate Analysis

**POST** `/api/ai/summarize`

Synchronous analysis of a single visualization. Returns summary immediately.

**Request:**
```json
{
  "card": {
    "id": 123,
    "name": "Revenue by Month",
    "display": "line",
    "description": "Monthly revenue trends"
  },
  "metadata": {
    "columnCount": 2,
    "rowCount": 12,
    "columns": [...]
  },
  "statistics": {
    "revenue": {
      "type": "numeric",
      "count": 12,
      "min": 10000,
      "max": 50000,
      "mean": 30000,
      ...
    }
  },
  "trends": [
    {
      "column": "revenue",
      "direction": "increasing",
      "changePercent": "25.5",
      "strength": "strong"
    }
  ],
  "prompt": "Focus on seasonal patterns"
}
```

**Response:**
```json
{
  "summary": "The revenue data shows a strong upward trend...",
  "processingTime": 3.2
}
```

### Batch Analysis

**POST** `/api/ai/batch-analyze`

Asynchronous analysis of multiple visualizations. Returns job_id immediately.

**Request:**
```json
{
  "visualizations": [
    {
      "id": "viz-1",
      "card": {...},
      "metadata": {...},
      "statistics": {...}
    },
    {
      "id": "viz-2",
      "card": {...},
      "metadata": {...},
      "statistics": {...}
    }
  ],
  "webhook_url": "https://your-app.com/webhook",
  "priority": "normal",
  "metadata": {
    "dashboardId": 456,
    "userId": 789
  }
}
```

**Response:**
```json
{
  "job_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "status": "queued",
  "total_visualizations": 2,
  "status_url": "/api/ai/batch-status/f47ac10b-...",
  "webhook_url": "https://your-app.com/webhook"
}
```

### Check Batch Status

**GET** `/api/ai/batch-status/{job_id}`

Poll for batch job status and results.

**Response:**
```json
{
  "job_id": "f47ac10b-...",
  "status": "processing",
  "progress": 1,
  "total": 2,
  "results": [
    {
      "id": "viz-1",
      "summary": "Analysis results...",
      "completed": true,
      "completedAt": "2025-01-21T10:30:00Z"
    },
    {
      "id": "viz-2",
      "summary": null,
      "completed": false
    }
  ],
  "created_at": "2025-01-21T10:25:00Z",
  "started_at": "2025-01-21T10:25:02Z"
}
```

### Cancel Batch Job

**POST** `/api/ai/batch-cancel/{job_id}`

Cancel a running batch job.

**Response:**
```json
{
  "job_id": "f47ac10b-...",
  "status": "cancelled",
  "message": "Job cancelled successfully"
}
```

## Webhook Payload

When a batch job completes, the service sends a POST request to the webhook_url:

```json
{
  "job_id": "f47ac10b-...",
  "status": "completed",
  "total_visualizations": 2,
  "successful": 2,
  "failed": 0,
  "results": [
    {
      "id": "viz-1",
      "summary": "...",
      "completed": true,
      "completedAt": "2025-01-21T10:30:00Z"
    },
    {
      "id": "viz-2",
      "summary": "...",
      "completed": true,
      "completedAt": "2025-01-21T10:30:15Z"
    }
  ],
  "completed_at": "2025-01-21T10:30:15Z",
  "metadata": {
    "dashboardId": 456,
    "userId": 789
  }
}
```

## Configuration

Edit `.env` file:

```bash
# Ollama
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.2

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# CORS (allow Metabase frontend)
CORS_ORIGINS=http://localhost:3000,http://localhost:3001

# Webhook
WEBHOOK_TIMEOUT=30
WEBHOOK_RETRY_ATTEMPTS=3
```

## Security

This service is designed for security and privacy:

- **No Raw Data**: Only processes aggregated statistics (min, max, mean, etc.)
- **No PII Exposure**: Individual rows and values are never sent to the API
- **Local AI**: Uses Ollama for local inference, no data sent to external services
- **Stateless**: Does not persist visualization data beyond job completion (24h TTL)

## Development

```bash
# Install dev dependencies
pip install -r requirements.txt

# Run with auto-reload
uvicorn app.main:app --reload --port 8000

# Run tests (TODO)
pytest

# Format code
black app/
```

## Monitoring

```bash
# Check API health
curl http://localhost:8000/health

# Check Ollama status
curl http://localhost:11434/api/tags

# Check Redis
redis-cli ping

# View logs
docker-compose logs -f api
```

## Troubleshooting

### Ollama Connection Error

```bash
# Check Ollama is running
curl http://localhost:11434/api/tags

# Restart Ollama container
docker-compose restart ollama

# Pull model again
docker exec -it ai-analysis-ollama ollama pull llama3.2
```

### Redis Connection Error

```bash
# Check Redis is running
redis-cli ping

# Restart Redis
docker-compose restart redis
```

### Slow Analysis

- Default model is `llama3.2` (3B parameters, fast)
- For better quality, use larger models: `llama3.1:8b` or `llama3.1:70b`
- Edit `.env`: `OLLAMA_MODEL=llama3.1:8b`
- Pull new model: `docker exec -it ai-analysis-ollama ollama pull llama3.1:8b`

## Production Deployment

For production use:

1. **Remove Debug Mode**: Set `DEBUG=False` in `.env`
2. **Use Production CORS**: Update `CORS_ORIGINS` with your production domain
3. **Add Authentication**: Implement API key or JWT authentication
4. **Use HTTPS**: Deploy behind nginx/traefik with SSL
5. **Scale with Celery**: For high throughput, add Celery workers
6. **Monitor Performance**: Add logging, metrics, and alerting
7. **Database**: Use PostgreSQL for persistent job storage (optional)

## License

MIT
