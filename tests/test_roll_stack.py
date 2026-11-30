"""Roll stack solver with the roll kiss (SPEC23 package 2), the fast checks: building blocks
against brute force and closed forms, validation and the slice layout, the cosine transfer of
the repository against the stack in the rigid-beam limit (L9), the entry-profile transfer, the
three held quantities against each other, identity, floors, frames, tangent, statuses, the
profile helpers and the run time. The slower refinement, invariance, demo pins and the cycling
benchmark are in tests/test_roll_stack_refinement.py.

Demo mill (ASSUMED): work roll 0.27 m, backup 0.75 m, barrels 1.5 / 1.45 m, bearing centres
2.2 m, bender centres 2.0 m; linear law p_ref 958.6e3 N/m, Q 7.389e10 Pa, a 1.19e-3 m, h 30 um,
strip 1.2 m (the battery-foil case pass, rounded as in SPEC23)."""
import json
import math
from pathlib import Path
import unittest
from unittest import mock

from physicroll import roll_stack as rs
from physicroll.strip_shape import roll_line_compliance_m2_n
from tests import run_time
from tests.run_time import Reference

ROOT = Path(__file__).resolve().parents[1]
E, NU = 210e9, 0.3
P_REF, Q, A, H0, H_IN, B = 958.6e3, 7.389e10, 1.19e-3, 30e-6, 50e-6, 1.2
K_POINTWISE, K_KERNEL = 1.472e13, 1.5e12
GEO = rs.StackGeometry(0.27, 0.75, 1.5, 1.45, 2.2, 2.0, E, NU)
LAW = rs.StripLaw(B, H0, H_IN, P_REF, Q, 0.0, A)
LOAD = ('screw_load', P_REF * B)


def uniform(sw, overhang=None, **kw):
    """A uniform layout (no edge zone): strip ``sw``, overhang ``overhang`` (default ``sw``)."""
    return rs.StackNumerics(body_slice_m=sw, edge_zone_m=0.0, edge_slice_m=sw,
                            overhang_slice_m=overhang or sw, **kw)


def parabola(amp, half=0.75):
    return lambda x: amp * (1.0 - (x / half) ** 2)


CAM20 = parabola(20e-6)


def nearest(xs, x0):
    """Index of the slice centre nearest ``x0``; a tie within 1e-9 m takes the lower x."""
    best = min(abs(v - x0) for v in xs)
    return min(i for i, v in enumerate(xs) if abs(v - x0) <= best + 1e-9)


def rel_max(a, b, scale):
    return max(abs(u - v) for u, v in zip(a, b)) / scale


def demo_pass():
    """The demo pass of SPEC23 package 3 from the committed battery-foil artifact: the case
    bite as a linear law, the healthy thermal camber (symmetric part about the strip centre),
    flat ground rolls, backup barrel 1.5 m, the pointwise feedback stiffness."""
    art = json.loads((ROOT / 'artifacts' / 'band_diagnosis' / 'battery-foil-demo.result.json')
                     .read_text(encoding='utf-8'))
    bite, p = art['bite'], art['inputs']['pass']
    w = p['width_m']
    law = rs.StripLaw(w, p['exit_thickness_m'], p['entry_thickness_m'],
                      bite['separating_force_n'] / w, bite['strip_modulus_n_m'] / w, 0.0,
                      bite['contact_length_m'] / 2.0)
    th = art['width']['thermal_steady']
    z, g, c0 = th['z_m'], th['healthy_radius_growth_m'], th['strip_centre_m']
    xs = [v - c0 for v in z]

    def f(x):
        if x <= xs[0]:
            return g[0]
        for x0, x1, y0, y1 in zip(xs, xs[1:], g, g[1:]):
            if x <= x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return g[-1]

    def camber(x):
        return 0.5 * (f(x) + f(-x))
    k_p = -bite['dforce_dexit_tension_m2'] / w * 70e9 * 1.0 / p['exit_thickness_m']
    geo = rs.StackGeometry(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, E, NU)
    return geo, law, camber, k_p


