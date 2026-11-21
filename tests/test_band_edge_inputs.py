"""Inputs at the edge of what validation accepts (review round 3 audit), on the short roll of
``test_band_flatness_loop`` (fast): an answer that is not a measurement is not assessed, and a
ratio that grows without bound is not reported as a number."""
import json
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_sensors as bsn
from physicroll.band_report import render_band_report
from tests.test_band_flatness_loop import _short


def _case(**w):
    c = _short()
    c['width_model']['flatness_control'] = None
    c['width_model'].update(w)
    return c


class RollProfileOutsideTheStrip(unittest.TestCase):
    def test_profile_entirely_outside_the_strip_is_not_assessed(self):
        # strip 0.05 to 0.55 m; a scan of 0 to 0.04 m held over the whole strip read as a flat
        # roll before (NO_BANDS_ABOVE_THRESHOLD)
        r = bd.diagnose(_case(roll_ground_profile={
            'positions_m': [0.0, 0.01, 0.02, 0.03, 0.04],
            'radius_deviation_m': [0.0, 1e-6, 0.0, -1e-6, 0.0], 'provenance': 'unit test'}))
        rp = r['width']['roll_profile']
        self.assertEqual(rp['status'], 'NOT_ASSESSABLE')
        self.assertIn('lies entirely outside the strip', rp['reason'])
        render_band_report(r)

    def test_profile_over_the_strip_is_assessed(self):
        r = bd.diagnose(_case(roll_ground_profile={
            'positions_m': [0.05, 0.15, 0.3, 0.45, 0.55],
            'radius_deviation_m': [0.0, 1e-6, 0.0, -1e-6, 0.0], 'provenance': 'unit test'}))
        self.assertNotEqual(r['width']['roll_profile']['status'], 'NOT_ASSESSABLE')


class GaugeSpotLongerThanTheMarks(unittest.TestCase):
    def test_amplitude_not_bounded_near_a_zero_of_the_spot_average(self):
        # a 1 m spot on 10 mm marks: gain 6e-18; amplitude/gain was 1.6e11 m before
        c = _case()
        c['measurement']['thickness_gauge'] = {'spot_length_m': 1.0, 'time_constant_s': 0.0,
                                               'provenance': 'unit test'}
        c['observation'].update(pitch_observations=[{'pitch_m': 0.01, 'exit_speed_m_s': 10.0},
                                                    {'pitch_m': 3.0, 'exit_speed_m_s': 10.0}],
                                gauge_variation_amplitude_m=1e-6)
        r = bd.diagnose(c)
        rows = r['measurement']['thickness_gauge']['rows']
        short, long_ = rows[0], rows[1]
        self.assertLess(short['combined_gain'], bsn.GAUGE_AMPLITUDE_MIN_GAIN)
        self.assertIsNone(short['amplitude_before_gauge_m'])
        self.assertIn('does not bound its amplitude', short['amplitude_note'])
        self.assertGreaterEqual(long_['combined_gain'], bsn.GAUGE_AMPLITUDE_MIN_GAIN)
        self.assertAlmostEqual(long_['amplitude_before_gauge_m'],
                               1e-6 / long_['combined_gain'], places=15)
        json.loads(bd.result_json(r))


class OutsideTheShapeModelRange(unittest.TestCase):
    def test_sprays_off_is_outside_the_screen_not_failed(self):
        # before: shape.steady FAILED "local_radius_deviation_m[12] must be <= 0.001" (all off)
        # and "elongation[8] must be >= -0.5" (one nozzle on); the same in thermal_sensitivity
        from physicroll import band_plain as bpl
        from physicroll import band_width as bw
        for levels, words in (([0.0] * 8, 'the roll would grow locally by'),
                              ([0.0] * 3 + [1.0] + [0.0] * 4,
                               'the strip would stretch unevenly across its width by')):
            r = bd.diagnose(_case(nozzle_levels=levels))
            st = r['width']['shape']['steady']
            self.assertEqual(st['status'], 'NOT_ASSESSABLE')
            self.assertTrue(st['outside_model_range'])
            self.assertIn(words, st['reason'])
            self.assertIn('outside the model\'s range', st['reason'])
            ts = r['width']['thermal_sensitivity']
            self.assertEqual(ts['status'], 'NOT_ASSESSABLE')
            self.assertIn('not assessed: ' + st['reason'], ts['reason'])
            self.assertEqual(r['width']['failures'], [])
            self.assertIn(bw.SHAPE_FLAG_OUTSIDE_RANGE, r['flags'])
            self.assertIn(bw.SHAPE_FLAG_OUTSIDE_RANGE, bpl.FLAGS)
            self.assertNotIn('must be', json.dumps(r['width']['shape']))
            render_band_report(r)
            bpl.plain_summary(r)


