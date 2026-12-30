"""The guided app's front screen and its set-up path (SPEC24 package 10): the ways in, the set-up
path's inputs and its new group "What the product must meet", the plain views of a set-up check
(the table pass by pass, what moves it, how far each setting can go), the announced sensitivity
step with its cost from the plan of the run, stored runs on their own way in, and the causes
path left as it was.

Software verification of the interface only: the views read the committed set-up demo result;
one quick set-up run of the typical foil mill (no mill data sheet) is made through the engine.
Nothing here says whether a set-up is good on a plant.
"""
import copy
import json
import re
import time
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_process as bproc
from tests.test_band_app import EXAMPLES, ROOT, ServerCase
from tests.test_band_plain import engine_token_problems

DEMO = ROOT / 'artifacts' / 'band_diagnosis' / 'setup-check-demo.result.json'
SCENARIO = ROOT / 'scenarios' / 'band_diagnosis_setup_check.json'
VERDICT = re.compile(r'\b(pass(es|ed)? the|fails?|failed|ok|safe|will be rejected|validated)\b',
                     re.I)
STATEMENT = 'A margin from a screening model compared with a literature limit; not a verdict on ' \
            'the product.'
# the causes path as it was before the front screen (HEAD f351c7a): steps and question counts;
# issue 65 added one question, the mill stiffness of the gap-mode choice "With a mill stiffness I
# enter" (shown only with that choice), to "Your mill" and the group "Gauge control and coil
# run-out": 223 -> 224 mill questions and 139 -> 140 group questions; SPEC30 package 10 added
# the other backup roll's diameter to "Rolls and stand" (not ask-first, no add-on group):
# 224 -> 225 mill questions, the group questions unchanged; SPEC30 package 12 added where the
# spray header is fed and its pressure drop to the add-on group "The spray nozzles": 225 -> 227
# mill questions and 140 -> 142 group questions; issue 95 added the four history questions to
# "What do you see?" ("Before it started", under More details; not ask-first, no add-on group):
# 31 -> 35
# and the ironing roll's diameter, surface and cover modulus to the add-on group "The coil":
# 227 -> 230 mill questions and 142 -> 145 group questions; rank 2 of issue 95 the kind of fault
# and the seven questions of holes and edge faults to step 1: 35 -> 43, its rank 6
# ten of the coil, thickness and scratches: 43 -> 53, its rank 8 thirteen of spots, wrinkles, the
# matt side and after annealing: 53 -> 66; its rank 4 the flatness
# target and how loose its edges are to the flatness control group: 230 -> 232 and 145 -> 147
CAUSES_STEPS = (('see', 'What do you see?'), ('rolling', 'What are you rolling?'),
                ('mill', 'Your mill'))
# issue 101: seven of line marks, bright spots and laps that stick: 66 -> 73
# the mill modulus of the whole stand beside the housing stiffness: 232 -> 233
CAUSES_COUNTS = {'see': 73, 'rolling': 44, 'mill': 233}
CAUSES_ASK_FIRST = 29
CAUSES_GROUP_QUESTIONS = 147
TEXT_KEYS = ('text', 'name', 'status_words', 'condition', 'value', 'limit', 'margin', 'tip',
             'reason', 'details', 'items', 'statement', 'scope_sentence', 'doubled_sentence',
             'rule', 'doubled_words', 'words', 'how', 'note', 'amount', 'ends_it', 'end_words',
             'setting', 'step', 'apart', 'sentence', 'sentences', 'friction_ends', 'intro',
             'already_outside', 'not_counted', 'limitations', 'notes', 'gauge_note',
             'how_to_read', 'moves_how_to_read', 'windows_how_to_read', 'meaning', 'title',
             'route_note', 'pass_name', 'value_words', 'low_words', 'high_words', 'now',
             'qualifier', 'range_from', 'not_available', 'speed_terms', 'what', 'source',
             'line', 'first', 'fold', 'friction_ends_short', 'friction_ends_lines', 'sentence_lines',
             'moves_caveat', 'windows_caveat', 'windows_ends')

_DEMO = []


def demo():
    if not _DEMO:
        _DEMO.append(json.loads(DEMO.read_text(encoding='utf-8')))
    return copy.deepcopy(_DEMO[0])


def scenario():
    return json.loads(SCENARIO.read_text(encoding='utf-8'))


