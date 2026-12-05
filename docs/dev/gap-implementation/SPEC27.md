# SPEC27 — The recipe: propose a set-up per pass and per state of the coil, then check it

Repository `/home/user/PhysicRollModel`, branch `claude/rolling-mill-stress-simulation-5kydfq`,
planned against commit `221bd04` (the merge of pull request 12: Phases 4a and 4b, SPEC26 and the
interface review are built). Seven work packages, executed one at a time in the order given, each
leaving the repository green. A coder reads section R (rules), section 0 (what the planner
measured) and then ONE package; nothing else in this brief is needed for that package. Do not
commit or push. Do not touch `docs/dev/` (package 7 edits only
`docs/dev/gap-implementation/app-page-sources/` and runs `build.py`).

Sources of every new fact: the Phase 4 repository report
[`phase4-repo-and-framing.md`](../../research/band-screening-2026-11/phase4-repo-and-framing.md)
(cited `P4R Part n`), the Phase 4 literature report
[`phase4-literature.md`](../../research/band-screening-2026-11/phase4-literature.md) (ids `P4-...`,
cited `P4L Part n`), the transitions research
[`transitions-models-and-open-data.md`](../../research/band-screening-2026-11/transitions-models-and-open-data.md)
(ids `TR-...`, cited `TR Part n` and `TR judgement`), the foil product report
[`product-requirements-foil.md`](../../research/band-screening-2026-11/product-requirements-foil.md)
(ids `PQF-...`), SPEC24, SPEC25 and SPEC26 with their as-built amendments, the code as built (cited
`module.py:line` at commit `221bd04`), what this brief derives (`[derived in SPEC27]`) and what the
planner computed (`[computed, prototypes/recipe/<script>]`). Nothing else is a source. No network.
Tags are copied as printed and never upgraded.

## Scope and the owner's decisions (fixed; not reopened here)

**The ask.** The owner (a foil-mill person) wants a recipe: given the customer's product
requirement and the incoming stock, the machine settings for every state of rolling a coil —
threading, tension coming on, speeding up, the hand-over to the run, the run, the slow-down
trigger and the hand-over to slowing down, slowing down, the tail, the heel, "or any other state
possibly identified with this rolling". The first wording was "recipe verification": the result
must also check a recipe the plant already runs against what the tool proposes.

**What exists and the gap.** Today the tool **checks** a set-up the user enters (SPEC24: the
per-pass reject table, sensitivities, windows) and shows what happens **along the coil** at that
set-up (SPEC25: timeline, roll gap at each speed with the screw move and entry tension that hold
the gauge, reel budget, crown and bending along the coil, tail estimate), with friction backed out
of a logged force where one is given (SPEC26). It does **not propose** a set-up. This brief adds
the step from "check" to "propose, then check":

1. **The pass search** (P4R Part 4, rank 1 of P4R Part 7): from the stock gauge to the product
   gauge, the pass count and the gauge split (with mandatory transfer gauges), and per pass the
   run speed and the tensions, each with what binds it and the margin, the speed window per
   friction end of the set-up check.
2. **Propose, then check:** the proposed route becomes the route of the existing set-up check and
   is checked by exactly the code that checks an entered route (no second checker).
3. **The recipe record** (rank 3 of P4R Part 7, "one result per pass and per phase"): per pass one
   row of run set-points, and per state of the coil a table of set-points and expected values,
   each cell with its value, the limit that binds and the margin, the spread over the friction
   ends and a plain status (computed / needs this input / no model, with the reason).
4. **Verification:** the plant's own recipe values, for some or all cells, each shown against the
   proposed value and its window.
5. **Report and app:** one report part and, in the app, no new way in (see below).

