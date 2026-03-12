"""
index_documents.py — Index compliance PDFs into ChromaDB
Run this ONCE before starting the server.

Usage:
    python index_documents.py
"""

import logging
import os
import sys

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("indexer")

CHROMA_PATH     = os.getenv("CHROMA_PATH", "./chroma_db")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "compliance_rules")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
DOCS_DIR        = os.getenv("DOCS_DIR", "./docs")
CHUNK_SIZE      = 600
CHUNK_OVERLAP   = 100


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """Split text into overlapping chunks."""
    chunks = []
    start  = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        start += chunk_size - overlap
    return [c for c in chunks if len(c) > 50]


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from PDF using pypdf."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        text   = ""
        for page in reader.pages:
            text += (page.extract_text() or "") + "\n"
        return text
    except ImportError:
        logger.error("pypdf not installed. Run: pip install pypdf")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Failed to read {pdf_path}: {e}")
        return ""


def main():
    # Check docs directory
    if not os.path.exists(DOCS_DIR):
        logger.error(f"Docs directory not found: {DOCS_DIR}")
        logger.error("Create a ./docs folder and add your PDF files:")
        logger.error("  - ftc-disclosure-guidelines.pdf")
        logger.error("  - youtube-ad-specs.pdf")
        sys.exit(1)

    pdf_files = [f for f in os.listdir(DOCS_DIR) if f.endswith(".pdf")]
    if not pdf_files:
        logger.error(f"No PDF files found in {DOCS_DIR}")
        sys.exit(1)

    logger.info(f"Found {len(pdf_files)} PDF(s): {pdf_files}")

    # Load embedder
    logger.info(f"Loading embedding model: {EMBEDDING_MODEL}")
    embedder = SentenceTransformer(EMBEDDING_MODEL)

    # Connect to ChromaDB
    client = chromadb.PersistentClient(
        path     = CHROMA_PATH,
        settings = Settings(anonymized_telemetry=False),
    )

    # Delete existing collection to start fresh
    try:
        client.delete_collection(COLLECTION_NAME)
        logger.info(f"Deleted existing collection: {COLLECTION_NAME}")
    except Exception:
        pass

    collection = client.create_collection(
        name     = COLLECTION_NAME,
        metadata = {"hnsw:space": "cosine"},
    )

    # Process each PDF
    total_chunks = 0
    for pdf_file in pdf_files:
        pdf_path = os.path.join(DOCS_DIR, pdf_file)
        logger.info(f"Processing: {pdf_file}")

        text = extract_text_from_pdf(pdf_path)
        if not text.strip():
            logger.warning(f"No text extracted from {pdf_file} — skipping")
            continue

        chunks = chunk_text(text)
        logger.info(f"  → {len(chunks)} chunks from {pdf_file}")

        # Embed and store in batches of 50
        batch_size = 50
        for i in range(0, len(chunks), batch_size):
            batch      = chunks[i:i + batch_size]
            embeddings = embedder.encode(batch).tolist()
            ids        = [f"{pdf_file}_chunk_{total_chunks + j}" for j in range(len(batch))]
            metadatas  = [{"source": pdf_file, "chunk_index": total_chunks + j} for j in range(len(batch))]

            collection.add(
                ids        = ids,
                embeddings = embeddings,
                documents  = batch,
                metadatas  = metadatas,
            )
            total_chunks += len(batch)

    logger.info(f"✅ Indexing complete — {total_chunks} chunks stored in ChromaDB")
    logger.info(f"Collection: {COLLECTION_NAME} | Path: {CHROMA_PATH}")


if __name__ == "__main__":
    main()
