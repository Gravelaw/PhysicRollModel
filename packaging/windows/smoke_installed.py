"""Smoke test of the frozen band app (SPEC28 packages 1 and 7), standard library only.

    python packaging/windows/smoke_installed.py --installer physicroll-setup-X.exe
    python packaging/windows/smoke_installed.py --program dist/BandScreening/BandScreening

With ``--installer`` (Windows) the installer is run silently for the current user into a
temporary folder, the installed program is tested and then uninstalled silently. With
``--program`` an already built or installed program is tested (the local check on Linux; no
install, uninstall or Edge there). Every check prints one numbered line that says what it found;
the asserted checks (S1 to S7, S9 to S11, plus the installer's own steps) fail the script; the
Edge trial (S8) and the last port (S10b) are recorded only and never do.

  S1  starts with --window none --port <free> --runs-dir <temp>; GET / within 15 s; start time
  S2  /api/meta: engine.package is the stamped version; the eleven worked examples are offered;
      meta.desktop is present
  S3  one worked example (example_setup_check, quick) through the app's HTTP interface: done
      within 10 minutes; summary.json written; report.html served; the engine's process pool
      really ran in child processes of the program (at least two at one time, and at least two
      that used CPU time), and the log has no "process pool failed" warning
  S4  no console window: the PE header names the Windows GUI subsystem (Windows only)
  S5  POST /api/quit: the program exits within 15 s; 10 s later no process of it is left
  S6  the log file under the data folder holds the start line and no traceback
  S1b a start without --runs-dir creates the default runs folder <data>/runs
  I3  a re-install while the program runs stops cleanly: program folder unchanged, the program
      still answers (band-app.iss AppMutex); the installer's exit code and log are printed
  S7a the same for an uninstall while the program runs; the uninstall entry stays
  S7  after the silent uninstall the program folder is gone and the runs folder is kept; the
      processes running from the program folder before, the exit code and the log are printed
  S8  (recorded) the Edge trial: --window edge; Edge found; its window process alive; the page
      served to it; after the Edge process tree is ended, the app stops by itself
  S9  quit during a run: the program exits within 5 s (package 1 measured 5.5 s), no process
      of it is left 10 s later (its pool workers are ended), and the next start lists the run
      as interrupted
  S9b the program killed during a run (only the program, not its process tree): 10 s later no
      process of it is left, its pool workers ended by its job object (asserted on Windows;
      recorded elsewhere, where there is no job object)
  S10 a second start on the same data folder: it ends by itself (exit code 0) after finding the
      first one; one process of the program; the lock file names the first (its process id
      and port); the log says "already running at <the first's address>"; the first answers
  S10b (recorded) two starts without --port, one after the other: the second takes the port of
      the first again (settings.json "last_port", SPEC28 7.5)
  S11 (with --update-installer) an installer of a higher AppVersion run over the installed
      program, silently and without /DIR: exit code 0; the same program folder (one
      uninstaller); the uninstall entry shows the new version; the data folder kept; the
      program starts and lists the run made in S3 as done

``--data-home DIR`` points the program's data folder at DIR (sets LOCALAPPDATA on Windows,
XDG_DATA_HOME elsewhere, for the program only); without it the real one is used. ``--out DIR``
receives the copied log files and ``smoke-report.json``. On GitHub Actions the measured numbers
are also written to the job summary.
"""
import argparse
import base64
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time

APP_NAME = 'PhysicRoll'                 # these four as physicroll.app_name (tested)
OLD_APP_NAME = 'Band Screening'         # up to 0.3.0rc1
POSIX_DATA_NAME = 'physicroll'
OLD_POSIX_DATA_NAME = 'band-screening'
EXE_NAME = 'BandScreening'
APP_ID = '{2A96F7EC-F5DD-41F2-96A9-5B99410DE9DA}'   # band-app.iss AppId (tested)
WORKED_EXAMPLES = ('example_battery_foil', 'example_lengthwise_bands',
                   'example_thin_gauge_chatter', 'example_bearing_order',
                   'example_realistic_header', 'example_mill_data', 'example_setup_check',
                   'example_along_coil', 'example_setup_forces', 'example_recipe',
                   'example_machine_today')     # SPEC30 package 13: eleven
RUN_EXAMPLE = 'example_setup_check'
TOKEN_RE = re.compile(r'name="band-app-token" content="([^"]+)"')
START_LIMIT_S = 15
RUN_LIMIT_S = 600
QUIT_LIMIT_S = 15
LEFT_AFTER_S = 10
EDGE_GRACE_S = 10                       # physicroll.band_desktop.EDGE_GRACE_S (tested)
WORKED_CPU_S = 0.5                      # a pool child that used this much CPU computed something
WINDOWS = sys.platform == 'win32'


# ============================================================================= report
class Report:
    def __init__(self):
        self.rows, self.failed, self.facts = [], [], {}

    def line(self, check, ok, text):
        """ok: True (pass), False (fail), None (recorded only)."""
        word = {True: 'PASS', False: 'FAIL', None: 'INFO'}[ok]
        print(f'{check:<4} {word}  {text}', flush=True)
        self.rows.append({'check': check, 'result': word, 'text': text})
        if ok is False:
            self.failed.append(check)

    def note(self, text):
        print(f'     {text}', flush=True)

    def fact(self, key, value):
        self.facts[key] = value


R = Report()


# ============================================================================= helpers
def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def folder_size(path):
    total, count = 0, 0
    for p in Path(path).rglob('*'):
        if p.is_file():
            total += p.stat().st_size
            count += 1
    return total, count


def mb(n):
    return f'{n / 1e6:.1f} MB'


