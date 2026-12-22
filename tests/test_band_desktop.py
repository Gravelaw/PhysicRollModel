"""Tests of the desktop entry of the band app (SPEC28 packages 1 and 7): folders, port, log, the
quit route and ``meta.desktop`` (desktop mode only), developer mode unchanged, the frozen entry
script and what the PyInstaller spec bundles; package 7: the window by default, the last port,
one instance (the lock, a second start, a stale lock), the idle stop (a fake clock), the job
object's limits, the heartbeat and open-folder routes, the error texts by mode. Nothing here freezes a program; the frozen build is tested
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
DESKTOP = {'version': 'test', 'build': None, 'data_folder_name': 'PhysicRoll',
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
        self.assertEqual(got, Path(r'C:\Users\op\AppData\Local') / 'PhysicRoll')

    def test_data_folder_without_localappdata(self):
        self.assertEqual(bdk.data_folder({}, 'win32', home='/h'),
                         Path('/h') / 'AppData' / 'Local' / 'PhysicRoll')

    def test_data_folder_elsewhere(self):
        self.assertEqual(bdk.data_folder({'XDG_DATA_HOME': '/x'}, 'linux', home='/h'),
                         Path('/x') / 'physicroll')
        self.assertEqual(bdk.data_folder({}, 'darwin', home='/h'),
                         Path('/h') / '.local' / 'share' / 'physicroll')

    def test_default_runs_folder_is_created(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        data, runs, window = bdk.resolve(Args(), {'XDG_DATA_HOME': str(tmp)}, 'linux', tmp)
        self.assertEqual(runs, tmp / 'physicroll' / 'runs')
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
        self.assertEqual(bdk.AUTO_WINDOW, 'edge')         # SPEC28 A7: the trial passed
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            bdk.parse_args(['--window', 'kiosk'])

    def test_window_setting_for_auto_only(self):
        """``"window"`` of settings.json is the way back to the browser (SPEC28 7, risks)."""
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        env = {'XDG_DATA_HOME': str(tmp)}
        data = bdk.data_folder(env, 'linux', tmp)
        data.mkdir(parents=True)
        for value, want in (('browser', 'browser'), ('edge', 'edge'), ('none', 'edge'),
                            ('kiosk', 'edge'), (3, 'edge')):
            with self.subTest(setting=value):
                (data / 'settings.json').write_text(json.dumps({'window': value}))
                self.assertEqual(bdk.resolve(Args(), env, 'linux', tmp)[2], want)
        (data / 'settings.json').write_text(json.dumps({'window': 'browser'}))
        self.assertEqual(bdk.resolve(Args(window='none'), env, 'linux', tmp)[2], 'none')
        (data / 'settings.json').write_text('not json')
        self.assertEqual(bdk.resolve(Args(), env, 'linux', tmp)[2], 'edge')


class PortTests(unittest.TestCase):
    """SPEC28 7.5 (O4): the last port used, when it is free; else a free one."""

    def test_choose_port(self):
        free = {5001: True, 5002: False}
        is_free = free.__getitem__
        self.assertEqual(bdk.choose_port(8765, {'last_port': 5001}, is_free), 8765)
        self.assertEqual(bdk.choose_port(0, {'last_port': 5001}, is_free), 5001)
        self.assertEqual(bdk.choose_port(0, {'last_port': 5002}, is_free), 0)
        for bad in (None, True, '5001', 80, 70000, 5001.0):
            with self.subTest(last=bad):
                self.assertEqual(bdk.choose_port(0, {'last_port': bad}, lambda p: True), 0)
        self.assertEqual(bdk.choose_port(0, {}, is_free), 0)

    def test_port_free_sees_a_listener(self):
        import socket
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            s.listen()
            self.assertFalse(bdk.port_free(s.getsockname()[1]))
        self.assertTrue(bdk.port_free(bdk.free_port()))

    def test_settings_kept_and_written_whole(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(bdk.load_settings(tmp), {})
        self.assertTrue(bdk.save_settings(tmp, window='browser'))
        self.assertTrue(bdk.save_settings(tmp, last_port=5123))
        self.assertEqual(bdk.load_settings(tmp), {'window': 'browser', 'last_port': 5123})
        self.assertEqual(sorted(p.name for p in tmp.iterdir()), ['settings.json'])
        (tmp / 'settings.json').write_text('[1, 2]')
        self.assertEqual(bdk.load_settings(tmp), {})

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


def raw(server, method, path, data=b'', headers=None, token=True):
    """(status, reply as JSON) for a request with any body and content type."""
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=30)
    try:
        h = dict(headers or {})
        if token:
            h[band_app.TOKEN_HEADER] = server.token
        conn.request(method, path, body=data, headers=h)
        resp = conn.getresponse()
        return resp.status, json.loads(resp.read().decode() or 'null')
    finally:
        conn.close()


class FakeClock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


class LockTests(unittest.TestCase):
    """SPEC28 7.4: one instance per data folder."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-desktop-lock-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = self.tmp / bdk.LOCK_NAME

    def owner(self, port=None):
        lock = bdk.InstanceLock(self.path)
        self.assertTrue(lock.acquire())
        self.addCleanup(lock.release)
        lock.write({'pid': 4242, 'port': port, 'version': 'test'})
        return lock

    def test_lock_taken_once_and_line_readable(self):
        first = self.owner(5555)
        self.assertTrue(first.acquire())                     # the owner again: still its own
        second = bdk.InstanceLock(self.path)
        self.assertFalse(second.acquire())
        self.assertEqual(second.read(), {'pid': 4242, 'port': 5555, 'version': 'test'})
        first.release()
        self.assertTrue(second.acquire())                    # free again once released
        second.release()

    def test_stale_lock_is_taken_over_not_deleted(self):
        """A lock file left by a program that ended (crashed, killed): no OS lock on it, so the
        next start takes it and writes its own line over the old one."""
        old = json.dumps({'pid': 999999, 'port': 1, 'version': 'old'}) + '\n'
        self.path.write_text(old + ' ' * 2000)
        ino = self.path.stat().st_ino
        lock = bdk.InstanceLock(self.path)
        self.assertTrue(lock.acquire())
        self.addCleanup(lock.release)
        lock.write({'pid': os.getpid(), 'port': 6000, 'version': 'new'})
        self.assertEqual(lock.read(), {'pid': os.getpid(), 'port': 6000, 'version': 'new'})
        self.assertEqual(self.path.stat().st_ino, ino)

    def test_second_start_finds_the_running_app(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-srv-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        server = band_app.make_server(tmp, 0, worked_examples=EXAMPLES, quiet=True,
                                      desktop=DESKTOP)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), server.store.stop()))
        owner = self.owner(server.server_port)
        before = self.path.read_bytes()
        second = bdk.InstanceLock(self.path)
        self.assertEqual(bdk.probe_owner(server.server_port), 'band-app')
        state, url = bdk.find_running(second, wait_s=5)
        self.assertEqual((state, url), ('running', f'http://127.0.0.1:{server.server_port}/'))
        self.assertIsNone(second.fd)                         # never took it
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(owner.read()['pid'], 4242)

    def test_an_owner_that_does_not_answer_as_the_app_keeps_its_lock(self):
        """The port in the lock answers as another program (or nothing answers, or no port is
        written yet): the second start waits, then gives up; the lock is never taken."""
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        class Other(BaseHTTPRequestHandler):
            server_version = 'other-server'

            def do_GET(self):
                self.send_response(200)
                self.send_header('Content-Length', '2')
                self.end_headers()
                self.wfile.write(b'hi')

            def log_message(self, *a):
                pass
        other = ThreadingHTTPServer(('127.0.0.1', 0), Other)
        threading.Thread(target=other.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (other.shutdown(), other.server_close()))
        self.assertEqual(bdk.probe_owner(other.server_port), 'other')
        self.assertIsNone(bdk.probe_owner(bdk.free_port()))
        for port, answer in ((other.server_port, 'other'), (bdk.free_port(), None),
                             (None, 'no port written')):
            with self.subTest(port=port):
                owner = self.owner(port)
                before = self.path.read_bytes()
                clock, waits = FakeClock(), []

                def sleep(s):
                    waits.append(s)
                    clock.t += s
                second = bdk.InstanceLock(self.path)
                state, what = bdk.find_running(second, wait_s=2, clock=clock, sleep=sleep)
                self.assertEqual(state, 'stuck')
                self.assertEqual(what['answer'], answer)
                self.assertEqual(len(waits), 8)               # 2 s in steps of 0.25 s
                self.assertIsNone(second.fd)
                self.assertEqual(self.path.read_bytes(), before)
                owner.release()

    def test_a_lock_that_comes_free_while_waiting_is_taken(self):
        owner = self.owner(None)
        clock = FakeClock()

        def sleep(s):
            clock.t += s
            owner.release()                                   # the first start ended
        second = bdk.InstanceLock(self.path)
        self.addCleanup(second.release)
        self.assertEqual(bdk.find_running(second, wait_s=5, clock=clock, sleep=sleep),
                         ('taken', None))
        self.assertIsNotNone(second.fd)


