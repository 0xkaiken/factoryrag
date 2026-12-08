# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T22:19:45.553207+00:00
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
| Abstention Accuracy | 0.938 | 1.000 | 0.938 |
| Unanswerable Refusal Rate | 0.875 | 1.000 | 1.000 |
| False Refusal Rate | 0.000 | 0.000 | 0.125 |
| Citation Accuracy | 1.000 | 1.000 | 0.875 |
| Answer Fact Recall | 1.000 | 1.000 | 0.875 |
| Citation Verified Rate | 1.000 | 1.000 | 0.875 |
| Retrieval MEAN (ms) | 11.64 | 158.69 | 172.10 |
| Retrieval P50 (ms) | 11.29 | 155.51 | 160.15 |
| Retrieval P95 (ms) | 18.46 | 184.13 | 213.05 |
| Generation MEAN (ms) | 3261.55 | 3268.11 | 2486.72 |
| Generation P50 (ms) | 3509.51 | 3425.31 | 2621.97 |
| Generation P95 (ms) | 3945.58 | 3994.06 | 3761.09 |
| Total MEAN (ms) | 2050.97 | 2201.78 | 1726.81 |
| Total P50 (ms) | 2910.35 | 2801.70 | 1803.46 |
| Total P95 (ms) | 3884.55 | 4114.96 | 3842.01 |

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
| Retrieval MEAN (ms) | 13.29 | 163.20 | 172.56 |
| Retrieval P50 (ms) | 12.56 | 169.08 | 166.51 |
| Retrieval P95 (ms) | 18.80 | 181.63 | 200.55 |
| Generation MEAN (ms) | 3179.56 | 3094.73 | 2226.59 |
| Generation P50 (ms) | 3500.87 | 3138.21 | 2153.76 |
| Generation P95 (ms) | 3972.02 | 3902.42 | 3529.88 |
| Total MEAN (ms) | 3194.11 | 3258.55 | 2399.73 |
| Total P50 (ms) | 3511.06 | 3317.84 | 2328.11 |
| Total P95 (ms) | 3987.93 | 4052.25 | 3683.54 |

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
| Abstention Accuracy | 0.875 | 1.000 | 1.000 |
| Unanswerable Refusal Rate | 0.875 | 1.000 | 1.000 |
| False Refusal Rate | — | — | — |
| Citation Accuracy | — | — | — |
| Answer Fact Recall | — | — | — |
| Citation Verified Rate | — | — | — |
| Retrieval MEAN (ms) | 9.98 | 154.18 | 171.64 |
| Retrieval P50 (ms) | 10.92 | 149.90 | 158.03 |
| Retrieval P95 (ms) | 13.20 | 183.15 | 228.00 |
| Generation MEAN (ms) | 3589.54 | 3961.63 | 3527.27 |
| Generation P50 (ms) | 3589.54 | 3961.63 | 3527.27 |
| Generation P95 (ms) | 3678.30 | 3964.48 | 3836.51 |
| Total MEAN (ms) | 907.84 | 1145.01 | 1053.88 |
| Total P50 (ms) | 12.26 | 166.51 | 187.90 |
| Total P95 (ms) | 3628.39 | 4099.78 | 3773.79 |
