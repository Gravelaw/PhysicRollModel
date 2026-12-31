"""SPEC30 package 7: a spray header fed from one end; a one-sided header switches the
full-length roll model on.

The flow factors are pinned without ``diagnose`` against the planner's prototype [RM 8]
(``prototypes/real-machine/real_machine.out``, to 1e-4). One quick lean set-up run of the
along-coil example cut to F1 and F2 (one worker) with the header fed at the near end, 6.8 %
lower at the far end: the healthy growth 30 mm inside the strip edges (7.793 / 7.978 µm), the
full-length model applying with the reason 'one_sided_header', the tilt for a level strip
0.927 µm pointwise (to 2 %). Without a feed nothing changes: the trigger does not fire on any
committed result (their mirror differences are below 1e-18 m) and every committed result
regenerates byte for byte (hand back of package 7)."""
import copy
import json
from pathlib import Path
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_roll_stack as brs
from physicroll import band_width as bw
from physicroll import spray_rows as srw
from physicroll.band_plain import FORBIDDEN, apply_profile
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
EDGE_SAMPLE_M = 0.03
# the example header: 28 nozzles at 52 mm, centred on a 1.5 m barrel
POSITIONS = [(1.5 - 27 * 0.052) / 2 + i * 0.052 for i in range(28)]
FEED = {'end': 'near', 'pressure_fall_fraction': 0.068, 'provenance': 'test: one guide\'s example'}


def _raw():
    return json.loads((before_a12.path('along_coil'))
                      .read_text(encoding='utf-8'))


def _interp(z, v, x):
    for i in range(len(z) - 1):
        if z[i] <= x <= z[i + 1]:
            t = (x - z[i]) / (z[i + 1] - z[i])
            return v[i] + t * (v[i + 1] - v[i])
    return None


class FlowFactors(unittest.TestCase):
    def test_pins(self):
        q = srw.feed_flow_factors(POSITIONS, FEED)
        self.assertAlmostEqual(q[0], 1.0262, delta=1e-4)
        self.assertAlmostEqual(q[14], 0.9948, delta=1e-4)
        self.assertAlmostEqual(q[-1], 0.9907, delta=1e-4)
        self.assertAlmostEqual(sum(q) / len(q), 1.0, delta=1e-12)
        q = srw.feed_flow_factors(POSITIONS, dict(FEED, pressure_fall_fraction=0.36))
        self.assertAlmostEqual((q[-1] / q[0] - 1) * 100, -20.00, delta=0.005)

    def test_centre_and_both_ends_are_symmetric(self):
        for end in ('centre', 'both'):
            q = srw.feed_flow_factors(POSITIONS, dict(FEED, end=end))
            for a, b in zip(q, reversed(q)):
                self.assertAlmostEqual(a, b, delta=1e-15)
        q = srw.feed_flow_factors(POSITIONS, dict(FEED, end='far'))
        self.assertAlmostEqual(q[-1], 1.0262, delta=1e-4)

    def test_committed_results_do_not_trigger(self):
        for name in ('along-coil-demo', 'setup-check-demo', 'recipe-demo',
                     'setup-check-forces-demo', 'mill-data-demo'):
            r = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
            d, _ = brs.mirror_difference(r['width']['thermal_steady'])
            self.assertLess(d, 1e-18, name)
            self.assertEqual(r['width']['roll_stack']['full_length_inputs']['model_used'], 'half')


class MirrorRounding(unittest.TestCase):
    """Review fix (SPEC30 A1, with package 10): a symmetric header stores no rounding. A
    difference below ``MIRROR_ROUNDING_M`` is stored as 0.0 with no place; the trigger
    (``ONE_SIDED_GROWTH_M``) is unchanged. From a committed result, no engine run."""

    @classmethod
    def setUpClass(cls):
        r = json.loads((ART / 'along-coil-demo.result.json').read_text(encoding='utf-8'))
        cls.steady = r['width']['thermal_steady']
        cls.w = bd.validate_case(_raw())['width_model']

    def noisy(self, size):
        st = copy.deepcopy(self.steady)
        c = st['strip_centre_m']
        g = st['healthy_radius_growth_m']
        # noise on one side of the strip centre only, at one node inside the strip
        i = next(i for i, z in enumerate(st['z_m'])
                 if c + 0.1 < z <= st['strip_end_m'])
        g[i] += size
        return st

    def test_constant(self):
        self.assertEqual(brs.MIRROR_ROUNDING_M, 1e-11)
        self.assertLess(brs.MIRROR_ROUNDING_M, brs.ONE_SIDED_GROWTH_M)

    def test_rounding_is_stored_as_zero_with_no_place(self):
        self.assertEqual(brs.mirror_difference(self.steady), (0.0, None))
        st = self.noisy(1.7957e-19)      # the rounding measured on the along-coil example
        self.assertEqual(brs.mirror_difference(st), (0.0, None))
        b = bw.one_sided_block(self.w, st)
        self.assertEqual(b['largest_mirror_difference_m'], 0.0)
        self.assertIsNone(b['at_m'])
        self.assertFalse(b['switches_full_length'])
        self.assertIn('symmetric about the strip centre', b['sentence'])

    def test_a_difference_above_the_rounding_keeps_its_place(self):
        st = self.noisy(2e-11)
        d, at = brs.mirror_difference(st)
        self.assertGreater(d, brs.MIRROR_ROUNDING_M)
        self.assertIsNotNone(at)
        b = bw.one_sided_block(self.w, st)
        self.assertEqual(b['at_m'], at)
        self.assertFalse(b['switches_full_length'])     # the trigger is unchanged
        st = self.noisy(2e-8)
        self.assertTrue(bw.one_sided_block(
            dict(self.w, roll_stack={'include_thermal_camber': True}), st)
            ['switches_full_length'])


