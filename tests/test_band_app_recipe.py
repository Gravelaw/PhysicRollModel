"""The guided app's recipe (SPEC27 package 7): "Propose passes for me" on the set-up path (the
choice above the route, the stock, product and transfer gauges, the fold "How the tool chooses"),
the fold "Your recipe values" in "Your mill", the card "The proposed passes" and the fold "The
recipe, state by state" of "Along the coil"; the cause-finding path left as it was.

Software verification of the interface only: the views read the committed recipe demo result;
one live quick run of a two-pass fixture (the set-up check demo cut to S3, F1 and F2 at the
coarse numerics of ``tests/test_recipe_check.py``, two foil passes proposed from 50 µm to 18 µm
with the plant's 30 µm transfer gauge) goes from the app's answers through the engine to the
card. Nothing here says whether a proposed route is good on a plant.
"""
import copy
import json
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from tests.test_band_app import EXAMPLES, ROOT, ServerCase
from tests.test_band_app_along_coil import KEY_PATH, strings
from tests.test_band_app_setup import (CAUSES_ASK_FIRST, CAUSES_COUNTS, CAUSES_GROUP_QUESTIONS,
                                       CAUSES_STEPS, VERDICT)
from tests.test_band_plain import engine_token_problems
from tests.test_recipe_check import PROPOSE, fixture

DEMO = ROOT / 'artifacts' / 'band_diagnosis' / 'recipe-demo.result.json'
SCENARIO = ROOT / 'scenarios' / 'band_diagnosis_recipe.json'
_CACHE = {}


def demo():
    if 'demo' not in _CACHE:
        _CACHE['demo'] = json.loads(DEMO.read_text(encoding='utf-8'))
    return copy.deepcopy(_CACHE['demo'])


def preset(pid):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def setup_answers(p, **values):
    a = bpl.answers_from_case(p['case'])
    a['values'].update(values)
    a['way_in'] = 'setup'
    return a


def plain_problems(texts):
    """Engine tokens, case keys, forbidden words, verdicts and missing values in reader text."""
    found = [('view', t) for t in texts]
    out = [str(x) for x in engine_token_problems(found)]
    for t in texts:
        if KEY_PATH.search(t):
            out.append('key path: ' + t)
        for w in bpl.FORBIDDEN:
            if w in t.lower():
                out.append(f'forbidden {w!r}: ' + t)
        if VERDICT.search(t):
            out.append('verdict: ' + t)
        for bad in ('None', 'null', 'nan', 'n/a', 'NO_MODEL', 'PROPOSED'):
            if re.search(rf'\b{re.escape(bad)}\b', t):
                out.append(f'{bad}: ' + t)
    return out


