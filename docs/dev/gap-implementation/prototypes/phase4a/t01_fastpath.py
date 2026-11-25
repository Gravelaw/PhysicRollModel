"""Fast path through diagnose(): which sections a set-up check does not need, and what a state
costs without them. Prototype by monkeypatching (the real fast path is a flag in diagnose).

usage: python3 -B t01_fastpath.py <case> <mode>
  case: mill (committed mill-data scenario) | healthy_F1 | healthy_F2 | route5 (case pass S1,
        schedule S1..F2) | sheet (lengthwise scenario)
  mode: full | fast
Prints wall time and dumps the result to out/<case>_<mode>.json (compared by t02_compare.py)."""
import copy, json, os, sys, time
import p4common as pc
from physicroll import band_diagnosis as bd, band_width as bw

REPO = '/home/user/PhysicRollModel'
CASE, MODE = sys.argv[1], sys.argv[2]
os.makedirs('out', exist_ok=True)


def make_case(name):
    if name == 'mill':
        return bd.load_case(REPO + '/scenarios/band_diagnosis_mill_data.json')
    if name == 'sheet':
        return bd.load_case(REPO + '/scenarios/band_diagnosis_lengthwise_bands.json')
    if name == 'healthy_F1':
        return pc.base_case('F1', ('F2',), quick=True)
    if name == 'healthy_F2':
        return pc.base_case('F2', (), quick=True)
    if name == 'route5':
        return pc.base_case('S1', ('S1', 'S2', 'S3', 'F1', 'F2'), quick=True)
    raise SystemExit('unknown case')


SKIPPED = []


def stub(mod, name, value):
    def f(*a, **k):
        return value() if callable(value) else value
    setattr(mod, name, f)
    SKIPPED.append(f'{mod.__name__}.{name}')


if MODE in ('fast', 'lean'):
    # diagnosis-only sections: none of them feeds a quantity of the set-up table
    stub(bd, '_section_signatures', lambda: {'catalogue': [], 'law': None,
                                            'pitch_speed_exponent': None})
    def _hyp(ctx):
        ctx.hypothesis_failures = []
        return [], []
    bd._hypotheses = _hyp
    SKIPPED.append('band_diagnosis._hypotheses')
    stub(bd, '_section_time', None)
    stub(bd, '_section_forced', lambda: {'status': 'SKIPPED'})
    stub(bd, '_strip_map', lambda: {'status': 'SKIPPED'})
    stub(bd, '_next_measurements', lambda: [])
    stub(bw, '_gauge_trend', lambda: {'rows': [], 'text': '', 'skipped': True})
    stub(bw, '_events_section', lambda: {'status': 'SKIPPED'})
    import physicroll.band_thermal as bt_
    stub(bt_, 'attach_per_pass', None)
    stub(bt_, 'thermal_measurements', lambda: [])
    import physicroll.band_sensors as bs_
    stub(bs_, 'name_gauge_hypotheses', None)

if MODE == 'lean':
    MODE_ = 'fast'
if MODE in ('fast', 'lean'):
    pass
if MODE == 'lean':
    # also: lever rows, the speed-consistent chatter scan, the three kiss-onset searches
    _orig_lever = bd._lever_rows
    bd._lever_rows = lambda *a, **k: {'directions': None, 'status': 'SKIPPED'}
    SKIPPED.append('band_diagnosis._lever_rows')
    import physicroll.band_process as bpz
    bpz.speed_consistent_critical_speed = lambda *a, **k: (_ for _ in ()).throw(ValueError('skipped'))
    SKIPPED.append('band_process.speed_consistent_critical_speed')
    import physicroll.band_roll_stack as brs
    brs.kiss_onset = lambda *a, **k: {'status': 'SKIPPED'}
    SKIPPED.append('band_roll_stack.kiss_onset')

case = make_case(CASE)
PROF = len(sys.argv) > 3
if PROF:
    import cProfile, pstats, io
    pr = cProfile.Profile(); pr.enable()
t = time.time()
try:
    res = bd.diagnose(copy.deepcopy(case))
    err = None
except Exception as exc:                       # recorded: a stub may break a consumer
    res, err = None, f'{type(exc).__name__}: {exc}'
dt = time.time() - t
if PROF:
    pr.disable(); s_ = io.StringIO(); pstats.Stats(pr, stream=s_).sort_stats('cumulative').print_stats(45); print(s_.getvalue())
print(CASE, MODE, 'wall s', round(dt, 2), 'error', err)
print('skipped:', SKIPPED)
if res is not None:
    res.pop('inputs', None)
    json.dump(json.loads(bd.result_json(res)), open(f'out/{CASE}_{MODE}.json', 'w'))
