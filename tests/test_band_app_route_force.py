"""The guided app's route with roll forces (SPEC26 package 3, amendments A3 (d), A4 (d), A5): the
route question with a hint per column and the field "Roll force (measured)", flow stress and
friction optional with the row check and its messages, the estimate action for the flow stress
(marked, counted, never the person's own value), the pass under study taking its route row's
force (3.2), and per pass the friction used and where it came from on both result pages.

Software verification of the interface only: the views read the committed forces demo result;
one quick set-up run of the forces demo is made through the engine. Nothing here says whether a
friction or a set-up is right on a plant.
"""
import copy
import json
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_process as bproc
from physicroll import band_products as bprod
from tests import before_a12
from tests.test_band_app import EXAMPLES, ROOT, ServerCase
from tests.test_band_app_setup import (CAUSES_ASK_FIRST, CAUSES_COUNTS, CAUSES_GROUP_QUESTIONS,
                                       VERDICT)
from tests.test_band_plain import engine_token_problems

DEMO = ROOT / 'artifacts' / 'band_diagnosis' / 'setup-check-forces-demo.result.json'
OLD_FIELDS = ['label', 'entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
              'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s']
# a sentence that would say or suggest that most results are safe with an estimated flow stress
HELD_CLAIM = re.compile(r'most (of the )?results|results (are|stay) (held|safe|intact|unaffected)'
                        r'|not affected|unaffected|barely moves?|hardly moves?', re.I)
INTERNAL = re.compile(r'\b[a-z]+_[a-z0-9_]+\b|\b[A-Z]{2,}_[A-Z_]+\b')
_DEMO = []


def demo():
    if not _DEMO:
        _DEMO.append(json.loads(DEMO.read_text(encoding='utf-8')))
    return copy.deepcopy(_DEMO[0])


def preset(pid):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def forces(way='setup'):
    p = preset('example_setup_forces')
    a = bpl.answers_from_case(p['case'])
    a['way_in'] = way
    return p, a


def edited(a, **rows):
    """Answers with route rows changed ({index: {field: value}}); the route marked as entered."""
    a = copy.deepcopy(a)
    a['origins']['route'] = 'measured'
    for i, ch in rows.items():
        a['values']['route'][int(i[1:])].update(ch)
    return a


def visible(obj, keys=('line', 'held', 'compact', 'details', 'text', 'words', 'cost', 'hint',
                       'takeaway', 'thickness', 'extra_time', 'pass_friction_from_row',
                       'estimate_no_product', 'basis', 'action', 'all_action', 'how_to_read',
                       'caveat', 'status_words')):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys and isinstance(v, str):
                out.append((k, v))
            elif k in keys and isinstance(v, list):
                out += [(k, x) for x in v if isinstance(x, str)]
            else:
                out += visible(v, keys)
    elif isinstance(obj, list):
        for v in obj:
            out += visible(v, keys)
    return out


