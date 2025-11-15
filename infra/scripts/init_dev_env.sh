#!/bin/bash
# Initialize development environment for n8n AI Workflow Builder

set -e

echo "=================================================="
echo "n8n AI Workflow Builder - Development Setup"
echo "=================================================="
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "✓ .env file created"
    echo ""
    echo "IMPORTANT: Edit .env and fill in your configuration:"
    echo "  - LLM_API_KEY (required)"
    echo "  - N8N_BASE_URL (required)"
    echo "  - N8N_API_KEY (required)"
    echo "  - POSTGRES_PASSWORD (recommended to change)"
    echo ""
    read -p "Press Enter to continue after editing .env, or Ctrl+C to exit..."
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed"
    echo "Install from: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "Error: Docker Compose is not installed"
    echo "Install from: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "Starting services with Docker Compose..."
cd infra
docker compose up -d

echo ""
echo "Waiting for services to be healthy..."
sleep 10

# Check service health
echo ""
echo "Checking service status..."

# Check Postgres
if docker compose ps postgres | grep -q "Up"; then
    echo "✓ PostgreSQL is running"
else
    echo "✗ PostgreSQL is not running"
fi

# Check Qdrant
if docker compose ps qdrant | grep -q "Up"; then
    echo "✓ Qdrant is running"
else
    echo "✗ Qdrant is not running"
fi

# Check Backend
if docker compose ps backend | grep -q "Up"; then
    echo "✓ Backend is running"
else
    echo "✗ Backend is not running"
fi

# Check Frontend
if docker compose ps frontend | grep -q "Up"; then
    echo "✓ Frontend is running"
else
    echo "✗ Frontend is not running"
fi

echo ""
echo "=================================================="
echo "Services started successfully!"
echo "=================================================="
echo ""
echo "Access the application:"
echo "  Frontend:  http://localhost:3000"
echo "  Backend:   http://localhost:8000"
echo "  API Docs:  http://localhost:8000/docs"
echo "  Qdrant:    http://localhost:6333/dashboard"
echo ""
echo "Next steps:"
echo "  1. Ingest n8n documentation:"
echo "     docker compose exec backend python -m app.kb_ingest.ingest_n8n_docs"
echo ""
echo "  2. Open http://localhost:3000 in your browser"
echo ""
echo "  3. View logs:"
echo "     docker compose logs -f"
echo ""
echo "To stop all services:"
echo "  cd infra && docker compose down"
echo ""
