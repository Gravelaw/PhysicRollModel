"""Roll ends and strip edges (SPEC23 package 8): the fall-off closed form against its limits and
against the repository's steady solver, the end loss and surface heaters of ``roll_thermal``
(physics, regimes, refusals), the ``width_model.roll_ends`` input and its plumbing, the
bit-identical default on both demo headers, the edge tension indicator of the roll stack
(statuses on hand profiles, the worked numbers, refinement and invariance, the full-length model
against the half model, weighted means) and the report forms of both new blocks."""
import copy
import json
import math
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest

from physicroll import band_report as brp
from physicroll import band_roll_stack as brs
from physicroll import band_width as bw
from physicroll import roll_stack as rs
from physicroll import roll_thermal as rt
from physicroll.band_diagnosis import validate_case
from physicroll.band_plain import FLAGS, FORBIDDEN
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
BAD_TOKENS = re.compile(r'\bNone\b|\bnull\b|n/a')
R, K = 0.135, 40.0


def _scenario(name):
    if before_a12.path(name).exists():          # the inputs these numbers were made with
        return before_a12.scenario(name)
    return json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json').read_text(
        encoding='utf-8'))


def _art(name):
    if name in ('battery-foil-demo', 'mill-data-demo'):     # the pass these numbers are of
        return before_a12.result(name)
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


def uniform(h):
    """No spray, uniform background coefficient h (exactly uniform along the barrel)."""
    return rt.SprayHeader(nozzle_pitch_m=0.05, standoff_m=0.1, spray_angle_rad=math.radians(60),
                          spray_mean_htc_w_m2k=0.0, background_htc_w_m2k=h)


def planner_header(h):
    """The planner's set-up of p3a/ends.py: 50 mm pitch, spray h - 50 plus 50 background."""
    return rt.SprayHeader(nozzle_pitch_m=0.05, standoff_m=0.1, spray_angle_rad=math.radians(60),
                          spray_mean_htc_w_m2k=h - 50.0, background_htc_w_m2k=50.0)


def seg(width=0.6, heat=1e5, tc=313.0, centre=None):
    return rt.ThermalSegment(duration_s=1.0, bite_heat_per_width_w_m=heat,
                             roll_heat_fraction_per_roll=0.3, strip_width_m=width,
                             coolant_temperature_k=tc, strip_centre_m=centre)


class ClosedFormTests(unittest.TestCase):
    def test_planner_values(self):
        # planner, p3a/ends.out: beta 0.56891 / 1.51569 / 2.20655, l 237.3 / 89.1 / 61.2 mm
        for h, beta, ell in ((50.0, 0.56891, 0.2373), (500.0, 1.51569, 0.0891),
                             (3400.0, 2.20655, 0.0612)):
            cf = rt.falloff_length(R, h, K)
            self.assertLess(abs(cf['beta'] - beta), 1e-5, h)
            self.assertLess(abs(cf['decay_length_m'] - ell), 5e-5, h)
            self.assertAlmostEqual(cf['biot'], h * R / K, places=12)

    def test_limits(self):
        for bi in (1e-4, 1e-6):
            b = rt.falloff_beta(bi)
            self.assertLess(abs(b * b / (2 * bi) - 1.0), 1e-4 if bi == 1e-4 else 1e-6)
        cf = rt.falloff_length(R, 1e-3, K)                # Bi 3.4e-6: the fin length
        self.assertLess(abs(cf['decay_length_m'] / cf['fin_length_small_biot_m'] - 1), 1e-5)
        self.assertLess(abs(rt.falloff_beta(1e8) - 2.404826), 1e-6)
        cf = rt.falloff_length(R, 1e9, K)
        self.assertLess(abs(cf['decay_length_m'] / cf['large_biot_limit_m'] - 1), 1e-6)

    def test_root_verified_and_refused(self):
        for bi in (0.01, 1.0, 11.475, 1e4):
            b = rt.falloff_beta(bi)
            self.assertTrue(0 < b < rt.BESSEL_J0_FIRST_ZERO)
            self.assertLess(abs(b * rt.bessel_j1(b) - bi * rt.bessel_j0(b)), 1e-10 * (1 + bi))
        for bad in (0.0, -1.0):
            with self.assertRaises(ValueError):
                rt.falloff_beta(bad)
        # anisotropic conduction: l = (R/beta) sqrt(k_z/k_r)
        a = rt.falloff_length(R, 500.0, K, radial_conductivity_scale=4.0)
        self.assertAlmostEqual(a['decay_length_m'], (R / a['beta']) * 0.5, places=14)


