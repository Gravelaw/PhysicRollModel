"""Phase 4b planner prototype c02: coil timeline of the final pass F2 (mill-data base case),
the roll-temperature transient through it (roll_thermal.simulate) with refinement in time step,
ramp segments and grid, and the roll stack re-solved on the thermal camber of each recorded time
(pointwise and kernel levels: base state and bending for a flat low-order profile).
Assumed (not in the scenario): thread speed 0.3 m/s, thread length 12 m, 20 s with tension coming
on at thread speed, ramps at 0.5 m/s2 (gauge-control fixture) and 75 s (one listing), tail-out
speed 0.3 m/s, 15 m of tail, a 10-wrap heel on a 0.15 m core. Friction fixed (as entered): bite
heat per width proportional to speed (force and slip unchanged).
usage: PYTHONPATH=<worktree>:. python3 c02_coil.py [ramp_s]"""
import math, pickle, sys, time, json
from physicroll import roll_thermal as rt, band_width as bw, band_roll_stack as brs
cap = pickle.load(open('c01_F2.pkl', 'rb'))
case, w = cap['case'], cap['w']
p = case['pass']
H, h, u_run, b = p['entry_thickness_m'], p['exit_thickness_m'], p['exit_speed_m_s'], p['width_m']
q_run, frac = cap['bite_heat_per_width_w_m'], cap['roll_heat_fraction_per_roll']
R_u, r_u = case['kinematics']['entry_coil_diameter_m'] / 2, 0.15
U_TH, L_TH, T_TON, U_T, L_TAIL, N_HEEL = 0.3, 12.0, 20.0, 0.3, 15.0, 10
A = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5          # m/s2 (exit strip)
# ---------------------------------------------------------------- timeline (exit-strip frame)
L_entry_total = math.pi * (R_u ** 2 - r_u ** 2) / H                       # entry strip on the spool
L_exit_total = L_entry_total * H / h
t_up = (u_run - U_TH) / A; L_up = 0.5 * (u_run + U_TH) * t_up
t_dn = t_up; L_dn = L_up
L_heel_entry = N_HEEL * 2 * math.pi * (r_u + N_HEEL * H / 2)
L_tail = L_TAIL
L_thread = L_TH + U_TH * T_TON
L_run = L_exit_total - L_heel_entry * H / h - L_thread - L_up - L_dn - L_tail
t_run = L_run / u_run
# trigger: entry strip left on the spool when the slow-down starts
L_rem_trig = (L_dn + L_tail) * h / H + L_heel_entry
R_trig = math.sqrt(r_u ** 2 + H * L_rem_trig / math.pi)
phases = [('thread', L_TH / U_TH, L_TH), ('tension_on', T_TON, U_TH * T_TON), ('ramp_up', t_up, L_up),
          ('run', t_run, L_run), ('slow_down', t_dn, L_dn), ('tail', L_tail / U_T, L_tail)]
tot_t = sum(x[1] for x in phases); tot_L = sum(x[2] for x in phases)
print(f'F2 {H*1e6:.0f}->{h*1e6:.0f} um, run {u_run} m/s, ramp {A} m/s2 ({t_up:.1f} s): coil {L_exit_total/1e3:.2f} km exit, '
      f'trigger at entry radius {R_trig*1e3:.2f} mm ({(R_trig-r_u)*1e3:.2f} mm above core, {(R_trig-r_u)/H:.0f} wraps), heel {L_heel_entry:.1f} m entry')
for n, t, L in phases:
    print(f'  {n:10s} {t:9.1f} s {L:10.1f} m  {100*L/tot_L:6.3f} % of exit length  {100*t/tot_t:6.2f} % of time')
# ---------------------------------------------------------------- heat history
roll = bw._roll(w, p['work_roll_radius_m']); header = bw._header(w)
centre = w['strip_centre_m'] or roll.barrel_length_m / 2
def seg(u, dur):
    return rt.ThermalSegment(duration_s=dur, bite_heat_per_width_w_m=q_run * u / u_run,
                             roll_heat_fraction_per_roll=frac, strip_width_m=b, strip_centre_m=centre,
                             coolant_temperature_k=w['coolant_temperature_k'])
