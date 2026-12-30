"""Issue 95 (rank 7, items C1 and C2): "Output and drive energy" and the head and tail length
outside the thickness tolerance in "Check a set-up" (``physicroll.output_energy``).

Pinned here: the arithmetic on cases worked by hand (length from mass, width, thickness and
density; time; tonnes per hour; kWh per tonne; the strip of a ramp outside a tolerance); no
invented coil, power or handling time; the off-gauge metres against the timeline; that neither
block changes a row, tally, headline, closest margin or flag (one coarse engine run, and the
committed worked examples with and without the blocks); the handling question, case key, data
sheet round trip and counts; the page view, the report, the sources and the register. Software
verification; nothing here is a claim about a mill.
"""
import copy
import json
from pathlib import Path
import re
import types
import unittest
from unittest import mock

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from physicroll import output_energy as oe
from physicroll import reel_budget as rb
from physicroll import setup_check as sc
from tests.test_band_app_issue95_history import screen_strings
from tests.test_setup_check import fixture

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
PRESETS = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
DEMOS = ('setup_check', 'along_coil', 'setup_check_forces', 'recipe', 'machine_today')
KEYS = ('output_energy', 'off_gauge_length')
SOURCE_ID = re.compile(r'\b(PG|PK|TM|BF|BG|GP|OD)-[A-Z]*\d*')
LIMIT_WORDS = re.compile(r'\b(outside a limit|within the limit|close to|rejected|safe)\b')
_CACHE = {}


def committed(name):
    if name not in _CACHE:
        _CACHE[name] = json.loads((ART / f'{name.replace("_", "-")}-demo.result.json')
                                  .read_text(encoding='utf-8'))
    return copy.deepcopy(_CACHE[name])


def blocks(name='setup_check', handling=None, edit=None):
    """Both blocks formed again from a committed result (``edit(case, result, checked)`` may
    change it first); the tolerance is the one the reels' gauge error stored."""
    r = committed(name)
    case = bd.validate_case(json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json')
                                       .read_text(encoding='utf-8')))
    by = {s['label']: s for s in case['schedule']}
    checked = [{'label': p['label'], 'row_index': p['row_index'], 'pass_name': p['pass_name'],
                'is_case_pass': p['is_case_pass'], 'src': by[p['label']]}
               for p in r['setup_check']['passes']]
    if handling is not None:
        case['setup_check']['handling'] = {'time_s': handling, 'provenance': 'test'}
    ctx = types.SimpleNamespace(case=case, result=r, checked=checked, doubled='no',
                                last_label=checked[-1]['label'])
    s = r['setup_check']
    ac = s['along_coil']
    tol = None
    if ac.get('passes'):
        tol = list(ac['passes'].values())[-1]['reels']['gauge_error']['tolerance']
    if edit:
        edit(ctx, s)
    with mock.patch.object(rb, '_tolerance', return_value=tol):
        out = (oe.section(ctx, case['setup_check'], s['passes'], ac),
               oe.off_gauge_section(ctx, ac))
    return json.loads(json.dumps(out))


