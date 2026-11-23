"""Along a coil with existing models only: a QUASI-STATIC speed sweep of the case pass
(thread speed -> run speed -> thread speed), one TRUE transient (the roll body and its thermal
crown under the heat history of that sweep, roll_thermal.simulate), the model's time scales and
the reel inertia terms. NOT a prediction; nothing compared with a mill.

Assumed for the sweep (not in the scenario): thread speed 0.3 m/s (18 m/min, one mill listing
[P3-M4 VP]), ramp time 75 s (the "normal stop" time of one listing [P3-M2 VP]) and, beside it,
the 0.5 m/s2 ramp limit of the gauge-control fixture.
Friction against speed: the engine's own law mu(u) = mu_entered + [closure(u) - closure(u_run)]
(placeholder closure, not fitted to any mill), contact radius, slip and pressure held.
usage: python3 p07_coil_sweep.py F1|F2
"""
import json, math, os, sys, time
from p4common import base_case, OUT, FGC
from p4bite import Mill, secant
from physicroll import band_width as bw, roll_thermal as rt, roll_skin, band_process as bp
from physicroll import mill_dynamics as md

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
case = base_case(CP, ())
m = Mill(case)
s0 = m.src()
st0 = m.state(s0)
model = {'hitchcock': 'hitchcock', 'experimental_mattress': 'mattress'}[st0['model']]
F0, h10, M, w = st0['force_n'], s0['exit_thickness_m'], m.mill_modulus, m.p['width_m']
u_run = s0['exit_speed_m_s']
cl0 = m.closure(s0, st0)
mu_floor = bp.tribology_objects(m.trib)[2].mu_v
h3 = os.path.join(OUT, f'h3_{CP}.json')
base_out = json.load(open(h3))['base']['out'] if os.path.exists(h3) else {}
K_kiss = base_out.get('stack.pointwise.kiss_stiffness_mean_gauge_n_m') or 0.0
Fk0 = base_out.get('stack.pointwise.kiss_force_n') or 0.0
lim = m.case['mill_limits']


def mu_of(u):
    raw = m.closure(s0, st0, speed=u)
    return max(mu_floor, s0['friction_coefficient'] + raw['friction_coefficient'] - cl0['friction_coefficient']), raw


def force(h1, **ov):
    return m.state(dict(s0, exit_thickness_m=h1, **ov), model)['force_n']


rows = []
SPEEDS = [0.3, 0.5, 1.0, 2.0, 4.0, 6.5, 9.0, 11.0, 13.0] if CP == 'F1' else [0.3, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0]
print(f'# {CP}: {s0["entry_thickness_m"]*1e6:.0f} -> {h10*1e6:.0f} um, model {st0["model"]}, F0 {F0/1e3:.0f} kN, mill modulus {M:.3g} N/m, K_kiss {K_kiss:.3g} N/m')
for u in SPEEDS:
    mu, raw = mu_of(u)
    r = {'exit_speed_m_s': u, 'friction_coefficient': mu, 'closure_friction_coefficient': raw['friction_coefficient'],
         'film_thickness_m': raw['film_thickness_m'], 'film_ratio': raw['film_ratio'], 'regime': raw['regime']}
    ov = {'friction_coefficient': mu, 'exit_speed_m_s': u}
    try:
        # (a) exit gauge at the base screw position, open gap and with the stack's kiss spring
        S0 = h10 - F0 / M
        h_open = secant(lambda h: M * (h - S0) - force(h, **ov), h10, h10 * 1.002)
        r['gauge_at_constant_gap_m'] = h_open
        r['gauge_change_percent'] = (h_open / h10 - 1) * 100
        if K_kiss:
            S0k = h10 - (F0 + Fk0) / M
            h_k = secant(lambda h: M * (h - S0k) - force(h, **ov) - (Fk0 - K_kiss * (h - h10)), h10, h10 * 1.002)
            r['gauge_change_percent_with_kiss_spring'] = (h_k / h10 - 1) * 100
        # (b) what holds the gauge at the product value: screw move, or entry tension at fixed screw
        st = m.state(dict(s0, **ov), model)
        r['force_at_gauge_n'] = st['force_n']
        r['forward_slip'] = st['forward_slip_fraction']
        r['screw_move_to_hold_gauge_m'] = -(st['force_n'] - F0) / M
        y = s0['mean_flow_stress_pa']
        g_t = lambda te: force(h10, friction_coefficient=mu, entry_tension_pa=te) - F0
        try:
            te = secant(g_t, s0['entry_tension_pa'], s0['entry_tension_pa'] * 1.05, tol=1e-8)
            ok = 0.0 <= te < y and abs(g_t(te)) < 1e-4 * F0
        except ValueError as exc:
            te, ok = None, False
            r['entry_tension_note'] = str(exc)[:120]
        r['entry_tension_to_hold_gauge_pa'] = te if ok else None
        r['entry_tension_status'] = ('FOUND' if ok else 'NOT_ATTAINABLE_BELOW_FLOW_STRESS_OR_NEGATIVE')
        if ok:
            r['entry_tension_change_percent'] = (te / s0['entry_tension_pa'] - 1) * 100
            r['entry_reel_force_n'] = te * w * s0['entry_thickness_m']
            r['inside_trim_limit_10_percent'] = abs(te / s0['entry_tension_pa'] - 1) <= FGC['tension_trim_limit_fraction']
            r['inside_entry_reel_range'] = lim['entry_reel_tension_range_n'][0] <= r['entry_reel_force_n'] <= lim['entry_reel_tension_range_n'][1]
        # (c) power, heat and strip exit temperature at the product gauge
        q, _ = m.quantities(dict(s0, **ov), st)
        heat = m.heating(dict(s0, **ov), st, q)
        r.update(motor_power_w=q['motor_power_w'], torque_per_work_roll_nm=q['torque_per_work_roll_nm'],
                 roll_surface_speed_m_s=q['roll_surface_speed_m_s'],
                 bite_heat_per_width_w_m=heat['bite_heat_per_width_w_m'],
                 strip_exit_temperature_k=heat['exit_temperature_k'])
    except ValueError as exc:
        r['status'] = 'FAILED: ' + str(exc)[:200]
    rows.append(r)
    print(json.dumps({k: (float(f'{v:.5g}') if isinstance(v, float) else v) for k, v in r.items()}), flush=True)

