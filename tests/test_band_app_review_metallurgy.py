"""The metallurgy review of 2026-12-23: what the app says of a material value is what the engine
does with it and what the project's own notes hold (docs/research/band-screening-2026-11). Each
figure is read from the code or the table it rests on, so that a change there fails here. Software
verification of the texts only: nothing here is compared with a mill."""
import copy
import json
import math
from pathlib import Path
import re
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_process as bproc
from physicroll import band_signatures as bsig
from physicroll import band_sheet as sheet
from physicroll import report_front as front
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
Q = bpl.QUESTION_BY_ID
HARDENING = ('power_yield', 'power_k', 'power_n', 'voce_initial', 'voce_saturation', 'voce_strain',
             'voce_slope', 'tome_scale', 'tome_rate')


def texts(x):
    """Every text of a summary."""
    if isinstance(x, dict):
        return [t for v in x.values() for t in texts(v)]
    if isinstance(x, (list, tuple)):
        return [t for v in x for t in texts(v)]
    return [x] if isinstance(x, str) else []


class FlowStress(unittest.TestCase):
    def test_the_engine_makes_the_plane_strain_value_itself(self):
        """Without tensions and with a nearly rigid roll the pressure where the strip starts to
        yield is the strength the roll gap works with: 2/sqrt(3) times the flow stress entered."""
        y, h0, h1, r = 100e6, 1.0e-3, 0.8e-3, 0.15
        m = bproc.solve_mattress_bite(h0, h1, 1.0, r, y, 0.02, 0.0, 0.0,
                                      roll_youngs_modulus_pa=1e13, roll_poisson_ratio=0.3,
                                      cells=400)
        self.assertAlmostEqual(m['pressure_plastic_entry_pa'] / y, 2 / math.sqrt(3), places=4)
        trib = {'inlet_temperature_k': 313.0, 'thermal_correction': True}
        src = {'entry_thickness_m': h0, 'exit_thickness_m': h1, 'mean_flow_stress_pa': y,
               'entry_tension_pa': 0.0}
        self.assertAlmostEqual(bproc._mu_inputs(trib, src, r, 1.0, 0.0, 5.0)[
            'plane_strain_yield_pa'] / y, 2 / math.sqrt(3), places=12)

    def test_every_place_that_asks_for_it_says_uniaxial(self):
        q = Q['flow_stress']
        hint = next(f.hint for f in Q['route'].fields if f.name == 'mean_flow_stress_pa')
        for t in (q.help, hint, sheet._help(q, 'causes'), sheet._help(q, 'setup')):
            self.assertIn('Uniaxial, as in a tensile test, not the plane-strain value', t)
            self.assertIn('1.15 times higher', t)
        self.assertIn(f'by {2 / math.sqrt(3):.3f} for plane strain', q.help_more)


