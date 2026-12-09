# FabrikaRAG

[🇹🇷 Türkçe](README.tr.md)

**A local-first technical document assistant for manufacturing and quality engineers.** Ask in Turkish or English about material limits, inspection procedures, or work instructions. FabrikaRAG searches both languages, returns page or section citations, and abstains when it cannot find enough evidence. Document parsing, indexing, embedding, and generation run locally; no hosted model API is required.

Product and standard identifiers such as `EPX-420` and `ISO 2859-1` need exact matching. A paraphrased question—or one written in a different language from its source—needs semantic retrieval. The UI exposes both methods and lets you compare them with Hybrid RRF on the same query.

![FabrikaRAG live demo: cited answer, abstention, retrieval comparison, documents, and benchmark](docs/assets/demo.gif)

## Screenshots

| Ask Assistant | Compare Modes | Benchmark |
| --- | --- | --- |
| [![Cited answer and expanded evidence](docs/assets/ask-citations.png)](docs/assets/ask-citations.png) | [![Keyword, Vector, and Hybrid ranked results](docs/assets/compare-modes.png)](docs/assets/compare-modes.png) | [![Benchmark KPIs, category bars, and question results](docs/assets/benchmark-dashboard.png)](docs/assets/benchmark-dashboard.png) |

## Architecture

```mermaid
flowchart TD
    A["PDF / DOCX / Markdown"] --> B["Structure-aware chunker + contextual prefix"]
    B --> C["PostgreSQL · pgvector HNSW · GIN FTS · pg_trgm"]
    C --> D["Hybrid RRF + cross-lingual noise gating"]
    D --> E["Before generation: identifier and evidence gate"]
    E --> F["Ollama · grounded generation"]
    F --> G["After generation: insufficient-evidence and citation checks"]
    E -->|Insufficient evidence| H["FastAPI"]
    G --> H
    G --> J["CLI"]
    E -->|Insufficient evidence| J
    H --> I["React UI"]
```

The ingester preserves page and section boundaries and prefixes chunks with document metadata. PostgreSQL provides full-text, trigram, and cosine search. Hybrid RRF keeps exact identifier matches, ignores fuzzy-only keyword hits, and uses other full-text hits to break close semantic ties. Before generation, the gate checks retrieval evidence and explicit identifiers; afterward it recognizes the model’s insufficient-evidence marker and checks that citation numbers map to retrieved excerpts. A mapped citation is **not** proof that the excerpt supports the claim.

## Benchmark

This historical baseline for the **smoke split** has 32 Turkish/English questions and uses the eight original documents. The results below were measured on CPU at top-k 5 with `bge-m3` embeddings and `qwen2.5:3b` generation. See the [dataset](eval/dataset.json), [full report](eval/results/report.md), and [per-question JSON](eval/results/latest.json).

### Overall

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 32 | 32 | 32 |
| Hit@1 | 0.708 | 1.000 | 1.000 |
| Hit@3 | 0.750 | 1.000 | 1.000 |
| Hit@5 | 0.750 | 1.000 | 1.000 |
| MRR | 0.722 | 1.000 | 1.000 |
| Location Hit@3 | 0.708 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 0.708 | 1.000 | 1.000 |
| Abstention Accuracy | 0.750 | 0.938 | 0.938 |
| Unanswerable Refusal Rate | 0.875 | 0.875 | 0.875 |
| False Refusal Rate | 0.292 | 0.042 | 0.042 |
| Citation Accuracy | 0.583 | 0.792 | 0.771 |
| Answer Fact Recall | 0.583 | 0.750 | 0.764 |
| Citation Verified Rate | 0.667 | 0.875 | 0.875 |
| Retrieval MEAN (ms) | 16.61 | 182.43 | 191.38 |
| Retrieval P50 (ms) | 16.86 | 180.15 | 189.82 |
| Retrieval P95 (ms) | 22.78 | 197.46 | 229.22 |
| Generation MEAN (ms) | 5018.31 | 5540.72 | 3768.16 |
| Generation P50 (ms) | 4555.00 | 5300.16 | 3693.35 |
| Generation P95 (ms) | 7569.51 | 8423.29 | 9013.90 |
| Total MEAN (ms) | 4251.23 | 5030.97 | 3488.94 |
| Total P50 (ms) | 4274.26 | 5249.20 | 3397.00 |
| Total P95 (ms) | 7235.65 | 8095.07 | 8402.32 |

### Claim-level citation support

Location accuracy can give full credit to a citation on the right page even when its excerpt does not contain the fact. The evaluator checks the hand-labelled facts in the [dataset](eval/dataset.json) against the answer and its citations. Each matched fact needs a marker attached to its own clause and a cited chunk at the expected location containing the annotated fact. The scorer reads the full chunk, not the shortened citation preview.

