# Configuration Guide

Complete reference for all configuration options in the n8n AI Workflow Builder.

## Environment Variables

All configuration is done via environment variables in the `.env` file.

## LLM Configuration

### LLM_PROVIDER

**Description**: Which LLM provider to use for Kimi K2 Thinking

**Options**:
- `openrouter` - OpenRouter API (recommended for quick start)
- `moonshot` - Moonshot official API
- `custom_openai` - Custom OpenAI-compatible endpoint (for self-hosted vLLM)

**Default**: `openrouter`

**Example**:
```bash
LLM_PROVIDER=openrouter
```

### LLM_API_BASE

**Description**: Base URL for the LLM API

**Format**: Full URL with protocol (http:// or https://)

**Examples**:
```bash
# OpenRouter
LLM_API_BASE=https://openrouter.ai/api/v1

# Moonshot
LLM_API_BASE=https://api.moonshot.cn/v1

# Self-hosted vLLM on Cloud Run
LLM_API_BASE=https://kimi-k2-vllm-abc123.run.app/v1

# Local vLLM
LLM_API_BASE=http://localhost:8080/v1
```

### LLM_API_KEY

**Description**: API key for authentication

**Required**: Yes (except for some self-hosted setups)

**Example**:
```bash
LLM_API_KEY=sk-or-v1-abc123def456...
```

**Security**: Never commit this to git!

### LLM_MODEL_NAME

**Description**: Model identifier to use

**Default**: `moonshotai/kimi-k2-thinking`

**Example**:
```bash
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

## n8n Integration

### N8N_BASE_URL

**Description**: URL of your n8n instance

**Format**: Full URL with protocol

**Examples**:
```bash
# n8n Cloud
N8N_BASE_URL=https://myworkspace.app.n8n.cloud

# Self-hosted
N8N_BASE_URL=http://localhost:5678

# Remote server
N8N_BASE_URL=https://n8n.yourdomain.com
```

### N8N_API_KEY

**Description**: n8n API key for authentication

**Required**: Yes

**How to get**: See `SETUP_N8N_INTEGRATION.md`

**Example**:
```bash
N8N_API_KEY=n8n_api_key_abc123def456
```

## Database Configuration

### PostgreSQL

#### POSTGRES_HOST

**Description**: PostgreSQL server hostname

**Default**: `postgres` (Docker Compose service name)

**Examples**:
```bash
# Docker Compose
POSTGRES_HOST=postgres

# External database
POSTGRES_HOST=postgres.example.com

# Cloud database
POSTGRES_HOST=my-db.us-east-1.rds.amazonaws.com
```

#### POSTGRES_PORT

**Description**: PostgreSQL port

**Default**: `5432`

**Example**:
```bash
POSTGRES_PORT=5432
```

#### POSTGRES_DB

**Description**: Database name

**Default**: `n8n_workflow_builder`

**Example**:
```bash
POSTGRES_DB=n8n_workflow_builder
```

#### POSTGRES_USER

**Description**: Database username

**Default**: `workflow_user`

**Example**:
```bash
POSTGRES_USER=workflow_user
```

#### POSTGRES_PASSWORD

**Description**: Database password

**Required**: Yes

**Security**: Change from default!

**Example**:
```bash
POSTGRES_PASSWORD=SuperSecurePassword123!
```

#### DATABASE_URL (Alternative)

**Description**: Full PostgreSQL connection string

**Format**: `postgresql://user:password@host:port/database`

**Example**:
```bash
DATABASE_URL=postgresql://workflow_user:password@postgres:5432/n8n_workflow_builder
```

**Note**: If set, this overrides individual POSTGRES_* variables.

## Vector Database (Qdrant)

### QDRANT_HOST

**Description**: Qdrant server hostname

**Default**: `qdrant` (Docker Compose service name)

**Examples**:
```bash
# Docker Compose
QDRANT_HOST=qdrant

# External Qdrant
QDRANT_HOST=qdrant.example.com

# Qdrant Cloud
QDRANT_HOST=xyz-abc.aws.cloud.qdrant.io
```

### QDRANT_PORT

**Description**: Qdrant HTTP port

**Default**: `6333`

**Example**:
```bash
QDRANT_PORT=6333
```

### QDRANT_URL (Alternative)

**Description**: Full Qdrant URL

**Format**: `http://host:port` or `https://host:port`

**Example**:
```bash
QDRANT_URL=http://qdrant:6333
```

**Note**: If set, overrides QDRANT_HOST and QDRANT_PORT.

### QDRANT_COLLECTION_NAME

**Description**: Collection name for n8n documentation

**Default**: `n8n_docs`

**Example**:
```bash
QDRANT_COLLECTION_NAME=n8n_docs
```

### QDRANT_API_KEY (Optional)

**Description**: API key for Qdrant Cloud

**Required**: Only for Qdrant Cloud

**Example**:
```bash
QDRANT_API_KEY=your_qdrant_cloud_api_key
```

## Application Settings

### BACKEND_HOST

**Description**: Host for backend server to bind to

**Default**: `0.0.0.0` (all interfaces)

**Example**:
```bash
BACKEND_HOST=0.0.0.0
```

### BACKEND_PORT

**Description**: Port for backend server

**Default**: `8000`

**Example**:
```bash
BACKEND_PORT=8000
```

### NEXT_PUBLIC_API_URL

**Description**: Backend API URL for frontend

**Format**: Full URL accessible from user's browser

**Examples**:
```bash
# Local development
NEXT_PUBLIC_API_URL=http://localhost:8000

# Production with domain
NEXT_PUBLIC_API_URL=https://api.yourdomain.com

# Production with IP
NEXT_PUBLIC_API_URL=http://203.0.113.10:8000
```

**Note**: Must be accessible from user's browser, not just server!

### FRONTEND_PORT

**Description**: Port for frontend server

**Default**: `3000`

**Example**:
```bash
FRONTEND_PORT=3000
```

### ENABLE_USER_CONFIRMATION

**Description**: Wait for user confirmation after Agent C (planner)

**Options**: `true` or `false`

**Default**: `true`

**Example**:
```bash
# Require confirmation
ENABLE_USER_CONFIRMATION=true

# Fully automatic
ENABLE_USER_CONFIRMATION=false
```

**Recommendation**: Keep `true` for production to review before generation.

### ENVIRONMENT

**Description**: Environment mode

**Options**: `development` or `production`

**Default**: `development`

**Example**:
```bash
ENVIRONMENT=production
```

**Effects**:
- Logging verbosity
- Error detail in responses
- Debug mode

### DEBUG

**Description**: Enable debug mode

**Options**: `true` or `false`

**Default**: `false`

**Example**:
```bash
DEBUG=false
```

**Recommendation**: Set to `false` in production.

### LOG_LEVEL

**Description**: Logging level

**Options**: `DEBUG`, `INFO`, `WARNING`, `ERROR`

**Default**: `INFO`

**Example**:
```bash
LOG_LEVEL=INFO
```

## Optional Integrations

### SENTRY_DSN (Optional)

**Description**: Sentry error tracking DSN

**Required**: No

**Example**:
```bash
SENTRY_DSN=https://abc123@o123456.ingest.sentry.io/7654321
```

**Setup**: Create account at https://sentry.io/

## Configuration Examples

### Minimal Development Setup

```bash
# LLM (using OpenRouter)
LLM_PROVIDER=openrouter
LLM_API_BASE=https://openrouter.ai/api/v1
LLM_API_KEY=your_key_here
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking

# n8n (local)
N8N_BASE_URL=http://localhost:5678
N8N_API_KEY=your_n8n_key

# Database (defaults are fine)
POSTGRES_PASSWORD=devpassword123

# Application
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
```

### Production Setup with Managed Services

```bash
# LLM (OpenRouter)
LLM_PROVIDER=openrouter
LLM_API_BASE=https://openrouter.ai/api/v1
LLM_API_KEY=sk-or-v1-prod-key
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking

# n8n (Cloud)
N8N_BASE_URL=https://mycompany.app.n8n.cloud
N8N_API_KEY=n8n_prod_key

# Database (defaults with strong password)
POSTGRES_PASSWORD=StrongProductionPassword123!@#

# Qdrant (defaults)
QDRANT_HOST=qdrant

# Application
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
ENABLE_USER_CONFIRMATION=true
```

### Production with Self-Hosted Kimi K2

```bash
# LLM (self-hosted on Cloud Run)
LLM_PROVIDER=custom_openai
LLM_API_BASE=https://kimi-k2-vllm-xyz.run.app/v1
LLM_API_KEY=optional
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking

# n8n (self-hosted)
N8N_BASE_URL=https://n8n.yourdomain.com
N8N_API_KEY=your_n8n_key

# External PostgreSQL (AWS RDS)
DATABASE_URL=postgresql://user:pass@my-db.us-east-1.rds.amazonaws.com:5432/n8n_workflows

# Qdrant Cloud
QDRANT_URL=https://xyz.aws.cloud.qdrant.io
QDRANT_API_KEY=your_qdrant_key
QDRANT_COLLECTION_NAME=n8n_docs

# Application
NEXT_PUBLIC_API_URL=https://workflows.yourdomain.com/api
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING
ENABLE_USER_CONFIRMATION=true

# Monitoring
SENTRY_DSN=https://key@sentry.io/project
```

## Validation

### Check Configuration

```bash
# Backend API
curl http://localhost:8000/api/v1/health/

# Database
curl http://localhost:8000/api/v1/health/db

# n8n
curl http://localhost:8000/api/v1/health/n8n

# Qdrant
curl http://localhost:8000/api/v1/health/kb
```

### Common Issues

#### "LLM API key not set"

Set `LLM_API_KEY` in `.env`

#### "Cannot connect to n8n"

Check:
- `N8N_BASE_URL` is correct
- n8n is running
- API is enabled in n8n

#### "Database connection failed"

Check:
- PostgreSQL is running
- Password is correct
- Database exists

#### "Qdrant collection not found"

Run:
```bash
docker compose exec backend python -m app.kb_ingest.ingest_n8n_docs
```

## Advanced Configuration

### Custom LLM Parameters

To adjust LLM behavior, modify agent code:

```python
# backend/app/agents/agent_a_intent_parser.py
llm = self.llm_client.get_chat_model(
    temperature=0.2,  # Lower = more deterministic
    max_tokens=2048,  # Response length
)
```

### Database Connection Pooling

```python
# backend/app/utils/database.py
engine = create_engine(
    settings.db_url,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)
```

### Qdrant Vector Size

If using different embeddings:

```python
# backend/app/services/kb_client.py
kb_client.ensure_collection_exists(vector_size=1536)  # Adjust size
```

## Security Recommendations

1. **Never commit `.env`** to git
2. **Use strong passwords** for PostgreSQL
3. **Rotate API keys** regularly
4. **Use HTTPS** in production
5. **Limit network access** with firewalls
6. **Enable authentication** on all services
7. **Monitor usage** and set billing alerts

## Environment-Specific Configuration

### Development

- `DEBUG=true`
- `LOG_LEVEL=DEBUG`
- `ENABLE_USER_CONFIRMATION=true` (to review AI output)
- Use localhost URLs

### Staging

- `DEBUG=false`
- `LOG_LEVEL=INFO`
- Use separate n8n instance
- Test with production-like data

### Production

- `DEBUG=false`
- `LOG_LEVEL=WARNING`
- `ENABLE_USER_CONFIRMATION=true`
- Strong passwords
- HTTPS everywhere
- Monitoring enabled

## Updating Configuration

After changing `.env`:

```bash
# Restart services
cd infra
docker compose down
docker compose up -d

# Or restart specific service
docker compose restart backend
```

## Troubleshooting

### Configuration not applied

1. Check file is named `.env` (not `.env.example`)
2. Check file is in project root
3. Restart Docker Compose
4. Check for syntax errors in `.env`

### Environment variables not loading

- Remove quotes around values (usually not needed)
- Check for extra spaces
- Ensure no BOM in file (use UTF-8 without BOM)

## Further Reading

- [12-Factor App: Config](https://12factor.net/config)
- [Docker Compose Environment Variables](https://docs.docker.com/compose/environment-variables/)
- [FastAPI Settings Management](https://fastapi.tiangolo.com/advanced/settings/)