class QuestionTest(unittest.TestCase):
    def test_the_pins_hold_and_the_route_is_one_question(self):
        setup_only = {q.id for q in bpl.SETUP_QUESTIONS} | {q.id for q in
                                                            bpl.SETUP_MILL_QUESTIONS}
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        # 35 / 44 / 227 (issue 95: 31 -> 35 in step 1, the history questions); 31 / 44 / 227:
        # SPEC30 package 10 moved the mill count 224 -> 225 (the other
        # backup roll's diameter), SPEC30 package 12 225 -> 227 and the group questions
        # 140 -> 142 (the header's feed; CAUSES_COUNTS of tests/test_band_app_setup.py)
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), CAUSES_ASK_FIRST)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), CAUSES_GROUP_QUESTIONS)
        q = bpl.QUESTION_BY_ID['route']
        self.assertEqual((q.kind, q.key), ('list', 'schedule'))
        names = [f.name for f in q.fields]
        self.assertEqual(names, OLD_FIELDS[:5] + ['measured_roll_force_n'] + OLD_FIELDS[5:])
        f = {x.name: x for x in q.fields}
        self.assertEqual((f['measured_roll_force_n'].label, f['measured_roll_force_n'].unit),
                         ('Roll force (measured)', 'kn'))
        self.assertTrue(f['mean_flow_stress_pa'].optional and f['friction_coefficient'].optional
                        and f['measured_roll_force_n'].optional)
        self.assertEqual(q.full_help, 'Add the other passes of the route. The tool uses them for the '
                                 '"thinner or thicker" pictures and the per-pass checks.')

    def test_hints_render_fill_nothing_and_carry_no_internal_token(self):
        q = bpl.QUESTION_BY_ID['route']
        d = q.to_dict()
        self.assertTrue(all(x['hint'] for x in d['fields']))
        hints = [(x['name'], x['hint']) for x in d['fields']]
        self.assertEqual(engine_token_problems(hints), [])
        for _, h in hints:
            for w in bpl.FORBIDDEN:
                self.assertNotIn(w, h.lower())
            self.assertIsNone(VERDICT.search(h))
        self.assertIn('backs the friction out', bpl.ROUTE_HINTS['friction_coefficient'])
        self.assertIn('load cells', bpl.ROUTE_HINTS['measured_roll_force_n'])
        # {lo} and {hi}: the published as-rolled strengths of the catalogue (the estimate's own
        # figures, origin published), read at import
        pub = [bprod.estimated_flow_stress(p.id)['value_pa'] / 1e6 for p in bprod.products()
               if bprod.estimated_flow_stress(p.id)['origin'] == 'published']
        self.assertIn(f'are {min(pub):g} to {max(pub):g} MPa', bpl.ROUTE_HINTS['mean_flow_stress_pa'])
        # the page: the first sentence as the label's tooltip, all hints in one fold
        js = assets.APP_JS
        self.assertIn('<summary>What each column means</summary>', js)
        self.assertIn('data-tip="\' + esc(firstSentence(f.hint))', js)
        self.assertIn('No hint fills in a value.', js)


class RowCheckTest(unittest.TestCase):
    def test_every_incomplete_row_kind_has_its_message(self):
        p, a = forces()
        f = 'friction_coefficient'
        cases = (
            ({'r1': {'measured_roll_force_n': None}}, [bpl.ROUTE_NEEDS_FRICTION], []),
            ({'r1': {'mean_flow_stress_pa': None}}, ['needs a flow stress (MPa): type it, press '
                                                     '"Use an estimated figure" in the route'],
             [bpl.ROUTE_NEEDS_FRICTION]),
            ({'r1': {'measured_roll_force_n': None, 'mean_flow_stress_pa': None}},
             [bpl.ROUTE_NEEDS_FRICTION, 'a work-hardening law for every pass (What are you '
                                        'rolling?, More details, Hardening)'], []),
        )
        for rows, want, not_want in cases:
            with self.assertRaises(bpl.AnswerError) as cm:
                bpl.case_from_answers(edited(a, **rows), p)
            t = str(cm.exception)
            self.assertEqual(cm.exception.question, 'route')
            self.assertTrue(t.startswith('The passes of the route, in rolling order, pass "S2 '),
                            t)
            for w in want:
                self.assertIn(w, t)
            for w in not_want:
                self.assertNotIn(w, t)
            self.assertEqual(engine_token_problems([('m', t)]), [])
        # the causes path names its own wording; several passes in one message
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(edited(dict(a, way_in='causes'),
                                         r0={'measured_roll_force_n': None},
                                         r2={'measured_roll_force_n': None}), p)
        self.assertTrue(str(cm.exception).startswith(
            'The other passes of the route, passes "S1 '), str(cm.exception))
        # a friction entered instead of the force is enough
        c = bpl.case_from_answers(edited(a, r1={'measured_roll_force_n': None, f: 0.03}), p)
        self.assertNotIn('measured_roll_force_n', c['schedule'][1])
        self.assertNotIn('measured_provenance', c['schedule'][1])
        # without a product the flow-stress message says to choose it first
        case = copy.deepcopy(c)
        case['material']['product'] = None
        case['schedule'][1]['mean_flow_stress_pa'] = None
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl._check_route_rows(case)
        self.assertIn('choose the product, then press "Use an estimated figure"',
                      str(cm.exception))
        # a hardening law used for every pass, whose reference gauge covers the row: no message
        case['hardening'] = {'use_computed_flow_stress': True, 'reference_thickness_m': 3e-4}
        bpl._check_route_rows(case)
        case['hardening']['reference_thickness_m'] = 1e-4
        with self.assertRaises(bpl.AnswerError):
            bpl._check_route_rows(case)

    def test_round_trip_with_forces(self):
        p, a = forces('causes')
        c = bpl.case_from_answers(a, p)
        self.assertEqual(c['schedule'], p['case']['schedule'])
        self.assertEqual(c['pass'], p['case']['pass'])
        self.assertEqual(bpl.answers_from_case(c)['values'], a['values'])
        c2 = bpl.case_from_answers(bpl.answers_from_case(c), c)
        self.assertEqual((c2['schedule'], c2['pass']), (c['schedule'], c['pass']))
        # a force typed in the app reads "entered in the band app"; a route without forces as
        # before (no new key)
        r0 = a['values']['route'][0]
        self.assertEqual(r0['measured_roll_force_n'], 1150.0)
        a2 = edited(a, r0={'measured_roll_force_n': 860.0, 'measured_provenance': None})
        c3 = bpl.case_from_answers(a2, p)
        self.assertEqual((c3['schedule'][0]['measured_roll_force_n'],
                          c3['schedule'][0]['measured_provenance']),
                         (860000.0, 'entered in the band app'))
        fm = preset('foil_mill')
        self.assertNotIn('measured_roll_force_n', json.dumps(bpl.case_from_answers(
            bpl.answers_from_case(fm['case']), fm)))


