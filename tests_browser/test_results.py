"""B4, B6, B8 and B9: the stored runs (SPEC28 package 2); C1 and C2: the contract (package 3).

B4: every stored result (the eleven committed demos) opens at both sizes: its headline, every card
heading of its kind, no sideways scrolling (folds closed and every fold open), the first chart
mark shows its tip on focus, no "could not be drawn" part. B6: the failed and the interrupted
run. B8: print emulation. B9: the dark scheme (screenshots only). C1: a run stored before the
summary carried ``schema_revision`` opens as any other. C2: a summary of another schema name, or
of a revision above the page's, is not drawn: the page says so and offers the report and files.
"""
import json
from pathlib import Path
import re
import unittest

from physicroll import band_plain as bpl

from tests_browser.base import BrowserCase, VIEWPORTS
from tests_browser import fixtures

CAUSE_CARDS = ('The shortlist', 'What to check next', 'What if', 'How far to trust this',
               'Take it with you')
# SPEC28 package 9: a stored run without a view opens as "Both" (O26): the card is "How close each
# limit is" (with "Pass by pass" chosen it is today's "How close each limit is, pass by pass")
SETUP_CARDS = ('How close each limit is', 'How far to trust this',
               'Take it with you')
# the cards each demo shows beyond those of its kind and its add-on cards (summary
# ``addon_cards``), as drawn at the commit this package was built on
MORE_CARDS = {
    'battery-foil-demo': ('Where across the width', 'Thinner or thicker', 'Temperature'),
    'bearing-order-demo': ('Along the strip',),
    'lengthwise-bands-demo': ('Where across the width', 'Thinner or thicker', 'Temperature'),
    'thin-gauge-chatter-demo': ('Along the strip',),
    'realistic-header-demo': ('Where across the width', 'Thinner or thicker', 'Temperature'),
    'mill-data-demo': ('Where across the width', 'Thinner or thicker', 'Temperature'),
    'setup-check-demo': ('What moves the closest limits', 'How far each setting can go'),
    'along-coil-demo': ('What moves it, and how far each setting can go', 'Along the coil'),
    'setup-check-forces-demo': ('What moves it, and how far each setting can go',),
    'recipe-demo': ('The proposed passes', 'Along the coil'),
    # SPEC30 package 13: the machine as it is (the along-coil example with waits and a header
    # fed from one end)
    'machine-today-demo': ('What moves it, and how far each setting can go', 'Along the coil',
                           'Between the passes'),
}
# no chart of these two results carries a read-out point today (their charts are pictures)
NO_CHART_MARKS = {'bearing-order-demo', 'thin-gauge-chatter-demo'}

FIRST_MARK_TIP_JS = """() => {
  const marks = Array.from(document.querySelectorAll('.result .cg-i'))
    .filter(x => x.getClientRects().length);
  if (!marks.length) { return null; }
  const m = marks[0];
  m.focus();
  const tip = document.querySelector('[role=tooltip]');
  return {focused: document.activeElement === m, tip: m.getAttribute('data-tip'),
          shown: !!tip && getComputedStyle(tip).display !== 'none' ? tip.textContent : null}; }"""


def _words(text):
    return re.sub(r'\s+', ' ', text).strip()


