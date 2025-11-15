#!/bin/bash
# Initialize production environment for n8n AI Workflow Builder on Ubuntu server

set -e

echo "=================================================="
echo "n8n AI Workflow Builder - Production Setup"
echo "=================================================="
echo ""

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "Warning: Running as root. Consider using a non-root user with sudo."
fi

# Update system
echo "Updating system packages..."
sudo apt-get update

# Install Docker if not installed
if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
    echo "✓ Docker installed"
else
    echo "✓ Docker already installed"
fi

# Install Docker Compose if not installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "Installing Docker Compose..."
    sudo apt-get install -y docker-compose-plugin
    echo "✓ Docker Compose installed"
else
    echo "✓ Docker Compose already installed"
fi

# Install git if not installed
if ! command -v git &> /dev/null; then
    echo "Installing git..."
    sudo apt-get install -y git
    echo "✓ Git installed"
else
    echo "✓ Git already installed"
fi

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "Creating .env file..."
    cp .env.example .env

    echo ""
    echo "=================================================="
    echo "CONFIGURATION REQUIRED"
    echo "=================================================="
    echo ""
    echo "Please edit .env and configure the following:"
    echo ""
    echo "1. LLM Configuration:"
    echo "   - LLM_PROVIDER (openrouter, moonshot, or custom_openai)"
    echo "   - LLM_API_KEY (your API key)"
    echo "   - LLM_API_BASE (API endpoint URL)"
    echo ""
    echo "2. n8n Integration:"
    echo "   - N8N_BASE_URL (your n8n instance URL)"
    echo "   - N8N_API_KEY (n8n API key)"
    echo ""
    echo "3. Database:"
    echo "   - POSTGRES_PASSWORD (change from default!)"
    echo ""
    echo "4. Application:"
    echo "   - ENVIRONMENT=production"
    echo "   - DEBUG=false"
    echo ""
    echo "Edit the file now:"
    echo "  nano .env"
    echo ""
    read -p "Press Enter after editing .env to continue..."
fi

# Start services
echo ""
echo "Starting services..."
cd infra
sudo docker compose up -d

echo ""
echo "Waiting for services to start..."
sleep 15

# Ingest documentation
echo ""
echo "Ingesting n8n documentation into knowledge base..."
sudo docker compose exec -T backend python -m app.kb_ingest.ingest_n8n_docs || echo "Warning: Documentation ingestion failed. You can run it manually later."

echo ""
echo "=================================================="
echo "Production Setup Complete!"
echo "=================================================="
echo ""
echo "Services are running:"
echo "  Frontend:  http://$(hostname -I | awk '{print $1}'):3000"
echo "  Backend:   http://$(hostname -I | awk '{print $1}'):8000"
echo "  API Docs:  http://$(hostname -I | awk '{print $1}'):8000/docs"
echo ""
echo "To access from external network, configure your firewall:"
echo "  sudo ufw allow 3000/tcp"
echo "  sudo ufw allow 8000/tcp"
echo ""
echo "For HTTPS and custom domain, set up a reverse proxy (nginx/caddy)"
echo "See docs/SETUP_UBUNTU_SERVER.md for details"
echo ""
echo "View logs:"
echo "  cd infra && sudo docker compose logs -f"
echo ""
echo "Stop services:"
echo "  cd infra && sudo docker compose down"
echo ""
