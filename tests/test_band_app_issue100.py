"""Issue 100: faults found by a role review (a rolling engineer, a metallurgist), one or more
tests per fault, named for the item of the review they fix.

1 a part that cannot be drawn does not take the summary or the report with it; 2 plausibility
bounds that catch a unit slip; 3 the last pass with "rolled doubled?" unanswered; 6 answers to
questions that are not shown; 7 the doubled question for holes; 8 where the coil comes from; 9
the edge trim; 10 which coil turns; 11 the oil temperature window of battery foil; 12 names of
runs and passes; 13 the words of the mark-spacing question. Items 4 and 5 are in
``tests_browser/test_issue100.py``. Software verification of the interface; nothing here is a
claim about the physics.
"""
import copy
import json
from pathlib import Path
import re
import time
import unittest
from unittest import mock

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import band_sheet as bs
from physicroll import band_survey_mills as bsurvey_mills
from physicroll import coil_tail as ct
from physicroll import plausible
from physicroll import view_parts
from tests.test_band_app import EXAMPLES, ServerCase

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}


def stored(name):
    return json.loads((ARTIFACTS / f'{name}.result.json').read_text(encoding='utf-8'))


def answers(pid='foil_mill', way='causes', **values):
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['way_in'] = way
    a['values'].update(copy.deepcopy(values))
    for k in values:                       # typed by the person, not the starting point's
        a['origins'].pop(k, None)
    return a


def case_of(pid='foil_mill', way='causes', **values):
    return bpl.case_from_answers(answers(pid, way, **values), PRESETS[pid])


