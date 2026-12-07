"""B3: the set-up path: a worked example, Run, the result, the pass tabs with the arrow keys
(SPEC28 package 2)."""
import unittest

from tests_browser.base import BrowserCase, VIEWPORTS
from tests_browser import fixtures

EXAMPLE = 'example_setup_check'


class SetupPath(BrowserCase):
    engine_demo = 'setup-check-demo'

    def _selected(self, page):
        return page.evaluate("""() => {
            const t = document.querySelector('.ptab[aria-selected="true"]');
            return {pass: t && t.dataset.pass, focused: document.activeElement === t}; }""")

    def test_b3_example_run_result_pass_tabs(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                self.goto(page)
                page.click(f'[data-example="{EXAMPLE}"]')
                page.wait_for_selector('.progress [aria-current="step"]')
                page.wait_for_load_state('networkidle')
                self.assertIn('way=setup', page.url)
                self.screenshot(page, f'b3-step1-{vp}', full_page=False)
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                self.assertEqual(page.inner_text('#run-title'), 'Checking the set-up')
                self.screenshot(page, f'b3-waiting-{vp}', full_page=False)
                self.gate.release()
                # SPEC28 package 9: on a phone "Both" opens on the whole route; the pass tabs are
                # the second of its two tabs
                page.wait_for_selector('.result .ptab, .result #vtab-pass')
                if page.locator('.result #vtab-pass').count():
                    page.click('.result #vtab-pass')
                page.wait_for_selector('.result .ptab')
                page.wait_for_load_state('networkidle')
                tabs = page.eval_on_selector_all('.result .ptab',
                                                 'els => els.map(e => e.dataset.pass)')
                self.assertGreaterEqual(len(tabs), 2)
                first = self._selected(page)['pass']
                k = tabs.index(first)
                page.focus('.ptab[aria-selected="true"]')
                page.keyboard.press('ArrowRight')
                now = self._selected(page)
                self.assertEqual(now, {'pass': tabs[(k + 1) % len(tabs)], 'focused': True})
                page.keyboard.press('End')
                self.assertEqual(self._selected(page), {'pass': tabs[-1], 'focused': True})
                page.keyboard.press('Home')
                self.assertEqual(self._selected(page), {'pass': tabs[0], 'focused': True})
                page.keyboard.press('ArrowLeft')
                self.assertEqual(self._selected(page), {'pass': tabs[-1], 'focused': True})
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'b3-result-{vp}', full_page=False)

    def test_flat_rolls_line_once_with_its_tooltip(self):
        """SPEC30 package 10: the set-up demo is made with flat rolls; the table's notes carry
        one line, its tooltip the sentence and the published crowns."""
        f = self.summary_of(self.ids['setup-check-demo'])['setup_view']['flat_rolls']
        for vp in VIEWPORTS:
            for scheme in (('light', 'dark') if vp == 'desktop' else ('light',)):
                with self.subTest(viewport=vp, scheme=scheme):
                    page = self.open_page(vp, color_scheme=scheme)
                    self.open_run(page, self.ids['setup-check-demo'])
                    page.wait_for_selector('#setup-table .flatchip')
                    page.wait_for_load_state('networkidle')
                    self.assertEqual(page.locator('#setup-table .flatchip').count(), 1)
                    self.assertEqual(page.inner_text('#setup-table .flatchip'),
                                     'Made with flat rolls (no ground camber entered)')
                    chip = page.locator('#setup-table .flatchip')
                    chip.evaluate("e => e.scrollIntoView({block: 'center'})")
                    chip.focus()
                    page.wait_for_selector('.tip.wide', state='visible')
                    tip = page.inner_text('.tip.wide')
                    self.assertEqual(tip, f['tip'])
                    self.assertIn('Published work-roll crowns', tip)
                    self.assertNotIn('[RG', tip)
                    box = page.locator('.tip.wide').bounding_box()
                    width = page.viewport_size['width']
                    self.assertGreaterEqual(box['x'], 0)
                    self.assertLessEqual(box['x'] + box['width'], width)
                    self.assertEqual(self.sideways_overflow(page), 0)
                    tag = '' if scheme == 'light' else '-dark'
                    self.screenshot(page, f's30p10-flat-rolls-tip{tag}-{vp}', full_page=False)


class ThinAndDoubledResult(BrowserCase):
    """SPEC29 package 18: a thin set-up result (the fold "At two friction values" on the model
    row) and a doubled one (the part "The doubled pass, estimated as one strip of twice the
    gauge" with its rule rows), from the two engine-made results of tests/fixtures/thin, added
    to this class's runs folder only."""
    engine_demo = 'setup-check-demo'

    @classmethod
    def prepare_runs(cls, root, ids):
        ids.update(fixtures.add_thin_runs(root))

    def test_doubled_part_with_its_rule_rows(self):
        rid = self.ids['doubled-setup']
        d = self.summary_of(rid)['setup_view']['doubled_part']
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.open_run(page, rid)
                page.wait_for_selector('#setup-doubled h2')
                self.assertEqual(page.inner_text('#setup-doubled h2'), d['title'])
                rows = page.locator('#setup-doubled .actab tbody tr')
                self.assertEqual(rows.count(), len(d['table']['rows']))
                for i, r in enumerate(d['table']['rows']):
                    self.assertTrue(rows.nth(i).locator('td').nth(1).inner_text()
                                    .startswith('estimate'), r)
                fold = page.locator('#setup-doubled details.drules')
                if not fold.evaluate('d => d.open'):
                    fold.locator('summary').click()
                page.wait_for_selector('#setup-doubled .drl li', state='visible')
                self.assertEqual(page.locator('#setup-doubled .drl li').count(), len(d['rules']))
                needs = [r for r in d['rules'] if r['needs']]
                self.assertEqual(page.locator('#setup-doubled .drl .needin').count(), len(needs))
                self.assertIn(needs[0]['needs'], page.inner_text('#setup-doubled .drl'))
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p18-doubled-part-{vp}', full_page=False)

    def test_thin_pass_friction_fold(self):
        rid = self.ids['thin-setup']
        sv = self.summary_of(rid)['setup_view']
        p = next(x for x in sv['passes'] if x['pass_id'] == 'T2')
        pair = next(r for g in p['groups'] for r in g['rows']
                    if r['class_id'] == 'model_domain')['thin']['pair']
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.open_run(page, rid)
                page.wait_for_selector('.result .ptab, .result #vtab-pass')
                if page.locator('.result #vtab-pass').count():
                    page.click('.result #vtab-pass')
                page.wait_for_selector('.result .thin .tpair summary')
                page.click('.result .thin .tpair summary')
                page.wait_for_selector('.result .thin .tpair[open] .tpairtab tbody tr',
                                       state='visible')
                self.assertEqual(page.locator('.result .tpair[open] .tpairtab tbody tr').count(),
                                 len(pair['rows']))
                body = page.inner_text('.result .tpair[open]')
                self.assertIn(pair['conclusion'], body)
                self.assertIn('context, not a floor', body)
                self.assertEqual(self.sideways_overflow(page), 0)


if __name__ == '__main__':
    unittest.main()
