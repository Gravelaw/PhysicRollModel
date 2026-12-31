"""SPEC30 package 8: the set-up table and the full-length roll model; one-sided facts beside the
rows; the thickness row says why.

Two quick lean set-up runs of the along-coil example cut to F1 and F2 (one worker each), run at
once in a spawn pool of two: the strip 10 mm off centre, and the header fed at the near end with
6.8 % (the fixture of package 7). Pinned against the planner's prototype [RM 8]
(``prototypes/real-machine/real_machine.out``): off centre the tilt for a level strip is
6.399 µm pointwise and 6.505 µm kernel and the rolls touch with 287.3 / 250.0 kN pointwise (to
1 %); the thickness row says why; the five rows of issue 65 keep their reason. With the
one-sided header the rows carry 0.927 µm beside them, and their values are the half-model values
of the prototype's run without the trigger (bending 302634.6418070617 N, flatness
558.3292465359165 I-units). Without the full-length model no row has the key: every committed
result regenerates byte for byte (hand back of package 8)."""
import copy
import json
import multiprocessing
from pathlib import Path
import unittest

from physicroll import setup_check as sc
from physicroll.band_plain import FORBIDDEN
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
FEED = {'end': 'near', 'pressure_fall_fraction': 0.068, 'provenance': 'test'}
ROWS = ('bending_range', 'roll_kiss', 'flatness', 'edge_tension')


def _case(kind):
    c = json.loads((before_a12.path('along_coil'))
                   .read_text(encoding='utf-8'))
    c['setup_check']['route_labels'] = [F1, F2]
    c['setup_check']['per_pass_workers'] = 1
    if kind == 'off_centre':
        c['width_model']['strip_centre_m'] = c['width_model']['roll']['barrel_length_m'] / 2 + 0.010
    else:
        c['width_model']['spray_header']['feed'] = FEED
    return kind, c


def _run(item):
    kind, case = item
    from physicroll import band_diagnosis as bd
    from physicroll.band_plain import apply_profile
    case, _ = apply_profile(case, 'quick')
    return kind, json.loads(bd.result_json(bd.diagnose(copy.deepcopy(case), path='setup')))


def _rows(r, label):
    p = next(x for x in r['setup_check']['passes'] if x['label'] == label)
    return {x['class_id']: x for x in p['rows']}


class FullLengthRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = multiprocessing.get_context('spawn')
        with ctx.Pool(2) as pool:
            cls.r = dict(pool.map(_run, [_case('off_centre'), _case('feed')]))

    def test_off_centre_pins(self):
        rows = _rows(self.r['off_centre'], F2)
        f = rows['bending_range']['one_sided']['levels']
        self.assertAlmostEqual(abs(f['pointwise']['tilt_for_level_strip_m']) * 1e6, 6.399,
                               delta=0.01 * 6.399)
        self.assertAlmostEqual(abs(f['kernel']['tilt_for_level_strip_m']) * 1e6, 6.505,
                               delta=0.01 * 6.505)
        self.assertAlmostEqual(f['pointwise']['kiss_force_near_side_n'] / 1e3, 287.3,
                               delta=2.873)
        self.assertAlmostEqual(f['pointwise']['kiss_force_far_side_n'] / 1e3, 250.0, delta=2.5)
        self.assertEqual(f['pointwise']['reasons'], ['off_centre'])
        for cid in ROWS:
            self.assertEqual(rows[cid]['status'], 'NOT_ASSESSABLE', cid)
            self.assertIn(sc.OFF_CENTRE_ROW_REASON, rows[cid]['reason'], cid)
            self.assertIn('one_sided', rows[cid], cid)

    def test_thickness_row_says_why(self):
        th = _rows(self.r['off_centre'], F2)['thickness']
        self.assertEqual(th['rolls_touching_reason'], sc.OFF_CENTRE_THICKNESS_REASON)
        self.assertIn('the strip does not run on the barrel centre', th['sentence'])
        self.assertNotIn('the other response is not available', th['sentence'])

    def test_one_sided_header(self):
        rows = _rows(self.r['feed'], F2)
        for cid in ROWS:
            os_ = rows[cid]['one_sided']
            self.assertAlmostEqual(abs(os_['levels']['pointwise']['tilt_for_level_strip_m'])
                                   * 1e6, 0.927, delta=0.02 * 0.927, msg=cid)
            self.assertIn('0.927 µm of tilt for a level strip (pointwise level)', os_['sentence'])
        self.assertIn('one_sided', rows['thickness'])
        # the half model's values, as the prototype's run without the trigger [RM 8]
        self.assertEqual(rows['bending_range']['status'], 'WITHIN_FOR_EVERY_ESTIMATE')
        self.assertAlmostEqual(rows['bending_range']['value'], 302634.6418070617,
                               delta=1e-9 * 302634.6)
        self.assertEqual(rows['flatness']['status'], 'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED')
        self.assertAlmostEqual(rows['flatness']['value'], 558.3292465359165, delta=1e-9 * 558.3)
        self.assertEqual(rows['roll_kiss']['status'], 'OUTSIDE_FOR_EVERY_ESTIMATE')

    def test_block(self):
        for kind in ('off_centre', 'feed'):
            b = self.r[kind]['setup_check']['full_length']
            self.assertEqual([p['label'] for p in b['passes']], [F1, F2])
            self.assertIn('not compared with a mill', b['statement'])
            text = ' '.join(p['sentence'] for p in b['passes']).lower()
            self.assertEqual([w for w in FORBIDDEN if w in text], [])
        self.assertEqual(self.r['feed']['setup_check']['full_length']['passes'][0]['reasons'],
                         ['one_sided_header'])

    def test_report_part(self):
        from physicroll import band_report
        html = band_report.render_band_report(self.r['feed'])
        self.assertIn('<summary>The full-length roll model beside the rows</summary>', html)

    def test_no_full_length_no_key(self):
        r = json.loads((ROOT / 'artifacts' / 'band_diagnosis' / 'along-coil-demo.result.json')
                       .read_text(encoding='utf-8'))
        self.assertNotIn('full_length', r['setup_check'])
        for p in r['setup_check']['passes']:
            for row in p['rows']:
                self.assertNotIn('one_sided', row)


if __name__ == '__main__':
    unittest.main()
