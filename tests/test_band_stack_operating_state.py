"""The state the pass runs in (SPEC23 package 7, review finding on the mill-limit screw load):
with a tilt, an entry wedge or an off-centre strip the full-length roll stack is the model that
applies, and every consumer of a level reads its state, never the half model's base in its
place. The reviewer's case on the mill-data demo pass (quick numerics, tilt 100 um); a
full-length state that was not formed is not checked, with its reason (L2, L6); without a tilt,
wedge or offset the committed mill-data artifact is reproduced; one test per consumer changed:
the screw-load, bending and tilt rows of ``mill_limits``, ``foil_regime.roll_kiss``, the
closed-gap share sentence, the gauge section's kiss stiffness beside, the loop's bending
actuator, the top flags, the report and the guided app's roll-stack and mill-limit views."""
import copy
import json
import re
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bp
from physicroll import band_roll_stack as brs
from physicroll import closed_gap_wording as cgw
from physicroll import foil_gauge as fg
from physicroll import mill_limits as ml
from physicroll.band_plain import FORBIDDEN
from physicroll.band_report import _kiss_beside_block, _mill_limits_block, _roll_stack_block
from tests.json_close import first_difference
from tests.test_band_roll_stack import BAD_TOKENS, _art
from tests.test_band_roll_stack_full import _section
from tests.test_band_stack_couplings import _beside

TILT_M = 100e-6
Q = 'screw_load_from_roll_stack_n'


def _plain(test, text):
    test.assertIsNone(BAD_TOKENS.search(text), text)
    for word in FORBIDDEN:
        test.assertNotIn(word, text.lower())


def _full_rows(full_length):
    """Rows of a level whose half model computed a base and whose full-length block is
    ``full_length`` (a stub; the half base load must never be read in its place)."""
    lv = {'status': 'COMPUTED', 'base': {'status': 'CONVERGED', 'screw_load_n': 1.0e6},
          'full_length': full_length}
    return brs.mill_limit_rows({'levels': {n: copy.deepcopy(lv) for n in brs.LEVELS}})


