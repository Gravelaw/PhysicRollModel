# SPEC28 — A stable, interactive app and a Windows installer

Repository `/home/user/PhysicRollModel`, package `physicroll`, branch
`claude/rolling-mill-stress-simulation-5kydfq`, planned against commit `c20a3df` (2026-12-06).
Status: **planned, not reviewed, not built; amended 2026-12-06 after the owner used the prototype
(A1 to A6, at the end).** Fifteen work packages (1 to 14 and 7b), built one at a time in the
order given, each leaving the repository green. A coder reads section R (rules), section 0 (what
the planner verified) and then ONE package. Do not commit or push unless the owner asks. Page
changes are made in `docs/dev/gap-implementation/app-page-sources/` and built with `build.py`;
the built file `physicroll/band_app_assets.py` is never edited by hand (its `PAGE_TEMPLATE` head,
which `build.py` does not write, is the one exception and is named where it changes).

Sources: the options study of 2026-12-06 (`frontend-and-installer-options.md`, cited `FS §n`; its
observation ids are written `FS-O1`…`FS-O16` and its inferred ids `FS-I1`…`FS-I11`, so they are
never confused with this brief's open points `O1`…`O35`), the code at
`c20a3df` (cited `module.py` and function), SPEC24 to SPEC27 with their amendments, and what this
brief decides (`[SPEC28]`). The study is model output: every fact a package rests on was checked
against the code (section 0); what could not be checked is listed there.

## What is being built, in order

| # | Package | What a user gets | Size |
|---|---|---|---|
| 1 | Frozen prototype on the Windows runner | Today's app as an installed Windows program, built and smoke-tested in CI; the Edge app-window trial. No page change. | medium |
| 2 | Browser tests in CI | A separate CI job that drives the real page at 1366×900 and 390×844; a test that the built page equals its sources; the known defects pinned as expected failures. | medium |
| 3 | The contract | JSON Schemas for the four calls the page uses, a version rule, and the page checking which schema a stored run has. | small |
| 4 | Connection and runs | The page survives a stopped or restarted app; one run per click; a correct "running" mark; no refused request on first load; time limits on requests; delete a run; a cap on the run list. | medium |
| 5 | Page robustness and access | One failing card no longer blanks a result; an error handler; the "Previous runs" drawer as a real dialog; a skip link; tap targets large enough on a phone. | medium |
| 6 | Design step: the clickable prototype (done) | Three results screens with the proposed interactions, one chart drawn by hand and with libraries. The owner chose on 2026-12-06 (A1 to A5). | small |
| 7 | Installer, first release | Start menu entry, own window or browser as chosen in 1, Quit and idle stop, one instance, version in the page, logs and "open the folder", desktop error texts, release build on a tag, the guide. | medium |
| 7b | A data sheet to take to the shopfloor (A6) | Download the data points to collect (Excel, JSON or a page to print), with meaning, unit, allowed values and default; upload the filled sheet, review, apply. | large |
| 8 | View-model with typed values, ids and complete chart descriptions | Every table cell and chart point the page will make interactive carries its number, unit and a stable id; every chart a description the ECharts adapter draws alone. | medium |
| 9 | Interactive tables | The hand-written helper (A3): sort, filter, search, show or hide columns, pinned pass, copy and CSV; the set-up result pass by pass, as the whole route, or both (A4). | medium |
| 10 | Charts on ECharts, with one interaction layer | Every trend and plot drawn by a vendored ECharts build through one adapter (A1, A2); read-out by keyboard, series on and off, pinned pass across charts and tables, zoom in time, export. | large |
| 11 | Cancel a started run | "Stop this run" on the waiting view. | medium |
| 12 | An own window (pywebview) | A real program window that closes the app with it. | medium |
| 13 | macOS and Linux packages | The same program on the other two systems. | medium each |
| 14 | Save a result as one HTML file (optional) | An interactive result page that opens without the app. | medium |

Packages 1 to 10 with 7b are this phase. 11 to 14 are written so they can be picked up later;
each is short. Package 6 is done: the owner chose on 2026-12-06 (amendments A1 to A5). Package 7b
(A6) comes after the installer's first release, which it must not hold up, and before the result
work of 8 to 10, which it does not need.

---

## The request

The owner, 2026-12-06: "We should also now move forward in making a more stable, simple and
interactive frontend. The reports or outputs at least in the app now need to have interactive
tables, graphs etc. The app needs to also move to another installer rather than a python or
script based tool."

Three asks: **stable**, **interactive results**, **an installer**. Today the app is started from
a Python command or a launcher script that needs Python on the computer (`start-band-app.bat`
and its macOS and Linux twins); its result page has tooltips and keyboard access on every chart
but no sorting, filtering, zoom or export; and the study found the page's weak points are in how
it behaves when the server goes away, not in its drawing (FS §1, §3).

## Decisions already taken (fixed; not reopened here)

| # | Decision | Reason |
|---|---|---|
| D1 | The engine stays standard library only. The wheel and `python -m physicroll.band_app` keep working as they do for developers. | The engine's portability and the developers' workflow are not traded for a packaging choice. A frozen app is one more way to start the same code. |
| D2 | The app keeps its two ways in on the front screen and stays simple: no third way in. The cause-finding path keeps its three steps and its pinned counts (31 / 44 / 223 questions, 29 ask-first, 14 groups, 139 group questions). Every package that changes what a user sees is accepted only after desktop (1366×900) and phone (390×844) screenshots have been reviewed. | The owner's standing requirement (`docs/dev/gap-implementation/README.md`, "Standing requirement"). Interaction is added to results that exist; nothing new is asked. |
| D3 | No build chain and no framework. Interaction is written by hand first: one shared chart interaction layer and one table helper. A vendored single-file library is allowed only by a written exception in this brief, one at a time, with licence and size stated; the named fallbacks are uPlot (time charts), Apache ECharts and Tabulator. The owner sees a clickable prototype first, with one chart drawn both by hand and with a library, and chooses. **Amended by A1 to A3:** the owner chose ECharts for every plot (the written exception is package 10.2) and the hand-written helper for every table. **Amended by A13:** a second written exception, three.js, for the 3D view only. | The tables are small (at most 14 rows) and made of sentences; the charts already exist and half are specific to this tool (FS §1 findings 1 to 3). A rewrite under a framework would redo 5 800 lines with no browser test to catch a regression (FS §5.1). The prototype lets the owner judge the look, not a description of it. |
| D4 | Stability before interaction: browser tests in CI (Playwright as a test-only tool, never a runtime dependency, in a separate CI job so the existing jobs, about 80 minutes each, do not get longer), then a schema for the view-model with a version rule, then the stability fixes. | Every later package changes the page; without a test in a browser each one risks a regression no text test sees (FS §3.2 FS-I6). |
| D5 | Installer: Windows first. PyInstaller folder build (not one-file) inside an Inno Setup per-user installer (no administrator rights), built in GitHub Actions on the Windows runner and kept as a workflow artifact; a release build on a version tag. Python 3.12 inside. Unsigned for the pilot, with the signing step written so it can be switched on later. Runs and settings live in the user's local application folder; uninstall keeps the runs. Updates: a new installer over the old; no automatic update. macOS and Linux later, as their own package. | The PyInstaller trial worked with one new entry file (FS §1 finding 6); the folder form starts faster and draws fewer antivirus alarms than one file (FS §6.1); Inno Setup gives a per-user install from one script (FS §6.2); plant PCs have no internet, so no self-update. |
| D6 | The window: package 1 tries Edge in app mode as an own window, with the default browser as the fallback; this brief says how the choice is made from that trial (package 1, "The Edge trial"). A Quit control and an idle stop either way. No console window. | Edge is on every Windows 10 and 11 PC and needs nothing installed; whether it behaves is not verified (FS §6.3). |
| D7 | The engineering report (`report.html`, Markdown) stays static; the result page of the app is the interactive one. "Save this result as one HTML file" is a later, optional package (14). | The report is the file a user keeps and is served under a policy with no script (`band_app.REPORT_CSP`). |
| D8 | The first package is the prototype that removes the most risk: today's app frozen and installed on the Windows runner, with a CI smoke test (the app starts, serves the front page, runs one worked example, the process pool really runs in child processes). No frontend change in it. | Without `multiprocessing.freeze_support()` the pool silently fell back to one process in the trial (FS §3.1 FS-O16). Size, start time and antivirus behaviour on Windows are unknown until built there. |
| D9 | Cancel for a started run, and a pywebview window, are later packages (11, 12). | Comfort after the base is stable; cancel needs a small engine-side change (package 11). |

## What stays (every package)

- **The engine and its outputs.** No package changes a number the engine computes. Committed
  results and reports (`artifacts/band_diagnosis/*.result.json`, `*.report.html`) stay
  byte-identical; `docs/dev/gap-implementation/verify_additive.py` reports no change after every
  package. The plain view-model (`summary.json`, not committed) may gain keys, never lose or retype
  one (rule R3).
- **`python -m physicroll.band_app`** with its three flags (`--runs-dir` required, `--port`,
  `--no-browser`), the three launchers, the wheel (`dependencies = []` in `pyproject.toml`) and
  `scripts/check_installed_wheel.py` keep working unchanged.
- **The two ways in** and the pinned counts of D2 (`tests/test_band_app_setup.py`
  `CAUSES_COUNTS`, `tests/test_band_app_recipe.py`, `tests/test_band_app_along_coil.py`).
- **The safeguards** of guide section 8: loopback only, the Host and Origin check, the session
  token on every API call, JSON bodies of at most 1 MiB, no file path from the browser, the
  content policy `script-src 'self'` with no external file. Every new route is behind the same
  checks.
- **The register of limitations** (`docs/limitations.md`): every new analyst choice or limitation
  gets a row in area 2.12 "The guided app" (`L-APP-16` onward, section "Register rows"); `python
  -m physicroll.limitations --check docs/limitations.md` exits 0 after every package.
- **The test gate**: each package's own tests pass (`python3.12 -m unittest tests.<module>`,
  never the whole suite during a package); the browser job passes once it exists (package 2 on);
  the full suite runs only in the end steps (E).

## Out of scope, and why

- **A component framework or a build chain** (Preact, Vue, a bundler): D3. Reconsidered only if,
  after packages 4 and 5, state handling still causes defects (FS §5.1).
- **Making `report.html` interactive**: D7.
- **The engine in the browser (Pyodide)**: it runs, but 2.5 to 4 times slower and without the
  process pool or threads (FS §6.4). Not a replacement for the installer; not planned.
- **A hosted web app**: needs a server, sign-in and a decision on plant data leaving the PC.
- **MSI, MSIX, Nuitka, Briefcase, Tauri, Electron** (FS §6.1 to §6.3): not chosen (D5). Nuitka is
  the named plan B if antivirus flags the PyInstaller loader (package 1, risks).
- **Automatic updates** and any network call from the app: D5.
- **A third way in, new questions, new physics**: D1, D2. (The set-up display choice of A4 is a
  display preference in its own table, not a case question.)
- **Reading handwriting or pictures (OCR) and free text** in the data sheet (A6).
- **Comparing two set-up runs side by side**: the cause path's comparison exists
  (`band_plain.compare_summaries`); a set-up comparison is a design of its own (O16).

## Where this brief departs from the study, and why

1. **The Edge app-window trial is in package 1**, not in the study's P7: decision D6.
2. **The installer's first release (7) comes before the interactive tables and charts (8 to
   10)**; the study had it after (P6 after P4, P5). It needs only package 1 and the stability
   fixes of 4 and 5; tables and charts wait on the owner's choice in package 6 anyway; and the
   pilot users get a stable installed app sooner.
3. **The study's P3 is split** into 4 (connection and runs) and 5 (page robustness and access), so
   each ships alone; **the desktop error texts (FS-I10)** move to 7, where the log folder they point
   to exists.
4. **The page sources stay one joined script.** The study proposed "the page sources as separate
   modules with a lint step". About 200 lines in nine test modules read the built script or style
   text (`grep` count at `c20a3df`), most by cutting it between two function names
   (`js[js.index('function renderResult('):js.index('function animateBars(')]`,
   `tests/test_band_app.py`). A module split changes no behaviour and breaks those tests. Kept:
   the build as it is, plus the "built equals sources" test (package 2). New page files are named
   so they sort between `01_core.js` and `07_events.js` (rule R6).
5. **The refused request on first load (FS-O7) is traced and is not an error path**: the page sends
   the input check on the set-up path before the product is chosen, and the server answers 400
   "Choose the product" by design (section 0, item 9). The fix holds the check (package 4), not a
   new error handler.
6. **The cost of the status poll (FS-I8) is corrected.** The study says every poll "lists all runs and
   scans them". As built `RunStore.list` deep-copies the in-memory records (`band_app.py`,
   `RunStore.list`, `RunStore.estimate`, `_status`); no file is read. The real cost is disk growth
   (about 1.7 MB a run, FS §2.1 item 11). Package 4 adds delete and a list cap; it does not cache.
7. **The version rule keeps the schema name for added keys** and adds an integer
   `schema_revision`; the study implied a new name "v1.1". A new name would make every stored run
   "unknown" to a page that checks the name (package 3).
8. **No version constant is added.** The frozen build copies the package metadata, so
   `band_app.engine_version()` works unchanged; a small `build_info.json` adds the commit and build
   date (package 1). The study proposed a version constant.
9. **The worked examples are bundled by the build spec**, not moved into package resources
   (O6). Moving them would change what a wheel offers; bundling is enough for the installer.
10. **Package 1 adds a quit route** (`POST /api/quit`, desktop mode only). The study's frozen test
    stopped the app with SIGTERM on Linux; a console-less Windows program has no such signal, and
    the smoke test must stop it cleanly.
11. **A design step (6) is inserted** before tables and charts: decision D3.
12. **After the prototype (A1, A2) every plot moves to ECharts**, where the study recommended
    keeping the app's own SVG charts with uPlot as the fallback for the time charts. The owner's
    choice; package 10 says what it costs and what is given up (10.8).
13. **A data-sheet package (7b) is added** (A6): not in the study.

---

## R. Rules every package satisfies

- **R1 Screenshots.** A package that changes what a user sees attaches screenshots at 1366×900
  and 390×844 of every new or changed screen, light theme, plus one dark-theme screenshot per
  changed screen; they come from the browser job's artifact (package 2 on). The owner or a
  reviewer writes notes on them in the hand back before the package is accepted.
- **R2 Simplicity.** Controls on a result appear only where the study lists an interaction for
  that table or chart (packages 9, 10); each is a button or a chip with a word, never an icon
  alone; nothing new is asked on the input steps; every control works by keyboard and has a
  visible focus ring; with `prefers-reduced-motion` nothing animates. Two additions on the input
  steps are allowed, neither a case input: the set-up display choice (A4, package 9) and the
  data-sheet links (A6, package 7b). Every result control is listed in
  `band_plain.RESULT_CONTROLS` (A5).
- **R3 Additive view-model.** A package may add keys to `summary.json`, `/api/meta`, the check
  reply or the run status; it never removes, renames or retypes one. Each addition is written into
  the schema files (package 3 on) and raises `schema_revision`.
- **R4 Every number is made in Python.** The page sorts, filters, reads out and exports numbers
  the view-model carries; it never computes a physical quantity. A read-out or CSV value equals
  the view-model value (tested: L17 of SPEC24, "chart points equal the result rows").
- **R5 Security.** Every new route: the Host and Origin check, the token, JSON only, no path or
  file name from the browser (a run is named by its `[0-9a-f]{32}` id; a folder by a fixed word);
  routes that act on the computer (quit, open a folder) exist only in desktop mode.
- **R6 Page sources.** New page files are named `06f_…js`, `06g_…js` and so on, so `build.py`
  (which joins `0*.js` in name order into one function that opens in `01_core.js` and closes in
  `07_events.js`) places them inside that function. No function a test cuts on is renamed without
  moving that test to the browser job in the same package.
- **R7 Test modules.** Every new `tests/test_band_*.py` module is named in
  `docs/dev/gap-implementation/verify_tests.sh` (the test `test_verify_helper_lists_every_module`
  in `tests/test_setup_check.py` fails otherwise). Browser tests live in `tests_browser/`, which
  `python -m unittest discover -s tests` never collects.
- **R8 Vendored files** (only by a written exception; two are granted: ECharts, package 10.2, A1,
  and three.js for the 3D view, A13): one file per library
  under `physicroll/_resources/vendor/`, its licence file beside it, its version and size in this
  brief's amendments, served by a fixed list of names at `/vendor/<name>`, listed in
  `packaging/THIRD-PARTY-NOTICES.md`, checked present in the installed wheel.
- **R9 Hand back.** Each package ends with: what was built, deviations with reasons, the measured
  numbers the package asks for, the screenshots and notes (R1), new register rows.

---

## 0. What the planner verified in the code, and what could not be verified

