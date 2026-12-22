"""The band app as an installed desktop program (SPEC28 packages 1 and 7).

    python -m physicroll.band_desktop                       # the data folder's runs, a browser
    python -m physicroll.band_desktop --window none --port 8765 --runs-dir my_runs

The entry of the frozen Windows program (``packaging/windows/band_app_entry.py`` calls
``multiprocessing.freeze_support()`` first and then ``main``). It starts the same server as
``python -m physicroll.band_app`` (``band_app.make_server``) in desktop mode, which adds the quit
route ``POST /api/quit`` and ``meta.desktop``; ``python -m physicroll.band_app`` is unchanged and
has neither.

What it adds for a program without a console window:

* a data folder of its own (``data_folder``): on Windows ``%LOCALAPPDATA%\\PhysicRoll``,
  elsewhere ``$XDG_DATA_HOME/physicroll`` or ``~/.local/share/physicroll``; the runs are kept in
  its ``runs`` folder unless ``--runs-dir`` names another. Up to 0.3.0rc1 the app was called
  "Band Screening" and its folder too: where that folder exists and the new one holds no runs,
  the old folder is used in place (nothing copied, moved or deleted) and the log says so;
* a log file ``<data>/logs/band-app.log`` (1 MB, five old files kept) with the start line, every
  page load, every uncaught exception of any thread, the warnings of the engine (a process pool
  that could not start, SPEC28 O7) and the stop; ``faulthandler`` writes a hard crash to
  ``<data>/logs/crash.log``. Nothing is sent anywhere;
* the port (SPEC28 7.5): ``--port`` if given, else the last port used (``settings.json`` in
  the data folder) when it is free, so a page left open finds the app again after a restart,
  else a free port;
* the window (``--window``): ``browser`` opens the default browser; ``edge`` opens Microsoft Edge
  in app mode (a window without an address bar) with a profile of its own, falling back to the
  default browser when Edge is not found; ``none`` opens nothing; ``auto`` (the default) is
  ``"window"`` of ``settings.json`` when it names ``edge`` or ``browser``, else ``AUTO_WINDOW``:
  Edge, as the trial of package 1 decided (SPEC28 A7);
* one instance per data folder (SPEC28 7.4, ``InstanceLock``): the first start holds an
  operating-system lock on ``<data>/app.lock`` and writes its process id, port and version into
  it; a second start finds the first by that port, opens a window on it and exits (see
  ``find_running`` for the rule);
* the idle stop (SPEC28 7.3, ``idle_reason``): the app stops by itself when no page has been
  heard from for ``IDLE_S`` seconds, or, in Edge mode, ``EDGE_GRACE_S`` seconds after the Edge
  window closed with no page heard from since; never while a run waits or runs;
* no process left behind (SPEC28 7.6): on Windows the program puts itself into a job object that
  ends its pool workers when the program ends, however it ends (``join_kill_job``); a quit ends
  them at once (``end_workers``);
* opening the runs or the log folder for the page (SPEC28 7.8, ``open_folder``).

The program stops through the quit route, the idle stop, Ctrl-C or SIGTERM where there is one.
Standard library only.
"""
import argparse
import faulthandler
import http.client
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import platform
import signal
import socket
import subprocess
import sys
import threading
import time
import webbrowser

from .app_name import (APP_NAME, APP_SUBTITLE, OLD_APP_NAME, OLD_POSIX_DATA_NAME,
                       POSIX_DATA_NAME)

