"""Phase 3a package 1 prototype: per-pass torque, roll power, speed, reel tension forces, coil
mass, and a power-balance cross-check, for the battery-foil demo (read-only import of the repo).
Run: PYTHONDONTWRITEBYTECODE=1 python3 -B limits.py"""
import json, math, sys
sys.path.insert(0, '/home/user/PhysicRollModel')
from physicroll import band_diagnosis as bd, band_process as bp
case = json.load(open('/home/user/PhysicRollModel/scenarios/band_diagnosis_battery_foil.json', encoding='utf-8'))
eff = bd.validate_case(case)
cache = bd._BiteCache(eff)
art = json.load(open('/home/user/PhysicRollModel/artifacts/band_diagnosis/battery-foil-demo.result.json', encoding='utf-8'))
heat = {r['label']: r for r in art['process']['heating']['schedule']}
heat['case pass'] = art['process']['heating']['operating']
p = eff['pass']; B = p['width_m']; R = p['work_roll_radius_m']
print('bite_model', eff['model_options']['bite_model'])
for label, src in bp.pass_rows(eff):
    bpass = bp.bite_pass(eff, src)
    st = None
    for model in ((None, 'mattress') if eff['model_options']['bite_model'] == 'auto' else (None,)):
        try:
            st = cache.state(bpass, model); break
        except ValueError as exc:
            err = exc
    if st is None:
        print(label, 'NO BITE', err); continue
    T = st['torque_per_work_roll_nm']; f = st['forward_slip_fraction']; F = st['force_n']
    u = src['exit_speed_m_s']; vr = u / (1 + f); om = vr / R
    P = None if T is None else 2 * T * om
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    ue = u * h1 / h0
    tens_pow = (src['exit_tension_pa'] * h1 * u - src['entry_tension_pa'] * h0 * ue) * B
    hr = heat.get(label)
    diss = None if hr is None else (hr['plastic_power_per_width_w_m'] + hr['friction_power_per_width_w_m']) * B
    te = src['entry_tension_pa'] * B * h0; tx = src['exit_tension_pa'] * B * h1
    print(f"{label[:5]:5s} P/diss {None if (P is None or diss is None) else round(P/(diss-tens_pow),5)} model {st['model']:22s} F {F/1e3:8.1f} kN  T/WR {T if T is None else round(T,1)} N m  "
          f"f {f:.4f}  Vr {vr:.3f} m/s  P_roll {None if P is None else round(P/1e3,2)} kW  "
          f"diss-tension {None if diss is None else round((diss - tens_pow)/1e3,2)} kW  "
          f"T_entry {te:.0f} N T_exit {tx:.0f} N")
# coil mass from width_model.coil (inner/outer radius) and density 2700 [from memory]
c = eff['width_model']['coil']
m = 2700 * math.pi * (c['outer_radius_m']**2 - c['inner_radius_m']**2) * B
print('coil mass %.0f kg, outer diameter %.3f m, inner diameter %.3f m' % (m, 2*c['outer_radius_m'], 2*c['inner_radius_m']))
