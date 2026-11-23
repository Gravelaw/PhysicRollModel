# SPEC23 — Phase 3a: mill limits, the roll stack with the closed gap, strip coupling, edges, spray rows, two recipe rules

Repository `/home/user/PhysicRollModel`, planned against commit `5146dfb` (branch
`claude/rolling-mill-stress-simulation-5kydfq`, level with `main`; Phases 0-2 merged). Eleven work
packages, executed one at a time in the order given, each leaving the repository green. A coder
reads section R (rules) and section 0 (what the planner measured) and then ONE package; nothing
else in this brief is needed for that package. Do not commit or push. Do not touch `docs/dev/`
(the app package edits only `docs/dev/gap-implementation/app-page-sources/`).

Source of every new fact: [`docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md`](../../research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md)
(source ids `P3-...`, tags as printed there), the earlier reports of the same folder (ids `SS-`,
`BT-`, `SN-`, `PT-`, `TM-`, `PK-`, `BF-`, `BG-`) and what this brief derives (`[derived in
SPEC23]`, with the derivation in the package) or computes (`[computed, s30/p3a/<script>]`).
Nothing else is a source. No network.

## Scope and the owner's decisions (fixed; not reopened here)

- Phase 3 is split. **3a** (this brief) is what a later product-first "recipe" phase needs.
  **3b** (surface generation, chatter extensions, coil creep, pack rolling, elastic strip zones,
  in-bite hardening, downstream steps) is not in this brief.
- Order: (1) mill limits and pass margins; (2) roll stack, with (3) the closed gap (roll kiss) in
  the SAME solver and (4) the published cases as benchmarks; (5) strip coupling in full; (6) tilt,
  wedge and off-centre strip (full-length stack); (7) roll ends and strip edges; (8) multi-row
  spray header. Two light rules join 3a for recipes: a softening check against coil temperature
  and time (gap B7, light) and a pinhole table by gauge (gap B5, rule). No model for either.
- Start with the SIMPLE SYMMETRIC stack (slit beams, influence functions), about the size of
  the research prototype. The closed gap is built with the stack, not after.
- Tension feedback: the stack is computed at BOTH feedback levels, the published pointwise form
  and the repository's width-coupling kernel, and both are shown. Neither is chosen.
- The local stripe-transfer spread (pointwise against kernel, about ten-fold at foil gauge) is
  NOT a goal: the research showed the stack does not settle it (section 0, finding 1, re-run).
  Keep reporting the spread; never promise to close it.
- The research's Part 4 lists statements of the guide and the register that it contradicts.
  The package that touches each subject corrects them, with the source, and records the
  correction under "Statements later corrected" in `docs/research/band-screening-2026-11/README.md`
  (the pending bullet there is split per subject and each part is moved to a done bullet by the
  package that corrects it; package 6 removes the pending bullet). A coder states what a paper
  says only where the research marks it `FT` or `EX` with the equation or page; where the
  research is unsure (its "not verified" list, Part 4), the text says so.

## Packages

| # | Package | What a user gets | Depends on | Size (lines with tests and docs) |
|---|---|---|---|---|
| 1 | Mill limits and pass margins | Optional `mill_limits` record; per pass: force, torque, power against speed, speed, reel tensions with their minima, coil and spool, roll diameters, width; margins and statuses | none | 550-700 |
| 2 | Roll stack solver with the roll kiss | New module `physicroll/roll_stack.py`: symmetric four-high slit-beam stack, WR-BUR and WR-WR (kiss) contact in one active-set solver, three held quantities; self-checks; nothing in the engine | none | 750-900 |
| 3 | The roll stack in the engine | Optional `width_model.roll_stack`; `width.roll_stack` at both feedback levels: loaded gauge profile, crown, edge drop, kiss force, share, length and stiffness, bending influence, bending for a flat low-order profile, kiss onset in camber, bending and width; crown heredity row, foil-regime kiss block, bending margin; closed-gap and feedback-literature corrections | 2, 1 | 800-950 |
| 4 | Stack outputs into the flatness loop and the gauge section | Bending as a computed actuator of the spray loop (opt-in); gauge sensitivities with the computed kiss stiffness beside the entered or zero one | 3 | 450-600 |
| 5 | Benchmarks of the stack | `P3-JIA11-T2-KISS`, `P3-MAS83-F17-KISS` in `physicroll/benchmarks.py`; three `NOT_ENCODED` entries; report-level corrections | 2 | 350-450 |
| 6 | Strip coupling in full | Entry profile and entry flatness in the stack (crown heredity out of the model), the entry-tension term of the pointwise feedback (option), the lateral-flow filter (option, shape chain and kernel row), finite spans as a flag; the last Part 4 correction | 3 | 650-800 |
| 7 | Full-length stack: tilt, wedge, off-centre strip | `roll_stack.solve_full_stack` (rigid-body unknowns per roll); tilt influence, wedge, off-centre strip, kiss per side, tilt for a level strip; the half model is used whenever it applies | 2, 3 | 650-800 |
| 8 | Roll ends and strip edges | End loss and edge heaters in `roll_thermal` (opt-in, bit-identical default); fall-off length beyond the strip edge with its closed form; edge tension indicator from the stack against an entered limit | 3, 7 (off-centre) | 600-750 |
| 9 | Multi-row spray header | Optional `width_model.spray_rows`: rows with roles, flow shares, what stays on, coolant temperature per row; thermal weight from all rows; the oil-supply bound chosen by header type | none (8 for hot-edge rows) | 650-800 |
| 10 | Two recipe rules | Optional `recipe_checks`: softening check of the coil against temperature limits and time above them; pinhole acceptance limit for the final gauge by product standard and grade | 1 (pass list); Phase 2 coil temperature | 450-600 |
| 11 | Guided app | Two new groups ("The mill's data sheet", "Roll drawings and grinding"), questions in existing groups, three cards, flag sentences | 1-10 | 800-950 |

Then: the end-of-phase checklist (section E), the open points for the reviewer (section O).

## Reviewer's amendments (2026-11-22; these hold over the packages below)

- **A1, open point O13: a separate demo.** No existing scenario or demo gains a non-null new
  input. Wherever a package says "the battery-foil scenario (or demo) gains" an input
  (`mill_limits` in package 1, `width_model.roll_stack` in package 3, the options of packages 4
  and 6 to 10), the input goes into a NEW scenario `scenarios/band_diagnosis_mill_data.json` with
  the artifact pair `artifacts/band_diagnosis/mill-data-demo.*`, generated by the same command as
  the others. Package 1 creates it: a copy of the battery-foil scenario in every respect except
  that the optional sections that only slow it are dropped (the flatness control, the zone step
  test and the friction stripe screen, as the realistic-header demo does) and the new input is
  added; its notes say what it is for and that the limits are a synthetic record from sales
  listings, not a mill. Later packages add their inputs to this scenario and regenerate its
  pair. The planner's worked numbers quoted "on the battery-foil demo" are bite and pass numbers
  and apply to it unchanged; where a number depends on a dropped section, say so and pin the
  implementation's value. Reasons: many test modules run the battery-foil scenario and must stay
  under 50 s, and the headline demo's flags must not change because of a synthetic limit record.
  Add the new artifact to every list of demo artifacts in the repository (tests such as
  `tests/test_band_demo_no_failures.py`, the README table, the guide's list; the app's worked
  examples in package 11) and say where. The five existing demos change only by the new
  not-supplied entries (and by the declared text corrections of package 3).
- **A2, the other open points:** the defaults of section O are accepted as written (O1 to O12,
  O14 to O18). O16 and O17 are limits of the sources, not choices: the pinhole rule is the
  sourced acceptance limit by gauge and grade only, and the softening check is onset
  temperatures and the published 90 C statement only, with no kinetics; each says so in its
  result, its register row and its guide text.
- **A3, prototypes.** After review the planner's scripts are also kept in the repository at
  `docs/dev/gap-implementation/prototypes/phase3a/` (`p3a/`, `p3r/`); coders may read either copy.

- **A4, two corrections found while building package 2 (they hold for packages 3 to 8).**
  (a) The held quantity "screw position" is the limit of a STIFF housing (the bearing axis is
  held); a soft housing holds the load. Where a package says the opposite, read it this way;
  `roll_stack.py` and guide 7.16 state it correctly. (b) With the kiss active one Newton step is
  not a tangent (the iteration lags the kiss patch widths), so every sensitivity of the stack
  (kiss stiffness, bending and tilt influence, onset searches) is formed from RE-SOLVED states,
  never from one linear step; the open-gap one-step error is second order (1.5e-4 at 1 kN per
  chock). The solver's status words and constants are those of `roll_stack.py` as committed;
  its flags are mapped into `band_plain.FLAGS` and the flag register by package 3.

