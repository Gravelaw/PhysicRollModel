"""The tail estimate (SPEC25 package 7): the entry tension falling to zero at the tail, the
roll gap as if steady at each tension.

Engine fixture: the along-coil demo cut to F1 and F2 (``tests/test_along_coil.fixture``: coarse
width and roll-stack numerics, 64 bite cells, the mattress model's own floor of cells), every
checked pass computed on its own (``per_pass`` 'all'), the block for both passes, thread and tail
at 0.3 m/s (the foil model refuses the placeholder law there). One engine run with the roll crown
left out (its own modules run it); the tests that need more states solve them from the run's own
pass states (the context the block was formed from, captured).

Measured on this fixture (development machine, 4 cores, Python 3.13, 2026-11-26):

- the linear estimate of the gauge budget, e_se (fraction - 1), against the gauge re-solved with
  friction held at 0.98 of the entry tension: 0.32 to 0.36 % relative (F1 and F2, both gauge
  responses; the re-solved change is the smaller), 0.16 to 0.18 % at 0.99 and 0.08 to 0.09 % at
  0.995: the relative difference halves with the step (the absolute one falls by four), so it
  is the curvature of the response and the elasticity is its slope; tolerance 0.5 % relative at
  0.98 (``LINEAR_AT_098_REL``), and the ratio of the absolute differences at 0.98 and 0.99
  between 3.8 and 4.2;
- the trough threshold's share of its run value against the square root of the fraction: at
  most one floating-point spacing (0.5 on F2, 0.1 on F1; the share is a quotient of two
  formula values, not ``sqrt(fraction)``), so the identity is tested within four spacings
  (``SQRT_SPACINGS``); the run value equals the width section's threshold exactly (same
  function, same inputs);
- the gauge equation at every held-screw solution, recomputed from the stored numbers: at most
  1.2e-15 of the run force (the search accepts 1e-7).

Exact equality (``==``) where the two sides run the same arithmetic: the state at the full entry
tension with friction held against the run state and against the speed state at the same speed
(friction held: the bite has no speed in it)."""
import copy
import json
import math
import re
import time
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import coil_crown as cr
from physicroll import coil_states as cs
from physicroll import coil_tail as ct
from physicroll import reel_budget
from physicroll import setup_check as sc
from tests import run_time
from tests.run_time import Reference
from tests.test_along_coil import ART, F1, F2, fixture

ROOT = Path(__file__).resolve().parents[1]
# measured on the development machine (4 cores, Python 3.13): the run about 15.5 s with the tail
# (the tail about 4.5 s of it, two passes; record: R11 set three times that, 50 s). The guard is
# a ratio to a reference workload, not seconds: tests/run_time.py, GUARDS['tail run'].
LINEAR_AT_098_REL = 5e-3
SQRT_SPACINGS = 4
# section 0 item 7 of SPEC25 (prototype t01, mattress model, the case's own cells): at zero
# entry tension the force and the gauge at the run screw position with the gap open, and the
# gauge at 10 % of the tension, as printed (force to 0.1 %, gauge to 0.01 %)
T01 = {F2: {'force': 0.114, 'gauge0': 0.0371, 'gauge10': 0.0338},
       F1: {'force': 0.136, 'gauge0': 0.0532, 'gauge10': 0.0486}}
T01_ABS = {'force': 0.0005 + 0.001, 'gauge0': 0.00005 + 0.0002, 'gauge10': 0.00005 + 0.0002}
# the fixture's own values (64 cells) at no entry tension with friction held, pinned on
# 2026-11-26 on commit b037dbc plus this package (REL 1e-6)
PIN = {F1: {'force_change': 0.13573706561624066, 'gap_open': 0.05319782431590624,
            'rolls_touch': 0.038637518346096404},
       F2: {'force_change': 0.11403220998816055, 'gap_open': 0.03710512953155519,
            'rolls_touch': 0.025368640833469038}}
PIN_REL = 1e-6
SCREAM = re.compile(r'\b[A-Z]{2,}_[A-Z_]+\b')
VERDICT = re.compile(r'\b(OK|safe|will be rejected|will not be rejected)\b'
                     r'|\b(pass|strip) (passes|fails)\b')
R = {}
_TOLERANCE = reel_budget._tolerance


