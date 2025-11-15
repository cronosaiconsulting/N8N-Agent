"""
Script to ingest n8n node documentation into the knowledge base.

This script can fetch n8n documentation from:
1. Official n8n documentation website
2. Local n8n node files
3. Custom documentation files

Run: python -m app.kb_ingest.ingest_n8n_docs
"""
import asyncio
import sys
import logging
from typing import List, Dict, Any
from pathlib import Path
from app.services.kb_client import get_kb_client
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Sample n8n node documentation
# In production, this would be fetched from n8n's official docs or API
SAMPLE_DOCS = [
    {
        "content": """HTTP Request Node (n8n-nodes-base.httpRequest)

The HTTP Request node allows you to make HTTP requests to any URL.

Parameters:
- method: HTTP method (GET, POST, PUT, DELETE, etc.)
- url: The URL to send the request to
- authentication: Authentication method (None, Basic Auth, OAuth2, etc.)
- queryParameters: Query parameters to add to URL
- headers: HTTP headers
- body: Request body (for POST, PUT, etc.)

Use cases:
- Call external APIs
- Fetch data from websites
- Send data to webhooks
- Integrate with any HTTP-based service

Example: Fetch data from a REST API, send webhook notifications, integrate with third-party services.""",
        "metadata": {
            "node_type": "n8n-nodes-base.httpRequest",
            "category": "core",
            "tags": ["http", "api", "request", "webhook"]
        }
    },
    {
        "content": """Gmail Node (n8n-nodes-base.gmail)

The Gmail node allows you to automate Gmail operations.

Operations:
- Send email: Send emails from your Gmail account
- Get email: Retrieve specific emails
- Get all emails: List emails with filters
- Delete email: Delete emails
- Mark as read/unread: Update email status

Parameters:
- resource: Email or Draft
- operation: send, get, getAll, delete, etc.
- to: Recipient email address (for send)
- subject: Email subject
- message: Email body (HTML or text)
- attachments: File attachments

Authentication: Requires Gmail OAuth2 credentials

Use cases:
- Send automated email notifications
- Monitor inbox for specific emails
- Process incoming emails
- Auto-respond to emails""",
        "metadata": {
            "node_type": "n8n-nodes-base.gmail",
            "category": "communication",
            "tags": ["email", "gmail", "google", "send", "receive"]
        }
    },
    {
        "content": """Slack Node (n8n-nodes-base.slack)

The Slack node enables Slack automation and integration.

Operations:
- Send message: Post messages to channels
- Update message: Edit existing messages
- Get channel: Retrieve channel information
- Get user: Get user details
- File upload: Upload files to Slack

Parameters:
- resource: Channel, Message, File, etc.
- operation: send, update, get, upload, etc.
- channel: Channel name or ID
- text: Message content
- attachments: Message attachments or file uploads

Authentication: Requires Slack OAuth2 token or API token

Use cases:
- Send notifications to Slack channels
- Create automated alerts
- Post updates from other systems
- Build Slack bots""",
        "metadata": {
            "node_type": "n8n-nodes-base.slack",
            "category": "communication",
            "tags": ["slack", "chat", "notification", "messaging"]
        }
    },
    {
        "content": """Schedule Trigger (n8n-nodes-base.scheduleTrigger)

The Schedule Trigger node starts workflows on a schedule.

Parameters:
- rule: When to trigger
  - Interval: Run every X minutes/hours/days
  - Cron: Use cron expression
  - Days of week: Specific days
  - Specific times: Exact times

Cron expression format: minute hour day month dayOfWeek
Example: "0 9 * * 1-5" = Every weekday at 9 AM

Use cases:
- Daily reports
- Periodic data syncs
- Regular backups
- Scheduled notifications
- Time-based automation""",
        "metadata": {
            "node_type": "n8n-nodes-base.scheduleTrigger",
            "category": "trigger",
            "tags": ["schedule", "cron", "trigger", "timer", "recurring"]
        }
    },
    {
        "content": """Webhook Trigger (n8n-nodes-base.webhook)

The Webhook node creates HTTP endpoints to trigger workflows.

Parameters:
- httpMethod: GET, POST, PUT, DELETE, etc.
- path: Custom URL path
- authentication: None, Basic Auth, Header Auth
- responseMode: When to respond (immediately, after workflow)
- responseData: What data to return

Features:
- Receives HTTP requests
- Extracts data from request body, headers, query params
- Returns custom responses
- Supports multiple HTTP methods

Use cases:
- Receive webhooks from external services
- Create custom API endpoints
- Integration with third-party apps
- Form submissions
- Event-driven workflows""",
        "metadata": {
            "node_type": "n8n-nodes-base.webhook",
            "category": "trigger",
            "tags": ["webhook", "http", "trigger", "api", "endpoint"]
        }
    },
    {
        "content": """Code Node (n8n-nodes-base.code)

The Code node allows custom JavaScript code execution.

Features:
- Access to all input items
- JavaScript/TypeScript execution
- Node.js built-in modules
- Data transformation
- Custom logic

Available variables:
- $input: Input items
- $item: Current item
- $json: JSON data
- $node: Node information
- $workflow: Workflow information

Use cases:
- Complex data transformation
- Custom calculations
- Data validation
- Advanced filtering
- Integration logic that nodes don't support""",
        "metadata": {
            "node_type": "n8n-nodes-base.code",
            "category": "data",
            "tags": ["code", "javascript", "function", "transform", "custom"]
        }
    },
    {
        "content": """IF Conditional Node (n8n-nodes-base.if)

The IF node routes data based on conditions.

Parameters:
- conditions: List of conditions to check
  - Data type: String, Number, Boolean, etc.
  - Operation: equals, contains, larger than, etc.
  - Value: Value to compare against

Outputs:
- true: If conditions are met
- false: If conditions are not met

Use cases:
- Conditional workflows
- Data filtering
- Decision trees
- Error handling
- Route data based on content""",
        "metadata": {
            "node_type": "n8n-nodes-base.if",
            "category": "logic",
            "tags": ["condition", "if", "logic", "filter", "branch"]
        }
    },
    {
        "content": """Set Node (n8n-nodes-base.set)

The Set node adds or modifies data fields.

Operations:
- Keep only set: Remove all fields except specified
- Add fields: Add new fields to data
- Remove fields: Delete specific fields
- Include other fields: Keep or remove other fields

Parameters:
- values: Field definitions
  - name: Field name
  - value: Field value (can use expressions)

Use cases:
- Data transformation
- Add computed fields
- Rename fields
- Clean up data structure
- Prepare data for next node""",
        "metadata": {
            "node_type": "n8n-nodes-base.set",
            "category": "data",
            "tags": ["set", "transform", "data", "modify", "add fields"]
        }
    },
    {
        "content": """Google Sheets Node (n8n-nodes-base.googleSheets)

The Google Sheets node integrates with Google Sheets.

Operations:
- Append row: Add new rows
- Update row: Modify existing rows
- Read rows: Get data from sheet
- Delete row: Remove rows
- Clear sheet: Clear all data

Parameters:
- documentId: Spreadsheet ID
- sheetName: Sheet name
- range: Cell range
- values: Data to insert/update

Authentication: Google OAuth2

Use cases:
- Log data to spreadsheets
- Read configuration from sheets
- Create reports
- Data sync with Google Sheets
- Collaborative data management""",
        "metadata": {
            "node_type": "n8n-nodes-base.googleSheets",
            "category": "productivity",
            "tags": ["google", "sheets", "spreadsheet", "data", "storage"]
        }
    },
    {
        "content": """OpenAI Node (n8n-nodes-base.openAi)

The OpenAI node integrates with OpenAI's API.

Operations:
- Chat: Use ChatGPT models
- Complete: Text completion
- Create image: Generate images with DALL-E
- Moderate: Content moderation

Parameters:
- resource: Chat, Image, Moderation
- model: GPT-4, GPT-3.5, DALL-E, etc.
- prompt: Input text/prompt
- temperature: Creativity level
- maxTokens: Response length limit

Use cases:
- AI-powered content generation
- Chatbot responses
- Text analysis and summarization
- Image generation
- Data enrichment with AI""",
        "metadata": {
            "node_type": "n8n-nodes-base.openAi",
            "category": "ai",
            "tags": ["openai", "ai", "chatgpt", "gpt", "llm", "ml"]
        }
    }
]


