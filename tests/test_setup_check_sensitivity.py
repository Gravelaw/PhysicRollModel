"""Part B of the set-up check (SPEC24 package 7): how each setting moves each margin, and the
operating windows.

Engine fixture: the set-up check demo with the coarse numerics of ``tests/test_band_lengthwise``,
the quick roll-stack slices of ``tests/test_band_roll_stack``, 64 bite cells, no gauge control or
drive section, and the route cut to the final pass F2 (30 -> 18 um) as the pass under study, with
three settings (entry tension, the exit gauge, coolant temperature) and two workers (at most two
processes, so the parallel test groups keep their wall-time budgets). One run of
``diagnose`` on the lean set-up path (the base, the accuracy state, 12 stencil states and at most six
window checks, pooled); then four friction states for the research's force cell (two workers,
pooled) and one of them again in this process (pooled equals serial). About 40 s alone on the
development machine (4 cores); every other test reads these results or calls the pure parts of
``setup_sensitivity`` with stated cells or states. The full demo is not run here.

Tolerances (L13): a re-solved state is the same function of the same input in any process, so
pooled and serial states are compared exactly. The research's cells (P4R 3.4, F2, steps 2 % and
5 %: force against friction +2.16 / +2.16, pointwise kiss force against the product gauge -4.38 /
-4.42, strip exit temperature against entry tension -3.69 / -3.69 K per 100 %) were computed on
the demo pass with the default numerics; on the coarse fixture they agree within the method's
linearity tolerance (15 %), and the fixture's own numbers are pinned to 1e-3 relative (the
largest difference measured between two coarse runs with the roll-stack, roll-gap and search
tolerances tightened tenfold is below 1e-6 of each value)."""
import copy
import json
import re
import time
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_roll_stack as brs
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from physicroll import setup_sensitivity as ss
from physicroll.band_plain import FORBIDDEN
from tests import before_a12
from tests.test_band_lengthwise import COARSE
from tests.test_band_roll_stack import QUICK

ROOT = Path(__file__).resolve().parents[1]
SCEN = before_a12.path('setup_check')
VERIFY = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh'
SETTINGS = ['entry_tension', 'reduction', 'coolant_temperature']
BAD_WORDS = re.compile(r'\b(n/a|None|null|nan|inf)\b|setup_check\.|_m\b|_pa\b|\[|\]|->|'
                       r'[A-Z]{3,}_[A-Z_]+')
# the fixture's own cells (coarse numerics), pinned (L13: 1e-3 relative)
PINNED = {'force_friction': (2.1586, 2.1626), 'kiss_gauge': (-4.3479, -4.3850),
          'temperature_tension_k': (-3.6881, -3.6882)}
RESEARCH = {'force_friction': 2.16, 'kiss_gauge': -4.38, 'temperature_tension_k': -3.69}
FRICTION = ss.Setting('friction_coefficient', 'rel', (0.02, 0.05), ('pass.friction_coefficient',),
                      '1', 'the friction coefficient', 'the friction coefficient', False)


def fixture(settings=SETTINGS, workers=2):
    c = bd.load_case(SCEN)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'].startswith('F2')]
    for k in sc.SUB_PASS_KEYS:
        c['pass'][k] = c['schedule'][0][k]
    c['setup_check'].update(route_labels=None, per_pass='all',
                            sensitivity={'settings': settings, 'workers': workers})
    return c


class _Spy:
    def __init__(self):
        self.calls, self.assemble = [], None


def _run():
    spy = _Spy()
    orig_run, orig_asm = ss.run_states, ss.assemble

    def run_states(jobs, workers, runner=None):
        out = orig_run(jobs, workers, runner)
        spy.calls.append((len(jobs), workers))
        return out

    def assemble(mctx, passes, states, **kw):
        # package 8: the run assembles twice (the case's own friction end first); the spy
        # keeps the last, complete one
        spy.assemble = (mctx, copy.deepcopy(passes), dict(states))
        spy.rows_before = json.dumps(mctx.rows_by_label, sort_keys=True)
        return orig_asm(mctx, passes, states, **kw)
    with mock.patch.object(ss, 'run_states', run_states), \
            mock.patch.object(ss, 'assemble', assemble):
        t = time.time()
        r = json.loads(bd.result_json(bd.diagnose(fixture(), path='setup', lean=True)))
        spy.seconds = time.time() - t
    return r, spy


def _friction_states(mctx, ent, workers):
    jobs = [{'sub': ss.perturb(ent['sub'], FRICTION, sign * ss.step_si(FRICTION, x0, st))}
            for x0 in [ss.base_value(FRICTION, ent['sub'])] for st in FRICTION.steps
            for sign in (+1, -1)]
    return jobs, ss.run_states(jobs, workers)


class SensitivityRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r, cls.spy = _run()
        cls.sv = cls.r['setup_check']['sensitivity']
        cls.mctx, cls.passes, cls.states = cls.spy.assemble
        cls.ent = next(e for e in cls.passes if e['status'] == 'COMPUTED')
        cls.fjobs, cls.fstates = _friction_states(cls.mctx, cls.ent, 2)
        cls.serial = ss.run_states(cls.fjobs[:1], 1)

    def cell(self, setting, cid, quantity='margin', estimate=None):
        return next(c for c in self.sv['cells'] if c['setting'] == setting
                    and c['class_id'] == cid and c['quantity'] == quantity
                    and c['estimate'] == estimate)

    # ---------------------------------------------------------------- the run
    def test_block_and_state_count(self):
        """Opt-in block computed; the number of states is bounded for the run (not the wall
        time alone): base, accuracy, four per setting, at most one check per setting and
        direction."""
        sv = self.sv
        self.assertEqual(sv['status'], ss.STATUS)
        self.assertEqual([p['status'] for p in sv['passes']], ['COMPUTED'])
        n = len(SETTINGS)
        self.assertLessEqual(sv['state_count'], 2 + 4 * n + 2 * n)
        self.assertGreaterEqual(sv['state_count'], 2 + 4 * n)
        self.assertEqual(sv['failed_states'], [])
        json.dumps(sv, allow_nan=False)

    def test_default_run_size(self):
        """The default (last checked pass, every setting) of a final pass: 2 + 48 states and at
        most 24 window checks."""
        n = len(ss.SETTINGS)
        self.assertEqual(n, 12)
        self.assertLessEqual(2 + 4 * n + 2 * n, 74)

    def test_not_supplied_without_input(self):
        c = fixture()
        c['setup_check']['sensitivity'] = None
        eff = bd.validate_case(c)
        self.assertIsNone(eff['setup_check']['sensitivity'])

    def test_validation_messages(self):
        for bad, word in (({'steps': [0.1]}, 'unknown keys'), ({'passes': 'every'}, 'passes'),
                          ({'settings': ['tilt']}, 'settings'), ({'workers': 0}, 'workers'),
                          ({'passes': ['no such pass']}, 'route')):
            c = fixture()
            c['setup_check']['sensitivity'] = bad
            with self.assertRaisesRegex(ValueError, 'setup_check.sensitivity.*' + word):
                bd.validate_case(c)

    # ---------------------------------------------------------------- the research's cells
    def test_three_cells_reproduce_the_research(self):
        """P4R 3.4, F2: strip exit temperature against entry tension (K per 100 %), the pointwise
        kiss force against the product gauge and the roll force against friction (elasticities
        formed here from the slope, the step and the base value)."""
        t = self.cell('entry_tension', 'fire', 'value')
        x0 = next(s for s in self.ent['settings'] if s['name'] == 'entry_tension')['value']
        temp = [d * x0 for d in t['d_per_unit']]
        k = self.cell('reduction', 'roll_kiss', 'kiss_force', 'pointwise level of the roll model')
        h0 = next(s for s in self.ent['settings'] if s['name'] == 'reduction')['value']
        kiss = [d * h0 / k['base_value'] for d in k['d_per_unit']]
        f0 = self._force(self.states[f'{self.ent["label"]}|base']['state'])
        fs = [self._force(s['state']) for s in self.fstates]
        mu0 = ss.base_value(FRICTION, self.ent['sub'])
        force = [((fs[2 * i] - fs[2 * i + 1]) / (2 * st * mu0)) * mu0 / f0
                 for i, st in enumerate(FRICTION.steps)]
        for name, got in (('force_friction', force), ('kiss_gauge', kiss),
                          ('temperature_tension_k', temp)):
            for g, pin in zip(got, PINNED[name]):
                self.assertAlmostEqual(g / pin, 1.0, delta=1e-3, msg=name)
            self.assertLessEqual(abs(got[0] - RESEARCH[name]),
                                 ss.LINEARITY_TOLERANCE * abs(RESEARCH[name]), name)
        self.assertEqual(t['status'], 'LINEAR')
        self.assertEqual(k['status'], 'LINEAR')

    def _force(self, state):
        rows, _ = sc.rows_from_states(self.mctx, [(self.ent['p'], self.ent['sub'], state,
                                                   ss._src(self.ent['p'], self.ent['sub']))])
        return rows[self.ent['label']]['mill_force']['value']

    def test_pool_equals_serial(self):
        """A pooled state (spawn, two workers) and the same state in this process are equal."""
        self.assertEqual(json.dumps(self.fstates[0], sort_keys=True),
                         json.dumps(self.serial[0], sort_keys=True))
        self.assertEqual(self.spy.calls[0][1], 2)

    # ---------------------------------------------------------------- the two zero words
    def test_declared_no_link_gives_exactly_equal_states(self):
        """Coolant temperature against the roll force: no link in the model, and the four
        re-solved states give exactly the base force (same arithmetic)."""
        self.assertFalse(rr.linked('coolant_temperature', 'mill_force'))
        c = self.cell('coolant_temperature', 'mill_force')
        self.assertEqual(c['status'], 'NO_LINK_IN_MODEL')
        self.assertTrue(c['exact_zero'])
        self.assertEqual(c['words'], ss.WORDS['NO_LINK_IN_MODEL'])
        base = self._force(self.states[f'{self.ent["label"]}|base']['state'])
        for k in (0, 1):
            for sign in (1, -1):
                st = self.states[f'{self.ent["label"]}|coolant_temperature|{k}|{sign}']
                self.assertEqual(self._force(st['state']), base)

    def test_every_declared_zero_is_confirmed(self):
        """No declared zero of the fixture's settings changed; every NO_LINK cell is exact."""
        self.assertNotIn(ss.LINK_FLAG, self.sv['flags'])
        for c in self.sv['cells']:
            if c['link'] == 'no_link_declared' and c['status'] not in ('FAILED',
                                                                         'NOT_ASSESSABLE'):
                self.assertEqual(c['status'], 'NO_LINK_IN_MODEL', c)

    def test_accuracy_measured_and_used(self):
        """L13 / L17: the accuracy per class is in the result and is the threshold of every
        cell; a cell at or below it prints the words, not a number."""
        acc = self.sv['accuracy'][self.ent['label']]
        self.assertTrue(all(a['status'] == 'MEASURED' for a in acc.values()))
        self.assertIn('what the model resolves', ' '.join(self.sv['basis']).lower())
        seen = 0
        for c in self.sv['cells']:
            if c['status'] == 'NO_EFFECT_AT_THIS_POINT':
                seen += 1
                self.assertEqual(c['words'], sc.NO_EFFECT)
                self.assertIsNone(c['d_per_unit'])
                self.assertFalse(re.search(r'\d', c['words']))
            if c['status'] in ('LINEAR', 'NONLINEAR'):
                self.assertGreater(max(abs(x) for x in c['change_per_step']), c['accuracy'])
        self.assertGreater(seen, 0)

    def test_no_division_by_a_base_value(self):
        """A temperature margin or value is a slope in kelvin per unit of the setting; no cell
        carries an elasticity."""
        for c in self.sv['cells']:
            self.assertNotIn('elasticity', c)
        t = self.cell('entry_tension', 'fire', 'value')
        self.assertEqual(t['unit'], 'K difference')

    # ---------------------------------------------------------------- moves and windows
    def test_moves_name_the_top_settings(self):
        mv = self.sv['moves']
        self.assertTrue(mv)
        for m in mv:
            self.assertLessEqual(len(m['moved_most_by']), ss.TOP_SETTINGS)
            ch = [abs(t['change_per_step']) for t in m['moved_most_by']]
            self.assertEqual(ch, sorted(ch, reverse=True))
            self.assertIsInstance(m['not_linked_in_the_model'], list)

    def test_pass_statement_and_setting_lines(self):
        """The margins already outside and the rows not counted are stated once per pass; one
        line per setting; no window sentence repeats them."""
        ps = self.sv['pass_statements']
        self.assertEqual(len(ps), 1)
        rows = self.mctx.rows_by_label[self.ent['label']]
        na = {c for c, r in rows.items() if r['status'] == 'NOT_ASSESSABLE'}
        self.assertEqual({x['class_id'] for x in ps[0]['not_counted']}, na)
        for x in ps[0]['not_counted']:
            self.assertIn(x['reason'], ps[0]['sentence'])
        for o in ps[0]['already_outside']:
            for b in o['brought_back_by']:
                self.assertIn('not checked by a re-solved state', ps[0]['sentence'])
        self.assertEqual(len(self.sv['setting_windows']), len(SETTINGS))
        for w in self.sv['windows']:
            self.assertNotIn('already outside', w['sentence'])

    def test_moves_label_computed_limits(self):
        """A6 rule (b): margins against entered or published limits first; those against a
        limit the tool computes itself after them, saying so."""
        groups = [m['group'] for m in self.sv['moves']]
        self.assertEqual(groups, sorted(groups, key=lambda g: g != 'entered_or_published'))
        for m in self.sv['moves']:
            if m['limit_origin'] == 'computed':
                self.assertIn('limit the tool computes itself', m['sentence'])

    def test_windows_two_directions_per_setting(self):
        ws = self.sv['windows']
        self.assertEqual(len(ws), 2 * len(SETTINGS))
        for w in ws:
            self.assertIn(w['status'], ss.WINDOW_STATUSES)
            self.assertEqual(w['held'], 'one setting at a time, the others held')
            if w['ending']:
                self.assertIn(self.mctx.rows_by_label[w['label']][w['ending']['class_id']]
                              ['limit_origin'], sc.HEADLINE_ORIGINS)

    def test_window_check_is_called_once(self):
        """One re-solved check per setting and direction (the second round of states)."""
        built = {'passes': copy.deepcopy(self.passes), 'cells': None}
        b = ss.assemble(self.mctx, built['passes'], self.states)
        jobs = ss.window_jobs(self.mctx, b)
        self.assertLessEqual(len(jobs), 2 * len(SETTINGS))
        self.assertEqual(len({k for k, _ in jobs}), len(jobs))

    def test_failed_state_gives_failed_cells_and_the_rest(self):
        """L6: a perturbed state that raised makes its setting's cells FAILED; every other cell
        is unchanged and the run does not stop."""
        states = dict(self.states)
        key = f'{self.ent["label"]}|entry_tension|1|-1'
        states[key] = {'status': 'FAILED', 'reason': 'sensitivity state: ValueError: test'}
        b0 = ss.assemble(self.mctx, copy.deepcopy(self.passes), dict(self.states))
        b1 = ss.assemble(self.mctx, copy.deepcopy(self.passes), states)
        self.assertIn(ss.STATE_FAILED_FLAG, b1['flags'])
        for c0, c1 in zip(b0['cells'], b1['cells']):
            if c0['setting'] == 'entry_tension' and c0['status'] not in ('NOT_ASSESSABLE',):
                self.assertEqual(c1['status'], 'FAILED')
                self.assertIn('ValueError: test', c1['reason'])
                self.assertFalse(re.search(r'\d', c1['words']))
            elif c0['setting'] != 'entry_tension':
                self.assertEqual(c0, c1)

    def test_sentences_plain(self):
        """L2 / R13: no engine token, null word or bracket in any sentence of the block."""
        for t in ss.all_sentences(self.sv):
            self.assertFalse(BAD_WORDS.search(t), t)
            for w in FORBIDDEN:
                self.assertNotIn(w, t.lower(), t)

    def test_table_unchanged_by_part_b(self):
        """Part B reads the table and changes none of its rows (additive): the rows before the
        run equal the rows after it and the rows of the result."""
        after = json.dumps(self.mctx.rows_by_label, sort_keys=True)
        self.assertEqual(self.spy.rows_before, after)
        rows = {p['label']: {r['class_id']: r for r in p['rows']}
                for p in self.r['setup_check']['passes']}
        self.assertEqual(json.loads(after), rows)

    def test_base_state_agrees_with_the_table(self):
        """L9: the pass re-solved on its own gives the table's margins (within the accuracy)."""
        for a in self.sv['base_agreement']:
            self.assertEqual(a['status'], 'AGREES', a)


