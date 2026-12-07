"""SPEC29 package 5: the published stack law for wound foil (L2-OND20, digitised in N.R1).

The named law against the digitised points of Fig. 7 (the research's residual as tolerance),
the default path of the engine's winding section with its gauge band and pressure range, the
flags inside the section, and an entered law giving the same numbers as before. Direct calls of
``band_width.coil_winding_section`` on a small fixture (no ``diagnose``), under 10 s.
"""
import csv
import json
import math
import unittest
from pathlib import Path

from physicroll import band_width as bw
from physicroll import limitations as lim
from physicroll import wound_roll as wr

ROOT = Path(__file__).resolve().parents[1]
POINTS = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'prototypes' / 'literature-reread'
          / 'ond20_fig7_digitised.csv')
PUB = {'kind': 'published', 'name': wr.OND20_LAW}


def _loading_points():
    with POINTS.open(encoding='utf-8') as fh:
        return [(float(r['pressure_mpa']), float(r['radial_modulus_mpa']))
                for r in csv.DictReader(fh) if r['series'] == 'loading_5.72mm_dic']


def _section(exit_m, tension_pa, law=None, air=None):
    coil = {'inner_radius_m': 0.1, 'outer_radius_m': 0.3, 'winding_tension_pa': tension_pa,
            'compaction_factor': None}
    cw = {'provenance': 'unit test', 'layers': 40,
          'thickness_profile': {'positions_m': [0.0, 0.5, 1.0],
                                'thickness_deviation_m': [0.0, 1e-7, 0.0]}}
    if law is not None:
        cw['radial_law'] = law
    if air is not None:
        cw['air'] = air
    v = bw.validate_coil_winding(cw, coil, exit_thickness_m=exit_m)
    case = {'material': {'youngs_modulus_pa': 70e9, 'yield_stress_pa': 160e6},
            'pass': {'exit_thickness_m': exit_m, 'exit_speed_m_s': 10.0}}
    return bw.coil_winding_section(case, {'coil': coil, 'coil_winding': v}, {}, 0.5, 1.0)


class NamedLaw(unittest.TestCase):
    def test_constants_units_range_and_source(self):
        rec = wr.published_law_record(wr.OND20_LAW)
        self.assertEqual((rec['k2'], rec['k1_pa']), (76.5, 0.50e6))
        self.assertEqual(rec['pressure_range_pa'], [0.4e6, 3.8e6])
        self.assertEqual((rec['gauge_m'], rec['alloy']), (13e-6, '8079'))
        self.assertEqual((rec['source'], rec['read_level']), ('L2-OND20', 'FT'))
        self.assertIn('digitised', rec['read_note'])
        self.assertEqual(rec['mark'], 'one measured law, one gauge')
        self.assertIn('no unloading', rec['unloading'])
        json.dumps(rec)

    def test_against_the_digitised_points(self):
        pts = _loading_points()
        self.assertEqual(len(pts), 69)
        rel = [wr.radial_modulus_pa(PUB, p * 1e6, hoop_modulus_pa=70e9) / (e * 1e6) - 1
               for p, e in pts]
        # N.R1: relative rms 2.9 %, largest residual 8.7 %; a 10 % tolerance covers every point
        self.assertLess(max(abs(r) for r in rel), 0.10)
        rms = math.sqrt(sum(r * r for r in rel) / len(rel))
        self.assertAlmostEqual(rms, 0.029, delta=0.002)
        # three test pressures of the note: 76.4 / 191.0 / 305.7 MPa with the unrounded fit
        # (K2 76.45, K1 0.4990 MPa); the rounded constants of the tool give 76.5 / 191.3 / 306.0
        for p, want in ((0.5, 76.4), (2.0, 191.0), (3.5, 305.7)):
            got = wr.radial_modulus_pa(PUB, p * 1e6, hoop_modulus_pa=70e9) / 1e6
            self.assertAlmostEqual(got, want, delta=0.002 * want)

    def test_same_numbers_as_the_pfeiffer_law_it_names(self):
        pf = {'kind': 'pfeiffer', 'k1_pa': 0.50e6, 'k2': 76.5}
        for p in (0.0, 1e5, 2e6, 9e6):
            self.assertEqual(wr.radial_modulus_pa(PUB, p, hoop_modulus_pa=70e9),
                             wr.radial_modulus_pa(pf, p, hoop_modulus_pa=70e9))

    def test_validation_and_module_has_no_default(self):
        self.assertEqual(wr.validate_radial_law(PUB), PUB)
        with self.assertRaises(ValueError):
            wr.validate_radial_law({'kind': 'published', 'name': 'other'})
        with self.assertRaises(ValueError):
            wr.validate_radial_law({'kind': 'published', 'name': wr.OND20_LAW, 'k2': 1.0})
        with self.assertRaises(ValueError) as cm:
            wr.validate_radial_law(None)
        self.assertIn('press test', str(cm.exception))
        self.assertIn(wr.OND20_LAW, str(cm.exception))

    def test_module_flags(self):
        r = wr.wind_uniform(core_radius_m=0.1, outer_radius_m=0.2, thickness_m=13e-6,
                            winding_tension_pa=10e6, hoop_modulus_pa=70e9, poisson_ratio=0.33,
                            radial_law=PUB, layers=40)
        self.assertIn(wr.FLAG_STACK_PUBLISHED, r['flags'])
        self.assertNotIn(wr.FLAG_STACK_LAW, r['flags'])