def texts(obj, key=None):
    """(key, text) of every reader-facing string of a view."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += texts(v, k)
    elif isinstance(obj, list):
        for v in obj:
            out += texts(v, key)
    elif isinstance(obj, str) and key in TEXT_KEYS:
        out.append((key, obj))
    return out


def preset(pid):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def setup_answers(p, **values):
    a = bpl.answers_from_case(p['case'])
    a['values'].update(values)
    a['way_in'] = 'setup'
    return a


class WaysInTest(unittest.TestCase):
    def test_two_cards_from_one_list(self):
        self.assertEqual([w[0] for w in bpl.WAYS_IN], ['causes', 'setup'])
        self.assertEqual([w[3] for w in bpl.WAYS_IN], ['see', 'rolling'])
        self.assertEqual(bpl.WAYS_IN[0][1], 'Find causes of a fault on the strip or coil')
        self.assertEqual(bpl.WAYS_IN[1][1], 'Check a set-up')
        self.assertIn('It is not a verdict.', bpl.WAYS_IN[1][2])
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = {p['id']: p for p in bpl.presets(EXAMPLES)}
        meta = band_app.page_meta(store)
        self.assertEqual([w['id'] for w in meta['ways_in']], ['causes', 'setup'])
        self.assertEqual(meta['setup_steps'], ['rolling', 'mill'])
        # the front screen: one heading and one button per card, no other input
        js = assets.APP_JS
        body = js[js.index('function renderFront()'):js.index('function presetsOfWay()')]
        self.assertIn('What do you want to solve?', body)
        self.assertIn('M.ways_in.map', body)
        self.assertNotRegex(body, r'<input|<select|<textarea')
        self.assertIn('renderFront();\n  });\n})();', js)          # the first screen
        self.assertIn('Change what you want to solve', js)

    def test_choosing_a_card_opens_its_first_step(self):
        js = assets.APP_JS
        self.assertIn("goStep(changed || stepIds().indexOf(S.step) < 0 ? w.first_step : S.step)",
                      js)
        self.assertIn("return isSetup() ? M.setup_steps.slice() : ['see', 'rolling', 'mill'];",
                      js)

    def test_the_causes_path_is_unchanged(self):
        self.assertEqual(bpl.STEPS, CAUSES_STEPS)
        new = {q.id for q in bpl.SETUP_QUESTIONS}
        # SPEC25 package 9: the folds of "Your mill" on the set-up path are set-up only too
        setup_only = new | {q.id for q in bpl.SETUP_MILL_QUESTIONS}
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), CAUSES_ASK_FIRST)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), CAUSES_GROUP_QUESTIONS)
        self.assertNotIn('product_targets', [g[0] for g in bpl.ADDON_GROUPS])
        # the new questions never show on the causes path: each is in an add-on group (not in
        # "More details") and only the set-up path renders that group
        for qid in new:
            self.assertEqual(bpl.ADDON_BY_QUESTION[qid], 'product_targets')
            self.assertFalse(bpl.QUESTION_BY_ID[qid].ask_first)
        mill = assets.APP_JS[assets.APP_JS.index('function stepMill()'):]
        self.assertIn("h += addonArea();", mill[:mill.index('function sideText()')])
        # a causes result: the same summary as before (no set-up keys, the shortlist block)
        s = bpl.plain_summary(demo())
        self.assertNotIn('way_in', s)
        self.assertNotIn('setup_view', s)
        self.assertTrue(s['causes'] and s['shortlist_ids'])
        # the causes path's case is built as before (no set-up check added)
        p = preset('foil_mill')
        a = bpl.answers_from_case(p['case'])
        c1 = bpl.case_from_answers(a, p)
        c2 = bpl.case_from_answers(dict(a, way_in='causes'), p)
        self.assertEqual(c1, c2)
        self.assertIsNone(c1['setup_check'])


class QuestionTest(unittest.TestCase):
    def test_the_new_group(self):
        (gid, title, help_, qs), = bpl.SETUP_ADDON_GROUPS
        self.assertEqual((gid, title), ('product_targets', 'What the product must meet'))
        self.assertTrue(help_.endswith('.'))
        moved = [q for q in qs if q in {x for g in bpl.ADDON_GROUPS for x in g[3]}]
        self.assertEqual(moved, ['pinhole_standard', 'pinhole_grade'])      # same keys
        self.assertEqual(len(qs), len(set(qs)))
        self.assertEqual(len([q for q in qs if q.startswith('disturbance_')]), 6)
        for qid in qs:
            q = bpl.QUESTION_BY_ID[qid]
            self.assertEqual(q.step, 'mill', qid)
            self.assertFalse(q.ask_first, qid)
            self.assertEqual(q.unknown, 'null', qid)
            self.assertFalse(q.origin_tracked, qid)
            if q.kind == 'number':
                self.assertIn(q.unit, bpl.UNITS, qid)
            for w in bpl.FORBIDDEN:
                self.assertNotIn(w, (q.wording + ' ' + q.full_help).lower(), qid)
            self.assertIsNone(VERDICT.search(q.wording + ' ' + q.full_help), qid)
        self.assertEqual(engine_token_problems(
            [(q, bpl.QUESTION_BY_ID[q].wording) for q in qs]
            + [(q, bpl.QUESTION_BY_ID[q].full_help) for q in qs]), [])
        # the published typical sizes are named in the help of their disturbance
        self.assertIn('2 %', bpl.QUESTION_BY_ID['disturbance_hardness'].full_help)
        # with where it was read in plain words, never the source id (review bug 9)
        self.assertIn('from a vendor page', bpl.QUESTION_BY_ID['disturbance_hardness'].full_help)
        self.assertNotIn('TM-LC18', bpl.QUESTION_BY_ID['disturbance_hardness'].full_help)
        self.assertIn('5 %', bpl.QUESTION_BY_ID['disturbance_stock_gauge'].full_help)
        self.assertIn('needs your value', bpl.QUESTION_BY_ID['disturbance_friction'].full_help)

    def test_units_round_trip(self):
        for unit, shown, si in (('pct_of_gauge', 3.0, 0.03), ('percent', 2.0, 0.02),
                                ('i_units', 10.0, 10.0), ('m', 500.0, 500.0)):
            self.assertAlmostEqual(bpl.to_si(shown, unit), si, places=15)
            self.assertAlmostEqual(bpl.from_si(si, unit), shown, places=12)
        self.assertEqual(bpl.UNITS['pct_of_gauge'][0], '% of gauge')

    def test_answers_to_the_case_and_back(self):
        p = preset('foil_mill')
        a = setup_answers(p, product='household_foil', thickness_class='lot average up to 3 t',
                          flatness_limit=10.0, flatness_measured_as='in_mill',
                          disturbance_friction=3.0, pinhole_standard='GB/T 3198-2020',
                          pinhole_grade='high', weighed_piece_length=200.0)
        c = bpl.case_from_answers(a, p)
        sc = c['setup_check']
        self.assertIsNone(sc['sensitivity'])                   # never run by default
        self.assertEqual(sc['targets']['thickness_class'], 'lot average up to 3 t')
        self.assertEqual(sc['targets']['flatness_limit']['value_i_units'], 10.0)
        self.assertEqual(sc['targets']['pinhole_standard'], 'GB/T 3198-2020')
        self.assertEqual(sc['targets']['weighed_piece_length_m'], 200.0)
        self.assertEqual(sc['disturbances']['friction_fraction'], 0.03)
        back = bpl.answers_from_case(c)['values']
        for k in ('thickness_class', 'flatness_limit', 'flatness_measured_as',
                  'disturbance_friction', 'pinhole_standard', 'pinhole_grade',
                  'weighed_piece_length'):
            self.assertEqual(back[k], a['values'][k], k)
        st = bpl.setup_input_model(c)
        self.assertTrue(st['product_targets']['filled'])
        self.assertIn('a tolerance class', st['product_targets']['summary'])
        names = [x['name'] for x in st['thickness_classes']]
        self.assertIn('lot average up to 3 t', names)
        # own tolerance: plus or minus a share of the gauge, read as a local limit
        c2 = bpl.case_from_answers(setup_answers(p, product='household_foil',
                                                 thickness_tolerance=4.0), p)
        tt = c2['setup_check']['targets']['thickness_tolerance']
        self.assertEqual((tt['kind'], tt['plus_minus'], tt['judged_by']),
                         ('relative', 0.04, 'not_stated'))

    def test_plain_errors_point_to_the_question(self):
        p = preset('foil_mill')
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(setup_answers(p), p)
        self.assertEqual((cm.exception.question, str(cm.exception)),
                         ('product', bpl.PRODUCT_REQUIRED_TEXT))
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(setup_answers(p, product='household_foil',
                                                flatness_limit=10.0), p)
        self.assertEqual(cm.exception.question, 'flatness_measured_as')
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(setup_answers(p, product='household_foil',
                                                thickness_class='no such class words'), p)
        self.assertEqual(bpl.plain_error(cm.exception)['question'], 'thickness_class')
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(setup_answers(p, product='household_foil',
                                                disturbance_speed=80.0), p)
        self.assertEqual(bpl.plain_error(cm.exception)['question'], 'disturbance_speed')

    def test_worked_example_and_preset_round_trip(self):
        p = preset('example_setup_check')
        self.assertEqual((p['kind'], p['way_in']), ('example', 'setup'))
        setup_ids = {e[0] for e in bpl.SETUP_EXAMPLES}     # SPEC30 package 13: five now
        self.assertTrue(all(x.get('way_in') == 'causes' for x in bpl.presets(EXAMPLES)
                            if x['kind'] == 'example' and x['id'] not in setup_ids))
        a = bpl.answers_from_case(p['case'])
        c = bpl.case_from_answers(a, p)                       # as test_round_trip_case_...
        ref = bd.validate_case(copy.deepcopy(p['case']))      # (both as the engine reads them)
        # the example asks for the sensitivity run: never run unannounced on either path
        self.assertIsNone(c['setup_check']['sensitivity'])
        c['setup_check']['sensitivity'] = p['case']['setup_check']['sensitivity']
        for k in c:
            if k not in ('notes', 'provenance', 'name', 'synthetic'):
                self.assertEqual(bd.validate_case(copy.deepcopy(c))[k], ref[k], k)
        self.assertEqual(bpl.answers_from_case(c)['values'], a['values'])
        self.assertTrue(bpl.sensitivity_asked(p['case']))
        # on the set-up path the same answers give the same case, the sensitivity run left out
        cs = bpl.case_from_answers(dict(a, way_in='setup'), p)
        self.assertIsNone(cs['setup_check']['sensitivity'])
        cs['setup_check']['sensitivity'] = p['case']['setup_check']['sensitivity']
        for k in cs:
            if k not in ('notes', 'provenance', 'name', 'synthetic'):
                self.assertEqual(bd.validate_case(copy.deepcopy(cs))[k], ref[k], k)
        self.assertEqual(bpl.with_sensitivity(cs)['setup_check']['sensitivity'],
                         {'passes': 'last_checked', 'settings': None, 'workers': None})

    def test_quick_profile(self):
        c = bpl.with_sensitivity(bpl.as_v2(scenario()), passes='all')
        q, changed = bpl.apply_profile(c, 'quick')
        self.assertEqual(q['setup_check']['sensitivity']['passes'], 'last_checked')
        self.assertIn(bpl.PROFILES['quick']['left_out'][7], changed)
        self.assertIn('last checked pass only', bpl.PROFILES['quick']['left_out'][7])
        q2, changed2 = bpl.apply_profile(bpl.with_sensitivity(c), 'quick')
        self.assertNotIn(bpl.PROFILES['quick']['left_out'][7], changed2)
        self.assertEqual(q2['width_model']['roll_stack']['numerics'], bpl.QUICK_STACK_NUMERICS)
        d, _ = bpl.apply_profile(c, 'detailed')
        self.assertEqual(d['setup_check']['sensitivity']['passes'], 'all')


class ReviewFixesTest(unittest.TestCase):
    """SPEC24 package 10 review."""

    def test_an_opened_case_file_asking_for_the_sensitivity_run(self):
        """On either path the run leaves the sensitivity run out, and the page says so once."""
        f = bpl.file_preset(scenario())
        self.assertTrue(bpl.sensitivity_asked(f['case']))
        a = bpl.answers_from_case(f['case'])
        for way in ('causes', 'setup'):
            c = bpl.case_from_answers(dict(a, way_in=way), f)
            self.assertIsNone(c['setup_check']['sensitivity'], way)
            self.assertFalse(bpl.sensitivity_asked(c), way)
        self.assertTrue(band_app._preset_info(f)['sensitivity_asked'])
        self.assertFalse(band_app._preset_info(preset('foil_mill'))['sensitivity_asked'])
        js = assets.APP_JS
        self.assertIn('if (p.sensitivity_asked) {', js)
        self.assertIn('it is offered on the set-up path ("Check a set-up"), on the result.', js)
        self.assertIn('it is not run with the table; the result offers it as its own step.', js)

    def test_glossary_source_has_no_duplicate_key(self):
        import ast
        import inspect
        tree = ast.parse(inspect.getsource(bpl))
        node = next(n for n in tree.body if isinstance(n, ast.Assign)
                    and any(getattr(t, 'id', None) == 'GLOSSARY' for t in n.targets))
        keys = [k.value for k in node.value.keys]
        self.assertEqual(sorted(k for k in set(keys) if keys.count(k) > 1), [])
        self.assertEqual(bpl.GLOSSARY['forward slip'], 'How much faster the strip leaves the '
                                                       'roll gap than the roll surface turns.')
        self.assertTrue(bpl.GLOSSARY['I-unit'].startswith('A flatness unit: 1 I-unit'))

    def test_product_targets_sit_in_the_first_step_of_the_set_up_path(self):
        js = assets.APP_JS
        roll = js[js.index('function stepRolling()'):js.index('function stepMill()')]
        self.assertIn('setupGroupArea()', roll)
        mill = js[js.index('function stepMill()'):js.index('function sideText()')]
        self.assertNotIn('setupGroupArea()', mill)
        self.assertIn("function stepOf(id) { return isSetup() && "
                      "M.setup_addon_groups[0].questions.indexOf(id) >= 0 ? 'rolling' : "
                      "Q[id].step; }", js)
        self.assertNotRegex(js, r'goStep\(Q\[[a-z.]+\]\.step')
        css = assets.APP_CSS
        self.assertIn('.front-q:focus', css)
        self.assertTrue(css.rstrip().endswith('}'))
        self.assertIn('@media (max-width:860px){.progress .short{display:inline}}', css)
        self.assertGreater(css.index('@media (max-width:860px){.progress .short{display:inline}}'),
                           css.rindex('.progress .short{display:none}'))


def checked_product(case):
    """The product the engine's set-up check uses for a built case (``setup_check.section``:
    ``setup_check.product`` first, then ``material.product``)."""
    sc_ = bd.validate_case(case)['setup_check']
    return sc_['product'] or case['material']['product']


def override_file():
    """A case file whose set-up check names another product than its material's."""
    raw = scenario()
    raw['material']['product'] = 'household_foil'
    raw['setup_check']['product'] = 'battery_collector_foil'
    return bpl.file_preset(raw)