def narrow_tolerance(ctx, gauge):
    """The product's tolerance with a limit of 3 % (the ordinary class of GB/T 33143 is 5 %,
    SPEC29 A12), so that the mattress model's tail (3.7 % at most) leaves it on the way down."""
    tol = _TOLERANCE(ctx, gauge)
    return dict(tol, limit_fraction=0.03) if tol else tol


def setUpModule():
    seen = []
    orig = ct.add_to_block

    def capture(block, case, checked, ctx):
        seen.append((case, checked, ctx))
        t = time.perf_counter()
        out = orig(block, case, checked, ctx)
        R['tail_s'] = time.perf_counter() - t
        return out
    c = fixture()
    c['setup_check']['per_pass'] = 'all'
    # the speed states and the roll crown (SPEC25 packages 3 and 6) are left out of this run:
    # their own modules run them, and the tail does not read them (the identity test solves the
    # one speed state it compares with)
    with mock.patch.object(ct, 'add_to_block', capture), \
            mock.patch.object(cs, 'add_to_block', lambda block, *a: block), \
            mock.patch.object(cr, 'add_to_block', lambda block, *a: block), \
            mock.patch.object(reel_budget, '_tolerance', narrow_tolerance), \
            Reference('tail run') as ref:
        res = bd.diagnose(c, path='setup')
    R['run'] = ref.record()
    R['result'] = json.loads(bd.result_json(res))
    R['case'], R['checked'], R['ctx'] = seen[0]
    R['p'] = {p['label']: p for p in R['checked']}


def block():
    return R['result']['setup_check']['along_coil']


def tail(lab):
    return block()['passes'][lab]['tail']


def pstates(lab):
    ps = R.setdefault('ps', {})
    if lab not in ps:
        p = R['p'][lab]
        base, _ = sc._state_of(R['ctx'], p)
        ps[lab] = cs.PassStates(R['case'], p, base, sc._level_words(R['ctx'], p))
    return ps[lab]


def at(t, end, f):
    return next(x for x in t['states'][end] if x['entry_tension_fraction'] == f)


def texts_of(t):
    return ct.all_sentences({'passes': {'x': {'tail': t}}})


