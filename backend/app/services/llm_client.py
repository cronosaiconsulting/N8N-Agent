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
    Providers: openrouter, moonshot, atlascloud, custom_openai (for self-hosted vLLM).
    """

    def __init__(
        self,
        provider: str = None,
        api_base: str = None,
        api_key: str = None,
        model_name: str = None,
        use_toon: bool = None,
    ):
        self.provider = provider or settings.llm_provider
        self.api_base = api_base or settings.llm_api_base
        self.api_key = api_key or settings.llm_api_key
        self.model_name = model_name or settings.llm_model_name
        self.use_toon = use_toon if use_toon is not None else getattr(settings, 'use_toon_format', False)

        logger.info(f"Initializing LLM client with provider: {self.provider}, TOON: {self.use_toon}")
        self._client: Optional[BaseChatModel] = None

    def get_chat_model(
        self,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        agent_type: Optional[str] = None,
        **kwargs
    ) -> BaseChatModel:
        """
        Get a LangChain chat model instance.

        Args:
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens in response
            agent_type: Type of agent for parameter optimization (e.g., "intent_parser")
            **kwargs: Additional parameters for the model

        Returns:
            BaseChatModel instance configured for the provider
        """
        # Use AtlasCloud provider if configured
        if self.provider == "atlascloud":
            return self._get_atlascloud_model(temperature, max_tokens, agent_type, **kwargs)

        # For other providers, use OpenAI-compatible interface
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

    def _get_atlascloud_model(
        self,
        temperature: float,
        max_tokens: Optional[int],
        agent_type: Optional[str],
        **kwargs
    ) -> BaseChatModel:
        """
        Get AtlasCloud-specific model with optimized parameters.

        Args:
            temperature: Base temperature
            max_tokens: Max tokens override
            agent_type: Agent type for parameter optimization
            **kwargs: Additional overrides

        Returns:
            AtlasCloudChat model instance
        """
        from app.services.atlascloud_provider import AtlasCloudChat, get_optimized_params_for_agent

        # Get optimized parameters for agent type
        if agent_type:
            optimized_params = get_optimized_params_for_agent(agent_type)
            logger.info(f"Using optimized parameters for {agent_type}: {optimized_params}")
        else:
            optimized_params = {
                "temperature": temperature,
                "max_tokens": max_tokens or 32768,
                "top_p": 0.9,
                "top_k": 50,
                "repetition_penalty": 1.1,
            }

        # Allow kwargs to override optimized params
        final_params = optimized_params.copy()
        final_params.update(kwargs)

        # Override temperature if explicitly provided
        if temperature != 0.2:  # 0.2 is the default
            final_params["temperature"] = temperature

        if max_tokens:
            final_params["max_tokens"] = max_tokens

        model = AtlasCloudChat(
            api_key=self.api_key,
            model=self.model_name,
            base_url=self.api_base,
            use_toon=self.use_toon,
            **final_params
        )

        logger.debug(f"Created AtlasCloud model: {final_params}")

        return model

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
