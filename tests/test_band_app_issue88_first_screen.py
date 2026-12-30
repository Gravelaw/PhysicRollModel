"""Issue 88: the first screen of a result, held to its word budgets.

The headline card of all three result types (bands, a rule-based fault, a set-up) shows at most
90 words: what was screened, the result, one statement of what it is and is not, and the trust
level (on a set-up result: what stands in for one). Every other text is in the card's fold "More
about this result". Under it the first checks of a band or rule-based result: at most five, verb
first, at most 16 words, each with its cause and that cause's standing.

Pinned here: the budgets over the eleven worked examples and one case per rule-based kind; the
short form of every check beside its long one; the order of the first checks; that nothing the
card showed before is lost (the long texts stay in the summary and the page draws each); the
summary's shape at its top level. The browser counts the words actually visible in
``tests_browser/test_first_screen.py``. Software verification of the interface only.
"""
import copy
import json
from pathlib import Path
import re
import unittest
from unittest import mock

from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_history as bh
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_width as bw
from tests import test_band_app_issue100 as issue100
from tests.test_band_plain import all_results
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'
KINDS = tuple(k for k in bf.KIND_IDS if bf.rules_of(k))
HEADLINE_WORDS, SENTENCE_WORDS, CHECK_WORDS = 90, 30, 16
# the first words the short checks may start with (all of them verbs in the imperative)
VERBS = {'Anneal', 'Change', 'Check', 'Clean', 'Compare', 'Count', 'Examine', 'Feel', 'Find',
         'Inspect', 'Lay', 'Log', 'Look', 'Lower', 'Map', 'Measure', 'Note', 'Raise', 'Read',
         'Record', 'Roll', 'Scan', 'Scrape', 'See', 'Step', 'Strike', 'Survey', 'Test', 'Trace',
         'Unwind', 'Vary', 'Walk', 'Weigh', 'Wipe', 'Work'}
# the page's own words of the card, beside the summary's
BAND_FIXED = ('Why, and the rule', 'More about this result')
SETUP_FIXED = ('Set-up check', 'last checked pass,', 'Notes', 'More about this result')


def words(text):
    """The words as the page is counted: a token with a letter or a digit."""
    return re.findall(r'\S*[A-Za-z0-9]\S*', text)


def sentences(text):
    return [s for s in re.split(r'(?<=[.!?]) ', text) if s]


def results():
    """{name: (result, way in)}: the eleven worked examples, one case per rule-based kind."""
    out = {}
    for name, (_, way) in fixtures.DEMOS.items():
        r = json.loads((ARTIFACTS / f'{name}.result.json').read_text(encoding='utf-8'))
        if way == 'setup':
            r['path'] = 'setup'
        out[name] = (r, way)
    base = out['battery-foil-demo'][0]['inputs']
    for kind in KINDS:
        case = copy.deepcopy(base)
        case['observation']['fault_kind'] = kind
        out['kind-' + kind] = (bd.diagnose(case), 'faults')
    return out