class QuestionTableTest(unittest.TestCase):
    def test_the_questions_of_the_choice_and_the_folds(self):
        ids = [q.id for q in bpl.RECIPE_QUESTIONS]
        self.assertEqual(len(ids), len(set(ids)))
        # one key each, but the two blocking choices share the list they fill
        self.assertEqual(len({q.key for q in bpl.RECIPE_QUESTIONS}), len(ids) - 1)
        self.assertFalse(set(ids) & {q.id for q in bpl.QUESTIONS})    # their own table
        for q in bpl.RECIPE_QUESTIONS:
            self.assertTrue(q.key.startswith('setup_check.recipe.'), q.id)
            self.assertIn(q.step, ('rolling', 'mill'))
            self.assertFalse(q.ask_first)
            self.assertIsNone(q.to_dict()['addon_group'])
            self.assertEqual(q.unknown in ('null', 'empty'), True)
            self.assertTrue(q.help and q.wording, q.id)
        mode = bpl.RECIPE_QUESTION_BY_ID['recipe_mode']
        self.assertEqual([(c['value'], c['label']) for c in mode.to_dict()['choices']],
                         [('mine', 'Use my passes'),
                          ('propose', 'Propose passes for me (stock gauge to product gauge)')])
        self.assertEqual([q.id for q in bpl.RECIPE_INPUT_QUESTIONS],
                         ['recipe_mode', 'recipe_stock', 'recipe_product_gauge',
                          'recipe_transfer'])
        self.assertEqual([q.wording for q in bpl.RECIPE_INPUT_QUESTIONS[1:]],
                         ['Stock gauge', 'Product gauge', 'Transfer gauges, if your mill has one'])
        for q in bpl.RECIPE_INPUT_QUESTIONS[1:] + bpl.RECIPE_CHOOSE_QUESTIONS:
            self.assertEqual(q.to_dict()['show_if'], {'question': 'recipe_mode', 'values': ['propose']})
            self.assertEqual(q.step, 'rolling')
        # every default of "How the tool chooses" is the tool's choice, never a mill value
        for q in bpl.RECIPE_CHOOSE_QUESTIONS:
            self.assertIn("the tool's choice", q.full_help, q.id)
        self.assertIn("It is not your mill's value",
                      bpl.RECIPE_QUESTION_BY_ID['recipe_max_reduction'].full_help)
        for q in bpl.RECIPE_VALUE_QUESTIONS:
            self.assertEqual(q.step, 'mill')
            self.assertIsNone(q.to_dict()['show_if'])
        self.assertEqual([g[0] for g in bpl.RECIPE_FOLDS], ['recipe_choose', 'recipe_values'])
        self.assertEqual([g[1] for g in bpl.RECIPE_FOLDS],
                         ['How the tool chooses', 'Your recipe values'])
        self.assertEqual(set(bpl.RECIPE_FOLDS[0][3]), {q.id for q in bpl.RECIPE_CHOOSE_QUESTIONS})
        self.assertEqual(set(bpl.RECIPE_FOLDS[1][3]), {q.id for q in bpl.RECIPE_VALUE_QUESTIONS})
        subs = [q for _, qs in bpl.RECIPE_FOLD_SUBHEADINGS['recipe_values'] for q in qs]
        self.assertEqual(sorted(subs), sorted(c[0] for c in bpl.RECIPE_PLANT_CELLS))
        self.assertEqual(bpl.RECIPE_ROUTE_WORDING,
                         'Your passes (optional: the tool compares them with its proposal)')
        setup = next(w for w in bpl.WAYS_IN if w[0] == 'setup')
        self.assertIn('or let the tool propose the passes', setup[2])
        self.assertEqual(len(bpl.WAYS_IN), 2)                      # no third way in
        for term in ('proposed pass', 'what binds', 'no model'):
            self.assertIn(term, bpl.GLOSSARY)
        ex = next(e for e in bpl.SETUP_EXAMPLES if e[0] == 'example_recipe')
        self.assertIn('proposing passes for battery foil, and comparing them with the plant\'s',
                      ex[2])
        self.assertTrue(plain_problems([q.wording for q in bpl.RECIPE_QUESTIONS] +
                                       [q.full_help for q in bpl.RECIPE_QUESTIONS] +
                                       [g[2] for g in bpl.RECIPE_FOLDS]) == [])

    def test_the_causes_path_is_unchanged(self):
        """A12 (b): steps and question counts (35 / 44 / 227: 31 in step 1 before issue 95;
        223 before issue 65, 224
        before SPEC30 package 10, which added the other backup roll's diameter, 225 before
        SPEC30 package 12, which added the header's feed), 29 ask-first questions, 14 groups
        and 142 group questions; the recipe's questions are not among them."""
        self.assertEqual(bpl.STEPS, CAUSES_STEPS)
        setup_only = set(bpl.SETUP_ONLY_IDS)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), CAUSES_ASK_FIRST)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), CAUSES_GROUP_QUESTIONS)
        self.assertEqual([g[0] for g in bpl.SETUP_MILL_FOLDS],          # SPEC30 package 11
                         ['coil_run', 'between_passes', 'reel_drives', 'speed_law'])
        # the recipe's answers on the cause-finding path change nothing in the case
        p = preset('example_recipe')
        a = bpl.answers_from_case(p['case'])
        a['values'].update(recipe_mode='propose', recipe_stock=300.0)
        c = bpl.case_from_answers(a, p)
        self.assertEqual(c['setup_check']['recipe'],
                         bd.validate_case(copy.deepcopy(p['case']))['setup_check']['recipe'])
        js = assets.APP_JS
        mill = js[js.index('function stepMill()'):js.index('function sideText()')]
        self.assertIn('if (isSetup()) { h += setupMillFolds(); }', mill)
        self.assertIn("if (isSetup()) { h += recipeFoldHtml('recipe_values'); }", mill)
        rolling = js[js.index('function stepRolling()'):js.index('function stepMill()')]
        self.assertEqual(rolling.count('recipeChoiceHtml()'), 1)     # the set-up branch only
        self.assertLess(rolling.index('recipeChoiceHtml()'), rolling.index('} else {'))


