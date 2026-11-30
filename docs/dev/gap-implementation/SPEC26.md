# SPEC26 — Friction backed out of the logged roll force, per route pass

Repository `/home/user/PhysicRollModel`, branch `claude/rolling-mill-stress-simulation-5kydfq`,
planned against commit `9d1f7e4` ("Phase 4b package 8: the report part 'Along the coil'"), while
Phase 4b package 9 (the app's "Along the coil" card) is being built. **Start after Phase 4b
package 9 is committed.** Three work packages, executed one at a time in the order given, each
leaving the repository green. A coder reads section R (rules), section 0 (what the planner
measured) and then ONE package. Do not commit or push. Do not touch `docs/dev/` (package 3 edits
only `docs/dev/gap-implementation/app-page-sources/` and runs `build.py`).

Sources of every new fact: the repository's code as built (cited by module and name), SPEC18
package 7 (the friction identification), SPEC24 and SPEC25 with their as-built amendments, what
this brief derives (`[derived in SPEC26]`) and what the planner computed (`[computed,
s42/p26/<script>]`). Nothing else is a source. No network. Tags are copied as printed and never
upgraded.

## Scope and the owner's decisions (fixed; not reopened here)

On the route table of the app the owner asked what flow stress and friction are, whether the
simulation can run without them, and said that a plant knows per pass the gauges, the tensions,
the speed and the roll force the mill displays, and that logging the force for every pass makes
sense ("If a pass has an issue because of roll force, then it makes sense to log force for every
pass"). Today a route row without flow stress or friction is refused ("The other passes of the
route: Flow stress must be a number in MPa"). The owner was told: a small addition after Phase 4b
lets a route row take the measured roll force in place of friction, the tool backs the friction
out per pass, and one force reading cannot give both flow stress and friction.

This brief builds exactly that:

1. **Engine.** A route row (`schedule[i]`) and the pass under study (`pass`) may carry the roll
   force the mill logged (`measured_roll_force_n`) and, optionally, the forward slip and the
   torque. A row with a force and no friction gets its friction backed out of the force by a
   root search on the pass's own roll-gap model; the run then proceeds as if that friction had
   been entered. An entered friction is never replaced: the backed-out value is shown beside it.
2. **Set-up check and roll contact.** Per checked pass the friction used and where it came from;
   where the pass's own roll-stack state shows the work rolls touching outside the strip, the
   logged force includes the roll contact, and the friction is stated as the interval the
   force allows (section 0 item 5). A demo with forces in place of friction.
3. **App.** A short hint per route column; "Roll force (measured)" as a route field; flow stress
   and friction optional where an alternative is given; an error that says what an incomplete
   row needs and offers the alternatives; per pass the friction used and its source.

Rules fixed by the owner for everything the tool shows (SPEC24, SPEC25): no verdict; both
estimates where the tool has two; a model limit marks, it does not block; nothing reads as a
validated result; no default stands for a mill value.

**Not in scope, said in the guide:** flow stress from a single force (impossible: section 0
item 3); flow stress filled from the product catalogue for a route pass (section 0 item 6,
O2); a friction refined through the roll stack where the rolls touch (O4); a force-and-slip pair
used in the computation (O3).

## Packages

| # | Package | What a user gets | Depends on | Size (lines with tests and docs) |
|---|---|---|---|---|
| 1 | Roll force in place of friction (engine) | Keys `measured_roll_force_n`, `measured_forward_slip_fraction`, `measured_torque_per_work_roll_n_m`, `measured_provenance` on `schedule[i]` and `pass`; `friction_coefficient` null allowed with a force, `mean_flow_stress_pa` null on a route row allowed with a hardening law in use; `band_process.friction_from_force` (bracketed search, model rule, reach statuses); the fill before the friction section; result block `process.route_friction` with the friction used, its source and model, the flow-stress dependence, the reach, the force-and-slip pair reported only; `is_case_pass` with a backed-out friction; the pass-records secant falls back to the new search | none | 650-850 |
| 2 | Set-up check: friction source per pass, roll contact, demo | Per checked pass one line "friction used ... from ..." (`setup_check.passes[].friction_source`); where the rolls touch, the friction interval the logged force allows and a pass-level condition on that pass's rows; report lines; demo `scenarios/band_diagnosis_setup_check_forces.json` with its artifact pair | 1 | 450-600 |
| 3 | App: the route with roll forces | Column hints (what it is, where a plant gets it, a typical figure shown, never filled); "Roll force (measured)" field; flow stress and friction optional with the alternatives in the error message; the pass under study takes its route row's force when its friction was left at the typical value; per pass "friction used and where it came from" on both result pages; desktop and phone screenshots | 1, 2 | 450-600 |

Total about 1,550-2,050 lines. Then section E (end) and section O (open points).

## Reviewer's amendments

These hold over the packages below.

- **A1, the open points.** The defaults of section O are accepted as written for O1 and O3 to
  O8. **O2 (a starting figure for flow stress on a route row) is with the owner and no package
  starts before it is decided.** The owner has said that roll force is logged per pass and that
  gauges, tensions and speed are known; flow stress is not known to them, so with the default
  (nothing filled) a route would still not run. The reviewer's recommendation to the owner is
  the alternative: a per-row action "use an estimated figure", recorded as estimated and worded
  with its weakness (the catalogue figure is the finished product's tensile strength, published
  for 8 of 27 products, and nothing exists for an intermediate pass). If the owner takes it,
  package 1 first measures, on the demo route, how far the results that are driven by the force
  (the mill-limit rows, the roll-stack rows, the screw load) move for a flow stress 10 % lower
  and higher when the friction is backed out of the same logged force, and how far the results
  that depend on the split (forward slip, heat, the chatter rows) move; the app then says which
  results rest on the estimate.
- **A2, where the prototypes are.** Copied to
  `docs/dev/gap-implementation/prototypes/route-friction/` (the planner's `s42/p26/`), without
  `setup_demo_HEAD.json` (a copy of the committed set-up demo result at 9d1f7e4; regenerate it
  with `git show 9d1f7e4:artifacts/band_diagnosis/setup-check-demo.result.json`).
- **A3, the owner's decision on O2 (30 November): the alternative.** A route row whose flow
  stress is not known may take an estimated figure through an explicit action of the user,
  recorded as estimated. What that means for the packages:
  (a) **The figure.** One public function in `band_products` gives it (the figure the product
  survey already uses for the final pass: the product's published as-rolled tensile strength
  where the catalogue has one, with its read tag; else the survey's assumed figure, labelled
  assumed). It is the finished strip's strength. Nothing exists for an intermediate pass, so
  the same figure is offered for every pass of the route, and the hint, the result and the
  report say that earlier passes are softer than the finished strip, so for them the estimate
  is too high and the friction worked out of the force too low, with the measured size of that
  (item (c)). No scaling by pass is invented.
  (b) **The engine (package 1).** The value stays in `mean_flow_stress_pa`; a marker key,
  present only when the value came from the estimate action, records it on the route row (the
  coder names it; absent equals today's case, so committed inputs stay byte-identical).
  `process.route_friction` carries per pass where the flow stress came from (entered,
  estimated, a hardening law) beside where the friction came from, and every sentence that
  shows a friction backed out with an estimated flow stress says "with an estimated flow
  stress" in those words. The estimate never reaches a row through a default: without the
  marker and without a value the row is refused as today, with the message naming the three
  ways out (enter it; the estimate action; a hardening law used for every pass).
  (c) **The measurement comes first (A1), inside package 1, before the result block is
  designed.** On the demo route, with each pass's force "logged" from the demo's own solution:
  the flow stress 10 % lower and higher, and the flat-estimate case (the product's one figure on
  every pass against the demo's own 150 to 180 MPa); for each, the friction backed out, and how
  far every row of the set-up table and every along-coil part moves. From that, a table in the
  code (with the measured numbers in the docstring and the register) says which results are
  held by the logged force and which rest on the split between flow stress and friction; the
  result block lists, per pass, the rows that rest on the estimate, and the tolerance that
  decides "held" comes from the measurement, not from a guess. If the measurement shows that
  results I expected to be held by the force are not (my reasoning to the owner was that the
  force-driven rows would be), say so plainly in the hand-back and in the user text: the owner
  was told this would be measured before it is relied on.
  (d) **The app (package 3).** Per route row an action "Use an estimated figure" and one action
  for "every pass without a flow stress"; a filled field shows "estimated" until the user types
  a value of their own (then the marker goes); "What the tool has so far" counts the estimated
  passes; the result names per pass the flow stress used and where it came from, the friction
  used and where it came from, and which results rest on the estimate. An estimated value never
  counts as a value of the user's own mill for the trust rule.
  (e) Unchanged: the pass under study keeps its own typical-values button (O6 as written).
- **A4, package 1 as built (the engine).** New: `tests/test_route_friction.py` (28 tests,
  23 to 28 s), the measurement `prototypes/route-friction/a08_flow_stress_split.py` with its
  output. No committed artifact changes (the keys appear only when entered; all 18 artifact
  files regenerate byte-identically). As built:
  (a) keys on the pass and on a route row, kept only when entered: `measured_roll_force_n`,
  `measured_provenance` (required with a force), `measured_forward_slip_fraction`,
  `measured_torque_per_work_roll_n_m`; on a route row only, `mean_flow_stress_estimated: true`
  marks a value that came from the estimate action. Friction may be null only with a force. A
  route row's flow stress may be null only with a hardening law in use and a reference gauge at
  or above the row's entry gauge; otherwise the message names the three ways out;
  (b) `band_process.friction_from_force`: a bracketed search on the pass's own model, always
  with an explicit model (the bite cache's 'auto' is the sheet model without a fallback);
  statuses for found, above and below reach, and `MODEL_SWITCH_AT_THIS_FRICTION` when the
  engine's own bite derivation would take another model at the root; 13 to 20 solves per
  back-out. `process.route_friction` exists only when a force is entered and carries per pass
  the friction, its model, its status, the friction at 5 % lower and higher flow stress, where
  the flow stress came from (`entered`, `estimated`, a hardening law) and where the friction
  came from; an entered friction is kept and the backed-out value shown beside it; with
  `use_computed_friction` nothing is filled from the force; a pass left without a friction
  stops the run with a message naming it; flags `FRICTION_FROM_LOGGED_ROLL_FORCE` and
  `FLOW_STRESS_ESTIMATED_FOR_A_ROUTE_PASS`;
  (c) `band_products.estimated_flow_stress(product_id)` returns the survey's own final-pass
  figure with its origin (demo product: 180 MPa, published, vendor page; a product without a
  published figure: 180 MPa, assumed);
  (d) **the measurement of A3 (c) does not bear out what the owner was told to expect.** With
  each pass's own force logged and the flow stress 10 % off, the logged force holds **only the
  roll force against the mill's maximum** (8.3e-7 against a tolerance of 6.65e-4, ten times the
  largest move of a resolution case) and the rows that use neither friction nor flow stress
  (reel tensions, the herringbone screen, the coil timeline). Everything else rests on the
  split between flow stress and friction; largest moves for ±10 %: screw load 0.23 %, exit
  temperature 0.18 %, torque 1.9 %, roll speed 2.3 %, bending for a flat strip 0.1 to 2.4 %
  (five-fold on S1, whose bending need is near zero), drive power 4.1 %, roll contact outside
  the strip 4.5 %, coil-locked marks 6.3 %, thickness budget 48 %, skidding 59 %, chatter limit
  72 % (S3 changes status), edge tension 73 %, flatness up to seven-fold; along the coil on F2:
  crown 10 %, reels 9.7 %, tail 15 %, speed states 31 %. Backed-out frictions for flow stress
  -10 % / +10 %: 0.0375 / 0.0240 on S1 to 0.0342 / 0.0266 on F2 (true 0.03). With the flat
  estimate (180 MPa on every pass against the demo's 150 to 180): 0.0193, 0.0222, 0.0269,
  0.0289, 0.03; S1 lands on the lower edge of the sheet model's window, its gauge sensitivities
  cannot be formed, and the thickness row of every pass becomes not assessable. The table is
  `band_process.FORCE_HELD_RESULTS` with `FORCE_HELD_TOLERANCE`; register L-FORCE-02; a test
  ties the table to the measurement's output;
  (e) identity within 1.2e-5 off the scan points; the reach cases and the flow-stress ends of
  section 0 reproduced; the pass-records search falls back to the bracketed search when its
  secant reports not found (records that worked are unchanged).
  **For packages 2 and 3:** the user text must not suggest that an estimated flow stress leaves
  most results intact: only the roll-force margin is held. A too-high estimate on an early
  sheet pass can push the backed-out friction to the edge of the model's window and take the
  thickness budget of the whole route with it: say so where the estimate is offered and where
  it bites. Where the work rolls touch, a logged screw load backs out 0.0334 on F2 (+11.4 %)
  and 0.0309 on F1; the interval is package 2. The report's input table has not been checked
  for null frictions.
- **A5, package 2 as built (the set-up check).** New: `tests/test_setup_check_forces.py` (23
  tests, 26 to 31 s), `scenarios/band_diagnosis_setup_check_forces.json` and the pair
  `artifacts/band_diagnosis/setup-check-forces-demo.*` (about 56 s alone). The set-up and
  along-coil demos gain `setup_check.passes[].friction_source` (five added keys each) and one
  report line per pass ("Friction 0.03 as you entered it."); nothing else changes. As built:
  (a) per checked pass `friction_source`: the friction used, where it came from (`entered`,
  `backed_out_of_logged_force`, `computed_closure`), the sentences of package 1, and for a
  backed-out friction the roll contact;
  (b) roll contact: where the pass's own state has roll contact on the screws
  (`ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT`), the friction is a range: the upper end backed
  out of the whole logged force, the lower end backed out of the force less the larger roll
  contact of the two levels; other statuses `ROLL_CONTACT_NOT_IN_FORCE`,
  `ROLL_CONTACT_NOT_ESTABLISHED`, `NOT_COMPUTED_FOR_THIS_PASS`; a rounding guard
  (`OTHER_FORCE_ROUNDING_SPACINGS = 4`) keeps one spacing of rounding from reading as contact;
  (c) **a row's status is stated only where it holds over the friction range** (review
  decision; the package text computed the pass at the upper end only, which made F2's bending
  row read outside although it is within at the true friction). A touching pass gets one more
  lean state at the lower-end friction (`setup_check.lower_end_states`, through the pool);
  `merge_friction_ends` forms every row at both ends: the same kind of status at both ends
  keeps it and shows the value over the range and the margin at each end; different kinds give
  the new status `DEPENDS_ON_THE_FRICTION_RANGE` ("depends on the friction within the range
  your force allows", registered in `reject_register`, ordered in the headline like a
  depends-on-the-estimate row and never named as outside); a lower-end state that fails, or a
  level that does not converge there, makes the state-derived rows "not established over the
  friction range"; rows that use neither friction nor flow stress keep their status. The
  condition line says the rows were computed at both ends and names what was computed at the
  upper end only (the route rows, the sections outside the set-up check, the gauge variation a
  pass carries into the next; where present the along-coil parts and the sensitivity run);
  (d) the two uncertainties stay apart in the words: the flow-stress ends first, then "from the
  roll contact alone, the friction lies between ..." and "the change with the flow stress is a
  separate uncertainty and is not added to it";
  (e) per pass, when the friction was backed out: one sentence that the logged force holds
  only the roll force against the mill's maximum, and a tag "rests on the flow stress" on the
  rows that do (from `FORCE_HELD_RESULTS`); with an estimated flow stress the words "with an
  estimated flow stress" and the estimate's weakness;
  (f) demo (forces = the screw loads of the set-up demo's states at friction 0.03, rounded):
  S1 to S3 back to 0.0300 to 0.0301 (the whole force on the strip); F1 0.0297 to 0.0309; F2
  0.0283 to 0.0334; on F2 one row depends on the friction range (bending for a flat strip:
  within at 0.0283 with 137 to 140 kN per chock of room, outside by an amount not known at
  0.0334); the route headline is unchanged;
  (g) report: every place that prints a pass's friction names its source when the entered
  friction is null (key model numbers, the friction per pass and its chart legend, the
  pass-schedule sweep, the fixed-friction row of the speed-consistent critical speed) and a
  table "Friction of the route passes" in the process section;
  (h) a package 1 gap fixed: `sub_case` no longer copies the logged-force keys into the
  per-pass sub-states (each re-ran a back-out nobody read).
  Register L-FORCE-04 new.
  **For package 3:** the pass text above a table is two long paragraphs and the margin cell of
  a two-end row is wordy in the report; the app shows the friction, its source and its range as
  one short line per pass with the rest behind details, and a row that depends on the friction
  range with both ends as two short lines.
- **A6, package 3 as built (the app).** New: `tests/test_band_app_route_force.py` (12 tests,
  about 22 s, one live quick run). No scenario or artifact changes; all nine committed pairs
  regenerate byte-identically. As built:
  (a) the route question (one list question on both paths; the causes path keeps its pins
  31 / 44 / 223 questions, 29 ask-first, 14 groups, 139 group questions): a field "Roll force
  (measured)" after friction; flow stress and friction optional; a fold "What each column
  means" and a tooltip per column label; a row is checked after it is built and the message
  names the pass and what it needs with the ways out (the hardening questions are named where
  they are: "What are you rolling?, More details, Hardening");
  (b) the estimate (A3 (d)): a row with an empty flow stress shows "Use an estimated figure",
  and "Use it for every pass without a flow stress (n)" sits under the table; both only when a
  product is chosen (else a line says why); the box shows the figure with its origin and the
  two sentences on its weakness (the example's 0.019 against 0.030 on the first pass, and that
  it can take the thickness check of the whole route); a filled field shows "estimated" until a
  value is typed; the case carries `mean_flow_stress_estimated`; the side panel counts the
  passes on a logged force and on an estimated flow stress;
  (c) the pass under study (`band_plain._pass_force_rule`): it takes its route row's force when
  that row is the same pass, has a force and no friction, and the pass's friction is left at
  the typical value; an entered friction is kept and compared. A friction backed out of a force
  counts as neither measured nor preset in the trust rule, and when the flow stress behind it is
  the estimate the trust is capped at low (register L-APP-14);
  (d) the result: on the first screen a short line under each pass ("friction 0.0300, from your
  logged roll force", a range where the rolls touch, "(estimated flow stress)" where it
  applies); in the pass tab the friction line, the line that only the roll force against the
  mill's maximum is held, the "rests on the flow stress" tags, and a row that depends on the
  friction range with its two ends as two lines; with estimates a box at the top names the
  passes and which thickness rows cannot be assessed, in the result's own words. On the causes
  path a card "Friction of the route passes" when a pass has a logged force;
  (e) a worked example on the set-up path, "the battery-foil route from logged roll forces"
  (about 20 s quick);
  (f) two engine changes made in the review round: the marker `mean_flow_stress_estimated` is
  accepted on the pass as on a route row, so the pass under study's record and sentences read
  "with an estimated flow stress" (before, they said "with your flow stress" for a value that
  came from the estimate action); and when a pass's gauge sensitivities cannot be formed and
  its friction was backed out, the reason gains one clause from what the engine knows
  (`setup_check._backed_out_clause`): the friction, "with an estimated flow stress" when the
  marker is set, and, only when the friction lies outside the accepted run of the back-out's
  scan, that it lies at the edge of what the roll-gap model accepts (the flat-estimate S1:
  0.0193 below the lowest accepted 0.0204);
  (g) not-assessable reasons shown in the app leave out the engine's parenthesis that carries
  key names; a half-space model with forces to back out announces its time
  (`HALF_SPACE_BACKOUT_S`, about 90 s a pass; no screenshot).
  Noted, not changed: on the pass question the origin radio still reads "Left at the typical
  value" when the estimated mark shows; a worked example's product cannot be cleared to "Not
  chosen"; the pass-name column truncates long labels on desktop. These go to the interface
  review's fix list (`ux-review`).

## Prototypes (planner's scratch; copy, do not import; where they differ from this text, this text holds)

All under `/tmp/claude-0/-home-user-PhysicRollModel/2f99237c-57ca-5a74-a3d6-b1fb23e86cf7/scratchpad/s42/p26/`
(after review the owner copies them to `docs/dev/gap-implementation/prototypes/spec26/`). They
import a read-only snapshot of HEAD `9d1f7e4` (`git archive HEAD physicroll scenarios` extracted
to `s42/head`; the working tree was not read because another package was being edited there):
run from `s42/p26/` with `PYTHONPATH=../head:. PYTHONDONTWRITEBYTECODE=1 python3 -B <script>`.
Output beside each as `.out` and `.json`; inside this brief named `s42/p26/<script>`.

| path | what it is | packages |
|---|---|---|
| `p26common.py` | the demo route S1..F2 as the set-up check's sub-cases (`setup_check.sub_case`), the engine's model choice, a counting solver | all |
| `backout.py` | the back-out this brief prescribes: 13-point scan, edge refinement, bracketed Illinois | 1 |
| `a01_backout.py`, `.out`, `.json` | the repository's own secant (`band_process._secant_force`) on the demo route from two starts: where it fails | 1 |
| `a02_robust.py`, `.out`, `.json` | `backout.py` on S1..F2: identity, flow stress -10/-5/+5/+10 %, force ±2 %, the reach, the screw load taken as the roll-gap force, solves and seconds | 1, 2 |
| `a03_pair.py`, `.out`, `.json` | force and forward slip together: Jacobian, condition, pair movement for 1 % force and 10 % slip error, the repository's Newton | 1 |
| `a04_kiss.py`, `.out`, `.json` | F1, F2 lean set-up states at the entered and at the naively backed-out friction: strip, roll-contact and screw load per level; the interval | 2 |
| `a05_models.py`, `.out`, `.json` | which frictions Hitchcock and the mattress model accept per pass; the back-out through the other model | 1 |
| `a06_halfspace.py`, `.out`, `.json` | cost and identity on the reduced half-space model, F1 and F2 | 1 |
| `a07_identity_offgrid.py`, `.out`, `.json` | identity at frictions that are not scan points, at the tolerance and at a tenth of it (L13) | 1 |
| `setup_demo_HEAD.json` | the committed set-up demo result of HEAD (read for the roll-contact forces) | 2 |

---

## R. Rules every package satisfies

**SPEC24 section R and SPEC25 section R hold in full, by reference** (R1 to R13, L1 to L22, R.4
end-of-package steps, R.5 shared definitions), and so do the review rules of SPEC24 A6 to A12 and
SPEC25 A3 (f): headline only among entered or published limits; no share of a limit above 100 %;
a state that failed, lost a row or has no link is never reported as a clean result; two readings
are never mixed; no internal code in user text. Additions:

- **R4 (amended):** this brief's tags are `[derived in SPEC26]` and `[D, SPEC26: analyst
  choice]`; `limitations.ANALYST_CHOICE_PATTERN` must catch the second (check it; extend it in
  package 1 if it does not).
- **R5 (amended): kept only when entered.** The new row and pass keys are added to the
  validated case only when the case enters them (the precedent of `tribology.speed_law`, SPEC25
  A4 (e)), so the `inputs` block of every committed result stays byte-identical. The one added
  result key is `process.route_friction` (not supplied without a logged force). Without the new
  keys every committed artifact changes only by that added key; the v1 HTML stays
  byte-identical; no score, standing, rank or leader changes; every set-up check row, margin,
  headline and window is unchanged.
- **R6:** nothing new feeds the tally, a hypothesis or an evidence item. The backed-out friction
  enters the computation exactly where an entered friction would; the pass-records
  identification (`process.friction_identification`) stays reported only ("changes nothing in
  the case" remains true).
- **R7:** register rows in area 2.14 with ids `L-FORCE-01...`; the existing `L-FRIC-01` is
  amended in package 1 (it now has a consumer that applies a friction from a force).
- **R10:** guide section 8.5 "Friction from load, torque and forward slip" gains 8.5.1 "Friction
  of a route pass from its logged roll force" (package 1); 3.14 gains a paragraph (package 2);
  inputs in 5 / 5.3, report in 12, verification in 13, limitations in 14.
- **L23 A friction from a force is an inference and says so wherever it appears.** Every
  sentence, table cell, report line and app line that shows a backed-out friction names (a) that
  it was backed out of the logged roll force, (b) the roll-gap model it came from by its plain
  name and that the model is a screening model (the mattress model: "experimental"), (c) the
  flow stress it rests on and what a 5 % different flow stress gives, in a few words. One helper
  (`band_process.route_friction_words`) builds the sentence; a test renders it for every status
  and searches each text for the three parts.
- **L24 A friction that is entered is never replaced by an inferred one.** Where both exist the
  entered value is used and the backed-out value is shown beside it with the difference; a test
  checks that the effective case keeps the entered value bit for bit.
- **L25 A force reading is what the load cells see.** A logged roll force is taken as the screw
  load (strip force plus any roll contact outside the strip plus the bender share the roll stack
  books on the screws). The roll-gap model gives the strip force only. Every sentence that uses a
  backed-out friction on a pass whose roll contact is not computed says "if the work rolls touch
  outside the strip in this pass, the friction is lower than this".

## 0. What the planner measured and found (read before any package)

Machine: 4 cores, Python 3.13 (the repository's CI runs 3.10 and 3.12); wall seconds of one
process. Demo route: the set-up demo (`scenarios/band_diagnosis_setup_check.json`), S1 260→135,
S2 135→85, S3 85→50, F1 50→30, F2 30→18 µm, friction 0.03 on every pass, flow stress 150, 160,
168, 175, 180 MPa, `model_options.bite_model` 'auto'. Each pass is its own sub-case as the set-up
check forms it (`setup_check.sub_case`).

1. **What exists, and where it stops** (code as built).
   (a) `measurement.pass_records` (app group "Pass records (force, torque, slip)") holds 1 to 8
   records **of the pass under study only** (the case pass, each record may change speed, gauges,
   tensions, flow stress). `band_process.friction_identification` reports per record the friction
   from force (secant `_secant_force`), from slip and torque (scan roots), a joint fit, and the
   pair friction-and-flow-stress (`_friction_and_flow_stress`, Newton, `IDENT_Y_SCALE` 0.5 to 2)
   when slip is logged, with first-order uncertainties and an agreement outcome. It is
   **reported only**: status `IDENTIFIED_FROM_ENTERED_RECORDS_NOT_VERIFIED`, `declaration.calibrated`
   false, `how_to_use` "enter it as pass.friction_coefficient; nothing is applied automatically".
   The app's help "it changes nothing in the case" is **true** (`band_diagnosis` stores the block
   and nothing reads it). It never touches a route row.
   (b) The route is `schedule`, strict keys `band_diagnosis.SCHEDULE_KEYS` (label, gauges, mean
   flow stress, friction, tensions, exit speed), every key required, numbers non-negative. It is
   read by the schedule sweep, the gauge trend ("thinner or thicker" pictures), the thermal check,
   the mill-limit rows and the set-up check, which computes every checked pass as the pass under
   study of its own sub-case (`setup_check.sub_case`: the row's `bw.CASE_PASS_KEYS` plus exit
   speed into `pass`, empty schedule). The case pass is found in the route by
   `band_width.is_case_pass` (gauges, flow stress, **friction** and tensions equal within 1e-9).
   (c) Two existing routes to a pass value without typing it: `hardening.use_computed_flow_stress`
   replaces the flow stress of the pass and of every schedule row from the user's fitted law
   (`band_process.apply_flow_stress`), and `tribology.use_computed_friction` replaces every
   friction from the placeholder closure (`apply_friction`). Both still require a number in every
   row today.
   (d) The app records origins per question (`measured`, `estimated`, `preset`;
   `band_plain.ORIGINS`, the origin note); list questions have no origin per field. The button
   "Fill in typical values for this product" (`band_plain.product_defaults`) fills the pass under
   study's flow stress, tensions, gauges, speed with origin `estimated` and the badge "suggested —
   confirm": that is the existing explicit, recorded action. Nothing fills a route row.

2. **The repository's secant fails on this route although a root exists** [computed,
   `s42/p26/a01_backout.py`]. `_secant_force` returns `NOT_FOUND` when its start friction is
   rejected by the model or a step lands outside the frictions the model accepts: from a start of
   0.05 on S3 and F2, from 0.01 on S1 and S2 ("the bite model rejected the pass at the case
   friction ..."); with the demo's own 0.03 as start it succeeds. The accepted windows are narrow
   [computed, `a05_models.py`, 13-point scan over 0.003 to 0.3]: Hitchcock accepts 0.020 to 0.065
   on S1, 0.014 to 0.044 on S2, 0.014 to 0.030 on S3 and 0.0095 to 0.014 on F1 (edge refined
   to 0.0158, `a02`/`a05`; rejects F2: exit below 20 µm); the mattress model accepts 0.0095 to 0.044 on F1 and F2. Rejections below:
   "no unique interior neutral point" (Hitchcock), "the entry slip branch already reaches the
   no-slip state" (mattress); above: "Coulomb shear exceeds material shear yield; sticking model
   required" and, on S2 and S3, "contact radius ratio exceeds max_radius_ratio 1.5" (circular
   flattening). **A route row has no entered friction to start from, so package 1 needs a
   bracketed search** (`s42/p26/backout.py`): scan 13 frictions geometric over
   `IDENT_BRACKET` (0.003, 0.3); Illinois in ln µ on the first sign change of ln(F/F_meas)
   between adjacent accepted points to |ln(F/F_meas)| ≤ 1e-6; with no sign change, six halvings
   of the accepted run's edge on the side the force points to, then the reach is reported.
   The fixed point of the Hitchcock bite (`chatter_converged_bite`) and the mattress solve are
   deterministic, so the scan's order does not matter for them.

3. **One force cannot give both unknowns; force and slip can, with a spread** [computed,
   `a03_pair.py`]. Per pass the Jacobian of (ln F, slip) in (ln µ, ln Y) at the entered point
   (relative condition number 2.5, 2.5, 5.0, 5.1, 7.3 for S1..F2). Pair movement (linear, the
   repository's Newton agrees to within 0.6 percentage points):

   | pass | model | slip | 1 % force error: ln µ / ln Y | 10 % relative slip error: ln µ / ln Y |
   |---|---|---|---|---|
   | S1 | Hitchcock | 0.045 | -0.0018 / +0.0078 | ±0.042 / ∓0.019 |
   | S2 | Hitchcock | 0.066 | -0.0019 / +0.0075 | ±0.115 / ∓0.051 |
   | S3 | Hitchcock | 0.093 | -0.0024 / +0.0072 | ±0.179 / ∓0.119 |
   | F1 | mattress | 0.190 | -0.0045 / +0.0084 | ±0.108 / ∓0.085 |
   | F2 | mattress | 0.308 | -0.0029 / +0.0060 | ±0.151 / ∓0.120 |

   So a 10 % slip error moves the friction 4 to 18 % and the flow stress 2 to 12 %; a 1 % force
   error moves the flow stress about 0.7 %. On S3 the repository's Newton fails outright (its
   start, 1.2 times the true friction, is outside Hitchcock's window: the start problem of
   item 2). Beyond the measuring errors, the pair absorbs the model's own error into the flow
   stress: on the steel benchmark the sheet model does not reproduce force and slip with one
   friction (SPEC25 A4 (b), all four cases `RECORDED_DISCREPANCY`), and the mattress model's
   foil slip carries `FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL`. **Decision: the
   pair is offered as a reported value with its stated spread, never used in the computation
   (O3).**

4. **How sure the backed-out friction is** [computed, `a02_robust.py`, `a07_identity_offgrid.py`].
   (a) Identity: forward-solve, back out: at 0.0237 and 0.0371 (not scan points; 0.03 is the
   scan's middle point, so the demo's own friction is a trivial identity and must not be the
   test) the largest relative error is 1.16e-6 at the tolerance 1e-6 and 2.1e-8 at 1e-7; the
   identity test's tolerance is therefore 1.2e-5 relative (L13). 13 to 20 solves per back-out.
   (b) Sensitivity of the backed-out friction (relative change; force held, flow stress wrong;
   or flow stress right, force wrong):

   | pass | model | Y -10 % | Y -5 % | Y +5 % | Y +10 % | F -2 % | F +2 % |
   |---|---|---|---|---|---|---|---|
   | S1 | Hitchcock | +25.0 % | +11.9 % | -10.7 % | -20.1 % | -3.15 % | +3.13 % |
   | S2 | Hitchcock | +24.3 % | +11.7 % | -11.0 % | -21.2 % | -3.04 % | +2.97 % |
   | S3 | Hitchcock | +15.9 % | +7.7 % | -7.3 % | -14.2 % | -1.70 % | +1.65 % |
   | F1 | mattress | +13.9 % | +6.6 % | -6.1 % | -11.7 % | -1.26 % | +1.23 % |
   | F2 | mattress | +14.1 % | +6.7 % | -6.0 % | -11.4 % | -0.94 % | +0.92 % |

   The flow stress is the larger risk: on the sheet passes a 5 % flow-stress error is a 7 to 12 %
   friction error; the ratio is the force's flow-stress exponent over its friction exponent
   (S1: 1.436 / 0.637; F2: 2.716 / 2.158). The ±5 % ends are re-solved, not linearised (the
   linear estimate is 1 to 2 points off at 5 % on S1 and much further at 10 %).
   (c) Reach: the force the model gives over the frictions it accepts, as a share of the force at
   0.03 [`a02_robust.py`]: S1 0.757 to 2.92, S2 0.642 to 1.84, S3 0.476 to **1.07**, F1 0.343 to
   2.73, F2 0.183 to 4.60. On S3 a force only 7 % above the demo's computed one has no friction
   in Hitchcock's range (circular flattening limit, `model_options.max_radius_ratio` 1.5): the
   status names the limit; it is not a failure of the pass. Below the reach the model's slip
   branch stops (no neutral point).
   (d) Model dependence [`a05_models.py`]: the same force through the mattress model gives
   0.0274 on S1 (-8.7 %), 0.0279 on S2 (-7.0 %), 0.0293 on S3 (-2.5 %); on F1, Hitchcock accepts
   only 0.0095 to 0.016 and cannot reach the force, so 'auto' takes the mattress model there.
   A backed-out friction is a property of the model it came from.

5. **Work rolls touching outside the strip** [computed, `a04_kiss.py`, `setup_demo_HEAD.json`].
   The screw load is `strip_force_n + kiss_force_n` plus the bender share the stack books on the
   screws (`roll_stack`: `2*sum q*dx - 2*J_bur = P`; the demo's bending is 0). In the committed
   set-up demo F2 (pointwise level) carries 1.845 MN on the strip and 0.507 MN of roll contact
   (21.5 % of the screw load), F1 1.152 and 0.054 MN, S1 to S3 none. A load-cell force is the
   screw load. Taken as the roll-gap force, F2's 2.352 MN backs out to **0.03341 (+11.4 %)**,
   F1's 1.207 MN to 0.03089 (+3.0 %). At a held centre gauge the roll contact grows with friction
   (F2: d(kiss)/d ln µ 1.95 MN against 4.72 MN for the strip; F1 0.47 against 1.92 MN), so:
   - the friction backed out of the whole force, µ_hi, is an **upper end** (F(µ_hi) = P ≥ P − K(µ*));
   - the friction backed out of the force less the pass state's own other-than-strip force at
     µ_hi, µ_lo (F(µ_lo) = P − O(µ_hi), O = screw load − strip force), is a **lower end**
     (O(µ_hi) ≥ O(µ*));
   - measured: F2 0.02835 to 0.03341 around the true 0.03 (-5.5 % / +11.4 %); F1 0.02980 to
     0.03089 (-0.65 % / +3.0 %). The lower end costs no extra state (the pass's state at µ_hi is
     computed anyway); a refined value would need about three more stack states per pass, 9 to
     10 s each (lean state F1 9.0 / 10.1 s, F2 9.8 / 9.1 s), and is O4.
   The roll contact is computed only where the roll stack runs for that pass: on the set-up path
   for every checked pass, on the causes path for the case pass only. Elsewhere L25's sentence.

6. **Flow stress when it is not known** (code as built). The only per-pass values the
   repository can give are the user's own fitted hardening law with
   `use_computed_flow_stress` (fills every row from the gauge sequence; existing). The product
   catalogue's strength figures do not give a usable per-pass stand-in: `band_survey` uses for the
   final pass the median published tensile strength of an as-rolled H1x temper for 8 of the 27
   products (135 to 185 MPa, read tags `vendor_or_trade_page`, `excerpt`,
   `abstract_or_snippet`) and **an assumed 180 MPa for the other 19**; the catalogue's own
   limitation reads "Finished-product tensile strength is not the rolling flow stress; that
   comparison is an indicator only"; no figure exists for an intermediate pass, which is less
   work-hardened than the finished product. `band_products.alloy_group_reference` is printed text
   ("nothing is fitted and nothing is passed to a hardening law"). **Decision:** a route row needs
   a flow stress, or a hardening law used for every pass; no stand-in is filled for a route row;
   the hint shows the catalogue's range as orientation (O2).

7. **Cost** [computed, `a02_robust.py`, `a06_halfspace.py`]. One back-out 0.26 to 0.61 s on the
   Hitchcock passes, 0.15 to 0.18 s on the mattress passes; with the two ±5 % flow-stress ends
   (item 4 (b)) 1.4 to 2.1 s per Hitchcock pass and 0.7 to 0.8 s per mattress pass: about 6.5 s
   for the whole demo route, sequential, in the main process, against a set-up table run of
   about 60 s (SPEC24 A7) or 18 to 37 s in the app (A12 (e)). **It runs with the table.** On the
   reduced half-space model one solve takes 0.9 to 1.3 s and one back-out 27 to 31 s (identity
   3e-13): about 90 s per pass with the ends, so a case on that model announces the time (package
   3, from the count of rows to back out).

8. **Faults found on the way** (recorded; package 1 fixes the first two).
   (a) `_secant_force` (item 2): `NOT_FOUND` with a root in range; the app then says "no friction
   found for your force in this model". Package 1: when the secant returns `NOT_FOUND`, the
   identification falls back to `friction_from_force` and records `search: 'bracketed'`;
   records where the secant found a root are unchanged (no committed artifact holds pass
   records; `tests/test_band_friction_identification.py` must stay green unchanged).
   (b) `_friction_and_flow_stress` starts at the case friction; on S3 that start is rejected.
   Package 1 starts it at the friction from force when that was found.
   (c) The pass-records identification compares the logged force with the roll-gap force only;
   its limitation "No closed-gap load share." is listed but unquantified: on a pass like F2 the
   identified friction is about 11 % high (item 5). Package 2 adds the measured figure to that
   limitation sentence (declared text change, no artifact holds it).
   (d) The route question's help on the causes path says the route is used "for the 'thinner or
   thicker' pictures" only; it is also read by the schedule sweep, the mill-limit rows and the
   thermal check. Package 3 rewords it.

---

## Package 1 — Roll force in place of friction (engine)

### 1.0 Contract check (first; ten minutes; report in the hand-back)

Confirm on the committed tree after Phase 4b package 9: `SCHEDULE_KEYS`, `_process_inputs` order
(flow stress, then friction), `band_width.is_case_pass` and `CASE_PASS_KEYS`,
`setup_check.SUB_PASS_KEYS`, `band_process.IDENT_BRACKET`, `perturbed_bite_model`, the
`_BiteCache.state` signature. Where one differs from this brief, the code holds; say so.

### 1.1 Input (validated in `band_diagnosis.validate_case`; messages "schedule[i].<key> must be ..." and "pass.<key> must be ...")

On `schedule[i]` and on `pass`, optional, **kept only when entered** (R5):
- `measured_roll_force_n`: > 0 N; the roll force the mill logged for this pass (load cells or the
  mill's force display: the screw load, L25);
- `measured_forward_slip_fraction`: in (-0.2, 1), needs a force;
- `measured_torque_per_work_roll_n_m`: > 0, needs a force;
- `measured_provenance`: nonempty text, required with a force.

Changed rules:
- `friction_coefficient` may be `null` only with `measured_roll_force_n`; otherwise "schedule[i]
  needs friction_coefficient or measured_roll_force_n" (the same for `pass`).
- `schedule[i].mean_flow_stress_pa` may be `null` only when `hardening` is entered with
  `use_computed_flow_stress` true and `hardening.reference_thickness_m` is at or above the row's
  entry gauge; otherwise "schedule[i] needs mean_flow_stress_pa, or a hardening law with
  use_computed_flow_stress true". `pass.mean_flow_stress_pa` stays required (the app always has
  one: O6).
- `SCHEDULE_KEYS` stays the required set when no new key is entered; `_keys` accepts the new keys
  as optional.

### 1.2 The back-out (`band_process.friction_from_force(solve, force_n)`)

`solve(mu)` returns the model's force or raises `ValueError`. The search of section 0 item 2
(`s42/p26/backout.py`): `FORCE_SCAN_POINTS = 13` over `IDENT_BRACKET`, `FORCE_TOL_LN = 1e-6`,
`FORCE_EDGE_HALVINGS = 6`, `FORCE_MAX_ILLINOIS = 30` (all `[D, SPEC26: analyst choice]`). Returns
`{status, value, solves, reach}`; statuses `FOUND`, `ABOVE_MODEL_REACH` and `BELOW_MODEL_REACH`
(with `force_at_edge_n`, `edge_friction`, `edge_reason`: the model's own message at the
rejected neighbour, worded plainly), `MODEL_REJECTS_THE_PASS`, `NOT_CONVERGED`. L3: bracket
verified before, residual after; the refined value decides.

**Which model** (the model of the pass, as the engine would derive it at the found friction):
`bite_model` 'hitchcock', 'mattress', 'half_space': that model. 'auto': Hitchcock first; if it
gives `FOUND`, that is the pass's model; else the mattress model, and then Hitchcock is solved
once at the mattress root: if Hitchcock accepts it, the status is `MODEL_SWITCH_AT_THIS_FRICTION`
(the engine would derive the Hitchcock bite there, whose force differs) and the row is not
filled. 'auto_half_space' likewise with the half-space model. The block records the model by
its plain name (`band_width.bite_model_name`).

### 1.3 The fill (`band_process.route_friction(eff, cache, flags)`, called in `band_diagnosis._process_inputs` after the flow stress and before the friction section)

For the pass and every schedule row with a logged force:
1. Key of the back-out: the bite-defining values (gauges, width and roll radius of the case,
   flow stress as used, tensions), the force, the model. **One back-out per key** (memo), so a
   row equal to the pass gets the identical friction and `is_case_pass` holds after the fill
   (test).
2. Friction used: entered friction if entered (L24); else, with `use_computed_friction`, nothing
   is filled here (the closure fills it next, as today); else the backed-out value.
3. A row whose friction is still null after the fill (back-out not `FOUND`) stops the run with a
   `ValueError` naming the pass, its force, the status in plain words and what to do ("enter a
   friction for this pass, or check the logged force and the flow stress") (O5).
4. The two flow-stress ends: the back-out repeated at 0.95 and 1.05 times the flow stress used
   (`FORCE_FLOW_STRESS_STEP = 0.05`, `[D, SPEC26: analyst choice]`), re-solved; a refused end
   reads refused with its reason.
5. With slip logged: `_friction_and_flow_stress` from (µ_F, scale 1) (fault 8 (b)), and the
   spread: the pair re-solved for the force ±1 % and the slip ±10 % relative
   (`PAIR_FORCE_STEP = 0.01`, `PAIR_SLIP_STEP = 0.10`, analyst choices), as the largest
   movement of each. With torque logged: the friction from torque (`_scan_root`, as the pass
   records). Both **reported only** (O3).

Result block `process.route_friction` (formed even when `process` is not supplied, as
`friction_identification`; `not_supplied('no pass or route row carries a logged roll force')`
otherwise): `status` `FRICTION_FROM_LOGGED_FORCE_SCREENING_MODEL`, `rows` (per pass with a force,
in route order, the pass under study first: `label`, `is_case_pass`, `measured` (the four keys),
`flow_stress_used_pa` and its source (`entered` or `hardening_law`), `model`, `back_out` (1.2),
`friction_used`, `friction_source` (`entered`, `backed_out_of_logged_force`, `computed_closure`),
`entered_friction` and `difference_fraction` where both exist, `flow_stress_ends`, `pair` and
`friction_from_torque` where measured, `roll_contact` (`NOT_COMPUTED_FOR_THIS_PASS` here;
package 2 fills it), `words`), `basis` (the search, the tolerance and its measurement, the model
rule, the tags), `flags` (`FRICTION_FROM_LOGGED_ROLL_FORCE` top-level; one plain sentence in
`band_plain.FLAGS`, R8), `limitations` (one force gives one unknown; the friction absorbs every
error of the model, the flow stress and the force; the roll contact (L25); the model dependence
with section 0 item 4 (d)'s figures read from a test, not typed).

`words` (L23), from `route_friction_words`, e.g. "Friction 0.0300, backed out of your logged roll
force of 1 843 kN in the experimental foil roll-gap model (a screening model), with your flow
stress of 180 MPa: a 5 % lower flow stress gives 0.0320, a 5 % higher 0.0282. If the work rolls
touch outside the strip in this pass, the friction is lower than this." With an entered friction:
"Friction 0.0300 as you entered it; your logged roll force corresponds to 0.0334 in the ... model
with your flow stress of 180 MPa (11 % higher)." No "calibrated", "identified" or "measured
friction" wording.

### 1.4 `band_width.is_case_pass` with a logged force

When either side's friction is null (the built case before a run, read by the app's route
model): equal only when both are null and the logged forces are equal within the relative 1e-9,
plus the other `CASE_PASS_KEYS`. After the fill both sides carry the memo's value (1.3 step 1).

### Tests (`tests/test_route_friction.py` new, under 30 s, no full `diagnose` except two coarse runs)

Identity on all five demo passes at 0.0237 and 0.0371 where the model accepts them (tolerance
1.2e-5, docstring cites section 0 item 4 (a)); the scan point 0.03 is not used as an identity;
reach statuses on S3 (force 1.10 times the force at 0.03: `ABOVE_MODEL_REACH`, the flattening
limit named) and F2 (force 0.15 times: `BELOW_MODEL_REACH`); the ±5 % ends against section 0
item 4 (b) within 0.5 percentage points; the 'auto' rule on F1 (Hitchcock out of reach, the
mattress root, Hitchcock refuses it); validation of every new key and the two changed rules (L1,
L2: every message names the key and says what is needed); kept-only-when-entered (a case
without the keys gives the same `inputs` as HEAD); L24 bit for bit; the memo: a schedule row
equal to the pass gets the same friction and stays the case pass; a failed back-out raises with
the plain message; the pass-records fallback (a record whose secant start is rejected now finds
the root; `tests/test_band_friction_identification.py` unchanged and green); `route_friction_words`
for every status with the three parts of L23 and no internal token. One coarse `diagnose` of a
three-pass fixture with forces in place of friction: the effective friction equals the back-out,
the block is JSON-safe (R3), the run time of the fill is in the hand-back.

### Documentation

Guide 8.5.1 (what it does, the model rule, section 0 items 2 to 4 from the test's numbers, the
pair reported only, the limits); 5 / 5.3 the keys; register `L-FORCE-01` (back-out from force,
search and tolerance), `L-FORCE-02` (one force, one unknown; the flow-stress dependence),
`L-FORCE-03` (model dependence; 'auto' rule), `L-FRIC-01` amended; gap-study row in section 11.

### Hand back

Contract check result; the fill's time on the fixture and on the demo route; changed artifact
paths (expected: `process.route_friction` added, nothing else).

---

## Package 2 — Set-up check: friction source per pass, roll contact, demo

### 2.1 Per checked pass (`setup_check.passes[].friction_source`)

Every checked pass gets one record: `friction_used`, `source` (`entered`,
`backed_out_of_logged_force`, `computed_closure`), the words of 1.3, and for a backed-out
friction the roll contact. Passes without a logged force read `entered` with the entered value
(added key in the set-up demo, declared).

### 2.2 Roll contact (section 0 item 5)

For a pass whose friction was backed out and whose own state has a converged roll stack (the
main result for the pass under study, its sub-state for the others; L15: a level that did not
converge is not read): `other_force_n` = `screw_load_n − strip_force_n` per level. When it is
above zero at any level (rolls touching or a bender share on the screws):
- `roll_contact.status` `ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT`; `upper_friction` = the
  friction used (backed out of the whole force), `lower_friction` = `friction_from_force` of
  (logged force − the largest `other_force_n` of the levels) on the same model; both with their
  forces; the interval is stated, not refined (O4);
- the pass's state was computed at the upper end: **one condition line at the top of that pass's
  table and in every sentence that names the pass's friction**: "computed at the upper end of the
  friction your force allows: the work rolls touch outside the strip, so part of your force went
  through the roll contact; the friction lies between 0.0284 and 0.0334". Rows, margins and the
  headline rule are unchanged (the headline stays among entered or published limits); no row is
  called clean on account of the friction;
- `other_force_n` at or below zero at every level: `ROLL_CONTACT_NOT_IN_FORCE` (the whole force is
  on the strip); a level not converged at all: `ROLL_CONTACT_NOT_ESTABLISHED` with the reason;
- no roll stack: `NOT_COMPUTED_FOR_THIS_PASS` and L25's sentence.
The lower end requires `other_force_n` to grow with friction (measured on F1 and F2 only, section
0 item 5): the basis says so.

### 2.3 Demo `scenarios/band_diagnosis_setup_check_forces.json`

The set-up demo with `sensitivity` null, every route row and the pass with `friction_coefficient`
null and `measured_roll_force_n` set to the screw load of the committed set-up demo rounded to
three figures (S1..S3 the strip force, F1 1.21 MN, F2 2.35 MN), `measured_provenance` "synthetic:
the screw loads the tool computes for the set-up demo at friction 0.03, rounded; not a mill".
Artifact pair `artifacts/band_diagnosis/setup-check-forces-demo.*` (expected about 70 s). The
expected figures: S1..S3 back to 0.03 within the rounding of the force (section 0 item 4 (b):
0.5 % of force is about 0.8 % of friction on S1), F1 about 0.031, F2 about 0.0334 with the
interval of 2.2. A test ties the guide's numbers to the artifact.

### 2.4 Report

The set-up part: per pass a line under the pass heading with the friction words (and the roll
contact condition where it applies); the causes-path report: in the process section a small table
"Friction of the route passes" when `process.route_friction` is supplied. The seven older reports
and the set-up demo report render byte-identically (code against code, SPEC24 A11 (f)) apart from
the declared line.

### Tests (`tests/test_setup_check_forces.py`, under 50 s, coarse two-pass foil fixture with the stack numerics 0.04 / 0.02 / 0.02)

The interval brackets the friction the fixture was built with (forces taken from a forward run
at a known friction, screw load from its stack); the condition line appears in every text of
that pass that names the friction and nowhere else; the three other statuses on stated values;
L15 (a non-converged level is not read); the report tests on the committed demo; no internal
token in visible text.

### Documentation

Guide 3.14 paragraph "Roll force in place of friction" with the demo's figures from the
artifact; 12 the report lines; register `L-FORCE-04` (screw load against roll-gap force; the
interval); the limitation of 8 (c) amended with the measured +11 %.

### Hand back

Demo time; the demo's interval on F1 and F2; changed paths (set-up demo: `friction_source`
added; new demo pair).

---

## Package 3 — App: the route with roll forces

### 3.1 The route question (`band_plain`, `route`, both paths: one list question)

- `Field` gains `hint` (text; `to_dict` adds it). Hints, each: what it is, where a plant gets
  it, a typical figure that is shown and never filled:
  - Pass name: "Your name for the pass, for example F2."
  - Entry / exit gauge: "From the pass schedule or the gauge readings before and after the
    stand."
  - Flow stress: "The strip's resistance to rolling in this pass, as your set-up model (level 2)
    uses it; not the roll force. Leave it empty if a work-hardening law is entered and used for
    every pass. For orientation: the product list's as-rolled tensile strengths, where published,
    are {lo} to {hi} MPa (vendor pages and excerpts); tensile strength is an indicator, not the
    flow stress." ({lo}, {hi} computed from `band_survey` at import; a test ties them.)
  - Friction: "The friction coefficient in the roll gap. No catalogue value exists; the demos use
    0.03 (assumed, not measured). Leave it empty if you enter the roll force you logged: the
    tool then backs the friction out of it."
  - Roll force (measured) (new field `measured_roll_force_n`, unit kN, optional): "The total
    roll force the mill displays for this pass (load cells), from the mill log. With it the
    friction may be left empty."
  - Entry / exit tension: "The reel or bridle tension divided by width and gauge; the mill's
    tension display."
  - Exit speed: "The strip speed at the exit of the stand; the mill's speed display."
- Flow stress and friction become `optional=True`. A row is checked after it is built
  (`answer_to_si`): a row with neither friction nor force, or without flow stress and no
  hardening law in use, raises `AnswerError` for `route` with "The other passes of the route,
  pass "{name}": needs a friction, or the roll force you logged (kN)" and/or "needs a flow
  stress (MPa), or a work-hardening law used for every pass (Your mill, group Hardening)".
- The help is reworded (fault 8 (d)): "Add the other passes of the route. The tool uses them for
  the 'thinner or thicker' pictures and the per-pass checks."
- Forward slip and torque stay case-file keys; the app shows them in the result when a case file
  enters them (O7).
- **Pins:** the causes path keeps three steps and the counts 31 / 44 / 223, 29 ask-first, 14
  groups, 139 group questions (SPEC24 A12 (b)): fields are not questions; a test asserts the
  pins and that the route's fields are the old eight in their order with the force inserted
  after friction. Phone (A12 (h)): one block per pass, each field labelled; the hints are one
  fold under the table ("What each column means"), the same on desktop and phone; no
  horizontal scroll at 390 px.

### 3.2 The pass under study

`case_from_answers`: when the route row that matches the pass under study (its gauges, flow
stress and tensions, `is_case_pass` of 1.4 without friction) has a force and no friction, and the
friction question's origin is `preset` (left at the typical value), the pass takes the row's
force (`measured_roll_force_n`, `measured_provenance` "entered in the band app") and its friction
is null; the friction question then shows "Backed out of the roll force you logged for route
pass {name} (see the result)". An entered friction (measured or estimated) is kept and compared
(L24). "Study this pass" copies the force with the other values. A friction backed out counts as
neither measured nor preset in the trust rule (`_trust`); a test (O6).

### 3.3 Result

Both result pages: per pass a line "Friction used: ..." with its source in the words of 1.3 and
2.2 (entered; backed out of your roll force, with model and flow-stress dependence; computed by
the friction closure; for the pass under study, "the typical value of the starting point, which
you left" when its origin is preset). Set-up path: under the pass heading of each tab, with the
roll-contact condition line. Causes path: a small view "Friction of the route passes" beside
"Friction from your pass records", only when `process.route_friction` is supplied. A case on the
half-space model with forces to back out announces the extra time from the row count before
running (section 0 item 7).

### Tests (`tests/test_band_app_route_force.py`, under 30 s, one live quick run)

The pins; the hints render and carry no internal token; the error message for every incomplete
row kind; round trip `case_from_answers(answers_from_case(c), c)` with forces; 3.2's rule both
ways; the result lines for every source; no "calibrated", "identified" or "measured friction" in
visible text.

### Screenshots

Desktop 1280 px and phone 390 px: the route table with one row on force, the hints fold open, the
error message, the set-up result tab of F2 with the roll-contact line, the causes-path view. In
the hand-back with their paths.

### Documentation

Guide 5.3 (the app's route) and the app section; register `L-APP-` row for the 3.2 rule.

---

## E. End (after package 3)

1. All three packages' test modules, `verify_tests.sh` with the new modules, `scripts/smoke.py`.
2. Every artifact pair regenerated; `verify_additive.py`: only `process.route_friction` (all),
   `setup_check.passes[].friction_source` (set-up and along-coil demos, if the latter carries the
   set-up block) added; the new demo pair; no score, standing, rank, leader, set-up row, margin,
   headline or window changes.
3. `check_installed_wheel.py`; register and docs regenerated; gap-study rows.
4. One end-to-end run in the app with the forces demo on both paths.

## O. Open points (each with the default this brief implements)

- **O1 Measured force = screw load.** Default: a logged force is the load-cell (screw) force and
  the roll contact is handled by the interval of 2.2. Alternative: a per-row choice "the force is
  on the strip only". Reason: plants display the load-cell force; the strip-only force is not
  observable.
- **O2 A starting figure for flow stress (the owner's decision).** Default: none is filled for a
  route row; the hint shows the catalogue's range as orientation; the existing button fills the
  pass under study only, recorded `estimated`. Alternative: a per-row button "use the product's
  typical figure (estimated)" with a per-row origin note. Reason: the catalogue figure is the
  finished product's tensile strength (19 of 27 products: an assumed 180 MPa), not a per-pass
  flow stress, and a 5 % flow-stress error is a 6 to 12 % friction error (section 0 item 4 (b)).
- **O3 Force and slip together.** Default: the pair (friction and flow stress) is reported beside
  with its spread, never used. Alternative: use the pair's flow stress where none is entered.
  Reason: a 10 % slip error moves the flow stress 2 to 12 % and the pair absorbs the model's own
  error (section 0 item 3).
- **O4 Refined friction where the rolls touch.** Default: the interval, computed at the upper
  end, stated. Alternative: an announced step that solves the screw load through the roll stack
  (about three lean states per touching pass, 9 to 10 s each).
- **O5 A pass with no friction after the back-out.** Default: the run stops with a plain message
  naming the pass. Alternative: the pass is left out of the route with that reason. Reason: a
  route with a silent hole would change what the set-up check covers.
- **O6 The pass under study.** Default: 3.2 (its route row's force is used when its friction was
  left at the typical value); `pass.mean_flow_stress_pa` stays required. Alternative: a pass-level
  force question (changes the pinned counts).
- **O7 Slip and torque in the app.** Default: case-file keys only. Alternative: two more optional
  route fields (a longer phone block).
- **O8 `use_computed_friction` with logged forces.** Default: the closure fills the friction as
  today and the back-out is shown beside. Alternative: the logged force wins over the closure.
