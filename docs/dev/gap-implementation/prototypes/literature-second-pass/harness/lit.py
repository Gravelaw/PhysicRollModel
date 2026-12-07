"""Small search harness for the second literature pass. Standard library only.

Every request is cached on disk (cache/<sha1>.json or .txt), sent with a generic
client name and no e-mail address, and throttled per host.
Technical search terms only: no person, company, plant or project name goes out.
"""
import csv
import hashlib
import json
import os
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(BASE, "cache")
RAW = os.path.join(BASE, "raw")
UA = "lit-survey-harness/0.1 (research script; stdlib urllib)"
MIN_GAP = {  # seconds between calls, per host
    "api.openalex.org": 0.25,
    "api.crossref.org": 0.5,
    "export.arxiv.org": 3.1,
    "zenodo.org": 1.1,
    "api.figshare.com": 0.6,
    "api.datacite.org": 0.5,
    "www.osti.gov": 1.0,
    "api.archives-ouvertes.fr": 0.5,
    "api.jstage.jst.go.jp": 1.0,
    "doaj.org": 0.6,
    "data.mendeley.com": 1.0,
    "api.core.ac.uk": 2.0,
}
_last = {}
CALLS = {}  # host -> [network calls, cache hits, errors]
os.makedirs(CACHE, exist_ok=True)
os.makedirs(RAW, exist_ok=True)
_ctx = ssl.create_default_context()


def _count(host, i):
    CALLS.setdefault(host, [0, 0, 0])[i] += 1


