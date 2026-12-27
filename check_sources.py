import concurrent.futures
import csv
import io
import re
import sys
import unicodedata
import pypdf
import requests
from bs4 import BeautifulSoup

HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}
UGC_ALIASES = {"UPES": "petroleum and energy studies"}


def norm(text):
    """Normalize Unicode punctuation and whitespace for exact substring matching."""
    text = unicodedata.normalize("NFKC", text)
    for src, dst in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-"), ("\u2014", "-")):
        text = text.replace(src, dst)
    return re.sub(r"\s+", " ", text).strip()


def fetch_url(url):
    """Open URL live over HTTP and return (status_code, content_bytes, content_type, error)."""
    try:
        resp = requests.get(url, headers=HDR, timeout=30, allow_redirects=True)
        return resp.status_code, resp.content, resp.headers.get("Content-Type", ""), ""
    except Exception as exc:
        return 0, b"", "", str(exc)


def page_text(content, content_type, url):
    """Extract normalized plain text from an HTML page or PDF response."""
    if "pdf" in content_type.lower() or url.lower().split("?")[0].endswith(".pdf"):
        reader = pypdf.PdfReader(io.BytesIO(content))
        return norm(" ".join((p.extract_text() or "") for p in reader.pages))
    soup = BeautifulSoup(content, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return norm(soup.get_text(" "))


def verify_type(row, txt):
    """Confirm the university is listed on its authoritative UGC type_url page."""
    alias = UGC_ALIASES.get(row["name"], "")
    low_txt = re.sub(r"\.", "", txt.lower())
    if alias:
        return alias in low_txt
    skip = {"institute", "university", "science", "technology", "higher", "education", "research", "foundation", "academy", "padmashree", "svkm"}
    cleaned = re.sub(r"[^a-z0-9\s]", " ", re.sub(r"\.", "", row["name"].lower()))
    tokens = [w for w in cleaned.split() if len(w) >= 3 and w not in skip]
    return bool(tokens) and tokens[0] in low_txt


def verify_nirf(row, raw_html):
    """Confirm NIRF rank, TLR, and GO scores appear together for the university."""
    soup = BeautifulSoup(raw_html, "html.parser")
    for tr in soup.select("table#tbl_overall > tbody > tr"):
        tds = tr.find_all("td", recursive=False)
        if not tds:
            continue
        name = tds[1].find(string=True, recursive=False).strip()
        metrics = [td.get_text(strip=True) for td in tds[1].select("div.tbl_hidden tbody td")]
        if name == row["name"] and len(metrics) >= 3:
            return tds[5].get_text(strip=True) == row["nirf_rank"] and metrics[0] == row["tlr_score"] and metrics[2] == row["go_score"]
    return False


def verify_intake(row, pdf_bytes):
    """Confirm UG 4-year 2023-24 intake extracted from NIRF PDF matches CSV."""
    txt = pypdf.PdfReader(io.BytesIO(pdf_bytes)).pages[0].extract_text() or ""
    m = re.search(r"UG \[4 Years Program\(s\)\]\s+(\d+)", txt)
    got = m.group(1) if m else "NOT FOUND"
    return got == row["ug4_intake"]


def verify_quote(quote, txt):
    """Confirm quote is strictly under 15 words and appears verbatim on the page."""
    return bool(quote) and len(quote.split()) < 15 and norm(quote) in txt


def main():
    rows = list(csv.DictReader(open("data/universities_raw.csv", encoding="utf-8")))
    urls = sorted({r[c] for r in rows for c in ("type_url", "nirf_url", "intake_url", "headroom_url", "intent_url") if r[c]})
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        responses = dict(zip(urls, ex.map(fetch_url, urls)))
    texts = {u: page_text(c, ct, u) for u, (st, c, ct, _) in responses.items() if st == 200}

    counts = {"VERIFIED": 0, "FAILED": 0, "UNREACHABLE": 0}
    for row in rows:
        checks = [("type_url", row["type_url"]), ("nirf_url", row["nirf_url"]), ("intake_url", row["intake_url"])]
        if row["ai_headroom"] in ("0", "0.0", "0.5") or row["headroom_url"]:
            checks.append(("headroom_url", row["headroom_url"]))
        if row["ai_intent"] in ("0.5", "1", "1.0") or row["intent_url"]:
            checks.append(("intent_url", row["intent_url"]))

        for col, u in checks:
            if not u or u not in responses or responses[u][0] != 200:
                status = "UNREACHABLE" if u else "FAILED"
            elif col == "type_url":
                status = "VERIFIED" if verify_type(row, texts[u]) else "FAILED"
            elif col == "nirf_url":
                status = "VERIFIED" if verify_nirf(row, responses[u][1]) else "FAILED"
            elif col == "intake_url":
                status = "VERIFIED" if verify_intake(row, responses[u][1]) else "FAILED"
            else:
                q = row["headroom_quote"] if col == "headroom_url" else row["intent_quote"]
                status = "VERIFIED" if verify_quote(q, texts[u]) else "FAILED"
            counts[status] += 1
            if status != "VERIFIED":
                print(f"{status} | {row['name']} | {col} | {u}")

    total = sum(counts.values())
    print(f"Checked {len(rows)} universities ({total} URL checks across {len(urls)} unique URLs):")
    print(f"VERIFIED: {counts['VERIFIED']} | FAILED: {counts['FAILED']} | UNREACHABLE: {counts['UNREACHABLE']}")
    sys.exit(1 if counts["FAILED"] or counts["UNREACHABLE"] else 0)


if __name__ == "__main__":
    main()
