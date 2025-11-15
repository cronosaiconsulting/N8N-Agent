"""Health check endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.utils.database import get_db
from app.services import get_n8n_client, get_kb_client
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/health", tags=["health"])


@router.get("/")
async def health_check():
    """Basic health check."""
    return {"status": "ok", "service": "n8n-workflow-builder"}


@router.get("/db")
async def health_check_db(db: Session = Depends(get_db)):
    """Check database connection."""
    try:
        db.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {"status": "error", "database": "disconnected", "error": str(e)}


@router.get("/n8n")
async def health_check_n8n():
    """Check n8n API connection."""
    try:
        n8n_client = get_n8n_client()
        is_valid = await n8n_client.validate_connection()
        if is_valid:
            return {"status": "ok", "n8n": "connected"}
        else:
            return {"status": "error", "n8n": "connection_failed"}
    except Exception as e:
        logger.error(f"n8n health check failed: {e}")
        return {"status": "error", "n8n": "error", "error": str(e)}


@router.get("/kb")
async def health_check_kb():
    """Check knowledge base connection."""
    try:
        kb_client = get_kb_client()
        # Try to get collection info
        kb_client.client.get_collection(kb_client.collection_name)
        return {"status": "ok", "knowledge_base": "connected"}
    except Exception as e:
        logger.warning(f"KB health check failed: {e}")
        return {
            "status": "warning",
            "knowledge_base": "not_initialized",
            "message": "Collection may not exist yet"
        }
