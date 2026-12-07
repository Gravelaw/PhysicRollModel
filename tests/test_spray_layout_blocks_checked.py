"""A header of blocks in the checks that read it (review of pull request 87).

Two defects of SPEC29 package 9, each failing before the fix:

- the published-overlap comparison of the thermal check took the spray screen's one overlap
  (the smallest over the nozzles) and so hid a finer block above the published maximum; a header
  of blocks now gets one row per block whether or not the spray screen ran;
- a header entered as one block of one nozzle passed validation and then failed the whole
  screens section, because the coverage screen asked for two positions.

Two function calls and two diagnosis runs of the realistic-header scenario on the quick run's
grid, about 20 s.
"""
import copy
import json
import pathlib
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_signatures as bs

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _case(blocks):
    c = json.loads((ROOT / 'scenarios' / 'band_diagnosis_realistic_header.json').read_text())
    c = copy.deepcopy(c)
    w = c['width_model']
    w['spray_header']['blocks'] = blocks
    w['spray_header'].pop('nozzle_pitch_m', None)      # derived for a header of blocks
    w['nozzle_levels'] = [1.0] * sum(b['count'] for b in blocks)
    w['events'] = []
    c['coolant']['blocked_nozzle_indices'] = []
    # the quick run's grid (band_plain.QUICK_NUMERICS): the checks read geometry only
    w['numerics'] = {'axial_cell_m': 0.02, 'radial_cells': 6, 'time_step_s': 5.0}
    c['model_options']['cells'] = min(c['model_options']['cells'], 128)
    return c


def _overlap_rows(result):
    return [i for i in result['thermal_check']['inputs']
            if i['item'] == 'spray_footprint_overlap']


class CoverageScreenWithOneNozzle(unittest.TestCase):
    def test_one_entered_position_is_assessed(self):
        cov = bs.spray_coverage(1.5, 0.052, 0.1306, 0.5235987755982988, 0.2617993877991494, (),
                                nozzle_positions_m=[0.75], nozzle_widths_m=[0.0676])
        self.assertEqual(cov['nozzle_count'], 1)
        # the one nozzle against the header's spacing, as on the equal-spacing path
        self.assertAlmostEqual(cov['overlap_fraction'], (0.0676 - 0.052) / 0.0676, places=12)

    def test_no_position_and_unordered_positions_are_still_refused(self):
        for xs in ([], [0.8, 0.7]):
            with self.assertRaises(ValueError):
                bs.spray_coverage(1.5, 0.052, 0.1306, 0.5235987755982988, 0.2617993877991494,
                                  (), nozzle_positions_m=xs)


class HeaderOfBlocksThroughADiagnosis(unittest.TestCase):
    def test_each_block_is_compared_with_the_published_overlap(self):
        r = bd.diagnose(_case([{'count': 14, 'spacing_m': 0.026},
                               {'count': 14, 'spacing_m': 0.052}]))
        # the spray screen ran and gives the smallest overlap over the nozzles
        cov = r['screens']['spray_coverage']
        self.assertAlmostEqual(cov['overlap_fraction'], 0.2308, places=3)
        rows = _overlap_rows(r)
        self.assertEqual(len(rows), 2)
        fine, coarse = rows
        self.assertIn('26 mm', fine['block'])
        self.assertAlmostEqual(fine['value'], 0.6154, places=3)
        self.assertEqual(fine['verdict'], 'ABOVE_PUBLISHED_LIMIT')
        self.assertIn('52 mm', coarse['block'])
        self.assertAlmostEqual(coarse['value'], 0.2308, places=3)
        self.assertEqual(coarse['verdict'], 'WITHIN_PUBLISHED_RANGE')

    def test_one_block_of_one_nozzle_keeps_the_screens(self):
        r = bd.diagnose(_case([{'count': 1, 'spacing_m': 0.052}]))
        scr = r['screens']
        self.assertNotEqual(scr.get('status'), 'FAILED')
        self.assertNotIn(bd.SCREENS_FAILED_FLAG, r.get('flags', []))
        self.assertEqual(scr['spray_coverage']['nozzle_count'], 1)
        self.assertNotEqual(scr['herringbone'].get('status'), 'NOT_ASSESSABLE')
        rows = _overlap_rows(r)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['verdict'], 'WITHIN_PUBLISHED_RANGE')


if __name__ == '__main__':
    unittest.main()
