"""The last pass, one sheet or a double pass (two sheets together): the choice beside the gauges.

The question ``doubled`` is asked for every product on both ways in; at a gauge only a doubled pass
reaches (4.0 to below 6 µm per sheet, ``thin_gauge.FLOORS``) the app takes the double pass itself
and says so, never over an answer the person gave. A proposal to a thin product gauge ends with
the doubled pass as its own row, so that no single-sheet pass is taken for it. Software
verification of the interface and the recipe's route only.
"""
import copy
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import friction_start
from physicroll import recipe_search as rs
from physicroll import thin_gauge as tg
from tests.test_band_app import EXAMPLES
from tests.test_band_app_recipe import plain_problems

UM = 1e-6


def preset(pid):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def setup_answers(product, gauge_um, origins=None, **values):
    v = {'product': product, 'recipe_mode': 'propose', 'recipe_stock': 50.0,
         'recipe_product_gauge': gauge_um}
    v.update(values)
    return {'way_in': 'setup', 'values': v, 'origins': dict(origins or {})}


def causes_answers(gauge_um, entry_um, origins=None, **values):
    v = {'entry_gauge': entry_um, 'exit_gauge': gauge_um}
    v.update(values)
    o = {'entry_gauge': 'estimated', 'exit_gauge': 'estimated'}
    o.update(origins or {})
    return {'way_in': 'causes', 'values': v, 'origins': o}


def notes(ns):
    return [n['text'] for n in ns if n['question'] == 'doubled']


class PrefillTest(unittest.TestCase):
    def test_every_product_can_go_to_5_and_5_5_um(self):
        mill = preset('foil_mill')
        for p in bprod.products():
            for g in (5.0, 5.5):
                with self.subTest(product=p.id, gauge=g):
                    out, ns = bpl.reconcile_answers(setup_answers(p.id, g), mill)
                    self.assertIs(out['values']['doubled'], True)
                    self.assertEqual(out['origins']['doubled'], bpl.GAUGE_ORIGIN)
                    self.assertEqual(len(notes(ns)), 1)
                    case = bpl.case_from_answers(out, mill)
                    self.assertIs(case['material']['final_pass_doubled'], True)
                    m = bpl.last_pass_model(case, 'setup')
                    self.assertEqual((m['kind'], m['level']), ('doubled', 'build'))
                    self.assertAlmostEqual(m['strip_gauge_m'], 2 * g * UM)

    def test_a_starting_points_no_is_not_an_answer_but_the_persons_is(self):
        ex = preset('example_setup_check')                      # its case says single sheet
        self.assertIs(ex['case']['material']['final_pass_doubled'], False)
        a = setup_answers('battery_collector_foil', 5.5, doubled=False)
        a['origins']['doubled'] = 'preset'
        out, _ = bpl.reconcile_answers(a, ex)
        self.assertIs(out['values']['doubled'], True)
        for origin in ('estimated', 'measured'):
            a['origins']['doubled'] = origin
            out, ns = bpl.reconcile_answers(a, ex)
            self.assertIs(out['values']['doubled'], False)
            self.assertEqual(notes(ns), [])
            with self.assertRaises(ValueError) as cm:           # and one sheet is refused there
                bpl.case_from_answers(out, ex)
            self.assertIn('is too low', str(cm.exception))

    def test_taken_back_when_the_gauge_is_no_longer_thin(self):
        mill = preset('foil_mill')
        out, _ = bpl.reconcile_answers(setup_answers('battery_collector_foil', 5.5), mill)
        again, ns = bpl.reconcile_answers(copy.deepcopy(out), mill)
        self.assertEqual((again['values']['doubled'], notes(ns)), (True, []))    # said once
        out['values']['recipe_product_gauge'] = 12.0
        back, ns = bpl.reconcile_answers(out, mill)
        self.assertIsNone(back['values']['doubled'])
        self.assertNotIn('doubled', back['origins'])

    def test_the_ends_of_the_band(self):
        self.assertEqual([bpl.doubled_only(g * UM) for g in (3.9, 4.0, 5.0, 5.99, 6.0, 7.0, 12)],
                         [False, True, True, True, False, False, False])

    def test_finding_causes_reads_the_thinnest_pass(self):
        mill = preset('foil_mill')
        out, ns = bpl.reconcile_answers(causes_answers(5.5, 11.0), mill)
        self.assertIs(out['values']['doubled'], True)
        self.assertIn('5.5 µm', notes(ns)[0])
        case = bpl.case_from_answers(out, mill)
        self.assertIn(bpl.LAST_PASS_PROVENANCE, case['provenance'])
        # the tool's choice is not counted as a value the person entered
        self.assertNotIn('final_pass_doubled', case['provenance'])
        out, ns = bpl.reconcile_answers(causes_answers(18.0, 30.0), mill)
        self.assertIsNone(out['values'].get('doubled'))


