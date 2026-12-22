"""Shared set-up of the browser tests (SPEC28 package 2).

Each test class starts the band app (``band_app.make_server``) in a thread on its own copy of
the fixture runs folder (``fixtures.build_runs``, built once per process) and one headless
Chromium through Playwright for Python. Each test gets a fresh browser context, so nothing the
page keeps (session storage, history) leaks from one test into the next.

A test fails on any script error (an uncaught exception, a ``console.error`` or a content-policy
violation) and on any refused request (an answer of 400 or more, or a request that never got an
answer) that it did not declare with ``allow_refusal``. No refusal is allowed everywhere: the app
serves its icon (``/favicon.ico``, SPEC28 package 4), the one request the browser makes by itself.

Playwright is a test-only tool: it is not a dependency of the package. Without it every test here
is skipped. Settings (environment variables):

- ``BAND_BROWSER_EXECUTABLE``: a Chromium to use instead of Playwright's own download;
- ``BAND_BROWSER_OUT``: the folder for screenshots (default ``tests_browser/out``);
- ``BAND_BROWSER_TRACE=1``: record a Playwright trace per test and keep it, in
  ``<out>/../traces``, for a test that failed or erred;
- ``BAND_BROWSER_SHOW_DEFECTS=1``: run the known-defect tests without their expected-failure
  mark, to read why each fails today.
"""
import atexit
import functools
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import threading
import time
import unittest
from urllib.parse import urlsplit

try:
    from playwright.sync_api import sync_playwright
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
except ImportError:                     # not installed: every browser test is skipped
    sync_playwright = None
    PlaywrightTimeout = TimeoutError

from physicroll import band_app

from tests_browser import fixtures

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get('BAND_BROWSER_OUT') or HERE / 'out')
TRACES = OUT.parent / 'traces'
TRACE = os.environ.get('BAND_BROWSER_TRACE') == '1'
EXECUTABLE = os.environ.get('BAND_BROWSER_EXECUTABLE') or None
SHOW_DEFECTS = os.environ.get('BAND_BROWSER_SHOW_DEFECTS') == '1'
VIEWPORTS = {'desktop': {'width': 1366, 'height': 900}, 'phone': {'width': 390, 'height': 844}}
WAIT_MS = 20_000                       # the longest a step waits for what it names
ALWAYS_ALLOWED = ()                    # SPEC28 package 4: the app serves /favicon.ico
CHROMIUM_ARGS = ['--disable-background-networking', '--disable-component-update',
                 '--no-first-run', '--disable-sync']

_TEMPLATE = {}


def template_runs():
    """(folder, ids): the fixture runs, built once per process and copied for each class."""
    if not _TEMPLATE:
        folder = Path(tempfile.mkdtemp(prefix='band-browser-fixture-'))
        atexit.register(shutil.rmtree, folder, True)
        _TEMPLATE['folder'] = folder
        _TEMPLATE['ids'] = fixtures.build_runs(folder)
    return _TEMPLATE['folder'], dict(_TEMPLATE['ids'])


def known_defect(defect_id, wrong_today):
    """Mark a test of a known defect: it asserts the correct behaviour and is an expected
    failure until the package that fixes ``defect_id`` removes the mark. Only a failed
    assertion counts as the expected failure; any other exception (a wait for a step before the
    checked behaviour, a broken fixture) is reported as an error."""
    def mark(test):
        if not SHOW_DEFECTS:
            test = unittest.expectedFailure(test)
        test.known_defect = (defect_id, wrong_today)
        return test
    return mark


def _checked(test):
    """Wrap a test method so that, after its body, it fails on a script error or an
    unexpected refused request (inside the test, so an expected failure covers it too)."""
    @functools.wraps(test)
    def run(self, *args, **kwargs):
        try:
            out = test(self, *args, **kwargs)
            self.assert_clean()
            return out
        except AssertionError:
            raise
        except Exception:
            outcome = getattr(self, '_outcome', None)
            if getattr(run, 'known_defect', None) and outcome is not None:
                outcome.expecting_failure = False     # an error, not the pinned defect
            raise
    return run


