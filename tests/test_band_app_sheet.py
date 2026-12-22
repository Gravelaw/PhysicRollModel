"""SPEC28 package 7b: the app's two data-sheet routes (``POST /api/sheet/make``,
``POST /api/sheet/read``), the page's two links and dialogs as built, and the desktop log, through
the app's own server (no engine run). Software verification of the interface only.
"""
import base64
import io
import json
import logging
import shutil
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from tests.test_band_app import Client

EXAMPLES = band_app.load_worked_examples()
SETUP = 'example_setup_check'


class Routes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix='band-app-sheet-'))
        cls.server = band_app.make_server(cls.root, 0, worked_examples=EXAMPLES, quiet=True)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.client = Client(cls.server)
        a = bpl.answers_from_case(cls.server.store.presets[SETUP]['case'])
        a['way_in'] = 'setup'
        cls.answers = a

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join(timeout=30)
        cls.server.server_close()
        cls.server.store.stop()
        shutil.rmtree(cls.root, ignore_errors=True)

    def make(self, form, **kw):
        body = dict({'preset': SETUP, 'answers': self.answers, 'groups': ['coil_run'],
                     'form': form}, **kw)
        return self.client.request('POST', '/api/sheet/make', body)

    def read(self, data, **kw):
        body = dict({'preset': SETUP, 'answers': self.answers,
                     'file': base64.b64encode(data).decode()}, **kw)
        return self.client.json('POST', '/api/sheet/read', body)

    def test_make_each_form(self):
        for form, ctype in (('xlsx', 'application/vnd.openxmlformats-officedocument.'
                                     'spreadsheetml.sheet'),
                            ('json', 'application/json; charset=utf-8'),
                            ('html', 'text/html; charset=utf-8')):
            with self.subTest(form=form):
                resp, data = self.make(form)
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.getheader('Content-Type'), ctype)
                self.assertEqual(resp.getheader('Content-Disposition'),
                                 f'attachment; filename="data-sheet-setup.{form}"')
                self.assertEqual(resp.getheader('Content-Security-Policy'), band_app.REPORT_CSP)
                if form == 'xlsx':
                    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
                    self.assertIn('xl/workbook.xml', names)
                    head = {r['id']: r for r in bs.read(data)['rows'] if r['id'].startswith(
                        'sheet_')}
                    self.assertEqual(head['sheet_start']['code'], SETUP)
                    self.assertEqual(head['sheet_product']['code'], 'battery_collector_foil')
                    self.assertTrue(head['sheet_tool']['value'].startswith('physicroll '))
                elif form == 'json':
                    out = json.loads(data)
                    self.assertEqual(out['sheet'], bs.FORMAT)
                    self.assertEqual(out['way_in'], 'setup')
                    self.assertIn('ac_thread_speed', [r['id'] for r in out['rows']])
                else:
                    self.assertNotIn(b'<script', data.lower())

    def test_make_refuses_bad_requests(self):
        resp, data = self.make('csv')
        self.assertEqual(resp.status, 400)
        self.assertIn('Choose the form', json.loads(data)['error']['text'])
        resp, data = self.make('xlsx', groups='all')
        self.assertEqual(resp.status, 400)
        resp, data = self.make('xlsx', preset='no_such_start')
        self.assertEqual(resp.status, 400)
        resp, data = self.make('xlsx', answers={'values': {}, 'way_in': 'other'})
        self.assertEqual(resp.status, 400)
        resp, data = self.client.request('POST', '/api/sheet/make', {'form': 'xlsx'},
                                         token='stale')
        self.assertEqual(resp.status, 403)
        resp, data = self.client.request('POST', '/api/sheet/make', None, raw=b'form=xlsx',
                                         ctype='application/x-www-form-urlencoded')
        self.assertEqual(resp.status, 415)

    def test_unknown_groups_are_left_out(self):
        resp, data = self.make('json', groups=['coil_run', '../../etc', 'no_such_group'])
        self.assertEqual(resp.status, 200)
        ids = [r['id'] for r in json.loads(data)['rows']]
        self.assertIn('ac_thread_speed', ids)

    def test_read_a_filled_workbook(self):
        resp, data = self.make('json')
        sheet = json.loads(data)
        for r in sheet['rows']:
            if r['id'] == 'exit_speed':
                r['value'], r['origin'] = '650 m/min', 'measured'
            if r['id'] == 'friction':
                r['value'] = 'about 0.03'
        sheet['case_name'] = 'coil 4711'
        st, out = self.read(json.dumps(sheet).encode())
        self.assertEqual(st, 200)
        self.assertEqual(out['counts'], {'read': 2, 'accepted': 1, 'look': 1, 'unused': 0,
                                         'empty': out['counts']['empty']})
        self.assertEqual(out['accepted'][0]['id'], 'exit_speed')
        self.assertEqual((out['accepted'][0]['value'], out['accepted'][0]['origin']),
                         (650, 'measured'))
        self.assertEqual(out['look'][0]['id'], 'friction')
        self.assertEqual(out['case_name'], 'coil 4711')
        self.assertIsNone(out['made_for'])
        # nothing was applied: the app holds no answers, and no run was made
        self.assertEqual(self.server.store.list(), [])

    def test_read_refusals(self):
        st, out = self.client.json('POST', '/api/sheet/read', {'preset': SETUP,
                                                               'answers': self.answers,
                                                               'file': 'not base64!'})
        self.assertEqual(st, 400)
        self.assertIn('could not be read', out['error']['text'])
        st, out = self.read(b'PK\x03\x04' + b'x' * 100)
        self.assertEqual(st, 400)
        self.assertIn('not a data sheet', out['error']['text'])
        st, out = self.read(b'x' * (bs.MAX_FILE_BYTES + 1))
        self.assertEqual(st, 413)
        self.assertEqual(out['error']['text'], bs.TOO_LARGE_TEXT)
        st, out = self.client.json('POST', '/api/sheet/read', {'file': 'eA=='}, token='stale')
        self.assertEqual(st, 403)
        # macros are no longer a reason to refuse (owner's word of 2026-12-22): the fixture, a
        # data sheet saved macro-enabled, is read and the review notes it (see the next test)
        macro = (Path(__file__).parent / 'fixtures' / 'sheets' / 'synthetic_macro.xlsm')
        st, out = self.read(macro.read_bytes())
        self.assertEqual(st, 200)
        self.assertEqual(out['note'], bs.MACRO_NOTE)

    def test_a_macro_enabled_data_sheet_is_read(self):
        """Owner's word of 2026-12-22: the app's own workbook saved macro-enabled (.xlsm) must
        upload. The values are read as from the plain workbook and the review says that the
        macros were not run; the plain workbook has no such note."""
        import io
        import zipfile
        resp, data = self.make('xlsx')
        self.assertEqual(resp.status, 200)
        st, plain = self.read(data)
        self.assertEqual(st, 200)
        self.assertEqual(plain['note'], '')
        src = zipfile.ZipFile(io.BytesIO(data))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for n in src.namelist():
                part = src.read(n)
                if n == '[Content_Types].xml':
                    self.assertIn(b'sheet.main+xml', part)
                    part = part.replace(b'sheet.main+xml', b'sheet.macroEnabled.main+xml')
                z.writestr(n, part)
            z.writestr('xl/vbaProject.bin', b'\xd0\xcf\x11\xe0 never read')
        st, out = self.read(buf.getvalue())
        self.assertEqual(st, 200)
        self.assertEqual(out['note'], bs.MACRO_NOTE)
        self.assertEqual(out['counts'], plain['counts'])
        self.assertEqual(out['accepted'], plain['accepted'])

    def test_largest_file_fits_the_body_limit(self):
        b64 = len(base64.b64encode(b'x' * bs.MAX_FILE_BYTES))
        answers = len(json.dumps({'answers': self.answers, 'preset': SETUP}))
        self.assertLess(b64 + answers + 100, band_app.MAX_BODY_BYTES)


