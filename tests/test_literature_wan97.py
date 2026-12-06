"""SPEC29 package 7 (as amended by A1): the published foil-mill set-up force model as a
reference record.

The three measured passes of L2-WAN97 with the paper's printed K; the product a1 mu fitted per
pass and radius, the implied friction under both printed readings of a1 (9.603 and 8.603); the
tool's sheet-model friction at the measured force; the recorded values pinned; the verdict never
"within the band"; what is missing to reproduce a pass. Under 30 s.
"""
import json
import unittest

from physicroll import benchmarks as bm

IDS = ('L2-WAN97-P1', 'L2-WAN97-P2', 'L2-WAN97-P3')


class Wan97(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {i: bm.run_case(i) for i in IDS}

    def test_registered_as_measurement_reference_records(self):
        for i in IDS:
            self.assertIn(i, bm.CASE_IDS)
            c = self.cases[i]
            self.assertEqual(c['reference_kind'], 'MEASUREMENT')
            self.assertEqual(c['verdict'], 'REFERENCE_ONLY_INPUTS_NOT_RECORDED')
            self.assertNotIn('WITHIN_AGREEMENT_BAND',
                             [q['row_verdict'] for q in c['quantities']])
            self.assertIn('NOT_A_BENCHMARK_THE_TOOL_IS_HELD_TO', c['flags'])
            self.assertIn('the work-roll radius', c['inputs']['missing_to_reproduce'])
            self.assertTrue(any('Still missing to reproduce the pass' in n
                                for n in c['input_notes']))
            json.dumps(c, allow_nan=False)

    def test_software_pins(self):
        for i in IDS:
            for q in self.cases[i]['quantities']:
                if q['recorded_project_value'] is None:
                    self.assertIsNone(q['project_value'], (i, q['name']))
                    continue
                self.assertAlmostEqual(q['project_value'] / q['recorded_project_value'], 1.0,
                                       delta=bm.REL_TOL, msg=(i, q['name']))

    def test_reproduces_the_reread_table(self):
        # literature-reread-steps.md section 1, at the paper's computed force, lambda 0.6:
        # a1 mu 0.330 / 0.327 / 0.244 at 100 mm and 0.233 / 0.231 / 0.171 at 140 mm
        want = {100: (0.330, 0.327, 0.244), 140: (0.233, 0.231, 0.171)}
        for r, vals in want.items():
            for p, v in zip(bm.WAN97_PASSES, vals):
                c = bm.wan97_fitted_product(p[1], p[2], p[6] * 1e3, p[4], p[5], p[8], r)[0]
                self.assertAlmostEqual(c, v, delta=0.0015, msg=(p[0], r))

    def test_both_readings_of_a1(self):
        for i in IDS:
            q = {x['name']: x['project_value'] for x in self.cases[i]['quantities']}
            for r in (100, 115, 130, 140):
                c = q[f'paper_a1_mu_r{r}mm']
                self.assertAlmostEqual(q[f'paper_friction_if_a1_9_603_r{r}mm'] * 9.603, c)
                self.assertAlmostEqual(q[f'paper_friction_if_a1_8_603_r{r}mm'] * 8.603, c)
                self.assertGreater(q[f'paper_friction_if_a1_8_603_r{r}mm'],
                                   q[f'paper_friction_if_a1_9_603_r{r}mm'])

    def test_implied_friction_against_the_radius_is_stated(self):
        for i in IDS:
            c = self.cases[i]
            fall = c['inputs']['implied_friction_falls_with_radius']
            self.assertTrue(fall['paper_if_9_603'])           # monotone for the paper
            self.assertIn('tool', fall)
            self.assertTrue(('falls as the radius grows' in c['note'])
                            or ('does not' in c['note']) or ('no result' in c['note']))

    def test_rows_of_the_register_part_5(self):
        rows = [r for r in bm.table_rows({'cases': list(self.cases.values())})
                if r['quantity'] == 'roll_force_n']
        self.assertEqual([r['reference'] for r in rows], [1533e3, 1564e3, 1105e3])


if __name__ == '__main__':
    unittest.main()
