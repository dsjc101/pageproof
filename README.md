# PageProof

Offline PDF question-answering system with page-level citations, an automated 25-question evaluation harness, and an evidence-checked institutional scoring pipeline. Runs locally on Windows, macOS, and Linux with no cloud APIs.

## Aim and Assignment (Parts A to D)

PageProof answers questions from a long PDF locally on standard CPU hardware without sending documents or queries to external servers.

- **Part A (Offline Q&A App):** Extract per-page text with `pypdf`, split pages into word-aligned chunks ([ingest.py](ingest.py)), index with `BM25` ([retrieve.py](retrieve.py)), generate cited answers with local `qwen3.5:2b` via Ollama ([answer.py](answer.py)), and serve a single-box Streamlit interface ([app.py](app.py)).
- **Part B (Honest Evaluation):** Lock 25 questions across 21 pages before running models ([data/questions.csv](data/questions.csv)), measure `bm25` accuracy, latency, and peak RSS ([evaluate.py](evaluate.py)), grade deterministically ([grade.py](grade.py)), test one retrieval change (`hybrid` embeddings + RRF), apply reviewed overrides ([data/grade_overrides.csv](data/grade_overrides.csv)), isolate memory after `ollama stop` ([measure_memory.py](measure_memory.py)), and document failures ([FAILURES.md](FAILURES.md)).
- **Part C (University Scoring):** Collect private and private deemed institutions in the NIRF 2025 University Top 100 from `nirfindia.org` and UGC lists ([collect_universities.py](collect_universities.py)), live-check all URLs and quotes ([check_sources.py](check_sources.py)), score 43 valid rows on 5 weighted features, and run weight sensitivity checks ([score_universities.py](score_universities.py), [UNIVERSITIES.md](UNIVERSITIES.md)).
- **Part D (Verification & Packaging):** Cross-check all numbers, links, and repository files, pin dependencies for exact chunk reproducibility, capture real browser screenshots, and publish cleanly.

## What You Can Do With PageProof

Built workflows that work out of the box on any machine running Python `3.10–3.13` and Ollama:

- **Query any long PDF and verify every claim by page:** Drop any curriculum handbook, academic regulation PDF, SOP manual, policy handbook, or technical specification at `data/curriculum.pdf`, run `python ingest.py`, and ask questions in [app.py](app.py) or [answer.py](answer.py). Every answer returns a `[page N]` citation and four expandable source passages so you can verify numbers yourself instead of trusting ungrounded summaries (as shown below on `Q11`, where inspecting page 21 catches `BC/B+` vs `BC/B`).
- **Keep private documents strictly offline:** Parsing (`pypdf`), indexing (`BM25` and `nomic-embed-text`), and generation (`qwen3.5:2b`) run locally. Confidential regulations, internal manuals, and institutional files never leave the machine, and queries work without internet access or token fees.
- **Test a local RAG setup honestly before relying on it:** Use the Part B scripts ([check_questions.py](check_questions.py), [evaluate.py](evaluate.py), [grade.py](grade.py), [measure_memory.py](measure_memory.py), [report.py](report.py)) to measure exact accuracy, retrieval hit rate, made-up answer rate, out-of-scope refusals, latency, and combined Python + Ollama RAM (`3.19–3.75 GB` peak RSS on CPU) before swapping models or retrievers.
- **Rank university partners from verified public records:** Use Part C scripts ([collect_universities.py](collect_universities.py), [check_sources.py](check_sources.py), [score_universities.py](score_universities.py)) to shortlist institutions by graduation outcome gap, 4-year UG intake, teaching resources, and verified web evidence rather than unverified spreadsheets.

## Why On-Device

- **Data control:** Source PDFs and user queries stay on the host machine.
- **Offline availability:** Works in restricted campus labs, exam offices, or offline environments once models are pulled.
- **Zero API billing:** Runs via local Ollama with no external subscriptions or rate limits.
- **Cross-platform CPU footprint:** Runs on Windows, macOS, and Linux using `3187.91–3498.52 MB` peak RSS in clean 5-question runs without requiring a dedicated GPU.

