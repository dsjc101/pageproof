import csv
from pathlib import Path

OVERRIDES_PATH = Path("data/grade_overrides.csv")
RESULTS_DIR = Path("results")
OUT_PATH = RESULTS_DIR / "evaluation_sheet.csv"
COLS = [
    "retriever", "id", "type", "question", "gold_answer", "answer",
    "cited_pages", "seconds", "script_correct", "script_made_up",
    "reviewed_correct", "reviewed_made_up", "review_reason",
]


def load_overrides(path: Path = OVERRIDES_PATH) -> dict[tuple[str, str], dict]:
    """Load AI review overrides keyed by (retriever, question id)."""
    with path.open("r", encoding="utf-8", newline="") as file:
        return {(row["run"], row["id"]): row for row in csv.DictReader(file)}


def main() -> None:
    overrides = load_overrides()
    sheet_rows = []
    totals = {}

    for retriever in ("bm25", "hybrid"):
        run_path = RESULTS_DIR / f"run_{retriever}.csv"
        with run_path.open("r", encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        rev_correct, rev_made_up = 0, 0
        for row in rows:
            ov = overrides.get((retriever, row["id"]))
            r_corr = ov["correct"] if ov else row["correct"]
            r_made = ov["made_up"] if ov else row["made_up"]
            rev_correct += int(r_corr)
            rev_made_up += int(r_made)
            sheet_rows.append({
                "retriever": retriever, "id": row["id"], "type": row["type"],
                "question": row["question"], "gold_answer": row["gold_answer"],
                "answer": row["answer"], "cited_pages": row["cited_pages"],
                "seconds": row["seconds"], "script_correct": row["correct"],
                "script_made_up": row["made_up"], "reviewed_correct": r_corr,
                "reviewed_made_up": r_made, "review_reason": ov["reason"] if ov else "",
            })
        totals[retriever] = (rev_correct, rev_made_up, len(rows))
        print(f"{retriever}: {rev_correct} correct / {rev_made_up} made up (of {len(rows)})")

    assert totals["bm25"][:2] == (17, 4) and totals["hybrid"][:2] == (18, 4)
    with OUT_PATH.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLS)
        writer.writeheader()
        writer.writerows(sheet_rows)
    print(f"Wrote {OUT_PATH} ({len(sheet_rows)} rows)")


if __name__ == "__main__":
    main()