- **A5, as built in package 3 (holds for packages 4 to 11).** The engine section lives in a new
  module `physicroll/band_roll_stack.py`; `band_width.roll_stack_section` is a wrapper. The
  width-onset search stops at `min(L_w, L_b) - 4*overhang_slice`. Which side of an onset the
  rolls touch on comes from the data (`rolls_touch`: below or above), never from a fixed word.
  Mill-limit rows carry per-level `levels` and the status `NOT_EVALUATED_ROLL_STACK_UNDECIDED`.
  `foil_regime.implications[0]` was reworded as a trade-source statement with the published
  counter-evidence. STILL TO CORRECT, by package 4 (it touches the gauge section):
  `levers.foil_regime_note` and `gauge_control.foil_regime_note` (`band_diagnosis.py`, "where
  load is no longer a gauge actuator") state the same trade claim as fact; reword them the same
  way and, when the case has a computed stack, point to its load-step share.

- **A6, as built in package 4 (holds for packages 5 to 11).** Every sentence about what load
  does at closed gap comes from `physicroll/closed_gap_wording.py` (`trade_claim()`,
  `stack_share_sentence()`); do not write that claim anywhere else. The loop's bending actuator
  is a linearisation about the starting state, driven by the pointwise level, with the kernel
  level beside it; every run with the bender carries `bending.tangent_check` (the stack re-solved
  at the end bending) and the flag `BENDING_RESULT_INDICATIVE_ROLL_CONTACT_CHANGED` above a miss
  of 10 %. The loop's bending setting is minus the physical bending change; results report the
  physical one. Rule for every later package: every new result block gets its form in
  `band_report.py` with a render test in the same package, whether or not a demo carries it.

- **A7, as built in package 6 (holds for packages 7 to 11).** The stack takes an entry profile
  and entry flatness (`with_entry_profile` per level) and an optional third feedback level with
  the entry-tension term; a uniform entry profile is zeroed exactly. The effective heredity
  coefficient is read 25 mm from the edge with the state's mean gauge. The lateral-flow filter
  at the kernel level is the kernel called with `xi*F`, as specified: it gives band ratios of
  1.07 / 1.02 / 1.01 / 1.00 at 20 / 50 / 100 / 300 mm, NOT the planner's estimate of 0.70 / 0.94
  / 0.99 / 1.00 (which scaled the kernel stiffness with `F`); the implemented numbers are the
  model's, and the conclusion that the filter barely moves a band once the feedback is in holds
  either way. With the filter the band-wise saturation is skipped (the chain is linear).

- **A8, as built in package 7 (holds for packages 8 to 11).** `roll_stack.solve_full_stack`
  with `full_slices`, `full_gauge_at`, `full_screw_positions`, `full_zone_readings`; the engine's
  `levels.<level>.full_length` and `full_length_inputs`. Frame: near side is `x < 0` (the barrel
  end `z = 0`), far side `x > 0`; the tool does not know which is the drive side. Tilt is
  `S_far - S_near` of the upper pair from the base state; positive opens the far end. With an
  off-centre strip the levels are `FULL_LENGTH_ONLY` (the half model's sensitivities, searches,
  onsets and heredity are not formed). One full-length state costs about 1.2 s at the default
  layout (0.25 s for the half model); the mill-data demo carries no tilt for that reason.

- **A9, as built in package 8 (holds for packages 9 to 11).** `width_model.roll_ends` (end loss
  and edge heaters; absent, zero or a zero-power heater give bit-identical floats);
  `width.thermal_steady.edge_falloff` (closed form and a fitted length; the fit is within 4 % of
  the closed form at the demo's Biot number, not 2 %); `levels.<level>.edge_tension` (the mean
  over the last 25 mm at each edge, with `edge_tension_limit_pa` compared against the tension
  ABOVE the mean exit tension). On the mill-data demo every level is slack at the edge and is
  reported as outside the linear model, with no tension given. The steady thermal model still
  refuses a roll whose only cooling is through its ends.

- **A10, package 9 as built, with one point where the reviewer overruled the brief (holds for
  packages 10 and 11).** `physicroll/spray_rows.py`; `width_model.spray_rows`; one row of share 1
  reproduces the single-row header bit for bit. For a header of rows in which the rows that stay
  on wet the whole strip, the default of `local_coupling.event_oil_supply` is `follows_valves`,
  NOT `held` as package 9's text says: with the rows entered, the header itself says which rows
  keep supplying, and "following the valves" computes exactly that; `held` would ignore the oil
  of the rows that closed and can hide starvation (fixture: +21.4 I-units held against -9.3
  following, where the stay-on row supplies 0.29 of the film's need). `held` is reported beside
  it as the carry-over bound; each event states whether the two bounds coincide and the ratio of
  the remaining supply to the film's need at the worst lane. The flag is
  `OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON`. The single-row header is unchanged (both bounds, no
  default). `screens.spray_coverage` is `NOT_ASSESSED_HEADER_OF_ROWS` when rows are entered. The
  mill-data demo carries no rows (they would move the stack numbers pinned by packages 3 to 8).

- **A11, package 10 as built (holds for package 11).** `physicroll/recipe_rules.py`, the
  optional section `recipe_checks`, the tables in `band_products.py` (generated into the product
  guide). Pinhole acceptance limits from three standards; softening onsets per alloy, including
  the vendor statement for 1235-H18 (applied only when the case enters that temper; otherwise
  `ONSET_STATED_FOR_ANOTHER_TEMPER`); the battery 90 C statement. One strict comparison for
  every published maximum (`band_products.exceeds_published_maximum`): a coil at exactly the
  limit reads as within, and the basis says the source does not define the boundary. The
  mill-data demo has no coil temperature, so its softening check is not assessable and says so.

- **A12, package 11 as built.** The guided app has 14 add-on groups and 139 questions (from 12
  and 95); the default path keeps its three steps and question counts. Two new groups, "The
  mill's data sheet" and "Roll drawings and grinding", each with sub-headings
  (`band_plain.ADDON_SUBHEADINGS`; every question under exactly one). Three new cards: "Can the
  mill do these passes?", "What the rolls do: gauge across the width, kiss and bending", "Coil
  and product rules". The roll-model card names its two lines by what they assume ("if strip
  tension acts strongly on the gauge" / "if it acts weakly", decided from the larger feedback
  stiffness), never "pointwise" or "kernel" outside the details and the glossary, and carries a
  block "What this means for the mill" of at most four lines. A schedule row that repeats the
  case pass is shown once. A quick run uses coarser roll-model slices (40 / 20 mm instead of
  20 / 10 mm) and says so; on the mill-data example the kiss force then reads 58.7 to 65.2 kN
  instead of 54.4 to 61.1 kN. App limits on record as `L-APP-09` to `L-APP-11`: several spray
  rows together with nozzle marks, valve events, a step test or valve groups are refused; a
  thickness scan as entry profile is case-file only; the width chart is drawn for the half
  model only (a full-length case gives its numbers in words). Tests:
  `tests/test_band_app_phase3a.py`.

- **A13, end of phase 3a (section E, as run on 2026-11-23).** The complete suite, module by
  module, on Python 3.12 and 3.11 in a separate worktree at package 11: 140 modules, 1,674 tests
  on each, all passing, with the smoke run and the wheel check. One module was above the 50 s
  rule alone and was split (`tests/test_band_thermal_sensitivity_review.py`).
  `tests/test_limitations_register.py` and `tests/test_benchmarks.py` sit at 45 to 56 s because
  both run the whole benchmark harness once; they are not split. Against the merge of Phases 0
  to 2 the committed results differ by added keys and by the five text paths declared in
  package 3; no score, standing or leader changed. After that run, one correction package
  followed (roll power at a forward slip of 0.5 or more, two register tables, the coil sizes of
  the mill-data scenario, the PK-S16 catalogue record): its changed paths are in its commit
  message and in the README of `docs/research/band-screening-2026-11/`.

## Prototypes (planner's scratch; copy, do not import; where they differ from this text, this text holds)

All under `/tmp/claude-0/-home-user-PhysicRollModel/2f99237c-57ca-5a74-a3d6-b1fb23e86cf7/scratchpad/s30/`
(the other files in `s30/` belong to an earlier task). Every pinned number in this brief names the
script beside it; each script's output is saved beside it as `<name>.out`.

| path | what it is | packages |
|---|---|---|
| `p3r/*.py`, `p3r/*.out` | the research prototypes of `docs/dev/gap-implementation/prototypes/phase3-research/`, copied and re-run (run times in `p3r/*.time`) | 0, 2, 3, 5 |
| `p3a/limits.py` | per-pass force, torque, roll power, reel tension forces, coil mass on the battery-foil demo through the repository's own bite cache; power-balance cross-check | 1 |
| `p3a/stack.py` | the SPEC23 solver (symmetric half): slices with edges on the strip edge and barrel ends, influence coefficients, patch kernel, approach laws, active sets, held quantities, residual in the stop rule, damped restart after a cycle | 2-7 |
| `p3a/check_demo.py` | demo mill with the research's linear strip law: kiss onset table, widths, load steps, bending table | 2 |
| `p3a/checks.py` | refinement, invariance, closed-form cosine transfer, held-quantity cross-checks, identity, kiss floor, bending reaction | 2 |
| `p3a/numerics.py` | slice layouts against a 5 mm reference (accuracy and cost) | 2, 3 |
| `p3a/demo_common.py`, `p3a/engine_pins.py`, `p3a/onset_graded.py`, `p3a/onset.py`, `p3a/engine_demo*.py` | the engine flow on the committed battery-foil artifact: base states at both levels, kiss stiffness, bending influence, bending for a flat low-order profile, kiss onsets | 3, 4 |
| `p3a/bump.py` | research finding 1 re-checked with the SPEC23 solver | 0, 3 |
| `p3a/bench.py` | P3-JIA11 Table 2 and P3-MAS83 Fig. 17 through the SPEC23 solver | 5 |
| `p3a/heredity.py`, `p3a/lateral.py` | crown heredity out of the stack; the lateral-flow filter with the feedback | 6 |
| `p3a/stack_full.py`, `p3a/check_full.py` | full-length stack; agreement with the half model; tilt; off-centre strip | 7 |
| `p3a/ends.py` | axial fall-off beyond the strip edge: closed form against the repository's steady solver | 8 |
| `p3a/edge.py`, `p3a/edge2.py` | edge tension indicator: a point value 5 mm from the edge (does not converge) and the 25 mm mean (converges) | 8 |
| `p3a/rows.py` | cooling weight of a two-row header under a closed zone | 9 |
| `p3a/recipe_tables.py` | the sourced pinhole tables and the gauge-band lookup rule; softening statements | 10 |

Run from `s30/p3a/` with `python3 -B <script>` (scripts that import the repository need
`PYTHONDONTWRITEBYTECODE=1` so nothing is written into it). `SW=<slice width>` and
`LAYOUT=default|quick` are environment switches of the engine scripts.

---

## R. Rules every package satisfies

A coder who reads this section and one package can work. Where a package and this section
disagree, the package holds for that package only, and says so.

### R.1 Project rules

- **R1 Standard library only.** No numpy or scipy; plain lists; dense Gaussian elimination of a
  few hundred unknowns is fine. Python 3.10 to 3.13 (CI runs 3.10 and 3.12 on Linux and
  Windows): no syntax or library call newer than 3.10.
- **R2 SI units**, a unit suffix in every field name (`_m`, `_pa`, `_n`, `_n_m` for N/m line loads
  and stiffnesses, `_n_per_chock`, `_w`, `_m_s`, `_k`, `_s`). Angles in radians. Lines <= 100.
- **R3 Results are JSON-safe** (`json.dumps(result, allow_nan=False)` works; no NaN, no inf, no
  tuples of objects, no complex numbers). The top-level result keeps status
  `SCREENING_RESULT_NOT_PLANT_VALIDATED`; each new section carries its own status string from a
  fixed vocabulary, `flags` (UPPER_SNAKE) and `limitations` (sentences). Never claim validation,
  probabilities or certified causes.
- **R4 Tags travel with numbers.** `FT`, `EX`, `AB`, `VP`, `[from memory]`, `[derived]`,
  `[computed]`, and this brief's `[derived in SPEC23]`, `[D, SPEC23: analyst choice]` go into the
  code comment at the constant or formula, the result's `basis` entry and the documentation
  sentence. A tag is never upgraded. A source is cited by its id (`P3-JIA11 FT eq. 4`). Do not
  add a constant, threshold or formula that is not in this brief; if one seems missing, stop and
  report.
- **R5 Opt-in.** Every new case key is optional; `validate_case` normalises an absent key to
  `None` (or the stated default) so the `inputs` block of every result gains the key with a null
  value. Every new result section exists in every v2 result: without its input it is
  `band_process.not_supplied('<reason>')`; a new TOP-LEVEL section also exists in v1 results as
  the same not-supplied entry, and the v1 HTML report stays byte-identical. Without the new inputs
  the committed artifacts in `artifacts/band_diagnosis/` change only by added keys. A package that
  must change an existing value says so in its header and lists every moved path; no hypothesis
  score, standing, rank or leader changes unless the package is declared as changing evidence
  (no package of this brief is).
- **R6 Evidence.** No package adds or changes an evidence item, a hypothesis, an observation key
  or a criterion string. Nothing new is read by the tally.
- **R7 Register.** Every reduced model, exception, analyst choice and flag gets its row in
  `docs/limitations.md` in the same package: add the row by hand in the right area table, map
  every new flag in `physicroll/limitations.FLAG_REGISTER`, give every new analyst-choice
  constant a tag that `limitations.ANALYST_CHOICE_PATTERN` catches (on the assignment line) and a
  row in part 4, then run `python -m physicroll.limitations --write docs/limitations.md`.
  `tests/test_limitations_register.py` must pass. A benchmark verdict outside the agreement band
  appears in part 5 by the generator.
- **R8 Plain flag sentences.** Every new top-level flag gets one plain sentence in
  `band_plain.FLAGS` (no engine tokens, no word of `band_plain.FORBIDDEN`) in the package that
  introduces it. That is the only app work of an engine package; questions, cards and the page
  are package 11.
- **R9 Gap study.** `docs/simulation-coverage-gaps.md` is not rewritten: a package appends or
  extends rows of section 11 (status words as there; this brief adds none). A statement of the
  study that the research contradicts is corrected by a section-11 row with status
  `TEXT_CORRECTED` naming the row and the source.
- **R10 Docs move with code.** `docs/band-diagnosis.md`: inputs in 5 / 5.3, theory in the
  section the package names, report in 12, verification in 13, limitations in 14 (and the
  pointer to the register), sources in 15. Numbers quoted in a document are read from a
  regenerated artifact or a test, never typed from this brief.
- **R11 Tests.** `unittest`, `tests/test_<name>.py`; each module under 50 s when run alone on the
  development machine; never `unittest discover` in an agent run (the full suite takes about
  40 minutes). Recomputed values are compared with stored ones through
  `tests/json_close.first_difference` or `assertAlmostEqual`, never by string equality of
  floats. Process pools use the spawn context. Files are read as UTF-8. Wall-clock budgets in a
  test allow three times the development-machine time.
- **R12 Coders do not commit or push and never touch `docs/dev/`** (package 11 edits only the
  page sources and runs `build.py`; `physicroll/band_app_assets.py` is never edited by hand).

### R.2 The twelve lessons of the Phase 0-2 review (each package has tests that follow from them)

- **L1 No division by a zeroable input.** For every input (and every quantity derived from one)
  that validation allows to be zero, decide whether zero is refused (message names the key and
  says why) or handled (a stated branch), and test that case.
- **L2 One null, one meaning.** Every search, fit or threshold returns a `status` beside its
  value; a null value never stands for two outcomes. Every sentence built from a result words
  each status separately. No "n/a", "None", "null" or internal array bound reaches a sentence a
  plant reader sees (test: render every sentence of the section for every status and search the
  text for those tokens).
- **L3 Root-finders verify.** The bracket is verified before (a sign change of the function at
  the two ends, both evaluated by the full model) and the residual after (the function at the
  returned value, from a full solve, below the stated tolerance). The refined value decides,
  never the nearest grid sample. "Not found in range" is its own status with the side named,
  never a physical verdict.
- **L4 Resolution does not change the problem.** Every solver gets a refinement test (the
  answer converges; the tolerance is measured and stated) and an invariance test (the same
  physical input cut differently gives the same answer at the same positions). Slice or cell
  boundaries never move a physical edge (strip edge, barrel end).
- **L5 Weighted by size.** Means, sums and norms over cells or slices of unequal size are
  weighted by the size (slice width, zone coverage).
- **L6 Optional sections fail alone.** An error inside an optional section shows as that
  section's own status (`band_width.failed` / `not_assessable` pattern) and never aborts
  `diagnose`; a supplementary estimate never discards the main result it accompanies.
- **L7 Frames and regimes.** Every reused helper states the frame and unit of each side (per roll
  or per pair, radius or diameter, per width or total, per chock or total, roll shaft or motor
  shaft, entry or exit, centre or mean gauge) in its docstring, and a test checks one conversion.
  No regime is assumed (open gap, positive bending, tension, cooling, positive reduction): the
  other one is handled or refused by name.
- **L8 Changes by one helper.** A change between two states is formed by evaluating both against
  the same reference and subtracting, in ONE helper; each such place has an identity test
  (nothing changed gives exactly zero on a non-uniform start).
- **L9 Two implementations agree.** Where two implementations of one model exist (closed form
  and solver; half model and full-length model; tangent and finite difference; the stack in the
  rigid-beam limit and the repository's transfer formula), a test compares them.
- **L10 No silent clamp.** No clamp or rounding of a solution to a grid; refuse with a plain
  message naming the quantities, or report what was done (a numerical floor used only to
  linearise is stated in `basis` and shown not to change the answer).
- **L11 Cross-platform floats.** Python 3.12 changed `sum()` of floats, so results differ in the last
  digits between CI jobs: use `math.fsum` for sums over slices, cells and zones; no rounding-level
  number inside a string (format to at most 4 significant digits); ties resolved deterministically
  with a stated tolerance; no wall time in a result.
- **L12 Plain reasons; model range.** Reasons are plain sentences. A quantity outside a model's
  range gets an "outside the model's range" status with the quantity and the bound, not a failed
  assertion.

### R.3 End of every package, in this order

1. The package's own test modules, then `bash <scratchpad>/verify_tests.sh <new modules>` (the
   copy in the scratchpad root is the one to run) and `python scripts/smoke.py`.
2. Regenerate the six artifact pairs into a scratch directory
   (`python -m physicroll.band_cli scenarios/band_diagnosis_<name>.json --out <scratch>` for
   `battery_foil`, `lengthwise_bands`, `thin_gauge_chatter`, `bearing_order`,
   `realistic_header`, and `--product-survey --out <scratch>`), copy them over
   `artifacts/band_diagnosis/` only after step 3.
3. `python <scratchpad>/verify_additive.py` from the repository root: classify every path (added,
   grown, changed, removed). For an additive package: zero changed and removed paths. The score
   check `[(h['id'], h['score'], h['standing'], h['rank']) for h in result['hypotheses']]` and
   `leading_hypotheses` are equal before and after in all six results.
4. `python scripts/check_installed_wheel.py` when the package adds a module or a resource.
5. Register (R7), docs (R10), gap study rows (R9).
6. Hand back (each package's own format, at most 400 words).

### R.4 Shared definitions used by several packages

- **Mill coordinate.** `x` along the barrel from the MILL centre (the barrel centre), metres;
  the thermal model's `z` runs from 0 at the barrel end of the first nozzle, so
  `x = z - L_w/2`. The half model (packages 2-6) covers `x >= 0` and needs the strip centred
  (`width_model.strip_centre_m` null or equal to `L_w/2` within 1e-9 m); package 7 removes that
  restriction.
- **Signs.** Upper roll pair; displacements positive AWAY from the pass line. `q` WR-BUR line load
  (N/m, >= 0); `s` gap-side line load on the work roll: strip force per width under the strip,
  WR-WR kiss force per length outside it (>= 0). `J` bending force PER CHOCK (N), positive opens
  the gap at the barrel ends ("increase bending"), negative closes it ("decrease bending").
  Radius cambers (ground and thermal) are radius deviations of ONE roll, positive = larger roll.
- **Gauge, crown, edge drop.** The exit gauge is known at slice centres only (between them the
  collocated force does not pin it: see package 2, "where the gauge is known"). A gauge at another
  position is the linear interpolation between slice centres; the centre gauge is the even
  quadratic `h(0) = (x2^2*h1 - x1^2*h2)/(x2^2 - x1^2)` through the first two slice centres
  [derived in SPEC23]. `crown_25_mm_m` = centre gauge minus gauge 25 mm from the strip edge
  `[D, SPEC23: analyst choice; a C25-type crown, convention from memory]`; `edge_drop_m` = gauge
  at 115 mm minus gauge at 15 mm from the edge [P3-WEI23 EX]. Both are on the GAUGE (both rolls).
- **I-units of the stack.** `eps_i = xi*((H_i - H_bar)/H_bar - (h_i - h_bar)/h_bar)` plus the entry
  flatness of package 6, `I_i = 1e5*(eps_i - mean_w(eps))`, with width-weighted means over the
  strip slices (L5); `xi` is the case's shape-disturbing coefficient (default 1).
- **Feedback levels.** `pointwise`: `K = N_x'*E_strip*xi/h` (the shape chain's
  `tension_feedback_stiffness_per_width_pa`) [form: P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19;
  P3-MAS83 FT flow chart]. `kernel`: `K` = the `feedback_stiffness_per_width_pa` of the
  `no_lateral_velocity` closure of `width.shape.width_coupling` [D, re-derived in SPEC19].
  A level whose `K` is not defined (kernel not defined, supplied shape inputs) is reported as
  `NOT_DEFINED` with the reason; the other level still runs.
- **Zone readings.** When `measurement.shapemeter` is given, stack profiles are also given as
  zone means (overlap-weighted over the strip and its mirror image, minus the strip mean), the
  zone layout of `band_sensors`. The low-order coefficients use
  `flatness_control.low_order_basis` (weighted Gram-Schmidt on the covered zones; order 2 = mean,
  tilt, parabola).

---

## 0. What the planner measured and found (read before any package)

Every number here was re-run; the script is named.

1. **Finding 1 of the research holds with the SPEC23 solver, a little less tightly than it says.**
   Profile part of the transfer of a 50 mm Gaussian roll bump on the demo mill (flat rolls, kiss
   active, 149-164 kN), 5 mm slices, full stack against the half-space alone (rigid beams): no
   feedback 0.32817 / 0.33510 at 0.30 m and 0.32612 / 0.33343 at 0.55 m; kernel level 0.02356 /
   0.02439 and 0.02302 / 0.02422; pointwise 0.00257 / 0.00266 and 0.00251 / 0.00264 [computed,
   `p3a/bump.py`] (research: 0.3259 / 0.3328, 0.0234 / 0.0242, 0.0025 / 0.0026 at 0.30 m). The
   stack changes the local transfer by 2-3.5 % in the body and up to 5 % 50 mm from the edge; the
   research's "under 2 %" holds without feedback only (its own table shows 3.3 % at the kernel
   level). The stack does not settle the local transfer; the ten-fold spread stays a strip question.
2. **Where the gauge is known.** With a strong feedback the strip rows pin the thickness at the
   slice centres, where the force is collocated; between centres the kernel's surface
   displacement does not cancel the camber to the same order. Evaluating the gauge at x = 0 by
   the kernel (the first idea of this planner) gave a transfer of a 0.10 m cosine 9.4 times the
   closed form at 10 mm slices; at slice centres the stack agrees with the repository's transfer
   `T = 1/(1 + 2*C(lam)*(Q + K))` to 0.3 % at all three levels (none 0.3974, kernel 0.0300,
   pointwise 0.0033 at 5 mm against 0.3981 / 0.0301 / 0.0033) [computed, `p3a/checks.py` part 3].
   Hence the rule of R.4: gauges at slice centres, interpolation between them.
3. **Three properties of the research prototype `stack4h.py` the implementation must not copy.**
   (a) Its slices do not end on the strip edge or the backup-barrel end (75 uniform slices; the
   1.45 m backup barrel ends inside a slice): the strip width depends on the slice width (L4).
   (b) It clamps the WR-BUR load at 1 N/m inside the approach and the kiss load at 1 kN/m inside the
   Hertz width (L10). (c) Its full-step runs of `bump_transfer.py` do not meet its own convergence
   test (the "*" marks in `p3r/bump_transfer.out`): the unscaled dense solve has a round-off floor
   near 1e-6 of the largest line load, which the report mentions only in passing. The SPEC23 solver
   scales every row, puts the residual in the stop rule and converges to 1e-9 in 4 to 15 steps
   [computed, `p3a/check_demo.py`, `p3a/checks.py`].
4. **Active-set cycling is real.** On the P3-MAS83 geometry at -40 tf of bending the full-step
   iteration cycles between two contact sets; after one switch to damped steps (relaxation 0.5) it
   converges in 37 steps to 35.5 % kiss share [computed, `p3a/bench.py`]; the research prototype
   used relaxation 0.6 throughout.
5. **Research numbers re-run with the research prototypes agree with the report** (all of
   `p3r/*.out`: kiss onset table, widths, load steps, bender table, edge drop, bump transfer,
   P3-JIA11, P3-MAS83, kernel checks, small derived numbers). With the SPEC23 solver they move by
   up to 4 % because of point 3: demo mill, flat rolls, 1150.3 kN screw load, no feedback: kiss
   164.8 kN (14.33 %) and centre gauge 34.715 um against 159.1 kN (13.8 %) and 34.63 um; onset
   table 223.4 / 164.8 / 94.5 / 39.1 / 3.4 / 0 kN at 15 / 30 / 50 / 70 / 90 / 110 um against
   217 / 159 / 90 / 35 / 2 / 0 [computed, `p3a/check_demo.py`].
6. **Kiss stiffness depends on its definition and on the state.** The research's 4.1-4.3e10 N/m is
   `-dF_kiss/dh_centre` on flat rolls without thermal camber or feedback; with the mean gauge
   (the gauge of the one-dimensional gauge model, package 4) the same runs give 3.60-3.78e10 N/m
   [computed, `p3a/check_demo.py`]. On the battery-foil demo pass with the healthy thermal camber
   and the pointwise feedback: 3.437e10 N/m (mean), 72.1 % of a load step reaches the strip
   [computed, `p3a/engine_pins.py`].
7. **The lateral-flow filter barely moves a band once the feedback is in.** The research writes
   that the filter of P3-OGA91 eq. 18 "would lower a 50 mm band by roughly 0.6 on top of whichever
   feedback level holds". The filter acts on the length strain, and the exit tension follows the
   length strain, so it scales the feedback too [derived in SPEC23, package 6]. Band ratio with and
   without the filter at 50 mm on the demo pass: 0.582 without feedback, 0.944 at the kernel level,
   0.994 at the pointwise level [computed, `p3a/lateral.py`]. The research's 0.6 is the
   no-feedback value.
8. **Fall-off beyond the strip edge.** The unified closed form `l = R/beta`,
   `beta*J1(beta) = Bi*J0(beta)`, `Bi = h*R/k` [derived in SPEC23, package 8] gives 237.3 / 89.1 /
   61.2 mm at 50 / 500 / 3400 W/m2K on the demo roll; the repository's own steady solver gives
   88.8 and 60.5 mm (within 1.2 %) [computed, `p3a/ends.py`]. The research's fin length (232 mm)
   is the small-Biot limit and its 56 mm the large-Biot limit; at the demo's Biot of 11.5 the decay
   length is 61 mm.
9. **On the demo pass the stack predicts a kiss, and bending removes it.** Battery-foil case pass,
   flat ground rolls plus the healthy thermal camber, bearing and bender centres ASSUMED 2.2 and
   2.0 m, centre gauge 30 um: kiss 54.4 kN (4.51 % of 1206.5 kN, 130 mm per side) pointwise,
   61.1 kN (4.98 %) kernel; the kiss vanishes above +27.6 kN/chock of bending (pointwise; +29.5
   kernel), above 12.0 um of ground camber on radius (12.6), or above 1.439 m of strip width
   (1.442); the order-2 flatness is zero at +111.0 kN/chock (pointwise) and +114.0 (kernel)
   [computed, `p3a/engine_pins.py`, `p3a/onset_graded.py`]. All inputs but the bite are
   assumptions; none of this is a statement about the plant.
10. **Crown heredity comes out of the stack.** A parabolic entry crown on the demo pass gives an
    effective heredity coefficient of 0.998 (pointwise), 0.984 (kernel) and 0.626 without feedback
    [computed, `p3a/heredity.py`]: at foil gauge the strip keeps its relative crown, as the
    heredity law says for thin hard strip (eta -> 1).
11. **Run time.** Default slice layout of package 3 (strip body 20 mm, last 60 mm of the strip and
    the overhang 10 mm; 48 slices on the demo): one converged state 0.2-0.3 s; both levels with
    kiss stiffness, bending influence and the bending search 2.7 s; the three onset searches at
    both levels 3.2 s; within 1.7 % of a 5 mm reference for kiss force, crown and edge drop
    [computed, `p3a/numerics.py`, `p3a/engine_pins.py`, `p3a/onset_graded.py`]. Uniform 10 mm:
    0.8 s per state; 5 mm: 6 s. Full-length model, 20 mm, 76 slices: 0.6 s per state
    [computed, `p3a/check_full.py`].
12. **Per-pass mechanics for the mill limits already exist.** The bite cache's nominal state of
    every model returns force, forward slip and torque per work roll; `2*T*V_r/R` equals the
    bite's dissipation minus the net tension power to 1e-5 on all seven passes of the battery-foil
    demo [computed, `p3a/limits.py`].

---

## Package 1 — Mill limits and pass margins

Header: additive only. One demo (battery-foil) gains a non-null input (`mill_limits`, synthetic).

### Why
A recipe check asks, per pass, whether the mill can do it. The tool has no limit data (research
Part 0, row "Margins against mill limits"). The research collected the quantities a foil-mill
data sheet gives, from sales listings and vendor pages [P3-M1 to P3-M8 VP; P3-MAS83 FT; P3-IHI09
FT], and concludes: "a mill-limit record ... and a rule check per pass. No physics" (section
1.6). At foil gauge the reel's LOWER tension limit binds, not its maximum (1.6: 750 kgf on
1.3 m x 12 um would be 471 MPa [computed in the research]).

### Where the record lives (decision, with the reason)
The older model side has `physicroll/operating.EquipmentLimits` (`max_separating_force_n`,
`max_torque_per_work_roll_nm`, `max_roll_mechanical_power_w`, `max_roll_surface_speed_m_s`,
`max_entry_reel_tension_n`, `max_exit_reel_tension_n`; "absent numbers are unknown, not
unlimited"; status words `WITHIN_DECLARED_LIMIT`, `OUTSIDE_DECLARED_LIMIT`,
`NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN`) and `assess_pass_operating_plan`, which needs an
old-model `Scenario`, a `PassOperatingPlan` per pass and the old mechanics dict. The band case has
none of those (its passes are `pass` + `schedule` rows, its bites are `slab`, `foil_bite`,
`halfspace_bite`), and the old record lacks the bending range, power against speed, tension minima,
coil and spool, roll diameters and width. So: **both**. A new optional top-level v2 section
`mill_limits` in the band case, validated by a new module `physicroll/mill_limits.py`; its six
shared fields carry EXACTLY the names, units and meaning of `EquipmentLimits`, and
`mill_limits.equipment_limits(section)` returns an `operating.EquipmentLimits` built from them
(validated by its own `validate()`), so a later recipe phase that composes old-model passes can use
the same record. The band check reuses the status words above and adds its own (below).
`equipment.py`, `operating.py`, `schedule.py` and `checked_schedule.py` are not changed.

### Inputs (`mill_limits`, added to `band_diagnosis.V2_SECTIONS`; strict keys; messages "mill_limits.<key> must be ...")

