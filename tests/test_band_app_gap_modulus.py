"""Issue 65, defect 1: the gap-mode choice "With a mill stiffness I enter" asks for the stiffness.

The question "How the roll gap is held on this pass" offers ``supplied_modulus``; the engine
(``foil_gauge.validate``) refuses that mode without
``foil_gauge_control.effective_mill_modulus_n_m``. The app now asks the stiffness (kN/mm, no
default) as a question shown only with that choice: filled, the case is accepted; empty, the
check names it in plain words; with another choice a value left in it is not used. The data
sheet carries it as it carries every question shown only with another answer. No engine run.
Software verification of the interface only.
"""
import copy
import unittest

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from tests.test_band_app import EXAMPLES
from tests.test_band_app_recipe import plain_problems

QID = 'gap_mill_stiffness'
KEY = 'foil_gauge_control.effective_mill_modulus_n_m'
# the gauge-control answers the engine needs besides the gap mode (typical-looking, not a mill's)
LOOP = {'gauge_distance': 2.0, 'tension_loop_bandwidth': 5.0, 'tension_trim_limit': 10.0,
        'gauge_response': 50.0}


def preset(pid='foil_mill'):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def answers(p, **values):
    a = bpl.answers_from_case(p['case'])
    a['values'].update(LOOP, **values)
    return a


class QuestionTest(unittest.TestCase):
    def test_the_stiffness_belongs_to_the_choice(self):
        q = bpl.QUESTION_BY_ID[QID]
        self.assertEqual(q.key, KEY)
        self.assertEqual(bpl.QUESTION_BY_KEY[KEY].id, QID)
        self.assertEqual((q.kind, q.unit, q.unknown), ('number', 'kn_mm', 'null'))   # no default
        self.assertFalse(q.origin_tracked)
        self.assertFalse(q.ask_first)
        self.assertEqual(q.show_if, ('gap_mode', ('supplied_modulus',)))
        self.assertIn(('supplied_modulus', 'With a mill stiffness I enter'),
                      bpl.QUESTION_BY_ID['gap_mode'].choices)
        # in the gauge-control group, right after the choice it belongs to
        ids = next(g[3] for g in bpl.ADDON_GROUPS if g[0] == 'gauge_control')
        self.assertEqual(ids[ids.index('gap_mode') + 1], QID)
        self.assertEqual(bpl.ADDON_BY_QUESTION[QID], 'gauge_control')
        # the engine's accepted range, in SI
        self.assertEqual((q.lo_si, q.hi_si), (0.0, 1e12))
        self.assertEqual(bpl.unit_label(q.unit), 'kN/mm')
        self.assertEqual(bpl.to_si(4500.0, q.unit), 4.5e9)
        # plain words: what it is and where it comes from
        self.assertIn('force needed to open the loaded roll gap by 1 mm', q.help)
        self.assertIn('mill builder\'s data', q.help)
        self.assertIn('stiffness test', q.help)
        self.assertEqual(plain_problems([q.wording, q.full_help]), [])
        d = q.to_dict()
        self.assertEqual(d['show_if'], {'question': 'gap_mode', 'values': ['supplied_modulus']})
        self.assertEqual(d['unit_label'], 'kN/mm')


