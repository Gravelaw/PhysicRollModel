"""Run the search plan of gaps.py. Usage: python3 run_gaps.py [gap-id ...]

Per gap it writes raw/<gap>_all.csv (every result, deduplicated, with an on-subject score),
raw/<gap>_top.txt (the highest-scored titles for screening by a reader) and one line into
raw/_stats.json (counts per data base, share on subject by the crude score, calls).
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lit  # noqa: E402
from gaps import GAPS  # noqa: E402

STATS = os.path.join(lit.RAW, "_stats.json")


def run(gid, g):
    t0 = time.time()
    rows = []
    per_db = {}

    def add(db, rs):
        per_db[db] = per_db.get(db, 0) + len(rs)
        rows.extend(rs)

    for qu in g.get("oa", []):
        add("openalex_kw", lit.openalex(qu, mode="ta", per_page=50, pages=1))
        if all(ord(c) < 128 for c in qu):
            add("openalex_full", lit.openalex(qu, mode="full", per_page=25, pages=1,
                                               how="full:" + qu))
    for qu in g.get("cr", []):
        add("crossref", lit.crossref(qu, rows=40))
    for qu in g.get("ax", []):
        add("arxiv", lit.arxiv(qu, n=30))
    for qu in g.get("js", []):
        add("jstage", lit.jstage(qu, n=30, field="text"))
    for qu in g.get("oa", [])[:2]:
        if all(ord(c) < 128 for c in qu):
            add("osti", lit.osti(qu, n=15))
            short = " ".join(qu.replace(" OR ", " ").split()[:4])
            add("hal", lit.hal(short, n=15))
            add("doaj", lit.doaj(short, n=15))
    for qu in g.get("data", []):
        add("zenodo", lit.zenodo(qu, size=25))
        add("figshare", lit.figshare(qu, n=25))
        add("datacite", lit.datacite(qu, n=40, rtype="dataset"))
    seed_ids = []
    for s in g.get("seeds", []):
        w = lit.openalex_work(s)
        if not w or not w.get("id"):
            per_db.setdefault("seed_not_in_openalex", 0)
            per_db["seed_not_in_openalex"] += 1
            continue
        wid = w["id"].rsplit("/", 1)[-1]
        seed_ids.append(wid)
        add("openalex_citing", lit.openalex_citing(wid))
        add("openalex_refs", lit.openalex_refs(wid))
    n_raw = len(rows)
    rows = lit.dedupe(rows)
    for r in rows:
        r["score"] = lit.score(r, g["must"], g["good"])
    # second citation step: works citing the three best-scored first-step citers
    step1 = sorted([r for r in rows if r["db"] == "openalex" and "cites:" in r["how"]
                    and r["score"] > 1], key=lambda r: -r["score"])[:3]
    extra = []
    for r in step1:
        rs = lit.openalex_citing(r["id"], pages=1)
        per_db["openalex_citing_step2"] = per_db.get("openalex_citing_step2", 0) + len(rs)
        extra += rs
    if extra:
        rows = lit.dedupe(rows + extra)
        for r in rows:
            r["score"] = lit.score(r, g["must"], g["good"])
    rows.sort(key=lambda r: (-r["score"], -(int(r["cited_by"]) if str(r["cited_by"]).isdigit()
                                           else 0)))
    lit.FIELDS_SAVED = lit.FIELDS
    p = os.path.join(lit.RAW, gid + "_all.csv")
    import csv
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["score"] + lit.FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    on = [r for r in rows if r["score"] > 0]
    with open(os.path.join(lit.RAW, gid + "_top.txt"), "w", encoding="utf-8") as f:
        for r in on[:120]:
            f.write("%d | %s | %s | %s | %s | %s | oa=%s | %s\n" % (
                r["score"], r["db"], r["year"], r["id"] or r["doi"], r["title"][:160],
                r["venue"][:50], r["oa"], r["how"][:60]))
    st = {"gap": gid, "raw_results": n_raw, "unique": len(rows), "on_subject_by_score": len(on),
          "share_on_subject": round(len(on) / max(1, len(rows)), 3), "per_db": per_db,
          "seeds_resolved": seed_ids, "seconds": round(time.time() - t0, 1),
          "calls": lit.report_calls()}
    return st


def main():
    ids = sys.argv[1:] or list(GAPS)
    stats = {}
    if os.path.exists(STATS):
        stats = json.load(open(STATS))
    for gid in ids:
        st = run(gid, GAPS[gid])
        stats[gid] = st
        json.dump(stats, open(STATS, "w"), indent=1)
        print(gid, st["raw_results"], st["unique"], st["on_subject_by_score"], st["seconds"],
              st["per_db"], flush=True)


if __name__ == "__main__":
    main()
