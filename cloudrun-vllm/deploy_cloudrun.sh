#!/bin/bash
# Deploy vLLM Kimi K2 server to Google Cloud Run with GPU support

set -e

# ============================================================================
# CONFIGURATION - REPLACE THESE VALUES WITH YOUR OWN
# ============================================================================

PROJECT_ID="your-gcp-project-id"              # Your GCP project ID
REGION="us-central1"                          # Region with GPU support
SERVICE_NAME="kimi-k2-vllm"                   # Cloud Run service name
REPOSITORY="n8n-workflow-builder"             # Artifact Registry repository
IMAGE_NAME="kimi-k2-vllm"                     # Image name

# Model weights configuration
# Option 1: GCS bucket with model weights
MODEL_WEIGHTS_BUCKET="gs://your-bucket/kimi-k2-weights"

# Option 2: Hugging Face model ID (will be downloaded at runtime)
# HF_MODEL_ID="moonshotai/kimi-k2-thinking"

# ============================================================================
# DEPLOYMENT SCRIPT
# ============================================================================

echo "=================================================="
echo "Deploying Kimi K2 vLLM to Google Cloud Run"
echo "=================================================="
echo ""
echo "Project: $PROJECT_ID"
echo "Region: $REGION"
echo "Service: $SERVICE_NAME"
echo ""

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "Error: gcloud CLI is not installed"
    echo "Install from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Set project
echo "Setting GCP project..."
gcloud config set project $PROJECT_ID

# Enable required APIs
echo "Enabling required APIs..."
gcloud services enable \
    run.googleapis.com \
    artifactregistry.googleapis.com \
    cloudbuild.googleapis.com

# Create Artifact Registry repository if it doesn't exist
echo "Creating Artifact Registry repository..."
gcloud artifacts repositories create $REPOSITORY \
    --repository-format=docker \
    --location=$REGION \
    --description="Docker repository for n8n workflow builder" \
    || echo "Repository already exists"

# Build image
echo "Building Docker image..."
IMAGE_TAG="$REGION-docker.pkg.dev/$PROJECT_ID/$REPOSITORY/$IMAGE_NAME:latest"

gcloud builds submit --tag $IMAGE_TAG .

# Deploy to Cloud Run
echo "Deploying to Cloud Run..."

gcloud run deploy $SERVICE_NAME \
    --image $IMAGE_TAG \
    --region $REGION \
    --platform managed \
    --allow-unauthenticated \
    --memory 16Gi \
    --cpu 4 \
    --gpu 1 \
    --gpu-type nvidia-l4 \
    --min-instances 0 \
    --max-instances 3 \
    --timeout 600 \
    --set-env-vars "MODEL_PATH=/models/kimi-k2" \
    --set-env-vars "MODEL_NAME=moonshotai/kimi-k2-thinking" \
    --set-env-vars "TENSOR_PARALLEL_SIZE=1"

# Get the service URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')

echo ""
echo "=================================================="
echo "Deployment complete!"
echo "=================================================="
echo ""
echo "Service URL: $SERVICE_URL"
echo ""
echo "Test the endpoint:"
echo "  curl $SERVICE_URL/health"
echo ""
echo "Use this URL in your .env file:"
echo "  LLM_PROVIDER=custom_openai"
echo "  LLM_API_BASE=$SERVICE_URL/v1"
echo "  LLM_API_KEY=optional"
echo ""
echo "IMPORTANT: Model weights setup"
echo "You need to provide model weights. Options:"
echo ""
echo "1. Mount from GCS (recommended):"
echo "   - Upload weights to GCS: gsutil -m cp -r /path/to/weights gs://your-bucket/kimi-k2-weights"
echo "   - Add volume mount to Cloud Run (see README)"
echo ""
echo "2. Bake into image:"
echo "   - Add COPY command in Dockerfile"
echo "   - Note: This increases image size significantly"
echo ""
echo "3. Download at startup (slower):"
echo "   - Modify server.py to download from Hugging Face"
echo "   - Increases cold start time"
echo ""
echo "See cloudrun-vllm/README.md for detailed instructions"
echo ""