WINDOWS = ('auto', 'edge', 'browser', 'none')
AUTO_WINDOW = 'edge'                    # [SPEC28 A7] the trial passed: Edge, else the browser
SETTING_WINDOWS = ('edge', 'browser')   # what "window" in settings.json may name
EDGE_GRACE_S = 10                       # [SPEC28 package 1] stop this long after Edge closed
IDLE_S = 15 * 60                        # [SPEC28 O3] no page heard from this long: stop
IDLE_CHECK_S = 1.0                      # how often the idle rule is checked
STOP_WAIT_S = 1.0                       # [SPEC28 7.6] the run store's worker is waited this long
LOCK_NAME = 'app.lock'
LOCK_LINE_BYTES = 1024                  # the JSON line of the lock file, padded with spaces
# The byte the OS lock is on. It lies far beyond the line: on Windows a read whose requested
# range touches a byte another process has locked is refused whole, and a buffered read asks
# for a block of several KiB even when one line is wanted (the first Windows run of SPEC28
# package 7 failed on this with the byte at 4096: the second start could not read the line).
LOCK_BYTE = 1 << 30
LOCK_WAIT_S = 15                        # a second start waits this long for the first to answer
SETTINGS_NAME = 'settings.json'
SERVER_NAME = 'band-app'                # the Server header of band_app (Handler.server_version)
LOG_BYTES = 1024 * 1024
LOG_BACKUPS = 5
LOG_NAME = 'band-app.log'
CRASH_NAME = 'crash.log'
EDGE_REG_KEY = r'Software\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe'
# held while the program runs; band-app.iss AppMutex: Setup and the uninstaller refuse to go on.
# Kept over the new name (issue 99): the installer must see a running 0.3.0rc1 too
APP_MUTEX = 'BandScreening-2A96F7EC-F5DD-41F2-96A9-5B99410DE9DA'
WORKER_GRACE_S = 3                      # a pool worker asked to end gets this long, then is killed
log = logging.getLogger('physicroll.band_desktop')
_OPEN = []                              # the crash log file, open while the program runs
_HANDLES = []                           # Windows handles kept until the process ends


# ============================================================================= folders
def data_folders(environ=None, system=None, home=None):
    """(the folder of the app's name, the folder of its name up to 0.3.0rc1); neither is made."""
    environ = os.environ if environ is None else environ
    system = sys.platform if system is None else system
    home = Path.home() if home is None else Path(home)
    if system == 'win32':
        base = environ.get('LOCALAPPDATA')
        base = Path(base) if base else home / 'AppData' / 'Local'
        return base / APP_NAME, base / OLD_APP_NAME
    base = environ.get('XDG_DATA_HOME')
    base = Path(base) if base else home / '.local' / 'share'
    return base / POSIX_DATA_NAME, base / OLD_POSIX_DATA_NAME


def holds_runs(data):
    """True when the data folder's ``runs`` folder holds at least one run (a folder)."""
    try:
        return any(p.is_dir() for p in (Path(data) / 'runs').iterdir())
    except OSError:
        return False


def data_folder(environ=None, system=None, home=None):
    """The program's own folder for runs, logs and (package 7) settings. Issue 99: the folder of
    the app's earlier name where it exists and the new one holds no runs, so a person who used
    0.3.0rc1 finds their runs; it is used in place, nothing is copied, moved or deleted."""
    new, old = data_folders(environ, system, home)
    return old if old.is_dir() and not holds_runs(new) else new


def data_folder_note(data, environ=None, system=None, home=None):
    """The start-up line about the folder of the earlier name, or None when there is none."""
    new, old = data_folders(environ, system, home)
    if data == old:
        return (f'{APP_NAME} was called {OLD_APP_NAME} before: your runs, logs and settings stay '
                f'in the folder of that name, {old}')
    if holds_runs(old):
        return (f'runs made under the earlier name {OLD_APP_NAME} are in {old / "runs"}; this '
                f'start uses {new}, which holds runs too')
    return None


