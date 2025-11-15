"""
vLLM-based OpenAI-compatible server for Kimi K2 Thinking.
Provides /v1/chat/completions endpoint compatible with OpenAI API.
"""
import os
import asyncio
from typing import Dict, List, Optional, Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
import uvicorn
from vllm import LLM, SamplingParams
from vllm.entrypoints.openai.api_server import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    ChatCompletionResponseChoice,
    UsageInfo,
)
import time
import uuid

# Configuration
MODEL_PATH = os.environ.get("MODEL_PATH", "/models/kimi-k2")
MODEL_NAME = os.environ.get("MODEL_NAME", "moonshotai/kimi-k2-thinking")
TENSOR_PARALLEL_SIZE = int(os.environ.get("TENSOR_PARALLEL_SIZE", "1"))
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8080"))

# Initialize FastAPI app
app = FastAPI(
    title="vLLM Kimi K2 Server",
    description="OpenAI-compatible API for Kimi K2 Thinking",
    version="1.0.0"
)

# Global LLM instance
llm: Optional[LLM] = None


# Request/Response Models
class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str = Field(default=MODEL_NAME)
    messages: List[Message]
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=2048, ge=1)
    top_p: float = Field(default=1.0, ge=0.0, le=1.0)
    stream: bool = False


@app.on_event("startup")
async def startup_event():
    """Initialize vLLM on startup."""
    global llm

    print(f"Loading model from: {MODEL_PATH}")
    print(f"Tensor parallel size: {TENSOR_PARALLEL_SIZE}")

    try:
        # Initialize vLLM
        llm = LLM(
            model=MODEL_PATH,
            tensor_parallel_size=TENSOR_PARALLEL_SIZE,
            trust_remote_code=True,
            dtype="auto",
            max_model_len=8192,  # Adjust based on your needs
        )
        print("Model loaded successfully!")
    except Exception as e:
        print(f"Failed to load model: {e}")
        # In production, you might want to fail here
        # For now, we'll continue and return errors on inference


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "vLLM Kimi K2 Server",
        "model": MODEL_NAME,
        "endpoints": {
            "chat": "/v1/chat/completions",
            "health": "/health",
            "models": "/v1/models"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    if llm is None:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "reason": "Model not loaded"}
        )
    return {"status": "healthy", "model": MODEL_NAME}


@app.get("/v1/models")
async def list_models():
    """List available models (OpenAI-compatible)."""
    return {
        "object": "list",
        "data": [
            {
                "id": MODEL_NAME,
                "object": "model",
                "created": int(time.time()),
                "owned_by": "vllm",
            }
        ]
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: ChatRequest):
    """
    OpenAI-compatible chat completions endpoint.
    """
    if llm is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    # Convert messages to prompt
    # This is a simplified conversion; adjust based on your model's chat template
    prompt = ""
    for msg in request.messages:
        role = msg.role
        content = msg.content
        if role == "system":
            prompt += f"System: {content}\n"
        elif role == "user":
            prompt += f"User: {content}\n"
        elif role == "assistant":
            prompt += f"Assistant: {content}\n"

    prompt += "Assistant:"

    # Create sampling params
    sampling_params = SamplingParams(
        temperature=request.temperature,
        top_p=request.top_p,
        max_tokens=request.max_tokens,
    )

    try:
        # Generate
        outputs = llm.generate([prompt], sampling_params)

        # Extract generated text
        generated_text = outputs[0].outputs[0].text

        # Build response
        response = {
            "id": f"chatcmpl-{uuid.uuid4().hex[:8]}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": request.model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": generated_text,
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": len(prompt.split()),  # Approximate
                "completion_tokens": len(generated_text.split()),  # Approximate
                "total_tokens": len(prompt.split()) + len(generated_text.split()),
            }
        }

        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host=HOST,
        port=PORT,
        log_level="info"
    )
