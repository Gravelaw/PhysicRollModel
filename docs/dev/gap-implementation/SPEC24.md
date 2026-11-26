# SPEC24 — Phase 4a: set-up check (the reject table per pass, then what moves it)

Repository `/home/user/PhysicRollModel`, planned against commit `a37f42b` ("Add the
product-requirements research for all 27 catalogue products"; Phases 0 to 3a merged, the Phase 4
research and the product-requirements research committed). Ten work packages, executed one at a
time in the order given, each leaving the repository green. A coder reads section R (rules) and
section 0 (what the planner measured) and then ONE package; nothing else in this brief is needed
for that package. Do not commit or push. Do not touch `docs/dev/` (the app package edits only
`docs/dev/gap-implementation/app-page-sources/`).

Sources of every new fact: the two product-requirements reports
[`product-requirements-foil.md`](../../research/band-screening-2026-11/product-requirements-foil.md)
(ids `PQF-...`, plus existing ids read further) and
[`product-requirements-strip.md`](../../research/band-screening-2026-11/product-requirements-strip.md)
(ids `PQS-...`), the Phase 4 reports
[`phase4-repo-and-framing.md`](../../research/band-screening-2026-11/phase4-repo-and-framing.md) (cited
`P4R Part n`) and [`phase4-literature.md`](../../research/band-screening-2026-11/phase4-literature.md)
(ids `P4-...`), the earlier reports of the same folder (ids `PK-`, `BF-`, `BG-`, `HX-`, `PT-`, `TM-`,
`BT-`, `SS-`, `P3-`), what this brief derives (`[derived in SPEC24]`, derivation in the package)
and what the planner computed (`[computed, s40/p4a/<script>]`). Nothing else is a source. No
network. Tags are copied as printed and never upgraded; where one report prints two tags for one
source, the weaker one is used.

## Scope and the owner's decisions (fixed; not reopened here)

The owner's question: "if I want to test if a combination of speed or tension or any mill
parameter will result in the required product or will it cause defects or not". Today the tool
works the other way round (you say what you see; it shortlists causes). This phase turns the
existing models round, with **no new physics**, into:

- **Part A, the table:** for a product, a route and a mill, per pass, every reject class of that
  product with its value, its limit, where the limit comes from, the margin and a plain status.
- **Part B, what moves it:** how each setting moves each margin, and how far a setting can go
  before the first margin is used up.

Decisions:
1. All 27 catalogue products are covered, each with honest "no model" rows.
2. The doubled pass stays out. A product whose final pass is doubled is checked up to the pass
   before doubling and says so.
3. Part A is built and usable (engine, report, register) before Part B.
4. No single pass/fail verdict: per reject class a status and a margin; the weakest margin may be
   named.
5. Results that rest on the unfitted friction-against-speed slope are shown as ranges.
6. Where the tool has two estimates (the two tension-feedback levels; and, as this brief adds,
   the open-gap and kiss-spring gauge responses and the chatter speed with and without the bite
   damping heuristic) both are shown.
7. A limit of the model's own range marks a route as doubtful; it does not block it.
8. A product outside the tool's range (for example one rolled on a tandem mill) is marked as
   such, not silently run.
9. (Owner, during planning, for the app) The app's front screen becomes one question, "What do
   you want to solve?", with one card per way in: finding causes of bands or marks seen on the
   strip (the present path) and checking a set-up. Details in package 10.

## Packages

The owner's list had ten packages. Two are moved (the fast path before its consumers; the report
folded into the packages that create each block, with one small consolidation package), for the
reasons given under each. Mapping to the owner's numbers in the last column.

| # | Package | What a user gets | Depends on | Size (lines with tests and docs) | Owner's no. |
|---|---|---|---|---|---|
| 1 | Catalogue: acceptance limits and corrections | Per product, every reject class of the two matrices as a sourced record (limit, unit, how judged, where it arises, read tag); final pass doubled; outside the single-stand screen; 15 catalogue statements corrected; generated guide regenerated | none | 1100-1400 (mostly data) | 1 |
| 2 | Reject register | `physicroll/reject_register.py`: one list of classes per product with the engine result that gives the value, scope, status vocabulary, register rows; the single source for table, report, app and limitations register | 1 | 550-700 | 2 |
| 3 | Set-up path through the engine | `diagnose(case, path='setup')`: the diagnosis-only sections skipped; a state 2 to 2.6 times faster; identity test against the full path | none | 300-400 | 6 (moved up) |
| 4 | The table for what exists | Optional input `setup_check`; result section `setup_check` with `passes[].rows` filled from existing results, the "set before or after rolling", "no model" and "doubled pass" rows, the weakest margin; report block | 2, 3 | 1000-1200 | 3 (+ its part of 9) |
| 5 | Every pass, not just one | The case-pass-only results (roll stack: kiss, bending for a flat strip, edge; thermal crown and stripe states; coil cooling; trough check) for every pass of the route on the set-up path; the lateral-flow defect fixed | 3, 4 | 550-700 | 4 |
| 6 | Product targets and the missing comparisons | Target record (catalogue, confirmed or overridden); gauge-tolerance budget per pass (two gauge estimates, mean over a weighed piece where judged by weight); flatness against I-unit limits; "limit in another unit: not compared" | 4, 5 | 750-950 | 5 (+ its part of 9) |
| 7 | Sensitivity run and operating windows | Central differences on re-solved set-up-path states at two steps with linearity check; per margin at risk the settings that move it most; per setting the distance to the first margin used up; "the model has no link here" distinct from "no effect" | 3, 4 (5, 6 for their margins) | 850-1050 | 7 |
| 8 | Speed made to act | Speed column through the existing offset friction law and the computed heat share, as a range between "friction does not change with speed" and the placeholder slope; the sentence shown with an entered friction | 7 | 350-450 | 8 |
| 9 | Report: the set-up page | One "Set-up check" part of the HTML report: table per pass, "what moves it" lists, windows; consolidation of the blocks of packages 4-8 | 4-8 | 350-450 | 9 |
| 10 | Guided app: "What do you want to solve?" and "Check a set-up" | Front screen with two cards; the set-up path reuses "What are you rolling?" and "Your mill"; one result page on the card pattern; one new add-on group "What the product must meet" | 1-9 | 950-1150 | 10 |

Total about 6,800-8,500 lines. Then: the end-of-phase checklist (section E), the open points
(section O).

## Reviewer's amendments

These hold over the packages below.

- **A1, open points.** The defaults of section O are accepted as written (reported to the owner on
  2026-11-25 with the alternatives): O2 run with the scope sentence first, O3 the old pinhole
  recipe check unchanged, O4 qualifications as statements with the survey's values kept, O6 no
  comparison of wave height with I-units, O7 status from the worst-case sum with the
  root-sum-square beside it, O9 the last checked pass by default. An answer from the owner that
  changes one of them is recorded here.
- **A2, package 8, the friction-against-speed law.** The transitions research
  (`docs/research/band-screening-2026-11/transitions-models-and-open-data.md`, Part 4) fitted
  tabulated steel pilot-mill measurements of force and forward slip between 22 and 498 m/min
  [TR-BOE20 FT]: friction falls quickly with speed and then levels off (a plateau plus an
  exponential, e-folding 0.7 to 3.3 m/s, 0.2 to 3.1 % rms, fitted to the force and slip curves;
  fitted to the friction backed out from slip the planner of Phase 4b finds 0.87 to 2.47 m/s),
  and the repository's placeholder law
  has the opposite curvature. Package 8 therefore must not present its range (friction fixed;
  the placeholder slope) as bracketing what a mill does. The sentence beside every speed result
  says: the two ends are the tool's two assumptions; published measurements on steel show a
  different shape; nothing is published for aluminium in kerosene. Package 8 adds no new law:
  a benchmark on the steel table and a selectable law form are planned after this phase.
