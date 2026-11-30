"""SPEC26 a01: per pass of the demo route S1..F2, forward-solve the force at the entered friction
and flow stress, take it as 'measured' and back the friction out with the repository's own
secant (band_process._secant_force), from two starts; then the back-out with the flow stress off
by -10, -5, +5, +10 % and the force off by -2, +2 %; the force reachable over the
identification bracket; the load exponent; solves and wall time."""
import math, sys, time, json
from p26common import *

case = demo_case()
out = []
for lab, sub in route_passes(case):
    cache = bd._BiteCache(sub)
    op, model = model_of(sub, cache)
    s = Solver(sub, model, cache)
    mu_true = sub['pass']['friction_coefficient']
    st0 = s(mu_true)
    F0 = st0['force_n']
    row = {'pass': lab.split()[0], 'bite_model_of_pass': bd.bw.bite_model_name(op),
           'solve_model': model, 'exit_um': sub['pass']['exit_thickness_m'] * 1e6,
           'flow_stress_mpa': sub['pass']['mean_flow_stress_pa'] / 1e6,
           'mu_entered': mu_true, 'force_kn': F0 / 1e3,
           'slip': st0['forward_slip_fraction'], 'flags': st0['flags']}
    # identity from two starts (fresh cache each, so no cached root is reused)
    for start in (0.05, 0.01):
        c2 = bd._BiteCache(sub); s2 = Solver(sub, model, c2)
        t0 = time.perf_counter()
        r = bproc._secant_force(bproc._Solver(s2), start, F0)
        dt = time.perf_counter() - t0
        row[f'identity_start_{start}'] = {'status': r['status'], 'mu': r['value'],
                                          'rel_err': None if r['value'] is None else
                                          r['value'] / mu_true - 1,
                                          'solves': r.get('solves'), 'wall_s': round(dt, 3),
                                          'reason': r.get('reason')}
    # sensitivity: flow stress and force errors (start 0.05)
    sens = {}
    for name, ys, fs in (('Y-10%', 0.90, 1.0), ('Y-5%', 0.95, 1.0), ('Y+5%', 1.05, 1.0),
                         ('Y+10%', 1.10, 1.0), ('F-2%', 1.0, 0.98), ('F+2%', 1.0, 1.02)):
        c2 = bd._BiteCache(sub); s2 = Solver(sub, model, c2)
        sol = bproc._Solver(lambda mu, y=1.0, s2=s2, ys=ys: s2(mu, ys * y))
        r = bproc._secant_force(sol, 0.05, F0 * fs)
        sens[name] = {'status': r['status'], 'mu': r['value'],
                      'rel_change': None if r['value'] is None else r['value'] / mu_true - 1,
                      'reason': r.get('reason')}
    row['sensitivity'] = sens
    # load exponent at the entered friction
    ex = bproc.friction_exponents(bproc._Solver(s), mu_true)
    row['load_exponent_in_friction'] = ex['load_exponent_in_friction']
    row['slip_exponent_in_friction'] = ex['slip_exponent_in_friction']
    # flow-stress exponent of force
    a, b = s(mu_true, 0.99), s(mu_true, 1.01)
    row['load_exponent_in_flow_stress'] = (math.log(b['force_n'] / a['force_n'])
                                           / math.log(1.01 / 0.99))
    # reach: force over a scan of the bracket
    scan = []
    for mu in (0.003, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.3):
        try:
            v = s(mu)['force_n'] / F0
            scan.append((mu, round(v, 4)))
        except ValueError as e:
            scan.append((mu, 'REJECTED: ' + str(e)[:110]))
    row['force_ratio_scan'] = scan
    out.append(row)
    print(json.dumps(row, indent=1, default=str)); sys.stdout.flush()
json.dump(out, open('a01_backout.json', 'w'), indent=1, default=str)
