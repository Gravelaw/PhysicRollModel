# SPEC29 — Thin gauges and the doubled pass, the second literature pass, and spray headers with mixed nozzle spacing

Repository `/home/user/PhysicRollModel`, package `physicroll`, branch
`claude/rolling-mill-stress-simulation-5kydfq`, planned against commit `8712ab0` (2026-12-06,
"SPEC28: amendment A7"). Status: **planned, not reviewed, not built.** Nineteen work packages,
built one at a time in the order given, each leaving the repository green. A coder reads section
R (rules), section 0 (what the planner verified) and section N (which research numbers may enter
the tool and how), then ONE package. Do not commit or push unless the owner asks.

**The frontend phase (SPEC28) has priority.** This brief is built after it or between its
packages. Packages 1 to 17 edit no file the frontend phase edits (`physicroll/band_app.py`,
`physicroll/band_plain.py`, `docs/dev/gap-implementation/app-page-sources/`, `tests_browser/`)
and can be built beside it. Packages 18 and 19 are the only ones that edit the app; they come
last and are kept thin.

Sources of every new fact: the two thin-foil notes
[`thin-foil-lowest-gauge.md`](../../research/band-screening-2026-11/thin-foil-lowest-gauge.md)
(cited `LG Part n`; source ids `LG-…`, `TF-…`) and
[`thin-foil-4-to-8-micron.md`](../../research/band-screening-2026-11/thin-foil-4-to-8-micron.md)
(cited `TF Part n`); the second literature pass
[`literature-second-pass.md`](../../research/band-screening-2026-11/literature-second-pass.md)
(cited `L2 <gap id>`; source ids `L2-…`) with its gap ledger
(`prototypes/literature-second-pass/gap-ledger.md`); the spray-header note
[`spray-headers-by-product.md`](../../research/band-screening-2026-11/spray-headers-by-product.md)
(cited `SH §n`; source ids `SH-…`, `SN…`); SPEC27 and SPEC28 with their amendments; the code at
`8712ab0` (cited `module.py:line` and function); what the planner ran (`[run, probe]`, scratch
folder only); and what this brief decides (`[SPEC29]`, `[D, SPEC29: analyst choice]`). The
research notes are model output. Every fact a package rests on was checked against the code
(section 0); where the notes and the code disagree, section 0.7 says so and the code holds.

## What is being built, in order

| # | Package | Source of the item | Size | Files (main) | Changes a committed result | Touches the app |
|---|---|---|---|---|---|---|
| 1 | Corrections to the repository's documents | issue 30 (seven understatements); issue 27 (TF Part 6, LG Part 7) | small | `docs/limitations.md`, `docs/simulation-coverage-gaps.md`, `docs/band-diagnosis.md`, research `README.md` | no | no |
| 2 | The gauge floors as one table; honest marking; range corrections | issue 27, rank 1 | small | new `thin_gauge.py`; `band_diagnosis.py`, `setup_check.py`, `recipe_search.py`, `band_products.py`, `recipe_rules.py`, `limitations.py` | yes: added keys; one list grows | no |
| 3 | Force records by gauge, with a mill-capacity reference | issue 27, rank 2; issue 30 (force records) | small | `thin_gauge.py`, `band_diagnosis.py`, `setup_check.py`, `foil_bite.py` (comment only) | yes: added keys | no |
| 4 | Thermal reference records: the heat split with its pass data; strip temperatures across the width with a closed zone | issue 30 | small | `bite_tribology.py`, `band_thermal.py` | yes: added keys | no |
| 5 | A published stack law for wound foil in the winding model | issue 30 (after research step N.R1) | small | `wound_roll.py`, `band_width.py`, `limitations.py` | no | no |
| 6 | Flow-stress references: battery-foil hardening values, softening in storage, two published bounds of the rate term | issue 30 | small | `band_products.py`, `recipe_rules.py`, `band_process.py` | yes: added keys | no |
| 7 | Benchmark: a published foil-mill set-up force model on its three printed passes | issue 30 (after N.R6) | medium | `benchmarks.py`, `tests/test_benchmarks.py` | no | no |
| 8 | Two catalogue products and the battery entry's one-side-bright note | issue 27, rank 1 (catalogue part) | small | `band_products.py`, `docs/thin-gauge-products.md` | yes: product survey only (lists grow) | yes, without editing app files (the product list grows) |
| 9 | Mixed nozzle spacing in the engine | issue 23 | medium | `roll_thermal.py`, `spray_rows.py`, `band_width.py`, `band_signatures.py`, `band_diagnosis.py`, `band_sensors.py`, `band_thermal.py`, `band_local.py`, `band_report.py` | no (bit-identical without a layout) | no |
| 10 | Typical spray headers per mill class, marked typical | issue 23 | small | `spray_rows.py` | no | no |
| 11 | Roll gap for single-sheet passes to an 8 µm strip, at two friction values | issue 27, rank 3 (a) | medium | `band_diagnosis.py`, `thin_gauge.py`, `setup_check.py`, `recipe_search.py` (identity only) | no (verified by regeneration) | no |
| 12 | The doubled pass as one strip of twice the gauge, marked an estimate | issue 27, rank 4 | medium | `thin_gauge.py`, `setup_check.py`, `recipe_search.py`, `recipe_record.py`, `band_diagnosis.py`, `band_survey.py`, `band_report.py` | yes: product survey only (added keys) | no |
| 13 | Single-sheet passes from 8 down to 6 µm | issue 27, rank 3 (b) (after N.R3) | small to medium | `chatter.py`, `foil_bite.py`, `halfspace_bite.py`, `band_diagnosis.py`, `thin_gauge.py`, `recipe_search.py` | no | no |
| 14 | Rule rows for the doubled pass; the particle statement in the pinhole rule | issue 27, rank 6; issue 30 (item 7) | small | `thin_gauge.py`, `setup_check.py`, `recipe_rules.py`, `band_products.py` | yes: added keys | no |
| 15 | Gauge measurement noise beside the thickness budget | issue 27, rank 7 | small | `band_sensors.py`, `setup_targets.py`, `setup_check.py` | yes: added keys | no |
| 16 | Flow stress for thin routes with an anneal step | issue 27, rank 8 | small to medium | `bite_tribology.py`, `band_process.py`, `recipe_search.py` | no | no |
| 17 | A plausibility band for the entered spray coefficient | issue 30 (after N.R2) | small | `band_thermal.py` | yes: added keys | no |
| 18 | App: thin gauges and the doubled pass on the set-up path | the app side of 2, 3, 11, 12, 13, 14, 15 | medium | `band_plain.py`, `06c_setup.js`, `tests/test_band_app_thin.py`, `tests_browser/` | no (view-model gains keys) | **yes** |
| 19 | App: spray header blocks, typical headers, the published stack law | the app side of 5, 9, 10 | small to medium | `band_plain.py`, `03_drawings.js` (label only), `tests/test_band_app_spray.py`, `tests_browser/` | no (view-model gains keys) | **yes** |

Not planned here, named as a dependency: **friction for thin passes from a mill log** (TF rank 3,
LG rank 5). It belongs to the replay phase (issue 21). Its target is stated by this brief: confirm
or replace the two friction pairs of package 11, per kind of pass, with friction backed out of a
logged thin pass (roll force with the roll-to-roll share taken off, strip width, roll diameter,
both speeds, both tensions).

Order of the research (LG Part 5.2): ranks 1 and 2 first (packages 2, 3), then 3 (a) (11), then 4
(12), then 3 (b) (13), then 6 to 8 (14 to 16). The literature items and the spray engine are
independent of that chain and are slotted where they are smallest and safest.

---

## Scope and the owner's decisions (fixed; not reopened here)

**Issue 27, gauges below 8 µm.** Both kinds of last pass are built, single sheet and doubled. The
floors are the research's (LG Part 5.1), gauge per sheet at the exit of the last pass:

| Kind of last pass | Build to | Cover, with a mark | Refuse, and say why |
|---|---|---|---|
| Single sheet (both sides bright) | 8 µm and above | 7 µm and 6 µm (6 µm to below 8 µm) | below 6 µm |
| Doubled (two sheets, one matt side) | 2 × 4.5 µm and above | 2 × 4.0 µm (4.0 µm to below 4.5 µm per sheet) | below 4.0 µm per sheet |

As a strip in the roll gap the two "build to" floors are strips of 8 and 9 µm; a pack of
2 × 4.0 µm is a strip of 8 µm. Only the single-sheet 6 to 8 µm needs a roll gap thinner than
8 µm (LG Part 5.2). Nothing below the "refuse" floors is solved, by any path.

**Issue 30, the second literature pass.** The items of L2 "Build items": a sourced default stack
law, battery-foil hardening values with a statement on softening in storage, two published bounds
of the rate term side by side, reference records (heat split with pass data, strip temperatures
across the width with a closed zone, two force-per-width records), a benchmark of a published
set-up force model, a plausibility band for the spray coefficient, a particle-size statement in
the pinhole rule, reading tasks, and corrections to the seven places where the repository's
documents understate what is published. Section N says, item by item, what may enter as a
default, what only as a reference, and what needs the source re-read first.

**Issue 23, spray headers with mixed nozzle spacing.** The owner's observation: on some mills the
nozzles are not all the same distance apart (their example: 40 nozzles, 18 about 26 mm apart and
22 about 35 mm apart). A row takes explicit nozzle positions or blocks of (count, spacing), may
cover part of the width, and takes a nozzle type (footprint, flow) per block; the checks that
compare band spacing with nozzle spacing use the real positions; typical headers per mill class
are offered as starting points and marked typical. The owner will describe their own header later
(where the fine block sits, rows, side, angles, nozzle types, zones): package 9 does not wait for
that and takes it as entered, in any order of blocks. The side of the roll is recorded per row
(cheap, section 0.5); the arc a row sprays stays out of scope (not cheap, section 0.5).

**Standing rules of the tool, kept by every package** (the honesty rules; called H1 to H7 below):

- **H1** A value from a screening model on synthetic data is never presented as a mill value.
- **H2** A published number enters as a default only with its source, read level, range and
  conditions; where it is weaker it is shown as a reference beside the tool's value, never used.
- **H3** Where the model is not credible the result says so and does not hide it.
- **H4** Nothing below the "refuse" floors is solved.
- **H5** A doubled pass treated as one strip of twice the gauge is marked an estimate everywhere
  it appears (result, report, app), is never the headline of a set-up check and is never counted
  among the limits within or outside.
- **H6** The cause-finding path's shortlist, scores and standings do not change unless a package
  says so and shows the change on the six worked examples (`battery-foil`, `bearing-order`,
  `lengthwise-bands`, `thin-gauge-chatter`, `realistic-header`, `mill-data`). No package of this
  brief changes them.
- **H7** No default stands for a mill value (SPEC25 L20). "Typical" values are labelled typical,
  with their sources, and never fill a mill input silently.

## Where this brief departs from the research, and why (verified in section 0)

1. **The force range by gauge does not replace the credibility gate.** TF rank 4 and LG rank 2
   replace the single 0.9 to 2.3 kN/mm range. In the code that range is a gate: a bite outside it
   turns the bite-dependent model evidence of the cause path NEUTRAL (`band_diagnosis.py:3761`,
   `_gate_not_credible`, called at `:2656` when the case bite is marked at `:4464`), removes rows from the gauge-trend and
   friction-stripe statements (`_apply_credibility`, `:3801`) and writes the reason text of the
   set-up check's model row (`setup_check.py:811`). Seven committed results carry marks from it
   (section 0.3). Package 3 adds the records by gauge beside the gate as added keys; switching the
   gate is open point O1, with the regeneration it needs.
2. **The half-space fallback applies below a 12 µm exit only.** TF rank 2 makes the reduced
   half-space model the fallback wherever the default foil model refuses a pass below 20 µm. The
   along-coil and recipe demos have states the default foil model refuses at the placeholder
   friction end on an 18 µm pass (SPEC27 section 0 item 7 (a)); a general fallback would fill
   those with half-space numbers and change committed results. Package 11 limits the fallback to
   exits below 12 µm, where the research shows the default model stops at the demo friction
   (`[run: sweep8]`, TF Part 2.2) and where no committed result has a pass (section 0.3). O2 holds
   the alternative.
3. **"Replace the synthetic demo hardening values" does not apply as written.** The battery-foil
   demo carries no hardening law (`scenarios/band_diagnosis_battery_foil.json`: `hardening` is
   null; so are the set-up, mill-data, recipe and along-coil scenarios). The only synthetic law of
   a demo is the lengthwise-bands demo's Voce law for AA3104-H19 can stock. Package 6 makes the
   published values a named reference set for 1xxx battery foil, offered and never defaulted
   (L-MAT-04: hardening parameters are never defaulted).
4. **The particle statement already exists in the code.** `band_products.PINHOLE_CONTEXT`
   (`band_products.py:7396`) holds the TM-LB15 statement, marked "context only, not used by the
   rule", and is not in the rule's output. Package 14 surfaces it in the pinhole rule's result;
   the further numbers of the L2 agent digest (55 to 83 µm, plant densities) wait for N.R8.
5. **The spray band is not comparable to the tool's coefficient as written.** L2 G-TH-01 says
   the derived 1 to 4.7 kW/m²K "contains the simulated 2.5 to 4.3 the tool compares with". The
   code already states that the published value is a wetted-patch average and the model's
   coefficient a circumferential mean, "not comparable" (`band_thermal.py:915`,
   `SPRAY_NOT_COMPARABLE_REASON`), and converts through the wetted arc where one is entered
   (`spray_basis`, `:934`). The band is a wetted-patch band too. Package 17 compares it only
   with the footprint-equivalent value where a wetted arc is entered, and shows it as a reference
   otherwise; and it waits for N.R2 (one of its three sources was not read).
6. **The battery entry's single-sheet span is kept, the floors are added beside it.** TF Part 6
   asks to move the catalogue's 9 µm single-sheet low end to 8 µm. Seven committed results copy
   that span (`product_check.envelope.single_sheet_gauge_m.low` = 9e-06 and its note, section
   0.3), so the change is not additive. BF-S18's statement is a dated source and is kept; package
   2's floors table carries the newer 8 µm; O6 holds the regeneration.
7. **The doubled rule rows live in the doubled-pass block, not in the reject register.** TF rank
   6 puts them in `reject_register.py`. A new register class adds a row to the per-pass table of
   every set-up result (section 0.3); a rule evaluated only inside the doubled-pass block of
   package 12 changes nothing else. Package 14 does that.
8. **Catalogue products are their own package (8).** Two new products move pinned counts (27 to
   29 in four tests), need full acceptance-limit records (`_validate_all`, `band_products.py:6304`)
   and change the product survey and what the app's product list shows. Kept apart from the
   floors (package 2) so that one stays small and engine-only.
9. **A doubled pass in the recipe is proposed with a stated rule.** TF rank 5 says "the recipe
   proposes the doubled pass instead of stopping before it". Package 12 adds it after the search,
   as an estimate row; the gauge before doubling comes from the entered route, or, without one,
   from the published reduction of a hard doubled pass (at most 50 % [LG-CN45B EX]) as the tool's
   rule (O5). The search itself is unchanged.

## What stays (every package)

- **Committed results change by added keys only, unless a package says otherwise.** For every
  package the expected difference is stated. `docs/dev/gap-implementation/verify_additive.py` run
  against the commit before the package reports added keys and grown lists only, and "hypotheses
  same" for every result. No package of this brief regenerates a demo with a changed value.
- **Reports change by inserted sentences only**, and only where the package says so; a `diff` of
  each regenerated `*.report.html` against the commit before shows insertions only.
- **The cause-finding path**: three steps; pinned counts 31 / 44 / 223 questions, 29 ask-first,
  14 groups, 139 group questions (`tests/test_band_app_setup.py:34`, `CAUSES_COUNTS`,
  `CAUSES_ASK_FIRST`, `CAUSES_GROUP_QUESTIONS`). No package adds a question to
  `band_plain.QUESTIONS`.
- **SPEC28's rules for what a user sees**: screenshots at 1366×900 and 390×844 (light, plus one
  dark per changed screen) for anything a user sees; the browser job (`tests_browser/`) stays
  green; the view-model is additive (SPEC28 R3: keys may be added, never removed, renamed or
  retyped; once SPEC28 package 3 is built, each addition is written into the schema files and
  raises `schema_revision`). That package was in progress in the working tree when this brief
  was written (`physicroll/_resources/schemas/band-app-check-v1.schema.json` and
  `band-app-meta-v1.schema.json` untracked; `band_plain.py`, `01_core.js`, `07_events.js`,
  `docs/limitations.md`, `verify_tests.sh` modified): packages 18 and 19 follow it as built.
- **The register** (`docs/limitations.md`): every new limitation or analyst choice gets a row;
  `python -m physicroll.limitations --check docs/limitations.md` exits 0 after every package;
  every new flag is mapped in `limitations.py` (test `test_every_flag_mapped_to_an_existing_row_or_informational`).
- **The engine stays standard library only**; Python 3.10 and 3.12.
- **The research notes are dated records** and are not edited (O18); corrections go into the
  register, the gap study and the guide.

## Out of scope, and why

- **Below the refuse floors**: nothing is solved, by any model or path (H4).
- **A two-sheet solver with an oiled interface; packs of three, four or six sheets; separation
  and slitting**: no published force model, no interface friction, no data (TF Part 4.2 rank 5;
  L2 G-RG-04 still open). More than two sheets is refused as "not modelled", with the sentence
  that this is the published route to 4.0 µm (LG Part 5.1).
- **Friction varying through the bite; the longitudinal elastic equations inside the no-slip
  zone**: a new solver without data to check (TF rank 2, out of scope).
- **Friction from a mill log**: the replay phase (issue 21).
- **Per-row spray arc around the roll**: the circumferential layout exists at header level
  (`width_model.circumferential_layout.spray_arcs`, `band_width.py:250`) but the roll model is a
  circumferential mean per row (`spray_rows.py:15`); tying a row to an arc needs the roll model
  to carry rows around the roll. Not cheap. The side of a row is recorded only (package 9).
- **Valve dynamics, pulse timing, a zone map tied to valves with two widths of shape-roll zone**:
  not published in numbers (SH §8.3, `spray_rows.py:38`).
- **A friction law against speed for aluminium in kerosene**: not found (L2 G-RG-01).
- **Reading tasks N.R4 (nip air film) and N.R5 (tail pinching)**: research steps for later
  phases; package 1 only rewords "not found" where the search found leads.

---

## R. Rules every package satisfies

- **R1 One package at a time**, in the order given; each leaves the repository green.
  "Green" for a package: its own test modules pass (`python3.12 -m unittest tests.<module>`, never
  the whole suite during a package); `verify_additive.py` reports what the package says;
  `python -m physicroll.limitations --check docs/limitations.md` exits 0.
- **R2 Contract check first** (ten minutes, every package): open the functions the package names
  in section 0.1 and confirm them; where a name or line moved, write the as-built name at the top
  of the hand back and use it. If a function the package builds on is missing, stop and report.
- **R3 Kept only when entered.** A new case input is added to the validated case only when the
  case enters it (the precedent of `tribology.speed_law`, SPEC25 A4 (e); `setup_check.recipe`,
  SPEC27 R5), so the `inputs` block of every committed result stays byte-identical.
- **R4 Tags.** This brief's tags are `[derived in SPEC29]` and `[D, SPEC29: analyst choice]`;
  `limitations.ANALYST_CHOICE_PATTERN` already catches `[D,`. A published number carries its
  source id and read level (`FT`, `EX`, `AB`, `VP`, `REC`) as the research note gives it, never
  upgraded.
