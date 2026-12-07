"""Engine runs for the note idealisations-against-real-mills.md (2026-12-07). Read-only.

Each run is one worked example of ``scenarios/`` with ONE input changed to what a real foil mill
may have, on the app's quick profile (``band_plain.apply_profile(case, 'quick')``), through
``band_diagnosis.diagnose``. Nothing is written into the repository: every result goes to the
work directory (``--work``, default ``$TMPDIR/ia_runs`` or the system temporary directory).

Run from the repository root:
    PYTHONDONTWRITEBYTECODE=1 python3 docs/dev/gap-implementation/prototypes/idealisations-audit/ia_runs.py --work <dir>
    ... --only ac_base,ac_modulus_m30      (some runs only; the others are read from <dir>)
    ... --report                           (no run: print the tables from <dir>)

At most three runs at once (``--jobs``, default 3). A set-up run computes each pass of its route
as a sub-state inside its own process (no pool inside a pool).

Every number tagged [by run] in the note is printed by this script.
"""
import argparse
import copy
import json
import math
import multiprocessing
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))

F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
EDGE_SAMPLE_M = 0.03       # the healthy roll growth is read 30 mm inside each strip edge
F1_PREFIX = 'F1 '


# ============================================================================= the cases
def _load(name):
    return json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json').read_text())


def _ac():
    """The along-coil worked example with its route cut to the two foil passes F1 and F2
    (the roughing rows S1 to S3 are left out to keep the run short); along the coil for F2."""
    c = _load('along_coil')
    labels = c['setup_check']['route_labels']
    c['setup_check']['route_labels'] = [x for x in labels if x.startswith(F1_PREFIX) or x == F2]
    c['setup_check']['per_pass_workers'] = 1
    return c


def _equal_positions(barrel, pitch):
    n = int(math.floor(barrel / pitch + 1e-9))
    x0 = (barrel - (n - 1) * pitch) / 2
    return [x0 + i * pitch for i in range(n)]


def _with_layout(c, factors_fn):
    h = c['width_model']['spray_header']
    xs = _equal_positions(c['width_model']['roll']['barrel_length_m'], h['nozzle_pitch_m'])
    h['nozzle_positions_m'] = xs
    h['flow_factors'] = [factors_fn(i, len(xs)) for i in range(len(xs))]
    return c


# fixed "random" spread of +-10 % (one draw, written out so that the run is reproducible)
SPREAD = [1.06, 0.93, 1.09, 0.97, 0.91, 1.04, 1.10, 0.95, 1.02, 0.90, 1.07, 0.98, 0.94, 1.05,
          1.01, 0.92, 1.08, 0.96, 1.03, 0.99, 0.90, 1.10, 0.95, 1.06, 0.93, 1.04, 0.97, 1.09,
          1.00, 0.94, 1.05, 0.98]


def m_modulus(c):          # mill modulus -30 %: 2.308e9 -> 1.615e9 N/m through the housing spring
    s = c['stand']
    m = 0.7 / (2 * (1 / s['work_backup_contact_stiffness_n_m'] + 1 / s['housing_stiffness_n_m']))
    s['housing_stiffness_n_m'] = 1 / (1 / (2 * m) - 1 / s['work_backup_contact_stiffness_n_m'])
    return c


def m_entry_temp(c):       # the coil comes in 20 K warmer
    c['tribology']['strip_entry_temperature_k'] += 20.0
    return c


def m_radius(c):           # a work-roll pair near the end of its life: 270 -> 250 mm
    c['pass']['work_roll_radius_m'] = 0.125
    return c


def m_camber(c):           # 20 um of ground camber on the radius of each work roll
    c['width_model']['roll_stack']['work_roll_ground_camber'] = {
        'form': 'parabolic', 'radius_amplitude_m': 20e-6}
    return c


def m_offcentre(c):        # the strip runs 10 mm off the mill centre
    c['width_model']['strip_centre_m'] = c['width_model']['roll']['barrel_length_m'] / 2 + 0.010
    return c


def m_wedge(c):            # 1 % wedge of the incoming strip (0.3 um on 30 um)
    c['width_model']['roll_stack']['entry_wedge_m'] = 0.01 * c['pass']['entry_thickness_m']
    return c


def m_rough(c):            # a roll polished in the campaign: Rq 0.15 -> 0.10 um
    c['lubrication']['roll_roughness_rq_m'] = 1.0e-7
    c['tribology']['surface_finish']['roll_roughness_rq_m'] = 1.0e-7
    return c


def m_visc(c):             # oil 20 % more viscous (tramp oil)
    c['lubrication']['viscosity_pa_s'] *= 1.2
    c['tribology']['lubricant']['viscosity_ref_pa_s'] *= 1.2
    return c


def m_steady(c):           # the coil starts on rolls already warm
    c['setup_check']['along_coil']['roll_start'] = 'steady'
    return c


def m_gradient(c):         # header fed from one end: flow 1.10 at nozzle 1 falling to 0.90
    return _with_layout(c, lambda i, n: 1.10 - 0.20 * i / (n - 1))


TILT_TRIGGER_M = 1e-9      # a tilt of 0.001 um: it only makes the full-length roll model apply


def m_trigger(c):          # the full-length roll model on the symmetric case
    c['width_model']['roll_stack']['screw_position_difference_m'] = TILT_TRIGGER_M
    return c


def m_gradient_full(c):    # the header fed from one end, seen by the full-length roll model
    return m_trigger(m_gradient(c))


def m_bur(c):              # backup rolls ground down: 750 -> 700 mm
    c['kinematics']['backup_roll_diameter_m'] = 0.70
    return c


def m_both_rolls(c):       # the same weak nozzle on both work rolls
    c['width_model']['rolls_carrying_stripe'] = 2
    return c


def m_spread(c):           # every nozzle within +-10 % of the nominal flow
    return _with_layout(c, lambda i, n: SPREAD[i % len(SPREAD)])


def m_obs_shift(c):        # band positions read from a strip edge that ran 15 mm off
    o = c['observation']
    o['band_positions_across_width_m'] = [x + 0.015 for x in o['band_positions_across_width_m']]
    return c


BUR_OTHER_M = 0.72         # the second backup roll (the entered one is 0.75 m)


