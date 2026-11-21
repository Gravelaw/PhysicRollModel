"""Foil gauge loop near the stability boundary and the gauge spot geometry (review round 11).

``stable`` and every quoted margin come from the bisection-refined crossings, not from the
scan sample after a crossing; a stable loop within the marginal thresholds is
``MARGINALLY_STABLE`` (flagged, time runs made); a spot longer than twice the gauge distance
is refused (its centred window would reach back past the roll gap)."""
import math
import unittest

from physicroll import foil_gauge as fg
from physicroll.band_diagnosis import diagnose
from physicroll.band_report import render_band_report
from tests.test_foil_gauge import FGC, U, _case


class Boundary(unittest.TestCase):

    def test_reviewer_loop_is_stable_and_marginal(self):
        a = fg.analyse_loop(fg.Loop(1, 1, 0, 5, integral_crossover_rad_s=1.524))
        self.assertIs(a['stable'], True)
        self.assertEqual(a['stability_status'], fg.STATUS_MARGINAL)
        self.assertAlmostEqual(a['phase_margin_deg'], 0.00954, delta=1e-4)
        self.assertAlmostEqual(a['gain_margin'], 1.000106, delta=1e-6)
        self.assertAlmostEqual(a['scan']['phase_margin_deg'], -0.852, delta=1e-3)  # scan sample
        self.assertIsNone(a['instability_frequency_hz'])

    def test_just_beyond_is_unstable(self):
        a = fg.analyse_loop(fg.Loop(1, 1, 0, 5, integral_crossover_rad_s=1.53))
        self.assertIs(a['stable'], False)
        self.assertEqual(a['stability_status'], fg.STATUS_UNSTABLE)
        self.assertLess(a['phase_margin_deg'], 0)
        self.assertLess(a['gain_margin'], 1)

    def test_thresholds(self):
        f = fg.stability_status
        self.assertEqual(f(True, 9.9, 3.0), fg.STATUS_MARGINAL)
        self.assertEqual(f(True, 30.0, 1.49), fg.STATUS_MARGINAL)
        self.assertEqual(f(True, 10.0, 1.5), fg.STATUS_STABLE)
        self.assertEqual(f(True, 30.0, None), fg.STATUS_STABLE)
        self.assertEqual(f(False, -1.0, 0.9), fg.STATUS_UNSTABLE)
        self.assertEqual(f(None, None, None), fg.STATUS_NOT_ASSESSED)

    def test_comfortable_loop_pinned(self):
        a = fg.analyse_loop(fg.Loop(1.5, U, 0.010, 5.0))
        self.assertEqual(a['stability_status'], fg.STATUS_STABLE)
        self.assertAlmostEqual(a['phase_margin_deg'], 61.5304122159703, places=9)
        self.assertAlmostEqual(a['gain_margin'], 3.337835412309002, places=9)
        self.assertAlmostEqual(a['scan']['phase_margin_deg'], 61.39866512873779, places=9)

    def test_peak_refined_not_below_the_scan(self):
        a = fg.analyse_loop(fg.Loop(1.5, U, 0.010, 5.0))
        self.assertGreaterEqual(a['peak_sensitivity'], a['scan']['peak_sensitivity'])
        self.assertLess(abs(a['peak_sensitivity_hz'] / a['scan']['peak_sensitivity_hz'] - 1),
                        0.01)

    def test_dead_time_is_whole_steps(self):
        for d, u in ((1.5, U), (1.0, 1.0), (0.1, 13.0), (0.03, 1.0)):
            lp = fg.Loop(d, u, 0.01, 5.0)
            dt, nd = fg.time_step(lp)
            self.assertLessEqual(dt, fg.TIME_STEP_MAX_S * (1 + 1e-12))
            self.assertGreaterEqual(nd, fg.DELAY_STEPS_MIN)
            self.assertAlmostEqual(nd * dt, lp.theta, places=12)


class MarginalInTheEngine(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        lp = diagnose(_case(FGC))['foil_gauge_control']['loop']
        crit = lp['crossover_rad_s'] * lp['gain_margin']      # the engine's own loop
        cls.r = diagnose(_case(FGC, integral_crossover_rad_s=0.97 * crit))

    def test_flagged_and_run(self):
        s = self.r['foil_gauge_control']
        self.assertEqual(s['loop']['stability_status'], fg.STATUS_MARGINAL)
        self.assertIn(fg.FLAG_MARGINAL, s['flags'])
        self.assertNotIn(fg.FLAG_UNSTABLE, s['flags'])
        self.assertIn(fg.FLAG_SIMULATED, s['flags'])
        self.assertFalse(s['step_response'].get('not_run', False))
        self.assertIn('linear_no_limits', s['step_response'])
        html = render_band_report(self.r)
        self.assertIn('marginally stable', html)
        from physicroll import band_plain
        self.assertIn('stable, but only just', band_plain._gauge_loop_view(self.r)['loop_text'])


class SpotGeometry(unittest.TestCase):

    def test_loop_refuses_a_spot_past_the_gap(self):
        with self.assertRaises(ValueError) as cm:
            fg.Loop(0.1, 1, 0, 5, integral_crossover_rad_s=1, spot_length_m=1)
        msg = str(cm.exception)
        self.assertIn('1 m', msg)
        self.assertIn('0.1 m', msg)
        self.assertIn('twice the gauge distance', msg)
        fg.Loop(0.5, 1, 0, 5, spot_length_m=1)            # at the limit: allowed

    def test_validation_names_both_lengths(self):
        tg = {'spot_length_m': 0.5, 'time_constant_s': 0.01}
        sec = dict(FGC, gauge_distance_m=0.2)
        sec.pop('gauge_time_constant_s')
        with self.assertRaises(ValueError) as cm:
            fg.validate(sec, tg)
        msg = str(cm.exception)
        self.assertIn('measurement.thickness_gauge.spot_length_m', msg)
        self.assertIn('foil_gauge_control.gauge_distance_m', msg)
        self.assertIn('0.5 m', msg)
        self.assertIn('0.2 m', msg)
        fg.validate(dict(sec, gauge_distance_m=0.25), tg)  # at the limit


if __name__ == '__main__':
    unittest.main()
