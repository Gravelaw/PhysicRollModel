"""The ten fixes of the foil science review of 2026-12-29 (SPEC29 amendment A12), one class each.

One coarse run of the battery-foil example (no schedule, about 20 s) is shared by the classes that
need an engine result; the rest are the module functions on hand numbers.
"""
import copy
import json
import re
import unittest
from pathlib import Path

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_process as bproc
from physicroll import band_report as brep
from physicroll import band_survey as bsv
from physicroll import foil_bite
from physicroll import friction_start as fs
from physicroll import recipe_search as rs
from physicroll import setup_check as sc
from physicroll import setup_targets as stg
from physicroll import thin_gauge as tg
from tests.test_band_lengthwise import COARSE

ROOT = Path(__file__).resolve().parents[1]
FOIL = ('along_coil', 'battery_foil', 'machine_today', 'mill_data', 'realistic_header', 'recipe',
        'setup_check', 'setup_check_forces')
R = {}


def scenario(name):
    return json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json')
                      .read_text(encoding='utf-8'))


def before(name):
    return json.loads((ROOT / 'tests' / 'fixtures' / 'scenarios_before_a12'
                       / f'band_diagnosis_{name}.json').read_text(encoding='utf-8'))


def result():
    if 'r' not in R:
        c = scenario('battery_foil')
        c['schedule'] = []
        c['width_model']['numerics'] = dict(COARSE)
        R['r'] = bd.diagnose(c)
    return R['r']


class FrictionByEntryGauge(unittest.TestCase):
    """Fix 1."""

    def test_the_table_falls_with_the_gauge_and_holds_its_ends(self):
        self.assertEqual([fs.friction_start(h * 1e-6) for h in (450, 200, 116, 80, 30, 19, 10)],
                         [0.045, 0.045, 0.045, 0.0275, 0.022, 0.022, 0.022])
        self.assertIsNone(fs.friction_start(0.6e-3))
        self.assertIsNone(fs.friction_range(None))
        xs = [fs.friction_start(h * 1e-6) for h in range(15, 450, 5)]
        self.assertEqual(xs, sorted(xs))
        for h in (20e-6, 50e-6, 100e-6, 300e-6):
            lo, hi = fs.friction_range(h)
            self.assertTrue(lo < fs.friction_start(h) < hi, h)

    def test_the_examples_and_starting_points_take_it(self):
        for name in FOIL:
            c = scenario(name)
            for src in [c['pass']] + c['schedule']:
                if src['friction_coefficient'] is not None:
                    self.assertEqual(src['friction_coefficient'],
                                     fs.friction_start(src['entry_thickness_m']), name)
        self.assertEqual(bsv.default_mill_case('foil')['pass']['friction_coefficient'],
                         fs.friction_start(50e-6))

    def test_only_the_named_inputs_of_the_examples_changed(self):
        for name in FOIL:
            a, b = before(name), scenario(name)
            for c in (a, b):
                c['tribology'].pop('use_computed_heat_partition', None)
                c['model_options'].pop('bite_model')
                c['observation'].pop('intermittent_duration_s')
                for src in [c['pass']] + c['schedule']:
                    for k in ('friction_coefficient', 'measured_roll_force_n',
                              'measured_provenance'):
                        src.pop(k, None)
                for k in ('provenance', 'notes'):
                    c.pop(k)
                (c.get('setup_check') or {}).pop('provenance', None)
            self.assertEqual(a, b, name)

    def test_the_typical_foil_mill_follows_the_entry_gauge_unless_a_friction_is_given(self):
        pre = next(p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))
                   if p['id'] == 'foil_mill')

        def built(**values):
            return bpl.case_from_answers({'values': dict({'entry_gauge': 110, 'exit_gauge': 60},
                                                         **values),
                                          'origins': {k: 'estimated' for k in values}}, pre)
        c = built()
        self.assertEqual(c['pass']['friction_coefficient'],
                         fs.friction_start(c['pass']['entry_thickness_m']))
        self.assertTrue(any('starting value for its entry gauge' in n for n in c['notes']))
        self.assertEqual(built(friction=0.03)['pass']['friction_coefficient'], 0.03)

    def test_both_ends_of_the_range_are_shown(self):
        b = result()['foil_regime']['friction_range']
        row, = b['passes']
        lo, hi = row['force_per_width_range_n_m']
        own = result()['foil_regime']['bite']['separating_force_per_width_n_m']
        self.assertTrue(lo < own < hi)
        self.assertEqual(row['position'], 'inside')
        self.assertIn('kN/mm', row['sentence'])
        self.assertIn('Friction near this gauge in published passes', brep.render_band_report(
            result()))

    def test_a_pass_with_a_logged_force_has_no_published_range(self):
        c = bd.validate_case(scenario('setup_check_forces'))
        self.assertTrue(all(r['label'].startswith('ALT') for r in
                            bd._friction_ranges(c, 'single_sheet')['passes']))

    def test_the_pass_search_takes_the_friction_of_the_route(self):
        rules = {'friction': {'value': 0.022, 'points': [(3e-5, 0.022), (5e-5, 0.0249),
                                                         (2.6e-4, 0.045)]}}
        self.assertEqual(rs.friction_of(rules, 2.6e-4), 0.045)
        self.assertEqual(rs.friction_of(rules, 2e-5), 0.022)
        self.assertEqual(rs.friction_of(rules, 3e-5, 2.0), 0.044)
        self.assertTrue(0.022 < rs.friction_of(rules, 4e-5) < 0.0249)
        self.assertEqual(rs.friction_of({'friction': {'value': 0.03}}, 1e-4), 0.03)


