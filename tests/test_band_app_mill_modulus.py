"""The mill modulus of the whole stand in the guided app: a stretch test gives the modulus of both
halves of the stand together, and the case holds the housing spring of one half stack. The app
backs the spring out (``band_plain._stand_tidy``); answers, data sheets and case files made before
the question existed keep their meaning."""

import copy
import json
import unittest
from pathlib import Path

from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from physicroll import report_front
from tests.test_band_app import EXAMPLES

ROOT = Path(__file__).resolve().parents[1]
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
FOIL = PRESETS['foil_mill']
K, H, C = 'stretch_modulus', 'mill_modulus', 'roll_contact_stiffness'
NEW_KEY = 'stand.stretch_mill_modulus_n_m'


def build(base=FOIL, origins=None, **values):
    """The case of the starting point's answers with these given ones (estimated)."""
    a = bpl.answers_from_case(base['case'])
    a['values'].update(values)
    a['origins'].update({k: 'estimated' for k in values}, **(origins or {}))
    return bpl.case_from_answers(a, base)


def refusal(**kw):
    try:
        build(**kw)
    except ValueError as e:
        return bpl.plain_error(e)
    return None


def modulus(case):
    st = case['stand']
    return 1 / (2 * (1 / st['work_backup_contact_stiffness_n_m'] + 1 / st['housing_stiffness_n_m']))


class QuestionTest(unittest.TestCase):
    def test_the_words_tell_the_three_stiffnesses_apart(self):
        k, h, g = (bpl.QUESTION_BY_ID[i] for i in (K, H, 'gap_mill_stiffness'))
        self.assertEqual(k.wording, 'Mill modulus of the whole stand')
        self.assertEqual(h.wording, 'Housing stiffness of one half stack')
        self.assertEqual(g.wording, 'Mill stiffness for the gauge control')
        self.assertIn('stretch test', k.help)
        self.assertNotIn('stretch', h.full_help)
        self.assertIn('Only the gauge control uses it', g.full_help)
        self.assertTrue(k.ask_first)
        self.assertFalse(h.ask_first)
        self.assertEqual((h.key, h.unit), ('stand.housing_stiffness_n_m', 'kn_mm'))    # as before
        self.assertEqual(g.key, 'foil_gauge_control.effective_mill_modulus_n_m')

    def test_the_typical_value_is_the_typical_stand_s(self):
        for p in PRESETS.values():
            with self.subTest(preset=p['id']):
                a = bpl.answers_from_case(p['case'])
                self.assertEqual(a['values'][K], float(f'{modulus(p["case"]) / 1e6:.4g}'))
                self.assertEqual(a['origins'][K], 'preset')
        self.assertEqual(bpl.answers_from_case(FOIL['case'])['values'][K], 2308.0)


