# n8n AI Workflow Builder

> Transform natural language descriptions into fully functional n8n workflows using AI agents powered by Kimi K2 Thinking and LangChain.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Next.js](https://img.shields.io/badge/next.js-14-black)](https://nextjs.org/)

## What is this?

The n8n AI Workflow Builder is an intelligent system that generates complete, functional n8n workflows from simple natural language descriptions. Just describe what you want to automate, and the AI will:

1. ✅ Understand your requirements
2. ✅ Select appropriate n8n nodes
3. ✅ Generate a complete workflow
4. ✅ Validate and optimize the result
5. ✅ Deploy directly to your n8n instance

**Example**:
```
Input: "Send me a Slack message every day at 9 AM with my unread Gmail count"

Output: Fully functional n8n workflow with:
- Schedule trigger (daily at 9 AM)
- Gmail integration (fetch unread emails)
- Data transformation (count emails)
- Slack notification (send message)
```

## Features

### 🤖 Multi-Agent AI Pipeline

Six specialized LangChain agents working together:
- **Agent A**: Parses natural language into structured intent
- **Agent B**: Selects appropriate n8n nodes using RAG
- **Agent C**: Creates human-readable workflow plans
- **Agent D**: Generates workflow skeleton
- **Agent E**: Fills in detailed parameters
- **Agent F**: QA and repair (if needed)

### 🔌 Flexible LLM Deployment

Multiple options for running Kimi K2 Thinking:
- **OpenRouter**: Managed API (easiest, immediate access)
- **Moonshot**: Official Kimi platform
- **Self-Hosted**: vLLM on Google Cloud Run (open-source, serverless GPU)

### 🎯 n8n Integration

- Create workflows directly in your n8n instance
- Staging mode (review before activation)
- Automatic validation
- Credential management (references only, no secrets stored)

### 📚 RAG-Powered Node Selection

- Vector database (Qdrant) with n8n node documentation
- Semantic search for relevant nodes
- Context-aware parameter configuration

### 🖥️ User-Friendly Interface

- Next.js/React frontend
- Real-time status updates
- Workflow visualization
- Simple configuration

## Quick Start

### Prerequisites

- Ubuntu 22.04+ (or macOS/Windows with Docker)
- Docker and Docker Compose
- 8GB+ RAM (16GB recommended)
- API key for Kimi K2 (OpenRouter or Moonshot)
- n8n instance (cloud or self-hosted)

### Installation (5 minutes)

```bash
# Clone the repository
git clone https://github.com/YOUR_ORG/N8N-Agent.git
cd N8N-Agent

# Copy and configure environment
cp .env.example .env
nano .env  # Edit with your API keys and settings

# Start all services
./infra/scripts/init_dev_env.sh
```

### Configuration

Edit `.env` with your settings:

```bash
# LLM (choose one)
LLM_PROVIDER=openrouter
LLM_API_KEY=your_openrouter_api_key
LLM_API_BASE=https://openrouter.ai/api/v1

# n8n
N8N_BASE_URL=http://localhost:5678
N8N_API_KEY=your_n8n_api_key

# Database (change password!)
POSTGRES_PASSWORD=your_secure_password
```

See [CONFIGURATION.md](docs/CONFIGURATION.md) for all options.

### Access

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Usage

### Generate Your First Workflow

1. Open http://localhost:3000
2. Enter a natural language description:
   ```
   Every Monday at 10 AM, fetch data from my CRM API and update a Google Sheet
   ```
3. Click **Generate Workflow**
4. Review the plan
5. Confirm and wait for generation
6. Check your n8n instance - the workflow is ready!

### Example Prompts

**Daily Email Digest**:
```
Send me a daily email digest of my team's Slack messages at 5 PM
```

**Invoice Processing**:
```
When I receive an email with "invoice" in the subject, save the attachment to Google Drive and notify me on Slack
```

**Social Media Monitoring**:
```
Every hour, check Twitter for mentions of my brand and log them to a Google Sheet
```

**Data Sync**:
```
Sync new Airtable records to my PostgreSQL database every 30 minutes
```

## Architecture

```
┌─────────────────┐
│  Next.js UI     │
│  (Frontend)     │
└────────┬────────┘
         │ HTTP/REST
┌────────▼──────────────────────────────────────┐
│  FastAPI + LangChain (Backend)                │
│  ┌──────────────────────────────────────────┐ │
│  │ Agent A → B → C → D → E → [F if needed] │ │
│  └──────────────────────────────────────────┘ │
└─┬────────┬────────┬────────┬─────────────────┘
  │        │        │        │
┌─▼──┐  ┌─▼──┐  ┌──▼───┐  ┌─▼────────┐
│Kimi│  │n8n │  │Qdrant│  │PostgreSQL│
│ K2 │  │API │  │Vector│  │ Database │
└────┘  └────┘  └──────┘  └──────────┘
```

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed architecture.

## Documentation

### Setup Guides

- [Ubuntu Server Setup](docs/SETUP_UBUNTU_SERVER.md) - Deploy on Ubuntu server
- [Kimi K2 Setup](docs/SETUP_KIMI_K2_SERVERLESS.md) - Configure LLM (managed or self-hosted)
- [n8n Integration](docs/SETUP_N8N_INTEGRATION.md) - Connect to n8n
- [Configuration](docs/CONFIGURATION.md) - All environment variables explained

### Technical Documentation

- [Architecture](docs/ARCHITECTURE.md) - System design and components
- [Workflow Pipeline](docs/WORKFLOW_PIPELINE.md) - How agents work together

### Cloud Deployment

- [Cloud Run vLLM Setup](cloudrun-vllm/README.md) - Self-host Kimi K2 on GCP

## Technology Stack

### Backend
- **Python 3.11+**
- **FastAPI** - Modern web framework
- **LangChain** - AI agent orchestration
- **Kimi K2 Thinking** - Primary LLM (128K context)
- **SQLAlchemy** - ORM for PostgreSQL
- **Qdrant** - Vector database for RAG

### Frontend
- **Next.js 14** - React framework
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Axios** - API client

### Infrastructure
- **Docker & Docker Compose** - Containerization
- **PostgreSQL** - Relational database
- **Qdrant** - Vector database
- **vLLM** (optional) - LLM inference server

### Integrations
- **n8n** - Workflow automation platform
- **OpenRouter** / **Moonshot** - LLM APIs
- **Google Cloud Run** (optional) - Serverless GPU hosting

## Development

### Local Development

```bash
# Backend
cd backend
pip install -r requirements.txt
python -m app.main

# Frontend
cd frontend
npm install
npm run dev

# Full stack (recommended)
cd infra
docker compose up
```

### Running Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# Linting
cd backend && flake8 app
cd frontend && npm run lint
```

### Project Structure

```
.
├── backend/          # FastAPI backend
│   ├── app/
│   │   ├── agents/   # 6 LangChain agents
│   │   ├── routes/   # API endpoints
│   │   ├── services/ # LLM, n8n, KB clients
│   │   ├── models/   # Database models
│   │   └── schemas/  # Pydantic schemas
│   └── tests/
├── frontend/         # Next.js frontend
│   └── src/
│       ├── pages/    # Next.js pages
│       ├── components/ # React components
│       └── lib/      # API client
├── cloudrun-vllm/   # vLLM deployment
├── infra/           # Docker Compose
│   ├── docker-compose.yml
│   └── scripts/     # Init scripts
├── docs/            # Documentation
└── .github/         # CI/CD workflows
```

## Deployment

### Production Deployment

See [SETUP_UBUNTU_SERVER.md](docs/SETUP_UBUNTU_SERVER.md) for full production setup.

**Quick production deployment**:

```bash
# On your Ubuntu server
git clone https://github.com/YOUR_ORG/N8N-Agent.git
cd N8N-Agent
./infra/scripts/init_prod_env.sh
```

### Docker Images

Pre-built images available on GitHub Container Registry:

```bash
# Pull images
docker pull ghcr.io/YOUR_ORG/n8n-workflow-builder-backend:latest
docker pull ghcr.io/YOUR_ORG/n8n-workflow-builder-frontend:latest
docker pull ghcr.io/YOUR_ORG/kimi-k2-vllm:latest
```

### Scaling

- **Horizontal**: Deploy multiple backend instances behind load balancer
- **Database**: Use managed PostgreSQL (AWS RDS, GCP Cloud SQL)
- **Vector DB**: Use Qdrant Cloud
- **LLM**: Self-host on Cloud Run for cost optimization at scale

## Configuration Examples

### Minimal (Local Development)

```bash
LLM_PROVIDER=openrouter
LLM_API_KEY=your_key
N8N_BASE_URL=http://localhost:5678
N8N_API_KEY=your_key
POSTGRES_PASSWORD=dev123
```

### Production (Managed Services)

```bash
LLM_PROVIDER=openrouter
LLM_API_KEY=prod_key
N8N_BASE_URL=https://mycompany.app.n8n.cloud
N8N_API_KEY=prod_key
POSTGRES_PASSWORD=strong_password
ENVIRONMENT=production
DEBUG=false
```

### Production (Self-Hosted LLM)

```bash
LLM_PROVIDER=custom_openai
LLM_API_BASE=https://kimi-xyz.run.app/v1
N8N_BASE_URL=https://n8n.yourdomain.com
DATABASE_URL=postgresql://user:pass@rds.amazonaws.com/db
QDRANT_URL=https://xyz.cloud.qdrant.io
ENVIRONMENT=production
```

## Troubleshooting

### Common Issues

**Services won't start**
```bash
# Check logs
cd infra && docker compose logs

# Restart
docker compose restart
```

**LLM API errors**
- Verify API key is correct
- Check account has credits
- Test with curl: `curl https://openrouter.ai/api/v1/models`

**n8n connection failed**
- Verify n8n is running
- Check API key is valid
- Test: `curl -H "X-N8N-API-KEY: your_key" http://n8n-url/api/v1/workflows`

**Frontend can't connect to backend**
- Check `NEXT_PUBLIC_API_URL` in `.env`
- Verify backend is running on port 8000
- Check CORS settings

### Getting Help

1. Check the [documentation](docs/)
2. Review [GitHub Issues](https://github.com/YOUR_ORG/N8N-Agent/issues)
3. Enable debug logging: `DEBUG=true LOG_LEVEL=DEBUG`

## Roadmap

- [ ] Multi-user support with authentication
- [ ] Workflow templates library
- [ ] Natural language workflow editing
- [ ] Auto-testing of generated workflows
- [ ] Support for more LLMs (GPT-4, Claude, etc.)
- [ ] Workflow versioning and history
- [ ] Cost tracking and analytics
- [ ] Browser extension for quick workflow creation

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Security

- Never commit `.env` or API keys
- Use strong passwords for databases
- Enable HTTPS in production
- Rotate API keys regularly
- Review generated workflows before activation

Report security vulnerabilities to: security@yourcompany.com

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Credits

Built with:
- [n8n](https://n8n.io/) - Workflow automation platform
- [LangChain](https://python.langchain.com/) - AI agent framework
- [Kimi K2](https://platform.moonshot.cn/) - Large language model
- [vLLM](https://github.com/vllm-project/vllm) - LLM inference engine
- [FastAPI](https://fastapi.tiangolo.com/) - Web framework
- [Next.js](https://nextjs.org/) - React framework
- [Qdrant](https://qdrant.tech/) - Vector database

## Support

- Documentation: [docs/](docs/)
- Issues: [GitHub Issues](https://github.com/YOUR_ORG/N8N-Agent/issues)
- Discussions: [GitHub Discussions](https://github.com/YOUR_ORG/N8N-Agent/discussions)

## Acknowledgments

Special thanks to:
- Moonshot AI for Kimi K2 Thinking
- n8n team for the amazing automation platform
- LangChain community
- All contributors

---

**Made with ❤️ for automation enthusiasts**

[Documentation](docs/) | [Issues](https://github.com/YOUR_ORG/N8N-Agent/issues) | [Discussions](https://github.com/YOUR_ORG/N8N-Agent/discussions)
