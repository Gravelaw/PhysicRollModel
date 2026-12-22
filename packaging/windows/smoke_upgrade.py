"""Smoke test of the update from the published version of the earlier name, on Windows.

    python packaging/windows/smoke_upgrade.py --installer physicroll-setup-X.exe --version X

The published installer named in ``published_release.json`` (its address, size and SHA-256, the
version and the name it installs; pinned there only) is downloaded, installed and used, then
the installer under test is run over it. Both are installed silently for the current user into
their default folder, and the programs use the real data folders, because that is what an update
meets. So the stage starts only on a computer that has neither version: it stops before it
changes anything when it finds an uninstall entry, a Start menu entry, a program folder or a data
folder of the earlier name. A data folder of the present name (the checks S1 to S11 leave one) is
renamed for the time of the stage and put back at the end.

  U1  the published installer downloads (a few tries, a time limit); its size and SHA-256 are the
      pinned ones
  U2  it installs: exit code 0; one uninstall entry with the earlier name and version; the Start
      menu entry of the earlier name; the program file
  U3  the old program starts, reports its version and makes one run (example_setup_check, quick)
      through its HTTP interface, stored in the runs folder of the earlier name
  U3b while the old program runs, the new installer stops: no file replaced, the uninstall entry
      as it was, the old program still answers; then the old program quits
  U4  the new installer over it: exit code 0; one uninstall entry with the new name and version;
      the same program folder; the old Start menu entry gone, the new one there
  U5  the new program starts, reports its version, uses the data folder of the earlier name and
      says so once in its log; it lists the old run as done and opens it (the summary with its
      headline and no part that failed; the report); no data folder of the new name was made
  U6  while the new program runs, the installer and the uninstaller stop (the checks I3 and S7a
      of smoke_installed.py, unchanged) and no file was replaced
  U7  after the silent uninstall the program folder, the Start menu entry and the uninstall entry
      are gone and the run is kept
  U7b the cleanup: the runs of this stage removed, the computer as it was found

``--mode best-effort``: an installer that cannot be downloaded (the network) is a warning and the
stage is "not run", exit code 0. ``--mode required``: it fails. Anything else that is wrong,
a wrong size or checksum included, fails in both. ``--out DIR`` receives the installers' and the
programs' logs and ``upgrade-report.json``; on GitHub Actions the table is added to the job
summary. Standard library only.
"""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import smoke_installed as S             # noqa: E402  the App, the report and the checks reused

PUBLISHED = Path(__file__).resolve().with_name('published_release.json')
MODES = ('required', 'best-effort')
NO_DOWNLOAD = 'the published installer could not be downloaded'
NOT_DOWNLOADED = 'not run: ' + NO_DOWNLOAD
DOWNLOAD_PAUSES_S = (5, 15, 30)         # between the tries: one try more than pauses
DOWNLOAD_TRY_S = 180
DOWNLOAD_LIMIT_S = 480                  # all tries together
INSTALL_LIMIT_S = 600
GONE_LIMIT_S = 120
CLEAN_LIMIT_S = 60
ASIDE = '.set-aside-by-smoke-upgrade'
EXE = S.EXE_NAME + ('.exe' if S.WINDOWS else '')
SILENT = ('/VERYSILENT', '/SUPPRESSMSGBOXES', '/CURRENTUSER', '/NORESTART', '/SP-')


# ============================================================================= the download
class DownloadError(Exception):
    """The published installer could not be fetched (the network, not a wrong file)."""


def published(path=PUBLISHED):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def fetch_python(url, target, limit):
    """Python's own HTTPS client. A transfer cut short is an error."""
    t0, got = time.monotonic(), 0
    with urllib.request.urlopen(url, timeout=min(60, limit)) as resp, open(target, 'wb') as f:
        want = resp.headers.get('Content-Length')
        while True:
            block = resp.read(1 << 16)
            if not block:
                break
            f.write(block)
            got += len(block)
            if time.monotonic() - t0 > limit:
                raise OSError(f'not finished after {limit:.0f} s ({got} bytes)')
    if want is not None and got != int(want):
        raise OSError(f'cut short: {got} of {want} bytes')


