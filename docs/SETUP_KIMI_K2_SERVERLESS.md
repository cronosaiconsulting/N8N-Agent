# Kimi K2 Setup Guide

This guide explains how to configure Kimi K2 Thinking for the n8n AI Workflow Builder, covering both managed API options and self-hosted serverless deployment.

## Overview

You have three main options:

1. **OpenRouter** (Easiest) - Managed API, immediate access
2. **Moonshot Kimi Platform** (Official) - Moonshot's official API
3. **Self-Hosted vLLM on Cloud Run** (Advanced) - Open-source serverless stack

## Option 1: OpenRouter (Recommended for Quick Start)

### What is OpenRouter?

OpenRouter provides unified access to multiple LLMs, including Kimi K2 Thinking, with a single API key.

### Pros
- ✅ Immediate access, no infrastructure
- ✅ Pay-per-use pricing
- ✅ No setup required
- ✅ Unified billing for multiple models

### Cons
- ❌ Per-token pricing (can be expensive at scale)
- ❌ External dependency
- ❌ Limited customization

### Setup Steps

#### 1. Create OpenRouter Account

1. Go to https://openrouter.ai/
2. Click **Sign Up**
3. Verify your email
4. Add payment method (required for usage)

#### 2. Get API Key

1. Log in to OpenRouter
2. Go to **Keys** section
3. Click **Create Key**
4. Name it (e.g., "n8n Workflow Builder")
5. Copy the key (starts with `sk-or-v1-...`)

#### 3. Configure Application

Add to your `.env` file:

```bash
LLM_PROVIDER=openrouter
LLM_API_BASE=https://openrouter.ai/api/v1
LLM_API_KEY=sk-or-v1-your-key-here
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

#### 4. Test

```bash
# Start services
cd infra && docker compose up -d

# Test LLM connection
curl http://localhost:8000/api/v1/health/
```

### Pricing

OpenRouter charges per token. Kimi K2 Thinking rates (as of 2024):
- **Input**: ~$0.03 per 1M tokens
- **Output**: ~$0.06 per 1M tokens

Typical workflow generation uses ~5,000-10,000 tokens, costing ~$0.001-0.002 per workflow.

### Monitoring Usage

1. Log in to OpenRouter
2. Go to **Usage** dashboard
3. View detailed token usage and costs
4. Set up budget alerts

## Option 2: Moonshot Kimi Platform

### What is Moonshot?

Moonshot is the official developer of Kimi K2. Their platform provides direct API access.

### Pros
- ✅ Official source
- ✅ Direct support from Moonshot
- ✅ Potentially faster updates
- ✅ OpenAI-compatible API

### Cons
- ❌ May require Chinese phone number for signup
- ❌ Documentation primarily in Chinese
- ❌ Payment methods may be limited outside China

### Setup Steps

#### 1. Create Moonshot Account

1. Go to https://platform.moonshot.cn/
2. Click **注册** (Register)
3. Complete verification (may require phone number)
4. Add payment method

#### 2. Get API Key

1. Log in to dashboard
2. Go to **API Keys** section
3. Create new key
4. Copy the key

#### 3. Configure Application

Add to your `.env` file:

```bash
LLM_PROVIDER=moonshot
LLM_API_BASE=https://api.moonshot.cn/v1
LLM_API_KEY=your-moonshot-key-here
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

#### 4. Test

```bash
# Test the configuration
curl http://localhost:8000/api/v1/health/
```

### Pricing

Check https://platform.moonshot.cn/ for current pricing (may vary by region).

## Option 3: Self-Hosted vLLM on Cloud Run (Advanced)

### What is This?

Deploy Kimi K2 on Google Cloud Run using vLLM (open-source inference engine) for serverless GPU-based inference.

### Pros
- ✅ Open-source stack (vLLM)
- ✅ Scale-to-zero (pay only for usage)
- ✅ Full control over deployment
- ✅ Data privacy (your infrastructure)
- ✅ Cost-effective at scale

### Cons
- ❌ Complex setup
- ❌ Requires GPU quota in GCP
- ❌ Cold start latency (first request after idle)
- ❌ Need to manage model weights

### Prerequisites