def free_port():
    """A port nobody listens on now (the server binds port 0 itself; this is for a caller that
    must know the port before the start, such as the smoke test)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def bundle_root():
    """Where a frozen build keeps its data files (``sys._MEIPASS``); None in Python."""
    root = getattr(sys, '_MEIPASS', None)
    return Path(root) if getattr(sys, 'frozen', False) and root else None


def build_info():
    """``build_info.json`` of a frozen build (version, commit, build date, Python), or None."""
    import json
    root = bundle_root()
    if root is None:
        return None
    try:
        return json.loads((root / 'build_info.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def bundled_examples(root):
    """The eleven worked-example files the frozen build carries into ``scenarios/`` (so that
    ``band_app.SCENARIOS_DIR`` finds them beside the package): read by the PyInstaller spec."""
    from . import band_plain as bpl
    return [Path(root) / 'scenarios' / f for _, f, _, _ in
            bpl.WORKED_EXAMPLES + bpl.SETUP_EXAMPLES]


def load_settings(data):
    """``<data>/settings.json`` as a dict ({} when missing or unreadable)."""
    try:
        got = json.loads((Path(data) / SETTINGS_NAME).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def save_settings(data, **changes):
    """Write ``changes`` into ``settings.json`` (the other keys kept; written whole, then
    renamed, so a reader never sees half a file). Returns True when written."""
    path = Path(data) / SETTINGS_NAME
    settings = dict(load_settings(data), **changes)
    tmp = path.with_name(SETTINGS_NAME + '.tmp')
    try:
        tmp.write_text(json.dumps(settings, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        os.replace(tmp, path)
    except OSError as exc:
        log.warning('settings could not be written (%s)', exc)
        return False
    return True


def port_free(port, system=None):
    """True when nothing listens on 127.0.0.1:``port`` now. The server binds with address reuse
    (``http.server``), which on Windows would share a port another program listens on; this
    check binds without it there, so such a port is never taken. Elsewhere address reuse only
    passes over the closed connections of the last run (TIME_WAIT), never a listener."""
    system = sys.platform if system is None else system
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if system != 'win32':
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(('127.0.0.1', port))
        except OSError:
            return False
    return True


def choose_port(asked, settings, is_free=port_free):
    """SPEC28 7.5 (O4): the port asked for (``--port``), else the last port used when it is
    free, else 0 (the server takes a free one)."""
    if asked:
        return asked
    last = settings.get('last_port')
    if (isinstance(last, int) and not isinstance(last, bool) and 1024 <= last < 65536
            and is_free(last)):
        return last
    return 0


# ============================================================================= one instance
class InstanceLock:
    """SPEC28 7.4: ``<data>/app.lock``. The operating system's lock on one byte of it decides
    who owns the data folder (``msvcrt.locking`` on Windows, ``fcntl.flock`` elsewhere): the
    system frees it when its owner ends, however it ends, so a lock file left by a program that
    crashed or was killed is simply taken by the next start (and its line rewritten; the file is
    never deleted). The owner writes one JSON line (process id, port, version) at the start of
    the file; the locked byte lies beyond it, so others can read the line."""

    def __init__(self, path, system=None):
        self.path = Path(path)
        self.system = sys.platform if system is None else system
        self.fd = None

    def acquire(self):
        """Take the lock without waiting: True when this process owns it now."""
        if self.fd is not None:
            return True
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT | getattr(os, 'O_BINARY', 0), 0o644)
        try:
            if self.system == 'win32':
                import msvcrt
                os.lseek(fd, LOCK_BYTE, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self.fd = fd
        return True

    def write(self, info):
        """The owner's line (a dict), padded to ``LOCK_LINE_BYTES``."""
        line = (json.dumps(info, sort_keys=True) + '\n').encode('utf-8')
        if len(line) > LOCK_LINE_BYTES:
            raise ValueError('lock line too long')
        os.lseek(self.fd, 0, os.SEEK_SET)
        os.write(self.fd, line.ljust(LOCK_LINE_BYTES, b' '))

    def release(self):
        if self.fd is None:
            return
        try:
            if self.system == 'win32':
                import msvcrt
                os.lseek(self.fd, LOCK_BYTE, os.SEEK_SET)
                msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        finally:
            os.close(self.fd)
            self.fd = None

    def read(self):
        """The line written by the owner (a dict), or None."""
        try:
            # unbuffered: exactly the line's bytes are asked for, never the locked byte
            with open(self.path, 'rb', buffering=0) as f:
                got = json.loads(f.read(LOCK_LINE_BYTES).decode('utf-8').strip() or 'null')
        except (OSError, ValueError, UnicodeDecodeError):
            return None
        return got if isinstance(got, dict) else None


