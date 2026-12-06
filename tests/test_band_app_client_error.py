"""Page robustness of the band app (SPEC28 package 5): the page's error report
(``POST /api/client-error``) behind the same host, origin, token and JSON-only guards as every
writing route, at most 4 KiB, only the known keys (never an answer), written to the log in
desktop mode and to the console otherwise, and capped so a page in an error loop cannot flood
the log; plus the page code of 5.1 to 5.5 in the built script and style.

No engine runs here. Software verification of the local interface only.
"""
import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import threading
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from tests.test_band_app import Client

PATH = '/api/client-error'
GOOD = {'kind': 'part', 'message': "Cannot read properties of undefined (reading 'length')",
        'part': 'A friction or oil-film stripe', 'view': 'run', 'stack': 'TypeError: x\n at y',
        'source': 'app.js', 'line': 12, 'column': 3}
DESKTOP = {'version': '0', 'build': None, 'data_folder_name': 'runs', 'window': 'browser'}


class _Server(unittest.TestCase):
    quiet = True
    desktop = None

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-app-client-error-'))
        self.server = band_app.make_server(self.tmp, 0, quiet=self.quiet, desktop=self.desktop)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = Client(self.server)

    def tearDown(self):
        self.server.shutdown()
        self.thread.join(timeout=30)
        self.server.server_close()
        self.server.store.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)


class Guards(_Server):

    def test_a_good_report_is_logged(self):
        self.assertEqual(self.client.json('POST', PATH, GOOD), (200, {'logged': True}))

    def test_token_host_origin(self):
        st, out = self.client.json('POST', PATH, GOOD, token=False)
        self.assertEqual((st, out['error']['code']), (403, 'token'))
        st, out = self.client.json('POST', PATH, GOOD, token='stale')
        self.assertEqual((st, out['error']['code']), (403, 'token'))
        st, _ = Client(self.server, host='evil.example:80').json('POST', PATH, GOOD)
        self.assertEqual(st, 403)
        st, _ = self.client.json('POST', PATH, GOOD, headers={'Origin': 'http://evil.example'})
        self.assertEqual(st, 403)
        st, _ = self.client.json('GET', PATH)            # a writing route: no GET
        self.assertEqual(st, 404)

    def test_json_only(self):
        st, out = self.client.json('POST', PATH, raw=json.dumps(GOOD).encode(),
                                   ctype='text/plain')
        self.assertEqual(st, 415)
        st, _ = self.client.json('POST', PATH, raw=b'not json')
        self.assertEqual(st, 400)
        st, _ = self.client.json('POST', PATH, raw=b'[1, 2]')
        self.assertEqual(st, 400)

    def test_at_most_4_kib(self):
        body = dict(GOOD, stack='x' * 1400)
        raw = json.dumps(body).encode()
        self.assertLessEqual(len(raw), band_app.CLIENT_ERROR_MAX_BYTES)
        self.assertEqual(self.client.json('POST', PATH, raw=raw)[0], 200)
        big = json.dumps(dict(GOOD, stack='x' * 5000)).encode()
        st, out = self.client.json('POST', PATH, raw=big)
        self.assertEqual((st, out['error']['text']), (413, band_app.CLIENT_ERROR_TOO_LARGE_TEXT))

    def test_only_known_keys_never_an_answer(self):
        for bad in (dict(GOOD, answers={'exit_gauge': 12}), dict(GOOD, values=[1]),
                    dict(GOOD, kind='other'), {'kind': 'error'}, dict(GOOD, message=''),
                    dict(GOOD, message=3), dict(GOOD, line='12'), dict(GOOD, line=True),
                    dict(GOOD, column=-1)):
            with self.subTest(body=bad):
                st, out = self.client.json('POST', PATH, bad)
                self.assertEqual((st, out['error']['text']),
                                 (400, band_app.CLIENT_ERROR_FORM_TEXT))

    def test_long_texts_are_cut(self):
        out = band_app.check_client_error(dict(GOOD, message='m' * 900, part='p\x07' * 200))
        self.assertEqual(len(out['message']), 300)
        self.assertEqual(len(out['part']), 120)
        self.assertNotIn('\x07', out['part'])