class HalfSpaceModel(unittest.TestCase):
    """Fix 2."""

    def test_the_foil_starting_points_use_it_and_the_options_keep_their_meaning(self):
        for name in FOIL:
            c = scenario(name)
            self.assertEqual(c['model_options']['bite_model'], 'auto_half_space', name)
            self.assertIs(c['tribology']['use_computed_heat_partition'], True, name)
        self.assertEqual(bsv.default_mill_case('foil')['model_options']['bite_model'],
                         'auto_half_space')
        self.assertEqual(bd.NOMINAL_MODEL_ORDER['auto'][:2], ('hitchcock', 'mattress'))
        self.assertIn('BITE_FROM_REDUCED_HALF_SPACE_MODEL', result()['flags'])

    def test_force_over_mattress_grows_as_the_foil_gets_thinner(self):
        c = bd.validate_case(scenario('battery_foil'))
        ns = bd.NominalPassStates(c)
        ratio = {}
        for r in c['schedule'][3:5]:
            src = dict(r, friction_coefficient=0.03)
            ratio[r['label'][:2]] = (ns.state(src, model='half_space')['force_n']
                                     / ns.state(src, model='mattress')['force_n'])
        self.assertGreater(ratio['F1'], 1.3)
        self.assertGreater(ratio['F2'], 1.9)

    def test_a_not_credible_thin_pass_stays_unused(self):
        flags = ['EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN']
        for option in ('auto', 'auto_half_space'):
            self.assertTrue(tg.fallback_not_used(option, 'reduced_half_space', 10e-6, flags, 5e6))
        self.assertFalse(tg.fallback_not_used('auto_half_space', 'reduced_half_space', 18e-6,
                                              flags, 5e6))
        self.assertFalse(tg.fallback_not_used('half_space', 'reduced_half_space', 10e-6, flags,
                                              5e6))


class ForwardSlip(unittest.TestCase):
    """Fix 3."""

    def test_the_threshold_follows_the_planned_slip(self):
        for um, want in ((300, 0.15), (100, 0.15), (47, 0.20), (23, 0.25), (12, 0.25)):
            self.assertAlmostEqual(foil_bite.large_slip(um * 1e-6), want, delta=1e-12)
        self.assertAlmostEqual(foil_bite.planned_slip(215e-6), 0.10, delta=1e-12)

    def test_a_roll_mark_is_judged_over_the_range(self):
        c = scenario('battery_foil')
        for k in ('width_model', 'tribology', 'gauge_control', 'drive', 'measurement'):
            c.pop(k, None)
        c['schedule'] = []
        c['observation'] = {k: [] if isinstance(v, list) else None
                            for k, v in c['observation'].items()}
        turn = 2 * 3.141592653589793 * c['pass']['work_roll_radius_m']
        c['observation'].update(orientation='transverse', pitch_observations=[
            {'exit_speed_m_s': u, 'pitch_m': turn * 1.20} for u in (13.0, 8.0)])
        r = bd.diagnose(c)
        self.assertLess(r['bite']['forward_slip_fraction'], 0.15)
        h = next(x for x in r['hypotheses'] if x['id'] == 'work_roll_borne_marks')
        pitch = next(e for e in h['evidence'] if e.get('slip_range'))
        self.assertEqual(pitch['verdict'], 'SUPPORTS')      # 20 %: above the model, planned


