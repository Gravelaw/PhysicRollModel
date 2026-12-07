"""Write one results file per gap family and the per-gap fragment of the note."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from results_data import FAMILIES, R, SOURCES
from gaps import GAPS
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
st = json.load(open(os.path.join(BASE, "raw", "_stats.json")))
r2 = json.load(open(os.path.join(BASE, "raw", "_stats_round2.json")))
WORD = {"closed": "**closed**", "narrowed": "**narrowed**", "open": "**still open**"}


def searched(gid):
    s = st[gid]; g = GAPS[gid]; d = s["per_db"]
    oa = d.get("openalex_kw", 0) + d.get("openalex_full", 0)
    cit = d.get("openalex_citing", 0) + d.get("openalex_refs", 0) + d.get("openalex_citing_step2", 0)
    parts = ["OpenAlex keyword %d (%d queries)" % (oa, len(g["oa"])), "Crossref %d" % d.get("crossref", 0)]
    if cit: parts.append("citations both ways from %d seeds %d" % (len(s["seeds_resolved"]), cit))
    for k, n in (("jstage", "J-STAGE"), ("arxiv", "arXiv"), ("osti", "OSTI"), ("hal", "HAL"), ("doaj", "DOAJ"),
                 ("zenodo", "Zenodo"), ("figshare", "Figshare"), ("datacite", "DataCite")):
        if k in d: parts.append("%s %d" % (n, d[k]))
    t = "Results returned: " + "; ".join(parts) + ". %d unique records, %d passed the keyword screen and their titles were read (the top 120 by score where there were more)." % (s["unique"], s["on_subject_by_score"])
    if gid in r2:
        t += " Second round (OpenAlex and Crossref, targeted): %d unique, %d passed the screen." % (r2[gid]["unique"], r2[gid]["on_subject"])
    return t


def block(gid, level="###"):
    r = R[gid]
    o = ["%s %s. %s: %s" % (level, gid, r["title"], WORD[r["status"]]), ""]
    for f in r["found"]:
        o.append("- " + f)
    o += ["", "Still missing: " + r["missing"], "", "Use in the tool: " + r["use"], "",
          searched(gid) + " Terms: `raw/%s_all.csv`, column `how`; plan in `harness/gaps.py`." % gid, ""]
    return "\n".join(o)


counts = {}
for code, name, ids in FAMILIES:
    c = {"closed": 0, "narrowed": 0, "open": 0}
    for i in ids: c[R[i]["status"]] += 1
    counts[code] = (name, len(ids), c)
    txt = ["# Second literature pass, results for family %s: %s" % (code, name), "",
           "Working file of `literature-second-pass.md`. Read tags: FT full text read, EX extract or part, AB abstract only, REC data-base record or agent digest only, CIT seen as a citation, `[computed]`, `[derived]`. Source ids with `L2-` are new and listed in the note; other ids are the repository's.", ""]
    for i in ids: txt.append(block(i, "##"))
    open(os.path.join(BASE, "results-%s.md" % code), "w", encoding="utf-8").write("\n".join(txt))

frag = []
for code, name, ids in FAMILIES:
    frag.append("### %s. %s\n" % (code, name))
    for i in ids: frag.append(block(i, "####"))
open(os.path.join(BASE, "raw", "_note_per_gap.md"), "w", encoding="utf-8").write("\n".join(frag))
tab = ["| Family | Gaps | Closed | Narrowed | Still open |", "|---|---|---|---|---|"]
tot = [0, 0, 0, 0]
for code, (name, n, c) in counts.items():
    tab.append("| %s. %s | %d | %d | %d | %d |" % (code, name, n, c["closed"], c["narrowed"], c["open"]))
    tot = [tot[0] + n, tot[1] + c["closed"], tot[2] + c["narrowed"], tot[3] + c["open"]]
tab.append("| **All** | **%d** | **%d** | **%d** | **%d** |" % tuple(tot))
open(os.path.join(BASE, "raw", "_note_counts.md"), "w", encoding="utf-8").write("\n".join(tab))
src = ["| id | Citation | DOI or record | Where read | Level |", "|---|---|---|---|---|"]
for s in SOURCES: src.append("| %s | %s | %s | %s | %s |" % s)
open(os.path.join(BASE, "raw", "_note_sources.md"), "w", encoding="utf-8").write("\n".join(src))
print("\n".join(tab))
