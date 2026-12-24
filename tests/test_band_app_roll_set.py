"""SPEC30 package 10: the other backup roll, the flat-rolls line and the grinding card in the app
(``physicroll.band_plain``), from fixtures, without the engine.

The counts of the cause-finding path (31 / 44 / 225, 29 ask-first, 14 groups, 140 group
questions: only the mill count moves, by the one new question); answers -> case -> answers with
and without the other backup roll, a blank answer giving the case the app made before; the
one-source refusal; the plain words of the mark rule that names the roll it used (from
``tests/fixtures/roll_set/two-backup-rolls.result.json.gz``, made by the engine), of the roll
set and of the per-roll catalogue ids; the flat-rolls line once per set-up table (the committed
set-up demo, made with flat rolls since SPEC30 package 2) and on the roll-model card (the
committed mill-data demo). No engine token and no "None" in any of the new words. Software
verification of the app's words and case building; nothing here says anything about the
physics.
"""
import copy
import gzip
import json
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from tests.test_band_app_setup import (CAUSES_ASK_FIRST, CAUSES_COUNTS, CAUSES_GROUP_QUESTIONS,
                                       CAUSES_STEPS)

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
FIXTURE = ROOT / 'tests' / 'fixtures' / 'roll_set' / 'two-backup-rolls.result.json.gz'
EXAMPLES = band_app.load_worked_examples()
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
# an engine token (a snake_case key or enum, a catalogue id of a roll pair) or the word None
TOKEN = re.compile(r'\b[a-z]+_[a-z0-9_]+\b|\b[A-Z]{3,}_[A-Z_]+\b|:top\b|:bottom\b|\bNone\b|'
                   r'\bD_b\b|\bD \d')


def committed(name):
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


def two_rolls():
    with gzip.open(FIXTURE, 'rt', encoding='utf-8') as f:
        return json.load(f)


def answers(pid, way='causes', **values):
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['way_in'] = way
    a['values'].update(values)
    return a


def plain_ok(test, texts):
    """No engine token, no "None" and none of the forbidden words in ``texts``."""
    for t in texts:
        test.assertIsInstance(t, str)
        test.assertEqual(TOKEN.findall(t), [], t)
        low = t.lower()
        test.assertEqual([w for w in bpl.FORBIDDEN if w in low], [], t)


class CountsTest(unittest.TestCase):
    def test_counts_move_by_the_one_question(self):
        """31 / 44 / 225, 29 ask-first, 14 groups, 140 group questions after this package (SPEC30
        package 12 then added the header's feed: 31 / 44 / 227 and 142 group questions); two
        front-page cards; the three steps of the cause-finding path."""
        self.assertEqual(bpl.STEPS, CAUSES_STEPS)
        setup_only = set(bpl.SETUP_ONLY_IDS)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        # SPEC30 package 12; issue 95 added the four history questions to step 1 (31 -> 35)
        # and three ironing-roll questions to "The coil": 227 -> 230 mill questions, 142 -> 145;
        # its rank 2 the kind of fault and seven questions of holes and edge faults: 35 -> 43;
        # its rank 6 ten questions of the coil, thickness and scratches: 43 -> 53;
        # its rank 8 thirteen of spots, wrinkles, the matt side and after annealing: 53 -> 66
        # issue 101 seven of line marks, bright spots and laps that stick: 66 -> 73
        # issue 95 rank 4 the flatness target and its edge value: 230 -> 232, 145 -> 147
        # the mill modulus of the whole stand beside the housing stiffness: 232 -> 233
        self.assertEqual(counts, {'see': 73, 'rolling': 44, 'mill': 233})
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), 29)
        self.assertEqual(CAUSES_ASK_FIRST, 29)
        self.assertEqual(len(bpl.ADDON_GROUPS), 14)
        self.assertEqual(len(bs.group_choices('causes')), 14)
        # SPEC30 package 12: the header's feed in "The spray nozzles" (140 -> 142); issue 95:
        # the ironing roll's diameter, surface and cover modulus in "The coil" (142 -> 145)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), 147)
        self.assertEqual(CAUSES_GROUP_QUESTIONS, 147)
        self.assertEqual(len(bpl.WAYS_IN), 2)

    def test_the_question(self):
        q = bpl.QUESTION_BY_ID['bur_diameter_other']
        self.assertEqual((q.step, q.group, q.unit, q.unknown, q.ask_first, q.kind),
                         ('mill', 'Rolls and stand', 'mm', 'null', False, 'number'))
        self.assertEqual(q.wording, "The other backup roll's diameter, if the two differ")
        self.assertEqual(q.full_help, 'From the roll shop record. Marks once per turn of a backup '
                                 'roll fit one roll only: with both diameters the tool tests '
                                 'each.')
        ids = [x.id for x in bpl.QUESTIONS]
        self.assertEqual(ids.index('bur_diameter_other'), ids.index('bur_diameter') + 1)
        self.assertNotIn('bur_diameter_other', bpl.ADDON_BY_QUESTION)
        self.assertIn('top roll', bpl.QUESTION_BY_ID['bur_diameter'].help)

    def test_the_grinding_card(self):
        """No new group: the sub-heading and the help of the work-roll camber (O1)."""
        heads = [h for h, _ in bpl.ADDON_SUBHEADINGS['roll_drawings']]
        self.assertIn('The grinding card: how the rolls in the mill today are ground', heads)
        self.assertNotIn('How the rolls are ground', heads)
        h = bpl.QUESTION_BY_ID['rs_work_camber'].full_help
        self.assertIn('the result says so', h)
        self.assertIn('A published crown for foil work rolls is 40 to 90 µm, basis not stated '
                      '(it is shown beside the result as a reference, never filled in).', h)


