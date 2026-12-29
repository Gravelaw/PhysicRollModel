"""SPEC30 package 11: "Between the passes", the coil run and the rolls the strip turns, on the
set-up path of the band app (no engine run).

The inputs: the fold "Between the passes" (one list, the wait before each route pass after the
first), a stop and the coil weight under "How a coil is run", the rolls the strip turns under
"The reel drives"; all set-up only, so the cause-finding path keeps its counts. Answers -> case ->
answers for every new question; a blank answer leaves every starting point's case as it was; the
wait rows follow the route; the refusals in plain words; the data sheet. The result: from the
engine-made fixture of ``tests/fixtures/between_passes`` (the along-coil worked example with two
waits, a stop, a weighed coil and a roll the strip turns), the part "Between the passes" (chart
points equal the block's numbers, every temperature in °C, the published lines only for a battery
product), the fire row read after the waits, the along-coil lines; and the summary's revision.
"""
import copy
import gzip
import json
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from physicroll import between_passes as bpw

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests' / 'fixtures' / 'between_passes' / 'waits-and-stop.result.json.gz'
PRESETS = {p['id']: p for p in bpl.presets(band_app.load_worked_examples(ROOT / 'scenarios'))}
NEW_IDS = ('bp_waits', 'ac_coil_mass', 'ac_standstill', 'ac_standstill_coolant', 'idle_rolls')
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
ROLL = {'name': 'deflector roll', 'side': 'exit', 'diameter_m': 250, 'mass_kg': 82,
        'form': 'thin_shell', 'wall_m': None, 'inertia_kg_m2': None, 'drag_torque_n_m': None}
_CACHE = {}


def fixture():
    if 'r' not in _CACHE:
        with gzip.open(FIXTURE, 'rt', encoding='utf-8') as f:
            _CACHE['r'] = json.load(f)
        _CACHE['s'] = bpl.setup_summary(copy.deepcopy(_CACHE['r']))
    return copy.deepcopy(_CACHE['r']), _CACHE['s']


def along(way='setup'):
    p = PRESETS['example_along_coil']
    a = bpl.answers_from_case(p['case'])
    a['way_in'] = way
    return a, p


def entered(a):
    """The package's answers on the along-coil example (as the fixture enters them)."""
    v = a['values']
    v['bp_waits'] = [{'pass': r['label'], 'wait_before_s': {F1: 4, F2: 4}.get(r['label'])}
                     for r in bpl.bp_route(PRESETS['example_along_coil']['case'])]
    v.update(ac_roll_start='after_standstill', ac_standstill=60, ac_standstill_coolant='off',
             ac_coil_mass=2270, idle_rolls=[dict(ROLL)])
    return a


def texts(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('key', 'label', 'pass', 'question', 'id', 'chart_id', 'pass_id', 'kind',
                     'status', 'exactness', 'unit', 'colour', 'dash', 'shape', 'fill', 'at'):
                continue
            yield from texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v)
    elif isinstance(obj, str):
        yield obj


