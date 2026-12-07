"""SPEC28 package 7b: the data sheet in the browser. Download each form; upload a filled
workbook; the review's counts; "Cancel" applies nothing; "Apply" fills the form with the origin
marks and the check runs with no refused request; the "This replaces N answers" line; both sizes.
"""
import json
from pathlib import Path
import tempfile
import unittest

from physicroll import band_plain as bpl
from physicroll import band_sheet as bs

from tests_browser import fixtures
from tests_browser.base import BrowserCase, VIEWPORTS

CAUSES = 'example_battery_foil'
SETUP = 'example_setup_check'


def setup_preset():
    return {p['id']: p for p in bpl.presets(fixtures.worked_examples())}[SETUP]


def filled_workbook(folder):
    """The set-up example's workbook with what a person typed at the mill: two values to fill
    in (one measured), one decimal comma, one value that needs a look and one that is not for
    this way in."""
    p = setup_preset()
    a = bpl.answers_from_case(p['case'])
    a['way_in'] = 'setup'
    sheet = bs.make('setup', p, a['values'].get('product'), [], a, tool_version='physicroll')
    rows = {r['id']: r for r in sheet['rows']}
    rows['exit_speed'].update(value='650', origin='measured')
    rows['entry_tension'].update(value='35 MPa', origin='measured')
    rows['friction'].update(value='0,03')
    rows['strip_width'].update(value='1,500')
    sheet['rows'].append(dict(rows['exit_speed'], id='band_width', value='12', origin=None))
    sheet['case_name'] = 'coil 4711'
    path = Path(folder) / 'filled.xlsx'
    path.write_bytes(bs.to_xlsx(sheet))
    return path


class DataSheet(BrowserCase):
    engine_demo = 'setup-check-demo'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = tempfile.TemporaryDirectory(prefix='band-browser-sheet-')
        cls.filled = filled_workbook(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls.tmp.cleanup()

    def first_step(self, page, example):
        self.goto(page)
        page.click(f'[data-example="{example}"]')
        page.wait_for_selector('.sheetline [data-sheet-get]')
        page.wait_for_load_state('networkidle')

    def test_download_each_form(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.first_step(page, CAUSES)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p7b-first-step-causes-{vp}', full_page=False)
                for form in ('xlsx', 'json', 'html'):
                    page.click('[data-sheet-get]')
                    page.wait_for_selector('dialog.sheetdlg[open]')
                    if form == 'xlsx':
                        self.screenshot(page, f'p7b-download-dialog-{vp}', full_page=False)
                    page.check(f'dialog.sheetdlg input[name="sg-form"][value="{form}"]')
                    with page.expect_download() as info:
                        page.click('[data-sg-yes]')
                    page.wait_for_selector('dialog.sheetdlg', state='detached')
                    dl = info.value
                    self.assertEqual(dl.suggested_filename, f'data-sheet-causes.{form}')
                    data = Path(dl.path()).read_bytes()
                    if form == 'xlsx':
                        rows = {r['id']: r for r in bs.read(data)['rows']}
                        self.assertEqual(rows['sheet_start']['code'], CAUSES)
                        self.assertIn('orientation', rows)
                    elif form == 'json':
                        self.assertEqual(json.loads(data)['sheet'], bs.FORMAT)
                    else:
                        self.assertIn(b'Data sheet for the band screening app', data)
                        self.assertNotIn(b'<script', data.lower())
                    # the focus is back on the link the dialog was opened from
                    self.assertTrue(page.evaluate(
                        "document.activeElement && document.activeElement.dataset.sheetGet"))

    def test_upload_review_cancel_apply(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.first_step(page, SETUP)
                self.screenshot(page, f'p7b-first-step-setup-{vp}', full_page=False)
                # an answer of the person's own, which the sheet will replace
                page.fill('#f-in-exit_speed', '700')
                page.press('#f-in-exit_speed', 'Tab')
                page.wait_for_load_state('networkidle')
                before = page.evaluate("document.getElementById('f-in-entry_tension').value")
                page.set_input_files('#sheetfile', str(self.filled))
                page.wait_for_selector('dialog.sheetdlg[open] .sd-counts')
                counts = page.inner_text('dialog.sheetdlg .sd-counts')
                self.assertIn('5 values read, 1 needs a look, 1 not used.', counts)
                self.assertEqual(page.inner_text('dialog.sheetdlg .sd-replace'),
                                 'This replaces 1 answer you gave.')
                self.assertIn('could be 1.500 or 1500', page.inner_text('dialog.sheetdlg'))
                self.screenshot(page, f'p7b-review-{vp}', full_page=False)
                # Cancel: nothing is applied
                page.click('[data-sd-no]')
                page.wait_for_selector('dialog.sheetdlg', state='detached')
                self.assertEqual(page.input_value('#f-in-exit_speed'), '700')
                self.assertEqual(page.input_value('#f-in-entry_tension'), before)
                self.assertEqual(page.query_selector('#sheetnote'), None)
                # Apply: the values with their marks, then the app's check, refused nowhere
                page.set_input_files('#sheetfile', str(self.filled))
                page.wait_for_selector('dialog.sheetdlg[open] [data-sd-yes]')
                with page.expect_response(lambda r: r.url.endswith('/api/case/check')) as chk:
                    page.click('[data-sd-yes]')
                self.assertEqual(chk.value.status, 200)
                page.wait_for_selector('#sheetnote')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.input_value('#f-in-exit_speed'), '650')
                self.assertEqual(page.input_value('#f-in-entry_tension'), '35')
                marks = page.evaluate('''() => ['exit_speed', 'entry_tension', 'friction'].map(
                    k => document.querySelector('[data-prov="' + k + '"]'))
                    .map(b => b ? b.textContent : null)''')
                self.assertEqual(marks[:2], ['measured', 'measured'])
                note = page.inner_text('#sheetnote')
                self.assertIn('Filled in 3 values from the data sheet.', note)
                self.assertIn('1 needs a look and was not applied', note)
                self.assertTrue(page.is_visible('#sheetnote [data-goto="strip_width"]'))
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p7b-after-apply-{vp}', full_page=False)
                page.click('.progress [data-step="mill"]')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.input_value('#f-in-friction'), '0.03')
                self.assertEqual(page.inner_text('[data-prov="friction"]'), 'estimated')
                self.assertEqual(page.input_value('#casename'), 'coil 4711')
                self.screenshot(page, f'p7b-after-apply-mill-{vp}', full_page=False)
                # "Go to the question" leads to the value that needs a look
                page.click('.progress [data-step="rolling"]')
                page.click('#sheetnote [data-goto="strip_width"]')
                page.wait_for_selector('#f-q-strip_width')
                page.wait_for_load_state('networkidle')

    def test_too_large_a_file_is_refused_before_sending(self):
        page = self.open_page('desktop')
        self.first_step(page, CAUSES)
        big = Path(self.tmp.name) / 'big.json'
        big.write_bytes(b' ' * (bs.MAX_FILE_BYTES + 1))
        sent = []
        page.on('request', lambda r: sent.append(r.url) if '/api/sheet/read' in r.url else None)
        said = []
        page.once('dialog', lambda d: (said.append(d.message), d.accept()))
        page.set_input_files('#sheetfile', str(big))     # returns once the message is closed
        self.assertEqual(said, [bs.TOO_LARGE_TEXT])
        page.wait_for_load_state('networkidle')
        self.assertEqual(sent, [])


if __name__ == '__main__':
    unittest.main()
