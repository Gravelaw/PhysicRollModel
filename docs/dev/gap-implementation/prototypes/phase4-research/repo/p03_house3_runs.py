"""House 3 finite differences: one set-up value at a time, through diagnose() (re-solved states).

usage: python3 p03_house3_runs.py F1|F2 [only=<name,name>]
Writes out/h3_<pass>.json: for every parameter and step the extracted outputs.
Two friction treatments where the oil film is involved:
  (a) friction as entered (0.03), the case's own setting (tribology.use_computed_friction false);
  (b) friction offset by the placeholder closure's change, the engine's own law
      mu(x) = mu_entered + [mu_closure(x) - mu_closure(x0)] (chatter.speed_consistent.friction_law),
      one step (no fixed point). The closure is NOT fitted to any mill.
"""
import copy, json, os, sys, time
from p4common import base_case, run, setp, getp, OUT

CP = sys.argv[1] if len(sys.argv) > 1 else 'F1'
ONLY = None
for a in sys.argv[2:]:
    if a.startswith('only='):
        ONLY = set(a[5:].split(','))
SCHED = ('F2',) if CP == 'F1' else ()

# name, kind ('rel' = multiply, 'abs' = add), steps, paths (all moved together), unit, group
PARAMS = [
    ('exit_gauge_this_pass', 'rel', (0.02, 0.05), ['pass.exit_thickness_m'] + (['schedule.0.entry_thickness_m'] if SCHED else []), '1', 'recipe'),
    ('exit_speed', 'rel', (0.02, 0.05), ['pass.exit_speed_m_s'], '1', 'recipe'),
    ('entry_tension', 'rel', (0.02, 0.05), ['pass.entry_tension_pa'], '1', 'recipe'),
    ('exit_tension', 'rel', (0.02, 0.05), ['pass.exit_tension_pa'], '1', 'recipe'),
    ('oil_inlet_temperature', 'abs', (2.0, 5.0), ['tribology.inlet_temperature_k'], 'K', 'recipe'),
    ('oil_viscosity', 'rel', (0.02, 0.05), ['tribology.lubricant.viscosity_ref_pa_s', 'lubrication.viscosity_pa_s'], '1', 'recipe'),
    ('bending_per_chock', 'abs', (1.0e4, 2.5e4), ['width_model.roll_stack.bending_n_per_chock'], 'N', 'recipe'),
    ('work_roll_ground_camber', 'camber', (2.0e-6, 5.0e-6), ['width_model.roll_stack.work_roll_ground_camber'], 'm', 'recipe'),
    ('spray_coefficient', 'rel', (0.02, 0.05), ['width_model.spray_header.spray_mean_htc_w_m2k'], '1', 'recipe'),
    ('coolant_temperature', 'abs', (2.0, 5.0), ['width_model.coolant_temperature_k'], 'K', 'recipe'),
    ('coil_start_temperature', 'abs', (2.0, 5.0), ['tribology.strip_entry_temperature_k'], 'K', 'recipe'),
    ('work_roll_radius', 'rel', (0.02, 0.035), ['pass.work_roll_radius_m'], '1', 'recipe'),
    ('roll_roughness', 'rel', (0.02, 0.05), ['tribology.surface_finish.roll_roughness_rq_m', 'lubrication.roll_roughness_rq_m'], '1', 'recipe'),
    ('entry_gauge', 'rel', (0.02, 0.05), ['pass.entry_thickness_m'], '1', 'incoming'),
    ('entry_crown', 'rel', (0.02, 0.05), ['width_model.roll_stack.entry_profile.crown_m'], '1', 'incoming'),
    ('flow_stress', 'rel', (0.02, 0.05), ['pass.mean_flow_stress_pa'], '1', 'assumption'),
    ('friction_coefficient', 'rel', (0.02, 0.05), ['pass.friction_coefficient'], '1', 'assumption'),
    ('strip_heat_fraction', 'rel', (0.02, 0.05), ['tribology.strip_heat_fraction'], '1', 'assumption'),
    ('housing_stiffness', 'rel', (0.02, 0.05), ['stand.housing_stiffness_n_m'], '1', 'assumption'),
]
FILM_PARAMS = ('exit_speed', 'oil_inlet_temperature', 'oil_viscosity', 'roll_roughness')


