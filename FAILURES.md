# Failures (Q15, Q11, Q14)

Observed from `results/run_bm25.csv`, `results/run_hybrid.csv`, and `data/chunks.jsonl`.

## 1. Q15 — Wrong table total and fabricated explanation (both `bm25` and `hybrid`)
- **Question:** Compare the total Program Core credits stated in the Program Core Courses header with the Total Credits row at the end of that table.
- **bm25 answer:** "The document states 55 credits for Program Core Courses, but the \"Total Credits\" row at the end of the table shows 22. This discrepancy is likely due to a formatting error in the provided text where the header value was misaligned with the data below it. [page 17]" (`retrieved_pages`: `17;15;15;20`, `correct=0, made_up=1`)
- **hybrid answer:** "The document states 16 Program Core Courses with 55 credits. However, the \"Total Credits\" row at the end of the table lists only 22 credits. The discrepancy is due to the inclusion of other course categories (like Professional Electives and Open Electives) in the final total, not just the core courses. [page 17]" (`retrieved_pages`: `17;15;15;18`, `correct=0, made_up=1`)
- **Cause:** The Program Core table spans pages 17-18 (`55` in the header on p17 vs `Total Credits 54` on p18). On p17, `Total Credits 22` from the preceding Engineering Science table sits above the Program Core header. `bm25` missed p18, while `hybrid` ranked p18 fourth behind p17/p15, so the model read `22` as the Program Core total and invented an explanation.
- **Next fix:** Chunk on section and table boundaries so multi-page tables stay together instead of splitting mid-table at page breaks.

## 2. Q11 — Misread table row, falsely passed by script (both `bm25` and `hybrid`)
- **Question:** In the marks-to-grade mapping table, what assigned grade corresponds to the 61-70 mark range?
- **bm25 answer:** "The assigned grade corresponding to the 61-70 mark range is BC/B+. [page 21]" (`retrieved_pages`: `21;72;21;70`, script `correct=1, made_up=0`, after review `correct=0, made_up=1`)
- **hybrid answer:** "The assigned grade for the 61-70 mark range is BC/B+. [page 21]" (`retrieved_pages`: `21;21;72;103`, script `correct=1, made_up=0`, after review `correct=0, made_up=1`)
- **Cause:** Page 21 was retrieved in both runs, where the PDF text was flattened to `91-100 AA/A+ 81-90 AB/A 71-80 BB/B+ 61-70 BC/B 51-60 CC/C+`. Without row breaks, `qwen3.5:2b` echoed the `+` suffix from neighboring rows and wrote `BC/B+` instead of `BC/B`. The grading script checked whole-word regexes for `BC` and `B`, which matched `BC/B+` because `+` is a non-word character, so it passed both wrong answers until AI review marked them `0,1` (`data/grade_overrides.csv`).
- **Next fix:** Keep table row line breaks during extraction and verify exact grade strings rather than split tokens around symbols like `+`.

## 3. Q14 — Misread flattened Semester VI table columns (both `bm25` and `hybrid`)
- **Question:** In the Semester Wise Structure table, what are the total weekly hours and total credits for Semester VI?
- **bm25 answer:** "In Semester VI, the total weekly hours are 15 and the total credits are 17. [page 27]" (`retrieved_pages`: `11;27;18;27`, `correct=0, made_up=1`)
- **hybrid answer:** "In Semester VI, the total weekly hours are 9 (3 L + 3 T) and the total credits are 9. [page 27]" (`retrieved_pages`: `27;15;19;18`, `correct=0, made_up=1`)
- **Cause:** Page 27 was retrieved in both runs, but `ingest.py` collapsed all whitespace, flattening Semesters VI, VII, and VIII into dense digit sequences (`TOTAL 21 15 0 4 17` for Semester VI, `TOTAL 9 9 0 0 16` for Semester VIII). The model picked `15` (the `L` lecture column) in `bm25` and Semester VIII's `9` values in `hybrid`. (Note also page 27's source table has an internal sum error: the five Semester VI hour rows add up to `19`, while `TOTAL` prints `21`.)
- **Next fix:** Preserve PDF line breaks and column separators (e.g., `pypdf` layout mode or table-row delimiters) during ingestion.