class EngineTailTests(unittest.TestCase):
    def test_run_and_shape(self):
        run_time.check(self, 'tail run', R['run'])
        for lab in (F1, F2):
            t = tail(lab)
            self.assertEqual(t['status'], 'COMPUTED')
            self.assertEqual(t['fractions'], [1.0, 0.5, 0.25, 0.1, 0.02, 0.0])
            self.assertEqual(t['ends'], ['friction_held', 'placeholder_law'])
            self.assertEqual(t['tail_speed_m_s'], 0.3)
            self.assertEqual(t['speed_from'], 'tail_speed')
            self.assertEqual(t['tail_exit_length_m'], 15.0)
            self.assertEqual(t['state_count'], 12)
            self.assertTrue(t['not_in_the_thickness_budget'])
        json.dumps(block(), allow_nan=False)

    def test_section_0_item_7(self):
        """The prototype's numbers on the fixture's own passes: with friction held (the
        prototype's fixed friction) the force at zero entry tension and the gauge at the run
        screw position with the gap open, at zero and at 10 % of the tension, within the
        prototype's printing and the cells (64 here)."""
        for lab in (F1, F2):
            t = tail(lab)
            z, ten = at(t, 'friction_held', 0.0), at(t, 'friction_held', 0.1)
            got = {'force': z['held_gauge']['force_change_fraction'],
                   'gauge0': z['held_screw']['gap_open']['change_fraction'],
                   'gauge10': ten['held_screw']['gap_open']['change_fraction']}
            for k, v in T01[lab].items():
                self.assertAlmostEqual(got[k], v, delta=T01_ABS[k], msg=(lab, k))

    def test_pinned_fixture_values(self):
        for lab, pins in PIN.items():
            z = at(tail(lab), 'friction_held', 0.0)
            got = {'force_change': z['held_gauge']['force_change_fraction'],
                   'gap_open': z['held_screw']['gap_open']['change_fraction'],
                   'rolls_touch': z['held_screw']['rolls_touch']['change_fraction']}
            for k, v in pins.items():
                self.assertAlmostEqual(got[k], v, delta=PIN_REL * abs(v), msg=(lab, k))

    def test_identity_at_full_tension(self):
        """L9: at the full entry tension with friction held the state is the run state and the
        speed state at the same speed (exact)."""
        for lab in (F1, F2):
            t = tail(lab)
            x = at(t, 'friction_held', 1.0)
            sp = pstates(lab).state('friction_held', t['tail_speed_m_s'])
            self.assertEqual(x['held_gauge']['force_n'], t['run_state']['force_n'])
            self.assertEqual(x['held_gauge']['force_n'], sp['held_gauge']['force_n'])
            self.assertEqual(x['friction_coefficient'], sp['friction_coefficient'])
            self.assertEqual(x['held_gauge']['force_change_fraction'], 0.0)
            for e in ct.ESTIMATES:
                self.assertEqual(x['held_screw'][e]['change_fraction'], 0.0)
                g = dict(sp['held_screw'][e])
                g.pop('roll_contact_share_of_a_screw_move')
                self.assertEqual(x['held_screw'][e], g)
            # the refused end refuses at the same speed in both parts, with the same reason
            y = at(t, 'placeholder_law', 1.0)
            sy = pstates(lab).state('placeholder_law', t['tail_speed_m_s'])
            self.assertEqual(y['status'], sy['status'])
            self.assertEqual(y['reason'], sy['reason'])

    def test_two_readings_and_the_gauge_equation(self):
        """A6 (b): the force beside a held-screw gauge is the force at that response's own
        solution and satisfies that response's gauge equation; the held-gauge force is at the
        run gauge."""
        for lab in (F2,):
            t = tail(lab)
            ps = pstates(lab)
            M, h0, f0 = t['mill_modulus_n_m'], t['run_state']['exit_thickness_m'], \
                t['run_state']['force_n']
            for x in t['states']['friction_held']:
                src = dict(ps.src, exit_speed_m_s=t['tail_speed_m_s'],
                           entry_tension_pa=x['entry_tension_pa'])
                self.assertEqual(x['held_gauge']['force_n'], ps.force(src))
                for e in ct.ESTIMATES:
                    g = x['held_screw'][e]
                    K = g['kiss_stiffness_n_m']
                    res = (M + K) * (g['exit_thickness_m'] - h0) - (g['force_n'] - f0)
                    self.assertLessEqual(abs(res), cs.RESIDUAL_FRACTION * f0)
                    self.assertEqual(g['force_n'], ps.force(src, exit_thickness_m=g[
                        'exit_thickness_m']))
                if x['entry_tension_fraction'] < 1:
                    # the gauge grows and the roll force at the held gauge rises as the tension
                    # falls; the touching rolls take part of it
                    self.assertGreater(x['held_gauge']['force_change_fraction'], 0)
                    self.assertGreater(x['held_screw']['gap_open']['change_fraction'],
                                       x['held_screw']['rolls_touch']['change_fraction'])
            gs = [x['held_screw']['gap_open']['change_fraction']
                  for x in t['states']['friction_held']]
            self.assertEqual(gs, sorted(gs))

    def test_linear_estimate_agrees_at_098(self):
        """L13: the gauge budget's linear estimate against the re-solved gauge at 0.98 of the
        entry tension (friction held); the difference halves with the step (the curvature)."""
        for lab in (F1, F2):
            t, ps = tail(lab), pstates(lab)
            el = t['linear']['entry_tension_elasticity']
            g = R['ctx'].gauge_by_label[lab]['elasticities']
            for e in ct.ESTIMATES:
                self.assertEqual(el[e], g[e]['entry_tension'])
            T = t['run_entry_tension_pa']
            d = {}
            for f in (0.98, 0.99):
                x = ct._state(ps, 'friction_held', t['tail_speed_m_s'], f, T)
                for e in ct.ESTIMATES:
                    lin = el[e] * (f - 1.0)
                    d[(f, e)] = x['held_screw'][e]['change_fraction'] - lin
                    if f == 0.98:
                        self.assertLessEqual(abs(d[(f, e)]), LINEAR_AT_098_REL * abs(lin),
                                             msg=(lab, e))
            for e in ct.ESTIMATES:
                self.assertTrue(3.8 <= d[(0.98, e)] / d[(0.99, e)] <= 4.2, (lab, e))
            # where the line stops holding: it overstates the large falls (saturation)
            lr = t['linear']['rows'][-1]['change_fraction']['gap_open']
            self.assertGreater(lr, at(t, 'friction_held', 0.0)['held_screw']['gap_open'][
                'change_fraction'])
            self.assertEqual(math.copysign(1.0, t['linear']['rows'][0]['change_fraction'][
                'gap_open']), 1.0)

    def test_trough_threshold_square_root(self):
        """L8: the share of the run value is the square root of the fraction (within four
        floating-point spacings: a quotient of two formula values); the run value is the width
        section's threshold exactly; zero tension has no threshold."""
        for lab in (F1, F2):
            tr = tail(lab)['trough_threshold']
            base, _ = sc._state_of(R['ctx'], R['p'][lab])
            self.assertEqual(tr['run_value_pa'], sc._get(
                base, 'width', 'troughs', 'entry_span', 'trough_critical_lateral_stress_pa'))
            for r in tr['rows']:
                f = r['entry_tension_fraction']
                if f == 0:
                    self.assertEqual(r['status'], 'TROUGH_MARGIN_GONE_NO_TENSION')
                    self.assertEqual(r['words'], ct.NO_TENSION_TROUGH)
                    continue
                self.assertLessEqual(abs(r['share_of_run_value'] - math.sqrt(f)),
                                     SQRT_SPACINGS * math.ulp(math.sqrt(f)))
            self.assertEqual(tr['expected'], {'status': 'LATERAL_STRESS_NOT_KNOWN'})

    def test_against_the_tolerance(self):
        """The final pass only; an interval of the grid per end and gauge response; the status
        carries its condition; not in the thickness budget."""
        c1 = tail(F1)['tolerance']
        self.assertEqual(c1['status'], 'NOT_COMPARED_NOT_THE_FINAL_PASS')
        self.assertIn('not compared', c1['status_words'])
        c = tail(F2)['tolerance']
        self.assertEqual(c['limit_fraction'], 0.03)
        cond = ('at the tail only, over 15 m of strip, at a held screw position, no gauge '
                'control credited')
        self.assertEqual(c['condition'], cond)
        self.assertTrue(c['status_words'].startswith(cond + ': '))
        self.assertEqual(c['by_end']['friction_held']['gap_open']['status'], 'LEAVES_BETWEEN')
        self.assertEqual(c['by_end']['friction_held']['gap_open']['interval_fractions'],
                         [0.1, 0.25])
        self.assertEqual(c['by_end']['friction_held']['rolls_touch']['status'],
                         'WITHIN_DOWN_TO_NO_TENSION')
        for r in ct.ESTIMATES:
            self.assertEqual(c['by_end']['placeholder_law'][r]['status'],
                             'NOT_FORMED_EVERY_STATE_REFUSED')
        self.assertEqual(c['status'], 'DEPENDS_ON_THE_ESTIMATE')
        # the thickness rows of the table are what they were: the tail feeds none
        rows = [r for p in R['result']['setup_check']['passes'] for r in p['rows']
                if r['class_id'] == 'thickness']
        self.assertTrue(rows)
        self.assertNotIn('tail', json.dumps(rows))
        self.assertIsNone(ct._compare({}, [], None, cond, True)['tolerance']
                          if 'tolerance' in ct._compare({}, [], None, cond, True) else None)
        self.assertEqual(ct._compare({}, [], None, cond, True)['status'],
                         'NOT_COMPARED_NO_TOLERANCE')


