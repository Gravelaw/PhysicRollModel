"""Full-length roll stack (SPEC23 package 7, ``roll_stack.solve_full_stack``): the two
implementations agree (L9: symmetric inputs reproduce the half model at both feedback levels),
mirror identity (a tilt of +t and -t, a strip offset of +e and -e give mirror-image states),
force and moment balance of every roll, a free work roll with a uniform camber does not turn,
the planner's numbers (p3a/check_full.out, 2 %), the sign and frame conventions, the held
quantities against each other, refusals by name, and the run time of one state at the default
numerics on the demo pass. Refinement and invariance of the cut (L4) are in
tests/test_roll_stack_full_refinement.py (split to keep each module under 50 s).

Set-up of the planner: the demo pass of tests/test_roll_stack.demo_pass (battery-foil case
bite as a linear law, healthy thermal camber made symmetric about the mill centre, flat ground
rolls, bearing and bender centres 2.2 / 2.0 m ASSUMED), screw load 1206.6 kN, housing
stiffness 6e9 N/m (k_side 3e9 N/m per side)."""
import json
import math
import unittest

from physicroll import roll_stack as rs
from tests import run_time
from tests.run_time import Reference
from tests.test_roll_stack import B, GEO, K_KERNEL, LAW, demo_pass, uniform

P_PLANNER = 1206.6e3
K_SIDE = 3e9


def mirror(state, key):
    return list(reversed(state[key]))


class _Demo:
    geo, law, camber, k_p = demo_pass()
    full_camber = staticmethod(lambda x: _Demo.camber(abs(x)))

    @classmethod
    def full(cls, **kw):
        kw.setdefault('feedback_stiffness_per_width_pa', cls.k_p)
        kw.setdefault('work_roll_camber', cls.full_camber)
        kw.setdefault('numerics', uniform(0.02))
        return rs.solve_full_stack(cls.geo, cls.law, **kw)


def slice_balance(state):
    """Force and moment residuals of both rolls (N, N m) from the returned loads."""
    x, dx = state['x_m'], state['dx_m']
    s, it_s, it_k = [], iter(state['strip_line_load_n_m']), iter(state['kiss_line_load_n_m'])
    for f in state['strip']:
        s.append(next(it_s) if f else next(it_k))
    q = state['backup_line_load_n_m']
    jl, jr = state['bending_n_per_chock']
    jb = (jl, jr) if state['bending_reaction'] == 'backup_chock' else (0.0, 0.0)
    rl, rr = state['screw_load_near_side_n'], state['screw_load_far_side_n']
    lj2 = GEO.bending_centre_distance_m / 2
    ls2 = GEO.bearing_centre_distance_m / 2
    wf = math.fsum([(a - b) * d for a, b, d in zip(s, q, dx)] + [jl, jr])
    wm = math.fsum([(a - b) * d * v for a, b, d, v in zip(s, q, dx, x)] + [(jr - jl) * lj2])
    bf = math.fsum([b * d for b, d in zip(q, dx)] + [-rl - jb[0], -rr - jb[1]])
    bm = math.fsum([b * d * v for b, d, v in zip(q, dx, x)]
                   + [(rl + jb[0]) * ls2, -(rr + jb[1]) * ls2])
    return wf, wm, bf, bm