- **A3, package 3 as built (holds for packages 4, 5 and 7).** `diagnose(case, *,
  path='diagnosis', lean=False)`; skip lists `band_diagnosis.SETUP_PATH_SKIPPED` and
  `SETUP_PATH_LEAN_SKIPPED`; the marker and its one reason come from
  `band_process.not_computed_setup()`; `band_width.width_section(setup_path=...)`;
  `band_roll_stack.section` and `kiss_onset` take `onset_kinds`. Departures from the brief:
  `width.thermal_events` is computed on every path (seven kept consumers read it, among them
  the foil-regime wrinkle comparison and `thermal_check`); the thickness-gauge note
  (`not_detected_note`, `hypotheses_using_the_observation`) is the marker on the set-up path,
  because the full path completes it from the hypotheses; flags that only the hypotheses raise
  (`SETUP_PATH_HYPOTHESIS_FLAGS`) and limitation sentences of a failed cause may be absent; a
  lean result has a smaller solve count and can lack `STACK_CONVERGED_WITH_DAMPED_STEPS`.
  Measured: mill-data set-up path 0.68 of the full path (target 0.7); identity on 29,069
  result leaves of the mill-data scenario and on a mattress and a half-space fixture, none
  different. **The lean targets of the brief do not hold:** the onset by bending stays on the
  lean path (the planner's measurement had skipped it), so a lean foil pass costs about 8.3 to
  9 s and a lean sheet pass 11.4 to 13.4 s at the planner's machine speed. Packages 5 and 7
  plan with 9 s and 13 s per state. Test module `tests/test_band_setup_path.py` (12 tests,
  three spawned processes; 38 s on Python 3.12, 44 to 46 s on 3.11).
- **A4, package 1 as built (holds for packages 2, 4, 6 and 10).** `band_products.REJECT_LIMITS`
  is a dict of product id to a tuple of `RejectLimit` records; `REJECT_CLASS_IDS`,
  `REJECT_MATRIX`, `reject_class_of`, `reject_limit_count`. **176 records, not 171:** the 171
  product rows of the two matrices, less the two lines without a class, plus seven records of
  thick collector foil that spell out the matrix line "as collector foil" (the collector classes
  without the collector-standard numbers, which stop at 16 to 20 um, and its own vendor
  strength). Fields beyond the brief: `limit_text`, `matrix` and `report_read` keep the matrix
  cells verbatim (a test compares them with the reports); a record's `read_status` of `None`
  means the weakest of its sources, as elsewhere in the catalogue. `judged_by` is `by_weight`
  for 10 thickness records, `local` or `absolute_local` for 4 and `not_stated` for 12: package 6
  treats `not_stated` as a local limit and says so in the row. One class id was added
  (`graining_streaks`, litho). `single_stand_scope` also marks brazing sheet and brazed fin
  stock (a layered strip; second status word `LAYERED_STRIP_OUTSIDE_THE_TOOL_RANGE`): package 4
  gives them the same scope sentence as can body and can end stock. `final_pass_doubled` is
  `no` for the two anode foils and tab foil. The T/ZZB 1203 pinhole band below 15 um is open at
  15 um (15 um reads 0; `recipe_rules.pinhole_band`); the product mapping of `recipe_checks` is
  unchanged. The fifteen corrections are made; the product survey changes in three source lists
  of the closure sheet row (HX-S38 replaced by PQS-YS91 and PQS-GB40319; values unchanged).
- **A5, package 2 as built (holds for packages 4, 5, 6, 9 and 10).** `physicroll/reject_register.py`:
  59 classes (the catalogue's 36 product classes, 14 pass-and-mill classes, 6 mark classes with
  an engine result plus `chatter_marks` and `herringbone`, and 3 mark classes shown only where
  a product's catalogue entry names them) and 807 register entries over the 27 products. The
  status vocabulary has 17 words (package 4's 16 and `LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED`).
  Engine paths use `[k=v]` selectors; a class with two estimates names both paths. Three lists
  that packages 4 and 5 must respect: `OPT_IN_PATHS` (paths that exist only with an optional
  input: `foil_gauge_control.*`, `width.coil_temperature`; checked against the modules that
  write them, since no committed result holds them); `FULL_PATH_ONLY_PATHS` (**the gauge trend
  is skipped on the set-up path, so the coil ridge height, coil build and the per-pass trough
  threshold have no value there: package 4 shows these classes for the case pass from
  `width.coil` and `width.troughs`, and package 5 gives them per pass through the sub-states;
  neither may read `width.gauge_trend` on the set-up path**); and the paths that wait for
  package 6 (`setup_check.gauge_tolerance`, `setup_check.flatness`). The brief's
  `schedule_sweep.rows[].bite_credibility` does not exist: the path is
  `foil_regime.extended_bite_domain.passes[].bite_credibility`. Nine matrix lines get another
  treatment than section 0 counted (eight read "set before or after rolling" in the prototype
  and "arises in rolling, no model" in the register, because the record names gauge, the last
  reduction or the final-pass surface among the origins; the closure sheet's flatness carries
  an I-unit limit); the test lists each. The class ids stay in `band_products` (no circular
  import). Register row L-SET-12; a generated block `reject-classes` in the limitations
  register.
- **A6, package 4 as built (holds for packages 5 to 10).** `physicroll/setup_check.py`; input and
  result section `setup_check` (in `V2_SECTIONS`, inside its own guard); demo
  `scenarios/band_diagnosis_setup_check.json` with `artifacts/band_diagnosis/setup-check-demo.*`
  (the mill-data route S1 to F2, F2 as the pass under study, 119 rows). Rules added in review,
  which every later package keeps:
  (a) every row has `limit_origin` (`entered`, `published`, `computed`, `tool_threshold`) and
  says in plain words where its limit comes from; a limit the tool computes itself (chatter
  critical speed, critical ridge height, trough threshold) is marked as such in the status
  column;
  (b) the headline (`weakest`) is named among rows against entered or published limits only;
  rows against computed limits have their own list `closest_to_computed_limits`; no sentence
  gives a margin as more than 100 % of a limit;
  (c) a row whose model result the engine marks unreliable for that pass is `NOT_ASSESSABLE`
  with the engine's reason (chatter with its onset above the span-wave limit);
  (d) the per-pass chatter sweep now says whether no critical speed was found in the scan or
  the pass is unstable at the lowest speed scanned (`critical_status_without_bite_damping`,
  `onset_frequency_without_bite_damping_hz`: added keys in five committed results); the second
  is outside a computed limit;
  (e) a quantity whose zero is arbitrary (temperature) has a margin in its unit only, no
  fraction, and is named apart from the fraction ranking; sentences give temperatures in deg C;
  (f) one sentence pattern for a row with a value and a limit (what, pass, value, limit, where
  the limit comes from, room to the limit), three significant figures, no square-bracket tags;
  (g) the status for a comparison that a later package adds is `COMPARISON_NOT_IN_THIS_VERSION`.
  Other as-built points: coil ridge and coil build are `CASE_PASS_ONLY` on the set-up path and
  take the critical ridge height from `strip_shape.coil_ridge_buildup` with the gauge trend's
  arguments (`width.coil` does not exist; the table is identical on both paths); when
  `setup_check.product` differs from `material.product` the temperature and strength rows are
  not assessable, because the engine looked those limits up for the other product. **For
  package 9** (report consolidation): the column "where the limit comes from" repeats itself
  ("entered; the mill limits entered (mill data sheet); entered"), the herringbone margin reads
  as two percentages where one is in percentage points, and the demo's provenance sentence
  carries an internal name; clean these there.
- **A7, package 5 as built (holds for packages 6 to 10).** Every checked pass is computed as the
  pass under study of its own sub-case on the lean set-up path (`setup_check.per_pass`: `all`,
  `case_pass_only` or a list of route labels; `per_pass_workers`, null = min(4, cpu); a pool
  under spawn, in-process when a pool cannot start; pooled equals serial exactly, tested). A
  row's `scope` is `this_pass` and `computed_from` is `main_result` or `setup_lean`; the
  register's scope for the eleven classes the sub-states cover is `every_pass_on_its_own`
  (`OWN_STATE_CLASS_IDS`). Inputs entered for the pass under study alone (shape inputs, bite
  heat, strip-temperature scan, sideways span stress, gap and entry crown, incoming ridges,
  bite override) are NOT carried to the other passes: their rows read not assessable and tell
  the user to check that pass as the pass under study and enter the value there. A level of
  the roll stack that did not converge is never read, on the pass under study too.
  **Engine change found in review:** the edge-tension indicator guarded only the slack side;
  on the first sheet pass a 1 to 2 um thicker edge of a 135 um strip read as +488 and +937 MPa.
  The indicator now has the tight-side guard as well (mean exit tension plus the rise at or
  above the pass's mean flow stress: status `EDGE_TIGHT_OUTSIDE_LINEAR_MODEL`, flag
  `STRIP_EDGE_TIGHT_OUTSIDE_LINEAR_MODEL`, no tension given; register L-SHAPE-27), and an edge
  outside the model makes its row not assessable (A6 rule (c)). The lateral-flow defect of
  section 0 item 6 is fixed (`peak_ratio_reason`). Measured on the development machine as it is
  now (about 1.5 times slower than at planning): the demo's five passes 62 to 67 s pooled,
  108 s serial, 46 s for the pass under study only; plan package 7 with 10 to 12 s per lean foil
  state and 15 to 19 s per lean sheet state here. **For packages 9 and 10:** row sentences still
  name the two estimates of the roll model as "pointwise level" and "kernel level"; user text
  uses the app's words ("if strip tension acts strongly on the gauge" / "if it acts weakly").
- **A8, package 6 as built; Part A is complete (holds for packages 7 to 10).**
  `physicroll/setup_targets.py` (target record, gauge budget, flatness); a
  `diagnose(setup_forces=...)` option and a pass-chain helper; one more roll-stack output key
  (nine added keys in the mill-data result). The status
  `COMPARISON_NOT_IN_THIS_VERSION` is gone and `NOT_ASSESSED_NEEDS_YOUR_VALUE` is added (17
  status words). As built:
  (a) one thickness row per pass, against the tightest tolerance class that applies; every
  class is listed in the result and the user picks the class in the target record;
  (b) the budget is the gauge variation at a held screw position from the stated disturbances,
  carried along the whole checked route (stock gauge and the earlier passes), as a worst-case
  sum with the root-sum-square beside it, for two gauge estimates (gap open; work rolls
  touching); the gauge loop the user entered is credited for the periodic part only, and only
  when it is stable and its trim fits its limit (in the demo it does not: the trim would need
  48 MPa against 3.8 MPa);
  (c) two disturbance sizes come from the literature with their tags (hardness 2 %, vendor
  page; stock gauge 5 %); friction, the tensions and speed read "needs your value";
  (d) a standard that does not say how thickness is judged is read as a local limit and the
  roll model's edge drop is added; a limit for levelled strip or under a stated tension reads
  "limit in another unit or condition: not compared";
  (e) flatness is the low-order shape at the bending in use plus the steady heat stripes, at
  both roll-model estimates, and says it is not the whole flatness of the strip;
  (f) the speed-change row is the speed term of the budget and reads "needs your value" until
  the user enters the size of the speed change; the speed elasticity uses the mean slope of the
  friction closure and differs from the research's re-solved value by 0.045 on F2 (register
  L-SET-08): **package 8 replaces this term with re-solved states and must make the two
  agree or say why not**;
  (g) the doubled last pass is not compared.
  Demo, final pass F2: 6.64 % of gauge with the gap open and 3.76 % with the rolls touching
  against a published 3 % (the tightest of three classes): outside for both. **For packages 9
  and 10:** the status cell of a budget row must carry its condition in a few words ("at a held
  screw position, no gauge control credited"), so that the word "outside" is never read without
  it; the long row sentence is split into a short takeaway and details.

- **A9, package 7 as built (Part B, first half).** `physicroll/setup_sensitivity.py`; opt-in
  through `setup_check.sensitivity` (`passes`: `last_checked` or `all`; `settings`; `workers`;
  null = not run); result block `setup_check.sensitivity`; tests
  `tests/test_setup_check_sensitivity.py` (35 tests, two workers, about 45 s here). Demo, final
  pass F2: 68 re-solved states, Part B about 3.2 min of a 4.2 min run with four processes. The
  only artifact change is the declared one in the set-up demo
  (`inputs.setup_check.sensitivity` from null to the entered object; `setup_check.sensitivity`
  added). As built:
  (a) twelve settings without tilt (O10); steps 2 % and 5 % of a relative setting (3.5 % for the
  roll radius), 2 and 5 K, 10 and 25 kN per chock, 2 and 5 µm of camber; a cell is the change of
  a margin in its own unit per unit of the setting, never an elasticity; linear when the two
  steps agree within 15 % plus what the model resolves (base state re-solved with the solver
  tolerances tightened tenfold, L13);
  (b) cell statuses `NO_LINK_IN_MODEL`, `NO_EFFECT_AT_THIS_POINT` (worded "below what the model
  resolves"), `LINEAR`, `NONLINEAR`, `STATUS_CHANGED_IN_STEP`, `FAILED`, `NOT_ASSESSABLE`; the
  link table lives in `reject_register.LINKS` and each declared missing link is checked by
  exactly equal re-solved values (the code contradicts P4R 3.4 on one point: the coolant
  temperature does reach the roll stack; it is declared linked, the change is below what the
  solver resolves);
  (c) the planner's three figures in section 0 were F1 values; on F2 the cells reproduce the
  research's F2 table (force against friction +2.16 on the coarse fixture, kiss force against
  exit gauge -4.38/-4.42, strip exit temperature against entry tension -3.69 K per 100 %);
  (d) "what moves it" (`moves`): the margins at risk against entered or published limits first,
  each with the three settings that move it most; margins against computed limits follow and
  say so ("Beside, against a limit the tool computes itself");
  (e) one statement per pass (`pass_statements`): the margins already outside at the operating
  point with what would bring each back (a bring-back figure is a linear estimate, says that it
  is not checked, and says when the same move is ended first by another margin), and the rows
  not counted in any window with their plain reasons;
  (f) one line per setting (`setting_windows`, the per-direction data stays in `windows`), among
  the margins still within their limits, ended only by margins against entered or published
  limits, computed-limit margins beside. Window statuses: `CONFIRMED`, `LINEAR_ESTIMATE_ONLY`,
  `NO_MARGIN_USED_UP_IN_RANGE`, `NO_LINK_IN_MODEL` (no state is run; "a gap of the model, says
  nothing about the mill"; oil temperature and roughness add "act only through friction, which
  is held here"), `CHECK_STATE_LOST_A_ROW` (a row with a margin at the operating point that is
  not assessable in the check state ends the claim; never "no margin used up"),
  `USED_UP_AMOUNT_NOT_KNOWN`, `NOT_ESTABLISHED`, and `ALREADY_OUTSIDE` over them;
  (g) search ranges: the entered bending range and work-roll diameter range, else ±50 % of the
  setting, ±20 K for a temperature and never below 0 °C, ±200 µm of camber, the pass's own
  gauges for the exit gauge;
  (h) a change to Part A found here: a bending-for-flat search that ends beyond the bending
  range of the entered data sheet is **outside the limit by an amount not known**
  (`outside_amount_not_known`), not "not assessable"; beyond the roll model's own ±500 kN
  without a data sheet it stays without a value (`estimates_without_value`). Headline order:
  rows outside by a known amount first by size, then rows outside by an amount not known in
  register order, then rows within;
  (i) speed, oil inlet temperature and roughness cells and windows read "with friction held".
  **For package 8:** these are the cells and windows it turns into ranges; with friction held,
  oil temperature and roughness have no link at all, so their windows read `NO_LINK_IN_MODEL`
  until the second end exists. The speed-change row of the budget (A8 (f)) is still the
  budget's own term. A window sentence must never read as bracketing a mill (A2).
  **For packages 9 and 10:** the report block is a plain list (statement per pass, what moves
  it, one line per setting); the roll model's estimates still appear under their internal names
  ("pointwise level", "kernel level") in these sentences; the run costs minutes, so the app must
  offer it as a separate, announced step and never run it by default.

- **A10, package 8 as built (Part B, second half).** Speed, oil inlet temperature and roll
  roughness now act at named ends; tests `tests/test_setup_check_speed.py` (24 tests, two
  workers, 36 to 41 s). Demo: 86 states (68 at the case's own end, 18 at the other end), Part B
  about 4.1 min, the whole demo about 5.1 min. The only artifact that changes is the set-up
  demo; the chatter scan is bit-identical. As built:
  (a) `band_process.offset_friction_law` / `offset_friction` hold the offset law the chatter
  scan and the set-up check share; `diagnose(heat_share_anchor=...)` (set-up path only) gives
  the strip heat share the same offset form;
  (b) ends are not merged into a range: each end has its own cells (`end` key), its own window
  and its own words inside the one line per setting; `statuses_by_end` keeps "no link at one
  end" from reading as a clean result; ends are `friction_held`, `placeholder_law` and, with the
  load-sharing closure entered, `load_sharing_law`; the other ends are anchored at the pass's
  own base state;
  (c) once per pass (`pass_statements[].friction_ends`) the sentence says what the ends are:
  "each one of the tool's assumptions and not a limit of what the mill does", that the
  placeholder law is not fitted, that published measurements on steel show another shape
  (friction falls quickly with speed, then levels off), "so a mill can lie outside both ends",
  and that the tool's sources hold no such measurement for aluminium in kerosene (A2);
  (d) the speed-change row: where the run covers the pass its speed term comes from the
  re-solved states at each end that has a link (`sensitivity.speed_terms`); elsewhere it stays
  the budget's own estimate and says so. The thickness sum keeps the budget's own speed term.
  The two do not agree and the register says why (L-SET-08): the budget uses the mean slope of
  the law between 2 and 25 m/s, the re-solved term the local slope (gauge elasticity on F2
  -0.496 / -0.340 against -0.451 / -0.308). The row's slope agrees with the run's own roll-force
  cell to rounding;
  (e) force against speed at the placeholder end on the F1 fixture: -1.1429 / -1.1434 (research
  -1.14); on F2 -1.47;
  (f) roll-end heaters: the placeholder-end cells carry `HEATERS_NOT_IN_HEAT_SHARE` (rule 14);
  (g) two faults of package 7 found and fixed here: the check of a declared missing link now
  holds within four floating-point spacings at the row's scale (measured: one spacing, strip
  exit temperature against speed with friction held; `LINK_ROUNDING_SPACINGS`), a real change
  still raises `LINK_TABLE_CONTRADICTED`; with computed friction every state of the run solves
  the friction fixed point at a tenth of the default tolerance (the accuracy state at a
  hundredth) and one extra base state at the default tolerance sets the table-to-state
  agreement, because at the default tolerance the measure of what the model resolves (42 kN)
  hid a real force change (15 kN over the 2 % step);
  (h) not covered by an engine run: computed friction with the placeholder law (the closure
  gives 0.062 on the fixture pass and the roll-gap model rejects it); its sentence is tested on
  stated values only (register L-SET-11).
  **For packages 9 and 10:** a line per setting with two ends is long (the exit speed line on
  F2 runs to about 130 words); the page shows the ends as two short rows under the setting, the
  once-per-pass sentence on the ends above them, and never prints one end without naming it.

- **A11, package 9 as built (the report's set-up part).** Presentation only; tests
  `tests/test_band_report_setup.py` (19 tests, under 1 s, from the committed demo result). The
  part is about 7 400 px tall at 1280 px with details collapsed (20 600 px before). As built:
  (a) top of the part: product, route, one line per checked pass with the margin closest to an
  entered or published limit, the not-a-verdict statement, the legend; the per-pass "weakest"
  sentence is replaced by these lines;
  (b) one table per pass (final pass open, the others collapsed behind status counts), classes
  grouped, columns what is checked / value / limit / margin / status; status as word plus mark
  plus colour from the same status; the limit's origin as a tag in the row; long sentence,
  estimates, sources and provenance behind "details";
  (c) plain names for the roll model's two estimates: "if strip tension acts strongly on the
  gauge" and "if strip tension acts weakly on the gauge" (which level is which is read per pass,
  `setup_check.passes[].estimate_names`, the one added result key); the internal names only in
  provenance;
  (d) the work-rolls-touching row reads "bending in use" / "the rolls clear above ..." /
  "... short" and never prints a share of its limit; a row with a status and no number says what
  kind of check it is ("inside its range", "a check without a number");
  (e) Part B: what is already outside, the friction-ends box above anything that shows an end,
  "what moves it" as tables with small bars (entered or published limits first, computed limits
  in their own group), the windows as one table with a range bar per row, two named rows under a
  setting with two ends; window status words "ends here (checked)", "none used up in range",
  "no link in the model" (reads "no window: a gap of the model"), "amount not known", "not
  established", "others already outside", with a legend;
  (f) dark styles are added only when the set-up part is on the page; the seven older reports
  render byte-identically with HEAD's code and the working code (rendering a committed JSON does
  not reproduce the committed HTML of six of them even with HEAD's code, because list order
  differs, so the comparison is code against code);
  (g) a test fails if a token in capitals with underscores reaches the visible text of the part
  outside provenance;
  (h) `setup_sensitivity`: the work-roll radius range is labelled "the work-roll radius range,
  from the diameter range of the mill data sheet you entered" (seven changed sentence paths in
  the demo).
  **For package 10:** the app reuses these words (status words, window status words, the plain
  estimate names, the friction-ends sentence) and the same order: summary first, tables on
  demand. At 390 px the seven-column windows table scrolls inside its box in the report; the app
  must not do that: one card per setting, stacked.

- **A12, package 10 as built (the guided app).** Tests `tests/test_band_app_setup.py` (21
  tests, about 12 s, one live quick run). No scenario or artifact changes. As built:
  (a) the front screen "What do you want to solve?" with two cards from `band_plain.WAYS_IN`;
  a stored run records `way_in`; an older run opens on the causes path; "Change what you want
  to solve" returns to the front screen;
  (b) the causes path is unchanged: same steps, same question counts (31 / 44 / 223), 29
  ask-first questions, 14 groups, 139 group questions, pinned by tests;
  (c) the set-up path: "What are you rolling?" (the route on top, the product required, then
  the fold "What the product must meet" at the end of this step) and "Your mill". The fold is
  its own fold, outside the add-on group list; it holds the tolerance class, an own tolerance,
  the flatness limit with how it is measured, the pinhole standard and grade (the coil group's
  own questions, shown here on this path), the weighed piece length and six disturbance sizes.
  `check_sensitivity` is not a question; `last_pass_doubled` stays the existing `doubled`
  question;
  (d) the result page: the not-a-verdict statement and the closest margin per pass on the first
  screen; "How close each limit is, pass by pass" shows one pass at a time (tabs in route order
  with status counts, the final pass first), each check a block with status word, mark and
  colour, a margin bar (the limit is the middle line, clipped at the whole limit), value
  against limit with its origin, and details. Same design on desktop and phone;
  (e) the sensitivity run is its own step: the table run always nulls it (also for an opened
  case file that asks for it, on both paths, with a line saying where it is offered); the
  result page offers it with the state count from `setup_sensitivity.plan` and a time range
  formed from the measured time of the table run just finished (register L-APP-12, analyst
  choice); it creates a new stored run on the last checked pass. Quick: table 18 s, the step
  about 90 s; detailed: table 37 s, Part B about 220 s (this machine);
  (f) after the step: "What moves the closest limits" (arrows and bars from the sign, settings
  that do not move it folded) and "How far each setting can go" (one card per setting, a range
  bar that draws only what the result holds, two named rows for a setting with two friction
  ends under the friction-ends box, "no window: a gap of the model");
  (g) `band_report.py` renders a set-up-path result (`_setup_path_report`): title "Set-up
  check", the not-a-verdict box, one line naming what this run did not compute, the set-up part
  first, then the sections the path computes. The eight committed reports render
  byte-identically;
  (h) list questions render one block per entry at phone width (both paths, CSS only); the
  route's "Under study" column is one compact control; the phone progress bar shows its step
  names again (an older fault); the glossary lost two duplicate keys ("forward slip",
  "I-unit"), with a source test against duplicates; four sensitivity flags got plain sentences.

## Prototypes (planner's scratch; copy, do not import; where they differ from this text, this text holds)

All under `/tmp/claude-0/-home-user-PhysicRollModel/2f99237c-57ca-5a74-a3d6-b1fb23e86cf7/scratchpad/s40/p4a/`
(after review the owner copies them to `docs/dev/gap-implementation/prototypes/phase4a/`). Each
script's output is beside it as `<name>.out`; inside this brief they are named `s40/p4a/<script>`.
Run from `s40/p4a/` with `PYTHONPATH=/home/user/PhysicRollModel:. PYTHONDONTWRITEBYTECODE=1 python3 -B <script>`.

| path | what it is | packages |
|---|---|---|
| `p4common.py` | the Phase 4 research's base case (mill-data scenario, planted faults removed, `foil_gauge_control` and `coil_thermal` added), copied | 0, 3, 5, 7 |
| `t00_profile.py`, `t00_mill.out`, `t00_sheet.out` | wall time and cProfile of a full `diagnose` of the mill-data and the lengthwise (sheet) scenarios | 0, 3 |
| `t01_fastpath.py` (`full`, `fast`, `lean`) | the set-up path emulated by stubbing sections; wall times | 3, 5 |
| `t02_compare.py`, `t02_compare_*.out` | every leaf present in both results compared exactly, full against fast and lean | 3 |
| `t03_perpass.py`, `t03_lean_nolf.out` | the five passes S1..F2 each as the case pass of its own sub-case on the lean path: times and the per-pass stack, coil and crown values | 5 |
| `t04_sheetwidth.py`, `t05_keyerror.py`, `t05_keyerror.out` | the width section failing on a sheet pass (KeyError in `lateral_flow_section`) | 5 |
| `t06_repro.py`, `t06_repro.out` | three house-3 cells of the research re-run on current code | 7 |
| `m01_matrix.py`, `m02_classify.py` and `.out` | the two matrices parsed (152 lines, 171 product rows) and classified per treatment and family | 1, 2, 4, 6 |
| `c01_catalogue.py`, `.out` | the catalogue fields the contradicted statements touch | 1 |
| `g01_budget.py`, `.out` | worked gauge-tolerance budget of the final pass F2 | 6 |

---

## R. Rules every package satisfies

A coder who reads this section and one package can work. Where a package and this section
disagree, the package holds for that package only, and says so.

### R.1 Project rules (as SPEC23 R.1, with the additions marked new)

- **R1 Standard library only.** No numpy or scipy; plain lists. Python 3.10 to 3.13 (CI runs 3.10
  and 3.12 on Linux and Windows): no syntax or library call newer than 3.10.
- **R2 SI units**, a unit suffix in every field name (`_m`, `_pa`, `_n`, `_n_m`, `_n_per_chock`,
  `_w`, `_m_s`, `_k`, `_s`, `_i_units`, `_fraction`). Lines <= 100.
- **R3 Results are JSON-safe** (`json.dumps(result, allow_nan=False)`). The top-level result keeps
  status `SCREENING_RESULT_NOT_PLANT_VALIDATED`; the new section carries its own status from a
  fixed vocabulary, `flags` (UPPER_SNAKE) and `limitations` (sentences). Never claim validation,
  probabilities, certified causes, or that a product "will" or "will not" be rejected.
- **R4 Tags travel with numbers.** `FT`, `EX`, `AB`, `VP`, `CIT`, `[from memory]`, `[derived]`,
  `[computed]`, and this brief's `[derived in SPEC24]`, `[D, SPEC24: analyst choice]` go into the
  code comment at the constant or formula, the result's `basis` or `limit_source` entry and the
  documentation sentence. A tag is never upgraded; with two printed tags the weaker is used. A
  source is cited by its id. Do not add a constant, threshold or formula that is not in this
  brief; if one seems missing, stop and report.
- **R5 Opt-in.** Every new case key is optional; `validate_case` normalises an absent key to
  `None` so the `inputs` block of every result gains the key with a null value. The new top-level
  section `setup_check` exists in every v2 result (and v1, as SPEC23 R5): without its input it is
  `band_process.not_supplied('setup_check is null or absent')`. Without the new inputs the
  committed artifacts in `artifacts/band_diagnosis/` change only by added keys; the v1 HTML
  report stays byte-identical; no hypothesis score, standing, rank or leader changes. A package
  that must change an existing value says so in its header and lists every moved path (package 1:
  the generated product guide and possibly named survey paths; package 5: none).
- **R6 Evidence.** No package adds or changes an evidence item, a hypothesis, an observation key
  or a criterion string. Nothing new is read by the tally. The set-up check never feeds the
  shortlist.
- **R7 Register.** Every reduced model, exception, analyst choice and flag gets its row in
  `docs/limitations.md` in the same package (rows by hand in the right area table; new flags in
  `physicroll/limitations.FLAG_REGISTER`; analyst-choice constants tagged so that
  `limitations.ANALYST_CHOICE_PATTERN` catches them, with a part-4 row; then
  `python -m physicroll.limitations --write docs/limitations.md`). New area table "2.14 Set-up
  check" (package 4 creates it). `tests/test_limitations_register.py` must pass.
- **R8 Plain flag sentences.** Every new top-level flag gets one plain sentence in
  `band_plain.FLAGS` (no engine tokens, no word of `band_plain.FORBIDDEN`) in the package that
  introduces it.
- **R9 Gap study.** `docs/simulation-coverage-gaps.md` is not rewritten: a package appends rows to
  section 11 with the status words used there.
- **R10 Docs move with code.** `docs/band-diagnosis.md`: new section 3.14 "Checking a set-up"
  (package 4 creates it, later packages extend it), inputs in 5 / 5.3, report in 12, verification
  in 13, limitations in 14, sources in 15. Numbers quoted in a document are read from a
  regenerated artifact or a test, never typed from this brief.
- **R11 Tests.** `unittest`, `tests/test_<name>.py`; each module under 50 s when run alone on the
  development machine; never `unittest discover` in an agent run. Recomputed values are compared
  through `tests/json_close.first_difference` or `assertAlmostEqual`, never by string equality of
  floats. Process pools use the spawn context. Files are read as UTF-8. Wall-clock budgets in a
  test allow three times the development-machine time.
- **R12 Coders do not commit or push and never touch `docs/dev/`** (package 10 edits only the page
  sources and runs `build.py`; `physicroll/band_app_assets.py` is never edited by hand).
- **R13 (new) Plain wording with units.** Every sentence a plant reader sees names the quantity,
  the value with its unit, the limit with its unit and where the limit comes from. Statuses, never
  a null with two meanings. Nothing reads as a validated result: no "OK", "passes", "safe",
  "will be rejected"; the words are "within the limit", "outside the limit", "the tool has no
  model for this".

### R.2 The twelve lessons of the Phase 0-2 review (SPEC23 R.2, unchanged)

- **L1 No division by a zeroable input.** Every zeroable input is refused (message names the key
  and says why) or handled by a stated branch, and that case is tested.
- **L2 One null, one meaning.** Every search, fit, threshold and comparison returns a `status`
  beside its value. Every sentence built from a result words each status separately; no "n/a",
  "None", "null" or internal array bound reaches a plant reader (test: render every sentence for
  every status and search the text for those tokens).
- **L3 Root-finders verify.** Bracket verified before, residual after, refined value decides; "not
  found in range" is its own status with the side named.
- **L4 Resolution does not change the problem.** Refinement and invariance tests for every solver
  and search.
- **L5 Weighted by size.** Means and norms over unequal cells are weighted by size.
- **L6 Optional sections fail alone.** An error inside an optional section (or inside one pass or
  one perturbed state of it) shows as its own status and never aborts `diagnose`; a supplementary
  estimate never discards the main result.
- **L7 Frames and regimes.** Every reused helper states the frame and unit of each side; no regime
  is assumed; the other one is handled or refused by name.
- **L8 Changes by one helper.** A change between two states is formed in ONE helper with an
  identity test (nothing changed gives exactly zero).
- **L9 Two implementations agree.** Where two exist (fast and full path; per-pass sub-state and a
  user case with that pass as case pass; linear window and re-solved state), a test compares them.
- **L10 No silent clamp.** Refuse with a plain message or report what was done.
- **L11 Cross-platform floats.** `math.fsum` over cells; no rounding-level number inside a string
  (at most 4 significant digits); ties resolved deterministically with a stated tolerance; no wall
  time in a result.
- **L12 Plain reasons; model range.** A quantity outside a model's range gets an "outside the
  model's range" status with the quantity and the bound, not a failed assertion.

### R.3 Five lessons of the Phase 3a review rounds (each package has tests that follow from them)

- **L13 A cross-check tolerance comes from the solver behind it, measured.** Case: the heat-share
  table check was first set to 1e-6 where the iterated roll solution agrees only to about 1e-5,
  and failed on CI. Rule: before writing a tolerance, run the solver twice with its own
  convergence tolerance tightened tenfold (or from two warm starts), take the largest difference
  of the compared quantity, and set the test tolerance to ten times that; state the measurement
  in the test's docstring and in the result's `basis`. Exact equality (`==`) is used only where
  the two sides run the same arithmetic in the same order (and the test says so).
- **L14 Exact for one kind of source: say what happens with another.** Case: the heat-share
  scaling is exact when the bite is the only heat source; with roll heaters (`width_model.roll_ends`
  edge heaters) present it is not, and the first version did not say so. Rule: every helper that
  is exact for one kind of input names in its docstring and in the result's `basis` what happens
  with each other kind the case can carry (refused, approximate with the stated error, or handled),
  and a test covers the other kind.
- **L15 Where a second model takes over, every consumer reads the state that applies; a state
  that did not converge is never replaced.** Case: with a tilt the full-length roll stack takes
  over from the half model; one consumer kept reading the half-model kiss force, and a draft put
  the half-model number in where the full-length state had not converged. Rule: each consumer
  reads the model the section marks as applying (`levels.<level>.full_length` when
  `FULL_LENGTH_ONLY`); a non-converged state reads `NOT_CONVERGED` with its reason, never another
  model's number. In this phase: a per-pass row, a perturbed state and a window read exactly the
  state of their own pass and step.
- **L16 The local test helper runs every band test module.** Case: a new module created in Phase
  3a was missing from `verify_tests.sh` and its failure went unseen until the end-of-phase run.
  Rule: a package that creates a test module adds it to a group of the scratchpad copy of
  `verify_tests.sh` (and lists it in its hand-back so the owner adds it to
  `docs/dev/gap-implementation/verify_tests.sh`); a test in package 4
  (`test_setup_check.test_verify_helper_lists_every_module`) reads the helper and fails when a
  `tests/test_band_*.py`, `tests/test_setup_*.py` or `tests/test_reject_*.py` module is missing.
- **L17 No rounding-level number printed as a value; a picture agrees with its own labels.**
  Cases: the research tables printed elasticities like `+0.000318` that are solver noise; an app
  direction card drew its arrow against its own label. Rule: a change whose size is below the
  measured accuracy (L13) is printed as "no effect at this point (below the model's accuracy)",
  never as a number; every chart, arrow or colour is generated from the same value as its label,
  and a test checks label against drawing for every status.

### R.4 End of every package, in this order

1. The package's own test modules, then `bash <scratchpad>/verify_tests.sh <new modules>` and
   `python scripts/smoke.py`.
2. Regenerate the artifact pairs into a scratch directory (`python -m physicroll.band_cli
   scenarios/band_diagnosis_<name>.json --out <scratch>` for `battery_foil`, `lengthwise_bands`,
   `thin_gauge_chatter`, `bearing_order`, `realistic_header`, `mill_data`, and from package 4 on
   `setup_check`; and `--product-survey --out <scratch>`); copy over `artifacts/band_diagnosis/`
   only after step 3.
3. `python <scratchpad>/verify_additive.py` from the repository root: classify every path. For an
   additive package: zero changed and removed paths except those the package declares. Scores,
   standings, ranks and `leading_hypotheses` equal before and after in all results.
4. `python scripts/check_installed_wheel.py` when the package adds a module or a resource.
5. Register (R7), docs (R10), gap study rows (R9).
6. Hand back (each package's own format, at most 400 words).

### R.5 Shared definitions

- **Route.** The ordered list of passes the check covers: `setup_check.route_labels` (labels of
  `schedule` rows in rolling order) or, when null, the rule of `foil_gauge._pass_chain`: schedule
  rows in order from the first, each starting at the previous row's exit gauge (relative
  tolerance 1e-9), the chain ending at the first row that does not continue; with an empty
  schedule the route is the case pass alone. Rows left out are reported (`route.left_out`).
  The mill-data schedule is not one route (ALT1 and ALT2 restart at 50 um; section 0, item 12).
- **Checked passes.** The route minus a doubled last pass (decision 2). Doubled: the case's
  `material.final_pass_doubled` when entered; else the catalogue's `final_pass_doubled`
  (package 1): `yes` excludes the last row, `no` keeps it, `either` and `inferred_yes` keep it and
  give the doubling-dependent rows the status `NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED` with the
  sentence "Whether the last pass is doubled is not entered; set it under What are you rolling."
- **Case pass in the route.** A route row is the case pass when `band_width.is_case_pass(case,
  row)` holds. Its values come from the main result; every other checked pass from its sub-state
  (package 5) or from the existing per-pass results (package 4).
- **Margin.** For a maximum `margin = limit - value`, a minimum `margin = value - limit`, a
  two-sided window the smaller of the two; `margin_fraction = margin/|limit|` (a zero limit: no
  fraction, `margin_fraction_status: 'LIMIT_IS_ZERO'`, L1). A value carried as estimates (two
  feedback levels; open gap and kiss spring; with and without the damping heuristic; a friction
  slope range) gives `value_range`, `margin_range` and the status rule of package 4.
- **Weakest margin.** Per checked pass and for the route: the row with the smallest
  `margin_fraction` (for a range, its lower end) among rows whose status is `WITHIN_LIMIT`,
  `OUTSIDE_LIMIT` or `DEPENDS_ON_THE_ESTIMATE`; ties by class order of the register. Named in one
  sentence; never a verdict on the pass.
- **Settings (Part B).** The fixed list of package 7.

---

## 0. What the planner measured and found (read before any package)

Development machine: 4 cores, Python 3.12. Times are wall seconds of one process; where two ran
together it is said (add 10 to 30 %).

1. **Run time of one state today.** Full `diagnose` of the mill-data scenario 31.3 s; of the
   lengthwise (sheet) scenario 40.0 s [computed, `t00_profile.py`] (the research's 44 s and 20 s
   were under a four-process test load). Healthy recipe case F1 of the research
   (`p4common.base_case`, thermal sensitivity off): 16.4 s.
2. **Where the time goes** (cProfile, mill-data, 80 s under the profiler) [computed, `t00_mill.out`]:
   width section 67 % (gauge trend 31 %, roll stack 18 % of which the three kiss-onset searches
   9 % and the bending for a flat profile 4 %, thermal events 9 %); bite derivations with
   sensitivities 26 % (mostly inside the per-pass friction section, 15 %); speed-consistent
   chatter scan 6 %; levers 4 %. Sheet scenario (120 s profiled) [`t00_sheet.out`]: Hitchcock bite
   derivations with sensitivities 55 %, gauge trend 25 %, levers 16 %, thermal events 11 %.
3. **Set-up path.** Skipping the diagnosis-only sections (signatures, hypotheses and everything
   built on them, time simulation, forced response, gauge trend, thermal events, per-pass thermal
   sensitivity, next measurements) gives 13.2 s on healthy F1 (from 16.4), 20.3 s on mill-data
   (from 31.3) and 21.3 s on the sheet scenario (from 40.0; both with two processes running).
   Skipping in addition the lever rows, the speed-consistent chatter scan and the kiss-onset
   searches ("lean"): 6.0 to 6.2 s on healthy F1, 12.1 s on mill-data [computed,
   `t01_fastpath.py`].
4. **Identity of the set-up path.** On healthy F1 (mattress and Hitchcock bites) every one of
   21,255 result leaves present in both the full and the set-up path is equal exactly; the lean
   path differs only in the sections it skips [computed, `t02_compare_fast.out`,
   `t02_compare_lean.out`]. The reduced half-space bites warm-start from the nearest stored
   solution (`_BiteCache._nearest_state`, distance 0.25), so their results can depend on the
   order of derivation: package 3 measures that (L13).
5. **Every pass of a five-pass route** (S1 260→135, S2 135→85, S3 85→50, F1 50→30, F2 30→18 um),
   each as the case pass of its own sub-case with an empty schedule, lean path: 10.0, 8.8, 9.9,
   5.5 and 6.2 s, 40.5 s in all [computed, `t03_lean_nolf.out`]. Per pass, pointwise / kernel:
   kiss 0 / 0, 0 / 0, 0 / 0, 54.4 / 61.1, 506.6 / 513.2 kN; bending for a flat low-order profile
   0.7 / 1.2, 38.2 / 38.5, 61.4 / 61.8, 118.1 / 121.3, 302.7 / 305.7 kN per chock; coil winding
   temperature 327.9, 324.7, 330.3, 333.4, 339.2 K. With a process pool of four (spawn) the five
   sub-states take about 12 s; a set-up check of the route is then the main run plus 4 sub-states.
6. **A defect that blocks the per-pass run on sheet passes.** With `width_model.lateral_flow`
   entered (as in the mill-data scenario) and a flat steady profile (healthy header), the kernel
   level of `band_width.lateral_flow_section` returns `peak_ratio_to_unfiltered: None` without a
   `reason`, the sentence builder raises `KeyError: 'reason'` (line 6134), and the WHOLE width
   section reads `FAILED` on S1, S2 and S3 as case pass [computed, `t04_sheetwidth.py`,
   `t05_keyerror.out`]. The committed demos do not hit it. Package 5 fixes it.
7. **The research's sensitivities reproduce on current code** (healthy F1, re-solved states,
   steps 0.02 / 0.05) [computed, `t06_repro.out`]: force against friction +1.609 / +1.609
   (research +1.61); pointwise kiss force against the exit gauge (with the next entry) -11.91 /
   -11.90 (-11.9); strip exit temperature against entry tension -2.334 / -2.334 K per 100 %
   (-2.33). One lean state costs 6.3 s.