class BuildingBlockTests(unittest.TestCase):
    def test_kernel_against_brute_force_and_two_dimensional_limit(self):
        a, d = 1.2e-3, 0.27 / math.e

        def brute(s1, s2, n=400):
            tot = []
            for i in range(n):
                xi = -a + (i + 0.5) * 2 * a / n
                for j in range(n):
                    z = s1 + (j + 0.5) * (s2 - s1) / n
                    tot.append(1 / math.hypot(xi, z) - 1 / math.hypot(z, d))
            return ((1 - NU ** 2) / (math.pi * E) * math.fsum(tot) * (2 * a / n)
                    * ((s2 - s1) / n) / (2 * a))
        for s1, s2 in ((0.005, 0.015), (0.045, 0.055), (0.195, 0.205)):
            ratio = rs.patch_kernel(a, d, s1, s2, E, NU) / brute(s1, s2)
            self.assertAlmostEqual(ratio, 1.0, delta=1e-6)        # 1.0000009 measured
        dx = 0.005
        tot = math.fsum(rs.patch_kernel(a, d, k * dx - dx / 2, k * dx + dx / 2, E, NU)
                        for k in range(-4000, 4001))
        c = 2 * (1 - NU ** 2) / (math.pi * E)
        self.assertAlmostEqual(tot / (c * (math.log(d / a) + 1)), 1.0, delta=1e-5)

    def test_demo_magnitudes(self):
        d = 0.27 / math.e
        dx = 0.005
        tot = math.fsum(rs.patch_kernel(A, d, k * dx - dx / 2, k * dx + dx / 2, E, NU)
                        for k in range(-4000, 4001))
        self.assertAlmostEqual(P_REF * tot / 14.34e-6, 1.0, delta=1e-3)
        dl, dd = rs.wr_bur_approach(P_REF * 1.2 / 1.45, 0.27, 0.75, E, NU)
        self.assertAlmostEqual(dl / 31.5e-6, 1.0, delta=2e-3)    # 31.54 um (printed 31.5)
        self.assertAlmostEqual(1 / dd / 2.703e10, 1.0, delta=1e-3)
        ei = E * math.pi * 0.27 ** 4 / 64
        self.assertAlmostEqual((4 * ei * dd) ** 0.25 / 0.300, 1.0, delta=1e-3)
        self.assertEqual(rs.wr_bur_approach(0.0, 0.27, 0.75, E, NU), (0.0, None))
        # the derivative is the derivative of the approach (finite difference)
        q = 5e5
        fd = (rs.wr_bur_approach(q * 1.0001, 0.27, 0.75, E, NU)[0]
              - rs.wr_bur_approach(q * 0.9999, 0.27, 0.75, E, NU)[0]) / (2e-4 * q)
        self.assertAlmostEqual(fd / rs.wr_bur_approach(q, 0.27, 0.75, E, NU)[1], 1.0, delta=1e-7)

    def test_cantilever_sum_converges_to_the_uniform_load_closed_form(self):
        dw = 0.27
        ei = E * math.pi * dw ** 4 / 64
        sh = (4 / 3) / (E / (2 * (1 + NU)) * math.pi * dw ** 2 / 4)
        span, w = 0.75, 1.0

        def closed(x):
            return (w * x * x * (6 * span ** 2 - 4 * span * x + x * x) / (24 * ei)
                    + sh * w * (span * x - x * x / 2))
        errs = {}
        for n in (8, 16, 32, 64):
            dx = span / n
            centres = [(k + 0.5) * dx for k in range(n)]
            for x in (span / 2, span):
                v = math.fsum(rs.cantilever_influence(x, xj, ei, sh) * w * dx for xj in centres)
                errs.setdefault(x, []).append(abs(v / closed(x) - 1))
        for x, e in errs.items():
            for coarse, fine in zip(e, e[1:]):
                self.assertAlmostEqual(coarse / fine, 4.0, delta=0.2)     # order 2
            self.assertLess(e[-1], 1e-4)

    def test_hertz_half_width_and_even_quadratic(self):
        b = rs.hertz_half_width_m(1e5, 0.27, E, NU)
        self.assertAlmostEqual(b, math.sqrt(4 * 1e5 * 0.135 * (1 - NU ** 2) / (math.pi * E)))
        w1, w2 = rs.even_quadratic_weights(0.01, 0.03)
        self.assertAlmostEqual(w1 * (1 + 0.01 ** 2) + w2 * (1 + 0.03 ** 2), 1.0, places=12)


