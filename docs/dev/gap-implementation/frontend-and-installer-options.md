# Frontend and installer options for the band app

Study of 2026-12-06. Nothing in the repository was changed. Evidence comes from three places:
reading the code, running the app in headless Chromium (Playwright 1.63, 1366×900 and 390×844),
and three small trials in a scratch folder (a frozen build with PyInstaller on Linux, the engine
in Pyodide under Node, a stop test of the server). Web facts were checked on the projects' own
pages or package registries; section 9 says how each was read and what could not be verified.

Words used: **observed** = seen in the browser or in a trial run here. **Inferred** = read from
the code, not triggered. **Not verified** = from general knowledge, no primary page read.

## 1. Recommendations and the findings that carry them

**Frontend path: stay without a build chain; fix stability first; add interaction by hand on the
charts and tables that exist; allow vendored single-file libraries by rule, one at a time, only
where a measured need appears.** Do not move to a component framework now.

**Charts: keep the app's own SVG charts and add one shared interaction layer** (read-out line,
series on/off, pinned pass, time zoom, export). Named library if the hand-written zoom proves
costly: uPlot 1.6.32 (MIT) for the time charts only. Named library if the owner wants
library-standard interaction on most charts: Apache ECharts 6.1.0 (Apache-2.0).
**Tables: one small hand-written table helper** (sort, status filter, search, expand, show or hide
columns, copy and CSV). Named library if a list grows large or a grid must be edited:
Tabulator 6.7.1 (MIT).

**Installer path (Windows first): PyInstaller folder build (not one-file) + Inno Setup per-user
installer, built in GitHub Actions on the Windows runner; the user's default browser as the
window in the first release**, with a Quit button and an idle stop. An own window comes second
(Edge in app mode, or pywebview with WebView2), after a prototype.

The findings behind this:

1. **The tables are small and made of sentences.** The largest is 14 rows by 11 columns (the
   recipe, state by state). The margin table has 10 to 12 rows per pass. No table needs paging or
   virtual scrolling. Grid libraries (455 KB to 1.9 MB) solve a problem this app does not have.
2. **The charts are already good and already carry tooltips, keyboard, a text list, print, dark
   theme and a phone layout.** There are 16 chart types in the card pattern plus the strip drawing,
   the margin bars, three "Along the coil" charts and the pass chart. Half are specific to this
   tool (limits grid, valve map, range bars with two estimates, magnified time windows). A library
   draws the plain ones and none of the specific ones.
3. **What is missing is interaction, not drawing**: sort and filter, a read-out across series,
   series on/off, a pinned pass across cards, zoom in time, compare two runs, export. All of it
   works on data the page already holds.
4. **The page's weak points are structural, and no library fixes them**: one state object with 86
   fields, whole-view redraw through `innerHTML`, no error handler, no retry, no test in a
   browser. A framework would fix state and redraw, at the price of rewriting 5 800 lines whose
   behaviour is specified in a 1 266-line guide and pinned by about 120 text checks in the tests.
5. **Nothing in the app broke with a script error** in 11 results at both sizes. What confuses is
   the behaviour when the server goes away (section 3.1).
6. **A frozen build works today with one new entry file.** Observed on Linux: 18 s to build, a
   38 MB folder (16.5 MB compressed), first page 0.4 s after start, worked examples offered, the
   process pool running as 4 child processes. Without `multiprocessing.freeze_support()` the pool
   failed and the engine fell back to one process without saying so (33.6 s against 19.8 s).
7. **The engine runs unchanged in Pyodide, 2.5 to 4 times slower** (38.8 s against 15.8 s for the
   battery-foil run; 64.4 s against 15.5 s for the set-up table). No threads, no process pool.
   Possible later as a no-install variant; not a replacement for the installer.
8. **There is one view-model per result** (`summary.json`, schema name
   `physicroll.band_plain.v1`). It has no schema file, the page never reads the schema name, and
   table cells are text only. It can be given a schema and typed cells without touching the engine.

## 2. Part A1: every table and chart the app shows

Sizes are from the worked examples run here (quick profile). "Tips" = marks with a hover, tap and
focus tooltip. All view functions are in `physicroll/band_plain.py`; all drawing code is in
`docs/dev/gap-implementation/app-page-sources/`.

### 2.1 Cause-finding path

| # | What | View function (data) | Typical size | Today | Interaction that would help |
|---|---|---|---|---|---|
| 1 | Shortlist bars | `_cause`, `plain_summary` (`causes`, `shortlist_ids`) | 10 bars + 10 folded | select a bar for its detail; bars animate after an update | sort (score, standing, open questions); filter by standing; copy as text |
| 2 | Cause detail: fits, against, not looked at | `evidence_sentences`, `_evidence_item` | up to about 10 lines per list | first 3 open, rest folded | filter by source (you saw, model, mill value) |
| 3 | Where across the width (strip drawing) | `_strip_view` | 1 drawing, 38 tips (bands, candidates, 28 nozzles) | tooltip, keyboard, list | layers on/off (nozzles, candidates by letter, roll growth); select a band to highlight its cause; zoom across the width on a phone; image export |
| 4 | Along the strip (marks across) | `_along_view` | 1 small drawing, no tips | nothing | read-out of the two spacings |
| 5 | What to check next | `next_checks` | 3 to 13 items | answer in place, update | filter answered or open |
| 6 | What-if, side by side | `compare_summaries`, `_gauge_view` | 2 shortlists, 2 drawings, a 6-row table | static | make it "compare any two runs", with differences marked |
| 7 | Thinner or thicker | `_gauge_view` | 4 small charts × 6 passes | tooltip per point | one hover highlights the same pass in all four; pin "this pass"; the same as a table with CSV |
| 8 | Temperature | `_temperature_view` | 5 to 7 bars and a limit | tooltip | shared pass highlight |
| 9 | Add-on cards | `_cards_from_views`, `_phase2_cards`, `_phase3a_cards` | 0 to 9 cards per result | tooltip, keyboard, "chart as a list" fold | see 2.3 |
| 10 | How far to trust this (notes) | `trust_notes`, `_flags_plain` | 5 shown, 29 to 43 folded | fold in two groups | search; filter "asks for something" |
| 11 | Previous runs | `RunStore.list` in `band_app.py` (the `meta.json` files) | grows without limit; 14 runs = 24 MB here | open a run | search; filter by way in and status; delete; select two and compare |