1. Google Cloud account with billing enabled
2. gcloud CLI installed
3. GPU quota in your project
4. Kimi K2 model weights

### Setup Steps

See the detailed guide in `cloudrun-vllm/README.md`. Here's a summary:

#### 1. Obtain Model Weights

**Option A: Hugging Face**

```bash
# Install Hugging Face CLI
pip install huggingface-hub

# Login (requires account)
huggingface-cli login

# Download Kimi K2 weights
huggingface-cli download moonshotai/kimi-k2-thinking \
    --local-dir ./kimi-k2-weights
```

**Option B: Moonshot Official**

Visit https://platform.moonshot.cn/ for official weight access.

#### 2. Upload to Google Cloud Storage

```bash
# Create GCS bucket
gsutil mb -l us-central1 gs://your-kimi-weights-bucket

# Upload weights
gsutil -m cp -r ./kimi-k2-weights/* gs://your-kimi-weights-bucket/kimi-k2/
```

#### 3. Request GPU Quota

1. Go to GCP Console > IAM & Admin > Quotas
2. Search for "NVIDIA L4 GPUs"
3. Select your region (e.g., us-central1)
4. Click **EDIT QUOTAS**
5. Request increase (start with 1-2 GPUs)
6. Wait for approval (usually 1-2 business days)

#### 4. Deploy to Cloud Run

```bash
cd cloudrun-vllm

# Edit deploy_cloudrun.sh
# Set: PROJECT_ID, REGION, MODEL_WEIGHTS_BUCKET

# Make executable
chmod +x deploy_cloudrun.sh

# Deploy
./deploy_cloudrun.sh
```

This will:
- Build Docker image with vLLM
- Push to Artifact Registry
- Deploy to Cloud Run with GPU
- Output the service URL

#### 5. Mount Model Weights

```bash
gcloud run services update kimi-k2-vllm \
    --region us-central1 \
    --add-volume name=model-weights,type=cloud-storage,bucket=your-kimi-weights-bucket \
    --add-volume-mount volume=model-weights,mount-path=/models
```

#### 6. Configure Application

Add to your `.env` file:

```bash
LLM_PROVIDER=custom_openai
LLM_API_BASE=https://kimi-k2-vllm-xyz-abc123.run.app/v1
LLM_API_KEY=optional
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

#### 7. Test

```bash
# Get service URL
SERVICE_URL=$(gcloud run services describe kimi-k2-vllm --region us-central1 --format 'value(status.url)')

# Test health
curl $SERVICE_URL/health

# Test chat
curl -X POST $SERVICE_URL/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "moonshotai/kimi-k2-thinking",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

### Cost Analysis

**Cloud Run Pricing** (as of 2024):
- L4 GPU: ~$0.70/hour when active
- Memory (16GB): ~$0.002/GB-hour
- CPU: ~$0.024/vCPU-hour
- Networking: Standard egress rates

**Example Monthly Cost**:
- Light usage (1 hour/day): ~$21/month
- Moderate usage (4 hours/day): ~$84/month
- Heavy usage (always-on): ~$500/month

**vs OpenRouter**:
- Break-even: ~30-40 hours of active usage per month
- Savings at scale: 50-70% for heavy usage

### Optimization Tips

1. **Scale to Zero**: Keep `--min-instances 0` for dev/light use
2. **Warm Instances**: Set `--min-instances 1` for production (faster response)
3. **GPU Type**: L4 is cost-effective; T4 is cheaper but slower
4. **Model Quantization**: Use 4-bit or 8-bit quantization to reduce memory
5. **Batch Requests**: If possible, batch multiple requests together

## Comparison Matrix

| Feature | OpenRouter | Moonshot | Self-Hosted vLLM |
|---------|-----------|----------|------------------|
| **Setup Time** | 5 minutes | 10 minutes | 2-4 hours |
| **Technical Skill** | Beginner | Beginner | Advanced |
| **Cost (light use)** | Low | Low | Medium |
| **Cost (heavy use)** | High | High | Low |
| **Latency** | Low | Low | Medium (cold start) |
| **Data Privacy** | External | External | Full control |
| **Customization** | Limited | Limited | Full control |
| **Maintenance** | None | None | Moderate |

## Recommendations

