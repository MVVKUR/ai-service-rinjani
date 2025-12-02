#!/bin/bash

echo "Testing AI Analysis in Bahasa Indonesia..."
echo ""

curl -X POST http://localhost:8000/api/ai/summarize \
  -H "Content-Type: application/json" \
  -d '{
    "metadata": {
      "columnCount": 2,
      "rowCount": 12,
      "columns": [
        {"name": "month", "type": "type/DateTime"},
        {"name": "revenue", "type": "type/Float"}
      ]
    },
    "statistics": {
      "revenue": {
        "type": "numeric",
        "count": 12,
        "min": 15000,
        "max": 50000,
        "mean": 32500,
        "median": 31000,
        "q1": 25000,
        "q3": 40000,
        "stdDev": 9500,
        "range": 35000,
        "trend": "increasing"
      }
    }
  }' | jq -r '.summary'