class Arithmetic(unittest.TestCase):
    def test_by_hand(self):
        # 2700 kg over 1 m x 0.1 mm at 2700 kg/m3: 10 000 m; at 10 m/s 1000 s, 2.7 kg/s
        self.assertAlmostEqual(oe.strip_length_m(2700.0, 1.0, 1e-4), 10000.0, places=8)
        self.assertAlmostEqual(oe.mass_flow_kg_s(1.0, 1e-4, 10.0), 2.7, places=12)
        self.assertAlmostEqual(oe.tonnes_per_hour(2700.0, 1000.0), 9.72, places=12)
        # 97.2 kW over 2.7 kg/s: 36 000 J/kg, 10 kWh per tonne; the same from kW over t/h
        self.assertAlmostEqual(oe.kwh_per_tonne(97200.0, 2.7), 10.0, places=12)
        self.assertAlmostEqual(97.2 / 9.72, 10.0, places=12)

    def test_the_worked_example(self):
        b, _ = blocks()
        r = committed('setup_check')
        s = {x['label']: x for x in json.loads(
            (ROOT / 'scenarios' / 'band_diagnosis_setup_check.json').read_text())['schedule']}
        m = 2700.0 * 1.2 * 3.141592653589793 * (0.5 ** 2 - 0.15 ** 2)
        self.assertAlmostEqual(b['coil']['mass_kg'], m, places=6)
        total = energy = 0.0
        for p, sp in zip(b['passes'], r['setup_check']['passes']):
            lim = sc._by_label(r['mill_limits']['passes'], sp)
            h, u = s[p['label']]['exit_thickness_m'], p['exit_speed_m_s']
            self.assertEqual(u, lim['exit_speed_m_s'])
            L = m / (2700.0 * 1.2 * h)
            self.assertAlmostEqual(p['strip_length_out_m'], L, places=6)
            self.assertAlmostEqual(p['rolling_time_s'], L / u, places=6)
            self.assertAlmostEqual(p['output_t_per_h'], 2.7 * 1.2 * h * u * 3600, places=9)
            e = p['energy']
            mill = lim['motor_power_w'] / (2700.0 * 1.2 * h * u) / 3600.0
            reel = s[p['label']]['exit_tension_pa'] / 2700.0 / 3600.0
            self.assertAlmostEqual(e['mill_drive_kwh_per_t'][1], mill, places=9)
            self.assertAlmostEqual(e['rewind_reel_kwh_per_t'], reel, places=9)
            self.assertAlmostEqual(e['together_kwh_per_t'][1], mill + reel, places=9)
            self.assertAlmostEqual(e['unwind_reel_braking_kwh_per_t'],
                                   s[p['label']]['entry_tension_pa'] / 2700.0 / 3600.0, places=9)
            total += L / u
            energy += mill + reel
        rt = b['route']
        self.assertAlmostEqual(rt['rolling_time_s'], total, places=6)
        self.assertAlmostEqual(rt['output_t_per_h'], m / 1000.0 / (total / 3600.0), places=9)
        self.assertAlmostEqual(rt['energy']['together_kwh_per_t'][1], energy, places=9)
        # a small part of the published plant total, as the section says
        self.assertLess(rt['energy']['together_kwh_per_t'][1],
                        0.2 * b['published_plant_total_kwh_per_t'][0])

    def test_foil_gauge_reads_high_on_the_foil_passes(self):
        b, _ = blocks()
        self.assertEqual([p['short'] for p in b['passes'] if p['energy']['upper_estimate']],
                         ['F2'])          # F1's slip is within what a producer plans
        self.assertIn('reads high on F2 (foil gauge).', b['notes'][0])
        self.assertIn('not the plant\'s energy', b['drives_only'])

    def test_a_friction_range_gives_a_range(self):
        b, _ = blocks('setup_check_forces')
        for p, sp in zip(b['passes'], committed('setup_check_forces')['setup_check']['passes']):
            lo, hi = p['energy']['mill_drive_kwh_per_t']
            row = next(r for r in sp['rows'] if r['class_id'] == 'mill_power')
            self.assertEqual(lo < hi, bool(row.get('friction_range')), p['label'])
        self.assertTrue(any('friction your logged force allows' in n for n in b['notes']))

    def test_the_timeline_is_used_where_it_ran(self):
        b, _ = blocks('along_coil')
        self.assertEqual([p['time_from'] for p in b['passes']],
                         ['LENGTH_OVER_SPEED'] * 4 + ['ALONG_THE_COIL_TIMELINE'])
        tl = list(committed('along_coil')['setup_check']['along_coil']['passes']
                  .values())[0]['timeline']
        f2 = b['passes'][-1]
        self.assertEqual(f2['rolling_time_s'], tl['total_time_s'])
        self.assertEqual(f2['strip_length_out_m'], tl['coil']['wound_exit_length_m'])
        self.assertGreater(f2['rolling_time_s'], f2['strip_length_out_m'] / f2['exit_speed_m_s'])
        self.assertTrue(any(n.startswith('Rolling time on F2: from "Along the coil"')
                            for n in b['notes']))
        # the energy per tonne is that of the pass's speed either way
        self.assertEqual(f2['energy'], blocks()[0]['passes'][-1]['energy'])


