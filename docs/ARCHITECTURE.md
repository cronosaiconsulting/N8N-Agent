# Architecture Documentation

## System Overview

The n8n AI Workflow Builder is a sophisticated system that translates natural language descriptions into functional n8n workflows using AI agents powered by Kimi K2 Thinking.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Interface                           │
│                    (Next.js Frontend)                            │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP/REST
┌────────────────────────────▼────────────────────────────────────┐
│                    Orchestration Layer                           │
│                    (FastAPI Backend)                             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ Agent A: Intent Parser                                    │  │
│  │ Agent B: Node Selector                                    │  │
│  │ Agent C: Human-Readable Planner                           │  │
│  │ Agent D: Workflow Skeleton Generator                      │  │
│  │ Agent E: Parameter Filler                                 │  │
│  │ Agent F: QA/Repair Agent                                  │  │
│  └──────────────────────────────────────────────────────────┘  │
└────┬──────────┬──────────┬─────────────┬───────────────────────┘
     │          │          │             │
     │          │          │             │
┌────▼────┐ ┌──▼───┐ ┌────▼──────┐ ┌───▼──────────┐
│  Kimi   │ │ n8n  │ │ Qdrant    │ │ PostgreSQL   │
│  K2 LLM │ │ API  │ │ (Vector   │ │ (State &     │
│         │ │      │ │  DB)      │ │  Metadata)   │
└─────────┘ └──────┘ └───────────┘ └──────────────┘
```

## Components

### 1. Frontend (Next.js/React)

**Purpose**: User interface for workflow generation

**Key Features**:
- Natural language input form
- Real-time status updates
- Workflow plan visualization
- Activation controls

**Technology Stack**:
- Next.js 14
- React 18
- TypeScript
- Tailwind CSS
- Axios for API communication

**Location**: `frontend/`

### 2. Backend (FastAPI + LangChain)

**Purpose**: Core orchestration and AI agent execution

**Key Components**:

#### API Layer (`app/routes/`)
- REST endpoints for workflow generation
- Status polling endpoints
- Activation controls
- Health checks

#### Agent Layer (`app/agents/`)
Six specialized LangChain agents:

1. **Agent A - Intent Parser** (`agent_a_intent_parser.py`)
   - Input: Raw natural language
   - Output: Structured intent (triggers, actions, conditions, services)
   - Technology: LangChain LLMChain + Pydantic output parser

2. **Agent B - Node Selector** (`agent_b_node_selector.py`)
   - Input: Parsed intent
   - Output: Node plan (node types, connections)
   - Technology: LangChain RetrievalQA + RAG over n8n docs

3. **Agent C - Human-Readable Planner** (`agent_c_planner.py`)
   - Input: Node plan
   - Output: User-friendly workflow summary
   - Technology: LangChain LLMChain

4. **Agent D - Skeleton Generator** (`agent_d_skeleton.py`)
   - Input: Node plan
   - Output: Minimal valid n8n workflow JSON
   - Technology: LangChain LLMChain + strict JSON output

5. **Agent E - Parameter Filler** (`agent_e_parameter_filler.py`)
   - Input: Workflow skeleton + intent
   - Output: Fully parameterized workflow
   - Technology: LangChain LLMChain with node-specific context

6. **Agent F - QA/Repair Agent** (`agent_f_qa_repair.py`)
   - Input: Workflow + validation errors
   - Output: Corrected workflow
   - Technology: LangChain LLMChain with error context

#### Service Layer (`app/services/`)
- **LLM Client**: Unified interface for Kimi K2 (OpenRouter, Moonshot, or custom)
- **n8n Client**: REST API integration for workflow CRUD
- **KB Client**: Qdrant vector database for RAG

#### Data Layer (`app/models/`, `app/schemas/`)
- SQLAlchemy models for persistence
- Pydantic schemas for validation

**Location**: `backend/`

### 3. Kimi K2 Thinking (LLM)

**Purpose**: Primary AI model for workflow generation

**Deployment Options**:

#### Option 1: Managed API (Recommended for Quick Start)
- **OpenRouter**: `https://openrouter.ai/api/v1`
- **Moonshot**: `https://api.moonshot.cn/v1`
- **Pros**: No infrastructure, immediate availability
- **Cons**: Per-token pricing, external dependency

#### Option 2: Self-Hosted vLLM (Recommended for Production)
- **Platform**: Google Cloud Run with GPU
- **Framework**: vLLM for optimized inference
- **API**: OpenAI-compatible endpoints
- **Pros**: Cost control, scale-to-zero, data privacy
- **Cons**: Setup complexity, cold starts

**Location**: `cloudrun-vllm/`

### 4. Vector Database (Qdrant)

**Purpose**: RAG (Retrieval-Augmented Generation) for n8n documentation

**Data Stored**:
- n8n node documentation
- Example workflow patterns
- Node parameter schemas
- Best practices

**Usage Pattern**:
- Agents B and D query for relevant node docs
- Semantic search using embeddings
- Top-k retrieval for context

**Location**: Containerized in `infra/docker-compose.yml`

### 5. PostgreSQL Database

**Purpose**: State management and workflow metadata

**Data Stored**:
- Workflow generation records
- Agent outputs at each stage
- Validation errors
- n8n workflow IDs

