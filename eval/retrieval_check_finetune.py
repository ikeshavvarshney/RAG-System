"""Retrieval check for the fine-tuned expansion and web-rewrite outputs against the app's Gemini stages. Run from backend/:

    .venv/Scripts/python ../eval/retrieval_check_finetune.py expansion ../finetune/data/model-v1
    .venv/Scripts/python ../eval/retrieval_check_finetune.py web ../finetune/data/model-v1
"""

import asyncio
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.core.config import settings
from app.ingestion.indexer import get_keyword_index, get_vector_store
from app.query import expansion, llm, web_search
from app.query.fusion import fuse
from app.query.retrieval import retrieve
from app.shared.session_store import PERSISTENT_SCOPE

MODE, RUN = sys.argv[1], Path(sys.argv[2])
STAGES = Path(__file__).resolve().parents[1] / "finetune/data/run-v7/stages"
WEB_ROWS = 60
RETRIES, RETRY_WAIT = 6, 30


def field(prompt, name):
    found = re.search(rf"<{name}>(.*?)</{name}>", prompt, re.S)
    return found.group(1).strip() if found else ""


def norm(text):
    return " ".join(text.lower().split())


async def retry(make):
    for attempt in range(RETRIES):
        try:
            return await make()
        except Exception:  # noqa: BLE001 - rate limits: wait and retry
            if attempt == RETRIES - 1:
                raise
            await asyncio.sleep(RETRY_WAIT * (attempt + 1))


def load(name):
    path = RUN / name
    return {r["id"]: r for r in map(json.loads, open(path, encoding="utf-8"))} if path.exists() else {}


def save(name, rec):
    with open(RUN / name, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


async def run_expansion(rows):
    parsed = json.loads((STAGES / "round1_parsed.json").read_text(encoding="utf-8"))
    chunk_of = {norm(r["question"]): r["chunk"] for b in ("corpus", "test") for r in parsed[b]}
    rows = [r for r in rows if r["task"] == "expansion" and norm(field(r["prompt"], "question")) in chunk_of]
    done = load("retrieval_expansion.jsonl")
    store, index = get_vector_store(), get_keyword_index()
    wanted = settings.EXPANSION_COUNT - 1
    print(f"{len(rows)} expansion rows with a known source chunk, {len(done)} done")

    async def rank(question, queries, gold):
        result = await retrieve(question, queries, vector_store=store, keyword_index=index,
                                corpus_scope=PERSISTENT_SCOPE, top_k=settings.RETRIEVAL_TOP_K)
        ids = [c.chunk_id for c in fuse(result, dense_weight=settings.FUSION_DENSE_WEIGHT, k=settings.RRF_K)]
        return ids.index(gold) + 1 if gold in ids else None

    for r in rows:
        if r["id"] in done:
            continue
        question = field(r["prompt"], "question")
        gold = chunk_of[norm(question)]
        student = expansion._clean_variants(llm.parse_json(r["pred"]), question)[:wanted]
        text = await retry(lambda: llm.generate("query_expansion", expansion._PROMPT.format(count=wanted, question=question),
                                                expansion._MAX_OUTPUT_TOKENS))
        gemini = expansion._clean_variants(llm.parse_json(text), question)[:wanted]
        rec = {"id": r["id"], "source": r["source"], "question": question, "gold": gold,
               "gemini_variants": gemini, "student_variants": student}
        for name, variants in (("none", []), ("gemini", gemini), ("student", student)):
            rec[f"rank_{name}"] = await retry(lambda v=variants: rank(question, [question, *v], gold))
        save("retrieval_expansion.jsonl", rec)
        done[r["id"]] = rec
        if len(done) % 20 == 0:
            print(len(done), "done", flush=True)

    print(f"\n{'queries':22}{'hit@5':>8}{'hit@10':>8}{'hit@20':>8}{'MRR':>8}")
    for name, label in (("none", "question only"), ("gemini", "+ Gemini variants"), ("student", "+ fine-tuned variants")):
        ranks = [d[f"rank_{name}"] for d in done.values()]
        n = len(ranks)
        hit = lambda k: sum(1 for x in ranks if x and x <= k) / n
        mrr = sum(1 / x for x in ranks if x) / n
        print(f"{label:22}{hit(5):>8.1%}{hit(10):>8.1%}{hit(20):>8.1%}{mrr:>8.3f}")


async def run_web(rows):
    rows = [r for r in rows if r["task"] == "web_rewrite" and r["source"].split(" ")[0] in ("corpus", "partial")]
    rows = random.Random(42).sample(rows, min(WEB_ROWS, len(rows)))
    done = load("retrieval_web.jsonl")
    print(f"{len(rows)} web rows, {len(done)} done")

    async def search(query, question):
        response = await asyncio.to_thread(web_search._search_sync, query)
        found = web_search.normalize_results(response, query)
        kept, _ = await asyncio.to_thread(web_search.filter_relevant, question, found)
        urls = [c.metadata.get("source_url") or c.chunk_id for c in found]
        return {"urls": urls, "relevant": len(kept), "amu": sum("amu.ac.in" in (u or "") for u in urls)}

    for r in rows:
        if r["id"] in done:
            continue
        question, missing = field(r["prompt"], "question"), field(r["prompt"], "missing")
        focus = f"Search only for the part of the question the document does not cover: {missing}\n" if missing else ""
        prompt = web_search._REWRITE_PROMPT.format(focus=focus, question=question, excerpts=field(r["prompt"], "excerpts"))
        text = await retry(lambda: llm.generate("query_web_rewrite", prompt, web_search._REWRITE_MAX_OUTPUT_TOKENS))
        gemini = " ".join(text.split()).strip("\"'` ")[: settings.WEB_SEARCH_QUERY_MAX_CHARS] or question
        student = r["pred"].strip()[: settings.WEB_SEARCH_QUERY_MAX_CHARS]
        rec = {"id": r["id"], "source": r["source"], "question": question, "gemini_query": gemini,
               "student_query": student, "gemini": await search(gemini, question),
               "student": await search(student, question) if norm(student) != norm(gemini) else None}
        if rec["student"] is None:
            rec["student"] = rec["gemini"]
        save("retrieval_web.jsonl", rec)
        done[r["id"]] = rec

    recs = list(done.values())
    n = len(recs)
    same = sum(norm(d["gemini_query"]) == norm(d["student_query"]) for d in recs)
    overlap = [len(set(d["gemini"]["urls"]) & set(d["student"]["urls"])) / max(1, len(set(d["gemini"]["urls"]) | set(d["student"]["urls"])))
               for d in recs]
    print(f"\n{n} questions, identical queries {same}, mean URL overlap {sum(overlap) / n:.1%}")
    for who in ("gemini", "student"):
        res = [d[who] for d in recs]
        total = sum(len(x["urls"]) for x in res)
        print(f"{who:8} results {total}, relevant to the question {sum(x['relevant'] for x in res)} "
              f"({sum(x['relevant'] for x in res) / max(1, total):.1%}), on amu.ac.in {sum(x['amu'] for x in res)}, "
              f"questions with at least one relevant result {sum(x['relevant'] > 0 for x in res)}")
    words = {who: sum(len(d[f"{who}_query"].split()) for d in recs) / n for who in ("gemini", "student")}
    print(f"mean query words: gemini {words['gemini']:.1f}, student {words['student']:.1f}")


async def main():
    rows = [dict(json.loads(line), id=i) for i, line in enumerate(open(RUN / "predictions.jsonl", encoding="utf-8"))]
    await (run_expansion(rows) if MODE == "expansion" else run_web(rows))


asyncio.run(main())
