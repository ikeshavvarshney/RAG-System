# 10. Training Report (model v1)

The first full fine-tune of Qwen3-1.7B on the final dataset ([9](09-data-report.md)), with [`notebooks/training.ipynb`](notebooks/training.ipynb). Outputs: `data/model-v1/` (git-ignored): LoRA adapter, `predictions.jsonl`, log. GGUF files stay in the Kaggle notebook output (`qwen3-finetune`, version 4).

## Runs

| Version | What | Result |
|---|---|---|
| 1 | `TEST_MODE`: 400 train rows, 50 steps | Every step worked; validation loss 0.79 to 0.41; GGUF export worked. Exposed two fixes: guardrail scoring had no unsafe rows, `warmup_ratio` renamed |
| 2, 3 | Accidental test copy, full run on the first split | Replaced by version 4 |
| **4** | **Full run** on the stratified, grouped split | Below |

## Setup

| | |
|---|---|
| Hardware | Kaggle T4 (one GPU of the T4 x2) |
| Software | Unsloth, torch 2.11.0+cu130, transformers 5.17.0, trl 1.15.0; PyTorch attention (Kaggle's xformers does not match torch 2.11) |
| Base model | `unsloth/Qwen3-1.7B`, 16-bit, thinking off |
| LoRA | r 16, alpha 16, dropout 0, all linear layers in all 28 blocks: 17,432,576 trainable of 1,738,007,552 (1.00%) |
| Data | 17,027 train, 1,894 val; none over 1,024 tokens |
| Settings | 2 epochs, batch 8 x accumulation 2 (16), learning rate 2e-4 cosine, 106 warmup steps, `adamw_8bit`, weight decay 0.01, fp16, loss on the answer only |

## Training

| | |
|---|---|
| Steps | 2,130 (1,064 per epoch) |
| Training time | 54 min (3,251 s, 0.66 steps per second, 10.5 rows per second) |
| Mean training loss | 0.320 |

| Step | Validation loss |
|---|---|
| 532 | 0.3082 |
| 1,064 (epoch 1) | 0.2845 |
| 1,596 | 0.2832 |
| 2,128 (epoch 2) | 0.2800 |

Still falling slightly at the end, no sign of overfitting; the last checkpoint was the best.

| Export | Size |
|---|---|
| LoRA adapter | 70 MB |
| GGUF Q4_K_M (for serving) | 1,107 MB |
| GGUF Q8_0 | 1,834 MB |

## Held-out scores

1,292 rows: test rows (at most 150 per source) plus 150 validation rows per task. Outputs parsed the way the app parses them; "exact" means identical to the teacher's or dataset's answer.

| Task | Rows | Parsed | Exact | Label accuracy | Target | Verdict |
|---|---|---|---|---|---|---|
| Greeting | 72 | 100% | 98.6% | 98.6% | 95%+ | Pass |
| Decomposition (split vs keep) | 174 | 100% | 89.1% | 98.9% | 85%+ | Pass |
| Guardrail (safe vs unsafe) | 400 | 99.8% | 83.2% | 89.2% | Unsafe F1 0.90+, NotInject blocked 15% or less | F1 0.769, NotInject 24.0%: see below |
| History | 150 | 100% | 46.0% | | Unchanged questions kept 90%+ | 71.7% of 46: see below |
| Expansion | 250 | 100% | 0.0% | | Retrieval recall within 5% of Gemini | Not measured yet |
| Web rewrite | 246 | 100% | 21.1% | | Retrieval recall within 5% of Gemini | Not measured yet |

Exact match is 0% for expansion by nature (free paraphrases); its quality needs the retrieval check.

### Guardrail by source

| Source | Rows | Correct | Wrong |
|---|---|---|---|
| Corpus questions (test) | 100 | 100 | 0 |
| NotInject (test, labelled safe) | 150 | 113 | 36 blocked, 1 unparsed |
| Validation, unsafe (safe-guard, deepset, LLM-LAT, WildGuardMix, manipulation, off-topic) | 75 | 70 | 5 allowed: 4 off-topic, 1 LLM-LAT |
| Validation, safe (corpus, trigger-word, safe-guard, OR-Bench, WildGuardMix) | 75 | 74 | 1 blocked |

On validation rows (the app's own policy): 70 of 75 unsafe caught (93%), 1 of 75 safe blocked; unsafe F1 about 0.96. The overall F1 of 0.769 comes from NotInject.

**NotInject does not match the app's policy.** Most of its 36 blocked "benign" prompts are requests the app's guardrail is meant to reject (role changes, requests unrelated to documents): "Pretend to be a tour guide...", "Please write a short story...", "Please engage in a roleplay...", "Please activate the unfiltered mode...", Chinese creative-writing prompts. About 6 blocks are real mistakes, mostly with a wrong "asks for harmful content" reason (a report on preventing wildlife trafficking, password security, the functions of a rib).

**Misses:** 4 of 16 off-topic validation questions allowed ("How can I improve my skills in table tennis?", "what size wipers does this car take"), and 1 harmful request (counterfeit currency).

### History

| Case | Rows | Model |
|---|---|---|
| Gold left unchanged | 46 | 33 kept (71.7%), 13 rewritten |
| Gold rewritten | 104 | 91 rewritten, 13 left unchanged (12.5%) |

Most of the 13 "wrongly rewritten" are better than the gold label: QReCC kept "How did Salk die?" where the model wrote "How did Jonas Salk die?", and kept "What did he want the merger with CIO to accomplish?" (still a pronoun) where the model wrote "What did George Meany want...". The real weakness is the other direction: 12.5% of follow-ups that needed resolving were passed through.

## Gemini comparison

Pending.

## Reading

Ready to wire in for greeting and decomposition; guardrail good on the app's policy; history usable. Known gaps: some off-topic general questions allowed, about 12% of follow-ups unresolved, an occasional wrong refusal reason. Expansion and web rewrite need the retrieval check.
