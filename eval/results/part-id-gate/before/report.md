# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T22:16:56.753123+00:00
- Questions: 16 • top-k chunks: 5
- Embedding model: bge-m3
- Chat model: qwen2.5:3b (enabled)

Document ranks count chunks. Location and chunk fact recall require the expected document and page (PDF) or section (DOCX/Markdown). Retrieval and answer metrics exclude unanswerable questions. Citation accuracy averages each answerable question’s fraction of mapped citations at the expected location; no citations count as zero. Fact recall matches normalized text and accepts curated aliases for answers; it does not verify entailment. A dash means no applicable questions or samples.

Generation latency includes only calls that reached the model.

## Overall

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 16 | 16 | 16 |
| Hit@1 | 1.000 | 1.000 | 1.000 |
| Hit@3 | 1.000 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 | 1.000 |
| MRR | 1.000 | 1.000 | 1.000 |
| Location Hit@3 | 1.000 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 0.875 | 1.000 | 1.000 |
| Abstention Accuracy | 0.812 | 0.812 | 0.688 |
| Unanswerable Refusal Rate | 0.625 | 0.625 | 0.500 |
| False Refusal Rate | 0.000 | 0.000 | 0.125 |
| Citation Accuracy | 1.000 | 1.000 | 0.875 |
| Answer Fact Recall | 1.000 | 1.000 | 0.875 |
| Citation Verified Rate | 1.000 | 1.000 | 0.875 |
| Retrieval MEAN (ms) | 12.95 | 153.08 | 171.19 |
| Retrieval P50 (ms) | 11.92 | 146.49 | 165.19 |
| Retrieval P95 (ms) | 20.72 | 178.84 | 212.62 |
| Generation MEAN (ms) | 3599.39 | 3474.04 | 3451.63 |
| Generation P50 (ms) | 3682.73 | 3450.80 | 3342.73 |
| Generation P95 (ms) | 5716.19 | 4894.29 | 5209.30 |
| Total MEAN (ms) | 3388.57 | 3410.51 | 3407.58 |
| Total P50 (ms) | 3458.74 | 3604.30 | 3487.88 |
| Total P95 (ms) | 5710.89 | 5013.45 | 5349.92 |

## Exact Code Standard

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 8 | 8 | 8 |
| Hit@1 | 1.000 | 1.000 | 1.000 |
| Hit@3 | 1.000 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 | 1.000 |
| MRR | 1.000 | 1.000 | 1.000 |
| Location Hit@3 | 1.000 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 0.875 | 1.000 | 1.000 |
| Abstention Accuracy | 1.000 | 1.000 | 0.875 |
| Unanswerable Refusal Rate | — | — | — |
| False Refusal Rate | 0.000 | 0.000 | 0.125 |
| Citation Accuracy | 1.000 | 1.000 | 0.875 |
| Answer Fact Recall | 1.000 | 1.000 | 0.875 |
| Citation Verified Rate | 1.000 | 1.000 | 0.875 |
| Retrieval MEAN (ms) | 14.19 | 150.62 | 165.91 |
| Retrieval P50 (ms) | 12.73 | 145.28 | 163.72 |
| Retrieval P95 (ms) | 22.15 | 171.74 | 184.79 |
| Generation MEAN (ms) | 3717.17 | 3202.38 | 3022.43 |
| Generation P50 (ms) | 3530.10 | 3432.87 | 3094.68 |
| Generation P95 (ms) | 5852.83 | 4026.52 | 3724.71 |
| Total MEAN (ms) | 3733.22 | 3353.47 | 3188.78 |
| Total P50 (ms) | 3541.91 | 3604.30 | 3250.42 |
| Total P95 (ms) | 5868.17 | 4172.75 | 3890.83 |

## Semantic Paraphrase

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 0 | 0 | 0 |
| Hit@1 | — | — | — |
| Hit@3 | — | — | — |
| Hit@5 | — | — | — |
| MRR | — | — | — |
| Location Hit@3 | — | — | — |
| Chunk Fact Recall@3 | — | — | — |
| Abstention Accuracy | — | — | — |
| Unanswerable Refusal Rate | — | — | — |
| False Refusal Rate | — | — | — |
| Citation Accuracy | — | — | — |
| Answer Fact Recall | — | — | — |
| Citation Verified Rate | — | — | — |
| Retrieval MEAN (ms) | — | — | — |
| Retrieval P50 (ms) | — | — | — |
| Retrieval P95 (ms) | — | — | — |
| Generation MEAN (ms) | — | — | — |
| Generation P50 (ms) | — | — | — |
| Generation P95 (ms) | — | — | — |
| Total MEAN (ms) | — | — | — |
| Total P50 (ms) | — | — | — |
| Total P95 (ms) | — | — | — |

## Cross Lingual

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 0 | 0 | 0 |
| Hit@1 | — | — | — |
| Hit@3 | — | — | — |
| Hit@5 | — | — | — |
| MRR | — | — | — |
| Location Hit@3 | — | — | — |
| Chunk Fact Recall@3 | — | — | — |
| Abstention Accuracy | — | — | — |
| Unanswerable Refusal Rate | — | — | — |
| False Refusal Rate | — | — | — |
| Citation Accuracy | — | — | — |
| Answer Fact Recall | — | — | — |
| Citation Verified Rate | — | — | — |
| Retrieval MEAN (ms) | — | — | — |
| Retrieval P50 (ms) | — | — | — |
| Retrieval P95 (ms) | — | — | — |
| Generation MEAN (ms) | — | — | — |
| Generation P50 (ms) | — | — | — |
| Generation P95 (ms) | — | — | — |
| Total MEAN (ms) | — | — | — |
| Total P50 (ms) | — | — | — |
| Total P95 (ms) | — | — | — |

## Unanswerable

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 8 | 8 | 8 |
| Hit@1 | — | — | — |
| Hit@3 | — | — | — |
| Hit@5 | — | — | — |
| MRR | — | — | — |
| Location Hit@3 | — | — | — |
| Chunk Fact Recall@3 | — | — | — |
| Abstention Accuracy | 0.625 | 0.625 | 0.500 |
| Unanswerable Refusal Rate | 0.625 | 0.625 | 0.500 |
| False Refusal Rate | — | — | — |
| Citation Accuracy | — | — | — |
| Answer Fact Recall | — | — | — |
| Citation Verified Rate | — | — | — |
| Retrieval MEAN (ms) | 11.71 | 155.55 | 176.47 |
| Retrieval P50 (ms) | 11.47 | 150.49 | 167.70 |
| Retrieval P95 (ms) | 16.92 | 181.71 | 216.28 |
| Generation MEAN (ms) | 3464.80 | 3784.50 | 3942.16 |
| Generation P50 (ms) | 3682.73 | 3531.61 | 3840.73 |
| Generation P95 (ms) | 4159.66 | 5099.06 | 5364.77 |
| Total MEAN (ms) | 3043.91 | 3467.54 | 3626.38 |
| Total P50 (ms) | 3458.74 | 3547.68 | 3924.20 |
| Total P95 (ms) | 4139.18 | 5217.43 | 5511.26 |
