# 2. Local Embeddings

Replace `gemini-embedding-001` with a local model on CPU. Decided.

## Model

**`BAAI/bge-base-en-v1.5`** (110M, 512 tokens, 768 dimensions), fine-tuned on AMU question-chunk pairs: the app uses the final model `bge-base-amu` ([Final model](#final-model-questions-for-every-chunk)). Fall back to `bge-small-en-v1.5` (33M) if too slow; `nomic-embed-text-v1.5` (137M) is the other candidate. Not `all-MiniLM-L6-v2`: it truncates at 256 tokens and chunks target 500.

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

Domain adaptation of the same model, so its size and query speed stay the same, aimed at the keyword-style questions where it lost to Gemini. Two runs: a first one on the 1,615 corpus questions (Kaggle notebook `finetune-bge-amu`, sections below up to Caveats), then the final one on questions for every chunk ([Final model](#final-model-questions-for-every-chunk), notebook `finetune/notebooks/embedding-finetune.ipynb`). **The final model is the one to use.**

### Training data

| | |
|---|---|
| Source | The 1,703 corpus questions the Qwen3-14B teacher wrote during data generation ([4](04-data-generation.md)), each paired with the text of the chunk it was written from (`round1_parsed.json`) |
| Excluded | The 88 validation questions in the 188-question comparison set; the 100 test questions were never in this set |
| Pairs | 1,615, over 936 distinct chunks from 144 documents |
| Labels | None needed beyond the pairing: no target vectors exist or are required |

### How it trains

Contrastive learning with `MultipleNegativesRankingLoss` (sentence-transformers): each step holds 64 questions and their 64 chunks (32 per GPU on two T4s); the model embeds all of them with its current weights, the outputs are gathered on one GPU, and the loss raises each question's similarity to its own chunk above the other 63 chunks in the step (in-batch negatives). Backpropagation updates the weights; the model produces all embeddings itself. A no-duplicates batch sampler keeps two questions about the same chunk out of one batch, so a chunk is never used as a wrong answer for its own twin.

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
| Epochs | 2 (about 26 steps each, about 52 in total) |
| Batch | 32 pairs per GPU; Kaggle ran both T4s (DataParallel), so 64 pairs per step |
| Learning rate | 2e-5, 10% warmup |
| Precision | fp16, Kaggle T4 x2 |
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

**Next options at that point:** (1) retrain with questions for every chunk and compare again; (2) take this model into the eval run; (3) try a stronger base model. Option 1 was done next: see [Final model](#final-model-questions-for-every-chunk).

### Caveats

- **Teacher style:** the pairs and the 188 comparison questions share the teacher's question style, so the comparison may flatter the fine-tuned model; the 66 human-written eval questions are the real test.
- **Shared chunks:** the teacher wrote two questions per chunk, so for 159 of the 188 held-out questions the source chunk also appears in training, paired with the other question. The model has seen those chunks, not the held-out questions. Results are reported separately for the 159 seen and the 29 unseen chunks; the unseen ones show how it generalises to new text.
- **Uneven coverage:** 936 of 4,727 chunks appear in training, so documents with few questions gain less (fixed in the final model).
- **Re-embedding:** every new version of the model means re-embedding the corpus (minutes on Kaggle).

## Final model: questions for every chunk

The first model gained mostly on chunks it had trained on. The corpus is fixed, so the final run gives every chunk training questions; no further retraining is needed until new documents are ingested. Kaggle notebook `embedding-finetune` (`finetune/notebooks/embedding-finetune.ipynb`), datasets `rag-finetune-input` and `rag-embed-pairs`. One run generates the missing questions, builds the pairs, trains and re-embeds.

### Data

| Step | Count |
|---|---|
| Existing pairs from data generation (`pairs_existing.jsonl`) | 4,579 over 2,785 chunks: 1,615 corpus questions, 1,308 follow-up first questions, 871 partly answered, 785 one-topic compound |
| Chunks with no question | 1,942 |
| New questions: Qwen3-14B-AWQ teacher (vLLM, T4 x2), 2 per uncovered chunk, same prompt, personas and styles as data generation, temperature 0.8 | 3,723 kept from 1,863 chunks (dropped: cut off, unparsable, or referring to "the passage") |
| Merged, minus the 188 held-out comparison questions, deduplicated by (question, chunk) | 8,301 |
| Dropped as too close to one of the 66 eval questions (bge-small cosine 0.85 or more) | 28 |
| **Final pairs** (`pairs_final.jsonl`) | **8,273** (8,219 distinct questions) **over 4,643 of 4,727 chunks (98.2%)**: 3,694 new, 1,615 corpus, 1,308 follow-up, 871 partly answered, 785 compound |

Sample new questions: "What is the age limit for Pre-Tib programme?", "what is the upper age limit for selection post in amu cadre recruitment rules?", "do i need a phd in a relavent field and 10 years experience to be considered for the assistant registrar position?" (typos come from the casual style, on purpose).

### Training

Same recipe as the first run: full fine-tune of `BAAI/bge-base-en-v1.5` (all 109M parameters), `MultipleNegativesRankingLoss`, no-duplicates sampler, 2 epochs, 32 pairs per GPU on two T4s (64 per step), learning rate 2e-5 with 10% warmup, fp16, seed 42, max sequence 512.

| | |
|---|---|
| Date | 2026-11-15, Kaggle T4 x2, sentence-transformers 5.7.0 |
| Steps | about 260 (130 per epoch) |
| Training time | 1,023 s (17 min) |
| Re-embedding 4,727 chunks | 163.2 s |
| Whole notebook (install, teacher, generation, pairs, training, re-embedding) | about 60 min |
| Model | `bge-base-amu`, 438 MB, same size and query speed as bge-base |
| Backup | `finetune/data/embed-final/` (model, chunk vectors, final pairs, log; git-ignored) |

| Step | 25 | 50 | 75 | 100 | 125 | 150 | 175 | 200 | 225 | 250 |
|---|---|---|---|---|---|---|---|---|---|---|
| Training loss | 1.415 | 0.712 | 0.590 | 0.493 | 0.493 | 0.390 | 0.354 | 0.388 | 0.357 | 0.318 |

### Results

Same 188 held-out questions and script (`eval/compare_embeddings.py`), question only, over all 4,727 chunks. None of the 188 questions is in the training pairs. All 188 source chunks now are, through other questions about them, which is the situation real users are in with this fixed corpus.

| Retrieval | Top 1 | Top 5 | Top 10 | Top 20 | MRR |
|---|---|---|---|---|---|
| BM25 only (unchanged) | 41.5% | 68.1% | 73.4% | 79.8% | 0.528 |
| Dense only, Gemini | 38.8% | 67.0% | 75.5% | 80.3% | 0.506 |
| Dense only, bge-base | 36.2% | 57.4% | 69.1% | 77.1% | 0.467 |
| Dense only, first fine-tune | 36.7% | 69.1% | 81.9% | 86.7% | 0.518 |
| **Dense only, final** | **45.2%** | **76.1%** | **86.2%** | **93.1%** | **0.593** |
| Hybrid (app), Gemini | 46.3% | 72.3% | 82.4% | 88.3% | 0.585 |
| Hybrid (app), bge-base | 44.1% | 69.7% | 79.3% | 85.1% | 0.550 |
| Hybrid (app), first fine-tune | 46.3% | 72.9% | 82.4% | 90.4% | 0.580 |
| **Hybrid (app), final** | **46.8%** | **77.1%** | **85.6%** | **91.0%** | **0.606** |

| Hybrid (app), per question against Gemini | Better | Worse | Same |
|---|---|---|---|
| bge-base | 34 | 58 | 96 |
| First fine-tune | 44 | 50 | 94 |
| **Final** | **51** | **39** | **98** |

**Difference from Gemini** (percentage points; positive means ahead of Gemini):

| Retrieval | Metric | bge-base | First fine-tune | Final |
|---|---|---|---|---|
| Hybrid (app) | Top 1 | -2.2 | 0.0 | +0.5 |
| Hybrid (app) | Top 5 | -2.6 | +0.6 | +4.8 |
| Hybrid (app) | Top 10 | -3.1 | 0.0 | +3.2 |
| Hybrid (app) | Top 20 | -3.2 | +2.1 | +2.7 |
| Hybrid (app) | MRR | -0.035 | -0.005 | +0.021 |
| Dense only | Top 1 | -2.6 | -2.1 | +6.4 |
| Dense only | Top 5 | -9.6 | +2.1 | +9.1 |
| Dense only | Top 10 | -6.4 | +6.4 | +10.7 |
| Dense only | Top 20 | -3.2 | +6.4 | +12.8 |
| Dense only | MRR | -0.039 | +0.012 | +0.087 |

**The 29 questions whose chunk the first model never saw** (hybrid; the final model has now trained on these chunks):

| Model | Top 1 | Top 5 | Top 20 | MRR |
|---|---|---|---|---|
| Gemini | 24.1% | 55.2% | 79.3% | 0.374 |
| bge-base | 17.2% | 37.9% | 65.5% | 0.275 |
| First fine-tune | 13.8% | 44.8% | 69.0% | 0.262 |
| Final | 17.2% | 51.7% | 72.4% | 0.320 |

On the other 159 (hybrid): MRR Gemini 0.623, bge-base 0.600, first fine-tune 0.638, final 0.658; top 5 75.5%, 75.5%, 78.0%, 81.8%.

Top dense score per question: Gemini median 0.834 (0.759-0.925), bge-base 0.741 (0.611-0.900), first fine-tune 0.650 (0.439-0.852), final 0.626 (0.397-0.880).

**Reading:**

- **The final model beats Gemini** in the app's hybrid search at every cut-off (top 5 77.1% against 72.3%, top 10 85.6% against 82.4%, MRR 0.606 against 0.585) and wins 51 questions to 39. Against bge-base before fine-tuning it gains 7.4 points at top 5 and 6.3 at top 10.
- **Dense search alone improves most:** MRR 0.467 (bge-base) to 0.593, now 0.087 ahead of Gemini; its top 20 of 93.1% is higher than any hybrid setup. Hybrid gains less because BM25 is unchanged and pulls the fused ranking back on some questions.
- **Covering every chunk worked:** on the 29 chunks the first model had not seen, MRR rose from 0.262 to 0.320 once they were in training, though it stays below Gemini there, so a few hard chunks remain.
- **Scores are lower again** (median 0.626), so the sufficiency and cache thresholds must be recalibrated for this model.
- **Real test still to come:** the 66 human-written eval questions, kept out of training by the 0.85 filter.

### Caveats

- **Teacher style:** the training questions and the 188 comparison questions come from the same teacher and prompt, so this comparison likely flatters the fine-tuned model; the eval set decides.
- **84 chunks still have no question** (generation failed or every question was dropped). They rely on the base model's general ability and BM25.
- **New documents** ingested later get the weaker "unseen" behaviour until questions are generated for them and the model is retrained with the same notebook.

## Steps

1. **Switch (done 2026-11-15).** Re-embed, not re-ingest:
   - `EMBEDDING_MODEL` now defaults to `./data/models/bge-base-amu` (the final model, copied from `finetune/data/embed-final/`). The embedder runs it on CPU through sentence-transformers. A name starting with `gemini` still selects Gemini.
   - `backend/scripts/swap_embeddings.py` wrote the Kaggle-computed vectors (`bge_base_chunks.npy`, `bge_base_ids.json`) into a recreated `chunks` collection, since the vector size drops from 3,072 to 768. Text and metadata are unchanged and BM25 is untouched, so no extraction, OCR or vision runs again. All 4,727 chunks were written.
   - The answer cache and session stores were cleared, since they held Gemini vectors.
   - Backups (git-ignored): `backend/data/chroma-gemini-backup`, `backend/data/answer_cache-gemini-backup`.
   - Check through the app's own `retrieve` and `fuse` on the 188 questions: top 5 77.1%, top 10 85.6%, MRR 0.605 (0.606 in the comparison; Chroma's search is approximate). That took 0.23 s per question including BM25, after a 22 s model load at start-up. All 800 backend tests pass.
   - Uploaded documents are now embedded on the laptop CPU (about 0.5 chunks per second measured, so about 2 min for a 60-chunk document) instead of by Gemini.
2. **Eval run** on the AMU set (run `bge-amu`, 2026-11-15). The six small tasks stay on Gemini, so the run measures the embedding swap alone. The sufficiency score gates were turned off for it (`SUFFICIENCY_LOW_THRESHOLD=0`, `SUFFICIENCY_HIGH_THRESHOLD=1` as environment variables), so the Gemini verdict decided every assessment and the scores could be calibrated afterwards.
   - Pipeline: 66 questions, 0 errors, 30.5 min (baseline 26.5). Several Gemini 503 overloads were retried successfully.
   - Sufficiency: 84 assessments, all decided by the model, none falling back.
   - Answer source: corpus 58, mixed 8 (baseline 57 and 9).
   - Non-answers: Q03, Q06, Q17, Q25, Q28, Q34, Q44, Q45, Q64, Q65. The baseline had Q06, Q17, Q25, Q28, Q34, Q45, Q52, Q64, Q65, so Q03 and Q44 are new and Q52 is now answered.
   - RAGAS scores (Groq `openai/gpt-oss-120b`, 62 scored questions, 77 min of scoring, 1.31M prompt tokens, three 429s):

     | Metric | baseline-amu (Gemini) | bge-amu | Change |
     |---|---|---|---|
     | Faithfulness | 0.839 | 0.829 | -0.010 |
     | Answer relevancy | 0.735 | 0.711 | -0.024 |
     | Context precision | 0.634 | 0.628 | -0.007 |
     | Context recall | 0.898 | 0.890 | -0.008 |
     | Same 54 questions answered from the corpus in both runs (`eval/compare_runs.py`) | F 0.843, AR 0.725, CP 0.675, CR 0.920 | F 0.850, AR 0.711, CP 0.659, CR 0.911 | +0.007, -0.015, -0.016, -0.009 |

     | Category (questions) | Faithfulness | Answer relevancy | Context precision | Context recall |
     |---|---|---|---|---|
     | Single-hop (30) | 0.83 to 0.80 | 0.72 to 0.68 | 0.58 to 0.62 | 0.83 to 0.82 |
     | Multi-hop (12) | 0.78 to 0.81 | 0.60 to 0.60 | 0.41 to 0.28 | 0.89 to 0.89 |
     | Table and chart (13) | 0.92 to 0.90 | 0.82 to 0.80 | 0.89 to 0.89 | 1.00 to 1.00 |
     | Keyword (7) | 0.82 to 0.86 | 0.85 to 0.87 | 0.79 to 0.78 | 1.00 to 1.00 |

   - Per question, by the sum of the four metrics: 6 worse by 0.5 or more and 3 better; the rest are close.
   - Worse:
     - **Q03** (women scholars' thesis extension) is a retrieval miss. The new model found the neighbouring chunk on the same page but not the one stating the two-year rule; the sufficiency check still passed and the answer declined.
     - **Q44** (NRI processing fee change) declined, although the corpus and web passages on the fee were in context. Its baseline answer was only partly right (recall 0).
     - **Q54** lost context precision (1.0 to 0).
     - **Q27, Q14, Q11** each lost faithfulness or relevancy with retrieval unchanged.
   - Better: **Q52** and **Q28** (now answered) and **Q25**.
   - Full run report: [eval/bge-amu-report.md](../eval/bge-amu-report.md).
   - **Reading:** end to end, the swap is level with Gemini. Every overall difference is under 0.025, within what one or two questions move on 62 (one question is 1.6 points). The clear retrieval gain on the 188 synthetic questions does not show up on the 66 human-written ones. Most of the loss is Q03 and Q44, and multi-hop context precision is the one weaker area. In return, the embedding step is local, free, and about 8 s faster per new question.
3. **Recalibrate thresholds (done).** The old values were tuned on Gemini scores and do not transfer.

   | | Gemini (baseline-amu) | bge-base-amu (bge-amu) |
   |---|---|---|
   | Top dense, answerable assessments | 0.760-0.925 | 0.464-0.842 (median 0.659) |
   | Top dense, out-of-corpus | 0.761-0.841 | 0.404-0.623 |
   | Highest score the model still called insufficient | 0.869 | 0.683 (Q50) |
   | Sufficiency HIGH (auto-pass at or above) | 0.90 | **0.72** |
   | Sufficiency LOW (auto-fail below) | 0.75 | **0.45** |
   | Cache paraphrase pairs | 0.978-0.981 | 0.697-0.935 |
   | Cache different-question pairs, highest | 0.966 | 0.910 |
   | Cache threshold | 0.975 | **0.93** |

   - Same rule as the baseline: HIGH sits above every insufficient verdict, since a false auto-pass skips web search; LOW sits just under the weakest answerable score.
   - Applied to this run, 15 of 84 assessments pass on score and 2 fail on score (Q63 and Q66, both out-of-corpus). All 17 agree with the recorded model verdicts, so the run's answers are what the new config produces.
   - The groups still overlap (answerable from 0.464, out-of-corpus up to 0.623), so the model verdict still decides most assessments: 67 of 84 here, against 79 of 84 in the baseline.
   - Cache: the paraphrase and different-question groups overlap, so 0.93 sits above every different pair. Only 1 of the 12 paraphrases (0.935) would hit, so the cache now mostly serves near repeats; the numbers-must-match rule still applies.
4. **Record the decision** in `docs/07-design-decisions.md`.

Doing this before data generation also makes web-rewrite retrieval free of API calls ([4](04-data-generation.md)).
