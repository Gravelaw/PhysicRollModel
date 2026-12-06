"""Step 3: which runs executed the statements of each record.

    python3.12 exec_analysis.py            # writes exec.json

A code entry of a record is the set of statements its regex matched (codemap.statement of each
matched line; a matched ``def`` line stands for the function's first executable statement).
A statement counts as executed in a run when any line of its own header range
(``lineno .. end_lineno``, or up to the first body line for a compound statement) is in the
run's trace. An entry is executed when any of its statements ran (several statements of one
regex are alternative implementations, e.g. the half and the full roll-stack model). A record
is executed in a run when any entry ran; ``partial`` lists the entries that did not.
"""
import ast
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import codemap  # noqa: E402


def stmt_ranges(f, lines):
    out = []
    for ln in lines:
        n = codemap.statement(f, ln)
        if n is None:                       # a def line: its first executable statement
            fn = [x for x in ast.walk(ast.parse(open(codemap.PKG + f).read()))
                  if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.lineno == ln]
            body = fn[0].body
            if isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None),
                                                            ast.Constant):
                body = body[1:]
            n = body[0]
        hi = n.end_lineno
        if hasattr(n, 'body') and isinstance(n.body, list) and n.body:
            hi = n.body[0].lineno - 1
        out.append((n.lineno, max(n.lineno, hi)))
    return sorted(set(out))


def load_traces():
    tr = {}
    for p in glob.glob(HERE + '/traces/*.lines.json'):
        name = os.path.basename(p)[:-len('.lines.json')]
        tr[name] = {f: set(v) for f, v in json.load(open(p)).items()}
    return tr


def main():
    recs = json.load(open(HERE + '/records.json'))
    tr = load_traces()
    out = {}
    for r in recs:
        if r['kind'] in ('not_an_equation',) or not r['code']:
            continue
        entries = []
        for c in r['code']:
            rng = stmt_ranges(c['file'], c['lines'])
            ran = sorted(run for run, t in tr.items()
                         if any(any(x in t.get(c['file'], ()) for x in range(a, b + 1))
                                for a, b in rng))
            entries.append({'file': c['file'], 'statements': rng, 'runs': ran})
        runs = sorted(set().union(*[set(e['runs']) for e in entries]))
        out[r['id']] = {'entries': entries, 'runs': runs,
                        'partial': {run: [i for i, e in enumerate(entries) if run not in e['runs']]
                                    for run in runs if any(run not in e['runs'] for e in entries)}}
    json.dump(out, open(HERE + '/exec.json', 'w'), indent=1)
    print('records with code', len(out), 'traces', len(tr))


if __name__ == '__main__':
    main()
