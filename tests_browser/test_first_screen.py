"""Issue 88: the first screen of a result, as it is drawn.

At 1366 x 900 the headline card and the first check of "Check first" are on the first screen of a
band result and of every rule-based kind, the visible words of the card stay in their budget, the
fold "More about this result" opens and holds the texts the card showed before, and the chips
reach their targets (on the set-up result also "Strip break indicators" and "Output and drive
energy"). Nothing scrolls sideways at 1366 x 900, 1920 x 1080 or on a phone. Screenshots
``first-screen-*``.
"""
import json
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from tests_browser import fixtures
from tests_browser.base import BrowserCase

LAPTOP, WIDE, PHONE = {'width': 1366, 'height': 900}, {'width': 1920, 'height': 1080}, 'phone'
KINDS = tuple(k for k in bf.KIND_IDS if bf.rules_of(k))
KIND = 'input[data-chip="fault_kind"][data-v=\'"{}"\']'
# the words a person sees in a card, its closed folds left out (a token with a letter or digit)
WORDS_JS = r"""card => {
  const w = document.createTreeWalker(card, NodeFilter.SHOW_TEXT); let n, t = '';
  while ((n = w.nextNode())) {
    const e = n.parentElement;
    if (!e.getClientRects().length || e.closest('.sr,.printonly,svg')) { continue; }
    if (e.closest('details:not([open])') && !e.closest('summary')) { continue; }
    t += ' ' + n.textContent;
  }
  return (t.match(/\S*[A-Za-z0-9]\S*/g) || []).length; }"""
TOP_JS = 'e => e.getBoundingClientRect().top'


def flat(text):
    return ' '.join(text.split())


