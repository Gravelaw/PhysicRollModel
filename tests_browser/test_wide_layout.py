"""Issue 96: the laptop view for variable resolution. The front screen, an input step, a cause
result and a set-up result (every fold open) at laptop sizes from 1280 x 720 to 2560 x 1440: no
sideways scrolling; wider than 1366 the content column grows, the top bar lines up with it, and
running text keeps a readable line."""
from tests_browser.base import BrowserCase

BASE = {'width': 1366, 'height': 900}           # the size the guide images are taken at
LAPTOPS = ({'width': 1280, 'height': 720}, {'width': 1536, 'height': 864},
           {'width': 1920, 'height': 1080}, {'width': 2560, 'height': 1440})

COLUMN_JS = """() => { const w = document.querySelector('#app .wrap');
  const r = w.getBoundingClientRect(), pad = parseFloat(getComputedStyle(w).paddingLeft);
  const b = document.querySelector('.topbar .brand').getBoundingClientRect();
  const run = document.querySelector('.runbar');
  return {width: r.width, content_left: r.left + pad, brand_left: b.left,
          run_left: run ? run.firstElementChild.getBoundingClientRect().left : null}; }"""
# the widest paragraph of running text, in em of its own font size
MEASURE_JS = """() => Math.max(...Array.from(document.querySelectorAll('#app .howto, #app .card > p'))
  .filter(p => p.offsetParent && p.textContent.trim().length > 120)
  .map(p => p.getBoundingClientRect().width / parseFloat(getComputedStyle(p).fontSize)))"""


class WideLayout(BrowserCase):

    def _views(self, page):
        """(name, column) for each view, the page left on it; asserts no sideways scrolling."""
        out = {}
        self.goto(page)
        page.wait_for_selector('[data-way]')
        page.wait_for_load_state('networkidle')
        out['front'] = self._check(page, 'front')
        page.click('[data-example="example_battery_foil"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        out['input'] = self._check(page, 'input')
        for name, demo in (('cause', 'battery-foil-demo'), ('setup', 'setup-check-demo')):
            self.open_run(page, self.ids[demo])
            page.wait_for_selector('.result')
            self.open_every_fold(page)
            out[name] = self._check(page, name)
        return out

    def _check(self, page, name):
        self.assertEqual(self.sideways_overflow(page), 0, name)
        col = page.evaluate(COLUMN_JS)
        col['measure'] = page.evaluate(MEASURE_JS) if name != 'front' else 0
        return col

    def test_laptop_sizes(self):
        page = self.open_page(BASE)
        base = self._views(page)
        for size in LAPTOPS:
            w = size['width']
            with self.subTest(width=w):
                page = self.open_page(size)
                got = self._views(page)
                for name, col in got.items():
                    if w < BASE['width']:
                        continue
                    # wider than the base: the top bar (and the run bar) line up with the column
                    self.assertAlmostEqual(col['brand_left'], col['content_left'], delta=1.5,
                                           msg=name)
                    if col['run_left'] is not None:
                        self.assertAlmostEqual(col['run_left'], col['content_left'],
                                               delta=1.5, msg=name)
                    # running text stays a readable line (about 90 characters)
                    self.assertLessEqual(col['measure'], 42.5, name)
                    if w >= 1920:
                        self.assertGreater(col['width'], base[name]['width'] + 100, name)
                if w >= 1920:
                    # the result bar still sticks to the top, and "Take it with you" sits
                    # beside "How far to trust this" (after it in the page)
                    page.evaluate('window.scrollTo(0, 3000)')
                    top = page.evaluate("document.querySelector('.resbar')"
                                        ".getBoundingClientRect().top")
                    self.assertAlmostEqual(top, 0, delta=1)
                    pair = page.evaluate("""() => { const t = document.getElementById('trust');
                      const k = t.nextElementSibling;
                      return [t.getBoundingClientRect().top, k.getBoundingClientRect().top,
                              t.getBoundingClientRect().right < k.getBoundingClientRect().left]; }""")
                    self.assertAlmostEqual(pair[0], pair[1], delta=1)
                    self.assertTrue(pair[2])
                self.screenshot(page, f'wide-setup-{w}', full_page=False)
