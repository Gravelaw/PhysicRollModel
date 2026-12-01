"""The full-length roll stack in the engine (SPEC23 package 7): ``width.roll_stack.levels.
<level>.full_length`` with a tilt, an entry wedge and an off-centre strip on the mill-data demo
pass (quick numerics, the committed artifact's thermal state and bite); validation (ranges,
a strip edge off the barrel refused by name); the half model whenever it applies (identity:
the half-model blocks do not move with a tilt, nothing new without one); every status of the
tilt search on a stub with its own sentence (L2, L3); the flags; the mill-limit tilt row; the
report form."""
import copy
import json
import re
import unittest

from physicroll import band_roll_stack as brs
from physicroll import band_width as bw
from physicroll import mill_limits as ml
from physicroll.band_diagnosis import validate_case
from physicroll.band_plain import FLAGS, FORBIDDEN
from physicroll.band_report import _roll_stack_block
from tests import run_time
from tests.run_time import Reference
from tests.json_close import first_difference
from tests.test_band_roll_stack import BAD_TOKENS, QUICK, _art, _inputs, _raw

TWO = {'numerics': dict(QUICK), 'include_entry_tension_feedback': False}


def _section(over, centre=None):
    case, w, sp, steady, wc, bite = _inputs(dict(TWO, **over))
    if centre is not None:
        w = dict(w, strip_centre_m=centre)
    return brs.section(case, w, sp, steady, wc, bite)


def _plain(test, text):
    test.assertIsNone(BAD_TOKENS.search(text), text)
    for word in FORBIDDEN:
        test.assertNotIn(word, text.lower())


class ValidationTests(unittest.TestCase):
    def bad(self, change, text, where='roll_stack'):
        raw = _raw()
        change(raw['width_model'][where] if where else raw['width_model'])
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_messages_name_the_key(self):
        p = 'width_model.roll_stack.'
        self.bad(lambda r: r.update(screw_position_difference_m=6e-4),
                 p + 'screw_position_difference_m must be <= 0.0005')
        self.bad(lambda r: r.update(screw_position_difference_m=True),
                 p + 'screw_position_difference_m must be a finite number')
        self.bad(lambda r: r.update(entry_wedge_m=-30e-6),
                 p + 'entry_wedge_m must be within +/- 0.2 x the entry gauge')
        # the strip (1.2 m) on a 1.5 m barrel: an edge leaves it beyond 0.15 m off centre
        self.bad(lambda w: w.update(strip_centre_m=0.75 + 0.16),
                 'width_model.strip_centre_m: a strip edge leaves the roll barrel', where=None)

    def test_absent_is_zero(self):
        v = validate_case(_raw())['width_model']['roll_stack']
        self.assertEqual((v['screw_position_difference_m'], v['entry_wedge_m']), (0.0, 0.0))
        raw = _raw()
        raw['width_model']['roll_stack'].update(screw_position_difference_m=None,
                                                entry_wedge_m=None)
        v = validate_case(raw)['width_model']['roll_stack']
        self.assertEqual((v['screw_position_difference_m'], v['entry_wedge_m']), (0.0, 0.0))


