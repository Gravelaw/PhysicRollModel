"""Issue 88, family 10: the trust notes ("How far to trust this").

Every sentence of ``band_plain.FLAGS`` and of the trust card within the budgets, at most five
notes visible, the screening status not said again in a note, a consequence shared by several
notes said once. ``tests/fixtures/page_text/flags-e489516.json`` holds every flag text the family
changed, old beside new: no number and no word that carries meaning is gone from any of them.
"""
from collections import Counter
import json
import os
import re
import subprocess
import shutil
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_faults as bfault
from physicroll import band_plain as bpl
from tests_browser import fixtures

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, 'tests', 'fixtures', 'page_text', 'flags-e489516.json')
VISIBLE, FOLD = bpl.VISIBLE_WORDS, bpl.FOLD_WORDS
# flag texts kept over the visible budget on purpose: {flag: why}. None is needed.
KEPT_LONG = {}
KEPT_LONG_COUNT = 0
# the screening status: the top bar and the headline card say it
STATUS = re.compile(r'compared with (?:a mill|plant data)|screening (?:result|model|tool)|'
                    r'not a finding', re.I)
# not drawn as a note on any page (a rule-based result has no list of notes): the report's words
STATUS_KEPT = {bfault.FLAG}
# the words a sentence can lose or gain when it is cut in two: joints, articles, pronouns
JOINTS = set('a an and are as because by comes depending depends does for from go hold held in is it '
             'neither not of on one ones reason recommend result same says share shown shows so such '
             'that the therefore these they this to was which with'.split())


# corrected in the two role reviews of 2026-12-23, not only reworded: the words gone and the words
# new of each, beside the joints; its hedges ("none", "no", "may" ...) are still counted below
CORRECTED = {
    # one source is three to seven times lower, the other brackets the cited 0.027
    'FLOW_STRESS_RATE_TEMPERATURE_FACTOR_APPLIED': (
        'disagree factor other published seven sources three two',
        '0.017 0.027 0.031 1000 another at finds foil gives h18 h19 or rates s second seventh source '
        'stock temper third to up'),
    # which aluminium-iron alloys, and "high-purity aluminium" for "grades"
    'NEGATIVE_LATE_HARDENING_SLOPE_WORK_SOFTENING': (
        'grades', '8021 8079 alloys aluminium matrix type'),
    # what is compared: a pass's flow stress with the finished foil's minimum tensile strength
    'CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE': (
        'published strength', "at flow pass quantity standard's stress tensile two"),
    # the unit, and what the claim rests on
    'COIL_ABOVE_ELONGATION_DECAY_TEMPERATURE': (
        'c published time where', 'applicant patents report then two weeks °c'),
    # one name per thing
    'LOCAL_STATE_COMPUTED': ('metal strength', 'flow stress'),
    'WINDING_LANE_SLACK': ('wraps', 'laps'),
    'ENTRAINED_AIR_FILM_EXCEEDS_STRIP_THICKNESS': ('wraps', 'film laps'),
    # the process review: which numbers assume an open gap and which include the roll contact
    'KISS_STIFFNESS_NOT_MODELLED_ZERO_USED': ('modelled', 'do gauge model sensitivities'),
    'CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED': (
        'assumes tool',
        'assume contact entered force forward includes its model power roll roll-gap slip stack '
        'torque where'),
}
CORRECTED_COUNT = 9
# sentences whose statement was wrong, not its words: the one published foil torque is higher than
# the model's, so the power is no upper estimate (council review of 2026-12-29, finding 8)
# SPEC29 A12 (the foil science review): the slip is judged against what a producer plans at the
# gauge, and the foil models have their own names, neither the default nor the second
FACT_CHANGED = {'POWER_FROM_FOIL_BITE_WITH_LARGE_SLIP',
                'FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL',
                'THIN_PASS_SECOND_FOIL_MODEL_FALLBACK'}


def table():
    with open(TABLE, encoding='utf-8') as fh:
        return json.load(fh)


