"""Gauge at constant gap from RE-SOLVED roll-gap states (not from one linearised state).

For the case pass (F1 50->30 um or F2 30->18 um): hold the screw position of the base state
and re-solve the exit gauge when one roll-gap input moves. Three holds:
  position/open gap : M*(h1 - S0) = F_strip(h1)                      (gaugemeter, mill modulus M)
  constant force    : F_strip(h1) = F0
  position/kiss     : M*(h1 - S0) = F_strip(h1) + F_kiss0 - K_kiss*(h1 - h1_0)
                      (K_kiss, F_kiss0: the roll stack's values of the base run, a linear spring)
Speed acts only through friction: the engine's law mu(u) = mu_entered + [closure(u) -
closure(u0)] (placeholder closure, NOT fitted to a mill), contact radius, slip and pressure of
the operating bite held.
usage: python3 p05_constant_gap.py F1|F2
"""
import json, math, os, sys
from p4common import base_case, OUT
from p4bite import Mill, secant

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
case = base_case(CP, ())
m = Mill(case)
s0 = m.src()
st0 = m.state(s0)
model = {'hitchcock': 'hitchcock', 'experimental_mattress': 'mattress'}[st0['model']]
F0, h10, M = st0['force_n'], s0['exit_thickness_m'], m.mill_modulus
h3 = os.path.join(OUT, f'h3_{CP}.json')
base_out = json.load(open(h3))['base']['out'] if os.path.exists(h3) else {}
kiss = {lvl: (base_out.get(f'stack.{lvl}.kiss_stiffness_mean_gauge_n_m'), base_out.get(f'stack.{lvl}.kiss_force_n'))
        for lvl in ('pointwise', 'kernel')}
print(f'# case pass {CP}: model {st0["model"]}, F0 {F0/1e3:.1f} kN, slip {st0["forward_slip_fraction"]:.4f}, '
      f'mill modulus {M:.4g} N/m, kiss (K N/m, F N) {kiss}')
cl0 = m.closure(s0, st0)
mu_floor = getattr(__import__('physicroll.band_process', fromlist=['x']).tribology_objects(m.trib)[2], 'mu_v', 0.0)


def mu_of_speed(u):
    raw = m.closure(s0, st0, speed=u)['friction_coefficient']
    return max(mu_floor, s0['friction_coefficient'] + raw - cl0['friction_coefficient'])


def solve(ov, hold, level=None):
    def force(h1):
        return m.state(dict(s0, exit_thickness_m=h1, **ov), model)['force_n']
    if hold == 'constant_force':
        g = lambda h1: force(h1) - F0
    else:
        K, Fk0 = (0.0, 0.0) if level is None else kiss[level]
        S0 = h10 - (F0 + Fk0) / M
        g = lambda h1: M * (h1 - S0) - force(h1) - (Fk0 - K * (h1 - h10))
    h1 = secant(g, h10, h10 * 1.002)
    return h1, force(h1)


HOLDS = [('position_open_gap', 'position', None), ('constant_force', 'constant_force', None)]
for lvl in ('pointwise', 'kernel'):
    if kiss[lvl][0]:
        HOLDS.append((f'position_kiss_{lvl}', 'position', lvl))
INPUTS = [('entry_thickness_m', 'rel'), ('entry_tension_pa', 'rel'), ('exit_tension_pa', 'rel'),
          ('friction_coefficient', 'rel'), ('mean_flow_stress_pa', 'rel'),
          ('work_roll_radius_m', 'rel'), ('exit_speed_m_s', 'speed')]
rows = []
for name, kind in INPUTS:
    x0 = s0.get(name, m.p.get(name))
    for step in (0.02, 0.05):
        for hname, hold, lvl in HOLDS:
            res = {}
            for sign in (+1, -1):
                x = x0 * (1 + sign * step)
                ov = {'friction_coefficient': mu_of_speed(x)} if kind == 'speed' else {name: x}
                try:
                    res[sign] = solve(ov, hold, lvl)
                except ValueError as exc:
                    res[sign] = None
                    print('FAILED', name, step, sign, hname, exc)
            if res[1] is None or res[-1] is None:
                rows.append({'input': name, 'step': step, 'hold': hname, 'status': 'FAILED'})
                continue
            dln = math.log((1 + step) / (1 - step))
            e_h = math.log(res[1][0] / res[-1][0]) / dln
            e_f = math.log(res[1][1] / res[-1][1]) / dln
            rows.append({'input': name, 'step': step, 'hold': hname, 'status': 'OK',
                         'elasticity_gauge': e_h, 'elasticity_force': e_f,
                         'h1_plus_m': res[1][0], 'h1_minus_m': res[-1][0],
                         'friction_plus': mu_of_speed(x0 * (1 + step)) if kind == 'speed' else None,
                         'friction_minus': mu_of_speed(x0 * (1 - step)) if kind == 'speed' else None})
            print(f'{name:22s} step {step:4.2f} {hname:26s} E(gauge) {e_h:+8.4f}  E(force) {e_f:+8.4f}', flush=True)
# engine's linear sensitivities of the same pass, as elasticities, for comparison
lin = {}
if base_out:
    for mode in ('position', 'constant_force'):
        g = lambda k: base_out.get(f'fgc.{mode}.{k}')
        lin[mode] = {'entry_thickness_m': g('dh_dentry_thickness') * s0['entry_thickness_m'] / h10,
                     'entry_tension_pa': g('dh_dentry_tension_m_per_pa') * s0['entry_tension_pa'] / h10,
                     'exit_tension_pa': g('dh_dexit_tension_m_per_pa') * s0['exit_tension_pa'] / h10,
                     'friction_coefficient': g('dh_dfriction_m') * s0['friction_coefficient'] / h10,
                     'mean_flow_stress_pa': g('dh_dflow_stress_m_per_pa') * s0['mean_flow_stress_pa'] / h10}
    lin['speed_position'] = base_out.get('fgc.dh_du_m_per_m_s') * s0['exit_speed_m_s'] / h10
    print('# engine linear (foil_gauge_control) elasticities:', json.dumps(lin))
json.dump({'case_pass': CP, 'model': st0['model'], 'F0_n': F0, 'mill_modulus_n_m': M, 'kiss': kiss,
           'closure_base': {k: cl0[k] for k in ('friction_coefficient', 'film_thickness_m', 'film_ratio')},
           'rows': rows, 'engine_linear': lin, 'solves': m.solves},
          open(os.path.join(OUT, f'p05_{CP}.json'), 'w'), indent=1)
print('solves', m.solves)
