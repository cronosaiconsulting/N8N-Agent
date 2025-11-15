# Workflow Generation Pipeline

This document explains how the n8n AI Workflow Builder transforms natural language into functional workflows.

## Overview

The pipeline consists of 7 AI agents working in sequence, with 8nodes-inspired enhancements:

```
User Input → Agent G (Optimize) → Agent A (Parse) → Agent B (Select + Template) → Agent C (Plan) → [User Confirmation] → Agent D (Skeleton) → Agent E (Parameters) → Advanced Validation → [Agent F if needed] → n8n Staging → Activation
```

### Key Enhancements (8nodes-inspired)

1. **Agent G: Prompt Optimizer** - Refines vague prompts into detailed specifications
2. **Template Library** - Matches common patterns to pre-built workflows
3. **Advanced Validation** - Comprehensive checks with health scoring (0-100)
4. **Planning Mode** - Generate plan only (G→A→B→C) for user approval
5. **Health-Based Repair** - Agent F triggers on health < 70, not just errors

## Pipeline Stages

### Stage 0: Prompt Optimization (Agent G) - NEW

**Purpose**: Transform vague user prompts into detailed, actionable specifications

**Input**: Raw user prompt
```
"send email daily"
```

**Process**:
1. LLM analyzes prompt for missing details
2. Makes reasonable assumptions based on common patterns
3. Adds context and clarifications
4. Provides confidence score

**Output**: Optimization result
```json
{
  "optimized_prompt": "Create a workflow that triggers every day at 9 AM UTC, fetches new items from a data source (to be specified), and sends a summary email to a recipient using an email service. Include error handling for email failures.",
  "clarifications": [
    "Assumed 9 AM UTC as default time (user should specify)",
    "Assumed email service needs to be configured",
    "Assumed summary format is needed"
  ],
  "confidence": 0.6,
  "key_requirements": ["daily schedule", "data fetching", "email sending"],
  "suggested_recipe_type": "email_automation"
}
```

**Agent Location**: `backend/app/agents/agent_g_prompt_optimizer.py`

**Key Features**:
- Identifies missing details (trigger timing, services, data formats)
- Makes reasonable assumptions based on best practices
- Documents all assumptions as clarifications
- Provides confidence score (0.0-1.0)
- Suggests appropriate recipe type

**Downstream Impact**:
- Optimized prompt is used by all subsequent agents
- Higher quality inputs → better workflow generation
- Reduces ambiguity-related failures

### Stage 1: Intent Parsing (Agent A)

**Purpose**: Convert natural language to structured data

**Input**: Optimized prompt from Agent G (or raw prompt if Agent G skipped)
```
"Send me a Slack message every day at 9 AM with my unread Gmail count"
```

**Process**:
1. LLM analyzes the prompt
2. Identifies key components
3. Outputs structured JSON

**Output**: ParsedIntent
```json
{
  "triggers": ["schedule"],
  "actions": ["get emails", "count", "send message"],
  "conditions": [],
  "services": [
    {"name": "gmail", "operations": ["getAll"]},
    {"name": "slack", "operations": ["sendMessage"]}
  ],
  "schedule": "daily at 9 AM",
  "data_transformations": ["count emails"],
  "notes": "Daily automation for email monitoring"
}
```

**Agent Location**: `backend/app/agents/agent_a_intent_parser.py`

**Key Features**:
- Pydantic output parser for structured data
- Handles vague descriptions
- Extracts timing and conditions

### Stage 2: Node Selection with Template Matching (Agent B) - ENHANCED

**Purpose**: Choose appropriate n8n nodes based on intent, with template matching for common patterns

**Input**: ParsedIntent from Agent A

**Process**:
1. **Try template matching first** (NEW)
   - Compare intent against template library
   - Calculate match score based on triggers (30%), actions (40%), services (30%)
   - If confidence ≥ 75%: Use template directly
   - If confidence ≥ 60%: Use template as reference
2. **LLM node selection** (with optional template context)
   - Query vector database for relevant n8n nodes
   - LLM selects appropriate node types
   - Defines connections between nodes

