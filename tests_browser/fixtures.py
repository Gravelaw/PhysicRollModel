"""Fixture runs folder for the browser tests (SPEC28 package 2).

Built at test time from the eleven committed demo results, through the app's own run store, so
every file is the one the app writes (nothing typed here): per demo a finished run with
``meta.json``, ``answers.json`` (``band_plain.answers_from_case`` of the result's inputs, on the
worked example's starting point), ``case.json`` (the result's inputs) and ``summary.json``
(``band_plain.plain_summary`` or, on the set-up path, ``setup_summary``, made by the store);
``result.json`` and ``report.html`` are then replaced by the committed files. Plus one failed run
(the engine refuses the case) and one interrupted run (a run left "running" on disk, which the
app marks interrupted when it starts).

``GateEngine`` stands in for the engine while a test drives a run: it holds every run until the
test releases it, then answers with a committed result, so the waiting view can be seen and no
physics is computed in the browser job.
"""
import copy
import gzip
import json
from pathlib import Path
import shutil
import threading
import time

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import setup_check as scheck

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'
SCENARIOS = ROOT / 'scenarios'

# committed demo result -> (worked example it was made from, way in)
DEMOS = {
    'battery-foil-demo': ('example_battery_foil', 'causes'),
    'bearing-order-demo': ('example_bearing_order', 'causes'),
    'lengthwise-bands-demo': ('example_lengthwise_bands', 'causes'),
    'thin-gauge-chatter-demo': ('example_thin_gauge_chatter', 'causes'),
    'realistic-header-demo': ('example_realistic_header', 'causes'),
    'mill-data-demo': ('example_mill_data', 'causes'),
    'setup-check-demo': ('example_setup_check', 'setup'),
    'along-coil-demo': ('example_along_coil', 'setup'),
    'setup-check-forces-demo': ('example_setup_forces', 'setup'),
    'recipe-demo': ('example_recipe', 'setup'),
    'machine-today-demo': ('example_machine_today', 'setup'),     # SPEC30 package 13
}
# SPEC29 package 18: no committed demo has a single-sheet pass below 12 µm or a doubled last
# pass, so two results made by the engine from its own test fixtures are committed under
# tests/fixtures/thin (tests/fixtures/thin/make_fixtures.py): a thin set-up run and a doubled
# set-up run with a proposal; each is a fixture run like the demos (the set-up worked example's
# starting point, the set-up way in)
THIN = ROOT / 'tests' / 'fixtures' / 'thin'
THIN_DEMOS = {'thin-setup': ('example_setup_check', 'setup'),
              'doubled-setup': ('example_setup_check', 'setup')}
# SPEC30 package 10: no committed demo has two backup rolls that differ; the engine-made result of
# tests/fixtures/roll_set (tests/fixtures/roll_set/make_fixtures.py: the R16 case with the other
# backup roll entered in the app) is what the gate engine answers with in the browser check of
# the other backup roll
ROLL_SET = ROOT / 'tests' / 'fixtures' / 'roll_set'
ROLL_SET_DEMOS = ('two-backup-rolls',)
# SPEC30 package 11: no committed demo enters waits between the passes, a stop, a weighed coil or
# a roll the strip turns; the engine-made result of tests/fixtures/between_passes
# (tests/fixtures/between_passes/make_fixtures.py: the along-coil worked example with them,
# entered in the app) is what the gate engine answers with in the browser checks of the package
BETWEEN = ROOT / 'tests' / 'fixtures' / 'between_passes'
BETWEEN_DEMOS = ('waits-and-stop',)
# SPEC30 package 12: no committed demo enters a feed of the spray header or a strip off the
# barrel centre; the engine-made results of tests/fixtures/header_feed
# (tests/fixtures/header_feed/make_fixtures.py: the set-up worked example with the header fed at
# one end, fed in the middle, or the strip 10 mm off centre, entered in the app) are fixture runs
# of the browser checks of the one-sided part
HEADER_FEED = ROOT / 'tests' / 'fixtures' / 'header_feed'
HEADER_FEED_DEMOS = ('one-sided-header', 'centre-fed-header', 'off-centre')
FAILED_NAME = 'failed fixture run'
INTERRUPTED_NAME = 'interrupted fixture run'
FAILED_TEXT = 'fixture: the engine refused this case'
GATE_TIMEOUT_S = 300        # a held run is released at the latest after this (no test hangs)


