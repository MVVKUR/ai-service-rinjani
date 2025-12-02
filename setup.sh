#!/bin/bash

set -e

echo "========================================="
echo "AI Analysis Service Setup"
echo "========================================="
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "⚠️  Please edit .env file if you need to change default settings"
    echo ""
else
    echo "✓ .env file already exists"
fi

echo "Starting services with Docker Compose..."
docker-compose up -d

echo ""
echo "Waiting for services to be ready..."
sleep 5

# Wait for Ollama to be ready
echo "Waiting for Ollama to start..."
until curl -s http://localhost:11434/api/tags > /dev/null 2>&1; do
    sleep 2
done
echo "✓ Ollama is ready"

# Pull Ollama model
echo ""
echo "Pulling llama3.3 model (this may take a few minutes)..."
docker exec -it ai-analysis-ollama ollama pull llama3.3
echo "✓ Model downloaded"

# Wait for API to be ready
echo ""
echo "Waiting for API to start..."
until curl -s http://localhost:8000/health > /dev/null 2>&1; do
    sleep 2
done
echo "✓ API is ready"

echo ""
echo "========================================="
echo "✓ Setup Complete!"
echo "========================================="
echo ""
echo "Services running:"
echo "  - API:    http://localhost:8000"
echo "  - Ollama: http://localhost:11434"
echo "  - Redis:  localhost:6379"
echo ""
echo "Next steps:"
echo "  1. Test the API: curl http://localhost:8000/health"
echo "  2. View logs: docker-compose logs -f api"
echo "  3. Read documentation: cat README.md"
echo ""
echo "To stop services: docker-compose down"
echo ""
