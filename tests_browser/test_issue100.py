"""Issue 100 in the browser: the faults of a role review that only the page shows.

Item 1: a part of the summary that could not be drawn says so in its place. Item 2: a thickness
typed in mm into a µm field is refused beside the field. Item 3: "rolled doubled?" is named on the
set-up form while it is unanswered. Item 4: without a product the form settles on "choose the
product" and not on "Checking the inputs…". Item 5: the app's address opened again after a run is
a fresh start; answers not run yet come back after a reload. Items 7 and 12: the hole questions
ask for "doubled", and a run without a name can be told from the others. Item 14: a mark at one
work-roll turn matches the work roll partly where the model's forward slip is not reliable.
Screenshots ``i100-*`` at 1366 x 900.
"""
import json
import unittest

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from tests_browser import fixtures
from tests_browser.base import BrowserCase

VP = 'desktop'
KIND = 'input[data-chip="fault_kind"][data-v=\'"{}"\']'
CHIP = 'input[data-chip="{}"][data-v=\'{}\']'
TOP = "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -90); }"


class Issue100(BrowserCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose

    @classmethod
    def prepare_runs(cls, root, ids):
        """A copy of a finished set-up run whose summary reports a part that failed."""
        import shutil
        src = root / ids['setup-check-demo']
        dst = root / ('e' * 32)
        shutil.copytree(src, dst)
        meta = json.loads((dst / 'meta.json').read_text(encoding='utf-8'))
        (dst / 'meta.json').write_text(json.dumps(dict(meta, id='e' * 32)), encoding='utf-8')
        s = json.loads((dst / 'summary.json').read_text(encoding='utf-8'))
        s['failed_parts'] = ['This part could not be drawn: Output and energy. The reason is in '
                             'the app\'s log.']
        (dst / 'summary.json').write_text(json.dumps(s), encoding='utf-8')

    def way(self, page, way, step='see'):
        page.click(f'[data-way="{way}"]')
        page.wait_for_selector(f'.progress [data-step="{step}"][aria-current="step"]')
        page.wait_for_load_state('networkidle')

    def holes(self, page, doubled='false'):
        page.check(KIND.format('holes'))
        page.wait_for_selector('#f-q-doubled')
        for qid, v in (('particle_at_hole', 'false'), ('doubled', doubled)):
            page.check(CHIP.format(qid, v))
            page.wait_for_load_state('networkidle')

    def run_faults(self, page):
        page.click('#runbtn')
        page.wait_for_selector('.result.faultres #shortlist')
        page.wait_for_load_state('networkidle')
        return page.url.split('run=')[1].split('&')[0]

    def test_item1_a_failed_part_says_so(self):
        page = self.open_page(VP)
        self.open_run(page, 'e' * 32)
        text = page.inner_text('.result .partfail')
        self.assertIn('This part could not be drawn: Output and energy.', text)
        self.assertGreater(page.locator('.result section.card').count(), 2)

    def test_item2_unit_slip_beside_the_field(self):
        page = self.open_page(VP)
        self.goto(page)
        self.way(page, 'causes')
        page.click('.progress [data-step="rolling"]')
        page.wait_for_selector('#f-in-exit_gauge')
        self.allow_refusal(400, '/api/case/check')
        page.fill('#f-in-exit_gauge', '0.018')
        page.press('#f-in-exit_gauge', 'Tab')
        page.wait_for_function("() => /Did you mean 0.018 mm/.test("
                               "document.querySelector('#f-q-exit_gauge .err').textContent)")
        err = page.inner_text('#f-q-exit_gauge .err')
        self.assertIn('0.018 µm is thinner than any foil', err)
        self.assertEqual(self.sideways_overflow(page), 0)
        page.locator('#f-q-exit_gauge').evaluate(TOP)
        self.screenshot(page, 'i100-unit-slip-field', full_page=False)

    def test_item3_and_4_the_set_up_form(self):
        page = self.open_page(VP)
        self.goto(page)
        self.way(page, 'setup', 'rolling')
        # item 4: no product yet
        self.expect_js(page, "!/Checking the inputs/.test(document.getElementById('app')"
                             ".textContent)", 5000, 'the check line settles')
        self.assertIn('roduct', page.inner_text('#side'))
        self.screenshot(page, 'i100-setup-no-product', full_page=False)
        page.select_option('#f-in-product', value='"battery_collector_foil"')
        # item 3: the question is named, and the link opens it
        page.wait_for_selector('#side [data-goto="doubled"]')
        self.assertNotIn('No problems found', page.inner_text('#side'))
        self.assertIn('Say whether the last pass is rolled doubled',
                      page.inner_text('#side [data-goto="doubled"]'))
        self.screenshot(page, 'i100-doubled-unanswered-form', full_page=False)
        page.click('#side [data-goto="doubled"]')
        page.wait_for_selector('#f-q-doubled', state='visible')
        page.check(CHIP.format('doubled', 'false'))
        page.wait_for_selector('#side [data-goto="doubled"]', state='detached')

    def test_item5_a_fresh_start_after_a_run(self):
        page = self.open_page(VP)
        self.goto(page)
        self.way(page, 'causes')
        self.holes(page)
        # not run yet: a reload brings the answers back, as before
        self.expect_js(page, '/doubled/.test(sessionStorage.getItem('
                             '"physicroll-band-app-unsent-v1") || "")', 5000, 'the answers kept')
        page.reload()
        page.wait_for_selector('.banner:has-text("you had not run yet")')
        self.assertTrue(page.locator(CHIP.format('particle_at_hole', 'false')).is_checked())
        page.wait_for_load_state('networkidle')
        rid = self.run_faults(page)
        self.goto(page)                                   # the address again, the same tab
        page.wait_for_load_state('networkidle')
        self.assertNotIn('Restored', page.inner_text('#app'))
        self.assertEqual(page.locator('[data-way="causes"]').count(), 1)
        self.screenshot(page, 'i100-fresh-start-after-run', full_page=False)
        self.way(page, 'causes')
        self.assertEqual(page.locator('#f-q-particle_at_hole').count(), 0)
        self.assertNotIn('Restored', page.inner_text('#app'))
        # and "Change the answers" of the run brings them back
        self.open_run(page, rid)
        page.click('[data-back-input]')
        page.wait_for_selector('.banner:has-text("These are the answers of the run")')
        ban = page.inner_text('.banner >> nth=0')
        self.assertIn('the run "Causes: holes, ', ban)
        self.assertTrue(page.locator(CHIP.format('particle_at_hole', 'false')).is_checked())
        # looked at and not changed, they are still the run's: the address is a fresh start
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(1000)
        self.goto(page)
        page.wait_for_load_state('networkidle')
        self.assertNotIn('Restored', page.inner_text('#app'))

    def test_item7_and_12_holes_of_single_sheet_foil(self):
        page = self.open_page(VP)
        self.goto(page)
        self.way(page, 'causes')
        self.holes(page)
        order = page.locator('#app .q[data-q]').evaluate_all(
            "es => es.map(e => e.getAttribute('data-q'))")
        self.assertEqual(order.index('doubled'), order.index('worse_at_thinner_gauge') + 1)
        self.assertEqual(page.inner_text('#f-q-doubled label.w, #f-q-doubled .w >> nth=0'),
                         bpl.QUESTION_BY_ID['doubled'].wording)
        page.locator('#f-q-doubled').evaluate(TOP)
        self.screenshot(page, 'i100-holes-questions', full_page=False)
        self.run_faults(page)
        row = page.locator('.result li[data-fault="matt_valley"]')
        self.assertEqual(row.get_attribute('data-standing'), 'does_not_fit')
        self.assertIn('by definition', row.text_content())
        page.locator('.result #shortlist').evaluate(TOP)
        self.screenshot(page, 'i100-holes-single-sheet', full_page=False)
        row.evaluate(TOP)
        self.screenshot(page, 'i100-holes-single-sheet-row', full_page=False)
        page.click('[data-drawer="1"]')
        page.wait_for_selector('.runitem strong:has-text("Causes: holes, ")')
        self.assertEqual(page.locator('.runitem strong:has-text("default foil mill")').count(),
                         0)
        self.screenshot(page, 'i100-previous-runs-unnamed', full_page=False)


class MarkSpacing(BrowserCase):
    """Item 14: 30 um foil, work roll 270 mm, a spacing measured at 600 and 740 m/min."""
    ROW = '#detail-work_roll_borne_marks .evid > li:has-text("against the work-roll circumference")'

    @classmethod
    def prepare_runs(cls, root, ids):
        from tests.test_band_app_issue100_pitch import reviewer_case
        store = band_app.RunStore(root, fixtures.worked_examples(), engine=bd.diagnose,
                                  quiet=True)
        cls.spacings = {}
        try:
            for mm in (848, 1050, 1100):
                case = dict(reviewer_case(0.03, mm, mm), name=f'marks every {mm} mm')
                answers = bpl.answers_from_case(case)
                answers['way_in'] = 'causes'
                cls.spacings[mm] = store.submit(case, answers, store.presets['foil_mill'], 'quick')
                if fixtures._wait_done(store, cls.spacings[mm]) != 'done':
                    raise RuntimeError(f'the run of {mm} mm did not finish')
        finally:
            store.stop()

    def test_item14_a_mark_at_one_work_roll_turn(self):
        page = self.open_page(VP)
        for mm, verdict, words in (
                (848, 'Partly matches', 'Your spacings lie in between: partly matches.'),
                # at the model's slip too: that slip is not reliable (council review, finding 3)
                (1050, 'Partly matches', 'Your spacings lie in between: partly matches.'),
                (1100, 'Does not match', 'Your spacings lie outside 848 mm to 1,050 mm, by more '
                                         'than 3 %.')):
            with self.subTest(spacing=mm):
                self.open_run(page, self.spacings[mm])
                page.click('.result [data-cause="work_roll_borne_marks"]')
                page.wait_for_selector(self.ROW)
                text = page.inner_text(self.ROW)
                self.assertTrue(text.replace('✓', '').replace('✕', '').strip()
                                .startswith(verdict), text)
                self.assertIn(f'mark spacings {mm:,} mm at 600 m/min', text)
                self.assertIn('One turn of the work roll is 848 mm; with the model\'s forward slip '
                              '(24 %, not reliable at this thickness) it would be 1,050 mm.', text)
                self.assertIn(words, text)
                self.assertEqual(self.sideways_overflow(page), 0)
                said = page.locator('.result .tiebreak')
                if mm == 848:           # the backup roll has the same score with three marks
                    self.assertEqual(page.locator('.result .bar').first.get_attribute(
                        'data-cause'), 'work_roll_borne_marks')
                    self.assertEqual(said.count(), 1)
                    self.assertTrue(said.is_visible())
                    self.assertEqual(said.inner_text(), 'Listed before the mark on a backup roll, '
                                     'which has the same score: it needs one mark per turn, the '
                                     'other three.')
                    page.click('.result [data-cause="work_roll_borne_marks"]')      # folded
                    page.wait_for_selector(self.ROW, state='detached')
                    page.locator('.result .bars').first.evaluate(TOP)
                    self.screenshot(page, 'i100-pitch-848-tiebreak', full_page=False)
                    page.click('.result [data-cause="work_roll_borne_marks"]')
                    page.wait_for_selector(self.ROW)
                else:
                    self.assertEqual(said.count(), 0)
                page.locator('.result [data-cause="work_roll_borne_marks"]').evaluate(TOP)
                self.screenshot(page, f'i100-pitch-{mm}', full_page=False)
                self.check_strip_map(page, mm)

    def check_strip_map(self, page, mm):
        """The range is drawn as bands with its caption, also for a spacing at the model's slip
        (council review, finding 3); a spacing outside it as lines."""
        card = page.locator('#where')
        bands, caption = card.locator('svg rect.sliprange'), card.locator('.slipcap')
        if mm == 1100:
            self.assertEqual((bands.count(), caption.count()), (0, 0))
            return
        self.assertEqual(bands.count(), 5)
        card.evaluate(TOP)
        self.assertTrue(caption.is_visible())
        self.assertEqual(caption.inner_text(), "Shaded bands: between no slip (848 mm) and the "
                         "model's slip (1,050 mm, not reliable at this thickness).")
        text = card.inner_text()
        self.assertIn('Mark on a work roll: spacing 848 mm to 1,050 mm (model)', text)
        self.assertNotIn('Mark on a work roll: spacing 1,050 mm', text)
        self.assertIn('mark 2 from 1,696 mm to 2,099 mm',
                      card.locator('.fig svg').get_attribute('aria-label'))
        boxes = [bands.nth(i).bounding_box() for i in range(5)]
        for a, b in zip(boxes, boxes[1:]):
            self.assertLess(a['x'] + a['width'], b['x'])        # apart
        for a, b in zip(boxes[:4], boxes[1:4]):                 # wider; the fifth ends with
            self.assertGreater(b['width'], a['width'])          # the strip
        # the mark measured stands at the no-slip end of the first band, or at the model's slip
        line = card.locator('svg line[stroke="var(--ink)"]').nth(1).bounding_box()
        end = boxes[0]['x'] + (0 if mm == 848 else boxes[0]['width'])
        self.assertLess(abs(line['x'] + line['width'] / 2 - end), 3)
        if mm == 848:
            self.screenshot(page, 'i100-pitch-map-after', full_page=False)


if __name__ == '__main__':
    unittest.main()