class Page(unittest.TestCase):
    """The page as built: the two links on the first step of each way in, the two dialogs."""

    def test_links_on_the_first_step_only(self):
        js = assets.APP_JS
        see = js[js.index('function stepSee('):js.index('function productBlock(')]
        self.assertIn('sheetLine()', see)
        rolling = js[js.index('function stepRolling('):js.index('function stepMill(')]
        setup_part = rolling[:rolling.index('} else {')]
        self.assertIn('sheetLine()', setup_part)
        self.assertNotIn('sheetLine()', rolling[rolling.index('} else {'):])
        mill = js[js.index('function stepMill('):js.index('function presetSelect(')]
        self.assertNotIn('sheetLine()', mill)
        front = js[js.index('function renderFront('):js.index('function frontExamples(')]
        self.assertNotIn('sheet', front.lower())
        self.assertIn('Get a data sheet', js)
        self.assertIn('Fill in from a data sheet', js)

    def test_size_check_before_sending_and_review_words(self):
        js = assets.APP_JS
        self.assertIn('var SHEET_MAX_BYTES = 700 * 1024;', js)
        self.assertIn("'A data sheet is normally far smaller: check that you chose the right "
                      "file.'", js)
        self.assertEqual(bs.TOO_LARGE_TEXT, 'A data sheet is normally far smaller: check that you '
                                            'chose the right file.')
        part = js[js.index('function sheetReview('):js.index('function applySheet(')]
        for words in ('need', 'a look', 'not used', 'This replaces', 'Apply', 'Cancel'):
            self.assertIn(words, part)
        apply_part = js[js.index('function applySheet('):js.index('function sheetNoteHtml(')]
        self.assertIn('checkNow()', apply_part)