class TiltTests(unittest.TestCase):
    """A tilt of +10 um on the centred strip: the half model runs as without it, and every level
    gains a computed full_length block."""

    @classmethod
    def setUpClass(cls):
        with Reference('full-length roll stack section, tilted') as ref:
            cls.sec = _section({'screw_position_difference_m': 10e-6})
        cls.seconds = ref.record()
        cls.half = _section({})

    def test_full_length_at_both_levels(self):
        self.assertIn(brs.FLAG_FULL, self.sec['flags'])
        self.assertEqual(self.sec['full_length_inputs']['model_used'], 'full_length')
        self.assertEqual(self.sec['full_length_inputs']['side_stiffness_n_m'],
                         0.5 * validate_case(_raw())['stand']['housing_stiffness_n_m'])
        for name in brs.LEVELS:
            fl = self.sec['levels'][name]['full_length']
            self.assertEqual(fl['status'], 'COMPUTED')
            st, base = fl['state'], fl['base']
            self.assertIn(st['status'], ('CONVERGED', 'CONVERGED_WITH_DAMPED_STEPS'))
            # the tilt is a change of the screw positions from the base (frame, L7)
            self.assertAlmostEqual(st['screw_position_difference_absolute_m']
                                   - base['screw_position_difference_absolute_m'], 10e-6,
                                   delta=1e-12)
            self.assertAlmostEqual(base['screw_load_near_side_n'],
                                   base['screw_load_far_side_n'], delta=1e-3)
            self.assertAlmostEqual(base['centre_gauge_m'], 30e-6, delta=1e-15)
            # positive tilt opens the far end: less kiss and load there, far edge thicker
            self.assertLess(st['kiss_force_far_side_n'], st['kiss_force_near_side_n'])
            self.assertLess(st['screw_load_far_side_n'], st['screw_load_near_side_n'])
            self.assertGreater(st['exit_wedge_m'], 0.0)
            ti = fl['tilt_influence']
            self.assertIn(ti['status'], ('COMPUTED', 'KISS_SET_CHANGED_WITHIN_STEP'))
            self.assertLess(ti['per_um']['low_order_i_units'][1], 0.0)
            self.assertLess(ti['per_um']['kiss_force_far_side_n'], 0.0)
            self.assertIsNotNone(ti['per_um']['zone_i_units'])
            tf = fl['tilt_for_level_strip']
            self.assertEqual((tf['status'], tf['range_source']), ('FOUND',
                                                                 'default_search_range'))
            self.assertEqual(tf['range_m'], list(brs.TILT_SEARCH_RANGE_M))
            self.assertLessEqual(abs(tf['residual_order1_i_units']),
                                 brs.LOW_ORDER_TOLERANCE_I_UNITS)
            # a centred strip with a symmetric camber is level at the base screw positions
            # (the thermal camber is the computed one, nearly symmetric): within 0.05 um
            self.assertLess(abs(tf['screw_position_difference_m']), 5e-8)

    def test_pinned_values_quoted_in_the_guide(self):
        # guide 7.16, "Mill-data demo pass with an assumed tilt" (quick layout, two levels)
        pw = self.sec['levels']['pointwise']['full_length']
        kn = self.sec['levels']['kernel']['full_length']
        for got, want in ((pw['state']['kiss_force_near_side_n'] / 1e3, 35.897),
                          (pw['state']['kiss_force_far_side_n'] / 1e3, 27.272),
                          (pw['state']['screw_load_near_side_n'] / 1e3, 622.22),
                          (pw['state']['screw_load_far_side_n'] / 1e3, 610.45),
                          (pw['tilt_influence']['per_um']['low_order_i_units'][1], -1.836),
                          (kn['tilt_influence']['per_um']['low_order_i_units'][1], -16.90)):
            self.assertLess(abs(got / want - 1), 1e-3)

    def test_half_model_blocks_do_not_move(self):
        for name in brs.LEVELS:
            a = copy.deepcopy(self.half['levels'][name])
            b = copy.deepcopy(self.sec['levels'][name])
            for d in (a, b):
                d.pop('full_length')
            self.assertIsNone(first_difference(a, b, rel_tol=0.0, abs_tol=0.0))
        self.assertEqual(self.half['levels']['pointwise']['full_length']['status'],
                         'NOT_SUPPLIED')
        self.assertEqual(self.half['full_length_inputs']['model_used'], 'half')
        self.assertNotIn(brs.FLAG_FULL, self.half['flags'])

    def test_json_sentences_and_budget(self):
        json.dumps(self.sec, allow_nan=False)
        for text in brs.sentences(self.sec):
            _plain(self, text)
        # measured 2.9 s (quick numerics; record: the limit was 3 x 3 s)
        run_time.check(self, 'full-length roll stack section, tilted', self.seconds)

    def test_mill_limit_rows_and_tilt_row(self):
        rows = brs.mill_limit_rows(self.sec)
        for name in brs.LEVELS:
            self.assertEqual(rows[name]['tilt']['status'], 'FOUND')
        r = ml.tilt_row([-50e-6, 80e-6], rows)
        self.assertEqual(r['status'], ml.WITHIN)
        for name in brs.LEVELS:
            lv = r['levels'][name]
            self.assertEqual(lv['status'], ml.WITHIN)
            self.assertAlmostEqual(lv['margin'], 50e-6 + lv['value'], delta=1e-15)
            self.assertEqual(lv['nearer_end'], 'minimum')
        self.assertEqual(r['frame'], ml.TILT_FRAME)
        _plain(self, r['reason'])
        # the half model only: the row is not checked, with its reason (no silent within)
        r = ml.tilt_row([-50e-6, 80e-6], brs.mill_limit_rows(self.half))
        self.assertEqual(r['status'], ml.NO_MODEL)
        self.assertIn('runs only with', r['reason'])
        self.assertEqual(ml.tilt_row(None, rows)['status'], ml.NOT_ENTERED)

    def test_report_form(self):
        w = {'roll_stack': self.sec}
        html = _roll_stack_block(w)
        self.assertIn('Full length: tilt, entry wedge, off-centre strip', html)
        self.assertIn('kiss force, far side [kN]', html)
        self.assertIsNone(re.search(r'\bnan\b|\binf\b', html, re.IGNORECASE))
        self.assertIsNone(re.search(r'n/a|\bNone\b|\bnull\b', html))
        # without a full-length block nothing new is drawn (the mill-data artifact's form)
        art = _art('mill-data-demo')['width']['roll_stack']
        stripped = copy.deepcopy(art)
        for lv in stripped['levels'].values():
            lv.pop('full_length', None)
        stripped.pop('full_length_inputs', None)
        self.assertEqual(_roll_stack_block({'roll_stack': art}),
                         _roll_stack_block({'roll_stack': stripped}))
        self.assertNotIn('Full length', _roll_stack_block({'roll_stack': self.half}))


class OffCentreAndWedgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.off = _section({}, centre=0.75 + 0.03)
        cls.wedge = _section({'entry_wedge_m': 2e-6})

    def test_off_centre_strip(self):
        sec = self.off
        self.assertEqual(sec['status'], brs.STATUS)
        self.assertIn(brs.FLAG_FULL, sec['flags'])
        self.assertAlmostEqual(sec['full_length_inputs']['strip_centre_offset_m'], 0.03,
                               places=12)
        for name in brs.LEVELS:
            lv = sec['levels'][name]
            self.assertEqual(lv['status'], 'FULL_LENGTH_ONLY')
            self.assertNotIn('base', lv)
            _plain(self, lv['reason'])
            fl = lv['full_length']
            self.assertEqual(fl['status'], 'COMPUTED')
            self.assertTrue(fl['state_is_base'])
            st = fl['state']
            self.assertGreater(st['kiss_force_near_side_n'], st['kiss_force_far_side_n'])
            self.assertAlmostEqual(st['screw_load_near_side_n'], st['screw_load_far_side_n'],
                                   delta=1e-3)
            tf = fl['tilt_for_level_strip']
            self.assertEqual(tf['status'], 'FOUND')
            self.assertLess(tf['screw_position_difference_m'], 0.0)
        # guide 7.16 (quick layout): kiss 60.06 / 18.14 kN, level at -10.80 / -10.07 um
        pw = sec['levels']['pointwise']['full_length']
        for got, want in ((pw['state']['kiss_force_near_side_n'] / 1e3, 60.063),
                          (pw['state']['kiss_force_far_side_n'] / 1e3, 18.142),
                          (pw['tilt_for_level_strip']['screw_position_difference_m'] * 1e6,
                           -10.80),
                          (sec['levels']['kernel']['full_length']['tilt_for_level_strip']
                           ['screw_position_difference_m'] * 1e6, -10.07)):
            self.assertLess(abs(got / want - 1), 1e-3)
        # the couplings read the missing half-model blocks as reasons, not errors (L6)
        self.assertEqual(brs.roll_kiss_block(sec)['levels']['pointwise']['status'],
                         'FULL_LENGTH_ONLY')
        rows = brs.mill_limit_rows(sec)
        r = ml.bending_row([-250e3, 400e3], rows)
        self.assertEqual(r['status'], ml.SEARCH_UNDECIDED)
        _plain(self, r['reason'])
        json.dumps(sec, allow_nan=False)
        for text in brs.sentences(sec):
            _plain(self, text)

    def test_entry_wedge(self):
        for name in brs.LEVELS:
            fl = self.wedge['levels'][name]['full_length']
            self.assertEqual(fl['status'], 'COMPUTED')
            self.assertFalse(fl['state_is_base'])
            self.assertGreater(fl['change_from_base']['exit_wedge_m'], 0.0)
            self.assertLess(fl['tilt_for_level_strip']['screw_position_difference_m'], 1e-3)
            self.assertEqual(fl['tilt_for_level_strip']['status'], 'FOUND')
        self.assertEqual(self.wedge['levels']['pointwise']['status'], 'COMPUTED')

    def test_failure_of_the_block_keeps_the_level(self):
        case, w, sp, steady, wc, bite = _inputs(dict(TWO, screw_position_difference_m=1e-6))
        ctx, _ = brs._setup(case, w, sp, steady, bite)
        fs = brs._full_stack(ctx, case, w)
        fs.edges = [0.0, 0.01]                  # one zone: no order-1 coefficient
        out = brs.full_length_level(fs, 1e12, 'pointwise', sp, 30e-6, {})
        self.assertEqual(out['status'], 'FAILED')
        self.assertIn('fewer than two zones', out['error'])


class _StubFS:
    """A full stack whose tilted states carry ``c1 = f(d)`` (``None``: not converged)."""
    tilt = 0.0

    def __init__(self, f):
        self.f = f

    def tilted(self, k_fb, k_e, s0, d, start):
        v = self.f(d)
        return {'status': 'CONVERGED' if v is not None else 'ACTIVE_SET_CYCLING', 'd': d,
                'kiss_force_near_side_n': 1e4, 'kiss_force_far_side_n': 0.0,
                'exit_wedge_m': 1e-8}

    def c1(self, st):
        return self.f(st['d'])

    def readings(self, st):
        return None, None, {'coefficients_i_units': [0.0, self.f(st['d']), 0.0]}


