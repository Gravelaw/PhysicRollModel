"""packaging/windows/smoke_upgrade.py: the update from the published Band Screening 0.3.0rc1,
tested here without Windows: the pinned installer's form, the download and its check against a
local server, the comparisons, and the stage's order, stops and cleanup with a stand-in for the
computer and for the program. The installers themselves run only on GitHub's Windows machine.

Standard library only."""
import contextlib
import functools
import hashlib
import http.server
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import threading
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
WIN = ROOT / 'packaging' / 'windows'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


with mock.patch.object(sys, 'path', list(sys.path)):
    U = load(WIN / 'smoke_upgrade.py', 'smoke_upgrade_under_test')
S = U.S
RI = load(ROOT / 'packaging' / 'release_info.py', 'release_info_for_upgrade_test')
NEW = '9.9.9rc1'
OLD = U.published()['version']


class PublishedTest(unittest.TestCase):
    def test_the_form_of_the_pinned_values(self):
        pin = U.published()
        self.assertEqual(set(pin), {'version', 'app_name', 'url', 'size', 'sha256'})
        self.assertRegex(pin['sha256'], r'\A[0-9a-f]{64}\Z')
        self.assertIs(type(pin['size']), int)
        self.assertGreater(pin['size'], 1_000_000)
        self.assertEqual(pin['url'], 'https://github.com/Gravelaw/PhysicRollModel/releases/'
                         f'download/v{pin["version"]}/band-screening-setup-{pin["version"]}.exe')
        self.assertEqual(pin['app_name'], S.OLD_APP_NAME)
        self.assertLess(RI.sort_key(pin['version']), RI.sort_key(RI.pyproject_version()))

    def test_they_stand_in_one_place(self):
        pin = U.published()
        files = [p for d in ('packaging', '.github', 'scripts', 'tests')
                 for p in (ROOT / d).rglob('*')
                 if p.is_file() and p.suffix in ('.py', '.yml', '.json', '.iss', '.spec', '.md')
                 and p.stat().st_size < 1_000_000]
        for value in (pin['sha256'], str(pin['size']), pin['url']):
            self.assertEqual([p for p in files if value in p.read_text(encoding='utf-8')],
                             [U.PUBLISHED], value)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/short.exe':       # announces more than it sends
            self.send_response(200)
            self.send_header('Content-Length', '100')
            self.end_headers()
            self.wfile.write(b'half')
            return
        super().do_GET()

    def log_message(self, *args):
        pass


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-upgrade-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / 'www').mkdir()
        self.data = bytes(range(256)) * 1000
        (self.tmp / 'www' / 'setup.exe').write_bytes(self.data)
        server = http.server.ThreadingHTTPServer(
            ('127.0.0.1', 0), functools.partial(Quiet, directory=str(self.tmp / 'www')))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.base = f'http://127.0.0.1:{server.server_port}/'
        patch = mock.patch.dict(os.environ, {'no_proxy': '127.0.0.1', 'NO_PROXY': '127.0.0.1'})
        patch.start()
        self.addCleanup(patch.stop)
        self.pin = {'size': len(self.data), 'sha256': hashlib.sha256(self.data).hexdigest()}
        self.target = self.tmp / 'got.exe'
        self.said, self.slept = [], []

    def download(self, name, **kw):
        return U.download(self.base + name, self.target, sleep=self.slept.append,
                          say=self.said.append, **kw)

    def test_downloaded_and_verified(self):
        self.assertEqual(self.download('setup.exe', fetchers=(U.fetch_python,)), 1)
        self.assertEqual(U.file_problems(self.target, self.pin), [])
        self.assertEqual((self.said, self.slept), ([], []))

    @unittest.skipUnless(shutil.which('curl'), 'no curl here')
    def test_the_second_way(self):
        self.assertEqual(self.download('setup.exe', fetchers=(U.fetch_curl,)), 1)
        self.assertEqual(U.file_problems(self.target, self.pin), [])
        with self.assertRaisesRegex(U.DownloadError, 'curl exit 22'):
            self.download('none.exe', fetchers=(U.fetch_curl,), pauses=())

    def test_a_wrong_file_is_named_with_both_values(self):
        self.download('setup.exe', fetchers=(U.fetch_python,))
        problems = U.file_problems(self.target, {'size': 5, 'sha256': 'ab' * 32})
        self.assertEqual(problems, [
            f'size: expected 5 bytes, found {len(self.data)}',
            f'SHA-256: expected {"ab" * 32}, found {self.pin["sha256"]}'])

    def test_a_missing_file_is_tried_again_then_given_up(self):
        with self.assertRaisesRegex(U.DownloadError, 'try 4: .*404'):
            self.download('none.exe', fetchers=(U.fetch_python,))
        self.assertEqual(self.slept, list(U.DOWNLOAD_PAUSES_S))
        self.assertEqual(len(self.said), 4)

    def test_a_transfer_cut_short_is_a_failed_try_not_a_wrong_file(self):
        with self.assertRaises(U.DownloadError):
            self.download('short.exe', fetchers=(U.fetch_python,), pauses=())

    def test_the_ways_take_turns(self):
        used = []

        def bad(url, target, limit):
            used.append('bad')
            raise OSError('no')

        def good(url, target, limit):
            used.append('good')
        self.assertEqual(self.download('x', fetchers=(bad, good)), 2)
        self.assertEqual(used, ['bad', 'good'])

    def test_the_time_limit(self):
        with self.assertRaisesRegex(U.DownloadError, 'time limit of 0 s'):
            self.download('setup.exe', limit=0)
        self.assertLess(U.DOWNLOAD_LIMIT_S, 600)


