"""
Agent E: Node Parameter Filler
Fills in detailed parameters for each node.
"""
from typing import Dict, Any
from langchain.prompts import ChatPromptTemplate
from app.schemas.workflow import WorkflowSkeleton, ParsedIntent
from app.services.llm_client import LLMClient
from app.services.kb_client import KBClient
import logging
import json

logger = logging.getLogger(__name__)


class ParameterFillerAgent:
    """Agent E: Fills node parameters in workflow skeleton."""

    def __init__(self, llm_client: LLMClient, kb_client: KBClient):
        self.llm_client = llm_client
        self.kb_client = kb_client

    async def fill_parameters(
        self,
        skeleton: WorkflowSkeleton,
        intent: ParsedIntent
    ) -> WorkflowSkeleton:
        """
        Fill in detailed parameters for each node.

        Args:
            skeleton: Workflow skeleton from Agent D
            intent: Original parsed intent for context

        Returns:
            WorkflowSkeleton with filled parameters
        """
        logger.info("Agent E: Filling node parameters")

        # Process each node
        for i, node in enumerate(skeleton.nodes):
            filled_params = await self._fill_node_parameters(node, intent, skeleton)
            skeleton.nodes[i].parameters = filled_params

        logger.info("Agent E: Completed parameter filling")
        return skeleton

    async def _fill_node_parameters(
        self,
        node: Any,
        intent: ParsedIntent,
        workflow: WorkflowSkeleton
    ) -> Dict[str, Any]:
        """Fill parameters for a single node."""

        # Get node documentation
        docs = await self._get_node_documentation(node.type)

        template = ChatPromptTemplate.from_messages([
            ("system", """You are an n8n workflow expert. Fill in the parameters for a specific node.

Node Documentation:
{docs}

Guidelines:
- Set all required parameters
- Use credential references by name (not actual credentials)
- Use template expressions for data from previous nodes (e.g., {{{{ $json["field"] }}}})
- Set reasonable defaults where appropriate
- For HTTP requests, use placeholder URLs if not specified
- For credentials, use names like "gmail_account" or "slack_api"

Output ONLY a JSON object with the parameters."""),
            ("user", """Fill parameters for this node:

Node ID: {node_id}
Node Type: {node_type}
Node Name: {node_name}

Current Parameters: {current_params}

Workflow Context:
- Intent: {intent_summary}
- Previous Nodes: {prev_nodes}

Return a JSON object with all necessary parameters.""")
        ])

        intent_summary = f"Triggers: {intent.triggers}, Actions: {intent.actions}"
        prev_nodes = [n.name for n in workflow.nodes if n.id != node.id]

        messages = template.format_messages(
            docs=docs,
            node_id=node.id,
            node_type=node.type,
            node_name=node.name,
            current_params=json.dumps(node.parameters, indent=2),
            intent_summary=intent_summary,
            prev_nodes=", ".join(prev_nodes[:5])
        )

        llm = self.llm_client.get_chat_model(temperature=0.2, max_tokens=2000)
        response = await llm.ainvoke(messages)

        # Parse parameters
        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            params = json.loads(content)
            return params
        except Exception as e:
            logger.warning(f"Failed to parse parameters for {node.name}: {e}")
            return node.parameters  # Return original if parsing fails

    async def _get_node_documentation(self, node_type: str) -> str:
        """Get documentation for a specific node type."""
        try:
            docs = self.kb_client.search(f"node type {node_type}", top_k=2)
            return "\n\n".join([doc["content"] for doc in docs])
        except Exception:
            return f"Node type: {node_type} (no additional documentation)"
