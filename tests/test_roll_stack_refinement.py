"""Roll stack solver (SPEC23 package 2), the slower checks: the demo pins of the kiss (onset
table, widths, kiss off), refinement (L4: the answer converges as slices are halved; the
tolerances are the measured ones), invariance (L4: the same stack cut into different slices
gives the same answer at the same positions), the default layout against a 5 mm layout on the
demo pass of package 3, and the damped restart on the P3-MAS83 geometry. Split from
tests/test_roll_stack.py to keep each module under 50 s."""
import math
import unittest

from physicroll import roll_stack as rs
from tests.test_roll_stack import (A, B, GEO, H0, H_IN, LAW, LOAD, P_REF, Q, demo_pass,
                                   uniform)

TF = 9806.65                      # N per tonne-force
E_ROLL = 210e9


def law_at(h, width=B):
    return rs.StripLaw(width, h, max(H_IN, 2 * h), P_REF, Q, 0.0, A)


class DemoPinTests(unittest.TestCase):
    """Flat rolls, screw load p_ref*B, no feedback, uniform 10 mm (p3a/check_demo.out)."""

    def solve(self, law=LAW, **kw):
        kw.setdefault('held', ('screw_load', P_REF * law.width_m))
        r = rs.solve_stack(GEO, law, numerics=uniform(0.01), **kw)
        self.assertEqual(r['status'], 'CONVERGED')
        self.assertLessEqual(r['residual'], 1e-7)
        return r

    def test_kiss_at_the_demo_load(self):
        r = self.solve()
        self.assertAlmostEqual(r['kiss_force_n'] / 1e3, 164.8, delta=0.05)
        self.assertAlmostEqual(100 * r['kiss_force_n'] / r['screw_load_n'], 14.33, delta=0.005)
        self.assertAlmostEqual(r['kiss_length_per_side_m'], 0.150, places=12)
        self.assertAlmostEqual(r['centre_gauge_m'] * 1e6, 34.715, delta=5e-4)
        self.assertIn('ROLL_KISS_ACTIVE', r['flags'])
        off = self.solve(kiss=False)
        self.assertAlmostEqual(off['centre_gauge_m'] * 1e6, 34.369, delta=5e-4)
        self.assertAlmostEqual(rs.crown_m(off) * 1e6, 15.111, delta=5e-4)
        self.assertEqual(off['kiss_force_n'], 0.0)

    def test_onset_table_and_widths(self):
        table = {15e-6: 223.4, 30e-6: 164.8, 50e-6: 94.5, 70e-6: 39.1, 90e-6: 3.4, 110e-6: 0.0}
        for h, kn in table.items():
            r = self.solve(law_at(h))
            self.assertAlmostEqual(r['kiss_force_n'] / 1e3, kn, delta=0.05)
        for w, pct in ((1.0, 24.06), (1.3, 8.74), (1.4, 3.27)):
            r = self.solve(law_at(H0, w))
            self.assertAlmostEqual(100 * r['kiss_force_n'] / r['screw_load_n'], pct, delta=0.005)


class RefinementInvarianceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {sw: rs.solve_stack(GEO, LAW, held=LOAD, numerics=uniform(sw))
                    for sw in (0.04, 0.02, 0.01, 0.005)}

    def test_refinement(self):
        pins = {0.04: (167.333, 7.266), 0.02: (165.784, 4.352), 0.01: (164.827, 4.116),
                0.005: (164.657, 4.127)}
        for sw, (kn, ed) in pins.items():
            r = self.runs[sw]
            self.assertEqual(r['status'], 'CONVERGED')
            self.assertAlmostEqual(r['kiss_force_n'] / 1e3, kn, delta=5e-4)
            self.assertAlmostEqual(rs.edge_drop_m(r) * 1e6, ed, delta=5e-4)
        ref = self.runs[0.005]
        kiss = lambda sw: self.runs[sw]['kiss_force_n'] / ref['kiss_force_n'] - 1
        ed = lambda sw: rs.edge_drop_m(self.runs[sw]) / rs.edge_drop_m(ref) - 1
        self.assertLess(abs(kiss(0.01)), 2e-3)          # measured +1.0e-3
        self.assertLess(abs(kiss(0.02)), 1e-2)          # measured +6.9e-3
        self.assertLess(abs(ed(0.01)), 1e-2)            # measured -2.7e-3
        # the centre gauge is held by the load and the kiss: 34.7148-34.7155 um at all four
        for r in self.runs.values():
            self.assertAlmostEqual(r['centre_gauge_m'] / ref['centre_gauge_m'], 1.0, delta=5e-5)

    def test_invariance_of_the_cut(self):
        base = self.runs[0.01]
        for strip_sw, over_sw, kn in ((0.007, 0.013, 164.766), (0.012, 0.005, 165.029)):
            r = rs.solve_stack(GEO, LAW, held=LOAD, numerics=uniform(strip_sw, over_sw))
            self.assertEqual(r['status'], 'CONVERGED')
            self.assertAlmostEqual(r['kiss_force_n'] / 1e3, kn, delta=5e-4)
            self.assertLess(abs(r['kiss_force_n'] / base['kiss_force_n'] - 1), 2e-3)
            for x in (0.30, 0.55):                       # measured 2.2e-4 at most
                self.assertLess(abs(rs.gauge_at(r, x) / rs.gauge_at(base, x) - 1), 3e-4)
            self.assertLess(abs(rs.crown_m(r) / rs.crown_m(base) - 1), 1e-2)   # 4.3e-3
            self.assertAlmostEqual(math.fsum(r['dx_m'][:sum(r['strip'])]), B / 2, places=14)

    def test_default_layout_against_5_mm_on_the_demo_pass(self):
        geo, law, camber, k_p = demo_pass()
        kw = dict(feedback_stiffness_per_width_pa=k_p, work_roll_camber=camber)
        fine = rs.solve_stack(geo, law, numerics=uniform(0.005), **kw)
        dflt = rs.solve_stack(geo, law, **kw)
        for r in (fine, dflt):
            self.assertEqual(r['status'], 'CONVERGED')
            self.assertEqual(r['range_status'], 'INSIDE')
        self.assertEqual(len(dflt['x_m']), 48)
        self.assertAlmostEqual(fine['kiss_force_n'] / 1e3, 54.049, delta=5e-4)
        self.assertAlmostEqual(dflt['kiss_force_n'] / 1e3, 54.429, delta=5e-4)
        for f in (lambda r: r['kiss_force_n'], rs.crown_m, rs.edge_drop_m):
            self.assertLess(abs(f(dflt) / f(fine) - 1), 0.02)   # +0.70 / -1.63 / +0.84 %


class DampedRestartTests(unittest.TestCase):
    def test_p3_mas83_geometry_at_minus_40_tf(self):
        # P3-MAS83 [FT p.852] geometry through the solver as in p3a/bench.py: camber for a flat
        # strip at zero bending 154.1979 um on radius (found by bisection with this solver)
        p = 300 * TF
        geo = rs.StackGeometry(0.27, 0.635, 1.683, 1.683, 2.184, 2.123, E_ROLL, 0.3)
        law = rs.StripLaw(1.1, 15e-6, 30e-6, p / 1.1, p / 1.1 / 15e-6, 0.0, 2e-3)
        r = rs.solve_stack(geo, law, work_roll_camber=lambda x: 154.1979e-6 * (
            1 - (x / 0.8415) ** 2), bending_n_per_chock=-40 * TF / 2, held=('screw_load', p),
            numerics=uniform(0.01))
        self.assertEqual(r['status'], 'CONVERGED_WITH_DAMPED_STEPS')
        self.assertIn('STACK_CONVERGED_WITH_DAMPED_STEPS', r['flags'])
        self.assertEqual(r['iterations'], 37)
        self.assertAlmostEqual(100 * r['kiss_force_n'] / r['screw_load_n'], 35.50, delta=0.005)
        self.assertLessEqual(r['residual'], 1e-7)


if __name__ == '__main__':
    unittest.main()
