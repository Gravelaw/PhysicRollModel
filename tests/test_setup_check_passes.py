"""The set-up check on every pass (SPEC24 package 5): each checked pass other than the pass under
study is computed as the pass under study of its own sub-case on the lean set-up path.

Engine fixture: the set-up check demo (healthy header, lateral flow entered) with the coarse
numerics of ``tests/test_band_lengthwise.py``, the quick roll-stack slices 0.04 / 0.02 / 0.02 m
of ``tests/test_band_roll_stack.py``, 64 bite cells, no gauge control or drive section, and the
schedule cut to one sheet pass and two foil passes (S3 0.085 -> 0.050 mm, F1, F2). Runs: F1 as
the pass under study with every pass computed, in this process with a pool of two (timed) and in
a child process with one worker; S3 as the pass under study alone; and the sub-state of F1 itself.
About 20 s alone on the development machine (4 cores); one lean run of F2 checks the guard
around the lateral-flow entry; every other test reads these results or calls
``setup_check.section`` with stated sub-states (no further engine run).

Tolerances (L13): exact equality throughout. A sub-state and a run whose pass under study is the
same pass run the same arithmetic in the same order (``diagnose`` on the set-up path; the lean
path skips only sections no row reads, ``tests/test_band_setup_path.py``), and a pooled state is
the same function of the same input in another process; measured: no leaf differs."""
import copy
import json
import multiprocessing
import pickle
import re
import unittest
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_width as bw
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from physicroll.band_plain import FORBIDDEN
from tests import run_time
from tests.run_time import Reference
from tests.test_band_lengthwise import COARSE
from tests.test_band_roll_stack import QUICK

ROOT = Path(__file__).resolve().parents[1]
SCEN = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
KEEP = ('S3', 'F1', 'F2')
BAD_WORDS = re.compile(r'\b(n/a|None|null|nan|inf)\b|setup_check\.|_m\b|_pa\b|\[|\]|->')
PCT = re.compile(r'([\d.]+) % of the limit')
# measured on the development machine (4 cores, Python 3.12), alone: the two sub-states of the
# fixture with a pool of two 4.2 to 4.5 s (starting the spawned processes included), in one
# process 7.2 s (record: R11 set a budget of three times the pooled time, 13.5 s). The guard is a
# ratio to a reference workload, not seconds: tests/run_time.py, GUARDS['sub-states with a pool
# of two'].
SUB_STATES_S = 4.5
# keys a row read from a sub-state carries beside the case-pass row of the same pass
# (and, for a row that lacks an input of the pass under study, the reason: on another pass it
# says how to get the comparison, on the pass under study what to enter)
SUB_ONLY_KEYS = ('computed_from', 'scope', 'sentence', 'limit_source', 'reason')
COIL_IDS = ('coil_ridges', 'coil_build')


def fixture(case_pass='F1', per_pass='all', workers=None):
    c = bd.load_case(SCEN)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].split()[0] in KEEP]
    row = next(s for s in c['schedule'] if s['label'].startswith(case_pass))
    for k in sc.SUB_PASS_KEYS:
        c['pass'][k] = row[k]
    # Part B (package 7) is the demo's; not run here
    c['setup_check'].update(route_labels=None, per_pass=per_pass, per_pass_workers=workers,
                            sensitivity=None)
    return c


def _json(r):
    return json.loads(bd.result_json(r))


def _run(job):
    if job == 'case_pass_state':
        eff = bd.validate_case(fixture())
        passes, _, _ = sc.route(eff, eff['setup_check'])
        p = next(p for p in passes if p['is_case_pass'])
        st = sc.sub_state(sc.sub_case(eff, p))
        return dict(st, values=sc._values(st['state'], sc.sub_case(eff, p)))
    return _json(bd.diagnose(fixture(*job), path='setup'))


JOBS = (('F1', 'all', 1), ('S3', 'case_pass_only', None), 'case_pass_state')
R = {}


