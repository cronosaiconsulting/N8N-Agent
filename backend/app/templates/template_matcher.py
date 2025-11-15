"""
Template matching for n8n workflows.
Matches user intent to pre-built workflow templates.
"""
from typing import List, Dict, Any, Optional, Tuple
from app.schemas.workflow import ParsedIntent
import logging

logger = logging.getLogger(__name__)


class WorkflowTemplate:
    """Represents a workflow template."""

    def __init__(
        self,
        id: str,
        name: str,
        description: str,
        category: str,
        tags: List[str],
        triggers: List[str],
        actions: List[str],
        services: List[str],
        template_json: Dict[str, Any],
        customization_points: List[str] = None,
    ):
        self.id = id
        self.name = name
        self.description = description
        self.category = category
        self.tags = tags
        self.triggers = triggers
        self.actions = actions
        self.services = services
        self.template_json = template_json
        self.customization_points = customization_points or []

    def match_score(self, intent: ParsedIntent) -> float:
        """
        Calculate how well this template matches the intent.

        Returns:
            Score from 0.0 to 1.0
        """
        score = 0.0
        max_score = 0.0

        # Match triggers
        if intent.triggers and self.triggers:
            max_score += 0.3
            trigger_match = len(
                set(intent.triggers) & set(self.triggers)
            ) / len(intent.triggers)
            score += 0.3 * trigger_match

        # Match actions
        if intent.actions and self.actions:
            max_score += 0.4
            action_match = len(
                set(intent.actions) & set(self.actions)
            ) / len(intent.actions)
            score += 0.4 * action_match

        # Match services
        if intent.services and self.services:
            max_score += 0.3
            intent_services = [s.name.lower() for s in intent.services]
            template_services = [s.lower() for s in self.services]
            service_match = len(
                set(intent_services) & set(template_services)
            ) / len(intent_services)
            score += 0.3 * service_match

        # Normalize score
        if max_score > 0:
            score = score / max_score

        return score


class TemplateMatcher:
    """Matches user intent to workflow templates."""

    def __init__(self, templates: List[WorkflowTemplate] = None):
        self.templates = templates or []

    def add_template(self, template: WorkflowTemplate):
        """Add a template to the library."""
        self.templates.append(template)

    def find_best_match(
        self, intent: ParsedIntent, threshold: float = 0.5
    ) -> Optional[Tuple[WorkflowTemplate, float]]:
        """
        Find the best matching template for the given intent.

        Args:
            intent: Parsed user intent
            threshold: Minimum match score (0.0 to 1.0)

        Returns:
            Tuple of (template, score) or None if no match above threshold
        """
        if not self.templates:
            return None

        best_template = None
        best_score = 0.0

        for template in self.templates:
            score = template.match_score(intent)
            if score > best_score and score >= threshold:
                best_score = score
                best_template = template

        if best_template:
            logger.info(
                f"Found template match: {best_template.name} (score: {best_score:.2f})"
            )
            return (best_template, best_score)

        return None

    def find_top_matches(
        self, intent: ParsedIntent, top_k: int = 3, threshold: float = 0.3
    ) -> List[Tuple[WorkflowTemplate, float]]:
        """
        Find the top K matching templates.

        Args:
            intent: Parsed user intent
            top_k: Number of matches to return
            threshold: Minimum match score

        Returns:
            List of (template, score) tuples, sorted by score descending
        """
        if not self.templates:
            return []

        matches = []
        for template in self.templates:
            score = template.match_score(intent)
            if score >= threshold:
                matches.append((template, score))

        # Sort by score descending
        matches.sort(key=lambda x: x[1], reverse=True)

        return matches[:top_k]


# Convenience function
def match_template(
    intent: ParsedIntent, templates: List[WorkflowTemplate] = None
) -> Optional[Tuple[WorkflowTemplate, float]]:
    """
    Convenience function to find best template match.

    Args:
        intent: Parsed user intent
        templates: List of templates to match against

    Returns:
        Tuple of (template, score) or None
    """
    matcher = TemplateMatcher(templates)
    return matcher.find_best_match(intent)