# ---- thermal: steady thermal crown at each speed (quasi-static) and the true transient
wm = m.case['width_model']
roll = bw._roll(wm, m.p['work_roll_radius_m'])
header = bw._header(wm)
frac = (1 - m.trib['strip_heat_fraction']) / 2
num = {'axial_cell_m': 0.01, 'radial_cells': 12}


def seg(heat, dur):
    return rt.ThermalSegment(duration_s=dur, bite_heat_per_width_w_m=heat, roll_heat_fraction_per_roll=frac,
                             strip_width_m=w, strip_centre_m=wm['roll']['barrel_length_m'] / 2,
                             coolant_temperature_k=wm['coolant_temperature_k'])


t0 = time.time()
ok_rows = [r for r in rows if 'bite_heat_per_width_w_m' in r]
for r in ok_rows:
    ss = rt.steady_state(roll, header, seg(r['bite_heat_per_width_w_m'], 1.0), **num)
    r['steady_thermal_crown_m'] = ss['thermal_crown_m']
    r['steady_max_surface_excess_k'] = max(ss['surface_temperature_k']) - wm['coolant_temperature_k']
print('steady thermal crown per speed [um]:', [(r['exit_speed_m_s'], round(r['steady_thermal_crown_m'] * 1e6, 3)) for r in ok_rows], 'seconds', round(time.time() - t0, 1))
heat_of = lambda u: _interp_heat(u)


def _interp_heat(u):
    xs = [r['exit_speed_m_s'] for r in ok_rows]
    ys = [r['bite_heat_per_width_w_m'] for r in ok_rows]
    if u <= xs[0]:
        return ys[0]
    for (xa, ya), (xb, yb) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if xa <= u <= xb:
            return ya + (yb - ya) * (u - xa) / (xb - xa)
    return ys[-1]


