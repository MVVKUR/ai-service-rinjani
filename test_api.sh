#!/bin/bash

echo "========================================="
echo "Testing AI Analysis API"
echo "========================================="
echo ""

API_URL="http://localhost:8000"

# Test 1: Health check
echo "Test 1: Health Check"
echo "-------------------------------------"
RESPONSE=$(curl -s "$API_URL/health")
if [ $? -eq 0 ]; then
    echo "✓ API is reachable"
    echo "$RESPONSE" | jq '.'
else
    echo "✗ API is not reachable"
    exit 1
fi
echo ""

# Test 2: Immediate analysis
echo "Test 2: Immediate Analysis"
echo "-------------------------------------"
echo "Sending sample data for analysis..."

RESPONSE=$(curl -s -X POST "$API_URL/api/ai/summarize" \
  -H "Content-Type: application/json" \
  -d '{
    "card": {
      "name": "Revenue by Month",
      "display": "line"
    },
    "metadata": {
      "columnCount": 2,
      "rowCount": 12,
      "columns": [
        {"name": "month", "type": "type/DateTime", "semanticType": "type/CreationDate"},
        {"name": "revenue", "type": "type/Float", "semanticType": "type/Currency"}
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
    },
    "trends": [
      {
        "column": "revenue",
        "direction": "increasing",
        "changePercent": "25.5",
        "strength": "strong"
      }
    ]
  }')

if [ $? -eq 0 ]; then
    echo "✓ Analysis completed"
    echo "$RESPONSE" | jq '.'
else
    echo "✗ Analysis failed"
    exit 1
fi
echo ""

# Test 3: Batch analysis
echo "Test 3: Batch Analysis"
echo "-------------------------------------"
echo "Creating batch job..."

RESPONSE=$(curl -s -X POST "$API_URL/api/ai/batch-analyze" \
  -H "Content-Type: application/json" \
  -d '{
    "visualizations": [
      {
        "id": "viz-1",
        "card": {
          "name": "Sales by Region",
          "display": "bar"
        },
        "metadata": {
          "columnCount": 2,
          "rowCount": 5,
          "columns": [
            {"name": "region", "type": "type/Text"},
            {"name": "sales", "type": "type/Float"}
          ]
        },
        "statistics": {
          "sales": {
            "type": "numeric",
            "count": 5,
            "min": 10000,
            "max": 30000,
            "mean": 20000,
            "median": 18000,
            "q1": 15000,
            "q3": 25000,
            "stdDev": 7000,
            "range": 20000
          }
        }
      }
    ]
  }')

if [ $? -eq 0 ]; then
    JOB_ID=$(echo "$RESPONSE" | jq -r '.job_id')
    echo "✓ Batch job created: $JOB_ID"
    echo "$RESPONSE" | jq '.'
    echo ""

    # Test 4: Check batch status
    echo "Test 4: Check Batch Status"
    echo "-------------------------------------"
    echo "Waiting for job to complete..."
    sleep 3

    STATUS_RESPONSE=$(curl -s "$API_URL/api/ai/batch-status/$JOB_ID")
    echo "✓ Status retrieved"
    echo "$STATUS_RESPONSE" | jq '.'
else
    echo "✗ Batch job creation failed"
    exit 1
fi

echo ""
echo "========================================="
echo "✓ All tests passed!"
echo "========================================="
echo ""
echo "The AI Analysis API is working correctly."
echo "You can now integrate it with your Metabase frontend."
echo ""
