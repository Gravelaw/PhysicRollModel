"""The set-up path of ``diagnose`` (SPEC24 package 3): ``path='setup'`` leaves out the
diagnosis-only sections and ``lean=True`` a few more; every result leaf both paths compute is
equal exactly (L9; the same arithmetic in the same order, so L13 allows ``==``).

Fixtures: one coarse battery-foil case (the numerics of ``tests/test_band_v2_sections.py``,
``COARSE``; 64 bite cells, two schedule rows, the thermal sensitivity on its ``partition``
mode so that its per-pass extension is exercised) run full, set-up and lean; and the coarse
half-space fixture of ``tests/test_band_halfspace.py`` run full and set-up; and the thin-gauge
chatter demo with a thickness gauge that cannot resolve the observed pitches (the not-detected
note), run full and set-up. The seven states run in four spawn processes (about 45 s alone on
the development machine, 4 cores).

Half-space tolerance (L13), measured: the reduced half-space bites warm-start from the nearest
stored solution, so their values could depend on the order of derivation. Running both paths
on the half-space fixture gave the largest relative difference 0 over every leaf (the bite
outputs included) and the same derivation count (26), so ten times that is 0: the comparison
is exact, and a difference would mean the derivation order changed (a defect, not a tolerance).

Run time, development machine, one process alone: the battery-foil fixture 16.2 s full, 9.5 s
set-up, 5.5 s lean (lesson 11). The run-time guard is a ratio, not seconds
(``tests/run_time.py``): each state is timed together with a fixed reference workload in its
own process, just before and after it, so a busy runner does not fail it (a CI run with the
whole suite at 1.5 times its usual time read 29.6 s against the earlier limit of 28.5 s, three
times 9.5 s)."""
import json
import multiprocessing
import pickle
import unittest
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_roll_stack as brs
from tests import before_a12
from tests.test_band_halfspace import coarse_battery
from tests.test_band_lengthwise import COARSE, SCEN
from tests.test_band_roll_stack import QUICK, _inputs
from tests.test_band_sensors_gauge import G as GAUGE
from tests import run_time
from tests.run_time import Reference
from physicroll.band_plain import as_v2

MARK = bp.not_computed_setup()
SETUP_S, LEAN_S = 9.5, 5.5                 # development machine, one process alone (record)
# the state's seconds over the reference workload's, in the same process (tests/run_time.py);
# measured on the development machine (4 cores, Python 3.12, the seven states in four processes
# as setUpModule runs them), three runs (the set-up state 7.3 to 8.7 s, the reference 0.17 to
# 0.22 s); the limit is twice the largest, so a set-up or lean path three times slower fails
# (the ratios and the limits: tests/run_time.py GUARDS, 'set-up path' and 'lean set-up path')
# reported, not compared: a count of derivations; flags and limitations are checked apart
NOT_COMPARED = ('bite_derivations', 'flags', 'limitations', 'hypotheses', 'leading_hypotheses',
                'path', 'hypotheses_status', 'hypotheses_reason')
SETUP_SKIPPED = {'family_summary', 'forced_response', 'recommended_next_measurements',
                 'signatures', 'strip_map', 'time_simulation', 'width.flatness_control',
                 'width.gauge_trend', 'width.thermal_sensitivity.per_pass',
                 'width.zone_step_test'}
LEAN_SKIPPED = SETUP_SKIPPED | {'levers', 'chatter.speed_consistent'}
# written by band_thermal.attach_per_pass beside thermal_sensitivity.per_pass (full path only)
PER_PASS_KEYS = {'width.thermal_sensitivity.per_pass_note',
                 'width.thermal_sensitivity.per_pass_onset_shape_basis',
                 'width.thermal_sensitivity.per_pass_text'}


def battery_case():
    """The coarse battery-foil case (operating bite model as entered, 'auto')."""
    c = bd.load_case(before_a12.path('battery_foil'))
    c['width_model']['numerics'] = dict(COARSE)
    c['model_options']['thermal_sensitivity'] = 'partition'
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].split()[0] in ('S3', 'F2')]
    return c


