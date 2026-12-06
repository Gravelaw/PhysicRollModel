"""Merge raw hits (extract.py) with the hand specs (spec*.py) into records.

    python3.12 classify.py check [spec_module ...]   # print resolved code lines for review
    python3.12 classify.py build                      # write records.json

Records: one per distinct hit text (exact duplicates merged; doc lines listed). The code location
of each record is resolved from the spec's (file, regex, within) entries with codemap.find; a
spec entry that resolves to no line is an error (printed)."""
import glob
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import codemap  # noqa: E402


def load_specs(mods=None):
    spec = {}
    mods = mods or sorted(os.path.basename(p)[:-3] for p in glob.glob(HERE + '/spec*.py'))
    for m in mods:
        s = importlib.import_module(m).SPEC
        dup = set(spec) & set(s)
        assert not dup, (m, dup)
        spec.update(s)
    return spec


def resolve(entry):
    kind, locs, note = entry[:3]
    out = []
    for loc in locs:
        f, rx, within = loc[:3]
        hits = codemap.find(f, rx, within)
        out.append({'file': f, 'regex': rx, 'within': within,
                    'lines': [h[0] for h in hits],
                    'functions': sorted({(h[1][0], h[1][1], h[1][2]) for h in hits})})
    return out


def check(mods):
    spec = load_specs(mods)
    hits = {h['hit']: h for h in json.load(open(HERE + '/raw_hits.json'))}
    for k in sorted(spec):
        kind, locs, note = spec[k][:3]
        print(f"#{k} L{hits[k]['line']} [{kind}] {hits[k]['text'][:90]}")
        for r in resolve(spec[k]):
            if not r['lines']:
                print('   !!! NO MATCH', r['file'], r['regex'])
            for ln in r['lines'][:3]:
                fn = codemap.enclosing(r['file'], ln)
                print(f"   {fn[0]} | {codemap.snippet(r['file'], ln).strip()[:150]}")
            if len(r['lines']) > 3:
                print(f"   ... {len(r['lines'])} matches")


def build():
    spec = load_specs()
    raw = json.load(open(HERE + '/raw_hits.json'))
    missing = [h['hit'] for h in raw if h['hit'] not in spec]
    by_text = {}
    order = []
    for h in raw:
        t = h['text']
        if t not in by_text:
            by_text[t] = []
            order.append(t)
        by_text[t].append(h)
    recs = []
    for i, t in enumerate(order, 1):
        hs = by_text[t]
        first = hs[0]
        # the spec of the first occurrence carries the record; others must agree in kind
        ent = spec.get(first['hit'])
        if ent is None:
            ent = next((spec[h['hit']] for h in hs if h['hit'] in spec), None)
        kind, locs, note = ent[:3]
        extra = ent[3] if len(ent) > 3 else {}
        code = resolve(ent)
        recs.append({'id': f'EQ-{i:03d}', 'hits': [h['hit'] for h in hs],
                     'doc_lines': sorted({h['line'] for h in hs}), 'section': first['section'],
                     'source': first['source'], 'formula': t, 'kind': kind, 'note': note,
                     'code': code, **extra})
    json.dump(recs, open(HERE + '/records.json', 'w'), indent=1, ensure_ascii=False)
    print('records', len(recs), 'hits without spec', missing[:20], len(missing))
    bad = [(r['id'], c['file'], c['regex']) for r in recs for c in r['code'] if not c['lines']]
    print('unresolved code entries', bad)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check(sys.argv[2:] or None)
    else:
        build()
