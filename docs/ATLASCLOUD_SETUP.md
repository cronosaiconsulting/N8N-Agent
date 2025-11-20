# AtlasCloud + TOON Setup Guide

This guide explains how to configure the n8n AI Workflow Builder to use AtlasCloud's inference API with Kimi K2 Thinking model, including TOON (Token-Oriented Object Notation) for 30-60% token savings.

## What is AtlasCloud?

AtlasCloud provides high-performance inference API for LLMs, including Moonshot AI's Kimi K2 Thinking model. It offers:

- Competitive pricing
- Low latency
- Streaming support
- Flexible parameter control

## What is TOON?

**TOON (Token-Oriented Object Notation)** is a data serialization format specifically designed for LLM efficiency. It achieves 30-60% fewer tokens compared to standard JSON while maintaining perfect round-trip conversion.

### TOON Benefits

- **Token Savings**: 30-60% reduction vs JSON
- **Better Accuracy**: 74% vs JSON's 70% in benchmarks
- **Schema Clarity**: Explicit lengths [N] and field headers {fields}
- **Human Readable**: YAML-like indentation

### TOON Example

**JSON Format (72 chars)**:
```json
{
  "nodes": [
    {"id": 1, "name": "Trigger"},
    {"id": 2, "name": "Action"}
  ]
}
```

**TOON Format (42 chars - 42% savings)**:
```
nodes[2]{id,name}:
  1,Trigger
  2,Action
```

## Configuration

### Step 1: Get AtlasCloud API Key

