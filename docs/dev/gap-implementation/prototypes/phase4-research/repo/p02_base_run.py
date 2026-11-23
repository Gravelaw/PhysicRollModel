"""Run the Phase 4 base cases once and time them."""
import sys, json
from p4common import base_case, run
for cp, sched in (('F1', ('F2',)), ('F2', ())):
    c = base_case(cp, sched)
    r, dt = run(c, tag='base_' + cp)
    print(cp, 'seconds', round(dt, 1), 'status', r['status'], 'force', r['bite']['separating_force_n'])
    print('  flags', len(r['flags']))
    for k in ('width', 'foil_gauge_control', 'mill_limits', 'recipe_checks', 'thermal_check', 'process'):
        s = r.get(k)
        print('  ', k, s.get('status') if isinstance(s, dict) else s)
    w = r['width']
    for k, v in w.items():
        if isinstance(v, dict) and v.get('status'):
            print('     width.' + k, v.get('status'), v.get('reason', '') if v.get('status') in ('FAILED', 'NOT_ASSESSABLE') else '')
    print('   failures', w.get('failures'))