class SolverFallOffTests(unittest.TestCase):
    """L9: the closed form against the steady solver (2 m barrel, 0.6 m strip, 5 mm cells)."""

    @classmethod
    def setUpClass(cls):
        cls.roll = rt.RollThermalProperties(radius_m=R, barrel_length_m=2.0)
        cls.res = {}
        for name, hdr in (('uniform', uniform), ('planner', planner_header)):
            for h in (500.0, 3400.0):
                for cell in (0.005, 0.01):
                    st = rt.steady_state(cls.roll, hdr(h), seg(), axial_cell_m=cell)
                    cls.res[(name, h, cell)] = (st, rt.edge_falloff(st, cls.roll, 1.0, 0.6))

    def test_planner_two_point_fit_within_2_percent(self):
        # the planner's own check: two points 50 and 250 mm beyond the edge (88.8 / 60.5 mm)
        for h, want in ((500.0, 0.0888), (3400.0, 0.0605)):
            st, _ = self.res[('planner', h, 0.005)]
            pts = [(z, g) for z, g in zip(st['z_m'], st['radius_growth_m'])
                   if 1.35 <= z <= 1.55]
            (x1, g1), (x2, g2) = pts[0], pts[-1]
            fit = (x2 - x1) / math.log(g1 / g2)
            self.assertLess(abs(fit - want), 1e-4, h)
            ell = rt.falloff_length(R, h, K)['decay_length_m']
            self.assertLess(abs(fit / ell - 1), 0.02, h)

    def test_result_fit_against_closed_form(self):
        # the result's fit (least squares between 0.5 l and 2.5 l) with a uniform coefficient:
        # measured -0.34 % at 500 and -3.4 % at 3400 W/m2K (the second radial mode is still in
        # the window at Biot 11.5; the planner's 50 to 250 mm window gave -1.1 %)
        for h, tol in ((500.0, 0.01), (3400.0, 0.04)):
            for cell in (0.005, 0.01):
                _, ef = self.res[('uniform', h, cell)]
                for side in ('near', 'far'):
                    e = ef['edges'][side]
                    self.assertEqual((e['status'], e['fit_status']), ('COMPUTED', 'FITTED'))
                    self.assertAlmostEqual(e['mantle_htc_w_m2k'], h, places=9)
                    self.assertLess(abs(e['fitted_decay_length_m'] / e['decay_length_m'] - 1),
                                    tol, (h, cell, side))

    def test_axial_grid_does_not_change_the_fall_off(self):
        # L4: 5 mm against 10 mm cells, measured 0.04 % (500) and 0.12 % (3400 W/m2K)
        for name in ('uniform', 'planner'):
            for h in (500.0, 3400.0):
                a = self.res[(name, h, 0.005)][1]['edges']['far']
                b = self.res[(name, h, 0.01)][1]['edges']['far']
                self.assertLess(abs(a['fitted_decay_length_m'] / b['fitted_decay_length_m'] - 1),
                                0.005)
                self.assertLess(abs(a['decay_length_m'] / b['decay_length_m'] - 1), 0.005)
                # mirror symmetry of the two edges
                c = self.res[(name, h, 0.005)][1]['edges']['near']
                self.assertAlmostEqual(c['fitted_decay_length_m'], a['fitted_decay_length_m'],
                                       places=9)

    def test_overhang_statuses(self):
        roll = rt.RollThermalProperties(radius_m=R, barrel_length_m=1.0)
        st = rt.steady_state(roll, uniform(50.0), seg(), axial_cell_m=0.01)
        e = rt.edge_falloff(st, roll, 0.5, 0.6)['edges']['far']
        self.assertEqual((e['status'], e['fit_status'], e['fitted_decay_length_m']),
                         ('COMPUTED', 'OVERHANG_SHORTER_THAN_FIT_WINDOW', None))
        self.assertIsNotNone(e['decay_length_m'])
        st = rt.steady_state(roll, uniform(500.0), seg(width=1.0), axial_cell_m=0.01)
        e = rt.edge_falloff(st, roll, 0.5, 1.0)['edges']['near']
        self.assertEqual((e['status'], e['decay_length_m'], e['fit_status']),
                         ('NO_OVERHANG', None, 'NOT_FORMED_NO_DECAY_LENGTH'))
        # no cooling beyond the edge (zero background, spray footprint only under the strip)
        hdr = rt.SprayHeader(nozzle_pitch_m=0.2, standoff_m=0.05, spray_angle_rad=0.5,
                             spray_mean_htc_w_m2k=3000.0, background_htc_w_m2k=0.0,
                             first_nozzle_position_m=0.5)
        st = rt.steady_state(roll, hdr, seg(width=0.5), axial_cell_m=0.01)
        e = rt.edge_falloff(st, roll, 0.5, 0.5)['edges']['near']
        self.assertEqual((e['status'], e['decay_length_m']),
                         ('NO_MANTLE_COOLING_ON_OVERHANG', None))
        json.dumps(e, allow_nan=False)


class EndsAndHeatersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.roll = rt.RollThermalProperties(radius_m=R, barrel_length_m=1.0)
        cls.kw = dict(axial_cell_m=0.01)

    def end_face_temperatures(self, st, h, side):
        """Volume-weighted end-face temperature from the end column (series half cell)."""
        dz = st['grid']['axial_cell_m']
        g = 2 * K / dz
        col = [row[0 if side == 'near' else -1] for row in st['field']['temperature_k']]
        faces = st['grid']['r_faces_m']
        vol = [(b * b - a * a) / 2 for a, b in zip(faces, faces[1:])]
        te = st['ends']['end_temperature_used_k']
        face = [(h * te + g * t) / (h + g) for t in col]
        return math.fsum(v * t for v, t in zip(vol, face)) / math.fsum(vol)

    def test_large_end_coefficient_holds_the_end_temperature(self):
        gaps = []
        for h in (1e2, 1e4, 1e6, 1e8):
            st = rt.steady_state(self.roll, uniform(500.0), seg(), ends=rt.RollEnds(
                (h, h), 300.0), **self.kw)
            gaps.append(abs(self.end_face_temperatures(st, h, 'far') - 300.0))
            # the steady ledger to the solver's convergence (1.0e-8 at the stiffest end)
            self.assertLess(abs(st['relative_energy_residual']), 3e-8)
        self.assertEqual(gaps, sorted(gaps, reverse=True))
        self.assertLess(gaps[-1], 1e-3)
        # the roll at the end is cooler than without end loss (end below the roll temperature)
        ad = rt.steady_state(self.roll, uniform(500.0), seg(), **self.kw)
        self.assertLess(st['surface_temperature_k'][-1], ad['surface_temperature_k'][-1])
        self.assertLess(st['ends']['end_heat_into_roll_far_w'], 0.0)

    def test_an_end_that_gains_heat(self):
        st = rt.steady_state(self.roll, uniform(500.0), seg(), ends=rt.RollEnds(
            (5000.0, 0.0), 420.0), **self.kw)
        self.assertGreater(st['ends']['end_heat_into_roll_near_w'], 0.0)
        self.assertEqual(st['ends']['end_heat_into_roll_far_w'], 0.0)
        ad = rt.steady_state(self.roll, uniform(500.0), seg(), **self.kw)
        self.assertGreater(st['surface_temperature_k'][0], ad['surface_temperature_k'][0])
        self.assertEqual(st['surface_temperature_k'][-1] > 0, True)
        self.assertLess(abs(st['relative_energy_residual']), 1e-8)
        self.assertAlmostEqual(st['heat_in_w'], ad['heat_in_w'], places=9)

    def test_null_end_temperature_is_the_coolant(self):
        a = rt.steady_state(self.roll, uniform(500.0), seg(tc=320.0),
                            ends=rt.RollEnds((800.0, 800.0)), **self.kw)
        b = rt.steady_state(self.roll, uniform(500.0), seg(tc=320.0),
                            ends=rt.RollEnds((800.0, 800.0), 320.0), **self.kw)
        self.assertEqual(a['radius_growth_m'], b['radius_growth_m'])
        self.assertEqual(a['ends']['end_temperature_used_k'], 320.0)
        self.assertIsNone(a['ends']['end_temperature_k'])

    def test_heater_raises_its_zone_and_decays_outside(self):
        # uniform 3400 W/m2K, 0.4 m strip; heater 0.30 to 0.40 m (outside the strip edge 0.30 m)
        h = 3400.0
        ell = rt.falloff_length(R, h, K)['decay_length_m']
        a = rt.steady_state(self.roll, uniform(h), seg(width=0.4), **self.kw)
        ends = rt.RollEnds(heaters=[{'start_m': 0.20, 'end_m': 0.30, 'power_w': 2000.0}])
        b = rt.steady_state(self.roll, uniform(h), seg(width=0.4), ends=ends, **self.kw)
        z = a['z_m']
        dq = [y - x for x, y in zip(a['heat_flux_w_m2'], b['heat_flux_w_m2'])]
        self.assertAlmostEqual(math.fsum(dq) * 2 * math.pi * R * a['grid']['axial_cell_m'],
                               2000.0, places=6)
        self.assertTrue(all(v == 0.0 for x, v in zip(z, dq) if not 0.20 <= x <= 0.30))
        d = [y - x for x, y in zip(a['radius_growth_m'], b['radius_growth_m'])]
        ds = [y - x for x, y in zip(a['surface_temperature_k'], b['surface_temperature_k'])]
        inside = [v for x, v in zip(z, ds) if 0.20 < x < 0.30]
        self.assertGreater(min(inside), 0.5 * max(ds))
        d0 = rt._interp(z, d, 0.30)
        # outside the zone (toward the barrel centre, far from the ends; the change is linear in
        # the heater, so the strip does not matter) the change decays no slower than the
        # fall-off formula, and between l and 2.5 l it decays at the formula's length (3 %)
        for k in (0.5, 1.0, 2.0, 2.5):
            self.assertLessEqual(rt._interp(z, d, 0.30 + k * ell), d0 * math.exp(-k))
        g1, g2 = rt._interp(z, d, 0.30 + ell), rt._interp(z, d, 0.30 + 2.5 * ell)
        self.assertLess(abs(1.5 * ell / math.log(g1 / g2) / ell - 1), 0.03)
        self.assertEqual(b['ends']['heater_power_w'], 2000.0)
        self.assertIn(rt.HEATER_LIMITATION, b['limitations'])

    def test_heater_stronger_than_the_bite_heat(self):
        # the bite puts 0.3*1e5*0.4 = 12 kW into the roll; a 20 kW heater outside the strip
        ends = rt.RollEnds(heaters=[{'start_m': 0.05, 'end_m': 0.15, 'power_w': 20000.0}])
        b = rt.steady_state(self.roll, uniform(3400.0), seg(width=0.4), ends=ends, **self.kw)
        z, ts = b['z_m'], b['surface_temperature_k']
        hot = max(t for x, t in zip(z, ts) if 0.05 < x < 0.15)
        strip = max(t for x, t in zip(z, ts) if 0.3 < x < 0.7)
        self.assertGreater(hot, strip)
        self.assertLess(abs(b['relative_energy_residual']), 1e-8)
        self.assertAlmostEqual(b['heat_in_w'], 12000.0 + 20000.0, places=3)

    def test_refusals(self):
        bad = [
            (rt.RollEnds((-1.0, 0.0)), '>= 0'),
            (rt.RollEnds((1.0, 2.0, 3.0)), 'one number or two'),
            (rt.RollEnds(0.0, 100.0), 'end_temperature_k'),
            (rt.RollEnds(heaters=[{'start_m': 0.1, 'end_m': 0.2, 'power_w': -1.0}]), 'power_w'),
            (rt.RollEnds(heaters=[{'start_m': 0.9, 'end_m': 1.2, 'power_w': 10.0}]),
             'must lie on the barrel'),
            (rt.RollEnds(heaters=[{'start_m': 0.2, 'end_m': 0.2, 'power_w': 10.0}]),
             'must exceed start_m'),
            (rt.RollEnds(heaters=[{'start_m': 0.1, 'end_m': 0.3, 'power_w': 10.0},
                                  {'start_m': 0.25, 'end_m': 0.4, 'power_w': 10.0}]),
             'overlap'),
            (rt.RollEnds(heaters=[{'start_m': 0.1 * i, 'end_m': 0.1 * i + 0.05,
                                   'power_w': 1.0} for i in range(5)]), 'at most 4'),
            (rt.RollEnds(heaters=[{'start_m': 0.1, 'end_m': 0.2}]), 'exactly the keys'),
        ]
        for ends, text in bad:
            with self.assertRaises(ValueError) as cm:
                rt.steady_state(self.roll, uniform(500.0), seg(), ends=ends, **self.kw)
            self.assertIn(text, str(cm.exception))
        with self.assertRaises(ValueError):
            rt.steady_state(self.roll, uniform(500.0), seg(), ends={'end_htc_w_m2k': 1.0},
                            **self.kw)
        # touching zones are not an overlap
        ok = rt.RollEnds(heaters=[{'start_m': 0.1, 'end_m': 0.2, 'power_w': 1.0},
                                  {'start_m': 0.2, 'end_m': 0.3, 'power_w': 1.0}])
        rt.steady_state(self.roll, uniform(500.0), seg(), ends=ok, **self.kw)


