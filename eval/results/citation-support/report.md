# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T21:48:29.595662+00:00
- Questions: 32 • top-k chunks: 5
- Embedding model: bge-m3
- Chat model: qwen2.5:3b (enabled)

Document ranks count chunks. Location and chunk fact recall require the expected document and page (PDF) or section (DOCX/Markdown). Retrieval and answer metrics exclude unanswerable questions. Citation accuracy averages each answerable question’s fraction of mapped citations at the expected location; no citations count as zero. Fact recall matches normalized text and accepts curated aliases for answers; it does not verify entailment. A dash means no applicable questions or samples.

Claim citation support is the fraction of mentioned gold facts with a local citation to a gold-location chunk that contains the fact. It averages over questions with at least one matched fact. Supported fact recall counts all gold facts, including omissions. Both are lexical checks, not entailment judgments, and do not score claims outside the annotated facts.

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
| Answer Fact Recall | 0.542 | 0.750 | 0.764 |
| Citation Verified Rate | 0.667 | 0.875 | 0.875 |
| Claim Citation Support | 0.885 | 0.850 | 0.810 |
| Supported Fact Recall | 0.479 | 0.625 | 0.618 |
| Retrieval MEAN (ms) | 15.11 | 846.69 | 181.98 |
| Retrieval P50 (ms) | 15.28 | 148.46 | 179.53 |
| Retrieval P95 (ms) | 21.75 | 193.32 | 223.31 |
| Generation MEAN (ms) | 5576.43 | 4295.06 | 3346.46 |
| Generation P50 (ms) | 3904.53 | 4117.58 | 3208.95 |
| Generation P95 (ms) | 5370.10 | 5453.59 | 7860.35 |
| Total MEAN (ms) | 4720.58 | 4605.28 | 3110.53 |
| Total P50 (ms) | 3701.41 | 4092.54 | 2801.14 |
| Total P95 (ms) | 5312.01 | 7397.90 | 7317.36 |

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
| Claim Citation Support | 1.000 | 0.875 | 0.875 |
| Supported Fact Recall | 1.000 | 0.875 | 0.812 |
| Retrieval MEAN (ms) | 14.29 | 2924.78 | 176.24 |
| Retrieval P50 (ms) | 14.11 | 157.80 | 172.66 |
| Retrieval P95 (ms) | 16.80 | 14551.98 | 207.24 |
| Generation MEAN (ms) | 9146.50 | 4126.70 | 3202.17 |
| Generation P50 (ms) | 3867.39 | 4158.67 | 3496.34 |
| Generation P95 (ms) | 31772.28 | 5438.49 | 4727.88 |
| Total MEAN (ms) | 9161.28 | 7051.93 | 3378.86 |
| Total P50 (ms) | 3881.99 | 4303.14 | 3684.48 |
| Total P95 (ms) | 31786.55 | 19974.09 | 4915.18 |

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
| Answer Fact Recall | 0.500 | 0.646 | 0.708 |
| Citation Verified Rate | 0.625 | 0.875 | 0.875 |
| Claim Citation Support | 0.750 | 0.833 | 0.714 |
| Supported Fact Recall | 0.375 | 0.521 | 0.521 |
| Retrieval MEAN (ms) | 18.89 | 153.05 | 195.42 |
| Retrieval P50 (ms) | 19.09 | 146.61 | 196.40 |
| Retrieval P95 (ms) | 21.95 | 180.06 | 222.97 |
| Generation MEAN (ms) | 4235.57 | 4800.35 | 4860.39 |
| Generation P50 (ms) | 3899.61 | 4294.60 | 4708.66 |
| Generation P95 (ms) | 5354.40 | 8050.61 | 9195.46 |
| Total MEAN (ms) | 4254.65 | 4953.64 | 5056.04 |
| Total P50 (ms) | 3915.53 | 4470.51 | 4915.03 |
| Total P95 (ms) | 5375.38 | 8193.45 | 9367.60 |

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
| Claim Citation Support | 0.500 | 0.833 | 0.833 |
| Supported Fact Recall | 0.062 | 0.479 | 0.521 |
| Retrieval MEAN (ms) | 17.55 | 160.94 | 180.52 |
| Retrieval P50 (ms) | 18.01 | 155.16 | 177.62 |
| Retrieval P95 (ms) | 21.13 | 184.67 | 208.99 |
| Generation MEAN (ms) | 4143.10 | 4271.40 | 1808.22 |
| Generation P50 (ms) | 4474.12 | 4225.04 | 1594.20 |
| Generation P95 (ms) | 5011.00 | 5332.08 | 3287.17 |
| Total MEAN (ms) | 3642.89 | 4432.52 | 1988.92 |
| Total P50 (ms) | 3926.76 | 4384.67 | 1786.81 |
| Total P95 (ms) | 5026.27 | 5497.72 | 3466.10 |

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
| Claim Citation Support | — | — | — |
| Supported Fact Recall | — | — | — |
| Retrieval MEAN (ms) | 9.70 | 148.00 | 175.76 |
| Retrieval P50 (ms) | 10.06 | 144.13 | 170.66 |
| Retrieval P95 (ms) | 11.14 | 166.80 | 227.07 |
| Generation MEAN (ms) | 3626.31 | 3668.53 | 3683.66 |
| Generation P50 (ms) | 3470.18 | 3594.59 | 3864.71 |
| Generation P95 (ms) | 4482.66 | 4593.27 | 4637.16 |
| Total MEAN (ms) | 1823.50 | 1983.04 | 2018.30 |
| Total P50 (ms) | 1501.46 | 1558.52 | 1369.77 |
| Total P95 (ms) | 4356.94 | 4640.93 | 4738.98 |
