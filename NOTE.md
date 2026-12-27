# Project Note

## Tools Used
- Runtime stack: Python `3.10–3.13` (verified on `3.10.4`), Ollama (`qwen3.5:2b`, `nomic-embed-text`), `pypdf==7.0.0`, `rank-bm25==0.2.2`, `numpy==2.2.6`, `psutil==7.2.2`, `pandas==2.2.3`, `streamlit==1.65.0`, `requests==2.34.2`, `beautifulsoup4==4.15.0`.

## What This Run Measured
- Ingested `157` pages (`410` chunks) from one public AICTE AI&DS curriculum PDF on CPU-only execution.
- Evaluated `25` frozen questions: after applying `6` override rows in `data/grade_overrides.csv`, `bm25` scored `17/25` (`68.0%`) and `hybrid` scored `18/25` (`72.0%`), with `4/25` (`16.0%`) made-up answers each and `5/5` unanswerable refusals.
- Clean `5`-question memory runs after `ollama stop` measured `3187.91 MB` and `3210.41 MB` peak RSS for `bm25`, and `3498.52 MB` and `3490.12 MB` for `hybrid`.
- Collected and verified `43` private and private deemed universities from the NIRF `2025` Top 100 (`204/204` live URL checks passed; these confirm cited pages and quotes, not that no AI partner exists) in [UNIVERSITIES.md](UNIVERSITIES.md).

## Week One Plan
1. Deploy this offline PDF Q&A pipeline over a partner university's actual academic regulations PDF (fee rules, attendance cutoffs, progression, grading, and degree requirements).
2. Add table-aware extraction (`pypdf` layout/line preservation and section-boundary chunking) to address the `Q15`, `Q11`, and `Q14` failure mode, then re-test against these same `25` questions (`data/questions.csv`) to verify improvement before changing prompts or models.
3. Add Hindi and spoken-question input and output using Planto's on-device Vani voice stack while keeping inference local and offline.
