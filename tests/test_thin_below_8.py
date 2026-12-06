"""SPEC29 package 13 as amended by A1: single-sheet passes from 8 down to 6 µm.

N.R3 found no published basis, so the roll-gap reach stays at 8 µm for every model; a single
sheet of 6 to below 8 µm stays covered with a mark, not solved; below 6 µm nothing runs. Stone's
minimum gauge in its printed form is a context value beside the floors. No ``diagnose``; under
10 s.
"""
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import chatter
from physicroll import foil_bite
from physicroll import thin_gauge as tg

ROOT = Path(__file__).resolve().parents[1]
FOIL = ROOT / 'scenarios' / 'band_diagnosis_battery_foil.json'
PROBE = {'mean_flow_stress_pa': 185e6, 'entry_tension_pa': 38e6, 'exit_tension_pa': 42e6}


def _eff():
    with open(FOIL, encoding='utf-8') as f:
        return bd.validate_case(json.load(f))


class NoRollGapBelow8(unittest.TestCase):
    def test_the_reach_stays_at_8_um_for_every_model(self):
        self.assertEqual(tg.ROLL_GAP_REACH_M, 8e-6)
        self.assertEqual(chatter.BITE_MIN_EXIT_THICKNESS_M, 8e-6)
        eff = _eff()
        for h0, h1 in ((12.1e-6, 7e-6), (10.3e-6, 6e-6)):
            src = dict(eff['pass'], entry_thickness_m=h0, exit_thickness_m=h1,
                       friction_coefficient=0.02, **PROBE)
            q = bp.bite_pass(eff, src)
            for model in ('auto', 'mattress', 'half_space', 'auto_half_space'):
                with self.subTest(exit_um=h1 * 1e6, model=model):
                    with self.assertRaises(ValueError) as cm:
                        bd._BiteCache(eff).get(q, model)
                    self.assertIn('8 um floor', str(cm.exception))
            with self.assertRaises(ValueError):
                bd.NominalPassStates(eff).state(src)
            with self.assertRaises(ValueError):
                foil_bite.solve_mattress_bite(h0, h1, 1.0, 0.135, 185e6, 0.02, 38e6, 42e6)

    def test_the_band_stays_covered_with_a_mark_and_below_6_refused(self):
        level, sentence, _ = tg.floor_level(7e-6, 'single_sheet')
        self.assertEqual(level, 'cover_marked')
        rec = tg.record(7e-6, 'single_sheet', 'entered', 'P')
        self.assertIn(tg.REACH_SENTENCE, rec['sentence'])
        level, sentence, _ = tg.floor_level(5.9e-6, 'single_sheet')
        self.assertEqual(level, 'refuse')
        self.assertIn('No single-sheet aluminium foil below 6 µm', sentence)
        self.assertIn('covered with a mark, not solved', tg.NO_BASIS_BELOW_8_UM)
        self.assertIn('below_8_um_single_sheet', tg.table())

    def test_a_doubled_pack_is_unaffected(self):
        # a pack of 2 x 4.0 µm is a strip of 8 µm: inside the reach
        self.assertEqual(tg.strip_gauge_m(4.0e-6, 'doubled'), 8e-6)
        self.assertEqual(tg.floor_level(4.0e-6, 'doubled')[0], 'cover_marked')


class StoneContext(unittest.TestCase):
    def test_printed_form_at_the_demo_inputs(self):
        # N.R3 (scripts/stone_demo.py): 48.9 / 29.4 / 19.6 / 14.7 µm at 0.05 / 0.03 / 0.02 / 0.015
        for mu, want in ((0.05, 48.9), (0.03, 29.4), (0.02, 19.6), (0.015, 14.7)):
            v = tg.stone_printed_minimum_m(mu, 0.135, 185e6, roll_youngs_modulus_pa=210e9,
                                           roll_poisson_ratio=0.3)
            self.assertAlmostEqual(v * 1e6, want, delta=0.05)
        # the constant is the minimum of (e^m - 1)/m^2
        import math
        self.assertAlmostEqual(min((math.exp(m) - 1) / m ** 2
                                   for m in [1.5 + i * 1e-4 for i in range(2000)]),
                               tg.STONE_CONSTANT, delta=1e-4)
        # the coded form of the tool (the flag's) gives 20.0 µm at 0.03: the 20 to 29 µm of A1
        self.assertAlmostEqual(foil_bite._stone(0.03, 0.135, 185e6, 38e6, 42e6, 210e9) * 1e6,
                               20.0, delta=0.05)

    def test_context_record_is_labelled_context(self):
        eff = _eff()
        c = tg.stone_context(dict(eff['pass'], **PROBE), 0.135, roll_youngs_modulus_pa=210e9,
                             roll_poisson_ratio=0.3)
        self.assertEqual(c['use'], 'context, not a floor')
        self.assertIn('context, not a floor', c['sentence'])
        self.assertIn('R3-PLOS14', c['source'])
        self.assertLess(c['printed_minimum_less_mean_tension_m'], c['printed_minimum_m'])
        json.dumps(c)


if __name__ == '__main__':
    unittest.main()
