"""SPEC29 package 12: the doubled pass as one strip of twice the gauge, marked an estimate.

``thin_gauge.one_strip`` against the planner's probe (SPEC29 section 0.4); the floors per sheet;
the set-up check's ``doubled_pass`` block (an estimate, never the headline, never counted); the
recipe's gauge before doubling (route, rule, entered reduction) and its estimate; the survey's
doubled rows. Nominal solves and the set-up check's block function; no full ``diagnose``
except one set-up run of a two-pass fixture whose last pass is doubled. Under 60 s.
"""
import copy
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_survey as bs
from physicroll import limitations as lim
from physicroll import recipe_search as rs
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from physicroll import thin_gauge as tg
from physicroll.band_report import render_band_report

ROOT = Path(__file__).resolve().parents[1]
FOIL = ROOT / 'scenarios' / 'band_diagnosis_battery_foil.json'
PROBE = {'mean_flow_stress_pa': 185e6, 'entry_tension_pa': 38e6, 'exit_tension_pa': 42e6}
_EFF = {}


def _eff():
    if not _EFF:
        with open(FOIL, encoding='utf-8') as f:
            eff = bd.validate_case(json.load(f))
        eff['pass']['width_m'] = 1.0
        _EFF['eff'] = eff
    return _EFF['eff']


def _src(h0, h1, mu):
    return dict(_eff()['pass'], entry_thickness_m=h0, exit_thickness_m=h1,
                friction_coefficient=mu, **PROBE)


class OneStrip(unittest.TestCase):
    def test_2x9_to_2x4_5_against_the_probe(self):
        for mu, want, model in ((0.015, 1.078e6, 'experimental_mattress'),
                                (0.02, 2.491e6, 'experimental_mattress'),
                                (0.03, 16.15e6, 'reduced_half_space')):
            with self.subTest(mu=mu):
                e = tg.one_strip(_eff(), _src(9e-6, 4.5e-6, mu), 'doubled', label='P')
                self.assertEqual(e['status'], tg.ESTIMATE)
                self.assertEqual(e['model'], model)
                self.assertAlmostEqual(e['force_per_width_n_m'] / want, 1.0, delta=1e-3)
                self.assertEqual((e['strip_entry_thickness_m'], e['strip_exit_thickness_m']),
                                 (18e-6, 9e-6))
                self.assertIn(tg.ESTIMATE_FLAG, e['marks'])
                self.assertIn('an estimate', e['sentence'])
                self.assertIn('sheet-to-sheet interface', e['sentence'])
                # LG-CN45B's printed 1800 ± 100 kN, as a records view (not judged)
                self.assertEqual(e['force_records']['kind'], 'doubled')
                self.assertEqual(e['force_records']['records'], ['LG-CN45B-doubled'])
                self.assertEqual(e['pass_heating']['heat_per_sheet_share'], 0.5)
                json.dumps(e)
        e = tg.one_strip(_eff(), _src(9e-6, 4.5e-6, 0.03), 'doubled')
        self.assertIn(tg.FALLBACK_FLAG, e['marks'])
        # ruling B: a not-credible fallback is shown, not used against the limits
        self.assertTrue(e['not_used'])
        self.assertEqual(e['bite_credibility'], bd.CREDIBILITY_OUTSIDE)
        self.assertIn('not credible, not used', e['sentence'])
        row = sc._doubled_limit_row('separating_force_n', 'roll force', e['force_n'], 'N', 5e6,
                                    'x', e['not_used_reason'])
        self.assertEqual(row['status'], 'ESTIMATE_NOT_CREDIBLE_NOT_USED')
        self.assertNotIn('margin', row)
        e = tg.one_strip(_eff(), _src(9e-6, 4.5e-6, 0.015), 'doubled')
        self.assertFalse(e['not_used'])

    def test_floors_per_sheet(self):
        e = tg.one_strip(_eff(), _src(6.7e-6, 3.9e-6, 0.02), 'doubled')
        self.assertEqual(e['status'], 'REFUSED_BELOW_FLOOR')
        self.assertNotIn('force_n', e)
        self.assertIn('below 4 µm', e['sentence'])
        e = tg.one_strip(_eff(), _src(7.2e-6, 4.2e-6, 0.02), 'doubled')
        self.assertEqual((e['status'], e['floor']['level']), (tg.ESTIMATE, 'cover_marked'))
        self.assertIn('at the limit of doubled rolling', e['floor']['sentence'])
        e = tg.one_strip(_eff(), _src(8.6e-6, 5e-6, 0.02), 'doubled')
        self.assertIn('capacitor-foil gauge', e['floor']['sentence'])
        e = tg.one_strip(_eff(), _src(9e-6, 4.5e-6, 0.02), 'doubled', sheets=4)
        self.assertEqual(e['status'], 'NOT_MODELLED_MORE_THAN_TWO_SHEETS')
        self.assertIn('the published route to 4.0 µm', e['sentence'])
        with self.assertRaises(ValueError):
            tg.one_strip(_eff(), _src(9e-6, 4.5e-6, 0.02), 'single_sheet')

    def test_flag_registered_inside_blocks(self):
        # SPEC29 package 18: translated by the app now (band_plain.FLAGS), so the flag moved
        # from BLOCK_FLAG_REGISTER into FLAG_REGISTER with the same row
        self.assertEqual(lim.FLAG_REGISTER[tg.ESTIMATE_FLAG], ('L-THIN-05',))
        self.assertNotIn(tg.ESTIMATE_FLAG, lim.BLOCK_FLAG_REGISTER)
        doc = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertIn('| L-THIN-05 |', doc)
        self.assertIn(f'| `{tg.ESTIMATE_FLAG}` |', lim.block_text(doc, 'flag-index'))


