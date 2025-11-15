# Workflow Generation Pipeline

This document explains how the n8n AI Workflow Builder transforms natural language into functional workflows.

## Overview

The pipeline consists of 6 AI agents working in sequence:

```
User Input → Agent A → Agent B → Agent C → [User Confirmation] → Agent D → Agent E → Validation → [Agent F if needed] → n8n Staging → Activation
```

## Pipeline Stages

### Stage 1: Intent Parsing (Agent A)

**Purpose**: Convert natural language to structured data

**Input**: Raw user prompt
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

### Stage 2: Node Selection (Agent B)

**Purpose**: Choose appropriate n8n nodes based on intent

**Input**: ParsedIntent from Agent A

**Process**:
1. Query vector database for relevant n8n nodes
2. LLM selects appropriate node types
3. Defines connections between nodes

**RAG (Retrieval-Augmented Generation)**:
- Searches Qdrant for relevant node documentation
- Top-5 most relevant nodes retrieved
- Documentation included in LLM context

**Output**: NodePlan
```json
{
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
}
```

**Agent Location**: `backend/app/agents/agent_b_node_selector.py`

**Key Features**:
- RAG over n8n documentation
- Semantic search for node selection
- Considers node compatibility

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

### Stage 7: Validation

**Purpose**: Ensure workflow is valid n8n JSON

**Process**:
1. Check required fields exist
2. Validate node IDs are unique
3. Verify connections reference valid nodes
4. Check parameter types

**Validation Rules**:
- ✓ Workflow has a name
- ✓ At least one node exists
- ✓ All nodes have: id, name, type, position, parameters
- ✓ All connection references point to existing nodes
- ✓ No duplicate node IDs

**Validator Location**: `backend/app/validation/workflow_validator.py`

**If Validation Passes**: Proceed to staging

**If Validation Fails**: Go to Agent F

### Stage 8: QA/Repair (Agent F) - If Needed

**Purpose**: Fix validation errors

**Trigger**: Validation failures

**Input**:
- Failed workflow JSON
- List of validation errors

**Process**:
1. LLM analyzes errors
2. Generates corrections
3. Re-validates

**Max Attempts**: 3

**Common Fixes**:
- Add missing required fields
- Correct node ID references
- Fix parameter types
- Repair connection structure

**Agent Location**: `backend/app/agents/agent_f_qa_repair.py`

**Key Features**:
- Error-specific repairs
- Multiple repair attempts
- Preserves valid parts of workflow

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

## Performance

### Typical Timeline

| Stage | Duration |
|-------|----------|
| Agent A | 2-3s |
| Agent B | 3-5s |
| Agent C | 2-3s |
| User Confirmation | Variable |
| Agent D | 4-6s |
| Agent E | 5-10s |
| Validation | <1s |
| n8n Staging | 1-2s |
| **Total** | **17-30s** (excluding user confirmation) |

### Optimization Tips

1. **Cache LLM responses** for similar prompts
2. **Batch KB queries** in Agent B
3. **Parallel execution** where possible
4. **Reduce max_tokens** for simpler workflows

## API Endpoints

### Generate Workflow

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
  "confirmed": true
}
```

### Get Status

```bash
GET /api/v1/workflows/123
```

Response:
```json
{
  "workflow_id": 123,
  "status": "staged_in_n8n",
  "human_readable_plan": "...",
  "final_workflow_json": {...},
  "n8n_workflow_id": "abc-123"
}
```

### Activate Workflow

```bash
POST /api/v1/workflows/123/activate
```

## Database Schema

### workflow_generations table

```sql
CREATE TABLE workflow_generations (
  id SERIAL PRIMARY KEY,
  user_prompt TEXT NOT NULL,
  recipe_type VARCHAR(100),
  status VARCHAR(50) NOT NULL,

  -- Agent outputs
  parsed_intent JSONB,
  node_plan JSONB,
  human_readable_plan TEXT,
  workflow_skeleton JSONB,
  final_workflow_json JSONB,

  -- Validation
  validation_errors JSONB,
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

1. **Streaming responses**: Show agent progress in real-time
2. **Workflow editing**: "Add a Slack notification to step 3"
3. **Template library**: Pre-built workflows for common patterns
4. **Multi-LLM**: Use different models for different agents
5. **Auto-testing**: Automatically test workflows before staging
6. **Learning**: Improve based on user corrections

## References

- [LangChain Agents](https://python.langchain.com/docs/modules/agents/)
- [n8n Workflow Structure](https://docs.n8n.io/workflows/)
- [RAG with LangChain](https://python.langchain.com/docs/use_cases/question_answering/)
- [Pydantic Output Parser](https://python.langchain.com/docs/modules/model_io/output_parsers/pydantic)