Read at `c20a3df`; run only where stated (scratch folder, nothing in the repository changed).

1. **Start and folders** (`band_app.py`, `main`): `--runs-dir` is required; `--port` defaults to a
   free port; the address is printed and `webbrowser.open` called; SIGTERM is turned into a clean
   stop. `SCENARIOS_DIR` is the folder `scenarios/` beside the package; `load_worked_examples`
   returns `{}` in a wheel. The ten worked examples are the file names of
   `band_plain.WORKED_EXAMPLES` (six) and `band_plain.SETUP_EXAMPLES` (four). `engine_version`
   reads `importlib.metadata.version('physicroll')` and falls back to `'source checkout'`.
2. **Errors and logs**: `RunStore.log_exception` prints a traceback to `sys.stderr`; the request
   handler's `log_message` is silenced. `INTERNAL_ERROR_TEXT` and `SUMMARY_ERROR_TEXT` end with
   "The details are in the window where the app was started." In a program without a console
   `sys.stderr` is `None` and the traceback is lost without a word (CPython prints nothing to a
   `None` stream; inferred, not run on Windows).
3. **Runs** (`RunStore`): one worker thread fed by a queue; `cancel` only while queued; `stop` joins
   the worker for 5 s; `_load` marks a queued or running run "interrupted" at start. `list`
   deep-copies every record and drops `started_monotonic`, so a running run is listed with
   `elapsed_s` None (cause of FS-O8). `_status` calls `list()` on every poll (for the second-step
   links) and, while a run waits or runs, `estimate` calls it again (in memory; see departure 6).
   There is no delete route.
4. **The token**: one random token per server start (`make_server`, `secrets.token_urlsafe`), put
   in a `<meta>` tag of `PAGE_TEMPLATE` (`band_app_assets.py`); a wrong token gets 403 "Request
   refused: missing or wrong session token. Reload the page." A restarted server has a new token
   (cause of FS-O2).
5. **Routes and policy**: GET `/`, `/app.js`, `/app.css` and `/api/…` only; CSP `script-src
   'self'`, `img-src 'self' data:`. A vendored script needs a new route (R8).
6. **The process pool**: `setup_check.run_jobs` and `setup_sensitivity.run_states` use a `spawn`
   pool, skip it inside a child process (`multiprocessing.parent_process() is not None`) and fall
   back to one process on `except Exception` without a log line. `band_survey._parallel_rows`
   already warns (`RuntimeWarning`) when its pool fails; it is not on the app's run path as far as
   read. `setup_check.DEFAULT_WORKERS` is 4.
7. **The page build** (`app-page-sources/build.py`): joins `0*.js` in name order and `app.css`,
   checks the script with `node --check`, refuses `'''` and `http(s)://`, and rewrites
   `band_app_assets.py` from `APP_CSS = ` on (the `PAGE_TEMPLATE` above it is kept). No test
   compares the built file with the sources (FS-I5 confirmed).
8. **The page's request layer** (`01_core.js`, `api`): no time limit; a failed fetch becomes status
   0 with "The app does not answer. Is it still running? Start it again and reload this page."
   `poll` (`07_events.js`) treats any reply but 200 as final and replaces the view with an error
   box (FS-O1). `refreshRuns` ignores a non-200 reply and the drawer then shows "No runs yet…" (FS-O2).
   `watchInit` reads `/api/runs` (no elapsed time for a running run: FS-O8). `startRun` waits for
   `settle()` and only `startRunNow` disables the button (FS-O4). No `window.onerror`,
   `unhandledrejection` or `.catch` in any page source (0 matches); 20 `innerHTML` assignments;
   `renderResult` and `renderSetupResult` build the whole result as one string (FS-I2, FS-I4). The page
   reads neither `summary.schema` nor the engine version (FS-I7).
9. **FS-O7 traced and reproduced** (headless Chromium, a server on a scratch runs folder): a fresh tab
   on the front screen sends one check and gets 200; choosing "Check a set-up" sends a check that
   gets **400 "Choose the product: the limits come from it."** (question `product`); reloading a
   tab that holds those unsent set-up answers (session storage) does the same. The page shows that
   message quietly by design (`quietErr` in `01_core.js`). The check is scheduled by `setPreset`
   and `chooseWay` through `scheduleCheck`. Not a fault, but a refused request on every visit to
   the set-up path.
10. **Access**: the drawer is an `<aside>` without a dialog role (`06_result.js`, `renderDrawer`);
    `PAGE_TEMPLATE` has no skip link; buttons have `min-height: 40px` but `.btn.link` has
    `min-height: 0` (`app.css`), consistent with FS-O10.
11. **The view-model** (`band_plain.py`): `SCHEMA = 'physicroll.band_plain.v1'`, set by
    `plain_summary` and `setup_summary`. Set-up rows (`_row_view`) carry `class_id`, `kind`,
    `bar.lo` / `bar.hi` (margin shares) and text for value, limit and margin; recipe cells
    (`_rc_cell`) carry text lines only; the "Along the coil" charts carry an `id`; the timeline's
    magnified windows are drawn by `speedPanel(c, t0, t1, …)` (`06d_along.js`) for any time window,
    so a hand-written zoom reuses it. "What to check next" is the `next_checks` key built inside
    `plain_summary` (not a function, as the study's table says).
12. **CI** (`.github/workflows/source-checks.yml`): one workflow, four jobs (Ubuntu and Windows ×
    Python 3.10 and 3.12), `jsonschema==4.26.0` installed, triggers on pull requests and on pushes
    to `main` and `dev/**`, no tag trigger, `actions/checkout@v7` and `actions/setup-python@v7`.
    `pyproject.toml`: `dependencies = []`, package data `_resources/examples|schemas|…`; a new file
    in `_resources/schemas/` ships in the wheel without a change.
13. **Tests**: the browser is never used; Node-run tests (`test_band_app_drawing.py`) skip without
    `node`; the fixture pattern for a fast fake engine exists (`tests/test_band_app.py`,
    `fake_engine`, reading a committed result). Ten committed demo results exist
    (`tests/test_band_plain.py`, `DIAGNOSIS_ARTIFACTS`).
14. **Checked for the amendments** (2026-12-06). *Charts*: the chart functions of the page are
    `chartSvg` with 14 card types (`06b_charts.js`), `multiples` and `tempSvg` (`04_pictos.js`),
    `shapemeterSvg` (`06_result.js`), `timelineChart`, `speedPanel`, `crownChart`, `crownMag`,
    `tailChart` (`06d_along.js`), `recipeChart` (`06e_recipe.js`); the shortlist bars are HTML
    (`barsHtml`); the in-table marks are `marginBar`, `moveBar`, `windowBar` (`06c_setup.js`).
    *ECharts*: the prototype's common build (6.1.0, 715,020 bytes) registers line, bar, pie and
    scatter series only (heat map and custom appear only as locale words); a custom build from
    `echarts@6.1.0` with `esbuild@0.25.0` (line, bar, scatter, heatmap, custom; SVG renderer) was
    made here in a scratch folder: 701,191 bytes, 237,344 gzip; neither file contains `eval(` or
    `new Function`; its server-side mode (`ssr: true`, `renderToSVGString`) drew a step line and a
    custom rectangle under Node in 38 ms. *Downloads*: the page already saves files through a
    `blob:` link with `download` under the current policy (`07_events.js`, "Download the case
    file"). *Questions*: `band_plain.Question` carries `id`, `step`, `group`, `kind` (number,
    choice, yesno, list, numbers, text, positions, nozzles), `wording`, `help`, `unit`, `choices`,
    `fields`, `unknown` (`preset`, `null`, `empty`), `lo_si`, `hi_si`, `show_if`; `QUESTIONS` has 349
    (240 numbers, 20 lists), `RECIPE_QUESTIONS` 23; values in answers are in display units
    (`answer_from_si`); `answers_from_case` gives a starting point's values and origins;
    `product_defaults` gives a product's literature starter values; a case file is opened with
    `FileReader` and `POST /api/case/open` (`07_events.js`). Tests that cut chart functions by name:
    `test_band_app_phase3a.py` (`limitsGrid` to `widthBand`), `test_band_app_recipe.py`
    (`recipeChart`), `test_band_app_route_force.py` (`routeFrictionChart` line),
    `test_band_app_setup.py` (`tempSvg`).

**Read, not re-run:** the study's PyInstaller trial (`work/frz/launcher_ok.py`, `bandapp_ok.spec`,
`frozen_test.py`): the entry file is `freeze_support()` then `band_app.main`; the spec adds
`physicroll/_resources` and `scenarios` as data and builds a console program. Its timings (18 s
build, 38 MB folder, 0.4 s to the first page, 4 pool children, 33.6 s against 19.8 s without
`freeze_support`) are the study's, measured on Linux with Python 3.13.

