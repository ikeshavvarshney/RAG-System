# 2. Local Embeddings

Replace `gemini-embedding-001` with a local model on CPU. Decided.

## Model

**`BAAI/bge-base-en-v1.5`** (110M, 512 tokens, 768 dimensions). Fall back to `bge-small-en-v1.5` (33M) if too slow; `nomic-embed-text-v1.5` (137M) is the other candidate. Not `all-MiniLM-L6-v2`: it truncates at 256 tokens and chunks target 500.

## Latency and cost (measured)

Measured 2026-11-15 on the development laptop: Intel Core i5-6300U (2 cores, 4 threads, 2016), 8 GB RAM, no GPU, torch 2.14 CPU, sentence-transformers 6.1. Gemini through the app's own `embed_queries` (key rotation included), with fresh text so the embedding cache is bypassed.

| Step | `gemini-embedding-001` | `bge-base-en-v1.5` (local CPU) |
|---|---|---|
| Embed 1 question | | 168 ms (median of 5) |
| Embed 4 queries (question plus 3 expansion variants, one pipeline query) | 8.4-9.4 s (3 runs: 9,431, 8,618, 8,368 ms) | 381 ms (median of 5) |
| Embed one 500-token chunk | API call | about 1.9 s (0.54 chunks per second, 95 chunks spread across the corpus, batch 16) |
| Re-embed all 4,727 chunks | | about 147 minutes on the laptop |
| Model load | none | 124 s the first time (includes the 440 MB download); a few seconds per backend start afterwards, about 0.5 GB RAM |

- **Query pipeline:** an uncached question gets about 8 seconds faster at the embedding step, and that step no longer depends on Gemini quotas or the network. Repeated questions already hit the embedding cache and see no change.
- **Re-embedding:** too slow for this laptop at 147 minutes, so it runs once on Kaggle's GPU instead (minutes), and the vectors are written into Chroma locally.
- **Future ingestion:** new documents embed locally at about 2 seconds per chunk; fine for a few documents, slow for a large batch.

## Retrieval quality (measured)

Before switching, both embedders were compared on the same 188 held-out AMU questions used in the training report's retrieval check (100 test, 88 validation; each written from one known chunk, never in training). Script: `eval/compare_embeddings.py`; per-question ranks in `finetune/data/model-v1/embedding_comparison.jsonl`.

- **Chunk vectors:** Gemini from the current Chroma collection; bge-base computed on a Kaggle T4 (notebook `embed-chunks-bge`: 4,727 chunks in 143.5 s, against about 147 minutes on the laptop), from the same chunk text the app embeds.
- **Query vectors:** Gemini through the app's `embed_queries`; bge-base locally, with and without its recommended query instruction ("Represent this sentence for searching relevant passages: ").
- **Search:** the question only (no expansion), over all 4,727 chunks. "Hybrid" is the app's retrieval: dense top 20 plus BM25 top 20, weighted RRF (dense weight 0.5, k 60). The score is the rank of the source chunk.

| Retrieval | Top 1 | Top 5 | Top 10 | Top 20 | MRR |
|---|---|---|---|---|---|
| BM25 only (unchanged by the swap) | 41.5% | 68.1% | 73.4% | 79.8% | 0.528 |
| Dense only, Gemini | 38.8% | 67.0% | 75.5% | 80.3% | 0.506 |
| Dense only, bge-base | 36.2% | 57.4% | 69.1% | 77.1% | 0.467 |
| Dense only, bge-base + instruction | 37.8% | 56.9% | 67.6% | 76.6% | 0.473 |
| **Hybrid (app), Gemini** | **46.3%** | **72.3%** | **82.4%** | **88.3%** | **0.585** |
| **Hybrid (app), bge-base** | **44.1%** | **69.7%** | **79.3%** | **85.1%** | **0.550** |
| Hybrid (app), bge-base + instruction | 43.6% | 68.6% | 78.7% | 83.5% | 0.549 |

| Change with bge-base | Dense only | Hybrid (what users get) |
|---|---|---|
| Top 5 | -9.6 points | -2.6 points |
| Top 10 | -6.4 points | -3.1 points |
| Top 20 | -3.2 points | -3.2 points |
| MRR | -0.039 | -0.035 |
| Per question (rank of the source chunk) | better 58, worse 72, same 58 | better 34, worse 58, same 96 |
| Source chunk in hybrid top 10 | | lost on 13 questions, gained on 7 |