def _bur_obs(c, base):
    """Transverse marks once per revolution of the 0.72 m backup roll, seen at two speeds."""
    pitch = base['bur_pitch_one_mark_m'] * BUR_OTHER_M / base['bur_diameter_m']
    o = c['observation']
    o.update({'orientation': 'transverse', 'faces': 'one', 'first_seen': 'bite_exit',
              'band_positions_across_width_m': [],
              'pitch_observations': [{'exit_speed_m_s': 10.0, 'pitch_m': pitch},
                                     {'exit_speed_m_s': 13.0, 'pitch_m': pitch}],
              'disappears_after_work_roll_change': False})
    for k in ('lengthwise_continuity', 'intermittent_duration_s', 'positions_repeat_across_coils',
              'positions_change_after_work_roll_change', 'changes_with_coolant_zone_switching',
              'appearance', 'visible_only_after_tension_release',
              'changes_after_roll_wiper_cleaning', 'tracks_speed_changes'):
        o[k] = None
    return c


def m_bur_other(c, base):  # the tool knows one backup-roll diameter: 0.75 m
    return _bur_obs(c, base)


def m_bur_same(c, base):   # the same marks with the marked roll's own diameter entered
    c = _bur_obs(c, base)
    c['kinematics']['backup_roll_diameter_m'] = BUR_OTHER_M
    return c


# name: (case loader, path, modifier or None, needs base summary, base name)
RUNS = {
    'ac_base':          (_ac, 'setup', None, None),
    'ac_modulus_m30':   (_ac, 'setup', m_modulus, None),
    'ac_entry_temp_p20': (_ac, 'setup', m_entry_temp, None),
    'ac_radius_125':    (_ac, 'setup', m_radius, None),
    'ac_camber_p20':    (_ac, 'setup', m_camber, None),
    'ac_offcentre_10':  (_ac, 'setup', m_offcentre, None),
    'ac_wedge_1pct':    (_ac, 'setup', m_wedge, None),
    'ac_rough_010':     (_ac, 'setup', m_rough, None),
    'ac_visc_p20':      (_ac, 'setup', m_visc, None),
    'ac_steady_start':  (_ac, 'setup', m_steady, None),
    'ac_flow_gradient': (_ac, 'setup', m_gradient, None),
    'ac_bur_070':       (_ac, 'setup', m_bur, None),
    'ac_full_trigger':  (_ac, 'setup', m_trigger, None),
    'ac_flow_gradient_full': (_ac, 'setup', m_gradient_full, None),
    'rh_base':          (lambda: _load('realistic_header'), 'diagnosis', None, None),
    'rh_both_rolls':    (lambda: _load('realistic_header'), 'diagnosis', m_both_rolls, None),
    'rh_flow_spread':   (lambda: _load('realistic_header'), 'diagnosis', m_spread, None),
    'rh_obs_shift_15':  (lambda: _load('realistic_header'), 'diagnosis', m_obs_shift, None),
    'rh_bur_other':     (lambda: _load('realistic_header'), 'diagnosis', m_bur_other, 'rh_base'),
    'rh_bur_same':      (lambda: _load('realistic_header'), 'diagnosis', m_bur_same, 'rh_base'),
    'tc_base':          (lambda: _load('thin_gauge_chatter'), 'diagnosis', None, None),
    'tc_modulus_m30':   (lambda: _load('thin_gauge_chatter'), 'diagnosis', m_modulus, None),
}
BASE_OF = {'ac': 'ac_base', 'rh': 'rh_base', 'tc': 'tc_base'}


# ============================================================================= extraction
def _get(d, *path):
    for k in path:
        if isinstance(d, dict):
            d = d.get(k)
        elif isinstance(d, list) and isinstance(k, int) and -len(d) <= k < len(d):
            d = d[k]
        else:
            return None
    return d


def _mean_on_strip(z, v, a, b):
    xs = [y for x, y in zip(z, v) if a - 1e-9 <= x <= b + 1e-9]
    return sum(xs) / len(xs) if xs else None


def _at(z, v, x):
    """Linear interpolation of the profile ``v`` on the grid ``z`` at ``x``."""
    for i in range(len(z) - 1):
        if z[i] <= x <= z[i + 1]:
            t = (x - z[i]) / (z[i + 1] - z[i])
            return v[i] + t * (v[i + 1] - v[i])
    return None