def setUpModule():
    ctx = multiprocessing.get_context('spawn')
    timed = []
    orig = sc.run_sub_states

    def run_timed(subs, workers):
        with Reference('sub-states with a pool of two') as ref:
            out = orig(subs, workers)
        timed.append(ref.record())
        return out
    try:
        with ProcessPoolExecutor(max_workers=len(JOBS), mp_context=ctx) as ex:
            futures = [ex.submit(_run, j) for j in JOBS]
            with mock.patch.object(sc, 'run_sub_states', run_timed):
                R['pooled'] = _json(bd.diagnose(fixture(workers=2), path='setup'))
            out = [f.result() for f in futures]
    except (BrokenProcessPool, OSError, pickle.PicklingError):
        with mock.patch.object(sc, 'run_sub_states', run_timed):
            R['pooled'] = _json(bd.diagnose(fixture(workers=2), path='setup'))
        out = [_run(j) for j in JOBS]
    R['sub_states'] = timed[0]
    R.update(zip(('serial', 'S3_case', 'F1_state'), out))


def rows_of(res, code):
    p = next(p for p in res['setup_check']['passes'] if p['label'].startswith(code))
    return {r['class_id']: r for r in p['rows']}


def every_row(sec):
    return [r for p in sec['passes'] for r in p['rows']] + sec['route_rows']


def effective(**kw):
    eff = bd.validate_case(fixture())
    eff['setup_check'].update(kw)
    return eff


def engine(sec):
    return {e['label'].split()[0]: e for e in sec['per_pass_engine']['passes']}


