"""SPEC26 a06: cost of the back-out on the reduced half-space foil model (model_options.bite_model
'half_space'), F2 and F1 of the demo route: identity and wall time (the cache warm-starts each
solve from the nearest stored one, so the order of solves can matter: two starts compared)."""
import json, time, sys
from p26common import *
from backout import friction_from_force
case = demo_case()
out = []
for lab, sub in route_passes(case):
    name = lab.split()[0]
    if name not in ('F1', 'F2'):
        continue
    s = Solver(sub, 'half_space', bd._BiteCache(sub))
    t0 = time.perf_counter(); F0 = s(0.03)['force_n']; t1 = time.perf_counter() - t0
    s2 = Solver(sub, 'half_space', bd._BiteCache(sub))
    t0 = time.perf_counter()
    r = friction_from_force(lambda mu: s2(mu)['force_n'], F0)
    dt = time.perf_counter() - t0
    row = {'pass': name, 'force_kn': F0 / 1e3, 'one_solve_s': round(t1, 2), 'backout': r,
           'rel_err': None if r.get('mu') is None else r['mu'] / 0.03 - 1, 'wall_s': round(dt, 1)}
    out.append(row); print(json.dumps(row, default=str)); sys.stdout.flush()
json.dump(out, open('a06_halfspace.json', 'w'), indent=1, default=str)