class StoredResults(BrowserCase):

    def test_b4_every_stored_result_opens(self):
        for demo, (_, way) in fixtures.DEMOS.items():
            summary = self.summary_of(self.ids[demo])
            expected = (CAUSE_CARDS if way == 'causes' else SETUP_CARDS) + MORE_CARDS[demo] + \
                tuple(c['title'] for c in summary.get('addon_cards') or [])
            if way == 'causes':       # the headline's first sentence, as the page shows it
                head_sel, headline = '.result .headline .text', \
                    _words(summary['headline']['text']).split('. ')[0]
            else:                     # the set-up view's short headline
                head_sel, hv = '.result .headline-s', summary['setup_view']['headline']
                headline = _words(hv.get('short') or hv['text'])
            for vp in VIEWPORTS:
                with self.subTest(demo=demo, viewport=vp):
                    page = self.open_page(vp)
                    self.open_run(page, self.ids[demo])
                    page.wait_for_selector('.result')
                    self.assertIn(headline, _words(page.inner_text(head_sel)))
                    text = _words(page.inner_text('#app'))
                    heads = self.headings(page)
                    missing = [h for h in expected if h not in heads]
                    self.assertEqual(missing, [], heads)
                    self.assertNotRegex(text, re.compile('could not be drawn', re.I))
                    self.assertEqual(self.sideways_overflow(page), 0)
                    if page.locator('#vtab-pass').count():
                        # SPEC28 package 9: on a phone "Both" opens on the whole route (marks
                        # that open their cell); the margin bars are in the tab "Pass by pass"
                        page.click('#vtab-pass')
                        page.wait_for_selector('.result .passbody')
                    mark = page.evaluate(FIRST_MARK_TIP_JS)
                    if demo in NO_CHART_MARKS:
                        self.assertIsNone(mark)
                    else:
                        self.assertIsNotNone(mark, 'no chart mark to focus')
                        self.assertTrue(mark['focused'])
                        self.assertEqual(mark['shown'], mark['tip'])
                    page.keyboard.press('Escape')
                    # SPEC28 package 10 (10.6): a chart on ECharts is one stop; it takes the
                    # focus and an arrow key shows the read-out
                    shown = page.locator('.result .ecchart >> visible=true')
                    if shown.count():
                        first = shown.first
                        first.scroll_into_view_if_needed()
                        first.focus()
                        self.assertTrue(first.evaluate('e => document.activeElement === e'))
                        page.keyboard.press('ArrowRight')
                        rid = 'ecr-' + first.get_attribute('data-chart-id')
                        if page.locator('#' + rid).count():
                            self.expect_js(page, f"() => !!document.getElementById('{rid}')"
                                                 ".textContent", 5000, 'the read-out shows')
                        page.keyboard.press('Escape')
                    self.screenshot(page, f'b4-{demo}-{vp}')
                    self.open_every_fold(page)
                    self.assertEqual(self.sideways_overflow(page), 0, 'with every fold open')
                    # SPEC28 5.2: the guard of a part never triggers on a good summary
                    self.assertEqual(page.locator('#app .partfail').count(), 0)
                    self.assertNotRegex(_words(page.inner_text('#app')),
                                        re.compile('could not be drawn', re.I))
                    if vp == 'phone':
                        self.screenshot(page, f'b4-{demo}-{vp}-folds-open')

    def test_b6_failed_and_interrupted_runs(self):
        cases = (('failed', 'The screening could not be run',
                  bpl.USED_TOGETHER_TEXT),         # the engine's own text goes to the log
                 ('interrupted', 'This run was interrupted',
                  'The app was closed before this run finished'))
        for key, title, words in cases:
            for vp in VIEWPORTS:
                with self.subTest(run=key, viewport=vp):
                    page = self.open_page(vp)
                    self.open_run(page, self.ids[key])
                    self.assertEqual(self.headings(page), [title])
                    self.assertIn(words, page.inner_text('#app'))
                    buttons = page.eval_on_selector_all(
                        '#app button', 'els => els.map(e => e.textContent.trim())')
                    self.assertEqual(buttons, ['Back to the answers', 'Run the same inputs again'])
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.screenshot(page, f'b6-{key}-{vp}')
        # "Back to the answers" opens the run's answers at the first step
        page = self.open_page()
        self.open_run(page, self.ids['failed'])
        page.click('[data-back-input]')
        page.wait_for_selector('.progress [aria-current="step"]')
        page.wait_for_load_state('networkidle')
        self.assertIn('These are the answers of the run', page.inner_text('#app'))

    def test_b8_print_emulation(self):
        for demo in ('bearing-order-demo', 'setup-check-demo'):
            with self.subTest(demo=demo):
                page = self.open_page()
                self.open_run(page, self.ids[demo])
                page.emulate_media(media='print')
                page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
                self.screenshot(page, f'b8-print-{demo}')
                page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                page.emulate_media(media='screen')
                page.wait_for_selector('.result')

    def test_b9_dark_scheme(self):
        for demo in ('battery-foil-demo', 'setup-check-demo'):
            for vp in VIEWPORTS:
                with self.subTest(demo=demo, viewport=vp):
                    page = self.open_page(vp, color_scheme='dark')
                    self.open_run(page, self.ids[demo])
                    self.screenshot(page, f'b9-dark-{demo}-{vp}', full_page=False)


