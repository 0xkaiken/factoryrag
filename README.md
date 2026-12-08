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

**32 Turkish/English questions, top-k 5 chunks**, measured on CPU with `bge-m3` embeddings and `qwen2.5:3b` generation. See the [dataset](eval/dataset.json), [full report](eval/results/report.md), and [per-question JSON](eval/results/latest.json).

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

## Quickstart

### Docker Compose

```sh
docker compose up -d --build
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec backend fabrikarag ingest --force
```

Open [the web UI](http://localhost:5173) or [FastAPI docs](http://localhost:8000/docs). The Compose frontend serves the app through Nginx; the backend initializes the schema on startup.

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

### CLI

```sh
fabrikarag ask "EPX-420 hangi sıcaklık aralığında kullanılabilir?" --mode hybrid
fabrikarag compare "What tensile strength is listed for the reinforced polyamide?"
fabrikarag eval --output-dir eval/local-results/retrieval
fabrikarag eval --with-llm --output-dir eval/local-results/with-llm
```

The output directories above keep new runs separate from the checked-in benchmark. Run `fabrikarag eval --with-llm` without an output override to replace the report shown in the Benchmark tab.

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
