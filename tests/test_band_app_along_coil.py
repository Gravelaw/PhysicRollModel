"""The guided app's coil run (SPEC25 package 9): the three folds of "Your mill" on the set-up path
("How a coil is run", "The reel drives", "How friction changes with speed"), the card "Along the
coil" of the set-up result (the report's six lines, the three charts from the result rows), the
worked example, an entered speed law as one more named friction end, and the causes path left
as it was.

Software verification of the interface only: the views read the committed along-coil demo result
(and the set-up demo for the windows); no engine run. Nothing here says whether a coil run is
good on a plant.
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
from physicroll import band_report as br
from physicroll import benchmarks
from physicroll import coil_states as cs
from physicroll import coil_tail as ct
from physicroll import reel_budget as rbm
from tests.test_band_app import EXAMPLES, ROOT, ServerCase
from tests.test_band_app_setup import (CAUSES_ASK_FIRST, CAUSES_COUNTS, CAUSES_GROUP_QUESTIONS,
                                       CAUSES_STEPS, VERDICT)
from tests.test_band_plain import engine_token_problems

DEMO = ROOT / 'artifacts' / 'band_diagnosis' / 'along-coil-demo.result.json'
SETUP_DEMO = ROOT / 'artifacts' / 'band_diagnosis' / 'setup-check-demo.result.json'
SCENARIO = ROOT / 'scenarios' / 'band_diagnosis_along_coil.json'
KEY_PATH = re.compile(r'\b(setup_check|mill_limits|foil_gauge_control|kinematics|tribology|'
                      r'width_model)\.[a-z_]')
LINES = ['timeline', 'speed_states', 'reels', 'main_drive', 'crown', 'tail']
_CACHE = {}


def demo(path=DEMO):
    if path not in _CACHE:
        _CACHE[path] = json.loads(path.read_text(encoding='utf-8'))
    return copy.deepcopy(_CACHE[path])


def preset(pid):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def strings(obj):
    """Every string of a view (keys of question ids and tags left out)."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('id', 'kind', 'end', 'question', 'step', 'label', 'which', 's',
                     # SPEC28 package 8: ids and paths of the chart descriptions (data)
                     'chart_id', 'points_from', 'line_from', 'pass_id',
                     'chart_ids', 'toggle_with'):  # package 10: a tail table's charts;
                     #                              a series on and off with another
                continue
            out += strings(v)
    elif isinstance(obj, list):
        for v in obj:
            out += strings(v)
    elif isinstance(obj, str):
        out.append(obj)
    return out


def setup_answers(p, **values):
    a = bpl.answers_from_case(p['case'])
    a['values'].update(values)
    a['way_in'] = 'setup'
    return a


