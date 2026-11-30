# SPEC25 — Phase 4b: along the coil (thread, ramps, run, slow-down, tail)

Repository `/home/user/PhysicRollModel`, planned against commit `a376a21` ("SPEC24: reviewer's
amendments A1 (open points) and A2 (speed law)"), while Phase 4a (SPEC24) is being built. Nine
work packages, executed one at a time in the order given, each leaving the repository green. A
coder reads section R (rules), section 0 (what the planner measured) and then ONE package; nothing
else in this brief is needed for that package. Do not commit or push. Do not touch `docs/dev/`
(package 9 edits only `docs/dev/gap-implementation/app-page-sources/`, as SPEC24 package 10).

Sources of every new fact: the transitions research
[`transitions-models-and-open-data.md`](../../research/band-screening-2026-11/transitions-models-and-open-data.md)
(ids `TR-...`, cited `TR Part n`, its scripts in `docs/dev/gap-implementation/prototypes/transitions-research/`),
the Phase 4 repository report
[`phase4-repo-and-framing.md`](../../research/band-screening-2026-11/phase4-repo-and-framing.md)
(cited `P4R Part n`), earlier ids of the same folder as printed there (`P3-`, `P4-`, `PK-`, `TM-`,
`LC`, `BF-`), SPEC24 (the Phase 4a contracts, cited `SPEC24 package n`), what this brief derives
(`[derived in SPEC25]`) and what the planner computed (`[computed, s41/p4b/<script>]`). Nothing else
is a source. No network. Tags are copied as printed and never upgraded.

## Scope and the owner's decisions (fixed; not reopened here)

The owner asked why threading, acceleration, deceleration and tail-out cannot be built from open
data. The research answer (TR "The judgement, phase by phase"): the equations exist and most can
be coded from print; open data to check them exist for one piece only, the steady speed effect on
force and forward slip, on steel, on a pilot mill [TR-BOE20 FT]; no public time series of any cold
or foil mill through a thread, a ramp or a tail-out exists. The owner decided: Phase 4a first, then
this phase, in sequence. This phase builds the research's ranked items 1 to 6 and the report/app
block:

1. **Coil timeline** (TR rank 1).
2. **Reel torque and tension budget through the ramps** (TR rank 2; fills register row L-LIM-02).
3. **Speed-effect benchmark and selectable friction-against-speed law** (TR rank 3).
4. **Bearing oil-film term** as an optional input, off unless coefficients are entered (TR rank 4).
5. **Roll crown and bending along the coil** (TR rank 5).
6. **Tail estimate** (TR rank 6; turns L-COIL-16 from "not assessable" into a stated loss of margin).
7. **Report and app**: one "Along the coil" block in the set-up check of Phase 4a, on the same
   card pattern; no new step.

**Out of scope, said in the guide, the report and the app wherever the block appears:** the gauge
of the strip head at thread speed for foil and tail pinching or fold-over (TR: "not buildable
without plant data": the foil roll-gap models stop at thread-speed friction, L-BITE-11, and no
pinching model for cold strip exists); a full reel-span-gap time simulation (TR rank 7) and a gauge
loop with speed-dependent delay (TR rank 8), both later.

Rules fixed by the owner for everything the tool shows: no verdict; ranges where a result rests on
an unfitted input; both estimates where the tool has two; a limit of the model's own range marks,
it does not block; nothing may read as a validated result. **A check against steel proves the form
of a law, not its size for aluminium foil**: every sentence that uses the benchmark keeps that
distinction (R21).

### Where the cut was changed, and why (measured, section 0)

- **One shared package of speed states (package 3) is added** between the timeline and its three
  consumers. The reel budget (main-drive torque at thread speed), the crown transient (the heat
  history) and the tail estimate (gauge at a held screw position) all need the same quasi-static
  roll-gap state at each speed and estimate. Built once, with one identity test (L8, L9), instead of
  three copies; it is the p07 sweep of P4R 5.2 made an engine helper.
- **The benchmark is planned as "friction backed out from one measured signal, the other signal
  predicted"**, not as a fit of force or slip curves (what the research did, TR Part 4). Section 0
  item 1: the sheet model cannot give the measured force and the measured slip with one friction on
  thin hard strip, and on thick soft strip its force trend has the wrong sign (no rate term). A
  curve fit would hide both; the back-out records them.
- **No rate term is added** (TR rank 3 lists "optional rate term"). The repository's copy of
  TR-BOE20 has no rate law for the steel strips, so nothing could be checked; the benchmark records
  the sign discrepancy and names L-DYN-10.

## Packages

| # | Package | What a user gets | Depends on | Size (lines with tests and docs) |
|---|---|---|---|---|
| 1 | Contract check; speed-effect benchmark; selectable speed law | The ten-minute check that Phase 4a's names are as built; four `TR-BOE20-*` benchmark cases in `python -m physicroll.benchmarks` (friction backed out from slip and from force, the other signal predicted, law forms fitted); `tribology.speed_law` (plateau plus exponential, power) as a third speed estimate beside SPEC24 package 8's two ends | SPEC24 8 | 750-950 |
| 2 | Coil timeline | Input `setup_check.along_coil`; per pass the phases thread, tension on, ramp up, run, slow-down, tail, heel with times, lengths, shares; the slow-down trigger radius | SPEC24 4 | 500-650 |
| 3 | Speed states through the coil | Per pass and estimate, the roll gap re-solved at each speed from thread to run speed as if steady: force, slip, torque, power, heat, strip temperature, gauge at the run screw position (open gap and kiss spring), screw move and entry tension that would hold the gauge | 1, 2, SPEC24 5, 6 | 600-800 |
| 4 | Bearing oil-film term | Optional `along_coil.bearing_oil_film` in two printed forms; with it, a second gauge estimate in every speed state | 3 | 250-350 |
| 5 | Reel torque and tension budget | Torque balance per reel and phase with coil inertia and loss torque at both coil radii; motor torque, power and speed against new reel-drive limits; tension error through the ramps (two estimates) and the gauge error it leaves; the lowest tension that can be held during a ramp; main drive at thread speed | 2, 3 | 700-900 |
| 6 | Roll crown and bending along the coil | The roll temperature transient through the timeline (per speed estimate), the roll stack re-solved on the crown of each recorded time, bending needed against the bender range, kiss on and off | 2, 3, SPEC24 5 | 700-900 |
| 7 | Tail estimate | Per pass, entry tension falling to zero: force, gauge at the run screw position (two estimates), the linear estimate beside, the entry-span trough threshold; against the product's tolerance | 3, SPEC24 6 | 350-450 |
| 8 | Report: "Along the coil" | One block in the set-up part of the HTML report: timeline, speed states, reels, crown and bending (one chart), tail, out-of-scope statement | 2-7 | 350-450 |
| 9 | App: "Along the coil" card | One card on the set-up result page; one add-on group "How a coil is run" in "Your mill" on the set-up path; reel-drive fields in the existing mill-limit group | 1-8 | 450-600 |

Total about 4,650-6,050 lines. Then section E (end of phase) and section O (open points).

## Reviewer's amendments

These hold over the packages below.

- **A1, open points.** The defaults of section O are accepted as written, with one exception:
  **O1.** Before package 1 is built, a short research pass transcribes the strip tensions and
  the torque column of the four TR-BOE20 tests from the thesis (appendix E), with their read
  tags. If they are obtained, package 1 uses them and the benchmark verdicts are decided again
  on the real tensions; if not, the default (assumed tensions, torque without a reference)
  holds and the benchmark says so.
  **Done on 2026-11-25: obtained.** The transcription is
  `docs/dev/gap-implementation/prototypes/transitions-research/boe20/` (`boe20-tables.md`,
  `boe20_tables.json` in SI units, the build-and-check script; 0 mismatches against the
  thesis's own derived quantities). For all four tests, every row [FT, Tables E.21, E.39, E.24,
  E.42]: entry tension 113 to 122 MPa and exit tension 179 to 200 MPa on the thin strip (tests
  5B, 10B), 37 to 45 MPa and 115 to 120 MPa on the thick strip (tests 6, 11); torque as the mean
  of the two rolls, per roll and per metre of strip width. Package 1 therefore reads the
  benchmark from that file, not from `tr_checks.py`, and section 0's benchmark numbers are
  re-run on the real inputs before the verdicts are written. Three things section 0 assumed are
  wrong for this table: the tensions are not 100 MPa; the strip is 75 mm wide in tests 5B and
  10B (100 mm in 6 and 11); the exit gauge varies from row to row (it is computed from the
  elongation, not measured). The table has three rows `tr_checks.py` left out (two repeats at
  about 22 m/min and one row of test 11 flagged as not steady): the repeats are used, the
  not-steady row is listed and left out of the fit. Not printed in the thesis, so not to be
  assumed silently: a strain-rate term, the roll material, the method and uncertainty of the
  forward-slip measurement, motor power.
- **A2, wording that follows from the benchmark.** The sheet roll-gap model does not reproduce
  the steel table: a recorded discrepancy on the thin hard strip and a force trend of the wrong
  sign on the thick soft strip (no rate term). No sentence of this phase may say that the
  benchmark supports the tool's speed results. What it supports is the form of the
  friction-against-speed law backed out from measured slip.
- **A3, Phase 4a as built (read SPEC24 amendments A3 to A12 before any package).** Phase 4a
  was built after this brief was written, and several things this brief assumes came out
  differently. Where this brief and SPEC24's as-built amendments differ, the as-built state
  holds; package 1's contract check (1.0) records the names. The points that change this
  brief's text:
  (a) **Speed ends are not a range.** SPEC24 A10: exit speed, oil inlet temperature and roll
  roughness are computed at named ends (`friction_held`, `placeholder_law`, `load_sharing_law`),
  each with its own cells, window and words; nothing is merged into a range. A law entered under
  `tribology.speed_law` is therefore one more named end ("friction from the law you entered"),
  not a third estimate of a range. Every sentence of 1.2 that says "the range covers" is
  reworded to the pattern of the once-per-pass sentence of SPEC24 A10 (c): each end is one
  assumption, a mill can lie outside all of them. An entered law is the user's own statement
  about the mill, and the sentence says so with its provenance; it is still not checked by the
  tool.
  (b) **The helpers** are `band_process.offset_friction_law` and `offset_friction`; the strip
  heat share follows the same offset form through `diagnose(heat_share_anchor=...)`.
  (c) **Cost.** One more end adds the stencil and window states of the three settings (18
  states, about 50 s on the set-up demo); the hand-back of every package that adds states
  reports the count and the time.
  (d) **Window and cell statuses** are those of SPEC24 A9 and A10 (`NO_LINK_IN_MODEL`,
  `CHECK_STATE_LOST_A_ROW`, `USED_UP_AMOUNT_NOT_KNOWN`, `NOT_ESTABLISHED`, `ALREADY_OUTSIDE`);
  a bending need beyond the entered bending range is "outside the limit by an amount not
  known" (A9 (h)). Packages 5 and 6 use these and add none without need.
  (e) **Presentation.** The report's set-up part and the app's set-up path exist as SPEC24 A11
  and A12 describe (one pass at a time, a margin bar per check, the sensitivity run as its own
  announced step, plain names for the roll model's two estimates from
  `setup_check.passes[].estimate_names`). Packages 8 and 9 extend those; they do not add a
  second design. Anything that costs minutes is offered as its own announced step with its
  cost, never run with the table.
  (f) **Review rules that came out of Phase 4a** and hold here: headline only among entered or
  published limits, computed-limit margins beside and labelled; no share of a limit above
  100 %; a state that failed, lost a row or has no link is never reported as a clean result; a
  check of a declared missing link holds within rounding, measured; with computed friction the
  friction fixed point is solved tighter than the differences taken from it; no internal code
  in user text (a test fails on a token in capitals with underscores).
- **A4, package 1 as built.** New: `physicroll/boe20_data.py`, `tests/test_benchmarks_boe20.py`,
  `tests/test_speed_law.py`. No committed artifact changes except three corrected sentences in
  the set-up demo (item (h)).
  (a) **Contract check (1.0), as built.** C1: `diagnose(case, *, path='diagnosis', lean=False,
  setup_forces=False, heat_share_anchor=None)`; call with `path='setup', lean=True`;
  `result['path']` is `'setup'` or `'setup_lean'`. C2: `setup_check.section(case, result,
  gauge_forces=None)`. C3 as the brief, plus `passes[].estimate_names`. C4:
  `per_pass_engine` holds a list `passes[{label, status, ...}]` (statuses `CASE_PASS`,
  `COMPUTED`, `FAILED`, `NOT_SELECTED`), not a map by label; workers input
  `setup_check.per_pass_workers`. C5: the main result has
  `width.roll_stack.levels.<level>.feedback_stiffness_per_width_pa` and
  `levels.<level>.kiss_stiffness.kiss_stiffness_mean_gauge_n_m`; **the sub-states do not carry
  the feedback stiffness: package 6 adds it (additive).** C6: `gauge_tolerance.passes[]` with
  estimates `gap_open`, `rolls_touch`, `rolls_touch_other`; code in `setup_targets.py`. C7:
  `targets_used` is a list of records (`class`, `name`, `value`, `unit`, `judged_by`,
  `origin`). C8: `offset_friction(trib, case, bite, u, trib_at=None, grouped=False)`; ends
  `friction_held`, `placeholder_law`, `load_sharing_law`. C9 as the brief (17 status words).
  C10: `band_report._setup_path_report`, `band_plain.WAYS_IN`, `setup_view`,
  `setup_sensitivity_view`. C11: register 2.14 runs L-SET-01 to L-SET-12. C12 present.
  (b) **The steel benchmark on the real inputs.** Four cases `TR-BOE20-5B`, `-10B`, `-6`,
  `-11` with every row's printed tensions, the widths (75 / 100 mm) and exit gauges; the repeat
  rows near 22 m/min used; the not-steady row of test 11 listed and left out. **All four
  verdicts are `RECORDED_DISCREPANCY`** (the brief's `INDICATIVE_ASSUMED_INPUTS` for tests 6 and
  11 does not survive the real tensions). Thin hard strip: force at the slip friction 0.94 to
  1.27 of measured; one friction does not give both signals; the slowest rows are out of the
  model's reach (5B at 98 m/min and below, 10B at 47.5 and below). Thick soft strip: force 0.75
  to 0.90 of measured, slip at the force friction 1.2 to 2.5 times measured, and the model's
  force falls with speed (3 to 6 %) where the measured force rises (11 to 13 %): no rate term.
  Torque is compared (0.55 to 0.97 of measured). The 0 MPa run is dropped. The planner's
  numbers on assumed tensions are superseded (5B fastest friction from slip 0.0285, was 0.0383).
  (c) **Law forms** (friction from slip, fitted against roll speed): plateau plus exponential
  with e-folding speeds 0.736 to 1.98 m/s and rms 0.33 to 2.25 %; power law rms 2.95 to 12.1 %.
  (d) **Wording.** Every sentence naming TR-BOE20 carries "steel", "pilot mill" and the clause
  "this shows the form of the law, not its size for aluminium foil"; the `LIMITATIONS` line ends
  "they are not a check of the tool's speed results" (A2). The steel sentence says the fits are
  against roll speed and that the entered law takes the strip exit speed.
  (e) **`tribology.speed_law`** (kept only when entered, so results without it are unchanged):
  one more named end on the exit speed only ("friction from the law you entered"); oil
  temperature and roughness are not run at that end and the sentence says so; statuses
  `OUTSIDE_LAW_RANGE` and `BITE_REFUSED` with no state run; the once-per-pass sentence adds that
  the law is the user's statement about the mill with its provenance, not checked by the tool,
  and that a mill can lie outside every end, this one included. The speed-change row takes the
  entered end as one more named estimate.
  (f) **`chatter.converged_bite_state`** (public wrapper for the benchmark) reaches the fixed
  point with secant steps and falls back to the existing damped iteration; the two agree to
  9e-11 in force; no existing caller changed. `run_all`: 41.9 s before, 1.5 s added.
  (g) **App:** the heading above the friction ends comes from `band_plain`
  (`friction_ends_heading`), so three or four ends read correctly; changed without a
  screenshot: **package 9 shows a result with an entered law, desktop and phone.**
  (h) **A Phase 4a fault fixed:** `setup_check._g` printed "-0." or dropped digits for values
  below 1e-4; it now gives three significant figures at any size, "0" for zero and never a
  minus zero. Three committed cell sentences in the set-up demo change (declared):
  `sensitivity.cells[31|97|130].words`, values of the coil-locked gauge-mark row that were cut
  to one or two figures.
  (i) Register: L-COIL-RUN-01 new, L-FRIC-01, L-DYN-10 and L-SET-11 amended, 23 benchmark rows
  added to the generated block. Not changed: `foil_gauge._g` (`.4g`, can print an exponent).
- **A5, package 2 as built (the coil timeline).** New: `physicroll/coil_course.py`,
  `tests/test_coil_course.py` (29 tests, no engine, under 1 s), `tests/test_along_coil.py` (13
  tests, about 11 s), `scenarios/band_diagnosis_along_coil.json` and the pair
  `artifacts/band_diagnosis/along-coil-demo.*` (the set-up demo's case with `along_coil` added
  and `sensitivity` null; about 57 s). The set-up demo gains two added keys
  (`inputs.setup_check.along_coil` null, `setup_check.along_coil` not supplied). As built:
  (a) the block `setup_check.along_coil` is formed last by `setup_check.along_coil_block` inside
  its own guard; when the table section fails, `band_diagnosis._setup_check` still forms it, so
  neither takes the other down. Keys: `status`
  (`ALONG_THE_COIL_SCREENING_NOT_A_VERDICT`), `not_supplied`, `pass_choice`, `pass_labels`,
  `passes` (a map by label: `label`, `pass_name`, `status`, `timeline`), `inputs_used` (key,
  plain name, value, unit, entered or fallback), `missing`, `roll_start`, `provenance`, `basis`,
  `flags` (`ALONG_COIL_CHECKED`, also a top-level flag), `limitations`, `ramp_sentence`,
  `statement`, `sentences`, `out_of_scope`. **Packages 3 to 7 add their own keys beside
  `timeline`** (`speed_states`, `reels`, `crown`, `tail`) with their sentences and basis lines;
  (b) pass statuses: `COMPUTED`, `RUN_SPEED_NOT_REACHED` (triangular profile),
  `NOT_COMPUTED_NEEDS_INPUT` (with `missing`), and three the package text does not name:
  `NOT_COMPUTED_SPEED_ABOVE_RUN`, `NOT_COMPUTED_COIL_TOO_SHORT`, `NOT_A_CHECKED_PASS`; plus
  `FAILED`;
  (c) phases `threading`, `tension_on`, `ramp_up`, `steady`, `deceleration`, `tailout`, `heel`;
  shares are of the whole coil with the heel's exit-gauge equivalent as the last phase, so the
  phases add up to the coil (run share on the demo 99.37 %; section 0 divided by the rolled
  strip, 99.41 %);
  (d) demo, F2: 39 700 m of exit strip, 4 090 s from threading to the end of the tail, ramps
  19.4 s and 99.9 m each, the slow-down starting at an entry-coil radius 2.47 mm above the core
  (82.5 wraps), a heel of 15.7 m in exit-gauge terms: the worked numbers of section 0 item 3;
  (e) `passes` as a list must be in rolling order; passes between two listed ones are followed
  for the mass chain and not shown; the pass under study takes the case pass's exit speed,
  other passes their schedule exit speed; half of `kinematics.entry_coil_diameter_m` is used
  only when the first pass of the block is the pass under study; a ramp given as a time in a
  short coil uses the rate that time gives at the run speed;
  (f) `bearing_oil_film` must be null until package 4; `roll_start` and
  `inertia_compensation_error_fraction` are validated and kept for packages 5 and 6;
  (g) report: a plain block (statement, ramp sentence, phase table, sentences, out-of-scope
  list); the app ignores the block until package 9 (tested);
  (h) a fault of package 1 fixed: `limitations.REGISTER_ID` matched only one-word ids, so
  L-COIL-RUN-01 was invisible to the uniqueness and flag tests.
  Register L-COIL-RUN-02 new, L-LIM-02 amended; the README counts eight demos.
- **A6, packages 3 and 4 as built (speed states; bearing oil film).** New:
  `physicroll/coil_states.py`, `tests/test_coil_states.py` (20 tests, about 30 to 37 s). Only
  the along-coil demo changes, by added keys (`passes.<label>.speed_states`,
  `bearing_film_sentence`, eight sentences). As built:
  (a) per pass of the block, the roll gap is solved at thread speed, the run speed and 0.1,
  0.2, 0.4, 0.6, 0.8 of the run speed above thread speed, at each friction end as built
  (`friction_held`, `placeholder_law`, `load_sharing_law`, an entered law), through the same
  helper the sensitivity run uses (`end_job`); with computed friction every end takes its
  friction from its law, the fixed point is not solved again at each speed (basis);
  (b) **a state has two readings and they are never mixed.** `held_gauge`: the roll force with
  the gauge held at the run gauge (`force_n`) and the screw move that takes, per gauge response
  (`screw_move_m`); the state's top-level force, slip, torque, power and heat are at the run
  gauge. `held_screw`: per gauge response (`gap_open`, `rolls_touch`) the exit gauge, its change
  and the roll force at that response's own solution, with `roll_contact_share_of_a_screw_move`.
  The gauge equation solved is `(M + K)(h - h_run) = F(h) - F_run`. The table and every sentence
  label which reading a number belongs to; a test checks that the force beside a held-screw
  gauge satisfies that response's gauge equation;
  (c) demo, F2: with friction held the same state at every speed (force 1.84 MN; only power
  and heat change). With the placeholder law the foil model refuses the pass below 4 m/s
  (friction reaches the shear strength); at 4, 6, 8 m/s: held gauge 5.38, 3.49, 2.49 MN with
  the screw closing by 1.53 mm, 715 µm, 282 µm; held screw 26, 18.1, 9.46 % thicker with the gap
  open (force 1.85 MN) and 19.6, 13.2, 6.68 % with the work rolls touching (2.35, 2.18, 2.01
  MN). A sentence says the screw moves are mill-modulus arithmetic on an unfitted friction law
  and not set-up values; another says the thread-speed states are not the gauge of the strip
  head while threading, which stays not computed (package 2's out-of-scope statement holds);
  (d) the prototype's F1 row at 9 m/s on the placeholder end is reproduced (friction 0.036956,
  force 1653.7 kN, gauge +13.385 % with the gap open; +10.14 % with the rolls touching against
  the prototype's +10.18 %, from the coarse fixture's kiss stiffness);
  (e) statuses: per state `COMPUTED`, `BITE_REFUSED`, `OUTSIDE_LAW_RANGE`; pass statuses
  `NOT_COMPUTED_NO_STATE`, `NOT_COMPUTED_SPEED_ABOVE_RUN`; the entry tension that would hold
  both gauge and screw (`entry_tension_to_hold_gauge_and_screw`: `FOUND`,
  `NOT_ATTAINABLE_BELOW_FLOW_STRESS`, `NOT_ATTAINABLE_ABOVE_ZERO`, `SEARCH_REFUSED`) is in the
  result and in no table or sentence;
  (f) **values between grid speeds are not interpolated.** Measured worst case of a straight
  line between grid points: 4.25 % of the force (F2 at 5 m/s, just above where the model
  refuses) and 0.0015 of the gauge change. **Packages 5 to 7 decide whether they need more
  points before they use a value between grid speeds;**
  (g) cost: 14 states and about 4 s on the demo (59.6 s in all);
  (h) package 4: `along_coil.bearing_oil_film` (two forms, strict validation, a curve is not
  extrapolated: `OUTSIDE_ENTERED_CURVE`); each state gains `held_screw_with_bearing_film` and
  `held_gauge.screw_move_with_bearing_film_m`, zero at the run state; the sentence that the
  film is not included appears once per block when it is not entered; the demo does not enter
  it; a test fixture does (the strip gets thinner as speed rises);
  (i) side task from the end of Phase 4a: `tests/test_band_coil_winding.py` (53.6 s alone) is
  split into itself (12 tests, about 25 s) and `tests/test_band_coil_winding_section.py` (7
  tests, about 27 s); no test changed.
  Register L-COIL-RUN-03 and L-COIL-RUN-04 new.
- **A7, package 5 as built (reel torque and tension budget).** New:
  `physicroll/reel_budget.py`, `tests/test_reel_budget.py` (30 tests, no engine). Artifact
  changes: `mill-data-demo` and `setup-check-demo` gain the two `inputs.mill_limits` drive keys
  (three committed results carry `mill_limits`, not six), the two demos with reels gain
  `gear_ratio_entered`; the along-coil demo gains `passes.<label>.reels` and 27 sentences, and
  its provenance text changes (declared: two paths). As built:
  (a) `mill_limits.entry_reel_drive` / `exit_reel_drive` as the package text; per reel and
  phase of the timeline the motor torque with its tension, inertia and loss parts against the
  entered limits, in the frames named in every key and sentence; a missing limit reads "not
  checked: needs ..."; the loss torque is included only when both loss keys are entered;
  (b) **the gear ratio never defaults.** `foil_gauge.validate_reels` adds
  `reels.<side>.gear_ratio_entered`; the reel budget takes the drive record's gear ratio, else
  the reel record's only when it was entered; with neither the reel reads
  `NOT_COMPUTED_NEEDS_INPUT` and shows only what does not depend on it, at the reel shaft
  (`points_without_drive`: tension torque, reel speed, the coil's own inertia and inertia
  torque); everything at the motor shaft, the tension error, the lowest tension held and the
  gauge error are withheld. Two entered values that differ are refused; an entered drive value
  beside a reel record without one is accepted and the basis says the gauge loop still reads
  that reel as a direct drive (an older default, now a part-4 register row). The guided app has
  no gear-ratio question: **package 9 adds it or the reel rows stay "not computed" in the app**;
  (c) the tension error through a ramp at two estimates: without inertia compensation, and
  with compensation as the user's `inertia_compensation_error_fraction` or, failing that, the
  band one foil-mill listing states (±3 % of the set tension), worded "that listing's figure,
  not this mill" (the word "accuracy" is in the forbidden list); the lowest tension held is
  computed by the tool, shown beside the entered minimum and never a headline; with the
  listing's band none is formed;
  (d) the gauge error the tension errors leave, both tension estimates and both gauge
  responses, against the product's tolerance on the final pass only, with the status carrying
  "during the ramp only, over {L} m of strip, at a held screw position, no gauge control
  credited"; not added to the thickness budget;
  (e) the main drive at the grid speeds of the speed states, per friction end, in the "gauge
  held at the run gauge" reading, no interpolation, refused states named; its own inertia
  torque is not modelled and the sentence says so;
  (f) worked numbers of section 0 item 6 reproduced in closed form (rewind at 0.45 m: J 256.1
  kg m², 408.2 and 284.6 N m, 632 N; at the core 1111 N; unwind at 0.5 m 439 N). On the demo
  the timeline's own radii apply: rewind speeding up from the bare core 1.11 kN (122 % of the
  set tension: "the strip would go slack"), slowing down 0.731 kN (80.5 %); unwind 0.438 kN
  (32.1 %) and 0.662 kN (48.4 %); gauge error while speeding up 19 % / 13 % without
  compensation and 0.562 % / 0.385 % with the listing's band;
  (g) the along-coil demo enters `gear_ratio: 1.0` in both drive records, labelled "a direct
  drive is assumed for both reels so that the reel rows can be shown; not a mill"; the set-up
  demo scenario is untouched.
  Register L-LIM-02 rewritten, L-COIL-RUN-05 new.