class Pure(unittest.TestCase):
    """The window arithmetic and the words on stated cells (no engine)."""

    def cell(self, cid, m, slope, origin='entered', status='LINEAR', est=None, frac=None):
        return {'class_id': cid, 'plain_name': cid.replace('_', ' ').capitalize(),
                'estimate': est, 'pass_label': 'P', 'pass_name': 'P', 'status': status,
                'base_value': m, 'base_fraction': frac, 'd_per_unit': [slope, slope],
                'limit_origin': origin, 'quantity': 'margin', 'setting': 's'}

    def setting(self, kind='rel'):
        return {'name': 'exit_speed', 'value': 10.0, 'range': [5.0, 15.0], 'kind': kind,
                'range_from': 'a search range of 50 % either way', 'unit': 'm/s',
                'friction': ss.FRICTION_HELD, 'words': 'the exit speed', 'steps': [0.02, 0.05],
                'steps_si': [0.2, 0.5]}

    def ent(self):
        return {'label': 'P', 'p': {'src': {'entry_thickness_m': 3e-5, 'exit_thickness_m': 1.8e-5}},
                'next': None}

    def test_linear_estimate_is_analytic(self):
        """dx = margin / |slope| over the margins that fall that way; the smallest names the
        row."""
        cells = [self.cell('mill_force', 100.0, -50.0), self.cell('mill_power', 30.0, -20.0),
                 self.cell('mill_speed', 5.0, +10.0)]
        best, out = ss._linear_end(cells, +1)
        self.assertEqual(best[0], 1.5)
        self.assertEqual(best[1]['class_id'], 'mill_power')
        best, _ = ss._linear_end(cells, -1)
        self.assertEqual(best[0], 0.5)
        self.assertEqual(out, [])

    def test_already_outside_and_back_within(self):
        cells = [self.cell('thickness', -2.0, +4.0), self.cell('mill_force', 10.0, -1.0)]
        best, out = ss._linear_end(cells, +1)
        self.assertEqual(out[0]['back_within_at'], 0.5)
        self.assertEqual(best[0], 10.0)
        _, out = ss._linear_end(cells, -1)
        self.assertIsNone(out[0]['back_within_at'])

    def test_computed_limits_listed_beside(self):
        s = self.setting()
        head = [self.cell('mill_force', 2.0, -1.0)]
        beside = [self.cell('roll_kiss', 1.0, -1.0, origin='computed')]
        w = ss._window(None, self.ent(), s, head, beside, +1)
        self.assertEqual(w['ending']['class_id'], 'mill_force')
        self.assertEqual(w['linear_change'], 2.0)
        self.assertEqual(w['beside']['class_id'], 'roll_kiss')
        self.assertEqual(w['_x'], 12.0)

    def _check(self, w, margins, head):
        rows = {c['class_id']: {'status': 'WITHIN_LIMIT', 'estimates': None,
                                'margin': margins[c['class_id']][0],
                                'margin_fraction': margins[c['class_id']][1]}
                for c in head}
        return ss._read_check(w, {'rows': {'P': rows}}, '', head)

    def test_check_statuses(self):
        s = self.setting()
        head = [self.cell('mill_force', 2.0, -1.0), self.cell('mill_power', 8.0, -1.0)]
        w = ss._window(None, self.ent(), s, head, [], +1)
        ok = self._check(w, {'mill_force': (0.01, 0.01), 'mill_power': (6.0, 0.6)}, head)
        self.assertEqual(ok['status'], 'CONFIRMED')
        past = self._check(w, {'mill_force': (-1.0, -0.1), 'mill_power': (6.0, 0.6)}, head)
        self.assertEqual(past['status'], 'LINEAR_ESTIMATE_ONLY')
        self.assertAlmostEqual(past['between'][0], 2.0 * 2.0 / 3.0)
        short = self._check(w, {'mill_force': (1.0, 0.1), 'mill_power': (6.0, 0.6)}, head)
        self.assertEqual(short['status'], 'LINEAR_ESTIMATE_ONLY')
        self.assertEqual(short['between'], [2.0, 4.0])
        w2 = ss._window(None, self.ent(), s, [self.cell('mill_force', 50.0, -1.0)], [], +1)
        self.assertEqual(w2['_mode'], 'range')
        rng = self._check(w2, {'mill_force': (45.0, 0.5)}, [self.cell('mill_force', 50.0, -1.0)])
        self.assertEqual(rng['status'], 'NO_MARGIN_USED_UP_IN_RANGE')

    def test_every_window_status_has_a_sentence(self):
        """L2: each window status rendered in one direction and per setting; no null word, no
        engine token; the margins already outside are not repeated in a window sentence."""
        s = self.setting()
        head = [self.cell('mill_force', 2.0, -1.0, est='with the gap open'),
                self.cell('thickness', -1.0, +1.0)]
        for st in ('CONFIRMED', 'LINEAR_ESTIMATE_ONLY', 'NO_MARGIN_USED_UP_IN_RANGE',
                   'CHECK_STATE_LOST_A_ROW', 'NO_LINK_IN_MODEL', 'NOT_ESTABLISHED'):
            ws = []
            for d in (+1, -1):
                w = ss._window(None, self.ent(), s, head, [], d)
                w['window_status'] = st
                w['check'] = {'between': [1.0, 2.0], 'first_at_check': None, 'value': 11.0,
                              'at': 'range_end',
                              'lost': [{'class_id': 'mill_power', 'plain_name': 'Mill power',
                                        'estimate': None, 'label': 'P', 'pass_name': 'P',
                                        'status_in_state': 'NOT_ASSESSABLE',
                                        'reason': 'the row could not be formed in that state'}]}
                if st != 'CONFIRMED':
                    w['linear_change'] = None
                elif w['ending'] is None:
                    w['window_status'] = 'NO_MARGIN_USED_UP_IN_RANGE'
                ws.append(w)
                t = ss.window_sentence(w, s)
                self.assertFalse(BAD_WORDS.search(t), t)
                self.assertIn('the others held', t)
                self.assertNotIn('already outside', t)
            t = ss.setting_sentence(ws[0], ws[1], s)
            self.assertFalse(BAD_WORDS.search(t), t)
            if st in ss.MERGED:
                self.assertEqual(t.lower().count(s['words']), 1, t)

    def test_check_state_lost_a_row(self):
        """A head row with a margin at the operating point and none in the check state ends the
        claim: its own status, the row named with its status and reason, never "no margin
        used up" (planted check table)."""
        s = self.setting()
        head = [self.cell('mill_force', 50.0, -1.0),
                self.cell('bending_range', 40.0, -0.5, est='kernel level of the roll model'),
                self.cell('mill_power', 30.0, 0.0, status='NO_EFFECT_AT_THIS_POINT')]
        w = ss._window(None, self.ent(), s, head, [], +1)
        self.assertEqual(w['_mode'], 'range')
        rows = {'mill_force': {'status': 'WITHIN_LIMIT', 'estimates': None, 'margin': 45.0,
                               'margin_fraction': 0.5},
                'bending_range': {'status': 'WITHIN_LIMIT', 'estimates': None, 'margin': 30.0,
                                  'margin_fraction': 0.3,
                                  'single_estimate': 'pointwise level of the roll model',
                                  'estimates_without_value': [{
                                      'name': 'kernel level of the roll model',
                                      'status': 'BEYOND_MAXIMUM_BENDING',
                                      'words': 'the bending needed for a flat strip lies above '
                                               '400 kN per chock'}]},
                'mill_power': {'status': 'NOT_ASSESSABLE', 'estimates': None, 'margin': None,
                               'sentence': 'Mill power on P: not assessable: the power check '
                                           'needs 1.5 kW. The limit is'}}
        ck = ss._read_check(w, {'rows': {'P': rows}}, '', head)
        self.assertEqual(ck['status'], 'CHECK_STATE_LOST_A_ROW')
        self.assertEqual({x['class_id'] for x in ck['lost']}, {'bending_range', 'mill_power'})
        lost = {x['class_id']: x for x in ck['lost']}
        self.assertEqual(lost['bending_range']['status_in_state'], 'ESTIMATE_WITHOUT_VALUE')
        self.assertIn('above 400 kN', lost['bending_range']['reason'])
        self.assertEqual(lost['mill_power']['reason'], 'the power check needs 1.5 kW')
        w.update(check=ck, window_status=ck['status'])
        t = ss.window_sentence(w, s)
        self.assertIn('not established beyond the steps', t)
        self.assertNotIn('without using up', t)

    def _bend_row(self, statuses, mill=True):
        """The bending row of a stated roll stack (one bending-for-flat search per level)."""
        rng = [-250e3, 400e3] if mill else list(brs.BENDING_SEARCH_RANGE_N_PER_CHOCK)
        lv = {}
        for k, st in zip(('pointwise', 'kernel'), statuses):
            b = {'status': st, 'range_n_per_chock': rng,
                 'range_source': 'mill_limits' if mill else 'default_search_range'}
            if st == 'FOUND':
                b['bending_n_per_chock'] = 300e3
            lv[k] = {'status': 'COMPUTED', 'bending_for_flat_low_order': b}
        state = {'width': {'roll_stack': {'status': 'COMPUTED', 'levels': lv}}}
        case = {'mill_limits': {'bending_force_range_n_per_chock': rng} if mill else None}
        reg = rr.register_class('bending_range')
        reg = {'id': 'bending_range', 'name': reg.name, 'plain_name': reg.plain_name,
               'group': reg.group, 'treatment': 'EXIST_CASE', 'limit_from': 'mill_limits',
               'limits': [], 'arises_in': ['rolling'], 'engine_paths': []}
        row = sc._blank(reg, 'this_pass', 'P')
        row['pass_name'] = 'P'
        sc._fill_bending(sc._Ctx(case, state, []), row, None)
        return sc._finish(row)

    def test_bending_beyond_the_entered_range_is_outside(self):
        """A bending need beyond the data sheet's range is outside the limit by an amount not
        known (no margin number); beyond the roll model's own search range (no data sheet) it
        stays without a value. The headline rule names such a row after the rows outside by a
        known amount and before every row within (it cannot be ranked by size)."""
        both = self._bend_row(('BEYOND_MAXIMUM_BENDING', 'BEYOND_MAXIMUM_BENDING'))
        self.assertEqual(both['status'], 'OUTSIDE_FOR_EVERY_ESTIMATE')
        self.assertIsNone(both['margin'])
        self.assertIn('by an amount not known', both['sentence'])
        self.assertNotIn('estimates_without_value', both)
        one = self._bend_row(('FOUND', 'BEYOND_MINIMUM_BENDING'))
        self.assertEqual(one['status'], 'DEPENDS_ON_THE_ESTIMATE')
        self.assertEqual(one['margin'], 100e3)
        self.assertFalse(BAD_WORDS.search(one['sentence']), one['sentence'])
        free = self._bend_row(('BEYOND_MAXIMUM_BENDING', 'FOUND'), mill=False)
        self.assertEqual(free['status'], 'LIMIT_NOT_ENTERED')
        self.assertEqual(len(free['estimates_without_value']), 1)
        known = dict(both, class_id='mill_force', status='OUTSIDE_LIMIT', margin=-1.0,
                     margin_fraction=-0.5, margin_outside_amount_not_known=False)
        within = dict(both, class_id='mill_power', status='WITHIN_LIMIT', margin=1.0,
                      margin_fraction=0.01, margin_outside_amount_not_known=False)
        order = sc._order([within, both, known], sc.HEADLINE_ORIGINS)
        self.assertEqual([r['class_id'] for r in order],
                         ['mill_force', 'bending_range', 'mill_power'])

    def _beyond_check(self, mode_cells, rows, direction=+1):
        s = self.setting()
        w = ss._window(None, self.ent(), s, mode_cells, [], direction)
        return w, ss._read_check(w, {'rows': {'P': rows}}, '', mode_cells)

    def test_check_state_outside_amount_not_known(self):
        """A check state where the row is outside by an amount not known is not a lost row:
        the margin is used up at or before that change (end mode), or between the larger step
        and the end of the range (range mode); no extra state."""
        pw, kn = 'pointwise level of the roll model', 'kernel level of the roll model'
        cells = [self.cell('bending_range', 10.0, -2.0, est=pw),
                 self.cell('bending_range', 8.0, -2.0, est=kn)]
        beyond = {'name': kn, 'search_status': 'BEYOND_MAXIMUM_BENDING',
                  'words': 'the bending needed lies above 400 kN per chock'}
        row = {'status': 'DEPENDS_ON_THE_ESTIMATE', 'margin': 0.1, 'margin_fraction': 0.001,
               'estimates': [{'name': pw, 'margin': 0.1, 'margin_fraction': 0.001},
                             {'name': kn, 'margin': None, 'margin_fraction': None,
                              'value_status': 'OUTSIDE_AMOUNT_NOT_KNOWN'}],
               'outside_amount_not_known': [beyond]}
        w, ck = self._beyond_check(cells, {'bending_range': row})
        self.assertEqual(w['_mode'], 'end')
        self.assertEqual(ck['status'], 'CONFIRMED')
        self.assertEqual(ck['lost'], [])
        w.update(check=ck, window_status=ck['status'])
        self.assertIn('past the limit already', ss.window_sentence(w, self.setting()))
        far = dict(row, margin=3.0, margin_fraction=0.3,
                   estimates=[dict(row['estimates'][0], margin=3.0, margin_fraction=0.3),
                              row['estimates'][1]])
        _, ck = self._beyond_check(cells, {'bending_range': far})
        self.assertEqual(ck['status'], 'USED_UP_AMOUNT_NOT_KNOWN')
        cells2 = [self.cell('bending_range', 50.0, -2.0, est=pw),
                  self.cell('bending_range', 50.0, -2.0, est=kn)]
        both = {'status': 'OUTSIDE_FOR_EVERY_ESTIMATE', 'margin': None,
                'margin_fraction': None,
                'estimates': [{'name': pw, 'margin': None}, {'name': kn, 'margin': None}],
                'outside_amount_not_known': [dict(beyond, name=pw), beyond]}
        w, ck = self._beyond_check(cells2, {'bending_range': both})
        self.assertEqual(w['_mode'], 'range')
        self.assertEqual(ck['status'], 'USED_UP_AMOUNT_NOT_KNOWN')
        self.assertEqual(ck['between'], [0.5, 5.0])
        w.update(check=ck, window_status=ck['status'])
        t = ss.window_sentence(w, self.setting())
        self.assertIn('somewhere between about', t)
        self.assertIn('bending range', t)
        self.assertFalse(BAD_WORDS.search(t), t)

    def test_no_link_setting_runs_no_state(self):
        """A setting whose head cells are only no link or not assessable gets NO_LINK_IN_MODEL
        and no state; a setting linked only below the resolution gets the range-end check and
        says so."""
        s = dict(self.setting(), name='roll_roughness', words='the work-roll roughness')
        head = [self.cell('mill_force', 2.0, 0.0, status='NO_LINK_IN_MODEL'),
                self.cell('edge_tension', None, 0.0, status='NOT_ASSESSABLE')]
        w = ss._window(None, self.ent(), s, head, [], +1)
        self.assertEqual(w['status'], 'NO_LINK_IN_MODEL')
        self.assertIsNone(w['_x'])
        w['window_status'] = w['status']
        t = ss.window_sentence(w, s)
        self.assertIn('no link', t)
        self.assertIn('says nothing about the mill', t)
        self.assertIn('acts only through friction', t)
        head2 = head + [self.cell('thickness', 2.0, 0.0, status='NO_EFFECT_AT_THIS_POINT')]
        w = ss._window(None, self.ent(), s, head2, [], +1)
        self.assertTrue(w['only_no_effect'])
        self.assertEqual(w['_mode'], 'range')
        w.update(window_status='NO_MARGIN_USED_UP_IN_RANGE')
        self.assertIn('below what the model resolves', ss.window_sentence(w, s))

    def test_check_margin_above_the_limit(self):
        """A6: no margin above 100 % of a limit is given as a fraction (the margin stays)."""
        m = ss._check_margin(self.cell('bending_range', 1.0, -1.0), 474e3, 1.186)
        self.assertIsNone(m['margin_fraction'])
        self.assertEqual(m['margin'], 474e3)

    def test_temperature_search_range(self):
        """+-20 K and never below 0 degC."""
        st = ss._BY_NAME['coolant_temperature']
        lo, hi, where = ss.search_range(st, 283.15, {}, type('M', (), {'case': {}})(), None, None)
        self.assertEqual((lo, hi), (273.15, 303.15))
        self.assertIn('not below 0', where)
        lo, hi, _ = ss.search_range(st, 318.15, {}, type('M', (), {'case': {}})(), None, None)
        self.assertEqual((lo, hi), (298.15, 338.15))

    def test_every_cell_status_has_words(self):
        s = self.setting()
        for st in ss.CELL_STATUSES:
            c = {'status': st, 'friction': None, 'change_per_step': [0.5, 0.6],
                 'd_per_unit': [2.5, 2.0], 'unit': 'N', 'quantity': 'margin',
                 'base_value': 10.0, 'base_fraction': 0.5, 'changed': ['the roll-gap model '
                                                                      'changes'],
                 'reason': 'the row has no margin here'}
            t = ss.cell_words(c, s)
            self.assertTrue(t)
            self.assertFalse(BAD_WORDS.search(t), t)
            if st in ('NO_LINK_IN_MODEL', 'NO_EFFECT_AT_THIS_POINT'):
                self.assertFalse(re.search(r'\d', t))

    def test_links_table(self):
        """Every setting has a row in the register's table of links; the P4R zeros hold."""
        self.assertEqual(set(rr.LINKS), set(ss.SETTING_NAMES))
        for s in ('bending', 'work_roll_camber'):
            for cid in ('mill_force', 'fire', 'skidding'):
                self.assertFalse(rr.linked(s, cid))
        for s in ('exit_speed', 'oil_inlet_temperature', 'roll_roughness'):
            self.assertFalse(rr.linked(s, 'mill_force'))
            self.assertTrue(rr.linked(s, 'mill_force',
                                      {'tribology': {'use_computed_friction': True}}))
        self.assertEqual([c for c in rr.LINK_CLASS_IDS if rr.linked('coil_start_temperature', c)],
                         ['fire', 'softening_in_coil'])
        # with the computed heat share (SPEC29 A12 fix 3) the roll and oil temperatures and the
        # speed reach the strip temperature, never the roll gap
        case = {'tribology': {'use_computed_heat_partition': True}}
        for s in rr.HEAT_SHARE_SETTINGS:
            self.assertTrue(rr.linked(s, 'fire', case, end='friction_held'), s)
            self.assertFalse(rr.linked(s, 'mill_force', case, end='friction_held'), s)

    def test_settings_and_steps(self):
        self.assertEqual(len(ss.SETTINGS), 12)
        self.assertNotIn('tilt', ss.SETTING_NAMES)
        for s in ss.SETTINGS:
            self.assertLess(s.steps[0], s.steps[1])

    def test_zero_setting_not_available(self):
        """L1: a relative setting that is zero cannot be stepped in per cent."""
        sub = {'pass': {'entry_tension_pa': 0.0}}
        ok, why = ss.available(ss._BY_NAME['entry_tension'], sub)
        self.assertFalse(ok)
        self.assertIn('zero', why)
        ok, why = ss.available(ss._BY_NAME['bending'], {'width_model': {}})
        self.assertFalse(ok)

    def test_verify_helper_lists_this_module(self):
        self.assertRegex(VERIFY.read_text(encoding='utf-8'),
                         r'tests\.test_setup_check_sensitivity\b')


if __name__ == '__main__':
    unittest.main()
