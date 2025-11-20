"""
AtlasCloud LLM Provider for Kimi K2 Thinking
Supports streaming and non-streaming responses with optimized parameters.
"""
from typing import Dict, Any, List, Optional, Iterator
import requests
import json
import logging
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatResult, ChatGeneration

logger = logging.getLogger(__name__)


class AtlasCloudChat(BaseChatModel):
    """
    LangChain-compatible chat model for AtlasCloud API.

    Optimized for Kimi K2 Thinking with parameter tuning and TOON support.
    """

    api_key: str
    model: str = "moonshotai/Kimi-K2-Thinking"
    base_url: str = "https://api.atlascloud.ai/v1"
    max_tokens: int = 32768
    temperature: float = 1.0
    top_p: float = 0.9
    top_k: int = 50
    repetition_penalty: float = 1.1
    stream: bool = False
    use_toon: bool = False  # Enable TOON formatting for token efficiency

    class Config:
        arbitrary_types_allowed = True

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Generate response from AtlasCloud API."""
        # Convert messages to API format
        api_messages = self._convert_messages(messages)

        # Prepare request
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        data = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "top_p": kwargs.get("top_p", self.top_p),
            "top_k": kwargs.get("top_k", self.top_k),
            "repetition_penalty": kwargs.get("repetition_penalty", self.repetition_penalty),
            "stream": False,  # Non-streaming for _generate
        }

        if stop:
            data["stop"] = stop

        logger.debug(f"AtlasCloud request: {json.dumps(data, indent=2)}")

        # Make request
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data,
                timeout=120
            )
            response.raise_for_status()
            result = response.json()

            # Extract content
            content = result["choices"][0]["message"]["content"]

            # Create generation
            message = AIMessage(content=content)
            generation = ChatGeneration(message=message)

            # Track token usage if available
            usage = result.get("usage", {})
            logger.info(
                f"AtlasCloud response: {usage.get('total_tokens', 0)} tokens "
                f"(prompt: {usage.get('prompt_tokens', 0)}, "
                f"completion: {usage.get('completion_tokens', 0)})"
            )

            return ChatResult(generations=[generation])

        except requests.exceptions.RequestException as e:
            logger.error(f"AtlasCloud API request failed: {e}")
            raise

    async def _agenerate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Async generate (uses sync implementation for now)."""
        return self._generate(messages, stop, run_manager, **kwargs)

    def _stream(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> Iterator[ChatGeneration]:
        """Stream response from AtlasCloud API."""
        # Convert messages
        api_messages = self._convert_messages(messages)

        # Prepare request
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        data = {
            "model": self.model,
            "messages": api_messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "top_p": kwargs.get("top_p", self.top_p),
            "top_k": kwargs.get("top_k", self.top_k),
            "repetition_penalty": kwargs.get("repetition_penalty", self.repetition_penalty),
            "stream": True,
        }

        if stop:
            data["stop"] = stop

        # Make streaming request
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data,
                stream=True,
                timeout=120
            )
            response.raise_for_status()

            # Process stream
            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data_str = line[6:]  # Remove "data: " prefix
                        if data_str == "[DONE]":
                            break

                        try:
                            chunk = json.loads(data_str)
                            delta = chunk["choices"][0].get("delta", {})
                            content = delta.get("content", "")

                            if content:
                                message = AIMessage(content=content)
                                yield ChatGeneration(message=message)

                        except json.JSONDecodeError:
                            continue

        except requests.exceptions.RequestException as e:
            logger.error(f"AtlasCloud streaming request failed: {e}")
            raise

    def _convert_messages(self, messages: List[BaseMessage]) -> List[Dict[str, str]]:
        """Convert LangChain messages to AtlasCloud API format."""
        api_messages = []

        for msg in messages:
            if isinstance(msg, HumanMessage):
                role = "user"
            elif isinstance(msg, AIMessage):
                role = "assistant"
            elif isinstance(msg, SystemMessage):
                role = "system"
            else:
                role = "user"  # Default

            content = msg.content

            # Apply TOON formatting if enabled and content looks like structured data
            if self.use_toon and isinstance(content, str):
                # Check if content contains JSON-like structure
                if "{" in content and "}" in content:
                    try:
                        # Try to extract and convert JSON blocks
                        from app.utils.toon_formatter import to_toon
                        # This is a simple heuristic - in production, you'd want more sophisticated detection
                        content = self._apply_toon_to_content(content)
                    except Exception as e:
                        logger.debug(f"TOON conversion skipped: {e}")

            api_messages.append({
                "role": role,
                "content": content
            })

        return api_messages

    def _apply_toon_to_content(self, content: str) -> str:
        """
        Apply TOON formatting to JSON blocks in content.
        This is a simple implementation - can be enhanced.
        """
        from app.utils.toon_formatter import to_toon
        import re

        # Find JSON blocks (simplified regex)
        json_pattern = r'```json\n(.*?)\n```'
        matches = re.finditer(json_pattern, content, re.DOTALL)

        result = content
        for match in matches:
            json_str = match.group(1)
            try:
                data = json.loads(json_str)
                toon_str = to_toon(data)
                # Replace JSON block with TOON block
                result = result.replace(
                    match.group(0),
                    f"```toon\n{toon_str}\n```"
                )
                logger.debug("Converted JSON block to TOON format")
            except Exception:
                continue

        return result

    @property
    def _llm_type(self) -> str:
        """Return type of LLM."""
        return "atlascloud-kimi-k2"

    @property
    def _identifying_params(self) -> Dict[str, Any]:
        """Return identifying parameters."""
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "base_url": self.base_url,
        }


