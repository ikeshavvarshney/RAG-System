# Baseline Evaluation: AMU Corpus

RAGAS baseline for the AMU demonstration corpus, run `baseline-amu`. Every later change (local embeddings, the fine-tuned query model, retrieval fixes) is measured against this run on the same question set.

## 1. Setup

| Item | Value |
|---|---|
| Run | `baseline-amu`, pipeline run 2026-11-13, scoring finished 2026-11-14 |
| Corpus | AMU, 146 documents, 4,727 chunks (`data/amu_corpus/manifest.csv`) |
| Question set | `data/eval/reference_set.json`, version `1.0-amu`, 66 questions over 33 documents |
| Language model (all stages) | Gemini `gemini-3.5-flash-lite` |
| Embeddings | Gemini `gemini-embedding-001` |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` (local) |
| Web search | Tavily |
| Judge | Groq `openai/gpt-oss-120b`, RAGAS faithfulness, answer relevancy, context precision, context recall |
| Answer cache | Bypassed (as in every eval run) |

Retrieval configuration: dense weight 0.5, RRF k 60, top-k 20 per query, 4 queries per question (original plus 3 expansions), rerank 20 candidates down to 8, decomposition and expansion enabled.

Sufficiency thresholds during this run: pass at 0.90, fail below 0.78. The lower threshold was changed to 0.75 afterwards, based on this run (D-50). Only Q10 (0.760) and Q64 (0.761) fall between the two values, so only their path would differ today.

### Question set composition

| Category | Questions | Notes |
|---|---|---|
| Single-hop | 30 | One fact from one passage |
| Table / chart | 13 | Answer sits in a table or figure; 14 questions in the set are marked visual-dependent |
| Multi-hop | 12 | Two facts, often from two documents or two years |
| Keyword | 7 | Exact identifiers, URLs, form names |
| Out-of-corpus | 4 | Not answerable from the corpus; reported by outcome, not scored |

## 2. Results

### Overall (62 scored questions)

| Metric | Score |
|---|---|
| Faithfulness | **0.84** |
| Answer relevancy | **0.73** |
| Context precision | **0.63** |
| Context recall | **0.90** |

### By category

| Category | n | Faithfulness | Answer relevancy | Context precision | Context recall |
|---|---|---|---|---|---|
| Single-hop | 30 | 0.83 | 0.72 | 0.58 | 0.83 |
| Table / chart | 13 | 0.92 | 0.82 | 0.89 | 1.00 |
| Multi-hop | 12 | 0.78 | 0.60 | 0.41 | 0.89 |
| Keyword | 7 | 0.82 | 0.85 | 0.79 | 1.00 |

### By answer source

| Source | n | Faithfulness | Answer relevancy | Context precision | Context recall |
|---|---|---|---|---|---|
| Corpus only | 56 (90%) | 0.85 | 0.73 | 0.66 | 0.92 |
| Corpus plus web | 6 (10%) | 0.75 | 0.74 | 0.41 | 0.67 |
| Web only | 0 | | | | |

### Out-of-corpus questions

| ID | Question | Path | Outcome |
|---|---|---|---|
| Q63 | Population of Aligarh city | Model verdict insufficient, web search | Answered from the web (2011 Census figure plus current estimate), cited |
| Q64 | Price of a meal at the Kennedy Hall cafeteria | Score below 0.78, web search | Web found nothing usable; system said the documents do not answer it |
| Q65 | Bus fare from Aligarh station to campus | Model verdict insufficient | Declined honestly |
| Q66 | AMU's NIRF university ranking in 2025 | Model verdict insufficient, web search | Answered from the web, cited |

All four behaved acceptably: no out-of-corpus question was answered from unrelated corpus passages.

## 3. Pipeline behaviour

| Measure | Value |
|---|---|
| Errors | 0 of 66 |
| Wall-clock per question | median 19.1 s, mean 24.1 s, range 14.7-85.8 s (the first question includes about 45 s of reranker loading) |
| Total pipeline time | about 26.5 minutes for 66 questions |
| Questions decomposed | 16 (9 of the 12 multi-hop, plus Q04, Q30, Q34, Q36, Q38, Q56, Q59) |
| Sufficiency assessments | 84 (one per question or sub-question): 79 decided by the model, 5 by score |
| Decided by score | Passed at 0.90 or above: Q31, Q32, Q33 (all correct). Failed below 0.78: Q10, Q64 |

### Sufficiency scores

Top dense similarity (best chunk) separates answerable from out-of-corpus questions poorly on this single-domain corpus:

| Group | Top dense score range |
|---|---|
| Answerable questions | 0.760-0.925 |
| Out-of-corpus questions | 0.761-0.841 |
| Highest score where the model still said insufficient | 0.869 (Q06) |

Q10 (answerable, 0.760) was sent to web search without its passages being read; its answer was still correct because the corpus passages were kept alongside the web results. This is why the lower threshold moved to 0.75.

## 4. Failure analysis

### Faithfulness 0 (8 questions)

RAGAS scores a "the documents do not contain enough information" answer as faithfulness 0, so most of these are refusals rather than wrong statements.

| ID | Category | What happened | Cause |
|---|---|---|---|
| Q06 | Single-hop | "Who is the Visitor?" Retrieved the Act's table of contents (which lists "The Visitor ... 8") but not Section 13 itself. Model judged insufficient; web search added nothing; answer declined | Retrieval miss |
| Q25 | Single-hop | Disability reservation share. Retrieved the admissions guide's contents page and other pages, not page 24 with the 5% rule | Retrieval miss |
| Q28 | Single-hop | Writing on walls as misconduct. Retrieved page 1 of the conduct rules, not page 6 with the misconduct list | Retrieval miss |
| Q34 | Table / chart | 2026-27 Class IX-X fee. The 2025-26 school guide's fee table was retrieved, not the 2026-27 one; the generator correctly refused to answer a 2026-27 question from the 2025-26 table | Retrieval miss (wrong year) |
| Q45 | Multi-hop | Fee change 2025-26 to 2026-27. Only the 2025-26 table was retrieved, so no comparison was possible | Retrieval miss (one of two documents) |
| Q17 | Single-hop | Teacher casual leave per year. The passage stating "shall not exceed 8 days in a calendar year" was in the context (last of 7), but the generator answered that the documents did not contain it | Generation declined with the answer present |
| Q52 | Multi-hop | Earned leave accumulation and encashment. Passages with the 300-day limits were in the context; the generator declined | Generation declined with the answer present |
| Q58 | Keyword | Wi-Fi registration URL. Answer "myamu.ac.in" is correct and cited, with precision and recall 1.0 | Judge miss |

Summary: 5 retrieval misses, 2 generation refusals with the answer present, 1 judge error. Removing the judge error alone would raise overall faithfulness from 0.84 to about 0.86.

### Wrong document (precision and recall 0, answer faithful to its own source)

| ID | Question | Answer given | Correct | Cause |
|---|---|---|---|---|
| Q09 | Migration certificate fee | Rs. 20 (academic ordinances, page 48) | Rs. 50 (migration certificate form) | Two documents state different fees; the older ordinance outranked the form |
| Q18 | Maximum earned leave a teacher can take at once | 120 days (a different section of the leave rules) | 60 days (teachers' section, page 15) | Rules for different staff categories in one document |

### Partial scores worth noting

- **Context precision is the weakest metric (0.63)**, lowest on multi-hop (0.41) and single-hop (0.58): the reranked top 8 contains many passages the answer does not need. Low precision did not usually hurt the answer, but it gives the generator more chances to pick the wrong passage (Q09, Q18).
- **Answer relevancy (0.73)** is pulled down by refusals and by long answers that add related rules the question did not ask for (for example Q23 0.50, Q54 0.45).
- **Q44** (fee change for foreign and NRI applicants) is correct and complete, but the model judged the corpus insufficient and the answer cites web results too, so its context scores are 0.

### Recurring corpus patterns

1. **Year versions of the same document.** The corpus holds both 2025-26 and 2026-27 admission guides (university and schools). Retrieval often returns the wrong year or only one year (Q25, Q34, Q45).
2. **Conflicting values across documents.** Older ordinances and newer forms state different fees (Q09).
3. **One document, several staff categories.** The leave rules cover teachers and non-teaching staff with different limits (Q18).
4. **Contents pages rank high.** Tables of contents mention every topic by name and outrank the actual section (Q06, Q25).

## 5. Judge cost

| Measure | Value |
|---|---|
| Judge tokens | 1,317,374 prompt plus 128,676 completion (about 1.45M) |
| Per question | about 20-35K tokens |
| Rate-limit responses (429) | 162 |
| Active scoring time | about 75 minutes |
| Elapsed | about 12 hours, because the free Groq daily token budget ran out twice |

With Groq's free tier at roughly 200K tokens per key per day for this model, one full run needs about six keys' daily budget. Scoring can be split by question (`--ids`) and run in parallel processes; a final `--resume` rebuilds the full summary.

## 6. Per-question results

Sufficiency: S sufficient, P partial, I insufficient; suffix l = model verdict, s = decided by score. One entry per sub-question when decomposed. F faithfulness, AR answer relevancy, CP context precision, CR context recall. Out-of-corpus questions are not scored.

| ID | Category | Source | Subs | Top dense | Sufficiency | F | AR | CP | CR | Time (s) |
|---|---|---|---|---|---|---|---|---|---|---|
| Q01 | single_hop | corpus | 0 | 0.853 | Sl | 0.50 | 0.97 | 0.25 | 1.00 | 76 |
| Q02 | single_hop | corpus | 0 | 0.818 | Sl | 1.00 | 0.95 | 0.25 | 1.00 | 86 |
| Q03 | single_hop | corpus | 0 | 0.859 | Sl | 0.50 | 0.79 | 0.17 | 1.00 | 23 |
| Q04 | single_hop | corpus | 2 | 0.843 | Sl/Sl | 1.00 | 0.86 | 0.83 | 1.00 | 19 |
| Q05 | single_hop | corpus | 0 | 0.856 | Sl | 1.00 | 0.89 | 1.00 | 1.00 | 20 |
| Q06 | single_hop | mixed | 0 | 0.869 | Il | 0.00 | 0.00 | 0.00 | 0.00 | 33 |
| Q07 | single_hop | corpus | 0 | 0.876 | Sl | 1.00 | 0.90 | 0.87 | 1.00 | 18 |
| Q08 | single_hop | corpus | 0 | 0.880 | Sl | 1.00 | 0.83 | 0.83 | 1.00 | 15 |
| Q09 | single_hop | corpus | 0 | 0.878 | Sl | 1.00 | 1.00 | 0.00 | 0.00 | 16 |
| Q10 | single_hop | mixed | 0 | 0.760 | Is | 1.00 | 0.80 | 1.00 | 1.00 | 22 |
| Q11 | single_hop | corpus | 0 | 0.873 | Sl | 1.00 | 0.95 | 0.68 | 1.00 | 16 |
| Q12 | single_hop | corpus | 0 | 0.832 | Sl | 1.00 | 0.76 | 1.00 | 1.00 | 16 |
| Q13 | single_hop | corpus | 0 | 0.846 | Sl | 1.00 | 0.93 | 1.00 | 1.00 | 16 |
| Q14 | single_hop | corpus | 0 | 0.832 | Sl | 1.00 | 0.85 | 0.58 | 1.00 | 17 |
| Q15 | single_hop | corpus | 0 | 0.881 | Sl | 1.00 | 0.85 | 0.72 | 1.00 | 16 |
| Q16 | single_hop | corpus | 0 | 0.876 | Sl | 1.00 | 0.95 | 1.00 | 1.00 | 15 |
| Q17 | single_hop | corpus | 0 | 0.865 | Sl | 0.00 | 0.00 | 0.14 | 1.00 | 15 |
| Q18 | single_hop | corpus | 0 | 0.886 | Sl | 1.00 | 0.68 | 0.00 | 0.00 | 17 |
| Q19 | single_hop | corpus | 0 | 0.876 | Sl | 1.00 | 0.73 | 1.00 | 1.00 | 18 |
| Q20 | single_hop | mixed | 0 | 0.808 | Il | 1.00 | 0.93 | 0.33 | 1.00 | 20 |
| Q21 | single_hop | corpus | 0 | 0.836 | Sl | 1.00 | 0.76 | 0.59 | 1.00 | 18 |
| Q22 | single_hop | corpus | 0 | 0.861 | Sl | 1.00 | 0.65 | 0.50 | 1.00 | 22 |
| Q23 | single_hop | corpus | 0 | 0.843 | Sl | 1.00 | 0.50 | 0.50 | 1.00 | 18 |
| Q24 | single_hop | corpus | 0 | 0.861 | Sl | 1.00 | 0.65 | 0.50 | 1.00 | 17 |
| Q25 | single_hop | corpus | 0 | 0.887 | Sl | 0.00 | 0.00 | 0.00 | 0.00 | 16 |
| Q26 | single_hop | corpus | 0 | 0.885 | Sl | 1.00 | 0.90 | 1.00 | 1.00 | 17 |
| Q27 | single_hop | corpus | 0 | 0.802 | Sl | 1.00 | 0.83 | 0.87 | 1.00 | 19 |
| Q28 | single_hop | corpus | 0 | 0.879 | Sl | 0.00 | 0.00 | 0.00 | 0.00 | 15 |
| Q29 | single_hop | corpus | 0 | 0.786 | Sl | 1.00 | 0.91 | 0.90 | 1.00 | 16 |
| Q30 | single_hop | corpus | 2 | 0.850 | Sl/Sl | 1.00 | 0.92 | 0.78 | 1.00 | 33 |
| Q31 | table_chart | corpus | 0 | 0.925 | Ss | 1.00 | 0.97 | 1.00 | 1.00 | 19 |
| Q32 | table_chart | corpus | 0 | 0.911 | Ss | 1.00 | 0.87 | 1.00 | 1.00 | 31 |
| Q33 | table_chart | corpus | 0 | 0.901 | Ss | 1.00 | 0.69 | 1.00 | 1.00 | 22 |
| Q34 | table_chart | corpus | 2 | 0.879 | Sl/Sl | 0.00 | 0.00 | 0.83 | 1.00 | 19 |
| Q35 | table_chart | corpus | 0 | 0.856 | Sl | 1.00 | 0.66 | 1.00 | 1.00 | 20 |
| Q36 | table_chart | corpus | 2 | 0.860 | Sl/Sl | 1.00 | 0.99 | 1.00 | 1.00 | 25 |
| Q37 | table_chart | corpus | 0 | 0.837 | Sl | 1.00 | 1.00 | 1.00 | 1.00 | 18 |
| Q38 | table_chart | mixed | 4 | 0.834 | Il/Pl/Sl/Sl | 1.00 | 0.80 | 0.49 | 1.00 | 34 |
| Q39 | table_chart | corpus | 0 | 0.892 | Sl | 1.00 | 0.89 | 0.89 | 1.00 | 42 |
| Q40 | table_chart | corpus | 0 | 0.808 | Sl | 1.00 | 0.97 | 0.83 | 1.00 | 16 |
| Q41 | table_chart | mixed | 0 | 0.863 | Il | 1.00 | 1.00 | 0.64 | 1.00 | 22 |
| Q42 | table_chart | corpus | 0 | 0.805 | Sl | 1.00 | 0.95 | 0.87 | 1.00 | 33 |
| Q43 | table_chart | corpus | 0 | 0.849 | Sl | 1.00 | 0.84 | 1.00 | 1.00 | 23 |
| Q44 | multi_hop | mixed | 2 | 0.850 | Il/Il | 0.50 | 0.88 | 0.00 | 0.00 | 27 |
| Q45 | multi_hop | corpus | 2 | 0.875 | Sl/Sl | 0.00 | 0.00 | 0.00 | 1.00 | 23 |
| Q46 | multi_hop | corpus | 2 | 0.811 | Sl/Sl | 1.00 | 0.80 | 0.20 | 1.00 | 40 |
| Q47 | multi_hop | corpus | 2 | 0.893 | Sl/Sl | 1.00 | 0.72 | 0.50 | 1.00 | 23 |
| Q48 | multi_hop | corpus | 2 | 0.832 | Sl/Sl | 1.00 | 0.76 | 0.75 | 1.00 | 21 |
| Q49 | multi_hop | corpus | 2 | 0.863 | Sl/Sl | 1.00 | 0.74 | 0.25 | 1.00 | 33 |
| Q50 | multi_hop | corpus | 2 | 0.884 | Sl/Sl | 1.00 | 0.98 | 0.33 | 1.00 | 18 |
| Q51 | multi_hop | corpus | 2 | 0.888 | Sl/Sl | 1.00 | 0.75 | 0.50 | 1.00 | 20 |
| Q52 | multi_hop | corpus | 0 | 0.887 | Sl | 0.00 | 0.03 | 0.92 | 1.00 | 17 |
| Q53 | multi_hop | corpus | 2 | 0.833 | Sl/Sl | 0.82 | 0.53 | 0.00 | 1.00 | 38 |
| Q54 | multi_hop | corpus | 0 | 0.892 | Sl | 1.00 | 0.45 | 1.00 | 0.67 | 18 |
| Q55 | multi_hop | corpus | 0 | 0.863 | Sl | 1.00 | 0.62 | 0.50 | 1.00 | 30 |
| Q56 | keyword | corpus | 2 | 0.861 | Sl/Sl | 1.00 | 1.00 | 0.10 | 1.00 | 19 |
| Q57 | keyword | corpus | 0 | 0.819 | Sl | 1.00 | 1.00 | 1.00 | 1.00 | 17 |
| Q58 | keyword | corpus | 0 | 0.838 | Sl | 0.00 | 0.88 | 1.00 | 1.00 | 16 |
| Q59 | keyword | corpus | 2 | 0.886 | Sl/Sl | 1.00 | 0.68 | 0.70 | 1.00 | 19 |
| Q60 | keyword | corpus | 0 | 0.866 | Sl | 1.00 | 0.84 | 1.00 | 1.00 | 16 |
| Q61 | keyword | corpus | 0 | 0.844 | Sl | 0.71 | 0.90 | 0.83 | 1.00 | 81 |
| Q62 | keyword | corpus | 0 | 0.899 | Sl | 1.00 | 0.64 | 0.88 | 1.00 | 16 |
| Q63 | out_of_corpus | mixed | 0 | 0.795 | Il | - | - | - | - | 35 |
| Q64 | out_of_corpus | mixed | 0 | 0.761 | Is | - | - | - | - | 16 |
| Q65 | out_of_corpus | corpus | 0 | 0.812 | Il | - | - | - | - | 17 |
| Q66 | out_of_corpus | mixed | 0 | 0.841 | Il | - | - | - | - | 21 |

## 7. What this baseline is for, and what follows

- **Reference for planned changes.** The local embedding swap and the fine-tuned query model (`finetune/`) are each compared with this run on the same 66 questions. With 66 questions, differences under about 5 points are noise; the per-question table shows which questions moved.
- **Thresholds already changed from it.** Sufficiency lower threshold 0.78 to 0.75 and answer cache threshold 0.96 to 0.975 (D-50).
- **Improvement candidates it points to,** in rough order of expected gain:
  1. Retrieval of the right section and the right year: contents pages and the other year's guide outrank the answer (5 refusals).
  2. Generation declining when the answer is present but last in the context or spread over passages (Q17, Q52).
  3. Lower context precision: fewer, more relevant passages after reranking.
  4. Conflicting documents: prefer the more specific or newer source (Q09, Q18).

Raw results: `eval/results/baseline-amu.raw.json`, scores: `eval/results/baseline-amu.scored.json` (git-ignored; viewable on the evaluation page).
