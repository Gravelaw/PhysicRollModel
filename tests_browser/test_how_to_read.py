"""Issue 88, family 4: every "how to read" text of a result, as it is drawn.

At most 25 words are visible; the fold under a text that has more to say is closed at first, opens
from the keyboard, holds one line per point and stays open when the result is drawn again. Nothing
scrolls sideways with every such fold open. Screenshots ``how-to-read-*``.
"""
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from tests_browser import fixtures
from tests_browser.base import BrowserCase
from tests_browser.test_rows import LAPTOP

TEXTS_JS = r"""() => [...document.querySelectorAll('#app .howto')]
  .filter(e => e.getClientRects().length).map(e => e.innerText.replace(/\s+/g, ' ').trim())
  .filter(t => t.split(' ').filter(w => /[A-Za-z0-9]/.test(w)).length > 25)"""
FOLDS = {'battery-foil-demo': ['where'],
         'setup-check-demo': ['limits', 'moves', 'windows'],
         'recipe-demo': ['limits', 'rc_states', 'timeline0', 'crown0', 'tail0']}


class HowToRead(BrowserCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose

    @classmethod
    def prepare_runs(cls, root, ids):
        for add in (fixtures.add_between_runs, fixtures.add_fault_runs):
            ids.update(add(root))

    def test_no_text_is_over_the_budget(self):
        page = self.open_page(LAPTOP)
        for name in (*fixtures.DEMOS, *fixtures.BETWEEN_DEMOS, *fixtures.FAULT_LOOKS):
            with self.subTest(result=name):
                self.open_run(page, self.ids[name])
                self.assertEqual(page.locator('.howmore[open]').count(), 0)
                self.open_every_fold(page)
                self.assertGreater(page.locator('#app .howto').count(), 1)
                self.assertEqual(page.evaluate(TEXTS_JS), [])
                self.assertEqual(page.locator('.howmore').count(),
                                 page.locator('.howbox > .howto + .howmore').count())

    def test_the_folds_open_and_stay_open(self):
        page = self.open_page(LAPTOP)
        for name, keys in FOLDS.items():
            with self.subTest(result=name):
                self.open_run(page, self.ids[name])
                got = page.locator('.howmore').evaluate_all('xs => xs.map(x => x.dataset.more)')
                self.assertEqual(sorted(got), sorted('how_' + k for k in keys))
        self.open_run(page, self.ids['setup-check-demo'])
        fold = page.locator('[data-more="how_limits"]')
        fold.locator('summary').focus()
        page.keyboard.press('Enter')
        self.assertEqual(fold.locator('li').all_inner_texts(), list(bpl.SETUP_HOW_POINTS))
        self.screenshot(page, 'how-to-read-open-1366')
        page.evaluate("document.querySelector('.howbox').dataset.old = '1'")
        page.set_viewport_size({'width': 1920, 'height': 1000})
        self.expect_js(page, "() => !document.querySelector('.howbox').dataset.old",
                       5000, 'the result drawn again after the resize')
        self.assertTrue(fold.evaluate('e => e.open'))

    def test_nothing_overflows_with_the_folds_open(self):
        for size in (LAPTOP, {'width': 2560, 'height': 1440}, 'phone'):
            page = self.open_page(size)
            for name in FOLDS:
                with self.subTest(size=size, result=name):
                    self.open_run(page, self.ids[name])
                    self.open_every_fold(page)
                    self.assertEqual(self.sideways_overflow(page), 0)


if __name__ == '__main__':
    unittest.main()
