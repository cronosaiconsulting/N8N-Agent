# Kimi K2 on Google Cloud Run with vLLM

This directory contains everything needed to deploy Kimi K2 Thinking on Google Cloud Run using vLLM for serverless GPU inference.

## Overview

This setup provides:
- **Serverless GPU inference** with scale-to-zero (pay only for usage)
- **vLLM** for optimized inference performance
- **OpenAI-compatible API** for easy integration
- **Open-source stack** - no vendor lock-in

## Prerequisites

1. **Google Cloud Project** with billing enabled
2. **gcloud CLI** installed and configured
3. **Kimi K2 model weights** (see "Obtaining Model Weights" below)
4. **GPU quota** in your GCP project:
   - Navigate to IAM & Admin > Quotas
   - Request quota increase for "NVIDIA L4 GPUs" in your region

## Obtaining Model Weights

### Option 1: Hugging Face (Recommended)

```bash
# Install Hugging Face CLI
pip install huggingface-hub

# Login (requires HF account)
huggingface-cli login

# Download Kimi K2 weights
huggingface-cli download moonshotai/kimi-k2-thinking \
    --local-dir ./kimi-k2-weights \
    --repo-type model
```

### Option 2: Moonshot Official

Visit [Moonshot's Kimi Open Platform](https://platform.moonshot.cn/) for official model access.

## Deployment Steps

### 1. Prepare Model Weights

Upload weights to Google Cloud Storage:

```bash
# Create GCS bucket
gsutil mb -l us-central1 gs://your-kimi-weights-bucket

# Upload weights
gsutil -m cp -r ./kimi-k2-weights/* gs://your-kimi-weights-bucket/kimi-k2/
```

### 2. Configure Deployment

Edit `deploy_cloudrun.sh`:

```bash
PROJECT_ID="your-gcp-project-id"
REGION="us-central1"
MODEL_WEIGHTS_BUCKET="gs://your-kimi-weights-bucket"
```

### 3. Deploy

```bash
chmod +x deploy_cloudrun.sh
./deploy_cloudrun.sh
```

This will:
1. Build the Docker image
2. Push to Artifact Registry
3. Deploy to Cloud Run with GPU
4. Return the service URL

### 4. Mount Model Weights

After deployment, add GCS volume mount:

```bash
gcloud run services update kimi-k2-vllm \
    --region us-central1 \
    --add-volume name=model-weights,type=cloud-storage,bucket=your-kimi-weights-bucket \
    --add-volume-mount volume=model-weights,mount-path=/models
```

## Testing

Test the deployment:

```bash
# Get service URL
SERVICE_URL=$(gcloud run services describe kimi-k2-vllm --region us-central1 --format 'value(status.url)')

# Health check
curl $SERVICE_URL/health

# Test chat completion
curl -X POST $SERVICE_URL/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "moonshotai/kimi-k2-thinking",
    "messages": [
      {"role": "user", "content": "Hello, how are you?"}
    ],
    "temperature": 0.7
  }'
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MODEL_PATH` | Path to model weights | `/models/kimi-k2` |
| `MODEL_NAME` | Model identifier | `moonshotai/kimi-k2-thinking` |
| `TENSOR_PARALLEL_SIZE` | Number of GPUs for model parallelism | `1` |
| `HOST` | Server host | `0.0.0.0` |
| `PORT` | Server port | `8080` |

### Cloud Run Settings

- **Memory**: 16 GB (adjust based on model size)
- **CPU**: 4 vCPUs
- **GPU**: 1x NVIDIA L4
- **Min instances**: 0 (scale to zero)
- **Max instances**: 3 (adjust based on load)
- **Timeout**: 600s (10 minutes)

## Using with the Main Application

Add to your `.env` file:

```bash
LLM_PROVIDER=custom_openai
LLM_API_BASE=https://your-cloudrun-url.run.app/v1
LLM_API_KEY=optional_if_you_add_auth
LLM_MODEL_NAME=moonshotai/kimi-k2-thinking
```

## Cost Optimization

Cloud Run pricing:
- **Idle time**: Free (scale to zero)
- **Active time**: Charged per second
- **L4 GPU**: ~$0.70/hour when active

Tips:
1. Set `--min-instances 0` for development
2. Increase `--min-instances` for production (reduces cold starts)
3. Monitor usage in GCP Console
4. Set up budget alerts

## Troubleshooting

### Cold Starts

First request after idle period is slow (model loading):
- **Workaround**: Set `--min-instances 1` to keep one instance warm
- **Alternative**: Implement a warmup request in your application

### Out of Memory

If you see OOM errors:
- Increase `--memory` to 32Gi or higher
- Reduce `max_model_len` in `server.py`
- Enable 4-bit or 8-bit quantization

### GPU Quota

If deployment fails with quota errors:
- Request GPU quota increase in GCP Console
- Use a different region with available quota
- Check [GPU availability by region](https://cloud.google.com/compute/docs/gpus/gpu-regions-zones)

## Advanced Configuration

### Multi-GPU Setup

For larger models, use tensor parallelism:

```bash
gcloud run services update kimi-k2-vllm \
    --gpu 2 \
    --set-env-vars "TENSOR_PARALLEL_SIZE=2"
```

### Authentication

Add authentication:

```bash
gcloud run services update kimi-k2-vllm \
    --no-allow-unauthenticated
```

Then use service account tokens for requests.

### Custom Domain

Map a custom domain:

```bash
gcloud run domain-mappings create \
    --service kimi-k2-vllm \
    --domain kimi.yourdomain.com \
    --region us-central1
```

## Alternative: Using Managed APIs

If self-hosting is too complex, use managed options:

1. **OpenRouter**: Immediate access, pay-per-token
   ```bash
   LLM_PROVIDER=openrouter
   LLM_API_BASE=https://openrouter.ai/api/v1
   LLM_API_KEY=your_openrouter_key
   ```

2. **Moonshot Kimi Platform**: Official managed service
   ```bash
   LLM_PROVIDER=moonshot
   LLM_API_BASE=https://api.moonshot.cn/v1
   LLM_API_KEY=your_moonshot_key
   ```

## Resources

- [vLLM Documentation](https://docs.vllm.ai/)
- [Cloud Run GPU Documentation](https://cloud.google.com/run/docs/configuring/services/gpu)
- [Kimi K2 Model Card](https://huggingface.co/moonshotai/kimi-k2-thinking)
- [OpenAI API Compatibility](https://platform.openai.com/docs/api-reference)

## Support

For issues:
1. Check Cloud Run logs: `gcloud run services logs read kimi-k2-vllm --region us-central1`
2. Verify model weights are accessible
3. Check GPU quota in GCP Console
4. Review vLLM documentation for model-specific issues