class ReviewerCaseTests(unittest.TestCase):
    """Tilt 100 um on the mill-data demo pass: half-model loads about 1.207 / 1.228 MN, the
    full-length state's about 1.235 / 1.255 MN."""

    @classmethod
    def setUpClass(cls):
        cls.sec = _section({'screw_position_difference_m': TILT_M})
        cls.rows = brs.mill_limit_rows(cls.sec)
        cls.full = {n: cls.sec['levels'][n]['full_length']['state'] for n in brs.LEVELS}
        cls.half = {n: cls.sec['levels'][n]['base']['screw_load_n'] for n in brs.LEVELS}

    def test_loads_of_the_case(self):
        # quoted in guide 7.16 ("Which state the pass runs in")
        for got, want in ((self.half['pointwise'], 1.2072e6), (self.half['kernel'], 1.2280e6),
                          (self.full['pointwise']['screw_load_n'], 1.2348e6),
                          (self.full['kernel']['screw_load_n'], 1.2551e6)):
            self.assertLess(abs(got / want - 1), 1e-3)
        for n in brs.LEVELS:
            self.assertLess(self.half[n], 1.23e6)
            self.assertGreater(self.full[n]['screw_load_n'], 1.23e6)
            self.assertEqual(self.rows[n]['screw_load_model'], 'full_length')
            self.assertEqual(self.rows[n]['screw_load_n'], self.full[n]['screw_load_n'])
            self.assertTrue(self.rows[n]['full_length_applies'])

    def test_limit_between_the_loads_is_outside_at_both_levels(self):
        row = ml.screw_load_row(1.23e6, self.rows)
        self.assertEqual(row['status'], ml.OUTSIDE)
        self.assertEqual(row['load_from'], 'full_length')
        self.assertEqual(row['basis'], ml.SCREW_LOAD_BASIS_FULL)
        for n in brs.LEVELS:
            lv = row['levels'][n]
            st = self.full[n]
            self.assertEqual((lv['status'], lv['load_from']), (ml.OUTSIDE, 'full_length'))
            self.assertEqual(lv['value'], st['screw_load_n'])      # the total of both screws
            self.assertAlmostEqual(lv['value'], st['screw_load_near_side_n']
                                   + st['screw_load_far_side_n'], delta=1e-6 * lv['value'])
            self.assertEqual(lv['screw_load_near_side_n'], st['screw_load_near_side_n'])
            self.assertEqual(lv['screw_load_far_side_n'], st['screw_load_far_side_n'])
            self.assertNotEqual(st['screw_load_near_side_n'], st['screw_load_far_side_n'])
            self.assertIn('full-length state', lv['reason'])
            self.assertIn('no limit per screw', lv['reason'])
        for text in (row['reason'], row['basis']):
            _plain(self, text)

    def test_limit_above_the_full_length_loads_is_within(self):
        row = ml.screw_load_row(1.26e6, self.rows)
        self.assertEqual(row['status'], ml.WITHIN)
        for n in brs.LEVELS:
            self.assertAlmostEqual(row['levels'][n]['margin'],
                                   1.26e6 - self.full[n]['screw_load_n'], delta=1e-6)

    def test_bending_row_names_the_symmetric_reference(self):
        row = ml.bending_row([-250e3, 400e3], self.rows)
        self.assertEqual(row['status'], ml.WITHIN)
        self.assertEqual(row['basis'], ml.BENDING_BASIS_FULL)
        for n in brs.LEVELS:
            self.assertIn(ml.BENDING_HALF_REFERENCE, row['levels'][n]['reason'])
        _plain(self, row['reason'])

    def test_roll_kiss_reads_the_full_length_state(self):
        blk = brs.roll_kiss_block(self.sec)
        for n in brs.LEVELS:
            lv, st = blk['levels'][n], self.full[n]
            self.assertEqual(lv['model'], 'full_length')
            self.assertEqual(lv['kiss_force_n'], st['kiss_force_n'])
            self.assertEqual(lv['kiss_force_near_side_n'], st['kiss_force_near_side_n'])
            self.assertEqual(lv['kiss_force_far_side_n'], st['kiss_force_far_side_n'])
            self.assertAlmostEqual(lv['kiss_share_of_screw_load'],
                                   st['kiss_force_n'] / st['screw_load_n'], places=15)
            self.assertNotIn('kiss_length_per_side_m', lv)
            self.assertNotEqual(lv['kiss_force_n'],
                                self.sec['levels'][n]['base']['kiss_force_n'])
            self.assertIn('symmetric half model', lv['load_step_to_strip_sentence'])
            _plain(self, lv['load_step_to_strip_sentence'])

    def test_closed_gap_share_sentence_names_the_half_model(self):
        note = bd.open_gap_note(self.sec)
        self.assertTrue(note.endswith(cgw.HALF_MODEL_SHARE))
        half = bd.open_gap_note(_art('mill-data-demo')['width']['roll_stack'])
        self.assertNotIn(cgw.HALF_MODEL_SHARE, half)

    def test_gauge_kiss_stiffness_beside_names_the_half_model(self):
        b = _beside(self.sec)
        self.assertEqual(b['kiss_stiffness_model'], 'half')
        self.assertEqual(b['model_note'], fg.KISS_HALF_MODEL_NOTE)
        for n in brs.LEVELS:
            self.assertIn(fg.KISS_HALF_MODEL_WORDS, b['levels'][n]['sentence'])
        self.assertIn('symmetric half model', fg.foil_regime_note(None, b))
        self.assertIn(_esc(fg.KISS_HALF_MODEL_NOTE), _kiss_beside_block(b))
        self.assertNotIn('kiss_stiffness_model', _beside())

    def test_loop_bending_names_the_half_model(self):
        n = len(self.sec['levels']['pointwise']['bending_influence']['per_kn_per_chock']
                ['zone_i_units'])
        _, blk = brs.loop_bending(self.sec, [-250e3, 400e3],
                                  lambda m: [0.0 if v is None else v for v in m], [1.0] * n)
        self.assertEqual(blk['influence_model'], 'half')
        self.assertEqual(blk['influence_model_note'], brs.LOOP_HALF_MODEL_NOTE)
        _plain(self, blk['influence_model_note'])
        _, blk = brs.loop_bending(_art('mill-data-demo')['width']['roll_stack'], [-250e3, 400e3],
                                  lambda m: [0.0 if v is None else v for v in m], [1.0] * n)
        self.assertNotIn('influence_model_note', blk)

    def test_top_flags_come_from_the_full_length_state(self):
        # edge: the half state's edge is not the pass's; only the full-length edge flags
        for n in brs.LEVELS:
            fe = self.sec['levels'][n]['full_length']['edge_tension']
            self.assertEqual(fe['model'], 'full_length')
        want = set()
        for n in brs.LEVELS:
            want |= set(brs.edge_flags(self.sec['levels'][n]['full_length']['edge_tension']))
        got = {f for f in self.sec['flags'] if f in (brs.FLAG_EDGE_ABOVE, brs.FLAG_EDGE_SLACK)}
        self.assertEqual(got, want)
        self.assertEqual(brs.FLAG_KISS in self.sec['flags'],
                         any(self.full[n]['kiss_force_n'] > 0 for n in brs.LEVELS))

    def test_crown_rows_name_the_half_model(self):
        case_like = {'pass': {'entry_thickness_m': 60e-6, 'exit_thickness_m': 30e-6,
                              'width_m': 1.2}}
        out = brs.crown_rows(self.sec, {}, case_like, {'gap_crown_m': None,
                                                       'entry_crown_m': None,
                                                       'heredity_coefficient': None})
        for blk in out.values():
            self.assertEqual(blk['model'], 'half')
            _plain(self, blk['model_note'])

    def test_report_labels_the_half_table_and_shows_the_full_length_load(self):
        html = _roll_stack_block({'roll_stack': self.sec})
        self.assertIn(_esc(_report_half_note()), html)
        self.assertNotIn(_esc(_report_half_note()),
                         _roll_stack_block({'roll_stack': _art('mill-data-demo')['width']
                                                          ['roll_stack']}))
        res = self._result()
        html = _mill_limits_block(res)
        self.assertIn('full-length state', html)
        self.assertIsNone(re.search(r'n/a|\bNone\b|\bnull\b', html))

    def test_app_views_take_the_full_length_numbers(self):
        res = self._result()
        v = bp._roll_stack_view(res)
        kiss = [self.full[n]['kiss_force_n'] / 1e3 for n in brs.LEVELS]
        self.assertIn(bp._span(kiss, bp._res_fmt(bp.STEP_KN)), v['meaning'][0])
        half_kiss = [self.sec['levels'][n]['base']['kiss_force_n'] / 1e3 for n in brs.LEVELS]
        self.assertNotIn(bp._span(half_kiss, bp._res_fmt(bp.STEP_KN)), ' '.join(v['meaning']))
        self.assertTrue(any('symmetric model' in x and 'bending per chock' in x
                            for x in v['meaning']))
        # the edge line and the edge detail read the full-length edge (both sides)
        fe = [s['mean_i_units'] for n in brs.LEVELS for s in
              self.sec['levels'][n]['full_length']['edge_tension']['edges'].values()
              if s.get('mean_i_units') is not None]
        self.assertTrue(any(bp._span(fe, bp._res_fmt(bp.STEP_I_UNITS)) in d for d in v['details']))
        for text in v['meaning'] + v['details'] + [v['text']]:
            _plain(self, text)
        mv = bp._mill_limits_view(res)
        tip = next(c['tip'] for r in mv['rows'] if r['label'] == 'case pass'
                   for c in r['cells'] if c['col'] == 'screw')
        self.assertIn(bp.ML_FULL_LENGTH_WORDS.strip(' ()'), tip)
        self.assertIn(bp._qty(self.full['kernel']['screw_load_n'], 'N'), tip)

    def test_no_rounding_level_numbers(self):
        # the centred strip is level at the base screw positions: the tilt that levels it is at
        # rounding level (about -5e-11 m) and must read as no tilt, never as a tiny number
        for n in brs.LEVELS:
            tf = self.sec['levels'][n]['full_length']['tilt_for_level_strip']
            self.assertLess(abs(tf['screw_position_difference_m']), 1e-9)
            self.assertIn('The base state is level', tf['sentence'])
            self.assertIsNone(NOISE.search(tf['sentence']), tf['sentence'])
            self.assertIsNone(NOISE.search(self.sec['levels'][n]['full_length']
                                           ['state_sentence']))
        v = bp._roll_stack_view(self._result())
        texts = v['meaning'] + v['details'] + v['alt'] + [v['text']]
        # its own sentence since issue 88, family 5 (a clause of a longer one before)
        self.assertTrue(any('No tilt is needed to level it' in x for x in v['meaning']))
        for text in texts:
            self.assertIsNone(NOISE.search(text), text)
        html = _roll_stack_block({'roll_stack': self.sec})
        self.assertIsNone(re.search(r'\d[eE]-\d', html))
        self.assertNotIn('>-0<', html)

    def _result(self):
        res = _art('mill-data-demo')
        res['width']['roll_stack'] = self.sec
        row = ml.screw_load_row(1.23e6, self.rows)
        cp = res['mill_limits']['passes'][0]
        cp['checks'] = [row if c['quantity'] == Q else c for c in cp['checks']]
        return res