class Counts(unittest.TestCase):
    def test_cause_path_counts_unchanged(self):
        setup_only = set(bpl.SETUP_ONLY_IDS)
        for q in NEW_IDS:
            self.assertIn(q, setup_only, q)
            self.assertFalse(bpl.QUESTION_BY_ID[q].ask_first, q)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        # SPEC30 package 12 added the header's feed to "The spray nozzles" (both ways in):
        # 225 -> 227 and 140 -> 142; this package's questions are still not among them
        # issue 95 then added the four history questions to step 1: 31 -> 35
        # and three ironing-roll questions to "The coil": 227 -> 230 mill questions, 142 -> 145;
        # its rank 2 the kind of fault and seven questions of holes and edge faults: 35 -> 43;
        # its rank 6 ten questions of the coil, thickness and scratches: 43 -> 53;
        # its rank 8 thirteen of spots, wrinkles, the matt side and after annealing: 53 -> 66
        # issue 101 seven of line marks, bright spots and laps that stick: 66 -> 73
        # issue 95 rank 4 the flatness target and its edge value: 230 -> 232, 145 -> 147
        # the mill modulus of the whole stand beside the housing stiffness: 232 -> 233
        self.assertEqual(counts, {'see': 73, 'rolling': 44, 'mill': 233})
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), 29)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), 147)

    def test_folds_and_sub_heading(self):
        ids = [g[0] for g in bpl.SETUP_MILL_FOLDS]
        self.assertEqual(ids, ['coil_run', 'between_passes', 'reel_drives', 'speed_law'])
        fold = dict((g[0], g) for g in bpl.SETUP_MILL_FOLDS)
        self.assertEqual(fold['between_passes'][3], ('bp_waits',))
        self.assertIn('idle_rolls', fold['reel_drives'][3])
        self.assertIn(('Rolls the strip turns', ('idle_rolls',)),
                      bpl.SETUP_MILL_SUBHEADINGS['reel_drives'])
        self.assertEqual(fold['coil_run'][3][-4:], ('ac_coil_mass', 'ac_roll_start',
                                                     'ac_standstill', 'ac_standstill_coolant'))
        # the page registers the fold line of the new fold
        self.assertIn("'between_passes'", assets.APP_JS[assets.APP_JS.index(
            "['coil_run', 'between_passes'"):][:60])

    def test_short_help_texts(self):
        for qid in NEW_IDS:
            q = bpl.QUESTION_BY_ID[qid]
            n = len(re.findall(r'[.!?](\s|$)', q.full_help))
            self.assertLessEqual(n, 2, qid)
        for f in bpl.QUESTION_BY_ID['idle_rolls'].fields:
            self.assertLessEqual(len(f.hint.split()), 40)