class QuestionTableTest(unittest.TestCase):
    def test_the_three_folds(self):
        ids = [g[0] for g in bpl.SETUP_MILL_FOLDS]
        # SPEC30 package 11: "Between the passes" after "How a coil is run"
        self.assertEqual(ids, ['coil_run', 'between_passes', 'reel_drives', 'speed_law'])
        self.assertEqual([g[1] for g in bpl.SETUP_MILL_FOLDS],
                         ['How a coil is run', 'Between the passes', 'The reel drives',
                          'How friction changes with speed'])
        seen = [q for g in bpl.SETUP_MILL_FOLDS for q in g[3]]
        self.assertEqual(len(seen), len(set(seen)))
        self.assertEqual(set(seen), {q.id for q in bpl.SETUP_MILL_QUESTIONS})
        groups = {q for g in bpl.ADDON_GROUPS for q in g[3]} | set(bpl.SETUP_ADDON_GROUPS[0][3])
        self.assertFalse(set(seen) & groups)           # outside the add-on group list
        for gid, title, help_, qs in bpl.SETUP_MILL_FOLDS:
            self.assertTrue(help_.endswith('.'), gid)
            for qid in qs:
                q = bpl.QUESTION_BY_ID[qid]
                self.assertEqual((q.step, q.ask_first, q.unknown, q.origin_tracked),
                                 ('mill', False, 'null', False), qid)
                self.assertEqual(bpl.ADDON_BY_QUESTION[qid], gid)
                if q.kind == 'number':
                    self.assertIn(q.unit, bpl.UNITS, qid)
                text = q.wording + ' ' + q.full_help + ' ' + ' '.join(lab for _, lab in q.choices)
                for w in bpl.FORBIDDEN:
                    self.assertNotIn(w, text.lower(), qid)
                self.assertIsNone(VERDICT.search(text), qid)
                self.assertNotIn('range covers', text)
        found = ([(q.id, q.wording) for q in bpl.SETUP_MILL_QUESTIONS]
                 + [(q.id, q.full_help) for q in bpl.SETUP_MILL_QUESTIONS]
                 + [(g[0], g[2]) for g in bpl.SETUP_MILL_FOLDS])
        self.assertEqual(engine_token_problems(found), [])
        self.assertEqual([x for _, t in found for x in [t] if KEY_PATH.search(t)], [])
        # every along_coil key but the bearing film, every reel-drive key but the provenance,
        # every speed-law key has its question
        keys = {q.key for q in bpl.SETUP_MILL_QUESTIONS}
        from physicroll import coil_course as cc
        from physicroll import mill_limits as ml
        for k in cc.KEYS:
            if k not in ('bearing_oil_film', 'provenance'):
                self.assertIn('setup_check.along_coil.' + k, keys)
        for side in ('entry', 'exit'):
            for k in ml.DRIVE_KEYS:
                if k != 'provenance':
                    self.assertIn(f'mill_limits.{side}_reel_drive.{k}', keys)
        for k in bproc.SPEED_LAW_KEYS:
            self.assertIn('tribology.speed_law.' + k, keys)
        # the gear ratio first for each reel; the listing figure named, never filled in
        sub = dict(bpl.SETUP_MILL_SUBHEADINGS['reel_drives'])
        self.assertEqual(sub['Unwind reel (entry strip)'][0], 'rd_entry_gear_ratio')
        self.assertEqual(sub['Rewind reel (exit strip)'][0], 'rd_exit_gear_ratio')
        self.assertIn('10 to 20 m/min', bpl.QUESTION_BY_ID['ac_thread_speed'].full_help)
        self.assertIn('not filled in for you', bpl.QUESTION_BY_ID['ac_thread_speed'].full_help)
        self.assertIn('3 %', bpl.QUESTION_BY_ID['ac_compensation_error'].full_help)
        self.assertIn('never takes a gear ratio', bpl.QUESTION_BY_ID['rd_entry_gear_ratio'].full_help)
        self.assertIn('bearing oil film is not asked here', bpl.SETUP_MILL_FOLDS[0][2])
        # the steel sentence with its clause in the help of the speed law
        self.assertIn(benchmarks.OTHER_METAL_CLAUSE, bpl.SETUP_MILL_FOLDS[3][2])
        a = bpl.answers_from_case(preset('foil_mill')['case'])['values']
        self.assertTrue(all(a[q.id] is None for q in bpl.SETUP_MILL_QUESTIONS))

    def test_units_round_trip(self):
        for unit, shown, si in (('m_s', 1.2, 1.2), ('nm', 500.0, 500.0),
                                ('rpm_rad', 1500.0, 157.07963267948966),
                                ('nm_per_rpm', 0.5, 4.7746482927568605),
                                ('m_min', 18.0, 0.3), ('mm_dia', 300.0, 0.15),
                                ('m_s2', 0.5, 0.5), ('percent', 3.0, 0.03)):
            self.assertAlmostEqual(bpl.to_si(shown, unit), si, places=12)
            self.assertAlmostEqual(bpl.from_si(bpl.to_si(shown, unit), unit), shown, places=10)
        self.assertEqual(bpl.UNITS['rpm_rad'][0], 'r/min')

    def test_answers_to_the_case_and_back(self):
        p = preset('foil_mill')
        vals = dict(product='battery_collector_foil', ac_thread_speed=18.0, ac_thread_length=12.0,
                    ac_ramp_up_time=20.0, ac_entry_core=300.0, ac_roll_start='steady',
                    rd_exit_gear_ratio=1.0, rd_exit_max_torque=900.0, rd_exit_max_speed=1500.0,
                    rd_exit_compensation='on', ac_compensation_error=2.0,
                    sl_form='power', sl_exponent=0.3, sl_e_folding=2.0,
                    sl_provenance='a test on this mill')
        c = bpl.case_from_answers(setup_answers(p, **vals), p)
        ac = c['setup_check']['along_coil']
        self.assertEqual((ac['thread_speed_m_s'], ac['thread_length_m'], ac['ramp_up_time_s'],
                          ac['entry_core_radius_m'], ac['roll_start']),
                         (0.3, 12.0, 20.0, 0.15, 'steady'))
        self.assertAlmostEqual(ac['inertia_compensation_error_fraction'], 0.02)
        self.assertIsNone(ac['tail_speed_m_s'])                   # "Don't know" stays null
        d = c['mill_limits']['exit_reel_drive']
        self.assertEqual((d['gear_ratio'], d['max_motor_torque_n_m'], d['inertia_compensation']),
                         (1.0, 900.0, 'on'))
        self.assertAlmostEqual(d['max_motor_speed_rad_s'], 157.07963267948966)
        self.assertIsNone(c['mill_limits'].get('entry_reel_drive'))
        law = c['tribology']['speed_law']
        self.assertEqual((law['form'], law['exponent'], law['e_folding_speed_m_s']),
                         ('power', 0.3, None))            # the other form's key left out
        back = bpl.answers_from_case(c)['values']
        for k, v in vals.items():
            if k != 'sl_e_folding':
                self.assertEqual(back[k], v, k)
        # the fold lines: what is entered and what the timeline still needs
        st = bpl.setup_input_model(c)
        self.assertTrue(st['coil_run']['filled'])
        self.assertIn('Speed at the tail', st['coil_run']['needs'])
        self.assertIn('rewind: gear ratio entered, 2 limits', st['reel_drives']['summary'])
        self.assertIn('a power of the speed', st['speed_law']['summary'])
        self.assertIn('adds about 13 s to a quick run', st['along_coil_ready'])
        # clearing every value of the coil run: no block, and the drives and the law go
        none = {k: None for k in vals if k != 'product'}
        c2 = bpl.case_from_answers(setup_answers(preset('foil_mill'), product=vals['product'],
                                                 **none), p)
        self.assertIsNone(c2['setup_check'].get('along_coil'))
        self.assertNotIn('speed_law', c2['tribology'])
        self.assertEqual(bpl.setup_input_model(c2)['along_coil_ready'], '')

    def test_plain_errors_point_to_the_question(self):
        p = preset('foil_mill')
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(setup_answers(p, product='household_foil', sl_form='power',
                                                sl_exponent=0.3), p)
        self.assertEqual(cm.exception.question, 'sl_provenance')
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers(setup_answers(p, product='household_foil', ac_ramp_up_rate=0.5,
                                                ac_ramp_up_time=20.0), p)
        self.assertIn(bpl.plain_error(cm.exception)['question'],
                      ('ac_ramp_up_rate', 'ac_ramp_up_time'))
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(setup_answers(p, product='household_foil',
                                                ac_thread_speed=600.0), p)
        self.assertEqual(cm.exception.question, 'ac_thread_speed')

    def test_worked_example_and_preset_round_trip(self):
        p = preset('example_along_coil')
        self.assertEqual((p['kind'], p['way_in']), ('example', 'setup'))
        self.assertIn('following the battery-foil pass along its coil', p['label'])
        self.assertIn('synthetic', p['description'])
        a = bpl.answers_from_case(p['case'])
        c = bpl.case_from_answers(dict(a, way_in='setup'), p)
        ref = bd.validate_case(copy.deepcopy(p['case']))
        got = bd.validate_case(copy.deepcopy(c))
        for k in c:
            if k not in ('notes', 'provenance', 'name', 'synthetic'):
                self.assertEqual(got[k], ref[k], k)
        self.assertEqual(bpl.answers_from_case(c)['values'], a['values'])
        self.assertEqual(a['values']['ac_passes'], p['case']['setup_check']['along_coil']
                         ['passes'])                       # a list of passes is kept as it is
        info = band_app._preset_info(p)
        self.assertTrue(info['along_coil_asked'])
        self.assertFalse(info['sensitivity_asked'])


