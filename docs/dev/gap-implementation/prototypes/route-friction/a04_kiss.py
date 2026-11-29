"""SPEC26 a04: the work rolls touching outside the strip (F2, F1 of the demo route). The plant's
force reading is the screw load P = strip force + kiss force (bending 0 in the demo; with
bending reacted in the backup chock the bender does not enter P, band_roll_stack/roll_stack
item (D)). Lean set-up states of the sub-case at the entered friction and at the friction that
the naive back-out (P taken as the roll-gap force) gives: strip, kiss and screw load per level,
so that dK/d ln(mu) at a held centre gauge, and the one-correction back-out
mu_1 = backout(P - K(mu_naive)) can be judged. Wall time per lean state."""
import json, math, time, sys
from p26common import *
from backout import friction_from_force

case = demo_case()
out = []
for lab, sub in route_passes(case):
    name = lab.split()[0]
    if name not in ('F1', 'F2'):
        continue
    cache = bd._BiteCache(sub)
    op, model = model_of(sub, cache)
    s = Solver(sub, model, cache)
    mu0 = sub['pass']['friction_coefficient']

    def lean(mu):
        c = json.loads(json.dumps(sub)); c['pass']['friction_coefficient'] = mu
        t0 = time.perf_counter()
        r = bd.diagnose(c, path='setup', lean=True)
        dt = time.perf_counter() - t0
        lv = {k: {q: v['base'].get(q) for q in ('screw_load_n', 'strip_force_n', 'kiss_force_n')}
              for k, v in r['width']['roll_stack']['levels'].items() if v.get('base')}
        return {'mu': mu, 'bite_force_n': r['bite']['separating_force_n'], 'levels': lv,
                'wall_s': round(dt, 1)}
    a = lean(mu0)
    P = a['levels']['pointwise']['screw_load_n']
    naive = friction_from_force(lambda mu: s(mu)['force_n'], P)
    b = lean(naive['mu'])
    Ka = a['levels']['pointwise']['kiss_force_n']; Kb = b['levels']['pointwise']['kiss_force_n']
    dK = (Kb - Ka) / math.log(naive['mu'] / mu0)
    corr1 = friction_from_force(lambda mu: s(mu)['force_n'], P - Kb)
    corr0 = friction_from_force(lambda mu: s(mu)['force_n'], P - Ka)
    row = {'pass': name, 'model': model, 'at_entered': a, 'P_pointwise_n': P,
           'naive_mu': naive['mu'], 'at_naive': b,
           'dkiss_dln_mu_n': dK, 'dstrip_dln_mu_n': (b['levels']['pointwise']['strip_force_n']
                                                    - a['levels']['pointwise']['strip_force_n'])
           / math.log(naive['mu'] / mu0),
           'one_correction_mu (P - K at naive)': corr1.get('mu'),
           'rel_err_one_correction': corr1['mu'] / mu0 - 1,
           'exact_kiss_backout_mu (P - K at entered)': corr0.get('mu')}
    out.append(row)
    print(json.dumps(row, default=str)); sys.stdout.flush()
json.dump(out, open('a04_kiss.json', 'w'), indent=1, default=str)
