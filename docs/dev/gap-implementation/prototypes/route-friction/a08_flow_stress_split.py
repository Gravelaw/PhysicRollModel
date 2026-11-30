"""SPEC26 a08 (package 1, amendment A3 (c)): which results a logged roll force holds and which
rest on the split between flow stress and friction.

The demo route of the along-coil demo (`scenarios/band_diagnosis_along_coil.json`: the set-up
demo's route S1..F2, F2 the pass under study, the along-coil block on F2, no sensitivity run).
Each pass's roll force is "logged" from the demo's own solution (the strip force of its own
roll gap, as the engine derives it); every route row and the pass under study then carry that
force with the friction left empty, so the engine backs the friction out per pass
(`band_process.route_friction`) and the whole set-up check and the along-coil block run on the
backed-out frictions (`diagnose(path='setup')`, the lean set-up path per pass as the set-up
check does). Cases:

- `resolution`: every force times exp(FORCE_TOL_LN), the largest force residual the back-out
  accepts (the demo's own 0.03 is a scan point of the back-out, so the plain identity is
  trivially exact and would give no floor); what a row moves here is what the back-out itself
  resolves; ten times the largest such move is the tolerance that decides "held" (L13);
- `flow_stress_-10%`, `flow_stress_+10%`: the flow stress of every pass 10 % lower / higher,
  the same logged forces;
- `flat_estimate`: the product's one estimated figure (`band_products.estimated_flow_stress`,
  180 MPa published for battery collector foil) on every pass against the demo's own 150 to
  180 MPa, the rows marked as estimated;
- `screw_load_logged`: the flow stress as in the demo, but F1 and F2 log the screw load (strip
  force plus the roll contact outside the strip of the demo's own pointwise level), as load
  cells would (section 0 item 5); package 2 handles the interval, this case only shows the size.

For each case: the friction backed out per pass with its status, and how far every row of the
set-up table (`setup_check.passes[].rows`) and every part of the along-coil block moves against
the demo's own result (computed here on the same path). Run from the repository root:
`PYTHONPATH=. python3 docs/dev/gap-implementation/prototypes/route-friction/a08_flow_stress_split.py`
(about 7 minutes on four cores). Output beside it as `.out` and `.json`."""
import copy
import json
import math
import os
import sys
import time

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_products
from physicroll import setup_check as sc

HERE = os.path.dirname(os.path.abspath(__file__))
SCEN = os.path.join('scenarios', 'band_diagnosis_along_coil.json')
OUT = []


def say(*a):
    text = ' '.join(str(x) for x in a)
    print(text)
    if not OUT:
        OUT.append(open(os.path.join(HERE, 'a08_flow_stress_split.out'), 'w', encoding='utf-8'))
    OUT[0].write(text + '\n')
    OUT[0].flush()


def demo_forces(case):
    """{label: strip force [N]} of every route pass at the demo's own values."""
    out = {}
    rows = {r['label']: r for r in case['schedule']}
    for lab in case['setup_check']['route_labels']:
        sub = sc.sub_case(case, {'src': rows[lab], 'is_case_pass': lab.startswith('F2')})
        cache = bd._BiteCache(sub)
        out[lab] = cache.get(bd._bite_pass(sub)).separating_force_n
    return out


def with_forces(raw, forces, scale=None, flat=None):
    c = copy.deepcopy(raw)
    route = c['setup_check']['route_labels']
    for r in c['schedule']:
        if r['label'] not in route:
            continue
        r['friction_coefficient'] = None
        r['measured_roll_force_n'] = forces[r['label']]
        r['measured_provenance'] = 'synthetic: the demo\'s own roll-gap force (SPEC26 a08)'
        if scale is not None:
            r['mean_flow_stress_pa'] *= scale
        if flat is not None:
            r['mean_flow_stress_pa'] = flat
            r['mean_flow_stress_estimated'] = True
    p = c['pass']
    case_label = [x for x in route if x.startswith('F2')][0]
    p['friction_coefficient'] = None
    p['measured_roll_force_n'] = forces[case_label]
    p['measured_provenance'] = 'synthetic: the demo\'s own roll-gap force (SPEC26 a08)'
    if scale is not None:
        p['mean_flow_stress_pa'] *= scale
    if flat is not None:
        p['mean_flow_stress_pa'] = flat
    return c


def nums(row):
    """The numbers of a set-up row that the comparison reads, by name."""
    out = {}
    for k in ('value', 'limit', 'margin'):
        v = row.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = v
        elif isinstance(v, list):
            for i, x in enumerate(v):
                if isinstance(x, (int, float)):
                    out[f'{k}[{i}]'] = x
    for k in ('value_range', 'limit_range', 'margin_range'):
        for i, x in enumerate(row.get(k) or []):
            if isinstance(x, (int, float)):
                out[f'{k}[{i}]'] = x
    for i, e in enumerate(row.get('estimates') or []):
        for k in ('value', 'limit', 'kiss_force_n', 'margin'):
            x = e.get(k)
            if isinstance(x, (int, float)) and not isinstance(x, bool):
                out[f'estimates[{i}].{k}'] = x
    for k, x in (row.get('kiss_force_n') or {}).items():
        out[f'kiss_force_n.{k}'] = x
    return out


