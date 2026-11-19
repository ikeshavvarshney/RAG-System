# Evaluation: Fine-tuned Query Model (qwen-amu, final)

RAGAS run `qwen-amu`: the AMU set with the fine-tuned Qwen3-1.7B serving the six small query tasks (greeting, guardrail, history rewrite, expansion, decomposition, web rewrite). Everything else matches [`bge-amu`](bge-amu-report.md), so the difference measures the query model alone. Model: [finetune/10-training-report.md](../finetune/10-training-report.md); serving: [finetune/07-serving.md](../finetune/07-serving.md).

## Setup

| Item | Value |
|---|---|
| Run | `qwen-amu`, pipeline 2026-11-15, scored 2026-11-15 to 2026-11-19 (paused three times on the Groq daily limit) |
| Corpus and questions | Same as before: AMU, 4,727 chunks; `reference_set.json` 1.0-amu, 66 questions (62 scored, 4 out-of-corpus) |
| Six small tasks | Fine-tuned Qwen3-1.7B (Q4_K_M) on llama.cpp, AWS EC2 `m7i-flex.large`, `QWEN_STAGES` set to all six |
| Sufficiency, generation, verification | Gemini `gemini-3.5-flash-lite`, unchanged |
| Embeddings, retrieval, reranker, web search, judge | Unchanged from bge-amu (`bge-base-amu`, Groq `openai/gpt-oss-120b`) |
| Sufficiency during the run | Calibrated gates on (low 0.45, high 0.72): 20 of 66 decided on score, the rest by the model verdict |

## Results

| Metric | baseline-amu | bge-amu | qwen-amu | Change from bge-amu |
|---|---|---|---|---|
| Faithfulness | 0.839 | 0.829 | 0.796 | -0.033 |
| Answer relevancy | 0.735 | 0.711 | 0.682 | -0.029 |
| Context precision | 0.634 | 0.628 | 0.652 | +0.024 |
| Context recall | 0.898 | 0.890 | 0.860 | -0.030 |

On the 55 questions answered from the corpus in both runs (`eval/compare_runs.py`): faithfulness -0.025, answer relevancy -0.023, context precision +0.023, context recall -0.006.

| Category (questions) | Faithfulness | Answer relevancy | Context precision | Context recall |
|---|---|---|---|---|
| Single-hop (30) | 0.80 to 0.81 | 0.68 to 0.70 | 0.62 to 0.62 | 0.82 to 0.85 |
| Multi-hop (12) | 0.81 to 0.67 | 0.60 to 0.47 | 0.28 to 0.41 | 0.89 to 0.74 |
| Table and chart (13) | 0.90 to 0.87 | 0.80 to 0.82 | 0.89 to 0.88 | 1.00 to 1.00 |
| Keyword (7) | 0.86 to 0.81 | 0.87 to 0.70 | 0.78 to 0.76 | 1.00 to 0.86 |

## Pipeline behaviour

| | bge-amu | qwen-amu |
|---|---|---|
| Errors | 0 | 0 |
| Fallbacks to Gemini | | 2 calls, both on Q66 (out-of-corpus, unscored) |
| Answer source (62 scored) | corpus 58, mixed 4 | corpus 56, mixed 6 |
| Non-answers (all 66) | 10 | 11: Q46, Q52 and Q53 new, Q06 and Q45 now answered |
| Multi-hop questions split into sub-questions | 10 of 12 | 0 of 12 |
| Wall-clock per question | median 22.3 s, mean 27.8 s | median 18.0 s, mean 22.4 s |
| Total pipeline time | 30.5 min | 24.6 min |

The run was faster than bge-amu despite slower small-task calls (1.4-6.8 s on the server against about 1-3 s on Gemini), because no question was decomposed (fewer retrieval and sufficiency rounds) and bge-amu lost time to Gemini 503 retries.

## Important points

- **Single-hop and table questions are level or slightly better.** Single-hop recall rose from 0.82 to 0.85; table and chart questions are unchanged. For the four tasks that touch most questions (greeting, guardrail, history, expansion) the swap costs nothing measurable.
- **Decomposition is the one real loss.** The model kept all 12 multi-hop questions whole; Gemini split 10. Multi-hop faithfulness fell from 0.81 to 0.67 and recall from 0.89 to 0.74. Q46, Q52 and Q53 became non-answers; Q52 even had the right chunks in context (recall 1.0).
- **The model does what it was taught.** The training labels came from the Qwen3-14B teacher with the app's prompt ("split only when the parts need different sources"), and the teacher kept many two-part questions whole. The fine-tuned model matched those labels on 98.9% of held-out rows against Gemini's 69.5%, but Gemini's extra splits are what help multi-hop retrieval here. The held-out score measured agreement with the teacher, not usefulness.
- **Not every split helps.** Q45 (a fee comparison across two years) was declined by bge-amu with a split and answered by qwen-amu without one.
- **Per question** (sum of the four metrics), 6 got worse by 0.5 or more (Q25, Q41, Q46, Q52, Q53, Q56) and 5 got better (Q06, Q11, Q33, Q45, Q50). Q25 is a non-answer in both runs, so its change is judge noise.
- **Thresholds stay.** Of the 20 score-gated sufficiency decisions, 16 passed: 15 answered well, and Q17 was declined by the generator, as in bge-amu. Of the 4 that failed, 3 are out-of-corpus and correctly went to the web. Q38 (0.448, just under 0.45) also went to the web but still scored faithfulness and recall 1.0. Top dense scores barely moved (median 0.655 to 0.660), as expected, since the embedder is unchanged.
- **Next step:** keep `query_decomposition` on Gemini (remove it from `QWEN_STAGES`) and the other five on the fine-tuned model. A later model version could relabel decomposition with a looser split rule.

## Judge cost

1.18M prompt and 115K completion tokens, 34 429 responses, about 70 minutes of scoring spread over three sessions because the bge-amu scoring had used most of the shared daily limit.

Raw results: `eval/results/qwen-amu.raw.json`, scores: `eval/results/qwen-amu.scored.json` (git-ignored).
