"""SPEC30 package 13: the worked example of the machine as it is, in the browser.

(a) The starting points of the set-up path list it among the worked examples (the list is drawn
open for the picture: a closed select shows one line), and choosing it loads it; (b) its set-up
result at the top, from the fixture run of the committed result (``fixtures.DEMOS``), light at
both sizes and dark on the desktop; (c) its part "Between the passes"; (d) its one-sided line
under the table of F2. Screenshots ``s30p13-*``.
"""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS

PID = 'example_machine_today'
DEMO = 'machine-today-demo'
LABEL = 'Worked example: the battery-foil mill as it is'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'


class MachineToday(BrowserCase):

    def _top(self, page, selector):
        page.locator(selector).first.evaluate(
            "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")

    def test_a_in_the_list_of_worked_examples(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page)
                page.click('[data-example="example_setup_check"]')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                examples = page.eval_on_selector_all(
                    '#f-preset optgroup[label="Worked examples"] option',
                    'els => els.map(e => [e.value, e.textContent])')
                self.assertEqual(examples[-1], [PID, LABEL])
                self.assertEqual([x[0] for x in examples],
                                 ['example_setup_check', 'example_along_coil',
                                  'example_setup_forces', 'example_recipe', PID])
                page.select_option('#f-preset', PID)
                self.expect_js(page, "() => { const s = document.querySelector('#f-preset');"
                               f" return !!s && s.value === '{PID}'; }}", 20_000,
                               'the example is the starting point')
                page.wait_for_load_state('networkidle')
                self.expect_js(page, "() => document.body.innerText.indexOf('Checking the "
                               "inputs') < 0", 20_000, 'the input check answered')
                self.assertEqual(page.locator('#app .q.bad').count(), 0)
                self.assertNotIn('error', page.inner_text('.startline').lower())
                self.assertEqual(self.sideways_overflow(page), 0)
                # the picture: the select drawn open as a list
                page.eval_on_selector('#f-preset', 'e => { e.size = e.options.length + 3; }')
                self._top(page, '.startline')
                self.screenshot(page, f's30p13-a-example-list-{vp}', full_page=False)

    def test_b_c_d_the_result(self):
        rid = self.ids[DEMO]
        s = self.summary_of(rid)
        f2 = next(x for x in s['setup_view']['one_sided']['passes'] if x['pass_id'] == 'F2')
        for vp in VIEWPORTS:
            for scheme in (('light', 'dark') if vp == 'desktop' else ('light',)):
                with self.subTest(viewport=vp, scheme=scheme):
                    tag = '' if scheme == 'light' else '-dark'
                    page = self.open_page(vp, color_scheme=scheme)
                    self.open_run(page, rid)
                    page.wait_for_selector('.result .headline-s')
                    self.assertEqual(self.sideways_overflow(page), 0)
                    # (b) the summary and the first table
                    self.screenshot(page, f's30p13-b-result-top{tag}-{vp}', full_page=False)
                    if scheme == 'dark':
                        continue
                    # (b) continued: the first table, under "How close each limit is"
                    page.locator('#app h2', has_text='How close each limit is').first.evaluate(
                        "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                    self.screenshot(page, f's30p13-b-first-table-{vp}', full_page=False)
                    # (c) the part "Between the passes" (its chart is drawn once in sight)
                    self._top(page, '#between-passes')
                    page.wait_for_selector('#between-passes .ecchart svg')
                    self.assertEqual(page.inner_text('#between-passes .takeaway-line'),
                                     s['between_passes_view']['sentence'])
                    self._top(page, '#between-passes')
                    self.screenshot(page, f's30p13-c-between-passes-{vp}', full_page=False)
                    # (d) the one-sided line under the table of F2
                    if page.locator('.result #vtab-pass').count():
                        page.click('.result #vtab-pass')
                    page.click(f'.result .ptab[data-pass="{F2}"]')
                    page.wait_for_load_state('networkidle')
                    chip = page.locator('.result .passbody .oschip')
                    chip.wait_for()
                    self.assertEqual(chip.inner_text(), f2['line'])
                    chip.evaluate("e => e.scrollIntoView({block: 'center'})")
                    chip.focus()
                    page.wait_for_selector('.tip', state='visible')
                    self.assertEqual(page.inner_text('.tip'), f2['tip'])
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.screenshot(page, f's30p13-d-one-sided-line-{vp}', full_page=False)


if __name__ == '__main__':
    unittest.main()
