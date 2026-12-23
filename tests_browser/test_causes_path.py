"""B2 and B5: the cause-finding path through the app's real check and start routes, with the
gate engine standing in for the engine (SPEC28 package 2)."""
import atexit
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from physicroll import band_plain as bpl
from tests_browser.base import OUT, BrowserCase, VIEWPORTS

EXAMPLE = 'example_battery_foil'
STEPS = ('see', 'rolling', 'mill')


class CausesPath(BrowserCase):
    engine_demo = 'battery-foil-demo'

    def _example_at_first_step(self, page):
        self.goto(page)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')

    def test_b2_example_three_steps_run_result_detail_back(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                self._example_at_first_step(page)
                self.assertIn('Worked example: battery foil', page.inner_text('#app'))
                for i, step in enumerate(STEPS):
                    page.wait_for_selector(f'.progress [data-step="{step}"][aria-current="step"]')
                    page.wait_for_load_state('networkidle')
                    self.assertEqual(self.sideways_overflow(page), 0, step)
                    self.screenshot(page, f'b2-step{i + 1}-{step}-{vp}', full_page=False)
                    if i + 1 < len(STEPS):
                        page.click('.nextbtn')
                # Run: the waiting view, held until the gate is released
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                self.assertIn('?run=', page.url)
                self.assertEqual(page.inner_text('#run-title'), 'Running the screening')
                self.screenshot(page, f'b2-waiting-{vp}', full_page=False)
                self.gate.release()
                page.wait_for_selector('.result .headline .text')
                page.wait_for_load_state('networkidle')
                self.assertIn('fits best with', page.inner_text('.result .headline .text'))
                # select a bar: its detail opens below it
                bar = page.locator('.result [data-cause]').first
                cause = bar.get_attribute('data-cause')
                bar.click()
                page.wait_for_selector(f'#detail-{cause}')
                self.assertEqual(page.get_attribute(f'[data-cause="{cause}"]', 'aria-expanded'),
                                 'true')
                self.assertTrue(page.is_visible(f'#detail-{cause}'))
                self.screenshot(page, f'b2-detail-{vp}', full_page=False)
                # Back: the last step, with its answers
                page.go_back()
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                self.assertIn('step=mill', page.url)
                page.wait_for_load_state('networkidle')

    def test_b5_reload_during_run_then_back(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                run_url = page.url
                page.reload()
                page.wait_for_selector('#elapsed')
                self.assertEqual(page.url, run_url)
                self.assertEqual(page.inner_text('#run-title'), 'Running the screening')
                page.go_back()
                page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
                self.assertIn('way=causes', page.url)
                page.wait_for_load_state('networkidle')
                self.gate.release()
                self.wait_idle_store()

    def test_spray_header_blocks_entered(self):
        """SPEC29 package 19: a header whose nozzles are not all the same distance apart is
        entered as one row with its blocks (the owner's example: 18 at 26 mm, then 22 at
        35 mm); the drawing's spacing label reads the blocks once the check has answered, and
        the rows editor does not scroll sideways on a phone."""
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                # while the row is half typed (nozzles without spacings) the check refuses it
                # and the page says why under the question: an expected answer
                self.allow_refusal(400, r'^/api/case/check$')
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                page.click('details[data-more="addons"] > summary')
                page.click('details[data-group="sprays"] > summary')
                page.click('[data-list-add="spray_rows"]')
                cell = '[data-list="spray_rows"][data-row="0"][data-field="{}"]'
                page.wait_for_selector(cell.format('block_counts'))
                # a zone-controlled row: the example's zone step test acts on such rows only
                page.select_option(cell.format('role'), 'selective')
                page.fill(cell.format('flow_share'), '100')
                page.fill(cell.format('block_counts'), '18, 22')
                page.fill(cell.format('block_spacings_m'), '26, 35')
                page.select_option(cell.format('side'), 'entry')
                page.wait_for_function(
                    "() => { const t = document.querySelector('#strip-nozzles');"
                    " return t && t.textContent.indexOf('spacing 18 at 26 mm, 22 at 35 mm') >= 0; }")
                self.assertEqual(page.locator('#strip-nozzles .noz').count(), 40)
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator('details[data-group="sprays"] [data-q="spray_rows"]').scroll_into_view_if_needed()
                self.screenshot(page, f'p19-rows-editor-{vp}', full_page=False)

    def test_gap_mode_with_a_mill_stiffness_asks_it(self):
        """Issue 65: the choice "With a mill stiffness I enter" of "How the roll gap is held on
        this pass" shows the mill stiffness (kN/mm, empty); left empty, the check names it under
        it in plain words; filled, the check accepts it; another choice hides it again."""
        q = '#f-q-gap_mill_stiffness'
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                # the gauge control without its loop answers, then without the stiffness: the
                # check refuses and the page says why under the question (expected answers)
                self.allow_refusal(400, r'^/api/case/check$')
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                page.click('details[data-more="addons"] > summary')
                page.click('details[data-group="gauge_control"] > summary')
                page.wait_for_selector('#f-q-gap_mode')
                self.assertEqual(page.locator(q).count(), 0)      # not asked before the choice
                page.locator('#f-q-gap_mode label.chip',
                             has_text='With a mill stiffness I enter').click()
                page.wait_for_selector(q)
                self.assertIn('Mill stiffness for the gauge control', page.inner_text(q))
                self.assertIn('open the loaded roll gap by 1 mm', page.inner_text(q))
                self.assertEqual(page.inner_text(f'{q} .unit'), 'kN/mm')
                self.assertEqual(page.input_value('#f-in-gap_mill_stiffness'), '')   # no default
                for qid, v in (('gauge_distance', '2'), ('tension_loop_bandwidth', '5'),
                               ('tension_trim_limit', '10'), ('gauge_response', '50')):
                    page.fill(f'#f-in-{qid}', v)
                    page.locator(f'#f-in-{qid}').blur()
                err = ("() => { const e = document.querySelector('" + q + " .err');"
                       " return !!e && e.textContent.indexOf('also answer: Mill stiffness for"
                       " the gauge control') >= 0; }")
                self.expect_js(page, err, 20_000, 'the plain message under the stiffness')
                self.assertNotIn('effective_mill_modulus', page.inner_text('#app'))
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator(q).scroll_into_view_if_needed()
                self.screenshot(page, f'issue65-gap-stiffness-empty-{vp}', full_page=False)
                page.fill('#f-in-gap_mill_stiffness', '4500')
                page.locator('#f-in-gap_mill_stiffness').blur()
                self.expect_js(page, "() => { const e = document.querySelector('" + q + "');"
                               " return !!e && !e.classList.contains('bad'); }", 20_000,
                               'the stiffness accepted')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.locator('#app .q.bad').count(), 0)
                page.locator('#f-q-gap_mode').evaluate("e => e.scrollIntoView({block: 'start'})")
                self.screenshot(page, f'issue65-gap-stiffness-{vp}', full_page=False)
                # another choice: the stiffness is not asked
                page.locator('#f-q-gap_mode label.chip', has_text='Held gap position').click()
                page.wait_for_selector(q, state='detached')
                page.wait_for_load_state('networkidle')

    def test_gauge_control_without_a_response_time_asks_it(self):
        """Issue 73: the gauge control described, no thickness gauge and the response time of
        its signal left empty: the check names that question under it in plain words (not the
        engine's key and range); filled, the check accepts it."""
        q = '#f-q-gauge_response'
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                # the gauge control half answered: the check refuses it and the page says why
                # under the question (expected answers)
                self.allow_refusal(400, r'^/api/case/check$')
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                page.click('details[data-more="addons"] > summary')
                page.click('details[data-group="gauge_control"] > summary')
                page.wait_for_selector('#f-q-gap_mode')
                self.assertEqual(page.input_value('#f-in-gauge_response'), '')
                page.locator('#f-q-gap_mode label.chip', has_text='Held gap position').click()
                for qid, v in (('gauge_distance', '2'), ('tension_loop_bandwidth', '5'),
                               ('tension_trim_limit', '10')):
                    page.fill(f'#f-in-{qid}', v)
                    page.locator(f'#f-in-{qid}').blur()
                err = ("() => { const e = document.querySelector('" + q + " .err');"
                       " return !!e && e.textContent.indexOf('also answer: Response time of the"
                       " gauge signal used by the control') >= 0; }")
                self.expect_js(page, err, 20_000, 'the plain message under the response time')
                text = page.inner_text(f'{q} .err')
                self.assertIn('Or describe the thickness gauge under "A thickness gauge"', text)
                for raw in ('gauge_time_constant', 'measurement.', '[0, 1]', 'not accepted'):
                    self.assertNotIn(raw, text)
                self.assertNotIn('gauge_time_constant', page.inner_text('#app'))
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator(f'{q} .err').evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i73-gauge-response-empty-{vp}', full_page=False)
                page.fill('#f-in-gauge_response', '50')
                page.locator('#f-in-gauge_response').blur()
                self.expect_js(page, "() => { const e = document.querySelector('" + q + "');"
                               " return !!e && !e.classList.contains('bad'); }", 20_000,
                               'the response time accepted')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.locator('#app .q.bad').count(), 0)
                self.screenshot(page, f'i73-gauge-response-{vp}', full_page=False)

    def test_an_engine_range_is_said_in_the_fields_unit(self):
        """Issue 73: a value outside the engine's range is refused under its question with the
        range in the question's own unit (l/min), not the engine's bracket range in m³/s."""
        q = '#f-q-oil_flow_per_nozzle'
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.allow_refusal(400, r'^/api/case/check$')     # the refused value: expected
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                page.click('details[data-more="addons"] > summary')
                page.click('details[data-group="oil_data"] > summary')
                page.wait_for_selector('#f-in-oil_flow_per_nozzle')
                page.fill('#f-in-oil_flow_per_nozzle', '-1')
                page.locator('#f-in-oil_flow_per_nozzle').blur()
                want = ('Oil flow of one spray nozzle: -1 l/min is too low. Enter more than 0 and '
                        'at most 6000 l/min.')
                self.expect_js(page, "() => { const e = document.querySelector('" + q + " .err');"
                               " return !!e && e.textContent.indexOf(" + json.dumps(want)
                               + ") >= 0; }", 20_000, 'the range in l/min under the question')
                text = page.inner_text(f'{q} .err')
                for raw in ('(0, 0.1]', 'oil_flow', 'not accepted'):
                    self.assertNotIn(raw, text)
                self.assertNotIn('oil_flow_per_nozzle', page.inner_text('#app'))
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator(f'{q} .err').evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i73-range-oil-flow-{vp}', full_page=False)
                page.fill('#f-in-oil_flow_per_nozzle', '2')
                page.locator('#f-in-oil_flow_per_nozzle').blur()
                self.expect_js(page, "() => { const e = document.querySelector('" + q + "');"
                               " return !!e && !e.classList.contains('bad'); }", 20_000,
                               'a flow in the range accepted')
                page.wait_for_load_state('networkidle')

    def test_a_nozzle_spacing_of_zero_is_refused_in_plain_words(self):
        """Issue 93: a distance between nozzles of 0 crashed the check (and a fraction of a
        millimetre hung it); now the plain range is said under the question and the page stays
        usable."""
        q = '#f-q-nozzle_pitch'
        inp = '#f-in-nozzle_pitch'
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.allow_refusal(400, r'^/api/case/check$')     # the refused value: expected
                page = self.open_page(vp)
                self._example_at_first_step(page)
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.wait_for_load_state('networkidle')
                if not page.locator(inp).is_visible():
                    page.click('details[data-more="mill:Spray header"] > summary')
                page.wait_for_selector(inp)
                page.fill(inp, '0')
                page.locator(inp).blur()
                want = 'Distance between nozzles: 0 mm is too low. Enter 5 mm or more.'
                self.expect_js(page, "() => { const e = document.querySelector('" + q + " .err');"
                               " return !!e && e.textContent.indexOf(" + json.dumps(want)
                               + ") >= 0; }", 20_000, 'the plain message under the spacing')
                text = page.inner_text(f'{q} .err')
                for raw in ('nozzle_pitch', 'not accepted', 'division', 'Traceback'):
                    self.assertNotIn(raw, text)
                self.assertNotIn('Traceback', page.inner_text('#app'))
                self.assertEqual(self.sideways_overflow(page), 0)
                page.locator(f'{q} .err').evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i93-nozzle-spacing-{vp}', full_page=False)
                # the page stays usable: a real spacing is accepted again
                page.fill(inp, '52')
                page.locator(inp).blur()
                self.expect_js(page, "() => { const e = document.querySelector('" + q + "');"
                               " return !!e && !e.classList.contains('bad'); }", 20_000,
                               'a real spacing accepted')
                page.wait_for_load_state('networkidle')