- **A8, package 6 as built (roll crown and bending along the coil).** New:
  `physicroll/coil_crown.py`, `tests/test_coil_crown.py` (about 39 s on 3.12) and
  `tests/test_coil_crown_refinement.py` (about 41 s; one module ran 58 s, so it is split).
  Artifacts: the along-coil demo gains `passes.<label>.crown` and 13 sentences; the along-coil
  and set-up demos gain eight feedback-stiffness keys in the per-pass sub-states (C5); nothing
  else changes. As built:
  (a) per pass and friction end: the bite heat along the timeline (threading and tension-on at
  thread speed, each ramp in 10 parts, run, tail) drives `roll_thermal.simulate` from a cold or
  steady start; the roll stack is re-solved at the phase boundaries and at the first recorded
  times at which the crown has moved by each further eighth of its range
  (`band_roll_stack.along_history`, both levels), with the bending for a flat strip against the
  bender range;
  (b) **heat is solved at every segment speed, for every end, not interpolated** (measured:
  with friction held heat over speed is constant to 2e-16; at the placeholder end interpolation
  misses by up to 0.85 %); `coil_states.PassStates` is split into `solve()`, `heating()` and
  `heat()` and the speed states stay bit-identical; the extra speeds are this part's
  `heat_history`, package 3's grid is unchanged;
  (c) **at a law end the bite is derived at every stack time** (measured: keeping the run
  state's strip stiffness and half-length with the law force is off by up to 23 kN per chock,
  above the package's 1 kN mark); the run's feedback stiffness is kept;
  (d) the stack solve holds the centre gauge: the "gauge held at the run gauge" reading; an end
  with a refused state anywhere on the timeline is not formed and names the speeds; an entered
  bite heat makes the pass not assessable here (the heat is not known at other speeds);
  (e) row statuses `WITHIN_RANGE`, `OUTSIDE_AMOUNT_NOT_KNOWN` (the search runs over the entered
  range, so "outside by a known amount" cannot occur), `NO_RANGE_ENTERED`, `NOT_ASSESSABLE`;
  the summary over time names times and phases; kiss changes are intervals between consecutive
  stack times;
  (f) identity: `along_history` on the steady growth gives the section's kiss force and
  bending exactly, both levels. Refinement, measured (tests allow ten times): time step halved
  1.61 nm and 9.9 N; 20 ramp parts 1.13 nm and 7.2 N; sixteenths against eighths 35 to 50 N at
  new times; cold against steady start at the run end 0.014 nm;
  (g) demo, F2, friction held, cold start: 14 stack times, the crown grows from 0 to 5.32 µm
  (7.6 % of the steady crown at the end of speeding up); the bending for a flat strip moves from
  354 to 303 kN per chock (357 to 306 at the other level), 7.96 % of the entered range of -250
  to 400 kN; the closest approach to the upper end is 45.6 kN (42.6 kN) at the cold start,
  during threading; the work rolls touch outside the strip at every time computed. The
  placeholder end is not formed (refused at 0.3 to 2 m/s). These are section 0 item 5's numbers;
  (h) cost: about 27 s for the part, the demo 84 s alone (64 s before); no switch key was added
  (under the 60 s mark); jobs go through `setup_check.run_jobs` (one transient job per pass and
  end, one stack job per pass, end and level);
  (i) report: a table per end and level and a small chart of crown and bending against time,
  points only where computed, phase boundaries dashed. **For package 8:** the bending chart
  shows no bender range end; draw the range end where it is within sight or say how far it is.
  Not followed along the coil: the third level (entry-tension feedback).
  Register L-COIL-RUN-06 new.
- **A9, package 7 as built (the tail estimate).** New: `physicroll/coil_tail.py`,
  `tests/test_coil_tail.py` (18 tests, about 23 s). Only the along-coil demo changes, by added
  keys (`passes.<label>.tail`, eight sentences). As built:
  (a) per pass and friction end, at the tail speed, the entry tension at 100, 50, 25, 10, 2 and
  0 % of its run value, each fraction solved on its own through `coil_states.PassStates.solve`
  (`derive=False`: nominal solves; `pass_ends()` is the one rule for which ends a pass has); a
  refused fraction reads refused, alone;
  (b) two readings, labelled as in the speed states: gauge held at the product gauge (roll
  force, screw move) and screw held at its run position (gauge change per gauge response, each
  with its own force);
  (c) the linear estimate from the gauge budget's entry-tension elasticity is shown beside the
  re-solved value (friction-held end only); measured: off by 0.32 to 0.36 % at a fraction of
  0.98, falling by four when the step halves (curvature); the tail's elasticities equal the
  gauge budget's exactly;
  (d) the entry-span trough threshold as a share of its run value (the square root of the
  fraction, within four floating-point spacings; one measured); at zero tension "no threshold";
  where troughs start is an interval of the grid when a lateral stress is entered or computed,
  else "not known";
  (e) against the tolerance, final checked pass only: an interval of the grid per end and
  response; the status reads "at the tail only, over {L} m of strip, at a held screw position,
  no gauge control credited: ..."; the length is the tail phase (the heel is not rolled); not
  added to the thickness budget;
  (f) once per pass: "This is the roll gap solved as if steady at each tension; how fast the
  tension falls is not modelled." and "It is a sweep of the entry tension only: what the strip
  does when its end leaves the entry coil (tail pinching and fold-over) is not computed."; the
  out-of-scope statement of package 2 is unchanged;
  (g) demo, F2, friction held: at no entry tension the roll force with the gauge held is 2.05
  MN (11.4 % above the run); with the screw held the strip comes out 3.71 % thicker with the gap
  open and 2.54 % with the work rolls touching; against ±3 % the gap-open response leaves the
  tolerance between 10 % and 25 % of the entry tension and the other stays within; the trough
  threshold falls to 70.7, 31.6 and 14.1 % at 50, 10 and 2 %. The placeholder end is refused at
  every fraction (thread and tail speed 0.3 m/s). These are section 0 item 7's numbers;
  (h) cost: 12 states, under 3 s; the bearing film is not included in the tail (basis).
  Register L-COIL-16 rewritten with the demo's 3.71 % (a test ties the two), L-COIL-RUN-07 new.
  **For packages 8 and 9:** the label reads "at the product gauge" here and "the run gauge" in
  the speed states: use one wording for the held-gauge reading across the part.
- **A10, package 8 as built (the report part "Along the coil").** Presentation, with two small
  changes in the calculation modules it led to. Tests `tests/test_band_report_along_coil.py`
  (33 tests, about 2 s, from the committed demo). The part is about 2 260 px tall at 1280 px
  with the timeline open and the other parts folded (about 11 100 px before). As built:
  (a) the top box: the statement "A screening of one coil run from the values entered: not a
  record of the mill and not a verdict.", the ramp sentence, then per pass six lines with word,
  mark and colour: the coil; the roll gap at lower speed; the reels; the main drive; crown and
  bending; the tail; then the friction-ends box with the steel sentence and its clause, and a
  legend of the kinds used. A new kind "computed, no limit" marks lines that have nothing to
  compare with; "no comparison" stays for rows where a limit was looked for and none exists;
  (b) headline rule: the reels line marks entered reel-drive limits only and says when none
  are entered; the main drive has its own line with its closest entered limit per friction end
  and what is not entered; values the tool computes itself (the tension error, "the strip would
  go slack") are worded "computed by the tool";
  (c) charts, each drawn from the rows of its table (points carry the row values, tests compare
  them): the timeline as the whole coil plus the first and the last 100 s magnified, each with
  its own time axis; bending for a flat strip against time, both levels under their plain
  names, with the bender range end drawn where it is within the plotted span and stated with
  its distance where it is not, and the crown on its own panel; the tail's gauge change against
  entry tension with the linear estimate dotted and the tolerance line. One chart per formed
  friction end; an end that is not formed is named with its reason, never drawn; no band over
  ends;
  (d) each part behind its own fold; the two readings in separate tables; the entry tension
  that would hold both gauge and screw in its own table; the out-of-scope statement visible at
  the end; the part also renders in the report of a set-up-path result;
  (e) changes in the calculation modules: `coil_tail` words its held-gauge reading "if the
  gauge is held at the run gauge" like the speed states (`coil_states.HELD_GAUGE_WORDS`; four
  changed sentence paths in the along-coil demo, declared); `coil_states.tension_sentence` gives
  each status of the entry tension that would hold both a plain sentence (11 added `sentence`
  keys in the demo);
  (f) the reel table words the gauge error as "x % thinner" or "x % thicker" (a positive
  signed fraction is thicker) and labels the sum over both reels as a sum of magnitudes.
  **For package 9:** the app's card reuses the six lines, the kinds and the three charts; on a
  phone the top box is long (about 1 700 px at 390 px in the report): the app shows the six
  lines as short rows with their details folded.
- **A11, package 9 as built (the app).** New: `tests/test_band_app_along_coil.py` (17 tests,
  about 2 s, no engine run), page source `06d_along.js`. No engine module, scenario or artifact
  changes. As built:
  (a) three folds on the set-up path's "Your mill" step only, outside the add-on group list, so
  the causes path keeps its pinned counts (31 / 44 / 223 questions, 29 ask-first, 14 groups,
  139 group questions): "How a coil is run" (the `along_coil` keys, the passes as a choice, the
  roll start as a choice; the bearing oil film is not asked and a help line says a case file
  can enter it), "The reel drives" (per reel the gear ratio first, then motor inertia, the four
  limits, the two loss values, inertia compensation; then the tension error left by the
  compensation), "How friction changes with speed" (the form, that form's coefficients, where
  they come from; the steel sentence with its clause as help). "Don't know" stays null; a
  listing's figure appears in help only;
  (b) the along-coil block **runs with the table** when "How a coil is run" holds a value
  (measured on the worked example: 12.7 s added to a quick run of 18.5 s, 39.2 s to a detailed
  run of 43.5 s; `band_plain.ALONG_COIL_ADDED_S`, register L-APP-13); the ready line and the
  side panel say that it is included and what it adds; on the causes path the block is not run
  and a banner says where it is offered. The sensitivity run stays its own step and its cost
  statement counts an entered law's extra end;
  (c) the card "Along the coil" after the set-up cards: the statement, the six lines of the
  report's top box as rows with word, mark and colour (words, kinds and order from
  `band_report.ac_takeaways`), each row opening its details with every table behind its own
  fold; the three charts (timeline with start and end magnified; bending and crown against time
  with the bender range end; the tail), drawn from the result rows; an end that is not formed
  named, not drawn; the out-of-scope statement visible; a "Needs" line names the question and
  offers "Go to this question" (no key path in the app);
  (d) with an entered speed law the friction-ends box reads "Three ends: two assumptions of the
  tool and the law you entered" and the exit-speed card has three named rows, the law's row
  with its provenance and "not checked by the tool";
  (e) a worked example on the set-up path: "following the battery-foil pass along its coil";
  (f) one existing test adapted (`tests/test_band_app_setup.py`, two lines: its count now also
  leaves out the new set-up-only questions and every set-up example; the pinned numbers are
  unchanged).
  Noted, not changed: SPEC24's friction-ends sentence names published measurements on steel
  without the clause of this brief's L21 (the clause is required where TR-BOE20 is named); the
  phone hides the ready message beside the run button (the side panel repeats it); a reel
  "needs" sentence shows two parentheses in a row.

