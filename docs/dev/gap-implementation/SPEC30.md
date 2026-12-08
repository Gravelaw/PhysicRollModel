# SPEC30 — The machine as it is: wait times between passes, the rolls in the mill today, the rolls the strip turns, a header fed from one end, a coil that is not solid, a start after a standstill

Repository `/home/user/PhysicRollModel`, package `physicroll`, branch
`claude/rolling-mill-stress-simulation-5kydfq`, planned against commit `cb0d56a` (2026-12-07,
"Research note: where the tool assumes an ideal machine") with the uncommitted edits of issue 65
in the tree (the gap-mode stiffness field; truthful off-centre reasons in the set-up table),
which this brief takes as done. Status: **planned, not reviewed, not built.** Thirteen work
packages, built one at a time in the order given, each reviewed and committed on its own and
each leaving the repository green. A coder reads section R (rules), section 0 (what the planner
verified) and section N (which numbers may enter the tool and how), then ONE package. Do not
commit or push unless the owner asks.

Source of the items: the audit
[`idealisations-against-real-mills.md`](../../research/band-screening-2026-11/idealisations-against-real-mills.md)
(cited `IA Part n`, `IA item n` for its ranked list in Part 1, `IA row n` for its 42 rows in
Part 4; run numbers `R0` to `R17` and checks 1 to 8 from
`prototypes/idealisations-audit/ia_audit.out`; source ids `ID-…`). The owner's decision
(2026-12-07): build items 1, 2, 3, 7, 8, 11 and 13 of the ranked list as one brief, and put the
13 idealisations the register does not list into the register. The idea: these are the items
whose inputs a process engineer can really supply (the grinding card; wait times between passes;
the header drawing; coil weight and diameters; idle-roll masses and diameters; time since the
last coil).

Every number in this brief comes from the planner's prototypes (`prototypes/real-machine/`,
output `real_machine.out`, cited `[RM n]` for script `rmn_*.py`), from the audit's
`ia_audit.out` (cited `[IA Rn]` or `[IA check n]`), or from a cited source. The prototypes import
`physicroll` read-only; where an engine change was prototyped it is a patch applied inside a
spawned run process, never in the repository (`rm3_roll_set.py`, `rm13_stop.py`).

## What is being built, in order

| # | Package | Item | Size | Engine or app | Depends on | Changes a committed result | Touches the app |
|---|---|---|---|---|---|---|---|
| 1 | The register: thirteen idealisations not yet listed, and area 2.17 | register | small | docs | — | no | no |
| 2 | Results made with flat rolls say so; published crowns as a reference | 2 | small | engine | 1 | **yes: added keys** in five results; one inserted sentence in four reports | no |
| 3 | A coil that is not solid: packing factor or lap gap | 11 | small | engine | 1 | no | no |
| 4 | The rolls the strip turns, in the reel budget | 7 | small | engine | 1 | no | no |
| 5 | A coil after a standstill of N minutes | 13 | small | engine | 1 | no | no |
| 6 | Wait times between passes: the next pass reads the tool's own coil cooling | 1 | medium | engine | 1 | no | no |
| 7 | A spray header fed from one end; a one-sided header switches the full-length roll model on | 8 (a) | small to medium | engine | 1 | no | no |
| 8 | The set-up table and the full-length roll model: one-sided facts beside the rows; the thickness row says why | 8 (b) | small | engine | 7 | no | no |
| 9 | The rolls in the mill today: a roll-set record; two backup rolls in the mark rules | 3 | medium | engine | 1 | no (cause path changes only with a roll set entered) | no |
| 10 | App: flat rolls, the other backup roll, the grinding card | app side of 2, 9 | small to medium | app | 2, 9 | no (view-model gains keys) | **yes** |
| 11 | App: "Between the passes", the coil run (standstill, coil weight) and the rolls the strip turns, on the set-up path | app side of 3, 4, 5, 6 | medium | app | 3, 4, 5, 6 | no (view-model gains keys) | **yes** |
| 12 | App: the header as fed, and the one-sided facts on the set-up result | app side of 7, 8 | small | app | 7, 8 | no (view-model gains keys) | **yes** |
| 13 | A worked example of the machine as it is | all | small to medium | engine + app (example list only) | 1 to 12 | **yes: one new artifact pair added** (added paths only) | the example list grows by one |

**Two trees in parallel.** An engine coder builds 1 to 9 in order in one tree. An app coder works
in a second tree on 10 once 2 and 9 are merged, on 11 once 3 to 6 are merged, on 12 once 7 and 8
are merged. Packages 1 to 9 edit no file the app packages edit (`physicroll/band_plain.py`,
`physicroll/band_sheet.py`, `physicroll/band_app.py`, `docs/dev/gap-implementation/app-page-sources/`,
`physicroll/_resources/schemas/`, `tests_browser/`, `tests/test_band_app_*.py`,
`tests/test_band_sheet.py`); packages 10 to 12 edit no engine module. The two trees meet only in
`docs/limitations.md` (different rows: a textual merge at most) and in
`docs/dev/gap-implementation/verify_tests.sh` (one line each). Package 13 comes last, in one tree.

**Engine before app; smallest risk first.** Package 2 is the only engine package that changes a
committed result (added keys). Packages 3 to 8 add inputs that no worked example enters, so every
committed result stays byte for byte (verified by regeneration, R2). Package 9 is last among the
engine packages because it is the only one that can move the cause-finding path (only when a roll
set is entered; section N, H6).

---

## Scope and the owner's decisions (fixed; not reopened here)

- **In:** IA items 1, 2, 3, 7, 8, 11, 13, and the 13 unlisted idealisations as register rows
  (IA Part 4: rows 4, 8, 9, 10, 12, 13, 15, 19, 22, 27, 30, 32, 42).
- **Out:** IA items 4, 5, 6, 9, 10, 12, 14, 15. Not planned; the table "Audit items not in this
  brief" at the end says what each would need.
- **The app stays streamlined and simple** (README "Standing requirement"; SPEC28 D2): two cards
  on the front page, no third way in, the cause-finding path keeps three steps. The pinned counts
  after issue 65 are 31 / 44 / **224** questions, 29 ask-first, 14 groups, **140** group questions
  (`tests/test_band_app_setup.py`, `CAUSES_COUNTS`, `CAUSES_GROUP_QUESTIONS`; issue 65 added the
  mill stiffness of the gap-mode choice, 223 → 224 and 139 → 140). This brief moves the mill count
  by three and the group count by two, each with its reason (package 10: +1; package 12: +2 and
  +2); everything else new is on the set-up path only, in folds outside the cause-path counts
  (the precedent of SPEC25 package 9, `SETUP_MILL_FOLDS`), or left to the case file and the data
  sheet.

**Standing rules of the tool, kept by every package** (SPEC29's H1 to H7, restated where this
brief adds to them):

- **H1** A value from a screening model on synthetic data is never presented as a mill value.
  Every new output states its basis and that it has not been compared with a mill.
- **H2** A published number enters as a default only with its source, read level, range and
  conditions; weaker, it is a reference beside the tool's value, never used.
- **H3** Where the model is not credible, or a reading is approximate, the result says so.
- **H6** The cause-finding path's shortlist, scores and standings do not change unless a package
  says so and shows the change. Only package 9 does, and only for a case that enters a roll set
  with two different backup-roll diameters (the R16 case: one score from 3 to 8, [RM 3]).
- **H7** No default stands for a mill value (SPEC25 L20; the mill-limits rule). A missing input
  leaves the new quantity "not computed: needs …" and today's behaviour in place. "Typical" values
  are labelled typical and never fill a mill input silently; this brief adds none as a fill-in
  (O2).
- **H8 (new)** A case without the new inputs gives the same numbers as today, byte for byte, in
  every stored result and report, except the added keys of package 2.

## Where this brief departs from the audit, and why (verified in section 0)

1. **Published work-roll crowns exist in the repository.** IA item 2 says "No camber value for
   foil work rolls was looked up here; the 20 µm … is [assumed]". The repository's own note
   `roll-grinding.md` lists 40 to 90 µm by pass, basis not stated [RG1 FT], 40 then 60 for a
   battery-foil procedure [RG2 VP, unit printed as per mille], 90 and 120 µm on the diameter on a
   1600 mm face [RG3 VP]; read on the diameter that is 20 to 45 µm on the radius. The audit's
   20 µm is inside that reading. Package 2 shows these as a reference beside the "flat rolls" mark
   (never a fill-in, O2: the basis is not stated, a factor of two).
2. **The app already asks for the diameter today.** IA item 3 says "the app's question should say
   'diameter today', not the drawing value". It does: "The current ground diameter, not the
   new-roll size" (`band_plain.py`, question `wr_diameter`) and "Current ground diameter"
   (`bur_diameter`). Nothing to change there.
3. **There are already two backup-roll diameters in the code, but not a top and a bottom one.**
   `kinematics.backup_roll_diameter_m` feeds the mark rules and the frequency catalogue;
   `width_model.roll_stack.backup_roll_diameter_m` (optional, `band_roll_stack.validate`, `_geometry`)
   overrides it for the roll stack ("for example a reground roll", question `rs_backup_diameter`).
   So "one backup-roll diameter" (IA row 4) is true of the mark rules and of the stack separately;
   what is missing is a second roll. Package 9 keeps both keys and makes the roll set their one
   source.
4. **An off-centre strip empties six row classes, not three.** IA item 8 and IA Part 6 name
   flatness, bending range and roll kiss. The planner's run [RM 8, `ac_offcentre_10`] shows also
   the edge tension row (and the profile row where a product has one) and the thickness row: the
   thickness row loses its "work rolls touching" estimate and the roll model's edge drop and reads
   "the other response is not available" and "no edge drop of the roll model for this pass"
   without saying why. Issue 65 gives five of these rows the truthful reason; the thickness row is
   left to package 8.
5. **The length of a pass is set by its entry coil.** IA item 11 gives −2.7 % "at 18 µm" for F2.
   The strip of F2 comes off the entry coil, wound at 30 µm: with the same 0.5 µm gap the exit
   strip and the coil time of F2 shrink by 1.64 % and 1.59 % [RM 11]; the −2.7 % holds for the
   coil F2 winds (its radius), not for its length and time.