- **The embedder alone is clearly weaker** (dense top 5 down almost 10 points), as public benchmarks suggest.
- **Hybrid search absorbs most of it:** BM25 is unchanged and carries exact terms, so the drop users would see is about 3 points at every cut-off. That is within the planned limit (5 points at top 10).
- **The query instruction does not help** on this corpus (slightly worse in hybrid), so queries are embedded plain.
- **Losses are mostly short keyword-style questions** ("ltc htc application form details", "minimum percentage needed for certificate in turkish amu") where Gemini's vectors matched the form or course name better.
- **Scores sit lower:** the top dense score per question has median 0.834 (range 0.759-0.925) with Gemini against 0.741 (0.611-0.900) with bge-base. With today's sufficiency thresholds (0.90 and 0.75) most questions would fall below 0.75 and trigger web search, so the thresholds must be recalibrated (step 3 below), and the cache threshold too.

**Decision:** go ahead with bge-base. About 3 points of retrieval recall buys an embedding step about 8 seconds faster per new question, with no Gemini quota or network dependence. Stronger local candidates (`bge-large-en-v1.5`, `nomic-embed-text-v1.5`, `snowflake-arctic-embed-m-v1.5`, `EmbeddingGemma-300M`, `Qwen3-Embedding-0.6B`) can be compared with the same script. First step chosen: fine-tune bge-base on AMU question-chunk pairs (below).

## Fine-tuning bge-base on AMU pairs

Domain adaptation of the same model, so its size and query speed stay the same, aimed at the keyword-style questions where it lost to Gemini. Kaggle notebook `finetune-bge-amu`, dataset `rag-embed-pairs`.

### Training data

| | |
|---|---|
| Source | The 1,703 corpus questions the Qwen3-14B teacher wrote during data generation ([4](04-data-generation.md)), each paired with the text of the chunk it was written from (`round1_parsed.json`) |
| Excluded | The 88 validation questions in the 188-question comparison set; the 100 test questions were never in this set |
| Pairs | 1,615, over 936 distinct chunks from 144 documents |
| Labels | None needed beyond the pairing: no target vectors exist or are required |

### How it trains

Contrastive learning with `MultipleNegativesRankingLoss` (sentence-transformers): each batch holds 32 questions and their 32 chunks; the model embeds all 64 with its current weights, and the loss raises each question's similarity to its own chunk above the other 31 chunks in the batch (in-batch negatives). Backpropagation updates the weights; the model produces all embeddings itself. A no-duplicates batch sampler keeps two questions about the same chunk out of one batch, so a chunk is never used as a wrong answer for its own twin.

### What is trained

Full fine-tuning: all weights, not LoRA (109M parameters fit a T4 easily).

| Part | Parameters |
|---|---|
| Token and position embeddings (30,522-token vocabulary) | about 23.8M |
| 12 transformer layers (hidden 768, 12 heads, feed-forward 3,072), about 7.1M each | about 85M |
| **Trainable in total** | **about 109M (100%)** |

BERT's pooler layer is unused (bge takes the first-token vector, normalised), so it gets no updates.

### Settings

| Setting | Value |
|---|---|
| Base | `BAAI/bge-base-en-v1.5`, max sequence 512 tokens |
| Epochs | 2 (about 50 steps each, about 100 in total) |
| Batch | 32 pairs (64 texts) |
| Learning rate | 2e-5, 10% warmup |
| Precision | fp16, Kaggle T4 |
| Seed | 42 |

### Expected time

| Step | Time |
|---|---|
| Kaggle start-up and model download | about 2-3 min |
| Training (about 100 steps) | about 2-4 min |
| Re-embed all 4,727 chunks with the fine-tuned model | about 2.5 min |
| Save the model (about 440 MB) | under 1 min |
| Local comparison (download, then the 188 questions) | about 2-3 min |

### Run

| | |
|---|---|
| Date | 2026-11-15, Kaggle T4, sentence-transformers 5.7.0 |
| Training | 194 s (2 epochs, 1,615 pairs) |
| Re-embedding 4,727 chunks | 141.7 s |
| Model saved | `bge-base-amu`, 433 MB, same architecture and query speed as bge-base |

### Results

Same 188 held-out questions and the same script as above (`eval/compare_embeddings.py`), question only, over all 4,727 chunks.

