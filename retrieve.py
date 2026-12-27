import json
import re
import sys
from pathlib import Path

from rank_bm25 import BM25Okapi

CHUNKS_PATH = Path("data/chunks.jsonl")
_CHUNKS = None
_BM25 = None


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def load_chunks(path: Path = CHUNKS_PATH) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Chunks file not found at '{path}'. Run ingest.py first.")

    chunks = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))

    if not chunks:
        raise ValueError(f"Chunks file '{path}' is empty.")
    return chunks


def _get_bm25_index() -> tuple[list[dict], BM25Okapi]:
    # Cache the index in memory so repeated searches avoid re-reading chunks.jsonl.
    global _CHUNKS, _BM25
    if _CHUNKS is None or _BM25 is None:
        chunks = load_chunks()
        # Pre-tokenize here to skip rank_bm25's multiprocessing pool on Windows.
        tokenized = [tokenize(chunk["text"]) for chunk in chunks]
        _CHUNKS = chunks
        _BM25 = BM25Okapi(tokenized)
    return _CHUNKS, _BM25


def search(query: str, k: int = 4, retriever: str = "bm25") -> list[dict]:
    if retriever != "bm25":
        raise NotImplementedError(f"Retriever '{retriever}' is not implemented.")
    if k <= 0:
        return []

    chunks, bm25 = _get_bm25_index()
    scores = bm25.get_scores(tokenize(query))
    top_indices = sorted(
        range(len(chunks)),
        key=lambda i: float(scores[i]),
        reverse=True,
    )[:k]

    return [
        {
            "page": chunks[i]["page"],
            "text": chunks[i]["text"],
            "score": float(scores[i]),
        }
        for i in top_indices
    ]


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        # Avoid cp1252 print errors on Windows consoles for PDF symbols.
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    query = " ".join(sys.argv[1:]).strip()
    if not query:
        sys.exit('Usage: python retrieve.py "your question"')

    results = search(query, k=4)
    for rank, item in enumerate(results, start=1):
        print(f"[{rank}] Page {item['page']} (score: {item['score']:.4f})")
        print(item["text"])
        print()


if __name__ == "__main__":
    main()
