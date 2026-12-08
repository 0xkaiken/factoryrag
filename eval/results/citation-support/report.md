# FabrikaRAG evaluation

- Timestamp (UTC): 2026-12-08T21:33:06.432000+00:00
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
| Claim Citation Support | 0.692 | 0.625 | 0.690 |
| Supported Fact Recall | 0.375 | 0.465 | 0.521 |
| Retrieval MEAN (ms) | 17.25 | 157.61 | 184.21 |
| Retrieval P50 (ms) | 17.35 | 153.87 | 176.83 |
| Retrieval P95 (ms) | 27.35 | 186.13 | 216.88 |
| Generation MEAN (ms) | 4643.60 | 4367.33 | 3417.05 |
| Generation P50 (ms) | 4139.47 | 4268.62 | 3399.63 |
| Generation P95 (ms) | 8804.59 | 5817.00 | 8045.49 |
| Total MEAN (ms) | 3935.66 | 3979.42 | 3174.54 |
| Total P50 (ms) | 3942.98 | 4182.46 | 2877.03 |
| Total P95 (ms) | 7678.88 | 5936.65 | 7460.65 |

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
| Claim Citation Support | 0.812 | 0.688 | 0.875 |
| Supported Fact Recall | 0.812 | 0.688 | 0.812 |
| Retrieval MEAN (ms) | 17.86 | 155.09 | 205.72 |
| Retrieval P50 (ms) | 15.55 | 150.40 | 183.27 |
| Retrieval P95 (ms) | 29.63 | 173.51 | 314.33 |
| Generation MEAN (ms) | 5113.79 | 4091.82 | 3293.97 |
| Generation P50 (ms) | 4738.17 | 4170.73 | 3489.75 |
| Generation P95 (ms) | 8521.57 | 5258.47 | 4976.30 |
| Total MEAN (ms) | 5132.11 | 4247.38 | 3500.16 |
| Total P50 (ms) | 4765.29 | 4332.34 | 3763.96 |
| Total P95 (ms) | 8535.24 | 5415.00 | 5158.24 |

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
| Claim Citation Support | 0.500 | 0.667 | 0.571 |
| Supported Fact Recall | 0.250 | 0.396 | 0.396 |
| Retrieval MEAN (ms) | 20.07 | 155.19 | 183.62 |
| Retrieval P50 (ms) | 19.53 | 156.40 | 181.74 |
| Retrieval P95 (ms) | 24.68 | 166.76 | 202.03 |
| Generation MEAN (ms) | 4335.24 | 4938.73 | 4997.15 |
| Generation P50 (ms) | 4003.51 | 4451.65 | 4789.21 |
| Generation P95 (ms) | 5569.74 | 8393.56 | 9677.06 |
| Total MEAN (ms) | 4355.49 | 5094.13 | 5180.99 |
| Total P50 (ms) | 4025.18 | 4614.92 | 4968.46 |
| Total P95 (ms) | 5589.74 | 8549.96 | 9853.58 |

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
| Claim Citation Support | 0.500 | 0.500 | 0.583 |
| Supported Fact Recall | 0.062 | 0.312 | 0.354 |
| Retrieval MEAN (ms) | 16.99 | 171.63 | 182.21 |
| Retrieval P50 (ms) | 17.79 | 166.45 | 180.22 |
| Retrieval P95 (ms) | 20.03 | 200.54 | 213.08 |
| Generation MEAN (ms) | 5036.22 | 4377.77 | 1811.45 |
| Generation P50 (ms) | 4243.91 | 4268.62 | 1472.15 |
| Generation P95 (ms) | 9652.43 | 5772.40 | 3410.21 |
| Total MEAN (ms) | 4423.81 | 4549.60 | 1993.85 |
| Total P50 (ms) | 3819.20 | 4433.65 | 1652.54 |
| Total P95 (ms) | 9343.24 | 5973.15 | 3591.77 |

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
| Retrieval MEAN (ms) | 14.06 | 148.50 | 165.29 |
| Retrieval P50 (ms) | 12.77 | 148.93 | 168.37 |
| Retrieval P95 (ms) | 24.48 | 169.73 | 187.44 |
| Generation MEAN (ms) | 3632.88 | 3754.64 | 3714.22 |
| Generation P50 (ms) | 3437.55 | 3786.29 | 3785.99 |
| Generation P95 (ms) | 4645.26 | 4641.74 | 4611.14 |
| Total MEAN (ms) | 1831.22 | 2026.58 | 2023.15 |
| Total P50 (ms) | 1457.82 | 1550.03 | 1464.03 |
| Total P95 (ms) | 4471.42 | 4742.19 | 4660.32 |