class EstimateTest(unittest.TestCase):
    def test_the_figure_its_origin_and_its_cost(self):
        for pid in ('battery_collector_foil', 'household_foil'):
            est = bprod.estimated_flow_stress(pid)
            r = bpl.route_estimate(pid)
            self.assertEqual(r['value_mpa'], est['value_pa'] / 1e6)
            self.assertEqual(r['origin'], est['origin'])
            self.assertIn('estimated' if False else 'Estimated figure for', r['words'])
            self.assertIn({'published': 'published, from a vendor page',
                           'assumed': 'assumed'}[est['origin']], r['words'])
            self.assertEqual(engine_token_problems([('w', r['words']), ('b', r['basis'])]), [])
        self.assertIsNone(bpl.route_estimate(None))
        # where it is offered: two sentences, the measured size of the cost (the engine's own
        # sentence gives 0.0193 against 0.03 on the demo route)
        cost = bpl.ESTIMATE_COST
        self.assertEqual(len(re.findall(r'[.!?](\s|$)', cost)), 2)
        for part in ("the finished strip's strength", 'the same figure for every pass',
                     'Earlier passes are softer', 'too high', 'comes out too low',
                     '0.019 on the first pass against a true 0.030',
                     'the thickness check of the whole route'):
            self.assertIn(part, cost)
        self.assertIn('gave 0.0193 instead of 0.03', bproc.ESTIMATE_SENTENCE)
        self.assertIsNone(HELD_CLAIM.search(cost))
        # the page receives one figure per product and shows the line without a product
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = {p['id']: p for p in bpl.presets(EXAMPLES)}
        meta = band_app.page_meta(store)
        self.assertEqual(set(meta['route_estimates']), {p.id for p in bprod.products()})
        self.assertEqual(meta['route_estimate_no_product'], bpl.ESTIMATE_NO_PRODUCT)
        js = assets.APP_JS
        self.assertIn('if (!r.estimate) { return \'<p class="small soft estnote">\'', js)

    def test_the_marker_is_set_cleared_and_never_the_own_value(self):
        p, a = forces()
        a2 = edited(a, r0={'mean_flow_stress_pa': 180.0, bproc.ESTIMATE_MARKER: True})
        c = bpl.case_from_answers(a2, p)
        self.assertIs(c['schedule'][0][bproc.ESTIMATE_MARKER], True)
        m = bpl.drawing_model(c)['route']
        self.assertEqual((m['estimated'], m['logged_force']), (1, 5))
        self.assertTrue(m['rows'][0]['estimated'])
        back = bpl.answers_from_case(c)['values']['route'][0]
        self.assertIs(back[bproc.ESTIMATE_MARKER], True)
        # the person types their own value: the page drops the mark, the case has none
        own = dict(back, mean_flow_stress_pa=152.0)
        own.pop(bproc.ESTIMATE_MARKER)
        a3 = copy.deepcopy(a2)
        a3['values']['route'][0] = own
        self.assertNotIn(bproc.ESTIMATE_MARKER, bpl.case_from_answers(a3, p)['schedule'][0])
        js = assets.APP_JS
        self.assertIn("d.field === 'mean_flow_stress_pa' && row.mean_flow_stress_estimated) {\n"
                      "        delete row.mean_flow_stress_estimated;", js)
        self.assertIn("row.mean_flow_stress_pa = est.value_mpa; row.mean_flow_stress_estimated "
                      "= true;", js)
        self.assertIn("' with an estimated flow stress (not your mill\\'s value)'", js)
        # a mark without a value is not kept
        a4 = edited(a, r0={'mean_flow_stress_pa': 150.0, bproc.ESTIMATE_MARKER: None})
        self.assertNotIn(bproc.ESTIMATE_MARKER, bpl.case_from_answers(a4, p)['schedule'][0])
        # the trust rule: a friction backed out of a force is neither measured nor preset; an
        # estimated flow stress behind it is not the mill's own value
        r = demo()
        result = {'flags': [], 'process': r['process']}
        origins = {q.key: 'measured' for q in bpl.QUESTIONS if q.step == 'mill' and q.ask_first
                   and q.origin_tracked}
        origins['pass.friction_coefficient'] = 'preset'
        causes = [{'leading': True, 'family': 'x', 'score': 9}]
        t = bpl._trust(result, causes, origins, True, ['a'], ['a'])
        self.assertEqual(t['level'], 'FAIR', t['reasons'])
        no_force = {'flags': [], 'process': {}}
        self.assertEqual(bpl._trust(no_force, causes, origins, True, ['a'], ['a'])['level'],
                         'LOW')
        for row in result['process']['route_friction']['rows']:
            row['flow_stress_source'] = 'estimated'
        t = bpl._trust(result, causes, origins, True, ['a'], ['a'])
        self.assertEqual(t['level'], 'LOW')
        self.assertIn('estimated figure', t['reasons'][0]['text'])