class RefusalTests(unittest.TestCase):
    def test_refused_model_at_every_fraction(self):
        """The placeholder law refuses the pass at the tail speed: every fraction reads refused
        with the reason; nothing is filled from friction held."""
        for lab in (F1, F2):
            for x in tail(lab)['states']['placeholder_law']:
                self.assertEqual(x['status'], 'BITE_REFUSED')
                self.assertIn('shear strength', x['reason'])
                self.assertNotIn('held_gauge', x)
                self.assertNotIn('held_screw', x)
            s = [t for t in tail(lab)['sentences'] if 'placeholder' in t][0]
            self.assertIn('at every tension of the tail the state is refused', s)

    def test_refused_at_a_small_fraction_only(self):
        """Decision 7: the model refuses at no entry tension only: that fraction alone reads
        refused, the interval names it, and nothing is taken from its neighbours."""
        orig = bd._BiteCache.state

        def state(self, q, model=None):
            if q.entry_tension_pa == 0:
                raise ValueError('Coulomb shear mu*p reaches the shear yield (test)')
            return orig(self, q, model)
        p = R['p'][F2]
        ent = copy.deepcopy(block()['passes'][F2])
        with mock.patch.object(bd._BiteCache, 'state', state), \
                mock.patch.object(reel_budget, '_tolerance', narrow_tolerance):
            t = ct.pass_tail(R['case'], p, R['ctx'], ent, True)
        xs = t['states']['friction_held']
        self.assertEqual([x['status'] for x in xs], ['COMPUTED'] * 5 + ['BITE_REFUSED'])
        self.assertIn('shear strength', xs[-1]['reason'])
        for a, b in zip(xs[:5], tail(F2)['states']['friction_held'][:5]):
            self.assertEqual(a, b)
        lv = t['tolerance']['by_end']['friction_held']['gap_open']
        self.assertEqual(lv['status'], 'LEAVES_BETWEEN')          # left before the refusal
        self.assertEqual(lv['interval_fractions'], [0.1, 0.25])
        lv = t['tolerance']['by_end']['friction_held']['rolls_touch']
        self.assertEqual(lv['status'], 'WITHIN_AT_EVERY_TENSION_COMPUTED')
        self.assertIn('not computed at no entry tension', lv['words'])
        self.assertEqual(t['tolerance']['status'], 'NOT_COMPARED_NO_STATE')
        s = [x for x in t['sentences'] if x.startswith('At 2 % of the entry tension')]
        self.assertEqual(len(s), 1)
        self.assertIn('Not computed at no entry tension', s[0])
        self._words(t)

    def _words(self, t):
        for s in texts_of(t):
            self.assertNotIn('None', s)
            self.assertNotIn('n/a', s)
            self.assertIsNone(SCREAM.search(s), s)
            self.assertIsNone(VERDICT.search(s), s)
            for w in bpl.FORBIDDEN:
                self.assertNotIn(w, s.lower())