| Retrieval | Top 1 | Top 5 | Top 10 | Top 20 | MRR |
|---|---|---|---|---|---|
| BM25 only (unchanged) | 41.5% | 68.1% | 73.4% | 79.8% | 0.528 |
| Dense only, Gemini | 38.8% | 67.0% | 75.5% | 80.3% | 0.506 |
| Dense only, bge-base | 36.2% | 57.4% | 69.1% | 77.1% | 0.467 |
| Dense only, bge-base fine-tuned | 36.7% | 69.1% | 81.9% | 86.7% | 0.518 |
| **Hybrid (app), Gemini** | **46.3%** | **72.3%** | **82.4%** | **88.3%** | **0.585** |
| Hybrid (app), bge-base | 44.1% | 69.7% | 79.3% | 85.1% | 0.550 |
| **Hybrid (app), bge-base fine-tuned** | **46.3%** | **72.9%** | **82.4%** | **90.4%** | **0.580** |

Per question in hybrid search, against Gemini: bge-base better 34, worse 58; fine-tuned better 44, worse 50 (94 the same).

Split by whether the question's source chunk was in training (paired with the other question about it):

| Questions | Retrieval | Gemini top 5 / top 10 / MRR | bge-base | Fine-tuned |
|---|---|---|---|---|
| Seen chunk (159) | Dense | 69.2% / 77.4% / 0.524 | 61.6% / 73.6% / 0.503 | **74.8% / 86.8% / 0.562** |
| Seen chunk (159) | Hybrid | 75.5% / 84.9% / 0.623 | 75.5% / 82.4% / 0.600 | **78.0% / 86.8% / 0.638** |
| Unseen chunk (29) | Dense | **55.2% / 65.5% / 0.410** | 34.5% / 44.8% / 0.272 | 37.9% / 55.2% / 0.281 |
| Unseen chunk (29) | Hybrid | **55.2% / 69.0% / 0.374** | 37.9% / 62.1% / 0.275 | 44.8% / 58.6% / 0.262 |

Top dense score per question: Gemini median 0.834 (0.759-0.925), bge-base 0.741 (0.611-0.900), fine-tuned 0.650 (0.439-0.852).

### Improvement from fine-tuning

**bge-base before and after fine-tuning** (all 188 questions; points are percentage points):

| Retrieval | Metric | bge-base | Fine-tuned | Change |
|---|---|---|---|---|
| Hybrid (app) | Top 1 | 44.1% | 46.3% | +2.2 |
| Hybrid (app) | Top 5 | 69.7% | 72.9% | +3.2 |
| Hybrid (app) | Top 10 | 79.3% | 82.4% | +3.1 |
| Hybrid (app) | Top 20 | 85.1% | 90.4% | +5.3 |
| Hybrid (app) | MRR | 0.550 | 0.580 | +0.030 |
| Dense only | Top 1 | 36.2% | 36.7% | +0.5 |
| Dense only | Top 5 | 57.4% | 69.1% | +11.7 |
| Dense only | Top 10 | 69.1% | 81.9% | +12.8 |
| Dense only | Top 20 | 77.1% | 86.7% | +9.6 |
| Dense only | MRR | 0.467 | 0.518 | +0.051 |

| Per question, fine-tuned against bge-base | Dense only | Hybrid (app) |
|---|---|---|
| Source chunk ranked higher | 84 | 52 |
| Ranked lower | 40 | 28 |
| Same rank | 64 | 108 |
| Source chunk moved into the top 10 | 28 | 11 |
| Dropped out of the top 10 | 4 | 5 |

**Gap to Gemini, before and after** (bge minus Gemini; negative means behind Gemini):

| Retrieval | Metric | bge-base | Fine-tuned |
|---|---|---|---|
| Hybrid (app) | Top 5 | -2.6 | +0.6 |
| Hybrid (app) | Top 10 | -3.1 | 0.0 |
| Hybrid (app) | Top 20 | -3.2 | +2.1 |
| Hybrid (app) | MRR | -0.035 | -0.005 |
| Hybrid (app) | Questions worse / better than Gemini | 58 / 34 | 50 / 44 |
| Dense only | Top 5 | -9.6 | +2.1 |
| Dense only | Top 10 | -6.4 | +6.4 |
| Dense only | Top 20 | -3.2 | +6.4 |
| Dense only | MRR | -0.039 | +0.012 |