class CaseTest(unittest.TestCase):
    def test_filled_the_engine_accepts_the_case(self):
        p = preset()
        c = bpl.case_from_answers(answers(p, gap_mode='supplied_modulus', **{QID: 4500.0}), p)
        fgc = c['foil_gauge_control']
        self.assertEqual(fgc['gap_mode'], 'supplied_modulus')
        self.assertEqual(fgc['effective_mill_modulus_n_m'], 4.5e9)
        ok = bd.validate_case(copy.deepcopy(c))['foil_gauge_control']
        self.assertEqual(ok['effective_mill_modulus_n_m'], 4.5e9)
        # and back: the form shows what the case holds
        back = bpl.answers_from_case(c)['values']
        self.assertEqual((back['gap_mode'], back[QID]), ('supplied_modulus', 4500.0))
        # the app's own check builds it too
        case, _, _ = band_app.RunStore.build_case(
            answers(p, gap_mode='supplied_modulus', **{QID: 4500.0}), p)
        self.assertEqual(case['foil_gauge_control']['effective_mill_modulus_n_m'], 4.5e9)

    def test_empty_the_check_names_it_in_plain_words(self):
        p = preset()
        a = answers(p, gap_mode='supplied_modulus')
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(copy.deepcopy(a), p)
        self.assertEqual(cm.exception.question, QID)
        with self.assertRaises(band_app.RequestError) as cm:
            band_app.RunStore.build_case(a, p)
        err = cm.exception
        self.assertEqual((err.status, err.question, err.step), (400, QID, 'mill'))
        self.assertIn('Mill stiffness for the gauge control', err.text)
        self.assertIn('with a mill stiffness you enter', err.text)
        for raw in ('effective_mill_modulus', 'foil_gauge_control', 'supplied_modulus',
                    'gap_mode', 'not accepted'):
            self.assertNotIn(raw, err.text)

    def test_other_choices_do_not_use_it(self):
        p = preset()
        for mode in ('constant_force', 'position'):
            c = bpl.case_from_answers(answers(p, gap_mode=mode, **{QID: 4500.0}), p)
            self.assertEqual(c['foil_gauge_control']['gap_mode'], mode)
            self.assertIsNone(c['foil_gauge_control'].get('effective_mill_modulus_n_m'))
            bd.validate_case(copy.deepcopy(c))
            # left unanswered the case is as before the question existed
            c0 = bpl.case_from_answers(answers(p, gap_mode=mode), p)
            self.assertEqual(c0['foil_gauge_control'], c['foil_gauge_control'])

    def test_outside_the_range_is_refused_in_plain_words(self):
        p = preset()
        with self.assertRaises(bpl.AnswerError) as cm:
            bpl.case_from_answers(answers(p, gap_mode='supplied_modulus', **{QID: -1.0}), p)
        self.assertEqual(cm.exception.question, QID)
        self.assertEqual(str(cm.exception),
                         'Mill stiffness for the gauge control: -1 kN/mm is too low. Enter 0 to '
                         '1000000 kN/mm.')


class SheetTest(unittest.TestCase):
    """The data sheet carries the stiffness like every question shown only with another
    answer: its row says when it is asked, and read back it is used only with that choice."""

    def sheet(self, **values):
        p = preset()
        s = bs.make('causes', p, None, ['gauge_control'], {'values': {}},
                    tool_version='physicroll test', made='2026-12-07')
        for qid, v in values.items():
            next(r for r in s['rows'] if r['id'] == qid)['value'] = v
        return s

    def review(self, sheet):
        p = preset()
        a = dict(bpl.answers_from_case(p['case']), way_in='causes')
        a['values'].update(LOOP)

        def check(ans):
            try:
                band_app.RunStore.build_case(ans, p)
            except band_app.RequestError as exc:
                return (exc.question or '', exc.text)
            return None
        return bs.judge(bs.read(bs.to_xlsx(sheet)), a, p, 'causes', check=check)

    @staticmethod
    def one(rv, qid):
        for key in ('accepted', 'look', 'unused'):
            for x in rv[key]:
                if x['id'] == qid:
                    return key, x
        return None, None

    def test_the_row_of_the_sheet(self):
        r = next(r for r in self.sheet()['rows'] if r['id'] == QID)
        self.assertEqual((r['group'], r['unit'], r['default']),
                         ('Gauge control and coil run-out', 'kN/mm', 'none'))
        self.assertEqual(r['only_if'], 'only if "How the roll gap is held on this pass" is '
                                       '"With a mill stiffness I enter"')
        ids = [r['id'] for r in self.sheet()['rows']]
        self.assertEqual(ids[ids.index('gap_mode') + 1], QID)

    def test_read_back_with_and_without_the_choice(self):
        rv = self.review(self.sheet(gap_mode='With a mill stiffness I enter', **{QID: '4500'}))
        self.assertEqual(self.one(rv, QID)[0], 'accepted')
        self.assertEqual(self.one(rv, QID)[1]['value'], 4500.0)
        rv = self.review(self.sheet(gap_mode='Held gap position', **{QID: '4500'}))
        key, x = self.one(rv, QID)
        self.assertEqual((key, x['status']), ('unused', 'hidden'))


if __name__ == '__main__':
    unittest.main()