### 2.2 Set-up path

| # | What | View function | Typical size | Today | Interaction that would help |
|---|---|---|---|---|---|
| 12 | Closest margin per pass (top) | `setup_view` (`passes[].closest`) | 5 lines | link to the pass | none needed |
| 13 | How close each limit is, pass by pass | `setup_view`, `_row_view`, `_bar` | 5 passes × 10 to 12 rows in 2 or 3 groups | one pass per tab; bar tooltip; "details" per row | **a route view: checks as rows, passes as columns**; sort by margin share; filter by status; CSV; pinned pass |
| 14 | What moves the closest limits | `_moves_view` | 4 margins × 3 settings | arrow and bar, fold | sort by effect; filter by setting |
| 15 | How far each setting can go | `_windows_view` | 12 settings × 1 or 2 rows | range bars, words | filter "ends inside the range"; sort by room; friction end on/off |
| 16 | Along the coil: six rows and their tables | `along_coil_view`, `_ac_*_details`, `ac_fact` | 6 rows; 9 tables of 7 to 14 rows × 4 to 7 columns | fold; tables static | filter by friction end; fixed header; a table row highlights its chart point; CSV |
| 17 | Along the coil: three charts | `ac_timeline_chart`, `ac_crown_charts`, `ac_tail_charts` | speed (7 points), bending (2 lines × 14 points) with roll crown (163 points), tail (2 or 3 lines × 6 points); one set per friction end | tooltip per point; magnified start and end drawn as extra charts | one read-out line across the time charts; real zoom in time; estimate and friction end on/off; export |
| 18 | The proposed passes (step chart) | `recipe_chart` | 4 + 5 steps with labels | tooltip per point | a step highlights its pass in the tables; "your passes" on/off; export |
| 19 | Proposed passes: folds | `recipe_view`, `_rc_tiers_rows`, `_rc_binds_rows`, `_rc_windows` | 6 folds; tables 2×4, 4×7, 8×3 | fold | sort; CSV |
| 20 | The recipe, state by state | `recipe_states_view`, `_rc_cell` | 14 rows × 10 states; "+1" hides the second friction end in a tooltip | cell tooltip; blocks on a phone | fixed first column and header; pin a state; filter rows (mine differs, outside the window, no model); friction end switch; copy for the recipe sheet |

### 2.3 The chart types of the add-on cards

Sixteen types go through `chartSvg` in `06b_charts.js`, each drawn from one description built by
`_spec`, `_mk`, `_ref` in the plain layer.

| Chart type | Card (view) | Size seen | Would help |
|---|---|---|---|
| `zones` | flatness roll (`_shapemeter_view`) | 24 zone bars + a line | read-out line shared with the strip drawing |
| `width_lines`, `width_band` | hot and cold flatness; roll model (`_roll_stack_view`) | 2 lines, a band between | read-out line; line on/off |
| `range` | hot stripe, response time, band size, pinholes | 3 to 12 low-to-high bars | sort rows |
| `shares`, `pass_levels`, `bars`, `loads`, `records`, `route_friction`, `cycle` | heat share, friction, strength, roll surface | up to 8 points per series | series on/off; pinned pass |
| `valve_map`, `step_response` | flatness control, zone step test | valves × time (107 tips); 1 to 3 curves | time read-out; zoom in time |
| `limits_grid` | Can the mill do these passes? (`_mill_limits_view`) | 7 passes × 6 to 9 limits, 41 values | sort passes by worst margin; "outside only"; columns on/off; CSV |

### 2.4 The interactions that matter, by kind

- **Status tables** (13, 15, 16, 20, limits grid): sort by margin; filter by status; expand a row
  for the reason (exists); show or hide columns; copy and CSV.
- **Pass charts** (7, 8, 18, shares, friction): one pinned pass across all cards; series on/off;
  read-out on hover (exists per point).
- **Time charts** (17, valve map, step response): one read-out line with every series' value;
  zoom in time; series on/off.
- **Width charts** (3, zones, width lines): a read-out line shared with the strip drawing; layers
  on/off.
- **Lists of runs and notes** (10, 11): search, filter, delete, compare two.

## 3. Part A2: stability

### 3.1 Observed in the browser

