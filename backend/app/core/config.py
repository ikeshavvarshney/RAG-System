import os
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# .../RAG-System/backend/app/core/config.py -> .../RAG-System
_REPO_ROOT = Path(__file__).resolve().parents[3]
_BACKEND_ROOT = _REPO_ROOT / "backend"
_STORAGE_PATHS = ("CHROMA_PATH", "SESSION_STORE_ROOT", "DOCUMENTS_PATH","EMBEDDING_CACHE_DIR", "VISION_CACHE_DIR", "OCR_CACHE_DIR", "CACHE_PATH")

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    #---Logging ---
    LOG_LEVEL: str = "INFO"

#---API key pools (comma-separated strings) ---
    GEMINI_API_KEYS: str =""
    TAVILY_API_KEYS: str =""


#---Storage ----
    # The persistent corpus. Session uploads never land here.
    CHROMA_PATH: str = "./data/chroma"
    # One Chroma directory per session, so a session's uploads are dropped by removing a directory
    # and cannot contaminate the corpus that RQ1/RQ2 are measured against.
    SESSION_STORE_ROOT: str = "./data/sessions"
    # Originals of uploaded corpus documents, for the document viewer. Session originals sit in the session directory.
    DOCUMENTS_PATH: str = "./data/documents"
    # The ingested corpus (AMU documents); the viewer reads originals from here when none was uploaded.
    CORPUS_FILES_DIR: str = str(_REPO_ROOT / "data" / "amu_corpus" / "files")
    SESSION_TTL_HOURS: float = 24.0
    SESSION_MAX_DOCUMENTS: int = 5

    #---Vision & Embedding (Week 3) ---
    # A local sentence-transformers model (path or hub name), or a Gemini model name starting with "gemini".
    # bge-base fine-tuned on AMU pairs: finetune/02-embeddings.md. Changing it means re-embedding the corpus.
    EMBEDDING_MODEL: str = "./data/models/bge-base-amu"
    VISION_MODEL: str = "gemini-3.5-flash-lite"
    MAX_VISION_PAGES: int = 80
    EMBEDDING_CACHE_DIR: str = "./data/cache/embeddings"
    VISION_CACHE_DIR: str = "./data/cache/vision"
    OCR_CACHE_DIR: str = "./data/cache/ocr"


    #--- Query pipeline (Week 4) ---
    QUERY_MODEL: str = "gemini-3.5-flash-lite"
    # Fine-tuned Qwen3-1.7B on a llama.cpp server (scripts/llm_server.py writes the URL and key into .env).
    # QWEN_STAGES lists the stages it serves, e.g. "query_expansion,query_history"; empty keeps all on Gemini.
    QWEN_BASE_URL: str = ""
    QWEN_API_KEY: str = ""
    QWEN_STAGES: str = ""
    QWEN_TIMEOUT_SEC: float = Field(default=60.0, gt=0)
    GENERATION_MODEL: str = "gemini-3.5-flash-lite"
    GENERATION_MAX_OUTPUT_TOKENS: int = Field(default=2048, ge=64)
    QUERY_MAX_CHARS: int = 2000
    # Total queries sent to dense search, the original included.
    EXPANSION_COUNT: int = Field(default=4, ge=3, le=5)
    EXPANSION_ENABLED: bool = True
    RETRIEVAL_TOP_K: int = 20
    HISTORY_MAX_TURNS: int = 3
    HISTORY_MAX_SESSIONS: int = 1000
    HISTORY_IDLE_HOURS: float = 24.0
    CACHE_PATH: str = "./data/answer_cache"
    # A hit bypasses the whole pipeline, so err high: a miss only costs a retrieval.
    # AMU pairs (eval/calibrate_cache.py) with bge-base-amu: different questions up to 0.910, paraphrases 0.697-0.935.
    # The groups overlap, so this sits above every different pair and catches only near repeats (Gemini was 0.975).
    CACHE_SIMILARITY_THRESHOLD: float = Field(default=0.93, ge=0.0, le=1.0)

    #--- Decomposition (Week 5) ---
    DECOMPOSITION_ENABLED: bool = True
    DECOMPOSITION_MAX_SUB_QUESTIONS: int = Field(default=4, ge=2, le=6)

    #--- Fusion and reranking (Week 5) ---
    # Dense share of the RRF score, the RQ1 ablation variable. 1.0 is dense-only, 0.0 sparse-only.
    FUSION_DENSE_WEIGHT: float = Field(default=0.5, ge=0.0, le=1.0)
    RRF_K: int = Field(default=60, ge=1)
    RERANK_ENABLED: bool = True
    RERANK_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    # Measured on a 2-core CPU with 500-token chunks: 30 at 512 tokens took ~4s, 20 at 256 ~1.3s.
    RERANK_CANDIDATES: int = Field(default=20, ge=1)
    RERANK_MAX_LENGTH: int = Field(default=256, ge=32)
    RERANK_TOP_K: int = Field(default=8, ge=1)
    CONTEXT_TOKEN_BUDGET: int = Field(default=3000, ge=1)

    #--- Sufficiency (Week 5) ---
    # Gated on the best dense cosine similarity, since RRF scores carry no absolute relevance and BM25 is unbounded.
    # Calibrated on the 66-question AMU eval set with bge-base-amu (run bge-amu, every verdict by the model):
    # answerable 0.464-0.842, out-of-corpus 0.404-0.623, model said insufficient up to 0.683. A false auto-pass skips
    # web search on a miss, which costs more than an extra LLM call, so HIGH sits above every insufficient score seen;
    # LOW stays under the weakest answerable question. Gemini embeddings used 0.90 / 0.75 (run baseline-amu).
    SUFFICIENCY_HIGH_THRESHOLD: float = Field(default=0.72, ge=0.0, le=1.0)
    SUFFICIENCY_LOW_THRESHOLD: float = Field(default=0.45, ge=0.0, le=1.0)
    SUFFICIENCY_LLM_ENABLED: bool = True
    SUFFICIENCY_LLM_MODEL: str = "gemini-3.5-flash-lite"
    SUFFICIENCY_LLM_TOP_K: int = Field(default=5, ge=1)
    # Long enough for a whole CHUNK_MAX_TOKENS passage: at 700 the verdict missed answers that sat past the cut.
    SUFFICIENCY_LLM_PASSAGE_CHARS: int = Field(default=4000, ge=50)
    SUFFICIENCY_LLM_MAX_OUTPUT_TOKENS: int = Field(default=200, ge=16)

    #--- Web search fallback (Week 5) ---
    WEB_SEARCH_MAX_RESULTS: int = Field(default=5, ge=1, le=20)
    WEB_SEARCH_TIMEOUT_SEC: float = Field(default=10.0, gt=0)
    WEB_SEARCH_DEPTH: Literal["basic", "advanced", "fast", "ultra-fast"] = "basic"
    WEB_SEARCH_QUERY_MAX_CHARS: int = Field(default=400, ge=20)
    WEB_SEARCH_MAX_RETRIES: int = Field(default=2, ge=0)
    WEB_SEARCH_BACKOFF_SEC: float = Field(default=0.5, ge=0)
    # A key over its plan limit stays out this long before being probed again.
    WEB_SEARCH_EXHAUSTED_BLOCK_SEC: int = Field(default=3600, ge=1)
    # Web results allowed into the rerank pool: fused[:RERANK_CANDIDATES - n_web] + web[:WEB_MAX_IN_POOL].
    WEB_MAX_IN_POOL: int = Field(default=5, ge=0)
    # The Tavily query is rewritten from the question plus short excerpts of the retrieved document passages.
    WEB_QUERY_REWRITE_ENABLED: bool = True
    WEB_QUERY_CONTEXT_PASSAGES: int = Field(default=3, ge=1)
    WEB_QUERY_PASSAGE_CHARS: int = Field(default=300, ge=50)
    # Web results scoring below this cosine similarity to the rewritten query (local sentence embeddings) are dropped.
    WEB_RELEVANCE_ENABLED: bool = True
    WEB_RELEVANCE_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    WEB_RELEVANCE_MIN_SCORE: float = Field(default=0.30, ge=0.0, le=1.0)

