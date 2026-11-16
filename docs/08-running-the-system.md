# 8. Running the System

Every command below is run from the repository root unless stated otherwise. Paths use forward slashes, which work in PowerShell, Git Bash and on Unix alike; the two places where the shell genuinely matters are marked.

---

## 8.1 Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.11 or later | Backend. Developed on 3.13. |
| Node.js | 18.18 or later | Frontend. |
| Git Bash or a POSIX shell | any | Only for `scripts/fetch_corpus.sh`. |
| Tesseract | 5.x | The OCR engine, used for scanned pages and when a vision call fails; vendored at `vendor/tesseract/`. |

A Gemini API key is required: vision extraction during ingestion, and sufficiency, generation and verification at query time, call the API.

Embeddings are computed locally by the fine-tuned `bge-base-amu` model (D-54), loaded from `backend/data/models/bge-base-amu` (`EMBEDDING_MODEL`). The model (about 440 MB) is git-ignored: copy it into that folder from the output of [`finetune/notebooks/embedding-finetune.ipynb`](../finetune/notebooks/embedding-finetune.ipynb) or from the local backup `finetune/data/embed-final/`. The index must be built with the same model that embeds queries; setting `EMBEDDING_MODEL=gemini-embedding-001` selects Gemini embeddings but needs an index built with them.

---

## 8.2 First-Time Setup

### Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment. This is the one command that differs by shell:

```bash
source .venv/Scripts/activate      # Git Bash on Windows
.venv\Scripts\Activate.ps1         # PowerShell
source .venv/bin/activate          # macOS / Linux
```

Install the package in editable mode, with the development extra for the test suite:

```bash
pip install -e ".[dev]"
```

OCR uses the Tesseract binary, not a Python package with model weights. The vendored copy at `vendor/tesseract/` is the default; set `TESSERACT_CMD` in `backend/.env` to point at a system-wide install instead.

Then create the environment file:

```bash
cp .env.example .env
```

Set `GEMINI_API_KEYS` in `backend/.env`. It accepts a comma-separated list, and the client rotates through the pool on rate-limit errors, so more keys means a faster corpus ingest. `backend/.env` is git-ignored; never commit it.

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
```

`NEXT_PUBLIC_API_BASE_URL` defaults to `http://localhost:8000` and only needs changing if the backend runs elsewhere. Nothing secret belongs in this file: every `NEXT_PUBLIC_*` variable is inlined into the browser bundle.

---

## 8.3 Running the Services

### Backend

From `backend/`, with the virtual environment activated:

```bash
uvicorn app.main:app --reload
```

Serves on http://localhost:8000. Confirm it is up:

```bash
curl http://localhost:8000/api/health
# {"status":"ok","version":"0.1.0"}
```

Interactive API documentation is at http://localhost:8000/docs.

To run without activating the environment, call the interpreter directly:

```bash
cd backend && ./.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

### Frontend

From `frontend/`:

```bash
npm run dev
```

Serves on http://localhost:3000, with the overview page at `/`, the chat at `/chat`, and the evaluation dashboard at `/evaluation`.

Questions asked in the chat go to `POST /api/query/stream`. While the pipeline runs the chat lists each stage as it starts and finishes; the answer then shows numbered citations (a document and page, or a web URL), a fact-check score, and an expandable breakdown of tokens and estimated cost per stage. The cost uses the Gemini list prices in `frontend/lib/pricing.ts`; update them there if the models or prices change.

**Document viewer.** A document opens beside the conversation from three places: a document citation under an answer, a file in the session upload list, or the corpus list in the documents rail. A PDF is shown page by page, and when it was opened from a citation, the cited passage is highlighted on pages that have a text layer. An image is shown as itself. A DOCX has no fixed pages, so it shows its extracted text. The "Extracted text" tab shows what was indexed from the current page, labelled by how it was obtained (text layer, vision model, or OCR), which is the quickest way to check a table or chart transcription against the page it came from.

The viewer needs the original file. Uploads keep theirs: corpus uploads in `backend/data/documents/`, session uploads inside the session's own directory, removed with the document or the session. For the corpus ingested by the script, originals are read from `CORPUS_FILES_DIR` (default `data/amu_corpus/files/`). When no original is found, the viewer still shows the indexed text.

**Logs.** The backend logs one line per request (`METHOD path status duration id=<request id>`) and one summary line per answered query, at the level set by `LOG_LEVEL` in `backend/.env` (default `INFO`; health checks log at `DEBUG`). The frontend logs the same request line to the browser console with an `[api]` prefix, at `NEXT_PUBLIC_LOG_LEVEL` in `frontend/.env.local`. Both sides print the same request id (the `X-Request-ID` response header), so a browser line can be matched to its backend line.

**Both services must be running to upload documents or ask questions through the browser.** The backend's CORS policy allows exactly one origin, `FRONTEND_ORIGIN`, which defaults to `http://localhost:3000`. Starting the frontend on a different port (`next dev` will do this automatically if 3000 is taken) causes uploads to fail with a CORS error rather than an obvious one. Either free port 3000 or set `FRONTEND_ORIGIN` in `backend/.env` to match.