## Pipeline Architecture

```mermaid
flowchart TD
    PDF["data/curriculum.pdf (157 pages)"] --> Ingest["ingest.py (pypdf 7.0.0, 900 chars, 150 overlap)"]
    Ingest --> Chunks["data/chunks.jsonl (410 chunks)"]
    Chunks --> BM25["BM25Okapi ([a-z0-9]+ tokens)"]
    Chunks --> Embed["nomic-embed-text -> data/embeddings.npy"]
    BM25 --> Search["retrieve.py (BM25 or RRF k=60 Hybrid, top 4)"]
    Embed --> Search
    Search --> Answer["answer.py (qwen3.5:2b via Ollama, temp=0, think=False)"]
    Answer --> UI["app.py (Streamlit on localhost:8501, BM25 only)"]
    Answer --> Eval["evaluate.py + grade.py + data/grade_overrides.csv"]
    Eval --> Report["report.py -> results/report.md & FAILURES.md"]

    NIRF["nirfindia.org + UGC lists + evidence URLs"] --> Collect["collect_universities.py -> data/universities_raw.csv"]
    Collect --> Check["check_sources.py (204/204 live URL checks)"]
    Collect --> Score["score_universities.py -> data/universities_scored.csv"]
```

## Screenshots

Real captures from running `app.py` (`BM25`) in the browser against `data/curriculum.pdf`:

1. **Home screen** — initial `"Campus Q&A"` prompt state:

   ![Home screen](docs/screenshots/home.png)

2. **Answer with cited page** — `"What is the total number of credits of the programme?"` returns `163. [page 15]` in `20.44 s` with `Cited page: 15`:

   ![Answer with cited page](docs/screenshots/answer_cited_page.png)

3. **Opened passage** — expanding `Passage 1 — page 15 (score 16.87)` shows the supporting source text from page 15:

   ![Opened passage](docs/screenshots/opened_passage.png)

4. **`NOT IN DOCUMENT` case** — `"Who won the 2023 Cricket World Cup?"` refuses using the passage text only (note the model still appended `[page 48]`):

   ![Out-of-scope refusal](docs/screenshots/not_in_document.png)

5. **Real wrong answer (`Q11`)** — `"In the marks-to-grade mapping table, what assigned grade corresponds to the 61-70 mark range?"` answers `BC/B+` instead of `BC/B` on page 21:

   ![Wrong answer on Q11](docs/screenshots/wrong_answer_q11.png)

*Terminal evaluation totals screenshot: NOT FOUND (commands ran in a headless shell without a GUI terminal window; raw totals appear in the Evaluation Results tables below).*

## Folder Structure

