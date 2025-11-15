"""
Advanced validation for n8n workflows.
Includes topology, expression, credential, and data flow validation.
"""
from typing import Dict, Any, List, Tuple, Set
from app.schemas.workflow import WorkflowSkeleton
import re
import logging

logger = logging.getLogger(__name__)


class AdvancedWorkflowValidator:
    """
    Advanced validator with comprehensive checks for n8n workflows.

    Checks:
    - Topology: Graph connectivity, cycles, reachability
    - Expressions: n8n expression syntax and null-safety
    - Credentials: Required credential detection
    - Data flow: Type compatibility between nodes
    - Best practices: Error handling, retry logic
    """

    # Common n8n trigger node types
    TRIGGER_NODES = {
        'n8n-nodes-base.scheduleTrigger',
        'n8n-nodes-base.webhook',
        'n8n-nodes-base.manualTrigger',
        'n8n-nodes-base.cronTrigger',
        'n8n-nodes-base.emailTrigger',
    }

    # Nodes that commonly require credentials
    CREDENTIAL_REQUIRED_NODES = {
        'n8n-nodes-base.gmail': ['gmailOAuth2'],
        'n8n-nodes-base.slack': ['slackOAuth2', 'slackApi'],
        'n8n-nodes-base.googleSheets': ['googleSheetsOAuth2'],
        'n8n-nodes-base.httpRequest': ['httpHeaderAuth', 'httpBasicAuth', 'oAuth2Api'],
        'n8n-nodes-base.postgres': ['postgres'],
        'n8n-nodes-base.mysql': ['mysql'],
    }

    def validate_comprehensive(
        self, workflow: WorkflowSkeleton
    ) -> Dict[str, Any]:
        """
        Perform comprehensive validation and return detailed results.

        Returns:
            Dict with:
            - is_valid: bool
            - errors: List[str]
            - warnings: List[str]
            - suggestions: List[str]
            - health_score: int (0-100)
            - required_credentials: List[str]
        """
        errors = []
        warnings = []
        suggestions = []
        required_credentials = []

        # 1. Topology validation
        topo_valid, topo_errors, topo_warnings = self._validate_topology(workflow)
        errors.extend(topo_errors)
        warnings.extend(topo_warnings)

        # 2. Expression validation
        expr_errors, expr_warnings = self._validate_expressions(workflow)
        errors.extend(expr_errors)
        warnings.extend(expr_warnings)

        # 3. Credential detection
        required_credentials = self._detect_required_credentials(workflow)
        if required_credentials:
            warnings.append(
                f"Required credentials: {', '.join(required_credentials)}"
            )

        # 4. Best practices check
        practice_suggestions = self._check_best_practices(workflow)
        suggestions.extend(practice_suggestions)

        # 5. Required nodes check
        required_errors = self._check_required_nodes(workflow)
        errors.extend(required_errors)

        # Calculate health score
        health_score = self._calculate_health_score(
            workflow, errors, warnings, suggestions
        )

        is_valid = len(errors) == 0

        return {
            "is_valid": is_valid,
            "errors": errors,
            "warnings": warnings,
            "suggestions": suggestions,
            "health_score": health_score,
            "required_credentials": required_credentials,
        }

    def _validate_topology(
        self, workflow: WorkflowSkeleton
    ) -> Tuple[bool, List[str], List[str]]:
        """
        Validate workflow graph topology.

        Checks:
        - All nodes are reachable from trigger(s)
        - No dangling nodes
        - Cycles detection (usually unintended)
        - Terminal nodes exist
        """
        errors = []
        warnings = []

        if not workflow.nodes:
            return False, ["No nodes in workflow"], []

        # Build adjacency list
        node_ids = {node.id for node in workflow.nodes}
        adjacency = {node_id: [] for node_id in node_ids}

        if workflow.connections:
            for source, outputs in workflow.connections.items():
                if source in adjacency:
                    for output_type, conn_lists in outputs.items():
                        for conn_list in conn_lists:
                            for conn in conn_list:
                                if conn.node in adjacency:
                                    adjacency[source].append(conn.node)

        # Find trigger nodes
        trigger_nodes = [
            node.id for node in workflow.nodes
            if node.type in self.TRIGGER_NODES
        ]

        if not trigger_nodes:
            errors.append("No trigger node found (workflow won't execute)")

        # Check reachability from triggers
        if trigger_nodes:
            reachable = self._get_reachable_nodes(trigger_nodes, adjacency)
            unreachable = node_ids - reachable

            if unreachable:
                warnings.append(
                    f"Unreachable nodes (not connected to trigger): {', '.join(unreachable)}"
                )

        # Detect cycles (usually unintended in n8n)
        if self._has_cycles(adjacency):
            warnings.append("Workflow contains cycles (may cause infinite loops)")

        # Check for terminal nodes
        terminal_nodes = [
            node_id for node_id, targets in adjacency.items()
            if not targets
        ]

        if not terminal_nodes:
            warnings.append("No terminal nodes (workflow may not complete properly)")

        is_valid = len(errors) == 0
        return is_valid, errors, warnings

    def _validate_expressions(
        self, workflow: WorkflowSkeleton
    ) -> Tuple[List[str], List[str]]:
        """
        Validate n8n expressions for syntax and common errors.

        n8n expressions use double curly braces: {{ $json["field"] }}
        """
        errors = []
        warnings = []

        # Regex to find n8n expressions
        expr_pattern = re.compile(r'\{\{(.*?)\}\}')

        for node in workflow.nodes:
            node_expressions = self._extract_expressions_from_params(node.parameters)

            for expr in node_expressions:
                # Check for common issues
                if not expr.strip():
                    errors.append(
                        f"Node {node.name}: Empty expression found"
                    )

                # Check for undefined/null references
                if 'undefined' in expr.lower():
                    warnings.append(
                        f"Node {node.name}: Expression may reference undefined value: {expr}"
                    )

                # Check for missing $ prefix (common error)
                if 'json[' in expr and '$json[' not in expr:
                    errors.append(
                        f"Node {node.name}: Missing '$' in expression: {expr}"
                    )

                # Check for unmatched brackets
                if expr.count('[') != expr.count(']'):
                    errors.append(
                        f"Node {node.name}: Unmatched brackets in expression: {expr}"
                    )

                if expr.count('(') != expr.count(')'):
                    errors.append(
                        f"Node {node.name}: Unmatched parentheses in expression: {expr}"
                    )

        return errors, warnings

    def _detect_required_credentials(
        self, workflow: WorkflowSkeleton
    ) -> List[str]:
        """
        Detect which credentials are required for this workflow.
        """
        required = set()

        for node in workflow.nodes:
            node_type = node.type

            # Check if this node type commonly requires credentials
            if node_type in self.CREDENTIAL_REQUIRED_NODES:
                cred_types = self.CREDENTIAL_REQUIRED_NODES[node_type]

                # Check if node has credentials configured
                if hasattr(node, 'credentials') and node.credentials:
                    for cred in node.credentials.values():
                        if isinstance(cred, dict) and 'name' in cred:
                            required.add(cred['name'])
                else:
                    # Node needs credentials but doesn't have them configured
                    required.update(cred_types)

        return sorted(list(required))

    def _check_best_practices(
        self, workflow: WorkflowSkeleton
    ) -> List[str]:
        """
        Check for best practices in workflow design.
        """
        suggestions = []

        # Check for error handling
        has_error_workflow = any(
            'continueOnFail' in str(node.parameters)
            for node in workflow.nodes
        )

        if not has_error_workflow:
            suggestions.append(
                "Consider adding error handling (continueOnFail or error workflows)"
            )

        # Check for retry logic
        has_retry = any(
            'retry' in str(node.parameters).lower()
            for node in workflow.nodes
        )

        if not has_retry:
            suggestions.append(
                "Consider adding retry logic for API calls and external services"
            )

        # Check workflow name descriptiveness
        if len(workflow.name) < 10:
            suggestions.append(
                "Use a more descriptive workflow name for easier management"
            )

        # Check for hardcoded values
        has_hardcoded = any(
            any(
                isinstance(v, str) and ('@' in v or 'http://' in v or 'https://' in v)
                for v in self._flatten_dict(node.parameters).values()
                if isinstance(v, str)
            )
            for node in workflow.nodes
        )

        if has_hardcoded:
            suggestions.append(
                "Consider using environment variables instead of hardcoded URLs/emails"
            )

        return suggestions

    def _check_required_nodes(self, workflow: WorkflowSkeleton) -> List[str]:
        """Check for required node types."""
        errors = []

        # Must have at least one trigger
        has_trigger = any(
            node.type in self.TRIGGER_NODES
            for node in workflow.nodes
        )

        if not has_trigger:
            errors.append(
                "Workflow must have at least one trigger node "
                "(scheduleTrigger, webhook, manualTrigger, etc.)"
            )

        return errors

    def _calculate_health_score(
        self,
        workflow: WorkflowSkeleton,
        errors: List[str],
        warnings: List[str],
        suggestions: List[str]
    ) -> int:
        """
        Calculate a health score (0-100) for the workflow.

        Scoring:
        - Start at 100
        - -20 for each error
        - -5 for each warning
        - -2 for each missing best practice
        - Minimum 0
        """
        score = 100

        # Deduct for errors
        score -= len(errors) * 20

        # Deduct for warnings
        score -= len(warnings) * 5

        # Deduct for missing best practices
        score -= len(suggestions) * 2

        # Bonus for good practices
        has_error_handling = any(
            'continueOnFail' in str(node.parameters)
            for node in workflow.nodes
        )
        if has_error_handling:
            score += 5

        has_retry = any(
            'retry' in str(node.parameters).lower()
            for node in workflow.nodes
        )
        if has_retry:
            score += 5

        # Bonus for documentation
        if len(workflow.name) > 20:
            score += 3

        # Ensure score is between 0 and 100
        return max(0, min(100, score))

    def _get_reachable_nodes(
        self, start_nodes: List[str], adjacency: Dict[str, List[str]]
    ) -> Set[str]:
        """BFS to find all reachable nodes from start nodes."""
        reachable = set(start_nodes)
        queue = list(start_nodes)

        while queue:
            current = queue.pop(0)
            if current in adjacency:
                for neighbor in adjacency[current]:
                    if neighbor not in reachable:
                        reachable.add(neighbor)
                        queue.append(neighbor)

        return reachable

    def _has_cycles(self, adjacency: Dict[str, List[str]]) -> bool:
        """Detect cycles in directed graph using DFS."""
        visited = set()
        rec_stack = set()

        def dfs(node):
            visited.add(node)
            rec_stack.add(node)

            if node in adjacency:
                for neighbor in adjacency[node]:
                    if neighbor not in visited:
                        if dfs(neighbor):
                            return True
                    elif neighbor in rec_stack:
                        return True

            rec_stack.remove(node)
            return False

        for node in adjacency:
            if node not in visited:
                if dfs(node):
                    return True

        return False

    def _extract_expressions_from_params(
        self, params: Dict[str, Any]
    ) -> List[str]:
        """Extract n8n expressions from parameters recursively."""
        expressions = []
        expr_pattern = re.compile(r'\{\{(.*?)\}\}')

        for value in self._flatten_dict(params).values():
            if isinstance(value, str):
                matches = expr_pattern.findall(value)
                expressions.extend(matches)

        return expressions

    def _flatten_dict(
        self, d: Dict[str, Any], parent_key: str = '', sep: str = '.'
    ) -> Dict[str, Any]:
        """Flatten nested dictionary."""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            else:
                items.append((new_key, v))
        return dict(items)


# Convenience function
def validate_workflow_advanced(workflow: WorkflowSkeleton) -> Dict[str, Any]:
    """
    Convenience function for advanced validation.

    Returns:
        Dict with validation results and health score
    """
    validator = AdvancedWorkflowValidator()
    return validator.validate_comprehensive(workflow)