class NothingInvented(unittest.TestCase):
    def test_handling_only_when_given(self):
        b, _ = blocks()
        self.assertIsNone(b['handling_time_s'])
        self.assertIsNone(b['route']['output_with_handling_t_per_h'])
        self.assertNotIn('handling', json.dumps(oe.energy_table(b)))
        self.assertFalse(any('andling' in n for n in b['notes']))
        w, _ = blocks(handling=900.0)
        for p, q in zip(w['passes'], b['passes']):
            self.assertAlmostEqual(p['output_with_handling_t_per_h'],
                                   p['mass_rolled_kg'] / 1000 / ((p['rolling_time_s'] + 900)
                                                                 / 3600), places=12)
            self.assertLess(p['output_with_handling_t_per_h'], p['output_t_per_h'])
            self.assertEqual(p['output_t_per_h'], q['output_t_per_h'])
            self.assertEqual(p['energy'], q['energy'])
        rt = w['route']
        self.assertAlmostEqual(rt['output_with_handling_t_per_h'],
                               rt['mass_rolled_kg'] / 1000
                               / ((rt['rolling_time_s'] + 5 * 900) / 3600), places=12)
        self.assertIn('Output with handling (t/h)', oe.energy_table(w)['head'])

    def test_a_handling_time_of_zero(self):
        w, _ = blocks(handling=0.0)
        self.assertEqual(w['route']['output_with_handling_t_per_h'], w['route']['output_t_per_h'])

    def test_no_coil(self):
        def edit(ctx, s):
            ctx.case['width_model']['coil'] = None
        with_coil, _ = blocks()
        b, _ = blocks(edit=edit, handling=900.0)
        self.assertIsNone(b['coil']['mass_kg'])
        for p, q in zip(b['passes'], with_coil['passes']):
            self.assertIsNone(p['strip_length_out_m'])
            self.assertIsNone(p['rolling_time_s'])
            self.assertIsNone(p['output_with_handling_t_per_h'])
            self.assertAlmostEqual(p['rolling_time_s_per_km'], 1000 / p['exit_speed_m_s'])
            self.assertAlmostEqual(p['output_t_per_h'], q['output_t_per_h'], places=9)
            self.assertEqual(p['energy'], q['energy'])
        self.assertAlmostEqual(b['route']['output_t_per_h'], with_coil['route']['output_t_per_h'],
                               places=9)
        t = oe.energy_table(b)
        self.assertIn('Rolling time (min per km)', t['head'])
        self.assertNotIn('Strip length out (m)', t['head'])
        self.assertTrue(all(len(x['cells']) == len(t['head']) for x in t['rows']))
        self.assertIn('the coil size is not entered', ' '.join(b['notes']))
        self.assertIn('Output with handling not assessed', ' '.join(b['notes']))

    def test_no_mill_data_sheet(self):
        b, _ = blocks(edit=lambda ctx, s: ctx.result.update(mill_limits=None))
        self.assertTrue(all(p['energy']['status'] == 'NOT_ASSESSED' for p in b['passes']))
        self.assertEqual(b['route']['energy']['status'], 'NOT_ASSESSED')
        self.assertIsNotNone(b['route']['output_t_per_h'])
        self.assertIn('Drive energy not assessed: the tool computes the drive power only with a '
                      'limit from the mill\'s data sheet entered.', b['notes'])
        self.assertEqual(oe.energy_table(b)['rows'][0]['cells'][-1], 'not assessed')

    def test_one_pass_without_a_power_leaves_the_route_out(self):
        def edit(ctx, s):
            sc._by_label(ctx.result['mill_limits']['passes'],
                         ctx.checked[1])['motor_power_w'] = None
        b, _ = blocks(edit=edit)
        self.assertEqual([p['energy']['status'] == 'COMPUTED' for p in b['passes']],
                         [True, False, True, True, True])
        self.assertEqual(b['route']['energy']['reason'], 'not assessed on S2')
        self.assertIsNone(b['route']['energy']['mill_drive_kwh_per_t'])

    def test_an_entered_drive_efficiency_is_said(self):
        def edit(ctx, s):
            ctx.case['mill_limits']['drive_efficiency'] = 0.9
            ctx.result['mill_limits']['drive_efficiency_used'] = 0.9
        self.assertIn('the drive efficiency you entered, 90 %',
                      ' '.join(blocks(edit=edit)[0]['notes']))
        self.assertIn('drive and bearing losses are not in', ' '.join(blocks()[0]['notes']))