```text
./ (GitHub: dsjc101/pageproof)
├── .streamlit/config.toml        # Localhost server setting, disables Streamlit telemetry
├── AGENTS.md                     # Project scope, truth, and Python 3.10 style constraints
├── FAILURES.md                   # Analysis of Q15, Q11, and Q14 failure traces
├── NOTE.md                       # Concise runtime log and week-one engineering plan
├── README.md                     # PageProof project report (this file)
├── UNIVERSITIES.md               # Part C scoring rationale, worked example, and limits
├── answer.py                     # Ollama qwen3.5:2b prompt formatter, call, and [page N] parser
├── app.py                        # Streamlit single-question UI (calls answer.py with BM25)
├── check_questions.py            # Pre-eval validator for data/questions.csv keywords/pages
├── check_sources.py              # Live HTTP + quote verifier for Part C URLs
├── collect_universities.py       # Offline/HTTP extractor for NIRF + UGC university data
├── evaluate.py                   # 25-question evaluator + Ollama/Python RSS sampler
├── grade.py                      # Automated whole-word keyword and refusal grader
├── ingest.py                     # Per-page pypdf chunker -> data/chunks.jsonl
├── make_sheet.py                 # Joins run_*.csv and grade_overrides.csv -> evaluation_sheet.csv
├── measure_memory.py             # Runs Q1-Q5 twice per retriever after ollama stop
├── report.py                     # Builds results/report.md from runs, overrides, and memory check
├── retrieve.py                   # BM25 and Hybrid (nomic-embed-text + RRF) top-k retriever
├── score_universities.py         # Min-max scorer and +5/-5 weight sensitivity analyzer
├── requirements.txt              # Core Part A/B runtime dependencies (pypdf==7.0.0 pinned)
├── requirements-data.txt         # Part C dependencies (requests, beautifulsoup4)
├── data/
│   ├── curriculum.pdf            # AICTE 2021 Model Curriculum PDF (157 pages)
│   ├── chunks.jsonl              # 410 single-page chunks produced by ingest.py
│   ├── embeddings.npy            # Cached nomic-embed-text vectors for hybrid search
│   ├── grade_overrides.csv       # 6 grading review overrides (Q11, Q18, Q23 x 2 runs)
│   ├── questions.csv             # 25 frozen evaluation questions (10 easy, 10 hard, 5 unanswerable)
│   ├── universities_raw.csv      # 43 NIRF 2025 private/deemed rows with verified quotes
│   ├── universities_scored.csv   # Ranked scores and per-feature points for all 43 universities
│   └── sources/
│       ├── ai_evidence.json      # Curated headroom/intent ratings, quotes, URLs, search notes
│       └── ugc_private.json      # Saved UGC private-university registry response (gitignored HTML/PDFs local)
├── docs/screenshots/             # Real Streamlit browser screenshots
└── results/
    ├── evaluation_sheet.csv      # Combined 50-row sheet (script vs reviewed grades)
    ├── memory_check.json         # Clean 5-question peak RSS measurements after ollama stop
    ├── meta_bm25.json            # Full 25-question BM25 run RSS and runtime metadata
    ├── meta_hybrid.json          # Full 25-question Hybrid run RSS and runtime metadata
    ├── report.md                 # Summary tables written by report.py
    ├── run_bm25.csv              # Per-question BM25 answers, cited/retrieved pages, latency
    └── run_hybrid.csv            # Per-question Hybrid answers, cited/retrieved pages, latency
```

## Setup

