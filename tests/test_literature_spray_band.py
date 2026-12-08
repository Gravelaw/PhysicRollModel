"""SPEC29 package 17 (as amended by A1): reference bands for the entered spray coefficient.

``band_thermal.spray_plausibility``: the basis of the entered coefficient stated first; the band
1 to 4.7 kW/m2K as a mean over about 0.9 m of roll surface per header, compared only when the
roll's circumference is near 0.9 m; the band 4 to 14 kW/m2K on the directly sprayed patch,
compared only through the wetted arc; nothing marked above on another basis; the existing
verdict and basis keys unchanged; the committed results carry the key. No ``diagnose``. Under
5 s.
"""
import json
import math
import unittest
from pathlib import Path

from physicroll import band_thermal as bth

ROOT = Path(__file__).resolve().parents[1]


def header(htc, bg=50.0):
    return {'spray_header': {'spray_mean_htc_w_m2k': htc, 'background_htc_w_m2k': bg}}


class Bands(unittest.TestCase):
    def test_values_and_bases(self):
        self.assertEqual(bth.SPRAY_PLAUSIBILITY_BAND, (1000.0, 4700.0))
        self.assertEqual(bth.SPRAY_PATCH_BAND, (4000.0, 14000.0))
        pb = bth.spray_plausibility(header(3400.0), 0.135)
        mean, patch = pb['bands']
        self.assertIn('0.9 m of roll surface per header', mean['basis'])
        self.assertIn('directly sprayed patch', patch['basis'])
        self.assertTrue(pb['entered_basis_sentence'].startswith('Your coefficient is a mean '
                                                                'around the work roll'))
        self.assertIn('does not replace a calibration', pb['sentence'])
        self.assertTrue(pb['reference_only'])
        json.dumps(pb)

    def test_mean_band_only_near_its_averaging_length(self):
        for htc, st in ((3400.0, bth.SPRAY_BAND_INSIDE), (800.0, bth.SPRAY_BAND_BELOW),
                        (6000.0, bth.SPRAY_BAND_ABOVE)):
            mean = bth.spray_plausibility(header(htc), 0.135)['bands'][0]   # 0.85 m around
            self.assertEqual(mean['position'], st, htc)
        # a roll of 0.25 m radius (1.57 m around): another averaging length, not compared
        mean = bth.spray_plausibility(header(6000.0), 0.25)['bands'][0]
        self.assertEqual(mean['position'], bth.SPRAY_BAND_OTHER_LENGTH)
        self.assertIn('not compared', mean['sentence'])

    def test_patch_band_only_through_the_wetted_arc(self):
        patch = bth.spray_plausibility(header(3400.0), 0.135)['bands'][1]
        self.assertEqual(patch['position'], bth.SPRAY_BAND_NEEDS_ARC)
        self.assertIsNone(patch['value_w_m2k'])
        w = dict(header(3400.0), spray_wetted_arc_rad=math.radians(90))
        patch = bth.spray_plausibility(w, 0.135)['bands'][1]
        fp = bth.footprint_equivalent_htc(3400.0, 50.0, math.radians(90))
        self.assertAlmostEqual(patch['value_w_m2k'], fp)
        self.assertEqual(patch['position'], bth.SPRAY_BAND_INSIDE)    # 13.65 kW/m2K
        self.assertIn('run-off', patch['sentence'])
        w = dict(header(3400.0), spray_wetted_arc_rad=math.radians(30))
        self.assertEqual(bth.spray_plausibility(w, 0.135)['bands'][1]['position'],
                         bth.SPRAY_BAND_ABOVE)
        # the footprint value is never set against the mean band
        mean = bth.spray_plausibility(w, 0.135)['bands'][0]
        self.assertEqual(mean['value_w_m2k'], 3400.0)


class CommittedResults(unittest.TestCase):
    def test_every_spray_finding_carries_the_key_and_keeps_its_verdict(self):
        n = 0
        for p in sorted((ROOT / 'artifacts' / 'band_diagnosis').glob('*.result.json')):
            with open(p, encoding='utf-8') as f:
                r = json.load(f)
            tc = r.get('thermal_check')
            if not isinstance(tc, dict):
                continue
            for f_ in tc.get('inputs') or []:
                if 'basis_comparable' in f_:
                    n += 1
                    pb = f_['plausibility_band']
                    self.assertEqual(f_['basis_comparable'], 'NOT_COMPARABLE')
                    self.assertEqual(pb['bands'][0]['value_w_m2k'], f_['value'])
                    self.assertNotEqual(pb['bands'][1]['position'], bth.SPRAY_BAND_ABOVE)
        self.assertEqual(n, 9)          # SPEC30 package 13: one more in the machine-today example


if __name__ == '__main__':
    unittest.main()
