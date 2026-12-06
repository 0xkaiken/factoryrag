# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-06T22:38:54.675678+00:00
- Questions: 32 • top-k chunks: 5
- Embedding model: bge-m3
- Chat model: qwen2.5:3b (enabled)

Document ranks count chunks. Location and chunk fact recall require the expected document and page (PDF) or section (DOCX/Markdown). Retrieval and answer metrics exclude unanswerable questions. Citation accuracy averages each answerable question’s fraction of mapped citations at the expected location; no citations count as zero. Fact recall matches normalized text and accepts curated aliases for answers; it does not verify entailment. A dash means no applicable questions or samples.

Generation latency includes only calls that reached the model.

## Overall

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

## Exact Code Standard

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 8 | 8 | 8 |
| Hit@1 | 1.000 | 1.000 | 1.000 |
| Hit@3 | 1.000 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 | 1.000 |
| MRR | 1.000 | 1.000 | 1.000 |
| Location Hit@3 | 1.000 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 1.000 | 1.000 | 1.000 |
| Abstention Accuracy | 1.000 | 1.000 | 1.000 |
| Unanswerable Refusal Rate | — | — | — |
| False Refusal Rate | 0.000 | 0.000 | 0.000 |
| Citation Accuracy | 1.000 | 0.875 | 0.875 |
| Answer Fact Recall | 1.000 | 1.000 | 0.938 |
| Citation Verified Rate | 1.000 | 1.000 | 1.000 |
| Retrieval MEAN (ms) | 15.64 | 177.54 | 190.36 |
| Retrieval P50 (ms) | 14.44 | 177.78 | 188.69 |
| Retrieval P95 (ms) | 19.82 | 188.80 | 209.18 |
| Generation MEAN (ms) | 5214.70 | 5035.45 | 3531.17 |
| Generation P50 (ms) | 4434.09 | 5201.06 | 3694.01 |
| Generation P95 (ms) | 8260.46 | 6419.77 | 5135.54 |
| Total MEAN (ms) | 5230.86 | 5213.45 | 3721.99 |
| Total P50 (ms) | 4448.84 | 5385.80 | 3870.43 |
| Total P95 (ms) | 8277.10 | 6605.03 | 5341.40 |

## Semantic Paraphrase

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 8 | 8 | 8 |
| Hit@1 | 1.000 | 1.000 | 1.000 |
| Hit@3 | 1.000 | 1.000 | 1.000 |
| Hit@5 | 1.000 | 1.000 | 1.000 |
| MRR | 1.000 | 1.000 | 1.000 |
| Location Hit@3 | 0.875 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 0.875 | 1.000 | 1.000 |
| Abstention Accuracy | 0.750 | 1.000 | 1.000 |
| Unanswerable Refusal Rate | — | — | — |
| False Refusal Rate | 0.250 | 0.000 | 0.000 |
| Citation Accuracy | 0.500 | 0.750 | 0.688 |
| Answer Fact Recall | 0.625 | 0.646 | 0.708 |
| Citation Verified Rate | 0.625 | 0.875 | 0.875 |
| Retrieval MEAN (ms) | 19.74 | 181.44 | 192.53 |
| Retrieval P50 (ms) | 19.54 | 181.60 | 192.93 |
| Retrieval P95 (ms) | 22.03 | 192.27 | 221.82 |
| Generation MEAN (ms) | 5071.47 | 6045.70 | 5531.01 |
| Generation P50 (ms) | 4642.87 | 5433.38 | 5204.51 |
| Generation P95 (ms) | 6492.66 | 10200.88 | 10550.20 |
| Total MEAN (ms) | 5091.41 | 6227.36 | 5723.79 |
| Total P50 (ms) | 4662.10 | 5613.94 | 5409.77 |
| Total P95 (ms) | 6514.83 | 10387.08 | 10720.64 |

## Cross Lingual

| Metric | keyword | vector | hybrid |
| --- | ---: | ---: | ---: |
| Questions | 8 | 8 | 8 |
| Hit@1 | 0.125 | 1.000 | 1.000 |
| Hit@3 | 0.250 | 1.000 | 1.000 |
| Hit@5 | 0.250 | 1.000 | 1.000 |
| MRR | 0.167 | 1.000 | 1.000 |
| Location Hit@3 | 0.250 | 1.000 | 1.000 |
| Chunk Fact Recall@3 | 0.250 | 1.000 | 1.000 |
| Abstention Accuracy | 0.375 | 0.875 | 0.875 |
| Unanswerable Refusal Rate | — | — | — |
| False Refusal Rate | 0.625 | 0.125 | 0.125 |
| Citation Accuracy | 0.250 | 0.750 | 0.750 |
| Answer Fact Recall | 0.125 | 0.604 | 0.646 |
| Citation Verified Rate | 0.375 | 0.750 | 0.750 |
| Retrieval MEAN (ms) | 19.24 | 184.11 | 205.01 |
| Retrieval P50 (ms) | 19.61 | 191.40 | 202.13 |
| Retrieval P95 (ms) | 25.37 | 198.17 | 228.19 |
| Generation MEAN (ms) | 5193.50 | 5354.09 | 2069.82 |
| Generation P50 (ms) | 5501.17 | 5153.13 | 1672.92 |
| Generation P95 (ms) | 6155.59 | 6759.17 | 3966.04 |
| Total MEAN (ms) | 4563.68 | 5538.40 | 2275.02 |
| Total P50 (ms) | 4884.56 | 5336.95 | 1865.19 |
| Total P95 (ms) | 6178.78 | 6951.22 | 4176.90 |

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
| Abstention Accuracy | 0.875 | 0.875 | 0.875 |
| Unanswerable Refusal Rate | 0.875 | 0.875 | 0.875 |
| False Refusal Rate | — | — | — |
| Citation Accuracy | — | — | — |
| Answer Fact Recall | — | — | — |
| Citation Verified Rate | — | — | — |
| Retrieval MEAN (ms) | 11.83 | 186.64 | 177.64 |
| Retrieval P50 (ms) | 11.92 | 170.29 | 166.59 |
| Retrieval P95 (ms) | 15.31 | 307.29 | 235.72 |
| Generation MEAN (ms) | 4212.63 | 5914.54 | 4113.10 |
| Generation P50 (ms) | 3750.51 | 5568.91 | 4257.61 |
| Generation P95 (ms) | 5506.78 | 8756.94 | 5157.29 |
| Total MEAN (ms) | 2118.95 | 3144.68 | 2234.96 |
| Total P50 (ms) | 1786.83 | 1769.64 | 1545.29 |
| Total P95 (ms) | 5124.08 | 8190.69 | 5204.34 |