class AnswersAndCase(unittest.TestCase):
    def test_blank_is_the_case_of_before(self):
        """A blank answer of every new question gives exactly the case the answers gave without
        the questions (every starting point, both ways in; checked against the code before the
        package by hand, see the hand back)."""
        for pid, p in PRESETS.items():
            for way in ('causes', 'setup'):
                a = bpl.answers_from_case(p['case'])
                a['way_in'] = way
                if pid == 'example_machine_today':
                    # SPEC30 package 13: the one starting point that enters them (its round
                    # trip is tests/test_band_app_machine_today.py)
                    self.assertTrue(all(a['values'][q] is not None for q in
                                        ('bp_waits', 'ac_standstill', 'ac_standstill_coolant',
                                         'ac_coil_mass', 'idle_rolls')), (pid, way))
                    continue
                for q in NEW_IDS:
                    self.assertIsNone(a['values'][q], (pid, q))
                b = copy.deepcopy(a)
                for q in NEW_IDS:
                    del b['values'][q]
                try:
                    c1 = bpl.case_from_answers(a, p)
                except ValueError as exc:
                    with self.assertRaises(ValueError) as cm:
                        bpl.case_from_answers(b, p)
                    self.assertEqual(str(cm.exception), str(exc))
                    continue
                c2 = bpl.case_from_answers(b, p)
                self.assertEqual(json.dumps(c1), json.dumps(c2), (pid, way))
                sc_ = c1.get('setup_check') or {}
                self.assertNotIn('between_passes', sc_, (pid, way))
                for k in ('standstill_s', 'coolant_during_standstill', 'idle_rolls', 'packing',
                          bpl.COIL_MASS_KEY):
                    self.assertNotIn(k, sc_.get('along_coil') or {}, (pid, way, k))

    def test_round_trip_every_new_question(self):
        a, p = along()
        a = entered(a)
        c = bpl.case_from_answers(a, p)
        sc_ = c['setup_check']
        self.assertEqual(sc_['between_passes'], {'wait_before_s': {F1: 4 * 3600.0,
                                                                   F2: 4 * 3600.0},
                                                 'provenance': 'entered in the band app'})
        ac = sc_['along_coil']
        self.assertEqual((ac['roll_start'], ac['standstill_s'], ac['coolant_during_standstill']),
                         ('after_standstill', 3600.0, 'off'))
        self.assertEqual(ac['packing'], {'weighed_coil': {'mass_kg': 2270.0,
                                                          'outer_diameter_m': 1.0,
                                                          'inner_diameter_m': 0.3},
                                         'provenance': 'entered in the band app'})
        self.assertEqual(ac['idle_rolls'], {'rolls': [{'name': 'deflector roll', 'side': 'exit',
                                                       'diameter_m': 0.25, 'mass_kg': 82.0,
                                                       'form': 'thin_shell'}],
                                            'provenance': 'entered in the band app'})
        self.assertNotIn(bpl.COIL_MASS_KEY, ac)
        back = bpl.answers_from_case(c)
        for q in NEW_IDS + ('ac_roll_start',):
            self.assertEqual(back['values'][q], a['values'][q], q)
        back['way_in'] = 'setup'
        self.assertEqual(bpl.case_from_answers(back, bpl.file_preset(c))['setup_check'], sc_)
        self.assertEqual(bpl.case_from_answers(back, p)['setup_check'], sc_)

    def test_an_opened_record_keeps_its_provenance(self):
        a, p = along()
        c = bpl.case_from_answers(entered(a), p)
        c['setup_check']['between_passes']['provenance'] = 'the production log'
        c['setup_check']['along_coil']['idle_rolls']['provenance'] = 'roll drawing 12'
        back = bpl.answers_from_case(c)
        back['way_in'] = 'setup'
        c2 = bpl.case_from_answers(back, bpl.file_preset(c))
        self.assertEqual(c2['setup_check']['between_passes']['provenance'], 'the production log')
        self.assertEqual(c2['setup_check']['along_coil']['idle_rolls']['provenance'],
                         'roll drawing 12')

    def test_a_case_file_packing_factor_is_kept(self):
        a, p = along()
        c = bpl.case_from_answers(a, p)
        c['setup_check']['along_coil']['packing'] = {'packing_factor': 0.95,
                                                     'provenance': 'a case file'}
        back = bpl.answers_from_case(c)
        self.assertIsNone(back['values']['ac_coil_mass'])
        back['way_in'] = 'setup'
        c2 = bpl.case_from_answers(back, bpl.file_preset(c))
        self.assertEqual(c2['setup_check']['along_coil']['packing']['packing_factor'], 0.95)
        # an emptied coil weight drops a weighed coil of the starting point
        c3 = bpl.case_from_answers(entered(along()[0]), p)
        back = bpl.answers_from_case(c3)
        back['values']['ac_coil_mass'] = None
        back['way_in'] = 'setup'
        self.assertNotIn('packing', bpl.case_from_answers(back, bpl.file_preset(c3))
                         ['setup_check']['along_coil'])

    def test_stop_keys_only_after_a_stop(self):
        a, p = along()
        a = entered(a)
        a['values']['ac_roll_start'] = 'steady'           # the stop's answers stay in the form
        ac = bpl.case_from_answers(a, p)['setup_check']['along_coil']
        self.assertNotIn('standstill_s', ac)
        self.assertNotIn('coolant_during_standstill', ac)

    def test_the_waits_follow_the_route(self):
        a, p = along()
        a = entered(a)
        a['values']['bp_waits'] = list(reversed(a['values']['bp_waits']))
        fixed, notices = bpl.reconcile_answers(a, p)
        self.assertEqual([r['pass'] for r in fixed['values']['bp_waits']],
                         [r['label'] for r in bpl.bp_route(p['case'])])
        self.assertEqual(notices, [])
        # the route shortened to S1 .. F1: the wait before F2 is dropped with a notice
        route = [r for r in a['values']['route'] if r['label'] != F2]
        a['values']['route'] = route
        a['origins']['route'] = 'measured'
        a['values']['ac_passes'] = 'last_checked'          # F2 was the pass followed
        fixed, notices = bpl.reconcile_answers(a, p)
        self.assertNotIn(F2, [r['pass'] for r in fixed['values']['bp_waits']])
        self.assertEqual([n['question'] for n in notices if n['question'] == 'bp_waits'],
                         ['bp_waits'])
        n = next(n for n in notices if n['question'] == 'bp_waits')
        self.assertEqual(n['text'], 'The wait before F2 was dropped: the route no longer has '
                                    'that pass.')

    def test_refusals_in_plain_words(self):
        def refused(change, question, words):
            a, p = along()
            a = entered(a)
            change(a['values'])
            with self.assertRaises(bpl.AnswerError) as cm:
                bpl.case_from_answers(a, p)
            self.assertEqual(cm.exception.question, question)
            self.assertIn(words, str(cm.exception))
            for w in ('setup_check', '_m', 'None'):
                self.assertNotIn(w, str(cm.exception))
        refused(lambda v: v['idle_rolls'][0].update(inertia_kg_m2=1.0), 'idle_rolls',
                'both the inertia and the mass are given. Keep the inertia, or the mass with its '
                'construction.')
        refused(lambda v: v['idle_rolls'][0].update(mass_kg=None, form=None), 'idle_rolls',
                'its inertia is missing. Enter it, or the mass and the construction.')
        refused(lambda v: v['idle_rolls'][0].update(form='tube'), 'idle_rolls',
                'the wall of this tube is missing. Enter its wall thickness.')
        refused(lambda v: v['idle_rolls'][0].update(form=None), 'idle_rolls',
                'the mass or the construction is missing. Enter both.')
        refused(lambda v: v.update(ac_standstill_coolant=None), 'ac_standstill_coolant',
                'To start after a stop, also answer: Did the sprays run during the stop.')
        refused(lambda v: v.update(ac_coil_mass=5000), 'ac_coil_mass',
                'is more than a solid coil of this size weighs')
        refused(lambda v: v.update(ac_coil_mass=500), 'ac_coil_mass', '% metal, which is too low. Check')
        refused(lambda v: v.update(ac_entry_coil=None), 'ac_entry_coil',
                'To use the coil weight, also answer: Entry coil diameter.')
        refused(lambda v: v['bp_waits'][3].update(wait_before_s=3000), 'bp_waits',
                'The wait before F2: 3000 h is too high. Enter 0 to 2777 h.')

    def test_input_model(self):
        a, p = along()
        c = bpl.case_from_answers(entered(a), p)
        m = bpl.setup_input_model(c)
        self.assertEqual(m['between_passes'], {'filled': True, 'summary': '2 waits entered'})
        self.assertEqual([r['name'] for r in m['bp_route']], ['S2', 'S3', 'F1', 'F2'])
        self.assertEqual(m['packing_share']['words'], '98 % of a solid coil.')
        self.assertEqual(m['packing_share']['answer'], 2270)
        m0 = bpl.setup_input_model(PRESETS['example_along_coil']['case'])
        self.assertFalse(m0['between_passes']['filled'])
        self.assertIsNone(m0['packing_share'])

    def test_data_sheet_round_trip(self):
        """The new fold and questions are in the sheet with no code of their own; the waits are
        one entry per route pass after the first, its pass written in."""
        a, p = along()
        a = entered(a)
        want = band_app.RunStore.build_case(copy.deepcopy(a), p)[0]
        sheet = bs.make('setup', p, 'battery_collector_foil',
                        [g for g, _ in bs.group_choices('setup')], a)
        rows = {r['id']: r for r in sheet['rows']}
        for q in NEW_IDS:
            self.assertIn(q, rows)
        self.assertEqual([x['pass'] for x in rows['bp_waits']['values']],
                         [r['label'] for r in bpl.bp_route(p['case'])])
        base = copy.deepcopy(a)
        for q in NEW_IDS + ('ac_roll_start',):
            base['values'][q] = None
        for q in NEW_IDS + ('ac_roll_start',):
            r = rows[q]
            v = a['values'][q]
            if r['kind'] == 'list':
                r['values'] = [dict(x) for x in v]
                r['items'] = len(v)
            else:
                r['value'] = v
        for form, data in (('xlsx', bs.to_xlsx(sheet)), ('json', bs.to_json(sheet))):
            with self.subTest(form=form):
                rv = bs.judge(bs.read(data), base, p, 'setup')
                self.assertEqual(rv['look'], [])
                got = bs.apply(base, rv, 'setup')
                for q in NEW_IDS:
                    self.assertEqual(got['values'][q], a['values'][q], q)
                self.assertEqual(band_app.RunStore.build_case(got, p)[0]['setup_check'],
                                 want['setup_check'])