## Prototypes (planner's scratch; copy, do not import; where they differ from this text, this text holds)

All under `/tmp/claude-0/-home-user-PhysicRollModel/2f99237c-57ca-5a74-a3d6-b1fb23e86cf7/scratchpad/s41/p4b/`
(after review the owner copies them to `docs/dev/gap-implementation/prototypes/phase4b/`). They
were run on a separate worktree of `a376a21` (the Phase 4a code was not yet there), with
`P4B_REPO=<worktree> PYTHONPATH=<worktree>:. PYTHONDONTWRITEBYTECODE=1 python3 -B <script>` from
`s41/p4b/`. Output beside each as `.out` or `.json`; inside this brief named `s41/p4b/<script>`.

| path | what it is | packages |
|---|---|---|
| `b01_boe20_backout.py`, `b01_T0.json`, `b01_T100.json`, `b01_T100.out` | TR-BOE20 tests 5B, 10B, 6, 11 through the sheet roll gap (`chatter._converged_bite`, slab + Hitchcock): friction from slip, force at it; friction from force, slip at it; tensions 0 and 100 MPa assumed | 1 |
| `b02_law_fits.py`, `.out`, `.json` | plateau-plus-exponential and power law fitted to the backed-out friction; the other signal predicted through the fitted law | 1 |
| `b03_cells.py`, `.out` | cost of one solve and grid refinement (cells 128 / 256 / 512) of the back-out | 1 |
| `p4common.py`, `p4bite.py` | the Phase 4 research's base case and bite helpers, copied (`REPO` from `P4B_REPO`) | 3, 6, 7 |
| `c01_capture.py`, `c01_F2.pkl` | one `diagnose` of base case F2 capturing the arguments of `band_width.roll_stack_section` (case, w, sp, steady, wc, bite) and the heat inputs | 6 |
| `c02_coil.py`, `c02_coil_a05.out`, `c02_coil_r75.out` | F2 timeline; `roll_thermal.simulate` through it with refinement (time step, ramp segments, grid); the stack re-solved at 15 recorded times (both levels, base and bending for a flat low-order profile); ramps 0.5 m/s² and 75 s | 2, 6 |
| `c03_identity.py` | identity: the stack on the engine's steady thermal state through the c02 path against the `diagnose` result | 6 |
| `r01_reel.py`, `.out` | reel torque and tension arithmetic, F1 and F2, assumed reels | 5 |
| `t01_tail.py`, `t01_S1.out`, `t01_F1.out`, `t01_F2.out` | entry tension to zero on S1, F1, F2 with the three roll-gap models: force, gauge at the run screw position, trough threshold | 7 |

---

## R. Rules every package satisfies

**SPEC24 section R holds in full, by reference** (R.1 rules R1 to R13, R.2 lessons L1 to L12, R.3
lessons L13 to L17, R.4 end-of-package steps, R.5 shared definitions), with the following
additions. Where a package and this section disagree, the package holds for that package only and
says so.

### R.1 Additions to the project rules