class ValidationAndLayoutTests(unittest.TestCase):
    def bad(self, text, **kw):
        with self.assertRaises(ValueError) as cm:
            rs.solve_stack(kw.pop('geo', GEO), kw.pop('law', LAW), **kw)
        self.assertIn(text, str(cm.exception))

    def test_refusals_name_the_key(self):
        g = GEO.__dict__
        geo = lambda **c: rs.StackGeometry(**{**g, **c})
        law = lambda **c: rs.StripLaw(**{**LAW.__dict__, **c})
        self.bad('work_roll_diameter_m', geo=geo(work_roll_diameter_m=0.0))
        self.bad('backup_roll_diameter_m', geo=geo(backup_roll_diameter_m=2.5))
        self.bad('backup_barrel_length_m', geo=geo(backup_barrel_length_m=0.0))
        self.bad('bearing centres must lie outside', geo=geo(bearing_centre_distance_m=1.4))
        self.bad('bending centres must lie outside', geo=geo(bending_centre_distance_m=1.4))
        self.bad('youngs_modulus_pa', geo=geo(youngs_modulus_pa=1e9))
        self.bad('poisson_ratio', geo=geo(poisson_ratio=0.5))
        self.bad('bending_reaction', geo=geo(bending_reaction='cylinder'))
        self.bad('wider than a roll barrel', law=law(width_m=1.46))
        self.bad('exit_thickness_m must be below', law=law(entry_thickness_m=H0))
        self.bad('force_per_width_n_m', law=law(force_per_width_n_m=0.0))
        self.bad('not a bite', law=law(stiffness_per_width_pa=0.0))
        self.bad('bite_half_length_m', law=law(bite_half_length_m=0.06))
        self.bad('feedback_stiffness_per_width_pa', feedback_stiffness_per_width_pa=-1.0)
        self.bad('feedback_stiffness_per_width_pa', feedback_stiffness_per_width_pa=2e16)
        self.bad('housing_stiffness_n_m', held=('screw_position', (0.0, 0.0)))
        self.bad('screw_load', held=('screw_load', 0.0))
        self.bad('held must be', held=('gauge', 1.0))
        self.bad('body_slice_m', numerics=rs.StackNumerics(body_slice_m=5e-4))
        self.bad('overhang_slice_m', numerics=rs.StackNumerics(overhang_slice_m=0.2))
        self.bad('max_iterations', numerics=rs.StackNumerics(max_iterations=0))
        self.bad('edge_zone_m must be below', numerics=rs.StackNumerics(edge_zone_m=0.6))
        self.bad('at least 4 are needed', numerics=uniform(0.1, 0.01),
                 law=law(width_m=0.6))                                   # 3 strip slices
        self.bad('outside the strip', numerics=uniform(0.02, 0.1),
                 geo=geo(work_barrel_length_m=1.25, backup_barrel_length_m=1.25))
        self.bad('work_roll_camber', work_roll_camber={'x_m': [0.0, 0.0],
                                                       'radius_deviation_m': [0.0, 1e-6]})
        self.bad('work_roll_camber', work_roll_camber=lambda x: float('nan'))
        self.bad('same slice layout', start=rs.solve_stack(GEO, LAW, held=LOAD),
                 numerics=uniform(0.02))
        with self.assertRaises(ValueError):
            rs.screw_position_of({'bearing_axis_position_m': 0.0, 'screw_load_n': 1.0}, 0.0)

    def test_zero_inputs_that_are_handled(self):
        # L1: zero feedback, zero bending, zero entry stiffness, zero Poisson ratio, no edge
        # zone are stated branches, not refusals
        geo = rs.StackGeometry(**{**GEO.__dict__, 'poisson_ratio': 0.0})
        r = rs.solve_stack(geo, LAW, held=LOAD, numerics=rs.StackNumerics(edge_zone_m=0.0))
        self.assertEqual(r['status'], 'CONVERGED')

    def test_slices_end_on_the_physical_edges(self):
        for nm in (rs.StackNumerics(), uniform(0.007, 0.013), uniform(0.04)):
            lay = rs.slices(GEO, LAW, nm)
            edges = lay['edges_m']
            for edge in (0.0, B / 2, 1.45 / 2, 1.5 / 2):
                self.assertIn(edge, edges)
            ns = sum(lay['strip'])
            self.assertAlmostEqual(math.fsum(lay['dx_m'][:ns]), B / 2, places=14)
            self.assertTrue(all(lay['strip'][:ns]) and not any(lay['strip'][ns:]))
            npos = sum(lay['contact_possible'])
            self.assertAlmostEqual(edges[npos], 1.45 / 2, places=14)
        lay = rs.slices(GEO, LAW)
        self.assertIn(B / 2 - 0.06, lay['edges_m'])
        self.assertEqual(len(lay['x_m']), 49)       # 27 + 6 strip, 13 + 3 overhang


