"""SPEC29 package 15: gauge measurement noise beside the thickness budget.

``setup_targets.measurement_noise`` (the share of the band at 8 µm ±2 %, 6 µm ±2 %, 18 µm ±3 %;
the vendor reference without an input; the doubled-pass sentence); the optional input
``measurement.thickness_gauge.noise_m`` (kept only when entered); the record on the thickness row
of the last checked pass of the committed set-up result, with the budget unchanged. No
``diagnose``. Under 10 s.
"""
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_sensors as bsn
from physicroll import setup_check as sc
from physicroll import setup_targets as stg

ROOT = Path(__file__).resolve().parents[1]
GAUGE = {'spot_length_m': 0.01, 'time_constant_s': 0.01, 'provenance': 'test gauge'}


class Share(unittest.TestCase):
    def test_share_of_the_band(self):
        for h, band, want in ((8e-6, 0.02, 0.1 / 0.16), (6e-6, 0.02, 0.1 / 0.12),
                              (18e-6, 0.03, 0.1 / 0.54)):
            with self.subTest(h=h):
                m = stg.measurement_noise(None, h, band)
                self.assertEqual(m['origin'], 'vendor_reference')
                self.assertAlmostEqual(m['share_of_band'], want, places=12)
                self.assertAlmostEqual(m['band_m'], band * h, places=18)
                self.assertFalse(m['added_to_budget'])
                self.assertIn('a vendor\'s stated figure, not your gauge\'s', m['sentence'])
                self.assertIn('[TF-IMS VP]', m['sentence'])
                json.dumps(m)
        self.assertIn('uses 62 % of the band', stg.measurement_noise(None, 8e-6, 0.02)
                      ['sentence'])

    def test_entered_noise_and_no_band(self):
        g = bsn.validate_thickness_gauge(dict(GAUGE, noise_m=0.05e-6))
        m = stg.measurement_noise(g, 8e-6, 0.02)
        self.assertEqual((m['origin'], m['noise_m']), ('entered', 0.05e-6))
        self.assertAlmostEqual(m['share_of_band'], 0.3125, places=12)
        self.assertNotIn('vendor', m['sentence'])
        m = stg.measurement_noise(None, 8e-6, None)
        self.assertIsNone(m['share_of_band'])
        self.assertIn('no tolerance band is compared', m['sentence'])

    def test_doubled(self):
        m = stg.measurement_noise(None, 13.8e-6, None, doubled=True)
        self.assertTrue(m['doubled_last_pass'])
        self.assertIn('judged by weight', m['sentence'])


class Input(unittest.TestCase):
    def test_kept_only_when_entered(self):
        self.assertNotIn('noise_m', bsn.validate_thickness_gauge(dict(GAUGE)))
        self.assertEqual(bsn.validate_thickness_gauge(dict(GAUGE, noise_m=1e-7))['noise_m'],
                         1e-7)
        for bad in (0, -1e-7, 2e-5, True, 'x'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bsn.validate_thickness_gauge(dict(GAUGE, noise_m=bad))
        self.assertNotIn('noise_m', bsn.validate_thickness_gauge(dict(GAUGE, noise_m=None)))


class CommittedResult(unittest.TestCase):
    def test_last_checked_pass_carries_the_record_and_the_budget_is_unchanged(self):
        with open(ROOT / 'artifacts' / 'band_diagnosis' / 'setup-check-demo.result.json',
                  encoding='utf-8') as f:
            r = json.load(f)
        s = r['setup_check']
        passes = s['passes']
        rows = [(p, x) for p in passes for x in p['rows'] if x['class_id'] == 'thickness']
        with_noise = [(p, x) for p, x in rows if 'measurement_noise' in x]
        self.assertEqual(len(with_noise), 1)
        p, row = with_noise[0]
        self.assertEqual(p['label'], passes[-1]['label'])
        m = row['measurement_noise']
        self.assertEqual(m['origin'], 'vendor_reference')
        self.assertEqual(m['exit_thickness_m'], p['src']['exit_thickness_m']
                         if 'src' in p else m['exit_thickness_m'])
        if row.get('limit') is not None:
            self.assertAlmostEqual(m['share_of_band'],
                                   m['noise_m'] / (row['limit'] * m['exit_thickness_m']))
        # the record is beside the budget, not in it: the row's value is still its own worst
        # case (verify_additive checks every number of the row against the commit before)
        self.assertFalse(m['added_to_budget'])
        self.assertEqual(row['value'], row['value_range'][1])
        self.assertIn('not added to the gauge budget', m['sentence'])

if __name__ == '__main__':
    unittest.main()
