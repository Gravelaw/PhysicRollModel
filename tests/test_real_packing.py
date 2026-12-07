"""SPEC30 package 3: a coil that is not solid (packing factor, lap gap or a weighed coil).

No ``diagnose``: the along-coil block through ``coil_course.section`` on the validated along-coil
worked example, the reel arithmetic of ``reel_budget`` and the coil row of ``mill_limits``.
Pins from the planner's prototype [RM 11] (``prototypes/real-machine/real_machine.out``)."""
import copy
import json
import math
from pathlib import Path
import unittest

from physicroll import coil_course as cc
from physicroll import mill_limits as ml
from physicroll import reel_budget as rb
from physicroll.band_diagnosis import validate_case

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'


def _raw(name='along_coil'):
    return json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json')
                      .read_text(encoding='utf-8'))


def _art(name):
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


def _block(packing=None, raw=None):
    raw = copy.deepcopy(raw or _raw())
    if packing is not None:
        raw['setup_check']['along_coil']['packing'] = packing
    return cc.section(validate_case(raw))


def _tl(block, label=F2):
    return block['passes'][label]['timeline']


class PackingFactorTests(unittest.TestCase):
    def test_factor_from_a_lap_gap(self):
        # [RM 11]: 0.5 µm gap at 30, 18, 9 and 6 µm
        for h, phi in ((30e-6, 0.9836), (18e-6, 0.9730), (9e-6, 0.9474), (6e-6, 0.9231)):
            got, _ = cc.packing_factor({'lap_gap_m': 0.5e-6, 'provenance': 'x'}, h)
            self.assertAlmostEqual(got, phi, delta=1e-4)

    def test_factor_entered_is_the_same_for_every_gauge(self):
        for h in (30e-6, 6e-6):
            self.assertEqual(cc.packing_factor({'packing_factor': 0.98, 'provenance': 'x'},
                                               h)[0], 0.98)

    def test_weighed_coil(self):
        p = {'weighed_coil': {'mass_kg': 2269.4, 'outer_diameter_m': 1.0,
                              'inner_diameter_m': 0.30}, 'provenance': 'x'}
        phi, words = cc.packing_factor(p, 30e-6, width_m=1.2)
        self.assertAlmostEqual(phi, 0.98, delta=1e-4)
        self.assertIn('2700 kg/m³', words)
        raw = _raw()
        raw['setup_check']['along_coil']['packing'] = p
        validate_case(raw)
        raw['setup_check']['along_coil']['packing']['weighed_coil']['mass_kg'] = 2400.0
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn('weighs more than a solid coil', str(cm.exception))
        raw['setup_check']['along_coil']['packing']['weighed_coil']['mass_kg'] = 1000.0
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn('not credible', str(cm.exception))