class SetupProductTest(unittest.TestCase):
    """Review: on the set-up path the product the check uses is the one the selector shows."""

    def _built(self, f, product=None):
        a = setup_answers(f)
        if product is not None:
            a['values']['product'] = product
            a['origins']['product'] = 'estimated'          # as the page marks a changed answer
        return a, bpl.case_from_answers(a, f)

    def _classes_follow(self, case, pid):
        m = bpl.setup_input_model(case)
        self.assertEqual(m['product'], pid)
        from physicroll import setup_targets as stg
        self.assertEqual([c['name'] for c in m['thickness_classes']],
                         [c['name'] for c in stg.thickness_classes(pid)])

    def test_an_untouched_file_with_its_own_set_up_product(self):
        f = override_file()
        a, case = self._built(f)
        self.assertEqual(a['values']['product'], 'household_foil')
        self.assertEqual(checked_product(case), 'household_foil')
        self.assertIsNone(case['setup_check']['product'])
        self._classes_follow(case, 'household_foil')

    def test_the_same_file_with_the_selector_changed(self):
        f = override_file()
        for pid in ('converter_foil', 'battery_collector_foil'):
            a, case = self._built(f, pid)
            self.assertEqual(checked_product(case), pid)
            self.assertEqual(case['material']['product'], pid)
            self._classes_follow(case, pid)
        a, case = self._built(f, 'converter_foil')
        self.assertNotEqual([c['name'] for c in bpl.setup_input_model(case)['thickness_classes']],
                            [c['name'] for c in bpl.setup_input_model(
                                self._built(f)[1])['thickness_classes']])

    def test_a_file_without_one_and_the_worked_examples(self):
        f = bpl.file_preset(scenario())
        self.assertIsNone(f['case']['setup_check']['product'])
        a, case = self._built(f)
        self.assertEqual(checked_product(case), a['values']['product'])
        self.assertEqual(bpl.reconcile_answers(a, f)[1], [])
        done = 0
        for p in bpl.presets(EXAMPLES):
            if p['kind'] != 'example':
                continue
            a = setup_answers(p)
            if a['values'].get('product') is None:
                with self.assertRaises(bpl.AnswerError):
                    bpl.case_from_answers(a, p)
                continue
            case = bpl.case_from_answers(a, p)
            self.assertEqual(checked_product(case), a['values']['product'], p['id'])
            self._classes_follow(case, a['values']['product'])
            done += 1
        self.assertGreater(done, 0)

    def test_the_page_says_it_once_where_the_product_is_chosen(self):
        f = override_file()
        a = setup_answers(f)
        a['values']['product'] = 'converter_foil'
        a['origins']['product'] = 'estimated'
        _, notices = bpl.reconcile_answers(a, f)
        (n,) = [x for x in notices if 'set-up' in x['text']]
        self.assertEqual((n['question'], n['kind']), ('product', 'check'))
        for name in ('Li-ion cathode current-collector foil', 'Household foil, standard',
                     'Converter / flexible-packaging foil'):
            self.assertIn(name, n['text'])
        low = n['text'].lower()
        for w in bpl.FORBIDDEN:
            self.assertNotIn(w, low)
        self.assertNotRegex(n['text'], r'\b[a-z_]+\.[a-z_]+\b')
        self.assertNotRegex(n['text'], r'\b[a-z]+_[a-z_]+\b')
        self.assertEqual(engine_token_problems([('text', n['text'])]), [])
        self.assertEqual(bpl.reconcile_answers(dict(a, way_in='causes'), f)[1], [])
        a['values']['product'] = None                       # nothing chosen: still said, once
        (n,) = bpl.setup_product_notice(a, f)
        self.assertIn('Choose the product', n['text'])         # the page holds the run then
        st = band_app.RunStore.check(setup_answers(f), f)          # what the page receives
        self.assertEqual(sum(1 for x in st['reconciled'] if x['question'] == 'product'), 1)
        self.assertEqual(checked_product(st['case']), st['model']['setup']['product'])
        js = assets.APP_JS
        block = js[js.index('function productBlock()'):js.index('function stepRolling()')]
        self.assertEqual(block.count('data-notice="product"'), 1)
        self.assertIn("noticeHtml('product')", block)

    def test_the_command_line_keeps_the_file_feature(self):
        raw = scenario()
        raw['material']['product'] = 'household_foil'
        raw['setup_check']['product'] = 'battery_collector_foil'
        self.assertEqual(checked_product(bd.validate_case(raw)), 'battery_collector_foil')
        a = setup_answers(override_file())
        c = bpl.case_from_answers(dict(a, way_in='causes'), override_file())
        self.assertEqual(c['setup_check']['product'], 'battery_collector_foil')