class CausesPathTest(unittest.TestCase):
    def test_steps_and_counts_unchanged(self):
        """A12 (b): the causes path keeps its steps and question counts (35 / 44 / 227: 31 in step 1
        before issue 95, which added the four history questions; 223
        before issue 65, 224 before SPEC30 package 10, which added the other backup roll's
        diameter, 225 before SPEC30 package 12, which added the header's feed), 29 ask-first
        questions, 14 groups and 142 group questions (140 before SPEC30 package 12)."""
        self.assertEqual(bpl.STEPS, CAUSES_STEPS)
        setup_only = set(bpl.SETUP_ONLY_IDS)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), CAUSES_ASK_FIRST)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), CAUSES_GROUP_QUESTIONS)
        js = assets.APP_JS
        mill = js[js.index('function stepMill()'):js.index('function sideText()')]
        self.assertIn('if (isSetup()) { h += setupMillFolds(); }', mill)
        self.assertIn('h += addonArea();', mill)
        # "More details" never shows a fold's question (each has its add-on group id)
        self.assertIn("!q.addon_group", mill)

    def test_the_causes_path_does_not_compute_the_block(self):
        f = bpl.file_preset(json.loads(SCENARIO.read_text(encoding='utf-8')))
        self.assertTrue(bpl.along_coil_asked(f['case']))
        a = bpl.answers_from_case(f['case'])
        c = bpl.case_from_answers(a, f)                       # the causes path: the case is
        self.assertIsNotNone(c['setup_check']['along_coil'])  # kept; the run leaves it out
        cs_ = bpl.case_from_answers(dict(a, way_in='setup'), f)  # decision 2: with the table
        self.assertEqual(cs_['setup_check']['along_coil'],
                         bd.validate_case(copy.deepcopy(f['case']))['setup_check']['along_coil'])
        st = bpl.setup_input_model(cs_)
        self.assertIn('It includes "Along the coil" for F2', st['along_coil_ready'])
        js = assets.APP_JS
        self.assertIn('if (p.along_coil_asked && p.kind !== \'example\') {', js)
        self.assertIn('it is not computed here; it is offered on the set-up path', js)
        # finding 9 of the interface review: the run bar says it in one short line
        self.assertIn("'Ready.' + alongReadyLine()", js)
        self.assertEqual(st['along_coil_ready_short'],
                         {'quick': 'Includes "Along the coil" (about 13 s more).',
                          'detailed': 'Includes "Along the coil" (about 39 s more).'})


