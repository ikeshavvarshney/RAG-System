# Evaluation: Local Embeddings (bge-base-amu)

RAGAS run `bge-amu`: the AMU set with the fine-tuned local embedder in place of Gemini embeddings. Everything else matches [`baseline-amu`](baseline-amu-report.md), so the difference measures the embedding swap alone. Model and training: [finetune/02-embeddings.md](../finetune/02-embeddings.md).

## Setup

| Item | Value |
|---|---|
| Run | `bge-amu`, 2026-11-15 |
| Corpus and questions | Same as baseline: AMU, 4,727 chunks; `reference_set.json` 1.0-amu, 66 questions (62 scored, 4 out-of-corpus) |
| Embeddings | `bge-base-amu` (bge-base-en-v1.5 fine-tuned on 8,273 AMU question-chunk pairs), local CPU, 768 dimensions |
| Language model (all stages, including the six small tasks) | Gemini `gemini-3.5-flash-lite`, unchanged |
| Retrieval, reranker, web search, judge | Unchanged from the baseline (Groq `openai/gpt-oss-120b`) |
| Sufficiency during the run | Score gates off (low 0, high 1), so the model verdict decided all 84 assessments; thresholds were calibrated from this run afterwards |

## Results

| Metric | baseline-amu | bge-amu | Change |
|---|---|---|---|
| Faithfulness | 0.839 | 0.829 | -0.010 |
| Answer relevancy | 0.735 | 0.711 | -0.024 |
| Context precision | 0.634 | 0.628 | -0.007 |
| Context recall | 0.898 | 0.890 | -0.008 |

On the 54 questions answered from the corpus in both runs (`eval/compare_runs.py`): faithfulness +0.007, answer relevancy -0.015, context precision -0.016, context recall -0.009.

| Category (questions) | Faithfulness | Answer relevancy | Context precision | Context recall |
|---|---|---|---|---|
| Single-hop (30) | 0.83 to 0.80 | 0.72 to 0.68 | 0.58 to 0.62 | 0.83 to 0.82 |
| Multi-hop (12) | 0.78 to 0.81 | 0.60 to 0.60 | 0.41 to 0.28 | 0.89 to 0.89 |
| Table and chart (13) | 0.92 to 0.90 | 0.82 to 0.80 | 0.89 to 0.89 | 1.00 to 1.00 |
| Keyword (7) | 0.82 to 0.86 | 0.85 to 0.87 | 0.79 to 0.78 | 1.00 to 1.00 |

## Pipeline behaviour

| | baseline-amu | bge-amu |
|---|---|---|
| Errors | 0 | 0 (Gemini 503 overloads retried) |
| Answer source (62 scored) | corpus 56, mixed 6 | corpus 58, mixed 4 |
| Non-answers (all 66) | 9 | 10: Q03 and Q44 new, Q52 now answered |
| Wall-clock per question | median 19.1 s, mean 24.1 s | median 22.3 s, mean 27.8 s |
| Total pipeline time | 26.5 min | 30.5 min |
| Top dense score, answerable | 0.760-0.925 | 0.464-0.842 |
| Top dense score, out-of-corpus | 0.761-0.841 | 0.404-0.623 |

The run was slower overall despite faster local query embedding, mostly from Gemini 503 retry waits during this run.

## Important points

- **Level with the baseline.** Every metric is within 0.025. With 62 questions one question moves an average by 1.6 points, so this is within noise. Per question (sum of the four metrics), 6 got worse by 0.5 or more and 3 got better.
- **The synthetic retrieval gain did not carry over.** On the 188 teacher-written questions the model beat Gemini (hybrid MRR 0.606 against 0.585), but not on these 66 human-written ones. Fine-tuning matched the teacher's question style more than real users'.
- **Main losses:**
  - **Q03** (women scholars' thesis extension) is a retrieval miss: the neighbouring chunk on the same page came back, the one with the two-year rule did not.
  - **Q44** (NRI fee change) declined although the fee passages were in context. Its baseline answer was only partly right.
  - **Multi-hop context precision** fell from 0.41 to 0.28, the one weaker area.
- **Gains:** Q52 and Q28 are now answered, and Q25 improved.
- **Thresholds recalibrated from this run:** sufficiency high 0.90 to 0.72 and low 0.75 to 0.45, cache 0.975 to 0.93. With them, 15 assessments pass and 2 fail on score; all 17 agree with the recorded model verdicts, so this run's answers are what the current config produces.
- **What the swap buys:** query embedding is local and free (about 0.2 s against 8-9 s for an uncached Gemini call), with no embedding quota.
- **Reference for the next step.** This run is the comparison point for the fine-tuned Qwen3-1.7B query model (finetune step 7), which changes only the six small tasks.

## Judge cost

1.31M prompt and 128K completion tokens, three 429 responses, about 77 minutes of scoring with no daily-limit pause.

Raw results: `eval/results/bge-amu.raw.json`, scores: `eval/results/bge-amu.scored.json` (git-ignored).