class ArithmeticTests(unittest.TestCase):
    """The grid rules without the engine."""

    def test_leave_interval(self):
        f = ct.TAIL_FRACTIONS
        lim = 0.03
        v = list(zip(f, [0.0, 0.02, 0.029, 0.031, 0.04, 0.05]))
        self.assertEqual(ct.leave_interval(v, lim)['interval_fractions'], [0.1, 0.25])
        self.assertEqual(ct.leave_words(ct.leave_interval(v, lim)),
                         'leaves it between 10 % and 25 % of the entry tension')
        v = list(zip(f, [0.0, 0.02, None, 0.031, 0.04, 0.05]))
        lv = ct.leave_interval(v, lim)
        self.assertEqual((lv['interval_fractions'], lv['refused_inside_fractions']),
                         ([0.1, 0.5], [0.25]))
        self.assertIn('the state at 25 % of the entry tension between them is refused',
                      ct.leave_words(lv))
        v = list(zip(f, [0.04, 0.05, 0.06, 0.07, 0.08, 0.09]))
        self.assertEqual(ct.leave_interval(v, lim)['status'], 'OUTSIDE_AT_THE_RUN_TENSION')
        v = list(zip(f, [None, 0.05, 0.06, 0.07, 0.08, 0.09]))
        self.assertEqual(ct.leave_interval(v, lim)['status'],
                         'OUTSIDE_FROM_THE_HIGHEST_TENSION_COMPUTED')
        v = list(zip(f, [None] * 6))
        self.assertEqual(ct.leave_interval(v, lim)['status'], 'NOT_FORMED_EVERY_STATE_REFUSED')
        v = list(zip(f, [0.0, 0.001, 0.002, 0.003, 0.004, 0.03]))
        self.assertEqual(ct.leave_interval(v, lim)['status'], 'WITHIN_DOWN_TO_NO_TENSION')
        for st in ct.LEAVE_STATUSES:
            self.assertTrue(any(st == ct.leave_interval(list(zip(f, vals)), lim)['status']
                                for vals in ([0.0, 0.02, 0.029, 0.031, 0.04, 0.05],
                                             [0.04] * 6, [None, 0.05, 0.06, 0.07, 0.08, 0.09],
                                             [0.0] * 6, [0.0, None, 0.0, 0.0, 0.0, 0.0],
                                             [None] * 6)), st)

    def test_troughs_expected(self):
        rows = ct.trough_rows(30e-6, 3.0, 38e6, 70e9, 0.33)['rows']
        run = abs(rows[0]['trough_critical_lateral_stress_pa'])
        ex = ct.troughs_expected(rows, 0.4 * run)
        self.assertEqual(ex, {'status': 'TROUGHS_EXPECTED_BETWEEN',
                              'interval_fractions': [0.1, 0.25]})
        self.assertEqual(ct.troughs_expected(rows, run)['status'],
                         'TROUGHS_EXPECTED_AT_THE_RUN_TENSION')
        self.assertEqual(ct.troughs_expected(rows, 1.0),
                         {'status': 'TROUGHS_EXPECTED_AT_NO_TENSION_ONLY',
                          'interval_fractions': [0.0, 0.02]})
        self.assertEqual(ct.troughs_expected(rows, None)['status'], 'LATERAL_STRESS_NOT_KNOWN')
        self.assertEqual(ct.troughs_expected(rows, 0.0)['status'], 'NO_LATERAL_COMPRESSION')
        self.assertEqual(ct.trough_rows(30e-6, 1000.0, 38e6, 70e9, 0.33)['status'],
                         'NOT_ASSESSABLE')

    def test_lateral_stress_of_a_state(self):
        from physicroll import band_width as bw
        st = {'width': {'troughs': {'entry_span': {'lateral_compressive_stress_pa': 5e3,
                                                   'lateral_stress_basis': 'supplied'}}}}
        self.assertEqual(ct.lateral_of(st), (5e3, 'entered'))
        st['width']['troughs']['entry_span']['lateral_stress_basis'] = \
            bw.SPAN_LATERAL_BASIS_COMPUTED
        self.assertEqual(ct.lateral_of(st)[1], 'computed from the roller alignment you entered')
        self.assertEqual(ct.lateral_of({'width': {'troughs': {'entry_span': {
            'lateral_compressive_stress_pa': None}}}}), (None, None))
        self.assertEqual(ct.lateral_of(None), (None, None))

    def test_trough_sentences_with_a_lateral_stress(self):
        """An entered or computed lateral compression gives the interval of the grid in which
        troughs are expected, in words."""
        t = copy.deepcopy(tail(F2))
        run = abs(t['trough_threshold']['run_value_pa'])
        for lat, words in ((0.4 * run, 'once the tension falls between 10 % and 25 % of the '
                                       'entry tension'),
                           (2 * run, 'already at the run entry tension'),
                           (1.0, 'only below 2 % of the entry tension')):
            tr = t['trough_threshold']
            tr.update(lateral_compressive_stress_pa=lat, lateral_stress_from='entered',
                      expected=ct.troughs_expected(tr['rows'], lat))
            s = ct._trough_sentences(t)
            self.assertIn(words, s[1])
            self.assertIn('(entered)', s[1])
            self.assertEqual(s[-1], ct.REELS_POINTER)


