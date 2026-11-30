"""The steel pilot-mill speed benchmark TR-BOE20 (SPEC25 package 1, amendments A1 and A2).

Four cases, tests 5B and 10B (thin hard strip) and 6 and 11 (thick soft strip) of TR-BOE20
appendix E, on the printed inputs of every row (tensions, exit gauge, width): per row the
friction backed out from the measured forward slip (the force and torque there) and from the
measured force (the slip there), law forms fitted to the friction from slip. A passing test on
a RECORDED_DISCREPANCY case records the gap; it does not say the physics is right, and the cases
check the form of a law on steel, not its size for aluminium foil.

The four back-outs are computed once in this process (``benchmarks.boe20_backout`` caches them;
about 1.6 s with the secant steps of ``chatter.converged_bite_state``, 14 to 15 s with the damped
iteration). Kept apart from ``tests/test_benchmarks.py``, which, like
``tests/test_limitations_register.py``, runs ``run_all`` once (now with these cases).

Tolerances (L13): the grid check compares 128 with 256 cells on two rows; the differences
measured over all 28 rows were 7.5e-7 in the friction from slip, 2.8e-6 in the friction from
force, 1.2e-5 relative in force and torque and 6.0e-7 in slip, and the test allows ten times
each. Pins are 1e-6 relative (the module's software pins).
"""
import json
import math
import re
import unittest
from pathlib import Path

from physicroll import benchmarks as bm
from physicroll import boe20_data as data
from physicroll import limitations as lim

ROOT = Path(__file__).resolve().parents[1]
TRANSCRIPTION = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'prototypes' /
                 'transitions-research' / 'boe20' / 'boe20_tables.json')
GUIDE = ROOT / 'docs' / 'band-diagnosis.md'
REGISTER = ROOT / 'docs' / 'limitations.md'
GAPS = ROOT / 'docs' / 'simulation-coverage-gaps.md'
VERIFY = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh'
REL = 1e-6
# measured grid differences, 128 against 256 cells, over all rows (see the docstring)
GRID = {'friction_slip': 7.5e-7, 'friction_force': 2.8e-6, 'force_rel': 1.2e-5,
        'slip': 6.0e-7}
SUPPORT = re.compile(r'\b(support\w*|validat\w*|confirm\w*|proves?)\b', re.I)


