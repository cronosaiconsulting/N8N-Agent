"""
LLM Client for interacting with Kimi K2 Thinking via various providers.
"""
from typing import Optional, Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.language_models import BaseChatModel
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class LLMClient:
    """
    Unified LLM client that supports multiple providers for Kimi K2 Thinking.
    Providers: openrouter, moonshot, custom_openai (for self-hosted vLLM).
    """

    def __init__(
        self,
        provider: str = None,
        api_base: str = None,
        api_key: str = None,
        model_name: str = None,
    ):
        self.provider = provider or settings.llm_provider
        self.api_base = api_base or settings.llm_api_base
        self.api_key = api_key or settings.llm_api_key
        self.model_name = model_name or settings.llm_model_name

        logger.info(f"Initializing LLM client with provider: {self.provider}")
        self._client: Optional[BaseChatModel] = None

    def get_chat_model(
        self,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> BaseChatModel:
        """
        Get a LangChain chat model instance.

        Args:
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens in response
            **kwargs: Additional parameters for the model

        Returns:
            BaseChatModel instance configured for the provider
        """
        model_kwargs = {
            "temperature": temperature,
            "model": self.model_name,
            "openai_api_key": self.api_key,
            "openai_api_base": self.api_base,
            **kwargs
        }

        if max_tokens:
            model_kwargs["max_tokens"] = max_tokens

        # Special handling for OpenRouter
        if self.provider == "openrouter":
            # OpenRouter requires specific headers
            model_kwargs["default_headers"] = {
                "HTTP-Referer": "https://github.com/n8n-workflow-builder",
                "X-Title": "n8n AI Workflow Builder"
            }

        logger.debug(f"Creating chat model with config: {model_kwargs}")

        return ChatOpenAI(**model_kwargs)

    def get_langchain_llm(
        self,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
    ) -> BaseChatModel:
        """
        Alias for get_chat_model for backward compatibility.
        """
        return self.get_chat_model(temperature=temperature, max_tokens=max_tokens)


# Singleton instance
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """Get or create the global LLM client instance."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