class SpanWithoutTension(unittest.TestCase):
    def test_zero_exit_tension_is_not_assessed(self):
        from tests.test_band_foil import foil_case
        c = foil_case(schedule=False, appearance='crease_or_flute', changes_with_tension=True)
        c['width_model']['span_alignment'] = {'exit_span': {'misalignment_m_per_m': 1e-3},
                                              'provenance': 'unit test'}
        c['pass']['exit_tension_pa'] = 0.0
        r = bd.diagnose(c)
        t = r['width']['troughs']['exit_span']
        self.assertEqual(t['status'], 'NOT_ASSESSABLE')
        self.assertIn('no span tension entered, so trough onset cannot be assessed',
                      t['reason'])
        self.assertNotEqual(r['width']['troughs']['entry_span']['status'], 'NOT_ASSESSABLE')
        self.assertIn('no span tension entered', render_band_report(r))


class VoceFitOfIdenticalStrengths(unittest.TestCase):
    def test_characteristic_strain_not_determined(self):
        from physicroll import bite_tribology as bt
        r = bt.fit_voce_to_pass_strengths([2e-3, 1e-3, 0.5e-3], [200e6] * 3,
                                          reference_thickness_m=2e-3)
        self.assertIsNone(r['parameters']['characteristic_strain'])
        self.assertIn(bt.FIT_EC_NOT_DETERMINED, r['flags'])
        self.assertIn('not determined', r['characteristic_strain_reason'])
        self.assertEqual(r['law_rejected_by_validation'], r['characteristic_strain_reason'])
        self.assertIsNone(r['first_parabola_characteristic_strain'])
        json.dumps(r, allow_nan=False)
        ok = bt.fit_voce_to_pass_strengths([2e-3, 1e-3, 0.5e-3], [150e6, 200e6, 230e6],
                                           reference_thickness_m=2e-3)
        self.assertIsNotNone(ok['parameters']['characteristic_strain'])
        self.assertNotIn(bt.FIT_EC_NOT_DETERMINED, ok['flags'])

class OneNullTwoMeanings(unittest.TestCase):
    """Sentences that read a missing value as one of two outcomes."""

    def _loop(self, **kw):
        from physicroll import band_plain as bpl
        fg = {'status': 'X', 'sensitivities': {'percent': {}}, 'flags': [],
              'loop': {'sensitivity_at': []}, 'step_response': {}}
        fg.update(kw)
        return bpl._gauge_loop_view({'foil_gauge_control': fg})

    def test_gauge_loop_sentences(self):
        v = self._loop()                            # no coil diameter: not "does not amplify"
        self.assertIn('was not checked: no coil diameter was entered', v['loop_text'])
        v = self._loop(loop={'sensitivity_at': [{'name': 'entry_coil_1x', 'amplifies': False}]})
        self.assertIn('does not make a coil', v['loop_text'])
        v = self._loop(step_response={'not_run': True, 'reason': 'the gain crossover was not '
                                      'found'})
        self.assertIn('was not simulated: the gain crossover was not found', v['trim_text'])
        v = self._loop(step_response={'linear_no_limits': {
            'status': 'NOT_SETTLED_WITHIN_HORIZON', 'settling_time_s': None, 'horizon_s': 20.0}})
        self.assertIn('does not settle it within the 20 s run', v['trim_text'])
        v = self._loop(step_response={'linear_no_limits': {'status': 'SETTLED',
                                                           'settling_time_s': 0.54}})
        self.assertIn('corrected within the tension trim in about 0.54 s', v['trim_text'])

    def test_strip_temperature_band_gone_after_cooling(self):
        from physicroll import band_plain as bpl
        change = {'profile': 'as_measured_hot', 'peak_position_m': 0.3, 'peak_i_units': 12.0,
                  'other_peak_i_units': None, 'state_differs': True}
        for mech, words in ((True, 'no band is left at that position'),
                            (False, 'no modelled flatness for this pass')):
            st = {'status': 'X', 'profiles': {'mechanical': {'available': mech},
                                               'as_measured_hot': {}},
                  'state_changes': [change]}
            v = bpl._temperature_flatness_view({'width': {'strip_temperature': st}})
            self.assertIn(words, v['text'])