- **Claim citation support:** the share of mentioned gold facts with supporting citations, averaged over questions that mention at least one gold fact.
- **Supported fact recall:** the share of all gold facts both mentioned and supported, averaged over all answerable questions. Omissions and false refusals count against it.

The per-question JSON records each fact as `supported`, `unsupported`, or `not_found`, with the local marker indices and the subset that supported it. This is a lexical check with curated Turkish/English answer aliases, not an entailment judge or a check of claims outside the annotated facts.
The scorer uses a sentence and clause splitting heuristic to attach markers to claims.

A separate CPU run on the original 32 questions and eight documents used the same models and top-k 5. See the [report](eval/results/citation-support/report.md) and [per-question JSON](eval/results/citation-support/latest.json).

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Location-based citation accuracy | 0.583 | 0.792 | 0.771 |
| Claim citation support | 0.885 | 0.850 | 0.810 |
| Supported fact recall | 0.479 | 0.625 | 0.618 |

Keyword had the highest support rate among facts it mentioned but the lowest supported fact recall. Run `fabrikarag eval --with-llm --output-dir eval/local-results/citation-support` to reproduce the measurement without replacing the dashboard report.

### By category

| Category | Mode | Hit@1 | Hit@3 | Location Hit@3 | Citation accuracy | Abstention accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Exact code/standard | keyword | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Exact code/standard | vector | 1.000 | 1.000 | 1.000 | 0.875 | 1.000 |
| Exact code/standard | hybrid | 1.000 | 1.000 | 1.000 | 0.875 | 1.000 |
| Semantic paraphrase | keyword | 1.000 | 1.000 | 0.875 | 0.500 | 0.750 |
| Semantic paraphrase | vector | 1.000 | 1.000 | 1.000 | 0.750 | 1.000 |
| Semantic paraphrase | hybrid | 1.000 | 1.000 | 1.000 | 0.688 | 1.000 |
| Cross-lingual | keyword | 0.125 | 0.250 | 0.250 | 0.250 | 0.375 |
| Cross-lingual | vector | 1.000 | 1.000 | 1.000 | 0.750 | 0.875 |
| Cross-lingual | hybrid | 1.000 | 1.000 | 1.000 | 0.750 | 0.875 |
| Unanswerable | keyword | — | — | — | — | 0.875 |
| Unanswerable | vector | — | — | — | — | 0.875 |
| Unanswerable | hybrid | — | — | — | — | 0.875 |

- **Fusion can hurt:** cross-lingual keyword Hit@1 was `0.125`. Shared surface terms can rank irrelevant passages above translated evidence; trigram similarity does not translate text. Gating noisy keyword contributions raised overall Hybrid Hit@1 from the prior baseline of `0.792` to `1.000`. Vector also reached `1.000`; on this corpus, gating recovered that result rather than beating it.
- **Retrieval is not grounding:** Hybrid Location Hit@3 was `1.000`, but citation accuracy was `0.771`. A candidate can be present while the model cites the wrong page or omits a fact. Use the source document to confirm critical manufacturing specifications.
- **Abstention is imperfect:** all modes scored `0.875` unanswerable refusal rate. Each missed a refusal because the model did not emit the required marker. Generation latency covers only model calls; total latency also includes requests refused before generation. This small synthetic benchmark is a regression check, not a production-quality guarantee.

### Hard split

The [hard split](eval/dataset-hard.json) has 16 new questions, balanced across Turkish, English, and the same four categories. Four [synthetic documents](data/documents/hard) cover paired test conditions for two shared product codes. The distractor can match the identifier, units, or question language while giving the wrong value. All four unanswerable questions name indexed products but request settings or limits the corpus does not give.

Baseline: 12 indexed documents, top-k 5, CPU, `bge-m3` embeddings, and `qwen2.5:3b` generation. See the [full report](eval/results/hard/report.md) and [per-question JSON](eval/results/hard/latest.json).

| Metric | vector | hybrid |
| --- | ---: | ---: |
| Hit@1 | 0.500 | 0.500 |
| MRR | 0.736 | 0.708 |
| Location Hit@3 | 1.000 | 1.000 |
| Citation accuracy | 0.792 | 0.875 |
| Answer fact recall | 0.750 | 0.833 |
| Unanswerable refusal rate | 0.500 | 0.500 |

Both modes found the correct section in the top three for all 12 answerable questions, but both refused only two of the four unanswerable questions. Hybrid improved citation accuracy and answer fact recall on this run without improving the top-ranked document. The sample is too small to generalize that advantage.

