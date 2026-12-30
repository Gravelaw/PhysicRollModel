"""PhysicRoll: the local, guided web interface ("band app", SPEC16 Part 2).

    python -m physicroll.band_app --runs-dir my_runs          # opens the browser
    python -m physicroll.band_app --runs-dir my_runs --no-browser --port 8765

A loopback-only server (standard library only) in the spirit of ``physicroll.editor``: it binds
127.0.0.1, refuses any request whose Host is not ``127.0.0.1:<port>`` or ``localhost:<port>``,
embeds a random session token in the page and requires it (header ``X-Band-App-Token``) on
every POST and every ``/api/`` call, limits request bodies, accepts JSON only, and never uses
anything the client sends as a file path: runs are addressed by server-generated ids matching
``[0-9a-f]{32}``, and an opened case file is parsed as JSON, validated by the engine's own
validator and never written under a client-chosen name.

The engine (``physicroll.band_diagnosis.diagnose``) runs in ONE worker thread fed by a queue
(it is CPU-bound; one run at a time), so the page stays responsive and polls
``GET /api/runs/<id>``. A run can be cancelled only while it is queued. Each run is stored
under ``--runs-dir/<id>/`` as ``answers.json``, ``case.json``, ``result.json``,
``report.html``, ``summary.json`` and ``meta.json``. At start the server lists the runs already
in that directory and skips unreadable ones; a run left queued or running by an earlier session
is marked as interrupted.

Routes (all JSON unless stated):
  GET  /                         the page (HTML)            GET /app.js, /app.css
  GET  /api/meta                 questions, starting points, products, units, profiles, engine
  POST /api/case/check           answers -> case, the drawing model and plain validation messages
  POST /api/case/edit            one nozzle edit (answers + edit) -> the check answer for the
                                 edited answers, with the new nozzle marks as the answers patch
  POST /api/case/open            an opened case file -> answers (validated by the engine)
  POST /api/product-defaults     literature starter values for one product and gauge
  POST /api/runs                 start a run -> {id}
  GET  /api/runs                 the list for the "previous runs" drawer: the newest 100 runs
                                 (``?limit=`` up to 1000) and ``total`` (SPEC28 package 4)
  GET  /api/runs/<id>            status, elapsed seconds, the expected time while it waits or
                                 runs (from the app's own earlier runs), its stages with the one
                                 the engine is in (``stage``), and the plain summary when done
  GET  /api/runs/<id>/{answers.json,case.json,result.json,report.html}
  GET  /api/runs/<id>/reopen     starting point and answers to change this run's inputs
                                 (a named starting point, or {"run": id}: the run's own case)
  POST /api/runs/<id>/variant    a what-if (or, with "kind": "update", an update): the base
                                 run's case with a few changed answers
  POST /api/runs/<id>/cancel     cancel a queued run
  POST /api/runs/<id>/rerun      the same inputs again (e.g. in detail after a quick run)
  POST /api/runs/<id>/delete     delete a finished, failed, cancelled or interrupted run: its
                                 folder is removed from the runs folder (SPEC28 package 4)
  POST /api/runs/<id>/view       {"setup_view": "pass"|"route"|"both"}: how a set-up result is
                                 shown, kept as ``view_pref`` in the run's meta.json (any status;
                                 no engine run; SPEC28 package 9)
  POST /api/compare              {"runs": [id, id]}: two finished cause-finding runs, older
                                 first, and what changed between them (SPEC28 package 9)
  GET  /favicon.ico              the app's icon (no token: the browser asks for it by itself)
  GET  /vendor/echarts.min.js    the vendored chart library (SPEC28 package 10.2; a fixed list of
                                 names, read from the package; no token, like /app.js)
  GET  /vendor/three.min.js      the vendored 3D library, the same way (SPEC28 A13), asked for only
                                 when the 3D view is turned on
  POST /api/sheet/make           a data sheet for the shopfloor (SPEC28 package 7b): the form's
                                 way in, starting point, product, the add-on groups to include
                                 and the form ("xlsx", "json" or "html") -> the file itself
  POST /api/sheet/read           a filled data sheet (the file's bytes in base64, at most 700
                                 KiB) -> the review: every value read with its status; nothing
                                 is applied here (the page applies the accepted values)
  POST /api/client-error         a script error of the page (SPEC28 package 5): its own words and
                                 where it happened, never an answer; at most 4 KiB; written to
                                 the log (desktop mode) or to the console. At most 20 a minute
                                 and 200 per start of the app are written; the reply says whether
                                 this one was (``{"logged": true|false}``)

The four routes that start a run (``POST /api/runs``, ``.../variant``, ``.../rerun``,
``.../sensitivity``) take an optional ``request_id``: a repeat of one of the last 100 ids answers
with the run that id started and starts nothing (a page that retries after a time-out never starts
a run twice). A refused token is answered 403 with ``error.code`` ``'token'`` (the app was
restarted: the page reloads itself once). They also take an optional ``display``
(``{"setup_view": ...}``, SPEC28 package 9): a display choice kept beside the answers and as
the run's ``view_pref`` (a run made from another keeps that run's view when none is sent); it
never reaches the case.
  POST /api/quit                 stop the app (desktop mode only, SPEC28 package 1: the
                                 installed program, ``physicroll.band_desktop``; 404 otherwise)
  POST /api/alive                the page is still open (desktop mode only, SPEC28 7.3: sent
                                 every 30 s; the installed program stops by itself after 15
                                 minutes without a page and without a run; 404 otherwise)
  POST /api/open-folder          {"which": "runs" | "logs"}: open that folder of the installed
                                 program on this computer (desktop mode only, SPEC28 7.8; the
                                 app maps the word to its own folder, the page never sends a
                                 path; 404 otherwise)

Status: every result is ``SCREENING_RESULT_NOT_PLANT_VALIDATED``; the page says so on every
screen that shows a ranking. Nothing here adds physics.
"""
import argparse
import base64
import binascii
import copy
from datetime import datetime, timezone
import functools
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from pathlib import Path
import queue
import re
import secrets
import shutil
import signal
import sys
import threading
import time
import traceback
from collections import OrderedDict
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4
import webbrowser

from . import band_diagnosis as bd
from . import band_plain as bpl
from . import view_parts as vparts
from . import band_products as bprod
from . import band_sheet as bsheet
from . import run_stage
from .__main__ import _save_complete
from .app_name import APP_LINE, APP_NAME, APP_SENTENCE, APP_SUBTITLE
from .band_app_assets import APP_CSS, APP_JS, page_html
from .band_report import render_band_report

RUN_ID = re.compile(r'[0-9a-f]{32}\Z')
REQUEST_ID = re.compile(r'[A-Za-z0-9_-]{8,64}\Z')   # the page's id of one start (SPEC28 4.3)
REQUESTS_KEPT = 100                     # start request ids remembered with their run id
RUNS_LISTED = 100                       # [SPEC28 O10] runs in GET /api/runs unless ?limit=
RUNS_LISTED_MAX = 1000
TRASH_PREFIX = '.deleted-'              # a deleted run's folder while it is removed (SPEC28 4.7)
ICON_PATH = Path(__file__).resolve().parent / '_resources' / 'app' / 'favicon.ico'
ICON_CACHE = 'public, max-age=86400'
# SPEC28 package 10.2 (R8): the vendored files the page loads, by a fixed list of names (never a
# name from the request), read from the package's ``_resources/vendor`` with importlib.resources
# issue 97: three.min.js (three.js, the 3D view), loaded only when the 3D view is turned on
VENDOR_FILES = ('echarts.min.js', 'three.min.js')
# the licence files that ship beside them (in the wheel and the installer; never served)
VENDOR_LICENCES = ('echarts.LICENSE', 'echarts.NOTICE', 'zrender.LICENSE', 'tslib.LICENSE',
                   'echarts.LICENSE-d3', 'three.LICENSE')
MAX_BODY_BYTES = 1024 * 1024
WRITE_RETRIES = 6
DRAIN_LIMIT_BYTES = 4 * MAX_BODY_BYTES   # an oversized body up to this size is read and dropped
DRAIN_CHUNK_BYTES = 64 * 1024
SOCKET_TIMEOUT_S = 30                    # no request can hang a handler thread for longer
TOKEN_HEADER = 'X-Band-App-Token'
CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
       "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
REPORT_CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; "
              "form-action 'none'; frame-ancestors 'none'")
RUN_FILES = {'answers.json': 'application/json', 'case.json': 'application/json',
             'result.json': 'application/json', 'report.html': 'text/html'}
STATUSES = ('queued', 'running', 'done', 'failed', 'cancelled', 'interrupted')
SCENARIOS_DIR = Path(__file__).resolve().parent.parent / 'scenarios'
ENGINE_LOG_MAX = 500                     # engine texts of refusals written per start of the app
# a refusal while a case file is opened says so before what is wrong in it
FILE_REFUSED = 'Not opened: '
RUN_UNREADABLE_TEXT = ('The earlier run this one was built on can no longer be read. Choose '
                       'another starting point.')
INTERNAL_ERROR_TEXT = ('The run stopped with an internal error; your answers are kept. Try the '
                       'quick run, or check the values you changed last. The details are in '
                       'the window where the app was started.')
SUMMARY_ERROR_TEXT = ('The screening ran, but the visual summary could not be built. Open the report or '
                      'download the result below. The details are in the window where the app '
                      'was started.')
# SPEC28 7.9 (FS-I10): the installed program has no window it was started from; its texts end
# with the log instead (error_text). The two constants above stay developer mode's texts
DEVELOPER_DETAILS_TEXT = 'The details are in the window where the app was started.'
DESKTOP_DETAILS_TEXT = 'The details are in the app\'s log: use "Open the log folder".'
SENSITIVITY_CHANGE = 'what moves it, and how far each setting can go'
NO_RUN_TEXT = 'This run is no longer in the list. Choose another run.'
TOKEN_TEXT = 'The app was started again since this page was opened. Reload the page.'
DELETE_BUSY_TEXT = ('This run is still waiting or running. Delete it once it has finished, or '
                    'cancel it first if it is waiting.')
DELETE_IN_USE_TEXT = ('This run could not be deleted: a file in its folder is open. Close the '
                      'file and try again.')