class TerseNullsWorded(unittest.TestCase):
    def test_time_to_fall_below_each_outcome(self):
        from physicroll import band_plain as bpl
        from physicroll import band_report as brp
        base = {'limit': 'leaving_final_pass', 'limit_k': 353.15, 'longest_hold_time_s': 86400.0}
        for st, t, report, app in (
                ('FOUND', 7200.0, 'falls below after 2 h', 'after about 2 h'),
                ('BELOW_AT_WINDING', 0.0, 'already below at winding', 'already below'),
                ('LIMIT_BELOW_AMBIENT', None, 'the limit is below the surrounding temperature, '
                 'so the coil never gets there', 'never gets there'),
                ('NOT_REACHED_WITHIN_LONGEST_HOLD', None, 'not reached within the longest hold '
                 'time entered (24 h)', 'within the longest hold time you entered (24 h)')):
            r = dict(base, time_to_fall_below_s=t, time_to_fall_below_status=st)
            self.assertEqual(brp.fall_below_text(r), report)
            self.assertIn(app, bpl._fall_below_words(r))
            self.assertNotIn('n/a', brp.fall_below_text(r))

    def test_coil_rows_carry_the_status(self):
        from tests.test_band_coil_temperature import CT, quick_battery
        c = quick_battery()
        c['width_model']['coil_thermal'] = dict(CT, interlayer_gap_m=1e-6, hold_times_s=[60.0])
        r = bd.diagnose(c)
        rows = r['width']['coil_temperature']['limit_rows']
        self.assertTrue(rows)
        for x in rows:
            self.assertIn(x['time_to_fall_below_status'], ('FOUND', 'BELOW_AT_WINDING',
                                                           'LIMIT_BELOW_AMBIENT',
                                                           'NOT_REACHED_WITHIN_LONGEST_HOLD'))
            if x['time_to_fall_below_s'] is None:
                self.assertNotEqual(x['time_to_fall_below_status'], 'FOUND')
        html = render_band_report(r)
        self.assertNotIn('falls below after n/a', html)

    def test_attenuation_band_each_outcome(self):
        from physicroll import band_report as brp
        self.assertEqual(brp.attenuation_text({'attenuates_below_hz': 0.521}),
                         'disturbances are reduced below 0.521 Hz')
        self.assertIn('does not amplify a disturbance at any frequency of the scan (up to 242 Hz)',
                      brp.attenuation_text({'attenuates_below_hz': None}))
        self.assertIn('was not found', brp.attenuation_text(
            {'attenuates_below_hz': None, 'attenuation_edge_below_scan_start': True}))

    def test_foil_step_not_settled_has_no_na(self):
        from physicroll import band_report as brp
        r = bd.diagnose(_fg_slow())
        self.assertIsNone(r['foil_gauge_control']['step_response']['linear_no_limits'][
            'settling_time_s'])
        html = render_band_report(r)
        self.assertIn('not within 5 % by the end of the 20 s run', html)
        self.assertNotIn('after n/a s', html)
        self.assertIsNotNone(brp)