8. **The 152 matrix rows** (79 foil, 73 strip; 171 product rows once grouped rows are expanded;
   27 products) [computed, `m01_matrix.py`, `m02_classify.py`]. By what the set-up check does with
   them:

   | treatment | rows | package |
   |---|---|---|
   | an engine result exists for every pass (chatter, herringbone band, softening by strip exit temperature, coil build by the ridge criterion, entered strength against the standard minimum) | 20 | 4 |
   | an engine result exists for the case pass only (profile) | 1 | 4, then 5 |
   | thickness against the tolerance class (new comparison) | 22 | 6 |
   | flatness with a limit in I-units (new comparison; per-pass values from 5) | 5 | 6 |
   | flatness with a limit in another unit (wave height, sag) | 5 | 6 |
   | published limit at the final gauge, no model (pinholes) | 10 | 4 |
   | published reduction window of the route (cube texture, sag, earing, corrosion rate, torn surface) | 8 | 4 |
   | arises in rolling, no model | 40 | 4 |
   | set before or after rolling only | 36 | 4 |
   | arises in the doubled pass | 3 | 4 |
   | no class ("as collector foil", "nothing found") | 2 | 4 |

   By family: battery and electronics 32 rows, packaging and household 47, heat exchanger 18,
   litho 14, other strip 41. Package 4 therefore carries 120 rows, package 6 32. The register
   adds the pass-and-mill classes of P4R Part 6.3 (9) and the shared mark classes with an engine
   result (8) to every product (package 2).