| # | What happened | Where in the code |
|---|---|---|
| O1 | Server stopped during a run: the view is replaced by "The app does not answer... reload this page". The mark on "Previous runs" keeps counting "running, 15 s" for ever. The page never reconnects by itself. | `poll` (`07_events.js`) treats any reply but 200 as final; `watchTick` neither clears nor flags a run when the request fails |
| O2 | Server started again on the same port, page not reloaded: every call is refused (the page holds the old token). "Previous runs" then says "No runs yet. Answer the three steps..." | `refreshRuns` ignores a refused reply; `renderDrawer` shows the empty text |
| O3 | After a reload the run is "interrupted" with "Run the same inputs again". Works. | `RunStore._load` |
| O4 | Two click events in one instant on Run start two runs. A real double click (40 ms apart) started one. | `startRun` disables the button only in `startRunNow`, after `settle()` |
| O5 | A started run cannot be stopped; the waiting view has only "Back to the answers". Documented. | one worker thread, `RunStore._work` |
| O6 | Reload during a run returns to the waiting view; Back returns to the step. Works. | `histSet`, `stateFromUrl` |
| O7 | Each fresh load of the front screen has one refused request (`POST /api/case/check`, 400) in the browser console. Harmless; cause not traced. | `scheduleCheck` on start |
| O8 | Right after a page load the mark reads "running, 0 s" for a run that has been going for a while; it corrects after one second. | `watchInit` uses the list, which has no elapsed time |
| O9 | The "Previous runs" drawer is an `<aside>` with no dialog role; Tab leaves it for the page behind. Escape closes it and returns the focus. | `renderDrawer` |
| O10 | Phone (390 px): no sideways overflow on five results. With every fold open, 27 or 28 of about 80 tap targets on the "Along the coil" and recipe results are under 32 px high. | `app.css` |
| O11 | Slow machine (processor throttled 6 times): a result opens in 1.0 to 1.5 s; one click redraws in 0.2 to 0.3 s. The page is not the slow part; the engine is. | — |
| O12 | Light theme: no text pair under 4.5 to 1 among the 15 colour pairs of the battery-foil result (HTML text only). Reduced motion is honoured. Each of the 8 tab stops tried on the front screen showed a 3 px focus ring. No skip link. | `app.css` line 267 |
| O13 | No script error in any session (11 results, two sizes, the input steps of one example). | — |
| O14 | Result pages are long: 6 100 to 7 800 px closed on a desktop; up to 30 600 px (desktop) and 79 900 px (phone) with every fold open. | — |
| O15 | Server stopped (SIGTERM) with 4 pool processes running: it exited after 5.8 s and left no process behind (Linux). The run stayed "running" on disk and became "interrupted" at the next start. | `RunStore.stop` (5 s join), `_load` |
| O16 | Frozen build without `freeze_support`: each pool child started the app's own `main`, died on the argument parser, and the engine ran the jobs in one process without a word. | `run_jobs` (`setup_check.py`), `run_states` (`setup_sensitivity.py`): `except Exception` |

### 3.2 Inferred from the code

| # | Weak point | Where |
|---|---|---|
| I1 | No time limit on requests: a server that hangs (not one that is gone) leaves the page waiting with no message. | `api` in `01_core.js` |
| I2 | No `window.onerror`, no `unhandledrejection`, no `.catch`: a script error in a render function leaves a blank or half-drawn page. A result is built as one string, so one bad card takes the whole result with it. | `renderResult`, `renderSetupResult` |
| I3 | One state object `S` with 86 fields and seven counters (`rev`, `ctx`, `nav`, `appliedRev`, `checkSeq`, `defaultsReq`, `openReq`) that drop late replies. It works only while every asynchronous path checks the right counter. | `01_core.js`, `07_events.js` |
| I4 | 20 places set `innerHTML` for a whole view, then restore focus, text selection and scroll by hand. Any new interactive part (a sorted table, a zoomed chart) loses its state at the next redraw unless its state is kept in `S`. | `render`, `rerenderResult`, `refreshViews`, `restoreFocus` |
| I5 | The page is 11 files joined in name order into one function that opens in `01_core.js` and closes in `07_events.js`. No file is valid alone. The only check is `node --check`. The build is run by hand; CI does not check that `band_app_assets.py` equals the sources (they are equal today). | `build.py` |
| I6 | No test runs the page in a browser. About 120 test lines search the built JS or CSS text; three test classes run slices of the JS in Node, cut out by text markers such as `js.index('var W = 1000')`, and are skipped when Node is absent. A refactor breaks them without any change in behaviour. | `tests/test_band_app*.py` |
| I7 | The page never reads `summary.schema`. A run stored by an older version is drawn by the newer page with no check. | all result code |
| I8 | Runs are never deleted by the app; about 1.7 MB each. Every status poll (every 0.7 s) lists all runs and scans them for the time estimate. | `_status`, `RunStore.estimate` |
| I9 | Unsent answers are kept per browser tab and per port; a new port after a restart loses them (documented). | `ssSet` in `01_core.js` |
| I10 | Error texts point to "the window where the app was started". An installed app has no such window. | `INTERNAL_ERROR_TEXT`, `SUMMARY_ERROR_TEXT` |
| I11 | Safety rests on `esc()` at every one of several hundred string joins. The content policy (`script-src 'self'`) limits the damage of a miss. | all render code |

Accessibility in short: good basics (focus rings, keyboard paths in drawings and charts, text
alternatives, status as word, mark and colour, reduced motion). Gaps: no skip link, the drawer is
not a dialog, some small targets on a phone. Not checked here: a screen reader, the dark theme's
contrast, text inside SVG.