class OffGauge(unittest.TestCase):
    PTS = [(0.0, 0.10), (2.0, 0.06), (4.0, 0.02), (6.0, 0.0)]

    def test_a_ramp_by_hand(self):
        # 3 % is crossed at 3.5 m/s: v^2 / 2a = 12.25 m at 0.5 m/s2, of 36 m
        out, no = oe.ramp_lengths(self.PTS, 0.03, 0.0, 6.0, 0.5)
        self.assertAlmostEqual(out, 12.25, places=9)
        self.assertEqual(no, 0.0)
        self.assertEqual(oe.ramp_lengths(self.PTS, 0.03, 6.0, 0.0, 0.5), (out, no))
        # a finer tolerance: more strip; one above every change: none
        self.assertGreater(oe.ramp_lengths(self.PTS, 0.01, 0.0, 6.0, 0.5)[0], out)
        self.assertEqual(oe.ramp_lengths(self.PTS, 0.10, 0.0, 6.0, 0.5)[0], 0.0)

    def test_thinner_strip_counts_too(self):
        pts = [(u, -d) for u, d in self.PTS]
        self.assertAlmostEqual(oe.ramp_lengths(pts, 0.03, 0.0, 6.0, 0.5)[0], 12.25, places=9)
        # through zero: outside on both sides of the band
        out, _ = oe.ramp_lengths([(0.0, 0.04), (8.0, -0.04)], 0.02, 0.0, 8.0, 0.5)
        self.assertAlmostEqual(out, 4.0 + (64.0 - 36.0), places=9)

    def test_missing_states_are_counted_apart(self):
        pts = [(0.0, None)] + self.PTS[1:]
        out, no = oe.ramp_lengths(pts, 0.03, 0.0, 6.0, 0.5)
        self.assertAlmostEqual(no, 4.0, places=9)
        self.assertAlmostEqual(out, 12.25 - 4.0, places=9)
        self.assertIsNone(oe.change_at(pts, 1.0))
        self.assertAlmostEqual(oe.change_at(pts, 3.0), 0.04, places=12)
        self.assertIsNone(oe.change_at(pts, 9.0))

    def test_the_metres_against_the_timeline(self):
        _, g = blocks('along_coil')
        p, = g['passes']
        self.assertEqual(p['status'], 'COMPUTED')
        tl = list(committed('along_coil')['setup_check']['along_coil']['passes']
                  .values())[0]['timeline']
        by = {x['phase']: x['exit_length_m'] for x in tl['phases']}
        length = {x['id']: x['exit_length_m'] for x in p['phases']}
        self.assertAlmostEqual(sum(length.values()) + by['steady'],
                               tl['coil']['wound_exit_length_m'], places=6)
        for e in p['ends']:
            for i in (0, 1):
                self.assertAlmostEqual(
                    e['outside_share'][i] * p['strip_rolled_m'], e['outside_m'][i], places=9)
            for x in e['phases']:
                self.assertLessEqual(x['outside_m'][1] + x['no_thickness_m'],
                                     length[x['id']] + 1e-9)
            self.assertLessEqual(e['outside_m'][1] + e['no_thickness_m'], sum(length.values()))
            top = max(e['by_response'].values(), key=lambda v: v['outside_m'])['outside_m']
            self.assertAlmostEqual(e['outside_m'][1], top, places=12)
            self.assertAlmostEqual(sum(x['no_thickness_m'] for x in e['phases']),
                                   e['no_thickness_m'], places=9)

    def test_the_worked_example(self):
        _, g = blocks('along_coil')
        ends = {e['end']: e for e in g['passes'][0]['ends']}
        self.assertEqual(ends['friction_held']['outside_m'], [0.0, 0.0])
        self.assertAlmostEqual(ends['placeholder_law']['outside_m'][0], 101.05, places=1)
        self.assertAlmostEqual(ends['placeholder_law']['outside_m'][1], 130.82, places=1)
        self.assertAlmostEqual(ends['placeholder_law']['no_thickness_m'], 64.82, places=1)
        self.assertIn('if the control did not correct it', g['statement'])
        self.assertIn('not fitted to a plant', ' '.join(g['notes']))
        self.assertIn('49.5 m of 20 677 m (0.24 %)', ' '.join(g['notes']))
        self.assertIn('you entered no tolerance', g['passes'][0]['tolerance_words'])
        t = oe.off_gauge_table(g['passes'][0])
        self.assertTrue(all(len(x['cells']) == len(t['head']) for x in t['rows']))
        # a phase with no computed thickness never reads as "0 m outside"
        self.assertEqual(t['rows'][-1]['cells'][1], 'no thickness')

    def test_not_assessed_says_why(self):
        def ent(s):
            return list(s['along_coil']['passes'].values())[0]

        def only_held(ctx, s):
            ent(s)['speed_states']['ends'] = ['friction_held']

        def doubled(ctx, s):
            ctx.doubled = 'yes'

        def not_last(ctx, s):
            ctx.last_label = 'another'

        def failed(ctx, s):
            ent(s)['speed_states'] = {'status': 'FAILED'}
        for edit, why in ((only_held, 'oil and friction inputs'), (doubled, 'doubled last pass'),
                          (not_last, 'finished strip'), (failed, 'not computed')):
            _, g = blocks('along_coil', edit=edit)
            p, = g['passes']
            self.assertEqual((p['status'], p['ends']), ('NOT_ASSESSED', []))
            self.assertIn(why, p['sentence'])
            self.assertEqual(g['published'], [])

    def test_only_beside_along_the_coil(self):
        _, g = blocks('setup_check')
        self.assertTrue(g['not_supplied'])


