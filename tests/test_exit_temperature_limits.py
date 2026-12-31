"""The exit temperature limits of a route's passes (SPEC29 A14, ``physicroll/exit_temperature.py``):
the rule itself, its input, the thermal check, the pass search and the app's two questions.

No roll gap is solved here except by ``EvaluatorTest`` (one pass); the worked example is read from
its committed result."""
import copy
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bpr
from physicroll import band_thermal as bt
from physicroll import exit_temperature as etl
from physicroll import recipe_search as rs
from physicroll import setup_check as sc
from tests.test_band_app_recipe import setup_answers

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / 'scenarios' / 'band_diagnosis_recipe.json'
RESULT = ROOT / 'artifacts' / 'band_diagnosis' / 'recipe-demo.result.json'
COLLECTOR = 'battery_collector_foil'
FIRST, LAST = etl.KEYS[etl.EARLIER], etl.KEYS[etl.LAST]


def k(c):
    return c + 273.15


def pair(lim):
    return tuple(None if lim[w] is None else (round(lim[w]['limit_c'], 6), lim[w]['origin'])
                 for w in (etl.EARLIER, etl.LAST))


class RuleTest(unittest.TestCase):
    def test_published_limits(self):
        self.assertEqual((bpr.COIL_OUT_EARLIER_LIMIT.high, bpr.COIL_OUT_EARLIER_LIMIT.sources),
                         (110, ('PT-T40',)))
        self.assertEqual(pair(etl.limits(COLLECTOR, 18e-6)),
                         ((110, 'published'), (80, 'published')))
        for pid in ('container_foil_smooth_wall', 'battery_tab_foil', 'hvac_fin_stock'):
            self.assertEqual(pair(etl.limits(pid, 100e-6)),
                             ((110, 'published'), (110, 'published')), pid)

    def test_foil_gauge_is_the_edge(self):
        self.assertIsNotNone(etl.limits('litho_sheet', 0.2e-3)[etl.EARLIER])
        self.assertEqual(pair(etl.limits('litho_sheet', 0.21e-3)), (None, None))
        self.assertEqual(pair(etl.limits('litho_sheet', None)), (None, None))

    def test_entered_limits_replace_only_their_own_passes(self):
        def lim(pid, h, e=None, l=None):
            return pair(etl.limits(pid, h, {etl.EARLIER: e, etl.LAST: l}))
        self.assertEqual(lim(COLLECTOR, 18e-6, k(100)), ((100, 'entered'), (80, 'published')))
        self.assertEqual(lim(COLLECTOR, 18e-6, None, k(90)), ((110, 'published'), (90, 'entered')))
        # another product: the last pass follows the other passes unless it has its own
        self.assertEqual(lim('container_foil_smooth_wall', 90e-6, k(120)),
                         ((120, 'entered'), (120, 'entered')))
        self.assertEqual(lim('litho_sheet', 0.3e-3, None, k(130)), (None, (130, 'entered')))

    def test_words_name_the_origin(self):
        lim = etl.limits(COLLECTOR, 18e-6)
        self.assertEqual(etl.words(lim[etl.LAST], '80 °C'), 'the coil limit (80 °C, published)')
        self.assertEqual(etl.words(lim[etl.EARLIER], '110 °C'),
                         'the exit temperature limit (110 °C, published)')
        lim = etl.limits(COLLECTOR, 18e-6, {etl.EARLIER: k(100), etl.LAST: k(90)})
        self.assertEqual(etl.words(lim[etl.EARLIER], '100 °C'),
                         'your exit temperature limit (100 °C, entered)')
        self.assertEqual(etl.words(lim[etl.LAST], '90 °C'),
                         'your exit temperature limit for the last pass (90 °C, entered)')


class InputTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = json.loads(SCENARIO.read_text(encoding='utf-8'))

    def validated(self, **recipe):
        c = copy.deepcopy(self.case)
        c['setup_check']['recipe'].update(recipe)
        return bd.validate_case(c)['setup_check']['recipe']

    def test_kept_only_when_entered(self):
        rc = self.validated()
        self.assertNotIn(FIRST, rc)
        self.assertNotIn(LAST, rc)
        rc = self.validated(**{FIRST: k(100), LAST: None})
        self.assertEqual(rc[FIRST], k(100))
        self.assertNotIn(LAST, rc)

    def test_range(self):
        for key in (FIRST, LAST):
            for bad in (k(39), k(201), 110, True, '383'):   # 110 K: a value given in °C
                with self.assertRaisesRegex(ValueError, key):
                    self.validated(**{key: bad})


