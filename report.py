import csv
import json
from pathlib import Path

RESULTS_DIR = Path("results")
REPORT_PATH = RESULTS_DIR / "report.md"


def load_run_stats(retriever: str) -> dict:
    run_path = RESULTS_DIR / f"run_{retriever}.csv"
    meta_path = RESULTS_DIR / f"meta_{retriever}.json"

    with run_path.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    total = len(rows)
    correct_all = sum(int(r["correct"]) for r in rows)
    made_up = sum(int(r["made_up"]) for r in rows)
    avg_seconds = sum(float(r["seconds"]) for r in rows) / total

    by_type = {}
    for qtype in ("easy", "hard", "unanswerable"):
        subset = [r for r in rows if r["type"] == qtype]
        hits = sum(int(r["correct"]) for r in subset)
        by_type[qtype] = (hits, len(subset))

    answerable = [r for r in rows if r["type"] != "unanswerable"]
    ret_hits = sum(int(r["gold_retrieved"]) for r in answerable)

    return {
        "overall": f"{correct_all}/{total} ({100 * correct_all / total:.1f}%)",
        "easy": f"{by_type['easy'][0]}/{by_type['easy'][1]} ({100 * by_type['easy'][0] / by_type['easy'][1]:.1f}%)",
        "hard": f"{by_type['hard'][0]}/{by_type['hard'][1]} ({100 * by_type['hard'][0] / by_type['hard'][1]:.1f}%)",
        "unanswerable": f"{by_type['unanswerable'][0]}/{by_type['unanswerable'][1]} ({100 * by_type['unanswerable'][0] / by_type['unanswerable'][1]:.1f}%)",
        "avg_seconds": f"{avg_seconds:.2f} s",
        "peak_memory": f"{meta['peak_rss_mb']:.2f} MB",
        "made_up": f"{made_up}/{total} ({100 * made_up / total:.1f}%)",
        "retrieval_hit": f"{ret_hits}/{len(answerable)} ({100 * ret_hits / len(answerable):.1f}%)",
    }


def build_markdown(retrievers: list[str], stats: dict[str, dict]) -> str:
    metrics = [
        ("Overall accuracy", "overall"),
        ("Easy accuracy", "easy"),
        ("Hard accuracy", "hard"),
        ("Unanswerable accuracy", "unanswerable"),
        ("Average seconds", "avg_seconds"),
        ("Peak RSS memory", "peak_memory"),
        ("Made-up answers (of 25)", "made_up"),
        ("Retrieval hit rate (of 20)", "retrieval_hit"),
    ]
    header = "| Metric | " + " | ".join(retrievers) + " |"
    divider = "| --- | " + " | ".join(["---"] * len(retrievers)) + " |"
    lines = ["# Evaluation Report", "", header, divider]
    for label, key in metrics:
        vals = " | ".join(stats[r][key] for r in retrievers)
        lines.append(f"| {label} | {vals} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    preferred_order = ["bm25", "hybrid"]
    found = [p.stem.removeprefix("run_") for p in sorted(RESULTS_DIR.glob("run_*.csv"))]
    retrievers = [r for r in preferred_order if r in found] + [
        r for r in found if r not in preferred_order
    ]
    stats = {r: load_run_stats(r) for r in retrievers}
    REPORT_PATH.write_text(build_markdown(retrievers, stats), encoding="utf-8")
    print(f"Wrote {REPORT_PATH} for: {', '.join(retrievers)}")


if __name__ == "__main__":
    main()