LOCK_NAME = 'app.lock'                   # physicroll.band_desktop.LOCK_NAME (tested)
LOCK_LINE_BYTES = 1024                  # physicroll.band_desktop.LOCK_LINE_BYTES (tested)
QUIT_IN_RUN_LIMIT_S = 5                 # SPEC28 7.6: a quit during a run (A7: 5.5 s before)


def lock_line(data):
    """The JSON line of the program's lock file (a dict, or None)."""
    try:
        # unbuffered: a buffered read asks for more than the line, and Windows refuses a read
        # whose range touches the byte the program has locked
        with open(Path(data) / LOCK_NAME, 'rb', buffering=0) as f:
            got = json.loads(f.read(LOCK_LINE_BYTES).decode('utf-8').strip() or 'null')
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return got if isinstance(got, dict) else None


def settings_of(data):
    try:
        return json.loads((Path(data) / 'settings.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def data_folder(data_home):
    """The folder the program will use: that of its earlier name where it exists and the new one
    holds no runs (``physicroll.band_desktop.data_folder``, tested against it)."""
    if WINDOWS:
        base = data_home or os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local'
        new, old = Path(base) / APP_NAME, Path(base) / OLD_APP_NAME
    else:
        base = data_home or os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share'
        new, old = Path(base) / POSIX_DATA_NAME, Path(base) / OLD_POSIX_DATA_NAME
    try:
        has_runs = any(p.is_dir() for p in (new / 'runs').iterdir())
    except OSError:
        has_runs = False
    return old if old.is_dir() and not has_runs else new


def child_env(data_home):
    env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
    if data_home:
        env['LOCALAPPDATA' if WINDOWS else 'XDG_DATA_HOME'] = str(data_home)
    return env


class App:
    """One start of the program and its HTTP interface."""

    def __init__(self, program, args, env, out, data=None):
        """``data``: the data folder; given, no --port is passed and the port is read from the
        program's lock file once it is written (SPEC28 7.5)."""
        self.data = data
        self.port = None if data is not None else free_port()
        label = self.port if self.port is not None else f'auto-{time.time_ns()}'
        self.console = open(Path(out) / f'console-{label}.txt', 'w', encoding='utf-8')
        self.t0 = time.monotonic()
        port_args = ['--port', str(self.port)] if self.port is not None else []
        self.proc = subprocess.Popen([str(program)] + port_args + list(args),
                                     env=env, cwd=tempfile.gettempdir(),
                                     stdin=subprocess.DEVNULL, stdout=self.console,
                                     stderr=subprocess.STDOUT)
        self.token = None

    def request(self, method, path, body=None, timeout=60):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=timeout)
        try:
            headers = {}
            data = None
            if self.token:
                headers['X-Band-App-Token'] = self.token
            if body is not None:
                data = json.dumps(body).encode()
                headers['Content-Type'] = 'application/json'
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            return resp.status, resp.getheader('Content-Type', ''), resp.read()
        finally:
            conn.close()

    def json(self, method, path, body=None):
        status, _, payload = self.request(method, path, body)
        return status, json.loads(payload.decode('utf-8'))

    def wait_page(self, limit):
        """Seconds until GET / answered 200 (None if not within ``limit``)."""
        while time.monotonic() - self.t0 < limit:
            if self.proc.poll() is not None:
                return None
            if self.port is None:
                line = lock_line(self.data) or {}
                if line.get('pid') == self.proc.pid and line.get('port'):
                    self.port = line['port']
                else:
                    time.sleep(0.05)
                    continue
            try:
                status, _, page = self.request('GET', '/', timeout=2)
            except OSError:
                time.sleep(0.05)
                continue
            if status == 200:
                m = TOKEN_RE.search(page.decode('utf-8', 'replace'))
                self.token = m.group(1) if m else None
                return time.monotonic() - self.t0
            time.sleep(0.05)
        return None

    def quit(self):
        try:
            return self.json('POST', '/api/quit', {})
        except (OSError, ValueError) as exc:
            return None, repr(exc)

    def wait_exit(self, limit):
        try:
            return self.proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            return None

    def kill(self):
        if self.proc.poll() is None:
            kill_tree(self.proc.pid)
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        self.console.close()


# ============================================================================= processes
def processes(name=None):
    """{pid: {ppid, name, exe, cmd, cpu_s}} of every process (Linux: /proc; Windows: through
    PowerShell ``Get-CimInstance Win32_Process``, only those named ``name`` when given)."""
    out = {}
    if WINDOWS:
        where = " -Filter \"Name='%s'\"" % name if name else ''
        ps = ("Get-CimInstance Win32_Process%s | Select-Object ProcessId,"
              "ParentProcessId,Name,ExecutablePath,CommandLine,KernelModeTime,UserModeTime | "
              "ConvertTo-Json -Compress" % where)
        encoded = base64.b64encode(ps.encode('utf-16-le')).decode('ascii')   # no quoting issues
        r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-EncodedCommand',
                            encoded], capture_output=True, text=True, timeout=60)
        text = r.stdout.strip()
        items = json.loads(text) if text else []
        for p in items if isinstance(items, list) else [items]:
            out[int(p['ProcessId'])] = {
                'ppid': int(p['ParentProcessId']), 'name': p['Name'],
                'exe': p.get('ExecutablePath') or '', 'cmd': p.get('CommandLine') or '',
                'cpu_s': (int(p.get('KernelModeTime') or 0)
                          + int(p.get('UserModeTime') or 0)) / 1e7}
        return out
    tick = os.sysconf('SC_CLK_TCK')
    for d in Path('/proc').iterdir():
        if not d.name.isdigit():
            continue
        try:
            stat = (d / 'stat').read_text()
            cmd = (d / 'cmdline').read_bytes().replace(b'\0', b' ').decode('utf-8', 'replace')
            try:
                exe = os.readlink(d / 'exe')
            except OSError:
                exe = ''
        except OSError:
            continue
        rest = stat[stat.rindex(')') + 2:].split()
        out[int(d.name)] = {'ppid': int(rest[1]), 'name': stat[stat.index('(') + 1:
                                                                stat.rindex(')')],
                            'exe': exe, 'cmd': cmd.strip(),
                            'cpu_s': (int(rest[11]) + int(rest[12])) / tick}
    return out