**Template Matching** (NEW):
- Built-in templates: Daily Email Digest, Slack Notification, Data Sync, Webhook to Email, RSS to Slack
- Custom templates loaded from `backend/app/templates/library/`
- Weighted scoring algorithm for match quality
- High-confidence matches save generation time

**RAG (Retrieval-Augmented Generation)**:
- Searches Qdrant for relevant node documentation
- Top-5 most relevant nodes retrieved
- Documentation included in LLM context

**Output**: Node selection result (NEW FORMAT)
```json
{
  "node_plan": {
    "nodes": [
      {
        "id": "trigger",
        "type": "n8n-nodes-base.scheduleTrigger",
        "role": "trigger",
        "operation": "schedule"
      },
      {
        "id": "gmail",
        "type": "n8n-nodes-base.gmail",
        "role": "action",
        "operation": "getAll"
      },
      {
        "id": "count",
        "type": "n8n-nodes-base.code",
        "role": "transform"
      },
      {
        "id": "slack",
        "type": "n8n-nodes-base.slack",
        "role": "action",
        "operation": "postMessage"
      }
    ],
    "edges": [
      {"from": "trigger", "to": "gmail"},
      {"from": "gmail", "to": "count"},
      {"from": "count", "to": "slack"}
    ]
  },
  "template_used": "Daily Email Digest",
  "template_confidence": 0.82,
  "customization_needed": ["schedule_time", "recipients", "data_source"]
}
```

**Agent Location**: `backend/app/agents/agent_b_node_selector.py`

**Key Features** (ENHANCED):
- **Template-first approach** for proven patterns (NEW)
- **Weighted match scoring** (triggers 30%, actions 40%, services 30%) (NEW)
- **5 built-in templates** for common use cases (NEW)
- RAG over n8n documentation
- Semantic search for node selection
- Considers node compatibility
- **Returns template metadata** for transparency (NEW)

### Stage 3: Human-Readable Planning (Agent C)

**Purpose**: Create user-friendly explanation

**Input**: NodePlan from Agent B

**Process**:
1. LLM converts technical plan to plain English
2. Creates step-by-step summary
3. Identifies potential issues

**Output**: HumanReadablePlan
```json
{
  "summary": "This workflow checks your Gmail inbox daily and sends you a Slack message with the unread email count. It runs every morning at 9 AM automatically.",
  "steps": [
    {
      "step_number": 1,
      "title": "Schedule Trigger",
      "description": "Runs every day at 9:00 AM",
      "node_type": "scheduleTrigger"
    },
    {
      "step_number": 2,
      "title": "Fetch Unread Emails",
      "description": "Gets all unread emails from your Gmail inbox",
      "node_type": "gmail"
    },
    {
      "step_number": 3,
      "title": "Count Emails",
      "description": "Counts the number of unread emails",
      "node_type": "code"
    },
    {
      "step_number": 4,
      "title": "Send Slack Message",
      "description": "Posts the count to your Slack workspace",
      "node_type": "slack"
    }
  ],
  "services_used": ["Gmail", "Slack"],
  "estimated_complexity": "simple",
  "warnings": [
    "Requires Gmail credentials configured in n8n",
    "Requires Slack credentials configured in n8n"
  ]
}
```

**Agent Location**: `backend/app/agents/agent_c_planner.py`

**Key Features**:
- Non-technical language
- Highlights required credentials
- Estimates complexity
- Warns about potential issues

### Stage 4: User Confirmation

**Purpose**: Allow human review before generation

**When**: If `ENABLE_USER_CONFIRMATION=true`

**User Actions**:
- **Confirm**: Continue to workflow generation
- **Cancel**: Stop pipeline
- **Provide Feedback**: (Future feature) Adjust plan

**Status**: `awaiting_confirmation`

**Frontend**: Shows plan summary and confirmation buttons

### Stage 5: Skeleton Generation (Agent D)

**Purpose**: Create minimal valid n8n workflow JSON

**Input**: NodePlan from Agent B

**Process**:
1. LLM generates n8n workflow structure
2. Creates nodes with IDs, types, names
3. Defines connections
4. Sets positions for visual layout

