"""The last pass, one sheet or a double pass: the choice beside the gauges, on both ways in, and
the double pass the tool takes itself at a gauge only a doubled pass reaches."""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS

CHIP = '#f-q-doubled [data-chip="doubled"][data-v="{}"]'


class LastPassChoice(BrowserCase):
    def _gauge(self, page, value):
        page.fill('#f-in-recipe_product_gauge', value)
        page.keyboard.press('Tab')

    def test_a_thin_product_gauge_takes_the_double_pass(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.allow_refusal(400, '/api/case/check')       # one sheet at 5.5 µm
                self.goto(page)
                page.click('[data-example="example_setup_check"]')
                page.wait_for_selector('#f-q-doubled', state='visible')      # not in a fold
                page.wait_for_load_state('networkidle')
                self.assertTrue(page.locator(CHIP.format('false')).is_checked())
                page.check('[data-chip="recipe_mode"][data-v=\'"propose"\']')
                page.wait_for_selector('#f-in-recipe_product_gauge')
                self._gauge(page, '5.5')
                page.wait_for_selector('.lastpass:has-text("2 × 5.5 µm, 11 µm in the roll gap")')
                self.assertTrue(page.locator(CHIP.format('true')).is_checked())
                self.assertEqual(page.locator('.lastpass .fromprod').inner_text(),
                                 'from the gauge')
                self.assertIn('Last pass: a double pass, 2 × 5.5 µm.', page.inner_text('#side'))
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'last-pass-double-{vp}', full_page=False)
                # the person's own answer is kept, and can be taken back
                page.check(CHIP.format('false'))
                page.wait_for_selector('#f-q-recipe_product_gauge.bad')
                self.assertTrue(page.locator(CHIP.format('false')).is_checked())
                page.click('.lastpass [data-prov-reset="doubled"]')
                page.wait_for_selector('.lastpass .fromprod')
                self.assertTrue(page.locator(CHIP.format('true')).is_checked())
                self._gauge(page, '12')
                page.wait_for_selector('.lastpass:has-text("One sheet of 12 µm")')

    def test_finding_causes_asks_it_beside_the_pass(self):
        page = self.open_page('desktop')
        self.goto(page)
        page.click('[data-way="causes"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.click('.progress [data-step="rolling"]')
        page.wait_for_selector('#f-q-doubled', state='visible')
        page.fill('#f-in-exit_gauge', '5')
        page.keyboard.press('Tab')
        page.fill('#f-in-entry_gauge', '10')
        page.keyboard.press('Tab')
        page.wait_for_selector('.lastpass:has-text("2 × 5 µm, 10 µm in the roll gap")')


if __name__ == '__main__':
    unittest.main()
