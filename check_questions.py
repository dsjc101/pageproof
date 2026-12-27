import csv
import json
import re
import sys
from pathlib import Path

CHUNKS_PATH = Path("data/chunks.jsonl")
QUESTIONS_PATH = Path("data/questions.csv")
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for",
    "from", "how", "in", "into", "is", "it", "many", "much", "of", "on", "or",
    "required", "the", "to", "was", "were", "what", "which", "who", "with",
}


def load_chunks(path: Path = CHUNKS_PATH) -> list[dict]:
    chunks = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def has_whole_word(text: str, word: str) -> bool:
    return re.search(rf"\b{re.escape(word.lower())}\b", text.lower()) is not None


def check_answerable(row: dict, page_texts: dict[int, str]) -> list[str]:
    errors = []
    pages_raw = row["gold_page"].strip()
    keywords_raw = row["keywords"].strip()
    if not pages_raw or not keywords_raw:
        return [f"Q{row['id']}: missing gold_page or keywords"]

    gold_pages = [int(p) for p in pages_raw.split(";") if p.strip()]
    combined_gold = " ".join(page_texts.get(p, "") for p in gold_pages)
    for page in gold_pages:
        if page not in page_texts:
            errors.append(f"Q{row['id']}: gold page {page} not in chunks.jsonl")

    for kw in [k.strip() for k in keywords_raw.split(";") if k.strip()]:
        if not has_whole_word(combined_gold, kw):
            errors.append(f"Q{row['id']}: keyword '{kw}' not found on page(s) {gold_pages}")
    return errors


def check_unanswerable(row: dict, chunks: list[dict]) -> tuple[list[str], str]:
    errors = []
    if row["gold_answer"] != "NOT IN DOCUMENT":
        errors.append(f"Q{row['id']}: gold_answer must be NOT IN DOCUMENT")
    if row["gold_page"].strip() or row["keywords"].strip():
        errors.append(f"Q{row['id']}: gold_page and keywords must be empty")

    # Search all chunks for non-stopword terms from the unanswerable question.
    tokens = [
        t for t in dict.fromkeys(re.findall(r"[a-z0-9]+", row["question"].lower()))
        if t not in STOPWORDS and len(t) > 1
    ]
    hits = {
        tok: [c["page"] for c in chunks if has_whole_word(c["text"], tok)]
        for tok in tokens
    }
    absent = [tok for tok, pages in hits.items() if not pages]
    if not absent:
        errors.append(f"Q{row['id']}: all topic words appeared in chunks: {hits}")

    summary = ", ".join(f"{tok}:{len(pages)}" for tok, pages in hits.items())
    return errors, f"Q{row['id']} absent={absent} | chunk_hits=({summary})"


def main() -> None:
    chunks = load_chunks()
    page_texts: dict[int, str] = {}
    for chunk in chunks:
        page_texts[chunk["page"]] = page_texts.get(chunk["page"], "") + " " + chunk["text"]

    with QUESTIONS_PATH.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    counts: dict[str, int] = {}
    gold_pages_used = set()
    failures = []

    for row in rows:
        qtype = row["type"].strip()
        counts[qtype] = counts.get(qtype, 0) + 1
        if qtype == "unanswerable":
            errs, info = check_unanswerable(row, chunks)
            failures.extend(errs)
            print(info)
        else:
            for p in row["gold_page"].split(";"):
                if p.strip():
                    gold_pages_used.add(int(p))
            failures.extend(check_answerable(row, page_texts))

    print(f"Counts by type: {counts}")
    print(f"Distinct gold pages: {len(gold_pages_used)} -> {sorted(gold_pages_used)}")
    if counts != {"easy": 10, "hard": 10, "unanswerable": 5}:
        failures.append(f"Expected 10 easy, 10 hard, 5 unanswerable, got {counts}")
    if len(gold_pages_used) < 15:
        failures.append(f"Need at least 15 gold pages, found {len(gold_pages_used)}")

    if failures:
        for err in failures:
            print(f"FAIL: {err}")
        sys.exit(1)
    print("ALL QUESTION CHECKS PASSED.")


if __name__ == "__main__":
    main()