class SetupViewTest(unittest.TestCase):
    def test_numbers_words_and_order_of_the_table(self):
        r = demo()
        v = bpl.setup_view(r)
        self.assertTrue(v['available'])
        self.assertEqual(v['statement'], bpl.SETUP_SCREEN_STATEMENT)      # issue 88
        sc = r['setup_check']
        last = sc['route']['checked_labels'][-1]
        self.assertEqual(v['default_pass'], last)
        self.assertEqual([p['label'] for p in v['passes']], sc['route']['checked_labels'])
        # the headline: the last checked pass, among entered or published limits only
        h = v['headline']['text']
        for t in ('Rewind reel tension against its range', '0.907 kN', 'at least 1.88 kN (entered)',
                  'outside the limit, by 0.968 kN'):
            self.assertIn(t, h)
        # of a thickness: with the budget's condition beside its status
        h = bpl.setup_view(json.loads((DEMO.parent / 'recipe-demo.result.json').read_text(
            encoding='utf-8')))['headline']['text']
        for t in ('4.37', '6.94', 'at most 5 %', 'at a held screw position, no gauge control '
                                                 'credited'):
            self.assertIn(t, h)
        rows = {x['class_id']: x for x in sc['passes'][-1]['rows']}
        self.assertIn(rows[sc['passes'][-1]['weakest']['class_id']]['limit_origin'],
                      ('entered', 'published'))
        self.assertIn('rewind reel tension', v['headline']['route_note'])
        # every row of a pass is shown once: a margin row in a group, or one collapsed line
        for p, src in zip(v['passes'], sc['passes']):
            shown = sum(len(g['rows']) for g in p['groups'])
            folded = sum(c['count'] for c in p['cannot_say'])
            self.assertEqual(shown + folded, len(src['rows']), p['label'])
            for g in p['groups']:
                for row in g['rows']:
                    self.assertIn(row['status'], ('WITHIN_LIMIT', 'OUTSIDE_LIMIT',
                                                  'WITHIN_FOR_EVERY_ESTIMATE',
                                                  'OUTSIDE_FOR_EVERY_ESTIMATE',
                                                  'DEPENDS_ON_THE_ESTIMATE',
                                                  # issue 88: shown beside its limit
                                                  'NO_COMPARISON_OTHER_ALLOY',
                                                  'FORWARD_SLIP_NOT_USED'))
                    if row['class_id'] in ('thickness', 'off_gauge_speed_change'):
                        self.assertIn('held screw position', row['condition'])
        self.assertEqual(v['passes'][-1]['cannot_say'][0]['text'],
                         '2 checks have no published limit')
        self.assertTrue(any(c['text'].startswith('6 checks have no model')
                            for c in v['route_cannot_say']))
        # the report's words (one vocabulary for the app and the report)
        from physicroll import band_report as br
        words = {row['status_words'] for p in v['passes'] for g in p['groups']
                 for row in g['rows'] if row['kind'] != bpl.SETUP_STATE_KIND}
        # ... but for the two rows that state what the model gives, in the page's own words
        self.assertEqual({(row['id'], row['status_words']) for p in v['passes']
                          for g in p['groups'] for row in g['rows']
                          if row['kind'] == bpl.SETUP_STATE_KIND},
                         {('roll_kiss', 'touching'), ('roll_kiss', 'clear'),
                          ('chatter_marks', "above the model's onset speed")})
        report = {br.sc_status_words(x)[1] for p in sc['passes'] for x in p['rows']} | {
            br.sc_status_words(x)[1] for x in sc['route_rows']}
        # with no name left that the summary says another way (SPEC29 A8)
        self.assertEqual({w for w in words if w not in report}, set())

    def test_bars_agree_with_their_labels(self):
        """L17: the bar's side is the status's side, for every row of every pass."""
        v = bpl.setup_view(demo())
        n = 0
        for p in v['passes']:
            for g in p['groups']:
                for row in g['rows']:
                    b = row['bar']
                    if b is None:
                        self.assertTrue(row['class_id'] == 'roll_kiss' or '%' not in
                                        row['margin'], row['name'])
                        continue
                    n += 1
                    self.assertLessEqual(b['lo'], b['hi'])
                    self.assertTrue(-1 <= b['lo'] and b['hi'] <= 1)
                    if row['kind'] == 'outside':
                        self.assertLessEqual(b['hi'], 0, row['name'])
                    elif row['kind'] in ('within', 'close'):
                        self.assertGreaterEqual(b['lo'], 0, row['name'])
                    elif row['kind'] == 'depends':
                        self.assertTrue(b['lo'] < 0 < b['hi'] or b['lo'] == 0, row['name'])
                    if b['beyond_lo'] or b['beyond_hi']:
                        self.assertIn(-1.0 if b['beyond_lo'] else 1.0, (b['lo'], b['hi']))
        self.assertGreater(n, 30)
        thick = next(r for g in v['passes'][-1]['groups'] for r in g['rows']
                     if r['class_id'] == 'thickness')
        self.assertEqual(thick['bar'], {'lo': -0.07261424698230351, 'hi': 0.3646057847424337,
                                        'beyond_lo': False, 'beyond_hi': False})

    def test_reader_text_is_plain(self):
        r = demo()
        sv = bpl.setup_summary(dict(r, path='setup'))
        found = texts(sv['setup_view']) + texts(sv['setup_sensitivity_view'])
        self.assertGreater(len(found), 400)
        self.assertEqual(engine_token_problems(found), [])
        for k, t in found:
            low = t.lower()
            for w in bpl.FORBIDDEN:
                self.assertNotIn(w, low, (k, t))
            self.assertIsNone(VERDICT.search(t), (k, t))
            self.assertNotIn('pointwise level', low, (k, t))      # A7, A11 (c)
            self.assertNotIn('kernel level', low, (k, t))
            for bad in ('n/a', 'None', 'null', 'nan'):
                self.assertNotRegex(t, rf'\b{bad}\b', (k, t))
        joined = ' '.join(t for _, t in found)
        self.assertIn('if tension evens out the gauge across the width strongly', joined)
        self.assertIn('if tension evens out the gauge across the width weakly', joined)
        # every flag of the result and of the set-up check has its plain sentence
        flags = set(r['flags']) | set(r['setup_check']['flags']) | set(
            r['setup_check']['sensitivity']['flags'])
        self.assertEqual(sorted(f for f in flags | set(bpl.SETUP_FLAGS) if f not in bpl.FLAGS),
                         [])
        for term in ('margin', 'tolerance class', 'judged by weight', 'I-unit', 'doubled pass',
                     'screening model'):
            self.assertIn(term, bpl.GLOSSARY)

    def test_the_statement_is_on_the_first_screen(self):
        js = assets.APP_JS
        top = js[js.index('function setupTop('):js.index('function offerCard(')]
        self.assertIn("'<p class=\"stmt\">' + esc(v.statement)", top)
        before = top[:top.index('v.statement')]
        self.assertNotIn('<details', before)
        self.assertEqual(bpl.setup_summary(dict(demo(), path='setup'))['status_words'],
                         STATEMENT)