# ---------------------------------------------------------------- 1: a part that cannot be drawn
class Item1Parts(unittest.TestCase):
    def tail(self, one_missing):
        """A computed tail of the committed result, one estimate without a second response."""
        tl = copy.deepcopy(next(
            p['tail'] for p in stored(
                'along-coil-demo')['setup_check']['along_coil']['passes'].values()
            if p['tail'].get('status') == 'COMPUTED'
            and p['tail']['tolerance'].get('status') in ct.COMPARE_STATUSES[:5]))
        if one_missing:
            for end in tl['ends']:
                r = ct.ESTIMATES[1]
                tl['tolerance']['by_end'][end][r] = {'status': 'NOT_FORMED_NO_SECOND_RESPONSE'}
        return tl

    def test_item1_tail_line_leaves_out_an_estimate_without_second_response(self):
        _, whole = brep._ac_line_tail(self.tail(False))
        tl = self.tail(True)
        kind, words = brep._ac_line_tail(tl)
        self.assertNotEqual(kind, 'not_assessed')
        name = tl['estimate_names'][ct.ESTIMATES[0]]
        self.assertIn(name + ', the gauge', words)
        self.assertNotIn(tl['estimate_names'][ct.ESTIMATES[1]] + ', the gauge', words)
        self.assertLess(len(words), len(whole))

    def test_item1_the_recipe_record_reads_it_as_a_refusal_too(self):
        # every state refused at an end, and no second response there: refused, not computed
        from physicroll import recipe_record as rec
        tl = self.tail(True)
        for by in tl['tolerance']['by_end'].values():
            by[ct.ESTIMATES[0]] = {'status': 'NOT_FORMED_EVERY_STATE_REFUSED', 'words': 'x',
                                   'refused_fractions': []}
        self.assertIn('every state of the tail is refused', brep._ac_line_tail(tl)[1])
        ctx = mock.MagicMock(gates=dict(timeline='-', reels='-', tail=None), tail=tl,
                             path={'tail': 'p'})
        with mock.patch.object(rec, '_tail_cell', return_value={'status': 'x'}), \
                mock.patch.object(rec, '_gated', return_value={'status': 'x'}), \
                mock.patch.object(rec, '_by_end_cell', side_effect=lambda i, by, **k: {
                    'id': i, 'by': by}):
            cell = next(c for c in rec._tail_cells(ctx) if c.get('id') == 'tail.tail_tolerance')
        self.assertEqual({x['status'] for x in cell['by'].values()}, {'REFUSED'})

    def test_item1_outside_the_app_an_error_is_raised_as_before(self):
        with mock.patch.object(bpl, 'output_view', side_effect=RuntimeError('broken')):
            with self.assertRaises(RuntimeError):
                bpl.plain_summary(dict(stored('along-coil-demo'), path='setup'))

    def each_part(self, name, views, path=None):
        """Every view in turn fails: the summary is formed, names the part, keeps the rest."""
        result = dict(stored(name), **({'path': path} if path else {}))
        whole = bpl.plain_summary(copy.deepcopy(result))
        for view in views:
            with self.subTest(view=view), mock.patch.object(
                    bpl, view, side_effect=RuntimeError('broken')):
                logged = []
                with view_parts.guarded(lambda: logged.append(1)) as failed:
                    out = bpl.plain_summary(copy.deepcopy(result))
                self.assertTrue(failed)
                self.assertTrue(logged)
                self.assertEqual(set(out), set(whole))
                same = [k for k in out if out[k] == whole[k]]
                self.assertGreater(len(same), len(whole) // 2)

    def test_item1_setup_views_one_by_one(self):
        self.each_part('along-coil-demo', (
            'setup_view', 'along_coil_view', 'break_view', 'output_view', 'coating_view',
            'anneal_view', 'doubled_part', 'one_sided_view', 'route_matrix', 'recipe_view',
            'between_passes_view', 'setup_sensitivity_view', 'spray_bands_view'), 'setup')

    def test_item1_cause_views_one_by_one(self):
        views = [k for k in dir(bpl) if re.fullmatch(r'_\w+_view', k)
                 and re.search(r"drawn\('[^']+',\s*lambda: " + k + r'\(',
                               Path(bpl.__file__).read_text(encoding='utf-8'))]
        self.assertGreater(len(views), 20)
        self.each_part('mill-data-demo', views + ['roll_set_view', '_cards_and_more',
                                                  'gauge_charts', 'temperature_chart'])

    def test_item1_report_parts(self):
        for name, blocks in (
                ('along-coil-demo', ('_along_coil_block', '_output_part', '_setup_check_parts',
                                     '_chatter_section', '_lim_section')),
                ('mill-data-demo', ('_width_section', '_setup_check_parts', '_strip_section'))):
            result = stored(name)
            for path in ((result.get('path'), 'setup') if name.startswith('along')
                         else (result.get('path'),)):
                result = dict(result, path=path) if path else result
                for block in blocks:
                    with self.subTest(name=name, block=block, path=path), mock.patch.object(
                            brep, block, side_effect=RuntimeError('broken')):
                        with view_parts.guarded(lambda: None) as failed:
                            page = brep.render_band_report(result)
                        self.assertEqual(len(failed), 1)
                        self.assertIn('This part could not be drawn: ' + failed[0], page)
                        self.assertIn('Limitations and sources', page)
                        with self.assertRaises(RuntimeError):
                            brep.render_band_report(result)


def setup_engine(case, path=None):
    r = stored('along-coil-demo')
    r['inputs'], r['case_name'], r['path'] = bd.validate_case(case), case['name'], 'setup'
    return r


class Item1App(ServerCase):
    engine = staticmethod(setup_engine)

    def test_item1_a_broken_view_reports_itself_and_the_rest_is_drawn(self):
        with mock.patch.object(bpl, 'output_view', side_effect=RuntimeError('broken')), \
                mock.patch.object(brep, '_output_part', side_effect=RuntimeError('broken')):
            st, out = self.client.json('POST', '/api/runs', {
                'preset': 'foil_mill', 'answers': {
                    'way_in': 'setup', 'values': {'product': 'battery_collector_foil'}}})
            self.assertEqual(st, 202, out)
            done, _ = self.wait(out['id'])
        self.assertIsNone(done['run']['summary_error'])
        text = 'This part could not be drawn: Output and drive energy. The reason is in the ' \
               'app\'s log.'
        self.assertEqual(done['summary']['failed_parts'], [text])
        self.assertTrue(done['summary']['setup_view']['available'])
        self.assertTrue(done['summary']['along_coil_view']['available'])
        self.assertNotIn('broken', json.dumps(done))
        _, page = self.client.request('GET', f'/api/runs/{out["id"]}/report.html')
        self.assertIn(b'This part could not be drawn: Output and drive energy', page)

    def test_item1_no_key_is_added_when_every_part_is_drawn(self):
        st, out = self.client.json('POST', '/api/runs', {
            'preset': 'foil_mill', 'answers': {
                'way_in': 'setup', 'values': {'product': 'battery_collector_foil'}}})
        done, _ = self.wait(out['id'])
        self.assertNotIn('failed_parts', done['summary'])


# ---------------------------------------------------------------- 2: a slip of the unit
SLIPS = (('exit_gauge', 0.018, 'Exit gauge of the pass where the bands show: 0.018 µm is thinner '
          'than any foil. Did you mean 0.018 mm (18 µm)?'),
         ('strip_width', 1.2, 'Strip width: 1.2 mm is narrower than any rolled strip. Did you mean '
          '1.2 m (1200 mm)?'),
         ('wr_diameter', 0.27, 'Work-roll diameter: 0.27 mm is smaller than any roll of a strip '
          'mill. Did you mean 0.27 m (270 mm)?'),
         ('entry_coil_diameter', 1.4, 'Entry coil diameter: 1.4 mm is smaller than any coil or '
          'spool. Did you mean 1.4 m (1400 mm)?'),
         ('exit_speed', 9000, 'Exit speed: 9000 m/min is faster than any mill runs. Check the '
          'unit, then enter 0.1 to 5000 m/min.'),
         ('entry_tension', 35000, 'Entry tension (stress): 35000 MPa is more than rolled aluminium '
          'strip carries. Did you mean 35000 kPa (35 MPa)?'),
         ('ml_max_force', 6, 'Largest rolling force of the mill: 6 kN is less than any strip mill '
          'presses. Did you mean 6 MN (6000 kN)?'),
         ('coolant_temperature', 313.15, 'Coolant temperature: 313.15 °C is hotter than any '
          'rolling oil or coolant is supplied. Did you mean 313.15 K (40 °C)?'))


class Item2UnitSlip(unittest.TestCase):
    def refused(self, qid, value):
        a = answers(**{qid: value})
        a['origins'][qid] = 'estimated'
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(a, PRESETS['foil_mill'])
        return bpl.plain_error(cm.exception)

    def test_item2_each_quantity_is_refused_beside_its_field(self):
        for qid, value, text in SLIPS:
            with self.subTest(qid=qid):
                err = self.refused(qid, value)
                self.assertEqual((err['text'], err['question']), (text, qid))

    def test_item2_set_up_words(self):
        a = answers(way='setup', product='battery_collector_foil', exit_gauge=0.018)
        a['origins']['exit_gauge'] = 'measured'
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(a, PRESETS['foil_mill'])
        err = bpl.plain_error(cm.exception, 'setup')
        self.assertEqual(err['question'], 'exit_gauge')
        self.assertNotIn('bands', err['text'])
        self.assertIn('Did you mean 0.018 mm (18 µm)?', err['text'])

    def test_item2_a_route_row_names_its_pass(self):
        row = {'label': 'F1', 'entry_thickness_m': 60, 'exit_thickness_m': 0.03,
               'mean_flow_stress_pa': 200, 'friction_coefficient': 0.03, 'entry_tension_pa': 30,
               'exit_tension_pa': 35, 'exit_speed_m_s': 600}
        err = self.refused('route', [dict(row, label='P0', exit_thickness_m=40), row])
        self.assertEqual(err['question'], 'route')
        self.assertIn('pass "F1", exit gauge: 0.03 µm is thinner than any foil. '
                      'Did you mean 0.03 mm (30 µm)?', err['text'])

    def test_item2_zero_and_negative_keep_the_engines_words(self):
        self.assertNotIn('thinner than any foil', self.refused('exit_gauge', 0)['text'])
        self.assertNotIn('thinner than any foil', self.refused('exit_gauge', -5)['text'])

    def test_item2_the_bounds_are_data_with_a_reason(self):
        keys = [k for b in plausible.BOUNDS for k in b.keys]
        self.assertEqual(len(keys), len(set(keys)))
        for b in plausible.BOUNDS:
            self.assertLess(b.lo_si, b.hi_si)
            self.assertGreater(b.hi_si / b.lo_si if b.id not in (
                'oil_temperature', 'strip_temperature', 'hall_temperature',
                'roll_bending', 'roll_modulus', 'strip_modulus', 'poisson_ratio') else 1000, 60,
                b.id)
            self.assertTrue('docs/research/' in b.reason or 'ool\'s own' in b.reason
                            or 'stored as a radius' in b.reason, b.id)
            for m in re.findall(r'docs/research/\S+?\.md', b.reason):
                self.assertTrue((ROOT / m).is_file(), m)
            for k in b.keys:
                root, _, name = k.partition('[]')
                q = bpl.QUESTION_BY_KEY.get(root) or next(
                    (x for x in bpl.RECIPE_QUESTIONS if x.key == root), None)
                if q is None:
                    self.assertIn(k, plausible.FILE_ONLY)
                elif name:
                    self.assertIn(name[1:], [f.name for f in q.fields], k)
        self.assertNotRegex(json.dumps([[b.low, b.high] for b in plausible.BOUNDS]),
                            r'pass_|_m\b|SI')

    def test_item2_every_scenario_example_and_fixture_case_is_inside(self):
        files = sorted((ROOT / 'scenarios').glob('*.json')) + sorted(
            (ROOT / 'tests').rglob('*.json'))
        n = 0
        for path in files:
            case = json.loads(path.read_text(encoding='utf-8'))
            if isinstance(case, dict) and 'pass' in case and 'schedule' in case:
                with self.subTest(path=path.name):
                    bpl.check_plausible_case(case)
                    n += 1
        self.assertGreaterEqual(n, 10)
        for p in PRESETS.values():
            bpl.check_plausible_case(p['case'])
            bpl.case_from_answers(bpl.answers_from_case(p['case']), p)
        for mill in bsurvey_mills.MACHINES.values():
            bpl.check_plausible_case(mill)

    def test_item2_data_sheet_row_refused_with_the_same_words(self):
        for qid, value, text in SLIPS:
            with self.subTest(qid=qid):
                out = self.sheet({qid: str(value)})
                row = next(r for r in out['look'] if r['id'] == qid)
                self.assertEqual((row['status'], row['reason']), ('out_of_range', text))

    def sheet(self, values, way='causes'):
        pre = PRESETS['foil_mill']
        made = bs.make(way, pre)
        rows = [{'id': 'sheet_format', 'value': bs.FORMAT}] + [
            {'id': k, 'value': v} for k, v in values.items()]
        self.assertTrue(made)
        return bs.judge({'rows': rows, 'form': 'json'}, answers(way=way), pre, way)

    def test_item2_data_sheet_thickness_in_mm(self):
        out = self.sheet({'exit_gauge': '0.012'})
        self.assertIn('Did you mean 0.012 mm (12 µm)?', out['look'][0]['reason'])
        self.assertFalse(out['accepted'])


class Item2App(ServerCase):
    def test_item2_the_check_and_a_case_file(self):
        body = {'preset': 'foil_mill', 'answers': {
            'way_in': 'causes', 'values': {'exit_gauge': 0.018},
            'origins': {'exit_gauge': 'estimated'}}}
        for path in ('/api/case/check', '/api/runs'):
            st, out = self.client.json('POST', path, body)
            self.assertEqual((st, out['error']['question']), (400, 'exit_gauge'), out)
        case = copy.deepcopy(PRESETS['foil_mill']['case'])
        case['pass']['exit_thickness_m'] = 1.2e-8
        for path in ('/api/case/check', '/api/runs'):
            st, out = self.client.json('POST', path, {
                'preset': 'case_file', 'case_file': case, 'answers': {'values': {}}})
            self.assertEqual(st, 400)
            self.assertEqual(out['error']['text'],
                             'Not opened: Exit gauge of the pass where the '
                             'bands show: the file holds 0.000000012 m (0.012 µm), thinner than '
                             'any foil. The file must hold 0.000001 to 0.015 m.')
        # a value the form has no question for
        case = copy.deepcopy(PRESETS['foil_mill']['case'])
        case['pass'].update(measured_roll_force_n=2350.0, measured_provenance='log')
        st, out = self.client.json('POST', '/api/case/check', {
            'preset': 'case_file', 'case_file': case, 'answers': {'values': {}}})
        self.assertEqual(st, 400)
        self.assertIn('Roll force (measured): the file holds 2350 N (2.35 kN), less than any strip mill '
                      'presses. The file must hold 10000 to 100000000 N.', out['error']['text'])


# ------------------------------------------ 3: "rolled doubled?" unanswered on the last pass
class Item3Doubled(unittest.TestCase):
    PRODUCT = 'battery_collector_foil'

    def notices(self, way='setup', **values):
        a = answers(way=way, product=self.PRODUCT, **values)
        return [n for n in bpl.reconcile_answers(a, PRESETS['foil_mill'])[1]
                if n['question'] == 'doubled']

    def test_item3_the_form_names_the_question_before_the_run(self):
        self.assertEqual(self.notices(doubled=None), [{
            'question': 'doubled', 'kind': 'check',
            'text': 'Say whether the last pass is rolled doubled: without it the last pass is '
                    'not checked.'}])
        self.assertEqual(self.notices(doubled=False), [])
        self.assertEqual(self.notices(doubled=True), [])
        self.assertEqual(self.notices(way='causes', doubled=None), [])

    def result(self):
        """The committed set-up result as the engine returns it with the question unanswered
        (``test_setup_check.test_either_gives_not_known``: every row of the last pass)."""
        r = dict(stored('along-coil-demo'), path='setup')
        sc = r['setup_check']
        sc['route'].update(last_pass_doubled='not_known', last_pass_doubled_from='catalogue')
        last = sc['passes'][-1]
        for row in last['rows']:
            row.update(status_if_single=row['status'], sentence_if_single=row['sentence'],
                       status='NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED')
        last['weakest'] = None
        return r

    def test_item3_the_result_says_it_first(self):
        r = self.result()
        v = bpl.plain_summary(r)['setup_view']
        last = v['passes'][-1]
        why = 'whether it is rolled doubled is not answered'
        self.assertEqual(last['not_checked'], why)
        self.assertIsNone(last['closest'])
        self.assertTrue(v['route']['line'].startswith(
            f'{len(v["passes"]) - 1} passes checked, 1 not checked'), v['route']['line'])
        self.assertEqual(v['headline']['text'],
                         f'{last["pass_name"]}, the last pass, is not checked: {why}.')
        self.assertIn('not checked. Say whether it is rolled doubled.', v['headline']['short'])
        self.assertTrue(v['doubled_sentence'].startswith(bpl.DOUBLED_NEEDED_TEXT))
        page = brep.render_band_report(r)
        self.assertIn(f'</b>: {why}. Each row says what it would be if the pass is rolled '
                      'single.', page)
        self.assertIn('Whether the last pass is doubled is not known.', page)

    def test_item3_an_answered_route_reads_as_before(self):
        v = bpl.plain_summary(dict(stored('along-coil-demo'), path='setup'))['setup_view']
        self.assertEqual([p['not_checked'] for p in v['passes']], [''] * len(v['passes']))
        self.assertEqual(v['doubled_sentence'], '')


# ------------------------------------------------------------ 6: answers of questions not shown
class Item6HiddenAnswers(unittest.TestCase):
    STRAY = dict(edge_fault_type='cracks', coil_look='loose', wiper_cleaning=True,
                 tracks_speed=True, orientation='transverse', holes_both_sheets=True)

    def test_item6_only_the_kinds_own_answers_enter_the_case(self):
        want = case_of(fault_kind='holes', gone_after_wr_change=True)
        got = case_of(fault_kind='holes', gone_after_wr_change=True, **self.STRAY)
        self.assertEqual(got, want)
        self.assertIn('observations answered by the person: fault_kind, gone_after_wr_change.',
                      got['notes'][-1])
        # and none of them is lost for a kind that asks it
        self.assertEqual(case_of(fault_kind='edge', **self.STRAY)['observation']
                         ['edge_fault_type'], 'cracks')

    def test_item6_history_and_a_dependent_question(self):
        ob = case_of(fault_kind='holes', doubled=True, holes_both_sheets=True)['observation']
        self.assertTrue(ob['holes_same_place_both_sheets'])
        ob = case_of(fault_kind='holes', doubled=False, holes_both_sheets=True)['observation']
        self.assertNotIn('holes_same_place_both_sheets', ob)

    def test_item6_bands_take_no_answer_of_another_kind(self):
        self.assertEqual(case_of(orientation='transverse', edge_fault_type='cracks'),
                         case_of(orientation='transverse'))

    def test_item6_an_example_keeps_nothing_of_the_bands_for_another_kind(self):
        pid = next(p for p in PRESETS if PRESETS[p].get('kind') == 'example'
                   and PRESETS[p]['case']['observation'].get('band_positions_across_width_m'))
        c = case_of(pid, fault_kind='holes')
        self.assertFalse(c['observation']['band_positions_across_width_m'])

    def test_item6_set_up_path(self):
        ok = dict(product='household_foil')
        self.assertEqual(case_of(way='setup', orientation='transverse', fault_kind='holes', **ok),
                         case_of(way='setup', **ok))
        # a question of battery foil answered before the product was changed
        def built(way='setup', for_run=False, **values):
            return band_app.RunStore.build_case(answers('foil_mill', way, **values),
                                                PRESETS['foil_mill'], for_run=for_run)[0]
        asked = [q for q in bpl.SETUP_QUESTIONS
                 if q.show_rule == 'battery_foil' and q.kind == 'number']
        self.assertTrue(asked)
        for q in asked:
            v = bpl.from_si(q.lo_si + 1.0, q.unit)
            for run in (False, True):
                self.assertEqual(built(for_run=run, **{q.id: v}, **ok),
                                 built(for_run=run, **ok), q.id)
            self.assertNotEqual(built(product='battery_collector_foil', **{q.id: v}),
                                built(product='battery_collector_foil'), q.id)
        # a set-up answer left over does not enter a run that finds causes
        self.assertEqual(built('causes', True, ac_thread_speed=20.0), built('causes', True))

    def test_item6_hidden_answers_of_a_worked_example_stay_the_examples(self):
        # answers made of several case keys (the coil's weight) are read back as the form does
        for pid, p in PRESETS.items():
            a = dict(copy.deepcopy(bpl.answers_from_case(p['case'])), way_in='causes')
            got = bpl.shown_answers(a, p)['values']
            for q in bpl.SETUP_ONLY_IDS:
                self.assertEqual(got.get(q), a['values'].get(q), (pid, q))

    def test_item6_the_answers_given_are_not_changed(self):
        a = answers(fault_kind='holes', **self.STRAY)
        before = copy.deepcopy(a)
        bpl.case_from_answers(a, PRESETS['foil_mill'])
        self.assertEqual(a, before)


# ----------------------------------------------------------------------- 7: holes, single sheet
class Item7Holes(unittest.TestCase):
    def rows(self, **values):
        v = bf.evaluate(case_of(fault_kind='holes', **values))
        return {r['id']: r for r in v['rows']}

    def test_item7_not_doubled_speaks_against(self):
        r = self.rows(doubled=False, particle_at_hole=False)['matt_valley']
        self.assertEqual(r['standing'], 'does_not_fit')
        self.assertIn('by definition', r['note'])

    def test_item7_doubled_counts_only_beside_another_answer(self):
        for rid, other in (('matt_valley', dict(particle_at_hole=False)),
                           ('scratch_print', dict(holes_both_sheets=True))):
            self.assertEqual(self.rows(doubled=True)[rid]['standing'], 'open')
            r = self.rows(doubled=True, **other)[rid]
            self.assertEqual((r['standing'], len(r['speaks_for'])), ('fits', 2))

    def test_item7_unanswered_never_speaks_against(self):
        r = self.rows()['matt_valley']
        self.assertEqual((r['standing'], r['speaks_against']), ('open', []))

    def test_item7_the_question_is_asked_with_the_holes(self):
        d = bpl.QUESTION_BY_ID['doubled'].to_dict()
        self.assertEqual((d['step'], d['also_kinds']), ('rolling', ['holes', 'thickness', 'stuck_laps']))
        both = bpl.QUESTION_BY_ID['holes_both_sheets'].to_dict()['fault_order']['holes']
        self.assertLess(d['fault_order']['holes'], both)        # before the one it opens
        others = [q.id for q in bpl.QUESTIONS if 'also_kinds' in q.to_dict()]
        self.assertEqual(others, ['doubled'])


# --------------------------------------------------------------------- 8: whose value it is
class Item8Origin(unittest.TestCase):
    def note(self, case):
        from physicroll import output_energy as oe
        return oe.coil_mass(bd.validate_case(case), [], None)['words']

    def test_item8_the_coil_of_the_output_note(self):
        ok = dict(way='setup', product='household_foil')
        self.assertEqual(self.note(case_of(**ok)),
                         "the typical mill's wound coil, not one you entered")
        self.assertEqual(self.note(case_of(coil_inner=280, coil_outer=1100, **ok)),
                         'the wound coil you entered')
        self.assertIn('one radius', self.note(case_of(coil_outer=1100, **ok)))
        # a case file somebody wrote is that person's own
        self.assertEqual(self.note(json.loads(
            (ROOT / 'scenarios' / 'band_diagnosis_setup_check.json').read_text('utf-8'))),
            'the wound coil you entered')

    def test_item8_computed_lines_name_the_typical_values(self):
        from physicroll import band_width as bw

        def lines(case):
            case = bd.validate_case(case)
            v = bf.evaluate(case, bd._mill(case, (), with_outside_rolls=True),
                            bw.coil_beside_fault(case), bw.spans_beside_fault(case))
            return {r['id']: ' '.join(r['computed']['lines']) for r in v['rows']
                    if r['computed']}
        mine = "the typical mill's"
        spacing = [{'exit_speed_m_s': 600, 'pitch_m': 848}]
        got = lines(case_of(fault_kind='holes', pitch_observations=spacing))['roll_hole']
        self.assertIn(f"from {mine} diameter, not yours", got)
        own = lines(case_of(fault_kind='holes', pitch_observations=spacing,
                            wr_diameter=270.5))['roll_hole']
        self.assertRegex(own, r'the work roll \(849\.8 mm without forward slip, 0\.2 % off\)')
        seen = set()
        for kind in ('edge', 'coil', 'wrinkle'):
            for rid, line in lines(case_of(fault_kind=kind)).items():
                self.assertIn(f"from {mine} values, not yours.", line, rid)
                seen.add(rid)
        self.assertTrue(seen)

    def test_item8_a_case_without_the_apps_note_names_no_origin(self):
        from physicroll import value_origin as vo
        self.assertEqual(vo.sentence({'notes': []}, [('the coil', ('a.b',))]), '')


# ---------------------------------------------------------------------------- 9: the edge trim
class Item9Trim(unittest.TestCase):
    def test_item9_the_line_reads_the_answer(self):
        route = [dict(label=None, entry_thickness_m=60, exit_thickness_m=30, entry_tension_pa=30,
                      exit_tension_pa=35, exit_speed_m_s=500, mean_flow_stress_pa=150,
                      friction_coefficient=0.03, measured_roll_force_n=None)]
        for v, words in ((True, 'You answered that the edge was trimmed since the last anneal'),
                         (False, 'the edge was not trimmed since the last anneal'),
                         (None, 'is not answered')):
            c = case_of(fault_kind='edge', edge_trimmed=v, route=route, exit_gauge=20)
            line = bf.route_reduction(c)['lines'][0]
            self.assertIn(words, line)
            self.assertNotIn('not in the case', line)


# ------------------------------------------------------------------------- 10: which coil turns
class Item10Coil(unittest.TestCase):
    def case(self, pitch_m, unwind):
        c = case_of(fault_kind='thickness')
        c['notes'] = []
        c['observation']['pitch_observations'] = [{'exit_speed_m_s': 5.0, 'pitch_m': pitch_m}]
        c['kinematics']['entry_coil_diameter_m'] = unwind
        c.pop('foil_gauge_control', None)
        return bd.validate_case(c)

    def test_item10_the_unwind_coil_first_then_the_rewind_coil_as_ours(self):
        c = self.case(1.0, 1.0)
        ratio = c['pass']['entry_thickness_m'] / c['pass']['exit_thickness_m']
        c['kinematics']['entry_coil_diameter_m'] = 0.8 / ratio
        c['observation']['pitch_observations'][0]['pitch_m'] = 0.8 * 3.14159
        line = bf.coil_pitch(c)['lines'][0]
        self.assertLess(line.index('the unwind coil'), line.index('the rewind coil'))
        self.assertTrue(line.endswith(bf.REWIND_IS_OURS))

    def test_item10_says_that_the_unwind_coil_is_missing(self):
        line = bf.coil_pitch(self.case(2.6704, None))['lines'][0]
        self.assertIn('the rewind coil', line)
        self.assertTrue(line.endswith(bf.NO_UNWIND))


# --------------------------------------------------------------------- 11: the oil window
class Item11OilWindow(unittest.TestCase):
    def test_item11_only_where_its_source_applies(self):
        from physicroll import band_products as bprod
        from physicroll import band_thermal as bt
        cited = {p.id for p in bprod.products()
                 if {'BF-S12', 'BF-S13', 'BF-S16'} & set(re.findall(
                     r'BF-S\d+', str(p.rolls_and_oil)))}
        self.assertEqual(cited, set(bt.OIL_WINDOW_PRODUCTS))
        for pid in ('battery_collector_foil', 'household_foil', None):
            text = ' '.join(bt.thermal_measurements(
                {'material': {'product': pid}, 'pass': {'exit_thickness_m': 14e-6}}))
            self.assertIn('oil supply temperature', text)
            self.assertEqual('38-45 C' in text, pid == 'battery_collector_foil', pid)

    def test_item11_the_report_gives_source_and_read_level(self):
        html = brep.render_band_report(stored('battery-foil-demo'))
        self.assertIn('Sources (read as): PT-T1 EX; PT-T6 EX; PT-T3 ', html)


# ------------------------------------------------------------------- 12: names of runs, passes
class Item12Names(unittest.TestCase):
    def test_item12_unnamed_passes_keep_their_number(self):
        for lab, want in (('pass 2', 'pass 2'), ('Pass 11 finishing', 'Pass 11'),
                          ('F2 finishing', 'F2'), ('pass', 'pass'), ('', ''),
                          ('case pass', 'case')):
            self.assertEqual(brep._sc_short_label(lab), want)

    META = {'created': '2026-12-22T13:42:52+00:00', 'exit_thickness_m': 1.2e-5,
            'way_in': 'causes', 'name': 'default foil mill'}

    def test_item12_an_unnamed_run(self):
        self.assertRegex(bpl.run_name(dict(self.META, fault_kind='holes')),
                         r'^Causes: holes, 12 µm, 2[123] Dec 2026 \d\d:\d\d$')
        self.assertTrue(bpl.run_name(self.META).startswith('Causes: bands, '))
        a = dict(answers(way='setup', product='household_foil'), name='')
        case = bpl.case_from_answers(a, PRESETS['foil_mill'])          # the path's own name
        got = bpl.run_name(dict(self.META, way_in='setup', name=case['name'],
                                product='household_foil'))
        self.assertRegex(got, '^' + re.escape(case['name']) + r', 12 µm, 2[123] Dec 2026 \d')
        self.assertTrue(bpl.run_name(dict(self.META, name='default foil mill (what-if)'))
                        .endswith(' (what-if)'))

    def test_item12_a_named_run_is_left_alone(self):
        self.assertIsNone(bpl.run_name(dict(self.META, name='Coil 4711')))
        self.assertIsNone(bpl.run_name(dict(self.META, name='Set-up check, my own')))


class Item12App(ServerCase):
    def test_item12_the_list_and_the_stored_record(self):
        a = answers(fault_kind='holes', edge_fault_type='cracks')
        st, out = self.client.json('POST', '/api/runs', {'preset': 'foil_mill', 'answers': a,
                                                         'profile': 'quick'})
        self.assertEqual(st, 202, out)
        rid = out['id']
        folder = self.tmp / rid
        for _ in range(600):
            run = self.client.json('GET', f'/api/runs/{rid}')[1]['run']
            if run['status'] not in ('queued', 'running'):
                break
            time.sleep(0.05)
        self.assertTrue(run['name'].startswith('Causes: holes, '), run['name'])
        meta = json.loads((folder / 'meta.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['name'], 'default foil mill')
        self.assertNotIn('stored_name', meta)
        st, ro = self.client.json('GET', f'/api/runs/{rid}/reopen')
        self.assertEqual(ro['name'], run['name'])
        # item 6 through the server: the stray answer is not stored
        vals = json.loads((folder / 'answers.json').read_text('utf-8'))['answers']['values']
        self.assertIsNone(vals['edge_fault_type'])
        self.assertEqual(vals['fault_kind'], 'holes')


# --------------------------------------------------------------- 13: words follow the columns
class Item13Spacing(unittest.TestCase):
    def test_item13_speed_then_spacing(self):
        q = bpl.QUESTION_BY_ID['pitch_observations']
        self.assertEqual([f.name for f in q.fields], ['exit_speed_m_s', 'pitch_m'])
        for w in [q.wording] + [x[1] for x in q.kind_words]:
            self.assertLess(w.index('speed'), re.search('how (far|long)', w).start(), w)


if __name__ == '__main__':
    unittest.main()
