"""B3: the set-up path: a worked example, Run, the result, the pass tabs with the arrow keys
(SPEC28 package 2)."""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS

EXAMPLE = 'example_setup_check'


class SetupPath(BrowserCase):
    engine_demo = 'setup-check-demo'

    def _selected(self, page):
        return page.evaluate("""() => {
            const t = document.querySelector('.ptab[aria-selected="true"]');
            return {pass: t && t.dataset.pass, focused: document.activeElement === t}; }""")

    def test_b3_example_run_result_pass_tabs(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                self.goto(page)
                page.click(f'[data-example="{EXAMPLE}"]')
                page.wait_for_selector('.progress [aria-current="step"]')
                page.wait_for_load_state('networkidle')
                self.assertIn('way=setup', page.url)
                self.screenshot(page, f'b3-step1-{vp}', full_page=False)
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                self.assertEqual(page.inner_text('#run-title'), 'Checking the set-up')
                self.screenshot(page, f'b3-waiting-{vp}', full_page=False)
                self.gate.release()
                # SPEC28 package 9: on a phone "Both" opens on the whole route; the pass tabs are
                # the second of its two tabs
                page.wait_for_selector('.result .ptab, .result #vtab-pass')
                if page.locator('.result #vtab-pass').count():
                    page.click('.result #vtab-pass')
                page.wait_for_selector('.result .ptab')
                page.wait_for_load_state('networkidle')
                tabs = page.eval_on_selector_all('.result .ptab',
                                                 'els => els.map(e => e.dataset.pass)')
                self.assertGreaterEqual(len(tabs), 2)
                first = self._selected(page)['pass']
                k = tabs.index(first)
                page.focus('.ptab[aria-selected="true"]')
                page.keyboard.press('ArrowRight')
                now = self._selected(page)
                self.assertEqual(now, {'pass': tabs[(k + 1) % len(tabs)], 'focused': True})
                page.keyboard.press('End')
                self.assertEqual(self._selected(page), {'pass': tabs[-1], 'focused': True})
                page.keyboard.press('Home')
                self.assertEqual(self._selected(page), {'pass': tabs[0], 'focused': True})
                page.keyboard.press('ArrowLeft')
                self.assertEqual(self._selected(page), {'pass': tabs[-1], 'focused': True})
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'b3-result-{vp}', full_page=False)


if __name__ == '__main__':
    unittest.main()