class PassEstimateTest(unittest.TestCase):
    """SPEC26 package 3 review: the pass under study carries the estimate's marker when "Study
    this pass" took its flow stress from an estimated route row; typing a value drops it."""

    def test_set_and_cleared(self):
        p, a = forces()
        a = edited(a, r4={'mean_flow_stress_pa': 180.0, bproc.ESTIMATE_MARKER: True})
        # the pass is its route row F2, now estimated: marked without the page's answer
        c0 = bpl.case_from_answers(a, p)
        self.assertIs(c0['pass'][bproc.ESTIMATE_MARKER], True)
        self.assertTrue(bpl.drawing_model(c0)['route']['pass_estimated'])
        a1 = dict(a, **{bpl.PASS_ESTIMATE_ANSWER: True})
        c = bpl.case_from_answers(a1, p)
        self.assertIs(c['pass'][bproc.ESTIMATE_MARKER], True)
        back = bpl.answers_from_case(c)
        self.assertIs(back[bpl.PASS_ESTIMATE_ANSWER], True)
        self.assertIs(bpl.case_from_answers(back, c)['pass'][bproc.ESTIMATE_MARKER], True)
        # the person types a flow stress: the page drops the answer, the case drops the marker
        a2 = copy.deepcopy(a1)
        a2.pop(bpl.PASS_ESTIMATE_ANSWER)
        a2['values']['flow_stress'], a2['origins']['flow_stress'] = 176.0, 'measured'
        a2['values']['friction'], a2['origins']['friction'] = 0.03, 'measured'
        self.assertNotIn(bproc.ESTIMATE_MARKER, bpl.case_from_answers(a2, c)['pass'])
        a3 = dict(a1, **{bpl.PASS_ESTIMATE_ANSWER: False})
        self.assertNotIn(bproc.ESTIMATE_MARKER, bpl.case_from_answers(a3, c)['pass'])
        with self.assertRaises(ValueError):
            bpl.case_from_answers(dict(a1, **{bpl.PASS_ESTIMATE_ANSWER: 'yes'}), p)
        js = assets.APP_JS
        self.assertIn("if (r0.mean_flow_stress_estimated && isNum(r0.mean_flow_stress_pa)) { "
                      "S.answers.pass_flow_stress_estimated = true; }", js)
        self.assertIn("if (id === 'flow_stress' && !opts.fromEstimate) {\n"
                      "      S.answers.pass_flow_stress_estimated = false;", js)
        self.assertIn('<span class="badge est">estimated</span> \' + esc(M.pass_estimate_words)', js)
        # the forces example unchanged: its pass is not estimated
        self.assertNotIn(bproc.ESTIMATE_MARKER, bpl.case_from_answers(forces()[1], p)['pass'])
        self.assertEqual(engine_token_problems([('w', bpl.PASS_ESTIMATE_WORDS)]), [])