def fetch_curl(url, target, limit):
    """The curl of Windows 10 and later: it uses Windows' own certificates."""
    r = subprocess.run(['curl', '--fail', '--location', '--silent', '--show-error',
                        '--max-time', str(max(1, int(limit))), '--output', str(target), url],
                       capture_output=True, text=True, timeout=limit + 30)
    if r.returncode:
        raise OSError(f'curl exit {r.returncode}: {r.stderr.strip()}')


def download(url, target, fetchers=None, pauses=DOWNLOAD_PAUSES_S, try_s=DOWNLOAD_TRY_S,
             limit=DOWNLOAD_LIMIT_S, sleep=time.sleep, say=None):
    """Fetch ``url`` to ``target``, the fetchers taking turns; returns the number of tries."""
    say = say or S.R.note
    fetchers = fetchers or ((fetch_python, fetch_curl) if S.WINDOWS else (fetch_python,))
    t0, errors = time.monotonic(), []
    for i in range(len(pauses) + 1):
        left = limit - (time.monotonic() - t0)
        if left <= 0:
            errors.append(f'the time limit of {limit} s is over')
            break
        try:
            fetchers[i % len(fetchers)](url, target, min(try_s, left))
            return i + 1
        except (OSError, ValueError, subprocess.SubprocessError,
                http.client.HTTPException) as exc:
            errors.append(f'try {i + 1}: {exc!r}')
            say(f'download {errors[-1]}')
        if i < len(pauses):
            sleep(pauses[i])
    raise DownloadError('; '.join(errors))


