"""SPEC29 package 6: flow-stress references. The battery-foil hardening values of L2-FAN22 and
the named preset fitted to them (never a default), the storage-softening context line of the
softening rule, and the published bounds of the rate term beside an entered factor. No
``diagnose``."""
import copy
import json
import math
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_products as bpr
from physicroll import bite_tribology as bt
from physicroll import recipe_rules as rr

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
K = 2 / math.sqrt(3)
HARDENING = {'law': 'voce', 'provenance': 'synthetic Voce parameters (test)',
             'initial_stress_pa': 120e6, 'saturation_stress_pa': 260e6,
             'characteristic_strain': 0.6, 'stage_iv_slope_pa': 10e6,
             'prior_equivalent_strain': 0.0, 'reference_thickness_m': 0.002,
             'use_computed_flow_stress': True}
RT = {'rate_sensitivity': 0.027, 'reference_strain_rate_per_s': 1e-3,
      'temperature_coefficient_per_k': 0.0, 'reference_temperature_k': 293.15,
      'rate_sensitivity_slope_per_k': 0.0, 'provenance': 'test', 'use_rate_temperature': False}


def result(stem):
    return json.loads((ART / f'{stem}.result.json').read_text(encoding='utf-8'))


class HardeningReferencesTest(unittest.TestCase):
    def test_printed_tables(self):
        a, b = bpr.HARDENING_REFERENCES
        self.assertEqual((a['source'], a['read_level']), ('L2-FAN22', 'FT'))
        self.assertEqual(a['alloy'], '1060 with 0.04 % Cu')
        self.assertEqual(a['thickness_strains'], [3.65, 4.75, 5.73])
        self.assertEqual(a['proof_stress_pa'], [172e6, 183e6, 196e6])
        self.assertEqual(a['tensile_strength_pa'], [186e6, 215e6, 223e6])
        # the strains are computed from the anneal gauges, as the note says
        for g, e in zip(a['anneal_gauges_m'], a['thickness_strains']):
            self.assertAlmostEqual(math.log(g / 13e-6), e, places=2)
        self.assertEqual(b['thickness_strains'], [4.75])
        self.assertEqual(b['proof_stress_range_pa'], [169e6, 211e6])
        self.assertEqual(b['tensile_strength_range_pa'], [193e6, 238e6])
        self.assertIn('2.5', bpr.FAN22_COPPER_STATEMENT)

    def test_preset_validates_and_reproduces_the_points(self):
        p = bpr.HARDENING_PRESETS['battery_1xxx_cu_fan22']
        h = bpr.hardening_preset('battery_1xxx_cu_fan22', prior_equivalent_strain=0.0,
                                 reference_thickness_m=1.5e-3)
        out = bp.validate_hardening(h, {'alloy': '1060', 'temper': 'H18'})
        law = bp.hardening_law(out, {'alloy': '1060', 'temper': 'H18'})
        tol = p['fit']['largest_residual_pa']
        self.assertLess(tol, 1.2e6)                 # the stated residual, about 1.1 MPa
        ref = bpr.HARDENING_REFERENCES[0]
        for e, s in zip(ref['thickness_strains'], ref['proof_stress_pa']):
            self.assertLessEqual(abs(law.stress(K * e) - s), tol + 1e-6, e)
        # through the schedule: annealed at 1.5 mm, rolled to 13 um (equivalent strain 5.48)
        res = bt.schedule_flow_stress([1.5e-3, 13e-6], law)
        self.assertLessEqual(abs(res['passes'][-1]['exit_flow_stress_pa'] - 183e6), tol + 1e-6)
        self.assertIn('never a default', p['provenance'])
        self.assertIn('L-MAT-04', p['sentence'])
        with self.assertRaises(ValueError):
            bpr.hardening_preset('nope', prior_equivalent_strain=0.0, reference_thickness_m=1e-3)

    def test_never_a_default(self):
        # no committed result and no scenario uses the preset
        for p in ART.glob('*.result.json'):
            self.assertNotIn('battery_1xxx_cu_fan22', p.read_text(encoding='utf-8'), p.name)
        for p in (ROOT / 'scenarios').glob('*.json'):
            self.assertNotIn('battery_1xxx_cu_fan22', p.read_text(encoding='utf-8'), p.name)