def gauge_case():
    """The thin-gauge chatter demo (v2) with a thickness gauge that keeps less than half of the
    observed mark pitches and 'gauge variation not detected' observed: the result carries the
    not-detected note the full path completes from the hypotheses (as
    tests/test_band_sensors_gauge.py)."""
    c = as_v2(bd.load_case(SCEN / 'band_diagnosis_thin_gauge_chatter.json'))
    c['observation']['gauge_variation_detected'] = False
    c['observation']['gauge_variation_amplitude_m'] = 2e-6
    c['measurement'] = {'shapemeter': None, 'thickness_gauge': dict(GAUGE)}
    c['schedule'] = []                       # the note needs the case pass only (run time)
    return c


def _run(which, mode):
    case = {'battery': battery_case, 'gauge': gauge_case}.get(
        which, lambda: coarse_battery('half_space'))()
    kw = {'diagnosis': {}, 'setup': {'path': 'setup'},
          'lean': {'path': 'setup', 'lean': True}}[mode]
    with Reference() as ref:
        r = bd.diagnose(case, **kw)
    return json.loads(bd.result_json(r)), ref.record()


def _job(runs):
    return [_run(which, mode) for which, mode in runs]


JOBS = ([('half_space', 'diagnosis')], [('half_space', 'setup')],
        [('battery', 'diagnosis'), ('battery', 'setup'), ('battery', 'lean')],
        [('gauge', 'diagnosis'), ('gauge', 'setup')])
R = {}


def setUpModule():
    try:
        ctx = multiprocessing.get_context('spawn')
        with ProcessPoolExecutor(max_workers=len(JOBS), mp_context=ctx) as ex:
            out = list(ex.map(_job, JOBS))
    except (BrokenProcessPool, OSError, pickle.PicklingError):
        out = [_job(j) for j in JOBS]               # serially when no pool can start
    for runs, res in zip(JOBS, out):
        for key, val in zip(runs, res):
            R[key] = val


def compare(full, other):
    """Walk the full result against another: leaves present in both are compared exactly
    (value and type); a value of the other that is the set-up marker where the full one is not
    is counted as skipped (its path kept). Returns a dict of counts and paths."""
    acc = {'equal': 0, 'diff': [], 'skipped': set(), 'only_full': set(), 'only_other': set()}

    def walk(a, b, path):
        if b == MARK and a != MARK:
            acc['skipped'].add(path)
        elif isinstance(a, dict) and isinstance(b, dict):
            for k in a:
                if k in b:
                    walk(a[k], b[k], f'{path}.{k}' if path else k)
                else:
                    acc['only_full'].add(f'{path}.{k}' if path else k)
            acc['only_other'].update(f'{path}.{k}' if path else k for k in b if k not in a)
        elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f'{path}[{i}]')
        elif a == b and type(a) is type(b):
            acc['equal'] += 1
        else:
            acc['diff'].append((path, str(a)[:80], str(b)[:80]))
    walk({k: v for k, v in full.items() if k not in NOT_COMPARED},
         {k: v for k, v in other.items() if k not in NOT_COMPARED}, '')
    return acc


def check_flags_and_limitations(test, full, other, skipped):
    """The other path's flags are the full path's less flags raised inside the skipped parts or
    by the hypothesis step; its limitations are the full path's less the hypothesis step's
    'could not be evaluated' sentences."""
    test.assertEqual(set(other['flags']) - set(full['flags']), set())
    inside = json.dumps([_at(full, p) for p in sorted(skipped)])
    for f in set(full['flags']) - set(other['flags']):
        test.assertTrue(f'"{f}"' in inside or f in bd.SETUP_PATH_HYPOTHESIS_FLAGS, f)
    test.assertEqual(other['limitations'],
                     [x for x in full['limitations'] if not x.startswith('Hypothesis ')])


def _at(result, path):
    for k in path.split('.'):
        result = result[k]
    return result


