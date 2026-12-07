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

    def test_spray_header_blocks_entered(self):
        """SPEC29 package 19: a header whose nozzles are not all the same distance apart is
        entered as one row with its blocks (the owner's example: 18 at 26 mm, then 22 at
        35 mm); the drawing's spacing label reads the blocks once the check has answered, and
        the rows editor does not scroll sideways on a phone."""
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                # while the row is half typed (nozzles without spacings) the check refuses it
                # and the page says why under the question: an expected answer
                self.allow_refusal(400, r'^/api/case/check$')
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                page.click('details[data-more="addons"] > summary')
                page.click('details[data-group="sprays"] > summary')
                page.click('[data-list-add="spray_rows"]')
                cell = '[data-list="spray_rows"][data-row="0"][data-field="{}"]'
                page.wait_for_selector(cell.format('block_counts'))
                # a zone-controlled row: the example's zone step test acts on such rows only
                page.select_option(cell.format('role'), 'selective')
                page.fill(cell.format('flow_share'), '100')
                page.fill(cell.format('block_counts'), '18, 22')
                page.fill(cell.format('block_spacings_m'), '26, 35')
                page.select_option(cell.format('side'), 'entry')
                page.wait_for_function(
                    "() => { const t = document.querySelector('#strip-nozzles');"
                    " return t && t.textContent.indexOf('spacing 18 at 26 mm, 22 at 35 mm') >= 0; }")
                self.assertEqual(page.locator('#strip-nozzles .noz').count(), 40)
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator('details[data-group="sprays"] [data-q="spray_rows"]').scroll_into_view_if_needed()
                self.screenshot(page, f'p19-rows-editor-{vp}', full_page=False)


if __name__ == '__main__':
    unittest.main()