class AnswersTest(unittest.TestCase):
    def test_the_worked_example_round_trip(self):
        p = preset('example_recipe')
        self.assertTrue(bpl.recipe_asked(p['case']))
        a = setup_answers(p)
        v = a['values']
        self.assertEqual(v['recipe_mode'], 'propose')
        self.assertAlmostEqual(v['recipe_stock'], 260.0)
        c = bpl.case_from_answers(a, p)
        self.assertEqual(c['setup_check']['recipe'],
                         bd.validate_case(copy.deepcopy(p['case']))['setup_check']['recipe'])
        st = bpl.setup_input_model(c)
        self.assertTrue(st['recipe_propose'])
        self.assertTrue(st['recipe_values']['filled'])
        self.assertIn('Proposes the passes', st['recipe_ready_short']['quick'])
        self.assertIn(str(bpl.RECIPE_ADDED_S['quick']), st['recipe_ready_short']['quick'])

    def test_choosing_propose_and_the_product_gauge(self):
        p = preset('example_setup_check')
        a = setup_answers(p, recipe_mode='propose', recipe_stock=260.0)
        fixed, notices = bpl.reconcile_answers(a, p)
        # O13: filled in from the product (battery foil: 13 µm), origin "from the product"
        self.assertAlmostEqual(fixed['values']['recipe_product_gauge'], 13.0)
        self.assertEqual(fixed['origins']['recipe_product_gauge'], 'product')
        self.assertTrue(any(n['question'] == 'recipe_product_gauge' and
                            n['text'].startswith('Filled in from the product') for n in notices))
        c = bpl.case_from_answers(fixed, p)
        rc = c['setup_check']['recipe']
        self.assertEqual(rc['mode'], 'propose')
        self.assertAlmostEqual(rc['stock_thickness_m'], 260e-6)
        self.assertAlmostEqual(rc['final_thickness_m'], 13e-6)
        # a typed value is the person's own: kept, not filled in again
        typed = copy.deepcopy(fixed)
        typed['values']['recipe_product_gauge'] = 18.0
        typed['origins'].pop('recipe_product_gauge')
        again, _ = bpl.reconcile_answers(typed, p)
        self.assertEqual(again['values']['recipe_product_gauge'], 18.0)
        # "Use my passes": no proposal, the route checked as before
        mine = setup_answers(p, recipe_mode='mine')
        self.assertFalse(bpl.recipe_asked(bpl.case_from_answers(mine, p)))

    def test_errors_point_to_the_question(self):
        p = preset('example_setup_check')
        cases = [
            (dict(recipe_mode='propose', recipe_stock=10.0, recipe_product_gauge=18.0),
             'recipe_product_gauge'),
            (dict(recipe_mode='propose', recipe_stock=260.0, recipe_product_gauge=18.0,
                  recipe_transfer=[300.0]), 'recipe_transfer'),
            (dict(recipe_mode='propose', recipe_stock=0.0, recipe_product_gauge=18.0),
             'recipe_stock'),
        ]
        for vals, qid in cases:
            with self.subTest(vals=vals):
                with self.assertRaises(ValueError) as cm:
                    bpl.case_from_answers(setup_answers(p, **vals), p)
                err = bpl.plain_error(cm.exception, 'setup')
                self.assertEqual(err['question'], qid)
                self.assertEqual(err['step'], 'rolling')
                self.assertEqual(plain_problems([err['text']]), [])
        # a missing stock gauge without a route (a typical mill: no passes entered)
        m = preset('foil_mill')
        a = setup_answers(m, product='battery_collector_foil', recipe_mode='propose',
                          recipe_product_gauge=13.0)
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(a, m)
        err = bpl.plain_error(cm.exception, 'setup')
        self.assertEqual(err['question'], 'recipe_stock')
        self.assertIn('needs the stock gauge', err['text'])

    def test_clearing_a_choice_gives_the_search_its_default(self):
        """A cleared choice leaves the search's own default: split and reel_range are left out
        (the search refuses null for them), max_reduction stays null (read as 0.60)."""
        base = json.loads(SCENARIO.read_text(encoding='utf-8'))
        base['setup_check']['recipe'].update(max_reduction=0.5, split='largest_smallest_margin',
                                             reel_range='report_minimum',
                                             exit_temperature_limit_k=373.15,
                                             last_pass_exit_temperature_limit_k=363.15)
        p = bpl.file_preset(base)
        chosen = setup_answers(p)['values']
        defaults = {'recipe_max_reduction': None,
                    'recipe_exit_limit': None, 'recipe_last_exit_limit': None,
                    'recipe_split': 'equal_reductions_else_margin',
                    'recipe_reel_range': 'move_tension'}
        for qid, key in bpl.RECIPE_CHOOSE_KEYS:
            with self.subTest(cleared=qid):
                self.assertNotEqual(chosen[qid], defaults[qid])
                c = bpl.case_from_answers(setup_answers(p, **{qid: None}), p)
                rc = c['setup_check']['recipe']
                if key == 'max_reduction':
                    self.assertIsNone(rc[key])
                else:
                    self.assertNotIn(key, rc)
                v = bd.validate_case(copy.deepcopy(c))
                self.assertEqual(bpl.answers_from_case(v)['values'][qid], defaults[qid])
                # the other two choices are kept as entered
                for other, _ in bpl.RECIPE_CHOOSE_KEYS:
                    if other != qid:
                        self.assertEqual(bpl.answers_from_case(v)['values'][other],
                                         chosen[other])

    def test_a_doubled_product_asks_for_the_route(self):
        """A2: the doubled pass is not modelled. SPEC29 package 18 (the engine's package 12,
        O5): without a route the engine takes the gauge before doubling from the product gauge
        per sheet at its 50 % rule, so the app asks for the product gauge or the route (it asked
        for the route alone before, question 'route'), and accepts a product gauge without a
        route."""
        p = preset('foil_mill')
        a = setup_answers(p, product='household_foil', recipe_mode='propose',
                          recipe_stock=260.0)
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(a, p)
        err = bpl.plain_error(cm.exception, 'setup')
        self.assertEqual(err['question'], 'recipe_product_gauge')
        self.assertIn('rolled doubled', err['text'])
        self.assertIn('product gauge per sheet', err['text'])
        self.assertIn('or your passes, ending with the doubled pass', err['text'])
        a = setup_answers(p, product='household_foil', recipe_mode='propose',
                          recipe_stock=260.0, recipe_product_gauge=6.5)
        rc = bpl.case_from_answers(a, p)['setup_check']['recipe']
        self.assertAlmostEqual(rc['final_thickness_m'], 6.5e-6)

    def test_your_recipe_values(self):
        p = preset('example_setup_check')
        a = setup_answers(p, rv_thread_speed=15.0, rv_heel_wraps=3, rv_origin='measured')
        c = bpl.case_from_answers(a, p)
        plant = c['setup_check']['recipe']['plant']
        got = {(x['state'], x['quantity_id']): x for x in plant['cells']}
        self.assertAlmostEqual(got[('threading', 'thread_speed')]['value'], 0.25)    # 15 m/min
        self.assertEqual(got[('heel', 'heel_wraps')]['value'], 3)
        self.assertIn('measured', got[('heel', 'heel_wraps')]['provenance'])
        st = bpl.setup_input_model(c)['recipe_values']
        self.assertTrue(st['filled'])
        self.assertTrue(st['summary'].startswith(f'2 of {len(bpl.RECIPE_PLANT_CELLS)} filled in '
                                                 '(measured)'))
        empty = bpl.setup_input_model(bpl.case_from_answers(setup_answers(p), p))
        self.assertFalse(empty['recipe_values']['filled'])
        back = bpl.answers_from_case(c)['values']
        self.assertAlmostEqual(back['rv_thread_speed'], 15.0)
        self.assertEqual(back['rv_origin'], 'measured')

    def test_a_negative_bending_value(self):
        """Negative bending closes the roll gap: the four bending values take it (no lower
        bound, as the bending questions of "Your mill"), and it survives the round trip."""
        bend = ('rv_bending_threading', 'rv_bending_ramp_up', 'rv_bending_run',
                'rv_bending_slow_down')
        for qid in bend:
            q = bpl.RECIPE_QUESTION_BY_ID[qid]
            self.assertIsNone(q.lo_si, qid)
            self.assertIsNone(q.to_dict()['lo_si'], qid)
            self.assertIn('negative closes it', q.full_help)
            self.assertEqual(bpl.answer_to_si(q, -10), -10e3)
        # the other recipe values stay at zero or more
        self.assertEqual(bpl.RECIPE_QUESTION_BY_ID['rv_thread_speed'].lo_si, 0)
        p = preset('example_setup_check')
        c = bpl.case_from_answers(setup_answers(p, rv_bending_run=-10.0,
                                                rv_bending_threading=25.0), p)
        got = {(x['state'], x['quantity_id']): x['value']
               for x in c['setup_check']['recipe']['plant']['cells']}
        self.assertEqual(got[('run', 'bending_hot')], -10e3)
        bd.validate_case(copy.deepcopy(c))
        back = bpl.answers_from_case(c)['values']
        self.assertAlmostEqual(back['rv_bending_run'], -10.0)
        self.assertAlmostEqual(back['rv_bending_threading'], 25.0)


