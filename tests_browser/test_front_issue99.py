"""Issue 99: the front page under the name PhysicRoll: the ten kinds of fault as buttons that open
step 1 with that kind chosen, "Start" without one, the set-up card and what it covers; the header
with its standing line on every screen; nothing overflows at the laptop sizes."""
from tests_browser.base import BrowserCase

from physicroll import app_name
from physicroll import band_faults as bf
from physicroll import band_plain as bpl

SIZES = ((1366, 900), (1920, 1080), (2560, 1440))
KIND_JS = ("() => { const i = document.querySelector('#f-q-fault_kind input:checked');"
           " return i ? JSON.parse(i.dataset.v) : undefined; }")
# text cut off or running out of its box, anywhere on the front page or in the header
CUT_JS = """() => Array.from(document.querySelectorAll('.topbar *, #app .front *'))
  .filter(e => !e.closest('svg') && !e.classList.contains('sr') && e.offsetParent
               && !e.closest('.exlist') && e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0)
  .map(e => e.className || e.tagName)"""


def with_plant_words(label, also):
    """A kind's name with the plant's words for it joined to its hint (issue 101)."""
    if not also:
        return label
    return f'{label[:-1]}, {also})' if label.endswith(')') else f'{label} ({also})'


class FrontPage(BrowserCase):

    def front(self, size=(1366, 900), **kw):
        page = self.open_page({'width': size[0], 'height': size[1]}, **kw)
        self.goto(page)
        page.wait_for_selector('[data-way]')
        page.wait_for_load_state('networkidle')
        return page

    def step1(self, page):
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')

    def test_what_the_page_says(self):
        page = self.front()
        self.assertEqual(page.title(), app_name.APP_NAME)
        self.assertEqual(page.inner_text('.topbar h1'), app_name.APP_NAME)
        self.assertEqual(page.inner_text('.topbar small'), app_name.APP_SUBTITLE)
        self.assertEqual(page.inner_text('.topbar .appline'), app_name.APP_LINE)
        self.assertEqual(page.inner_text('.front-lead'), app_name.APP_SENTENCE)
        self.assertEqual(page.locator('[data-way-card]').count(), 2)          # no third way in
        words = dict(bf.KINDS)
        buttons = page.locator('[data-way-card="causes"] [data-way-kind]')
        self.assertEqual([' '.join(t.split()) for t in buttons.all_text_contents()],
                         [with_plant_words(words[k], bf.KIND_ALSO.get(k))
                          for _, ks in bf.KIND_GROUPS for k in ks])
        self.assertEqual(page.locator('[data-way-card="causes"] h4').all_inner_texts(),
                         [t for t, _ in bf.KIND_GROUPS])
        self.assertEqual(page.locator('[data-way-card="setup"] .waycovers li').all_inner_texts(),
                         [w for w, _ in bpl.SETUP_COVERS])
        self.assertEqual(page.locator('#app [data-example]').count(), 3)

    def test_a_kind_opens_step_1_with_it_chosen(self):
        for kind in bf.KIND_IDS:
            with self.subTest(kind=kind):
                page = self.front()
                page.click(f'[data-way-kind="{kind}"]')
                self.step1(page)
                self.assertEqual(page.evaluate(KIND_JS), None if kind == bf.BANDS else kind)
                self.assertIn('way=causes', page.url)
                if kind == bf.BANDS:
                    self.assertEqual(page.locator('.picks').count(), 1)
                else:
                    self.assertEqual(page.locator('.picks').count(), 0)
                    first = next(q for q in bpl.FAULT_KIND_ORDER[kind]
                                 if not bpl.QUESTION_BY_ID[q].show_if)
                    self.assertEqual(page.locator(f'[data-q="{first}"]').count(), 1)

    def test_start_without_a_kind(self):
        page = self.front()
        page.click('[data-way="causes"]')
        self.step1(page)
        self.assertIsNone(page.evaluate(KIND_JS))
        self.assertEqual(page.locator('.picks').count(), 1)
        self.assertEqual(page.title(), 'Find causes - PhysicRoll')

    def test_another_kind_later_and_back(self):
        page = self.front()
        page.click('[data-way-kind="holes"]')
        self.step1(page)
        page.click('.wayline [data-front]')
        page.wait_for_selector('[data-way-kind="holes"][aria-current="true"]')
        page.click('[data-way-kind="wrinkle"]')
        self.step1(page)
        self.assertEqual(page.evaluate(KIND_JS), 'wrinkle')
        page.click('.wayline [data-front]')
        page.click('[data-way-kind="bands"]')
        self.step1(page)
        self.assertIsNone(page.evaluate(KIND_JS))
        # from a later step a kind still opens step 1
        page.click('.progress [data-step="mill"]')
        page.click('.wayline [data-front]')
        page.click('[data-way-kind="coil"]')
        self.step1(page)
        self.assertEqual(page.evaluate(KIND_JS), 'coil')

    def test_the_set_up_card(self):
        page = self.front()
        page.click('[data-way="setup"]')
        page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        self.assertIn('way=setup', page.url)
        self.assertEqual(page.title(), 'Set-up check - PhysicRoll')
        self.assertEqual(page.inner_text('.topbar h1'), 'PhysicRoll')

    def test_the_header_on_results(self):
        page = self.open_page()
        for demo in ('battery-foil-demo', 'setup-check-demo'):
            self.open_run(page, self.ids[demo])
            page.wait_for_selector('.result')
            self.assertTrue(page.locator('.topbar .appline').is_visible())
            self.assertEqual(page.inner_text('.topbar h1'), 'PhysicRoll')

    def test_nothing_overflows(self):
        for size in SIZES:
            for scheme in ('light', 'dark'):
                with self.subTest(size=size, scheme=scheme):
                    page = self.front(size, color_scheme=scheme)
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.assertEqual(page.evaluate(CUT_JS), [])
                    # both main buttons are on the first screen, without scrolling
                    for way in bpl.WAY_IDS:
                        box = page.locator(f'[data-way="{way}"]').bounding_box()
                        self.assertLess(box['y'] + box['height'], size[1])
        page = self.open_page('phone')
        self.goto(page)
        page.wait_for_selector('[data-way]')
        self.assertEqual(self.sideways_overflow(page), 0)
        self.assertEqual(page.evaluate(CUT_JS), [])

    def test_keyboard_order_and_focus_ring(self):
        page = self.front()
        want = [k for _, ks in bf.KIND_GROUPS for k in ks]
        got = []
        for _ in range(20):
            page.keyboard.press('Tab')
            k, w, ring = page.evaluate(
                "() => { const e = document.activeElement, s = getComputedStyle(e); return "
                "[e.dataset.wayKind || null, e.dataset.way || null,"
                " s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2]; }")
            if k or w:
                got.append(k or 'way:' + w)
                self.assertTrue(ring, got[-1])
        self.assertEqual(got, want + ['way:causes', 'way:setup'])
        # Enter on a kind works as a click
        page.focus('[data-way-kind="edge"]')
        page.keyboard.press('Enter')
        self.step1(page)
        self.assertEqual(page.evaluate(KIND_JS), 'edge')