6. **The "entering the final pass" limit is carried but never compared.** The tool carries the
   published ≤ 75 °C entering the final pass (`band_products.COIL_IN_FINAL_LIMIT`, PT-T1 EX, "after
   ≥ 10 h natural cooling") and lists it in `thermal_check.coil_limits_c`, but nothing compares an
   entry temperature with it (grep of `coil_temperature_entering_final_pass_c=`: no caller).
   Package 6 compares it when wait times are entered.
7. **The register rows are hand-written.** `physicroll/limitations.py` holds the flag map
   (`FLAG_REGISTER`) and generates three blocks of `docs/limitations.md` (discrepancies, flag
   index, reject classes); the `L-…` rows themselves are written by hand in the document and
   checked by `tests/test_limitations_register.py` (table form, unique ids, every flag mapped,
   part 4 lists every tagged constant, no forbidden word).
8. **A one-sided header is cheap to see, not free.** IA item 8 calls switching the full-length
   model on for a one-sided header "small". It is small to code, but it costs about 3 s per roll
   state on the quick profile [RM 8: 25.9 s → 32.1 s for a route of two states], paid by every
   pass of the route because each sub-state carries the case's header. Package 7 switches it on
   automatically (O9 holds the alternative).
9. **The coil's own wait cools it more slowly than one fraction suggests, and the chain adds up.**
   IA R0e applied the F2 coil's cooling fractions to the F1 coil; with the F1 coil's own gauge the
   numbers are 331.06 K in and 357.12 K out after 1 h (IA: 331.07 and 357.13), 76.1 % left after
   4 h (IA: 76.5 %) [RM 1]. More important: with the same wait before every pass of the route the
   heat accumulates pass by pass (section 0.2).

## What stays (every package)

- **Committed results change by added keys only**, and only in package 2 (five results) and
  package 13 (one added artifact pair). `docs/dev/gap-implementation/verify_additive.py -v` run
  against the commit before the package reports exactly what the package says, and "hypotheses
  same" for every result. No package regenerates a worked example with a changed value. An
  exception must be named in this brief before it is built, with its exact paths; this brief names
  none.
- **Reports change by inserted sentences only**, and only in package 2 (one sentence in each of
  the four set-up reports and in the roll-stack part of the mill-data report) and package 13 (a
  new report); a `diff` of each regenerated `*.report.html` against the commit before shows
  insertions only.
- **The cause-finding path**: three steps; the counts of "Scope" above, moved only as packages 10
  and 12 say; nothing new feeds the shortlist except package 9's rule with a roll set entered.
- **SPEC28's rules for what a user sees** (SPEC28 R1 to R9): screenshots at 1366×900 and 390×844,
  light, plus one dark per changed screen; the browser job green; the view-model additive, each
  addition written into the schema files with `schema_revision` raised (`band_plain.SCHEMA_REVISION`
  is 5 at `cb0d56a`); every number shown made in Python; every chart through the one ECharts
  adapter `06g_echarts.js`; tables with the table helper; `band_plain.RESULT_CONTROLS` reused, none
  added (package 11 reuses `filter_status` and `csv` for the new table, nothing else).
- **The register** (`docs/limitations.md`): every new limitation or analyst choice gets a row;
  `python3 -m physicroll.limitations --check docs/limitations.md` exits 0 after every package;
  every new flag is mapped in `limitations.FLAG_REGISTER`
  (`test_every_flag_mapped_to_an_existing_row_or_informational`) and has words in
  `band_plain.FLAGS` once its app package is built (`test_unknown_flag_falls_back_visibly` keeps
  the fallback visible until then); every new `[D, SPEC30: analyst choice]` constant is listed in
  part 4 (`test_every_analyst_choice_constant_is_in_part_4`).
- **The engine stays standard library only**; Python 3.10 and 3.12.
- **The research notes are dated records** and are not edited (SPEC29 O18); corrections go into
  the register, the gap study and the research README.

## Out of scope, and why

- **IA items 4, 5, 6, 9, 10, 12, 14, 15**: the owner's choice (table at the end).
- **Top and bottom work rolls of different diameter in the roll gap**: a matched pair differs by
  at most 50 µm [RG5 EX], 0.0185 % in surface speed and mark spacing [IA check 6; RM 3]. The roll
  set records both and marks a pair further apart than 50 µm; the roll gap takes the mean (O7).
  An asymmetric roll gap (two radii, two speeds, a torque split) is a solver of its own with no
  data to check it.
- **A top and bottom backup roll in the roll stack**: the stack is symmetric top to bottom
  (L-SHAPE-21, -26, open point O11 of SPEC23). It takes the mean; the equal-bending-compliance
  diameter `(2 / (D_t^-4 + D_b^-4))^(1/4)` differs from the mean by −0.104 % for 750 / 720 mm and
  −0.296 % for 750 / 700 mm [RM 3], far inside what the stack can resolve (O8).
- **Pressure along a header from its pipe sizes**: the published manifold equation
  `(1/ρ) dP/dX + f/(2D) W² + (2 − β²) d(W²)/dX = 0` [ID-MAN EX, see N] needs the bore, the
  friction factor and the momentum factor; the momentum term can make the pressure RISE along a
  dividing header. The tool takes the pressure fall the user enters (from two gauges or the
  header maker), not a computed one (package 7).
- **A bending search on the full-length model** (bending for a flat strip and the kiss onset for
  an off-centre strip): a two-actuator search (tilt for order 1, bending for order 2) that does
  not exist; package 8 shows the full-length facts that need no search and leaves the two rows
  "not computed" with the truthful reason (O11).
- **A wear law for roughness, a time history of the wait between passes beyond one wait per pass,
  backup-roll and housing temperatures through a stop**: no data (IA Part 5).

---

## R. Rules every package satisfies

SPEC29 section R holds (R1 to R10), with these additions and changes:

- **R1 One package at a time**, in the order given (two trees as above); each leaves the
  repository green. Green: its own test modules and every test module of the earlier SPEC30
  packages pass (SPEC29 A1, lesson), `verify_additive.py -v` reports what the package says,
  `python3 -m physicroll.limitations --check docs/limitations.md` exits 0. Each package runs once
  more, before it is handed back, every test module that imports a module it edits (grep
  `from physicroll import <module>` and `import physicroll.<module>` in `tests/`), not only its own
  (SPEC29 A2, the stale count found late).
- **R2 Contract check first** (ten minutes): open the functions section 0.1 names for the package;
  where a name or a line moved, write the as-built name at the top of the hand back. If a function
  the package builds on is missing, stop and report.
- **R3 Kept only when entered.** Every new case input is written to the validated case only when
  the case enters it (the precedent of `tribology.speed_law`, SPEC25 A4 (e); `setup_check.recipe`,
  SPEC27 R5; `doubled_reduction`, SPEC29 A2), so the `inputs` block of every committed result stays
  byte-identical.
- **R4 Tags.** This brief's tags are `[derived in SPEC30]` and `[D, SPEC30: analyst choice]`.
  A published number carries its source id and read level as the note that holds it gives it, never
  upgraded.
- **R5 One source per number.** A value shown names where it comes from: entered, measured,
  published (id, read level), the tool's rule, or the model; a value entered in two places must
  agree, else the case is refused with a message naming both keys (the precedent of
  `reel_budget.check_sources`).
- **R6 Additive and quiet.** A new block is formed only when its input is entered; a new key on an
  existing row is added only where the package says so; a report sentence is inserted only where
  the package says so.
- **R7 Tests.** New engine test modules are named `tests/test_real_*.py`; new app modules
  `tests/test_band_app_*.py`; each is named in `docs/dev/gap-implementation/verify_tests.sh` (a new
  group 8 "SPEC30"); package 1 extends the glob of `test_verify_helper_lists_every_module`
  (`tests/test_setup_check.py`) to `test_real_*.py`. Each unit module runs under about 50 s on
  Python 3.12 (measure; split a module above 50 s, SPEC28 A11).
- **R8 The gate of every package**: its tests (above); `python3 docs/dev/gap-implementation/verify_additive.py -v`;
  `python3 -m physicroll.limitations --check docs/limitations.md`; `python3 scripts/smoke.py`;
  `python3 scripts/check_installed_wheel.py`; for app packages also the browser suite
  (`tests_browser/`, the CI browser job) and the page build (`python3 docs/dev/gap-implementation/app-page-sources/build.py`,
  "built equals sources").
- **R9 Screenshots** (packages 10, 11, 12, 13): 1366×900 and 390×844, light, plus one dark per
  changed screen, of every new or changed screen, from the browser job's artifact; the owner or a
  reviewer writes notes on them before acceptance. On 390 px no new list editor scrolls sideways.
- **R10 Hand back.** What was built; deviations with reasons; the numbers the package pins and
  their measured values; the `verify_additive.py -v` output; the new register rows; screenshots
  where R9 applies; the run time of each new test module.
- **R11 (new) Every new output states its basis and its standing**: what it is computed from,
  which inputs are the user's and which the tool's, and the sentence "a screening estimate, not
  compared with a mill" (or the existing statement of the block it sits in).

---

## 0. What the planner verified in the code, and what could not be verified

Read at `cb0d56a` with the issue-65 edits in the tree. Run only in a scratch folder with
`PYTHONDONTWRITEBYTECODE=1`; nothing in the repository was changed except this brief and the
prototype folder.

### 0.1 The contract (names and lines at `cb0d56a`)

- **Strip entry temperature.** `tribology.strip_entry_temperature_k`, validated in
  `band_process.validate_tribology` (`band_process.py:413`). Readers: `heating_row`
  (`:1455`, `t_in`), `nominal_heating` (`:1584`), `pass_heat_partition` (`:1399`, only with the
  computed heat partition), `_rate_temperature_row` (`:975`, only with
  `hardening.rate_temperature`), `heating_section` (`:1590`; every schedule row at the same
  entered value), `recipe_search` (`:890`, `self.entry_k`), `setup_sensitivity` setting
  `coil_start_temperature` (`:122`, ±2 and ±5 K), `reject_register` link `coil_start_temperature`
  (`:794`). Strip temperatures are compared in `band_thermal.thermal_check`
  (`strip_exit_temperatures`, `fire_limits`; `band_thermal.py:1330-1495`), the set-up row `fire`
  (`setup_check._fill_fire`, `:797`; it reads the MAIN result's `thermal_check` for every route
  pass), the coil section (`band_width.coil_temperature_section`, `:6016`, winding temperature =
  the case pass's exit temperature) and the speed states (`coil_states.py:644`,
  `strip_exit_temperature_k` of each state).
- **Coil cooling.** `width_model.coil_thermal` (`band_width.validate_coil_thermal`, `:5975`:
  `surface_htc_w_m2k`, `ambient_temperature_k` 250 to 400 K, `strip_conductivity_w_mk`,
  `gap_medium`, `interlayer_gap_m` up to 0.1 mm, `hold_times_s`, `provenance`);
  `coil_temperature_section` (`:6016`) forms `k_r = (h + g)/(h/k_s + g/k_g)`,
  `k_z = k_s h/(h + g)`, `ρc · h/(h + g)` and calls `wound_roll.coil_cooling` (`wound_roll.py:665`;
  rows `mean`, `hottest`, `coldest`, `outer_surface_mid_width` as fractions of the excess over
  the surroundings). Published limits: `band_products.COIL_IN_FINAL_LIMIT` (75 °C, PT-T1),
  `COIL_OUT_FINAL_LIMIT` (80 °C, PT-T1 PT-T2), `COIL_OUT_FINAL_LIMIT_LOOSE` (90 °C),
  `exceeds_published_maximum` (the one rule, strict, in °C).
- **Route and sub-states.** `setup_check.route` (`:289`), `sub_case` (`:2644`: the pass's own
  values, everything else the case's, `CASE_PASS_ONLY_INPUTS` reset), `per_pass_states` (`:2778`),
  `run_sub_states` / `run_jobs` (spawn pool, `:2710`, `:2721`), `SUB_STATE_FROM_THE_CASE`
  (`:2606`, names "the strip entry temperature" as the case's), `slim` / `SUB_READ_PATHS`.
- **Rolls.** `pass.work_roll_radius_m` (`band_diagnosis.PASS_KEYS`, `:355`);
  `kinematics.backup_roll_diameter_m` (`KIN_KEYS`, `:367`; validated `:506`); readers
  `_mill` (`:814`, `band_signatures.MillKinematics`: catalogue entries `backup_roll_1x`, `_2x`,
  bearings and grinder marks on the backup shaft scaled by `dw/db`), `_roll_freqs` (`:1229`),
  the fifth-octave rule "backup roll already marked" (`:2099-2111`), `_h_roll` (`:2261`, via
  `_BUILDERS['backup_roll_borne_marks']`, `:2633`), `_mark_count` and `_roll_mark`
  (`ROLL_MARK_TOLERANCE = 0.03`, `:2154`), `ctx.dw, ctx.db` (`:4285`);
  `mill_limits` range rows (`:576`); `band_survey` (`:391`). Roll stack:
  `width_model.roll_stack.backup_roll_diameter_m` (optional, `band_roll_stack.py:309`), used by
  `_geometry` (`:963-986`) with `kinematics.backup_roll_diameter_m` as the fallback; cambers
  `work_roll_ground_camber`, `backup_roll_ground_camber` (`CAMBER_FORMS`, `:70`; `_camber`,
  `:196`; `_camber_fn`, `:421`; `_camber_fn_full`), echoed in `width.roll_stack.cambers`
  (`section`, `:1276`).
- **Roll stack, full length.** `_FullStack.applies = offset != 0 or tilt != 0 or wedge != 0`
  (`band_roll_stack.py:2066-2080` area, class `_FullStack`); `section` (`:1169`) writes
  `levels.<level>.full_length` (`full_length_level`) and, with an off-centre strip, level status
  `FULL_LENGTH_ONLY` with `OFF_CENTRE_REASON`; `full_length_applies`, `operating_state`
  (`:1614-1640`). The set-up rows read `levels.<level>` through `setup_check._levels` (`:925`);
  issue 65 adds `OFF_CENTRE_LEVEL`, `OFF_CENTRE_ROW_REASON`, `_off_centre` (`:946-958`) used by
  `_fill_profile`, `_fill_bending`, `_fill_kiss`, `_fill_edge`, `_flatness_values`. Not by
  `_fill_thickness` (`:1897`).
- **Spray header.** `width_model.spray_header` with the SPEC29 layout keys
  (`band_width.HEADER_LAYOUT_KEYS`, `:113`: `nozzle_positions_m`, `footprint_widths_m`,
  `flow_factors`, `blocks`, `first_nozzle_position_m`, `side`, `layout`);
  `roll_thermal.SprayLayout` and `SprayHeader._layout_profile` (`roll_thermal.py:433`: flow
  factors normalised so a healthy header averages 1 over its covered length); background
  coefficient `background_htc_w_m2k` (default 50 W/m²K).
- **Coil timeline.** `coil_course.timeline` (`:349`; `L_in = π(R_u² − r_u²)/H`, `:374`;
  `r_exit`), `_next_radius` (`:594`, the next pass's entry coil by mass), `validate`
  (`:200-265`, strict `KEYS`, `ROLL_STARTS = ('cold', 'steady')`, `:54`), `resolve` (`:277`).
  Reel budget: `reel_budget.reel_inertia_reel_shaft_kg_m2` (`:176`), `reel_point` (`:191`),
  `reel` (`:303`), `coil_inertia_reel_shaft_kg_m2`, `without_drive`, `LIMITATIONS` (`:146`, "no
  bridle … no packing factor"); quick stop `recipe_record.quick_stop` (`:1512`) uses
  `reel_point`. Mill limits: exit coil mass `ρ π (R_o² − R_i²) b` (`mill_limits.py:564`).
- **Roll crown along the coil.** `coil_crown.transient_job` (`:235`: `initial` is
  `'uniform_coolant'` for `roll_start` 'cold', the steady state for 'steady'), `thermal` (`:225`),
  `pass_crown` (`:577`), the call with `ac.get('roll_start') or 'cold'` (`:746`); `START_WORDS`
  (`:79`). `roll_thermal.simulate` (`:1400`) takes a previous `simulate` result as `initial`.
  **Name taken:** `setup_check.recipe.stop_time_s` is the QUICK-STOP time of the recipe record
  (`recipe_record.quick_stop`), not a standstill; package 5 uses `standstill_s`.
- **App.** `band_plain.QUESTIONS` (`:2158`), `SETUP_ONLY_IDS`, `SETUP_MILL_QUESTIONS`,
  `SETUP_MILL_FOLDS` (`:2129`; rendered generically by `setupMillFolds`, `06d_along.js:20`; the
  fold-line views are registered for three ids by name at `06d_along.js:10`), `ADDON_GROUPS`
  (`roll_drawings` with sub-headings in `ADDON_SUBHEADINGS`; `sprays`), `MILL_QUESTIONS`
  (`wr_diameter` ask-first, `bur_diameter`, `deflector_diameters`), the coil-run fold
  (`COIL_RUN_QUESTIONS`, `ac_roll_start`), the reel-drive fold (`REEL_DRIVE_QUESTIONS`,
  `SETUP_MILL_SUBHEADINGS`), `RESULT_CONTROLS` (`:2399`), `SCHEMA_REVISION = 5` (`:117`),
  `setup_view` (`:11900`), `along_coil_view` (`:13218`), `setup_summary` (`:14604`), `FORBIDDEN`
  (`:6211`). The data sheet (`band_sheet.py`) reads `QUESTIONS`, `ADDON_GROUPS`,
  `SETUP_MILL_FOLDS` and `RECIPE_FOLDS` generically (`:293-372`): a new question or fold reaches
  the sheet with no sheet code, only the round-trip tests.
- **Report.** `band_report._roll_stack_block` (`:1933`), `_setup_check_block` (`:5031`),
  `_along_coil_block` (`:5999`), `_reels_block` (`:6214`), `_crown_block` (`:6334`),
  `_coil_temperature_block` (`:1535`), `_setup_path_report` (`:8923`).

### 0.2 What the prototypes showed (the numbers this brief pins)

**Item 1, the entry temperature from the coil's own cooling** [RM 1; committed along-coil worked
example, full profile; its coil inputs are ASSUMED in the example: coil 0.15 to 0.5 m, oil gap
0.5 µm, surface coefficient 8 W/m²K, surroundings 298.15 K]. Rises at the entered 313.15 K:
S1 14.77, S2 11.55, S3 17.11, F1 20.28, F2 26.06 K. Fraction of the excess left in the F1 coil
(30 µm): mean 0.933 after 1 h, 0.761 after 4 h, 0.508 after 10 h, 0.198 after 24 h; hottest
0.981, 0.827, 0.553, 0.215. The chain with the same wait before every pass after S1, each pass
entering at the coil mean of the pass before:

| Wait before each pass | F1 in / out (K) | F2 in (hottest) / out (K) | F2 against 75 / 80 / 90 °C |
|---|---|---|---|
| none entered (today) | 313.15 / 333.43 | 313.15 / 339.21 | in within, out within |
| 1 h | 348.24 / 368.52 | 363.79 (367.15) / 389.85 | in above, out above, above 90 °C |
| 4 h | 330.59 / 350.87 | 338.28 (341.75) / 364.34 | in within, out above, above 90 °C |
| 10 h | 313.26 / 333.54 | 316.13 (317.71) / 342.19 | within all |
| 24 h | 302.03 / 322.31 | 302.93 (303.35) / 328.99 | within all |

A single wait (F1 entered at 313.15 K, then a wait before F2): 1 h → F2 in 331.06 K (+17.91 K),
out 357.12 K; 4 h → 325.00 / 351.07 K; 24 h → 305.13 / 331.19 K. For F2 to leave at 80 °C the F1
coil must wait 3 h; to be back at the entered 313.15 K, 12.7 h. The leaving temperature moves by
exactly the entering one with the heat share entered [IA R2: +20 K in, +20.00 K out, force, film
and thickness rows unchanged].

**Item 2, flat rolls** [RM 2]: five committed results carry a roll stack with no camber entered
(along-coil, mill-data, recipe, set-up, forces); four of them have a set-up check with rows that
read the stack (thickness, flatness, bending range, roll kiss, edge tension; 4 or 5 passes each).
Size of 20 µm of camber on the radius [IA R4]: kiss −33 %, bending for a flat strip −37 %
(303 → 190 kN per chock), flatness row −41 %, thickness budget with the rolls touching +23 %.

**Item 3, two backup rolls** [RM 3, quick profile]: realistic-header example with marks once per
revolution of a 0.72 m roll (2691 mm at 10 and 13 m/s) and 0.75 m entered: today the pitch check
CONTRADICTS (mismatch 4.17 %) and `backup_roll_borne_marks` scores 3; with both rolls tested the
check SUPPORTS for the bottom roll (mismatch 0.00 %) and the score is 8; no other score moves;
the leading three are unchanged. Equal-compliance diameter against the mean: −0.104 % (750 / 720),
−0.058 % (750 / 727.5), −0.011 % (750 / 740), −0.296 % (750 / 700 mm). Marks 4.17 %, 3.09 %, 1.35 %,
7.14 % apart (tolerance 3 %).

**Item 7, the rolls the strip turns** [RM 7; F2 set tensions 1368 N entry, 907.2 N exit; ramp
0.5 m/s² exit, 0.3 m/s² entry; rolls and drag ASSUMED]: inertia term `J/R² · a` on the exit side
11.6 / 41.0 / 92.5 N (1.27 / 4.52 / 10.20 % of the set tension) for an aluminium shell, a steel
shell and a solid steel roll (J/R² 23.1, 82.0, 185 kg); gauge while the speed changes 0.184 /
0.653 / 1.474 % with the gap open (elasticity −0.1446), 0.126 / 0.447 / 1.009 % with the rolls
touching; on the entry side 6.9 / 24.6 / 55.5 N, gauge 0.022 / 0.077 / 0.174 %. Drag of 0.1 and
1.0 N m on a 250 mm roll: 0.80 and 8.00 N, 0.09 and 0.88 % of the exit tension at every speed.
For scale: the listing band with compensation 27.2 N (exit), 41.0 N (entry); the coil's own
inertia error of the rewind without compensation −1106.6 N at the start of the ramp (stored
result). The tube formula `J = m (R² + (R − t)²)/2` gives 82.0 kg for a 250 mm steel tube with a
10 mm wall (88.8 kg).

**Item 8, header and full-length model** [RM 8, quick profile, route F1 and F2]. Flow factors of
the 28-nozzle header fed at one end: far nozzle 6.8 % below in pressure → flow 1.0262 at nozzle 1,
0.9907 at nozzle 28 (−3.46 % first to last); 20 % → −10.56 %; 36 % → −20.00 %. Results:

| Run | Growth near / far edge (µm) | Bending for flat, pointwise (kN/chock) | Tilt for a level strip (µm), pointwise / kernel | Time (s) |
|---|---|---|---|---|
| base | 7.908 / 7.908 | 303.2 | — (half model) | 25.9 |
| fed at one end, 6.8 %, half model | 7.793 / 7.978 | 302.6 | — | 26.2 |
| the same, full-length model | 7.793 / 7.978 | 302.6 | 0.927 / 0.929; kiss near 270.2, far 269.4 kN | 32.1 |
| fed at one end, 36 %, full-length model | 7.197 / 8.409 | 300.0 | 6.366 / 6.384; kiss 272.0 / 266.0 kN | 30.8 |
| strip 10 mm off centre | 8.033 / 8.032 | not computed (FULL_LENGTH_ONLY) | 6.399 / 6.505; kiss 287.3 / 250.0 kN | 21.4 |

Off centre, the F2 rows bending range, roll kiss, flatness and edge tension read the issue-65
reason; the thickness row reads 5.01 % (gap open only) against 5.26 % / 3.07 % in the base, with
"the other response is not available" and no reason. The healthy growth of every committed result
is symmetric about the strip centre to below 1e-18 m (planner's read of the stored results).

**Item 11, packing** [RM 11]: φ = h/(h + g): 0.9836 (30 µm, 0.5 µm gap), 0.9730 (18 µm),
0.9474 (9 µm), 0.9231 (6 µm). F2 of the along-coil example (entry coil 0.5 m on 0.15 m, solid mass
2315.7 kg at 2700 kg/m³): φ 0.9836 (gap at the 30 µm entry gauge) → exit strip 39 055 m (−1.64 %),
coil time 4029 s (−1.59 %); φ 0.98 (a weighed coil 2 % lighter, assumed) → −2.00 % and −1.94 %;
the timeline with R' = √(r² + φ(R² − r²)) reproduces the committed solid timeline to 0 s. The
tool's entrained-air film at winding is 19.4 to 64.7 µm (an upper bound before the laps press the
air out): useless as a packing estimate.

**Item 13, a start after a standstill** [RM 13, quick profile, F2 pointwise, friction held]. Ends
today [IA R0, R9]: cold start 354.7 kN per chock at a crown of 0 µm; warm start 303.2 kN at
5.304 µm. From the steady state, a standstill with no bite heat:

| Standstill | Coolant | Crown at the head (µm) | Bending for flat at the head (kN/chock) |
|---|---|---|---|
| 5 min | off | 5.040 | 306.7 |
| 15 min | off | 4.263 | 315.4 |
| 60 min | off | 1.695 | 340.5 |
| 240 min | off | 0.028 | 354.5 |
| 15 min | on | 0.351 | 351.5 |
| 60 min | on | 0.000 | 354.7 |

With the coolant on, a quarter of an hour is already close to a cold start; with it off, an hour
is two thirds of the way. Whether the sprays run during a stop therefore decides the answer and is
an input with no default (H7).

### 0.3 What the committed results carry

- No committed case enters a wait, a roll set, an idle roll, a packing factor or lap gap for the
  timeline, a standstill, a header feed or an off-centre strip; all cambers are null
  (five results with a roll stack); every header is symmetric (equal 52 mm pitch, no layout, no
  rows). Hence packages 3 to 9 change no committed result; package 2 adds keys to five.
- `setup_check.along_coil` is entered in the along-coil and recipe worked examples (F2 only,
  `roll_start` 'cold').
- `width_model.coil_thermal` is entered in the along-coil, set-up, forces and recipe examples
  (interlayer gap 0.5 µm of oil); package 3 does not read it for the timeline (O5).

### 0.4 Not verified

- No full set-up run of a five-pass route with the full-length model on every state was made; the
  cost per state is from the two-state route [RM 8]. Package 7 measures it on the five-pass route.
- The along-coil block with the standstill was run through a patched `transient_job` in a spawned
  process with one route worker; the pool path (`run_jobs` with several workers) was not run.
- No source for the pressure profile of a foil-mill header was read in full (N).
- The chain of package 6 was computed from stored results, not through the engine; the claim that
  the exit temperature shifts by the entry temperature is IA R2's (one run) and the code of
  `bite_tribology.pass_heating` (the rise does not read the entry temperature); package 6 tests it.

---

## N. Numbers and forms: what may enter the tool, and how

"Default": used when nothing is entered, with source and range shown. "Reference": shown beside,
never used. "Form": an equation the tool computes with, from the user's inputs. "Rule": the
tool's own choice, tagged.

| Item | Source, read level | Judgement | Reason |
|---|---|---|---|
| Tension difference across a roll the strip turns, `ΔT = (J/R²) a + M_drag/R` | ID-SHE07 EX eq. 13; ID-LYN17 EX eq. 5 (inertia); ID-DOB97 AB (drag); ID-WAL AB (new: Walker, "Practical application of idler roller performance measurements and models", Int. Conf. on Web Handling, https://shareok.org/handle/11244/321866, search summary only) with ID-WALT VP (new: the same author's trade article "The spin on idler roller testing", https://www.pffc-online.com/web-handling/6239-spin-idler-roller-0608, search summary only): drag torque from a spin-down test, `M = J × deceleration` | **form**, the user's roll data | the textbook balance of a roll; the sources are web handling in general, not foil mills (said) |
| Roll inertia: thin shell `J = m R²`, solid `J = m R²/2`, tube `J = m (R² + (R − t)²)/2` | [derived in SPEC30] (rigid-body moments) | **form** | elementary |
| Bearing drag torque | none published for a foil-mill roll | **input only, no default**; without it the drag term is left out and said so | IA Part 5 |
| Nozzle flow ∝ √p | SN8 VP; SN5 VP (in `spray-nozzles.md`, confirmed on the tables to 0.5 %) | **form** | the repository's own reading |
| Pressure along a header fed at one end: `p(ξ) = p_feed − Δp (1 − (1 − ξ)³)` | [derived in SPEC30] from the friction term of the manifold momentum equation `(1/ρ) dP/dX + f/(2D) W² + (2 − β²) d(W²)/dX = 0` [ID-MAN EX: the encyclopedia article "Flow distribution in manifolds", https://en.wikipedia.org/wiki/Flow_distribution_in_manifolds, read as an extract; it cites McNown 1954, Acrivos et al. 1959, Wang 2008 to 2011, none read], flow falling linearly along the header, momentum term left out | **form**, with the entered Δp; the shape between the two ends is `[D, SPEC30: analyst choice]` | the momentum term can raise the pressure along a dividing header (the article; Bajura's paper says so, not read: its PDF refused access); so the tool never computes Δp, it takes the fall the user measured or the header maker gives |
| A bar fed from one end loses 6.8 % at the far nozzle | ID-BJ VP (one worked example of a spray-bar guide) | **reference** in the help text only | one guide's example, not a mill |
| Packing factor from a lap gap `φ = h/(h + g)`; from a weighed coil `φ = m / (ρ π (R² − r²) b)` | [derived in SPEC30]; ρ 2700 kg/m³ is the tool's value from memory (`strip_buckling.ALUMINIUM_DENSITY_KG_M3`, flag `COIL_MASS_DENSITY_FROM_MEMORY`) | **form**, entered gap or mass | no packing factor or lap gap of foil coils was found (IA Part 7) |
| Coil cooling between passes | the tool's own model (`wound_roll.coil_cooling`, `[D, classical]`, L-COIL-17 area) | **model**, unvalidated (`UNVALIDATED_COIL_COOLING_ESTIMATE`) | the coil inputs are the user's (H7) |
| ≥ 10 h natural cooling before the final pass; ≤ 75 °C entering, ≤ 80 °C leaving, above 90 °C elongation decays | PT-T1 EX, PT-T2 EX (battery foil) | **published limits** as the tool already carries them; the 10 h as a **reference** sentence | patents' claims (`process-temperatures.md`) |
| Published work-roll crowns: 40 to 90 µm by pass, basis not stated; 40 then 60 (battery foil, unit printed as per mille); 90 and 120 µm on the diameter | RG1 FT, RG2 VP, RG3 VP (`roll-grinding.md`) | **reference** beside the "flat rolls" mark; **never a fill-in** (O2) | the basis (diameter or radius) is not stated: a factor of two on a quantity that moves bending by 37 % per 20 µm |
| Work-roll pair matched to ≤ 0.05 mm; profile error ≤ 6 µm | RG5 EX | **rule** (mark a pair further apart); reference | one patent, a cold mill |
| Coils to settle after a roll change or long stop: 5 to 10 | P4-US121 EX | **reference** sentence on the standstill start | a patent's statement |

---

## Package 1 — The register: thirteen idealisations not yet listed, and area 2.17 (small)

**Header:** documents and one test glob. No result, no app.

**Source.** IA Part 4 (the 13 rows marked "no"), IA Part 1, this brief.

**Build.** In `docs/limitations.md` a new area **2.17 "The machine as it is"** after 2.16, with
the six-column table of the register (`id | what the tool assumes or cannot do | what it means for
a reader | how the result shows it | what would lift it | kind`), rows `L-MACH-01` to `L-MACH-13`
for the thirteen, in the order of IA Part 4. Each row names the code place, the size from the
audit with its tag, and what would lift it; a row that this brief lifts in part says "SPEC30
package n" in its last-but-one column and is reworded by that package when it is built. Texts
(the coder may shorten; the facts and tags stay):

| id | assumes (short) | size and tag | lifted by |
|---|---|---|---|
| L-MACH-01 | both backup rolls have one diameter in the mark rules and the frequency catalogue (`band_diagnosis._h_roll`, `_mill`; `kinematics.backup_roll_diameter_m`) | two rolls 3 % apart cannot both pass the 3 % rule; a 0.72 m roll with 0.75 m entered: score 3 instead of 8 [IA R16; RM 3] | package 9 |
| L-MACH-02 | the work rolls, backup rolls and housing do not grow as a whole at a held screw; only the thermal camber's shape reaches the stack (`coil_crown`, `band_roll_stack`) | gauge 0.4 % per 3 K of the work rolls, up to 3 % with the backup rolls `[computed, IA R0a]` | not in this brief (IA item 5) |
| L-MACH-03 | one constant mill modulus: no change with strip width, no curve at low load (`chatter.py`, two springs) | foil thickness budget < 1 %; chatter speed −13 % for −30 % `[by run, IA R1, R17]` | not in this brief (IA item 12) |
| L-MACH-04 | no friction or hysteresis in chocks, liners and cylinders: the sensed force is the roll-gap force | gauge 0.3 to 2.2 % for 1 to 5 % of the force [ID-FAP84 EX; IA R0b] | not in this brief (IA item 6) |
| L-MACH-05 | work rolls exactly over the backup rolls; no chock clearance; vertical motion only (`chatter.py`) | not quantified; offsets ≥ 1 mm and clearances 0.5 to 2.4 mm on steel mills [ID-FAN16 EX; ID-USS07 EX] | not in this brief (IA item 15) |
| L-MACH-06 | the roll gap is alike top and bottom: one radius, one speed, one friction, one torque | a matched pair 0.0185 % apart in speed `[computed, IA check 6]`; rest not quantified | recorded and marked by package 9; not modelled |
| L-MACH-07 | the bending force at the roll is the force entered (no hysteresis between pressure and force) | 1 to 19 I-units for 2 to 5 % [ID-BND12 EX; IA R0d] | not in this brief (IA item 6) |
| L-MACH-08 | every nozzle of a header sees the same pressure; a header fed from one end is not represented unless every nozzle's flow is entered | 6.8 % pressure at the far nozzle in one guide's example [ID-BJ VP]; 0.93 µm of tilt for a level strip at that fall [RM 8] | package 7 |
| L-MACH-09 | one oil viscosity: no ageing, no tramp oil | force at the unfitted friction-law end +25 % for +20 % viscosity `[by run, IA R8]` | not in this brief (IA item 4) |
| L-MACH-10 | the set-up table reads only the symmetric half roll model; a tilt, wedge or one-sided header does not reach it; an off-centre strip empties six row classes | 3.7 to 6.4 µm of tilt unseen `[by run, IA R5, R6; RM 8]` | packages 7, 8 (in part) |
| L-MACH-11 | the strip width is exact and constant; the edges are perfect | not quantified | not in this brief |
| L-MACH-12 | tension at the roll gap is the set tension: no roll the strip turns between reel and roll gap | 1.3 to 10 % of the exit tension in a 0.5 m/s² ramp `[computed, IA check 1; RM 7]` | package 4 |
| L-MACH-13 | the surroundings act only on the wound coil: no hall temperature on the housing, no floor vibration | not quantified; not found for a foil mill | not in this brief |

Also: `docs/limitations.md` section 1 gains one line "Area 2.17 lists where the tool takes the
machine as regular, symmetric, new or steady (SPEC30)"; `docs/research/band-screening-2026-11/README.md`
gains a line pointing the idealisations note at area 2.17; `tests/test_setup_check.py`
`test_verify_helper_lists_every_module` extends its glob to `test_real_*.py`;
`verify_tests.sh` gains an empty group 8 "SPEC30" (filled by later packages).

**Must not change.** Any code, result, report; any existing register id.

**Acceptance.** `python3 -m physicroll.limitations --check docs/limitations.md` exits 0;
`tests/test_limitations_register.py` and `tests/test_setup_check.py` (the helper test) pass; a
reviewer reads the 13 rows against IA Part 4.

**Size:** 60 to 120 lines of documents.

---

## Package 2 — Results made with flat rolls say so; published crowns as a reference (small)

**Header:** additive keys in five committed results; one inserted sentence per affected report.

**Source.** IA item 2; RG1, RG2, RG3 (N).

### Build

| New or changed | Module, function | What |
|---|---|---|
| `FLAT_ROLLS_SENTENCE`, `PUBLISHED_CROWNS` | `band_roll_stack.py` (constants beside `CAMBER_FORMS`) | the sentence "Made with flat rolls: no ground camber is entered for the work rolls or the backup rolls, so the rolls are taken as ground flat. A ground camber moves the bending for a flat strip, the roll kiss and the flatness much more than most other inputs (20 µm on the radius: bending −37 % in one worked example); enter the camber from the grinding card." and the reference record: "Published work-roll crowns (basis, diameter or radius, not stated): 40 to 90 µm by pass, 80 to 90 µm on finishing passes [RG1 FT]; 40 then 60 for a battery-foil route [RG2 VP, unit printed as per mille]; 90 and 120 µm on the diameter on a 1600 mm face [RG3 VP]. Read on the diameter, 20 to 45 µm on the radius. A reference, not your rolls." |
| `ground_camber` | `band_roll_stack.section` (`:1276`, in `cambers`) | added key `cambers.ground_camber = {'entered': bool, 'which': [...], 'sentence': FLAT_ROLLS_SENTENCE or None, 'published_crowns': PUBLISHED_CROWNS}` — `entered` false when both cambers are null; `which` names the cambers entered; a camber entered for one roll only: `entered` true, and the sentence "The backup rolls (or the work rolls) are taken as ground flat" |
| flag | `band_roll_stack.section` | `ROLL_STACK_FLAT_ROLLS_NO_CAMBER_ENTERED` appended to the roll-stack flags only when no camber is entered (an added list element at the END of `width.roll_stack.flags`: `flags` is `sorted(set(...))`, so the coder confirms with `verify_additive.py` that the list grows and its old elements keep their order; if the sorted position breaks the order, keep the flag out of `flags` and in `ground_camber` only, and say so) |
| `camber_basis` | `setup_check._fill_bending`, `_fill_kiss`, `_flatness_values` / `_fill_flatness`, `_fill_edge`, `_fill_profile`, and `_fill_thickness` (on its "rolls touching" estimate only) | added key `camber_basis = {'entered': False, 'sentence': short form "made with flat rolls (no ground camber entered)"}` on each row that read the roll stack, only when no camber is entered |
| along the coil | `coil_crown.pass_crown` (`:577`) | added key `ground_camber` on the crown block, the same record |
| report | `band_report._roll_stack_block` (`:1933`) and `_setup_check_block` (`:5031`) | one inserted sentence (FLAT_ROLLS_SENTENCE) after the roll-stack heading, and one in the notes of the set-up table, only when `entered` is false |

The mark is information: it changes no number, status, margin or score.

### What a committed result changes (exact)

Added keys `width.roll_stack.cambers.ground_camber` (along-coil, mill-data, recipe, set-up,
forces); `camber_basis` on the thickness, flatness, bending-range, roll-kiss and edge-tension rows
of every pass of the set-up checks (along-coil, recipe, set-up, forces); `ground_camber` on the
crown block of F2 (along-coil, recipe); possibly one grown flag list (above). Reports: one sentence
in each of the five reports' roll-stack parts and one in the four set-up tables' notes; nothing
else.

### Must not change

Every number and status; the cause path (the roll stack feeds no evidence:
`band_roll_stack.USED_BY_THE_EVIDENCE`); results without a roll stack (six).

### Tests (`tests/test_real_flat_rolls.py`, new, under 10 s, from the committed results and a
two-pass fixture through `band_roll_stack.section` only)

- Before: the five results have no `ground_camber` (fails before, passes after).
- The mark in each of the five, with `entered` false and the sentence; absent from the six
  results without a roll stack.
- A case with `work_roll_ground_camber = {'form': 'parabolic', 'radius_amplitude_m': 20e-6}`:
  `entered` true, `which` == ['work_roll_ground_camber'], the backup-flat sentence; no
  `camber_basis` on the rows.
- `verify_additive.py -v`: added keys only (and the one grown list if kept), hypotheses same.

**Documentation.** `L-SHAPE-23` amended ("flat when not entered; the result says so and shows the
published crowns as a reference"); `L-MACH` none (IA row 2 was listed); register part 3 (outcomes
that depend on an unmeasured input): the camber. Guide `docs/band-diagnosis.md` roll-stack section:
the mark and the reference.

**Size:** 150 to 250 lines.

---

## Package 3 — A coil that is not solid: packing factor or lap gap (small)

**Header:** additive input, kept only when entered (R3). Without it every number is unchanged.

**Source.** IA item 11, IA check 5; [RM 11].

### Input (`setup_check.along_coil.packing`, optional; null or absent = solid, as today)

One of three forms, never two:

| Key | Unit, range | Meaning |
|---|---|---|
| `packing_factor` | fraction, (0.5, 1] | metal volume over coil volume, the same for every pass |
| `lap_gap_m` | m, (0, 1e-5] | the gap between laps; φ = h/(h + g) at the gauge the coil is wound at (so a coil of a later pass, thinner, packs less) |
| `weighed_coil` = `{'mass_kg', 'outer_diameter_m', 'inner_diameter_m'}` | kg > 0; m > 0, outer > inner | a coil weighed on the scale (the first pass's entry coil): φ = m / (ρ π (R² − r²) b), ρ 2700 kg/m³ (the tool's value, `strip_buckling.ALUMINIUM_DENSITY_KG_M3`, flag `COIL_MASS_DENSITY_FROM_MEMORY`), b the case width; φ above 1 is refused ("the coil weighs more than a solid coil of these sizes: check the mass, the diameters and the width"), below 0.5 refused as not credible |

and `provenance` (text, required in the object). `coil_course.KEYS` gains `packing` (strict keys,
validated in `coil_course.validate`); the validated case carries it only when entered.

### Engine

- `coil_course.packing_factor(packing, h)` (new): φ for a coil wound at gauge `h`, with its basis
  words.
- `coil_course.timeline` (`:349`): `L_in = φ_in π (R_u² − r_u²)/H` with φ_in at the entry gauge H;
  `r_entry(xo) = sqrt(R_u² − h xo/(φ_in π))`; `r_exit(xo) = sqrt(r_c² + h xo/(φ_out π))` with
  φ_out at the exit gauge h; the heel `2 π N (r_u + N H/(2 φ_in))` (the wraps take φ too:
  `[D, SPEC30: analyst choice]`: the heel's radius grows by H/φ a wrap); the slow-down trigger
  `R_trigger = sqrt(r_u² + H L_rem/(φ_in π))`. With `packing` absent every expression is today's
  (φ = 1 is not multiplied in: the code path without packing is unchanged, bit for bit).
- `coil_course._next_radius` (`:594`): the next pass's entry coil by mass with φ of each coil.
- `reel_budget.reel_inertia_reel_shaft_kg_m2` and `coil_inertia_reel_shaft_kg_m2`: an optional
  `packing_factor` argument (default None = today's expression) multiplies the coil term
  `0.5 π ρ b (R⁴ − r⁴)`; `reel` passes φ of the coil on that reel (entry: φ_in; exit: φ_out).
  `recipe_record.quick_stop` the same.
- `mill_limits` exit coil mass (`:564`): multiplied by φ_out when `packing` is entered (added key
  `packing_factor` on the coil row).
- Output: `setup_check.along_coil.passes.<label>.timeline.coil` gains `packing = {'entry': φ_in,
  'exit': φ_out, 'basis', 'provenance'}` and `solid_exit_length_m` (the length a solid coil would
  give) when entered; the block's `LIMITATIONS` sentence "no packing factor" is replaced in the
  output by "packing as you entered it: …" only when entered (the constant keeps its text for the
  results without it).
- The coil cooling section is not changed: it has its own lap gap
  (`width_model.coil_thermal.interlayer_gap_m`). When both `packing.lap_gap_m` and the coil
  cooling gap are entered and differ, the case is refused naming both keys (R5). When only the
  cooling gap is entered, the timeline stays solid and the timeline's basis says "a lap gap is
  entered for the coil cooling (0.5 µm) but not for the coil lengths: enter it under
  setup_check.along_coil.packing to use it" (O5).

### Tests (`tests/test_real_packing.py`, new, under 10 s, no `diagnose`)

- Pins [RM 11]: the along-coil F2 timeline with `lap_gap_m` 0.5e-6 → exit strip 39 055 m
  (−1.64 %) and coil time 4029 s (to 1 s); `packing_factor` 0.98 → 38 912 m and 4015 s; φ at 30,
  18, 9, 6 µm with a 0.5 µm gap 0.9836, 0.9730, 0.9474, 0.9231 (to 1e-4).
- Without `packing`: `timeline` equals the committed timeline of the along-coil and recipe results
  exactly (fails if the code path multiplies by 1.0 in a different order).
- `weighed_coil` of 2269.4 kg on 1.0 / 0.30 m, width 1.2 m → φ 0.98 (to 1e-4); 2400 kg refused.
- The reel inertia with φ is φ times the coil term; the exit coil mass row carries φ.
- The two-gap rule refuses with both key names.
- `verify_additive.py -v`: no change (regenerate the along-coil and recipe results: identical).

**Documentation.** `L-COIL-RUN-02`, `-05` amended (packing as entered; ρ from memory); `L-COIL-RUN`
new row `L-COIL-RUN-08` (packing: forms, heel choice, the two-gap rule); register part 4: the heel
choice. Guide `docs/band-diagnosis.md` along-coil section.

**Size:** 250 to 350 lines.

---

## Package 4 — The rolls the strip turns, in the reel budget (small)

**Header:** additive input, kept only when entered. No committed result changes.

**Source.** IA item 7, IA check 1, IA check 2; N (ID-SHE07, ID-LYN17, ID-DOB97, ID-WAL, ID-WALT); [RM 7].

### Input (`setup_check.along_coil.idle_rolls`, optional list; empty or absent = none, as today)

Each entry:

| Key | Unit, range | Meaning; when missing |
|---|---|---|
| `name` | text | e.g. "deflector roll", "flatness roll", "ironing roll"; required |
| `side` | 'entry' or 'exit' | entry: between the unwind and the roll gap; exit: between the roll gap and the rewind; required |
| `diameter_m` | m, (0, 2] | required |
| `inertia_kg_m2` | kg m², > 0 | the roll's inertia about its axis (from the roll drawing or maker); or else |
| `mass_kg` + `form` | kg > 0; 'solid', 'thin_shell', 'tube' | J from the forms of N; 'tube' needs `wall_m` (m, (0, R)); one of `inertia_kg_m2` or `mass_kg` + `form` is required |
| `drag_torque_n_m` | N m, ≥ 0, optional | bearing and seal drag, from a spin-down test (J × deceleration) or the bearing maker; null: the drag term is left out and the result says so |
| `provenance` | text, on the list object | required |

The help says which rolls to list: "every roll the strip wraps between the roll gap and the place
where the tension is made or measured: with the tension made by the reel's torque, every roll
between the reel and the roll gap; with a tension-measuring roll, only the rolls between that roll
and the roll gap". The deflector diameters of `kinematics.deflector_roll_diameters_m` (for the mark
rules) are not read here; the help says so.

### Engine (`physicroll/reel_budget.py`)

- `idle_roll_terms(rolls, side, a_side)` (new): per roll `{'name', 'j_over_r2_kg', 'inertia_term_n'
  = J/R² · a_side, 'drag_term_n' = M_drag/R or None, 'basis'}`, and their sums.
- In `reel` (`:303`), per point of a phase with tension: an added key `idle_rolls` with the terms of
  that side and the tension at the roll gap: exit side `F_gap = F_x − Σ(J/R² a) − Σ(M/R)`; entry side
  `F_gap = F_e + Σ(J/R² a h/H) + Σ(M/R)` (signs: `a` > 0 speeding up; the drag always opposes the
  strip's motion, so it lowers the exit tension at the roll gap and raises the entry one), with
  `share_of_set_tension`. In the ramps `idle_rolls.gauge_error`: `dh/h = e_s dF/F` per gauge
  response with the set-up check's elasticities (the existing C6 rule of the block: not added to
  the thickness budget, no gauge control credited), and the sum with the coil's own inertia error
  of each estimate beside it (both shown, the sum of magnitudes too).
- Steady run: the drag term alone, as a share of the set tension, with the sentence "a steady
  offset of the tension at the roll gap from the tension the reel makes; a tension control that
  measures the tension at a roll after these rolls removes it".
- `recipe_record.quick_stop` (`:1512`): the inertia terms at its stop rate, added key on its reel
  rows.
- The reel's own torque is unchanged (the rolls are turned by the strip, not the reel); the
  block's `LIMITATIONS` first sentence keeps "no bridle, no span dynamics, no torque ripple" and,
  in the output only when rolls are entered, drops "and no roll the strip turns".
- Words: "The rolls the strip turns between the reel and the roll gap: in the ramp up the exit
  strip at the roll gap carries 41.0 N less than the rewind makes (4.5 % of the set tension),
  0.65 % of the gauge with the gap open; a screening estimate from the roll data you entered."

### Tests (`tests/test_real_idle_rolls.py`, new, under 15 s, from the committed along-coil result's
timeline and a fixture case through `reel_budget.reel` only)

- Pins [RM 7]: exit side, a = 0.5 m/s², J/R² 82.0 kg → 41.0 N, 4.52 % of 907.2 N, gauge 0.653 %
  (gap open) and 0.447 % (rolls touching); entry side 24.6 N, 1.80 % of 1368 N; drag 1.0 N m on
  a 250 mm roll → 8.00 N; tube 250 mm, wall 10 mm, 88.8 kg → J/R² 82.0 kg (to 0.1).
- Signs: speeding up lowers the exit and raises the entry tension at the roll gap; slowing down
  reverses the inertia term and not the drag term.
- Without `idle_rolls`: the reel block equals the committed one exactly.
- Validation messages: both inertia forms given; neither; tube without wall; wall ≥ radius.

**Documentation.** `L-COIL-RUN-05` amended; `L-MACH-12` reworded ("lifted in part: the rolls
entered; a tension measured at a roll and a tension controller are not modelled"); guide
along-coil section (reels).

**Size:** 200 to 300 lines.

---

## Package 5 — A coil after a standstill of N minutes (small)

**Header:** additive input, kept only when entered. No committed result changes.

**Source.** IA item 13; P4-US121 EX (reference); [RM 13].

### Input (`setup_check.along_coil`, three changes)

- `roll_start` accepts a third value `'after_standstill'` (`coil_course.ROLL_STARTS`).
- `standstill_s` (s, [60, 604800]: one minute to a week): how long the mill stood with no strip
  before this coil, the rolls having been at their steady run temperature before it. Required with
  `'after_standstill'`, refused otherwise.
- `coolant_during_standstill` ('on' or 'off'): whether the sprays ran during the standstill.
  Required with `'after_standstill'` (no default: it decides the answer, [RM 13]; H7), refused
  otherwise.

`coil_course.KEYS` gains both keys; the validated case carries them only when entered (R3).
The name avoids `setup_check.recipe.stop_time_s` (the quick-stop time of the recipe record).

### Engine (`physicroll/coil_crown.py`)

- `transient_job` (`:235`): with `'after_standstill'`, start from the steady state at run heat (as
  'steady'), simulate one segment of `standstill_s` with bite heat 0 and the healthy header at
  levels 1 (coolant on) or 0 (coolant off: only the header's background coefficient cools the
  roll), then the coil's segments from that state (`roll_thermal.simulate(initial=<the standstill
  result>)`). The 'cold' and 'steady' paths are today's code, unchanged.
- Added keys of the job and of the crown block: `standstill = {'duration_s', 'coolant',
  'crown_at_end_of_standstill_m', 'basis'}`.
- `START_WORDS['after_standstill']`: "From rolls that stood {N} min with the coolant {on|off} after
  running warm". Basis sentence: "The roll cools in the standstill with no bite heat; with the
  coolant off only the header's background coefficient (`background_htc_w_m2k`) cools it, toward
  the coolant temperature (the roll model has no separate air temperature) `[D, SPEC30: analyst
  choice]`; published: rolls need 5 to 10 coils to settle after a roll change or a long stop
  [P4-US121 EX], a reference."
- `recipe_record`'s second roll start (`recipe.roll_starts` 'both') stays cold and steady; with
  'after_standstill' entered its words say "the start you entered, and the other end" (the record
  reruns 'cold' when the entered start is not 'cold').
- Cost: one more transient segment; measured in the package (the prototype runs took 22.8 to
  27.2 s against about 24 s for the plain runs, three at a time [RM 13]).

### Tests (`tests/test_real_standstill.py`, new, under 50 s: one lean run of the along-coil fixture
cut to F2, crown part only, with `per_pass_workers` 1)

- Pins [RM 13] (quick profile, pointwise, friction held, F2 head of the coil): 15 min with the
  coolant off → crown 4.263 µm, bending for flat 315.4 kN per chock; 60 min off → 1.695 µm,
  340.5 kN; 15 min on → 0.351 µm, 351.5 kN (to 0.5 %). Pick the two cheapest if the module runs
  above 50 s.
- 'cold' and 'steady' unchanged against the committed along-coil result (crown rows equal).
- Validation: `standstill_s` without 'after_standstill'; 'after_standstill' without either key.
- `verify_additive.py -v`: no change.

**Documentation.** `L-COIL-RUN-06` amended (three starts; the standstill's cooling; the sink at the
coolant temperature); register part 4: the sink choice. Guide along-coil section.

**Size:** 200 to 300 lines.

---

## Package 6 — Wait times between passes: the next pass reads the tool's own coil cooling (medium)

**Header:** additive input on the set-up path, kept only when entered. No committed result
changes. The cause path is untouched (it has no route chain).

**Source.** IA item 1, IA R0e, IA R2; PT-T1, PT-T2 (process-temperatures note); [RM 1].

### Design choices (with the open points)

- **Where the wait lives** (O3): in the set-up check, as `setup_check.between_passes`, keyed by
  route label, not on the schedule row. The predecessor of a pass is defined by the route
  (`setup_check.route`), which exists only on the set-up path; a schedule-row field would also
  show on the cause path's route editor and do nothing there.
- **Which model** (O4): the tool's own coil cooling (`wound_roll.coil_cooling`, exactly as
  `band_width.coil_temperature_section` forms it), for the coil wound at the exit of the pass
  before, at that pass's exit gauge, with the case's coil radii (`width_model.coil`: the same coil
  for every pass, L-SET-05) and the case width, after the entered wait. The next pass enters at
  the coil **mean** (used); the **hottest** point and the **outer surface** (the first metal to
  enter) are shown beside as estimates (O4).
- **First pass, and a pass with no wait entered**: the entered
  `tribology.strip_entry_temperature_k`, as today. The entered value is from now on described as
  "the temperature of the coil entering the first pass of the route, and every pass with no wait
  entered".
- **How the pass's temperatures follow** (O6): the strip temperature rise of a pass does not read
  its entry temperature when the heat share is entered (`bite_tribology.pass_heating`; IA R2), so
  every strip temperature of the pass shifts by `offset = chained entry − entered entry`. The chain
  is built from the main result's per-pass heating rows (`process.heating.schedule`, made at the
  entered value): `T_in(n) = T_a + θ_mean(prev, wait) (T_out(prev) − T_a)`,
  `T_out(n) = T_in(n) + rise(n)`. Exact unless `tribology.use_computed_heat_partition` is true or
  `hardening.rate_temperature.use_rate_temperature` is true (both read the entry temperature);
  then the block says "approximate: the rise is taken at the entered entry temperature" and flags
  `ENTRY_TEMPERATURE_CHAIN_APPROXIMATE`. No pass is solved again.
- **The 353.15 K statement and every reader** (section 0.1 list): the engine's `process.heating`,
  `thermal_check` and the coil section of the main result stay at the entered value (they are the
  case's own computation, also on the cause path). On the set-up path, with waits entered, every
  set-up output that shows a strip or coil temperature of a route pass reads the chained values:
  the `fire` row (value and margin against the entered flash point, via `margin_of`), the speed
  states' `strip_exit_temperature_k` (added key `strip_exit_temperature_with_waits_k` per state),
  `setup_check.closest_temperature` (it reads the rows), and the new comparisons below. The
  recipe's proposed passes keep the entered value; its record says "the proposal takes every pass
  at the entered entry temperature; the waits apply to your route" (O12).
- **Published limits** (battery collector products, `bp.THERMAL_COLLECTOR_PRODUCTS`, the existing
  `battery_coil_limits_apply` rule of `thermal_check`): on the final checked pass, the coil
  entering (mean and hottest) against ≤ 75 °C [PT-T1 EX], the strip leaving against ≤ 80 °C
  [PT-T1, PT-T2 EX] and the 90 °C elongation statement, through `bp.exceeds_published_maximum`;
  with the reference sentence "published practice: at least 10 h of natural cooling before the
  final pass [PT-T1 EX]". Only with waits entered (departure 6).
- **Missing inputs**: waits entered without `width_model.coil_thermal` or `width_model.coil` →
  the block reads `NOT_COMPUTED_NEEDS_INPUT` with the plain names ("the coil cooling inputs: the
  surface coefficient, the surroundings, the strip conductivity and the gap between the laps";
  "the coil radii"), and every pass enters at the entered value as today. A pass before whose
  heating row is rejected: the chain stops there, later passes enter at the entered value, with
  the reason.

### Input (`setup_check.between_passes`, optional; null or absent = today)

```
{"wait_before_s": {"<route label>": <seconds>, ...},   # [0, 1e7]; 0 = straight on
 "provenance": "<text>"}
```

Labels must be passes of the route and not its first pass (refused otherwise, naming the label).
`setup_check.KEYS` gains `between_passes`; validated in `setup_check.validate` (`:176`); written to
the validated case only when entered (R3).

### Engine

- `physicroll/between_passes.py` (new, standard library only): `validate(v, route_labels)`,
  `chain(case, result, route_passes)` → the block below; `cooling_fraction(case, h, wait_s)` (the
  coil-cooling call of `coil_temperature_section`, refactored there into a shared helper
  `band_width.coil_cooling_fractions(case, h, times_s)` that `coil_temperature_section` also uses:
  the refactor must leave the coil section of every committed result byte-identical).
- `setup_check.section` (`:3714`): when `between_passes` is entered, form the block before the rows
  (`setup_check.between_passes`) and give the row fillers the per-pass offset through `ctx`
  (`ctx.temperature_offset_k[label]`); `_fill_fire` adds the offset to the value it reads and
  recomputes the margin; `SUB_STATE_FROM_THE_CASE` and `SUB_STATE_SENTENCE` gain, in the output
  only with waits, "the strip entry temperature: the entered value for the first pass and passes
  with no wait, else the chained value (Between the passes)".
- `coil_states`: the speed states' added key (above), from `ctx`.
- The block `setup_check.between_passes`: `status` ('COMPUTED', 'NOT_COMPUTED_NEEDS_INPUT',
  'FAILED'), `statement` (R11), `basis` (the formulas, the coil inputs used with their sources,
  "the coil cooling is the tool's own unvalidated estimate (UNVALIDATED_COIL_COOLING_ESTIMATE)"),
  `passes`: per route pass `{'label', 'pass_name', 'wait_s' (or None), 'entry_temperature_k'
  (mean), 'entry_temperature_hottest_k', 'entry_temperature_outer_surface_k', 'entered_entry_k',
  'offset_k', 'exit_temperature_k', 'fraction_left' (mean, hottest), 'source' ('entered' |
  'chain'), 'reason'}`, `limits` (the published comparisons above), `flags`, `sentences`
  (e.g. "F2 enters at 65.1 °C after 4 h (hottest point 68.6 °C) and leaves at 91.2 °C: above the
  published 80 °C leaving the final pass and above 90 °C, where elongation decays").
- Report: `band_report._setup_check_block` gains a short part "Between the passes" (a table of the
  passes with wait, entry and exit temperature, and the limit lines) only when waits are entered.

### Tests (`tests/test_real_between_passes.py`, new, under 50 s: the chain from the committed
along-coil result's heating rows, no new solve; one lean run of a two-pass fixture for the row
wiring)

- Pins [RM 1] (to 0.01 K): waits of 4 h before every pass after S1 → F1 330.59 in / 350.87 out,
  F2 338.28 (hottest 341.75) / 364.34; waits of 10 h → F2 316.13 / 342.19; a single 1 h wait
  before F2 → 331.06 / 357.12; fractions of the F1 coil 0.933 (1 h), 0.761 (4 h), 0.508 (10 h).
- Limits on a battery product: 4 h → F2 entering within 75 °C (65.13 °C), leaving above 80 °C and
  above 90 °C; 10 h → within all.
- Exactness: the fixture's F2 with its entry temperature entered at the chained value gives the
  same exit temperature as the chain (to 1e-9 K) with the heat share entered; with
  `use_computed_heat_partition` the flag appears.
- No waits: every committed set-up result unchanged (regenerate set-up, along-coil, forces,
  recipe: identical); the coil section of every committed result unchanged after the refactor.
- Missing coil inputs: the block's status and words, and the rows as today.
- Validation: an unknown label, the first pass, a negative wait.

**Documentation.** `L-SET-05` amended (the entry temperature per pass with waits); `L-SET-10`
amended (the coil start temperature now reaches later passes through the chain); new row in 2.14
`L-SET-13` (the chain: model, mean used, hottest beside, exact only with the share entered, the
recipe not chained, the cause path not chained); register part 4: the mean as the entry value.
Guide `docs/band-diagnosis.md` set-up section 3.14 (between the passes).

**Size:** 450 to 650 lines.

---

## Package 7 — A spray header fed from one end; a one-sided header switches the full-length model on (small to medium)

**Header:** additive input (kept only when entered) and a wider trigger of an existing model.
No committed result changes (every committed header is symmetric to below 1e-18 m).

**Source.** IA item 8 (a), IA R10, R10b, IA check 7; N (ID-MAN, SN8, SN5, ID-BJ); [RM 8].

### Input (`width_model.spray_header.feed`, optional; also allowed on a row of
`width_model.spray_rows`)

```
{"end": "near" | "far" | "centre" | "both",     # where the header is fed (near = the barrel end of nozzle 1)
 "pressure_fall_fraction": <(0, 0.6]>,          # pressure at the far end (or at the ends for a
                                                #  centre feed, at the centre for "both") below the
                                                #  fed point, as a share of the pressure there
 "provenance": "<text>"}                        # e.g. "two gauges, 4.9 and 4.6 bar"
```

`feed` and an entered `flow_factors` list are not allowed together (one source of the nozzle flow:
R5). `band_width.HEADER_LAYOUT_KEYS` gains `feed`; validated with the layout keys
(`band_width.validate_width_model` and `spray_rows.validate`).

### Engine

- `spray_rows.feed_flow_factors(positions_m, feed)` (new): per nozzle `q_i = sqrt(1 − Δp (1 − (1 −
  ξ_i)³))` with ξ_i the distance from the fed point over the fed-point-to-far-nozzle distance
  (centre feed: from the centre outward; both ends: from each end to the centre), the form of N.
  The layout builder then normalises them as any flow factors (mean 1, `_layout_profile`). With a
  header without a layout, `feed` makes a layout of the header's own equal positions
  (`SprayHeader.nozzle_positions`), so the equal-header code path is untouched when `feed` is
  absent.
- `band_roll_stack._FullStack.applies` gains `or self.one_sided` where `one_sided` is true when the
  healthy radius growth (`steady['healthy_radius_growth_m']`) differs from its mirror about the
  strip centre by more than `ONE_SIDED_GROWTH_M = 1e-8` m (`[D, SPEC30: analyst choice]`: the
  tilt-word step `TILT_WORD_STEP_M` of the roll stack, 0.01 µm) anywhere on the strip. This covers
  a feed, entered flow factors, a layout fine at one edge and any other one-sided header. The
  inputs block names the reason (`reason_full_length`: 'tilt', 'wedge', 'off_centre',
  'one_sided_header'). Run-time cost: about 3 s per roll state on the quick profile [RM 8];
  measured in the package on the five-pass route of the set-up example.
- Added keys: `width.thermal_steady.one_sided = {'largest_mirror_difference_m', 'at_m',
  'switches_full_length': bool}` (only when the header carries a feed, flow factors or a layout);
  the header description (`band_width.header_description`) names the feed.
- Flag `SPRAY_HEADER_FED_FROM_ONE_END` (informational) and `ROLL_STACK_FULL_LENGTH_FOR_ONE_SIDED_HEADER`
  (→ L-SHAPE-26).
- The cause path: the feed changes the header's flow, so the thermal model on the cause path reads
  it like the flow factors it already reads (SPEC29 package 9); the half model's symmetric part
  moves slightly (bending −0.2 % at 6.8 %, [RM 8]); no worked example enters a feed, so the six
  worked examples are unchanged (H6 holds by construction; the package shows it by regeneration).

### Tests (`tests/test_real_header_feed.py`, new, under 50 s: the flow factors without `diagnose`;
one quick lean run of the cut along-coil fixture with a 6.8 % feed)

- Pins [RM 8]: 28 nozzles at 52 mm on 1.5 m, near-end feed, fall 0.068 → flow factors 1.0262
  (nozzle 1), 0.9948 (nozzle 15), 0.9907 (nozzle 28) (to 1e-4); 0.36 → first to last −20.00 %;
  centre feed symmetric.
- The run: healthy growth 30 mm inside the edges 7.793 / 7.978 µm; the full-length model applies
  with reason 'one_sided_header'; tilt for a level strip 0.927 µm pointwise (to 2 %).
- Without `feed`: every committed result unchanged; the full-length trigger does not fire on any
  committed result (their mirror differences are below 1e-18 m).
- Validation: `feed` with `flow_factors`; a fall outside (0, 0.6].

**Documentation.** `L-HEAT-16` and `L-HEAT-19` amended (the feed); `L-SHAPE-26` amended (the new
trigger and its cost); `L-MACH-08` reworded ("lifted: the pressure fall you enter; its shape
between the ends is the tool's choice"); register part 4: `ONE_SIDED_GROWTH_M`, the pressure shape.
Guide 5.3 (the input), 7 (the full-length model).

**Size:** 300 to 450 lines.

---

## Package 8 — The set-up table and the full-length roll model: one-sided facts beside the rows; the thickness row says why (small)

**Header:** additive keys on rows, only when the full-length model applies. No committed result
changes. No new solve.

**Source.** IA item 8 (b), IA Part 6 item 2, issue 65; [RM 8].

### Design choice (O11)

The rows of the half model need a search the full-length model does not have (bending for a flat
strip; the kiss onset by bending). This package does not build those searches. It shows what the
full-length state already holds, beside the rows, and makes every row truthful. The cost in run
time is nil: the full-length state is computed whenever the model applies.

### Build (`physicroll/setup_check.py`)

- `_full_length_facts(lv)` (new): from `levels.<level>.full_length` (`state`, `tilt_for_level_strip`,
  `tilt_influence`) per level: tilt for a level strip (µm, status), kiss force near and far side,
  edge I-units near and far, exit wedge, the reason the model applies.
- Added key `one_sided` on the rows `bending_range`, `roll_kiss`, `flatness`, `edge_tension`,
  `profile` and on the thickness row's "rolls touching" estimate, when the full-length model
  applies: the facts and one sentence, e.g. "The one-sided part is not in this row: the
  full-length roll model needs 0.93 µm of tilt for a level strip (pointwise level), and the rolls
  touch with 270 kN on the near side and 269 kN on the far side." The row's value, status and
  margin are unchanged (centred strip) or stay not computed (off-centre strip, issue 65).
- `_fill_thickness` (`:1897`): with an off-centre strip, where the "rolls touching" estimate and the
  edge drop are missing because the half model is not solved, the row says why
  (`OFF_CENTRE_ROW_REASON` wording adapted: "the gauge response with the work rolls touching and
  the roll model's edge drop are not computed: the strip does not run on the barrel centre, so the
  symmetric roll model is not solved"); this is the sixth row class (departure 4). A string in a
  result of a case with an off-centre strip; no committed result has one.
- `setup_check.section`: a block `setup_check.full_length` (added key, only when it applies) listing
  per pass the facts, so the card and the report can show one short table.
- Report: `_setup_check_block` shows that table when present.

### Tests (`tests/test_real_full_length_rows.py`, new, under 50 s, one quick lean run of the cut
fixture off centre by 10 mm, and the run of package 7 reused if the modules share a fixture)

- Pins [RM 8]: off centre 10 mm → tilt for a level strip 6.399 µm pointwise, 6.505 kernel; kiss
  287.3 / 250.0 kN pointwise (to 1 %); the thickness row's reason present; the five issue-65 rows
  unchanged.
- One-sided header (6.8 %): `one_sided` on the rows with 0.927 µm; values and statuses equal to
  the half-model run without the trigger.
- No full-length model: no `one_sided` key (every committed result unchanged).

**Documentation.** `L-MACH-10` reworded ("lifted in part: the facts beside the rows; the searches
of the half model are not built for the full-length model"); `L-SET-…` amended where it lists the
rows; guide 3.14.

**Size:** 200 to 300 lines.

---

## Package 9 — The rolls in the mill today: a roll-set record; two backup rolls in the mark rules (medium)

**Header:** additive input, kept only when entered. The cause path changes only for a case with a
roll set whose two backup (or work) diameters differ: shown on a fixture, said here (H6).

**Source.** IA item 3, IA row 4, IA R3, R11, R16, IA check 6; RG5 EX; [RM 3].

### Input (`roll_set`, a new optional top-level block; R3)

| Key | Unit, range | Meaning; when missing |
|---|---|---|
| `work_roll_diameters_m` | [top, bottom], m, each in (0.02, 2]; or null | the work-roll pair today (from the grinding card); null: the pass's radius for both, said |
| `backup_roll_diameters_m` | [top, bottom], m, each ≥ the larger work roll | the backup rolls today; required in the block |
| `ground_on` | text, ISO date, optional | when the set was ground; recorded and echoed only |
| `provenance` | text, required | e.g. "roll shop record, roll change of 2026-12-01" |

**One source (R5).** With a roll set, `pass.work_roll_radius_m` must equal the mean of the work
pair / 2 and `kinematics.backup_roll_diameter_m` the mean of the backup pair, each to 1e-9
relative; `width_model.roll_stack.backup_roll_diameter_m` must be null or equal that mean. Otherwise
the case is refused with a message naming both keys and the value to enter ("enter the roll
diameters in one place: roll_set gives 0.735 m for kinematics.backup_roll_diameter_m"). The app
writes all of them from one set of answers (package 10). Cambers and roughness stay where they are
(`width_model.roll_stack.*_ground_camber`, `lubrication.roll_roughness_rq_m`,
`tribology.surface_finish.roll_roughness_rq_m`): one source each; the record does not repeat them.

### Engine

- `band_diagnosis.validate_case`: `roll_set` validated (new `_roll_set`) and the one-source checks.
- **Mark rules** (`band_diagnosis._h_roll`, `:2261`): with a roll set whose two diameters of a pair
  differ, the rule is evaluated for each roll of the pair (`_roll_mark` and `_mark_count` with that
  diameter); the roll whose mark-count evidence ranks better (SUPPORTS before NEUTRAL before
  NOT_OBSERVED before CONTRADICTS; tie: the smaller worst mismatch) is kept; its criterion names
  the roll ("pitch = pi*D_b*(1+f)/n (the bottom backup roll, D 0.72 m)"); `model_prediction` gains
  `per_roll` (each roll: diameter, verdict, worst mismatch) and `roll_used`. Equal diameters, or no
  roll set: today's code path, byte for byte. The fifth-octave rule "backup roll already marked"
  (`:2099-2111`) the same: one count per roll, the better roll kept.
- **Frequency catalogue** (`band_signatures.source_catalogue` via `_mill`): with two different
  backup diameters the entries `backup_roll_1x`, `backup_roll_2x` and the backup-shaft bearing and
  grinder entries are given per roll (ids with `:top` and `:bottom`; words "top backup roll 1x
  rotation"); `band_plain` gets words for the new ids in package 10. Without a roll set, or equal
  diameters: today's entries.
- **Roll gap and roll stack**: the means (O7, O8); the stack's basis says "top and bottom backup
  rolls 750 and 720 mm: the symmetric stack takes their mean, 735 mm (the equal-compliance diameter
  differs by −0.104 %)".
- **Marks** (`roll_set_marks`, an added key `roll_set` in the result's `inputs`-adjacent block
  `mill_state`): the work pair further apart than 50 µm → `WORK_ROLL_PAIR_NOT_MATCHED` with "a
  matched pair is ground to 0.05 mm or better [RG5 EX]; the roll gap takes the mean; top and bottom
  differ by 0.0185 % in speed per 50 µm (`[computed]`)"; backup rolls further apart than the mark
  rule's 3 %: `BACKUP_ROLLS_DIFFER_MORE_THAN_MARK_TOLERANCE` (informational: both are tested).
- **Mill limits** (`mill_limits.py:576`): both diameters of each pair against the entered diameter
  ranges (two rows where today there is one, only with a roll set).

### What a committed result changes

Nothing (no committed case has a roll set). The cause path changes for a case with a roll set and
two different diameters, by design: the R16 fixture moves `backup_roll_borne_marks` from 3 to 8
[RM 3] and nothing else.

### Tests (`tests/test_real_roll_set.py`, new, under 50 s: two quick diagnosis runs of the
realistic-header fixture with the R16 observation, about 17 s each [RM 3])

- Pins [RM 3]: 0.75 m alone → CONTRADICTS, mismatch 4.17 %, score 3; roll set [0.75, 0.72] →
  SUPPORTS for the bottom roll, mismatch 0.00 %, score 8; no other score moves; the leading three
  unchanged.
- Equal diameters [0.75, 0.75]: the result equals the result without a roll set except the
  `roll_set` echo.
- One-source refusals (each key); the work-pair mark at 60 µm apart, none at 40 µm.
- Six worked examples: `verify_additive.py -v` no change, hypotheses same.

**Documentation.** `L-MACH-01` reworded ("lifted: two rolls tested when a roll set is entered");
`L-MACH-06` ("recorded and marked, not modelled"); `L-SHAPE-21`, `-26` amended (the stack takes the
mean); `L-SET-05` (the roll set is the case's, for every pass); guide 7 (marks).

**Size:** 450 to 650 lines.

---

## Package 10 — App: flat rolls, the other backup roll, the grinding card (small to medium)

**Header:** app only (`band_plain.py`, `band_sheet.py` tests, page sources for words only, schema
files, browser tests). Builds on packages 2 and 9.

### Design (in the terms of the app as it is)

- **One new question on the cause path, with its reason.** `bur_diameter_other` ("The other backup
  roll's diameter, if the two differ", unit mm, group 'Rolls and stand' right after `bur_diameter`,
  not ask-first, unknown 'null'), help: "From the roll shop record. Marks once per turn of a backup
  roll fit one roll only: with both diameters the tool tests each." **Count moves: mill 224 → 225.
  Reason:** the backup-roll marks are judged on the cause-finding path, and a second roll 3 % or
  more away from the first cannot pass the mark rule with one diameter; in the R16 case the score
  of the right cause is 3 instead of 8 [RM 3]. Ask-first, steps and groups unchanged.
- **The roll set is written by the app** when `bur_diameter_other` is answered: `roll_set =
  {work_roll_diameters_m: null, backup_roll_diameters_m: [bur_diameter, bur_diameter_other],
  provenance: "entered in the band app"}`, and `kinematics.backup_roll_diameter_m` = the mean
  (R5), with `bur_diameter`'s answer kept as the top roll (the answers round-trip:
  `answers_from_case` reads the record back). The roll stack's own `rs_backup_diameter` answer:
  when the roll set exists it must be empty or equal the mean; the check says "Enter the backup
  rolls under Rolls and stand only" otherwise.
- **The grinding card** (no new group, O1): the sub-heading of `roll_drawings` "How the rolls are
  ground" becomes "The grinding card: how the rolls in the mill today are ground"; the help of
  `rs_work_camber` keeps "the result says so" and adds "A published crown for foil work rolls is
  40 to 90 µm, basis not stated (it is shown beside the result as a reference, never filled in)".
  No count moves.
- **The second work-roll diameter and the date ground**: case file and data sheet only (O7): the
  work pair is matched to 0.05 mm [RG5 EX] and only marked.
- **Result.** On the set-up result, the rows that read the stack show one line "Made with flat
  rolls (no ground camber entered)" with a tooltip carrying the sentence and the published crowns,
  once per table (not per cell: a chip in the table's notes and the tooltip on the rows); the
  roll-stack card of the cause path shows the same sentence. The mark rule's evidence shows the
  roll used ("the bottom backup roll, 720 mm"); the frequency catalogue's new ids get words.
- **Data sheet**: `bur_diameter_other` appears in the sheet with no sheet code (the sheet reads
  `QUESTIONS`); the round-trip test covers it.
- **Flags**: words for `ROLL_STACK_FLAT_ROLLS_NO_CAMBER_ENTERED`, `WORK_ROLL_PAIR_NOT_MATCHED`,
  `BACKUP_ROLLS_DIFFER_MORE_THAN_MARK_TOLERANCE` in `band_plain.FLAGS`.
- **View-model**: `ground_camber` (roll-stack view), `camber_basis` (set-up row views),
  `roll_used`/`per_roll` (the mark rule's evidence view): added keys; summary `schema_revision`
  5 → 6 with the schema files (`band-app-summary-v1`, `band-app-meta-v1` if the meta changes).
- **Worked examples in the app**: none of the six enters a second diameter (package 13 adds one).

### Tests (`tests/test_band_app_roll_set.py`, new, under 30 s, from fixtures, no engine)

- Counts: 31 / 44 / **225**, 29, 14, **140** (update `CAUSES_COUNTS` and the counts of
  `tests/test_band_app_recipe.py`, `tests/test_band_app_along_coil.py`, `tests/test_band_app_spray.py`,
  `tests/test_band_app_thin.py` where they pin the mill count, each with a comment naming SPEC30
  package 10).
- Answers → case → answers with and without `bur_diameter_other`; blank gives today's case byte for
  byte; the refusal words of the one-source rule.
- The mark line from a fixture of the set-up demo (after package 2): no engine token, no "None".
- Data sheet: `tests/test_band_sheet.py` round trip covers the new question.
- Browser: `tests_browser/test_causes_path.py` enters the other backup roll on the R16 fixture and
  sees the roll named; the set-up result shows the flat-rolls line. Screenshots (R9): "Rolls and
  stand" with the new question, the set-up table notes with the line, at both sizes; one dark.

**Documentation.** `docs/band-app.md` (the other backup roll; the flat-rolls line); register
`L-APP-31` (the roll set written from two answers; the work pair and date only in a case file).

**Size:** 350 to 500 lines.

---

## Package 11 — App: "Between the passes", the coil run and the rolls the strip turns, on the set-up path (medium)

**Header:** app only; set-up path only; the cause path's counts unchanged. Builds on 3, 4, 5, 6.

### Design

- **A new set-up fold "Between the passes"** (`SETUP_MILL_FOLDS` entry `between_passes`, its
  questions in `SETUP_MILL_QUESTIONS`, so `SETUP_ONLY_IDS` holds them and the cause-path counts do
  not move), placed after "How a coil is run". One list question `bp_waits` ("How long each coil
  waits before its next pass"): one row per route pass after the first, fields "Pass" (text,
  prefilled from the route, read-only in the editor) and "Wait before this pass" (unit h, range 0
  to 2778 h, optional per row); help: "From the production log: the time from the end of the pass
  before to the start of this one. The coil enters at the temperature the tool's own coil cooling
  gives after that wait; a pass with no wait enters at the strip temperature you entered. The coil
  cooling inputs (surface coefficient, surroundings, gap between the laps) are under 'The coil'.
  Published practice for battery foil: at least 10 h before the final pass." The fold line says how
  many waits are entered. Rows are rebuilt from the route when the route changes (labels kept,
  waits of removed passes dropped with a notice).
- **"How a coil is run"** gains three questions (set-up only): `ac_roll_start` gains the choice
  "After a stop (the rolls stood for a while)"; `ac_standstill` ("How long the mill stood before
  this coil", unit min, show_if after a stop) and `ac_standstill_coolant` ("Did the sprays run
  during the stop?", yes/no, show_if after a stop, no default); and `ac_coil_mass` ("Weight of a
  full entry coil, from the scale", unit kg, optional) → `packing.weighed_coil` with the fold's
  entry coil and core diameters; the tool's φ is shown under the field after the check ("98 % of
  a solid coil", made in Python by the check reply). The lap-gap and packing-factor forms: case
  file and data sheet only.
- **"The reel drives"** gains one list question `idle_rolls` ("Rolls the strip turns between a reel
  and the roll gap"): fields side (choice), name (text), diameter (mm), mass (kg, optional),
  construction (choice: solid, thin shell, tube; optional), wall (mm, show only for tube),
  inertia (kg m², optional, "instead of mass and construction"), drag torque (N m, optional,
  "from a spin-down test"); a new sub-heading "Rolls the strip turns" in `SETUP_MILL_SUBHEADINGS`.
- **Page source**: `06d_along.js:10` registers the fold-line view of the new fold id (or, better,
  registers every id of `M.setup_mill_folds`; the coder chooses and keeps `OldDrawingsRemovedTest`
  green). The list editor renders the new lists (kinds that exist: 'text', 'number', 'choice').
- **Result.**
  - A card part "Between the passes" on the set-up result (under the per-pass tables, before
    "Along the coil"): one sentence, one chart and one "how to read this" line (the card pattern):
    a step chart of the coil temperature along the route (each pass: entry dot, exit dot, the
    wait as a falling segment, the published 75 and 80 °C lines for a battery product), drawn by
    the ECharts adapter from a chart description made in Python (`band_plain.between_passes_view`);
    the table of passes under a fold with the existing table helper and the reused controls
    `filter_status` and `csv` (rows listed in `RESULT_CONTROLS` by table id `between_passes`,
    which is a new table id, not a new control). Shown only when waits are entered.
  - The fire row and the speed states' temperatures show the chained value with a tooltip "after
    the waits you entered".
  - "Along the coil": the start line says "after a stop of 60 min with the sprays off"; the reel
    lines add "the rolls the strip turns: 41 N less at the roll gap while speeding up (4.5 % of the
    set tension)"; the timeline line adds "coil packed at 98 % of solid (from the weighed coil)".
- **Data sheet**: the new fold and questions appear with no sheet code; `bp_waits` rows are written
  one per route pass in the sheet's list block.
- **View-model**: `between_passes_view`, the chart family `between_passes` in `RESULT_CHARTS` (the
  existing chart controls `readout`, `export_png`, `export_svg`, `export_csv` name it; no new
  control), along-coil view keys; `schema_revision` +1; check reply revision +1 (the φ under the
  field).

### Tests (`tests/test_band_app_between_passes.py`, new, under 30 s, fixtures from the engine
tests of packages 3 to 6, no engine run)

- The cause path's counts unchanged (31 / 44 / 225, 29, 14, 140 after package 10).
- Answers → case → answers for every new question; blank gives today's case byte for byte; the
  wait rows follow a changed route.
- The view: chart points equal the block's numbers (L17); no engine token; every temperature in
  °C with its basis; the limit lines only for a battery product.
- Browser: `tests_browser/test_setup_path.py` fills two waits on the set-up worked example and sees
  the part; fills a stop and sees the start line. Screenshots (R9): the fold, the list editors at
  390 px (no sideways scroll), the result part, the along-coil lines; both sizes; one dark.

**Documentation.** `docs/band-app.md` (between the passes; a stop; the coil weight; the rolls the
strip turns); register `L-APP-32` (waits per route pass only on the set-up path; the lap-gap form
only in a case file).

**Size:** 650 to 900 lines.

---

## Package 12 — App: the header as fed, and the one-sided facts on the set-up result (small)

**Header:** app only. Builds on 7 and 8.

### Design

- **Two questions in the add-on group "The spray nozzles"** (`sprays`): `spray_feed_end` ("Where is
  the spray header fed?", choice: at the end of nozzle 1, at the other end, in the middle, at both
  ends; unknown null) and `spray_feed_fall` ("How much lower is the pressure at the far end?",
  unit %, show_if a feed end is chosen, no default), help: "From two pressure gauges or the header
  maker. A header fed from one end gives less flow at the far nozzles (one spray-bar guide's
  example loses 6.8 % of the pressure at the far nozzle; a reference, not your header). The tool
  turns the pressure into the flow of each nozzle and, when the header is one-sided, solves the
  roll model over the whole barrel (about 3 s more per pass)." **Count moves: mill 225 → 227,
  group questions 140 → 142. Reason:** the feed is part of the header drawing that this group
  already asks for, and it changes the header the thermal model reads on both paths (like the
  nozzle flows SPEC29 made enterable); a set-up-only place would hide from the cause path a header
  input its own thermal model uses. (O10 holds the set-up-only alternative.)
- **The header drawing** (`03_drawings.js`, label only): a small arrow at the fed end and the
  words "fed here; far end −6.8 %".
- **Set-up result**: the rows with `one_sided` show one line under the table "One-sided part, not in
  these rows: tilt for a level strip 0.93 µm; the rolls touch with 270 kN near, 269 kN far"
  (tooltip with the full sentence), and the thickness row's off-centre reason. The full-length
  roll card that exists keeps its chart.
- **View-model**: keys as above; `schema_revision` +1.

### Tests (`tests/test_band_app_header_feed.py`, new, under 20 s)

- Counts 31 / 44 / **227**, 29, 14, **142** (update the pins as package 10 did).
- Answers → case → answers; blank gives today's case; feed with flow factors refused with a plain
  message.
- Browser: the feed questions on the realistic-header example; the one-sided line on a fixture.
  Screenshots (R9): the group with the two questions, the drawing's label, the set-up line; both
  sizes; one dark.

**Documentation.** `docs/band-app.md`; register `L-APP-33`.

**Size:** 250 to 400 lines.

---

## Package 13 — A worked example of the machine as it is (small to medium)

**Header:** one new scenario and one new artifact pair (added paths only); the app's example list
grows by one. O13 holds the alternative (test fixtures only, as SPEC29 A4 did).

### Build

- `scenarios/band_diagnosis_machine_today.json`: the set-up worked example (route S1 to F2,
  battery collector foil) with: waits of 10 h before every pass after S1 (`between_passes`), a roll
  set (work pair 270.00 / 270.04 mm, backup rolls 750 / 720 mm, ground on a date, provenance
  "synthetic: not a mill"), a work-roll camber of 20 µm on the radius (parabolic, the audit's
  value, inside the published reading), the along-coil block on F2 with a standstill of 60 min
  with the sprays off, a weighed coil (packing 0.98), one exit deflector roll (steel tube, 250 mm,
  wall 10 mm, 88.8 kg, drag torque 1.0 N m, assumed) and a header fed at the near end with a
  6.8 % fall. Every value says "synthetic, not a mill" in its provenance.
- `artifacts/band_diagnosis/machine-today-demo.result.json` and `.report.html` made by the existing
  regeneration command (the coder finds it in `scripts/` or the end-step notes of SPEC29 A5 and
  names it in the hand back).
- The app's presets (`band_plain.presets`) offer it on the set-up path; the tests that pin the
  number of worked examples (grep `EXAMPLES`, "ten worked examples", the smoke script's list, the
  frozen-app smoke S-tests in `packaging/`) are updated with a comment naming SPEC30 package 13.

### Acceptance

The run time of the example on the full profile, recorded (below the slowest existing example, or
the hand back says how much above); `verify_additive.py -v`: two added paths, nothing else;
smoke, wheel check, browser job green; screenshots of the example's set-up result at both sizes.

**Documentation.** Guide section 3 (the worked examples); `README.md` of the repository if it lists
the examples; register `L-DATA-…` amended (synthetic example).

**Size:** 150 to 300 lines plus the generated files.

---

## Register rows (summary)

New area **2.17 "The machine as it is"**: `L-MACH-01` to `L-MACH-13` (package 1), reworded by
packages 4 (12), 7 (08), 8 (10), 9 (01, 06). New rows: `L-COIL-RUN-08` (packing, 3), `L-SET-13`
(between the passes, 6), `L-APP-31` (10), `L-APP-32` (11), `L-APP-33` (12). Amended: `L-SHAPE-21`,
`-23`, `-26`, `L-HEAT-16`, `-19`, `L-COIL-RUN-02`, `-05`, `-06`, `L-SET-05`, `-10`, `L-DATA-…`.
Part 4 (analyst choices): `ONE_SIDED_GROWTH_M`, the pressure shape of a header, the heel with a
packing factor, the standstill's sink temperature, the coil mean as the entry value, the per-roll
choice of the better mark count. Part 3 (outcomes that depend on an unmeasured input): the ground
camber, the wait times, the coolant during a stop. Flags mapped: `ROLL_STACK_FLAT_ROLLS_NO_CAMBER_ENTERED`
(L-SHAPE-23), `ENTRY_TEMPERATURE_CHAIN_APPROXIMATE` (L-SET-13), `SPRAY_HEADER_FED_FROM_ONE_END`
(informational), `ROLL_STACK_FULL_LENGTH_FOR_ONE_SIDED_HEADER` (L-SHAPE-26),
`WORK_ROLL_PAIR_NOT_MATCHED` (L-MACH-06), `BACKUP_ROLLS_DIFFER_MORE_THAN_MARK_TOLERANCE`
(informational), and any the coders add.

## E. End steps (after package 13)

1. On a separate worktree: the full suite as CI runs it on Python 3.10 and 3.12 (every
   `tests/test_*.py` module, SPEC29 A2), `scripts/smoke.py`, `scripts/check_installed_wheel.py`;
   record the ten slowest modules; split any above 50 s.
2. Regenerate every artifact pair; `verify_additive.py -v` against the commit before package 1:
   exactly the added keys of package 2 and the two added paths of package 13, "hypotheses same"
   everywhere; every report `diff` shows insertions only.
3. `python3 -m physicroll.limitations --check docs/limitations.md` exits 0.
4. The cause path's pins 31 / 44 / 227, 29, 14, 142; two front-page cards; `meta.questions` grows by
   exactly the questions this brief adds (count them in the hand back).
5. Gap study (`docs/simulation-coverage-gaps.md` section 11): rows IA-1, IA-2, IA-3, IA-7, IA-8,
   IA-11, IA-13 `BUILT` or `BUILT IN PART` with their packages; the eight items not built listed
   with "not planned (SPEC30 scope)".
6. `verify_tests.sh` names every new module in group 8; the helper test's glob includes
   `test_real_*.py`.
7. The browser job green; the screenshots of 10 to 13 reviewed; the app consolidation pass (SPEC28
   E.7) takes in the new fold and the new card part.
8. `docs/dev/gap-implementation/README.md`: one row for SPEC30 and one for
   `prototypes/real-machine/`; status line.
9. PR description: one line per package; that only package 9 can move the shortlist and only with a
   roll set; that nothing is defaulted that a plant must enter; that every new output is a
   screening estimate not compared with a mill; the open points with the defaults taken.

## O. Open points (each with the default this brief implements)

| # | Point | Default implemented | Alternative |
|---|---|---|---|
| O1 | A "grinding card" group in the app | no new group: the sub-heading of "Roll drawings and grinding" renamed; the other backup roll in "Rolls and stand" | a group "The rolls in the mill today" holding both diameters, cambers and roughness: moves ask-first (`wr_diameter`) and several counts |
| **O2** | **A typical camber as a fill-in** | **no fill-in; the published crowns are a reference beside the "flat rolls" mark** | a named fill-in "published foil crown, 20 µm on the radius" marked typical (the basis of the source is not stated: the owner should decide) |
| O3 | Where the wait lives | `setup_check.between_passes`, keyed by route label | a field `wait_before_s` on the schedule row (shows on the cause path too) |
| O4 | Which coil temperature enters the next pass | the coil mean; hottest and outer surface beside as estimates | the hottest point (an upper end) as the value used |
| O5 | The coil cooling's lap gap for the coil lengths | not used unless entered as packing (results unchanged) | use it when entered for the cooling (changes the along-coil and recipe worked examples: a recorded exception) |
| O6 | How a pass follows its chained entry temperature | a shift of every strip temperature of the pass (exact with the heat share entered; flagged otherwise) | re-solve every pass at its chained temperature (exact with a computed share; one more sub-state for the case pass) |
| O7 | Top and bottom work rolls of different diameter | recorded, marked above 50 µm, the roll gap takes the mean | an asymmetric roll gap (a solver of its own) |
| O8 | Top and bottom backup rolls in the stack | the mean | the equal-compliance diameter (−0.1 % at 750 / 720 mm) |
| **O9** | **A one-sided header and the full-length model** | **switched on automatically above 0.01 µm of mirror difference (about 3 s per pass more)** | **only when the user asks (a tilt of zero entered, or a choice)** |
| O10 | Where the header feed is asked | the add-on group "The spray nozzles" (cause path +2) | a set-up-only fold (counts unchanged; the cause path's thermal model reads it only from a case file) |
| O11 | The searches of the half model for an off-centre strip | not built: facts beside the rows, truthful reasons | a two-actuator search (tilt and bending) on the full-length model, about 3 s per pass and search |
| O12 | The recipe and the waits | the proposal takes every pass at the entered entry temperature, said | the recipe takes one wait for every proposed pass (`setup_check.recipe.wait_between_passes_s`) |
| O13 | A worked example of the machine as it is | a new example and artifact pair (package 13) | test fixtures only (no example list change) |
| O14 | The stop's sink temperature with the sprays off | the coolant temperature (the model's sink), said | a separate air temperature in the roll model (a change to `roll_thermal`) |
| O15 | Limits on the chained temperatures | the published battery-foil limits on the final pass, with waits only | also the entered entry temperature against 75 °C without waits (added keys in four results) |

The two the owner should really decide: **O2** (whether a published crown may be offered as a
fill-in when its basis is not stated) and **O9** (run time against seeing a one-sided header
without being asked).

## Proposed tracking issues (milestone "SPEC30: the machine as it is")

0. **Tracking: SPEC30, the machine as it is.** Seven items of the idealisations audit (1, 2, 3, 7,
   8, 11, 13) as thirteen packages, and the register's area 2.17. Engine first; app in a second
   tree; one new worked example last.
1. **Register: thirteen idealisations not yet listed (SPEC30 p1).** Area 2.17 with L-MACH-01 to 13
   from the audit's Part 4; docs only.
2. **Results made with flat rolls say so (p2).** A mark on the roll stack and the set-up rows when
   no ground camber is entered, with the published crowns as a reference. Added keys in five
   results.
3. **A coil that is not solid (p3).** Packing factor, lap gap or a weighed coil, read by the coil
   timeline, the reels and the coil mass. Case-file input; results unchanged without it.
4. **The rolls the strip turns (p4).** Inertia and drag of the idle rolls in the reel budget: the
   tension at the roll gap against the tension the reel makes, in the ramps and at speed.
5. **A coil after a standstill (p5).** A third roll start: N minutes stopped, sprays on or off, from
   warm rolls. Between the cold and the warm start the tool has today.
6. **Wait times between passes (p6).** The next pass enters at the temperature of the tool's own
   coil cooling after the wait; the fire row and the published battery-foil limits read it.
7. **A spray header fed from one end (p7).** The pressure fall entered becomes the flow of each
   nozzle; a one-sided header switches the full-length roll model on (about 3 s per pass).
8. **The set-up table and the full-length model (p8).** One-sided facts beside the rows; the
   thickness row says why it lost an estimate with an off-centre strip.
9. **The rolls in the mill today (p9).** A roll-set record; both backup rolls tested by the mark
   rules; the pair marked when not matched. Moves the shortlist only with two different diameters.
10. **App: flat rolls and the other backup roll (p10).** One question on the cause path (mill 224 →
    225), the flat-rolls line, the roll named in the mark evidence. Screenshots at both sizes.
11. **App: between the passes, the coil run, the rolls the strip turns (p11).** A set-up fold, three
    coil-run questions, one reel list, a card part with one chart. Cause-path counts unchanged.
12. **App: the header as fed (p12).** Two questions in "The spray nozzles" (mill 225 → 227, group
    140 → 142); the drawing's label; the one-sided line on the set-up result.
13. **A worked example of the machine as it is (p13).** One synthetic example with every new input;
    one added artifact pair; the example list grows by one.

## Audit items not in this brief (what a later brief would need)

| IA item | What it would need |
|---|---|
| 4 Roughness and oil viscosity through a campaign | A roughness per roll set and a viscosity per oil sample with dates; the speed states marked with the roughness and viscosity they used; no wear law (no data). Inputs: roll-shop roughness at grinding and at roll change; routine oil analysis. Small. |
| 5 The rolls and stack grow as a whole at a held screw | The work rolls' mean growth (already in the thermal model) added to the held-screw reading of the speed states in the gaugemeter form `h = S + P/M − O` [TR-TIE16 EX] with the growth as `O`; backup rolls and housing marked as not included. Small to medium. No new input. |
| 6 Friction in the stack and the bender | A force hysteresis in per cent as a disturbance size in the thickness budget and a bending error size in the flatness row; a mark in the result. Input: a roll-on-roll stretch test's loop (force up and down). Small. |
| 9 A nozzle fault on one work roll | Only the default (1 roll carrying the stripe) and a sentence; the input exists. Small, app only. |
| 10 The thickness gauge reads only metal | The gauge type and energy as inputs; a mark with the oil-film and alloy biases of IA check 3; no bias model (the oil on the strip is not measured). Small. |
| 12 The stand as one constant spring | A measured stretch value (and its width dependence) asked for chatter and sheet-gauge passes; leave for foil gauge. Small. |
| 14 Every healthy nozzle gives its nominal flow | Leave: the flow of every nozzle is not a routine input; the per-nozzle flow factors already exist for a case file. |
| 15 The roll gap alike top and bottom; rolls exactly in line | A mark in the chatter result (horizontal play is a published chatter cause the tool cannot see); no model. Small. |

## What the owner or a process engineer must supply

- **The grinding card of the rolls in the mill**: both work-roll diameters, both backup-roll
  diameters, the ground camber of the work rolls (and the backup rolls), on the radius or on the
  diameter, said; the date ground.
- **The production log between passes**: the wait from the end of one pass to the start of the
  next, per pass; the hall temperature; the coil cooling inputs if they are not already entered
  (surface coefficient, gap between the laps and what fills it: oil or air).
- **A stop before a coil**: how long the mill stood, and whether the sprays ran during the stop.
- **A weighed coil**: the weight of a full entry coil from the scale, with its outer and core
  diameters and the width (or a lap gap if one is known).
- **The rolls the strip turns**: for each roll between a reel and the roll gap (deflector,
  flatness, ironing roll), its side, diameter and mass and construction (or its inertia from the
  drawing), and, if a spin-down test was made, its drag torque; where the tension is measured, if
  it is.
- **The header drawing**: where the header is fed, and the pressure at both ends if gauges exist
  (or the header maker's figure).
- For O2 and O9: the owner's decision.

## Amendments (as built)

**A1 (packages 1 to 9 as built), 2026-12-07.**

Packages 1 to 9 are built on the engine branch: `b24f48c` (1), `2ec0976` (2), `0b0ede0` (3),
`58bf33c` (4), `fb727d7` (5), `7a43a99` (6), `3cc3a1d` (7), `31b76c0` (8), `9e3fbae` (9). Every
committed result regenerates byte for byte after each package except the added keys of package 2.
The app packages (10 to 12) build on what is written here, not on the package texts, where the
two differ.

*One rule for all nine: no new flag is written into a result.* `limitations.FLAG_REGISTER` must
equal `band_plain.FLAGS`, and `BLOCK_FLAG_REGISTER` must stay empty (tests hold both). Every fact
the brief names as a flag is carried as data in its own block:

| The brief's flag | Where the fact is |
|---|---|
| `ROLL_STACK_FLAT_ROLLS_NO_CAMBER_ENTERED` | `width.roll_stack.cambers.ground_camber`; `camber_basis` on the set-up rows |
| `ENTRY_TEMPERATURE_CHAIN_APPROXIMATE` | `setup_check.between_passes.exactness` and `exactness_sentence` |
| `SPRAY_HEADER_FED_FROM_ONE_END` | `feed` on the header description and on the layout |
| `ROLL_STACK_FULL_LENGTH_FOR_ONE_SIDED_HEADER` | `roll_stack.full_length_inputs.reason_full_length` and `one_sided_header` |
| `WORK_ROLL_PAIR_NOT_MATCHED`, `BACKUP_ROLLS_DIFFER_MORE_THAN_MARK_TOLERANCE` | `result.roll_set.marks[]` |

So package 10 adds no words to `band_plain.FLAGS` for these; it reads the blocks.

*Differences from the package texts.*

- Package 3: the new set-up inputs are in `coil_course.OPTIONAL_KEYS`, not `KEYS` (app tests walk
  `KEYS`). The sentence of open point O5 is not built.
- Package 4: `idle_rolls` is an object `{rolls, provenance}`, not a bare list.
- Package 6: the status `NOT_APPLIED_TO_THE_PROPOSAL` is new (the table checks the recipe's
  proposal; the recipe record gains `waits_words`). With no gap between the laps entered the block
  says it needs the gap; it does not borrow the winding air gap of the case pass. The softening row
  is shifted with the fire row (the same strip exit temperature). The chain solves each wait on
  its own time grid; the pins agree with the prototype within 0.01 K.
- Package 7: the pressure fall is measured from the fed nozzle. A feed with entered flow factors,
  and a row feed on a row that inherits the header's layout, are refused. `one_sided` on
  `width.thermal_steady` is formed for a header or row with a layout or a feed. The run-time cost
  measured on the set-up example is about 2.2 s per pass.
- Package 8: with a strip off centre the mirror test of package 7 is skipped (the growth is
  one-sided about an off-centre strip whatever the header). The sentence prints three figures.
- Package 9: `roll_set` is in the new `band_diagnosis.V2_OPTIONAL_SECTIONS` and is written to the
  case only when entered. The result block is top-level `result.roll_set` (no `mill_state` block
  exists). With two backup rolls that differ the catalogue ids end in `:top` and `:bottom`
  (`MillKinematics.backup_roll_diameters_m`). An equal pair gives exactly the result without a
  roll set, apart from the echo.

*What the app must do because of this.* Write `kinematics.backup_roll_diameter_m` (and any
roll-stack backup diameter) as the mean of the two backup rolls, or the case is refused. Give
words to the catalogue ids ending in `:top` and `:bottom`. Read `result.roll_set` for the marks.

*Found in review, fixed with package 10.*

- `between_passes._limits` writes "75 °C", "80 °C" and "90 °C" as text; the sentences take the
  numbers from the limit records.
- A symmetric entered header stored the rounding of its mirror difference (1.8e-19 m, at a place
  that means nothing). A difference below 1e-11 m (a thousandth of the display step) is stored as
  0 with no place.

*Reported, not fixed (on issue #67).* The coil cooling stores full-precision values that differ in
the last digit between Python 3.10 and 3.12. The battery coil limits follow `material.product`; a
different `setup_check.product` is not looked at (the existing coil section has the same gap).

**A2 (packages 10 and 11 as built), 2026-12-07.**

Package 10 is `28b758a` with the review wording in `374f094`. Package 11 follows it. The cause
path still asks 31 / 44 / 225 questions (29 ask-first, 14 groups, 140 group questions); the one
added mill question of package 10 (`bur_diameter_other`) is in that count.

*Revisions after package 11.* Summary `schema_revision` 7, check reply 4, meta 5 (package 11
added data inside it, no key). `RESULT_TABLES` runs to T12, `RESULT_CHARTS` and `CHART_KINDS`
include `between_passes`. The set-up mill folds are `coil_run`, `between_passes`, `reel_drives`,
`speed_law`, in that order.

*Differences from the package 11 text.*

- The wait range is 0 to 2777 h (the engine's 1e7 s is 2777.8 h).
- The fields of `idle_rolls` start with the name, then the side. The wall is asked for a tube
  only; the other rolls show "tube only".
- "Did the sprays run during the stop?" is a choice of two ("Yes, the sprays ran" / "No, they
  were off"); with "After a stop" both stop answers are needed, and the check says which is
  missing.
- The rolls the strip turns are a line of their own after "The reels" on "Along the coil", not
  words added to the reel line.
- The stop answers are written only with the start "After a stop"; with another start they are
  dropped (the page hides them).

*What the recipe record does not do.* `recipe_record` reads the strip temperatures of an entered
route at the entered entry temperature, also when waits are entered (the fire row and the
softening row are shifted, package 6). The app says so in one line in "The recipe, state by
state" and points to "Between the passes"; register row `L-APP-32` carries it. Chaining the
record is engine work outside this brief.

*For package 12.* A new chart kind must appear in the demos `tests/test_band_app_typed.py`
reads. A new top-level helper in `band_plain` must not reuse a name: a later definition wins
without an error (package 11 hit this with `_c`).

**A3 (package 12 as built), 2026-12-07.**

The cause path now asks 31 / 44 / 227 questions (29 ask-first, 14 groups, 142 group questions),
as open point O10's default says. Summary `schema_revision` 8, check reply 5 (the header drawing's
`feed` key), meta 5.

*Differences from the package text.*

- The helps of the two questions are short. The published 6.8 % example is in `docs/band-app.md`
  only, marked as a reference.
- The pressure drop's range (above 0, at most 60 %) is checked by the app with its own message.
- The one-sided line sits under each pass's table (the facts differ per pass); the whole-route
  view shows the last checked pass's line, named.
- The line and its tooltip show the first of the roll model's two estimates; the register row
  `L-APP-33` says so. The tooltip says which side "near" is (the nozzle 1 end).
- Added beyond the text: one line for a symmetric entered header ("No one-sided part"), and a tag
  "strip off centre" on a thickness row with the engine's reason as its tooltip.
- A feed is asked for the header only; a feed on a row of the spray bar stays case-file only.
- A feed with nozzle flows already in the case file is refused on the question before the engine
  refuses it.

*Not done.* The line shows the tilt without its sign, as the engine's sentence does. Reopening a
case the app built carries the engine's derived `layout` key on the header; the feed itself reads
back correctly. Whether a header feed reaches rows of the spray bar that have their own blocks was
not checked.

*For package 13.* An example fed at the near end with 6.8 % shows the one-sided line on every
checked pass. The three engine-made fixtures in `tests/fixtures/header_feed` must be remade
(`make_fixtures.py`) when the engine's result changes.

**A4 (package 13 as built), 2026-12-07.**

The example is `scenarios/band_diagnosis_machine_today.json` (case `machine_today_demo`), its
result `artifacts/band_diagnosis/machine-today-demo.result.json` and `.report.html`, made on
Python 3.12 by `python -m physicroll.band_cli scenarios/band_diagnosis_machine_today.json --out
artifacts/band_diagnosis`. The app lists it last under the worked examples of the set-up path
(`band_plain.SETUP_EXAMPLES`): eleven worked examples, no new way in, no front-page link, the
cause path's counts and the three revisions unchanged. The browser job has 89 tests.

*Differences from the package text.*

- The example is built on the along-coil example, not the set-up example: that one carries the
  along-coil block and the reel drives. Its `setup_check.sensitivity` is null, as there.
- The roll set makes `pass.work_roll_radius_m` 135.01 mm and `kinematics.backup_roll_diameter_m`
  735 mm (amendment A1, one source for each diameter).
- The two work-roll diameters and the date ground are in the case file only; the app does not ask
  for them and keeps them while the backup-roll answers stay.
- Added beyond the text: `tests/test_band_app_machine_today.py` (9 tests, in group h of
  `verify_tests.sh`) and `tests_browser/test_machine_today.py` (2 tests).
- Run time on the development machine, Python 3.12, as the app runs it: quick 26 s, detailed
  77 s (the recipe example, the slowest, 69 s and 136 s).

*Changed outside the package text.*

- `spray_rows.feed_flow_factors` forms its mean with `math.fsum`. The built-in `sum` rounds
  differently from Python 3.12 on, so the derived flow factors differed in their last digit
  between 3.10 and 3.12, against the function's own words. No committed result changes (the
  example and the three fixtures of `tests/fixtures/header_feed` hold the same values).
- `tests/test_band_app_typed.py`, two checks corrected on the owner's word (2026-12-07). One
  share written for a range is checked at each end against the number shown (the example is the
  first whose two shares differ below the digits shown: 0.908181 and 0.908198, "90.8 % of the
  limit"). `renderings` allows for the 6-digit rounding of a typed number as `shown` already
  did (a roll force of 3494995.2 N, typed 3495000, written "3.49 MN").

*Not done.*

- Python 3.10 does not remake the result byte for byte: about 11,000 stored numbers differ in
  their last digits (at most about 1e-6 relative; one count, `roll_gap_solves`, 92 against 93 and
  90). No status, verdict, word or hypothesis differs. The committed along-coil result behaves
  the same way (issue #67). Regenerate both on Python 3.12.
- The set-up result and the HTML report do not show `result.roll_set` (the backup rolls 4.2 %
  apart). It is in the result file and on the cause path.
- A range whose two ends round alike is written with both ("-23 to -23 kN per chock"): the
  engine's wording, left as it is (issue #88 holds the shorter explanations).

**A5 (end steps), 2026-12-07.**

All on the tree of package 13 (`212b995`), against `main` (`8af6f64`, the commit before
package 1).

- **E.1 (the suite).** Every `tests/test_*.py` module on Python 3.12 and 3.10: 224 modules,
  2,975 tests each, all pass; `scripts/smoke.py` and `scripts/check_installed_wheel.py` pass. The
  ten slowest modules (s on 3.12 / 3.10, three run at once): `test_transient_t2` 141 / 169,
  `test_transient_t2_two_reel` 120 / 149, `test_route_friction_closure` 63 / 91,
  `test_real_standstill` ≤ 50 / 60, `test_setup_check_sensitivity` ≤ 50 / 59,
  `test_band_roll_stack` ≤ 50 / 57, `test_setup_check_forces_range` 36 / 53, `test_benchmarks`
  ≤ 50 / 53, `test_band_setup_path` ≤ 50 / 53. None was split: the slow modules are tracked in
  issue 72.
- **E.2 (the committed results).** The twelve artifact pairs regenerated on Python 3.12 with the
  commands of `docs/band-diagnosis.md` section 4 (eleven scenarios and `--product-survey`) into a
  scratch folder: all 24 files are the committed ones byte for byte. `verify_additive.py -v` with
  its base set to `8af6f64`: "additive only"; hypotheses the same in all eleven results that
  existed there; `machine-today-demo.result.json` is the one new file (with its report, the two
  added paths of package 13). Added keys: 87, all of package 2 and nothing else:
  `width.roll_stack.cambers.ground_camber` in five results (along-coil, mill-data, recipe,
  set-up, forces), `camber_basis` on 80 set-up rows (21 each in along-coil, set-up and forces,
  17 in recipe) and `crown.ground_camber` on the along-coil block of along-coil and recipe. No
  list grew (the flag stays out of `flags`, amendment A1); no value changed. Of the eleven reports
  that existed at `8af6f64`, six are unchanged and five differ by insertions only: the flat-rolls
  sentence after the roll-stack heading (five reports, 365 characters each) and in the set-up
  table's notes (four reports, 354 characters each); nothing removed or changed (checked by a
  token and character diff, since each report is one long line).
- **E.3.** `python -m physicroll.limitations --check docs/limitations.md`: up to date (before and
  after the end-step edits).
- **E.4 (the pins).** From `band_plain` at `8af6f64` and at `212b995`: the cause path asks
  31 / 44 / 227 questions (224 before), 29 ask-first, 14 groups with 142 group questions (140
  before), two front-page cards. Pinned by `tests/test_band_app_header_feed.py`
  (`test_counts_move_by_the_two_questions`, all six) and by `CAUSES_COUNTS` and
  `test_two_cards_from_one_list` in `tests/test_band_app_setup.py`. `meta.questions` grows from 350
  to 358, by eight questions, none removed and the old order kept: `bur_diameter_other`
  (package 10); `bp_waits`, `ac_coil_mass`, `ac_standstill`, `ac_standstill_coolant`,
  `idle_rolls` (package 11, set-up only); `spray_feed_end`, `spray_feed_fall` (package 12). No
  test pins the total of 358; the tests compare `meta['questions']` with `band_plain.QUESTIONS`.
- **E.5 (gap study).** `docs/simulation-coverage-gaps.md` section 11: rows IA-1, IA-2, IA-3,
  IA-7, IA-11, IA-13 `BUILT`; IA-8 `BUILT_IN_PART` (a new status word, said in the section's
  intro: the set-up rows keep the half model and carry the full-length facts beside them, no
  search on the full-length model, open point O11); IA-4, IA-5, IA-6, IA-9, IA-10, IA-12, IA-14,
  IA-15 `NOT_BUILT`, "not planned (SPEC30 scope)", each with what a later brief would need.
- **E.6.** `verify_tests.sh` group h names all eight `tests/test_real_*.py` modules and the four
  app modules (`test_band_app_roll_set`, `test_band_app_between_passes`,
  `test_band_app_header_feed`, `test_band_app_machine_today`). The helper test
  (`tests/test_setup_check.py`, `test_verify_helper_lists_every_module`) globs `test_real_*.py`.
  The script's first comment line said "seven parallel groups" (now eight).
- **E.7.** The browser job (reviewer): 89 tests, green. SPEC28 E.7 is closed (SPEC28 A12). The
  guide `docs/band-app.md` matches the app in sections 2.6, 2.7, 11.10 and 11.11. Corrected in
  it: the data sheet and section 11.6 named three set-up folds of "Your mill" (now four, with
  "Between the passes"); section 11.1 listed three of the five worked examples of the set-up
  path (now all five, in the app's order); the result bar of a set-up result lacked "Proposed
  passes". `docs/band-diagnosis.md` section 4: the demo table gains the row of the eleventh
  worked example.
- **E.8.** `docs/dev/gap-implementation/README.md`: the `SPEC30.md` row says thirteen packages,
  all built, with the worked example; a row for `prototypes/real-machine/` and
  `prototypes/idealisations-audit/`; the status line; the `verify_tests.sh` row (eight groups,
  `test_real_*`); the `SPEC29.md` row names its amendments A5 and A6. No other stale count was
  found in `README.md`, `docs/*.md` or `packaging/README.md` ("eleven" worked examples and
  demos, 227 questions, 89 browser tests are current). Register row `L-APP-32` said finding
  causes "still asks 31 / 44 / 225 questions"; it now adds "227 since SPEC30 package 12".

*Not done.*

- `docs/band-diagnosis.md` section 4 said the committed files were "the output of these four
  commands" with the run times of four demos (older than this brief). Corrected after the end
  steps: twelve commands, with the run times of step E.2.
- E.9 (the pull request text) is written by the reviewer.
