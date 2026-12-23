"""Store chunks in ChromaDB and search them."""

from pathlib import Path

import chromadb
from chromadb.errors import NotFoundError
from sentence_transformers import SentenceTransformer

from src.config import get_settings

CHROMA_PATH = Path("chroma_db")
MODEL_NAME = "BAAI/bge-small-en-v1.5"

_model = SentenceTransformer(MODEL_NAME)


def embed(texts: list[str]) -> list[list[float]]:
    return _model.encode(texts, normalize_embeddings=True).tolist()


def get_collection(reset: bool = False):
    client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    collection = get_settings().chroma_collection
    if reset:
        try:
            client.delete_collection(collection)
        except NotFoundError:  # collection didn't exist yet
            pass
    return client.get_or_create_collection(
        name=collection,
        configuration={"hnsw": {"space": "cosine"}},
    )


def build_index(chunks: list[dict], batch_size: int = 64) -> None:
    """chunks: [{"chunk_id", "doc_id", "page", "text"}]. Rebuilds the collection."""
    collection = get_collection(reset=True)
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]
        collection.add(
            ids=[c["chunk_id"] for c in batch],
            documents=texts,
            embeddings=embed(texts),
            metadatas=[{"doc_id": c["doc_id"], "page": c["page"]} for c in batch],
        )


def search(question: str, k: int = 5) -> list[dict]:
    collection = get_collection()
    result = collection.query(query_embeddings=embed([question]), n_results=k)
    return [
        {"chunk_id": cid, "text": doc, "score": 1 - dist, **meta}
        for cid, doc, dist, meta in zip(
            result["ids"][0],
            result["documents"][0],
            result["distances"][0],
            result["metadatas"][0],
        )
    ]