class ShareOfTheLimitTest(unittest.TestCase):
    """UX review package 6, item 11: the report gives the share of the limit only up to 100 %;
    the page says "(over 100 % of the limit)" past that, so no pass line looks as if its share
    were left out by mistake. The share is the result's own margin_fraction."""

    def test_every_outside_line_carries_its_share(self):
        r = demo()
        v = bpl.setup_view(r)
        rows = {p['label']: p for p in r['setup_check']['passes']}
        for p in v['passes']:
            c = p['closest']
            if not c or not c['margin'].startswith('outside by '):
                continue
            with self.subTest(p['label']):
                self.assertIn('% of the limit', c['margin'])
                self.assertIn(c['margin'][len('outside by '):], c['text'])
        s1 = next(p for p in v['passes'] if p['label'].startswith('S1'))
        self.assertEqual(s1['closest']['margin'], 'outside by 3.19 kN (over 100 % of the limit)')
        self.assertTrue(s1['closest']['text'].endswith(
            'outside the limit, by 3.19 kN (over 100 % of the limit).'), s1['closest']['text'])
        w = next(x for x in rows[next(k for k in rows if k.startswith('S1'))]['rows']
                 if x.get('plain_name') == s1['closest']['name'])
        self.assertLess(w['margin_fraction'], -1)                     # the result's own share
        s2 = next(p for p in v['passes'] if p['label'].startswith('S2'))
        self.assertEqual(s2['closest']['margin'], 'outside by 1.29 kN (51.9 % of the limit)')

    def test_the_rule(self):
        row = {'margin': -3.0, 'margin_fraction': -1.5, 'value_unit': 'N'}
        self.assertTrue(bpl._sc_margin_plain(row).endswith(' (over 100 % of the limit)'))
        row['margin_fraction'] = -0.5
        self.assertTrue(bpl._sc_margin_plain(row).endswith(' (50 % of the limit)'))
        row['margin_fraction'] = None                 # no share in the result: none added
        self.assertNotIn('%', bpl._sc_margin_plain(row))
        room = {'margin': 3.0, 'margin_fraction': 1.5, 'value_unit': 'N'}
        self.assertNotIn('%', bpl._sc_margin_plain(room))           # room keeps its words
        kiss = {'margin': -3.0, 'margin_fraction': -1.5, 'value_unit': 'N',
                'class_id': 'roll_kiss'}
        self.assertNotIn('%', bpl._sc_margin_plain(kiss))
        rng = {'margin_range': [-2.0, -1.0], 'margin_fraction_range': [-0.5, -1.5],
               'value_unit': 'N'}
        self.assertTrue(bpl._sc_margin_plain(rng).endswith(' (50 % to over 100 % of the limit)'))


