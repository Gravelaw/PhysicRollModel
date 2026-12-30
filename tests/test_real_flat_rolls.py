"""SPEC30 package 2: results made with flat rolls say so; the published crowns as a reference.

From the committed results and the mill-data demo pass through ``band_roll_stack.section``
only (quick numerics, pointwise level only). The mark is information: it changes no number,
status, margin or score (``verify_additive.py`` shows added keys only)."""
import html
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from physicroll import band_roll_stack as brs
from physicroll import band_width as bw
from physicroll import setup_check as sc
from physicroll.band_diagnosis import validate_case
from physicroll.band_plain import FORBIDDEN
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = before_a12.path('mill_data')
QUICK = {'body_slice_m': 0.04, 'edge_zone_m': 0.06, 'edge_slice_m': 0.02,
         'overhang_slice_m': 0.02}
WITH_STACK = ('along-coil-demo', 'mill-data-demo', 'recipe-demo', 'setup-check-demo',
              'setup-check-forces-demo')
WITH_SETUP = ('along-coil-demo', 'recipe-demo', 'setup-check-demo', 'setup-check-forces-demo')
WITH_CROWN = ('along-coil-demo', 'recipe-demo')
WITHOUT_STACK = ('battery-foil-demo', 'bearing-order-demo', 'lengthwise-bands-demo',
                 'realistic-header-demo', 'thin-gauge-chatter-demo', 'product-survey')
STACK_ROWS = ('thickness', 'flatness', 'bending_range', 'roll_kiss', 'edge_tension')


def _art(name):
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


def _keys(obj, key, path=''):
    """Every path in ``obj`` at which a dict carries ``key``."""
    out = []
    if isinstance(obj, dict):
        if key in obj:
            out.append(path)
        for k, v in obj.items():
            out += _keys(v, key, f'{path}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += _keys(v, key, f'{path}[{i}]')
    return out


def _section(camber=None):
    raw = json.loads(SCEN.read_text(encoding='utf-8'))
    raw['width_model']['roll_stack']['numerics'] = dict(QUICK)
    if camber:
        raw['width_model']['roll_stack'].update(camber)
    case = validate_case(raw)
    art = _art('mill-data-demo')
    bite = SimpleNamespace(**art['bite'])
    w = case['width_model']
    sp = bw.shape_params(case, bite, w)
    sp['kernel_inputs'] = None
    return case, brs.section(case, w, sp, art['width']['thermal_steady'],
                             art['width']['shape']['width_coupling'], bite, ('bending',))


class CommittedResultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = {n: _art(n) for n in WITH_STACK + WITHOUT_STACK}

    def test_the_mark_in_the_five_results_with_a_roll_stack(self):
        for n in WITH_STACK:
            gc = self.r[n]['width']['roll_stack']['cambers']['ground_camber']
            self.assertIs(gc['entered'], False, n)
            self.assertEqual(gc['which'], [], n)
            self.assertEqual(gc['sentence'], brs.FLAT_ROLLS_SENTENCE, n)
            self.assertEqual(gc['published_crowns']['text'], brs.PUBLISHED_CROWNS['text'], n)
            self.assertEqual([s['id'] for s in gc['published_crowns']['sources']],
                             ['RG1', 'RG2', 'RG3'])
            # the flag is kept out of the roll-stack flags (see the hand back of package 2)
            self.assertNotIn('ROLL_STACK_FLAT_ROLLS_NO_CAMBER_ENTERED',
                             json.dumps(self.r[n]))

    def test_absent_from_the_results_without_a_roll_stack(self):
        for n in WITHOUT_STACK:
            for key in ('ground_camber', 'camber_basis'):
                self.assertEqual(_keys(self.r[n], key), [], n)

    def test_rows_that_read_the_stack_carry_the_basis(self):
        for n in WITH_SETUP:
            seen = set()
            for p in self.r[n]['setup_check']['passes']:
                for row in p['rows']:
                    cb = row.get('camber_basis')
                    if cb is None:
                        continue
                    self.assertIn(row['class_id'], STACK_ROWS + ('profile',), n)
                    self.assertEqual(cb, {'entered': False, 'sentence': brs.FLAT_ROLLS_SHORT})
                    seen.add(row['class_id'])
            # the edge tension is not assessed on every pass of these mills (the edge would be
            # slack), so it need not be among the rows that read the stack
            self.assertTrue({'flatness', 'bending_range', 'roll_kiss'} <= seen, (n, seen))

    def test_crown_block_carries_the_record(self):
        for n in WITH_CROWN:
            ps = self.r[n]['setup_check']['along_coil']['passes']
            crowns = [e['crown'] for e in ps.values() if e['crown'].get('status') == 'COMPUTED']
            self.assertTrue(crowns, n)
            for c in crowns:
                self.assertIs(c['ground_camber']['entered'], False)

    def test_reports_carry_one_sentence(self):
        s = html.escape(brs.FLAT_ROLLS_SENTENCE, quote=False)
        for n in WITH_STACK:
            text = (ART / f'{n}.report.html').read_text(encoding='utf-8')
            self.assertEqual(text.count(s), 2 if n in WITH_SETUP else 1, n)
        for n in WITHOUT_STACK:
            text = (ART / f'{n}.report.html').read_text(encoding='utf-8')
            self.assertNotIn('Made with flat rolls', text, n)


class FunctionTests(unittest.TestCase):
    def test_words_are_plain(self):
        for t in (brs.FLAT_ROLLS_SENTENCE, brs.FLAT_ROLLS_SHORT, brs.PUBLISHED_CROWNS['text'],
                  *brs.FLAT_ROLL_SENTENCES.values()):
            self.assertEqual([w for w in FORBIDDEN if w in t.lower()], [])
            self.assertNotIn('None', t)

    def test_one_camber_entered(self):
        g = brs.ground_camber({'work_roll_ground_camber': {'form': 'parabolic'},
                               'backup_roll_ground_camber': None})
        self.assertEqual((g['entered'], g['which']), (True, ['work_roll_ground_camber']))
        self.assertIn('The backup rolls are taken as ground flat', g['sentence'])
        g = brs.ground_camber({'backup_roll_ground_camber': {'form': 'parabolic'}})
        self.assertIn('The work rolls are taken as ground flat', g['sentence'])
        g = brs.ground_camber({'work_roll_ground_camber': {}, 'backup_roll_ground_camber': {}})
        self.assertIsNone(g['sentence'])
        self.assertTrue(g['entered'])

    def test_section_with_a_work_roll_camber(self):
        camber = {'work_roll_ground_camber': {'form': 'parabolic',
                                              'radius_amplitude_m': 20e-6}}
        case, sec = _section(camber)
        gc = sec['cambers']['ground_camber']
        self.assertIs(gc['entered'], True)
        self.assertEqual(gc['which'], ['work_roll_ground_camber'])
        self.assertEqual(gc['sentence'], brs.FLAT_ROLL_SENTENCES['work_roll_ground_camber'])
        # no camber_basis on the set-up rows of such a case
        row = sc._flat_rolls(SimpleNamespace(case=case), {})
        self.assertNotIn('camber_basis', row)

    def test_section_without_camber(self):
        case, sec = _section()
        gc = sec['cambers']['ground_camber']
        self.assertIs(gc['entered'], False)
        self.assertEqual(gc['sentence'], brs.FLAT_ROLLS_SENTENCE)
        row = sc._flat_rolls(SimpleNamespace(case=case), {})
        self.assertEqual(row['camber_basis']['sentence'], brs.FLAT_ROLLS_SHORT)


if __name__ == '__main__':
    unittest.main()