**Output**: WorkflowSkeleton
```json
{
  "name": "Daily Gmail Unread Count to Slack",
  "nodes": [
    {
      "id": "trigger",
      "name": "Schedule",
      "type": "n8n-nodes-base.scheduleTrigger",
      "typeVersion": 1,
      "position": [250, 300],
      "parameters": {
        "rule": {
          "interval": [
            {
              "field": "hours",
              "hoursInterval": 24
            }
          ]
        }
      }
    },
    {
      "id": "gmail",
      "name": "Gmail",
      "type": "n8n-nodes-base.gmail",
      "typeVersion": 2,
      "position": [450, 300],
      "parameters": {}
    },
    ...
  ],
  "connections": {
    "trigger": {
      "main": [[{"node": "gmail", "type": "main", "index": 0}]]
    },
    "gmail": {
      "main": [[{"node": "count", "type": "main", "index": 0}]]
    },
    ...
  }
}
```

**Agent Location**: `backend/app/agents/agent_d_skeleton.py`

**Key Features**:
- Valid n8n JSON structure
- Proper node positioning
- Basic required parameters
- Connection mapping

### Stage 6: Parameter Filling (Agent E)

**Purpose**: Fill in detailed node parameters

**Input**:
- WorkflowSkeleton from Agent D
- Original ParsedIntent from Agent A

**Process**:
For each node:
1. Retrieve node-specific documentation
2. LLM fills in detailed parameters
3. Uses template expressions for data flow
4. References credentials by name

**Output**: Fully parameterized workflow

Example node parameters:
```json
{
  "id": "gmail",
  "name": "Get Unread Emails",
  "type": "n8n-nodes-base.gmail",
  "parameters": {
    "resource": "message",
    "operation": "getAll",
    "returnAll": true,
    "filters": {
      "q": "is:unread"
    },
    "options": {}
  },
  "credentials": {
    "gmailOAuth2": {
      "id": "gmail_account",
      "name": "gmail_account"
    }
  }
}
```

**Agent Location**: `backend/app/agents/agent_e_parameter_filler.py`

**Key Features**:
- Node-specific parameter filling
- Template expressions for data references
- Credential name resolution
- Operation-specific configuration

### Stage 7: Advanced Validation - ENHANCED

**Purpose**: Comprehensive workflow quality assurance with health scoring

**Process**:
1. **Topology Validation** (NEW)
   - Check for cycles (infinite loops)
   - Verify all nodes are reachable from triggers
   - Detect dangling nodes (no inputs/outputs)
2. **Expression Validation** (NEW)
   - Validate n8n expression syntax (`{{ $json["field"] }}`)
   - Check for null-safety issues
   - Verify variable references
3. **Credential Detection** (NEW)
   - Identify required credentials by node type
   - Warn about missing authentication
4. **Best Practices Check** (NEW)
   - Error handling nodes present
   - Retry logic for API calls
   - Descriptive node names
5. **Basic Validation** (Existing)
   - Required fields exist
   - Node IDs unique
   - Connections valid
   - Parameter types correct

**Health Score Calculation** (NEW):
- Base score: 100
- Penalties: -20 per error, -5 per warning, -2 per suggestion
- Bonuses: +5 for error handling, +5 for retry logic, +3 for good docs
- Range: 0-100

**Output**:
```json
{
  "is_valid": true,
  "errors": [],
  "warnings": ["No error handling node detected"],
  "suggestions": ["Add retry logic for HTTP requests"],
  "health_score": 87,
  "required_credentials": ["gmail_oauth2", "slack_api"]
}
```

**Validator Location**: `backend/app/validation/advanced_validator.py`

**If Health Score ≥ 70**: Proceed to staging

**If Health Score < 70**: Go to Agent F for improvement

### Stage 8: QA/Repair (Agent F) - ENHANCED

**Purpose**: Improve workflow quality and fix validation issues

**Trigger**: Health score < 70 OR validation errors (ENHANCED - previously only on hard errors)

**Input**:
- Workflow JSON
- Advanced validation result with errors, warnings, suggestions, health score

**Process**:
1. **Validate and suggest** using advanced validator
2. LLM analyzes comprehensive validation report
3. Generates targeted improvements
4. Re-validates with health scoring
5. Repeat up to 3 times until health ≥ 70

**Max Attempts**: 3

