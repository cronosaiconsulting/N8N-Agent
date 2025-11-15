# Dockerfile for running Kimi K2 with vLLM on Google Cloud Run (GPU)
# This provides an open-source serverless inference stack

FROM nvidia/cuda:12.1.0-runtime-ubuntu22.04

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3-pip \
    git \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Set Python 3.11 as default
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.11 1
RUN update-alternatives --install /usr/bin/pip pip /usr/bin/pip3 1

# Upgrade pip
RUN pip install --upgrade pip

# Install vLLM and dependencies
RUN pip install --no-cache-dir \
    vllm==0.3.0 \
    fastapi==0.109.0 \
    uvicorn[standard]==0.27.0 \
    pydantic==2.5.0

WORKDIR /app

# Copy server code
COPY server.py .
COPY config/model_config.json ./config/

# Set environment variables
ENV HOST=0.0.0.0
ENV PORT=8080
ENV MODEL_NAME=moonshotai/kimi-k2-thinking
ENV TENSOR_PARALLEL_SIZE=1

# Model weights should be mounted from GCS or downloaded at runtime
# See README for instructions on setting up model weights
ENV MODEL_PATH=/models/kimi-k2

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8080/health')"

# Run the server
CMD ["python", "server.py"]