# rounding-level numbers in user text: an exponent, a run of zeros after the point, a signed zero
NOISE = re.compile(r'\d[eE]-\d|\.0000|[−-]0(?![.,\d])')


class ResolutionTests(unittest.TestCase):
    def test_steps_and_zero(self):
        self.assertEqual(bp._res(-5.07e-5, bp.STEP_UM_TILT), '0')
        self.assertEqual(bp._signed_fmt(bp.STEP_UM_TILT)(-5.07e-5), '0')
        self.assertEqual(bp._signed_fmt(bp.STEP_UM_TILT)(-10.8), '−10.8')
        self.assertEqual(bp._signed_fmt(bp.STEP_KN)(111.3), '+111')
        self.assertEqual(bp._res(0.18657, bp.STEP_KN), '0.19')
        self.assertEqual(bp._res(0.0554, bp.STEP_UM_GAUGE), '0.055')
        self.assertEqual(bp._res(1.24, bp.STEP_UM_GAUGE), '1.24')
        self.assertEqual(bp._res(1910.4, bp.STEP_I_UNITS), '1910')
        self.assertEqual(brs._um_step(-5.07e-11, brs.TILT_WORD_STEP_M), '0 um')
        self.assertEqual(brs._um_step(4.8957e-8, brs.WEDGE_WORD_STEP_M), '0.049 um')
        self.assertEqual(brs._um_step(-1.08e-5, brs.TILT_WORD_STEP_M), '-10.8 um')