class TimelineTests(unittest.TestCase):
    def test_without_packing_the_committed_timelines(self):
        # the along-coil worked example's F2 (the recipe example's pass is a proposed pass,
        # formed by the recipe search, and is covered by the regeneration of its result)
        committed = _art('along-coil-demo')['setup_check']['along_coil']
        case = validate_case(_raw())
        self.assertNotIn('packing', case['setup_check']['along_coil'])
        self.assertEqual(json.dumps(_tl(cc.section(case)), sort_keys=True),
                         json.dumps(committed['passes'][F2]['timeline'], sort_keys=True))
        self.assertEqual(cc.section(case)['limitations'], committed['limitations'])

    def test_lap_gap_pins(self):
        base = _tl(_block())
        tl = _tl(_block({'lap_gap_m': 0.5e-6, 'provenance': 'assumed'}))
        # [RM 11]: exit strip 39 055 m (-1.64 %), coil time 4029 s (-1.59 %)
        self.assertEqual(round(tl['coil']['exit_length_m']), 39055)
        self.assertAlmostEqual(tl['total_time_s'], 4029, delta=1.0)
        self.assertAlmostEqual(tl['coil']['exit_length_m'] / base['coil']['exit_length_m'] - 1,
                               -0.0164, delta=5e-5)
        pk = tl['coil']['packing']
        self.assertAlmostEqual(pk['entry'], 30 / 30.5, places=12)
        self.assertAlmostEqual(pk['exit'], 18 / 18.5, places=12)
        self.assertAlmostEqual(tl['coil']['solid_exit_length_m'], base['coil']['exit_length_m'],
                               places=6)

    def test_packing_factor_pins(self):
        tl = _tl(_block({'packing_factor': 0.98, 'provenance': 'assumed'}))
        # [RM 11]: 38 912 m and 4015 s
        self.assertEqual(round(tl['coil']['exit_length_m']), 38912)
        self.assertAlmostEqual(tl['total_time_s'], 4015, delta=1.0)

    def test_limitations_sentence_in_the_output_only(self):
        b = _block({'packing_factor': 0.98, 'provenance': 'assumed'})
        self.assertTrue(any(s.startswith('Packing as you entered it') for s in b['limitations']))
        self.assertFalse(any('no packing factor' in s for s in b['limitations']))
        self.assertTrue(any('no packing factor' in s for s in cc.LIMITATIONS))

    def test_two_gaps_refused(self):
        raw = _raw()
        raw['setup_check']['along_coil']['packing'] = {'lap_gap_m': 1e-6, 'provenance': 'x'}
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        msg = str(cm.exception)
        self.assertIn('setup_check.along_coil.packing.lap_gap_m', msg)
        self.assertIn('width_model.coil_thermal.interlayer_gap_m', msg)

    def test_one_form_only(self):
        raw = _raw()
        raw['setup_check']['along_coil']['packing'] = {'lap_gap_m': 5e-7, 'packing_factor': 0.9,
                                                       'provenance': 'x'}
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn('one of', str(cm.exception))
        for bad, text in (({'packing_factor': 0.4, 'provenance': 'x'}, 'packing_factor'),
                          ({'lap_gap_m': 2e-5, 'provenance': 'x'}, 'lap_gap_m'),
                          ({'packing_factor': 0.9}, 'provenance')):
            raw['setup_check']['along_coil']['packing'] = bad
            with self.assertRaises(ValueError) as cm:
                validate_case(raw)
            self.assertIn(text, str(cm.exception))


class ReelAndMassTests(unittest.TestCase):
    def test_reel_inertia_is_phi_times_the_coil_term(self):
        b, R, r = 1.2, 0.5, 0.15
        coil = rb.coil_inertia_reel_shaft_kg_m2(b, R, r)
        self.assertAlmostEqual(rb.coil_inertia_reel_shaft_kg_m2(b, R, r, packing_factor=0.98),
                               0.98 * coil, places=9)
        solid = rb.reel_inertia_reel_shaft_kg_m2(0.5, 2.0, b, R, r)
        packed = rb.reel_inertia_reel_shaft_kg_m2(0.5, 2.0, b, R, r, packing_factor=0.98)
        self.assertAlmostEqual(solid - packed, 0.02 * coil, delta=1e-9 * solid)
        self.assertEqual(rb.reel_inertia_reel_shaft_kg_m2(0.0, 1.0, b, R, r),
                         rb.reel_inertia_reel_shaft_kg_m2(0.0, 1.0, b, R, r, packing_factor=None))

    def test_exit_coil_mass_row_carries_phi(self):
        raw = _raw()
        case0 = validate_case(raw)
        raw['setup_check']['along_coil']['packing'] = {'lap_gap_m': 0.5e-6, 'provenance': 'x'}
        case = validate_case(raw)
        c0, c1 = ml.coil_quantities(case0), ml.coil_quantities(case)
        h = case['pass']['exit_thickness_m']
        phi = h / (h + 0.5e-6)
        self.assertNotIn('packing_factor', c0)
        self.assertAlmostEqual(c1['packing_factor'], phi, places=12)
        self.assertAlmostEqual(c1['exit_coil_mass_kg'], phi * c0['exit_coil_mass_kg'], places=6)


if __name__ == '__main__':
    unittest.main()
