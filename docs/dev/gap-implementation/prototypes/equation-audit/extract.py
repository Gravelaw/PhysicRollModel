"""Reproducible extraction of formula candidates from docs/band-diagnosis.md.

Rule
----
* Fenced code blocks (``` ... ```): every non-empty line that contains a relation
  marker (=, ≈, ∝, <, >, ≤, ≥, ->, "integral", "Int ") counts as one hit.
* Outside fenced blocks: every inline code span `...` that contains one of the
  same relation markers counts as one hit.
* Each hit records: doc line, the nearest heading above it, source (fenced or
  inline) and the text. A second, stricter "formula-like" flag excludes spans
  that are obviously not relations (shell commands, file-name placeholders
  <...>, dotted JSON paths, Python calls with keyword arguments, HTML tags).
  The stricter flag only reproduces the slide's style of count; the hand
  classification (classify.py) is what decides the kind.

Usage: python3.12 extract.py /home/user/PhysicRollModel/docs/band-diagnosis.md raw_hits.json
"""
import json
import re
import sys

REL = re.compile(r"=|≈|∝|<|>|≤|≥|->|\bintegral\b|\bInt ")


def formula_like(s):
    t = s.strip()
    if t.startswith("python ") or t.startswith("cp "):
        return False
    if re.search(r"<[a-z_\-]+>", t):          # placeholder like <slug>, <level>
        return False
    if re.fullmatch(r"<[^>]+>", t):           # html tag
        return False
    if re.search(r"\.json|\.html", t):
        return False
    if re.search(r"\w\(.*\w+=", t) and "=" not in t.split("(")[0]:   # call with kwargs
        return False
    if t.startswith("if __name__"):
        return False
    if re.fullmatch(r"[A-Z_]+=\S+", t):       # ENV=1
        return False
    if t.startswith("{"):
        return False
    return True


def main(doc, out):
    lines = open(doc, encoding="utf-8").read().split("\n")
    heading = ""
    infence = False
    hits = []
    for i, line in enumerate(lines, 1):
        if line.startswith("```"):
            infence = not infence
            continue
        if not infence and line.startswith("#"):
            heading = line.lstrip("#").strip()
            continue
        if infence:
            if line.strip() and REL.search(line):
                hits.append({"line": i, "section": heading, "source": "fenced",
                             "text": line.strip(),
                             "formula_like": formula_like(line.strip())})
            continue
        for m in re.finditer(r"`([^`]+)`", line):
            s = m.group(1)
            if REL.search(s):
                hits.append({"line": i, "section": heading, "source": "inline",
                             "text": s.strip(), "formula_like": formula_like(s)})
    for k, h in enumerate(hits, 1):
        h["hit"] = k
    # Inline spans that wrap over a line break (Markdown allows it): found on the joined
    # paragraph text and appended after the single-line hits, so earlier hit numbers stay.
    heading, infence, para, start = "", False, [], None
    extra = []

    def flush(para, start, heading):
        text = "\n".join(para)
        for m in re.finditer(r"`([^`]+)`", text):
            span = m.group(1)
            if "\n" in span and REL.search(span):
                ln = start + text[:m.start()].count("\n")
                flat = " ".join(x.strip() for x in span.split("\n"))
                extra.append({"line": ln, "section": heading, "source": "inline_wrapped",
                              "text": flat, "formula_like": formula_like(flat)})
    for i, line in enumerate(lines, 1):
        if line.startswith("```"):
            if para:
                flush(para, start, heading)
            para, start = [], None
            infence = not infence
            continue
        if infence:
            continue
        if line.startswith("#") or not line.strip():
            if para:
                flush(para, start, heading)
            para, start = [], None
            if line.startswith("#"):
                heading = line.lstrip("#").strip()
            continue
        if start is None:
            start = i
        para.append(line)
    if para:
        flush(para, start, heading)
    for k, h in enumerate(extra, len(hits) + 1):
        h["hit"] = k
    hits += extra
    json.dump(hits, open(out, "w"), indent=1, ensure_ascii=False)
    fen = [h for h in hits if h["source"] == "fenced"]
    inl = [h for h in hits if h["source"] in ("inline", "inline_wrapped")]
    print("inline hits wrapped over a line break:", len(extra))
    print("fenced hits:", len(fen), " formula-like:", sum(h["formula_like"] for h in fen))
    print("inline hits:", len(inl), " formula-like:", sum(h["formula_like"] for h in inl),
          " distinct formula-like:", len({h["text"] for h in inl if h["formula_like"]}))
    print("total hits:", len(hits), " distinct texts:", len({h["text"] for h in hits}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