**Repair Strategy** (ENHANCED):
- **Hard errors** (blocking): Fix immediately
- **Warnings** (quality issues): Improve if health < 70
- **Suggestions** (best practices): Apply if feasible
- **Health-based threshold**: Must reach ≥ 70 (previously just "valid")

**Common Fixes**:
- Add missing required fields
- Correct node ID references
- Fix parameter types
- Repair connection structure
- **Add error handling nodes** (NEW)
- **Improve expression syntax** (NEW)
- **Add retry logic** (NEW)
- **Fix topology issues** (cycles, dangling nodes) (NEW)

**Agent Location**: `backend/app/agents/agent_f_qa_repair.py`

**Key Features** (ENHANCED):
- **validate_and_suggest()** method with advanced validation (NEW)
- **Health-based repair decisions** (NEW)
- Error-specific repairs
- Multiple repair attempts
- Preserves valid parts of workflow
- **Proactive quality improvements** beyond just fixing errors (NEW)

### Stage 9: n8n Staging

**Purpose**: Create workflow in n8n (disabled)

**Process**:
1. Call n8n API: `POST /api/v1/workflows`
2. Set `active: false`
3. Store n8n workflow ID

**Why Disabled?**:
- Allow user to review in n8n UI
- Test before activation
- Make manual adjustments if needed

**Status**: `staged_in_n8n`

### Stage 10: Activation

**Purpose**: Make workflow active in n8n

**Trigger**: User clicks "Activate" button

**Process**:
1. Call n8n API: `PATCH /api/v1/workflows/{id}`
2. Set `active: true`

**Status**: `active_in_n8n`

**Workflow Starts**: Now running in n8n

## Data Flow Example

### Input
```
"Every Monday at 10 AM, fetch data from my CRM API and update a Google Sheet"
```

### Agent A Output
```json
{
  "triggers": ["schedule"],
  "actions": ["fetch data", "update sheet"],
  "services": [
    {"name": "http", "operations": ["request"]},
    {"name": "google_sheets", "operations": ["update"]}
  ],
  "schedule": "Monday 10 AM"
}
```

### Agent B Output
```json
{
  "nodes": [
    {"id": "1", "type": "scheduleTrigger", "role": "trigger"},
    {"id": "2", "type": "httpRequest", "role": "action"},
    {"id": "3", "type": "googleSheets", "role": "action"}
  ],
  "edges": [
    {"from": "1", "to": "2"},
    {"from": "2", "to": "3"}
  ]
}
```

### Agent C Output
```
"This workflow runs every Monday at 10 AM. It fetches data from your CRM API and updates a Google Sheet with the latest information."
```

### Agent D Output
```json
{
  "name": "Weekly CRM Sync",
  "nodes": [...],
  "connections": {...}
}
```

### Agent E Output
```json
{
  "nodes": [
    {
      "id": "2",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "method": "GET",
        "url": "https://api.crm.example.com/contacts",
        "authentication": "genericCredentialType",
        "genericAuthType": "httpHeaderAuth"
      },
      "credentials": {
        "httpHeaderAuth": {
          "name": "crm_api_auth"
        }
      }
    }
  ]
}
```

## Error Handling

### Pipeline Failures

**Agent Failure**: Pipeline stops, error returned to user

**Validation Failure**: Agent F attempts repair

**n8n API Failure**: Error shown to user

**Status**: `failed`

### Recovery

Users can:
1. View error message
2. Try different prompt
3. Manually edit in n8n UI

## Planning Mode (NEW)

**Purpose**: Generate only a plan without building the full workflow

**Endpoint**: `POST /api/v1/workflows/plan`

**Pipeline**: G → A → B → C (stops here)

**Use Cases**:
1. Get user approval before committing resources
2. Preview workflow structure without full generation
3. Iterate on requirements before building
4. Reduce wasted generation time for rejected workflows

**Process**:
1. Agent G: Optimize prompt
2. Agent A: Parse intent
3. Agent B: Select nodes with template matching
4. Agent C: Create human-readable plan
5. Return plan to user with status `awaiting_confirmation`

