# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T21:27:35.765045+00:00
- Split: hard (`dataset-hard.json`)
- Questions: 16 • top-k chunks: 5
- Embedding model: bge-m3
- Chat model: qwen2.5:3b (enabled)

Document ranks count chunks. Location and chunk fact recall require the expected document and page (PDF) or section (DOCX/Markdown). Retrieval and answer metrics exclude unanswerable questions. Citation accuracy averages each answerable question’s fraction of mapped citations at the expected location; no citations count as zero. Fact recall matches normalized text and accepts curated aliases for answers; it does not verify entailment. A dash means no applicable questions or samples.

Generation latency includes only calls that reached the model.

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
| Abstention Accuracy | 0.875 | 0.875 |
| Unanswerable Refusal Rate | 0.500 | 0.500 |
| False Refusal Rate | 0.000 | 0.000 |
| Citation Accuracy | 0.792 | 0.875 |
| Answer Fact Recall | 0.750 | 0.833 |
| Citation Verified Rate | 1.000 | 1.000 |
| Retrieval MEAN (ms) | 174.93 | 178.15 |
| Retrieval P50 (ms) | 169.46 | 176.34 |
| Retrieval P95 (ms) | 218.23 | 206.42 |
| Generation MEAN (ms) | 3890.64 | 2466.66 |
| Generation P50 (ms) | 3021.44 | 2374.79 |
| Generation P95 (ms) | 8572.80 | 4120.38 |
| Total MEAN (ms) | 4065.92 | 2645.15 |
| Total P50 (ms) | 3197.12 | 2551.14 |
| Total P95 (ms) | 8820.16 | 4312.42 |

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
| Citation Accuracy | 0.750 | 1.000 |
| Answer Fact Recall | 0.750 | 0.750 |
| Citation Verified Rate | 1.000 | 1.000 |
| Retrieval MEAN (ms) | 190.68 | 168.67 |
| Retrieval P50 (ms) | 175.45 | 169.33 |
| Retrieval P95 (ms) | 253.61 | 194.23 |
| Generation MEAN (ms) | 5809.53 | 1810.25 |
| Generation P50 (ms) | 5375.60 | 1838.56 |
| Generation P95 (ms) | 9768.98 | 2024.19 |
| Total MEAN (ms) | 6000.65 | 1979.34 |
| Total P50 (ms) | 5581.93 | 2006.96 |
| Total P95 (ms) | 9975.91 | 2207.83 |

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
| Citation Accuracy | 1.000 | 1.000 |
| Answer Fact Recall | 1.000 | 1.000 |
| Citation Verified Rate | 1.000 | 1.000 |
| Retrieval MEAN (ms) | 160.34 | 170.66 |
| Retrieval P50 (ms) | 157.54 | 164.55 |
| Retrieval P95 (ms) | 178.29 | 200.61 |
| Generation MEAN (ms) | 3855.45 | 3166.49 |
| Generation P50 (ms) | 3189.66 | 3080.58 |
| Generation P95 (ms) | 6106.85 | 5589.81 |
| Total MEAN (ms) | 4016.03 | 3337.36 |
| Total P50 (ms) | 3347.46 | 3266.27 |
| Total P95 (ms) | 6282.09 | 5745.74 |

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
| Citation Accuracy | 0.625 | 0.625 |
| Answer Fact Recall | 0.500 | 0.750 |
| Citation Verified Rate | 1.000 | 1.000 |
| Retrieval MEAN (ms) | 175.06 | 198.58 |
| Retrieval P50 (ms) | 174.84 | 201.46 |
| Retrieval P95 (ms) | 199.92 | 205.73 |
| Generation MEAN (ms) | 2845.19 | 2330.43 |
| Generation P50 (ms) | 2848.16 | 2415.00 |
| Generation P95 (ms) | 2966.65 | 2760.54 |
| Total MEAN (ms) | 3020.65 | 2529.44 |
| Total P50 (ms) | 3033.83 | 2608.06 |
| Total P95 (ms) | 3147.02 | 2966.30 |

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
| Abstention Accuracy | 0.500 | 0.500 |
| Unanswerable Refusal Rate | 0.500 | 0.500 |
| False Refusal Rate | — | — |
| Citation Accuracy | — | — |
| Answer Fact Recall | — | — |
| Citation Verified Rate | — | — |
| Retrieval MEAN (ms) | 173.66 | 174.69 |
| Retrieval P50 (ms) | 171.89 | 167.18 |
| Retrieval P95 (ms) | 191.73 | 193.27 |
| Generation MEAN (ms) | 3052.40 | 2559.47 |
| Generation P50 (ms) | 3169.57 | 2619.94 |
| Generation P95 (ms) | 3193.11 | 2883.52 |
| Total MEAN (ms) | 3226.36 | 2734.47 |
| Total P50 (ms) | 3346.62 | 2802.55 |
| Total P95 (ms) | 3362.25 | 3055.87 |