REQUEST_ID_TEXT = 'The run could not be started. Reload the page and try again.'
# a request the app cannot read (its own page never sends one)
REQUEST_TEXT = 'The app could not read this request. Reload the page and try again.'
ADDRESS_TEXT = 'The app answers only its own page. Open the address the app shows.'
LIMIT_TEXT = 'The number of runs to list is out of range. Enter a whole number from 1 to 1000.'
DESKTOP_META_KEYS = ('version', 'build', 'data_folder_name', 'window')
# SPEC28 7.8: the folders the page may ask the installed program to open, by a fixed word
OPEN_FOLDERS = ('runs', 'logs')
OPEN_FOLDER_FORM_TEXT = 'Name the folder to open: "runs" or "logs".'
OPEN_FOLDER_FAILED_TEXT = 'The folder could not be opened. It is here: {folder}'
STAGES = ('Checking the inputs', 'Roll gap and stand vibration (chatter)',
          'Roll temperature and strip flatness', 'Scoring the twenty causes',
          'Writing the report')
STAGE_IDS = ('inputs', 'gap', 'width', 'scores', 'report')     # what ``run_stage`` calls them
# SPEC28 5.1: a script error of the page. Only these keys, each of this type and length; the
# report never carries an answer (the page sends none, and an unknown key is refused)
CLIENT_ERROR_MAX_BYTES = 4096
CLIENT_ERROR_KINDS = ('error', 'rejection', 'part')
CLIENT_ERROR_TEXT_KEYS = {'kind': 20, 'message': 300, 'part': 120, 'source': 80,
                          'stack': 1500, 'view': 20}
CLIENT_ERROR_INT_KEYS = ('line', 'column')
CLIENT_ERRORS_PER_MINUTE = 20             # analyst choice: a page in an error loop cannot flood the log
CLIENT_ERRORS_MAX = 200                   # analyst choice: written per start of the app
CLIENT_ERROR_TOO_LARGE_TEXT = 'A page error report is at most 4 KiB.'
CLIENT_ERROR_FORM_TEXT = 'The page error report was not in the expected form.'
# SPEC28 package 7b: the data sheet
SHEET_FORM_TEXT = 'Choose the form of the data sheet: Excel, JSON file or printable page.'
SHEET_FILE_TEXT = ('The file could not be read. Choose the Excel workbook or the JSON file you '
                   'got with "Get a data sheet".')
SHEET_GROUPS_MAX = 40
# SPEC28 package 9 (A4): the set-up view of a run, a display choice only (band_plain.SETUP_VIEWS)
VIEW_TEXT = ('Choose how the set-up result is shown: pass by pass, the whole route, or both.')
VIEW_NOT_SETUP_TEXT = 'Only a set-up check has these views.'
# SPEC28 package 9 (T8): two runs of the cause-finding path compared (band_plain.compare_summaries)
COMPARE_FORM_TEXT = 'Choose two different runs to compare.'
COMPARE_KIND_TEXT = ('These two runs cannot be compared. Choose two finished runs of "Find the '
                     'cause of a defect" from this version of the app.')
SOURCE_CHECKOUT = 'source checkout'
VERSIONS_DIFFER_TEXT = ('The two runs were computed by different versions of the tool ({} and {}). '
                        'A difference may come from the tool, not from your answers: run the '
                        'older one again to compare answers only.')
CODE_DIFFERS_TEXT = ('The code of the tool changed between the two runs. A difference may come '
                     'from the tool, not from your answers: run the older one again to compare '
                     'answers only.')
VERSION_UNKNOWN_TEXT = ('It is not recorded whether the same version of the tool computed both '
                        'runs. A difference may come from the tool, not from your answers: run '
                        'the older one again to compare answers only.')


class ClientErrorLimit:
    """How many page error reports are written: at most ``per_minute`` in any 60 s and
    ``total`` in all; one line says when reports stop being written."""

    def __init__(self, per_minute=CLIENT_ERRORS_PER_MINUTE, total=CLIENT_ERRORS_MAX,
                 clock=time.monotonic):
        self.per_minute, self.total, self.clock = per_minute, total, clock
        self.recent, self.count, self.lock = [], 0, threading.Lock()
        self.said = False

    def allow(self):
        """(write this one, the line to write when the cap is first reached or None)."""
        with self.lock:
            now = self.clock()
            self.recent = [t for t in self.recent if now - t < 60]
            if self.count < self.total and len(self.recent) < self.per_minute:
                self.recent.append(now)
                self.count += 1
                self.said = False
                return True, None
            if self.said:
                return False, None
            self.said = True
            return False, ('band app page: further page errors are not written for now '
                           f'(at most {self.per_minute} a minute and {self.total} per start)')


def client_error_line(body):
    """The one log line of a page error report (a dict checked by the caller)."""
    where = ', '.join(f'{k} {body[k]}' for k in ('view', 'part', 'source', 'line', 'column')
                      if k in body)
    line = f"band app page: {body['kind']}: {body['message']}" + (f' ({where})' if where else '')
    if body.get('stack'):
        line += '\n  ' + body['stack'].replace('\n', '\n  ')
    return line


def check_client_error(body):
    """The report as sent, or RequestError(400): only the known keys, each of its type."""
    out = {}
    for key, value in body.items():
        if key in CLIENT_ERROR_TEXT_KEYS:
            if not isinstance(value, str):
                raise RequestError(400, CLIENT_ERROR_FORM_TEXT)
            out[key] = ''.join(c if c.isprintable() or c == '\n' else ' '
                               for c in value[:CLIENT_ERROR_TEXT_KEYS[key]])
        elif key in CLIENT_ERROR_INT_KEYS:
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < 10**7:
                raise RequestError(400, CLIENT_ERROR_FORM_TEXT)
            out[key] = value
        else:
            raise RequestError(400, CLIENT_ERROR_FORM_TEXT)
    if out.get('kind') not in CLIENT_ERROR_KINDS or not out.get('message'):
        raise RequestError(400, CLIENT_ERROR_FORM_TEXT)
    return out


def error_text(text, desktop=False):
    """SPEC28 7.9: ``INTERNAL_ERROR_TEXT`` or ``SUMMARY_ERROR_TEXT`` as the mode shows it: the
    text as it is in developer mode; in desktop mode its last sentence (the window the app was
    started from) replaced by the log and its button."""
    if not desktop:
        return text
    assert text.endswith(DEVELOPER_DETAILS_TEXT), text
    return text[:-len(DEVELOPER_DETAILS_TEXT)] + DESKTOP_DETAILS_TEXT