class EngineRun(unittest.TestCase):
    """One coarse set-up run with a coil run and a handling time."""

    @classmethod
    def setUpClass(cls):
        c = fixture()
        along = json.loads((ROOT / 'scenarios' / 'band_diagnosis_along_coil.json').read_text())
        c['setup_check'].update(
            along_coil=dict(along['setup_check']['along_coil'], passes='last_checked'),
            handling={'time_s': 600.0, 'provenance': 'test'})
        cls.case = bd.validate_case(c)
        cls.r = json.loads(bd.result_json(bd.diagnose(c, path='setup')))
        cls.s = cls.r['setup_check']

    def test_both_blocks_are_formed(self):
        self.assertEqual(self.s['output_energy']['status'], oe.STATUS)
        self.assertEqual(self.s['output_energy']['handling_time_s'], 600.0)
        self.assertEqual(self.s['off_gauge_length']['status'], oe.STATUS)
        self.assertEqual(len(self.s['output_energy']['passes']), len(self.s['passes']))

    def test_the_blocks_change_nothing_else(self):
        res = {k: v for k, v in self.r.items() if k != 'setup_check'}
        with_b = json.loads(json.dumps(sc.section(self.case, copy.deepcopy(res))))
        with mock.patch.object(sc, 'output_block', lambda *a: None), \
                mock.patch.object(sc, 'off_gauge_block', lambda *a: None):
            without = json.loads(json.dumps(sc.section(self.case, copy.deepcopy(res))))
        for k in KEYS:
            self.assertIsNone(without.pop(k))
            self.assertEqual(with_b.pop(k)['status'], oe.STATUS)
        self.assertEqual(with_b, without)

    def test_a_failure_stays_in_its_block(self):
        res = {k: v for k, v in self.r.items() if k != 'setup_check'}
        with mock.patch.object(oe, 'section', side_effect=ValueError('x')), \
                mock.patch.object(oe, 'off_gauge_section', side_effect=ValueError('x')):
            s = json.loads(json.dumps(sc.section(self.case, copy.deepcopy(res))))
        again = json.loads(json.dumps(sc.section(self.case, copy.deepcopy(res))))
        self.assertEqual({k: v for k, v in s.items() if k not in KEYS},
                         {k: v for k, v in again.items() if k not in KEYS})
        self.assertEqual({s[k]['status'] for k in KEYS}, {'FAILED'})
        r = dict(copy.deepcopy(self.r), setup_check=s)
        self.assertIn('could not be computed', bpl.setup_view(r)['output_energy']['reason'])
        self.assertIn('could not be computed', bpl.along_coil_view(r)['off_gauge']['reason'])
        self.assertIn(oe.TITLE, brep.render_band_report(r))


