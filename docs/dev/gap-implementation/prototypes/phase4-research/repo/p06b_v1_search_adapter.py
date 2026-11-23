"""Does the v1 schedule search already do part of the pass-count search?

physicroll.schedule_search.search_schedules is an enumerator with a callable oracle. Its own
oracle (checked_replay -> run_checked_schedule) is the sheet line (slab or circular contact;
the gauge audit marks exits below 300 um and reductions above 50 % as outside the model
domain). Here the SAME enumerator is driven by an oracle built on the band engine's nominal
roll-gap states, with the equipment checks of physicroll.operating (the six maxima that
mill_limits.equipment_limits hands over). Fixed tension stresses and one entry speed per pass
index, because the v1 search space is a table of choices per pass index.
Foil-mill part only: 50 um (the plant's input) -> 18 um.  NOT a prediction.
"""
import json, os, time
from types import SimpleNamespace
from p4common import base_case, OUT
from p4bite import Mill
from p06_pass_count import flow_stress
from physicroll import mill_limits as ml
from physicroll import schedule_search as ss
from physicroll.operating import PassOperatingPlan, assess_pass_operating_plan

m = Mill(base_case('F1', ()))
equip = ml.equipment_limits(m.case['mill_limits'])
memo = {}
EXTRA = {'on': False}      # second run: add recipe rule 1 and the engine's credibility range


def oracle(gauges, choices):
    passes, violations = [], []
    for i, (h0, h1, ch) in enumerate(zip(gauges, gauges[1:], choices)):
        key = (h0, h1, ch)
        if key not in memo:
            s = {'entry_thickness_m': h0, 'exit_thickness_m': h1, 'mean_flow_stress_pa': flow_stress(h1),
                 'friction_coefficient': 0.03, 'entry_tension_pa': ch.entry_tension_pa,
                 'exit_tension_pa': ch.exit_tension_pa, 'exit_speed_m_s': ch.entry_speed_m_s * h0 / h1}
            st = m.state(s)                       # ValueError -> the search records REJECTED
            q, _ = m.quantities(s, st)
            scen = SimpleNamespace(entry_thickness_m=h0, exit_thickness_m=h1, entry_speed_m_s=ch.entry_speed_m_s,
                                   entry_tension_pa=ch.entry_tension_pa, exit_tension_pa=ch.exit_tension_pa,
                                   width_m=m.p['width_m'], friction_coefficient=0.03,
                                   work_roll_radius_m=m.p['work_roll_radius_m'], density_kg_m3=2700.0,
                                   drive_efficiency=1.0, mean_flow_stress_pa=s['mean_flow_stress_pa'])
            mech = {'separating_force_n': st['force_n'], 'torque_per_work_roll_nm': st['torque_per_work_roll_nm'],
                    'roll_mechanical_power_both_rolls_w': q['roll_mechanical_power_w'],
                    'forward_slip_fraction': st['forward_slip_fraction'],
                    'roll_surface_speed_m_s': q['roll_surface_speed_m_s'],
                    'material': {'law': {'provenance': 'rule R1 of p06_pass_count.py (scenario flow stresses)'}}}
            op = assess_pass_operating_plan(PassOperatingPlan(f'{h0*1e6:.1f}->{h1*1e6:.1f} um'), scen, mech, equip)
            heat = m.heating(s, st, q)
            memo[key] = (op, st['model'], heat['exit_temperature_k'], st['force_n'] / m.p['width_m'])
        op, model, t_exit, fpw = memo[key]
        if EXTRA['on']:
            if t_exit > 363.15:
                violations.append(f'pass {i+1} strip exit temperature {t_exit:.1f} K above 363.15 K (recipe rule 1)')
            if h1 < 20e-6 and fpw > 2.3e6:
                violations.append(f'pass {i+1} force per width {fpw/1e6:.2f} kN/mm above 2.3 kN/mm (roll gap not credible)')
        passes.append({'requested_scenario': {'entry_thickness_m': h0, 'exit_thickness_m': h1,
                                              'entry_speed_m_s': ch.entry_speed_m_s,
                                              'entry_tension_pa': ch.entry_tension_pa,
                                              'exit_tension_pa': ch.exit_tension_pa},
                       'operating': op, 'bite_model': model})
        violations += [f'pass {i+1} {c["quantity"]}' for c in op['equipment_checks'] if c['status'].startswith('OUTSIDE')]
    return {'declared_bounds_status': 'VIOLATED' if violations else 'INDETERMINATE',
            'declared_bound_violations': violations, 'passes': passes,
            'gauge_audit': {'gauge_basis': 'per_layer_full_thickness', 'layer_count': 1, 'target_exit_m': gauges[-1]}}


t0 = time.time()
out = {}
for steps, extra in ((6, False), (10, False), (6, True), (10, True), (16, True)):
    EXTRA['on'] = extra
    print('--- constraints:', 'six equipment maxima of v1 only' if not extra else 'six maxima + recipe rule 1 + credibility range')
    gauges = ss.log_gauge_grid(50e-6, 18e-6, steps)
    choice = (ss.OperatingChoice(6.5, 35e6, 40e6, 'scenario case-pass tensions; entry speed 6.5 m/s (assumed)'),)
    space = ss.SearchSpace(gauges_m=gauges, mandatory_checkpoints_m=(), min_passes=1, max_passes=3,
                           choices_by_pass=(choice,) * 3, max_evaluations=1000)
    res = ss.search_schedules(space, oracle)
    sel = res['selected']
    by_status = {}
    for c in res['candidates']:
        by_status.setdefault((len(c['gauges_m']) - 1, c['status']), []).append(c)
    print(f'grid {steps} log steps 50 -> 18 um: {res["status"]}, {res["evaluations"]} candidates')
    for (n, stt), cs in sorted(by_status.items()):
        ex = cs[0]
        reason = ex['reason'] if isinstance(ex['reason'], list) else str(ex['reason'])[:150]
        print(f'   {n} pass(es): {len(cs):3d} {stt}; example {[round(g*1e6,1) for g in ex["gauges_m"]]} {reason}')
    if sel:
        print('   selected', [round(g * 1e6, 2) for g in sel['gauges_m']], 'peak utilisation', sel['peak_normalized_utilization'])
        for p in sel['checked_replay']['passes']:
            print('     ', p['requested_scenario']['entry_thickness_m'], '->', p['requested_scenario']['exit_thickness_m'], p['bite_model'],
                  [(c['quantity'], round(c['predicted_value'] / c['limit'], 3)) for c in p['operating']['equipment_checks']])
    out[f'steps_{steps}_{"extra" if extra else "v1_only"}'] = {'status': res['status'], 'evaluations': res['evaluations'],
                             'selected_gauges_m': None if sel is None else list(sel['gauges_m']),
                             'peak_utilisation': None if sel is None else sel['peak_normalized_utilization'],
                             'candidates': [{'gauges_um': [g * 1e6 for g in c['gauges_m']], 'status': c['status'],
                                             'utilisation': c['peak_normalized_utilization'],
                                             'reason': c['reason'] if not isinstance(c['reason'], str) else c['reason'][:200]}
                                            for c in res['candidates']]}
out['seconds'] = time.time() - t0
out['roll_gap_solves'] = m.solves
json.dump(out, open(os.path.join(OUT, 'p06b_v1_adapter.json'), 'w'), indent=1)
print('seconds', round(out['seconds'], 1), 'solves', m.solves)