def descendants(table, root):
    kids, frontier = set(), {root}
    while frontier:
        frontier = {p for p, i in table.items() if i['ppid'] in frontier and p not in kids}
        kids |= frontier
    return kids


def same_program(info, program):
    exe = info['exe']
    if exe:
        try:
            return os.path.normcase(os.path.realpath(exe)) == os.path.normcase(
                os.path.realpath(program))
        except OSError:
            return False
    return info['name'].lower() == Path(program).name.lower()


def program_processes(program):
    return {p: i for p, i in processes(Path(program).name).items() if same_program(i, program)}


def processes_in(folder):
    """The processes whose program file lies in ``folder`` (any name)."""
    root = os.path.normcase(os.path.realpath(folder)) + os.sep
    out = {}
    for pid, info in processes().items():
        if info['exe']:
            try:
                exe = os.path.normcase(os.path.realpath(info['exe']))
            except OSError:
                continue
            if exe.startswith(root):
                out[pid] = info
    return out


def kill_tree(pid):
    if WINDOWS:
        subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True)
        return
    table = processes('')
    for p in sorted(descendants(table, pid)) + [pid]:
        try:
            os.kill(p, 9)
        except OSError:
            pass


def kill_program(program):
    for pid in program_processes(program):
        kill_tree(pid)


def is_helper(info):
    """The resource tracker multiprocessing starts on POSIX (not a pool worker)."""
    return 'resource_tracker' in info['cmd']


# ============================================================================= checks
def pe_subsystem(path):
    data = Path(path).read_bytes()[:4096]
    if data[:2] != b'MZ':
        return None
    e = int.from_bytes(data[0x3C:0x40], 'little')
    if data[e:e + 4] != b'PE\0\0':
        return None
    opt = e + 24
    return int.from_bytes(data[opt + 68:opt + 70], 'little')


def read_log(data):
    path = data / 'logs' / 'band-app.log'
    try:
        return path, path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return path, None


