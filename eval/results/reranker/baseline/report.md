# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T22:47:42.272326+00:00
- Split: hard (`dataset-hard.json`)
- Questions: 16 • top-k chunks: 5
- Embedding model: bge-m3
- Chat model: qwen2.5:3b (disabled)

Document ranks count chunks. Location and chunk fact recall require the expected document and page (PDF) or section (DOCX/Markdown). Retrieval and answer metrics exclude unanswerable questions. Citation accuracy averages each answerable question’s fraction of mapped citations at the expected location; no citations count as zero. Fact recall matches normalized text and accepts curated aliases for answers; it does not verify entailment. A dash means no applicable questions or samples.

Refusal rates here measure the pre-generation gate only.

## Overall

| Metric | vector | hybrid |
| --- | ---: | ---: |
| Questions | 16 | 16 |
| Hit@1 | 0.500 | 0.500 |
| Hit@3 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 |
| MRR | 0.736 | 0.708 |
| Location Hit@3 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 1.000 | 1.000 |
| Abstention Accuracy | 0.750 | 0.750 |
| Unanswerable Refusal Rate | 0.000 | 0.000 |
| False Refusal Rate | 0.000 | 0.000 |
| Retrieval MEAN (ms) | 252.86 | 209.28 |
| Retrieval P50 (ms) | 204.41 | 186.37 |
| Retrieval P95 (ms) | 415.57 | 345.58 |

## Exact Code Standard

| Metric | vector | hybrid |
| --- | ---: | ---: |
| Questions | 4 | 4 |
| Hit@1 | 1.000 | 1.000 |
| Hit@3 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 |
| MRR | 1.000 | 1.000 |
| Location Hit@3 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 1.000 | 1.000 |
| Abstention Accuracy | 1.000 | 1.000 |
| Unanswerable Refusal Rate | — | — |
| False Refusal Rate | 0.000 | 0.000 |
| Retrieval MEAN (ms) | 274.61 | 183.34 |
| Retrieval P50 (ms) | 284.73 | 182.65 |
| Retrieval P95 (ms) | 348.95 | 198.61 |

## Semantic Paraphrase

| Metric | vector | hybrid |
| --- | ---: | ---: |
| Questions | 4 | 4 |
| Hit@1 | 0.500 | 0.500 |
| Hit@3 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 |
| MRR | 0.708 | 0.708 |
| Location Hit@3 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 1.000 | 1.000 |
| Abstention Accuracy | 1.000 | 1.000 |
| Unanswerable Refusal Rate | — | — |
| False Refusal Rate | 0.000 | 0.000 |
| Retrieval MEAN (ms) | 208.31 | 232.35 |
| Retrieval P50 (ms) | 154.83 | 218.05 |
| Retrieval P95 (ms) | 349.45 | 327.17 |

## Cross Lingual

| Metric | vector | hybrid |
| --- | ---: | ---: |
| Questions | 4 | 4 |
| Hit@1 | 0.000 | 0.000 |
| Hit@3 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 |
| MRR | 0.500 | 0.417 |
| Location Hit@3 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 1.000 | 1.000 |
| Abstention Accuracy | 1.000 | 1.000 |
| Unanswerable Refusal Rate | — | — |
| False Refusal Rate | 0.000 | 0.000 |
| Retrieval MEAN (ms) | 315.82 | 251.13 |
| Retrieval P50 (ms) | 284.20 | 236.69 |
| Retrieval P95 (ms) | 490.49 | 336.47 |

## Unanswerable

| Metric | vector | hybrid |
| --- | ---: | ---: |
| Questions | 4 | 4 |
| Hit@1 | — | — |
| Hit@3 | — | — |
| Hit@5 | — | — |
| MRR | — | — |
| Location Hit@3 | — | — |
| Chunk Fact Recall@3 | — | — |
| Abstention Accuracy | 0.000 | 0.000 |
| Unanswerable Refusal Rate | 0.000 | 0.000 |
| False Refusal Rate | — | — |
| Retrieval MEAN (ms) | 212.71 | 170.29 |
| Retrieval P50 (ms) | 202.64 | 167.45 |
| Retrieval P95 (ms) | 264.23 | 182.70 |