class OtherBackupRoll(BrowserCase):
    """SPEC30 package 10: the R16 case (marks once per turn of a 0.72 m backup roll, one
    backup roll of 0.75 m entered) is opened as a case file and the other backup roll entered
    under "Rolls and stand"; the gate engine answers with the R16 result made by the engine with
    that roll (tests/fixtures/roll_set); the mark rule of "Backup-roll marks" names the roll it
    used, once (no repeated roll facts under it)."""
    engine_demo = 'two-backup-rolls'
    group = 'details[data-more="mill:Rolls and stand"]'

    @classmethod
    def prepare_runs(cls, root, ids):
        # the R16 case of tests/test_real_roll_set (one backup roll of 0.75 m), as a case file
        from tests.test_real_roll_set import _raw, _r16
        case = _r16(_raw())
        case['name'] = 'R16 marks, one backup roll entered'
        folder = Path(tempfile.mkdtemp(prefix='band-browser-r16-'))
        atexit.register(shutil.rmtree, folder, True)
        cls.case_file = folder / 'r16.case.json'
        cls.case_file.write_text(json.dumps(case), encoding='utf-8')

    def _mill_step(self, page):
        # the battery-foil example's link, then the R16 case opened as a case file in "Your
        # mill" (no answer of the person is replaced)
        self.goto(page)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.click('.nextbtn')
        page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
        page.click('.nextbtn')
        page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        page.set_input_files('#casefile', str(self.case_file))
        page.wait_for_selector('#loaded-here')
        page.wait_for_load_state('networkidle')

    def _checked_inputs(self, page):
        self.expect_js(page, "() => { const t = document.body.innerText;"
                       " return t.indexOf('Checking the inputs') < 0; }", 20_000,
                       'the input check answered')

    def test_other_backup_roll_named_in_the_mark_rule(self):
        for vp in VIEWPORTS:
            for scheme in (('light', 'dark') if vp == 'desktop' else ('light',)):
                with self.subTest(viewport=vp, scheme=scheme):
                    page = self.open_page(vp, color_scheme=scheme)
                    self._mill_step(page)
                    page.click(f'{self.group} > summary')
                    q = '#f-q-bur_diameter_other'
                    page.wait_for_selector(q)
                    self.assertIn("The other backup roll's diameter, if the two differ",
                                  page.inner_text(q))
                    self.assertEqual(page.inner_text(f'{q} .unit'), 'mm')
                    page.fill('#f-in-bur_diameter_other', '720')
                    page.locator('#f-in-bur_diameter_other').blur()
                    page.wait_for_load_state('networkidle')
                    self._checked_inputs(page)
                    self.assertEqual(page.locator('#app .q.bad').count(), 0)
                    self.assertEqual(self.sideways_overflow(page), 0)
                    page.locator('#f-q-bur_diameter').evaluate(
                        "e => e.scrollIntoView({block: 'start'})")
                    tag = '' if scheme == 'light' else '-dark'
                    self.screenshot(page, f's30p10-rolls-and-stand{tag}-{vp}', full_page=False)
                    OUT.mkdir(parents=True, exist_ok=True)
                    page.locator(self.group).screenshot(
                        path=str(OUT / f's30p10-rolls-and-stand-group{tag}-{vp}.png'))
                    page.click('#runbtn')
                    page.wait_for_selector('.result .headline .text')
                    page.wait_for_load_state('networkidle')
                    bar = '.result [data-cause="backup_roll_borne_marks"]'
                    page.click(bar)
                    page.wait_for_selector('#detail-backup_roll_borne_marks')
                    detail = page.inner_text('#detail-backup_roll_borne_marks')
                    self.assertIn('(the bottom backup roll, 720 mm)', detail)
                    self.assertIn('Each backup roll was tested: the top backup roll, 750 mm, '
                                  'partly fits', detail)
                    # said once, in the evidence line (no repeated roll facts below it)
                    self.assertNotIn('The rolls in the mill today', detail)
                    rest = page.evaluate(
                        "() => { const d = document.querySelector('#detail-backup_roll_borne_marks')"
                        ".cloneNode(true); d.querySelectorAll('.evid').forEach(e => e.remove());"
                        " return d.textContent; }")
                    self.assertNotIn('720 mm', rest)
                    self.assertIn('Within 3 % for one whole number of marks per turn from 1 to '
                                  '8, the same number for every spacing', detail)
                    self.assertNotIn('[]', detail)
                    self.assertNotRegex(detail, r'\bNone\b|:top\b|:bottom\b|D_b|\bD 0\.')
                    self.assertEqual(self.sideways_overflow(page), 0)
                    page.locator('#detail-backup_roll_borne_marks li.roll').first.evaluate(
                        "e => e.scrollIntoView({block: 'center'})")
                    self.screenshot(page, f's30p10-mark-rule-roll{tag}-{vp}', full_page=False)
                    # the case the run was made from carries the roll set
                    run_id = page.url.split('run=')[1].split('&')[0]
                    case = json.loads((self.root / run_id / 'case.json').read_text(
                        encoding='utf-8'))
                    self.assertEqual(case['roll_set']['backup_roll_diameters_m'], [0.75, 0.72])
                    self.assertEqual(case['kinematics']['backup_roll_diameter_m'], 0.735)

    def test_roll_model_card_made_with_flat_rolls(self):
        """The mill-data demo's roll model is made with flat rolls: its card says so in one
        line, its tooltip a short explanation."""
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.open_run(page, self.ids['mill-data-demo'])
                page.click('#sec-roll_drawings > summary')
                page.wait_for_selector('#rollstack .flatchip')
                self.assertEqual(page.locator('#rollstack .flatchip').count(), 1)
                chip = page.locator('#rollstack .flatchip')
                chip.evaluate("e => e.scrollIntoView({block: 'center'})")
                chip.focus()
                page.wait_for_selector('.tip', state='visible')
                self.assertEqual(page.inner_text('.tip'), bpl.FLAT_ROLLS_TIP)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f's30p10-roll-model-card-{vp}', full_page=False)