class CardViewTest(unittest.TestCase):
    def test_lines_words_and_numbers_from_the_demo(self):
        r = demo()
        v = bpl.along_coil_view(r)
        self.assertTrue(v['available'])
        self.assertEqual(v['statement'], bpl.AC_CARD_STATEMENT.format(origin='typical values'))
        (p,) = v['passes']
        self.assertEqual([x['id'] for x in p['lines']], LINES)
        ref = br.ac_takeaways(next(iter(r['setup_check']['along_coil']['passes'].values())))
        for line, (key, kind, words) in zip(p['lines'], ref):
            self.assertEqual((line['id'], line['kind'], line['words'], line['title']),
                             (key, kind, br.AC_KINDS[kind], br.AC_TITLES[key]))
            # the report's words in the units as entered, no key here
            self.assertEqual(line['text'], bpl.entered_units(br._cap(words)))
        kinds = {x['id']: x['kind'] for x in p['lines']}
        self.assertEqual(kinds, {'timeline': 'computed', 'speed_states': 'computed',
                                 'reels': 'not_assessed', 'main_drive': 'within',
                                 'crown': 'within', 'tail': 'depends'})
        text = ' '.join(strings(v))
        for t in ('4090 s', '99.4 %', '1110 N', '122 %', '83.7 kN', '26.9 % thicker',
                  'between 10 % and 25 % of the entry tension'):
            self.assertIn(t, text)
        self.assertEqual([lg['kind'] for lg in v['legend']],
                         [k for k in br.AC_KIND_LEGEND if k in set(kinds.values())])
        self.assertEqual(len(v['out_of_scope']), 3)
        self.assertTrue(v['out_of_scope'][0].startswith('Not computed: the gauge of the strip'))

    def test_reader_text_is_plain(self):
        for r in (demo(), _partial()):
            v = bpl.along_coil_view(r)
            found = [('view', t) for t in strings(v)]
            off_gauge_texts = set(strings(v.get('off_gauge') or {}))
            self.assertLessEqual(sum('steel' in t for t in off_gauge_texts), 1)
            self.assertGreater(len(found), 150)
            self.assertEqual(engine_token_problems(found), [])
            for _, t in found:
                self.assertIsNone(KEY_PATH.search(t), t)
                for w in bpl.FORBIDDEN:
                    self.assertNotIn(w, t.lower(), t)
                self.assertIsNone(VERDICT.search(t), t)
                for bad in ('None', 'null', 'nan', 'n/a'):
                    self.assertNotRegex(t, rf'\b{re.escape(bad)}\b', t)
                self.assertNotIn('range covers', t)
                # L21: wherever the steel benchmark is named, its clause is there. The strip
                # outside the tolerance (issue 95 rank 7) sets a published figure of a steel
                # tandem mill beside its own: another source, not the benchmark
                if 'steel' in t and t not in off_gauge_texts:
                    self.assertIn(benchmarks.OTHER_METAL_CLAUSE, t)
                    self.assertIn('pilot mill', t)
            self.assertIn(benchmarks.OTHER_METAL_CLAUSE, v['ends_note'])
            json.dumps(v, allow_nan=False)

    def test_chart_points_are_the_rows(self):
        """L17: every chart point is a value of a result row."""
        r = demo()
        p = next(iter(r['setup_check']['along_coil']['passes'].values()))
        (vp,) = bpl.along_coil_view(r)['passes']
        ch = vp['charts']
        rolled, pts = br.ac_profile(p['timeline'])
        self.assertEqual([(x['t'], x['v']) for x in ch['timeline']['points']], pts)
        self.assertEqual(pts[0][0], 0.0)
        self.assertEqual(pts[-1][0], p['timeline']['total_time_s'])
        self.assertEqual(len(ch['timeline']['phases']), len(rolled))
        self.assertEqual(ch['timeline']['windows'], [list(w) for w in
                                                     br.ac_windows(p['timeline'])])
        cr = p['crown']
        by = {c['end']: c for c in ch['crown']}
        self.assertFalse(by['placeholder_law']['formed'])
        self.assertIn('refuses the pass', by['placeholder_law']['reason'])
        e = cr['by_end']['friction_held']
        for lv in by['friction_held']['levels']:
            rows = e['levels'][lv['id']]['rows']
            self.assertEqual([(x['t'], x['v']) for x in lv['points']],
                             [(r_['time_s'], r_['bending_for_flat_n_per_chock']) for r_ in rows])
        self.assertEqual([(x['t'], x['v']) for x in by['friction_held']['crown_points']],
                         [(r_['time_s'], r_['crown_m'])
                          for r_ in e['levels']['pointwise']['rows']])
        self.assertEqual(len(by['friction_held']['crown_line']), e['record_count'])
        self.assertEqual(by['friction_held']['range_drawn'], [])       # both ends far off
        self.assertIn('-250 kN per chock', by['friction_held']['range_stated'][0])
        tl = p['tail']
        tby = {c['end']: c for c in ch['tail']}
        self.assertFalse(tby['placeholder_law']['formed'])
        lin = {x['entry_tension_fraction']: x for x in tl['linear']['rows']}
        for resp in tby['friction_held']['responses']:
            want = sorted((x['entry_tension_fraction'], x['held_screw'][resp['id']]
                           ['change_fraction']) for x in tl['states']['friction_held']
                          if x['held_screw'].get(resp['id'], {}).get('status') == 'COMPUTED')
            self.assertEqual([(x['f'], x['v']) for x in resp['points']], want)
            self.assertEqual([(x['f'], x['v']) for x in resp['linear']],
                             sorted((f, x['change_fraction'][resp['id']]) for f, x in lin.items()))
        self.assertEqual(tby['friction_held']['tolerance_fraction'],
                         tl['tolerance']['limit_fraction'])
        # SPEC28 package 8: the chart descriptions name the same points, in the axes' units, to
        # six significant digits
        self.assertEqual([(x['x'], x['y']) for x in ch['timeline']['points']],
                         [(bpl.r6(t), bpl.r6(v * 60)) for t, v in pts])      # m/min, as entered
        self.assertEqual(ch['timeline']['series'][0]['points_from'], ['points'])
        fh = by['friction_held']
        for i, lv in enumerate(fh['levels']):
            self.assertEqual(fh['series'][i]['points_from'], ['levels', i, 'points'])
            self.assertEqual([x['y'] for x in lv['points']],
                             [None if x['v'] is None else bpl.r6(x['v'] / 1e3)
                              for x in lv['points']])
        self.assertEqual([x['y'] for x in fh['crown_points']],
                         [bpl.r6(x['v'] * 1e6) for x in fh['crown_points']])
        # both ends of the bender range lie off this chart: stated, not drawn
        self.assertEqual(fh['references'], [])
        self.assertEqual([t.split(':')[0] for t in fh['range_stated']],
                         ['Lower end of the bender range, -250 kN per chock',
                          'Upper end of the bender range, 400 kN per chock'])
        for i, resp in enumerate(tby['friction_held']['responses']):
            self.assertEqual([(x['x'], x['y']) for x in resp['points']],
                             [(bpl.r6(100 * x['f']), bpl.r6(100 * x['v']))
                              for x in resp['points']])
        self.assertEqual(tby['friction_held']['references'][0]['value'],
                         bpl.r6(100 * tl['tolerance']['limit_fraction']))

    def test_details_keep_the_two_readings_apart(self):
        (vp,) = bpl.along_coil_view(demo())['passes']
        st = next(x for x in vp['lines'] if x['id'] == 'speed_states')
        titles = [b['title'] for b in st['blocks']]
        self.assertEqual(titles, ['If the gauge is held at the run gauge',
                                  'If the screw stays at its run position'])
        g, s = st['blocks']
        self.assertIn('Roll force', g['table']['head'])
        self.assertFalse(any('Exit gauge' in h for h in g['table']['head']))
        self.assertFalse(any(h == 'Roll force' for h in s['table']['head']))
        tail = next(x for x in vp['lines'] if x['id'] == 'tail')
        self.assertEqual([b['title'] for b in tail['blocks']],
                         ['If the gauge is held at the run gauge',
                          'If the screw stays at its run position'])

    def test_a_partial_case_is_readable(self):
        """No reel drives and no gear ratio: the reels read "not computed" with what they need,
        as questions with "Go to this question", and the reel-shaft values only."""
        v = bpl.along_coil_view(_partial())
        (vp,) = v['passes']
        reels = next(x for x in vp['lines'] if x['id'] == 'reels')
        self.assertEqual(reels['kind'], 'not_assessed')
        need = [n['question'] for n in reels['needs']]
        self.assertEqual(need[:2], ['rd_entry_gear_ratio', 'rd_exit_gear_ratio'])
        self.assertIn('the question "Unwind reel: gear ratio', reels['text'])
        blocks = [b for b in reels['blocks'] if b.get('table')]
        self.assertTrue(all(b['not_computed'] for b in blocks[:2]))
        self.assertIn('Tension torque at the reel shaft', blocks[0]['table']['head'])
        for n in reels['needs']:
            self.assertIn(n['question'], bpl.QUESTION_BY_ID)
            self.assertEqual(n['step'], 'mill')

    def test_no_block_no_card(self):
        self.assertFalse(bpl.along_coil_view(demo(SETUP_DEMO))['available'])
        s = bpl.setup_summary(dict(demo(SETUP_DEMO), path='setup'))
        self.assertFalse(s['along_coil_view']['available'])
        r = demo()
        r['setup_check']['along_coil'] = bproc.failed('setup_check.along_coil',
                                                      ValueError('a test fault'))
        v = bpl.along_coil_view(r)
        self.assertTrue(v['failed'])
        self.assertEqual(v['statement'], bpl.AC_CARD_STATEMENT.format(origin='typical values'))


