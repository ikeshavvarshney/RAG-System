# 4. Technology Stack

The components the system is built from. The reasoning behind each significant choice is recorded once, in [07. Design Decisions](07-design-decisions.md); the constraints that shape them (no GPU, free tiers only) are in 1.4.

---

## 4.1 Models

| Model | Location | Role | Decision |
|---|---|---|---|
| Gemini `gemini-3.5-flash-lite` | API | Answer generation, vision extraction, verification, sufficiency; also the fallback for the six small query stages | D-01, D-28 |
| `bge-base-amu` (`BAAI/bge-base-en-v1.5` fine-tuned on 8,273 AMU question-passage pairs) | Local, CPU | Dense embeddings for passages and queries, 768 dimensions | D-54, D-29 |
| Qwen3-1.7B with LoRA, Q4_K_M GGUF | llama.cpp on AWS EC2 | Greeting, guardrail, conversational resolution, query expansion, decomposition, web query rewriting (per stage, `QWEN_STAGES`) | D-55 |
| `ms-marco-MiniLM-L-6-v2` | Local, CPU | Cross-encoder reranking | D-25 |
| `all-MiniLM-L6-v2` | Local, CPU | Relevance filter for web search results | 3.2 |
| Tesseract | Local, CPU | OCR for scanned pages and as the vision fallback | D-27 |

Gemini `gemini-embedding-001` was the embedding model until the switch to `bge-base-amu` (D-02, D-54) and can still be selected through `EMBEDDING_MODEL`. The generation model is its own setting (`GENERATION_MODEL`), so moving it to a larger model is a configuration change, and the evaluation can measure whether that changes answer quality. Training and teacher inference for the two fine-tuned models ran on Kaggle (vLLM, Unsloth, TRL, sentence-transformers); see [finetune/](../finetune/README.md).

---

## 4.2 Backend

| Component | Role |
|---|---|
| FastAPI | HTTP service, asynchronous request handling, automatic API documentation |
| Uvicorn | ASGI server |
| Pydantic | Passage and citation schema, request/response validation |
| pydantic-settings | Typed configuration loaded from environment |
| LangChain | Both pipelines are composed as LCEL chains of Runnable stages |
| sentence-transformers | Executes the local cross-encoder |
| tiktoken | Token counting for chunk-size targets |
| httpx | HTTP client for services without a first-party adapter |

**FastAPI** was chosen for native asynchronous support: dense and sparse retrieval run concurrently, and decomposed questions retrieve for several sub-questions in parallel. Its Pydantic integration means the API schema and the internal data model are defined once.

**Pydantic** enforces the passage schema at runtime. Since that schema is the contract between two independently developed pipelines, a validation failure surfaces at the boundary where it occurs rather than as a confusing downstream error.

**LangChain** provides the outer composition and selected components rather than every stage. Each pipeline is one named LCEL chain (`ingestion_chain`, `query_chain`) that the HTTP handlers invoke; inside a chain the stages are plain Python functions, which keeps them directly testable. LangChain components are used where they fit: the recursive text splitter (and the Gemini embeddings adapter, when a Gemini embedding model is selected) the chunker builds on. Generation and vision call the Google GenAI SDK directly, and Chroma, `rank_bm25` and Tavily are used through their own clients, because the wrapper that owns key rotation and usage recording needs direct access to each response. Conditional stages are ordinary branches in the pipeline function. LangGraph was considered and rejected: the query pipeline is an acyclic branching graph with no loops or replanning, so a state-machine framework would add complexity without capability.

---

## 4.3 Storage and Retrieval

| Component | Role | Decision |
|---|---|---|
| Chroma | Vector store, persisted to local disk, filterable by scope and extraction method | D-03 |
| rank_bm25 | In-process BM25 keyword index, rebuilt from the vector store | D-04, D-22 |

---

## 4.4 Document Processing

| Component | Role |
|---|---|
| PyMuPDF | PDF text extraction and page rasterisation (D-26) |
| python-docx | DOCX body text and embedded image extraction |
| pytesseract | Python binding for the Tesseract OCR engine |
| Pillow | Image handling for OCR and vision extraction |

**Installation note.** The PyTorch dependency underlying sentence-transformers defaults to a GPU build that is substantially larger than required, so the CPU-only build must be specified explicitly. The cross-encoder downloads its weights on first use, so it is initialised during environment setup rather than on first request. Tesseract is a standalone binary, vendored at `vendor/tesseract/`, and needs no model download.

---

## 4.5 External Services

| Service | Role | Decision |
|---|---|---|
| Tavily | Web search fallback when corpus retrieval is assessed as insufficient | D-06 |

---

## 4.6 Frontend

| Component | Role |
|---|---|
| Next.js (App Router) | Web application framework |
| React with TypeScript | Component model and type safety across the API boundary |
| Tailwind CSS | Styling |

TypeScript types mirror the backend's Pydantic models, particularly the citation union, so branching on citation type is checked at compile time. Query progress arrives over the stream described in 3.7, with no additional client library. The frontend makes no direct calls to any model provider: credentials stay server-side, and the only value exposed to the client is the backend's base URL.

---

## 4.7 Evaluation

| Component | Role |
|---|---|
| RAGAS | Faithfulness, answer relevancy, context precision, context recall |
| pandas | Results aggregation |
| matplotlib | Result figures |

RAGAS was selected as an established evaluation framework for RAG systems: its metrics are documented and comparable to those reported in the literature, which matters for a project whose output includes a written report. It invokes a language model for its judgments: one full run on the 66-question AMU set uses about 1.45 million judge tokens, the project's heaviest API consumption.

---

## 4.8 Development Tooling

| Tool | Role |
|---|---|
| pytest with pytest-asyncio | Test suite, with asynchronous support for pipeline stages |
| ruff | Linting and formatting |
| Python 3.11+ | Backend runtime |

---

## 4.9 Other Technologies Not Adopted

Alternatives to the components above are covered by their decisions in 07. Beyond those:

| Technology | Reason not adopted |
|---|---|
| Dedicated guardrails frameworks | Rigorous, but guardrails are two requirements here rather than a research focus. Cited in related work as the established alternative |
| Task queues | Ingestion is a one-time batch operation rather than a continuous background workload |
