# Multimodal Hybrid-Retrieval RAG Framework

A Retrieval-Augmented Generation (RAG) system that ingests mixed-media documents (PDF, DOCX, and images) and answers natural-language questions with verifiable citations to their sources.

**Minor Project · 8 Weeks · 2 Members**

---

## Synopsis

Tables and charts are read by a vision-language model (OCR for scanned pages and as fallback), every passage is indexed for both dense and keyword search, and the two result lists are merged by Reciprocal Rank Fusion. Answers are verified against their citations and fall back to web search when the documents cannot answer. The system is evaluated with RAGAS on a 66-question set over the AMU corpus, judged by a model from a different family than the generator. Embeddings run on a locally fine-tuned model (`bge-base-amu`), and six small query tasks can be served by a fine-tuned Qwen3-1.7B. The problem, objectives and scope are in [01. Project Overview](docs/01-project-overview.md).

---

## Demo Corpus: Aligarh Muslim University

For demonstration the system runs as a question-answering assistant for **Aligarh Muslim University (AMU)**, the way an organisation would deploy RAG over its own policies. The index holds 146 official AMU documents (about 2,900 pages, 4,727 passages) in `data/amu_corpus/`, covering what students, teachers and non-teaching staff look up:

- admissions guides and supplements, fee refunds, examination and unfair-means regulations
- the AMU Act, Statutes, Executive and Academic Ordinances, Ph.D. ordinances and regulations
- leave, pay, pension, promotion (CAS, MACP) and recruitment rules for teaching and non-teaching staff
- hostel rules and dues, anti-ragging rules, conduct and discipline, scholarships, student services and forms

[data/amu_corpus/README.md](data/amu_corpus/README.md) describes every document and its source. The original general-domain corpus in `data/corpus/` is kept for the planned ablation studies (see [05. Research Methodology](docs/05-research-methodology.md)), which have not been run.

---

## Results

RAGAS on the 66-question AMU set (62 scored, 4 out-of-corpus reported by outcome), judge Groq `openai/gpt-oss-120b`:

| Run | Embeddings | Faithfulness | Answer relevancy | Context precision | Context recall |
|---|---|---|---|---|---|
| [`baseline-amu`](eval/baseline-amu-report.md) | Gemini `gemini-embedding-001` | 0.84 | 0.73 | 0.63 | 0.90 |
| [`bge-amu`](eval/bge-amu-report.md) | Local `bge-base-amu` (fine-tuned) | 0.83 | 0.71 | 0.63 | 0.89 |

The local embedder is level with Gemini end to end (all metrics within 0.025) and makes the embedding step about 8 s faster per new question. The fine-tuned Qwen3-1.7B matches or beats the Gemini stages it replaces on held-out tests ([finetune/10-training-report.md](finetune/10-training-report.md)); end to end (`qwen-amu`, [report](eval/qwen-amu-report.md)) it is level on single-hop and table questions but weaker on multi-hop ones, because it splits fewer compound questions, so decomposition stays on Gemini and the other five tasks run on the model.

The project report is in [report/Project_Report.docx](report/Project_Report.docx).

---

## System Summary

```mermaid
flowchart TD
    subgraph Ingestion
        A[PDF / DOCX / Image] --> B[Extraction<br/>text · vision · OCR]
        B --> C[Structure-aware<br/>chunking]
        C --> D[Dual indexing]
    end

    D --> E[(Vector store<br/>+ keyword index)]

    subgraph Query
        F[Question] --> G[Guardrails · history ·<br/>cache · expansion]
        G --> H[Hybrid retrieval<br/>+ rank fusion]
        H --> I[Sufficiency check<br/>+ reranking]
        I --> J[Generation<br/>+ citation filtering]
    end

    E --> H
    J --> K[Cited answer]
```

---

## Documentation

| Document | Contents |
|---|---|
| [01. Project Overview](docs/01-project-overview.md) | Problem statement, objectives, scope, constraints |
| [02. Requirements Specification](docs/02-requirements-specification.md) | Functional requirements and traceability |
| [03. System Architecture](docs/03-system-architecture.md) | Pipelines, data model, query stream protocol |
| [04. Technology Stack](docs/04-technology-stack.md) | Models, libraries and services |
| [05. Research Methodology](docs/05-research-methodology.md) | Evaluation design; the two planned ablation studies (not run) |
| [06. Implementation Plan](docs/06-implementation-plan.md) | Schedule, work distribution, risks, status |
| [07. Design Decisions](docs/07-design-decisions.md) | Every significant decision with its reasoning |
| [08. Running the System](docs/08-running-the-system.md) | Setup, running, corpus, ingestion, evaluation |
| [Evaluation reports](eval/) | [`baseline-amu`](eval/baseline-amu-report.md), [`bge-amu`](eval/bge-amu-report.md) and [`qwen-amu`](eval/qwen-amu-report.md) run reports |
| [Fine-tuning](finetune/README.md) | Local embeddings and the fine-tuned Qwen3-1.7B: plan, data, training, serving |