class ThermalCheckTest(unittest.TestCase):
    """The same limits in the thermal check, with a synthetic result (no roll gap)."""

    def rows(self, t1, t2, product=COLLECTOR, recipe=None, finals=(2,)):
        case = {'case_schema': 'physicroll.band_case.v2', 'width_model': None,
                'tribology': {'strip_heat_fraction': 0.22, 'inlet_temperature_k': 318.15,
                              'lubricant': {}},
                'material': {'product': product}, 'pass': {'exit_thickness_m': 18e-6},
                'observation': {'band_positions_across_width_m': []},
                'setup_check': {'recipe': recipe}}
        heat = [{'label': lab, 'exit_temperature_k': k(t)} for lab, t in (('F1', t1), ('F2', t2))]
        tc = bt.thermal_check(
            {'process': {'heating': {'operating': heat[0], 'schedule': heat}},
             'product_check': {'final_pass_row_indices': list(finals)}}, case)
        return {r['label']: r for r in tc['strip_exit_temperatures']}, tc

    def test_a_pass_before_the_last_has_its_own_limit(self):
        r, tc = self.rows(105.0, 78.0)
        self.assertEqual((r['F1']['published_high'], r['F1']['verdict'], r['F1']['sources']),
                         (110, 'WITHIN_PUBLISHED_RANGE', ['PT-T40']))
        self.assertEqual((r['F2']['published_high'], r['F2']['verdict']),
                         (80, 'WITHIN_PUBLISHED_RANGE'))
        r, tc = self.rows(111.0, 78.0)
        self.assertEqual(r['F1']['verdict'], 'ABOVE_PUBLISHED_LIMIT')
        self.assertIsNone(tc['property_risk'])         # that statement is on the finished coil

    def test_no_known_last_pass_keeps_the_last_passs_limit(self):
        r, _ = self.rows(85.0, 78.0, finals=())
        self.assertEqual((r['F1']['published_high'], r['F1']['verdict']),
                         (80, 'ABOVE_PUBLISHED_LIMIT'))

    def test_entered_limits_and_the_published_property_statement(self):
        r, tc = self.rows(105.0, 85.0, recipe={FIRST: k(100), LAST: k(90)})
        self.assertEqual((r['F1']['verdict'], r['F1']['published_high']),
                         ('ABOVE_ENTERED_LIMIT', None))
        self.assertAlmostEqual(r['F1']['entered_high'], 100)
        self.assertEqual(r['F2']['verdict'], 'WITHIN_ENTERED_LIMIT')
        self.assertEqual(etl.row_limit(r['F2'])[1], 'entered')
        # 85 °C is within the limit entered and still above the published 80 °C: said
        self.assertEqual(tc['property_risk']['passes'], ['F2'])

    def test_other_products(self):
        r, tc = self.rows(105.0, 112.0, product='container_foil_smooth_wall')
        self.assertEqual([r[x]['verdict'] for x in ('F1', 'F2')],
                         ['WITHIN_PUBLISHED_RANGE', 'ABOVE_PUBLISHED_LIMIT'])
        self.assertIsNone(tc['property_risk'])
        # rolled doubled in the last pass: that pass is not compared
        r, _ = self.rows(105.0, 112.0, product='household_foil')
        self.assertEqual([r[x]['verdict'] for x in ('F1', 'F2')],
                         ['WITHIN_PUBLISHED_RANGE', 'NO_PUBLISHED_RANGE'])
        r, _ = self.rows(105.0, 112.0, product=None)
        self.assertEqual({x['verdict'] for x in r.values()}, {'NO_PUBLISHED_RANGE'})


