"""House 3 tables from the finite-difference runs of p03_house3_runs.py (no engine call here).

usage: python3 p04_house3_tables.py F1|F2      -> out/h3_<pass>_tables.md and a short summary
Central differences at two step sizes. For a relative step s of input x:
   elasticity E = (y(+s) - y(-s)) / (2 s y0)           [per cent of output per per cent of input]
For an absolute step d (temperatures in K, bending in N per chock, camber in m):
   S = (y(+d) - y(-d)) / (2 d y0)                      [fraction of output per unit of input]
Where y0 can be zero or changes sign (margins, signed flatness terms) the plain difference
(y(+) - y(-)) / (2 s) is given instead and marked "abs". A difference below 1e-9 of the value is
printed as "0" (rounding level). "nl" marks a pair of steps that differ by more than 15 %.
"""
import json, math, os, sys
from p4common import OUT

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
store = json.load(open(os.path.join(OUT, f'h3_{CP}.json')))
base = store['base']['out']

OUTPUTS = [  # key, label, mode ('e' elasticity, 'abs' plain difference), unit of the abs value
    ('case.force_n', 'separating force `force_n`', 'e', 'N'),
    ('case.torque_per_work_roll_nm', 'torque per work roll', 'e', 'N m'),
    ('case.motor_power_w', 'motor power `motor_power_w`', 'e', 'W'),
    ('case.forward_slip_fraction', 'forward slip', 'e', '1'),
    ('case.film_thickness_m', 'oil film `film_thickness_m`', 'e', 'm'),
    ('case.computed_friction_coefficient', 'closure friction `computed_friction_coefficient`', 'e', '1'),
    ('case.strip_temperature_rise_k', 'strip temperature rise', 'e', 'K'),
    ('case.exit_temperature_k', 'strip exit temperature `exit_temperature_k`', 'abs', 'K'),
    ('case.strip_heat_fraction_computed', 'computed strip heat share', 'e', '1'),
    ('coil.hottest_after_24h_k', 'coil hottest point after 24 h', 'abs', 'K'),
    ('roll.thermal_crown_m', 'thermal crown `thermal_crown_m`', 'e', 'm'),
    ('roll.max_surface_excess_k', 'roll surface excess temperature', 'e', 'K'),
    ('stack.pointwise.crown_25_mm_m', 'strip crown, pointwise', 'e', 'm'),
    ('stack.kernel.crown_25_mm_m', 'strip crown, kernel', 'e', 'm'),
    ('stack.pointwise.edge_drop_m', 'edge drop, pointwise', 'e', 'm'),
    ('stack.kernel.edge_drop_m', 'edge drop, kernel', 'e', 'm'),
    ('stack.pointwise.kiss_force_n', 'kiss force, pointwise', 'e', 'N'),
    ('stack.kernel.kiss_force_n', 'kiss force, kernel', 'e', 'N'),
    ('stack.pointwise.screw_load_n', 'screw load, pointwise', 'e', 'N'),
    ('stack.pointwise.low_order_i_units', 'low-order flatness (order 2), pointwise', 'abs', 'I-units'),
    ('stack.kernel.low_order_i_units', 'low-order flatness (order 2), kernel', 'abs', 'I-units'),
    ('stack.pointwise.bending_for_flat_n_per_chock', 'bending for a flat low-order profile, pointwise', 'abs', 'N per chock'),
    ('stack.kernel.bending_for_flat_n_per_chock', 'bending for a flat low-order profile, kernel', 'abs', 'N per chock'),
    ('stack.pointwise.open_gap_outside_strip_m', 'roll-surface gap outside the strip (open-gap model)', 'abs', 'm'),
    ('stack.pointwise.kiss_stiffness_mean_gauge_n_m', 'kiss stiffness, pointwise', 'e', 'N/m'),
    ('stack.pointwise.load_share_to_strip', 'share of a load step reaching the strip', 'e', '1'),
    ('stack.pointwise.heredity', 'crown heredity coefficient, pointwise', 'e', '1'),
    ('stack.kernel.heredity', 'crown heredity coefficient, kernel', 'e', '1'),
    ('case.margin.separating_force_n.maximum', 'margin to the force limit', 'abs', 'fraction'),
    ('case.margin.motor_power_w.power_curve', 'margin to the power curve', 'abs', 'fraction'),
    ('case.margin.roll_surface_speed_m_s.maximum', 'margin to the roll speed limit', 'abs', 'fraction'),
    ('case.margin.entry_reel_tension_n.maximum', 'margin to the entry reel maximum', 'abs', 'fraction'),
    ('case.margin.exit_reel_tension_n.minimum', 'margin to the exit reel minimum', 'abs', 'fraction'),
    ('chatter.critical_speed_no_bite_damping_m_s', 'chatter critical speed without bite damping', 'e', 'm/s'),
    ('chatter.speed_consistent_m_s', 'speed-consistent chatter critical speed', 'e', 'm/s'),
    ('fgc.position.dh_dentry_tension_m_per_pa', 'gauge response to entry tension (position control)', 'e', 'm/Pa'),
    ('reel.entry.tension_ripple_pa', 'entry tension ripple per revolution', 'e', 'Pa'),
    ('next.force_n', 'next pass: separating force', 'e', 'N'),
    ('next.motor_power_w', 'next pass: motor power', 'e', 'W'),
    ('next.exit_temperature_k', 'next pass: strip exit temperature', 'abs', 'K'),
]
UNIT_WORDS = {'K': 'per K', 'N': 'per 10 kN per chock', 'm': 'per um'}
UNIT_SCALE = {'K': 1.0, 'N': 1.0e4, 'm': 1.0e-6}