- **R4 (amended)**: the brief's own tags are `[derived in SPEC25]` and `[D, SPEC25: analyst
  choice]`; analyst-choice constants carry the second so `limitations.ANALYST_CHOICE_PATTERN`
  catches them (check the pattern accepts `SPEC25`; if it matches `SPEC2\d` it does; else extend it
  in package 1 and say so).
- **R5 (amended)**: the new input is `setup_check.along_coil` (null = the block is
  `bp.not_supplied('setup_check.along_coil is null or absent')`), plus `tribology.speed_law` and
  two keys of `mill_limits` (package 5), all optional and normalised to null. Without them every
  committed artifact changes only by added keys; the v1 HTML stays byte-identical; no score,
  standing, rank or leader changes. The chatter speed-consistent scan, `foil_gauge_control.speed`
  and the schedule sweep do NOT read `tribology.speed_law` (they keep the placeholder law; O12).
  Package 1 changes `docs/limitations.md`'s generated benchmark block and the guide's benchmark
  table by added rows (declared).
- **R6**: nothing along the coil feeds the tally, a hypothesis or the 4a table's margins; the block
  sits beside the per-pass table (O10).
- **R7 (amended)**: the new area table rows go into "2.14 Set-up check" (SPEC24 package 4) with ids
  `L-COIL-RUN-01...` for this phase (one id family, so the register test can list them); existing
  rows L-LIM-02, L-DYN-10, L-COIL-16, L-FRIC-01 are amended in the package that fills them.
- **R9 (gap study)**: rows appended to section 11 of `docs/simulation-coverage-gaps.md` with the
  status words used there.
- **R10 (docs)**: guide section 3.14 "Checking a set-up" gains subsection 3.14.x "Along the coil"
  (package 2 creates it; later packages extend it); inputs in 5 / 5.3, report in 12, verification
  in 13, limitations in 14, sources in 15 (the `TR-` ids used, with tags).

### R.2 Additions to the lessons (each package has tests that follow from them)

- **L18 A time trajectory does not change when its time step is refined.** Every result that is a
  function of time (the crown transient, the stack along it, the timeline's phase boundaries as
  recorded times) is computed at the package's step and at half that step (and, for the ramps, at
  twice the ramp segments); the test compares and the tolerance is set by L13 from the measured
  difference (section 0 items 4, 5). A sampling rule for an expensive re-solve (the stack) is
  refined the same way.
- **L19 A quasi-static state is not a transient.** Every value of package 3 is "the roll gap at
  this speed as if it ran steady there"; every sentence built from it says "at each speed, as if
  steady" once per block. The roll-temperature field is the only true transient of this phase; its
  sentences say so.
- **L20 No operating input has a default presented as the mill's value.** Thread speed, ramp rate,
  tension-on time, tail speed and length, heel wraps, core radii, reel-drive data: absent means
  "not computed: needs <the input, by its plain name and key>". The demo's values are entered and
  labelled assumed in its provenance. A row never reads a value of another input in place of a
  missing one unless this brief names that fallback and the row's `basis` says so (the entry coil
  radius from `kinematics.entry_coil_diameter_m`; the reel inertia and gear ratio from
  `foil_gauge_control.reels`).
- **L21 A benchmark on another metal is labelled as such wherever it is used.** Every sentence,
  result `basis`, report line, app text and guide paragraph that cites the TR-BOE20 cases names
  "steel" and "pilot mill" and carries the sentence fragment "this shows the form of the law, not
  its size for aluminium foil" (`benchmarks.OTHER_METAL_CLAUSE`, one constant). A test renders
  every such text and searches for the clause.
- **L22 Frames of reel quantities are in the key names.** `_reel_shaft_` or `_motor_shaft_` in every
  torque, inertia and speed key of package 5; a helper converts between them in ONE place with an
  identity test (gear ratio 1 gives equal values).

### R.3 End of every package

SPEC24 R.4 in full. The new scenario of this phase (package 2 on) is
`scenarios/band_diagnosis_along_coil.json`; its artifact pair is regenerated in step 2 of every
package from 2 on. New test modules are added to the scratchpad copy of `verify_tests.sh` (L16) and
listed in the hand-back; SPEC24's `test_verify_helper_lists_every_module` also fails for a missing
`tests/test_along_coil*.py` or `tests/test_coil_*.py` (package 2 extends its glob).

---

## 0. What the planner measured and found (read before any package)

Machine: 4 cores, Python 3.12; wall seconds of one process; where two ran together it is said.
All on a worktree of `a376a21` (no Phase 4a code).

1. **The steel benchmark through the sheet roll gap** [computed, `b01`, `b02`]. TR-BOE20
   appendix E tests 5B and 10B (strip S2, 0.75 -> 0.578 mm, hard: `776 + 147 eps^1.52` MPa) and
   6 and 11 (S1, 2.8 -> 2.16 mm, soft: `263 + 338 eps^0.356` MPa), work roll 391 mm, 22 to
   498 m/min, oils L3 (5B, 6) and L1 (10B, 11), as transcribed in `tr_checks.py` [TR-BOE20 FT].
   Model: `chatter._converged_bite` (slab + Hitchcock fixed point; constant mean flow stress
   785 MPa for S2, 425 MPa for S1 from the printed laws, zero prior strain [derived in SPEC25]);
   roll E 210 GPa, nu 0.3, width 0.1 m (assumed; the tests ran at 75 or 100 mm); **tensions
   assumed** (the repository's transcription has no tension column): 100 MPa both sides, and 0 MPa
   as a sensitivity. Per speed, friction backed out from the measured forward slip (then force at
   it) and from the measured force (then slip at it):

   | test | friction from slip, 100 MPa (0 MPa) | force at that friction / measured, 100 MPa (0 MPa) | friction from force, 100 MPa | slip at that friction / measured, 100 MPa (0 MPa) | Hitchcock R'/R |
   |---|---|---|---|---|---|
   | 5B (thin, hard, L3) | 0.0705 -> 0.0383, found at 197-498 m/min only | 1.14-1.64 (1.30-1.82) | 0.0606 -> 0.0267 | 0.57-0.62 (0.14-0.53) | 2.0-2.8 |
   | 10B (thin, hard, L1) | 0.0601 -> 0.0299, found at 97-499 m/min only | 1.08-1.51 (1.25-1.70) | 0.0455 -> 0.0228 (lowest 0.0203 at 298) | 0.39-0.60 (two points) | 1.9-2.5 |
   | 6 (thick, soft, L3) | 0.1346 -> 0.1001 (0.1093 -> 0.0802) | 0.84-1.06 (1.04-1.29) | 0.1171 -> 0.1494 (rises) | 0.91-1.35 (0.20-0.86) | 1.20-1.27 |
   | 11 (thick, soft, L1) | 0.1041 -> 0.0773 (0.0835 -> 0.0613) | 0.80-0.98 (1.01-1.21) | 0.1096 -> 0.1392 (rises) | 1.05-1.77 (0.11-0.95) | 1.18-1.25 |

   Readings. (a) **Form, confirmed on steel:** the friction backed out from slip falls with speed
   and levels off on all four tests at both tension levels; plateau plus exponential fits it to
   0.1-2.4 % rms with e-folding 52-148 m/min (0.87-2.47 m/s), a power law without offset to
   1.5-11.7 % rms. (b) **Thin hard strip, recorded discrepancy:** one friction cannot give both the
   measured force and the measured slip (force 1.08-1.82 times measured at the slip friction; slip
   0.14-0.62 times at the force friction); at 22-98 m/min the measured slip is not reachable at
   all (the fixed point refuses friction above about 0.066 at 0 MPa and 0.07 at 100 MPa,
   R'/R reaching 3); the S2 states lie outside the engine's reviewed Hitchcock envelope (R'/R above
   1.5: the engine's default `max_radius_ratio` 1.5 would refuse them; the prototype used 3.0, which
   `derive_bite_response` allows with flag `HITCHCOCK_RATIO_BEYOND_REVIEWED_ENVELOPE`).
   (c) **Thick soft strip, indicative:** force at the slip friction is 0.80-1.06 of measured at
   100 MPa (1.01-1.29 at 0 MPa), but **the trend has the wrong sign**: with friction falling the
   model's force falls 10-12 % from the first to the last speed while the measured force rises
   11-12 % (TR Part 4: flow stress rising with rate; the model has no rate term, L-DYN-10). The
   force-from-friction back-out therefore needs friction RISING with speed on S1 (0.117 -> 0.149),
   a symptom of the missing rate term, not a friction law. (d) The tension assumption moves the
   force ratios by up to 0.3 and the slip ratios by up to a factor 4: every number depends on it.
2. **Cost of the back-out** [computed, `b03`]: one sheet solve 27-33 ms at 128 cells, 41-58 ms
   at 256, 77-112 ms at 512; friction from slip equal to 1e-6 and force to 1e-5 relative between
   128 and 512 cells. With bisection (37-42 solves per point) one tension level of the four tests
   took 82-92 s at 256 cells; with a verified bracket and the Illinois method (about 8 solves) at
   128 cells the four cases should take about 10 s per tension level (estimate; package 1
   measures).
3. **Coil timeline of F2** [computed, `c02`] (mill-data base case F2, 30 -> 18 um, 10 m/s, width
   1.2 m; assumed: entry coil radius 0.5 m on a 0.15 m core, thread 12 m at 0.3 m/s, 20 s of
   tension coming on at thread speed, tail 15 m at 0.3 m/s, heel 10 wraps): coil 39.71 km of exit
   strip.

   | ramp | ramp time, length | run | slow-down trigger (entry coil radius above core) | share of exit length: thread + tension on / ramps / run / tail |
   |---|---|---|---|---|
   | 0.5 m/s² (gauge-control fixture) | 19.4 s, 99.9 m each | 3946 s, 39.46 km | 2.47 mm (82 wraps of 30 um) | 0.045 % / 0.50 % / 99.41 % / 0.038 % |
   | 75 s (one listing's normal stop, P3-M2 VP) | 75 s, 386 m each | 3889 s, 38.89 km | 7.76 mm (259 wraps) | 0.045 % / 1.95 % / 97.97 % / 0.038 % |

   The heel of 10 wraps is 9.4 m of entry strip. The research's 7.0 mm (TR 1.3 a) omits the tail
   and the heel: same arithmetic. **The scenario's coil sizes disagree** (kinematics entry 1.0 m,
   exit 0.9 m in diameter; `width_model.coil` 1.0 m outer; the research's sweep used a 1.2 m exit
   coil, P4R 5.3): open point O11.
4. **Roll-temperature transient through that coil** [computed, `c02`] (engine thermal grid 5 mm,
   16 radial cells; cold start; friction fixed, so the bite heat per width is proportional to speed,
   51.8 kW/m at run speed, 39 % to each roll): `roll_thermal.simulate` takes 7.4-7.5 s at the
   engine's time step (1 s), 3.6-4.2 s at 2 s, 1.5-2.2 s on a 10 mm / 12-cell grid; energy residual
   below 4e-13. Crown at run end 5.316 um (equal to the engine's steady 5.3163 um). Crown at the end
   of the ramp: 0.40 um (8 %) with the 0.5 m/s² ramp, 1.03 um (19 %) with the 75 s ramp; 98 % at
   20 min. **Refinement** (largest crown difference against the 1 s run over the recorded times):
   2 s or 10 s step 0.8-5.4 nm (the internal step cap of `simulate` holds the step near 2.3 s);
   40 against 10 ramp segments 1.0-3.6 nm; the 10 mm / 12-cell grid 16.8 nm (0.3 %). A 10-segment
   ramp at the engine's grid and step is used; L18 tolerances follow from these numbers.
5. **Roll stack along the coil** [computed, `c02`, `c03`]: per recorded time and level, the stack
   on the transient's radius growth (as `healthy_radius_growth_m`), base state and bending for a
   flat low-order profile with the section's held quantity: 2.4-3.0 s per time for both levels,
   15 times 36-39 s. F2, flat ground rolls, bender range -250 to +400 kN per chock:

   | time | crown [um] | kiss force pointwise / kernel [kN] | bending for flat pointwise / kernel [kN per chock] |
   |---|---|---|---|
   | 0 (cold) | 0.00 | 648.1 / 654.9 | 354.4 / 357.4 |
   | end of 0.5 m/s² ramp (79 s) | 0.40 | 632.5 / 639.4 | 350.2 / 353.3 |
   | 2 min at speed (199 s) | 2.32 | 572.1 / 579.0 | 331.3 / 334.4 |
   | 10 min (679 s) | 4.62 | 517.9 / 524.6 | 309.1 / 312.1 |
   | run end (4025 s) | 5.316 | 506.6 / 513.2 | 302.7 / 305.7 |
   | end of slow-down + tail (4095 s) | 3.93 | 554.6 / 561.2 | 316.4 / 319.4 |

   The bending need moves by 51.7 kN per chock (8 % of the 650 kN range); its closest approach to
   the +400 kN end is 45.6 kN at the cold start; the kiss stays on throughout (flat rolls). Linear
   interpolation of the bending in crown between points spaced a third of the crown range apart is
   within 0.25 kN of a re-solved point; spacing an eighth of the range is the rule (L18).
   **Identity** (`c03`): on the engine's own steady state the c02 path gives the `diagnose` kiss
   force exactly (506605.4645 N) and the bending exactly when it uses the section's held quantity
   (`_held_for_moves`; screw position here, `foil_gauge_control.gap_mode` "position"): 302.668 kN.
   With the centre gauge held instead it gives 305.533 kN: a coder who skips the held rule is off
   by 2.9 kN; the identity test catches it.
6. **Reel arithmetic** [computed, `r01`] with the research's assumed reels (motor 50 kg m² at the
   motor shaft, gear ratio 1, cores 0.15 m, entry coil 0.5 m, exit 0.45 m; 2700 kg/m³, 1.2 m;
   `mill_dynamics.reel_inertia_kg_m2`): reproduces P4R 5.4. F2 at 0.5 m/s²: unwind inertia torque
   219 N m on a tension torque of 684 N m (uncompensated tension error 439 N, 32 % of 1368 N);
   rewind 285 on 408 N m (632 N, 70 % of 907 N); rewind at the bare core 167 on 136 N m (1111 N,
   122 %: the uncompensated inertia force alone exceeds the tension). With the 75 s ramp 8 to
   32 %. Reel speeds up to 87 rad/s (rewind at the core), reel power 9-33 kW. The mill-data
   scenario carries **no** reel motor inertia, gear ratio, torque, power or speed limit and no
   loss torque: every reel-drive row of the scenario reads "not checked: needs ..."; the steady F2
   rewind tension (907 N) is already below the entered rewind minimum (1875 N), as L-LIM-02 says.
7. **The tail: every roll-gap model gives a number at zero entry tension** [computed, `t01`]
   (the case's mill modulus 2.31 GN/m, open gap, run screw position held):

   | pass (model) | force at zero entry tension | gauge at the run screw position | at 10 % of the tension |
   |---|---|---|---|
   | S1 260 -> 135 um (Hitchcock / mattress / half-space) | +24.9 / +22.7 / +23.7 % | +20.7 / +18.9 / +20.0 % | +19.3 / +17.6 / +18.7 % |
   | F1 50 -> 30 um (mattress / half-space; Hitchcock refuses: R'/R 2.48) | +13.6 / +22.1 % | +5.3 / +4.7 % | +4.9 / +4.3 % |
   | F2 30 -> 18 um (mattress / half-space; Hitchcock refuses: exit below 20 um) | +11.4 / +17.4 % | +3.7 / +4.4 % | +3.4 / +4.0 % |

   No model fails because the tension is zero (`BitePass` accepts zero tensions); a pass fails only
   where its model fails at run tension. The response saturates: the linear estimate from the
   elasticity (-0.06 on F1, TR 1.3 b: +6 %) overstates the re-solved +5.3 %. The entry-span trough
   threshold (`strip_shape.trough_critical_lateral_stress_pa`, proportional to the square root of
   the span tension) falls to 71 % of its run value at half the tension, 32 % at 10 %, and is
   undefined at zero (`_troughs` then reads `NOT_ASSESSABLE`, L-COIL-16).
8. **What the code holds that the owner's list does not count.** (a) `foil_gauge_control.reels`
   already carries `coil_radius_m`, `core_radius_m`, `motor_inertia_kg_m2` (at the motor shaft) and
   `gear_ratio` (optional, default 1); the reel inertia on the reel shaft is `N^2*J_motor + J_coil`
   (`foil_gauge.reel_side`, L-DYN-12) while `mill_dynamics.reel_inertia_kg_m2` returns the motor-shaft
   value `J_motor + J_coil/N^2`: both right, frames differ (L22). (b) `foil_gauge_control.speed.
   ramp_limit_m_s2` exists (the gauge loop's ramp limit, not the ramp used; O4). (c) `operating.PHASES`
   holds `threading`, `ramp_up`, `steady`, `deceleration`, `tailout`; the timeline uses these names
   and adds `tension_on` and `heel`. (d) The engine's roll-thermal defaults are `DEFAULT_NUMERICS`
   (5 mm, 16 cells, 1 s) in `band_width`. (e) The benchmark module's verdict vocabulary already has
   `INDICATIVE_ASSUMED_INPUTS` and `RECORDED_DISCREPANCY`; `limitations.py` writes a generated
   benchmark table from `benchmarks.table_rows()` (it calls `run_all()`, so the new cases' run time
   adds to `limitations --check`).
9. **Contradictions between the task, SPEC24 and the code** (each also in section O):
   - The owner's scope names "force, forward slip and torque" of TR-BOE20. The repository's
     transcription (`tr_checks.py`, TR Part 2.2) holds speed, force and forward slip only: no torque,
     no tensions, no roughness, no oil viscosities ("the downloads are not kept"). TR 2.2 says "all
     given except the mill modulus" of the thesis, not of the repository. Torque rows therefore carry
     the project value with `NO_REFERENCE_VALUE`, and the tensions are assumed (O1).
   - SPEC24 amendment A2 quotes "e-folding 0.7 to 3.3 m/s" as the friction law; that range was fitted
     to force and slip curves. The friction backed out through the model gives 0.87-2.47 m/s: the
     same order; the texts of this phase quote the back-out.
   - P4R 5.3's 58.9 km F2 coil comes from a 1.2 m exit coil that the scenario does not hold (O11).
   - The research's p11 numbers (P4R 5.3) are reproduced only with the section's held quantity
     (item 5): any new call of `bending_for_flat` must take `held` from `_held_for_moves`.

---

## Package 1 — Contract check; speed-effect benchmark; selectable speed law

Header: additive. Changes the generated benchmark block of `docs/limitations.md` and the guide's
benchmark table by added rows (declared). No committed band artifact changes.

### 1.0 The Phase 4a contract check (first, before any code; ten minutes; report the result in the hand-back)

Open the as-built code and confirm each name; for every one that differs, write the as-built name
into a short table at the top of the hand-back and use it in every later package (this brief is
not edited by the coder; the owner records the mapping as an amendment).

| # | SPEC24 contract this phase uses | where to look | used by |
|---|---|---|---|
| C1 | `band_diagnosis.diagnose(case, *, path='setup', lean=True)` and `result['path']` | `band_diagnosis.py` | 3, 6, 7 |
| C2 | `physicroll/setup_check.py`: `section(eff, result)`; input `setup_check` validated with strict keys; `V2_SECTIONS` holds `setup_check` | `setup_check.py`, `band_diagnosis.py` | 2 |
| C3 | result `setup_check.route.checked_labels`, `passes[].label`, `passes[].is_case_pass`, `passes[].model_range.status` | `setup_check.py` | 2-7 |
| C4 | `setup_check.per_pass_engine.<label>`: `status`, `path`, values read; the workers input and spawn pool | `setup_check.py` | 3, 6 |
| C5 | per pass and level the stack's `feedback_stiffness_per_width_pa` (main result: `width.roll_stack.levels.<level>`; sub-states: in `per_pass_engine`) and the pointwise kiss stiffness | `band_roll_stack.py`, `setup_check.py` | 3, 6 |
| C6 | `setup_check.gauge_tolerance` per pass: elasticities with the two estimates (open gap, kiss spring), `foil_gauge.gauge_sensitivities(forces, mill_modulus_n_m, kiss_stiffness_n_m)` | `setup_check.py`, `foil_gauge.py` | 5, 7 |
| C7 | `setup_check.targets_used` (thickness tolerance of the product, relative) | `setup_check.py` | 5, 7 |
| C8 | `band_process.offset_friction(trib, case, bite, u)` (moved out of `speed_consistent_critical_speed`, bit-identical) and the speed-cell estimate names `'friction fixed'`, `'placeholder law'`, `'load-sharing law'`; flag `HEATERS_NOT_IN_HEAT_SHARE` | `band_process.py`, `setup_check.py` | 1, 3 |
| C9 | `reject_register.ROW_STATUSES`, the status rule for estimates, sentence templates; classes `reel_tension_entry`, `reel_tension_exit`, `bending_range`, `roll_kiss`, `off_gauge_speed_change`, `threading_wrinkle_break` | `reject_register.py` | 5-8 |
| C10 | report part "Set-up check" in `band_report.py`; app `band_plain.WAYS_IN`, `setup_view`, the card pattern, add-on group mechanism | `band_report.py`, `band_plain.py` | 8, 9 |
| C11 | guide section 3.14, register area 2.14 (L-SET-01 to L-SET-11), the setup-check demo `scenarios/band_diagnosis_setup_check.json` and its pair | docs, scenarios | 2-9 |
| C12 | the lateral-flow defect fixed (SPEC24 package 5) | `band_width.lateral_flow_section` | 6 |

If C5 is missing (the per-pass sub-states do not expose the feedback stiffness per level), package
6 adds it to `per_pass_engine` as an added key (additive; say so). If C1 or C8 is missing, stop and
report: this phase cannot start.

### 1.1 Benchmark cases (`physicroll/benchmarks.py`)

Four cases `TR-BOE20-5B`, `TR-BOE20-10B`, `TR-BOE20-6`, `TR-BOE20-11` appended to `CASE_IDS` and
`_CASES`. Source `'Boemer D. (2020) Numerical modeling of friction in lubricated cold rolling, PhD
thesis, University of Liege, appendix E'`, `source_id 'TR-BOE20'`, `read_status 'FT'`, reference
kind `'MEASUREMENT'`. Title words: "steel pilot mill, speed effect (TR-BOE20 test 5B)".

