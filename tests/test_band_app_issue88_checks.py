"""Issue 88, family 6: "What to check next" of a band result and the checks of its 20 causes.

One list stands behind "Check first" (its first five) and the card "What to check next" (all of
it): each check verb first, one action, at most 16 words, tagged with its cause and that cause's
standing; the open ones by standing, then the answered ones. Every long text is in the fold of
its check. Pinned over the six band worked examples and the results where causes tie. The page is
measured in ``tests_browser``. Software verification of the interface only.
"""
import copy
import json
import re
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_history as bh
from physicroll import band_plain as bpl
from physicroll import report_front
from tests.test_band_app_issue88_first_screen import ARTIFACTS, CHECK_WORDS, VERBS, words
from tests.test_band_plain import all_results
from tests_browser import fixtures

BANDS = [n for n, (_, way) in fixtures.DEMOS.items() if way == 'causes']
TIED = ('dry-run-18um', 'dry-run-12um')
VISIBLE = 5
# the order of the checks of each worked example, by the first words of each
BATTERY = ['Record whether the marks', 'Measure the entry', 'Change the entry or exit',
           'Change the exit tension',
           'Change the ironing-roll', 'Change the exit air', 'Log the oil', 'Scan the profile',
           'Record whether the bands', 'Log the coil', 'Measure the wetting', "Check each nozzle's",
           'Compare the online', 'Log the coolant']
ORDER = {
    'battery-foil-demo': BATTERY, 'realistic-header-demo': BATTERY, 'mill-data-demo': BATTERY,
    'bearing-order-demo': ['Log chock', 'Look at', 'Measure the mark'],
    'lengthwise-bands-demo': ['Record whether the marks', 'Log the coolant', 'Change the entry or exit',
                              'Scan the profile', "Check each nozzle's"],
    'thin-gauge-chatter-demo': ['Measure the mark spacing at two', 'Look at',
                                'Measure the mark spacing at the start']}