class WordsTests(unittest.TestCase):
    def test_sentences(self):
        """L2, L19 and decision 3: the steady sentence once per pass; the tail is a tension sweep
        and the out-of-scope statement (tail pinching and fold-over not computed) holds; plain
        words."""
        ac = block()
        for lab in (F1, F2):
            t = tail(lab)
            self.assertEqual(sum(s.count(ct.STEADY_SENTENCE) for s in t['sentences']), 1)
            self.assertEqual(sum(s.count(ct.SWEEP_SENTENCE) for s in t['sentences']), 1)
            self.assertTrue(set(t['sentences']) <= set(ac['sentences']))
        self.assertIn('Not computed: tail pinching and fold-over. It is not buildable without '
                      'plant data: no pinching model for cold strip exists.', ac['out_of_scope'])
        self.assertIn('(tail pinching and fold-over) is not computed', ct.SWEEP_SENTENCE)
        RefusalTests._words(self, tail(F1))
        RefusalTests._words(self, tail(F2))
        s = tail(F2)['sentences']
        self.assertIn('If the entry tension falls to zero at the tail with friction held', s[1])
        self.assertIn('if the gauge is held at the run gauge, the roll force would be', s[1])
        # SPEC25 package 8 review: one wording of the held-gauge reading in both modules
        self.assertEqual(tail(F2)['held_gauge_words'], cs.HELD_GAUGE_WORDS)
        self.assertIn('if the screw stays at its run position, the strip of', s[1])
        self.assertIn('3.71 % thicker with the gap open', s[1])
        self.assertIn('between 10 % and 25 % of the entry tension', s[-1])
        self.assertIn('This is not added to the thickness budget', s[-1])

    def test_statuses_of_a_pass_without_a_tail(self):
        blk = {'passes': {'X': {'pass_name': 'X, 1 → 2 µm'}, F2: {'pass_name': 'F2'}}}
        ct.add_to_block(blk, R['case'], [R['p'][F2]], None)
        self.assertEqual(blk['passes']['X']['tail']['status'], 'NOT_A_CHECKED_PASS')
        self.assertEqual(blk['passes'][F2]['tail']['status'], 'NOT_COMPUTED_NO_STATE')
        self.assertIn('the set-up table did not finish', blk['passes'][F2]['tail']['sentence'])
        with mock.patch.object(cs, 'PassStates',
                               lambda *a: type('P', (), {'src': {'entry_tension_pa': 0.0}})()):
            t = ct.pass_tail(R['case'], R['p'][F2], R['ctx'], block()['passes'][F2], True)
        self.assertEqual(t['status'], 'NOT_COMPUTED_NO_ENTRY_TENSION')
        with mock.patch.object(ct, 'pass_tail', side_effect=ArithmeticError('broken')):
            blk2 = copy.deepcopy(block())
            ct.add_to_block(blk2, R['case'], R['checked'], R['ctx'])
        self.assertEqual(blk2['passes'][F2]['tail']['status'], 'FAILED')
        self.assertEqual(blk2['passes'][F2]['timeline'], block()['passes'][F2]['timeline'])
        for t in (blk['passes']['X']['tail'], blk['passes'][F2]['tail'], t):
            RefusalTests._words(self, t)

    def test_report_part(self):
        html = brep._tail_block(tail(F2))
        self.assertIn('Tail of F2', html)
        # SPEC25 package 8: the two readings in their own tables, the held-gauge reading in
        # the speed states' words
        self.assertIn('<p class="lab2 rd">If the gauge is held at the run gauge</p>', html)
        self.assertIn('<p class="lab2 rd">If the screw stays at its run position</p>', html)
        self.assertIn('Exit gauge with the gap open (roll force there)', html)
        for f in tail(F2)['fractions']:
            self.assertIn(ct.share_words(f), html)
        self.assertIn('no threshold (no tension)', html)
        self.assertIn('70.7 %', html)
        text = re.sub(r'<[^>]+>', ' ', html)
        self.assertIsNone(SCREAM.search(text))
        self.assertNotIn('None', text)
        self.assertEqual(brep._tail_block(None), '')
        ac = copy.deepcopy(block())
        for p in ac['passes'].values():
            p.pop('tail')
        ac['sentences'] = [t for t in ac['sentences'] if t not in ct.all_sentences(block())]
        self.assertNotIn('The tail:', brep._along_coil_block(ac))