Requires [Ollama](https://ollama.com/download) (`https://ollama.com/download`) and Python `3.10` to `3.13` (verified on Python `3.10.4`). Runs on any Windows, macOS, or Linux machine.

pypdf is pinned to 7.0.0 because the committed chunks were built with it; 7.4.2 gives 409 chunks instead of 410.

### Windows (PowerShell)

```powershell
git clone https://github.com/dsjc101/pageproof
cd pageproof
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull qwen3.5:2b
ollama pull nomic-embed-text
```

### macOS / Linux

```bash
git clone https://github.com/dsjc101/pageproof
cd pageproof
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ollama pull qwen3.5:2b
ollama pull nomic-embed-text
```

To rerun Part C collection/verification scripts (`collect_universities.py`, `check_sources.py`), also install `requirements-data.txt`:

```bash
pip install -r requirements-data.txt
```

## Usage

### Part A: Interactive Q&A (or swap `data/curriculum.pdf` for your own PDF)

```bash
python ingest.py
python retrieve.py "total credits of the programme"
python answer.py "What is the total number of credits of the programme?"
streamlit run app.py
```

[app.py](app.py) serves on `http://localhost:8501` and uses `BM25` only (`answer(question)` default `retriever="bm25"`).

### Part B: Evaluation and Reporting

```bash
python check_questions.py
python evaluate.py
python evaluate.py --retriever hybrid
python grade.py
python measure_memory.py
python report.py
python make_sheet.py
```

`evaluate.py` refuses to overwrite existing `results/run_<retriever>.csv` or `results/meta_<retriever>.json`, preserving committed baseline/hybrid outputs.

### Part C: University Scoring

```bash
python collect_universities.py
python check_sources.py
python score_universities.py
```

## Method

- **Source document:** AICTE 2021 Model Curriculum for UG Degree Course in Computer Science and Engineering (Artificial Intelligence and Data Science (AI&DS)), `157` pages (`https://www.aicte.gov.in/sites/default/files/CS%20(AIDS).pdf`).
- **Ingestion:** `ingest.py` reads per-page text with `pypdf==7.0.0`, collapses runs of whitespace (`" ".join(text.split())`), and creates single-page word-boundary chunks up to `900` characters with up to `150` characters of overlap (`410` chunks, `0` pages with fewer than `50` characters).
- **Retrieval:** `retrieve.py` compares `bm25` (`BM25Okapi` over `[a-z0-9]+` lowercase tokens, `k=4`) against `hybrid`, which embeds chunks with `"search_document: "` and queries with `"search_query: "` via Ollama `nomic-embed-text`, normalizes vectors, caches them in `data/embeddings.npy`, and fuses BM25 + cosine ranks using Reciprocal Rank Fusion (`1/(60+rank) + 1/(60+rank)`).
- **Generation:** `answer.py` prompts `qwen3.5:2b` (`think=False`, `temperature=0`, `seed=42`, `num_ctx=4096`) to answer in under `60` words from the four passages only, reply `NOT IN DOCUMENT` when unsupported, and end with `[page N]`. Citations in `cited_pages` are extracted strictly from the model text.
- **Evaluation and Grading:** `data/questions.csv` holds `25` questions (`10` easy, `10` hard, `5` unanswerable) spanning `21` distinct gold pages, committed before any evaluation (`bc6bda6`). `evaluate.py` runs `1` untimed warm-up and samples Python plus Ollama/llama RSS every `0.25 s`. `grade.py` strips `[page N]`, checks six refusal phrases, and checks whole-word regex matches for semicolon-separated keywords. Six rows were corrected via `data/grade_overrides.csv` in `report.py` and `make_sheet.py` without editing `results/run_*.csv`.

## Results

Copied from [results/report.md](results/report.md); per-question rows are in [results/evaluation_sheet.csv](results/evaluation_sheet.csv).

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

Strict retrieval hit rate on `gold_page` is `16/20` (`80.0%`) for both retrievers. Counting any page that actually contains the answer gives `17/20` (`bm25`) and `18/20` (`hybrid`) because Q1's answer appears on both pages `5` and `7` (`hybrid` retrieved `7`), and Q5's answer appears on both pages `33` and `36` (`bm25` and `hybrid` retrieved `36`).

## The BM25 vs Hybrid Change

Switching from `bm25` to `hybrid` (RRF over BM25 + `nomic-embed-text`) changed three hard questions after review:
- **Gained (`+2`):** `Q17` (`0 -> 1`, Evaluation Scheme vs `HS202` marks split) and `Q20` (`0 -> 1`, orientation buddy vs mentor counts).
- **Lost (`-1`):** `Q12` (`1 -> 0`, answered sessions `8-11` instead of `6-7` on page 150).

Net accuracy changed by `+1` question out of `25` (`17/25` to `18/25`), made-up answers stayed at `4/25`, strict hit rate stayed at `16/20`, and average latency increased from `13.61 s` to `14.42 s`. One question out of `25` is too small a difference to conclude hybrid is meaningfully better on this document.

## Three Worst Failures

Full traces are documented in [FAILURES.md](FAILURES.md):

1. **Q15 (Program Core credits `55` vs `54`):** The table spans pages `17` and `18`. On page `17`, `Total Credits 22` from the prior Engineering Science table appears just above the Program Core header (`55`). `bm25` retrieved `15;17;15;20` (missing page `18`), while `hybrid` retrieved `17;15;15;18` (page `18` ranked fourth). Both answers reported `22` instead of `54` and invented explanations (`[page 17]`, `correct=0, made_up=1`).
2. **Q11 (`61-70` grade `BC/B`):** Page `21` was retrieved first in both runs (`bm25` `21;72;21;70`, `hybrid` `21;21;72;103`), but flattened table text (`71-80 BB/B+ 61-70 BC/B 51-60 CC/C+`) caused `qwen3.5:2b` to write `BC/B+` in both runs (`[page 21]`). `grade.py` falsely passed both because `\bB\b` matched inside `BC/B+`; review overrides corrected both to `correct=0, made_up=1`.
3. **Q14 (Semester VI weekly hours & credits):** Page `27` was retrieved in both runs, but flattened columns (`TOTAL 21 15 0 4 17` for Sem VI and `TOTAL 9 9 0 0 16` for Sem VIII) caused `bm25` to answer `15` hours and `hybrid` to answer `9` hours / `9` credits (`[page 27]`, `correct=0, made_up=1`).

## University Scoring (Top 25 and Limits)

Part C evaluated private and private deemed institutions from the NIRF `2025` University Top 100 using five weighted features summing to `100`: `go_score` outcome gap (`25`, inverted min-max), `ug4_intake` (`25`, min-max), `ai_headroom` (`20`, `0/0.5/1`), `tlr_score` (`15`, min-max), and `ai_intent` (`15`, `0/0.5/1` for 2025-2026 announcements). Out of `100` NIRF rows, `57` non-private or government-funded/aided institutions were excluded via official UGC lists; excluded partner names `Sanskriti University` and `TransStadia University` did not appear in the Top 100 (`0` in-pool exclusions). All `43` valid institutions had complete fields (`0` `NOT FOUND` unscored rows), and [check_sources.py](check_sources.py) returned `VERIFIED: 204 | FAILED: 0 | UNREACHABLE: 0` across `118` unique URLs.

Full details and the Rank 1 worked calculation are in [UNIVERSITIES.md](UNIVERSITIES.md) and [data/universities_scored.csv](data/universities_scored.csv).

### Top 25 Scored Universities

| Rank | University | State | Type | NIRF | Gap (25) | UG4 (25) | Hdr (20) | TLR (15) | Int (15) | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Maharishi Markandeshwar | Haryana | private deemed | 85 | 25.00 | 2.77 | 20.00 | 8.52 | 7.50 | 63.79 |
| 2 | Datta Meghe Institute of Higher Education and Research | Maharashtra | private deemed | 49 | 19.35 | 1.25 | 20.00 | 10.36 | 7.50 | 58.47 |
| 3 | Manipal University Jaipur | Rajasthan | private | 58 | 17.26 | 6.88 | 10.00 | 8.25 | 15.00 | 57.39 |
| 4 | Saveetha Institute of Medical and Technical Sciences | Tamil Nadu | private deemed | 13 | 8.72 | 7.24 | 20.00 | 13.60 | 7.50 | 57.05 |
| 5 | Chettinad Academy of Research and Education | Tamil Nadu | private deemed | 61 | 19.08 | 0.05 | 20.00 | 13.01 | 0.00 | 52.13 |
| 6 | S.R.M. Institute of Science and Technology | Tamil Nadu | private deemed | 11 | 0.85 | 25.00 | 0.00 | 11.14 | 15.00 | 51.99 |
| 7 | NITTE | Karnataka | private deemed | 80 | 18.41 | 4.79 | 10.00 | 10.97 | 7.50 | 51.67 |
| 8 | Kalasalingam Academy of Research and Education | Tamil Nadu | private deemed | 28 | 7.78 | 5.11 | 20.00 | 11.19 | 7.50 | 51.58 |
| 9 | Gandhi Institute of Technology And Management (GITAM) | Andhra Pradesh | private deemed | 88 | 16.98 | 10.18 | 0.00 | 7.97 | 15.00 | 50.12 |
| 10 | Sri Balaji Vidyapeeth Mahatma Gandhi Medical College Campus | Pondicherry | private deemed | 67 | 19.18 | 0.39 | 10.00 | 12.69 | 7.50 | 49.77 |
| 11 | JSS Academy of Higher Education and Research | Karnataka | private deemed | 21 | 10.61 | 0.00 | 10.00 | 13.85 | 15.00 | 49.46 |
| 12 | Dr. D. Y. Patil Vidyapeeth | Maharashtra | private deemed | 41 | 15.72 | 0.45 | 20.00 | 12.88 | 0.00 | 49.06 |
| 13 | UPES | Uttarakhand | private | 45 | 20.16 | 5.38 | 0.00 | 8.04 | 15.00 | 48.58 |
| 14 | Sri Ramachandra Institute of Higher Education and Research | Tamil Nadu | private deemed | 60 | 18.46 | 1.66 | 0.00 | 12.02 | 15.00 | 47.15 |
| 15 | Shiv Nadar University | Uttar Pradesh | private deemed | 57 | 15.68 | 1.05 | 10.00 | 11.94 | 7.50 | 46.16 |
| 16 | Sharda University | Uttar Pradesh | private | 87 | 18.98 | 6.07 | 0.00 | 5.49 | 15.00 | 45.55 |
| 17 | Sathyabama Institute of Science and Technology | Tamil Nadu | private deemed | 53 | 12.88 | 6.46 | 10.00 | 7.35 | 7.50 | 44.19 |
| 18 | Siksha \`O\` Anusandhan | Odisha | private deemed | 15 | 5.51 | 7.84 | 10.00 | 13.31 | 7.50 | 44.17 |
| 19 | Vignan's Foundation for Science, Technology and Research | Andhra Pradesh | private deemed | 70 | 15.14 | 5.10 | 0.00 | 8.91 | 15.00 | 44.15 |
| 20 | SVKM\`s Narsee Monjee Institute of Management Studies | Maharashtra | private deemed | 52 | 16.18 | 0.86 | 0.00 | 12.08 | 15.00 | 44.13 |
| 21 | Manav Rachna International Institute of Research & Studies | Haryana | private deemed | 96 | 15.23 | 1.34 | 10.00 | 9.16 | 7.50 | 43.23 |
| 22 | Graphic Era University | Uttarakhand | private deemed | 48 | 18.21 | 2.77 | 0.00 | 7.00 | 15.00 | 42.98 |
| 23 | Symbiosis International | Maharashtra | private deemed | 24 | 9.31 | 5.98 | 0.00 | 12.49 | 15.00 | 42.77 |
| 24 | Koneru Lakshmaiah Education Foundation University (K L College of Engineering) | Andhra Pradesh | private deemed | 26 | 9.17 | 7.11 | 0.00 | 10.60 | 15.00 | 41.88 |
| 25 | Manipal Academy of Higher Education-Manipal | Karnataka | private deemed | 3 | 4.36 | 7.28 | 0.00 | 15.00 | 15.00 | 41.65 |

### Sensitivity (+5 / -5 Weights Rescaled to 100) and Limits

- **Top-5 stability (out of `10` weight perturbations):** Ranks `1-4` (`Maharishi Markandeshwar`, `Datta Meghe`, `Manipal University Jaipur`, `Saveetha Institute of Medical and Technical Sciences`) stay in the Top 5 in `10/10` runs; `#5 Chettinad Academy` (`52.13`) stays in `5/10` runs and swaps with `#6 S.R.M.` (`51.99`) whenever `gap -5`, `intake +5`, `headroom -5`, `tlr -5`, or `intent +5` is applied.
- **Limits:** Health-focused deemed universities (`Chettinad` intake `244`, `DMIHER` `800`) reflect MBBS/clinical mixes rather than engineering cohorts; NIRF `2025` reports `2023-24` sanctioned 4-year intake; `ai_headroom` and `ai_intent` (`0/0.5/1`) compress varied campus partnerships using public English web sources only (`204/204` live checks confirm cited pages and quotes, not the absence of unannounced deals).

## Problems Faced and How We Tackled Them

1. **`pypdf` `410` vs `409` chunks:** Initial chunking ran with global `pypdf==7.0.0`, producing `410` chunks, while `.venv` had `pypdf==7.4.2`, producing `409` chunks (`226` chunk text diffs from intra-word and hyphen whitespace). We pinned `pypdf==7.0.0` in [requirements.txt](requirements.txt) and verified a fresh clone reproduces `410` chunks with empty `git diff --stat`.
2. **Flattened tables (`Q11`, `Q14`, `Q15`):** `ingest.py` collapses newlines via `" ".join(text.split())` and never spans page breaks. That merged adjacent grade rows on p21, Semesters VI/VIII columns on p27, and split Program Core across p17-p18. We kept extraction untouched to keep the benchmark honest and documented table-aware chunking for the next version in [NOTE.md](NOTE.md).
3. **Script's false pass on `Q11`:** `grade.py` tested whole-word regex `\bB\b`, which matched inside the wrong answer `BC/B+` because `+` acts as a word boundary. Rather than changing `grade.py` or `results/run_*.csv`, we recorded `6` overrides in [data/grade_overrides.csv](data/grade_overrides.csv) (`Q11`, `Q18`, `Q23` across both runs) and printed script vs reviewed metrics side by side in [report.py](report.py).
4. **Differing memory readings:** Full `evaluate.py` runs reported higher peak RSS for `bm25` (`3748.88 MB`) than `hybrid` (`3339.18 MB`) (cause not investigated; included prior host/Ollama state). We added [measure_memory.py](measure_memory.py) to run `ollama stop` on both models before measuring questions `1-5` twice per retriever (`3187.91` and `3210.41 MB` for `bm25` vs `3498.52` and `3490.12 MB` for `hybrid`).
5. **Errors in the source PDF:** The AICTE curriculum PDF states `55` Program Core credits in the page `17` header vs `Total Credits 54` on page `18`, and prints `TOTAL 21` weekly hours for Semester VI on page `27` while the five course rows sum to `19` (`3+5+5+3+3`). We kept the PDF unmodified and documented both errors in [FAILURES.md](FAILURES.md) and here.
6. **The two Saveetha colleges:** Searching for AI centres at `Saveetha Institute of Medical and Technical Sciences` (`SIMATS`, deemed university, NIRF `#13`, `saveetha.com` / `simatsengineering.com`) returned hits for `Saveetha Engineering College` (`saveetha.ac.in`), a separate Anna University-affiliated college. We excluded `saveetha.ac.in` so `SIMATS` was scored strictly on its own institutional records (`ai_headroom=1`).

## Concrete Domain Scenarios (Ideas, Not Built)

- *(Idea, not built)* **Academic helpdesks:** Index an institution's actual academic regulations, fee schedule, and exam manual PDF (`data/curriculum.pdf` swapped) so advisors and students can check credit, attendance, and progression rules with page proof.
- *(Idea, not built)* **Engineering & compliance teams:** Drop technical equipment manuals, SOPs, or tender RFPs into `data/` on air-gapped or restricted machines where uploading files to cloud APIs is disallowed.

## Future Scope (Ideas, Not Built)

- *(Idea, not built)* Table-aware ingestion (`pypdf` layout preservation plus section-boundary chunking across page breaks) re-evaluated on these same `25` frozen questions.
- *(Idea, not built)* Strict symbol-preserving exact-answer checks in grading for grade bands and tabular numbers.
- *(Idea, not built)* Multi-PDF upload/switcher and selectable retriever (`bm25` / `hybrid`) inside `app.py`, plus Hindi and voice Q&A using Planto's on-device Vani stack.