class SetupPathIdentityTests(unittest.TestCase):
    """Battery-foil fixture: full against set-up, and full against lean."""

    @classmethod
    def setUpClass(cls):
        cls.full, cls.full_s = R[('battery', 'diagnosis')]
        cls.setup, cls.setup_s = R[('battery', 'setup')]
        cls.lean, cls.lean_s = R[('battery', 'lean')]

    def check_identity(self, other, skipped, label):
        acc = compare(self.full, other)
        self.assertEqual(acc['diff'], [], label)
        self.assertEqual(acc['skipped'], skipped, label)
        self.assertEqual(acc['only_full'], PER_PASS_KEYS, label)
        self.assertEqual(acc['only_other'], set(), label)
        self.assertGreater(acc['equal'], 10000, label)       # 10,756 and 10,525 measured
        return acc

    def test_every_leaf_both_paths_compute_is_equal(self):
        self.check_identity(self.setup, SETUP_SKIPPED, 'setup')

    def test_lean_keeps_its_leaves_equal(self):
        self.check_identity(self.lean, LEAN_SKIPPED, 'lean')

    def test_skipped_sections_carry_the_one_reason(self):
        for res, skipped in ((self.setup, SETUP_SKIPPED), (self.lean, LEAN_SKIPPED)):
            for path in skipped:
                sec = _at(res, path)
                self.assertEqual(sec, {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                                       'reason': 'not computed on the set-up path'}, path)
            # a skipped section is never read as FAILED or as empty (L2)
            self.assertEqual(res['hypotheses'], [])
            self.assertEqual(res['leading_hypotheses'], [])
            self.assertEqual(res['hypotheses_status'], 'NOT_COMPUTED_SETUP_PATH')
            self.assertEqual(res['hypotheses_reason'], bp.SETUP_PATH_REASON)
        self.assertTrue(self.full['hypotheses'])
        for key in ('path', 'hypotheses_status', 'hypotheses_reason'):
            self.assertNotIn(key, self.full)                  # keys only on the set-up path
        self.assertEqual(self.setup['path'], 'setup')
        self.assertEqual(self.lean['path'], 'setup_lean')

    def test_flags_and_limitations(self):
        """The set-up flags are the full path's less flags raised inside the skipped sections;
        the limitations are the same."""
        for res, skipped in ((self.setup, SETUP_SKIPPED), (self.lean, LEAN_SKIPPED)):
            check_flags_and_limitations(self, self.full, res, skipped)
            missing = set(self.full['flags']) - set(res['flags'])
        self.assertTrue(missing)        # the flatness loop's flags (the case enters the loop)

    def test_bite_derivations_reported(self):
        self.assertEqual(self.setup['bite_derivations'], self.full['bite_derivations'])
        self.assertLess(self.lean['bite_derivations'], self.full['bite_derivations'])

    def test_results_are_json_safe_and_keep_the_top_status(self):
        for res in (self.setup, self.lean):
            json.dumps(res, allow_nan=False)
            self.assertEqual(res['status'], bd.STATUS)

    def test_run_time(self):
        """Not several times slower than designed: the state's seconds over the reference
        workload's in the same process, against twice the largest ratio measured on the
        development machine; one state each."""
        run_time.check(self, 'set-up path', self.setup_s)
        run_time.check(self, 'lean set-up path', self.lean_s)


class HalfSpaceSetupPathTests(unittest.TestCase):
    """The reduced half-space bites warm-start from stored solutions: the set-up path derives
    the same bites in the same order, so every leaf is equal exactly (tolerance measured as 0,
    module docstring)."""

    def test_half_space_leaves_equal_exactly(self):
        full, setup = R[('half_space', 'diagnosis')][0], R[('half_space', 'setup')][0]
        # the bite model is read from the flags, never from bite.source (SPEC24 0, 12c)
        self.assertIn(bp.HALF_SPACE_FLAG, full['bite']['flags'])
        acc = compare(full, setup)
        self.assertEqual(acc['diff'], [])
        self.assertEqual(acc['skipped'], SETUP_SKIPPED - {'width.thermal_sensitivity.per_pass'})
        self.assertEqual(acc['only_full'] | acc['only_other'], set())
        self.assertGreater(acc['equal'], 10000)                  # 10,350 measured
        self.assertEqual(setup['bite_derivations'], full['bite_derivations'])


