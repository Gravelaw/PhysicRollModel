"""Cutting an unchanged strip into other lanes changes nothing (review round eight): every
quantity that describes the strip or the coil is the same when every lane is split into two
half lanes (engine coil-winding section) or one lane into three (wound_roll and the coil
temperature lane stress), compared by position."""
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_width as bw
from physicroll import wound_roll as wr
from tests.test_band_coil_winding import LAWS, _case

REL = 1e-6          # rounding of the tension allocation (bisection to 1e-15 of the radius)
# a piecewise-constant thickness profile over the 0.4 m lanes of the strip (0.1 to 1.6 m)
EDGES = (0.5, 0.9, 1.3)
STEPS = (0.0, 5e-6, -3e-6, 2e-6)


def _profile():
    pos, dev = [0.0], [STEPS[0]]
    for k, x in enumerate(EDGES):
        pos += [x - 1e-7, x + 1e-7]
        dev += [STEPS[k], STEPS[k + 1]]
    pos.append(1.7)
    dev.append(STEPS[-1])
    return {'positions_m': pos, 'thickness_deviation_m': dev}


def _close(test, a, b, what):
    if a is None or b is None:
        test.assertEqual(a, b, what)
        return
    test.assertLessEqual(abs(a - b), REL * max(abs(a), abs(b), 1e-30) + 1e-12, what)


class SplitLanesInTheEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = {}
        for lw in (0.4, 0.2):
            c = _case(layers=40, lane_width_m=lw, include_length_profile=False,
                      thickness_profile=_profile(), radial_law=LAWS['pfeiffer_30'],
                      ironing_roll={'load_per_width_n_m': 500.0, 'traction_coefficient': 0.1})
            out[lw] = bd.diagnose(c)['width']['coil_winding']
        cls.whole, cls.half = out[0.4], out[0.2]

    def _by_position(self, key):
        """Pairs (whole lane, half lane) of per-lane values, the half lanes inside each lane."""
        pairs = []
        for i, x in enumerate(self.whole['lanes']):
            lo, hi = x['centre_m'] - x['width_m'] / 2, x['centre_m'] + x['width_m'] / 2
            for j, y in enumerate(self.half['lanes']):
                if lo - 1e-9 <= y['centre_m'] <= hi + 1e-9:
                    pairs.append((i, j))
        self.assertEqual(len(pairs), len(self.half['lanes']))
        return pairs

    def test_coil_quantities_do_not_depend_on_the_lane_grid(self):
        a, b = self.whole, self.half
        self.assertEqual(a['status'], bw.CW_STATUS)
        self.assertEqual(len(b['lanes']), 8)
        self.assertEqual(a['layers_used'], b['layers_used'])
        _close(self, a['laps_per_layer'], b['laps_per_layer'], 'laps per layer')
        self.assertEqual(sorted(a['flags']), sorted(b['flags']))
        for ra, rb in zip(a['radius_m'], b['radius_m']):
            _close(self, ra, rb, 'mean radius')
        _close(self, a['mean_air_gap_under_pressure_m'], b['mean_air_gap_under_pressure_m'],
               'mean air gap')
        for i, j in self._by_position('per_lane'):
            pa, pb = a['per_lane'][i], b['per_lane'][j]
            for k in ('max_wound_on_tension_pa', 'min_hoop_stress_pa', 'max_hoop_stress_pa',
                      'max_pressure_pa', 'outer_radius_deviation_m', 'yielding_length_fraction',
                      'slack_length_fraction', 'effective_compaction_factor',
                      'first_yield_laps', 'max_plastic_i_units'):
                _close(self, pa[k], pb[k], (k, i, j))
            self.assertEqual(pa['verdict'], pb['verdict'])
            for series in ('wound_on_tension_pa', 'hoop_stress_pa', 'pressure_pa',
                           'plastic_strain'):
                for u, v in zip(a[series][i], b[series][j]):
                    _close(self, u, v, (series, i, j))
            for prof in ('plastic_i_units_length_mean', 'plastic_i_units_outer_wraps'):
                _close(self, a['after_unwinding'][prof]['i_units'][i],
                       b['after_unwinding'][prof]['i_units'][j], (prof, i, j))