# copies of runs made by the fixture build (the app's own run store), their summary changed
OLD_RUNS = {'c' * 31 + '1': 'bearing-order-demo', 'c' * 31 + '2': 'setup-check-demo'}
OTHER_NAME_ID = 'd' * 32               # schema "physicroll.band_plain.v9"
NEWER_REVISION_ID = 'e' * 32           # schema_revision one above the page's
# SPEC28 package 8: explicit revisions; 2 is what the app writes since package 8
REVISION_IDS = {1: 'a' * 31 + '1', 2: 'a' * 31 + '2', 3: 'a' * 31 + '3', 4: 'a' * 31 + '4',
                5: 'a' * 31 + '5',                  # SPEC28 package 10: revision 4
                6: 'a' * 31 + '6',                  # SPEC29 package 18: revision 5
                7: 'a' * 31 + '7',                  # SPEC30 package 10: revision 6
                8: 'a' * 31 + '8',                  # SPEC30 package 11: revision 7
                9: 'a' * 31 + '9',                  # SPEC30 package 12: revision 8
                10: 'a' * 30 + '10',                # issue 95: revision 9
                11: 'a' * 30 + '11'}                # issue 95, rank 2: revision 10
REFUSAL_TITLE = 'This result cannot be shown on this page'
REFUSAL = 'This run was made by another version of the app. Its report and files are below.'
REFUSAL_BUTTONS = ['Open the full engineering report', 'Download the result',
                   'Download the case file']