Production build:

```bash
npm run build
npm run start
```

---

## 8.4 Tests and Checks

Backend suite, from `backend/`:

```bash
pytest -q                          # whole suite
pytest tests/test_ocr.py -q        # one file
pytest -k vision -q                # by name
pytest -q -x --lf                  # stop at first failure, rerun last failures
```

One test runs the real Tesseract binary at `TESSERACT_CMD` and is skipped when that binary is missing.

Frontend checks, from `frontend/`:

```bash
npx tsc --noEmit                   # types
npm run lint                       # eslint
npm run build                      # full build, includes type checking
```

---

## 8.5 Fetching the Corpus

The system now answers over the **AMU corpus** in `data/amu_corpus/`: 146 official documents of Aligarh Muslim University (admission guides, examination regulations, the Act, Statutes and Ordinances, leave, pension and service rules, hostel rules, scholarships and forms). `data/amu_corpus/README.md` lists every document by category, its source, and which files are official versus converted from web pages. The original mixed general-domain corpus in `data/corpus/` is kept for reproducing the research evaluation (see 8.10) but is no longer indexed.

In both cases the documents are git-ignored; the `manifest.csv` beside them is the tracked artefact and the documents are re-fetchable from it.

### AMU corpus

```bash
./scripts/fetch_corpus.sh data/amu_corpus/manifest.csv data/amu_corpus/files
```

Two caveats. `amu.ac.in` and `api.amu.ac.in` serve an incomplete TLS certificate chain, so Git Bash's `curl` can fail on them where Windows' built-in `C:\Windows\System32\curl.exe` succeeds; fetch any failures with that. And the 21 files whose manifest `origin` is `converted-by-claude` were built from AMU web pages, so their `source_url` is an HTML page, not a downloadable file; the README explains how they were made.

### Original general corpus

This keeps a 250 MB corpus out of the repository while letting both machines reproduce an identical one.

**Requires a POSIX shell** (Git Bash on Windows), plus `curl` and a Python interpreter:

```bash
chmod +x scripts/fetch_corpus.sh
./scripts/fetch_corpus.sh
```

Files land in `data/corpus/files/`. The script is safe to re-run: it skips any file already on disk, so an interrupted download resumes by running it again. It prints `ok`, `skip` or `FAILED` per file and a count at the end. Failures are usually a publisher blocking the request or a moved URL, in which case fetch that file by hand and drop it in with the manifest's filename.

Optional arguments override the manifest and output directory:

```bash
./scripts/fetch_corpus.sh path/to/manifest.csv path/to/output
```

If no Python interpreter is found on `PATH`, point at one explicitly:

```bash
PYTHON=python ./scripts/fetch_corpus.sh
```

### Measuring and validating

After fetching, rewrite the manifest's page counts from the actual files:

```bash
pip install pypdf
python scripts/verify_corpus.py
```

Then check the corpus against the collection rules in D-15 to D-18 (document count, table and chart floor, at least one scanned PDF, at least one DOCX with embedded images, filename hygiene):

```bash
python scripts/validate_corpus.py                    # report only
python scripts/validate_corpus.py --strict           # exit 1 on any error
python scripts/validate_corpus.py --write-summary    # regenerate MANIFEST.md
```

---

## 8.6 Ingesting Documents

### With the ingest script

The usual way to build the index from a folder of documents. From `backend/`, with the virtual environment activated:

```bash
python scripts/ingest_corpus.py --allow-truncation --summary-json run.json
```

It ingests `data/amu_corpus/files/` by default; `--corpus-dir path/to/folder` points it elsewhere. `--allow-truncation` keeps the best pages when more pages qualify for vision than `MAX_VISION_PAGES` allows; without it such a run stops with exit code 2. Run with `--plan-vision` first to see the vision selection without any API call. The script stops at the first Gemini API error (exit code 3); running it again resumes, because vision responses, OCR results and embeddings are cached. A `429 RESOURCE_EXHAUSTED` is often the per-minute limit, so wait a few minutes and run again before assuming the daily quota is spent.

