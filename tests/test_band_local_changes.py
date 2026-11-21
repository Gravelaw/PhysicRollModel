"""Local terms turned into a change over time or between two states (review round 7): each
is taken minus the starting state's own local state, because ``band_local.local_changes`` is
relative to a fully supplied, uniform lane. On a start that is already starved, a change of
nothing must read zero."""
import unittest

from physicroll import band_diagnosis as bd
from tests.test_band_flatness_loop import _short


class ChangesFromTheStart(unittest.TestCase):
    """Local terms turned into a change over time are taken minus the starting state's own
    local state (local_changes is relative to a fully supplied, uniform lane); a start that is
    already starved must not carry a step at time zero."""

    @staticmethod
    def _local(oil, mode='held', weight=0.0, coupling=0.0):
        return {'provenance': 'unit test', 'inlet_roll_temperature_weight': weight,
                'oil_flow_per_nozzle_m3_s': oil, 'oil_capture_fraction': 1.0,
                'strip_roll_temperature_coupling': coupling, 'event_oil_supply': mode}

    def _step(self, mode, levels=(1, 1, 1, 0, 0, 1, 1, 1), level=0.5):
        from tests.test_band_lengthwise import TRIBOLOGY
        c = _short(levels=list(levels))
        c['tribology'] = dict(TRIBOLOGY)
        c['width_model']['flatness_control'] = None
        c['width_model']['local_coupling'] = self._local(3e-9, mode)
        c['width_model']['zone_step_test'] = {'nozzle_indices': [3, 4], 'level': level,
                                              'hold_s': 20.0, 'fit_windows_s': [20],
                                              'provenance': 'unit test'}
        return bd.diagnose(c)['width']['zone_step_test']

    def test_step_test_from_a_starved_start(self):
        # reviewer: a starved start put a film offset on every sample (wrong constant, a
        # spurious dead time); with the supply held, no inlet weight and no coupling the
        # local terms are zero and every series equals roll growth alone
        zt = self._step('held')
        s = zt['series']
        roll = s['roll_growth_only']
        for name in ('mechanical_net', 'as_measured_hot', 'roll_growth_plus_strip_temperature'):
            self.assertEqual(s[name]['reading_i_units'][0], 0.0)
            for a, b in zip(s[name]['reading_i_units'], roll['reading_i_units']):
                self.assertAlmostEqual(a, b, places=12)
            f, f0 = s[name]['fits'][0], roll['fits'][0]
            self.assertLess(abs(f['time_constant_s'] / f0['time_constant_s'] - 1), 0.01)
            self.assertEqual(f['dead_time_s'], f0['dead_time_s'])
        self.assertIn('change from the starting steady state',
                      zt['oil_supply']['local_terms_basis'])

    def test_follows_valves_steps_at_the_first_sample(self):
        # closing the pair on a uniform start: the starved film appears at once, tight
        zt = self._step('follows_valves', levels=(1,) * 8, level=0.0)
        s = zt['series']
        d = [a - b for a, b in zip(s['mechanical_net']['reading_i_units'],
                                   s['roll_growth_only']['reading_i_units'])]
        self.assertEqual(d[0], 0.0)
        self.assertLess(d[1], -0.1)                        # tight from the first sample
        self.assertIn('step at the first sample', zt['oil_supply']['local_terms_basis'])

    def test_uniform_well_supplied_start_unchanged(self):
        # values before the change (ample oil: the start has no starvation to subtract)
        from tests.test_band_lengthwise import TRIBOLOGY
        c = _short()
        c['tribology'] = dict(TRIBOLOGY)
        c['width_model']['flatness_control'] = None
        c['width_model']['local_coupling'] = {
            'provenance': 'x', 'inlet_roll_temperature_weight': 0.5,
            'oil_flow_per_nozzle_m3_s': 1.6667e-4, 'strip_roll_temperature_coupling': 1.0,
            'flow_stress_temperature_coefficient_per_k': 0.0015}
        c['width_model']['zone_step_test'] = {'nozzle_indices': [3, 4], 'level': 0.0,
                                              'hold_s': 20.0, 'fit_windows_s': [20],
                                              'provenance': 'x'}
        s = bd.diagnose(c)['width']['zone_step_test']['series']
        for got, want in zip(s['mechanical_net']['reading_i_units'][5:8],
                             (2.8200355135510957, 3.5396751338670827, 4.269530929841376)):
            self.assertAlmostEqual(got, want, places=9)    # Python 3.10/3.11 sum floats
        self.assertAlmostEqual(s['as_measured_hot']['fits'][0]['time_constant_s'],
                               31.920449390293264, places=9)

    def test_event_that_changes_nothing(self):
        # nozzles already closed, "closed" again: no film or friction change at all (before:
        # the starved start's film term, -5.26 I-units, read as the event's); the thermal
        # terms are within the transient solver's steady drift
        from tests.test_band_lengthwise import TRIBOLOGY
        c = _short(levels=[1, 1, 1, 0, 0, 1, 1, 1])
        c['tribology'] = dict(TRIBOLOGY)
        c['width_model']['flatness_control'] = None
        c['width_model']['local_coupling'] = {
            'provenance': 'x', 'inlet_roll_temperature_weight': 0.5,
            'oil_flow_per_nozzle_m3_s': 3e-9, 'strip_roll_temperature_coupling': 1.0,
            'flow_stress_temperature_coefficient_per_k': 0.0015}
        c['width_model']['events'] = [{'start_s': 0.0, 'duration_s': 20.0,
                                       'nozzle_indices': [3, 4], 'level': 0.0}]
        r = bd.diagnose(c)
        self.assertTrue(any(r['width']['local_state']['starved']))
        ls = r['width']['thermal_events']['events'][0]['local_sources']
        for key in ('at_20_s', 'at_peak'):
            row = ls[key]
            self.assertEqual(row['friction_change'], 0.0)
            self.assertEqual(row['film_i_units'], 0.0)
            for k in ('mechanical_net_i_units', 'mechanical_net_at_weight_0_i_units',
                      'mechanical_net_at_weight_1_i_units', 'as_measured_hot_i_units'):
                self.assertLess(abs(row[k]), 0.01, (key, k))
        self.assertIn('event changes no nozzle level', ls['with_supply_following_valves_reason'])

    def test_loop_reads_nothing_extra_at_the_healthy_reference(self):
        # the loop's readings are deviations from the healthy, fully supplied header: on a
        # healthy start with ample oil the local terms add nothing
        from tests.test_band_lengthwise import TRIBOLOGY
        out = {}
        for inc in (False, True):
            c = _short(include_local_sources=inc)
            c['tribology'] = dict(TRIBOLOGY)
            c['width_model']['local_coupling'] = {
                'provenance': 'x', 'inlet_roll_temperature_weight': 0.5,
                'oil_flow_per_nozzle_m3_s': 1.6667e-4, 'strip_roll_temperature_coupling': 1.0}
            out[inc] = bd.diagnose(c)['width']['flatness_control']['initial']
        # equal up to the transient solver's drift from the steady start (about 0.003 K of
        # surface temperature in 2 s, i.e. a few thousandths of an I-unit)
        for a, b in zip(out[False]['readings_i_units'], out[True]['readings_i_units']):
            if a is not None:
                self.assertLess(abs(a - b), 0.01)