### For Quick Start / Personal Use
→ **OpenRouter**

### For Production / Team Use
→ **Moonshot** (if accessible) or **OpenRouter**

### For Enterprise / High Volume
→ **Self-Hosted vLLM**

### For Data-Sensitive Applications
→ **Self-Hosted vLLM**

## Switching Providers

You can easily switch between providers by changing `.env`:

```bash
# Switch to OpenRouter
LLM_PROVIDER=openrouter
LLM_API_BASE=https://openrouter.ai/api/v1
LLM_API_KEY=your_openrouter_key

# Switch to Moonshot
LLM_PROVIDER=moonshot
LLM_API_BASE=https://api.moonshot.cn/v1
LLM_API_KEY=your_moonshot_key

# Switch to self-hosted
LLM_PROVIDER=custom_openai
LLM_API_BASE=https://your-cloudrun-url.run.app/v1
```

Then restart:
```bash
cd infra && docker compose restart backend
```

## Troubleshooting

### "Invalid API key"

- Check key is copied correctly
- Verify key is active in provider dashboard
- Ensure no extra spaces in `.env`

### "Rate limit exceeded"

**OpenRouter/Moonshot**:
- Check your account limits
- Upgrade plan or add credits
- Implement request throttling

**Self-hosted**:
- Increase max instances in Cloud Run
- Add request queuing

### "Slow responses"

**OpenRouter/Moonshot**:
- Check network latency
- Verify provider status page

**Self-hosted**:
- Cold start issue: Keep 1 instance warm
- Increase GPU resources
- Check model loading time

### "Out of memory" (Self-hosted)

- Increase Cloud Run memory (32GB+)
- Reduce `max_model_len` in vLLM config
- Enable model quantization
- Use smaller batch size

## Monitoring and Logging

### OpenRouter

- Dashboard: https://openrouter.ai/activity
- View all requests and costs
- Set budget alerts

### Moonshot

- Dashboard: https://platform.moonshot.cn/
- Monitor usage and billing

### Self-Hosted

```bash
# Cloud Run logs
gcloud run services logs read kimi-k2-vllm --region us-central1

# Follow logs
gcloud run services logs tail kimi-k2-vllm --region us-central1

# Metrics in GCP Console
# Cloud Run > kimi-k2-vllm > Metrics
```

## Advanced Configuration

### Custom vLLM Parameters

Edit `cloudrun-vllm/server.py`:

```python
llm = LLM(
    model=MODEL_PATH,
    tensor_parallel_size=1,  # Number of GPUs
    max_model_len=8192,      # Context length
    dtype="float16",         # Precision
    gpu_memory_utilization=0.9,  # GPU memory usage
)
```

### Multiple Models

To support multiple models:

1. Deploy separate Cloud Run services
2. Or use vLLM's multi-model serving
3. Update `LLM_MODEL_NAME` to switch

### Request Caching

Implement caching to reduce costs:

```python
# backend/app/services/llm_client.py
from functools import lru_cache

@lru_cache(maxsize=100)
def cached_llm_call(prompt_hash):
    # Call LLM only if not cached
    pass
```

## Security

### API Key Protection

- Never commit keys to git
- Use environment variables only
- Rotate keys regularly
- Use separate keys for dev/prod

### Self-Hosted Security

- Enable Cloud Run authentication
- Use VPC for private access
- Restrict by IAM roles
- Enable audit logging

## Resources

### OpenRouter
- Website: https://openrouter.ai/
- Documentation: https://openrouter.ai/docs
- Pricing: https://openrouter.ai/models

### Moonshot
- Website: https://platform.moonshot.cn/
- Documentation: https://platform.moonshot.cn/docs (Chinese)

### vLLM
- Documentation: https://docs.vllm.ai/
- GitHub: https://github.com/vllm-project/vllm
- Examples: https://github.com/vllm-project/vllm/tree/main/examples

### Google Cloud Run
- Documentation: https://cloud.google.com/run/docs
- GPU Support: https://cloud.google.com/run/docs/configuring/services/gpu
- Pricing: https://cloud.google.com/run/pricing

## Next Steps

1. Choose your deployment option
2. Complete setup steps
3. Configure `.env` file
4. Test the integration
5. Start generating workflows!