class Checks(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.results = {n: json.loads((ARTIFACTS / f'{n}.result.json').read_text(encoding='utf-8'))
                       for n in BANDS}
        cls.results.update({n: all_results()[n] for n in TIED})
        cls.sums = {n: bpl.plain_summary(r) for n, r in cls.results.items()}

    def test_the_six_band_examples_are_covered(self):
        self.assertEqual(len(BANDS), 6)
        self.assertEqual(set(ORDER), set(BANDS))

    def test_every_check_keeps_the_budget(self):
        for name, s in self.sums.items():
            shorts = [c['short'] for c in s['check_rows']]
            self.assertEqual(len(set(shorts)), len(shorts), name)          # none twice
            for t in shorts:
                with self.subTest(result=name, check=t):
                    self.assertLessEqual(len(words(t)), CHECK_WORDS)
                    self.assertIn(t.split()[0], VERBS)
                    self.assertNotIn(';', t)
                    self.assertNotRegex(t, r'(?i)verdict|rejected|[a-z]_[a-z]|\bpitch\b')

    def test_the_order_is_the_standing_of_the_cause(self):
        last = len(bpl.STANDING_ORDER)
        for name, s in self.sums.items():
            rows = s['check_rows']
            with self.subTest(result=name):
                done = [c['answered'] for c in rows]
                self.assertEqual(done, sorted(done))
                standing = {c['id']: c['standing'] for c in s['causes']}
                for want in (False, True):
                    part = [c for c in rows if c['answered'] is want]
                    order = [bpl.STANDING_ORDER.index(c['standing']) if c['cause_id'] else last
                             for c in part]
                    self.assertEqual(order, sorted(order))
                for c in rows:
                    if c['cause_id']:
                        self.assertEqual(c['standing'], standing[c['cause_id']])
                        self.assertEqual(c['cause'], bpl.CAUSES[c['cause_id']][0])
                    else:
                        self.assertEqual(c['cause'], bpl.NO_CAUSE_TAG)

    def test_the_order_of_each_worked_example(self):
        for name, want in ORDER.items():
            got = [c['short'] for c in self.sums[name]['check_rows']]
            with self.subTest(result=name):
                self.assertEqual(len(got), len(want))
                for g, w in zip(got, want):
                    self.assertTrue(g.startswith(w), (g, w))

    def test_first_screen_card_and_report_page_agree(self):
        """Also with changes named: open checks, the changes' checks, answered checks."""
        cases = dict(self.results)
        for name in ('bearing-order-demo', 'thin-gauge-chatter-demo', 'battery-foil-demo'):
            r = copy.deepcopy(self.results[name])
            r['inputs']['observation']['changes_before_start'] = ['oil_changed', 'spray_work']
            cases[name + ' with changes'] = r
        for name, r in cases.items():
            s = bpl.plain_summary(r)
            rows = s['check_rows']
            with self.subTest(result=name):
                self.assertEqual([c['short'] for c in s['headline']['checks']
                                  if not c.get('beyond')],
                                 [c['short'] for c in rows if c['standing_words']
                                  != bpl.CHANGE_TAG][:VISIBLE])
                page = report_front._checks(s)
                self.assertEqual(re.findall(r'<li>(.*?) <span', page),
                                 [report_front._e(c['short'])
                                  for c in rows[:report_front.MAX_CHECKS]])
                if 'changes' in name:
                    hist = [i for i, c in enumerate(rows) if c['standing_words'] == bpl.CHANGE_TAG]
                    self.assertEqual([rows[i]['short'] for i in hist],
                                     [bh.SHORT_CHECKS[k] for k in ('oil_changed', 'spray_work')])
                    self.assertFalse(any(c['answered'] for c in rows[:hist[0]]))
                    self.assertTrue(all(c['answered'] for c in rows[hist[-1] + 1:]))

    def test_the_page_draws_one_list(self):
        js = assets.APP_JS
        first = js[js.index('function firstChecks('):js.index('var FIRST_CLASS')]
        card = js[js.index('function nextChecks('):js.index('function historyCard(')]
        for part in (first, card):
            self.assertIn('checkRows(sum)', part)
        self.assertIn('rows.slice(0, 5)', card)
        self.assertIn('rows.slice(5)', card)
        self.assertIn('checkFold(', card)

    # ------------------------------------------------------------------ nothing is lost
    def test_every_long_text_is_behind_its_check(self):
        for name, s in self.sums.items():
            rows = s['check_rows']
            said = {t for c in rows for t in [c['short'], *c['full']]}
            with self.subTest(result=name):
                for c in s['next_checks']:
                    self.assertIn(c['text'], said)
                asked = {q for c in rows for q in c['questions']}
                self.assertLessEqual({q for c in s['next_checks'] for q in c['questions']}, asked)
                for c in rows:
                    self.assertNotIn(c['short'], c['full'])        # no fold that says the same

    def test_two_readings_with_two_questions_are_two_checks(self):
        s = self.sums['battery-foil-demo']
        text = next(c['text'] for c in s['next_checks'] if 'blow-off' in c['text'])
        rows = [c for c in s['check_rows'] if text in c['full']]
        self.assertEqual([c['questions'] for c in rows], [['ironing_roll'], ['air_blowoff']])
        for c in rows:
            self.assertIn('on its own', c['short'])              # "one at a time" is kept
        # one of them answered: the other stays open
        r = copy.deepcopy(self.results['battery-foil-demo'])
        r['inputs']['observation']['changes_with_ironing_roll_pressure'] = True
        done = {c['questions'][0]: c['answered'] for c in bpl.plain_summary(r)['check_rows']
                if text in c['full']}
        self.assertEqual(done, {'ironing_roll': True, 'air_blowoff': False})

    # ------------------------------------------------------------------ the causes' own checks
    def test_every_cause_shows_its_own_check_in_the_same_words(self):
        self.assertEqual(len(bd.HYPOTHESIS_IDS), 20)
        for name, s in self.sums.items():
            tests = {h['id']: h['confirming_test'] for h in self.results[name]['hypotheses']}
            with self.subTest(result=name):
                self.assertEqual({c['id'] for c in s['causes']}, set(bpl.SHORT_CHECKS))
                short = {c['id']: c['short_check'] for c in s['causes']}
                self.assertEqual(len(set(short.values())), 20)
                for c in s['causes']:
                    self.assertLessEqual(len(words(c['short_check'])), CHECK_WORDS)
                    self.assertIn(c['short_check'].split()[0], VERBS)
                    self.assertEqual(c['how_to_check'], 
                                     bpl.mill_words(bpl.words(tests[c['id']])))
                for c in s['check_rows']:
                    if c['own']:
                        self.assertEqual(c['short'], short[c['cause_id']])
        js = assets.APP_JS
        detail = js[js.index('function causeDetail('):js.index('var PEND')]
        self.assertIn('esc(c.short_check || c.how_to_check)', detail)
        self.assertIn('[c.how_to_check]', detail)

    def test_conditions_that_change_what_is_done_stay_visible(self):
        short, line = bpl.SHORT_CHECKS, dict(bpl.SHORT_LINES)
        for t, kept in (
                (short['third_octave_self_excited_chatter'], 'two steady speeds'),
                (short['foil_tension_lines'], 'in small steps within your tension limits'),
                (short['fifth_octave_roll_stack_resonance'], 'in a speed ramp'),
                (short['order_locked_drive_or_bearing_excitation'], 'in a speed ramp'),
                (short['coil_or_mandrel_locked_marks'], 'start and end'),
                (short['yield_point_bending_marks'], 'incoming strip'),
                (line['two clearly different steady speeds'], 'at least 20 % apart'),
                (line['three consecutive coils'], 'three consecutive coils'),
                (line['Log the coil temperature'], 'before and after the final pass')):
            self.assertIn(kept, t)

    def test_no_long_text_holds_a_safety_condition_the_short_one_drops(self):
        """One of the engine's checks says when the mill must stand: the spray footprint check, at
        standstill (SPEC29 A8). Its short forms say it too; no other check has such a condition."""
        condition = r'(?i)\bstopp|\bstandstill|\bstand still|lock(ed)? ?out|reduced speed|\bsafe'
        spray, seen = 'Spray footprint check', set()
        for short in (bpl.SHORT_CHECKS['nozzle_thermal_stripe'], dict(bpl.SHORT_LINES)[spray]):
            self.assertIn('at standstill', short)
        for name, r in self.results.items():
            for t in ([h['confirming_test'] for h in r['hypotheses']]
                      + r['recommended_next_measurements']):
                if t.startswith(spray):
                    seen.add(name)
                    self.assertIn('at standstill', t, name)
                    self.assertNotRegex(t.replace('at standstill', ''), condition, (name, t))
                else:
                    self.assertNotRegex(t, condition, (name, t))
        self.assertEqual(seen, set(self.results))

    def test_listed_in_the_verify_script(self):
        t = (ARTIFACTS.parents[1] / 'docs' / 'dev' / 'gap-implementation'
             / 'verify_tests.sh').read_text()
        i = t.index('tests.test_band_app_issue88_checks')
        self.assertNotIn('\n', t[i:t.index('2>&1 &', i)])


if __name__ == '__main__':
    unittest.main()
