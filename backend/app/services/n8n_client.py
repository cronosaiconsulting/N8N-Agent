"""
n8n REST API client for workflow management.
"""
import httpx
from typing import Dict, Any, Optional, List
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class N8nClient:
    """Client for interacting with n8n REST API."""

    def __init__(
        self,
        base_url: str = None,
        api_key: str = None,
    ):
        self.base_url = (base_url or settings.n8n_base_url).rstrip("/")
        self.api_key = api_key or settings.n8n_api_key

        self.headers = {
            "X-N8N-API-KEY": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        logger.info(f"Initialized n8n client for: {self.base_url}")

    async def create_workflow(
        self,
        workflow_json: Dict[str, Any],
        active: bool = False
    ) -> Dict[str, Any]:
        """
        Create a new workflow in n8n.

        Args:
            workflow_json: The workflow definition (nodes, connections, etc.)
            active: Whether to activate the workflow immediately

        Returns:
            Created workflow data including ID

        Raises:
            httpx.HTTPError: If the API request fails
        """
        payload = {
            **workflow_json,
            "active": active
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/v1/workflows",
                json=payload,
                headers=self.headers,
                timeout=30.0
            )

            response.raise_for_status()
            result = response.json()

            logger.info(f"Created workflow: {result.get('id')} (active={active})")
            return result

    async def update_workflow(
        self,
        workflow_id: str,
        workflow_json: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update an existing workflow.

        Args:
            workflow_id: The n8n workflow ID
            workflow_json: Updated workflow definition

        Returns:
            Updated workflow data
        """
        async with httpx.AsyncClient() as client:
            response = await client.patch(
                f"{self.base_url}/api/v1/workflows/{workflow_id}",
                json=workflow_json,
                headers=self.headers,
                timeout=30.0
            )

            response.raise_for_status()
            result = response.json()

            logger.info(f"Updated workflow: {workflow_id}")
            return result

    async def activate_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """
        Activate a workflow.

        Args:
            workflow_id: The n8n workflow ID

        Returns:
            Updated workflow data
        """
        return await self.update_workflow(
            workflow_id,
            {"active": True}
        )

    async def deactivate_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """
        Deactivate a workflow.

        Args:
            workflow_id: The n8n workflow ID

        Returns:
            Updated workflow data
        """
        return await self.update_workflow(
            workflow_id,
            {"active": False}
        )

    async def get_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """
        Get workflow details.

        Args:
            workflow_id: The n8n workflow ID

        Returns:
            Workflow data
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v1/workflows/{workflow_id}",
                headers=self.headers,
                timeout=30.0
            )

            response.raise_for_status()
            return response.json()

    async def delete_workflow(self, workflow_id: str) -> None:
        """
        Delete a workflow.

        Args:
            workflow_id: The n8n workflow ID
        """
        async with httpx.AsyncClient() as client:
            response = await client.delete(
                f"{self.base_url}/api/v1/workflows/{workflow_id}",
                headers=self.headers,
                timeout=30.0
            )

            response.raise_for_status()
            logger.info(f"Deleted workflow: {workflow_id}")

    async def list_workflows(self) -> List[Dict[str, Any]]:
        """
        List all workflows.

        Returns:
            List of workflow data
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v1/workflows",
                headers=self.headers,
                timeout=30.0
            )

            response.raise_for_status()
            data = response.json()
            return data.get("data", [])

    async def validate_connection(self) -> bool:
        """
        Test the connection to n8n API.

        Returns:
            True if connection is successful
        """
        try:
            await self.list_workflows()
            logger.info("n8n connection validated successfully")
            return True
        except Exception as e:
            logger.error(f"n8n connection validation failed: {e}")
            return False


# Singleton instance
_n8n_client: Optional[N8nClient] = None


def get_n8n_client() -> N8nClient:
    """Get or create the global n8n client instance."""
    global _n8n_client
    if _n8n_client is None:
        _n8n_client = N8nClient()
    return _n8n_client
