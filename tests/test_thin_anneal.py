"""SPEC29 package 16: flow stress for thin routes with an anneal step.

``bite_tribology.schedule_flow_stress`` with ``anneals``: a full anneal restarts the strain, a
partial one scales it to the entered drop of flow stress; without ``anneals`` every number is
the same as before; an anneal inside a pass is refused; the input ``hardening.anneals`` is kept
only when entered; ``process.flow_stress`` and the recipe search's flow-stress rule read it; the
published references carry their tags. No ``diagnose``. Under 10 s.
"""
import copy
import json
import math
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_process as bproc
from physicroll import bite_tribology as bt

ROOT = Path(__file__).resolve().parents[1]
K = 2 / math.sqrt(3)
VOCE = bt.VoceHardening(initial_stress_pa=60e6, saturation_stress_pa=200e6,
                        characteristic_strain=0.8, stage_iv_slope_pa=5e6,
                        provenance='test law')
GAUGES = [300e-6, 150e-6, 70e-6, 30e-6, 14e-6]


def full(g):
    return {'after_exit_thickness_m': g, 'kind': 'full', 'flow_stress_drop_fraction': None,
            'provenance': 'test'}


def partial(g, d):
    return {'after_exit_thickness_m': g, 'kind': 'partial', 'flow_stress_drop_fraction': d,
            'provenance': 'test'}


class Strain(unittest.TestCase):
    def test_without_anneals_unchanged(self):
        a = bt.schedule_flow_stress(GAUGES, VOCE, prior_equivalent_strain=0.3)
        for anneals in (None, []):
            b = bt.schedule_flow_stress(GAUGES, VOCE, prior_equivalent_strain=0.3,
                                        anneals=anneals)
            self.assertEqual(a, b)
        self.assertNotIn('anneals', a)

    def test_full_anneal_restarts_the_strain(self):
        r = bt.schedule_flow_stress(GAUGES, VOCE, prior_equivalent_strain=0.3,
                                    anneals=[full(70e-6)])
        p = r['passes']
        # before the anneal: as without it
        base = bt.schedule_flow_stress(GAUGES, VOCE, prior_equivalent_strain=0.3)['passes']
        self.assertEqual(p[1], base[1])
        self.assertEqual(p[2]['entry_equivalent_strain'], 0.0)
        self.assertAlmostEqual(p[2]['exit_equivalent_strain'], K * math.log(70 / 30), places=12)
        self.assertAlmostEqual(p[3]['exit_equivalent_strain'], K * math.log(70 / 14), places=12)
        self.assertLess(p[3]['mean_flow_stress_pa'], base[3]['mean_flow_stress_pa'])
        self.assertEqual([a['status'] for a in r['anneals']], ['APPLIED'])
        json.dumps(r)

    def test_partial_anneal_scales_to_the_drop(self):
        r = bt.schedule_flow_stress(GAUGES, VOCE, anneals=[partial(30e-6, 0.1)])
        p = r['passes']
        a = r['anneals'][0]
        self.assertAlmostEqual(a['flow_stress_after_pa'], 0.9 * a['flow_stress_before_pa'],
                               delta=1e-3)
        self.assertAlmostEqual(VOCE.stress(p[3]['entry_equivalent_strain']),
                               0.9 * VOCE.stress(p[2]['exit_equivalent_strain']), delta=1e-3)
        self.assertAlmostEqual(p[3]['exit_equivalent_strain'] - p[3]['entry_equivalent_strain'],
                               K * math.log(30 / 14), places=12)
        # a drop below the law's value at zero strain restarts at zero, flagged
        r = bt.schedule_flow_stress(GAUGES, VOCE, anneals=[partial(30e-6, 0.9)])
        self.assertEqual(r['passes'][3]['entry_equivalent_strain'], 0.0)
        self.assertIn(bt.ANNEAL_BELOW_INITIAL_FLAG, r['flags'])

    def test_anneal_inside_a_pass_refused_and_outside_listed(self):
        with self.assertRaises(ValueError):
            bt.schedule_flow_stress(GAUGES, VOCE, anneals=[full(100e-6)])
        r = bt.schedule_flow_stress(GAUGES, VOCE, anneals=[full(400e-6), full(14e-6)])
        self.assertEqual(sorted(a['status'] for a in r['anneals']),
                         ['AFTER_THE_LAST_PASS', 'BEFORE_THE_REFERENCE_GAUGE_NOT_APPLIED'])
        base = bt.schedule_flow_stress(GAUGES, VOCE)
        self.assertEqual(r['passes'], base['passes'])


