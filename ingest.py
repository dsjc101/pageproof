import json
import sys
from pathlib import Path

from pypdf import PdfReader

PDF_PATH = Path("data/curriculum.pdf")
OUTPUT_PATH = Path("data/chunks.jsonl")
MIN_PAGES = 40
CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
LOW_TEXT_CHARS = 50


def clean_text(text: str) -> str:
    # Collapse PDF line breaks and extra spaces so chunks split cleanly on words.
    return " ".join(text.split())


def chunk_page(
    text: str,
    page_num: int,
    max_chars: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[dict]:
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = start
        chunk_len = 0
        while end < len(words):
            word = words[end]
            added = len(word) if end == start else len(word) + 1
            # Keep at least one word per chunk so an oversized token still advances.
            if end > start and chunk_len + added > max_chars:
                break
            chunk_len += added
            end += 1

        chunks.append(
            {
                "id": f"p{page_num}_c{len(chunks) + 1}",
                "page": page_num,
                "text": " ".join(words[start:end]),
            }
        )

        if end >= len(words):
            break

        # Step back by whole words so adjacent chunks share up to ~150 characters.
        overlap_chars = 0
        next_start = end
        while next_start > start + 1:
            word = words[next_start - 1]
            added = len(word) if next_start == end else len(word) + 1
            if overlap_chars + added > overlap:
                break
            overlap_chars += added
            next_start -= 1
        start = next_start

    return chunks


def ingest(pdf_path: Path, out_path: Path) -> None:
    if not pdf_path.is_file():
        sys.exit(f"Error: PDF file not found at '{pdf_path}'.")

    reader = PdfReader(str(pdf_path))
    total_pages = len(reader.pages)
    if total_pages < MIN_PAGES:
        sys.exit(
            f"Error: '{pdf_path}' has {total_pages} pages "
            f"(minimum required: {MIN_PAGES})."
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    total_chunks = 0
    low_text_pages = []

    with out_path.open("w", encoding="utf-8") as out_file:
        # Page numbers follow 1-based position in the PDF, never crossing pages.
        for page_num, page in enumerate(reader.pages, start=1):
            text = clean_text(page.extract_text() or "")
            if len(text) < LOW_TEXT_CHARS:
                low_text_pages.append(page_num)

            for chunk in chunk_page(text, page_num):
                out_file.write(json.dumps(chunk, ensure_ascii=False) + "\n")
                total_chunks += 1

    print(f"Total pages: {total_pages}")
    print(f"Total chunks: {total_chunks}")
    print(f"Pages with <{LOW_TEXT_CHARS} chars: {low_text_pages}")


def main() -> None:
    ingest(PDF_PATH, OUTPUT_PATH)


if __name__ == "__main__":
    main()