class DesktopLog(unittest.TestCase):
    """7b.4: the log says that a sheet was made or read, its form, size and counts; never a
    value."""

    def test_counts_not_values(self):
        root = Path(tempfile.mkdtemp(prefix='band-app-sheet-log-'))
        self.addCleanup(shutil.rmtree, root, True)
        server = band_app.make_server(root / 'runs', 0, worked_examples=EXAMPLES, quiet=True,
                                      desktop={'version': '0', 'build': None,
                                               'data_folder_name': 'Band Screening',
                                               'window': 'none'})
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        lines = []

        class Keep(logging.Handler):
            def emit(self, record):
                lines.append(record.getMessage())
        handler = Keep()
        logger = logging.getLogger('physicroll.band_app')
        logger.addHandler(handler)
        old = logger.level
        logger.setLevel(logging.INFO)
        try:
            client = Client(server)
            answers = {'values': {}, 'way_in': 'causes'}
            resp, data = client.request('POST', '/api/sheet/make', {
                'preset': 'foil_mill', 'answers': answers, 'groups': [], 'form': 'json'})
            sheet = json.loads(data)
            for r in sheet['rows']:
                if r['id'] == 'exit_speed':
                    r['value'] = '777.25'
            sheet['case_name'] = 'Secret coil 9876'
            st, out = client.json('POST', '/api/sheet/read', {
                'preset': 'foil_mill', 'answers': answers,
                'file': base64.b64encode(json.dumps(sheet).encode()).decode()})
            self.assertEqual(st, 200)
        finally:
            logger.removeHandler(handler)
            logger.setLevel(old)
            server.shutdown()
            thread.join(timeout=30)
            server.server_close()
            server.store.stop()
        text = '\n'.join(lines)
        self.assertRegex(text, r'data sheet made: json, \d+ bytes, \d+ rows')
        self.assertRegex(text, r'data sheet read: json, \d+ bytes; 1 accepted, 0 need a look, '
                               r'0 not used, \d+ empty')
        for value in ('777', 'Secret', '9876', 'exit_speed'):
            self.assertNotIn(value, text)


if __name__ == '__main__':
    unittest.main()