class CardViewTest(unittest.TestCase):
    def test_the_card_and_the_state_table_are_plain(self):
        r = demo()
        v, s = bpl.recipe_view(r), bpl.recipe_states_view(r)
        self.assertTrue(v['available'] and v['proposed'] and s['available'])
        self.assertEqual(v['title'], 'The proposed passes')
        self.assertEqual(v['how_to_read'], 'Each step is one pass; the label says what ended it. '
                         'Within the limits the tool knows of, not a set-up for a mill.')
        self.assertRegex(v['sentence'], r'^The tool proposes \d+ passes from ')
        self.assertTrue(v['bound_lines'][0].startswith('What binds (stops a pass going further): '))
        texts = strings(v) + strings(s)
        self.assertGreater(len(texts), 300)
        self.assertEqual(plain_problems(texts), [])
        json.dumps([v, s], allow_nan=False)
        # the proposed passes carry plain names in every view of the result
        sm = bpl.setup_summary(r) if hasattr(bpl, 'setup_summary') else None
        if sm is not None:
            self.assertEqual(plain_problems(strings(sm['setup_recipe_view'])), [])

    def test_chart_points_are_the_rows(self):
        """L17: each point of the chart is a value of a result row."""
        r = demo()
        rc = r['setup_check']['recipe']
        c = bpl.recipe_view(r)['chart']
        rows = [p for p in rc['passes'] if p.get('proposed')]
        gauges = [next(x['value'] for x in p['rows'] if x['quantity_id'] == 'gauges')
                  for p in rows]
        self.assertEqual([q['gauge_m'] for q in c['proposal']],
                         [gauges[0]['entry_thickness_m']] +
                         [g['exit_thickness_m'] for g in gauges])
        self.assertEqual([q['pass'] for q in c['proposal']], list(range(len(rows) + 1)))
        for q, p in zip(c['proposal'][1:], rows):
            red = next(x['value'] for x in p['rows'] if x['quantity_id'] == 'reduction')
            self.assertEqual(q['reduction'], red)
            self.assertTrue(q['label'])
            self.assertTrue(q['name'].endswith('(proposed)'))
        sched = {s['label']: s for s in r['inputs']['schedule']}
        entered = rc['search']['entered_route']
        self.assertEqual([q['gauge_m'] for q in c['plant'][1:]],
                         [sched[e['label']]['exit_thickness_m'] for e in entered])
        self.assertEqual(c['plant'][0]['gauge_m'], sched[entered[0]['label']]['entry_thickness_m'])
        self.assertEqual(c['proposal_name'], f'Proposed, {len(rows)} passes')

    def test_the_matrix_and_the_blocks_carry_the_same_cells(self):
        s = bpl.recipe_states_view(demo())
        cols = [c['id'] for c in s['columns']]
        self.assertEqual([b['id'] for b in s['blocks']], cols)
        matrix = set()
        for r in s['rows']:
            if 'every_state' in r:
                self.assertEqual(r['every_state']['kind'], 'no_model')
                self.assertTrue(r['every_state']['tip'])
                for c in cols:
                    matrix.add((c, r['id'], json.dumps(r['every_state'], sort_keys=True)))
                continue
            self.assertEqual(list(r['cells']), cols)
            for c, cell in r['cells'].items():
                if cell['kind'] not in ('na', 'blank'):
                    matrix.add((c, r['id'], json.dumps(cell, sort_keys=True)))
        blocks = {(b['id'], it['id'], json.dumps(it['cell'], sort_keys=True))
                  for b in s['blocks'] for it in b['items']}
        self.assertEqual(blocks, matrix)
        self.assertGreater(len(matrix), 40)
        # "no model" cells are grey with the reason in the tooltip; plant values with a mark
        kinds = {cell['kind'] for r in s['rows'] for cell in (r.get('cells') or {}).values()}
        self.assertLessEqual(kinds, {'computed', 'not_assessed', 'no_model', 'na', 'blank'})
        plant = [q for r in s['rows'] for cell in (r.get('cells') or {}).values()
                 for q in cell['plant']]
        self.assertTrue(plant)
        for q in plant:
            self.assertIn(q['kind'], ('within', 'outside', 'computed', 'no_comparison',
                                      'not_assessed'))
            self.assertRegex(q['text'], r'^(yours|your passes|your recipe value)\b')
            self.assertTrue(q['tip'])
        self.assertTrue(s['plant_entered'])
        n = sum(len(b['items']) for b in s['lists'])
        st = next(iter(demo()['setup_check']['recipe']['states'].values()))
        self.assertEqual(n, len([c for c in st['cells'] if c.get('quantity_id') != 'weakest']))

    def test_one_chip_per_value(self):
        """Two of your values with the same value and mark are one chip (tooltips joined);
        where they differ each chip says where it comes from."""
        s = bpl.recipe_states_view(demo())
        cells = [c for r in s['rows'] for c in (r.get('cells') or {}).values()]
        cells += [it['cell'] for b in s['blocks'] for it in b['items']]
        cells += [it for b in s['lists'] for it in b['items']]
        for c in cells:
            keys = [(q['text'], q['kind']) for q in c['plant']]
            self.assertEqual(len(keys), len(set(keys)), keys)
        run = next(r for r in s['rows'] if r['id'] == 'strip_speed')['cells']['run']['plant']
        self.assertEqual([q['text'] for q in run], ['yours: 600 m/min'])
        ex = next(r for r in s['rows'] if r['id'] == 'exit_tension')['cells']['run']['plant']
        self.assertIn('your passes (reel force): 907 N', [q['text'] for q in ex])
        self.assertIn('your recipe value (reel force): 1900 N', [q['text'] for q in ex])

    def test_entered_passes_are_named_by_their_gauges(self):
        """Your passes read "your pass 85 → 50 µm" in the set-up summary: no case label, no
        short code, no "route row"; the same with the labels the app writes ("pass 1")."""
        r = demo()
        app_style = json.dumps(r, ensure_ascii=False)
        for i, lab in enumerate([x['label'] for x in r['inputs']['schedule']], start=1):
            app_style = app_style.replace(json.dumps(lab, ensure_ascii=False)[1:-1], f'pass {i}')
            app_style = app_style.replace(f'route row {lab.split()[0]} ', 'route row pass ')
        for res in (r, json.loads(app_style)):
            sm = bpl.setup_summary(res)
            texts = [t for k, v in sm.items() for t in strings({k: v})]
            for t in texts:
                self.assertNotIn('->', t)
                self.assertIsNone(re.search(r'\b[SFP]\d\b', t), t)
                self.assertNotIn('route row', t)
                self.assertIsNone(re.search(r'your (pass )?your|pass pass', t), t)
            v = sm['setup_recipe_view']
            self.assertIn('one to one', v['comparison'][0])
            self.assertIn('the exit speed of your pass 260 → 135 µm (the nearest exit gauge)',
                          [row[4] for row in v['details']['binds']['rows']])
            self.assertIn('(at most 60 %)', ' '.join(row[3] for row in
                                                   v['details']['binds']['rows']))
            tips = [q['tip'] for row in sm['along_coil_view']['recipe_states']['rows']
                    for c in (row.get('cells') or {}).values() for q in c['plant']]
            self.assertTrue(tips)
            self.assertTrue(all('your pass 30 → 18 µm beside 35.1 → 18 µm (proposed)' in t
                                for t in tips))

    def test_no_proposal_no_card(self):
        r = demo()
        r['setup_check']['recipe'] = None
        self.assertFalse(bpl.recipe_view(r)['available'])
        self.assertFalse(bpl.recipe_states_view(r)['available'])

    def test_the_wait_estimate(self):
        w = bpl.wait_estimate([40.0, bpl.RECIPE_ADDED_S['quick']], 'recipe')
        self.assertEqual(w['full_s'], 40.0 + bpl.RECIPE_ADDED_S['quick'])
        self.assertIn('proposing the passes adds about', w['text'])
        w = bpl.wait_estimate([None, bpl.RECIPE_ADDED_S['quick']], 'recipe')
        self.assertIsNone(w['full_s'])
        self.assertIn('Proposing the passes adds about', w['text'])