def worked_examples():
    return band_app.load_worked_examples(SCENARIOS)


def committed(name):
    """The committed result of demo ``name`` as the engine of its way in returns it."""
    if name in THIN_DEMOS:
        with gzip.open(THIN / f'{name}.result.json.gz', 'rt', encoding='utf-8') as f:
            r = json.load(f)
        r['path'] = 'setup'
        return r
    if name in BETWEEN_DEMOS:                     # SPEC30 package 11 (a set-up result)
        with gzip.open(BETWEEN / f'{name}.result.json.gz', 'rt', encoding='utf-8') as f:
            return json.load(f)
    if name in HEADER_FEED_DEMOS:                 # SPEC30 package 12 (set-up results)
        with gzip.open(HEADER_FEED / f'{name}.result.json.gz', 'rt', encoding='utf-8') as f:
            return json.load(f)
    r = json.loads((ARTIFACTS / f'{name}.result.json').read_text(encoding='utf-8'))
    if DEMOS[name][1] == 'setup':
        r['path'] = 'setup'            # the set-up path's engine run marks its result so
    return r


def with_banners(name, product_id, doubled='yes'):
    """The committed set-up result ``name`` as the product ``product_id`` would mark it (issue
    88): the engine's own scope statement of a product usually rolled another way, and what is
    known of the last pass, on the result's own passes and rows. For the words of the card
    only: no committed result has both banners."""
    r, p = committed(name), bprod.product(product_id)
    r['setup_check']['product'].update(id=p.id, name=p.name)
    r['setup_check']['product_scope'] = scheck._product_scope(p)
    r['setup_check']['route']['last_pass_doubled'] = doubled
    return r


class _CommittedEngine:
    """The engine of the fixture build: the committed result of the case being run."""

    def __init__(self):
        self.by_name = {}

    def __call__(self, case, path=None):
        name = self.by_name.get(case['name'])
        if name is None:
            raise ValueError(FAILED_TEXT)
        return committed(name)


def _wait_done(store, run_id, timeout=120):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        st = store.get(run_id)['status']
        if st in ('done', 'failed', 'cancelled'):
            return st
        time.sleep(0.01)
    raise RuntimeError(f'fixture run {run_id} did not finish')


