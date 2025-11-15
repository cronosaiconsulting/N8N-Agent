"""
Template loader for n8n workflow templates.
Loads templates from JSON files or database.
"""
from typing import List, Dict, Any
from pathlib import Path
import json
import logging
from .template_matcher import WorkflowTemplate

logger = logging.getLogger(__name__)


class TemplateLoader:
    """Loads workflow templates from various sources."""

    def __init__(self, template_dir: str = None):
        self.template_dir = template_dir or Path(__file__).parent / "library"
        self.template_dir = Path(self.template_dir)

    def load_from_file(self, file_path: Path) -> WorkflowTemplate:
        """
        Load a single template from JSON file.

        Expected format:
        {
            "id": "email_daily_digest",
            "name": "Daily Email Digest",
            "description": "...",
            "category": "email_automation",
            "tags": ["email", "digest", "daily"],
            "triggers": ["schedule"],
            "actions": ["fetch_data", "send_email"],
            "services": ["email", "data_source"],
            "customization_points": ["schedule_time", "recipients"],
            "workflow": { ... n8n workflow JSON ... }
        }
        """
        with open(file_path, 'r') as f:
            data = json.load(f)

        return WorkflowTemplate(
            id=data["id"],
            name=data["name"],
            description=data["description"],
            category=data.get("category", "general"),
            tags=data.get("tags", []),
            triggers=data.get("triggers", []),
            actions=data.get("actions", []),
            services=data.get("services", []),
            template_json=data.get("workflow", {}),
            customization_points=data.get("customization_points", []),
        )

    def load_all_from_directory(self, directory: Path = None) -> List[WorkflowTemplate]:
        """
        Load all templates from a directory.

        Args:
            directory: Path to template directory (defaults to self.template_dir)

        Returns:
            List of WorkflowTemplate objects
        """
        directory = directory or self.template_dir
        directory = Path(directory)

        if not directory.exists():
            logger.warning(f"Template directory not found: {directory}")
            return []

        templates = []
        for template_file in directory.glob("*.json"):
            try:
                template = self.load_from_file(template_file)
                templates.append(template)
                logger.info(f"Loaded template: {template.name}")
            except Exception as e:
                logger.error(f"Failed to load template {template_file}: {e}")

        logger.info(f"Loaded {len(templates)} templates from {directory}")
        return templates

    def get_builtin_templates(self) -> List[WorkflowTemplate]:
        """
        Get built-in templates (hard-coded for reliability).

        These are basic but proven patterns.
        """
        return [
            self._get_daily_email_digest_template(),
            self._get_slack_notification_template(),
            self._get_data_sync_template(),
            self._get_webhook_to_email_template(),
            self._get_rss_to_slack_template(),
        ]

    def _get_daily_email_digest_template(self) -> WorkflowTemplate:
        """Daily email digest template."""
        workflow_json = {
            "name": "Daily Email Digest",
            "nodes": [
                {
                    "id": "schedule",
                    "name": "Daily Trigger",
                    "type": "n8n-nodes-base.scheduleTrigger",
                    "typeVersion": 1.0,
                    "position": [250, 300],
                    "parameters": {
                        "rule": {
                            "interval": [{"field": "hours", "hoursInterval": 24}]
                        }
                    }
                },
                {
                    "id": "fetch_data",
                    "name": "Fetch Data",
                    "type": "n8n-nodes-base.httpRequest",
                    "typeVersion": 3.0,
                    "position": [450, 300],
                    "parameters": {
                        "method": "GET",
                        "url": "={{$env.DATA_API_URL}}",
                    }
                },
                {
                    "id": "format",
                    "name": "Format Email",
                    "type": "n8n-nodes-base.code",
                    "typeVersion": 1.0,
                    "position": [650, 300],
                    "parameters": {
                        "jsCode": "// Format data for email\nreturn items;"
                    }
                },
                {
                    "id": "send_email",
                    "name": "Send Email",
                    "type": "n8n-nodes-base.emailSend",
                    "typeVersion": 2.0,
                    "position": [850, 300],
                    "parameters": {
                        "toEmail": "={{$env.RECIPIENT_EMAIL}}",
                        "subject": "Daily Digest - {{$today}}",
                        "text": "={{$json.body}}"
                    }
                }
            ],
            "connections": {
                "schedule": {"main": [[{"node": "fetch_data", "type": "main", "index": 0}]]},
                "fetch_data": {"main": [[{"node": "format", "type": "main", "index": 0}]]},
                "format": {"main": [[{"node": "send_email", "type": "main", "index": 0}]]}
            }
        }

        return WorkflowTemplate(
            id="daily_email_digest",
            name="Daily Email Digest",
            description="Send a daily email digest with aggregated data",
            category="email_automation",
            tags=["email", "digest", "daily", "schedule"],
            triggers=["schedule", "daily", "cron"],
            actions=["fetch_data", "send_email", "format"],
            services=["email", "http"],
            template_json=workflow_json,
            customization_points=["schedule_time", "data_source", "recipient", "format"]
        )

    def _get_slack_notification_template(self) -> WorkflowTemplate:
        """Slack notification template."""
        workflow_json = {
            "name": "Slack Notification",
            "nodes": [
                {
                    "id": "trigger",
                    "name": "Webhook",
                    "type": "n8n-nodes-base.webhook",
                    "typeVersion": 1.0,
                    "position": [250, 300],
                    "parameters": {
                        "httpMethod": "POST",
                        "path": "notify"
                    }
                },
                {
                    "id": "slack",
                    "name": "Send to Slack",
                    "type": "n8n-nodes-base.slack",
                    "typeVersion": 2.0,
                    "position": [450, 300],
                    "parameters": {
                        "resource": "message",
                        "operation": "post",
                        "channel": "={{$env.SLACK_CHANNEL}}",
                        "text": "={{$json.message}}"
                    }
                }
            ],
            "connections": {
                "trigger": {"main": [[{"node": "slack", "type": "main", "index": 0}]]}
            }
        }

        return WorkflowTemplate(
            id="slack_notification",
            name="Slack Notification",
            description="Send notifications to Slack channel via webhook",
            category="communication",
            tags=["slack", "notification", "webhook"],
            triggers=["webhook", "http"],
            actions=["send_message"],
            services=["slack"],
            template_json=workflow_json,
            customization_points=["channel", "message_format"]
        )

    def _get_data_sync_template(self) -> WorkflowTemplate:
        """Data sync template."""
        workflow_json = {
            "name": "Data Sync",
            "nodes": [
                {
                    "id": "schedule",
                    "name": "Schedule",
                    "type": "n8n-nodes-base.scheduleTrigger",
                    "typeVersion": 1.0,
                    "position": [250, 300],
                    "parameters": {
                        "rule": {
                            "interval": [{"field": "minutes", "minutesInterval": 30}]
                        }
                    }
                },
                {
                    "id": "fetch",
                    "name": "Fetch from Source",
                    "type": "n8n-nodes-base.httpRequest",
                    "typeVersion": 3.0,
                    "position": [450, 300],
                    "parameters": {
                        "method": "GET",
                        "url": "={{$env.SOURCE_API_URL}}"
                    }
                },
                {
                    "id": "transform",
                    "name": "Transform Data",
                    "type": "n8n-nodes-base.code",
                    "typeVersion": 1.0,
                    "position": [650, 300],
                    "parameters": {
                        "jsCode": "// Transform data\nreturn items;"
                    }
                },
                {
                    "id": "sync",
                    "name": "Sync to Destination",
                    "type": "n8n-nodes-base.httpRequest",
                    "typeVersion": 3.0,
                    "position": [850, 300],
                    "parameters": {
                        "method": "POST",
                        "url": "={{$env.DEST_API_URL}}",
                        "body": "={{$json}}"
                    }
                }
            ],
            "connections": {
                "schedule": {"main": [[{"node": "fetch", "type": "main", "index": 0}]]},
                "fetch": {"main": [[{"node": "transform", "type": "main", "index": 0}]]},
                "transform": {"main": [[{"node": "sync", "type": "main", "index": 0}]]}
            }
        }

        return WorkflowTemplate(
            id="data_sync",
            name="Data Synchronization",
            description="Sync data between two systems on a schedule",
            category="data_processing",
            tags=["sync", "data", "schedule", "api"],
            triggers=["schedule"],
            actions=["fetch", "transform", "sync"],
            services=["http", "api"],
            template_json=workflow_json,
            customization_points=["schedule_interval", "source_api", "destination_api", "transformation"]
        )

    def _get_webhook_to_email_template(self) -> WorkflowTemplate:
        """Webhook to email template."""
        workflow_json = {
            "name": "Webhook to Email",
            "nodes": [
                {
                    "id": "webhook",
                    "name": "Webhook",
                    "type": "n8n-nodes-base.webhook",
                    "typeVersion": 1.0,
                    "position": [250, 300],
                    "parameters": {
                        "httpMethod": "POST",
                        "path": "email"
                    }
                },
                {
                    "id": "email",
                    "name": "Send Email",
                    "type": "n8n-nodes-base.emailSend",
                    "typeVersion": 2.0,
                    "position": [450, 300],
                    "parameters": {
                        "toEmail": "={{$json.recipient}}",
                        "subject": "={{$json.subject}}",
                        "text": "={{$json.body}}"
                    }
                }
            ],
            "connections": {
                "webhook": {"main": [[{"node": "email", "type": "main", "index": 0}]]}
            }
        }

        return WorkflowTemplate(
            id="webhook_to_email",
            name="Webhook to Email",
            description="Receive webhook and send email",
            category="communication",
            tags=["webhook", "email", "notification"],
            triggers=["webhook"],
            actions=["send_email"],
            services=["email"],
            template_json=workflow_json,
            customization_points=["webhook_path", "email_fields"]
        )

    def _get_rss_to_slack_template(self) -> WorkflowTemplate:
        """RSS to Slack template."""
        workflow_json = {
            "name": "RSS to Slack",
            "nodes": [
                {
                    "id": "schedule",
                    "name": "Schedule",
                    "type": "n8n-nodes-base.scheduleTrigger",
                    "typeVersion": 1.0,
                    "position": [250, 300],
                    "parameters": {
                        "rule": {
                            "interval": [{"field": "hours", "hoursInterval": 1}]
                        }
                    }
                },
                {
                    "id": "rss",
                    "name": "RSS Feed",
                    "type": "n8n-nodes-base.rssFeedRead",
                    "typeVersion": 1.0,
                    "position": [450, 300],
                    "parameters": {
                        "url": "={{$env.RSS_FEED_URL}}"
                    }
                },
                {
                    "id": "slack",
                    "name": "Post to Slack",
                    "type": "n8n-nodes-base.slack",
                    "typeVersion": 2.0,
                    "position": [650, 300],
                    "parameters": {
                        "resource": "message",
                        "operation": "post",
                        "channel": "={{$env.SLACK_CHANNEL}}",
                        "text": "New: {{$json.title}} - {{$json.link}}"
                    }
                }
            ],
            "connections": {
                "schedule": {"main": [[{"node": "rss", "type": "main", "index": 0}]]},
                "rss": {"main": [[{"node": "slack", "type": "main", "index": 0}]]}
            }
        }

        return WorkflowTemplate(
            id="rss_to_slack",
            name="RSS to Slack",
            description="Monitor RSS feed and post updates to Slack",
            category="content",
            tags=["rss", "slack", "monitoring", "feed"],
            triggers=["schedule"],
            actions=["fetch_rss", "send_message"],
            services=["rss", "slack"],
            template_json=workflow_json,
            customization_points=["rss_url", "slack_channel", "schedule"]
        )


# Convenience function
def load_all_templates() -> List[WorkflowTemplate]:
    """
    Convenience function to load all available templates.

    Returns:
        List of WorkflowTemplate objects
    """
    loader = TemplateLoader()

    # Start with built-in templates
    templates = loader.get_builtin_templates()

    # Try to load from directory (if exists)
    try:
        file_templates = loader.load_all_from_directory()
        templates.extend(file_templates)
    except Exception as e:
        logger.warning(f"Could not load templates from directory: {e}")

    return templates
