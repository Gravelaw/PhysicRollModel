"""Check: mill_limits.pass_quantities takes the roll surface speed as the strip exit speed when
the forward slip is 0.5 or more (the rule of the roll-mark kinematics, guide 3.13). The roll
power P = 2*T*V_r/R then steps up by the factor (1 + f) where the slip crosses 0.5, while the
torque is continuous. One pass, 41.6 um entry, friction 0.04, reductions either side."""
import json, os
from p4common import OUT
from p06_pass_count import Search

s = Search(mu=0.04, k_y=1.0)
h0 = 41.6e-6
rows = []
for red in (0.490, 0.495, 0.497, 0.498, 0.500, 0.505):
    inp = s.pass_inputs(h0, h0 * (1 - red))
    st = s.m.state(inp)
    q, flags = s.m.quantities(inp, st)
    f = st['forward_slip_fraction']
    p_true = 2 * st['torque_per_work_roll_nm'] * (inp['exit_speed_m_s'] / (1 + f)) / s.m.p['work_roll_radius_m']
    rows.append({'reduction': red, 'forward_slip': f, 'torque_nm': st['torque_per_work_roll_nm'],
                 'roll_surface_speed_used_m_s': q['roll_surface_speed_m_s'],
                 'roll_power_mill_limits_w': q['roll_mechanical_power_w'],
                 'roll_power_with_the_slip_w': p_true, 'ratio': q['roll_mechanical_power_w'] / p_true,
                 'flags': flags})
    print(json.dumps(rows[-1]))
json.dump(rows, open(os.path.join(OUT, 'p13_slip_half.json'), 'w'), indent=1)