class StorageSofteningTest(unittest.TestCase):
    def test_only_for_collector_products(self):
        for pid in bpr.THERMAL_COLLECTOR_PRODUCTS:
            s = rr.storage_softening({'material': {'product': pid}})
            self.assertEqual((s['source'], s['read_tag']), ('L2-FAN22', 'FT'))
            self.assertIn('3 to 5 %', s['sentence'])
            self.assertIn('196 → 186 MPa in 4 days', s['sentence'])
            self.assertIn('218 → 211 MPa in 16 days', s['sentence'])
            self.assertNotIn('status', s)
        for pid in ('converter_foil', None):
            self.assertIsNone(rr.storage_softening({'material': {'product': pid}}))

    def test_committed_results(self):
        n = 0
        for p in sorted(ART.glob('*.result.json')):
            r = json.loads(p.read_text(encoding='utf-8'))
            rc = r.get('recipe_checks')
            if not isinstance(rc, dict) or rc.get('not_supplied'):
                continue
            soft = rc['softening']
            n += 1
            self.assertEqual(soft['storage_softening'], rr.STORAGE_SOFTENING, p.name)
            html = (ART / p.name.replace('.result.json', '.report.html')).read_text(
                encoding='utf-8')
            self.assertIn('loses 3 to 5 % of its proof stress', html, p.name)
            self.assertIn(rr.STORAGE_SOFTENING['sentence'], rr.all_sentences(rc))
        self.assertEqual(n, 6)          # SPEC30 package 13: the machine-today example is the sixth


class RateBoundsTest(unittest.TestCase):
    def test_factors_at_three_rates(self):
        for rate in (1e-2, 10.0, 1e4):
            got = {x['id']: x['factor'] for x in bp.published_rate_factors(rate)}
            self.assertAlmostEqual(got['L2-WAN97 1060'], (rate / 10) ** 0.0173)
            self.assertAlmostEqual(got['L2-WAN97 1100'], (rate / 10) ** 0.0309)
            self.assertAlmostEqual(got['TM-LB1'], (rate / 1e-2) ** 0.027)
            self.assertIsNone(got['L2-TAN09'])       # read by eye: not entered as a value
        self.assertAlmostEqual(bp.published_rate_factors(1e4)[2]['factor'], 1.45, places=2)
        tan = next(t for t in bp.PUBLISHED_RATE_TERMS if t['id'] == 'L2-TAN09')
        self.assertIn('by eye', tan['note'])
        self.assertIsNone(tan['value'])

    def test_block_with_an_entered_factor_only(self):
        raw = json.loads((ROOT / 'scenarios' / 'band_diagnosis_bearing_order.json')
                         .read_text(encoding='utf-8'))
        raw['case_schema'] = bd.CASE_SCHEMA_V2
        for key in bd.bw.OBS_V2_KEYS:
            raw['observation'].setdefault(key, None)
        raw['hardening'] = dict(HARDENING)
        plain = bd.validate_case(copy.deepcopy(raw))
        raw['hardening']['rate_temperature'] = dict(RT)
        case = bd.validate_case(raw)
        a = bp.flow_stress_section(plain, plain['hardening'])
        b = bp.flow_stress_section(case, case['hardening'])
        self.assertNotIn('rate_temperature', a)
        blk = b['rate_temperature']['published_rate_bounds']
        rows = [r for r in b['passes'] if r.get('strain_rate_per_s')]
        self.assertTrue(rows)
        self.assertEqual([p['label'] for p in blk['passes']], [r['label'] for r in rows])
        for p, r in zip(blk['passes'], rows):
            self.assertEqual(p['strain_rate_per_s'], r['strain_rate_per_s'])
            self.assertEqual(p['factors'], bp.published_rate_factors(r['strain_rate_per_s']))
            # the entered factor is the one used: the row's own factor is the entered form
            self.assertAlmostEqual(r['rate_factor'], (r['strain_rate_per_s'] / 1e-3) ** 0.027)
        self.assertIn('none tested H18 foil between 1e3 and 1e4 /s', blk['sentence'])
        self.assertIn('the entered rate_temperature factor is the one used', blk['basis'])
        # every flow stress of the rows is the same with and without the block's terms
        for x, y in zip(a['passes'], b['passes']):
            self.assertEqual(x.get('computed_mean_flow_stress_pa'),
                             y.get('computed_mean_flow_stress_pa'))
        # no committed result enters rate_temperature: no block anywhere
        for p in ART.glob('*.result.json'):
            self.assertNotIn('published_rate_bounds', p.read_text(encoding='utf-8'), p.name)

if __name__ == '__main__':
    unittest.main()