class SpeedLawTest(unittest.TestCase):
    LAW = {'form': 'plateau_exponential', 'e_folding_speed_m_s': 1.2, 'standstill_excess': 0.02,
           'exponent': None, 'valid_from_m_s': None, 'provenance': 'a test on this mill'}

    def test_the_extra_end_in_the_card(self):
        r = demo()
        r['inputs']['tribology']['speed_law'] = dict(self.LAW)
        p = next(iter(r['setup_check']['along_coil']['passes'].values()))
        st = p['speed_states']
        st['ends'].append('entered_law')
        st['end_words']['entered_law'] = 'friction from the law you entered'
        st['states']['entered_law'] = copy.deepcopy(st['states']['placeholder_law'])
        v = bpl.along_coil_view(r)
        self.assertEqual(v['ends_heading'],
                         'Three ends: two assumptions of the tool and the law you entered.')
        self.assertIn('Friction from the law you entered: falls with speed and levels off',
                      v['entered_law'])
        self.assertIn('where it comes from: a test on this mill', v['entered_law'])
        self.assertIn('not checked by the tool', v['entered_law'])
        line = next(x for x in v['passes'][0]['lines'] if x['id'] == 'speed_states')
        self.assertIn('friction from the law you entered:', line['text'])
        for t in strings(v):
            self.assertNotIn('range covers', t)

    def test_the_extra_end_in_the_window_cards_and_the_offer(self):
        r = demo(SETUP_DEMO)
        r['inputs']['tribology']['speed_law'] = dict(self.LAW)
        sv = r['setup_check']['sensitivity']
        lab = sv['passes'][0]['label']
        s = next(x for x in sv['passes'][0]['settings'] if x['name'] == 'exit_speed')
        s['ends'] = list(s['ends']) + ['entered_law']
        extra = [dict(copy.deepcopy(w), end='entered_law') for w in sv['windows']
                 if w.get('label') == lab and w.get('setting') == 'exit_speed'
                 and w.get('end') == 'placeholder_law']
        self.assertTrue(extra)
        sv['windows'] += extra
        view = bpl.setup_sensitivity_view(r)
        ws = next(x for x in view['windows'][0]['settings'] if x['id'] == 'exit_speed')
        self.assertEqual([x['end'] for x in ws['rows']],
                         ['friction_held', 'placeholder_law', 'entered_law'])
        row = ws['rows'][-1]
        self.assertEqual(row['end_words'], 'friction from the law you entered')
        self.assertIn('where it comes from: a test on this mill', row['end_note'])
        self.assertIn('the law you entered', ws['ends_note'])
        # the cost statement of the sensitivity step names the extra end it counts
        case = json.loads((ROOT / 'scenarios' / 'band_diagnosis_setup_check.json')
                          .read_text(encoding='utf-8'))
        r['setup_check']['sensitivity'] = bproc.not_supplied('setup_check.sensitivity is null')
        o1 = bpl.sensitivity_offer(r, case, 20.0)
        case['tribology']['speed_law'] = dict(self.LAW)
        o2 = bpl.sensitivity_offer(r, case, 20.0)
        self.assertGreater(o2['other_ends'], o1['other_ends'])
        self.assertIn('the exit speed again at the law you entered', o2['text'])
        self.assertNotIn('law you entered', o1['text'])


