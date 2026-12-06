"""Tests of the desktop entry of the band app (SPEC28 package 1): folders, port, log, the quit
route and ``meta.desktop`` (desktop mode only), developer mode unchanged, the frozen entry script
and what the PyInstaller spec bundles. Nothing here freezes a program; the frozen build is tested
by ``packaging/windows/smoke_installed.py`` in ``.github/workflows/windows-app.yml``.

Software verification of the app shell only; the screening it runs is not validated against
plant data.
"""
import ast
import contextlib
import faulthandler
import http.client
import importlib.util
import io
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import warnings

from physicroll import band_app
from physicroll import band_desktop as bdk
from physicroll import band_plain as bpl

ROOT = Path(__file__).resolve().parents[1]
WIN = ROOT / 'packaging' / 'windows'
EXAMPLES = band_app.load_worked_examples(ROOT / 'scenarios')
TEN = [f for _, f, _, _ in bpl.WORKED_EXAMPLES + bpl.SETUP_EXAMPLES]
DESKTOP = {'version': 'test', 'build': None, 'data_folder_name': 'Band Screening',
           'window': 'none'}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def call(server, method, path, body=None, token=True):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=30)
    try:
        headers = {}
        if token:
            headers[band_app.TOKEN_HEADER] = server.token if token is True else token
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers['Content-Type'] = 'application/json'
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        return resp.status, json.loads(resp.read().decode() or 'null')
    finally:
        conn.close()


class Args:
    def __init__(self, runs_dir=None, window='auto'):
        self.runs_dir, self.window, self.port = runs_dir, window, 0