class Boe20Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = {cid: bm.run_case(cid) for cid, _ in bm.BOE20_CASES}

    def q(self, cid, name):
        return next(x for x in self.cases[cid]['quantities'] if x['name'] == name)

    def test_cases_listed_with_source_and_pins(self):
        for cid, test in bm.BOE20_CASES:
            self.assertIn(cid, bm.CASE_IDS)
            c = self.cases[cid]
            self.assertEqual((c['source_id'], c['read_status'], c['reference_kind']),
                             ('TR-BOE20', 'FT', 'MEASUREMENT'))
            self.assertIn('appendix E', c['source'])
            self.assertEqual(c['title'], f'Steel pilot mill, speed effect (TR-BOE20 test {test})')
            json.dumps(c, allow_nan=False)
            for x in c['quantities']:
                self.assertEqual(x['recorded_on'], bm.RECORDED_ON_SPEC25_P1)
                self.assertLessEqual(abs(x['project_value'] - x['recorded_project_value']),
                                     REL * abs(x['recorded_project_value']), x['name'])
                if x['reference_value'] is not None:
                    self.assertEqual(x['row_verdict'] == 'WITHIN_AGREEMENT_BAND',
                                     0.9 <= x['ratio_project_to_reference'] <= 1.1
                                     and not x['name'].startswith('force_change'), x['name'])

    def test_every_row_of_the_table_is_a_point(self):
        """The repeat rows near 22 m/min are used; the row of test 11 flagged not steady is
        listed and left out of the fit and the rows."""
        for cid, test in bm.BOE20_CASES:
            pts = self.cases[cid]['points']
            self.assertEqual([p['roll_speed_m_s'] for p in pts],
                             [r[2] for r in data.ROWS[test]])
            self.assertEqual([p['used'] for p in pts], [r[0] == 'Yes' for r in data.ROWS[test]])
        pts = self.cases['TR-BOE20-11']['points']
        self.assertEqual([p['roll_speed_m_min_as_printed'] for p in pts if not p['used']],
                         [398.4])
        self.assertIn('398.4 m/min (steady flag "No (sigma_in)" as printed)',
                      ' '.join(self.cases['TR-BOE20-11']['input_notes']))
        self.assertEqual(self.cases['TR-BOE20-11']['law_fit']['points'], 5)
        self.assertEqual(self.q('TR-BOE20-11', 'force_per_width_at_slip_friction_fastest_found')
                         ['reference_value'], 6636e3)        # 298.4 m/min, the fastest steady
        for cid, slow in (('TR-BOE20-5B', 8.79e-2), ('TR-BOE20-6', 4.32e-2)):
            used = [p for p in self.cases[cid]['points'] if p['used']]
            self.assertEqual(len([p for p in used if p['roll_speed_m_s'] < 0.38]), 2)
        self.assertEqual(self.q('TR-BOE20-6', 'force_per_width_at_slip_friction_slowest_found')
                         ['reference_value'], 6115e3)        # the 22.6 m/min repeat row

    def test_verdicts_and_their_reasons(self):
        """All four RECORDED_DISCREPANCY on the printed inputs (the planner's thick-strip
        INDICATIVE_ASSUMED_INPUTS rested on assumed tensions of 100 MPa)."""
        for cid, _ in bm.BOE20_CASES:
            self.assertEqual(self.cases[cid]['verdict'], 'RECORDED_DISCREPANCY', cid)
            self.assertIn('ONE_FRICTION_DOES_NOT_GIVE_BOTH_SIGNALS', self.cases[cid]['flags'])
        for cid in ('TR-BOE20-5B', 'TR-BOE20-10B'):       # thin hard strip
            c = self.cases[cid]
            self.assertIn('MEASURED_SLIP_NOT_REACHED_AT_SOME_SPEEDS', c['flags'])
            self.assertIn('HITCHCOCK_RATIO_BEYOND_REVIEWED_ENVELOPE', c['flags'])
            fast = self.q(cid, 'force_per_width_at_slip_friction_fastest_found')
            slow = self.q(cid, 'force_per_width_at_slip_friction_slowest_found')
            self.assertEqual(fast['row_verdict'], 'WITHIN_AGREEMENT_BAND')
            self.assertGreater(slow['ratio_project_to_reference'], 1.2)
            self.assertIn('cannot reach the measured forward slip at all', c['note'])
        for cid in ('TR-BOE20-6', 'TR-BOE20-11'):         # thick soft strip
            c = self.cases[cid]
            self.assertIn('FORCE_TREND_OPPOSITE_TO_THE_MEASURED', c['flags'])
            ch = self.q(cid, 'force_change_slowest_to_fastest_found_at_slip_friction')
            self.assertLess(ch['project_value'], 0)
            self.assertGreater(ch['reference_value'], 0)
            self.assertEqual(ch['row_verdict'], 'RECORDED_DISCREPANCY')
            self.assertLess(self.q(cid, 'force_per_width_at_slip_friction_fastest_found')[
                'ratio_project_to_reference'], 0.8)
            self.assertIn('no strain-rate term (register L-DYN-10)', c['note'])
            self.assertNotIn('MEASURED_SLIP_NOT_REACHED_AT_SOME_SPEEDS', c['flags'])

    def test_slow_points_of_the_thin_strip_are_not_reachable(self):
        """The planner's finding on 5B (22.5, 47.6, 98.0 m/min), on the printed tensions too,
        with the repeat row; 10B at 47.5 and 22.4 m/min. Each has its sentence and the edge of
        what the model accepts, never a clamped value."""
        for cid, speeds in (('TR-BOE20-5B', [98.0, 47.6, 22.5, 22.2]),
                            ('TR-BOE20-10B', [47.5, 22.4])):
            pts = self.cases[cid]['points']
            nr = [p for p in pts if p['friction_from_slip']['status'] != 'FOUND']
            self.assertEqual([p['roll_speed_m_min_as_printed'] for p in nr], speeds)
            for p in nr:
                fs = p['friction_from_slip']
                self.assertEqual(fs['status'], 'NOT_REACHABLE_ABOVE_MODEL_LIMIT')
                self.assertIsNone(fs['friction_coefficient'])
                self.assertLess(fs['model_limit']['value'], p['measured']['forward_slip'])
                self.assertRegex(fs['sentence'], r'^the measured forward slip of [\d.]+ % is '
                                 r'above the [\d.]+ % the model reaches before it refuses the '
                                 r"pass \(friction [\d.]+, R'/R [\d.]+\)$")
                self.assertIn(fs['sentence'], ' '.join(self.cases[cid]['input_notes']))
            for p in pts:
                self.assertEqual(p['friction_from_force']['status'], 'FOUND')

    def test_roots_verified(self):
        """L3: every root meets its signal within its residual tolerance (1 % of the printed
        rounding); a fabricated slip above reach and one below give their statuses."""
        for c in self.cases.values():
            for p in c['points']:
                for k, key in (('friction_from_slip', 'forward_slip'),
                               ('friction_from_force', 'force_per_width_n_m')):
                    r = p[k]
                    if r['status'] != 'FOUND':
                        continue
                    self.assertLessEqual(abs(r['residual']), r['residual_tolerance'])
                    got = (r['forward_slip_fraction'] if key == 'forward_slip'
                           else r['force_per_width_n_m'])
                    self.assertLessEqual(abs(got - p['measured'][key]), r['residual_tolerance'])
        row = bm.boe20_rows('6')[0]
        bite = bm._Boe20Bite('6', row, bm.BOE20_CELLS)
        up = bm.boe20_root(bite, 'forward_slip_fraction', 0.5, bm.BOE20_START_FRICTION)
        self.assertEqual(up['status'], 'NOT_REACHABLE_ABOVE_MODEL_LIMIT')
        self.assertIn('the measured forward slip of 50 % is above', up['sentence'])
        lo = bm.boe20_root(bite, 'forward_slip_fraction', -0.1, bm.BOE20_START_FRICTION)
        self.assertEqual(lo['status'], 'NOT_REACHABLE_BELOW_MODEL_LIMIT')
        self.assertIn('gives at the lowest friction it accepts', lo['sentence'])
        edge = lo['model_limit']['friction_coefficient']
        self.assertNotIn('refused', bite(edge))
        self.assertIn('refused', bite(edge - 2 * bm.BOE20_EDGE_TOLERANCE))

    def test_grid_128_against_256_cells(self):
        """L4 on two rows (the thin strip's fastest, the thick strip's slowest): within ten
        times the differences measured over all rows."""
        for test, i in (('5B', 0), ('6', 6)):
            row = bm.boe20_rows(test)[i]
            out = {}
            for cells in (128, 256):
                b = bm._Boe20Bite(test, row, cells)
                out[cells] = (bm.boe20_root(b, 'forward_slip_fraction', row['forward_slip'],
                                            bm.BOE20_START_FRICTION),
                              bm.boe20_root(b, 'force_per_width_n_m',
                                            row['force_per_width_n_m'],
                                            bm.BOE20_START_FRICTION))
            (s1, f1), (s2, f2) = out[128], out[256]
            self.assertLessEqual(abs(s1['friction_coefficient'] - s2['friction_coefficient']),
                                 10 * GRID['friction_slip'])
            self.assertLessEqual(abs(s1['force_per_width_n_m'] / s2['force_per_width_n_m'] - 1),
                                 10 * GRID['force_rel'])
            self.assertLessEqual(abs(f1['friction_coefficient'] - f2['friction_coefficient']),
                                 10 * GRID['friction_force'])
            self.assertLessEqual(abs(f1['forward_slip_fraction'] - f2['forward_slip_fraction']),
                                 10 * GRID['slip'])

    def test_law_forms(self):
        """The friction from slip falls with speed and levels off on all four tests (plateau
        plus exponential with a positive plateau and excess); its rms is below the power law's."""
        for cid, _ in bm.BOE20_CASES:
            f = self.cases[cid]['law_fit']
            self.assertEqual(f['status'], 'FITTED', cid)
            pe = f['plateau_exponential']
            self.assertGreater(pe['plateau_friction'], 0)
            self.assertGreater(pe['standstill_excess'], 0)
            self.assertLess(pe['rms_relative'], f['power']['rms_relative'])
            self.assertGreater(f['power']['exponent'], 0)
        v = [self.q(cid, 'friction_law_e_folding_speed_m_s')['project_value']
             for cid, _ in bm.BOE20_CASES]
        self.assertIn(f'{min(v):.3g} to {max(v):.3g} m/s', bm.steel_law_sentence())

    def test_secant_and_damped_iterations_agree(self):
        """L9: ``converged_bite_state`` (secant steps) and ``_converged_bite`` (the damped
        iteration of every other caller) give the same state and refuse the same states; over
        all 28 rows at friction 0.03, 0.05 and 0.07 the largest differences were 9.2e-11
        relative in force, 1.3e-12 in slip and 2.8e-10 in R'/R (the fixed point's own 1e-10 on
        the radius); the test allows ten times each."""
        from physicroll import chatter as ch
        comp = 16 * (1 - 0.3 ** 2) / (math.pi * 210e9)
        for test, i in (('5B', 0), ('5B', 6), ('10B', 3), ('6', 6), ('11', 1)):
            row = bm.boe20_rows(test)[i]
            b = bm._Boe20Bite(test, row, 128)
            s = b.strip
            for mu in (0.03, 0.05, 0.07, 0.095):
                p = ch.BitePass(s['entry_thickness_m'], row['exit_thickness_m'], s['width_m'],
                                data.WORK_ROLL_RADIUS_M, b.flow_stress_pa, mu,
                                row['entry_tension_pa'], row['exit_tension_pa'])
                try:
                    a = ch.converged_bite_state(p, cells=128, max_radius_ratio=3.0,
                                                roll_youngs_modulus_pa=210e9,
                                                roll_poisson_ratio=0.3)
                except ValueError:
                    a = None
                try:
                    r, ra = ch._converged_bite(p, p.exit_thickness_m, p.entry_thickness_m,
                                               p.entry_tension_pa, p.exit_tension_pa, 128,
                                               comp, 3.0)
                except ValueError:
                    r = None
                self.assertEqual(a is None, r is None, (test, i, mu))
                if a is None:
                    continue
                self.assertLessEqual(abs(a['slab']['separating_force_n']
                                         / r['separating_force_n'] - 1), 1e-9)
                self.assertLessEqual(abs(a['slab']['forward_slip_fraction']
                                         - r['forward_slip_fraction']), 1.3e-11)
                self.assertLessEqual(abs(a['contact_radius_ratio'] - ra), 2.8e-9)

    def test_fit_statuses(self):
        self.assertEqual(bm.boe20_fit([1.0, 2.0, 3.0], [0.1, 0.09, 0.08])['status'],
                         'TOO_FEW_POINTS')
        v0 = 5.0 * 1.02 ** 40 / 60.0            # on the grid
        vs = [0.4, 0.8, 1.6, 3.3, 5.0, 8.3]
        mus = [0.03 + 0.05 * math.exp(-v / v0) for v in vs]
        f = bm.boe20_fit(vs, mus)
        self.assertEqual(f['status'], 'FITTED')
        self.assertAlmostEqual(f['plateau_exponential']['e_folding_speed_m_s'], v0, delta=1e-9)
        self.assertLess(f['plateau_exponential']['rms_relative'], 1e-9)
        flat = bm.boe20_fit(vs, [0.03 + 1e-9 * v for v in vs])
        self.assertEqual(flat['status'], 'E_FOLDING_AT_THE_END_OF_THE_GRID')

    def test_torque_has_a_reference(self):
        for cid, _ in bm.BOE20_CASES:
            for tag in ('slowest_found', 'fastest_found'):
                x = self.q(cid, f'torque_per_roll_per_width_at_slip_friction_{tag}')
                self.assertEqual(x['unit'], 'N')
                self.assertIsNotNone(x['reference_value'])
                self.assertIn('per work roll per metre of strip width', x['reference_label'])
        self.assertNotIn('TR-BOE20-TORQUE', [e['id'] for e in bm.NOT_ENCODED])

    def test_l21_and_a2_wording(self):
        """Every case note, LIMITATIONS line, guide paragraph, register row and speed sentence
        that names TR-BOE20 says steel, pilot mill and the clause; none says the benchmark
        supports the tool's speed results."""
        texts = [c['note'] for c in self.cases.values()]
        texts += [x for x in bm.LIMITATIONS if 'TR-BOE20' in x]
        texts.append(bm.steel_law_sentence())
        guide = GUIDE.read_text(encoding='utf-8')
        texts += [p for p in re.split(r'\n\s*\n', guide) if 'TR-BOE20' in p
                  and not p.lstrip().startswith('|')]
        texts += [r for r in REGISTER.read_text(encoding='utf-8').split('\n')
                  if r.startswith('| L-') and 'TR-BOE20' in r]
        self.assertGreater(len(texts), 6)
        for t in texts:
            flat = ' '.join(t.split())
            self.assertIn(bm.OTHER_METAL_CLAUSE, flat, flat[:200])
            self.assertIn('steel', flat.lower(), flat[:200])
            self.assertIn('pilot mill', flat, flat[:200])
        for c in self.cases.values():
            self.assertIsNone(SUPPORT.search(c['note']), c['note'])
        self.assertIsNone(SUPPORT.search(bm.steel_law_sentence()))

    def test_register_lists_every_row_outside_the_band(self):
        part5 = lim.block_text(REGISTER.read_text(encoding='utf-8'), 'discrepancies')
        for c in self.cases.values():
            for x in c['quantities']:
                if x['row_verdict'] not in lim.NOT_LISTED_VERDICTS:
                    self.assertIn(f'| {c["id"]} | `{x["name"]}` |', part5)

    def test_verify_helper_lists_this_module(self):
        self.assertRegex(VERIFY.read_text(encoding='utf-8'), r'tests\.test_benchmarks_boe20\b')