class IdleTests(unittest.TestCase):
    """SPEC28 7.3 (O3): stop only with no page heard from and no run going."""

    def test_idle_rule(self):
        r = bdk.idle_reason
        idle, grace = bdk.IDLE_S, bdk.EDGE_GRACE_S
        self.assertEqual((idle, grace), (900, 10))
        self.assertIsNone(r(1000 + idle - 1, 1000, False))
        self.assertEqual(r(1000 + idle, 1000, False), 'no page heard from for 15 minutes')
        self.assertIsNone(r(1000 + 10 * idle, 1000, True))           # a run is going
        # Edge mode: the window closed at 2000, the last page heard at 1990
        self.assertIsNone(r(2000 + grace - 1, 1990, False, 2000))
        self.assertEqual(r(2000 + grace, 1990, False, 2000), 'the window was closed')
        self.assertIsNone(r(2000 + grace, 1990, True, 2000))         # once no run is going
        self.assertEqual(r(5000, 1990, False, 2000), 'the window was closed')
        # a page heard from after the window closed (opened again): the 15 minutes hold
        self.assertIsNone(r(2000 + grace, 2005, False, 2000))
        self.assertEqual(r(2005 + idle, 2005, False, 2000), 'no page heard from for 15 minutes')

    def test_idle_watch_with_a_fake_clock(self):
        clock = FakeClock(0.0)

        class Store:
            going = []

            def busy(self):
                return list(self.going)

        class Server:
            heard = band_app.Heard(clock)
            store = Store()
        stopped = []
        watch = bdk.IdleWatch(Server, stopped.append, clock=clock)
        clock.t = 899
        self.assertIsNone(watch.check())
        Server.heard.mark()                                          # a heartbeat at 899
        clock.t = 899 + 899
        self.assertIsNone(watch.check())
        Store.going = ['a' * 32]
        clock.t = 899 + 5000
        self.assertIsNone(watch.check())                             # no stop during a run
        Store.going = []
        self.assertEqual(watch.check(), 'no page heard from for 15 minutes')
        self.assertEqual(stopped, ['no page heard from for 15 minutes'])
        self.assertIsNone(watch.check())                             # stopped once only
        # Edge mode
        clock.t, stopped[:] = 0.0, []
        Server.heard.mark()
        watch = bdk.IdleWatch(Server, stopped.append, clock=clock)
        clock.t = 30
        watch.window_closed()
        clock.t = 39
        self.assertIsNone(watch.check())
        clock.t = 40
        self.assertEqual(watch.check(), 'the window was closed')

    def test_heartbeat_route_marks_the_page_heard(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-srv-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        server = band_app.make_server(tmp, 0, worked_examples=EXAMPLES, quiet=True,
                                      desktop=DESKTOP)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), server.store.stop()))
        clock = FakeClock(50.0)
        server.heard.clock = clock
        self.assertEqual(call(server, 'POST', '/api/alive', {}), (200, {'ok': True}))
        self.assertEqual(server.heard.last, 50.0)
        clock.t = 80.0
        st, _ = call(server, 'POST', '/api/alive', {}, token='wrong')
        self.assertEqual(st, 403)
        self.assertEqual(server.heard.last, 50.0)                    # not heard: refused
        self.assertEqual(raw(server, 'POST', '/api/alive', b'x',
                             {'Content-Type': 'text/plain'})[0], 415)
        call(server, 'GET', '/api/runs')
        self.assertEqual(server.heard.last, 80.0)                    # any call of the page