class AgreementWithTheHalfModelTests(unittest.TestCase):
    """L9: the full-length model with symmetric inputs reproduces the half model."""

    def compare(self, k_fb, numerics, layout_slices):
        h = rs.solve_stack(_Demo.geo, _Demo.law, feedback_stiffness_per_width_pa=k_fb,
                           work_roll_camber=_Demo.camber, held=('screw_load', P_PLANNER),
                           numerics=numerics)
        f = _Demo.full(feedback_stiffness_per_width_pa=k_fb, held=('screw_load', P_PLANNER),
                       numerics=numerics)
        self.assertEqual((h['status'], f['status']), ('CONVERGED', 'CONVERGED'))
        m = len(h['x_m'])
        self.assertEqual((m, len(f['x_m'])), layout_slices)
        for i in range(m):                    # the same slices, mirrored on the near side
            self.assertAlmostEqual(f['x_m'][m + i], h['x_m'][i], places=14)
            self.assertAlmostEqual(f['x_m'][m - 1 - i], -h['x_m'][i], places=14)
        gauge = max(max(abs(f['exit_gauge_m'][m + i] - h['exit_gauge_m'][i]),
                        abs(f['exit_gauge_m'][m - 1 - i] - h['exit_gauge_m'][i]))
                    for i in range(m))
        self.assertLess(gauge, 1e-12)                       # measured below 1e-16 m
        self.assertLess(abs(f['kiss_force_n'] / h['kiss_force_n'] - 1), 1e-9)   # 2.3e-13
        self.assertLess(abs(f['kiss_force_near_side_n'] - f['kiss_force_far_side_n'])
                        / h['kiss_force_n'], 1e-9)
        self.assertAlmostEqual(f['kiss_length_near_side_m'] + f['kiss_length_far_side_m'],
                               2 * h['kiss_length_per_side_m'], places=12)
        self.assertLess(abs(f['screw_load_n'] - h['screw_load_n']) / P_PLANNER, 1e-12)
        self.assertLess(abs(f['theta_w_rad']), 1e-15)
        # gauges by position (L7: the same linear interpolation between slice centres)
        half = B / 2
        for x in (0.0, 0.1, 0.3, 0.55, half - 0.025, half - 0.115, half - 0.015):
            for sx in (x, -x):
                self.assertLess(abs(rs.full_gauge_at(f, sx) - rs.gauge_at(h, x)), 1e-12)
        # crown on one operator: centre (interpolation at x = 0) minus 25 mm from the edge
        c_h = rs.gauge_at(h, 0.0) - rs.gauge_at(h, half - 0.025)
        c_f = rs.full_gauge_at(f, 0.0) - rs.full_gauge_at(f, half - 0.025)
        self.assertLess(abs(c_f - c_h), 1e-12)
        ed_f = rs.full_gauge_at(f, -half + 0.115) - rs.full_gauge_at(f, -half + 0.015)
        self.assertLess(abs(ed_f - rs.edge_drop_m(h)), 1e-12)
        # screw positions: the half model's S equals each side's in the full model
        s_n, s_f = rs.full_screw_positions(f, K_SIDE)
        s_h = rs.screw_position_of(h, 2 * K_SIDE)
        self.assertLess(max(abs(s_n - s_h), abs(s_f - s_h)), 1e-15)
        return h, f

    def test_planner_set_up_both_levels(self):
        _, f = self.compare(_Demo.k_p, uniform(0.02), (38, 76))
        self.assertAlmostEqual(f['kiss_force_n'] / 1e3, 54.8329, delta=5e-4)   # planner both
        self.compare(K_KERNEL, uniform(0.02), (38, 76))

    def test_default_layout_both_levels(self):
        self.compare(_Demo.k_p, None, (48, 96))
        self.compare(K_KERNEL, None, (48, 96))

    def test_centre_gauge_base_has_equal_screw_loads(self):
        f = _Demo.full(held=('centre_gauge', None))
        self.assertEqual(f['status'], 'CONVERGED')
        self.assertAlmostEqual(f['centre_gauge_m'], _Demo.law.exit_thickness_m, delta=1e-15)
        self.assertLess(abs(f['screw_load_near_side_n'] - f['screw_load_far_side_n']), 1e-6)


class PlannerNumbersTests(unittest.TestCase):
    """p3a/check_full.out within 2 % (measured: within 0.01 %)."""

    @classmethod
    def setUpClass(cls):
        cls.base = _Demo.full(held=('screw_load', P_PLANNER))
        cls.s0 = rs.full_screw_positions(cls.base, K_SIDE)

    def tilt(self, d):
        return _Demo.full(held=('screw_position', ((self.s0[0] - d / 2, self.s0[1] + d / 2),
                                                   K_SIDE)), start=self.base)

    def test_tilt_plus_10_um(self):
        r = self.tilt(10e-6)
        self.assertEqual(r['status'], 'CONVERGED')
        for got, want in ((r['screw_load_near_side_n'] / 1e3, 609.2),
                          (r['screw_load_far_side_n'] / 1e3, 597.4),
                          (r['kiss_force_near_side_n'] / 1e3, 31.70),
                          (r['kiss_force_far_side_n'] / 1e3, 23.31)):
            self.assertLess(abs(got / want - 1), 0.02)
        iu = rs.i_units(r)
        xs, ws, v = iu['x_m'], iu['weights'], iu['i_units']
        slope = (math.fsum(w * x * u for x, u, w in zip(xs, v, ws))
                 / math.fsum(w * x * x for x, w in zip(xs, ws)))
        self.assertLess(abs(slope / -11.09 - 1), 0.02)
        self.assertLess(abs(v[0] / 151.4 - 1), 0.02)
        self.assertLess(abs(v[-1] / 135.9 - 1), 0.02)
        # zero tilt from the held positions gives the base back
        r0 = self.tilt(0.0)
        self.assertLess(max(abs(a - b) for a, b in zip(r0['exit_gauge_m'],
                                                       self.base['exit_gauge_m'])), 1e-15)

    def test_strip_off_centre(self):
        for e, (kn, kf) in ((0.02, (42.95, 17.64)), (0.05, (72.10, 6.71))):
            r = _Demo.full(strip_centre_m=e, held=('screw_load', P_PLANNER))
            self.assertEqual(r['status'], 'CONVERGED')
            self.assertLess(abs(r['kiss_force_near_side_n'] / 1e3 / kn - 1), 0.02)
            self.assertLess(abs(r['kiss_force_far_side_n'] / 1e3 / kf - 1), 0.02)
            self.assertAlmostEqual(r['screw_load_near_side_n'], P_PLANNER / 2, delta=1e-3)