A full AMU ingest (146 documents, about 2,900 pages, 4,727 passages) took about three hours on the free tier with Gemini embeddings, almost all of it embedding and vision calls. With the local model, embedding runs on the CPU at about 0.5 passages per second (about 2.5 hours for the whole corpus on the development laptop), so the corpus was re-embedded once on a Kaggle GPU and written into Chroma with `backend/scripts/swap_embeddings.py`; a new document of about 60 passages embeds locally in about 2 minutes.

### Through the browser

Start both services, open http://localhost:3000/chat, and drop files onto the upload panel. Progress is shown for the upload, then for extraction and indexing. The result reports how many passages were indexed, broken down by extraction method, and names any file that failed with its reason.

### Through the API

The endpoint takes a multipart body with one `files` part per document:

```bash
curl -X POST http://localhost:8000/api/ingest \
  -F "files=@data/corpus/files/epa-water-technical-assistance-2023.pdf" \
  -F "files=@data/corpus/files/fao-soil-proposal-template-undated.docx"
```

To send the whole corpus in one request, build the arguments in a loop (Git Bash or any POSIX shell):

```bash
args=(); for f in data/corpus/files/*; do args+=(-F "files=@$f"); done
curl -X POST http://localhost:8000/api/ingest "${args[@]}"
```

The response reports per-file success and failure:

```json
{
  "chunk_count": 22,
  "indexed": {
    "total": 22,
    "by_extraction_method": {"text": 22, "ocr": 0, "vision": 0},
    "failed": 0,
    "vector_store_total": 52,
    "keyword_index_total": 52
  },
  "succeeded": ["epa-water-technical-assistance-2023.pdf", "..."],
  "failed": []
}
```

The original 50-document corpus takes roughly 30 to 45 minutes, nearly all of it vision calls (15 to 30 seconds each) and paced embedding. A larger key pool reduces rate-limit stalls but not per-call latency.

A run is safe to interrupt and repeat: caches, deterministic passage ids and per-batch writes mean nothing is paid for twice or duplicated (3.1). Batching still helps, because `ingest_files` extracts every file before it indexes anything, so a request that dies during extraction indexes nothing.

Limits enforced by the endpoint: 60 files per request, 50 MB per file, and `.pdf`, `.docx`, `.jpg`, `.jpeg`, `.png` only. Type is decided by sniffing magic bytes, not by the extension or the declared Content-Type. An unsupported or oversized file is reported on its own and the rest of the batch still ingests.

---

## 8.7 OCR

`TESSERACT_CMD` in `backend/.env` names the binary. It defaults to the vendored copy at `vendor/tesseract/tesseract.exe`, and a relative path is resolved against the repository root. If the binary cannot be run, every page that needs OCR is reported as a per-file error naming that path. Results are cached in `backend/data/cache/ocr/`. How OCR fits into extraction is in 3.1.

---

## 8.8 Data and Reset

| Path | Contents | Tracked |
|---|---|---|
| `backend/data/chroma/` | Vector store and keyword index | No |
| `backend/data/documents/` | Originals of documents uploaded to the corpus, for the document viewer | No |
| `backend/data/cache/vision/` | Cached vision responses, keyed by image | No |
| `backend/data/cache/ocr/` | Cached OCR text, keyed by image | No |
| `backend/data/cache/embeddings/` | Cached embeddings | No |
| `backend/data/models/bge-base-amu/` | Fine-tuned local embedding model | No |
| `backend/data/answer_cache/` | Cached answers to earlier questions | No |
| `data/amu_corpus/files/` | AMU corpus documents (indexed); the document viewer reads originals from here (`CORPUS_FILES_DIR`) | No |
| `data/amu_corpus/manifest.csv`, `README.md` | AMU corpus manifest and description | Yes |
| `data/corpus/files/` | Original general corpus documents (not indexed) | No |
| `data/corpus/manifest.csv` | Original corpus manifest | Yes |

To start from an empty index, stop the backend and delete the store:

```bash
rm -rf backend/data/chroma
```

Leave the caches in place unless you are deliberately re-testing extraction: deleting `backend/data/cache/vision/` means every figure is transcribed again, at full API cost. Deleting `backend/data/cache/ocr/` is cheap: every scanned page is recognised again at about a second each.

---

## 8.9 Troubleshooting

**`Cannot reach the backend` in the browser, or a CORS error on upload.** The frontend is not on the origin the backend allows. Check that it is on port 3000, or set `FRONTEND_ORIGIN` in `backend/.env` to the port actually in use.