class EveryPassTests(unittest.TestCase):
    def test_every_pass_is_computed(self):
        s = R['pooled']['setup_check']
        e = engine(s)
        self.assertEqual({k: v['status'] for k, v in e.items()},
                         {'S3': 'COMPUTED', 'F1': 'CASE_PASS', 'F2': 'COMPUTED'})
        self.assertEqual(e['S3']['path'], 'setup_lean')
        self.assertNotIn('CASE_PASS_ONLY', s['status_counts'])
        for p in s['passes']:                       # the scope says what the table does
            for r in p['rows']:
                if r['class_id'] in sc.CASE_ONLY_IDS:
                    self.assertEqual(r['scope'], 'this_pass', (p['label'], r['class_id']))
        for code in ('S3', 'F2'):
            for cid, r in rows_of(R['pooled'], code).items():
                if cid in sc.CASE_ONLY_IDS:
                    self.assertEqual(r['computed_from'], 'setup_lean', cid)
                    self.assertEqual(r['scope'], 'this_pass')
        v = e['F2']['values']
        self.assertGreater(v['roll_stack_levels']['kernel']['kiss_force_n'], 0.0)
        self.assertIsNotNone(v['coil_winding_temperature_k'])
        self.assertIn(sc.SUB_STATE_SENTENCE, s['sentences'])
        self.assertIn(sc.SUB_BASIS, s['basis'])
        self.assertIn(sc.SUB_LIMITATION, s['limitations'])
        self.assertEqual(R['pooled']['width']['failures'], [])

    def test_pooled_equals_serial(self):
        """Exact: the number of processes never changes a result (the inputs differ only by
        the entered number of workers)."""
        a, b = copy.deepcopy(R['pooled']), copy.deepcopy(R['serial'])
        self.assertEqual(a['inputs']['setup_check'].pop('per_pass_workers'), 2)
        self.assertEqual(b['inputs']['setup_check'].pop('per_pass_workers'), 1)
        self.assertEqual(a, b)

    def test_identity_with_the_pass_as_pass_under_study(self):
        """L9, exact: the S3 rows read from S3's sub-state equal the rows of a run whose pass
        under study is S3 (same set-up path), apart from the words that say where the value
        comes from."""
        sub, case = rows_of(R['pooled'], 'S3'), rows_of(R['S3_case'], 'S3')
        compared = 0
        for cid in sc.CASE_ONLY_IDS:
            if cid not in sub:
                continue
            a = {k: v for k, v in sub[cid].items() if k not in SUB_ONLY_KEYS}
            b = {k: v for k, v in case[cid].items() if k not in SUB_ONLY_KEYS}
            self.assertEqual(a, b, cid)
            if cid not in COIL_IDS and sub[cid]['status'] != 'NOT_ASSESSABLE':
                self.assertEqual(sub[cid]['sentence'], case[cid]['sentence'], cid)
            elif sub[cid]['status'] == 'NOT_ASSESSABLE':
                self.assertEqual(case[cid]['status'], 'NOT_ASSESSABLE', cid)
            compared += 1
        self.assertGreaterEqual(compared, 8)
        eff = bd.validate_case(fixture('S3', 'case_pass_only'))
        p = next(p for p in sc.route(eff, eff['setup_check'])[0] if p['is_case_pass'])
        self.assertEqual(engine(R['pooled']['setup_check'])['S3']['values'],
                         sc._values(R['S3_case'], sc.sub_case(eff, p)))
        # package 6: the gauge elasticities of S3 from its own sub-state's force derivatives
        # equal those of the run whose pass under study is S3 (exact)
        g = [next(e for e in r['setup_check']['gauge_tolerance']['passes']
                  if e['label'].startswith('S3')) for r in (R['pooled'], R['S3_case'])]
        self.assertEqual(g[0]['elasticities'], g[1]['elasticities'])
        self.assertIsNotNone(g[0]['elasticities']['gap_open'])

    def test_case_pass_state_equals_the_main_run(self):
        """The sub-state of the pass under study itself gives the main run's values (exact)."""
        st = R['F1_state']
        self.assertEqual(st['status'], 'COMPUTED')
        eff = bd.validate_case(fixture())
        p = next(p for p in sc.route(eff, eff['setup_check'])[0] if p['is_case_pass'])
        self.assertEqual(st['values'], sc._values(R['pooled'], sc.sub_case(eff, p)))
        for path in (('width', 'shape', 'steady'), ('width', 'troughs'),
                     ('width', 'coil_temperature'), ('bite',)):
            self.assertEqual(sc._get(st['state'], *path), sc._get(sc.slim(R['pooled']), *path),
                             path)

    def test_sentences_statuses_and_json(self):
        s = R['pooled']['setup_check']
        json.dumps(s, allow_nan=False)
        allowed = {r['id']: r['statuses_allowed']
                   for r in rr.register('battery_collector_foil', effective())}
        for r in every_row(s):
            self.assertIn(r['status'], allowed[r['class_id']], (r['class_id'], r['label']))
            if r['status'] == 'NOT_ASSESSABLE':
                self.assertTrue(r['reason'], r['class_id'])
        for t in sc.all_sentences(s):
            self.assertIsNone(BAD_WORDS.search(t), t)
            for w in FORBIDDEN:
                self.assertNotIn(w, t.lower(), t)
            for m in PCT.finditer(t):
                self.assertLessEqual(float(m.group(1)), 100.0, t)
        ridge = rows_of(R['pooled'], 'F2')['coil_ridges']
        self.assertIn('winding model for this pass with the coil sizes entered for the case',
                      ridge['sentence'])
        self.assertEqual(ridge['limit'], sc.critical_ridge_height(
            sc.sub_case(effective(), {'src': fixture()['schedule'][2], 'is_case_pass': False})))

    def test_wall_clock(self):
        run_time.check(self, 'sub-states with a pool of two', R['sub_states'])

    def test_rows_outside_the_sub_states_are_unchanged(self):
        """Additive: with the other passes computed, every row that does not read a sub-state
        is the row of ``per_pass: 'case_pass_only'`` (the package 4 table)."""
        s = R['pooled']['setup_check']
        old = sc.section(effective(per_pass='case_pass_only'), R['pooled'])
        self.assertEqual(old['route_rows'], s['route_rows'])
        for p_new, p_old in zip(s['passes'], old['passes']):
            for a, b in zip(p_new['rows'], p_old['rows']):
                if (a['class_id'] in ('thickness', 'off_gauge_speed_change')
                        and a.get('computed_from') == 'main_result'):
                    # package 6: the gauge budget carries the passes before it, which
                    # 'case_pass_only' does not compute (and this call passes no force
                    # derivatives of the pass under study): not assessable, never a number
                    self.assertEqual(b['status'], 'NOT_ASSESSABLE')
                    self.assertIsNone(b['value'])
                elif a.get('computed_from') == 'main_result':
                    # the pass under study: the same row; its scope says the table now has
                    # this class on every checked pass
                    self.assertEqual((a['scope'], b['scope']), ('this_pass', 'case_pass_only'))
                    self.assertEqual(dict(a, scope=None), dict(b, scope=None))
                elif a.get('computed_from'):
                    self.assertEqual(b['status'], 'CASE_PASS_ONLY')
                elif a['class_id'] == 'softening_in_coil':
                    self.assertEqual({k: v for k, v in a.items() if k != 'coil_temperature'},
                                     b)
                else:
                    self.assertEqual(a, b)
        self.assertEqual(old['per_pass_engine']['computed_labels'], [])
        self.assertNotIn(sc.SUB_STATE_SENTENCE, old['sentences'])