class BackOutTest(unittest.TestCase):
    def test_the_housing_spring_gives_the_entered_modulus(self):
        for v in (150.0, 417.0, 2500.7, 5000.0, 9999.0):
            with self.subTest(v=v):
                c = build(**{K: v})
                want = 1 / (1 / (2 * v * 1e6) - 1 / 2e10)
                self.assertAlmostEqual(c['stand']['housing_stiffness_n_m'] / want, 1, places=12)
                self.assertAlmostEqual(modulus(c) / (v * 1e6), 1, places=9)
                self.assertNotIn('stretch_mill_modulus_n_m', c['stand'])

    def test_with_the_entered_contact_stiffness(self):
        c = build(**{K: 2500.0, C: 30000.0})
        self.assertAlmostEqual(modulus(c) / 2.5e9, 1, places=9)
        self.assertEqual(c['stand']['work_backup_contact_stiffness_n_m'], 3e10)

    def test_refused_at_and_above_half_the_contact_stiffness(self):
        for v in (10000.0, 12000.0):
            with self.subTest(v=v):
                err = refusal(**{K: v})
                self.assertEqual(err['question'], K)
                self.assertEqual(err['text'], (
                    f'Mill modulus of the whole stand: {v:.0f} kN/mm is too high beside the '
                    'work-roll to backup-roll contact stiffness of 20000 kN/mm (the starting '
                    'point\'s value). Enter less than 10000 kN/mm, or enter your own contact '
                    'stiffness.'))
        self.assertIsNone(refusal(**{K: 9999.0}))
        self.assertIn('of 21000 kN/mm. Enter less than 10500 kN/mm, or check the contact stiffness.',
                      refusal(**{K: 12000.0, C: 21000.0})['text'])

    def test_marking_the_typical_value_keeps_the_stand(self):
        c = build(origins={K: 'measured'})
        self.assertEqual(c['stand'], FOIL['case']['stand'])
        self.assertIn(f'measured: {NEW_KEY}', json.dumps(c['notes']).replace(
            'stand.housing_stiffness_n_m, ', ''))

    def test_both_given(self):
        c = build(**{K: 3000.0, H: 8571.4})                          # agree: the spring as entered
        self.assertEqual(c['stand']['housing_stiffness_n_m'], 8571.4e6)
        err = refusal(**{K: 3000.0, H: 7000.0})
        self.assertEqual(err['question'], K)
        self.assertIn('which gives 2593 kN/mm', err['text'])
        self.assertIn('Enter only one of the two', err['text'])

    def test_the_provenance_counts_one_value(self):
        text = build(**{K: 2500.0})['provenance']
        self.assertIn(f'0 measured, 1 estimated ({NEW_KEY} (estimated))', text)

    def test_the_line_under_the_other_one(self):
        self.assertEqual(bpl.drawing_model(build(**{K: 2500.7}))['stand'], {
            'modulus_line': '', 'housing_line': 'Used: 6669 kN/mm, worked out from the mill '
                                                'modulus you entered.'})
        self.assertEqual(bpl.drawing_model(build(**{H: 7000.0}))['stand'], {
            'housing_line': '', 'modulus_line': 'Used: 2593 kN/mm, worked out from the housing '
                                                'stiffness you entered.'})
        self.assertEqual(bpl.drawing_model(FOIL['case'])['stand'],
                         {'modulus_line': '', 'housing_line': ''})

    def test_a_housing_stiffer_than_the_roll_contact_is_said(self):
        """Above a quarter of the contact stiffness the modulus leaves a housing spring stiffer
        than the roll contact, which no stand of the project's notes has (the metallurgy and
        rolling review): accepted, with a line that says so."""
        line = bpl.drawing_model(build(**{K: 6000.0}))['stand']['housing_line']
        self.assertEqual(line, 'Used: 30000 kN/mm, worked out from the mill modulus you entered. '
                               'It is stiffer than the roll contact: check the mill modulus and '
                               'the contact stiffness.')
        self.assertNotIn('stiffer', bpl.drawing_model(build(**{K: 4900.0}))['stand']['housing_line'])


class ReopenedTest(unittest.TestCase):
    """The case of a run with an entered modulus, opened again as the starting point."""

    def setUp(self):
        self.run = bpl.file_preset(build(**{K: 2500.7}))
        self.housing = self.run['case']['stand']['housing_stiffness_n_m']

    def test_shown_as_typed(self):
        a = bpl.answers_from_case(self.run['case'])
        self.assertEqual((a['values'][K], a['origins'][K]), (2500.7, 'estimated'))
        self.assertEqual((a['values'][H], a['origins'][H]), (6669.0, 'preset'))

    def test_unchanged_answers_keep_the_spring_to_the_last_digit(self):
        c = bpl.case_from_answers(bpl.answers_from_case(self.run['case']), self.run)
        self.assertEqual(c['stand'], self.run['case']['stand'])

    def test_a_new_contact_stiffness_keeps_the_entered_modulus(self):
        c = build(self.run, **{C: 25000.0})
        self.assertAlmostEqual(modulus(c) / 2500.7e6, 1, places=9)
        self.assertNotEqual(c['stand']['housing_stiffness_n_m'], self.housing)

    def test_a_new_value_of_one_replaces_the_other(self):
        self.assertEqual(build(self.run, **{H: 7000.0})['stand']['housing_stiffness_n_m'], 7e9)
        self.assertAlmostEqual(modulus(build(self.run, **{K: 3000.0})) / 3e9, 1, places=9)
        # the page sets the other one back to the starting point's when one is given
        c = build(self.run, {K: 'preset'}, **{H: 7000.0})
        self.assertEqual(c['stand']['housing_stiffness_n_m'], 7e9)
        self.assertNotIn(NEW_KEY, json.dumps(c['notes']))
        entered = bpl.file_preset(build(**{H: 7000.0}))
        self.assertAlmostEqual(modulus(build(entered, **{K: 3000.0})) / 3e9, 1, places=9)


