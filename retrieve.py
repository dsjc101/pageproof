import json
import re
import sys
from pathlib import Path

import numpy as np
import ollama
from rank_bm25 import BM25Okapi

CHUNKS_PATH = Path("data/chunks.jsonl")
EMBEDDINGS_PATH = Path("data/embeddings.npy")
EMBED_MODEL = "nomic-embed-text"
RRF_K = 60
_CHUNKS = None
_BM25 = None
_EMBEDDINGS = None


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def load_chunks(path: Path = CHUNKS_PATH) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Chunks file not found at '{path}'. Run ingest.py first.")
    chunks = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not chunks:
        raise ValueError(f"Chunks file '{path}' is empty.")
    return chunks


def _get_bm25_index() -> tuple[list[dict], BM25Okapi]:
    # Cache the index in memory so repeated searches avoid re-reading chunks.jsonl.
    global _CHUNKS, _BM25
    if _CHUNKS is None or _BM25 is None:
        chunks = load_chunks()
        # Pre-tokenize here to skip rank_bm25's multiprocessing pool on Windows.
        _CHUNKS = chunks
        _BM25 = BM25Okapi([tokenize(c["text"]) for c in chunks])
    return _CHUNKS, _BM25


def _normalize_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(norms == 0, 1.0, norms)


def _get_embeddings(chunks: list[dict]) -> np.ndarray:
    global _EMBEDDINGS
    if _EMBEDDINGS is None:
        if EMBEDDINGS_PATH.is_file():
            loaded = np.load(EMBEDDINGS_PATH)
            if len(loaded) == len(chunks):
                _EMBEDDINGS = _normalize_rows(loaded.astype(np.float32))
                return _EMBEDDINGS
        vectors = []
        # Batch document embeddings with nomic's search_document prefix.
        for start in range(0, len(chunks), 32):
            batch = [f"search_document: {c['text']}" for c in chunks[start : start + 32]]
            vectors.extend(ollama.embed(model=EMBED_MODEL, input=batch).embeddings)
        _EMBEDDINGS = _normalize_rows(np.array(vectors, dtype=np.float32))
        np.save(EMBEDDINGS_PATH, _EMBEDDINGS)
    return _EMBEDDINGS


def _hybrid_scores(query: str, chunks: list[dict], bm25_scores: np.ndarray) -> list[float]:
    doc_vecs = _get_embeddings(chunks)
    q_vec = np.array(ollama.embed(model=EMBED_MODEL, input=f"search_query: {query}").embeddings[0], dtype=np.float32)
    q_norm = float(np.linalg.norm(q_vec))
    cos_scores = doc_vecs @ (q_vec / (q_norm if q_norm else 1.0))

    n = len(chunks)
    bm25_order = sorted(range(n), key=lambda i: float(bm25_scores[i]), reverse=True)
    cos_order = sorted(range(n), key=lambda i: float(cos_scores[i]), reverse=True)
    bm25_rank = {idx: rank for rank, idx in enumerate(bm25_order, start=1)}
    cos_rank = {idx: rank for rank, idx in enumerate(cos_order, start=1)}
    return [1.0 / (RRF_K + bm25_rank[i]) + 1.0 / (RRF_K + cos_rank[i]) for i in range(n)]


def search(query: str, k: int = 4, retriever: str = "bm25") -> list[dict]:
    if retriever not in ("bm25", "hybrid"):
        raise NotImplementedError(f"Retriever '{retriever}' is not implemented.")
    if k <= 0:
        return []

    chunks, bm25 = _get_bm25_index()
    bm25_scores = bm25.get_scores(tokenize(query))
    if retriever == "bm25":
        scores = [float(s) for s in bm25_scores]
    else:
        scores = _hybrid_scores(query, chunks, bm25_scores)

    top_indices = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:k]
    return [
        {"page": chunks[i]["page"], "text": chunks[i]["text"], "score": scores[i]}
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