From a fresh local index, index the original documents first and then add the hard fixtures:

```sh
fabrikarag ingest
fabrikarag ingest --path data/documents/hard
fabrikarag eval --split hard --mode vector --mode hybrid --with-llm
```

For Compose, prefix each command with `docker compose exec backend`. The default hard output is `eval/results/hard/`; rerun with `--output-dir eval/local-results/hard` to leave any checked-in results untouched. Split selection changes the questions, not the indexed documents. To reproduce the original smoke setup, run it against the original eight documents only.

### Optional multilingual reranking

Hybrid search can rerank the first 12 RRF candidates with the multilingual [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) cross-encoder on CPU. The model scores each question–passage pair, including the passage's indexed context. Ties retain RRF order, and results beyond the candidate pool remain in RRF order. The returned scores still describe the original retrieval; reranking changes order, not the evidence thresholds. Keyword and vector modes are unchanged.

In a local Python environment, install `pip install -e '.[rerank]'` and set `HYBRID_RERANK=true` in `.env` or the process environment. Optionally set `HYBRID_RERANK_CANDIDATES` (1–50; default 12). The first enabled hybrid query downloads approximately 2.3 GB of model weights and loads them once per process. Leave the flag unset for the default install, including the standard Compose image.

On the hard split (16 questions, 12 indexed documents, top-k 5, `bge-m3` embeddings, CPU, no generation), the [baseline](eval/results/reranker/baseline/report.md) and [reranked](eval/results/reranker/reranked/report.md) runs warmed both models before measuring:

| Metric | Vector | RRF | RRF + rerank |
| --- | ---: | ---: | ---: |
| Hit@1 | 0.500 | 0.500 | 0.583 |
| MRR | 0.736 | 0.708 | 0.792 |
| Location Hit@3 | 1.000 | 1.000 | 1.000 |
| Retrieval P95 | 416 ms | 346 ms | 2,025 ms |

Reranking put one more correct document first than RRF (7/12 vs. 6/12), without improving top-three location recall. It cost about 5.9× RRF's P95 on this run, so it remains off by default. This small split is a regression benchmark, not a production-quality estimate.

To compare both configurations after indexing the 12 hard-split documents (POSIX shell):

```sh
HYBRID_RERANK=false fabrikarag eval --split hard --mode vector --mode hybrid --output-dir eval/local-results/reranker/baseline
HYBRID_RERANK=true fabrikarag eval --split hard --mode hybrid --output-dir eval/local-results/reranker/reranked
```

The standalone reranked command includes model startup in its first measured query. On Windows, CPU PyTorch may require the current Microsoft Visual C++ Redistributable.

### Exact part-ID abstention

When a question names exact part IDs, each ID must appear in the text or section heading of a retrieved passage that meets the score threshold for the selected mode. The document title also counts if it explicitly names the document's only indexed part ID. A metadata match alone, a matching standard, or a high score on an unrelated passage is not enough. Standards-only questions keep their existing behavior. An exact ID match is necessary, but does not prove that the passage answers the question.

Part IDs and flammability ratings are distinguished by nearby words in queries and source text; ambiguous codes such as `V-2` can still be misclassified without clear context.

The [focused benchmark](eval/dataset-part-id-gate.json) uses the original eight documents and 16 questions (8 Turkish, 8 English; 8 answerable and 8 unanswerable). It includes near-match IDs, comparisons where only one requested ID exists, and known parts with unsupported properties. The [before](eval/results/part-id-gate/before/report.md) and [after](eval/results/part-id-gate/after/report.md) runs used the same corpus, top-k 5, `bge-m3` and `qwen2.5:3b` on CPU.

| Mode | Unanswerable refusal (before → after) | False refusal on answerable questions (before → after) |
| --- | ---: | ---: |
| Keyword | 62.5% → 100% | 0% → 0% |
| Vector | 62.5% → 100% | 0% → 0% |
| Hybrid | 50% → 100% | 12.5% → 0% |

Without generation, all three modes went from 1/8 to 6/8 unanswerable refusals, with 0/8 false refusals before and after. Hybrid's one baseline false refusal came from the model. The sample is a regression check, not an estimate of production accuracy.

Run it separately to preserve the historical dashboard results:

```sh
fabrikarag eval --with-llm --dataset eval/dataset-part-id-gate.json --output-dir eval/local-results/part-id-gate
```

## Quickstart

### Docker Compose

```sh
docker compose up -d --build
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec backend fabrikarag ingest --force
```