class ComparisonTest(unittest.TestCase):
    def test_entries(self):
        e = {'key': 'HKCU x_is1', 'name': 'PhysicRoll', 'version': NEW, 'folder': '/p/Old/'}
        self.assertEqual(U.entry_problems([e], 'PhysicRoll', NEW, '/p/Old'), [])
        self.assertIn('expected exactly 1, found 2', U.entry_problems([e, e], 'x', NEW)[0])
        self.assertIn('expected exactly 1, found 0', U.entry_problems([], 'x', NEW)[0])
        got = U.entry_problems([e], 'Other', '1', '/p/New')
        self.assertEqual(got, ["uninstall entry name: expected 'Other', found 'PhysicRoll'",
                               f"uninstall entry version: expected '1', found '{NEW}'",
                               "program folder: expected '/p/New', found '/p/Old/'"])
        self.assertEqual(len(U.entry_problems([dict(e, folder=None)], 'PhysicRoll', NEW, '/p')), 1)

    def test_menu(self):
        self.assertEqual(U.menu_problems({'A': True, 'B': False}, ['A'], ['B']), [])
        self.assertEqual(U.menu_problems({'A': False, 'B': True}, ['A'], ['B']), [
            "Start menu entry 'A': expected there, found none",
            "Start menu entry 'B': expected gone, found there"])

    def test_opened(self):
        body = {'run': {'status': 'done'}, 'summary': {'headline': {'text': 'x'}}}
        self.assertEqual(U.opened_problems(200, body, (200, 'text/html; charset=utf-8', 9)), [])
        self.assertEqual(len(U.opened_problems(500, {}, (404, 'application/json', 3))), 4)
        body['summary']['failed_parts'] = ['the drawing']
        self.assertIn('the drawing', U.opened_problems(200, body, (200, 'text/html', 9))[0])

    def test_the_log_lines_are_those_of_the_program(self):
        from physicroll import band_desktop as bdk
        with tempfile.TemporaryDirectory() as d:
            env = {'LOCALAPPDATA': d, 'XDG_DATA_HOME': d}
            old = bdk.data_folders(env)[1]
            note = bdk.data_folder_note(old, env)
        start = (f'PhysicRoll {NEW} started: address http://127.0.0.1:1/, runs folder '
                 f'{old / "runs"}, data folder {old}, window none, pid 1')
        self.assertEqual(U.log_problems(f'{start}\n{note}\n', old), [])
        self.assertIn('found 0 times', U.log_problems(start, old)[0])
        self.assertEqual(len(U.log_problems('', old)), 3)
        source = Path(bdk.__file__).read_text(encoding='utf-8')
        self.assertIn('started: address %s, runs folder %s, data folder %s, window', source)

    def test_a_file_replaced_by_an_equal_one_is_seen(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / 'p' / 'a', Path(d) / 'b'
            a.parent.mkdir()
            a.write_text('same')
            before = U.snapshot(a.parent)
            self.assertEqual(U.replaced(before, U.snapshot(a.parent)), '')
            shutil.copy2(a, b)
            os.replace(b, a)
            self.assertIn("1 files differ: ['a']", U.replaced(before, U.snapshot(a.parent)))


class FakeMachine:
    """A computer in a folder. ``fault`` names what goes wrong."""

    names = U.Machine.names

    def __init__(self, base, fault=None):
        self.base, self.fault, self.calls, self.running = base, fault, [], False
        self.entry, self.links = [], {n: False for n in self.names}

    def data(self, name):
        return self.base / name

    def program_folder(self, name):
        return self.base / 'Programs' / name

    def entries(self):
        return [dict(e) for e in self.entry]

    def menu(self):
        return dict(self.links)

    found = U.Machine.found

    def install(self, installer, log):
        old = 'published' in Path(installer).name
        self.calls.append(('install', 'old' if old else 'new', self.running))
        if self.running:
            return 0 if self.fault == 'installs while running' else 1
        name, version = (self.names[0], OLD) if old else (self.names[1], NEW)
        folder = Path(self.entry[0]['folder']) if self.entry else self.program_folder(name)
        (folder / '_internal').mkdir(parents=True, exist_ok=True)
        for file in (U.EXE, 'unins000.exe'):
            (folder / file).write_text(version)
        (folder / '_internal' / 'build_info.json').write_text(json.dumps({'version': version}))
        entry = {'key': 'k', 'name': name, 'version': version, 'folder': str(folder)}
        self.entry = self.entry + [entry] if self.fault == 'two entries' else [entry]
        self.links[name] = True
        if not old and self.fault != 'old link stays':
            self.links[self.names[0]] = False
        return 0

    def uninstall(self, folder, log):
        self.calls.append(('uninstall', self.entry[-1]['version'], self.running))
        if self.fault == 'uninstall takes the runs':
            shutil.rmtree(self.data(self.names[0]))
        shutil.rmtree(folder)
        self.entry, self.links = [], {n: False for n in self.names}
        return 0


class FakeApp:
    """The program of the version in the program file."""

    port = 1

    def __init__(self, machine, program, args, env, out):
        self.m, self.version = machine, Path(program).read_text()
        self.proc = types.SimpleNamespace(pid=2, poll=lambda: None)
        self.args = args
        machine.running = True
        old = self.m.data(S.OLD_APP_NAME)
        (old / 'runs').mkdir(parents=True, exist_ok=True)
        (old / 'logs').mkdir(exist_ok=True)
        with open(old / 'logs' / 'band-app.log', 'a', encoding='utf-8') as f:
            f.write(f'x {self.version} started: address http://127.0.0.1:1/, runs folder '
                    f'{old / "runs"}, data folder {old}, window none\n')
            if self.version == NEW:
                f.write(f'{S.APP_NAME} was called {S.OLD_APP_NAME} before: {old}\n')
        if self.version == NEW and machine.fault == 'new data folder':
            machine.data(S.APP_NAME).mkdir()

    def wait_page(self, limit):
        return None if self.m.fault == 'does not start' else 0.5

    def json(self, method, path, body=None):
        if path == '/api/meta':
            return 200, {'engine': {'package': self.version},
                         'desktop': {'data_folder_name': S.OLD_APP_NAME}}
        if path == '/api/runs':
            return 200, {'runs': [{'id': p.name, 'status': 'done'}
                                  for p in (self.m.data(S.OLD_APP_NAME) / 'runs').iterdir()]}
        return 200, {'run': {'status': 'done'}, 'summary': {'headline': {'text': 'fits'}}}

    def request(self, method, path, body=None, timeout=60):
        return 200, 'text/html; charset=utf-8', b'<html>'

    def quit(self):
        self.m.running = False
        return 200, {}

    def wait_exit(self, limit):
        return 0

    def kill(self):
        self.m.running = False


class StageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-upgrade-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def run_stage(self, fault=None, mode='best-effort', before=None, download=None):
        base = self.tmp / 'base'
        for p in (base, self.tmp / 'out', self.tmp / 'work'):
            shutil.rmtree(p, ignore_errors=True)
            p.mkdir()
        self.machine = m = FakeMachine(base, fault)
        # as S1 to S11 leave it: a data folder of the present name without a run
        (m.data(S.APP_NAME) / 'runs').mkdir(parents=True)
        (m.data(S.APP_NAME) / 'settings.json').write_text('{"last_port": 5}')
        if before:
            before(m)
        data = b'published'
        pin = dict(U.published(), url='https://example.invalid/published.exe', size=len(data),
                   sha256=hashlib.sha256(data).hexdigest())

        def fetched(url, target):
            Path(target).write_bytes(data)
            return 1

        def run_example(app, program):
            folder = m.data(S.OLD_APP_NAME) / 'runs' / 'r1'
            folder.mkdir()
            for n in ('summary.json', 'report.html'):
                (folder / n).write_text('x')
            return 'r1', {'status': ['running', 'done'], 'seconds': 1,
                          'final': app.json('GET', '/api/runs/r1')[1]}

        def while_running(program, args, runs, target, installer, out):
            for check in ('I3', 'S7a'):
                S.R.line(check, fault != check, 'x')
        summary = self.tmp / 'summary.md'
        summary.unlink(missing_ok=True)
        stage = U.Stage(m, pin, self.tmp / 'new-setup.exe', NEW, mode, self.tmp / 'out',
                        self.tmp / 'work')
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.multiple(
                S, R=S.Report(), App=functools.partial(FakeApp, m), run_example=run_example,
                while_running=while_running, program_processes=lambda p: {},
                kill_program=lambda p: None), \
                mock.patch.multiple(U, download=download or fetched, CLEAN_LIMIT_S=0,
                                    GONE_LIMIT_S=0), \
                mock.patch.dict(os.environ, {'GITHUB_STEP_SUMMARY': str(summary)}):
            stage.run()
            code = U.finish(stage)
            self.rows = [(r['check'], r['result']) for r in S.R.rows]
            self.texts = {r['check']: r['text'] for r in S.R.rows}
        self.out, self.summary = out.getvalue(), summary.read_text(encoding='utf-8')
        return code

    def failed(self):
        return [c for c, r in self.rows if r == 'FAIL']

    def settings_back(self):
        folder = self.machine.data(S.APP_NAME)
        return (folder / 'settings.json').is_file() and (folder / 'runs').is_dir()

    def test_every_step_in_order(self):
        self.assertEqual(self.run_stage(), 0, self.out)
        self.assertEqual(self.rows, [(c, 'PASS') for c in (
            'U1', 'U2', 'U3', 'U3b', 'U4', 'U5', 'I3', 'S7a', 'U6', 'U7', 'U7b')])
        self.assertEqual(self.machine.calls, [
            ('install', 'old', False), ('install', 'new', True), ('install', 'new', False),
            ('uninstall', NEW, False)])
        self.assertIn('RESULT: all asserted checks passed', self.out)
        for want in (f'0.3.0rc1 to PhysicRoll {NEW}', '| U1 | PASS |', '| U7b | PASS |'):
            self.assertIn(want, self.summary)
        report = json.loads((self.tmp / 'out' / 'upgrade-report.json').read_text())
        self.assertEqual((report['failed'], report['not_run']), ([], False))
        # the computer as it was: the folder of S1 to S11 back, nothing of the stage left
        self.assertTrue(self.settings_back())
        self.assertEqual(sorted(p.name for p in self.machine.base.iterdir()),
                         [S.APP_NAME, 'Programs'])
        self.assertEqual(list((self.machine.base / 'Programs').iterdir()), [])
        self.assertTrue((self.tmp / 'out' / 'band-screening-band-app.log').is_file())

    def test_each_fault_fails_its_step_and_the_rest_still_runs(self):
        for fault, check, text in (
                ('installs while running', 'U3b', 'expected other than 0, found 0'),
                ('old link stays', 'U4', "Start menu entry 'Band Screening': expected gone"),
                ('two entries', 'U4', 'expected exactly 1, found 2'),
                ('new data folder', 'U5', 'data folder of the new name: expected none'),
                ('I3', 'U6', 'I3: expected PASS, found FAIL'),
                ('uninstall takes the runs', 'U7', 'expected its files kept')):
            with self.subTest(fault=fault):
                self.assertEqual(self.run_stage(fault), 1)
                self.assertEqual([c for c in self.failed() if c.startswith('U')], [check])
                self.assertIn(text, self.texts[check])
                self.assertIn('RESULT: FAILED', self.out)
                self.assertEqual(self.rows[-1], ('U7b', 'PASS'))
                self.assertTrue(self.settings_back())

    def test_a_program_that_does_not_start_is_still_uninstalled(self):
        self.assertEqual(self.run_stage('does not start'), 1)
        self.assertEqual(self.rows, [('U1', 'PASS'), ('U2', 'PASS'), ('U3', 'FAIL'),
                                     ('U4', 'INFO'), ('U5', 'INFO'), ('U6', 'INFO'),
                                     ('U7', 'PASS'), ('U7b', 'PASS')])
        self.assertEqual(self.machine.calls[-1], ('uninstall', OLD, False))

    def test_no_download(self):
        def download(url, target):
            raise U.DownloadError('try 1: no network')
        self.assertEqual(self.run_stage(download=download), 0)
        self.assertEqual({r for _, r in self.rows}, {'INFO'})
        self.assertIn('\n::warning::', '\n' + self.out)
        self.assertIn('not run: the published installer could not be downloaded', self.summary)
        self.assertIn('RESULT: not run', self.out)
        self.assertEqual(self.machine.calls, [])
        self.assertEqual(self.run_stage(mode='required', download=download), 1)
        self.assertEqual(self.failed(), ['U1'])
        self.assertIn('\n::error::', '\n' + self.out)
        self.assertEqual(self.machine.calls, [])
        self.assertTrue(self.settings_back())

    def test_a_wrong_file_fails_in_both_modes_and_is_not_run(self):
        def download(url, target):
            Path(target).write_bytes(b'something else')
            return 1
        for mode in U.MODES:
            self.assertEqual(self.run_stage(mode=mode, download=download), 1)
            self.assertEqual(self.failed(), ['U1'])
            self.assertIn('SHA-256: expected ', self.texts['U1'])
            self.assertEqual(self.machine.calls, [])

    def test_a_computer_in_use_is_left_alone(self):
        def runs_of_a_person(m):
            (m.data(S.OLD_APP_NAME) / 'runs' / 'mine').mkdir(parents=True)

        def installed(m):
            m.entry = [{'key': 'k', 'name': S.APP_NAME, 'version': '1', 'folder': '/x'}]

        def stopped_before(m):
            m.data(S.APP_NAME + U.ASIDE).mkdir()
        for before in (runs_of_a_person, installed, stopped_before):
            with self.subTest(before=before.__name__):
                self.assertEqual(self.run_stage(before=before), 1)
                self.assertEqual(self.failed(), ['U2'])
                self.assertIn('Nothing was installed or removed', self.texts['U2'])
                self.assertEqual(self.machine.calls, [])
                self.assertTrue(self.settings_back())
        self.assertEqual(self.run_stage(before=runs_of_a_person), 1)
        self.assertTrue((self.machine.data(S.OLD_APP_NAME) / 'runs' / 'mine').is_dir())


class ScriptTest(unittest.TestCase):
    def test_the_silent_flags_are_those_of_the_first_stage(self):
        text = re.sub(r",\s+", ', ', (WIN / 'smoke_installed.py').read_text(encoding='utf-8'))
        self.assertIn(', '.join(repr(f) for f in U.SILENT), text)

    @unittest.skipIf(S.WINDOWS, 'it would install')
    def test_windows_only(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            U.main(['--installer', 'x.exe', '--version', NEW])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn('Windows only', err.getvalue())

    def test_listed_in_verify_tests(self):
        verify = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text(
            encoding='utf-8')
        self.assertIn('tests.test_smoke_upgrade', verify)


if __name__ == '__main__':
    unittest.main()
