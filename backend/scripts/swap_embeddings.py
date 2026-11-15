"""Replace the corpus vectors in Chroma with precomputed ones, without re-ingesting. Run from backend/:

    .venv/Scripts/python scripts/swap_embeddings.py <dir with bge_base_chunks.npy and bge_base_ids.json>

Chunk text and metadata are kept; the collection is recreated because the vector size changes.
The answer cache and session stores hold vectors from the old model, so both are cleared.
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import settings
from app.shared.vector_store import COLLECTION_NAME, VectorStore

BATCH = 500


def main():
    vectors_dir = Path(sys.argv[1])
    matrix = np.load(vectors_dir / "bge_base_chunks.npy")
    new_ids = json.load(open(vectors_dir / "bge_base_ids.json", encoding="utf-8"))
    row = {cid: i for i, cid in enumerate(new_ids)}

    store = VectorStore()
    old = store._collection.get(include=["documents", "metadatas"])
    missing = [cid for cid in old["ids"] if cid not in row]
    if missing:
        sys.exit(f"{len(missing)} chunks in Chroma have no new vector, e.g. {missing[:3]}; nothing changed")
    print(f"{len(old['ids'])} chunks in Chroma, {len(new_ids)} new vectors of size {matrix.shape[1]}")

    metadatas = [{**m, "embedding_model": settings.EMBEDDING_MODEL} for m in old["metadatas"]]
    store._client.delete_collection(COLLECTION_NAME)
    collection = store._client.get_or_create_collection(
        name=COLLECTION_NAME, embedding_function=None, metadata={"hnsw:space": "cosine"})
    for start in range(0, len(old["ids"]), BATCH):
        ids = old["ids"][start:start + BATCH]
        collection.add(ids=ids, embeddings=[matrix[row[cid]].tolist() for cid in ids],
                       documents=old["documents"][start:start + BATCH], metadatas=metadatas[start:start + BATCH])
    print(f"wrote {collection.count()} chunks with {settings.EMBEDDING_MODEL}")
    store.close()

    for path in (settings.CACHE_PATH, settings.SESSION_STORE_ROOT):
        shutil.rmtree(path, ignore_errors=True)
        print("cleared", path)


main()