**User Actions After Planning**:
- **Review** optimized prompt, template used, and plan summary
- **Confirm**: Call `/api/v1/workflows/confirm` to continue D→E→F pipeline
- **Cancel**: Discard plan
- **Modify**: Submit new planning request with adjusted prompt

**Benefits**:
- Faster iteration on requirements
- Lower resource usage for exploratory requests
- Better user visibility into what will be built
- Template transparency before committing

**Response Includes**:
- Optimized prompt and confidence score
- Template used (if any) and match confidence
- Human-readable plan summary
- Required services and estimated complexity

## Performance

### Typical Timeline

| Stage | Duration (Enhanced) |
|-------|----------|
| Agent G | 2-3s (NEW) |
| Agent A | 2-3s |
| Agent B (with templates) | 2-4s (1-2s faster with high-confidence template) |
| Agent C | 2-3s |
| User Confirmation | Variable |
| Agent D | 4-6s |
| Agent E | 5-10s |
| Advanced Validation | 1-2s (more thorough) |
| Agent F (if needed) | 5-15s per attempt |
| n8n Staging | 1-2s |
| **Total (Full Pipeline)** | **19-35s** (excluding user confirmation) |
| **Total (Planning Mode)** | **8-13s** (G→A→B→C only) |

### Performance Improvements (8nodes-inspired)

1. **Template Matching**: 1-2s faster for common patterns (confidence ≥ 75%)
2. **Planning Mode**: 60-70% faster for exploratory requests
3. **Health Scoring**: Proactive quality → fewer repair iterations

### Optimization Tips

1. **Cache LLM responses** for similar prompts
2. **Batch KB queries** in Agent B
3. **Parallel execution** where possible
4. **Reduce max_tokens** for simpler workflows

## API Endpoints

### Planning Mode (NEW)

```bash
POST /api/v1/workflows/plan
```

Body:
```json
{
  "prompt": "Send daily email with Gmail unread count",
  "recipe_type": "inbox_automation"
}
```

Response:
```json
{
  "workflow_id": 123,
  "status": "awaiting_confirmation",
  "optimized_prompt": "Create a workflow that triggers daily at 9 AM UTC...",
  "prompt_confidence": 75,
  "template_used": "Daily Email Digest",
  "template_confidence": 82,
  "human_readable_plan": "This workflow checks Gmail daily at 9 AM and sends an email summary...",
  "health_score": null,
  "required_credentials": null,
  "created_at": "2025-11-15T10:30:00Z"
}
```

### Generate Workflow (Full Pipeline)

```bash
POST /api/v1/workflows/generate
```

Body:
```json
{
  "prompt": "Send daily email with Gmail unread count",
  "recipe_type": "inbox_automation"
}
```

Response:
```json
{
  "workflow_id": 123,
  "status": "intent_parsed",
  "awaiting_confirmation": true
}
```

### Confirm Workflow

```bash
POST /api/v1/workflows/confirm
```

Body:
```json
{
  "workflow_id": 123,
  "confirmed": true,
  "feedback": "Looks good!"
}
```

### Get Status (ENHANCED)

```bash
GET /api/v1/workflows/123
```

Response:
```json
{
  "workflow_id": 123,
  "status": "staged_in_n8n",
  "optimized_prompt": "Create a workflow that triggers daily at 9 AM UTC...",
  "prompt_confidence": 75,
  "template_used": "Daily Email Digest",
  "template_confidence": 82,
  "human_readable_plan": "This workflow checks Gmail daily...",
  "health_score": 87,
  "required_credentials": ["gmail_oauth2"],
  "final_workflow_json": {...},
  "n8n_workflow_id": "abc-123",
  "created_at": "2025-11-15T10:30:00Z",
  "updated_at": "2025-11-15T10:30:45Z"
}
```

### List Workflows (ENHANCED)

```bash
GET /api/v1/workflows?skip=0&limit=50
```

Returns array of workflow status responses with all enhanced metadata.

### Activate Workflow

```bash
POST /api/v1/workflows/123/activate
```

## Database Schema

### workflow_generations table (ENHANCED)