class MirrorAndSignTests(unittest.TestCase):
    """L4 invariance by reflection; the sign and frame conventions."""

    @classmethod
    def setUpClass(cls):
        cls.base = _Demo.full(held=('centre_gauge', None))
        s0 = rs.full_screw_positions(cls.base, K_SIDE)
        cls.tilts = {d: _Demo.full(held=('screw_position', ((s0[0] - d / 2, s0[1] + d / 2),
                                                            K_SIDE)), start=cls.base)
                     for d in (20e-6, -20e-6)}
        cls.offsets = {e: _Demo.full(strip_centre_m=e, held=('screw_load', P_PLANNER))
                       for e in (0.03, -0.03)}

    def assert_mirrored(self, a, b):
        for st in (a, b):
            self.assertIn(st['status'], rs.CONVERGED_STATUSES)
        scale = max(a['exit_gauge_m'])
        for u, v in zip(a['exit_gauge_m'], mirror(b, 'exit_gauge_m')):
            self.assertLess(abs(u - v) / scale, 1e-9)       # measured 1e-12 at most
        for k1, k2 in (('kiss_force_near_side_n', 'kiss_force_far_side_n'),
                       ('screw_load_near_side_n', 'screw_load_far_side_n'),
                       ('kiss_length_near_side_m', 'kiss_length_far_side_m')):
            ref = max(abs(a[k1]), abs(a[k2]), 1e-30)
            self.assertLess(abs(a[k1] - b[k2]) / ref, 1e-9)
            self.assertLess(abs(a[k2] - b[k1]) / ref, 1e-9)
        self.assertLess(abs(a['exit_wedge_m'] + b['exit_wedge_m']), 1e-9 * a['centre_gauge_m'])
        self.assertLess(abs(a['theta_w_rad'] + b['theta_w_rad']), 1e-9 * abs(a['theta_w_rad'])
                        + 1e-18)

    def test_mirror_identity_of_the_tilt(self):
        self.assert_mirrored(self.tilts[20e-6], self.tilts[-20e-6])

    def test_mirror_identity_of_the_strip_offset(self):
        a, b = self.offsets[0.03], self.offsets[-0.03]
        self.assertAlmostEqual(a['strip_edges_m'][0], -b['strip_edges_m'][1], places=14)
        self.assert_mirrored(a, b)

    def test_positive_tilt_opens_the_far_end(self):
        r = self.tilts[20e-6]
        self.assertGreater(r['exit_wedge_m'], 0.0)              # far edge thicker
        self.assertLess(r['kiss_force_far_side_n'], r['kiss_force_near_side_n'])
        self.assertGreater(r['screw_load_near_side_n'], r['screw_load_far_side_n'])
        iu = rs.i_units(r)['i_units']
        self.assertLess(iu[-1], iu[0])                         # far edge fibre shorter
        s_n, s_f = rs.full_screw_positions(r, K_SIDE)
        b_n, b_f = rs.full_screw_positions(self.base, K_SIDE)
        self.assertAlmostEqual((s_f - s_n) - (b_f - b_n), 20e-6, delta=1e-12)

    def test_positive_offset_moves_the_strip_to_the_far_side(self):
        r = self.offsets[0.03]
        self.assertAlmostEqual(r['strip_centre_m'], 0.03, places=15)
        self.assertAlmostEqual(r['strip_edges_m'][1], 0.03 + B / 2, places=14)
        self.assertGreater(r['kiss_force_near_side_n'], r['kiss_force_far_side_n'])
        self.assertAlmostEqual(math.fsum(d for d, f in zip(r['dx_m'], r['strip']) if f), B,
                               places=13)

    def test_entry_wedge_sign(self):
        w = _Demo.full(held=('centre_gauge', None), entry_deviation_m=lambda x: 1e-6 * x / B)
        self.assertEqual(w['status'], 'CONVERGED')
        self.assertGreater(w['exit_wedge_m'], 0.0)
        self.assertGreater(w['entry_deviation_m'][-1], w['entry_deviation_m'][0])