def _esc(text):
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace(
        '"', '&quot;').replace("'", '&#x27;')


def _report_half_note():
    from physicroll.band_report import HALF_TABLE_WITH_FULL_LENGTH
    return HALF_TABLE_WITH_FULL_LENGTH


class NotFormedTests(unittest.TestCase):
    """The full-length model applies but gave no state: not checked, with the reason; the half
    model's 1 MN is never the value (L2: a null never means two outcomes)."""

    def check(self, rows, words):
        row = ml.screw_load_row(0.5e6, rows)        # the half load would be OUTSIDE
        self.assertEqual(row['status'], ml.SEARCH_UNDECIDED)
        self.assertEqual(row['load_from'], 'full_length')
        for n in brs.LEVELS:
            lv = row['levels'][n]
            self.assertEqual((lv['status'], lv['value'], lv['load_from']),
                             (ml.SEARCH_UNDECIDED, None, 'full_length'))
            self.assertIn(words, lv['reason'])
            self.assertIn('not used in its place', lv['reason'])
            self.assertNotIn('1 MN', lv['reason'])
            _plain(self, lv['reason'])
        return row

    def test_failed_block(self):
        self.check(_full_rows({'status': 'FAILED', 'not_supplied': False,
                               'error': 'roll_stack.levels.pointwise.full_length: singular'}),
                   'singular')

    def test_base_not_converged(self):
        self.check(_full_rows({'status': 'BASE_NOT_CONVERGED', 'not_supplied': False,
                               'reason': 'the full-length roll stack did not converge at the '
                                         'case pass (singular system)'}),
                   'did not converge at the case pass')

    def test_tilted_state_not_converged(self):
        self.check(_full_rows({'status': 'COMPUTED', 'not_supplied': False,
                               'state': {'status': 'ACTIVE_SET_CYCLING',
                                         'screw_load_n': 2.0e6},
                               'state_sentence': 'The roll stack did not converge with the '
                                                 'entered tilt and wedge (cycling).'}),
                   'did not converge with the entered tilt')

    def test_level_not_assessable(self):
        self.check(_full_rows({'status': 'NOT_ASSESSABLE', 'not_supplied': False,
                               'reason': 'the kernel level is not defined (no kernel)'}),
                   'is not defined')

    def test_tilt_row_is_not_decided_rather_than_no_model(self):
        rows = _full_rows({'status': 'FAILED', 'not_supplied': False,
                           'error': 'roll_stack.levels.pointwise.full_length: singular'})
        row = ml.tilt_row([-50e-6, 50e-6], rows)
        self.assertEqual(row['status'], ml.SEARCH_UNDECIDED)
        self.assertNotIn('runs only with', row['reason'])
        self.assertIn('singular', row['reason'])

    def test_half_base_not_converged_is_not_checked(self):
        lv = {'status': 'BASE_NOT_CONVERGED', 'reason': 'the roll stack did not converge',
              'base': {'status': 'SINGULAR_SYSTEM', 'screw_load_n': 1.0e6},
              'bending_for_flat_low_order': {'status': 'NOT_EVALUATED_BASE_NOT_CONVERGED',
                                             'sentence': brs.BASE_FAILED_SENTENCE},
              'full_length': {'status': 'NOT_SUPPLIED', 'not_supplied': True}}
        rows = brs.mill_limit_rows({'levels': {n: copy.deepcopy(lv) for n in brs.LEVELS}})
        row = ml.screw_load_row(0.5e6, rows)          # the unconverged 1 MN would be OUTSIDE
        self.assertEqual((row['status'], row['load_from']), (ml.SEARCH_UNDECIDED, 'half'))
        for n in brs.LEVELS:
            r = row['levels'][n]
            self.assertEqual((r['status'], r['value']), (ml.SEARCH_UNDECIDED, None))
            self.assertIn('did not converge for this level', r['reason'])
            _plain(self, r['reason'])
        b = ml.bending_row([-250e3, 400e3], rows)
        self.assertEqual(b['status'], ml.SEARCH_UNDECIDED)
        self.assertIn('did not converge', b['reason'])

    def test_off_centre_level_without_a_half_base_is_checked_on_the_full_state(self):
        st = {'status': 'CONVERGED', 'screw_load_n': 1.2e6, 'screw_load_near_side_n': 0.6e6,
              'screw_load_far_side_n': 0.6e6}
        lv = {'status': 'FULL_LENGTH_ONLY', 'reason': brs.OFF_CENTRE_REASON,
              'full_length': {'status': 'COMPUTED', 'not_supplied': False, 'state': st}}
        rows = brs.mill_limit_rows({'levels': {n: lv for n in brs.LEVELS}})
        row = ml.screw_load_row(1.1e6, rows)
        self.assertEqual(row['status'], ml.OUTSIDE)
        self.assertEqual(row['levels']['kernel']['value'], 1.2e6)

    def test_app_does_not_fall_back_to_the_half_base(self):
        lv = {'status': 'COMPUTED', 'base': {'status': 'CONVERGED', 'kiss_force_n': 1.0},
              'full_length': {'status': 'FAILED', 'not_supplied': False, 'error': 'x'}}
        self.assertEqual(bp._stack_state(lv), (None, None))
        kb = brs._roll_kiss_full(lv)
        self.assertEqual((kb['state_status'], kb['kiss_force_n']), ('NOT_FORMED', None))


