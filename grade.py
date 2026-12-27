import argparse
import csv
import re
from pathlib import Path

from evaluate import load_questions

RESULTS_DIR = Path("results")
REFUSAL_PHRASES = (
    "not in document",
    "do not contain",
    "does not contain",
    "no information",
    "not mentioned",
    "not provided",
)


def clean_answer(text: str) -> str:
    # Strip [page N] citations first so refusal checks and keyword matches stay honest.
    without_pages = re.sub(r"\[\s*pages?\b[^\]]*\]", "", text, flags=re.IGNORECASE)
    return without_pages.strip()


def is_refusal(cleaned_answer: str) -> bool:
    lowered = cleaned_answer.lower()
    return any(phrase in lowered for phrase in REFUSAL_PHRASES)


def has_all_keywords(cleaned_answer: str, keywords_str: str) -> bool:
    keywords = [k.strip() for k in keywords_str.split(";") if k.strip()]
    lowered = cleaned_answer.lower()
    return all(
        re.search(rf"\b{re.escape(kw.lower())}\b", lowered) is not None
        for kw in keywords
    )


def grade_row(answer_text: str, qtype: str, keywords_str: str) -> tuple[int, int]:
    cleaned = clean_answer(answer_text)
    refused = is_refusal(cleaned)

    if qtype == "unanswerable":
        return (1, 0) if refused else (0, 1)

    if refused:
        return (0, 0)
    if has_all_keywords(cleaned, keywords_str):
        return (1, 0)
    return (0, 1)


def grade_file(run_path: Path, keyword_map: dict[str, str]) -> None:
    with run_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames or []
        rows = list(reader)

    for row in rows:
        keywords_str = keyword_map.get(row["id"], "")
        correct, made_up = grade_row(row["answer"], row["type"], keywords_str)
        row["correct"] = str(correct)
        row["made_up"] = str(made_up)

    with run_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    total_correct = sum(int(r["correct"]) for r in rows)
    total_made_up = sum(int(r["made_up"]) for r in rows)
    print(f"Graded {run_path}: correct={total_correct}/{len(rows)}, made_up={total_made_up}/{len(rows)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Grade evaluation run CSV files.")
    parser.add_argument("--retriever", default=None)
    args = parser.parse_args()

    # Reuse evaluate.load_questions() so only evaluate.py reads data/questions.csv.
    keyword_map = {row["id"]: row["keywords"] for row in load_questions()}
    if args.retriever:
        paths = [RESULTS_DIR / f"run_{args.retriever}.csv"]
    else:
        paths = sorted(RESULTS_DIR.glob("run_*.csv"))

    for path in paths:
        grade_file(path, keyword_map)


if __name__ == "__main__":
    main()