def _states(entries):
    """A stand-in for ``run_sub_states`` returning stated sub-states in order."""
    def run(subs, workers):
        assert len(subs) == len(entries)
        return [copy.deepcopy(e) for e in entries]
    return run


class FailureTests(unittest.TestCase):
    """L6 and L15 at the reader: stated sub-states (no engine run)."""

    def _section(self, entries, res=None, **kw):
        with mock.patch.object(sc, 'run_sub_states', _states(entries)):
            return sc.section(effective(**kw), res or R['pooled'])

    def test_a_failed_pass_is_not_assessable_and_the_rest_stands(self):
        good = {'status': 'COMPUTED', 'state': R['F1_state']['state']}
        s = self._section([{'status': 'FAILED', 'reason': 'per-pass state: fixture failure'},
                           good])
        self.assertEqual(engine(s)['S3']['status'], 'FAILED')
        self.assertEqual(s['per_pass_engine']['failed_labels'][0].split()[0], 'S3')
        for cid, r in rows_of({'setup_check': s}, 'S3').items():
            if cid in sc.CASE_ONLY_IDS:
                self.assertEqual(r['status'], 'NOT_ASSESSABLE', cid)
                self.assertIsNone(r['value'])
                self.assertEqual(r['reason'], 'per-pass state: fixture failure')
                self.assertIn('the computation of this pass on its own did not finish',
                              r['sentence'])
        f2 = rows_of({'setup_check': s}, 'F2')
        self.assertEqual(f2['bending_range']['status'],
                         rows_of(R['pooled'], 'F1')['bending_range']['status'])
        self.assertIsNotNone(f2['roll_kiss']['kiss_force_n'])

    def test_a_state_that_did_not_converge_is_never_read(self):
        st = copy.deepcopy(R['F1_state']['state'])
        for lv in st['width']['roll_stack']['levels'].values():
            if isinstance(lv, dict) and 'status' in lv:
                lv['status'] = 'BASE_NOT_CONVERGED'
                lv['reason'] = 'the roll stack did not converge at the case pass (fixture)'
        s = self._section([{'status': 'COMPUTED', 'state': st},
                           {'status': 'COMPUTED', 'state': R['F1_state']['state']}])
        s3 = rows_of({'setup_check': s}, 'S3')
        for cid in ('profile', 'bending_range', 'roll_kiss', 'edge_tension'):
            if cid in s3:
                self.assertEqual(s3[cid]['status'], 'NOT_ASSESSABLE', cid)
                self.assertIsNone(s3[cid]['value'], cid)
                self.assertIn('fixture', s3[cid]['reason'])
                self.assertIn('did not converge', s3[cid]['sentence'])
        self.assertIsNotNone(s3['coil_ridges']['limit'])

    def test_the_coil_temperature_of_each_pass_is_its_own(self):
        """Softening (can stock: per pass): the winding temperature beside a pass's row is
        that pass's own sub-state's, never the pass under study's."""
        st = copy.deepcopy(R['F1_state']['state'])
        st['width']['coil_temperature']['winding_temperature_k'] = 400.0
        res = copy.deepcopy(R['pooled'])
        res['thermal_check']['product_id'] = 'can_body_stock'     # its limits looked up for it
        s = self._section([{'status': 'COMPUTED', 'state': st},
                           {'status': 'COMPUTED', 'state': R['F1_state']['state']}], res,
                          product='can_body_stock')
        soft = {c: rows_of({'setup_check': s}, c)['softening_in_coil'] for c in KEEP}
        self.assertEqual(soft['S3']['coil_temperature']['winding_temperature_k'], 400.0)
        self.assertEqual(soft['S3']['coil_temperature']['computed_from'], 'setup_lean')
        self.assertNotIn('computed_from', soft['F1']['coil_temperature'])
        self.assertEqual(soft['F2']['coil_temperature']['winding_temperature_k'],
                         soft['F1']['coil_temperature']['winding_temperature_k'])

    def test_an_edge_beyond_the_linear_law_is_not_assessable(self):
        """A6 (c): an edge the roll model marks as so tight that it would yield (or slack) is
        not assessable on that pass; no tension of the other level stands for it."""
        st = copy.deepcopy(R['F1_state']['state'])
        lv = st['width']['roll_stack']['levels']
        lv['pointwise']['edge_tension']['status'] = 'COMPUTED'
        lv['pointwise']['edge_tension']['edges'] = {
            'far': {'status': 'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL', 'tension_deviation_pa': None}}
        lv['kernel']['edge_tension']['status'] = 'COMPUTED'
        lv['kernel']['edge_tension']['edges'] = {
            'far': {'status': 'TIGHT_EDGE', 'tension_deviation_pa': 5e6}}
        s = self._section([{'status': 'COMPUTED', 'state': st},
                           {'status': 'COMPUTED', 'state': R['F1_state']['state']}])
        r = rows_of({'setup_check': s}, 'S3')['edge_tension']
        self.assertEqual(r['status'], 'NOT_ASSESSABLE')
        self.assertIsNone(r['value'])
        self.assertIn('the edge would yield', r['sentence'])
        self.assertIn('flow stress of the pass', r['reason'])

    def test_a_state_that_raises_is_failed(self):
        out = sc.sub_state({'case_schema': 'no such schema'})
        self.assertEqual(out['status'], 'FAILED')
        self.assertTrue(out['reason'].startswith('per-pass state: '))

    def test_a_pool_that_cannot_start_runs_here(self):
        bad = [{'case_schema': 'no such schema', 'n': i} for i in range(2)]
        pooled = sc.run_sub_states(bad, 2)                  # a real spawn pool
        with mock.patch.object(sc, 'ProcessPoolExecutor', side_effect=OSError('no pool')):
            here = sc.run_sub_states(bad, 2)
        self.assertEqual(pooled, here)
        self.assertEqual([x['status'] for x in here], ['FAILED', 'FAILED'])