- **R5 One source per number.** A value shown in a result names where it comes from: entered,
  published (id and read level), typical (id or "assumed"), the tool's rule, or the model. A bare
  number is a test failure.
- **R6 Shown where it matters.** A new sentence is rendered in the report and the app only where
  it changes what a reader should conclude (a pass below 8 µm, a doubled pass, a mixed header, a
  value outside a reference). The demos' reports change only where a package says so.
- **R7 Tests.** New test modules are named `tests/test_thin_*.py`, `tests/test_spray_layout*.py`,
  `tests/test_literature_*.py`, or `tests/test_band_*.py` for the app packages; each is named in
  `docs/dev/gap-implementation/verify_tests.sh`; the end steps extend the glob of
  `test_verify_helper_lists_every_module` (`tests/test_setup_check.py:578`) to the first three
  prefixes.
- **R8 Screenshots** (packages 8, 18, 19): 1366×900 and 390×844 of every new or changed screen,
  from the browser job's artifact; the owner or a reviewer writes notes on them before acceptance.
- **R9 Hand back.** What was built; deviations with reasons; the measured numbers the package
  asks for; the `verify_additive.py` output; new register rows; screenshots where R8 applies.
- **R10 No research number is upgraded.** A number section N marks "reference" never becomes a
  default, a limit or a block in this phase; one marked "re-read first" is not encoded until its
  research step is done and its hand back says what was read.

---

## 0. What the planner verified in the code, and what could not be verified

Read at `8712ab0`. Run only where stated, in a scratch folder with `PYTHONDONTWRITEBYTECODE=1`;
nothing in the repository was changed. The working tree was clean when read.

### 0.1 The contract (names and lines at `8712ab0`)

- **Gauge guards.** `chatter.BITE_MIN_EXIT_THICKNESS_M = 8e-6` and
  `HITCHCOCK_MIN_EXIT_THICKNESS_M = 2e-5` (`chatter.py:128-129`); `BitePass.validate` refuses an
  exit below 8 µm (`:152`). `foil_bite.EXTENDED_GAUGE_M = 2e-5` (`foil_bite.py:107`) marks the
  extended domain; `solve_mattress_bite` refuses below 8 µm (`:219`). The half-space model takes
  the same check through `foil_bite._check_inputs` (`halfspace_bite.py:805`, `_check`) and its cold
  start goes through the mattress model (`_mattress_start`, `:824`). `band_diagnosis.BITE_FLOOR_M`
  and `BITE_FLOOR_FLAG = 'EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR'` (`band_diagnosis.py:863-867`).
- **Model rule.** `_BiteCache` (`band_diagnosis.py:874`); `get` refuses below the floor, then
  'auto' falls back from the sheet model to the mattress model, 'auto_half_space' to the
  half-space model (`:1025-1056`). `NOMINAL_MODEL_ORDER` (`:1099`) is the same rule for one
  nominal solve; `NominalPassStates` (`:1108`) reads it (the recipe search's solves, L-RECIPE-01).
- **Force range and credibility.** `FOIL_LOAD_RANGE_N_M = (0.9e6, 2.3e6)` (`:2817`); the foil block
  copies it into `foil_regime.bite.reported_battery_foil_load_per_width_n_m` (`:3170`);
  `CREDIBILITY_OUTSIDE / INSIDE` and `CASE_NOT_CREDIBLE_FLAG` (`:3736-3738`); `_bite_credibility`
  (`:3774`, applied only to bites with `EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN`);
  `bite_credibility` (public, `:3789`); `_apply_credibility` (`:3801`); the gate on the cause path
  (`:4464-4467`). `setup_check.model_range` (`setup_check.py:794`) and `_fill_model_domain`
  (`:819`) write the 0.9 to 2.3 kN/mm reason and source. `recipe_search.py:915` uses the same
  range for tier M.
- **Doubled pass.** `band_diagnosis.DOUBLED_FLAG = 'DOUBLED_FINAL_PASS_NOT_MODELLED'` (`:2807`),
  the case's text and implications (`:3224-3283`: the bite is one sheet of the entered gauge).
  `reject_register.last_pass_doubled` (`reject_register.py:519`: entered
  `material.final_pass_doubled`, else the catalogue's `yes`/`no`; `either`, `inferred_yes`,
  `not_published` are "not known"). `setup_check.DOUBLED_FLAG = 'LAST_PASS_DOUBLED_NOT_CHECKED'`
  (`setup_check.py:99`); the route is checked to the pass before the doubled one
  (`:3606-3608`, `:3666-3670`). `recipe_search.DOUBLED_NOT_PROPOSED` (`recipe_search.py:123`),
  `_doubled_end` (`:457`), `resolve` (`:516`). `band_survey`: doubled rows read
  `DOUBLED_PASS_NOT_MODELLED` and carry no force key (`band_survey.py:751-756`).
- **Recipe product gauge.** `recipe_search.validate`: `final_thickness_m` in (8e-6, 0.01)
  (`:305-307`); `resolve`: "a product gauge above 8 µm" (`:553`). App: `band_plain.py:3391-3393`
  refuses a product gauge of 8 µm or less ("the roll-gap models of the tool stop there").
- **Pinhole tables.** `band_products.PINHOLE_LIMITS` (`band_products.py:7333`): GB/T 3198 bands
  "6.0", "6.5-7", "7-9", "9-12", "20-40" µm with read tag V; GB/T 33143 bands open below
  ("up to 10 µm"). `recipe_rules.pinhole_band` (`recipe_rules.py:217`, lower band at a shared
  end), `pinholes` (`:313`), `section` (`:568`). `PINHOLE_CONTEXT` (`band_products.py:7396`).
- **Catalogue.** 27 products (`band_products.products()`); `battery_collector_foil`
  `single_sheet_gauge_m` 9 to 20 µm [BF-S18] (`band_products.py:3032`); the mill-minimum
  statement "1×12 µm or 2×6 µm" [BF-S18, BF-S25] (`:4204`); `converter_foil` (`:3585`),
  `cigarette_liner_foil` (`:3645`), both `final_pass_doubled` 'yes'.
- **Spray.** `roll_thermal.SprayHeader` (`roll_thermal.py:230`): one `nozzle_pitch_m`,
  `first_nozzle_position_m`, one footprint; `nozzle_positions` (`:293`) builds equal spacing;
  `_profile` (`:329`) normalises each nozzle by `height = nozzle_pitch_m / w_eff` (`:343`).
  `spray_rows` (`spray_rows.py`): 1 to 4 rows per work roll, each with its own pitch and first
  position (`GEOMETRY_KEYS`, `:52`), `validate` (`:96`), `row_header` (`:178`), `layout`
  (`:220`). The pitch is read as one number in: `band_width.header_description` and
  `header_flags` (`band_width.py:987`, `:1000`; footprint over pitch); `_steady_section` ripple
  window (`:1720`); `position_tolerance` (`:3216`, a quarter of the pitch);
  `_positions` and `spacing_match` (`:3236`, `:3282`); `_fc_groups` and `_fc_row_groups`
  (`:4006`, `:4020`: zones by count, `round(cooling_zone_pitch_m / nozzle_pitch_m)`); the
  evidence facts and `_spacing_multiple` (`:7096`, `:7236`, used at `:7313` and `:7420`);
  `band_signatures.spray_coverage` (`band_signatures.py:908`); the coolant screen
  (`band_diagnosis.py:1466-1507`; with spray rows it is `NOT_ASSESSED_HEADER_OF_ROWS`);
  `band_sensors.nozzle_map` (`band_sensors.py:734`); `band_thermal.py:1118` (overlap);
  `band_local.py:251`; `band_report.py:1764` (row line "N at pitch").
- **Winding.** `wound_roll.RADIAL_LAWS = ('constant', 'ratio_of_hoop_modulus', 'pfeiffer')`
  (`wound_roll.py:58`), `validate_radial_law` (`:98`), `radial_modulus_pa` (`:119`); Pfeiffer form
  `E_r = K2*(P + K1)`; the module says "EACH NEEDS AN INPUT; there is NO default". Read by
  `band_width.py:5092` (`width_model.coil_winding.radial_law`).
- **Flow stress.** `band_process.HARDENING_LAW_KEYS` (`band_process.py:297`),
  `RATE_TEMPERATURE_KEYS` (`:303`), `validate_rate_temperature` (`:463`);
  `bite_tribology.schedule_flow_stress` (`bite_tribology.py:1734`, rate sensitivity zero; no
  anneal step). `recipe_rules.softening` (`recipe_rules.py:556`).
- **Heat.** `band_thermal.MEASURED_STRIP_SHARES = (0.33, 0.11)` (`band_thermal.py:33`) and
  `share_rows` (`:139`), whose basis strings read "measured high [PT-T16, abstract only, net
  balance]"; `bite_tribology.MEASURED_FOIL_STRIP_SHARE` (`bite_tribology.py:1218`);
  `PUBLISHED_SPRAY_HTC` (`band_thermal.py:35`); `footprint_equivalent_htc` (`:922`);
  `spray_basis` (`:934`), merged into the spray finding of `thermal_check` (`:1081`).
- **Gauge budget.** `setup_targets.pass_budget` (`setup_targets.py:420`), `totals` (`:459`);
  `band_sensors.validate_thickness_gauge` (`band_sensors.py:244`: no noise term).
- **Benchmarks.** `benchmarks.py`: `REFERENCE_KINDS` (`:89`), `CASE_IDS` (`:90`), the
  recorded-value rule (module docstring).
- **App.** `band_plain.QUESTIONS`; the 'doubled' question on the "What are you rolling?" step
  (`band_plain.py:607`); "Distance between nozzles" (`:806`, ask-first, group "Spray header");
  the rows question `width_model.spray_rows.rows` (`:1633`, a list question with fields) and
  `_row_to_case` (`:2679`); `Field` kinds 'number', 'text', 'choice', 'yesno', 'numbers'
  (`:187-198`); the page's list editor already renders 'numbers' fields
  (`02_questions.js:237`). The product list comes from the catalogue (`band_app.py:586`,
  `_products`), so new products appear without an app edit.

### 0.2 Tests that pin what this brief touches

| What | Test |
|---|---|
| recipe product gauge bound | `tests/test_recipe_search.py:137` ("final_thickness_m must be in (8e-06") |
| tier M reads the range | `tests/test_recipe_search.py:351` |
| floor flag | `tests/test_band_extended_domain.py:45, :55, :103`; `tests/test_band_foil_demo.py:74` |
| doubled flag in the engine | `tests/test_band_foil.py:790` |
| doubled rows of the survey (no force key) | `tests/test_band_survey.py:76-88` |
| pinhole band labels and boundaries | `tests/test_recipe_rules.py:160-183` (GB/T 3198 "6.5-7 µm" holds 6.5 µm; GB/T 33143 "up to 10 µm") |
| catalogue counts | `tests/test_band_products.py:122` and `:467` (27); `tests/test_reject_limits.py:84, :357, :360` (27); `tests/test_band_products.py:155` (single-sheet low 9e-6) |
| cause-path counts | `tests/test_band_app_setup.py:34-36`, `tests/test_band_app_recipe.py:124`, `tests/test_band_app_along_coil.py:223` |
| flags mapped in the register | `tests/test_limitations_register.py:71` |
| verify helper lists modules | `tests/test_setup_check.py:578` |

### 0.3 What the committed results carry (read from `artifacts/band_diagnosis/*.result.json`)

