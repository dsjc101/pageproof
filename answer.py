import re
import sys
import time

import ollama

from retrieve import search

MODEL = "qwen3.5:2b"
SYSTEM_PROMPT = (
    "You answer questions about one document using only the passages given.\n"
    "If the passages do not contain the answer, reply exactly: NOT IN DOCUMENT.\n"
    "Do not use outside knowledge. Answer in under 60 words.\n"
    "End with the page you used, like [page 12]."
)


def format_user_message(question: str, passages: list[dict]) -> str:
    # Label passages like [page N] to match the citation format in the system prompt.
    blocks = [f"[page {item['page']}]\n{item['text']}" for item in passages]
    context = "\n\n".join(blocks)
    return f"Passages:\n{context}\n\nQuestion: {question}"


def extract_cited_pages(reply: str) -> list[int]:
    pages = []
    # Parse bracketed page citations first, e.g. [page 12] or [pages 12, 13].
    for group in re.findall(r"\[\s*pages?\b([^\]]*)\]", reply, flags=re.IGNORECASE):
        for num in re.findall(r"\d+", group):
            page = int(num)
            if page not in pages:
                pages.append(page)

    # Also catch unbracketed "page 12" citations without grabbing answer numbers.
    for num in re.findall(r"\bpages?\s+(\d+)", reply, flags=re.IGNORECASE):
        page = int(num)
        if page not in pages:
            pages.append(page)
    return pages


def answer(question: str, retriever: str = "bm25") -> dict:
    start = time.perf_counter()
    passages = search(question, retriever=retriever)
    user_message = format_user_message(question, passages)

    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        think=False,
        options={"temperature": 0, "seed": 42, "num_ctx": 4096},
    )
    reply = (response.message.content or "").strip()
    elapsed = round(time.perf_counter() - start, 3)

    return {
        "answer": reply,
        "cited_pages": extract_cited_pages(reply),
        "passages": passages,
        "seconds": elapsed,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        # Avoid cp1252 print errors on Windows consoles for PDF symbols.
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    question = " ".join(sys.argv[1:]).strip()
    if not question:
        sys.exit('Usage: python answer.py "your question"')

    result = answer(question)
    print(f"Answer: {result['answer']}")
    print(f"Cited pages: {result['cited_pages']}")
    print(f"Seconds: {result['seconds']}")

    cited_passages = [
        item for item in result["passages"] if item["page"] in result["cited_pages"]
    ]
    if not cited_passages:
        print("Cited passage: None")
        return

    for item in cited_passages:
        print(f"Passage [page {item['page']}]: {item['text']}")


if __name__ == "__main__":
    main()
