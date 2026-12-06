"""Fixture runs folder for the browser tests (SPEC28 package 2).

Built at test time from the ten committed demo results, through the app's own run store, so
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
import json
from pathlib import Path
import shutil
import threading
import time

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl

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
}
FAILED_NAME = 'failed fixture run'
INTERRUPTED_NAME = 'interrupted fixture run'
FAILED_TEXT = 'fixture: the engine refused this case'
GATE_TIMEOUT_S = 300        # a held run is released at the latest after this (no test hangs)


def worked_examples():
    return band_app.load_worked_examples(SCENARIOS)


def committed(name):
    """The committed result of demo ``name`` as the engine of its way in returns it."""
    r = json.loads((ARTIFACTS / f'{name}.result.json').read_text(encoding='utf-8'))
    if DEMOS[name][1] == 'setup':
        r['path'] = 'setup'            # the set-up path's engine run marks its result so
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