class PageTest(unittest.TestCase):
    def test_the_card_on_the_page(self):
        js = assets.APP_JS
        res = js[js.index('function renderSetupResult('):]
        self.assertLess(res.index('offerCard(sum, run)'), res.index('h += alongCard(sum);'))
        card = js[js.index('function alongCard(sum)'):js.index('function oosHtml(v)')]
        # the statement and the six lines first; the out-of-scope statement outside any fold
        self.assertLess(card.index('v.statement'), card.index('acLineHtml'))
        self.assertNotIn('<details', card[:card.index('v.statement')])
        self.assertIn('return h + oosHtml(v) + \'</section>\';', card)
        oos = js[js.index('function oosHtml(v)'):]
        self.assertNotIn('<details', oos[:oos.index('</div>')])
        self.assertIn('howTo(v.how_to_read.timeline, ', card)
        self.assertIn("SC_MARK.computed = ", js)
        self.assertIn('data-goto="', js[js.index('function needsHtml('):])
        self.assertIn('.actab td::before{content:attr(data-label)', assets.APP_CSS)


def _partial():
    """The demo with no reel drives and no gear ratio: the reels formed again from the demo's
    timeline by the reel budget (no engine)."""
    r = demo()
    case = bd.validate_case(json.loads(SCENARIO.read_text(encoding='utf-8')))
    case['mill_limits']['entry_reel_drive'] = None
    case['mill_limits']['exit_reel_drive'] = None
    p = next(iter(r['setup_check']['along_coil']['passes'].values()))
    rb = p['reels']
    b = case['pass']['width_m']
    for side in ('entry', 'exit'):
        name = rbm.REEL[side]
        rb['reels'][name] = rbm.reel(case, side, p['timeline'],
                                     rb['reels'][name]['set_tension_n'], b, None)
    rb['gauge_error'] = {'status': 'NOT_COMPUTED_NO_ELASTICITIES', 'sentences': [
        'The gauge error the reel tension errors leave is not computed: the reels are not '
        'computed.']}
    return r