**Change by whether the source chunk was in training:**

| Questions | Retrieval | Top 5 | Top 10 | MRR |
|---|---|---|---|---|
| Seen chunk (159) | Dense | 61.6% to 74.8% (+13.2) | 73.6% to 86.8% (+13.2) | 0.503 to 0.562 (+0.059) |
| Seen chunk (159) | Hybrid | 75.5% to 78.0% (+2.5) | 82.4% to 86.8% (+4.4) | 0.600 to 0.638 (+0.038) |
| Unseen chunk (29) | Dense | 34.5% to 37.9% (+3.4) | 44.8% to 55.2% (+10.4) | 0.272 to 0.281 (+0.009) |
| Unseen chunk (29) | Hybrid | 37.9% to 44.8% (+6.9) | 62.1% to 58.6% (-3.5) | 0.275 to 0.262 (-0.013) |

In short: fine-tuning turned a 3-point deficit against Gemini into a tie in the app's hybrid search (top 10 79.3% to 82.4%, the same as Gemini), and lifted the embedder on its own by about 12 points at top 5 and top 10, from clearly behind Gemini to ahead of it. The gain is large on chunks seen in training and small or mixed on unseen ones (29 questions, so one question moves a figure by 3.4 points).

**Reading:**

- **Overall the fine-tuned model closes the gap:** in the app's hybrid search it matches Gemini (top 10 82.4% both, top 20 90.4% against 88.3%, MRR 0.580 against 0.585), up from bge-base's 3-point deficit. Its dense search alone beats Gemini (top 10 81.9% against 75.5%).
- **Most of the gain is on chunks it trained on.** On the 29 questions whose chunk it never saw, dense search improves over bge-base (top 10 44.8% to 55.2%) but stays below Gemini, and hybrid shows no clear gain. With 29 questions one question is 3.4 points, so this part is noisy, but the direction is clear: it learned these chunks more than general AMU retrieval.
- **That is still useful for this app,** whose corpus is fixed: a model trained on questions about every chunk would get the "seen" behaviour everywhere. Training used the 1,703 corpus questions, which cover 948 chunks; the other generated questions with known chunks (1,308 follow-up first questions, 877 partly answered, 1,660 compound) raise coverage to 2,853 of 4,727 chunks. New documents ingested later would get the weaker "unseen" behaviour until the model is retrained.
- **Scores shift lower again** (median 0.650), so the sufficiency and cache thresholds must be recalibrated for whichever model is used.
- **Real test still to come:** these questions share the teacher's style; the 66 human-written eval questions decide.

**Next options:** (1) retrain on all generated question-chunk pairs (about 5,500 pairs, 2,853 chunks) and compare again; (2) take the current fine-tuned model into the eval run; (3) try a stronger base model (above) for better unseen-chunk generalisation.

### Caveats

- **Teacher style:** the pairs and the 188 comparison questions share the teacher's question style, so the comparison may flatter the fine-tuned model; the 66 human-written eval questions are the real test.
- **Shared chunks:** the teacher wrote two questions per chunk, so for 159 of the 188 held-out questions the source chunk also appears in training, paired with the other question. The model has seen those chunks, not the held-out questions. Results are reported separately for the 159 seen and the 29 unseen chunks; the unseen ones show how it generalises to new text.
- **Uneven coverage:** 936 of 4,727 chunks appear in training, so documents with few questions gain less.
- **Re-embedding:** every new version of the model means re-embedding the corpus (minutes on Kaggle).

## Steps

1. **Re-embed, not re-ingest.** The chunk vectors are already computed on Kaggle (above). Chroma stores every chunk's text (text, OCR and vision output). A script reads the stored chunks, embeds them with the new model and writes a new collection, as `backend/scripts/ingest_naive.py` does. No extraction or vision runs again; BM25 is unchanged. Clear the semantic cache.
2. **Eval run** on the AMU set.
3. **Recalibrate thresholds** from that run: sufficiency cut-offs from the recorded top dense scores (as done for the baseline), the cache threshold with `eval/calibrate_cache.py`. Old values were tuned on Gemini scores and will not transfer.
4. **Record the decision** in `docs/07-design-decisions.md`.

Doing this before data generation also makes web-rewrite retrieval free of API calls ([4](04-data-generation.md)).