def summary(r):
    """The numbers of one result the note quotes (a flat dict)."""
    s = {}
    b = r.get('bite') or {}
    s['force_n'] = b.get('separating_force_n')
    s['forward_slip'] = b.get('forward_slip_fraction')
    s['strip_modulus_n_m'] = b.get('strip_modulus_n_m')
    s['contact_length_m'] = b.get('contact_length_m')
    s['mill_modulus_n_m'] = _get(r, 'stand_modes', 'mill_modulus_n_m')
    nf = _get(r, 'stand_modes', 'natural_frequencies') or {}
    s['third_octave_hz'] = nf.get('third_octave_candidate_hz')
    s['fifth_octave_hz'] = nf.get('fifth_octave_candidate_hz')
    for k in ('with_bite_damping', 'without_bite_damping'):
        s[f'critical_speed_{k}_m_s'] = _get(r, 'chatter', k, 'critical_exit_speed_m_s')
        s[f'onset_hz_{k}'] = _get(r, 'chatter', k, 'onset_frequency_hz')
    op = _get(r, 'process', 'heating', 'operating') or {}
    for k in ('exit_temperature_k', 'strip_temperature_rise_k', 'bite_heat_per_width_w_m'):
        s[k] = op.get(k)
    fr = _get(r, 'process', 'friction', 'operating') or {}
    for k in ('film_ratio', 'film_thickness_m', 'computed_friction_coefficient', 'regime'):
        s[k] = fr.get(k)
    for h in r.get('hypotheses') or []:
        s['score.' + h['id']] = h.get('score')
        s['standing.' + h['id']] = h.get('standing')
        if h['id'] == 'backup_roll_borne_marks':
            s['bur_pitch_one_mark_m'] = _get(h, 'model_prediction', 'pitch_one_mark_m')
            s['bur_diameter_m'] = _get(h, 'model_prediction', 'roll_diameter_m')
            for e in h.get('evidence') or []:
                if e.get('criterion', '').startswith('pitch = pi*D_b'):
                    s['bur_pitch_verdict'] = e.get('verdict')
                    s['bur_pitch_observed'] = e.get('observed')
    s['leading'] = [h['id'] for h in (r.get('hypotheses') or [])[:3]]
    ts = _get(r, 'width', 'thermal_steady') or {}
    s['thermal_crown_m'] = ts.get('thermal_crown_m')
    s['healthy_thermal_crown_m'] = ts.get('healthy_thermal_crown_m')
    if ts.get('z_m'):
        a, e = ts['strip_start_m'], ts['strip_end_m']
        z, g = ts['z_m'], ts['healthy_radius_growth_m']
        s['healthy_mean_growth_on_strip_m'] = _mean_on_strip(z, g, a, e)
        s['healthy_growth_near_edge_m'] = _at(z, g, a + EDGE_SAMPLE_M)
        s['healthy_growth_far_edge_m'] = _at(z, g, e - EDGE_SAMPLE_M)
        s['ripple_peak_to_peak_m'] = _get(ts, 'nozzle_pattern_ripple', 'peak_to_peak_m')
        s['stripe_peaks_m'] = [x.get('peak_deviation_m') for x in ts.get('stripes') or []]
    sh = _get(r, 'width', 'shape') or {}
    s['stripe_i_units_with_feedback'] = _get(sh, 'steady', 'feedback_peak_i_units')
    s['stripe_i_units_linear_feedback'] = _get(sh, 'steady', 'linear_feedback_peak_i_units')
    s['stripe_peak_radius_m'] = _get(sh, 'steady', 'peak_radius_deviation_m')
    s['steady_status'] = _get(sh, 'steady', 'status')
    s['ripple_i_units_with_feedback'] = _get(sh, 'nozzle_pattern_ripple', 'feedback_peak_i_units')
    s['ripple_status'] = _get(sh, 'nozzle_pattern_ripple', 'status')
    pm = _get(r, 'width', 'positions', 'position_matches') or {}
    s['position_match'] = {k: v.get('status') for k, v in pm.items()
                           if k in ('steady_stripes', 'blocked_or_low_level_nozzles',
                                    'event_nozzles')}
    s['position_tolerance_m'] = _get(r, 'width', 'positions', 'tolerance_m')
    for lv in ('pointwise', 'kernel'):
        L = _get(r, 'width', 'roll_stack', 'levels', lv) or {}
        base = L.get('base') or {}
        p = f'stack.{lv}.'
        for k in ('kiss_force_n', 'screw_load_n', 'crown_25_mm_m', 'edge_drop_m',
                  'kiss_share_of_screw_load'):
            s[p + k] = base.get(k)
        s[p + 'low_order_c2_i_units'] = (_get(base, 'low_order', 'coefficients_i_units')
                                         or [None, None, None])[2]
        bf = L.get('bending_for_flat_low_order') or {}
        s[p + 'bending_for_flat_n'] = bf.get('bending_n_per_chock')
        s[p + 'bending_for_flat_status'] = bf.get('status')
        s[p + 'bending_influence_per_kn'] = _get(L, 'bending_influence', 'per_kn_per_chock')
        s[p + 'kiss_stiffness_n_m'] = _get(L, 'kiss_stiffness', 'kiss_stiffness_mean_gauge_n_m')
        fl = L.get('full_length') or {}
        if fl and not fl.get('not_supplied'):
            s[p + 'full_length'] = _thin(fl)
    sc = r.get('setup_check') or {}
    for p in sc.get('passes') or []:
        tag = 'F2' if p['label'] == F2 else p['label'].split()[0]
        for row in p['rows']:
            v = {'value': row.get('value'), 'limit': row.get('limit'), 'reason': row.get('reason'),
                 'margin_fraction': row.get('margin_fraction'), 'status': row.get('status')}
            if row.get('estimates'):
                v['estimates'] = [{k: e.get(k) for k in ('name', 'value', 'rss', 'margin_fraction')
                                   if k in e} for e in row['estimates']]
            s[f'row.{tag}.{row["class_id"]}'] = v
    for p in _get(sc, 'gauge_tolerance', 'passes') or []:
        tag = 'F2' if p['label'] == F2 else p['label'].split()[0]
        s[f'gauge.{tag}.elasticities'] = p.get('elasticities')
        s[f'gauge.{tag}.friction_slope_per_m_s'] = p.get('friction_slope_per_m_s')
        s[f'gauge.{tag}.mill_modulus_n_m'] = p.get('mill_modulus_n_m')
        s[f'gauge.{tag}.budget_sum'] = {k: _get(v, 'sum') for k, v in (p.get('budgets') or {}).items()}
        s[f'gauge.{tag}.budget_rss'] = {k: _get(v, 'rss') for k, v in (p.get('budgets') or {}).items()}
    for p in _get(sc, 'flatness', 'passes') or []:
        tag = 'F2' if p['label'] == F2 else p['label'].split()[0]
        s[f'flatness.{tag}'] = p.get('levels')
    ac = _get(sc, 'along_coil', 'passes', F2) or {}
    ss = ac.get('speed_states') or {}
    for end, states in (ss.get('states') or {}).items():
        rows = []
        for st in states:
            rows.append({'u': st.get('exit_speed_m_s'), 'status': st.get('status'),
                         'mu': st.get('friction_coefficient'), 'force_n': st.get('force_n'),
                         'T_exit_k': st.get('strip_exit_temperature_k'),
                         'dh_gap_open': _get(st, 'held_screw', 'gap_open', 'change_fraction'),
                         'dh_rolls_touch': _get(st, 'held_screw', 'rolls_touch', 'change_fraction'),
                         'screw_move_m': _get(st, 'held_gauge', 'screw_move_m', 'gap_open')})
        s[f'speed_states.{end}'] = rows
    cr = _get(ac, 'crown', 'by_end', 'friction_held') or {}
    s['along.crown'] = {k: v for k, v in (cr.get('crown') or {}).items() if k != 'ramps'}
    for lv in ('pointwise', 'kernel'):
        rows = _get(cr, 'levels', lv, 'rows') or []
        s[f'along.bending.{lv}'] = [
            {'t': x.get('time_s'), 'phase': x.get('phase'), 'crown_m': x.get('crown_m'),
             'bending_n': x.get('bending_for_flat_n_per_chock'),
             'status': x.get('bending_status'), 'kiss_n': x.get('kiss_force_n')} for x in rows]
    ct = _get(r, 'width', 'coil_temperature') or {}
    s['coil.winding_temperature_k'] = ct.get('winding_temperature_k')
    s['coil.ambient_k'] = _get(r, 'inputs', 'width_model', 'coil_thermal', 'ambient_temperature_k')
    s['coil.cooling'] = [{k: x.get(k) for k in ('time_s', 'hottest_k', 'mean_k')}
                         for x in ct.get('cooling') or []]
    s['coil.limits'] = [{k: x.get(k) for k in ('limit', 'limit_k', 'source')}
                        for x in ct.get('limit_rows') or []]
    tl = ac.get('timeline') or {}
    s['along.total_time_s'] = tl.get('total_time_s')
    s['along.exit_length_m'] = _get(tl, 'coil', 'exit_length_m')
    return s