def doubled_fixture():
    """The set-up demo's mill, a route 25 -> 13.8 µm then a doubled last pass 2 x 13.8 ->
    2 x 6.5 µm (converter foil, catalogue 'yes'); coarse numerics. The pass under study is the
    pass before the doubled one."""
    from tests.test_setup_check_passes import COARSE, QUICK
    c = bd.load_case(ROOT / 'scenarios' / 'band_diagnosis_setup_check.json')
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    base = c['schedule'][4]
    t1 = dict(base, label='T1 0.030->0.0138 mm', entry_thickness_m=30e-6,
              exit_thickness_m=13.8e-6, mean_flow_stress_pa=175e6, friction_coefficient=0.02)
    t2 = dict(base, label='T2 2 x 0.0138->2 x 0.0065 mm (doubled)', entry_thickness_m=13.8e-6,
              exit_thickness_m=6.5e-6, mean_flow_stress_pa=185e6, friction_coefficient=0.02)
    c['schedule'] = [t1, t2]
    for k in sc.SUB_PASS_KEYS:
        c['pass'][k] = t1[k]
    c['material']['product'] = 'converter_foil'
    c['material']['final_pass_doubled'] = None
    c['setup_check'].update(product=None, route_labels=[t1['label'], t2['label']],
                            per_pass='case_pass_only', per_pass_workers=None, sensitivity=None)
    return c


class SetUpCheck(unittest.TestCase):
    def test_block_function(self):
        case = bd.validate_case(doubled_fixture())
        passes, _, _ = sc.route(case, case['setup_check'])
        d = sc.doubled_pass_block(case, passes[-1], 'the catalogue')
        self.assertEqual(d['status'], tg.ESTIMATE)
        self.assertFalse(d['headline'])
        self.assertFalse(d['counted'])
        for row in d['limit_rows']:
            self.assertIn(row['status'], sc.DOUBLED_ESTIMATE_STATUSES)
            self.assertNotIn(row['status'], rr.ROW_STATUSES)     # never a count of the check
            self.assertTrue(row['status'].startswith('ESTIMATE'))
        force = d['limit_rows'][0]
        self.assertEqual(force['limit'], case['mill_limits']['max_separating_force_n'])
        self.assertIsNotNone(force['margin'])
        items = [x['item'] for x in d['per_sheet_rows']]
        self.assertEqual(items, ['floor', 'wrinkle_rule', 'pinholes'])
        self.assertEqual(d['per_sheet_rows'][0]['gauge_per_sheet_m'], 6.5e-6)
        self.assertIn('Not the headline and not counted', d['sentence'])
        json.dumps(d)

    def test_one_set_up_run(self):
        c = doubled_fixture()
        r = bd.diagnose(c, path='setup')
        s = r['setup_check']
        # the route check as before: up to the pass before the doubled one, flagged
        self.assertEqual(s['route']['last_pass_doubled'], 'yes')
        self.assertEqual(s['route']['checked_labels'], ['T1 0.030->0.0138 mm'])
        self.assertIn(sc.DOUBLED_FLAG, s['flags'])
        d = s['doubled_pass']
        self.assertEqual(d['label'], 'T2 2 x 0.0138->2 x 0.0065 mm (doubled)')
        self.assertEqual(d['estimate']['status'], tg.ESTIMATE)
        # not the headline, not counted
        self.assertNotIn(d['sentence'], s['sentences'])
        self.assertFalse(set(sc.DOUBLED_ESTIMATE_STATUSES) & set(s['status_counts']))
        self.assertNotIn(tg.ESTIMATE_FLAG, r['flags'])
        self.assertNotIn(tg.ESTIMATE_FLAG, s['flags'])
        html = render_band_report(r)
        self.assertIn('The doubled pass, estimated as one strip of twice the gauge', html)
        json.loads(bd.result_json(r))