def file_problems(path, pin):
    """What differs from the pinned size and SHA-256, with both values."""
    data = Path(path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    out = []
    if len(data) != pin['size']:
        out.append(f'size: expected {pin["size"]} bytes, found {len(data)}')
    if digest != pin['sha256']:
        out.append(f'SHA-256: expected {pin["sha256"]}, found {digest}')
    return out


# ============================================================================= comparisons
def same_folder(a, b):
    def norm(p):
        return os.path.normcase(os.path.normpath(str(p).strip().strip('"')))
    return bool(a) and bool(b) and norm(a) == norm(b)


def entry_problems(entries, name, version, folder=None):
    """``entries``: the uninstall entries of the program (``Machine.entries``)."""
    if len(entries) != 1:
        return [f'uninstall entries: expected exactly 1, found {len(entries)}: {entries}']
    e, out = entries[0], []
    if e.get('name') != name:
        out.append(f'uninstall entry name: expected {name!r}, found {e.get("name")!r}')
    if e.get('version') != version:
        out.append(f'uninstall entry version: expected {version!r}, found {e.get("version")!r}')
    if folder is not None and not same_folder(e.get('folder'), folder):
        out.append(f'program folder: expected {str(folder)!r}, found {e.get("folder")!r}')
    return out


def menu_problems(menu, there, gone):
    """``menu``: {name: is there a Start menu entry of that name}."""
    out = [f'Start menu entry {n!r}: expected there, found none' for n in there
           if not menu.get(n)]
    return out + [f'Start menu entry {n!r}: expected gone, found there' for n in gone
                  if menu.get(n)]


def opened_problems(status, body, report):
    """An opened run: ``status`` and ``body`` of GET /api/runs/<id>; ``report``: (status, type,
    bytes) of its report.html."""
    run, summary = body.get('run') or {}, body.get('summary') or {}
    out = []
    if status != 200:
        out.append(f'GET the run: expected 200, found {status}: {body.get("error")}')
    if run.get('status') != 'done':
        out.append(f'status of the opened run: expected done, found {run.get("status")!r}')
    if run.get('summary_error'):
        out.append(f'summary: expected no error, found {run["summary_error"]!r}')
    if not (summary.get('headline') or {}).get('text'):
        out.append('summary: expected one with a headline, found '
                   + (f'the keys {sorted(summary)}' if summary else 'none'))
    if summary.get('failed_parts'):
        out.append(f'summary parts: expected none failed, found {summary["failed_parts"]}')
    if report[0] != 200 or 'text/html' not in report[1] or not report[2]:
        out.append(f'report.html: expected 200 text/html, found {report[0]} {report[1]} '
                   f'{report[2]} bytes')
    return out


def log_problems(text, data):
    """``text``: what the new program logged; ``data``: the folder it should use."""
    out = []
    for want in (f'runs folder {Path(data) / "runs"},', f'data folder {data},'):
        if want not in text:
            line = next((x for x in text.splitlines() if ' started: address ' in x),
                        'no start line')
            out.append(f'log: expected {want!r}, found {line!r}')
    note = f'{S.APP_NAME} was called {S.OLD_APP_NAME} before'
    if text.count(note) != 1:
        out.append(f'log: expected "{note}" once for this start, found {text.count(note)} times')
    return out


def snapshot(folder):
    """{file: (its number on the disk, size, time)}: a file replaced by an equal one gets
    another number."""
    out = {}
    for p in Path(folder).rglob('*'):
        if p.is_file():
            st = p.stat()
            out[str(p.relative_to(folder))] = (st.st_ino, st.st_size, st.st_mtime_ns)
    return out


def replaced(before, after):
    """What differs between two snapshots, as text ('' when nothing does)."""
    names = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
    return f'{len(names)} files differ: {names[:5]}' if names else ''


# ============================================================================= the computer
class Machine:
    """What the stage reads and changes outside the programs' HTTP interface (Windows only; the
    tests put a stand-in in its place)."""

    names = (S.OLD_APP_NAME, S.APP_NAME)

    def __init__(self):
        self.base = Path(os.environ['LOCALAPPDATA'])
        self.menu_folder = (Path(os.environ['APPDATA']) / 'Microsoft' / 'Windows' / 'Start Menu'
                            / 'Programs')

    def data(self, name):
        return self.base / name

    def program_folder(self, name):
        """Where an installer of that name installs by default (per user)."""
        return self.base / 'Programs' / name

    def entries(self):
        """Every uninstall entry of the AppId or of either name, for the user or the computer."""
        import winreg as w
        out, root = [], r'Software\Microsoft\Windows\CurrentVersion\Uninstall'
        for hive, label, view in ((w.HKEY_CURRENT_USER, 'HKCU', 0),
                                  (w.HKEY_LOCAL_MACHINE, 'HKLM', w.KEY_WOW64_64KEY),
                                  (w.HKEY_LOCAL_MACHINE, 'HKLM 32-bit', w.KEY_WOW64_32KEY)):
            try:
                with w.OpenKey(hive, root, 0, w.KEY_READ | view) as k:
                    subs = [w.EnumKey(k, i) for i in range(w.QueryInfoKey(k)[0])]
            except OSError:
                continue
            for sub in subs:
                got = {'key': f'{label} {sub}'}
                try:
                    with w.OpenKey(hive, root + '\\' + sub, 0, w.KEY_READ | view) as k:
                        for ours, theirs in (('name', 'DisplayName'),
                                             ('version', 'DisplayVersion'),
                                             ('folder', 'InstallLocation')):
                            try:
                                got[ours] = w.QueryValueEx(k, theirs)[0]
                            except OSError:
                                got[ours] = None
                except OSError:
                    continue            # removed between the two reads
                if S.APP_ID.lower() in sub.lower() or got['name'] in self.names:
                    out.append(got)
        return out

    def menu(self):
        return {n: (self.menu_folder / f'{n}.lnk').is_file() for n in self.names}

    def install(self, installer, log):
        """Run an installer silently, without /DIR; its exit code."""
        return subprocess.run([str(installer), *SILENT, f'/LOG={log}'], capture_output=True,
                              timeout=INSTALL_LIMIT_S).returncode

    def uninstall(self, folder, log):
        return subprocess.run([str(Path(folder) / 'unins000.exe'), '/VERYSILENT',
                               '/SUPPRESSMSGBOXES', '/NORESTART', f'/LOG={log}'],
                              capture_output=True, timeout=300).returncode

    def found(self):
        """What of either version is on the computer (empty: nothing is)."""
        out = [f'uninstall entry {e}' for e in self.entries()]
        out += [f'Start menu entry {n!r}' for n, there in self.menu().items() if there]
        out += [f'program folder {self.program_folder(n)}' for n in self.names
                if self.program_folder(n).exists()]
        if self.data(S.OLD_APP_NAME).exists():
            out.append(f'data folder {self.data(S.OLD_APP_NAME)}')
        return out


def wait_until(test, limit, step=1.0):
    t0 = time.monotonic()
    while not test():
        if time.monotonic() - t0 >= limit:
            return False
        time.sleep(step)
    return True


def retried(action, limit=CLEAN_LIMIT_S, step=2.0):
    """Do a rename or a removal that Windows refuses while a program still holds a file."""
    t0 = time.monotonic()
    while True:
        try:
            return action()
        except OSError:
            if time.monotonic() - t0 >= limit:
                raise
            time.sleep(step)


def remove(path):
    if Path(path).is_dir():
        retried(lambda: shutil.rmtree(path) if Path(path).exists() else None)


# ============================================================================= the stage
class Stage:
    """U1 to U7. A step returns True when the next one can be tried."""

    def __init__(self, machine, pin, installer, version, mode, out, work):
        self.m, self.pin, self.installer, self.version = machine, pin, Path(installer), version
        self.mode, self.out, self.work = mode, Path(out), Path(work)
        self.old_setup = self.work / Path(pin['url']).name
        self.old_data, self.new_data = machine.data(S.OLD_APP_NAME), machine.data(S.APP_NAME)
        self.aside = self.new_data.with_name(self.new_data.name + ASIDE)
        self.runs = self.old_data / 'runs'
        self.prepared = False           # the computer was clean: what is there now is ours
        self.target = self.run_id = None
        self.run_files = {}
        self.skipped = False
        # smoke_installed's checks read this from their arguments
        self.args = argparse.Namespace(data_home=None)

    @property
    def program(self):
        return self.target / EXE

    def steps(self):
        return (('U1', self.u1), ('U2', self.u2), ('U3', self.u3), ('U4', self.u4),
                ('U5', self.u5), ('U6', self.u6), ('U7', self.u7))

    def line(self, check, problems, text):
        S.R.line(check, not problems, text + ''.join('; WRONG: ' + p for p in problems))
        return not problems

    def run(self):
        *steps, (last, uninstall) = self.steps()
        stopped = None
        for check, step in steps:
            if stopped:
                S.R.line(check, None, f'not run: {stopped}')
                continue
            try:
                if not step():
                    stopped = NO_DOWNLOAD if self.skipped else \
                        f'{check} did not get far enough'
            except Exception as exc:    # noqa: BLE001 report, then clean up
                S.R.line(check, False, f'the check stopped: {exc!r}')
                stopped = f'{check} stopped'
        try:
            if self.target is not None:
                S.kill_program(self.program)
            if self.target is not None and self.target.is_dir():
                uninstall()
            else:
                S.R.line(last, None, 'not run: nothing is installed')
        except Exception as exc:        # noqa: BLE001
            S.R.line(last, False, f'the check stopped: {exc!r}')
        if self.prepared:
            try:
                self.cleanup()
            except Exception as exc:    # noqa: BLE001
                S.R.line('U7b', False, f'the cleanup stopped: {exc!r}')

    # ------------------------------------------------------------------------- the programs
    def start(self, label):
        """A start with the default runs folder; (app, seconds to the page or None, the log
        before it)."""
        _, before = S.read_log(self.old_data)
        app = S.App(self.program, ['--window', 'none'], S.child_env(self.args.data_home),
                    self.out)
        started = app.wait_page(S.START_LIMIT_S)
        S.R.note(f'{label}: {self.program}, port {app.port}, pid {app.proc.pid}, front page '
                 + (f'after {started:.2f} s' if started is not None else 'did not answer'))
        return app, started, len(before or '')

    def quit(self, app):
        """Quit through the page's own route; what is wrong."""
        st, body = app.quit()
        code = app.wait_exit(S.QUIT_LIMIT_S)
        gone = wait_until(lambda: not S.program_processes(self.program), S.LEFT_AFTER_S)
        app.kill()
        out = [] if st == 200 else [f'quit: expected 200, found {st} {body}']
        if code != 0:
            out.append(f'exit code after the quit: expected 0, found {code}')
        if not gone:
            out.append(f'processes {S.LEFT_AFTER_S} s after the quit: expected none, found '
                       f'{sorted(S.program_processes(self.program))}')
        return out

    def not_started(self, app):
        code = app.proc.poll()
        app.kill()
        return [f'start: expected the front page within {S.START_LIMIT_S} s, found none (exit '
                f'code {code})']

    # ------------------------------------------------------------------------- the steps
    def u1(self):
        try:
            tries = download(self.pin['url'], self.old_setup)
        except DownloadError as exc:
            if self.mode == 'required':
                print(f'::error::update check U1: the published installer could not be '
                      f'downloaded: {exc}', flush=True)
                S.R.line('U1', False, f'expected {self.pin["url"]}, found: it could not be '
                                      f'downloaded: {exc}')
            else:
                self.skipped = True
                print(f'::warning::update check U1 to U7 {NOT_DOWNLOADED} ({exc})', flush=True)
                S.R.line('U1', None, f'{NOT_DOWNLOADED} ({self.pin["url"]}): {exc}')
            return False
        return self.line('U1', file_problems(self.old_setup, self.pin),
                         f'{self.old_setup.name} downloaded in {tries} '
                         f'{"try" if tries == 1 else "tries"}: {self.pin["size"]} bytes and '
                         f'SHA-256 {self.pin["sha256"]} wanted')

    def prepare(self):
        """Nothing of either version may be here; the data folder of the present name aside."""
        if not wait_until(lambda: not self.m.found(), CLEAN_LIMIT_S):
            return self.m.found()
        if self.aside.exists():
            return [f'folder {self.aside}, left by a stage that was stopped']
        if self.new_data.exists():
            try:
                retried(lambda: self.new_data.rename(self.aside), 10)
            except OSError:             # the window of S8 may still hold its profile folder
                for pid in S.edge_processes(self.new_data) if S.WINDOWS else ():
                    S.kill_tree(pid)
                retried(lambda: self.new_data.rename(self.aside))
            S.R.note(f'{self.new_data} is {self.aside.name} during this stage')
        self.prepared = True
        return []

    def u2(self):
        there = self.prepare()
        if there:
            S.R.line('U2', False, 'expected a computer without either version, found '
                     + '; '.join(there) + '. Nothing was installed or removed')
            return False
        log, name = self.out / 'install-published.log', self.pin['app_name']
        self.target = self.m.program_folder(name)
        code = self.m.install(self.old_setup, log)
        entries, menu = self.m.entries(), self.m.menu()
        if entries and entries[0].get('folder'):
            self.target = Path(entries[0]['folder'].strip().strip('"'))
        problems = [] if code == 0 else [f'installer exit code: expected 0, found {code}']
        problems += entry_problems(entries, name, self.pin['version'])
        problems += menu_problems(menu, [name], [S.APP_NAME])
        if not self.program.is_file():
            problems.append(f'program: expected {self.program}, found none')
        self.line('U2', problems, f'{self.old_setup.name} installed: exit {code}; uninstall '
                                  f'entries {entries}; Start menu {menu}; program {self.program}')
        if problems:
            S.show_log(log, 30)
        return self.program.is_file()

    def u3(self):
        app, started, _ = self.start('the published program')
        if started is None:
            return self.line('U3', self.not_started(app), 'the published program')
        try:
            _, meta = app.json('GET', '/api/meta')
            version = (meta.get('engine') or {}).get('package')
            problems = [] if version == self.pin['version'] else [
                f'version of the running program: expected {self.pin["version"]!r}, found '
                f'{version!r}']
            run_id, res = S.run_example(app, self.program)
            if run_id is None:
                problems.append(f'a run: expected one, found {res["error"]}')
                text = 'no run'
            else:
                folder = self.runs / run_id
                self.run_files = snapshot(folder)
                problems += [f'the run\'s files: expected {folder / n}, found none'
                             for n in ('summary.json', 'report.html') if n not in self.run_files]
                problems += opened_problems(200, res['final'], self.report_of(app, run_id))
                if not problems:
                    self.run_id = run_id
                text = (f'run {run_id} {"->".join(res["status"])} in {res["seconds"]} s; '
                        f'{len(self.run_files)} files in {folder}')
            self.line('U3', problems, f'the published program reports {version!r}; {text}')
            self.refused_while_running(app)
        finally:
            left = self.quit(app)
        if left:
            self.line('U3', left, 'the published program quits')
        return self.run_id is not None and not left

    def report_of(self, app, run_id):
        status, kind, body = app.request('GET', f'/api/runs/{run_id}/report.html')
        return status, kind, len(body)

    def refused_while_running(self, app):
        log = self.out / 'install-while-published-runs.log'
        before, entries = snapshot(self.target), self.m.entries()
        code = self.m.install(self.installer, log)
        problems = [x for x in (replaced(before, snapshot(self.target)),) if x]
        if problems:
            problems = ['program folder: expected unchanged, found ' + problems[0]]
        if self.m.entries() != entries:
            problems.append(f'uninstall entry: expected {entries}, found {self.m.entries()}')
        if code == 0:
            problems.append('installer exit code: expected other than 0, found 0')
        try:
            status = app.request('GET', '/', timeout=5)[0]
        except OSError as exc:
            status = repr(exc)
        if status != 200:
            problems.append(f'the running program: expected 200 for its page, found {status}')
        self.line('U3b', problems, f'{self.installer.name} while the published program runs: '
                                   f'exit {code}; page {status}')
        S.show_log(log, 12)

    def u4(self):
        log = self.out / 'install-over-published.log'
        code = self.m.install(self.installer, log)
        entries, menu = self.m.entries(), self.m.menu()
        uninstallers = sorted(p.name for p in self.target.glob('unins*.exe'))
        stamped = (S.expected_version(self.program) or {}).get('version')
        problems = [] if code == 0 else [f'installer exit code: expected 0, found {code}']
        problems += entry_problems(entries, S.APP_NAME, self.version, self.target)
        problems += menu_problems(menu, [S.APP_NAME], [self.pin['app_name']])
        if uninstallers != ['unins000.exe']:
            problems.append(f"uninstallers: expected ['unins000.exe'], found {uninstallers}")
        if stamped != self.version:
            problems.append(f'build_info.json of the program: expected {self.version!r}, found '
                            f'{stamped!r}')
        fresh = self.m.program_folder(S.APP_NAME)
        if fresh.exists():
            problems.append(f'folder of a fresh install: expected none, found {fresh}')
        metadata = sorted(p.name for p in (self.target / '_internal').glob('physicroll*-info'))
        self.line('U4', problems, f'{self.installer.name} over it: exit {code}; uninstall entries '
                                  f'{entries}; Start menu {menu}; the program folder stays '
                                  f'{self.target}; package metadata in it: {metadata}')
        S.show_log(log, 30 if problems else 6)
        return self.program.is_file()

    def u5(self):
        app, started, mark = self.start('the new program')
        if started is None:
            return self.line('U5', self.not_started(app), 'the new program')
        try:
            _, meta = app.json('GET', '/api/meta')
            version = (meta.get('engine') or {}).get('package')
            folder = (meta.get('desktop') or {}).get('data_folder_name')
            _, listed = app.json('GET', '/api/runs')
            ids = {r.get('id'): r.get('status') for r in listed.get('runs', [])}
            status, body = app.json('GET', f'/api/runs/{self.run_id}')
            problems = opened_problems(status, body, self.report_of(app, self.run_id))
        finally:
            left = self.quit(app)
        _, text = S.read_log(self.old_data)
        if version != self.version:
            problems.append(f'version of the running program: expected {self.version!r}, found '
                            f'{version!r}')
        if folder != self.old_data.name:
            problems.append(f'data folder the program reports: expected {self.old_data.name!r}, '
                            f'found {folder!r}')
        if ids.get(self.run_id) != 'done':
            problems.append(f'list of runs: expected {self.run_id} done, found {ids}')
        problems += log_problems((text or '')[mark:], self.old_data)
        if self.new_data.exists():
            problems.append(f'data folder of the new name: expected none, found {self.new_data}')
        headline = ((body.get('summary') or {}).get('headline') or {}).get('text')
        self.line('U5', problems + left,
                  f'the new program reports {version!r} and data folder {folder!r}; it lists '
                  f'{ids} and opens {self.run_id}: {headline!r}; {self.new_data} made: '
                  f'{self.new_data.exists()}')
        return True

    def u6(self):
        before, entries = snapshot(self.target), self.m.entries()
        S.while_running(self.program, self.args, self.runs, self.target,
                        self.installer.resolve(), self.out)
        rows = {r['check']: r['result'] for r in S.R.rows if r['check'] in ('I3', 'S7a')}
        problems = [f'{c}: expected PASS, found {rows.get(c, "not reached")}'
                    for c in ('I3', 'S7a') if rows.get(c) != 'PASS']
        diff = replaced(before, snapshot(self.target))
        if diff:
            problems.append('program folder: expected unchanged, found ' + diff)
        if self.m.entries() != entries:
            problems.append(f'uninstall entry: expected {entries}, found {self.m.entries()}')
        self.line('U6', problems, f'installer and uninstaller while the new program runs: {rows}; '
                                  f'{len(before)} program files compared')
        return True

    def u7(self):
        log = self.out / 'uninstall-upgraded.log'
        code = self.m.uninstall(self.target, log)
        # the uninstaller goes on from a copy in the temp folder
        wait_until(lambda: not self.target.exists() and not self.m.entries()
                   and not any(self.m.menu().values()), GONE_LIMIT_S)
        entries, menu = self.m.entries(), self.m.menu()
        problems = [] if code == 0 else [f'uninstaller exit code: expected 0, found {code}']
        if self.target.exists():
            left = sorted(str(p.relative_to(self.target)) for p in self.target.rglob('*'))
            problems.append(f'program folder: expected gone, found {self.target} with '
                            f'{len(left)} entries {left[:20]}')
        if entries:
            problems.append(f'uninstall entries: expected none, found {entries}')
        problems += menu_problems(menu, [], list(menu))
        if self.run_id is None:
            kept = 'no run was made to be kept'
        else:
            folder = self.runs / self.run_id
            missing = sorted(set(self.run_files) - set(snapshot(folder)))
            if missing:
                problems.append(f'the run {self.run_id}: expected its files kept in {folder}, '
                                f'found {missing} missing')
            kept = f'{len(self.run_files) - len(missing)} of {len(self.run_files)} files of ' \
                   f'the run {self.run_id} kept in {folder}'
        self.line('U7', problems, f'uninstaller exit {code}; {kept}')
        S.show_log(log, 40 if problems else 6)

    def cleanup(self):
        """Only after ``prepare`` found a clean computer: what is removed here is the stage's."""
        for folder in (self.old_data, self.new_data):
            for p in (folder / 'logs').glob('*') if (folder / 'logs').is_dir() else ():
                shutil.copy2(p, self.out / f'{folder.name} {p.name}'.replace(' ', '-').lower())
            remove(folder)
        for name in self.m.names:
            remove(self.m.program_folder(name))
        if self.aside.exists():
            retried(lambda: self.aside.rename(self.new_data))
        left = self.m.found()
        self.line('U7b', [f'the computer: expected neither version, found {x}' for x in left],
                  f'the data folder of this stage removed; {self.new_data} as before: '
                  f'{"there" if self.new_data.exists() else "none"}')


# ============================================================================= main
def summary_markdown(pin, version):
    lines = [f'## Update from the published {pin["app_name"]} {pin["version"]} to '
             f'{S.APP_NAME} {version}', '', '| check | result | what was found |', '|---|---|---|']
    lines += [f"| {r['check']} | {r['result']} | "
              + r['text'].replace('|', '/').replace('\n', ' ') + ' |' for r in S.R.rows]
    return '\n'.join(lines) + '\n'


def finish(stage):
    """The report, the job summary and the last line; the exit code."""
    failed = S.R.failed
    (stage.out / 'upgrade-report.json').write_text(json.dumps(
        {'failed': failed, 'not_run': stage.skipped, 'rows': S.R.rows}, indent=2),
        encoding='utf-8')
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as f:
            f.write(summary_markdown(stage.pin, stage.version))
    print('RESULT: ' + ('FAILED ' + ', '.join(failed) if failed else NOT_DOWNLOADED
                        if stage.skipped else 'all asserted checks passed'), flush=True)
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    parser.add_argument('--installer', type=Path, required=True, help='the installer under test')
    parser.add_argument('--version', required=True, help='the version it installs')
    parser.add_argument('--mode', choices=MODES, default='best-effort')
    parser.add_argument('--out', type=Path, default=Path('smoke-out') / 'upgrade')
    args = parser.parse_args(argv)
    if not S.WINDOWS:
        parser.error('this stage installs programs: Windows only')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='band-upgrade-', dir=os.environ.get('RUNNER_TEMP')))
    pin = published()
    print(f'update from the published {pin["app_name"]} {pin["version"]} ({args.mode}); '
          f'temporary folder {work}', flush=True)
    stage = Stage(Machine(), pin, args.installer.resolve(), args.version, args.mode, out, work)
    try:
        stage.run()
        for p in sorted(out.glob('*band-app.log')):
            print(f'----- log file {p.name} -----', flush=True)
            print(p.read_text(encoding='utf-8', errors='replace'), flush=True)
        return finish(stage)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
