import argparse
import csv
import json
import sys
import threading
import time
from pathlib import Path

import psutil

from answer import answer

QUESTIONS_PATH = Path("data/questions.csv")
RESULTS_DIR = Path("results")


def load_questions(path: Path = QUESTIONS_PATH) -> list[dict]:
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def current_rss_bytes() -> int:
    # Measure this Python process plus Ollama/llama runner processes on Windows.
    total = psutil.Process().memory_info().rss
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            name = (proc.info["name"] or "").lower()
            if "ollama" in name or "llama" in name:
                mem = proc.info.get("memory_info")
                if mem is not None:
                    total += mem.rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return total


def sample_peak_rss(stop_event: threading.Event, holder: dict) -> None:
    while not stop_event.is_set():
        holder["peak"] = max(holder["peak"], current_rss_bytes())
        stop_event.wait(0.25)


def is_gold_retrieved(gold_page_str: str, retrieved_pages: list[int]) -> str:
    gold_pages = [int(p) for p in gold_page_str.split(";") if p.strip()]
    if not gold_pages:
        return ""
    retrieved_set = set(retrieved_pages)
    # Multi-page comparisons require all gold pages to be retrieved.
    return "1" if all(p in retrieved_set for p in gold_pages) else "0"


def evaluate(retriever: str) -> None:
    run_path = RESULTS_DIR / f"run_{retriever}.csv"
    meta_path = RESULTS_DIR / f"meta_{retriever}.json"
    if run_path.exists() or meta_path.exists():
        sys.exit(f"Error: '{run_path}' or '{meta_path}' already exists; refusing to overwrite.")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rows = load_questions()
    holder = {"peak": current_rss_bytes()}
    stop_event = threading.Event()
    sampler = threading.Thread(target=sample_peak_rss, args=(stop_event, holder), daemon=True)
    sampler.start()

    try:
        # One untimed warm-up loads the model and any retriever caches first.
        answer("warm up", retriever=retriever)
        total_start = time.perf_counter()
        results = []
        for idx, row in enumerate(rows, start=1):
            res = answer(row["question"], retriever=retriever)
            retrieved = [p["page"] for p in res["passages"]]
            results.append({
                "id": row["id"], "type": row["type"], "question": row["question"],
                "gold_answer": row["gold_answer"], "answer": res["answer"],
                "cited_pages": ";".join(str(p) for p in res["cited_pages"]),
                "retrieved_pages": ";".join(str(p) for p in retrieved),
                "gold_retrieved": is_gold_retrieved(row["gold_page"], retrieved),
                "seconds": f"{res['seconds']:.3f}", "correct": "", "made_up": "",
            })
            print(f"[{idx}/{len(rows)}] Q{row['id']} ({row['type']}): {res['seconds']:.2f}s")
        total_seconds = round(time.perf_counter() - total_start, 3)
    finally:
        stop_event.set()
        sampler.join(timeout=2.0)

    fieldnames = [
        "id", "type", "question", "gold_answer", "answer",
        "cited_pages", "retrieved_pages", "gold_retrieved",
        "seconds", "correct", "made_up",
    ]
    with run_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    meta = {
        "retriever": retriever,
        "num_questions": len(results),
        "peak_rss_bytes": holder["peak"],
        "peak_rss_mb": round(holder["peak"] / (1024 * 1024), 2),
        "total_seconds": total_seconds,
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {run_path} and {meta_path} (peak RSS: {meta['peak_rss_mb']} MB)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate campus QA pipeline.")
    parser.add_argument("--retriever", default="bm25")
    args = parser.parse_args()
    evaluate(args.retriever)


if __name__ == "__main__":
    main()
