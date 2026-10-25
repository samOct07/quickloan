"""Read relevant document chunks from the persistent ChromaDB collection."""

from typing import TypedDict

import chromadb
from chromadb.config import Settings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from .config import VECTORSTORE_DIR
from data.ingest import COLLECTION_NAME


class RetrievedDocument(TypedDict):
    source: str
    text: str
    distance: float


def retrieve_documents(
    query: str,
    *,
    limit: int = 4,
    max_distance: float = 0.85,
    vectorstore_dir=VECTORSTORE_DIR,
) -> list[RetrievedDocument]:
    """Return source snippets within the configured cosine-distance cutoff.

    Chroma's distance is lower for closer matches, so the cutoff filters weak
    retrievals rather than forcing the model to answer from unrelated text.
    Source filenames are retained so the response can cite its evidence.
    """
    if not vectorstore_dir.exists():
        raise RuntimeError(
            "The local document index is missing. Run `python data/ingest.py` first."
        )
    client = chromadb.PersistentClient(
        path=str(vectorstore_dir),
        settings=Settings(anonymized_telemetry=False),
    )
    try:
        collection = client.get_collection(
            COLLECTION_NAME,
            embedding_function=ONNXMiniLM_L6_V2(
                preferred_providers=["CPUExecutionProvider"]
            ),
        )
    except chromadb.errors.NotFoundError as exc:
        raise RuntimeError(
            "The QuickLoan document collection is missing. "
            "Run `python data/ingest.py` first."
        ) from exc
    result = collection.query(
        query_texts=[query],
        n_results=limit,
        include=["documents", "metadatas", "distances"],
    )
    documents = result["documents"][0] if result["documents"] else []
    metadatas = result["metadatas"][0] if result["metadatas"] else []
    distances = result["distances"][0] if result["distances"] else []
    matches: list[RetrievedDocument] = []
    for text, metadata, distance in zip(documents, metadatas, distances):
        if text is not None and metadata and distance <= max_distance:
            matches.append(
                {
                    "source": str(metadata["source"]),
                    "text": text,
                    "distance": float(distance),
                }
            )
    return matches
