"""
Hybrid Retriever
Combines dense (semantic) and sparse (keyword) search using ChromaDB.
Uses local sentence-transformers for embeddings (free, no API costs).
"""

from typing import List, Optional
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
import structlog

from src.core.config import settings


logger = structlog.get_logger()


# Singleton for embedding model (load once, reuse)
_embedding_model: Optional[SentenceTransformer] = None


def get_embedding_model() -> SentenceTransformer:
    """Get or create the embedding model singleton."""
    global _embedding_model
    if _embedding_model is None:
        logger.info("Loading embedding model", model=settings.EMBEDDING_MODEL)
        _embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
        logger.info("Embedding model loaded successfully")
    return _embedding_model


# Singleton for ChromaDB client
_chroma_client: Optional[chromadb.PersistentClient] = None


def get_chroma_client() -> chromadb.PersistentClient:
    """Get or create the ChromaDB client singleton."""
    global _chroma_client
    if _chroma_client is None:
        logger.info("Initializing ChromaDB client", persist_dir=settings.CHROMA_PERSIST_DIR)
        _chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            )
        )
        logger.info("ChromaDB client initialized successfully")
    return _chroma_client


@dataclass
class Document:
    """Retrieved document."""
    content: str
    url: Optional[str]
    title: Optional[str]
    score: float
    metadata: dict


class HybridRetriever:
    """
    Hybrid retrieval combining dense and sparse vectors.
    Uses ChromaDB for vector storage with collection-based tenant isolation.
    """

    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        self.collection_name = f"{settings.CHROMA_COLLECTION_PREFIX}{tenant_id}"
        self.embedding_model = get_embedding_model()
        self.client = get_chroma_client()

        # Get or create collection for this tenant
        self._collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}  # Use cosine similarity
        )

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter_metadata: Optional[dict] = None,
    ) -> List[dict]:
        """
        Retrieve relevant documents using semantic search.

        Args:
            query: Search query
            top_k: Number of results to return
            filter_metadata: Optional metadata filters

        Returns:
            List of document dictionaries with content, url, title, score
        """
        try:
            # Generate query embedding (synchronous but fast)
            query_embedding = self.embedding_model.encode(query).tolist()

            # Query ChromaDB
            results = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=filter_metadata if filter_metadata else None,
                include=["documents", "metadatas", "distances"]
            )

            # Transform results
            documents = []
            if results and results.get("ids") and results["ids"][0]:
                for i, doc_id in enumerate(results["ids"][0]):
                    metadata = results["metadatas"][0][i] if results.get("metadatas") else {}
                    distance = results["distances"][0][i] if results.get("distances") else 1.0
                    # Convert cosine distance to similarity score (1 - distance)
                    score = 1 - distance

                    documents.append({
                        "content": results["documents"][0][i] if results.get("documents") else "",
                        "url": metadata.get("url"),
                        "title": metadata.get("title"),
                        "score": score,
                        "metadata": metadata,
                    })

            logger.debug(
                "ChromaDB query completed",
                collection=self.collection_name,
                results=len(documents),
            )

            return documents

        except Exception as e:
            logger.error("Retrieval error", error=str(e), tenant_id=self.tenant_id)
            return []

    async def add_documents(
        self,
        documents: List[dict],
        batch_size: int = 100,
    ) -> int:
        """
        Add documents to the vector store.

        Args:
            documents: List of {"id", "content", "metadata"} dicts
            batch_size: Upsert batch size

        Returns:
            Number of documents added
        """
        try:
            # Generate embeddings for all documents
            texts = [doc["content"] for doc in documents]
            embeddings = self.embedding_model.encode(texts).tolist()

            # Prepare data for ChromaDB
            ids = []
            metadatas = []

            for i, doc in enumerate(documents):
                doc_id = doc.get("id", f"{self.tenant_id}_{i}")
                ids.append(doc_id)
                metadatas.append({
                    "text": doc["content"][:8000],  # Store text in metadata too
                    **doc.get("metadata", {}),
                })

            # Upsert in batches
            for i in range(0, len(documents), batch_size):
                batch_end = min(i + batch_size, len(documents))
                self._collection.upsert(
                    ids=ids[i:batch_end],
                    embeddings=embeddings[i:batch_end],
                    documents=texts[i:batch_end],
                    metadatas=metadatas[i:batch_end],
                )

            logger.info(
                "Documents added to vector store",
                collection=self.collection_name,
                count=len(documents),
            )

            return len(documents)

        except Exception as e:
            logger.error("Error adding documents", error=str(e))
            raise

    async def delete_by_source(self, source_id: str) -> None:
        """Delete all vectors for a specific source."""
        try:
            # ChromaDB delete by metadata filter
            self._collection.delete(
                where={"source_id": source_id}
            )

            logger.info(
                "Vectors deleted",
                collection=self.collection_name,
                source_id=source_id,
            )

        except Exception as e:
            logger.error("Error deleting vectors", error=str(e))
            raise

    async def clear_namespace(self) -> None:
        """Delete all vectors in the tenant's collection."""
        try:
            # Delete and recreate collection
            self.client.delete_collection(self.collection_name)
            self._collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )

            logger.info("Collection cleared", collection=self.collection_name)

        except Exception as e:
            logger.error("Error clearing collection", error=str(e))
            raise