Inputs (module constants, each with its tag in the comment): the four tables of `tr_checks.py`
(copied, `[TR-BOE20 FT, Tables E.21, E.39, E.24, E.42]`); gauges 0.75 -> 0.578 mm (S2) and 2.8 ->
2.16 mm (S1); work roll radius 0.1955 m; hardening laws S2 `776 + 147 eps^1.52`, S1 `263 + 338
eps^0.356` MPa [TR-BOE20 FT]; mean flow stress over the pass `A + B*e1^n/(n+1)` with
`e1 = (2/sqrt(3)) ln(H/h)` and zero prior strain [derived in SPEC25: the mean of the printed law
over the pass, read as uniaxial] (785.4 and 424.9 MPa); roll E 210 GPa, nu 0.3 [D, SPEC25: analyst
choice, steel rolls]; width 0.1 m [D, SPEC25: analyst choice, inside the printed 75-100 mm; force is
reported per width]; tensions 100 MPa entry and exit [D, SPEC25: analyst choice; NOT in the
repository's transcription, O1] with a sensitivity run at 0 MPa; `max_radius_ratio` 3.0 (S2 needs
it; flag `HITCHCOCK_RATIO_BEYOND_REVIEWED_ENVELOPE` on the case); cells 128 (L4: section 0 item 2).
Every assumed input is listed in `input_notes` (as `P3-MAS83-F17-KISS` does).

Method (one helper `boe20_backout(test, tension_pa, cells=128)`, JSON-safe):
- the state: `chatter._converged_bite` through a public wrapper added to `chatter.py`,
  `converged_bite_state(bite_pass, *, cells, max_radius_ratio, roll_youngs_modulus_pa,
  roll_poisson_ratio)` returning the slab dict (force, slip, torque per work roll) and the radius
  ratio; `derive_bite_response` is not used (no sensitivities needed);
