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
| 7 | Eval run with the fine-tuned model | You run | about 1 day (judge budget) | In progress: run `qwen-amu`, pipeline done (66 questions, 0 errors), scoring under way |

Keep retrieval fixes from the baseline report out of the gap between steps 2 and 7, or their effect mixes with the fine-tune's.

## Accounts and setup (you)

- [ ] Hugging Face account and write token
- [ ] Accept the AI2 form for `allenai/wildguardmix`
- [ ] Kaggle account phone-verified (needed for GPU and internet)
- [ ] Kaggle secret `HF_TOKEN` (for the gated WildGuardMix and pushing the model)
- [ ] Kaggle private dataset from `finetune/data/kaggle-input/` (named e.g. `rag-finetune-input`)
- [ ] Groq: keep data generation and eval runs on different days (shared daily budget)
