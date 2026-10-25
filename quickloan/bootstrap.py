"""Initialize local seed data and the persistent document index when absent."""

import chromadb
from chromadb.config import Settings

from data.ingest import COLLECTION_NAME, ingest_documents
from data.seed import DATABASE_PATH, seed_database
from quickloan.config import VECTORSTORE_DIR


def bootstrap() -> None:
    if not DATABASE_PATH.exists():
        seed_database(DATABASE_PATH)
    if not VECTORSTORE_DIR.exists():
        ingest_documents(vectorstore_dir=VECTORSTORE_DIR)
        return
    client = chromadb.PersistentClient(
        path=str(VECTORSTORE_DIR),
        settings=Settings(anonymized_telemetry=False),
    )
    collections = {
        item if isinstance(item, str) else item.name
        for item in client.list_collections()
    }
    if COLLECTION_NAME not in collections:
        ingest_documents(vectorstore_dir=VECTORSTORE_DIR)


if __name__ == "__main__":
    bootstrap()
