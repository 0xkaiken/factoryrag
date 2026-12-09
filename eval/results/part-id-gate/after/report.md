# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T22:29:52.423203+00:00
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
| Abstention Accuracy | 1.000 | 1.000 | 1.000 |
| Unanswerable Refusal Rate | 1.000 | 1.000 | 1.000 |
| False Refusal Rate | 0.000 | 0.000 | 0.000 |
| Citation Accuracy | 1.000 | 1.000 | 1.000 |
| Answer Fact Recall | 1.000 | 1.000 | 1.000 |
| Citation Verified Rate | 1.000 | 1.000 | 1.000 |
| Retrieval MEAN (ms) | 14.18 | 172.17 | 175.04 |
| Retrieval P50 (ms) | 10.39 | 171.03 | 171.18 |
| Retrieval P95 (ms) | 31.73 | 212.18 | 206.87 |
| Generation MEAN (ms) | 10864.27 | 3895.77 | 2849.72 |
| Generation P50 (ms) | 6654.60 | 4215.36 | 3130.03 |
| Generation P95 (ms) | 31201.39 | 4957.18 | 5053.57 |
| Total MEAN (ms) | 6805.03 | 2607.76 | 1956.84 |
| Total P50 (ms) | 4142.44 | 3109.12 | 1035.82 |
| Total P95 (ms) | 20717.27 | 5013.39 | 5038.53 |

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
| Abstention Accuracy | 1.000 | 1.000 | 1.000 |
| Unanswerable Refusal Rate | — | — | — |
| False Refusal Rate | 0.000 | 0.000 | 0.000 |
| Citation Accuracy | 1.000 | 1.000 | 1.000 |
| Answer Fact Recall | 1.000 | 1.000 | 1.000 |
| Citation Verified Rate | 1.000 | 1.000 | 1.000 |
| Retrieval MEAN (ms) | 20.06 | 177.20 | 169.51 |
| Retrieval P50 (ms) | 12.85 | 174.20 | 165.47 |
| Retrieval P95 (ms) | 50.76 | 233.64 | 197.44 |
| Generation MEAN (ms) | 12472.88 | 3758.02 | 2350.02 |
| Generation P50 (ms) | 8025.19 | 3823.48 | 1699.36 |
| Generation P95 (ms) | 34706.96 | 4999.06 | 4543.90 |
| Total MEAN (ms) | 12493.72 | 3936.06 | 2520.33 |
| Total P50 (ms) | 8036.94 | 3980.37 | 1871.37 |
| Total P95 (ms) | 34758.63 | 5179.29 | 4711.54 |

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
| Abstention Accuracy | 1.000 | 1.000 | 1.000 |
| Unanswerable Refusal Rate | 1.000 | 1.000 | 1.000 |
| False Refusal Rate | — | — | — |
| Citation Accuracy | — | — | — |
| Answer Fact Recall | — | — | — |
| Citation Verified Rate | — | — | — |
| Retrieval MEAN (ms) | 8.31 | 167.14 | 180.58 |
| Retrieval P50 (ms) | 7.60 | 165.92 | 175.82 |
| Retrieval P95 (ms) | 10.70 | 192.94 | 208.58 |
| Generation MEAN (ms) | 4429.84 | 4446.75 | 4848.48 |
| Generation P50 (ms) | 4429.84 | 4446.75 | 4848.48 |
| Generation P95 (ms) | 4916.06 | 4529.63 | 5274.91 |
| Total MEAN (ms) | 1116.34 | 1279.46 | 1393.35 |
| Total P50 (ms) | 9.88 | 183.09 | 202.21 |
| Total P95 (ms) | 4599.82 | 4622.69 | 5159.04 |
