"""P7: the installed program's page (SPEC28 package 7), in desktop mode and, unchanged, without it.

The fixture server is started with ``desktop`` (as ``physicroll.band_desktop`` starts it), with a
recorder in place of the file manager: "Quit the app" in the top bar (without and with a run
going; the quit stops the test's server, never the test process, and the server is started again
afterwards), the version line at the foot of every screen, the two folder buttons of "Previous
runs" and the log button of an error view, the heartbeat every 30 s (on the page's own clock,
moved on by Playwright). In developer mode none of these controls exist and no heartbeat is sent.
Screenshots ``p7-*`` at both sizes.
"""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid

from physicroll import band_app
from tests_browser.base import BrowserCase, VIEWPORTS
from tests_browser import fixtures

EXAMPLE = 'example_battery_foil'
BUILD = {'version': '0.3.0', 'commit': 'abc1234def5678', 'build_date': '2026-12-20T09:30:00+00:00',
         'python': '3.12.10', 'file_version': '0.3.0.0'}
VERSION_LINE = 'Band Screening 0.3.0 (build abc1234, 2026-12-20)'
QUIT_ASK = 'A run is going. Quitting stops it; it will be listed as interrupted.'
DESKTOP_FAILED = 'failed fixture run (installed program)'


def _load_example(test, page, example=EXAMPLE):
    test.goto(page)
    page.click(f'[data-example="{example}"]')
    page.wait_for_selector('.progress')
    page.wait_for_load_state('networkidle')