class JobTests(unittest.TestCase):
    def test_job_limits(self):
        import ctypes
        info = bdk.job_limits()
        flags = info.BasicLimitInformation.LimitFlags
        self.assertEqual(flags, 0x2000 | 0x0800)       # kill on job close; breakaway allowed
        if ctypes.sizeof(ctypes.c_void_p) == 8:
            self.assertEqual(ctypes.sizeof(info), 144)  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        if sys.platform != 'win32':
            self.assertFalse(bdk.join_kill_job())

    def test_open_folder_without_a_path_from_anyone(self):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        calls = []

        def run(cmd, **kw):
            calls.append((cmd, kw))

        def refused(cmd, **kw):
            raise PermissionError('breakaway not allowed')
        bdk.open_folder(tmp, 'win32', run, startfile=lambda p: calls.append(('startfile', p)))
        self.assertEqual(calls[-1], (['explorer.exe', str(tmp)],
                                     {'creationflags': bdk.CREATE_BREAKAWAY_FROM_JOB}))
        bdk.open_folder(tmp, 'win32', refused, startfile=lambda p: calls.append(('startfile', p)))
        self.assertEqual(calls[-1], ('startfile', str(tmp)))
        bdk.open_folder(tmp, 'linux', run)
        self.assertEqual(calls[-1][0], ['xdg-open', str(tmp)])
        bdk.open_folder(tmp, 'darwin', run)
        self.assertEqual(calls[-1][0], ['open', str(tmp)])
        with self.assertRaises(OSError):
            bdk.open_folder(tmp / 'missing', 'linux', run)