async def ingest_documents(documents: List[Dict[str, Any]]):
    """
    Ingest documents into the knowledge base.

    Args:
        documents: List of documents with 'content' and 'metadata'
    """
    logger.info(f"Starting ingestion of {len(documents)} documents")

    kb_client = get_kb_client()

    try:
        # Ensure collection exists
        kb_client.ensure_collection_exists()

        # Add documents
        kb_client.add_documents(documents)

        logger.info(f"Successfully ingested {len(documents)} documents")

        # Test search
        logger.info("Testing search functionality...")
        results = kb_client.search("send email", top_k=3)
        logger.info(f"Search test returned {len(results)} results")
        for i, result in enumerate(results[:2], 1):
            node_type = result['metadata'].get('node_type', 'Unknown')
            score = result.get('score', 0)
            logger.info(f"  {i}. {node_type} (score: {score:.3f})")

    except Exception as e:
        logger.error(f"Ingestion failed: {e}", exc_info=True)
        sys.exit(1)


async def main():
    """Main ingestion function."""
    logger.info("n8n Documentation Ingestion Script")
    logger.info(f"Qdrant URL: {settings.qdrant_endpoint}")
    logger.info(f"Collection: {settings.qdrant_collection_name}")

    await ingest_documents(SAMPLE_DOCS)

    logger.info("Ingestion complete!")


if __name__ == "__main__":
    asyncio.run(main())