- the largest friction the model accepts, `mu_accept`, by bisection on acceptance in [0.005, 0.29]
  to 1e-5 (a refusal is any `ValueError`); then friction from slip: root of `slip(mu) - measured`
  on [0.005, mu_accept], bracket verified first (L3), Illinois to 1e-7 in friction, residual
  checked after; statuses `FOUND`, `NOT_REACHABLE_ABOVE_MODEL_LIMIT` (the measured slip lies above
  the slip at `mu_accept`; sentence "the measured forward slip of {x} % is above the {y} % the
  model reaches before it refuses the pass (R'/R {r})"), `NOT_REACHABLE_BELOW` (below the slip at
  0.005); the same for friction from force;
- per point: friction from slip and the force and torque at it; friction from force and the slip
  at it; the radius ratio of each;
- law fits on the friction from slip (points with `FOUND` only; at least 4, else
  `TOO_FEW_POINTS`): plateau plus exponential `mu = c + a exp(-v/v0)` with `v0` on the grid of
  `tr_checks.fit_exp` (5 to 3000 m/min, factor 1.02) and linear least squares in (c, a); power law
  `mu = a v^-n` in log-log; both with relative rms;
- the other signal through the fitted plateau-plus-exponential law (forward solves at each speed).

Quantities (rows; keep the table short: per-point values go into the case's `points` list, not
rows): per case, at the central tension assumption:
| row name | unit | reference | row verdict |
|---|---|---|---|
| `force_ratio_at_slip_friction_slowest_found` / `_fastest` | 1 | measured force at that speed | `WITHIN_AGREEMENT_BAND` or `RECORDED_DISCREPANCY` by the band |
| `force_rms_ratio_error_at_slip_friction` | 1 | none | `NO_REFERENCE_VALUE` |
| `slip_ratio_at_force_friction_slowest_found` / `_fastest` | 1 | measured slip | by the band |
| `force_change_first_to_last_speed` | 1 | measured change (fraction; non-zero) | `RECORDED_DISCREPANCY` when the signs differ, else by the band on the ratio |
| `friction_law_plateau_exponential_rms` / `friction_law_power_rms` | 1 | none | `NO_REFERENCE_VALUE` |
| `friction_law_e_folding_speed_m_s` | m/s | none | `NO_REFERENCE_VALUE` |
| `torque_per_work_roll_per_width_fastest` | N | none (label: "printed in TR-BOE20 appendix E, not transcribed in the repository") | `NO_REFERENCE_VALUE` |
| `force_rms_ratio_error_at_zero_tension` | 1 | none (label: the sensitivity to the assumed tension) | `NO_REFERENCE_VALUE` |

Case verdicts (decided by the planner from section 0 item 1; the test asserts them):
`TR-BOE20-5B` and `TR-BOE20-10B` **`RECORDED_DISCREPANCY`** (one friction cannot give both measured
signals; slow points not reachable; outside the reviewed Hitchcock envelope); `TR-BOE20-6` and
`TR-BOE20-11` **`INDICATIVE_ASSUMED_INPUTS`** (force at the slip friction 0.80-1.06 of measured
under assumed tensions), with the row `force_change_first_to_last_speed` set to
`RECORDED_DISCREPANCY` (opposite sign: no rate term, L-DYN-10). Notes per case (one sentence each,
verbatim in the case `note`):
- 5B/10B: "Steel pilot mill, thin hard strip: the sheet roll-gap model cannot give the measured
  force and the measured forward slip with one friction, and below about 100 m/min it cannot reach
  the measured slip at all; this shows the form of the law, not its size for aluminium foil."
- 6/11: "Steel pilot mill, thick soft strip: with friction backed out from the forward slip the
  force is within about 20 % under assumed tensions, but it falls with speed where the measured
  force rises: the model has no rate term (L-DYN-10); this shows the form of the law, not its size
  for aluminium foil."
`benchmarks.OTHER_METAL_CLAUSE = 'this shows the form of the law, not its size for aluminium
foil'` (L21). `LIMITATIONS` gains one line naming the four cases, the assumed tensions and the
clause. `NOT_ENCODED` gains `TR-BOE20-TORQUE` ("torque and tension columns of appendix E are not
transcribed in the repository").

Pins: every project value pinned with `RECORDED_ON_SPEC25_P1 = '<date>, on commit <sha> (SPEC25
package 1)'` (REL_TOL 1e-6). Run time: all four cases including the 0 MPa sensitivity under 30 s in
one process (measure; if above, cache the back-out per (test, tension) inside the module with
`functools.lru_cache` keyed by plain tuples, so `run_all` and `table_rows` do not recompute).

### 1.2 Selectable speed law (`tribology.speed_law`)

Validation in `band_process` (the tribology validator; strict keys; messages
"tribology.speed_law.<key> must be ..."):

| key | rule | meaning |
|---|---|---|
| `form` | `'plateau_exponential'` or `'power'` | the law form [TR 1.2 a (i), (ii)] |
| `e_folding_speed_m_s` | (0, 100], required for `plateau_exponential` | `u0` |
| `standstill_excess` | [0, 0.3], required for `plateau_exponential` | `A`: friction at standstill minus the plateau |
| `exponent` | [0, 2], required for `power` | `n` |
| `valid_from_m_s` | > 0 or null (power only) | below it the law is not used (TR-MIK26 printed 0.4-2.5 m/s) |
| `provenance` | nonempty text | where the coefficients come from |

Forms, anchored at the pass's friction as used at its operating exit speed `u_op` (the anchoring
rule of the offset law, SPEC24 package 8) [derived in SPEC25]:
```
plateau_exponential:  mu(u) = mu_op + A [exp(-u/u0) - exp(-u_op/u0)]
power:                mu(u) = mu_op (u/u_op)^(-n),     u >= valid_from_m_s
```
`u` is the strip exit speed (TR-MIK26 prints roll speed; the difference is the forward slip, said
in the basis). Below `valid_from_m_s`: status `OUTSIDE_LAW_RANGE`, no value (L10). One helper
`bite_tribology.speed_law_friction(law, mu_op, u_op, u) -> (mu, status)`, with an identity test
(`u = u_op` gives `mu_op` exactly, L8). A friction above 0.3 or one the bite refuses gives the
cell's `BITE_REFUSED` with the reason (L-BITE-11), never a clamp.

Use: SPEC24 package 8's speed cells gain a third estimate `'your law'` when `tribology.speed_law`
is entered (range over all estimates, statuses as SPEC24 package 4), and package 3 of this brief
uses the same helper. The chatter scan and the foil gauge speed sensitivity do not (R5, O12).

Sentences (verbatim; `{...}` filled, 4 significant digits):
- with no law entered, the speed column keeps SPEC24's sentence (A2) and adds: "On a steel pilot
  mill the friction backed out from measured forward slip falls with speed and levels off (plateau
  plus exponential, e-folding 0.9 to 2.5 m/s) [TR-BOE20 FT; computed]; this shows the form of the
  law, not its size for aluminium foil. You can enter a law of this form under Tribology."
- with a law: "Friction against speed follows your law ({form words}; {coefficients});
  {provenance}. The range covers your law, 'friction does not change with speed' and the tool's
  placeholder law."

### Tests (`tests/test_benchmarks.py` new class `Boe20Tests`; `tests/test_speed_law.py` new, under 20 s)
- The four cases: verdicts as above; pins; the per-point `points` list has every speed of the
  table; `NOT_REACHABLE_ABOVE_MODEL_LIMIT` on 5B at 22.5, 47.6 and 98.0 m/min (the planner's
  finding; if the coder's bracket finds them, stop and report: the model or the tension changed).
- Planner's numbers reproduced at 256 cells and 100 MPa within the measured grid difference (L13):
  5B fastest friction from slip 0.0383 and force ratio 1.141; 6 slowest 0.1346 and 1.064; 11
  fastest 0.0773 and 0.804 (b01).
- Grid: cells 128 against 256: friction from slip within 1e-5 (measured 1e-6), force within 1e-4.
- Bracket verified before, residual after (L3); a fabricated slip above reach gives the status
  with its sentence (L2).
- L21: every case `note`, `LIMITATIONS` line, guide paragraph and speed sentence that names
  TR-BOE20 contains `OTHER_METAL_CLAUSE` and the words "steel" and "pilot mill".
- Speed law: validation messages (each key, each form's required keys, zero e-folding speed
  refused, L1); identity at `u_op`; monotone fall for `A > 0`; power below `valid_from_m_s`
  gives `OUTSIDE_LAW_RANGE`; the third estimate appears in a speed cell of a fixture and the range
  covers all three; without `speed_law` the setup-check demo result is unchanged (exact).
- `limitations --check` passes after `--write` with the new rows.

### Documentation
Guide 9.x (benchmarks: the four cases, the method, the table read from `benchmarks.table_rows()`,
the clause), 3.14 and 8.1 (the speed law as an input; the steel sentence), 5.3 (input), 15 (TR-BOE20,
TR-MIK26, TR-ZEN15 with tags); register: L-FRIC-01 amended ("a law form can be entered; the steel
benchmark shows the form, not the size for aluminium"), L-DYN-10 amended (the S1 sign discrepancy),
new L-COIL-RUN-01 "the steel benchmark runs with assumed tensions; torque not compared"; gap study
rows `BUILT` (TR rank 3).

### Hand back
The contract check table (C1-C12 as built); the four cases' rows and verdicts; run time of
`run_all`; any planner number not reproduced.

---

## Package 2 — Coil timeline

Header: additive. New input `setup_check.along_coil`; new scenario and artifact pair.

### Input `setup_check.along_coil` (validated in `physicroll/coil_course.py`, strict keys, messages "setup_check.along_coil.<key> must be ...")

| key | rule | meaning (L20: no default stands for a mill value) |
|---|---|---|
| `passes` | `'last_checked'` (default), `'all'` or a list of checked labels | which passes get the block (O5) |
| `thread_speed_m_s` | (0, 5] or null | strip exit speed while threading |
| `thread_length_m` | (0, 1000] or null | strip run at thread speed before tension comes on (gap to reel plus the wraps) |
| `tension_on_time_s` | [0, 600] or null | time at thread speed while tension builds |
| `ramp_up_m_s2`, `ramp_down_m_s2` | (0, 10] or null | constant acceleration of the exit strip (O3) |
| `ramp_up_time_s`, `ramp_down_time_s` | (0, 1000] or null | alternative to the rate (exactly one of rate or time per ramp, else refused naming both) |
| `tail_speed_m_s` | (0, 5] or null | exit speed after the slow-down |
| `tail_length_m` | [0, 5000] or null | exit strip run at tail speed |
| `heel_wraps` | [0, 1000] or null | wraps left on the entry spool |
| `entry_coil_radius_m` | > core or null | entry coil of the FIRST pass of `passes`; null: `kinematics.entry_coil_diameter_m/2` for the case pass (basis says so) |
| `entry_core_radius_m`, `exit_core_radius_m` | > 0 or null | spool cores; null: the `foil_gauge_control.reels.<side>.core_radius_m` if entered (basis), else not computed |
| `roll_start` | `'cold'` (default) or `'steady'` | package 6 (O6) |
| `inertia_compensation_error_fraction` | [0, 1] or null | package 5 |
| `bearing_oil_film` | null or object | package 4 |
| `provenance` | nonempty text | required |

### Computation (`coil_course.timeline(pass_row, inputs, coil)`; frames: lengths and speeds of the EXIT strip unless a key says `entry`)
[derived in SPEC25 from TR 1.3 (a); kinematics only, no physics]
```
L_entry_total = pi (R_u^2 - r_u^2) / H             entry strip on the spool (no packing factor; basis)
L_exit_total  = L_entry_total H / h                 mass balance, width unchanged
L_heel_entry  = 2 pi N (r_u + N H / 2)              N wraps on the entry core
t_ramp = (u_run - u_th)/a_up  (or entered),  L_ramp = (u_run + u_th) t_ramp / 2
L_slow = (u_run^2 - u_t^2) / (2 a_dn)  (or (u_run + u_t) t_dn / 2)
L_run  = L_exit_total - L_heel_entry H/h - L_thread - u_th t_on - L_ramp - L_slow - L_tail
trigger: slow down when the entry strip left on the spool is
         L_rem = (L_slow + L_tail) h/H + L_heel_entry,   R_trigger = sqrt(r_u^2 + H L_rem / pi)
exit coil after the pass: R_c = sqrt(r_c^2 + h L_wound / pi),  L_wound = L_exit_total - L_heel_entry H/h
```
Phases (names: `threading`, `tension_on`, `ramp_up`, `steady`, `deceleration`, `tailout`,
`heel`; every one but `tension_on` and `heel` is in `operating.PHASES`, test): per phase start and
end time, duration, exit length, entry length, share of exit length and of time, start and end exit
speed, start and end entry-coil and exit-coil radius. Multi-pass: the coil mass is that of the
first pass's entry coil; each later pass's entry coil is the previous pass's exit coil on the
entered entry core (lengths from mass; trimming ignored; basis) [derived in SPEC25].

Statuses (per pass): `COMPUTED`; `NOT_COMPUTED_NEEDS_INPUT` with `missing` (plain names and keys;
sentence "The coil timeline of {label} is not computed: it needs {list}."); `RUN_SPEED_NOT_REACHED`
when `L_run < 0`: a triangular profile is computed (peak exit speed where up and down ramps meet,
`u_peak = sqrt(...)` [derived in SPEC25]) and the sentence says "the coil is too short to reach
the run speed of {u} m/s with these ramps; it peaks at {u_peak} m/s"; `TRIGGER_BELOW_HEEL` cannot
occur by construction (test). The ramp shape sentence, once per block (L19 and research Part 6
consequence 3): "Ramps are taken as constant acceleration; a foil mill's ramp is set inside its
gauge loop, which the tool does not model."

Result: `setup_check.along_coil` = `{status: 'ALONG_THE_COIL_SCREENING_NOT_A_VERDICT', passes:
{label: {timeline: {...}}}, inputs_used, basis, flags, limitations, sentences, out_of_scope}`.
`out_of_scope` holds the three sentences of the scope (head gauge at thread speed and tail
pinching: "not buildable without plant data [TR]"; span-reel-gap time simulation and the gauge loop
with speed-dependent delay: "planned later"). Flag `ALONG_COIL_CHECKED` (`band_plain.FLAGS`: "The
passes were followed along the coil: thread, ramps, run, slow-down and tail."). `setup_check.section`
calls `coil_course.section(eff, result, setup)` last; L6: its own `FAILED` status.

### Demo
`scenarios/band_diagnosis_along_coil.json`: the setup-check demo (SPEC24 package 4) plus
`along_coil` with the values of section 0 item 3 (0.3 m/s, 12 m, 20 s, 0.5 m/s² both ramps, 0.3
m/s, 15 m, 10 wraps, cores 0.15 m; `passes: ['F2']` and `entry_coil_radius_m: 0.5`, which then is
F2's own entry coil, because `entry_coil_radius_m` belongs to the first pass of `passes`),
reel drives of package 5 left empty until package 5, `provenance`: "synthetic demonstration;
thread speed 0.3 m/s (one listing 10-20 m/min, TR-DHM VP), ramp 0.5 m/s2 (the gauge-control
fixture), heel and tail lengths assumed; not this mill". Artifact pair
`artifacts/band_diagnosis/along-coil-demo.*`; added to every demo list (as SPEC24 package 4).

### Tests (`tests/test_coil_course.py`, no engine, under 10 s; one engine run in `tests/test_along_coil.py`, under 50 s, coarse fixture)
- F2 worked numbers of section 0 item 3 to 1e-9 relative (closed forms), both ramp kinds.
- Identities: phase lengths sum to `L_exit_total` (1e-12 relative); times sum; entry lengths times
  `H` equal exit lengths times `h`; the entry coil at the trigger equals `R_trigger`.
- Triangular profile for a short coil; zero and missing inputs: messages or
  `NOT_COMPUTED_NEEDS_INPUT` naming each (L1, L2, L20); both rate and time given: refused.
- Multi-pass mass chain on a two-pass fixture.
- Phase names against `operating.PHASES`.
- Without `along_coil`: not supplied; every other key of the setup-check demo unchanged (exact).

### Documentation
Guide 3.14.x "Along the coil" (what it is, the timeline, the trigger, the ramp sentence, the
out-of-scope statement), 5.3 (inputs); register L-COIL-RUN-02 "the timeline is kinematics with a
prescribed ramp shape", L-LIM-02 amended (timeline built; reels in package 5); gap study row
`BUILT` (TR rank 1).

### Hand back
The demo's F2 timeline beside section 0 item 3; files and timings.

---

## Package 3 — Speed states through the coil

Header: additive (`setup_check.along_coil.passes.<label>.speed_states`).

### Why
The reel budget (main drive at thread speed), the crown transient (heat history) and the tail all
need the roll gap at each speed from thread to run, per speed estimate. One helper, one identity
test (L8, L9). Measured basis: P4R 5.2 (p07), this brief section 0 item 7.

### Design (`physicroll/coil_states.py`)
Per pass of `along_coil.passes`: the speed grid `u_th` and the run speed `u_run` plus the
fractions 0.1, 0.2, 0.4, 0.6, 0.8 of `u_run` above `u_th` [D, SPEC25: analyst choice] (refinement:
the midpoints added, L18). Per estimate: `'friction fixed'`, `'placeholder law'` (C8
`offset_friction`, its floor), `'your law'` (package 1, when entered); the load-sharing law when
entered (C8). Per (speed, estimate), with the pass's own roll-gap model (the model the set-up path
used for that pass, `band_width.bite_model_name`; the half-space model only where it is that
model) through the engine's bite cache (nominal states, no sensitivities):
- `force_n`, `forward_slip_fraction`, `torque_per_work_roll_nm`, roll and motor power (the
  `mill_limits.pass_quantities` helper), film thickness and ratio, regime;
- heat per width and strip exit temperature (`bite_tribology.pass_heating`, the identity of
  `mill_limits.power_balance`; the computed heat share's offset of SPEC24 package 8 with its L14
  flag `HEATERS_NOT_IN_HEAT_SHARE` where it applies);
- gauge at the run screw position: open gap `M (h - S0) = F(h)` and kiss spring `M (h - S0k) =
  F(h) + F_k0 - K_kiss (h - h_run)` (P4R 5.2, p07; `K_kiss` the pass's pointwise kiss stiffness,
  C5; without a kiss the kiss estimate is `NOT_APPLICABLE_ROLLS_APART`); secant on the exit gauge
  with residual check (L3);
- screw move that holds the gauge, `-(F(u) - F_run)/M`;
- entry tension that holds the gauge at the run screw position (secant; `FOUND` or
  `NOT_ATTAINABLE_BELOW_FLOW_STRESS` with the side named), its reel force against the entered reel
  range.
Statuses per state: `COMPUTED`, `BITE_REFUSED` (reason, e.g. "the foil model rejects the pass:
friction reaches the shear strength (L-BITE-11)"), `OUTSIDE_LAW_RANGE`. L15: a refused state is
never filled from another estimate or model.

Identity (L9): at `u_run` every estimate's state equals the pass's set-up state exactly (same
friction, same cache key; `==`, the same arithmetic).

Sentences (once per pass): "At each speed from thread to run speed the roll gap is solved as if
it ran steady there (no inertia of strip or rolls). Friction against speed is not known for this
mill: the values are shown for {estimates}." For the gauge: "At the screw position of the run, the
gauge at {u} m/s would be {lo} to {hi} % thicker ({estimates}; open gap / with the rolls touching
outside the strip)."

Run time target: a foil pass (mattress) under 15 s, a half-space pass under 60 s, per pass and all
estimates (measure; p07 and t01 give 30-170 ms per nominal solve).

### Tests (`tests/test_coil_states.py`, under 50 s, coarse two-pass fixture)
- Identity at run speed (exact); the friction-fixed estimate gives the same force at every speed
  (exact: speed does not reach the roll gap with friction fixed, P4R 3.4).
- The placeholder estimate reproduces p07's F1 row at 9 m/s within the measured cross-machine
  tolerance (friction 0.0370, force 1654 kN, gauge +13.4 % open gap; pin the fixture's own values).
- Refinement: midpoints added change interpolated force and gauge by less than the L13 tolerance.
- A refused state reads `BITE_REFUSED` with its reason and leaves the others (L6).
- L19 sentence present once per pass.

### Documentation
Guide 3.14.x (speed states, the estimates, "as if steady"); register L-COIL-RUN-03 "quasi-static
roll gap at each speed; no inertia"; gap study row `BUILT` (P4R 5.2 sweep in the engine).

### Hand back
The demo's F2 states at thread and run speed per estimate; timings.

---

## Package 4 — Bearing oil-film term

Header: additive; off unless `along_coil.bearing_oil_film` is entered.

### Input `setup_check.along_coil.bearing_oil_film`

| key | rule | meaning |
|---|---|---|
| `form` | `'saturating'` or `'speed_curve_times_force_modifier'` | TR 1.2 (d) |
| `a_m`, `b_m_s_per_n` | `a_m` (0, 1e-3], `b` > 0; `saturating` only | `O = a x/(x + b)`, `x = V/F` with `V` roll surface speed [m/s], `F` roll force [N] [TR-KUC FT eq. 5, in SI] |
| `speed_curve` | 2-20 points `{roll_surface_speed_m_s, film_m}`, speeds increasing | the maker's speed curve at the zeroing force [TR-IJCA9 EX] |
| `force_modifier` | 2-20 points `{force_n, factor}`, forces increasing, factor 1 at the zeroing force | |
| `zeroing_force_n` | > 0 (curve form) | |
| `provenance` | nonempty text | |

TR-TIE16's variant is not coded (garbled in the extract; TR 1.2 d). The curve form is interpolated
linearly between points and NOT extrapolated: a speed or force outside the points gives
`OUTSIDE_ENTERED_CURVE` (L10, as `mill_limits`'s power curve).

### Effect (package 3's gauge at the run screw position)
`h = S + P/M - O(V, P)` [TR-TIE16 EX eq. 3]; the term enters as its change from the run state,
`dO = O(V, P) - O(V_run, P_run)` (zero at run, identity L8); sign: the film thickens with speed and
closes the gap [TR-IJCA9 EX]. Each speed state gains a second gauge estimate "with the bearing
film" beside "without" (both shown; the status rule of SPEC24 package 4 over all estimates). Without
the input: the sentence "The bearing oil film is not included: its coefficients come from a
kiss-roll speed test or the bearing maker, and none were entered." (once per block).

### Tests (`tests/test_coil_states.py` class `BearingFilmTests`, no engine)
Formula values; identity at run; `b` or a curve point of zero refused (L1); outside the curve gives
the status; with a fixture the gauge with the film is thinner as speed rises (sign).

### Documentation
Guide 3.14.x (the term, its two forms, where coefficients come from); register L-COIL-RUN-04 "bearing
film only from entered coefficients; none published for a cold mill"; gap study row `BUILT` (TR
rank 4).

---

## Package 5 — Reel torque and tension budget through the ramps

Header: additive; `mill_limits` gains two optional keys (absent = null; the six committed results
change by added keys only).

### Input: `mill_limits.entry_reel_drive`, `mill_limits.exit_reel_drive` (null or object; validated in `mill_limits.validate`, messages "mill_limits.exit_reel_drive.<key> must be ...")

| key | rule | frame |
|---|---|---|
| `gear_ratio` | > 0 or null | motor speed / reel speed |
| `motor_inertia_kg_m2` | >= 0 or null | motor shaft (as `foil_gauge_control.reels`) |
| `max_motor_torque_n_m`, `min_motor_torque_n_m` | > 0 / >= 0 or null; min < max | motor shaft; the minimum is the lowest torque the drive holds steadily |
| `max_motor_power_w` | > 0 or null | |
| `max_motor_speed_rad_s` | > 0 or null | motor shaft |
| `loss_torque_static_n_m`, `loss_torque_per_rad_s` | >= 0 or null | motor shaft, `M_loss = M_s + k w_motor` [TR-ABBAN VP] |
| `inertia_compensation` | `'on'`, `'off'` or null | |
| `provenance` | nonempty text | |

One source for gear ratio and motor inertia (L20): the drive record; when null there, the
`foil_gauge_control.reels.<side>` value (basis names it); when both are entered and differ, refused
("mill_limits.exit_reel_drive.gear_ratio and foil_gauge_control.reels.exit.gear_ratio differ;
enter one").

### Computation (`physicroll/reel_budget.py`; frames in every key, L22)
Per pass, reel and phase of the timeline (`tension_on`, `ramp_up`, `steady`, `deceleration`,
`tailout`), at the phase's start and end coil radius (the radius extremes of the phase):
```
J_reel_shaft = N^2 J_motor + 0.5 pi rho b (R^4 - r^4)        (foil_gauge frame; mill_dynamics helper)
alpha = a_strip / R      a_strip: exit strip acceleration a (rewind), a h/H (unwind)
rewind (driving):  M_reel = F_x R + J alpha + N M_loss(w_motor)
unwind (braking, positive retards):  M_reel = F_e R - J alpha - N M_loss(w_motor)
M_motor = M_reel / N,  w_motor = N v / R,  P_motor = M_reel v / R
```
[TR-SOL08 FT eq. 11, 12; TR-ABBAN VP; signs per phase: `a` > 0 ramp up, < 0 slow-down; derived in
SPEC25 for the unwind braking frame]. `rho` is `strip_buckling.ALUMINIUM_DENSITY_KG_M3` (flag
`COIL_MASS_DENSITY_FROM_MEMORY`, as `mill_limits`). Rows (mill_limits vocabulary and margins):
motor torque against max and min, power, speed; a missing limit: `NOT_EVALUATED_LIMIT_NOT_ENTERED`
with "not checked: needs the {rewind|unwind} reel motor's {torque limit} ({key})"; a missing gear
ratio or motor inertia: the whole reel `NOT_COMPUTED_NEEDS_INPUT` (no default; L20). A negative
unwind braking torque (the coil must be driven) reads `NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN`
with the sentence "the unwind would have to drive, not brake, here".

Tension error through a ramp, two estimates [TR 1.2 (g), derived there]:
1. **"without inertia compensation"**: `dF = e J a_strip / R^2` with `e = 1`; signs: rewind
   accelerating low, unwind accelerating high, reversed when slowing;
2. **"with compensation"**: with `along_coil.inertia_compensation_error_fraction` entered, `e` as
   entered; else the accuracy one foil-mill listing states while accelerating, ±3 % of the set
   tension [TR-DHM VP; P3-M2 VP], labelled "one listing's stated accuracy, not this mill".
With `inertia_compensation: 'off'` entered, only estimate 1 is shown (the sentence says why).

Gauge error left by the tension error (per estimate of the tension error and per gauge estimate,
open gap and kiss spring, C6): `dh/h = e_se dF_e/F_e + e_sx dF_x/F_x` with the signs of the phase,
and beside it the sum of magnitudes; against the product's thickness tolerance (C7) for the final
checked pass ("during the ramp only: {L} m of strip"); statuses as SPEC24 package 4.

Lowest tension that can be held during a ramp (per reel, phase, estimate): `F_hold = e J |a| / R^2`
at the phase's worst radius, beside the entered reel-tension minimum; status `SET_TENSION_BELOW`
when the set tension is below `F_hold` ("the inertia error alone would be larger than the set
tension: the strip would go slack on the {reel} during {phase}"). This, with the steady minimum of
`mill_limits`, fills L-LIM-02.

Main drive at thread speed and through the ramps (from package 3, per estimate): roll torque and
motor power against `max_torque_per_work_roll_nm` and the power curve (existing keys, existing
vocabulary). The main drive's own inertia torque is not modelled (no roll or motor inertia in the
record): the sentence says so.

Worked numbers to pin (section 0 item 6; demo reels as `p4common.FGC`): F2 at 0.5 m/s² rewind at
0.45 m: J 256.1 kg m², tension torque 408.2, inertia torque 284.6 N m, uncompensated error 632 N
(70 %); at the core 1111 N (122 %); unwind at 0.5 m: 219.3 on 684.0 N m, 439 N (32 %).

### Demo
`along-coil-demo` gains `foil_gauge_control.reels` as in `p4common.FGC` (assumed; the scenario has
none) and leaves `entry_reel_drive`/`exit_reel_drive` null, so the demo shows the "not checked:
needs ..." rows; a test fixture enters full drives.

### Tests (`tests/test_reel_budget.py`, no engine for the arithmetic, under 20 s)
Worked numbers above (1e-9); frame helper identity at `N = 1` and the `N^2` relation (L22); signs
per phase; missing limits and missing gear ratio give their statuses and sentences (L2, L20); the
two sources of gear ratio refused when different; `e = 0` gives zero error; the bare-core case
gives `SET_TENSION_BELOW`; gauge error uses C6's elasticities (identity with a hand case).

### Documentation
Guide 3.14.x (reels: frames, the two tension-error estimates, the lowest holdable tension); 5.3
(the drive keys); register: L-LIM-02 rewritten (what is now checked and what not: the plant's
tension controller, bridles, P4R Part 6 consequence 1), L-COIL-RUN-05 "inertia torque from coil
geometry; drive data entered"; gap study row `BUILT` (TR rank 2).

### Hand back
The demo's and the fixture's reel rows for F2; the lowest holdable tensions.

---

## Package 6 — Roll crown and bending along the coil

Header: additive.

### Design (`physicroll/coil_crown.py`; the stack part in `band_roll_stack.along_history`)
Per pass of `along_coil.passes` and per speed estimate whose heat is defined over the whole
timeline (an estimate with a `BITE_REFUSED` state anywhere in the timeline reads
`NOT_FORMED_BITE_REFUSED_AT_LOW_SPEED` with the speed named; L15: never another estimate's heat):
1. **Heat history**: thermal segments from the timeline: `threading` + `tension_on` at the thread
   speed's heat, each ramp in 10 segments at the mid-speed's heat (section 0 item 4: 40 segments
   differ by at most 3.6 nm), `steady`, `tailout`; heat per width interpolated linearly in speed
   from package 3 (the heat share and the roll fraction of the width section, `thermal_heat_inputs`);
   the strip position, coolant and nozzle levels of the case (healthy header: every nozzle at 1, as
   the stack's `healthy_radius_growth_m`).
2. **Transient**: `roll_thermal.simulate` with the width section's grid, step and ends
   (`_Thermal.kw`, `DEFAULT_NUMERICS` unless entered), initial `'uniform_coolant'` for `roll_start:
   'cold'`, or the steady state at run heat for `'steady'`; record times every 5 s inside the
   threading, ramps and tail, every 30 s in the run [D, SPEC25: analyst choice], and every phase
   boundary.
3. **Stack times**: the phase boundaries and the first recorded times at which the crown has moved
   by each further eighth of its range over the coil [D, SPEC25: analyst choice; section 0 item 5].
4. **Stack**: per stack time and level, `band_roll_stack.along_history(case, w, sp, k_by_level,
   bite, z_m, growth_profiles, strip_centre_m)` (new public function in `band_roll_stack.py`):
   builds the stack with `_setup(...)` on `steady = {'z_m', 'healthy_radius_growth_m': growth(t),
   'strip_centre_m'}`, solves the base state (centre gauge held), takes `held` from
   `_held_for_moves` and runs `bending_for_flat` against the bender range (the section's range rule
   and `range_source`); returns per time and level the base summary (kiss force, kiss length, crown,
   low-order flatness) and the bending search with its status. Warm start from the previous time's
   base state. `sp`, `bite` of the pass from the set-up state (case pass: the main run's; other
   passes: rebuilt with `band_width.shape_params_or_none(case_k, bite_k, w)`), `k_by_level` from C5.
   Needs `width_model.roll_stack.include_thermal_camber: true`; else the block reads
   `NOT_ASSESSABLE` "the roll stack does not include the thermal camber
   (width_model.roll_stack.include_thermal_camber)".
5. **Force through the ramps**: with `'friction fixed'` the force is the run force at every speed
   (exact). For a law estimate the strip law's force per width is taken from package 3 at the speed
   of each stack time, keeping the run state's strip stiffness and bite half-length [D, SPEC25:
   analyst choice]; the coder measures at the F2 thread-speed point of the fixture the bending with
   this approximation against a stack built from a bite derived at that speed (L13); if the
   difference exceeds 1 kN per chock, derive the bite at every stack time instead, and say so.

Outputs per pass, level and estimate: rows `{time_s, phase, exit_speed_m_s, crown_m, kiss_force_n,
kiss_on, bending_for_flat_n_per_chock, bending_status, margin_to_range_n_per_chock}`; summaries:
bending change over the coil, smallest margin to either range end with its time and phase, the
kiss transitions as intervals ("the work rolls start touching outside the strip between {t1} s and
{t2} s", from consecutive stack times; no root search, L3), crown at the end of each ramp as a
share of the run's steady crown. Both levels always (SPEC23 decision). Statuses per row: the
bending search's (`FOUND`, `BEYOND_MAXIMUM_BENDING`, ...); a summary over a level is
`WITHIN_RANGE_THROUGHOUT`, `OUTSIDE_RANGE_AT_SOME_TIME` (times named) or `NOT_ASSESSED_AT_SOME_TIME`.

Sentences: "From the cold start to the end of the run the roll warms and its crown grows from {c0}
to {c1} um; the bending that keeps the low-order flatness flat moves from {j0} to {j1} kN per chock
({pct} % of the bender range {lo} to {hi} kN); its closest approach to the end of the range is
{m} kN, at {t} s ({phase}). The roll temperature is a time simulation; the roll gap at each speed is
solved as if steady." Kiss and the estimates as SPEC24's two-estimate wording.

Run time target: per pass and estimate, transient under 10 s, stack under 70 s with both levels
(section 0: 7.5 s and 2.4-3 s per time, about 20 times); the pass-estimate jobs run in SPEC24's
spawn pool (C4 workers).

### Tests (`tests/test_coil_crown.py`, under 50 s, coarse fixture with the stack numerics 0.04 / 0.02 / 0.02 and the 10 mm / 12-cell thermal grid)
- **Identity (L9)**: `along_history` on the pass's steady growth gives the section's kiss force and
  bending for a flat profile exactly (`==`, same arithmetic; section 0 item 5); the transient's
  crown at the end of a run longer than 60 min equals the steady crown within the measured
  difference (L13).
- **Refinement (L18)**: time step halved; ramp segments doubled; stack sampling at sixteenths:
  crown and bending trajectories within the measured tolerances (pin the measured numbers in the
  docstring).
- Cold against steady start: at the run end the two equal within L13.
- A camber fixture (`work_roll_ground_camber` 15 um on F1, P4R 5.3) where the kiss goes from on to
  off: the transition interval is reported.
- An estimate with a refused low-speed state: `NOT_FORMED_BITE_REFUSED_AT_LOW_SPEED`, others kept.
- Without `include_thermal_camber`: the stated status.

### Documentation
Guide 3.14.x (crown and bending; both levels; the sampling rule; the time scales P4R 5.3); register
L-COIL-RUN-06 "crown transient with the bite heat of quasi-static speed states; no plant thermal
crown against time is published (TR Part 5)"; gap study row `BUILT` (TR rank 5).

### Hand back
The demo's F2 trajectory beside section 0 item 5; timings; the force-approximation measurement.

---

## Package 7 — Tail estimate

Header: additive.

### Design (`physicroll/coil_tail.py`)
Per pass of `along_coil.passes`: entry tension fractions 1, 0.5, 0.25, 0.1, 0.02, 0 of the pass's
entry tension [D, SPEC25: analyst choice], exit tension and speed as at tail speed (the run speed
when the timeline is not computed; said in the basis), friction fixed and, beside it, each law
estimate of package 3 at the tail speed. Per fraction, with the pass's own roll-gap model:
- force at the product gauge;
- gauge at the run screw position, open gap and kiss spring (the two estimates of package 3);
- the linear estimate `e_se * (fraction - 1)` from C6 beside (L9: agrees with the re-solved value
  at fraction 0.98 within the measured tolerance; section 0 item 7 shows the saturation at large
  falls);
- the entry-span trough threshold `strip_shape.trough_critical_lateral_stress_pa` as a share of its
  run value (`sqrt(fraction)` exactly; L8 identity); at zero: "no tension: the entry span has no
  trough threshold; any lateral compression creases it" (status `TROUGH_MARGIN_GONE_NO_TENSION`);
  with an entered or computed lateral stress (`width.troughs.entry_span.lateral_compressive_stress_pa`)
  the fraction at which troughs are expected is reported as an interval of the grid.
Against the product's thickness tolerance (final checked pass, C7): the fraction interval in which
the tail gauge leaves the tolerance ("between 25 % and 50 % of the entry tension"; no root search),
and the length affected from the timeline (`tailout` + heel, exit strip). Statuses per state as
package 3; the domain (section 0 item 7): zero tension is accepted by every model; a pass whose model
refuses at run tension reads `BITE_REFUSED` for every fraction.

Register L-COIL-16 is rewritten: "With no entry tension the trough threshold of the entry span is
zero; the along-coil tail estimate states the loss: the threshold falls with the square root of the
tension, and the gauge at a held screw position grows by {demo value}" (the number read from the
regenerated demo).

Sentences: "If the entry tension falls to zero at the tail with the screw where it was in the run,
the strip of {label} comes out {lo} to {hi} % thicker ({estimates}); the {tolerance} of the product
is used up below {interval} of the entry tension. This is the roll gap solved as if steady at each
tension; how fast the tension falls is not modelled."

### Tests (`tests/test_coil_tail.py`, under 30 s)
Worked numbers of section 0 item 7 on the fixture's own passes (pin the fixture values); the sqrt
identity (exact); the linear estimate agrees at 0.98 (L13); a refused model gives its status for
every fraction; sentences for every status without "None", "n/a" (L2).

### Documentation
Guide 3.14.x (tail); register L-COIL-16 rewritten, L-COIL-RUN-07 "tail pinching and fold-over not
modelled; the tail estimate is a tension sweep"; gap study row `BUILT` (TR rank 6).

---

## Package 8 — Report: "Along the coil"

Header: additive (HTML of results with `setup_check.along_coil` only).

`band_report.py`: inside SPEC24's "Set-up check" part, after the windows (C10), one block "Along
the coil" per pass of the block: (1) the out-of-scope statement and the ramp sentence; (2) the
timeline table (phase, time, length, share, start and end speed) and the trigger sentence; (3) the
speed states at thread speed and at mid-ramp per estimate (force, gauge at the held screw, entry
tension that would hold the gauge), with the L19 sentence; (4) the reel table (reel, phase, motor
torque, power, speed against limits, the two tension-error estimates, the gauge error, the lowest
holdable tension); (5) one inline SVG chart: bending for a flat profile against time, both levels,
the speed estimates as a band, the bender range as two lines, phase boundaries as ticks, generated
from the same rows as the table (L17); (6) the tail table; (7) the benchmark line with
`OTHER_METAL_CLAUSE` where the speed law is mentioned. Colours as SPEC24 package 9.

### Tests (`tests/test_band_report_along_coil.py`, under 30 s, from the committed demo)
Every status word renders; chart points equal the rows (L17); no engine token, forbidden word,
"None" or "n/a"; the clause present wherever TR-BOE20 is named (L21); results without the block
render byte-identically (the seven older demos and the setup-check demo); v1 HTML byte-identical.

### Documentation
Guide 12 (the block).

---

## Package 9 — App: the "Along the coil" card

Read SPEC24 package 10 as built (C10) first; its invariants hold (front screen, causes path
unchanged, no new step, plain wording with units and help, "Don't know" stays null).

- **Inputs:** one new add-on group `coil_run`, "How a coil is run", in "Your mill" on the set-up
  path only, collapsed, one line saying whether it is filled: the `along_coil` keys of package 2
  with plain questions ("Speed while threading", "How fast the mill speeds up", "Wraps left on the
  spool at the tail", ...), each with help naming what a listing gives where one does (thread
  10-20 m/min, TR-DHM VP) and saying it is not a default; `passes` as a choice (last pass / every
  pass). The reel-drive keys of package 5 join the existing mill-limit group (same pattern as its
  other limits). The speed law of package 1 joins the existing tribology questions as one optional
  sub-group "How friction changes with speed" with the steel sentence and the clause (L21).
- **Card** (result page, after SPEC24's three cards; one card pattern): sentence = the bending
  sentence of package 6 and the tail sentence of package 7 for the last pass; one chart = bending
  against time (both levels, the estimates as a band, the range lines; drawn from the result rows,
  L17); "how to read this" line: "Each line is one way the tool models the strip's push back on the
  rolls; the band is the range of speed laws; the grey lines are the bender's limits."; details
  collapsed: timeline table, reel rows (with the "not checked: needs ..." lines), tail rows, the
  out-of-scope statement.
- `plain_summary` view `along_coil_view`; `FLAGS` sentences for every new flag; `GLOSSARY`:
  "threading", "ramp", "tail-out", "heel", "inertia compensation", "bearing oil film".

### Tests (`tests/test_band_app_along_coil.py`)
Question-table invariants for the new group; unit round trips; preset round trip; the causes path's
step and question counts unchanged; the card from the regenerated demo (numbers in the result, no
engine tokens, forbidden words, "None"); chart equals rows; the clause; a partial case (no reel
drives) readable. Desktop and phone screenshots of the group open and closed and of the card,
reviewed before acceptance.

### Documentation
`docs/band-app.md` (the group, the card, what it can and cannot say); README one sentence.

---

## E. End of Phase 4b (after package 9)

1. On a separate worktree: the full suite as CI runs it on Python 3.10 and 3.12 (`python -m
   unittest discover -s tests`, the one place discover runs), `scripts/smoke.py`,
   `scripts/check_installed_wheel.py`; record counts and the ten slowest modules; split any module
   above 50 s.
2. Regenerate every artifact pair (eight scenarios with `along_coil` and the survey); run
   `verify_additive.py` against the commit before package 1: changes are added keys only; the
   generated benchmark block of `docs/limitations.md` and the guide's benchmark table have added
   rows only; scores, standings, ranks and leaders identical.
3. `python -m physicroll.limitations --check docs/limitations.md` exits 0; the L21 test passes.
4. Gap study section 11: rows for TR ranks 1 to 6 and the report/app block; TR ranks 7 and 8, the
   head gauge at thread speed and tail pinching listed as not built with the reasons.
5. `verify_tests.sh` (docs/dev copy, by the owner) names `test_speed_law`, `test_coil_course`,
   `test_along_coil`, `test_coil_states`, `test_reel_budget`, `test_coil_crown`, `test_coil_tail`,
   `test_band_report_along_coil`, `test_band_app_along_coil`.
6. The app consolidation pass of SPEC24 E.7 repeated for the new group and card.
7. Not a coder task: the owner copies this brief and `s41/p4b/` into `docs/dev/gap-implementation/`
   (`SPEC25.md`, `prototypes/phase4b/`), updates the README table, and records the contract-check
   mapping of package 1 as an amendment.
8. PR description: one line per package; that nothing feeds the shortlist; that every along-coil
   value is a screening value with the speed law as a range; the steel benchmark with its verdicts
   and the clause; what is out of scope and why; the open points with the defaults taken; run times
   of the demo; that nothing was compared with a mill.

## O. Open points (each with the default this brief implements)

| # | point | default implemented | alternative |
|---|---|---|---|
| O1 | TR-BOE20 tensions and torque are not in the repository's transcription | tensions assumed 100 MPa both sides (0 MPa as a sensitivity row); torque recorded without reference | the owner transcribes the tension and torque columns of Tables E.21, E.24, E.39, E.42 (read by the research) and the cases are re-pinned |
| O2 | Speed estimate with no law entered | SPEC24's two ends (fixed, placeholder) plus the steel sentence; no steel-shaped estimate | a third end "steel form": plateau plus exponential anchored at the entered friction, e-folding 0.9-2.5 m/s scaled by the oil viscosity ratio (TR Part 4) |
| O3 | Ramp shape | constant acceleration, rate or time entered | an S-curve with rounded corners (TR-OZA12); the foil mill's tension-limited ramp (TM-LC18) |
| O4 | Ramp when only `foil_gauge_control.speed.ramp_limit_m_s2` is entered | not used: "needs the ramp" | use the gauge loop's ramp limit as the ramp, labelled |
| O5 | Passes along the coil | the last checked pass (`'last_checked'`; about 1.5 to 3 min with three estimates) | every checked pass (about 8 to 15 min with four workers) |
| O6 | Roll start | cold (after a roll change) | steady (back-to-back coils), or both |
| O7 | Second tension-error estimate when no compensation error is entered | one listing's ±3 % while accelerating [TR-DHM VP] | the uncompensated estimate only |
| O8 | Bearing film | off; two forms when entered | the `saturating` form only |
| O9 | Tail tension fall | a fixed grid of fractions, as if steady at each | a tension decay in time with the press board (needs plant data) |
| O10 | Along-coil results and the 4a table | a separate block beside the per-pass table; the weakest margin of the table unchanged | rows in `passes[].rows` with scope `along_coil` (the reel rows and the bender margin would compete for the weakest margin) |
| O11 | The scenario's coil sizes disagree (kinematics 1.0 / 0.9 m, `width_model.coil` 1.0 m, P4R's 1.2 m) | timeline from `along_coil.entry_coil_radius_m`, else `kinematics.entry_coil_diameter_m/2`; exit coil from mass balance; the demo enters 0.5 m | correct the mill-data scenario's kinematics (a change of a committed scenario; declared) |
| O12 | `tribology.speed_law` in the chatter scan and the foil gauge speed sensitivity | not used there (committed artifacts unchanged) | used everywhere the placeholder slope is used (declared changes when entered) |
| O13 | Rate term of the flow stress | not added; the benchmark records the sign discrepancy on thick strip | an optional rate law in the benchmark and the speed states (needs a rate coefficient for 1235/8079 foil; LB1 gives m about 0.027 for 1235-H18) |
| O14 | Force through the ramps in the stack | strip law force updated, stiffness and bite length kept (measured by the coder, package 6 step 5) | a derived bite at every stack time |