class DesktopRouteTests(unittest.TestCase):
    """SPEC28 7.8 and 7.9: open-folder and the error texts, desktop mode only."""

    def serve(self, desktop, engine=None):
        tmp = Path(tempfile.mkdtemp(prefix='band-desktop-srv-'))
        self.addCleanup(shutil.rmtree, tmp, True)
        server = band_app.make_server(tmp / 'runs', 0, worked_examples=EXAMPLES, quiet=True,
                                      desktop=desktop, engine=engine)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), server.store.stop()))
        return server, tmp

    def test_open_folder(self):
        opened = []
        logs = Path(tempfile.mkdtemp(prefix='band-desktop-logs-'))
        self.addCleanup(shutil.rmtree, logs, True)
        server, _ = self.serve(dict(DESKTOP, logs_folder=logs, open_folder=opened.append))
        st, meta = call(server, 'GET', '/api/meta')
        self.assertEqual(meta['desktop'], DESKTOP)            # neither folder nor opener sent
        self.assertEqual(call(server, 'POST', '/api/open-folder', {'which': 'runs'}),
                         (200, {'ok': True, 'which': 'runs'}))
        self.assertEqual(call(server, 'POST', '/api/open-folder', {'which': 'logs'}),
                         (200, {'ok': True, 'which': 'logs'}))
        self.assertEqual(opened, [server.store.root, logs])
        for body in ({'which': 'settings'}, {'which': '../runs'}, {'which': str(logs)},
                     {'which': ['runs']}, {}, {'which': 'runs', 'path': str(logs)},
                     {'folder': 'runs'}):
            with self.subTest(body=body):
                st, out = call(server, 'POST', '/api/open-folder', body)
                self.assertEqual(st, 400)
                self.assertEqual(out['error']['text'], band_app.OPEN_FOLDER_FORM_TEXT)
        self.assertEqual(raw(server, 'POST', '/api/open-folder', b'which=runs',
                             {'Content-Type': 'application/x-www-form-urlencoded'})[0], 415)
        self.assertEqual(call(server, 'POST', '/api/open-folder', {'which': 'runs'},
                              token=False)[0], 403)
        self.assertEqual(raw(server, 'POST', '/api/open-folder', b'{"which": "runs"}',
                             {'Content-Type': 'application/json',
                              'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(len(opened), 2)

        def broken(path):
            raise OSError('no file manager')
        server2, _ = self.serve(dict(DESKTOP, logs_folder=logs, open_folder=broken))
        with self.assertLogs('physicroll.band_app', 'WARNING') as cm:
            st, out = call(server2, 'POST', '/api/open-folder', {'which': 'logs'})
        self.assertIn('the logs folder could not be opened: no file manager', cm.output[0])
        self.assertEqual(st, 500)
        self.assertEqual(out['error']['text'],
                         band_app.OPEN_FOLDER_FAILED_TEXT.format(folder=logs))

    def test_routes_absent_in_developer_mode(self):
        server, _ = self.serve(None)
        for path, body in (('/api/open-folder', {'which': 'runs'}), ('/api/alive', {}),
                           ('/api/quit', {})):
            with self.subTest(path=path):
                self.assertEqual(call(server, 'POST', path, body)[0], 404)
        self.assertIsNone(server.heard)

    def test_error_texts_by_mode(self):
        dev = band_app.error_text(band_app.INTERNAL_ERROR_TEXT)
        self.assertIs(dev, band_app.INTERNAL_ERROR_TEXT)
        self.assertTrue(dev.endswith('The details are in the window where the app was started.'))
        for text in (band_app.INTERNAL_ERROR_TEXT, band_app.SUMMARY_ERROR_TEXT):
            with self.subTest(text=text[:30]):
                out = band_app.error_text(text, True)
                self.assertTrue(out.endswith('The details are in the app\'s log: use "Open the '
                                             'log folder".'))
                self.assertNotIn('window where', out)
                self.assertTrue(out.startswith(text[:-len(band_app.DEVELOPER_DETAILS_TEXT)]))

    def test_a_failed_run_names_the_log_in_desktop_mode_only(self):
        def broken(case, path=None):
            raise RuntimeError('engine broke')
        st_meta = None
        for desktop, want in ((None, band_app.INTERNAL_ERROR_TEXT),
                              (DESKTOP, band_app.error_text(band_app.INTERNAL_ERROR_TEXT,
                                                            True))):
            with self.subTest(desktop=desktop is not None):
                server, _ = self.serve(desktop, engine=broken)
                server.store.quiet = True
                st_meta, meta = call(server, 'GET', '/api/meta')
                p = next(x for x in meta['presets'] if x['id'] == 'example_bearing_order')
                with self.assertLogs('physicroll.band_app', 'ERROR') if desktop else \
                        contextlib.nullcontext():
                    st, out = call(server, 'POST', '/api/runs', {
                        'preset': p['id'], 'answers': p['answers'], 'profile': 'quick'})
                    self.assertEqual(st, 202)
                    t0 = time.time()
                    while time.time() - t0 < 30:
                        st, run = call(server, 'GET', f"/api/runs/{out['id']}")
                        if run['run']['status'] not in ('queued', 'running'):
                            break
                        time.sleep(0.05)
                self.assertEqual(run['run']['status'], 'failed')
                self.assertEqual(run['run']['error']['text'], want)

    def test_store_stop_does_not_wait_for_a_run(self):
        """SPEC28 7.6 (A7: a quit during a run took about 5.5 s, the store waiting for the
        engine thread): the installed program waits STOP_WAIT_S at most."""
        gate = threading.Event()

        def held(case, path=None):
            gate.wait(60)
            raise RuntimeError('released')
        self.addCleanup(gate.set)
        server, _ = self.serve(DESKTOP, engine=held)
        st, meta = call(server, 'GET', '/api/meta')
        p = next(x for x in meta['presets'] if x['id'] == 'example_bearing_order')
        with self.assertLogs('physicroll.band_app', 'ERROR'):
            call(server, 'POST', '/api/runs', {'preset': p['id'], 'answers': p['answers'],
                                               'profile': 'quick'})
            t0 = time.time()
            while time.time() - t0 < 10 and not any(
                    m['status'] == 'running' for m in server.store.list()):
                time.sleep(0.02)
            t1 = time.monotonic()
            server.store.stop(timeout=bdk.STOP_WAIT_S)
            self.assertLess(time.monotonic() - t1, bdk.STOP_WAIT_S + 0.5)
            self.assertTrue(server.store.worker.is_alive())
            gate.set()
            server.store.worker.join(10)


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
        self.assertIn('PhysicRoll stopped', text)
        self.assertNotIn('Traceback', text)
        self.assertTrue((tmp / 'r').is_dir())


class SecondStartTests(unittest.TestCase):
    """SPEC28 7.4, 7.5 with the real program (``python -m physicroll.band_desktop``): a second
    start on the same data folder opens the first and ends; a start after a quit takes the last
    port again."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-desktop-two-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
        self.env['LOCALAPPDATA' if sys.platform == 'win32' else 'XDG_DATA_HOME'] = str(self.tmp)
        self.env['PYTHONPATH'] = str(ROOT)
        self.data = bdk.data_folder(self.env)

    def start(self, *args):
        proc = subprocess.Popen([sys.executable, '-m', 'physicroll.band_desktop', '--window',
                                 'none', '--runs-dir', str(self.tmp / 'r')] + list(args),
                                env=self.env, cwd=str(self.tmp), stdout=subprocess.DEVNULL,
                                stderr=subprocess.STDOUT)

        def end():
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        self.addCleanup(end)
        return proc

    def owner_port(self, proc, timeout=30):
        """The port the first start wrote into the lock, once its page answers."""
        lock = bdk.InstanceLock(self.data / bdk.LOCK_NAME)
        t0 = time.time()
        while time.time() - t0 < timeout and proc.poll() is None:
            port = (lock.read() or {}).get('port')
            if port and bdk.probe_owner(port) == bdk.SERVER_NAME:
                return port, lock.read()
            time.sleep(0.1)
        self.fail('the first start did not answer')

    def quit(self, port):
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        conn.request('GET', '/')
        token = re.search(r'band-app-token" content="([^"]+)"',
                          conn.getresponse().read().decode()).group(1)
        conn.close()
        conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
        conn.request('POST', '/api/quit', body=b'{}', headers={
            band_app.TOKEN_HEADER: token, 'Content-Type': 'application/json'})
        self.assertEqual(conn.getresponse().status, 200)
        conn.close()

    def test_second_start_opens_the_first_and_the_last_port_is_kept(self):
        first = self.start()
        port, line = self.owner_port(first)
        self.assertEqual(line['pid'], first.pid)
        self.assertEqual(bdk.load_settings(self.data)['last_port'], port)
        second = self.start()
        self.assertEqual(second.wait(timeout=30), 0)
        self.assertIsNone(first.poll())                          # the first one runs on
        self.assertEqual(bdk.probe_owner(port), bdk.SERVER_NAME)
        self.assertEqual(bdk.InstanceLock(self.data / bdk.LOCK_NAME).read()['pid'], first.pid)
        self.quit(port)
        self.assertEqual(first.wait(timeout=15), 0)
        third = self.start()                                     # the last port again (O4)
        port3, line3 = self.owner_port(third)
        self.assertEqual((port3, line3['pid']), (port, third.pid))
        self.quit(port3)
        self.assertEqual(third.wait(timeout=15), 0)
        text = (self.data / 'logs' / 'band-app.log').read_text(encoding='utf-8')
        self.assertIn(f'already running at http://127.0.0.1:{port}/ (pid {first.pid}): a '
                      'window is opened on it and this start ends', text)
        self.assertIn('window: none opened', text)
        self.assertEqual(text.count(' started: address '), 2)
        self.assertNotIn('Traceback', text)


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
        self.assertEqual(len(set(TEN)), 11)       # SPEC30 package 13: the machine as it is
        for p in files:
            self.assertTrue(p.is_file(), p)
        spec = (WIN / 'band-app.spec').read_text(encoding='utf-8')
        self.assertIn("[(str(p), 'scenarios') for p in bundled_examples(ROOT)]", spec)
        self.assertIn("console=False", spec)
        self.assertIn("upx=False", spec)
        self.assertIn("copy_metadata('physicroll')", spec)
        self.assertIn("COLLECT(", spec)

    def test_examples_found_in_source_checkout_and_bundled_layout(self):
        # SCENARIOS_DIR; SPEC30 package 13: eleven with the machine as it is
        self.assertEqual(len(band_app.load_worked_examples()), 11)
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
        self.assertEqual((smoke.OLD_APP_NAME, smoke.OLD_POSIX_DATA_NAME),
                         (bdk.OLD_APP_NAME, bdk.OLD_POSIX_DATA_NAME))
        self.assertEqual(smoke.EDGE_GRACE_S, bdk.EDGE_GRACE_S)
        self.assertEqual((smoke.LOCK_NAME, smoke.LOCK_LINE_BYTES),
                         (bdk.LOCK_NAME, bdk.LOCK_LINE_BYTES))
        # the locked byte lies beyond any block a buffered read of the line asks for (on
        # Windows such a read is refused whole), and both readers of the line are unbuffered
        self.assertGreaterEqual(bdk.LOCK_BYTE, 1 << 20)
        for path in (Path(bdk.__file__), WIN / 'smoke_installed.py'):
            text = path.read_text(encoding='utf-8')
            self.assertIn("'rb', buffering=0) as f:", text)
            self.assertNotIn("LOCK_NAME, 'rb') as f:", text)
            self.assertNotIn("open(self.path, 'rb') as f:", text)
        iss = (WIN / 'band-app.iss').read_text(encoding='utf-8')
        self.assertIn('AppId={' + smoke.APP_ID + '\n', iss)
        self.assertIn('PrivilegesRequired=lowest', iss)
        self.assertIn(r'DefaultDirName={autopf}\PhysicRoll', iss)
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

    def test_release_on_a_version_tag_only(self):
        """SPEC28 7.10: the workflow runs on tags v<digit>... and fails when the tag is not "v" +
        the pyproject.toml version; S11's installer is compiled and given to the smoke test
        (both in the composite action .github/actions/windows-installer)."""
        wf = (ROOT / '.github' / 'workflows' / 'windows-app.yml').read_text(encoding='utf-8')
        # the build and smoke-test steps all three jobs share
        action = (ROOT / '.github' / 'actions' / 'windows-installer' / 'action.yml').read_text(
            encoding='utf-8')
        self.assertIn("    tags:\n      - 'v[0-9]*'\n", wf)
        self.assertEqual(wf.count('tags:'), 1)
        self.assertIn('if ($env:GITHUB_REF_NAME -ne "v$($info.version)")', action)
        self.assertIn('--update-installer', action)
        self.assertEqual(wf.count('uses: ./.github/actions/windows-installer\n'), 3)
        # the installer of an ordinary build is kept 90 days for main, 14 days otherwise, when
        # GitHub can keep it: a refused upload (a full artifact store) is a warning, and the
        # release uses no artifact at all
        self.assertEqual(wf.count(
            "retention-days: ${{ (github.ref == 'refs/heads/main' || github.ref_type == 'tag') "
            "&& 90 || 14 }}"), 1)
        self.assertEqual(wf.count('uses: actions/upload-artifact@v7'), 3)
        self.assertEqual(wf.count('uses: actions/upload-artifact@v7'),
                         wf.count('continue-on-error: true\n        uses: '
                                  'actions/upload-artifact@v7'))
        for text in (wf, action):
            self.assertNotIn('SIGN_WINDOWS', text)      # 7.11: written up in packaging/README.md
        uses = sorted(set(re.findall(r'uses: (\S+)', wf)))
        self.assertEqual(uses, ['./.github/actions/windows-installer', 'actions/checkout@v7',
                                'actions/setup-python@v7', 'actions/upload-artifact@v7'])
        self.assertEqual(re.findall(r'uses: (\S+)', action), [])

    def test_build_info_file_version(self):
        bi = load(ROOT / 'packaging' / 'build_info.py', 'build_info_under_test')
        self.assertEqual(bi.file_version('0.3.0.dev1'), '0.3.0.0')
        # a release candidate and the final release: the same four numbers (the installer and
        # smoke S11 compare neither; packaging/build_info.py says why)
        self.assertEqual(bi.file_version('0.3.0rc1'), '0.3.0.0')
        self.assertEqual(bi.file_version('0.3.0'), '0.3.0.0')
        self.assertEqual(bi.file_version('0.4.0rc1'), '0.4.0.0')
        self.assertEqual(bi.file_version('0.3.1b2'), '0.3.1.0')
        self.assertEqual(bi.file_version('1.2'), '1.2.0.0')
        self.assertEqual(bi.file_version('1.2.3.4.5'), '1.2.3.4')

    def test_wheel_does_not_gain_build_tools(self):
        text = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
        self.assertIn('dependencies = []', text)
        self.assertNotIn('pyinstaller', text.lower())


if __name__ == '__main__':
    unittest.main()
