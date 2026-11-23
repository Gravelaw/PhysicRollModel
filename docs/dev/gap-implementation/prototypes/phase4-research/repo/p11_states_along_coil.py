"""Four quasi-static states of the case pass through diagnose(): run or thread speed, hot or
cold work rolls; and a sweep of the work-roll ground camber. What changes in the roll stack
(kiss, crown, low-order flatness, bending for a flat low-order profile) between threading and
steady running, and with the camber that is ground on the roll.

Thread speed 0.3 m/s (18 m/min, one mill listing [P3-M4 VP]); friction at thread speed by the
engine's own law mu(u) = mu_entered + [closure(u) - closure(u_run)] (placeholder closure).
"Hot roll" = the steady roll temperature of the run speed (bite heat of the base run supplied
as width_model.bite_heat_per_width_w_m); "cold roll" = a bite heat of 1 W/m supplied.
NOT a prediction. usage: python3 p11_states_along_coil.py F1|F2
"""
import copy, json, os, sys
from p4common import base_case, run, setp, getp, OUT
from p03_house3_runs import extract
from p4bite import Mill

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
base = base_case(CP, ())
r0 = run(base)[0]
b0 = extract(r0)
heat_run = b0['case.bite_heat_per_width_w_m']
m = Mill(base)
s0 = m.src(); st0 = m.state(s0)
cl0 = m.closure(s0, st0)['friction_coefficient']
U_THREAD = 0.3
mu_thread = s0['friction_coefficient'] + m.closure(s0, st0, speed=U_THREAD)['friction_coefficient'] - cl0
print('friction at thread speed by the engine law:', mu_thread)
KEYS = ['case.force_n', 'case.motor_power_w', 'case.forward_slip_fraction', 'case.exit_temperature_k',
        'roll.thermal_crown_m', 'roll.max_surface_excess_k',
        'stack.pointwise.kiss_force_n', 'stack.kernel.kiss_force_n', 'stack.pointwise.kiss_share_of_screw_load',
        'stack.pointwise.screw_load_n', 'stack.pointwise.crown_25_mm_m', 'stack.kernel.crown_25_mm_m',
        'stack.pointwise.edge_drop_m', 'stack.pointwise.low_order_i_units', 'stack.kernel.low_order_i_units',
        'stack.pointwise.bending_for_flat_n_per_chock', 'stack.kernel.bending_for_flat_n_per_chock',
        'stack.pointwise.bending_for_flat_status', 'stack.pointwise.open_gap_outside_strip_m',
        'stack.pointwise.kiss_onset_camber_m', 'stack.pointwise.status', 'stack.pointwise.range_status',
        'case.margin.separating_force_n.maximum', 'chatter.critical_speed_no_bite_damping_m_s',
        'case.film_thickness_m', 'case.film_ratio', 'case.pass_status', 'case.bite_model']
states = {'run_speed_hot_roll (base)': base}
c = copy.deepcopy(base); setp(c, 'width_model.bite_heat_per_width_w_m', 1.0); states['run_speed_cold_roll'] = c
c = copy.deepcopy(base); setp(c, 'pass.exit_speed_m_s', U_THREAD); setp(c, 'pass.friction_coefficient', mu_thread)
setp(c, 'width_model.bite_heat_per_width_w_m', 1.0); states['thread_speed_cold_roll'] = c
c = copy.deepcopy(base); setp(c, 'pass.exit_speed_m_s', U_THREAD); setp(c, 'pass.friction_coefficient', mu_thread)
setp(c, 'width_model.bite_heat_per_width_w_m', heat_run); states['thread_speed_hot_roll'] = c
c = copy.deepcopy(base); setp(c, 'pass.exit_speed_m_s', U_THREAD); states['thread_speed_friction_as_entered_cold_roll'] = c
setp(c, 'width_model.bite_heat_per_width_w_m', 1.0)
out = {'case_pass': CP, 'friction_at_thread_speed': mu_thread, 'bite_heat_run_w_m': heat_run, 'states': {}, 'camber': {}}
for name, case in states.items():
    try:
        r, dt = run(case, tag=name)
        o = extract(r)
        out['states'][name] = {k: o.get(k) for k in KEYS}
        out['states'][name]['failed'] = o.get('failed')
        out['states'][name]['new_flags'] = sorted(set(o.get('flags') or []) - set(b0.get('flags') or []))
        print(name, json.dumps({k: (float(f'{v:.5g}') if isinstance(v, float) else v) for k, v in out['states'][name].items()}), flush=True)
    except Exception as exc:
        out['states'][name] = {'status': f'FAILED: {type(exc).__name__}: {exc}'}
        print(name, 'FAILED', exc, flush=True)
for amp in (0.0, 5e-6, 10e-6, 15e-6, 20e-6, 35e-6, 60e-6):
    c = copy.deepcopy(base)
    setp(c, 'width_model.roll_stack.work_roll_ground_camber', {'form': 'parabolic', 'radius_amplitude_m': amp})
    try:
        r, dt = run(c, tag=f'camber {amp}')
        o = extract(r)
        out['camber'][f'{amp*1e6:.0f}um'] = {k: o.get(k) for k in KEYS if k.startswith('stack') or k.startswith('case.margin')}
        print('camber', amp, json.dumps({k: (float(f'{v:.5g}') if isinstance(v, float) else v) for k, v in out['camber'][f'{amp*1e6:.0f}um'].items()}), flush=True)
    except Exception as exc:
        out['camber'][f'{amp*1e6:.0f}um'] = {'status': f'FAILED: {type(exc).__name__}: {exc}'}
        print('camber', amp, 'FAILED', exc, flush=True)
json.dump(out, open(os.path.join(OUT, f'p11_states_{CP}.json'), 'w'), indent=1)