1. Sign up at [https://atlascloud.ai](https://atlascloud.ai)
2. Navigate to API Keys section
3. Create a new API key
4. Copy the key (starts with `sk-`)

### Step 2: Configure Environment Variables

Add these to your `.env` file:

```bash
# LLM Provider Configuration
LLM_PROVIDER=atlascloud
LLM_API_BASE=https://api.atlascloud.ai/v1
LLM_API_KEY=sk-your-atlascloud-api-key-here
LLM_MODEL_NAME=moonshotai/Kimi-K2-Thinking

# TOON Format (optional but recommended for 30-60% token savings)
USE_TOON_FORMAT=true
```

### Step 3: Verify Configuration

Start the backend and check logs:

```bash
cd backend
python -m uvicorn app.main:app --reload
```

You should see:
```
Initializing LLM client with provider: atlascloud, TOON: True
```

## AtlasCloud API Parameters

The integration includes optimized parameters for Kimi K2 Thinking:

### Default Parameters

```python
{
    "model": "moonshotai/Kimi-K2-Thinking",
    "max_tokens": 32768,
    "temperature": 1.0,
    "top_p": 0.9,
    "top_k": 50,
    "repetition_penalty": 1.1,
    "stream": False  # Set to True for streaming
}
```

### Agent-Specific Optimization

The system automatically optimizes parameters for each agent:

| Agent | Temperature | Top-P | Top-K | Max Tokens | Purpose |
|-------|-------------|-------|-------|------------|---------|
| **Agent A** (Intent Parser) | 0.3 | 0.85 | 40 | 2048 | High precision for structured output |
| **Agent B** (Node Selector) | 0.5 | 0.9 | 50 | 4096 | Balanced creativity and precision |
| **Agent C** (Planner) | 0.7 | 0.92 | 55 | 3072 | Creative language for plans |
| **Agent D** (Skeleton) | 0.2 | 0.8 | 35 | 8192 | Maximum precision for valid JSON |
| **Agent E** (Parameters) | 0.4 | 0.87 | 45 | 16384 | Precise but flexible |
| **Agent F** (QA/Repair) | 0.5 | 0.88 | 48 | 8192 | Analytical with creativity |
| **Agent G** (Optimizer) | 0.6 | 0.91 | 52 | 2048 | Creative refinement |

These optimizations are automatically applied when using AtlasCloud provider.

## Parameter Tuning Guide

### Temperature

- **Lower (0.2-0.4)**: More deterministic, suitable for structured output (JSON, code)
- **Medium (0.5-0.7)**: Balanced creativity and consistency
- **Higher (0.8-1.0)**: More creative and diverse outputs

### Top-P (Nucleus Sampling)

- **Lower (0.7-0.85)**: Narrow probability distribution, more focused
- **Medium (0.85-0.92)**: Balanced diversity
- **Higher (0.92-0.99)**: Maximum diversity

### Top-K

- **Lower (30-40)**: Consider fewer tokens, more deterministic
- **Medium (45-55)**: Balanced
- **Higher (60-80)**: Consider more tokens, more diversity

### Repetition Penalty

- **1.0**: No penalty
- **1.05-1.15**: Mild penalty (recommended range)
- **>1.2**: Strong penalty (may affect quality)

## TOON Format Usage

### Automatic TOON Conversion

When `USE_TOON_FORMAT=true`, the system automatically converts JSON blocks in prompts to TOON format for token efficiency.

### Manual TOON Formatting

You can also manually use TOON in your code:

```python
from app.utils.toon_formatter import to_toon, estimate_token_savings

data = {
    "workflow": "n8n automation",
    "nodes": [
        {"id": 1, "type": "trigger"},
        {"id": 2, "type": "action"}
    ]
}

# Convert to TOON
toon_str = to_toon(data)
print(toon_str)

# Estimate savings
import json
json_str = json.dumps(data, indent=2)
savings = estimate_token_savings(json_str, toon_str)
print(f"Token savings: {savings['estimated_token_reduction_pct']}%")
```

## Cost Comparison

Assuming AtlasCloud pricing of $0.01 per 1K tokens:

| Workflow Complexity | JSON Tokens | TOON Tokens | JSON Cost | TOON Cost | Savings |
|---------------------|-------------|-------------|-----------|-----------|---------|
| Simple (1K tokens) | 1,000 | 600 | $0.01 | $0.006 | $0.004 (40%) |
| Medium (5K tokens) | 5,000 | 3,000 | $0.05 | $0.03 | $0.02 (40%) |
| Complex (20K tokens) | 20,000 | 12,000 | $0.20 | $0.12 | $0.08 (40%) |

**Monthly Savings** (1,000 workflows/month):
- Simple: $4/month
- Medium: $20/month
- Complex: $80/month

## Troubleshooting

### Authentication Errors

```
401 Unauthorized
```

**Solution**: Check your API key is correct and starts with `sk-`

### Model Not Found

```
404 Model not found
```

**Solution**: Verify model name is exactly `moonshotai/Kimi-K2-Thinking`

### Timeout Errors

```
Request timeout
```

**Solutions**:
1. Reduce `max_tokens` to lower response time
2. Increase timeout in `atlascloud_provider.py` (default: 120s)
3. Check network connectivity

### TOON Conversion Errors

If TOON conversion fails, the system automatically falls back to JSON. Check logs for:

```
TOON conversion skipped: <error message>
```

This is expected for non-JSON content and doesn't affect functionality.

## Performance Tips

### 1. Use Planning Mode First

Generate plans with `POST /api/v1/workflows/plan` (8-13s) before full generation (19-35s):

```bash
curl -X POST http://localhost:8000/api/v1/workflows/plan \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Send daily email with Gmail unread count",
    "recipe_type": "inbox_automation"
  }'
```

### 2. Enable TOON for Large Workflows

TOON saves 30-60% tokens. For workflows with lots of structured data:

```bash
USE_TOON_FORMAT=true
```

### 3. Template Matching

Use templates for common patterns (saves 1-2s):
- Daily Email Digest
- Slack Notification
- Data Synchronization
- Webhook to Email
- RSS to Slack

### 4. Streaming for Long Responses

Enable streaming for real-time feedback:

```python
model = llm_client.get_chat_model(stream=True)
```

## Migration from Other Providers

### From OpenRouter

```bash
# Before
LLM_PROVIDER=openrouter
LLM_API_BASE=https://openrouter.ai/api/v1
LLM_API_KEY=sk-or-...

# After
LLM_PROVIDER=atlascloud
LLM_API_BASE=https://api.atlascloud.ai/v1
LLM_API_KEY=sk-...
USE_TOON_FORMAT=true  # Enable token savings
```

### From Moonshot Direct

```bash
# Before
LLM_PROVIDER=moonshot
LLM_API_BASE=https://api.moonshot.cn/v1

# After
LLM_PROVIDER=atlascloud
LLM_API_BASE=https://api.atlascloud.ai/v1
LLM_API_KEY=sk-...
USE_TOON_FORMAT=true
```

## Advanced Configuration

### Custom Parameters Per Agent

You can override default parameters in agent code:

```python
# Example: Use higher creativity for Agent C
llm = self.llm_client.get_chat_model(
    temperature=0.8,
    agent_type="planner",
    top_p=0.95  # Override default
)
```

### Disable TOON for Specific Agents

```python
llm_client = LLMClient(use_toon=False)
model = llm_client.get_chat_model(agent_type="intent_parser")
```

### Monitor Token Usage

AtlasCloud responses include usage statistics:

```json
{
  "usage": {
    "prompt_tokens": 1234,
    "completion_tokens": 567,
    "total_tokens": 1801
  }
}
```

Check logs for token consumption:
```
AtlasCloud response: 1801 tokens (prompt: 1234, completion: 567)
```

## References

- [AtlasCloud Documentation](https://docs.atlascloud.ai)
- [Kimi K2 Model Info](https://platform.moonshot.cn/docs)
- [TOON Specification](https://github.com/toon-format/toon)
- [TOON Benchmarks](https://jsontoon.net)

## Support

For AtlasCloud-specific issues:
- Email: support@atlascloud.ai
- Discord: [AtlasCloud Community](https://discord.gg/atlascloud)

For TOON-related questions:
- GitHub: [toon-format/toon](https://github.com/toon-format/toon)
- Issues: [Report TOON issues](https://github.com/toon-format/toon/issues)
