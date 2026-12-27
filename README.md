# Campus QA

Offline question-answering assistant over a single public PDF using local retrieval (`BM25` and `BM25 + nomic-embed-text` hybrid) and a local `qwen3.5:2b` model via Ollama, paired with an honest evaluation and a private-university scoring pipeline ([UNIVERSITIES.md](UNIVERSITIES.md)).

## Document

- **Title:** AICTE 2021 Model Curriculum for UG Degree Course in Computer Science and Engineering (Artificial Intelligence and Data Science (AI&DS)) (`157` pages, `410` chunks in `data/chunks.jsonl`).
- **Source PDF URL:** `https://www.aicte.gov.in/sites/default/files/CS%20(AIDS).pdf`

## Setup and Run

Requires [Ollama](https://ollama.com/download) (`https://ollama.com/download`) and Python `3.10` to `3.13` (tested on Windows with Python `3.10`).

pypdf is pinned to 7.0.0 because the committed chunks were built with it; 7.4.2 gives 409 chunks instead of 410.

### Windows (PowerShell)
```powershell
git clone https://github.com/dsjc101/campus-qa
cd campus-qa
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ollama pull qwen3.5:2b
ollama pull nomic-embed-text
```

### Mac / Linux
```bash
git clone https://github.com/dsjc101/campus-qa
cd campus-qa
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen3.5:2b
ollama pull nomic-embed-text
```

### Commands
```text
python ingest.py
python retrieve.py "total credits of the programme"
python answer.py "What is the total number of credits of the programme?"
streamlit run app.py
```
`app.py` uses BM25 only. `evaluate.py` refuses to run if `results/run_<retriever>.csv` or `results/meta_<retriever>.json` already exists, so it will not overwrite the committed results (`grade.py`, `measure_memory.py`, `report.py`, and `make_sheet.py` regenerate grades, memory checks, report, and evaluation sheet). Part C scripts also use `requirements-data.txt`.

## Evaluation Results

Copied from [results/report.md](results/report.md) (per-question script vs reviewed rows are in [results/evaluation_sheet.csv](results/evaluation_sheet.csv)):

### Evaluation Report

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

### Memory Check (Questions 1-5 after `ollama stop`)

| Retriever | Run | Peak RSS (MB) | Total seconds |
| --- | --- | --- | --- |
| bm25 | 1 | 3187.91 | 62.12 s |
| bm25 | 2 | 3210.41 | 68.94 s |
| hybrid | 1 | 3498.52 | 67.16 s |
| hybrid | 2 | 3490.12 | 72.75 s |

## Key Findings and Limits

- Antigravity drafted the 25 questions in `data/questions.csv`; they were committed (`questions frozen`) before any evaluation.
- A script (`grade.py`) graded all outputs; an AI review corrected 6 rows via `data/grade_overrides.csv` (`Q11` false pass `BC/B+` vs `BC/B`, `Q18` refusal `"does not specify"`, `Q23` unanswerable refusal `"does not mention"`) and checked all gold answers.
- Hybrid answered one more question right out of 25 (`18/25` vs `17/25`), too small a difference to call an improvement.
- Hit rate strictly on `gold_page` is `16/20` (`80.0%`) for both retrievers; counting any page containing the answer gives `17/20` (`bm25`) and `18/20` (`hybrid`) because `Q1`'s answer appears on pages `5` and `7` (`hybrid` retrieved `7`), and `Q5`'s answer appears on pages `33` and `36` (`bm25` and `hybrid` retrieved `36`).
- Source document internal errors exist in the PDF itself: Program Core credits say `55` in the page `17` header vs `54` in the Total Credits row on page `18`; Semester VI weekly hours state `TOTAL 21` on page `27` while the five course rows add up to `19` (`3+5+5+3+3`).
- Full-eval peak RSS in `meta_bm25.json` (`3748.88 MB`) exceeded `meta_hybrid.json` (`3339.18 MB`) (cause not investigated); controlled 5-question checks after `ollama stop` measure `3187.91-3210.41 MB` for `bm25` and `3490.12-3498.52 MB` for hybrid.

## Top Three Failures

Full traces and fixes are in [FAILURES.md](FAILURES.md):
1. **Q15 (Program Core credits `55` vs `54`):** Multi-page table split across pages `17-18` caused both runs to read `Total Credits 22` from the prior table on p17 and invent explanations.
2. **Q11 (`61-70` grade `BC/B`):** Both runs retrieved page `21`, answered `BC/B+` from adjacent flattened rows, and fooled the whole-word keyword regex (`BC;B`) until AI review corrected them to `0,1`.
3. **Q14 (Semester VI weekly hours & credits):** Whitespace flattening on page `27` merged numeric columns (`21 15 0 4 17`), causing `bm25` to answer `15` hours and `hybrid` to answer `9` hours / `9` credits.

## University Scoring

Part C collected, source-checked (`204/204` `VERIFIED`), and scored `43` private and private deemed universities from the NIRF `2025` University Top 100 in [UNIVERSITIES.md](UNIVERSITIES.md) and [data/universities_scored.csv](data/universities_scored.csv).

## AI Tools Used

- **Antigravity:** Agentic coding, question drafting, source collection scripts, and AI grading review.
- **Claude:** Prompt review and verification workflows.
- **Ollama models:** `qwen3.5:2b` for answer generation and `nomic-embed-text` for local embeddings.