def build_runs(root):
    """Fill the empty folder ``root`` with the fixture runs. Returns
    {demo name or 'failed' or 'interrupted': run id}."""
    root = Path(root)
    engine = _CommittedEngine()
    store = band_app.RunStore(root, worked_examples(), engine=engine, quiet=True)
    ids = {}
    try:
        for name, (pid, way) in DEMOS.items():
            result = committed(name)
            case = result['inputs']
            engine.by_name[case['name']] = name
            answers = bpl.answers_from_case(case)
            answers['way_in'] = way
            run_id = store.submit(case, answers, store.presets[pid], 'detailed')
            if _wait_done(store, run_id) != 'done':
                raise RuntimeError(f'fixture run of {name} did not finish')
            for suffix, target in (('result.json', 'result.json'),
                                   ('report.html', 'report.html')):
                shutil.copyfile(ARTIFACTS / f'{name}.{suffix}', root / run_id / target)
            ids[name] = run_id
        # a failed run: the engine refuses the case (the app's own failure path)
        base = committed('bearing-order-demo')['inputs']
        failed_case = dict(base, name=FAILED_NAME)
        answers = bpl.answers_from_case(failed_case)
        answers['way_in'] = 'causes'
        ids['failed'] = store.submit(failed_case, answers,
                                     store.presets['example_bearing_order'], 'quick')
        if _wait_done(store, ids['failed']) != 'failed':
            raise RuntimeError('the failed fixture run did not fail')
    finally:
        store.stop()
    # an interrupted run: left "running" on disk; the app marks it interrupted at start
    src = root / ids['bearing-order-demo']
    meta = json.loads((src / 'meta.json').read_text(encoding='utf-8'))
    run_id = 'f' * 32
    folder = root / run_id
    folder.mkdir()
    for n in ('answers.json', 'case.json'):
        shutil.copyfile(src / n, folder / n)
    meta = {k: v for k, v in meta.items()
            if k not in ('finished', 'summary_error', 'report_available', 'headline')}
    meta.update(id=run_id, name=INTERRUPTED_NAME, status='running', elapsed_s=None,
                leaders=[], trust=None, created='2026-01-01T00:00:00Z',
                started='2026-01-01T00:00:01Z')
    (folder / 'meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    ids['interrupted'] = run_id
    return ids


def add_thin_runs(root):
    """SPEC29 package 18: add the two thin-gauge runs (``THIN_DEMOS``) to the runs folder
    ``root`` through the app's own run store, as ``build_runs`` adds the demos; called from a
    test class's ``prepare_runs`` (the shared fixture folder, and the counts other tests pin on
    it, stay as they are). Returns {name: run id}."""
    root = Path(root)
    engine = _CommittedEngine()
    store = band_app.RunStore(root, worked_examples(), engine=engine, quiet=True)
    ids = {}
    try:
        for name, (pid, way) in THIN_DEMOS.items():
            result = committed(name)
            case = result['inputs']
            engine.by_name[case['name']] = name
            answers = bpl.answers_from_case(case)
            answers['way_in'] = way
            run_id = store.submit(case, answers, store.presets[pid], 'detailed')
            if _wait_done(store, run_id) != 'done':
                raise RuntimeError(f'fixture run of {name} did not finish')
            ids[name] = run_id
    finally:
        store.stop()
    return ids


def add_between_runs(root):
    """SPEC30 package 11: add the run of ``BETWEEN_DEMOS`` (the along-coil worked example with
    waits, a stop, a weighed coil and a roll the strip turns) to the runs folder ``root`` through
    the app's own run store, as ``add_thin_runs`` does. Returns {name: run id}."""
    root = Path(root)
    engine = _CommittedEngine()
    store = band_app.RunStore(root, worked_examples(), engine=engine, quiet=True)
    ids = {}
    try:
        for name in BETWEEN_DEMOS:
            result = committed(name)
            case = result['inputs']
            engine.by_name[case['name']] = name
            answers = bpl.answers_from_case(case)
            answers['way_in'] = 'setup'
            run_id = store.submit(case, answers, store.presets['example_along_coil'], 'quick')
            if _wait_done(store, run_id) != 'done':
                raise RuntimeError(f'fixture run of {name} did not finish')
            ids[name] = run_id
    finally:
        store.stop()
    return ids


def add_header_feed_runs(root):
    """SPEC30 package 12: add the runs of ``HEADER_FEED_DEMOS`` (the set-up worked example with
    the header fed at one end, fed in the middle, or the strip off centre) to the runs folder
    ``root`` through the app's own run store, as ``add_between_runs`` does. Returns
    {name: run id}."""
    root = Path(root)
    engine = _CommittedEngine()
    store = band_app.RunStore(root, worked_examples(), engine=engine, quiet=True)
    ids = {}
    try:
        for name in HEADER_FEED_DEMOS:
            result = committed(name)
            case = result['inputs']
            engine.by_name[case['name']] = name
            answers = bpl.answers_from_case(case)
            answers['way_in'] = 'setup'
            run_id = store.submit(case, answers, store.presets['example_setup_check'], 'quick')
            if _wait_done(store, run_id) != 'done':
                raise RuntimeError(f'fixture run of {name} did not finish')
            ids[name] = run_id
    finally:
        store.stop()
    return ids


# issue 88 (family 2): runs of the rule-based kinds made by the engine at test time (the rules run
# in milliseconds): name -> (starting point, entry and exit gauge entered in µm, answers)
FAULT_LOOKS = {
    'holes': {'particle_at_hole': True, 'holes_larger': False, 'gone_after_wr_change': False},
    'edge': {'edge_fault_type': 'burr', 'burr_same_face': True, 'edge_sides': 'one'},
    'coil': {'coil_look': 'soft_loose', 'worse_at_higher_speed': True},
    'thickness': {'thickness_pattern': 'regular', 'repeat_changes': False,
                  'pitch_observations': [{'pitch_m': 785.0, 'exit_speed_m_s': 10.0}]},
    'scratch': {'scratch_look': 'short_dashes', 'mirror_image': True},
    'spots': {'spot_look': 'black_spots', 'wiper_cleaning': True},
    'wrinkle': {'fold_direction': 'at_angle', 'fold_ironed': True},
    'matt_side': {'matt_look': 'two_gloss', 'follows_oil_applicator': True},
    'after_anneal': {'anneal_look': 'stuck_laps', 'anneal_place': 'in_lane'},
    'stuck_laps': {'stuck_where': 'in_lane', 'coil_tightness': 'hard_wound'},
}


def fault_runs():
    """{name: (starting point, gauges or None, answers with ``fault_kind``)}: one run per kind,
    the sticking case of 15 µm battery foil, and every case of issue 101."""
    from tests.test_band_app_issue101 import CASES
    out = {k: ('foil_mill', None, dict(v, fault_kind=k)) for k, v in FAULT_LOOKS.items()}
    out['stuck_laps-15um'] = ('example_battery_foil', (25.0, 15.0),
                              dict(FAULT_LOOKS['stuck_laps'], fault_kind='stuck_laps'))
    for i, (kind, given, best) in enumerate(CASES):
        out[f'{kind}-{i:02d}-{best}'] = ('foil_mill', (25.0, 15.0) if kind == 'stuck_laps'
                                         else None, dict(given, fault_kind=kind))
    return out


def fault_case(name, presets):
    """(answers, case) of one of ``fault_runs``, as the app builds them from the form."""
    pid, gauge, values = fault_runs()[name]
    a = bpl.answers_from_case(presets[pid]['case'])
    a['way_in'] = 'causes'
    a['values'].update(copy.deepcopy(values))
    for q, v in zip(('entry_gauge', 'exit_gauge'), gauge or ()):
        a['values'][q], a['origins'][q] = v, 'measured'
    return a, bpl.case_from_answers(a, presets[pid])


def add_fault_runs(root):
    """Add ``fault_runs`` to the runs folder ``root`` through the app's own run store; called from
    a test class's ``prepare_runs``. Returns {name: run id}."""
    store = band_app.RunStore(Path(root), worked_examples(), engine=bd.diagnose, quiet=True)
    ids = {}
    try:
        for name, (pid, _, _) in fault_runs().items():
            a, case = fault_case(name, store.presets)
            ids[name] = store.submit(case, a, store.presets[pid], 'detailed')
            if _wait_done(store, ids[name]) != 'done':
                raise RuntimeError(f'fixture run of {name} did not finish')
    finally:
        store.stop()
    return ids


class GateEngine:
    """Holds each run until ``release()``; then returns the committed result of
    ``self.demo`` with the run's own case (as ``tests/test_band_app.fake_engine`` does)."""

    def __init__(self, demo='bearing-order-demo'):
        self.demo = demo
        self.gate = threading.Event()
        self.entered = threading.Event()
        self.calls = 0
        self.lock = threading.Lock()

    def __call__(self, case, path=None):
        with self.lock:
            self.calls += 1
        self.entered.set()
        self.gate.wait(GATE_TIMEOUT_S)
        if self.demo in ROLL_SET_DEMOS:
            with gzip.open(ROLL_SET / f'{self.demo}.result.json.gz', 'rt', encoding='utf-8') as f:
                r = json.load(f)
        elif self.demo in BETWEEN_DEMOS:
            r = committed(self.demo)
        else:
            r = json.loads((ARTIFACTS / f'{self.demo}.result.json').read_text(encoding='utf-8'))
        r['inputs'] = bd.validate_case(case)
        r['case_name'] = case['name']
        if path == 'setup':
            r['path'] = 'setup'
        return r

    def hold(self):
        self.gate.clear()
        self.entered.clear()

    def release(self):
        self.gate.set()


# SPEC28 package 10: the card types no committed demo carries (bars, records, route_friction,
# cycle), made by band_plain's own card builder from small hand-made views (synthetic values, for
# the browser checks of their charts only)
EXTRA_CARD_TYPES = ('bars', 'records', 'route_friction', 'cycle')
EXTRA_SECTION = 'more_chart_types'


class _Views(dict):
    def __missing__(self, key):
        return {}


def extra_type_cards(result):
    """The add-on cards of the four card types, completed with their chart descriptions."""
    t = [330 + 8 * abs(((a + 90) % 180) - 90) / 90 for a in range(0, 361, 30)]
    views = _Views(
        gauge_sensor_view={'available': True, 'text': 'The gauge keeps half of a 5 mm mark.',
                           'not_detected_words': 'Below half, a small reading does not mean a '
                                                 'small mark.', 'caveat': 'Synthetic values.',
                           'rows': [{'pitch_m': p, 'combined_gain': g,
                                     'text': f'Marks {p * 1000:g} mm apart: the gauge keeps '
                                             f'{g * 100:.0f} %'}
                                    for p, g in ((0.002, .12), (0.005, .5), (0.02, .93))]},
        friction_records_view={'available': True, 'case_friction': 0.03, 'what_words': 'w',
                               'caveat': 'Synthetic values.', 'rows': [
            {'label': 'Record 1', 'text': 'Record 1: friction from the force 0.031.',
             'points': [{'kind': 'force', 'value': 0.031, 'low': 0.027, 'high': 0.035},
                        {'kind': 'slip', 'value': 0.036, 'low': None, 'high': None}]},
            {'label': 'Record 2', 'text': 'Record 2: friction from the force 0.029.',
             'points': [{'kind': 'force', 'value': 0.029, 'low': 0.026, 'high': 0.033},
                        {'kind': 'torque', 'value': 0.024, 'low': 0.02, 'high': 0.028}]}]},
        route_friction_view={'available': True, 'takeaway': 'Friction of the route passes.',
                             'held': 'Synthetic values.', 'limitations': [], 'rows': [
            {'label': 'S1 260 → 135 µm', 'pass_id': 'S1', 'used': 0.035, 'ends': [0.031, 0.039],
             'contact': [0.02, 0.05], 'line': 'friction 0.035 from the logged force',
             'details': ['d'], 'held': False},
            {'label': 'F1 50 → 30 µm', 'pass_id': 'F1', 'used': 0.028, 'ends': [0.025, 0.031],
             'contact': None, 'line': 'friction 0.028 from the logged force', 'details': ['d'],
             'held': False}]},
        roll_surface_view={'available': True, 'text': 'The roll surface within one turn.',
                           'bias_words': 'b', 'caveat': 'Synthetic values.', 'series': [
            {'label': lab, 'angle_deg': list(range(0, 361, 30)),
             'temperature_k': [x + d for x in t]}
            for lab, d in (('the strip centre', 0), ('the strip edge', -6),
                           ('outside the strip', -12))]})
    cards = [c for c in bpl._cards_from_views(views, result)
             if (c.get('chart') or {}).get('type') in EXTRA_CARD_TYPES]
    return bpl._complete_cards(cards)


def add_extra_type_cards(summary, result):
    """``summary`` with the four cards in a section of their own."""
    cards = extra_type_cards(result)
    summary['addon_cards'] = list(summary.get('addon_cards') or []) + cards
    summary['addon_sections'] = list(summary.get('addon_sections') or []) + [{
        'group': EXTRA_SECTION, 'title': 'More chart types (synthetic, for the checks)',
        'cards': [c['id'] for c in cards], 'summary': 'Four cards made from hand-made values.',
        'in_use': True}]
    return summary
