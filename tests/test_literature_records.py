"""SPEC29 package 4: the measured foil-mill heat split and the closed cooling zone as reference
records (L2-YIN03), and the pointer on every measured-share row of a committed result. No
``diagnose``."""
import json
import unittest
from pathlib import Path

from physicroll import band_thermal as bth
from physicroll import bite_tribology as bt

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'


def result(stem):
    return json.loads((ART / f'{stem}.result.json').read_text(encoding='utf-8'))


class RecordsTest(unittest.TestCase):
    def test_partition_record(self):
        r = bt.MEASURED_FOIL_PARTITION_RECORD
        self.assertEqual((r['source'], r['read_level']), ('L2-YIN03', 'FT'))
        self.assertEqual(r['strip_shares'], [0.111, 0.137, 0.136, 0.174, 0.288, 0.332])
        self.assertEqual(r['roll_share_range'], [0.668, 0.889])
        p = r['pass']
        self.assertEqual((p['alloy'], p['width_m'], p['entry_thickness_m'],
                          p['exit_thickness_m']), ('3A21 (3003 type)', 1.010, 85e-6, 45e-6))
        self.assertEqual(p['speed_m_s'], [5.0, 6.4])
        self.assertEqual(p['force_n'], [1280e3, 1300e3])
        self.assertIn('MN', p['force_note'])
        self.assertEqual((p['coolant_inlet_c'], p['coolant_outlet_c']), (38.0, 42.0))
        self.assertIn('lower bound', r['reading'])
        self.assertIn('[derived]', r['reading'])
        self.assertEqual(set(r['same_source_as']), {'PT-T16', 'TM-LA19', 'yin_2003'})
        self.assertTrue(r['lacks'])
        # the measured range the tool uses is the record's ends, rounded; unchanged
        self.assertEqual(bth.MEASURED_STRIP_SHARES, (0.33, 0.11))
        self.assertEqual(bt.MEASURED_FOIL_STRIP_SHARE, (0.11, 0.33))
        self.assertAlmostEqual(max(r['strip_shares']), 0.33, places=2)
        self.assertAlmostEqual(min(r['strip_shares']), 0.11, places=2)

    def test_closed_zone_record(self):
        c = bth.CLOSED_ZONE_RECORD
        self.assertEqual((c['source'], c['read_level']), ('L2-YIN03', 'FT'))
        self.assertEqual(c['closed_zone_c'], [69.0, 71.0])
        self.assertEqual(c['beside_closed_zone_c'], [61.0, 62.0])
        self.assertEqual(c['difference_k'], [7.0, 10.0])
        self.assertEqual(c['open_or_even_c'], [[85.0, 87.0], [82.0, 83.0], [69.0, 70.0],
                                               [65.0, 67.0]])
        self.assertTrue(any('N.R7' in x for x in c['lacks']))
        self.assertIn('N.R7', c['use'])


class CommittedResultsTest(unittest.TestCase):
    STEMS = ('battery-foil-demo', 'lengthwise-bands-demo', 'mill-data-demo',
             'realistic-header-demo')

    def test_every_measured_share_row_reaches_the_record(self):
        want = bth.published_share_record()
        for stem in self.STEMS:
            ts = result(stem)['width']['thermal_sensitivity']
            n = 0
            for key, basis_key in (('shares', 'basis'), ('rows', 'share_basis')):
                for row in ts[key]:
                    measured = row[basis_key].startswith('measured ')
                    self.assertEqual('published_record' in row, measured, (stem, key))
                    if measured:
                        n += 1
                        self.assertEqual(row['published_record'], want)
                        # the basis words stay as they were (additive only)
                        self.assertIn('abstract only', row[basis_key])
                        self.assertIn(row['strip_heat_share'], bth.MEASURED_STRIP_SHARES)
            self.assertGreaterEqual(n, 4, stem)
            rec = row_record = want['record'].split('.')
            self.assertEqual(rec[0], 'bite_tribology')
            self.assertTrue(hasattr(bt, row_record[1]))

    def test_demo_share_unchanged(self):
        # SPEC29 A12 fix 3: the share is computed since; the entered one stays in the inputs
        r = result('battery-foil-demo')
        self.assertAlmostEqual(r['width']['thermal_sensitivity']['case_strip_heat_share'],
                               0.42146, places=4)
        self.assertAlmostEqual(r['inputs']['tribology']['strip_heat_fraction'], 0.22)


if __name__ == '__main__':
    unittest.main()