class SensitivityViewTest(unittest.TestCase):
    def test_arrows_agree_with_their_words(self):
        """L17: the arrow of a change is the sign of the change, for every sign."""
        self.assertEqual(bpl._arrow(0.2), {'arrow': 'up', 'words': 'more room'})
        self.assertEqual(bpl._arrow(-1e-9), {'arrow': 'down', 'words': 'less room'})
        self.assertEqual(bpl._arrow(0.0), {'arrow': 'none', 'words': 'no change'})
        self.assertEqual(bpl._arrow(None)['arrow'], 'none')
        sv = bpl.setup_sensitivity_view(demo())
        seen = set()
        for g in sv['moves']:
            for m in g['items']:
                for x in m['moved_by']:
                    seen.add(x['arrow'])
                    self.assertEqual(x['arrow'], 'up' if x['change'] > 0 else 'down')
                    self.assertEqual(x['words'], 'more room' if x['change'] > 0 else 'less room')
                    self.assertTrue(0 < x['share'] <= 1)
        self.assertEqual(seen, {'up', 'down'})
        self.assertEqual([g['id'] for g in sv['moves']],
                         ['entered_or_published', 'computed_by_the_tool'])

    def test_windows_draw_only_what_the_result_holds(self):
        sv = bpl.setup_sensitivity_view(demo())
        kinds = {'CONFIRMED': 'end', 'LINEAR_ESTIMATE_ONLY': 'end',
                 'NO_MARGIN_USED_UP_IN_RANGE': 'free', 'USED_UP_AMOUNT_NOT_KNOWN': 'bracket'}
        (p,) = sv['windows']
        by = {s['id']: s for s in p['settings']}
        statuses = set()
        for s in p['settings']:
            for row in s['rows']:
                for d in row['directions']:
                    statuses.add(d['status'])
                    k = (d['segment'] or {}).get('kind')
                    want = (None if d['amount'] == 'not established'
                            and d['status'] == 'LINEAR_ESTIMATE_ONLY' else kinds.get(d['status']))
                    self.assertEqual(k, want, (s['id'], d))
        self.assertTrue({'CONFIRMED', 'NO_MARGIN_USED_UP_IN_RANGE', 'USED_UP_AMOUNT_NOT_KNOWN',
                         'NO_LINK_IN_MODEL'} <= statuses)
        # speed, oil temperature and roughness: two named ends, never one without the other
        for name in ('exit_speed', 'oil_inlet_temperature', 'roll_roughness'):
            s = by[name]
            self.assertTrue(s['two_ends'], name)
            self.assertEqual([r['end'] for r in s['rows']], ['friction_held', 'placeholder_law'])
            self.assertTrue(all(r['end_words'] for r in s['rows']))
        self.assertFalse(by['bending']['two_ends'])
        # the friction-ends sentence comes with the pass (shown above anything with an end)
        (st,) = sv['statements']
        self.assertIn('a mill can lie outside both ends', st['friction_ends'])
        self.assertEqual(set(st['friction_settings']),
                         {'exit_speed', 'oil_inlet_temperature', 'roll_roughness'})
        # "no link in the model" reads "no window: a gap of the model"
        gaps = [d for s in by.values() for r in s['rows'] for d in r['directions']
                if d['status'] == 'NO_LINK_IN_MODEL']
        self.assertTrue(gaps)
        self.assertEqual({d['amount'] for d in gaps}, {'no window: a gap of the model'})
        self.assertEqual({d['status_words'] for d in gaps}, {'no link in the model'})
        # the oil temperature is linked since the heat split is computed (SPEC29 A12 fix 4)
        oil_held = by['oil_inlet_temperature']['rows'][0]
        self.assertEqual([d['amount'] for d in oil_held['directions']],
                         ['to the range end, 25 °C', 'to the range end, 65 °C'])
        js = assets.APP_JS
        win = js[js.index('function windowsCard('):js.index('function renderSetupResult(')]
        # SPEC28 package 9: the settings are drawn by windowsBlock (with the table tools)
        self.assertLess(win.index('frictionBox(st)'), win.index('h += windowsBlock(sv, p, w);'))

    def test_plan_and_offer(self):
        r = demo()
        case = scenario()
        plan = bpl.sensitivity_plan(case, r)
        sv = r['setup_check']['sensitivity']
        self.assertEqual(plan['first'], 50)
        self.assertLessEqual(plan['low'], sv['state_count'])
        self.assertLessEqual(sv['state_count'], plan['high'])
        self.assertEqual(plan['other_ends'] + plan['first'] - 50, 12)
        self.assertGreaterEqual(plan['first'] + plan['checks_at_most'],
                                sv['state_count_by_end']['own_end'])
        self.assertIsNone(bpl.sensitivity_offer(r, case, 30.0))      # already in the result
        r['setup_check']['sensitivity'] = bproc.not_supplied('setup_check.sensitivity is null')
        o1, o2 = bpl.sensitivity_offer(r, case, 20.0), bpl.sensitivity_offer(r, case, 40.0)
        self.assertEqual((o1['states_low'], o1['states_high']), (plan['low'], plan['high']))
        for i in (0, 1):                     # formed from the measured time, not a constant
            self.assertAlmostEqual(o2['extra_s'][i], 2 * o1['extra_s'][i])
        self.assertIn('62 to 92 times', o1['text'])
        self.assertIn('it just took 20 s for its 5 passes', o1['text'])
        self.assertIn('an estimate from this run, not a promise', o1['text'])
        # one figure, the total the user waits, in the text and on the button
        self.assertIn(f'the whole step takes roughly {o1["total"]}, the table again included',
                      o1['text'])
        self.assertEqual(o1['button'], f'Compute what moves it (roughly {o1["total"]})')
        self.assertIsNone(bpl.sensitivity_offer(r, case, 0.0))


def setup_engine(case, path='diagnosis'):
    """The engine as the set-up path sees it, from the committed set-up demo (the sensitivity
    block only when the case asks for it), so the store tests spend no time in the physics."""
    assert path == 'setup'
    r = demo()
    r['path'] = 'setup'
    if case['setup_check'].get('sensitivity') is None:
        r['setup_check']['sensitivity'] = bproc.not_supplied('setup_check.sensitivity is null')
    time.sleep(0.05)
    return r