class PassUnderStudyTest(unittest.TestCase):
    def test_the_rule_both_ways(self):
        fm = preset('foil_mill')
        a = bpl.answers_from_case(fm['case'])
        v = a['values']
        v['route'] = [{'label': 'F2', 'entry_thickness_m': v['entry_gauge'],
                       'exit_thickness_m': v['exit_gauge'], 'mean_flow_stress_pa': v['flow_stress'],
                       'friction_coefficient': None, 'measured_roll_force_n': 2000.0,
                       'entry_tension_pa': v['entry_tension'], 'exit_tension_pa': v['exit_tension'],
                       'exit_speed_m_s': 600.0}]
        a['origins']['route'] = 'measured'
        # friction left at the typical value: the pass takes the row's force, friction empty
        c = bpl.case_from_answers(a, fm)
        self.assertIsNone(c['pass']['friction_coefficient'])
        self.assertEqual((c['pass']['measured_roll_force_n'], c['pass']['measured_provenance']),
                         (2e6, 'entered in the band app'))
        m = bpl.drawing_model(c)['route']
        self.assertTrue(m['rows'][0]['is_pass'])
        self.assertEqual(m['pass_friction_from_row'], 'Backed out of the roll force you logged '
                                                      'for route pass "F2" (see the result).')
        # an entered friction is kept, the force beside it for the comparison (L24)
        for o in ('measured', 'estimated'):
            a2 = copy.deepcopy(a)
            a2['values']['friction'], a2['origins']['friction'] = 0.032, o
            c2 = bpl.case_from_answers(a2, fm)
            self.assertEqual((c2['pass']['friction_coefficient'],
                              c2['pass']['measured_roll_force_n']), (0.032, 2e6))
            self.assertEqual(bpl.drawing_model(c2)['route']['pass_friction_from_row'], '')
        # no matching row (another flow stress): the pass keeps its friction, no force
        a3 = copy.deepcopy(a)
        a3['values']['route'][0]['mean_flow_stress_pa'] = 190.0
        c3 = bpl.case_from_answers(a3, fm)
        self.assertEqual(c3['pass']['friction_coefficient'], fm['case']['pass'][
            'friction_coefficient'])
        self.assertNotIn('measured_roll_force_n', c3['pass'])
        # a starting point whose pass has no friction: refused when no row gives it a force
        p, af = forces()
        af['values']['exit_gauge'], af['origins']['exit_gauge'] = 19.0, 'measured'
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(af, p)
        self.assertEqual(cm.exception.question, 'friction')
        self.assertIn('the pass under study no longer matches a route pass with a logged roll '
                      'force', str(cm.exception))
        # "Study this pass" copies the force: the friction goes back to the typical value
        js = assets.APP_JS
        self.assertIn("if (isNum(r0.measured_roll_force_n) && !isNum(r0.friction_coefficient)) {\n"
                      "          S.answers.values.friction = clone(pv('friction')); "
                      "S.answers.origins.friction = 'preset';", js)


