"""What the engine takes from the half-space roll-gap model does not depend on the machine.

The half-space solve stops at a tolerance, so two C libraries whose ``math.log`` differs by one
unit in the last place give forces that agree to about 2e-11 and sensitivities that agree to
about 1e-8 (a Windows run of the product survey differed from the stored Linux result by
2.5e-11 in one force). The engine takes the nominal values at 8 significant digits and the
sensitivities at 5 (``halfspace_bite.engine_values``), so a stored result is the same on every
machine. Here: the rounding itself, and the two battery-foil cells of the survey that the
half-space model solves, made twice with a logarithm that is off by one unit in the last place.
Two cell matrices, about 20 s.
"""
import json
import math
import unittest

from physicroll import band_survey as bs
from physicroll import halfspace_bite as hb
from physicroll.chatter import BiteResponse


class _OffByOneUlp:
    """``math`` with a logarithm one unit in the last place off, alternately up and down."""

    def __init__(self):
        self.calls = 0

    def __getattr__(self, name):
        return getattr(math, name)

    def log(self, x):
        self.calls += 1
        v = math.log(x)
        return math.nextafter(v, math.inf if self.calls % 2 else -math.inf)


class Digits(unittest.TestCase):
    def test_to_digits(self):
        self.assertEqual(hb.to_digits(8377181.074563651, 8), 8377181.1)
        self.assertEqual(hb.to_digits(-1.2345678e-10, 5), -1.2346e-10)
        self.assertEqual(hb.to_digits(0.0, 5), 0.0)
        self.assertEqual(hb.to_digits(3, 5), 3)
        self.assertIs(hb.to_digits(True, 5), True)
        self.assertTrue(math.isinf(hb.to_digits(math.inf, 5)))
        self.assertIsNone(hb.to_digits(None, 5))

    def test_engine_values_round_by_kind_and_keep_the_gauges(self):
        r = BiteResponse(
            separating_force_n=12345678.912345, forward_slip_fraction=0.123456789123,
            contact_length_m=0.00123456789123, contact_radius_ratio=1.23456789123,
            entry_thickness_m=1.58e-05, exit_thickness_m=9.999999999999999e-06,
            dforce_dexit_thickness_n_m=-1.23456789e12, dforce_dentry_thickness_n_m=9.87654321e11,
            dforce_dentry_tension_m2=-0.0123456789, dforce_dexit_tension_m2=-0.0987654321,
            dslip_dexit_thickness_per_m=1234.56789, dslip_dentry_thickness_per_m=-9876.54321,
            dslip_dentry_tension_per_pa=1.23456789e-9, dslip_dexit_tension_per_pa=-9.87654321e-9,
            source='supplied', flags=('X',))
        state = {'solution': object(), 'result': {'force_per_width_n_m': 1.23456789123},
                 'extra': {'dforce_dfriction_n': 1.23456789e8,
                           'torque_per_work_roll_nm': 1234.56789123,
                           'slip_dissipation_both_interfaces_over_roll_speed_n': 9.87654321987,
                           'zone_structure': 'ABEF', 'perturbed_solves': {'h': 2}}}
        out, st = hb.engine_values(r, state)
        self.assertEqual(out.separating_force_n, 12345679.0)
        self.assertEqual(out.forward_slip_fraction, 0.12345679)
        self.assertEqual(out.contact_length_m, 0.0012345679)
        self.assertEqual(out.dforce_dexit_thickness_n_m, -1.2346e12)
        self.assertEqual(out.dslip_dexit_tension_per_pa, -9.8765e-9)
        self.assertEqual(out.entry_thickness_m, 1.58e-05)
        self.assertEqual(out.exit_thickness_m, 9.999999999999999e-06)
        self.assertEqual(out.flags, ('X',))
        self.assertEqual(st['extra']['dforce_dfriction_n'], 1.2346e8)
        self.assertEqual(st['extra']['torque_per_work_roll_nm'], 1234.5679)
        self.assertEqual(st['extra']['slip_dissipation_both_interfaces_over_roll_speed_n'],
                         9.8765432)
        self.assertEqual(st['extra']['zone_structure'], 'ABEF')
        self.assertEqual(st['extra']['perturbed_solves'], {'h': 2})
        self.assertIs(st['solution'], state['solution'])
        self.assertEqual(st['result'], state['result'])
        # the state handed in is not changed
        self.assertEqual(state['extra']['dforce_dfriction_n'], 1.23456789e8)


class SurveyCellsOnAnotherMachine(unittest.TestCase):
    def _matrix(self):
        return json.dumps(bs.battery_grade_matrix({k: bs._Mill(k) for k in bs.MILLS}),
                          sort_keys=True)

    def test_a_logarithm_off_by_one_ulp_changes_no_stored_value(self):
        ref = self._matrix()
        cells = json.loads(ref)['cells']
        self.assertEqual(sum(1 for c in cells if c.get('bite_model') == 'reduced_half_space'), 12)
        other = _OffByOneUlp()
        hb.math = other
        try:
            again = self._matrix()
        finally:
            hb.math = math
        self.assertGreater(other.calls, 100)      # the half-space model did run on it
        self.assertEqual(again, ref)


if __name__ == '__main__':
    unittest.main()