## 4. Part A3: the contract between Python and the page

There is one, and it is close to what a rebuild needs.

| Call | What it carries | Size seen |
|---|---|---|
| `GET /api/meta` | questions (349), starting points with their answers and drawing models, groups, glossary, wording | 565 KB |
| `POST /api/case/check`, `/api/case/edit` | the built case, value origins, the drawing model with a key, notices, an answers patch | small |
| `GET /api/runs`, `GET /api/runs/<id>` | run records (`meta.json`); status, queue position, time estimate; the summary when done | 108 to 306 KB with the summary |
| `summary.json` | **the view-model of a result**: 52 keys on the cause path, 19 on the set-up path; built by `plain_summary` or `setup_summary`; carries `schema: physicroll.band_plain.v1` | 108 to 306 KB |

What is good: every number and every sentence the page shows is made in Python. The charts of the
cards come from one description (`_spec`). The page could be rebuilt against these four calls.

What is missing:

1. **No schema file and no version rule.** The name `physicroll.band_plain.v1` is written once and
   read nowhere. `jsonschema` is already a CI test dependency.
2. **Table cells are text only** ("1.84 MN", "outside by 0.757 to 3.64 percentage points").
   Sorting, filtering and CSV need the value and unit beside the text. The margin rows already
   carry numbers (`bar.lo`, `bar.hi`); the "Along the coil" and recipe tables do not.
3. **Two chart families sit outside the card description**: the "Along the coil" charts and the
   pass chart have their own shapes.
4. **Rows, columns and series need stable ids**, so that a pinned pass or a hidden column
   survives a redraw and a new run.

Proposal: write JSON Schemas for the four calls as they are (v1), validate every worked example's
summary against them in the unit tests, and store those summaries as fixtures for the browser
tests. Then add, as v1.1, typed cells (`text`, `value`, `unit`) and ids. A page that reads only
what the schema names can be rebuilt without touching the engine.

## 5. Part B: frontend options

### 5.1 The three paths for this app