SEEN = []


def along_engine(case, path='diagnosis'):
    SEEN.append(copy.deepcopy(case))
    r = demo()
    r['path'] = 'setup'
    time.sleep(0.05)
    return r


class StoredRunTest(ServerCase):
    engine = staticmethod(along_engine)

    def test_the_example_runs_with_the_card(self):
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)
        self.assertEqual([g['id'] for g in meta['setup_mill_folds']],      # SPEC30 package 11
                         ['coil_run', 'between_passes', 'reel_drives', 'speed_law'])
        info = next(p for p in meta['presets'] if p['id'] == 'example_along_coil')
        self.assertEqual(info['way_in'], 'setup')
        self.assertTrue(info['along_coil_asked'])
        self.assertTrue(info['model']['setup']['coil_run']['filled'])
        answers = dict(info['answers'], way_in='setup')
        st, out = self.client.json('POST', '/api/runs', {'preset': 'example_along_coil',
                                                         'answers': answers})
        self.assertEqual(st, 202)
        done, _ = self.wait(out['id'])
        self.assertEqual(done['run']['status'], 'done')
        s = done['summary']
        self.assertTrue(s['along_coil_view']['available'])
        self.assertEqual([x['id'] for x in s['along_coil_view']['passes'][0]['lines']], LINES)
        case = self.client.json('GET', f'/api/runs/{out["id"]}/case.json')[1]
        self.assertIsNotNone(case['setup_check']['along_coil'])     # run with the table
        self.assertIsNone(case['setup_check']['sensitivity'])
        self.assertIsNotNone(SEEN[-1]['setup_check']['along_coil'])
        # the same answers on the cause-finding path: the engine is not asked for the block
        st, out = self.client.json('POST', '/api/runs', {'preset': 'example_along_coil',
                                                         'answers': info['answers']})
        self.assertEqual(st, 202)
        self.wait(out['id'])
        self.assertIsNone(SEEN[-1]['setup_check']['along_coil'])


