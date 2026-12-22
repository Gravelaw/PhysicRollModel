"""Issue 88, family 2: the rows of the rule-based kinds, as they are drawn.

A row's fold ("More about this cause") holds the full texts, two can be open at once, and what is
open stays open when the window is resized and when the result is drawn again. What is our
reading is visible with every fold closed. The page is measured at 1366 x 900: 2 screens where a
kind reaches the target, else its height is pinned so that it cannot grow unnoticed. Nothing
scrolls sideways or overlaps at 1366, 1920 and 2560 px or on a phone. Screenshots ``rows-*``.
"""
import unittest

from tests_browser import fixtures
from tests_browser.base import BrowserCase
from tests_browser.test_first_screen import WORDS_JS

LAPTOP = {'width': 1366, 'height': 900}
# the height of the result in screens of 1366 x 900: the target is 2; a kind with more rows or
# more computed lines is pinned at what it takes (rounded up to 0.05)
SCREENS = {'holes': 2.0, 'edge': 2.0, 'matt_side': 2.0, 'coil': 2.15, 'wrinkle': 2.15,
           'stuck_laps': 2.35, 'stuck_laps-15um': 2.35, 'after_anneal': 2.35, 'thickness': 2.5,
           'scratch': 2.5, 'spots': 2.9}
ROW_WORDS = 90          # the words of the longest row, its fold closed
ROW = '.result #shortlist li[data-fault="{}"]'
# no part of a row lies on another one: the name line and the fold's title, the two columns
OVERLAP_JS = r"""ul => [...ul.children].filter(li => {
  const box = s => { const e = li.querySelector(s); if (!e) { return []; }
    const r = document.createRange(); r.selectNodeContents(e); return [...r.getClientRects()]; };
  const hit = (a, b) => a.some(x => b.some(y => x.left < y.right - 1 && y.left < x.right - 1 &&
                                                x.top < y.bottom - 3 && y.top < x.bottom - 3));
  const parts = ['.hname', '.fwhy', '.fdo', '.rowmore > summary'].map(box);
  return parts.some((a, i) => parts.some((b, j) => j > i && hit(a, b)));
}).map(li => li.dataset.fault)"""


class RowsOfAFault(BrowserCase):
    @classmethod
    def prepare_runs(cls, root, ids):
        ids.update(fixtures.add_fault_runs(root))

    def _rows(self, name):
        return self.summary_of(self.ids[name])['fault_view']['rows']

    def test_the_fold_holds_the_full_texts_and_stays_open(self):
        page = self.open_page(LAPTOP)
        self.open_run(page, self.ids['stuck_laps-15um'])
        rows = {r['id']: r for r in self._rows('stuck_laps-15um')}
        a, b = 'wound_too_tight', 'lap_slip_damage'
        self.assertEqual(page.locator('.faultrows details[open]').count(), 0)
        for rid in (a, b):
            row = page.locator(ROW.format(rid))
            self.assertNotIn(rows[rid]['computed_lines'][0], row.inner_text())
            title = row.locator('details.rowmore > summary')
            self.assertIn(f'{rows[rid]["sources_count"]} sources', title.inner_text())
            title.focus()
            page.keyboard.press('Enter')

        def both_open():
            self.assertEqual(page.locator('.faultrows details[open]').count(), 2)
            for rid in (a, b):
                r, text = rows[rid], ' '.join(page.inner_text(ROW.format(rid)).split())
                for part in (r['check'], r['mechanism'], ' '.join(r['computed_lines']),
                             r['computed_note'], r['sources_line'], r['note'][1:],
                             r['read_line']):
                    self.assertIn(' '.join(part.split()), text)
        both_open()
        self.screenshot(page, 'rows-two-open-1366')
        page.evaluate("document.querySelector('.faultrows').dataset.old = '1'")
        page.set_viewport_size({'width': 1920, 'height': 1000})
        self.expect_js(page, "() => !document.querySelector('.faultrows').dataset.old", 5000,
                       'the result drawn again after the resize')
        both_open()
        self.assertEqual(self.sideways_overflow(page), 0)
        page.click(ROW.format(a) + ' details.rowmore > summary')
        self.assertEqual(page.locator('.faultrows details[open]').count(), 1)

    def test_our_reading_is_visible_with_the_folds_closed(self):
        page = self.open_page(LAPTOP)
        for name in fixtures.FAULT_LOOKS:
            self.open_run(page, self.ids[name])
            for r in self._rows(name):
                tag = page.locator(ROW.format(r['id']) + ' .hname .basis')
                self.assertEqual(tag.count(), int(r['basis'] != 'published'), r['id'])
                if tag.count():
                    self.assertTrue(tag.is_visible())
                    self.assertEqual(tag.inner_text(), r['basis_words'])

    def test_height_and_words(self):
        page = self.open_page(LAPTOP)
        for name, limit in SCREENS.items():
            with self.subTest(result=name):
                self.open_run(page, self.ids[name])
                self.assertLessEqual(page.evaluate(
                    'document.documentElement.scrollHeight / innerHeight'), limit)
                for li in page.locator('.faultrows > li').all():
                    self.assertLessEqual(li.evaluate(WORDS_JS), ROW_WORDS)
                self.assertLessEqual(page.locator('#trust .trustcols > div:last-child > ul > li')
                                     .count(), 3)
        self.assertEqual(set(SCREENS), {*fixtures.FAULT_LOOKS, 'stuck_laps-15um'})

    def test_three_causes_on_one_screen(self):
        page = self.open_page(LAPTOP)
        for name in SCREENS:
            self.open_run(page, self.ids[name])
            tall = page.locator('.faultrows > li').evaluate_all(
                'xs => xs.map(x => x.getBoundingClientRect().height)')
            self.assertLess(max(sum(tall[i:i + 3]) for i in range(len(tall) - 2)), 600, name)

    def test_nothing_overflows_or_overlaps(self):
        for size in (LAPTOP, {'width': 1100, 'height': 800}, {'width': 1920, 'height': 1080},
                     {'width': 2560, 'height': 1300}, 'phone'):
            page = self.open_page(size)
            for name in SCREENS:
                with self.subTest(size=size, result=name):
                    self.open_run(page, self.ids[name])
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.assertEqual(page.locator('.faultrows').evaluate(OVERLAP_JS), [])

    def test_the_general_lines_fold(self):
        page = self.open_page(LAPTOP)
        self.open_run(page, self.ids['thickness'])
        lines = self.summary_of(self.ids['thickness'])['limitations']
        self.assertNotIn(lines[-1], page.inner_text('#trust'))
        page.click('#trust details[data-more="always"] > summary')
        for x in lines:
            self.assertIn(x, page.inner_text('#trust'))


if __name__ == '__main__':
    unittest.main()
