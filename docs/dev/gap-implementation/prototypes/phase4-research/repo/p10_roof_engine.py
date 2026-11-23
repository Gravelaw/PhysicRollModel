"""The roof at engine level: mixed differences through diagnose() for the pairs that act on the
roll stack, the thermal camber and the flatness (re-solved states; four runs per pair).

usage: python3 p10_roof_engine.py F1|F2
"""
import copy, json, os, sys
from p4common import base_case, run, setp, getp, OUT
from p03_house3_runs import extract, perturb

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
SCHED = ('F2',) if CP == 'F1' else ()
base = base_case(CP, SCHED)
b0 = extract(run(base)[0])
P = {
    'bending': ('abs', ['width_model.roll_stack.bending_n_per_chock'], 2.0e4, 'per 10 kN per chock', 1e4),
    'camber': ('camber', ['width_model.roll_stack.work_roll_ground_camber'], 4.0e-6, 'per um', 1e-6),
    'spray': ('rel', ['width_model.spray_header.spray_mean_htc_w_m2k'], 0.05, 'per %', 0.01),
    'speed': ('rel', ['pass.exit_speed_m_s'], 0.05, 'per %', 0.01),
    'exit_tension': ('rel', ['pass.exit_tension_pa'], 0.05, 'per %', 0.01),
    'exit_gauge': ('rel', ['pass.exit_thickness_m'] + (['schedule.0.entry_thickness_m'] if SCHED else []), 0.03, 'per %', 0.01),
    'entry_crown': ('rel', ['width_model.roll_stack.entry_profile.crown_m'], 0.05, 'per %', 0.01),
}
PAIRS = [('bending', 'camber'), ('camber', 'spray'), ('bending', 'speed'), ('bending', 'exit_tension'),
         ('bending', 'exit_gauge'), ('spray', 'speed'), ('bending', 'entry_crown')]
KEYS = ['stack.pointwise.kiss_force_n', 'stack.kernel.kiss_force_n', 'stack.pointwise.low_order_i_units',
        'stack.kernel.low_order_i_units', 'stack.pointwise.crown_25_mm_m', 'stack.pointwise.edge_drop_m',
        'stack.pointwise.open_gap_outside_strip_m', 'stack.pointwise.bending_for_flat_n_per_chock',
        'roll.thermal_crown_m', 'case.force_n', 'stack.pointwise.exit_crown_with_entry_profile_m']
res = {'case_pass': CP, 'base': {k: b0.get(k) for k in KEYS}, 'pairs': []}
for a, b in PAIRS:
    ka, pa, da, ua, sa_ = P[a]
    kb, pb, db, ub, sb_ = P[b]
    f = {}
    try:
        for sa in (+1, -1):
            for sb in (+1, -1):
                c = perturb(perturb(base, ka, pa, sa * da), kb, pb, sb * db)
                f[sa, sb] = extract(run(c, tag=f'roof {a}{sa:+d} {b}{sb:+d}')[0])
    except Exception as exc:
        res['pairs'].append({'x': a, 'y': b, 'status': f'FAILED: {exc}'})
        print(a, b, 'FAILED', exc, flush=True)
        continue
    row = {'x': a, 'y': b, 'x_unit': ua, 'y_unit': ub, 'status': 'OK', 'outputs': {}}
    for k in KEYS:
        v = {s: f[s].get(k) for s in f}
        if any(x is None for x in v.values()) or b0.get(k) is None:
            row['outputs'][k] = None
            continue
        na, nb = da / sa_, db / sb_          # steps in the stated units
        mixed = (v[1, 1] - v[1, -1] - v[-1, 1] + v[-1, -1]) / (4 * na * nb)
        dx = (v[1, 1] + v[1, -1] - v[-1, 1] - v[-1, -1]) / (4 * na)
        dy = (v[1, 1] - v[1, -1] + v[-1, 1] - v[-1, -1]) / (4 * nb)
        row['outputs'][k] = {'base': b0[k], 'd_dx': dx, 'd_dy': dy, 'mixed': mixed,
                             'mixed_times_steps_over_main': (mixed * na * nb) / max(abs(dx * na), abs(dy * nb), 1e-300)}
    res['pairs'].append(row)
    print(a, 'x', b, json.dumps({k: (None if o is None else {kk: float(f'{vv:.4g}') for kk, vv in o.items()}) for k, o in row['outputs'].items()}), flush=True)
    json.dump(res, open(os.path.join(OUT, f'p10_roof_{CP}.json'), 'w'), indent=1)
json.dump(res, open(os.path.join(OUT, f'p10_roof_{CP}.json'), 'w'), indent=1)