| key | unit | rule | frame and note |
|---|---|---|---|
| `max_separating_force_n` | N | > 0 or null | total roll force (both sides), as `EquipmentLimits` |
| `max_torque_per_work_roll_nm` | N m | > 0 or null | at one work roll (roll shaft), as `EquipmentLimits` |
| `max_roll_mechanical_power_w` | W | > 0 or null | both rolls, at the rolls, as `EquipmentLimits` |
| `main_drive_power_curve` | - | null or 1-20 points `{"roll_surface_speed_m_s": >= 0, "max_motor_power_w": > 0}`, speeds strictly increasing | motor-shaft power of the main drive against roll surface speed, linear between points, NOT extrapolated; one point = that power from 0 up to that speed |
| `drive_efficiency` | - | (0, 1] or null | motor power = roll power / efficiency; null = 1 with flag `DRIVE_LOSSES_NOT_INCLUDED` |
| `max_roll_surface_speed_m_s` | m/s | > 0 or null | as `EquipmentLimits` |
| `max_exit_speed_m_s` | m/s | > 0 or null | strip exit speed (a data sheet's "rolling speed" may mean either; the help text of package 11 says so) |
| `entry_reel_tension_range_n` | N | null or `[min, max]`, 0 <= min < max | unwind (pay-off) reel tension FORCE; `max` is `max_entry_reel_tension_n` |
| `exit_reel_tension_range_n` | N | null or `[min, max]`, 0 <= min < max | rewind reel; `max` is `max_exit_reel_tension_n` |
| `bending_force_range_n_per_chock` | N per chock | null or `[min, max]`, min < max (min may be negative) | checked from package 3 on |
| `screw_position_difference_range_m` | m | null or `[min, max]`, min < max | tilt; checked from package 7 on |
| `work_roll_diameter_range_m`, `backup_roll_diameter_range_m` | m | null or `[min, max]`, 0 < min < max | scrap size to new size |
| `strip_width_range_m` | m | null or `[min, max]`, 0 < min < max | |
| `max_entry_thickness_m`, `min_exit_thickness_m` | m | > 0 or null | |
| `max_coil_mass_kg`, `max_coil_outer_diameter_m` | kg, m | > 0 or null | |
| `spool_diameters_m` | m | null or 1-6 values > 0 | the core / spool sizes the reels take |
| `provenance` | text | nonempty | required |

Every key except `provenance` is optional (absent = null = unknown, never unlimited). A maximum of
zero is refused ("must be positive: a limit of zero would make every pass fail; leave it empty if
it is not known"); a minimum of zero is allowed (L1: the ratio to a zero minimum is not formed,
below).

### Per-pass quantities (`physicroll/mill_limits.py`, called in `diagnose` after `width` and `foil_gauge_control`)
For the case pass and every schedule row (`band_process.pass_rows`):
- **Bite state.** The nominal state of the bite model the engine used for that pass:
  `_BiteCache.state(bite_pass, model)` with the model of that pass's `schedule_sweep` row
  (`'hitchcock'`, `'experimental_mattress'` -> `'mattress'`, `'reduced_half_space'` ->
  `'half_space'`; with `bite_model: 'auto'` the fallback that the sweep used). Force `F` [N],
  forward slip `f`, torque per work roll `T` [N m]. No bite or a supplied bite override: every
  bite-dependent check of that pass is `NOT_EVALUATED_NO_BITE` with the bite's reason (a supplied
  bite carries no torque: say so).
- **Speeds.** `u_x` = the row's exit speed; `V_r = u_x/(1 + f)` (with `f` unknown or `f >= 0.5`,
  `V_r = u_x` and the flag of L-BITE-04 is repeated in the row: the rule of the kinematics).
