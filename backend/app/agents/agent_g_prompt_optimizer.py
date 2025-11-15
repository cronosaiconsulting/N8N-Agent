"""
Agent G: Prompt Optimizer
Refines user prompts for better workflow generation.
"""
from typing import Dict, Any
from langchain.prompts import ChatPromptTemplate
from app.services.llm_client import LLMClient
import logging
import json

logger = logging.getLogger(__name__)


class PromptOptimizerAgent:
    """Agent G: Optimizes user prompts for better results."""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    async def optimize(
        self, user_prompt: str, recipe_type: str = None
    ) -> Dict[str, Any]:
        """
        Optimize a user prompt for better workflow generation.

        Args:
            user_prompt: Original user prompt
            recipe_type: Optional recipe type hint

        Returns:
            Dict with:
            - optimized_prompt: str - Enhanced prompt
            - clarifications: List[str] - Questions/assumptions made
            - confidence: float - Confidence in understanding (0-1)
        """
        logger.info("Agent G: Optimizing user prompt")

        template = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at understanding workflow automation requirements.

Your task is to transform vague user requests into clear, detailed automation specifications.

Guidelines:
1. Identify missing details (trigger timing, specific services, data formats)
2. Make reasonable assumptions based on common patterns
3. Clarify ambiguities
4. Add context that will help downstream agents
5. Keep the user's core intent intact

Output a JSON object with:
{{
  "optimized_prompt": "Clear, detailed workflow description",
  "clarifications": ["assumption 1", "assumption 2", ...],
  "confidence": 0.0-1.0,
  "key_requirements": ["req1", "req2", ...],
  "suggested_recipe_type": "category_name"
}}

Examples:
- Input: "send email daily"
  Output: {{
    "optimized_prompt": "Create a workflow that triggers every day at 9 AM UTC, fetches new items from a data source (to be specified), and sends a summary email to a recipient using an email service. Include error handling for email failures.",
    "clarifications": [
      "Assumed 9 AM UTC as default time (user should specify)",
      "Assumed email service needs to be configured",
      "Assumed summary format is needed"
    ],
    "confidence": 0.6,
    "key_requirements": ["daily schedule", "data fetching", "email sending"],
    "suggested_recipe_type": "email_automation"
  }}

- Input: "notify slack when gmail receives invoice"
  Output: {{
    "optimized_prompt": "Create a workflow that monitors Gmail for new emails containing 'invoice' in the subject line or body, extracts key information (sender, amount if present), and sends a formatted notification to a specified Slack channel. Include retry logic for Slack API failures.",
    "clarifications": [
      "Will monitor for keyword 'invoice' in subject or body",
      "Slack channel needs to be specified",
      "Gmail and Slack credentials required"
    ],
    "confidence": 0.85,
    "key_requirements": ["gmail monitoring", "invoice detection", "slack notification"],
    "suggested_recipe_type": "notification"
  }}"""),
            ("user", """Optimize this workflow request:

User Request: {user_prompt}
Recipe Type Hint: {recipe_type}

Provide the optimized prompt and analysis as JSON.""")
        ])

        messages = template.format_messages(
            user_prompt=user_prompt,
            recipe_type=recipe_type or "Not specified"
        )

        # Use lower temperature for consistent optimization
        llm = self.llm_client.get_chat_model(temperature=0.3)
        response = await llm.ainvoke(messages)

        # Parse response
        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            result = json.loads(content)

            logger.info(
                f"Agent G: Optimized prompt with confidence {result.get('confidence', 0):.2f}"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to parse optimization result: {e}")
            logger.debug(f"Raw response: {response.content}")

            # Fallback: return original prompt
            return {
                "optimized_prompt": user_prompt,
                "clarifications": ["Unable to optimize prompt automatically"],
                "confidence": 0.5,
                "key_requirements": [],
                "suggested_recipe_type": recipe_type or "general"
            }

    async def suggest_improvements(self, user_prompt: str) -> Dict[str, Any]:
        """
        Suggest improvements to a prompt without full optimization.

        Args:
            user_prompt: User's prompt

        Returns:
            Dict with suggestions for improvement
        """
        template = ChatPromptTemplate.from_messages([
            ("system", """You are a workflow automation consultant.

Analyze the user's request and suggest improvements to make it more specific and actionable.

Return JSON with:
{{
  "missing_details": ["what's missing"],
  "ambiguities": ["what's unclear"],
  "suggestions": ["how to improve"]
}}"""),
            ("user", """Analyze this workflow request:

{user_prompt}

What's missing or unclear?""")
        ])

        messages = template.format_messages(user_prompt=user_prompt)
        llm = self.llm_client.get_chat_model(temperature=0.2)
        response = await llm.ainvoke(messages)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            return json.loads(content)
        except Exception as e:
            logger.warning(f"Failed to parse suggestions: {e}")
            return {
                "missing_details": [],
                "ambiguities": [],
                "suggestions": []
            }