class CaseTest(unittest.TestCase):
    def test_blank_is_the_case_of_before(self):
        """A blank answer writes nothing: no roll set, no app-only key, the same bytes as an
        answer set without the question, for every starting point of both ways in."""
        n = 0
        for pid, p in PRESETS.items():
            for way in ('causes', 'setup'):
                if p.get('way_in') not in (None, way):
                    continue
                a = answers(pid, way)
                if way == 'setup' and not a['values'].get('product'):
                    a['values']['product'] = 'battery_collector_foil'
                    a['origins']['product'] = 'estimated'
                with self.subTest(preset=pid, way=way):
                    if pid == 'example_machine_today':
                        # SPEC30 package 13: the one starting point with a roll set (its round
                        # trip is tests/test_band_app_machine_today.py)
                        self.assertEqual(a['values']['bur_diameter_other'], 720.0)
                        continue
                    self.assertIsNone(a['values']['bur_diameter_other'])
                    c = bpl.case_from_answers(copy.deepcopy(a), p)
                    b = copy.deepcopy(a)
                    del b['values']['bur_diameter_other']
                    self.assertEqual(json.dumps(c), json.dumps(bpl.case_from_answers(b, p)))
                    self.assertNotIn('roll_set', c)
                    self.assertNotIn(bpl.BUR_OTHER_KEY, c.get('kinematics') or {})
                    self.assertEqual(c['kinematics']['backup_roll_diameter_m'],
                                     p['case']['kinematics']['backup_roll_diameter_m'])
                    n += 1
        self.assertGreaterEqual(n, 14)

    def test_answers_case_answers(self):
        for pid, way in (('example_realistic_header', 'causes'), ('foil_mill', 'causes'),
                         ('example_setup_check', 'setup')):
            with self.subTest(preset=pid, way=way):
                p = PRESETS[pid]
                c = bpl.case_from_answers(answers(pid, way, bur_diameter_other=720), p)
                self.assertEqual(c['roll_set'], {'work_roll_diameters_m': None,
                                                 'backup_roll_diameters_m': [0.75, 0.72],
                                                 'provenance': 'entered in the band app'})
                self.assertEqual(c['kinematics']['backup_roll_diameter_m'], 0.735)
                self.assertNotIn(bpl.BUR_OTHER_KEY, c['kinematics'])
                bd.validate_case(copy.deepcopy(c))
                back = bpl.answers_from_case(c)
                self.assertEqual(back['values']['bur_diameter'], 750)
                self.assertEqual(back['values']['bur_diameter_other'], 720)
                again = bpl.case_from_answers(dict(back, way_in=way), c)
                for k in ('roll_set', 'kinematics', 'pass', 'width_model'):
                    self.assertEqual(again.get(k), c.get(k), k)
                # cleared: one backup roll again, the answered one
                back['values']['bur_diameter_other'] = None
                one = bpl.case_from_answers(dict(back, way_in=way), c)
                self.assertNotIn('roll_set', one)
                self.assertEqual(one['kinematics']['backup_roll_diameter_m'], 0.75)

    def test_the_answered_top_roll(self):
        c = bpl.case_from_answers(answers('foil_mill', bur_diameter=760, bur_diameter_other=740),
                                  PRESETS['foil_mill'])
        self.assertEqual(c['roll_set']['backup_roll_diameters_m'], [0.76, 0.74])
        self.assertAlmostEqual(c['kinematics']['backup_roll_diameter_m'], 0.75, delta=1e-15)

    def test_an_opened_record_is_kept(self):
        """A case file's roll set (its provenance, the date ground) reads back and stays as it
        is while the two answers do not change."""
        p = PRESETS['example_realistic_header']
        base = copy.deepcopy(p['case'])
        base['roll_set'] = {'work_roll_diameters_m': None, 'backup_roll_diameters_m': [0.75, 0.72],
                            'ground_on': '2026-12-01', 'provenance': 'roll shop record'}
        base['kinematics']['backup_roll_diameter_m'] = 0.735
        pre = bpl.file_preset(bd.validate_case(copy.deepcopy(base)))
        a = bpl.answers_from_case(pre['case'])
        self.assertEqual((a['values']['bur_diameter'], a['values']['bur_diameter_other']),
                         (750, 720))
        c = bpl.case_from_answers(dict(a, way_in='causes'), pre)
        self.assertEqual(c['roll_set']['provenance'], 'roll shop record')
        self.assertEqual(c['roll_set']['ground_on'], '2026-12-01')

    def test_one_source(self):
        """The roll stack's own backup-roll diameter: empty or the mean, else the check names
        the place to enter the rolls."""
        p = PRESETS['example_mill_data']
        for rs, ok in ((None, True), (735, True), (750, False)):
            a = answers('example_mill_data', bur_diameter_other=720, rs_backup_diameter=rs)
            with self.subTest(rs_backup_diameter=rs):
                if ok:
                    c = bpl.case_from_answers(a, p)
                    got = c['width_model']['roll_stack']['backup_roll_diameter_m']
                    self.assertEqual(got, None if rs is None else 0.735)
                    continue
                with self.assertRaises(bpl.AnswerError) as cm:
                    bpl.case_from_answers(a, p)
                self.assertEqual(cm.exception.question, 'rs_backup_diameter')
                text = str(cm.exception)
                self.assertIn('is not the mean of your two backup rolls', text)
                self.assertIn('735 mm', text)
                plain_ok(self, [text])
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(answers('foil_mill', bur_diameter_other=100),
                                  PRESETS['foil_mill'])
        self.assertEqual(cm.exception.question, 'bur_diameter_other')
        self.assertIn('is smaller than the work roll', str(cm.exception))

    def test_sheet_lists_the_question(self):
        sheet = bs.make('causes', PRESETS['foil_mill'], None, [], {'values': {}},
                        tool_version='physicroll test', made='2026-12-07')
        self.assertIn('bur_diameter_other', [r['id'] for r in sheet['rows']])


class WordsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = two_rolls()
        cls.s = bpl.plain_summary(cls.r)

    def test_the_fixture(self):
        self.assertEqual(self.r['inputs']['roll_set']['backup_roll_diameters_m'], [0.75, 0.72])
        self.assertEqual(self.r['inputs']['roll_set']['provenance'], bpl.ROLL_SET_PROVENANCE)
        h = next(x for x in self.r['hypotheses'] if x['id'] == 'backup_roll_borne_marks')
        self.assertEqual(h['model_prediction']['roll_used'], 'bottom')

    def test_the_mark_rule_names_the_roll(self):
        c = next(x for x in self.s['causes'] if x['id'] == 'backup_roll_borne_marks')
        e = next(x for x in c['fits_because'] if x.get('roll_used'))
        self.assertEqual(e['roll_used'], 'bottom')
        self.assertEqual(e['roll_used_words'], 'the bottom backup roll, 720 mm')
        self.assertEqual(e['label'], 'mark spacing against the backup-roll circumference (the '
                                     'bottom backup roll, 720 mm)')
        self.assertEqual([(x['roll'], x['verdict']) for x in e['per_roll']],
                         [('top', 'SUPPORTS'), ('bottom', 'SUPPORTS')])
        # issue 100: the slip of this pass is not reliable; the top roll fits between no slip
        # and that slip only, so the marks are still judged on the bottom one
        self.assertEqual([x['fit'] for x in e['per_roll']], ['within_slip_range', 'sharp'])
        self.assertEqual(e['per_roll_words'],
                         'Each backup roll was tested: the top backup roll, 750 mm, partly fits '
                         '(between no slip and the model\'s slip); the bottom backup roll, 720 mm, fits (mismatch '
                         '0.00 %). The marks are judged on the bottom backup roll, 720 mm.')
        self.assertIn('pitch_observations', e['questions'])        # the criterion still mapped
        # the evidence line says it all: no repeated roll facts on the cause
        self.assertNotIn('roll_lines', c)
        self.assertEqual(e['expects_words'],
                         'This cause expects: Within 3 % for one whole number of marks per turn '
                         'from 1 to 8, the same number for every spacing.')
        plain_ok(self, [e['label'], e['per_roll_words'], e['roll_used_words'],
                        e['expects_words']])

    def test_entered_grinder_marks_named(self):
        t = ('within 3 % for one n in 1..8 or grinder marks [120, 151.3], the same n for every '
             'pitch')
        self.assertEqual(bpl.words(t), 'within 3 % for one whole number of marks per turn from '
                                       '1 to 8 or the grinder marks you entered (120 and 151.3 '
                                       'per turn), the same number for every spacing')

    def test_the_roll_set_view(self):
        v = self.s['roll_set_view']
        self.assertTrue(v['available'])
        self.assertEqual(v['cause_lines'], [])
        self.assertEqual(v['card_lines'],
                         ['Backup rolls 750 and 720 mm: the roll model takes their mean, 735 mm.'])
        self.assertNotIn('compliance', json.dumps(v))
        self.assertEqual([m['mark'] for m in v['marks']], [bd.BACKUP_PAIR_MARK])
        plain_ok(self, v['card_lines'] + [v['statement']] + [m['words'] for m in v['marks']])
        self.assertEqual(bpl.plain_summary(committed('realistic-header-demo'))['roll_set_view'],
                         {'available': False})

    def test_work_pair_mark_words(self):
        r = copy.deepcopy(self.r)
        rs = dict(r['roll_set'], work_roll_diameters_m=[0.27, 0.27006])
        rs['marks'] = rs['marks'] + [{'mark': bd.WORK_PAIR_MARK, 'difference_m': 6e-5,
                                      'limit_m': 5e-5, 'source': 'RG5 EX',
                                      'speed_difference_fraction': 6e-5 / 0.27003}]
        r['roll_set'] = rs
        v = bpl.roll_set_view(r)
        words = {m['mark']: m['words'] for m in v['marks']}
        want = ('The work rolls differ by 60 µm, more than the 50 µm of a matched pair: the roll '
                'gap takes their mean.')
        self.assertEqual(words[bd.WORK_PAIR_MARK], want)
        self.assertEqual(v['cause_lines'], [want])
        plain_ok(self, list(words.values()))
        # the one fact the evidence line does not carry, as one plain line on the cause
        c = next(x for x in bpl.plain_summary(r)['causes'] if x['id'] == 'backup_roll_borne_marks')
        self.assertEqual(c['roll_lines'], [want])

    def test_no_token_and_no_none_on_the_two_roll_result(self):
        """Every evidence sentence of the result: the roll named in words, no catalogue id of a
        roll pair, no "None"."""
        texts = []
        for c in self.s['causes']:
            for k in ('fits_because', 'speaks_against', 'neutral'):
                for e in c[k]:
                    texts += [e['label']] + [e[x] for x in ('seen_words', 'model_words',
                                                            'expects_words', 'per_roll_words')
                                             if e.get(x)]
        joined = ' '.join(texts)
        self.assertNotIn('None', joined)
        self.assertNotRegex(joined, r':top\b|:bottom\b|D 0\.7')
        self.assertIn('(the top backup roll, 750 mm)', joined)       # the fifth-octave rule

    def test_mill_limit_rows_name_their_roll(self):
        """With a roll set the data-sheet check has one diameter row per roll (``roll``); each
        line names its roll."""
        r = committed('mill-data-demo')
        cw = r['mill_limits']['case_wide']['checks']
        rows = []
        for c in cw:
            if c['quantity'] != 'backup_roll_diameter_m':
                rows.append(c)
                continue
            for name, d in (('top', 0.75), ('bottom', 0.72)):
                rows.append(dict(c, roll=name, value=d, status='WITHIN_DECLARED_LIMIT',
                                 limit=0.7 if c['check'] == 'minimum' else 0.8))
        r['mill_limits']['case_wide']['checks'] = rows
        lines = bpl._mill_limits_view(r)['case_lines']
        self.assertIn("Backup roll diameter of the top roll 750 mm: within the data sheet's "
                      "700 mm to 800 mm.", lines)
        self.assertIn("Backup roll diameter of the bottom roll 720 mm: within the data sheet's "
                      "700 mm to 800 mm.", lines)

    def test_catalogue_ids(self):
        self.assertEqual(bpl.source_id_words('backup_roll_1x:top'), 'top backup roll 1x rotation')
        self.assertEqual(bpl.source_id_words('backup_roll_2x:bottom'),
                         'bottom backup roll 2x rotation')
        self.assertEqual(bpl.source_id_words('bearing:BUR_chock:bpfo:bottom'),
                         'bearing BUR_chock outer-race defect (bottom backup roll)')
        self.assertEqual(bpl.source_id_words('bearing:B1:2x_bpfi:top'),
                         'bearing B1 2x inner-race defect (top backup roll)')
        self.assertEqual(bpl.source_id_words('grinder_marks:backup_roll:0:top'),
                         'grinder marks 1 (top backup roll)')
        self.assertEqual(bpl.words('matches backup_roll_1x:bottom'),
                         'matches bottom backup roll 1x rotation')
        for e in self.r['signatures']['catalogue']:
            if e['id'].endswith((':top', ':bottom')):
                w = bpl.words(e['id'])
                self.assertNotRegex(w, r':top\b|:bottom\b|_', e['id'])