class ClosedFormTests(unittest.TestCase):
    """L9: the stack with rigid beams and an open gap against the repository's transfer."""

    def test_cosine_camber_transfer(self):
        amp, lam = 0.05e-6, 0.1
        c = roll_line_compliance_m2_n(lam, A, E, NU)
        worst = {}
        for k_fb in (0.0, K_KERNEL, K_POINTWISE):
            closed = 1.0 / (1.0 + 2.0 * c * (Q + k_fb))
            for sw, tol_x, tol_c in ((0.02, 6e-3, None), (0.01, 3e-3, 3e-3),
                                     (0.005, 3e-3, 3e-3)):
                kw = dict(feedback_stiffness_per_width_pa=k_fb, kiss=False, rigid_beams=True,
                          held=LOAD, numerics=uniform(sw))
                b0 = rs.solve_stack(GEO, LAW, **kw)
                b1 = rs.solve_stack(GEO, LAW, work_roll_camber=lambda x: amp * math.cos(
                    2 * math.pi * x / lam), **kw)
                self.assertEqual((b0['status'], b1['status']), ('CONVERGED', 'CONVERGED'))
                i = nearest(b0['x_m'], 0.30)
                dr = amp * math.cos(2 * math.pi * b0['x_m'][i] / lam)
                t_x = -(b1['exit_gauge_m'][i] - b0['exit_gauge_m'][i]) / (2 * dr)
                self.assertAlmostEqual(t_x / closed, 1.0, delta=tol_x)
                worst[('x', sw)] = max(worst.get(('x', sw), 0), abs(t_x / closed - 1))
                if tol_c:
                    t_c = -(b1['centre_gauge_m'] - b0['centre_gauge_m']) / (2 * amp)
                    self.assertAlmostEqual(t_c / closed, 1.0, delta=tol_c)
        # measured: 0.30 m within 4.6e-3 / 1.4e-3 / 2.1e-3 at 20 / 10 / 5 mm; centre 2.3e-3
        self.assertLess(worst[('x', 0.01)], 3e-3)

    def test_entry_profile_transfer(self):
        # dh/dH = 2*C*(Q_in + K*h_bar/H)/(1 + 2*C*(Q + K)) for a cosine entry deviation
        amp, lam, q_in = 0.05e-6, 0.1, 2e10
        law = rs.StripLaw(B, H0, H_IN, P_REF, Q, q_in, A)
        c = roll_line_compliance_m2_n(lam, A, E, NU)
        for k_fb in (0.0, K_KERNEL, K_POINTWISE):
            kw = dict(feedback_stiffness_per_width_pa=k_fb, kiss=False, rigid_beams=True,
                      held=LOAD, numerics=uniform(0.01))
            b0 = rs.solve_stack(GEO, law, **kw)
            b1 = rs.solve_stack(GEO, law, entry_deviation_m={
                'x_m': [k * 0.001 for k in range(751)],
                'entry_deviation_m': [amp * math.cos(2 * math.pi * k * 0.001 / lam)
                                      for k in range(751)]}, **kw)
            closed = (2 * c * (q_in + k_fb * b1['mean_gauge_m'] / H_IN)
                      / (1 + 2 * c * (Q + k_fb)))
            i = nearest(b0['x_m'], 0.30)
            ratio = ((b1['exit_gauge_m'][i] - b0['exit_gauge_m'][i])
                     / b1['entry_deviation_m'][i] / closed)
            self.assertAlmostEqual(ratio, 1.0, delta=1e-3)       # measured 5e-4 at most

    def test_uniform_law_gives_the_mean_gauge_in_closed_form(self):
        # sum of the strip law over the strip: F_s/B = p_ref - Q*(h_bar - h_ref), whatever the
        # feedback, the camber, the bending or the kiss (no entry deviation)
        for kw in (dict(), dict(feedback_stiffness_per_width_pa=K_POINTWISE,
                                bending_n_per_chock=50e3, work_roll_camber=parabola(20e-6))):
            r = rs.solve_stack(GEO, LAW, held=LOAD, numerics=uniform(0.02), **kw)
            expect = H0 - (r['strip_force_n'] / B - P_REF) / Q
            self.assertAlmostEqual(r['mean_gauge_m'] / expect, 1.0, delta=1e-9)
        r = rs.solve_stack(GEO, LAW, held=LOAD, kiss=False, numerics=uniform(0.02))
        self.assertAlmostEqual(r['strip_force_n'] / (P_REF * B), 1.0, delta=1e-12)
        self.assertAlmostEqual(r['mean_gauge_m'] / H0, 1.0, delta=1e-9)
        self.assertEqual(r['kiss_force_n'], 0.0)