class EngineSection(unittest.TestCase):
    def test_default_inside_the_range(self):
        cw = _section(13e-6, 10e6)
        self.assertEqual(cw['status'], bw.CW_STATUS)
        self.assertEqual(cw['radial_law'], PUB)
        sl = cw['stack_law']
        self.assertEqual(sl['origin'], 'default')
        self.assertFalse(sl['outside_measured_pressures'])
        self.assertTrue(0.4e6 <= sl['peak_pressure_pa'] <= 3.8e6)
        self.assertGreater(sl['wound_length_share_below_range'], 0.0)
        self.assertIn('one measured law, one gauge', sl['sentence'])
        self.assertIn(wr.FLAG_STACK_PUBLISHED, cw['flags'])
        self.assertNotIn(bw.CW_FLAG_STACK, cw['flags'])
        self.assertIn('76.5', cw['stack_sentence'])
        self.assertIn('L2-OND20', cw['stack_sentence'])

    def test_default_withdrawn_outside_the_measured_pressures(self):
        cw = _section(13e-6, 30e6)
        self.assertEqual(cw['status'], 'NOT_ASSESSABLE')
        self.assertIn('0.4 to 3.8 MPa', cw['reason'])
        self.assertTrue(cw['stack_law']['outside_measured_pressures'])
        self.assertGreater(cw['stack_law']['peak_pressure_pa'], 3.8e6)
        self.assertNotIn(wr.FLAG_STACK_PUBLISHED, cw['flags'])

    def test_chosen_by_name_outside_range_and_gauge_carries_its_flags(self):
        cw = _section(13e-6, 30e6, law=PUB)
        self.assertEqual(cw['status'], bw.CW_STATUS)
        self.assertEqual(cw['stack_law']['origin'], 'entered_by_name')
        self.assertIn(wr.FLAG_STACK_OUTSIDE_PRESSURES, cw['flags'])
        cw = _section(30e-6, 10e6, law=PUB)
        self.assertEqual(cw['status'], bw.CW_STATUS)
        self.assertIn(wr.FLAG_STACK_OTHER_GAUGE, cw['flags'])
        self.assertIn('outside the 9 to 20 µm', cw['stack_law']['sentence'])

    def test_no_default_away_from_the_gauge(self):
        coil = {'inner_radius_m': 0.1, 'outer_radius_m': 0.3, 'winding_tension_pa': 10e6,
                'compaction_factor': None}
        for gauge in (30e-6, 8e-6, None):
            with self.assertRaises(ValueError) as cm:
                bw.validate_coil_winding({'provenance': 'x'}, coil, exit_thickness_m=gauge)
            self.assertIn('press test', str(cm.exception))
            self.assertIn(wr.OND20_LAW, str(cm.exception))
        # inside the band the law stays None in the validated input (applied in the section)
        v = bw.validate_coil_winding({'provenance': 'x'}, coil, exit_thickness_m=13e-6)
        self.assertIsNone(v['radial_law'])

    def test_entered_law_bit_for_bit_and_reworded(self):
        law = {'kind': 'pfeiffer', 'k1_pa': 0.50e6, 'k2': 76.5}
        a, b = _section(13e-6, 10e6, law=law), _section(13e-6, 10e6)
        self.assertEqual(json.dumps(a['per_lane']), json.dumps(b['per_lane']))
        self.assertEqual(a['pressure_pa'], b['pressure_pa'])
        self.assertIn(bw.CW_FLAG_STACK, a['flags'])
        self.assertNotIn('stack_law', a)
        self.assertIn('a law you entered', a['stack_sentence'])

    def test_air_bounds_with_the_default(self):
        cw = _section(13e-6, 10e6, air={'mode': 'both'})
        self.assertEqual(cw['status'], bw.CW_STATUS)
        self.assertIn('entrained_film', cw['air_cases'])

    def test_flags_stay_inside_the_section_and_are_registered(self):
        for f in wr.STACK_LAW_FLAGS:
            self.assertNotIn(f, bw.CW_TOP_FLAGS)
            # SPEC29 package 19: translated by the app now, so registered in FLAG_REGISTER
            # (moved from BLOCK_FLAG_REGISTER with the same row)
            self.assertEqual(lim.FLAG_REGISTER[f], ('L-COIL-09',))
            self.assertNotIn(f, lim.BLOCK_FLAG_REGISTER)
        doc = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        index = lim.block_text(doc, 'flag-index')
        for f in wr.STACK_LAW_FLAGS:
            self.assertIn(f'| `{f}` |', index)


if __name__ == '__main__':
    unittest.main()