def probe_owner(port, timeout=2.0):
    """What answers ``GET /`` on 127.0.0.1:``port``: ``SERVER_NAME`` (a band app: status 200 and
    that Server header), ``'other'`` (something else answered) or None (nothing answered)."""
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    try:
        conn.request('GET', '/')
        resp = conn.getresponse()
        resp.read()
        name = (resp.getheader('Server') or '').split()
        return SERVER_NAME if resp.status == 200 and name[:1] == [SERVER_NAME] else 'other'
    except (OSError, http.client.HTTPException):
        return None
    finally:
        conn.close()


def find_running(lock, wait_s=LOCK_WAIT_S, probe=probe_owner, clock=time.monotonic,
                 sleep=time.sleep, step=0.25):
    """A second start, after ``lock.acquire()`` was refused (SPEC28 7.4). Until ``wait_s``
    seconds have passed, again and again: take the lock if it came free (its owner ended); else
    read the owner's port from the lock file and ask that port ``GET /``. Returns

    * ``('running', url)``: the owner answered as a band app (``probe_owner``): the caller opens
      a window on ``url`` and exits;
    * ``('taken', None)``: the lock came free and this process owns it now: a normal start;
    * ``('stuck', what)``: the owner still holds the lock but did not answer as a band app (no
      port written yet, nothing answering, or the port answering as something else) within the
      wait. The lock is never taken from a living owner, and no second app is started on the same
      data folder (two run stores would mark each other's runs interrupted): the caller logs
      ``what`` and exits without opening anything."""
    t0 = clock()
    seen = None
    while True:
        if lock.acquire():
            return 'taken', None
        info = lock.read() or {}
        port = info.get('port')
        if isinstance(port, int) and not isinstance(port, bool) and 0 < port < 65536:
            seen = probe(port)
            if seen == SERVER_NAME:
                return 'running', f'http://127.0.0.1:{port}/'
        else:
            seen = 'no port written'
        if clock() - t0 >= wait_s:
            return 'stuck', {'lock': info, 'answer': seen}
        sleep(step)


# ============================================================================= idle stop
def idle_reason(now, last_heard, busy, window_closed_at=None, idle_s=IDLE_S,
                grace_s=EDGE_GRACE_S):
    """SPEC28 7.3 (O3): why the app should stop now, or None. Never while a run waits or runs
    (``busy``). In Edge mode: ``grace_s`` seconds after the Edge window's process ended
    (``window_closed_at``) when no page was heard from since it ended (a window opened again by
    a second start, or a tab, is heard from: then the general rule holds). Always: no page heard
    from for ``idle_s`` seconds. All times are of one monotonic clock."""
    if busy:
        return None
    if (window_closed_at is not None and now - window_closed_at >= grace_s
            and last_heard <= window_closed_at):
        return 'the window was closed'
    if now - last_heard >= idle_s:
        return f'no page heard from for {round(idle_s / 60)} minutes'
    return None


class IdleWatch:
    """Applies ``idle_reason`` to a desktop server (``server.heard``, ``server.store.busy()``)
    every ``IDLE_CHECK_S`` seconds; ``stop(reason)`` is called once."""

    def __init__(self, server, stop, clock=time.monotonic, idle_s=IDLE_S, grace_s=EDGE_GRACE_S):
        self.server, self.stop, self.clock = server, stop, clock
        self.idle_s, self.grace_s = idle_s, grace_s
        self.window_closed_at = None
        self.done = threading.Event()

    def window_closed(self):
        self.window_closed_at = self.clock()

    def check(self):
        if self.done.is_set():
            return None
        reason = idle_reason(self.clock(), self.server.heard.last,
                             bool(self.server.store.busy()), self.window_closed_at,
                             self.idle_s, self.grace_s)
        if reason is not None:
            self.done.set()
            self.stop(reason)
        return reason

    def run(self, interval=IDLE_CHECK_S):
        while not self.done.wait(interval):
            try:
                self.check()
            except Exception:                         # noqa: BLE001 the watch must not die
                log.exception('idle check failed')


