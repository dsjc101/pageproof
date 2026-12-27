import subprocess
import threading
import time
import json
from pathlib import Path

from answer import answer
from evaluate import current_rss_bytes, load_questions, sample_peak_rss

MODELS = ("qwen3.5:2b", "nomic-embed-text")
RESULTS_PATH = Path("results/memory_check.json")


def stop_models() -> None:
    """Unload both Ollama models so each timed memory check starts from zero model RSS."""
    for model in MODELS:
        subprocess.run(["ollama", "stop", model], check=False, capture_output=True, text=True)
    time.sleep(1.5)


def measure_one(retriever: str, run_num: int, questions: list[dict]) -> dict:
    """Run questions 1..5 under background RSS polling after stopping loaded models."""
    stop_models()
    holder = {"peak": current_rss_bytes()}
    stop_event = threading.Event()
    sampler = threading.Thread(target=sample_peak_rss, args=(stop_event, holder), daemon=True)
    sampler.start()
    start = time.perf_counter()
    try:
        for row in questions:
            answer(row["question"], retriever=retriever)
        elapsed = round(time.perf_counter() - start, 3)
    finally:
        stop_event.set()
        sampler.join(timeout=2.0)
    peak_mb = round(holder["peak"] / (1024 * 1024), 2)
    print(f"{retriever} run {run_num}: peak={peak_mb:.2f} MB ({elapsed:.2f} s)")
    return {"retriever": retriever, "run": run_num, "num_questions": len(questions),
            "peak_rss_bytes": holder["peak"], "peak_rss_mb": peak_mb, "total_seconds": elapsed}


def main() -> None:
    questions = load_questions()[:5]
    runs = []
    for retriever in ("bm25", "hybrid"):
        for run_num in (1, 2):
            runs.append(measure_one(retriever, run_num, questions))
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps({"runs": runs}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {RESULTS_PATH}")


if __name__ == "__main__":
    main()