class ResultPart(unittest.TestCase):
    def test_sentence_and_basis(self):
        _, s = fixture()
        v = s['between_passes_view']
        self.assertTrue(v['available'])
        self.assertEqual(v['sentence'], 'F2 enters at 59 °C after 4 h and leaves at 85 °C: '
                                        'within the published 75 °C going in, above the '
                                        'published 80 °C coming out.')
        self.assertIn('not compared with a mill', v['how_to_read'])
        self.assertIn(bpw.EXACT_WORDS, v['how'])
        self.assertIn('Published practice: at least 10 h of natural cooling before the final '
                      'pass (from an excerpt).', v['how'])

    def test_chart_points_are_the_blocks_numbers(self):
        r, s = fixture()
        blk = r['setup_check']['between_passes']
        c = s['between_passes_view']['chart']
        self.assertEqual(c['kind'], 'between_passes')
        self.assertIn(c['kind'], bpl.CHART_KINDS)
        pts = [q for q in c['series'][0]['points'] if q['y'] is not None]
        want = []
        for e in blk['passes']:
            want.append(bpl.r6(e['entry_temperature_k'] - 273.15))
            if e['exit_temperature_k'] is not None:
                want.append(bpl.r6(e['exit_temperature_k'] - 273.15))
        self.assertEqual([q['y'] for q in pts], want)
        for q in pts:
            self.assertIn('°C', q['tip'])
            self.assertNotRegex(q['tip'], r'\d K\b')
        line = c['series'][1]['line']
        chained = [e for e in blk['passes'] if e['source'] == 'chain']
        ends = [y for x, y in line if y is not None]
        self.assertEqual(len(ends), 2 * len(chained))
        for e in chained:
            self.assertIn(bpl.r6(e['entry_temperature_k'] - 273.15), ends)
        refs = {x['id']: x['value'] for x in c['references']}
        lim = {x['limit']: x['limit_k'] for x in blk['limits']}
        self.assertEqual(refs, {k: bpl.r6(lim[k] - 273.15) for k in bpl.BP_LIMIT_IDS})
        self.assertEqual([t['label'] for t in c['x_axis']['ticks']],
                         [e['pass_name'] for e in blk['passes']])

    def test_limit_lines_only_for_a_battery_product(self):
        r, _ = fixture()
        blk = r['setup_check']['between_passes']
        blk['limits'] = []
        blk.pop('reference', None)
        v = bpl.between_passes_view(r)
        self.assertEqual(v['chart']['references'], [])
        self.assertEqual(v['sentence'], 'F2 enters at 59 °C after 4 h and leaves at 85 °C.')

    def test_other_statuses(self):
        r, _ = fixture()
        r['setup_check']['between_passes'] = dict(
            status='NOT_COMPUTED_NEEDS_INPUT', passes=[],
            missing=[{'key': 'width_model.coil_thermal.interlayer_gap_m',
                      'name': 'the gap between the laps'}])
        v = bpl.between_passes_view(r)
        self.assertEqual(v['sentence'], 'The waits are not used: the tool needs the gap between '
                                        'the laps. Every pass enters at the strip temperature '
                                        'you entered.')
        self.assertEqual(v['needs'], [{'question': 'coil_gap',
                                       'wording': bpl.QUESTION_BY_ID['coil_gap'].wording}])
        self.assertIsNone(v['chart'])
        r['setup_check']['between_passes'] = {'status': 'NOT_APPLIED_TO_THE_PROPOSAL'}
        self.assertEqual(bpl.between_passes_view(r)['sentence'], bpw.PROPOSAL_WORDS)
        r['setup_check']['between_passes'] = {'status': 'FAILED', 'error': 'x: boom'}
        self.assertNotIn('boom', bpl.between_passes_view(r)['sentence'])
        del r['setup_check']['between_passes']
        self.assertEqual(bpl.between_passes_view(r), {'available': False})

    def test_table(self):
        r, s = fixture()
        t = s['between_passes_view']['table']
        self.assertEqual(t['head'], ['Pass', 'Wait before it', 'Enters at', 'Hottest point',
                                     'Leaves at', 'Enters'])
        self.assertEqual([x['kind'] for x in t['items']],
                         [e['source'] for e in r['setup_check']['between_passes']['passes']])
        self.assertEqual(t['rows'][-1], ['F2', '4 h', '59 °C', '61.9 °C', '85 °C',
                                         'after a wait'])
        e = dict(r['setup_check']['between_passes']['passes'][-1], wait_s=0.0)
        self.assertEqual(bpl._bp_wait(e), '0 (straight on)')
        self.assertEqual(bpl._bp_wait(dict(e, wait_s=None)), 'none')
        self.assertIn('between_passes', next(c for c in bpl.RESULT_CONTROLS
                                             if c['id'] == 'filter_status')['tables'])
        self.assertIn('between_passes', next(c for c in bpl.RESULT_CONTROLS
                                             if c['id'] == 'csv')['tables'])
        for cid in ('readout', 'export_png', 'export_svg', 'export_csv'):
            self.assertIn('between_passes', next(c for c in bpl.RESULT_CONTROLS
                                                 if c['id'] == cid)['charts'])

    def test_fire_row_after_the_waits(self):
        r, s = fixture()
        rows = [x for p in s['setup_view']['passes'] for g in p['groups'] for x in g['rows']
                if x['class_id'] == 'fire']
        waited = [x for x in rows if x.get('with_waits')]
        self.assertEqual([x['pass_id'] for x in waited], ['F1', 'F2'])
        f2 = waited[-1]
        self.assertEqual(f2['value'], '85 °C')
        self.assertTrue(f2['tip'].endswith('; after the waits you entered'))
        self.assertEqual(f2['with_waits']['tip'], 'After the waits you entered; 66.1 °C at the '
                                                  'entry temperature you entered.')
        for x in rows:
            if not x.get('with_waits'):
                self.assertNotIn('waits', x['tip'])

    def test_along_coil_lines(self):
        _, s = fixture()
        lines = {ln['id']: ln for ln in s['along_coil_view']['passes'][0]['lines']}
        self.assertEqual(list(lines)[:4], ['timeline', 'speed_states', 'reels', 'idle_rolls'])
        self.assertTrue(lines['timeline']['fact'].endswith(
            '; coil packed at 98 % of solid (from the weighed coil)'))
        self.assertTrue(lines['crown']['fact'].startswith(
            'After a stop of 60 min with the sprays off: '))
        ir = lines['idle_rolls']
        self.assertEqual(ir['title'], 'The rolls the strip turns')
        self.assertEqual(ir['fact'], '41 N less tension at the roll gap while speeding up '
                                     '(4.52 % of the set tension)')
        self.assertNotIn(ir['text'], ir['sentences'])
        lims = ' '.join(s['along_coil_view']['limitations'])
        self.assertNotIn('rho pi', lims)

    def test_recipe_waits_line(self):
        r, _ = fixture()
        self.assertEqual(bpl.recipe_waits_line(r), '')
        r['setup_check']['recipe'] = {'waits_words': bpw.PROPOSAL_WORDS, 'states': {}}
        self.assertEqual(bpl.recipe_waits_line(r), bpw.PROPOSAL_WORDS)
        # the user's route with a recipe record of F2, which enters after a wait
        r['setup_check']['recipe'] = {'states': {F2: {}}}
        self.assertEqual(bpl.recipe_waits_line(r), 'The strip temperatures here are at the '
                         'entry temperature you entered; F2 enters at 59 °C after 4 h (see '
                         '"Between the passes").')

    def test_no_engine_token_and_every_temperature_in_c(self):
        _, s = fixture()
        lines = {ln['id']: ln for ln in s['along_coil_view']['passes'][0]['lines']}
        parts = [s['between_passes_view'],
                 [x.get('with_waits') for p in s['setup_view']['passes'] for g in p['groups']
                  for x in g['rows']],
                 lines['idle_rolls'], lines['timeline']['fact'], lines['crown']['fact']]
        for t in texts(parts):
            low = t.lower()
            self.assertEqual([w for w in bpl.FORBIDDEN if w in low], [], t)
            self.assertNotIn('None', t)
            self.assertNotRegex(t, r'\(\s*\)')
            self.assertNotRegex(t, r'\b[a-z]+_[a-z_]+\b', t)
            self.assertNotRegex(t, r'\d(\.\d+)? K\b(?! (above|below))', t)

    def test_summary_revision_and_schema(self):
        _, s = fixture()
        # revision 7 here; SPEC30 package 12 raised it to 8 (the one-sided part), issue 95 to 9
        # (what changed before it started), its rank 2 to 10 (holes and edge faults)
        self.assertEqual(bpl.SCHEMA_REVISION, 17)
        self.assertEqual(s['schema_revision'], 17)
        self.assertIn("'physicroll.band_plain.v1': 17", assets.APP_JS)
        schema = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                             / 'band-app-summary-v1.schema.json').read_text(encoding='utf-8'))
        self.assertIn('between_passes_view', schema['properties'])


if __name__ == '__main__':
    unittest.main()