class EventOilSupply(unittest.TestCase):
    """A valve event under a supplied oil flow: two bounds of the film effect (the supply held
    as before the event, the main values; the supply following the valves)."""

    @staticmethod
    def _event(oil, weight=0.0):
        from tests.test_band_local import LOCAL, _coarse
        c = _coarse(dict(LOCAL, inlet_roll_temperature_weight=weight,
                         oil_flow_per_nozzle_m3_s=oil))
        c['width_model']['events'] = [{'start_s': 0.0, 'duration_s': 20.0,
                                       'nozzle_indices': [18, 19], 'level': 0.0}]
        return bd.diagnose(c)

    def test_two_bounds_where_the_closed_pair_starves(self):
        from physicroll import band_local as bl
        r = self._event(3e-8)
        ls = r['width']['thermal_events']['events'][0]['local_sources']
        held, fv = ls['at_20_s'], ls['with_supply_following_valves']['at_20_s']
        # held bound = the values before the fix (oil held): no film term at inlet weight 0
        self.assertEqual(held['film_i_units'], 0.0)
        self.assertAlmostEqual(held['mechanical_net_i_units'], 23.615862271950434, places=9)
        self.assertEqual(ls['oil_supply_basis'], bl.EVENT_HELD_BASIS)
        self.assertGreater(fv['friction_change'], 0)           # the starved film: more friction
        self.assertLess(fv['film_i_units'], -1.0)
        nb = ls['net_bounds_i_units']['at_20_s']
        self.assertEqual(nb['held_i_units'], held['mechanical_net_i_units'])
        self.assertEqual(nb['following_valves_i_units'], fv['mechanical_net_i_units'])
        self.assertLessEqual(nb['smallest_over_weights_0_to_1_i_units'],
                             min(nb['held_i_units'], nb['following_valves_i_units']))
        self.assertEqual(ls['with_supply_following_valves']['basis'], bl.EVENT_FOLLOWS_BASIS)
        # both nets loose here: the signs agree, no flag
        self.assertFalse(ls['sign_depends_on_oil_supply_bound'])
        self.assertNotIn(bl.SRC_FLAG_SUPPLY, r['flags'])
        events = r['width']['local_sources']['events'][0]
        self.assertIn('net_bounds_i_units', events)

    def test_flag_exactly_when_the_signs_differ(self):
        from physicroll import band_local as bl
        held = {'mechanical_net_at_weight_0_i_units': 5.0, 'mechanical_net_i_units': 3.0,
                'mechanical_net_at_weight_1_i_units': 2.5}
        same = dict(held, mechanical_net_i_units=2.1)
        flip = dict(held, mechanical_net_at_weight_1_i_units=-4.0)
        self.assertFalse(bl._bounds(held, same, 0.5)[1])
        self.assertTrue(bl._bounds(held, flip, 0.5)[1])
        nb = bl._bounds(held, flip, 0.5)[0]
        self.assertEqual((nb['smallest_over_weights_0_to_1_i_units'],
                          nb['largest_over_weights_0_to_1_i_units']), (-4.0, 5.0))

    def test_without_an_oil_flow_no_second_bound(self):
        ls = self._event(None)['width']['thermal_events']['events'][0]['local_sources']
        self.assertEqual(ls['at_20_s']['film_i_units'], 0.0)
        self.assertNotIn('with_supply_following_valves', ls)
        self.assertIn('no oil flow entered', ls['with_supply_following_valves_reason'])