class FolderTests(unittest.TestCase):
    def test_data_folder_from_localappdata(self):
        got = bdk.data_folder({'LOCALAPPDATA': r'C:\Users\op\AppData\Local'}, 'win32',
                              home='/h')
        self.assertEqual(got, Path(r'C:\Users\op\AppData\Local') / 'Band Screening')

    def test_data_folder_without_localappdata(self):
        self.assertEqual(bdk.data_folder({}, 'win32', home='/h'),
                         Path('/h') / 'AppData' / 'Local' / 'Band Screening')

    def test_data_folder_elsewhere(self):
        self.assertEqual(bdk.data_folder({'XDG_DATA_HOME': '/x'}, 'linux', home='/h'),
                         Path('/x') / 'band-screening')
        self.assertEqual(bdk.data_folder({}, 'darwin', home='/h'),
                         Path('/h') / '.local' / 'share' / 'band-screening')

    def test_default_runs_folder_is_created(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        data, runs, window = bdk.resolve(Args(), {'XDG_DATA_HOME': str(tmp)}, 'linux', tmp)
        self.assertEqual(runs, tmp / 'band-screening' / 'runs')
        self.assertTrue(runs.is_dir())
        self.assertEqual(window, bdk.AUTO_WINDOW)

    def test_runs_dir_wins(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        own = tmp / 'mine'
        data, runs, window = bdk.resolve(Args(own, 'none'), {'LOCALAPPDATA': str(tmp)},
                                         'win32', tmp)
        self.assertEqual(runs, own)
        self.assertTrue(own.is_dir())
        self.assertFalse((data / 'runs').exists())
        self.assertEqual(window, 'none')

    def test_window_choices_and_auto(self):
        self.assertEqual(bdk.parse_args([]).window, 'auto')
        self.assertEqual(bdk.AUTO_WINDOW, 'browser')      # SPEC28 O2 until the Edge trial
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            bdk.parse_args(['--window', 'kiosk'])

    def test_free_port(self):
        port = bdk.free_port()
        self.assertTrue(0 < port < 65536)

    def test_edge_command(self):
        cmd = bdk.edge_command(Path('msedge.exe'), 'http://127.0.0.1:5/', Path('d'))
        self.assertEqual(cmd[1], '--app=http://127.0.0.1:5/')
        self.assertEqual(cmd[2], '--user-data-dir=' + str(Path('d') / 'edge-profile'))
        self.assertIn('--no-first-run', cmd)
        if sys.platform != 'win32':
            self.assertIsNone(bdk.find_edge())


class LogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-desktop-log-'))
        root = logging.getLogger()
        self.saved = (list(root.handlers), root.level, sys.excepthook, threading.excepthook,
                      sys.stdout, sys.stderr)

    def tearDown(self):
        root = logging.getLogger()
        for h in root.handlers[:]:
            if h not in self.saved[0]:
                root.removeHandler(h)
                h.close()
        root.setLevel(self.saved[1])
        sys.excepthook, threading.excepthook = self.saved[2], self.saved[3]
        sys.stdout, sys.stderr = self.saved[4], self.saved[5]
        logging.captureWarnings(False)
        faulthandler.disable()
        while bdk._OPEN:
            bdk._OPEN.pop().close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def text(self, path):
        for h in logging.getLogger().handlers:
            h.flush()
        return path.read_text(encoding='utf-8')

    def test_thread_exception_and_warning_go_to_the_log(self):
        path = bdk.setup_logging(self.tmp)
        self.assertEqual(path, self.tmp / 'logs' / 'band-app.log')
        self.assertTrue((self.tmp / 'logs' / 'crash.log').is_file())

        def boom():
            raise RuntimeError('boom in a thread')
        t = threading.Thread(target=boom, name='test-boom')
        t.start()
        t.join()
        with warnings.catch_warnings():
            warnings.simplefilter('always')
            warnings.warn('setup_check.run_jobs: process pool failed (test)', RuntimeWarning)
        text = self.text(path)
        self.assertIn('uncaught exception in thread test-boom', text)
        self.assertIn('RuntimeError: boom in a thread', text)
        self.assertIn('process pool failed (test)', text)

    def test_no_console_streams_go_to_the_log(self):
        sys.stdout = sys.stderr = None
        path = bdk.setup_logging(self.tmp)
        print('a line for the console')
        sys.stderr.write('an error line\n')
        text = self.text(path)
        self.assertIn('a line for the console', text)
        self.assertIn('ERROR physicroll.band_desktop: an error line', text)


class ServerModeTests(unittest.TestCase):
    def serve(self, desktop):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-srv-'))
        server = band_app.make_server(tmp, 0, worked_examples=EXAMPLES, quiet=True,
                                      desktop=desktop)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def stop():
            server.shutdown()
            thread.join(timeout=30)
            server.server_close()
            server.store.stop()
            shutil.rmtree(tmp, ignore_errors=True)
        self.addCleanup(stop)
        return server, thread

    def test_developer_mode_has_no_quit_route_and_no_desktop_meta(self):
        server, _ = self.serve(None)
        st, out = call(server, 'POST', '/api/quit', {})
        self.assertEqual(st, 404)
        st, meta = call(server, 'GET', '/api/meta')
        self.assertEqual(st, 200)
        self.assertNotIn('desktop', meta)
        self.assertIsNone(server.store.logger)
        self.assertFalse(server.quit_requested.is_set())

    def test_quit_needs_the_token(self):
        server, thread = self.serve(DESKTOP)
        st, out = call(server, 'POST', '/api/quit', {}, token=False)
        self.assertEqual(st, 403)
        st, out = call(server, 'POST', '/api/quit', {}, token='wrong')
        self.assertEqual(st, 403)
        self.assertTrue(thread.is_alive())
        self.assertFalse(server.quit_requested.is_set())

    def test_quit_stops_the_server_and_the_store(self):
        server, thread = self.serve(DESKTOP)
        st, out = call(server, 'POST', '/api/quit', {})
        self.assertEqual((st, out), (200, {'ok': True, 'unfinished_runs': 0}))
        thread.join(timeout=15)
        self.assertFalse(thread.is_alive())
        self.assertTrue(server.quit_requested.is_set())
        t0 = time.time()
        while server.store.worker.is_alive() and time.time() - t0 < 10:
            time.sleep(0.05)
        self.assertFalse(server.store.worker.is_alive())

    def test_meta_desktop_only_with_desktop(self):
        server, _ = self.serve(dict(DESKTOP, secret='not sent'))
        st, meta = call(server, 'GET', '/api/meta')
        self.assertEqual(meta['desktop'], DESKTOP)
        self.assertEqual(set(band_app.DESKTOP_META_KEYS), set(DESKTOP))

    def test_internal_errors_go_to_the_log_in_desktop_mode(self):
        server, _ = self.serve(DESKTOP)
        with self.assertLogs('physicroll.band_app', 'ERROR') as cm:
            try:
                raise ValueError('a test error')
            except ValueError:
                server.store.log_exception()
        self.assertIn('ValueError: a test error', '\n'.join(cm.output))

    def test_band_app_main_still_requires_runs_dir(self):
        with contextlib.redirect_stderr(io.StringIO()) as err, \
                self.assertRaises(SystemExit) as cm:
            band_app.main([])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn('--runs-dir', err.getvalue())


class ProgramTests(unittest.TestCase):
    def test_desktop_main_starts_logs_and_quits(self):
        """``python -m physicroll.band_desktop`` (what the frozen program runs after
        freeze_support): serves the page on the given port, writes the start line, stops on
        the quit route."""
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-main-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
        env['LOCALAPPDATA' if sys.platform == 'win32' else 'XDG_DATA_HOME'] = str(tmp)
        env['PYTHONPATH'] = str(ROOT)
        port = bdk.free_port()
        proc = subprocess.Popen([sys.executable, '-m', 'physicroll.band_desktop', '--window',
                                 'none', '--port', str(port), '--runs-dir', str(tmp / 'r')],
                                env=env, cwd=str(tmp), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
        try:
            token, t0 = None, time.time()
            while token is None and time.time() - t0 < 30:
                try:
                    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                    conn.request('GET', '/')
                    page = conn.getresponse().read().decode()
                    conn.close()
                    token = re.search(r'band-app-token" content="([^"]+)"', page).group(1)
                except OSError:
                    time.sleep(0.1)
            self.assertIsNotNone(token)
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            conn.request('POST', '/api/quit', body=b'{}', headers={
                band_app.TOKEN_HEADER: token, 'Content-Type': 'application/json'})
            self.assertEqual(conn.getresponse().status, 200)
            conn.close()
            self.assertEqual(proc.wait(timeout=15), 0)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            proc.stdout.close()
        data = bdk.data_folder(env)
        text = (data / 'logs' / 'band-app.log').read_text(encoding='utf-8')
        self.assertIn(f'started: address http://127.0.0.1:{port}/', text)
        self.assertIn('quit asked from the page', text)
        self.assertIn('Band Screening stopped', text)
        self.assertNotIn('Traceback', text)
        self.assertTrue((tmp / 'r').is_dir())


class ProcessTests(unittest.TestCase):
    def test_end_workers_ends_child_processes(self):
        """A quit during a run ends the pool's workers (SPEC28 package 1, first Windows run:
        four workers outlived the program and held its files)."""
        import multiprocessing
        import multiprocessing.process
        start = multiprocessing.process.BaseProcess.start
        self.addCleanup(setattr, multiprocessing.process.BaseProcess, 'start', start)
        ctx = multiprocessing.get_context('spawn')
        kids = [ctx.Process(target=time.sleep, args=(120,)) for _ in range(2)]
        for k in kids:
            k.start()
        self.addCleanup(lambda: [k.kill() for k in kids if k.is_alive()])
        t0 = time.time()
        ended, alive = bdk.end_workers(grace=3)
        self.assertEqual(ended, 2)
        self.assertEqual(alive, [])
        self.assertFalse(any(k.is_alive() for k in kids))
        self.assertLess(time.time() - t0, 10)
        with self.assertRaises(RuntimeError):         # no new worker once the app stops
            ctx.Process(target=time.sleep, args=(1,)).start()
        self.assertEqual(bdk.end_workers(), (0, []))

    def test_app_mutex(self):
        iss = (WIN / 'band-app.iss').read_text(encoding='utf-8')
        self.assertIn('\nAppMutex=' + bdk.APP_MUTEX + '\n', iss)
        if sys.platform != 'win32':
            self.assertEqual(bdk.hold_app_mutex(), (None, False))
            return
        name = bdk.APP_MUTEX + '-test-' + str(os.getpid())
        handle, already = bdk.hold_app_mutex(name)
        self.assertTrue(handle)
        self.assertFalse(already)
        self.assertTrue(bdk.hold_app_mutex(name)[1])


class PackagingTests(unittest.TestCase):
    def test_entry_calls_freeze_support_first(self):
        tree = ast.parse((WIN / 'band_app_entry.py').read_text(encoding='utf-8'))
        mains = [n for n in tree.body if isinstance(n, ast.If)
                 and ast.unparse(n.test) == "__name__ == '__main__'"]
        self.assertEqual(len(mains), 1)
        self.assertEqual(ast.unparse(mains[0].body[0]), 'multiprocessing.freeze_support()')
        self.assertIn('band_desktop.main()', ast.unparse(mains[0]))

    def test_spec_bundles_the_ten_worked_examples(self):
        files = bdk.bundled_examples(ROOT)
        self.assertEqual([p.name for p in files], TEN)
        self.assertEqual(len(set(TEN)), 10)
        for p in files:
            self.assertTrue(p.is_file(), p)
        spec = (WIN / 'band-app.spec').read_text(encoding='utf-8')
        self.assertIn("[(str(p), 'scenarios') for p in bundled_examples(ROOT)]", spec)
        self.assertIn("console=False", spec)
        self.assertIn("upx=False", spec)
        self.assertIn("copy_metadata('physicroll')", spec)
        self.assertIn("COLLECT(", spec)

    def test_examples_found_in_source_checkout_and_bundled_layout(self):
        self.assertEqual(len(band_app.load_worked_examples()), 10)   # SCENARIOS_DIR
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-bundle-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / 'scenarios').mkdir()
        for p in bdk.bundled_examples(ROOT):
            shutil.copy2(p, tmp / 'scenarios' / p.name)
        # the frozen layout: physicroll/ and scenarios/ side by side under the bundle root
        found = band_app.load_worked_examples(tmp / 'scenarios')
        self.assertEqual(sorted(found), sorted(pid for pid, _, _, _ in
                                               bpl.WORKED_EXAMPLES + bpl.SETUP_EXAMPLES))
        self.assertEqual(band_app.SCENARIOS_DIR,
                         Path(band_app.__file__).resolve().parent.parent / 'scenarios')

    def test_smoke_test_and_installer_agree_with_the_app(self):
        smoke = load(WIN / 'smoke_installed.py', 'smoke_installed_under_test')
        self.assertEqual(list(smoke.WORKED_EXAMPLES),
                         [pid for pid, _, _, _ in bpl.WORKED_EXAMPLES + bpl.SETUP_EXAMPLES])
        self.assertEqual(smoke.APP_NAME, bdk.APP_NAME)
        self.assertEqual(smoke.POSIX_DATA_NAME, bdk.POSIX_DATA_NAME)
        self.assertEqual(smoke.EDGE_GRACE_S, bdk.EDGE_GRACE_S)
        iss = (WIN / 'band-app.iss').read_text(encoding='utf-8')
        self.assertIn('AppId={' + smoke.APP_ID + '\n', iss)
        self.assertIn('PrivilegesRequired=lowest', iss)
        self.assertIn(r'DefaultDirName={autopf}\Band Screening', iss)
        self.assertIn('AppName=' + bdk.APP_NAME, iss)
        self.assertEqual(smoke.data_folder(Path('/d')).name,
                         bdk.data_folder({}, sys.platform).name)

    def test_smoke_reads_the_edge_log_lines(self):
        """The first Windows run's lines: a path with "(x86)" and a User-Agent with brackets
        (the patterns of run 1 stopped at the first closing bracket)."""
        smoke = load(WIN / 'smoke_installed.py', 'smoke_installed_under_test')
        edge = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
        logger = logging.getLogger('physicroll.band_desktop')
        with self.assertLogs(logger, 'INFO') as cm:
            logger.info('window: Edge app window started, pid %d, path %s', 3356, edge)
        m = smoke.EDGE_STARTED.search(cm.output[0])
        self.assertEqual((int(m.group(1)), m.group(2)), (3356, edge))
        ua = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
              'Chrome/158.0.0.0 Safari/537.36 Edg/158.0.0.0')
        line = f'2026-12-06 06:35:54,876 INFO physicroll.band_app: page served ({ua})'
        self.assertEqual(smoke.PAGE_SERVED.search(line).group(1), ua)
        self.assertIn('Edg/', smoke.PAGE_SERVED.search(line).group(1))

    def test_build_info_file_version(self):
        bi = load(ROOT / 'packaging' / 'build_info.py', 'build_info_under_test')
        self.assertEqual(bi.file_version('0.3.0.dev1'), '0.3.0.0')
        self.assertEqual(bi.file_version('1.2'), '1.2.0.0')
        self.assertEqual(bi.file_version('1.2.3.4.5'), '1.2.3.4')

    def test_wheel_does_not_gain_build_tools(self):
        text = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        self.assertIn('dependencies = []', text)
        self.assertNotIn('pyinstaller', text.lower())


if __name__ == '__main__':
    unittest.main()
