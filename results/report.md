# Evaluation Report

| Metric | bm25 (script grade) | bm25 (after review) | hybrid (script grade) | hybrid (after review) |
| --- | --- | --- | --- | --- |
| Overall accuracy | 17/25 (68.0%) | 17/25 (68.0%) | 18/25 (72.0%) | 18/25 (72.0%) |
| Easy accuracy | 9/10 (90.0%) | 9/10 (90.0%) | 9/10 (90.0%) | 9/10 (90.0%) |
| Hard accuracy | 4/10 (40.0%) | 3/10 (30.0%) | 5/10 (50.0%) | 4/10 (40.0%) |
| Unanswerable accuracy | 4/5 (80.0%) | 5/5 (100.0%) | 4/5 (80.0%) | 5/5 (100.0%) |
| Average seconds | 13.61 s | 13.61 s | 14.42 s | 14.42 s |
| Peak RSS memory | 3748.88 MB | 3748.88 MB | 3339.18 MB | 3339.18 MB |
| Made-up answers (of 25) | 5/25 (20.0%) | 4/25 (16.0%) | 5/25 (20.0%) | 4/25 (16.0%) |
| Retrieval hit rate (of 20) | 16/20 (80.0%) | 16/20 (80.0%) | 16/20 (80.0%) | 16/20 (80.0%) |

## Memory Check (Questions 1-5 after `ollama stop`)

| Retriever | Run | Peak RSS (MB) | Total seconds |
| --- | --- | --- | --- |
| bm25 | 1 | 3187.91 | 62.12 s |
| bm25 | 2 | 3210.41 | 68.94 s |
| hybrid | 1 | 3498.52 | 67.16 s |
| hybrid | 2 | 3490.12 | 72.75 s |