class EvaluatorTest(unittest.TestCase):
    """The search reads the limit of a pass from the gauge it makes."""

    def rules(self, product=None, **recipe):
        c = json.loads(SCENARIO.read_text(encoding='utf-8'))
        c['setup_check']['recipe'].update(recipe)
        if product:                          # with the catalogue's word on the doubled pass
            c['setup_check']['product'] = product
            c['material']['final_pass_doubled'] = None
        eff = bd.validate_case(c)
        checked, _, _ = sc.route(eff, eff['setup_check'])
        return eff, rs.resolve(eff, eff['setup_check']['recipe'], checked)

    def test_limit_by_exit_gauge(self):
        eff, rules = self.rules()
        ev = rs.PassEvaluator(eff, rules)
        final = rules['final'][0]
        self.assertEqual(ev.exit_limit(final)['limit_c'], 80)
        self.assertEqual(ev.exit_limit(final * 1.01)['limit_c'], 110)

    def test_doubled_last_pass(self):
        eff, rules = self.rules('household_foil', final_thickness_m=18e-6)
        self.assertIsNone(rules['last_exit_gauge_m'])
        self.assertIn('the doubled last pass is not compared', rs.exit_temperature_sentence(rules))

    def test_one_pass_against_an_entered_limit(self):
        eff, rules = self.rules(**{FIRST: k(90)})
        ev = rs.PassEvaluator(eff, rules)
        e = ev.evaluate(133.4e-6, 68.4e-6)                    # about 105 °C
        c = next(c for c in e['checks'] if c['tier'] == 'published_product_limit')
        self.assertEqual((c['within'], c['origin']), (False, 'entered'))
        out = ev.violations(e, rs.DEFAULT_BLOCKING)
        self.assertEqual(out, [('published_product_limit',
                                'your exit temperature limit (90 °C, entered)')])
        self.assertEqual(rs._origin_of(out), 'entered')

    def test_sentences(self):
        _, rules = self.rules()
        s = rs.exit_temperature_sentence(rules)
        self.assertIn('110 °C (published) on every pass before the last, 80 °C (published) on the '
                      'last', s)
        self.assertIn('one patent on Al-Fe foil', s)
        self.assertIn('the coil has cooled to it', s)
        _, rules = self.rules(**{FIRST: k(100), LAST: k(90)})
        s = rs.exit_temperature_sentence(rules)
        self.assertIn('100 °C (entered by you) on every pass before the last, 90 °C (entered by '
                      'you) on the last', s)
        self.assertNotIn('patent', s)


class WorkedExampleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads(RESULT.read_text(encoding='utf-8'))

    def test_four_passes_and_the_check_agrees(self):
        b = self.r['setup_check']['recipe']
        ps = b['search']['passes']
        self.assertEqual(len(ps), 4)
        for p, t in zip(ps, (95.5, 105.0, 89.2, 75.6)):
            self.assertAlmostEqual(p['strip_exit_temperature_k'] - 273.15, t, delta=0.1)
        self.assertEqual(b['disagreements'], [])
        rows = self.r['thermal_check']['strip_exit_temperatures']
        self.assertEqual({x['is_final_pass']: x['published_high'] for x in rows},
                         {True: 80, False: 110})
        rule = next(x for x in b['search']['rules'] if x['id'] == 'exit_temperature')
        self.assertEqual((rule['earlier']['limit_c'], rule['last']['limit_c']), (110, 80))

    def test_the_chart_draws_both_limits(self):
        tv = bpl._temperature_view(self.r)
        self.assertEqual([(x['id'], x['limit_c'], x['words']) for x in tv['limit_lines']],
                         [('coil_limit', 80, 'Published coil limit leaving the final pass'),
                          ('earlier_limit', 110, 'Published exit temperature limit leaving a pass '
                                                 'before the last')])
        refs = bpl.temperature_chart(tv)['references']
        self.assertEqual([(x['value'], x['dash']) for x in refs], [(80, 'dashed'), (110, 'dotted')])


class AppTest(unittest.TestCase):
    def test_questions(self):
        q = bpl.RECIPE_QUESTION_BY_ID
        self.assertEqual((q['recipe_exit_limit'].unit, q['recipe_last_exit_limit'].unit),
                         ('degc', 'degc'))
        self.assertIn('110 °C for foil', q['recipe_exit_limit'].full_help)
        self.assertIn('80 °C for battery collector foil', q['recipe_last_exit_limit'].full_help)

    def test_answers_reach_the_case_and_come_back(self):
        base = json.loads(SCENARIO.read_text(encoding='utf-8'))
        p = bpl.file_preset(base)
        self.assertIsNone(setup_answers(p)['values']['recipe_exit_limit'])
        rc = bpl.case_from_answers(setup_answers(p, recipe_exit_limit=100,
                                                 recipe_last_exit_limit=85), p)['setup_check']['recipe']
        self.assertAlmostEqual(rc[FIRST], k(100))
        self.assertAlmostEqual(rc[LAST], k(85))
        base['setup_check']['recipe'].update({FIRST: rc[FIRST], LAST: rc[LAST]})
        got = bpl.answers_from_case(bd.validate_case(base))['values']
        self.assertAlmostEqual(got['recipe_exit_limit'], 100)
        self.assertAlmostEqual(got['recipe_last_exit_limit'], 85)


if __name__ == '__main__':
    unittest.main()