class HeaderFeed(BrowserCase):
    """SPEC30 package 12: on the realistic-header worked example (chosen as the starting point in
    "Your mill"), the two questions of "The spray nozzles": where the spray header is fed (the
    pressure drop is asked only once an end is chosen) and the drop; the header drawing then
    marks the fed nozzle with an arrow and short words, its tooltip the feed in a sentence; the
    case carries the feed as the engine reads it."""
    engine_demo = 'realistic-header-demo'
    LABEL = 'fed here; far end \u22126.8 %'

    def _mill_step(self, page):
        self.goto(page)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.click('.nextbtn')
        page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
        page.click('.nextbtn')
        page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        page.select_option('#f-preset', 'example_realistic_header')
        self.expect_js(page, "() => { const s = document.querySelector('#f-preset');"
                       " return !!s && s.value === 'example_realistic_header'; }", 20_000,
                       'the realistic-header example is the starting point')
        page.wait_for_load_state('networkidle')

    def test_feed_questions_and_the_drawing_label(self):
        end, fall = '#f-q-spray_feed_end', '#f-q-spray_feed_fall'
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                # an end chosen and the drop not yet entered: the check refuses and the page
                # says so under the drop (an expected answer; it was met only on a slow run,
                # when more than the check's 450 ms passed before the drop was typed)
                self.allow_refusal(400, r'^/api/case/check$')
                page = self.open_page(vp)
                self._mill_step(page)
                page.click('details[data-more="addons"] > summary')
                page.click('details[data-group="sprays"] > summary')
                page.wait_for_selector(end)
                self.assertIn('Where is the spray header fed?', page.inner_text(end))
                self.assertEqual(page.locator(fall).count(), 0)       # asked after an end only
                page.locator(f'{end} label.chip', has_text='At the end of nozzle 1').click()
                page.wait_for_selector(fall)
                self.assertIn('How much lower is the pressure at the far end?',
                              page.inner_text(fall))
                self.assertEqual(page.inner_text(f'{fall} .unit'), '%')
                self.assertEqual(page.input_value('#f-in-spray_feed_fall'), '')   # no default
                self.expect_js(page, "() => { const e = document.querySelector('" + fall +
                               " .err'); return !!e && e.textContent.indexOf('To use the header"
                               " feed, also answer: How much lower is the pressure at the far"
                               " end') >= 0; }", 20_000, 'the plain message under the drop')
                page.fill('#f-in-spray_feed_fall', '6.8')
                page.locator('#f-in-spray_feed_fall').blur()
                self.expect_js(page, "() => { const t = document.querySelector('#strip-nozzles');"
                               " return !!t && t.textContent.indexOf('" + self.LABEL + "') >= 0; }",
                               20_000, 'the drawing labels the feed')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.locator('#app .q.bad').count(), 0)
                self.assertEqual(self.sideways_overflow(page), 0)
                # (a) the group with the two questions answered
                page.locator(end).evaluate(
                    "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }")
                self.screenshot(page, f's30p12-a-feed-questions-{vp}', full_page=False)
                # (b) the header drawing: an arrow at nozzle 1 and the short words, the feed in
                # a sentence as its tooltip
                self.assertEqual(page.locator('#strip-nozzles .feedarrow').count(), 1)
                self.assertEqual(page.text_content('#strip-nozzles .feedmark'), self.LABEL)
                page.locator('#strip-nozzles').evaluate(
                    "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -90); }")
                page.locator('#strip-nozzles .feedmark').focus()
                page.wait_for_selector('.tip', state='visible')
                self.assertEqual(page.inner_text('.tip'),
                                 'Fed at the end of nozzle 1, 6.8 % lower pressure at the far end.')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f's30p12-b-drawing-label-{vp}', full_page=False)
                # the run's case carries the feed as the engine reads it
                page.click('#runbtn')
                page.wait_for_selector('.result')
                page.wait_for_load_state('networkidle')
                run_id = page.url.split('run=')[1].split('&')[0]
                case = json.loads((self.root / run_id / 'case.json').read_text(encoding='utf-8'))
                self.assertEqual(case['width_model']['spray_header']['feed'],
                                 {'end': 'near', 'pressure_fall_fraction': 0.068,
                                  'provenance': 'entered in the band app'})


if __name__ == '__main__':
    unittest.main()