# ============================================================================= log
class _LogStream:
    """``sys.stdout`` / ``sys.stderr`` of a program without a console (they are None there):
    whole lines go to the log."""

    def __init__(self, level):
        self.level, self.buf = level, ''

    def write(self, text):
        self.buf += text
        while '\n' in self.buf:
            line, self.buf = self.buf.split('\n', 1)
            if line.strip():
                log.log(self.level, '%s', line)
        return len(text)

    def flush(self):
        pass


def setup_logging(data):
    """Log file, crash file and hooks; returns the log file's path."""
    logs = Path(data) / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    path = logs / LOG_NAME
    handler = RotatingFileHandler(path, maxBytes=LOG_BYTES, backupCount=LOG_BACKUPS,
                                  encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s'))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    logging.captureWarnings(True)       # the engine's RuntimeWarnings (O7) go to the log
    try:
        crash = open(logs / CRASH_NAME, 'a', encoding='utf-8')   # kept open for the process
        faulthandler.enable(crash)
        _OPEN.append(crash)
    except (OSError, RuntimeError, ValueError):
        log.warning('the crash log could not be opened')
    if sys.stdout is None:
        sys.stdout = _LogStream(logging.INFO)
    if sys.stderr is None:
        sys.stderr = _LogStream(logging.ERROR)

    def excepthook(kind, value, tb):
        log.critical('uncaught exception', exc_info=(kind, value, tb))

    def thread_excepthook(args):
        if args.exc_type is SystemExit:
            return
        log.error('uncaught exception in thread %s',
                  getattr(args.thread, 'name', '?'),
                  exc_info=(args.exc_type, args.exc_value, args.exc_traceback))
    sys.excepthook = excepthook
    threading.excepthook = thread_excepthook
    return path


# ============================================================================= window
def find_edge():
    """``msedge.exe`` from the registry key ``App Paths\\msedge.exe`` (per user, then for the
    computer); None elsewhere or when Edge is not installed."""
    try:
        import winreg
    except ImportError:
        return None
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, EDGE_REG_KEY) as key:
                value, _ = winreg.QueryValueEx(key, None)
        except OSError:
            continue
        path = Path(str(value).strip('"'))
        if path.is_file():
            return path
    return None


def edge_command(edge, url, data):
    return [str(edge), f'--app={url}', f'--user-data-dir={Path(data) / "edge-profile"}',
            '--no-first-run', '--no-default-browser-check']


def open_window(mode, url, data, on_closed=None):
    """Open the window for ``mode`` (after ``auto`` is resolved). Returns (mode used, the Edge
    process or None)."""
    if mode == 'edge':
        edge = find_edge()
        if edge is None:
            log.warning('window: Microsoft Edge not found (App Paths\\msedge.exe); '
                        'using the default browser')
            mode = 'browser'
        else:
            try:
                proc = subprocess.Popen(edge_command(edge, url, data))
            except OSError as exc:
                log.warning('window: Edge could not be started (%s); using the default '
                            'browser', exc)
                mode = 'browser'
            else:
                log.info('window: Edge app window started, pid %d, path %s', proc.pid, edge)
                log.info('window: Edge command line: %s', subprocess.list2cmdline(
                    edge_command(edge, url, data)))
                if on_closed is not None:
                    threading.Thread(target=_watch_edge, args=(proc, on_closed),
                                     name='band-app-edge-watch', daemon=True).start()
                return 'edge', proc
    if mode == 'browser':
        try:
            ok = webbrowser.open(url)
            log.info('window: default browser %s', 'opened' if ok else 'not found')
        except Exception:                                 # noqa: BLE001 the address is logged
            log.warning('window: the default browser could not be opened', exc_info=True)
    else:
        log.info('window: none opened')
    return mode, None


