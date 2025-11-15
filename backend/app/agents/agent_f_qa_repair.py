"""
Agent F: QA / Repair Agent
Validates and repairs workflow JSON.
"""
from typing import Dict, Any, List
from langchain.prompts import ChatPromptTemplate
from app.schemas.workflow import WorkflowSkeleton
from app.services.llm_client import LLMClient
import logging
import json

logger = logging.getLogger(__name__)


class QARepairAgent:
    """Agent F: Quality assurance and repair for workflows."""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
        self.max_repair_attempts = 3

    async def repair(
        self,
        workflow: WorkflowSkeleton,
        validation_errors: List[str],
        attempt: int = 1
    ) -> WorkflowSkeleton:
        """
        Repair a workflow based on validation errors.

        Args:
            workflow: The workflow with issues
            validation_errors: List of validation error messages
            attempt: Current repair attempt number

        Returns:
            Repaired WorkflowSkeleton
        """
        if attempt > self.max_repair_attempts:
            logger.error(f"Max repair attempts ({self.max_repair_attempts}) exceeded")
            raise ValueError("Unable to repair workflow after maximum attempts")

        logger.info(f"Agent F: Attempting repair (attempt {attempt})")

        template = ChatPromptTemplate.from_messages([
            ("system", """You are an n8n workflow debugging expert.
Your task is to fix validation errors in a workflow JSON.

Common issues:
- Missing required fields
- Invalid node ID references in connections
- Incorrect parameter types
- Missing or invalid node types
- Malformed JSON structure

Fix ALL errors and return the complete corrected workflow JSON.

Output ONLY valid JSON in the n8n workflow format."""),
            ("user", """Fix this workflow:

Current Workflow:
{workflow_json}

Validation Errors:
{errors}

Return the complete corrected workflow JSON.""")
        ])

        workflow_json = json.dumps(workflow.model_dump(), indent=2)
        errors_str = "\n".join([f"- {err}" for err in validation_errors])

        messages = template.format_messages(
            workflow_json=workflow_json,
            errors=errors_str
        )

        llm = self.llm_client.get_chat_model(temperature=0.1, max_tokens=4000)
        response = await llm.ainvoke(messages)

        # Parse repaired workflow
        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            data = json.loads(content)
            repaired = WorkflowSkeleton(**data)
            logger.info("Agent F: Successfully repaired workflow")
            return repaired

        except Exception as e:
            logger.error(f"Failed to parse repaired workflow: {e}")
            raise

    async def validate_and_suggest(
        self,
        workflow: WorkflowSkeleton
    ) -> Dict[str, Any]:
        """
        Validate workflow and suggest improvements (even if no errors).

        Args:
            workflow: The workflow to validate

        Returns:
            Dict with validation results and suggestions
        """
        template = ChatPromptTemplate.from_messages([
            ("system", """You are an n8n workflow quality reviewer.
Analyze the workflow and provide:
1. Validation status (valid/invalid)
2. List of errors (if any)
3. List of warnings (best practice violations)
4. Suggestions for improvement

Return a JSON object with these fields:
{
  "is_valid": boolean,
  "errors": [list of error strings],
  "warnings": [list of warning strings],
  "suggestions": [list of improvement suggestions]
}"""),
            ("user", """Review this workflow:

{workflow_json}

Provide your analysis.""")
        ])

        workflow_json = json.dumps(workflow.model_dump(), indent=2)
        messages = template.format_messages(workflow_json=workflow_json)

        llm = self.llm_client.get_chat_model(temperature=0.2)
        response = await llm.ainvoke(messages)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            result = json.loads(content)
            return result
        except Exception as e:
            logger.warning(f"Failed to parse validation response: {e}")
            return {
                "is_valid": True,
                "errors": [],
                "warnings": [],
                "suggestions": []
            }