def params():
    seen = []
    for k in store:
        if k == 'base':
            continue
        name, step, sign, var = k.split('|')
        if (name, var) not in seen:
            seen.append((name, var))
    return seen


def val(name, step, sign, var, key):
    e = store.get(f'{name}|{step}|{sign:+d}|{var}')
    if not e or 'out' not in e:
        return None
    return e['out'].get(key)


def steps_of(name, var):
    st = sorted({float(k.split('|')[1]) for k in store if k.startswith(name + '|') and k.endswith('|' + var)})
    return [f'{s:g}' for s in st]


def cell(name, var, key, mode):
    y0 = base.get(key)
    meta = next(v for k, v in store.items() if k.startswith(name + '|'))
    kind, unit = meta.get('kind'), meta.get('unit')
    out = []
    for step in steps_of(name, var):
        yp, ym = val(name, step, +1, var, key), val(name, step, -1, var, key)
        if yp is None or ym is None or y0 is None:
            out.append(None)
            continue
        d = float(step)
        if kind in ('abs', 'camber'):
            d = d / UNIT_SCALE[unit]
        diff = yp - ym
        scale = max(abs(y0), abs(yp), abs(ym))
        if scale == 0 or abs(diff) <= 1e-9 * scale:
            out.append(0.0)
        elif mode == 'e':
            if y0 == 0 or yp * ym <= 0:
                out.append(None)
            else:
                out.append(diff / (2 * d * y0))
        else:
            out.append(diff / (2 * d))
    return out, kind, unit


def fmt(vals, mode):
    def one(v):
        if v is None:
            return 'n/a'
        if v == 0.0:
            return '0'
        a = abs(v)
        return f'{v:+.3g}' if a < 100 else f'{v:+.4g}'
    if all(v is None for v in vals):
        return 'n/a'
    s = ' / '.join(one(v) for v in vals)
    if len(vals) == 2 and None not in vals and vals[0] != 0 and vals[1] != 0:
        if abs(vals[0] - vals[1]) > 0.15 * max(abs(vals[0]), abs(vals[1])):
            s += ' nl'
    return s


lines = []
ps = params()
status_changes = []
for name, var in ps:
    for k, e in store.items():
        if k.startswith(name + '|') and k.endswith('|' + var):
            if 'error' in e:
                status_changes.append(f'{k}: run failed: {e["error"]}')
                continue
            o = e['out']
            for sk in [x for x in o if x.endswith('status') or x.endswith('bite_model') or x.endswith('regime')]:
                if o[sk] != base.get(sk):
                    status_changes.append(f'{k}: {sk} {base.get(sk)} -> {o[sk]}')
            if o.get('failed'):
                status_changes.append(f'{k}: FAILED sections {o["failed"]}')
            newf = sorted(set(o.get('flags') or []) ^ set(base.get('flags') or []))
            if newf:
                status_changes.append(f'{k}: flags differ from base: {newf}')