def get(url, data=None, headers=None, binary=False, timeout=60, retries=2):
    """Cached GET (or POST when data is given). Returns text (or bytes), or None on error."""
    host = urllib.parse.urlparse(url).netloc
    key = hashlib.sha1((url + "|" + (data or "")).encode()).hexdigest()
    path = os.path.join(CACHE, key + (".bin" if binary else ".txt"))
    if os.path.exists(path):
        _count(host, 1)
        with open(path, "rb") as f:
            b = f.read()
        return b if binary else b.decode("utf-8", "replace")
    err = os.path.join(CACHE, key + ".err")
    if os.path.exists(err):
        _count(host, 1)
        return None
    for attempt in range(retries + 1):
        wait = MIN_GAP.get(host, 1.0) - (time.time() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        h = {"User-Agent": UA, "Accept": "*/*"}
        if headers:
            h.update(headers)
        req = urllib.request.Request(url, data=data.encode() if data else None, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=_ctx) as r:
                b = r.read()
            _count(host, 0)
            with open(path, "wb") as f:
                f.write(b)
            return b if binary else b.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            code = e.code
            if code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(5 * (attempt + 1))
                continue
            _count(host, 2)
            with open(err, "w") as f:
                f.write("%s %s" % (code, url))
            return None
        except Exception as e:  # network, timeout
            if attempt < retries:
                time.sleep(3)
                continue
            _count(host, 2)
            with open(err, "w") as f:
                f.write("%r %s" % (e, url))
            return None


def getj(url, **kw):
    t = get(url, **kw)
    if not t:
        return None
    try:
        return json.loads(t)
    except Exception:
        return None


def q(s):
    return urllib.parse.quote(s, safe="")


# ---------------------------------------------------------------- OpenAlex
def _abs(inv):
    if not inv:
        return ""
    pos = []
    for w, idx in inv.items():
        for i in idx:
            pos.append((i, w))
    return " ".join(w for _, w in sorted(pos))


def oa_row(w, how):
    loc = w.get("best_oa_location") or {}
    pl = w.get("primary_location") or {}
    src = (pl.get("source") or {}).get("display_name") or ""
    return {
        "db": "openalex", "how": how, "id": (w.get("id") or "").rsplit("/", 1)[-1],
        "doi": (w.get("doi") or "").replace("https://doi.org/", ""),
        "year": w.get("publication_year") or "", "type": w.get("type") or "",
        "lang": w.get("language") or "", "title": (w.get("title") or "").replace("\n", " "),
        "venue": src, "cited_by": w.get("cited_by_count") or 0,
        "oa": (w.get("open_access") or {}).get("oa_status") or "",
        "oa_url": loc.get("pdf_url") or loc.get("landing_page_url") or "",
        "abstract": _abs(w.get("abstract_inverted_index"))[:1500],
    }


OA_SEL = ("id,doi,title,publication_year,type,language,cited_by_count,open_access,"
          "best_oa_location,primary_location,abstract_inverted_index")


def openalex(query, mode="ta", extra="", per_page=50, pages=1, how=None):
    """mode 'ta' = title_and_abstract.search, 'full' = search (also full text), 'title'."""
    out = []
    for p in range(1, pages + 1):
        if mode == "full":
            url = "https://api.openalex.org/works?search=%s" % q(query)
            if extra:
                url += "&filter=" + extra
        else:
            f = ("title_and_abstract.search:" if mode == "ta" else "title.search:") + q(query)
            if extra:
                f += "," + extra
            url = "https://api.openalex.org/works?filter=" + f
        url += "&per-page=%d&page=%d&select=%s" % (per_page, p, OA_SEL)
        j = getj(url)
        if not j or not j.get("results"):
            break
        out += [oa_row(w, how or ("kw:" + query)) for w in j["results"]]
        if len(j["results"]) < per_page:
            break
    return out


def openalex_work(ident):
    """ident: OpenAlex id 'W…' or 'doi:10…'."""
    if ident.lower().startswith("10."):
        ident = "doi:" + ident
    return getj("https://api.openalex.org/works/%s" % ident)


def openalex_citing(wid, per_page=100, pages=2):
    out = []
    for p in range(1, pages + 1):
        j = getj("https://api.openalex.org/works?filter=cites:%s&per-page=%d&page=%d&select=%s"
                 % (wid, per_page, p, OA_SEL))
        if not j or not j.get("results"):
            break
        out += [oa_row(w, "cites:" + wid) for w in j["results"]]
        if len(j["results"]) < per_page:
            break
    return out


def openalex_refs(wid, per_page=100, pages=2):
    out = []
    for p in range(1, pages + 1):
        j = getj("https://api.openalex.org/works?filter=cited_by:%s&per-page=%d&page=%d&select=%s"
                 % (wid, per_page, p, OA_SEL))
        if not j or not j.get("results"):
            break
        out += [oa_row(w, "ref-of:" + wid) for w in j["results"]]
        if len(j["results"]) < per_page:
            break
    return out


# ---------------------------------------------------------------- Crossref
def crossref(query, rows=40, flt=""):
    url = ("https://api.crossref.org/works?query.bibliographic=%s&rows=%d&select="
           "DOI,title,issued,type,container-title,is-referenced-by-count,abstract"
           % (q(query), rows))
    if flt:
        url += "&filter=" + flt
    j = getj(url)
    out = []
    for w in ((j or {}).get("message") or {}).get("items", []):
        y = ((w.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        out.append({"db": "crossref", "how": "kw:" + query, "id": "", "doi": w.get("DOI", ""),
                    "year": y or "", "type": w.get("type", ""), "lang": w.get("language", ""),
                    "title": " ".join(w.get("title") or [""]).replace("\n", " "),
                    "venue": " ".join(w.get("container-title") or [""]),
                    "cited_by": w.get("is-referenced-by-count", 0), "oa": "", "oa_url": "",
                    "abstract": re.sub("<[^>]+>", " ", w.get("abstract", ""))[:1500]})
    return out


# ---------------------------------------------------------------- arXiv
def arxiv(query, n=30):
    url = ("https://export.arxiv.org/api/query?search_query=%s&max_results=%d&sortBy=relevance"
           % (q(query), n))
    t = get(url)
    out = []
    if not t:
        return out
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(t)
    except Exception:
        return out
    for e in root.findall("a:entry", ns):
        out.append({"db": "arxiv", "how": "kw:" + query, "id": e.findtext("a:id", "", ns),
                    "doi": "", "year": (e.findtext("a:published", "", ns) or "")[:4],
                    "type": "preprint", "lang": "en",
                    "title": " ".join((e.findtext("a:title", "", ns) or "").split()),
                    "venue": "arXiv", "cited_by": "", "oa": "green",
                    "oa_url": e.findtext("a:id", "", ns),
                    "abstract": " ".join((e.findtext("a:summary", "", ns) or "").split())[:1500]})
    return out


# ---------------------------------------------------------------- data repositories
def zenodo(query, size=25, typ=""):
    url = "https://zenodo.org/api/records?q=%s&size=%d&sort=bestmatch" % (q(query), size)
    if typ:
        url += "&type=" + typ
    j = getj(url)
    out = []
    for h in ((j or {}).get("hits") or {}).get("hits", []):
        m = h.get("metadata", {})
        files = h.get("files") or []
        size_b = sum(f.get("size", 0) for f in files)
        out.append({"db": "zenodo", "how": "kw:" + query, "id": str(h.get("id")),
                    "doi": h.get("doi", ""), "year": (m.get("publication_date") or "")[:4],
                    "type": (m.get("resource_type") or {}).get("type", ""), "lang": "",
                    "title": (m.get("title") or "").replace("\n", " "),
                    "venue": "Zenodo; licence=%s; files=%d; bytes=%d" % (
                        (m.get("license") or {}).get("id", "?"), len(files), size_b),
                    "cited_by": "", "oa": m.get("access_right", ""),
                    "oa_url": (h.get("links") or {}).get("self_html", ""),
                    "abstract": re.sub("<[^>]+>", " ", m.get("description") or "")[:1500]})
    return out


def figshare(query, n=25, item_type=None):
    body = {"search_for": query, "page_size": n}
    if item_type:
        body["item_type"] = item_type  # 3 = dataset
    t = get("https://api.figshare.com/v2/articles/search", data=json.dumps(body),
            headers={"Content-Type": "application/json"})
    out = []
    try:
        j = json.loads(t) if t else []
    except Exception:
        j = []
    for h in j:
        out.append({"db": "figshare", "how": "kw:" + query, "id": str(h.get("id")),
                    "doi": h.get("doi", ""), "year": (h.get("published_date") or "")[:4],
                    "type": str(h.get("defined_type_name", "")), "lang": "",
                    "title": (h.get("title") or "").replace("\n", " "), "venue": "Figshare",
                    "cited_by": "", "oa": "", "oa_url": h.get("url_public_html", ""),
                    "abstract": ""})
    return out


def datacite(query, n=40, rtype="dataset"):
    url = "https://api.datacite.org/dois?query=%s&page%%5Bsize%%5D=%d" % (q(query), n)
    if rtype:
        url += "&resource-type-id=" + rtype
    j = getj(url)
    out = []
    for h in (j or {}).get("data", []):
        a = h.get("attributes", {})
        desc = " ".join(d.get("description", "") for d in a.get("descriptions") or [])
        rights = ";".join(r.get("rightsIdentifier", "") or r.get("rights", "")
                          for r in a.get("rightsList") or [])
        out.append({"db": "datacite", "how": "kw:" + query, "id": h.get("id", ""),
                    "doi": a.get("doi", ""), "year": a.get("publicationYear", ""),
                    "type": (a.get("types") or {}).get("resourceTypeGeneral", ""), "lang": "",
                    "title": " | ".join(t.get("title", "") for t in a.get("titles") or [])
                    .replace("\n", " "),
                    "venue": "%s; rights=%s; sizes=%s" % (a.get("publisher", ""), rights,
                                                          ",".join(a.get("sizes") or [])),
                    "cited_by": a.get("citationCount", ""), "oa": "", "oa_url": a.get("url", ""),
                    "abstract": re.sub("<[^>]+>", " ", desc)[:1500]})
    return out


def osti(query, n=25):
    j = getj("https://www.osti.gov/api/v1/records?q=%s&rows=%d" % (q(query), n))
    out = []
    for h in j or []:
        out.append({"db": "osti", "how": "kw:" + query, "id": str(h.get("osti_id")),
                    "doi": h.get("doi", ""), "year": (h.get("publication_date") or "")[:4],
                    "type": h.get("product_type", ""), "lang": "",
                    "title": (h.get("title") or "").replace("\n", " "),
                    "venue": h.get("journal_name") or h.get("publisher") or "",
                    "cited_by": "", "oa": "",
                    "oa_url": next((l.get("href") for l in h.get("links", [])
                                    if l.get("rel") == "fulltext"), ""),
                    "abstract": re.sub("<[^>]+>", " ", h.get("description") or "")[:1500]})
    return out


def hal(query, n=25):
    j = getj("https://api.archives-ouvertes.fr/search/?q=%s&rows=%d&wt=json&fl="
             "halId_s,title_s,publicationDateY_i,docType_s,doiId_s,abstract_s,fileMain_s,"
             "language_s" % (q(query), n))
    out = []
    for h in ((j or {}).get("response") or {}).get("docs", []):
        out.append({"db": "hal", "how": "kw:" + query, "id": h.get("halId_s", ""),
                    "doi": h.get("doiId_s", ""), "year": h.get("publicationDateY_i", ""),
                    "type": h.get("docType_s", ""), "lang": ",".join(h.get("language_s") or []),
                    "title": " | ".join(h.get("title_s") or []).replace("\n", " "),
                    "venue": "HAL", "cited_by": "", "oa": "green" if h.get("fileMain_s") else "",
                    "oa_url": h.get("fileMain_s", ""),
                    "abstract": " ".join(h.get("abstract_s") or [])[:1500]})
    return out


def jstage(query, n=30, field="text"):
    """J-STAGE search API (service=3). field: text (full text), article (title), abst."""
    t = get("https://api.jstage.jst.go.jp/searchapi/do?service=3&%s=%s&count=%d"
            % (field, q(query), n))
    out = []
    if not t:
        return out
    ns = {"a": "http://www.w3.org/2005/Atom",
          "p": "http://prismstandard.org/namespaces/basic/2.0/"}
    try:
        root = ET.fromstring(t.encode("utf-8"))
    except Exception:
        return out
    for e in root.findall("a:entry", ns):
        en = e.find("a:article_title/a:en", ns)
        ja = e.find("a:article_title/a:ja", ns)
        title = (en.text if en is not None and en.text else "") or (
            ja.text if ja is not None and ja.text else "")
        if en is not None and ja is not None and en.text and ja.text:
            title = en.text + " / " + ja.text
        ven = e.find("a:material_title/a:en", ns)
        link = e.find("a:article_link/a:en", ns)
        if link is None or not link.text:
            link = e.find("a:article_link/a:ja", ns)
        out.append({"db": "jstage", "how": "kw:" + query, "id": "",
                    "doi": e.findtext("p:doi", "", ns), "year": e.findtext("a:pubyear", "", ns),
                    "type": "article", "lang": "", "title": " ".join((title or "").split()),
                    "venue": ven.text if ven is not None and ven.text else "",
                    "cited_by": "", "oa": "", "oa_url": link.text if link is not None else "",
                    "abstract": ""})
    return out


def doaj(query, n=25):
    j = getj("https://doaj.org/api/search/articles/%s?pageSize=%d" % (q(query), n))
    out = []
    for h in (j or {}).get("results", []):
        b = h.get("bibjson", {})
        doi = next((i.get("id") for i in b.get("identifier", []) if i.get("type") == "doi"), "")
        out.append({"db": "doaj", "how": "kw:" + query, "id": h.get("id", ""), "doi": doi or "",
                    "year": b.get("year", ""), "type": "article", "lang": "",
                    "title": (b.get("title") or "").replace("\n", " "),
                    "venue": (b.get("journal") or {}).get("title", ""), "cited_by": "",
                    "oa": "gold",
                    "oa_url": next((l.get("url") for l in b.get("link", [])), ""),
                    "abstract": (b.get("abstract") or "")[:1500]})
    return out


# ---------------------------------------------------------------- output
FIELDS = ["db", "how", "id", "doi", "year", "type", "lang", "title", "venue", "cited_by", "oa",
          "oa_url", "abstract"]


def save(name, rows):
    p = os.path.join(RAW, name + ".csv")
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return p


def dedupe(rows):
    seen, out = {}, []
    for r in rows:
        k = (r.get("doi") or "").lower() or re.sub(r"\W+", "", (r.get("title") or "").lower())[:80]
        if not k:
            continue
        if k in seen:
            seen[k]["how"] += " ; " + r["how"]
            if not seen[k]["abstract"] and r["abstract"]:
                seen[k]["abstract"] = r["abstract"]
            continue
        seen[k] = dict(r)
        out.append(seen[k])
    return out


def score(r, must, good):
    """Crude on-subject score: every 'must' group needs one hit; 'good' terms add points."""
    t = (r.get("title", "") + " " + r.get("abstract", "")).lower()
    for grp in must:
        if not any(m in t for m in grp):
            return 0
    return 1 + sum(1 for g in good if g in t)


def report_calls():
    return {h: {"network": v[0], "cache": v[1], "errors": v[2]} for h, v in CALLS.items()}
