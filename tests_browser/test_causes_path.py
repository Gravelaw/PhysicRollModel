"""B2 and B5: the cause-finding path through the app's real check and start routes, with the
gate engine standing in for the engine (SPEC28 package 2)."""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS

EXAMPLE = 'example_battery_foil'
STEPS = ('see', 'rolling', 'mill')


class CausesPath(BrowserCase):
    engine_demo = 'battery-foil-demo'

    def _example_at_first_step(self, page):
        self.goto(page)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')

    def test_b2_example_three_steps_run_result_detail_back(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                self._example_at_first_step(page)
                self.assertIn('Worked example: battery foil', page.inner_text('#app'))
                for i, step in enumerate(STEPS):
                    page.wait_for_selector(f'.progress [data-step="{step}"][aria-current="step"]')
                    page.wait_for_load_state('networkidle')
                    self.assertEqual(self.sideways_overflow(page), 0, step)
                    self.screenshot(page, f'b2-step{i + 1}-{step}-{vp}', full_page=False)
                    if i + 1 < len(STEPS):
                        page.click('.nextbtn')
                # Run: the waiting view, held until the gate is released
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                self.assertIn('?run=', page.url)
                self.assertEqual(page.inner_text('#run-title'), 'Running the screening')
                self.screenshot(page, f'b2-waiting-{vp}', full_page=False)
                self.gate.release()
                page.wait_for_selector('.result .headline .text')
                page.wait_for_load_state('networkidle')
                self.assertIn('fits best with', page.inner_text('.result .headline .text'))
                # select a bar: its detail opens below it
                bar = page.locator('.result [data-cause]').first
                cause = bar.get_attribute('data-cause')
                bar.click()
                page.wait_for_selector(f'#detail-{cause}')
                self.assertEqual(page.get_attribute(f'[data-cause="{cause}"]', 'aria-expanded'),
                                 'true')
                self.assertTrue(page.is_visible(f'#detail-{cause}'))
                self.screenshot(page, f'b2-detail-{vp}', full_page=False)
                # Back: the last step, with its answers
                page.go_back()
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                self.assertIn('step=mill', page.url)
                page.wait_for_load_state('networkidle')

    def test_b5_reload_during_run_then_back(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                run_url = page.url
                page.reload()
                page.wait_for_selector('#elapsed')
                self.assertEqual(page.url, run_url)
                self.assertEqual(page.inner_text('#run-title'), 'Running the screening')
                page.go_back()
                page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
                self.assertIn('way=causes', page.url)
                page.wait_for_load_state('networkidle')
                self.gate.release()
                self.wait_idle_store()


if __name__ == '__main__':
    unittest.main()