class PageTest(unittest.TestCase):
    def test_the_page_code(self):
        js, css = assets.APP_JS, assets.APP_CSS
        for name in ('function recipeChoiceHtml()', 'function recipeCard(sum)',
                     # SPEC28 package 10 (10.6): the chart is the adapter's; that it draws both
                     # step lines with their end labels is checked in the browser
                     # (tests_browser/test_charts.py, test_recipe_steps_and_hatch_reasons)
                     'function recipeStatesFold(sum)', 'ecRecipe(v.chart, binds)',
                     "['recipe-passes', 'Proposed passes']", 'recipeCard(sum) + passCard(v)',
                     'h += recipeStatesFold(sum);', 'M.recipe_route_wording',
                     "(M.recipe_questions || []).forEach(function (q) { Q[q.id] = q; });",
                     "'Ready.' + alongReadyLine() + recipeReadyLine()"):
            self.assertIn(name, js)
        # the phone: the stacked blocks in place of the matrix (no table scrolls sideways)
        self.assertIn('@media (max-width:860px){.rcmat{display:none}.rcblocks{display:block}}', css)
        self.assertIn('.rcblocks{display:none}', css)


def _live_case():
    """The two-pass fixture as a case file, with the proposal asked through the app's answers."""
    base = fixture(dict(PROPOSE, stock_thickness_m=None, final_thickness_m=None,
                        transfer_thickness_m=[]), per_pass='all', workers=2)
    base['setup_check']['recipe']['stock_thickness_m'] = 50e-6     # validated input shape
    base['setup_check']['recipe']['final_thickness_m'] = 18e-6
    p = bpl.file_preset(base)
    a = setup_answers(p, recipe_mode='propose', recipe_stock=50.0, recipe_product_gauge=18.0,
                      recipe_transfer=[30.0])
    return bpl.case_from_answers(a, p)


