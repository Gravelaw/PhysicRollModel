"""Issue 95 (rank 1): "What changed before it started" in the browser.

On step 1 of the battery-foil worked example: open "More details", tick two changes of "What
changed before it started?" and answer one history question yes; "Nothing I know of" clears the
other ticks and a change clears it again; run (the gate engine answers with the committed result
and the run's own case); the result shows the block "What changed before it started" with one
row per change ticked and per yes, before "What to check next", whose "Other checks" list each
row's check once. No sideways scrolling on a desktop (1366 x 900, the acceptance size) or on a
phone. Screenshots ``i95-history-*``.
"""
import unittest

from physicroll import band_history as bh
from tests_browser.base import BrowserCase, VIEWPORTS

EXAMPLE = 'example_battery_foil'
TICKED = ('work_rolls_changed', 'oil_filter_changed')
TICK = 'input[data-tick="changed_before"][data-v="{}"]'
TOP = "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }"


class HistoryQuestions(BrowserCase):
    engine_demo = 'battery-foil-demo'

    def _ticked(self, page):
        return page.eval_on_selector_all('input[data-tick="changed_before"]:checked',
                                         'els => els.map(e => e.getAttribute("data-v"))')

    def test_tick_two_answer_one_run_and_read_the_block(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page)
                page.click(f'[data-example="{EXAMPLE}"]')
                page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                page.click('details[data-more="see"] > summary')
                head = page.locator('details[data-more="see"] .subhead',
                                    has_text='Before it started')
                head.wait_for()
                # "Nothing I know of" stands alone: ticking it clears a change, and back
                page.check(TICK.format(TICKED[0]))
                page.check(TICK.format(bh.NOTHING))
                self.expect_js(page, f"() => !document.querySelector('{TICK.format(TICKED[0])}')"
                               ".checked", 5_000, 'the change is cleared')
                self.assertEqual(self._ticked(page), [bh.NOTHING])
                for v in TICKED:
                    page.check(TICK.format(v))
                self.assertEqual(self._ticked(page), list(TICKED))
                page.check('input[data-chip="after_break"][data-v="true"]')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.locator('#app .q.bad').count(), 0)
                self.assertEqual(self.sideways_overflow(page), 0)
                head.evaluate(TOP)
                self.screenshot(page, f'i95-history-step1-{vp}', full_page=False)
                # the run
                page.click('#runbtn')
                page.wait_for_selector('.result #history')
                page.wait_for_load_state('networkidle')
                rid = page.url.split('run=')[1].split('&')[0]
                s = self.summary_of(rid)
                rows = s['history_view']['rows']
                self.assertEqual([r['id'] for r in rows],
                                 list(TICKED) + ['started_after_break_or_pickup'])
                card = page.locator('.result #history')
                self.assertEqual(card.locator('h2').inner_text(), 'What changed before it started')
                self.assertEqual(card.locator('.howto').inner_text(), bh.LEAD)
                self.assertEqual(card.locator('li[data-hist]').count(), 3)
                for i, r in enumerate(rows):
                    li = card.locator('li[data-hist]').nth(i)
                    self.assertEqual(li.get_attribute('data-hist'), r['id'])
                    text = li.inner_text()
                    for part in (r['label'], r['defects'], r['check'], 'published source'):
                        self.assertIn(part, text)
                    # no source ids on the page (the report names them)
                    for src in r['sources']:
                        self.assertNotIn(src['id'], text)
                # the block comes before "What to check next", whose other checks list each
                # row's check once
                order = page.evaluate("Array.from(document.querySelectorAll("
                                      "'.result section.card')).map(s => s.id)")
                self.assertLess(order.index('history'), order.index('checknext'))
                self.open_every_fold(page)               # the long text is in its check's fold
                checks = page.inner_text('.result #checknext')
                for r in rows:
                    self.assertEqual(checks.count(r['check']), 1, r['check'])
                self.assertEqual(self.sideways_overflow(page), 0)
                card.evaluate(TOP)
                self.screenshot(page, f'i95-history-result-{vp}', full_page=False)


if __name__ == '__main__':
    unittest.main()