- **Power.** Roll mechanical power `P_roll = 2*T*V_r/R` (both rolls, at the rolls) [D];
  motor power `P_motor = P_roll/eta`. Self-check (L9): `P_roll` equals the bite's dissipation minus
  the net tension power, `(plastic + friction power per width)*B - (sigma_x*h*u_x - sigma_e*H*u_e)*B`
  of `process.heating`, to 1e-4 relative on every pass of the battery-foil demo (planner: 1e-5,
  `p3a/limits.py`). `T < 0` (regenerative): the power and torque checks are
  `NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN` (the old record's word).
- **Reel tension forces.** Entry `sigma_e*B*H`, exit `sigma_x*B*h` [N] (L7: force on the reel,
  whole width; the case's tensions are stresses).
- **Coil.** Exit coil from `width_model.coil`: mass `rho*pi*(R_o^2 - R_i^2)*B` with
  `rho = strip_buckling.ALUMINIUM_DENSITY_KG_M3` (2700 [M: textbook value, not in the reports],
  the constant already in the repository; flag `COIL_MASS_DENSITY_FROM_MEMORY`), outer diameter
  `2*R_o`, core diameter `2*R_i` against the spools (equal within 1e-6 m = fits; else
  `NO_MATCHING_SPOOL`). Entry coil: outer diameter `kinematics.entry_coil_diameter_m` only (its
  mass needs a core the case does not give: `NOT_EVALUATED_ENTRY_COIL_MASS_UNKNOWN`). Coil checks
  are case-wide (one row), not per pass.
- **Case-wide geometry.** Work roll diameter `2*pass.work_roll_radius_m`, backup roll diameter
  `kinematics.backup_roll_diameter_m`, strip width, the largest entry thickness and the smallest
  exit thickness of the pass list.

### Checks, statuses, margins
One row per check: `{'quantity', 'value', 'unit', 'limit' (or `range`), 'status', 'margin',
'margin_fraction', 'reason'}`.
- Maximum: `WITHIN_DECLARED_LIMIT` if `value <= limit` (equality is within: deterministic tie,
  L11), else `OUTSIDE_DECLARED_LIMIT`; `margin = limit - value`, `margin_fraction = margin/limit`
  (limit > 0 by validation).
- Minimum (reel tensions, roll diameters, width): `WITHIN_DECLARED_LIMIT` if `value >= min`, else
  `BELOW_DECLARED_MINIMUM`; `margin = value - min`; `margin_fraction = margin/min` only when
  `min > 0`, else null with `margin_fraction_status: 'MINIMUM_IS_ZERO'` (L1, L2).
- Power against speed: the curve's power at `V_r` (linear between points); `V_r` above the last
  point, or below the first when the first speed is above 0:
  `OUTSIDE_ENTERED_POWER_CURVE` with the speed and the curve's range in the reason (L12; never
  extrapolated, L10).
- Not entered: `NOT_EVALUATED_LIMIT_NOT_ENTERED` (one row per quantity, so the reader sees what
  was not checked). No model yet (bending before package 3, tilt before package 7):
  `NOT_EVALUATED_NO_MODEL` with the reason "needs width_model.roll_stack" (package 3 replaces it).

Result `mill_limits` (every result: `not_supplied` without the input; v1 too): `status`
(`'RULE_CHECK_AGAINST_ENTERED_MILL_LIMITS'`), `provenance`, `passes` (per pass: `label`,
`bite_model`, `force_n`, `torque_per_work_roll_nm`, `roll_surface_speed_m_s`,
`roll_mechanical_power_w`, `motor_power_w`, `entry_reel_tension_n`, `exit_reel_tension_n`,
`checks`, `pass_status`: `'SOME_OUTSIDE'` (a check outside or below), else
`'ALL_EVALUATED_WITHIN'` (every check evaluated), else `'WITHIN_WHERE_EVALUATED'` (some not
evaluated), else `'NONE_EVALUATED'`), `case_wide` (`checks`), `summary` (per quantity the tightest
margin and its pass), `equipment_limits` (the `EquipmentLimits` fields as a dict), `basis`,
`flags`, `limitations`.
Flags (top level, `band_plain.FLAGS`): `MILL_LIMITS_CHECKED` (informational: "The passes were
checked against the mill limits you entered."), `MILL_LIMIT_EXCEEDED_IN_A_PASS` ("At least one
pass needs more than a mill limit you entered allows."), `REEL_TENSION_BELOW_MINIMUM_IN_A_PASS`
("At least one pass asks a reel for less tension than it can hold steadily."),
`DRIVE_LOSSES_NOT_INCLUDED`, `COIL_MASS_DENSITY_FROM_MEMORY`, `POWER_FROM_FOIL_BITE_WITH_LARGE_SLIP`
(a pass whose bite carries `FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL`: "The power of
this foil pass comes from a roll-gap model that overstates the slip; read it as an upper
estimate."). Limitations: rule check only, no physics; one steady speed per pass (threading,
acceleration and tail-out not checked); torque and power from the selected bite (at foil gauge
the experimental model, L-BITE-02, -03); limits as entered, not verified (L-DATA-03); the power
curve is not extrapolated.

### Demo
Battery-foil scenario gains `"mill_limits"`: `max_separating_force_n` 5.97e6,
`bending_force_range_n_per_chock` [-250e3, 400e3], `max_roll_surface_speed_m_s` 25.0,
`main_drive_power_curve` [{"roll_surface_speed_m_s": 25.0, "max_motor_power_w": 650e3}],
`entry_reel_tension_range_n` [1125.0, 4355.0], `exit_reel_tension_range_n` [1875.0, 2485.0],
`work_roll_diameter_range_m` [0.23, 0.28], `strip_width_range_m` [0.7, 1.4],
`provenance`: "synthetic: values of one second-hand foil mill listing [P3-M1 VP] (force, bending
'per side', speed 1500 m/min, main drive 650 kW, unwind 1125-4355 N, rewind 1875-2485 N, width
700-1400 mm) and the work-roll range of six listings [P3 section 1.6 VP]; not this mill", and a
notes line. Everything else null.

### Worked numbers (planner, `p3a/limits.py`; battery-foil demo, `bite_model: auto`)
| pass | model | force kN | T per WR N m | f | V_r m/s | P_roll kW | entry / exit reel N |
|---|---|---|---|---|---|---|---|
| case (F1) | mattress | 1150.3 | 633.1 | 0.1896 | 10.928 | 102.50 | 2100 / 1440 |
| S1 | hitchcock | 851.1 | 1807.8 | 0.0453 | 9.089 | 243.41 | 9360 / 5670 |
| S2 | hitchcock | 734.7 | 899.8 | 0.0664 | 9.846 | 131.26 | 5184 / 3774 |
| S3 | hitchcock | 883.7 | 814.8 | 0.0934 | 10.518 | 126.96 | 3468 / 2340 |
| F2 | mattress | 1843.3 | 541.3 | 0.3079 | 7.646 | 61.32 | 1368 / 907 |
| ALT1 | mattress | 1785.2 | 940.6 | 0.3148 | 9.887 | 137.78 | 2100 / 1200 |
| ALT2 | mattress | 7425.3 | 496.6 | 0.4219 | 7.033 | 51.74 | 1140 / 605 |

Exit coil 3435 kg, 1.200 m outer, 0.300 m core. With the demo limits: ALT2 force
`OUTSIDE_DECLARED_LIMIT` (margin -1455.3 kN); exit reel tension `BELOW_DECLARED_MINIMUM` on the
case pass, F2, ALT1, ALT2 (1440, 907, 1200, 605 N against 1875 N); S1 and S2 entry 9360 and
5184 N and S1, S2 exit 5670, 3774 N `OUTSIDE_DECLARED_LIMIT` (the sheet passes of the assumed stock route against a
foil-mill listing: say so in the demo's notes, it is not a finding); everything else within.
Pin the implementation's values after checking these to 1e-4 (force, torque, slip are the bite
cache's; the table is a direct read).

### Tests (`tests/test_mill_limits.py`)
Validation messages for every key (zero maximum refused, zero minimum accepted, unordered range,
non-increasing curve, a curve point with zero power); `equipment_limits()` returns a validated
`EquipmentLimits` with the six shared values; checks on a hand table (equality within; minimum
zero gives `MINIMUM_IS_ZERO` and no division; regenerative torque; speed above the curve and
below its first point; a pass without a bite); the power-balance identity on the demo passes
(1e-4); L2: every row sentence for every status contains none of "n/a", "None", "null"; JSON-safe;
v1 result carries the not-supplied entry and its HTML is byte-identical; with the key absent every
result key except `inputs` and the new entry is equal and hypotheses are identical (one coarse
diagnose with the numerics of `tests/test_band_v2_sections.py`). Module under 50 s.

### Documentation
Guide: new section 3.13 "Mill limits and pass margins" (the record, the frames, the statuses, the
demo table from the regenerated artifact, "the reel's lowest steady tension binds at foil gauge"),
5.3 (which data sheet holds which value), 12 (report block "Mill limits" in the process section:
one table, passes as columns, statuses as words), 13, 14. Register: new area table "2.13 Mill
limits" (rule check, one speed per pass, torque at foil gauge, the not-extrapolated curve, the
density from memory) and the flags. Gap study section 11: a row `RULE_CHECK` for the research's
plan item 1 ("mill limits", P3 section 1.6). Template: `"mill_limits": null` and a notes line.

### Proof
R.3; `verify_additive.py`: additive only (`inputs.mill_limits`, `mill_limits` in six results, the
battery-foil flags); hypotheses identical.

### Do not
- Do not change `operating.py`, `equipment.py`, `schedule.py`, `checked_schedule.py`.
- No default limit of any kind; no extrapolation of the power curve; no phase other than steady.
- Do not let a limit status touch any evidence item.

### Hand back
Files and line counts; the demo table as implemented beside the planner's; statuses that occur in
the demo; commands and results; the artifact classification; deviations with reasons.

---

## Package 2 — Roll stack solver with the roll kiss (`physicroll/roll_stack.py`)

Header: new module and tests only. No engine module changes; the six artifact pairs stay
byte-identical.

### Why
Gaps G1, G2, BT-G2, G15. The research recommends the symmetric slit-beam stack with
influence functions (P3 1.1, open decision 1) and the roll kiss as one more contact set in the
same matrix (1.2, open decision 2: "without it the stack is wrong below about 100 um on a
flat-ground mill"). It names the simplest adequate model for a foil mill: both rolls as beams
with shear, a pointwise non-linear WR-BUR spring, the axial half-space kernel on the strip side,
the kiss contact, and a linearised strip with tension feedback (1.1, end). Foil work rolls are
slender (barrel-to-diameter 5.8-7.1 [P3-M2, M3, M4 VP; P3-MAS83 FT; P3-IHI09 FT]): a rigid work
roll is not adequate.

### Model (module docstring; tags as given)
Half model (R.4), upper roll pair, `x` in `[0, L_w/2]`.

1. **Slices.** Breakpoints `0`, `B/2`, `min(L_b, L_w)/2`, `L_w/2` (and, with an edge zone,
   `B/2 - edge_zone_m`). Each interval is cut into `ceil(length/width_target - 1e-9)` equal
   slices; the target is `body_slice_m` inside `[0, B/2 - edge_zone_m]`, `edge_slice_m` inside the
   edge zone and `overhang_slice_m` outside the strip. Slice `i`: centre `x_i`, width `dx_i`; it is
   a strip slice when it lies inside `[0, B/2]`; WR-BUR contact is possible when it lies inside
   `[0, min(L_b, L_w)/2]`. A physical edge never falls inside a slice (L4).
2. **Beam influence** [P3-JIA11 FT eq. 4, operators restored by derivation in the research]:
   cantilever clamped at `x = 0`, unit force at `x_j`:
   `c(x_i, x_j) = x<^2*(3*x> - x<)/(6*E*I) + kappa*x</(G*A)`, `x< = min`, `x> = max`,
   `I = pi*D^4/64`, `A = pi*D^2/4`, `G = E/(2*(1 + nu))`, `kappa = 4/3` (the research's shear
   factor: `(1 + nu)*D^2*x</(6*E*I) = (4/3)*x</(G*A)` [derived]). Work roll: `c_w`. Backup roll with
   the bearing reaction at `L_s/2`: `c_b'(x_i, x_j) = c_b(x_i, x_j) - c_b(x_i, L_s/2)`. A slice's
   load acts as a point force `q_j*dx_j` at `x_j` (its error is O(dx^2); the refinement test
   measures it). Bending: `c_w(x_i, L_J/2)` per unit `J`.
3. **Strip-side and kiss indentation** [P3-OGA91 FT eq. 6; closed form derived in the research,
   checked to 1e-6 against brute-force integration, `p3r/check_kernel.out`]: approach on the patch
   centre line, relative to the depth `d = D_w/e`, per unit LINE load spread uniformly over the
   rolling-direction length `2a` and the axial offsets `[s1, s2]`:
   `K(s1, s2) = ((1 - nu^2)/(pi*E))*(F(s2) - F(s1) - 2a*(asinh(s2/d) - asinh(s1/d)))/(2a)`,
   `F(s) = sign(s)*2*(a*asinh(|s|/a) + |s|*asinh(a/|s|))`, `F(0) = 0`. `K_ij` adds the mirror slice:
   offsets `x_i - x_j -+ dx_j/2` and `x_i + x_j -+ dx_j/2`. Patch half-length `a_j`: the bite
   half-length (`contact_length_m/2` of the case bite) on a strip slice; on a kiss slice the Hertz
   half-width of two equal cylinders `b_k = sqrt(4*k*R_w*(1 - nu^2)/(pi*E))` [derived] at
   `k_j = max(s_j, k_floor)`, `k_floor = 1e-3*p_ref` `[D, SPEC23: analyst choice, a linearisation
   floor only; the result does not depend on it: test]`. This is the research prototype's kiss law
   (the strip and kiss indentations interact through one kernel); P3-JIA11 [FT] argues the half-space
   kernel does not suit the short kiss length and uses the pointwise cylinder approach of item 4,
   P3-OGA91 [FT] a second kernel matrix (its eq. 8). The module says so; the benchmarks of package 5
   do not decide between them.
4. **WR-BUR approach** [P3-IHI09 FT eq. 14; P3-JIA11 FT eq. 16-17]:
   `delta(q) = (2*q*(1 - nu^2)/(pi*E))*(2/3 + ln(4*D_w*D_b/b^2))`,
   `b^2 = 8*(1 - nu^2)*q*R_w*R_b/(pi*E*(R_w + R_b))`, `delta(0) = 0`,
   `d delta/dq = (2*(1 - nu^2)/(pi*E))*(2/3 + ln(4*D_w*D_b/b^2) - 1)`. The sources disagree on the
   constant (P3-JIA11 as extracted is smaller by `ln 4` in the bracket; Johnson's form
   `[from memory]` has -1 for +2/3); the module uses the P3-IHI09 form and says so (open point O9).
   Newton linearisation at `q_lin = max(q_i, q_floor)`, `q_floor = 1e-6*p_ref` (floor of the
   linearisation point only; the residual uses the exact `delta`).
5. **Strip law** (linear about the case bite; the research prototype's law; open decision 5 of the
   research: kept linear): `p(h_i, H_i) = p_ref - Q*(h_i - h_ref) + Q_in*(H_i - H_bar)` with
   `p_ref = F/B`, `Q = -dF/dh/B`, `Q_in = dF/dH/B` (the bite's `dforce_dentry_thickness_n_m/B`;
   `H_i - H_bar = 0` until package 6), `h_ref` = case exit gauge. Feedback (R.4):
   `s_i = p(h_i, H_i) - K*[(h_i - h_bar) - (h_bar/H_bar)*(H_i - H_bar)]`, `h_bar` the
   width-weighted mean gauge over the strip slices (L5) [P3-IHI09 FT eq. 17 in the repository's
   form].
6. **Unknowns** (`2m + 2`): `q_i`, `s_i` (`i = 1..m`), `Y` (work-roll axis at the centre minus its
   nominal height), `D` (backup axis minus work axis minus both radii at the centre).
   Gap at slice `i`: `h_i = 2*(Y + sum_j c_w(i,j)*(s_j - q_j)*dx_j + c_w(i, L_J/2)*J - c_w,i
   + sum_j K_ij*s_j)`, `c_w,i` the work-roll radius camber (ground + thermal) at `x_i`.
   Equations:
   - (A) WR-BUR, slice in contact: `D + sum_j [c_b'(i,j) + c_w(i,j)]*q_j*dx_j
     - sum_j c_w(i,j)*s_j*dx_j - c_w(i, L_J/2)*J - c_b,i - c_w,i + delta(q_i) = 0`; not in contact
     (or not possible): `q_i = 0`.
   - (B) strip slice: the strip law with feedback (5); kiss slice in contact: `h_i = 0`; open: `s_i = 0`.
   - (C) work-roll balance: `sum_j (s_j - q_j)*dx_j + J = 0` [P3-JIA11 FT eq. 21].
   - (D) the held quantity (input):
     `('centre_gauge', h_c)`: the even-quadratic centre gauge (R.4) of the rows of `h_1`, `h_2`
     equals `h_c`;
     `('screw_load', P)`: `2*sum_j q_j*dx_j - 2*J_bur = P`, `J_bur = J` when
     `bending_reaction == 'backup_chock'`, else 0 (`'housing'`, the default; P3-JIA11 FT eq. 21 reacts
     the bender through the roll contact; "the usual design reacts it in the backup chock"
     `[from memory]` in the research: open point O2);
     `('screw_position', (S, K_h))`: backup bearing axis
     `Y + D + sum_j c_b'(L_s/2, j)*q_j*dx_j - P/K_h = S`, `P` the screw load above, `K_h` the
     housing stiffness of the half stack (`stand.housing_stiffness_n_m`: force on the upper pair
     per unit bearing displacement, L7). `screw_position_of(state, K_h)` returns the `S` of a
     state, so a state found at the centre gauge can be held at its screw position.
   Frames (L7): `P`, strip force `F_s = 2*sum_strip s_j*dx_j`, kiss force
   `F_k = 2*sum_kiss s_j*dx_j` are whole-mill forces; `J` is per chock; `q`, `s` are per unit
   length of one roll; cambers are on radius; `h` is the gauge (both rolls). Screw load
   `P = F_s + F_k + 2*J` for a housing reaction, `F_s + F_k` for a backup-chock reaction.
7. **Contact iteration and stopping rule.** Start: `q` uniform `p_ref*B/2` over the possible
   contact length, `s = p_ref` on the strip, all WR-BUR slices in contact, all kiss slices open;
   or a supplied state (`start`, warm start). Each step: patch half-widths from the current `s`;
   kernel; linearised `delta`; assemble; scale every row by its largest absolute coefficient;
   Gaussian elimination with partial pivoting (a pivot below 1e-14 after scaling: status
   `SINGULAR_SYSTEM`, no exception leaves the module). Then update the sets: release a WR-BUR slice
   with `q < 0` and a kiss slice with `s < 0`; close a possible WR-BUR slice whose geometric gap
   (row (A) without `delta`) is negative and an open kiss slice with `h < 0`. Stop with
   `CONVERGED` when the sets did not change, the largest change of `q, s` is below `1e-9` of the
   largest line load, AND the nonlinear residual (exact `delta`, exact Hertz widths from the final
   `s`; WR-BUR and kiss rows scaled by `h_ref`, strip rows by `p_ref`) is at most `1e-7` (the
   planner's prototype stops at 1e-6 and reaches 1e-9 to 1e-13 on every case of this brief; with the
   pointwise feedback the lagged kiss widths alone leave 6e-6 after the load criterion is met, which
   is why the residual is part of the stop rule). When a
   set pair repeats, switch ONCE to damped steps (`q <- (1 - r)*q_old + r*q_new`, same for `s`,
   `r = 0.5` `[D, SPEC23: analyst choice]`) and clear the memory of sets: a later convergence is
   `CONVERGED_WITH_DAMPED_STEPS`; a second repetition is `ACTIVE_SET_CYCLING`. At `max_iterations`
   (default 80): `NOT_CONVERGED_ITERATION_LIMIT`. Every non-converged status returns the last state
   with its residual; it is a result, not an exception (L3, L12).
8. **Model range.** `range_status`: `'INSIDE'`; `'OUTSIDE_LINEAR_STRIP_LAW_RANGE'` when
   `max |h_i - h_ref| > 0.10*h_ref` on the strip `[D, SPEC23: analyst choice]` (the strip law is the
   bite's tangent); `'NEGATIVE_GAUGE'` when a strip slice has `h_i <= 0` (the rolls would pass
   through the strip). With either, the derived quantities of package 3 are not formed from that
   state (status words there).
9. **Where the gauge is known** (section 0, finding 2): only at slice centres; positions between
   by interpolation (R.4). A profile feature shorter than about 10 slice widths is not resolved
   (refinement test).

### API (`physicroll/roll_stack.py`; no import of any `band_*` module)
```python
STATUS = 'UNVALIDATED_ROLL_STACK_SCREENING'
HELD = ('centre_gauge', 'screw_load', 'screw_position')
BENDING_REACTIONS = ('housing', 'backup_chock')
@dataclass(frozen=True)
class StackGeometry:      # work_roll_diameter_m, backup_roll_diameter_m, work_barrel_length_m,
                          # backup_barrel_length_m, bearing_centre_distance_m,
                          # bending_centre_distance_m, youngs_modulus_pa, poisson_ratio,
                          # bending_reaction='housing', shear_factor=4/3;  validate()
@dataclass(frozen=True)
class StripLaw:           # width_m, exit_thickness_m, entry_thickness_m, force_per_width_n_m,
                          # stiffness_per_width_pa, entry_stiffness_per_width_pa=0.0,
                          # bite_half_length_m;  validate()
@dataclass(frozen=True)
class StackNumerics:      # body_slice_m=0.02, edge_zone_m=0.06, edge_slice_m=0.01,
                          # overhang_slice_m=0.01, max_iterations=80, load_tolerance=1e-9,
                          # residual_tolerance=1e-7, damped_relaxation=0.5,
                          # kiss_floor_fraction=1e-3, approach_floor_fraction=1e-6;  validate()
def slices(geometry, strip, numerics) -> dict            # x_m, dx_m, strip, contact_possible
def solve_stack(geometry, strip, *, feedback_stiffness_per_width_pa=0.0, bending_n_per_chock=0.0,
                work_roll_camber=None, backup_roll_camber=None, held=('centre_gauge', None),
                kiss=True, entry_deviation_m=None, start=None, numerics=None,
                rigid_beams=False) -> dict
def screw_position_of(state, housing_stiffness_n_m) -> float
def gauge_at(state, x_m) -> float
def crown_m(state, edge_distance_m=0.025) -> float
def edge_drop_m(state) -> float                          # gauge(115 mm) - gauge(15 mm) from the edge
def i_units(state, xi=1.0, entry_flatness=None) -> dict  # x_m, i_units, weights
def zone_readings(state, zone_edges_m, xi=1.0) -> list   # overlap-weighted, mirrored, mean removed
```
Cambers are callables `x -> radius deviation (m)` or `{'x_m': [...], 'radius_deviation_m': [...]}`
interpolated linearly (constant beyond the ends; say so in the docstring). `rigid_beams=True`
sets every beam influence to zero (the half-space-only limit of the research; used by the
closed-form test). Validation (ValueError, messages name the key): diameters in (0, 2] m; barrels
in (0, 10] m; `B <= min(L_w, L_b)` ("the strip is wider than a roll barrel"); `L_s >= L_b` and
`L_J >= L_w` ("bearing / bending centres must lie outside the barrel"); `E` in [1e10, 1e12];
`nu` in [0, 0.5); gauges positive with `h < H`; `force_per_width > 0`; `stiffness_per_width > 0`
(L1: the strip law divides nothing by it, but a zero stiffness is not a bite); feedback in
`[0, 1e16]`; `bite_half_length` in (0, 0.05]; `housing_stiffness > 0` with screw position (L1);
slice widths in [1e-3, 0.1] m; at least 4 strip slices and 2 slices outside the strip when
`L_w > B`.
Result of `solve_stack`: `status`, `range_status`, `iterations`, `residual`, `x_m`, `dx_m`,
`exit_gauge_m`, `strip_line_load_n_m` (strip slices), `kiss_line_load_n_m` (outside),
`backup_line_load_n_m`, `contact` (`wr_bur`, `kiss` booleans per slice), `Y_m`, `D_m`,
`centre_gauge_m`, `mean_gauge_m`, `strip_force_n`, `kiss_force_n`, `kiss_length_per_side_m`
(sum of the widths of kiss slices in contact with `s > 0`), `screw_load_n`,
`bearing_axis_position_m`, `held`, `bending_n_per_chock`, `numerics`, `basis`, `flags`
(`STACK_NOT_CONVERGED`, `STACK_CONVERGED_WITH_DAMPED_STEPS`, `STACK_OUTSIDE_LINEAR_STRIP_LAW`,
`ROLL_KISS_ACTIVE`), `limitations` (symmetric mill and loads; top and bottom alike; linear strip law
about the case bite; no lateral metal flow; half-space kernel without the barrel-end correction
`2.4*(1 - r_neck/R_barrel)` of SS-S8 (not re-read: near the barrel end the half-space is too
stiff); the WR-BUR constant from P3-IHI09; bender reaction as entered; not compared with a mill).

### Tests (`tests/test_roll_stack.py`; demo mill = work roll 0.27 m, backup 0.75 m, barrels 1.5 / 1.45 m, bearing 2.2 m, bender 2.0 m ASSUMED; linear law `p_ref` 958.6e3 N/m, `Q` 7.389e10 Pa, `a` 1.19e-3 m, `h` 30 um, strip 1.2 m)
1. Kernel against brute-force integration of the half-space form at three offsets (1e-6) and its
   two-dimensional limit `(2*(1 - nu^2)/(pi*E))*(ln(d/a) + 1)` (1e-5) [`p3r/check_kernel.out`:
   1.0000009, 1.00000004, 1.000000006; 0.99999886]; demo magnitudes 14.34 um flattening, 31.5 um
   WR-BUR approach, foundation 2.703e10 Pa, beam length 0.300 m (1e-3).
2. Cantilever: the sum of influences of a uniform load equals the closed form
   `w*x^2*(6L^2 - 4Lx + x^2)/(24EI)` [from memory: textbook cantilever under a uniform load] plus the
   shear term `kappa*w*(L*x - x^2/2)/(G*A)` [derived] as slices are halved (convergence order 2).
3. Closed form (L9): rigid beams, open gap, a cosine camber of 0.10 m wavelength and 0.05 um on both
   rolls, screw load held: `T = -dh/(2*dR)` at the slice nearest 0.30 m against
   `1/(1 + 2*C(lam)*(Q + K))` of `strip_shape` within 0.6 % at 20 mm and 0.3 % at 10 and 5 mm, for
   `K` = 0, 1.5e12, 1.472e13 Pa; at the centre (even quadratic) within 0.3 % at 10 and 5 mm
   [`p3a/checks.py` part 3 and the inline run in this brief's section 0: ratios 0.9973-0.9984].
4. Demo pins (uniform 10 mm, flat rolls, screw load 1150.3 kN, no feedback): kiss 164.8 kN
   (14.33 %), 150 mm per side, centre gauge 34.715 um; kiss switched off: 34.369 um, crown
   15.111 um; onset table rows of section 0 point 5; widths 1.0 / 1.3 / 1.4 m: 24.06 / 8.74 /
   3.27 % [`p3a/check_demo.out`]. Pin after checking to 1 %.
5. Refinement (L4), same case: kiss 167.333 / 165.784 / 164.827 / 164.657 kN at 40 / 20 / 10 / 5 mm;
   edge drop 7.266 / 4.352 / 4.116 / 4.127 um [`p3a/checks.out` part 1]: assert 10 mm within 0.2 %
   and 20 mm within 1 % of 5 mm for the kiss force, 10 mm within 1 % for the edge drop; the default
   layout within 2 % of uniform 5 mm for kiss force, crown and edge drop on the demo pass of
   package 3 [`p3a/numerics.out`: +0.70 / -1.63 / +0.84 %].
6. Invariance (L4): strip 10 / overhang 10 mm, 7 / 13 mm, 12 / 5 mm give the kiss force within
   0.2 % (164.827 / 164.766 / 165.029 kN), the gauge at 0.30 and 0.55 m within 3e-4 relative and
   the crown within 1 % [`p3a/checks.out` part 2].
7. Held quantity (L9): a state found at the centre gauge (20 um parabolic camber, 20 mm) is
   reproduced to 1e-9 relative by `screw_load` with its screw load and by `screw_position` with
   `screw_position_of(state, 6e9)`; a -50 kN/chock bending step changes the crown by 0.00940 /
   0.00884 / 0.00879 um and the centre gauge by 0 / 0.3530 / 0.3892 um under the three held
   quantities [`p3a/checks.out` part 4]. `K_h -> 1e14` makes screw position equal screw load
   within 1e-6.
8. Identity (L8): the same non-uniform input twice gives exactly zero change of `h` and `s`
   [`p3a/checks.out` part 5].
9. Floors (L10): `kiss_floor_fraction` 1e-3 against 1e-4 gives the same state within 1e-9 relative;
   the residual after convergence uses `delta(0) = 0` [`p3a/checks.out` part 6].
10. Frames (L7): bending +100 kN/chock at a held screw load of 1150.3 kN: strip force 950.3 kN with
    a housing reaction, 1150.3 kN with a backup-chock reaction [`p3a/checks.out` part 7].
11. Tangent against finite difference (L9): from a converged state, one Newton step with the same
    active sets for a bending step of 1 kN/chock equals the full re-solve within 1e-4 of the change.
12. Cycling: the P3-MAS83 geometry at -40 tf (package 5) returns `CONVERGED_WITH_DAMPED_STEPS`
    (35.50 % kiss share), not an exception [`p3a/bench.out`].
13. Statuses: a case with 3 strip slices refused; `NEGATIVE_GAUGE` on a camber larger than the gauge;
    `OUTSIDE_LINEAR_STRIP_LAW_RANGE` with no feedback on the demo pass of package 3 (crown 10.3 um on
    30 um, `p3a/engine_demo.py` level 'none'); every status JSON-safe.
14. Timing: the default layout on the demo case below 1.5 s per converged state (planner 0.25 s).

### Proof
R.3 with the new module in `verify_tests.sh`'s extra modules; `verify_additive.py`: zero added,
changed or removed paths (nothing is wired); `check_installed_wheel.py` (new module).

### Documentation
Guide: new section 7.16 "Roll stack and roll kiss (`roll_stack.py`)": the model with its tags, the
slices, the contact rule and the stop rule, the three held quantities and the bender reaction, where
the gauge is known, the refinement and closed-form checks, the timing, what is left out. 13 (rows),
15 (P3-JIA11, P3-OGA91, P3-IHI09, P3-MAS83 with their read tags). Register: area "2.5 Strip shape"
gains rows for the stack's reduced model (symmetric, linear strip law, kernel without the end
correction, the WR-BUR constant, the bender reaction, the linearisation floors and the damped
restart as analyst choices). Gap study section 11: G1 `REDUCED_MODEL_OPT_IN` is written in package 3
(not here: nothing is wired yet).

### Do not
- No numpy, no sparse solver, no FEM; no six-high or cluster mill; no roll shifting, CVC or
  crossing.
- No clamp of `q` or `s` in the solution; no relaxation unless a cycle was detected.
- Do not evaluate the gauge between slice centres by the kernel.

### Hand back
Files and line counts; each test in one line with its measured value beside the brief's; timings;
deviations.

---

## Package 3 — The roll stack in the engine (`width.roll_stack`), at both feedback levels

Header: additive in the engine EXCEPT four strings (Part 4 corrections, listed under "What
changes"); the battery-foil demo gains `width_model.roll_stack` (synthetic). No score moves.

### Why
Gaps G1, G2, BT-G2, G15 and research Part 3 items 2 and 3. What the stack's outputs replace that is
an input or a gauge threshold today: the gap crown of the crown-heredity chain (`gap_crown_m`,
supplied), the closed-gap onset (a gauge range from trade sources, the `foil_regime` block below
100 um), and the bending margin (package 1 leaves it `NOT_EVALUATED_NO_MODEL`). The loop and gauge
couplings are package 4. The research's demo finding: at 30 um the work rolls touch on a
flat-ground demo mill; the onset is set by the ground camber, the bending and the strip width, not
by gauge alone (P3 1.2 [computed]; section 0 point 9).

### Inputs (`width_model.roll_stack`; `band_width.WIDTH_DEFAULTS` gains `'roll_stack': None`; strict keys; messages "width_model.roll_stack.<key> must be ...")

| key | unit | rule | default |
|---|---|---|---|
| `bearing_centre_distance_m` | m | > backup barrel, <= 10 | required |
| `bending_centre_distance_m` | m | >= work barrel, <= 10 | required |
| `work_barrel_length_m` | m | (0, 10] | null = `width_model.roll.barrel_length_m` |
| `backup_barrel_length_m` | m | (0, 10] | null = the work barrel |
| `backup_roll_diameter_m` | m | (0, 2] | null = `kinematics.backup_roll_diameter_m` |
| `bending_reaction` | - | `'housing'` or `'backup_chock'` | `'housing'` |
| `bending_n_per_chock` | N | [-5e6, 5e6] | 0.0: the bending in use on this pass |
| `work_roll_ground_camber`, `backup_roll_ground_camber` | - | null (flat); `{"form": "parabolic", "radius_amplitude_m": [-5e-4, 5e-4]}` (centre minus barrel end, on radius); `{"form": "profile", "x_m": [...], "radius_deviation_m": [...]}` (from the mill centre, 2-200 increasing points in [0, L/2]); `{"form": "roll_ground_profile"}` (work roll only: the supplied `width_model.roll_ground_profile` as measured, NOT de-trended, symmetric part about the mill centre) | null |
| `include_thermal_camber` | bool | | true: the healthy-header steady radius growth of `width.thermal_steady`, symmetric part about the strip centre |
| `held_when_actuator_moves` | - | `'screw_load'`, `'screw_position'`, `'centre_gauge'` | null = `'screw_position'` when `foil_gauge_control.gap_mode` is `'position'`, else `'screw_load'` (open point O1) |
| `numerics` | - | null or `{body_slice_m, edge_zone_m, edge_slice_m, overhang_slice_m}` in [0.002, 0.1] m | null = the defaults of `StackNumerics` |
| `provenance` | text | nonempty | required |

Taken from the case: work-roll diameter `2*pass.work_roll_radius_m`; roll `E`, `nu` from `stand`;
`K_h = stand.housing_stiffness_n_m` (screw position); strip width; the shape parameters of the case
pass (`band_width.shape_params_or_none`: `Q`, `a`, `N_x'`, `xi`; supplied `shape_inputs` take
precedence as everywhere, and then the kernel level is `NOT_DEFINED`); `p_ref = F/B` and
`Q_in = dF/dH/B` from the case bite (with supplied shape inputs and no bite: `p_ref` unknown, section
`NOT_ASSESSABLE` "needs the case-pass bite force"). A strip that is not centred: `NOT_ASSESSABLE`
"the symmetric stack needs the strip on the mill centre (package 7 lifts this)". Validation also
refuses `bearing_centre_distance_m <= backup barrel` and a strip wider than a barrel.

### What is computed (`band_width.roll_stack_section(case, w, sp, steady, wc, bite)`, called in `width_section` after the width-coupling block; L6: its own `failed` / `not_assessable`)
For each level `pointwise` and `kernel` (R.4; a level without `K` is `NOT_DEFINED` with its reason):
1. **Base state**: `solve_stack(..., held=('centre_gauge', h_ref), bending_n_per_chock=J_in)` with
   the cambers (ground + thermal when included). Summary: status, range status, screw load, strip
   force, kiss force and its share of the screw load (L1: the screw load is positive by the strip
   law; a zero screw load is impossible and asserted), kiss length per side, centre and mean gauge,
   `crown_25_mm_m`, `edge_drop_m`, the gauge, I-unit and line-load profiles (thinned to
   `band_width.HISTORY_MAX_POINTS`), the edge-slice I-units, zone readings when a shapemeter is
   given, and `low_order` (order-0..2 coefficients of the zone readings, or of the slice profile with
   width weights when there is no shapemeter).
2. **Kiss stiffness** (for package 4): one warm-started solve with the screw load raised by 1 %
   (held: screw load, bending unchanged): `K_kiss = -dF_k/dh_mean` [N/m] and
   `-dF_k/dh_centre` beside it (section 0 point 6), `load_share_to_strip = dF_s/dP`. Statuses:
   `COMPUTED`; `OPEN_GAP` (no kiss in either state: `K_kiss = 0`, a number, not null);
   `KISS_SET_CHANGED_WITHIN_STEP` (the kiss contact set differs between the two states: value
   given, flag); `NOT_DEFINED_NO_GAUGE_CHANGE` (`|dh_mean| < 1e-15 m`, L1).
3. **Bending influence**: one warm-started solve with `J_in + 10 kN` per chock
   `[D, SPEC23: analyst choice, step size]` under the held quantity; influence per kN per chock of
   the zone readings (or slices), of the crown and of the kiss force; status as in 2.
4. **Bending for a flat low-order profile**: the bending at which the order-2 coefficient of the
   zone readings is zero, held quantity as input. Search range: `mill_limits.
   bending_force_range_n_per_chock` when given (`range_source: 'mill_limits'`), else
   `BENDING_SEARCH_RANGE_N_PER_CHOCK = (-500e3, 500e3)` `[D, SPEC23: analyst choice; covers the
   listed -250 / +400 kN per side [P3-M1 VP] and the in-use +608 / -157 kN per chock of P3-IHI09 Table 2
   (garbled in the extraction, assignment to a mill uncertain), P3 1.6]`
   (`range_source: 'default_search_range'`, flag). Illinois method on full warm-started solves,
   bracket verified first (L3), stop when the bracket is below 10 N per chock or `|c2| <= 0.01`
   I-units, at most 40 evaluations; residual = `c2` from a full solve at the returned value.
   Statuses: `FOUND`; `BEYOND_MAXIMUM_BENDING` (same sign at both ends and `|c2|` smaller at the
   maximum), `BEYOND_MINIMUM_BENDING` (smaller at the minimum), `NOT_FOUND_IN_RANGE` (otherwise),
   `NOT_CONVERGED`. Reported with the kiss force at the found bending and the remaining zone
   reading at the strip edge (the part order 2 does not remove).
5. **Kiss onset** (owner: never a gauge alone), on the open-gap model (`kiss=False`), base held at
   the centre gauge: `g = min` over the slices outside the strip of the gap with the kiss switched
   off (negative: the rolls would overlap). Three searches, each Illinois on a verified bracket,
   `|g| <= 1e-10 m` or the bracket below its tolerance:
   - `added_camber`: an added parabolic work-roll radius camber `A*(1 - (x/(L_w/2))^2)` on top of the
     entered and thermal cambers, `A` in [-200e-6, 200e-6] m, tolerance 1e-9 m;
   - `bending`: `J` over the bending search range of 4, tolerance 1 N per chock;
   - `strip_width`: `B'` in [0.5*B, min(L_w, L_b) - 2*overhang_slice_m], same line load `p_ref`,
     tolerance 1e-4 m.
   Statuses: `FOUND` (with the side on which the rolls touch: below the onset camber, above the onset
   width, below the onset bending), `ROLLS_TOUCH_THROUGHOUT_RANGE`, `GAP_OPEN_THROUGHOUT_RANGE`,
   `NOT_CONVERGED`. Each with its range.
6. **Couplings (beside; nothing replaced)**:
   - `width.shape.crown.gap_crown_from_roll_stack`: per level the stack's `crown_25_mm_m` (flat entry)
     and `used: false`. When `entry_crown_m` and `heredity_coefficient` are given:
     `width.shape.crown.heredity_with_roll_stack` per level (`strip_shape.crown_heredity` and
     `classify_crown_change` with that gap crown). A supplied `gap_crown_m` keeps driving `heredity`
     and `classification` unchanged; the rows then carry `difference_to_supplied_m` = stack crown
     minus (supplied gap crown - 2 x healthy thermal crown) (the existing gap-crown rule).
   - `foil_regime.roll_kiss` (foil cases only; `not_supplied` without the stack): per level kiss
     force, share, length and the three onsets with statuses. Every foil case also gains
     `foil_regime.kiss_onset_basis` (fixed sentence): "Whether the work rolls touch outside the strip
     depends on the ground camber, the bending and the strip width, not on the gauge alone; the
     50-200 um range above is a trade-source statement (P3 1.2). width_model.roll_stack computes it
     for the entered mill."
   - `mill_limits`: the bending row becomes per level `bending_for_flat_low_order` against the
     range (`WITHIN_DECLARED_LIMIT`, `OUTSIDE_DECLARED_LIMIT`, or the search status in words); a new
     row `screw_load_from_roll_stack_n` (base state, per level) against `max_separating_force_n`
     beside the bite-force row.

### Result `width.roll_stack`
`status` (`roll_stack.STATUS`), `provenance`, `geometry_used` (each value with the key it came
from), `numerics`, `held_when_actuator_moves` (and its source: entered or the rule), `levels`
(`{'pointwise': {...}, 'kernel': {...}}`: `feedback_stiffness_per_width_pa`, `base`,
`kiss_stiffness`, `bending_influence`, `bending_for_flat_low_order`, `kiss_onset`),
`used_by_the_evidence` (fixed: "nothing: every band state, onset, screen and evidence item uses
the shape chain; the stack is reported beside it"), `transfer_note` (fixed: "the local transfer of
a narrow roll stripe is the shape chain's; the stack changes it by 2-3.5 % in the body of the strip
and up to 5 % near the edge at either level (P3 finding 1, re-checked), far less than the ten-fold
spread between the two feedback levels, which stays"), `basis`, `flags`, `limitations`.
Flags (top level; `band_plain.FLAGS`): `ROLL_STACK_COMPUTED` (informational), `ROLL_KISS_IN_STACK_MODEL`
("In the roll stack model the work rolls touch each other outside the strip on this pass."),
`BENDING_FOR_FLAT_STRIP_OUTSIDE_BENDING_RANGE` ("The bending that would take out the slow overall
shape lies outside the bending range."), `BENDING_SEARCH_RANGE_NOT_ENTERED` ("No bending range was
entered; a wide default range was searched."), `ROLL_STACK_NOT_CONVERGED`,
`ROLL_STACK_OUTSIDE_LINEAR_STRIP_LAW` ("The roll gap changes so much across the width that the
strip law used by the roll stack is outside its range."), `KISS_SET_CHANGED_WITHIN_STEP`.
Limitations: those of package 2; one pass (the case pass); the cambers as entered; the thermal
camber of a healthy header (the stripes stay with the shape chain); the held quantity is an input
and changes every sensitivity (P3 open decision 4); nothing feeds back into the bite, the thermal
model or the shape chain.

### Statements corrected in this package (Part 4 items 1, 3, 4, 7, 8), each with the source
- Guide 3.2: "In closed gap more screw-down only bends the rolls and changes flatness" -> qualified:
  in the research prototype 71 % of a load step still reaches the strip at a 14 % kiss share,
  positive bending keeps its authority and only negative bending is shunted [P3 1.2 computed];
  P3-MAS83 Fig. 18 [FT] shows the load still moving the thickness at closed gap; the trade
  statements describe the limit of a long, hard kiss. The paragraph on the onset gauge range gains:
  the onset moves from about 100 um to under 30 um with 38 um of radius camber on the same mill [P3
  1.2 computed]; the gauge range cannot stand in for it; the demo numbers of section 0 point 9 from
  the regenerated artifact.
- Guide 7.14, register L-SHAPE-02, L-SHAPE-19 and part 3 ("the literature neither supports nor
  contradicts the feedback"), `band_width.WC_LIMITATIONS[3]`,
  `band_width.FS_LIMITATIONS` (the with-feedback sentence), the `band_report` warn paragraph of the
  width-coupling table, guide 7.8 (line with "neither supports nor contradicts (X17)") and guide 14
  ("The tension feedback is not checked"): "the literature neither supports nor contradicts the
  feedback" -> "published mill models use the pointwise feedback in this form [P3-IHI09 FT eq. 17;
  P3-OGA91 FT eq. 19, on entry and exit; P3-MAS83 FT flow chart]; none of them validates its size
  for a narrow band at foil gauge, and P3-ZHA23 [EX] names the assumption that the stress at the
  bite exit equals the far-field stress, which the kernel removes". `tests/test_band_width_coupling.py`
  line 79 asserts the old words: change it to the new ones (a listed test change).
- Register L-BITE-15 and gap study G2 (section-11 row): "22 % in one computed case" -> "about 22 %
  of the whole at the largest decrease bending of the range (-40 tf); the source gives no share at
  zero bending [P3-MAS83 FT p.852]"; the "bender acts on the barrel ends and hardly on the strip"
  of G2 is qualified as in guide 3.2.
- Register L-DYN-09 and guide 9.5: "the kiss stiffness is an input, zero when not given" gains
  "zero is right only when the camber keeps the gap open; for the demo mill with flat rolls the stack
  gives about 3.4e10 N/m (section 7.16)" (number from the regenerated artifact).
- Research README: the pending bullet is split; the closed-gap part and the feedback-literature part
  move to done bullets with the guide sections that now carry them.

### Demo
Battery-foil scenario: `"roll_stack": {"bearing_centre_distance_m": 2.2, "bending_centre_distance_m":
2.0, "work_barrel_length_m": null, "backup_barrel_length_m": null, "backup_roll_diameter_m": null,
"bending_reaction": "housing", "bending_n_per_chock": 0.0, "work_roll_ground_camber": null,
"backup_roll_ground_camber": null, "include_thermal_camber": true, "held_when_actuator_moves": null,
"numerics": null, "provenance": "synthetic: bearing and bending centres 2.2 and 2.0 m assumed (the
research prototype's values), flat ground rolls assumed; roll sizes from the case"}` and a notes
line. (The backup barrel then equals the work barrel, 1.5 m; the research prototype used 1.45 m.)

### Worked numbers (planner, `p3a/engine_pins.py`, `p3a/onset_graded.py`; default numerics, 48 slices; battery-foil case pass; flat ground rolls + healthy thermal camber; housing reaction; held screw load)
| quantity | pointwise | kernel |
|---|---|---|
| feedback stiffness per width | 1.4721e13 Pa | 1.4999e12 Pa |
| screw load / strip force / kiss force | 1206.5 / 1152.1 / 54.43 kN | 1228.0 / 1166.9 / 61.13 kN |
| kiss share, length per side | 4.51 %, 130 mm | 4.98 %, 130 mm |
| crown at 25 mm, edge drop 115-15 mm | 0.0554 um, 0.0175 um | 0.5199 um, 0.1630 um |
| edge zone reading (zone 23 of 24) | 140.5 I-units | 1318.9 I-units |
| kiss stiffness (mean / centre gauge), share of a load step to the strip | 3.4370e10 / 3.4410e10 N/m, 0.7207 | 3.5027e10 / 3.5412e10 N/m, 0.7168 |
| bending influence, zone 12 / zone 23, I-units per kN per chock | +0.0350 / -0.8250 | +0.2344 / -7.2096 |
| bending for a zero order-2 coefficient (range -250 / +400) | `FOUND` +111.00 kN/chock | `FOUND` +114.04 kN/chock |
| same with a range of -50 / +50 kN/chock | `BEYOND_MAXIMUM_BENDING` | `BEYOND_MAXIMUM_BENDING` |
| onset: added camber, bending, strip width | 12.034 um, +27.59 kN/chock, 1.4389 m | 12.559 um, +29.53 kN/chock, 1.4424 m |
| time (both levels; onsets) | 2.7 s; 3.2 s | |

The quick numerics (`body 0.04, edge 0.02, overhang 0.02`; 25 slices) give 55.22 kN and +111.31
kN/chock pointwise in 0.6 s [`p3a/engine_pins_quick.out`]. The engine will differ slightly (the
artifact's own bite, its zone layout and thermal grid): assert these within 3 % (onsets within 2 %,
the bending within 3 kN per chock) and pin the implementation's values.

### Budget
`width.roll_stack` at most 10 s at the default numerics on the battery-foil demo (planner 5.9 s), at
most 2 s on the quick numerics; a `diagnose` without `roll_stack` is not slower (no work is done).

### Tests (`tests/test_band_roll_stack.py`; one coarse `diagnose` of the battery-foil scenario with the numerics of `tests/test_band_v2_sections.py` and stack numerics 0.04 / 0.02 / 0.02, plus function-level cases on a synthetic `sp`)
Section present at both levels with every key; the worked numbers within the stated tolerances on
the default numerics at function level; `NOT_DEFINED` kernel level with supplied shape inputs (the
pointwise level still runs); off-centre strip and missing bite give `NOT_ASSESSABLE` with the
reason; every status of 2, 4 and 5 reached on a hand case (L2: each with its own sentence; none of
"n/a", "None", "null" in any sentence); the bracket check of every search (L3: a range with the root
outside gives the `BEYOND_*` / `*_THROUGHOUT_RANGE` status, never a value); refinement (L4): quick
against default numerics within 3 % for the kiss force and 1 kN per chock for the bending; identity
(L8): a bending step of 0 gives exactly zero influence; held quantity from the foil gauge section
(`'position'` -> screw position); crown rows: with `gap_crown_m` the existing `heredity` unchanged
and the difference row present; `foil_regime.kiss_onset_basis` present in a foil case without the
stack and `roll_kiss` not supplied; mill-limits bending row per level; with the key absent every
result key except `inputs`, `foil_regime.kiss_onset_basis` and the not-supplied entries is equal and
hypotheses identical; report renders without `nan`. Module under 50 s.

### Documentation
Guide 7.16 (engine part, the table from the regenerated artifact, section 0 points 1, 6, 9; how to
read the two levels: "the pointwise level is the published mill models' form; the kernel level is
this tool's second estimate; the truth for low-order shape is not known"), 3.2 (as above), 3.9
(demo), 5.3 (which drawing holds which value; the sign of bending), 12 (report block "What the
rolls do" in the width section: one chart of the gauge profile at both levels, the kiss and onset
table), 13, 14. Register rows: the stack in the engine (healthy thermal camber, held quantity,
search ranges and step sizes as analyst choices), the onset definition. Gap study section 11: G1
`REDUCED_MODEL_OPT_IN` (symmetric slit-beam stack, both feedback levels, beside), G2 and BT-G2
`REDUCED_MODEL_OPT_IN` and `TEXT_CORRECTED`, G15 `COMPUTED_BESIDE` (edge drop from the stack; no
lateral flow).

### What changes, what must not
Moved paths (and only these): `width.shape.width_coupling.limitations[3]` in the battery-foil,
lengthwise and realistic-header results; `width.friction_stripes.limitations[2]` in the battery-foil
result; the corresponding sentences of those three HTML reports. Everything else additive
(`inputs.width_model.roll_stack`, `width.roll_stack`, the crown keys, `foil_regime.kiss_onset_basis`
and `roll_kiss`, the mill-limits rows, flags of the battery-foil demo). No score, standing, rank or
leader moves. Battery-foil regeneration grows by about 6 s.

### Proof
R.3; `verify_additive.py` lists exactly the moved paths above and otherwise additions; the score
check of R.3 identical in all six results; `check_installed_wheel.py`.

### Do not
- Do not feed any stack result into a band state, onset, screen, the bite, the thermal model or an
  evidence item.
- Do not pick one feedback level; never print one level without the other.
- Do not use the actual (striped) thermal camber in the base state.
- Do not change the `foil_regime` threshold, its existing keys or its flag.

### Hand back
Files and line counts; the worked table as implemented beside the planner's; timings; the moved
paths as `verify_additive.py` lists them; the corrected sentences (old and new, one line each);
deviations.

---

## Package 4 — Stack outputs into the flatness loop and the gauge section

Header: additive only.

### Why
Two inputs of Phase 2 stand in for the stack: the flatness loop's `supplied_actuators` ("the
interface for the bender and tilt of Phase 3", SPEC19 package 3) and `foil_gauge_control.
kiss_stiffness_n_m` ("zero when not given", L-DYN-09). The research computes the kiss stiffness as
about half the strip's own stiffness on the flat-rolled demo mill (P3 1.2 [computed]; section 0
point 6). Entered values keep precedence; the computed ones are used only where the user asks for
it (loop) or reported beside (gauge).

### A. Bending as a computed actuator of the spray loop
- New optional key `width_model.flatness_control.bending_from_roll_stack` (bool, default false).
  True needs `width_model.roll_stack` evaluated at the pointwise level and
  `mill_limits.bending_force_range_n_per_chock` (validation: "bending_from_roll_stack needs
  mill_limits.bending_force_range_n_per_chock: the controller must know the bending range"); a
  supplied actuator named `'bending'` at the same time is refused.
- The actuator `{'name': 'bending', 'influence_i_units_per_unit': [per shapemeter zone, I-units per
  N per chock], 'minimum', 'maximum'}` (the range minus the bending in use, so the actuator acts
  about the base state) is appended to the controller's supplied actuators; the influence is the
  POINTWISE level's bending influence of package 3 (the loop's spray readings use the pointwise
  transfer, so the two are consistent; the kernel-level vector stays in `width.roll_stack` and is
  named in the section's `basis`) [D, SPEC23: analyst choice; open point O4].
- The loop's step 2 (fit of the supplied actuators, settings clipped to their limits) is unchanged.
  The low-order removal (`low_order_removed`, default 2) still removes the parabola before the spray
  gain acts; the result says how much of the order-2 part the bending took
  (`bending_setting_n_per_chock` history thinned, `low_order_left_to_bending_after_fit`).
  Recommended in the guide: `low_order_removed: 1` with the bending on.
- The influence is the tangent at the base state: a flag `BENDING_INFLUENCE_LINEARISED_AT_BASE_STATE`
  is always set with the actuator, and `KISS_CHANGES_WITHIN_BENDING_RANGE` when package 3's onset
  bending lies inside the bending range (the influence then changes at the onset: on the demo the
  kiss vanishes at +27.6 kN/chock).
- `width.flatness_control` gains `bending` (`not_supplied` without the key) and the low-order
  sentence "This part is left to the bender and the tilt, which this tool does not model." becomes,
  ONLY when the bending actuator is on, a second key `low_order_with_bending` with "The bender takes
  this part as far as its range allows; the tilt is not modelled." (the old key keeps its value).

### B. Gauge sensitivities with the computed kiss stiffness
- With `foil_gauge_control` and `width.roll_stack` evaluated: `foil_gauge_control.with_roll_stack`
  = per level `{'kiss_stiffness_n_m', 'kiss_stiffness_basis' ('-dF_kiss/dh_mean from a +1 % screw-load
  step of the stack'), 'load_share_to_strip', 'sensitivities': gauge_sensitivities(forces, M_eff,
  K_kiss) for the selected gap mode, with the percent block, 'compared_with': 'entered' | 'zero'}`.
  The main sensitivities, the loop and the disturbance rows keep using the entered value (or zero):
  nothing changes there. With an entered `kiss_stiffness_n_m`, the block carries
  `ratio_stack_to_entered` (L1: entered zero gives `ratio_status: 'ENTERED_ZERO'`).
- Frame (L7): `gauge_sensitivities` takes `K_kiss` as the stiffness against the strip's (uniform)
  gauge in a one-dimensional model, so the stack's value is formed with the MEAN gauge; the
  centre-gauge value is printed beside it (section 0 point 6). Test the frame: a stack state with
  kiss, a screw-load step, `K_kiss*dh_mean` equals `-dF_kiss` to 1e-9.
- `K_kiss` status `OPEN_GAP` gives 0 and the sentence "the gap stays open in the stack: no kiss
  stiffness"; `KISS_SET_CHANGED_WITHIN_STEP` is repeated.
- Flags: `KISS_STIFFNESS_FROM_ROLL_STACK_REPORTED_BESIDE` (informational: "A kiss stiffness from the
  roll stack is shown beside the gauge sensitivities; they still use the value entered or zero.");
  `KISS_STIFFNESS_NOT_MODELLED_ZERO_USED` stays as it is (it describes the main sensitivities).

### Worked numbers (planner, `p3a/engine_pins.py`; battery-foil case pass; constant strip force: `M_eff = 0`)
`K_kiss` 3.437e10 (pointwise) and 3.503e10 N/m (kernel) against the strip modulus 8.8665e10 N/m:
every `g_X` falls by the factor `8.8665/(8.8665 + 3.437) = 0.7207` (pointwise) [`gauge_sensitivities`
with `den = M_eff + K_kiss - F_h`]: `dh/ds_e` -5.4948e-14 -> -3.960e-14 m/Pa. That factor equals the
stack's own load share to the strip (0.7207), a cross-check (L9): assert both within 1e-3.
Loop with the bending actuator: no planner run (the loop takes 6.5 s per run); the implementation
records its own numbers on the battery-foil demo with `bending_from_roll_stack: true` and
`low_order_removed: 1` in a test case (not in the committed scenario).

### Tests (`tests/test_band_stack_couplings.py`)
A: validation messages; the actuator's influence equals package 3's pointwise vector; a synthetic
loop with the bending actuator and a parabolic target error removes it (the existing
`supplied_actuators` test pattern); minimum and maximum relative to the bending in use; flags;
with the key false or absent the loop result is bit-identical (`json_close.first_difference` is
None). B: the frame identity above; the factor 0.7207 against the load share (1e-3); entered value
keeps the main sensitivities bit-identical; `ENTERED_ZERO`; `OPEN_GAP`. Module under 50 s (use the
short-roll loop set-up of `tests/test_band_flatness_loop.py`).

### Documentation
Guide 7.12 (the bending actuator, its tangent nature, the recommended order 1), 9.5 (the kiss
stiffness from the stack beside the entered one; section 0 point 6), 13, 14. Register: L-LOOP-02
gains "with the roll stack the bender can be a computed actuator (option); the tilt is still not
modelled"; L-DYN-09 gains the beside block. Gap study section 11: G5 row extended; C1 row extended.

### Proof
R.3; additive only (no committed scenario sets `bending_from_roll_stack`; the battery-foil demo gains
nothing here because it has no `foil_gauge_control`: the gauge block is exercised by the tests).

### Do not
- Do not let the computed kiss stiffness replace an entered one or the zero of the main
  sensitivities.
- No tilt actuator (package 7 adds the tilt influence; a tilt actuator in the loop is an open point).

### Hand back
Files and line counts; the two worked numbers; the loop numbers of the test case; deviations.

---

## Package 5 — Benchmarks of the stack (`physicroll/benchmarks.py`)

Header: additive only (benchmark module, its tests, documents). No artifact changes.

### Why
Research Part 3 item 4 and section 1.7: the two published cases with a kiss, encoded with their
missing inputs recorded, so it is visible how far the model is from them. Neither is reproduced
(P3 1.7): the verdicts say so in the harness's vocabulary.

### Design
Two new ids appended to `CASE_IDS` with the three-part record of SPEC17 package 1 (project value
computed now, `recorded_project_value` literal with date and commit, verdict against the published
value; `AGREEMENT_BAND` (0.9, 1.1)); the solver is `roll_stack.solve_stack` on the default numerics
unless stated. Every input is recorded with its read tag; every value the source does not give is
marked ASSUMED in `input_notes` with the reason.

1. **`P3-JIA11-T2-KISS`** [P3-JIA11 FT, section 3 and Table 2]: work roll 63 mm, backup 228 mm,
   both barrels 249 mm, screw and bending centres 340 mm, `E` 22000 kg/mm2 (`22000*9.80665e6` Pa),
   `nu` 0.3, strip 0.2 -> 0.12 mm x 160 mm, friction 0.1, no tension, no bending, flat rolls; the
   exit gauge 0.12 mm held at the centre (ASSUMED: "whether 0.12 mm is the centre gauge" is not
   stated). Strip law ASSUMED (the source's rolling-force formula is not printed): linear,
   `p = p_c - Q*(h - 0.12 mm)`, `Q = 1.0*p_c/(H - h)` (factors 0.5 and 2 recorded as notes),
   `p_c` calibrated so that the open-gap rolling force is 620.25 kN (secant; one calibrated number),
   bite half-length from Hitchcock at `p_c` (`a = 0.5*sqrt(R*(1 + C0*p_c/(H - h))*(H - h))`,
   `C0 = 16*(1 - nu^2)/(pi*E)`). Slices 3 mm (42), crown 10 mm from the edge as in the table.
   Quantities (project, factor 1, `p3a/bench.out`, against the published): kiss force 111.2 kN /
   65.30 kN (ratio 1.70); kiss length per side 38.6 / 36.0 mm (1.07); rolling force with kiss
   582.0 / 595.99 kN (0.977); WR-BUR force 693.2 / 661.29 kN (1.048); crown with kiss 24.65 /
   36.54 um (0.675); crown without kiss 38.96 / 45.56 um (0.855). Factors 0.5 / 2: kiss 125.9 /
   98.1 kN, crown with kiss 32.44 / 16.83 um. Verdict `RECORDED_DISCREPANCY` (the kiss force is 1.5
   to 1.9 times the published one for every assumed strip stiffness); test
   `test_p3_jia11_t2_kiss_recorded_discrepancy_kiss_force_is_1_7_of_the_published`, docstring as
   SPEC17 requires ("Passing this test does not mean the physics is right. It records that the model
   is 1.70 of the reference."). Note: "Not reproduced; the missing force formula and the different
   flattening constants are enough to explain it, which is not the same as showing it" (P3 1.7).
2. **`P3-MAS83-F17-KISS`** [P3-MAS83 FT pp. 849, 852]: work roll 270 mm, backup 635 mm, barrel
   1683 mm, screw centres 2184 mm, bending centres 2123 mm, foil 30 -> 15 um x 1100 mm, 300 tf
   (screw load held), bending -40 / -20 / 0 / +20 tf TOTAL (half per chock: ASSUMED reading).
   ASSUMED: strip stiffness `Q = p/(H - h)`, bite half-length 2 mm, no feedback, the work-roll camber
   that makes the strip flat (centre gauge = gauge 25 mm from the edge) at zero bending (found by a
   verified bisection: 154.2 um on radius), no thermal camber. Quantities (`p3a/bench.out`): kiss
   share at -40 tf 35.5 % against "about 22 %" (1.61); kiss at every bending of the range (project:
   yes; source: yes); edges thicker than the centre under decrease bending (centre minus edge
   -0.578 um at -40 tf; source: "a slight concave", yes). Shares at -20 / 0 / +20 tf: 26.5 / 17.6 /
   9.2 % (no published value: `reference_value` null with `reference_label` "not given by the
   source"). The -40 tf state needs the damped restart (status `CONVERGED_WITH_DAMPED_STEPS`; record
   it). Verdict `INDICATIVE_ASSUMED_INPUTS` with the note "not reproduced: the share is 1.6 times the
   published one at -40 tf with cambers, strip law and bite length assumed; the source gives no
   share at zero bending".
3. **`NOT_ENCODED`** gains: `P3-OGA91-INDENTATION` ("the test case of the indentation kernel is
   printed as figures; the closed form is checked against brute-force integration in
   tests/test_roll_stack.py instead"), `P3-IHI09-GAUGE` ("calculated against measured centre gauge
   from plots; the per-pass inputs of the aluminium cases are garbled in the extraction"),
   `P3-LEE14-EDGE-DROP` ("six-high copper foil, figures only").

### Report-level corrections (Part 4 items 5 and 6; the research reports are not edited)
- Gap study section 11: a row for SS-V9 `TEXT_CORRECTED`: "30 um is the entry gauge; the figure
  caption reads 15 um thickness [P3-MAS83 FT Fig. 17]"; a row for BT-V11 `TEXT_CORRECTED`: "the
  simulation conditions print work-roll and backup-roll barrels of 249 mm [P3-JIA11 FT section 3];
  254 mm was not seen in the part the Phase 3 research read".
- Research README "Statements later corrected": one bullet each.

### Tests (`tests/test_benchmarks.py`)
The two pins (1e-6 against the recorded literals); verdict literals; the recorded-discrepancy test
named as above; the three factors of P3-JIA11 recorded; the MAS83 statuses; `run_all()` JSON-safe
and its ids equal `CASE_IDS`; `table_rows()` has the rows. Module time: P3-MAS83 with 10 mm slices
takes about 40 s with its camber search in the planner's prototype: store the camber (154.2 um, with
the search in a separate slow test marked by name `test_slow_...` and skipped unless
`PHYSICROLL_SLOW_TESTS=1`) so that the module stays under 50 s.

### Proof
R.3; `verify_additive.py`: zero changed paths (the harness is not in `diagnose`); register part 5
regenerated and `tests/test_limitations_register.py` green.

### Documentation
Guide 7.16 (the two cases and the verdicts), 13 (rows), 15. Register part 5 regenerated (the
JIA11 discrepancy, the MAS83 indicative row). Gap study section 11: G16 row extended.

### Do not
- Do not tune a camber, a stiffness or a constant toward a published number.
- Do not digitise P3-MAS83 Fig. 17-18.

### Hand back
The table of quantities as implemented beside this one; module time; deviations.

---

## Package 6 — Strip coupling in full (G3 in full, as far as 3a goes)

Header: additive only. The last Part 4 correction (item 2) is made here and the pending bullet of
the research README is removed.

### Why
Research 1.3, "What G3 in full would add, in order of value": (1) the entry profile and entry
flatness of the coil as inputs, so that crown heredity comes out of the model (needed by recipes);
(2) the entry-tension term in the standard feedback, `K = (N_x' + N_e')*E*xi/h` [derived from
P3-OGA91 FT eq. 19]; (3) the lateral-flow filter as an option beside `xi` [P3-OGA91 FT eq. 18,
attributed to Matsumoto et al., not read; "ad hoc" in the source's own word; written for steel,
`E` 206 GPa there; unverified for aluminium foil]; (4) finite spans in the kernel; (5) a per-fibre
non-linear bite. "None of these settles which feedback level holds." This package builds (1)-(3),
reports (4) as a flag (open point O10) and leaves (5) to 3b.

### A. Entry profile and entry flatness in the stack
New optional keys of `width_model.roll_stack`:
- `entry_profile`: null (flat); `{"form": "parabolic", "crown_m": [-0.2*H, 0.2*H]}` (centre minus
  edge of the incoming strip); `{"form": "from_entry_crown"}` (parabolic with
  `width_model.entry_crown_m`, the existing input); `{"form": "profile", "x_m": [...],
  "thickness_deviation_m": [...]}` (from the strip centre, 2-200 increasing points in [0, B/2]).
  On the slices: `H_i` = entry gauge + deviation, the deviation taken relative to its
  width-weighted mean over the strip (L5, L8: one helper forms `H_i - H_bar`).
- `entry_flatness_i_units`: null, or `{"x_m": [...], "i_units": [...]}` (longer fibre positive;
  the incoming coil's latent flatness), mean removed by weight.
Strip rows (package 2, 5) become [derived in SPEC23]:
`s_i = p_ref - Q*(h_i - h_ref) + Q_in*(H_i - H_bar)
       - K*[(h_i - h_bar) - (h_bar/H_bar)*(H_i - H_bar)] + N_x'*E*e_in,i (+ N_e'*E*e_in,i with B)`,
`e_in,i = 1e-5*(I_in,i - mean)`. Derivation: lengths multiply, small strains add, so the exit
elongation is `eps_i = e_in,i + xi*((H_i - H_bar)/H_bar - (h_i - h_bar)/h_bar)`; the pointwise exit
tension is `-E*eps_i`; the force change `-N_x'*dsigma_x` gives the `K` terms and `+N_x'*E*e_in`
(`K = N_x'*E*xi/h`); with option B the entry tension of the same fibre falls by `E*e_in` too
(P3-OGA91 eq. 19 takes the same strain on both sides). At the kernel level the entry-flatness term
is not derived (the kernel's entry span assumes a flat incoming strip, K5): it is applied in its
pointwise form there and flagged `ENTRY_FLATNESS_POINTWISE_AT_KERNEL_LEVEL`.
Outputs added to `width.roll_stack.levels.<level>`: `with_entry_profile` (the base state with the
entry profile and flatness), `exit_crown_change_m` (against the flat-entry base, the same helper),
`proportional_crown_m` (`(h/H)*C_H` at the same edge distance), `effective_heredity_coefficient`
`= exit_crown_change/proportional_crown` (L1: with `C_H = 0` it is not formed: status
`NO_ENTRY_CROWN`), and beside it the entered `heredity_coefficient` when given.
Worked numbers (planner, `p3a/heredity.py`, uniform 20 mm slices, parabolic entry crown of 1 um
on the 50 um entry, demo pass, `Q_in` 3.249e10 Pa from the bite): effective heredity coefficient
0.9983 (pointwise), 0.9837 (kernel), 0.6258 without feedback (crown measured centre minus the last
strip slice; the implementation uses the 25 mm edge distance: pin its own, check within 2 %).

### B. Entry-tension term (option)
`width_model.roll_stack.include_entry_tension_feedback` (bool, default false). True: the pointwise
level uses `K = (N_x' + N_e')*E*xi/h` with `N_e' = -dF/dsigma_e/B` of the case bite [derived from
P3-OGA91 FT eq. 19]; the result is reported as a third level `pointwise_with_entry_tension` BESIDE
the two of package 3 (the owner's two levels are not replaced). Demo: `N_x'` 6.3088e-3 m, `N_e'`
4.0600e-3 m, `K` 2.4194e13 Pa = 1.644 times the pointwise value [computed from the committed bite,
this brief]. `width.shape.width_coupling` gains the row `pointwise_with_entry_tension`
(`feedback_stiffness_per_width_pa`, `ratio_to_pointwise`) beside its closures, always computed
(additive in every v2 demo with a derived bite). The kernel already contains the entry side (K5).

### C. Lateral-flow filter (option, shape chain and kernel row)
`width_model.lateral_flow`: null, or `{"beta": (0, 1], "provenance"}`; `beta` has no default in the
case (the published 0.05 is for steel [P3-OGA91 FT eq. 18]; the help text of package 11 offers it as
"the one published value, for steel"). Per Fourier component `cos(kappa*z)`:
`F(kappa) = 1/(1 + beta*E_strip*r*(l_d*kappa)^2/k_f)`, `r` the pass reduction, `l_d` the arc of
contact (`contact_length_m` of the bite), `k_f` the pass mean flow stress (the research's demo
values: 0.98 / 0.85 / 0.58 / 0.18 at 0.3 / 0.1 / 0.05 / 0.02 m, `p3r/kiss_onset.out`).
[derived in SPEC23] The filter acts on the LENGTH strain (`eps + w = eps_h`), and the exit tension
follows the length strain, so per component both the elongation and the feedback scale:
`eps_k = xi*F*eps_h,k` and `Q_eff,k = Q + N_x'*E*xi*F/h`. Implementation:
`strip_shape.transfer_radius_profile` and `thermal_stripe_flatness` gain ONE optional argument
`lateral_flow=None` (a dict `{beta, reduction, arc_m, flow_stress_pa, strip_modulus_pa}`); default:
bit-identical (the existing tests decide). The engine reports `width.shape.lateral_flow`
(`not_supplied` without the key): the linear-feedback level with the filter (`i_units`, peak,
bands, states via `flatness_from_elongation`), the ratio of its peak to the unfiltered linear peak,
and the kernel level with the filter (`width_coupling_kernel` called with `xi*F` per component:
the kernel takes `xi` in K3 and K4, which are the length-strain relations). Nothing else reads it.
Worked numbers (planner, `p3a/lateral.py`; a single cosine, the demo pass): band ratio with / without
the filter at 0.02 / 0.05 / 0.10 / 0.30 m: no feedback 0.182 / 0.582 / 0.848 / 0.980; kernel
0.698 / 0.944 / 0.987 / 0.999 (planner's estimate scales the kernel stiffness with `F`; the
implementation calls the kernel with `xi*F`: pin its own, check within 5 %); pointwise 0.954 / 0.994
/ 0.999 / 1.000. The research's "roughly 0.6 on top of whichever feedback level holds" is the
no-feedback value (section 0 point 7): correct guide 7.14 accordingly.

### D. Finite spans (not built)
`width.shape.width_coupling.development` already gives the share of the far-field stress reached at
a distance. This package adds `span_check`: for each span length of the case (`spans.entry_span_length_m`,
`exit_span_length_m`) and the wavelength of the largest band and of the low-order shape (`2*B`),
`kappa*L` and the flag `SPAN_SHORTER_THAN_DEVELOPMENT_LENGTH` when `kappa*L < 3` (the kernel's own
criterion, SPEC19 package 8). On the demos `kappa*L` is above 3 for every band and for the
low-order shape (planner: `2*pi/(2*1.2)*3 = 7.9` for the battery-foil exit span), so the
half-infinite span stands; the boundary condition at a roller was not derived (open point O10).

### Statements corrected
Guide 7.14 "No wavenumber remains ... for bands the kernel is a factor on the feedback" -> "true for
the elastic spans; the published lateral-flow relation is a wavelength filter in the bite (0.58 at
50 mm for the demo pass) [P3-OGA91 FT eq. 18; derived]; with the tension feedback included its
effect on a band is small (about 0.99 pointwise, 0.94 kernel level at 50 mm) [derived in SPEC23]".
Register L-SHAPE-15 ("lateral flow uses one constant") gains the option; L-SHAPE-19 gains the
entry-tension row. The research README's pending bullet is removed (its last part moves to a done
bullet).

### Tests (`tests/test_band_strip_coupling.py`; `tests/test_strip_shape.py` new class)
Entry profile: a uniform entry deviation changes nothing (identity, L8); `C_H = 0` gives
`NO_ENTRY_CROWN`; the effective heredity coefficient rises toward 1 as `K` grows (0, kernel,
pointwise) and the three planner values within 2 %; entry flatness alone with `K = 0` and the bite's
`N_x'` gives the analytic force change `N_x'*E*e_in` on a rigid-beam stack; the entry-tension `K` of
the demo (2.4194e13, 1e-4). Filter: `F` against the four values (1e-3); `transfer_radius_profile`
with `lateral_flow=None` bit-identical; a single cosine through the filtered chain equals
`xi*F*2*T_F/h` with `T_F = 1/(1 + 2*C*(Q + K*F))` (1e-9); the no-feedback limit equals `F` exactly;
the pointwise ratio at 50 mm within 0.005 of 0.994; refusals (`beta` 0 or above 1, missing
provenance). Span check flags on a short span. Module under 50 s.

### Documentation
Guide 7.14 (as above; the entry-tension row), 7.16 (entry profile, heredity out of the model, the
table from the regenerated artifact), 7.2 (the filter option, one paragraph), 5.3 (entry profile
from a thickness scan of the incoming coil; entry flatness from the previous pass's shapemeter), 13,
14. Gap study section 11: G3 row extended (entry profile, entry tension, lateral-flow filter;
finite spans checked, not built; per-fibre bite open).

### Proof
R.3; additive only: `inputs.width_model.lateral_flow`, the new keys of `roll_stack`, the stack's
entry-profile keys, `width.shape.lateral_flow` (not supplied), `width.shape.width_coupling.
pointwise_with_entry_tension` and `span_check` in every v2 result with a derived bite; hypotheses
identical; `transfer_radius_profile` bit-identical without the new argument.

### Do not
- Do not make the filter, the entry-tension term or the entry profile the default anywhere.
- Do not change the three standard levels or the kernel level of `width_coupling`.
- No finite-span solution; no per-fibre bite.

### Hand back
Files and line counts; the planner's numbers beside the implementation's; deviations.

---

## Package 7 — Full-length stack: tilt, wedge, off-centre strip (`roll_stack.solve_full_stack`)

Header: additive only.

### Why
Research Part 3 item 5 and 1.1 "Bending and tilt": "Tilt and any wedge need the full-length model:
two rigid-body unknowns per roll (translation and rotation), force and moment balance per roll, the
same influence coefficients taken from one end [derived]". L-LOOP-02's tilt; the off-centre strip
(the half model refuses it since package 3). Top and bottom stay alike (pass-line symmetry; a roll
pair that differs top to bottom is open point O11).

### Model [derived in SPEC23; the research's sentence made precise]
`x` over the whole work barrel, `[-L_w/2, L_w/2]`; slice breakpoints at both barrel ends, both
backup-barrel ends, both strip edges, the strip centre and the mill centre. Each roll axis (upper pair, away from the
pass line positive):
`y(x) = a + theta*x + sum_j c(|x|, |x_j|)*F_j` over the loads `F_j` acting on the SAME side of the
mill centre as `x` (0 for loads on the other side), `c` the cantilever influence of package 2. This is
exact for a free beam whose loads balance: the bending moment at `x > 0` is the moment of the loads
outboard of `x`, and the deflection relative to the tangent at the centre follows. The balance is
imposed by two equations per roll.
- Work roll loads: `+s_j*dx_j` (gap side), `-q_j*dx_j` (backup), `+J_L` at `-L_J/2`, `+J_R` at `+L_J/2`.
- Backup roll loads: `+q_j*dx_j`, `-R_L` at `-L_s/2`, `-R_R` at `+L_s/2`.
- Unknowns (`2n + 6`): `q_j`, `s_j` (`n` slices), `a_w`, `theta_w`, `a_b`, `theta_b`, `R_L`, `R_R`.
- Equations: WR-BUR contact and gap side per slice as package 2 with `y_b - y_w` in place of `D` and
  the cantilever sums; work-roll force `sum(s - q)*dx + J_L + J_R = 0` and moment
  `sum(s - q)*x*dx + J_R*L_J/2 - J_L*L_J/2 = 0`; backup force `sum q*dx - R_L - R_R = 0` and moment
  `sum q*x*dx - R_R*L_s/2 + R_L*L_s/2 = 0`; one bearing condition per side: `('screw_load', R)` or
  `('screw_position', S)` with `y_b(+-L_s/2) = S_side + R_side/k_side`, `k_side = K_h/2`
  `[D, SPEC23: analyst choice; the half stack's housing stiffness split equally]`; or, for the base
  state, the gauge at the strip centre (a breakpoint: linear interpolation between the two slice
  centres beside it;
  the even quadratic of R.4 needs the symmetry plane and is not used here) together with
  `R_R - R_L = 0`.
- The kernel `K_ij` has no mirror term. Everything else as package 2 (stop rule, damping, floors,
  statuses, model range).
- Strip centre from `width_model.strip_centre_m` (barrel coordinate `z`, R.4). Tilt input
  `width_model.roll_stack.screw_position_difference_m` (`S` at the far barrel end, `z = L_w`, minus
  `S` at `z = 0`; positive opens the gap at the far end), in [-5e-4, 5e-4] m, default 0. Entry wedge
  `width_model.roll_stack.entry_wedge_m` (entry thickness at the far strip edge minus the near edge,
  linear across the strip), in `[-0.2*H, 0.2*H]`, default 0 (entered through the `entry_deviation` path
  of package 6 with the entry-tension term as there).
- The engine uses the full-length model only when the strip is off centre, or the tilt or the
  wedge is not zero; otherwise the half model (package 3). Base state: centre gauge with equal
  reactions; then the tilt and the wedge are applied with the screw positions held at the base
  state's (`S_side` from the base state), so a tilt is a change of the screw positions.

### Outputs (`width.roll_stack.levels.<level>.full_length`, `not_supplied` when the half model applies)
Per level: the state with the case's tilt and wedge (gauge, line loads, kiss force per side, `R_L`,
`R_R`, `theta_w`), the exit wedge (gauge at the far edge minus the near edge, interpolated at the
edge slice centres), `tilt_influence` (per shapemeter zone, I-units per um of screw-position
difference, from a +10 um step `[D, SPEC23: analyst choice]`), `tilt_for_level_strip` (the screw
difference at which the order-1 coefficient of the zone readings is zero: Illinois on the entered
`mill_limits.screw_position_difference_range_m`, else `TILT_SEARCH_RANGE_M = (-200e-6, 200e-6)`
`[D, SPEC23: analyst choice]`; statuses as package 3 item 4 with `BEYOND_MAXIMUM_TILT`,
`BEYOND_MINIMUM_TILT`); the mill-limits tilt row (package 1's `NOT_EVALUATED_NO_MODEL` replaced).
Flags: `ROLL_STACK_FULL_LENGTH`, `TILT_FOR_LEVEL_STRIP_OUTSIDE_TILT_RANGE`,
`KISS_ON_ONE_SIDE_ONLY` ("In the roll stack model the work rolls touch on one side of the strip
only."). The flatness loop gets no tilt actuator here (open point O4).

### Worked numbers (planner, `p3a/check_full.py`; demo pass, pointwise level, healthy thermal camber taken symmetric about the mill centre, uniform 20 mm slices, 76 slices)
- Symmetric case against the half model (L9): largest gauge difference 9.7e-16 m, kiss force
  54.8329 kN both, `theta_w` 6e-20.
- Tilt +10 um (far end raised by 5 um, near end lowered by 5 um, from the symmetric base held at its
  screw positions, `k_side` 3e9 N/m): `R_L` 609.2 kN, `R_R` 597.4 kN; kiss 31.70 kN near side, 23.31 kN
  far side; order-1 slope of the slice I-units -11.09 I-units/m; edge slices 151.4 and 135.9 I-units.
- Strip 20 mm and 50 mm off centre (equal bearing loads 603.3 kN each): kiss 42.95 / 17.64 kN and
  72.10 / 6.71 kN (near / far).
- 0.6 s per state (full length, 20 mm). Default numerics as package 3 on both halves.
The engine uses its own thermal camber (which moves with the strip): pin the implementation's values
after checking the symmetric agreement (1e-12 m) and the tilt numbers on the planner's set-up
(function level) within 2 %.

### Tests (`tests/test_roll_stack_full.py`)
Symmetric agreement with the half model at both levels (1e-12 m of gauge, 1e-9 of kiss force); a
mirrored tilt gives the mirrored state (L4 invariance by reflection); force and moment balance of
every roll to 1e-9 of the screw load; a free work roll with zero bending and a uniform camber
has `theta_w = 0`; the planner's numbers (2 %); the tilt search statuses; refinement (20 mm against
10 mm within 2 % for the kiss per side); off-centre beyond the barrel refused; budget: one state
below 3 s at the default numerics on the demo. Module under 50 s.

### Documentation
Guide 7.16 (full-length model, tilt, wedge, off-centre strip; the half model whenever it applies),
5.3 (tilt as the screw-position difference; which end is `z = 0`), 13, 14. Register: L-LOOP-02 (tilt
now computed, not in the loop), the `k_side` split and the search range as analyst choices. Gap
study section 11: G1 row extended (tilt, wedge, off-centre).

### Proof
R.3; additive only (no committed scenario is off centre or tilted: `full_length` is not supplied in
every artifact; the mill-limits tilt row changes its status word from `NOT_EVALUATED_NO_MODEL` only
where a tilt range is entered, which no demo does).

### Do not
- Do not use the full-length model where the half model applies (cost; the identity test covers it).
- No top-bottom asymmetry; no roll shifting or crossing.

### Hand back
Files and line counts; the planner's numbers beside the implementation's; timings; deviations.

---

## Package 8 — Roll ends and strip edges

Header: additive only; `roll_thermal` changes are opt-in and bit-identical by default.

### Why
Gap G7 / A7 in a simple form and L-HEAT-01 ("insulated barrel ends"); research 1.4: the roll growth
falls off beyond the strip edge by conduction along the barrel, so "whether the roll outside the
strip is sprayed decides whether the camber falls off over 50 mm or over 200 mm"; `roll_thermal`
"already solves this field with adiabatic barrel ends; what is missing is the end loss and the edge
rows"; and an edge tension from the stack, "to compare with a limit the plant has to supply".
Edge actuators published: hot-edge sprays (oil up to 120 C on both header ends in 26 mm zones
[P3-LEC VP]) and hot-edge inductors ("90 % efficiency", "uses <10 % of the energy used by hot edge
sprays" [P3-PRI VP]); "Power, temperature rise and distance from the edge for any of them: not
found" (1.4). Hot-edge spray rows are package 9 (a row with its own coolant temperature); this
package adds the end loss and heat inputs at the surface (inductors).

### A. `roll_thermal`: end loss and surface heat inputs (opt-in)
- `RollThermalProperties` is NOT changed (its keys have forced questions). New optional argument
  `ends=None` of `steady_state`, `simulate` and `ControlledRun`: `RollEnds(end_htc_w_m2k=(h0, h1),
  end_temperature_k=None, heaters=())`, frozen dataclass, `validate()`. `h0`, `h1` >= 0 at `z = 0`
  and `z = L` (0 = adiabatic, today's condition); `end_temperature_k` null = the coolant
  temperature. Each heater `{'start_m', 'end_m', 'power_w'}` (barrel coordinate; total power into
  the roll surface over the zone, circumferential mean, >= 0, at most 4 heaters, zones inside the
  barrel and not overlapping).
- Finite-volume form [D]: the end face of the first and last axial cell column exchanges
  `h_end*(T_s - T_end)` per unit area with the series conductance of the half cell,
  `1/(1/h_end + dz/(2*k_z))` (the surface-node rule the module already uses on the mantle);
  a heater adds `power_w/(2*pi*R*(end_m - start_m))` to the surface flux `q(z)`, cell-averaged at
  the zone ends (the bite-heat rule). The energy ledger includes both.
- With `ends=None` or `h0 = h1 = 0` and no heater the code path is skipped entirely (bit-identical:
  the existing tests decide, and a new test compares floats for equality on both demo headers).
- Fall-off beyond the strip edge [derived in SPEC23; `p3a/ends.py`]: in a steady field away from
  heat input the separable mode `T ~ J0(beta*r/R)*exp(-x/l)` satisfies conduction with the mantle
  condition `-k_r*dT/dr = h*T` when `beta*J1(beta) = Bi*J0(beta)`, `Bi = h*R/k_r`, and
  `l = (R/beta)*sqrt(k_z/k_r)`. Limits: `Bi -> 0`: `beta^2 -> 2*Bi`, `l -> sqrt(k*R/(2*h))` (the
  research's fin length and the module's lumped limit); `Bi -> inf`: `beta -> 2.404826`. Root: the
  smallest positive root in `(0, 2.404826)`, bracket verified, bisection to 1e-12, residual checked
  (L3); `J0`, `J1` by their power series (to 1e-15 for arguments below 3; the module already has the
  Bessel root of the radial transient: reuse it if it fits, and test it on this range).
- `width.thermal_steady.edge_falloff` (always, additive in every v2 result with a steady solution):
  per strip edge `{'mantle_htc_w_m2k'` (width-weighted mean of `h(z)` over the overhang),
  `'biot', 'beta', 'decay_length_m', 'fitted_decay_length_m'` (log-linear least squares of the
  radius growth between `0.5*l` and `2.5*l` beyond the edge, weighted by cell width; status
  `'OVERHANG_SHORTER_THAN_FIT_WINDOW'` when the barrel ends first), `'basis'}`. Worked numbers
  (planner, `p3a/ends.out`; `R` 0.135 m, `k` 40 W/mK): `beta` 0.56891 / 1.51569 / 2.20655 and
  `l` 237.3 / 89.1 / 61.2 mm at 50 / 500 / 3400 W/m2K; the repository's steady solver (2 m barrel,
  0.6 m strip, uniform `h`, 5 mm cells) fits 88.8 and 60.5 mm (within 1.2 %).

### B. Case input and engine
`width_model.roll_ends` (new nullable sub-section; `WIDTH_DEFAULTS` gains `'roll_ends': None`;
outside the question-forcing lists; its questions come in package 11): `{"end_htc_w_m2k": number
or [z0, zL], "end_temperature_k": null, "heaters": [...], "edge_tension_limit_pa": null or > 0,
"provenance"}`. The width section passes `RollEnds` to every thermal call (steady, healthy, events,
loop, step test) when given.

### C. Edge tension indicator (from the stack of package 3; also off centre with package 7)
Per level and per strip edge: the width-weighted MEAN over the last 25 mm of the strip
`[D, SPEC23: analyst choice; a point value at the edge does not converge with the slice width,
the 25 mm mean does]` of the stack's I-units, of the pointwise exit tension deviation
`dsigma = -E_strip*1e-5*I` (MPa), and of the line load over the centre line load.
Statuses: `TIGHT_EDGE` (`dsigma > 0`), `LOOSE_EDGE` (`-sigma_x < dsigma < 0`),
`EDGE_SLACK_OUTSIDE_LINEAR_MODEL` (`dsigma <= -sigma_x`, the mean exit tension: the edge would carry
no tension, which the linear feedback cannot describe, L12). With `edge_tension_limit_pa`: a tight
edge above it is `TIGHT_EDGE_ABOVE_ENTERED_LIMIT`. Context printed beside (never a default): tight
edges "in excess of 1000 psi" (6.9 MPa) above the body, "approximately 500 psi or less" with edge
induction heating [P3-EP199 EX]. Flags: `STRIP_EDGE_TIGHT_ABOVE_LIMIT`,
`STRIP_EDGE_SLACK_OUTSIDE_LINEAR_MODEL` ("At the strip edge the model's tension falls below zero; the
edge would be slack, which this model cannot describe."). Limitations: no lateral metal flow, which
is where the edge flows [SS-S21] (upper values); the edge singularity of the uniform-patch
half-space; pointwise tension form at the kernel level too.
Worked numbers (planner, `p3a/edge2.py`; battery-foil case pass as package 3; edge slices 10 / 5 /
2.5 mm): mean I-units over the last 25 mm 143.1 / 147.1 / 149.1 (pointwise), 1343.1 / 1379.9 /
1398.0 (kernel); `dsigma` -100.2 MPa (pointwise, 10 mm) against a mean exit tension of 40 MPa:
`EDGE_SLACK_OUTSIDE_LINEAR_MODEL` at both levels; line load 2.39 / 2.42 / 2.43 times the centre value.
A point value 5 mm from the edge does not converge (169.7 / 178.8 / 157.1, `p3a/edge.out`): that is
why the mean is used. Refinement test: 10 mm against 2.5 mm edge slices within 5 %.

### Tests (`tests/test_roll_ends.py`, `tests/test_roll_thermal.py` new class)
Bit-identity without ends (both demo headers, equality of floats); energy ledger with end loss and a
heater to 1e-9 relative; `h_end -> large` drives the end-face temperature toward `end_temperature_k`;
the heater raises the surface temperature over its zone only (decay outside within the fall-off
formula); `beta` against the three values (1e-5) and both limits; the solver's fitted decay against
`R/beta` within 2 % for 500 and 3400 W/m2K (the planner's set-up); edge indicator statuses on hand
profiles; the demo numbers (5 %); refusals (overlapping heaters, a heater outside the barrel, negative
power). Module under 50 s (use a 1 m barrel and 10 mm cells for the thermal tests).

### Documentation
Guide 7.1 (end loss, heaters, the fall-off formula and its table), 7.16 (edge indicator), 5.3
(roll temperature scan past the strip edge; hot-edge system data), 13, 14. Register: L-HEAT-01
("insulated barrel ends") gains "unless end loss is entered"; new rows for the heater model (power
as entered, circumferential mean), the 25 mm edge mean and the slack status. Gap study section 11:
A7 `REDUCED_MODEL_OPT_IN` (end loss and surface heat inputs; neck and chock paths not modelled),
G7 `COMPUTED_BESIDE` (edge indicator).

### Proof
R.3; additive only (`width.thermal_steady.edge_falloff` in every v2 result with a steady solution; the
edge indicator inside `width.roll_stack` of the battery-foil demo; flags); bit-identity of every
thermal number shown by the artifacts.

### Do not
- Do not change the default boundary condition or any existing thermal number.
- No neck or chock conduction model; no inductor efficiency model (power is entered at the roll).

### Hand back
Files and line counts; the numbers beside the planner's; bit-identity evidence; deviations.

---

## Package 9 — Multi-row spray header

Header: additive only; single-row behaviour bit-identical.

### Why
L-HEAT-16 (one header of identical nozzles on one row per work roll) and L-FRIC-10 (after a valve
change the oil supply on the switched lane is not known; both bounds reported). Research 1.5: every
published description that separates the functions keeps a basic or lubrication flow on over the
strip width and switches only the selective rows [P3-LEC VP; P3-WEN EX; P3-EP237 EX; P3-TUC EX];
none is specific to a named foil mill; none gives a minimum flow per zone for a single-row pulsed
header. "This supports 'supply held' as the default bound for a header with a basic row, and leaves
both bounds for a single-row header until the plant says which it has."

### Inputs (`width_model.spray_rows`, new nullable sub-section outside the question-forcing lists)
`null` = the single row of `width_model.spray_header` (today). Otherwise `{"rows": [...], "provenance"}`,
1 to 4 rows per work roll, each:

| key | rule | note |
|---|---|---|
| `role` | `'basic'`, `'selective'`, `'edge'`, `'hot_edge'` | research 1.5 table |
| `flow_share` | (0, 1]; the shares of the rows sum to 1 within 1e-9 | share of the header's cooling (the spray coefficient of `spray_header` is the header total) |
| `nozzle_pitch_m`, `standoff_m`, `spray_angle_rad`, `offset_angle_rad`, `first_nozzle_position_m`, `footprint_profile`, `footprint_width_m`, `htc_flow_exponent` | as `spray_header`; null = the header's value | |
| `zone_controlled` | bool | default by role: basic false, selective true, edge true, hot_edge true |
| `stays_on_when_zone_closes` | bool | default by role: basic true, others false |
| `coolant_temperature_k` | [200, 600] or null | null = the case coolant; a hot-edge row carries its own (oil up to 120 C [P3-LEC VP]) |
| `nozzle_levels`, `blocked_nozzle_indices` | as the header, per row | |

### Model [derived in SPEC23]
The mantle coefficient is the sum over rows, `h(z) = h_bg + h_spray*sum_r share_r*weight_r(z)`,
each row's weight from its own `SprayHeader.weight_profile` (so a healthy row averages to 1 and a
healthy header to 1); with several coolant temperatures the coolant term is
`sum_r share_r*h_spray*weight_r(z)*(T - T_r)` (heat flux, not a single temperature). `roll_thermal`
gains a `rows=None` argument at the same places as `ends` (package 8) that takes a list of
`(SprayHeader, share, coolant_temperature_k)`; `rows=None` is the present code path (bit-identical).
Under a closed selective zone the weight is `b` instead of 0 when a basic row of share `b` stays on:
the cooling deficit is `1 - b` of the single-row deficit (0.80 / 0.75 / 0.70 for `b` 0.2 / 0.25 /
0.3, the published 20-30 % basic share [P3-WEN EX]) [computed, `p3a/rows.py`].

### Engine
- Nozzle references (events, flatness-control groups, step test, blocked and weak nozzles) become
  `(row, index)`; with one row the plain index keeps working (the existing schema is not changed;
  `spray_rows` adds `row` keys where needed: `events[].row`, `flatness_control.control_zone_nozzles`
  as `[[row, index], ...]` lists, `zone_step_test.row`). Without `spray_rows` every key keeps its
  meaning.
- The flatness loop and the step test act only on zone-controlled rows.
- **Oil-supply bound by header type (L-FRIC-10).** With a row whose `stays_on_when_zone_closes` is
  true over the strip width, the default of `local_coupling.event_oil_supply` becomes `'held'` with
  the basis "a lubrication or basic row stays on [P3-LEC VP; P3-WEN EX; P3-EP237 EX]"; the other bound
  is still reported. Single-row header: both bounds as today (no default change). An entered
  `event_oil_supply` keeps precedence.
- `width.thermal_steady.rows` (`not_supplied` without the key): per row the weight profile summary,
  the share and the role; `width.spray_layout` gains the rows for the drawing.
- Valve types are not modelled here: the flatness loop's `valve_levels` already holds what a valve
  can do (on/off, steps; pulse-width valves as levels of the duty ratio, 10-90 % drawn [P3-LEC VP]).
  The guide says so.
Flags: `SPRAY_ROWS_MODELLED` (informational), `OIL_SUPPLY_HELD_BY_A_ROW_THAT_STAYS_ON` ("A spray row
that stays on keeps the roll lubricated when a zone closes, so the oil supply is taken as held.").

### Tests (`tests/test_spray_rows.py`)
One row with share 1 equals the present header bit for bit (steady and transient); two identical
rows of share 0.5 at the same positions equal one row (1e-12); a closed selective zone with a
basic row of share 0.25 leaves 0.25 of the weight (exact); energy ledger with two coolant
temperatures; the oil-supply default by header type and its precedence rule; `(row, index)`
references validated (a nozzle index beyond a row refused with the row named); the loop acts only on
zone-controlled rows. Module under 50 s.

### Documentation
Guide 7.1 (rows, roles, shares; the table of research 1.5), 7.11 (the oil-supply default by header
type), 5.3 (the spray bar drawing: rows per roll, which rows follow the flatness control, which stay
on), 13, 14. Register: L-HEAT-16 lifted in part (rows as entered; valve dynamics and pulse timing not
modelled), L-FRIC-10 gains the default by header type. Gap study section 11: A5 row extended.

### Proof
R.3; additive only (`inputs.width_model.spray_rows` null, `width.thermal_steady.rows` not supplied);
every thermal and local-coupling number of the six artifacts unchanged.

### Do not
- No default row layout; no change to `spray_header` keys or to the single-row numbers.
- No valve dynamics, pulse timing or minimum on/off time model (the loop's dwell times stay the only one).

### Hand back
Files and line counts; bit-identity evidence; deviations.

---

## Package 10 — Two recipe rules: softening of the coil, pinhole limit by gauge

Header: additive only. No model (owner): look-ups against sourced tables.

### Why
Research Part 0: B7 (softening and recovery) is needed for recipes "in a light form": battery foil is
sold on tensile strength and elongation, and a schedule that runs a coil too hot fails the product;
"a rule check against a temperature-time limit per alloy is enough" (the repository carries the
elongation decay above 90 C as a statement only, L-MAT-10). B5 (pinholes) "as a rule only: a
gauge-against-pinhole-class table per alloy and filtration grade. No model."

### What the sources give, and what is missing (state it in the module docstring and guide)
- Softening, temperature only (no kinetics a rule can use): battery foil (1060, 1235, 1100, 13 um)
  loses elongation with time at coil temperatures of 90 C and above, by over 20 % at worst; a 98 C
  coil decays for over 60 days; coils at or below 80 C settle in 16-20 days [PT-T1 PT-T2; figures not
  seen by the report]; the published battery coil limits 75 C entering and 80 C (90 C at the least)
  leaving the final pass [PT-T1 PT-T2] are already checked by `thermal_check` and Phase 2's
  `width.coil_temperature`. Softening start 200-220 C for 8079 / 8021 and above 260 C for 1050
  [TM-LB6 EX, figure values partly unreadable]; 8021 foil of 40 um softens from 180 C when heated at
  40 C/h [TM-LB18 EX]; for 99.5 % Al "above 200 C needed before softening shows" [PT-T4]. Context
  only, not used: recovery of 1050 rolled 99.6 % measured at 140-220 C from 1 min, activation energy
  131 rising to 186 kJ/mol [PT-T32]; 1100-H18 strength after holding up to 10 000 h [PT-T31 PT-T39].
  MISSING: a time-temperature limit per alloy for a coil (only the battery-foil 90 C statement has a
  time scale, and its figures were not seen).
- Pinholes, acceptance limits by gauge and grade (what the PRODUCT must meet, not what a recipe
  makes): GB/T 3198-2020, per m2, ultra-high / high / ordinary: 500 / 1000 / 1500 at 6.0 um; 150 /
  300 / 500 at 6.5-7; 100 / 150 / 200 at 7-9; 20 / 50 / 100 at 9-12; 0 / 5 / 10 at 20-40 um [PK-S14:
  standard text F as excerpts; the pinhole table is a third-party transcription, V]; 12-20 um is not in
  the transcription. GB/T 33143-2022 (battery foil): 15 / 20 / 30 at <= 10 um; 6 / 10 / 15 at 10-13;
  3 / 5 / 10 at 13-15; 0 / 3 / not captured at 15-20 um [BF-S2 EX]. T/ZZB 2638: <= 20 at 8-10 um,
  <= 10 at 10-13, <= 5 at 13-15, 0 at 15-20 um [BG-G3]. Context: foreign particles of 10-70 um
  perforate 40 um foil, Al-Fe particles of 2-3 um do not; the interface opens above 38 % cumulative
  reduction (8021 pilot rolling) [TM-LB15 EX]. MISSING: any table relating pinhole count to gauge for
  a given stock, alloy or oil filtration grade; any filtration-grade data. The rule therefore states
  the applicable limit; it does not predict pinholes.

### Design
- `physicroll/band_products.py` gains two structured tables built from the statements above, each
  row with its source id and read tag: `PINHOLE_LIMITS` (standard, product family, grade names, gauge
  bands in m with their values, the uncovered bands named) and `SOFTENING_ONSETS` (alloy group, onset
  range in K, heating condition, source, tag). The product guide generator prints both
  (`python -m physicroll.band_products --write docs/thin-gauge-products.md`; never edit the generated
  file by hand).
- New optional top-level v2 section `recipe_checks` (in `V2_SECTIONS`):
  `{"coil_temperature_k": null or [250, 600], "hold_time_s": null or [0, 1e8], "pinhole_standard":
  null or one of the three, "pinhole_grade": null or 'ultra_high' | 'high' | 'ordinary',
  "final_gauge_m": null or (0, 1e-3], "provenance"}`.
- New module `physicroll/recipe_rules.py`, result `recipe_checks` (computed after `thermal_check` and
  `width`; `not_supplied` without the input; v1 too):
  - `softening`: coil temperature = the entered one, else the winding temperature of
    `width.coil_temperature` (an upper bound, its flag repeated), else `NOT_ASSESSABLE` "needs a coil
    temperature (entered, or width_model.coil_thermal)". Rows: (a) battery foil
    (`thermal_check.battery_coil_limits_apply`): time above 90 C from the computed cooling curve
    (`wound_roll.time_to_fall_below`, the Phase 2 helper) or the entered hold time when the entered
    temperature is above 90 C; status `ABOVE_90_C_ELONGATION_DECAY_REPORTED` (with the published
    magnitudes as a sentence) or `NOT_ABOVE_90_C`; (b) softening onset of the alloy group of
    `material.alloy` (`SOFTENING_ONSETS`): `BELOW_PUBLISHED_SOFTENING_ONSET`,
    `INSIDE_PUBLISHED_ONSET_RANGE`, `ABOVE_PUBLISHED_SOFTENING_ONSET`,
    `NO_PUBLISHED_ONSET_FOR_THIS_ALLOY`; the heating condition of the source is printed beside (the
    onsets come from annealing tests, not from a coil cooling down: "a rough guide, not a limit").
  - `pinholes`: the standard = the entered one, else by `material.product` (battery products ->
    GB/T 33143-2022 and T/ZZB 2638; packaging and household foil -> GB/T 3198-2020; others
    `NO_TABLE_FOR_PRODUCT`); the final gauge = the entered one, else the smallest exit gauge of the
    pass list (its row named). Look-up rule `[D, SPEC23: analyst choice]`: the band whose closed range
    contains the gauge (tolerance 1e-12 m); at a shared boundary the LOWER band (e.g. 10 um is in
    "8-10" of T/ZZB 2638); statuses `LIMIT_FOUND`, `GAUGE_NOT_COVERED_BY_TABLE` (gaps such as 6.0-6.5
    and 12-20 um in the GB/T 3198 transcription), `GRADE_NOT_CAPTURED_IN_SOURCE`; with no grade
    entered all grades are listed. Each row carries the standard, the band, the value in per m2, the
    source and the read tag, and the sentence "the limit the product must meet at this gauge; the tool
    does not predict pinholes".
  - `basis`, `missing` (the two MISSING sentences above), `flags`, `limitations`.
  Flags: `RECIPE_RULES_CHECKED` (informational), `COIL_ABOVE_ELONGATION_DECAY_TEMPERATURE` ("The coil
  stays above 90 C, where published battery-foil elongation falls with time."),
  `COIL_ABOVE_PUBLISHED_SOFTENING_ONSET`, `FINAL_GAUGE_NOT_COVERED_BY_PINHOLE_TABLE`.

### Worked numbers (planner, `p3a/recipe_tables.out`)
Look-ups (ordinary grade): GB/T 3198 at 6.0 / 9.0 / 10.0 / 12.0 / 20.0 / 30.0 um: 1500 / 200 / 100 /
100 / 10 / 10; at 6.2, 15 and 18 um `GAUGE_NOT_COVERED_BY_TABLE`. GB/T 33143 at 6 to 10 um 30, 12 um
15, 15 um 10, 18 and 20 um `GRADE_NOT_CAPTURED_IN_SOURCE` (high grade 3), 30 um not covered. T/ZZB 2638
at 9 / 10 / 12 / 15 / 18 / 20 um: 20 / 20 / 10 / 5 / 0 / 0; 6 and 30 um not covered. Battery-foil demo
(product `battery_collector_foil`; smallest exit gauge 12 um, row ALT2): GB/T 33143 6 / 10 / 15 per
m2, T/ZZB 2638 10 per m2.

### Tests (`tests/test_recipe_rules.py`)
Every look-up above; boundary rule (10 um, 13 um, 15 um); a gauge in a gap; grade not captured; product
mapping; softening statuses on hand coil temperatures (179, 181, 205, 221 and 265 C, entered in K)
for 8021, 8079, 1050 and an unlisted alloy; the battery 90 C row from an entered temperature and hold time, and from a
computed cooling curve (Phase 2 test set-up); L2: no "None" in any sentence; the generated product
guide equals the generator's output; JSON-safe; absent key changes nothing. Module under 50 s.

### Documentation
Guide 3.12 (the softening rows beside the coil limits), 3.1 (pinhole limits by product), 5.3, 13, 14;
the product guide (generated). Register: L-MAT-10 ("no property change after rolling") gains "a rule
check against published onsets and the 90 C battery statement; no kinetics"; a new row for the
pinhole rule (acceptance limits, not a prediction; the transcribed table; the missing filtration
data). Gap study section 11: B7 `RULE_CHECK`, B5 `RULE_CHECK` (with the MISSING sentences).

### Proof
R.3; additive only (`inputs.recipe_checks`, `recipe_checks` not supplied in every result, v1 included;
the product guide gains two generated tables, checked by its own test).

### Do not
- No recovery, softening or pinhole model; no Arrhenius time from the activation energy; no default
  grade.
- Do not change the existing coil-limit verdicts of `thermal_check` or `width.coil_temperature`.

### Hand back
Files and line counts; the look-up table as implemented; deviations.

---

## Package 11 — Guided app (plant-facing side of packages 1-10)

Read `docs/band-app.md`, `band_plain.ADDON_GROUPS`, `SECTIONS`, `PROFILES` and the app test
modules first. The invariants hold unchanged: the default path is the three input steps and the
result; plain wording with help and a unit for every question; no engine tokens or forbidden words;
every number shown is a number of the result; drawn equals simulated; "Don't know" stays null; the
trust rule and the `ask_first` sets are unchanged; none of the new inputs raises or lowers trust.

### Groups (progressive disclosure; one line each when collapsed, showing whether it is filled)
Two NEW groups, named by what the person has; everything else goes into existing groups.

| group (new or existing) | questions (ids) | keys |
|---|---|---|
| NEW `mill_data_sheet`, "The mill's data sheet" | `max_force`, `max_torque_per_roll`, `drive_power` (one value, or a short table of speed and power), `drive_efficiency`, `max_roll_speed` / `max_strip_speed` (help: "a data sheet's rolling speed may mean either"), `unwind_tension_range`, `rewind_tension_range` (help: "the lowest steady tension matters most for foil"), `bending_range` (help: sign of bending), `tilt_range`, `roll_diameter_ranges`, `width_range`, `gauge_limits`, `coil_limits`, `spools` | `mill_limits.*` |
| NEW `roll_drawings`, "Roll drawings and grinding" | `bearing_centres`, `bending_centres`, `barrel_lengths`, `backup_diameter_override`, `ground_camber_work` (choice: flat, a crown in um on radius, "use the measured roll profile"), `ground_camber_backup`, `bender_reacts_on` (choice in plain words), `bending_in_use`, `tilt_in_use`, `held_quantity` ("When you move the bender, what stays the same: the load, the screw position, or the gauge?"), `entry_profile` (choice: flat, crown from the "What are you rolling?" answer, a scan), `entry_flatness_scan`, `entry_wedge`, `roll_end_loss`, `edge_heaters`, `edge_tension_limit` | `width_model.roll_stack.*`, `width_model.roll_ends.*` |
| existing `sprays` | `spray_rows` (a table: role in plain words, share of flow, stays on?, coolant temperature) | `width_model.spray_rows` |
| existing `flatness_control` | `bending_in_loop` (yes / no; needs the bending range) | `flatness_control.bending_from_roll_stack` |
| existing `coil` | `coil_hold_temperature`, `coil_hold_time`, `pinhole_grade`, `pinhole_standard` | `recipe_checks.*` |
| existing `oil_data` | `lateral_flow_beta` ("the one published value is 0.05, for steel; leave empty unless you want to compare") | `width_model.lateral_flow` |
| existing `model_choices` | `entry_tension_feedback` (yes / no) | `roll_stack.include_entry_tension_feedback` |

New units if absent: `kn_per_chock`, `um_radius`, `mm_per_m` (tilt), `kw`, `m_per_min` (to m/s),
`kgf` (to N; help: "many listings give tension in kgf"), `w_m2k`. `GROUP_NEEDS`: `bending_in_loop`
needs `mill_data_sheet` (bending range) and `roll_drawings`. `SECTIONS` entries for every new
nullable section, provenance "entered in the band app". Preset round trips for every list and table
question (`test_round_trip_case_answers_case`); the battery-foil example returns its `mill_limits` and
`roll_stack`.

### Cards (one card pattern: a sentence of what it means, one chart, one "how to read this" line, details collapsed; only when the input was given)
1. **"Can the mill do these passes?"** (package 1): passes as columns, one row per limit, each cell a
   bar of the margin (green within, amber within 10 %, red outside or below; colour-blind-safe palette,
   both themes), the value and limit in the tooltip; the sentence names the tightest limit ("The exit
   reel would have to hold 605 N on pass ALT2; it holds 1875 N or more.").
2. **"What the rolls do: gauge across the width, kiss and bending"** (packages 3, 4, 6-8): the gauge
   profile across the strip width at both feedback levels as a RANGE CHART, the range stated first
   ("Depending on how strongly strip tension acts, which nobody has measured for this case, the
   edge-to-centre gauge difference is between X and Y um"); kiss force per side, the three onsets in
   plain words ("the rolls stop touching above about 28 kN of bending per chock, or with about 12 um
   more crown, or with a strip wider than 1.44 m"), the bending for a flat strip against the bending
   range, the tilt for a level strip (package 7), the edge indicator (package 8). Shares the strip's
   width scale with the other width charts.
3. **"Coil and product rules"** (package 10): the coil temperature against the 90 C line and the
   alloy's softening onset (one horizontal bar), the pinhole limit at the final gauge with its
   standard and grade; the "does not predict pinholes" sentence.
The drawing before a run: rows of the spray bar (package 9) drawn from the engine's layout through
`drawing_model` (drawn equals simulated test and its edit sequence); the roll outline with the bending
centres when `roll_drawings` is filled.

### Summary views (`plain_summary`; numbers from the result only)
`mill_limits_view`, `roll_stack_view` (both levels always together; "the tool does not know which
holds"), `recipe_view`; extend the view tuple of `test_summaries_build_and_keep_engine_numbers`.
`FLAGS`: check every flag of packages 1-10 has its sentence; `GLOSSARY`: "roll kiss", "bending (work
roll bender)", "tilt", "crown", "edge drop", "screw load", "pinhole class".

### Quick profile
`apply_profile('quick')` sets `width_model.roll_stack.numerics` to `{body 0.04, edge 0.02,
overhang 0.02}` when the case sets none, and lists it in `PROFILES['quick']['left_out']` ("the fine
roll-stack slices: 40 / 20 mm instead of 20 / 10 mm"). The four demos and two plant dry runs keep the
same scores, standings and ranks quick against detailed (the existing test).

### Tests
Question-table invariants; unit round trips (kgf, m/min, um on radius); preset round trips; summaries of
the regenerated artifacts (numbers in result, no engine tokens, no forbidden words, flags described);
partial cases keep the views unavailable; drawing test with spray rows; a run with mill limits and the
roll stack stores and reopens; desktop and phone screenshots of every new or changed screen reviewed
before acceptance (the standing requirement of `docs/dev/gap-implementation/README.md`).
**Docs**: `docs/band-app.md` (the two groups, the three cards, what each card can and cannot say),
README one sentence. **Must not change**: no engine module, scenario or artifact (byte-identical).

### Proof
The app test modules, R.3 steps 1 and 3 (the six artifact pairs byte-identical), `build.py` with
the node syntax check, the screenshot review.

### Do not
- No new step; no question on the default path; no physics in `band_plain.py` or the page.
- Never print one feedback level without the other; never "validated", "predicts pinholes" or
  "the mill cannot".
- `physicroll/band_app_assets.py` only through `build.py`.

### Hand back
Files and line counts; screenshots reviewed (list); tests and timings; deviations.

---

## E. End of phase 3a (after package 11)

1. On a separate worktree of the branch (`git worktree add <scratch>/wt HEAD`), run
   the complete suite as CI runs it, on Python 3.10 and 3.12: `python -m unittest discover -s tests`
   (about 40 minutes; this is the one place where discover is run, and not by a coding agent inside
   a package), `python scripts/smoke.py`, `python scripts/check_installed_wheel.py`. Record the
   counts and the slowest ten modules; any module above 50 s is split before the PR.
2. Regenerate all six artifact pairs once more and run `verify_additive.py` against the commit
   before package 1: the only changed paths are those of package 3 ("What changes"); every other
   difference is an added key. Scores, standings, ranks and leaders identical in all six results.
3. `python -m physicroll.limitations --check docs/limitations.md` and
   `python -m physicroll.band_products --check` (or the generator's equivalent) exit 0.
4. `docs/research/band-screening-2026-11/README.md`: no pending bullet left; every Part 4 item of
   the research appears as a done bullet with the guide section that carries it.
5. Gap study section 11: rows for G1, G2, BT-G2, G3, G7, A7, G15, G16, A5, B5, B7, the mill-limits
   rule check, SS-V9 and BT-V11; nothing else rewritten.
6. One consolidation pass of the app against the standing requirement (README of
   `docs/dev/gap-implementation/`): default path still three steps; the two new groups collapsed; the
   three cards on desktop and phone; screenshots reviewed.
7. Not a coder task: the owner copies this brief and `s30/p3a/` into
   `docs/dev/gap-implementation/` (`SPEC23.md`, `prototypes/phase3a/`) and updates its README table.
8. PR description points: what 3a adds (one line per package); that nothing new feeds the
   shortlist; the two feedback levels always printed together and why; the four moved strings
   (package 3) and their sources; the benchmark verdicts (JIA11 recorded discrepancy, MAS83
   indicative) with "not reproduced"; the open points of section O with the defaults taken; the
   run-time change of the battery-foil demo; the statement that nothing was compared with a mill.

## O. Open points for the reviewer (each with the default this brief implements)

| # | point | default implemented | alternative |
|---|---|---|---|
| O1 | What is held when an actuator moves (research open decision 4) | an input; null = screw position when `foil_gauge_control.gap_mode` is `'position'`, else screw load | always ask; or report all three (three times the bending searches) |
| O2 | How the bender is reacted | `'housing'` (P3-JIA11 FT eq. 21; the research prototype) | `'backup_chock'` ("the usual design" [from memory]); the screw load then excludes `2J` |
| O3 | Thermal camber in the stack | the healthy-header steady growth, symmetric part (stripes stay with the shape chain, which agrees with the stack to 2 %) | the actual growth (puts the stripes into the stack's crown) |
| O4 | Feedback level of the bending actuator in the spray loop; tilt in the loop | pointwise (the loop's readings are pointwise); no tilt actuator | a second loop at the kernel level (doubles 6.5 s); tilt as a second actuator after package 7 |
| O5 | Default slice layout | graded: body 20 mm, last 60 mm of the strip and overhang 10 mm (within 1.7 % of 5 mm; 0.25 s per state) | uniform 10 mm (within 0.7 %; 0.8 s per state; onset searches 3 times slower) |
| O6 | Crown and edge definitions | crown 25 mm from the edge (analyst; C25 convention from memory); edge drop 115 - 15 mm [P3-WEI23 EX]; edge indicator as the mean of the last 25 mm | C40; the plant's own definitions as inputs |
| O7 | Range of the linear strip law | 10 % of the exit gauge (`OUTSIDE_LINEAR_STRIP_LAW_RANGE` beyond) | re-solve the bite with the stack's share of the load (research open decision 5; couples the stack to the foil bites) |
| O8 | Kiss stiffness for the gauge model | `-dF_kiss/dh_mean` (the one-dimensional model's gauge); centre value printed | the centre gauge (the research's 4.1-4.3e10 N/m definition) |
| O9 | WR-BUR flattening constant | P3-IHI09 eq. 14 (`2/3 + ln(4*D_w*D_b/b^2)`) | P3-JIA11 (smaller by `ln 4`) or Johnson's -1 [from memory] as a sensitivity row; the research says the constant shifts the mill stretch, not the profile |
| O10 | Finite spans in the kernel | not built; `kappa*L` check and flag (above 3 for every band and the low-order shape on the demos) | derive the roller boundary condition for K4-K5 (no source gives it) |
| O11 | Top and bottom roll pairs different (one roll carrying a stripe) | not in 3a (pass-line symmetry kept in package 7) | four rolls in the full-length model (about 3 times the unknowns) |
| O12 | Bending and tilt search ranges without entered limits | +-500 kN per chock, +-200 um (analyst; flagged) | refuse the search without an entered range |
| O13 | Demo inputs | the battery-foil demo gains `mill_limits` (P3-M1 VP values, synthetic) and `roll_stack` (2.2 / 2.0 m assumed, flat ground rolls); its run grows by about 6 s | a separate "battery foil, mill data" scenario and artifact pair |
| O14 | Benchmark verdicts | P3-JIA11 `RECORDED_DISCREPANCY` (kiss 1.5-1.9 times for every assumed strip stiffness); P3-MAS83 `INDICATIVE_ASSUMED_INPUTS` with "not reproduced" | both `RECORDED_DISCREPANCY` |
| O15 | Where the recipe inputs sit in the app | the existing coil group (coil temperature, hold time, pinhole grade and standard) | a third new group "What the product must meet" (the owner allowed at most two) |
| O16 | Pinhole "class table by gauge" | the sourced acceptance limits by gauge and grade (product standards); no stock or filtration dimension (not in any source) | wait for plant data on stock and filtration |
| O17 | Softening "against temperature and time" | onset temperatures per alloy group and the battery 90 C time statement; no kinetics | an Arrhenius equivalent time from PT-T32's activation energy (a model: excluded by the owner) |
| O18 | Damped restart after an active-set cycle | relaxation 0.5 once, then `ACTIVE_SET_CYCLING` | constant relaxation 0.6 from the start (the research prototype; slower everywhere) |
