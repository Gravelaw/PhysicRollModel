"""B1: the front screen (SPEC28 package 2)."""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS

WAYS = {'causes': 'Find causes of a fault on the strip or coil', 'setup': 'Check a set-up'}
FRONT_EXAMPLES = ('example_battery_foil', 'example_setup_check', 'example_along_coil')


class FrontScreen(BrowserCase):

    def test_b1_front_screen(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page)
                page.wait_for_selector('[data-way]')
                page.wait_for_load_state('networkidle')
                cards = page.locator('#app [data-way]')
                self.assertEqual(cards.count(), 2)
                for way, title in WAYS.items():
                    self.assertIn(title, page.inner_text(f'[data-way-card="{way}"]'))
                links = page.eval_on_selector_all(
                    '#app [data-example]', 'els => els.map(e => e.dataset.example)')
                self.assertEqual(tuple(links), FRONT_EXAMPLES)
                self.assertEqual(self.sideways_overflow(page), 0)
                if vp == 'desktop':
                    for w, h in ((1366, 900), (1920, 1080)):
                        page.set_viewport_size({'width': w, 'height': h})
                        self.screenshot(page, f'i95-kinds3-front-{w}', full_page=False)
                    page.set_viewport_size(VIEWPORTS[vp])
                # the keyboard reaches both cards (issue 99: the ten kinds of fault come before)
                reached = set()
                for _ in range(20):
                    page.keyboard.press('Tab')
                    w = page.evaluate("document.activeElement.getAttribute('data-way')")
                    if w:
                        reached.add(w)
                    if reached == set(WAYS):
                        break
                self.assertEqual(reached, set(WAYS))
                self.screenshot(page, f'b1-front-{vp}')

    def test_b1_card_opens_its_first_step(self):
        page = self.open_page()
        self.goto(page)
        page.click('[data-way="causes"]')
        page.wait_for_selector('.progress [aria-current="step"]')
        self.assertIn('way=causes', page.url)
        self.assertEqual(page.get_attribute('.progress [aria-current="step"]', 'data-step'), 'see')


if __name__ == '__main__':
    unittest.main()