- **Credibility marks** (`foil_regime.extended_bite_domain.passes[]`): F2 30 → 18 µm at 1.536
  kN/mm INSIDE in six results (1.958 in the forces demo, 1.288 for the recipe's P4); ALT2
  25 → 12 µm at **6.188 kN/mm OUTSIDE** in six results. `case_bite_credibility` INSIDE in the
  along-coil, recipe, set-up and forces demos. No committed result has a pass with an exit below
  12 µm; no schedule row is refused by a roll-gap model.
- **`material.final_pass_doubled`**: false in seven scenarios, null in one; no committed result
  has a doubled last pass. Every demo with a product uses `battery_collector_foil` (catalogue
  'either').
- **`product_check.envelope.single_sheet_gauge_m`** (low 9e-06, BF-S18 note) in seven results.
- **`recipe_checks`** in five results (along-coil, mill-data, recipe, set-up, forces), final gauge
  12 µm, standards GB/T 33143 and T/ZZB 2638; GB/T 33143 `uncovered` = ["above 20 µm …"]. The
  report does not render `uncovered` (grep of `band_report.py`).
- **Spray.** Every scenario with a width model uses one 52 mm header, no spray rows,
  `cooling_zone_pitch_m` 0.104. Observed band positions are entered in battery-foil (2),
  lengthwise-bands (3), mill-data (2) and realistic-header (2): the spacing and position evidence
  of four of the six worked examples reads the pitch.
- **Heat.** The partition rows' basis strings say "abstract only" in the results that carry
  `width.thermal_sensitivity`.

### 0.4 A probe of the two foil models at the floor `[run, probe]`

Mill of the battery-foil demo (work roll radius 0.135 m), width 1 m, 185 MPa, tensions 38 and 42
MPa; CPU seconds of one half-space solve beside:

| Pass | Friction | Default foil model, kN/mm | Half-space model, kN/mm (slip; s) |
|---|---|---|---|
| 13.8 → 8 µm | 0.015 / 0.02 / 0.03 | 1.08 / 3.47 / refused | 1.93 (0.35; 1.1) / 4.35 (0.39; 0.9) / 15.47 (0.42; 1.4) |
| 12 → 8 µm | 0.015 / 0.02 / 0.03 | 0.88 / 2.84 / refused | 1.55 / 3.33 / 11.16 |
| 18 → 9 µm (one strip of 2 × 9 → 2 × 4.5 µm) | 0.015 / 0.02 / 0.03 | 1.08 / 2.49 / refused | 1.90 (0.40) / 4.40 (0.47) / 16.15 (0.53) |
| 12.1 → 7 µm | 0.02 | refused: below 8 µm | refused: below 8 µm (the same guard) |

This reproduces the research's numbers (TF Part 2.2; LG Part 4.3) and shows: the half-space model
starts cold at friction 0.03 where the default model refuses (friction continuation); a solve
costs about 1 s; the forward slip of thin half-space solutions is 0.3 to 0.53, at and above the
0.4 where the set-up check's friction-against-speed row reads `NOT_ASSESSABLE` (SPEC27 A5) and the
0.5 where the kinematics use zero slip (`SLIP_KINEMATICS_LIMIT`, `band_diagnosis.py:856`).

### 0.5 Spray: what is cheap and what is not

- **Mixed spacing is cheap where positions are built.** Every consumer gets positions from
  `SprayHeader.nozzle_positions` or reads one pitch; the list in 0.1 is complete for
  `physicroll/` (grep of `nozzle_pitch_m` and `nozzle_positions`; `band_plain.py` and
  `band_survey_mills.py` read it for display and presets). A layout entered as positions or
  blocks replaces the equal-spacing builder in one place; the consumers that read one pitch get a
  layout-aware helper each.
- **The normalisation must change with the layout.** `_profile` gives each nozzle the height
  `pitch / w_eff`, so a healthy equal header averages 1. With mixed spacing and equal nozzles the
  fine block gets more liquid per metre of barrel (26 mm against 35 mm: 1.35 times, SH §7); the
  normaliser becomes the flow per metre over the header (package 9).
- **The side of a row is cheap**: one validated word per row, echoed in the result and the
  report; the model does not read it.
- **The arc of a row is not cheap** (Out of scope).
- **The drawing already takes the real positions.** The page draws the nozzles from the server's
  positions (`band_plain.py:4338-4374`, `_spray_rows_layout`; `03_drawings.js:243`
  `nozzlesOf`); only its "pitch" label reads one number.
- **The rows editor already takes lists of numbers** (`Field` kind 'numbers'), so blocks can be
  entered as fields of the existing rows question: no new question (package 19).

### 0.6 The app

- The set-up path has two steps, "What are you rolling?" and "Your mill" (`band_plain.SETUP_STEPS`,
  `:9774`). The kind of last pass is asked on the first ('doubled', `:607`). The recipe's
  questions are in `RECIPE_QUESTIONS` (`:2242`), outside `QUESTIONS`.
- The cause path's counts are pinned (0.2). A package that needs a new input adds a field to an
  existing list question, a choice to an existing choice question, or a question to a separate
  table that is not in `QUESTIONS` (SPEC27 A6), and says which.

### 0.7 Where the research and the code disagree (the code holds)

| Research says | The code at `8712ab0` |
|---|---|
| `band_plain.py:3380` holds the 8 µm product-gauge check (TF Part 2.4) | `band_plain.py:3391-3393` |
| `band_diagnosis.py:3779` applies the range (TF Part 2.2) | `:3781` inside `_bite_credibility` (`:3774`) |
| `band_products.py:2945` single-sheet span; `:7340`, `:7352` pinhole tables (TF Part 6) | `:3032`; `PINHOLE_LIMITS` at `:7333` |
| "replace the synthetic demo values of the battery-foil demo" (L2 build item 2) | that demo has no hardening law (Departures, 3) |
| "a particle-size statement in the pinhole rule" (L2 item 7) | the statement exists as `PINHOLE_CONTEXT`, not in the rule's output (Departures, 4) |
| the spray band "contains the simulated 2.5 to 4.3 the tool compares with" (L2 G-TH-01) | the tool marks that comparison "not comparable" (Departures, 5) |
| L-HEAT-02 "abstract only" (L2 contradictions) | also in result strings: `band_thermal.share_rows` (`:142-144`); fixing those strings is not additive (package 4) |
| Stone's formula "from memory", 15 % lower than printed (TF Part 6) | `foil_bite._stone` (`:584`) drives the flag `BELOW_STONE_MINIMUM_THICKNESS_CONTEXT_ONLY` in committed results; the printed form would move flags (package 3, O7) |

### 0.8 Not verified

- No full `diagnose()` run of a thin or doubled case was made for this brief; the research's runs
  are cited (TF Part 2.2: the lean set-up path on 8 µm; a full set-up run above 100 s was
  stopped). Package 11 measures.
- The roll stack (`band_roll_stack.kiss_onset`) on a thin pass: needs a roll gap; not run.
- The research's figure readings (L2-OND20, L2-TAN09) and the damaged copies (L2-WAN97, L2-YIN03)
  could not be checked here: no source text is in the repository (L2 "Files": the papers were
  not kept). Section N says what that means for each.
- Whether `verify_additive.py` copes with a key added inside a list element of equal length (it
  walks equal-length lists element by element: yes, read; not run).
- How SPEC28 packages 8 to 10 will name view-model ids for the set-up result; packages 18 and 19
  follow what is built then.

---

## N. Research numbers: what may enter the tool, and how

"Default" = used when nothing is entered, with source, range and conditions shown (H2).
"Reference" = shown beside the tool's value, never used in a computation or a verdict.
"Rule" = a published practice the tool marks against (never blocks unless the owner says).
"Re-read first" = not encoded until the named research step is done.

| Item | Source, read level | Judgement | Reason |
|---|---|---|---|
| The floors (8 / 6–8 / <6 µm single; 4.5 / 4.0–4.5 / <4.0 µm doubled) | producers' and builders' pages VP; standards EX; patents EX (LG Part 5.1) | **scope table** (the tool's own rule of what it solves, marks and refuses), each cell with its evidence level | a scope decision of the owner on the research's reading; not a physical limit |
| Mill capacity about 3 to 6 kN/mm | builders' pages VP, widths assumed `[derived]` (LG Part 2.1) | **reference** | derived from vendor force and width ranges; an entered mill force limit stays the limit |
| Printed thin-pass forces (TF-CN1207, LG-CN45B single and doubled, TF-CN1048, PK-S16, PQF-CN102, TF-CN1028) | patents EX, thesis FT; width assumed in four of seven (LG Part 4.3) | **reference records**, each with what it lacks | set-up tables, not logs; load-cell totals include the roll-to-roll share |
| L2-EP152: 1000 and 550 N/mm of barrel at 40 → 20 µm, rolls 165 mm | patent FT | **reference record** | per barrel length, not per strip width: a lower bound on force per strip width `[derived]`; backup rolls changed between the two |
| L2-YIN03: 1280 to 1300 kN on 1010 mm, 85 → 45 µm | journal FT (text mirror) | **reference record**, with the unit note | the table header reads MN; kN is inferred `[derived]` |
| L2-WAN97: three measured passes of 1100, 0.40 to 0.11 mm, with tensions, 840 mm | journal FT (text mirror) | **benchmark reference** (MEASUREMENT) | the measured rows are legible; roll radius and friction are not printed |
| L2-WAN97 set-up model (Q regression, λ, Hitchcock constant) | same | **re-read first** (N.R6) | the Q coefficient is printed once as 9.603 and once as 8.603 |
| Friction pairs 0.015/0.02 (hard) and 0.02/0.03 (soft) for thin passes | the tool's models fitted to printed set-ups `[run: bounds, bounds2]` (LG Part 4.3) | **second evaluation point**, labelled "model fit to printed set-ups, not measured"; never the case's friction | fits with assumed width, radius and flow stress |
| One strip of twice the gauge | LG-CN45B EX (equal printed forces for 19 → 9 and 2 × 9 → 2 × 4.5 µm); models within 12 to 22 % `[run]` | **assumption, marked estimate** (H5) | one patent's set-up table, not a test |
| Hard doubled pass at most 50 % | LG-CN45B EX | **rule** (mark) | one patent's claim |
| Partner sheet at most 6.5 µm for a 4.5 µm sheet | TF-CN2022 EX | **rule** (mark) | one patent |
| Width at 4.5 µm up to 1050 to 1350 mm | LG-GB22642 EX, LG-CHAL VP | **rule** (mark) | standard extract and vendors |
| GB/T 3198-2020 pinhole table (the four corrected bands, "by agreement" below 6 µm) | TF-GB3198 EX | **published limit**, tag EX | the standard's text read as an extract (better than the V transcription it replaces) |
| GB/T 33143-2022 band starts at 8 µm | BF-S1 (scope of the standard) | **published limit** | the standard's scope |
| GB/T 22642-2008: 4.5 to 9 µm, ±6 % at 5 µm and below, elongation ≥0.5 % by agreement | LG-GB22642 EX, tables partly garbled | **catalogue span and tolerance**, tag EX with the garbled note; the H18 strength is **not entered** (not legible) | read level |
| Pinhole counts at 4.0 to 5 µm (vendors' doubling table; producers' claims) | VP, EX | **reference** | vendor tables and claims |
| PK-S3: about 10 pinholes per dm² at 6.35 µm 8079 | FT | **reference count** | one measured route |
| TM-LB15 particles (2 to 3 µm do not perforate; tens of µm do) | repository's own reading EX | **context statement** in the rule's output (already worded in `PINHOLE_CONTEXT`) | a pilot rolling study, not a limit |
| TM-LB15 further numbers (55 to 83 µm; 70 / 18 / 1 per 10 000 m²) | L2 agent digest, not read by the researcher | **re-read first** (N.R8) | not checked against the paper |
| Gauge noise ±0.10 µm; ±0.05 % or ±0.1 µm | TF-IMS VP, LG-GAU VP | **reference** | vendor figures |
| Temper anneal 120 °C, 15 h, 200 → 180 MPa before a hard doubled pass | LG-CN45B EX | **reference** | a patent's claim |
| Stack law `E_r ≈ 35 + 75 P` (MPa) loading, 13 µm 8079, 0.4 to 3.8 MPa (to 7 MPa on 54 mm) | L2-OND20 FT, **figure read by eye** | **default after N.R1** (digitise Fig. 7), within its stated pressure range and near its gauge, with the mark "one measured law, one gauge, oily 8079 foil"; until N.R1 it is offered as a named law, not a default (O8) | a full-text measurement; the numbers are a by-eye fit |
| Unloading 4 to 6 times stiffer | L2-OND20 FT (figure) | **reference** | the winding model has no unloading |
| FAN22: proof stress 172 / 183 / 196 MPa and tensile 186 / 215 / 223 MPa at strains 3.65 / 4.75 / 5.73 (1060 with 0.04 % Cu, 13 µm); ten variants at strain 4.75: 169 to 211 MPa | L2-FAN22 FT, printed tables | **published reference values**; a law fitted to them is `[derived in SPEC29]` and offered as a named preset, **never a default** | printed tables are solid; L-MAT-04: hardening is never defaulted |
| FAN22: 3 to 5 % loss of proof stress in 4 to 16 days at room temperature | L2-FAN22 FT, printed table | **sourced statement** in the softening rule (context, not a limit) | printed table; two alloys |
| Rate term: C = 0.004 to 0.008 (1100-H14, 3003-H24, to 1e3 /s) | L2-TAN09 FT, **Fig. 11a read by eye** | **reference** | figure reading |
| Rate term: a1 = 0.0309 (1100), 0.0173 (1060) | L2-WAN97 FT, columns legible (the fourth is damaged and not used) | **reference** | test range and temper not stated |
| Rate term: m = 0.027 (16 µm 1235-H18, 1e-5 to 1e-2 /s) | TM-LB1 (in the repository) | unchanged (an input the user may enter) | — |
| Heat split 0.111 to 0.332, six coils, with the pass data | L2-YIN03 FT (text mirror; nozzle table damaged) | **reference record**; the demos' 0.22 stays | a net balance after cooling, a lower bound on the share the strip receives `[derived]` |
| Closed cooling zone: 7 to 10 K hotter strip at the exit, 85 → 45 µm, 5 to 6 m/s | L2-YIN03 FT | **reference record**; a comparison with `width.local_state` waits for N.R7 | which nozzles were closed is in the damaged table |
| Forward slip 6.0 to 6.9 % from YIN03's two speeds | `[derived]`; the source's labels contradict mass flow | **not used**; the register says both readings exist | not settled |
| Spray band 1 to 4.7 kW/m²K on the wetted patch | `[derived]` from SN4 (EX through a search extract), SN16, L2-YAM60 (REC, not read) | **re-read first** (N.R2), then **reference** compared only through the wetted-arc conversion | one source unread; basis not the model's |
| Typical headers (52 mm; two rows 52 mm at 31.6 l/min; 30 l/min; 26/52/26 mm can stock) | SN14 FT, SH-4 FT, SN6 VP, SH-1 EX; standoff 0.13 m and 10 l/min **assumed** (SH §8.2) | **typical, offered as a starting point**, never a default, each value tagged published or assumed | literature practice by mill class; nothing is product- or plant-specific (SH §1.3 finding 6) |

### Research steps (not code; each named in the package that waits for it)

- **N.R1** Digitise Fig. 7 (and the 54 mm stack curve) of L2-OND20 (open PDF, METAL 2020,
  10.37904/metal.2020.3583); fit `K1`, `K2` of the Pfeiffer form on loading; state the pressure
  range and the residual. Before package 5 sets a default.
- **N.R2** Read L2-YAM60 (10.2493/jjspe1933.26.461), SN16 and SN4's result table in the source;
  restate the band with its basis. Before package 17.
- **N.R3** Read the open minimum-thickness papers (PLoS ONE 10.1371/journal.pone.0106637; the
  ISIJ International papers of 2018 and 2024; the Metals paper of 2026; L2 G-RG-07). Before
  package 13 moves the single-sheet floor of the roll gap below 8 µm.
- **N.R4** Read the nip air-film papers (1997, 2002; L2 G-SH-04). Before G10 is taken further;
  no package here.
- **N.R5** Read Cometa et al. 2022 (10.1002/srin.202100812) on pinching. Before TR-TAIL is kept as
  "not buildable" (the recipe's fixed no-model cell, L-RECIPE-08); no package here.
- **N.R6** Re-read L2-WAN97 (the Q coefficient, the flow-law table header, the strain definition
  and the temper). Before package 7 encodes the published model.
- **N.R7** Re-read L2-YIN03's nozzle-state table. Before any comparison with `width.local_state`;
  not in this brief.
- **N.R8** Read TM-LB15 in full for the perforating particle sizes and the plant densities. Before
  package 14 quotes them (it quotes only the repository's existing statement).

---

## Package 1 — Corrections to the repository's documents (small)

**Header:** documents only. No code, no result, no app.

**Source.** L2 "Where this reading contradicts or qualifies the repository's documents"; TF Part
6; LG Part 7.

**Scope.** The seven places where the documents understate what is published, two
qualifications, and the thin-foil wording. Each row says what is found, with source and read
level; nothing is called validated.

| Where | Today | Corrected to |
|---|---|---|
| `L-COIL-09`; gap study rows for winding (G9) | no published stack law for aluminium foil | one measured law for 13 µm 8079 foil, oily, by figure [L2-OND20 FT]; other gauges and oils not measured; the law is not yet in the tool (package 5) |
| `L-HEAT-02`; gap study row of the heat partition | 0.11 to 0.33 "abstract only" | full text read: 85 → 45 µm, 1010 mm, 5.0 to 6.4 m/s, 1280 to 1300 kN, net balance with the coolant counted to the roll; a closed zone gives 7 to 10 K [L2-YIN03 FT]; the flatness with it is not given |
| `L-MAT-01`; gap study row B1 | the rate sensitivity was measured five decades below rolling rates | true of TM-LB1; two more sources to 1e3 /s and a plastometer law; they disagree by three to seven times [L2-TAN09 FT (figure), L2-WAN97 FT] |
| `L-MAT-04`; gap study row B2 | no hardening curve of foil alloys to large strain | three points to strain 5.7 for 1060 with copper, ten at 4.75 [L2-FAN22 FT]; nothing tabulated for 8011, 8079, 8021, 1235 |
| `docs/band-diagnosis.md` where it cites the spray coefficient search (and the register's analyst-choice row "spray coefficient for kerosene sprays") | no measured coefficient for kerosene on a roll | still none published; a mill builder measured kerosene sprays in 1985, unpublished [TR-COL89 reference list, EX] |
| gap study row TR-TAIL | no pinching model for cold strip or foil was found | not found for foil; an open experimental study for steel (2022) and a 2019 paper exist, not read (N.R5) |
| gap study row G10 | no nip film formula in the reports | three open web-handling papers with a nip roller (1995, 1997, 2002), not read (N.R4) |
| `L-BITE-14` (qualification) | 0.9 to 2.3 kN/mm for passes below 20 µm | not contradicted; the range depends on the roll: 0.55 to 1.0 kN/mm of barrel at 20 µm on 165 mm rolls [L2-EP152 FT]; 1.27 to 1.29 kN/mm at 45 µm [L2-YIN03, computed] |
| AS-MAT90 slip (qualification), in the gap study | foil forward slip "generally 10 to 15 %" | if YIN03's speeds are roll and strip speed the slip is 6.0 to 6.9 % `[derived]`; the source's labels contradict mass flow; not settled |
| Guide 3.3 and 10.1; `L-BITE-12`, `L-BITE-13` | the foil model "accepts an exit gauge down to 8 µm" | the guard is 8 µm of strip in the roll gap, which a 2 × 4.0 µm pack meets; at the demo friction (0.03) the default foil model's solved range ends near 11 µm [TF Part 2.2, run] |
| `docs/research/band-screening-2026-11/README.md` | — | one line per correction, pointing at the register rows (the dated notes are not edited, O18) |

**Must not change.** Any code, result, report or test. The register's ids.

**Acceptance.** `python -m physicroll.limitations --check docs/limitations.md` exits 0;
`tests/test_limitations_register.py` passes; every corrected row names its source and read level;
a reviewer reads the table above against the edited rows.

**Size.** 80 to 150 lines of documents. **Beside SPEC28:** yes (docs only; `docs/limitations.md`
is shared with SPEC28's L-APP rows: different area, a textual merge at most).

---

## Package 2 — The gauge floors as one table; honest marking; range corrections (small)

**Header:** additive. New module; added result keys; two pinhole tables corrected.

**Source.** TF rank 1 (a) to (e); LG Part 5.1 and the rank-1 row of Part 5.2.

### Reuse and new

| New or changed | File | What |
|---|---|---|
| `FLOORS` | new `physicroll/thin_gauge.py` | one data table: two kinds of pass (`single_sheet`, `doubled`), three levels each (`build`, `cover_marked`, `refuse`), the gauge per sheet at each threshold, the evidence line and sources of LG Part 5.1, and the sentence of each level. The 8 µm strip guard of the roll gap is a separate constant here (`ROLL_GAP_REACH_M = 8e-6`; package 13 lowers it for one model) |
| `floor_level(gauge_per_sheet_m, kind)` | `thin_gauge.py` | `('build' | 'cover_marked' | 'refuse', sentence, sources)`; `kind` 'not_known' below 8 µm returns `NEEDS_KIND` with "enter whether the last pass is doubled" |
| `strip_gauge_m(gauge_per_sheet_m, kind)` | `thin_gauge.py` | the gauge in the roll gap (twice the sheet for a doubled pass) |
| `bite_source(bite, bite_error)` | `thin_gauge.py` | one of three: `DEFAULT_FOIL_MODEL`, `SECOND_FOIL_MODEL_ONLY_UNVALIDATED`, `NO_ROLL_GAP`, with its sentence (TF rank 1 (a)) |
| foil block | `band_diagnosis.py` (the block that builds `foil_regime`, `:3150-3300`) | added keys: `foil_regime.gauge_floor` (the case pass: kind from `reject_register.last_pass_doubled`, level, sentence) and, per entry of `extended_bite_domain.passes` and `schedule_bites`, `bite_source`. The floor text of a doubled case (`:3270-3283`) gains one sentence: the 8 µm guard is of the strip; a pack is estimated in package 12 |
| model row | `setup_check.model_range` and `_fill_model_domain` (`setup_check.py:794`, `:819`) | added key `gauge_floor` on the model-domain row; the row's status and reason strings unchanged |
| product gauge | `recipe_search.validate` (`:305-307`) | `final_thickness_m` accepted in [4.0e-6, 0.01) (the lowest floor of any kind); `resolve` (`:553`) applies `floor_level` with the kind from `last_pass_doubled`: refuse below the refuse floor (the floors' sentence as the "missing" line), `NEEDS_KIND` below 8 µm with the kind not known, a single sheet at 6 to below 8 µm reads "covered with a mark; the roll gap reaches 8 µm today (`ROLL_GAP_REACH_M`)" and is not proposed until package 13 |
| GB/T 33143 | `band_products.PINHOLE_LIMITS` | first band `8-10 µm` (low 8 µm), `uncovered` gains "below 8 µm (the standard's scope starts at 8 µm)" first |
| GB/T 3198 | `band_products.PINHOLE_LIMITS` | bands from the standard's text [TF-GB3198 EX]: "above 6.0 to 6.5 µm: 400 / 600 / 1000"; 6.5 µm moves to that band (the band "6.5-7" becomes "above 6.5 to 7"); "above 12 to 18 µm: 10 / 30 / 50"; "above 18 to 20 µm: 3 / 20 / 30"; "4.0 to below 6.0 µm: by agreement"; read tag V → EX, `read_note` says which bands come from where |
| "by agreement" | `recipe_rules.pinhole_lookup` | new status `BY_AGREEMENT_NO_NUMBER` (a band without a number); its sentence; not `NOT_COVERED`, no limit assumed |
| flags | `limitations.py` | new flags mapped: `GAUGE_FLOOR_COVERED_WITH_MARK`, `GAUGE_BELOW_FLOOR_REFUSED`, `LAST_PASS_KIND_NEEDED_BELOW_8_UM` → L-THIN-01 |

### What a committed result changes (exact)

- Added keys: `foil_regime.gauge_floor` and `bite_source` on each extended-domain and schedule
  entry (battery-foil, mill-data, realistic-header, set-up, along-coil, forces, recipe); the set-up
  model rows' `gauge_floor` (set-up, along-coil, forces, recipe).
- One list grows: `recipe_checks.pinholes.standards[GB/T 33143].uncovered` gains "below 8 µm …"
  in front, in five results (a grown list, accepted by `verify_additive.py`).
- Reports: byte-identical (R6: the floor sentence is rendered only for a pass below 8 µm or a
  doubled pass; `bite_source` only when it is not the default foil model).

### Must not change

Every roll-gap number; the credibility marks; any hypothesis; the recipe search on the demos
(product 18 µm); the battery entry's `single_sheet_gauge_m` (O6).

### Acceptance: tests (`tests/test_thin_floors.py` new, under 10 s, no `diagnose`)

- `floor_level` at every threshold and just beside it, both kinds (8.0, 7.999, 6.0, 5.999 µm
  single; 4.5, 4.499, 4.0, 3.999 µm doubled), and `NEEDS_KIND`.
- Recipe: 8 µm accepted for a single sheet (closed); 7 µm single reads "covered with a mark,
  not proposed: the roll gap reaches 8 µm"; 5.5 µm single refused with the floors' sentence;
  4.5 µm accepted for a doubled product with a route that ends with the doubled pass; 3.9 µm
  refused for any kind; `tests/test_recipe_search.py:137` updated to the new message.
- Pinholes: `tests/test_recipe_rules.py:170-183` updated: GB/T 3198 at 6.5 µm → the band
  above 6.0 to 6.5 (400 / 600 / 1000); at 15 µm and 19 µm → the new bands; at 5 µm →
  `BY_AGREEMENT_NO_NUMBER`; GB/T 33143 at 7 µm → `NOT_COVERED`, at 8 µm → "8-10 µm".
- `verify_additive.py`: added keys and the one grown list only; hypotheses same.

### Documentation

Register: new area **2.16 "Thin gauges and the doubled pass"**, `L-THIN-01` (the floors table: a
scope rule from published reports, the evidence level of each cell, what each level does);
`L-BITE-13` amended (the guard is of the strip). Guide 3.3 and 10.1 (the table, the three roll-gap
sources). `docs/thin-gauge-products.md` (the two corrected pinhole tables).

**Risks.** `last_pass_doubled` reads 'not known' for the battery product ('either'): a 7 µm
battery product gauge asks for the kind; the message must say why. **Size:** 350 to 500 lines.
**Beside SPEC28:** yes. The app's own 8 µm check stays until package 18; meanwhile the engine
accepts 8 µm and the app does not (said in the hand back).

---

## Package 3 — Force records by gauge, with a mill-capacity reference (small)

**Header:** additive. The credibility gate is unchanged (Departures, 1).

**Source.** TF rank 4; LG Part 5.2 rank 2 and Part 4.3; L2 G-RG-02 (EP152, YIN03, WAN97).

### Reuse and new

| New | File | What |
|---|---|---|
| `FORCE_RECORDS` | `thin_gauge.py` | one record per published pass: kind (single, doubled, four sheets), entry and exit gauge per sheet and of the strip, force as printed, width (printed or assumed, with the assumed range), force per strip width (or per barrel length for EP152, said), roll diameter where printed, alloy and temper, source id and read level, and "lacks" (TF Part 3.1; LG Part 2.2, 2.3, 4.3; L2 G-RG-02). Includes the two trade pages behind today's 0.9 to 2.3 kN/mm (S3, S4) as records |
| `GAUGE_CLASSES` | `thin_gauge.py` | strip exit gauge classes `[D, SPEC29: analyst choice]`: below 10 µm, 10 to 13 µm, 13 to 20 µm, 20 to 50 µm |
| `MILL_CAPACITY_N_M = (3e6, 6e6)` | `thin_gauge.py` | reference only, "derived from builders' force and width ranges [LG-HY VP, LG-VIG VP; derived]" |
| `force_records_view(strip_exit_m, kind, force_per_width_n_m)` | `thin_gauge.py` | the records of the pass's class and kind; `position`: inside, above or below their span (`INSIDE_PRINTED_RECORDS`, `ABOVE_PRINTED_RECORDS`, `BELOW_PRINTED_RECORDS`, `NO_RECORD_FOR_THIS_CLASS`), the count of records, how many have a printed width, and the line "printed forces are load-cell totals; with the rolls touching beside the strip part of the load passes roll to roll (L-BITE-15): force per strip width is an upper bound on the strip's share" ; and against the mill-capacity reference (`ABOVE_MILL_CAPACITY_REFERENCE` when above 6 kN/mm), only when no mill force limit is entered |
| added keys | `band_diagnosis._apply_credibility` (`:3801`) | `force_records` beside `bite_credibility` on each marked pass entry and on `case_bite_credibility` |
| added key | `setup_check.model_range` | `force_records` on the model row (the row's status and reasons unchanged) |
| Stone | `foil_bite.py:584` | comment only: the printed form [TF-REN20 EX, TF-WAN21 EX] is `1.15 σ − σ_tension`; the coded value is 15 % lower at the demo's inputs; the flag still uses the coded value (O7) |

### What a committed result changes (exact)

Added keys `force_records` on every entry that carries `bite_credibility` and on
`case_bite_credibility` (seven results), and on the set-up model rows (four results). The ALT2 row
(12 µm, 6.19 kN/mm) reads `ABOVE_PRINTED_RECORDS` and `ABOVE_MILL_CAPACITY_REFERENCE`; F2 (18 µm,
1.54 / 1.96 / 1.29 kN/mm) reads `INSIDE_PRINTED_RECORDS` (to be confirmed by the package against
the encoded records; a different reading is reported, not adjusted). Reports: one sentence per
pass the report already marks not credible (ALT2 in the foil part of the battery-foil, mill-data,
realistic-header, set-up, along-coil and forces reports), inserted after the existing mark.

### Must not change

`FOIL_LOAD_RANGE_N_M`, every credibility mark and the gate (H6); tier M of the recipe search; the
gauge-trend texts.

### Acceptance (`tests/test_thin_force_records.py` new, under 10 s)

Every record has source, read level, width basis and "lacks"; the class of each committed pass;
`force_records_view` on ALT2 and F2 from the committed results; the mill-capacity reference
disappears when `mill_limits` enters a force limit; `verify_additive.py`: added keys only,
hypotheses same on the six worked examples.

### Documentation

`L-BITE-14` amended (the records beside the gate; the gate unchanged); `L-THIN-02` (records:
set-up tables, widths assumed in four, roll-to-roll share included; the capacity reference is
derived). Guide 10.1 (the records table).

**Size:** 300 to 400 lines. **Beside SPEC28:** yes.

---

## Package 4 — Thermal reference records (small)

**Header:** additive.

**Source.** L2 G-TH-03, G-TH-05 (L2-YIN03 FT).

**Scope.** Two records and where they are shown.

- `bite_tribology.MEASURED_FOIL_PARTITION_RECORD`: the six coils (strip share 0.111, 0.137,
  0.136, 0.174, 0.288, 0.332), the pass (3A21, 1010 mm, 85 → 45 µm, 5.0 to 6.4 m/s, 1280 to
  1300 kN with the MN/kN note, coolant 38 °C in and 42 °C out, room-temperature strip entry), the
  method (strip share from the strip's exit surface temperature; roll share from the coolant's
  heat; the coolant's heat from the strip cannot be separated) and the reading "a net balance
  after cooling: a lower bound on the share the strip receives in the roll gap" `[derived]`. Same
  source as the repository's PT-T16 and TM-LA19 (say so; one record, three ids mapped).
- `band_thermal.CLOSED_ZONE_RECORD`: exit strip temperatures at five points across 1010 mm for
  three nozzle states; with zone nozzles closed over part of the width the strip there is 7 to 10 K
  hotter; which nozzles were closed is not legible (N.R7).
- Shown: an added key `published_record` beside the measured-share rows of `share_rows`
  (`band_thermal.py:139`) in `width.thermal_sensitivity`, and in the guide. The row basis strings
  ("abstract only") stay as they are in results (changing them is not additive); the register and
  the guide carry the correction (package 1).

**What a committed result changes.** Added key `published_record` on the measured-share rows of
the results that carry `width.thermal_sensitivity`; reports byte-identical (the record is in the
guide, not the report).

**Must not change.** The demos' strip share (0.22, L-DATA-07); every stripe.

**Acceptance** (`tests/test_literature_records.py` new, under 5 s): the records' numbers, units,
source ids and read levels; the record is reachable from every measured-share row of a committed
result; `verify_additive.py` added keys only.

**Documentation.** `L-HEAT-02` (pointing at the record), guide section 8 (the record, what it is
and is not). **Size:** 150 to 250 lines. **Beside SPEC28:** yes.

---

## Package 5 — A published stack law for wound foil in the winding model (small)

**Header:** additive; changes no committed result (no demo carries `coil_winding`, L-COIL-09).

**Source.** L2 G-SH-01 (L2-OND20 FT). **Step 0: N.R1** (digitise Fig. 7).

### Design

- `wound_roll.PUBLISHED_STACK_LAWS`: one named law, `ond20_8079_13um_loading`: Pfeiffer form
  `E_r = K2 (P + K1)` with `K2` and `K1` from N.R1 (by eye: `K2 ≈ 75`, `K1 ≈ 0.47 MPa`), its
  pressure range (0.4 to 3.8 MPa on the 5.7 mm stack; to 7 MPa on the 54 mm stack), gauge (13 µm),
  alloy (8079), condition (oily, cut from wound coils, with air between laps), the unloading
  reference (4 to 6 times stiffer), source and read level ("figure, digitised in N.R1").
- `validate_radial_law` (`wound_roll.py:98`) accepts `{"kind": "published", "name":
  "ond20_8079_13um_loading"}`; `radial_modulus_pa` reads it as the Pfeiffer law.
- **Default (O8):** after N.R1, a `width_model.coil_winding` entered without `radial_law` uses
  the named law, with flag `RADIAL_STACK_LAW_PUBLISHED_ONE_GAUGE` (L-COIL-09) and the sentence of
  its range; a pressure outside the law's range at any lap adds
  `RADIAL_STACK_LAW_OUTSIDE_MEASURED_PRESSURES`; a strip gauge outside 9 to 20 µm adds
  `RADIAL_STACK_LAW_OTHER_GAUGE` ("the authors say thinner foil is softer and give no law").
  Without N.R1 done, the law is offered by name only and `radial_law` stays required.
- The flag `RADIAL_STACK_LAW_IS_AN_INPUT_NO_ALUMINIUM_DATA_FOUND` is no longer true; it is kept
  for an entered law of the other kinds with the reworded text "a law you entered; one published
  law exists for 13 µm foil" (no committed result carries it).

**Must not change.** The winding model for an entered law; the closed-form check.

**Acceptance** (`tests/test_literature_stack_law.py` new, under 10 s): the named law at three
pressures against the digitised points (N.R1's residual as the tolerance); the default path and
its flags; an entered law gives the same numbers as before (bit for bit); `verify_additive.py`
no change.

**Documentation.** `L-COIL-09` reworded ("one measured law, one gauge"); guide section 7 (coil),
5.3 (the input). **Size:** 200 to 300 lines. **Beside SPEC28:** yes.

---

## Package 6 — Flow-stress references (small)

**Header:** additive.

**Source.** L2 G-MAT-01, G-MAT-02, G-MAT-04.

### Design

1. **Battery-foil hardening values** (L2-FAN22 FT): `band_products.HARDENING_REFERENCES`, one
   record per printed series: 1060 with 0.04 % Cu at strains 3.65 / 4.75 / 5.73 (proof stress 172
   / 183 / 196 MPa, tensile 186 / 215 / 223 MPa; strains computed from the anneal gauges, said);
   the ten compositions at strain 4.75 (169 to 211 MPa proof, 193 to 238 MPa tensile); the
   statement that without copper the hardening rate of 1060 drops above strain 2.5. A named
   preset `battery_1xxx_cu_fan22` for `hardening` with law `voce`, its parameters fitted to the
   three printed points `[derived in SPEC29]`, the fit's residual, its range of strain (3.6 to
   5.7) and the sentence "fitted here to three printed points of one alloy; a tensile fit, which
   over-predicts the rolling flow stress beyond about 0.3 strain (L-MAT-04)". Offered by name; never
   a default (H2, L-MAT-04). No demo changes (Departures, 3).
2. **Softening in storage** (L2-FAN22 FT): `recipe_rules.softening` adds `storage_softening`:
   "a hard 1xxx foil rolled to very large strain loses 3 to 5 % of its proof stress in 4 to 16 days
   at room temperature [L2-FAN22 FT: 1060 with 0.04 % Cu at strain 5.7, 196 → 186 MPa in 4 days;
   1100 with 0.26 % Si at strain 5.5, 218 → 211 MPa in 16 days]: a strength measured days after
   rolling can be that much below the as-rolled value". For products in
   `THERMAL_COLLECTOR_PRODUCTS` only; a context line, not a limit, no status of its own.
3. **Two bounds of the rate term** (L2-TAN09 FT by figure; L2-WAN97 FT; TM-LB1): when
   `hardening.rate_temperature` is entered, the result's rate-temperature block gains
   `published_rate_bounds`: at the pass's strain rate, the factor on flow stress for
   `C = 0.004` and `0.008` (form `1 + C ln(rate/1e-2)`, L2-TAN09, half-hard 1100 and 3003, figure
   read by eye), for `a1 = 0.0173` and `0.0309` (form `(rate/10)^a1`, L2-WAN97, foil stock, temper
   not stated) and for `m = 0.027` (TM-LB1); each with its tested range and the sentence "the
   sources disagree by three to seven times; none tested H18 foil between 1e3 and 1e4 /s".
   Reference only; the entered factor is the one used.

### What a committed result changes (exact)

Added key `recipe_checks.softening.storage_softening` in five results (battery collector foil).
Reports: one sentence in the rules part of those five reports. Nothing else (no demo enters
`rate_temperature`).

**Must not change.** Every flow stress; the softening rule's statuses.

**Acceptance** (`tests/test_literature_material.py` new, under 5 s): the records against the
printed tables (exact numbers); the preset validates and reproduces the three points within its
stated residual; the bounds at three rates; the statement only for collector products;
`verify_additive.py` added keys only.

**Documentation.** `L-MAT-01`, `L-MAT-04` amended; guide 8 (flow stress). **Size:** 250 to 350
lines. **Beside SPEC28:** yes.

---

## Package 7 — Benchmark: a published foil-mill set-up force model on its three printed passes (medium)

**Header:** benchmarks only (`physicroll/benchmarks.py` "feeds nothing into `diagnose()`").

**Source.** L2 G-MC-02, G-RG-02 (L2-WAN97 FT). **Step 0: N.R6.**

### Design

- Three cases `L2-WAN97-P1` to `P3` in `benchmarks.CASE_IDS`, `REFERENCE_KINDS` 'MEASUREMENT':
  alloy 1100, width 840 mm; 0.40 → 0.24 mm at 1533 kN with 10.4 and 6.7 kN tension; 0.24 → 0.15 mm
  at 1564 kN with 11.7 and 4.9 kN; 0.16 → 0.11 mm at 1105 kN with 6.1 and 2.6 kN.
- Flow stress from the paper's law for 1100 (`σ = 96.4 MPa (rate/10)^0.0309 (strain/0.3)^0.370`),
  with the strain definition from N.R6 (the cumulative strain from the last anneal is not printed:
  the case states what it assumes, `[D, SPEC29: analyst choice]`).
- **Two unknowns, said plainly:** the roll radius is not printed and the paper's friction is the
  quantity its mill adapts. The benchmark runs the sheet model (and the foil model where the
  sheet model refuses) on a grid of radius (0.10 to 0.14 m, the published range of a "1350 foil
  mill" class, `[D, SPEC29: analyst choice]`) and reports, per radius, the friction at which the
  tool's force meets the printed force (`band_process.friction_from_force`, the existing inversion,
  SPEC26). Verdict `INDICATIVE_ASSUMED_INPUTS`; never `WITHIN_AGREEMENT_BAND`.
- After N.R6: the paper's own model (`P = B l' K Q N` with Hitchcock's flattened arc, λ 0.5 to 0.7)
  evaluated on the same passes beside the tool's, as `PUBLISHED_FORMULA` rows.
- Recorded project values pinned with the date and commit (the module's rule).

**What a committed result changes.** Nothing (benchmarks are outside `diagnose()`).

**Acceptance** (`tests/test_benchmarks.py` extended, under 30 s): the three cases run; their
recorded values pinned; verdicts as above; the implied friction per radius is monotone in the
radius or the case says it is not.

**Documentation.** Guide section 13 (verification evidence: what the benchmark shows and does
not); register section 5 (recorded discrepancies) when the implied friction is outside 0.01 to
0.1. **Size:** 400 to 550 lines. **Beside SPEC28:** yes.

---

## Package 8 — Two catalogue products and the battery entry's one-side-bright note (small)

**Header:** additive in the catalogue; the product survey grows by two rows; the app's product
list shows two more products (no app file is edited).

**Source.** TF rank 1 (f); LG Part 5.2 rank 1; TF Part 4.4 question 7 (vendor-level entries).

### Design

- **Plain capacitor foil** (`plain_capacitor_foil`): final gauge 4.5 to 9.0 µm per sheet
  [LG-GB22642 EX, tables partly garbled]; tolerance ±6 % at 5 µm and below [LG-GB22642 EX];
  elongation at 4.5 to 6 µm by agreement, "usually not less than 0.5 %"; width up to 1050 mm
  (standard) and 1000 to 1350 mm (vendors) [LG-CHAL VP]; tempers O and H18 (H18 strength not
  entered: not legible); alloys 1235, 1145, 1070A; `final_pass_doubled` 'yes'; rolled one side
  bright [LG-TMR VP, TF-AMC VP]; pinholes: "thousands per m² published, by agreement"
  [LG-CNMN21 VP, LG-CN45B EX] as a statement, no limit. Evidence rating 'vendor_level'.
- **Aseptic carton foil** (`aseptic_carton_foil`): 6 to 6.3 µm regular [TF-ASE VP]; "5 to 9 µm"
  in a patent [TF-EP340 EX]; 1235, 8079, O; doubled. Evidence 'vendor_level'.
- Each with its acceptance-limit records (`REJECT_LIMITS`), as the validation requires
  (`_validate_all`), from the same sources; a class without a source reads "no published limit".
- **Battery entry**: a statement appended to its `caveats` (a grown list): "one-side-bright
  (doubled) collector foil: 6 µm [TF-CBEA23 VP]; 4.5 µm hard for a laminated composite collector
  [LG-CN45B EX]; 4.0 µm from a six-sheet pack [LG-CN6L AB]"; and the mill-minimum statement
  (`band_products.py:4204`) gains "producers roll 8 µm single sheet [TF-STD25 VP, LG-CBEA24 VP];
  the builders' figure is the mill's stated minimum" as a second statement (the first unchanged).

### What a committed result changes (exact)

`product-survey.result.json`: the rows list and the per-product lists grow by two products
(subsequence kept: the new products are appended after `converter_foil`'s family or at the end, as
the survey orders them; `verify_additive.py` accepts a grown list). Its report: two more rows. The
battery statements: confirm in the package whether `product_check` copies `caveats` or the
mill-minimum statement; if it does, the lists grow; nothing else changes.

### Must not change

Every other product; `battery_collector_foil.single_sheet_gauge_m` (O6); the pinhole mapping of
products (`recipe_rules.standards_for`: the new products are family `packaging_household` for the
carton foil and `battery_electronics` for the capacitor foil; say which tables they map to and
that the capacitor foil maps to none: no capacitor pinhole table is encoded).

### Acceptance

`tests/test_band_products.py:122`, `:467`, `tests/test_reject_limits.py:84`, `:357`, `:360`
updated to 29; the two products validate; `docs/thin-gauge-products.md` regenerated and
`band_products --check` passes; the product survey regenerated; `verify_additive.py` grown lists
only. **Screenshots** (R8): the product choice on the set-up path at both sizes (the list is two
longer; nothing else moves). Browser job green.

**Documentation.** `L-DATA-…` row amended (vendor-level entries); guide 3 (the products).
**Size:** 300 to 450 lines. **Beside SPEC28:** yes in files; it changes what the app's product
list shows, so coordinate the screenshot review with the frontend reviewer.

---

## Package 9 — Mixed nozzle spacing in the engine (medium)

**Header:** additive input (kept only when entered, R3). Without a layout every number is
unchanged, bit for bit.

**Source.** SH §7, §8.3, §8.4; the owner's example (40 nozzles: 18 at about 26 mm, 22 at about
35 mm).

### Input (a header of one row: `width_model.spray_header`; or any row of `width_model.spray_rows`)

One of two forms, never both, beside the existing keys:

- `nozzle_positions_m`: the positions of the nozzles from the barrel end of nozzle 1, strictly
  increasing, on the barrel (the form a header measured on the mill takes; SH §8.4).
- `blocks`: a list of `{count, spacing_m}` in order from the barrel end of nozzle 1, with
  `first_nozzle_position_m` (default: the blocks centred on the barrel, as today's equal header).
  Any order of blocks: fine at both edges, fine at one edge, fine in the middle. The owner's
  example is `[{18, 0.026}, {22, 0.035}]` or `[{9, 0.026}, {22, 0.035}, {9, 0.026}]`.

Per nozzle type, optional: in `blocks` each block may carry `footprint_width_m` or
`spray_angle_rad`, and `flow_factor` (the nozzle's flow against the header's reference nozzle,
default 1); with `nozzle_positions_m`, parallel lists `footprint_widths_m` and `flow_factors`.
A row over part of the width is simply a row whose nozzles cover part of the barrel. `side`:
'entry', 'exit' or null (recorded and reported; the model does not read it). With a layout,
`nozzle_pitch_m` may be omitted; the validated header carries `nozzle_pitch_m` = the mean spacing
(covered length over the nozzle count) for display only, and the key `layout` that every consumer
below reads.

### Engine

- `roll_thermal.SprayHeader` gains an optional `layout` (positions, footprint widths, flow
  factors). With `layout` None, `nozzle_positions` and `_profile` run today's code unchanged.
- **Normalisation** `[derived in SPEC29]`: each nozzle owns half the distance to each neighbour
  (the end nozzles mirror their one neighbour); `L` = the sum of the owned lengths; the weight
  profile is `L / Σ q_i × Σ q_i f_i(z) / w_i` with `f_i` the footprint shape of nozzle `i`
  (tophat or parabola, integral `w_i`) and `q_i` its flow factor (raised to the header's
  exponent for the cooling weight, linear for the liquid, as today). For an equal header this is
  `pitch / w_eff × Σ f_i`, today's expression; the test checks the equal header through both
  paths to 1e-15 relative. So `spray_mean_htc_w_m2k` stays "the header's mean coefficient over the
  barrel its nozzles cover", and a block of equal nozzles at 26 mm gets 35/26 = 1.35 times the
  weight of one at 35 mm (SH §7).
- **The checks that compare spacing use the real positions:**
  - `band_width.position_tolerance`: with a layout, a quarter of the smallest spacing (O11).
  - `_spacing_multiple` and `_positions.spacing_matches`: with a layout and observed band
    positions, each observed gap is compared with the distance between the nozzles nearest its
    two ends (`MATCHES_REAL_NOZZLE_DISTANCE` within the tolerance, SUPPORTS with today's weight);
    with only `band_spacing_m` observed, `NOT_COMPARABLE_MIXED_SPACING`, NEUTRAL (O13).
  - The ripple of a healthy header (`_steady_section`): the moving-average window is the local
    spacing at each sample.
  - Zones without `control_zone_nozzles` (`_fc_groups`, `_fc_row_groups`): one nozzle per zone,
    said (O12); grouping by count is not used with a layout. Entered groups work as today.
  - `header_description` and `header_flags`: footprint over spacing per block; the vendor overlap
    flag per block, naming the block.
  - `band_signatures.spray_coverage` takes optional positions and per-nozzle widths; the coolant
    screen (`band_diagnosis.py:1466`) uses the width model's layout when one is entered (O14),
    with the status word `FROM_THE_WIDTH_MODEL_LAYOUT`.
  - `band_sensors.nozzle_map`, `band_local`, `band_thermal.py:1118`: positions and the local
    spacing.
  - `band_report`: the row line shows the blocks ("18 at 26 mm, 22 at 35 mm") instead of "N at
    pitch" when a layout is entered; the side when entered.
- New flags: `SPRAY_LAYOUT_ENTERED` (informational), `SPRAY_LAYOUT_SPACING_EVIDENCE_FROM_POSITIONS`
  → L-HEAT-19.

### What a committed result changes

Nothing. Verified by regenerating every demo: `verify_additive.py` reports no change; a test runs
each committed scenario's header through the layout path with its equal positions entered
explicitly and gets the same steady solution to 1e-12 relative.

### Must not change

Any header without a layout; the six worked examples' shortlists, scores and standings (H6;
four of them read the pitch, section 0.3).

### Acceptance (`tests/test_spray_layout.py` new, under 40 s)

- Equal header through both paths (above). The owner's example in both orders: positions,
  counts, covered length 1238 mm `[computed, SH §7]`, the 1.35 weight ratio between blocks, the
  mean weight over the covered length 1.
- A row over part of the width; a block with a wider footprint; flow factors; `side` echoed.
- Spacing evidence: observed positions over the 26 mm block match, over the 35 mm block match,
  across the block boundary match the real distance; spacing-only reads
  `NOT_COMPARABLE_MIXED_SPACING`.
- Validation messages: both forms given; positions not increasing; off the barrel; counts not
  positive integers; parallel lists of the wrong length.
- The six worked examples: `verify_additive.py` "hypotheses same".

**Documentation.** `L-HEAT-16` amended and `L-HEAT-19` new (the layout, the normalisation, the
tolerance and zones choices); guide 5.3 (the input with the owner's example), 7 (spacing evidence).
**Risks.** A consumer of the pitch missed by the list in 0.1: the package greps
`nozzle_pitch_m`, `nozzle_positions` and `header.nozzle_pitch` again at its start and names each
hit in the hand back. **Size:** 900 to 1200 lines. **Beside SPEC28:** yes.

---

## Package 10 — Typical spray headers per mill class (small)

**Header:** data and one function; no input changes; no result changes.

**Source.** SH §8.2, §1.3, §5.

### Design

`spray_rows.TYPICAL_HEADERS`, each value tagged `published` (with id and read level) or
`assumed`, and `typical_header(mill_class, barrel_length_m)` returning a `width_model` fragment
(`spray_header` and `spray_rows`) with provenance "typical header from the literature (SPEC29), not
your mill's":

| Class | Rows | Layout | Other values |
|---|---|---|---|
| `foil_mill` | one selective row (option: basic 25 % + selective 75 % [SN2 FT]) | 52 mm [SN6 VP] | fan 30° [SN5 VP], twist 15° [SN5 VP], standoff 0.13 m (assumed: 1.3 spacings), 10 l/min (assumed, inside the published 3 to 31.6), side entry [SH-2 FT] |
| `foil_mill_fine_edges` | as above | 26 mm at both edges, 52 mm in the body [SH-3 EX; SN6 VP]; the count of edge nozzles is **assumed** (no foil mill's count is published, SH §2.1) and is a parameter | as above |
| `four_high_cold` | two selective rows, equal share [SN14 FT] | 52 mm | 31.6 l/min at 5 bar [SN14 FT]; side entry [SN14 FT] |
| `six_high_cold` | two selective rows [SH-4 FT] | 52 mm (assumed) | 30 l/min [SH-4 FT]; the intermediate-roll row is outside a four-high model, said |
| `can_stock_mixed` | one row | 25 × 26 mm, 16 × 52 mm, 25 × 26 mm [SH-1 EX] | marked "a can-stock cold mill (tandem or single stand not stated): outside the single-stand screen, an example of a published mixed header" |

The spray coefficient is not part of a typical header (its basis problem is unchanged, SH §8.2;
L-HEAT-03). The product survey's presets (`band_survey_mills.py`, 52 mm, standoff 0.2 m, fan 0.8
rad, 3.2 spacings) are unchanged (O15).

**Acceptance** (`tests/test_spray_layout_typical.py` new, under 10 s): every typical header
validates through `band_width.validate_width_model` with a minimal case; every value carries a tag;
the mixed one's covered length 2132 mm `[computed, SH §5]`; `typical_header` refuses a barrel
shorter than the header's minimum. **Documentation.** `L-HEAT-20` (typical, not a plant's); guide
5.3. **Size:** 200 to 300 lines. **Beside SPEC28:** yes. **Depends on:** 9 (for the two layouts).

---

## Package 11 — Roll gap for single-sheet passes to an 8 µm strip, at two friction values (medium)

**Header:** the model rule gains one fallback below a 12 µm exit; added keys for thin passes only.

**Source.** TF rank 2; LG Part 5.2 rank 3 (a); probe 0.4.

### Design

- **The fallback.** `THIN_FALLBACK_BELOW_M = 12e-6` in `thin_gauge.py` `[D, SPEC29: analyst
  choice: where the default foil model's solved range ends at the demo friction, TF Part 2.2]`.
  Under `bite_model` 'auto', a pass whose strip exit is below it and that the mattress model
  refuses is solved by the reduced half-space model (`_BiteCache.get`, `band_diagnosis.py:1043`:
  a third try, with the existing warm start of the nearest nominal solution). `NOMINAL_MODEL_ORDER`
  carries the same rule (a gauge condition on the third entry), so the recipe search's nominal
  solves and the set-up check agree (L-RECIPE-01; the identity test of SPEC27 package 1 extended
  to a 12 → 8 µm pass). New flag `THIN_PASS_SECOND_FOIL_MODEL_FALLBACK` (L-THIN-03); the result's
  `bite_fallback_reason` names both refusals.
- **Two friction values.** For a pass with a strip exit below 12 µm the result adds
  `thin_pass_friction_pair` (engine: `foil_regime`; set-up check: the pass's model row): nominal
  solves at the pair of the pass's kind of temper (`THIN_FRICTION_PAIRS`: hard tempers H18, H19
  0.015 and 0.02; other tempers 0.02 and 0.03 `[LG Part 4.3, run: model fits to printed set-ups]`)
  and at the case's own friction, each with force per width, forward slip, model, and the force
  records view of package 3; the sentence "friction values at which the tool's model meets the
  printed forces of published thin passes (fits with assumed width and radius); not measured, not
  the friction of your mill". Never used for any row of the set-up check; the case's friction stays
  the case's (O3).
- **Marks.** Every thin result carries the floors' level (package 2), the bite source (package 2,
  "second foil model only, unvalidated"), the records (package 3), and, where the slip is 0.4 or
  more, the existing marks (`FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL`; SPEC27 A5).
  At friction 0.05 the half-space model stops between 7 and 10 µm (LG Part 5.2): a refusal there
  reads "the second foil model gives no result at this friction".

### What a committed result changes

Nothing: no committed result has a pass below 12 µm (section 0.3). Verified by regenerating every
demo (about the time of one full demo regeneration) and `verify_additive.py` "no change". If any
difference appears, stop and report it (it means a pass below 12 µm exists that section 0.3
missed).

### Must not change

Any pass at or above 12 µm; 'hitchcock', 'mattress', 'half_space' and 'auto_half_space' rules;
the gate (a thin half-space bite outside the range is gated on the cause path as today: H3).

### Acceptance (`tests/test_thin_roll_gap.py` new, under 60 s, nominal solves and one lean set-up run of a two-pass fixture)

- 13.8 → 8 µm at 0.03 under 'auto': half-space, 15.47 kN/mm to the probe's 1e-3, flagged, its
  records view `ABOVE_PRINTED_RECORDS` and above the capacity reference; at 0.02: the mattress
  model (3.47 kN/mm), no fallback.
- `NominalPassStates` and `_BiteCache.get` give the same model on five thin passes.
- The friction pair block on a hard and a soft pass; absent at 12 µm and above.
- Cost: one lean set-up state of an 8 µm pass, measured (the research's 35 s, TF Part 4.2).

**Documentation.** `L-THIN-03` (fallback below 12 µm; second model unvalidated; slip not
credible above 0.3 to 0.4 [BT-S5 AB; TF-EP136 EX 10 to 25 %]); `L-THIN-04` (the friction pair:
model fits, not measured; the replay phase's target); `L-BITE-12` amended. Guide 10.1.
**Risks.** Cold starts fail on some thin passes ("patchy", TF Part 2.2): a refusal is a result
with its reason, never retried with another friction. **Size:** 450 to 650 lines. **Beside
SPEC28:** yes. **Depends on:** 2, 3.

---

## Package 12 — The doubled pass as one strip of twice the gauge (medium)

**Header:** additive blocks; existing doubled statuses unchanged. Marked an estimate everywhere
(H5).

**Source.** TF rank 5; LG Part 5.2 rank 4 and Part 4.2; probe 0.4.

### Design

- `thin_gauge.one_strip(src, kind)`: the pass of the pack as one strip (entry and exit gauge
  twice the sheet's; tensions as stresses unchanged; width and flow stress as entered), solved by
  the case's model rule (with package 11's fallback). Returns force, torque, power, forward slip,
  pass heating, with `ESTIMATE_ONE_STRIP_OF_TWICE_THE_GAUGE` and the sentence "the two sheets are
  treated as one strip of twice the gauge: an estimate. One published route prints the same force
  for a single pass 19 → 9 µm and the doubled pass 2 × 9 → 2 × 4.5 µm [LG-CN45B EX]; the tool's
  models give the two within 12 to 22 % at friction 0.015 to 0.02. No source tests it."
- **Pass heating** `[derived in SPEC29]`: the pack's strip temperature equals that of one strip of
  twice the gauge (twice the heat, twice the mass); each sheet carries half the strip's heat; the
  matt interface is not modelled.
- **Floors**: per sheet from package 2; a pack below 4.0 µm per sheet is refused (H4); 4.0 to
  4.5 µm per sheet carries the cover mark ("at the limit of doubled rolling; published routes use
  four or six sheets or unequal sheets; no producer's data sheet"); 4.5 to 6 µm carries
  "capacitor-foil gauge; pinholes by agreement, thousands per m² published". More than two sheets:
  refused as not modelled, with "the published route to 4.0 µm" (LG Part 5.1).
- **Set-up check**: when the last pass is doubled ('yes'), the route is checked to the pass before
  it as today (`setup_check.py:3606`, `LAST_PASS_DOUBLED_NOT_CHECKED` kept) and a new block
  `setup_check.doubled_pass` holds the estimate: force, torque and power against the entered mill
  limits, with margins, each row `ESTIMATE` status words; per-sheet rows (troughs, wrinkle rule,
  tolerance, pinholes) at the sheet's gauge where they need no roll gap. The block is never the
  headline and is not counted in the check's counts (O4).
- **Recipe**: `recipe_search` keeps stopping at the gauge before doubling; the record gains the
  doubled pass as a row after the proposal, with the estimate. Without a route ending with the
  doubled pass, the gauge before doubling is proposed as `product per sheet / (1 − 0.5)` `[rule:
  at most 50 % for a hard doubled pass, LG-CN45B EX; D, SPEC29: analyst choice for other
  tempers]`, entered value `recipe.doubled_reduction` taking precedence (O5); the search then runs
  to that gauge. `NOT_PROPOSED_NEEDS_INPUT` remains only for the cases that still lack an input.
- **Engine (cause path)**: a case with `material.final_pass_doubled` true keeps its per-sheet bite
  and `DOUBLED_FINAL_PASS_NOT_MODELLED` (H6: no hypothesis reads the estimate); `foil_regime`
  gains `doubled_pass_estimate` (information only, not evidence).
- **Survey**: each doubled row gains `one_strip_estimate` (its existing keys and
  `DOUBLED_PASS_NOT_MODELLED` unchanged; `tests/test_band_survey.py:76-88` still holds).
- **Report**: a short part "The doubled pass, estimated as one strip of twice the gauge" in the
  set-up report and the recipe part when present; one line per doubled row in the survey report.

### What a committed result changes (exact)

`product-survey.result.json`: added key `one_strip_estimate` on each doubled row; its report: one
line per doubled row. No other result (no committed case has a doubled last pass, 0.3).

### Must not change

Any single-sheet route; `LAST_PASS_DOUBLED_NOT_CHECKED` and the doubled classes' statuses; the
search's proposal for a single-sheet product; any hypothesis.

### Acceptance (`tests/test_thin_doubled.py` new, under 60 s)

- `one_strip` of 2 × 9 → 2 × 4.5 µm against the probe (0.4) to 1e-3; the pack forces against
  LG-CN45B's printed 1800 ± 100 kN shown as a records view, not judged.
- A converter-foil fixture route (doubled 'yes'): the set-up block present, every row marked,
  not in the headline or the counts; the route check unchanged.
- Recipe: with and without a doubled route; `doubled_reduction` entered; 3.9 µm per sheet refused.
- Survey: doubled rows carry the estimate and keep their old keys.
- `verify_additive.py`: the survey's added keys only.

**Documentation.** `L-BITE-16`, `L-SET-04` amended (the estimate beside "not modelled");
`L-THIN-05` (the one-strip assumption; heating split; interface not modelled); `L-RECIPE-…` new
(the doubled row and its rule). Guide 3.14 (set-up), 3.14.2 (recipe). **Size:** 800 to 1100
lines. **Beside SPEC28:** yes. **Depends on:** 2, 3, 11.

---

## Package 13 — Single-sheet passes from 8 down to 6 µm (small to medium)

**Header:** one model's guard moves for one kind of pass; every other path keeps 8 µm.

**Source.** LG Part 5.2 rank 3 (b); LG Part 4.1. **Step 0: N.R3.**

### Design

- The reduced half-space model accepts a single-sheet strip exit down to 6 µm
  (`thin_gauge.ROLL_GAP_REACH_M` becomes per model: 6e-6 for 'half_space', 8e-6 for every other
  model); its mattress cold start may run below 8 µm as a start only (a start-only floor in
  `foil_bite`, never a reported mattress result); `chatter.BitePass` keeps 8 µm for every caller
  but the half-space path of the single-sheet cover level. How the floor is passed (an argument, a
  per-model check in `_BiteCache.get`) is the coder's choice under these constraints: no result
  at or above 8 µm changes; a doubled pack is never below 8 µm (package 12); below 6 µm nothing
  runs (H4).
- Every result between 6 and 8 µm carries the cover mark: "reported as produced by few (7 µm) or
  only as trials (6 µm); no published set-up; below every published check" (LG Part 5.1), the
  friction pair of package 11 and the records view.
- At friction 0.05 the model stops between 7 and 10 µm: a stated limit (`L-THIN-06`).
- The recipe proposes a single-sheet product of 6 to 8 µm once this package is in (package 2's
  "not proposed" changes to "covered with a mark").
- What N.R3 finds is written into the hand back before any code; a finding that contradicts the
  floors stops the package and goes to the owner.

**What a committed result changes.** Nothing (no committed pass below 8 µm). **Must not change.**
Every path at or above 8 µm; the mattress model's own results.

**Acceptance** (`tests/test_thin_below_8.py` new, under 40 s): 12.1 → 7 µm and 10.3 → 6 µm at
friction 0.02 solve with the half-space model (5.51 and 7.20 kN/mm to 1e-3, TF Part 2.2) and carry
the marks; 5.9 µm refused with the floors' text; the mattress model still refuses 7 µm as a
result; a doubled pack is unaffected. **Documentation.** `L-BITE-13` amended (8 µm except the
half-space model for single-sheet 6 to 8 µm), `L-THIN-06`. **Size:** 350 to 500 lines. **Beside
SPEC28:** yes. **Depends on:** 11.

---

## Package 14 — Rule rows for the doubled pass; the particle statement in the pinhole rule (small)

**Header:** additive.

**Source.** TF rank 6; LG Part 5.2 rank 6; L2 G-SF-01 (item 7).

### Design

- **Rules inside `setup_check.doubled_pass`** (package 12), each a `RULE` row that marks and never
  blocks (O20), with source and read level: reduction of the doubled pass against "at most 50 %
  for a hard pack [LG-CN45B EX]" and the published 50 to 62 % [TF Part 4.2]; speed against the
  published 350 to 750 m/min [TF rank 6]; finishing roll roughness against Ra 0.03 to 0.06 µm;
  mismatch of the two entry gauges and the partner sheet at most 6.5 µm for a 4.5 µm sheet
  [TF-CN2022 EX]; more than two sheets: refused, not modelled; width above 1050 to 1350 mm at
  4.5 µm per sheet [LG-GB22642 EX, LG-CHAL VP]; matt-side roughness Ra 0.45 to 0.62 µm as a
  reference [TF-EP136 EX]. A rule with no entered value reads "needs this input"; none has a
  default (H7).
- **Pinhole rule**: `recipe_rules.pinholes` adds `context`: the existing `PINHOLE_CONTEXT`
  statement (TM-LB15, "context only, not used by the rule"), and at a final gauge of 6 to 7 µm the
  reference count "about 10 pinholes per dm² (1000 per m²) at 6.35 µm, twin-roll-cast 8079 [PK-S3
  FT]". The further TM-LB15 numbers wait for N.R8.

**What a committed result changes (exact).** Added key `recipe_checks.pinholes.context` in five
results; reports: one sentence in the rules part of those five. The doubled rules: no committed
result (no doubled case).

**Acceptance** (`tests/test_thin_doubled_rules.py` new, under 10 s): each rule on a fixture inside,
outside and without a value; no rule blocks; the context present for every product with a pinhole
table; `verify_additive.py` added keys only. **Documentation.** `L-THIN-07` (the rule rows:
published practice, marks only). **Size:** 250 to 350 lines. **Beside SPEC28:** yes.
**Depends on:** 12.

---

## Package 15 — Gauge measurement noise beside the thickness budget (small)

**Header:** additive; the budget's sums are unchanged.

**Source.** TF rank 7; LG Part 3.5.

### Design

- Input `measurement.thickness_gauge.noise_m` (optional, kept only when entered): the gauge's own
  noise in metres, two sigma, with provenance.
- On the thickness row of the last checked pass the set-up check adds `measurement_noise`: the
  noise against the tolerance band in absolute terms (for example ±2 % of 8 µm is ±0.16 µm), as
  "the gauge's noise uses X % of your band". The entered value when given; otherwise a reference
  row with the vendor figure "±0.10 µm [TF-IMS VP]" and the sentence "a vendor's stated figure,
  not your gauge's" (O17). Not added to the budget's sum or root-sum-square: the budget is the
  strip's variation, the noise is the reading's.
- On a doubled pass the reading is of the pack; the row says the tolerance per sheet is then
  judged by weight (LG Part 3.5).

**What a committed result changes (exact).** Added key `measurement_noise` on the thickness row of
the last checked pass in the set-up, along-coil, forces and recipe results; reports: one sentence
on that row in those four reports.

**Acceptance** (`tests/test_thin_gauge_noise.py` new, under 10 s): the share at 8 µm ±2 %, 6 µm
±2 %, 18 µm ±3 %; the reference row without an input; the budget's values bit-identical to before;
`verify_additive.py` added keys only. **Documentation.** `L-THIN-08`; guide 3.14 (the thickness
row). **Size:** 200 to 300 lines. **Beside SPEC28:** yes.

---

## Package 16 — Flow stress for thin routes with an anneal step (small to medium)

**Header:** additive input (kept only when entered).

**Source.** TF rank 8; LG Part 5.2 rank 8.

### Design

- `hardening.anneals`: a list of `{after_exit_thickness_m, kind, provenance}` with `kind`
  'full' (the strain restarts at zero after that gauge) or `{'kind': 'partial',
  'flow_stress_drop_fraction'}` (entered; no default). `schedule_flow_stress`
  (`bite_tribology.py:1734`) restarts or scales the strain at each anneal.
- References shown, not used: the temper anneal before a hard doubled pass "120 °C for 15 h,
  strength 200 → 180 MPa [LG-CN45B EX]"; anneals before the doubled pass at 170 to 190 °C
  [TF-CN1048 EX] and after roughing at 210 °C [TF-CN1207 EX]; the strength of thin hard battery
  foil as product, at least 260 to 280 MPa [TF-CN1207 EX, TF-GNE25 VP], as the upper end of a last
  pass's flow stress.
- The recipe search's flow-stress rule reads the law with its anneals where a law is entered.

**What a committed result changes.** Nothing. **Acceptance** (`tests/test_thin_anneal.py` new,
under 10 s): a full anneal restarts the strain; a partial drop scales it; without `anneals` every
number unchanged; the references carry their tags. **Documentation.** `L-MAT-04` amended.
**Size:** 250 to 400 lines. **Beside SPEC28:** yes.

---

## Package 17 — A plausibility band for the entered spray coefficient (small)

**Header:** additive. **Step 0: N.R2.**

**Source.** L2 G-TH-01.

### Design

After N.R2 confirms or restates it: `band_thermal.SPRAY_PLAUSIBILITY_BAND` (by default 1 to 4.7
kW/m²K on the wetted patch, `[derived]` from water flat jets of 6 to 14 kW/m²K [SN4 EX] and oils a
third to a sixth of water [SN16] or under a quarter [L2-YAM60]). `spray_basis` (`band_thermal.py:934`)
adds `plausibility_band`: where a wetted arc is entered, the footprint-equivalent coefficient
against the band (`INSIDE`, `BELOW`, `ABOVE`); without one, the band as a reference with "the
band is for the sprayed patch; your coefficient is an average around the roll; they compare only
through the wetted arc (`width_model.spray_wetted_arc_rad`)". The existing verdict and basis keys
unchanged. "It does not replace a calibration on the mill" (L2).

**What a committed result changes (exact).** Added key `plausibility_band` on the spray finding of
`thermal_check.inputs` in every result with a width model and a spray coefficient; reports: one
sentence beside the spray finding where the report shows it.

**Acceptance** (`tests/test_literature_spray_band.py` new, under 5 s): with and without an arc;
the existing verdict unchanged; `verify_additive.py` added keys only. **Documentation.**
`L-HEAT-03` amended. **Size:** 120 to 200 lines. **Beside SPEC28:** yes.

---

## Package 18 — App: thin gauges and the doubled pass on the set-up path (medium)

**Header:** app only; edits `band_plain.py` and one page source. Build after SPEC28 package 10,
or between SPEC28 packages with the owner's say (same files).

**Source.** The app side of packages 2, 3, 11, 12, 13, 14, 15.

### Design (in the terms of the app as it is)

- **No new question.** The kind of last pass is the existing question "Is the thinnest pass
  rolled doubled (two sheets in one roll gap)?" on "What are you rolling?" (`band_plain.py:607`);
  its tooltip changes to "The tool estimates a doubled pass as one strip of twice the gauge (an
  estimate, marked). Gauges are per sheet." The recipe's "Product gauge" (`RECIPE_QUESTIONS`,
  outside `QUESTIONS`) replaces its 8 µm check (`:3391-3393`) with the floors' sentences: refused
  below 6 µm single sheet or 4.0 µm doubled ("No single-sheet aluminium foil below 6 µm is
  reported, as product or as trial; such gauges are rolled doubled."); a 6 to 8 µm single-sheet or
  4.0 to 4.5 µm doubled value is accepted with its mark shown under the field; below 8 µm with the
  kind not answered, "Answer whether the thinnest pass is rolled doubled first". Default: none
  (the field stays as today; prefilled from the catalogue as SPEC27 A6).
- **Result, set-up path**: on the model row of a pass, one line for the floor level and one for
  the force records ("inside the printed records for foil of this gauge (4 records, 2 with a
  printed width)"; "above what foil mills are built to apply, about 3 to 6 kN/mm (from builders'
  pages)"); for a thin pass, a fold "At two friction values" with the pair and the case's value
  (sentence of package 11 in plain words). For a doubled product, one card part "The doubled pass,
  estimated as one strip of twice the gauge" under the per-pass tables, every number with the
  word "estimate" and a tooltip with the one-strip sentence; its rule rows (package 14) as a list.
  On the thickness row, the noise line (package 15).
- **Flag words** in `band_plain.FLAGS` for every flag of packages 2, 11, 12, 13 (the plain-words
  fallback is visible until then: `test_unknown_flag_falls_back_visibly`).
- Glossary: "single sheet", "doubled pass", "one strip of twice the gauge", "printed records".
- The cause path: unchanged (its counts pinned; the doubled estimate is information only).

### Acceptance (`tests/test_band_app_thin.py` new, under 30 s, from fixtures, no engine)

The counts 31 / 44 / 223, 29, 14, 139 unchanged; the recipe field's messages at each floor;
the set-up view from a thin fixture and a doubled fixture: no engine token, no "None", every
estimate number with its word; chart points equal result rows (L17). **Screenshots** (R8) at
1366×900 and 390×844: the recipe field with a 7 µm single and a 4.5 µm doubled product and the
refusals; a set-up result with a 7 µm pass (model row, records, friction fold); a doubled route's
estimate part. A browser flow added to `tests_browser/test_setup_path.py` for the doubled part;
the job green.

**Documentation.** `docs/band-app.md` (what the app shows at thin gauges and for a doubled pass);
register `L-APP-…` (next free id at build time). **Size:** 600 to 850 lines. **Beside SPEC28:**
**no** (same files).

---

## Package 19 — App: spray header blocks, typical headers, the published stack law (small to medium)

**Header:** app only; edits `band_plain.py` and, for one label, `03_drawings.js`. Last.

**Source.** The app side of packages 5, 9, 10.

### Design

- **No new question.** The existing rows question "Rows of the spray header per work roll"
  (`band_plain.py:1633`) gains optional fields (kind 'numbers' or 'number', which the list editor
  already renders, `02_questions.js:237`): "Nozzles in each block, from nozzle 1" (numbers),
  "Spacing in each block" (numbers, mm), "First nozzle from the barrel end" (mm), "Pattern width
  in each block, if not all the same" (numbers, mm, optional), "Side of the roll" (choice: entry,
  exit, not stated). `_row_to_case` (`:2679`) maps them to `blocks`, `first_nozzle_position_m`,
  `side`. A header whose nozzles are not all the same distance apart is entered as one row with its
  blocks. Tooltip of "Distance between nozzles" (`:806`): "Not all the same? Enter the blocks under
  'Rows of the spray header' (for example 18 at 26 mm, then 22 at 35 mm)." Default: none (blank
  fields = today's equal header).
- **Typical headers** (O16): in the group "Spray header", one link "Fill in a typical header for
  a foil mill / a four-high cold mill" that fills the answers from `typical_header` with origin
  "typical (literature), not your mill's"; every filled field shows that origin. Not a question;
  outside the counts.
- **The drawing**: the pitch label reads the blocks ("18 at 26 mm, 22 at 35 mm") when a layout is
  entered; the nozzles are drawn at their real positions (already).
- **Stack law**: the existing choice "stack_law_kind" (`band_plain.py:1339`) gains "The published
  law for 13 µm foil (one measurement)" when package 5's law exists; its tooltip states its range.

### Acceptance (`tests/test_band_app_spray.py` new, under 20 s)

Counts unchanged; the rows editor round-trips the owner's example both ways (answers → case →
answers); blank block fields give today's case bit for bit; the typical-header link fills only
spray answers and marks their origin. **Screenshots** (R8): the rows editor with the owner's
example, the drawing of a mixed header, the typical-header link, at both sizes; on 390 px the rows
editor does not scroll sideways (the page's narrow layout for list editors). Browser flow added to
`tests_browser/test_causes_path.py` for entering blocks; job green.

**Documentation.** `docs/band-app.md`; register `L-APP-…`. **Size:** 450 to 650 lines.
**Beside SPEC28:** **no** (same files).

---

## Register rows (summary)

New area **2.16 "Thin gauges and the doubled pass"**: `L-THIN-01` floors (package 2), `-02` force
records and capacity reference (3), `-03` the second foil model below 12 µm (11), `-04` the
friction pair (11), `-05` one strip of twice the gauge (12), `-06` 6 to 8 µm single sheet and its
friction limit (13), `-07` doubled rule rows (14), `-08` gauge noise (15). Area 2.4: `L-HEAT-19`
spray layout (9), `L-HEAT-20` typical headers (10). Amended: `L-BITE-12`, `-13`, `-14`, `-16`,
`L-SET-04`, `L-COIL-09`, `L-HEAT-02`, `-03`, `-16`, `L-MAT-01`, `-04`, `L-DATA-…` (catalogue),
`L-RECIPE-…` (doubled row). App: next free `L-APP-…` ids (18, 19).

## E. End steps (after package 17 for the engine; after 19 for the app)

1. On a separate worktree: the full suite as CI runs it on Python 3.10 and 3.12,
   `scripts/smoke.py`, `scripts/check_installed_wheel.py`; record the ten slowest modules; split
   any above 50 s.
2. Regenerate every artifact pair; `verify_additive.py` against the commit before package 1:
   added keys and grown lists only, exactly those the packages list; "hypotheses same" for all;
   every report `diff` shows insertions only.
3. `python -m physicroll.limitations --check docs/limitations.md` exits 0.
4. Gap study (`docs/simulation-coverage-gaps.md` section 11): TF ranks 1, 2, 3 (a, b), 4, 6, 7, 8
   and the L2 build items `BUILT` or `REFERENCE ONLY`, each with its package; TF rank 3 (friction
   from a log) "issue 21"; the research steps not done listed with their ids.
5. `verify_tests.sh` names every new module; `test_verify_helper_lists_every_module` extends its
   glob to `test_thin_*.py`, `test_spray_layout*.py`, `test_literature_*.py`.
6. The browser job green; the screenshots of 8, 18, 19 reviewed.
7. `docs/dev/gap-implementation/README.md`: one line for SPEC29.
8. PR description: one line per package; that nothing feeds the shortlist; the floors and what
   each level does; that a doubled pass is an estimate everywhere; which numbers are references
   only; the research steps done and not done; the open points with the defaults taken; that
   nothing was compared with a mill.

## O. Open points (each with the default this brief implements)

| # | Point | Default implemented | Alternative |
|---|---|---|---|
| O1 | The credibility gate | keep 0.9 to 2.3 kN/mm as the gate; the records by gauge beside it (package 3) | gate on the records of the pass's class: regenerate seven results (the reason strings change; whether any mark changes is measured first: F2 and ALT2 are expected to keep theirs) |
| O2 | Scope of the half-space fallback | strip exit below 12 µm where the default foil model refuses | every pass below 20 µm where it refuses: regenerate the along-coil, set-up and recipe demos (refused thread-speed states at the placeholder end may fill with forces the gate marks not credible) |
| O3 | The second friction value of a thin pass | the research's fitted pairs, 0.015 / 0.02 hard and 0.02 / 0.03 soft, labelled fits | the case's friction ±50 %; or none until the replay phase gives a fitted value |
| O4 | The doubled estimate in the set-up check | values and margins against entered mill limits, marked, never the headline, not counted | values only, no margins |
| O5 | The gauge before doubling without a route | proposed from the product at 50 % reduction (hard pack, LG-CN45B), `recipe.doubled_reduction` overrides | keep asking for a route that ends with the doubled pass |
| O6 | Battery single-sheet span | keep BF-S18's 9 to 20 µm; the floors table carries 8 µm | change to 8 µm: regenerate seven results (`product_check.envelope.single_sheet_gauge_m.low` 9e-06 → 8e-06 and its note) |
| O7 | Stone's formula | coded form kept; the printed form in the comment and the guide | switch to the printed form: regenerate; the flag `BELOW_STONE_MINIMUM_THICKNESS_CONTEXT_ONLY` may appear on more passes |
| O8 | Stack law default | the published law becomes the default after N.R1, within its range and marked | a named law only; `radial_law` stays required |
| O9 | Battery-foil hardening | a named preset, never a default | none: the records only |
| O10 | Rate-term bounds | shown only when `hardening.rate_temperature` is entered | always, as a reference row in `process` (added key in every result) |
| O11 | Position tolerance with a mixed header | a quarter of the smallest spacing | a quarter of the local spacing at each observed position |
| O12 | Zones of a mixed header without entered groups | one nozzle per zone, said | zones from the shapemeter's zone edges (`band_sensors.zone_edges`) |
| O13 | A band spacing alone with a mixed header | NEUTRAL, "not comparable to one spacing" | SUPPORTS when it is a multiple of any block's spacing |
| O14 | The coverage screen with a layout | extended to positions (status "from the width model's layout") | not assessed, as with spray rows |
| O15 | The survey's mill presets | unchanged (52 mm, standoff 0.2 m, fan 0.8 rad) | the typical header of package 10: regenerate the product survey |
| O16 | Typical headers in the app | a fill-in link in "Spray header", origin "typical" | case file and command line only |
| O17 | Gauge noise without an input | the vendor figure as a reference row | only when entered |
| O18 | The dated research notes | unchanged; corrections in the register, the gap study and the research README | edit the notes with a dated correction line |
| O19 | Side of a spray row | recorded and reported, not modelled | out of scope |
| O20 | Doubled rule rows in the recipe | mark only | block where the owner says |
| O21 | The two new catalogue products | vendor-level entries as above | leave them out; floors only |

## Proposed tracking issues (milestone "SPEC29: thin gauges, literature values, mixed spray headers")

1. **Correct the documents that understate what is published (SPEC29 p1).** Seven register and
   gap-study rows say "not found" or "abstract only" where the second literature pass found more.
   Reword them with source and read level; add the thin-foil wording of the 8 µm guard. Docs
   only.
2. **Gauge floors as one table; honest marking (p2).** One data table: single sheet and doubled,
   build / cover with a mark / refuse. The engine, set-up check and recipe read it; the recipe's
   product gauge depends on the kind of last pass. Two pinhole tables corrected to their standards.
3. **Force records by gauge class (p3).** Published thin-pass forces as records beside the
   0.9 to 2.3 kN/mm gate; a mill-capacity reference of 3 to 6 kN/mm. The gate is unchanged;
   switching it is an open point.
4. **Thermal reference records (p4).** The measured foil-mill heat split with its pass data, and
   the closed-cooling-zone record (7 to 10 K). References beside the demos' values; nothing
   changes in the models.
5. **Published stack law for wound foil (p5).** Digitise the published figure first (research
   step N.R1). Then the law becomes the winding model's default within its range, marked "one
   gauge". L-COIL-09 reworded.
6. **Flow-stress references (p6).** Battery-foil strengths from a printed table as a named
   preset (never a default). A storage-softening statement in the softening rule. The two
   published bounds of the rate term shown beside the entered factor.
7. **Benchmark of a published foil-mill set-up force model (p7).** Re-read the source first
   (N.R6). Three printed passes, roll radius and friction unknown, said plainly. Verdict
   "indicative", never "within the band".
8. **Two catalogue products (p8).** Plain capacitor foil and aseptic carton foil, vendor-level.
   The battery entry gains the one-side-bright note. Product count 27 → 29; screenshots of the
   product list.
9. **Mixed nozzle spacing in the engine (p9).** A row takes nozzle positions or blocks of
   (count, spacing), a nozzle type per block, part width, and a recorded side. Spacing checks use
   the real positions. Bit-identical without a layout; the six worked examples unchanged.
10. **Typical spray headers per mill class (p10).** Foil mill, foil mill with fine edges,
    four-high and six-high cold mill, a published mixed can-stock header. Every value tagged
    published or assumed; offered as a starting point, never a default.
11. **Roll gap to an 8 µm strip (p11).** The second foil model as a fallback below 12 µm where the
    default refuses. Thin passes shown at two friction values (fits, labelled). No committed
    result changes.
12. **Doubled pass as one strip of twice the gauge (p12).** An estimate block in the set-up check,
    the recipe and the survey, marked everywhere. Never the headline. Floors per sheet; below 4.0
    µm refused.
13. **Single sheet from 8 down to 6 µm (p13).** Read the open minimum-thickness papers first
    (N.R3). The second foil model alone moves to 6 µm for single sheet, with the cover mark.
    Below 6 µm nothing runs.
14. **Doubled-pass rule rows; particle statement (p14).** Published practice for the doubled
    pass as marks (reduction, speed, roughness, partner sheet, width). The pinhole rule shows its
    particle context and the 6.35 µm reference count. Nothing blocks.
15. **Gauge noise beside the thickness budget (p15).** The gauge's noise against the tolerance
    band, entered or the vendor figure as a reference. The budget's sums unchanged. A doubled
    pack's reading says "per sheet by weight".
16. **Flow stress with an anneal step (p16).** Full or partial anneals inside a route. Published
    anneal and strength figures shown as references. No default drop.
17. **Plausibility band for the spray coefficient (p17).** Read the unread source first (N.R2).
    Compared only through the wetted arc; a reference otherwise. The existing verdict unchanged.
18. **App: thin gauges and the doubled pass (p18).** The recipe's product gauge by kind of pass;
    floor, records and friction lines on the set-up result; the doubled estimate part. No new
    question; counts pinned; screenshots at both sizes.
19. **App: spray blocks, typical headers, stack law (p19).** Blocks as fields of the existing rows
    question; a typical-header link; the drawing's label. No new question; counts pinned;
    screenshots at both sizes.

## Amendments (as built)

**A1 (packages 1 to 4, 6 and 8 to 10 as built; the research re-reads), 2026-12-06.**

*As built.* Packages 1, 2 (`1316612`, `7d244f3`), 3, 4, 6 (`74b371b`, `64cd5f2`, `7ba47c7`) and
8, 9, 10 (`7b12fc2`, `b4473dd`, `7d72667`, test correction `d43d6fb`) are on the work branch.
Differences from the package texts:

- Package 2: the three floor flags stay inside the floor records and are registered in
  `limitations.BLOCK_FLAG_REGISTER`, not in a result's top-level flag list (the app does not
  translate them yet; package 18 moves them). `bite_source` has five values, not three.
- Package 3: the battery-foil demo's 12 µm single-sheet pass reads `NO_RECORD_FOR_THIS_CLASS`
  (no published single-sheet pass ends between 10 and 13 µm), not `ABOVE_PRINTED_RECORDS`; it
  reads above the mill-capacity reference. Widths are assumed for five of the seven patent
  records, and three more got an assumed width in the build, each tagged as an analyst choice.
- Package 6: the rate term read off a figure by eye is listed without a value.
- Package 8: **the one exception to "additive only" in this brief.** The two new products have
  the thinnest survey passes, so they rank first in the three bite-free rankings of the product
  survey and the other 27 products move down two places; three rank correlations move in the
  fourth decimal and the summary counts 29. The 27 existing rows are identical and every
  ranking keeps its old order (checked by comparing the survey before and after). The aseptic
  carton foil's "rolled doubled" is derived from its gauge, not stated by a source; the entry
  says so. `tests/test_reject_limits.py` keeps 27 for the reports' matrix; the new records are
  in `SPEC29_REJECT_LINES`.
- Package 9: two more block flags (`SPRAY_LAYOUT_ENTERED`,
  `SPRAY_LAYOUT_SPACING_EVIDENCE_FROM_POSITIONS`). Two blocks meet at the mean of their
  spacings; blocks are centred by their nozzles. `side` is recorded and reported, not modelled.
- A lesson for the remaining packages: a package's gate must include the test modules of the
  earlier SPEC29 packages (`test_thin_floors`, `test_thin_force_records`,
  `test_literature_records`, `test_literature_material`, `test_spray_layout`,
  `test_spray_layout_typical`), not only the modules of the files it edits: package 9 broke a
  package 2 test that its own list did not run.

*The research re-reads* (`docs/research/band-screening-2026-11/literature-reread-steps.md`, cited
`RR`; scripts and digitised points in `prototypes/literature-reread/`). Each replaces the
"re-read first" entry of section N for its number:

- **N.R1 done (package 5).** The stack law of L2-OND20 was digitised by script from the figure's
  embedded image (point uncertainty about ±5 MPa). Pfeiffer fit on loading, 5.72 mm stack:
  `K2 = 76.5`, `K1 = 0.50 MPa` (relative rms 2.9 %). **May be a default within 0.4 to 3.8 MPa,
  near 13 µm, oily 8079 foil**, with the mark "one measured law, one gauge". Not to be stretched
  to 7 MPa with the same constants: the 54 mm stack is 7 to 16 % softer (its own fit
  `K2 = 62.2`, `K1 = 0.81 MPa` over 1.9 to 6.8 MPa). Unloading is 2.4 to 6.4 times stiffer and is
  not modelled.
- **N.R6 done (package 7): reference record only.** The leading coefficient of the Q regression
  is printed once as 9.603 and three times as 8.603, and the paper cannot settle it: the
  coefficient enters only as its product with a friction value that is not printed. Package 7
  therefore encodes the three measured passes with the paper's printed K (so no speed or strain
  is assumed) and treats `coefficient × friction` as the fitted quantity, printing the implied
  friction under both readings; it is a record to compare with, not a benchmark the tool is
  held to. Still missing to reproduce a pass: roll radius, friction, the λ used, speed, temper,
  and which tension is entry.
- **N.R3 done (package 13): no published basis.** None of the four minimum-thickness papers
  gives a model check or a measured aluminium pass below 13 µm (one was read as an abstract
  only). **Package 13 does not move the single-sheet roll-gap reach below 8 µm.** It reduces to:
  the single-sheet band 6 to below 8 µm stays "covered with a mark, not solved", and Stone's
  printed minimum-gauge form is added as a context value beside the floors (it gives 20 to
  29 µm at the battery-foil demo's inputs, above what routes already make, so it is said to be
  context and not a floor).
- **N.R2 done (package 17): the basis of the band is corrected.** The 1 to 4.7 kW/m²K band is a
  mean over about 0.9 m of roll surface per header, not the wetted patch; on the impact patch
  itself published oil values are 4 to 14 kW/m²K. Package 17 compares an entered coefficient
  only after stating which basis it is on, with both reference bands, and marks nothing
  "above" on a basis the sources do not use.
- **N.R8 done (package 14): reference record only.** The earlier "55 to 83 µm" is one inclusion
  of 55 × 83 µm; the densities (70 to under 18, then under 1 per 10⁴ m²) are confirmed; all of
  it is on 40 µm pouch foil. Package 14 quotes the repository's existing statement and may add
  these as context for pouch foil, not as a rule for thin foil.
- **N.R7 not obtained** (the nozzle marks are lost in the text copy); nothing waits on it here.
- Two sources (L2-WAN97, L2-YIN03) were read only as the text copy of a third-party document
  library, not from the publisher; they stay "FT through a text copy" and reference only.

**A2 (packages 5, 11, 12 and 13 as built), 2026-12-06.**

- **Package 5 (the published stack law).** Built as A1 says: a default only inside 0.4 to
  3.8 MPa near 13 µm, with its flags; outside that window the winding model keeps its own law.
- **Package 11: the second recorded exception to "additive only".** Below a 12 µm strip exit a
  pass that the sheet model and the default foil model both refuse is solved by the second foil
  model (`THIN_FALLBACK_BELOW_M`, L-THIN-03). In the product survey the two battery-foil grade
  cells at 15.8 → 10 µm (`battery_grade_matrix.cells[10]` and `[11]`) therefore change from "no
  roll bite" to a roll gap marked not credible (8.38 and 21.22 kN/mm, 3.64 and 9.23 times the
  reported battery-foil range), and their `rejected` key is removed. Nothing else in the survey
  changes and the ten worked examples only gain keys (checked key by key against the commit
  before). Accepted by the reviewer: the survey says what the engine says for the same pass, and
  a not-credible roll gap is shown with its mark, not hidden.
- **Package 11: what uses a not-credible fallback roll gap.** Nothing. The mill-limit check, the
  thermal check, the set-up rows for force, torque, power, chatter, softening and fire, and the
  recipe search read such a pass as "not credible: shown, not used". A credible fallback (inside
  0.9 to 2.3 kN/mm) is treated like any experimental thin-foil roll gap. For every case that
  existed before the package the status is the same; only the reason text differs.
- **Package 11: the open point L-LIM-06 (issue #62), not changed here.** A pass whose roll gap
  from the *default* foil model is marked not credible (the 12 µm pass of four worked examples,
  7.43 MN against a 5.97 MN limit) is still compared with the mill limits and the coil limit, as
  before. Whether it should read "not used" is the owner's decision; it would change four worked
  examples.
- **Package 11: a finding against the earlier research note.** The note says the second foil
  model stops between 7 and 10 µm at friction 0.05. On the battery-foil demo mill it returned
  58.1, 72.5 and 92.7 kN/mm at 10, 9 and 8 µm. It returns a force at every friction tried, so a
  returned number is no evidence that a pass can be rolled; the credibility mark is what counts.
  At friction 0.015 to 0.02 (the values fitted to published set-ups for hard tempers) the default
  foil model gives 0.67 to 3.47 kN/mm down to an 8 µm strip; at the demo friction 0.03 it gives
  no roll gap below 12 µm.
- **Package 11: sums in the second foil model run left to right** (`halfspace_bite._sum`).
  Python 3.12's built-in sum of floats is compensated and 3.10's is not, so the two new survey
  cells differed in their last digits between the two versions. Stored results and the benchmark
  rows of the register are unchanged by it.
- **Package 12 (the doubled pass).** Shown as an estimate, one strip of twice the gauge, beside
  the unchanged statement that the doubled pass is not modelled; nothing else reads it
  (L-THIN-05, L-RECIPE-10). Without a route the recipe proposes the gauge before doubling as
  product gauge per sheet / (1 − 0.5); `setup_check.recipe.doubled_reduction` overrides the 0.5
  and is written to the validated case only when the case enters it (R3). Additive.
- **Package 13.** Reduced as A1 says: the reach stays at 8 µm for every model, 6 to below 8 µm
  single sheet stays covered with a mark, and Stone's printed minimum gauge is shown as context
  (14.7 to 48.9 µm at friction 0.015 to 0.05 on the demo inputs; "context, not a floor").
  Additive.
- **Carried to the app packages (18, 19):** words for `THIN_PASS_SECOND_FOIL_MODEL_FALLBACK`,
  `ESTIMATE_ONE_STRIP_OF_TWICE_THE_GAUGE` and the three stack-law flags; the friction pair with
  its conclusion sentence; the "not used" reasons; the doubled-pass estimate; Stone's context;
  the recipe's `doubled_reduction`.
- **The integration run** covers every `tests/test_*.py` module on both Python versions.
  `tests.test_observations` and `tests.test_studies` import a sibling test module and run only
  through test discovery (`unittest discover -s tests -p <file>`); both pass that way.
- **A stale count found by that run.** `tests.test_route_friction` pinned 19 products without a
  published flow-stress figure; package 8 had added two products and its gate did not run that
  module, so the test failed on the pushed branch from package 8 until this integration (the
  count is now 21 of 29). The lesson of A1 is widened: an integration runs every test module,
  not a list.

**A3 (packages 14, 15, 16, 17 and 7 as built; the engine part of this brief is complete),
2026-12-06.** All five are additive: the stored results only gained keys (checked key by key),
and no existing value changed. Every test module (204) passed on Python 3.12 and 3.10.

- **Package 14 (rule rows of the doubled pass; the particle context of the pinhole rule).** The
  doubled pass of the set-up check gains rule rows that mark and never block: reduction against
  at most 50 % for a hard pack and against the published 50 to 62 %; exit speed against 350 to
  750 m/min; finishing-roll roughness against Ra 0.03 to 0.06 µm at 6.5 µm per sheet and
  thinner; the partner of a 4.5 µm sheet at most 6.5 µm; width at 4.5 µm per sheet; more than
  two sheets refused as not modelled. A rule without its value reads "needs this input"; none
  has a default. New optional inputs under `setup_check.doubled_inputs`. The pinhole rule gains
  a context block it does not use, with the particle numbers said to be for 40 µm pouch foil
  (A1, N.R8). L-THIN-07. *Against the notes:* one earlier note gives the partner sheet as "at
  most 7 µm"; the later note and this brief give 6.5 µm, which is used. The finishing roll of
  one cited route (Ra 0.09 µm) lies outside the published 0.03 to 0.06 µm; the rule says so.
- **Package 15 (gauge noise beside the thickness budget).** The thickness row of the last checked
  pass shows the gauge noise at two standard deviations, entered or a vendor's stated ±0.10 µm
  marked as such, as a share of the tolerance band: 19 % of ±3 % at 18 µm on the demos, 62 % of
  ±2 % at 8 µm and 83 % of ±2 % at 6 µm in the tests. It is not added to the budget and changes
  no status. L-THIN-08.
- **Package 16 (flow stress with an anneal step).** `hardening.anneals`: a full anneal restarts
  the strain at zero, a partial one lowers the flow stress by an entered fraction. Read by the
  pass flow stress and the recipe's flow-stress rule; without anneals the old code path runs
  unchanged. Published anneal schedules are shown beside an entered one as references and never
  used. L-MAT-04 amended.
- **Package 17 (reference bands for the spray coefficient).** As A1 (N.R2) rules: the entered
  coefficient's basis is stated first, and each band is compared only on its own basis (1 to
  4.7 kW/m²K as a mean over about 0.9 m of roll surface, only when the roll circumference is
  within 20 % of that length; 4 to 14 kW/m²K on the sprayed patch, only through an entered
  wetted arc). Nothing is marked "above" on a basis the sources do not use. L-HEAT-03 amended.
- **Package 7 (the published set-up force model): a reference record only**, as A1 (N.R6) rules.
  Three measured passes with the paper's printed constant; the fitted product of coefficient and
  friction; the implied friction under both readings of the misprinted coefficient (0.017 to
  0.036 or 0.019 to 0.040). The tool's sheet model needs 0.058 to 0.106 on the same passes,
  about three times as much, and finds no friction for three of the twelve radius cases. This is
  recorded, not judged: roll radius, the paper's friction and the temper are not printed.
- **Carried to the app packages (18, 19), in addition to A2's list:** the block flags
  `DOUBLED_PASS_OUTSIDE_PUBLISHED_PRACTICE` and
  `ANNEAL_DROP_BELOW_THE_LAWS_INITIAL_FLOW_STRESS`; the result keys
  `setup_check.doubled_pass.rules`, `recipe_checks.pinholes.context`, `measurement_noise` on the
  thickness row, `plausibility_band` on the spray finding, `process.flow_stress.anneals`; the
  inputs `setup_check.doubled_inputs.*`, `measurement.thickness_gauge.noise_m`,
  `hardening.anneals`.
- **Integration.** The five commits sit on the head that holds the finished charts package
  (SPEC28 package 10); the browser suite and the app, set-up, recipe and thin-gauge unit modules
  were run again on that combination before the push.

**A4 (packages 18 and 19 as built; the brief is complete), 2026-12-07.** The app now shows what
the engine packages compute. The pinned counts of the cause-finding path (31 / 44 / 223, 29, 14,
139) and the two cards of the front page are unchanged; no question was added.

- **Package 18.** The recipe's "Product gauge" follows the gauge floors by kind of last pass
  (refused below 6 µm single sheet and below 4.0 µm doubled; the bands above them accepted with
  their mark under the field; below 8 µm with the kind unknown the field asks for it first). On
  the set-up result a thin pass carries one short line on the model row, the force against the
  printed records, and a fold "At two friction values" with the conclusion sentence, the reasons
  where a roll gap is not used, and Stone's minimum gauge as context. A doubled product gets the
  card "The doubled pass, estimated as one strip of twice the gauge": every number is called an
  estimate, and the rule rows of published practice are a fold. The thickness row carries the
  gauge-noise line. The recipe card shows the doubled estimate after the proposal and the
  pinhole lines ("by agreement" and the context block). "How far to trust this" gains the spray
  reference bands, each on its own basis.
- **A doubled product without a route is now accepted** when a product gauge per sheet is given
  (the engine's 50 % rule, O5); before, the app always asked for the route.
- **"Shown, not used" is said only where the engine leaves a value out** (a not-credible fallback
  roll gap). A default-model value marked not credible that is still compared with a limit reads
  "marked not credible", with the reason, and its status says so (the open point L-LIM-06, issue
  #62, is unchanged).
- **Flags.** Twelve flags got plain words and moved from `BLOCK_FLAG_REGISTER` to
  `FLAG_REGISTER`; the block register is now empty. Two sentences that understated what is
  published were corrected (the rate-factor flag and the stack-law flag), with the help texts
  that said the same.
- **Inputs left to the case file and the data sheet** (no existing question could hold them
  without a new question): `setup_check.doubled_inputs.*`, `setup_check.recipe.doubled_reduction`,
  `measurement.thickness_gauge.noise_m`, `hardening.anneals`. The rule rows that need one say so.
- **Package 19.** The rows question of the spray header gains five optional fields (nozzles and
  spacing per block, first nozzle from the barrel end, pattern width per block, side of the
  roll); blank fields give the same case as before, byte for byte. The header drawing names the
  blocks. A link fills a typical header for a foil mill or a four-high cold mill, spray answers
  only, each marked "typical (literature), not your mill's"; the spray cooling strength is never
  filled. The stack-law question offers the published law with its range. The data sheet carries
  the new fields.
- **A defect found on the way:** entering spray rows on a starting point with marked nozzles
  failed in the engine because the app counted header nozzles only; the nozzle layout now uses
  the engine's count whenever the case has spray rows.
- **Schema:** summary revision 5 (`spray_bands`; `thin`, `noise`, `doubled_part` in the set-up
  view; `doubled_row`, `pinholes` in the recipe view), meta revision 5 (`typical_headers`), check
  reply revision 3. Older stored runs open.
- **The third recorded exception to "additive only" (decided by the reviewer):** the stale
  sentence in `recipe_rules.LIMITATIONS` about the source of the pinhole table was corrected. It
  changes exactly `recipe_checks.limitations[3]` in five stored results and one line in each of
  their reports, checked path by path.
- **Fixtures.** No worked example has a thin or a doubled pass; two stored engine results
  (`tests/fixtures/thin/`) are made from the engine tests' own fixtures by a script kept beside
  them.
- **Register:** L-APP-29, L-APP-30.

### A5 — End steps (2026-12-07)

Done together with the end steps of SPEC28 (its amendment A11 has the suite, the slow modules, the
guide and the pictures).

- **Stored results over the whole brief.** Twelve commits since `c20a3df` touch `artifacts/`:
  packages 2, 3, 4, 6, 8, 11, 12, 13, 14, 15 and 17, and the wording correction of A4. Compared
  key by key from the commit before package 1 (`507d333`) to the end: every change is an added
  key or a grown list except the three recorded exceptions (A1, A2, A4), and the hypotheses are
  the same in every result. In the survey the 27 older products keep their order and move down
  two places in three rankings.
- **Gap study, section 11:** the status word `REFERENCE_ONLY`; rows TF-1 to TF-8 (the thin-foil
  note's ranks) and L2-1 to L2-8 (the literature build items). Not built: TF-3 (friction for thin
  passes from a mill log, issue 21). Research steps not done: N.R4, N.R5, N.R7.
- **Corrected as out of date:** `docs/capabilities.md` (roll stack, buckling, roll kiss, ten
  demos, the thin fallback and the doubled estimate), register row L-COIL-17 (the 250 to 400 K
  range of the ambient temperature), the docstrings of `halfspace_bite.py` and `band_sensors.py`.

### A6 — What the engine takes from the half-space model, and the fourth recorded exception (2026-12-07)

Found by the first run of the whole suite on Windows (pull request 87).

- **What failed.** `tests/test_band_survey.py` compares the regenerated product survey with the
  stored one, text for text. On Windows with Python 3.12 one force of the two battery-foil cells
  that the half-space model solves (package 11, amendment A2) differed in the eleventh digit:
  3.6422526412 against 3.6422526411 for the force ratio.
- **Why.** The half-space solve stops at a tolerance (`_NEWTON_TOL` 1e-11, `_CHORD_TOL` 1e-10)
  and its sensitivities are central differences of such solves. A C library whose `math.log` is
  one unit in the last place off gives forces that agree to about 2e-11 and sensitivities that
  agree to about 1e-8. Measured by making the two cells with a logarithm perturbed by one unit
  in the last place: ten stored values moved, by 7e-12 to 1.4e-8. Before package 11 no stored
  result held a value of this model, so nothing showed it.
- **What was built.** `halfspace_bite.engine_values` and `engine_nominal`: the engine
  (`band_diagnosis._BiteCache`, `band_process` pass heating) takes the model's nominal values at
  8 significant digits and its sensitivities at 5. The solver's own callers (the benchmarks) get
  the full values; the entered gauges and the warm-start solution are not touched. With it the
  perturbed run gives the same text as the unperturbed one
  (`tests/test_band_halfspace_digits.py`).
- **The fourth recorded exception to "additive only".** Fourteen values in
  `battery_grade_matrix.cells[10]` and `[11]` of the product survey change: the force and its
  ratio by 2e-8 to 3e-8, and the five values per cell that read a sensitivity (the critical
  speed and its ratio without roll-gap damping, the three stripe values) by 5e-6 to 2e-5. No
  status, no verdict and no word of the report changes; the report file is the same byte for
  byte. Every other stored result is unchanged (none holds a value of this model).
- **Also fixed:** `tests/test_band_app_spray.py` built a file path by splitting on a forward
  slash, which fails on Windows.
- **Lesson.** A value from an iterated solve is stored at the digits the iteration reproduces,
  not at the sixteen a float prints. The whole suite runs on Windows only in a pull request, so
  a brief that adds a stored value from a new model opens one early.

### A7 — Three set-up rows compared only where their limit applies, and the fifth recorded exception (2026-12-23)

Owner's decision of 2026-12-22 (issue 88).

- **What was built.** Three statuses in `reject_register.ROW_STATUSES`:
  `NO_COMPARISON_OTHER_ALLOY` (herringbone, `band_signatures.hard_al_mg`),
  `NO_COMPARISON_NEEDS_TENSILE_STRENGTH` (strength; the optional input
  `setup_check.measured_strength`) and `FORWARD_SLIP_NOT_USED` (skidding; `foil_bite.LARGE_SLIP`).
  A row with one of them keeps its value and its limit, has no margin, heads no pass and is not
  counted as outside a limit.
- **The fifth recorded exception to "additive only".** In the five set-up worked examples the
  status, sentence and margins of these three rows change, and with them what is formed from
  them: the status counts, the closest row of a pass, the windows and moves that named one of them.
  No value and no limit of a row changes. `recorded_exceptions.json` beside `verify_additive.py` names each
  changed place with the digest of its value before and after; the check accepts these and
  nothing else (`tests/test_verify_additive.py`).
- **Not changed.** The recipe search still marks a pass above 40 % reduction (its marking tier
  `herringbone_band`), whatever the alloy.

### A8 — Engine texts corrected at the source, and the sixth recorded exception (2026-12-24)

Owner's decision of 2026-12-24, after two role reviews (rolling and process engineer;
metallurgist).

- **What was changed.** Words of engine texts that said something wrong or used a misleading name:
  the published thickness tolerances with their gauges, whose wetting requirement it is and for
  which gauges, "wetting tension" for "wetting value", "Al-Mg alloys with 2 % Mg or more" for "hard
  Al-Mg alloys", the source of the minimum tensile strength, the particle-to-metal interface of
  the pinhole context, the levers named after rolling oil and a light skin pass, "oil film ÷
  roughness" for "Lambda", laps for wraps, the spray check with the mill's own coolant instead of
  water, the fifth-octave band of the tool's own rule (500 to 1200 Hz), "the limits that stop a
  pass" for "the blocking limits", and the scope of EN 546-4.
- **The sixth recorded exception to "additive only".** In the eleven worked examples these
  strings change: 446 places in all (along-coil 43, battery-foil 18, bearing-order 18,
  lengthwise-bands 18, machine-today 43, mill-data 21, realistic-header 18, recipe 159,
  setup-check 43, setup-check-forces 47, thin-gauge-chatter 18).
  No number, status, score, order, id, key or limit changes. `recorded_exceptions.json` names each
  place with the digest of its value before and after under `sixth`; 33 of them also stand under
  `files` (the fifth), whose value after is the sixth's value before. The report pages hold the
  same words.
- **Results stored before.** The summary layer keeps its names for the old texts, so a result
  stored with them reads the same on the page (`tests/test_engine_text_corrections.py`).
- **Left as they were.** The cause criterion "worse toward outer wraps" and the measurement
  "Measure the dyne level ..." are looked up as strings by the summary layer. The two results
  under `tests/fixtures/thin/` were made before A7: remaking them changes statuses and numbers, so
  they keep the old texts.

### A9 — The herringbone band in the recipe search only where it applies, the last old engine words, and the seventh recorded exception (2026-12-24)

Owner's decision of 2026-12-24. It amends the last point of A7 ("Not changed. The recipe search still
marks a pass above 40 % reduction ..., whatever the alloy"), which described the tool until this
date.

- **The band in the search.** `recipe_search.py` marks a pass on the herringbone band (0.40), and stops
  it there when `blocking` names the band, only where `band_signatures.hard_al_mg` says "yes" (an
  Al-Mg alloy with 2 % Mg or more). For "no" and "not known" the check of each pass is
  `NO_COMPARISON_OTHER_ALLOY`, with the reduction, the band and the reason in the words of the set-up
  row, no margin and no mark, also when the band was asked to stop a pass; the band is then in no set of
  limits the search counts. One rule, `setup_check.herringbone_scope`, serves the row and the search. The
  recipe record and the comparison with the plant's values follow: no window from the band there.
- **Not changed.** The band stays 0.40 and the most reduction in one pass 0.60.
- **The basis, said once per search.** Where the tool applies the band: our reading of one laboratory
  series on 5754-O at sheet gauge; one patent (US 5,508,119) gives about 45 % per pass as the usual
  limit for alloys other than 1100 and herringbone at 55 % or more with ground rolls. For another
  alloy, or one not known: the reduction is shown beside the band and not compared, and the patent's
  statement, which the tool does not apply. For a product of 0.2 mm or less also: no comparison is not
  a finding of no risk; on foil, herringbone is published as a breakdown of the oil film, with the
  rolling oil and the heat load of the pass, a lower reduction being one of the published remedies.
- **Not settled.** The patent writes "alloys other than 1100"; "Al-Mg alloys with 2 % Mg or more" is
  the tool's own derivation (register L-RECIPE-04).
- **The band is no longer called published.** The set-up row, the search, the recipe record and the
  help say "our reading of one laboratory series, applied by the tool to Al-Mg alloys with 2 % Mg or
  more". The stored origin code of the row's limit stays `published`, so it counts in the smallest
  margin and in the windows of a recipe value as before; the row's words, the page and the report say
  "our reading" for it.
- **The last old words of the engine, renamed at their source.** "Oil film ÷ roughness" for "Lambda" in
  prose, "matt" for "matte", "a limit that stops a pass" and "a limit that only marks" for the
  blocking and the marking tiers, laps for the wraps of a coil, "wetting tension" for the dyne level
  and the wettability in mN/m, and "incoming coil" for "mother coil" where the ridge of the incoming coil is
  meant.
- **The seventh recorded exception to "additive only".** 537 places in three groups. 228 in the recipe example from the
  herringbone band (its marks, checks, cells, entries, counts and sentences, and the count with every
  tier stopping a pass, which went from 6 passes to 4). 163 in the eleven worked examples and
  the product survey where only the renamed words changed (along-coil 19, battery-foil 10,
  bearing-order 7, lengthwise-bands 7, machine-today 19, mill-data 10, product-survey 1,
  realistic-header 10, recipe 49, setup-check 12, setup-check-forces 12, thin-gauge-chatter 7). 146 in
  the five examples with a set-up check where only the words on the herringbone band changed, no
  longer called published (along-coil 28, machine-today 28, recipe 23, setup-check 28,
  setup-check-forces 39, seven of them the name of the row in the table of what the logged force
  holds). No proposed gauge, force, temperature, score, order or id changes.
  `recorded_exceptions.json` names each place under `seventh`, and the third group again under
  `seventh_groups`.
- **Results stored before** read the same on the page as new ones (`tests/test_seventh_exception.py`),
  but for one part of the source line of the herringbone row: "seen only as a citation" stands as
  stored, where a new result says the text was read.
- **Left: the diagnosis screen.** It still read the reduction against 0.40 and 0.45 for any alloy;
  changed by A10.
- **Left as they were.** Formulas in Lambda; the unit code `wraps` of an input (its words are laps);
  "worse toward outer wraps" and "Measure the dyne level ...", looked up as strings; the wettability
  classes of the standards and the class name `surface_oil_wettability`; titles of sources; the
  mother coil of a cast streak (several coils of one cast); a strip that wraps a roll.

### A10 — The herringbone band in "Find causes" only where it applies, and the eighth recorded exception (2026-12-29)

Owner's word of 2026-12-29 ("complete pending tasks"), on the proposal of 2026-12-25. It closes the
point A9 left open. Basis: `docs/research/band-screening-2026-11/herringbone-on-foil.md`.

- **The rule.** `screens.herringbone` and the item "pass reduction" of the herringbone cause compare the
  reduction with the band only where `band_signatures.hard_al_mg` says "yes". Else the screen's status
  is `NO_COMPARISON_OTHER_ALLOY` with no risk level, and the item is neutral at every reduction: it
  neither supports (from 0.40) nor contradicts (below 0.25). The band and its numbers did not move.
- **The cause stays for every alloy**, judged by the shape of the marks, their spacing against the
  contact length, the gauge and the film ratio.
- **The oil.** The set-up row's sentence on foil names both published directions of the oil
  temperature. The cause no longer advises a more viscous oil: that is a remedy of sheet mills, and a
  foil producer gives the opposite for a mill that holds the gauge by speed.
- **The eighth recorded exception to "additive only"**: `recorded_exceptions.json`, `eighth`. The
  score of the herringbone cause falls by 2 (from -3 to -5) in the eight examples on AA1235, all at 40 %
  reduction or more; it stayed "does not fit" in each, since the marks there run along the strip. In
  three of them it changes places with the grinding feed marks, so every field of both is listed. The
  two examples on AA3104 keep their scores and lose the comparison; the one on AA5052 keeps both. The
  words of the remedies change in all eleven.

### A11 — The twelve findings of the council review, and the ninth recorded exception (2026-12-29)

Owner's word of 2026-12-29 ("Merge, then fix the 12"). The findings are those of the review of the same
day; each was reproduced on the code before it was changed, and has a test in
`tests/test_council_findings.py`.

- **1, skidding.** The remedy "raise reduction slightly" is gone: at low friction the foil model's slip
  falls as the reduction rises. It now says lower the reduction, or raise the exit tension or lower the
  entry tension, and that tension and speed also move the exit gauge on a foil mill.
- **2, a pass without a roll-gap result** reads "not calculated", first, in the headline, the summary and
  the report, and has no closest limit.
- **3, mark spacing with a forward slip that is not reliable.** No spacing is a strong match; of several
  mark counts the smallest is taken (L-BITE-19). 882 mm marks of a 280 mm work roll at 15 µm now name the
  work roll before the backup roll. This was the last open item of issue 100.
- **4, drive vibration** no longer collects points from a mark once per roll turn (L-DYN-16).
- **5, chatter** no longer leads on the direction of the marks and the computed speed margin alone
  (L-DYN-15).
- **6, starting strengths** of can body and can end stock and of the two capacitor anode foils come from
  published as-rolled strengths, not from the general 180 MPa.
- **7, checks by hand** at rolls, wipers and coils say that the mill is stopped and locked out or the reel
  stands still. The lock-out procedure itself stays the plant's own.
- **8, torque.** The one published foil torque lies above the model's, so no text calls the power an upper
  estimate; `q_bar` joins benchmark `BT-V2`.
- **9, fire.** Below the flash point is no fire clearance: oil mist can ignite below it (L-HEAT-11).
- **10, skidding with a slip that is not reliable** counts neither way.
- **11, unit slips** of spans, roll masses, contact stiffness, damping, moduli, Poisson's ratio and deflector
  diameters are refused beside the field (L-APP-48).
- **12, two runs of different versions** are compared with a note (L-APP-56).
- **The ninth recorded exception to "additive only"**: `recorded_exceptions.json`, `ninth`. In the eight foil
  examples the score of the skidding cause rises by 2 (from -8 to -6), since the model's slip there is not reliable; it
  still does not fit, since the marks run along the strip. In the bearing example the drive vibration falls
  by 2 (from -6 to -8), since the spacing kept at two speeds. These causes change places with neighbours
  that do not fit either, so every field of them is listed. No cause that fits moved in any example. The
  other two examples change in words only. The product survey takes the four published strengths, which
  moves the four products and their places in the rankings; can end stock (440 MPa, 274 µm) now falls to
  the foil roll-gap model.

### A12 — The ten fixes of the foil science review, and the tenth recorded exception (2026-12-30)

Owner's word of 2026-12-30 ("All ten fixes"), on the science and market review of 2026-12-29. Each fix has
a test in `tests/test_science_council_fixes.py`.

- **1 and 2, friction and the foil roll-gap model, together.** The friction backed out of eight published
  passes with a printed force falls from about 0.05 on foil stock to about 0.022 on thin foil; the demos
  used 0.03 on every pass. The mattress model gives too little force on thin foil. One change alone would
  have made the forces worse. `physicroll/friction_start.py` holds the friction by entry gauge with its
  range and sources. The foil examples, the typical foil mill of the app and the product survey take it,
  with `bite_model: "auto_half_space"` and the computed heat share. The meaning of the options `auto`,
  `mattress` and `hitchcock` did not change, and an entered friction is never replaced.
  `foil_regime.friction_range` gives the force at both ends of the range (L-FRIC-12, L-BITE-20).
  The pass search takes the friction of a proposed pass from the route by its entry gauge (L-RECIPE-02).
  Ruling B of package 11 (a not-credible pass below 12 µm is shown and not used) also holds with
  `auto_half_space`.
- **3, forward slip.** Slip is called large above 0.15 or above the slip a foil producer plans at that gauge
  (25 % at 23 µm and below, EP 1 365 868 B1), whichever is higher. A mark spacing on foil is judged over the
  range from no slip to the larger of the model's and the planned slip (L-BITE-19).
- **4, exit temperature.** With the computed heat share the work roll enters at the temperature the spray
  leaves it at, not at the oil temperature; share and temperature are solved together (L-HEAT-04).
- **5, spray.** The roll crown and the stripe are also given at 1000 and 500 W/m²K (L-HEAT-03).
- **6, flatness.** Where the two estimates of the tension feedback give different band states at 0.2 mm exit
  or less, the state reads undecided and counts for no source of marks (L-SHAPE-02, L-SHAPE-19).
- **7, chatter.** The computed speed margin counts a little only, and is never the closest limit of a set-up
  check (L-DYN-15).
- **8, tolerance class.** With no class entered, the ordinary class of the product's standard is compared
  (GB/T 33143 for battery foil); a tighter class reads "not ordered" (L-SET-02).
- **9, pinholes.** The limits of every table that names the product are shown, the tightest first (L-SET-03).
- **10, starting strengths** of capacitor and can products: already in through A11, item 6.
- **The names of the foil models** in the texts are now what they are, "mattress" and "half-space", no
  longer "default" and "second".
- **What follows from them in the examples.** The recipe example proposes 6 passes (4 before): four and
  five passes fail only on the 80 °C coil limit, which the search applies to every pass and not to the
  last one alone. The last pass of the machine-today example leaves at 91 °C, above the published 80 °C
  (69 °C before). No route of single-sheet hard foil from 50 to 9 µm is found on the doubled-pass
  example, since neither foil model is credible there below about 12 µm.
- **Along the coil.** With the half-space model, a state at a friction law's end (never at the held
  friction) that would take more than 6 kN/mm, more than foil mills are built to apply, is refused with
  that reason (L-COIL-RUN-03). `off_gauge_length.no_thickness_m` is the smaller of the
  two gauge responses.
- **Links of the settings.** With the computed heat share the settings that change it reach the strip
  temperature; the table of links says so (`reject_register.HEAT_SHARE_SETTINGS`, L-SET-10).
- **Speed of the half-space model.** The solver takes half the time (analytic derivatives of the boundary
  motions, one table per grid); the results are the same to 1e-10 and the published case is unchanged.
- **The tenth recorded exception.** Nine files are computed from other inputs or by the new defaults, so
  each is one recorded place, the whole file (path `''`); the lengthwise-bands and thin-gauge-chatter
  examples are recorded place by place; the bearing-order example did not change.
- **Two order-of-magnitude comparisons that read the battery-foil example** moved
  (`benchmarks.RECORDED_ON_SPEC29_A12`): the residual of the simulated flatness loop from 3.25 to 2.21
  I-units (published band 6), and the time constant of a zone step as measured hot from 34.5 to 68.9 s
  (published 20 s), which is worse.
- **Tests.** Tests on other subjects that pin numbers of the foil examples read the inputs before this
  amendment (`tests/fixtures/scenarios_before_a12/`), so that they still check that the engine gives the
  same numbers for the same inputs.

### A13: the double pass checked like the other passes (2026-12-30)

The owner asked for thin gauges to be shown as a double pass and for the double pass to be modelled more
fully. Built on A12.

- **The pack as a pass of its own** (`physicroll/doubled_pack.py`, `setup_check.doubled_pass.pack`,
  L-THIN-09). The two sheets are one strip of twice the gauge, the pass under study of its own case on the
  lean set-up path, computed beside the states of the route when `per_pass` is "all". The fillers of the
  set-up table form the rows. Thickness is judged per sheet. Three classes of the loose sheet are left out
  with a reason, and so is the comparison with an exit temperature limit (A14). Every row stays an estimate: apart, not counted, not the headline, read by no cause.
- **Friction of the pack** (`friction_start.PACK_ANCHORS`, L-FRIC-13). Fitted to the eight published double
  passes with a printed force. Used for a proposed double pass whose route holds only the tool's own
  starting frictions, and for the product survey; an entered friction is never replaced.
  `doubled_pass.friction_range` shows the force at both ends.
- **A double pass that is not in the route.** With a product gauge below the last gauge of the route, the last
  pass of the route was taken for the double pass and left unchecked. Now every pass is checked and the
  result says that the double pass is not in the route (`route.doubled_pass_in_route`).
- **The eleventh recorded exception.** The doubled rows of the product survey (`one_strip_estimate`) are
  computed at the friction above; no ranking reads them. No other example has a doubled last pass.
- **Not checked.** No published roll-force model of two sheets was found; slip between the sheets, unequal
  sheets, the matt side and pinholes are not in the model.

### A14 — Exit temperature limits that can be changed, and the twelfth recorded exception (2026-12-31)

Owner's word of 2026-12-30 and 2026-12-31: does another exit temperature limit change the number of
passes, does the app allow it, and what do plants allow. The search held every pass of a collector foil
to the 80 °C the source prints for the coil leaving the final pass (SPEC27, O6), offered no way to change
it, and had no limit for other foil. (A13 and the eleventh recorded exception are the double pass's.)

- **Two limits** (`physicroll/exit_temperature.py`, one rule for the search, the thermal check and the
  coil-temperature row of the set-up table): the passes before the last, and the last pass. Not entered:
  110 °C on every pass before the last where the route ends at 0.2 mm or thinner [PT-T40, JP2002-224710A,
  EX: Al-Fe foil held to 70 to 110 °C on every pass, 2.5 to 3.5 strip breaks per tonne above 110 °C
  against 0 to 1.0]; 80 °C on the last pass of a collector foil [PT-T1, PT-T2]; the limit of the other
  passes on the last pass of any other product. Using the 110 °C for foil alloys other than Al-Fe is the
  tool's own step [D]. This replaces O6 of SPEC27.
- **Input**: `setup_check.recipe.exit_temperature_limit_k` and `last_pass_exit_temperature_limit_k`,
  313.15 to 473.15 K, kept only when entered (R3); in the app two questions under "How the tool chooses".
  An entered limit is said to be entered everywhere; the thermal check then gives `entered_high` and the
  verdicts `WITHIN_ENTERED_LIMIT` and `ABOVE_ENTERED_LIMIT`, and `published_high` stays empty.
- **What stays**: the published statement on strength and elongation after the last pass is given whatever
  limit was entered. The tier's id stays `published_product_limit`. Where the last pass is not known the
  thermal check holds every pass to the last pass's limit, as before. Without a product there is no limit.
- **The doubled last pass** is not compared: every proposed pass is then a pass before the last.
- **What follows in the examples**: the recipe example proposes 4 passes (6 before; strip exit 95.5, 105,
  89.2 and 75.6 °C). In the other foil examples the first passes, above 80 °C and below 110 °C, now read
  within their limit.
- **The assumption that decides it**: every pass enters at the strip entry temperature entered, so the coil
  has cooled since the pass before. The search says so in its sentences (L-RECIPE-11).
- **The twelfth recorded exception** holds the changed places of the regenerated examples.
- **Tests**: `tests/test_exit_temperature_limits.py`.
