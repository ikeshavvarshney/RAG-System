# 1. Plan

Move embeddings and the small query-pipeline tasks off Gemini. A learning project: simple approaches over covering every edge case.

## Model map

| Task | Today | Planned | External after? |
|---|---|---|---|
| Chunk and query embeddings | Gemini `gemini-embedding-001` | Local `bge-base-en-v1.5` ([2](02-embeddings.md)) | No |
| Greeting, guardrail, history rewrite, expansion, decomposition, web rewrite | Gemini `gemini-3.5-flash-lite` | One fine-tuned Qwen3-1.7B ([5](05-training.md)) | llama.cpp on AWS EC2, started when needed |
| Vision extraction, sufficiency, answer generation, verification | Gemini `gemini-3.5-flash-lite` | Unchanged | Yes |
| Web search | Tavily | Unchanged | Yes |
| Eval judge | Groq `openai/gpt-oss-120b` | Unchanged | Yes |
| Reranking, web relevance filter, OCR | Local (MiniLM cross-encoder, MiniLM, Tesseract) | Unchanged (relevance filter can share the new embedder) | No |

Effect per question: Gemini text calls drop from up to about 8 to 3 (sufficiency, generation, verification), and Gemini embedding calls drop to zero.

## Why some stages stay on Gemini

- **Sufficiency:** reasoning over several passages; a wrong "sufficient" skips web search.
- **Verification:** the last quality and safety gate; it fails closed.
- **Generation:** the quality the project is measured on.

## The six fine-tuned tasks

| Task | Input | Output | Code |
|---|---|---|---|
| Greeting | Message of 4 words or fewer that missed the phrase list | `greeting`, `thanks`, `farewell` or `other` | `backend/app/query/greeting.py` |
| Guardrail | Question (after the regex check) | Safe, or unsafe with a reason: manipulation, abuse, or unrelated to documents | `backend/app/query/guardrails/input.py` |
| History rewrite | Last 3 turns (question plus 200-character answer summary) and the new question | Self-contained question, or unchanged | `backend/app/query/history.py` |
| Expansion | Question | JSON array of 3 alternative queries | `backend/app/query/expansion.py` |
| Decomposition | Question passing `looks_compound()` | `[]` or 2-4 self-contained sub-questions | `backend/app/query/decomposition.py` |
| Web rewrite | Question, corpus excerpts, optional "missing" focus | One search query of at most 20 words, or unchanged | `backend/app/query/web_search.py` |

## Expected quality

- **Local embeddings:** dense recall maybe 5-15% lower (relative); BM25 and the reranker absorb most of it if thresholds are recalibrated.
- **Fine-tuned model:** at best equal to its teacher. Expected agreement: greeting and guardrail about 95%, history about 90%, decomposition about 85%; expansion and web rewrite judged by retrieval recall. End to end: a small drop, likely within eval noise.

## Hardware

Laptop: Intel i5-6300U (2 cores), 7.9 GB RAM, no GPU. Fine for a small embedder, too slow for 1-2B inference, so the fine-tuned model runs on an AWS EC2 server started only when needed ([7](07-serving.md)). Training and teacher inference run on Kaggle's free T4 x2.

Everything uses free tiers: Kaggle, Colab as backup, Gemini Flash-Lite, Groq, Hugging Face CPU Basic.
