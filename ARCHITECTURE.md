# AI Analysis Backend Architecture

## Overview

Hybrid backend supporting both immediate analysis (API) and batch processing (Webhook).

## Modes

### 1. Immediate Mode (API - Current Use Case)

**Endpoint:** `POST /api/ai/summarize`

**Flow:**
```
Frontend → POST /summarize → Ollama → Response → Frontend
```

**Use Cases:**
- Single visualization analysis
- Real-time user interactions
- Auto-updates when data changes (via useEffect)

**Response Time:** 2-10 seconds

**Example Request:**
```json
POST /api/ai/summarize
{
  "card": { "id": 123, "name": "Sales Chart" },
  "metadata": { "rowCount": 100, "columnCount": 3 },
  "statistics": { "Sales": { "mean": 25000, ... } },
  "prompt": "Analyze this data"
}
```

**Example Response:**
```json
{
  "summary": "The data shows a 15% increase in sales..."
}
```

---

### 2. Batch Processing Mode (Webhook - Future Use Case)

**Endpoint:** `POST /api/ai/batch-analyze`

**Flow:**
```
Frontend → POST /batch-analyze → Returns job_id
Backend (Celery) → Process N visualizations
Backend → Webhook to /webhook/batch-complete
Frontend polls OR receives webhook notification
```

**Use Cases:**
- Analyze entire dashboard (10+ visualizations)
- Scheduled daily analysis
- Pre-compute analysis for performance
- Admin bulk operations

**Response Time:** Minutes (async)

**Example Request:**
```json
POST /api/ai/batch-analyze
{
  "visualizations": [
    { "id": 1, "statistics": {...} },
    { "id": 2, "statistics": {...} },
    { "id": 3, "statistics": {...} }
  ],
  "webhook_url": "https://app.com/api/webhook/batch-complete",
  "priority": "normal"
}
```

**Immediate Response:**
```json
{
  "job_id": "abc-123-def",
  "status": "queued",
  "total_visualizations": 3,
  "status_url": "/api/ai/batch-status/abc-123-def"
}
```

**Webhook Notification (when complete):**
```json
POST https://app.com/api/webhook/batch-complete
{
  "job_id": "abc-123-def",
  "status": "completed",
  "results": [
    { "id": 1, "summary": "..." },
    { "id": 2, "summary": "..." },
    { "id": 3, "summary": "..." }
  ],
  "completed_at": "2025-11-21T15:30:00Z"
}
```

**Polling Alternative:**
```json
GET /api/ai/batch-status/abc-123-def
{
  "job_id": "abc-123-def",
  "status": "processing",
  "progress": 2,
  "total": 3,
  "results": [
    { "id": 1, "summary": "...", "completed": true },
    { "id": 2, "summary": "...", "completed": true },
    { "id": 3, "summary": null, "completed": false }
  ]
}
```

---

## Technology Stack

### Immediate Mode
- **Framework:** FastAPI
- **AI Model:** Ollama (llama3.2 or similar)
- **Deployment:** Docker container

### Batch Mode (Optional)
- **Task Queue:** Celery
- **Message Broker:** Redis
- **Database:** PostgreSQL (for job state)
- **Webhook:** HTTP POST to callback URL

---

## Auto-Update Behavior

### Current Implementation (No Webhook Needed)

The frontend **automatically updates** when data changes using React's `useEffect`:

```typescript
// When data changes → payload changes → useEffect triggers
useEffect(() => {
  const timeoutId = setTimeout(() => {
    fetch('/api/ai/summarize', { body: JSON.stringify(payload) })
      .then(response => setSummary(response.summary));
  }, 800); // Debounced

  return () => clearTimeout(timeoutId);
}, [payload]); // Runs when payload changes
```

**Triggers:**
- User changes filter → New query → New data → Auto-update
- User changes date range → New query → New data → Auto-update
- Dashboard refreshes → New data → Auto-update

**No webhook needed** because frontend initiates the update when it detects data change.

---

### When Webhook IS Needed

Webhook is needed when **backend knows about changes first**:

1. **Scheduled Updates:**
   ```
   Cron (2am) → Backend analyzes → Webhook → Frontend cache updated
   ```

2. **Admin Actions:**
   ```
   Admin → "Re-analyze all dashboards" → Backend batch job → Webhook on complete
   ```

3. **Data Pipeline:**
   ```
   ETL Job → Updates data → Triggers analysis → Webhook → Frontend notified
   ```

---

## Recommended Implementation Order

### Phase 1: Immediate Mode (MVP)
- ✅ Single endpoint: `POST /api/ai/summarize`
- ✅ Ollama integration
- ✅ Works with current frontend (no changes needed)
- ✅ Auto-updates via useEffect

**Effort:** 2-3 hours
**Complexity:** Low

### Phase 2: Batch Mode (Future)
- Add Celery + Redis
- Add job queue system
- Add webhook support OR polling endpoint
- Frontend: Add batch trigger UI

**Effort:** 1-2 days
**Complexity:** Medium-High

---

## Decision: Start with API, Add Webhook Later

**For Now:**
- Use **API** (immediate mode)
- Auto-updates work via React useEffect
- Simple, fast to implement
- Covers 90% of use cases

**Later (when needed):**
- Add **Webhook** for batch processing
- Admin can analyze entire dashboard at once
- Scheduled background analysis
- Pre-computed results

---

## Summary

| Feature | Immediate (API) | Batch (Webhook) |
|---------|----------------|-----------------|
| **Auto-updates when data changes** | ✅ Yes (useEffect) | N/A |
| **Single visualization** | ✅ Best choice | ❌ Overkill |
| **Multiple visualizations** | ❌ Slow (N requests) | ✅ Best choice |
| **Real-time** | ✅ Yes | ❌ No |
| **Background processing** | ❌ No | ✅ Yes |
| **Complexity** | Low | High |
| **Setup time** | 2-3 hours | 1-2 days |

**Recommendation:** Start with API, add Webhook when you need batch processing.
