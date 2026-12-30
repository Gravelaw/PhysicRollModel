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
        one line, its tooltip a short explanation with the published crown range."""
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
                                     'Made with flat rolls (no ground crown entered)')
                    chip = page.locator('#setup-table .flatchip')
                    chip.evaluate("e => e.scrollIntoView({block: 'center'})")
                    chip.focus()
                    page.wait_for_selector('.tip', state='visible')
                    tip = page.inner_text('.tip')
                    self.assertEqual(tip, f['tip'])
                    self.assertIn('Published crowns for foil work rolls: 40 to 90 µm', tip)
                    box = page.locator('.tip').bounding_box()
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
                    fold.locator('> summary').click()
                page.wait_for_selector('#setup-doubled .drl li', state='visible')
                self.assertEqual(page.locator('#setup-doubled .drl li').count(), len(d['rules']))
                # the checks of the double pass computed on its own (SPEC29 A13)
                self.assertTrue(d['checks']['rows'])
                text = page.text_content('#setup-doubled')
                self.assertIn(d['checks']['title'], text)
                for r in d['checks']['rows']:
                    self.assertIn(r['short']['name'], text)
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
                page.click('.result .srow:has(.tpair) > .rdet > summary')      # issue 88: in the row's fold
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


class BetweenThePasses(BrowserCase):
    """SPEC30 package 11: on the along-coil worked example (a set-up worked example with the
    coil run and the coil cooling inputs) two waits are entered under "Between the passes", a
    stop and the coil weight under "How a coil is run" (the packing share is shown under the
    weight) and one roll the strip turns under "The reel drives"; the gate engine answers with
    the engine-made result of tests/fixtures/between_passes (the same inputs). The result shows
    the part "Between the passes" (sentence, chart, the table under its fold), the fire row read
    after the waits with its tooltip, and the along-coil lines of the stop, the packing and the
    rolls the strip turns."""
    engine_demo = 'waits-and-stop'
    F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'

    @classmethod
    def prepare_runs(cls, root, ids):
        ids.update(fixtures.add_between_runs(root))

    def _mill_step(self, page):
        self.goto(page)
        page.click('[data-example="example_along_coil"]')
        page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
        page.click('.nextbtn')
        page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
        page.wait_for_load_state('networkidle')

    def _fold(self, page, fid):
        page.click(f'#fold-{fid} > summary')
        page.wait_for_selector(f'#fold-{fid}[open]')

    def _checked(self, page):
        page.wait_for_load_state('networkidle')
        self.expect_js(page, "() => document.body.innerText.indexOf('Checking the inputs') < 0",
                       20_000, 'the input check answered')

    def _waits(self, page):
        self._fold(page, 'between_passes')
        page.wait_for_selector('#fold-between_passes .waitsedit')
        names = page.eval_on_selector_all('#fold-between_passes .waitsedit .wpass',
                                          'els => els.map(e => e.textContent)')
        self.assertEqual(names, ['S2', 'S3', 'F1', 'F2'])
        for i in (2, 3):
            page.fill(f'#f-wait-{i}', '4')
            page.locator(f'#f-wait-{i}').blur()
        self._checked(page)
        self.expect_js(page, "() => (document.querySelector('[data-view=\"fold_between_passes\"]')"
                       " || {}).textContent.indexOf('2 waits entered') >= 0", 20_000,
                       'the fold line counts the waits')

    def test_inputs_waits_stop_weight_and_idle_roll(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                # "After a stop" chosen and its two answers not yet given: the check refuses
                # and the page says so under the minutes (an expected answer)
                self.allow_refusal(400, r'^/api/case/check$')
                page = self.open_page(vp)
                self._mill_step(page)
                # (a) the fold "Between the passes" with two waits entered
                self._waits(page)
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator('#fold-between_passes').evaluate(
                    "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                self.screenshot(page, f's30p11-a-between-fold-{vp}', full_page=False)
                # (b) a stop and the coil weight, its packing share under the field
                self._fold(page, 'coil_run')
                page.click('#f-q-ac_roll_start label:has-text("After a stop")')
                page.wait_for_selector('#f-in-ac_standstill')
                self.expect_js(page, "() => { const e = document.querySelector("
                               "'#f-q-ac_standstill .err'); return !!e && e.textContent.indexOf("
                               "'To start after a stop, also answer') >= 0; }", 20_000,
                               'the plain message under the minutes of the stop')
                page.fill('#f-in-ac_standstill', '60')
                page.locator('#f-in-ac_standstill').blur()
                page.click('#f-q-ac_standstill_coolant label:has-text("No, they were off")')
                page.fill('#f-in-ac_coil_mass', '2270')
                page.locator('#f-in-ac_coil_mass').blur()
                self._checked(page)
                page.wait_for_selector('#f-q-ac_coil_mass .packshare')
                self.assertEqual(page.inner_text('#f-q-ac_coil_mass .packshare'),
                                 '98 % of a solid coil.')
                self.assertEqual(page.locator('#app .q.bad').count(), 0)
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator('#f-q-ac_coil_mass').evaluate(
                    "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                self.screenshot(page, f's30p11-b-coil-run-stop-weight-{vp}', full_page=False)
                # (c) one roll the strip turns in the list editor
                self._fold(page, 'reel_drives')
                page.click('[data-list-add="idle_rolls"]')
                row = '[data-list="idle_rolls"][data-row="0"]'
                page.wait_for_selector(f'{row}[data-field="name"]')
                page.fill(f'{row}[data-field="name"]', 'deflector roll')
                page.select_option(f'{row}[data-field="side"]', 'exit')
                page.fill(f'{row}[data-field="diameter_m"]', '250')
                page.fill(f'{row}[data-field="mass_kg"]', '82')
                page.select_option(f'{row}[data-field="form"]', 'thin_shell')
                page.locator(f'{row}[data-field="form"]').blur()
                self._checked(page)
                self.assertEqual(page.locator('#app .q.bad').count(), 0)
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator('#f-q-idle_rolls').evaluate(
                    "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                self.screenshot(page, f's30p11-c-idle-roll-{vp}', full_page=False)

    def test_result_part_between_the_passes(self):
        v = self.summary_of(self.ids['waits-and-stop'])['between_passes_view']
        for vp in VIEWPORTS:
            for scheme in (('light', 'dark') if vp == 'desktop' else ('light',)):
                with self.subTest(viewport=vp, scheme=scheme):
                    page = self.open_page(vp, color_scheme=scheme)
                    self.open_run(page, self.ids['waits-and-stop'])
                    page.locator('#between-passes').evaluate(
                        "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                    page.wait_for_selector('#between-passes .ecchart svg')
                    self.assertEqual(page.inner_text('#between-passes h2'), 'Between the passes')
                    self.assertEqual(page.inner_text('#between-passes .takeaway-line'),
                                     v['sentence'])
                    fold = page.locator('#between-passes details[data-more="bp_table"]')
                    fold.locator('> summary').click()
                    page.wait_for_selector('#between-passes .bptab tbody tr', state='visible')
                    self.assertEqual(page.locator('#between-passes .bptab tbody tr').count(),
                                     len(v['table']['rows']))
                    self.assertEqual(self.sideways_overflow(page), 0)
                    page.locator('#between-passes').evaluate(
                        "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                    tag = '' if scheme == 'light' else '-dark'
                    self.screenshot(page, f's30p11-d-result-part{tag}-{vp}', full_page=False)

    def test_fire_row_tooltip_and_along_lines(self):
        rid = self.ids['waits-and-stop']
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.open_run(page, rid)
                page.wait_for_selector('.result .ptab, .result #vtab-pass')
                if page.locator('.result #vtab-pass').count():
                    page.click('.result #vtab-pass')
                page.click(f'.result .ptab[data-pass="{self.F2}"]')
                tag = page.locator('.result .srow .wwait').first
                tag.wait_for()
                tag.evaluate("e => e.scrollIntoView({block: 'center'})")
                tag.focus()
                page.wait_for_selector('.tip', state='visible')
                self.assertIn('After the waits you entered', page.inner_text('.tip'))
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f's30p11-e-fire-row-tip-{vp}', full_page=False)
                # (f) the along-coil lines: the stop, the rolls the strip turns, the packing
                body = page.inner_text('#along-coil')
                self.assertIn('After a stop of 60 min with the sprays off', body)
                self.assertIn('coil packed at 98 % of solid (from the weighed coil)', body)
                self.assertIn('41 N less tension at the roll gap while speeding up', body)
                page.locator('#along-coil .acl').first.evaluate(
                    "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                self.screenshot(page, f's30p11-f-along-lines-{vp}', full_page=False)


class OneSidedPart(BrowserCase):
    """SPEC30 package 12: the set-up result of the set-up worked example with the header fed at
    the end of nozzle 1 (6.8 %), fed in the middle, and with the strip 10 mm off the barrel
    centre (the engine-made results of tests/fixtures/header_feed): one line under the table
    with the one-sided part of the pass, its tooltip the full sentence; for the header fed in
    the middle one line that there is none; for the strip off centre a tag on the thickness row
    with why its estimate with the rolls touching is missing."""
    F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'

    @classmethod
    def prepare_runs(cls, root, ids):
        ids.update(fixtures.add_header_feed_runs(root))

    def _pass_view(self, page):
        """The pass-by-pass part with F2 open (on a phone its tab)."""
        page.wait_for_selector('.result .ptab, .result #vtab-pass')
        if page.locator('.result #vtab-pass').count():
            page.click('.result #vtab-pass')
        page.click(f'.result .ptab[data-pass="{self.F2}"]')
        page.wait_for_load_state('networkidle')

    def test_one_sided_line_and_its_tooltip(self):
        rid = self.ids['one-sided-header']
        o = self.summary_of(rid)['setup_view']['one_sided']
        f2 = next(x for x in o['passes'] if x['pass_id'] == 'F2')
        for vp in VIEWPORTS:
            for scheme in (('light', 'dark') if vp == 'desktop' else ('light',)):
                with self.subTest(viewport=vp, scheme=scheme):
                    page = self.open_page(vp, color_scheme=scheme)
                    self.open_run(page, rid)
                    self._pass_view(page)
                    chip = page.locator('.result .passbody .oschip')
                    chip.wait_for()
                    self.assertEqual(chip.count(), 1)
                    self.assertEqual(chip.inner_text(), f2['line'])
                    self.assertEqual(f2['line'], 'One-sided part, not in these rows: tilt for a '
                                     'level strip 0.93 µm; the rolls touch with 270 kN near, '
                                     '269 kN far')
                    chip.evaluate("e => e.scrollIntoView({block: 'center'})")
                    chip.focus()
                    page.wait_for_selector('.tip', state='visible')
                    self.assertEqual(page.inner_text('.tip'), f2['tip'])
                    self.assertEqual(self.sideways_overflow(page), 0)
                    tag = '' if scheme == 'light' else '-dark'
                    self.screenshot(page, f's30p12-c-one-sided-line{tag}-{vp}', full_page=False)

    def test_symmetric_header_has_no_one_sided_part(self):
        rid = self.ids['centre-fed-header']
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.open_run(page, rid)
                self._pass_view(page)
                chip = page.locator('.result .passbody .oschip')
                chip.wait_for()
                self.assertEqual(chip.inner_text(),
                                 'No one-sided part: the header cools both sides alike')
                self.assertNotRegex(chip.inner_text(), r'\bmm\b')
                chip.evaluate("e => e.scrollIntoView({block: 'center'})")
                chip.focus()
                page.wait_for_selector('.tip', state='visible')
                self.assertNotRegex(page.inner_text('.tip'), r'\d+ ?mm\b')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f's30p12-d-symmetric-line-{vp}', full_page=False)

    def test_off_centre_thickness_row(self):
        rid = self.ids['off-centre']
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.open_run(page, rid)
                self._pass_view(page)
                tag = page.locator('.result .srow .wwait', has_text='strip off centre')
                tag.wait_for()
                tag.evaluate("e => e.scrollIntoView({block: 'center'})")
                tag.focus()
                page.wait_for_selector('.tip', state='visible')
                self.assertIn('the strip does not run on the barrel centre', page.inner_text('.tip'))
                self.assertIn('Reason: the strip runs off the barrel centre.',
                              page.locator('.result .passbody .oschip').get_attribute('data-tip'))
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f's30p12-e-off-centre-row-{vp}', full_page=False)


if __name__ == '__main__':
    unittest.main()
