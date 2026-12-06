"""The band app as an installed desktop program (SPEC28 package 1).

    python -m physicroll.band_desktop                       # the data folder's runs, a browser
    python -m physicroll.band_desktop --window none --port 8765 --runs-dir my_runs

The entry of the frozen Windows program (``packaging/windows/band_app_entry.py`` calls
``multiprocessing.freeze_support()`` first and then ``main``). It starts the same server as
``python -m physicroll.band_app`` (``band_app.make_server``) in desktop mode, which adds the quit
route ``POST /api/quit`` and ``meta.desktop``; ``python -m physicroll.band_app`` is unchanged and
has neither.

What it adds for a program without a console window:

* a data folder of its own (``data_folder``): on Windows ``%LOCALAPPDATA%\\Band Screening``,
  elsewhere ``$XDG_DATA_HOME/band-screening`` or ``~/.local/share/band-screening``; the runs are
  kept in its ``runs`` folder unless ``--runs-dir`` names another;
* a log file ``<data>/logs/band-app.log`` (1 MB, five old files kept) with the start line, every
  page load, every uncaught exception of any thread, the warnings of the engine (a process pool
  that could not start, SPEC28 O7) and the stop; ``faulthandler`` writes a hard crash to
  ``<data>/logs/crash.log``. Nothing is sent anywhere;
* a free port unless ``--port`` names one;
* the window (``--window``): ``browser`` opens the default browser; ``edge`` opens Microsoft Edge
  in app mode (a window without an address bar) with a profile of its own and stops the app
  ``EDGE_GRACE_S`` seconds after that window closed, falling back to the default browser when
  Edge is not found; ``none`` opens nothing; ``auto`` is ``AUTO_WINDOW`` (the default browser
  until the Edge trial on the runner and on a plant PC have both passed, SPEC28 O2).

The program stops through the quit route, Ctrl-C or SIGTERM where there is one, and in Edge mode
when the window closes. Standard library only.
"""
import argparse
import faulthandler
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

APP_NAME = 'Band Screening'             # SPEC28 O1: the page's own title
POSIX_DATA_NAME = 'band-screening'
WINDOWS = ('auto', 'edge', 'browser', 'none')
AUTO_WINDOW = 'browser'                 # [SPEC28 O2] until the Edge trial and plant check pass
EDGE_GRACE_S = 10                       # [SPEC28 package 1] stop this long after Edge closed
LOG_BYTES = 1024 * 1024
LOG_BACKUPS = 5
LOG_NAME = 'band-app.log'
CRASH_NAME = 'crash.log'
EDGE_REG_KEY = r'Software\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe'
# held while the program runs; band-app.iss AppMutex: Setup and the uninstaller refuse to go on
APP_MUTEX = 'BandScreening-2A96F7EC-F5DD-41F2-96A9-5B99410DE9DA'
WORKER_GRACE_S = 3                      # a pool worker asked to end gets this long, then is killed
log = logging.getLogger('physicroll.band_desktop')
_OPEN = []                              # the crash log file, open while the program runs


# ============================================================================= folders
def data_folder(environ=None, system=None, home=None):
    """The program's own folder for runs, logs and (package 7) settings."""
    environ = os.environ if environ is None else environ
    system = sys.platform if system is None else system
    home = Path.home() if home is None else Path(home)
    if system == 'win32':
        base = environ.get('LOCALAPPDATA')
        return (Path(base) if base else home / 'AppData' / 'Local') / APP_NAME
    base = environ.get('XDG_DATA_HOME')
    return (Path(base) if base else home / '.local' / 'share') / POSIX_DATA_NAME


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
    """The ten worked-example files the frozen build carries into ``scenarios/`` (so that
    ``band_app.SCENARIOS_DIR`` finds them beside the package): read by the PyInstaller spec."""
    from . import band_plain as bpl
    return [Path(root) / 'scenarios' / f for _, f, _, _ in
            bpl.WORKED_EXAMPLES + bpl.SETUP_EXAMPLES]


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
    log.info('window: the Edge process ended (exit code %s); the app stops in %d s',
             code, EDGE_GRACE_S)
    time.sleep(EDGE_GRACE_S)
    on_closed()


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
    _OPEN.append(handle)
    return handle, already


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
        prog='band-screening',
        description=f'{APP_NAME}: guided band screening on this computer (screening results '
                    'are not validated against plant data)')
    parser.add_argument('--runs-dir', type=Path, default=None,
                        help='folder where runs are kept (default: the "runs" folder of the '
                             "program's data folder)")
    parser.add_argument('--port', type=int, default=0, help='port (default: a free port)')
    parser.add_argument('--window', choices=WINDOWS, default='auto',
                        help=f'how the page is shown (auto: {AUTO_WINDOW})')
    return parser.parse_args(argv)


def resolve(args, environ=None, system=None, home=None):
    """(data folder, runs folder, window mode) for parsed arguments; creates the folders."""
    data = data_folder(environ, system, home)
    runs = Path(args.runs_dir) if args.runs_dir is not None else data / 'runs'
    data.mkdir(parents=True, exist_ok=True)
    runs.mkdir(parents=True, exist_ok=True)
    window = AUTO_WINDOW if args.window == 'auto' else args.window
    return data, runs, window


def engine_package_version():
    from . import band_app
    return band_app.engine_version()['package']


def main(argv=None):
    args = parse_args(argv)
    data, runs, window = resolve(args)
    log_path = setup_logging(data)
    _, already = hold_app_mutex()
    if already:
        log.warning('another Band Screening is running (single instance: SPEC28 package 7)')
    from . import band_app
    info = build_info()
    version = engine_package_version()
    desktop = {'version': version, 'build': info, 'data_folder_name': data.name,
               'window': window}
    try:
        server = band_app.make_server(runs, args.port, desktop=desktop)
    except OSError as exc:
        log.error('cannot start on port %s: %s', args.port or '(free)', exc)
        logging.shutdown()
        return 2
    url = f'http://127.0.0.1:{server.server_port}/'
    log.info('%s %s started: address %s, runs folder %s, data folder %s, window %s, pid %d, '
             'Python %s, frozen %s, build %s', APP_NAME, version, url, runs, data, window,
             os.getpid(), platform.python_version(), bool(getattr(sys, 'frozen', False)),
             (info or {}).get('commit', '-'))
    print(f'{APP_NAME} running at {url}  (this computer only; log: {log_path})', flush=True)

    def stop_from_window():
        if not server.quit_requested.is_set():
            log.info('stopping: the window was closed')
            server.quit_requested.set()
            server.shutdown()

    used, _ = open_window(window, url, data, on_closed=stop_from_window)
    if used != window:
        log.info('window used: %s', used)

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
        server.server_close()
        server.store.stop()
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
    logging.shutdown()
    if busy:
        # the engine runs in a daemon thread; do not wait for it
        os._exit(0)
    return 0


if __name__ == '__main__':
    sys.exit(main())
