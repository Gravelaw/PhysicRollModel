"""SPEC29 amendment A13: the double pass checked like the other passes, as an estimate.

``doubled_pack``: the pack of two sheets as the pass under study of its own case, one strip of
twice the gauge, and the rows of the set-up table formed from that state; ``friction_start``: the
friction of published double passes; ``setup_check.checked_passes``: a double pass that the route
does not contain. Software verification and a check that the fitted friction gives back the
printed forces it was fitted to; not a validation of the model.
"""
import copy
import json
import statistics
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import doubled_pack as dp
from physicroll import friction_start as fs
from physicroll import recipe_search as rs
from physicroll import setup_check as sc
from physicroll import thin_gauge as tg
from physicroll.band_report import render_band_report
from tests import before_a12
from tests.test_thin_doubled import doubled_fixture

UM = 1e-6
RUN = {}


def fixture():
    """The doubled fixture with every pass computed on its own, the double pass at the starting
    friction of published double passes."""
    c = doubled_fixture()
    c['setup_check']['per_pass'] = 'all'
    c['schedule'][1]['friction_coefficient'] = fs.pack_start(2 * 13.8 * UM)
    return c


def run():
    if not RUN:
        RUN['r'] = json.loads(bd.result_json(bd.diagnose(fixture(), path='setup')))
    return copy.deepcopy(RUN['r'])


class Friction(unittest.TestCase):
    # entry and exit tension (MPa) of the thin records; 40 where none is printed
    TENSIONS = {
        'LG-CN45B-doubled': (37.5, 35), 'TF-CN1048': (49, 34), 'PK-S16': (44.5, 36.5),
        'PQF-CN102': (52, 40), 'TF-CN1011': (30, 45), 'TF-CN2016': (40, 40)}

    def test_the_table_holds_its_sources(self):
        """Every record's friction band meets the range at its pack entry gauge; the starting
        value lies in the range."""
        records = {r['id']: r for r in tg.FORCE_RECORDS}
        self.assertEqual({i for i, *_ in fs.PACK_SOURCES},
                         {i for i, r in records.items() if r['kind'] == 'doubled'})
        for i, lo, hi in fs.PACK_SOURCES:
            low, high = fs.pack_range(records[i]['strip_entry_m'])
            self.assertLessEqual(low, hi + 5e-4, i)
            self.assertGreaterEqual(high, lo - 5e-4, i)
        for h, mu, low, high in fs.PACK_ANCHORS:
            self.assertEqual((fs.pack_start(h), fs.pack_range(h)), (mu, (low, high)))
            self.assertTrue(low <= mu <= high)
        self.assertLess(fs.pack_start(22 * UM), fs.friction_start(22 * UM))
        self.assertIsNone(fs.pack_start(None))
        self.assertIsNone(fs.pack_range(0.5e-3))

    def test_the_fit_gives_back_the_printed_forces_within_its_stated_spread(self):
        case = bd.validate_case(bd.load_case(before_a12.path('setup_check')))
        case['model_options']['bite_model'] = 'auto_half_space'
        ns = bd.NominalPassStates(case)
        records = {r['id']: r for r in tg.FORCE_RECORDS}
        ratios = []
        for i, (s0, s1) in self.TENSIONS.items():
            r = records[i]
            src = dict(case['pass'], entry_thickness_m=r['strip_entry_m'],
                       exit_thickness_m=r['strip_exit_m'], mean_flow_stress_pa=200e6,
                       entry_tension_pa=s0 * 1e6, exit_tension_pa=s1 * 1e6,
                       friction_coefficient=fs.pack_start(r['strip_entry_m']))
            got = ns.state(src)['force_n'] / case['pass']['width_m']
            ratios.append(got / statistics.mean(r['force_per_width_n_m']))
        self.assertTrue(0.3 < min(ratios) and max(ratios) < 2.4, ratios)
        self.assertAlmostEqual(statistics.median(ratios), 1.0, delta=0.35)

    def test_a_proposed_double_pass_takes_it_only_where_nothing_was_entered(self):
        case = bd.validate_case(doubled_fixture())
        case['model_options']['bite_model'] = 'auto_half_space'
        start = {'friction': {'points': [(h, fs.friction_start(h)) for h in (50e-6, 25e-6)]}}
        f = rs.pack_friction(case, start, 11 * UM)
        self.assertEqual((f['value'], f['source']),
                         (fs.pack_start(22 * UM), 'published_double_passes'))
        own = {'friction': {'points': [(50e-6, 0.031), (25e-6, 0.027)]}}
        f = rs.pack_friction(case, own, 11 * UM)
        self.assertEqual(f['source'], 'route_by_entry_gauge')
        self.assertGreaterEqual(f['value'], 0.027)
        case['pass']['friction_coefficient'] = 0.0261
        self.assertEqual(rs.pack_friction(case, {}, 11 * UM)['value'], 0.0261)
        # fitted with the half-space foil model, so not offered to another one
        case['model_options']['bite_model'] = 'auto'
        self.assertNotEqual(rs.pack_friction(case, start, 11 * UM)['source'],
                            'published_double_passes')