Open [the web UI](http://localhost:5173) or [FastAPI docs](http://localhost:8000/docs). The Compose frontend serves the app through Nginx; the backend initializes the schema on startup.

Uploaded source files live in the `backend_uploads` named volume, so rebuilding or recreating the backend keeps them available for reindexing. Regular `docker compose down` keeps the volume; `docker compose down -v` deletes it. When upgrading an older installation, copy any existing files out of the old container's `/app/data/uploads` before recreating it, then copy them into the same path in the new container.

With the stack running, the embedding model pulled, and the local Python dependencies installed, run `python scripts/check_upload_persistence.py`. It uploads a temporary document, recreates the backend, verifies the original bytes, and confirms the reindex endpoint processes the document before removing it. Run it only against a local development stack: it restarts the backend and reindexes the library.

### Local development

Use Python 3.11+, Node 22.12+, and Docker Compose. Run from the repository root. Do not run the Compose backend and frontend at the same time as the development servers; they use the same host ports.

```sh
docker compose up -d postgres ollama
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
python -m venv .venv
source .venv/bin/activate
cp .env.example .env
python -m pip install -e '.[dev]'
fabrikarag init-db
fabrikarag ingest --path data/documents --force
fabrikarag serve
```

On PowerShell, activate with `.venv\Scripts\Activate.ps1` and copy the configuration with `Copy-Item .env.example .env`. In a second terminal, start Vite:

```sh
cd frontend
npm ci
npm run dev
```

### Optional OCR for scanned PDFs

OCR is off by default. With `PDF_OCR=true`, ingestion uses local Tesseract (`tur+eng`) only on PDF pages with no extractable text. OCR chunks keep the original one-based PDF page numbers, even when blank pages are skipped. Pages with a text layer are not reprocessed, and OCR does not reconstruct headings or tables.

Each document has a budget of 8 OCR page attempts by default (including blank pages). Set `PDF_OCR_MAX_PAGES` to change it. Uploads that exceed the limit are rejected, and batch reindexing reports the affected filenames and continues without partially indexing them. Split larger scans or increase the limit.

- **Docker Compose:** Set `PDF_OCR=true` in `.env`, then run `docker compose up -d --build backend`. This also installs Tesseract and both language packs in the image.
- **Local Python:** Install Tesseract on your `PATH` with the Turkish (`tur`) and English (`eng`) language data, run `python -m pip install -e '.[ocr]'`, and set `PDF_OCR=true` in `.env`. On Debian/Ubuntu, the packages are `tesseract-ocr tesseract-ocr-tur tesseract-ocr-eng`.

Force reindexing of existing documents after enabling OCR (`fabrikarag ingest --force` for the corpus, or use the API reindex endpoint for uploads). To check real OCR with the scanned bilingual fixture, set `RUN_PDF_OCR_TEST=1` and run `python -m pytest tests/test_ingestion.py -k real_tesseract` in an environment with the OCR and dev extras installed. Normal tests do not require Tesseract.

### CLI

```sh
fabrikarag ask "EPX-420 hangi sıcaklık aralığında kullanılabilir?" --mode hybrid
fabrikarag compare "What tensile strength is listed for the reinforced polyamide?"
fabrikarag eval --output-dir eval/local-results/retrieval
fabrikarag eval --with-llm --output-dir eval/local-results/with-llm
```

The output directories above keep new runs separate from the checked-in benchmark. With no split specified, `fabrikarag eval --with-llm` runs the smoke split and replaces the report shown in the Benchmark tab. The dashboard expects all three modes; use a separate `--output-dir` when benchmarking only some modes on the smoke split.

## API

OpenAPI: [localhost:8000/docs](http://localhost:8000/docs).

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Database, pgvector, models and index counts |
| POST | `/api/query` | Ask with mode and filters; returns answer, sources and timing |
| POST | `/api/compare` | Compare ranked chunks across retrieval modes |
| GET | `/api/documents` | List indexed documents and metadata |
| POST | `/api/documents/upload` | Upload and index a PDF, DOCX or Markdown file |
| POST | `/api/documents/reindex` | Rebuild the corpus and upload index |
| DELETE | `/api/documents/{document_id}` | Remove a document from the index |
| GET | `/api/eval/latest` | Read the latest benchmark report |

## Repository layout

- `backend/app/` — FastAPI, CLI, ingestion, retrieval, and generation
- `frontend/` — bilingual React UI, Vite, and Nginx configuration
- `data/documents/` — synthetic manufacturing corpus; local uploads are ignored
- `eval/` — dataset, evaluator, and measured reports
- `scripts/` — corpus generator
- `tests/`, `frontend/tests/`, `.github/workflows/` — tests and CI
