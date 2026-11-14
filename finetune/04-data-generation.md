# 4. Data Generation

The whole training set in one Kaggle run: about 2,000 round-1 prompts and 7,600 round-2 prompts, then `train.jsonl`, `val.jsonl` and `test.jsonl`.

## Teacher

**Qwen3-14B (AWQ 4-bit), served with vLLM on Kaggle's free T4 x2**, thinking disabled. Fallback: Qwen3-8B AWQ on one GPU.

vLLM 0.8.5 (Qwen3 AWQ support, V0 engine for the T4) does not install on Kaggle's Python 3.13, so the notebook creates a separate Python 3.12 environment with `uv` and runs the teacher there as a script, once per round. The rest of the notebook uses Kaggle's Python.

| Why not an API | |
|---|---|
| Volume | About 9,600 prompts |
| Free API limits | Cerebras about 1M tokens per day, OpenRouter free models 50-1,000 requests per day, Groq shared with the eval judge: days, not hours |
| vLLM on Kaggle | Batches prompts across both GPUs, no rate limits |
| Licence | Qwen3 is Apache 2.0; Gemini and Claude terms restrict training models on their outputs |

Trade-off: the student copies Qwen3-14B, not Gemini. A Gemini agreement check measures the gap.

## Steps

| # | Step | Where | Time |
|---|---|---|---|
| 1 | `python scripts/export_chunks.py` (from `backend/`): writes `finetune/data/kaggle-input/` with `chunks.jsonl` (4,727 chunks) and `eval_questions.jsonl` (66). Git-ignored | Laptop | 1 min |
| 2 | Upload that folder as a private Kaggle dataset, e.g. `rag-finetune-input` | Browser | 2 min |
| 3a | Test run: [`notebooks/data-generation.ipynb`](notebooks/data-generation.ipynb) with `TEST_MODE = True` (default), **Save Version → Save & Run All**. About 45 round-1 and 170 round-2 prompts; prints raw teacher outputs after each round; writes `*.smoke.jsonl` and `stages-smoke/` | Kaggle | 25-40 min |
| 3b | Full run: set `TEST_MODE = False`, run again | Kaggle | 3-5 hours |
| 4 | Download `train.jsonl`, `val.jsonl`, `test.jsonl`; spot-check about 50 rows per task | Laptop | 1 hour |

Kaggle setup: accelerator **GPU T4 x2**, internet on, the dataset attached, and a secret `HF_TOKEN` (for the gated WildGuardMix; without it that source is skipped).

## What the notebook does

| Stage | Work | Stage file |
|---|---|---|
| Public datasets | Download and sample CLINC150, MASSIVE, safe-guard, deepset, WildGuardMix, QReCC, TopiOCQA, HotpotQA, s-emanuilov, NotInject. A source that fails to load is skipped and reported | `public.jsonl` |
| Round 1 prompts | From 500 stratified chunks: 2 questions per chunk, a question-answer-follow-up triple per chunk; 600 partly-answered questions with a "missing" phrase; 350 prompts of compound questions; batches of short queries, greeting variants, off-topic requests, trigger-word questions | `round1_prompts.jsonl` |
| Round 1 run | Teacher at temperature 0.7 | `round1_outputs.jsonl` |
| Parse | Parse JSON, deduplicate, drop questions with similarity 0.85 or more to an eval question (bge-small on CPU), hold back 100 corpus questions for testing | `round1_parsed.json` |
| Round 2 prompts | The app's own prompts for decomposition (only questions passing `looks_compound()`), expansion, history and web rewrite; a reason prompt for every unsafe guardrail row | `round2_prompts.jsonl` |
| Round 2 run | Teacher at temperature 0.3 | `round2_outputs.jsonl` |
| Convert | Student format (`<task>` tag plus fields), output shapes cleaned as the app's parsers do, caps per source, 90/10 train/val per task, test set from held-back questions and NotInject | `train.jsonl`, `val.jsonl`, `test.jsonl` |

Outputs cut off at `max_tokens` are dropped. The app's prompts, the greeting phrase list, `looks_compound()` and the numeric settings are copied from the backend into the notebook; regenerate the notebook after changing any of them.

**Resuming:** every stage writes its file to `/kaggle/working/stages/`. To continue a failed run, attach that version's output as a dataset and set `RESUME_DIR` to its `stages` folder: finished stages are reused and the teacher runs only the missing prompts. To redo a stage, leave its file out.

## Simplifications

- **Web-rewrite excerpts** come from the question's own source chunk and its neighbours, not from the app's retrieval (which needs the Chroma index and, today, Gemini query embeddings). Off-topic examples use excerpts from an unrelated document.
- **Copied prompts** must be regenerated when the backend prompts change.
- Short corpus questions rarely pass `looks_compound()`, so decomposition relies on HotpotQA, QReCC and the compound questions; decomposition has few or no test rows.

## API calls still used

| Use | Calls |
|---|---|
| Agreement check: about 40 examples per task through the app's Gemini prompts | About 240 Gemini calls |

## Kaggle GPU budget

Data generation 3-5 hours plus training 4-6 hours: about 7-11 of the 30 free weekly hours.

## Quality checks

- Spot-check about 50 rows per task in `train.jsonl`; the student copies teacher mistakes.
- Review the summary cell: rows per task against targets, rows per source, decomposition split share (expect 40-50%).
- Review the agreement check before training; relabel a badly diverging task with Gemini.

## Verified

A local dry run with a stand-in teacher and stand-in datasets ran every stage end to end on the real `chunks.jsonl`. Not yet run on Kaggle: run first with the real teacher and check the round-1 output before the long round 2.