class InputTests(unittest.TestCase):
    def check(self, edit, text):
        c = fixture()
        edit(c)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        self.check(lambda c: c['setup_check'].update(per_pass=['X9']),
                   "setup_check.per_pass must name passes of the route: 'X9'")
        lab = fixture()['schedule'][0]['label']
        self.check(lambda c: c['setup_check'].update(per_pass=[lab, lab]),
                   'setup_check.per_pass must name each pass once')
        self.check(lambda c: c['setup_check'].update(per_pass=[]),
                   'setup_check.per_pass must be one of')
        for w in (0, 9, 2.0, True):
            self.check(lambda c, w=w: c['setup_check'].update(per_pass_workers=w),
                       'setup_check.per_pass_workers must be null or a whole number from 1 to 8')

    def test_per_pass_list(self):
        f2 = fixture()['schedule'][2]['label']
        good = {'status': 'COMPUTED', 'state': R['F1_state']['state']}
        with mock.patch.object(sc, 'run_sub_states', _states([good])):
            s = sc.section(effective(per_pass=[f2]), R['pooled'])
        e = engine(s)
        self.assertEqual((e['S3']['status'], e['F2']['status']), ('NOT_SELECTED', 'COMPUTED'))
        r = rows_of({'setup_check': s}, 'S3')['roll_kiss']
        self.assertEqual(r['status'], 'CASE_PASS_ONLY')
        self.assertIn('not among the passes chosen to be computed on their own', r['sentence'])

    def test_workers(self):
        self.assertEqual(sc.workers_to_use({'per_pass_workers': 3}, 2), 2)
        self.assertEqual(sc.workers_to_use({'per_pass_workers': 1}, 4), 1)
        self.assertLessEqual(sc.workers_to_use({'per_pass_workers': None}, 9),
                             sc.DEFAULT_WORKERS)

    def test_sub_case(self):
        eff = bd.validate_case(fixture())
        eff['width_model']['incoming_ridges'] = [{'position_m': 0.3, 'height_m': 1e-7,
                                                  'width_m': 0.02}]
        eff['width_model']['entry_crown_m'] = 1e-6
        passes, _, _ = sc.route(eff, eff['setup_check'])
        s3, f1 = passes[0], passes[1]
        sub = sc.sub_case(eff, s3)
        for k in bw.CASE_PASS_KEYS + ('exit_speed_m_s',):
            self.assertEqual(sub['pass'][k], s3['src'][k])
        for k in ('width_m', 'work_roll_radius_m'):
            self.assertEqual(sub['pass'][k], eff['pass'][k])
        self.assertEqual((sub['schedule'], sub['setup_check']), ([], None))
        self.assertEqual(sub['width_model']['incoming_ridges'], [])
        self.assertIsNone(sub['width_model']['entry_crown_m'])
        self.assertEqual(sub['width_model']['roll_stack'], eff['width_model']['roll_stack'])
        self.assertEqual(sub['width_model']['coil'], eff['width_model']['coil'])
        own = sc.sub_case(eff, f1)                  # the pass under study keeps its inputs
        self.assertEqual(own['width_model']['incoming_ridges'],
                         eff['width_model']['incoming_ridges'])
        self.assertEqual([x['input'] for x in sc._not_carried(eff)],
                         ['width_model.entry_crown_m', 'width_model.incoming_ridges'])
        ctx = sc._Ctx(sub, {}, [])
        ctx.sub, ctx.not_carried = True, {x['input']: x['what'] for x in sc._not_carried(eff)}
        self.assertIn('entered for the pass under study only',
                      sc._case_only_reason(ctx, 'width_model.incoming_ridges', 'x', 'y'))
        self.assertIn('check this pass as the pass under study and enter it there',
                      sc._case_only_reason(ctx, 'width_model.gap_crown_m', 'x', 'y'))
        ctx.sub = False
        self.assertEqual(sc._case_only_reason(ctx, 'width_model.incoming_ridges', 'x', 'y'),
                         'x; y')


