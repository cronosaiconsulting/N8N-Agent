"""
Agent B: Node & Pattern Selector
Selects appropriate n8n nodes based on parsed intent.
"""
from typing import Dict, Any, List
from langchain.prompts import ChatPromptTemplate
from langchain.output_parsers import PydanticOutputParser
from app.schemas.workflow import ParsedIntent, NodePlan
from app.services.llm_client import LLMClient
from app.services.kb_client import KBClient
import logging
import json

logger = logging.getLogger(__name__)


class NodeSelectorAgent:
    """Agent B: Selects n8n nodes and patterns based on intent."""

    def __init__(self, llm_client: LLMClient, kb_client: KBClient):
        self.llm_client = llm_client
        self.kb_client = kb_client
        self.parser = PydanticOutputParser(pydantic_object=NodePlan)

    async def select_nodes(self, parsed_intent: ParsedIntent) -> NodePlan:
        """
        Select appropriate n8n nodes based on intent.

        Args:
            parsed_intent: Structured intent from Agent A

        Returns:
            NodePlan with selected nodes and connections
        """
        logger.info("Agent B: Selecting nodes and patterns")

        # Retrieve relevant n8n node documentation
        context_docs = await self._retrieve_relevant_docs(parsed_intent)

        # Create prompt
        template = ChatPromptTemplate.from_messages([
            ("system", """You are an expert in n8n workflow automation.
Given a structured intent, select the appropriate n8n nodes and define their connections.

Available n8n node context:
{context}

Guidelines:
- Choose specific n8n node types (e.g., "n8n-nodes-base.httpRequest", "n8n-nodes-base.gmail")
- Define clear roles (trigger, action, condition, transform, etc.)
- Establish logical connections between nodes
- Keep the workflow efficient and maintainable

{format_instructions}"""),
            ("user", """Based on this intent, create a node plan:

Triggers: {triggers}
Actions: {actions}
Conditions: {conditions}
Services: {services}
Data Transformations: {transformations}

Create a comprehensive node plan.""")
        ])

        # Format messages
        messages = template.format_messages(
            context=context_docs,
            triggers=", ".join(parsed_intent.triggers) or "None",
            actions=", ".join(parsed_intent.actions) or "None",
            conditions=", ".join(parsed_intent.conditions) or "None",
            services=", ".join([s.name for s in parsed_intent.services]) or "None",
            transformations=", ".join(parsed_intent.data_transformations) or "None",
            format_instructions=self.parser.get_format_instructions()
        )

        # Get LLM
        llm = self.llm_client.get_chat_model(temperature=0.3)

        # Invoke
        response = await llm.ainvoke(messages)

        # Parse response
        try:
            plan = self.parser.parse(response.content)
            logger.info(f"Agent B: Selected {len(plan.nodes)} nodes")
            return plan
        except Exception as e:
            logger.error(f"Failed to parse node plan: {e}")
            # Fallback parsing
            try:
                content = response.content
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()

                data = json.loads(content)
                return NodePlan(**data)
            except Exception as fallback_error:
                logger.error(f"Fallback parsing failed: {fallback_error}")
                raise

    async def _retrieve_relevant_docs(self, intent: ParsedIntent) -> str:
        """Retrieve relevant n8n documentation from knowledge base."""
        # Build search query from intent
        query_parts = []
        query_parts.extend(intent.triggers)
        query_parts.extend(intent.actions)
        query_parts.extend([s.name for s in intent.services])

        query = " ".join(query_parts[:10])  # Limit to avoid too long query

        # Search knowledge base
        try:
            docs = self.kb_client.search(query, top_k=5)
            context = "\n\n".join([
                f"Node: {doc.get('metadata', {}).get('node_type', 'Unknown')}\n{doc['content']}"
                for doc in docs
            ])
            return context or "No specific documentation found."
        except Exception as e:
            logger.warning(f"KB search failed: {e}")
            return "No documentation available."
