"""Template library for common n8n workflow patterns."""
from .template_matcher import TemplateMatcher, match_template
from .template_loader import TemplateLoader, load_all_templates

__all__ = [
    "TemplateMatcher",
    "match_template",
    "TemplateLoader",
    "load_all_templates",
]
