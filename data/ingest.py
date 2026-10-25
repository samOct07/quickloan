"""Rebuild the persistent ChromaDB collection from the policy documents."""

import os
from pathlib import Path
import sys

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
from langchain_text_splitters import RecursiveCharacterTextSplitter

DOCUMENTS_DIR = PROJECT_DIR / "data" / "documents"
configured_vectorstore = Path(os.getenv("QUICKLOAN_VECTORSTORE_PATH", "data/vectorstore"))
VECTORSTORE_DIR = (
    configured_vectorstore
    if configured_vectorstore.is_absolute()
    else PROJECT_DIR / configured_vectorstore
)
COLLECTION_NAME = "quickloan_documents"


def ingest_documents(
    documents_dir: Path = DOCUMENTS_DIR, vectorstore_dir: Path = VECTORSTORE_DIR
) -> int:
    """Replace the local collection with overlapping Markdown chunks.

    Rebuilding from source avoids stale/duplicate chunks after edits, but it
    deletes the existing collection first. The overlap helps preserve context
    when a relevant passage crosses a chunk boundary.
    """
    client = chromadb.PersistentClient(
        path=str(vectorstore_dir),
        settings=Settings(anonymized_telemetry=False),
    )
    existing = {
        item if isinstance(item, str) else item.name
        for item in client.list_collections()
    }
    if COLLECTION_NAME in existing:
        client.delete_collection(COLLECTION_NAME)
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
        embedding_function=ONNXMiniLM_L6_V2(
            preferred_providers=["CPUExecutionProvider"]
        ),
    )
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        add_start_index=True,
    )
    chunks: list[tuple[str, str, dict[str, str | int]]] = []
    for document_path in sorted(documents_dir.glob("*.md")):
        content = document_path.read_text(encoding="utf-8")
        for chunk in splitter.split_text(content):
            chunks.append(
                (
                    f"{document_path.name}:{len(chunks)}",
                    chunk,
                    {"source": document_path.name},
                )
            )
    if not chunks:
        raise ValueError(f"No Markdown documents found in {documents_dir}.")
    collection.add(
        ids=[item[0] for item in chunks],
        documents=[item[1] for item in chunks],
        metadatas=[item[2] for item in chunks],
    )
    return len(chunks)


if __name__ == "__main__":
    count = ingest_documents()
    print(f"Ingested {count} chunks into {VECTORSTORE_DIR}")