class OldMeaningTest(unittest.TestCase):
    def old(self, **values):
        """Answers as saved before the question existed."""
        a = bpl.answers_from_case(FOIL['case'])
        del a['values'][K], a['origins'][K]
        a['values'].update(values)
        a['origins'].update({k: 'measured' for k in values})
        return a

    def test_old_answers(self):
        self.assertEqual(bpl.case_from_answers(self.old(), FOIL)['stand'], FOIL['case']['stand'])
        for v in (4.5, 5500.0, 25000.0):
            with self.subTest(v=v):
                c = bpl.case_from_answers(self.old(**{H: v}), FOIL)
                self.assertEqual(c['stand'], dict(FOIL['case']['stand'],
                                                  housing_stiffness_n_m=v * 1e6))
                self.assertNotIn(NEW_KEY, json.dumps(c))

    def test_the_new_starting_value_beside_old_answers_changes_nothing(self):
        """The page sends every value it shows, the new question's too."""
        for v in (4.5, 5500.0):
            a = self.old(**{H: v})
            want = bpl.case_from_answers(copy.deepcopy(a), FOIL)
            a['values'][K], a['origins'][K] = 2308.0, 'preset'
            self.assertEqual(bpl.case_from_answers(a, FOIL), want)

    def test_case_files(self):
        """Every scenario with a stand: opened and built again, the same stand."""
        n = 0
        for path in sorted((ROOT / 'scenarios').glob('*.json')):
            case = json.loads(path.read_text(encoding='utf-8'))
            if not (isinstance(case, dict) and 'pass' in case and 'schedule' in case
                    and 'stand' in case):
                continue
            with self.subTest(path=path.name):
                p = bpl.file_preset(case)
                c = bpl.case_from_answers(bpl.answers_from_case(p['case']), p)
                self.assertEqual(c['stand'], case['stand'])
                n += 1
        self.assertGreater(n, 5)

    def sheet(self, **values):
        s = bs.make('causes', FOIL, tool_version='test')
        for r in s['rows']:
            if r['id'] in values:
                r['value'], r['origin'] = str(values[r['id']]), 'measured'
        return s

    def filled(self, sheet, start=None):
        a = start or {'way_in': 'causes', 'values': {}, 'origins': {}}
        rv = bs.judge(bs.read(bs.to_json(sheet)), a, FOIL, 'causes')
        return rv, bpl.case_from_answers(bs.apply(a, rv, 'causes'), FOIL)

    def test_an_old_sheet(self):
        s = self.sheet(**{H: 6400})
        s['rows'] = [r for r in s['rows'] if r['id'] != K]           # a sheet without the new row
        for start in (None, dict(bpl.answers_from_case(FOIL['case']), way_in='causes')):
            rv, c = self.filled(s, start)
            self.assertEqual([a['id'] for a in rv['accepted']], [H])
            self.assertEqual(c['stand']['housing_stiffness_n_m'], 6.4e9)

    def test_a_new_sheet(self):
        rv, c = self.filled(self.sheet(**{K: 2500}))
        self.assertEqual([a['id'] for a in rv['accepted']], [K])
        self.assertAlmostEqual(modulus(c) / 2.5e9, 1, places=9)

    def test_a_sheet_takes_the_place_of_the_answer_given_before(self):
        a = dict(bpl.answers_from_case(FOIL['case']), way_in='causes')
        a['values'][K], a['origins'][K] = 3000.0, 'estimated'
        _, c = self.filled(self.sheet(**{H: 6400}), a)
        self.assertEqual(c['stand']['housing_stiffness_n_m'], 6.4e9)


class ReportTest(unittest.TestCase):
    def whose(self, case):
        path = ROOT / 'artifacts' / 'band_diagnosis' / 'mill-data-demo.result.json'
        r = json.loads(path.read_text(encoding='utf-8'))
        for k in ('stand', 'notes', 'provenance'):
            r['inputs'][k] = case[k]
        return {q.id: (words, whose) for q, _, words, whose, _ in report_front._answers(r)
                if q.id in (K, H)}

    def test_the_derived_one_is_not_said_to_be_typical(self):
        base = PRESETS['example_mill_data']
        got = self.whose(build(base, **{K: 2500.0}))
        self.assertEqual(got[K], ('2500 kN/mm', 'given'))
        self.assertEqual(got[H], ('6667 kN/mm, worked out from the mill modulus', 'case'))
        got = self.whose(build(base, **{H: 7000.0}))
        self.assertEqual(got[H], ('7000 kN/mm', 'given'))
        self.assertEqual(got[K], ('2593 kN/mm, worked out from the housing stiffness', 'case'))


if __name__ == '__main__':
    unittest.main()