def _copy_run(root, src_id, run_id, name, change):
    src, dst = root / src_id, root / run_id
    dst.mkdir()
    for f in src.iterdir():
        dst.joinpath(f.name).write_bytes(f.read_bytes())
    meta = json.loads((dst / 'meta.json').read_text(encoding='utf-8'))
    meta.update(id=run_id, name=name)
    (dst / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
    summary = json.loads((dst / 'summary.json').read_text(encoding='utf-8'))
    change(summary)
    (dst / 'summary.json').write_text(json.dumps(summary), encoding='utf-8')


class StoredContract(BrowserCase):

    @classmethod
    def prepare_runs(cls, root, ids):
        for run_id, demo in OLD_RUNS.items():
            _copy_run(root, ids[demo], run_id, f'stored before the revision ({demo})',
                      lambda s: s.pop('schema_revision'))
        _copy_run(root, ids['bearing-order-demo'], OTHER_NAME_ID, 'another schema name',
                  lambda s: s.update(schema='physicroll.band_plain.v9'))
        _copy_run(root, ids['setup-check-demo'], NEWER_REVISION_ID, 'a newer revision',
                  lambda s: s.update(schema_revision=bpl.SCHEMA_REVISION + 1))
        for rev, run_id in REVISION_IDS.items():
            _copy_run(root, ids['bearing-order-demo'], run_id, f'revision {rev}',
                      lambda s, rev=rev: s.update(schema_revision=rev))

    def test_c1_run_stored_without_revision_opens(self):
        for run_id, demo in OLD_RUNS.items():
            summary = self.summary_of(run_id)
            self.assertNotIn('schema_revision', summary)
            for vp in VIEWPORTS:
                with self.subTest(demo=demo, viewport=vp):
                    page = self.open_page(vp)
                    self.open_run(page, run_id)
                    page.wait_for_selector('.result')
                    text = _words(page.inner_text('#app'))
                    self.assertNotIn(REFUSAL, text)
                    heads = self.headings(page)
                    first = CAUSE_CARDS[0] if summary.get('way_in') != 'setup' else SETUP_CARDS[0]
                    self.assertIn(first, heads)
                    self.assertEqual(self.sideways_overflow(page), 0)

    def test_c3_revisions_1_to_4_open_and_5_does_not(self):
        """SPEC28 package 8: the page reads revision 2 (and still 1); package 9: revision 3;
        package 10: revision 4; SPEC29 package 18: revision 5; SPEC30 package 10: revision 6;
        SPEC30 package 11: revision 7; SPEC30 package 12: revision 8; issue 95: revision 9, its
        rank 2: revision 10, so revisions 1 to 10 open (a stored run of an older revision still
        opens) and a revision 11 shows the plain message (the test keeps its name; it checked 1
        to 4 against 5 before revision 5)."""
        self.assertEqual(bpl.SCHEMA_REVISION, 16)
        for rev, run_id in REVISION_IDS.items():
            self.assertEqual(self.summary_of(run_id)['schema_revision'], rev)
            for vp in VIEWPORTS:
                with self.subTest(revision=rev, viewport=vp):
                    page = self.open_page(vp)
                    self.open_run(page, run_id)
                    if rev <= bpl.SCHEMA_REVISION:
                        page.wait_for_selector('.result')
                        self.assertIn(CAUSE_CARDS[0], self.headings(page))
                        self.assertNotIn(REFUSAL, _words(page.inner_text('#app')))
                    else:
                        self.assertEqual(page.locator('.result').count(), 0, 'a result view')
                        self.assertEqual(self.headings(page), [REFUSAL_TITLE])
                        self.assertIn(REFUSAL, _words(page.inner_text('#app')))

    def test_c2_unreadable_summary_offers_report_and_files(self):
        for run_id, what in ((OTHER_NAME_ID, 'name'), (NEWER_REVISION_ID, 'revision')):
            for vp in VIEWPORTS:
                with self.subTest(summary=what, viewport=vp):
                    page = self.open_page(vp)
                    self.open_run(page, run_id)
                    self.assertEqual(page.locator('.result').count(), 0, 'a result view')
                    self.assertEqual(self.headings(page), [REFUSAL_TITLE])
                    text = _words(page.inner_text('#app'))
                    self.assertIn(REFUSAL, text)
                    self.assertNotRegex(text, re.compile(r'physicroll|schema|revision|v9', re.I))
                    buttons = page.eval_on_selector_all(
                        '#app button', 'els => els.map(e => e.textContent.trim())')
                    self.assertEqual(buttons, REFUSAL_BUTTONS)
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.screenshot(page, f'c2-unreadable-{what}-{vp}')
        page = self.open_page(color_scheme='dark')
        self.open_run(page, OTHER_NAME_ID)
        self.screenshot(page, 'c2-unreadable-name-desktop-dark', full_page=False)
        # the files and the report are the run's own
        page = self.open_page()
        self.open_run(page, OTHER_NAME_ID)
        with page.expect_download() as dl:
            page.click('[data-download="result.json"]')
        got = json.loads(Path(dl.value.path()).read_text(encoding='utf-8'))
        self.assertEqual(got, json.loads((self.root / OTHER_NAME_ID / 'result.json')
                                         .read_text(encoding='utf-8')))
        with page.context.expect_page() as popup:
            page.click('[data-report]')
        report = popup.value
        report.wait_for_load_state()
        self.assertIn('<html', report.content().lower())
        self.assertGreater(len(report.inner_text('body')), 200)


if __name__ == '__main__':
    unittest.main()