class TiltSearchStatusTests(unittest.TestCase):
    BASE = {'status': 'CONVERGED'}

    def run_search(self, f, rng=(-200e-6, 200e-6), base=None):
        out = brs.tilt_for_level_strip(_StubFS(f), 1.0, 0.0, (0.0, 0.0), base or self.BASE,
                                       rng, 'default_search_range')
        self.assertIn(out['status'], brs.TILT_STATUSES)
        _plain(self, out['sentence'])
        return out

    def test_every_status(self):
        out = self.run_search(lambda d: -2e6 * (d - 30e-6))
        self.assertEqual(out['status'], 'FOUND')
        self.assertAlmostEqual(out['screw_position_difference_m'], 30e-6, delta=1e-9)
        self.assertIn('near side of the strip only', out['sentence'])
        self.assertEqual(self.run_search(lambda d: 1.0 - 1e3 * d)['status'],
                         'BEYOND_MAXIMUM_TILT')
        self.assertEqual(self.run_search(lambda d: 1.0 + 1e3 * d)['status'],
                         'BEYOND_MINIMUM_TILT')
        self.assertEqual(self.run_search(lambda d: 1.0 + d * d)['status'], 'NOT_FOUND_IN_RANGE')
        self.assertEqual(self.run_search(lambda d: None if d > 0 else 1.0)['status'],
                         'NOT_CONVERGED')
        slow = self.run_search(lambda d: math_cubic(d))
        self.assertIn(slow['status'], ('FOUND', 'NOT_CONVERGED'))
        out = self.run_search(lambda d: 1.0, base={'status': 'SINGULAR_SYSTEM'})
        self.assertEqual(out['status'], 'NOT_EVALUATED_BASE_NOT_CONVERGED')
        self.assertIsNone(out['screw_position_difference_m'])

    def test_flags_of_a_block(self):
        blk = {'status': 'COMPUTED', 'not_supplied': False,
               'state': {'kiss_force_n': 5.0, 'kiss_force_near_side_n': 5.0,
                         'kiss_force_far_side_n': 0.0, 'range_status': 'INSIDE',
                         'solver_flags': ['ROLL_KISS_ACTIVE']},
               'tilt_for_level_strip': {'status': 'BEYOND_MINIMUM_TILT'},
               'tilt_influence': {'status': 'COMPUTED'}}
        f = brs.full_length_flags(blk)
        for flag in (brs.FLAG_FULL, brs.FLAG_ONE_SIDE, brs.FLAG_TILT_OUTSIDE, brs.FLAG_KISS):
            self.assertIn(flag, f)
        blk['state']['kiss_force_far_side_n'] = 1.0
        self.assertNotIn(brs.FLAG_ONE_SIDE, brs.full_length_flags(blk))
        self.assertEqual(brs.full_length_flags({'status': 'NOT_SUPPLIED',
                                                'not_supplied': True}), [])
        from physicroll.limitations import FLAG_REGISTER
        for flag in (brs.FLAG_FULL, brs.FLAG_ONE_SIDE, brs.FLAG_TILT_OUTSIDE):
            self.assertIn(flag, FLAGS)
            self.assertIn(flag, FLAG_REGISTER)
            self.assertIn(flag, brs.TOP_FLAGS)
        self.assertEqual(FLAGS[brs.FLAG_ONE_SIDE][0], 'In the roll stack model the work rolls '
                                                      'touch on one side of the strip only.')

    def test_tilt_row_statuses(self):
        def rows(tf):
            return {n: {'tilt': tf, 'reason': None} for n in ml.STACK_LEVELS}
        out = ml.tilt_row([-1e-5, 1e-5], rows({'status': 'FOUND',
                                                'screw_position_difference_m': 2e-5}))
        self.assertEqual(out['status'], ml.OUTSIDE)
        out = ml.tilt_row([-1e-5, 1e-5], rows({'status': 'BEYOND_MAXIMUM_TILT'}))
        self.assertEqual(out['status'], ml.OUTSIDE)
        self.assertIn('beyond the entered maximum', out['reason'])
        out = ml.tilt_row([-1e-5, 1e-5], rows({'status': 'NOT_CONVERGED',
                                                'sentence': 'Not found: it did not settle.'}))
        self.assertEqual(out['status'], ml.SEARCH_UNDECIDED)
        for o in (out,):
            _plain(self, o['reason'])

    def test_band_width_passes_the_new_flags(self):
        self.assertIn(brs.FLAG_FULL, brs.TOP_FLAGS)
        self.assertIs(bw.band_roll_stack.TOP_FLAGS, brs.TOP_FLAGS)


def math_cubic(d):
    return (d * 1e5) ** 3 - 1e-3


if __name__ == '__main__':
    unittest.main()
