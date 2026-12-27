import csv
import json
from pathlib import Path

RESULTS_DIR = Path("results")
REPORT_PATH = RESULTS_DIR / "report.md"
OVERRIDES_PATH = Path("data/grade_overrides.csv")
MEMORY_CHECK_PATH = RESULTS_DIR / "memory_check.json"


def load_overrides(path: Path = OVERRIDES_PATH) -> dict[tuple[str, str], dict]:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8", newline="") as file:
        return {(r["run"], r["id"]): r for r in csv.DictReader(file)}


def load_run_stats(retriever: str, overrides: dict | None = None) -> dict:
    run_path = RESULTS_DIR / f"run_{retriever}.csv"
    meta_path = RESULTS_DIR / f"meta_{retriever}.json"
    with run_path.open("r", encoding="utf-8", newline="") as file:
        rows = [dict(r) for r in csv.DictReader(file)]
    if overrides:
        for row in rows:
            ov = overrides.get((retriever, row["id"]))
            if ov:  # Apply review overrides in memory without modifying run_*.csv.
                row["correct"], row["made_up"] = ov["correct"], ov["made_up"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    total = len(rows)
    correct_all = sum(int(r["correct"]) for r in rows)
    made_up = sum(int(r["made_up"]) for r in rows)
    avg_seconds = sum(float(r["seconds"]) for r in rows) / total
    by_type = {t: (sum(int(r["correct"]) for r in rows if r["type"] == t), sum(1 for r in rows if r["type"] == t))
               for t in ("easy", "hard", "unanswerable")}
    answerable = [r for r in rows if r["type"] != "unanswerable"]
    ret_hits = sum(int(r["gold_retrieved"]) for r in answerable)
    return {
        "correct_n": correct_all, "made_up_n": made_up,
        "overall": f"{correct_all}/{total} ({100 * correct_all / total:.1f}%)",
        "easy": f"{by_type['easy'][0]}/{by_type['easy'][1]} ({100 * by_type['easy'][0] / by_type['easy'][1]:.1f}%)",
        "hard": f"{by_type['hard'][0]}/{by_type['hard'][1]} ({100 * by_type['hard'][0] / by_type['hard'][1]:.1f}%)",
        "unanswerable": f"{by_type['unanswerable'][0]}/{by_type['unanswerable'][1]} ({100 * by_type['unanswerable'][0] / by_type['unanswerable'][1]:.1f}%)",
        "avg_seconds": f"{avg_seconds:.2f} s",
        "peak_memory": f"{meta['peak_rss_mb']:.2f} MB",
        "made_up": f"{made_up}/{total} ({100 * made_up / total:.1f}%)",
        "retrieval_hit": f"{ret_hits}/{len(answerable)} ({100 * ret_hits / len(answerable):.1f}%)",
    }


def build_markdown(columns: list[tuple[str, dict]], mem_runs: list[dict]) -> str:
    metrics = [
        ("Overall accuracy", "overall"), ("Easy accuracy", "easy"),
        ("Hard accuracy", "hard"), ("Unanswerable accuracy", "unanswerable"),
        ("Average seconds", "avg_seconds"), ("Peak RSS memory", "peak_memory"),
        ("Made-up answers (of 25)", "made_up"), ("Retrieval hit rate (of 20)", "retrieval_hit"),
    ]
    header = "| Metric | " + " | ".join(label for label, _ in columns) + " |"
    divider = "| --- | " + " | ".join(["---"] * len(columns)) + " |"
    lines = ["# Evaluation Report", "", header, divider]
    for label, key in metrics:
        lines.append(f"| {label} | " + " | ".join(stat[key] for _, stat in columns) + " |")
    if mem_runs:
        lines.extend(["", "## Memory Check (Questions 1-5 after `ollama stop`)", "",
                      "| Retriever | Run | Peak RSS (MB) | Total seconds |", "| --- | --- | --- | --- |"])
        for r in mem_runs:
            lines.append(f"| {r['retriever']} | {r['run']} | {r['peak_rss_mb']:.2f} | {r['total_seconds']:.2f} s |")
    return "\n".join(lines) + "\n"


def main() -> None:
    overrides = load_overrides()
    preferred = ["bm25", "hybrid"]
    found = [p.stem.removeprefix("run_") for p in sorted(RESULTS_DIR.glob("run_*.csv"))]
    retrievers = [r for r in preferred if r in found] + [r for r in found if r not in preferred]
    columns, reviewed = [], {}
    for r in retrievers:
        columns.append((f"{r} (script grade)", load_run_stats(r, None)))
        rev = load_run_stats(r, overrides)
        columns.append((f"{r} (after review)", rev))
        reviewed[r] = rev
    if overrides and "bm25" in reviewed and "hybrid" in reviewed:
        assert reviewed["bm25"]["correct_n"] == 17 and reviewed["hybrid"]["correct_n"] == 18
        assert reviewed["bm25"]["made_up_n"] == 4 and reviewed["hybrid"]["made_up_n"] == 4
    mem_runs = json.loads(MEMORY_CHECK_PATH.read_text(encoding="utf-8")).get("runs", []) if MEMORY_CHECK_PATH.is_file() else []
    REPORT_PATH.write_text(build_markdown(columns, mem_runs), encoding="utf-8")
    print(f"Wrote {REPORT_PATH} for: {', '.join(retrievers)}")


if __name__ == "__main__":
    main()
