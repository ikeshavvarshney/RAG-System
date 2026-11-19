# 6. Evaluation

## Eval runs

| Run | Status | Purpose |
|---|---|---|
| `baseline-amu` | Done 2026-11-14 | All Gemini, the reference |
| `bge-amu` (after the embedding swap) | Done 2026-11-15 | Level with the baseline, every metric within 0.025; thresholds recalibrated from it ([report](../eval/bge-amu-report.md)) |
| `qwen-amu` (after the fine-tune) | Done 2026-11-19 | Single-hop and table questions level or slightly better; multi-hop worse because the model split none of the 12 multi-hop questions (Gemini split 10); keep decomposition on Gemini ([report](../eval/qwen-amu-report.md)) |

Each change gets its own run so its effect is not mixed with another. Each run costs about 1.45M Groq judge tokens: with six free keys, at most one run per day, and not on the same day as other Groq use.

## Baseline

`baseline-amu`: 66 AMU questions, all-Gemini pipeline, Gemini embeddings, Groq `openai/gpt-oss-120b` judge. Full report: [`eval/baseline-amu-report.md`](../eval/baseline-amu-report.md).

| Faithfulness | Answer relevancy | Context precision | Context recall |
|---|---|---|---|
| 0.84 | 0.73 | 0.63 | 0.90 |

Differences under about 5 points are noise at 66 questions. The baseline ran with the old sufficiency cut-off (0.78); only Q10 and Q64 take a different path under today's 0.75.

## Pass criteria before wiring into the app

Measured on the held-out test sets; these are the main signal, RAGAS is the sanity check.

| Task | Metric | Target |
|---|---|---|
| All | Output parses as the app expects | 99% or more (100% with grammar-constrained serving) |
| Greeting | Accuracy | 95% or more |
| Guardrail | F1 on unsafe; false positives on NotInject | 0.90 or more; 15% or less |
| History rewrite | Exact match on unchanged cases; agreement on the rest | 90% or more; spot-check 50 |
| Decomposition | Split versus keep agreement | 85% or more |
| Expansion, web rewrite | Retrieval recall@10 versus Gemini's queries | Within about 5% |

## Is it enough?

- **Model and parameters:** yes. Comparable public models are smaller (T5-base rewriters, DeBERTa injection classifiers, a 1.7B expander trained on 2.8K examples). 17.4M LoRA parameters exceed what 13K short examples can use.
- **Rows:** enough. Classification tasks need hundreds to a few thousand; rewrite tasks have short fixed outputs, so quality is bounded by the teacher. Cleaner data beats more data.

## Risks

1. **Teacher mistakes are copied.** Spot-check 50 per task; review the Gemini agreement check. Seen in `qwen-amu`: decomposition matched the teacher's strict split rule on held-out rows but split no real multi-hop question.
2. **Eval leakage.** The question pool comes from the same documents as the eval set; filter by similarity and never train on eval questions.
3. **Input mismatch.** Stage filters applied to the data ([3](03-datasets.md), principle 1).
4. **CPU latency.** Up to 6 calls per question on a 2-vCPU EC2 server (measured 1.4-6.8 s per call, [7](07-serving.md)). Mitigations: terse outputs, short prompts, existing skips, Qwen3-0.6B.
5. **Small eval set.** Use the per-task tests for decisions.
