"""Compare retrieval with Gemini and local embedders on held-out AMU questions with a known source chunk.
Run from backend/; each local embedder is label=<dir with bge_base_chunks.npy and bge_base_ids.json>=<model name or path>:

    .venv/Scripts/python ../eval/compare_embeddings.py ../finetune/data/model-v1 \
        bge-base=<dir>=BAAI/bge-base-en-v1.5 bge-base-amu=<dir>=<dir>/bge-base-amu

The "gemini" baseline reads the Chroma index and the configured embedder. Since the switch to bge-base-amu,
run it with CHROMA_PATH=./data/chroma-gemini-backup and EMBEDDING_MODEL=gemini-embedding-001.
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.core.config import settings
from app.ingestion.embedder import embed_queries
from app.ingestion.indexer import get_keyword_index, get_vector_store
from app.shared.session_store import PERSISTENT_SCOPE

RUN = Path(sys.argv[1])
LOCAL = [arg.split("=", 2) for arg in sys.argv[2:]]
TOP_K, RRF_K, DENSE_WEIGHT = settings.RETRIEVAL_TOP_K, settings.RRF_K, settings.FUSION_DENSE_WEIGHT


def ranked_ids(matrix, ids, query):
    scores = matrix @ np.asarray(query, dtype=np.float32)
    order = np.argsort(-scores)
    return [ids[i] for i in order], float(scores[order[0]])


def fused(dense, keyword):
    score = {}
    for weight, hits in ((DENSE_WEIGHT, dense[:TOP_K]), (1 - DENSE_WEIGHT, keyword)):
        for rank, cid in enumerate(hits, start=1):
            score[cid] = score.get(cid, 0.0) + weight / (RRF_K + rank)
    return sorted(score, key=score.get, reverse=True)


def rank_of(ids, gold):
    return ids.index(gold) + 1 if gold in ids else None


def line(label, ranks):
    n = len(ranks)
    hit = lambda k: sum(1 for x in ranks if x and x <= k) / n
    mrr = sum(1 / x for x in ranks if x) / n
    return f"{label:34}{hit(1):>7.1%}{hit(5):>7.1%}{hit(10):>7.1%}{hit(20):>7.1%}{mrr:>7.3f}"


def main():
    from sentence_transformers import SentenceTransformer

    rows = [json.loads(line) for line in open(RUN / "retrieval_expansion.jsonl", encoding="utf-8")]
    questions, golds = [r["question"] for r in rows], [r["gold"] for r in rows]

    got = get_vector_store()._collection.get(where={"corpus_scope": PERSISTENT_SCOPE}, include=["embeddings"])
    gem_ids = list(got["ids"])
    gem = np.asarray(got["embeddings"], dtype=np.float32)
    gem /= np.linalg.norm(gem, axis=1, keepdims=True)
    configs = {"gemini": (gem, gem_ids, [np.asarray(v, dtype=np.float32) / np.linalg.norm(v)
                                         for v in embed_queries(questions)])}
    known = set(gem_ids)
    for label, vector_dir, model_name in LOCAL:
        ids = json.load(open(Path(vector_dir) / "bge_base_ids.json"))
        matrix = np.load(Path(vector_dir) / "bge_base_chunks.npy")
        keep = [i for i, cid in enumerate(ids) if cid in known]
        model = SentenceTransformer(model_name, device="cpu")
        configs[label] = (matrix[keep], [ids[i] for i in keep], model.encode(questions, normalize_embeddings=True))
    print(f"{len(rows)} questions, {len(gem_ids)} chunks, golds in index {sum(g in known for g in golds)}")

    index = get_keyword_index()
    keyword = [[cid for cid, _ in index.search(q, TOP_K, corpus_scope=PERSISTENT_SCOPE)] for q in questions]
    results = {}
    for name, (matrix, ids, query_vectors) in configs.items():
        dense, hybrid, tops = [], [], []
        for qv, gold, kw in zip(query_vectors, golds, keyword):
            order, top = ranked_ids(matrix, ids, qv)
            dense.append(rank_of(order, gold))
            hybrid.append(rank_of(fused(order, kw), gold))
            tops.append(top)
        results[name] = {"dense": dense, "hybrid": hybrid, "top": tops}

    print(f"\n{'':34}{'top1':>7}{'top5':>7}{'top10':>7}{'top20':>7}{'MRR':>7}")
    print(line("BM25 only (unchanged)", [rank_of(kw, g) for kw, g in zip(keyword, golds)]))
    for kind in ("dense", "hybrid"):
        for name, res in results.items():
            print(line(f"{kind} {'only' if kind == 'dense' else '(app)'}, {name}", res[kind]))
    for name, res in results.items():
        t = np.asarray(res["top"])
        print(f"top dense score, {name}: median {np.median(t):.3f}, min {t.min():.3f}, max {t.max():.3f}")
    base = results["gemini"]["hybrid"]
    for name, res in results.items():
        if name == "gemini":
            continue
        better = sum(1 for x, y in zip(base, res["hybrid"]) if (y or 999) < (x or 999))
        worse = sum(1 for x, y in zip(base, res["hybrid"]) if (y or 999) > (x or 999))
        print(f"hybrid, {name} against gemini, per question: better {better}, worse {worse}, same {len(base) - better - worse}")

    with open(RUN / "embedding_comparison.jsonl", "w", encoding="utf-8") as f:
        for i, q in enumerate(questions):
            rec = {"question": q, "gold": golds[i]}
            for name, res in results.items():
                rec.update({f"{name}_dense": res["dense"][i], f"{name}_hybrid": res["hybrid"][i], f"{name}_top": res["top"][i]})
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


main()