class Boe20Data(unittest.TestCase):
    @unittest.skipUnless(TRANSCRIPTION.exists(), 'the transcription file is not in this tree')
    def test_constants_equal_the_transcription(self):
        d = json.loads(TRANSCRIPTION.read_text(encoding='utf-8'))
        self.assertEqual(d['source_id'], data.SOURCE_ID)
        self.assertEqual(d['mill']['work_roll_radius_m'], data.WORK_ROLL_RADIUS_M)
        self.assertEqual(d['mill']['roll_youngs_modulus_Pa']['value'], data.ROLL_YOUNGS_MODULUS_PA)
        self.assertEqual(d['mill']['roll_poisson_ratio']['value'], data.ROLL_POISSON_RATIO)
        for sid, s in data.STRIPS.items():
            src = d['strip_materials'][sid]
            self.assertEqual(src['entry_thickness_m'], s['entry_thickness_m'])
            self.assertEqual(src['width_m'], s['width_m'])
            lw = src['flow_curve_ludwik']
            self.assertEqual((lw['A_Pa'], lw['B_Pa'], lw['n']),
                             (s['ludwik_a_pa'], s['ludwik_b_pa'], s['ludwik_n']))
        self.assertEqual([t['test_id'] for t in d['tests']], list(data.ROWS))
        for t in d['tests']:
            tid = t['test_id']
            self.assertEqual(t['strip_material'], data.TESTS[tid]['strip'])
            self.assertEqual(t['lubricant'], data.TESTS[tid]['lubricant'])
            self.assertEqual(t['oil_temperature_degC'], data.TESTS[tid]['oil_temperature_degc'])
            self.assertEqual(t['work_roll_radius_m'], data.WORK_ROLL_RADIUS_M)
            self.assertEqual(t['entry_thickness_m'],
                             data.STRIPS[data.TESTS[tid]['strip']]['entry_thickness_m'])
            self.assertEqual(t['strip_width_m'],
                             data.STRIPS[data.TESTS[tid]['strip']]['width_m'])
            rows = [dict(zip(data.ROW_FIELDS, r)) for r in data.ROWS[tid]]
            self.assertEqual(len(rows), len(t['points']))
            for r, p in zip(rows, t['points']):
                self.assertEqual(r, {
                    'steady_flag_as_printed': p['steady_flag_as_printed'],
                    'data_file': p['data_file'], 'roll_speed_m_s': p['roll_speed_m_s'],
                    'roll_speed_m_min': p['roll_speed_m_min_as_printed'],
                    'elongation': p['elongation'], 'exit_thickness_m': p['exit_thickness_m'],
                    'entry_tension_pa': p['entry_tension_stress_Pa'],
                    'exit_tension_pa': p['exit_tension_stress_Pa'],
                    'force_per_width_n_m': p['roll_force_per_width_N_per_m'],
                    'forward_slip': p['forward_slip'],
                    'torque_per_roll_per_width_n': p['torque_per_roll_per_strip_width_N']})

    def test_the_module_reads_no_file_under_docs(self):
        for name in ('benchmarks.py', 'boe20_data.py'):
            src = (ROOT / 'physicroll' / name).read_text(encoding='utf-8')
            self.assertNotIn('boe20_tables.json\')', src)
            self.assertNotIn('open(', src.replace('open(args.bite_comparison', ''))


if __name__ == '__main__':
    unittest.main()