def _scalars(d):
    """The scalar entries of a dict, and the order-2 coefficient of ``low_order_i_units``."""
    if not isinstance(d, dict):
        return d
    out = {k: v for k, v in d.items() if not isinstance(v, (list, dict))}
    lo = d.get('low_order_i_units')
    if isinstance(lo, list) and len(lo) > 2:
        out['order2_i_units'] = lo[2]
    return out


def _thin(d, depth=0):
    """Scalars and short lists of a nested dict (profiles left out)."""
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            if k in ('basis', 'limitations', 'frame', 'profile', 'zone_readings', 'i_units'):
                continue
            t = _thin(v, depth + 1)
            if t is not None:
                out[k] = t
        return out or None
    if isinstance(d, list):
        return d if len(d) <= 4 and all(not isinstance(x, (dict, list)) for x in d) else None
    return d


# ============================================================================= running
def run_one(args):
    name, work = args
    from physicroll import band_diagnosis as bd, band_plain as bpl
    loader, path, mod, needs = RUNS[name]
    case = loader()
    if mod is not None:
        if needs:
            base = json.loads((Path(work) / f'{needs}.summary.json').read_text())
            case = mod(case, base)
        else:
            case = mod(case)
    case, _ = bpl.apply_profile(case, 'quick')
    t = time.time()
    r = bd.diagnose(copy.deepcopy(case), path=path)
    dt = time.time() - t
    s = summary(r)
    s['_seconds'] = round(dt, 1)
    s['_path'] = path
    (Path(work) / f'{name}.result.json').write_text(json.dumps(r))
    (Path(work) / f'{name}.summary.json').write_text(json.dumps(s, indent=1, sort_keys=True))
    return name, dt


def run_all(names, work, jobs):
    first = [n for n in names if not RUNS[n][3]]
    second = [n for n in names if RUNS[n][3]]
    ctx = multiprocessing.get_context('spawn')
    for batch in (first, second):
        if not batch:
            continue
        with ctx.Pool(min(jobs, len(batch))) as pool:
            for name, dt in pool.imap_unordered(run_one, [(n, str(work)) for n in batch]):
                print(f'  ran {name}: {dt:.1f} s', flush=True)


# ============================================================================= report
def fmt(v, scale=1.0, digits=4):
    if v is None:
        return 'none'
    if isinstance(v, str):
        return v
    return f'{v * scale:.{digits}g}'


def pct(a, b):
    if a in (None, 0) or b is None or isinstance(a, str) or isinstance(b, str):
        return ''
    return f' ({(b / a - 1) * 100:+.1f} %)'


def line(label, a, b, scale=1.0, unit='', digits=4):
    print(f'    {label}: {fmt(a, scale, digits)} -> {fmt(b, scale, digits)} {unit}{pct(a, b)}')


def row(label, s0, s1, key, field='value', scale=1.0, unit='', digits=4):
    a, b = (s0.get(key) or {}), (s1.get(key) or {})
    extra = ''
    if field == 'value':
        extra = (f'; margin {fmt(a.get("margin_fraction"), 100, 3)} -> '
                 f'{fmt(b.get("margin_fraction"), 100, 3)} % of the limit; '
                 f'{a.get("status")} -> {b.get("status")}')
    print(f'    {label}: {fmt(a.get(field), scale, digits)} -> {fmt(b.get(field), scale, digits)} '
          f'{unit}{pct(a.get(field), b.get(field))}{extra}')


def est(label, s0, s1, key, scale=1.0, unit=''):
    a, b = (s0.get(key) or {}).get('estimates') or [], (s1.get(key) or {}).get('estimates') or []
    for x, y in zip(a, b):
        print(f'    {label} [{x["name"]}]: {fmt(x.get("value"), scale)} -> '
              f'{fmt(y.get("value"), scale)} {unit}{pct(x.get("value"), y.get("value"))}')


def stack(s0, s1, lv='pointwise'):
    p = f'stack.{lv}.'
    line(f'{lv}: kiss force', s0.get(p + 'kiss_force_n'), s1.get(p + 'kiss_force_n'), 1e-3, 'kN')
    line(f'{lv}: screw load', s0.get(p + 'screw_load_n'), s1.get(p + 'screw_load_n'), 1e-3, 'kN')
    line(f'{lv}: crown (centre minus 25 mm from the edge)', s0.get(p + 'crown_25_mm_m'),
         s1.get(p + 'crown_25_mm_m'), 1e6, 'um')
    line(f'{lv}: order-2 flatness at the bending in use', s0.get(p + 'low_order_c2_i_units'),
         s1.get(p + 'low_order_c2_i_units'), 1, 'I-units')
    line(f'{lv}: bending for a flat strip', s0.get(p + 'bending_for_flat_n'),
         s1.get(p + 'bending_for_flat_n'), 1e-3,
         f'kN per chock [{s0.get(p + "bending_for_flat_status")} -> '
         f'{s1.get(p + "bending_for_flat_status")}]')


def flat(s0, s1, tag='F2'):
    a, b = s0.get(f'flatness.{tag}') or {}, s1.get(f'flatness.{tag}')
    for lv in ('pointwise', 'kernel'):
        x = (a.get(lv) or {}).get('value_i_units')
        y = None if not b else (b.get(lv) or {}).get('value_i_units')
        line(f'{tag} flatness row, {lv} level', x, y, 1, 'I-units')