# coil length from the exit coil of the scenario (kinematics: 0.3 m core, 1.2 m outer at case pass)
coil = base_out and None
R_o, R_c = m.case['kinematics']['exit_coil_diameter_m'] / 2, 0.15
length = math.pi * (0.6 ** 2 - 0.15 ** 2) / h10          # exit coil 1.2 m outer, 0.3 m core (mill_limits.case_wide.coil)
u_thread = SPEEDS[0]
out_t = {}
for ramp_s in (75.0, (u_run - u_thread) / 0.5):
    n_r = 10
    segs, t_marks = [seg(_interp_heat(u_thread), 60.0)], [60.0]
    for i in range(n_r):
        u = u_thread + (u_run - u_thread) * (i + 0.5) / n_r
        segs.append(seg(_interp_heat(u), ramp_s / n_r))
    ramp_len = 0.5 * (u_thread + u_run) * ramp_s
    run_s = max(60.0, (length - 2 * ramp_len - 60.0 * u_thread) / u_run)
    segs.append(seg(_interp_heat(u_run), run_s))
    for i in range(n_r):
        u = u_run - (u_run - u_thread) * (i + 0.5) / n_r
        segs.append(seg(_interp_heat(u), ramp_s / n_r))
    total = 60.0 + 2 * ramp_s + run_s
    recs = sorted({0.0, 60.0, 60.0 + ramp_s, 60.0 + ramp_s + run_s, total}
                  | {60.0 + ramp_s + x for x in (30, 60, 120, 240, 480, 900, 1800) if x < run_s})
    t1 = time.time()
    sim = rt.simulate(roll, header, segs, initial='uniform_coolant', time_step_s=2.0, record_times_s=recs, **num)
    steady_run = [r for r in ok_rows if r['exit_speed_m_s'] == u_run][0]['steady_thermal_crown_m']
    snaps = [{'time_s': s['time_s'], 'thermal_crown_m': s['thermal_crown_m'],
              'fraction_of_steady_run_crown': s['thermal_crown_m'] / steady_run} for s in sim['snapshots']]
    out_t[f'ramp_{ramp_s:.0f}s'] = {'ramp_s': ramp_s, 'run_s': run_s, 'coil_length_m': length, 'total_s': total,
                                   'steady_run_crown_m': steady_run, 'snapshots': snaps,
                                   'relative_energy_residual': sim['relative_energy_residual'], 'wall_s': time.time() - t1}
    print(f'transient, cold roll, ramp {ramp_s:.0f} s, run {run_s:.0f} s (coil {length/1e3:.1f} km): wall {time.time()-t1:.1f} s')
    for s in snaps:
        print(f'   t {s["time_s"]:7.0f} s  thermal crown {s["thermal_crown_m"]*1e6:7.3f} um  = {s["fraction_of_steady_run_crown"]*100:5.1f} % of the steady value at run speed')

# ---- time scales of the model
ssr = rt.steady_state(roll, header, seg(_interp_heat(u_run), 1.0), **num)
zs, hs = ssr['z_m'], ssr['htc_w_m2k']
c = wm['roll']['barrel_length_m'] / 2
hm = [h for z, h in zip(zs, hs) if abs(z - c) <= w / 2]
h_mean = sum(hm) / len(hm)
rev = 2 * math.pi * m.p['work_roll_radius_m'] / (u_run / (1 + st0['forward_slip_fraction']))
ts = roll_skin.time_scales(conductivity_w_mk=wm['roll']['conductivity_w_mk'],
                           volumetric_heat_capacity_j_m3k=wm['roll']['density_kg_m3'] * wm['roll']['specific_heat_j_kgk'],
                           revolution_time_s=rev, radius_m=m.p['work_roll_radius_m'], mean_htc_w_m2k=h_mean,
                           event_durations_s=(75.0, (u_run - u_thread) / 0.5, out_t['ramp_75s']['run_s']))
print('time scales', json.dumps({k: v for k, v in ts.items() if k != 'scale_meaning'}))

# ---- reel inertia terms (inertia formula of the engine; the torque is derived here)
reels = {}
for side, R, T_pa, h in (('entry', FGC['reels']['entry']['coil_radius_m'], s0['entry_tension_pa'], s0['entry_thickness_m']),
                         ('exit', FGC['reels']['exit']['coil_radius_m'], s0['exit_tension_pa'], h10)):
    J = md.reel_inertia_kg_m2(50.0, 2700.0, w, R, 0.15, 1.0)
    J_core = 50.0
    T_force = T_pa * w * h
    row = {'coil_radius_m': R, 'inertia_kg_m2': J, 'tension_force_n': T_force}
    for name, a in (('ramp_75s', (u_run - u_thread) / 75.0), ('ramp_0.5_m_s2', 0.5)):
        strip_acc = a if side == 'exit' else a * h10 / s0['entry_thickness_m']
        tq = J * strip_acc / R
        row[name] = {'strip_acceleration_m_s2': strip_acc, 'inertia_torque_nm': tq,
                     'as_strip_force_n': tq / R, 'fraction_of_tension_force': tq / R / T_force,
                     'bare_core_fraction_of_tension_force': J_core * strip_acc / 0.15 / 0.15 / T_force}
    reels[side] = row
    print('reel', side, json.dumps(row))
json.dump({'case_pass': CP, 'sweep': rows, 'thermal_transient': out_t, 'time_scales': ts, 'reels': reels,
           'mean_htc_over_strip_w_m2k': h_mean, 'revolution_time_s': rev, 'roll_gap_solves': m.solves},
          open(os.path.join(OUT, f'p07_{CP}.json'), 'w'), indent=1)