class FlatRollsTest(unittest.TestCase):
    def test_once_per_set_up_table(self):
        r = committed('setup-check-demo')
        r['path'] = 'setup'
        v = bpl.setup_summary(r)['setup_view']
        f = v['flat_rolls']
        self.assertEqual(f, {'line': 'Made with flat rolls (no ground crown entered)',
                             'tip': bpl.FLAT_ROLLS_TIP})
        self.assertEqual(f['tip'], 'No ground crown is entered, so the rolls are taken as '
                                   'ground flat. A crown changes the bending, the roll contact '
                                   'and the flatness more than most inputs: '
                                   'enter it from the grinding card. Published crowns for foil work rolls: 40 to 90 '
                                   'µm (diameter or radius not stated). A reference, not your '
                                   'rolls.')
        self.assertLessEqual(len(f['tip'].split()), 55)              # short: a tooltip
        plain_ok(self, [f['line'], f['tip']])
        rows = [x for p in v['passes'] for g in p['groups'] for x in g['rows']]
        flat = [x for x in rows if x.get('camber_basis')]
        self.assertTrue(flat)
        for x in flat:
            self.assertEqual(x['camber_basis'], {'entered': False, 'words': f['line']})
            self.assertTrue(x['tip'].endswith('; made with flat rolls (no ground crown '
                                              'entered)'), x['tip'])
        # a set-up result without such a row has no line
        for p in r['setup_check']['passes']:
            for x in p['rows']:
                x.pop('camber_basis', None)
        self.assertIsNone(bpl.setup_view(r)['flat_rolls'])

    def test_none_with_a_camber_entered(self):
        r = committed('setup-check-demo')
        gc = r['width']['roll_stack']['cambers']['ground_camber']
        gc.update(entered=True, which=['work_roll_ground_camber'], sentence=None)
        self.assertIsNone(bpl.flat_rolls_view(r))
        self.assertIsNone(bpl.flat_rolls_view(committed('realistic-header-demo')))

    def test_the_roll_model_card(self):
        s = bpl.plain_summary(committed('mill-data-demo'))
        v = s['roll_stack_view']
        self.assertEqual(v['flat_rolls']['line'], bpl.FLAT_ROLLS_LINE)
        self.assertEqual(v['ground_camber'], {'entered': False, 'which': []})
        self.assertEqual(v['details'][0], bpl.FLAT_ROLLS_TIP)
        card = next(c for c in s['addon_cards'] if c['id'] == 'rollstack')
        self.assertEqual(card['flat_rolls'], v['flat_rolls'])
        # with two backup rolls the card's details say the mean the roll model takes
        r = committed('mill-data-demo')
        r['roll_set'] = two_rolls()['roll_set']
        v = bpl._roll_stack_view(r)
        self.assertIn('Backup rolls 750 and 720 mm: the roll model takes their mean, 735 mm.',
                      v['details'])
        self.assertNotIn('compliance', ' '.join(v['details']))

    def test_the_page_draws_the_line_once(self):
        from physicroll import band_app_assets as assets
        js = assets.APP_JS
        self.assertIn('function flatLine(f)', js)
        self.assertEqual(js.count('flatLine(v.flat_rolls)'), 1)          # the set-up table
        self.assertEqual(js.count('flatLine(card.flat_rolls)'), 1)       # the roll-model card
        self.assertIn('e.per_roll_words', js)
        self.assertIn('c.roll_lines', js)


if __name__ == '__main__':
    unittest.main()
