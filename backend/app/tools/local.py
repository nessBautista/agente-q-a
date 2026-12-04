import shutil
import tempfile
from functools import lru_cache
from pathlib import Path

import chromadb
from chromadb.config import Settings
from langchain_core.embeddings import Embeddings

from app.llm import embedding_model
from app.tools.search import SearchProvider, SearchResult


INDEX_DIR = Path(__file__).parent.parent.parent / "index"
COLLECTION = "banamex"


# 1
def open_collection(path: Path = INDEX_DIR) -> chromadb.Collection:
    client = chromadb.PersistentClient(
        path=str(path), settings=Settings(anonymized_telemetry=False)
    )
    return client.get_or_create_collection(
        COLLECTION, configuration={"hnsw": {"space": "cosine"}}
    )


class LocalSearch:
    def __init__(self, embeddings: Embeddings, collection: chromadb.Collection) -> None:
        self._embeddings = embeddings
        self._collection = collection

    async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        # 2
        vector = await self._embeddings.aembed_query(query)
        # 3
        found = self._collection.query(query_embeddings=[vector], n_results=max_results)
        # 4
        return [
            SearchResult(title=metadata["title"], url=metadata["url"], content=document)
            for document, metadata in zip(found["documents"][0], found["metadatas"][0])
        ]


# 5
@lru_cache
def shared_collection() -> chromadb.Collection:
    copy = Path(tempfile.mkdtemp()) / "index"
    shutil.copytree(INDEX_DIR, copy)
    return open_collection(copy)


def local_search_provider() -> SearchProvider:
    return LocalSearch(embedding_model(), shared_collection())