class EngineInputTests(unittest.TestCase):
    """``width_model.roll_ends``: validation, every thermal call gets it, bit-identity of the
    default on both demo headers (the old code path's floats)."""

    def bad(self, re_, text):
        raw = _scenario('battery_foil')
        raw['width_model']['roll_ends'] = re_
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_validation(self):
        w = 'width_model.roll_ends'
        self.bad({'end_htc_w_m2k': 1.0}, 'missing keys')
        self.bad({'provenance': ' '}, w + '.provenance')
        self.bad({'provenance': 'x', 'end_htc_w_m2k': [1.0]}, w + '.end_htc_w_m2k must be one')
        self.bad({'provenance': 'x', 'end_htc_w_m2k': -2.0}, w + '.end_htc_w_m2k must be >= 0')
        self.bad({'provenance': 'x', 'end_temperature_k': 50.0}, w + '.end_temperature_k')
        self.bad({'provenance': 'x', 'edge_tension_limit_pa': 0.0},
                 w + '.edge_tension_limit_pa must be > 0')
        self.bad({'provenance': 'x', 'heaters': [{'start_m': 0.1, 'end_m': 0.2,
                                                  'power_w': -5.0}]},
                 w + '.heaters[0].power_w must be >= 0')
        self.bad({'provenance': 'x', 'heaters': [{'start_m': 1.4, 'end_m': 1.6,
                                                  'power_w': 5.0}]}, 'must lie on the barrel')
        self.bad({'provenance': 'x', 'heaters': [{'start_m': 0.1, 'end_m': 0.3, 'power_w': 5.0},
                                                 {'start_m': 0.2, 'end_m': 0.4,
                                                  'power_w': 5.0}]}, 'overlap')
        self.bad({'provenance': 'x', 'extra': 1}, 'unknown keys')
        raw = _scenario('battery_foil')
        self.assertIsNone(validate_case(raw)['width_model']['roll_ends'])
        raw['width_model']['roll_ends'] = {'provenance': 'x', 'end_htc_w_m2k': 300.0}
        v = validate_case(raw)['width_model']['roll_ends']
        self.assertEqual((v['end_htc_w_m2k'], v['end_temperature_k'], v['heaters'],
                          v['edge_tension_limit_pa']), ([300.0, 300.0], None, [], None))

    def thermal(self, scen, art, roll_ends=None):
        raw = _scenario(scen)
        if roll_ends is not None:
            raw['width_model']['roll_ends'] = roll_ends
        case = validate_case(raw)
        iu = _art(art)['width']['inputs_used']
        return case, bw._Thermal(case, case['width_model'], iu['bite_heat_per_width_w_m'],
                                 iu['roll_heat_fraction_per_roll'])

    def test_default_bit_identical_on_both_demo_headers(self):
        neutral = [{'provenance': 'test'}, {'provenance': 'test', 'end_htc_w_m2k': [0.0, 1e-300]},
                   {'provenance': 'test', 'heaters': [{'start_m': 0.0, 'end_m': 0.1,
                                                       'power_w': 0.0}]}]
        for scen, art in (('battery_foil', 'battery-foil-demo'),
                          ('realistic_header', 'realistic-header-demo')):
            _, th = self.thermal(scen, art)
            self.assertNotIn('ends', th.kw)
            base = th.steady([1.0] * th.count)
            stored = _art(art)['width']['thermal_steady']
            if sys.version_info >= (3, 12):
                # the committed artifact holds the floats of the code before SPEC23 package 8
                # (Python 3.12 changed sum() of floats, so older versions differ in the last
                # digits and are compared in-process only)
                self.assertEqual(base['radius_growth_m'], stored['healthy_radius_growth_m'])
                self.assertEqual(base['surface_temperature_k'],
                                 stored['healthy_surface_temperature_k'])
            for re_ in neutral:
                _, th2 = self.thermal(scen, art, re_)
                self.assertIn('ends', th2.kw)
                r = th2.steady([1.0] * th2.count)
                for key in ('radius_growth_m', 'surface_temperature_k', 'field', 'heat_in_w',
                            'heat_out_w'):
                    self.assertEqual(r[key], base[key], (scen, re_, key))

    def test_steady_section_with_ends(self):
        re_ = {'provenance': 'test', 'end_htc_w_m2k': [400.0, 400.0],
               'heaters': [{'start_m': 0.05, 'end_m': 0.12, 'power_w': 1500.0}],
               'edge_tension_limit_pa': 5e6}
        case, th = self.thermal('battery_foil', 'battery-foil-demo', re_)
        out, healthy, actual, _ = bw._steady_section(th, None)
        self.assertIn('BARREL_END_LOSS_ENTERED', out['flags'])
        self.assertIn('ROLL_SURFACE_HEATERS_ENTERED', healthy['flags'])
        self.assertEqual(out['roll_ends']['heater_power_w'], 1500.0)
        self.assertLess(out['roll_ends']['end_heat_into_roll_near_w'], 0.0)
        self.assertEqual(out['edge_falloff']['status'], 'COMPUTED')
        # the heater zone 0.05-0.12 m is beyond the near strip edge (0.15 m)
        ad = bw._steady_section(self.thermal('battery_foil', 'battery-foil-demo')[1], None)[0]
        self.assertNotIn('roll_ends', ad)
        z = out['z_m']
        i = min(range(len(z)), key=lambda j: abs(z[j] - 0.085))
        self.assertGreater(out['radius_growth_m'][i], ad['radius_growth_m'][i])
        json.dumps(out, allow_nan=False)