class SupplyInsideTheLoopAndTheStepTest(unittest.TestCase):
    """The zone step test and the flatness loop use one bound, chosen by
    width_model.local_coupling.event_oil_supply (default held), and say which."""

    @staticmethod
    def _local(oil, mode=None):
        out = {'provenance': 'unit test', 'inlet_roll_temperature_weight': 0.0,
               'oil_flow_per_nozzle_m3_s': oil, 'oil_capture_fraction': 1.0,
               'strip_roll_temperature_coupling': 1.0}
        if mode:
            out['event_oil_supply'] = mode
        return out

    def _step(self, mode):
        from tests.test_band_lengthwise import TRIBOLOGY
        c = _case()
        c['tribology'] = dict(TRIBOLOGY)
        c['width_model']['local_coupling'] = self._local(3e-8, mode)
        c['width_model']['zone_step_test'] = {'nozzle_indices': [3, 4], 'hold_s': 60.0,
                                              'provenance': 'unit test'}
        r = bd.diagnose(c)
        zt = r['width']['zone_step_test']
        s = zt['series']
        d = [a - b for a, b in zip(s['mechanical_net']['reading_i_units'],
                                   s['roll_growth_only']['reading_i_units'])]
        return zt, d

    def test_step_test_uses_the_chosen_bound(self):
        zt, d = self._step(None)                     # default: held, the earlier numbers
        self.assertEqual(zt['oil_supply']['event_oil_supply'], 'held')
        self.assertFalse(zt['oil_supply']['other_bound_run'])
        self.assertIn('run with event_oil_supply follows_valves', zt['oil_supply']['note'])
        self.assertEqual(max(abs(x) for x in d), 0.0)
        zt, d = self._step('follows_valves')
        self.assertEqual(zt['oil_supply']['event_oil_supply'], 'follows_valves')
        self.assertLess(min(d), -10.0)

    def test_flatness_loop_uses_the_chosen_bound(self):
        from tests.test_band_lengthwise import TRIBOLOGY
        diag = {}
        for mode in ('held', 'follows_valves'):
            c = _short(include_local_sources=True)
            c['tribology'] = dict(TRIBOLOGY)
            c['width_model']['local_coupling'] = self._local(3e-8, mode)
            f = bd.diagnose(c)['width']['flatness_control']
            self.assertEqual(f['oil_supply']['event_oil_supply'], mode)
            diag[mode] = [d['i_units_per_unit_level'] for d in f['set_up']['influence_diagonal']]
        self.assertGreater(abs(diag['held'][0] - diag['follows_valves'][0]), 1.0)

    def test_validation_names_the_two_values(self):
        c = _case()
        c['width_model']['local_coupling'] = self._local(None, 'sometimes')
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn('"held"', str(cm.exception))
        self.assertIn('"follows_valves"', str(cm.exception))


class SearchesSayWhenTheyStop(unittest.TestCase):
    """Round six scan: a search that stops early says so."""

    def test_illinois_reports_an_unclosed_bracket(self):
        from physicroll import band_process as bp
        f = lambda u: u - 10.0
        root, brk = bp._illinois(f, 5.0, -5.0, 20.0, 10.0)
        self.assertIsNone(brk)
        self.assertAlmostEqual(root, 10.0, delta=0.01)
        calls = []

        def rejects(u):
            calls.append(u)
            return None                       # the bite rejects every point inside
        root, brk = bp._illinois(rejects, 5.0, -5.0, 20.0, 10.0)
        self.assertAlmostEqual(brk[0], 5.0, places=9)
        self.assertAlmostEqual(brk[1], 20.0, places=9)
        self.assertTrue(5.0 <= root <= 20.0)

    def test_development_fraction_must_be_below_one(self):
        from physicroll import strip_shape as ss
        with self.assertRaises(ValueError):
            ss.distance_to_development(1.0, 0.1, 0.33)
        self.assertGreater(ss.distance_to_development(0.9, 0.1, 0.33), 0)

    def test_voce_fit_at_the_grid_end_is_flagged(self):
        import math
        from physicroll import bite_tribology as bt
        r = bt.fit_voce_to_pass_strengths(
            [2e-3, 1e-3, 0.5e-3],
            [150e6, 150e6 + 50e6 * math.log(2), 150e6 + 50e6 * math.log(4)],
            reference_thickness_m=2e-3)
        self.assertIn(bt.FIT_EC_AT_LIMIT, r['flags'])

def _fg_slow():
    from tests.test_foil_gauge import FGC, _case as fg_case
    return fg_case(FGC, integral_crossover_rad_s=0.005)

if __name__ == '__main__':
    unittest.main()