def sentence_words(text):
    """The words of each sentence of ``text`` (``bpl._SENTENCE``)."""
    return [bpl._n_words(x) for x in bpl._SENTENCE.split(text)] if text else [0]


def tokens(text):
    return Counter(w.lower() for w in re.findall(r"[\w.'%°-]*[\w%]", text))


def summaries():
    for name in [*fixtures.DEMOS, *fixtures.THIN_DEMOS]:
        yield name, bpl.plain_summary(fixtures.committed(name))


class FlagSentences(unittest.TestCase):
    def test_every_flag_text_is_within_the_visible_budget(self):
        long = {f for f, texts in bpl.FLAGS.items()
                if max(n for t in texts for n in sentence_words(t)) > VISIBLE}
        self.assertEqual(long, set(KEPT_LONG))
        self.assertEqual(len(KEPT_LONG), KEPT_LONG_COUNT)

    def test_no_flag_text_repeats_the_screening_status_or_rules(self):
        for f, texts in bpl.FLAGS.items():
            for t in texts:
                if f not in STATUS_KEPT:
                    self.assertIsNone(STATUS.search(t), (f, t))
                self.assertNotRegex(t, r'(?i)\bverdict|\brejected|[a-z]_[a-z]|\b[A-Z]+_[A-Z]')

    def test_the_table_of_changes_is_what_the_app_says(self):
        for f, x in table().items():
            self.assertEqual(list(bpl.FLAGS[f]), x['new'], f)
            self.assertNotEqual(x['old'], x['new'], f)

    def test_nothing_is_lost_from_a_changed_sentence(self):
        """The same numbers, the same "may", "only" and "at least", and no other word gone or
        added than the joints of a sentence that was cut in two."""
        self.assertEqual(len(CORRECTED), CORRECTED_COUNT)
        for f, x in table().items():
            if f in FACT_CHANGED:
                continue
            old, new = (tokens(' '.join(x[k])) for k in ('old', 'new'))
            with self.subTest(flag=f):
                if f in CORRECTED:
                    self.assertEqual(
                        tuple(set(x) - JOINTS for x in (old - new, new - old)),
                        tuple(set(x.split()) - JOINTS for x in CORRECTED[f]))
                else:
                    self.assertEqual(set((old - new) + (new - old)) - JOINTS - {
                        'disagree', 'effect', 'film', 'heat', 'second', 'model', 'models', 'lane'},
                        set())
                for w in ('may', 'would', 'cannot', 'only', 'least', 'more', 'less', 'no', 'nobody',
                          'nothing', 'none', 'never', 'upper', 'rough', 'indicative'):
                    self.assertEqual(old[w], new[w], w)

    def test_a_changed_sentence_keeps_its_place_among_the_notes(self):
        def rank(t):
            return bpl.note_rank({'action': bpl.needs_action(t[1]), 'text': t[0],
                                  'what_to_do': t[1]})
        for f, x in table().items():
            self.assertEqual(rank(x['old']), rank(x['new']), f)