Rules fixed by the owner for everything the tool shows (SPEC24, SPEC25, SPEC26), restated because
a proposal tempts every one of them: **no verdict** (a proposal is "a set-up within the limits the
tool knows of, from a screening model", never "the right set-up"); **ends, not ranges**, where a
result rests on the unfitted friction-against-speed law; **both estimates** where the tool has two;
**a limit of the model's own range marks, it does not block**; nothing reads as a validated result;
**no default stands for a mill value** (SPEC25 L20). Every number in this brief and in the
prototypes is a screening value on synthetic data; no plant data exist.

**How the recipe fits the app (the owner's standing requirement, README "Standing requirement").**
No third way in. The front screen keeps its two cards. "Check a set-up" gains **one choice at the
route question**: "Use my passes" (today) or "Propose passes for me (stock gauge to product
gauge)". The result page is the set-up result it is today; with a proposal it opens with one more
card, "The proposed passes" (what the tool proposes and what binds each choice), above the
per-pass tables, which then check the proposed passes. The state table is a view of the existing
"Along the coil" card (its first fold, "The recipe, state by state"), not a new card. The plant's
own values go in one fold "Your recipe values" on the set-up path; when entered, the recipe card
and the state table show them beside the proposal. The causes path keeps its three steps and its
pinned counts (31 / 44 / 223 questions, 29 ask-first, 14 groups, 139 group questions).

**Out of scope, and why** (said in the guide, the report and the app wherever the recipe appears):

- **The gauge of the strip head at thread speed and tail pinching or fold-over:** not buildable
  without plant data [TR judgement]: the foil roll-gap models stop at thread-speed friction
  (L-BITE-11), no pinching model for cold strip exists. They appear in the state table as fixed
  "no model" cells, never filled.
- **The span-reel-gap transient** (TR rank 7: tension build-up from zero, first wraps) and **the
  gauge loop with speed-dependent delay** (TR rank 8): each needs a new solver; planned later. They
  appear as "no model" cells with the reason "planned later".
- **Profile hand-over between passes** (P4R Part 7 rank 6): the per-pass states of the set-up check
  run independently (a process pool, SPEC24 A7); feeding pass k's exit profile into pass k+1 makes
  them sequential and turns a per-pass input (`width_model.roll_stack.entry_profile`, carried only
  to the pass under study, SPEC24 A7) into a route quantity. A brief of its own (O9).
- **A coolant or spray setting per state:** no model in the repository proposes one; the roll
  thermal model takes the spray header as entered in every state; the flatness loop (opt-in, the
  tool's own control law) gives steady zone levels only. The state table carries one "no model"
  cell per state and, where the flatness loop is entered, the steady zone levels in the run state.
- **The doubled pass** (SPEC24 decision 2) and **products outside the single-stand screen**
  (SPEC24 decision 8): the search stops at the gauge before doubling and says so.
- **A rate term of the flow stress** (SPEC25 O13) and **a friction-against-speed law for aluminium
  in kerosene**: none exists in the sources; the search's speed windows are per friction end.

## Where the cut was changed from the research, and why (measured, section 0)

- **A grid search, not the research's greedy search** (P4R 4.1). The greedy "largest reduction
  first" gives the fewest passes only when every limit is one-sided in the reduction. The
  roll-gap model's reported range (0.9 to 2.3 kN/mm below 20 µm, the set-up check's
  `model_domain` row) has a **lower** end: the greedy route leaves a light last pass of 6 to 7 %
  whose force is below 0.9 kN/mm, and the greedy search then stops short of the product gauge,
  while a four-pass route inside the range exists (section 0 item 3). A dynamic programme over a
  log gauge grid finds the fewest passes for any set of limits (and, among them, the route with
  the largest smallest margin); it costs about twice the greedy search's nominal solves.
- **The v1 enumerator is not reused for the enumeration** (P4R 4.5 proposed it): it enumerates
  every combination (4 passes on a 36-step grid: C(35, 3) = 6545 routes, 6 passes: 324 632) and
  its oracle contract is the v1 checked replay (`gauge_audit`, `declared_bounds_status`). Its grid
  builder `schedule_search.log_gauge_grid` (`schedule_search.py:71`, exact checkpoints) and its
  record fields (gauges, choices, status, reason) are reused.
- **What blocks a proposal is a stated tier, and the counts of the others are shown.** Entered mill
  limits and published product limits block; the roll-gap model's range and the herringbone onset
  band (a published rule whose source says it is for hard Al-Mg alloys) mark. On both worked
  examples this is the difference between 4 and 6 passes (section 0 item 3). Owner rule 7 and
  P4R open question 8 are applied, not reopened; O3 offers the alternative.
- **The proposal is checked by the set-up check itself** (one lean run of the proposed route,
  every pass as its own sub-state, as for an entered route). No engine run is made per candidate:
  the search uses nominal roll-gap solves only (about 40 to 80 ms each, section 0 item 6).
- **The state table is assembled, not computed again.** 68 of its 82 cells per pass are read from
  results the set-up check and its along-coil block already return; 6 need new code (no new
  physics), 8 are fixed "no model" cells (section 0 item 7).

## Packages

| # | Package | What a user gets | Depends on | Size (lines with tests and docs) |
|---|---|---|---|---|
| 1 | Contract check; public nominal-state helpers | The ten-minute check that SPEC24 to SPEC26 names are as built; `band_diagnosis.NominalPassStates` (one nominal roll-gap solve with the engine's model rule, cached, public), `band_diagnosis.bite_credibility`, `band_diagnosis.stand_mill_modulus_n_m`, `band_process.state_bite_view`, `band_process.nominal_heating`; identity tests against the engine | none | 350-450 |
| 2 | The pass search | Input `setup_check.recipe`; `physicroll/recipe_search.py`: rules (flow stress, friction, speed, tensions, reductions), tiers of limits, the grid search, per pass what binds each choice with its margin, the reduction headroom, the speed window per friction end, the count at other friction levels (opt-in), the plant's own route through the same evaluation; result block `setup_check.recipe.search` | 1 | 1000-1250 |
| 3 | Propose, then check | With `recipe.mode: 'propose'` the proposed route becomes the case's route and is checked by the set-up check (lean sub-states, the along-coil block on the last pass); identity of the search's values with the check's | 2, SPEC24 4-8, SPEC25 2-7 | 450-600 |
| 4 | The recipe record | `physicroll/recipe_record.py`: per pass one run row; per state of the coil the cells of section T, assembled from the set-up check and the along-coil block; the six new cells; the fixed "no model" cells; result block `setup_check.recipe.passes` and `.states` | 3 | 900-1150 |
| 5 | Verification against the plant's recipe | Input `setup_check.recipe.plant`; per run row and per cell the plant's value, the proposed value, the window and a status; in "check my passes" mode the same table against the computed expected values | 4 | 450-600 |
| 6 | Report: "Recipe" | One part in the set-up report: the proposed passes with what binds, the state table per pass (one table, states as columns on paper), the comparison, the out-of-scope list | 2-5 | 350-450 |
| 7 | App: "Propose passes for me" and the recipe views | The choice at the route question; the "Proposed passes" card; the state table as the first fold of "Along the coil"; the fold "Your recipe values"; desktop and phone screenshots | 1-6 | 650-850 |

Total about 4,150-5,350 lines. Then section T (the recipe table), section E (end) and section O
(open points).

---

## R. Rules every package satisfies

**SPEC24 section R, SPEC25 section R and SPEC26 section R hold in full, by reference** (R1 to R13,
L1 to L25, SPEC24 R.4 end-of-package steps, R.5 shared definitions), and so do the review rules of
SPEC24 A6 to A12, SPEC25 A3 (f) and SPEC26's: headline only among entered or published limits; no
share of a limit above 100 %; a state that failed, lost a row or has no link is never reported as
a clean result; two readings are never mixed; no internal code in user text. Additions:

- **R4 (amended):** this brief's tags are `[derived in SPEC27]` and `[D, SPEC27: analyst choice]`;
  `limitations.ANALYST_CHOICE_PATTERN` (`limitations.py:28`) already catches `[D,` (checked).
- **R5 (amended): kept only when entered.** `setup_check.recipe` is added to the validated
  `setup_check` only when the case enters it (the precedent of `tribology.speed_law`, SPEC25 A4 (e),
  and SPEC26 R5), so the `inputs` block of every committed result stays byte-identical. Without it
  `setup_check.recipe` is `bp.not_supplied('setup_check.recipe is null or absent')` in a result
  whose `setup_check` is supplied (one added key in the set-up, along-coil and forces demos; a
  `setup_check` that is itself not supplied is unchanged); every row, margin, headline, window and along-coil value
  is unchanged; no score, standing, rank or leader changes; the v1 HTML stays byte-identical.
  `docs/dev/gap-implementation/verify_additive.py` must report added keys only.
- **Acceptance of a package** (every package has the same four blocks after its design: *Reuse
  and new*, *Acceptance: tests*, *Documentation*, *Hand back*): its tests pass in the time stated
  (`python3.12 -m pytest tests/<its modules>`, never the whole suite during a package), the
  committed artifacts are unchanged but for the keys the package adds (`verify_additive.py`), the
  register check passes (R7), SPEC24 R.4's end-of-package steps hold, and the hand back is written.
  A number the hand back cannot reproduce from section 0 is reported, never adjusted to fit.
- **R6:** nothing of the recipe feeds the tally, a hypothesis or an evidence item; the search never
  changes an entered value of the case (it writes a new route into the effective case of a
  `propose` run only, package 3).
- **R7:** register rows in a new area table **"2.15 Recipe"** of `docs/limitations.md`, ids
  `L-RECIPE-01...` (the id pattern `limitations.REGISTER_ID`, `limitations.py:286`, accepts them);
  existing rows amended where named (L-SET-01, L-COIL-RUN-02, L-LIM-02, L-FRIC-01).
- **R9:** gap-study rows appended to section 11 of `docs/simulation-coverage-gaps.md` (P4R Part 7
  ranks 1 and 3 `BUILT`; rank 6 and TR ranks 7, 8 listed as not built with the reasons).
- **R10:** guide section 3.14 gains **3.14.y "A recipe: proposed and checked"** (package 2 creates
  it, later packages extend it); inputs in 5 / 5.3, report in 12, verification in 13, limitations
  in 14, sources in 15.
- **L26 A proposal is checked by the same check as an entered set-up.** The proposed route goes
  through `setup_check.section` like any route; nothing the search computes replaces a row of the
  check. Where the search and the check compute the same quantity for the same pass (force, motor
  power, strip exit temperature, reel forces, model), a test compares them (L9) with the tolerance
  measured in section 0 item 5 (L13).
- **L27 A proposed value names what bound it.** Every proposed value (a gauge, a reduction, a
  speed, a tension) carries `binds`: the limit that ends it (with its origin: entered, published,
  the tool's rule, the model) and the margin, or "no entered or published limit up to <the end of
  the search range>", or "the rule you set" with the rule. A bare proposed number is a test
  failure.
- **L28 Blocking and marking are stated tiers.** Only entered mill limits and published product
  limits block a proposal by default; the roll-gap model's range and the tool's screening rules
  mark. The user may make a marking tier block (`recipe.blocking`); the result always shows the
  pass count under each tier set the search ran, so a reader sees what each choice costs.
- **L29 A plant value is compared, never corrected.** Verification shows the plant's value, the
  proposed value, the window and a status. It never replaces the plant's value, never calls it
  wrong, and never says "use the proposal". A plant value outside a window reads "outside the
  window the tool computes from <limit>"; one with no window reads "no window: compared with the
  proposed value only".
- **L30 No cell is filled from a neighbour.** A cell has exactly one source (a result path or a
  new helper named in section T); a "no model" cell stays "no model" whatever else is entered; the
  cells the research judged not buildable (head gauge at thread speed, tail pinching) are fixed
  "no model" cells, tested by id.

---

## 0. What the planner measured and found (read before any package)

Machine: 4 cores, Python 3.12, **with a long unrelated batch using all four cores throughout**:
times are CPU seconds of the measuring process (`time.process_time`), wall seconds beside where
they matter. One nominal solve costs 66 ms (sheet model, S1) and 37 to 41 ms (foil model, F1, F2)
of CPU here against 71 ms and 27 to 28 ms measured unloaded by the research (P4R `p12`): scale
the CPU figures below by 0.7 to 1 for an unloaded machine [computed, `t01_solve_cost.py`].
Prototypes: `docs/dev/gap-implementation/prototypes/recipe/` (outputs beside each script).

1. **The contract as built** (read, not run). The names this brief uses, with their lines at
   `221bd04`: `band_diagnosis.diagnose(case, *, path='diagnosis', lean=False, setup_forces=False,
   heat_share_anchor=None)` (`band_diagnosis.py:3851`); `validate_case` (`:398`); `_BiteCache`
   (`:868`) with `state(bite_pass, model)` (`:933`: one nominal solve, cached, no sensitivities;
   with `model` 'auto' it solves the **sheet model only**, no fallback) and `get` (`:1015`, the
   derived bite with the 'auto' fallback); `_stand` (`:825`); `FOIL_LOAD_RANGE_N_M` (`:2738`);
   `_bite_credibility` (`:3671`). `band_process.bite_pass` (`band_process.py:575`),
   `offset_friction_law` (`:1398`), `heating_row` (`:1285`), `friction_from_force` (`:2619`),
   `route_back_out` (`:2784`). `mill_limits.pass_quantities` (`mill_limits.py:449`),
   `pass_checks` (`:508`), `power_balance` (`:483`), `curve_power` (`:396`).
   `band_products.check_thermal` (`band_products.py:7633`), `THERMAL_COLLECTOR_PRODUCTS`
   (`:7187`), `COIL_OUT_FINAL_LIMIT` (80 °C, `:2631`). `band_signatures.
   HERRINGBONE_ELEVATED_REDUCTION` (0.40). `bite_tribology.schedule_flow_stress`
   (`bite_tribology.py:1731`). `schedule_search.log_gauge_grid` (`schedule_search.py:71`),
   `search_schedules` (`:141`). `setup_check.KEYS` (`setup_check.py:70`), `validate` (`:174`),
   `route` (`:280`), `margin_of` (`:367`), `judge` (`:393`), `model_range` (`:789`),
   `sub_case` (`:2523`), `run_jobs` (`:2600`), `per_pass_states` (`:2654`), `limit_origin`
   (`:3152`), `section` (`:3585`), `along_coil_block` (`:3722`). `setup_sensitivity.
   friction_ends` (`setup_sensitivity.py:447`), `law_context` (`:482`), `end_job` (`:566`).
   `coil_course.timeline` (`coil_course.py:349`), `section` (`:516`); `coil_states.PassStates`
   (`coil_states.py:467`), `pass_ends` (`:780`), `pass_states` (`:787`), `speed_grid` (`:429`);
   `reel_budget.pass_reels` (`reel_budget.py:881`), `main_drive` (`:790`), `gauge_error`
   (`:638`); `coil_crown.pass_crown` (`coil_crown.py:577`); `coil_tail.pass_tail`
   (`coil_tail.py:295`). `band_report.ac_takeaways` (`band_report.py:5337`),
   `_setup_path_report` (`:8111`). `band_plain.WAYS_IN` (`band_plain.py:9128`), `SETUP_STEPS`
   (`:9137`), `SETUP_EXAMPLES` (`:9138`), `setup_view` (`:9537`), `along_coil_view` (`:10402`).

2. **Private names the research prototype relied on, and what replaces them.** `p06_pass_count.py`
   and `p06b_v1_search_adapter.py` (through `p4bite.Mill`) used `band_diagnosis._BiteCache`,
   `band_diagnosis._stand` and `band_diagnosis.BitePass` (a re-export of `chatter.BitePass`), and
   formed the strip exit temperature by hand. The as-built engine itself reaches the same private
   names from other modules: `coil_states.py:496` and `:500`, `setup_check.py:3118`,
   `band_survey.py:475-476` and `:761` use `_BiteCache` and `_stand`; `coil_states` also uses
   `setup_check._modulus`, `_stack_levels`, `_kiss_of`, `_estimate_names`, `_g` and
   `setup_sensitivity._BY_NAME`. This brief's prototypes reach the private names in ONE place
   (`rc_common.py`, `PRIVATE_NAMES`); package 1 gives them public names and the new modules use
   only those (the existing modules are not changed: R5). Two things the research found are
   **no longer true** of the code: (a) P4R appendix item 1 (motor power stepping up by half where
   the forward slip crosses 0.5) is fixed: `mill_limits.pass_quantities` uses the roll gap's own
   slip at any value (`mill_limits.py` docstring, "power is continuous in the reduction"), so the
   search may read the mill-limit power directly; (b) the research's temperature rule was 90 °C
   (recipe rule 1, P4R 4.1 C5); the engine compares every pass of a collector-foil product with
   the published **80 °C** for a coil leaving the final pass (`band_thermal.thermal_check` through
   `band_products.check_thermal`), and the search uses that published limit (section 0 item 9 (a)).

3. **The pass search on the two worked examples** [computed, `r01_pass_search.py`, `.out`,
   `.json`]. Rules as package 2 (stock 260 µm, product 18 µm; flow stress linear in ln(exit gauge)
   through the route's entered values; friction 0.03 on every pass; the speed of the route pass
   with the nearest exit gauge; tensions 0.20 and 0.23 of the flow stress, moved into the entered
   reel range; at most 0.60 and at least 0.02 reduction; grid 36 log steps). Tiers: **E** entered
   mill limits, **P** the published coil limit (80 °C) for collector foil, **M** the roll-gap
   model's reported range, **H** the herringbone onset band (0.40).

   *Battery-foil worked example* (`band_diagnosis_battery_foil.json`: no mill data sheet entered,
   so tier E is empty and every mill-limit cell reads "needs this input"):

   | blocking | fewest passes | the grid route (largest smallest margin) [µm] | the proposal (default split) [µm] | marks outside the proposal | smallest margin of the proposal |
   |---|---|---|---|---|---|
   | E+P (default) | 4 | 260 → 106.8 → 50.9 → 28.1 → 18 (margin 0.361) | equal reductions, 48.7 % each: 260 → 133.4 → 68.4 → 35.1 → 18 | 4 (herringbone band, every pass) | 0.119 (coil limit, pass 4) |
   | E+P+M | 4 | 260 → 106.8 → 54.8 → 30.3 → 18 (0.295) | the same equal reductions (inside the model's range) | 4 | 0.119 |
   | E+P+M+H | 6 | 260 → 166.6 → 106.8 → 68.4 → 43.8 → 28.1 → 18 | the same (equal reductions, 35.9 % each) | 0 | 0.102 |

   Per proposed pass (default): models sheet, sheet, foil, foil; force 858, 921, 1291, 2389 kN
   (0.72, 0.77, 1.08, 1.99 kN/mm); motor power 248, 180, 152, 83 kW; strip exit 55.2, 59.4, 65.6,
   75.3 °C against the published 80 °C (24.8, 20.6, 14.4, 4.7 K of room). Passes 3 and 4 equal
   the research's balanced route (P4R 4.2: 1291 and 2389 kN, 65.6 and 75.3 °C); passes 1 and 2
   differ (research 1017 and 977 kN) because the research held the tensions at the mill-data
   reel maxima, which this example does not enter. Reduction headroom from
   each entry gauge: 60 % (the reduction rule), 60 % (the rule), 58.8 % (the coil limit), 52.4 %
   (the coil limit). Speed windows: with friction held no entered or published limit up to the
   40 m/s end of the search range on any pass (no mill data sheet: the windows read "needs the
   mill limits"); at the placeholder law the sheet model refuses above 22.2 m/s on pass 1 and
   25.7 m/s on pass 2 ("no unique interior neutral point": the placeholder friction falls to its
   floor and the roll skids, a model limit), pass 3 is above the 80 °C coil limit below 2 m/s and
   pass 4 has no state below 3 m/s (friction rises as the speed falls).

   *Mill-data scenario* (`band_diagnosis_mill_data.json`, the mill data sheet entered):

   | blocking | fewest passes | the grid route [µm] (smallest margin) | the proposal (default split) | marks outside the proposal | smallest margin of the proposal |
   |---|---|---|---|---|---|
   | E+P (default) | 4 | 260 → 154.7 → 68.4 → 32.6 → 18 (0.245, the entered rewind maximum once the exit tension sits on the minimum; as built, amendment A1) | equal reductions: 260 → 133.4 → 68.4 → 35.1 → 18 | 4 (herringbone band) | 0.141 (coil limit, pass 4) |
   | E+P+M | 4 | 260 → 154.7 → 68.4 → 32.6 → 18 (0.245; as built, A1; the prototype had 260 → 115.0 → 59.0 → 35.1 → 18, 0.141, not traced separately) | the same | 4 | 0.141 |
   | E+P+M+H | 6, **not found on the 36-step grid**, found on 72 steps | 260 → 166.6 → 102.9 → 71.0 → 45.5 → 29.2 → 18 (0.044, the herringbone band at 38.25 %; as built, A1) | the grid route (the equal split's last pass, 28.1 → 18 µm, is below the model range's 0.9 kN/mm) | 0 | 0.044 |

   Per proposed pass (default): models sheet, sheet, foil, foil; force 1017, 977, 1256, 1557 kN
   (0.85, 0.81, 1.05, 1.30 kN/mm) against the entered 5.97 MN; motor power 263, 186, 149, 71 kW
   against the 650 kW curve; strip exit 55.8, 59.8, 65.5, 74.4 °C (24.2, 20.2, 14.5, 5.6 K of
   room to 80 °C). **Tensions, what moved them:** passes 1 and 2 onto the entered reel maxima
   (entry 14.0 and 27.2 MPa, exit 15.5 and 30.3 MPa, 0.09 to 0.19 of the flow stress, against the
   rule's 0.20 and 0.23); passes 3 and 4 exit tension onto the rewind's entered minimum of 1875 N
   (44.5 and **86.8 MPa, 0.48 of the flow stress** on the last pass, against the rule's 41.4 MPa).
   Passes 1 and 2 equal P4R 4.2's balanced route (1017 and 977 kN, 55.8 and 59.8 °C); passes 3
   and 4 differ from it (1291 and 2389 kN there) only through the rewind minimum, which the
   research reported and did not apply. Speed windows with friction held: pass 1 up to 23.5 m/s
   (the entered power curve), passes 2 to 4 up to 27.3, 30.1 and 35.9 m/s exit speed (the entered
   25 m/s roll surface speed, reached at a higher exit speed through the forward slip); at the
   placeholder law pass 1 up to 25.0 m/s (roll speed), pass 3 from 2 m/s and pass 4 from 8 m/s
   (below them the strip exit temperature is above 80 °C: the law's friction rises as the speed
   falls) up to 26.3 and 25.8 m/s. **The windows say nothing about plant speeds** (490 to
   700 m/min on one foil mill, PK-S16 FT): no quality limit on speed is modelled (O1).

   *With a mandatory transfer gauge of 50 µm* (the plant's foil-mill input, P4R open question 9):
   4 passes, equal reductions per segment, 260 → 114.0 → 50 → 30 → 18 µm (56.1, 56.1, 40.0,
   40.0 %): the plant's two foil passes from 50 µm and the research's p06b split (P4R 4.5); 2
   marks (the herringbone band on the two sheet passes); the last pass's force 1.00 kN/mm, 4.2 %
   inside the model's lower end; with every tier blocking 7 passes (found on 72 steps).
   *To 12 µm* (the scenario's ALT2 product gauge): 4 passes, the grid route 260 → 110.6 → 47.1 →
   21.8 → 12 µm (the equal split's last pass, 25.9 → 12 µm, is above the 80 °C coil limit), smallest
   margin 0.059; P4R 4.2 found 5 with its greedy search and the model's upper end blocking.
   On that route the rewind minimum puts the last pass's exit tension at 130 MPa,
   **0.70 of the flow stress** (1875 N on 12 µm × 1.2 m): the reel-range rule (O4) gives a value no
   plant table supports, and the run row must say so. With every tier blocking no route was found
   even on 72 steps.

   *Grid refinement* (L4; blocking E+P): the count is 4 at 24, 36 and 48 steps; the grid route's
   smallest margin is 0.206, 0.245 (as built, A1) and 0.222 (the optimum lies between grid gauges); the default
   proposal (equal reductions) does not depend on the grid. *Friction level* (P4R 4.4, opt-in):
   at 0.02, 3 passes (260 → 106.8 → 43.8 → 18 µm) with E+P blocking, and **none found even on
   72 steps** with the model's range blocking too (at the lower friction every foil pass into
   18 µm that keeps the coil limit has a force below 0.9 kN/mm); at 0.04, 4 passes (260 → 115.0 →
   54.8 → 30.3 → 18 µm) under both. The count therefore rests on the friction level as P4R 4.4
   found (3 to 4 here), and making the model's range block can remove every route: one more
   reason for owner rule 7's default (O3). *The tension rule kept below the reel minimum* (`reel_range:
   'report_minimum'`): the count stays 4 (grid route 260 → 115.0 →
   54.8 → 30.3 → 18 µm); the foil passes then read "below the entered rewind minimum" as the
   plant's own F1 and F2 do (L-LIM-02).

   *Greedy against grid* (the research's method on the same rules): the greedy route reaches
   18 µm in 4 passes with E+P blocking (260 → 104 → 41.6 → 19.4 → 18 µm on the battery-foil
   example; 41.6 → 19.1 µm on the mill-data scenario, ended by the coil limit) but **stops** with
   M blocking: its last pass of 6 to 7 % has a force below the 0.9 kN/mm lower end of the
   model's range, while the grid search finds 4 passes inside the range. P4R 4.4's table, which
   enforced only the upper end (2.3 kN/mm), therefore understates what tier M does at the low end.

4. **Cost of the search** [computed, `r01_pass_search.out`]. Grid 36 steps (37 gauges): 761
   candidate passes tried, **553 nominal solves and 47.6 s CPU** on the battery-foil example,
   **557 and 49.8 s** on the mill-data scenario, for the first tier set; the other tier sets
   reuse every solve (0 new) unless the grid has to be refined. Per-pass details of the proposal
   (headroom by a 30-point scan and 12 bisections; the speed window at 17 speeds plus 10
   bisections at each of two friction ends): 216 to 226 more solves, about 15 s. Refining: 24
   steps 247 solves, 48 steps 993, the 72-step retry 1649 solves and 166 s (it ran only for
   every tier blocking). A friction level is one more search (376 to 577 solves). The greedy
   search of the research costs 30 to 90 solves for the count alone (it cannot handle the
   two-sided range, item 3). A full lean set-up state costs 9 to 13 s at the planner's machine
   speed and 10 to 19 s here (SPEC24 A3, A7): the default search (one tier set plus details) is
   about five lean states' worth, made **once**; the check of the proposal is the cost of one
   set-up check of an entered route (item 5). No engine run is made per candidate.

5. **Propose, then check** [computed, `r02_verify_route.py`, `.out`, `.json`]: the mill-data
   proposal written as a route of the set-up demo case and run once through
   `diagnose(path='setup', lean=True)` with every pass as its own sub-state (two workers).
   Main process 20.9 s CPU, 52.4 s wall (the four sub-states in two spawned
   workers, under the load). **Identity:** on all four proposed passes the search's roll force
   and motor power equal the set-up check's `mill_force` and `mill_power` values exactly
   (relative difference 0.0: the same nominal solve and the same `pass_quantities` arithmetic),
   the model is the check's on every pass (sheet, sheet, foil, foil; every `model_range`
   inside), and the strip exit temperature of `nominal_heating`'s power balance differs from the
   engine's pass heating by 7.0e-5 and 8.4e-5 K on the sheet passes and by 4e-11 and 3e-9 K on
   the foil passes. **What the check adds** that the search does not weigh: the chatter rows of
   P1 and P2 read outside for every estimate (critical speed 0.81 and 2.05 m/s against 9.5 and
   10.5 m/s: a computed limit, as on the plant route's S1 to S3 in the set-up demo); the
   herringbone rows outside on all four (a published rule in the check, a mark in the search:
   item 9 (b)); roll contact outside the strip on P3 and P4 (computed); and **the thickness
   budget of the last pass outside the ±3 % tolerance for every estimate, 7.58 % of the gauge
   with the gap open and 4.96 % with the rolls touching** (the plant route's F2: 6.64 % and
   3.76 %, SPEC24 A8), which the check names as the closest margin. The thickness tolerance is a
   published product limit the search does not evaluate: the budget needs the derived bite's
   force derivatives for the whole chain of passes (O14).

6. **What a nominal solve costs** [computed, `t01_solve_cost.py`]: median CPU 66.2 ms (sheet
   model, 260 → 135 µm), 40.7 ms (foil model, 50 → 30 µm), 36.8 ms (foil model, 30 → 18 µm) under
   the present load; the research measured 71, 27 and 28 ms unloaded.

7. **The state table from what the set-up check already returns** [computed,
   `s01_state_table.py`, `s01_state_table_demo.out`, `_live.out`, `_demo_F2.md`, `_live_F1.md`]. Assembled for the
   along-coil demo's F2 (the battery-foil worked example, from the committed result, no engine run)
   and for the mill-data scenario's case pass F1 (50 → 30 µm at 13 m/s, the research's P4R 5.2
   case) run live once with the demo's along-coil inputs (`per_pass: 'case_pass_only'`, sensitivity
   off: 36.0 s CPU of the main process, 62.9 s wall). Both give **82 cells per pass: 68 read from
   existing result paths, 6 need new code, 8 are "no model"**; by user status 71 computed, 4
   "needs this input", 7 "no model". The exact rows are section T. Readings:
   (a) at thread speed the placeholder end is refused on both passes (F2 at 0.3, 1 and 2 m/s, F1
   at 0.3 and 1.3 m/s: "the friction reaches the shear strength", L-BITE-11), so every
   thread-speed cell has one end only and the crown at that end is not formed; the ramp's largest
   computed force is 5.38 MN on F2 (4 m/s) and 2.98 MN on F1 (2.6 m/s) at the placeholder end
   against 1.84 and 1.15 MN with friction held (the mill's 5.97 MN entered);
   (b) the bending for a flat strip moves by 47.5 kN per chock on F2 and 70.9 kN on F1 between
   reaching the run speed and the hot roll (cold start); on F2 its closest approach to the
   +400 kN end is at the cold start (45.6 kN of room), on F1 the room is 203 kN;
   (c) the slow-down trigger is 2.47 mm above the core on F2 (82 wraps) and 6.23 mm on F1 (125 wraps);
   (d) the reels give the rewind's tension error without inertia compensation while speeding up
   from the bare core as 1.11 kN on F2, above its set tension of 907 N ("the strip would go
   slack", computed by the tool), and 1.10 kN on F1, 77 % of its 1.44 kN;
   (e) the tail leaves the ±3 % tolerance between 10 % and 25 % of the entry tension on F2 (gap
   open; with the rolls touching it stays within), between 25 % and 50 % on F1 (both responses);
   (f) the run rows come from the set-up check's own rows of the pass; on the along-coil demo the
   exit tension (907 N) is below the entered rewind minimum (1.88 kN), which is why the search
   moves foil-pass exit tensions onto that minimum (item 9 (c)).

8. **The verification mechanics** [computed, `s01_state_table.py`, synthetic plant values, NOT a
   mill's]: eight plant cells against the F2 table: two have a window from an entered limit and
   lie inside it (bending at threading 300 kN per chock inside the bender range of -250 to
   +400 kN; rewind force 1.90 kN at the run inside the entered range of 1.88 to 2.49 kN, where
   the demo's own 907 N lies below it); six have none and read "no window: compared with the
   proposed value only" (thread speed 0.25 against 0.3 m/s; speed-up rate 0.4 against 0.5 m/s²;
   run speed 10 against 10 m/s; screw move at threading -0.4 mm against 0 with friction held and
   no value at the placeholder end, which refuses the pass there; trigger radius 153 against
   152.5 mm; heel 5 against 10 wraps). A window needs a limit: most state set-points have none
   entered today, so the first value of verification is the side-by-side table, the second the
   windows where limits exist.

9. **Contradictions and gaps found** (each also in section O):
   (a) **The set-up check has no coil-temperature row for the battery-foil product.**
   `battery_collector_foil`'s catalogue records (`band_products.REJECT_LIMITS`) carry no
   `softening_in_coil` class, so the per-pass table of the set-up demo has no strip-temperature row
   for it, while `thermal_check.strip_exit_temperatures` compares every pass with the published
   80 °C (`published_high` 80.0 for S1 to F2 in `setup-check-demo.result.json`). The search must
   use one rule: it uses the engine's per-pass comparison (published), and the recipe's run row
   shows it; package 4 says that the table has no row for it (O6).
   (b) **Two published rules of the set-up check are screens, not product limits.** The
   `model_domain` and `herringbone` classes have `limit_from: 'published_rule'`
   (`reject_register.py:394`, `:300`), so `setup_check.limit_origin` (`setup_check.py:3152`) makes
   them "published" and both can be named as the headline; the model range is owner rule 7's "a
   model limit marks" and the herringbone band's source says the bands are for hard Al-Mg alloys
   (the row's own `limit_source` note). This brief does not change the set-up check (R5); the
   search treats both as marking tiers by default (L28) and says so; O3.
   (c) **The mill-data limit record's rewind range (1875 to 2485 N) is narrow for foil**: moved
   into it, the foil passes' exit tensions rise from the rule's 41 to 86.8 MPa at 18 µm (0.48 of
   the flow stress, above the plant band of about 0.18 to 0.44 of the strength, P4L 1.3 [PK-S16 FT,
   derived there]); kept at the rule, every foil pass is below the entered minimum (as the
   demo's own route is: L-LIM-02). To 12 µm the same rule gives 130 MPa, 0.70 of the flow stress.
   Default: move the tension into the entered range and say when that put it outside the
   published band (O4). P4R open question 4 asks whether that minimum is real.
   (d) **P4R 4.2's 12 µm count does not hold under this brief's search.** The research found 5
   passes to 12 µm, the last three decided by the model's upper end (greedy, 90 °C). Here the grid
   search finds 4 with the model's range marking and also with it blocking (260 → 110.6 → 47.1 →
   21.8 → 12 µm is inside the range, smallest margin 0.048, with 80 °C), and this prototype's
   greedy search reaches 12 µm in 4 passes with E+P blocking. Which of the research's differences
   made its fifth pass (90 °C, the upper end blocking, the greedy split) was not isolated. At
   18 µm both give 4 (the research's count and its balanced split are reproduced, item 3).
   (e) P4R 5.3's 58.9 km F2 coil and the scenario's coil sizes still disagree (SPEC25 O11): the
   recipe takes the timeline's coil, as SPEC25 did.

---

## Amendments (as built)

**A1 (package 2, mill-data scenario).** Four numbers of section 0 item 3 and of the package 2
worked example were the prototype's and are replaced by the module's, after both were run side by
side. Two causes, both the prototype's: (a) it took **both** ends of a reel range out of the
margins once a tension was moved onto one end, where rule 2.2 takes out only the end the tension
was moved onto; with the exit tension on the rewind minimum the rewind maximum still counts, and
its margin (0.2455, the width of the entered reel range) caps the 36-step grid route; (b) it formed
the model-range margin as `min(hi - f, f - lo) / hi`, where the module uses the set-up check's
`margin_of` (L-SET-02). The proposals, their forces, temperatures and the 0.141 are unchanged; on
24 and 48 steps and with `reel_range: 'report_minimum'` the module reproduces this brief's
numbers exactly.

**A2 (package 3, a doubled last pass).** The scope statement "the search stops at the gauge
before doubling and says so" holds over the package texts, which did not carry it. As built: when
`reject_register.last_pass_doubled` is 'yes' the search ends at the entry gauge of the doubled
last pass of the route (the pass the set-up check names and does not check); the block carries
`doubled_pass` (`DOUBLED_PASS_NOT_PROPOSED`) and a sentence; the doubled route row is appended
after the proposed passes so the check keeps every proposed pass. With no route ending with the
doubled pass the block reads `NOT_PROPOSED_NEEDS_INPUT` (key `schedule`); the catalogue's
published final-pass entry span is quoted and never used (L20). An entered `final_thickness_m`
of a doubled product is the product gauge and must equal the exit of the doubled pass. This
amends 2.1 (`final_thickness_m`), 2.2 ("propose needs stock and final, or a route"), the
`RECIPE_PROPOSED` sentence, and package 7's "Product gauge" prefilled from the catalogue, which
needs the same rule. Where the last pass is not known to be doubled nothing changes.

**A3 (package 4, the recipe record).** As built the state table has **86 cells per pass, not
82**: the run state is the 15 run rows of T.1 plus the crown at the end of the run and the warm
cell (17 cells, where the prototype's run state had 13). By origin 72 are read from existing
results, 6 are new, 8 are "no model"; by status on the demo F2 75 computed, 3 need an input, 8 no
model (76 / 2 / 8 with `stop_time_s` entered). Every "82", "68" and "71 / 4 / 7" in this brief is
superseded by these. "Wraps before tension" reads NO_MODEL (plant practice; no input of the tool
takes it; the plant's own value goes with `recipe.plant`, package 5), not "needs this input". Two
input keys were added to `setup_check.recipe`: `roll_starts` (`'as_entered'` default, or
`'both'`) and `stop_time_s` (null, or 0 < t <= 120). A status NOT_COMPUTED exists for a cell whose
source block failed or was not formed. The second roll start costs about 62 s wall on the demo,
not about 27 s. The draw-in cell at the placeholder end is computed from that end's own friction
and says where the roll gap itself is refused at thread speed.

**A4 (package 5, the plant's recipe).** As built: `setup_check.recipe.plant` is null or
`{route: null | "entered", cells: [{pass, state, quantity_id, value, unit, provenance}],
provenance}`; a cell with several parts takes the part in `quantity_id` (for example
`exit_tension.reel_force_n`); `unit` must be the cell's SI unit and a different unit is refused
naming both. `plant` and `comparison_status` on a run row or cell are lists, one entry per value
that reaches it. Statuses: `INSIDE_WINDOW`, `OUTSIDE_WINDOW`,
`NO_WINDOW_COMPARED_WITH_THE_PROPOSAL`, `NOT_COMPARED_NO_MODEL` and `NOT_COMPARED_NO_VALUE`; the
last is wider than "every end refused" and also covers a needed input, a cell not computed, a
pass with no state table and a pass not matched. In a propose run a pass of the plant's route
left over after matching by nearest exit gauge gets its own row against the search's tiers. In
"check my passes" mode the expected force, power and temperature of a pass are not compared with
the route itself (they are computed from it); an entered cell value is. A computed limit (the
draft drawn in, the reduction headroom, the speed windows per friction end) is not used as a
window. Where the package text says "the mill-data scenario" the scenario with a set-up check and
the same route and limits is the along-coil scenario.

**A5 (package 6, the report and the demo).** The state table of the report is not the sparse
matrix of every quantity against every state. As built it is (a) "The recipe at a glance": the ten
states as columns and one row per family of settings that recur across states (strip speed, rate
of speed change, screw move, roll force, entry and exit tension as reel forces, unwind and rewind
reel motor torque, bending for a flat strip on a cold, a hot and a warm roll, main-drive power,
strip exit temperature, coolant and spray), and (b) one collapsible list per state with every
cell of that state, at every width; on a narrow screen each family is a card. The families are
data in `recipe_record` (`FAMILIES`, `CELL_FAMILY`, `FAMILY_PART`, `cell_family`), for the app to
reuse. A state a family does not belong to reads "not applicable"; a blank cell means the record
gives no value of it there. The record also carries `statement` and `out_of_scope`. Outside the
recipe: where the forward slip of the pass under study is above 0.4, `process.friction_speed_curve`
now reads `NOT_ASSESSABLE` with the slip and the range (it read FAILED); the proposed last pass
of the demo (35.1 to 18 µm, slip 0.432) is such a pass. The demo is `scenarios/
band_diagnosis_recipe.json` (the along-coil case with `recipe` in propose mode and eight synthetic
plant cells); room to the 80 °C coil limit on its pass 4 is 5.85 K (4.7 K on the battery-foil
example without mill data, 5.6 K on the mill-data scenario). The demo joins `DIAGNOSIS_ARTIFACTS`
of `tests/test_band_plain.py` with package 7, whose views name proposed passes in plain words.

**A6 (package 7, the app).** As built: the new questions are a table of their own,
`band_plain.RECIPE_QUESTIONS`, sent to the page as `meta.recipe_questions` and merged into the
page's question map at load; they are not in `QUESTIONS`, so the pinned counts of the
cause-finding path (31 / 44 / 223 questions, 29 ask-first, 14 groups, 139 group questions) and
the length of `meta.questions` are unchanged, and on the cause-finding path a recipe answer
leaves the case unchanged. "Where the passes come from" has two choices and no "Don't know" chip
(no answer means "Use my passes"). The product gauge is filled in from the catalogue with origin
'product'; for a product whose last pass is rolled doubled it is the exit gauge of the doubled
pass of the entered route, and the page asks for that route (A2). In "The recipe, state by
state" the wide table shows the first friction end of a cell and counts the others ("+1", all in
the tooltip); the narrow layout shows every end. In the views a proposed pass is named by its
gauges ("35.1 → 18 µm (proposed)") and an entered pass by its gauges with "your"; neither by a
code. The waiting estimate adds `RECIPE_ADDED_S = {'quick': 68, 'detailed': 120}` seconds to a
set-up check until a run of this kind has been timed on the computer (measured once on the
worked example with four cores; the detailed figure overlapped a test run and may read high;
register row L-APP-15). The line numbers of this package's "Reuse" list no longer match
`band_plain.py`; the names hold.

## Prototypes (planner's; copy, do not import; where they differ from this text, this text holds)

All under `docs/dev/gap-implementation/prototypes/recipe/`. Run from that folder with
`PYTHONPATH=/home/user/PhysicRollModel:. PYTHONDONTWRITEBYTECODE=1 python3.12 -B <script>`.
Outputs beside each script.

| path | what it is | packages |
|---|---|---|
| `rc_common.py` | shared helpers; the ONE place private engine names are touched (`PRIVATE_NAMES`): the nominal state with the engine's model rule, a bite view for the offset friction law, the strip exit temperature by the power balance | 1, 2 |
| `r01_pass_search.py`, `.out`, `.json`; `r01_first_version_lexicographic.out` (the first version's split by marks then margin, kept for section 0 item 3 and 2.3) | the pass search on the battery-foil example and the mill-data scenario (with a 50 µm transfer gauge, to 12 µm, the reel minimum reported only): rules, tiers, greedy against grid, per-pass binds, headroom, speed windows per friction end, friction levels, grid refinement, the scenario's own route through the same evaluation | 1, 2, 5 |
| `r02_verify_route.py`, `.out`, `.json` | the mill-data proposal run once through the set-up check (lean, every pass): identity of force, power and strip exit temperature; every row of the check per proposed pass | 3 |
| `s01_state_table.py`, `s01_state_table_demo.out`, `_live.out`, `_demo_F2.md`, `_live_F1.md`, `_demo.json`, `_live.json`, `s01_live_F1.result.json` (the live run's slimmed result, reused on a second call) | the state table, thread to heel, assembled from the set-up check and the along-coil block: F2 of the committed along-coil demo, F1 of the mill-data scenario run live; the verification mechanics on synthetic plant values | 4, 5 |
| `t01_solve_cost.py`, `.out`, `.json` | CPU of one nominal solve under the present load | all (run times) |

---

## Package 1 — Contract check; public nominal-state helpers

Header: additive (new public names only; no existing behaviour changes; no artifact changes).

### 1.0 Contract check (first; ten minutes; report in the hand-back)
Open the code and confirm every name of section 0 item 1 with its signature; for each that
differs, write the as-built name at the top of the hand-back and use it in every later package.
If `diagnose(..., path='setup', lean=True)`, `setup_check.along_coil_block` or
`coil_states.PassStates.solve` is missing, stop and report.

### 1.1 Reuse and new: the public helpers (reuse first; nothing existing is renamed or changed)

| new name | file | what it is | reuses |
|---|---|---|---|
| `NominalPassStates(case)` | `band_diagnosis.py` | `.state(src, model=None)`: ONE nominal roll-gap solve of a pass (`src` keys of `band_process.bite_pass`), cached; `model` None applies the engine's rule of `model_options.bite_model`: 'auto' = the sheet model where it accepts the pass, else the experimental foil model; 'auto_half_space' = the sheet model, else the half-space model; a named model alone. Raises `ValueError` with every model's reason. `.solves` (count), `.model_rule` (the plain rule). | `_BiteCache.state` (`band_diagnosis.py:933`), `band_process.bite_pass` (`band_process.py:575`) |
| `bite_credibility(flags, force_per_width_n_m)` | `band_diagnosis.py` | public name of `_bite_credibility` (`:3671`): `(mark, ratio)` | as is (one line) |
| `stand_mill_modulus_n_m(case)` | `band_diagnosis.py` | `_stand(case).mill_modulus_n_m` | `_stand` (`:825`) |
| `state_bite_view(state)` | `band_process.py` | the object `offset_friction_law` reads (`flags` with the model's flag added, `forward_slip_fraction`, `contact_radius_ratio`, `separating_force_n`, `contact_length_m`, `source`) from a nominal state | the attributes `setup_sensitivity._BiteView` reads (`setup_sensitivity.py`, class above `law_context`) |
| `nominal_heating(case, src, state)` | `band_process.py` | the pass heating of a nominal state: friction power = roll power from `mill_limits.pass_quantities` + net tension power - plastic power (the identity `mill_limits.power_balance` checks), then `bite_tribology.pass_heating` with the entered strip heat share; returns the heating row's keys | `pass_quantities` (`mill_limits.py:449`), `pass_heating`, `power_balance` (`:483`) |

**Why `NominalPassStates` and not `_BiteCache` with 'auto':** `_BiteCache.state(q, 'auto')` solves
the sheet model only (no fallback, section 0 item 1); the derived bite (`get`) falls back. A
search that called `state` with 'auto' would reject every foil pass. The rule is stated in ONE
place and tested against the model the set-up check derived for the same pass (L9; package 3
tests the route).

**`nominal_heating` against the engine's `heating_row`:** the engine forms the friction power from
the bite's slip dissipation (`friction_power_per_width`, `band_process.py:1140`), the helper from
the power balance; they agree within the power-balance tolerance where the balance holds
(`POWER_BALANCE_TOLERANCE` 1e-4, `mill_limits.py:63`). Measured on the four proposed passes of the mill-data scenario
(section 0 item 5): 7.0e-5 and 8.4e-5 K on the sheet passes, 4e-11 and 3e-9 K on the foil passes. The helper is used by the
search only; every row of the check keeps the engine's own heating.

### Acceptance: tests (`tests/test_recipe_nominal.py` new, under 20 s, no `diagnose`)
- `NominalPassStates.state` equals `_BiteCache.state` bit for bit for each named model (same
  cache key, `==`); 'auto' on a sheet pass (260 → 135 µm) gives the sheet model and on a foil pass
  (30 → 18 µm) the foil model, and a pass both refuse raises with both reasons (L2).
- The 'auto' rule against the derived bite: on the five set-up demo passes the model of
  `NominalPassStates` equals `band_width.bite_model_name` of the bite `_BiteCache.get` derives
  (the five models: sheet, sheet, sheet, foil, foil).
- `state_bite_view` on a nominal state gives `offset_friction_law` the same friction at 0.3, 4 and
  10 m/s as the derived bite of the same pass, within the measured difference (L13; the derived
  and the nominal force differ only by the derivation's own convergence).
- `nominal_heating` against `heating_row` on the five demo passes (L13 tolerance from the
  measurement of section 0 item 5).
- `bite_credibility` equals `_bite_credibility` on inside, above and below (exact).

### Documentation
Guide 5.3 (none: no input). Register: L-RECIPE-01 "the search uses nominal roll-gap solves with the
engine's model rule; a pass where the sheet model's nominal solve and its derived bite disagree is
named, the check's model holds" (package 3 states it).

### Hand back
The contract table; the five-pass model identity; the heating difference measured.

---

## Package 2 — The pass search (`physicroll/recipe_search.py`)

Header: additive. New input `setup_check.recipe` (kept only when entered). New result block
`setup_check.recipe` (`not_supplied` without the input).

### Why
P4R Part 7 rank 1: "N passes, these gauges; pass k is held by limit X with margin m". The set-up
check needs a route; today only the user can give one.

### Reuse and new
Reused (no change): `NominalPassStates`, `bite_credibility`, `state_bite_view`, `nominal_heating`
(package 1); `mill_limits.pass_quantities` (`mill_limits.py:449`), `pass_checks` (`:508`),
`curve_power` (`:396`), `NOT_MET`; `band_products.check_thermal` (`band_products.py:7633`),
`THERMAL_COLLECTOR_PRODUCTS` (`:7187`); `band_diagnosis.FOIL_LOAD_RANGE_N_M`
(`band_diagnosis.py:2738`); `band_signatures.HERRINGBONE_ELEVATED_REDUCTION`;
`schedule_search.log_gauge_grid` (`schedule_search.py:71`) and, in a test only,
`search_schedules` (`:141`); `bite_tribology.schedule_flow_stress` (`bite_tribology.py:1731`) with
`band_process.hardening_law` (`band_process.py:514`); `band_process.offset_friction_law`
(`:1398`); `setup_sensitivity.friction_ends` (`setup_sensitivity.py:447`) and `END_WORDS`;
`setup_check.KEYS` (`setup_check.py:70`), `validate` (`:174`), `_route_labels` (`:258`),
`margin_of` (`:367`), `pass_name` (`:3160`), `q` (`:325`). New: `physicroll/recipe_search.py`
(validation, the rules, the evaluation of one candidate pass with its tiers, the grid search, the
split, headroom, speed windows, friction levels, the entered route's evaluation, sentences, the
block), one key in `setup_check.KEYS` and one call in `setup_check.validate` (the precedent of
`along_coil`), and `setup_check.section` calling `recipe_search.section` last in its own guard
(L6).

### 2.1 Input `setup_check.recipe` (validated in `recipe_search.validate`; strict keys; messages
"setup_check.recipe.<key> must be ..."; `setup_check.KEYS` gains `recipe`)

| key | rule | default (none stands for a mill value, L20) | meaning |
|---|---|---|---|
| `mode` | `'check_entered'` or `'propose'` | `'check_entered'` | `check_entered`: the recipe is formed from the entered route (packages 4, 5); `propose`: the search proposes a route (packages 2, 3) |
| `stock_thickness_m` | (0, 0.01] | the entry gauge of the first route row (basis says so); with no route: needs input | incoming stock gauge |
| `final_thickness_m` | (8e-6, stock) | the exit gauge of the last checked route row (basis says so); with no route: needs input | the product gauge (from the customer's requirement) |
| `transfer_thickness_m` | list of 0 to 4 gauges strictly between stock and final | `[]` | mandatory transfer gauges (a foil mill's input gauge, P4R open question 9) |
| `max_reduction` | [0.05, 0.65] | null: 0.60 `[D, SPEC27: analyst choice]` "the per-pass maximum of two mill listings (P3 1.6 VP), not your mill"; the roll-gap models stop at 0.65 | largest reduction of one pass |
| `min_reduction` | [0.02, max) | 0.02 (the roll-gap models' lower end, P4R 4.1) | smallest reduction of one pass |
| `max_passes` | 1 to 12 | 10 | the search stops here (`setup_check.MAX_ROUTE_PASSES` is 12) |
| `flow_stress` | `'route'`, `'hardening'` or a list of 2 to 12 `{exit_thickness_m, mean_flow_stress_pa}` | `'hardening'` when `hardening` is entered, else `'route'` when a route is entered, else needs input | flow stress of a proposed pass by its exit gauge: `'route'` linear in ln(exit gauge) through the route's entered values, constant outside (P4R R1); `'hardening'` the case's law along the proposed gauges from `hardening.reference_thickness_m` (`bite_tribology.schedule_flow_stress`) |
| `speed_by_gauge` | null or a list of 1 to 12 `{exit_thickness_m, exit_speed_m_s}` | null: the speed of the route row with the nearest exit gauge (log distance, the faster on a tie); with no route: needs input | the reference run speed of a proposed pass; its window is computed per friction end (2.4) |
| `tension_share` | null or `{entry, exit}` each in (0, 0.9) | null: per proposed pass the entry and exit tension shares of the flow stress of the route row with the nearest exit gauge; with no route: needs input | tensions as shares of the pass's flow stress (P4L 1.3: a plant table of 0.18 to 0.44 of the strength, [PK-S16 FT, derived]) |
| `reel_range` | `'move_tension'` or `'report_minimum'` | `'move_tension'` | `move_tension`: a tension above the entered reel maximum or below the entered minimum is moved onto that end and the move is reported; `report_minimum`: moved onto the maximum only, the minimum reported (P4R R3) (O4) |
| `blocking` | list from `'model_range'`, `'herringbone_band'` | `[]` | marking tiers the user makes block (L28) |
| `split` | `'equal_reductions_else_margin'`, `'largest_smallest_margin'` | `'equal_reductions_else_margin'` | how the gauges are split among routes with the fewest passes: equal reductions (per segment between transfer gauges) when every pass of that split is within the blocking limits, else the grid route with the largest smallest margin; or that grid route always (O2) |
| `grid_steps` | 18 to 72 | 36 `[D, SPEC27: analyst choice]` (refinement, section 0 item 3) | log steps of the gauge grid |
| `friction_levels` | null or 1 to 4 factors in [0.5, 2] | null (not run; each level costs a search) | the pass count again at the case friction times each factor (P4R 4.4) |
| `states_for` | `'last'` or `'all'` | `'last'` | the passes that get the state table (they are the along-coil block's passes) |
| `plant` | null or object | null | package 5 |
| `provenance` | non-empty text | required | |

`propose` needs a product (as the set-up check), `stock_thickness_m` and `final_thickness_m` (or a
route to take them from), a flow-stress source, a speed source and a tension source; a missing one
gives `setup_check.recipe.status = 'NOT_PROPOSED_NEEDS_INPUT'` with `missing` (plain names and
keys), and the set-up check runs on the entered route as today.

### 2.2 Rules and tiers (`recipe_search`, each rule a named function; constants tagged)
Per candidate pass `(h0, h1)`: flow stress `Y(h1)`; friction `mu` = the case pass's friction (the
friction used: entered, backed out of a logged force, or from the friction law, SPEC26; one value
for every pass, P4R R2; O5); speed `u(h1)`; tensions `te = s_e Y`, `tx = s_x Y` moved per
`reel_range`; then ONE nominal solve (`NominalPassStates.state`) and:

| tier | what | blocks by default | origin word | source |
|---|---|---|---|---|
| roll gap | the roll-gap models give a state | always (no state, no value) | the model | L-BITE-11 |
| E | `mill_limits.pass_checks` on `pass_quantities` (force, torque per work roll, motor power against the power curve, roll power, roll surface speed, exit speed, reel tension maximum and minimum); a check without an entered limit is "not checked: needs <key>" and blocks nothing | yes | entered | the mill data sheet |
| P | the strip exit temperature (`nominal_heating`) against `check_thermal`'s published coil limit for a collector product (80 °C, `published_high`); other products: none published, nothing blocks | yes | published | PT-T1, PT-T2 |
| M | force per width inside `FOIL_LOAD_RANGE_N_M` for an extended-domain foil bite (`bite_credibility`) | no (marks) | the model's reported range | V S3, S4 (as `model_domain`) |
| H | reduction at most `HERRINGBONE_ELEVATED_REDUCTION` (0.40) | no (marks) | a published screen for hard Al-Mg alloys | Szucs 2020, Alcoa citing Schey (CIT) |
| — | **not a tier:** the product's thickness tolerance (the gauge budget), flatness, chatter, roll contact, bending range, everything else of the set-up table | — | checked after, by the set-up check on the proposed route (package 3) | the budget needs the derived bite's force derivatives along the whole route (O14) |

A tension moved onto a reel end has zero margin by construction: its check is kept in the row with
`set_by_rule: true` and left out of every margin criterion and of "tightest margin".

### 2.3 The grid search
Gauges: `schedule_search.log_gauge_grid(stock, final, grid_steps, transfer)` (exact endpoints and
transfer gauges). A candidate pass `i → j` exists when its reduction lies in
[`min_reduction`, `max_reduction`] and it does not skip a transfer gauge. A dynamic programme over
pass counts `k = 1 .. max_passes` keeps for each gauge the route reaching it in `k` passes with
the **largest smallest margin** of the blocking tiers (a max-min path: exact); the first `k` at
which the final gauge is reached is the **fewest passes** under the blocking tiers [derived in
SPEC27]. Marks outside (the marking tiers) are counted on the route found, not optimised: a first
version that ranked routes by (marks, then margin) was not exact for the pair and gave a
different split at each grid (24, 36, 48 steps) with smallest margins of 0.19, 0.25 and 0.14 on
the mill-data scenario [computed, `r01_first_version_lexicographic.out`]. The split
(`split`, O2): the equal reductions of that count per segment between transfer gauges when every
pass of them is within the blocking tiers, else the grid route. When the final gauge is not
reached on the grid the search runs once more on a grid twice as fine before it says so: a window
narrower than a grid step is otherwise missed (section 0 item 3: the passes into 18 µm that are
inside both the herringbone band and the model's range lie between grid gauges). A test compares
the dynamic programme with an exhaustive enumeration (the v1 enumerator,
`schedule_search.search_schedules`, with an oracle on the same memoised evaluations) on a 12-step
grid. Statuses: `PROPOSED`, `NOT_FOUND_ON_THE_GRID` (words "no route of at most <n> passes was
found on a grid of <s> steps"; never "no route exists"), `NO_PASS_FROM_THE_STOCK` (what ended
each candidate), `NOT_PROPOSED_NEEDS_INPUT`. The search runs once per tier set: the blocking set
the user chose and, when they differ, the default set and "every tier blocking", so the result
shows the count under each (L28); later tier sets reuse every evaluated pass (section 0 item 4:
0 new solves).

### 2.4 Per proposed pass (`search.passes[]`)
- gauges, reduction, model (plain name), friction, flow stress and its source, speed, tensions
  with `tension_moved` (side, the rule's value, the value used, the reel end, the reel force, the
  share of the flow stress) and the words "moved onto the rewind's entered minimum of 1.88 kN:
  0.48 of the flow stress, above the 0.18 to 0.44 of one plant's practice" where it leaves that
  band;
- every check of every tier with value, limit, margin, margin fraction (a temperature: its margin
  in K only, SPEC24 A6 (e)), origin and `within`; the tightest per tier;
- **what bound the reduction** (`binds`, L27): for a pass of the chosen split this is not a limit
  (the split chose it), so the row gives the **headroom**: the largest reduction within the
  blocking tiers from the pass's entry gauge (30-point scan from `max_reduction` down, 12
  bisections; feasibility is not monotone, P4R 4.1) and the limit that ends it ("the reduction
  rule (at most 0.60)", "the coil limit (80 °C, published)", "the roll gap gives no state:
  <reason>", "the entered force limit");
- **the speed window per friction end** (`setup_sensitivity.friction_ends(case, 'exit_speed')`:
  friction held, the placeholder law, the load-sharing law and an entered law where they apply):
  the friction at speed `u` from `offset_friction_law` anchored at the pass's reference speed and
  the case friction, with `state_bite_view` of the pass's nominal state; speeds 0.3, 0.5, 1, 1.5,
  2, 3, 4, 6, 8, 10, 13, 16, 20, 25, 30, 35, 40 m/s `[D, SPEC27: analyst choice]` plus the
  reference speed; the lowest and highest speed on the grid within the blocking tiers, the top
  refined by 10 bisections, and what ends each side (a limit with origin, or "the roll gap gives
  no state: <reason>", or "no entered or published limit up to 40 m/s"). Words per end as SPEC24
  A10 (each end one assumption; a mill can lie outside all of them). The window is reported, never
  used to move the proposed speed (O7);
- the plant's own route through the same evaluation (`search.entered_route[]`: each entered route
  row with the same tiers; this is the cheap side of verification, package 5).

### 2.5 Friction levels (opt-in)
With `friction_levels`, the search runs again with the case friction times each factor, blocking
set as chosen; per level the count and the gauges (P4R 4.4's table). Words: "The pass count rests
on the friction you entered (or backed out); at 0.02 it is 4, at 0.04 it is 4" — never a range of
"the" count.

### 2.6 Result `setup_check.recipe` (this package's keys)
`{status: 'RECIPE_SCREENING_NOT_A_VERDICT', mode, search: {status, rules: [...], tiers: [...],
blocking, marking, counts_by_tiers: [...], gauges_m, passes: [...], entered_route: [...],
friction_levels, grid: {steps, gauges, candidates_tried, solves}, basis, sentences},
inputs_used, missing, flags: ['RECIPE_PROPOSED' | 'RECIPE_FORMED'], limitations, provenance}`.
Flags `RECIPE_PROPOSED` ("The tool proposed the passes from the stock gauge to the product gauge
and checked them."), `RECIPE_NOT_PROPOSED_NEEDS_INPUT`; both in `band_plain.FLAGS`.

### Worked example (the test pins these; section 0 item 3)
Battery-foil example, defaults with `mode: 'propose'`, stock 260 µm, final 18 µm: 4 passes in
equal reductions, 260 → 133.4 → 68.4 → 35.1 → 18 µm, force 858, 921, 1291, 2389 kN, strip exit
55.2, 59.4, 65.6, 75.3 °C, smallest margin 0.119 (the coil limit on pass 4), marks: the herringbone
band on every pass; the grid route 260 → 106.8 → 50.9 → 28.1 → 18 µm (0.361); with every tier
blocking 6 passes in equal reductions of 35.9 %. Mill-data scenario:
4 passes, equal reductions 260 → 133.4 → 68.4 → 35.1 → 18 µm, force 1017, 977, 1256,
1557 kN, strip exit 55.8, 59.8, 65.5, 74.4 °C, the tensions of passes 1 and 2 on the reel maxima and
the exit tensions of passes 3 and 4 on the rewind minimum (86.8 MPa on pass 4), smallest margin
0.141 (the coil limit on pass 4); with the 50 µm transfer gauge 260 → 114.0 → 50 → 30 → 18 µm;
to 12 µm the grid route 260 → 110.6 → 47.1 → 21.8 → 12 µm; with every tier blocking 6 passes found
on the 72-step retry (smallest margin 0.044; as built, A1).

### Acceptance: tests (`tests/test_recipe_search.py` new, under 50 s; the grid at 24 steps where the pins allow)
- The worked numbers above (gauges to 1e-9 relative: grid points are exact; values to the L13
  tolerance of the nominal solve).
- Grid refinement (L4): 24, 36 and 48 steps give the same count and the same equal-reduction
  proposal; the grid route's smallest margin was measured at 0.206, 0.249 and 0.222 (section 0
  item 3): the test bounds its change by twice the largest of these differences.
- The DP against exhaustive enumeration (`schedule_search.search_schedules` with an oracle on the
  same memoised evaluations) on a 12-step grid: same count, same route for each split criterion.
- Tiers: with M blocking the greedy fixture stops and the grid search does not (the case of
  section 0 item 3); a transfer gauge is never skipped; `blocking: ['herringbone_band']` gives
  every reduction at most 0.40.
- Every proposed value has `binds` (L27); a tension moved onto a reel end carries `set_by_rule`
  and is out of the margin criterion.
- Missing inputs: each source missing reads `NOT_PROPOSED_NEEDS_INPUT` naming the key (L2, L20);
  `min_reduction >= max_reduction` refused (L1); a zero gauge refused.
- Speed window: with friction held and no mill data sheet "no entered or published limit up to
  40 m/s"; on the mill-data scenario's first pass the entered power curve ends it (23.5 m/s exit
  speed with friction held), on passes 2 to 4 the entered 25 m/s roll speed.
- Without `recipe`: every committed artifact unchanged but for the added `not_supplied` key
  (`verify_additive.py`).

### Documentation
Guide 3.14.y (what the search does, the rules, the tiers, what binds, the speed windows, what it
cannot do), 5.3 (the input). Register L-RECIPE-02 (the rules are the tool's, not a mill's: flow
stress interpolated, one friction for every pass, tension shares, the reduction rule), L-RECIPE-03
(the grid: a route between grid gauges is not seen; the measured refinement), L-RECIPE-04 (blocking
and marking tiers; the count under each), L-RECIPE-05 (speed windows per friction end; the window
is not a proposal of speed). Gap study: P4R rank 1 `BUILT`.

### Hand back
The two worked examples beside section 0 item 3; timings (solves, CPU); any number not reproduced.

---

## Package 3 — Propose, then check

Header: additive (a `propose` run only; nothing changes without `recipe`).

### Reuse and new
Reused: `band_diagnosis.diagnose` (`band_diagnosis.py:3851`; the one new call goes after
`validate_case`, `:398`, and before `_process_inputs`, `:2679`); `setup_check.section`
(`setup_check.py:3585`), `route` (`:280`), `per_pass_states` (`:2654`), `sub_case` (`:2523`),
`run_jobs` (`:2600`), `along_coil_block` (`:3722`); `band_width.is_case_pass`
(`band_width.py:1075`). New: `recipe_search.proposed_case`, the hook, the identity rows
(`recipe.check_identity`), the status `CHECK_DISAGREES_WITH_THE_SEARCH`. No new physics; no change
to `setup_check.section` beyond the call of package 2.

### Design (`recipe_search.proposed_case(case, search)`; called in `band_diagnosis.diagnose` after
`validate_case` and before `_process_inputs`, only when `setup_check.recipe.mode == 'propose'` and
the search has `PROPOSED`)

- The effective case gets `schedule` = the proposed passes (labels `P1 260→107 µm (proposed)` from
  `setup_check.pass_name` words), each row with the search's gauges, flow stress, friction,
  tensions and reference speed; `pass` = the last proposed pass (the pass under study; the case's
  inputs entered for the pass under study stay with it, the rule of SPEC24 A7);
  `setup_check.route_labels` = the proposed labels; `along_coil.passes` per `states_for`. The
  entered route is kept in `setup_check.recipe.entered_route` (labels and values) and is **not**
  run through the full check (its search-level evaluation is in 2.4; a full check of the plant's
  route is a second run of "Use my passes", O8).
- Then the set-up path runs unchanged: `setup_check.section` on the proposed route, every pass as
  its own lean sub-state (`per_pass_states`, the pool), the along-coil block on the last pass when
  `along_coil` is entered. Nothing of the search replaces a row (L26).
- `inputs` keeps the case as entered (the proposed route is in the result, not in `inputs`).
- Statuses: when the set-up check finds a pass of the proposal outside a blocking limit (it can:
  the check's models are the derived bites and the full width section), the recipe's status
  carries `CHECK_DISAGREES_WITH_THE_SEARCH` with the rows named, never hidden; the search is not
  re-run (L6, L15).

### Identity (L9, L26)
For each proposed pass, the search's force, motor power and reel forces against the set-up
check's `mill_force`, `mill_power`, `reel_tension_*` rows, the search's strip exit temperature
against `thermal_check.strip_exit_temperatures`, and the search's model against the check's model
: measured (section 0 item 5) force and power exactly equal, the same model on every
pass, the strip exit temperature within 1e-4 K; the tests assert `==` for force and power (the
same arithmetic, L13) and 1e-3 K for the temperature (ten times the largest measured difference).

### Acceptance: tests (`tests/test_recipe_check.py` new, under 50 s: the battery-foil fixture at coarse
numerics, two proposed foil passes from 50 µm, two workers)
- The identity above with the measured tolerances (L13).
- The proposed route is checked: `setup_check.passes` has one entry per proposed pass, each with
  rows; the entered route is in `recipe.entered_route` and not in `setup_check.passes`.
- Without `recipe` or with `check_entered`: the set-up demo result unchanged (exact).
- A search that cannot propose leaves the entered route checked as today, with the recipe's
  status `NOT_PROPOSED_...` and its reason.

### Documentation
Guide 3.14.y (propose, then check; one run; what is checked). Register L-RECIPE-06 (the proposal
is checked by the set-up check; the search's own values are nominal states; where the check
disagrees the result says so).

### Hand back
The identity table; the run time of the mill-data proposal's check beside section 0 item 5.

---

## Package 4 — The recipe record (`physicroll/recipe_record.py`)

Header: additive (`setup_check.recipe.passes`, `setup_check.recipe.states`).

### Why
P4R Part 7 rank 3 ("one result per pass and per phase") and P4L Part 7 rank 2 (a pass is
"threading, rolling at constant speed, deceleration and tailout", each with its own set-up values,
[P4-ABB09 FT]). The values exist (section 0 item 7); they are spread over six blocks and two
readings, and nothing says which state a value belongs to or which cells have no model.

### Reuse and new
Read, not called again: `setup_check.passes[].rows` and `weakest`, `thermal_check`, and the
along-coil block's `timeline` (`coil_course.timeline`, `coil_course.py:349`), `speed_states`
(`coil_states.pass_states`, `coil_states.py:787`), `reels` (`reel_budget.pass_reels`,
`reel_budget.py:881`), `crown` (`coil_crown.pass_crown`, `coil_crown.py:577`), `tail`
(`coil_tail.pass_tail`, `coil_tail.py:295`); the reading words `coil_states.HELD_GAUGE_WORDS`
(`coil_states.py:831`) and `HELD_SCREW_WORDS` (`:832`). Called for the new cells:
`reel_budget.reel_point` (`reel_budget.py:189`) for the quick stop and `coil_crown.pass_crown`
with `roll_start: 'steady'` for the warm roll. New: `physicroll/recipe_record.py` (`STATES`, the
cell table of section T, `NO_MODEL_CELLS`, the six new cells, the block, sentences).

### Design
- `recipe.passes[]` (every checked pass): the **run row** of section T.1 — gauges, reduction,
  speed, tensions (stress and reel force), flow stress and friction with their sources, expected
  force, motor power, strip exit temperature, bending for a flat strip (hot roll), what binds each
  proposed choice and its margin (from the search when proposed, else "entered"), the weakest
  margin of the pass (the set-up check's) — read from `setup_check.passes[]` rows and
  `search.passes[]`.
- `recipe.states.<label>` for the passes of the along-coil block: the **cells of section T.2**,
  each `{state, quantity_id, plain name, unit, value | by_end, by_level, by_response, limit,
  limit_origin, margin, spread, status, reason, source}`. `source` is the result path it was read
  from (L30) or the new helper. `spread` is `{min, max, ends_refused}` over the friction ends that
  gave a value (never a range of "the" value: the ends are named beside, SPEC24 A10). The six new
  cells:
  1. `draw_in_max_draft_m` (threading): `mu^2 R` [TR 1.1 (a), from memory, textbook], against the
     pass's draft; words "at foil drafts the head is laid through an open gap" (TR 1.1 (a));
  2. `bending_move_to_hot_n_per_chock` (reach run): the difference of the crown rows at the end of
     speeding up and at the end of the run, per level, in ONE helper (L8; identity: the same row
     gives 0);
  3. `time_to_90_percent_bending_s` (reach run): the first stack time at which the bending has
     moved 90 % of the way; an interval of stack times (`coil_crown` records the stack at each
     eighth of the crown range, so the answer is "between t_a and t_b"), never interpolated (L18);
  4. `bending_warm_roll_n_per_chock` (every state with a crown cell): the crown part run a second
     time with `roll_start: 'steady'` when `recipe.roll_starts` is `'both'` (O10; the default
     `'as_entered'` leaves the cell "needs this input: a second roll start"); cost about 27 s on
     the demo (SPEC25 A8 (h));
  5. `quick_stop` (a state of its own): with `recipe.stop_time_s` (0 < t ≤ 120) the reel budget of
     SPEC25 package 5 at the rate `u_run / t` (`reel_budget.reel_point` at the timeline's slow-down
     radii; no new physics); the listing's 25 / 28 / 75 s [TR-DHM VP] appear in help only;
  6. `tension_set_point_while_threading` is NOT computed: a fixed "no model" cell (the roll gap at
     no entry and no exit tension is not solved; the tail estimate drops the entry tension only).
- **Fixed "no model" cells** (L30; one constant `recipe_record.NO_MODEL_CELLS` with the reason and
  its source): head gauge at thread speed [TR judgement: not buildable without plant data];
  tension build-up in the spans and first-wrap holding [TR rank 7: planned later; first wraps are
  plant practice, TR 1.1 (e)]; gauge loop through the ramps [TR rank 8: planned later]; tail
  pinching, fold-over, tail through the gap [TR judgement]; press board before tension is lost
  [plant practice, TR 1.3 (c)]; coolant and spray setting per state [no model proposes one];
  tensions while threading [above].
- Statuses (user words): `COMPUTED` ("computed"), `NEEDS_INPUT` ("needs <plain name> (<key>)"),
  `NO_MODEL` ("no model: <reason>"); per end `REFUSED` with the end's plain reason (the foil model
  at thread speed). A cell whose every end is refused reads `NO_VALUE_AT_ANY_END` with the reasons
  (never "no model": the model exists and refuses there).
- The run state's cells are the run row; the along-coil cells keep their two readings apart
  ("if the gauge is held at the run gauge" / "if the screw stays at its run position",
  `coil_states.HELD_GAUGE_WORDS`, `HELD_SCREW_WORDS`).

### Worked example
The demo's F2 and the mill-data F1 tables of section 0 item 7 (`s01_state_table_demo_F2.md`,
`_live_F1.md`): 82 cells each, 68 read, 6 new, 8 no model. The test pins the F2 cells from the
committed along-coil demo (no engine run): threading bending 354.4 / 357.4 kN per chock (cold
start, pointwise / kernel), room 45.6 kN to the +400 kN end; trigger radius 152.47 mm; ramp force
at the placeholder end 5.38 MN at 4 m/s, refused at 0.3, 1, 2 m/s; tail force 2.05 MN at no entry
tension; heel 9.43 m of entry strip.

### Acceptance: tests (`tests/test_recipe_record.py` new, under 30 s, from the committed along-coil demo)
- Every cell of section T.2 present for F2 with its status; every `TODAY` cell's value equals the
  value at its `source` path (exact, L30).
- The fixed "no model" cells by id with their reasons, whatever is entered (a fixture that enters
  everything still has them).
- New cells: draw-in on a fixture; the bending move is 0 between a row and itself and equals the
  demo's 303.0 - 350.2 = -47.5 kN per chock (pointwise); the 90 % time is an interval of two stack
  times; the quick stop with `stop_time_s` 75 equals the reel budget computed at the rate
  `10/75 m/s²` by `reel_point` (identity); without `stop_time_s` the cell reads `NEEDS_INPUT`.
- A refused end is named and never filled from the other end (L15); `NO_VALUE_AT_ANY_END` when all
  refuse.
- No engine token, forbidden word, "None" or "n/a" in any cell sentence (L2).

### Documentation
Guide 3.14.y (the record, the states, the statuses, the fixed no-model cells). Register
L-RECIPE-07 (the state table is assembled from the along-coil block: every limitation of SPEC25's
L-COIL-RUN rows holds in it, quasi-static states, the prescribed ramp), L-RECIPE-08 (the no-model
cells and why). Gap study: P4R rank 3 `BUILT` (in the band result dict; the v1 `RunSpec` contract
not used, P4R open question 11: O11).

### Hand back
The F2 table beside `s01_state_table_demo_F2.md`; the cell counts by status.

---

## Package 5 — Verification against the plant's recipe

Header: additive (`setup_check.recipe.plant` input; `setup_check.recipe.comparison`).

### Input `setup_check.recipe.plant` (null or object; strict keys)

| key | rule | meaning |
|---|---|---|
| `route` | `'entered'` or null | `'entered'`: the entered route rows are the plant's run set-points (the common case: the user typed the plant's passes and asked for a proposal) |
| `cells` | list of 0 to 200 `{pass, state, quantity_id, value, unit, provenance}` | the plant's values per cell; `pass` a route label or `'last'`; `state` and `quantity_id` from section T.2; `unit` must be the cell's SI unit (a mismatch is refused naming both units, L7) |
| `provenance` | non-empty text | where the values come from (a recipe sheet, a log) |

### Reuse and new
Reused: `recipe_search` evaluation of the entered route (`search.entered_route`, package 2);
`recipe_record` cells and `NO_MODEL_CELLS` (package 4); `setup_check.margin_of`
(`setup_check.py:367`) and `judge` (`:393`) for a value against a window; the unit words of the
set-up rows. New: `recipe_record.compare` (one helper, L8: a plant value equal to the proposed
value gives a difference of exactly 0), the pass matching, the validation of `recipe.plant` in
`recipe_search.validate`, the block `recipe.comparison` and its sentences. No engine call.

### Comparison (`recipe.comparison`)

- **Run rows** (with `route: 'entered'`): the entered route and the proposed route side by side
  pass by pass. Passes are matched by order when the counts agree and by nearest exit gauge
  otherwise (said in the basis); a pass count that differs is the first line. Per pass: gauges,
  reduction, speed, tensions, expected force, power, strip exit temperature, and for each the
  plant's value, the proposed value, the difference, and the plant value's status against the
  same tiers (from `search.entered_route`, 2.4). On the mill-data scenario the scenario's route
  (S1..F2) reads outside the entered reel maxima on S1 and S2, below the rewind minimum on F1 and
  F2, and above the herringbone band on S1 and S3 (marks) [computed, `r01`]; the proposal has
  4 passes against the plant's 5.
- **Cells**: per entered cell `{plant, proposed (or computed in check_entered mode), difference,
  window, status}`. The window is the cell's limit range where one exists (an entered bender
  range, an entered reel range, an entered force or power limit, a published tolerance); statuses
  `INSIDE_WINDOW`, `OUTSIDE_WINDOW` (words "outside the window the tool computes from <limit,
  origin>"), `NO_WINDOW_COMPARED_WITH_THE_PROPOSAL`, `NOT_COMPARED_NO_MODEL` (a no-model cell: the
  plant's value is shown, nothing is compared), `NOT_COMPARED_NO_VALUE` (every end refused).
  Per end where the cell has ends ("against friction held: ...; the placeholder law refuses at this
  speed"). L29 holds in every sentence.
- **Check the plant's recipe in full** (O8): the comparison says that a full check of the plant's
  route is "Use my passes" with the same answers, one more run, and offers it in the app.

### Worked example (section 0 item 8)
The eight synthetic plant cells against the F2 table: 2 `INSIDE_WINDOW`, 6
`NO_WINDOW_COMPARED_WITH_THE_PROPOSAL`, one of them per end (the screw move at threading: against
0 with friction held; no value at the placeholder end, which refuses the pass at thread speed).
Synthetic, labelled so in the test.

### Acceptance: tests (`tests/test_recipe_verify.py` new, under 20 s, no engine)
Every status rendered (L2); a unit mismatch refused; pass matching by order and by gauge; L29: no
sentence contains "wrong", "should", "correct", "use the proposal" (added to the test's forbidden
list); a plant value is never written into `inputs` or the effective case.

### Documentation
Guide 3.14.y and 13 (what verification is and is not: a side-by-side table and windows from
entered or published limits, not a validation of either recipe), 5.3 (the input). Register
L-RECIPE-09.

### Hand back
The eight synthetic cells' statuses beside section 0 item 8 (2 inside, 6 no window, one per end);
the mill-data scenario's run-row comparison (entered S1..F2 against the four proposed passes).

---

## Package 6 — Report: "Recipe"

Header: additive (HTML of results with `setup_check.recipe` only; every other report
byte-identical, code against code as SPEC24 A11 (f)).

### Reuse and new
Reused: `band_report._setup_path_report` (`band_report.py:8111`) and the set-up part's status
words, marks, colours and margin bars (SPEC24 A11); `ac_takeaways` (`:5337`) for the along-coil
lines the state table sits beside; the status sentences of packages 2 to 5 (no sentence is
written twice, L8). New: one function for the part (`band_report._recipe_part`), its CSS added
only when the part is on the page, the demo of below.

### Design
Inside the set-up part, first when a recipe exists: (1) the statement "A proposal within the limits
the tool knows of, from a screening model on the values entered: not a set-up for a mill and not a
verdict."; (2) the proposed passes: one line per pass "P2 133.4 → 68.4 µm, 48.7 %: split in
equal reductions, at most <headroom> by <binds>; coil limit 20.6 K of room; herringbone band: outside (a screen for hard Al-Mg alloys)",
the count under each tier set, the friction levels when run; (3) per pass of the record, one table:
rows the quantities of T.2, columns the states (paper is wide enough; ten columns), each cell the
value with its mark (computed / needs / no model) and the end spread on a second line; (4) the
comparison table when the plant's values exist; (5) the out-of-scope list. Status words, marks and
colours from SPEC24 A11; the margin bars of the set-up part are reused for the run rows. No chart
is added (the along-coil part already draws the timeline, bending and tail).

### Acceptance: tests (`tests/test_band_report_recipe.py`, under 20 s, from a committed recipe demo)
Every status renders; no engine token; the not-a-verdict statement first; the out-of-scope list
present; reports without a recipe byte-identical.

### Demo
`scenarios/band_diagnosis_recipe.json`: the along-coil demo with `setup_check.recipe` `{mode:
'propose', stock_thickness_m: 260e-6, final_thickness_m: 18e-6, transfer_thickness_m: [],
plant: {route: 'entered', cells: <the eight synthetic cells, labelled synthetic>}, provenance:
'synthetic demonstration ...'}` and its artifact pair `artifacts/band_diagnosis/recipe-demo.*`
(added to every demo list). Cost: the search, one set-up check of four proposed passes and the
along-coil block of the last: about 2.5 to 3.5 min here, 1.5 to 2.5 min unloaded (estimate from
section 0 items 4, 5, 7; package 3 measures).

### Documentation
Guide 12 (the part, what it shows, what it does not); the demo listed where the demos are listed.

### Hand back
The demo's run time measured (CPU and wall, and the load); the report's size against the
along-coil demo's.

---

## Package 7 — App: "Propose passes for me" and the recipe views

Read SPEC24 package 10 as built (A12), SPEC25 package 9 (A11), SPEC26 package 3 (A6) and the
interface review's status (`ux-review-2026-11.md` section 6) first; their invariants hold: the
front screen with two cards, the causes path unchanged with its pins, no new step, plain wording
with units and help, "Don't know" stays null, one card pattern.

### Reuse and new
Reused: `band_plain.WAYS_IN` (`band_plain.py:9128`), `SETUP_STEPS` (`:9137`), `SETUP_EXAMPLES`
(`:9138`), `presets` (`:2570`), `setup_view` (`:9537`), `along_coil_view` (`:10402`), `FLAGS`
(`:4332`), `GLOSSARY` (`:5162`), `ALONG_COIL_ADDED_S` (`:8815`, the pattern for
`RECIPE_ADDED_S`); page sources `06c_setup.js`, `06d_along.js`, `06b_charts.js`. New:
`band_plain.recipe_view`, the questions of the choice and the fold, page source `06e_recipe.js`,
`build.py` run, `RECIPE_ADDED_S`, glossary entries ("proposed pass", "what binds", "no model").

### Design
- **The choice** (set-up path, "What are you rolling?", above the route question): two options
  "Use my passes" (today, default) and "Propose passes for me". With the second: three questions
  ("Stock gauge", "Product gauge" (filled from the chosen product's catalogue gauge where it has
  one, origin "from the product", editable), "Transfer gauges, if your mill has one"), and one fold
  "How the tool chooses" (largest reduction per pass, reduction split, the reel minimum, what may
  block; each with its default stated as the tool's choice, never as a mill value). The route
  question stays, labelled "Your passes (optional: the tool compares them with its proposal)".
  `band_plain.WAYS_IN`'s set-up text gains "or let the tool propose the passes".
- **"Your recipe values"**: one fold in "Your mill" on the set-up path, outside the add-on group
  list (as "How a coil is run"), holding per state the plant's values for the cells a plant has on
  a recipe sheet (TR judgement's "the recipe as numbers": thread speed, wraps before tension, ramp
  rates, slow-down trigger, tail speed, heel wraps, screw and bending set-points per state).
  Entered values are origin "measured" or "estimated"; the fold's line says how many are filled.
- **Result:** with a proposal, a first card "The proposed passes": one sentence (the count and
  what bound it), one chart (the gauge against pass number, the proposal as a step line and the
  plant's passes as a second step line when entered, labelled at their ends, tooltips with gauge,
  reduction and what bound it), "how to read this" ("Each step is one pass; the label says what
  ended it. Within the limits the tool knows of, not a set-up for a mill."), details folded: the
  count under each tier set, the per-pass binds, the speed windows per friction end (one short row
  per end, SPEC24 A12), the friction levels when run. The per-pass tables below then check the
  proposed passes (their pass names say "proposed").
- **The state table** is the first fold of the existing "Along the coil" card, "The recipe, state
  by state": on desktop a matrix (rows: the quantities; columns: the states; a cell shows the value
  and a mark from the same status, the ends behind a tooltip); on the phone one block per state,
  stacked (SPEC24 A11: no table scrolls sideways at 390 px). "No model" cells are grey with the
  reason in the tooltip; with plant values each cell shows the plant's value beside and the
  window status mark.
- Run time: with "Propose passes for me" the ready line names the added time measured on the
  worked example (`band_plain.RECIPE_ADDED_S`, register L-APP-15, analyst choice measured once);
  the sensitivity run stays its own step.
- A worked example on the set-up path: "proposing passes for battery foil, and comparing them with
  the plant's" (the recipe demo).

### Acceptance: tests (`tests/test_band_app_recipe.py`, under 30 s, one live quick run of a two-pass fixture)
Question-table invariants for the new questions; the causes path's pins unchanged (31 / 44 / 223,
29, 14, 139); the cards from the committed recipe demo (no engine token, forbidden words, "None");
chart points equal the result rows (L17); the matrix and the stacked blocks carry the same cells;
desktop and phone screenshots of the choice, the fold, the card and the state table, reviewed
before acceptance.

### Documentation
`docs/band-app.md` (the choice, the card, the state table, what it can and cannot say); README one
sentence; register L-APP-15.

### Hand back
The screenshots (desktop and 390 px) with the reviewer's notes; `RECIPE_ADDED_S` as measured; the
causes path's pins.

---

## T. The recipe table (exact rows and columns)

### T.1 Run rows (`recipe.passes[]`, one per checked pass)

Columns of every row: `value`, `unit`, `source` (entered / proposed / computed, with the path),
`binds` (proposed values only, L27), `limit`, `limit_origin`, `margin`, `status`, `plant`
(package 5), `comparison_status` (package 5).

| row id | quantity | unit | value from | binds / limit |
|---|---|---|---|---|
| `gauges` | entry and exit gauge | m | route or proposal | the split criterion; transfer gauge where entered |
| `reduction` | reduction | 1 | gauges | headroom and what ends it (search) |
| `exit_speed` | run speed | m/s | route or the speed rule | window per friction end (search) |
| `entry_tension`, `exit_tension` | tension and reel force | Pa, N | route or the tension rule | entered reel range (moved onto an end: said) |
| `flow_stress`, `friction` | with their sources | Pa, 1 | route / hardening / rule; entered / backed out / law | — |
| `roll_force` | expected roll force | N | set-up row `mill_force` | entered maximum |
| `motor_power` | main drive | W | set-up row `mill_power` | entered power curve |
| `roll_speed` | roll surface speed | m/s | set-up row `mill_speed` | entered maximum |
| `strip_exit_temperature` | strip exit temperature | K | `thermal_check` | published coil limit (collector foil) |
| `bending_hot` | bending for a flat strip, hot roll | N per chock | set-up row `bending_range` | entered bender range |
| `model_range`, `herringbone` | the two marking tiers | — | set-up rows | marks (L28) |
| `weakest` | the set-up check's closest margin of the pass | — | `setup_check.passes[].weakest` | — |

### T.2 State cells (`recipe.states.<label>`, the passes of the along-coil block)

States, in order (`recipe_record.STATES`; phase names of `coil_course` where one exists):
`threading`, `tension_on`, `ramp_up`, `reach_run` (the hand-over to the run, end of `ramp_up`),
`run` (`steady`), `slow_down` (the trigger and the hand-over to slowing down, start of
`deceleration`), `ramp_down` (`deceleration`), `quick_stop` (new; research P4L/TR 1.4 "stops"),
`tail` (`tailout`), `heel`. Columns of every cell: `value` (or `by_end`, `by_level`,
`by_response`), `unit`, `limit`, `limit_origin`, `margin`, `spread`, `status`, `reason`,
`source`, `plant`, `comparison_status`.

Build classes: **R** read today from the path given (SPEC25 blocks under
`setup_check.along_coil.passes.<label>`, abbreviated `tl` timeline, `ss` speed_states, `rl` reels,
`cr` crown, `tail`; set-up rows `rows[<class>]`), **N** new code in package 4, **X** fixed "no
model" cell.

| state | quantity_id | quantity | unit | class | source / reason | limit (origin) |
|---|---|---|---|---|---|---|
| threading | `thread_speed` | strip speed while threading | m/s | R | `tl.thread_speed_m_s` (entered) | none entered (listing 10-20 m/min in help, TR-DHM VP) |
| threading | `thread_time_length` | time and exit length | s, m | R | `tl.phases[threading]` | — |
| threading | `thread_tensions` | tensions while threading | Pa | X | the roll gap at no tension on either side is not solved | — |
| threading | `head_gauge` | gauge of the strip head at thread speed | 1 | X | not buildable without plant data [TR judgement] | — |
| threading | `draw_in_max_draft` | largest draft drawn in through a closed gap, mu² R | m | N | TR 1.1 (a) [from memory, textbook] | the pass's draft |
| threading | `screw_move` | screw move from the run position that holds the gauge | m | R | `ss.states.<end>[u=thread].held_gauge.screw_move_m` | none (no stroke limit is an input) |
| threading | `roll_force` | expected roll force, gauge held | N | R | `ss.states.<end>[u=thread].held_gauge.force_n` | entered maximum |
| threading | `gauge_change_held_screw` | gauge change if the screw stays at its run position | 1 | R | `ss.states.<end>[u=thread].held_screw.<response>.change_fraction` | — |
| threading | `strip_exit_temperature` | strip exit temperature | K | R | `ss.states.<end>[u=thread].strip_exit_temperature_k` | published coil limit |
| threading | `main_drive_power` | main drive motor power | W | R | `rl.main_drive.ends.<end>[u=thread]` | entered power curve |
| threading | `bending_cold` | bending for a flat strip, cold roll | N per chock | R | `cr.by_end.friction_held.levels.<level>.rows[threading,start]` | entered bender range |
| threading | `bending_warm` | bending for a flat strip, warm roll | N per chock | N | second crown run, `roll_start: 'steady'` (`recipe.roll_starts: 'both'`) | entered bender range |
| threading | `crown` | thermal crown of the work roll | m | R | `cr...rows[threading,end].crown_m` | — |
| threading | `roll_contact` | work rolls touching outside the strip | N | R | `cr...rows[threading,start].kiss_force_n` | — |
| every state | `coolant` | coolant and spray setting | — | X | no model proposes one; the header is held as entered | — |
| tension_on | `tension_on_time` | time with tension coming on | s | R | `tl.phases[tension_on]` (entered) | — |
| tension_on | `wraps_before_tension` | wraps on the rewind before tension | wraps | X (needs plant practice) | TR 1.1 (e): 1.5 (gripper), 2-3 (belt wrapper); no holding model | — |
| tension_on | `span_build_up` | tension build-up in the spans | s | X | TR rank 7: planned later | — |
| tension_on | `entry_reel_force`, `exit_reel_force` | set tension reached, as reel force | N | R | `rows[reel_tension_entry]`, `rows[reel_tension_exit]` | entered reel range |
| tension_on | `reel_torque` | unwind and rewind motor torque | N m | R | `rl.reels.<side>.points[tension_on,end]` | entered drive limits |
| ramp_up | `ramp_rate` | speed-up rate, time, exit length | m/s², s, m | R | `tl.ramps.up`, `tl.phases[ramp_up]` | — |
| ramp_up | `screw_schedule` | screw move against speed | m | R | `ss.states.<end>[every grid speed].held_gauge.screw_move_m` | — |
| ramp_up | `largest_force` | largest roll force during the ramp | N | R | max of `ss.states.<end>[].held_gauge.force_n`, refused speeds named | entered maximum |
| ramp_up | `gauge_error_tension` | gauge error left by the tension error | 1 | R | `rl.gauge_error.phases[ramp_up]` | published tolerance |
| ramp_up | `gauge_loop` | the gauge loop through the ramp | — | X | TR rank 8: planned later | — |
| ramp_up | `bending_cold` | bending at the end of speeding up | N per chock | R | `cr...rows[ramp_up,end]` | entered bender range |
| ramp_up | `reel_torque`, `tension_error` | reel torques, tension error without compensation (start and end) | N m, N | R | `rl.reels.<side>.points[ramp_up,start|end]` | entered drive limits; the set tension (computed) |
| reach_run | `run_reached_time` | time the run speed is reached | s | R | `tl.phases[ramp_up].end_time_s` | — |
| reach_run | `crown_share` | crown when the run speed is reached, share of steady | 1 | R | `cr.by_end.friction_held.crown.ramps[ramp_up]` | — |
| reach_run | `bending_move_to_hot` | bending move from reaching run speed to the hot roll | N per chock | N | difference of two `cr` rows (one helper) | — |
| reach_run | `time_to_90_percent_bending` | time until the bending has moved 90 % of the way | s | N | interval of `cr` stack times | — |
| reach_run | `screw_move`, `roll_force` | at run speed (0 and the run force by construction) | m, N | R | `ss.states.<end>[u=run]` | entered maximum |
| run | run row of T.1 | (every row of T.1 for this pass) | | R | `setup_check.passes[label].rows`, `thermal_check` | as T.1 |
| run | `crown_run_end` | thermal crown at the end of the run | m | R | `cr...rows[steady,end]` | — |
| run | `bending_warm` | warm roll (steady start) | N per chock | N | as threading | entered bender range |
| slow_down | `trigger_radius` | entry coil radius at the slow-down trigger | m | R | `tl.slow_down_trigger.entry_coil_radius_m` (with height above core, wraps) | — |
| slow_down | `trigger_time` | time of the trigger | s | R | `tl.slow_down_trigger.time_s` | — |
| slow_down | `bending_hot` | bending at the trigger | N per chock | R | `cr...rows[steady,end]` | entered bender range |
| ramp_down | `ramp_rate` | slow-down rate, time, length | m/s², s, m | R | `tl.ramps.down`, `tl.phases[deceleration]` | — |
| ramp_down | `screw_schedule` | as speeding up, reversed (quasi-static: no memory) | m | R | `ss.states` (same states) | — |
| ramp_down | `bending_hot` | bending at the end of slowing down | N per chock | R | `cr...rows[deceleration,end]` | entered bender range |
| ramp_down | `reel_torque`, `tension_error` | start and end | N m, N | R | `rl.reels.<side>.points[deceleration,start|end]` | entered drive limits |
| quick_stop | `quick_stop` | reel torque and tension error at the stop rate | N m, N | N | `reel_budget.reel_point` at `u_run / recipe.stop_time_s` | entered drive limits |
| tail | `tail_speed_length` | tail speed and length | m/s, m | R | `tl.tail_speed_m_s`, `tl.phases[tailout]` | — |
| tail | `tail_force` | roll force at no entry tension, gauge held | N | R | `tail.states.<end>[fraction 0].held_gauge.force_n` | entered maximum |
| tail | `tail_screw_move` | screw move at no entry tension, gauge held | m | R | `tail.states.<end>[0].held_gauge.screw_move_m` | — |
| tail | `tail_gauge_change` | gauge change at no entry tension, screw held | 1 | R | `tail.states.<end>[0].held_screw.<response>` | — |
| tail | `tail_tolerance` | where the tail leaves the tolerance | share of entry tension | R | `tail.tolerance.by_end` | published tolerance |
| tail | `trough_threshold` | entry-span trough threshold | 1 | R | `tail.trough_threshold.rows` | — |
| tail | `tail_pinching` | tail pinching, fold-over, tail through the gap | — | X | not buildable without plant data [TR judgement] | — |
| tail | `press_board` | press board before tension is lost | — | X | plant practice [TR 1.3 (c)] | — |
| tail | `reel_torque` | at the end of the tail | N m | R | `rl.reels.<side>.points[tailout,end]` | entered drive limits |
| heel | `heel_wraps` | wraps left on the entry spool | wraps | R | `tl.coil.heel_wraps` (entered) | — |
| heel | `heel_length` | heel length (entry strip; exit-gauge equivalent) | m | R | `tl.coil.heel_entry_length_m`, `heel_exit_length_m` | — |

Counts per pass (the prototype's rows, with start and end points of the reel cells as separate
cells): 82; R 68, N 6, X 8. A state without the along-coil inputs reads `NEEDS_INPUT` naming the
`along_coil` keys (the timeline's `missing`), never a default (L20).

**What rests on the placeholder friction law** (owner's constraint; every sentence says so where
the cell is shown): the speed windows of 2.4 at the placeholder end; every speed-state cell at the
placeholder end (screw move, force, gauge change, temperature, main drive, largest ramp force);
the tail cells at the placeholder end; the crown and bending cells at the placeholder end (not
formed on either worked example: refused at low speed). Not resting on it: the pass search's gauges,
tensions and the run rows (all at the reference speed, where every end gives the case friction,
SPEC25 A6 (a)); the timeline, trigger and heel (kinematics); the reel cells (tension and inertia);
the friction-held end of every cell. With an entered `tribology.speed_law` its end is shown as one
more named end (SPEC25 A4 (e)); with a friction backed out of a logged force (SPEC26) the level is
that friction and the law still gives only the change with speed.

By package: **1** nothing (helpers); **2** the speed windows at the placeholder end (and at an
entered law's end) only; the count, the gauges, the tensions and every margin of the proposal are
at the reference speed and rest on the friction **level** (entered, backed out or from the
closure), which the opt-in friction levels vary; **3** nothing beyond what the set-up check of an
entered route already shows (its Part B is not run; its along-coil block has the placeholder end
as in SPEC25); **4** the cells listed above at the placeholder end, each named with its end; **5**
a comparison against such a cell is made per end and says which; **6, 7** presentation of the
above.

---

## Statuses (one place)

| block | statuses |
|---|---|
| `recipe.status` | `RECIPE_SCREENING_NOT_A_VERDICT` (with `mode`); sub-status `NOT_PROPOSED_NEEDS_INPUT`, `CHECK_DISAGREES_WITH_THE_SEARCH` |
| `search.status` | `PROPOSED`, `NOT_FOUND_ON_THE_GRID`, `NO_PASS_FROM_THE_STOCK`, `NOT_PROPOSED_NEEDS_INPUT` |
| speed window per end | `FOUND`, `NO_LIMIT_UP_TO_THE_END_OF_THE_RANGE`, `NONE_WITHIN`, `NOT_FORMED_LAW_REFUSED` |
| cell | `COMPUTED`, `NEEDS_INPUT`, `NO_MODEL`, `NO_VALUE_AT_ANY_END`; per end `COMPUTED`, `REFUSED` |
| comparison | `INSIDE_WINDOW`, `OUTSIDE_WINDOW`, `NO_WINDOW_COMPARED_WITH_THE_PROPOSAL`, `NOT_COMPARED_NO_MODEL`, `NOT_COMPARED_NO_VALUE` |

Every status has one plain sentence (L2); a test renders each.

## Limitations to register (area 2.15 "Recipe", R7)

| id | row (short) |
|---|---|
| L-RECIPE-01 | the search reads nominal roll-gap solves with the engine's model rule; the check reads the derived bites; where they disagree the result says so |
| L-RECIPE-02 | the search's rules are the tool's (flow stress interpolated in ln gauge or the entered law; one friction for every pass; tension shares of the route or entered; the reduction rule 0.60 of two listings); none is a mill's |
| L-RECIPE-03 | a gauge grid: routes between grid gauges are not seen; refinement measured |
| L-RECIPE-04 | blocking and marking tiers; the count under each is shown; a proposal within the limits the tool knows of is not a set-up for a mill |
| L-RECIPE-05 | speed windows per friction end, at a held gauge and tension; the placeholder law's end rests on an unfitted law; the window does not move the proposed speed |
| L-RECIPE-06 | the proposal is checked by the set-up check; the plant's route only at the search's level unless checked as "my passes" |
| L-RECIPE-07 | the state table inherits every along-coil limitation (L-COIL-RUN-01 to -07): quasi-static states, a prescribed ramp, the steel benchmark's clause |
| L-RECIPE-08 | the fixed no-model cells and why (TR judgement, TR ranks 7 and 8, no spray model) |
| L-RECIPE-09 | verification compares; a window exists only where a limit is entered or published |
| L-APP-15 | the app's added-time figure for "Propose passes for me" is measured once on the worked example |

Amended: L-SET-01 (the set-up path may check a proposed route), L-LIM-02 (the recipe's states),
L-COIL-RUN-02 (the timeline is the recipe's state clock), L-FRIC-01 (the search uses one friction
level; the friction levels are opt-in). `python3 -m physicroll.limitations --check
docs/limitations.md` must pass after every package.

## Run-time estimates (battery-foil route; CPU of one process here, unloaded about 0.7 to 1 of it)

| part | cost | how the fast path is reused |
|---|---|---|
| search, one tier set (36 steps) | 553 to 557 nominal solves, 47.6 to 49.8 s here; the battery-foil example's whole default search (greedy count for the record, three tier sets, per-pass details, the entered route) 64.0 s CPU and 813 solves | nominal solves only (`NominalPassStates`, the bite cache); no `diagnose` |
| further tier sets | 0 new solves (memoised) | — |
| per-pass detail (headroom, speed windows at two ends) | 216 to 226 solves, about 15 s | the same cache |
| a grid refined to 72 steps (only when the 36-step grid finds no route) | 1605 to 1649 solves, 139 to 166 s | the same cache; runs only for the tier set that needs it |
| friction levels (opt-in) | one search per level, about 40 to 60 s each | a new cache per level (other friction) |
| the check of the proposal | one set-up check: main run plus lean sub-states of the other passes (pool), as an entered route (mill-data proposal, four passes: 20.9 s CPU in the main process, 52.4 s wall with two workers here) | `diagnose(path='setup', lean=True)`, `per_pass_states` |
| the along-coil block, last pass | as SPEC25 A11: 12.7 s added to a quick run, 39.2 s to a detailed run (development machine) | unchanged |
| the state table and the comparison | under 0.1 s (reads results) | — |
| second roll start (opt-in) | about 27 s (SPEC25 A8 (h)) | the crown part only |

**The pass search never multiplies full engine runs**: it makes none; the proposal is checked by
one set-up run.

---

## E. End (after package 7)

1. On a separate worktree: the full suite as CI runs it on Python 3.10 and 3.12,
   `scripts/smoke.py`, `scripts/check_installed_wheel.py`; record the ten slowest modules; split
   any above 50 s.
2. Regenerate every artifact pair (the recipe demo added); `verify_additive.py` against the commit
   before package 1: added keys only (`setup_check.recipe` not supplied in the results that carry
   `setup_check`); scores, standings, ranks, leaders identical.
3. `python -m physicroll.limitations --check docs/limitations.md` exits 0.
4. Gap study rows (R9).
5. `verify_tests.sh` (docs/dev copy, by the owner) names `test_recipe_nominal`,
   `test_recipe_search`, `test_recipe_check`, `test_recipe_record`, `test_recipe_verify`,
   `test_band_report_recipe`, `test_band_app_recipe`; SPEC24's
   `test_verify_helper_lists_every_module` extends its glob to `tests/test_recipe_*.py`.
6. The app consolidation pass of SPEC24 E.7 for the new choice, fold, card and state table.
7. PR description: one line per package; that nothing feeds the shortlist; that a proposal is a
   set-up within the limits the tool knows of, checked by the set-up check, from a screening model
   on synthetic data; the tiers and the count under each; what rests on the placeholder law; the
   out-of-scope list; the open points with the defaults taken; that nothing was compared with a
   mill.

## O. Open points (each with the default this brief implements)

| # | point | default implemented | alternative |
|---|---|---|---|
| O1 | What the recipe proposes for speed | the reference speed of the route (nearest exit gauge) with its window per friction end beside; no speed is proposed from the window | propose the highest speed within the blocking limits at the friction-held end (on the mill-data scenario the roll-speed limit, 25 m/s, far above plant practice of 490 to 700 m/min [PK-S16 FT]: the tool has no model of the quality limits that set plant speeds) |
| O2 | The split among routes with the fewest passes | equal reductions (one of the criteria of P4-ABB09; the research's "sensible" route, P4R 4.2; a plant route of 48, 37, 41, 40, 40 % is close to it) when within the blocking limits, else the grid route with the largest smallest margin | the largest smallest margin always (heavier sheet passes and lighter foil passes on both examples, section 0 item 3), or least rolling time, equal force or equal power (P4-ABB09) |
| O3 | Which tiers block | entered mill limits and published product limits; the model range and the herringbone band mark | the model range blocks (owner rule 7 says it marks; on both examples it changes nothing at 18 µm); the herringbone band blocks (6 passes) |
| O4 | The entered reel minimum in the proposal | the tension is moved onto it (86.8 MPa exit on the last pass of the mill-data proposal) and the move is said | reported only, as P4R R3 (the count with the minimum reported only is in `r01`); P4R open question 4: is the rewind minimum of 1875 N real? |
| O5 | Friction of the proposed passes | the case pass's friction (entered, backed out or from the law) on every pass | per pass the friction backed out of the plant route row with the nearest exit gauge (SPEC26), when forces are logged |
| O6 | Coil temperature rule | the published 80 °C (coil leaving the final pass) on every pass of a collector product, as `thermal_check` does | 90 °C (recipe rule 1, P4R C5); or the final pass only. Also: give `battery_collector_foil` a `softening_in_coil` row in the set-up table (a catalogue change, declared) |
| O7 | Speed windows | reported per friction end, not used | used to move the proposed speed into the window at every end that gives one |
| O8 | Full check of the plant's route | at the search's level in the same run; a full check is "Use my passes", one more run | run both routes through the set-up check in one result (doubles the cost) |
| O9 | Profile hand-over between passes | out of scope | its own brief (sequential sub-states, the exit profile of pass k as the entry profile of pass k+1) |
| O10 | Warm roll | one roll start per run (as entered, cold by default); the warm cells read "needs this input" | both starts always (about 27 s more) |
| O11 | Result contract | the band result dict (`setup_check.recipe`) | the v1 `RunSpec` / `ResultBundle` (P4R open question 11) |
| O12 | States for every pass | the last checked pass (`states_for: 'last'`) | every checked pass (SPEC25 O5: about 8 to 15 min with four workers) |
| O13 | Product gauge from the product | the user's value, prefilled from the catalogue's gauge in the app, origin "from the product" | required as typed |
| O14 | The thickness tolerance in the search | not a tier: the set-up check reports the gauge budget of the proposed route (on the mill-data proposal the last pass reads 7.58 % / 4.96 % against ±3 %, worse than the plant route's 6.64 % / 3.76 %; its last pass is heavier, 48.7 % against 40 %, which is the likely cause, inferred and not measured) | the last pass's budget as a blocking tier: one derived bite per candidate last pass (about 12 to 16 candidates on a 36-step grid), with the carry-in of the earlier passes taken from the equal split; the route would then trade reduction on the last pass for a lighter one |