def expected_version(program):
    info = Path(program).parent / '_internal' / 'build_info.json'
    try:
        return json.loads(info.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def run_example(app, program, report_pool=True):
    """S3: the worked example through the HTTP interface, with the processes sampled."""
    st, meta = app.json('GET', '/api/meta')
    p = next(x for x in meta['presets'] if x['id'] == RUN_EXAMPLE)
    answers = dict(p['answers'], way_in=p.get('way_in') or 'causes')
    st, out = app.json('POST', '/api/runs', {'preset': RUN_EXAMPLE, 'answers': answers,
                                             'profile': 'quick'})
    if st != 202:
        return None, {'error': f'POST /api/runs answered {st}: {out}'}
    run_id = out['id']
    seen, peak, statuses = {}, 0, []
    t0 = time.monotonic()
    last_sample = 0.0
    while time.monotonic() - t0 < RUN_LIMIT_S:
        st, out = app.json('GET', f'/api/runs/{run_id}')
        status = out['run']['status']
        if not statuses or statuses[-1] != status:
            statuses.append(status)
        if time.monotonic() - last_sample > (1.0 if WINDOWS else 0.25):
            last_sample = time.monotonic()
            table = processes(Path(program).name)
            kids = [k for k in descendants(table, app.proc.pid) if not is_helper(table[k])]
            peak = max(peak, len(kids))
            for k in kids:
                rec = seen.setdefault(k, {'first_s': round(last_sample - t0, 1),
                                          'cmd': table[k]['cmd'][:160], 'cpu_s': 0.0})
                rec['last_s'] = round(last_sample - t0, 1)
                rec['cpu_s'] = max(rec['cpu_s'], table[k]['cpu_s'])
        if status not in ('queued', 'running'):
            break
        time.sleep(0.25)
    return run_id, {'status': statuses, 'final': out, 'children': seen, 'peak': peak,
                    'seconds': round(time.monotonic() - t0, 1)}


def main_checks(program, args, data, runs, out):
    """S1 to S6 on one start; returns True when the program was left stopped."""
    env = child_env(args.data_home)
    stamped = expected_version(program)
    app = App(program, ['--window', 'none', '--runs-dir', str(runs)], env, out)
    started = app.wait_page(START_LIMIT_S)
    if started is None:
        R.line('S1', False, f'GET / did not answer within {START_LIMIT_S} s (exit code '
                            f'{app.proc.poll()})')
        app.kill()
        return None
    R.line('S1', True, f'started, front page answered after {started:.2f} s on port '
                       f'{app.port}, pid {app.proc.pid}; session token found: '
                       f'{app.token is not None}')
    R.fact('start_s', round(started, 2))

    st, meta = app.json('GET', '/api/meta')
    offered = sorted(x['id'] for x in meta.get('presets', []) if x.get('kind') == 'example')
    want = stamped['version'] if stamped else None
    got = meta.get('engine', {}).get('package')
    ok = (st == 200 and meta.get('worked_examples_available') is True
          and offered == sorted(WORKED_EXAMPLES) and (want is None or got == want)
          and isinstance(meta.get('desktop'), dict))
    R.line('S2', ok, f'meta {st}; engine.package {got!r} (stamped {want!r}); worked examples '
                     f'offered {len(offered)} of {len(WORKED_EXAMPLES)}'
                     + (f', missing {sorted(set(WORKED_EXAMPLES) - set(offered))}'
                        if offered != sorted(WORKED_EXAMPLES) else '')
                     + f'; meta.desktop {meta.get("desktop")}')
    R.fact('engine_package', got)

    run_id, res = run_example(app, program)
    if run_id is None:
        R.line('S3', False, res['error'])
    else:
        final = res['final']
        status = final['run']['status']
        summary_ok = 'summary' in final and (runs / run_id / 'summary.json').is_file()
        rs, rtype, rbody = app.request('GET', f'/api/runs/{run_id}/report.html')
        worked = {k: v for k, v in res['children'].items() if v['cpu_s'] >= WORKED_CPU_S}
        _, log_text = read_log(data)
        fell_back = 'process pool failed' in (log_text or '')
        ok = (status == 'done' and summary_ok and rs == 200 and 'text/html' in rtype
              and res['peak'] >= 2 and len(worked) >= 2 and not fell_back)
        R.line('S3', ok, f'run {run_id} {"->".join(res["status"])} in {res["seconds"]} s '
                         f'(engine elapsed {final["run"].get("elapsed_s")} s); summary.json '
                         f'{"present" if summary_ok else "MISSING"}; report.html {rs} '
                         f'{rtype} {len(rbody)} bytes; pool: {len(res["children"])} child '
                         f'processes seen, at most {res["peak"]} at one time, {len(worked)} '
                         f'used at least {WORKED_CPU_S} s CPU; "process pool failed" in the '
                         f'log: {fell_back}')
        if final['run'].get('error'):
            R.note(f'run error: {final["run"]["error"]}')
        for pid, c in sorted(res['children'].items()):
            R.note(f'child pid {pid}: seen {c["first_s"]}..{c.get("last_s")} s, CPU '
                   f'{c["cpu_s"]:.1f} s, {c["cmd"]}')
        R.fact('run_s', res['seconds'])
        R.fact('pool_children_seen', len(res['children']))
        R.fact('pool_children_peak', res['peak'])
        R.fact('pool_children_worked', len(worked))

    st, body = app.quit()
    code = app.wait_exit(QUIT_LIMIT_S)
    time.sleep(LEFT_AFTER_S)
    left = program_processes(program) if code is not None else {}
    R.line('S5', st == 200 and code is not None and not left,
           f'POST /api/quit answered {st} {body}; exit code {code}'
           + ('' if code is not None else f' (still running after {QUIT_LIMIT_S} s)')
           + f'; processes of the program {LEFT_AFTER_S} s later: {len(left)}')
    app.kill()

    path, text = read_log(data)
    if text is None:
        R.line('S6', False, f'no log file at {path}')
    else:
        start_line = ' started: address http://127.0.0.1:%d/' % app.port in text
        trace = 'Traceback' in text
        R.line('S6', start_line and not trace, f'log {path}: {len(text)} characters; start '
                                               f'line: {start_line}; traceback: {trace}')
    return run_id


def default_runs_check(program, args, data, out):
    app = App(program, ['--window', 'none'], child_env(args.data_home), out)
    started = app.wait_page(START_LIMIT_S)
    st, _ = app.quit() if started is not None else (None, None)
    app.wait_exit(QUIT_LIMIT_S)
    app.kill()
    runs = data / 'runs'
    R.line('S1b', started is not None and runs.is_dir(),
           f'start without --runs-dir: answered {started is not None}, quit {st}; default '
           f'runs folder {runs} exists: {runs.is_dir()}')


def quit_during_run(program, args, runs, data, out):
    """S9: quit while the worked example runs in its pool; then no process of the program may
    be left, and the next start lists the run as interrupted."""
    app = App(program, ['--window', 'none', '--runs-dir', str(runs)], child_env(args.data_home),
              out)
    if app.wait_page(START_LIMIT_S) is None:
        R.line('S9', False, 'the program did not start')
        app.kill()
        return
    _, before = read_log(data)
    mark = len(before or '')
    st, meta = app.json('GET', '/api/meta')
    p = next(x for x in meta['presets'] if x['id'] == RUN_EXAMPLE)
    answers = dict(p['answers'], way_in=p.get('way_in') or 'causes')
    st, started = app.json('POST', '/api/runs', {'preset': RUN_EXAMPLE, 'profile': 'quick',
                                                 'answers': answers})
    run_id = started.get('id')
    t0, kids = time.monotonic(), []
    while time.monotonic() - t0 < 90:
        table = processes(Path(program).name)
        kids = [k for k in descendants(table, app.proc.pid) if not is_helper(table[k])]
        if len(kids) >= 2:
            break
        time.sleep(0.5)
    t_quit = time.monotonic()
    st, body = app.quit()
    code = app.wait_exit(QUIT_LIMIT_S)
    exit_s = time.monotonic() - t_quit
    t_exit = time.monotonic()
    left_at = {}
    for wait in (1, 3, LEFT_AFTER_S):       # seconds after the program exited
        time.sleep(max(0.0, t_exit + wait - time.monotonic()))
        left_at[wait] = sorted(program_processes(program))
    _, text = read_log(data)
    ended = re.findall(r'a run was still in progress: [^\n]*', (text or '')[mark:])
    app.kill()
    # the next start shows the run as interrupted
    again = App(program, ['--window', 'none', '--runs-dir', str(runs)],
                child_env(args.data_home), out)
    shown = None
    if again.wait_page(START_LIMIT_S) is not None:
        stx, listed = again.json('GET', '/api/runs')
        run = next((r for r in listed.get('runs', []) if r.get('id') == run_id), None)
        shown = run and (run.get('status'), (run.get('error') or {}).get('text'))
        again.quit()
        again.wait_exit(QUIT_LIMIT_S)
    again.kill()
    left = left_at[LEFT_AFTER_S]
    ok = (st == 200 and code is not None and exit_s <= QUIT_IN_RUN_LIMIT_S and len(kids) >= 2
          and not left and shown is not None and shown[0] == 'interrupted')
    R.line('S9', ok, f'quit during a run ({len(kids)} pool children running): quit {st} {body}; '
                     f'program exit code {code} after {exit_s:.1f} s; processes of the program '
                     f'left after its exit: '
                     + ', '.join(f'{w} s: {len(v)}' + (f' {v}' if v else '')
                                 for w, v in left_at.items())
                     + f'; log: {ended[-1] if ended else "(no line)"}; next start lists the '
                       f'run as: {shown}')
    R.fact('quit_during_run_left', len(left))
    R.fact('quit_during_run_exit_s', round(exit_s, 1))
    kill_program(program)


def killed_during_run(program, args, runs, data, out):
    """S9b: the program is killed (not its process tree) while its pool computes: on Windows
    its job object ends the workers with it (SPEC28 7.6)."""
    app = App(program, ['--window', 'none', '--runs-dir', str(runs)], child_env(args.data_home),
              out)
    if app.wait_page(START_LIMIT_S) is None:
        R.line('S9b', False, 'the program did not start')
        app.kill()
        return
    _, log_text = read_log(data)
    joined = 'the pool workers end with the program (job object)' in (log_text or '')
    st, meta = app.json('GET', '/api/meta')
    p = next(x for x in meta['presets'] if x['id'] == RUN_EXAMPLE)
    answers = dict(p['answers'], way_in=p.get('way_in') or 'causes')
    app.json('POST', '/api/runs', {'preset': RUN_EXAMPLE, 'profile': 'quick',
                                   'answers': answers})
    t0, kids = time.monotonic(), []
    while time.monotonic() - t0 < 90:
        table = processes(Path(program).name)
        kids = [k for k in descendants(table, app.proc.pid) if not is_helper(table[k])]
        if len(kids) >= 2:
            break
        time.sleep(0.5)
    if WINDOWS:
        r = subprocess.run(['taskkill', '/PID', str(app.proc.pid), '/F'], capture_output=True,
                           text=True)
        how = f'taskkill /F (no /T) exit {r.returncode}'
    else:
        os.kill(app.proc.pid, 9)
        how = 'SIGKILL'
    code = app.wait_exit(QUIT_LIMIT_S)
    time.sleep(LEFT_AFTER_S)
    left = sorted(set(program_processes(program)) - {app.proc.pid})
    ok = len(kids) >= 2 and code is not None and not left
    R.line('S9b', ok if WINDOWS else None,
           f'program killed during a run ({len(kids)} pool children running; {how}); exit code '
           f'{code}; job object joined (log): {joined}; processes of the program left '
           f'{LEFT_AFTER_S} s later: {len(left)}' + (f' {left}' if left else ''))
    R.fact('killed_during_run_left', len(left))
    app.kill()
    kill_program(program)
    t0 = time.monotonic()                # without a job object (not Windows) they were left
    while program_processes(program) and time.monotonic() - t0 < 20:
        time.sleep(0.25)


def second_start(program, args, runs, data, out):
    """S10: a second start finds the first and ends; S10b: the last port is taken again."""
    env = child_env(args.data_home)
    first = App(program, ['--window', 'none', '--runs-dir', str(runs)], env, out)
    if first.wait_page(START_LIMIT_S) is None:
        R.line('S10', False, 'the first start did not answer')
        first.kill()
        return
    _, before = read_log(data)
    mark = len(before or '')
    line = lock_line(data)
    earlier = set(program_processes(program)) - {first.proc.pid}   # none expected
    second = App(program, ['--window', 'none', '--runs-dir', str(runs)], env, out)
    t0 = time.monotonic()
    code = second.wait_exit(40)
    took = time.monotonic() - t0
    procs = {p: i for p, i in program_processes(program).items()
             if not is_helper(i) and p not in earlier}
    answers = first.request('GET', '/', timeout=5)[0] == 200
    _, text = read_log(data)
    said = f'already running at http://127.0.0.1:{first.port}/' in (text or '')[mark:]
    after = lock_line(data)
    ok = (code == 0 and sorted(procs) == [first.proc.pid] and answers and said
          and line == after and (line or {}).get('pid') == first.proc.pid
          and (line or {}).get('port') == first.port)
    R.line('S10', ok, f'second start: exit code {code} after {took:.1f} s; processes of the '
                      f'program: {len(procs)} (the first is pid {first.proc.pid}); the first '
                      f'answers: {answers}; lock line {line} (unchanged: {line == after}); log '
                      f'"already running at" the first: {said}'
                      + (f'; left from before, not counted: {sorted(earlier)}' if earlier else ''))
    second.kill()
    first.quit()
    first.wait_exit(QUIT_LIMIT_S)
    first.kill()
    kill_program(program)
    ports = []
    for _ in range(2):                  # SPEC28 7.5: started without --port, one after the other
        app = App(program, ['--window', 'none', '--runs-dir', str(runs)], env, out, data=data)
        if app.wait_page(START_LIMIT_S) is not None:
            ports.append(app.port)
            app.quit()
        app.wait_exit(QUIT_LIMIT_S)
        app.kill()
    kill_program(program)
    R.line('S10b', None, f'two starts without --port: ports {ports}; the same port again: '
                         f'{len(ports) == 2 and ports[0] == ports[1]}; settings.json '
                         f'{settings_of(data)}')


EDGE_STARTED = re.compile(r'window: Edge app window started, pid (\d+), path (.*)')
EDGE_CMD = re.compile(r'window: Edge command line: (.*)')
PAGE_SERVED = re.compile(r'page served \((.*)\)$')


def edge_processes(data):
    """msedge.exe processes started with this program's own Edge profile."""
    profile = str(data / 'edge-profile').lower()
    return {pid: i for pid, i in processes('msedge.exe').items()
            if profile in i['cmd'].lower()}


def edge_policies():
    """The Edge policies set on this computer (registry), as text."""
    try:
        import winreg
    except ImportError:
        return 'not Windows'
    found = []
    for hive, label in ((winreg.HKEY_LOCAL_MACHINE, 'HKLM'), (winreg.HKEY_CURRENT_USER, 'HKCU')):
        try:
            with winreg.OpenKey(hive, r'SOFTWARE\Policies\Microsoft\Edge') as k:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(k, i)
                    except OSError:
                        break
                    found.append(f'{label} {name}={value}')
                    i += 1
        except OSError:
            continue
    return '; '.join(found) or 'none'


def edge_trial(program, args, runs, data, out):
    """S8 (recorded only): the Edge app window."""
    if not WINDOWS:
        R.line('S8', None, 'Edge trial: not on Windows; not tried')
        return
    _, before = read_log(data)
    mark = len(before or '')
    app = App(program, ['--window', 'edge', '--runs-dir', str(runs)], child_env(args.data_home),
              out)
    started = app.wait_page(START_LIMIT_S)
    path = edge_pid = cmd = None
    served, samples = [], []
    t0 = time.monotonic()
    while started is not None and time.monotonic() - t0 < 60:
        _, text = read_log(data)
        lines = (text or '')[mark:].splitlines()
        for line in lines:
            m = EDGE_STARTED.search(line)
            if m:
                edge_pid, path = int(m.group(1)), m.group(2)
            m = EDGE_CMD.search(line)
            if m:
                cmd = m.group(1)
        served = [PAGE_SERVED.search(x).group(1) for x in lines if PAGE_SERVED.search(x)]
        if any('Edge not found' in x for x in lines):
            break
        if edge_pid:
            procs = edge_processes(data)
            samples.append((round(time.monotonic() - t0, 1), edge_pid in procs, len(procs)))
            if any('Edg/' in s for s in served) and time.monotonic() - t0 > 10:
                break
        time.sleep(1)
    procs = edge_processes(data) if edge_pid else {}
    R.note(f'Edge path: {path}; command line as started: {cmd}')
    R.note(f'Edge launcher pid {edge_pid} alive / own-profile msedge processes, by second: '
           + ', '.join(f'{s}s {a}/{n}' for s, a, n in samples[:30]))
    R.note(f'own-profile msedge processes now: {len(procs)}; their parents: '
           f'{sorted({i["ppid"] for i in procs.values()})} (the app is {app.proc.pid})')
    R.note('pages served since this start (User-Agent): ' + (' | '.join(served) or 'none'))
    R.note('Edge policies on this computer: ' + edge_policies())
    first_run = sorted(p.name for p in (data / 'edge-profile').glob('First Run*')) \
        if (data / 'edge-profile').is_dir() else []
    R.note(f'Edge profile folder: {(data / "edge-profile").is_dir()}; first-run marker files: '
           f'{first_run or "none"}')
    alive = bool(edge_pid) and edge_pid in procs
    if edge_pid:
        kill_tree(edge_pid)
        for pid in procs:                       # a hand-over process outside the launcher tree
            kill_tree(pid)
    code = app.wait_exit(EDGE_GRACE_S + 20) if edge_pid else None
    stopped = code is not None
    if not stopped:
        app.quit()
        app.wait_exit(QUIT_LIMIT_S)
    app.kill()
    to_edge = any('Edg/' in s for s in served)
    R.line('S8', None, f'Edge trial: app started {started is not None}; msedge.exe found: '
                       f'{bool(path)}; launcher pid {edge_pid} alive at the end of the wait: '
                       f'{alive}; page served to Edge: {to_edge}; after the Edge processes '
                       f'were ended the app stopped by itself: {stopped} (exit code {code}, '
                       f'grace {EDGE_GRACE_S} s)')
    R.fact('edge', {'found': bool(path), 'alive': alive, 'served': to_edge,
                    'app_stopped': stopped})
    kill_program(program)


def while_running(program, args, runs, target, installer, out):
    """I3 and S7a: a re-install and an uninstall tried while the program runs must stop
    cleanly (the AppMutex of band-app.iss): exit code other than 0, the program folder and the
    uninstall entry as they were, the program still answering."""
    app = App(program, ['--window', 'none', '--runs-dir', str(runs)], child_env(args.data_home),
              out)
    if app.wait_page(START_LIMIT_S) is None:
        R.line('S7a', False, 'the program did not start')
        app.kill()
        return
    files_before = sorted(str(p.relative_to(target)) for p in Path(target).rglob('*'))
    r = subprocess.run([str(installer), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/CURRENTUSER',
                        '/NORESTART', '/SP-', f'/DIR={target}',
                        f'/LOG={out / "reinstall-while-running.log"}'],
                       capture_output=True, timeout=300)
    answers = app.request('GET', '/', timeout=5)[0] == 200
    same = sorted(str(p.relative_to(target)) for p in Path(target).rglob('*')) == files_before
    R.line('I3', answers and same,
           f'install over the running program: installer exit {r.returncode}; program still '
           f'answers: {answers}; program folder unchanged: {same}')
    show_log(out / 'reinstall-while-running.log', 12)
    r = subprocess.run([str(Path(target) / 'unins000.exe'), '/VERYSILENT', '/SUPPRESSMSGBOXES',
                        '/NORESTART', f'/LOG={out / "uninstall-while-running.log"}'],
                       capture_output=True, timeout=300)
    time.sleep(5)                         # the uninstaller goes on from a copy in the temp folder
    answers = app.request('GET', '/', timeout=5)[0] == 200
    after = sorted(str(p.relative_to(target)) for p in Path(target).rglob('*')) \
        if Path(target).exists() else []
    same = after == files_before
    key = uninstall_key()
    R.line('S7a', answers and same and key is not None,
           f'uninstall while the program runs: uninstaller exit {r.returncode}; program still '
           f'answers: {answers}; program folder unchanged: {same}'
           + ('' if same else f' (now {len(after)} of {len(files_before)} entries)')
           + f'; uninstall entry still there: {key is not None}')
    show_log(out / 'uninstall-while-running.log', 12)
    app.quit()
    app.wait_exit(QUIT_LIMIT_S)
    app.kill()
    kill_program(program)


def show_log(path, lines):
    try:
        text = Path(path).read_text(encoding='utf-8-sig', errors='replace').splitlines()
    except OSError:
        R.note(f'{Path(path).name}: not written')
        return
    R.note(f'{Path(path).name}, last {min(lines, len(text))} of {len(text)} lines:')
    for line in text[-lines:]:
        R.note('  ' + line)


# ============================================================================= install
def install(installer, target, out):
    size = Path(installer).stat().st_size
    R.fact('installer_bytes', size)
    t0 = time.monotonic()
    r = subprocess.run([str(installer), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/CURRENTUSER',
                        '/NORESTART', '/SP-', f'/DIR={target}',
                        f'/LOG={Path(out) / "install.log"}'],
                       capture_output=True, text=True, timeout=600)
    exe = Path(target) / (EXE_NAME + '.exe')
    ok = r.returncode == 0 and exe.is_file()
    total, count = folder_size(target) if Path(target).is_dir() else (0, 0)
    R.fact('installed_bytes', total)
    R.line('I1', ok, f'installer {Path(installer).name} {mb(size)}; silent per-user install to '
                     f'{target}: exit {r.returncode} in {time.monotonic() - t0:.1f} s; program '
                     f'{"found" if exe.is_file() else "MISSING"}; folder {mb(total)} in {count} '
                     f'files')
    menu = Path(os.environ.get('APPDATA', '')) / 'Microsoft' / 'Windows' / 'Start Menu' / \
        'Programs'
    lnk, old_lnk = menu / f'{APP_NAME}.lnk', menu / f'{OLD_APP_NAME}.lnk'
    key = uninstall_key()
    R.line('I2', None, f'Start menu entry {lnk}: {lnk.is_file()}; entry of the earlier '
                       f'name left: {old_lnk.is_file()}; uninstall entry in the '
                       f'current user\'s registry: {key}')
    return exe if ok else None


def uninstall_key(value='DisplayName'):
    try:
        import winreg
        path = (r'Software\Microsoft\Windows\CurrentVersion\Uninstall' + '\\' + APP_ID
                + '_is1')
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValueEx(k, value)[0]
    except OSError:
        return None


def update_install(update, target, program, args, runs, run_id, data, out):
    """S11: install a higher AppVersion over the installed program (SPEC28 7, the update path):
    the program folder is the same, the runs and the data folder stay, the run made in S3 is
    listed."""
    before_version = uninstall_key('DisplayVersion')
    data_before = sorted(str(p.relative_to(data)) for p in data.rglob('*')
                         if 'edge-profile' not in p.parts) if data.is_dir() else []
    settings_before = settings_of(data)
    t0 = time.monotonic()
    r = subprocess.run([str(update), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/CURRENTUSER',
                        '/NORESTART', '/SP-', f'/LOG={Path(out) / "update.log"}'],
                       capture_output=True, timeout=600)
    took = time.monotonic() - t0
    after_version = uninstall_key('DisplayVersion')
    uninstallers = sorted(p.name for p in Path(target).glob('unins*.exe'))
    exe_ok = Path(program).is_file()
    data_after = sorted(str(p.relative_to(data)) for p in data.rglob('*')
                        if 'edge-profile' not in p.parts) if data.is_dir() else []
    kept = set(data_before) <= set(data_after) and settings_of(data) == settings_before
    listed = None
    app = App(program, ['--window', 'none', '--runs-dir', str(runs)], child_env(args.data_home),
              out)
    if app.wait_page(START_LIMIT_S) is not None:
        st, out_runs = app.json('GET', '/api/runs')
        run = next((x for x in out_runs.get('runs', []) if x.get('id') == run_id), None)
        listed = run and run.get('status')
        app.quit()
        app.wait_exit(QUIT_LIMIT_S)
    app.kill()
    kill_program(program)
    ok = (r.returncode == 0 and exe_ok and uninstallers == ['unins000.exe']
          and after_version != before_version and kept and run_id is not None
          and listed == 'done')
    R.line('S11', ok, f'install over the old: {Path(update).name} exit {r.returncode} in '
                      f'{took:.1f} s; uninstall entry version {before_version!r} -> '
                      f'{after_version!r}; program in the same folder: {exe_ok}; uninstallers '
                      f'{uninstallers}; data folder and settings kept: {kept}; the run of S3 '
                      f'({run_id}) listed as: {listed}')
    show_log(Path(out) / 'update.log', 6 if ok else 30)


def uninstall(target, data, runs, out):
    unins = Path(target) / 'unins000.exe'
    if not unins.is_file():
        R.line('S7', False, f'no uninstaller at {unins}')
        return
    running = processes_in(target)
    R.note(f'processes running from the program folder before the uninstall: {len(running)}'
           + ''.join(f'; {pid} {i["name"]} {i["cmd"][:100]}' for pid, i in running.items()))
    t0 = time.monotonic()
    r = subprocess.run([str(unins), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART',
                        f'/LOG={Path(out) / "uninstall.log"}'], capture_output=True, timeout=300)
    R.note(f'uninstaller exit code {r.returncode} after {time.monotonic() - t0:.1f} s')
    while time.monotonic() - t0 < 120 and (Path(target) / (EXE_NAME + '.exe')).exists():
        time.sleep(1)                   # the uninstaller runs on from a copy in the temp folder
    time.sleep(3)
    left = sorted(str(p.relative_to(target)) for p in Path(target).rglob('*')) \
        if Path(target).exists() else []
    gone = not (Path(target) / (EXE_NAME + '.exe')).exists()
    kept = (data / 'runs').is_dir() and runs.is_dir() and any(runs.iterdir())
    R.line('S7', gone and kept, f'uninstaller exit {r.returncode}; program removed: {gone}; '
                                f'left in the program folder: {left[:20] or "nothing"}'
                                f'{" (folder gone)" if not Path(target).exists() else ""}; '
                                f'default runs folder kept: {(data / "runs").is_dir()}; test '
                                f'runs folder kept with its runs: {kept}; uninstall entry '
                                f'now: {uninstall_key()}')
    show_log(Path(out) / 'uninstall.log', 40 if not (gone and kept) else 6)
    R.note('data folder after the uninstall: ' + ', '.join(
        sorted(str(p.relative_to(data)) for p in data.iterdir())) if data.is_dir()
        else 'data folder missing')


# ============================================================================= main
def summary_markdown(args):
    f = R.facts
    lines = ['## PhysicRoll frozen app: smoke test', '',
             '| check | result | what was found |', '|---|---|---|']
    lines += [f"| {r['check']} | {r['result']} | {r['text'].replace('|', '/')} |"
              for r in R.rows]
    lines += ['', '| measure | value |', '|---|---|']
    for key, label, fmt in (('installer_bytes', 'installer size', mb),
                            ('installed_bytes', 'installed folder', mb),
                            ('program_bytes', 'program folder tested', mb),
                            ('start_s', 'start to first page (s)', str),
                            ('run_s', 'worked example, quick (s)', str),
                            ('pool_children_peak', 'pool children at one time', str),
                            ('pool_children_worked', 'pool children that computed', str),
                            ('quit_during_run_left', 'processes left after quit in a run', str),
                            ('quit_during_run_exit_s', 'quit during a run: exit after (s)', str),
                            ('killed_during_run_left', 'processes left after a kill in a run',
                             str),
                            ('edge', 'Edge trial', str)):
        if key in f:
            lines.append(f'| {label} | {fmt(f[key])} |')
    if args.build_seconds:
        lines.append(f'| PyInstaller build (s) | {args.build_seconds} |')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument('--program', type=Path, help='the built or installed program')
    what.add_argument('--installer', type=Path, help='the installer (Windows)')
    parser.add_argument('--data-home', type=Path, default=None)
    parser.add_argument('--out', type=Path, default=Path('smoke-out'))
    parser.add_argument('--no-edge', action='store_true', help='skip the Edge trial')
    parser.add_argument('--build-seconds', default=None)
    parser.add_argument('--update-installer', type=Path, default=None,
                        help='an installer of a higher AppVersion, for S11 (Windows)')
    args = parser.parse_args()
    args.out = args.out.resolve()           # absolute: the uninstaller runs from another folder
    args.out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='band-smoke-'))
    data = data_folder(args.data_home)
    runs = work / 'runs'
    print(f'smoke test of the frozen band app; data folder {data}; temporary folder {work}',
          flush=True)
    target = None
    program = args.program
    if args.installer:
        target = work / 'program' / APP_NAME
        program = install(args.installer, target, args.out)
    if program is not None:
        program = Path(program).resolve()
        total, count = folder_size(program.parent)
        R.fact('program_bytes', total)
        R.note(f'program {program}; its folder {mb(total)} in {count} files')
        sub = pe_subsystem(program)
        if sub is None:
            R.line('S4', None if not WINDOWS else False,
                   'not a Windows program (no PE header): not checked')
        else:
            words = {2: 'Windows GUI: no console window', 3: 'console'}.get(sub, 'other')
            R.line('S4', sub == 2, f'PE subsystem {sub} ({words})')
        try:
            run_id = main_checks(program, args, data, runs, args.out)
            default_runs_check(program, args, data, args.out)
            quit_during_run(program, args, runs, data, args.out)
            killed_during_run(program, args, runs, data, args.out)
            second_start(program, args, runs, data, args.out)
            if not args.no_edge:
                edge_trial(program, args, runs, data, args.out)
            if target is not None:
                while_running(program, args, runs, target, args.installer.resolve(), args.out)
                if args.update_installer is not None:
                    update_install(args.update_installer.resolve(), target, program, args,
                                   runs, run_id, data, args.out)
                else:
                    R.line('S11', False, 'no --update-installer given: install over the old '
                                         'not tried')
        except Exception as exc:        # noqa: BLE001 report, then clean up
            R.line('X', False, f'the smoke test stopped: {exc!r}')
        finally:
            left = program_processes(program)
            kill_program(program)
            R.note(f'processes of the program left at the end of the checks: {len(left)}'
                   + (' (ended now)' if left else ''))
    if target is not None and program is not None:
        uninstall(target, data, runs, args.out)
    path, text = read_log(data)
    print(f'----- log file {path} -----', flush=True)
    print(text if text is not None else '(missing)', flush=True)
    crash = data / 'logs' / 'crash.log'
    if crash.is_file():
        print(f'----- crash log {crash}: {crash.stat().st_size} bytes -----', flush=True)
        print(crash.read_text(encoding='utf-8', errors='replace'), flush=True)
    for p in (data / 'logs').glob('*') if (data / 'logs').is_dir() else []:
        shutil.copy2(p, args.out / p.name)
    report = {'failed': R.failed, 'rows': R.rows, 'facts': R.facts}
    (args.out / 'smoke-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as f:
            f.write(summary_markdown(args))
    verdict = 'FAILED ' + ', '.join(R.failed) if R.failed else 'all asserted checks passed'
    print(f'RESULT: {verdict}', flush=True)
    shutil.rmtree(work, ignore_errors=True)
    return 1 if R.failed else 0


if __name__ == '__main__':
    sys.exit(main())
