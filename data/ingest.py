"""Rebuild the persistent ChromaDB collection from the policy documents."""

import hashlib
import json
import os
from pathlib import Path
import re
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
MANIFEST_NAME = "manifest.json"
MAX_DOCUMENT_BYTES = 1_000_000
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def load_approved_documents(
    documents_dir: Path,
) -> list[tuple[Path, str, str]]:
    """Load only allowlisted Markdown sources whose bytes match the manifest."""
    manifest_path = documents_dir / MANIFEST_NAME
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Approved document manifest is missing: {manifest_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Approved document manifest is invalid: {manifest_path}") from exc

    if not isinstance(manifest, dict) or manifest.get("version") != 1:
        raise ValueError("Approved document manifest must have version 1.")
    sources = manifest.get("sources")
    if not isinstance(sources, dict) or not sources:
        raise ValueError("Approved document manifest must contain a non-empty sources map.")
    if any(
        not isinstance(name, str)
        or Path(name).name != name
        or "\\" in name
        or Path(name).suffix != ".md"
        or not isinstance(digest, str)
        or not _SHA256_RE.fullmatch(digest)
        for name, digest in sources.items()
    ):
        raise ValueError("Manifest sources must map Markdown filenames to SHA-256 hashes.")

    source_root = documents_dir.resolve()
    document_paths = {path.name: path for path in documents_dir.glob("*.md")}
    if set(document_paths) != set(sources):
        raise ValueError(
            "Markdown sources do not match the approved manifest: "
            f"expected {sorted(sources)}, found {sorted(document_paths)}."
        )

    approved: list[tuple[Path, str, str]] = []
    for name in sorted(sources):
        path = document_paths[name]
        if path.resolve().parent != source_root:
            raise ValueError(f"Document source must not resolve outside its directory: {name}")
        content_bytes = path.read_bytes()
        if len(content_bytes) > MAX_DOCUMENT_BYTES:
            raise ValueError(f"Document source exceeds {MAX_DOCUMENT_BYTES} bytes: {name}")
        digest = hashlib.sha256(content_bytes).hexdigest()
        if digest != sources[name]:
            raise ValueError(f"Document source hash does not match the manifest: {name}")
        try:
            content = content_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Document source must be UTF-8 encoded: {name}") from exc
        if not content.strip():
            raise ValueError(f"Document source is empty: {name}")
        approved.append((path, content, digest))
    return approved


def ingest_documents(
    documents_dir: Path = DOCUMENTS_DIR, vectorstore_dir: Path = VECTORSTORE_DIR
) -> int:
    """Replace the local collection with overlapping Markdown chunks.

    Rebuilding from source avoids stale/duplicate chunks after edits, but it
    replaces the existing collection only after all documents pass manifest,
    size, encoding, and content checks. The overlap helps preserve context when
    a relevant passage crosses a chunk boundary.
    """
    approved_documents = load_approved_documents(documents_dir)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120,
        add_start_index=True,
    )
    chunks: list[tuple[str, str, dict[str, str | int]]] = []
    for document_path, content, digest in approved_documents:
        for chunk_index, chunk in enumerate(splitter.split_text(content)):
            chunks.append(
                (
                    f"{document_path.name}:{chunk_index}",
                    chunk,
                    {"source": document_path.name, "sha256": digest},
                )
            )
    if not chunks:
        raise ValueError(f"No non-empty Markdown chunks found in {documents_dir}.")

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
    collection.add(
        ids=[item[0] for item in chunks],
        documents=[item[1] for item in chunks],
        metadatas=[item[2] for item in chunks],
    )
    return len(chunks)


if __name__ == "__main__":
    count = ingest_documents()
    print(f"Ingested {count} chunks into {VECTORSTORE_DIR}")