def full_length(s, lv):
    fl = s.get(f'stack.{lv}.full_length') or {}
    st, tl, ti = fl.get('state') or {}, fl.get('tilt_for_level_strip') or {}, \
        fl.get('tilt_influence') or {}
    print(f'    full-length stack, {lv}: kiss {fmt(st.get("kiss_force_near_side_n"), 1e-3)} kN '
          f'near, {fmt(st.get("kiss_force_far_side_n"), 1e-3)} kN far; screw load '
          f'{fmt(st.get("screw_load_near_side_n"), 1e-3)} / '
          f'{fmt(st.get("screw_load_far_side_n"), 1e-3)} kN; exit wedge '
          f'{fmt(st.get("exit_wedge_m"), 1e6)} um; edge I-units near '
          f'{fmt(st.get("edge_slice_i_units_near"))}, far '
          f'{fmt(st.get("edge_slice_i_units_far"))}; tilt for a level strip '
          f'{fmt(tl.get("screw_position_difference_m"), 1e6)} um ({tl.get("status")}); '
          f'{ti.get("sentence")}')


def gauge(s0, s1, tag='F2'):
    e0, e1 = s0.get(f'gauge.{tag}.elasticities') or {}, s1.get(f'gauge.{tag}.elasticities') or {}
    for resp in ('gap_open', 'rolls_touch'):
        for k in ('entry_thickness', 'flow_stress', 'friction', 'entry_tension', 'exit_tension',
                  'exit_speed'):
            line(f'{tag} gauge elasticity to {k} [{resp}]', _get(e0, resp, k), _get(e1, resp, k))
    for comb in ('sum', 'rss'):
        b0, b1 = s0.get(f'gauge.{tag}.budget_{comb}') or {}, s1.get(f'gauge.{tag}.budget_{comb}') or {}
        for resp in ('gap_open', 'rolls_touch'):
            line(f'{tag} thickness budget, {comb} [{resp}]', b0.get(resp), b1.get(resp), 100,
                 '% of gauge')


def speed_states(s, end, title):
    print(f'    {title}')
    for x in s.get(f'speed_states.{end}') or []:
        print(f'      u {fmt(x["u"])} m/s: {x["status"]}; friction {fmt(x["mu"])}; force '
              f'{fmt(x["force_n"], 1e-3)} kN; strip exit {fmt(x["T_exit_k"], 1, 5)} K; gauge at '
              f'held screw {fmt(x["dh_gap_open"], 100, 3)} % (gap open), '
              f'{fmt(x["dh_rolls_touch"], 100, 3)} % (rolls touch); screw move for held gauge '
              f'{fmt(x["screw_move_m"], 1e6)} um')


def bending_rows(s, lv, title):
    print(f'    {title}')
    for x in s.get(f'along.bending.{lv}') or []:
        print(f'      t {fmt(x["t"])} s ({x["phase"]}): crown {fmt(x["crown_m"], 1e6)} um; bending '
              f'for flat {fmt(x["bending_n"], 1e-3)} kN per chock ({x["status"]}); kiss '
              f'{fmt(x["kiss_n"], 1e-3)} kN')


def scores(s0, s1, ids):
    for i in ids:
        print(f'    score {i}: {s0.get("score." + i)} ({s0.get("standing." + i)}) -> '
              f'{s1.get("score." + i)} ({s1.get("standing." + i)})')


def derived(s):
    """Arithmetic on the base run's own numbers [computed from R0]: what a change the model does
    not carry would do through the model's own stiffnesses and elasticities."""
    m, q = s['mill_modulus_n_m'], s['strip_modulus_n_m']
    k = s['stack.pointwise.kiss_stiffness_n_m']
    h = 18e-6
    print('\n--- R0a. A uniform growth of the rolls at a held screw position [computed from R0]')
    print('    dh = dS M/(M + Q) with the gap open, dS M/(M + K + Q) with the work rolls touching;'
          ' dS the closing of the unloaded gap')
    g = s['healthy_mean_growth_on_strip_m']
    for name, ds in (('steady growth of both work rolls above the coolant temperature '
                      f'(2 x {g * 1e6:.4g} um)', 2 * g),
                     ('both work rolls 3 K warmer (alpha 1.17e-5 /K, R 0.135 m)',
                      2 * 1.17e-5 * 0.135 * 3),
                     ('work and backup rolls 3 K warmer, housing unchanged (stack height '
                      '2 x (0.75 + 0.27) m)', 1.17e-5 * 2 * (0.75 + 0.27) * 3)):
        a, b = ds * m / (m + q), ds * m / (m + k + q)
        df = ds * m * (k + q) / (m + k + q)
        print(f'    {name}: gap closes {ds * 1e6:.4g} um; gauge -{a * 1e6:.3g} um = '
              f'{a / h * 100:.3g} % (gap open), -{b * 1e6:.3g} um = {b / h * 100:.3g} % (rolls '
              f'touch); screw load +{df * 1e-3:.3g} kN')
    print('\n--- R0b. A force error of the stack (chock and jack friction, 1 to 5 % of the sensed'
          ' force [ID-FAP84]) [computed from R0]')
    p = s['stack.pointwise.screw_load_n']
    for f in (0.01, 0.02, 0.05):
        df = f * p
        print(f'    {f * 100:.0f} % of the screw load = {df * 1e-3:.3g} kN: gauge '
              f'{df / (m + q) / h * 100:.3g} % (gap open), {df / (m + k + q) / h * 100:.3g} % '
              f'(rolls touch); as a screw position {df / m * 1e6:.3g} um')
    print('\n--- R0c. A tension error and the gauge, through the elasticities of R0 [computed]')
    e = s['gauge.F2.elasticities']
    for f in (0.01, 0.02, 0.03, 0.05, 0.10):
        print(f'    {f * 100:.0f} % of the set tension: gauge '
              f'{abs(e["gap_open"]["entry_tension"]) * f * 100:.3g} % (entry), '
              f'{abs(e["gap_open"]["exit_tension"]) * f * 100:.3g} % (exit) with the gap open; '
              f'{abs(e["rolls_touch"]["entry_tension"]) * f * 100:.3g} % and '
              f'{abs(e["rolls_touch"]["exit_tension"]) * f * 100:.3g} % with the rolls touching')
    print('\n--- R0d. A bending error and the flatness, through the bending influence of R0'
          ' [computed]')
    for lv in ('pointwise', 'kernel'):
        inf = (s[f'stack.{lv}.bending_influence_per_kn'] or {}).get('low_order_i_units')
        b = s[f'stack.{lv}.bending_for_flat_n']
        if inf:
            for f in (0.02, 0.05):
                print(f'    {lv}: {f * 100:.0f} % of the bending for a flat strip '
                      f'({b * f * 1e-3:.3g} kN per chock) moves the order-2 flatness by '
                      f'{abs(inf[2]) * b * f * 1e-3:.3g} I-units')
    print('\n--- R0e. The next pass on a coil that has not cooled [computed from R0: the tool\'s'
          ' own coil cooling estimate of the F2 coil, applied as fractions to the F1 coil]')
    tw, ta = s['coil.winding_temperature_k'], s['coil.ambient_k']
    f1_exit = (s.get('row.F1.fire') or {}).get('value')
    rise = s['strip_temperature_rise_k']
    lim = {x['limit']: x['limit_k'] for x in s['coil.limits']}
    print(f'    F2 coil wound at {tw:.5g} K, surroundings {ta:.5g} K; published limits carried by'
          f' the tool: {json.dumps(lim)}')
    print(f'    F1 leaves its pass at {f1_exit:.5g} K; the case enters F2 at 313.15 K; F2 heats the'
          f' strip by {rise:.4g} K')
    for c in s['coil.cooling']:
        frac = (c['mean_k'] - ta) / (tw - ta)
        t_in = ta + frac * (f1_exit - ta)
        print(f'    after {c["time_s"] / 3600:.3g} h: coil mean {c["mean_k"]:.5g} K (hottest '
              f'{c["hottest_k"]:.5g} K), {frac * 100:.3g} % of its excess left; the F1 coil would '
              f'enter F2 at {t_in:.5g} K ({t_in - 313.15:+.3g} K against the entered value) and '
              f'leave at {t_in + rise:.5g} K')


