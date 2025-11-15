"""
Agent A: Intent Parser
Parses natural language into structured intent.
"""
from typing import Dict, Any
from langchain.prompts import ChatPromptTemplate
from langchain.output_parsers import PydanticOutputParser
from app.schemas.workflow import ParsedIntent
from app.services.llm_client import LLMClient
import logging
import json

logger = logging.getLogger(__name__)


class IntentParserAgent:
    """Agent A: Parses user's natural language prompt into structured intent."""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
        self.parser = PydanticOutputParser(pydantic_object=ParsedIntent)

    async def parse(self, user_prompt: str, recipe_type: str = None) -> ParsedIntent:
        """
        Parse user prompt into structured intent.

        Args:
            user_prompt: Natural language description
            recipe_type: Optional recipe type hint

        Returns:
            ParsedIntent object
        """
        logger.info("Agent A: Parsing intent from user prompt")

        # Create prompt template
        template = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at analyzing workflow automation requirements.
Your task is to parse the user's natural language description into a structured format.

Identify:
- Triggers: What initiates the workflow (schedule, webhook, email arrival, etc.)
- Actions: What operations should be performed
- Conditions: Any conditional logic or filters
- Services: External integrations needed (Gmail, Slack, HTTP APIs, etc.)
- Schedule: Cron expression or timing if applicable
- Data transformations: Any data manipulation steps
- Notes: Additional context

{format_instructions}

Be thorough and extract all relevant information."""),
            ("user", "{prompt}")
        ])

        # Format the prompt
        messages = template.format_messages(
            prompt=user_prompt,
            format_instructions=self.parser.get_format_instructions()
        )

        # Get LLM
        llm = self.llm_client.get_chat_model(temperature=0.2)

        # Invoke
        response = await llm.ainvoke(messages)

        # Parse response
        try:
            parsed = self.parser.parse(response.content)
            logger.info(f"Agent A: Successfully parsed intent with {len(parsed.actions)} actions")
            return parsed
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {e}")
            logger.debug(f"Raw response: {response.content}")
            # Fallback: try to extract JSON manually
            try:
                # Extract JSON from markdown code blocks if present
                content = response.content
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()

                data = json.loads(content)
                return ParsedIntent(**data)
            except Exception as fallback_error:
                logger.error(f"Fallback parsing also failed: {fallback_error}")
                raise
