"""Typical spray headers per mill class (SPEC29 package 10): ``spray_rows.TYPICAL_HEADERS`` and
``typical_header``. Data and one function; nothing in the engine reads them. Every typical
header validates through ``band_width.validate_width_model`` with a minimal case once the user's
spray coefficient is added; every value carries a tag; the published mixed can-stock header
covers 2132 mm [computed, SH §5]; a barrel shorter than the header is refused."""
import copy
import json
import pathlib
import unittest

from physicroll import band_width as bw
from physicroll import spray_rows as srw

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAGS = ('published', 'assumed', 'derived', 'entered')


def _case(barrel):
    c = json.loads((ROOT / 'scenarios' / 'band_diagnosis_battery_foil.json').read_text())
    w = c['width_model']
    w.pop('nozzle_levels', None)
    w.pop('zone_step_test', None)
    w.pop('flatness_control', None)
    w['blocked_nozzle_indices'], w['events'] = [], []
    w['roll']['barrel_length_m'] = barrel
    return c


def _validate(t, barrel):
    c = _case(barrel)
    h = copy.deepcopy(t['width_model']['spray_header'])
    h['spray_mean_htc_w_m2k'], h['background_htc_w_m2k'] = 3400.0, 50.0    # the user's own
    c['width_model']['spray_header'] = h
    c['width_model']['spray_rows'] = copy.deepcopy(t['width_model']['spray_rows'])
    return bw.validate_width_model(c['width_model'], c['pass'])


class TypicalHeaders(unittest.TestCase):
    def test_every_class_validates_and_is_marked_typical(self):
        for cls in srw.TYPICAL_CLASSES:
            barrel = 2.2 if cls == 'can_stock_mixed' else 1.5
            for opt in srw.TYPICAL_HEADERS[cls]['rows']:
                t = srw.typical_header(cls, barrel, rows=opt)
                self.assertEqual(t['provenance'], srw.TYPICAL_PROVENANCE)
                self.assertIn("not your mill's", t['provenance'])
                h = t['width_model']['spray_header']
                self.assertNotIn('spray_mean_htc_w_m2k', h)     # never a default coefficient
                self.assertNotIn('background_htc_w_m2k', h)
                v = _validate(t, barrel)
                self.assertGreater(len(bw._Thermal({'pass': _case(barrel)['pass']}, v, 0.0,
                                                   0.0).positions), 10, cls)

    def test_every_value_carries_a_tag(self):
        for cls, t in srw.TYPICAL_HEADERS.items():
            out = srw.typical_header(cls, 2.2)
            for key, v in out['values'].items():
                self.assertIn(v['tag'], TAGS, (cls, key))
                if v['tag'] == 'published':
                    self.assertTrue(v['source'] and v['read_level'] in ('FT', 'EX', 'AB', 'VP'),
                                    (cls, key))
                else:
                    self.assertTrue(v['note'], (cls, key))
            for opt in t['rows'].values():
                self.assertIn(opt['tag'], TAGS)
        foil = srw.TYPICAL_HEADERS['foil_mill']
        self.assertEqual((foil['nozzle_pitch_m']['source'], foil['nozzle_pitch_m']['read_level']),
                         ('SN6', 'VP'))
        self.assertEqual(foil['standoff_m']['tag'], 'assumed')
        self.assertEqual(foil['flow_per_nozzle_m3_s']['tag'], 'assumed')
        four = srw.TYPICAL_HEADERS['four_high_cold']
        self.assertAlmostEqual(four['flow_per_nozzle_m3_s']['value'], 31.6 / 60000, delta=1e-15)
        self.assertEqual(four['side']['source'], 'SN14')
        self.assertEqual(srw.TYPICAL_HEADERS['six_high_cold']['nozzle_pitch_m']['tag'], 'assumed')
        self.assertIsNone(srw.TYPICAL_HEADERS['six_high_cold']['side']['value'])

    def test_can_stock_mixed_header(self):
        t = srw.typical_header('can_stock_mixed', 2.2)
        v = _validate(t, 2.2)
        lay = v['spray_header']['layout']
        self.assertAlmostEqual(lay['covered_length_m'], 2.132, delta=1e-12)   # [computed, SH §5]
        self.assertEqual(lay['nozzle_count'], 66)
        self.assertEqual(lay['words'], '25 at 26 mm, 16 at 52 mm, 25 at 26 mm')
        self.assertEqual(t['values']['blocks']['source'], 'SH-1')
        self.assertIn('outside the single-stand screen', t['note'])

    def test_fine_edges_parameter_and_rows(self):
        t = srw.typical_header('foil_mill_fine_edges', 1.5)
        self.assertEqual(t['values']['edge_nozzles_per_side']['tag'], 'assumed')
        blocks = t['width_model']['spray_header']['blocks']
        self.assertEqual([b['spacing_m'] for b in blocks], [0.026, 0.052, 0.026])
        t9 = srw.typical_header('foil_mill_fine_edges', 1.5, edge_nozzles_per_side=9,
                                rows='basic_and_selective')
        self.assertEqual(t9['values']['edge_nozzles_per_side']['tag'], 'entered')
        self.assertEqual(t9['width_model']['spray_header']['blocks'][0]['count'], 9)
        self.assertEqual([r['role'] for r in t9['width_model']['spray_rows']['rows']],
                         ['basic', 'selective'])
        v = _validate(t9, 1.5)
        self.assertEqual(len(v['spray_rows']['rows']), 2)
        self.assertEqual(srw.typical_header('foil_mill', 1.5)['width_model']['spray_rows'], None)

    def test_refusals(self):
        with self.assertRaises(ValueError) as cm:
            srw.typical_header('can_stock_mixed', 2.0)
        self.assertIn('2.132 m', str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            srw.typical_header('foil_mill_fine_edges', 0.3, edge_nozzles_per_side=6)
        self.assertIn('shorter than', str(cm.exception))
        with self.assertRaises(ValueError):
            srw.typical_header('foil_mill', 0.05)
        with self.assertRaises(ValueError):
            srw.typical_header('tandem', 1.5)
        with self.assertRaises(ValueError):
            srw.typical_header('foil_mill', 1.5, rows='two_selective')

    def test_survey_presets_unchanged(self):
        from physicroll import band_survey_mills as bsm
        text = pathlib.Path(bsm.__file__).read_text(encoding='utf-8')
        self.assertNotIn('typical_header', text)        # O15: the presets stay as they are


if __name__ == '__main__':
    unittest.main()
