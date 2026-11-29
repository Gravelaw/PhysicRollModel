"""SPEC26 a02: the back-out of backout.py on S1..F2 of the demo route: identity, flow stress off
by -10/-5/+5/+10 %, force off by -2/+2 %, the reach (force at the edges the model accepts), the
measured screw load of F1 and F2 (strip plus roll-contact force of the committed set-up demo)
taken as the roll-gap force; solves and wall seconds per back-out."""
import json, math, time, sys
from p26common import *
from backout import friction_from_force

case = demo_case()
demo = json.load(open('setup_demo_HEAD.json'))
kiss_pw = {'F1': 54428.7830858011, 'F2': 506605.4645419513}   # pointwise level, committed demo
out = []
for lab, sub in route_passes(case):
    name = lab.split()[0]
    cache = bd._BiteCache(sub)
    op, model = model_of(sub, cache)
    mu0 = sub['pass']['friction_coefficient']
    s = Solver(sub, model, cache)
    F0 = s(mu0)['force_n']
    row = {'pass': name, 'model': model, 'force_kn': F0 / 1e3}

    def run(F, ys=1.0):
        c2 = bd._BiteCache(sub); s2 = Solver(sub, model, c2)
        t0 = time.perf_counter()
        r = friction_from_force(lambda mu: s2(mu, ys)['force_n'], F)
        r['wall_s'] = round(time.perf_counter() - t0, 3)
        if r.get('mu') is not None:
            r['rel_change'] = r['mu'] / mu0 - 1
        return r
    row['identity'] = run(F0)
    row['sens'] = {k: run(F0 * fs, ys) for k, ys, fs in (
        ('Y-10%', 0.90, 1), ('Y-5%', 0.95, 1), ('Y+5%', 1.05, 1), ('Y+10%', 1.10, 1),
        ('F-2%', 1, 0.98), ('F+2%', 1, 1.02))}
    row['reach_high'] = run(F0 * 100)
    row['reach_low'] = run(F0 / 100)
    if name in kiss_pw:
        row['screw_load_as_gap_force'] = run(F0 + kiss_pw[name])
        row['kiss_kn'] = kiss_pw[name] / 1e3
    out.append(row)
    print(json.dumps(row, default=str)); sys.stdout.flush()
json.dump(out, open('a02_robust.json', 'w'), indent=1, default=str)