class FirstScreen(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.results = results()
        cls.sums = {n: (bpl.plain_summary(r), way) for n, (r, way) in cls.results.items()}

    def card(self, s, way):
        """Every text of the headline card that is visible with its fold closed."""
        if way == 'setup':
            v = s['setup_view']
            hl = v['headline']
            scoped = bool(v['scope_short'])          # a banner sends the counts to the fold
            return [v['product']['name'].split(' (')[0] if scoped else v['product']['name'],
                    v['scope_short'], v['doubled_short'], hl['short'], hl['conditions'],
                    '' if v['scope_sentence'] or v['doubled_sentence'] else v['closest_counts'],
                    v['route']['line'], v['statement'],
                    v['trust_short'] if scoped else v['trust_line'], *SETUP_FIXED]
        hl = s['headline']
        level = {'LOW': 'Low', 'MODERATE': 'Moderate', 'FAIR': 'Fair'}[s['trust']['level']]
        return [hl['screened'], hl.get('lead') or hl['text'], hl['also'], *hl['limits'],
                hl['statement'], f'Trust level: {level}.', s['trust']['short'], *BAND_FIXED]

    def test_all_types_and_kinds_are_covered(self):
        ways = [w for _, w in self.sums.values()]
        self.assertEqual((ways.count('causes'), ways.count('setup'), ways.count('faults')),
                         (6, 5, 10))

    def test_the_headline_card_is_at_most_90_words(self):
        for name, (s, way) in self.sums.items():
            with self.subTest(result=name):
                n = sum(len(words(t)) for t in self.card(s, way))
                self.assertGreater(n, 30)
                self.assertLessEqual(n, HEADLINE_WORDS, self.card(s, way))

    def test_a_setup_card_with_banners_keeps_the_budget(self):
        """The scope banner and the "doubled" banner, alone and together, over every product with
        a scope statement: at most 90 words, each condition on the card in one short sentence,
        its full sentence in the fold."""
        scoped = {p.id for p in bprod.products() if p.single_stand_scope}
        self.assertEqual(set(bpl.SCOPE_SHORT), scoped)
        cases = {(d, None, None): fixtures.committed(d) for d in fixtures.THIN_DEMOS}
        for demo, (_, way) in fixtures.DEMOS.items():
            for pid in sorted(scoped) if way == 'setup' else ():
                for dbl in ('yes', 'no'):       # the catalogue answers it for these products
                    cases[demo, pid, dbl] = fixtures.with_banners(demo, pid, dbl)
        self.assertEqual({bprod.product(i).final_pass_doubled for i in scoped}, {'no'})
        cases['the last pass unanswered', None, None] = issue100.Item3Doubled(
            'test_item3_the_result_says_it_first').result()
        both = 0
        for key, r in cases.items():
            s = bpl.plain_summary(r)
            v, card = s['setup_view'], self.card(s, 'setup')
            with self.subTest(case=key):
                self.assertLessEqual(sum(len(words(t)) for t in card), HEADLINE_WORDS, card)
                for t in card:
                    for x in sentences(t):
                        self.assertLessEqual(len(words(x)), SENTENCE_WORDS)
                self.assertEqual(bool(v['scope_short']), bool(v['scope_sentence']))
                self.assertEqual(bool(v['doubled_short']), bool(v['doubled_sentence']))
                both += bool(v['scope_short'] and v['doubled_short'])
                if v['doubled_short']:
                    self.assertTrue(v['doubled_sentence'].startswith(
                        v['doubled_short'].rstrip('.')))
                    self.assertRegex(v['doubled_short'], 'checked as an estimate|not checked')
                self.assertNotIn(' values, ', v['trust_short'])
        self.assertEqual(both, 5 * 4)
        js = assets.APP_JS
        top = js[js.index('function setupTop('):js.index('function offerCard(')]
        for t in ('esc(b[1])', 'counts', 'esc(v.trust_line)', 'esc(v.product.name)'):
            self.assertRegex(top, r'more \+= [^\n]*' + re.escape(t))

    def test_no_sentence_is_over_30_words(self):
        for name, (s, way) in self.sums.items():
            shown = self.card(s, way)
            if way == 'setup':
                shown += [s['setup_view']['marks_line'], s['setup_view']['friction_line']]
                self.assertLessEqual(len(words(s['setup_view']['marks_line'])), 20)
            else:
                shown += [c['short'] for c in s['headline']['checks']]
            for t in shown:
                for x in sentences(t):
                    with self.subTest(result=name, sentence=x):
                        self.assertLessEqual(len(words(x)), SENTENCE_WORDS)

    def test_the_screening_caveat_is_said_once(self):
        for name, (s, way) in self.sums.items():
            with self.subTest(result=name):
                text = ' '.join(self.card(s, way))
                self.assertEqual(len(re.findall(r'not a finding|not a verdict', text)), 1)
                self.assertLessEqual(text.count('compared with plant data'), 1)
                self.assertNotRegex(text.replace('not a verdict', ''), r'(?i)verdict')

    # ------------------------------------------------------------------ the first checks
    def test_the_visible_checks(self):
        for name, (s, way) in self.sums.items():
            if way == 'setup':
                continue
            shown = [c for c in s['headline']['checks'] if not c.get('beyond')]
            with self.subTest(result=name):
                self.assertTrue(1 <= len(shown) <= 5)
                self.assertEqual(len({c['short'] for c in shown}), len(shown))
                for c in shown:
                    self.assertLessEqual(len(words(c['short'])), CHECK_WORDS, c['short'])
                    self.assertIn(c['short'].split()[0], VERBS)
                    self.assertTrue(c['cause'])
                    self.assertTrue(c['standing_words'] or c['cause'] == bpl.NO_CAUSE_TAG)
                    if c['index'] is None:
                        self.assertTrue(c['text'])       # its full text comes with it
                    else:
                        self.assertLess(c['index'], len(s['next_checks']))

    def test_the_best_fitting_causes_next_open_check_is_first(self):
        noted = []
        for name, (s, way) in self.sums.items():
            with self.subTest(result=name):
                if way == 'causes':
                    checks = [c for c in s['headline']['checks'] if not c.get('beyond')]
                    # an answered check never stands before an open one
                    done = [c['answered'] for c in checks]
                    self.assertEqual(done, sorted(done))
                    best = [c for c in checks if c['cause_id'] in s['headline']['leaders']]
                    if s['headline']['checks_note']:
                        noted.append(name)
                        self.assertEqual(s['headline']['checks_note'], bpl.BEST_ANSWERED)
                        self.assertTrue(all(c['answered'] for c in best))
                    else:
                        self.assertIn(checks[0]['cause_id'], s['headline']['leaders'])
                        self.assertFalse(checks[0]['answered'])
                    # the causes' standings never rise again among the open checks
                    order = [bpl.STANDING_ORDER.index(c['standing'])
                             for c in checks if c['standing'] and not c['answered']]
                    self.assertEqual(order, sorted(order))
                elif way == 'faults':
                    rows = [r for r in s['fault_view']['rows']
                            if r['standing'] != 'does_not_fit']
                    self.assertEqual(s['headline']['checks'][0]['cause_id'], rows[0]['id'])
        self.assertEqual(noted, ['thin-gauge-chatter-demo'])

    def test_answered_checks_only_fill_what_is_left(self):
        def line(i):
            return {'id': i, 'name': i, 'standing': 'CONSISTENT_LEADING' if i == a else
                    'CONSISTENT', 'standing_words': 'w', 'leading': i == a, 'how_to_check': i}
        a, b = list(bpl.SHORT_CHECKS)[:2]
        causes = [line(a), line(b)]
        hyp = [{'id': i, 'confirming_test': 'test of ' + i} for i in (a, b)]
        for done, want, note in (((True, False), [b, a], bpl.BEST_ANSWERED),
                                 ((False, True), [a, b], ''), ((True, True), [a, b],
                                                               bpl.BEST_ANSWERED)):
            checks = [{'text': h['confirming_test'], 'questions': [], 'answered': d}
                      for h, d in zip(hyp, done)]
            with mock.patch.object(bpl, '_asked_by', lambda h: {a: set(), b: set()}):
                rows = bpl.band_checks([h['confirming_test'] for h in hyp], checks, causes, hyp,
                                       [a, b])
                got, said = bpl.first_checks(rows, causes)
            self.assertEqual(([c['cause_id'] for c in got], said), (want, note))
        js = assets.APP_JS                        # the page's order: open, named changes, answered
        fc = js[js.index('function checkRows('):js.index('var FIRST_CLASS')]
        self.assertIn('return which(head, false).concat(hist, which(rest, false), '
                      'which(head, true), which(rest, true))', fc)
        self.assertIn('return c.cause; }).slice(0, 5)', fc)
        self.assertIn('esc(sum.headline.checks_note)', fc)

    def test_a_cause_tied_for_the_lead_brings_its_own_check(self):
        """The engine's lines hold the tests of three causes; a tied leader is never left out."""
        s = bpl.plain_summary(all_results()['dry-run-18um'])
        leaders = s['headline']['leaders']
        self.assertGreater(len(leaders), 1)
        got = [c['cause_id'] for c in s['headline']['checks'][:len(leaders)]]
        self.assertEqual(got, leaders)
        how = {c['id']: c['how_to_check'] for c in s['causes']}
        for c in s['headline']['checks']:
            if c['index'] is None:
                self.assertEqual(c['text'], how[c['cause_id']])
        full = {c['cause_id']: c['full'] for c in s['check_rows'] if c['index'] is None}
        for c in s['headline']['checks']:                          # in the full list too
            if c['index'] is None:
                self.assertIn(c['text'], full[c['cause_id']])

    def test_the_check_of_a_named_change_joins_without_moving_the_headline(self):
        r = copy.deepcopy(self.results['battery-foil-demo'][0])
        r['inputs']['observation']['changes_before_start'] = ['oil_changed']
        s, s0 = bpl.plain_summary(r), self.sums['battery-foil-demo'][0]
        self.assertEqual(s['headline'], s0['headline'])
        first = [c['first'] for c in s['next_checks'] if c.get('first')]
        self.assertEqual([c['short'] for c in first], [bh.SHORT_CHECKS['oil_changed']])
        self.assertEqual(first[0]['standing_words'], bpl.CHANGE_TAG)

    # ------------------------------------------------------------------ the short forms
    def test_every_rule_has_a_short_check(self):
        self.assertLessEqual(set(bf.SHORT_CHECKS), set(bf.RULE_BY_ID))
        for r in bf.RULES:
            with self.subTest(rule=r.id):
                t = bf.short_check(r.id, r.check)
                self.assertLessEqual(len(words(t)), CHECK_WORDS, t)
                self.assertIn(t.split()[0], VERBS, t)
                self.assertNotIn(';', t)                             # one action
        self.assertEqual(set(bh.SHORT_CHECKS), {r.id for r in bh.CHANGES + bh.HISTORY})
        for t in bh.SHORT_CHECKS.values():
            self.assertLessEqual(len(words(t)), CHECK_WORDS, t)
            self.assertIn(t.split()[0], VERBS, t)

    def test_every_band_cause_and_line_has_a_short_check(self):
        self.assertEqual(set(bpl.SHORT_CHECKS), set(bd.HYPOTHESIS_IDS))
        texts = list(bpl.SHORT_CHECKS.values()) + [t for _, t in bpl.SHORT_LINES]
        texts += [t for _, parts in bpl.SPLIT_LINES for t, _ in parts]
        for t in texts:
            with self.subTest(check=t):
                self.assertLessEqual(len(words(t)), CHECK_WORDS, t)
                self.assertIn(t.split()[0], VERBS, t)
        # every line the engine can add beside the causes' own tests is held
        null = {k: None for k in ('orientation', 'faces', 'gauge_variation_detected',
                                  'disappears_after_work_roll_change',
                                  'disappears_after_backup_roll_change')}
        obs = dict(null, positions_repeat_across_coils=None, band_positions_across_width_m=[],
                   positions_change_after_work_roll_change=None, appearance=None,
                   changes_with_coolant_zone_switching=None, worse_toward_outer_wraps=None,
                   changes_with_tension=None)
        lines = bd._next_measurements([], obs, None, 30e-6)
        lines += [t for _, t in bw.FOIL_MEASUREMENTS] + list(bpl.bthermal.THERMAL_MEASUREMENTS)
        lines += [bpl.bthermal.OIL_LOG_NO_WINDOW]
        self.assertGreater(len(lines), 15)
        for x in lines:
            self.assertTrue(any(k in x for k, _ in bpl.SHORT_LINES + bpl.SPLIT_LINES), x)

    # ------------------------------------------------------------------ nothing is lost
    def test_the_texts_the_card_showed_are_still_drawn(self):
        """The long texts stay in the summary, and the page draws each in the card's fold."""
        for name, (s, way) in self.sums.items():
            with self.subTest(result=name):
                if way == 'causes':
                    self.assertTrue(s['headline']['text'].startswith(s['headline']['lead']))
                    for t in (s['headline']['rest'], s['family']['text'], s['status_words'],
                              s['trust']['rule']):
                        self.assertTrue(t)
                elif way == 'setup':
                    # the page's statement names both kinds of limit; the report's own
                    # sentence is kept, in the fold
                    self.assertEqual(s['setup_view']['statement'], bpl.SETUP_SCREEN_STATEMENT)
                    self.assertEqual(s['status_words'], bpl.breport.SC_STATEMENT)
                else:
                    self.assertTrue(s['fault_view']['statement'].startswith(
                        s['headline']['statement']))
        js = assets.APP_JS
        res = js[js.index('function renderResult('):js.index('function animateBars(')]
        fold = res[res.index('moreAbout('):res.index("part('Check first'")]
        for t in ('hl +', 'sum.family.text', 'sum.status_words', 'note', 'profileLine(sum, run)',
                  'addonIndex(sum)'):
            self.assertIn(t, fold)
        fr = js[js.index('function renderFaultResult('):js.index('function renderResult(')]
        fold = fr[fr.index('moreAbout('):fr.index("part('Check first'")]
        for t in ('sum.fault_kind_words', 'fv.statement'):
            self.assertIn(t, fold)
        self.assertIn('All checks (', fr)
        top = js[js.index('function setupTop('):js.index('function offerCard(')]
        for t in ('v.estimate_note.text', 'v.headline.route_note', 'sum.status_words',
                  'profileLine(sum, run)'):
            self.assertRegex(top, r'more \+= [^\n]*' + re.escape(t))
        self.assertIn('h += moreAbout(more)', top)
        body = js[js.index('function passBodyHtml('):js.index('function setupTop(')]
        self.assertIn('The closest check on this pass, in full', body)
        self.assertIn('p.closest.text', body)

    def test_the_setup_first_screen(self):
        for name, (s, way) in self.sums.items():
            if way != 'setup':
                continue
            with self.subTest(result=name):
                v = s['setup_view']
                org = list(bpl.value_origins(self.results[name][0]['inputs']).values())
                self.assertIn(f'Of {len(org)} values, {org.count("preset")} are typical',
                              v['trust_line'])
                kinds = [p['closest']['kind'] for p in v['passes'] if p['closest']]
                self.assertIn(f'{kinds.count("outside") or "none"} outside', v['closest_counts'])
                self.assertIn(f'{kinds.count("within") or "none"} within', v['closest_counts'])
                if v['friction_line']:
                    self.assertEqual({p['friction']['compact'] for p in v['passes']},
                                     {v['friction_line'][len('Friction on every checked pass: '):
                                                        -1]})
        self.assertIn('Experimental foil model: F1 and F2.',
                      self.sums['setup-check-demo'][0]['setup_view']['trust_line'])
        js = assets.APP_JS
        for anchor in ('break-indicators', 'output-energy'):
            self.assertIn(f"bar.push(['{anchor}', ", js)
            self.assertIn(f'id="{anchor}"', js)

    def test_the_summary_keeps_its_shape(self):
        """The new keys are inside existing blocks: none that the schema does not name."""
        self.assertEqual(bpl.SCHEMA_REVISION, 17)
        schema = json.loads((ROOT / 'physicroll' / '_resources' / 'schemas'
                             / 'band-app-summary-v1.schema.json').read_text(encoding='utf-8'))
        for name, (s, _) in self.sums.items():
            self.assertLessEqual(set(s), set(schema['properties']), name)

    def test_listed_in_the_verify_script(self):
        t = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text()
        i = t.index('tests.test_band_app_issue88_first_screen')
        self.assertLess(i, t.index('&\n', i))
        self.assertNotIn('\n', t[i:t.index('2>&1 &', i)])      # in a run, not behind its end


if __name__ == '__main__':
    unittest.main()
