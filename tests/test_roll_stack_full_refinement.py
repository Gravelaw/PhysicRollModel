"""Full-length roll stack (SPEC23 package 7), refinement and invariance of the cut (L4), split
from tests/test_roll_stack_full.py to keep each module under 50 s. The demo pass of the planner
(tests/test_roll_stack.demo_pass, pointwise level), base state at the case exit gauge with equal
screw loads, then a tilt with the base screw positions held (k_side 3e9 N/m). Tolerances are the
measured ones: with a tilt of 10 um on the centred strip, 20 mm against 10 mm uniform slices
differ by 0.94 % (near) and 1.04 % (far) in the kiss per side (the brief's 2 %); with the strip
20 mm off centre and a tilt of 10 um the 20 mm layout is 2.0 % (near) and 1.3 % (far) off the
10 mm layout, the default layout (10 mm in the last 60 mm of the strip and outside it) 0.07 %
and 0.09 %."""
import unittest

from physicroll import roll_stack as rs
from tests.test_roll_stack import uniform
from tests.test_roll_stack_full import K_SIDE, _Demo

KEYS = ('kiss_force_near_side_n', 'kiss_force_far_side_n')


def tilted(numerics, offset, d):
    base = _Demo.full(strip_centre_m=offset, held=('centre_gauge', None), numerics=numerics)
    s0 = rs.full_screw_positions(base, K_SIDE)
    return _Demo.full(strip_centre_m=offset, numerics=numerics, start=base,
                      held=('screw_position', ((s0[0] - d / 2, s0[1] + d / 2), K_SIDE)))


def rel(a, b, k):
    return abs(a[k] / b[k] - 1)


class RefinementTests(unittest.TestCase):
    def test_tilt_20_mm_against_10_mm(self):
        coarse, fine = tilted(uniform(0.02), 0.0, 10e-6), tilted(uniform(0.01), 0.0, 10e-6)
        for r in (coarse, fine):
            self.assertIn(r['status'], rs.CONVERGED_STATUSES)
        for k in KEYS:
            self.assertLess(rel(coarse, fine, k), 0.02)          # measured 0.94 / 1.04 %
        self.assertGreater(fine['kiss_force_near_side_n'], fine['kiss_force_far_side_n'])

    def test_off_centre_with_tilt_and_invariance_of_the_cut(self):
        fine = tilted(uniform(0.01), 0.02, 10e-6)
        dflt = tilted(None, 0.02, 10e-6)
        coarse = tilted(uniform(0.02), 0.02, 10e-6)
        cut = tilted(uniform(0.016, 0.012), 0.02, 10e-6)
        for r in (fine, dflt, coarse, cut):
            self.assertIn(r['status'], rs.CONVERGED_STATUSES)
        for k in KEYS:
            self.assertLess(rel(dflt, fine, k), 3e-3)            # measured 0.07 / 0.09 %
            self.assertLess(rel(coarse, fine, k), 0.025)         # measured 2.0 / 1.3 %
            self.assertLess(rel(cut, fine, k), 0.015)            # measured 0.9 / 1.0 %
        for x in (-0.4, -0.1, 0.2, 0.5):                         # measured 8e-6 at most
            for r in (cut, dflt):
                self.assertLess(abs(rs.full_gauge_at(r, x) / rs.full_gauge_at(fine, x) - 1),
                                1e-4)
        # the strip edges are breakpoints in every layout (L4: the cut never moves an edge)
        for r in (fine, dflt, coarse, cut):
            self.assertAlmostEqual(sum(d for d, f in zip(r['dx_m'], r['strip']) if f),
                                   _Demo.law.width_m, places=12)
            self.assertAlmostEqual(r['strip_edges_m'][0], 0.02 - _Demo.law.width_m / 2,
                                   places=14)


if __name__ == '__main__':
    unittest.main()