class CommittedDemoTests(unittest.TestCase):
    def test_demo_tail_and_register(self):
        """The along-coil demo's F2 tail (pinned) and register row L-COIL-16, whose number is
        the demo's own (decision 9)."""
        r = json.loads((ART / 'along-coil-demo.result.json').read_text(encoding='utf-8'))
        t = r['setup_check']['along_coil']['passes'][F2]['tail']
        self.assertEqual(t['status'], 'COMPUTED')
        self.assertEqual(t['tolerance']['limit_fraction'], 0.05)
        z = at(t, 'friction_held', 0.0)
        self.assertEqual(sc.q(z['held_screw']['gap_open']['change_fraction'], 'fraction'),
                         '5.98 %')
        self.assertEqual(sc.q(z['held_gauge']['force_change_fraction'], 'fraction'), '21.4 %')
        self.assertEqual(t['tolerance']['by_end']['friction_held']['gap_open']
                         ['interval_fractions'], [0.1, 0.25])
        reg = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        row = next(x for x in reg.split('\n') if x.startswith('| L-COIL-16 |'))
        n = sc.q(ct.worst_gap_open_change(t), 'fraction')
        self.assertIn(f'grows by {n}', row)
        self.assertIn('| L-COIL-RUN-07 |', reg)
        html = (ART / 'along-coil-demo.report.html').read_text(encoding='utf-8')
        self.assertIn('The tail: the entry tension falling to zero</summary>', html)


if __name__ == '__main__':
    unittest.main()
