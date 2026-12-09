# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T22:47:49.742860+00:00
- Split: hard (`dataset-hard.json`)
- Questions: 16 • top-k chunks: 5
- Embedding model: bge-m3
- Hybrid reranker: BAAI/bge-reranker-v2-m3 (953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e, CPU); up to 12 candidates
- Chat model: qwen2.5:3b (disabled)

Document ranks count chunks. Location and chunk fact recall require the expected document and page (PDF) or section (DOCX/Markdown). Retrieval and answer metrics exclude unanswerable questions. Citation accuracy averages each answerable question’s fraction of mapped citations at the expected location; no citations count as zero. Fact recall matches normalized text and accepts curated aliases for answers; it does not verify entailment. A dash means no applicable questions or samples.

Refusal rates here measure the pre-generation gate only.

## Overall

| Metric | hybrid |
| --- | ---: |
| Questions | 16 |
| Hit@1 | 0.583 |
| Hit@3 | 1.000 |
| Hit@5 | 1.000 |
| MRR | 0.792 |
| Location Hit@3 | 1.000 |
| Chunk Fact Recall@3 | 1.000 |
| Abstention Accuracy | 0.750 |
| Unanswerable Refusal Rate | 0.000 |
| False Refusal Rate | 0.000 |
| Retrieval MEAN (ms) | 1731.28 |
| Retrieval P50 (ms) | 1690.21 |
| Retrieval P95 (ms) | 2025.10 |

## Exact Code Standard

| Metric | hybrid |
| --- | ---: |
| Questions | 4 |
| Hit@1 | 1.000 |
| Hit@3 | 1.000 |
| Hit@5 | 1.000 |
| MRR | 1.000 |
| Location Hit@3 | 1.000 |
| Chunk Fact Recall@3 | 1.000 |
| Abstention Accuracy | 1.000 |
| Unanswerable Refusal Rate | — |
| False Refusal Rate | 0.000 |
| Retrieval MEAN (ms) | 1929.52 |
| Retrieval P50 (ms) | 1986.25 |
| Retrieval P95 (ms) | 2089.51 |

## Semantic Paraphrase

| Metric | hybrid |
| --- | ---: |
| Questions | 4 |
| Hit@1 | 0.750 |
| Hit@3 | 1.000 |
| Hit@5 | 1.000 |
| MRR | 0.875 |
| Location Hit@3 | 1.000 |
| Chunk Fact Recall@3 | 1.000 |
| Abstention Accuracy | 1.000 |
| Unanswerable Refusal Rate | — |
| False Refusal Rate | 0.000 |
| Retrieval MEAN (ms) | 1682.34 |
| Retrieval P50 (ms) | 1674.76 |
| Retrieval P95 (ms) | 1742.57 |

## Cross Lingual

| Metric | hybrid |
| --- | ---: |
| Questions | 4 |
| Hit@1 | 0.000 |
| Hit@3 | 1.000 |
| Hit@5 | 1.000 |
| MRR | 0.500 |
| Location Hit@3 | 1.000 |
| Chunk Fact Recall@3 | 1.000 |
| Abstention Accuracy | 1.000 |
| Unanswerable Refusal Rate | — |
| False Refusal Rate | 0.000 |
| Retrieval MEAN (ms) | 1627.84 |
| Retrieval P50 (ms) | 1624.54 |
| Retrieval P95 (ms) | 1691.72 |

## Unanswerable

| Metric | hybrid |
| --- | ---: |
| Questions | 4 |
| Hit@1 | — |
| Hit@3 | — |
| Hit@5 | — |
| MRR | — |
| Location Hit@3 | — |
| Chunk Fact Recall@3 | — |
| Abstention Accuracy | 0.000 |
| Unanswerable Refusal Rate | 0.000 |
| False Refusal Rate | — |
| Retrieval MEAN (ms) | 1685.40 |
| Retrieval P50 (ms) | 1702.63 |
| Retrieval P95 (ms) | 1849.63 |
