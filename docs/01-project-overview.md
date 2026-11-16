# 1. Project Overview

## 1.1 Problem Statement

Retrieval-Augmented Generation grounds a language model's output in retrieved source material, reducing fabrication and allowing answers to cite where their information came from. Standard RAG implementations, however, carry two structural weaknesses that become apparent as soon as they are applied to real-world documents.

**Loss of non-textual information.** Reports, research papers, statistical bulletins, and technical documentation express a substantial portion of their content through tables, charts, and figures. Standard text extraction either discards this content entirely or reduces it to a positionally-ordered sequence of characters in which the relationship between a value and its row and column header is destroyed. A question whose answer lies in a table is therefore frequently unanswerable, even when the document containing it has been correctly retrieved.

**Single-mode retrieval.** Dense vector retrieval matches on semantic similarity and handles paraphrase well, but degrades on queries containing exact identifiers, part numbers, statute references, or uncommon proper nouns, precisely the cases where lexical matching is most reliable. Sparse keyword retrieval has the complementary profile. Systems committing to one mode inherit that mode's blind spot.

A third, secondary issue motivates part of the design: users interact with a question-answering system conversationally. A question such as "why did it decline?" is meaningless to a retriever in isolation, yet is entirely natural as the second turn of a conversation.

## 1.2 Objectives

### Primary Objective

Build a working end-to-end retrieval-augmented generation system that:

- ingests a corpus of documents spanning PDF, DOCX, and image formats (demonstrated over 146 official documents of Aligarh Muslim University);
- extracts textual, tabular, and graphical content through a vision-language model with an OCR fallback path;
- indexes each resulting passage for both dense and sparse retrieval;
- answers natural-language questions with inline citations traceable to a specific document and page;
- exposes this functionality through a web interface.

### Evaluation Objective

Measure answer quality with the RAGAS metric suite on a hand-constructed reference set over the AMU corpus, analyse the failures, and use the same set to measure each later change to the system.

### Model Adaptation Objective

Reduce dependence on the hosted API by replacing the embedding model with a local, domain-adapted one and moving six small query tasks to a fine-tuned small language model, and measure whether answer quality is preserved. This work is documented in [finetune/](../finetune/README.md).

### Planned Research Questions (not run)

Two design choices were designed as controlled experiments: **RQ1**, the dense/sparse weighting in Reciprocal Rank Fusion, and **RQ2**, vision-language extraction against OCR-only extraction on table and chart questions. The design is in [05. Research Methodology](05-research-methodology.md) and the evaluation harness supports both, but neither ablation has been run; they are future work and are not part of the project report.

### Deliverables

1. The implemented system, running locally.
2. The project report (`report/Project_Report.docx`): architecture, implementation, model adaptation and evaluation results.
3. A reproducible evaluation harness, the reference QA sets, and the run reports in `eval/`.
4. A live demonstration.

## 1.3 Scope

### Current Scope

| Area | Included |
|---|---|
| **Document ingestion** | Type-based routing for PDF/DOCX/image; text-layer extraction; vision-model extraction of tables, charts, and embedded images; OCR for scanned documents and vision fallback; structure-aware chunking; dual indexing |
| **Retrieval** | Multi-query expansion; parallel dense and sparse search; Reciprocal Rank Fusion; sufficiency assessment; web-search fallback; cross-encoder reranking |
| **Generation** | Cited answer generation; groundedness filtering; output safety checks; semantic answer caching |
| **Conversation** | Greeting short-circuit; follow-up question resolution against recent turns |
| **User documents** | Ad-hoc upload of up to 5 documents per session with scoped retrieval; document deletion |
| **Interface** | Web application supporting upload, chat-style querying, citation display, live pipeline-stage feedback, and per-query token/cost reporting |
| **Evaluation** | RAGAS scoring over a hand-built QA set; run comparison |
| **Model adaptation** | Local embedding model fine-tuned on AMU question-passage pairs (`bge-base-amu`); Qwen3-1.7B fine-tuned with LoRA for six query tasks, served by llama.cpp on AWS EC2 with Gemini as fallback |

### Future Scope

The following are deferred. Each is a natural extension of the current system rather than a discarded idea, and the rationale records the constraint that defers it.

| Deferred to future work | Rationale |
|---|---|
| The RQ1 and RQ2 ablation studies | Designed in 05 and supported by the harness; each full RAGAS run needs about a day of free judge budget, and RQ2 also needs two dedicated indexes |
| Distributed or horizontally-scaled infrastructure | The corpus does not require it; warranted once corpus size grows by an order of magnitude |
| Local GPU-based model inference | Constrained by currently available hardware; the fine-tuned query model runs on a CPU server |

## 1.4 Constraints

**Hardware.** No dedicated GPU is available. Generation, vision extraction, sufficiency and verification run through hosted APIs. Embeddings, reranking, the web-result filter and OCR run locally on CPU. Model training and teacher inference used Kaggle's free T4 GPUs, and the fine-tuned query model is served from a small AWS EC2 instance that is started only when needed.

**Cost.** The project operates entirely within free service tiers, plus existing AWS credits for the query-model server. This constrains request volume and shapes several design decisions, most visibly the multi-key rotation utility and the caching layers (see 3.6).

**Timeline.** Eight weeks for the core system, with one major build stage per week, followed by a second phase for the AMU corpus, the evaluation and model adaptation. The schedule and its risk points are set out in [06. Implementation Plan](06-implementation-plan.md).

**Corpus.** 146 persistently indexed AMU documents for the demonstration and evaluation. Ad-hoc user uploads are capped at 5 documents per session.

**Team.** Two members, with the ingestion and query pipelines assigned to separate owners. This makes the passage schema a formal interface contract between the two halves of the system rather than an internal detail.

## 1.5 Outcomes

The baseline evaluation on the AMU corpus reached faithfulness 0.84, answer relevancy 0.73, context precision 0.63 and context recall 0.90 over 62 scored questions; the local embedding model matched it end to end. The full results are in the project report and in `eval/`.
