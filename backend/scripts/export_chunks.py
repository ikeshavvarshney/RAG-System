"""Export the indexed corpus and the eval questions for the Kaggle data-generation notebook (finetune/04-data-generation.md).

Run from backend/:
    python scripts/export_chunks.py

Writes finetune/data/kaggle-input/chunks.jsonl (every persistent chunk, in stored order per document) and
eval_questions.jsonl (the reference set, used to keep generated questions away from the eval set).
Upload that folder to Kaggle as a private dataset.
"""

import json
import sys
from collections import Counter
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from app.shared.session_store import PERSISTENT_SCOPE  # noqa: E402
from app.shared.vector_store import VectorStore  # noqa: E402

OUT_DIR = REPO / "finetune" / "data" / "kaggle-input"
REFERENCE = REPO / "data" / "eval" / "reference_set.json"


def doc_title(filename: str) -> str:
    stem = Path(filename).stem
    stem = stem[4:] if stem.startswith("amu-") else stem
    return stem.replace("-", " ")


def main() -> int:
    store = VectorStore()
    chunks = [c for c in store.all_chunks() if c.corpus_scope == PERSISTENT_SCOPE]
    store.close()
    if not chunks:
        print("no persistent chunks in the index", file=sys.stderr)
        return 1

    order = {c.chunk_id: i for i, c in enumerate(chunks)}
    chunks.sort(key=lambda c: (c.source_doc, c.page if c.page is not None else -1, order[c.chunk_id]))
    position = Counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "chunks.jsonl").open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps({
                "chunk_id": chunk.chunk_id,
                "source_doc": chunk.source_doc,
                "title": doc_title(chunk.source_doc),
                "page": chunk.page,
                "location": chunk.location,
                "position": position[chunk.source_doc],
                "chunk_type": chunk.chunk_type,
                "extraction_method": chunk.extraction_method,
                "text": chunk.text,
            }, ensure_ascii=False) + "\n")
            position[chunk.source_doc] += 1

    questions = json.loads(REFERENCE.read_text(encoding="utf-8"))["questions"]
    with (OUT_DIR / "eval_questions.jsonl").open("w", encoding="utf-8") as handle:
        for q in questions:
            handle.write(json.dumps({"id": q["id"], "question": q["question"]}, ensure_ascii=False) + "\n")

    types = Counter(c.chunk_type for c in chunks)
    print(f"{len(chunks)} chunks from {len(position)} documents ({dict(types)}), {len(questions)} eval questions")
    print(f"written to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
