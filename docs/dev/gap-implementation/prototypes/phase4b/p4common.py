"""Common helpers for the Phase 4 research prototypes (standard library only).

The base case is the committed mill-data scenario with the planted fault removed and three
optional engine sections switched on. Nothing here edits the repository.
"""
import copy, json, os, time, hashlib

REPO = os.environ.get('P4B_REPO', '/home/user/PhysicRollModel')
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
SCENARIO = REPO + '/scenarios/band_diagnosis_mill_data.json'

# Assumed additions (NOT plant data; values of the repository's own test fixtures where named)
FGC = {'gap_mode': 'position', 'gauge_distance_m': 1.5, 'gauge_time_constant_s': 0.01,
       'tension_loop_bandwidth_hz': 5.0, 'tension_trim_limit_fraction': 0.1,
       'speed': {'ramp_limit_m_s2': 0.5},
       'reels': {'entry': {'coil_radius_m': 0.5, 'core_radius_m': 0.15,
                           'motor_inertia_kg_m2': 50.0, 'runout_m': 1e-4, 'regulator': 'none'},
                 'exit': {'coil_radius_m': 0.45, 'core_radius_m': 0.15,
                          'motor_inertia_kg_m2': 50.0, 'runout_m': 1e-4, 'regulator': 'none'}},
       'provenance': 'Phase 4 research prototype: tests/test_foil_gauge.py FGC values; reel '
                     'values of the guide example (0.5 m coil, 0.15 m core, 50 kg m2, 0.1 mm '
                     'run-out); assumed, not a mill'}
CT = {'surface_htc_w_m2k': 8.0, 'ambient_temperature_k': 298.15,
      'strip_conductivity_w_mk': 200.0, 'gap_medium': 'oil', 'interlayer_gap_m': 0.5e-6,
      'provenance': 'Phase 4 research prototype: tests/test_band_coil_temperature.py CT '
                    'values with an oil gap of 0.5 um; assumed, not a mill'}

SCHEDULE_LABELS = {'S1': 0, 'S2': 1, 'S3': 2, 'F1': 3, 'F2': 4, 'ALT1': 5, 'ALT2': 6}


def load():
    with open(SCENARIO, encoding='utf-8') as f:
        return json.load(f)


def base_case(case_pass='F1', schedule=('F2',), quick=True):
    """Healthy-mill recipe case: the mill-data scenario without the planted nozzle fault, the
    valve event, the synthetic strip-temperature scan and the band observations; with the foil
    gauge control section and the coil temperature section switched on (assumed inputs)."""
    c = load()
    rows = c['schedule']
    src = rows[SCHEDULE_LABELS[case_pass]]
    for k in ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
              'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s'):
        c['pass'][k] = src[k]
    c['schedule'] = [copy.deepcopy(rows[SCHEDULE_LABELS[s]]) for s in schedule]
    c['name'] = 'p4_' + case_pass
    w = c['width_model']
    w['nozzle_levels'] = [1.0] * len(w['nozzle_levels'])
    w['events'] = []
    w['strip_temperature'] = None
    c['coolant']['blocked_nozzle_indices'] = []
    o = c['observation']
    o['band_positions_across_width_m'] = []
    for k in ('lengthwise_continuity', 'intermittent_duration_s', 'positions_repeat_across_coils',
              'positions_change_after_work_roll_change', 'changes_with_coolant_zone_switching',
              'appearance', 'visible_only_after_tension_release',
              'changes_after_roll_wiper_cleaning', 'tracks_speed_changes'):
        o[k] = None
    c['foil_gauge_control'] = copy.deepcopy(FGC)
    w['coil_thermal'] = copy.deepcopy(CT)
    if quick:
        c['model_options']['thermal_sensitivity'] = 'off'
    return c


def setp(case, path, value):
    """Set case[path] (dotted path; integers index lists)."""
    keys = path.split('.')
    d = case
    for k in keys[:-1]:
        d = d[int(k)] if isinstance(d, list) else d[k]
    k = keys[-1]
    if isinstance(d, list):
        d[int(k)] = value
    else:
        d[k] = value


def getp(d, path, default=None):
    for k in path.split('.'):
        try:
            d = d[int(k)] if isinstance(d, list) else d[k]
        except (KeyError, IndexError, TypeError, ValueError):
            return default
    return d


def run(case, tag=None, keep=False):
    """diagnose(case) with an on-disk cache keyed by the case content. Returns (result, seconds)."""
    os.makedirs(OUT, exist_ok=True)
    key = hashlib.sha256(json.dumps(case, sort_keys=True).encode()).hexdigest()[:16]
    path = os.path.join(OUT, f'run_{key}.json')
    if os.path.exists(path):
        with open(path) as f:
            d = json.load(f)
        return d['result'], d['seconds']
    from physicroll import band_diagnosis as bd
    t = time.time()
    res = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(case))))
    dt = time.time() - t
    slim = slim_result(res)
    with open(path, 'w') as f:
        json.dump({'tag': tag, 'seconds': dt, 'result': slim}, f)
    return slim, dt


def slim_result(res):
    """Drop the long traces so that the cached run stays small."""
    r = copy.deepcopy(res)
    r.pop('inputs', None)
    ts = r.get('time_simulation')
    if isinstance(ts, dict):
        for k in list(ts):
            if isinstance(ts[k], list) and len(ts[k]) > 50:
                ts.pop(k)
    ch = r.get('chatter')
    if isinstance(ch, dict):
        ch.pop('growth_curve', None)
    return r