lines.append(f'Base values of case pass {CP} `[computed, prototypes/p03_house3_runs.py]`:\n')
lines.append('| output | base value | unit |')
lines.append('|---|---|---|')
for key, label, mode, unit in OUTPUTS:
    if base.get(key) is not None:
        lines.append(f'| {label} | {base[key]:.5g} | {unit} |')
lines.append('')
def meta_of(p):
    return store[next(k for k in store if k.startswith(p[0] + "|"))]


NAMES = {'exit_gauge_this_pass': 'exit gauge of this pass' + (' (= entry gauge of the next)' if CP == 'F1' else ' (the product gauge)'),
         'exit_speed': 'exit speed', 'entry_tension': 'entry tension', 'exit_tension': 'exit tension',
         'oil_viscosity': 'oil viscosity', 'spray_coefficient': 'spray coefficient', 'work_roll_radius': 'work roll radius',
         'roll_roughness': 'roll roughness Rq', 'entry_gauge': 'entry gauge', 'entry_crown': 'entry crown',
         'flow_stress': 'flow stress', 'friction_coefficient': 'friction coefficient', 'strip_heat_fraction': 'strip heat share',
         'housing_stiffness': 'housing stiffness', 'oil_inlet_temperature': 'oil inlet temperature [per K]',
         'bending_per_chock': 'bending [per 10 kN per chock]', 'work_roll_ground_camber': 'ground camber, radius [per um]',
         'coolant_temperature': 'coolant temperature [per K]', 'coil_start_temperature': 'coil start temperature [per K]'}
groups = [('A1. Set-up values, relative steps. Cells: E at the smaller step / at the larger step (per cent per per cent); rows marked "abs": change of the output per 100 % of the input',
           [p for p in ps if meta_of(p).get('kind') == 'rel' and meta_of(p).get('group') == 'recipe']),
          ('A2. Set-up values, absolute steps. Cells: fraction of the output per unit named in the column head; rows marked "abs": change of the output per that unit',
           [p for p in ps if meta_of(p).get('kind') != 'rel']),
          ('A3. Incoming strip and model assumptions, relative steps (as A1)',
           [p for p in ps if meta_of(p).get('kind') == 'rel' and meta_of(p).get('group') != 'recipe'])]
biggest = []
for title, plist in groups:
    if not plist:
        continue
    lines.append(f'**{title}.**\n')
    head = '| output | mode | ' + ' | '.join(f'{NAMES.get(n, n)}{"" if v == "a" else ", friction following the closure"}' for n, v in plist) + ' |'
    lines.append(head)
    lines.append('|---|---|' + '---|' * len(plist))
    for key, label, mode, unit in OUTPUTS:
        if base.get(key) is None:
            continue
        row = []
        for name, var in plist:
            vals, kind, u = cell(name, var, key, mode)
            row.append(fmt(vals, mode))
            if mode == 'e' and kind == 'rel' and vals and vals[0] not in (None, 0.0):
                biggest.append((abs(vals[0]), vals[0], vals[-1], label, name, var))
        lines.append(f'| {label} | {"E" if mode == "e" else "abs, " + unit} | ' + ' | '.join(row) + ' |')
    lines.append('')
lines.append('Steps used (relative steps as fractions; temperatures in K, bending in N per chock, camber in m): '
             + '; '.join(f'{NAMES.get(n, n).split(" [")[0]}: {" and ".join(steps_of(n, v))}' for n, v in ps if v == 'a') + '.\n')
biggest.sort(reverse=True)
lines.append('Largest elasticities (relative steps, |E| at the smaller step):\n')
for a, e1, e2, label, name, var in biggest[:25]:
    lines.append(f'- {label} against {NAMES.get(name, name)}{"" if var == "a" else ", friction following the closure"}: {e1:+.3g} (larger step {e2:+.3g})')
lines.append('')
lines.append('Status words, flags or sections that changed inside a stencil (run key: input | step | sign | a = friction as entered, b = friction following the closure):\n')
lines += ['- ' + s for s in status_changes] or ['- none']
open(os.path.join(OUT, f'h3_{CP}_tables.md'), 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines[-40:]))
print('entries', len(store), 'seconds total', round(sum(e.get('seconds', 0) for e in store.values())))