class MaterialQuestions(unittest.TestCase):
    def test_no_help_is_only_a_unit(self):
        for qid in HARDENING:
            with self.subTest(question=qid):
                self.assertGreater(len(Q[qid].help.split()), 5)
                self.assertNotRegex(Q[qid].help, r'^(?:MPa|Dimensionless)\b')

    def test_the_laws_are_said_as_the_code_has_them(self):
        """The written forms, worked out at one strain, give the code's own stresses."""
        e, k = 0.8, 2 / math.sqrt(3)
        mat = {'alloy': 'AA1235', 'temper': 'H18'}
        h = {'provenance': 'test', 'yield_stress_pa': 60e6, 'strength_coefficient_pa': 90e6,
             'exponent': 0.3, 'initial_stress_pa': 40e6, 'saturation_stress_pa': 170e6,
             'characteristic_strain': 0.5, 'stage_iv_slope_pa': 8e6, 'saturation_scale_pa': 150e6,
             'initial_hardening_rate_pa': 900e6}
        for law, form, want in (
                ('power', 'stress = yield stress + coefficient × strain^exponent',
                 60e6 + 90e6 * e ** 0.3),
                ('voce', 'stress = initial + (saturation − initial) × (1 − exp(−strain ÷ '
                 'characteristic strain)) + late slope × strain',
                 40e6 + (170e6 - 40e6) * (1 - math.exp(-e / 0.5)) + 8e6 * e),
                ('tome_voce', 'stress = (saturation scale + late slope × strain) × (1 − exp(−initial '
                 'rate × strain ÷ saturation scale))',
                 (150e6 + 8e6 * e) * (1 - math.exp(-900e6 * e / 150e6)))):
            with self.subTest(law=law):
                self.assertIn(law, bproc.HARDENING_LAW_KEYS)
                self.assertIn(form, bpl.HARDENING_MORE)
                self.assertAlmostEqual(
                    bproc.hardening_law(dict(h, law=law), mat).stress(e) / want, 1.0, places=9)
        self.assertIn(f'{k:.3f} × ln(reference gauge ÷ gauge)', bpl.HARDENING_MORE)
        self.assertIn(f'{k:.3f} × ln(annealed gauge ÷ reference gauge)',
                      Q['hardening_prior_strain'].help)

    def test_magnesium_has_its_unit_and_no_stored_value_changes(self):
        q = Q['magnesium']
        self.assertEqual(bpl.unit_label(q.unit), 'wt %')
        for v in (0, 0.0, 0.5, 4.5, 2.6):
            self.assertEqual(bpl.to_si(v, q.unit), v)
            self.assertEqual(bpl.from_si(v, q.unit), v)

    def test_the_report_prints_the_magnesium_with_its_unit(self):
        r = copy.deepcopy(fixtures.committed('setup-check-demo'))
        r['inputs']['material']['magnesium_wt_pct'] = 0.0
        said = [f'{w}: {v}' for _, w, v, *_ in front._answers(r) if w == 'Magnesium content']
        self.assertEqual(said, ['Magnesium content: 0 wt %'])

    def test_one_figure_for_both_questions_on_softening(self):
        for qid in ('temperature_softening', 'softening_per_kelvin'):
            self.assertIn('0.15 to 0.19 % per kelvin', Q[qid].help_more)
            self.assertIn('1100-H18 held long at temperature', Q[qid].help_more)
            self.assertIn('Our reading:', Q[qid].help_more)

    def test_the_quoted_question_exists(self):
        self.assertIn(f'"{Q["hardening_use"].wording}"', Q['use_rate_temperature'].help_more)


class RateSensitivity(unittest.TestCase):
    def test_the_figures_are_those_of_the_table(self):
        t = {x['id']: x for x in bproc.PUBLISHED_RATE_TERMS}
        cited = t['TM-LB1']['value']
        law = sorted(round(t[k]['value'], 3) for k in ('L2-WAN97 1060', 'L2-WAN97 1100'))
        lo, hi = map(float, re.search(r'about (0\.\d+) to (0\.\d+)', t['L2-TAN09']['note']).groups())
        self.assertEqual((round(cited / hi), round(cited / lo)), (3, 7))     # "a third to a seventh"
        self.assertLess(law[0], cited)
        self.assertGreater(law[1], cited)
        for text in (Q['rate_sensitivity'].help_more,
                     bpl.FLAGS['FLOW_STRESS_RATE_TEMPERATURE_FACTOR_APPLIED'][0]):
            self.assertIn(f'{cited:g}', text)
            self.assertIn('at rates up to 1000 /s, finds a third to a seventh of it', text)
            self.assertIn(f'gives {law[0]:g} and {law[1]:g}', text)
            self.assertIn('foil alloys in a hard temper (H18 or H19)', text)


class CausesAndRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.said = {n: texts(bpl.setup_summary(fixtures.committed(n)) if way == 'setup' else
                             bpl.plain_summary(fixtures.committed(n)))
                    for n, (_, way) in fixtures.DEMOS.items()}

    def test_the_oil_check_serves_foil_that_is_not_annealed(self):
        t = bpl.SHORT_CHECKS['oil_carryover_drips_or_stain']
        self.assertIn('wetting tension', t)
        self.assertIn('for annealed products', t)
        self.assertTrue(bpl.CAUSES['oil_carryover_drips_or_stain'][1].startswith('Rolling oil'))

    def test_one_name_per_thing(self):
        # ``observed`` and the like are the engine's raw fields, not shown: held by their words
        shown = re.compile(r"\bdyne\b|\bmatte\b|hard (?:Al-Mg|aluminium-magnesium)|strip's strength|"
                           r'pre-stretch|\blubricant (?:viscosity|concentration|change)|'
                           r'(?:computed|expects): .*\bLambda\b|(?:saw|expects): Yes, stays on')
        for name, said in self.said.items():
            for t in said:
                if t.startswith('the finished'):
                    continue
                self.assertNotRegex(t, shown, name)

    def test_the_engine_texts_say_it_themselves(self):
        # corrected at the source since 2026-12-24 (SPEC29 A8)
        raw = json.dumps(fixtures.committed('setup-check-demo'), ensure_ascii=False)
        self.assertIn('Al-Mg alloys with 2 % Mg or more', raw)
        self.assertNotIn('hard Al-Mg', raw)

    def test_a_bare_fraction_has_its_name_and_unit(self):
        e = {'criterion': 'forward slip', 'observed': '0.1896', 'basis': 'model',
             'expected': '<= 0 (strong), < 0.005 (moderate); >= 0.02 contradicts',
             'verdict': 'CONTRADICTS', 'weight': 'strong'}
        s = bpl.evidence_sentences(e)
        self.assertEqual(s['model_words'], 'The model computed: Forward slip 19 %.')
        self.assertEqual(s['expects_words'], 'This cause expects: at most 0 % (strong), below 0.5 % '
                                             '(moderate); at least 2 % contradicts.')

    def test_yes_is_yes(self):
        self.assertEqual((bpl.words('yes'), bpl.words('no'), bpl.words('true')),
                         ('yes', 'no', 'yes'))
        self.assertIn(('yes', 'Yes, stays on'), bpl.ROW_STAYS_ON)     # the spray row keeps its own

    def test_the_herringbone_row_says_what_it_leaves_out(self):
        self.assertEqual(bsig.hard_al_mg('5754'), 'yes')               # a soft temper is published
        v = bpl.setup_view(fixtures.committed('setup-check-demo'))
        rows = [r for p in v['passes'] for g in p['groups'] for r in g['rows']
                if r['id'] == 'herringbone']
        self.assertTrue(rows)
        for r in rows:
            self.assertIn(bpl.HERRINGBONE_FOIL_LINE, r['details'])
            self.assertIn('Al-Mg alloys with 2 % Mg or more', r['status_words'])
        for a in ('8011', '8079', '1235'):
            self.assertEqual(bsig.hard_al_mg(a), 'no')

    def test_the_strength_row_names_its_table(self):
        v = bpl.setup_view(fixtures.committed('setup-check-demo'))
        r = next(r for r in v['route_rows'] if r['class_id'] == 'strength_elongation')
        self.assertEqual(r['source'],
                         'minimum tensile strength, GB/T 33143 Table 9, above 15 up to 20 µm')
        self.assertIn(bpl.ELONGATION_LINE, r['details'])

    def test_the_page_names_the_share_of_the_flow_stress(self):
        self.assertIn("Share of the strip\\'s flow stress:", assets.APP_JS)


class Rules(unittest.TestCase):
    def test_the_hanging_foil_names_its_standard_and_scope(self):
        t = bf.foil_hang({'pass': {'exit_thickness_m': 15e-6}, 'notes': []})['lines'][0]
        self.assertIn('EN 546-4 passes fully annealed foil of 6 to 50 µm if at most 2 m', t)
        note = (ROOT / 'docs/research/band-screening-2026-11/defect-names-and-gaps.md').read_text(
            encoding='utf-8')
        self.assertIn('The stickiness test applies to fully annealed foil of 6 to 50 µm; at most 2 m',
                      note)

    def test_the_holes_looked_at(self):
        self.assertIn('Holes of several causes can be on one coil.', bf.KIND_STATEMENT['holes'])
        self.assertEqual(bf.answer_words('holes', ('particle_at_hole', True)),
                         'a particle or dark rim at the holes looked at')

    def test_what_our_reading_is_is_said(self):
        laps = {'status': 'COMPUTED', 'body_pressure_pa': 1e6, 'core_pressure_pa': 2e6,
                'yield_stress_pa': 170e6, 'published_law': True}
        t = ' '.join(bf.lap_pressure(laps, {'notes': []})['lines'])
        self.assertIn('far below what joins aluminium cold (our reading)', t)


if __name__ == '__main__':
    unittest.main()
