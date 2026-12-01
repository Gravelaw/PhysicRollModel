"""SPEC27 prototype (a), second half: "propose, then check". The route the pass search proposes
for the mill-data scenario (r01_pass_search.json, blocking tiers E+P) is written as a route and
run ONCE through the set-up check on its lean path (diagnose(path='setup', lean=True), every
pass as its own sub-state), as the build would run it. Two things are measured:

1. identity (L9): the search's own per-pass values (nominal state, mill-limit quantities, strip
   exit temperature by the power balance) against the set-up check's rows and the engine's
   pass heating for the same pass;
2. what the set-up check says about the proposed route beyond the search's limits (chatter,
   bending, roll contact, thickness budget, ...): the rows a recipe shows beside each pass.

usage: PYTHONPATH=/home/user/PhysicRollModel:. python3.12 -B r02_verify_route.py
"""
import copy
import json
import os
import time

import rc_common as rc
from rc_common import bd

OUT = os.path.join(rc.HERE, 'r02_verify_route')
log = rc.Tee(OUT + '.out')


def proposal_case():
    prop = json.load(open(os.path.join(rc.HERE, 'r01_pass_search.json'), encoding='utf-8'))
    rows = prop['mill_data']['proposal_rows']
    case = rc.load('band_diagnosis_setup_check.json')
    sched = []
    for r in rows:
        src = r['src']
        label = f'P{r["pass"]} {rc.um(r["entry_m"]):.4g}->{rc.um(r["exit_m"]):.4g} um (proposed)'
        sched.append(dict({k: src[k] for k in ('entry_thickness_m', 'exit_thickness_m',
                                               'mean_flow_stress_pa', 'friction_coefficient',
                                               'entry_tension_pa', 'exit_tension_pa',
                                               'exit_speed_m_s')}, label=label))
    case['schedule'] = sched
    last = sched[-1]
    for k in ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
              'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s'):
        case['pass'][k] = last[k]
    sc = case['setup_check']
    sc['route_labels'] = [r['label'] for r in sched]
    sc['per_pass'] = 'all'
    sc['per_pass_workers'] = 2
    sc['sensitivity'] = None
    sc['provenance'] = 'SPEC27 prototype r02: the route proposed by r01 for the mill-data scenario'
    case['name'] = 'spec27_r02_proposed_route'
    return case, rows


def main():
    case, rows = proposal_case()
    t, w = time.process_time(), time.time()
    res = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(case), path='setup', lean=True)))
    cpu, wall = time.process_time() - t, time.time() - w
    log(f'set-up check of the proposed route (lean path, every pass, two workers): main process '
        f'CPU {cpu:.1f} s, wall {wall:.1f} s (four cores busy with another batch)')
    sc = res['setup_check']
    temps = {t['label']: t for t in res['thermal_check']['strip_exit_temperatures']}
    out = {'cpu_s_main_process': cpu, 'wall_s': wall, 'passes': []}
    for r, p in zip(rows, sc['passes']):
        byid = {x['class_id']: x for x in p['rows']}
        f_chk = byid.get('mill_force', {})
        p_chk = byid.get('mill_power', {})
        t_eng = (temps.get(p['label']) or {}).get('value')
        line = {'label': p['label'],
                'force_search_n': r['force_n'], 'force_check_n': f_chk.get('value'),
                'power_search_w': r['motor_power_w'], 'power_check_w': p_chk.get('value'),
                'exit_temperature_search_c': r['exit_temperature_k'] - 273.15,
                'exit_temperature_engine_c': t_eng,
                'model_search': r['model'], 'model_range_check': p['model_range'],
                'rows': [{k: x.get(k) for k in ('class_id', 'status', 'value', 'limit',
                                                 'limit_origin', 'margin_fraction')}
                         for x in p['rows']]}
        out['passes'].append(line)

        def rel(a, b):
            return None if a is None or b is None or b == 0 else (a - b) / b
        log(f'\n{p["label"]}: model {r["model"]} / check model range '
            f'{p["model_range"]["status"]}')
        log(f'   force   search {r["force_n"]:.6e} N, check {f_chk.get("value")} '
            f'(relative difference {rel(r["force_n"], f_chk.get("value"))})')
        log(f'   power   search {r["motor_power_w"]:.6e} W, check {p_chk.get("value")} '
            f'(relative difference {rel(r["motor_power_w"], p_chk.get("value"))})')
        log(f'   T_exit  search {r["exit_temperature_k"] - 273.15:.6f} C, engine pass heating '
            f'{t_eng} C (difference {None if t_eng is None else r["exit_temperature_k"] - 273.15 - t_eng} K)')
        for x in p['rows']:
            v = x.get('value')
            log(f'   row {x["class_id"]:26s} {x.get("status", ""):34s} value {v!s:.12} '
                f'limit {x.get("limit")!s:.24} ({x.get("limit_origin")})')
    out['weakest'] = sc.get('weakest')
    out['status_counts'] = sc.get('status_counts')
    log(f'\nweakest: {json.dumps(sc.get("weakest"))[:400]}')
    rc.dump(OUT + '.json', out)


if __name__ == '__main__':
    main()