class NoTiltUnchangedTests(unittest.TestCase):
    """Without a tilt, wedge or offset every stored value of the mill-data artifact is
    reproduced from its own roll stack (the rows gain only ``load_from`` and ``basis``)."""

    @classmethod
    def setUpClass(cls):
        cls.art = _art('mill-data-demo')
        cls.sec = cls.art['width']['roll_stack']
        cls.rows = brs.mill_limit_rows(cls.sec)

    def same_stored(self, stored, new):
        self.assertIsNone(first_difference(stored, {k: new[k] for k in stored} if
                                           isinstance(stored, dict) else new,
                                           rel_tol=0.0, abs_tol=0.0))

    def test_rows_reproduce_the_artifact(self):
        cp = self.art['mill_limits']['passes'][0]
        stored = next(c for c in cp['checks'] if c['quantity'] == Q)
        lim = self.art['inputs']['mill_limits']['max_separating_force_n']
        new = ml.screw_load_row(lim, self.rows)
        self.assertEqual(new['load_from'], 'half')
        self.assertEqual(new['basis'], ml.SCREW_LOAD_BASIS_HALF)
        for n in brs.LEVELS:
            self.assertEqual(new['levels'][n]['load_from'], 'half')
            self.same_stored(stored['levels'][n], new['levels'][n])
            self.assertIsNone(self.rows[n]['screw_load_near_side_n'])
        self.same_stored({k: v for k, v in stored.items() if k != 'levels'}, new)
        cw = self.art['mill_limits']['case_wide']['checks']
        sb = next(c for c in cw if c['quantity'] == 'bending_force_n_per_chock')
        nb = ml.bending_row(self.art['inputs']['mill_limits']
                            ['bending_force_range_n_per_chock'], self.rows)
        self.assertEqual(nb['basis'], ml.BENDING_BASIS_HALF)
        self.same_stored(sb, nb)

    def test_couplings_reproduce_the_artifact(self):
        self.same_stored(self.art['foil_regime']['roll_kiss'], brs.roll_kiss_block(self.sec))
        note = bd.open_gap_note(self.sec)
        for key in ('levers', 'gauge_control'):
            if (self.art.get(key) or {}).get('foil_regime_note') is not None:
                self.assertEqual(self.art[key]['foil_regime_note'], note)
        self.assertEqual(json.dumps(brs.roll_kiss_block(self.sec), sort_keys=True),
                         json.dumps(self.art['foil_regime']['roll_kiss'], sort_keys=True))


if __name__ == '__main__':
    unittest.main()