class ChangeBetweenStates(unittest.TestCase):
    """Both states against the healthy-header reference, then subtracted (round nine)."""

    def test_reviewer_step_from_a_partly_closed_start(self):
        # nozzles 3-4 at 0.2, inlet weight 1, no coupling, no oil supply: a 60 s step to 1;
        # 54.71 s when the step was evaluated as if the start were the healthy reference
        from tests.test_band_lengthwise import TRIBOLOGY
        c = _short(levels=[1, 1, 1, 0.2, 0.2, 1, 1, 1])
        c['tribology'] = dict(TRIBOLOGY)
        c['width_model']['flatness_control'] = None
        c['width_model']['local_coupling'] = {'provenance': 'x',
                                              'inlet_roll_temperature_weight': 1.0,
                                              'strip_roll_temperature_coupling': 0.0}
        c['width_model']['zone_step_test'] = {'nozzle_indices': [3, 4], 'level': 1.0,
                                              'hold_s': 60.0, 'fit_windows_s': [60],
                                              'provenance': 'x'}
        f = bd.diagnose(c)['width']['zone_step_test']['series']['mechanical_net']['fits'][0]
        self.assertLess(abs(f['time_constant_s'] / 50.65 - 1), 0.01)

    def test_linear_for_a_small_step_and_second_order_for_a_large_one(self):
        from physicroll import band_local as bl
        from tests.test_band_local import LOCAL, _params
        p = _params(dict(LOCAL, inlet_roll_temperature_weight=1.0,
                         oil_flow_per_nozzle_m3_s=None))
        z = [0.5, 0.6, 0.7]
        d0 = [-20.0, 0.0, 15.0]                    # a start displaced from the reference
        u = [1.0, 1.0, 1.0]

        def fric(start, step):
            return bl.change_between(z, start, [a + step * b for a, b in zip(start, u)],
                                     p, p)['friction_change']
        # identical states: exact zero
        self.assertEqual(fric(d0, 0.0), [0.0] * 3)
        # linear for a small step: twice the step, twice the change
        a, b = fric(d0, 0.01), fric(d0, 0.02)
        for x, y in zip(a, b):
            self.assertAlmostEqual(y / x, 2.0, delta=1e-3)
        # for a large step D the difference from the old evaluation f(D) - f(0) is the
        # curvature times d0 times D (second order): f''(0)*d0*D, from a central difference
        D = 10.0
        new = fric(d0, D)
        old = fric([0.0] * 3, D)
        for i in range(3):
            def f(t):
                return bl.local_changes(z, [t] * 3, p)['friction_change'][i]
            h = 1.0
            fpp = (f(h) - 2 * f(0.0) + f(-h)) / h ** 2
            pred = fpp * d0[i] * D
            got = new[i] - old[i]
            if d0[i] == 0:
                self.assertAlmostEqual(got, 0.0, places=12)
            else:
                self.assertLess(abs(got / pred - 1), 0.25, (i, got, pred))

    def test_flow_stress_and_strip_temperature_terms_are_linear(self):
        from physicroll import band_local as bl
        from tests.test_band_local import LOCAL, _params
        p = _params(dict(LOCAL, strip_roll_temperature_coupling=1.0,
                         oil_flow_per_nozzle_m3_s=None))
        z = [0.5, 0.6, 0.7]
        d0, d1 = [-20.0, 0.0, 15.0], [-12.0, 3.0, 25.0]
        ch = bl.change_between(z, d0, d1, p, p)
        direct = bl.local_changes(z, [b - a for a, b in zip(d0, d1)], p)
        for k in ('flow_stress_change_fraction', 'strip_exit_temperature_change_k',
                  'inlet_temperature_change_k'):
            for x, y in zip(ch[k], direct[k]):
                self.assertAlmostEqual(x, y, places=12)

if __name__ == '__main__':
    unittest.main()
