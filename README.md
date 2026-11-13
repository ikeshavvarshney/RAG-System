# Multimodal Hybrid-Retrieval RAG Framework

A Retrieval-Augmented Generation (RAG) system that ingests mixed-media documents (PDF, DOCX, and images) and answers natural-language questions with verifiable citations to their sources.

**Minor Project · 8 Weeks · 2 Members**

---

## Synopsis

Tables and charts are read by a vision-language model (OCR for scanned pages and as fallback), every passage is indexed for both dense and keyword search, and the two result lists are merged by Reciprocal Rank Fusion. Two design choices are evaluated as controlled experiments with RAGAS: the dense/sparse fusion weighting (RQ1) and vision versus OCR-only extraction (RQ2). The problem, objectives and scope are in [01. Project Overview](docs/01-project-overview.md).

---

## Demo Corpus: Aligarh Muslim University

For demonstration the system runs as a question-answering assistant for **Aligarh Muslim University (AMU)**, the way an organisation would deploy RAG over its own policies. The index holds 146 official AMU documents (about 2,900 pages, 4,727 passages) in `data/amu_corpus/`, covering what students, teachers and non-teaching staff look up:

- admissions guides and supplements, fee refunds, examination and unfair-means regulations
- the AMU Act, Statutes, Executive and Academic Ordinances, Ph.D. ordinances and regulations
- leave, pay, pension, promotion (CAS, MACP) and recruitment rules for teaching and non-teaching staff
- hostel rules and dues, anti-ragging rules, conduct and discipline, scholarships, student services and forms

[data/amu_corpus/README.md](data/amu_corpus/README.md) describes every document and its source. The research evaluation was run on the original general-domain corpus in `data/corpus/`, kept for reproducing those results.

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
| [05. Research Methodology](docs/05-research-methodology.md) | Experimental design and both ablation studies |
| [06. Implementation Plan](docs/06-implementation-plan.md) | Schedule, work distribution, risks |
| [07. Design Decisions](docs/07-design-decisions.md) | Every significant decision with its reasoning |
| [08. Running the System](docs/08-running-the-system.md) | Setup, running, corpus, ingestion, evaluation |
