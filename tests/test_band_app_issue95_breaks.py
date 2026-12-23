"""Issue 95 (rank 5, packages B1 and B2): "Strip break indicators" in "Check a set-up".

``setup_check.break_indicators`` (``physicroll.break_indicators``) sets rules of thumb beside each
checked pass: the entry and exit tension, the tension at the strip edge and the highest tension in
a speed change as a share of the strip's strength, in the bands of one published rule; a pointer
to the chatter row; the reduction since the last edge trim; and the stock beside the producers'
printed requirements. Rules of thumb, not a break forecast.

Pinned here: the bands and their ends; which strength each tension is compared with (the
hardening law's before and after the pass, else the mean of the pass) and what the row says of it;
every row absent or "not assessed" without its inputs; that the block changes no row, tally,
headline, closest margin or flag (one coarse engine run, and the committed worked examples with
and without the block); the stock questions, case keys, data sheet round trip and counts; the page
view, the report and the sources. Software verification; nothing here is a claim about breaks.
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
from physicroll import break_indicators as brk
from physicroll import reject_register as rr
from physicroll import setup_check as sc
from tests.test_band_app_issue95_history import screen_strings
from tests.test_setup_check import fixture

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
PRESETS = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
DEMOS = ('setup_check', 'along_coil', 'setup_check_forces', 'recipe', 'machine_today')
SOURCE_ID = re.compile(r'\b(PG|PK|BF|BG|GP|OD)-[A-Z]*\d*')
STOCK_IDS = ('stock_flatness', 'stock_crown', 'stock_trim', 'stock_trim_thickness')
STOCK = {'flatness_i_units': 12.0, 'crown_fraction': 0.015, 'trim_per_side_m': 0.01,
         'trim_thickness_m': 4e-4, 'provenance': 'test'}
VOCE = {'law': 'voce', 'provenance': 'synthetic, not fitted', 'initial_stress_pa': 100e6,
        'saturation_stress_pa': 260e6, 'characteristic_strain': 0.6, 'stage_iv_slope_pa': 10e6,
        'prior_equivalent_strain': 0.0, 'reference_thickness_m': 0.0022,
        'use_computed_flow_stress': True}
_CACHE = {}


def committed(name):
    if name not in _CACHE:
        _CACHE[name] = json.loads((ART / f'{name.replace("_", "-")}-demo.result.json')
                                  .read_text(encoding='utf-8'))
    return copy.deepcopy(_CACHE[name])


def block(name='along_coil', stock=None, edit=None):
    """The block formed again from a committed result: its rows, its along-coil block and its
    case (``edit(case, result, checked)`` may change them first)."""
    r = committed(name)
    case = bd.validate_case(json.loads((ROOT / 'scenarios' / f'band_diagnosis_{name}.json')
                                       .read_text(encoding='utf-8')))
    by = {s['label']: s for s in case['schedule']}
    checked = [{'label': p['label'], 'row_index': p['row_index'], 'pass_name': p['pass_name'],
                'is_case_pass': p['is_case_pass'], 'src': by[p['label']]}
               for p in r['setup_check']['passes']]
    if stock is not None:
        case['setup_check']['stock'] = brk.validate_stock(stock)
    if edit:
        edit(case, r, checked)
    ctx = types.SimpleNamespace(case=case, result=r, checked=checked)
    s = r['setup_check']
    return json.loads(json.dumps(brk.section(ctx, case['setup_check'], s['passes'],
                                             s['along_coil'])))


def rows_of(b, code):
    p = next(p for p in b['passes'] if p['label'].startswith(code))
    return {r['id']: r for r in p['rows']}


def view_of(name='along_coil', b=None):
    r = committed(name)
    if b is not None:
        r['setup_check']['break_indicators'] = b
    return bpl.setup_view(r)


class Bands(unittest.TestCase):
    def test_bands_and_their_ends(self):
        for share, band in ((0.0, 'usual'), (0.1, 'usual'), (0.2, 'usual'),
                            (30e6 / 150e6, 'usual'), (0.2001, 'when_conditions_allow'),
                            (0.3, 'when_conditions_allow'), (0.3001, 'high'), (0.5, 'high'),
                            (0.5001, 'extreme'), (1.4, 'extreme')):
            self.assertEqual(brk.band_of(share), band, share)
        self.assertEqual(set(brk.BAND_RANGES), set(brk.BAND_IDS))

    def test_words_of_every_band(self):
        st = {'value_pa': 100e6, 'words': '100 MPa', 'basis': brk.STRENGTH_BASES[2]}
        for t, words in ((15e6, 'usual practice (up to 20 %).'),
                         (25e6, 'used when conditions allow (20 to 30 %).'),
                         (40e6, 'high (30 to 50 %).'),
                         (60e6, 'extreme (above 50 %); the published rule calls the break risk '
                                'high.')):
            r = brk._tension('exit_tension_share', 'exit', {'exit_tension_pa': t}, st)
            self.assertTrue(r['sentence'].endswith(words), r['sentence'])
            self.assertEqual(r['status'], 'IN_A_PUBLISHED_BAND')
            self.assertAlmostEqual(r['share'], t / 100e6, places=15)

    def test_no_word_of_a_limit(self):
        texts = [brk.STATEMENT, brk.RULE_NOTE, brk.STOCK_NOTE, brk.NOT_ENTERED_SENTENCE]
        texts += list(brk.BAND_WORDS.values()) + list(brk.ROW_NAMES.values())
        for b in (block(), block(stock=STOCK)):
            texts += [t for p in b['passes'] for r in p['rows']
                      for t in [r['sentence']] + r['details']]
            texts += [r['sentence'] for r in b['stock']['rows']]
        for t in texts:
            self.assertNotRegex(t, r'\b(outside|within the limit|rejected|safe|will break)\b', t)


class Strength(unittest.TestCase):
    def test_without_a_law_the_mean_of_the_pass_for_both(self):
        b = block('setup_check')
        for p in b['passes']:
            e, x = p['strength']['entry'], p['strength']['exit']
            self.assertEqual(e['value_pa'], x['value_pa'])
            self.assertEqual({e['basis'], x['basis']}, {'MEAN_FLOW_STRESS_OF_THE_PASS'})
            self.assertIn('the share reads low', e['words'])
            self.assertIn('the share reads high', x['words'])
        r = rows_of(b, 'F2')
        self.assertAlmostEqual(r['entry_tension_share']['share'], 38 / 180, places=12)
        self.assertAlmostEqual(r['exit_tension_share']['share'], 42 / 180, places=12)
        self.assertEqual(r['entry_tension_share']['details'][0][:22], 'Compared with 180 MPa,')

    def test_an_estimated_flow_stress_says_so(self):
        def edit(case, r, checked):
            r['setup_check']['passes'][0]['friction_source']['flow_stress_source'] = 'estimated'
        p = block('setup_check', edit=edit)['passes'][0]
        for side in ('entry', 'exit'):
            self.assertIn('an estimated figure', p['strength'][side]['words'])

    def test_no_flow_stress_or_no_tension(self):
        def edit(case, r, checked):
            checked[0]['src'] = dict(checked[0]['src'], mean_flow_stress_pa=None)
            checked[1]['src'] = dict(checked[1]['src'], entry_tension_pa=None)
        b = block('setup_check', edit=edit)
        self.assertEqual(rows_of(b, 'S1')['exit_tension_share']['reason'],
                         'the pass has no flow stress')
        r = rows_of(b, 'S2')
        self.assertEqual(r['entry_tension_share']['status'], 'NOT_ASSESSED')
        self.assertEqual(r['entry_tension_share']['reason'], 'the entry tension is not entered')
        self.assertEqual(r['exit_tension_share']['status'], 'IN_A_PUBLISHED_BAND')


class EngineRun(unittest.TestCase):
    """One coarse set-up run with a hardening law that sets the flow stress, and the stock."""

    @classmethod
    def setUpClass(cls):
        c = fixture()
        c['hardening'] = dict(VOCE)
        c['setup_check'].update(stock=dict(STOCK), disturbances={
            'stock_thickness_fraction': 0.025, 'provenance': 'test'})
        cls.case = bd.validate_case(c)
        cls.r = json.loads(bd.result_json(bd.diagnose(c, path='setup')))
        cls.s = cls.r['setup_check']
        cls.b = cls.s['break_indicators']

    def test_the_law_before_and_after_the_pass(self):
        fs = {p['label']: p for p in self.r['process']['flow_stress']['passes']}
        by = {x['label']: x for x in self.case['schedule']}
        self.assertEqual(len(self.b['passes']), 3)
        for p in self.b['passes']:
            law, src = fs[p['label']], by[p['label']]
            self.assertLess(law['entry_flow_stress_pa'], law['exit_flow_stress_pa'])
            rows = {r['id']: r for r in p['rows']}
            for side, basis in (('entry', 'FLOW_STRESS_BEFORE_THE_PASS'),
                                ('exit', 'FLOW_STRESS_AFTER_THE_PASS')):
                r = rows[f'{side}_tension_share']
                self.assertEqual(r['strength_basis'], basis)
                self.assertEqual(r['strength_pa'], law[f'{side}_flow_stress_pa'])
                self.assertAlmostEqual(r['share'], src[f'{side}_tension_pa']
                                       / law[f'{side}_flow_stress_pa'], places=12)
                self.assertIn('from the hardening law, not fitted to foil', r['details'][0])

    def test_the_block_changes_nothing_else(self):
        """The same section formed without the block: every other key equal, so no row, tally,
        headline, closest margin, flag or sentence reads it."""
        res = {k: v for k, v in self.r.items() if k != 'setup_check'}
        with_b = json.loads(json.dumps(sc.section(self.case, copy.deepcopy(res))))
        with mock.patch.object(sc, 'break_block', lambda *a: None):
            without = json.loads(json.dumps(sc.section(self.case, copy.deepcopy(res))))
        self.assertIsNone(without.pop('break_indicators'))
        self.assertEqual(with_b.pop('break_indicators')['status'], brk.STATUS)
        self.assertEqual(with_b, without)

    def test_a_failure_of_the_block_stays_in_it(self):
        res = {k: v for k, v in self.r.items() if k != 'setup_check'}
        with mock.patch.object(brk, 'section', side_effect=ValueError('x')):
            s = sc.section(self.case, copy.deepcopy(res))
        self.assertEqual(s['status_counts'],
                         sc.section(self.case, copy.deepcopy(res))['status_counts'])
        r = copy.deepcopy(self.r)
        r['setup_check'] = json.loads(json.dumps(s))
        v = bpl.setup_view(r)
        self.assertTrue(v['available'])
        self.assertFalse(v['break_indicators']['available'])
        self.assertIn('could not be computed', v['break_indicators']['reason'])
        self.assertIn('Strip break indicators', brep.render_band_report(r))

    def test_the_stock_reaches_the_result(self):
        st = {r['id']: r for r in self.b['stock']['rows']}
        self.assertEqual({k: v['status'] for k, v in st.items()}, {
            'stock_thickness': 'WITHIN_THE_PRINTED_FIGURE',
            'stock_flatness': 'WITHIN_THE_PRINTED_FIGURE',
            'stock_crown': 'MORE_THAN_THE_PRINTED_FIGURE', 'edge_trim': 'STATED_FACT'})


class Rows(unittest.TestCase):
    def test_the_committed_block_is_formed_from_the_committed_rows(self):
        for name in DEMOS:
            b = committed(name)['setup_check']['break_indicators']
            with self.subTest(demo=name):
                self.assertEqual([p['label'] for p in b['passes']],
                                 [p['label'] for p in committed(name)['setup_check']['passes']])
                if name != 'recipe':       # its passes are the proposed ones, not in the case
                    self.assertEqual(b, block(name))

    def test_the_worked_example(self):
        b = block('setup_check')
        want = {'S1': (30 / 150, 35 / 150), 'S2': (32 / 160, 37 / 160), 'S3': (34 / 168, 39 / 168),
                'F1': (35 / 175, 40 / 175), 'F2': (38 / 180, 42 / 180)}
        for code, (e, x) in want.items():
            r = rows_of(b, code)
            self.assertAlmostEqual(r['entry_tension_share']['share'], e, places=12)
            self.assertAlmostEqual(r['exit_tension_share']['share'], x, places=12)
            self.assertEqual(r['exit_tension_share']['band'], 'when_conditions_allow')
        self.assertEqual({c: rows_of(b, c)['entry_tension_share']['band'] for c in want},
                         {'S1': 'usual', 'S2': 'usual', 'S3': 'when_conditions_allow',
                          'F1': 'usual', 'F2': 'when_conditions_allow'})

    def test_the_edge(self):
        res = committed('setup_check')
        b = block('setup_check')
        for p in res['setup_check']['passes']:
            row = next(r for r in p['rows'] if r['class_id'] == 'edge_tension')
            mine = rows_of(b, p['label'])['edge_tension_share']
            if row['value'] is None:
                self.assertEqual(mine['status'], 'NOT_ASSESSED')
                self.assertIn(mine['reason'], row['sentence'])
                self.assertGreater(len(mine['reason']), 20)
                continue
            self.assertTrue(p['label'].startswith('S2'))
            dev = [e['value'] for e in row['estimates']]
            self.assertAlmostEqual(mine['share_range'][0], (37e6 + min(dev)) / 160e6, places=12)
            self.assertAlmostEqual(mine['share'], (37e6 + max(dev)) / 160e6, places=12)
            self.assertEqual(mine['band'], 'usual')

    def test_the_tighter_edge_per_level_and_the_friction_ends(self):
        st = {'value_pa': 100e6, 'words': '100 MPa', 'basis': brk.STRENGTH_BASES[2]}
        row = {'value': 12e6, 'status': 'NO_LIMIT_FOUND', 'plain_name': 'Tension at the edge',
               'sentence': '', 'estimates': [
                   {'name': 'level a, near edge', 'value': 2e6},
                   {'name': 'level a, far edge', 'value': 12e6},
                   {'name': 'level b, near edge', 'value': 5e6},
                   {'name': 'level b, far edge', 'value': -40e6}]}
        p = {'src': {'exit_tension_pa': 20e6}}
        r = brk._edge(p, row, st)
        self.assertEqual([round(x, 12) for x in r['share_range']], [0.25, 0.32])
        self.assertEqual((r['band'], r['band_range']), ('high', ['when_conditions_allow', 'high']))
        row['friction_range'] = {'ends': [{'row': {'value': 35e6}}, {'row': None}]}
        self.assertAlmostEqual(brk._edge(p, row, st)['share'], 0.55, places=12)
        self.assertEqual(brk._edge(p, None, st)['status'], 'NOT_ASSESSED')
        self.assertEqual(brk._edge(p, dict(row, status='CASE_PASS_ONLY', value=None), st)['reason'],
                         'the strip-edge tension is computed for the pass under study only')

    def test_the_speed_change(self):
        res = committed('along_coil')
        b = block('along_coil')
        last = res['setup_check']['route']['checked_labels'][-1]
        reels = res['setup_check']['along_coil']['passes'][last]['reels']['reels']
        best = 0.0
        for reel, t in (('unwind', 38e6), ('rewind', 42e6)):
            for pt in reels[reel].get('points') or []:
                if pt['phase'] not in ('ramp_up', 'deceleration'):
                    self.assertNotIn('tension_error', pt)
                    continue
                f = pt['tension_error']['without_compensation']['share_of_set_tension'] or 0.0
                best = max(best, t * (1 + max(f, 0.0)) / 180e6)
        r = rows_of(b, 'F2')['ramp_tension_share']
        self.assertAlmostEqual(r['share'], best, places=12)
        self.assertEqual(r['band'], 'high')
        self.assertEqual(set(r['estimates']), {'without_compensation', 'with_compensation'})
        self.assertIn('one foil-mill listing states, not your mill\'s figure', r['details'][2])
        # a pass the coil run did not follow, and a set-up without a coil run
        for x in (rows_of(b, 'F1'), rows_of(block('setup_check'), 'F2')):
            self.assertEqual(x['ramp_tension_share']['reason'], brk.NO_COIL_RUN)

    def test_the_speed_change_without_a_reel_drive(self):
        def edit(case, r, checked):
            for e in r['setup_check']['along_coil']['passes'].values():
                for reel in e['reels']['reels'].values():
                    reel['status'] = 'NOT_ENTERED'
        r = rows_of(block('along_coil', edit=edit), 'F2')['ramp_tension_share']
        self.assertEqual(r['status'], 'NOT_ASSESSED')
        self.assertIn('gear ratio', r['reason'])

    def test_a_falling_tension_error_never_lowers_the_share(self):
        def edit(case, r, checked):
            for e in r['setup_check']['along_coil']['passes'].values():
                for reel in e['reels']['reels'].values():
                    for pt in reel.get('points') or []:
                        for x in (pt.get('tension_error') or {}).values():
                            x['share_of_set_tension'] = -0.4
        r = rows_of(block('along_coil', edit=edit), 'F2')['ramp_tension_share']
        self.assertAlmostEqual(r['share'], 42 / 180, places=12)

    def test_chatter_points_to_its_row_without_a_number(self):
        for p in block()['passes']:
            r = next(r for r in p['rows'] if r['id'] == 'chatter')
            self.assertEqual((r['status'], r['share'], r['band']), ('SEE_THE_ROW', None, None))
            self.assertIn('Chatter marks', r['sentence'])
            self.assertNotRegex(r['sentence'], r'\d')

    def test_the_reduction_since_the_trim(self):
        self.assertNotIn('trim_reduction', rows_of(block(), 'F2'))
        b = block(stock=dict(STOCK, trim_thickness_m=85e-6))
        self.assertIn('trimmed', rows_of(b, 'S1')['trim_reduction']['text'])
        self.assertIsNone(rows_of(b, 'S1')['trim_reduction']['share'])
        self.assertEqual(rows_of(b, 'S2')['trim_reduction']['status'], 'NOT_ASSESSED')
        r = rows_of(b, 'F2')['trim_reduction']
        self.assertAlmostEqual(r['share'], 1 - 18 / 85, places=12)
        self.assertIn('no threshold is published', r['sentence'])
        self.assertIsNone(r['band'])


class StockRows(unittest.TestCase):
    def rows(self, thickness=None, **stock):
        def edit(case, r, checked):
            case['setup_check']['disturbances'] = {'stock_thickness_fraction': thickness}
        b = block('setup_check', stock=dict(stock, provenance='t') if stock else None, edit=edit)
        return b['stock'], {r['id']: r for r in b['stock']['rows']}

    def test_against_the_printed_figures(self):
        for v, words, status in ((0.02, 'strict ±2 %', 'WITHIN_THE_PRINTED_FIGURE'),
                                 (0.03, 'more than their strict ±2 %',
                                  'WITHIN_THE_PRINTED_FIGURE'),
                                 (0.04, 'more than the producers\' ±3 %',
                                  'MORE_THAN_THE_PRINTED_FIGURE')):
            r = self.rows(thickness=v)[1]['stock_thickness']
            self.assertEqual(r['status'], status)
            self.assertIn(words, r['sentence'])
        for key, rid, at, over in (('flatness_i_units', 'stock_flatness', 15.0, 15.1),
                                   ('crown_fraction', 'stock_crown', 0.01, 0.0101)):
            self.assertEqual(self.rows(**{key: at})[1][rid]['status'],
                             'WITHIN_THE_PRINTED_FIGURE')
            self.assertEqual(self.rows(**{key: over})[1][rid]['status'],
                             'MORE_THAN_THE_PRINTED_FIGURE')

    def test_nothing_entered_and_partly_entered(self):
        st, rows = self.rows()
        self.assertEqual((st['status'], rows), ('NOT_ENTERED', {}))
        st, rows = self.rows(trim_per_side_m=0.01)
        self.assertEqual({k: r['status'] for k, r in rows.items()}, {
            'stock_thickness': 'NOT_ENTERED', 'stock_flatness': 'NOT_ENTERED',
            'stock_crown': 'NOT_ENTERED', 'edge_trim': 'STATED_FACT'})
        self.assertIn('10 mm per side; no threshold is published', rows['edge_trim']['sentence'])

    def test_the_typical_thickness_variation_is_never_shown_as_entered(self):
        """The gauge budget may use a published typical size (5 % for foil stock); the stock
        lines compare only what the person entered."""
        case = json.loads((ROOT / 'scenarios' / 'band_diagnosis_setup_check.json').read_text())
        self.assertIsNone((case['setup_check'].get('disturbances') or {})
                          .get('stock_thickness_fraction'))
        self.assertEqual(block('setup_check')['stock']['status'], 'NOT_ENTERED')

    def test_case_keys(self):
        c = json.loads((ROOT / 'scenarios' / 'band_diagnosis_setup_check.json').read_text())
        plain = bd.validate_case(c)
        self.assertNotIn('stock', plain['setup_check'])
        for empty in (None, {}, {'provenance': 'x'}, {'crown_fraction': None}):
            c['setup_check']['stock'] = empty
            self.assertEqual(bd.validate_case(c), plain)
        c['setup_check']['stock'] = {'crown_fraction': 0.01, 'provenance': 'x'}
        self.assertEqual(bd.validate_case(c)['setup_check']['stock'], {
            'flatness_i_units': None, 'crown_fraction': 0.01, 'trim_per_side_m': None,
            'trim_thickness_m': None, 'provenance': 'x'})
        for bad in ({'crown': 1, 'provenance': 'x'}, {'crown_fraction': 0.6, 'provenance': 'x'},
                    {'flatness_i_units': -1, 'provenance': 'x'}, {'crown_fraction': 0.01}, 3,
                    {'trim_thickness_m': 0, 'provenance': 'x'},
                    {'trim_per_side_m': True, 'provenance': 'x'}):
            c['setup_check']['stock'] = bad
            with self.assertRaises(ValueError, msg=str(bad)):
                bd.validate_case(c)


class Questions(unittest.TestCase):
    def test_four_questions_in_the_set_up_group_only(self):
        (_, title, _, qs), = bpl.SETUP_ADDON_GROUPS
        self.assertEqual(title, 'What the product must meet')
        # issue 95 rank 7 added the handling time after them, rank 9 what follows after the mill (six)
        self.assertEqual(qs[-12:-6], ('disturbance_stock_gauge',) + STOCK_IDS
                         + ('handling_time',))
        self.assertEqual(len(qs), 25)          # 13 before issue 95 rank 5, 17 before 7, 18 before 9
        self.assertEqual(len(bpl.SETUP_QUESTIONS), 23)         # 11 before, 15 before 7, 16 before 9
        self.assertEqual([bpl.QUESTION_BY_ID[q].wording for q in STOCK_IDS],
                         ['Flatness of the stock', 'Crown or wedge of the stock',
                          'Edge trim per side', 'Thickness when the edge was last trimmed'])
        for q in STOCK_IDS:
            x = bpl.QUESTION_BY_ID[q]
            self.assertEqual((x.ask_first, x.unknown), (False, 'null'))
        (head, ids), *others = bpl.SETUP_ADDON_SUBHEADINGS['product_targets']
        self.assertEqual((head, ids), ('The stock and its edge trim', STOCK_IDS))
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = PRESETS
        g, = band_app.page_meta(store)['setup_addon_groups']
        self.assertEqual(g['subheadings'], [{'title': head, 'questions': list(STOCK_IDS)},
                                            *({'title': t, 'questions': list(x)}
                                              for t, x in others)])
        # the cause-finding path: as before
        only = {q.id for q in bpl.SETUP_QUESTIONS + bpl.SETUP_MILL_QUESTIONS}
        self.assertEqual([sum(q.step == s and q.id not in only for q in bpl.QUESTIONS)
                          for s in ('see', 'rolling', 'mill')], [73, 44, 232])
        self.assertEqual(sum(q.ask_first for q in bpl.QUESTIONS), 29)
        self.assertEqual((len(bpl.ADDON_GROUPS), sum(len(g[3]) for g in bpl.ADDON_GROUPS)),
                         (14, 147))

    def answers(self, **values):
        p = PRESETS['example_setup_check']
        a = bpl.answers_from_case(p['case'])
        a['way_in'] = 'setup'
        a['values'].update(values)
        return a, p

    def test_answers_to_the_case_and_back(self):
        a, p = self.answers()
        self.assertNotIn('stock', bpl.case_from_answers(a, p)['setup_check'])
        a, p = self.answers(stock_flatness=12, stock_crown=1.5, stock_trim=10,
                            stock_trim_thickness=0.4)
        case = bpl.case_from_answers(a, p)
        s = case['setup_check']['stock']
        for k in brk.STOCK_KEYS:
            self.assertAlmostEqual(s[k], STOCK[k], places=15)
        bd.validate_case(case)
        back = bpl.answers_from_case(case)['values']
        for q in STOCK_IDS:
            self.assertAlmostEqual(back[q], a['values'][q], places=12)
        line = bpl.setup_input_model(case)['product_targets']['summary']
        self.assertIn('the stock', line)

    def test_the_data_sheet_round_trip(self):
        a, p = self.answers()
        sheet = bs.make('setup', p, a['values'].get('product'), [], a)
        ids = [r['id'] for r in sheet['rows']]
        for q in STOCK_IDS:
            self.assertEqual(ids.count(q), 1)
        vals = {'stock_flatness': '12', 'stock_crown': '1.5', 'stock_trim': '10',
                'stock_trim_thickness': '0.4'}
        for r in sheet['rows']:
            if r['id'] in vals:
                r['value'] = vals[r['id']]
        for data in (bs.to_xlsx(sheet), bs.to_json(sheet)):
            rv = bs.judge(bs.read(data), a, p, 'setup')
            got = {x['id'] for x in rv['accepted']}
            self.assertLessEqual(set(STOCK_IDS), got)
            case = bpl.case_from_answers(bs.apply(a, rv, 'setup'), p)
            self.assertAlmostEqual(case['setup_check']['stock']['crown_fraction'], 0.015)
        causes = bs.make('causes', PRESETS['foil_mill'], None,
                         [g for g, _ in bs.group_choices('causes')], {'values': {}})
        self.assertFalse({r['id'] for r in causes['rows']} & set(STOCK_IDS))


class PageAndReport(unittest.TestCase):
    def test_the_view_apart_from_everything_else(self):
        """Tallies, headline, closest lines, the whole-route table: the same with the block,
        without it (an older result) and with every tension in the highest band."""
        for name in DEMOS:
            with self.subTest(demo=name):
                old = committed(name)
                b = old['setup_check'].pop('break_indicators')
                v0 = bpl.setup_view(old)
                self.assertIsNone(v0.pop('break_indicators'))
                worst = copy.deepcopy(b)
                for p in worst['passes']:
                    for r in p['rows']:
                        if r['band']:
                            r.update(band='extreme', share=0.9, share_range=None)
                for x in (b, worst):
                    v = view_of(name, x)
                    self.assertTrue(v.pop('break_indicators')['available'])
                    self.assertEqual(v, v0)

    def test_the_view(self):
        v = view_of(b=block(stock=STOCK))['break_indicators']
        self.assertEqual([c['id'] for c in v['checks']], list(brk.ROW_IDS))
        f2 = {r['id']: r for r in v['passes'][-1]['rows']}
        self.assertEqual((f2['entry_tension_share']['level'], f2['entry_tension_share']['text']),
                         (2, '21.1 %'))
        self.assertEqual((f2['ramp_tension_share']['level'], f2['ramp_tension_share']['text']),
                         (3, '24 to 42.1 %'))
        self.assertEqual((f2['edge_tension_share']['level'], f2['edge_tension_share']['text']),
                         (0, 'not assessed'))
        self.assertEqual(f2['chatter']['level'], 0)
        self.assertEqual([x['level'] for x in v['bands']], [1, 2, 3, 4])
        self.assertIn('not a break forecast', v['statement'])
        self.assertEqual(v['source_line'], 'From 4 published sources, named in the report: a rule '
                         'from steel cluster mills; beside it one foil plant\'s settings, 0.2 to '
                         '0.4 of the tensile strength.')
        self.assertEqual(v['stock']['missing'], ['Stock gauge variation'])
        for t in screen_strings(v):
            self.assertNotRegex(t, SOURCE_ID)

    def test_a_mark_of_its_own(self):
        js = assets.APP_JS
        part = js[js.index('function breakOf(v)'):js.index('function breakBlocks(v)')]
        self.assertNotIn('scMark', part)
        self.assertNotIn('chip(', part)
        self.assertNotRegex(assets.APP_CSS, r'\.lvl[^}]*--(out|cl|ok|red|amber|green)\b')
        self.assertIn("!limitsFiltered() ? v.break_indicators : null", js)

    def test_the_report_names_the_sources(self):
        r = committed('along_coil')
        r['setup_check']['break_indicators'] = block(stock=STOCK)
        html = brep.render_band_report(r)
        i = html.index('<h3>Strip break indicators</h3>')
        part = html[i:html.index('</details>', i)]
        for s in brk.RULE_SOURCES + brk.STOCK_SOURCES:
            self.assertIn(s['id'] + ' (', part)
        self.assertIn('Rules of thumb, not a break forecast', part)
        self.assertIn('no such rule is published for foil', part)
        old = committed('along_coil')
        old['setup_check'].pop('break_indicators')
        self.assertNotIn('Strip break indicators', brep.render_band_report(old))

    def test_sources_and_register(self):
        known = bprod.sources()
        for s in brk.RULE_SOURCES + brk.STOCK_SOURCES:
            self.assertIn(s['id'], known)
            self.assertEqual(known[s['id']].read_status, 'excerpt')
        text = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        for i in ('L-SET-14', 'L-SET-15', 'L-SET-16'):
            self.assertIn(f'| {i} | ', text)
        cls = next(c for c in rr.CLASSES if c.id == 'threading_wrinkle_break')
        self.assertIn('L-SET-14', cls.register_rows)

    def test_listed_in_the_verify_script(self):
        t = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text()
        self.assertIn('tests.test_band_app_issue95_breaks', t)


if __name__ == '__main__':
    unittest.main()
