"""SPEC26 a07: identity at frictions that are NOT scan points (the scan of backout.py contains
0.03 exactly, so a01/a02's identity at the demo's 0.03 is trivially met). Per pass, frictions
0.0237 and 0.0371 (inside every model's accepted window, a05) forward-solved, backed out at the
tolerance 1e-6 in ln F and at 1e-7 (L13: tolerance tightened tenfold); the largest difference
sets the identity test's tolerance."""
import json, sys
import backout
from p26common import *
case = demo_case()
out = []
for lab, sub in route_passes(case):
    name = lab.split()[0]
    cache = bd._BiteCache(sub)
    op, model = model_of(sub, cache)
    for mu_t in (0.0237, 0.0371):
        s = Solver(sub, model, bd._BiteCache(sub))
        try:
            F = s(mu_t)['force_n']
        except ValueError as e:
            out.append({'pass': name, 'mu_true': mu_t, 'rejected': str(e)[:80]}); continue
        res = {}
        for tol in (1e-6, 1e-7):
            backout.TOL = tol
            s2 = Solver(sub, model, bd._BiteCache(sub))
            r = backout.friction_from_force(lambda mu: s2(mu)['force_n'], F)
            res[str(tol)] = {'status': r['status'], 'rel_err': None if r.get('mu') is None
                             else r['mu'] / mu_t - 1, 'solves': r['solves']}
        backout.TOL = 1e-6
        row = {'pass': name, 'model': model, 'mu_true': mu_t, **res}
        out.append(row); print(json.dumps(row)); sys.stdout.flush()
json.dump(out, open('a07_identity_offgrid.json', 'w'), indent=1)
