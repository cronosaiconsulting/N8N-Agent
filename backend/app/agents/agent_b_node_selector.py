"""
Agent B: Node & Pattern Selector
Selects appropriate n8n nodes based on parsed intent with template matching.
"""
from typing import Dict, Any, List, Optional
from langchain.prompts import ChatPromptTemplate
from langchain.output_parsers import PydanticOutputParser
from app.schemas.workflow import ParsedIntent, NodePlan
from app.services.llm_client import LLMClient
from app.services.kb_client import KBClient
from app.templates.template_loader import load_all_templates
from app.templates.template_matcher import TemplateMatcher
import logging
import json

logger = logging.getLogger(__name__)


class NodeSelectorAgent:
    """Agent B: Selects n8n nodes and patterns based on intent with template matching."""

    def __init__(self, llm_client: LLMClient, kb_client: KBClient):
        self.llm_client = llm_client
        self.kb_client = kb_client
        self.parser = PydanticOutputParser(pydantic_object=NodePlan)

        # Load templates
        try:
            templates = load_all_templates()
            self.template_matcher = TemplateMatcher(templates)
            logger.info(f"Loaded {len(templates)} workflow templates")
        except Exception as e:
            logger.warning(f"Failed to load templates: {e}")
            self.template_matcher = TemplateMatcher([])

    async def select_nodes(
        self, parsed_intent: ParsedIntent, use_templates: bool = True
    ) -> Dict[str, Any]:
        """
        Select appropriate n8n nodes based on intent with optional template matching.

        Args:
            parsed_intent: Structured intent from Agent A
            use_templates: Whether to try template matching first

        Returns:
            Dict with:
            - node_plan: NodePlan object
            - template_used: Optional template info
            - template_confidence: Match score if template used
        """
        logger.info("Agent B: Selecting nodes and patterns")

        template_info = None
        template_confidence = 0.0

        # Try template matching first
        if use_templates and self.template_matcher.templates:
            match_result = self.template_matcher.find_best_match(
                parsed_intent, threshold=0.6
            )

            if match_result:
                template, confidence = match_result
                logger.info(
                    f"Found matching template: {template.name} "
                    f"(confidence: {confidence:.2f})"
                )

                # If confidence is high, use template as base
                if confidence >= 0.75:
                    # Extract node plan from template
                    plan = self._extract_plan_from_template(template)
                    return {
                        "node_plan": plan,
                        "template_used": template.name,
                        "template_confidence": confidence,
                        "customization_needed": template.customization_points
                    }

                # Medium confidence: use template as reference
                template_info = {
                    "name": template.name,
                    "confidence": confidence,
                    "description": template.description
                }

        # Generate node plan with LLM (with optional template context)
        context_docs = await self._retrieve_relevant_docs(parsed_intent)

        # Add template context if available
        template_context = ""
        if template_info:
            template_context = f"""

Reference Template (confidence: {template_info['confidence']:.2f}):
Name: {template_info['name']}
Description: {template_info['description']}

Consider this template as inspiration but adapt to the specific requirements."""

        # Create prompt
        template_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert in n8n workflow automation.
Given a structured intent, select the appropriate n8n nodes and define their connections.

Available n8n node context:
{context}{template_context}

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
        messages = template_prompt.format_messages(
            context=context_docs,
            template_context=template_context,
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

            return {
                "node_plan": plan,
                "template_used": template_info['name'] if template_info else None,
                "template_confidence": template_info['confidence'] if template_info else 0.0,
                "customization_needed": []
            }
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
                plan = NodePlan(**data)

                return {
                    "node_plan": plan,
                    "template_used": None,
                    "template_confidence": 0.0,
                    "customization_needed": []
                }
            except Exception as fallback_error:
                logger.error(f"Fallback parsing failed: {fallback_error}")
                raise

    def _extract_plan_from_template(self, template) -> NodePlan:
        """Extract a NodePlan from a workflow template."""
        workflow = template.template_json

        # Extract nodes
        nodes = []
        for node in workflow.get("nodes", []):
            nodes.append({
                "id": node["id"],
                "type": node["type"],
                "role": self._infer_node_role(node),
                "operation": node.get("parameters", {}).get("operation")
            })

        # Extract edges from connections
        edges = []
        connections = workflow.get("connections", {})
        for source, outputs in connections.items():
            for output_type, conn_lists in outputs.items():
                for conn_list in conn_lists:
                    for conn in conn_list:
                        edges.append({
                            "from": source,
                            "to": conn["node"],
                            "output": output_type
                        })

        return NodePlan(nodes=nodes, edges=edges, description=template.description)

    def _infer_node_role(self, node: Dict[str, Any]) -> str:
        """Infer the role of a node from its type."""
        node_type = node.get("type", "")

        if "trigger" in node_type.lower():
            return "trigger"
        elif "code" in node_type.lower() or "function" in node_type.lower():
            return "transform"
        elif "if" in node_type.lower() or "switch" in node_type.lower():
            return "condition"
        else:
            return "action"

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