| | (a) No dependency, written by hand | (b) Vendored libraries, no build chain | (c) Framework with a build step |
|---|---|---|---|
| Size added | 0; own code grows by roughly 1 000 to 1 500 lines | 51 KB (uPlot) to 1.6 MB (ECharts + Tabulator); today's page is 372 KB JS + 58 KB CSS | runtime 13 KB (Preact + htm) to about 60 KB; plus chart and table libraries |
| Offline from local files | yes | yes, as files served by the app; a notices file with each licence must ship | yes |
| Accessibility | kept as it is (keyboard, tooltips, text lists are the app's own) | canvas charts lose per-point focus and names; table libraries bring their own roles | depends on the components written |
| CI, wheel, installer | unchanged | wheel must carry the files (more string constants, or package data); installer unchanged | Node install and build in CI; built files must be in the tree before the wheel is built; lock file and updates to keep; installer unchanged |
| How the 14 groups and the views move | nothing moves | nothing moves; one chart or table at a time is switched | every view is rewritten; the question groups are data (`/api/meta`) and move easily, the drawings and charts do not |
| Maintenance | all ours | follow each library's releases; check each against the content policy | follow the framework, the bundler and their plugins |
| Risk | interaction code written and tested by us | two looks side by side during the change; style and print work per library | a rewrite of 5 800 lines against a 1 266-line behaviour guide, with no browser test to catch a regression |

**Recommendation: (a), with a rule that allows (b) case by case.** Reasons: findings 1 to 4 in
section 1. The order matters more than the choice: with browser tests in CI (package P1 below), a
later move to (b) or (c) becomes safe; without them every path is risky.

What (a) must include to meet "more stable": a request layer with time limit, retry and
reconnect; an error handler that shows a message and keeps the rest of the page; cards drawn one
by one so one failure costs one card; the page sources as separate modules with a lint step and
an "assets are in sync" test; the fixes of section 3.

When to choose (b) with ECharts instead: the owner wants zoom, brush, data view and image export
on most charts from one package, accepts 0.5 to 1.1 MB and a different look, and accepts that the
specific charts (limits grid, valve map, strip drawing, range bars) stay hand-written beside it.

When to return to (c): after P1 to P3, if the state handling still causes defects. The lightest
form needs no build chain: Preact 11.3.0 (MIT) with htm 3.1.1 (Apache-2.0) as one 13 KB file.

### 5.2 Chart libraries

Versions, licences, sizes and dates are from the npm registry and each package's own licence
file (section 9). Every licence in the table allows commercial closed use; Apache-2.0 and BSD ask
for the licence and notice text to be shipped. "Fit" and the feature notes are from the
libraries' documentation where section 9 lists it, otherwise from general knowledge; nothing was
prototyped.

| Library | Version (date) | Licence | Size of the file to ship | Draws with | Notes for this app |
|---|---|---|---|---|---|
| uPlot | 1.6.32 (2025-03-14) | MIT | 51 KB + 2 KB CSS | canvas | made for time series: zoom, cursor shared across charts, legend with live values, stepped lines, log scales. No drag-pan built in. No release for 21 months. Canvas: no per-point keyboard or names. |
| Apache ECharts | 6.1.0 (2026-05-19) | Apache-2.0 | 1.12 MB (715 KB "common", 500 KB "simple") | canvas or SVG | the widest set: zoom, linked axis pointer, legend on/off, image export, patterns besides colour, a generated description (off by default). |
| Observable Plot | 0.6.19 (2026-11-05) | ISC | 212 KB, plus D3 7.9.2 (ISC, 281 KB; that the plain file needs D3 loaded first is not verified) | SVG | small multiples and bars against a rule are natural; tooltips; no zoom or pan. |
| Chart.js | 4.6.2 (2026-11-23) | MIT | 213 KB | canvas | its own docs: canvas content "will not be accessible to screen readers"; zoom and data labels are separate plugins. |
| Plotly.js | 4.3.1 (2026-11-27) | MIT | 4.82 MB | SVG and WebGL | everything, at 13 times the size of today's page. |
| Vega-Lite | 6.5.0 (2026-10-08), with Vega 6.4.0 and vega-embed 7.4.0 | BSD-3-Clause | 258 + 521 + 61 KB | SVG or canvas | charts as JSON would suit the Python layer; but under the app's content policy (no `unsafe-eval`) Vega needs its slower interpreter. |

Fit to the five chart kinds named in the brief:

| Chart kind | Own SVG (today) | uPlot | ECharts | Plot | Chart.js | Vega-Lite |
|---|---|---|---|---|---|---|
| Gauge against pass, step chart with labels | exists (`recipeChart`) | steps yes, labels by hand | yes | yes, static | steps yes, labels need a plugin | yes |
| Value against speed per friction end | exists (`acLine`) | yes | yes | yes | yes | yes |
| Margin bars per pass and limit | exists (`limitsGrid`, `marginBar`) | no | possible, verbose | good | one chart per limit | good |
| Timeline along the coil | exists, with magnified windows instead of zoom | best fit | good | no zoom | zoom by plugin | good |
| Profile across the strip width, on the strip drawing's scale | exists, shares the scale by construction | scale to align by hand | scale to align by hand | scale to align by hand | scale to align by hand | scale to align by hand |

**Recommendation: keep the own SVG charts; add one interaction layer.** It needs: a read-out line
per chart with all series values (and shared between charts on the same axis), legend entries
that switch a series, a pinned pass kept in the page state, zoom on the time axis (the code that
draws the magnified windows already draws any time window), and export of a chart as SVG or PNG
and of its data as CSV. If the zoom costs more than expected, use uPlot for item 17 only.

### 5.3 Table libraries

| Library | Version (date) | Licence | Size | Notes for this app |
|---|---|---|---|---|
| Hand-written helper | — | — | about 300 to 400 lines | enough for tables of at most 14 rows; cells stay the app's own HTML with status chips, folds and tooltips |
| Tabulator | 6.7.1 (2026-10-22) | MIT | 455 KB + 28 KB CSS | no dependency, plain file; sort, filter, fixed columns, CSV download, ARIA roles; made for data rows, not for cells of sentences |
| Grid.js | 6.2.0 (2024-03-03) | MIT | 53 KB | small, but no release since March 2024 |
| AG Grid Community | 36.3.0 (2026-11-04) | MIT (Enterprise is a paid licence) | 1.88 MB + 219 KB CSS | far more than needed for tables of 14 rows |
| TanStack Table (core) | 9.3.1 (2026-10-12) | MIT | logic only | brings no drawing; with a framework it is a good base, without one the helper above is simpler |

**Recommendation: the hand-written helper**, with typed cells from the view-model. Tabulator if
"Previous runs" grows into hundreds of rows or the route is to be edited as a grid.

### 5.4 The engineering report

`report.html` is served with a policy that allows no script, and it is the file a user keeps. It
should stay static. "Interactive reports" then means the result page of the app. A later step can
add "save this result as one HTML file" from the same view-model.

## 6. Part C: installer options

### 6.1 Freezing the Python app

| Tool | Version (date) | Licence | What it needs | What it gives | For this app |
|---|---|---|---|---|---|
| PyInstaller | 6.22.3 (2026-09-12) | GPL-2.0-or-later with an exception: built programs "can be shipped with whatever license you want" | Python and pip on the build machine | a folder or one file with Python inside; built per operating system | **tried here: works.** Needs `freeze_support()` first in the entry file (its docs: "an endless spawn loop" without it; here the pool silently fell back instead). With no console window `sys.stdout` and `sys.stderr` are `None` on Windows: the app must log to a file. |
| Nuitka | 4.4.1 (2026-12-01) | AGPL-3.0 with an exception for the created binaries (its download page) | a C compiler (Visual Studio 2022 or its own MinGW); long compile | compiled program; can build an NSIS installer itself since 4.2 | more moving parts; a speed gain for this engine is not measured. Keep as plan B if antivirus flags the PyInstaller loader. |
| cx_Freeze | 8.7.4 (2026-10-27) | PSF-2.0 | Python | folder, and an MSI by `bdist_msi` (per user or all users) | workable alternative; smaller community; not tried here. |
| Briefcase (BeeWare) | 0.4.7 (2026-10-27) | BSD-3-Clause | Python 3.11+; downloads WiX | MSI (per user, per machine, or asking) or ZIP, with the official embeddable Python | builds its MSI with the WiX Toolset, whose project now asks a maintenance fee from users who "generate revenue". Its behaviour with a process pool is not verified. |
| PyOxidizer | 0.24.0 (2022-12-30) | MPL-2.0 | Rust | one binary | no release for four years: no. |

Folder or one file: use the **folder** form. A one-file program unpacks itself to a temporary
folder at every start, starts slower, and is the form antivirus tools distrust most (the last
point is not verified on a primary page).

### 6.2 The installer around it

| Tool | Version | Licence and cost | Per user, no administrator | Notes |
|---|---|---|---|---|
| Inno Setup | 7.1.1 (2026-10-28); 6.7.1 is on the GitHub Windows image | free licence that allows commercial use; the project asks commercial users (revenue over USD 5 000) to buy a licence, "not strictly required"; one payment, at least a single-user licence for a CI machine | yes: `PrivilegesRequired=lowest` | one script file; Start menu entry, uninstaller, upgrade in place by a fixed application id. **Recommended.** |
| WiX (MSI) | 5.x docs; 3.14 on the GitHub Windows image | MS-RL; maintenance fee required "if you use this project to generate revenue" | yes | choose only if plant IT asks for an MSI for central roll-out. |
| NSIS | not checked | not verified (its site refused the request) | yes | comparable to Inno Setup. |
| MSIX | — | part of Windows | yes | the package must be signed with a trusted certificate, and runs in a container: more to solve, nothing gained here. |
| macOS: DMG or pkg | — | Apple Developer membership for signing and notarisation (cost not verified) | drag to Applications | without notarisation macOS blocks the app. |
| Linux: AppImage, deb | — | free tools | AppImage needs no install | no signing needed; build on the oldest system to be supported. |

### 6.3 The window

| Option | Extra size | Needs | Closing the window stops the app | Notes |
|---|---|---|---|---|
| Default browser on the local server (today) | none | nothing | no: needs a Quit button and an idle stop (a heartbeat from the page) | smallest change; a browser tab does not feel like a program; a second start must find the first (lock file with the port) |
| Edge in app mode (a window without address bar) from the launcher | none | Edge, present on Windows 10 and 11 | yes, if the launcher waits for that Edge process | no new dependency; behaviour not verified here (prototype) |
| pywebview 6.2.1 (BSD-3-Clause) with WebView2 | a few MB | pythonnet 3.2.1 (MIT) and .NET; the WebView2 runtime ("included as part of Windows 11"; "the vast majority of Windows 10 devices" have it) | yes | a real own window; the first third-party Python package in the app shell (the engine stays standard library only) |
| Tauri 2.13 (Apache-2.0 or MIT), Python as a sidecar | a few MB + the frozen engine | Rust and the Microsoft C++ build tools in CI | yes | its docs name a PyInstaller-built server as the usual sidecar; a second language to maintain |
| Electron 45.6 (MIT), Python as a sidecar | about 100 MB (not measured) | Node tool chain | yes | brings its own Chromium; too heavy for this |

### 6.4 No install at all

| Option | What was found |
|---|---|
| Engine in the browser with Pyodide 314.0.8 (MPL-2.0, Python 3.14.2; 9.6 MB runtime + 2.5 MB standard library) | **Tried under Node.** The engine imports and runs unchanged. Battery-foil quick run 38.8 s (15.8 s native here); set-up table 64.4 s (15.5 s native with 4 processes). Threads cannot start; `multiprocessing` and `threading` are listed as not working, so the pool falls back to one process. The second set-up step (81 s native here) and a pass proposal (81 s) would take several minutes. There is no HTTP server: the page would call the engine in a web worker, and stored runs would have to move to browser storage or downloads. Opening it from a local file without any server is not verified. |
| Hosted web app | needs a server, sign-in, and a decision on plant data leaving the PC. A different product; not for now. |

### 6.5 The points asked for, for the recommended path

| Point | Finding |
|---|---|
| Installer size | Linux trial: 38 MB folder, 16.5 MB compressed; 31 MB of it is the Python library, which is about 6 MB on Windows (not verified). Expect a Windows installer of 10 to 20 MB; measure in the prototype. |
| Start-up | 0.4 s to the first page (Linux trial, folder form). |
| Process pool when frozen | Works with `multiprocessing.freeze_support()` as the first call of the entry file: 4 children seen. Without it the children run the app's own `main`. The engine's `except Exception` then hides the failure; it should log it. The code already uses the `spawn` start method on every system. |
| Antivirus and SmartScreen | Unsigned: "Windows protected your PC", the user must choose "Run anyway", and company policy can block it. Signed with a new certificate: a warning can still show "until reputation accumulates". SmartScreen checks downloaded files; an installer handed over by plant IT from a share may not be checked at all (inferred). |
| Code signing | Azure Artifact Signing (the former Trusted Signing): Basic USD 9.99 a month for 5 000 signatures; public certificates for organisations in the USA, Canada, the EU, the UK, Australia, New Zealand, Japan, South Korea, Singapore, Switzerland, Norway and Israel; individuals only in the USA or Canada. A GitHub Action exists. Certificates bought from a certificate authority: prices and the hardware-key rule not verified. |
| Per-user install | Inno Setup `PrivilegesRequired=lowest`; program under the user's local application folder; no administrator prompt. |
| Updates | No internet on a plant PC: a new installer over the old one (same application id). Show the version in the page. No automatic update. |
| Uninstall | Inno Setup's uninstaller in "Apps"; it removes the program and leaves the runs unless the user ticks otherwise. |
| Runs and settings | Default `%LOCALAPPDATA%\<app name>\runs`, logs beside it; "Open the runs folder" and "Delete this run" in the page. `--runs-dir` keeps working. |
| GitHub Actions | The repository's CI already runs on Windows. The Windows image lists Python 3.12, Node 22, Inno Setup 6.7.1, WiX 3.14 and Edge. A job: check out, set up Python, `pip install pyinstaller==6.22.3`, build from a spec file, smoke-test the program (start, first page, one set-up run, count the pool processes, stop), compile the installer, upload it as an artifact; sign when a signing account exists. macOS and Linux are the same job on their runners with another packaging step. |

### 6.6 What must change in the code for a frozen app

All in the app shell; the engine stays as it is; `python -m physicroll.band_app`, the wheel and the
launchers stay as they are for developers.

1. **A new entry file** (for example `physicroll/band_desktop.py`): `freeze_support()` first, then
   defaults, then `band_app.make_server`. The PyInstaller spec and the installer script live in a
   new `packaging/` folder. PyInstaller is a build tool only; nothing is added to `dependencies`.
2. **A default runs folder** when none is given (`--runs-dir` is required today).
3. **Worked examples**: they are read from `scenarios/` beside the package. Adding that folder to
   the build was enough in the trial. Better: move the ten example files into the package
   resources, so that the wheel offers them too.
4. **Version**: the frozen app reported "source checkout" (it has no package metadata). Use a
   version constant.
5. **Logs and crash reports**: a log file in the user's folder; `sys.excepthook`,
   `threading.excepthook` and `faulthandler` write to it; `log_exception` writes to it; the error
   texts say "Open the log folder" instead of "the window where the app was started". Nothing is
   sent anywhere.
6. **A free port and one instance**: the server already picks a free port. A lock file with the
   process id and port lets a second start open the first instance.
7. **Stopping**: a Quit action, a heartbeat from the page, and a stop after some minutes without
   a page and without a run. With an own window: stop when the window closes. On Windows put the
   pool children in a job object so none can outlive the app (not verified that any would).
8. **Cancel a started run** (a real gain for a desktop program): run the engine in a child
   process and end it on Cancel. Note: `run_jobs` and `run_states` skip the pool when they are
   already inside a child process, so this needs a small engine-side change to keep the pool.
9. **The page**: reconnect, and take a new token after a restart instead of a dead page (O1, O2).

### 6.7 Recommendation, and what macOS and Linux add

**Windows first: PyInstaller folder build → Inno Setup per-user installer → GitHub Actions
artifact, the default browser as the window, unsigned for the pilot and signed with Azure
Artifact Signing before wider use.** Why not the others: Nuitka adds a compiler and long builds
for an unproven gain; Briefcase and MSI bring the WiX fee and an unverified pool; Tauri and
Electron add a second tool chain for a window that Edge or WebView2 can give later.

macOS adds: a build on the macOS runner (the default runner is Apple silicon; an Intel build is a
second job), an app bundle in a DMG, an Apple Developer membership, signing and notarisation.
Linux adds: a build on the oldest Ubuntu to be supported and an AppImage or a tar file; no
signing. Both reuse the same entry file and the same smoke test.

## 7. Part D: decisions for the owner, with defaults

| # | Decision | Recommended default |
|---|---|---|
| 1 | Frontend path | no build chain; own code; a vendored library only by a written exception |
| 2 | Chart library | none now; uPlot for time zoom if needed; ECharts only if a different look is accepted |
| 3 | Table library | none; a hand-written helper; Tabulator if a list reaches hundreds of rows |
| 4 | Browser tests in CI (Playwright 1.65, Apache-2.0, as a test tool only) | yes; it is the one new tool the plan depends on |
| 5 | Is the engineering report made interactive? | no; the result page is the interactive one; the report stays a static file |
| 6 | The window | default browser in the first release; an own window after the prototype |
| 7 | Signing | pilot unsigned through plant IT; then Azure Artifact Signing, if the owner's organisation is in a listed country |
| 8 | Installer tool | Inno Setup, with its commercial licence bought when the installer ships |
| 9 | Where runs live; what uninstall does | the user's local application folder; uninstall keeps the runs unless asked |
| 10 | Updates | a new installer over the old; no automatic update |
| 11 | Cancel for a started run | yes, as its own package after the installer |
| 12 | Python inside the frozen app | 3.12 (one of the two versions CI tests) |
| 13 | Platforms | Windows now; macOS and Linux when someone needs them |
| 14 | Design tool pass (Figma is available) | one pass on the result page before P4 and P5: the route view of the margin table, the table controls, the read-out line; not needed for P0 to P3 |

## 8. Part D: order of work

Each package can ship alone. Cost: S = days, M = one to two weeks, L = more.

| # | Package | Why here | Cost |
|---|---|---|---|
| P0 | **Prototype: today's app frozen on the Windows runner.** Entry file with `freeze_support`, default folders, log file; PyInstaller spec; Inno Setup script; CI job with a smoke test (first page, one set-up run, pool processes counted); the installer as a CI artifact. No frontend change. | removes the largest unknowns first: Windows size and start time, the pool when frozen, antivirus and SmartScreen on a real plant PC | S |
| P1 | **Browser tests in CI.** About a dozen flows at 1366×900 and 390×844 on stored summaries: both ways in, a result of each kind, the waiting view, a failed run; no script error allowed. Plus a test that the built assets equal the sources. | everything after this changes the page | S to M |
| P2 | **The contract.** JSON Schemas for the four calls; every worked example validated in the unit tests; a version rule; the page checks the schema name. | lets page and engine change apart | S |
| P3 | **Stability fixes.** Reconnect and new token (O1, O2), request time limit (I1), error handler and card-by-card drawing (I2), the stale mark (O1, O8), double start (O4), the drawer as a dialog (O9), small targets (O10), run list cost (I8), delete a run. Page sources as checked modules. | "more stable" before "more interactive" | M |
| P4 | **Interactive tables.** Typed cells and ids in the view-model (v1.1); the table helper; first the margin table with a route view, then "Along the coil", the recipe by state, the limits grid, "Previous runs" with search, delete and compare. | highest value for the set-up path | M |
| P5 | **Interactive charts.** The interaction layer: read-out line, series on/off, pinned pass, time zoom, export. First the "Along the coil" charts and the pass chart, then the cards. | builds on P4's ids | M |
| P6 | **Installer, first release.** Start menu entry, one instance, Quit and idle stop, version in the page, logs, uninstall behaviour, user guide section, signing as decided. | P0 made real | M |
| P7 | **Cancel a run; an own window.** Engine in a child process; Edge app mode or pywebview. | comfort, after the base is stable | M to L |
| P8 | macOS and Linux packages; "save this result as one HTML file"; the Pyodide variant if a no-install demo is wanted. | on demand | M each |

What to prototype first, in order of risk removed: P0 on the Windows runner and on one plant PC;
then, inside P1, the fixture approach (page tests without running the engine); then, at the start
of P5, the time zoom on one chart by hand, to decide for or against uPlot.

## 9. How each fact was checked, and what could not be verified

| Fact | Source | How read |
|---|---|---|
| Versions, dates, licences and file sizes of the JavaScript libraries, Electron, Tauri, Playwright, Pyodide | npm registry metadata; file lists from the jsDelivr package API | read in part (the fields used) |
| Licence text of uPlot, ECharts (with NOTICE), Plot, Chart.js, Plotly, Vega, Vega-Lite, D3, Tabulator, Grid.js, AG Grid Community, TanStack Table, Preact, Vue, Lit | each package's own licence file | read in part (first lines) |
| Chart.js and screen readers; Vega and the content policy; uPlot features and non-features; ECharts description and patterns; Tabulator ARIA roles | each project's own documentation page or README | read in part |
| Versions, dates and licences of PyInstaller, Nuitka, cx_Freeze, Briefcase, PyOxidizer, pywebview, pythonnet | PyPI metadata | read in part |
| PyInstaller licence exception; `freeze_support`; no console streams; one-file unpacking | pyinstaller.org (licence, common issues, operating mode) | the sections used were read in full |
| Nuitka licence and exception; compiler needs; installer option | nuitka.net (download page, user manual), licence file of its repository | read in part |
| Briefcase on Windows (MSI by WiX, install scope, embeddable Python) | briefcase.beeware.org | read in part |
| pywebview on Windows; freezing | pywebview.flowrl.com | read in part |
| Pyodide limits (threading, multiprocessing) | pyodide.org, "WebAssembly constraints" | read in part |
| Inno Setup licence, commercial licence request, version 7.1.1, `PrivilegesRequired` | jrsoftware.org | read in part |
| WiX licence and maintenance fee | the WiX repository's README and licence file | read in part |
| Artifact Signing price, countries; MSIX must be signed; SmartScreen reputation; WebView2 runtime | Microsoft Learn and the Azure pricing page | read in part |
| GitHub Windows image contents | the runner-images repository, Windows 2025 readme (the `windows-latest` label points to a variant of it, whose own readme was not read) | read in part |
| Tauri sidecar and prerequisites | v2.tauri.app | read in part |

Could not verify:

- Anything on Windows itself: the frozen build, its size and start time, antivirus and
  SmartScreen reactions, Edge in app mode, a firewall prompt, pool children after the app is
  killed. The trials ran on Linux with Python 3.13.
- How well each chart library fits the five chart kinds: from documentation, no prototype. Whether
  ECharts, Tabulator, Chart.js and uPlot run under the app's content policy: not tried.
- The process pool under Briefcase and cx_Freeze. A speed gain from Nuitka.
- Pyodide in a real browser and web worker (it ran under Node), its memory use, and loading it
  from a local file without a server.
- NSIS licence and version (the site refused the request). Prices of certificates from a
  certificate authority and their hardware-key rule. Apple's membership cost and notarisation
  steps. That one-file programs draw more antivirus alarms.
- Screen reader behaviour, dark-theme contrast, text inside SVG.
- Timings are indicative: another job was using the machine during the runs.

Two differences from the brief, found by reading: `band_plain.py` has 12 313 lines (not about
11 000), and `/api/meta` carries 349 questions in all (the 14 add-on groups hold 139 of them, as
the guide says).

## 10. Files of this study

- This report.
- `shots/`: 24 screenshots (front screen, results of both paths, cards, the waiting view, the
  page after the server stopped, the interrupted run, phone and dark views).
- `work/`: the probe scripts (`look*.js`, `stab*.js`, `stop_test*.py`, `frozen_test.py`,
  `pyo/run.mjs`), the trial entry files (`frz/launcher_ok.py`, `frz/launcher_nofs.py`) and build
  output; `web/`: the fetched pages. About 180 MB; can be deleted.