def _watch_edge(proc, on_closed):
    code = proc.wait()
    log.info('window: the Edge process ended (exit code %s); the app stops %d s after it '
             'unless a page is heard from, once no run is going', code, EDGE_GRACE_S)
    on_closed()


CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def open_folder(path, system=None, run=subprocess.Popen, startfile=None):
    """SPEC28 7.8: show ``path`` in the computer's file manager. On Windows Explorer is started
    outside the program's job object (so it stays open when the app stops), else
    ``os.startfile``; ``open`` on macOS, ``xdg-open`` elsewhere. Raises OSError when the folder
    is missing or nothing could open it."""
    system = sys.platform if system is None else system
    path = Path(path)
    if not path.is_dir():
        raise FileNotFoundError(f'no folder {path}')
    if system == 'win32':
        try:
            run(['explorer.exe', str(path)], creationflags=CREATE_BREAKAWAY_FROM_JOB)
        except OSError:
            (startfile or os.startfile)(str(path))
        return
    run(['open' if system == 'darwin' else 'xdg-open', str(path)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ============================================================================= process
def hold_app_mutex(name=APP_MUTEX):
    """Create the named mutex the installer and uninstaller look for (Windows; the handle is
    kept until the process ends, the system then removes it). Returns (handle or None, True when
    another process already held it)."""
    if sys.platform != 'win32':
        return None, False
    import ctypes
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    kernel32.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p)
    handle = kernel32.CreateMutexW(None, False, name)
    already = ctypes.get_last_error() == 183            # ERROR_ALREADY_EXISTS
    _HANDLES.append(handle)
    return handle, already


JOB_OBJECT_LIMIT_BREAKAWAY_OK = 0x0800
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9


def job_limits():
    """The ``JOBOBJECT_EXTENDED_LIMIT_INFORMATION`` the job object is given: the processes in it
    end when its last handle closes (the program's own, when the program ends), and a process
    may be started outside it (Explorer for "Open the folder")."""
    import ctypes

    class IoCounters(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint64) for n in (
            'ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount',
            'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]

    class Basic(ctypes.Structure):
        _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64),
                    ('PerJobUserTimeLimit', ctypes.c_int64), ('LimitFlags', ctypes.c_uint32),
                    ('MinimumWorkingSetSize', ctypes.c_size_t),
                    ('MaximumWorkingSetSize', ctypes.c_size_t),
                    ('ActiveProcessLimit', ctypes.c_uint32), ('Affinity', ctypes.c_size_t),
                    ('PriorityClass', ctypes.c_uint32), ('SchedulingClass', ctypes.c_uint32)]

    class Extended(ctypes.Structure):
        _fields_ = [('BasicLimitInformation', Basic), ('IoInfo', IoCounters),
                    ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t),
                    ('PeakProcessMemoryUsed', ctypes.c_size_t),
                    ('PeakJobMemoryUsed', ctypes.c_size_t)]

    info = Extended()
    info.BasicLimitInformation.LimitFlags = (JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
                                             | JOB_OBJECT_LIMIT_BREAKAWAY_OK)
    return info


