"""
vectorstore.py — ChromaDB Vector Store Service
"""

import logging
import os
from typing import Optional

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

logger = logging.getLogger("vectorstore")

# ── Config ────────────────────────────────────────────────────────────────
CHROMA_PATH      = os.getenv("CHROMA_PATH", "./chroma_db")
COLLECTION_NAME  = os.getenv("CHROMA_COLLECTION", "compliance_rules")
EMBEDDING_MODEL  = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

_client:     Optional[chromadb.PersistentClient]  = None
_collection: Optional[chromadb.Collection]        = None
_embedder:   Optional[SentenceTransformer]        = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        logger.info(f"Loading sentence-transformers embedding model: {EMBEDDING_MODEL}")
        _embedder = SentenceTransformer(EMBEDDING_MODEL)
    return _embedder


def _get_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path     = CHROMA_PATH,
            settings = Settings(anonymized_telemetry=False),
        )
    return _client


def get_or_create_collection() -> chromadb.Collection:
    global _collection
    if _collection is None:
        client      = _get_client()
        _collection = client.get_or_create_collection(
            name     = COLLECTION_NAME,
            metadata = {"hnsw:space": "cosine"},
        )
        logger.info(f"Collection '{COLLECTION_NAME}' loaded — {_collection.count()} chunks")
    return _collection


def query_rules(query_text: str, n_results: int = 3) -> str:
    """
    Semantic search over compliance rules.
    Returns concatenated matching chunks as a single string.
    """
    collection = get_or_create_collection()
    embedder   = _get_embedder()

    if collection.count() == 0:
        logger.warning("ChromaDB collection is empty — run index_documents.py first")
        return ""

    embedding = embedder.encode([query_text])[0].tolist()

    results = collection.query(
        query_embeddings = [embedding],
        n_results        = min(n_results, collection.count()),
        include          = ["documents", "metadatas", "distances"],
    )

    docs      = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances",  [[]])[0]

    chunks = []
    for doc, meta, dist in zip(docs, metadatas, distances):
        source = meta.get("source", "unknown") if meta else "unknown"
        # Only include reasonably relevant results (cosine distance < 0.8)
        if dist < 0.8:
            chunks.append(f"[Source: {source}]\n{doc}")

    result = "\n\n".join(chunks)
    logger.info(f"RAG query returned {len(chunks)} relevant chunks ({len(result)} chars)")
    return result