class OneLaneIntoThree(unittest.TestCase):
    def test_wind_lanes_and_cooling_stress(self):
        hs = [30e-6, 30.3e-6, 29.8e-6, 30.1e-6]
        ws = [0.05, 0.05, 0.05, 0.01]
        split_h = [hs[0], hs[1], hs[1], hs[1], hs[2], hs[3]]
        split_w = [0.05, 0.05 / 3, 0.05 / 3, 0.05 / 3, 0.05, 0.01]
        kw = dict(core_radius_m=0.15, outer_radius_m=0.25, winding_tension_pa=30e6,
                  hoop_modulus_pa=70e9, poisson_ratio=0.33, yield_stress_pa=165e6,
                  radial_law=LAWS['e_over_100'], layers=40)
        a = wr.wind_lanes(thicknesses_m=hs, widths_m=ws, **kw)
        b = wr.wind_lanes(thicknesses_m=split_h, widths_m=split_w, **kw)
        self.assertEqual(a['layers_used'], b['layers_used'])
        _close(self, a['laps_per_layer'], b['laps_per_layer'], 'laps')
        for i, j in ((0, 0), (1, 1), (1, 2), (1, 3), (2, 4), (3, 5)):
            la, lb = a['lanes'][i], b['lanes'][j]
            _close(self, la.outer_radius_m, lb.outer_radius_m, ('outer', i, j))
            for u, v in zip(la.wound_on, lb.wound_on):
                _close(self, u, v, ('wound on', i, j))
            for u, v in zip(la.hoop_stress, lb.hoop_stress):
                _close(self, u, v, ('hoop', i, j))
        lanes_a = [{'width_m': w, 'thickness_m': h} for w, h in zip(ws, hs)]
        lanes_b = [{'width_m': w, 'thickness_m': h} for w, h in zip(split_w, split_h)]
        ta = [300.0, 320.0, 305.0, 360.0]
        tb = [300.0, 320.0, 320.0, 320.0, 305.0, 360.0]
        ref_a, da = bw.lane_cooling_stress(lanes_a, ta, 70e9)
        ref_b, db = bw.lane_cooling_stress(lanes_b, tb, 70e9)
        _close(self, ref_a, ref_b, 'reference')
        for i, j in ((0, 0), (1, 2), (2, 4), (3, 5)):
            _close(self, da[i], db[j], ('cooling stress', i, j))
        ca = bw._cw_lane_numbers({'lanes': a['lanes'], 'laps_per_layer': a['laps_per_layer']},
                                 lanes_a)
        cb = bw._cw_lane_numbers({'lanes': b['lanes'], 'laps_per_layer': b['laps_per_layer']},
                                 lanes_b)
        for i, j in ((0, 0), (1, 2), (2, 4), (3, 5)):
            _close(self, ca[i]['effective_compaction_factor'],
                   cb[j]['effective_compaction_factor'], ('compaction', i, j))

    def test_reviewer_lap_count(self):
        law = {'kind': 'constant', 'radial_modulus_pa': 1e9}
        kw = dict(core_radius_m=0.15, outer_radius_m=0.6, winding_tension_pa=30e6,
                  hoop_modulus_pa=70e9, poisson_ratio=0.33, yield_stress_pa=165e6,
                  radial_law=law, layers=150)
        a = wr.wind_lanes(thicknesses_m=[30e-6] * 5 + [60e-6], widths_m=[0.05] * 5 + [0.01],
                          **kw)
        b = wr.wind_lanes(thicknesses_m=[30e-6] * 10 + [60e-6], widths_m=[0.025] * 10 + [0.01],
                          **kw)
        laps = lambda r: r['laps_per_layer'] * r['layers_used']   # noqa: E731
        # before: 12857 and 13750 laps; now the strip's width-weighted thickness: 32.31 um
        self.assertAlmostEqual(laps(a), 0.45 / ((0.25 * 30e-6 + 0.01 * 60e-6) / 0.26), places=6)
        self.assertAlmostEqual(laps(a), laps(b), places=6)
        for i, j in ((0, 0), (0, 1), (5, 10)):
            _close(self, a['lanes'][i].outer_radius_m, b['lanes'][j].outer_radius_m, (i, j))
            _close(self, max(a['lanes'][i].wound_on), max(b['lanes'][j].wound_on), (i, j))


if __name__ == '__main__':
    unittest.main()
