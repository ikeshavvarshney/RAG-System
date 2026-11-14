# 2. Local Embeddings

Replace `gemini-embedding-001` with a local model on CPU. Decided.

## Model

**`BAAI/bge-base-en-v1.5`** (110M, 512 tokens, 768 dimensions). Fall back to `bge-small-en-v1.5` (33M) if too slow; `nomic-embed-text-v1.5` (137M) is the other candidate. Not `all-MiniLM-L6-v2`: it truncates at 256 tokens and chunks target 500.

## Cost on the laptop

- Re-embedding the AMU corpus (4,727 chunks): about 15-30 minutes with bge-base.
- A question and its expansions: tens of milliseconds.

## Steps

1. **Re-embed, not re-ingest.** Chroma stores every chunk's text (text, OCR and vision output). A script reads the stored chunks, embeds them with the new model and writes a new collection, as `backend/scripts/ingest_naive.py` does. No extraction or vision runs again; BM25 is unchanged. Clear the semantic cache.
2. **Eval run** on the AMU set.
3. **Recalibrate thresholds** from that run: sufficiency cut-offs from the recorded top dense scores (as done for the baseline), the cache threshold with `eval/calibrate_cache.py`. Old values were tuned on Gemini scores and will not transfer.
4. **Record the decision** in `docs/07-design-decisions.md`.

Doing this before data generation also makes web-rewrite retrieval free of API calls ([4](04-data-generation.md)).