class LiveRunTest(unittest.TestCase):
    def test_a_quick_proposal_from_the_answers_to_the_card(self):
        c = _live_case()
        rc = c['setup_check']['recipe']
        self.assertEqual((rc['mode'], rc['stock_thickness_m'], rc['final_thickness_m'],
                          rc['transfer_thickness_m'], rc['grid_steps']),
                         ('propose', 50e-6, 18e-6, [30e-6], 18))
        r = json.loads(bd.result_json(bd.diagnose(c, path='setup')))
        v = bpl.recipe_view(r)
        self.assertTrue(v['available'] and v['proposed'], v)
        ch = v['chart']
        self.assertEqual(len(ch['proposal']), 3)                   # the stock and two passes
        self.assertAlmostEqual(ch['proposal'][0]['gauge_m'], 50e-6)
        self.assertAlmostEqual(ch['proposal'][1]['gauge_m'], 30e-6)  # the transfer gauge
        self.assertAlmostEqual(ch['proposal'][2]['gauge_m'], 18e-6)
        self.assertTrue(v['sentence'].startswith('The tool proposes 2 passes from 50 µm to 18 µm'))
        names, codes = bpl.proposed_pass_names(r)
        self.assertEqual(len(names), 2)
        self.assertTrue(all(n.endswith('(proposed)') for n in names.values()))
        self.assertEqual(set(codes.values()), set(names.values()))
        sm = bpl.setup_summary(r)
        texts = [t for k, v in sm.items() for t in strings({k: v})]
        self.assertEqual(plain_problems(strings(sm['setup_recipe_view'])), [])
        self.assertFalse(any(re.search(r'\b[SFP]\d\b|->|route row', t) for t in texts),
                         'a pass code or case label shown')