class Questions(unittest.TestCase):
    def answers(self, **values):
        p = PRESETS['example_setup_check']
        a = bpl.answers_from_case(p['case'])
        a['way_in'] = 'setup'
        a['values'].update(values)
        return a, p

    def test_one_question_in_the_set_up_group_only(self):
        (_, _, _, qs), = bpl.SETUP_ADDON_GROUPS
        # rank 9 added six after it (18 and 16 before)
        self.assertEqual(qs[-7], 'handling_time')
        self.assertEqual((len(qs), len(bpl.SETUP_QUESTIONS)), (25, 23))      # 17 and 15 before
        self.assertEqual(bpl.SETUP_ADDON_SUBHEADINGS['product_targets'][1],
                         ('Between two coils', ('handling_time',)))
        q = bpl.QUESTION_BY_ID['handling_time']
        self.assertEqual((q.wording, q.unit, q.ask_first, q.unknown),
                         ('Handling time between coils', 'min', False, 'null'))
        self.assertNotIn('handling_time', {x for g in bpl.ADDON_GROUPS for x in g[3]})

    def test_answer_to_the_case_and_back(self):
        a, p = self.answers()
        self.assertNotIn('handling', bpl.case_from_answers(a, p)['setup_check'])
        a, p = self.answers(handling_time=15)
        case = bpl.case_from_answers(a, p)
        self.assertAlmostEqual(case['setup_check']['handling']['time_s'], 900.0, places=9)
        bd.validate_case(case)
        self.assertAlmostEqual(bpl.answers_from_case(case)['values']['handling_time'], 15.0)
        self.assertIn('the handling time',
                      bpl.setup_input_model(case)['product_targets']['summary'])

    def test_the_data_sheet_round_trip(self):
        a, p = self.answers()
        sheet = bs.make('setup', p, a['values'].get('product'), [], a)
        row, = [r for r in sheet['rows'] if r['id'] == 'handling_time']
        row['value'] = '15'
        for data in (bs.to_xlsx(sheet), bs.to_json(sheet)):
            rv = bs.judge(bs.read(data), a, p, 'setup')
            self.assertIn('handling_time', {x['id'] for x in rv['accepted']})
            case = bpl.case_from_answers(bs.apply(a, rv, 'setup'), p)
            self.assertAlmostEqual(case['setup_check']['handling']['time_s'], 900.0)

    def test_case_key(self):
        c = json.loads((ROOT / 'scenarios' / 'band_diagnosis_setup_check.json').read_text())
        plain = bd.validate_case(c)
        for empty in (None, {}, {'provenance': 'x'}, {'time_s': None}):
            c['setup_check']['handling'] = empty
            self.assertEqual(bd.validate_case(c), plain)
        c['setup_check']['handling'] = {'time_s': 600, 'provenance': 'x'}
        self.assertEqual(bd.validate_case(c)['setup_check']['handling'],
                         {'time_s': 600.0, 'provenance': 'x'})
        for bad in ({'time': 1, 'provenance': 'x'}, {'time_s': -1, 'provenance': 'x'},
                    {'time_s': True, 'provenance': 'x'}, {'time_s': 600}, 3,
                    {'time_s': 2e5, 'provenance': 'x'}):
            c['setup_check']['handling'] = bad
            with self.assertRaises(ValueError, msg=str(bad)):
                bd.validate_case(c)


