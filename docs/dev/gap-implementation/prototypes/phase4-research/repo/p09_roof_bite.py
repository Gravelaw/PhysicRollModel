"""The roof at roll-gap level: mixed differences from re-solved nominal states.

For two inputs x, y with relative steps s:  M_xy = [f(++) - f(+-) - f(-+) + f(--)] / (4 s^2 f0)
(the cross elasticity: per cent change of the x-elasticity per per cent of y, times E_x... in
plain words, how much a 1 % move of y changes the effect of a 1 % move of x, in per cent of f0).
Beside it E_x*E_y: for a pure power law f = c x^a y^b the mixed term equals E_x*E_y, so the
difference M_xy - E_x*E_y is the interaction beyond a product of powers.
Outputs: separating force at the product gauge; exit gauge at constant screw position (open
gap, gaugemeter with the stand's mill modulus).
usage: python3 p09_roof_bite.py F1|F2
"""
import itertools, json, os, sys
from p4common import base_case, OUT
from p4bite import Mill, secant

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
m = Mill(base_case(CP, ()))
s0 = m.src()
st0 = m.state(s0)
model = {'hitchcock': 'hitchcock', 'experimental_mattress': 'mattress'}[st0['model']]
F0, h10, M = st0['force_n'], s0['exit_thickness_m'], m.mill_modulus
S0 = h10 - F0 / M
INPUTS = ['exit_thickness_m', 'entry_thickness_m', 'entry_tension_pa', 'exit_tension_pa',
          'friction_coefficient', 'mean_flow_stress_pa', 'work_roll_radius_m']
STEP = 0.03


def force(ov):
    return m.state(dict(s0, **ov), model)['force_n']


def gauge(ov):
    ov = {k: v for k, v in ov.items() if k != 'exit_thickness_m'}
    return secant(lambda h: M * (h - S0) - force(dict(ov, exit_thickness_m=h)), h10, h10 * 1.002)


def base_of(k):
    return s0.get(k, m.p.get(k))


out = {'case_pass': CP, 'step': STEP, 'F0_n': F0, 'pairs': []}
single = {}
for k in INPUTS:
    x = base_of(k)
    fp, fm = force({k: x * (1 + STEP)}), force({k: x * (1 - STEP)})
    e_f = (fp - fm) / (2 * STEP * F0)
    c_f = (fp - 2 * F0 + fm) / (STEP ** 2 * F0)
    if k != 'exit_thickness_m':
        gp, gm = gauge({k: x * (1 + STEP)}), gauge({k: x * (1 - STEP)})
        e_g = (gp - gm) / (2 * STEP * h10)
    else:
        e_g = None
    single[k] = (e_f, e_g, c_f)
    print(f'{k:22s} E(force) {e_f:+8.3f}  curvature d2F/dlnx2 /F0 {c_f:+8.2f}  E(gauge at constant gap) {e_g if e_g is None else round(e_g, 4)}', flush=True)
out['single'] = {k: {'E_force': v[0], 'E_gauge_constant_gap': v[1], 'second_difference_force': v[2]} for k, v in single.items()}
for a, b in itertools.combinations(INPUTS, 2):
    xa, xb = base_of(a), base_of(b)
    f = {}
    g = {}
    try:
        for sa in (+1, -1):
            for sb in (+1, -1):
                ov = {a: xa * (1 + sa * STEP), b: xb * (1 + sb * STEP)}
                f[sa, sb] = force(ov)
                if a != 'exit_thickness_m':
                    g[sa, sb] = gauge(ov)
    except ValueError as exc:
        out['pairs'].append({'x': a, 'y': b, 'status': 'FAILED', 'reason': str(exc)[:160]})
        print(a, b, 'FAILED', exc)
        continue
    mf = (f[1, 1] - f[1, -1] - f[-1, 1] + f[-1, -1]) / (4 * STEP ** 2 * F0)
    row = {'x': a, 'y': b, 'status': 'OK', 'mixed_force': mf, 'product_force': single[a][0] * single[b][0]}
    if g:
        mg = (g[1, 1] - g[1, -1] - g[-1, 1] + g[-1, -1]) / (4 * STEP ** 2 * h10)
        row.update(mixed_gauge=mg, product_gauge=single[a][1] * single[b][1])
    out['pairs'].append(row)
    print(f'{a:20s} x {b:20s} force: mixed {mf:+8.3f} product {row["product_force"]:+8.3f}'
          + (f'   gauge: mixed {row["mixed_gauge"]:+8.4f} product {row["product_gauge"]:+8.4f}' if g else ''), flush=True)
out['solves'] = m.solves
json.dump(out, open(os.path.join(OUT, f'p09_roof_{CP}.json'), 'w'), indent=1)
print('solves', m.solves)