class Validation(unittest.TestCase):
    def bad(self, change, text):
        raw = _raw()
        change(raw['width_model']['spray_header'])
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_messages(self):
        self.bad(lambda h: h.update(feed=dict(FEED, pressure_fall_fraction=0.0)),
                 'above 0 and at most 0.6')
        self.bad(lambda h: h.update(feed=dict(FEED, pressure_fall_fraction=0.7)),
                 'above 0 and at most 0.6')
        self.bad(lambda h: h.update(feed=dict(FEED, end='left')), 'feed.end must be one of')
        self.bad(lambda h: h.update(feed=dict(FEED, provenance=' ')), 'provenance')
        self.bad(lambda h: h.update(feed=FEED, nozzle_positions_m=POSITIONS,
                                    flow_factors=[1.0] * 28),
                 'feed and entered flow factors are not allowed together')

    def test_kept_only_when_entered(self):
        h = bd.validate_case(_raw())['width_model']['spray_header']
        self.assertNotIn('feed', h)
        self.assertNotIn('layout', h)
        raw = _raw()
        raw['width_model']['spray_header']['feed'] = FEED
        v = bd.validate_case(raw)
        h = v['width_model']['spray_header']
        self.assertEqual(h['feed']['end'], 'near')
        self.assertEqual(h['layout']['nozzle_count'], 28)
        self.assertAlmostEqual(h['layout']['flow_factors'][0], 1.0262, delta=1e-4)
        self.assertIn('fed at the end of nozzle 1, 6.8 % lower pressure at the far end',
                      h['layout']['words'])
        # a validated case read again gives the same header
        self.assertEqual(bd.validate_case(copy.deepcopy(v))['width_model']['spray_header'], h)


class OneSidedRun(unittest.TestCase):
    """One quick lean set-up run, F1 and F2, the header fed at the near end (6.8 %)."""

    @classmethod
    def setUpClass(cls):
        c = _raw()
        c['setup_check']['route_labels'] = [F1, F2]
        c['setup_check']['per_pass_workers'] = 1
        c['width_model']['spray_header']['feed'] = FEED
        c, _ = apply_profile(c, 'quick')
        cls.r = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(c), path='setup')))

    def test_growth_near_and_far(self):
        ts = self.r['width']['thermal_steady']
        g = ts['healthy_radius_growth_m']
        near = _interp(ts['z_m'], g, ts['strip_start_m'] + EDGE_SAMPLE_M)
        far = _interp(ts['z_m'], g, ts['strip_end_m'] - EDGE_SAMPLE_M)
        self.assertAlmostEqual(near * 1e6, 7.793, delta=0.005)
        self.assertAlmostEqual(far * 1e6, 7.978, delta=0.005)
        os_ = ts['one_sided']
        self.assertTrue(os_['switches_full_length'])
        self.assertGreater(os_['largest_mirror_difference_m'], brs.ONE_SIDED_GROWTH_M)
        self.assertIn('fed at the end of nozzle 1', ts['feed']['words'])

    def test_full_length_applies(self):
        rs = self.r['width']['roll_stack']
        inp = rs['full_length_inputs']
        self.assertEqual(inp['model_used'], 'full_length')
        self.assertEqual(inp['reason_full_length'], ['one_sided_header'])
        fl = rs['levels']['pointwise']['full_length']
        t = fl['tilt_for_level_strip']
        self.assertEqual(t['status'], 'FOUND')
        self.assertAlmostEqual(abs(t['screw_position_difference_m']) * 1e6, 0.927,
                               delta=0.02 * 0.927)
        self.assertEqual(rs['levels']['pointwise']['status'], 'COMPUTED')

    def test_words(self):
        text = (self.r['width']['thermal_steady']['one_sided']['sentence'] + ' '
                + self.r['width']['roll_stack']['full_length_inputs']['one_sided_header']
                ['sentence'])
        low = text.lower()
        self.assertEqual([w for w in FORBIDDEN if w in low], [])


if __name__ == '__main__':
    unittest.main()