class PageAndReport(unittest.TestCase):
    def test_the_committed_blocks_are_formed_from_the_committed_rows(self):
        for name in DEMOS:
            s = committed(name)['setup_check']
            with self.subTest(demo=name):
                self.assertEqual([p['label'] for p in s['output_energy']['passes']],
                                 [p['label'] for p in s['passes']])
                if name != 'recipe':       # its passes are the proposed ones, not in the case
                    out, og = blocks(name)
                    self.assertEqual(s['output_energy'], out)
                    self.assertEqual(s['off_gauge_length'], og)

    def test_the_view_apart_from_everything_else(self):
        """Tallies, headline, closest lines, the whole-route table: the same with the blocks,
        without them (an older result) and with absurd figures in them."""
        for name in DEMOS:
            with self.subTest(demo=name):
                old = committed(name)
                b = {k: old['setup_check'].pop(k) for k in KEYS}
                v0, a0 = bpl.setup_view(old), bpl.along_coil_view(old)
                self.assertIsNone(v0.pop('output_energy'))
                self.assertIsNone(a0.pop('off_gauge', None))
                worst = copy.deepcopy(b)
                for p in worst['output_energy']['passes']:
                    p['energy'].update(mill_drive_kwh_per_t=[9e9, 9e9])
                for x in (b, worst):
                    r = committed(name)
                    r['setup_check'].update(copy.deepcopy(x))
                    v, a = bpl.setup_view(r), bpl.along_coil_view(r)
                    self.assertTrue(v.pop('output_energy')['available'])
                    a.pop('off_gauge', None)
                    self.assertEqual((v, a), (v0, a0))

    def test_the_words_on_the_page(self):
        r = committed('along_coil')
        v = bpl.setup_view(r)['output_energy']
        g = bpl.along_coil_view(r)['off_gauge']
        self.assertEqual([x['pass_id'] for x in v['rows']], ['S1', 'S2', 'S3', 'F1', 'F2', None])
        self.assertEqual([x['route'] for x in v['rows']], [False] * 5 + [True])
        self.assertEqual(v['drives_only'], oe.DRIVES_ONLY)
        self.assertTrue(all(h.endswith(')') for h in v['head'][1:]))        # units in the header
        self.assertTrue(all(h.endswith(')') for h in g['passes'][0]['head'][1:]))
        for t in list(screen_strings(v)) + list(screen_strings(g)):
            self.assertNotRegex(t, SOURCE_ID)
            self.assertNotRegex(t, LIMIT_WORDS)
            self.assertNotRegex(t, r'[A-Z]{3,}_[A-Z]')

    def test_no_mark_and_no_export(self):
        js = assets.APP_JS
        part = js[js.index('function outputOf(v)'):js.index('function offGaugeHtml(v)')]
        for word in ('scMark', 'chip(', 'csv', 'data-row'):
            self.assertNotIn(word, part)
        self.assertIn('!limitsFiltered() ? v.output_energy : null', js)

    def test_the_report(self):
        r = committed('along_coil')
        html = brep.render_band_report(r)
        i = html.index(f'<h3>{oe.TITLE}</h3>')
        part = html[i:html.index('</details>', i)]
        for s in oe.ENERGY_SOURCES:
            self.assertIn(s['id'] + ' (', part)
        self.assertIn('Energy at the drives only', part)
        self.assertIn('text-align:right', part)
        j = html.index(f'<h3>{oe.OG_TITLE}</h3>')
        self.assertGreater(j, html.index('<h3>Along the coil</h3>'))
        part = html[j:html.index('</details>', j)]
        for s in oe.OG_SOURCES:
            self.assertIn(s['id'] + ' (', part)
        self.assertIn('if the control did not correct it', part)
        for k in KEYS:
            r['setup_check'].pop(k)
        old = brep.render_band_report(r)
        self.assertNotIn(oe.TITLE, old)
        self.assertNotIn(oe.OG_TITLE, old)

    def test_sources_and_register(self):
        known = bprod.sources()
        want = {'PG-EAA18': 'full_text', 'PG-EAA25': 'full_text', 'PG-GB21351': 'excerpt',
                'PG-YUN20': 'excerpt', 'TM-LC20': 'vendor_or_trade_page', 'PG-AND81': 'full_text'}
        ids = {s['id'] for s in oe.ENERGY_SOURCES + oe.OG_SOURCES}
        self.assertEqual({i: known[i].read_status for i in ids}, want)
        text = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        for i in ('L-SET-17', 'L-SET-18', 'L-SET-19'):
            self.assertIn(f'| {i} | ', text)

    def test_listed_in_the_verify_script(self):
        t = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text()
        i = t.index('tests.test_band_app_issue95_output')
        self.assertLess(i, t.index('&\n', i))


if __name__ == '__main__':
    unittest.main()