class HeldQuantityTests(unittest.TestCase):
    """L9 cross-checks between the three held quantities (20 um parabolic camber, 20 mm)."""

    @classmethod
    def setUpClass(cls):
        cls.nm = uniform(0.02)
        cls.base = rs.solve_stack(GEO, LAW, held=('centre_gauge', H0), work_roll_camber=CAM20,
                                  numerics=cls.nm)
        cls.fb = rs.solve_stack(GEO, LAW, feedback_stiffness_per_width_pa=K_POINTWISE,
                                held=('centre_gauge', H0), work_roll_camber=CAM20,
                                numerics=cls.nm)

    def solve(self, held, **kw):
        return rs.solve_stack(GEO, LAW, held=held, work_roll_camber=CAM20, numerics=self.nm,
                              **kw)

    def test_each_held_quantity_reproduces_the_state(self):
        b = self.base
        self.assertEqual(b['status'], 'CONVERGED')
        self.assertGreater(b['kiss_force_n'], 1e5)
        self.assertAlmostEqual(b['centre_gauge_m'], H0, delta=1e-9 * H0)
        rl = self.solve(('screw_load', b['screw_load_n']))
        rp = self.solve(('screw_position', (rs.screw_position_of(b, 6e9), 6e9)))
        for r in (rl, rp):
            self.assertLess(rel_max(r['exit_gauge_m'], b['exit_gauge_m'], H0), 1e-9)
            self.assertLess(rel_max(r['backup_line_load_n_m'], b['backup_line_load_n_m'],
                                    P_REF), 1e-9)
            self.assertAlmostEqual(r['screw_load_n'] / b['screw_load_n'], 1.0, delta=1e-9)
        # frames (L7): the screw load is the strip and kiss forces plus the bender's (housing)
        self.assertAlmostEqual(b['screw_load_n'], b['strip_force_n'] + b['kiss_force_n'],
                               delta=1e-9 * b['screw_load_n'])

    def test_bending_step_under_the_three_held_quantities(self):
        b0 = self.fb
        cases = {'centre_gauge': ('centre_gauge', H0),
                 'screw_load': ('screw_load', b0['screw_load_n']),
                 'screw_position': ('screw_position', (rs.screw_position_of(b0, 6e9), 6e9))}
        pins = {'centre_gauge': (0.00940, 0.0), 'screw_load': (0.00884, 0.3530),
                'screw_position': (0.00879, 0.3892)}
        for k, held in cases.items():
            r1 = self.solve(held, feedback_stiffness_per_width_pa=K_POINTWISE,
                            bending_n_per_chock=-50e3)
            self.assertEqual(r1['status'], 'CONVERGED')
            dcrown = (rs.crown_m(r1) - rs.crown_m(b0)) * 1e6
            dh_c = (r1['centre_gauge_m'] - b0['centre_gauge_m']) * 1e6
            self.assertAlmostEqual(dcrown, pins[k][0], delta=5e-6)
            self.assertAlmostEqual(dh_c, pins[k][1], delta=5e-5)

    def test_housing_stiffness_limits(self):
        # a soft housing holds the load (screw position -> screw load); a stiff one holds the
        # bearing axis (SPEC23 wrote the limit as K_h -> 1e14: inverted, see the guide 7.16)
        b0 = self.fb
        kw = dict(feedback_stiffness_per_width_pa=K_POINTWISE, bending_n_per_chock=-50e3)
        rl = self.solve(('screw_load', b0['screw_load_n']), **kw)
        soft = self.solve(('screw_position', (rs.screw_position_of(b0, 1e4), 1e4)), **kw)
        self.assertLess(rel_max(soft['exit_gauge_m'], rl['exit_gauge_m'], H0), 1e-6)
        self.assertAlmostEqual(soft['screw_load_n'] / rl['screw_load_n'], 1.0, delta=1e-6)
        stiff = self.solve(('screw_position', (rs.screw_position_of(b0, 1e14), 1e14)), **kw)
        self.assertLess(abs(stiff['bearing_axis_position_m'] - b0['bearing_axis_position_m'])
                        / H0, 1e-5)