class Heard:
    """SPEC28 7.3: when a page was last heard from (the monotonic clock), in desktop mode: the
    page itself, the questions, every call with the session token (``POST /api/alive`` among
    them)."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.last = clock()

    def mark(self):
        self.last = self.clock()


def way_in_of(answers):
    """The way in of a set of answers (SPEC24 package 10): 'causes' (also for answers stored
    before the front screen existed) or 'setup'."""
    w = answers.get('way_in') if isinstance(answers, dict) else None
    if w is None:
        return 'causes'
    if w not in bpl.WAY_IDS:
        raise RequestError(400, 'Choose what you want to solve on the front screen.')
    return w


def run_stages(meta):
    """[(id, name)] of the stages a run goes through, in order; [] for a kind of fault answered
    from the published rules (it takes no time)."""
    if meta.get('way_in') == 'setup':
        out = (list(zip(bpl.SENSITIVITY_STAGE_IDS, bpl.SENSITIVITY_STAGES))
               if meta.get('kind') == 'sensitivity' else
               list(zip(bpl.SETUP_STAGE_IDS, bpl.SETUP_STAGES)))
        if meta.get('recipe'):
            out.insert(1, bpl.RECIPE_STAGE)
        if meta.get('along_coil'):
            out.append(bpl.ALONG_COIL_STAGE)
        return out
    return [] if meta.get('fault_kind') else list(zip(STAGE_IDS, STAGES))


# the modules that only draw or serve the page: a change in them moves no result
PAGE_MODULES = ('band_app.py', 'band_app_assets.py', 'band_desktop.py')


@functools.lru_cache(maxsize=1)
def code_state():
    """Twelve characters that name the state of the tool's code (a digest of the package's
    modules without ``PAGE_MODULES``), or None in the installed app, which holds no source files
    and is named by its version. A source checkout has no other name for what computed a run."""
    h = hashlib.sha256()
    files = sorted(p for p in Path(__file__).resolve().parent.glob('*.py')
                   if p.name not in PAGE_MODULES)
    if len(files) < 2:
        return None
    try:
        for p in files:
            # a checkout on Windows may hold other line ends for the same code
            h.update(p.name.encode() + b'\0' + p.read_bytes().replace(b'\r\n', b'\n') + b'\0')
    except OSError:
        return None
    return h.hexdigest()[:12]


def version_note(old, new):
    """One sentence when two runs were not computed by the same state of the tool, or when that
    cannot be told; '' when they were (council review of 2026-12-29, finding 12). ``old`` and
    ``new``: the ``engine`` records of the runs."""
    old, new = old or {}, new or {}
    a, b = old.get('package'), new.get('package')
    if a and b and a != b:
        return VERSIONS_DIFFER_TEXT.format(a, b)
    if old.get('code') and new.get('code'):
        return '' if old['code'] == new['code'] else CODE_DIFFERS_TEXT
    if a and a == b and a != SOURCE_CHECKOUT and old.get('code') == new.get('code'):
        return ''
    return VERSION_UNKNOWN_TEXT


def engine_version():
    try:
        from importlib.metadata import version
        pkg = version('physicroll')
    except Exception:                                   # source checkout without metadata
        pkg = SOURCE_CHECKOUT
    return {'package': pkg, 'case_schema': bd.CASE_SCHEMA_V2, 'status': bd.STATUS,
            'plain_schema': bpl.SCHEMA, 'code': code_state()}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _dump(obj):
    return json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + '\n'


def _dump_compact(obj):
    """``summary.json``: the app's own data, written without indentation (SPEC28 package 8: a
    third of its size was spaces); a summary stored indented earlier reads the same."""
    return json.dumps(obj, separators=(',', ':'), sort_keys=True, allow_nan=False) + '\n'


def load_worked_examples(directory=SCENARIOS_DIR):
    """The demo scenarios of a source checkout ({example id: case}); {} in a wheel install."""
    out = {}
    for pid, filename, _, _ in bpl.WORKED_EXAMPLES + bpl.SETUP_EXAMPLES:
        path = Path(directory) / filename
        try:
            out[pid] = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
    return out


class RequestError(Exception):
    """An error with an HTTP status and a plain message for the page."""

    def __init__(self, status, text, question=None, step=None, extra=None, code=None,
                 engine=None):
        super().__init__(text)
        self.status, self.text, self.question, self.step = status, text, question, step
        self.extra = extra or {}
        self.code = code                # SPEC28 4.2: 'token' for a refused session token
        self.engine = engine            # the engine's own words behind the general sentence

    def body(self):
        error = {'text': self.text, 'question': self.question, 'step': self.step}
        if self.code is not None:
            error['code'] = self.code
        return dict({'error': error}, **self.extra)


class RunStore:
    """Runs on disk plus the one-worker queue that executes them."""

    def __init__(self, root, worked_examples=None, engine=None, quiet=False, summarise=None):
        self.quiet = quiet
        self.logger = None              # desktop mode (SPEC28 package 1): tracebacks to the log too
        self.desktop = False            # desktop mode (SPEC28 7.9): the error texts name the log
        self.summarise = summarise or bpl.plain_summary
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.runs = {}
        self.engine_logged = set()       # engine texts already written to the log
        self.stage_of = {}               # run id -> index of the stage the engine is in
        self.skipped = 0
        # SPEC28 4.3: the last start request ids with the run each started; one start at a time
        self.requests = OrderedDict()
        self.start_lock = threading.Lock()
        self.queue = queue.Queue()
        self.engine = engine or bd.diagnose
        self.presets = {p['id']: p for p in bpl.presets(
            load_worked_examples() if worked_examples is None else worked_examples)}
        self._load()
        self.stopping = threading.Event()
        self.worker = threading.Thread(target=self._work, name='band-app-worker', daemon=True)
        self.worker.start()

    # ------------------------------------------------------------------ disk
    def _folder(self, run_id):
        if not isinstance(run_id, str) or RUN_ID.fullmatch(run_id) is None:
            raise RequestError(404, NO_RUN_TEXT)
        folder = self.root / run_id
        if folder.parent != self.root:
            raise RequestError(404, NO_RUN_TEXT)
        return folder

    def _load(self):
        for item in sorted(self.root.iterdir()):
            if item.name.startswith(TRASH_PREFIX):
                self._remove_trash(item)      # a delete the app was closed during
                continue
            if not item.is_dir() or RUN_ID.fullmatch(item.name) is None:
                continue
            try:
                meta = json.loads((item / 'meta.json').read_text(encoding='utf-8'))
                if not isinstance(meta, dict) or meta.get('id') != item.name:
                    raise ValueError('meta.json does not belong to this folder')
            except (OSError, ValueError):
                self.skipped += 1
                continue
            if meta.get('way_in') == 'setup' and 'along_coil' not in meta:
                # a run stored before the key existed: read from its case, in memory only (its
                # expected time is taken from runs of the same kind)
                try:
                    case = json.loads((item / 'case.json').read_text(encoding='utf-8'))
                    meta['along_coil'] = bool(bpl.along_coil_asked(case))
                except (OSError, ValueError, TypeError, KeyError, AttributeError):
                    meta['along_coil'] = False
            if meta.get('way_in') == 'setup' and 'recipe' not in meta:
                try:                                  # SPEC27 package 7, as "along_coil"
                    case = json.loads((item / 'case.json').read_text(encoding='utf-8'))
                    meta['recipe'] = bool(bpl.recipe_asked(case))
                except (OSError, ValueError, TypeError, KeyError, AttributeError):
                    meta['recipe'] = False
            if meta.get('status') in ('queued', 'running'):
                meta['status'] = 'interrupted'
                meta['error'] = {'text': 'The app was closed before this run finished. '
                                         'Start it again.', 'question': None,
                                 'step': None}
                try:
                    _save_complete(item / 'meta.json', _dump(meta))
                except OSError:
                    pass
            self.runs[item.name] = meta

    def log_exception(self):
        if not self.quiet:
            traceback.print_exc(file=sys.stderr)
        if self.logger is not None:     # a program without a console has no stderr to print to
            self.logger.exception('band app: internal error')

    def log_engine(self, exc):
        """The engine's own words behind a refusal that says them in a general sentence only
        (issue 88, family 11), each once per start of the app."""
        text = getattr(exc, 'engine', None)
        if not text or text in self.engine_logged or len(self.engine_logged) >= ENGINE_LOG_MAX:
            return
        self.engine_logged.add(text)
        line = f'band app: refused answer, in the words of the engine: {text}'
        if self.logger is not None:
            self.logger.info('%s', line)
        elif not self.quiet:
            print(line, file=sys.stderr)

    def _write(self, run_id, name, content):
        # On Windows a file being read at that moment (or held by a virus scanner) can make the
        # atomic replace fail briefly with PermissionError: retry a few times.
        for attempt in range(WRITE_RETRIES):
            try:
                _save_complete(self.root / run_id / name, content)
                return
            except PermissionError:
                if attempt == WRITE_RETRIES - 1:
                    raise
                time.sleep(0.05 * (attempt + 1))

    def _save_meta(self, meta):
        self._write(meta['id'], 'meta.json', _dump(meta))

    # ------------------------------------------------------------------ inputs
    def run_preset(self, run_id):
        """An earlier run's stored case as a starting point (variants, updates, reruns and
        runs from an opened case file are reopened on their own case, never on another mill)."""
        if not isinstance(run_id, str) or RUN_ID.fullmatch(run_id) is None:
            raise RequestError(400, RUN_UNREADABLE_TEXT, 'preset', 'mill')
        with self.lock:
            meta = copy.deepcopy(self.runs.get(run_id))
        try:
            case = json.loads((self._folder(run_id) / 'case.json').read_text(encoding='utf-8'))
            bpl.check_spray_bounds(case)                # issue 93: before the engine's layout
            bd.validate_case(case)
        except (OSError, ValueError, TypeError, KeyError, ArithmeticError, RequestError):
            raise RequestError(409, RUN_UNREADABLE_TEXT, 'preset', 'mill')
        from_file = bool(meta) and meta.get('preset') == 'case_file'
        name = case.get('name') or 'unnamed'
        label = (f'the case file you opened ("{name}")' if from_file
                 else f'the earlier run "{name}"')
        return {'id': f'run_{run_id}', 'ref': {'run': run_id}, 'label': label,
                'description': ('The case of an earlier run, as it was run. Values you do not '
                                'change stay as they were in that run.'),
                'kind': 'run', 'generated_by_model': False, 'case': case}

    def preset(self, body):
        pid = body.get('preset')
        if isinstance(pid, dict):
            return self.run_preset(pid.get('run'))
        if pid == 'case_file':
            case = body.get('case_file')
            if not isinstance(case, dict):
                raise RequestError(400, 'Open a case file first, or choose another starting '
                                        'point.', 'preset', 'mill')
            try:
                return bpl.file_preset(case)
            except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
                err = bpl.plain_error(exc, case=case, file=True)
                raise RequestError(400, FILE_REFUSED + err['text'], err['question'],
                                   err['step'], engine=err.get('engine'))
        if pid not in self.presets:
            raise RequestError(400, 'Choose a starting point: a typical mill, a worked example '
                                    'or a case file.', 'preset', 'mill')
        return self.presets[pid]

    @staticmethod
    def reconcile(answers, preset):
        """(answers, notices, patch): dependent answers checked before validation
        (``band_plain.reconcile_answers``); ``patch`` = {question id: new value} of the answers
        that were reset, for the page to apply."""
        try:
            fixed, notices = bpl.reconcile_answers(answers, preset)
        except (ValueError, TypeError, KeyError, ArithmeticError):
            return answers, [], {}
        return fixed, notices, _answers_patch(answers, fixed)

    @classmethod
    def check(cls, answers, preset, edit=None):
        """The /api/case/check and /api/case/edit answer: the built case, the drawing model
        computed from it (``band_plain.drawing_model``) with its key, the reconciliation
        notices and the answers patch the page applies (an edit's new nozzle marks included)."""
        new = answers
        if edit is not None:
            fixed, _, _ = cls.reconcile(answers, preset)
            try:
                new = bpl.apply_nozzle_edit(fixed, preset, edit)
            except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
                way = (answers if isinstance(answers, dict) else {}).get('way_in')
                err = bpl.plain_error(exc, way, _form_values(fixed, preset))
                raise RequestError(400, err['text'], err['question'], err['step'],
                                   engine=err.get('engine'))
        case, notices, patch = cls.build_case(new, preset)
        model, key = _drawing(case, preset, new.get('way_in') if isinstance(new, dict) else None)
        return {'ok': True, 'case': case, 'origins': bpl.value_origins(case), 'model': model,
                'model_key': key, 'reconciled': notices,
                'answers_patch': _answers_patch(answers, _patched(new, patch))}

    @classmethod
    def build_case(cls, answers, preset, for_run=False):
        """(case, notices, patch). For a run, a pending reset is refused (409) with the
        notices, so a run never starts from answers the person has not seen."""
        fixed, notices, patch = cls.reconcile(answers, preset)
        if for_run and any(n['kind'] == 'reset' for n in notices):
            first = next(n for n in notices if n['kind'] == 'reset')
            raise RequestError(409, first['text'] + ' Check the spray header, then run '
                                    'again.', first['question'],
                               bpl.QUESTION_BY_ID[first['question']].step,
                               extra={'reconciled': notices, 'answers_patch': patch})
        which = bpl.HIDDEN_ALL if for_run else (bpl.HIDDEN_SEE, bpl.HIDDEN_PRODUCT)
        try:
            if isinstance(fixed, dict):       # issue 100: only what the form shows
                fixed = bpl.shown_answers(fixed, preset, which)
            return bpl.case_from_answers(fixed, preset), notices, patch
        except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
            err = bpl.plain_error(exc, (answers or {}).get('way_in')
                                  if isinstance(answers, dict) else None,
                                  _form_values(fixed, preset))
            raise RequestError(400, err['text'], err['question'], err['step'],
                               extra={'reconciled': notices, 'answers_patch': patch},
                               engine=err.get('engine'))

    # ------------------------------------------------------------------ runs
    def submit(self, case, answers, preset, profile, base_run_id=None, changes=None,
               kind=None, estimate=None, name_change=None, change_kind=None, view_pref=None):
        if profile not in bpl.PROFILES:
            raise RequestError(400, 'Choose the quick or the detailed run.')
        way = way_in_of(answers)
        # what the run's depth leaves out of this case, known before it runs (the same rule the
        # run applies), so the waiting view never states a count the result contradicts
        try:
            _, left_out = bpl.apply_profile(case, profile)
        except (KeyError, TypeError, ValueError, AttributeError):
            left_out = None
        run_id = uuid4().hex
        meta = {'id': run_id, 'created': _now(), 'base_run_id': base_run_id,
                'status': 'queued', 'profile': profile,
                'profile_label': bpl.PROFILES[profile]['label'],
                'engine': engine_version(), 'elapsed_s': None, 'preset': preset['id'],
                'preset_label': preset['label'], 'name': case['name'],
                'product': case['material'].get('product'),
                'exit_thickness_m': case['pass']['exit_thickness_m'],
                'orientation': case['observation']['orientation'],
                # issue 95 (rank 2): the kind of fault, only when it is not bands
                **({'fault_kind': case['observation']['fault_kind']}
                   if case['observation'].get('fault_kind') else {}),
                'synthetic': case['synthetic'], 'changes': changes or [],
                'leaders': [], 'trust': None, 'error': None, 'way_in': way,
                # interface review package 3: what makes runs "of the same kind" for the
                # expected time (a set-up check with "Along the coil" takes longer)
                'along_coil': way == 'setup' and bool(bpl.along_coil_asked(case)),
                # SPEC27 package 7: a set-up check that proposes the passes takes longer
                'recipe': way == 'setup' and bool(bpl.recipe_asked(case))}
        if name_change:                               # A10: "exit speed 700 m/min"
            meta['name_change'] = name_change
        if left_out is not None:
            meta['left_out'] = left_out
        if change_kind:                               # 'rerun', 'update' or 'what_if'
            meta['change_kind'] = change_kind
        if kind:                                      # SPEC24 package 10: 'sensitivity'
            meta['kind'] = kind
            meta['estimate'] = estimate
        stored = {'preset': preset['id'], 'preset_ref': preset.get('ref'), 'profile': profile,
                  # issue 100: only the answers to questions the form showed
                  'answers': bpl.shown_answers(answers, preset), 'base_run_id': base_run_id,
                  'changes': changes or []}
        if way == 'setup' and view_pref is not None:
            # SPEC28 package 9 (A4): the set-up view chosen, beside the answers (never in them)
            meta['view_pref'] = view_pref
            stored['display'] = {'setup_view': view_pref}
        (self.root / run_id).mkdir()
        self._write(run_id, 'answers.json', _dump(stored))
        self._write(run_id, 'case.json', _dump(case))
        with self.lock:
            self.runs[run_id] = meta
            self._save_meta(meta)
        self.queue.put(run_id)
        return run_id

    def cancel(self, run_id):
        self._folder(run_id)
        with self.lock:
            meta = self.runs.get(run_id)
            if meta is None:
                raise RequestError(404, NO_RUN_TEXT)
            if meta['status'] != 'queued':
                raise RequestError(409, 'Only a run that is still waiting can be cancelled.')
            meta['status'] = 'cancelled'
            self._save_meta(meta)
        return meta

    def _view(self, meta, now):
        """A record as the page reads it (call with the lock held): a copy without the monotonic
        clock, ``elapsed_s`` up to now for a running run (SPEC28 4.4: the same in the list as in
        the status) and ``base_deleted`` when the run it was made from is no longer in the runs
        folder (SPEC28 4.7)."""
        out = copy.deepcopy(meta)
        started = out.pop('started_monotonic', None)
        if out.get('status') == 'running' and started is not None:
            out['elapsed_s'] = round(now - started, 1)
        base = out.get('base_run_id')
        if base:
            out['base_deleted'] = base not in self.runs
        shown = bpl.run_name(out)                     # issue 100: a run without a name
        if shown:
            out.update(name=shown, stored_name=meta.get('name'))
        return out

    def get(self, run_id):
        self._folder(run_id)
        with self.lock:
            meta = self.runs.get(run_id)
            if meta is None:
                raise RequestError(404, NO_RUN_TEXT)
            return self._view(meta, time.monotonic())

    def read_json(self, run_id, name):
        try:
            return json.loads((self._folder(run_id) / name).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            raise RequestError(404, 'This run has no such file.')

    def _newest(self):
        """The records themselves, newest first (call with the lock held; never changed)."""
        return sorted(self.runs.values(), key=lambda m: m.get('created') or '', reverse=True)

    def list(self, limit=None):
        """The runs as the page reads them, newest first; the newest ``limit`` only if given."""
        return self.list_page(limit)[0]

    def list_page(self, limit=None):
        """(the newest ``limit`` runs as the page reads them, the number of runs stored)."""
        with self.lock:
            now = time.monotonic()
            newest = self._newest()
            shown = newest if limit is None else newest[:limit]
            return [self._view(m, now) for m in shown], len(newest)

    def children(self, run_id, kind):
        """The second-step runs of ``kind`` made from ``run_id`` (id, status, times), newest
        first, read without copying every record."""
        with self.lock:
            return [{k: m.get(k) for k in ('id', 'status', 'created', 'finished')}
                    for m in self._newest()
                    if m.get('kind') == kind and m.get('base_run_id') == run_id]

    def busy(self):
        """The ids of the runs waiting or running."""
        with self.lock:
            return [i for i, m in self.runs.items() if m.get('status') in ('queued', 'running')]

    # ------------------------------------------------------------------ start once, delete
    def start_once(self, request_id, start):
        """SPEC28 4.3: ``start()`` (which submits one run and returns its id) unless
        ``request_id`` is one of the last ``REQUESTS_KEPT`` ids: then the id of the run it started,
        and nothing is started. A start that is refused is not remembered (a retry builds again).
        Starts are made one at a time, so a repeat that arrives while the first is still being
        built waits for it."""
        if request_id is None:
            return start()
        if not isinstance(request_id, str) or REQUEST_ID.fullmatch(request_id) is None:
            raise RequestError(400, REQUEST_ID_TEXT)
        with self.start_lock:
            known = self.requests.get(request_id)
            if known is not None:
                self.requests.move_to_end(request_id)
                return known
            run_id = start()
            self.requests[request_id] = run_id
            while len(self.requests) > REQUESTS_KEPT:
                self.requests.popitem(last=False)
            return run_id

    def set_view(self, run_id, setup_view):
        """SPEC28 package 9 (A4): the set-up view chosen on the result, kept as ``view_pref``
        in the run's ``meta.json``. Any status (a waiting or running run too); no engine run;
        a run of the cause-finding path is refused (409), another value (400)."""
        if setup_view not in bpl.SETUP_VIEWS:
            raise RequestError(400, VIEW_TEXT)
        self._folder(run_id)
        with self.lock:
            meta = self.runs.get(run_id)
            if meta is None:
                raise RequestError(404, NO_RUN_TEXT)
            if meta.get('way_in') != 'setup':
                raise RequestError(409, VIEW_NOT_SETUP_TEXT)
            meta['view_pref'] = setup_view
            self._save_meta(meta)
        return {'ok': True, 'id': run_id, 'view_pref': setup_view}

    def compare(self, ids):
        """SPEC28 package 9 (T8): two finished runs of the cause-finding path, older first,
        and what changed from the older to the newer (``band_plain.compare_summaries``, the
        words of an update's comparison)."""
        if not isinstance(ids, list) or len(ids) != 2 or ids[0] == ids[1] or \
                not all(isinstance(i, str) for i in ids):
            raise RequestError(400, COMPARE_FORM_TEXT)
        metas = [self.get(i) for i in ids]
        if any(m.get('status') != 'done' or (m.get('way_in') or 'causes') != 'causes'
               or m.get('summary_error') for m in metas):
            raise RequestError(409, COMPARE_KIND_TEXT)
        sums = [self.read_json(i, 'summary.json') for i in ids]
        if any(s_.get('schema') != bpl.SCHEMA or s_.get('way_in') == 'setup'
               or not isinstance(s_.get('causes'), list) for s_ in sums):
            raise RequestError(409, COMPARE_KIND_TEXT)
        pairs = sorted(zip(metas, sums), key=lambda x: x[0].get('created') or '')
        (m0, s0), (m1, s1) = pairs
        return {'ok': True, 'runs': [m0['id'], m1['id']],
                'comparison': bpl.compare_summaries(s0, s1),
                'version_note': version_note(m0.get('engine'), m1.get('engine'))}

    def delete(self, run_id):
        """SPEC28 4.7 (O11): remove one finished, failed, cancelled or interrupted run: its folder
        (found only by the id pattern, directly under the runs folder) is first renamed to a
        trash name in the runs folder, so it is never listed again, then removed; then the
        record. A waiting or running run is refused (409), as is a folder that cannot be moved
        (a file in it in use). Runs made from it stay (``base_deleted``)."""
        folder = self._folder(run_id)
        with self.lock:
            meta = self.runs.get(run_id)
            if meta is None:
                raise RequestError(404, NO_RUN_TEXT)
            if meta.get('status') in ('queued', 'running'):
                raise RequestError(409, DELETE_BUSY_TEXT)
            trash = self.root / f'{TRASH_PREFIX}{run_id}-{uuid4().hex[:8]}'
            try:
                folder.rename(trash)
            except FileNotFoundError:            # the folder was removed by hand: the record goes
                trash = None
            except OSError:
                raise RequestError(409, DELETE_IN_USE_TEXT)
            del self.runs[run_id]
        if trash is not None:
            self._remove_trash(trash)
        return {'ok': True, 'id': run_id}

    def _remove_trash(self, path):
        """Remove a deleted run's folder under its trash name; a link is unlinked, never
        followed; what cannot be removed now is tried again at the next start."""
        if path.parent != self.root or not path.name.startswith(TRASH_PREFIX):
            return
        try:
            if path.is_symlink() or not path.is_dir():
                path.unlink()
            else:
                shutil.rmtree(path)
        except OSError:
            pass

    @staticmethod
    def kind_of(meta):
        """What makes two runs "of the same kind" for the expected time: the way in, the step
        (the table or the second step), the depth (quick or detailed) and, on the set-up path,
        whether "Along the coil" is computed and whether the passes are proposed."""
        way = meta.get('way_in') or 'causes'
        return (way, meta.get('kind') or 'table', meta.get('profile'),
                bool(meta.get('along_coil')) if way == 'setup' else False,
                bool(meta.get('recipe')) if way == 'setup' else False)

    def estimate(self, meta):
        """The expected time of a waiting or running run (interface review package 3,
        finding 4), from the app's own records only: the time the last finished run of the same
        kind took; for the second step of a set-up check with no such run, the estimate its
        offer formed from the table run; else no estimate."""
        key = self.kind_of(meta)
        found = self._last_done(meta['id'], key)
        if found is not None:
            return bpl.wait_estimate(found, 'last')
        planned = (meta.get('estimate') or {}).get('seconds') if meta.get('kind') else None
        if planned:
            return bpl.wait_estimate(planned, 'plan')
        if key[4] and key[1] == 'table':
            # SPEC27 package 7 (L-APP-15): a first proposal: the last set-up run of the same
            # kind without one, plus the added time measured once on the worked example
            plain = key[:4] + (False,)
            base = self._last_done(meta['id'], plain)
            return bpl.wait_estimate([base, bpl.RECIPE_ADDED_S.get(meta.get('profile'),
                                                                   bpl.RECIPE_ADDED_S['quick'])],
                                     'recipe')
        return bpl.wait_estimate()

    def _last_done(self, run_id, key):
        """The time the newest finished run of kind ``key`` (not ``run_id``) took, or None;
        the records are read in place (SPEC28 4.7: no copy of every record per poll)."""
        with self.lock:
            for m in self._newest():
                el = m.get('elapsed_s')
                if (m.get('id') != run_id and m.get('status') == 'done'
                        and isinstance(el, (int, float)) and not isinstance(el, bool) and el > 0
                        and self.kind_of(m) == key):
                    return el
        return None

    def queue_position(self, run_id):
        with self.lock:
            waiting = sorted((m['created'], i) for i, m in self.runs.items()
                             if m['status'] == 'queued')
        ids = [i for _, i in waiting]
        return ids.index(run_id) + 1 if run_id in ids else None

    # ------------------------------------------------------------------ the stage of a run
    def _reached(self, run_id, stage):
        """The engine is at ``stage`` of the run (issue 97; kept in memory only). A stage never
        goes back; one that is not in the run's list is ignored."""
        with self.lock:
            ids = [i for i, _ in run_stages(self.runs.get(run_id) or {})]
            if stage in ids and ids.index(stage) >= self.stage_of.get(run_id, 0):
                self.stage_of[run_id] = ids.index(stage)

    def stage(self, meta):
        """The stages of a waiting or running run and the index of the one the engine said it is
        in (None while the run waits); None for a run without stages."""
        names = run_stages(meta)
        if not names:
            return None
        with self.lock:
            at = self.stage_of.get(meta['id'], 0)
        return {'index': at if meta['status'] == 'running' else None,
                'list': [{'id': i, 'name': n} for i, n in names]}

    # ------------------------------------------------------------------ worker
    def _work(self):
        while not self.stopping.is_set():
            try:
                run_id = self.queue.get(timeout=0.2)
            except queue.Empty:
                continue
            try:
                self._run(run_id)
            except Exception:                         # the queue must survive anything
                self.log_exception()
                self._fail(run_id, {'text': error_text(INTERNAL_ERROR_TEXT, self.desktop),
                                    'question': None, 'step': None})
            finally:
                with self.lock:
                    self.stage_of.pop(run_id, None)
                self.queue.task_done()

    def _fail(self, run_id, error):
        with self.lock:
            meta = self.runs.get(run_id)
            if meta is None:
                return
            if meta.get('started_monotonic') is not None:
                meta['elapsed_s'] = round(time.monotonic() - meta.pop('started_monotonic'), 1)
            meta['status'] = 'failed'
            meta['error'] = error
            try:
                self._save_meta(meta)
            except OSError:
                pass

    def _run(self, run_id):
        with self.lock:
            meta = self.runs.get(run_id)
            if meta is None or meta['status'] != 'queued':
                return
            meta['status'] = 'running'
            meta['started'] = _now()
            meta['started_monotonic'] = time.monotonic()
            self._save_meta({k: v for k, v in meta.items() if k != 'started_monotonic'})
        case = self.read_json(run_id, 'case.json')
        engine_case, left_out = bpl.apply_profile(case, meta['profile'])
        setup = meta.get('way_in') == 'setup'
        if not setup and bpl.along_coil_asked(engine_case):
            # SPEC25 package 9: "Along the coil" is a card of the set-up path; the cause-finding
            # run does not compute it (the page says it is offered there); the case is kept
            engine_case['setup_check']['along_coil'] = None
        t_engine = time.monotonic()
        try:
            # SPEC24 package 10: a set-up check runs on the engine's set-up path
            with run_stage.listening(lambda stage: self._reached(run_id, stage)):
                result = (self.engine(engine_case, path='setup') if setup
                          else self.engine(engine_case))
            engine_s = time.monotonic() - t_engine
        except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
            self.log_exception()
            err = bpl.plain_error(exc, 'setup' if setup else None, case=case)
            self._fail(run_id, {'text': err['text'], 'question': err['question'],
                                'step': err['step']})
            return
        self._reached(run_id, 'report')
        # the engine result and the engineering report are kept whatever happens next
        self._write(run_id, 'result.json', bd.result_json(result))
        report_ok = True
        try:
            with vparts.guarded(self.log_exception):      # issue 100: part by part
                report = render_band_report(result, {
                    # issue 88: the run's own record, so a report says when it ran and with what
                    'date': meta.get('created'),
                    'version': (meta.get('engine') or {}).get('package'),
                    'code': (meta.get('engine') or {}).get('code')})
            self._write(run_id, 'report.html', report)
        except Exception:                             # keep the result; say so on the page
            self.log_exception()
            report_ok = False
        summary, summary_error = None, None
        try:
            with vparts.guarded(self.log_exception) as failed:
                summary = self.summarise(result, case, bpl.value_origins(case),
                                         own_mill=not case['synthetic'])
            if failed:                                # only when a part could not be drawn
                summary['failed_parts'] = [vparts.failed_text(t) for t in failed]
            summary['profile'] = {'id': meta['profile'], 'label': meta['profile_label'],
                                  'left_out': left_out,
                                  'description': bpl.PROFILES[meta['profile']]['description']}
            if setup:
                # the cost of Part B, from the plan of the run and the time this table took
                summary['sensitivity_offer'] = bpl.sensitivity_offer(result, case, engine_s)
            base = meta.get('base_run_id')
            if base and not setup:
                try:
                    old = self.read_json(base, 'summary.json')
                    # issue 95 (rank 2): a run of another kind of fault has no band shortlist
                    # to compare (nor has one made from it)
                    summary['compared_with_base'] = (
                        None if old.get('fault_kind') or summary.get('fault_kind') else
                        dict(bpl.compare_summaries(old, summary), base_run_id=base,
                             version_note=version_note((self.get(base) or {}).get('engine'),
                                                       meta.get('engine'))))
                except RequestError:
                    summary['compared_with_base'] = None
            self._write(run_id, 'summary.json', _dump_compact(summary))
        except Exception:                             # traceback to the console only
            self.log_exception()
            summary = None
            summary_error = error_text(SUMMARY_ERROR_TEXT, self.desktop)
        with self.lock:
            meta['elapsed_s'] = round(time.monotonic() - meta.pop('started_monotonic'), 1)
            meta['status'] = 'done'
            meta['finished'] = _now()
            meta['summary_error'] = summary_error
            meta['report_available'] = report_ok
            if summary is not None and setup:
                # issue 88 (family 11): the few words "Previous runs" shows as its result
                meta['headline'] = (bpl.run_result_words(summary['setup_view'])
                                    or summary['headline']['text'])
            elif summary is not None and summary.get('fault_kind'):
                # issue 95 (rank 2): the one cause that fits best, if any
                best = summary['fault_view']['best_id']
                meta['leaders'] = [{'id': r['id'], 'name': r['name']}
                                   for r in summary['fault_view']['rows'] if r['id'] == best]
                meta['trust'] = summary['trust']['level']
                meta['headline'] = summary['headline']['text']
            elif summary is not None:
                meta['leaders'] = [{'id': c['id'], 'name': c['name']}
                                   for c in summary['causes'] if c['leading']]
                meta['trust'] = summary['trust']['level']
                meta['headline'] = summary['headline']['text']
            else:
                meta['leaders'] = [{'id': h, 'name': bpl.CAUSES.get(h, (h,))[0]}
                                   for h in result.get('leading_hypotheses') or []]
            self._save_meta(meta)

    def stop(self, timeout=5):
        """Stop the worker: it takes no further run and ends once the run it computes (if any)
        has finished. Waits up to ``timeout`` seconds for that (SPEC28 7.6: the installed program
        waits about one second and then ends a run's pool workers itself)."""
        self.stopping.set()
        self.worker.join(timeout=timeout)


# ============================================================================= meta for the page
def _tool_words():
    """The tool and its version, as a data sheet names it."""
    v = engine_version()
    pkg = v.get('package') if isinstance(v, dict) else v
    return f'physicroll {pkg}'


def _products():
    groups = {}
    for p in bprod.products():
        groups.setdefault(p.family, []).append({'id': p.id, 'name': p.name,
                                                'family': p.family})
    return [{'family': fam, 'label': dict(bpl.QUESTION_BY_ID['product'].choices)[
        items[0]['id']].split(':')[0], 'products': items} for fam, items in groups.items()]


def _drawing(case, preset, way_in=None):
    """(drawing model, key): what the page draws for a built case and a short key of its
    canonical JSON, so the page can redraw whenever the model differs from the one drawn."""
    model = bpl.drawing_model(case, preset.get('label'), way_in)
    canon = json.dumps(model, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return model, hashlib.sha256(canon.encode()).hexdigest()[:20]


def _form_values(answers, preset):
    """The answers the form holds ({question id: value in its units}): the starting point's
    with the given ones over them, for a message that names another answer's value (D1)."""
    try:
        out = dict(bpl.answers_from_case(preset['case'])['values'])
    except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
        out = {}
    vals = (answers or {}).get('values') if isinstance(answers, dict) else None
    if isinstance(vals, dict):
        out.update({k: v for k, v in vals.items() if v is not None})
    return out


def _answers_patch(before, after):
    """{question id: new value} for every answer that differs between two answer sets."""
    a = (before or {}).get('values') or {} if isinstance(before, dict) else {}
    b = (after or {}).get('values') or {} if isinstance(after, dict) else {}
    return {k: b.get(k) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}


def _patched(answers, patch):
    out = copy.deepcopy(answers) if isinstance(answers, dict) else {}
    out.setdefault('values', {}).update(patch)
    return out


def _example_change(preset, answers):
    """A10: the changed value of a run of a worked example whose name was left as the
    example's (shown with the name in "Previous runs"); None otherwise."""
    if preset.get('kind') != 'example' or not isinstance(answers, dict):
        return None
    if (answers.get('name') or '') != preset.get('label'):
        return None
    try:
        return bpl.example_change_words(bpl.answers_from_case(preset['case']), answers)
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


def _preset_info(p):
    case = p['case']
    out = {'id': p['id'], 'label': p['label'], 'description': p['description'],
           'kind': p['kind'], 'generated_by_model': p['generated_by_model'],
           'answers': bpl.answers_from_case(case), 'way_in': p.get('way_in'),
           'sensitivity_asked': bpl.sensitivity_asked(case),
           'along_coil_asked': bpl.along_coil_asked(case),
           'recipe_asked': bpl.recipe_asked(case)}
    out['model'], out['model_key'] = _drawing(case, p, p.get('way_in'))
    return out


_ICON = []
_VENDOR = {}


def vendor_file(name):
    """The bytes of one vendored file of ``VENDOR_FILES`` (read once from the package)."""
    if name not in VENDOR_FILES:
        raise ValueError('not a vendored file')
    if name not in _VENDOR:
        from importlib.resources import files
        _VENDOR[name] = files('physicroll').joinpath('_resources', 'vendor', name).read_bytes()
    return _VENDOR[name]


def app_icon():
    """The bytes of the app's icon (``_resources/app/favicon.ico``, read once)."""
    if not _ICON:
        _ICON.append(ICON_PATH.read_bytes())
    return _ICON[0]


def page_meta(store, desktop=None):
    out = _page_meta(store)
    if desktop is not None:             # SPEC28 package 1: only for the installed program
        out['desktop'] = {k: desktop.get(k) for k in DESKTOP_META_KEYS}
    return out


def _page_meta(store):
    # issue 99: the app's name and its standing lines, beside the engine's version
    app = {'name': APP_NAME, 'subtitle': APP_SUBTITLE, 'line': APP_LINE,
           'sentence': APP_SENTENCE}
    return {'engine': dict(engine_version(), app=app), 'steps': [{'id': i, 'label': lab}
                                                  for i, lab in bpl.STEPS],
            'questions': bpl.questions(), 'units': {k: v[0] for k, v in bpl.UNITS.items()},
            'presets': [_preset_info(p) for p in store.presets.values()],
            'worked_examples_available': any(p['kind'] == 'example'
                                             for p in store.presets.values()),
            'products': _products(), 'profiles': bpl.PROFILES, 'stages': list(STAGES),
            'causes': {k: {'name': v[0], 'description': v[1], 'pictogram': v[2]}
                       for k, v in bpl.CAUSES.items()},
            'glossary': bpl.GLOSSARY, 'standing_words': bpl.STANDING_WORDS,
            'addon_groups': [{'id': g[0], 'title': g[1], 'help': g[2], 'questions': list(g[3]),
                              'subheadings': [{'title': t, 'questions': list(qs)} for t, qs in
                                              bpl.ADDON_SUBHEADINGS.get(g[0], ())]}
                             for g in bpl.ADDON_GROUPS],
            'sections': list(bpl.SECTIONS),
            # interface review package 3 (finding 5): the worked examples under the front cards
            'front_examples': [{'id': pid, 'words': words, 'way_in': store.presets[pid].get(
                'way_in')} for pid, words in bpl.FRONT_EXAMPLES if pid in store.presets],
            'front_examples_lead': bpl.FRONT_EXAMPLES_LEAD,
            # SPEC24 package 10: the front screen and the set-up path
            'ways_in': [{'id': w[0], 'title': w[1], 'sentence': w[2], 'first_step': w[3],
                         **bpl.way_front(w[0])}
                        for w in bpl.WAYS_IN],
            'setup_steps': list(bpl.SETUP_STEPS),
            'setup_addon_groups': [{'id': g[0], 'title': g[1], 'help': g[2],
                                    'questions': list(g[3]),
                                    # issue 95 rank 9: which products some of them are for
                                    'show_rules': bpl.show_rule_data(),
                                    'subheadings': [{'title': t, 'questions': list(qs)} for t, qs
                                                    in bpl.SETUP_ADDON_SUBHEADINGS.get(g[0],
                                                                                       ())]}
                                   for g in bpl.SETUP_ADDON_GROUPS],
            # SPEC25 package 9: the three folds of "Your mill" on the set-up path
            'setup_mill_folds': [{'id': g[0], 'title': g[1], 'help': g[2],
                                  'questions': list(g[3]),
                                  'subheadings': [{'title': t, 'questions': list(qs)} for t, qs
                                                  in bpl.SETUP_MILL_SUBHEADINGS.get(g[0], ())]}
                                 for g in bpl.SETUP_MILL_FOLDS],
            # SPEC27 package 7: "Propose passes for me" and "Your recipe values" (their own
            # table: never part of the cause-finding path's questions)
            'recipe_questions': [q.to_dict() for q in bpl.RECIPE_QUESTIONS],
            'recipe_folds': [{'id': g[0], 'title': g[1], 'help': g[2], 'questions': list(g[3]),
                              'subheadings': [{'title': t, 'questions': list(qs)} for t, qs in
                                              bpl.RECIPE_FOLD_SUBHEADINGS.get(g[0], ())]}
                             for g in bpl.RECIPE_FOLDS],
            'recipe_route_wording': bpl.RECIPE_ROUTE_WORDING,
            'last_pass': {'title': bpl.LAST_PASS_TITLE,
                          'choices': [{'value': v, 'label': w} for v, w in bpl.LAST_PASS_CHOICES]},
            # SPEC28 package 9: the set-up view (a display choice, its own table: never part of
            # the questions) and the interactive tables with the controls each shows (A5)
            'display_questions': [dict(q) for q in bpl.DISPLAY_QUESTIONS],
            'result_tables': [{'id': t[0], 'number': t[1], 'title': t[2]}
                              for t in bpl.RESULT_TABLES],
            'result_controls': [dict(c, tables=list(c['tables']),
                                     **({'charts': list(c['charts'])} if 'charts' in c else {}))
                                for c in bpl.RESULT_CONTROLS],
            # SPEC28 package 10: the chart families a chart control may name
            'result_charts': [{'id': t[0], 'title': t[1]} for t in bpl.RESULT_CHARTS],
            # SPEC29 package 19 (O16): the typical spray headers of the fill-in link in "Spray
            # header" (not questions; only spray answers, each marked typical)
            'typical_headers': bpl.typical_headers(),
            # SPEC28 4.5: the page holds the set-up check while the product is empty and shows
            # this (the words the check would answer with)
            'setup_words': dict(bpl.SETUP_WORDS, product_required=bpl.PRODUCT_REQUIRED_TEXT),
            'setup_stages': list(bpl.SETUP_STAGES),
            # SPEC26 package 3: the estimated flow stress the route offers, per product
            'route_estimates': {p.id: bpl.route_estimate(p.id) for p in bprod.products()},
            'route_estimate_no_product': bpl.ESTIMATE_NO_PRODUCT,
            'pass_estimate_words': bpl.PASS_ESTIMATE_WORDS,
            'sensitivity_stages': list(bpl.SENSITIVITY_STAGES),
            'weak_nozzle_level': bpl.WEAK_NOZZLE_LEVEL,
            'trust_rule': bpl.TRUST_RULE, 'limitations': list(bpl.STANDING_LIMITATIONS),
            # issue 97: the places of the 3D view's schematic mill and what belongs to each
            'mill_places': bpl.mill_places(),
            'status_words': 'Screening result from a model that has not been compared with '
                            'plant data: a shortlist of causes that fit, not a finding.'}


# ============================================================================= server
def make_server(runs_dir, port=0, worked_examples=None, engine=None, quiet=False,
                summarise=None, desktop=None):
    """Create the server (bound to 127.0.0.1). The caller owns serve_forever / shutdown /
    server_close; ``server.store.stop()`` stops the worker.

    ``desktop`` (SPEC28 package 1, set only by ``physicroll.band_desktop``): a dict with the
    keys of ``DESKTOP_META_KEYS``. With it the server adds ``POST /api/quit`` (behind the same
    host, origin and token checks: answers 200, then shuts the server down from another thread
    and stops the run store; ``server.quit_requested`` is set), ``meta.desktop``, a log line
    per page load, and internal errors go to the ``logging`` module as well as to the console.
    SPEC28 package 7 adds, in desktop mode only: ``POST /api/alive`` and ``server.heard`` (when
    a page was last heard from), ``POST /api/open-folder`` (the dict's ``logs_folder`` and
    ``open_folder``, a callable that opens a folder; neither is sent to the page) and the error
    texts that name the log (``error_text``). Without it nothing changes."""
    store = RunStore(runs_dir, worked_examples, engine, quiet, summarise)
    token = secrets.token_urlsafe(32)
    log = logging.getLogger('physicroll.band_app') if desktop is not None else None
    store.logger = log
    store.desktop = desktop is not None
    internal_text = error_text(INTERNAL_ERROR_TEXT, desktop is not None)
    heard = Heard() if desktop is not None else None
    error_limit = ClientErrorLimit()

    def _client_error(raw, body_of):
        """SPEC28 5.1: write one page error report (log in desktop mode, else the console)."""
        if len(raw) > CLIENT_ERROR_MAX_BYTES:
            raise RequestError(413, CLIENT_ERROR_TOO_LARGE_TEXT)
        report = check_client_error(body_of(raw))
        logged, capped = error_limit.allow()
        for line in ([client_error_line(report)] if logged else []) + ([capped] if capped else []):
            if log is not None:
                log.warning('%s', line)
            elif not quiet:
                print(line, file=sys.stderr, flush=True)
        return {'logged': logged}
    quit_requested = threading.Event()

    def _quit():
        server.shutdown()               # waits for serve_forever to return
        store.stop(timeout=1)           # SPEC28 7.6: a run going is not waited for

    def _open_folder(body):
        """SPEC28 7.8: the word names the folder; nothing else is taken from the request."""
        which = body.get('which')
        if set(body) != {'which'} or not isinstance(which, str) or which not in OPEN_FOLDERS:
            raise RequestError(400, OPEN_FOLDER_FORM_TEXT)
        opener = desktop.get('open_folder')
        folder = store.root if which == 'runs' else desktop.get('logs_folder')
        if opener is None or folder is None:
            raise RequestError(404, 'Unknown request.')
        try:
            opener(Path(folder))
        except OSError as exc:
            if log is not None:
                log.warning('the %s folder could not be opened: %s', which, exc)
            raise RequestError(500, OPEN_FOLDER_FAILED_TEXT.format(folder=folder))
        log.info('the %s folder was opened from the page', which)
        return {'ok': True, 'which': which}

    class Handler(BaseHTTPRequestHandler):
        server_version = 'band-app'
        sys_version = ''
        timeout = SOCKET_TIMEOUT_S         # socket timeout for every read (StreamRequestHandler)

        def log_message(self, fmt, *args):            # quiet console; errors still print
            pass

        # -------------------------------------------------------------- helpers
        def _authority_ok(self):
            port_ = self.server.server_port
            hosts = self.headers.get_all('Host', [])
            allowed = {f'127.0.0.1:{port_}', f'localhost:{port_}'}
            if len(hosts) != 1 or hosts[0] not in allowed:
                return False
            origins = self.headers.get_all('Origin', [])
            if len(origins) > 1:
                return False
            if origins and origins[0] not in {'http://' + a for a in allowed}:
                return False
            return True

        def _token_ok(self):
            got = self.headers.get_all(TOKEN_HEADER, [])
            return len(got) == 1 and secrets.compare_digest(got[0].encode(), token.encode())

        def _send(self, status, body, ctype, csp=CSP, extra=None, cache='no-store'):
            data = body if isinstance(body, bytes) else body.encode('utf-8')
            try:
                self.send_response(status)
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Content-Security-Policy', csp)
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Cache-Control', cache)
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('X-Frame-Options', 'DENY')
                if self.close_connection:
                    self.send_header('Connection', 'close')
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass                                    # the client went away: nothing to do

        def _json(self, status, obj):
            self._send(status, json.dumps(obj, allow_nan=False), 'application/json')

        def _error(self, exc):
            store.log_engine(exc)
            self._json(exc.status, exc.body())

        def _read_body(self):
            """Read the request body BEFORE any check that may refuse the request, so the
            client is never answered while it is still sending (which it would see as a reset
            connection instead of the message). Returns (raw bytes, None) or (None, error).
            An oversized body up to DRAIN_LIMIT_BYTES is read and dropped; a larger one, a body
            without a length or one shorter than declared ends the connection after the reply
            (the socket timeout bounds the wait)."""
            if self.headers.get('Transfer-Encoding'):
                self.close_connection = True
                return None, RequestError(411, REQUEST_TEXT)
            text = self.headers.get('Content-Length')
            if text is None:
                return b'', None                      # no body (a GET-like POST)
            try:
                length = int(text)
            except ValueError:
                self.close_connection = True
                return None, RequestError(411, REQUEST_TEXT)
            if length < 0:
                self.close_connection = True
                return None, RequestError(411, REQUEST_TEXT)
            too_large = RequestError(413, 'This file is larger than 1 MB, too large for a case file. '
                                          'Choose a case file this app saved.')
            if length > MAX_BODY_BYTES:
                self.close_connection = True
                if length <= DRAIN_LIMIT_BYTES:
                    left = length
                    try:
                        while left > 0:
                            chunk = self.rfile.read(min(DRAIN_CHUNK_BYTES, left))
                            if not chunk:
                                break
                            left -= len(chunk)
                    except OSError:                   # timeout or reset: reply anyway
                        pass
                return None, too_large
            try:
                raw = self.rfile.read(length)
            except OSError:
                self.close_connection = True
                return None, RequestError(400, REQUEST_TEXT)
            if len(raw) < length:
                self.close_connection = True
                return None, RequestError(400, REQUEST_TEXT)
            return raw, None

        def _body(self, raw):
            ctype = self.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
            if ctype != 'application/json':
                raise RequestError(415, REQUEST_TEXT)
            try:
                data = json.loads(raw.decode('utf-8'))
            except (UnicodeDecodeError, ValueError):
                raise RequestError(400, REQUEST_TEXT)
            if not isinstance(data, dict):
                raise RequestError(400, REQUEST_TEXT)
            return data

        def _route(self):
            parts = [p for p in urlsplit(self.path).path.split('/') if p]
            return parts

        # -------------------------------------------------------------- GET
        def do_GET(self):
            if not self._authority_ok():
                self._json(403, {'error': {'text': ADDRESS_TEXT}})
                return
            parts = self._route()
            try:
                if parts == []:
                    self._send(200, page_html(token), 'text/html; charset=utf-8')
                    if log is not None:
                        heard.mark()
                        log.info('page served (%s)', self.headers.get('User-Agent', '-')[:160])
                    return
                if parts == ['app.js']:
                    self._send(200, APP_JS, 'text/javascript; charset=utf-8')
                    return
                if parts == ['app.css']:
                    self._send(200, APP_CSS, 'text/css; charset=utf-8')
                    return
                if parts == ['favicon.ico']:        # SPEC28 package 4: the app's icon
                    self._send(200, app_icon(), 'image/x-icon', cache=ICON_CACHE)
                    return
                if len(parts) == 2 and parts[0] == 'vendor':   # SPEC28 10.2: a fixed list
                    if parts[1] not in VENDOR_FILES:
                        raise RequestError(404, 'Unknown page.')
                    self._send(200, vendor_file(parts[1]), 'text/javascript; charset=utf-8')
                    return
                if not parts or parts[0] != 'api':
                    raise RequestError(404, 'Unknown page.')
                if not self._token_ok():
                    raise RequestError(403, TOKEN_TEXT, code='token')
                if heard is not None:
                    heard.mark()
                if parts == ['api', 'meta']:
                    self._json(200, page_meta(store, desktop))
                elif parts == ['api', 'runs']:
                    runs, total = store.list_page(self._limit())
                    self._json(200, {'runs': runs, 'total': total,
                                     'skipped_unreadable': store.skipped})
                elif len(parts) == 3 and parts[1] == 'runs':
                    self._json(200, self._status(parts[2]))
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] == 'reopen':
                    self._json(200, self._reopen(parts[2]))
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] in RUN_FILES:
                    folder = store._folder(parts[2])
                    try:
                        data = (folder / parts[3]).read_bytes()
                    except OSError:
                        raise RequestError(404, 'This run has no such file yet. Wait for it to '
                                                'finish.')
                    ctype = RUN_FILES[parts[3]]
                    if ctype == 'text/html':
                        self._send(200, data, 'text/html; charset=utf-8', csp=REPORT_CSP)
                    else:
                        self._send(200, data, ctype + '; charset=utf-8', extra={
                            'Content-Disposition': f'attachment; filename="{parts[3]}"'})
                else:
                    raise RequestError(404, 'Unknown request.')
            except RequestError as exc:
                self._error(exc)
            except Exception:
                store.log_exception()
                self._json(500, {'error': {'text': internal_text}})

        def _limit(self):
            """``?limit=`` of the run list (SPEC28 4.7): 1 to 1000, by default 100."""
            got = parse_qs(urlsplit(self.path).query, keep_blank_values=True).get('limit')
            if not got:
                return RUNS_LISTED
            text = got[-1]
            if not (len(got) == 1 and text.isdigit() and len(text) <= 7 and int(text) >= 1):
                raise RequestError(400, LIMIT_TEXT)
            return min(int(text), RUNS_LISTED_MAX)

        def _status(self, run_id):
            meta = store.get(run_id)
            out = {'run': meta, 'queue_position': store.queue_position(run_id)}
            if meta['status'] in ('queued', 'running'):
                out['estimate'] = store.estimate(meta)
                out['stage'] = store.stage(meta)
            # the second step of a set-up check ("What moves it") started from this run: the
            # result shows it as computed (or in progress) and links to it, never offers it again
            out['sensitivity_runs'] = store.children(run_id, 'sensitivity')
            if meta['status'] == 'done' and not meta.get('summary_error'):
                out['summary'] = store.read_json(run_id, 'summary.json')
            return out

        # -------------------------------------------------------------- POST
        def do_POST(self):
            raw, early = self._read_body()            # first, so no refusal races the client
            if not self._authority_ok():
                self._json(403, {'error': {'text': ADDRESS_TEXT}})
                return
            parts = self._route()
            try:
                if early is not None:
                    raise early
                if not self._token_ok():
                    raise RequestError(403, TOKEN_TEXT, code='token')
                if heard is not None:
                    heard.mark()
                if len(parts) < 2 or parts[0] != 'api':
                    raise RequestError(404, 'Unknown request.')
                if parts == ['api', 'client-error']:     # SPEC28 5.1: at most 4 KiB
                    self._json(200, _client_error(raw, self._body))
                    return
                body = self._body(raw)
                if parts == ['api', 'case', 'check']:
                    self._json(200, store.check(body.get('answers'), store.preset(body)))
                elif parts == ['api', 'case', 'edit']:
                    edit = body.get('edit')
                    if not isinstance(edit, dict):
                        raise RequestError(400, bpl.NOZZLE_EDIT_TEXT, 'nozzle_levels',
                                           'mill')
                    self._json(200, store.check(body.get('answers'), store.preset(body), edit))
                elif parts == ['api', 'case', 'open']:
                    preset = store.preset(dict(body, preset='case_file'))
                    self._json(200, {'ok': True, 'answers': bpl.answers_from_case(
                        preset['case']), 'preset': _preset_info(preset)})
                elif parts == ['api', 'sheet', 'make']:
                    self._sheet_make(body)
                elif parts == ['api', 'sheet', 'read']:
                    self._json(200, self._sheet_read(body))
                elif parts == ['api', 'product-defaults']:
                    self._json(200, self._product_defaults(body))
                elif parts == ['api', 'runs']:
                    self._json(202, {'id': store.start_once(body.get('request_id'),
                                                            lambda: self._start(body))})
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] == 'variant':
                    self._json(202, {'id': store.start_once(
                        body.get('request_id'), lambda: self._variant(parts[2], body))})
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] == 'cancel':
                    self._json(200, {'run': store.cancel(parts[2])})
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] == 'rerun':
                    self._json(202, {'id': store.start_once(
                        body.get('request_id'), lambda: self._rerun(parts[2], body))})
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] == 'sensitivity':
                    self._json(202, {'id': store.start_once(
                        body.get('request_id'), lambda: self._sensitivity(parts[2], body))})
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] == 'view':
                    if set(body) - {'setup_view'}:
                        raise RequestError(400, VIEW_TEXT)
                    self._json(200, store.set_view(parts[2], body.get('setup_view')))
                elif parts == ['api', 'compare']:
                    if set(body) - {'runs'}:
                        raise RequestError(400, COMPARE_FORM_TEXT)
                    self._json(200, store.compare(body.get('runs')))
                elif len(parts) == 4 and parts[1] == 'runs' and parts[3] == 'delete':
                    self._json(200, store.delete(parts[2]))
                elif parts == ['api', 'quit'] and desktop is not None:
                    busy = store.busy()
                    log.info('quit asked from the page%s', f' ({len(busy)} run(s) not finished)'
                             if busy else '')
                    quit_requested.set()
                    self._json(200, {'ok': True, 'unfinished_runs': len(busy)})
                    threading.Thread(target=_quit, name='band-app-quit', daemon=True).start()
                elif parts == ['api', 'alive'] and desktop is not None:
                    self._json(200, {'ok': True})          # SPEC28 7.3: heard (above)
                elif parts == ['api', 'open-folder'] and desktop is not None:
                    self._json(200, _open_folder(body))
                else:
                    raise RequestError(404, 'Unknown request.')
            except RequestError as exc:
                self._error(exc)
            except Exception:
                store.log_exception()
                self._json(500, {'error': {'text': internal_text}})

        def _display(self, body, meta=None):
            """SPEC28 package 9 (A4): the set-up view a start asks for (``display``), else
            the view of the run it is made from; None when neither has one."""
            try:
                v = bpl.display_choice(body.get('display'))
            except ValueError:
                raise RequestError(400, VIEW_TEXT)
            return v if v is not None else (meta or {}).get('view_pref')

        def _start(self, body):
            view = self._display(body)
            preset = store.preset(body)
            answers = body.get('answers')
            case, _, patch = store.build_case(answers, preset, for_run=True)
            answers = _patched(answers, patch)
            return store.submit(case, answers, preset, body.get('profile', 'quick'),
                                name_change=_example_change(preset, answers), view_pref=view)

        # ---------------------------------------------------------- the data sheet (7b)
        def _sheet_answers(self, body):
            answers = body.get('answers')
            if answers is None:
                answers = {}
            if not isinstance(answers, dict) or not isinstance(answers.get('values', {}), dict):
                raise RequestError(400, REQUEST_TEXT)
            return answers, way_in_of(answers)

        def _sheet_make(self, body):
            form = body.get('form')
            if form not in bsheet.FORMS:
                raise RequestError(400, SHEET_FORM_TEXT)
            groups = body.get('groups') or []
            if not isinstance(groups, list) or len(groups) > SHEET_GROUPS_MAX or \
                    not all(isinstance(g, str) for g in groups):
                raise RequestError(400, 'Choose the groups to include from the list.')
            answers, way = self._sheet_answers(body)
            preset = store.preset(body)
            product = (answers.get('values') or {}).get('product')
            sheet = bsheet.make(way, preset, product if isinstance(product, str) else None,
                                groups, answers, tool_version=_tool_words(), made=None)
            data = {'xlsx': bsheet.to_xlsx, 'json': bsheet.to_json,
                    'html': bsheet.to_html}[form](sheet)
            ctype, ext = bsheet.FORMS[form]
            if log is not None:
                log.info('data sheet made: %s, %d bytes, %d rows', form, len(data),
                         len(sheet['rows']))
            extra = {'Content-Disposition': f'attachment; filename="data-sheet-{way}.{ext}"'}
            self._send(200, data, ctype + ('; charset=utf-8' if form != 'xlsx' else ''),
                       csp=REPORT_CSP, extra=extra)

        def _sheet_read(self, body):
            text = body.get('file')
            if not isinstance(text, str) or not text:
                raise RequestError(400, SHEET_FILE_TEXT)
            if len(text) > (bsheet.MAX_FILE_BYTES * 4) // 3 + 8:
                raise RequestError(413, bsheet.TOO_LARGE_TEXT)
            try:
                data = base64.b64decode(text, validate=True)
            except (binascii.Error, ValueError):
                raise RequestError(400, SHEET_FILE_TEXT)
            answers, way = self._sheet_answers(body)
            preset = store.preset(body)

            def check(trial):
                try:
                    store.build_case(trial, preset)
                except RequestError as exc:
                    return (exc.question or '', exc.text)
                return None
            try:
                review = bsheet.judge(bsheet.read(data), answers, preset, way, check=check)
            except bsheet.SheetError as exc:
                if log is not None:
                    log.info('data sheet refused: %d bytes', len(data))
                raise RequestError(413 if str(exc) == bsheet.TOO_LARGE_TEXT else 400, str(exc))
            if log is not None:
                c = review['counts']
                log.info('data sheet read: %s, %d bytes; %d accepted, %d need a look, %d not '
                         'used, %d empty', review['form'], len(data), c['accepted'], c['look'],
                         c['unused'], c['empty'])
            return review

        def _product_defaults(self, body):
            pid = body.get('product')
            if pid not in bprod.product_ids():
                raise RequestError(400, 'Choose a product from the list.', 'product', 'rolling')
            gauges = {}
            for k, qid in (('exit_thickness_m', 'exit_gauge'),
                           ('entry_thickness_m', 'entry_gauge')):
                v = body.get(k)
                if v is not None:
                    if isinstance(v, bool) or not isinstance(v, (int, float)) or not v > 0:
                        raise RequestError(400, 'This gauge is not a number above 0. Enter it in µm.', qid,
                                           'rolling')
                    gauges[k] = float(v)
            try:
                return bpl.product_defaults(pid, **gauges)
            except (ValueError, TypeError, KeyError) as exc:
                raise RequestError(400, 'There are no published values for this product at this '
                                        'gauge. Check the gauge, or enter the values yourself.',
                                   'exit_gauge', 'rolling', engine=str(exc))

        def _reopen(self, run_id):
            """What "Change the answers" needs for run R: R's own starting point (a named one
            with R's answers, or else R's stored case with answers that reproduce it)."""
            meta = store.get(run_id)
            pid = meta.get('preset')
            # SPEC28 package 9: the set-up view of the run comes back with its answers
            shown = ({'display': {'setup_view': meta['view_pref']}}
                     if meta.get('view_pref') in bpl.SETUP_VIEWS else {})
            shown['name'] = meta.get('name')              # issue 100: as the page shows it
            if pid in store.presets:
                stored = store.read_json(run_id, 'answers.json')
                return dict({'preset': pid, 'preset_info': None,
                             'answers': stored.get('answers'), 'profile': meta.get('profile'),
                             'way_in': meta.get('way_in', 'causes')}, **shown)
            preset = store.run_preset(run_id)
            info = _preset_info(preset)
            info['ref'] = preset['ref']
            answers = bpl.answers_from_case(preset['case'])
            answers['way_in'] = meta.get('way_in', 'causes')
            return dict({'preset': preset['ref'], 'preset_info': info, 'answers': answers,
                         'profile': meta.get('profile'), 'way_in': answers['way_in']}, **shown)

        def _rerun(self, run_id, body):
            meta = store.get(run_id)
            view = self._display(body, meta)
            profile = body.get('profile', 'detailed')
            preset = store.run_preset(run_id)
            case = preset['case']
            stored = store.read_json(run_id, 'answers.json')
            preset = dict(preset, id=meta.get('preset') or preset['id'],
                          label=meta.get('preset_label') or preset['label'])
            label = (bpl.PROFILES[profile]['label'] + ' run' if profile in bpl.PROFILES
                     else 'run again')
            base = run_id if meta['status'] == 'done' else None
            if bpl.sensitivity_asked(case):
                # SPEC24 package 10: a rerun never runs the sensitivity run unannounced (on the
                # set-up path it stays its own step, offered on the result)
                case['setup_check']['sensitivity'] = None
            if meta.get('way_in') == 'setup':
                base = None
            return store.submit(case, stored.get('answers'), preset, profile, base_run_id=base,
                                changes=[f'{label} of the same inputs'] if base else [],
                                change_kind='rerun', view_pref=view)

        def _sensitivity(self, run_id, body=None):
            """SPEC24 package 10: "What moves it, and how far each setting can go" for a
            finished set-up check: the run's own case with the sensitivity run asked for (the
            last checked pass), as a new run that comes from it."""
            meta = store.get(run_id)
            view = self._display(body or {}, meta)
            if meta.get('way_in') != 'setup' or meta['status'] != 'done':
                raise RequestError(409, 'This step needs a finished set-up check. Wait for the check to finish.')
            summary = store.read_json(run_id, 'summary.json')
            offer = summary.get('sensitivity_offer')
            if not offer:
                raise RequestError(409, 'This set-up check has nothing more to compute.')
            preset = store.run_preset(run_id)
            case = bpl.with_sensitivity(preset['case'])
            stored = store.read_json(run_id, 'answers.json')
            preset = dict(preset, id=meta.get('preset') or preset['id'],
                          label=meta.get('preset_label') or preset['label'])
            answers = dict(stored.get('answers') or {}, way_in='setup')
            return store.submit(case, answers, preset, meta['profile'], base_run_id=run_id,
                                changes=[SENSITIVITY_CHANGE], kind='sensitivity',
                                estimate={'text': offer['text'], 'seconds': offer['estimate_s'],
                                          'button': offer['button']}, view_pref=view)

        def _variant(self, base_id, body):
            meta = store.get(base_id)
            view = self._display(body, meta)
            if meta['status'] != 'done':
                raise RequestError(409, 'The run you start from has not finished yet. Wait for it to finish.')
            changes = body.get('changes')
            if not isinstance(changes, dict) or not changes:
                raise RequestError(400, 'Nothing is changed. Change at least one answer.')
            origins = body.get('origins') or {}
            base_preset = store.run_preset(base_id)
            base_case = base_preset['case']
            answers = bpl.answers_from_case(base_case)
            answers['values'].update(changes)
            answers['way_in'] = meta.get('way_in', 'causes')
            if not isinstance(origins, dict):
                raise RequestError(400, REQUEST_TEXT)
            for qid in changes:
                q = bpl.QUESTION_BY_ID.get(qid)
                if q is not None and q.origin_tracked:
                    answers['origins'][qid] = origins.get(qid, 'estimated')
            label = body.get('label')
            answers['name'] = (label if isinstance(label, str) and label.strip()
                               else f'{base_case["name"]} (what-if)')[:200]
            preset = base_preset
            case, _, patch = store.build_case(answers, preset, for_run=True)
            answers = _patched(answers, patch)
            words = [bpl.QUESTION_BY_ID[q].wording for q in changes if q in bpl.QUESTION_BY_ID]
            # the page says which this is: an update of the answers ("What to check next") or a
            # what-if tried beside the result
            kind = 'update' if body.get('kind') == 'update' else 'what_if'
            return store.submit(case, answers, preset, body.get('profile', meta['profile']),
                                base_run_id=base_id, changes=words, change_kind=kind,
                                view_pref=view)

        do_HEAD = do_GET

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.daemon_threads = True
    server.store = store
    server.token = token
    server.desktop = desktop
    server.quit_requested = quit_requested
    server.heard = heard
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=f'{APP_NAME}: {APP_SUBTITLE}, in your browser (local only; screening results '
                    'are not validated against plant data)')
    parser.add_argument('--runs-dir', type=Path, required=True,
                        help='folder where runs are kept (created if missing)')
    parser.add_argument('--port', type=int, default=0, help='port (default: a free port)')
    parser.add_argument('--no-browser', action='store_true',
                        help='do not open the browser, only print the address')
    args = parser.parse_args(argv)
    try:
        server = make_server(args.runs_dir, args.port)
    except OSError as exc:
        if args.port and getattr(exc, 'errno', None) in (48, 98, 10013, 10048):
            parser.error(f'port {args.port} is already in use (another {APP_NAME} may be running). '
                         'Start without --port to pick a free port, or choose another port.')
        parser.error(f'cannot start: {exc}')
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'{APP_NAME} running at {url}  (this computer only; press Ctrl-C to stop)', flush=True)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:                               # no browser: the address is printed
            pass

    def _stop(signum, frame):                        # a closed window / kill: stop cleanly too
        raise KeyboardInterrupt
    sigterm = getattr(signal, 'SIGTERM', None)
    if sigterm is not None and threading.current_thread() is threading.main_thread():
        try:
            signal.signal(sigterm, _stop)
        except (ValueError, OSError, RuntimeError):    # e.g. an embedded interpreter
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print(f'Stopping {APP_NAME}.', flush=True)
    finally:
        server.server_close()
        server.store.stop()


if __name__ == '__main__':
    main()