class MetaTest(ServerCase):
    def test_the_meta_and_the_example(self):
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)
        self.assertEqual(len(meta['questions']), len(bpl.QUESTIONS))    # the table is unchanged
        self.assertEqual([q['id'] for q in meta['recipe_questions']],
                         [q.id for q in bpl.RECIPE_QUESTIONS])
        self.assertEqual([g['id'] for g in meta['recipe_folds']], ['recipe_choose',
                                                                    'recipe_values'])
        self.assertEqual(meta['recipe_route_wording'], bpl.RECIPE_ROUTE_WORDING)
        info = next(p for p in meta['presets'] if p['id'] == 'example_recipe')
        self.assertEqual(info['way_in'], 'setup')
        self.assertTrue(info['recipe_asked'])
        self.assertTrue(info['model']['setup']['recipe_propose'])
        # the waiting view: a first proposal says what proposing adds (no run of its kind yet)
        est = self.server.store.estimate({'id': 'x', 'way_in': 'setup', 'kind': None,
                                          'profile': 'quick', 'along_coil': False,
                                          'recipe': True})
        self.assertIn('Proposing the passes adds about', est['text'])
        self.assertIn(f'{bpl.RECIPE_ADDED_S["quick"]} s', est['text'])

if __name__ == '__main__':
    unittest.main()