class IdentityFloorFrameTests(unittest.TestCase):
    def test_same_input_twice_gives_exactly_zero_change(self):
        cam = lambda x: 10e-6 * (1 - (x / 0.75) ** 2) + 0.3e-6 * math.exp(-((x - 0.3) / 0.02) ** 2)
        kw = dict(feedback_stiffness_per_width_pa=K_POINTWISE, work_roll_camber=cam, held=LOAD,
                  numerics=uniform(0.02))
        r1, r2 = rs.solve_stack(GEO, LAW, **kw), rs.solve_stack(GEO, LAW, **kw)
        self.assertGreater(r1['kiss_force_n'], 0.0)
        self.assertEqual(max(abs(a - b) for a, b in zip(r1['exit_gauge_m'], r2['exit_gauge_m'])),
                         0.0)
        for key in ('strip_line_load_n_m', 'kiss_line_load_n_m', 'backup_line_load_n_m'):
            self.assertEqual(r1[key], r2[key])

    def test_linearisation_floors_do_not_change_the_answer(self):
        base = rs.solve_stack(GEO, LAW, held=LOAD, numerics=uniform(0.01))
        self.assertGreater(base['kiss_force_n'], 1e5)
        for kw in (dict(kiss_floor_fraction=1e-4), dict(approach_floor_fraction=1e-8)):
            r = rs.solve_stack(GEO, LAW, held=LOAD, numerics=uniform(0.01, **kw))
            self.assertLess(rel_max(r['exit_gauge_m'], base['exit_gauge_m'], H0), 1e-9)
            self.assertAlmostEqual(r['kiss_force_n'] / base['kiss_force_n'], 1.0, delta=1e-9)
        # a WR-BUR slice out of contact carries exactly zero load and adds no approach
        r = rs.solve_stack(GEO, LAW, held=LOAD, bending_n_per_chock=300e3,
                           work_roll_camber=parabola(37.6e-6), numerics=uniform(0.02))
        off = [i for i, c in enumerate(r['contact']['wr_bur']) if not c]
        self.assertTrue(off)
        self.assertTrue(all(r['backup_line_load_n_m'][i] == 0.0 for i in off))
        self.assertLessEqual(r['residual'], 1e-7)

    def test_bending_reaction_frames(self):
        # +100 kN/chock at a held screw load of 1150.3 kN: strip force 950.3 kN (housing),
        # 1150.3 kN (backup chock); crowns -12.7180 / -10.0701 um
        pins = {'housing': (950.3e3, -12.7180e-6), 'backup_chock': (1150.3e3, -10.0701e-6)}
        for br, (fs, cr) in pins.items():
            geo = rs.StackGeometry(**{**GEO.__dict__, 'bending_reaction': br})
            r = rs.solve_stack(geo, LAW, bending_n_per_chock=100e3,
                               work_roll_camber=parabola(37.6e-6), held=LOAD,
                               numerics=uniform(0.01))
            self.assertAlmostEqual(r['strip_force_n'], fs, delta=0.06e3)
            self.assertAlmostEqual(rs.crown_m(r), cr, delta=1e-10)
            j_frame = 2 * 100e3 if br == 'housing' else 0.0
            self.assertAlmostEqual(r['screw_load_n'],
                                   r['strip_force_n'] + r['kiss_force_n'] + j_frame,
                                   delta=1e-9 * r['screw_load_n'])

    def test_one_newton_step_against_the_re_solve(self):
        # open gap (37.6 um camber): one step from a converged state with the same active sets
        # against the full re-solve; the error is second order in the step
        kw = dict(held=LOAD, work_roll_camber=parabola(37.6e-6))
        c0 = rs.solve_stack(GEO, LAW, numerics=uniform(0.02), **kw)
        self.assertEqual(c0['kiss_force_n'], 0.0)
        errs = []
        for dj in (1e3, 0.5e3):
            full = rs.solve_stack(GEO, LAW, bending_n_per_chock=dj, start=c0,
                                  numerics=uniform(0.02), **kw)
            one = rs.solve_stack(GEO, LAW, bending_n_per_chock=dj, start=c0,
                                 numerics=uniform(0.02, max_iterations=1), **kw)
            self.assertEqual(full['contact'], c0['contact'])
            d_full = [a - b for a, b in zip(full['exit_gauge_m'], c0['exit_gauge_m'])]
            d_one = [a - b for a, b in zip(one['exit_gauge_m'], c0['exit_gauge_m'])]
            errs.append(rel_max(d_full, d_one, max(abs(v) for v in d_full)))
        self.assertLess(errs[0], 2e-4)                        # measured 1.53e-4 at 1 kN/chock
        self.assertAlmostEqual(errs[0] / errs[1], 2.0, delta=0.05)   # second order