class ResultTest(unittest.TestCase):
    def test_set_up_path_lines_from_the_forces_demo(self):
        v = bpl.setup_view(demo())
        by = {p['short']: p for p in v['passes']}
        s1, f2 = by['S1']['friction'], by['F2']['friction']
        self.assertEqual(s1['line'], 'Friction 0.0448 from your logged roll force (sheet model), '
                                     'with your flow stress of 150 MPa.')
        self.assertEqual(by['S2']['friction']['line'], 'Friction 0.0449 from your logged roll '
                         'force (sheet model), with your flow stress of 160 MPa.')
        self.assertEqual(s1['held'], 'Only the roll force against the mill\'s maximum is held by '
                                     'your logged force; the rows marked "rests on the flow '
                                     'stress" move with the flow stress you gave.')
        self.assertEqual(f2['line'], 'Friction between 0.0211 and 0.0240 from your logged roll '
                                     'force (half-space foil model), with your flow stress of '
                                     '180 MPa: part of your force went through the roll contact.')
        self.assertEqual(f2['range'][0] < f2['range'][1], True)
        # the two uncertainties apart: the short line names the roll contact only; the details
        # keep "a separate uncertainty"
        self.assertNotIn('5 %', f2['line'])
        self.assertTrue(any('a separate uncertainty' in d for d in f2['details']))
        self.assertIsNone(v['estimate_note'])
        self.check_texts(v)

    def test_a_row_that_depends_on_the_friction_range(self):
        """The demo's inputs before SPEC29 A12 (with today's no row depends on the range)."""
        old = before_a12.result('setup-check-forces-demo')
        v = bpl.setup_view(old)
        by = {p['short']: p for p in v['passes']}
        # the row that depends on the friction range: two short lines, no bar
        rows = [r for g in by['F2']['groups'] for r in g['rows']]
        two = [r for r in rows if r['ends']]
        self.assertEqual(len(two), 1)
        self.assertEqual(two[0]['status_words'],
                         'depends on the friction within the range your force allows')
        self.assertIsNone(two[0]['bar'])
        self.assertEqual([e['kind'] for e in two[0]['ends']], ['within', 'outside'])
        self.assertTrue(two[0]['ends'][0]['text'].startswith('At friction 0.0283: within'))
        self.assertTrue(two[0]['ends'][1]['text'].endswith('by an amount not known'))
        rests = {r['class_id'] for r in rows if r['rests']}
        self.assertEqual(rests, set(old['setup_check']['passes'][-1]['friction_source'][
            'rests_on_flow_stress']) & {r['class_id'] for r in rows})
        self.assertFalse(any(r['rests'] for r in rows if r['class_id'] == 'mill_force'))
        self.assertIn('or on the friction within the range your logged roll force allows',
                      [x for x in v['legend'] if x['kind'] == 'depends'][0]['words'])
        self.assertIsNone(v['estimate_note'])
        self.check_texts(v)

    def check_texts(self, view):
        found = visible(view)
        self.assertTrue(found)
        bad = [(k, t) for k, t in found if INTERNAL.search(t) and k != 'basis']
        self.assertEqual(bad, [])
        for k, t in found:
            for w in bpl.FORBIDDEN:
                self.assertNotIn(w, t.lower(), (k, t))
            self.assertIsNone(VERDICT.search(t), (k, t))
            self.assertIsNone(HELD_CLAIM.search(t), (k, t))
            for w in ('calibrated', 'identified', 'measured friction'):
                self.assertNotIn(w, t.lower(), (k, t))

    def test_every_source_and_the_estimate(self):
        base = {'friction_used': 0.03, 'model': 'hitchcock', 'flow_stress_used_pa': 1.6e8,
                'flow_stress_source': 'entered'}
        L = bpl.friction_lines
        self.assertEqual(L(dict(base, source='entered'))['line'], 'Friction 0.0300, as entered.')
        self.assertEqual(L(dict(base, source='entered'), preset_pass=True)['line'],
                         'Friction 0.0300: the typical value, which you left.')
        self.assertEqual(L(dict(base, source='computed_closure'))['line'],
                         'Friction 0.0300 from the tool\'s friction law (not fitted).')
        cmp_ = L(dict(base, source='entered'), {'back_out': {'status': 'FOUND', 'value': 0.0334}})
        self.assertIn('your logged roll force corresponds to 0.0334 (sheet model, with your flow '
                      'stress of 160 MPa), not used', cmp_['line'])
        nc = L(dict(base, source='backed_out_of_logged_force',
                    roll_contact={'status': 'NOT_COMPUTED_FOR_THIS_PASS'}), marks=False)
        self.assertIn('if the work rolls touch outside the strip in this pass, it is lower',
                      nc['line'])                                               # L25
        self.assertIn('every other result of this pass that uses the roll gap move with',
                      nc['held'])
        est = L(dict(base, source='backed_out_of_logged_force', flow_stress_source='estimated',
                     flow_stress_used_pa=1.8e8,
                     roll_contact={'status': 'ROLL_CONTACT_NOT_IN_FORCE'}))
        self.assertEqual(est['line'], 'Friction 0.0300 from your logged roll force (sheet '
                                      'model), with an estimated flow stress of 180 MPa.')
        self.assertTrue(est['held'].endswith('move with the estimated flow stress.'))
        self.assertTrue(est['estimated'])
        # a route on the estimate: what the user is told at the top, the thickness rows with
        # the pass and the result's own reason (an engine key left out)
        r = demo()
        reason = ('the gauge sensitivities of this pass could not be formed (gauge forces: '
                  'dforce_dexit_thickness_n_m (F_h) must be negative: the strip modulus Q_s = '
                  '-F_h must be positive)')
        self.assertEqual(bpl.plain_reason(reason),
                         'the gauge sensitivities of this pass could not be formed')
        for k, p in enumerate(r['setup_check']['passes']):
            p['friction_source']['flow_stress_source'] = 'estimated'
            p['friction_source']['flow_stress_used_pa'] = 1.8e8
            th = next(x for x in p['rows'] if x['class_id'] == 'thickness')
            th.update(status='NOT_ASSESSABLE', reason=reason if k == 0 else
                      'the pass before it has no gauge budget')
        v = bpl.setup_view(r)
        n = v['estimate_note']
        self.assertEqual(n['passes'], ['S1', 'S2', 'S3', 'F1', 'F2'])
        self.assertIn('is the estimated figure (the finished strip\'s strength, 180 MPa)',
                      n['text'])
        self.assertEqual(n['thickness'], 'Thickness against the tolerance cannot be assessed on '
                                         'S1: the gauge sensitivities of this pass could not be '
                                         'formed; on S2, S3, F1 and F2: the pass before it has no '
                                         'gauge budget.')
        self.assertIn('(estimated flow stress)', v['passes'][0]['friction']['compact'])
        self.check_texts(v)

    def test_causes_path_view_friction_of_the_route_passes(self):
        r = demo()
        v = bpl._route_friction_view(r)
        self.assertTrue(v['available'])
        labels = [x['label'] for x in v['rows']]
        # review round 2 of package 2: every pass in µm, as the charts and the set-up views
        self.assertEqual(labels, ['30 → 18 µm (this pass)', '260 → 135 µm',
                                  '135 → 85 µm', '85 → 50 µm', '50 → 30 µm'])
        f2 = v['rows'][0]
        self.assertIn('between 0.0211 and 0.0240', f2['line'])
        self.assertEqual(len(f2['ends']), 2)
        self.assertEqual(f2['contact'], [r['process']['route_friction']['rows'][0][
            'roll_contact']['lower_friction'], f2['used']])
        r.pop('path', None)
        s = bpl.plain_summary(r)
        card = next(c for c in s['addon_cards'] if c['id'] == 'routefriction')
        self.assertEqual((card['title'], card['chart']['type']),
                         ('Friction of the route passes', 'route_friction'))
        self.assertEqual(len(card['lines']), 5)
        self.assertIn('never added together', card['how_to_read'])
        self.assertIn('separate uncertainties and are not added', card['details'][0])
        self.assertIn('routefriction', next(x for x in s['addon_sections']
                                            if x['group'] == 'pass_records')['cards'])
        self.assertNotIn('Friction of the route passes',
                         [m['what'] for m in s['addon_more']['items']])
        self.check_texts = ResultTest.check_texts.__get__(self)
        self.check_texts(dict(v, card={'takeaway': card['takeaway'],
                                       'how_to_read': card['how_to_read'],
                                       'caveat': card['caveat']}))
        self.assertFalse(bpl._route_friction_view({'process': {}})['available'])
        js = assets.APP_JS
        # SPEC28 package 10 (10.6): the card type is drawn by the adapter (every type the plain
        # layer emits is mapped: tests/test_band_app_charts.py, AdapterCoversCardTypesTest)
        self.assertIn("'route_friction'", js[js.index('var EC_CARD_TYPES'):js.index('var EC_WIDTH_TYPES')])


class LiveRunTest(ServerCase):
    def test_quick_run_of_the_forces_example(self):
        st, meta = self.client.json('GET', '/api/meta')
        info = next(p for p in meta['presets'] if p['id'] == 'example_setup_forces')
        self.assertEqual((info['way_in'], info['kind']), ('setup', 'example'))
        self.assertIn('synthetic', info['description'])
        self.assertNotIn('{', info['description'])
        self.assertEqual(info['model']['route']['logged_force'], 5)
        answers = dict(info['answers'], way_in='setup')
        st, out = self.client.json('POST', '/api/runs', {'preset': 'example_setup_forces',
                                                         'answers': answers, 'profile': 'quick'})
        self.assertEqual(st, 202)
        done, _ = self.wait(out['id'])
        self.assertEqual(done['run']['status'], 'done')
        v = done['summary']['setup_view']
        lines = {p['short']: p['friction']['line'] for p in v['passes']}
        self.assertTrue(lines['S1'].startswith('Friction 0.0448 '), lines)
        self.assertIn('part of your force went through the roll contact', lines['F2'])
        self.assertTrue(all(p['friction']['held'] for p in v['passes']))


if __name__ == '__main__':
    unittest.main()
