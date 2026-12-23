"""Issue 88, family 3: the rows of a set-up result, as they are drawn.

A row is one line; its fold ("details") holds the full words, both estimates and the source, two
can be open at once, and what is open stays open when the result is drawn again. The three rows
compared only where their limit applies say so on the line. The table card is measured at
1366 x 900 in more than one font (see ``TALLEST``). Nothing scrolls sideways or overlaps from
1100 to 2560 px or on a phone. Screenshots ``setup-rows-*``.
"""
import unittest

from physicroll import band_plain as bpl
from tests_browser.base import BrowserCase
from tests_browser.test_rows import FONT_JS, FONTS, HAS_FONT_JS, LAPTOP, LINE

DEMOS = ('setup-check-demo', 'setup-check-forces-demo', 'along-coil-demo', 'recipe-demo',
         'machine-today-demo')
# The height of the table card and of the whole page, in screens of 1366 x 900, in DejaVu Sans,
# the widest font measured and the tallest for every example (``tests_browser/test_rows.py``).
# The target of issue 88 for the whole page is 6 screens: no example keeps it, and the rows alone
# cannot bring it there (the other cards make up 2 to 8 screens).
# The whole page is one row of buttons (0.055 screens) higher than the rows alone left it: "Take it
# with you" gained "Print a one-page summary" (family 8).
TALLEST = {'setup-check-demo': (5.748, 14.012), 'setup-check-forces-demo': (5.938, 8.396),
           'along-coil-demo': (5.799, 12.092), 'recipe-demo': (5.896, 13.367),
           'machine-today-demo': (5.800, 12.994)}
ROW = '#passpanel .srow:has(details[data-more$=":{}"])'
# no part of a row lies on another one
OVERLAP_JS = r"""() => [...document.querySelectorAll('#setup-table .srow')].filter(li => {
  const box = s => { const e = li.querySelector(s); if (!e) { return []; }
    const r = document.createRange(); r.selectNodeContents(e); return [...r.getClientRects()]; };
  const hit = (a, b) => a.some(x => b.some(y => x.left < y.right - 1 && y.left < x.right - 1 &&
                                                x.top < y.bottom - 3 && y.top < x.bottom - 3));
  const parts = ['.s1', '.s2', '.s3', '.rdet > summary'].map(box);
  return parts.some((a, i) => parts.some((b, j) => j > i && hit(a, b)));
}).map(li => li.innerText)"""


class RowsOfASetUp(BrowserCase):
    def _rows(self, name, i=-1):
        v = self.summary_of(self.ids[name])['setup_view']
        rows = [r for g in v['passes'][i]['groups'] for r in g['rows']]
        return {r['id']: r for r in rows + (v['route_rows'] if i == -1 else [])}

    def test_a_row_is_one_line_and_its_fold_holds_the_rest(self):
        page = self.open_page(LAPTOP)
        self.open_run(page, self.ids['setup-check-demo'])
        rows = self._rows('setup-check-demo')
        self.assertEqual(page.locator('#passpanel .srow details[open]').count(), 0)
        for rid, r in rows.items():
            with self.subTest(row=rid):
                row = page.locator(ROW.format(rid))
                text = ' '.join(row.inner_text().split())
                for part in (r['short']['name'], r['short']['status'], r['short']['value'],
                             r['short']['limit'], r['short']['origin'], r['short']['tag']):
                    self.assertIn(part, text)
                self.assertNotIn(r['details'][0], text)
        for rid in ('thickness', 'mill_force'):
            page.locator(ROW.format(rid) + ' .rdet > summary').focus()
            page.keyboard.press('Enter')

        def both_open():
            self.assertEqual(page.locator('#passpanel .srow > details[open]').count(), 2)
            for rid in ('thickness', 'mill_force'):
                r, text = rows[rid], ' '.join(page.inner_text(ROW.format(rid)).split())
                for part in [r['name'], r['status_words'], r['value'], r['limit'], r['margin'],
                             r['short']['units'], *r['details']]:
                    self.assertIn(' '.join(part.split()), text)
        both_open()
        self.screenshot(page, 'setup-rows-two-open-1366')
        page.evaluate("document.querySelector('#passpanel .srow').dataset.old = '1'")
        page.set_viewport_size({'width': 1920, 'height': 1000})
        self.expect_js(page, "() => !document.querySelector('#passpanel .srow').dataset.old",
                       5000, 'the result drawn again after the resize')
        both_open()

    def test_the_three_rows_say_where_they_apply(self):
        page = self.open_page(LAPTOP)
        self.open_run(page, self.ids['setup-check-demo'])
        for rid, said in (('herringbone', ('no comparison', 'hard Al-Mg alloys only')),
                          ('strength_elongation', ('no comparison', 'enter the tensile strength')),
                          ('skidding', ('not assessed', 'the model overstates it'))):
            text = ' '.join(page.inner_text(ROW.format(rid)).split())
            for part in said + ('not compared',):
                self.assertIn(part, text)
        self.screenshot(page, 'setup-rows-1366')

    def test_the_caveat_stands_once_at_the_head(self):
        page = self.open_page(LAPTOP)
        self.open_run(page, self.ids['setup-check-demo'])
        self.assertEqual(page.inner_text('#setup-table').count(bpl.ROWS_CAVEAT), 1)

    def test_height(self):
        page = self.open_page(LAPTOP)
        self.goto(page)
        fonts = [''] + [f for f in FONTS if page.evaluate(HAS_FONT_JS, f)]
        self.assertEqual(set(TALLEST), set(DEMOS))
        for name, (card, whole) in TALLEST.items():
            self.open_run(page, self.ids[name])
            for font in fonts:
                with self.subTest(result=name, font=font or 'the font of this machine'):
                    page.evaluate(FONT_JS, font)
                    self.assertLessEqual(page.evaluate(
                        "document.querySelector('#setup-table').offsetHeight / innerHeight"),
                        card + LINE)
                    self.assertLessEqual(page.evaluate(
                        'document.documentElement.scrollHeight / innerHeight'), whole + 2 * LINE)

    def test_nothing_overflows_or_overlaps(self):
        for size in (LAPTOP, {'width': 1100, 'height': 800}, {'width': 1920, 'height': 1080},
                     {'width': 2560, 'height': 1300}, 'phone'):
            page = self.open_page(size)
            for name in DEMOS:
                with self.subTest(size=size, result=name):
                    self.open_run(page, self.ids[name])
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.assertEqual(page.evaluate(OVERLAP_JS), [])


if __name__ == '__main__':
    unittest.main()