class Input(unittest.TestCase):
    def test_validation(self):
        v = bproc.validate_anneals([full(30e-6), partial(70e-6, 0.1)])
        self.assertEqual([a['kind'] for a in v], ['full', 'partial'])
        for bad in ([], [dict(full(30e-6), flow_stress_drop_fraction=0.1)],
                    [partial(30e-6, None)], [partial(30e-6, 1.0)],
                    [dict(full(30e-6), kind='half')], [full(30e-6), full(30e-6)],
                    [dict(full(30e-6), provenance='')], [{'kind': 'full'}]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bproc.validate_anneals(bad)

    def _case(self):
        with open(ROOT / 'scenarios' / 'band_diagnosis_lengthwise_bands.json',
                  encoding='utf-8') as f:
            return json.load(f)

    def test_kept_only_when_entered_and_read_by_the_flow_stress_section(self):
        c = self._case()
        eff = bd.validate_case(copy.deepcopy(c))
        self.assertNotIn('anneals', eff['hardening'])
        before = bproc.flow_stress_section(eff, eff['hardening'])
        self.assertNotIn('anneals', before)
        ref = eff['hardening']['reference_thickness_m']
        h0 = eff['pass']['entry_thickness_m']
        g = 0.5 * (ref + h0)            # between the reference gauge and the pass entry
        c['hardening']['anneals'] = [dict(full(g), flow_stress_drop_fraction=None)]
        eff2 = bd.validate_case(c)
        self.assertEqual(eff2['hardening']['anneals'][0]['kind'], 'full')
        after = bproc.flow_stress_section(eff2, eff2['hardening'])
        self.assertEqual([r['source'] for r in after['anneals']['references']],
                         ['LG-CN45B', 'TF-CN1048', 'TF-CN1207', 'TF-CN1207, TF-GNE25'])
        row0, row1 = before['passes'][0], after['passes'][0]
        self.assertLess(row1['computed_mean_flow_stress_pa'],
                        row0['computed_mean_flow_stress_pa'])
        self.assertEqual(row1['anneals_applied'][0]['kind'], 'full')

    def test_recipe_rule_reads_the_anneals(self):
        from physicroll import recipe_search as rs
        law = VOCE
        f = {'rule': 'hardening', 'law': law, 'reference_m': 300e-6, 'prior': 0.0,
             'words': 'x'}
        y0, _ = rs.flow_stress_of({'flow_stress': f}, 30e-6, 14e-6)
        y1, _ = rs.flow_stress_of({'flow_stress': dict(f, anneals=[full(70e-6)])}, 30e-6, 14e-6)
        self.assertLess(y1, y0)
        self.assertEqual(y0, bt.schedule_flow_stress([300e-6, 30e-6, 14e-6], law)[
            'passes'][-1]['mean_flow_stress_pa'])

    def test_references_carry_their_tags(self):
        for r in bproc.ANNEAL_REFERENCES:
            self.assertTrue(r['source'] and r['read_level'] and r['text'])
        self.assertIn('200 to 180 MPa', bproc.ANNEAL_REFERENCES[0]['text'])
        self.assertIn('not used', bproc.ANNEAL_REFERENCES_USE)


if __name__ == '__main__':
    unittest.main()