class FirstScreen(BrowserCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose      # the rules run in milliseconds

    @classmethod
    def prepare_runs(cls, root, ids):
        ids.update(fixtures.add_thin_runs(root))

    def _settled(self, page):
        self.assertEqual(self.sideways_overflow(page), 0)
        self.assertLessEqual(page.locator('.headcard').evaluate(WORDS_JS), 90)

    def _first_check(self, page, height):
        first = page.locator('.firstchecks ol > li').first
        box = first.bounding_box()
        self.assertLess(box['y'] + box['height'], height, 'the first check is on the screen')
        n = page.locator('.firstchecks ol > li').count()
        self.assertTrue(1 <= n <= 5)

    def _resized(self, page, size):
        """Resize the window and wait until the page has drawn the result again for it (it does so
        once the size has been still for a moment): a card read during that redraw is one that is no
        longer on the page, with no box and its top at 0."""
        page.evaluate("document.querySelector('#checknext').dataset.old = '1'")
        page.set_viewport_size(size)
        page.wait_for_selector('#checknext:not([data-old])')

    def _chips(self, page):
        """Every chip puts its target under the bar and the focus on its heading."""
        bar = page.locator('.resbar')
        ids = page.locator('.rb-chip').evaluate_all('xs => xs.map(x => x.dataset.jump)')
        for t in ids:
            with self.subTest(chip=t):
                page.evaluate('window.scrollTo(0, 0)')
                page.click(f'.rb-chip[data-jump="{t}"]')
                page.wait_for_function(
                    "t => { const e = document.getElementById(t), a = document.activeElement;"
                    "return e && (e === a || e.contains(a)); }", arg=t)
                top = page.locator('#' + t).evaluate(TOP_JS)
                end = page.evaluate('() => window.scrollY + window.innerHeight >= '
                                    'document.documentElement.scrollHeight - 2')
                b = bar.bounding_box()
                self.assertGreaterEqual(top, b['y'] + b['height'] - 2)
                self.assertTrue(top < 250 or end, top)
        return ids

    def _check_list(self, page, s):
        """The card "What to check next": the first five checks are those of "Check first", the
        rest is behind "more checks" (opened by the jump), each long text in its check's fold."""
        rows = s['check_rows']
        shown = page.locator('#checknext > .tblock > .checklist > li > .row .fct')
        first = [flat(t) for t in page.locator('.firstchecks .fct').all_inner_texts()]
        self.assertEqual([flat(t) for t in shown.all_inner_texts()], first)
        self.assertEqual(first, [c['short'] for c in rows[:5]])
        self.assertIn(f'All checks ({len(rows)})', page.inner_text('.firstchecks .fcall'))
        card = page.locator('#checknext .checklist > li')
        self.assertEqual(card.count(), len(rows))
        more = page.locator('#checknext details[data-more="checks"]')
        self.assertEqual(more.count(), int(len(rows) > 5))
        if more.count():
            self.assertIsNotNone(more.get_attribute('open'))
            self.assertEqual(more.locator('> summary').inner_text(),
                             f'{len(rows) - 5} more check' + 's' * (len(rows) > 6))
        for i, c in enumerate(rows):
            li = card.nth(i)
            text = flat(li.inner_text())
            for part in (c['short'], c['cause'], c['standing_words']):
                self.assertIn(flat(part), text)
            self.assertEqual('answered' in text, c['answered'])
            fold = li.locator('details.rowmore')
            self.assertEqual(fold.count(), int(bool(c['full'])))
            if c['full']:
                self.assertIsNone(fold.get_attribute('open'))
                fold.locator('> summary').click()
                for t in c['full']:
                    self.assertIn(flat(t), flat(li.inner_text()))
        every = flat(page.inner_text('#checknext'))
        for c in s['next_checks']:
            self.assertIn(flat(c['text']), every)

    def test_band_results(self):
        for demo, (_, way) in fixtures.DEMOS.items():
            if way != 'causes':
                continue
            with self.subTest(demo=demo):
                page = self.open_page(LAPTOP)
                self.open_run(page, self.ids[demo])
                s = self.summary_of(self.ids[demo])
                self._settled(page)
                self._first_check(page, 900)
                self.assertEqual(page.locator('.firstchecks .fcnote').all_inner_texts(),
                                 [t for t in [s['headline']['checks_note']] if t])
                self.assertIn('Trust level: Low', page.inner_text('.headcard'))
                self.assertEqual(flat(page.inner_text('.firstchecks .fct >> nth=0')),
                                 s['headline']['checks'][0]['short'])
                self.assertIn(s['headline']['checks'][0]['cause'],
                              page.inner_text('.firstchecks .fcc >> nth=0'))
                fold = page.locator('.headcard details.hmore')
                self.assertIsNone(fold.get_attribute('open'))
                fold.locator('> summary').press('Enter')
                text = flat(fold.inner_text())
                for t in (s['headline']['rest'], s['family']['text'], s['status_words']):
                    self.assertIn(flat(t), text)
                self.assertIn(' run', text)                    # quick or detailed run
                page.click('.firstchecks [data-jump="checknext"]')
                self.assertTrue(page.evaluate(
                    "document.querySelector('#checknext').contains(document.activeElement)"))
                self._check_list(page, s)
        self._chips(page)

    def test_rule_based_results(self):
        page = self.open_page(LAPTOP)
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.goto(page)
                page.click(f'[data-way-kind="{kind}"]')
                page.wait_for_selector(KIND.format(kind) + ':checked')
                page.wait_for_load_state('networkidle')
                page.click('#runbtn')
                page.wait_for_selector('.result.faultres #shortlist')
                page.wait_for_load_state('networkidle')
                rid = page.url.split('run=')[1].split('&')[0]
                self.open_run(page, rid)
                s = self.summary_of(rid)
                self._settled(page)
                self._first_check(page, 900)
                page.click('.headcard details.hmore > summary')
                self.assertIn(flat(s['fault_view']['statement']),
                              flat(page.inner_text('.headcard details.hmore')))
                page.click('.firstchecks [data-jump="checknext"]')
                every = flat(page.inner_text('#checknext'))     # its fold opens with the jump
                for c in s['next_checks']:
                    self.assertIn(flat(c['text']), every)
                if kind == KINDS[0]:
                    # a resize draws the result again: the opened list stays open
                    self._resized(page, WIDE)
                    self.assertIsNotNone(page.get_attribute('#checknext details', 'open'))
                    self._resized(page, LAPTOP)
                    self.screenshot(page, 'first-screen-rules-checks', full_page=False)
                    self._chips(page)
                    page.set_viewport_size(WIDE)
                    self.assertEqual(self.sideways_overflow(page), 0)
                page.set_viewport_size(LAPTOP)
                page.evaluate('sessionStorage.clear()')

    def test_setup_results(self):
        for demo, (_, way) in fixtures.DEMOS.items():
            if way != 'setup':
                continue
            with self.subTest(demo=demo):
                page = self.open_page(LAPTOP)
                self.open_run(page, self.ids[demo])
                v = self.summary_of(self.ids[demo])['setup_view']
                self._settled(page)
                marks = page.locator('.passmarks')
                self.assertLess(marks.locator('ul.sum > li').first.bounding_box()['y'], 900)
                self.assertEqual(marks.locator('ul.sum > li').count(), len(v['passes']))
                self.assertIn(flat(v['marks_line']), flat(marks.inner_text()))
                self.assertIn(flat(v['trust_line']), flat(page.inner_text('.headcard')))
                # the closest check of the last pass: once on the first screen
                text = flat(page.inner_text('.firstscreen'))
                self.assertEqual(text.count(flat(v['headline']['short'])), 1)
                last = next(p for p in v['passes'] if p['label'] == v['default_pass'])
                # its row in the marks list reads like the others: the check's name and value
                self.assertIn(flat(f'{last["short"]} {last["closest"]["name"]}: '
                                   f'{last["closest"]["margin"]}'), text)
                self.assertNotIn('the check in the headline', text)
                page.click('.headcard details.hmore > summary')
                if v['headline']['route_note']:
                    self.assertIn(flat(v['headline']['route_note']),
                                  flat(page.inner_text('.headcard details.hmore')))
                full = page.locator('details.closestfull')
                full.locator('> summary').click()
                self.assertIn(flat(last['closest']['text']), flat(full.inner_text()))
                ids = self._chips(page)
                self.assertIn('break-indicators', ids)
                self.assertIn('output-energy', ids)

    def test_a_setup_card_with_both_banners(self):
        """The scope banner and the "doubled" banner: the conditions on the card, the rest of
        their sentences and the counts in its fold, 90 words at most."""
        summary = self.root / self.ids['setup-check-demo'] / 'summary.json'
        kept = summary.read_text(encoding='utf-8')
        self.addCleanup(summary.write_text, kept, encoding='utf-8')
        for pid in bpl.SCOPE_SHORT:
            with self.subTest(product=pid):
                s = bpl.plain_summary(fixtures.with_banners('setup-check-demo', pid))
                summary.write_text(json.dumps(s), encoding='utf-8')
                v = s['setup_view']
                page = self.open_page(LAPTOP)
                self.open_run(page, self.ids['setup-check-demo'])
                self._settled(page)
                self.assertEqual([flat(t) for t in page.locator(
                    '.headcard > .banner').all_inner_texts()],
                    [v['scope_short'], v['doubled_short']])
                self.screenshot(page, f'first-screen-banners-{pid}', full_page=False)
                page.click('.headcard details.hmore > summary')
                fold = flat(page.inner_text('.headcard details.hmore'))
                for t in ('scope_sentence', 'doubled_sentence', 'closest_counts', 'trust_line'):
                    self.assertIn(flat(v[t]), fold)
        page = self.open_page(LAPTOP)                  # a doubled last pass as the engine gives it
        self.open_run(page, self.ids['doubled-setup'])
        self._settled(page)

    def test_every_size(self):
        for demo in ('battery-foil-demo', 'setup-check-demo'):
            for vp in (LAPTOP, WIDE, PHONE):
                with self.subTest(demo=demo, viewport=vp):
                    page = self.open_page(vp)
                    self.open_run(page, self.ids[demo])
                    self._settled(page)
                    over = page.evaluate(
                        "() => [...document.querySelectorAll('.firstscreen *')].filter(x => "
                        "x.clientWidth && x.scrollWidth > x.clientWidth + 1 && "
                        "!x.closest('.sr,svg')).map(x => x.className)")
                    self.assertEqual(over, [])
                    a, b = page.locator('.firstscreen > section').all()
                    beside = abs(a.bounding_box()['y'] - b.bounding_box()['y']) < 2
                    self.assertEqual(beside, vp is WIDE)
                    name = vp if isinstance(vp, str) else vp['width']
                    self.screenshot(page, f'first-screen-{demo}-{name}', full_page=False)


if __name__ == '__main__':
    unittest.main()
