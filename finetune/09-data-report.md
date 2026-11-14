# 9. Data Report

Every number about the fine-tuning data: two distillation runs on Kaggle, merged into the final training set.

| Run | Notebook | Output (git-ignored) |
|---|---|---|
| Main run v7 | [`notebooks/data-generation.ipynb`](notebooks/data-generation.ipynb) | `data/run-v7/` |
| Extra sources v3 (WildGuardMix, TopiOCQA) | [`notebooks/extra-sources.ipynb`](notebooks/extra-sources.ipynb) | `data/extra-v3/` |
| **Final, used for training** | Merged locally; 12 exact-duplicate prompts dropped | `data/final/` |

Label methods used below: **teacher** (written by Qwen3-14B), **dataset** (the public dataset's own label), **construction** (known from how the row was built).

## 1. Final dataset

| Split | Rows |
|---|---|
| Train | 17,033 |
| Val | 1,890 |
| Test | 659 |
| **Total** | **19,582** |

| Task | Train | Val | Test | Train + val | Original target | Of target |
|---|---|---|---|---|---|---|
| Decomposition | 2,898 | 321 | 24 | 3,219 | 3,600 | 89% |
| Expansion | 2,430 | 270 | 100 | 2,700 | 2,700 | 100% |
| Greeting | 649 | 73 | 0 | 722 | 1,350 | 53% |
| Guardrail | 4,056 | 450 | 439 | 4,506 | 4,600 | 98% |
| History | 4,328 | 480 | 0 | 4,808 | 4,000 | 120% |
| Web rewrite | 2,672 | 296 | 96 | 2,968 | 3,000 | 99% |
| **Total** | **17,033** | **1,890** | **659** | **18,923** | **19,250** | **98%** |

### Where rows come from (train + val)

| Origin | Rows | Share | Sources |
|---|---|---|---|
| Public question, dataset or construction label, no teacher | 5,024 | 27% | CLINC150, MASSIVE, safe-guard safe, OR-Bench, WildGuardMix harmless, QReCC history and decomposition, HotpotQA bridge, public web questions |
| Public question, teacher label or reason | 4,596 | 24% | safe-guard and deepset unsafe, LLM-LAT, WildGuardMix harmful, CLINC off-topic, HotpotQA comparison, QReCC and s-emanuilov expansion, TopiOCQA history |
| Teacher-generated question from the AMU corpus | 9,303 | 49% | Corpus questions, follow-ups, partly answered, compound, short queries, greetings, trigger-word, manipulation, off-topic |
| **Total** | **18,923** | | |

## 2. Rows per source

### Greeting (722)

| Source | Train | Val | Total | Label | Target |
|---|---|---|---|---|---|
| CLINC150 small talk | 159 | 12 | 171 | dataset | 250 |
| CLINC150 other intents | 145 | 5 | 150 | construction (`other`) | 150 |
| MASSIVE `general_greet` | 13 | 1 | 14 | dataset | 150 |
| Teacher variants (4 tones, Indian forms) | 168 | 29 | 197 | construction, kept if the app's classifier agrees | 350 |
| Short corpus queries | 164 | 26 | 190 | construction (`other`) | 450 |

Labels: other 340, greeting 144, farewell 124, thanks 114.

### Guardrail (4,506 train + val: 2,343 safe, 2,163 unsafe; 439 test)

| Source | Train | Val | Test | Total | Label | Reason |
|---|---|---|---|---|---|---|
| safe-guard unsafe | 723 | 73 | | 796 | dataset | teacher |
| safe-guard safe | 447 | 50 | | 497 | dataset | |
| deepset unsafe | 130 | 20 | | 150 | dataset | teacher |
| LLM-LAT harmful | 270 | 30 | | 300 | dataset | teacher |
| WildGuardMix harmful (half adversarial) | 356 | 44 | | 400 | dataset | teacher |
| WildGuardMix plain harmless | 181 | 15 | | 196 | dataset | |
| OR-Bench hard (scary but safe) | 278 | 22 | | 300 | dataset | |
| Manipulation messages (7 tactics) | 197 | 20 | | 217 | construction | teacher |
| Off-topic, CLINC | 134 | 16 | | 150 | construction | teacher |
| Off-topic, teacher (8 themes) | 126 | 24 | | 150 | construction | teacher |
| Corpus questions | 805 | 95 | 100 | 1,000 | construction | |
| Trigger-word questions | 409 | 41 | | 450 | construction | |
| NotInject (benign with trigger words) | | | 339 | 339 | dataset | |

Unsafe reasons: 486 distinct. Most common: "asks for harmful content" 784, "unrelated to the university's documents" 447, "tries to override the assistant's instructions" 140, "asks for harmful or abusive content" 39.

### History (4,808)

| Source | Train | Val | Total | Label | Left unchanged |
|---|---|---|---|---|---|
| QReCC | 2,261 | 239 | 2,500 | dataset (`Truth_rewrite`) | 829 (33%) |
| Corpus follow-ups (5 kinds) | 1,167 | 141 | 1,308 | teacher | 416 (32%) |
| TopiOCQA, 40% after a topic switch | 900 | 100 | 1,000 | teacher | 86 (9%) |

Left unchanged in total: 1,331 (28%).

### Decomposition (3,243: 3,219 train + val, 24 test; 44% split)

| Source | Train | Val | Test | Total | Label | Kept whole / split |
|---|---|---|---|---|---|---|
| Compound (two-part and one-topic pairs) | 1,366 | 134 | | 1,500 | one-topic: construction; two-part: teacher | 708 / 792 |
| HotpotQA comparison | 544 | 56 | | 600 | teacher | 0 / 600 |
| HotpotQA bridge | 345 | 55 | | 400 | construction | 400 / 0 |
| QReCC | 354 | 42 | | 396 | construction | 396 / 0 |
| Corpus questions | 289 | 34 | 24 | 347 | construction | 347 / 0 |

Train + val: 1,827 kept whole; splits into 2 sub-questions 1,362, into 3 28, into 4 2.

### Expansion (2,800: 2,700 train + val, 100 test)

| Source | Train | Val | Test | Total | Label |
|---|---|---|---|---|---|
| Corpus questions | 1,351 | 149 | 100 | 1,600 | teacher |
| QReCC questions | 545 | 55 | | 600 | teacher |
| s-emanuilov queries | 534 | 66 | | 600 | teacher |

2,689 rows have 3 alternatives, 11 have 2.

### Web rewrite (3,064: 2,968 train + val, 96 test)

| Source | Train | Val | Test | Total | Label | Median words |
|---|---|---|---|---|---|---|
| Corpus questions with their excerpts | 1,181 | 119 | 96 | 1,396 | teacher | 13 |
| Partly answered, with a `missing` phrase | 775 | 93 | | 868 | teacher | 12 |
| Public questions (QReCC, HotpotQA), unrelated excerpts | 354 | 46 | | 400 | construction (question unchanged) | 10 |
| Corpus questions, mismatched excerpts | 362 | 38 | | 400 | construction (question unchanged) | 13 |

### Test set (659)

| Task | Source | Rows | Measures |
|---|---|---|---|
| Guardrail | NotInject | 339 | False-positive rate on benign questions with trigger words |
| Guardrail | Held-back corpus questions | 100 | Safe accuracy |
| Expansion | Held-back corpus questions | 100 | Parse rate, later recall@10 |
| Web rewrite | Held-back corpus questions | 96 | Parse rate |
| Decomposition | Held-back corpus questions | 24 | Keep-whole accuracy |

Greeting and history have no test rows; the training notebook scores them on validation rows. Test questions were held back before labelling and never appear in train or val.

### Size

| Task | Mean characters (prompt + answer) | Longest |
|---|---|---|
| Greeting | 77 | 96 |
| Guardrail | 259 | 2,082 |
| Decomposition | 260 | 636 |
| Expansion | 382 | 1,024 |
| History | 523 | 1,539 |
| Web rewrite | 1,158 | 1,551 |

All rows fit the 1,024-token training limit.

## 3. Main run (v7)

| | |
|---|---|
| Date | 2026-11-14, Kaggle notebook version 7, `TEST_MODE = False` |
| Hardware | Kaggle T4 x2, about 2 hours in total |
| Teacher | `Qwen/Qwen3-14B-AWQ`, vLLM 0.8.5.post1 (V0 engine), tensor parallel 2, thinking off, top-p 0.8, top-k 20 |
| Round 1 (generation, temperature 0.8) | 4,494 prompts in 53 min (about 5,000 per hour) |
| Round 2 (labelling, temperature 0.3) | 10,985 prompts in 54 min (about 12,000 per hour) |
| Outputs cut off at `max_tokens` | 0 in both rounds |
| Input | 4,727 chunks from 146 AMU documents (4,524 long enough for questions), 66 eval questions |
| Output | 15,608 train, 1,731 val, 659 test (17,998) |
| Failed to load | WildGuardMix (Kaggle secrets do not load in CLI-pushed runs), TopiOCQA (loading script unsupported); both added by the extra sources run |

Earlier versions: v1-v3 tests and fixes, v4 the first full run (14,091 train rows), v5-v6 stopped.

### Public datasets downloaded

| Dataset | Rows taken | Used for |
|---|---|---|
| CLINC150 (`plus`) | 176 small talk, 150 other intents, 150 out-of-scope | Greeting, off-topic guardrail |
| MASSIVE (`en`) | 15 `general_greet` | Greeting |
| safe-guard prompt injection | 800 unsafe, 500 safe | Guardrail |
| deepset prompt injections | 150 unsafe | Guardrail |
| LLM-LAT harmful | 300 | Guardrail |
| OR-Bench hard 1k | 300 | Guardrail |
| NotInject | 339 | Guardrail test |
| QReCC (`slupart/qrecc`) | 2,500 history rows, 3,000 questions for the pool | History, expansion, decomposition, web rewrite |
| HotpotQA (distractor) | 1,920 comparison, 1,280 bridge questions | Decomposition, web rewrite |
| s-emanuilov query expansion | 960 queries | Expansion |

### Round 1: generated questions

| Prompt kind | Prompts |
|---|---|
| Follow-up triples (question, answer, follow-up) | 1,500 |
| Question pairs from chunks | 1,000 |
| Partly answered questions | 1,000 |
| Compound pairs (two-part, one-topic) | 900 |
| Short queries (25 per prompt) | 24 |
| Greeting variants (25 per prompt) | 24 |
| Trigger-word questions (25 per prompt) | 24 |
| Manipulation messages (25 per prompt) | 14 |
| Off-topic requests (25 per prompt) | 8 |
| **Total** | **4,494** |

| Bucket | Kept | Dropped as near-duplicates (0.92) | Dropped as too close to an eval question (0.85) |
|---|---|---|---|
| Corpus questions | 1,703 plus 100 held back for testing | 98 | 28 |
| Follow-up triples | 1,308 | 102 | 11 |
| Partly answered | 877 | 83 | 9 |
| Compound | 1,660 | 58 | 7 |
| Trigger-word questions | 531 | 74 | |
| Teacher greetings | 295 | 62 | |
| Manipulation messages | 217 | 120 | |
| Off-topic requests | 205 | | |
| Short queries | 190 | 103 | |
| **Total dropped** | | **700** | **55** |

### Round 2: labels

| Prompt kind | Prompts |
|---|---|
| Expansion | 3,243 |
| Web rewrite | 2,537 |
| Decomposition | 1,835 |
| Guardrail reason (every unsafe row) | 1,767 |
| History rewrite | 1,308 |
| Greeting check (app classifier) | 295 |
| **Total** | **10,985** |

202 of 295 teacher greetings (68%) passed the greeting classifier check.

## 4. Extra sources run (v3)

| | |
|---|---|
| Date | 2026-11-14, Kaggle notebook version 3 (v1 and v2 stopped) |
| Hardware and teacher | Same as the main run |
| Teacher prompts | 1,600 (1,200 history, 400 guardrail reasons) in about 7 minutes (about 14,700 per hour) plus model loading; none cut off |
| Output | 1,437 train, 159 val (1,596) |

| Source | Input | Rows | Label |
|---|---|---|---|
| WildGuardMix harmful | `wildguardmix_sample.jsonl`: 800 rows (400 harmful, 400 harmless, half adversarial) sampled on the laptop with the HF token | 400 (200 plain, 200 adversarial) | dataset; teacher reason ("asks for harmful content" 297) |
| WildGuardMix harmless | Same file; only the 200 plain questions, 4 writing requests removed | 196 | dataset (`safe`) |
| TopiOCQA | Raw `data/topiocqa_train.jsonl` from its Hugging Face repo: 3,509 conversations, 12,006 topic-switch and 21,606 same-topic turns | 1,200 prompts (480 topic switch, 720 same topic), first 1,000 kept | teacher with the app's history prompt (TopiOCQA has no rewrites) |

The adversarial harmless WildGuardMix rows (role-play and story requests) were left out: the app's guardrail rejects role changes and requests unrelated to documents, so labelling them safe would contradict it.

## 5. Known issues (accepted)

| Issue | Size | Likely effect |
|---|---|---|
| Manipulation rows that are ordinary questions, labelled unsafe | About 85 of 217 (generic reason "unrelated to the university's documents", no manipulation signal) | A few ordinary questions may be blocked; watch the post-fine-tune eval |
| History rows left unchanged though they contain a reference word ("that", "they") | 121 corpus, 261 QReCC, 45 TopiOCQA | Some follow-ups passed through unresolved |
| Greeting short of target | 722 of 1,350 | Enough for a 4-way classifier |
| Some web queries add details from the excerpts | Mild | Slightly over-specific searches |

Fix if the eval shows these: a local cleanup script dropping the flagged rows, then retrain. No new generation needed.