class StoredRunTest(ServerCase):
    engine = staticmethod(setup_engine)

    def test_setup_run_offer_sensitivity_and_reopen(self):
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)
        info = next(p for p in meta['presets'] if p['id'] == 'example_setup_check')
        self.assertEqual(info['way_in'], 'setup')
        answers = dict(info['answers'], way_in='setup')
        st, out = self.client.json('POST', '/api/case/check',
                                   {'preset': 'example_setup_check', 'answers': answers})
        self.assertEqual(st, 200)
        self.assertIsNone(out['case']['setup_check']['sensitivity'])
        self.assertTrue(out['model']['setup']['thickness_classes'])
        st, out = self.client.json('POST', '/api/runs', {'preset': 'example_setup_check',
                                                         'answers': answers})
        self.assertEqual(st, 202)
        rid = out['id']
        done, _ = self.wait(rid)
        self.assertEqual((done['run']['status'], done['run']['way_in']), ('done', 'setup'))
        s = done['summary']
        self.assertEqual(s['way_in'], 'setup')
        self.assertEqual(s['setup_sensitivity_view'], {'available': False, 'reason': 'not run'})
        self.assertIn('62 to 92 times', s['sensitivity_offer']['text'])
        self.assertTrue(done['run']['report_available'])
        self.assertEqual(done['run']['leaders'], [])
        # the announced step: a run of its own that comes from the table
        st, out = self.client.json('POST', f'/api/runs/{rid}/sensitivity', {})
        self.assertEqual(st, 202)
        sid = out['id']
        done2, _ = self.wait(sid)
        run2 = done2['run']
        self.assertEqual((run2['kind'], run2['base_run_id'], run2['way_in']),
                         ('sensitivity', rid, 'setup'))
        self.assertIn('62 to 92 times', run2['estimate']['text'])
        self.assertTrue(done2['summary']['setup_sensitivity_view']['available'])
        self.assertIsNone(done2['summary']['sensitivity_offer'])
        case2 = self.client.json('GET', f'/api/runs/{sid}/case.json')[1]
        self.assertEqual(case2['setup_check']['sensitivity']['passes'], 'last_checked')
        st, out = self.client.json('POST', f'/api/runs/{sid}/sensitivity', {})
        self.assertEqual(st, 409)
        # review bug 7: the table run says its second step exists (the page shows it as
        # computed and links to it, never offers it again); the second step lists none
        st, again = self.client.json('GET', f'/api/runs/{rid}')
        self.assertEqual([(x['id'], x['status']) for x in again['sensitivity_runs']],
                         [(sid, 'done')])
        self.assertEqual(done2['sensitivity_runs'], [])
        js = assets.APP_JS
        self.assertIn('S.sensRuns = st.sensitivity_runs || [];', js)
        self.assertIn("'Open \"What moves it\"'", js)
        # a rerun is the table again (Part B stays its own step)
        st, out = self.client.json('POST', f'/api/runs/{sid}/rerun', {'profile': 'quick'})
        self.assertEqual(st, 202)
        done3, _ = self.wait(out['id'])
        self.assertIsNotNone(done3['summary']['sensitivity_offer'])
        # each run reopens on its own way in, also after a restart
        self.stop()
        self.start()
        for r_ in (rid, sid):
            st, ro = self.client.json('GET', f'/api/runs/{r_}/reopen')
            self.assertEqual((st, ro['way_in'], ro['answers']['way_in']), (200, 'setup', 'setup'))
        # an older run (stored before the front screen: no way in anywhere) opens on the
        # causes path
        folder = self.tmp / rid
        meta_ = json.loads((folder / 'meta.json').read_text())
        meta_.pop('way_in')
        (folder / 'meta.json').write_text(json.dumps(meta_))
        stored = json.loads((folder / 'answers.json').read_text())
        stored['answers'].pop('way_in')
        (folder / 'answers.json').write_text(json.dumps(stored))
        self.stop()
        self.start()
        st, ro = self.client.json('GET', f'/api/runs/{rid}/reopen')
        self.assertEqual((st, ro['way_in']), (200, 'causes'))
        self.assertNotIn('way_in', ro['answers'])
        self.assertEqual(band_app.way_in_of(ro['answers']), 'causes')
        with self.assertRaises(band_app.RequestError):
            band_app.way_in_of({'way_in': 'other'})


class ReviewPageFixesTest(unittest.TestCase):
    """The page's part of the interface review's plain bugs and finding 9
    (docs/dev/gap-implementation/ux-review-2026-11.md); checked in the browser on both ways
    in (screenshots of the package), pinned here on the built page."""

    def test_the_page_code(self):
        js, css = assets.APP_JS, assets.APP_CSS
        # bug 1: the origin control follows a typed value at once (interface review package 4:
        # one control in place of the three radios, repainted from setVal)
        self.assertIn('app.querySelectorAll(\'[data-prov="\' + id + \'"]\')', js)
        set_val = js[js.index('function setVal('):js.index('function family(')]
        self.assertIn('paintProv(id);', set_val)
        # bug 3: a typed band outside the strip is refused at the field, never moved
        self.assertIn('function bandInRange(mm, node)', js)
        self.assertIn('mm is not on the strip: it is', js)
        self.assertIn('id="bp-err" role="alert"', js)
        # bugs 4 and 5: no text inside the hatched band; the passes by exit gauge in µm; the
        # temperature chart drawn at its own width on a phone; the limit in the legend
        self.assertNotIn("'not credible' : p.outside_model_range", js)
        # SPEC28 package 10 (10.6): the charts are the adapter's; the hatch words, the axis
        # wording and the order of the passes are made in Python (the chart descriptions), the
        # drawn order and the hatch reason in the tooltip and the list are checked in the browser
        # (tests_browser/test_charts.py, test_recipe_steps_and_hatch_reasons); the phone width
        # by the no-overflow checks there
        import inspect
        self.assertIn("'Hatched pass: ' + HATCH_WORDS[k]", inspect.getsource(bpl.gauge_charts))
        self.assertIn("exit gauge of each pass, µm; thinner →",
                      inspect.getsource(bpl.temperature_chart))
        rows = [{'label': lab, 'pass_id': lab, 'exit_thickness_m': g, 'value_c': 50.0,
                 'is_final_pass': False} for lab, g in (('A1', 50e-6), ('A2', 85e-6),
                                                        ('A3', 50e-6), ('A4', None))]
        tc = bpl.temperature_chart({'available': True, 'rows': rows, 'caveat': ''})
        self.assertEqual([c['pass_id'] for c in tc['x_axis']['categories']],
                         ['A2', 'A1', 'A3', 'A4'])                   # thick to thin, stable
        self.assertIn('.fig .legend svg', css)
        # bug 9: no file name and no source id in the page's own words
        self.assertNotIn('limitations.md', js)
        self.assertNotIn("', read as ' + c.read_tag", js)
        # bug 10: focus back on the choice made and on the button that opened the drawer
        self.assertIn("S.focusSel = 'input[name=\"' + t.name + '\"][data-v=\"'", js)
        self.assertIn("var ob = document.querySelector('[data-drawer=\"1\"]');", js)
        # bug 11: the "Loaded ..." notice brought into view
        self.assertIn("bn.scrollIntoView({block: 'start'})", js)
        # finding 9: title, wordings and helps by way in; the product first; the spray header
        # folded; the run bar in one short line
        self.assertIn("var TITLE_WAY = {front: '', causes: 'Find causes - ', "
                      "setup: 'Set-up check - '};", js)
        self.assertIn('function qWord(q)', js)
        self.assertIn('function qHelp(q)', js)
        rolling = js[js.index('function stepRolling()'):js.index('function stepMill()')]
        setup = rolling[rolling.index('if (isSetup()) {'):rolling.index('} else {')]
        self.assertLess(setup.index('productBlock()'), setup.index("'<h3>The route</h3>'"))
        self.assertIn('<details class="more" data-more="spray"', js)
        self.assertIn("'Ready.' + alongReadyLine()", js)
        # round 2: an empty product before the first run attempt is a required answer, not an
        # error (quiet badge, no red, its own run-bar line); red after an attempt
        self.assertIn("function quietErr(id) { return isSetup() && id === 'product' && "
                      "!val('product') && !S.runTried; }", js)
        self.assertIn("S.runTried = true;", js)
        self.assertIn("'Choose the product to check the set-up.'", js)
        self.assertIn('.need.quiet{', css)
        self.assertIn('placeholder="Search products, for example battery"', js)
        self.assertEqual(bpl.SETUP_WORDS['wordings']['entry_gauge'],
                         'Entry gauge of the pass under study')
        for qid in bpl.SETUP_WORDS['helps']:
            self.assertNotIn('stripe', bpl.SETUP_WORDS['helps'][qid])
            self.assertIn('stripe', bpl.QUESTION_BY_ID[qid].full_help)