NO_ROUTE = {'flow_stress': [{'exit_thickness_m': 50e-6, 'mean_flow_stress_pa': 170e6},
                           {'exit_thickness_m': 4e-6, 'mean_flow_stress_pa': 190e6}],
            'speed_by_gauge': [{'exit_thickness_m': 50e-6, 'exit_speed_m_s': 8.0},
                               {'exit_thickness_m': 4e-6, 'exit_speed_m_s': 10.0}],
            'tension_share': {'entry': 0.2, 'exit': 0.22}}


class Recipe(unittest.TestCase):
    def case(self, schedule=True, **recipe):
        from tests.test_recipe_check import PROPOSE, fixture
        if not schedule:          # without a route the recipe needs its own rules
            recipe = dict(NO_ROUTE, **recipe)
        c = bd.validate_case(fixture(dict(PROPOSE, **recipe)))
        c['material']['final_pass_doubled'] = True
        if not schedule:
            c['schedule'] = []
        return c

    def rules(self, case):
        return rs.resolve(case, case['setup_check']['recipe'], rs._route_of(case)[1])

    def test_with_a_doubled_route(self):
        case = self.case(final_thickness_m=None, transfer_thickness_m=[])
        r = self.rules(case)
        self.assertEqual(r['missing'], [])
        d = rs.doubled_block(r, case)
        self.assertEqual(d['status'], rs.DOUBLED_NOT_PROPOSED)
        e = d['estimate']
        self.assertEqual((e['gauge_per_sheet_entry_m'], e['gauge_per_sheet_exit_m']),
                         (30e-6, 18e-6))
        self.assertEqual(e['pass_from'], 'the doubled pass of your route')
        self.assertIn(tg.ESTIMATE_FLAG, e['marks'])

    def test_without_a_route_the_rule_and_the_entered_reduction(self):
        r = self.rules(self.case(schedule=False, transfer_thickness_m=[]))
        self.assertEqual(r['missing'], [])
        self.assertAlmostEqual(r['final'][0], 36e-6, delta=1e-15)      # 18 µm / (1 - 0.5)
        self.assertIn('LG-CN45B', r['doubled']['doubled_reduction_from'])
        r = self.rules(self.case(schedule=False, transfer_thickness_m=[],
                                 doubled_reduction=0.4))
        self.assertAlmostEqual(r['final'][0], 30e-6, delta=1e-15)
        self.assertEqual(r['doubled']['doubled_reduction_from'],
                         'entered (setup_check.recipe.doubled_reduction)')
        d = rs.doubled_block(r, self.case(schedule=False, transfer_thickness_m=[],
                                          doubled_reduction=0.4))
        self.assertIn('pass under study', d['estimate']['pass_from'])
        # without a product gauge the input is still needed
        r = self.rules(self.case(schedule=False, final_thickness_m=None,
                                 transfer_thickness_m=[]))
        self.assertEqual([k for _, k in r['missing']], ['setup_check.recipe.final_thickness_m'])

    def test_below_the_doubled_floor_is_refused(self):
        r = self.rules(self.case(schedule=False, final_thickness_m=3.9e-6 + 1e-7,
                                 transfer_thickness_m=[]))
        self.assertEqual(r['missing'], [])
        with self.assertRaises(ValueError):
            rs.validate(dict({'mode': 'propose', 'provenance': 'x'}, final_thickness_m=3.9e-6))
        r = self.rules(self.case(schedule=False, final_thickness_m=4.2e-6,
                                 transfer_thickness_m=[]))
        self.assertIn('covered with a mark', r['doubled']['sentence'])
        with self.assertRaises(ValueError):
            rs.validate({'mode': 'propose', 'provenance': 'x', 'doubled_reduction': 0.9})


class Survey(unittest.TestCase):
    def test_doubled_rows_carry_the_estimate_and_keep_their_keys(self):
        _, row = bs.product_starter_case('converter_foil')
        self.assertTrue(row['doubled'])
        self.assertEqual(row['bite_status'], 'DOUBLED_PASS_NOT_MODELLED')
        self.assertIn('DOUBLED_FINAL_PASS_NOT_MODELLED', row['flags'])
        self.assertNotIn('separating_force_per_width_n_m', row)
        e = row['one_strip_estimate']
        self.assertEqual(e['status'], tg.ESTIMATE)
        self.assertEqual(e['strip_exit_thickness_m'], 2 * row['exit_thickness_m'])
        self.assertIn('an estimate', e['sentence'])
        html = bs._doubled_lines([row])
        self.assertIn('The doubled pass, estimated as one strip of twice the gauge', html)
        _, single = bs.product_starter_case('battery_collector_foil')
        self.assertNotIn('one_strip_estimate', single)


if __name__ == '__main__':
    unittest.main()
