"""B4, B6, B8 and B9: the stored runs (SPEC28 package 2).

B4: every stored result (the ten committed demos) opens at both sizes: its headline, every card
heading of its kind, no sideways scrolling (folds closed and every fold open), the first chart
mark shows its tip on focus, no "could not be drawn" part. B6: the failed and the interrupted
run. B8: print emulation. B9: the dark scheme (screenshots only).
"""
import re
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS
from tests_browser import fixtures

CAUSE_CARDS = ('The shortlist', 'What to check next', 'What if', 'How far to trust this',
               'Take it with you')
SETUP_CARDS = ('How close each limit is, pass by pass', 'How far to trust this',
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
                    mark = page.evaluate(FIRST_MARK_TIP_JS)
                    if demo in NO_CHART_MARKS:
                        self.assertIsNone(mark)
                    else:
                        self.assertIsNotNone(mark, 'no chart mark to focus')
                        self.assertTrue(mark['focused'])
                        self.assertEqual(mark['shown'], mark['tip'])
                    page.keyboard.press('Escape')
                    self.screenshot(page, f'b4-{demo}-{vp}')
                    self.open_every_fold(page)
                    self.assertEqual(self.sideways_overflow(page), 0, 'with every fold open')
                    if vp == 'phone':
                        self.screenshot(page, f'b4-{demo}-{vp}-folds-open')

    def test_b6_failed_and_interrupted_runs(self):
        cases = (('failed', 'The screening could not be run', fixtures.FAILED_TEXT),
                 ('interrupted', 'This run was interrupted',
                  'the app was closed before it finished'))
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


if __name__ == '__main__':
    unittest.main()
