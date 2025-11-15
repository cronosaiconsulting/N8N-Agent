"""
Agent C: Human-Readable Planner
Creates a user-friendly plan representation.
"""
from typing import Dict, Any
from langchain.prompts import ChatPromptTemplate
from langchain.output_parsers import PydanticOutputParser
from app.schemas.workflow import NodePlan, HumanReadablePlan
from app.services.llm_client import LLMClient
import logging
import json

logger = logging.getLogger(__name__)


class HumanReadablePlannerAgent:
    """Agent C: Creates human-readable workflow plan."""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
        self.parser = PydanticOutputParser(pydantic_object=HumanReadablePlan)

    async def create_plan(self, node_plan: NodePlan) -> HumanReadablePlan:
        """
        Create a human-readable plan from the node plan.

        Args:
            node_plan: Technical node plan from Agent B

        Returns:
            HumanReadablePlan for display to users
        """
        logger.info("Agent C: Creating human-readable plan")

        template = ChatPromptTemplate.from_messages([
            ("system", """You are a technical writer who explains workflow automation to non-technical users.

Your task is to convert a technical node plan into a clear, friendly explanation.

Guidelines:
- Write a concise summary (2-3 sentences)
- Break down the workflow into sequential steps
- Use simple language, avoid jargon
- Highlight which services will be used
- Estimate complexity (simple, medium, complex)
- Note any potential issues or requirements

{format_instructions}"""),
            ("user", """Create a human-readable plan for this workflow:

Nodes:
{nodes}

Connections:
{connections}

Make it clear and user-friendly.""")
        ])

        # Format node and connection info
        nodes_str = "\n".join([
            f"- {node.id}: {node.type} ({node.role})"
            for node in node_plan.nodes
        ])

        connections_str = "\n".join([
            f"- {edge.from_node} → {edge.to_node}"
            for edge in node_plan.edges
        ])

        messages = template.format_messages(
            nodes=nodes_str,
            connections=connections_str,
            format_instructions=self.parser.get_format_instructions()
        )

        # Get LLM
        llm = self.llm_client.get_chat_model(temperature=0.4)

        # Invoke
        response = await llm.ainvoke(messages)

        # Parse
        try:
            plan = self.parser.parse(response.content)
            logger.info(f"Agent C: Created plan with {len(plan.steps)} steps")
            return plan
        except Exception as e:
            logger.error(f"Failed to parse human-readable plan: {e}")
            # Fallback
            try:
                content = response.content
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()

                data = json.loads(content)
                return HumanReadablePlan(**data)
            except Exception as fallback_error:
                logger.error(f"Fallback parsing failed: {fallback_error}")
                raise