class StatusTests(unittest.TestCase):
    def assert_json_safe(self, r):
        json.dumps(r, allow_nan=False)
        for text in r['basis'] + r['limitations']:
            self.assertNotRegex(text, r'\bNone\b|\bnull\b|n/a')

    def test_negative_gauge(self):
        r = rs.solve_stack(GEO, LAW, work_roll_camber=parabola(-80e-6), numerics=uniform(0.02))
        self.assertEqual(r['range_status'], 'NEGATIVE_GAUGE')
        self.assertIn('STACK_OUTSIDE_LINEAR_STRIP_LAW', r['flags'])
        self.assert_json_safe(r)

    def test_outside_linear_law_on_the_demo_pass_without_feedback(self):
        geo, law, camber, _ = demo_pass()
        r = rs.solve_stack(geo, law, work_roll_camber=camber)
        self.assertEqual(r['status'], 'CONVERGED')
        self.assertEqual(r['range_status'], 'OUTSIDE_LINEAR_STRIP_LAW_RANGE')
        self.assertAlmostEqual(rs.crown_m(r) * 1e6, 10.24, delta=0.01)   # 10.3 at 10 mm
        self.assertEqual(r['flags'], ['STACK_OUTSIDE_LINEAR_STRIP_LAW', 'ROLL_KISS_ACTIVE'])
        self.assert_json_safe(r)

    def test_iteration_limit_returns_the_last_state(self):
        r = rs.solve_stack(GEO, LAW, held=LOAD, numerics=uniform(0.02, max_iterations=3))
        self.assertEqual(r['status'], 'NOT_CONVERGED_ITERATION_LIMIT')
        self.assertIn('STACK_NOT_CONVERGED', r['flags'])
        self.assertGreater(r['residual'], 1e-7)
        self.assertEqual(r['iterations'], 3)
        self.assert_json_safe(r)

    def test_singular_system_is_a_status(self):
        with mock.patch.object(rs, '_solve_dense', return_value=None):
            r = rs.solve_stack(GEO, LAW, held=LOAD, numerics=uniform(0.02))
        self.assertEqual(r['status'], 'SINGULAR_SYSTEM')
        self.assertEqual(r['iterations'], 1)
        self.assertIn('STACK_NOT_CONVERGED', r['flags'])
        self.assert_json_safe(r)
        self.assertIsNone(rs._solve_dense([[1.0, 2.0], [2.0, 4.0]], [1.0, 2.0]))
        self.assertIsNone(rs._solve_dense([[0.0, 0.0], [1.0, 1.0]], [1.0, 2.0]))
        x = rs._solve_dense([[0.0, 2.0], [1e-9, 1.0]], [2.0, 1.0])
        self.assertAlmostEqual(x[1], 1.0)

    def test_set_memory_switches_once_then_reports_cycling(self):
        mem = rs._SetMemory()
        self.assertEqual(mem.update('A', True), 'step')
        self.assertEqual(mem.update('B', True), 'step')
        self.assertEqual(mem.update('A', True), 'switch')
        self.assertTrue(mem.damped)
        self.assertEqual(mem.update('A', True), 'step')      # memory cleared at the switch
        self.assertEqual(mem.update('B', True), 'step')
        self.assertEqual(mem.update('A', True), 'cycling')
        self.assertEqual(mem.update('A', False), 'step')      # unchanged sets never cycle

    def test_converged_state_is_json_safe_and_complete(self):
        r = rs.solve_stack(GEO, LAW, held=LOAD)
        self.assertEqual(r['model_status'], rs.STATUS)
        self.assertIn(r['status'], rs.SOLVER_STATUSES)
        self.assertIn(r['range_status'], rs.RANGE_STATUSES)
        self.assertTrue(set(r['flags']) <= set(rs.FLAGS))
        ns = sum(r['strip'])
        self.assertEqual(len(r['strip_line_load_n_m']), ns)
        self.assertEqual(len(r['kiss_line_load_n_m']), len(r['x_m']) - ns)
        self.assertAlmostEqual(r['kiss_length_per_side_m'], 0.125 + 0.025, places=12)
        self.assert_json_safe(r)


class ProfileHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = rs.solve_stack(GEO, LAW, held=LOAD, work_roll_camber=parabola(20e-6),
                               feedback_stiffness_per_width_pa=K_KERNEL)

    def test_gauge_crown_and_edge_drop(self):
        r = self.r
        xs, h = r['x_m'], r['exit_gauge_m']
        for i in (0, 5, 20):
            self.assertEqual(rs.gauge_at(r, xs[i]), h[i])
            self.assertEqual(rs.gauge_at(r, -xs[i]), h[i])
        mid = 0.5 * (xs[5] + xs[6])
        self.assertAlmostEqual(rs.gauge_at(r, mid), 0.5 * (h[5] + h[6]), delta=1e-18)
        self.assertEqual(rs.gauge_at(r, 0.0), h[0])
        self.assertAlmostEqual(rs.crown_m(r), r['centre_gauge_m'] - rs.gauge_at(r, 0.575))
        self.assertAlmostEqual(rs.edge_drop_m(r), rs.gauge_at(r, 0.485) - rs.gauge_at(r, 0.585))
        with self.assertRaises(ValueError):
            rs.gauge_at(r, 0.76)

    def test_i_units_and_zone_readings(self):
        r = self.r
        iu = rs.i_units(r)
        self.assertAlmostEqual(math.fsum(v * w for v, w in zip(iu['i_units'], iu['weights'])),
                               0.0, delta=1e-12)
        h = [r['exit_gauge_m'][i] for i, f in enumerate(r['strip']) if f]
        hb = r['mean_gauge_m']
        self.assertAlmostEqual(iu['i_units'][0], -1e5 * (h[0] - hb) / hb
                               + 1e5 * math.fsum((v - hb) / hb * w for v, w in
                                                 zip(h, iu['weights'])) / 0.6, delta=1e-9)
        edges = [-0.65 + 0.052 * k for k in range(26)]
        z = rs.zone_readings(r, edges)
        self.assertEqual([e['status'] for e in z].count('OFF_STRIP'), 0)
        z2 = rs.zone_readings(r, [0.6, 0.62, 0.7])
        self.assertEqual([e['status'] for e in z2], ['OFF_STRIP', 'OFF_STRIP'])
        self.assertIsNone(z2[0]['i_units'])
        sym = rs.zone_readings(r, [-0.3, -0.25, 0.25, 0.3])
        self.assertAlmostEqual(sym[0]['i_units'], sym[2]['i_units'], places=9)
        whole = rs.zone_readings(r, [-0.6, 0.6])[0]
        self.assertAlmostEqual(whole['i_units'], 0.0, delta=1e-9)
        self.assertAlmostEqual(whole['covered_width_m'], 1.2, places=12)


class TimingTests(unittest.TestCase):
    def test_default_layout_run_time_per_converged_state(self):
        geo, law, camber, k_p = demo_pass()
        # SPEC23: below 1.5 s per converged state (planner 0.25 s; measured 0.2-0.3 s; record:
        # the limit was 1.5 s each); a ratio to a reference workload (tests/run_time.py) of the
        # three states together (one state of 0.2 s alone is too short for a steady ratio: the
        # slowest of three spread by a factor 1.9 between runs)
        with Reference('three converged stack states') as ref:
            for k_fb in (0.0, K_KERNEL, k_p):
                r = rs.solve_stack(geo, law, work_roll_camber=camber,
                                   feedback_stiffness_per_width_pa=k_fb)
                self.assertIn(r['status'], rs.CONVERGED_STATUSES)
        run_time.check(self, 'three converged stack states', ref.record())


if __name__ == '__main__':
    unittest.main()
