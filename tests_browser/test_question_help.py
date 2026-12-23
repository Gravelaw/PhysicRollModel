"""Issue 88, family 9: the help under each question of the input steps, as it is drawn.

At most 20 words are visible on every step of both ways in and for every kind of fault; the rest
stands in the fold on the help's own line, closed at first. The fold opens from the keyboard, keeps
the focus, stays open when the step is drawn again and is named for the question it belongs to.
Nothing scrolls sideways with every fold open. Screenshots ``question-help-*``.
"""
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from tests_browser.base import BrowserCase
from tests_browser.test_rows import LAPTOP

SIZES = (LAPTOP, {'width': 1920, 'height': 1080}, 'phone')
WAYS = {'causes': ('example_battery_foil', ('see', 'rolling', 'mill')),
        'setup': ('example_setup_check', tuple(bpl.SETUP_STEPS))}
# drawn as pictures and as chips under headings, with no help on the page (the data sheet has it)
NO_HELP = ('fault_kind', 'orientation')
KIND = 'input[data-chip="fault_kind"][data-v=\'"{}"\']'
# every fold but those of the helps, so that every question is on the page
OPEN_JS = """() => document.querySelectorAll('#app details:not([open]):not(.qmore)')
  .forEach(d => { d.open = true; })"""
HELPS_JS = r"""() => [...document.querySelectorAll('#app .q')].filter(q => q.getClientRects().length)
  .map(q => ({id: q.dataset.q, help: (q.querySelector('.help') || {}).innerText || '',
              more: q.querySelectorAll('.qmore').length,
              open: q.querySelectorAll('.qmore[open]').length}))"""


class QuestionHelp(BrowserCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose

    def steps(self, page, way):
        """Each step of a worked example of this way in, every group of questions open."""
        example, steps = WAYS[way]
        self.goto(page)
        page.click(f'[data-example="{example}"]')
        for i, step in enumerate(steps):
            page.wait_for_selector(f'.progress [data-step="{step}"][aria-current="step"]')
            page.wait_for_load_state('networkidle')
            page.evaluate(OPEN_JS)
            page.wait_for_load_state('networkidle')
            yield step
            if i + 1 < len(steps):
                page.click('.nextbtn')

    def check_helps(self, page):
        """The helps drawn now: within the budget, the fold closed and there where it has text."""
        got = page.evaluate(HELPS_JS)
        self.assertGreater(len(got), 2)
        for h in got:
            self.assertLessEqual(len(h['help'].split()), bpl.HELP_WORDS, h)
            self.assertEqual(h['open'], 0, h)
        return {h['id']: h for h in got}

    def test_every_help_on_both_ways_in(self):
        page = self.open_page(LAPTOP)
        for way in WAYS:
            seen = {}
            for step in self.steps(page, way):
                with self.subTest(way=way, step=step):
                    seen.update(self.check_helps(page))
            known = {**bpl.QUESTION_BY_ID, **bpl.RECIPE_QUESTION_BY_ID}
            # the tick "my real values" and the name of the case are no questions of the tables
            self.assertLessEqual(set(seen) - set(known), {'own_mill', None})
            for qid, h in ((i, x) for i, x in seen.items() if i in known):
                with self.subTest(way=way, question=qid):
                    q = known[qid]
                    more = '' if qid in NO_HELP else q.help_more
                    if way == 'setup' and qid in bpl.SETUP_WORDS['helps']:
                        more = bpl.SETUP_WORDS['helps_more'][qid]
                    elif way == 'setup' and qid == 'product':
                        more = bpl.SETUP_WORDS['product_help_more']
                    elif way == 'setup' and qid == 'route':
                        more = ''
                    self.assertEqual(h['more'], 1 if more else 0)
            self.assertGreater(sum(h['more'] for h in seen.values()), 60)

    def test_every_kind_of_fault(self):
        page = self.open_page(LAPTOP)
        self.goto(page)
        page.click('[data-way="causes"]')
        page.wait_for_selector('#f-q-fault_kind')
        for kind in bf.KIND_IDS:
            if kind == bf.BANDS:
                continue
            with self.subTest(kind=kind):
                page.check(KIND.format(kind))
                page.wait_for_selector(KIND.format(kind) + ':checked')
                page.wait_for_load_state('networkidle')
                page.evaluate(OPEN_JS)
                seen = self.check_helps(page)
                if 'pitch_observations' in seen:
                    q = bpl.QUESTION_BY_ID['pitch_observations']
                    fold = page.locator('#f-q-pitch_observations .qmore')
                    self.assertEqual(fold.locator('p').text_content(), q.more_of(kind))

    def test_the_fold_opens_from_the_keyboard_and_stays_open(self):
        page = self.open_page(LAPTOP)
        q = bpl.QUESTION_BY_ID['positions_repeat']
        next(self.steps(page, 'causes'))
        fold = page.locator('#f-q-positions_repeat .qmore')
        title = fold.locator('summary')
        self.assertEqual(title.text_content(), 'More about this question: ' + q.wording)
        self.assertFalse(fold.locator('p').is_visible())
        # one tab stop, before the answers of the question
        page.evaluate("""() => { const s = document.querySelector('#f-q-positions_repeat .qmore summary');
            const all = [...document.querySelectorAll('#app button, #app input, #app select, '
              + '#app summary, #app a[href]')].filter(e => e.getClientRects().length && !e.disabled
              && e.tabIndex >= 0 && e.type !== 'radio');
            all[all.indexOf(s) - 1].focus(); }""")
        for _ in range(3):                     # a group of chips may stand between
            page.keyboard.press('Tab')
            if title.evaluate('e => e === document.activeElement'):
                break
        self.assertTrue(title.evaluate('e => e === document.activeElement'))
        page.keyboard.press('Enter')
        self.assertTrue(fold.locator('p').is_visible())
        self.assertEqual(fold.locator('p').inner_text(), q.help_more)
        self.assertTrue(title.evaluate('e => e === document.activeElement'))
        self.screenshot(page, 'question-help-open-1366', full_page=False)
        # the step drawn again: another step and back
        page.click('.nextbtn')
        page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        page.go_back()
        page.wait_for_selector('#f-q-positions_repeat')
        self.assertTrue(fold.evaluate('e => e.open'))
        title.focus()
        page.keyboard.press('Space')
        self.assertFalse(fold.locator('p').is_visible())

    def test_nothing_overflows_with_every_fold_open(self):
        for size in SIZES:
            page = self.open_page(size)
            for way in WAYS:
                for step in self.steps(page, way):
                    with self.subTest(size=size, way=way, step=step):
                        self.assertEqual(self.sideways_overflow(page), 0)
                        self.open_every_fold(page)
                        self.assertEqual(self.sideways_overflow(page), 0)
                        # no help or fold is wider than its question
                        self.assertEqual(page.evaluate("""() => [...document.querySelectorAll(
                          '#app .helpbox')].filter(b => b.getClientRects().length
                          && b.scrollWidth > b.closest('.q').clientWidth + 1)
                          .map(b => b.closest('.q').dataset.q)"""), [])


if __name__ == '__main__':
    unittest.main()
