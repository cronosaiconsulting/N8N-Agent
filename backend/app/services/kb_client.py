"""
Knowledge Base client for RAG over n8n documentation.
Uses Qdrant for vector storage and retrieval.
"""
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Qdrant
from langchain.docstore.document import Document
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class KBClient:
    """Knowledge base client for n8n documentation retrieval."""

    def __init__(
        self,
        qdrant_url: str = None,
        qdrant_api_key: str = None,
        collection_name: str = None,
    ):
        self.qdrant_url = qdrant_url or settings.qdrant_endpoint
        self.qdrant_api_key = qdrant_api_key or settings.qdrant_api_key
        self.collection_name = collection_name or settings.qdrant_collection_name

        # Initialize Qdrant client
        self.client = QdrantClient(
            url=self.qdrant_url,
            api_key=self.qdrant_api_key,
        )

        # Initialize embeddings using the same OpenAI-compatible endpoint
        # This allows using the same LLM provider for embeddings
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.llm_api_key,
            openai_api_base=settings.llm_api_base,
            model="text-embedding-ada-002"  # Can be overridden
        )

        logger.info(f"Initialized KB client with collection: {self.collection_name}")

    def ensure_collection_exists(self, vector_size: int = 1536):
        """
        Create the collection if it doesn't exist.

        Args:
            vector_size: Dimension of embedding vectors (default 1536 for ada-002)
        """
        try:
            self.client.get_collection(self.collection_name)
            logger.info(f"Collection {self.collection_name} already exists")
        except Exception:
            logger.info(f"Creating collection: {self.collection_name}")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE
                )
            )

    def add_documents(self, documents: List[Dict[str, Any]]):
        """
        Add documents to the knowledge base.

        Args:
            documents: List of documents with 'content' and 'metadata' keys
        """
        self.ensure_collection_exists()

        points = []
        for i, doc in enumerate(documents):
            content = doc.get("content", "")
            metadata = doc.get("metadata", {})

            # Generate embedding
            embedding = self.embeddings.embed_query(content)

            point = PointStruct(
                id=i,
                vector=embedding,
                payload={
                    "content": content,
                    **metadata
                }
            )
            points.append(point)

        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )

        logger.info(f"Added {len(documents)} documents to KB")

    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            top_k: Number of results to return
            filter_dict: Optional metadata filter

        Returns:
            List of relevant documents with content and metadata
        """
        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query)

        # Search
        results = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=top_k,
            query_filter=Filter(**filter_dict) if filter_dict else None
        )

        documents = []
        for result in results:
            documents.append({
                "content": result.payload.get("content", ""),
                "metadata": {
                    k: v for k, v in result.payload.items()
                    if k != "content"
                },
                "score": result.score
            })

        logger.debug(f"Found {len(documents)} relevant documents for query")
        return documents

    def get_langchain_retriever(self, top_k: int = 5):
        """
        Get a LangChain retriever interface.

        Args:
            top_k: Number of documents to retrieve

        Returns:
            LangChain retriever
        """
        vectorstore = Qdrant(
            client=self.client,
            collection_name=self.collection_name,
            embeddings=self.embeddings
        )

        return vectorstore.as_retriever(search_kwargs={"k": top_k})

    def clear_collection(self):
        """Delete all documents from the collection."""
        try:
            self.client.delete_collection(self.collection_name)
            logger.info(f"Cleared collection: {self.collection_name}")
        except Exception as e:
            logger.warning(f"Could not clear collection: {e}")


# Singleton instance
_kb_client: Optional[KBClient] = None


def get_kb_client() -> KBClient:
    """Get or create the global KB client instance."""
    global _kb_client
    if _kb_client is None:
        _kb_client = KBClient()
    return _kb_client