def rel(a, b):
    """Relative move of b against a; None when a is zero (the absolute move is reported)."""
    if a == 0:
        return None
    return b / a - 1


# solver bookkeeping, not results: residuals of an iteration, counts of steps
SOLVER_NOISE_KEYS = ('residual', 'iterations', 'solves', 'steps')


def screw_loads(res):
    """{pass: {level: strip force + roll contact outside the strip}} from the set-up rows (the
    demo's bending is zero, so nothing of the bender reaches the screws)."""
    out = {}
    for p in res['setup_check']['passes']:
        rows = {r['class_id']: r for r in p['rows']}
        f = rows['mill_force']['value']
        kiss = rows['roll_kiss'].get('kiss_force_n') or {}
        out[p['label'][:2]] = {k.split(' level')[0]: f + v for k, v in kiss.items()}
    return out


def leaves(x, path=''):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f'{path}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f'{path}[{i}]')
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield path, x


def compare_rows(base, new):
    """Per (pass, class): status before/after, the largest relative move of the value and of
    every number of the row (with the key), and moves from or to zero."""
    out = {}
    bpass = {p['label']: p for p in base['setup_check']['passes']}
    for p in new['setup_check']['passes']:
        bp_ = bpass[p['label']]
        brows = {r['class_id']: r for r in bp_['rows']}
        for r in p['rows']:
            b = brows[r['class_id']]
            nb, nn = nums(b), nums(r)
            moves, zero_moves = [], []
            for k in sorted(set(nb) | set(nn)):
                if k not in nb or k not in nn:
                    zero_moves.append((k, nb.get(k), nn.get(k)))
                    continue
                m = rel(nb[k], nn[k])
                if m is None:
                    if nn[k] != 0:
                        zero_moves.append((k, nb[k], nn[k]))
                else:
                    moves.append((abs(m), m, k))
            v = rel(b['value'], r['value']) if (isinstance(b.get('value'), (int, float))
                                                and isinstance(r.get('value'), (int, float))
                                                and b['value'] != 0) else None
            top = max(moves) if moves else None
            out[(p['label'][:2], r['class_id'])] = {
                'status_before': b['status'], 'status_after': r['status'],
                'value_move': v, 'largest_move': None if top is None else top[1],
                'largest_move_key': None if top is None else top[2],
                'zero_or_missing': zero_moves}
    return out


def compare_along(base, new):
    out = {}
    bpz = base['setup_check']['along_coil']['passes']
    for lab, part in new['setup_check']['along_coil']['passes'].items():
        for name, val in part.items():
            if not isinstance(val, (dict, list)):
                continue
            bl = dict(leaves(bpz[lab][name]))
            nl = dict(leaves(val))
            moves = []
            changed_zero = 0
            for k in bl:
                if k not in nl or any(w in k for w in SOLVER_NOISE_KEYS):
                    continue
                if bl[k] == 0:
                    changed_zero += nl[k] != 0
                    continue
                moves.append((abs(nl[k] / bl[k] - 1), nl[k] / bl[k] - 1, k))
            moves.sort(reverse=True)
            out[(lab[:2], name)] = {'largest_move': moves[0][1] if moves else None,
                                    'largest_move_key': moves[0][2] if moves else None,
                                    'second': moves[1][1:] if len(moves) > 1 else None,
                                    'numbers': len(moves), 'moved_from_zero': changed_zero,
                                    'missing_after': len([k for k in bl if k not in nl])}
    return out


def frictions(res):
    rf = res['process']['route_friction']
    return [{'label': r['label'][:9], 'status': r['back_out']['status'],
             'model': r['model'], 'friction': r['back_out']['value'],
             'flow_stress_pa': r['flow_stress_used_pa'],
             'ends': {k: (r['flow_stress_ends'].get(k) or {}).get('value')
                      for k in ('lower', 'higher')}} for r in rf['rows']]