def get_optimized_params_for_agent(agent_type: str) -> Dict[str, Any]:
    """
    Get optimized Kimi K2 parameters for different agent types.

    Args:
        agent_type: Type of agent (e.g., "intent_parser", "node_selector", etc.)

    Returns:
        Dict of optimized parameters
    """
    # Base parameters (conservative defaults)
    base_params = {
        "temperature": 1.0,
        "top_p": 0.9,
        "top_k": 50,
        "repetition_penalty": 1.1,
        "max_tokens": 32768,
    }

    # Agent-specific optimizations
    optimizations = {
        # Agent A: Intent Parser - High precision required
        "intent_parser": {
            "temperature": 0.3,  # Lower for structured output
            "top_p": 0.85,
            "top_k": 40,
            "max_tokens": 2048,  # Intent is relatively short
        },

        # Agent B: Node Selector - Balanced creativity and precision
        "node_selector": {
            "temperature": 0.5,
            "top_p": 0.9,
            "top_k": 50,
            "max_tokens": 4096,
        },

        # Agent C: Human-Readable Planner - More creative language
        "planner": {
            "temperature": 0.7,
            "top_p": 0.92,
            "top_k": 55,
            "max_tokens": 3072,
        },

        # Agent D: Skeleton Generator - High precision for valid JSON
        "skeleton_generator": {
            "temperature": 0.2,
            "top_p": 0.8,
            "top_k": 35,
            "max_tokens": 8192,
        },

        # Agent E: Parameter Filler - Precise but flexible
        "parameter_filler": {
            "temperature": 0.4,
            "top_p": 0.87,
            "top_k": 45,
            "max_tokens": 16384,
        },

        # Agent F: QA/Repair - Analytical with some creativity
        "qa_repair": {
            "temperature": 0.5,
            "top_p": 0.88,
            "top_k": 48,
            "max_tokens": 8192,
        },

        # Agent G: Prompt Optimizer - Creative refinement
        "prompt_optimizer": {
            "temperature": 0.6,
            "top_p": 0.91,
            "top_k": 52,
            "max_tokens": 2048,
        },
    }

    params = base_params.copy()
    params.update(optimizations.get(agent_type, {}))

    return params