class GaugeNoteTests(unittest.TestCase):
    """The not-detected note of the thickness gauge: the full path completes it from the
    hypotheses; the set-up path carries the whole note and its companion key as not computed,
    never a shorter sentence. Every other leaf is equal."""

    def test_note_on_both_paths(self):
        full, setup = R[('gauge', 'diagnosis')][0], R[('gauge', 'setup')][0]
        tg_f = full['measurement']['thickness_gauge']
        tg_s = setup['measurement']['thickness_gauge']
        self.assertIn('tally is NOT changed', tg_f['not_detected_note'])
        self.assertTrue(tg_f['hypotheses_using_the_observation'])
        for hid in tg_f['hypotheses_using_the_observation']:
            self.assertIn(hid, tg_f['not_detected_note'])
        self.assertEqual(tg_s['not_detected_note'], MARK)
        self.assertEqual(tg_s['hypotheses_using_the_observation'], MARK)
        acc = compare(full, setup)
        self.assertEqual(acc['diff'], [])
        note = {'measurement.thickness_gauge.not_detected_note',
                'measurement.thickness_gauge.hypotheses_using_the_observation'}
        self.assertTrue(note <= acc['skipped'])
        for p in acc['skipped']:
            self.assertIn(p, set(bd.SETUP_PATH_SKIPPED), p)
        self.assertEqual(acc['only_other'], set())
        check_flags_and_limitations(self, full, setup, acc['skipped'])


class LeanKissOnsetTests(unittest.TestCase):
    """The lean path keeps the kiss onset by bending and leaves out the searches by added camber
    and by strip width (mill-data demo pass, quick stack numerics; ``band_roll_stack.section``
    directly, as ``tests/test_band_roll_stack.py``)."""

    @classmethod
    def setUpClass(cls):
        args = _inputs({'numerics': dict(QUICK)})
        cls.full = brs.section(*args)
        cls.lean = brs.section(*args, onset_kinds=('bending',))

    def test_bending_onset_kept_the_others_marked(self):
        acc = compare(self.full, self.lean)
        skipped = {f'levels.{lv}.kiss_onset.{k}' for lv in self.full['levels']
                   for k in ('added_camber', 'strip_width')
                   if 'kiss_onset' in self.full['levels'][lv]}
        self.assertTrue(skipped)
        self.assertEqual(acc['skipped'], skipped)
        # the solve counter counts the searches; every other leaf is equal
        self.assertEqual([d[0] for d in acc['diff']], ['numerics.full_solves'])
        self.assertLess(self.lean['numerics']['full_solves'], self.full['numerics']['full_solves'])
        self.assertTrue(set(self.lean['flags']) <= set(self.full['flags']))
        for lv in self.lean['levels'].values():
            if 'kiss_onset' in lv:
                self.assertEqual(lv['kiss_onset']['bending']['status'], 'FOUND')

    def test_foil_block_keeps_the_marker(self):
        on = brs.roll_kiss_block(self.lean)['levels']['kernel']['onsets']
        self.assertEqual(on['added_camber'], MARK)
        self.assertEqual(on['strip_width'], MARK)
        self.assertEqual(on['bending'], brs.roll_kiss_block(self.full)['levels']['kernel'][
            'onsets']['bending'])


class ArgumentTests(unittest.TestCase):
    def test_refused_arguments(self):
        case = battery_case()
        for kw, text in (({'path': 'fast'}, "path must be 'diagnosis' or 'setup'"),
                         ({'lean': True}, "lean=True needs path='setup'"),
                         ({'path': 'setup', 'lean': 1}, 'lean must be true or false')):
            with self.assertRaises(ValueError) as cm:
                bd.diagnose(case, **kw)
            self.assertIn(text, str(cm.exception))


if __name__ == '__main__':
    unittest.main()