class BalanceAndHeldTests(unittest.TestCase):
    def test_balance_of_every_roll(self):
        for react in ('housing', 'backup_chock'):
            geo = rs.StackGeometry(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, 210e9, 0.3,
                                   bending_reaction=react)
            r = rs.solve_full_stack(geo, _Demo.law, strip_centre_m=0.04,
                                    feedback_stiffness_per_width_pa=_Demo.k_p,
                                    work_roll_camber=_Demo.full_camber,
                                    bending_n_per_chock=(30e3, 50e3),
                                    held=('screw_load', (650e3, 600e3)), numerics=uniform(0.02))
            self.assertIn(r['status'], rs.CONVERGED_STATUSES)
            wf, wm, bf, bm = slice_balance(r)
            p = r['screw_load_n']
            for v in (wf, bf):
                self.assertLess(abs(v) / p, 1e-9)
            for v in (wm, bm):
                self.assertLess(abs(v) / (p * 1.1), 1e-9)
            self.assertEqual(r['bending_n_per_chock'], [30e3, 50e3])
            json.dumps(r, allow_nan=False)

    def test_free_work_roll_with_uniform_camber_does_not_turn(self):
        r = rs.solve_full_stack(GEO, LAW, work_roll_camber=lambda x: 5e-6,
                                held=('screw_load', 1.15e6), numerics=uniform(0.04))
        self.assertEqual(r['status'], 'CONVERGED')
        self.assertLess(abs(r['theta_w_rad']), 1e-15)
        self.assertLess(abs(r['rigid_body']['backup_roll_rotation_rad']), 1e-15)

    def test_three_held_quantities_reproduce_one_state(self):
        a = _Demo.full(strip_centre_m=0.02, held=('centre_gauge', None))
        s = rs.full_screw_positions(a, K_SIDE)
        b = _Demo.full(strip_centre_m=0.02, held=('screw_position', (s, K_SIDE)), start=a)
        c = _Demo.full(strip_centre_m=0.02, held=('screw_load', (a['screw_load_near_side_n'],
                                                                 a['screw_load_far_side_n'])))
        for r in (b, c):
            self.assertIn(r['status'], rs.CONVERGED_STATUSES)
            self.assertLess(max(abs(u - v) for u, v in zip(r['exit_gauge_m'],
                                                           a['exit_gauge_m'])), 1e-9 * 30e-6)
            self.assertLess(abs(r['kiss_force_n'] / a['kiss_force_n'] - 1), 1e-9)


class RefusalAndBudgetTests(unittest.TestCase):
    def test_strip_leaving_the_barrel_is_refused_by_name(self):
        for e in (0.13, -0.13):           # backup barrel 1.45 m: half 0.725 < 0.13 + 0.6
            with self.assertRaises(ValueError) as cm:
                rs.solve_full_stack(GEO, LAW, strip_centre_m=e, numerics=uniform(0.04))
            self.assertIn('strip_centre_m: a strip edge leaves the roll barrel', str(cm.exception))
        r = rs.solve_full_stack(GEO, LAW, strip_centre_m=0.125, held=('screw_load', 1.15e6),
                                numerics=uniform(0.04))
        self.assertIn(r['status'], rs.SOLVER_STATUSES)
        self.assertAlmostEqual(r['strip_edges_m'][1], 0.725, places=12)

    def test_other_refusals(self):
        cases = ((dict(held=('screw_load', (1e5, -1.0))), 'held screw_load[far] must be > 0'),
                 (dict(held=('screw_position', ((1.0,), 3e9))), 'held screw_position_m must be'),
                 (dict(held=('screw_position', ((0.0, 0.0), 0.0))), 'side_stiffness_n_m'),
                 (dict(held=('gap', 1.0)), 'held must be'),
                 (dict(bending_n_per_chock=(1.0, 2.0, 3.0)), 'bending_n_per_chock must be'))
        for kw, text in cases:
            with self.assertRaises(ValueError) as cm:
                rs.solve_full_stack(GEO, LAW, numerics=uniform(0.04), **kw)
            self.assertIn(text, str(cm.exception))
        half = rs.solve_stack(GEO, LAW, numerics=uniform(0.04))
        with self.assertRaises(ValueError) as cm:
            rs.solve_full_stack(GEO, LAW, numerics=uniform(0.04), start=half)
        self.assertIn('earlier result of solve_full_stack', str(cm.exception))

    def test_one_state_below_3_s_at_the_default_numerics(self):
        with Reference('one full stack state, default numerics') as ref:
            r = _Demo.full(numerics=None, strip_centre_m=0.02, held=('centre_gauge', None))
        self.assertIn(r['status'], rs.CONVERGED_STATUSES)
        self.assertEqual(len(r['x_m']), 96)
        # measured 1.2-1.4 s (record: the limit was 3 s); a ratio to a reference workload
        run_time.check(self, 'one full stack state, default numerics', ref.record())


if __name__ == '__main__':
    unittest.main()