class LateralFlowTests(unittest.TestCase):
    """Section 0 item 6: a flat steady profile with the lateral flow entered (S3 as the pass
    under study on the healthy header) no longer fails the width section."""

    def test_flat_profile(self):
        r = R['S3_case']
        self.assertNotEqual(r['width'].get('status'), 'FAILED')
        self.assertEqual(r['width']['failures'], [])
        lf = r['width']['shape']['lateral_flow']
        self.assertEqual(lf['kernel_level']['status'], 'NOT_DEFINED')
        self.assertEqual(lf['kernel_level']['reason'], bw.LF_FLAT_REASON)
        self.assertIn('flatness_status', lf['kernel_level'])
        self.assertIn('At the kernel level there is no ratio: ' + bw.LF_FLAT_REASON,
                      lf['finding'])
        self.assertNotIn('None', lf['finding'])
        self.assertEqual(lf['linear_feedback'].get('peak_ratio_reason'), bw.LF_FLAT_REASON)

    def test_an_error_there_fails_that_entry_only(self):
        c = fixture('F2')
        c['setup_check'] = None
        with mock.patch.object(bw, 'lateral_flow_section', side_effect=KeyError('reason')):
            r = bd.diagnose(c, path='setup', lean=True)
        self.assertEqual(r['width']['shape']['lateral_flow']['status'], 'FAILED')
        self.assertIn("shape.lateral_flow: KeyError: 'reason'", r['width']['failures'])
        self.assertNotEqual(r['width'].get('status'), 'FAILED')
        self.assertIsNotNone(r['width']['roll_stack']['levels']['kernel']['base'])


if __name__ == '__main__':
    unittest.main()