def main():
    raw = json.load(open(SCEN, encoding='utf-8'))
    case = bd.validate_case(raw)
    forces = demo_forces(case)
    say('forces logged (strip force of the demo):',
        {k[:2]: round(v / 1e3, 3) for k, v in forces.items()})
    t0 = time.perf_counter()
    base = bd.diagnose(raw, path='setup')
    say(f'base (demo as entered): {time.perf_counter() - t0:.1f} s')
    est = band_products.estimated_flow_stress(case['material']['product'])
    say('estimated figure:', est['value_pa'] / 1e6, 'MPa', est['origin'], est['read_tag'])
    kiss = {}
    for p in base['setup_check']['passes']:
        for r in p['rows']:
            if r['class_id'] == 'roll_kiss':
                kiss[p['label']] = (r.get('kiss_force_n') or {}).get(
                    'pointwise level of the roll model') or 0.0
    say('roll contact outside the strip, pointwise level [kN]:',
        {k[:2]: round(v / 1e3, 3) for k, v in kiss.items()})
    screw = {k: v + (kiss.get(k) or 0.0) for k, v in forces.items()}
    cases = [('resolution', with_forces(raw, {k: v * math.exp(bp.FORCE_TOL_LN)
                                              for k, v in forces.items()})),
             ('flow_stress_-10%', with_forces(raw, forces, scale=0.9)),
             ('flow_stress_+10%', with_forces(raw, forces, scale=1.1)),
             ('flat_estimate', with_forces(raw, forces, flat=est['value_pa'])),
             ('screw_load_logged', with_forces(raw, screw))]
    store = {'forces_n': forces, 'roll_contact_pointwise_n': kiss,
             'estimate': est, 'cases': {}}
    for name, c in cases:
        t0 = time.perf_counter()
        res = bd.diagnose(c, path='setup')
        dt = time.perf_counter() - t0
        fr = frictions(res)
        rows = compare_rows(base, res)
        along = compare_along(base, res)
        sb, sn = screw_loads(base), screw_loads(res)
        screw_moves = {p: {lv: sn[p][lv] / v - 1 for lv, v in d.items() if v}
                       for p, d in sb.items()}
        say(f'\n=== {name}: {dt:.1f} s')
        for f in fr:
            say('   friction', json.dumps(f))
        for k, v in rows.items():
            say('   row', k, json.dumps(v))
        for k, v in along.items():
            say('   along', k, json.dumps(v))
        say('   screw load (strip force + roll contact) moves', json.dumps(screw_moves))
        store['cases'][name] = {
            'seconds': round(dt, 1), 'frictions': fr,
            'rows': {f'{a}|{b}': v for (a, b), v in rows.items()},
            'along_coil': {f'{a}|{b}': v for (a, b), v in along.items()},
            'screw_load_moves': screw_moves,
            'route_friction_flags': res['process']['route_friction']['flags']}
    store['classification'] = classify(store)
    say('\n=== classification (largest |relative move| over the route; held = within the '
        'tolerance in both flow-stress cases)')
    say('tolerance:', store['classification']['tolerance'],
        '(ten times the largest move of any row or along-coil number in the resolution case)')
    for cls, v in store['classification']['rows'].items():
        say('  ', cls, json.dumps(v))
    for part, v in store['classification']['along_coil'].items():
        say('   along', part, json.dumps(v))
    say('   screw load', json.dumps(store['classification']['screw_load']))
    with open(os.path.join(HERE, 'a08_flow_stress_split.json'), 'w', encoding='utf-8') as fh:
        json.dump(store, fh, indent=1, default=str)


FLOW_CASES = ('flow_stress_-10%', 'flow_stress_+10%')


def _largest(entries):
    vals = [abs(v) for v in entries if v is not None]
    return max(vals) if vals else None


def classify(store):
    """Per row class (over the five passes) and per along-coil part: the largest move in each
    case; the tolerance is ten times the largest move of the resolution case (L13); a class is
    held when it moves within the tolerance in both flow-stress cases and its status does not
    change."""
    cases = store['cases']
    res = cases['resolution']
    floor = _largest([v['largest_move'] for v in res['rows'].values()]
                     + [v['largest_move'] for v in res['along_coil'].values()]
                     + [m for d in res['screw_load_moves'].values() for m in d.values()])
    tol = 10 * floor
    classes = sorted({k.split('|')[1] for k in res['rows']})
    rows = {}
    for cls in classes:
        entry = {}
        for name, c in cases.items():
            sel = [v for k, v in c['rows'].items() if k.split('|')[1] == cls]
            entry[name] = _largest([v['largest_move'] for v in sel])
            entry[name + ' status changes'] = [k.split('|')[0] for k, v in c['rows'].items()
                                               if k.split('|')[1] == cls
                                               and v['status_before'] != v['status_after']]
        moved = [entry[n] for n in FLOW_CASES if entry[n] is not None]
        changed = any(entry[n + ' status changes'] for n in FLOW_CASES)
        entry['held'] = (None if not moved else (max(moved) <= tol and not changed))
        rows[cls] = entry
    along = {}
    for part in sorted({k.split('|')[1] for k in res['along_coil']}):
        entry = {n: _largest([v['largest_move'] for k, v in c['along_coil'].items()
                              if k.split('|')[1] == part]) for n, c in cases.items()}
        moved = [entry[n] for n in FLOW_CASES if entry[n] is not None]
        entry['held'] = None if not moved else max(moved) <= tol
        along[part] = entry
    screw = {n: _largest([m for d in c['screw_load_moves'].values() for m in d.values()])
             for n, c in cases.items()}
    screw['held'] = max(screw[n] for n in FLOW_CASES) <= tol
    return {'tolerance': tol, 'resolution_floor': floor, 'rows': rows, 'along_coil': along,
            'screw_load': screw}


if __name__ == '__main__':
    sys.exit(main())
