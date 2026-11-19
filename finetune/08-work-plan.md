# 8. Work Plan

## Order of work

| # | Step | Who | Time | Status |
|---|---|---|---|---|
| 1 | Baseline eval on the AMU set | | | Done 2026-11-14 |
| 2 | Embedding swap: re-embed, eval run, recalibrate thresholds ([2](02-embeddings.md)) | Claude code, you run | about 1 day | Measured 2026-11-15: about 8 s faster per new question, hybrid retrieval about 3 points lower with bge-base, ahead of Gemini on synthetic retrieval after fine-tuning bge-base on 8,273 AMU pairs (hybrid MRR 0.606 against 0.585); app switched, thresholds recalibrated, eval run bge-amu level with the baseline (all RAGAS metrics within 0.025) ([2](02-embeddings.md)) |
| 3 | Chunk export script and all-in-one Kaggle data-generation notebook | Claude | | Done |
| 4 | Run the data-generation notebook ([4](04-data-generation.md)) | You run, Claude reviews | 1 day | Done 2026-11-14: main run v7 plus extra sources v3 (WildGuardMix, TopiOCQA), merged into `data/final/`: 17,027 train, 1,894 val (stratified, grouped), 659 test ([9](09-data-report.md)); agreement check skipped |
| 5 | Training on Kaggle, check pass criteria ([5](05-training.md), [6](06-evaluation.md)) | Claude notebook, you run | about half a day | Done 2026-11-14: model v1, greeting and decomposition pass; guardrail passes on the app's policy, misses on NotInject; history 12.5% unresolved; as good as or better than the current Gemini stages on all six tasks, including the retrieval check ([10](10-training-report.md)) |
| 6 | Serving and per-stage backend switch ([7](07-serving.md)) | Claude code | about half a day | Done 2026-11-15: llama.cpp on AWS EC2 m7i-flex.large (HF Spaces now need PRO), start/stop script, per-stage switch with Gemini fallback; 1.4-6.8 s per call |
| 7 | Eval run with the fine-tuned model | You run | about 1 day (judge budget) | Done 2026-11-19: `qwen-amu` faithfulness 0.80, answer relevancy 0.68, context precision 0.65, context recall 0.86 (bge-amu 0.83, 0.71, 0.63, 0.89); single-hop and table level, multi-hop worse because decomposition split none of 12 questions; keep `query_decomposition` on Gemini ([report](../eval/qwen-amu-report.md)) |

All steps are done. Retrieval fixes from the baseline report were held back until after step 7 so their effect would not mix with the fine-tune's; they can go ahead now.

## Accounts and setup (you)

- [x] Hugging Face account and write token
- [x] Accept the AI2 form for `allenai/wildguardmix`
- [x] Kaggle account phone-verified (needed for GPU and internet)
- [x] Kaggle secret `HF_TOKEN` (for the gated WildGuardMix and pushing the model)
- [x] Kaggle private dataset from `finetune/data/kaggle-input/` (named e.g. `rag-finetune-input`)
- [x] Groq: keep data generation and eval runs on different days (shared daily budget)