**`Tesseract unavailable (PermissionError ...)`.** `TESSERACT_CMD` points at a directory rather than at the binary. Windows reports executing a directory as `WinError 5, Access is denied`, which reads like a permissions problem but is not. The value must name the executable, for example `vendor/tesseract/tesseract.exe`. A relative path is resolved against the repository root.

**Every figure comes back as `ocr` and none as `vision`.** The vision calls are failing. Check `GEMINI_API_KEYS` is set and that the log does not show repeated rate limits; the fallback is deliberate and silent by design, so the log is the only place it shows.

**Ingestion appears to hang.** It is most likely working. A figure sent to vision takes 15 to 30 seconds, the request returns only when the whole batch is finished, and nothing is logged per page. Splitting the corpus into smaller batches keeps each run short.

---

## 8.10 Running the Evaluation

The RAGAS harness lives in `eval/` and needs its own extra, installed from `backend/`:

```bash
pip install -e ".[eval]"
```

The judge is a Groq-hosted model rather than Gemini, so that answers are not scored by the model family that wrote them. Set `GROQ_EVAL_API_KEYS` (comma-separated) and `GROQ_EVAL_MODEL` in `backend/.env`.

Run from the repository root. The harness sends each question in `data/eval/reference_set.json` (66 AMU questions; `--reference data/eval/reference_set_general.json` selects the original corpus's 37) through the live pipeline with the answer cache bypassed, saves the raw results, then scores one question at a time:

```bash
python eval/run_eval.py --audit                        # report on the reference set and exit
python eval/run_eval.py --run-name baseline --limit 5  # first 5 questions
python eval/run_eval.py --run-name baseline --resume   # continue a run that stopped partway
python eval/run_eval.py --from-raw baseline            # score saved raw results without re-running the pipeline
```

Results are written to `eval/results/` (git-ignored) as `<run-name>.raw.json` and `<run-name>.scored.json`. Each question is labelled by where its answer came from (corpus, web, mixed, or none).

A run can change pipeline settings without touching `backend/.env`:

```bash
python eval/run_eval.py --run-name dense-only --set FUSION_DENSE_WEIGHT=1.0   # one override, repeatable
python eval/run_eval.py --run-name naive --preset naive                       # the naive baseline
```

The `naive` preset is dense-only retrieval with no expansion, reranking, or decomposition, read from a separate fixed-size-chunk index. Build that index once, from `backend/`:

```bash
python scripts/ingest_naive.py --dry-run     # count chunks, embed nothing
python scripts/ingest_naive.py               # build data/chroma_naive
```

### From the browser

The evaluation page at http://localhost:3000/evaluation shows every run in `eval/results/`: the four metric averages, where answers came from, scores by question category, and each question with its answer beside the reference answer. Each run is labelled with the question set it used (AMU or general corpus), and "Compare with" offers only runs from the same set, since question ids mean different questions in each. It shows the difference per metric over the questions both runs answered from the corpus.

The same page can start a run. It takes a run name, either the first N questions or the whole set, and one of three configurations (full pipeline, naive baseline, or a chosen fusion weight), then shows progress and the tail of the log while the harness runs. The backend starts `eval/run_eval.py` as a child process, one run at a time, through `POST /api/eval/runs`. A run that was stopped can be resumed under the same name.

### Comparing runs from a terminal

Compare two scored runs, using only the questions both answered from the corpus:

```bash
python eval/compare_runs.py baseline naive
```

---

## 8.11 Fine-Tuned Query Model (Optional)

Six small query stages (greeting, guardrail, history, expansion, decomposition, web query rewrite) can be served by the fine-tuned Qwen3-1.7B instead of Gemini (D-55). It runs on a llama.cpp server on AWS EC2 that is started only when needed; when it is stopped, or any call fails, the stage falls back to Gemini, so the system works without it.

From `backend/`, with AWS credentials configured:

```bash
python scripts/llm_server.py create    # first time: instance, model download, API key into .env
python scripts/llm_server.py start     # writes QWEN_BASE_URL into backend/.env
python scripts/llm_server.py status
python scripts/llm_server.py stop      # stop when done; compute is not billed while stopped
```

Then list the stages to route in `backend/.env` and restart the backend:

```bash
QWEN_STAGES=query_greeting,query_guardrail,query_history,query_expansion,query_decomposition,query_web_rewrite
```

An empty `QWEN_STAGES` keeps every stage on Gemini. Expect about 9 s per typical question on the model against about 3 s on Gemini. Setup details and measured speeds are in [finetune/07-serving.md](../finetune/07-serving.md).