class ExitTemperature(unittest.TestCase):
    """Fix 4."""

    def test_the_roll_enters_warmer_than_the_oil_and_the_balance_closes(self):
        r = result()
        self.assertIn(bproc.SPRAY_BALANCE_ENTRY_FLAG, json.dumps(r['process']))
        op = r['process']['heating']['operating']
        hp = op['heat_partition']
        entry = hp['roll_entry_surface_temperature_k']
        w = r['inputs']['width_model']
        self.assertGreater(entry, r['inputs']['tribology']['inlet_temperature_k'])
        self.assertGreater(entry, w['coolant_temperature_k'])
        self.assertTrue(343 < op['exit_temperature_k'] < 373)       # 70 to 100 °C, as coils read

    def test_the_entered_share_alone_gives_the_old_temperature(self):
        c = scenario('battery_foil')
        c['tribology']['use_computed_heat_partition'] = False
        c['schedule'], c['width_model'] = [], None
        t = bd.diagnose(c)['process']['heating']['operating']['exit_temperature_k']
        self.assertLess(t, 335)


class SprayRange(unittest.TestCase):
    """Fix 5."""

    def test_weak_cooling_is_said(self):
        w = result()['width']['thermal_sensitivity']['low_spray_words']
        self.assertIn('1000', w.replace(',', ''))
        self.assertIn('500', w)
        self.assertIn(w[:60], re.sub('<[^>]+>', '', brep.render_band_report(result())))


class FlatnessUndecided(unittest.TestCase):
    """Fix 6."""

    def test_two_estimates_that_disagree_count_for_nothing(self):
        r = result()
        b = r['width']['shape']['band_state_between_estimates']
        self.assertEqual(b['status'], 'UNDECIDED')
        self.assertIn('BAND_STATE_UNDECIDED_BETWEEN_TWO_ESTIMATES', r['flags'])
        states = {(x['first_estimate_state'], x['second_estimate_state']) for x in b['bands']}
        self.assertEqual(states, {('LATENT_UNDER_TENSION', 'MANIFEST_BUCKLE')})
        self.assertEqual(r['hypotheses'][0]['id'], 'nozzle_thermal_stripe')
        seen = 0
        for h in r['hypotheses']:
            for e in h['evidence']:
                if e['criterion'].startswith(('visible only after', 'loose / buckle')) and \
                        'UNDECIDED' in str(e.get('observed', '')):
                    seen += 1
                    self.assertEqual(e['verdict'], 'NEUTRAL')
        self.assertGreaterEqual(seen, 4)


class ChatterMargin(unittest.TestCase):
    """Fix 7."""

    def test_it_counts_a_little_and_is_never_the_closest_limit(self):
        self.assertEqual(bd.CHATTER_MARGIN_WEIGHT, 'weak')
        row = {'label': 'F1', 'margin_fraction': 0.01, 'status': 'WITHIN', 'limit_origin':
               'computed', 'sentence': 'x.', 'plain_name': 'x', 'margin': 1.0}
        rows = [dict(row, class_id='chatter_marks'), dict(row, class_id='roll_kiss')]
        got = sc._closest_computed(copy.deepcopy(rows))
        self.assertNotIn('chatter_marks', [x['class_id'] for x in got])


class ToleranceClass(unittest.TestCase):
    """Fix 8 (the rows themselves: ``test_setup_check_targets``)."""

    def test_battery_foil_starts_at_the_ordinary_class(self):
        self.assertEqual(stg.STANDARD_DEFAULT_CLASS['battery_collector_foil'],
                         'ordinary precision')
        self.assertIn('TIGHTER_CLASS_NOT_ORDERED', sc.CLASS_STATUSES)


class Pinholes(unittest.TestCase):
    """Fix 9."""

    def test_every_table_that_names_the_product(self):
        r = next(x for x in json.loads((ROOT / 'artifacts' / 'band_diagnosis' /
                                        'setup-check-demo.result.json').read_text())
                 ['setup_check']['route_rows'] if x['class_id'] == 'pinholes')
        self.assertIn('tightest limit', r['sentence'])
        self.assertGreater(len(re.findall(r'(?:GB/T|T/|YS/T)', r['limits_words'])), 1)


class StartingStrengths(unittest.TestCase):
    """Fix 10 (in through PR 110)."""

    def test_capacitor_foil_and_can_stock_have_their_own(self):
        self.assertGreaterEqual(len(bsv.AS_ROLLED_STRENGTH), 4)


if __name__ == '__main__':
    unittest.main()