**Schema**:
```sql
workflow_generations:
  - id (primary key)
  - user_prompt (text)
  - status (enum)
  - parsed_intent (jsonb)
  - node_plan (jsonb)
  - workflow_skeleton (jsonb)
  - final_workflow_json (jsonb)
  - n8n_workflow_id (varchar)
  - validation_errors (jsonb)
  - created_at, updated_at
```

**Location**: Containerized in `infra/docker-compose.yml`

### 6. n8n Integration

**Purpose**: Deploy generated workflows to n8n instance

**API Operations**:
- `POST /api/v1/workflows` - Create workflow (staging)
- `PATCH /api/v1/workflows/{id}` - Update workflow
- `PATCH /api/v1/workflows/{id}` - Activate/deactivate

**Workflow Lifecycle**:
1. Create disabled workflow (staging)
2. Validate with n8n API
3. User reviews and confirms
4. Activate workflow

**Credentials**: Managed in n8n UI, referenced by name

## Data Flow

### Workflow Generation Pipeline

```
1. User Input
   └─> "Send daily email with Gmail unread count"

2. Agent A: Intent Parsing
   └─> {
         triggers: ["schedule"],
         actions: ["get emails", "send email"],
         services: ["gmail"],
         schedule: "daily"
       }

3. Agent B: Node Selection
   └─> {
         nodes: [
           {id: "trigger", type: "scheduleTrigger"},
           {id: "gmail", type: "gmail.getAll"},
           {id: "count", type: "code"},
           {id: "email", type: "emailSend"}
         ],
         edges: [...]
       }

4. Agent C: Human Plan
   └─> "This workflow runs daily at 9 AM. It fetches your unread
        Gmail messages, counts them, and sends you an email with
        the total."

5. [User Confirmation] ✓

6. Agent D: Skeleton Generation
   └─> {
         name: "Daily Gmail Summary",
         nodes: [
           {id: "trigger", type: "n8n-nodes-base.scheduleTrigger", ...},
           ...
         ],
         connections: {...}
       }

7. Agent E: Parameter Filling
   └─> {nodes: [...fully parameterized nodes...]}

8. Validation
   └─> Check structure, connections, required fields

9. [If validation fails] Agent F: Repair
   └─> Fix errors and re-validate

10. Stage in n8n
    └─> Create disabled workflow via n8n API

11. User Activates
    └─> Workflow becomes active in n8n
```

## Scalability Considerations

### Current Design (Single Server)
- Docker Compose deployment
- Suitable for: Personal use, small teams, development
- Limitations: Single point of failure, vertical scaling only

### Production Scaling Options

#### Horizontal Scaling
- Deploy backend with load balancer (nginx, Caddy)
- Use external PostgreSQL (AWS RDS, GCP Cloud SQL)
- Use managed Qdrant Cloud
- Multiple backend instances behind LB

#### Async Processing
- Replace background tasks with Celery + Redis
- Queue workflow generation jobs
- Better reliability and retry logic

#### Caching
- Redis for LLM response caching
- Reduce duplicate API calls
- Faster response for similar prompts

## Security Considerations

### API Keys
- Never commit to repository
- Use environment variables
- Rotate regularly

### n8n Credentials
- Stored in n8n, not in this system
- Workflows reference by credential name
- User manages credentials in n8n UI

### Database
- Change default passwords
- Use strong passwords
- Enable SSL for production

### Network
- HTTPS for production (reverse proxy)
- Firewall rules to limit access
- Consider VPN for sensitive deployments

## Technology Choices

### Why FastAPI?
- Async support for background tasks
- Automatic OpenAPI documentation
- Type hints and validation
- High performance

### Why LangChain?
- Standardized agent abstractions
- Built-in RAG support
- Output parsers for structured data
- Extensive LLM integrations

### Why Qdrant?
- Open source
- Easy Docker deployment
- Good Python SDK
- Efficient vector search

### Why Kimi K2 Thinking?
- Strong reasoning capabilities
- Long context support (up to 128K tokens)
- Competitive pricing
- Available via managed APIs

## Monitoring and Observability

### Logs
- Structured logging with Python `logging`
- Log levels: DEBUG, INFO, WARNING, ERROR
- View: `docker compose logs -f`

### Health Checks
- `/api/v1/health/` - Application health
- `/api/v1/health/db` - Database connection
- `/api/v1/health/n8n` - n8n API connection
- `/api/v1/health/kb` - Qdrant connection

### Metrics (Future Enhancement)
- Prometheus for metrics collection
- Grafana for visualization
- Track: generation success rate, latency, LLM costs

## Future Enhancements

1. **Multi-LLM Support**: Allow switching between LLMs
2. **Workflow Templates**: Pre-built templates for common patterns
3. **User Accounts**: Multi-user support with auth
4. **Workflow Versioning**: Track changes over time
5. **Cost Tracking**: Monitor LLM API costs per workflow
6. **Auto-Testing**: Automatically test generated workflows
7. **Feedback Loop**: Learn from user corrections
8. **Natural Language Editing**: "Add Slack notification to this workflow"

## References

- [n8n Documentation](https://docs.n8n.io/)
- [LangChain Documentation](https://python.langchain.com/)
- [vLLM Documentation](https://docs.vllm.ai/)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