def join_kill_job(system=None):
    """SPEC28 7.6: put this process into a new job object that ends every process in it when
    the program ends (Windows; the pool workers started later are in it too). The window (Edge
    or the browser) is opened before, so it is not in the job and stays open. Returns True when
    joined, False elsewhere; raises OSError when Windows refused."""
    system = sys.platform if system is None else system
    if system != 'win32':
        return False
    import ctypes
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateJobObjectW.restype = ctypes.c_void_p
    k32.CreateJobObjectW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p)
    k32.SetInformationJobObject.restype = ctypes.c_int
    k32.SetInformationJobObject.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p,
                                            ctypes.c_uint32)
    k32.AssignProcessToJobObject.restype = ctypes.c_int
    k32.AssignProcessToJobObject.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    job = k32.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    _HANDLES.append(job)                # never closed: closing it would end this process
    info = job_limits()
    if not k32.SetInformationJobObject(job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                                       ctypes.byref(info), ctypes.sizeof(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    if not k32.AssignProcessToJobObject(job, k32.GetCurrentProcess()):
        raise ctypes.WinError(ctypes.get_last_error())
    return True


def end_workers(grace=WORKER_GRACE_S):
    """End this process's child processes (the engine's pool workers, ``spawn`` children,
    tracked by ``multiprocessing``): from now on no new child process can start in this process
    (the program is about to exit), then terminate, wait up to ``grace`` seconds, kill what is
    still alive. The workers start no processes of their own (``setup_check.run_jobs`` and
    ``setup_sensitivity.run_states`` run serially inside a child). Returns (ended, still alive)."""
    import multiprocessing
    import multiprocessing.process

    def refuse(self):                   # the engine thread runs on: it may start no new pool
        raise RuntimeError('the app is stopping: no new worker process')
    multiprocessing.process.BaseProcess.start = refuse
    kids = multiprocessing.active_children()
    for p in kids:
        try:
            p.terminate()
        except (OSError, ValueError):
            pass
    deadline = time.monotonic() + grace
    for p in kids:
        p.join(max(0.0, deadline - time.monotonic()))
    for p in kids:
        if p.is_alive():
            try:
                p.kill()
            except (OSError, ValueError):
                pass
            p.join(1.0)
    return len(kids), [p.pid for p in kids if p.is_alive()]


# ============================================================================= main
def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description=f'{APP_NAME}: {APP_SUBTITLE}, on this computer (screening results '
                    'are not validated against plant data)')
    parser.add_argument('--runs-dir', type=Path, default=None,
                        help='folder where runs are kept (default: the "runs" folder of the '
                             "program's data folder)")
    parser.add_argument('--port', type=int, default=0, help='port (default: a free port)')
    parser.add_argument('--window', choices=WINDOWS, default='auto',
                        help='how the page is shown (auto: "window" of settings.json, else '
                             'Edge in app mode when it is installed, else the default browser)')
    return parser.parse_args(argv)


def resolve(args, environ=None, system=None, home=None):
    """(data folder, runs folder, window mode) for parsed arguments; creates the folders.
    ``--window auto`` is ``"window"`` of ``settings.json`` when it names ``edge`` or ``browser``
    (the way back to the browser should Edge not suit a computer), else ``AUTO_WINDOW``."""
    data = data_folder(environ, system, home)
    runs = Path(args.runs_dir) if args.runs_dir is not None else data / 'runs'
    data.mkdir(parents=True, exist_ok=True)
    runs.mkdir(parents=True, exist_ok=True)
    window = args.window
    if window == 'auto':
        chosen = load_settings(data).get('window')
        window = chosen if chosen in SETTING_WINDOWS else AUTO_WINDOW
    return data, runs, window


def engine_package_version():
    from . import band_app
    return band_app.engine_version()['package']


def second_start(lock, window, data):
    """This start found the lock taken (SPEC28 7.4): open a window on the running app and
    return 0, or become the owner (None: go on with a normal start), or give up (3)."""
    state, what = find_running(lock)
    if state == 'taken':
        log.info('the lock of an earlier start came free: this start goes on')
        return None
    if state == 'running':
        log.info('already running at %s (pid %s): a window is opened on it and this start ends',
                 what, (lock.read() or {}).get('pid', '?'))
        open_window(window, what, data)
        return 0
    log.error('another start holds %s but does not answer as %s within %d s (%s); this start '
              'ends without opening anything (end the other one, or wait and start again)',
              lock.path, APP_NAME, LOCK_WAIT_S, what)
    return 3


def main(argv=None):
    args = parse_args(argv)
    data, runs, window = resolve(args)
    log_path = setup_logging(data)
    lock = InstanceLock(data / LOCK_NAME)
    if not lock.acquire():
        code = second_start(lock, window, data)
        if code is not None:
            logging.shutdown()
            return code
    version = engine_package_version()
    lock.write({'pid': os.getpid(), 'port': None, 'version': version})
    _, already = hold_app_mutex()
    if already:
        log.warning('the named mutex was already held (another program of this name?)')
    from . import band_app
    info = build_info()
    settings = load_settings(data)
    desktop = {'version': version, 'build': info, 'data_folder_name': data.name,
               'window': window, 'logs_folder': data / 'logs', 'open_folder': open_folder}
    port = choose_port(args.port, settings)
    try:
        try:
            server = band_app.make_server(runs, port, desktop=desktop)
        except OSError:
            if args.port or not port:
                raise
            log.info('the last port %d is taken now: a free port is used', port)
            server = band_app.make_server(runs, 0, desktop=desktop)
    except OSError as exc:
        log.error('cannot start on port %s: %s', args.port or '(free)', exc)
        lock.release()
        logging.shutdown()
        return 2
    url = f'http://127.0.0.1:{server.server_port}/'
    lock.write({'pid': os.getpid(), 'port': server.server_port, 'version': version})
    if not args.port:
        save_settings(data, last_port=server.server_port)
    log.info('%s %s started: address %s, runs folder %s, data folder %s, window %s, pid %d, '
             'Python %s, frozen %s, build %s', APP_NAME, version, url, runs, data, window,
             os.getpid(), platform.python_version(), bool(getattr(sys, 'frozen', False)),
             (info or {}).get('commit', '-'))
    print(f'{APP_NAME} running at {url}  (this computer only; log: {log_path})', flush=True)
    note = data_folder_note(data)
    if note:
        log.info('%s', note)
        if not isinstance(sys.stdout, _LogStream):
            print(note, flush=True)

    def stop(reason):
        if not server.quit_requested.is_set():
            log.info('stopping: %s', reason)
            server.quit_requested.set()
            server.shutdown()

    idle = IdleWatch(server, stop)
    used, _ = open_window(window, url, data, on_closed=idle.window_closed)
    if used != window:
        log.info('window used: %s', used)
    try:                                # after the window: Edge or the browser stay outside
        if join_kill_job():
            log.info('the pool workers end with the program (job object)')
    except OSError as exc:
        log.warning('no job object (%s): pool workers are ended by the quit only', exc)
    threading.Thread(target=idle.run, name='band-app-idle', daemon=True).start()

    def _stop(signum, frame):
        raise KeyboardInterrupt
    sigterm = getattr(signal, 'SIGTERM', None)
    if sigterm is not None and threading.current_thread() is threading.main_thread():
        try:
            signal.signal(sigterm, _stop)
        except (ValueError, OSError, RuntimeError):
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info('stopping: interrupted')
    finally:
        idle.done.set()
        server.server_close()
        server.store.stop(timeout=STOP_WAIT_S)   # SPEC28 7.6: a run going is not waited for
    busy = server.store.worker.is_alive()
    if busy:
        # a run is unfinished: its pool workers run from the program folder and would hold its
        # files (an uninstall or an update would fail), so end them now. The engine thread's
        # pool then falls back to this process, and its warning would wrongly say the pool
        # could not start: the warning log is closed first.
        logging.getLogger('py.warnings').disabled = True
        ended, alive = end_workers()
        log.info('a run was still in progress: %d worker process(es) ended%s; the run is '
                 'marked interrupted at the next start', ended,
                 f', still alive: {alive}' if alive else '')
    log.info('%s stopped', APP_NAME)
    lock.release()
    logging.shutdown()
    if busy:
        # the engine runs in a daemon thread; do not wait for it
        os._exit(0)
    return 0


if __name__ == '__main__':
    sys.exit(main())