```sql
CREATE TABLE workflow_generations (
  id SERIAL PRIMARY KEY,
  user_prompt TEXT NOT NULL,
  recipe_type VARCHAR(100),
  status VARCHAR(50) NOT NULL,

  -- Agent outputs
  optimized_prompt TEXT,                    -- NEW: Agent G output
  prompt_confidence INTEGER,                -- NEW: 0-100 from Agent G
  parsed_intent JSONB,
  node_plan JSONB,
  template_used VARCHAR(255),               -- NEW: Template name if used
  template_confidence INTEGER,              -- NEW: 0-100 template match score
  human_readable_plan TEXT,
  workflow_skeleton JSONB,
  final_workflow_json JSONB,

  -- Validation
  validation_errors JSONB,
  health_score INTEGER,                     -- NEW: 0-100 from advanced validator
  required_credentials JSONB,               -- NEW: List of required credentials
  repair_attempts INTEGER DEFAULT 0,

  -- n8n integration
  n8n_workflow_id VARCHAR(100),
  n8n_workflow_name VARCHAR(255),
  is_active INTEGER DEFAULT 0,

  -- Metadata
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP,
  error_message TEXT
);
```

**New Fields** (8nodes-inspired):
- `optimized_prompt`: Agent G's improved version of user prompt
- `prompt_confidence`: How confident Agent G is in understanding (0-100)
- `template_used`: Name of template if pattern matching succeeded
- `template_confidence`: Template match score (0-100)
- `health_score`: Comprehensive workflow quality score (0-100)
- `required_credentials`: List of credential types needed for activation

## Extending the Pipeline

### Add New Agent

1. Create agent class in `backend/app/agents/`
2. Add to orchestration in `backend/app/routes/workflows.py`
3. Update status enum in models
4. Update frontend to show new status

### Custom Validation Rules

Edit `backend/app/validation/workflow_validator.py`:

```python
def validate(self, workflow):
    errors = []

    # Your custom validation
    if not self._has_error_handling(workflow):
        errors.append("Workflow should have error handling")

    return len(errors) == 0, errors
```

### Add Retry Logic

Modify `run_workflow_pipeline()` in `backend/app/routes/workflows.py`:

```python
from tenacity import retry, stop_after_attempt

@retry(stop=stop_after_attempt(3))
async def call_agent_with_retry(agent, input_data):
    return await agent.process(input_data)
```

## Best Practices

1. **Always review generated workflows** before activation
2. **Test with simple prompts** first
3. **Provide specific details** in prompts for better results
4. **Check n8n credentials** are configured before running
5. **Monitor workflow executions** in n8n after activation

## Troubleshooting

### "Intent parsing failed"

- Prompt too vague
- Unsupported service
- **Solution**: Be more specific in description

### "No suitable nodes found"

- Service not in knowledge base
- **Solution**: Run KB ingestion, or add custom nodes

### "Validation failed after 3 attempts"

- Complex workflow
- Unsupported n8n features
- **Solution**: Manually edit in n8n UI

### "n8n staging failed"

- Invalid API key
- n8n version incompatibility
- **Solution**: Check n8n connection, update n8n

## Future Enhancements

### Completed (8nodes-inspired upgrades)
1. ✅ **Template library**: Pre-built workflows for common patterns (5 built-in templates)
2. ✅ **Planning mode**: Preview before building (POST /api/v1/workflows/plan)
3. ✅ **Advanced validation**: Health scoring and comprehensive checks
4. ✅ **Prompt optimization**: Agent G refines vague prompts

### Planned
1. **Streaming responses**: Show agent progress in real-time
2. **Workflow editing**: "Add a Slack notification to step 3"
3. **Multi-LLM**: Use different models for different agents (Kimi K2 for complex, smaller for simple)
4. **Auto-testing**: Automatically test workflows before staging
5. **Learning**: Improve based on user corrections and feedback
6. **Template expansion**: Community-contributed templates
7. **Visual plan editor**: Drag-and-drop node arrangement before generation
8. **Workflow versioning**: Track changes and rollback support

## References

- [LangChain Agents](https://python.langchain.com/docs/modules/agents/)
- [n8n Workflow Structure](https://docs.n8n.io/workflows/)
- [RAG with LangChain](https://python.langchain.com/docs/use_cases/question_answering/)
- [Pydantic Output Parser](https://python.langchain.com/docs/modules/model_io/output_parsers/pydantic)