class ThePack(unittest.TestCase):
    def test_the_case_of_the_pack(self):
        case = bd.validate_case(fixture())
        before = copy.deepcopy(case)
        passes, _, _ = sc.route(case, case['setup_check'])
        last = passes[-1]
        self.assertEqual(dp.why_not(case, case['setup_check'], last), '')
        sub = dp.pack_case(case, last)
        self.assertAlmostEqual(sub['pass']['entry_thickness_m'], 27.6 * UM)
        self.assertAlmostEqual(sub['pass']['exit_thickness_m'], 13.0 * UM)
        self.assertIs(sub['material']['final_pass_doubled'], False)     # not doubled twice
        self.assertEqual(case, before)

    def test_when_it_is_not_computed(self):
        c = fixture()
        c['setup_check']['per_pass'] = 'case_pass_only'
        case = bd.validate_case(c)
        last = sc.route(case, case['setup_check'])[0][-1]
        self.assertIn('every pass', dp.why_not(case, case['setup_check'], last))
        case = bd.validate_case(fixture())
        thin = dict(last, src=dict(last['src'], exit_thickness_m=3.9 * UM))
        self.assertIn('below 4 µm', dp.why_not(case, case['setup_check'], thin))
        self.assertTrue(dp.why_not(case, case['setup_check'], dict(last, is_case_pass=True)))

    def test_the_rows(self):
        s = run()['setup_check']
        k = s['doubled_pass']['pack']
        self.assertEqual((k['status'], k['counted'], k['headline']), (dp.STATUS, False, False))
        rows = {r['class_id']: r for r in k['rows']}
        single = {r['class_id'] for r in s['passes'][0]['rows']}
        self.assertEqual(set(rows), single - set(dp.LEFT_OUT))
        self.assertEqual({x['class_id'] for x in k['left_out']},
                         single & set(dp.LEFT_OUT))
        for i in ('mill_force', 'mill_power', 'mill_speed', 'reel_tension_entry',
                  'reel_tension_exit', 'bending_range', 'roll_kiss'):
            self.assertNotIn(rows[i]['status'], ('NOT_ASSESSABLE', 'FAILED'), i)
        for r in k['rows']:
            self.assertTrue(r['estimate'])
            self.assertEqual(r['gauge_of'], 'sheet' if r['class_id'] in sc.GAUGE_BUDGET_IDS
                             else r['gauge_of'])
        self.assertEqual(rows['thickness']['gauge_of'], 'sheet')
        self.assertEqual(rows['mill_force']['gauge_of'], 'pack')

    def test_the_temperature_is_not_compared_with_an_exit_temperature_limit(self):
        """SPEC29 A14: a doubled last pass is not compared, a limit entered for the last pass
        included. Can stock has the row; no product that is usually doubled does."""
        c = fixture()
        c['material'].update(product='can_body_stock', final_pass_doubled=True)
        c['setup_check']['recipe'] = {
            'mode': 'check_entered', 'provenance': 'test',
            'exit_temperature_limit_k': 320.0, 'last_pass_exit_temperature_limit_k': 320.0}
        k = json.loads(bd.result_json(bd.diagnose(c, path='setup')))['setup_check'][
            'doubled_pass']['pack']
        self.assertEqual(k['status'], dp.STATUS)
        self.assertNotIn('softening_in_coil', [r['class_id'] for r in k['rows']])
        self.assertIn('softening_in_coil', [x['class_id'] for x in k['left_out']])
        self.assertFalse(any(r['class_id'] != 'fire' and r.get('limit_unit') == 'K'
                             for r in k['rows']))

    def test_never_the_headline_never_counted(self):
        s = run()['setup_check']
        k = s['doubled_pass']['pack']
        self.assertFalse(any(k['sentence'] in t for t in s['sentences']))
        self.assertEqual(len(s['passes']), 1)
        counted = sum(s['status_counts'].values())
        self.assertLess(counted, len(k['rows']) + sum(len(p['rows']) for p in s['passes']) + 1)

    def test_the_state_agrees_with_the_one_strip_estimate(self):
        """Two ways to the same pass: the nominal one-strip solve and the full state."""
        r = run()['setup_check']
        e = r['doubled_pass']['estimate']
        row = next(x for x in r['doubled_pass']['pack']['rows'] if x['class_id'] == 'mill_force')
        self.assertAlmostEqual(row['value'] / e['force_n'], 1.0, delta=0.05)

    def test_the_friction_range_is_shown(self):
        d = run()['setup_check']['doubled_pass']
        ends = [x['friction_coefficient'] for x in d['friction_range']['ends']]
        self.assertEqual(ends, list(fs.pack_range(2 * 13.8 * UM)))

    def test_page_and_report(self):
        r = run()
        part = bpl.setup_summary(r)['setup_view']['doubled_part']
        c = part['checks']
        self.assertEqual(c['title'], bpl.DOUBLED_CHECKS_TITLE)
        self.assertIn('thickness', [x['id'] for x in c['rows']])
        # force and power stand in the table above; not a second time
        self.assertFalse(any(x['id'] in bpl.DOUBLED_TABLE_IDS and x['status'] not in
                             bpl.SETUP_DRAWN for x in c['rows']))
        self.assertTrue(c['notes'])
        html = render_band_report(r)
        self.assertIn(bpl.DOUBLED_CHECKS_TITLE, html)
        # a result stored before the double pass was computed on its own still renders
        for key in ('pack', 'friction_range'):
            r['setup_check']['doubled_pass'].pop(key, None)
        self.assertIsNone(bpl.setup_summary(r)['setup_view']['doubled_part']['checks'])
        self.assertNotIn(bpl.DOUBLED_CHECKS_TITLE, render_band_report(r))


class NotInTheRoute(unittest.TestCase):
    def test_every_pass_is_checked_when_the_route_ends_above_the_product(self):
        c = doubled_fixture()
        c['material']['final_pass_doubled'] = True
        case = bd.validate_case(c)
        s = case['setup_check']
        passes = sc.route(case, s)[0]
        checked, doubled, _, inside = sc.checked_passes(case, s, passes)
        self.assertEqual((len(checked), doubled, inside), (1, 'yes', True))
        s['recipe'] = {'final_thickness_m': 5 * UM}
        checked, doubled, _, inside = sc.checked_passes(case, s, passes)
        self.assertEqual((len(checked), doubled, inside), (2, 'yes', False))
        s['recipe'] = {'final_thickness_m': 6.5 * UM}
        self.assertTrue(sc.checked_passes(case, s, passes)[3])


if __name__ == '__main__':
    unittest.main()