class TrustCard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.all = dict(summaries())

    def test_visible_notes(self):
        for name, s in self.all.items():
            ns = s['notes_screen']
            with self.subTest(result=name):
                self.assertLessEqual(len(ns['shown']), 5)
                for n in ns['shown'] + ns['folded']:
                    for t in [n['text'], n['what_to_do'], *n.get('items', [])]:
                        self.assertLessEqual(max(sentence_words(t)), VISIBLE, t)
                        self.assertIsNone(STATUS.search(t), t)

    def test_the_other_texts_of_the_card(self):
        for t in (*bpl.STANDING_LIMITATIONS, *bpl.SETUP_STANDING):       # visible
            self.assertLessEqual(max(sentence_words(t)), VISIBLE, t)
            self.assertNotRegex(t, r'(?i)\bverdict|\brejected')
        for t in (bpl.TRUST_RULE, bpl.FAULT_TRUST_RULE):                 # behind "The rule"
            self.assertLessEqual(max(sentence_words(t)), FOLD, t)
        for name, s in self.all.items():
            for r in (s.get('trust') or {}).get('reasons', []):
                # a list of names over 80 characters is behind "Which ones" (``trustBox``)
                self.assertLessEqual(max(sentence_words(re.sub(r': .{80,}$', '.', r['text']))),
                                     VISIBLE, name)
            for x in s.get('not_assessable') or []:
                self.assertLessEqual(max(sentence_words(f'{x["what"]}: {x["why"]}')), VISIBLE)
            b = s['spray_bands']
            for t in [b['basis'], b['note'], *(x['text'] for x in b['bands'])] if b else ():
                self.assertLessEqual(max(sentence_words(t)), FOLD, (name, t))

    def test_the_rule_names_every_cap(self):
        """The rule of the level as the sentences the page lists: what it said in one sentence."""
        rule = bpl.TRUST_RULE
        self.assertEqual((rule.count('LOW if '), rule.count('MODERATE if ')), (6, 3))
        for x in ('the inputs are synthetic', 'left at the typical value', 'marked as your own',
                  'fewer than half', 'no orientation', 'nothing leads', 'could not compute the pass',
                  'not credible', 'a part of the screening failed', '50 to 79 %', 'tie for the lead',
                  'less than 3 points', 'experimental foil roll-gap model',
                  'extended roll-gap range', 'closed-gap rolling', 'literature alloy suggestion',
                  'Never higher than FAIR'):
            self.assertIn(x, rule)

    def test_one_consequence_is_said_once_with_its_reasons(self):
        for name, s in self.all.items():
            notes = s['notes_screen']['shown'] + s['notes_screen']['folded']
            asks = Counter(n['what_to_do'] for n in notes if n['action'])
            self.assertEqual([a for a, k in asks.items() if k > 1], [], name)
            for n in notes:
                if 'items' in n:
                    self.assertGreater(len(n['items']), 1)
                    self.assertEqual(n['items'], [bpl.FLAGS[f][0] for f in n['flags']])
        rough = next(n for n in self.all['setup-check-demo']['notes_screen']['shown']
                     if 'items' in n)
        self.assertEqual((len(rough['items']), rough['what_to_do'], rough['rank']),
                         (2, 'Read the roll-gap numbers as rough.', 0))

    def test_each_group_says_what_its_flags_say(self):
        for fs, lead, todo in bpl.FLAG_LISTS:
            self.assertEqual({bpl.FLAGS[f][1] for f in fs}, {todo})
            self.assertTrue(lead.endswith(':'))
        pair = bpl.trust_notes(bpl._flags_plain({'flags': [
            'CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE',
            'FINAL_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE']}))
        self.assertEqual(len(pair['shown']), 1)
        self.assertIn('the final pass among them', pair['shown'][0]['text'])
        # one flag of a group alone keeps its own sentence
        for f in ('CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE',
                  'THIN_GAUGE_BELOW_REVIEWED_SLAB_DOMAIN'):
            one = bpl.trust_notes(bpl._flags_plain({'flags': [f]}))['shown'][0]
            self.assertEqual((one['text'], 'items' in one), (bpl.FLAGS[f][0], False))

    def test_the_page_lists_the_rule(self):
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed')
        js = assets.APP_JS
        code = js[js.index('function ruleHtml('):js.index('function trustBox(')]
        out = subprocess.run([node, '-e', 'function esc(x){return x;}' + code
                              + f'console.log(ruleHtml({json.dumps(bpl.TRUST_RULE)}));'],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        items = re.findall(r'<li>(.*?)</li>', out.stdout)
        self.assertEqual(len(items), 10)
        self.assertEqual(' '.join([re.search(r'<p[^>]*>(.*?)</p>', out.stdout)[1], *items]),
                         bpl.TRUST_RULE)


if __name__ == '__main__':
    unittest.main()