def _add_desktop_failed_run(root, ids):
    """A copy of the failed fixture run whose error is the internal error as the installed
    program words it (SPEC28 7.9)."""
    src = root / ids['failed']
    run_id = uuid.uuid4().hex
    shutil.copytree(src, root / run_id)
    meta = json.loads((root / run_id / 'meta.json').read_text(encoding='utf-8'))
    meta.update(id=run_id, name=DESKTOP_FAILED, error={
        'text': band_app.error_text(band_app.INTERNAL_ERROR_TEXT, True), 'question': None,
        'step': None})
    (root / run_id / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
    ids['desktop_failed'] = run_id


class InstalledApp(BrowserCase):
    """Desktop mode: Quit, the version line, the folder buttons, the heartbeat."""
    engine_demo = 'battery-foil-demo'

    @classmethod
    def setUpClass(cls):
        cls.logs = Path(tempfile.mkdtemp(prefix='band-browser-logs-'))
        cls.opened = []
        cls.desktop = {'version': '0.3.0', 'build': BUILD, 'data_folder_name': 'Band Screening',
                       'window': 'edge', 'logs_folder': cls.logs,
                       'open_folder': cls.opened.append}
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            shutil.rmtree(cls.logs, ignore_errors=True)

    @classmethod
    def prepare_runs(cls, root, ids):
        _add_desktop_failed_run(root, ids)

    def setUp(self):
        super().setUp()
        del self.opened[:]

    def tearDown(self):
        if self.server is None or self.server.quit_requested.is_set():
            self.restart()
        super().tearDown()

    def restart(self):
        """After a quit: the stopped server's worker ends (its held run released), and a new
        server serves the same folder on the same port."""
        old = self.server
        type(self).stop_server()
        if old is not None:
            old.store.worker.join(30)
        type(self).start_server(self.port)

    def test_p7_top_bar_and_version_line(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page)
                page.wait_for_selector('[data-way]')
                page.wait_for_load_state('networkidle')
                buttons = page.eval_on_selector_all('.topbar button',
                                                    'els => els.map(e => e.textContent.trim())')
                self.assertEqual(buttons, ['New screening', 'Previous runs', 'Quit the app'])
                self.assertEqual(page.inner_text('footer.appfoot'), VERSION_LINE)
                self.assertEqual(page.locator('.appfoot').count(), 1)
                self.assertEqual(self.sideways_overflow(page), 0)
                box = page.locator('.topbar').bounding_box()
                self.assertLess(box['height'], 140 if vp == 'phone' else 90)
                self.screenshot(page, f'p7-topbar-quit-{vp}', full_page=False)
                page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                self.screenshot(page, f'p7-version-front-{vp}', full_page=False)
                # the line is at the foot of a result as well
                self.open_run(page, self.ids['bearing-order-demo'])
                self.assertEqual(page.inner_text('footer.appfoot'), VERSION_LINE)
                page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                foot = page.locator('footer.appfoot').bounding_box()
                self.assertLessEqual(foot['y'] + foot['height'], VIEWPORTS[vp]['height'] + 1)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p7-version-result-{vp}', full_page=False)
                # and on a step, below the run bar (never under it)
                _load_example(self, page)
                page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                foot = page.locator('footer.appfoot').bounding_box()
                bar = page.locator('.runbar').bounding_box()
                self.assertGreaterEqual(foot['y'], bar['y'] + bar['height'] - 1)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p7-version-step-{vp}', full_page=False)

    def test_p7_previous_runs_with_the_folder_buttons(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                del self.opened[:]
                page = self.open_page(vp)
                self.goto(page)
                page.click('[data-drawer="1"]')
                page.wait_for_selector('#drawer [data-open-run]')
                labels = page.eval_on_selector_all(
                    '#drawer [data-open-folder]', 'els => els.map(e => e.textContent.trim())')
                self.assertEqual(labels, ['Open the runs folder', 'Open the log folder'])
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p7-drawer-folders-{vp}', full_page=False)
                with page.expect_response('**/api/open-folder') as got:
                    page.click('#drawer [data-open-folder="runs"]')
                self.assertEqual(got.value.status, 200)
                with page.expect_response('**/api/open-folder') as got:
                    page.click('#drawer [data-open-folder="logs"]')
                self.assertEqual(got.value.status, 200)
                self.assertEqual(self.opened, [self.server.store.root, self.logs])
                self.assertTrue(page.locator('#drawer').is_visible())   # the dialog stays open

    def test_p7_error_view_opens_the_log_folder(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                del self.opened[:]
                page = self.open_page(vp)
                self.open_run(page, self.ids['desktop_failed'])
                text = page.inner_text('#app .errorbox')
                self.assertIn('The details are in the app\'s log: use "Open the log folder".',
                              text)
                self.assertNotIn('window where the app was started', text)
                self.assertEqual(page.locator('#app .errorbox [data-open-folder="logs"]').count(),
                                 1)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p7-error-log-{vp}', full_page=False)
                with page.expect_response('**/api/open-folder'):
                    page.click('#app .errorbox [data-open-folder="logs"]')
                self.assertEqual(self.opened, [self.logs])
                # a failed run whose text does not name the log has no such button
                self.open_run(page, self.ids['failed'])
                self.assertEqual(page.locator('#app [data-open-folder]').count(), 0)

    def test_p7_heartbeat_every_30_s(self):
        page = self.open_page()
        page.clock.install()
        self.goto(page)
        page.wait_for_selector('[data-way]')
        page.wait_for_load_state('networkidle')
        heard = self.server.heard.last
        with page.expect_request('**/api/alive') as req:
            page.clock.run_for(30_500)
        self.assertEqual(req.value.method, 'POST')
        # the request was seen leaving the page: wait until the app has handled it (a busy
        # machine can take a moment; "network idle" was already true before the request)
        self.wait_until(lambda: self.server.heard.last > heard,
                        what='the app to hear the page')

    def test_p7_quit_without_a_run(self):
        page = self.open_page('phone')
        self.goto(page)
        page.wait_for_selector('[data-way]')
        page.wait_for_load_state('networkidle')
        with page.expect_response('**/api/quit') as got:
            page.click('[data-quit]')
        self.assertEqual(got.value.json(), {'ok': True, 'unfinished_runs': 0})
        page.wait_for_selector('#stopped-h')
        self.assertIsNone(page.query_selector('dialog.ask'))       # nothing asked first
        self.assertEqual(page.inner_text('#app'),
                         'The app has stopped.\n\nYou can close this window.')
        self.assertEqual(page.locator('.topbar button').count(), 0)
        self.wait_until(lambda: not self.thread.is_alive(), what='the server to stop')
        self.assertTrue(self.server.quit_requested.is_set())
        # the stopped page asks the stopped app nothing more (no bar, no retry)
        self.assertEqual(page.locator('#connbar').count(), 0)
        self.assertEqual(page.evaluate('document.activeElement.id'), 'stopped-h')
        for vp in VIEWPORTS:
            page.set_viewport_size(VIEWPORTS[vp])
            self.assertEqual(self.sideways_overflow(page), 0)
            self.screenshot(page, f'p7-stopped-{vp}', full_page=False)

    def test_p7_quit_with_a_run_going_asks_first(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                if self.server.quit_requested.is_set():
                    self.restart()
                self.gate.hold()
                page = self.open_page(vp)
                _load_example(self, page)
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                self.wait_until(self.gate.entered.is_set, what='the run to start')
                page.click('[data-quit]')
                page.wait_for_selector('dialog.ask[open]')
                self.assertEqual(page.inner_text('#ask-t'), QUIT_ASK)
                self.assertEqual(page.evaluate('document.activeElement.textContent'),
                                 'Keep it running')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p7-quit-ask-{vp}', full_page=False)
                page.click('[data-ask-no]')                       # kept: nothing stops
                page.wait_for_selector('dialog.ask', state='detached')
                self.assertFalse(self.server.quit_requested.is_set())
                self.assertIsNotNone(page.query_selector('#elapsed'))
                page.click('[data-quit]')
                page.wait_for_selector('dialog.ask[open]')
                with page.expect_response('**/api/quit') as got:
                    page.click('[data-ask-yes]')
                self.assertEqual(got.value.json(), {'ok': True, 'unfinished_runs': 1})
                page.wait_for_selector('#stopped-h')
                self.assertIn('The run that was going is listed as interrupted when you start '
                              'the app again.', page.inner_text('#app'))
                self.wait_until(lambda: not self.thread.is_alive(), what='the server to stop')
                self.gate.release()
                self.restart()


class DeveloperMode(BrowserCase):
    """Without ``desktop`` (``python -m physicroll.band_app``): no Quit, no folder buttons, no
    heartbeat, today's error texts; the version line names the package only."""

    def test_p7_developer_mode_unchanged(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                alive = []
                page.on('request', lambda r: alive.append(r.url) if '/api/alive' in r.url
                        else None)
                page.clock.install()
                self.goto(page)
                page.wait_for_selector('[data-way]')
                page.wait_for_load_state('networkidle')
                buttons = page.eval_on_selector_all('.topbar button',
                                                    'els => els.map(e => e.textContent.trim())')
                self.assertEqual(buttons, ['New screening', 'Previous runs'])
                version = band_app.engine_version()['package']
                self.assertEqual(page.inner_text('footer.appfoot'),
                                 'physicroll, source checkout' if version == 'source checkout'
                                 else 'physicroll ' + version)
                self.screenshot(page, f'p7-topbar-developer-{vp}', full_page=False)
                page.clock.run_for(65_000)
                page.wait_for_load_state('networkidle')
                self.assertEqual(alive, [])
                page.click('[data-drawer="1"]')
                page.wait_for_selector('#drawer [data-open-run]')
                self.assertEqual(page.locator('#drawer [data-open-folder]').count(), 0)
                page.keyboard.press('Escape')
                self.open_run(page, self.ids['failed'])
                self.assertEqual(page.locator('#app [data-open-folder]').count(), 0)
                self.assertNotIn('Open the log folder', page.inner_text('#app'))


if __name__ == '__main__':
    unittest.main()
