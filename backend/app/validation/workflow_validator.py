"""
Validates n8n workflow JSON structure.
"""
from typing import Dict, Any, List, Tuple
from app.schemas.workflow import WorkflowSkeleton
import logging

logger = logging.getLogger(__name__)


class WorkflowValidator:
    """Validates n8n workflow JSON."""

    def validate(self, workflow: WorkflowSkeleton) -> Tuple[bool, List[str]]:
        """
        Validate a workflow.

        Args:
            workflow: WorkflowSkeleton to validate

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Check required top-level fields
        if not workflow.name:
            errors.append("Workflow name is required")

        if not workflow.nodes or len(workflow.nodes) == 0:
            errors.append("Workflow must have at least one node")

        # Validate nodes
        node_ids = set()
        for node in workflow.nodes:
            # Check required node fields
            if not node.id:
                errors.append("Node missing ID")
            else:
                if node.id in node_ids:
                    errors.append(f"Duplicate node ID: {node.id}")
                node_ids.add(node.id)

            if not node.name:
                errors.append(f"Node {node.id} missing name")

            if not node.type:
                errors.append(f"Node {node.id} missing type")

            # Validate position
            if not node.position or len(node.position) != 2:
                errors.append(f"Node {node.id} has invalid position (must be [x, y])")

            # Check parameters is a dict
            if not isinstance(node.parameters, dict):
                errors.append(f"Node {node.id} parameters must be a dictionary")

        # Validate connections
        if workflow.connections:
            for source_node, outputs in workflow.connections.items():
                if source_node not in node_ids:
                    errors.append(
                        f"Connection references non-existent source node: {source_node}"
                    )

                for output_type, connection_lists in outputs.items():
                    for connection_list in connection_lists:
                        for conn in connection_list:
                            if conn.node not in node_ids:
                                errors.append(
                                    f"Connection from {source_node} references "
                                    f"non-existent target node: {conn.node}"
                                )

        is_valid = len(errors) == 0

        if is_valid:
            logger.info("Workflow validation passed")
        else:
            logger.warning(f"Workflow validation failed with {len(errors)} errors")

        return is_valid, errors

    def validate_dict(self, workflow_dict: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate a workflow from dict.

        Args:
            workflow_dict: Workflow as dictionary

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        try:
            workflow = WorkflowSkeleton(**workflow_dict)
            return self.validate(workflow)
        except Exception as e:
            return False, [f"Invalid workflow structure: {str(e)}"]


def validate_workflow(workflow: WorkflowSkeleton) -> Tuple[bool, List[str]]:
    """
    Convenience function to validate a workflow.

    Args:
        workflow: WorkflowSkeleton to validate

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    validator = WorkflowValidator()
    return validator.validate(workflow)
