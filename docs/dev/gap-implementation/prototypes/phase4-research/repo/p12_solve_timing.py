"""Time one nominal roll-gap solve of each model (fresh cache each time, 5 repeats)."""
import json, os, time
from p4common import base_case, OUT
from p4bite import Mill

rows = {}
for label, cp, model in (('sheet model (hitchcock), S3 85->50 um', 'S3', 'hitchcock'),
                         ('mattress, F1 50->30 um', 'F1', 'mattress'),
                         ('mattress, F2 30->18 um', 'F2', 'mattress'),
                         ('half-space, F1 50->30 um', 'F1', 'half_space'),
                         ('half-space, F2 30->18 um', 'F2', 'half_space')):
    ts = []
    for i in range(5):
        m = Mill(base_case(cp, ()))
        s = m.src(mean_flow_stress_pa=m.p['mean_flow_stress_pa'] * (1 + 1e-6 * i))
        t = time.perf_counter()
        try:
            st = m.state(s, model)
            ts.append(time.perf_counter() - t)
        except ValueError as exc:
            ts = None
            rows[label] = {'status': 'FAILED: ' + str(exc)[:120]}
            break
    if ts:
        rows[label] = {'median_s': sorted(ts)[2], 'min_s': min(ts), 'max_s': max(ts), 'force_n': st['force_n']}
    print(label, rows[label])
json.dump(rows, open(os.path.join(OUT, 'p12_solve_timing.json'), 'w'), indent=1)