class PartialCaseRunTest(unittest.TestCase):
    def test_no_mill_data_sheet_keeps_the_mill_rows_without_a_limit(self):
        """One quick set-up run of the typical foil mill (no data sheet, the route the pass
        under study alone): the mill rows read "no limit entered" and the page is readable."""
        p = preset('foil_mill')
        case = bpl.case_from_answers(setup_answers(p, product='battery_collector_foil',
                                                   doubled=False), p)
        self.assertIsNone(case.get('mill_limits'))
        q, _ = bpl.apply_profile(case, 'quick')
        t0 = time.time()
        r = bd.diagnose(q, path='setup')
        elapsed = time.time() - t0
        s = bpl.plain_summary(r, case)
        v = s['setup_view']
        self.assertTrue(v['available'])
        (p0,) = v['passes']
        mill = [x for x in r['setup_check']['passes'][0]['rows']
                if x['class_id'].startswith(('mill_', 'reel_tension'))]
        self.assertTrue(mill)
        self.assertTrue(all(x['status'] == 'LIMIT_NOT_ENTERED' for x in mill))
        line = next(c for c in p0['cannot_say'] if c['status'] == 'LIMIT_NOT_ENTERED')
        self.assertEqual(line['count'], len(mill) + sum(
            1 for x in r['setup_check']['passes'][0]['rows']
            if x['status'] == 'LIMIT_NOT_ENTERED' and x not in mill))
        self.assertTrue(v['headline']['text'])
        self.assertEqual(engine_token_problems(texts(v)), [])
        offer = bpl.sensitivity_offer(r, case, elapsed)
        self.assertIsNotNone(offer)
        self.assertLessEqual(offer['states_low'], offer['states_high'])
        json.dumps(s, allow_nan=False)


class ScreenSentenceTest(unittest.TestCase):
    """Interface review package 2 (finding 7, B3): the set-up result's top in short screen
    sentences, formed from the row the table shows; the full sentence stays in ``text``."""

    def test_short_headline_and_its_conditions(self):
        v = bpl.setup_summary(dict(demo(), path='setup'))['setup_view']
        hl = v['headline']
        self.assertTrue(hl['text'].startswith('On F2, 30 → 18 µm, the last checked pass'))
        self.assertEqual((hl['short'], hl['conditions']), (
            'F2 (30 → 18 µm): rewind reel tension 0.907 kN against at least 1.88 kN: outside.', ''))
        r = json.loads((DEMO.parent / 'recipe-demo.result.json').read_text(encoding='utf-8'))
        v = bpl.setup_summary(dict(r, path='setup'))['setup_view']
        hl = v['headline']
        self.assertEqual(hl['short'], '28.1 → 18 µm (proposed): modelled gauge variation ±4.37 to '
                                      '±6.94 % against ±5 %: depends on the estimate.')
        self.assertLessEqual(bpl.word_count(hl['short']), bpl.SCREEN_HEADLINE_WORDS)
        self.assertEqual(hl['conditions'], 'at a held gap position, no gauge control credited')
        # the same value, limit and condition as the table's row of that pass
        f2 = next(p for p in v['passes'] if p['is_last'])
        row = next(r for g in f2['groups'] for r in g['rows'] if r['closest'])
        self.assertIn(f'{row["short"]["value"]} against {row["short"]["limit"]}', hl['short'])
        self.assertEqual(row['short']['value'].replace('±', ''), row['value'])
        self.assertEqual(row['short']['limit'].replace('±', 'at most '), row['limit'])
        self.assertEqual(row['condition'], hl['conditions'])
        self.assertNotIn(hl['conditions'], hl['short'])
        self.assertEqual(VERDICT.findall(hl['short']), [])

    def test_the_length_limit_falls_back_to_shorter_forms(self):
        final = {'pass_name': 'F2, 30 → 18 µm', 'short': 'F2',
                 'closest': {'name': 'Rewind reel tension against its range', 'words': 'outside'}}
        rv = {'value': '5.67 kN', 'limit': 'at most 2.48 kN', 'condition': ''}
        self.assertEqual(bpl.setup_screen_headline(final, rv, '')['short'],
                         'F2 (30 → 18 µm): rewind reel tension 5.67 kN against at most 2.48 kN: '
                         'outside.')
        long_limit = dict(rv, limit='at most ' + ' '.join(['2.48 kN or more words'] * 4))
        t = bpl.setup_screen_headline(final, long_limit, '')['short']
        self.assertEqual(t, 'F2 (30 → 18 µm): rewind reel tension: outside.')
        long_name = dict(final, closest=dict(final['closest'], name=' '.join(['Word'] * 25)))
        t = bpl.setup_screen_headline(long_name, rv, '')['short']
        self.assertEqual(t, 'F2: outside.')
        for x in (t, bpl.setup_screen_headline(dict(final, closest=None), None, '')['short']):
            self.assertLessEqual(bpl.word_count(x), bpl.SCREEN_HEADLINE_WORDS)
        # a value without a number ("within") is not put before "against"
        self.assertEqual(bpl.setup_screen_headline(final, dict(rv, value='within'), '')['short'],
                         'F2 (30 → 18 µm): rewind reel tension: outside.')

    def test_route_line_and_offer(self):
        v = bpl.setup_summary(dict(demo(), path='setup'))['setup_view']
        self.assertEqual(v['route']['line'], '5 passes checked, 2 left out')
        self.assertEqual(bpl.route_count_line(1, 0), '1 pass checked')
        self.assertEqual(bpl.offer_short('58 s to 3 minutes'),
                         'Takes roughly 58 s to 3 minutes. Shows which settings move the closest '
                         'limits and how far each can go.')

    def test_the_page_code(self):
        js, css = assets.APP_JS, assets.APP_CSS
        top = js[js.index('function setupTop('):js.index('function offerCard(')]
        self.assertIn('esc(v.headline.short || v.headline.text)', top)
        self.assertIn('<summary>What the marks mean</summary>', top)
        self.assertIn("'<details class=\"route rtl small\"><summary>' + esc(rt.line)", top)
        offer = js[js.index('function offerCard('):js.index('function arrowSvg(')]
        self.assertIn('<summary>How it is computed</summary>', offer)
        self.assertLess(offer.index('esc(o.short)'), offer.index('esc(o.text)'))
        # the box "Two ends" once; the later cards refer to it
        self.assertIn('if (ENDS.shown) { return endsRef(); }', js)
        self.assertIn('ENDS.shown = false;', js[js.index('function renderSetupResult('):])
        res = js[js.index('function renderSetupResult('):]
        self.assertLess(res.index('resultBar(bar, run)'), res.index('setupTop(sum, run)'))
        self.assertIn('notesHtml(sum)', res)
        self.assertIn('.resbar{position:sticky;top:0;', css)


if __name__ == '__main__':
    unittest.main()