class ClosedRowFactTest(unittest.TestCase):
    """Interface review package 2 (C1): a closed row of "Along the coil" says one fact; the
    whole sentence opens with the row. The fact's numbers are the sentence's numbers."""

    def test_one_fact_per_row(self):
        r = demo()
        (p,) = bpl.along_coil_view(r)['passes']
        facts = {x['id']: x['fact'] for x in p['lines']}
        self.assertEqual(facts['timeline'], '68.2 min in all, 99.4 % of the strip at 600 m/min')
        # UX review package 6, item 7: the row's status is "not assessed", so its fact says
        # what is missing; the slack strip the tool computed stays in the opened row, with its
        # conditions
        self.assertEqual(facts['reels'],
                         'Reel-drive limits not entered: the reel motors are not checked')
        reels = next(x for x in p['lines'] if x['id'] == 'reels')
        self.assertEqual(reels['kind'], 'not_assessed')
        self.assertNotIn('slack', reels['fact'])
        self.assertIn('without inertia compensation', reels['text'])
        self.assertIn('the strip would go slack on the rewind reel', reels['text'])
        self.assertTrue(facts['main_drive'].endswith(' left'), facts['main_drive'])
        self.assertTrue(facts['crown'].startswith('Within the bender range; closest '))
        self.assertEqual(facts['tail'], 'Within or outside ±5 % at the tail, depending on the '
                                        'friction and the estimate')
        for r_ in (r, _partial()):
            for p_ in bpl.along_coil_view(r_)['passes']:
                for x in p_['lines']:
                    if not x['fact']:
                        continue
                    self.assertLessEqual(bpl.word_count(x['fact']), 20, x['fact'])
                    self.assertLess(len(x['fact']), len(x['text']), x['id'])
                    for n in re.findall(r'\d+(?:\.\d+)?', x['fact']):
                        self.assertIn(n, x['text'], (x['id'], x['fact']))
                    self.assertEqual(engine_token_problems([('fact', x['fact'])]), [])

    def test_the_page_code(self):
        js = assets.APP_JS
        row = js[js.index('function acLineHtml('):js.index('function alongCard(')]
        self.assertIn("esc(l.fact || l.text)", row)
        self.assertIn('<p class="aclong">', row)
        card = js[js.index('function alongCard(sum)'):js.index('function oosHtml(v)')]
        self.assertIn('if (v.ends_note && ENDS.shown) {', card)


if __name__ == '__main__':
    unittest.main()