**Not verified by the planner** (each package that rests on one says how it is checked):
everything on Windows (size, start time, SmartScreen, antivirus, a firewall prompt for a loopback
server, Edge in app mode, WebView2, pool children after a hard kill); the versions and contents
named for PyInstaller 6.22.3, Inno Setup 6.7.1 on the runner image, Playwright, uPlot 1.6.32,
ECharts 6.1.0 and Tabulator 6.7.1 (from the study's reading of registries); whether those
libraries run under the app's content policy (for ECharts the file was searched, not run in the
app's page); the study's timings; screen readers and the dark theme's contrast; ECharts' drawing
time on a slow PC with a full result (the prototype measured 35 to 90 ms a chart); how Excel and
LibreOffice rewrite a workbook made by the app (package 7b's fixtures settle it).

---

## Package 1 — Frozen prototype on the Windows runner (medium)

**Purpose.** Prove that today's app, frozen with PyInstaller and installed by Inno Setup, starts,
runs a worked example with its process pool, and stops cleanly on Windows, in CI, on every pull
request. Try Edge as an own window.

**Scope.** A desktop entry module, the PyInstaller spec, the Inno Setup script, a CI workflow
with a smoke test, a notices file. No page change.

**Files added.**

| File | What it is |
|---|---|
| `physicroll/band_desktop.py` | The desktop entry, standard library only. `main(argv)`: resolve the data folder (Windows `%LOCALAPPDATA%\Band Screening`, O1; elsewhere `$XDG_DATA_HOME/band-screening` or `~/.local/share/band-screening`, for tests and package 13); default runs folder `<data>\runs`; logging to `<data>\logs\band-app.log` (`RotatingFileHandler`, 1 MB × 5), `faulthandler` to `<data>\logs\crash.log`, `sys.excepthook` and `threading.excepthook` to the log, `logging.captureWarnings(True)`; flags `--runs-dir`, `--port`, `--window {auto,edge,browser,none}`; build `band_app.make_server(runs_dir, port, desktop={...})`; open the window; serve until quit. |
| `packaging/windows/band_app_entry.py` | The frozen program's entry script: `multiprocessing.freeze_support()` as the first statement under `if __name__ == '__main__':`, then `band_desktop.main()`. |
| `packaging/windows/band-app.spec` | PyInstaller spec: folder build (`COLLECT`), `console=False`, `upx=False`; data: `physicroll/_resources`, the ten worked-example files listed from `band_plain.WORKED_EXAMPLES + SETUP_EXAMPLES` into `scenarios/` (so `SCENARIOS_DIR` finds them), `copy_metadata('physicroll')`, `build_info.json`; excludes `tkinter`; a Windows version resource from `build_info.json`. |
| `packaging/windows/band-app.iss` | Inno Setup script: a fixed `AppId` (a GUID made once in this package and never changed), `AppName=Band Screening`, `AppVersion` from `/DAppVersion=`, `PrivilegesRequired=lowest`, `DefaultDirName={autopf}\Band Screening` (per user: `%LOCALAPPDATA%\Programs\Band Screening`), Start menu entry, uninstaller, `LicenseFile` = `LICENSE`, `InfoAfterFile` = the notices; a commented `SignTool` line (package 7). |
| `packaging/build_info.py` | Writes `build/build_info.json`: version (from `pyproject.toml`), commit, build date (UTC), Python version. |
| `packaging/windows/smoke_installed.py` | The smoke test of the installed program (below), standard library only. |
| `packaging/THIRD-PARTY-NOTICES.md` | Licences of what the installer carries: Python (PSF-2.0), the PyInstaller bootloader (GPL-2.0-or-later with its exception allowing any licence for built programs), every other binary PyInstaller collects (taken from the build's `warn`/`xref` output: expected OpenSSL (Apache-2.0) behind `hashlib`, libffi (MIT) if `ctypes` is pulled in; the list is the build's, not this brief's), and a line on Inno Setup (its licence covers the installer it makes; the commercial licence request is O17). |
| `.github/workflows/windows-app.yml` | A separate workflow (D4, D5): one job on `windows-latest`. |
| `tests/test_band_desktop.py` | Unit tests (below). |

**Files changed.** `physicroll/band_app.py` only: `make_server(…, desktop=None)` (a keyword; every
existing caller unchanged). With `desktop` set: `POST /api/quit` (token; answers 200, then shuts
the server down from another thread and stops the store), `meta.desktop` (version, build, data
folder name, window mode); `RunStore.log_exception` writes through `logging` as well as to the
console. Without `desktop` nothing changes.

**Must not change.** The page; `band_app.main` and its flags; the engine; the launchers; the
wheel's behaviour (the new module ships, unused by `band_app`).

**The workflow job** (`windows-app.yml`; triggers as `source-checks.yml` plus
`workflow_dispatch`; `permissions: contents: read`):

1. `actions/checkout@v7`; `actions/setup-python@v7` with 3.12.
2. A clean venv; `pip install pyinstaller==6.22.3` (pin; if that version is not on PyPI the
   package records the version used); `pip install --no-deps .` (for the metadata).
3. `python packaging/build_info.py`; `pyinstaller packaging/windows/band-app.spec --noconfirm
   --clean`.
4. Inno Setup: use `iscc` from the image; if absent, `choco install innosetup` at a pinned
   version. Compile with `/DAppVersion=<version>`.
5. Install silently for the current user (`/VERYSILENT /SUPPRESSMSGBOXES /CURRENTUSER`), run
   `smoke_installed.py`, uninstall silently, check the runs folder is still there.
6. Upload as artifact: `band-screening-setup-<version>-<short sha>.exe`, the PyInstaller warnings
   file, the smoke log; write the folder size, installer size, build time and start time to the
   job summary.

**The smoke test** (`smoke_installed.py`; each check a numbered line; any failure fails the job):

- S1 The installed program starts with `--window none --port <free> --runs-dir <temp>`; `GET /`
  answers within 15 s; the start time is recorded.
- S2 `GET /api/meta`: `engine.package` equals the stamped version; `worked_examples_available` is
  true and all ten worked examples are offered.
- S3 `POST /api/runs` with `example_setup_check`, quick profile. While it runs, the program has at
  least two child processes of its own executable (PowerShell `Get-CimInstance Win32_Process`,
  filtered by `ParentProcessId`). The run ends `done` within 10 minutes; `summary.json` is
  present; `report.html` is served.
- S4 No console window: the executable's PE header names the Windows GUI subsystem (read from the
  file).
- S5 `POST /api/quit`: the program exits within 15 s; 10 s later no process of the executable is
  left.
- S6 The log file exists under the data folder, holds the start line and no traceback.
- S7 After the silent uninstall the program folder is gone and the runs folder is kept.
- S8 (recorded, not asserted) The Edge trial, below.
- S9 (recorded, not asserted) Quit during a run: the number of processes left after 10 s
  (package 7 asserts zero).

**The Edge trial and how the window is chosen.** `--window edge` finds `msedge.exe` through the
registry key `App Paths\msedge.exe` (`winreg`), and starts it with `--app=<address>
--user-data-dir=<data>\edge-profile --no-first-run --no-default-browser-check`. The own profile
folder keeps that Edge process separate from the user's browser, so the launcher can tell when
the window closes (that this holds is not verified). The job records: the Edge process started
and stayed alive; the server logged `GET /` from it; after the Edge process tree was ended, the
app stopped within its grace time. The owner (or plant IT) repeats it on one plant PC with a
checklist written in the hand back: the window opens without an address bar, no first-run
page, no policy block, closing it stops the app, the page works. **Rule:** package 7 uses Edge
app mode with the default browser as fallback **only if** the runner trial and the plant-PC
check both pass; otherwise the default browser. `--window auto` follows the rule.

**Acceptance.** The job is green on a pull request; the installer artifact downloads and installs
for a standard user without an administrator prompt (owner or plant IT, Windows 10 or 11); S1 to
S7 pass; S8, S9, the sizes and times are in the hand back; the four source-check jobs pass
unchanged, `check_installed_wheel.py` included.

**Tests** (`tests/test_band_desktop.py`, all systems, under 20 s): the data folder from
`LOCALAPPDATA`, and the fallback without it; the default runs folder is created; `--runs-dir`
wins; an exception in a thread is written to the log file; `POST /api/quit` is 404 without
`desktop` and 403 without the token with it; `meta.desktop` only with `desktop`; `band_app.main`
still requires `--runs-dir` (argument parser); the entry script's first statement under
`__main__` is `freeze_support()` (read with `ast`); the spec's list of example files equals the
ten names and each file exists. Name the module in `verify_tests.sh`, group d (R7: it matches
`test_band_*.py`).

**Screenshots.** None (no page change); the Edge window on the plant PC if the owner takes one.

**Risks and fallback.** Antivirus flags the PyInstaller loader: record the vendor and message;
try a bootloader built from source; plan B is Nuitka (FS §6.1). The runner image lacks Inno Setup:
install it pinned. The runner has no visible desktop for Edge: the plant-PC check decides alone.
A plant PC blocks child processes: the engine falls back to one process; open point O7 makes
that visible in the log. Windows Defender Firewall asks on first start: not expected for a loopback-only server
(inferred, not verified); recorded.

---

## Package 2 — Browser tests in CI (medium)

**Purpose.** Drive the real page in a real browser on every pull request, without running the
engine, and pin today's known defects so the next packages can show they fixed them.

**Scope.** A fixture runs folder built from committed results, about a dozen flows at both sizes,
expected-failure tests for the defects, the screenshot artifact, a test that the built page
equals its sources, and a separate CI job.

**Files added.**

| File | What it is |
|---|---|
| `tests_browser/__init__.py`, `fixtures.py` | Builds a temporary runs folder from the ten committed demo results: per demo a done run (`meta.json`, `answers.json`, `case.json` = the result's `inputs`, `result.json`, `report.html` copied, `summary.json` made by `band_plain.plain_summary` or `setup_summary` at test time, never written by hand); one failed run, one interrupted run. A gate engine (a fake engine that returns the committed result once a test releases it) for the waiting view. |
| `tests_browser/base.py` | Starts `band_app.make_server` on the fixture folder in a thread and Playwright (Python) Chromium; collects console errors, page errors and every 4xx or 5xx response; helpers: both viewports, screenshot to `tests_browser/out/`, "no sideways overflow", every-fold-open. A test fails on any script error and on any refused request it did not expect. |
| `tests_browser/test_front.py`, `test_causes_path.py`, `test_setup_path.py`, `test_results.py`, `test_runs_drawer.py`, `test_known_defects.py` | The flows below. |
| `tests/test_band_app_assets.py` | In the existing jobs: `APP_JS` and `APP_CSS` in `band_app_assets.py` equal the joined sources exactly as `build.py` joins them (no Node needed). Named in `verify_tests.sh` (R7). |
| `.github/workflows/browser-checks.yml` | One job on `ubuntu-latest`, Python 3.12: `pip install playwright==<pin>` (O8), `python -m playwright install --with-deps chromium`, `python -m unittest discover -s tests_browser -v`; uploads `tests_browser/out/` (screenshots) always and Playwright traces on failure. Triggers as `source-checks.yml` plus `workflow_dispatch`. |

**Files changed.** `verify_tests.sh` (the new `tests/` module). Nothing in `physicroll/`.

**Flows** (each at 1366×900 and 390×844 unless stated):

- B1 Front screen: two cards, the worked-example links, keyboard reaches both cards.
- B2 Cause path: a worked example, the three steps, Run, the waiting view, the result (gate
  released), select a bar, its detail, Back.
- B3 Set-up path: a worked example, Run, the result, the pass tabs with arrow keys.
- B4 Every stored result (ten) opens: headline, every card heading of its kind, no sideways
  overflow at 390 px, the first chart mark shows its tooltip on focus (from package 10: the first
  chart takes the focus and an arrow key shows the read-out with the point's tip).
- B5 Reload during a run returns to the waiting view; Back returns to the step.
- B6 The failed and the interrupted run show their texts and their buttons.
- B7 "Previous runs": opens, lists the fixture runs, Escape closes it and returns the focus.
- B8 Print emulation of one result of each path: no script error.
- B9 Dark scheme: one result of each path (screenshots only).

**Known defects** (`test_known_defects.py`, each `@unittest.expectedFailure` until the named
package fixes it and removes the mark):

| Test | Defect | Fixed in |
|---|---|---|
| K1 | Server stopped mid-run: the page keeps the waiting view and says it is retrying (FS-O1) | 4 |
| K2 | Server restarted on the same port: the page takes the new token and the drawer lists the runs (FS-O2) | 4 |
| K3 | Two click events on Run in one instant start one run (FS-O4) | 4 |
| K4 | No refused request when choosing "Check a set-up" or reloading on it (FS-O7) | 4 |
| K5 | Right after a load the mark shows the run's real elapsed time (FS-O8) | 4 |
| K6 | A request the server holds for longer than the time limit gives a message (FS-I1; the fixture server delays one route) | 4 |
| K7 | The drawer is a modal dialog; Tab stays inside (FS-O9) | 5 |
| K8 | The skip link is the first tab stop and moves the focus to the content (FS-O12) | 5 |
| K9 | No visible control under 32 × 32 px at 390 px with every fold open on the along-coil and recipe results (FS-O10; size from open point O9) | 5 |
| K10 | A summary with one broken card shows every other card and a note for the broken one (FS-I2) | 5 |

**Acceptance.** The job is green; it takes under 15 minutes; five runs in a row by
`workflow_dispatch` pass without a retry (no flaky test); the four source-check jobs are not
longer than before beyond noise; the screenshot artifact holds both sizes of every stored result.

**Tests.** As above. No fixed sleeps: wait on selectors, responses and network idle.

**Screenshots.** The artifact of this job is the screenshot source for every later package (R1).

**Risks and fallback.** Flaky waits: every wait names what it waits for. Browser download
blocked: cache the Playwright browsers folder keyed on the pinned version. Fixtures drift from
real runs: they are made by the plain layer from committed results at test time; one flow (B2)
uses the real check and start routes.

---

## Package 3 — The contract (small)

**Purpose.** Write down what the page reads, check it in the tests, and let the page refuse a
stored run it cannot read instead of drawing it wrong.

**Scope.** Four JSON Schemas (Draft 2020-12, as `physicroll/run_contract.py` uses), a version
rule, the page checking the schema of a summary.

**Files added.** `physicroll/_resources/schemas/band-app-summary-v1.schema.json`,
`band-app-meta-v1.schema.json`, `band-app-check-v1.schema.json`, `band-app-run-v1.schema.json`
(they ship in the wheel by the existing glob). `tests/test_band_app_schema.py` (skips without
`jsonschema`, as `tests/test_run_contract.py` does).

**Files changed.** `physicroll/band_plain.py`: `SCHEMA_REVISION = 1` beside `SCHEMA`, and the key
`schema_revision` in the outputs of `plain_summary` and `setup_summary` (an added key).
`01_core.js`: the names and lowest revisions the page reads (`physicroll.band_plain.v1`: 1).
`07_events.js` (`poll`): a summary with another name, or a revision above the page's, shows "This
run was made by another version of the app. Its report and files are below." with the report and
download buttons, and no result view. A summary without `schema_revision` is revision 1.

**The version rule** (written in each schema's `description` and next to `SCHEMA` in
`band_plain.py`): adding a key raises `schema_revision` by one and keeps the name; removing,
renaming or retyping a key makes a new name (`…v2`), which the page must be taught before the
plain layer writes it. The schemas are strict at the top level (required keys and types) and
open (`additionalProperties: true`) inside the views, so an added key never fails a stored run.

**Must not change.** Any existing key of the summary, `/api/meta`, the check reply or the run
status; `result.json`; the report.

**Acceptance and tests.** The summaries of the ten committed demos, and the dry-run-like and
sensor results of `tests/test_band_plain.py`, validate; `/api/meta`, a check reply, a run status
(waiting and done) validate; a schema without one required key fails a summary (the schemas
bite). Browser: a stored run without `schema_revision` opens; a fixture with name `…v9` shows the
message (add to `test_results.py`). Under 20 s without the browser.

**Screenshots.** The "another version" message at both sizes.

**Risks.** A schema too strict fails real summaries: the ten demos plus the dry-run-like results
are the gate, and inner views stay open.

---

## Package 4 — Connection and runs (medium)

**Purpose.** The page keeps working, and says plainly what happens, when the app stops, restarts
or answers slowly; runs can be deleted; the run list stays fast.

**Scope and checkable items.**

- 4.1 **Server gone during a run (FS-O1, K1).** `api` failures (status 0 or a time-out) in `poll` no
  longer replace the view: the waiting view stays and shows "The app does not answer. Trying
  again…", retrying after 1, 2, 4, 8, then every 15 s, without end. The mark on "Previous runs"
  reads "not answering" instead of "running, N s". When the server answers again the poll goes on;
  a run that the restarted server lists as interrupted shows the interrupted view.
- 4.2 **Restarted server, stale token (FS-O2, K2).** The 403 for a wrong token gets an added key
  `code: 'token'`. On it the page saves the unsent answers (`persistNow`) and reloads once (a guard
  in session storage stops a loop: a second 403 within 10 s shows "The app was restarted. Reload
  this page." with a button). `refreshRuns` never shows "No runs yet" after a refused reply; it
  shows "The run list could not be read." with a retry button.
- 4.3 **Double start (FS-O4, K3).** `startRun` sets `S.starting` and disables the Run button at the
  click, before `settle()`; it is enabled again only when the start is refused. `POST /api/runs`,
  `…/variant`, `…/rerun` and `…/sensitivity` carry a random `request_id`; the server keeps the last
  100 ids with their run id and answers a repeat with the same id (202), starting nothing.
- 4.4 **The stale "running" mark (FS-O8, K5).** `RunStore.list` fills `elapsed_s` for a running run
  the way `RunStore.get` does.
- 4.5 **The refused request on first load (FS-O7, K4).** Cause in section 0 item 9. The page does not
  send `/api/case/check` on the set-up path while the product is empty; it shows the quiet
  "required" state it shows today. The first check goes when a product is chosen. The server is
  unchanged.
- 4.6 **Request time limits (FS-I1, K6).** `api` takes a time limit through `AbortController`: 20 s
  for checks, edits and starts, 15 s for each poll, 60 s for `/api/meta`. A time-out is handled as
  "does not answer" (4.1); a start that timed out is retried with the same `request_id` (4.3).
- 4.7 **Stored runs: delete and a limit on scanning (FS-I8).** `POST /api/runs/<id>/delete` (token;
  the id pattern; 409 while the run is queued or running; removes that one folder under the runs
  root, then the record; runs made from it stay and show "made from a deleted run"). The page:
  "Delete this run" under "Take it with you" on a result, and a delete button per item in
  "Previous runs", each after a question ("Delete the run "…"? Its folder is removed from this
  computer."). `GET /api/runs` returns the newest 100 records (`?limit=` up to 1000) with
  `total`; the drawer says "100 of 340 runs shown; the others are in the runs folder". `estimate`
  and `_status` iterate the records without copying them all.

**Files changed.** `physicroll/band_app.py` (4.2 key, 4.3, 4.4, 4.7); `01_core.js` (`api`,
retry, token reload, request id); `07_events.js` (`poll`, `startRun`, `refreshRuns`, `watchTick`,
`paintMark`); `06_result.js` (`renderDrawer`, delete buttons); `06c_setup.js` (delete button on a
set-up result); `05_input.js` or `01_core.js` (the held check, 4.5); `app.css`; `docs/band-app.md`
sections 7 and 10 (delete; what the page does when the app stops). Built with `build.py`.

**Must not change.** The run files and their names; the queue (one run at a time); cancel of a
queued run; anything on the result views except the delete button.

**Acceptance.** K1 to K6 pass (their expected-failure marks removed). Unit tests
(`tests/test_band_app_runs.py`, new, named in `verify_tests.sh`): a repeated `request_id` starts
one run; `elapsed_s` is a number for a running run in the list; delete refuses a running run,
refuses a bad id, removes only its folder, and a restarted server no longer lists it; the list
limit and `total`; the token 403 carries `code`. Under 30 s with the fake engine.

**Screenshots.** The waiting view while the app does not answer; the drawer with delete buttons
and with the "100 of N" line; the delete question; both sizes.

**Risks.** A reload loop on a 403: guarded (4.2). Deleting the wrong folder: the id pattern and the
parent check of `RunStore._folder` are reused, and a test creates a folder beside the runs root
and checks it survives.

---

## Package 5 — Page robustness and access (medium)

**Purpose.** A script error costs one card, not the page; the drawer, the skip link and the phone
targets meet the access basics.

**Scope and checkable items.**

- 5.1 **Error handler (FS-I2).** `window.onerror` and `unhandledrejection` show a banner "Part of this
  page failed to draw. Your answers and runs are safe. Reload the page." and send the message
  (at most 4 KiB, no answers) to `POST /api/client-error` (new; token; written to the log in
  desktop mode, to the console otherwise). Every `api(...).then` chain ends in a shared `.catch`
  that does the same.
- 5.2 **One bad card must not blank a result (FS-I2, K10).** `renderResult` and `renderSetupResult`
  build the result from a list of parts; each part is made inside `part(title, fn)`, which catches
  an error and puts in a small card "This part could not be drawn: <title>. The full report has
  it." The rest is drawn as today. From package 10 a chart that fails to mount (an ECharts error,
  or the library missing) is a failed part too: its "chart as a list" fold opens in its place.
- 5.3 **The drawer as a dialog with focus kept inside (FS-O9, K7).** "Previous runs" becomes a
  `<dialog>` opened with `showModal()`, named by its heading, the first run item focused; Tab and
  Shift-Tab stay inside; Escape and Close return the focus to the "Previous runs" button; on a
  phone it fills the screen.
- 5.4 **A skip link (FS-O12, K8).** `PAGE_TEMPLATE` (in `band_app_assets.py`, the hand-kept head)
  gains `<a class="skip" href="#app">Skip to the content</a>` as the first element of `<body>`;
  `#app` gets `tabindex="-1"`; the link shows on focus only.
- 5.5 **Small tap targets on a phone (FS-O10, K9).** Under `(max-width: 600px)` and `(pointer:
  coarse)`: every button, link button (`.btn.link`), chip, tab, fold summary (`details > summary`)
  and focusable mark at least 32 × 32 px (O9), primary buttons 44 px high; spacing so two targets
  do not overlap.

**Files changed.** `01_core.js`, `06_result.js`, `06c_setup.js`, `07_events.js`, `app.css`,
`physicroll/band_app_assets.py` (`PAGE_TEMPLATE` only, by hand; then `build.py`),
`physicroll/band_app.py` (`/api/client-error`). Tests that cut `renderResult` or `renderDrawer`
by name are kept working (R6) or moved to the browser job in this package.

**Must not change.** The order, wording and content of the result cards; the drawer's content.

**Acceptance.** K7 to K10 pass; B1 to B9 still pass; a unit test for `/api/client-error` (token,
size cap, JSON only). Every result of B4 has no part-failure card (the guard must never trigger
on a good summary).

**Screenshots.** The drawer as a dialog (both sizes); the skip link focused; one recipe and one
along-coil result at 390 px with folds open; the part-failure card (injected).

**Risks.** Native `<dialog>` focus handling differs between browsers: the test runs in Chromium
(the engine of Edge); `askFirst` already uses `<dialog>` with a fallback, and the drawer uses the
same pattern.

---

## Package 6 — Design step: the clickable prototype (small)

**Status: done.** Built under `docs/dev/gap-implementation/prototypes/interactive-results/` and used by the owner;
the choices are amendments A1 to A5 (P1 and P2: ECharts for every plot; P3: the table helper; P4:
both set-up views, chosen by the person; P5: open). The prototype moves into
`docs/dev/gap-implementation/prototypes/interactive-results/` with the brief (its vendored files
stay out of the wheel). The text below is kept as the record of what was asked.

**Purpose.** Let the owner see and use the proposed interactions on real results, and choose
hand-written or library charts and tables, before packages 8 to 10 are built.

**Scope.** A static prototype under
`docs/dev/gap-implementation/prototypes/interactive-results/`: `index.html`, `proto.js`,
`proto.css`, `data/*.js` (the summaries of the along-coil, recipe and set-up demos, made from the
committed results by `make_data.py` and written as `window.DATA = …` so the page opens from a
file without a server), and `vendor/` with uPlot and ECharts **for the prototype only** (not
shipped; licence files beside them). It reuses the app's CSS tokens so it looks like the app.

**What it must show** (three results screens, both sizes):

- **A. Set-up result, "How close each limit is, pass by pass"**: today's per-pass tabs and the
  proposed **route view** (checks as rows, passes as columns) with sort by margin share, filter by
  status (outside, close, within, depends), a pinned pass (its column marked, and the same pass
  marked in the proposed-passes chart), a row opening its reasons, copy and CSV. On the phone: the
  route view as one block per check with the passes as a row of marks.
- **B. "Along the coil": the speed timeline and the crown and bending chart**, with one read-out
  line across both, zoom in time (buttons and a drag on desktop), series on and off (estimate,
  friction end), export (SVG, PNG, CSV). **The timeline is drawn three ways side by side**: by hand
  (today's SVG with the proposed layer), with uPlot 1.6.32 (MIT, about 51 KB), and with ECharts
  6.1.0 (Apache-2.0, about 1.12 MB full, 500 to 715 KB in its smaller builds); each panel states
  its size, whether a point can be reached by keyboard, and how it prints.
- **C. "The recipe, state by state"**: fixed header and first column, pin a state, filter rows
  ("mine differs", "outside the window", "no model"), a friction-end switch in place of today's
  "+1", copy for the recipe sheet. On the phone: today's stacked blocks with the same filters.

A small fourth panel, if time allows: "Previous runs" with search, filters and "compare two".

**What is decided from it** (recorded as amendments A-n of this brief, with the date):

| # | Decision | Default if the owner does not choose |
|---|---|---|
| P1 | Time charts: hand-written, uPlot, or ECharts | hand-written |
| P2 | If ECharts: which other chart types move to it (the specific charts stay hand-written in every case: limits grid, valve map, strip drawing, range and margin bars) | none |
| P3 | Tables: the hand-written helper, or Tabulator for "Previous runs" only | the helper everywhere |
| P4 | The set-up table opens as per-pass tabs (today) or as the route view | per-pass tabs, route view one click away |
| P5 | Interactions the owner finds noise and drops | none dropped |

**Acceptance.** The owner has used the prototype on a desktop and a phone (or the 390 px
screenshots) and the choices P1 to P5 are written in the amendments. The prototype is not tested
in CI and is never imported by the app.

**Risks.** A prototype that looks finished raises expectations of speed: the hand back states the
effort of each choice (package 9 and 10 texts).

---

## Package 7 — Installer, first release (medium)

**Purpose.** Turn package 1 into a program a pilot user installs, starts from the Start menu,
quits, and updates by installing a newer version over it.

**Scope and checkable items.**

- 7.1 **The window**, as the rule of package 1 decided; `--window auto` default.
- 7.2 **Quit.** In desktop mode the top bar has "Quit the app". With a run going it asks first
  ("A run is going. Quitting stops it; it will be listed as interrupted."). After `POST /api/quit`
  the page shows "The app has stopped. You can close this window."
- 7.3 **Idle stop.** In desktop mode the page sends `POST /api/alive` every 30 s while open. The
  app stops when no page has been heard from for 15 minutes (O3) and no run is queued or running;
  in Edge mode also 10 s after the Edge window's process ends, once no run is going. Never in
  developer mode.
- 7.4 **One instance.** An operating-system lock on `<data>\app.lock` (`msvcrt.locking`) plus a
  JSON line with process id, port and version. A second start opens a window on the first
  instance's address and exits. A lock whose owner does not answer `GET /` with the server name
  `band-app` is stale and taken over. A named mutex `Local\BandScreeningApp` (`ctypes`) lets the
  installer see a running app (`AppMutex` in the `.iss`) and ask the user to quit it first.
- 7.5 **The port.** The last port used (in `<data>\settings.json`) is tried first, so a tab left
  open and its unsent answers survive a restart; a free port otherwise (O4).
- 7.6 **No process left behind.** On Windows the app puts itself in a job object that ends its
  pool children when it ends (`ctypes`, `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`); smoke S9 is asserted
  (zero processes 10 s after a quit during a run).
- 7.7 **Version in the page.** A line at the foot of every screen: "Band Screening 0.3.0 (build
  abc1234, 2026-12-20)" from `meta.desktop` and `meta.engine.package`; in developer mode the
  package version only.
- 7.8 **Logs and folders.** In desktop mode, "Open the runs folder" and "Open the log folder" (in
  "Previous runs" and on the error views): `POST /api/open-folder` with `{"which": "runs" | "logs"}`
  opens that folder (`os.startfile`); the browser never sends a path.
- 7.9 **Error texts (FS-I10).** In desktop mode `INTERNAL_ERROR_TEXT` and `SUMMARY_ERROR_TEXT` end
  with "The details are in the app's log: use "Open the log folder"." and show that button.
  Developer mode keeps today's texts (they are made by a function of the mode; the constants stay).
- 7.10 **Release on a tag.** `windows-app.yml` also runs on tags `v*`: it fails if the tag differs
  from the `pyproject.toml` version, builds, runs the smoke test, and keeps the installer as an
  artifact for 90 days (O13).
- 7.11 **Signing, switched off.** A step `if: vars.SIGN_WINDOWS == 'true'` signs the program and
  the installer with Azure Artifact Signing (its GitHub Action), and the `.iss` `SignTool` line is
  used only then. Off for the pilot; the guide says what the user sees unsigned.
- 7.12 **Uninstall keeps the runs.** The uninstaller removes the program folder only; runs, logs
  and settings stay (O14). Smoke S7 checks it.
- 7.13 **The guide.** `docs/band-app.md` section 1 gains "Installing on Windows" (text below);
  section 7 says where the installed app keeps runs; section 10 gains entries for "Windows
  protected your PC", "Where are the logs?", "The app is already running"; `README.md` one
  paragraph and the installer's artifact name.

**Files changed or added.** `physicroll/band_desktop.py`, `physicroll/band_app.py` (routes of 7.2,
7.3, 7.8; error texts by mode), page sources (`01_core.js`, `07_events.js`, `06_result.js`,
`app.css`), `packaging/windows/band-app.iss`, `.github/workflows/windows-app.yml`,
`packaging/windows/smoke_installed.py`, `docs/band-app.md`, `README.md`, `docs/limitations.md`.

**Must not change.** Developer mode: no Quit, no heartbeat, no idle stop, today's texts. The
engine. The installer's `AppId`.

**Acceptance.** Smoke S1 to S9 asserted; a second start opens the first instance (smoke S10:
start twice, one process, one lock); installing the new installer over the old keeps the runs and
replaces the program (smoke S11: install build N, make a run, install N again with a higher
`AppVersion`, the run is listed); the installer refuses to proceed while the app runs (manual,
plant PC). Unit tests in `tests/test_band_desktop.py`: idle rule with a fake clock (stops only
with no heartbeat and no run), lock taken and stale lock taken over, `open-folder` refuses any
other `which` and is absent in developer mode, error text by mode. Browser: Quit (with and without
a run going), version line, the two folder buttons present only in desktop mode (the fixture
server started with `desktop`).

**Screenshots.** The top bar with "Quit the app"; the quit question; the stopped page; the version
line; "Previous runs" with the folder buttons; the desktop error view; both sizes. The Start menu
entry and the installer's pages on Windows (owner or plant IT).

**How to install and remove** (text for the guide, section 1):

> **Install (Windows 10 or 11).** Run `band-screening-setup-<version>.exe`. It installs for you
> only and does not ask for an administrator. While the installer is not signed, Windows may show
> "Windows protected your PC": choose "More info", then "Run anyway" (or ask your IT department to
> allow it). Start the app from the Start menu, "Band Screening". It opens in its own window (or
> in your browser) and runs on this computer only.
>
> **Your runs** are kept in `%LOCALAPPDATA%\Band Screening\runs`, and the app's log in
> `…\logs`. "Previous runs" has buttons that open both folders.
>
> **Update.** Run the newer installer; your runs stay. Quit the app first (the installer asks).
>
> **Remove.** Windows Settings, Apps, "Band Screening", Uninstall. Your runs, logs and settings
> stay in `%LOCALAPPDATA%\Band Screening`; delete that folder yourself if you no longer need them.
>
> **Stop the app.** "Quit the app" in the top bar. If you just close the window, the app stops by
> itself after 15 minutes without a page and without a run.

**Risks.** SmartScreen or company policy blocks the unsigned installer: the pilot goes through
plant IT; signing is one switch away (7.11). Edge mode turns out unreliable after release:
`--window browser` is a setting in `settings.json` and a Start menu entry "Band Screening (in my
browser)".

---

## Package 7b — A data sheet to take to the shopfloor (large)

Added by A6. Built after package 7 and before package 8: it needs nothing of the view-model,
table or chart work; it touches the input steps, not the result pages, so it does not collide with
packages 8 to 10; and it should not hold up the installer's first release, which the pilot needs
first. It ships to pilot users as the next installer (an update over the old, D5).

**Purpose.** An engineer downloads, for the way in, starting point and product they chose, the
list of data points the app asks for, with what each means, its unit, its allowed values and the
value the tool takes if it is left empty; fills it in on paper, on a phone or in Excel at the mill
from the process manual or SCADA; and uploads it back into the app, which reads it, shows what it
read and applies it only after the person has looked.

**Scope.** A sheet made from the app's own question tables; three forms (Excel workbook, JSON,
printable page); reading the workbook and the JSON back; a review screen; no OCR and no free-text
parsing.

### 7b.1 What is in the sheet

Made by `physicroll/band_sheet.py` (new, standard library only) from the same tables the form uses:
`band_plain.QUESTIONS` (the steps and the 14 add-on groups), and on the set-up path also
`SETUP_ADDON_GROUPS`, `SETUP_MILL_FOLDS` and `RECIPE_QUESTIONS` with `RECIPE_FOLDS` ("Propose
passes for me" and "Your recipe values"); never anything the form does not ask.

- **Which questions.** The way in (causes or set-up) and its steps in the app's order (`STEPS`,
  `SETUP_STEPS`); the starting point and, on the set-up path, the product chosen. The main
  questions of each step always; the add-on groups the person ticks in the download dialog
  (default: the groups already filled in, O28); questions with `show_if` are included with the
  words "only if <question> is <answer>"; questions whose `family` does not fit the band kind
  chosen are left out (for an unchosen kind both are included and marked). Quick or detailed does
  not change the questions (a profile changes the depth of the run, not the inputs), so the sheet
  does not depend on it.
- **One row per data point**, with: `id` (the question id, the stable key; a list item gets
  `route.2.exit_gauge`), the question in plain words (`wording`), the description (`help`), the
  unit (`unit_label`; values are in the app's units, the same as the form), the allowed range
  (`lo_si`, `hi_si` turned into the unit) or the choices (their labels), the default the tool takes
  when left empty and where it comes from, an empty **"Your value"** cell, and an empty **"Where it
  comes from"** cell (measured or estimated, as the form's origin mark; empty means estimated).
- **The default and its source**, by the question's `unknown` rule: `preset`: the starting point's
  value (`answers_from_case(preset['case'])`), with the source words "typical value of the
  starting point: <label>" or, for the product's starter values (`product_defaults`, the questions
  it fills), "literature value for <product> at <gauge>, to confirm" (`LITERATURE_LABEL`); `null`:
  "none: if left empty, the tool treats it as not known" (observations and optional inputs);
  `empty`: "none: an empty list". "Don't know" is written as leaving the cell empty.
- **Lists** (`kind` `list`: the route passes, the band list and the other rows of fields) go in
  their own block with one row per item and one column per field (`fields` of the question), with
  as many empty item rows as the starting point has plus three; `numbers` and `positions` are one
  cell with values separated by `;`; the nozzle header (`nozzles`) is one cell with the level of
  each nozzle in order, with its help.
- **Head of the sheet**: a short "How to fill this in" (five lines: fill only what you know; leave
  the rest empty and the tool uses the default shown; keep the unit shown; mark measured values;
  upload the file in the app under "Fill in from a data sheet"), the tool version
  (`engine_version()`), the date it was made, the sheet format name `physicroll.band_sheet.v1`, the
  way in, the starting point and the product, and one free field "Name of this case". Nothing else
  that names a person, a plant or a mill.

### 7b.2 The forms

- **Excel workbook (.xlsx)**, written with `zipfile` and XML strings (an .xlsx is a zip of XML
  parts: `[Content_Types].xml`, `_rels/.rels`, `xl/workbook.xml`, `xl/_rels/workbook.xml.rels`,
  `xl/styles.xml`, one `xl/worksheets/sheetN.xml` per sheet; strings inline, `t="inlineStr"`).
  Layout: one sheet per step ("What do you see?", "What are you rolling?", "Your mill", and on the
  set-up path "Recipe"), plus "Lists" and "About" (head and version). Each step sheet: groups as
  bold heading rows in the app's order, the header row frozen (`<pane ySplit="1"
  state="frozen">`), column widths set (`<cols>`), the "Your value" and "Where it comes from"
  columns white and unlocked, every other column shaded and locked, the sheet protected without a
  password (`<sheetProtection sheet="1">`) so a slip of the hand cannot edit an id; a drop-down
  for choices, yes/no and "measured, estimated" (`<dataValidations>` with an inline list; lists
  longer than Excel's 255-character limit are written on the "About" sheet and referenced). No
  formulas, no macros, no external links, no conditional formatting (O27).
- **JSON** (`.json`): the same content as one object (`sheet`, `tool_version`, `made`, `way_in`,
  `preset`, `product`, `case_name`, `rows: [{id, step, group, wording, help, unit, range,
  choices, default, default_source, value, origin}]`). For people who script or use SCADA exports.
- **Printable page**: one standalone HTML file (no script, inline style, served and saved like the
  report under the report's no-script policy) with the same rows as boxes to write in and tick
  boxes for choices, laid out for A4 and readable on a phone. Printed from the browser (PDF if the
  person prints to PDF); no PDF is made by the app. It can be filled on paper and typed into the
  workbook or the app later; it is not read back.
- **CSV** is not offered (O29): it cannot hold the lists, the head or the drop-downs, and decimal
  commas make it ambiguous in European Excel settings.

### 7b.3 The upload, and the review

- **Where.** On the first step of each way in, beside "Start from" (where "Open a case file" sits
  today): "Get a data sheet" (opens the dialog: groups to include, form) and "Fill in from a data
  sheet". No new way in, no new step. The front screen is unchanged.
- **How.** The page reads the chosen file (`FileReader`, as for a case file), and sends it as
  base64 in JSON to `POST /api/sheet/read` (token; JSON only, the existing 1 MiB body limit, so a
  file up to 700 KiB; the page refuses a larger file before sending: "A data sheet is normally far
  smaller: check that you chose the right file"). Download is `POST /api/sheet/make` with the
  page's way in, starting point, product, groups and form; the reply is the file, saved through a
  `blob:` link as today's downloads.
- **What is read.** Only the `id`, "Your value" and "Where it comes from" columns, and "Name of this
  case". Rows are matched by id, not by position: reordered rows, extra columns, blank rows,
  inserted notes rows and other sheets are ignored. Values: numbers typed as text are read; a
  decimal comma is read when it is the only separator ("0,03"); "1,500" (could be a thousands
  separator) needs a look; a unit typed into the cell is accepted when it is the row's unit
  ("700 m/min" in an m/min row) and needs a look otherwise (no unit conversion, O32); choices by
  their label or their value; yes/no as yes, no, y, n, 1, 0; lists as `;` separated; empty means
  not given.
- **Each row ends in one of these, with its reason in plain words**: *accepted*; *out of range*
  ("Exit speed 2 400 m/min is above the 12 000 m/min the tool accepts"); *not understood* (text
  where a number is needed); *unit does not match* ("the sheet's unit for this row is µm; you wrote
  mm"); *not asked with your other answers* (a `show_if` or band-kind question that the other
  answers hide: kept aside, not applied); *unknown id* (a row the tool does not know: from another
  version, or typed by hand); *not for this way in*; *empty* (counted, not listed).
- **The review screen** (a dialog, the page's pattern): "42 values read, 3 need a look, 2 not
  used"; the three lists with question, value and reason, each with a "Go to the question" link
  after applying; a line naming the answers already given in the form that the sheet would replace
  ("This replaces 5 answers you gave": the `askFirst` pattern), with "Apply" and "Cancel". Nothing
  is applied before "Apply"; nothing read is dropped without being listed.
- **Applying.** Accepted values become answers with their origin mark (measured, or estimated when
  the cell was empty or said so); the case name if given; then the normal check
  (`/api/case/check`), whose reconciliation notices (for example a redrawn spray header) show as
  today. The starting point is not changed: a sheet made for another starting point or way in is
  read against the current one, and the review says "This sheet was made for <starting point>;
  you are on <current>" so the person can switch first.
- **An older sheet.** The format name is checked (`physicroll.band_sheet.v1`; another name is
  refused with "This sheet was made by another version of the tool; get a new sheet"); within v1,
  ids the current tool does not know are listed as unknown, ids renamed since are mapped by
  `band_sheet.RENAMED_IDS` (empty now), and a row whose unit column differs from the current unit
  needs a look. The tool version and date of the sheet are shown in the review.

### 7b.4 Rules

- No OCR, no free-text parsing: only cells and JSON fields by id.
- A file is data. Nothing in it is evaluated: a cell with a formula (`<f>`) is not read ("a
  formula: type the value instead"), its cached value ignored; a workbook with macros
  (`vbaProject.bin`, a macro content type) is refused whole; external link parts and anything not
  listed above are never opened. Before parsing, every XML part is refused if it holds a
  `<!DOCTYPE` (no entities); the zip is refused above 50 parts, above 20 MB uncompressed in all or
  above 5 MB for one part, or with a compression ratio above 100; at most 3 000 rows and 500
  characters a cell are read. JSON above 700 KiB or deeper than 6 levels is refused.
- The sheet never holds or asks for a person's name, a plant or a mill name beyond the free "Name
  of this case" (which the app already has).
- Logged (desktop mode, package 7's log): that a sheet was made or read, its form, its size and the
  counts by status; never a value.

### 7b.5 Files

`physicroll/band_sheet.py` (new: `make(way_in, preset, product, groups)` → rows; `to_xlsx`,
`to_json`, `to_html`; `read_xlsx`, `read_json` → rows of (id, value text, origin text); `judge(rows,
answers, preset)` → statuses); `physicroll/band_app.py` (`POST /api/sheet/make`,
`POST /api/sheet/read`); page sources (`05_input.js` or `02_questions.js` for the two links,
`07_events.js` for the dialogs, `app.css`); `docs/band-app.md` (a new section "A data sheet for the
shopfloor" in section 2, and section 8 for the file rules); `docs/limitations.md`;
`tests/test_band_sheet.py` and `tests/test_band_app_sheet.py` (new, both in `verify_tests.sh`);
`tests/fixtures/sheets/` (workbooks saved by spreadsheet programs, below).

**Must not change.** The question tables, their counts and wording (the sheet reads them); the
case built from the same answers; "Open a case file"; the front screen.

### 7b.6 Acceptance and tests

- **Round trip** (unit, under 40 s, no engine): for every starting point and worked example of
  both ways in, make the sheet, fill "Your value" by script from that example's own answers
  (`answers_from_case`), write the workbook and the JSON, read them back, apply: the answers and the
  built case equal those of answering in the app (`case_from_answers`), origin marks included.
- **Tolerances**, each a test: reordered rows, extra columns, blank rows, numbers as text, decimal
  comma, "1,500", unit in the cell (same and other), choice by label and by value, yes/no forms,
  list rows with gaps, a formula cell, a macro workbook, a zip bomb fixture, a DOCTYPE part, an
  unknown id, a `show_if` question hidden by the other answers, a sheet of another starting point,
  a sheet with another format name.
- **Real spreadsheet programs**: workbooks made by `to_xlsx`, opened, filled and saved once by
  Microsoft Excel and by LibreOffice Calc (the owner or the planner, by hand), committed as
  fixtures; they read back to the expected answers (Excel and LibreOffice change inline strings to
  shared strings and rewrite styles: the reader handles `xl/sharedStrings.xml` and cell types
  `s`, `str`, `inlineStr`, `n`, `b`). If LibreOffice can be installed in the browser job within a
  few minutes, that job also round-trips a fresh sheet through `soffice --headless --convert-to
  xlsx` (O30).
- **Browser**: download each form; upload a filled workbook; the review counts; Cancel applies
  nothing; Apply fills the form with the marks and the check runs with no refused request; the
  "replaces N answers" question; both sizes.
- **Acceptance**: the tests pass; the pinned counts unchanged; one engineer (owner) fills a printed
  sheet and a workbook from a real process manual and uploads it (the hand back records what
  needed a look and why).

**Screenshots.** The download dialog, the printable page (print preview and 390 px), the workbook
in Excel or LibreOffice (frozen header, shaded columns, a drop-down), the review screen with each
status, the form after applying; both sizes.

**Guide text** (section 2, new subsection):

> **A data sheet for the shopfloor.** If you collect the values away from the computer, choose
> "Get a data sheet" on the first step. It lists every value the app will ask for your choice of
> way in, starting point and product: what it means, its unit, the values it may take, and what
> the tool uses if you leave it empty. Take it as an Excel file, a JSON file, or a page to print.
> Fill in only what you know and mark what you measured. Back at the computer, choose "Fill in from
> a data sheet": the app shows what it read and what needs a look before it changes any answer.
> Write numbers in the unit shown; the app does not convert units or read handwriting.

**Register row.** L-APP-24 (below).

**Size.** Large (the workbook writer and reader with their safety rules are most of it).

---

## Package 8 — View-model with typed values, ids and complete chart descriptions (medium)

**Purpose.** Give every table cell and chart point that packages 9 and 10 make interactive its
number, unit and a stable id, beside the text it has today, so sorting, filtering, a pinned pass
and CSV never parse words; and make every chart description complete enough that the page's
ECharts adapter (package 10) draws it without knowing anything of the engine (A1). Carry the
set-up view preference (A4).

**Scope.** Added keys only (R3); `schema_revision` becomes 2; the schemas gain the keys.

**What is added** (`physicroll/band_plain.py`; never retyping an existing key):

| View (function) | Added keys |
|---|---|
| every view with passes (`setup_view`, `_gauge_view`, `_temperature_view`, `recipe_view`, `along_coil_view`, card specs with a pass axis) | `pass_id` on each pass and point: the route label (for example `F2`) or the proposed pass's id; the same id in every view of one result |
| set-up rows (`_row_view`) | `id` (`class_id`), `num`: `{value, unit, limit, limit_unit, margin, margin_unit, share_lo, share_hi}` in SI, null where the row has none |
| route view (new key of `setup_view`) | `route_matrix`: `rows` by `class_id` (name, group), `columns` by `pass_id` (with the pass's short name and gauges), `cells[row][col]` = `{kind, status_words, share_lo, share_hi, text, tip}` taken from the same rows (so a test can check identity); `closest_by_pass` |
| operating windows (`_windows_view`), what moves (`_moves_view`) | `id` per setting and per margin; `num` with the window ends, the room and the effect, in SI |
| "Along the coil" tables (`_ac_*_details`) | per table `id`, `columns: [{id, label, unit}]`, per row `id` and `cells: [{text, value, unit}]` |
| recipe states (`_rc_cell`, `recipe_states_view`) | per cell `values: [{end, value, unit}]` and `plant_value`, `window_lo`, `window_hi` where the record has them; per row `id` (the family), per column `id` (the state) |
| proposed passes (`recipe_view` folds) | per row `pass_id`, numbers of gauge, reduction and binding margin |
| shortlist (`_cause`), notes (`trust_notes`), next checks | `sort` keys already numeric where they exist (score, standing); `asks_for_input` on a note; `answered` exists |
| limits grid (`_mill_limits_view`) | per value `pass_id`, `limit_id`, `share`; per pass `worst_share` |

**Chart descriptions** (A1). Every chart that moves to ECharts (package 10, table "What moves")
is described by one of four shapes the view-model already has, each completed here so the adapter
needs nothing else: the card description (`_spec`, `_mk`, `_ref`: types `zones`, `width_lines`,
`width_band`, `range`, `shares`, `pass_levels`, `bars`, `loads`, `records`, `route_friction`,
`cycle`, `valve_map`, `step_response`), the "Along the coil" charts (`ac_timeline_chart`,
`ac_crown_charts`, `ac_tail_charts`), the proposed-passes chart (`recipe_chart`) and the pass
views (`_gauge_view`, `_temperature_view`). Each chart gains, where missing:

- `id` (unique in the result), `kind` (one of the four shapes), `x_kind` (`pass`, `time`,
  `width`, `speed`, `value`), `x_axis` and `y_axis` as `{title, unit, unit_label, log, min, max}`
  (`min`, `max` only where today's drawing fixes them, for example the barrel length of a width
  chart, so the width charts keep the strip drawing's scale);
- per series: `id`, `label`, `mark` (the existing mark id: shape, fill, dash and colour token name
  such as `blue`, never a colour value), `step` where the line is a step, `points: [{x, y, tip,
  pass_id}]` with today's tooltip text in `tip`;
- `references` (limit lines and bands) with `id`, `value` or `from`/`to`, `label`, `tip` (exist on
  card specs; added to the others);
- `hatched` passes with the reason word (thinner or thicker: not credible, outside the model
  range, no roll-gap result), `phases` and `windows` on the timeline (exist), `no_authority` rows
  on the valve map (exist);
- `description`: one or two sentences in the app's words for screen readers (from the card's
  takeaway and how-to-read lines, or the view's own sentence), and `text_alternative` (the "chart
  as a list" lines; exist on cards, added to the others).

**The set-up view preference** (A4). The run's meta, not the summary, holds it (see package 9);
the summary gains nothing for it. `setup_view` gains `route_matrix` (above) so both views are
always in every set-up summary, whatever the preference.

**What stays text.** The sentences of a cause's detail, "how to read this" lines, the details
folds, the "Along the strip" drawing, the headline, every tooltip text, and the report.

**Files changed.** `physicroll/band_plain.py`, the four schema files, `tests/test_band_plain*.py`
where a key list is pinned.

**Must not change.** Any existing key or value; `result.json`; the report; the page (it does not
read the new keys yet).

**Acceptance and tests** (`tests/test_band_app_typed.py`, new, named in `verify_tests.sh`; under
30 s, no engine): on the ten demos, every typed value agrees with its text within the text's
rounding (L17); `route_matrix` cells equal the per-pass rows; every `pass_id` of a result is one of
its route's passes and is the same in every view; every chart has the keys above, every series an
id unique within its chart and a mark whose colour is a token name; every chart point equals a
result row or a value of the drawing it replaces (the L17 tests of `test_band_app_along_coil.py`
and the card tests are extended, not replaced); the summaries validate against revision 2.

**Screenshots.** None (no visible change).

**Risks.** A text made from a number in several places (for example a margin "outside by 0.757 to
3.64 percentage points") has two numbers: the typed form carries both (`share_lo`, `share_hi`).
A chart description that grows by its points: the largest (the roll crown, 163 points; the valve
map, 107 segments) adds a few kilobytes to a summary of 108 to 306 KB.

---

## Package 9 — Interactive tables (medium)

**Purpose.** Sort, filter and export the tables of the results, keep a pinned pass across them,
and show the set-up result pass by pass, as the whole route, or both, as the person chose (A4),
without changing how a table reads when nobody touches a control. The owner chose the
hand-written helper everywhere (A3): no table library.

**The table helper** (file `06f_tables.js`): draws a real `<table>` (or, where today the rows are
a list, keeps the list and adds the controls) from the typed rows of package 8. Controls: sort by
a column (a button in its header, `aria-sort`), status chips that filter, a search box (lists
only), "Columns" to show or hide, the row's details fold (as today), "Copy" and "Download CSV"
(UTF-8 with a byte-order mark for Excel, comma separated, a column with the SI value and one with
the unit beside the text column; O21). State in `S.tables[tableId]`, so it survives a redraw
(FS-I4), a resize and a new run of the same case. Fixed header and first column by `position:
sticky`. At 390 px a wide table becomes one block per row, with the same filters.

**Controls are data, so one can be dropped later** (A5). Every control of this package and of
package 10 has an id (`sort`, `filter_status`, `search`, `columns`, `pin_pass`, `copy`, `csv`,
`route_view`, `readout`, `series_toggle`, `zoom`, `export_png`, `export_svg`, `export_csv`,
`pin_state`, `end_switch`, `compare_two`) and a row in `band_plain.RESULT_CONTROLS` (id, the
tables or charts it applies to, its words), sent as `meta.result_controls`. The page draws a
control only when its id is listed for that table or chart. Dropping a control the owner finds
noise is deleting its row; its browser test is keyed on the same list and is skipped for an id
that is not listed. Nothing else changes.

**The set-up result: pass by pass, the whole route, or both** (A4).

- *The question.* "Show the set-up result" with three choices: "Pass by pass", "The whole route
  (all passes)", "Both" (default). It sits in the run bar of the set-up path, under the quick or
  detailed choice, so it is in sight on both set-up steps while the person fills in the data; no
  new step, no new way in. It lives in its own table `band_plain.DISPLAY_QUESTIONS` (as
  `RECIPE_QUESTIONS` does), sent as `meta.display_questions`; it is not in `QUESTIONS`, so the
  pinned counts (31 / 44 / 223, 29, 14, 139) and the length of `meta.questions` are unchanged, and
  the cause-finding path never shows it.
- *A display preference, not a case input.* The page sends it as `display.setup_view` beside
  `answers` (not inside `answers.values`); the server stores it in the run's `meta.json` as
  `view_pref` (an added key) and in `answers.json` beside the answers; `case_from_answers` never
  sees it. The case, the result, the report and every committed artifact are the same for the
  three choices (tested). A stored run without `view_pref` opens as "Both".
- *Changeable on the result.* The table card "How close each limit is" has the same three choices
  at its top. Changing it redraws the card at once and is remembered for that run
  (`POST /api/runs/<id>/view` with `{"setup_view": …}`, token; writes `view_pref` into that run's
  `meta.json`; no engine run). The input-time choice is remembered in the tab's unsent answers
  like any other, and is the default of the next run.
- *Layout of "Both", desktop.* One card. At the top "The whole route": the route matrix (checks as
  rows, passes as columns; each cell the status mark and the margin bar, the column heads the
  passes with their gauges and counts), with sort by worst margin and the status filter. Under it
  "Pass by pass": today's pass tabs and rows. Selecting a pass column in the route view selects
  that tab below and pins the pass (package 10 marks it in the charts); selecting a tab marks its
  column above. The headline and "closest limit on each pass" lines above the card are unchanged.
- *Layout of "Both", phone (390 px).* The card opens with two tabs, "The whole route" (first) and
  "Pass by pass", so the page does not double in length; the route view is one block per check
  with the passes as a row of marks that open their cell (as in the prototype); the pass tabs as
  today. The pinned pass is shared between the two tabs.
- *"Pass by pass" only* is today's card. *"The whole route" only* is the route view alone; a
  click on a column head opens that pass's rows under the matrix in a fold.

**Tables, in order, with their interactions** (FS §2):

| # | Table (view) | Interactions | Stays as it is |
|---|---|---|---|
| T1 | How close each limit is (`setup_view`, rows and `route_matrix`) | the view preference above; sort by margin share; filter by status; pinned pass (column marked; drives package 10's charts); copy and CSV | the margin bar drawing, details folds, "closest on this pass" tag |
| T2 | Can the mill do these passes? (limits grid card; stays hand-drawn, package 10) | sort passes by worst margin; "outside only"; columns (limits) on and off; CSV | the grid's colours and marks |
| T3 | The recipe, state by state (`recipe_states_view`) | fixed first column and header; pin a state; filter rows: mine differs, outside the window, no model; friction end switch (replaces "+1"); copy for the recipe sheet | the "no model" reasons in tooltips |
| T4 | "Along the coil" tables (`_ac_*_details`) | filter by friction end; fixed header; a row marks its point in the chart (package 10); CSV | the six closed rows and their facts |
| T5 | How far each setting can go (`_windows_view`) | filter "ends inside the range"; sort by room; friction end on and off | range bars |
| T6 | What moves the closest limits (`_moves_view`) | sort by effect; filter by setting | arrows |
| T7 | The proposed passes, folds (`recipe_view`) | sort; CSV | the step chart (package 10) |
| T8 | Previous runs (drawer) | search (name, product, gauge); filter by way in and status; delete (package 4); select two cause-path runs and compare (`compare_summaries`) | the tree of runs made from runs |
| T9 | The shortlist (`causes`) | sort by score, standing or open questions; filter by standing; copy as text | bars, their animation, the detail |
| T10 | How far to trust this (notes) | search; filter "asks for something" | the two folds |
| T11 | What to check next | filter answered or open | answering in place |

**Files.** `06f_tables.js` (new), `06c_setup.js`, `06d_along.js`, `06e_recipe.js`, `06_result.js`,
`06b_charts.js` (limits grid), `07_events.js` (events), `app.css`; `physicroll/band_plain.py`
(`DISPLAY_QUESTIONS`, `RESULT_CONTROLS`); `physicroll/band_app.py` (`meta.display_questions`,
`meta.result_controls`, `display` on the start routes, `view_pref`, the view route).
`docs/band-app.md` sections 4 and 11 (one short paragraph per table; the view preference).

**Must not change.** What a table shows before any control is used (B4 screenshots compared by a
reviewer; with "Pass by pass" chosen the set-up card is today's); the case and result for any view
preference; the pinned counts.

**Acceptance and tests.** Browser (`tests_browser/test_tables.py`): for each of T1 to T11 every
listed control works by mouse and keyboard; sorting orders by the typed value, not the text; a
filter leaves only rows of that status; the CSV downloaded equals the CSV the test builds from the
view-model in Python (R4); the state survives a resize redraw and reopening the run; at 390 px no
sideways overflow; removing one id from `RESULT_CONTROLS` in a fixture hides that control and no
other test fails. The view preference: each of the three choices at both sizes; changing it on the
result is remembered after a reload and does not start a run; "Both" on the phone shows the two
tabs. Unit (`tests/test_band_app_view_pref.py`, new, in `verify_tests.sh`): the three choices give
the same `case.json` and the same engine call (fake engine records its input); `view_pref` is
written and read; the view route refuses another value, a running run's id is accepted, a bad id
is refused; `meta.questions` and the pinned counts unchanged.

**Screenshots.** Each table at both sizes, with controls closed and with one filter and one sort
applied; the set-up card in the three view choices at both sizes; the run bar with the question.

**Size and risks.** Medium. The helper must not grow into a grid library: anything beyond the
listed interactions is out (R2). "Both" on a five-pass route adds about one screen height on a
desktop; the route matrix comes first so a manager reads it without scrolling.

---

## Package 10 — Charts on ECharts, with one interaction layer (large)

**Purpose.** Draw every trend and plot of the result pages with Apache ECharts, as the owner chose
(A1, A2), through one adapter that reads the app's own chart descriptions, and give them one
interaction layer: read-out, series on and off, pinned pass across charts and tables, zoom in
time, export. Nothing a user can do today with a chart gets worse.

### 10.1 What moves to ECharts and what stays hand-drawn

A chart with axes and plotted values moves; a drawing of the mill or the strip, and a small mark
inside a table cell, stays.

| Chart (page function; view) | Moves? | ECharts form |
|---|---|---|
| "Along the coil": speed timeline (`timelineChart`, `speedPanel`; `ac_timeline_chart`) | moves | line, step; phases as `markArea`; the magnified start and end become two zoom presets (`dataZoom` inside, no slider) |
| "Along the coil": crown and bending per friction end (`crownChart`, `crownMag`; `ac_crown_charts`) | moves | lines per estimate, roll crown on a second y axis; bender range ends as `markLine`; magnified spans as zoom presets |
| "Along the coil": tail (`tailChart`; `ac_tail_charts`) | moves | lines |
| The proposed passes (`recipeChart`; `recipe_chart`) | moves | step lines (proposal, your passes), log gauge axis, end labels |
| Thinner or thicker (`multiples`; `_gauge_view`) | moves | one small chart per quantity (a grid each, one instance), hatched passes by `decal` with the reason in the tooltip |
| Temperature (`tempSvg`; `_temperature_view`) | moves | bars per pass with the limit as `markLine` |
| Card types `width_lines`, `width_band` (`widthLines`, `widthBand`) | moves | lines, a band as a stacked area between two lines; x axis fixed to the barrel with the strip drawing's margins |
| Card type `zones`, and the flatness-roll picture in the result and its print block (`shapemeterSvg`) | moves | bars per zone and a line, on the strip drawing's width scale |
| Card types `shares`, `pass_levels`, `bars`, `loads`, `records`, `route_friction`, `cycle` | move | bar, line and scatter as each spec says; references as `markLine` / `markArea` |
| Card type `step_response` (`stepResponse`) | moves | lines with end labels, references as `markLine` |
| Card type `range` (`rangeChart`) | moves | a custom series for the low-to-high bar per row and scatter for its points, category y axis, log x where the spec says |
| Card type `valve_map` (`valveMap`) | moves | a custom series drawing one rectangle per valve and constant-level span (today's segments, shade by level, change lines, "no authority" rows), and a second grid under it with the largest zone error as a line, the two sharing the time axis. A heat map would force a regular time grid; the segments are irregular, so the custom series is the faithful form. |
| Card type `limits_grid` (`limitsGrid`) | **stays** | it is a table of margin marks (passes × limits), drawn with the same margin marks as the set-up table; its interactions are table interactions (T2). O25. |
| The shortlist bars (`barsHtml`) | **stays** | a ranked list of buttons with pictograms, each opening its cause; not a plot with axes. O24. |
| Margin bars, move bars, window bars inside table rows (`marginBar`, `moveBar`, `windowBar`, `endsHtml`) | **stay** | small marks inside table cells, read with their row |
| The strip drawing across the width, nozzles, bands, candidates (`drawStrip`, `stripResult`), the roll outline, spray rows (`03_drawings.js`) | **stay** | drawings of the mill and the strip, not plots; the width charts align to them |
| "Along the strip" marks picture (`alongSvg`), pictograms (`04_pictos.js`), the drawings of the input steps | **stay** | drawings |

Nineteen chart families move; the limits grid, the shortlist bars and the in-cell marks stay. Where
the owner might call a stayed item a plot, an open point offers to move it (O24, O25).

### 10.2 The library: build, exception, licence, serving

- **Which build.** The ECharts common build (6.1.0, 715,020 bytes minified, 239,503 gzip,
  measured in the prototype) holds only the line, bar, pie and scatter series: the heat-map and
  custom series appear in it only as locale words (checked in the file). The valve map and the
  range charts need the custom series. **Chosen: a custom build made once and committed**, with
  line, bar, scatter, heatmap and custom series; grid, tooltip, legend, dataZoom, markLine,
  markArea, aria, visualMap and title components; the SVG renderer only. Made here from the npm
  package `echarts@6.1.0` with `esbuild@0.25.0` (`--bundle --minify --format=iife
  --legal-comments=eof`): **701,191 bytes minified, 237,344 gzip**; without heatmap, custom and
  visualMap it is 634,435 bytes, so the two series cost 67 KB; adding the canvas renderer would
  add 14 KB and is not wanted. The core, not the series, is most of the size.
- **The recipe to remake it** (committed): `packaging/echarts/package.json` and
  `package-lock.json` (echarts 6.1.0, esbuild pinned), `packaging/echarts/entry.js` (the list of
  series, components and the renderer, `window.echarts = echarts`), `packaging/echarts/build.py`
  (runs `npm ci` and esbuild, writes `physicroll/_resources/vendor/echarts.min.js`, prints its
  size and SHA-256). Node is needed only to remake it, never to build the app or run it. The
  browser job of package 2 (which has Node) rebuilds it and checks the SHA-256 equals the
  committed file's, so the committed file is always what the recipe makes.
- **The written exception** (R8, decision D3 as amended by A1): *ECharts 6.1.0 is vendored as one
  file for every plot of the result pages. Licence Apache-2.0; its `NOTICE` and the licences of
  the code it bundles (zrender, BSD-3-Clause; tslib, 0BSD; the D3 parts it carries, BSD-3-Clause)
  ship beside it. Size 701,191 bytes. No other chart library is allowed while this exception
  holds.* (The second exception, three.js for the 3D view, is A13; it draws no chart.)
- **Licence files.** `physicroll/_resources/vendor/` holds `echarts.min.js`,
  `echarts.LICENSE`, `echarts.NOTICE`, `zrender.LICENSE`, `tslib.LICENSE`,
  `echarts.LICENSE-d3`; `pyproject.toml` package data gains `_resources/vendor/*` (the wheel
  carries them); the PyInstaller spec takes them with `_resources` (the installer carries them);
  `packaging/THIRD-PARTY-NOTICES.md` lists them; `scripts/check_installed_wheel.py` checks the
  six files are in the installed wheel.
- **Content policy.** Neither the common build nor the custom build contains `eval(` or `new
  Function` (searched); ECharts sets element styles, which `style-src 'self' 'unsafe-inline'`
  already allows; it loads no font, image or script. Its text holds `http://` only as XML
  namespaces and a licence address, never fetched. The policy stays as it is (`script-src
  'self'`). `build.py` is unchanged: the vendored file is never joined into `app.js` (its
  `http://` strings would fail the build's check, rightly, for the app's own code).
- **Serving.** `band_app.py` gains `GET /vendor/echarts.min.js` (from a fixed list of one name;
  read from the package's `_resources/vendor` with `importlib.resources`, as `physicroll/resources.py`
  does; `text/javascript`; the same headers and Host check as `/app.js`; no token, like
  `/app.js`). `PAGE_TEMPLATE` gains `<script src="/vendor/echarts.min.js" defer></script>` before
  `app.js` (deferred scripts run in order).
- **If the file does not load** (a damaged install): the page draws no chart, opens every "chart
  as a list" fold, and shows one line "Charts could not be drawn: the chart library is missing.
  Reinstall the app." The rest of the result works (package 5's part guard).

### 10.3 The adapter (one file, `06g_echarts.js`)

- **One way in.** `ecOption(desc, ctx)` turns one chart description of package 8 (any of the four
  shapes) into an ECharts option; `ecMount(root)` runs after each result render: every
  `<div class="ecchart" data-chart-id>` the render wrote gets an instance (`echarts.init(el, null,
  {renderer: 'svg'})`) from its description, kept in a registry by id. Before any redraw of the
  result (`renderResult`, `renderSetupResult`, `rerenderResult`, `refreshViews`) the registry
  disposes its instances, so `innerHTML` redraws never leak. The view-model stays the contract:
  the engine side and `band_plain.py` never name ECharts.
- **Lazy drawing.** A chart inside a closed fold or below the screen is drawn when it opens or
  scrolls near (`IntersectionObserver`, `toggle` events); its box keeps its height meanwhile, so
  the page does not jump.
- **Colours and themes.** Mark colours are token names (`blue`, `orange`, …); the adapter reads
  their values from the page's CSS variables (`getComputedStyle`) and builds an ECharts theme for
  light and for dark; on a change of `prefers-color-scheme` every instance gets the other theme
  (`setOption` with the new colours). Text uses the page's font, sizes 12 to 13 px as today.
- **Tooltips in the app's words.** The tooltip formatter shows the point's `tip` from the
  description (today's wording), never ECharts' default text.
- **Screen readers in the app's words.** `aria.enabled` with `aria.label.description` set to the
  chart's `description` (ECharts' default sentence, "This is a chart about…", is replaced); the
  container is `role="img"` with the same `aria-label`; the "chart as a list" fold stays under
  every chart, cards and other views alike.
- **Animation.** `animation: false` always (the app's charts do not animate today); the shortlist
  bar animation stays as it is, with reduced motion honoured.
- **Hatching, end labels, references.** Hatched passes use `decal` patterns plus the reason in the
  tooltip and in the list; line ends carry `endLabel` where today's chart labels its ends, and the
  legend lists them on a phone where they do not fit (today's rule); limit lines and bands are
  `markLine` and `markArea` with their own tips.
- **Phone.** Instances resize with their box (`resize` on the existing resize handler); at 390 px
  axis labels thin out as today (fewer ticks), legends wrap, no chart scrolls sideways.

### 10.4 The interaction layer (`06g_echarts.js`, the same file)

- **Keyboard path to every value.** ECharts points are not Tab stops. Each chart container is one
  Tab stop (`tabindex="0"`); Left and Right (and Home, End) move the pointer from point to point
  (`dispatchAction` `showTip` by data index), Up and Down move between series; a read-out panel
  beside the chart (`aria-live="polite"`) says every visible series' value at that x in the app's
  words. Escape leaves the read-out. The "chart as a list" fold stays.
- **Shared read-out.** Charts with the same `x_kind` and domain in one card are connected
  (`echarts.connect` by group): the time charts of "Along the coil"; the width charts with each
  other. The hand-drawn strip drawing joins the width group through the layer: pointing at the
  strip draws a vertical line on the width charts at the same width (`showTip` at the nearest x),
  and pointing at a width chart draws a vertical line on the strip drawing (an SVG line the layer
  adds and removes).
- **Series on and off.** The legend entries are the layer's buttons (`aria-pressed`), not
  ECharts' legend clicks; hidden series are kept in `S.ix.hidden[chartId]` and survive redraws.
- **Pinned pass.** A click or Enter on a pass in any pass chart or in table T1 sets `S.ix.pass`;
  every pass chart marks it (`markArea` on that pass), T1 marks its column, the proposed-passes
  chart marks its step; "Unpin" or Escape clears it. It survives redraws and works across every
  instance and the tables.
- **Zoom in time.** "Zoom in", "Zoom out", "Whole coil", and the presets "Start" and "End" (today's
  magnified windows) as buttons; a drag on desktop (`dataZoom` inside, `zoomOnMouseWheel: false`
  so the page scrolls); no slider anywhere, so nothing extra prints.
- **Export, in the installed app and in a browser.** PNG: the instance's SVG drawn into a canvas
  through a `data:` image (allowed by `img-src 'self' data:`) at twice the size, white or dark
  background as the theme, then saved. SVG: `renderToSVGString()` of the instance. CSV: from the
  description's points (the rules of package 9). Saving uses a `blob:` link with `download`, as
  "Download the case file" already does under the same content policy (`07_events.js`); in Edge
  app mode and in a browser the file goes to the Downloads folder.
- **Print.** The SVG renderer prints as vectors. Before printing (the existing `beforeprint`
  handler) every chart in a closed fold is drawn, read-out panels and buttons are hidden by the
  print style; there is no slider and no ECharts toolbox to hide. The print-only blocks
  (`shapemeterPrint`, `loopPrint`, `phase3aPrint`) use the same adapter.
- **Dropping a control later** (A5): the read-out, series buttons, zoom and export buttons are
  listed in `RESULT_CONTROLS` (package 9) and drawn only when listed.

### 10.5 What must not get worse than today (each an acceptance check)

| Today | Check after the move |
|---|---|
| every point's value reachable by keyboard (a Tab stop per mark) | from the chart's Tab stop the arrow keys reach every point; the read-out announces the same tip text the mark had (browser test walks every point of one chart of each family) |
| screen-reader text in the app's words | the container's label and ECharts' aria description equal the description's text; no "This is a chart about" anywhere (test) |
| tooltips with the app's wording | hover and pointer read-out text equal the description's `tip` (test, three points per family) |
| print, vector, nothing extra | print emulation: every chart is SVG, no read-out panel or button visible, no chart blank (test and screenshot) |
| phone at 390 px | no sideways overflow; axis titles readable; legends wrap (test and screenshots) |
| reduced motion | no animation in any instance (option checked in test) |
| no outside request | the browser test fails on any request not to `127.0.0.1` |
| width charts on the strip's scale | the pixel x of both strip edges is the same on the strip drawing and on every width chart, ±1 px (test) |
| drawing time | on the browser job with the CPU throttled 6 times, the along-coil and the battery-foil results are ready (first screen drawn, no script busy) within today's time plus 1 s, measured before and after (the study measured 1.0 to 1.5 s for a result; the prototype 35 to 90 ms per ECharts chart) |
| L17: chart points are the result rows | every point the adapter draws equals a point of the description (test reads the option back with `getOption()`) |
| the pinned pass and the shared read-out | across several instances and the hand-drawn strip drawing (tests) |

### 10.6 Tests that break, and what replaces them

- `tests/test_band_app_phase3a.py` cuts the built script from `function limitsGrid(` to `function
  widthBand(`: `limitsGrid` stays, `widthBand` goes. The end marker becomes the next function after
  `limitsGrid` (by name, chosen in this package).
- `tests/test_band_app_recipe.py` asserts `function recipeChart(c)` exists: replaced by a browser
  check that the proposed-passes card draws an ECharts chart with both step lines and their end
  labels.
- `tests/test_band_app_route_force.py` asserts the `route_friction` line of `chartSvg`: replaced by
  a test that the adapter maps every card type the plain layer can emit (the list of types in
  `band_plain`, against the adapter's table read from the built script).
- `tests/test_band_app_setup.py` cuts `function tempSvg(tv)` and asserts its sort, the hatch words
  and the axis wording: the sort and wording move into package 8's description (Python, tested
  there); the browser test checks the drawn order and the hatch reason in the tooltip and list.
- The Node tests of `tests/test_band_app_drawing.py` cut the strip drawing (`var W = 1000` to
  `function legend(`): unchanged, the drawing stays.
- Every L17 test of the view-model (Python) stays.
- New browser tests (`tests_browser/test_charts.py`): the checks of 10.5, per chart family, at both
  sizes; B4's "first chart mark shows its tooltip on focus" becomes "the first chart takes the
  focus and an arrow key shows the read-out".

### 10.7 Migration order (the app is never half and half for long)

The package is built in five steps on one branch and merged once; a user never sees a mix. During
the build only, a developer flag (`--charts svg`, read into `meta.chart_engine`) draws the old
charts beside the new for side-by-side screenshot review; the flag and the old drawing functions
are removed before acceptance.

1. The vendored file, the route, the adapter core, themes, keyboard, read-out, print and export,
   with "Along the coil" (the time charts, where zoom matters most) and the proposed passes.
2. The pass charts: thinner or thicker, temperature, the pass card types, with the pinned pass.
3. The width charts: zones, width lines, width band, with the strip drawing's scale and shared
   read-out.
4. The time card charts: step response and the valve map (custom series), and range charts.
5. Removal of the replaced drawing functions and the flag; the screenshot review of every result.

### 10.8 Risks, and what is given up (said plainly)

- **Size.** The wheel and the installer grow by 701 KB uncompressed (about 237 KB compressed); the
  page loads 0.7 MB more script from the local server on every start.
- **First draw.** 35 to 90 ms per chart (prototype); a card-heavy result has up to about 15
  charts. Lazy drawing keeps the first screen fast; a slow PC will feel the folds open more slowly
  than today.
- **The look changes.** Axes, fonts and line ends look like ECharts, made close to the app by the
  theme but not identical; screenshots of the guide (`docs/images/band-app/`) are retaken.
- **Given up.** A Tab stop on every point (replaced by one stop per chart and the arrow keys);
  the hand control of every label (text wrapping of row labels in range and shares charts on a
  phone is ECharts'; some long labels are shortened with the full text in the tooltip); a page
  with no third-party code; full control over a later ECharts change (a new version is a new
  exception and a new build, never automatic).
- **Special charts done less well.** The valve map and range bars need hand-written `renderItem`
  code (custom series), about as much code as today's drawing; the magnified windows become zoom
  presets (the start and end are no longer visible at the same time as the whole coil unless the
  person opens them; the timeline card shows the whole coil with "Start" and "End" buttons in
  sight).
- **Fallback.** If an ECharts form proves worse on a check of 10.5 for one family, that family
  stays hand-drawn by an amendment, and the "all plots" rule is noted as broken for it with the
  reason.

**Files.** `physicroll/_resources/vendor/*` (new), `packaging/echarts/*` (new), `06g_echarts.js`
(new), `06b_charts.js`, `06d_along.js`, `06e_recipe.js`, `06_result.js`, `04_pictos.js`
(`multiples`, `tempSvg` removed), `07_events.js`, `app.css`; `physicroll/band_app.py` (vendor
route), `physicroll/band_app_assets.py` (`PAGE_TEMPLATE` script tag), `pyproject.toml`,
`packaging/windows/band-app.spec` (nothing to add: `_resources` is already taken),
`packaging/THIRD-PARTY-NOTICES.md`, `scripts/check_installed_wheel.py`; `docs/band-app.md`
section 4 ("Reading a chart") and the guide's screenshots.

**Must not change.** The view-model (beyond package 8); every tooltip text; the drawings that stay;
the report.

**Screenshots.** Every moved family at both sizes, light and dark: untouched, with the read-out,
with a series hidden, with a pinned pass, zoomed (time charts); the print preview of one result of
each path; side by side with the old chart during step review (step 5 removes them).

**Size.** Large.

---

## Package 11 — Cancel a started run (medium, later)

Run the engine for each run in its own child process (`spawn`) so "Stop this run" on the waiting
view can end it. `run_jobs` and `run_states` skip their pool inside any child process
(`multiprocessing.parent_process() is not None`), so the run process would lose its pool: a small
engine-side change lets a process marked as a run process (a module flag set by the app's run
entry) keep its pool, while pool workers still never start one. Cancel ends the run process and its
children (the job object of 7.6 on Windows, a process group elsewhere), marks the run "cancelled"
and removes partial files. Acceptance: the result of a run in a child process is byte-identical to
today's for the bearing-order and set-up demos; a cancelled run leaves no process; the guide's
"A run that has started cannot be stopped" is replaced. Screenshots: the waiting view with "Stop
this run" and its question.

## Package 12 — An own window with pywebview (medium, later)

pywebview (BSD-3-Clause) with WebView2 on Windows, in the frozen build only (an optional import;
never a wheel dependency; the engine untouched). The first third-party Python package in the app
shell: its licence, pythonnet's (MIT) and .NET's are recorded. Fallback when WebView2 is missing:
the window of package 7. Closing the window quits the app (with the run question of 7.2). Smoke
test on the runner: the window starts and the page loads.

## Package 13 — macOS and Linux packages (medium each, later)

The same entry (`band_desktop.py`), spec and smoke test. macOS: an app bundle in a DMG built on
the macOS runner (Apple silicon; Intel a second job), data in `~/Library/Application
Support/Band Screening`; signing and notarisation need an Apple Developer membership (owner).
Linux: an AppImage or a tar file built on the oldest Ubuntu to be supported, data in
`$XDG_DATA_HOME/band-screening`; no signing. The window: the default browser.

## Package 14 — Save this result as one HTML file (medium, optional, later)

"Save this result as one HTML file" on a result: one file holding the page script, the style and
the summary, opening without the app, read-only (no runs, no inputs), with the interactive tables
and charts of packages 9 and 10. Its own content policy in a `<meta>` tag. The report stays
static (D7).

---

## Register rows (area 2.12 "The guided app")

| id | text (short) | package |
|---|---|---|
| L-APP-16 | The installed app is unsigned in the pilot: Windows may warn before installing or starting it. | 1, 7 |
| L-APP-17 | The installed app stops by itself after 15 minutes without an open page and without a run (analyst choice, O3). | 7 |
| L-APP-18 | The installed app exists for Windows 10 and 11 (64-bit) only; macOS and Linux use the Python command or the launchers. | 1, 7 |
| L-APP-19 | "Previous runs" lists the newest 100 runs; older runs stay in the runs folder (analyst choice, O10). | 4 |
| L-APP-20 | A deleted run cannot be restored by the app. | 4 |
| L-APP-21 | A stored run made by a version of the app whose summary the page cannot read opens as files and report only. | 3 |
| L-APP-22 | Read-outs, sorting and CSV show the numbers the result carries, rounded as stated; they add no precision the model does not have. | 8 to 10 |
| L-APP-23 | The plots of the result pages are drawn by a third-party library (Apache ECharts 6.1.0, vendored): a point is reached by the arrow keys from its chart, not by its own Tab stop; the look follows the library's within the app's colours. | 10 |
| L-APP-24 | The data sheet is read by id from its value and origin columns only: no handwriting or picture is read, no unit is converted (a value must be in the unit the sheet shows), and a value the review lists as needing a look is not applied. | 7b |
| L-APP-25 | "Show the set-up result" (pass by pass, the whole route, both) is a display choice only: it never changes the case, the run or the report. | 9 |

Rows of the analyst-choice table (section 4 of the register) for the idle time, the list limit,
the tap-target size, the request time limits and the data sheet's file limits.

## E. End steps (after package 10)

1. On a separate worktree: the full suite as CI runs it on Python 3.12 and 3.10,
   `scripts/smoke.py`, `scripts/check_installed_wheel.py` (with the six vendored files); record
   the ten slowest modules and split any over 50 s. The browser job (with its ECharts rebuild and
   SHA-256 check) and the Windows app job green on the same commit.
2. `verify_additive.py` against the commit before package 1: **no committed artifact changed**
   (this phase adds no engine output); the summaries of the ten demos differ from those at
   `c20a3df` by added keys only (a small script in the hand back compares them).
3. `python -m physicroll.limitations --check docs/limitations.md` exits 0 with rows L-APP-16 to
   L-APP-25.
4. The causes path's pins (31 / 44 / 223, 29, 14, 139) unchanged; the front screen has two cards;
   `meta.questions` has the same length (the display and recipe questions in their own tables).
5. `docs/band-app.md`: section 1 (install), 2 (the data sheet), 4 and 11 (interaction, reading a
   chart, the set-up view choice), 7 (runs, delete), 8 (new routes and the file rules under the
   same safeguards), 10 (troubleshooting); the guide's screenshots in `docs/images/band-app/`
   retaken (the charts look different); `README.md` (the installer in one paragraph);
   `docs/dev/gap-implementation/README.md` (a row for SPEC28, the prototype folder, and
   `packaging/echarts/`; status line); the study moved beside this brief (O19).
6. `verify_tests.sh` names every new `tests/` module (R7); `tests_browser/` is described in a
   docstring of its `__init__.py`.
7. The app consolidation pass (SPEC24 E.7) over every screen changed by packages 4, 5, 7, 7b, 9,
   10, with screenshots at both sizes and the owner's notes, including the controls the owner
   wants dropped (A5).
8. The pull request description: one line per package; that no engine result changed; the
   window chosen and why (package 1's trial); the owner's choices A1 to A5 with the ECharts
   exception (version, build, size, licences); what the ECharts move gave up (10.8); the
   installer's size and start time on the runner; that the installer is unsigned and what users
   see; the data sheet's rules; the open points with the defaults taken; that nothing was tried on
   a plant PC except where the hand back says so.

## O. Open points (each with the default this brief implements)

O15 (libraries in the prototype) is closed: the prototype was built and the owner chose (A1 to
A4). O23 onward are new with the amendments.

| # | Point | Default implemented | Alternative |
|---|---|---|---|
| O1 | The program's name and folders | "Band Screening" (the page's own title); program in `%LOCALAPPDATA%\Programs\Band Screening`; data in `%LOCALAPPDATA%\Band Screening` (`runs`, `logs`, `settings.json`) | another name; a publisher name in the installer |
| O2 | The window if the Edge trial is inconclusive | the default browser | Edge app mode anyway, with the browser as fallback |
| O3 | Idle stop time | 15 minutes without a page and without a run | 5 or 60 minutes; never (Quit only) |
| O4 | Port of the installed app | the last port used, else a free one | always a free one (a tab left open then dies on restart) |
| O5 | Quit in developer mode | not shown (Ctrl-C as today) | shown in both modes |
| O6 | Worked examples in a wheel | not offered (bundled by the spec only) | move the ten files into package resources so a wheel offers them (changes what `python -m physicroll.band_app` shows from a wheel) |
| O7 | The engine's silent pool fallback | a `RuntimeWarning` in `run_jobs` and `run_states` when the pool fails, as `band_survey._parallel_rows` does; the desktop app writes warnings to its log; no result changes | leave the engine untouched and rely on the smoke test |
| O8 | Browser test tool | Playwright for Python, pinned, Chromium only (Edge's engine) | also Firefox and WebKit; the Node version of Playwright |
| O9 | Smallest tap target on a phone | 32 × 32 px, primary buttons 44 px high | 44 px for every target (longer pages); 24 px (WCAG 2.5.8 minimum) |
| O10 | Runs listed in the drawer | the newest 100, with the total | all; 50 |
| O11 | Delete | one run at a time, after a question, no undo, not while it waits or runs | a "recycle" folder emptied after 30 days |
| O12 | Version rule of the view-model | name unchanged for added keys, `schema_revision` +1 | a new name per change |
| O13 | What a tag build produces | the installer as a workflow artifact kept 90 days | also a draft GitHub release with the installer attached (needs `contents: write`) |
| O14 | Uninstall and the user's runs | kept, with logs and settings; the guide says where | a checkbox "also delete my runs" in the uninstaller |
| O16 | Compare two set-up runs | not in this phase (cause-path comparison only) | its own design after package 9 |
| O17 | Inno Setup's commercial licence | the owner buys one before the first release outside the pilot (the project asks commercial users to; FS §6.2) | not bought for the pilot only |
| O18 | Signing | off; switch `vars.SIGN_WINDOWS`; Azure Artifact Signing if the owner's organisation is in a listed country (FS §6.5) | a certificate bought from a certificate authority |
| O19 | Where the study goes | its text beside this brief as `docs/dev/gap-implementation/frontend-and-installer-options.md`; screenshots not committed | under `docs/research/`; screenshots committed |
| O20 | Request time limits | 20 s checks and starts, 15 s polls, 60 s meta | one limit for all |
| O21 | CSV form | UTF-8 with a byte-order mark, comma, dot decimal; SI value and unit columns beside the text | semicolon and comma decimal for some European Excel settings |
| O22 | Windows versions | Windows 10 and 11, 64-bit | also 32-bit or ARM builds |
| O23 | Controls the owner finds noise (P5, A5) | none dropped; every control listed in `RESULT_CONTROLS`, so one is dropped by deleting its row | the owner names them at the consolidation pass (E.7) |
| O24 | The shortlist bars | stay the app's own list of buttons with score bars (not a plot with axes; each bar opens its cause) | drawn by ECharts as a bar chart with the detail opened by a click on a bar (loses one button per cause and the pictograms) |
| O25 | The limits grid ("Can the mill do these passes?") | stays hand-drawn: a table of margin marks, with the table interactions of T2 | an ECharts custom series of the same marks (about as much code as today; no gain in interaction) |
| O26 | Default of "Show the set-up result" | both (the route first) | pass by pass (today's page) |
| O27 | Excel features of the data sheet | frozen header, column widths, shaded and locked columns, protection without a password, drop-downs for choices; no formulas, no conditional formatting, no macros | no protection (people who must edit the shaded columns); no drop-downs (smaller writer) |
| O28 | Which add-on groups a data sheet holds | the step questions plus the groups already filled in; the download dialog adds others or "all" | always all groups (a long sheet: 223 mill questions on the cause path) |
| O29 | CSV form of the data sheet | not offered | a CSV with the rows only (no lists, no head) |
| O30 | Workbooks from real spreadsheet programs in the tests | committed fixtures saved once by Excel and by LibreOffice; LibreOffice in the browser job only if it installs in a few minutes | fixtures only |
| O31 | The recipe in the data sheet | on the set-up path the "Propose passes for me" questions when that choice is made; "Your recipe values" (the plant's own recipe, 14 questions) as a group to tick, off unless already filled | always included on the set-up path |
| O32 | Units on upload | no conversion: a value must be in the row's unit, another unit needs a look | convert between units of the same quantity with the app's unit table (`band_plain.UNITS`) |
| O33 | The printable sheet | one standalone HTML page (no script), printed from the browser; not read back | a PDF made by the app (needs a PDF writer) |
| O34 | The ECharts build | a custom build (line, bar, scatter, heatmap, custom; SVG only): 701,191 bytes | the published common build (715,020 bytes) with the valve map and range charts left hand-drawn |
| O35 | ECharts updates | pinned at 6.1.0; a new version only by a new amendment, a rebuild and the checks of 10.5 | follow minor releases each quarter |

## Proposed tracking issues (milestone "SPEC28: stable, interactive app and Windows installer")

1. **SPEC28-1 Frozen prototype on the Windows runner.** The app frozen with PyInstaller (folder
   build) inside an Inno Setup per-user installer, built and smoke-tested in a new Windows workflow.
   Checks: first page, ten worked examples, one set-up run with real pool children, clean quit, no
   console, uninstall keeps runs. Records size, start time and the Edge app-window trial. No page change.
2. **SPEC28-2 Browser tests in CI.** A separate job drives the page with Playwright at 1366×900 and
   390×844 on runs built from committed results; no script error or refused request allowed.
   Known defects pinned as expected failures; screenshots as artifact; a test that the built page equals its sources.
3. **SPEC28-3 The contract.** JSON Schemas for the summary, meta, check and run calls, checked on
   all ten demos. Version rule: added keys raise `schema_revision`, other changes a new name.
   The page refuses a summary it cannot read and offers the report and files.
4. **SPEC28-4 Connection and runs.** The page survives a stopped or restarted app (retry, token
   reload), starts one run per click, shows a correct running mark, sends no refused check on the set-up path.
   Request time limits; delete a run; the run list capped at 100 with the total.
5. **SPEC28-5 Page robustness and access.** Error handler and card-by-card drawing, so one bad
   card costs one card. "Previous runs" as a modal dialog, a skip link, tap targets of at least 32 px on a phone.
   Screenshots at both sizes reviewed before acceptance.
6. **SPEC28-6 Design step: clickable prototype (done).** Three results screens with the proposed
   interactions; one chart drawn by hand, with uPlot and with ECharts.
   The owner chose on 2026-12-06: ECharts for every plot, the table helper, both set-up views (amendments A1 to A5).
7. **SPEC28-7 Installer, first release.** Start menu entry, the window chosen from the trial, Quit
   and idle stop, one instance, version in the page, log and runs folders, desktop error texts.
   Release build on a version tag; signing step written but off; install and remove text in the guide.
8. **SPEC28-7b A data sheet to take to the shopfloor.** Download the data points for the chosen way
   in, starting point and product, with meaning, unit, allowed values and default, as Excel, JSON or a printable page.
   Upload the filled workbook or JSON; a review lists what was read and what needs a look before anything is applied. No OCR.
9. **SPEC28-8 View-model with typed values, ids and complete chart descriptions.** Every
   interactive table cell and chart point gets its number, unit and a stable id; every chart a description the ECharts adapter can draw alone.
   Added keys only; `schema_revision` 2; typed values checked against their text on all demos.
10. **SPEC28-9 Interactive tables.** The hand-written table helper on eleven tables: sort, status
    filters, search, columns, pinned pass, copy and CSV; controls listed as data so any can be dropped.
    The set-up result pass by pass, as the whole route, or both, chosen in the run bar and changeable on the result.
11. **SPEC28-10 Charts on ECharts, with one interaction layer.** Every trend and plot of the
    results drawn by a vendored custom ECharts 6.1.0 build through one adapter of the app's chart descriptions.
    Read-out by keyboard, series on and off, pinned pass, zoom, export; nothing worse than today on keyboard, print, phone or speed.
12. **SPEC28-11 Cancel a started run.** Each run in its own process so it can be stopped from the
    waiting view; a small engine-side change keeps the pool inside the run process.
    Results byte-identical to today's; no process left after a cancel.
13. **SPEC28-12 An own window with pywebview.** WebView2 window in the frozen build only, closing
    it quits the app; fallback to the window of SPEC28-7.
    Licences of pywebview, pythonnet and .NET recorded.
14. **SPEC28-13 macOS and Linux packages.** The same entry, spec and smoke test on the macOS and
    Linux runners: an app bundle in a DMG (signing and notarisation need an Apple membership),
    an AppImage or tar for Linux.
15. **SPEC28-14 Save a result as one HTML file.** An optional read-only page holding the result's
    data with its interactive tables and charts, opening without the app.
    The engineering report stays static.

## Amendments (as built)

Owner's choices after using the prototype, 2026-12-06. Each names the packages rewritten for it;
the package texts hold.

**A1 (P1, time charts), 2026-12-06.** Owner: "1/2. Echarts. Move all trends, plot to this."
ECharts, not hand-written and not uPlot, for the time charts. Package 10 rewritten (10.1 to 10.8);
package 8 completes the chart descriptions; decision D3's "hand-written first" no longer holds for
plots; the written exception is in 10.2 (ECharts 6.1.0, custom build, 701,191 bytes, Apache-2.0).

**A2 (P2, which other charts), 2026-12-06.** Same words. Every trend and plot of the result pages
moves, not only the time charts: the list is package 10.1 (nineteen chart families move; the limits
grid, the shortlist bars, the in-cell marks and the drawings stay, with O24 and O25 for the two
the owner might call plots). Packages 2 (B4), 5 (a chart that fails to mount shows its list) and 8
are touched as 10.6 and package 8 say.

**A3 (P3, tables), 2026-12-06.** Owner: "3. Helper is fine." The hand-written table helper
everywhere; no table library. Package 9 records it; nothing else changes.

**A4 (P4, the set-up view), 2026-12-06.** Owner: "4. Can we not do the single pass as well as all
pass? For an engineer or a manager both views are needed. We can give an option when they are
filling in the data, that if they want to view only single pass view, only route pass or both."
The set-up result offers pass by pass, the whole route, or both (default), chosen in the run bar
while filling in and changeable on the result, remembered per run, a display choice only. Packages
8 (`route_matrix` always present) and 9 ("The set-up result: pass by pass, the whole route, or
both") rewritten; O26; L-APP-25.

**A5 (P5, noise), 2026-12-06.** Owner: "I can't look for any noise since I am boarding a flight.
Will do this later." Open with the default "none dropped" (O23). Packages 9 and 10 list every
control in `band_plain.RESULT_CONTROLS`, so a control is dropped later by deleting its row.

**A6 (new request: a data sheet), 2026-12-06.** Owner: "It would be helpful if there is an option
which allows any engineer to download the data points which they need to fill in or specify for
the simulation. An engineer may not carry a laptop when they have to go to the shopfloor to get
the data you are asking from a process manual or the SCADA. Consequently since they are
downloading the format, it would also help that if this format then can be uploaded to the app to
fetch the data. As of now we are not looking at OCR capabilities. It can be a simple Excel or
JSON. In the format, you can also add a description/tooltip as well as the default value the data
point would take if they don't enter or if they don't know the value." New package 7b, built after
package 7 and before 8; O27 to O33; L-APP-24.

**A7 (package 1 as built; the window), 2026-12-06.** Package 1 was accepted on its second run on
the Windows runner (commit `f928380`, Windows Server 2025, Python 3.12.10, PyInstaller 6.22.3,
Inno Setup 6.7.1). Measured there: installer 12.6 MB; installed folder 29.9 MB in 109 files;
silent per-user install in 2.9 s; no console window; front page 0.52 s after start; ten of ten
worked examples offered; a set-up check done in 24.7 s with four pool child processes, all four
doing work; a clean quit with no process left; a quit during a run with no process left and the
run listed as interrupted at the next start; a re-install and an uninstall while the program
runs both refused with the program untouched; uninstall removes the program and keeps the runs.
As built beyond the package text: the program holds a named mutex while it runs and the installer
script names it (`AppMutex`); the program ends its pool workers when it stops with a run
unfinished; `setup_check.run_jobs` and `setup_sensitivity.run_states` warn when the pool fails.
**The window (D on the window, O2):** the trial was conclusive. Edge in app mode was found,
opened the app in its own window, loaded the page, and the app stopped by itself after the window
was closed. So the first release (package 7) opens the Edge app window when Edge is present and
falls back to the default browser otherwise. One limit of the trial: it ran on a build machine
with no person at the screen; a first run on a real desktop is part of package 7's acceptance.
Left for package 7: quitting during a run takes about 5.5 s (the run store waits for the engine
thread); the browser asks for `/favicon.ico` and gets a 404 (found by package 2: add a small icon
route with package 4 or 5).

**A8 (packages 2 to 5 and 7 as built), 2026-12-06.** Packages 2 to 5 were accepted on their branch
workflows (commits `f153b6c`, `66367ec`, `507d333`, `0043329`); all ten pinned defects K1 to K10
are now passing tests and the browser suite has no expected failure. Package 7 (commit `cc52602`,
fix `b3df304`) was accepted on its second run on the Windows runner. Measured there on `b3df304`:
installer 12.7 MB; installed folder 30.0 MB in 120 files; front page 0.53 s after start; a set-up
check done in 17.4 s with four pool child processes; a quit during a run exits in 1.5 s (5.5 s in
A7) with no process left; the program killed during a run leaves no process (the job object); a
second start exits in 0.1 s, opens the first and leaves one process; two starts in a row use the
same port; installing a higher version over the old keeps the folder, the settings and the run;
uninstall keeps the runs. **The defect the first run found:** the second start could not read the
first's lock line. The operating-system lock sat on byte 4096 of `app.lock` and the line was read
through a buffered file; on Windows a read whose range touches a byte locked by another process is
refused whole. The locked byte now lies at 1 GiB and the line is read unbuffered. **As built
differently from the package text:** the mutex keeps package 1's name (7.4's `Local\BandScreeningApp`
is not used, and no second mutex is added); the lock is `msvcrt.locking` on Windows and
`fcntl.flock` elsewhere, and a lock whose operating-system lock is free is stale (the owner is
recognised by `GET /` with the `band-app` server name only when the lock is held); the tag trigger
is `v[0-9]*`, narrower than `v*`; a new schema for the quit reply, because the page now reads it;
smoke S9b (the program killed during a run) and S10b (the last port, recorded only) are added;
register row L-APP-27 (one instance per data folder). **Not built:** signing in the workflow
(7.11): the exact published action could not be verified, so `packaging/README.md` lists the steps
and the workflow uses only the actions it already used; the second Start menu entry "Band
Screening (in my browser)" from the risks (the switch is `"window": "browser"` in
`settings.json`). **Still owed for package 7's acceptance:** a first run on a real desktop with a
person at the screen, and the installer refusing to proceed while the app runs seen by hand on a
plant PC (the runner covers the silent case).

**A9 (package 10, steps 1 and 2 as built; packages 8 and 9 touched), 2026-12-06.** Built: the
vendored library and its recipe, the route, the adapter and the interaction layer
(`06g_echarts.js`), and the first families: "Along the coil" (speed timeline, crown and bending,
tail), the proposed passes, thinner or thicker, temperature, and the card types `bars`,
`pass_levels`, `records`, `route_friction`, `cycle`, `shares`, `loads`. The width charts, the step
response, the valve map, the range charts and the removal of the replaced drawing functions are
steps 3 to 5. During the build the developer flag `--charts svg` still draws the old chart beside
the new one; the old functions and the three unit tests that cut on them stay until step 5.

- **The library as built:** 701,191 bytes (237,351 gzip), SHA-256
  `dc812ff3beaa33219f699ae4dcfaa9459d208e4d2104516fa93b0afdbcc15766`, the same from two builds;
  no `eval(` and no `new Function`. The browser workflow rebuilds it and compares the hash.
- **Departures from 10.1 to 10.4, decided in review for clarity:**
  - *Crown and bending is two stacked panels, not two y axes.* With the roll crown on a second
    axis its curve crossed the bending lines and read as a bending value. As in the hand-drawn
    chart, bending is the upper panel and the roll crown a small panel below, with one time axis,
    one pointer line and one zoom window.
  - *The shared read-out does not use `echarts.connect`.* That links charts by data index, so
    point 3 of one chart showed point 3 of another at a different time. The layer links time
    charts by time value.
  - *Drag in time is the layer's own pan.* An enabled inside `dataZoom` takes the mouse wheel from
    the page even with wheel zoom off; it stays in the option, disabled, to hold the window. No
    pan on touch screens; the buttons do it.
  - *Print shows three charts for a time chart with presets* (the whole coil, the start window,
    the end window, each with its heading), because paper cannot zoom. The screen shows one chart
    with the buttons and a one-line hint saying what "Start" and "End" show.
  - *The tail chart has two series buttons, not four:* a response's re-solved line and its dotted
    linear estimate go on and off together; the two key lines in words stay under the chart.
  - Temperature values near the limit are written above the bar; log-axis ticks at 1, 2 and 5 are
    faint reference lines; end labels are pushed apart by the layer's own code; a phase name is
    dropped where it does not fit and is in the read-out and the list.
- **The view-model, beyond package 8 (schema revision 4, summary and meta; the page reads 1 to
  4):** the tail tables carry `chart_points` (the chart point of each row, needed where a cell
  holds words instead of a number); chart descriptions carry `zoom_hint`, `zoom_presets` (the
  same window at every screen size, made in Python), a phase `tip`, `toggle_with` and
  `key_notes`. `RESULT_CONTROLS` gains `readout`, `series_toggle`, `zoom`, `export_png`,
  `export_svg`, `export_csv`, each naming chart families from the new `RESULT_CHARTS`.
- **A package 8 defect fixed:** in the two held-screw tables of "Along the coil" the gauge
  columns (unit fraction) carried the roll force in N as their typed value wherever the words
  said "the same as in the run"; they now carry the engine's change fraction.
- **Drawing time** (CPU throttled 6 times, median of 5): along-coil 1578 → 1789 ms, battery foil
  2041 → 2484 ms; inside the limit of 10.5.
- **Register:** L-APP-28 (one Tab stop per chart with the arrow keys, the look, zoom presets in
  place of magnified panels on screen, the missing-library line).
- **Known, to fix in step 3:** on the card types `bars` and `records` the name of the reference
  line sits on the axis numbers (clearly so at 390 px); in the proposed-passes chart a two-line
  step label can straddle a step line.

**A10 (package 10, steps 3 to 5 as built; the package is complete), 2026-12-06.** Every trend
and plot of the result pages is drawn by ECharts through the one adapter; the developer flag and
the replaced drawing functions are gone, and a unit test greps the built script for every
removed name. The page script went from 589,048 to about 544,000 bytes. Hand-drawn for good: the
limits grid, the shortlist bars, the marks inside table cells, the strip and mill drawings, the
"along the strip" picture and the pictograms (O24 and O25 stay open for the owner).

- **Width charts** (`zones`, `width_lines`, `width_band`, the flatness-roll print block) take
  their x scale from the strip drawing's own millimetre-to-pixel map, so both strip edges sit at
  the same pixel on the drawing and on every chart (browser test, within 1 px, three worked
  examples, both sizes), and they carry the drawing's ruler numbers. One pointer line is shared
  by the charts and the drawing in both directions.
- **Time and range charts.** `step_response`; `valve_map` as a custom series (one rectangle per
  valve and constant-level span) over a second grid with the largest zone error on the same time
  axis; `range` as a custom low-to-high bar per row with its points. The print-only blocks draw
  through the adapter.
- **Fixes after review:** the two collisions of A9; a `width_band` no longer shades the strip
  (the band vanished into it); print-only charts do not use the strip geometry and carry a plain
  key; width-chart labels are placed by the layer's own routine clear of every line; axis numbers
  of the width charts are drawn above the marks on the card's colour; the valve map's key reads
  "the fuller the colour, the more open", true in both themes.
- **View-model changes beyond A9** (no new schema revision; texts and one control row): the text
  under the speed timeline now says that Start and End show the start and the end magnified and
  that paper prints them under the whole coil; the `zoom` control row names the card charts and
  "Whole time"; the valve map's key sentence as above. `meta.chart_engine` is no longer sent;
  the schema keeps the key so that stored runs stay valid.
- **A result stored before chart descriptions existed** shows "This chart is not drawn for a
  result stored by an earlier version of the app; the full report has it."
- **Tests.** 73 browser tests (58 before the package); the unit tests of 10.6 replaced as named
  there; `OldDrawingsRemovedTest` and `AdapterCoversCardTypesTest` added. Four card types have no
  worked example (`bars`, `records`, `route_friction`, `cycle`); a fixture builds them with the
  view-model's own card builder.
- **The guide:** section 4.2 "Reading a chart"; the picture of the along-coil result retaken.
- **Not done here, left to the end steps:** the other guide pictures were checked and show no
  chart that changed.

### A11 — End steps E.1 to E.6 and E.8 (2026-12-07)

Done together with the end steps of SPEC29.

- **Full suite as CI runs it** (`python -m unittest discover -s tests -q`, run in nine parts that
  cover every module once) on Python 3.12 and 3.10: 207 modules, 2808 tests, 1 skip (the opt-in
  slow benchmark test). Browser suite: 76 tests.
- **Slow modules.** `test_thin_roll_gap` ran 59 s alone; its class `NotCredibleFallbackNotUsed`
  moved unchanged to `tests/test_thin_roll_gap_not_used.py` (21 s and 35 s on 3.12; 31 s and 56 s
  on 3.10). Left as they are, each one class around one long run and older than this brief:
  `test_transient_t2` (172 s), `test_transient_t2_two_reel` (153 s),
  `test_route_friction_closure` (71 s).
- **Stored results.** No SPEC28 commit touches `artifacts/`; all eleven pairs regenerate byte for
  byte.
- **`verify_tests.sh`** has seven groups; the helper test now also requires every `test_thin_*`,
  `test_spray_layout*` and `test_literature_*` module in it.
- **Register.** Rows L-APP-16 to L-APP-30 were read against the code; none was stale. There is no
  row L-APP-23: the chart row planned under that number was built as L-APP-28 (A9).
- **Guide and README.** Where to get the installer during the pilot (the workflow artifact, kept
  90 days; no release yet); three sentences that promised a later version removed; two
  troubleshooting entries (missing chart library; a result another version stored); four pictures
  retaken (`card-mill-limits.png` is 68 px taller, the card grew) and two added
  (`data-sheet-review.png`, `doubled-pass.png`, the second from a test fixture and said so).
- **E.7** (the consolidation pass with the owner's notes on controls to drop) is open.
- **E.8.** The description of a pull request is drafted and kept outside the repository; no pull
  request is opened without the owner's word.

### A12 — End step E.7 closed: no control dropped (2026-12-07)

The owner's choice 5 of package 6 (controls that are noise): keep all. The 17 rows of
`band_plain.RESULT_CONTROLS` stay as built (11 table controls; `readout`, `series_toggle`, `zoom`,
`export_png`, `export_svg`, `export_csv` for charts). No code changes. Open point O23 is closed
with its default. A control can still be dropped later by deleting its row and the code behind it.

### A13 — A second vendored library: three.js, for the 3D view (issue 97, 2026-12-22)

- **The written exception** (R8, decision D3): *three.js 0.183.2 is vendored as one file for the 3D
  view of the mill and for nothing else. Licence MIT; its licence file ships beside it. Size 519,569
  bytes. No other 3D library is allowed while this exception holds, and no chart is drawn with it.*
- **The file.** `physicroll/_resources/vendor/three.min.js`, SHA-256
  `3a7ba10cbc3f4eccc4db8004e4bc9ef18b7efdbbb753e4c4db7bf56d04eca107` (pinned in
  `tests/test_band_app_3d.py`), with `three.LICENSE`.
- **The recipe to remake it** (committed): `packaging/three/` (three 0.183.2 and esbuild 0.25.0 pinned
  in `package-lock.json`; `entry.js` lists the parts the view uses). `packaging/three/build.py --check`
  rebuilds it and compares. Node is needed only for this.
- **Licence files.** The wheel and the installer carry both files as they carry the chart library's
  (`pyproject.toml` package data, the PyInstaller spec takes `_resources`);
  `packaging/THIRD-PARTY-NOTICES.md` names the library; `scripts/check_installed_wheel.py` checks both
  files and the checksum in the installed wheel.
- **Content policy.** No `eval(` and no `new Function` in the file; the policy stays as it is.
- **Serving.** `/vendor/three.min.js`, from the same fixed list of names. The page asks for it only when
  the switch "3D view" is turned on; with the switch off, or without WebGL, it is never loaded.