class Cap(unittest.TestCase):

    def test_per_minute_and_total(self):
        now = [0.0]
        lim = band_app.ClientErrorLimit(per_minute=3, total=5, clock=lambda: now[0])
        got = [lim.allow() for _ in range(5)]
        self.assertEqual([g[0] for g in got], [True, True, True, False, False])
        self.assertIsNotNone(got[3][1])                  # said once when it stops writing
        self.assertIsNone(got[4][1])
        now[0] = 61.0
        got = [lim.allow() for _ in range(4)]
        self.assertEqual([g[0] for g in got], [True, True, False, False])   # 5 in all
        now[0] = 500.0
        self.assertFalse(lim.allow()[0])

    def test_server_caps_a_loop(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-app-client-error-'))
        srv = band_app.make_server(tmp, 0, quiet=True)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            c = Client(srv)
            logged = [c.json('POST', PATH, GOOD)[1]['logged']
                      for _ in range(band_app.CLIENT_ERRORS_PER_MINUTE + 5)]
            self.assertEqual(logged.count(True), band_app.CLIENT_ERRORS_PER_MINUTE)
            self.assertEqual(logged[-5:], [False] * 5)
        finally:
            srv.shutdown()
            t.join(timeout=30)
            srv.server_close()
            srv.store.stop()
            shutil.rmtree(tmp, ignore_errors=True)


class Console(_Server):
    quiet = False

    def test_written_to_the_console(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.client.json('POST', PATH, GOOD), (200, {'logged': True}))
        text = err.getvalue()
        self.assertIn('band app page: part: Cannot read properties of undefined', text)
        self.assertIn('part A friction or oil-film stripe', text)


class DesktopLog(_Server):
    desktop = DESKTOP

    def test_written_to_the_log(self):
        with self.assertLogs('physicroll.band_app', level='WARNING') as cm:
            self.assertEqual(self.client.json('POST', PATH, GOOD), (200, {'logged': True}))
        self.assertTrue(any('band app page: part:' in line for line in cm.output), cm.output)


class PageCode(unittest.TestCase):
    """5.1 to 5.5 in the built page (the behaviour itself: tests_browser, K7 to K10)."""

    def test_error_handler_and_parts(self):
        js = assets.APP_JS
        self.assertIn("window.addEventListener('unhandledrejection'", js)
        self.assertIn('Part of this page failed to draw.</strong> Your answers and runs are '
                      'safe. Reload the page.', js)
        self.assertIn("fetch('/api/client-error'", js)
        self.assertIn('This part could not be drawn: <strong>', js)
        res = js[js.index('function renderResult('):js.index('function animateBars(')]
        self.assertIn('function part(title, fn)', res)
        setup = js[js.index('function renderSetupResult('):]
        self.assertIn('function part(title, fn)', setup)
        # every request chain ends in the shared catch: no api(...) chain is left bare
        self.assertGreaterEqual(js.count('.catch(pageFailed)'), 30)

    def test_dialog_skip_link_targets(self):
        js, css = assets.APP_JS, assets.APP_CSS
        drawer = js[js.index('function renderDrawer('):js.index('function whenWords(')]
        self.assertIn("document.createElement('dialog')", drawer)
        self.assertIn('d.showModal()', drawer)
        self.assertIn('<a class="skip" href="#app">Skip to the content</a>', assets.PAGE_TEMPLATE)
        self.assertIn('<main id="app" tabindex="-1">', assets.PAGE_TEMPLATE)
        self.assertLess(assets.PAGE_TEMPLATE.index('class="skip"'),
                        assets.PAGE_TEMPLATE.index('<main'))
        self.assertIn('@media (max-width:600px),(pointer:coarse){', css)
        self.assertIn('.btn.primary{min-height:44px}', css)


if __name__ == '__main__':
    unittest.main()