def perturb(case, kind, paths, delta):
    c = copy.deepcopy(case)
    for p in paths:
        if kind == 'camber':
            setp(c, p, {'form': 'parabolic', 'radius_amplitude_m': delta})
            continue
        v = getp(c, p)
        if v is None:
            raise ValueError(f'{p} is null in the base case')
        setp(c, p, v * (1.0 + delta) if kind == 'rel' else v + delta)
    return c


def lev(r, name, key):
    return getp(r, f'width.roll_stack.levels.{name}.{key}')


def extract(r):
    o = {}
    ml = r.get('mill_limits') or {}
    passes = ml.get('passes') or []
    for i, p in enumerate(passes[:2]):
        pre = 'case.' if i == 0 else 'next.'
        for k in ('force_n', 'torque_per_work_roll_nm', 'motor_power_w', 'roll_surface_speed_m_s',
                  'forward_slip_fraction', 'entry_reel_tension_n', 'exit_reel_tension_n'):
            o[pre + k] = p.get(k)
        o[pre + 'pass_status'] = p.get('pass_status')
        o[pre + 'bite_model'] = p.get('bite_model')
        for c in p.get('checks') or []:
            if c.get('margin_fraction') is not None:
                o[pre + 'margin.' + c['quantity'] + '.' + c['check']] = c['margin_fraction']
    for c in getp(ml, 'case_wide.checks', []) or []:
        if c['quantity'] == 'bending_force_n_per_chock':
            o['bending_range_status'] = c.get('status')
    for name in ('pointwise', 'kernel', 'pointwise_with_entry_tension'):
        b = lev(r, name, 'base') or {}
        pre = 'stack.' + name + '.'
        for k in ('crown_25_mm_m', 'edge_drop_m', 'kiss_force_n', 'kiss_share_of_screw_load',
                  'screw_load_n', 'strip_force_n', 'mean_gauge_m', 'edge_slice_i_units',
                  'kiss_length_per_side_m', 'status', 'range_status'):
            o[pre + k] = b.get(k)
        co = getp(b, 'low_order.coefficients_i_units')
        o[pre + 'low_order_i_units'] = co[2] if co else None
        o[pre + 'bending_for_flat_n_per_chock'] = lev(r, name, 'bending_for_flat_low_order.bending_n_per_chock')
        o[pre + 'bending_for_flat_status'] = lev(r, name, 'bending_for_flat_low_order.status')
        o[pre + 'kiss_stiffness_mean_gauge_n_m'] = lev(r, name, 'kiss_stiffness.kiss_stiffness_mean_gauge_n_m')
        o[pre + 'load_share_to_strip'] = lev(r, name, 'kiss_stiffness.load_share_to_strip')
        o[pre + 'kiss_onset_camber_m'] = lev(r, name, 'kiss_onset.added_camber.value')
        o[pre + 'kiss_onset_bending_n'] = lev(r, name, 'kiss_onset.bending.value')
        o[pre + 'open_gap_outside_strip_m'] = lev(r, name, 'kiss_onset.gap_at_case_pass_m')
        o[pre + 'heredity'] = lev(r, name, 'with_entry_profile.effective_heredity_coefficient')
        o[pre + 'exit_crown_with_entry_profile_m'] = lev(r, name, 'with_entry_profile.state.crown_25_mm_m')
        o[pre + 'bending_influence_low_order_i_units_per_kn'] = (lev(r, name, 'bending_influence.per_kn_per_chock.low_order_i_units') or [None] * 3)[2]
        o[pre + 'feedback_stiffness_pa'] = lev(r, name, 'feedback_stiffness_per_width_pa')
    ts = getp(r, 'width.thermal_steady') or {}
    o['roll.thermal_crown_m'] = ts.get('thermal_crown_m')
    o['roll.max_surface_excess_k'] = ts.get('max_surface_excess_temperature_k')
    rg = ts.get('radius_growth_m')
    o['roll.mean_radius_growth_m'] = sum(rg) / len(rg) if rg else None
    o['roll.edge_falloff_m'] = getp(ts, 'edge_falloff.edges.far.decay_length_m')
    o['shape.ripple_feedback_peak_i_units'] = getp(r, 'width.shape.nozzle_pattern_ripple.feedback_peak_i_units')
    o['shape.kernel_over_pointwise'] = getp(r, 'width.shape.width_coupling.kernel_level.feedback_stiffness_over_pointwise')
    for pre, row in (('case.', getp(r, 'process.friction.operating')),
                     ('next.', getp(r, 'process.friction.schedule.0'))):
        row = row or {}
        for k in ('film_thickness_m', 'film_ratio', 'computed_friction_coefficient',
                  'used_friction_coefficient', 'dmu_dexit_speed_per_m_s', 'regime'):
            o[pre + k] = row.get(k)
    for pre, row in (('case.', getp(r, 'process.heating.operating')),
                     ('next.', getp(r, 'process.heating.schedule.0'))):
        row = row or {}
        for k in ('exit_temperature_k', 'strip_temperature_rise_k', 'bite_heat_per_width_w_m',
                  'friction_power_per_width_w_m', 'plastic_power_per_width_w_m',
                  'heat_to_each_work_roll_per_width_w_m'):
            o[pre + k] = row.get(k)
        o[pre + 'strip_heat_fraction_computed'] = getp(row, 'heat_partition.strip_heat_fraction_computed')
    ct = getp(r, 'width.coil_temperature') or {}
    o['coil.winding_temperature_k'] = ct.get('winding_temperature_k')
    o['coil.mean_after_1h_k'] = getp(ct, 'cooling.0.mean_k')
    o['coil.hottest_after_24h_k'] = getp(ct, 'cooling.2.hottest_k')
    o['coil.radial_time_scale_s'] = getp(ct, 'time_scales.radial_s')
    o['recipe.battery_90c_status'] = getp(r, 'recipe_checks.softening.battery_90_c.status')
    o['recipe.softening_onset_status'] = getp(r, 'recipe_checks.softening.onset.status')
    ch = r.get('chatter') or {}
    o['chatter.critical_speed_no_bite_damping_m_s'] = getp(ch, 'critical_speed.without_bite_damping.critical_exit_speed_m_s')
    o['chatter.critical_speed_m_s'] = getp(ch, 'critical_speed.critical_exit_speed_m_s')
    o['chatter.speed_consistent_m_s'] = getp(ch, 'speed_consistent.speed_consistent_critical_exit_speed_m_s')
    o['chatter.growth_rate_per_s'] = getp(r, 'time_simulation.eigen_max_growth_rate_per_s')
    o['stand.strip_to_mill_modulus_ratio'] = getp(r, 'stand_modes.strip_to_mill_modulus_ratio')
    fg = r.get('foil_gauge_control') or {}
    for mode in ('constant_force', 'position'):
        s = getp(fg, f'sensitivities_by_gap_mode.{mode}') or {}
        for k in ('dh_dentry_tension_m_per_pa', 'dh_dexit_tension_m_per_pa', 'dh_dfriction_m',
                  'dh_dflow_stress_m_per_pa', 'dh_dentry_thickness', 'dh_dgap'):
            o[f'fgc.{mode}.{k}'] = s.get(k)
    o['fgc.dh_du_m_per_m_s'] = getp(fg, 'speed.dh_du_m_per_m_s')
    o['fgc.dh_dT_oil_m_per_k'] = getp(fg, 'oil_temperature.dh_dT_oil_m_per_k')
    for side in ('entry', 'exit'):
        for k in ('tension_ripple_pa', 'coil_on_span_hz', 'damping_ratio', 'reel_inertia_kg_m2',
                  'gauge_ripple_open_loop_m', 'once_per_revolution_hz'):
            o[f'reel.{side}.{k}'] = getp(fg, f'reels.{side}.{k}')
    o['loop.phase_margin_deg'] = getp(fg, 'loop.phase_margin_deg')
    o['bite.contact_length_m'] = getp(r, 'bite.contact_length_m')
    o['bite.strip_modulus_n_m'] = getp(r, 'bite.strip_modulus_n_m')
    o['bite.source'] = getp(r, 'bite.source')
    o['flags'] = r.get('flags')
    o['failed'] = [k for k, v in r.items() if isinstance(v, dict) and v.get('status') == 'FAILED'] + \
                  ['width.' + k for k, v in (r.get('width') or {}).items() if isinstance(v, dict) and v.get('status') == 'FAILED']
    return o