def segments(n_ramp):
    s = [seg(U_TH, L_TH / U_TH + T_TON)]
    for i in range(n_ramp):
        s.append(seg(U_TH + (u_run - U_TH) * (i + 0.5) / n_ramp, t_up / n_ramp))
    s.append(seg(u_run, t_run))
    for i in range(n_ramp):
        s.append(seg(u_run - (u_run - U_TH) * (i + 0.5) / n_ramp, t_dn / n_ramp))
    s.append(seg(U_T, L_tail / U_T))
    return s
t_th = L_TH / U_TH + T_TON
marks = sorted({0.0, t_th, t_th + t_up, t_th + t_up + 60, t_th + t_up + 120, t_th + t_up + 300,
                t_th + t_up + 600, t_th + t_up + 1200, t_th + t_up + 2400, t_th + t_up + t_run,
                t_th + t_up + t_run + t_dn, tot_t} | {t_th + t_up * k / 4 for k in range(1, 4)})
marks = [m for m in marks if m <= tot_t]
runs = {}
for name, kw in (('engine grid 5mm/16, dt 2 s, 10 ramp segs', dict(axial_cell_m=0.005, radial_cells=16, time_step_s=2.0, n=10)),
                 ('engine grid, dt 1 s, 10 segs', dict(axial_cell_m=0.005, radial_cells=16, time_step_s=1.0, n=10)),
                 ('engine grid, dt 2 s, 40 segs', dict(axial_cell_m=0.005, radial_cells=16, time_step_s=2.0, n=40)),
                 ('coarse 10mm/12, dt 2 s, 10 segs', dict(axial_cell_m=0.01, radial_cells=12, time_step_s=2.0, n=10)),
                 ('engine grid, dt 10 s, 10 segs', dict(axial_cell_m=0.005, radial_cells=16, time_step_s=10.0, n=10))):
    n = kw.pop('n'); t0 = time.time()
    sim = rt.simulate(roll, header, segments(n), initial='uniform_coolant', record_times_s=marks,
                      expansion_constraint=w['roll']['expansion_constraint'], **kw)
    runs[name] = (sim, time.time() - t0)
    print(f'{name}: wall {time.time()-t0:.1f} s, residual {sim["relative_energy_residual"]:.2e}; crown um at marks:',
          ' '.join(f'{s["time_s"]:.0f}:{s["thermal_crown_m"]*1e6:.3f}' for s in sim['snapshots']), flush=True)
ref = runs['engine grid, dt 1 s, 10 segs'][0]
for name, (sim, _) in runs.items():
    d = max(abs(a['thermal_crown_m'] - b2['thermal_crown_m']) for a, b2 in zip(sim['snapshots'], ref['snapshots']))
    print(f'  max |crown - dt1 run| {name}: {d*1e9:.2f} nm')
# ---------------------------------------------------------------- the roll stack along the coil
sim = runs['engine grid 5mm/16, dt 2 s, 10 ramp segs'][0]
z = sim['z_m']
sp, wc, bite = cap['sp'], cap['wc'], cap['bite']
lim = case['mill_limits']['bending_force_range_n_per_chock']
rows = []
t0 = time.time()
for snap in sim['snapshots']:
    steady = {'z_m': z, 'healthy_radius_growth_m': snap['radius_growth_m'], 'strip_centre_m': centre}
    ctx, why = brs._setup(case, w, sp, steady, bite)
    out = {'time_s': snap['time_s'], 'crown_um': snap['thermal_crown_m'] * 1e6}
    for lvl, (k_fb, reason) in brs._levels_k(sp, wc).items():
        if k_fb is None:
            out[lvl] = reason; continue
        st = ctx['stack']; h_ref = p['exit_thickness_m']
        t1 = time.time()
        base = st.solve(k_fb, held=('centre_gauge', h_ref))
        held = brs._held_for_moves(ctx['held_kind'], base, st, h_ref)
        bf = brs.bending_for_flat(st, k_fb, base, held, lim, 'mill_limits')
        out[lvl] = {'kiss_kN': base['kiss_force_n'] / 1e3, 'bend_kN': (bf.get('bending_n_per_chock') or float('nan')) / 1e3,
                    'status': bf.get('status'), 'solves': st.solves, 'sec': time.time() - t1}
    rows.append(out)
    print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items()}), flush=True)
print('stack along the coil: %d times, %.1f s' % (len(rows), time.time() - t0))
