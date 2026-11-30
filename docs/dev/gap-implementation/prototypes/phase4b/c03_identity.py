"""Phase 4b planner prototype c03: identity checks for the stack along the coil. (a) the stack on
the engine's own steady thermal state through the c02 path equals the diagnose() result; (b) the
steady state of roll_thermal.steady_state at run heat against the transient's long-time value.
usage: PYTHONPATH=<worktree>:. python3 c03_identity.py"""
import pickle
from physicroll import roll_thermal as rt, band_width as bw, band_roll_stack as brs
cap = pickle.load(open('c01_F2.pkl', 'rb'))
case, w, sp, wc, bite, steady = (cap[k] for k in ('case', 'w', 'sp', 'wc', 'bite', 'steady'))
p = case['pass']; lim = case['mill_limits']['bending_force_range_n_per_chock']
print('engine steady crown', steady.get('healthy_thermal_crown_m'), 'keys has ends', 'roll_ends' in w and w.get('roll_ends'))
ctx, why = brs._setup(case, w, sp, steady, bite)
for lvl, (k, r) in brs._levels_k(sp, wc).items():
    st = ctx['stack']; base = st.solve(k, held=('centre_gauge', p['exit_thickness_m']))
    bf = brs.bending_for_flat(st, k, base, ('centre_gauge', p['exit_thickness_m']), lim, 'mill_limits')
    print('engine steady through c02 path', lvl, base['kiss_force_n'], bf['bending_n_per_chock'], 'diagnose', cap['stack_summary'][lvl])
th = bw._Thermal(case, w, cap['bite_heat_per_width_w_m'], cap['roll_heat_fraction_per_roll'])
ss = th.steady([1.0] * th.count)
print('steady_state via _Thermal crown', ss['thermal_crown_m'], 'kw', {k: v for k, v in th.kw.items() if k != 'rows'})
roll = bw._roll(w, p['work_roll_radius_m']); header = bw._header(w)
seg = rt.ThermalSegment(duration_s=1.0, bite_heat_per_width_w_m=cap['bite_heat_per_width_w_m'], roll_heat_fraction_per_roll=cap['roll_heat_fraction_per_roll'],
                        strip_width_m=p['width_m'], strip_centre_m=th.centre, coolant_temperature_k=w['coolant_temperature_k'])
ss2 = rt.steady_state(roll, header, seg, axial_cell_m=0.005, radial_cells=16, expansion_constraint=w['roll']['expansion_constraint'])
print('steady_state plain call crown', ss2['thermal_crown_m'], 'levels', th.levels[:5], 'flow exponent etc', [k for k in w['spray_header'] if w['spray_header'][k] is not None])