def report(work):
    S = {}
    for n in RUNS:
        f = Path(work) / f'{n}.summary.json'
        if f.exists():
            S[n] = json.loads(f.read_text())
    missing = [n for n in RUNS if n not in S]
    print('=== Engine runs of the idealisations audit (quick profile)')
    print('runs present:', ', '.join(f'{n} ({S[n]["_seconds"]} s, {S[n]["_path"]})' for n in S))
    if missing:
        print('runs missing:', ', '.join(missing))

    def pair(name):
        b = BASE_OF[name.split('_')[0]]
        if name not in S or b not in S:
            print(f'\n--- {name}: not run')
            return None, None
        return S[b], S[name]

    if 'ac_base' in S:
        s = S['ac_base']
        print('\n--- R0. Base of the set-up runs: the along-coil worked example, route F1 and F2,'
              ' set-up path')
        print(f'    F2 30 -> 18 um, 1.2 m wide, 10 m/s: force {fmt(s["force_n"], 1e-3)} kN, forward'
              f' slip {fmt(s["forward_slip"])}, strip modulus {fmt(s["strip_modulus_n_m"])} N/m,'
              f' mill modulus {fmt(s["mill_modulus_n_m"])} N/m')
        print(f'    strip exit temperature {fmt(s["exit_temperature_k"], 1, 5)} K (rise '
              f'{fmt(s["strip_temperature_rise_k"])} K)')
        print(f'    healthy roll growth on the radius: mean over the strip '
              f'{fmt(s["healthy_mean_growth_on_strip_m"], 1e6)} um, thermal crown '
              f'{fmt(s["healthy_thermal_crown_m"], 1e6)} um')
        for lv in ('pointwise', 'kernel'):
            p = f'stack.{lv}.'
            print(f'    stack {lv}: kiss {fmt(s[p + "kiss_force_n"], 1e-3)} kN '
                  f'({fmt(s[p + "kiss_share_of_screw_load"], 100, 3)} % of the screw load), kiss '
                  f'stiffness {fmt(s[p + "kiss_stiffness_n_m"])} N/m, bending for flat '
                  f'{fmt(s[p + "bending_for_flat_n"], 1e-3)} kN per chock, bending influence per '
                  f'kN per chock: {json.dumps(_scalars(s[p + "bending_influence_per_kn"]))}')
        print(f'    F2 gauge elasticities: {json.dumps(s["gauge.F2.elasticities"])}')
        print(f'    F2 thickness budget (sum): {json.dumps(s["gauge.F2.budget_sum"])}')
        for lv in ('pointwise', 'kernel'):
            print(f'    F2 flatness row, {lv} level: '
                  f'{fmt(s["flatness.F2"][lv]["value_i_units"])} I-units at the bending in use')
        for k in ('thickness', 'mill_force', 'mill_power', 'bending_range', 'roll_kiss', 'fire',
                  'reel_tension_exit', 'skidding', 'herringbone'):
            print(f'    row F2 {k}: {json.dumps(s.get("row.F2." + k))}')
        speed_states(s, 'friction_held', 'speed states, friction held:')
        speed_states(s, 'placeholder_law', "speed states, the tool's unfitted friction law:")
        print(f'    crown along the coil (friction held): {json.dumps(s["along.crown"])}')
        bending_rows(s, 'pointwise', 'bending for a flat strip along the coil, pointwise, cold start:')

    if 'ac_base' in S:
        derived(S['ac_base'])

    s0, s1 = pair('ac_modulus_m30')
    if s1:
        print('\n--- R1. Mill modulus 30 % lower (a softer stand at foil loads, or a narrower'
              ' strip than the calibration)')
        line('mill modulus', s0['mill_modulus_n_m'], s1['mill_modulus_n_m'], 1e-9, 'GN/m')
        gauge(s0, s1)
        row('F2 thickness row', s0, s1, 'row.F2.thickness', scale=100, unit='% of gauge')
        est('F2 thickness', s0, s1, 'row.F2.thickness', 100, '% of gauge')
        speed_states(s1, 'placeholder_law', "speed states, unfitted law, softer stand:")
        stack(s0, s1)

    s0, s1 = pair('ac_entry_temp_p20')
    if s1:
        print('\n--- R2. The coil comes in 20 K warmer (strip entry 313 -> 333 K)')
        line('F2 strip exit temperature', s0['exit_temperature_k'], s1['exit_temperature_k'], 1,
             'K', 5)
        row('F2 fire / coil temperature row', s0, s1, 'row.F2.fire', unit='K', digits=5)
        row('F1 fire / coil temperature row', s0, s1, 'row.F1.fire', unit='K', digits=5)
        line('F2 force', s0['force_n'], s1['force_n'], 1e-3, 'kN')
        line('F2 film ratio', s0['film_ratio'], s1['film_ratio'])
        row('F2 thickness row', s0, s1, 'row.F2.thickness', scale=100, unit='% of gauge')

    s0, s1 = pair('ac_radius_125')
    if s1:
        print('\n--- R3. Work rolls of 250 mm in place of 270 mm (the same pair late in its life)')
        line('F2 force', s0['force_n'], s1['force_n'], 1e-3, 'kN')
        line('F2 forward slip', s0['forward_slip'], s1['forward_slip'])
        line('F2 strip exit temperature', s0['exit_temperature_k'], s1['exit_temperature_k'], 1,
             'K', 5)
        row('F2 mill force row', s0, s1, 'row.F2.mill_force', scale=1e-3, unit='kN')
        row('F2 mill power row', s0, s1, 'row.F2.mill_power', scale=1e-3, unit='kW')
        row('F1 mill force row', s0, s1, 'row.F1.mill_force', scale=1e-3, unit='kN')
        gauge(s0, s1)
        stack(s0, s1)

    s0, s1 = pair('ac_camber_p20')
    if s1:
        print('\n--- R4. Work rolls ground with 20 um of camber on the radius (the demo rolls are'
              ' flat)')
        for lv in ('pointwise', 'kernel'):
            stack(s0, s1, lv)
        row('F2 bending row', s0, s1, 'row.F2.bending_range', scale=1e-3, unit='kN per chock')
        row('F2 roll kiss row', s0, s1, 'row.F2.roll_kiss', scale=1e-3, unit='kN per chock')
        flat(s0, s1)
        gauge(s0, s1)

    for name, title in (('ac_offcentre_10', 'R5. The strip runs 10 mm off the mill centre'),
                        ('ac_wedge_1pct', 'R6. The incoming strip has a wedge of 1 % of its gauge'
                                          ' (0.3 um)')):
        s0, s1 = pair(name)
        if s1:
            print(f'\n--- {title}')
            for lv in ('pointwise', 'kernel'):
                full_length(s1, lv)
            flat(s0, s1)
            row('F2 bending row', s0, s1, 'row.F2.bending_range', scale=1e-3, unit='kN per chock')
            row('F2 roll kiss row', s0, s1, 'row.F2.roll_kiss', scale=1e-3, unit='kN per chock')
            for k in ('flatness', 'bending_range', 'roll_kiss'):
                print(f'    reason given for F2 {k}: {(s1.get("row.F2." + k) or {}).get("reason")}')

    for name, title in (('ac_rough_010', 'R7. Work-roll roughness Rq 0.15 -> 0.10 um (polished in'
                                         ' the campaign)'),
                        ('ac_visc_p20', 'R8. Oil viscosity 20 % higher (tramp oil)')):
        s0, s1 = pair(name)
        if s1:
            print(f'\n--- {title}')
            line('F2 film ratio', s0['film_ratio'], s1['film_ratio'])
            line('F2 film thickness', s0['film_thickness_m'], s1['film_thickness_m'], 1e9, 'nm')
            line('F2 friction of the unfitted law at run speed', s0['computed_friction_coefficient'],
                 s1['computed_friction_coefficient'])
            line('F2 friction slope with speed of the budget',
                 s0['gauge.F2.friction_slope_per_m_s'], s1['gauge.F2.friction_slope_per_m_s'])
            line('F2 force (friction entered, held)', s0['force_n'], s1['force_n'], 1e-3, 'kN')
            row('F2 herringbone row', s0, s1, 'row.F2.herringbone')
            row('F2 thickness row', s0, s1, 'row.F2.thickness', scale=100, unit='% of gauge')
            speed_states(s1, 'placeholder_law', 'speed states, unfitted law, after the change:')

    s0, s1 = pair('ac_steady_start')
    if s1:
        print('\n--- R9. The coil starts on rolls already at their run temperature (the next coil'
              ' of a campaign) in place of cold rolls')
        print(f'    crown along the coil: {json.dumps(s0["along.crown"])} -> '
              f'{json.dumps(s1["along.crown"])}')
        bending_rows(s1, 'pointwise', 'bending for a flat strip along the coil, pointwise, warm start:')

    s0, s1 = pair('ac_flow_gradient')
    if s1:
        print('\n--- R10. Header fed from one end: nozzle flow 1.10 at nozzle 1 falling to 0.90 at'
              ' nozzle 28 (all nozzles "healthy")')
        line('healthy thermal crown', s0['healthy_thermal_crown_m'], s1['healthy_thermal_crown_m'],
             1e6, 'um')
        line('healthy radius growth 30 mm inside the near strip edge', s0['healthy_growth_near_edge_m'],
             s1['healthy_growth_near_edge_m'], 1e6, 'um')
        line('healthy radius growth 30 mm inside the far strip edge', s0['healthy_growth_far_edge_m'],
             s1['healthy_growth_far_edge_m'], 1e6, 'um')
        d0 = s0['healthy_growth_far_edge_m'] - s0['healthy_growth_near_edge_m']
        d1 = s1['healthy_growth_far_edge_m'] - s1['healthy_growth_near_edge_m']
        print(f'    far minus near growth 30 mm inside the edges (one roll, radius): '
              f'{d0 * 1e6:.4g} -> {d1 * 1e6:.4g} um; on the gap of two rolls with the same '
              f'header {2 * d1 * 1e6:.4g} um')
        line('stripes found (count)', len(s0['stripe_peaks_m'] or []), len(s1['stripe_peaks_m'] or []))
        for lv in ('pointwise', 'kernel'):
            stack(s0, s1, lv)
        flat(s0, s1)

    if 'ac_full_trigger' in S and 'ac_flow_gradient_full' in S:
        print('\n--- R10b. The same header through the full-length roll model (made to apply by a'
              ' tilt of 0.001 um); first line: the symmetric header')
        for n in ('ac_full_trigger', 'ac_flow_gradient_full'):
            for lv in ('pointwise', 'kernel'):
                full_length(S[n], lv)

    s0, s1 = pair('ac_bur_070')
    if s1:
        print('\n--- R11. Backup rolls of 700 mm in place of 750 mm (ground down)')
        for lv in ('pointwise', 'kernel'):
            stack(s0, s1, lv)
        row('F2 bending row', s0, s1, 'row.F2.bending_range', scale=1e-3, unit='kN per chock')

    if 'rh_base' in S:
        s = S['rh_base']
        print('\n--- R12. Base of the diagnosis runs: the realistic-header worked example '
              '(50 -> 30 um, one nozzle at 0.45 of its flow, one zone closed for 20 s)')
        print(f'    leading: {s["leading"]}')
        print(f'    stripe: {fmt(s["stripe_peak_radius_m"], 1e6)} um on the radius, '
              f'{fmt(s["stripe_i_units_with_feedback"])} I-units with feedback '
              f'({s["steady_status"]}); nozzle-pattern ripple '
              f'{fmt(s["ripple_peak_to_peak_m"], 1e6)} um peak to peak, '
              f'{fmt(s["ripple_i_units_with_feedback"])} I-units ({s["ripple_status"]})')
        print(f'    position tolerance {fmt(s["position_tolerance_m"], 1e3)} mm; matches '
              f'{json.dumps(s["position_match"])}')
    ids = ('nozzle_thermal_stripe', 'cooling_zone_switching_transient',
           'profile_flatness_mismatch', 'tension_troughs_or_creases', 'roll_surface_band')
    s0, s1 = pair('rh_both_rolls')
    if s1:
        print('\n--- R13. The same weak nozzle on both work rolls (rolls_carrying_stripe 2)')
        line('stripe on the radius (one roll)', s0['stripe_peak_radius_m'],
             s1['stripe_peak_radius_m'], 1e6, 'um')
        line('stripe flatness with feedback', s0['stripe_i_units_with_feedback'],
             s1['stripe_i_units_with_feedback'], 1, 'I-units')
        line('stripe flatness, linear feedback', s0['stripe_i_units_linear_feedback'],
             s1['stripe_i_units_linear_feedback'], 1, 'I-units')
        scores(s0, s1, ids)
    s0, s1 = pair('rh_flow_spread')
    if s1:
        print('\n--- R14. Every nozzle within +-10 % of its nominal flow (a fixed draw), all'
              ' counted healthy')
        line('nozzle-pattern ripple, peak to peak on the radius', s0['ripple_peak_to_peak_m'],
             s1['ripple_peak_to_peak_m'], 1e6, 'um')
        line('ripple flatness with feedback', s0['ripple_i_units_with_feedback'],
             s1['ripple_i_units_with_feedback'], 1, 'I-units')
        print(f'    ripple status: {s0["ripple_status"]} -> {s1["ripple_status"]}')
        line('planted stripe on the radius', s0['stripe_peak_radius_m'], s1['stripe_peak_radius_m'],
             1e6, 'um')
        line('planted stripe flatness with feedback', s0['stripe_i_units_with_feedback'],
             s1['stripe_i_units_with_feedback'], 1, 'I-units')
        line('healthy thermal crown', s0['healthy_thermal_crown_m'], s1['healthy_thermal_crown_m'],
             1e6, 'um')
        scores(s0, s1, ids)
    s0, s1 = pair('rh_obs_shift_15')
    if s1:
        print('\n--- R15. Band positions entered 15 mm off (read from a strip edge while the strip'
              ' ran 15 mm off centre)')
        print(f'    matches: {json.dumps(s0["position_match"])} -> {json.dumps(s1["position_match"])}')
        scores(s0, s1, ids)
        print(f'    leading: {s0["leading"]} -> {s1["leading"]}')
    if 'rh_bur_other' in S and 'rh_bur_same' in S:
        a, b = S['rh_bur_other'], S['rh_bur_same']
        print('\n--- R16. Marks once per revolution of a 0.72 m backup roll; the tool is given one'
              ' backup-roll diameter')
        print(f'    with 0.75 m entered (the other roll): pitch check {a.get("bur_pitch_verdict")}'
              f' ({a.get("bur_pitch_observed")}); score backup_roll_borne_marks '
              f'{a.get("score.backup_roll_borne_marks")} '
              f'({a.get("standing.backup_roll_borne_marks")}); leading {a["leading"]}')
        print(f'    with 0.72 m entered (the marked roll): pitch check {b.get("bur_pitch_verdict")}'
              f' ({b.get("bur_pitch_observed")}); score backup_roll_borne_marks '
              f'{b.get("score.backup_roll_borne_marks")} '
              f'({b.get("standing.backup_roll_borne_marks")}); leading {b["leading"]}')
    s0, s1 = pair('tc_modulus_m30')
    if s1:
        print('\n--- R17. Chatter worked example (300 -> 210 um), mill modulus 30 % lower through'
              ' the housing spring')
        line('mill modulus', s0['mill_modulus_n_m'], s1['mill_modulus_n_m'], 1e-9, 'GN/m')
        line('third-octave candidate', s0['third_octave_hz'], s1['third_octave_hz'], 1, 'Hz')
        line('fifth-octave candidate', s0['fifth_octave_hz'], s1['fifth_octave_hz'], 1, 'Hz')
        line('critical speed with bite damping', s0['critical_speed_with_bite_damping_m_s'],
             s1['critical_speed_with_bite_damping_m_s'], 1, 'm/s')
        line('critical speed without bite damping', s0['critical_speed_without_bite_damping_m_s'],
             s1['critical_speed_without_bite_damping_m_s'], 1, 'm/s')
        line('onset frequency', s0['onset_hz_with_bite_damping'], s1['onset_hz_with_bite_damping'],
             1, 'Hz')
        scores(s0, s1, ('third_octave_self_excited_chatter', 'fifth_octave_roll_stack_resonance',
                        'backup_roll_borne_marks', 'work_roll_borne_marks'))
        print(f'    leading: {s0["leading"]} -> {s1["leading"]}')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--work', default=None)
    ap.add_argument('--only', default=None)
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--resummarise', action='store_true',
                    help='no run: build the summaries again from the stored results')
    a = ap.parse_args()
    work = Path(a.work or Path(os.environ.get('TMPDIR') or tempfile.gettempdir()) / 'ia_runs')
    work.mkdir(parents=True, exist_ok=True)
    if a.resummarise:
        for n in RUNS:
            f = work / f'{n}.result.json'
            if f.exists():
                old = json.loads((work / f'{n}.summary.json').read_text())
                s = summary(json.loads(f.read_text()))
                s['_seconds'], s['_path'] = old['_seconds'], old['_path']
                (work / f'{n}.summary.json').write_text(json.dumps(s, indent=1, sort_keys=True))
    elif not a.report:
        names = [n.strip() for n in a.only.split(',')] if a.only else list(RUNS)
        bad = [n for n in names if n not in RUNS]
        if bad:
            raise SystemExit(f'unknown runs {bad}; known: {list(RUNS)}')
        if a.jobs > 3:
            raise SystemExit('at most three runs at once')
        run_all(names, work, a.jobs)
    report(work)


if __name__ == '__main__':
    main()
