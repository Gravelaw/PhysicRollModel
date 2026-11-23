"""Second roll-gap estimate along the speed sweep: the reduced half-space model (it caps the
friction stress at the shear strength, so it can run where the mattress model rejects the pass
at thread speed). Force, slip and torque at the product gauge, friction by the engine's law
with the placeholder closure anchored on the mattress operating bite (as in p07).
usage: python3 p07b_halfspace_thread.py F1|F2
"""
import json, os, sys, time
from p4common import base_case, OUT
from p4bite import Mill
from physicroll import band_process as bp

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
m = Mill(base_case(CP, ()))
s0 = m.src(); st0 = m.state(s0)
cl0 = m.closure(s0, st0)['friction_coefficient']
floor = bp.tribology_objects(m.trib)[2].mu_v
rows = []
speeds = [13.0, 11.0, 9.0, 6.5, 4.0, 2.0, 1.0, 0.5, 0.3] if CP == 'F1' else [10.0, 8.0, 6.0, 4.0, 2.0, 1.0, 0.5, 0.3]
for u in speeds:
    mu = max(floor, s0['friction_coefficient'] + m.closure(s0, st0, speed=u)['friction_coefficient'] - cl0)
    s = dict(s0, friction_coefficient=mu, exit_speed_m_s=u)
    r = {'exit_speed_m_s': u, 'friction_coefficient': mu}
    for model in ('mattress', 'half_space'):
        t = time.time()
        try:
            st = m.state(s, model)
            q, _ = m.quantities(s, st)
            r[model] = {'force_n': st['force_n'], 'forward_slip': st['forward_slip_fraction'],
                        'torque_nm': st['torque_per_work_roll_nm'], 'motor_power_w': q['motor_power_w'],
                        'flags': [f for f in st['flags'] if 'SHEAR' in f or 'COLD_START' in f or 'REGIME' in f],
                        'seconds': time.time() - t}
        except ValueError as exc:
            r[model] = {'status': 'FAILED: ' + str(exc)[:150], 'seconds': time.time() - t}
    rows.append(r)
    print(json.dumps(r), flush=True)
json.dump({'case_pass': CP, 'rows': rows}, open(os.path.join(OUT, f'p07b_{CP}.json'), 'w'), indent=1)