class LinesTest(unittest.TestCase):
    def model(self, gauge, doubled, product='battery_collector_foil'):
        mill = preset('foil_mill')
        c = copy.deepcopy(mill['case'])
        c['material'].update(product=product, final_pass_doubled=doubled)
        c['pass'].update(entry_thickness_m=2 * gauge * UM, exit_thickness_m=gauge * UM)
        c['schedule'] = []
        return bpl.last_pass_model(bd.validate_case(c), 'causes')

    def test_the_words(self):
        m = self.model(5.5, True)
        self.assertEqual(m['line'], 'Double pass: 2 × 5.5 µm, 11 µm in the roll gap. Gauges are '
                                    'per sheet.')
        self.assertEqual(m['side'], 'Last pass: a double pass, 2 × 5.5 µm.')
        self.assertIn('no single sheet that thin is reported', m['note'])
        m = self.model(5.5, False)
        self.assertEqual((m['state'], m['side']), ('refused', ''))
        self.assertIn('Choose the double pass', m['note'])
        self.assertIn('usually rolled as a double pass', self.model(7.0, None)['note'])
        self.assertEqual(self.model(18.0, False)['note'], '')
        self.assertIn('nothing is computed', self.model(3.5, True)['note'])
        self.assertIn('Not said yet', self.model(18.0, None)['line'])
        # the catalogue's own answer is said to come from the product
        self.assertIn('Taken from the product', self.model(18.0, None, 'household_foil')['line'])

    def test_plain_words(self):
        for g in (3.5, 4.2, 5.5, 7.0, 18.0):
            for d in (True, False, None):
                m = self.model(g, d)
                self.assertEqual(plain_problems([m['line'], m['note'], m['side']]), [])
        self.assertEqual(plain_problems([bpl.LAST_PASS_TITLE, bpl.RECIPE_FLOOR_KIND_FIRST]
                                        + [w for _, w in bpl.LAST_PASS_CHOICES]), [])


class ProposalTest(unittest.TestCase):
    """The proposed route ends with the doubled pass: before, the last single-sheet pass was
    taken for it (its own check left out, its gauges doubled in the estimate)."""

    def case(self, schedule, **recipe):
        from tests.test_recipe_check import PROPOSE, fixture
        from tests.test_thin_doubled import NO_ROUTE
        keys = dict(PROPOSE, **NO_ROUTE)
        keys.update(final_thickness_m=5.5 * UM, transfer_thickness_m=[], **recipe)
        c = bd.validate_case(fixture(keys))
        c['material']['final_pass_doubled'] = True
        if not schedule:
            c['schedule'] = []
        return c

    def test_without_a_route(self):
        c = self.case(False)
        eff, block = rs.prepare(c)
        self.assertEqual(block['search']['status'], 'PROPOSED')
        rows = eff['schedule']
        self.assertEqual(rows[-1]['label'], 'D1 2 × 11→2 × 5.5 µm (double pass, proposed)')
        self.assertAlmostEqual(rows[-1]['entry_thickness_m'], 11 * UM)
        self.assertAlmostEqual(rows[-2]['exit_thickness_m'], 11 * UM)
        # the published double passes' starting value, at the entry gauge of the two sheets
        self.assertEqual(rows[-1]['friction_coefficient'], friction_start.pack_start(22 * UM))
        passes, checked = rs._route_of(eff)
        self.assertEqual([p['label'] for p in passes[:-1]], [p['label'] for p in checked])
        self.assertEqual(len(checked), len(block['search']['passes']))
        # the pass under study is the last single-sheet pass, not the doubled one
        self.assertAlmostEqual(eff['pass']['exit_thickness_m'], 11 * UM)

    def test_a_route_that_ends_above_the_product_gauge(self):
        c = self.case(True)
        end = c['schedule'][-1]['exit_thickness_m']
        self.assertGreater(end, 5.5 * UM)
        r = rs.resolve(c, c['setup_check']['recipe'], rs._route_of(c)[1])
        self.assertEqual(r['missing'], [])
        self.assertIsNone(r['doubled']['doubled_label'])
        self.assertAlmostEqual(r['final'][0], 11 * UM)
        self.assertIn('above the product gauge', r['doubled']['sentence'])
        self.assertEqual(tg.floor_level(5.5 * UM, 'doubled')[0], 'build')


if __name__ == '__main__':
    unittest.main()