class _Lv:
    """The mill-data demo pass at function level (from the committed artifact)."""
    cache = {}

    @classmethod
    def get(cls, numerics=None, limit=None, centre=None):
        key = (json.dumps(numerics, sort_keys=True), limit, centre)
        if key not in cls.cache:
            raw = _scenario('mill_data')
            raw['width_model']['roll_stack']['numerics'] = numerics
            if limit is not None:
                raw['width_model']['roll_ends'] = {'provenance': 'test',
                                                   'edge_tension_limit_pa': limit}
            if centre is not None:
                raw['width_model']['strip_centre_m'] = centre
            case = validate_case(raw)
            art = _art('mill-data-demo')
            bite = SimpleNamespace(**art['bite'])
            w = case['width_model']
            sp = bw.shape_params(case, bite, w)
            cls.cache[key] = (case, w, sp, art['width']['thermal_steady'],
                              art['width']['shape']['width_coupling'], bite)
        return cls.cache[key]


def nm(edge=0.01, zone=0.06, body=0.02, over=0.01):
    return {'body_slice_m': body, 'edge_zone_m': zone, 'edge_slice_m': edge,
            'overhang_slice_m': over}


def base_state(numerics, level, limit=None):
    case, w, sp, steady, wc, bite = _Lv.get(numerics, limit)
    ctx, _ = brs._setup(case, w, sp, steady, bite)
    k = brs._levels_k(sp, wc)[level][0]
    st = ctx['stack'].solve(k, held=('centre_gauge', case['pass']['exit_thickness_m']))
    return st, ctx, brs.edge_context(case, w, sp)


class EdgeIndicatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mean = {}
        for level in ('pointwise', 'kernel'):
            for edge in (0.01, 0.005, 0.0025):
                st, ctx, ectx = base_state(nm(edge), level)
                cls.mean[(level, edge)] = brs.edge_tension(st, ctx['stack'].xi, ectx, 'half')

    def test_worked_numbers(self):
        # planner, p3a/edge2.out: 143.1 / 147.1 / 149.1 (pointwise), 1343.1 / 1379.9 / 1398.0
        # (kernel); line load 2.39 / 2.42 / 2.43 times the centre (pointwise; the centre value
        # is the linear one at the strip centre, the first slice's, as the planner's)
        for level, vals in (('pointwise', (143.1, 147.1, 149.1)),
                            ('kernel', (1343.1, 1379.9, 1398.0))):
            for edge, want in zip((0.01, 0.005, 0.0025), vals):
                e = self.mean[(level, edge)]['edges']['far']
                self.assertLess(abs(e['mean_i_units'] / want - 1), 0.05, (level, edge))
                self.assertEqual(e['status'], 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL')
                self.assertIsNone(e['tension_deviation_pa'])
                self.assertEqual(e['tension_deviation_status'], 'OUTSIDE_LINEAR_MODEL')
        e = self.mean[('pointwise', 0.01)]['edges']['far']
        self.assertAlmostEqual(e['mean_i_units'], 143.1, delta=0.05)
        self.assertAlmostEqual(e['line_load_over_centre'], 2.39, delta=0.01)
        # the linear model's -100 MPa is beyond the 40 MPa mean exit tension: slack
        self.assertAlmostEqual(e['slack_bound_i_units'], 40e6 / (70e9 * 1e-5), places=6)

    def test_refinement(self):
        # 10 mm against 2.5 mm edge slices within 5 % (measured 4.1 % and 4.0 %)
        for level in ('pointwise', 'kernel'):
            a = self.mean[(level, 0.01)]['edges']['far']['mean_i_units']
            b = self.mean[(level, 0.0025)]['edges']['far']['mean_i_units']
            self.assertLess(abs(a / b - 1), 0.05)

    def test_invariance_under_slice_cuts(self):
        # the same strip cut with a longer edge zone, coarser body or overhang slices: measured
        # below 0.01 % (edge zone), 0.13 % (body 30 mm) and 0.05 % (overhang 20 mm) on the
        # I-units; the line-load ratio moves 0.8 % with the body slices (its centre value)
        ref = self.mean[('pointwise', 0.01)]['edges']['far']
        for numerics, tol_i, tol_l in ((nm(zone=0.08), 1e-4, 1e-4), (nm(zone=0.10), 1e-4, 1e-4),
                                       (nm(body=0.03), 2e-3, 0.01), (nm(over=0.02), 1e-3, 1e-3)):
            st, ctx, ectx = base_state(numerics, 'pointwise')
            e = brs.edge_tension(st, ctx['stack'].xi, ectx, 'half')['edges']['far']
            self.assertLess(abs(e['mean_i_units'] / ref['mean_i_units'] - 1), tol_i, numerics)
            self.assertLess(abs(e['line_load_over_centre'] / ref['line_load_over_centre'] - 1),
                            tol_l, numerics)

    def test_full_length_equals_half_model(self):
        # L9: a centred strip through the full-length model gives the half model's edges
        case, w, sp, steady, wc, bite = _Lv.get(nm())
        ctx, _ = brs._setup(case, w, sp, steady, bite)
        fs = brs._full_stack(ctx, case, w)
        k = brs._levels_k(sp, wc)['pointwise'][0]
        hb = ctx['stack'].solve(k, held=('centre_gauge', case['pass']['exit_thickness_m']))
        # the same screw load (the two models define the centre gauge differently: the even
        # quadratic of R.4 against the linear value at the strip centre, package 7)
        fs.dev = fs.dev_wedge = None          # the half base state has a flat entry
        st = fs.solve(k, 0.0, held=('screw_load', hb['screw_load_n']))
        full = brs.edge_tension(st, fs.xi, brs.edge_context(case, w, sp), 'full_length')
        half = self.mean[('pointwise', 0.01)]
        for side in ('near', 'far'):
            a, b = full['edges'][side], half['edges'][side]
            self.assertAlmostEqual(a['mean_i_units'], b['mean_i_units'], delta=1e-6)
            self.assertAlmostEqual(a['line_load_over_centre'], b['line_load_over_centre'],
                                   delta=1e-4)
            self.assertEqual(a['status'], b['status'])
        self.assertEqual(full['edges']['near']['band_m'], [st['strip_edges_m'][0],
                                                           st['strip_edges_m'][0] + 0.025])
        self.assertTrue(half['edges']['near']['mirror_of_far_edge'])

    def test_band_mean_weighted_by_slice_length(self):
        # L5: graded slices, a band cutting slices: the exact integral of the step function
        xs, dx = [0.005, 0.02, 0.04, 0.0575, 0.0625], [0.01, 0.02, 0.02, 0.005, 0.005]
        vals = [1.0, 2.0, 3.0, 4.0, 5.0]
        got = brs._band_mean(xs, dx, vals, 0.025, 0.065)
        want = (0.005 * 2.0 + 0.02 * 3.0 + 0.005 * 4.0 + 0.005 * 5.0) / 0.035
        self.assertAlmostEqual(got, want, places=14)


def hand_state(edge_gauge_um, sigma_ok=True):
    """A converged half-model state of a 0.2 m strip: 10 slices of 10 mm, gauge 30 um except
    the last two slices (``edge_gauge_um``), flat entry, uniform line load."""
    xs = [0.005 + 0.01 * i for i in range(10)] + [0.105, 0.115]
    dx = [0.01] * 12
    strip = [True] * 10 + [False, False]
    h = [30e-6] * 8 + [edge_gauge_um * 1e-6] * 2 + [10e-6, 10e-6]
    return {'status': 'CONVERGED', 'range_status': 'INSIDE', 'x_m': xs, 'dx_m': dx,
            'strip': strip, 'exit_gauge_m': h, 'entry_deviation_m': [0.0] * 10,
            'entry_strain': [0.0] * 10, 'entry_thickness_m': 60e-6, 'strip_width_m': 0.2,
            'strip_line_load_n_m': [1e6] * 8 + [1.5e6] * 2}


CTX = {'strip_youngs_modulus_pa': 70e9, 'mean_exit_tension_pa': 40e6,
       'edge_tension_limit_pa': None, 'limit_source': 'not entered (no default)'}


class EdgeStatusTests(unittest.TestCase):
    def block(self, gauge_um, **ctx):
        return brs.edge_tension(hand_state(gauge_um), 1.0, dict(CTX, **ctx), 'half')

    def test_statuses_on_hand_profiles(self):
        b = self.block(30.03)                 # thicker edge: shorter fibres: tight
        e = b['edges']['far']
        self.assertEqual((e['status'], e['limit_status']), ('TIGHT_EDGE', 'NO_LIMIT_ENTERED'))
        self.assertGreater(e['tension_deviation_pa'], 0.0)
        self.assertAlmostEqual(e['tension_deviation_pa'], -70e9 * 1e-5 * e['mean_i_units'],
                               places=3)
        # last 25 mm: 5 mm at 1e6 N/m and 20 mm at 1.5e6 N/m over a 1e6 N/m centre
        self.assertAlmostEqual(e['line_load_over_centre'], 1.4, places=12)
        self.assertEqual(brs.edge_flags(b), [])
        lo = self.block(30.03, edge_tension_limit_pa=1e5)['edges']['far']
        self.assertEqual((lo['status'], lo['limit_status']),
                         ('TIGHT_EDGE_ABOVE_ENTERED_LIMIT', 'ABOVE_ENTERED_LIMIT'))
        self.assertEqual(brs.edge_flags(self.block(30.03, edge_tension_limit_pa=1e5)),
                         [brs.FLAG_EDGE_ABOVE])
        hi = self.block(30.03, edge_tension_limit_pa=1e8)['edges']['far']
        self.assertEqual((hi['status'], hi['limit_status']), ('TIGHT_EDGE', 'WITHIN_ENTERED_LIMIT'))
        loose = self.block(29.99)['edges']['far']
        self.assertEqual((loose['status'], loose['limit_status']),
                         ('LOOSE_EDGE', 'NOT_APPLICABLE_EDGE_NOT_TIGHT'))
        self.assertTrue(-40e6 < loose['tension_deviation_pa'] < 0.0)
        slack = self.block(29.5)
        self.assertEqual(slack['edges']['far']['status'], 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL')
        self.assertIsNone(slack['edges']['far']['tension_deviation_pa'])
        self.assertEqual(brs.edge_flags(slack), [brs.FLAG_EDGE_SLACK])
        # zero mean exit tension (L1): a loose edge is already slack
        z = self.block(29.99, mean_exit_tension_pa=0.0)['edges']['far']
        self.assertEqual(z['status'], 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL')

    def test_tight_side_of_the_linear_range(self):
        """SPEC24 package 5 review: an edge whose mean exit tension plus the indicated rise
        reaches the pass's mean flow stress would yield; the elastic strip law cannot say, so no
        tension is given (the same rule as the slack side; equality counts as outside)."""
        ds = self.block(30.03)['edges']['far']['tension_deviation_pa']
        kf = CTX['mean_exit_tension_pa'] + ds
        at = self.block(30.03, mean_flow_stress_pa=kf)
        e = at['edges']['far']
        self.assertEqual((e['status'], e['limit_status'], e['tension_deviation_status']),
                         ('EDGE_TIGHT_OUTSIDE_LINEAR_MODEL',
                          'NOT_APPLICABLE_OUTSIDE_LINEAR_MODEL', 'OUTSIDE_LINEAR_MODEL'))
        self.assertIsNone(e['tension_deviation_pa'])
        self.assertIn('the edge would yield', e['sentence'])
        self.assertAlmostEqual(e['tight_bound_i_units'], -e['mean_i_units'], places=6)
        self.assertEqual(brs.edge_flags(at), [brs.FLAG_EDGE_TIGHT_OUT])
        below = self.block(30.03, mean_flow_stress_pa=kf * (1 + 1e-9))['edges']['far']
        self.assertEqual(below['status'], 'TIGHT_EDGE')
        self.assertEqual(below['tension_deviation_pa'], ds)
        # with an entered limit the yield bound still comes first
        self.assertEqual(self.block(30.03, mean_flow_stress_pa=kf, edge_tension_limit_pa=1e5)[
            'edges']['far']['status'], 'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL')

    def test_block_statuses_and_sentences(self):
        st = hand_state(30.0)
        st['status'] = 'ACTIVE_SET_CYCLING'
        nc = brs.edge_tension(st, 1.0, CTX, 'half')
        self.assertEqual((nc['status'], nc['edges']), ('NOT_EVALUATED_BASE_NOT_CONVERGED', None))
        st = hand_state(30.0)
        st['strip_width_m'] = 0.04
        nw = brs.edge_tension(st, 1.0, CTX, 'half')
        self.assertEqual(nw['status'], 'NOT_DEFINED_STRIP_NARROWER_THAN_50_MM')
        blocks = [nc, nw] + [self.block(g, edge_tension_limit_pa=lim) for g in
                             (30.03, 29.99, 29.5, 30.0) for lim in (None, 1e5, 1e8)]
        blocks.append(self.block(30.03, mean_flow_stress_pa=41e6))
        seen = set()
        for b in blocks:
            json.dumps(b, allow_nan=False)
            for e in (b.get('edges') or {}).values():
                seen.add(e['status'])
            for text in brs.edge_sentences(b):
                self.assertIsNone(BAD_TOKENS.search(text), text)
                self.assertFalse([w for w in FORBIDDEN if w in text.lower()], text)
                self.assertNotIn('_', text.replace('z = L', ''), text)
        at_mean = brs._edge_entry('far', (0.075, 0.1), 0.0, 1.2, CTX, False)
        self.assertEqual((at_mean['status'], at_mean['tension_deviation_pa']),
                         ('EDGE_AT_MEAN_TENSION', 0.0))
        self.assertIsNone(BAD_TOKENS.search(at_mean['sentence']))
        seen.add(at_mean['status'])
        self.assertEqual(seen, set(brs.EDGE_STATUSES))

    def test_flags_have_plain_sentences(self):
        for flag in (brs.FLAG_EDGE_ABOVE, brs.FLAG_EDGE_SLACK, brs.FLAG_EDGE_TIGHT_OUT):
            self.assertIn(flag, FLAGS)
            self.assertIn(flag, brs.TOP_FLAGS)
        self.assertIn('slack', FLAGS[brs.FLAG_EDGE_SLACK][0])


class ReportFormTests(unittest.TestCase):
    """A6: both new blocks have their form in band_report, rendered for every status."""

    def test_mill_data_artifact_renders(self):
        r = _art('mill-data-demo')
        html = brp.render_band_report(r)
        for text in ('Roll growth beyond the strip edges', 'strip edge, mean over the last 25 mm',
                     'slack: outside the linear model', 'not given (slack edge)',
                     'none entered, so the edge is reported and not judged'):
            self.assertIn(text, html)

    def test_every_status_renders_plainly(self):
        r = _art('mill-data-demo')
        w = copy.deepcopy(r['width'])
        ts = w['thermal_steady']
        for status in ('COMPUTED', 'NO_OVERHANG', 'NO_MANTLE_COOLING_ON_OVERHANG'):
            for fit in rt.FALLOFF_FIT_STATUSES:
                e = dict(ts['edge_falloff']['edges']['far'], status=status, fit_status=fit)
                if status != 'COMPUTED':
                    e.update(mantle_htc_w_m2k=None, biot=None, decay_length_m=None)
                if fit not in ('FITTED', 'FITTED_HEAT_INPUT_IN_WINDOW'):
                    e['fitted_decay_length_m'] = None
                else:
                    e['fitted_decay_length_m'] = 0.06
                t2 = dict(ts, edge_falloff=dict(ts['edge_falloff'], edges={'near': e, 'far': e}))
                html = brp._edge_falloff_block(t2)
                self.assertIsNone(BAD_TOKENS.search(html), (status, fit))
        t3 = dict(ts, roll_ends={'end_htc_w_m2k': [1.0, 2.0], 'heater_power_w': 5.0,
                                 'end_heat_into_roll_near_w': -1.0,
                                 'end_heat_into_roll_far_w': 2.0})
        self.assertIn('Barrel ends as entered', brp._edge_falloff_block(t3))
        self.assertIn('Fall-off beyond the strip edge', brp._edge_falloff_block(
            dict(ts, edge_falloff={'status': 'FAILED', 'error': 'x', 'not_supplied': False})))
        ctxs = [dict(CTX, edge_tension_limit_pa=lim) for lim in (None, 1e5)]
        for g in (30.03, 29.99, 29.5, 30.0):
            for c in ctxs:
                blk = brs.edge_tension(hand_state(g), 1.0, c, 'half')
                w2 = copy.deepcopy(w)
                for lv in w2['roll_stack']['levels'].values():
                    lv['edge_tension'] = blk
                html = brp._roll_stack_block(w2)
                self.assertIsNone(BAD_TOKENS.search(html), (g, c))
                self.assertIn('strip edge', html)
        w2 = copy.deepcopy(w)
        w2['roll_stack']['levels']['kernel']['edge_tension'] = brs.not_assessable('why')
        self.assertIn('not assessable', brp._roll_stack_block(w2))


if __name__ == '__main__':
    unittest.main()