class BrowserCase(unittest.TestCase):
    """One app server and one browser per class; a new context and page per test."""
    engine_demo = 'bearing-order-demo'    # the committed result the gate engine answers with
    desktop = None                        # SPEC28 package 7: a dict starts the app in desktop mode

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        for name, value in list(vars(cls).items()):
            if name.startswith('test') and callable(value):
                setattr(cls, name, _checked(value))

    # ------------------------------------------------------------------ class set-up
    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise unittest.SkipTest('Playwright for Python is not installed (a test-only tool; '
                                    'see .github/workflows/browser-checks.yml)')
        template, cls.ids = template_runs()
        cls.root = Path(tempfile.mkdtemp(prefix='band-browser-runs-'))
        shutil.copytree(template, cls.root, dirs_exist_ok=True)
        cls.prepare_runs(cls.root, cls.ids)
        cls.gate = fixtures.GateEngine(cls.engine_demo)
        cls.gate.release()                # runs pass straight through unless a test holds them
        cls.server = None
        cls._pw = sync_playwright().start()
        try:
            cls.browser = cls._pw.chromium.launch(executable_path=EXECUTABLE,
                                                  args=CHROMIUM_ARGS)
            cls.start_server()
        except Exception:
            cls._pw.stop()
            raise

    @classmethod
    def prepare_runs(cls, root, ids):
        """Hook: add runs to this class's folder before its server starts."""

    @classmethod
    def start_server(cls, port=0):
        cls.server = band_app.make_server(cls.root, port,
                                          worked_examples=fixtures.worked_examples(),
                                          engine=cls.gate, quiet=True, desktop=cls.desktop)
        cls.server.hold = {}             # path pattern -> threading.Event (see hold_route)
        base = cls.server.RequestHandlerClass

        class Held(base):
            def _held(self):
                for pattern, event in list(self.server.hold.items()):
                    if re.search(pattern, self.path):
                        event.wait(60)

            def do_GET(self):
                self._held()
                super().do_GET()

            def do_POST(self):
                self._held()
                super().do_POST()

        cls.server.RequestHandlerClass = Held
        cls.thread = threading.Thread(target=cls.server.serve_forever, name='band-app-test',
                                      daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_port
        cls.url = f'http://127.0.0.1:{cls.port}/'

    @classmethod
    def stop_server(cls):
        srv, cls.server = cls.server, None
        if srv is None:
            return
        for event in srv.hold.values():
            event.set()
        srv.shutdown()
        cls.thread.join(timeout=30)
        srv.server_close()
        cls.gate.release()
        srv.store.stop()

    @classmethod
    def tearDownClass(cls):
        try:
            cls.stop_server()
        finally:
            try:
                cls.browser.close()
            finally:
                cls._pw.stop()
                shutil.rmtree(cls.root, ignore_errors=True)

    # ------------------------------------------------------------------ per test
    def setUp(self):
        self.contexts = []
        self.problems = []
        self.allowed = list(ALWAYS_ALLOWED)
        self.allow_script_errors = False
        self.allow_failed_requests = False
        self.gate.release()

    def tearDown(self):
        self.gate.release()
        if self.server is not None:
            for event in self.server.hold.values():
                event.set()
            self.server.hold.clear()
        keep = TRACE and not self._passed()
        for i, ctx in enumerate(self.contexts):
            try:
                if TRACE:
                    path = None
                    if keep:
                        TRACES.mkdir(parents=True, exist_ok=True)
                        path = str(TRACES / f'{self.id()}-{i}.zip')
                    ctx.tracing.stop(path=path)
            finally:
                ctx.close()
        self.wait_idle_store()

    def _passed(self):
        outcome = getattr(self, '_outcome', None)
        result = getattr(outcome, 'result', None)
        if outcome is None or result is None:
            return False
        bad = [t for t, _ in list(result.errors) + list(result.failures) if t is self]
        return outcome.success and not bad

    def wait_idle_store(self, timeout=60):
        """Wait until no run of the store is waiting or running (a run a test started with
        the gate held finishes once the gate is released)."""
        if self.server is None:
            return
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            if not any(m['status'] in ('queued', 'running') for m in self.server.store.list()):
                return
            time.sleep(0.05)

    def open_page(self, viewport='desktop', color_scheme='light', init_script=None):
        """A page in a new context at one of ``VIEWPORTS`` (or a size given as a dict of
        ``width`` and ``height``), listening for problems."""
        size = VIEWPORTS[viewport] if isinstance(viewport, str) else dict(viewport)
        opts = {'viewport': size, 'color_scheme': color_scheme,
                'device_scale_factor': 1}
        if viewport == 'phone':
            opts.update(is_mobile=True, has_touch=True)
        ctx = self.browser.new_context(**opts)
        ctx.set_default_timeout(WAIT_MS)
        self.contexts.append(ctx)
        if TRACE:
            ctx.tracing.start(screenshots=True, snapshots=True, title=self.id())
        if init_script:
            ctx.add_init_script(init_script)
        page = ctx.new_page()
        page.on('pageerror', lambda exc: self._problem('script', f'uncaught: {exc}'))
        page.on('console', self._console)
        page.on('response', self._response)
        page.on('requestfailed', lambda req: self._problem(
            'failed', f'{req.method} {req.url}: {req.failure}'))
        return page

    def _console(self, msg):
        if msg.type != 'error':
            return
        m = re.match(r'Failed to load resource: .*status of (\d+)', msg.text)
        if m:            # also the requests Playwright reports no response for (the icon)
            self._refused(int(m.group(1)), (msg.location or {}).get('url') or '?', 'GET?')
            return
        if msg.text.startswith('Failed to load resource'):
            return                       # no answer at all: reported by requestfailed
        self._problem('script', f'console.error: {msg.text}')

    def _response(self, resp):
        if resp.status >= 400:
            self._refused(resp.status, resp.url, resp.request.method)

    def _refused(self, status, url, method):
        path = urlsplit(url).path
        for allowed_status, pattern in self.allowed:
            if allowed_status == status and pattern.search(path):
                return
        text = f'refused: {status} {url}'
        if not any(p.startswith(text) for p in self.problems):   # seen twice: response, console
            self.problems.append(f'{text} ({method})')

    def _problem(self, kind, text):
        if kind == 'script' and self.allow_script_errors:
            return
        if kind == 'failed' and self.allow_failed_requests:
            return
        self.problems.append(f'{kind}: {text}')

    def allow_refusal(self, status, pattern):
        """Declare a refused request this test expects (``pattern`` searched in the path)."""
        self.allowed.append((status, re.compile(pattern)))

    def assert_clean(self):
        self.assertEqual(self.problems, [], 'script errors or refused requests on the page')

    # ------------------------------------------------------------------ helpers
    def goto(self, page, query=''):
        page.goto(self.url + query)
        page.wait_for_selector('.topbar')            # /api/meta read and the page drawn

    def open_run(self, page, run_id):
        """A stored run by its address; waits until its view is drawn and settled."""
        self.goto(page, '?run=' + run_id)
        page.wait_for_selector('.result, #app .errorbox, #app .banner h2, #elapsed')
        page.wait_for_load_state('networkidle')

    def screenshot(self, page, name, full_page=True):
        OUT.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(OUT / f'{name}.png'), full_page=full_page)

    @staticmethod
    def sideways_overflow(page):
        """Pixels the page is wider than its window (0 = no sideways scrolling)."""
        return page.evaluate('document.documentElement.scrollWidth - window.innerWidth')

    @staticmethod
    def open_every_fold(page):
        """Open every closed fold (``details``) of the page, folds that open inside others
        included, and wait until the page has drawn what they hold."""
        for _ in range(5):
            n = page.evaluate("""() => {
                const closed = Array.from(document.querySelectorAll('#app details:not([open])'));
                closed.forEach(d => { d.open = true; });
                return closed.length; }""")
            if not n:
                break
            page.wait_for_load_state('networkidle')
        page.evaluate('() => new Promise(r => requestAnimationFrame(() => r()))')

    @staticmethod
    def headings(page):
        return page.evaluate("Array.from(document.querySelectorAll('#app h2'))"
                             ".map(h => h.textContent.trim())")

    def summary_of(self, run_id):
        return json.loads((self.root / run_id / 'summary.json').read_text(encoding='utf-8'))

    def runs_in_store(self):
        return self.server.store.list()

    def wait_until(self, condition, timeout=WAIT_MS / 1000, what='the condition'):
        """Wait (in Python) until ``condition()`` is true."""
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            if condition():
                return
            time.sleep(0.05)
        self.fail(f'timed out waiting for {what}')

    def expect_js(self, page, expression, timeout_ms, what):
        """Wait until ``expression`` is true in the page; a time-out is a failed assertion
        (the behaviour checked did not happen), not an error."""
        if not expression.lstrip().startswith(('(', 'function')):
            expression = f'() => ({expression})'    # a function: the page's policy forbids eval
        try:
            page.wait_for_function(expression, timeout=timeout_ms)
        except PlaywrightTimeout:
            self.fail(f'{what}: not seen within {timeout_ms / 1000:g} s')

    def hold_route(self, pattern):
        """Hold every request whose path matches ``pattern`` until the test ends (or 60 s)."""
        event = threading.Event()
        self.server.hold[pattern] = event
        return event
