# Ubuntu Server Setup Guide

This guide walks you through setting up the n8n AI Workflow Builder on an Ubuntu 22.04 LTS server.

## Prerequisites

- Ubuntu 22.04 LTS (or later)
- Minimum 8 GB RAM (16 GB recommended)
- Minimum 50 GB disk space
- Root or sudo access
- Internet connection

## Step 1: Server Preparation

### Update System

```bash
sudo apt-get update
sudo apt-get upgrade -y
```

### Install Basic Tools

```bash
sudo apt-get install -y \
    curl \
    wget \
    git \
    vim \
    htop \
    ufw
```

## Step 2: Install Docker

### Install Docker Engine

```bash
# Add Docker's official GPG key
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add your user to docker group (to run without sudo)
sudo usermod -aG docker $USER

# Log out and log back in for group changes to take effect
```

### Verify Docker Installation

```bash
docker --version
docker run hello-world
```

### Install Docker Compose

```bash
sudo apt-get install -y docker-compose-plugin

# Verify
docker compose version
```

## Step 3: Configure Firewall

```bash
# Enable UFW
sudo ufw enable

# Allow SSH (important!)
sudo ufw allow 22/tcp

# Allow application ports
sudo ufw allow 3000/tcp  # Frontend
sudo ufw allow 8000/tcp  # Backend API

# Check status
sudo ufw status
```

**Note**: If you'll use a reverse proxy (nginx/caddy), only allow ports 80 and 443.

## Step 4: Clone the Repository

```bash
# Clone the repo
git clone https://github.com/YOUR_ORG/N8N-Agent.git
cd N8N-Agent

# Make scripts executable (if not already)
chmod +x infra/scripts/*.sh
```

## Step 5: Configure Environment

### Create .env File

```bash
# Copy example
cp .env.example .env

# Edit with your favorite editor
nano .env
```

### Required Configuration

Edit `.env` and set the following:

#### 1. LLM Configuration

Choose one of the following options:

**Option A: OpenRouter (Easiest)**
```bash
LLM_PROVIDER=openrouter
LLM_API_BASE=https://openrouter.ai/api/v1
LLM_API_KEY=your_openrouter_api_key_here
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

Get API key from: https://openrouter.ai/

**Option B: Moonshot**
```bash
LLM_PROVIDER=moonshot
LLM_API_BASE=https://api.moonshot.cn/v1
LLM_API_KEY=your_moonshot_api_key_here
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

Get API key from: https://platform.moonshot.cn/

**Option C: Self-Hosted vLLM (Advanced)**
```bash
LLM_PROVIDER=custom_openai
LLM_API_BASE=https://your-cloudrun-url.run.app/v1
LLM_API_KEY=optional
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

See `SETUP_KIMI_K2_SERVERLESS.md` for setup instructions.

#### 2. n8n Integration

```bash
N8N_BASE_URL=http://your-n8n-instance.com
N8N_API_KEY=your_n8n_api_key_here
```

See `SETUP_N8N_INTEGRATION.md` for details.

#### 3. Database

```bash
POSTGRES_PASSWORD=choose_a_strong_password_here
```

**Important**: Change the default password!

#### 4. Application Settings

```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
```

## Step 6: Start Services

### Using the Init Script (Recommended)

```bash
./infra/scripts/init_prod_env.sh
```

This script will:
- Install Docker and Docker Compose (if not already installed)
- Create `.env` if it doesn't exist
- Start all services
- Ingest n8n documentation into the knowledge base

### Manual Start

```bash
cd infra
docker compose up -d

# Wait for services to start
sleep 15

# Ingest documentation
docker compose exec backend python -m app.kb_ingest.ingest_n8n_docs
```

## Step 7: Verify Installation

### Check Service Status

```bash
cd infra
docker compose ps
```

All services should show `Up` status.

### Test Endpoints

```bash
# Backend health
curl http://localhost:8000/api/v1/health/

# Frontend
curl http://localhost:3000/

# API documentation
open http://localhost:8000/docs
```

### Check Logs

```bash
# All services
docker compose logs

