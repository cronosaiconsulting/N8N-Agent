"""
Agent D: Workflow Skeleton Generator
Generates minimal valid n8n workflow JSON.
"""
from typing import Dict, Any
from langchain.prompts import ChatPromptTemplate
from langchain.output_parsers import PydanticOutputParser
from app.schemas.workflow import NodePlan, WorkflowSkeleton
from app.services.llm_client import LLMClient
from app.services.kb_client import KBClient
import logging
import json

logger = logging.getLogger(__name__)


class SkeletonGeneratorAgent:
    """Agent D: Generates n8n workflow skeleton."""

    def __init__(self, llm_client: LLMClient, kb_client: KBClient):
        self.llm_client = llm_client
        self.kb_client = kb_client
        self.parser = PydanticOutputParser(pydantic_object=WorkflowSkeleton)

    async def generate_skeleton(
        self,
        node_plan: NodePlan,
        workflow_name: str = "AI Generated Workflow"
    ) -> WorkflowSkeleton:
        """
        Generate workflow skeleton from node plan.

        Args:
            node_plan: Node plan from Agent B
            workflow_name: Name for the workflow

        Returns:
            WorkflowSkeleton with basic structure
        """
        logger.info("Agent D: Generating workflow skeleton")

        # Retrieve node documentation
        context = await self._get_node_docs(node_plan)

        template = ChatPromptTemplate.from_messages([
            ("system", """You are an n8n workflow expert. Create a valid n8n workflow JSON skeleton.

n8n Node Documentation:
{context}

Requirements:
- Each node must have: id, name, type, typeVersion, position, parameters
- Connections must reference valid node IDs
- Use proper n8n node type names (e.g., "n8n-nodes-base.start")
- Set minimal required parameters (others will be filled later)
- Position nodes in a logical layout (x, y coordinates)

Output ONLY valid JSON that matches the n8n workflow format.

{format_instructions}"""),
            ("user", """Create a workflow skeleton:

Name: {workflow_name}

Nodes:
{nodes}

Connections:
{connections}

Generate the complete n8n workflow JSON structure.""")
        ])

        nodes_str = "\n".join([
            f"- ID: {node.id}, Type: {node.type}, Role: {node.role}"
            for node in node_plan.nodes
        ])

        connections_str = "\n".join([
            f"- {edge.from_node} → {edge.to_node}"
            for edge in node_plan.edges
        ])

        messages = template.format_messages(
            context=context,
            workflow_name=workflow_name,
            nodes=nodes_str,
            connections=connections_str,
            format_instructions=self.parser.get_format_instructions()
        )

        # Get LLM
        llm = self.llm_client.get_chat_model(temperature=0.1, max_tokens=4000)

        # Invoke
        response = await llm.ainvoke(messages)

        # Parse
        try:
            skeleton = self.parser.parse(response.content)
            logger.info(f"Agent D: Generated skeleton with {len(skeleton.nodes)} nodes")
            return skeleton
        except Exception as e:
            logger.error(f"Failed to parse skeleton: {e}")
            logger.debug(f"Raw response: {response.content[:500]}")
            # Fallback
            try:
                content = response.content
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()

                data = json.loads(content)
                return WorkflowSkeleton(**data)
            except Exception as fallback_error:
                logger.error(f"Fallback parsing failed: {fallback_error}")
                raise

    async def _get_node_docs(self, node_plan: NodePlan) -> str:
        """Retrieve documentation for specific node types."""
        node_types = [node.type for node in node_plan.nodes]
        query = " ".join(node_types)

        try:
            docs = self.kb_client.search(query, top_k=3)
            return "\n\n".join([doc["content"] for doc in docs])
        except Exception as e:
            logger.warning(f"Failed to retrieve node docs: {e}")
            return "No documentation available."