def main():
    base = base_case(CP, SCHED)
    path = os.path.join(OUT, f'h3_{CP}.json')
    store = json.load(open(path)) if os.path.exists(path) else {}
    r0, dt = run(base, tag='base')
    store['base'] = {'out': extract(r0), 'seconds': dt}
    mu0 = store['base']['out']['case.computed_friction_coefficient']
    mu0n = store['base']['out'].get('next.computed_friction_coefficient')
    t0 = time.time()
    for name, kind, steps, paths, unit, group in PARAMS:
        if ONLY and name not in ONLY:
            continue
        if CP == 'F2' and name == 'exit_gauge_this_pass':
            pass
        for step in steps:
            for sign in (+1, -1):
                key = f'{name}|{step:g}|{sign:+d}|a'
                try:
                    c = perturb(base, kind, paths, sign * step)
                    r, dt = run(c, tag=key)
                    store[key] = {'out': extract(r), 'seconds': dt, 'kind': kind, 'unit': unit,
                                  'group': group, 'x0': getp(base, paths[0]) if kind != 'camber' else 0.0}
                except Exception as exc:               # recorded, not worked round
                    store[key] = {'error': f'{type(exc).__name__}: {exc}', 'kind': kind, 'unit': unit, 'group': group}
                    print(key, 'ERROR', exc, flush=True)
                    continue
                if name in FILM_PARAMS:
                    keyb = f'{name}|{step:g}|{sign:+d}|b'
                    try:
                        o = store[key]['out']
                        cb = copy.deepcopy(c)
                        dmu = o['case.computed_friction_coefficient'] - mu0
                        setp(cb, 'pass.friction_coefficient', getp(base, 'pass.friction_coefficient') + dmu)
                        if SCHED and name != 'exit_speed' and mu0n is not None:
                            dmun = o['next.computed_friction_coefficient'] - mu0n
                            setp(cb, 'schedule.0.friction_coefficient', getp(base, 'schedule.0.friction_coefficient') + dmun)
                        rb, dtb = run(cb, tag=keyb)
                        store[keyb] = {'out': extract(rb), 'seconds': dtb, 'kind': kind, 'unit': unit,
                                       'group': group, 'x0': getp(base, paths[0]), 'friction_shift': dmu}
                    except Exception as exc:
                        store[keyb] = {'error': f'{type(exc).__name__}: {exc}', 'kind': kind, 'unit': unit, 'group': group}
                        print(keyb, 'ERROR', exc, flush=True)
                json.dump(store, open(path, 'w'))
                print(key, round(dt, 1), 's; elapsed', round(time.time() - t0), flush=True)
    json.dump(store, open(path, 'w'))
    print('done', CP, len(store), 'entries')


if __name__ == '__main__':
    main()