9. **How the catalogue stores per-product facts.** `band_products.Product` holds tolerance,
   flatness and pinhole facts as `Statement`s (sentences with optional sourced `Range` values);
   there is no record type for an acceptance limit, no "how judged", no "where it arises", no
   "doubled" flag beyond `rolled_mode` (`doubled` for 5 products, `either` for 2), and
   `Source.validate` accepts only the prefixes `BF- PK- HX- BG- PT- TM-` (the new `PQF-`, `PQS-`,
   `P4-` ids are refused). The pinhole tables (`PINHOLE_LIMITS`, three standards) live in
   `band_products`; the product-to-standard mapping lives in `recipe_rules` (`BATTERY_STANDARDS`,
   `PACKAGING_STANDARDS`).
10. **The contradicted statements are 15, not 13.** The research folder's pending bullet names 13
    (foil report Part 5 items 1 to 8, strip report items 1, 2, 4, 5, 7). The strip report also
    lists item 3 (closure sheet edge wave under HX-S38) and item 6 (fin alloys 8006 and 7072),
    which the pending bullet leaves out; foil items 9 and 10 are "still true" and "an addition".
    Package 1 corrects 15. Of them, these touch values the product survey reads
    (`band_survey`: `final_gauge_m`, `rolled_mode`, `schedules`, `final_pass`, `tempers[0]`,
    `strength`, `alloys[0]`) [computed, `c01_catalogue.out`]: the wrinkle-wall tempers
    (`tempers[0]` is `H21`), the strip-pack final gauge (20-50 um against IS 16011's 30-40 um), the
    tab-foil gauge (30-100 um against strip of 0.1-0.4 mm), the 8011 closure strength (its sources
    `HX-S38 HX-S39`), the fin alloys (`alloys`, `alloys[0]` stays 8011) and "Rolled: not published"
    (a schedule added there would become the survey pass). Package 1 says which it changes.
11. **Disturbance sizes in the repository's literature.** Two only: cyclic hardness variation of
    2 %, once per decoiler revolution (gap-thermal report C-iv, `LC18`; the report prints EX in
    C-iv and the table and VP in C-iii: VP is used) and foil stock thickness ±5 % along the
    length, ±1 % across (packaging report, Kerth `PK-S1 F`). None for friction, tensions or
    speed. Worked budget of F2 with these [computed, `g01_budget.out`]: hardness 2 % gives 1.83 %
    of gauge on F2 itself and 1.03 % carried from F1, 2.87 % summed (2.11 % root-sum-square) at a
    held screw position with an open gap; 1.77 % (1.36 %) with the stack's kiss stiffness beside
    the strip. Against ±3 %: 96 % or 59 % of the tolerance used; against ±2 % (T/ZZB 1203): 143 %
    or 88 %. The once-per-revolution wavelength at the F2 exit is 45 m, so a weighed piece of
    0.1 m keeps 0.99999 of it.
12. **What the code holds that the owner's brief does not count.** (a) Shape onsets already exist
    per pass: `width.gauge_trend.rows[]` carries the manifest and released onset heights of a
    reference stripe and the trough critical lateral stress for every schedule row; what is case
    pass only is the steady stripe of the actual roll (its height), the lateral stress and the
    coil cooling. (b) The strip exit temperature against the published coil limits is per pass
    already (`thermal_check.strip_exit_temperatures`). (c) Mattress bites carry
    `bite.source == 'supplied'` (`foil_bite.py` line 827): the bite model must be read from the
    flags (`band_width.bite_model_name`), never from `source`. (d) `material.final_pass_doubled`
    already exists as a case input.

---

## Package 1 — Catalogue: acceptance limits and corrections

Header: changes the generated guide `docs/thin-gauge-products.md` (declared). The product-survey
artifact pair changes only at the paths listed under "What changes". No other artifact changes.

### Why
A margin needs a limit per product with its source and read tag. Today the catalogue holds them as
sentences. The two product-requirements reports hold 152 matrix rows of product, reject class,
acceptance limit, where it arises, drivers, read tag and "tool today", and 15 statements of the
catalogue they contradict or qualify (section 0, items 8-10).

### Smallest change that carries limits with source and tag (decision, with the reason)
A new frozen dataclass beside the existing ones, one tuple field on `Product`, three small fields,
and new units; nothing existing is removed, so every existing fact, test and generator path stays.

```python
JUDGED_BY = ('local', 'average', 'by_weight', 'absolute_local', 'absolute_average',
             'visual', 'count_per_area', 'test', 'by_agreement', 'not_stated')
ARISES = ('rolling', 'upstream', 'downstream', 'doubled_pass')
LIMIT_KINDS = ('maximum', 'minimum', 'window', 'two_sided', 'none')

@dataclass(frozen=True)
class RejectLimit:
    reject_class: str          # a class id of reject_register.CLASS_IDS (package 2 holds the list;
                               # package 1 defines the same tuple in band_products as REJECT_CLASS_IDS)
    name: str                  # the report's class name, as printed
    limits: tuple = ()         # Range values (sourced; per class, grade or gauge band in `note`)
    limit_kind: str = 'none'
    judged_by: str = 'not_stated'
    piece_area_m2: float | None = None   # weighed piece, where the standard states it
    measured_as: str = ''      # e.g. 'wave height at 8 N/mm2 over a 1.0 m span' (verbatim unit)
    arises_in: tuple = ()      # subset of ARISES
    arises_note: str = ''      # the report's "arises in" cell, verbatim
    drivers: str = ''          # the report's "driving process values" cell, verbatim
    tool_today: str = ''       # the report's "tool today" cell, verbatim
    sources: tuple = ()
    read_status: str | None = None
    note: str = ''
```

`Product` gains `reject_limits: tuple = ()`, `final_pass_doubled: str = 'not_published'`
(`'yes' | 'no' | 'either' | 'inferred_yes' | 'not_published'`, with `final_pass_doubled_note:
Statement | None`) and `single_stand_scope: Statement | None` (present only for a product the
reports put outside a single-stand four-high screen, with its status word
`'USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE'`). `RejectLimit.validate()` follows `Range.validate`
(units, sources, tag never upgraded through `_check_status`); a `limit_kind` other than `none` needs
at least one `Range`; `by_agreement` needs none and a `note`.

New `DISPLAY` units (SI unit, factor, label): `'I'` (`'I_units'`, 1.0, `'I-units'`); `'mg/m2'`
(`'kg/m^2'`, 1e-6, `'mg/m²'`); `'N/15mm'` (`'N/m'`, 1/0.015, `'N per 15 mm'`); `'N/25mm'` (`'N/m'`,
1/0.025, `'N per 25 mm'`); `'points'` (`'fraction'`, 0.01, `'percentage points'`, clad ratio);
`'MS/m'` (`'S/m'`, 1e6, `'MS/m'`); `'kPa'` exists. A limit printed in a unit not listed here
(g per 25 mm, kg/cm², mil, ksi, in) is converted in the record with `[computed]` and the printed
value in `note` (the reports already give most conversions).

`Source.validate` accepts the prefixes `PQF-`, `PQS-`, `P4-` in addition. Every new source enters
`_SOURCE_LIST` with the report's title, URL list, read tag mapped by the module docstring's rules
(`FT -> full_text`, `EX -> excerpt`, `AB -> abstract_or_snippet`, `VP -> vendor_or_trade_page`,
`CIT -> abstract_or_snippet` with the note "seen only as a citation"), and its `report_tag`
verbatim. The disturbance source of package 6 enters as `TM-LC18` (gap-thermal report; tag VP,
section 0 item 11).

### Data (per product; every value from the matrix row and the product section of its report)
For each of the 152 matrix lines one `RejectLimit` on each product the line names (171 records),
in matrix order. The coder copies every number from the report's product section text (not only
from the matrix cell) and checks the two agree; where they differ the section text holds and the
`note` says so. Grouped rows (household / heavy-duty; the three container foils) give one record
per product. `"as collector foil"` (thick collector foil) gives the collector-foil records with
`note: 'as battery_collector_foil [derived] in the report'` and the product's own vendor values.

Class assignment (`reject_class`, the ids of package 2), by the report's class name:

| report class name contains | id |
|---|---|
| Thickness | `thickness` |
| Flatness, Waves, Waviness | `flatness` |
| Profile, crown | `profile` |
| Pinholes, Holes | `pinholes` |
| Roll holes | `roll_holes` |
| Strength (as rolled, by temper, pre-braze), Elongation | `strength_elongation` |
| Strength after bake, after stoving, bake strength | `strength_after_heating` |
| Softening | `softening_in_coil` |
| Wetting, Wettability, Brush-water, residual oil, oil spots, residues, Surface lubricant | `surface_oil_wettability` |
| Roughness, bright-side roughness, Surface for coating | `surface_roughness` |
| Stripes, colour difference, bright lines, Lustre, broken matt, gloss, Bright spots | `stripes_gloss` (doubled-pass rows: `bright_spots_doubling`) |
| Surface (etch sites), Surface (generic), Splits, slivers, wrinkles, ragged edges, Torn | `surface_marks` (Torn: `torn_surface`) |
| Roll marks, periodic marks, roll grit, Feed marks | `roll_marks` |
| Black streaks, pick-up, rolled-in | `pick_up_rolled_in` |
| Chatter marks | `chatter_marks` |
| Herringbone | `herringbone` |
| Splices | `splices` |
| Slit edge, burr, Slit width, edge register | `slit_edge` |
| Stickiness | `stickiness` |
| Burst | `burst` |
| Dead fold | `dead_fold` |
| Cupping, Erichsen, forming, Deep-draw balance, bends | `forming` |
| Earing | `earing` |
| Clad ratio | `clad_ratio` |
| Sag | `sag` |
| Cube texture | `cube_texture` |
| Corrosion rate | `corrosion_rate` |
| Conductivity, Resistivity | `conductivity` |
| Coating weight and adhesion, Conversion layer, Lacquer adhesion, Heat-seal, Heat seal, peel, Peel and seal | `coating_seal` |
| Coil build | `coil_build` |
| Side camber | `side_camber` |
| Temper for die-cutting | `temper` |
| Core erosion, liquid-film migration | `core_erosion` |
| All classes, Any | no record (the product's register then reads `NO_CLASS_FOUND`) |

`arises_in` from the "Arises in" cell: R / rolling / final pass / last pass / every pass / any pass
-> `rolling`; U / upstream / hot rolling / casting / purity -> `upstream`; D / downstream /
anneal / slitting / finishing line / lacquer / coating / cure -> `downstream`; doubled pass ->
`doubled_pass` (several may hold). The cell is kept verbatim in `arises_note`.

`judged_by` for thickness (decision 3 of the foil report: thickness is judged by weight for foil;
absolute for strip): JIS H 4160 (piece of at least 50 cm², `piece_area_m2 = 0.005`), EN 546-3,
IS 16011, the capacitor works standard -> `by_weight`; "local" -> `local` / `absolute_local`;
"average", "lot average", "coil average" -> `average` / `absolute_average`; percentages are
relative (`Range` in `'%'`), millimetres absolute (`Range` in `'mm'`). Flatness: an I-unit limit
-> `Range` in `'I'` with `measured_as` (`'off-line after tension levelling'`, `'off-line without
levelling'`, `'on-line under strip tension, 95 % of readings'`, `'in the mill (target curve)'`); a
wave height -> `Range` in `'mm'` with `measured_as` verbatim (e.g. `'wave height at 8 N/mm² over
a 1.0 m roll span'`, `'free on a table, waves per metre stated'`).

`final_pass_doubled`: `yes` for blister lidding, household, heavy-duty household, converter,
cigarette liner (catalogue `rolled_mode == 'doubled'`, and foil report finding 5); `inferred_yes`
for pouch foil and cold-form foil (foil report finding 5 and Part 4 item 10: "inferred from
one-side-bright and bright/matt only"); `either` for collector foil, strip-pack foil, dairy
lidding (finding 5); `no` for the products whose `rolled_mode` is `single_sheet` and for every
strip product; `not_published` otherwise. Each with its `final_pass_doubled_note` citing the
finding.

`single_stand_scope`: `can_body_stock` (three-stand tandem [PQS-WIN99 FT]; strip report 1.5 "Outside
a single-stand four-high screen") and `can_end_stock` (four-high then six-high [PQS-MOR13 FT];
strip report 2.5). The coder reads sections 3.5 to 7.5 of the strip report and adds any other
product whose "Model range" paragraph says the same, quoting it; none of the foil products.

New pinhole tables in `PINHOLE_LIMITS` (same structure; `grades` as the standard has them):
IS 16011 guideline 25 / 20 / 10 / 5 per m² at 20 / 25 / 30 / above 40 um [PQF-IS16011 FT] (the
band "above 40 um" with `high_m` the largest gauge the product covers and the band label "above
40 µm"); T/ZZB 1203 none at 15 um and above, at most 5 per m² below, scope 10 to 16 um
[PQF-TZZB1203 FT]. GB/T 22648 (pouch, "secondary summary, self-disclaimed") and YS/T 846 (not
read; producer values) are not tables: they stay `RejectLimit` values with their tags. The
recipe rule's product mapping (`recipe_rules.BATTERY_STANDARDS`, `PACKAGING_STANDARDS`) is NOT
changed (R5: the mill-data and battery-foil pinhole rows would grow); the new tables are
selectable by `recipe_checks.pinhole_standard` and are read by the register (open point O3).

### The 15 corrections (each checked against the report's quoted source text; the catalogue's own fact is kept where the report calls it a qualification, with the report's statement beside it)

| # | report item | catalogue place | correction |
|---|---|---|---|
| 1 | foil 5.1 | collector foil `not_found` (JIS H 4160 alloy list, "memory only") | replace by a sourced `Item`/`Statement`: 1085, 1070, 1050, 1N30, 1100, 3003, 3004, 8021, 8079 in O and H18; ±10 % thickness; no tensile table; no pinhole number [PQF-JIS4160 FT]; the memory-only entry is removed; "EN 546-3 tolerance values and JIS H 4160 content" reduced to "EN 546-3 tolerance values" |
| 2 | foil 5.2 | heavy-duty household `not_found` (EN 546-4 burst and stickiness) | stickiness at most 2 m hanging length; no burst value in the standard, which says no test standard exists [PQF-EN5464 EX] |
| 3 | foil 5.3 | low-voltage anode `disagreements` | the 0.015-0.080 mm reading is the cathode row; three copies print 0.050-0.150 mm [BF-S36, PQF-GB3615 EX; derived]; `final_gauge_m` (BF-S37) unchanged |
| 4 | foil 5.4 | wrinkle-wall tempers H21, H22, H24 | a `caveats` statement: EN 546-2 Table 2 has no H21 column and gives 8006 values for O and H24 only [PQF-EN5462 EX]; the temper list and its order are kept (a vendor statement, qualified), so `tempers[0]` and the survey stay |
| 5 | foil 5.5 | household 8006-O "80-140 MPa" in the alloy notes | 80-135 MPa (6-10 um) and 85-140 MPa (10-25 um) [PQF-EN5462 EX]; the summary-table value 85-140 stays |
| 6 | foil 5.6 | blister lidding pinholes | add the IS 16011 guideline 25 / 20 / 10 per m² at 20 / 25 / 30 um [PQF-IS16011 FT] beside the vendor values, and a `disagreements` statement |
| 7 | foil 5.7 | strip-pack final gauge 20-50 um | a `caveats` statement: IS 16011 defines strip-pack foil as 30-40 um and blister foil as 20-25 um [PQF-IS16011 FT]; `final_gauge_m` kept (default of O4) |
| 8 | foil 5.8 | tab foil final gauge 30-100 um | a statement: a process patent treats tab material as strip of 0.1-0.4 mm (0.100-0.150 digital, 0.3-0.4 power) [PQF-TAB22 EX]; both exist; `final_gauge_m` kept (O4) |
| 9 | strip 1 | closure alloy table and 8011 H14/H16 130-165 MPa sourced to HX-S38, HX-S39 | the 8011 rows re-sourced to YS/T 91-2020 and GB/T 40319-2021 [PQS-YS91 EX; PQS-GB40319 EX]; HX-S38's closure list (3105-H19, 3105-H25, 5352-H26) stated |
| 10 | strip 2 | can body "Earing ≤4 % [HX-S38]" | the statement says it is one producer's limit in its own free-draw test; add ≤3 % [PQS-GB40319 EX] and the two-sided 0.5-3 % of can makers [PQS-HUM04 FT] |
| 11 | strip 3 | can end "Edge wave ≤3.2 mm [HX-S38]" listed for can end only | the same 0.125 in limit with a 1 % buckle height to length ratio added for closure sheet (and food end stock in the text) [HX-S38] |
| 12 | strip 4 | "What was not found": clad-ratio tolerances, a brazing-sheet schedule, I-unit specifications for litho or fin | clad ratio JIS Z 3263 Table 10 [PQS-JISZ3263 FT]; one six-pass schedule [PQS-KRO24 FT] as a statement (not a `PassSchedule`, O4); CTP litho ≤6 I [PQS-GB32183 EX]; fin stock still vendor only |
| 13 | strip 5 | can body and can end "Rolled: not published" | statements: can body on a three-stand tandem [PQS-WIN99 FT]; can end on a single-stand four-high then six-high [PQS-MOR13 FT]; `rolled_mode` and `schedules` unchanged (a schedule would become the survey pass, O4) |
| 14 | strip 6 | HVAC fin alloys (vendors: 8006, no 7072) | add 7072 and a statement that the 2015 standard removed 8006 and added 7072 [PQS-YS951 EX, foreword]; 8006 kept (vendor use); `alloys[0]` unchanged |
| 15 | strip 7 | litho final-pass roll Ra 0.07-0.18 um [HX-S34] against 0.2-0.5 um [P4-PIT] | a `disagreements` statement carrying both; neither changed |

The research folder's pending bullet ("Pending: found by the product-requirements research") is
replaced by a done bullet listing the 15 with this package's guide sections; the two items the
bullet left out (11 and 14) are named.

### Generator and guide
`render_reference_markdown` gains, per product, a table "What the product is rejected on" (class,
limit with unit, how judged, where it arises, read tag and sources, the report's "tool today"),
the doubled-pass line and the single-stand line; the general part gains the two new pinhole
tables. `python -m physicroll.band_products --write` (or the generator's command) regenerates
`docs/thin-gauge-products.md`; `--check` passes.

### What changes
`physicroll/band_products.py`; `docs/thin-gauge-products.md` (generated); the product-survey pair
only at: the closure row's flow-stress basis sources and weakest read status (correction 9), if
`verify_additive.py` shows them; nothing else (corrections 4, 7, 8, 13, 14 keep every value the
survey reads, by construction). The coder lists every changed survey path in the hand-back; any
other changed path is a defect of this package.

### Tests (`tests/test_band_products.py` new class; `tests/test_reject_limits.py` new, under 30 s, no engine)
- Every product has `reject_limits`; 171 records in all; per product the count equals the count
  of the two matrices' lines naming it (the test parses both reports' matrices with the rule of
  `s40/p4a/m01_matrix.py`: table after the heading, grouped rows expanded).
- Every record's `reject_class` is in `REJECT_CLASS_IDS`; every `Range` validates; no tag upgraded
  (a record citing a VP source cannot carry `excerpt`); `by_agreement` records carry no `Range`.
- Ten spot values against the report text (one per family and the two pinhole tables), e.g.
  T/ZZB 1203 ±2 % and ±1.0 g/m², GB/T 40319 ±0.005 mm local and ±0.003 mm average, GB/T 32183
  ≤6 I, JIS Z 3263 clad ±1 point at 5-6 %, IS 16011 25 per m² at 20 um.
- `final_pass_doubled` values as listed; `single_stand_scope` on the two can products.
- Each of the 15 corrections: the new statement exists with its source; the removed memory-only
  entry is gone; the kept values are unchanged (`final_gauge_m` of strip-pack and tab foil,
  `tempers[0]` of wrinkle wall, `alloys[0]` of HVAC fin).
- `Source.validate` accepts `PQF-`, `PQS-`, `P4-`; refuses another prefix.
- Generated guide equals the file (`--check`); JSON-safe `catalogue_dict()`.

### Documentation
Guide 3.1 and 3.10 (one paragraph each: the catalogue now carries acceptance limits; which survey
path moved); register area 2.11 rows: L-DATA-xx "acceptance limits are literature values, many
`by agreement` or vendor-level", "thickness judged by weight in foil standards, absolute in strip
standards"; gap study section 11: a row `TEXT_CORRECTED` for the 15 corrections.

### Do not
- Do not change a number of an existing fact except through the corrections above.
- Do not add a `PassSchedule` (it would become a survey pass).
- Do not change `recipe_rules` mappings.

### Hand back
Records per product; the 15 corrections with the guide line each landed in; survey paths changed;
test timings.

---

## Package 2 — Reject register (`physicroll/reject_register.py`)

Header: additive; no result changes (the module is read by packages 4-10 and the limitations
register).

### Why
One list per product of the classes the table shows, with the engine result that gives the value,
so that the table, the report, the app and `docs/limitations.md` cannot disagree.

### Content
```python
CLASS_IDS = (...)    # the ids of package 1 plus the shared ones below; band_products imports it
GROUPS = ('product', 'pass_and_mill', 'marks')
SCOPES_TODAY = ('every_pass', 'case_pass_only', 'final_pass', 'route', 'none')
TREATMENTS = ('EXIST_EVERY', 'EXIST_CASE', 'NEW_GAUGE', 'NEW_FLAT_I', 'FLAT_OTHER',
              'RULE_LIMIT', 'ROUTE_WINDOW', 'NO_MODEL', 'OUTSIDE', 'DOUBLED')
ROW_STATUSES = (...) # package 4's vocabulary, defined here

@dataclass(frozen=True)
class RegisterClass:
    id: str; name: str; group: str
    engine_paths: tuple      # result paths that give the value (dotted; '<level>' and '[]' allowed)
    scope_today: str
    scope_after_phase: str   # 'every_pass' where package 5 extends it
    limit_from: str          # 'catalogue' | 'mill_limits' | 'entered' | 'published_rule' | 'none'
    register_rows: tuple     # L-ids of docs/limitations.md
    plain_name: str          # what the app and report print

def register(product_id, case=None) -> list[dict]
    # per class of the product: id, name, plain_name, group, treatment, limits (the RejectLimit
    # records), arises_in, engine_paths, scope_today, statuses allowed
```

Shared classes on every product:
- `pass_and_mill` (P4R Part 6.3): `mill_force`, `mill_torque`, `mill_power`, `mill_speed`,
  `reel_tension_entry`, `reel_tension_exit` (from `mill_limits.passes[].checks`, every pass);
  `bending_range` (`mill_limits.case_wide` bending row; case pass, every pass from 5);
  `roll_kiss` (`width.roll_stack.levels.<level>.base.kiss_force_n`, `kiss_onset.bending`; case
  pass, every pass from 5); `edge_tension` (`levels.<level>.edge_tension`); `fire`
  (`thermal_check.fire_limits`, every pass); `model_domain` (`bite_error`,
  `schedule_sweep.rows[].bite_credibility`, every pass: marks a pass doubtful, decision 7);
  `off_gauge_speed_change` (`foil_gauge_control.speed`, `gauge_control.speed_change_gauge_shift`;
  case pass; package 6 budget); `telescoping` and `threading_wrinkle_break` (no model).
- `marks` (P4R Part 6.2 classes with an engine result): `chatter_marks` (`schedule_sweep.rows[]`
  critical speeds with and without the damping heuristic; every pass), `herringbone`
  (`screens.herringbone` thresholds applied to each pass's reduction; every pass), `skidding`
  (`mill_limits.passes[].forward_slip_fraction`, `screens.forward_slip`), `heat_stripes`
  (`width.shape.steady`, `width.thermal_steady.stripes`; case pass, every pass from 5),
  `troughs_creases` (`width.troughs`; `gauge_trend.rows[].trough_critical_lateral_stress_pa`),
  `coil_ridges` (`gauge_trend.rows[].critical_ridge_height_m`), `coil_locked_gauge_marks`
  (`foil_gauge_control.reels`), `profile_flatness_mismatch` (`levels.<level>.base.low_order`,
  `bending_for_flat_low_order`). The other 6.2 classes appear only when the product's catalogue
  names them (`named_defects`, `RejectLimit`), with treatment `NO_MODEL`.
A product class that is also shared (e.g. `chatter_marks` of litho) is one row: the product's limit
with the shared engine path.

Treatment of a product record (the rule of `s40/p4a/m02_classify.py`, written as data): thickness
-> `NEW_GAUGE`; flatness with an `'I'` range -> `NEW_FLAT_I`, else `FLAT_OTHER`; profile ->
`EXIST_CASE`; pinholes -> `RULE_LIMIT`; chatter, herringbone, softening, coil build, strength with
"per pass"/"input check" today -> `EXIST_EVERY`; cube texture, sag, torn surface, earing, corrosion
rate -> `ROUTE_WINDOW`; a doubled-pass-only class -> `DOUBLED`; `arises_in` without `rolling`
-> `OUTSIDE`; else `NO_MODEL`. The counts of section 0 item 8 are a test.

### Tests (`tests/test_reject_register.py`, no engine, under 20 s)
- Every class named by the catalogue (`RejectLimit.reject_class`, every `named_defects` name
  mapped through a `DEFECT_CLASS` table in this module) is in the register of its product; the
  test fails when one is missing (the owner's "single source" test).
- Treatment counts per family equal section 0 item 8 (32 / 47 / 18 / 14 / 41 lines).
- Every `engine_paths` entry resolves in the committed mill-data result (with `<level>` and `[]`
  expanded) or is listed in `PATHS_FROM_LATER_PACKAGES` with the package number.
- Every class has at least one register row id that exists in `docs/limitations.md`.
- `register()` for all 27 products is JSON-safe and deterministic (same order twice).

### Documentation
The guide is not touched here (package 4 creates 3.14; it lists the shared classes and points to
the products guide for the product classes). `docs/limitations.md`:
a generated block `reject-classes` (in `limitations.BLOCKS`) listing per class id its engine path,
scope and register rows (`python -m physicroll.limitations --write`).

### Hand back
Classes, counts per family, the paths still waiting for packages 5 and 6.

---

## Package 3 — Set-up path through the engine

Header: additive; the default path is byte-identical.

### Why
Measured (section 0, items 1-4): a full state costs 16 to 40 s; a five-pass table needs five
states and Part B about 50 to 80 per pass. The diagnosis-only sections feed no quantity of the
table. Moved before packages 4 and 5 because they multiply states and the identity test must exist
before a consumer relies on it.

### Design
`band_diagnosis.diagnose(case, *, path='diagnosis')`; `path='setup'` skips, and reports as
`bp.not_supplied('not computed on the set-up path')` (or, for `hypotheses`, an empty list and
`leading_hypotheses: []` with `hypotheses_status: 'NOT_COMPUTED_SETUP_PATH'`):
`signatures` (the catalogue and law built empty, as `t01_fastpath.py`), `hypotheses`,
`leading_hypotheses`, `family_summary`, `strip_map`, `recommended_next_measurements`,
`time_simulation`, `forced_response`, `width.gauge_trend`, `width.thermal_events`,
`width.flatness_control`, `width.zone_step_test`, the per-pass extension of
`width.thermal_sensitivity` (`band_thermal.attach_per_pass`), `band_sensors.name_gauge_hypotheses`.
A second option `lean=True` (used only for sub-states, packages 5 and 7) also skips `levers`,
`chatter.speed_consistent` and the kiss-onset searches by added camber and by strip width (the
onset by bending stays: package 5 needs it). Every skipped key carries the same not-supplied
reason; `result['path'] = 'setup'` or `'setup_lean'` (key only then). `bite_derivations` is
reported but not compared (it counts derivations).

Run-time targets (development machine, one process): set-up path no slower than 0.7 of the full
path on the mill-data scenario (measured 0.65); a lean state of a foil pass at most 8 s, of a sheet
pass at most 12 s (measured 5.5-6.3 and 8.8-10.0 s).

### Tests (`tests/test_band_setup_path.py`, under 50 s: one coarse battery-foil case with the numerics of `tests/test_band_v2_sections.py`, full and set-up)
- Identity (L9): every leaf present in both results is equal exactly (the same arithmetic in the
  same order; L13 allows `==` here); the skipped keys carry the reason.
- Half-space case (`bite_model: 'half_space'`, the coarse fixture of
  `tests/test_band_halfspace.py`): leaves compared with a tolerance measured as L13 requires (run
  both paths, take the largest relative difference over the bite outputs, set ten times that; the
  planner expects exact equality because the set-up path derives the same bites in the same order;
  if a difference appears the derivation order differs and that is a defect to fix, not a
  tolerance to widen).
- Lean: the leaves it keeps are equal to the full path's; the onset by bending is present.
- Default path unchanged: the six committed results regenerate identically (R.4 step 3).

### Documentation
Guide 4 (one paragraph "the set-up path"), 13 (the identity test); register area 2.14 row
L-SET-01 "the set-up path leaves out the diagnosis"; gap study row `BUILT` for P4R package 2's
"light path".

### Do not
- No change of any computed number; no cache shared between calls.

### Hand back
Times measured against the targets; the identity counts.

---

## Package 4 — The table for what exists

Header: additive. New scenario and artifact pair (A1 of SPEC23 holds: no existing scenario gains
the input).

### Why
Part A for the 120 rows that existing results already cover (section 0, item 8), with honest rows
for the rest, per pass where the engine has it and for the case pass otherwise.

### Input `setup_check` (new top-level v2 section, in `band_diagnosis.V2_SECTIONS`; validated by `physicroll/setup_check.py`; strict keys; messages "setup_check.<key> must be ...")

| key | rule | meaning |
|---|---|---|
| `product` | null or a catalogue id | null = `material.product`; both null: refused ("setup_check needs a product: set material.product or setup_check.product") |
| `route_labels` | null or 1-12 distinct schedule labels | rolling order; consecutive rows must chain (entry of the next = exit of this, relative 1e-9), refused naming both labels otherwise; null = the rule of R.5 |
| `targets` | null or object (package 6 defines its keys; package 4 accepts `{}` and `provenance`) | overrides of the catalogue's targets |
| `disturbances` | null or object (package 6) | |
| `per_pass` | `'all'` (default) or `'case_pass_only'` | package 5 |
| `sensitivity` | null or object (package 7) | Part B |
| `provenance` | nonempty text | required |

Defaults applied by validation; the normalised section appears in `inputs`.

### Result `setup_check` (every result; `not_supplied` without the input; v1 too)

```
status: 'SET_UP_CHECK_SCREENING_NOT_A_VERDICT'
product: {id, name, family, chosen_from: 'setup_check.product' | 'material.product'}
product_scope: {status: 'SINGLE_STAND_SCREEN' | 'USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE',
                sentence, sources}
route: {labels, left_out, case_pass_label (or null with case_pass_status
        'CASE_PASS_NOT_IN_ROUTE'), last_pass_doubled: 'yes' | 'no' | 'not_known',
        checked_labels, rule}
passes: [{label, row_index, is_case_pass, model_range: {status, reasons}, rows: [ROW], weakest}]
route_rows: [ROW]          # route-wide: pinholes at the final gauge, route windows, coil, strength
weakest: {label, class_id, margin_fraction, sentence}
not_modelled: {no_model: [class ids], set_before_or_after_rolling: [...], doubled_pass: [...]}
basis, flags, limitations
ROW = {class_id, name, plain_name, group, treatment, scope ('this_pass' | 'case_pass_only' |
       'final_pass' | 'route'), value, value_unit, estimates ([{name, value}] or null),
       limit, limit_kind, limit_unit, limit_source {standard, sources, read_tag, note},
       margin, margin_fraction, margin_range, status, sentence, arises_in, engine_path}
```

Row statuses (`reject_register.ROW_STATUSES`; each has its sentence template, L2):

| status | when | sentence (template; numbers 4 significant digits, units always) |
|---|---|---|
| `WITHIN_LIMIT` | one value, margin >= 0 | "{plain_name} on {label}: {value} against {limit_kind word} {limit} ({standard} [{tag}]); margin {margin} ({pct} % of the limit)." |
| `OUTSIDE_LIMIT` | one value, margin < 0 | "... is outside the limit {limit} by {abs margin} ({pct} %)." |
| `WITHIN_FOR_EVERY_ESTIMATE` / `OUTSIDE_FOR_EVERY_ESTIMATE` | estimates on one side | "... between {lo} and {hi} ({what the estimates are}); within / outside the limit for each." |
| `DEPENDS_ON_THE_ESTIMATE` | estimates straddle the limit | "... between {lo} and {hi}, depending on {what}, which nobody has measured for this case; the limit {limit} lies between them." |
| `NO_PUBLISHED_LIMIT` | value, no number in any source | "... {value}; no published limit was found for this product." |
| `LIMIT_ONLY_NO_MODEL` | pinholes | "... the limit at {gauge} is {limit} ({standard} [{tag}]); the tool does not predict {plain_name}." |
| `INFORMATION_ONLY` | route window | "... the route's {quantity} is {value}; a source reports {window} ({source} [{tag}]); this is a published window, not an acceptance limit." |
| `NO_MODEL` | arises in rolling, no model | "{plain_name}: arises in rolling; the tool has no model for it. The limit is {limit or 'by agreement'} ({source})." |
| `SET_BEFORE_OR_AFTER_ROLLING` | treatment OUTSIDE | "{plain_name}: set {where, from arises_note} ; the tool cannot say whether this set-up meets {limit}." |
| `ARISES_IN_DOUBLED_PASS_NOT_MODELLED` | treatment DOUBLED, or a class of a doubled last pass | "{plain_name}: arises in the doubled last pass, which the tool does not model; the passes before it are checked." |
| `NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED` | R.5 | as R.5 |
| `LIMIT_NOT_ENTERED` | a mill-limit class without the entered limit | "{plain_name} on {label}: {value}; no limit entered, so it is not checked." |
| `CASE_PASS_ONLY` | an EXIST_CASE class on a non-case pass before package 5, or with `per_pass: 'case_pass_only'` | "{plain_name}: computed for the case pass {case label} only." |
| `NOT_ASSESSABLE` | the engine section is absent or failed | "{plain_name} on {label}: not assessable: {plain reason}." |
| `WAITING_FOR_PACKAGE_6` | NEW_GAUGE, NEW_FLAT_I, FLAT_OTHER before package 6 (removed by it) | internal; never shipped in a release (test in package 6) |

Status rule for estimates: all estimates within -> `WITHIN_FOR_EVERY_ESTIMATE`, all outside ->
`OUTSIDE_FOR_EVERY_ESTIMATE`, else `DEPENDS_ON_THE_ESTIMATE`; equality is within (deterministic
tie, L11, as `mill_limits`); a published maximum uses `band_products.exceeds_published_maximum`.

Filling (one helper per class family, each reading the register's `engine_paths`):
- mill limits: copy `mill_limits.passes[i].checks` margins (statuses mapped: `WITHIN_DECLARED_LIMIT`
  -> `WITHIN_LIMIT`, `OUTSIDE_DECLARED_LIMIT` and `BELOW_DECLARED_MINIMUM` -> `OUTSIDE_LIMIT`,
  `NOT_EVALUATED_LIMIT_NOT_ENTERED` -> `LIMIT_NOT_ENTERED`, others -> `NOT_ASSESSABLE` with the
  row's reason). Without `mill_limits` the six rows read `LIMIT_NOT_ENTERED` with "no mill data
  sheet entered".
- chatter: per pass `schedule_sweep.rows[]` critical exit speed with and without the damping
  heuristic as two estimates against the pass's exit speed (limit = the critical speed, margin =
  critical - operating, `margin_fraction` over the critical speed); "none in the scan" is its own
  value status (`NO_CRITICAL_SPEED_IN_SCAN`, sentence "no critical speed up to {scan top} m/s").
- herringbone: `screens.herringbone` bands 0.40 / 0.45 applied to each pass's reduction (the screen's
  constants, imported, not copied); value = reduction, limit = 0.40 (`risk_level` words kept);
  basis "the bands are for hard Al-Mg alloys" (L-... of the screen).
- skidding: forward slip per pass against the screen's threshold.
- softening: `thermal_check.strip_exit_temperatures` per pass against its published limit (the
  product's coil limits when `battery_coil_limits_apply`; otherwise `NO_PUBLISHED_LIMIT` with the
  value) and, route-wide, `recipe_checks.softening`.
- strength: route-wide `material_selection.comparison` (entered flow stress of the final checked
  pass against the standard minimum; sentence says "a check of the entered value, not a computed
  strength").
- fire: per pass `thermal_check.fire_limits`.
- model domain: per pass `bite_error` / `bite_credibility` -> `passes[].model_range.status`
  `INSIDE_MODEL_RANGE` or `OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL` (decision 7: the pass is marked,
  nothing is blocked); every row of a doubtful pass carries `doubtful: true` and its sentence ends
  "(the roll-gap model is outside its range on this pass)".
- pinholes: route-wide, from the register's tables at the final checked gauge (the recipe rule's
  lookup function, called with the product's tables).
- route windows: route-wide `INFORMATION_ONLY` rows: total cold reduction of the checked route
  (the route's first entry over the last checked exit) for earing, corrosion rate; last-pass
  reduction for cube texture and sag; first and second pass reduction for torn surface.
- EXIST_CASE classes (profile, roll kiss, bending range, edge tension, heat stripes, troughs,
  profile/flatness mismatch, coil cooling): the case pass's value from the main result; the other
  passes `CASE_PASS_ONLY` (package 5 replaces).
- product scope: `USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE` puts the sentence "Can body stock is
  usually rolled on a tandem mill [PQS-WIN99 FT]; the tool screens one stand at a time and does not
  model the coupling between stands. The table below is for the passes as entered." first in the
  section's `sentences` and in every report and app view; flag
  `PRODUCT_USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE`. The check runs (decision 8: marked, not silent).

`diagnose` calls `setup_check.section(eff, result)` after `recipe_checks` (it reads only result
sections; no evidence). L6: an error is `bp.failed('setup_check', exc)`; an error in one row is that
row's `NOT_ASSESSABLE`.

Flags (top level, `band_plain.FLAGS`): `SET_UP_CHECKED` ("The set-up was checked against the
product's published limits, pass by pass."), `SET_UP_OUTSIDE_A_LIMIT` ("On at least one pass a
value is outside a published or entered limit."), `SET_UP_DEPENDS_ON_UNKNOWN_ESTIMATE`,
`PASS_OUTSIDE_MODEL_RANGE_DOUBTFUL`, `PRODUCT_USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE`,
`LAST_PASS_DOUBLED_NOT_CHECKED`.

### Demo
New scenario `scenarios/band_diagnosis_setup_check.json`: the mill-data scenario with the planted
faults removed as `s40/p4a/p4common.base_case` does (nozzle levels 1, no events, no strip
temperature scan, no band observations), the route S1, S2, S3, F1, F2 (`route_labels`), the case
pass F2, `width_model.coil_thermal` and `foil_gauge_control` as in `p4common` (assumed, said in its
notes), and `setup_check: {"provenance": "synthetic demonstration ..."}`. Artifact pair
`artifacts/band_diagnosis/setup-check-demo.*` by the same command; added to every list of demo
artifacts (tests such as `tests/test_band_demo_no_failures.py`, the README table, the guide, the
app's worked examples in package 10).

### Report
`band_report.py` block "Set-up check: what the product is rejected on" (A6 of SPEC23): one table
per checked pass (classes as rows; value, limit, source, margin, status in words), the route rows,
the weakest-margin sentence, the not-modelled lists collapsed; render test for every status.

### Tests (`tests/test_setup_check.py`, under 50 s: one coarse run of a small fixture with two foil passes and one sheet pass; register-level checks for all 27 products without the engine)
- Validation messages (product missing, unknown product, a label not in the schedule, a broken
  chain, duplicate labels, empty provenance).
- Route rule: null labels on the mill-data schedule give S1..F2 with ALT1, ALT2 left out.
- Every status sentence rendered for a hand row; no "n/a", "None", "null" (L2).
- Estimates: the three status words on hand values, ties within.
- A doubled last pass (household foil fixture): the last row excluded, every doubling class
  `ARISES_IN_DOUBLED_PASS_NOT_MODELLED`; `either` gives `NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED`.
- Can body stock: `USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE` first sentence; the check still runs.
- A pass without a bite: `OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL`, rows still present, nothing raised.
- For each of the 27 products the row list (register level) has every register class once.
- Without the input: `not_supplied`; with it, every key outside `setup_check`, `inputs` and `flags`
  equal to the run without (hypotheses identical).
- `test_verify_helper_lists_every_module` (L16).
- JSON-safe; v1 result carries the not-supplied entry, its HTML byte-identical.

### Documentation
Guide 3.14 "Checking a set-up" (what the table is, the statuses, the demo table read from the
regenerated artifact, "a margin from a screening model, not a verdict"), 5 / 5.3 (the input), 12
(the block), 13, 14; register area 2.14 (L-SET-02 "the table compares model values with
literature limits; neither is a plant measurement", L-SET-03 "classes set before or after
rolling are listed, not assessed", L-SET-04 "the doubled pass is not checked"); template
`"setup_check": null`; gap study rows `BUILT` (P4R package 4, the table for what exists).

### Hand back
The demo's table for F2 and the weakest margins per pass; status counts; timings.

---

## Package 5 — Every pass, not just one

Header: additive; one defect fixed (no committed artifact moves: verify).

### Why
Seventeen reject classes exist for the case pass only (P4R 6.4). Measured (section 0, item 5):
each pass as its own case pass on the lean path costs 5.5 to 10 s.

### Design
For every checked pass that is not the case pass, `setup_check` builds a sub-case: the case with
`pass` replaced by that schedule row's values (the keys of `band_width.CASE_PASS_KEYS`; width and
roll radius from the case pass), `schedule: []`, `setup_check: None`, everything else unchanged, and
runs `diagnose(sub, path='setup', lean=True)`. From it the classes of scope `case_pass_only` are
read: roll stack per level (base kiss force, kiss length, crown, edge drop, low order, bending for a
flat low-order profile against the bending range, kiss onset by bending, edge tension), thermal
steady (thermal crown, stripes, their in-mill and after-release states), coil cooling
(`width.coil_temperature`, the pass's own exit temperature as winding temperature; the coil radii
of `width_model.coil` for every pass, said in the basis), troughs (lateral stress against the
pass's critical stress). The case pass itself reads the main result. L15: each row reads its own
sub-state; a non-converged or failed sub-state gives its rows `NOT_ASSESSABLE` with the plain
reason, never the case pass's numbers.

Run: `concurrent.futures.ProcessPoolExecutor` with the spawn context, `workers = min(4,
os.cpu_count())` (`setup_check.per_pass_workers`, an input of package 7's object reused: 1 to 8);
results ordered by route position; `workers: 1` gives identical results (test). Target: the
five-pass demo's sub-states within 20 s with four workers, 60 s with one (measured 40.5 s
sequential).

Result `setup_check.per_pass_engine` (per label: `status` `COMPUTED` / `FAILED` / `CASE_PASS`,
`path: 'setup_lean'`, the values read, `reason`); the rows of package 4 now carry the values with
`scope: 'this_pass'`.

### The defect (section 0, item 6)
`band_width.lateral_flow_section`: when `_lf_level` returns `peak_ratio_to_unfiltered: None` because
the unfiltered peak is zero, the kernel entry gets `status: 'NOT_DEFINED'` and `reason: 'the
steady profile is flat at this level, so there is no band to filter'`, and the sentence words that
case; `lateral_flow_section` is called inside its own `try` in `width_section` (L6) so that an
error there reads `shape.lateral_flow: FAILED` and never fails the width section.

### Tests (`tests/test_setup_check_passes.py`, under 50 s: two-pass foil fixture with the coarse stack numerics 0.04 / 0.02 / 0.02 and one sheet pass)
- Identity (L9): the sub-state row of pass k equals the case-pass value of a run whose case pass is
  pass k (same path, exact).
- `workers: 1` and `workers: 2` give the same result (exact).
- A sub-state that fails (fixture: a roll-stack input that cannot converge on one pass) gives that
  pass's rows `NOT_ASSESSABLE` and leaves the others.
- The lateral-flow fixture (flat steady profile, `lateral_flow` entered): width section not
  failed; kernel entry `NOT_DEFINED` with the reason.
- Wall-clock budget: sub-states of the fixture under three times the measured time.

### Documentation
Guide 3.14 (every pass; the coil radii assumption; run time), 7 (the lateral-flow fix); register
L-SET-05 "every pass uses the case's mill, header and coil geometry"; L-SHAPE row of the lateral
flow amended; gap study row `BUILT` (P4R package 4 "every pass").

### Hand back
Per-pass values of the demo beside section 0 item 5; timings with 1 and 4 workers.

---

## Package 6 — Product targets and the missing comparisons

Header: additive; the demo pair regenerated with the new blocks.

### Why
Thickness, flatness and the product-specific limits have values or parts in the engine but no
comparison with the product's tolerance (P4R 6.1 "No tolerance check"; 32 matrix rows).

### Target record (`setup_check.targets`, output `setup_check.targets_used`)
From the catalogue's `RejectLimit` records of the product, confirmed or overridden:

| input key | rule | meaning |
|---|---|---|
| `thickness_tolerance` | null or `{kind: 'relative'|'absolute', plus_minus: > 0 (fraction or m), judged_by: one of JUDGED_BY, piece_area_m2: > 0 or null, provenance}` | overrides the catalogue's class |
| `thickness_class` | null or the name of one of the product's tolerance classes (e.g. `'ultra_high'`, `'local'`, `'T/ZZB 1203'`) | picks one catalogue class; null = every class is a row |
| `flatness_limit` | null or `{value_i_units: > 0, measured_as: 'in_mill' | 'on_line_under_tension' | 'off_line_unlevelled', provenance}` | |
| `pinhole_standard`, `pinhole_grade` | as `recipe_checks` | |
| `weighed_piece_length_m` | null or > 0 | the length of the weighed piece along the strip |
| `confirmed` | bool, default false | the user confirmed the catalogue targets (the app's "these are my targets") |

`targets_used[]`: class, value, unit, judged_by, `origin` (`'catalogue'`, `'catalogue_confirmed'`,
`'entered'`), sources and tag (entered: "entered by the user, not verified").

### Gauge-tolerance budget (`setup_check.gauge_tolerance`, per checked pass)
Inputs `setup_check.disturbances` (every key null or in (0, 0.5]): `entry_thickness_fraction`,
`flow_stress_fraction`, `friction_fraction`, `entry_tension_fraction`, `exit_tension_fraction`,
`exit_speed_fraction`, and `stock_thickness_fraction` (the first pass's entry). Defaults where the
repository's literature gives a typical size: `flow_stress_fraction` 0.02 (cyclic, once per
decoiler revolution [TM-LC18 VP]); `stock_thickness_fraction` 0.05 along the length [PK-S1 F]
(foil stock; for a strip product the default is null, the source is foil). Every other default is
null and its row reads `NOT_ASSESSED_NEEDS_YOUR_VALUE`: "{disturbance}: not assessed: needs your
value (no typical size is published in the tool's sources)".

Per pass `k`, per gap mode the case uses (`foil_gauge_control.gap_mode`; without the section,
position control with the stand's mill modulus, said in the basis):
- elasticities `e_x = (x/h) dh/dx` from `foil_gauge.gauge_sensitivities(forces_k, modulus,
  kiss)` with the pass's own bite derivatives (`BiteResponse` of pass k, which the schedule sweep
  already derives), for two estimates: open gap (`kiss = 0`, what the engine uses) and kiss spring
  (`kiss` = the pass's pointwise kiss stiffness from package 5, when the rolls touch; the kernel
  value beside it). [form: SPEC19 package 13; values agree with re-solved states to the third digit,
  P4R 3.4 "Gauge at constant gap"]
- the entry-gauge disturbance of pass k is the exit variation of pass k-1 (its own budget, summed
  as below), the first pass's is `stock_thickness_fraction` [derived in SPEC24: the pass chain of
  `foil_gauge._pass_chain`];
- contribution `c_x = |e_x| * d_x`; `sum = fsum(c_x)` ("if every disturbance acts at once in the
  worst direction") and `rss = sqrt(fsum(c_x^2))` ("if they are independent") [D, SPEC24: analyst
  choice of the two combinations]; the status uses `sum`, `rss` is printed beside (O8);
- periodic disturbances judged by weight: a disturbance with wavelength `lambda` at the pass exit
  (once per decoiler revolution: `lambda = pi * D_entry_coil * H_stock / h_k`) averaged over a
  weighed piece of length `L` keeps `|sin(pi L/lambda)/(pi L/lambda)|` of its amplitude
  [derived in SPEC24: mean of a sinusoid over a window]; without `weighed_piece_length_m` the factor
  is 1 and the sentence says "counted at full size (an upper bound)";
- against the tolerance: relative classes directly; absolute classes as `plus_minus/h_k`; for the
  final checked pass the product's classes; for an earlier pass no product limit (rows
  `NO_PUBLISHED_LIMIT`, value only); a `local` class is compared with the budget plus the stack's
  edge drop relative to the mean gauge (both levels, package 5) [D, SPEC24: a local reading may fall
  anywhere across the width].
Statuses as package 4 with estimates = {open gap, kiss spring} (and pointwise / kernel for the kiss
spring); sentence example: "Thickness on F2: between 1.77 % and 2.87 % of the gauge (with the work
rolls touching outside the strip, or not), if the hardness varies by 2 % and the entry gauge as
the earlier passes leave it; the ±3 % class of GB/T 33143 [BF-S2 EX] is within for both."

Worked numbers (F2 of the demo, from the research's re-solved elasticities, `s40/p4a/g01_budget.py`):
see section 0 item 11. The implementation's linear elasticities equal those to the third digit
(P4R 3.4); pin the implementation's values.

### Flatness (`setup_check.flatness`, per checked pass)
- Value per level: the peak magnitude of the in-mill I-units across the strip of (the stack's
  low-order profile at the bending in use, `levels.<level>.base.low_order` reconstructed on the
  zone or slice grid) plus (the steady thermal stripes of the pass, `width.shape.steady` with
  feedback), both levels; the `bending_for_flat_low_order` value beside it (the set-point the
  model would ask).
- `'I'` limits: compared when `measured_as` is `in_mill` or `on_line_under_tension` (the tool's
  value is the in-mill value under tension; for "95 % of readings" the sentence says the tool
  compares its steady peak, not a 95 % statistic); `off_line_unlevelled` compared with the same
  value and the sentence "after release the strip may relax; the tool's value is the one under
  tension"; `off_line after tension levelling`: `NOT_ASSESSABLE` "levelling is not modelled".
- A limit in another unit (wave height in mm, sag): `LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED`, sentence
  "The limit is a wave height of {x} mm {measured_as}; the tool computes flatness in I-units and has
  no sourced conversion, so the two are not compared." No conversion is built (O6).

### Product-specific limits
Rows already filled by package 4 keep their treatment; package 6 removes `WAITING_FOR_PACKAGE_6`
(a test fails if any remains).

### Tests (`tests/test_setup_check_targets.py`, under 50 s; budget arithmetic on hand elasticities, one coarse two-pass run)
- Override precedence (entered > confirmed catalogue > catalogue), messages for each key, zero
  refused (L1).
- Budget arithmetic: sum and RSS on a hand case; the chain carries the previous exit variation;
  the averaging factor (1 at L -> 0; `2/pi` at `L = lambda/2`; 0 at `L = lambda`) with no
  division by zero for `L = 0` (refused by validation).
- Absolute class conversion at the pass gauge (one frame check, L7).
- Defaults carry their tags; a null default reads `NOT_ASSESSED_NEEDS_YOUR_VALUE`.
- Flatness: each `measured_as` gives its status; a wave-height limit gives
  `LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED`; no `WAITING_FOR_PACKAGE_6` anywhere.
- L17: a contribution below the measured accuracy of the elasticity (L13) prints "no effect".

### Documentation
Guide 3.14 (targets, the budget with its two combinations, by-weight averaging, flatness and the
"another unit" rule), 8.x (the budget's formula); register L-SET-06 "disturbance sizes: two from
the literature, the rest yours", L-SET-07 "no conversion from I-units to wave height", L-SET-08
"the budget is linear about the operating point (P4R: within 0.1 % of re-solved states for 2-5 %
steps)"; gap study row `BUILT` (gauge-tolerance check).

### Hand back
The demo's F2 budget beside section 0 item 11; flatness rows per product family.

---

## Package 7 — Sensitivity run and operating windows

Header: additive; the demo pair gains `setup_check.sensitivity` (the demo enters it for the final
pass only).

### Why
Part B: how each setting moves each margin, and how far a setting can go. The research's house 3
(P4R 3.4) reproduces on current code (section 0 item 7).

### Input `setup_check.sensitivity` (null = Part B not run)

| key | rule | default |
|---|---|---|
| `passes` | `'last_checked'`, `'all'` or a list of checked labels | `'last_checked'` |
| `settings` | null or a subset of `SETTINGS` | all |
| `workers` | 1-8 | `min(4, cpu)` |
| `steps` | fixed, not an input | |

`SETTINGS` (name, kind, steps, case paths moved together, unit) [steps: D, SPEC24: analyst
choice, the research's]: `exit_speed` rel (0.02, 0.05) `pass.exit_speed_m_s`; `entry_tension` rel
(0.02, 0.05); `exit_tension` rel (0.02, 0.05); `reduction` rel (0.02, 0.05) on the pass's exit
gauge with the next pass's entry gauge (the intermediate gauge); `oil_inlet_temperature` abs (2,
5) K; `bending` abs (10e3, 25e3) N per chock (`width_model.roll_stack.bending_n_per_chock`);
`work_roll_camber` abs (2e-6, 5e-6) m on radius (parabolic, added); `spray_level` rel (0.02, 0.05)
on `width_model.spray_header.spray_mean_htc_w_m2k` (the spray coefficient stands for the spray
level; the sentence says so and that the flow exponent of SPEC22 links the two); `coolant_temperature`
abs (2, 5) K; `work_roll_radius` rel (0.02, 0.035) (regrind); `roll_roughness` rel (0.02, 0.05);
`coil_start_temperature` abs (2, 5) K (`tribology.strip_entry_temperature_k`). A setting whose
input is absent (no roll stack: bending, camber) is listed `NOT_AVAILABLE` with the input it needs.

### Method
For each selected pass and setting: four re-solved sub-states (two steps, two signs) on the lean
set-up path (the pass as case pass; with `reduction` the next pass's sub-state too), central
differences of every margin of the table that belongs to that pass (and of the next pass for
`reduction`), per estimate. Cells (`setup_check.sensitivity.cells[]`: pass, setting, class,
estimate, `dmargin_per_unit` at the small step and at the large step, `status`):
- `NO_LINK_IN_MODEL`: the register's `LINKS` table (package 7 adds it to `reject_register`) says
  the engine has no path from the setting to the class's value (the structural zeros of P4R 3.4:
  temperatures never reach flow stress or film; bending, camber and entry crown never reach force,
  gauge or strip temperature; with friction as entered, speed, oil and roughness never reach the
  roll gap; the spray coefficient never reaches film or friction; the coolant temperature reaches
  only the computed heat share); the test checks each declared zero gives EXACTLY equal re-solved
  values (L13: same arithmetic). Sentence: "the model has no link here".
- `NO_EFFECT_AT_THIS_POINT`: linked, `|dmargin|` below the measured accuracy (L13: measure per
  class by re-solving the base sub-state with the roll-stack and bite tolerances tightened
  tenfold; threshold ten times the largest difference; stored in `basis.accuracy`). Sentence
  "no effect at this point (below the model's accuracy)" (L17).
- `LINEAR`: the two steps agree within 15 % [D, SPEC24: analyst choice, the research's "nl"
  mark]; `NONLINEAR` otherwise (both values printed); `STATUS_CHANGED_IN_STEP` when a state in the
  stencil carries `KISS_SET_CHANGED_WITHIN_STEP` or any row's status differs from the base;
  `FAILED` (one state failed; its reason).

"What moves it" (`setup_check.sensitivity.moves[]`): for each margin at risk (the five smallest
`margin_fraction` of the pass and any below 0.10 [D, SPEC24: analyst choice; the app's amber
threshold]), the three settings with the largest `|dmargin|` per setting step, with direction
("raising the exit tension by 2 % raises this margin by 0.015"); `NO_LINK_IN_MODEL` settings are
listed separately as "not linked in the model".

Windows (`setup_check.sensitivity.windows[]`): for each setting and direction, the linear estimate
of the setting change at which the first margin reaches zero, `dx = min_j margin_j / slope_j` over
margins that fall in that direction (per estimate; the window is the range over estimates), then
ONE re-solved sub-state at that change: `CONFIRMED` when the first margin there is within ±0.02 of
its limit (as a fraction) [D, SPEC24: analyst choice], else `LINEAR_ESTIMATE_ONLY` with the
re-solved margins printed (never moved to a grid or clamped, L10); `NO_MARGIN_USED_UP_IN_RANGE`
beyond the setting's range (an entered mill limit range, e.g. the bending range; else ±50 % of the
setting or ±50 K [D, SPEC24: analyst choice], said in the sentence); `ALREADY_OUTSIDE` when a margin
is negative at the operating point (which one is named). Sentence: "Exit speed can rise by about
{dx} ({pct} %) before the first margin, {class}, is used up (linear estimate, checked by one
re-solved state)."

Run size: per pass 12 settings x 4 states + 24 window checks = 72 lean states (about 7.6 min in one
process at 6.3 s, about 2 min with four workers); `passes: 'all'` on the demo about 10 min with
four workers. The demo carries `passes: 'last_checked'`.

### Tests (`tests/test_setup_check_sensitivity.py`, under 50 s: one foil fixture pass, three settings, coarse numerics; the full demo is NOT run in tests)
- Three cells reproduce the research's (section 0 item 7) on the fixture's own base within the
  linearity tolerance of the method (the fixture's numbers pinned).
- A declared `NO_LINK_IN_MODEL` cell (coolant temperature against force) gives exactly equal states.
- Accuracy measurement present in `basis` and used; a cell below it prints the words, not a number.
- Window: hand linear margins give the analytic `dx`; the re-solved check is called once; each
  status sentence rendered (L2).
- Spawn pool with 1 and 2 workers: identical results.
- L6: a perturbed state that raises gives its cells `FAILED` and the rest.

### Documentation
Guide 3.14 (Part B: steps, linearity, the two zero words, windows), register L-SET-09 "windows are
linear estimates checked by one state", L-SET-10 "a structural zero is a missing link of the model,
not of the mill" (with the P4R list), analyst choices in part 4 (steps, 15 %, 0.10, ±0.02, ±50 %);
gap study row `BUILT` (P4R package 2, house 3 per pass).

### Hand back
The demo's "what moves it" lists for F2 and the windows of speed, tensions and bending; run times.

---

## Package 8 — Speed made to act

Header: additive (changes only the speed cells of package 7 and adds a block).

### Why
With friction as entered and the heat share as entered, speed reaches neither the roll gap nor the
coil temperature (P4R 3.4 structural zeros; finding 9). The engine has the offset friction law of
the speed-consistent chatter scan (`mu(u) = mu_used + [mu_closure(u) - mu_closure(u_op)]`, floored
at the closure's valley friction, `band_process.speed_consistent_critical_speed`) and the computed
heat share (`tribology.use_computed_heat_partition`); the closure is a placeholder, not fitted
(L-FRIC-01).

### Design
The speed setting (and, with it, oil inlet temperature, oil viscosity and roll roughness, which act
through the same film ratio, P4R 3.5) is run at two ends:
1. **"friction does not change with speed"**: the case as entered (friction and heat share fixed);
2. **"friction changes as the tool's unfitted placeholder law"**: each perturbed state's friction
   set by the offset law at the perturbed speed (one helper shared with the chatter scan: move
   the law out of `speed_consistent_critical_speed` into `band_process.offset_friction(trib, case,
   bite, u)`; the scan calls it, bit-identical), and the strip heat share by the same offset form
   on the computed share: `share(u) = share_used + [share_computed(u) - share_computed(u_op)]`
   [derived in SPEC24, the same form as the friction law]. L14: this offset is exact only when the
   bite is the only heat source; with roll-end heaters (`width_model.roll_ends.heaters`) the
   computed share does not include them: the speed cells then carry `HEATERS_NOT_IN_HEAT_SHARE` and
   the sentence "the edge heaters' heat is not in this estimate".
With the load-sharing closure entered (`tribology` load sharing, L-FRIC-02) its law gives a third
end; the range is over all ends. Cells and windows of these settings become ranges (`estimates`
named `'friction fixed'`, `'placeholder law'`, `'load-sharing law'`); statuses as package 4.

What is shown when the user entered a friction value (always the case in a band case: the friction
is an input): the table's values are at the entered friction; the speed column says, verbatim:
"Friction at this pass is your value {mu:.3g}; how it changes with speed is not known. The effect of
speed is shown as a range: from 'friction does not change with speed' to 'friction changes as the
tool's unfitted placeholder law' ({dmu_du} per m/s at this pass)." With `use_computed_friction:
true` the level is the closure's; the sentence then begins "Friction at this pass comes from the
tool's unfitted placeholder law ({mu:.3g})" and the range keeps its fixed end.

### Tests (`tests/test_setup_check_speed.py`, under 40 s)
- The extracted `offset_friction` gives the chatter scan bit-identical results (the six committed
  results unchanged, R.4).
- Speed cells carry two ends; the fixed end equals package 7's cell; at the placeholder end the
  force elasticity to speed equals the research's -1.14 on F1 within the linearity tolerance (pinned
  on the fixture).
- Heat-share offset is zero at `u_op` exactly (L8 identity); heaters case gives the flag (L14).
- Sentence rendered for entered and computed friction.

### Documentation
Guide 3.14 and 8.1 (the speed range and its two ends); register L-SET-11 "speed acts through an
unfitted slope; shown as a range" (points to L-FRIC-01); gap study row `BUILT` (owner question:
speed in the set-up check, as a range).

### Hand back
F1 and F2 speed windows at both ends.

---

## Package 9 — Report: the set-up page

Header: additive (HTML report of results with `setup_check` only).

### Why
Packages 4-8 each render their block (A6); this package assembles them into one part of the report
a plant reader can follow and adds the Part B lists.

### Content
`band_report.py`: a part "Set-up check" placed after the summary when `setup_check` is supplied:
(1) the product-scope sentence and the route line; (2) one table per checked pass, classes grouped
(product, pass and mill, marks), status in words with a colour that survives colour blindness and
both themes (green within, amber within 10 %, red outside, grey for the four "not assessed" kinds),
value and limit with units, source id and tag; (3) the weakest margin per pass in one sentence;
(4) "What moves it": per margin at risk the three settings with direction; (5) windows as a table
(setting, down, up, status); (6) the not-modelled lists collapsed; (7) the statement "A margin from
a screening model compared with a literature limit; not a verdict on the product."

### Tests (`tests/test_band_report_setup.py`, under 30 s, from the committed demo result)
Every status renders its words and colour; the colour is computed from the same status as the word
(L17); no engine token or forbidden word; the v1 report byte-identical; a result without the
section renders as before (byte-identical on the five older demos).

### Documentation
Guide 12 (the part, block by block).

### Hand back
Screenshots of the demo's report part (desktop width).

---

## Package 10 — Guided app: "What do you want to solve?" and "Check a set-up"

Read `docs/band-app.md`, `band_plain.STEPS`, `ADDON_GROUPS`, `SECTIONS`, `PROFILES`, the app test
modules and the standing requirement in `docs/dev/gap-implementation/README.md` first. The
invariants hold: the default (cause-finding) path keeps its three steps and their question counts;
plain wording with help and a unit for every question; no engine tokens or forbidden words; every
number shown is a number of the result; drawn equals simulated; "Don't know" stays null; the trust
rule and `ask_first` sets unchanged.

### Front screen (owner's addition)
One screen, the first the app shows, titled "What do you want to solve?", with exactly two cards
and no other input:
- **"Find causes of bands or marks on the strip"** — "Tell us what you see; the tool shortlists the
  causes that fit and what to check next." Choosing it opens the present first step "What do you
  see?" unchanged.
- **"Check a set-up"** — "Enter the product, the passes and the mill; the tool shows, pass by pass,
  how close each published limit is, from a screening model. It is not a verdict."
No "Not sure" card. Opening a previous run or a worked example goes straight to its own path (a
stored run records `way_in: 'causes' | 'setup'`; an older run without it opens on the causes path).
The cards come from one list `band_plain.WAYS_IN` (id, title, sentence, first step) so that a later
way in is one more entry; nothing else is planned for it. A small "Change what you want to solve"
link at the top returns to the front screen without losing answers.

### The set-up path
Steps: "What are you rolling?" and "Your mill" (the existing steps, same questions and counts), then
the result. The product question becomes required on this path ("Choose the product: the limits
come from it"); the route question (`route`, the existing list question) is shown at the top of the
step with the help "The passes in rolling order; the last one makes the product". One NEW add-on
group `product_targets`, "What the product must meet", collapsed, one line showing whether it is
filled: `thickness_class` (choice from the product's classes, with the standard and tag in the
help), `thickness_tolerance` (own value), `flatness_limit`, `pinhole_grade` / `pinhole_standard`
(moved here from the coil group on this path only: same keys), `weighed_piece_length`,
`disturbance_*` (six numbers, each help naming the published typical size where one exists),
`last_pass_doubled` (`material.final_pass_doubled`), `check_sensitivity` (yes / no; "takes about 2
minutes"). `GROUP_NEEDS`: none. Units added if absent: `pct_of_gauge`, `i_units`.

### Result page (one card pattern: a sentence, one chart, a "how to read this" line, details collapsed)
1. **"How close each limit is, pass by pass"**: passes as columns (the route's order), classes as
   rows grouped "The product", "The mill and the pass", "Marks"; each cell a bar of the margin
   (same colours as package 9), the value, limit and source in the tooltip (hover and keyboard
   focus). The sentence names the weakest margin ("On F2 the closest limit is the thickness
   tolerance: 59 to 96 % of ±3 % used, depending on whether the work rolls touch outside the
   strip."). Rows the tool cannot assess are one collapsed line per kind ("12 limits are set
   before or after rolling; the tool cannot say", "9 have no model"). The product-scope sentence and
   the doubled-pass sentence, when present, come first.
2. **"What moves the closest limits"** (only with the sensitivity run): for the margins at risk, the
   three settings that move each most, as arrows whose direction is computed from the sign (L17
   test: arrow equals label for every sign), and "not linked in the model" listed apart.
3. **"How far each setting can go"** (only with the run): one horizontal range bar per setting
   from the down window to the up window around the operating value; speed drawn as a range band
   (two ends, package 8) with its sentence.
`plain_summary` views `setup_view`, `setup_sensitivity_view`; `FLAGS` sentences for every new flag;
`GLOSSARY`: "margin", "tolerance class", "judged by weight", "I-unit", "doubled pass", "screening
model".

### Quick profile
`apply_profile('quick')` on the set-up path: the roll-stack numerics of SPEC23 A12 and
`sensitivity.passes: 'last_checked'`; `PROFILES['quick']['left_out']` says so.

### Tests (`tests/test_band_app_setup.py`)
Front screen: two cards from `WAYS_IN`, no other input; choosing each opens the right first step;
the causes path's steps and question counts unchanged (count test); a stored run reopens on its own
path; an older run opens on the causes path; worked examples (the set-up demo goes to the set-up
path). Question-table invariants for the new group; unit round trips; preset round trips
(`test_round_trip_case_answers_case`); summaries of the regenerated demo (numbers in the result, no
engine tokens, no forbidden words, flags described); a partial case (no mill data sheet) keeps
the mill rows `LIMIT_NOT_ENTERED` and the page readable; arrows agree with labels (L17). Desktop
and phone screenshots of the front screen, the two steps on the set-up path, the new group open and
closed, and the three result cards, reviewed before acceptance (the standing requirement).
**Docs**: `docs/band-app.md` (front screen, the set-up path, the three cards, what each can and
cannot say), README one sentence. **Must not change**: no engine module, scenario or artifact.

### Do not
- No new step; no question on the causes path; no physics in `band_plain.py` or the page.
- Never "pass", "fail", "OK", "safe", "will be rejected", "validated"; never one feedback level or
  one speed end without the other.

### Hand back
Files and line counts; screenshots reviewed (list); tests and timings.

---

## E. End of phase 4a (after package 10)

1. On a separate worktree (`git worktree add <scratch>/wt HEAD`), the complete suite as CI runs it
   on Python 3.10 and 3.12: `python -m unittest discover -s tests` (the one place discover runs; not
   by a coding agent inside a package), `python scripts/smoke.py`,
   `python scripts/check_installed_wheel.py`. Record counts and the ten slowest modules; any module
   above 50 s is split before the PR.
2. Regenerate all artifact pairs (seven scenarios and the survey) and run `verify_additive.py`
   against the commit before package 1: the changed paths are those of package 1 (generated guide;
   the survey paths it listed) and nothing else; every other difference is an added key. Scores,
   standings, ranks and leaders identical in all results.
3. `python -m physicroll.limitations --check docs/limitations.md` and the catalogue generator's
   `--check` exit 0.
4. `docs/research/band-screening-2026-11/README.md`: the product-requirements pending bullet is a
   done bullet with the 15 corrections and their guide sections.
5. Gap study section 11: rows for the set-up path, the table, every pass, the gauge budget, house 3
   per pass, the speed range, the 15 corrections; nothing else rewritten.
6. `verify_tests.sh` (docs/dev copy, by the owner) names every new module: `test_reject_limits`,
   `test_reject_register`, `test_band_setup_path`, `test_setup_check`,
   `test_setup_check_passes`, `test_setup_check_targets`, `test_setup_check_sensitivity`,
   `test_setup_check_speed`, `test_band_report_setup`, `test_band_app_setup`.
7. One consolidation pass of the app against the standing requirement: front screen, both paths,
   the new group collapsed, the three cards on desktop and phone; screenshots reviewed.
8. Not a coder task: the owner copies this brief and `s40/p4a/` into `docs/dev/gap-implementation/`
   (`SPEC24.md`, `prototypes/phase4a/`) and updates its README table.
9. PR description: what 4a adds (one line per package); that nothing new feeds the shortlist; that
   every limit is a literature value with its tag and every margin a screening value; the two
   estimates always together; the speed range and why; the doubled pass and tandem products; the
   defect fixed in package 5; the open points with the defaults taken; run times of the demo; the
   statement that nothing was compared with a mill.

## O. Open points (each with the default this brief implements)

| # | point | default implemented | alternative |
|---|---|---|---|
| O1 | Shared mark classes on every product | the 8 with an engine result on every product; the other Part 6.2 classes only where the catalogue names them | every Part 6.2 class on every product (many more "no model" rows) |
| O2 | A product outside the single-stand screen (can body, can end) | run, with the scope sentence first and a flag (decision 8 read as "mark, do not hide") | refuse the check for these products |
| O3 | New pinhole tables (IS 16011, T/ZZB 1203) and `recipe_checks` | in `PINHOLE_LIMITS`, read by the register; `recipe_rules` product mapping unchanged (keeps committed artifacts) | add T/ZZB 1203 to the battery mapping (the mill-data and battery-foil pinhole rows grow: a declared change) |
| O4 | Corrections that would move the survey (strip-pack and tab-foil gauge, wrinkle-wall temper order, published can schedules) | qualifications added as statements; the values the survey reads are kept | change the values and accept the declared survey changes |
| O5 | Disturbance sizes without a source | `NOT_ASSESSED_NEEDS_YOUR_VALUE` | an analyst default (e.g. 1 %) flagged as such |
| O6 | Wave height and I-units | not compared (no sourced conversion; the standards measure under tension or free on a table) | the geometric relation for a free sine wave `I = 1e5 (pi a/lambda)^2` for amplitude `a` and pitch `lambda` [derivable; ignores elastic recovery], for "free on a table" limits only |
| O7 | Combination of disturbances | status from the worst-case sum; RSS printed beside | status from RSS; or both as estimates (more `DEPENDS_ON_THE_ESTIMATE`) |
| O8 | Kiss-spring gauge response | shown beside the open-gap response as a second estimate | open gap only (what the engine uses today) |
| O9 | Which passes Part B runs by default | the last checked pass (about 2 min with four workers) | every checked pass (about 10 min) |
| O10 | Settings list | 12 settings above; tilt left out (full-length stack, 1.2 s per state) | add tilt and entry crown (incoming, not a setting) |
| O11 | Window check | linear estimate plus one re-solved state | a verified bracket and Illinois search per setting (5-8 states each) |
| O12 | Speed range ends | fixed friction and the placeholder law (and the load-sharing law when entered) | the placeholder only (one value), or a symmetric band around it |
| O13 | Coil geometry per pass | the case's `width_model.coil` for every pass (stated) | per-pass coil sizes from the entry coil and the gauge ratio |
| O14 | Route-window rows (earing, sag, cube texture, torn surface) | `INFORMATION_ONLY` with the published window and the route's value | compare as a limit (the sources call them windows or optima, not acceptance limits) |
| O15 | Front-screen wording | as package 10 | the owner's own wording |
| O16 | Where the set-up targets sit in the app | one new add-on group "What the product must meet" | inside "What are you rolling?" (grows that step: excluded by the owner) |
