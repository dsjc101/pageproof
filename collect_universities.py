import concurrent.futures
import csv
import hashlib
import io
import json
import os
import re
import pypdf
import requests
from bs4 import BeautifulSoup

HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"}
NIRF_YEAR = 2025
NIRF_URL = "https://www.nirfindia.org/Rankings/2025/UniversityRanking.html"
UGC_PRIV_JSON = "https://www.ugc.gov.in/universitydetails/Getuniversity_details?unitypeID=3"
UGC_DEEMED_LIST = "https://deemed.ugc.ac.in/Home/ListOfDeemedToBeUniversity"
UGC_IOE_LIST = "https://ioe.ugc.ac.in/Home/ListofIOE"
EXCLUDED_PARTNERS = {"sanskriti university", "transstadia university"}
COLS = ["name", "city", "state", "type", "type_url", "nirf_year", "nirf_rank", "go_score", "tlr_score", "nirf_url",
        "ug4_intake", "intake_url", "ai_headroom", "headroom_url", "headroom_quote", "ai_intent", "intent_url", "intent_quote", "search_notes"]


def fetch_bytes(url, path):
    """Download URL once into data/sources so extraction is reproducible offline."""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return open(path, "rb").read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    resp = requests.get(url, headers=HDR, timeout=30)
    resp.raise_for_status()
    with open(path, "wb") as f:
        f.write(resp.content)
    return resp.content


def parse_nirf(html_bytes):
    """Extract NIRF code, name, TLR, GO, city, state, rank and PDF URL from top 100."""
    tbody = BeautifulSoup(html_bytes, "html.parser").select_one("table#tbl_overall > tbody")
    rows = {}
    for tr in tbody.find_all("tr", recursive=False):  # skip nested hidden-metric rows
        tds = tr.find_all("td", recursive=False)
        code = tds[0].get_text(strip=True)
        metrics = [td.get_text(strip=True) for td in tds[1].select("div.tbl_hidden tbody td")]
        rows[code] = {"name": tds[1].find(string=True, recursive=False).strip(), "tlr_score": metrics[0], "go_score": metrics[2],
                      "city": tds[2].get_text(strip=True), "state": tds[3].get_text(strip=True), "nirf_rank": tds[5].get_text(strip=True),
                      "intake_url": f"https://www.nirfindia.org/nirfpdfcdn/2025/pdf/University/{code}.pdf"}
    return rows


def extract_ug4(pdf_bytes):
    """Read latest (2023-24) UG 4-year sanctioned intake from NIRF PDF page 1."""
    try:
        txt = pypdf.PdfReader(io.BytesIO(pdf_bytes)).pages[0].extract_text() or ""
        m = re.search(r"UG \[4 Years Program\(s\)\]\s+(\d+)", txt)
        return m.group(1) if m else "NOT FOUND"
    except Exception:
        return "NOT FOUND"


def resolve_type(uid, ugc_priv_ids):
    """Assign type and authoritative UGC verification URL from saved UGC records."""
    if uid == "ioe":
        return "private deemed", UGC_IOE_LIST
    if uid in ugc_priv_ids:
        return "private", f"https://www.ugc.gov.in/universitydetails/Private_university_other?id={uid}"
    return "private deemed", UGC_DEEMED_LIST


def page_path(url):
    """Map an external evidence URL to a deterministic file path under data/sources/pages."""
    ext = ".pdf" if url.lower().split("?")[0].endswith(".pdf") else ".html"
    digest = hashlib.md5(url.encode("utf-8")).hexdigest()[:12]
    return os.path.join("data", "sources", "pages", digest + ext)


def main():
    evidence = json.load(open("data/sources/ai_evidence.json", encoding="utf-8"))
    nirf_map = parse_nirf(fetch_bytes(NIRF_URL, "data/sources/nirf_2025_university.html"))
    priv_json = json.loads(fetch_bytes(UGC_PRIV_JSON, "data/sources/ugc_private.json"))
    ugc_priv_ids = {str(item["ID"]) for item in priv_json["List"]}
    fetch_bytes(UGC_DEEMED_LIST, "data/sources/ugc_deemed.html")
    fetch_bytes(UGC_IOE_LIST, "data/sources/ugc_ioe.html")

    # Download all pool PDFs and AI evidence pages in parallel before row assembly.
    targets = [(nirf_map[c]["intake_url"], f"data/sources/pdfs/{c}.pdf") for c in evidence]
    for c, d in evidence.items():
        if d["ugc_id"] in ugc_priv_ids:
            targets.append((resolve_type(d["ugc_id"], ugc_priv_ids)[1], f"data/sources/ugc_priv_{d['ugc_id']}.html"))
    for url in {d[k] for d in evidence.values() for k in ("headroom_url", "intent_url") if d[k]}:
        targets.append((url, page_path(url)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        list(ex.map(lambda pair: fetch_bytes(pair[0], pair[1]), targets))

    out_rows, excluded = [], []
    for code, ev in evidence.items():
        info = nirf_map[code]
        if any(p in info["name"].lower() for p in EXCLUDED_PARTNERS):
            excluded.append(info["name"])
            continue
        utype, type_url = resolve_type(ev["ugc_id"], ugc_priv_ids)
        out_rows.append({"name": info["name"], "city": info["city"], "state": info["state"], "type": utype, "type_url": type_url,
                         "nirf_year": NIRF_YEAR, "nirf_rank": info["nirf_rank"], "go_score": info["go_score"], "tlr_score": info["tlr_score"],
                         "nirf_url": NIRF_URL, "ug4_intake": extract_ug4(open(f"data/sources/pdfs/{code}.pdf", "rb").read()),
                         "intake_url": info["intake_url"], "ai_headroom": ev["ai_headroom"], "headroom_url": ev["headroom_url"],
                         "headroom_quote": ev["headroom_quote"], "ai_intent": ev["ai_intent"], "intent_url": ev["intent_url"],
                         "intent_quote": ev["intent_quote"], "search_notes": ev["search_notes"]})
    out_rows.sort(key=lambda r: (int(r["nirf_rank"]), r["name"]))
    os.makedirs("data", exist_ok=True)
    with open("data/universities_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out_rows)
    print(f"Wrote {len(out_rows)} rows to data/universities_raw.csv (excluded in pool: {len(excluded)})")


if __name__ == "__main__":
    main()