# Specific service
docker compose logs backend
docker compose logs frontend

# Follow logs
docker compose logs -f
```

## Step 8: Access from External Network

### Get Server IP

```bash
hostname -I | awk '{print $1}'
```

### Access URLs

- Frontend: `http://YOUR_SERVER_IP:3000`
- Backend: `http://YOUR_SERVER_IP:8000`
- API Docs: `http://YOUR_SERVER_IP:8000/docs`

### Update Firewall (if needed)

If you cannot access from external network:

```bash
sudo ufw allow 3000/tcp
sudo ufw allow 8000/tcp
sudo ufw reload
```

## Step 9: Set Up Reverse Proxy (Optional but Recommended)

### Why Use a Reverse Proxy?

- HTTPS/SSL support
- Custom domain names
- Better security
- Load balancing (future)

### Option A: Nginx

#### Install Nginx

```bash
sudo apt-get install -y nginx
```

#### Configure

```bash
sudo nano /etc/nginx/sites-available/n8n-workflow-builder
```

Add:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # Backend API
    location /api/ {
        proxy_pass http://localhost:8000/api/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### Enable and Start

```bash
sudo ln -s /etc/nginx/sites-available/n8n-workflow-builder /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

#### Add SSL with Let's Encrypt

```bash
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

### Option B: Caddy (Easier SSL)

#### Install Caddy

```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update
sudo apt install caddy
```

#### Configure

```bash
sudo nano /etc/caddy/Caddyfile
```

Add:

```
your-domain.com {
    reverse_proxy /api/* localhost:8000
    reverse_proxy localhost:3000
}
```

#### Restart Caddy

```bash
sudo systemctl reload caddy
```

Caddy automatically handles SSL certificates!

## Step 10: Monitoring and Maintenance

### View Logs

```bash
# All logs
cd infra && docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f frontend
```

### Restart Services

```bash
cd infra
docker compose restart
```

### Update Application

```bash
cd /path/to/N8N-Agent
git pull
cd infra
docker compose down
docker compose build
docker compose up -d
```

### Backup Database

```bash
# Backup
docker compose exec postgres pg_dump -U workflow_user n8n_workflow_builder > backup.sql

# Restore
docker compose exec -T postgres psql -U workflow_user n8n_workflow_builder < backup.sql
```

## Troubleshooting

### Services Won't Start

Check logs:
```bash
cd infra
docker compose logs
```

Common issues:
- Port already in use: Change ports in `.env`
- Missing `.env`: Copy from `.env.example`
- Docker not running: `sudo systemctl start docker`

### Cannot Access from External Network

1. Check firewall: `sudo ufw status`
2. Check if services are listening: `sudo netstat -tlnp | grep -E '3000|8000'`
3. Check cloud provider security groups (AWS, GCP, Azure)

### Out of Memory

Increase swap:
```bash
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### Disk Space Full

Clean up Docker:
```bash
docker system prune -a
```

## Performance Tuning

### For Production Use

1. **Increase PostgreSQL connections**: Edit `infra/docker-compose.yml`
   ```yaml
   postgres:
     command: postgres -c max_connections=200
   ```

2. **Add more backend workers**: Edit `backend/Dockerfile`
   ```dockerfile
   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
   ```

3. **Enable Redis caching** (future enhancement)

## Security Best Practices

1. **Change default passwords** in `.env`
2. **Use HTTPS** with reverse proxy
3. **Keep system updated**: `sudo apt-get update && sudo apt-get upgrade`
4. **Enable firewall**: `sudo ufw enable`
5. **Limit SSH access**: Change SSH port or use key-based auth only
6. **Regular backups**: Automate database backups

## Next Steps

1. Read `SETUP_N8N_INTEGRATION.md` to configure n8n
2. Read `CONFIGURATION.md` for advanced configuration
3. Read `WORKFLOW_PIPELINE.md` to understand how it works
4. Start generating workflows!

## Getting Help

- Check logs first: `docker compose logs`
- Review documentation in `docs/`
- Check GitHub issues
- Verify all environment variables are set correctly
