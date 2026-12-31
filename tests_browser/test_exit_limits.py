"""The exit temperature limits (SPEC29 A14): the two fields under "How the tool chooses", and the
temperature chart with the limit of the last pass and of the passes before it."""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS

RUN = 'battery-foil-demo'
FIRST, LAST = '#f-in-recipe_exit_limit', '#f-in-recipe_last_exit_limit'


class ExitLimits(BrowserCase):
    def test_the_two_fields_reach_the_case(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page)
                page.click('[data-example="example_setup_check"]')
                page.wait_for_selector('#f-q-doubled', state='visible')
                page.wait_for_load_state('networkidle')
                page.check('[data-chip="recipe_mode"][data-v=\'"propose"\']')
                page.wait_for_selector('#f-q-recipe_exit_limit', state='attached')
                self.open_every_fold(page)
                self.assertEqual((page.input_value(FIRST), page.input_value(LAST)), ('', ''))
                self.assertIn('°C', page.inner_text('#f-q-recipe_exit_limit'))
                with page.expect_response('**/api/case/check') as got:
                    page.fill(FIRST, '100')
                    page.keyboard.press('Tab')
                    page.fill(LAST, '85')
                    page.keyboard.press('Tab')
                self.assertEqual(got.value.status, 200)
                page.wait_for_selector('text=exit temperature limit, last pass')   # the fold's line
                page.locator('#f-q-recipe_exit_limit').scroll_into_view_if_needed()
                self.screenshot(page, f'exit-limits-{vp}', full_page=False)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.allow_refusal(400, '/api/case/check')
                page.fill(FIRST, '20')                               # below 40 °C: refused, said
                page.keyboard.press('Tab')
                page.wait_for_selector('#f-q-recipe_exit_limit.bad')

    def test_the_chart_names_both_limits(self):
        page = self.open_page('desktop')
        self.open_run(page, self.ids[RUN])
        self.open_every_fold(page)
        text = page.inner_text('#app')
        for t in ('Published coil limit leaving the final pass: 80 °C',
                  'Published exit temperature limit leaving a pass before the last: 110 °C'):
            self.assertIn(t, text.replace('\u00a0', ' '))
        page.locator('h2:text-is("Temperature")').scroll_into_view_if_needed()
        page.wait_for_selector('.fig:has-text("Published exit temperature limit") .ecchart svg')
        page.wait_for_timeout(500)                                  # the bars rise
        self.screenshot(page, 'exit-limits-chart', full_page=False)


if __name__ == '__main__':
    unittest.main()
