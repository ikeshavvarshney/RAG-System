# Fine-tuning

Move embeddings to a local model and six small query tasks to one fine-tuned Qwen3-1.7B, keeping sufficiency, generation and verification on Gemini. A learning project on free tiers only.

| # | Doc | Contents |
|---|---|---|
| 1 | [Plan](01-plan.md) | Model map, what stays on Gemini, the six tasks, expected quality |
| 2 | [Embeddings](02-embeddings.md) | Local `bge-base-en-v1.5`: measured latency and retrieval quality against Gemini, fine-tuning it on AMU pairs (final model ahead of Gemini), re-embedding, threshold recalibration |
| 3 | [Datasets](03-datasets.md) | Principles, public datasets, rows per task (13,300) |
| 4 | [Data generation](04-data-generation.md) | Qwen3-14B teacher, all-in-one Kaggle notebook, resuming |
| 5 | [Training](05-training.md) | Base model, LoRA, settings, prompt format, Kaggle |
| 6 | [Evaluation](06-evaluation.md) | Eval runs (baseline, bge-amu, final qwen-amu), pass criteria, risks |
| 7 | [Serving](07-serving.md) | llama.cpp on AWS EC2 (start/stop script), per-stage backend switch |
| 8 | [Work plan](08-work-plan.md) | Order of work, status, setup checklist |
| 9 | [Data report](09-data-report.md) | What distillation produced (main run v7 plus extra sources), the final dataset, known issues |
| 10 | [Training report](10-training-report.md) | Model v1: training run, held-out scores, comparison with the current Gemini stages |

Notebooks, all for Kaggle:

- [`notebooks/data-generation.ipynb`](notebooks/data-generation.ipynb) builds the whole training set, using copies of the backend's stage prompts. Input comes from `backend/scripts/export_chunks.py` (written to the git-ignored `data/kaggle-input/`).
- [`notebooks/extra-sources.ipynb`](notebooks/extra-sources.ipynb) adds WildGuardMix and TopiOCQA without rerunning the main notebook.
- [`notebooks/training.ipynb`](notebooks/training.ipynb) trains the LoRA, scores the held-out tests and exports GGUF files.
