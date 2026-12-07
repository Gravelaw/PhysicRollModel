"""Look up works by OpenAlex id or DOI, print abstract and open-access locations, and fetch
open full texts into fulltext/ (data only; never executed). Usage:
  python3 read.py info W123 10.1234/abc ...
  python3 read.py get <name> <url>        -> fulltext/<name>.pdf|.html and <name>.txt
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lit

FT = os.path.join(lit.BASE, "fulltext")
os.makedirs(FT, exist_ok=True)
LOG = os.path.join(lit.RAW, "_read_log.jsonl")


def info(ident, n_abs=1800):
    w = lit.openalex_work(ident)
    if not w or not w.get("id"):
        print("NOT IN OPENALEX:", ident)
        return None
    r = lit.oa_row(w, "lookup")
    locs = [(l.get("pdf_url") or l.get("landing_page_url") or "") for l in (w.get("locations") or []) if l.get("is_oa")]
    print("##", r["id"], r["year"], r["doi"], "| cited", r["cited_by"], "| oa:", r["oa"], "|", r["venue"])
    print("  ", r["title"])
    for l in locs[:4]:
        print("   OA:", l)
    print("   ABS:", lit._abs(w.get("abstract_inverted_index"))[:n_abs] or "(no abstract in OpenAlex)")
    with open(LOG, "a") as f:
        f.write(json.dumps({"id": r["id"], "doi": r["doi"], "title": r["title"], "year": r["year"],
                            "oa": r["oa"], "oa_locs": locs[:4], "has_abstract": bool(r["abstract"])}) + "\n")
    return r


def get(name, url, maxmb=50):
    b = lit.get(url, binary=True, timeout=120, headers={"Accept": "application/pdf,text/html,*/*"})
    if not b:
        print("FETCH FAILED", url)
        return
    if len(b) > maxmb * 1e6:
        print("TOO LARGE", len(b))
        return
    ext = ".pdf" if b[:5] == b"%PDF-" else ".html"
    p = os.path.join(FT, name + ext)
    open(p, "wb").write(b)
    t = os.path.join(FT, name + ".txt")
    if ext == ".pdf":
        subprocess.run(["pdftotext", "-layout", p, t], check=False)
    else:
        import re, html
        s = b.decode("utf-8", "replace")
        s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
        open(t, "w").write(re.sub(r"[ \t]+", " ", s))
    n = os.path.getsize(t) if os.path.exists(t) else 0
    print("SAVED", p, len(b), "bytes; text", n, "bytes")


if __name__ == "__main__":
    if sys.argv[1] == "info":
        for a in sys.argv[2:]:
            info(a)
    elif sys.argv[1] == "get":
        get(sys.argv[2], sys.argv[3])
