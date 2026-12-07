"""SPEC19 package 10, the engine tests of the coil-winding section (split from
``tests/test_band_coil_winding.py`` for the 50 s limit per module; the case helpers live
there)."""
import copy
import json
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_width as bw
from physicroll.band_report import render_band_report
from tests.test_band_coil_winding import LAWS, _case


class Section(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.off = bd.diagnose(_case())
        cls.on = bd.diagnose(_case(layers=40))

    def test_section_filled_beside_the_linear_criterion(self):
        cw = self.on['width']['coil_winding']
        self.assertEqual(cw['status'], bw.CW_STATUS)
        self.assertIn('linear coil criterion', cw['used_by_the_evidence'])
        # SPEC29 package 5: an entered law now reads "a law you entered" (one law is published)
        self.assertIn('a law you entered', cw['stack_sentence'])
        srcs = [b['source'] for b in cw['beside_linear_criterion']]
        self.assertIn('incoming ridge', srcs)
        for b in cw['beside_linear_criterion']:
            self.assertIn('linear_status', b)
            self.assertIn('effective_compaction_factor', b)
        self.assertIn(bw.CW_FLAG_STACK, self.on['flags'])
        self.assertGreaterEqual(len(cw['lanes']), 4)
        self.assertLessEqual(len(cw['radius_m']), bw.CW_MAX_RADII)
        self.assertIn('with_mechanical_profile', cw['after_unwinding'])

    def test_absent_key_changes_nothing_and_ridge_evidence_is_identical(self):
        self.assertTrue(self.off['width']['coil_winding']['not_supplied'])
        a, b = copy.deepcopy(self.on), copy.deepcopy(self.off)
        for r in (a, b):
            r['width'].pop('coil_winding')
            r['flags'] = [f for f in r['flags'] if f not in bw.CW_TOP_FLAGS]
            r['inputs']['width_model'].pop('coil_winding')
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_report_renders(self):
        html = render_band_report(self.on)
        self.assertIn('Winding the coil lane by lane', html)
        self.assertNotIn('Winding the coil lane by lane', render_band_report(self.off))

    def test_validation(self):
        for cw, msg in (({'provenance': 'x'}, 'press test'),
                        ({'radial_law': LAWS['isotropic']}, 'provenance'),
                        ({'radial_law': LAWS['isotropic'], 'provenance': 'x', 'layers': 10},
                         'layers'),
                        ({'radial_law': LAWS['isotropic'], 'provenance': 'x', 'bogus': 1},
                         'unknown keys')):
            c = _case()
            c['width_model']['coil_winding'] = cw
            with self.assertRaises(ValueError) as cm:
                bd.validate_case(c)
            self.assertIn(msg, str(cm.exception))
        c = _case()
        c['width_model']['coil'] = None
        c['width_model']['coil_winding'] = {'radial_law': LAWS['isotropic'], 'provenance': 'x'}
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(c)
        self.assertIn('needs width_model.coil', str(cm.exception))

    def test_flags_have_plain_sentences(self):
        for f in bw.CW_TOP_FLAGS:
            self.assertIn(f, bpl.FLAGS)


class IroningRollWithoutWebTension(unittest.TestCase):
    def test_film_estimate_does_not_discard_the_winding(self):
        # before: the air-film estimate raised on the zero baseline tension and the completed
        # winding result became FAILED
        c = _case(layers=20, thickness_profile={'positions_m': [0.0, 0.75, 1.5],
                                                'thickness_deviation_m': [0.0, 0.0, 0.0]},
                  ironing_roll={'load_per_width_n_m': 500.0, 'traction_coefficient': 0.1})
        c['width_model']['coil']['winding_tension_pa'] = 0.0
        r = bd.diagnose(c)
        cw = r['width']['coil_winding']
        self.assertEqual(cw['status'], bw.CW_STATUS)
        self.assertGreater(cw['nip']['wound_in_tension_pa'], 0)
        self.assertTrue(cw['per_lane'])
        ae = cw['air_entrainment']
        self.assertEqual(ae['status'], 'NOT_ASSESSABLE')
        self.assertIn('no web tension at the wrap', ae['reason'])
        render_band_report(r)
        bpl.plain_summary(r)

    def test_film_uses_the_web_tension(self):
        r = bd.diagnose(_case(layers=20, ironing_roll={'load_per_width_n_m': 500.0,
                                                       'traction_coefficient': 0.1}))
        ae = r['width']['coil_winding']['air_entrainment']
        self.assertEqual(ae['tension_used_pa'], 20e6)          # the baseline, not the nip's
        self.assertIn('web tension at the wrap', ae['tension_basis'])


if __name__ == '__main__':
    unittest.main()
