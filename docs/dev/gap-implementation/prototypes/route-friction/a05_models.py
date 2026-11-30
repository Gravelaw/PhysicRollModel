"""SPEC26 a05: which roll-gap model a pass's back-out runs on under model_options.bite_model
'auto' (Hitchcock, the experimental mattress model when Hitchcock rejects). Per pass of S1..F2:
which frictions each model accepts on a 13-point scan, and the back-out of the force at the
entered friction (as computed by the engine's own model) through the other model, so the model
dependence of a backed-out friction is visible."""
import json, math, sys
from p26common import *
from backout import friction_from_force, BRACKET, N_SCAN

case = demo_case()
lo, hi = (math.log(x) for x in BRACKET)
grid = [math.exp(lo + (hi - lo) * i / (N_SCAN - 1)) for i in range(N_SCAN)]
out = []
for lab, sub in route_passes(case):
    name = lab.split()[0]
    cache = bd._BiteCache(sub)
    op, model = model_of(sub, cache)
    mu0 = sub['pass']['friction_coefficient']
    F0 = Solver(sub, model, cache)(mu0)['force_n']
    row = {'pass': name, 'engine_model': model, 'grid': [round(g, 5) for g in grid]}
    for m in ('hitchcock', 'mattress'):
        s = Solver(sub, m, bd._BiteCache(sub))
        acc = []
        for g in grid:
            try:
                s(g); acc.append(1)
            except ValueError:
                acc.append(0)
        row[m + '_accepts'] = acc
        r = friction_from_force(lambda mu: s(mu)['force_n'], F0)
        row[m + '_backout'] = {k: r.get(k) for k in ('status', 'mu', 'edge_mu')}
    out.append(row)
    print(json.dumps(row)); sys.stdout.flush()
json.dump(out, open('a05_models.json', 'w'), indent=1)