#---OCR (Tesseract) ---
    # Absolute path to the Tesseract binary. Overridable per machine via .env
    # so the wrapper does not depend on the developer's system PATH.
    TESSERACT_CMD: str = str(_REPO_ROOT / "vendor" / "tesseract" / "tesseract.exe")


#---Frontend / CORS ---
    FRONTEND_ORIGIN: str ="http://localhost:3000"

    #--- Chunking contract ---
    CHUNK_MIN_TOKENS: int =200
    CHUNK_MAX_TOKENS: int =800
    CHUNK_TARGET_TOKENS: int =500

    def qwen_stages(self) -> set[str]:
        return {stage.strip() for stage in self.QWEN_STAGES.split(",") if stage.strip()}

    @model_validator(mode="after")
    def resolve_tesseract_cmd(self) -> "Settings":
        """Normalise TESSERACT_CMD into an absolute path to the binary."""
        path = Path(self.TESSERACT_CMD)

        if not path.is_absolute():
            path = _REPO_ROOT / path

        path = path.resolve()

        if path.is_dir():
            path = path / ("tesseract.exe" if os.name == "nt" else "tesseract")

        self.TESSERACT_CMD = str(path)
        return self

    @model_validator(mode="after")
    def resolve_storage_paths(self) -> "Settings":
        # Relative to backend/, not the cwd: a different cwd would open an empty store.
        for name in _STORAGE_PATHS:
            setattr(self, name, str((_BACKEND_ROOT / getattr(self, name)).resolve()))
        if self.EMBEDDING_MODEL.startswith("."):
            self.EMBEDDING_MODEL = str((_BACKEND_ROOT / self.EMBEDDING_MODEL).resolve())
        return self

    @model_validator(mode="after")
    def check_token_bounds(self) -> "Settings":
        if self.CHUNK_MIN_TOKENS > self.CHUNK_MAX_TOKENS:
            raise ValueError(
                f"CHUNK_MIN_TOKENS ({self.CHUNK_MIN_TOKENS}) cannot exceed "
                f"CHUNK_MAX_TOKENS ({self.CHUNK_MAX_TOKENS})"
            )
        return self

    @model_validator(mode="after")
    def check_sufficiency_thresholds(self) -> "Settings":
        if self.SUFFICIENCY_LOW_THRESHOLD > self.SUFFICIENCY_HIGH_THRESHOLD:
            raise ValueError(
                f"SUFFICIENCY_LOW_THRESHOLD ({self.SUFFICIENCY_LOW_THRESHOLD}) cannot exceed "
                f"SUFFICIENCY_HIGH_THRESHOLD ({self.SUFFICIENCY_HIGH_THRESHOLD})"
            )
        return self

settings =Settings()