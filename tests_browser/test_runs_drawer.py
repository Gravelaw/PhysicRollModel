"""B7: "Previous runs": opens, lists the fixture runs, Escape closes it and gives the focus back
(SPEC28 package 2)."""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS
from tests_browser import fixtures


class RunsDrawer(BrowserCase):

    def test_b7_previous_runs(self):
        names = [m['name'] for m in self.runs_in_store()]
        self.assertEqual(len(names), len(fixtures.DEMOS) + 2)
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page)
                page.wait_for_selector('[data-way]')
                page.click('[data-drawer="1"]')
                page.wait_for_selector('#drawer [data-open-run]')
                items = page.locator('#drawer [data-open-run]')
                self.assertEqual(items.count(), len(names))
                listed = page.inner_text('#drawer')
                for name in names:
                    self.assertIn(name, listed)
                self.assertIn('interrupted', listed)
                self.assertIn('failed', listed)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'b7-drawer-{vp}', full_page=False)
                page.keyboard.press('Escape')
                page.wait_for_selector('#drawer', state='detached')
                self.assertEqual(page.evaluate("document.activeElement.dataset.drawer"), '1')
        # a run item opens its run
        page = self.open_page()
        self.goto(page)
        page.click('[data-drawer="1"]')
        rid = self.ids['bearing-order-demo']
        page.click(f'#drawer [data-open-run="{rid}"]')
        page.wait_for_selector('.result .headline')
        self.assertIn(f'run={rid}', page.url)
        page.wait_for_load_state('networkidle')


if __name__ == '__main__':
    unittest.main()
