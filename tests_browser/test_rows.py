"""Issue 88, family 2: the rows of the rule-based kinds, as they are drawn.

A row's fold ("More about this cause") holds the full texts, two can be open at once, and what is
open stays open when the window is resized and when the result is drawn again. What is our
reading is visible with every fold closed. The page is measured at 1366 x 900 in more than one font
(see ``TALLEST``), so that it cannot grow unnoticed and the check holds on any machine. Nothing
scrolls sideways or overlaps at 1366, 1920 and 2560 px or on a phone. Screenshots ``rows-*``.
"""
import itertools
import unittest

from tests_browser import fixtures
from tests_browser.base import BrowserCase
from tests_browser.test_first_screen import WORDS_JS

LAPTOP = {'width': 1366, 'height': 900}
# The height of each result in screens of 1366 x 900. The page asks for the system's own font
# (``system-ui``), so its lines wrap differently on every machine: measured with one browser in
# Inter, DejaVu Sans, Liberation Sans (Arial's widths), FreeSans and Carlito (Calibri's widths), the
# same page differs by 4 to 12 %. DejaVu Sans, the widest, is the tallest for every kind; it is also
# what the checks on GitHub draw with (the same heights to three decimals). Kept here: the height in
# DejaVu Sans. The headroom on top is one line of text, for a font that breaks one line more.
# Holes: 1.987 until the metallurgy review of 2026-12-23, whose correction of an answer ("at the
# holes looked at", not "at the hole": a magnifier shows some of them) breaks a line more in rows.
# Every kind but one grew by up to 0.058 on 2026-12-29: one line on the card of the checks says to
# check a roll, nozzle, wiper or coil by hand only with the mill stopped, locked out and secured.
# Scratches: 2.589 until the check of the fixed point itself said so too (the same day).
TALLEST = {'holes': 2.086, 'edge': 2.034, 'matt_side': 1.928, 'coil': 2.283, 'wrinkle': 2.269,
           'stuck_laps': 2.451, 'stuck_laps-15um': 2.476, 'after_anneal': 2.464,
           'thickness': 2.660, 'scratch': 2.639, 'spots': 3.001}
LINE = 24 / 900
# The target is 2 screens. Only the matt side keeps it in every font with the headroom. Holes
# (1.94 to 2.09) and edge faults (1.94 to 2.03) are "about 2", not "at most 2"; the others are over
# it in every font.
AT_MOST_2 = {'matt_side'}
# fonts the page is also measured in when the machine has them: then the wrapping, and so the
# height, is the same everywhere, and a page that grows by a line or two is seen
FONTS = ('DejaVu Sans', 'Liberation Sans')
# a style of the test only; the page's own styles stay as they are
FONT_JS = '''font => { const s = new CSSStyleSheet();
  s.replaceSync(font ? `body, svg text { font-family: "${font}" !important; }` : '');
  document.adoptedStyleSheets = [s]; }'''
HAS_FONT_JS = '''font => { const c = document.createElement('canvas').getContext('2d');
  const wide = f => { c.font = '40px ' + f; return c.measureText('Handgloves and coils').width; };
  return wide(`"${font}", monospace`) !== wide('monospace'); }'''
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

    def test_a_redraw_keeps_the_place(self):
        """A person who has just resized the window and presses a chip (or opens a row's fold)
        before the page has drawn the result again: the redraw keeps the focus, and what was
        jumped to stays where it was, below the bar."""
        page = self.open_page(LAPTOP)
        self.open_run(page, self.ids['holes'])
        where = """() => { const a = document.activeElement, r = a.getBoundingClientRect();
            return [a.tagName, a.textContent, Math.round(r.top),
                    r.top >= document.querySelector('.resbar').getBoundingClientRect().bottom - 2]; }"""
        chip = '.rb-chip[data-jump="{}"]'
        widths = itertools.cycle((LAPTOP['width'] + 60, LAPTOP['width']))
        for press, tag in ((chip.format('shortlist'), 'H2'), (chip.format('checknext'), 'H2'),
                           (chip.format('trust'), 'H2'),
                           ('.faultrows li:nth-child(2) .rowmore > summary', 'SUMMARY')):
            with self.subTest(pressed=press):
                # the page draws the result again 250 ms after a change of 40 px or more
                page.evaluate("document.querySelector('#shortlist').dataset.old = '1'")
                page.set_viewport_size(dict(LAPTOP, width=next(widths)))
                page.click(press)
                before = page.evaluate(where)
                page.wait_for_selector('#shortlist:not([data-old])')
                self.assertEqual(page.evaluate(where), before)
                self.assertEqual((before[0], before[3]), (tag, True), before)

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
        self.goto(page)
        fonts = [''] + [f for f in FONTS if page.evaluate(HAS_FONT_JS, f)]
        for name, tallest in TALLEST.items():
            with self.subTest(result=name):
                self.open_run(page, self.ids[name])
                for font in fonts:
                    page.evaluate(FONT_JS, font)
                    high = page.evaluate('document.documentElement.scrollHeight / innerHeight')
                    self.assertLessEqual(high, tallest + LINE, font or 'the font of this machine')
                    if name in AT_MOST_2:
                        self.assertLessEqual(high, 2, font or 'the font of this machine')
                for li in page.locator('.faultrows > li').all():
                    self.assertLessEqual(li.evaluate(WORDS_JS), ROW_WORDS)
                self.assertLessEqual(page.locator('#trust .trustcols > div:last-child > ul > li')
                                     .count(), 3)
        self.assertEqual({n for n, x in TALLEST.items() if x + LINE <= 2}, AT_MOST_2)
        self.assertEqual(set(TALLEST), {*fixtures.FAULT_LOOKS, 'stuck_laps-15um'})

    def test_three_causes_on_one_screen(self):
        page = self.open_page(LAPTOP)
        for name in TALLEST:
            self.open_run(page, self.ids[name])
            tall = page.locator('.faultrows > li').evaluate_all(
                'xs => xs.map(x => x.getBoundingClientRect().height)')
            # 206 to 401 px in the five fonts named above, of the 842 px below the bar
            self.assertLess(max(sum(tall[i:i + 3]) for i in range(len(tall) - 2)), 600, name)

    def test_nothing_overflows_or_overlaps(self):
        for size in (LAPTOP, {'width': 1100, 'height': 800}, {'width': 1920, 'height': 1080},
                     {'width': 2560, 'height': 1300}, 'phone'):
            page = self.open_page(size)
            for name in TALLEST:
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
