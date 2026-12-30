# Working material for the coverage-gap implementation

These are the working briefs and prototypes for implementing
[simulation-coverage-gaps.md](../../simulation-coverage-gaps.md), section 8, phases 0 to 3. They
are kept in the repository so the work can be resumed from a fresh checkout. They are working
documents, not maintained ones: the maintained description of what was built is
[band-diagnosis.md](../../band-diagnosis.md) and the implementation-status section of the gap
study. Whether this folder stays in the final pull request is to be decided when it is opened.

## Files

| File | What it is |
|---|---|
| `SPEC-house-rules.md` | House rules every brief refers to (its section 0). |
| `SPEC17.md` | Phase 0 brief: nine packages. |
| `SPEC18.md` | Phase 1 brief: twelve packages (amended 2026-11-20 after the equation research; its header lists the changes). |
| `SPEC19.md` | Phase 2 brief: fifteen packages. |
| `SPEC20.md` | One inserted package: four corrections of the grinding rules, from `docs/research/band-screening-2026-11/roll-grinding.md`. |
| `SPEC21.md` | One inserted package: the register of limitations and exceptions, `docs/limitations.md`, with its generator and tests. |
| `SPEC22.md` | One inserted package: spray header step 1 (nozzle footprint, pattern width, flow exponent, a realistic-header demo), from `docs/research/band-screening-2026-11/spray-nozzles.md`. |
| `SPEC23.md` | Phase 3a brief: eleven packages (mill limits, the roll stack with the closed gap, strip coupling, tilt, roll ends and edges, spray rows, two recipe rules, the app), with the rules drawn from the review of Phases 0-2 and the reviewer's amendments at its head. Its prototypes are in `prototypes/phase3a/` (`p3a/` the planner's, `p3r/` the research prototypes re-run); inside the brief they are named by their scratch paths `s30/p3a` and `s30/p3r`. |
| `SPEC24.md` | Phase 4a brief, "set-up check": ten packages that turn the existing models round with no new physics (catalogue limits for all 27 products, a reject register, a fast path through the engine, the per-pass reject table, every pass, product targets and the gauge-tolerance check, sensitivities and operating windows, speed, the report, the app's front screen and set-up path). Section R carries the rules and seventeen review lessons; the planner's prototypes are in `prototypes/phase4a/`. |
| `SPEC25.md` | Phase 4b brief, "along the coil": nine packages after Phase 4a (a steel benchmark of the speed effect and a selectable friction-against-speed law, the coil timeline, speed states through the coil, an optional bearing oil-film term, the reel torque and tension budget, crown and bending along the coil, a tail estimate, the report block, the app card). The planner's prototypes are in `prototypes/phase4b/`. |
| `SPEC26.md` | An addition after Phase 4b: friction backed out of the roll force a mill logs, per route pass (three packages: engine, set-up check, app). The owner's decision on the flow stress of a route row (an estimated figure through an explicit action) is amendment A3. The planner's prototypes are in `prototypes/route-friction/`. |
| `SPEC27.md` | The recipe, after SPEC26: propose a set-up and check it (seven packages: public nominal-state helpers, the pass search over a log gauge grid with what binds each choice and the speed window per friction end, propose-then-check through the set-up check, the recipe record per pass and per state of the coil, verification against the plant's recipe, the report part, the app's "Propose passes for me" choice and state table). Planned against `221bd04`; built and merged (pull request #28). The planner's prototypes are in `prototypes/recipe/`. |
| `SPEC28.md` | The guided app made stable and interactive, with a Windows installer (packages 1 to 10 built; 11 to 14 later): the app frozen and installed on the Windows runner, browser tests in CI, the contract between the plain layer and the page, connection and runs, page robustness and access, the clickable prototype the owner chose from, the installer, a data sheet to take to the shopfloor, typed values and chart descriptions, interactive tables with the set-up view choice, and every chart on a vendored ECharts build. The owner's choices and what was built differently are amendments A1 to A10 at its end. |
| `frontend-and-installer-options.md` | The study behind `SPEC28.md` (2026-12-06): ways to make the app stable, interactive and installable, with three small trials; moved here as SPEC28 open point O19 says (its screenshots are not committed). |
| `SPEC29.md` | Thin gauges, the doubled pass, literature values and mixed spray headers (nineteen packages, all built): the gauge floors, force records by gauge, thermal and flow-stress references, the published stack law, a published set-up force model as a reference record, two catalogue products, mixed nozzle spacing and typical headers, the roll gap to an 8 µm strip at two friction values, the doubled pass as one strip of twice the gauge with its rule rows, gauge noise, anneal steps, reference bands for the spray coefficient, and the app side of all of it. What was built differently, and the research re-reads, are amendments A1 to A4 at its end; the end steps are A5, and the fourth recorded exception to "additive only" is A6, the fifth A7, the sixth (engine texts corrected at the source) A8 and the seventh (the recipe's herringbone band only where it applies, and the last old engine words) A9. |
| `SPEC30.md` | The machine as it is (thirteen packages, all built): seven items of the audit [idealisations-against-real-mills.md](../../research/band-screening-2026-11/idealisations-against-real-mills.md) whose inputs a process engineer can supply (wait times between passes, results made with flat rolls, a roll-set record with two backup rolls, the rolls the strip turns in the reel budget, a spray header fed from one end and the full-length roll model beside the set-up rows, a coil that is not solid, a start after a standstill), and the thirteen idealisations the register did not list; the app side of all of it; and an eleventh worked example, the battery-foil mill as it is (`scenarios/band_diagnosis_machine_today.json`). What was built differently, and the end steps, are amendments A1 to A5 at its end. The planner's prototypes are in `prototypes/real-machine/`; the audit's scripts in `prototypes/idealisations-audit/`. |
| `docs-restructure-plan.md`, `docs-restructure-tier1-moves.tsv` | A plan for reordering the documentation, and the file moves of its first tier. Not acted on. |
| `ux-review-2026-11.md` | A review of the guided app's interface on desktop and phone (both ways in, the result pages, the second step, the "Along the coil" card, errors, keyboard): the ten changes that would help most, the remaining findings, what to keep, and plain bugs. Input to the interface fixes; not yet acted on. |
| `research_phase1_equations.md` | Literature research for Phase 1 (source prefix `E`). Moved by Phase 1 package 1 to [phase1-equations.md](../../research/band-screening-2026-11/phase1-equations.md); no longer in this folder. |
| `prototypes/` | The planners' and the researcher's scratch scripts. Prototypes, not specifications; where they differ from a brief, the brief holds. Inside the briefs they are named by their original scratch folders: `s21` is `prototypes/phase0`, `s23` is `prototypes/phase1`, `s24` is `prototypes/phase1-research`, `s25` is `prototypes/phase2`. |
| `prototypes/phase4-research/` | Scripts of the two Phase 4 research reports ([literature](../../research/band-screening-2026-11/phase4-literature.md), [repository side](../../research/band-screening-2026-11/phase4-repo-and-framing.md)): `literature/p4_checks.py`, and under `repo/` the sensitivity runner, the pass-count search and the coil sweeps with their tables and logs in `out/`. They import `physicroll` and private names of it as it was at the end of Phase 3a. |
| `prototypes/recipe/` | The SPEC27 planner's prototypes, run on the current code with every private engine name reached through `rc_common.py`: the pass search (`r01_pass_search.py`: tiers of limits, greedy against the grid search, what binds, speed windows per friction end, friction levels, grid refinement; battery-foil example and mill-data scenario), the check of the proposed route through the set-up path (`r02_verify_route.py`), the state table thread to heel assembled from the along-coil block with the verification mechanics (`s01_state_table.py`; F2 of the committed demo, F1 of the mill-data scenario run live), and the cost of one nominal solve (`t01_solve_cost.py`). Outputs (`.out`, `.json`, `.md`) beside each; times measured while another batch used all four cores. |
| `prototypes/equation-audit/` | An audit of which formulas of `docs/band-diagnosis.md` are implemented, executed and able to change a result (report, table, method and scratch scripts). Completed on 2026-12-05. Its proposed actions are on hold. |
| `prototypes/product-requirements-research/` | The arithmetic scripts of the two product-requirements reports ([foil](../../research/band-screening-2026-11/product-requirements-foil.md), [strip](../../research/band-screening-2026-11/product-requirements-strip.md)). |
| `prototypes/transitions-research/` | Check scripts of the [transitions research](../../research/band-screening-2026-11/transitions-models-and-open-data.md). |
| `prototypes/interactive-results/` | The clickable prototype of SPEC28 package 6: three result screens with the proposed table and chart interactions, one chart drawn by hand, with uPlot and with ECharts (`index.html`; data made by `make_data.py`). The owner chose from it on 2026-12-06 (SPEC28 amendments A1 to A5). |
| `prototypes/thin-foil-lowest-gauge/`, `prototypes/thin-foil-4-to-8-micron/` | Check scripts of the two thin-foil research notes ([lowest gauge](../../research/band-screening-2026-11/thin-foil-lowest-gauge.md), [4 to 8 µm](../../research/band-screening-2026-11/thin-foil-4-to-8-micron.md)) behind SPEC29, with their outputs. |
| `prototypes/literature-second-pass/`, `prototypes/literature-reread/` | The gap ledger, harness and results of the [second literature pass](../../research/band-screening-2026-11/literature-second-pass.md), and the scripts and digitised points of the re-reads of SPEC29 amendment A1 ([literature-reread-steps.md](../../research/band-screening-2026-11/literature-reread-steps.md); the stack law of L2-OND20 among them). |
| `prototypes/real-machine/`, `prototypes/idealisations-audit/` | The SPEC30 planner's prototypes (`rm*_*.py`, shared helpers in `rm_common.py`, output `real_machine.out`, cited `[RM n]` in the brief) and the scripts of the [idealisations audit](../../research/band-screening-2026-11/idealisations-against-real-mills.md) (`ia_runs.py`, `ia_checks.py`, output `ia_audit.out`). None of them writes into the repository; those that run the engine import `physicroll` read-only. |
| `prototypes/what-else-research/`, `prototypes/beyond-band-diagnosis/` | Check scripts of the two notes on what else the tool could simulate ([what-else-to-simulate.md](../../research/band-screening-2026-11/what-else-to-simulate.md), [beyond-band-diagnosis.md](../../research/band-screening-2026-11/beyond-band-diagnosis.md)). |
| `../../../packaging/echarts/` | Outside this folder: the recipe of the vendored chart library (SPEC28 package 10.2): `build.py` runs `npm ci` and esbuild on `entry.js` and writes `physicroll/_resources/vendor/echarts.min.js` (ECharts 6.1.0, a custom build of 701,191 bytes); `build.py --check` rebuilds into a temporary folder and fails when the result differs from the committed file. Node is needed only for this, never to build or run the app. |
| `../../../packaging/three/` | Outside this folder: the recipe of the vendored 3D library (issue 97, the 3D view; the written exception is SPEC28 A13), made the same way: `build.py` runs `npm ci` and esbuild on `entry.js` and writes `physicroll/_resources/vendor/three.min.js` (three.js 0.183.2 from the npm registry, the parts the view uses, 519,569 bytes, SHA-256 `3a7ba10c…eca107`, pinned in `tests/test_band_app_3d.py`) with `three.LICENSE` (MIT); `build.py --check` fails when the committed file differs. The page loads it only when the 3D view is turned on. |
| `app-page-sources/` | The guided app's page sources (script parts `0*.js`, `app.css`) and `build.py`, which joins them into `physicroll/band_app_assets.py` (needs `node` for a syntax check). The built file is what the package ships; change the sources and rebuild, do not edit the built file. |
| `verify_additive.py` | Compares the working-tree artifacts with the last commit and reports added, grown, changed and removed paths. Run from the repository root. |
| `verify_tests.sh` | Runs the band test modules in eight parallel groups (group g the SPEC29 modules, group h the SPEC30 modules) and the smoke script; every `test_band_*`, `test_setup_*`, `test_reject_*`, `test_coil_*`, `test_along_coil*`, `test_recipe_*`, `test_thin_*`, `test_spray_layout*`, `test_literature_*` and `test_real_*` module must be named in it (`tests/test_setup_check.py`). Run from the repository root. |

## Status

The commit history of the branch is the record of which packages are done. Briefs: Phase 0
`SPEC17.md`, Phase 1 `SPEC18.md`, Phase 2 `SPEC19.md` (it still names Phase 1 packages by their numbers
before the amendment; the mapping is in `SPEC18.md` section 5);
Phase 3a `SPEC23.md` (Phase 3b is not planned); Phase 4a `SPEC24.md`; Phase 4b `SPEC25.md` (built after 4a); `SPEC26.md` (built after 4b); `SPEC27.md` (built after SPEC26); `SPEC28.md` (packages 1 to 10
built; package 11 and later not built; its end step E.7 is closed: the owner keeps every
result control, amendment A12); `SPEC29.md` (all nineteen packages built, after and beside SPEC28; amendment A13
checks the double pass as an estimate);
`SPEC30.md` (all thirteen packages built, after SPEC29).

Decisions taken on the open decisions of `SPEC17.md` section 3: all as the planner chose. In
addition, the flag `MODEL_BAND_BELOW_SHAPEMETER_THRESHOLD` stays set in the battery-foil demo (the
brief's sentence that no conditional flag is set there was wrong).

## The app's name and front page (issue 99)

The app was renamed from "Band Screening" to **PhysicRoll**, "Screening for aluminium cold and foil
rolling". The name and its standing lines are in `physicroll/app_name.py` only; the page reads them
from `/api/meta` (`engine.app`). Module, schema and API names, the program file, the installer's
`AppId` and mutex, and the stored formats did not change. The front page was rebuilt with the same
two ways in: the kinds of fault as buttons (from the question `fault_kind`), and what a set-up check
covers (`band_plain.SETUP_COVERS`). The briefs in this folder keep the earlier name as written.

## Standing requirement for the guided app (owner, 2026-11-20)

The app must stay streamlined and simple as the gap add-ons are attached, and its outputs (graphs,
tooltips, other visualisations) must be good and clear to look at: people should want to use it.
Every app package, and one consolidation pass before the pull request, is held to this:

- The default path stays the three input steps and the result. Nothing an add-on needs is asked
  on the default path.
- Add-on inputs sit behind progressive disclosure, grouped by what the person has (a flatness
  roll, a thickness gauge, a temperature scan, a roll grinder report, pass records, oil data),
  one line per group when collapsed, showing whether it is filled in.
- Add-on results appear only when their input was given, and all use one card pattern: one
  sentence saying what it means, one chart, one "how to read this" line, details collapsed.
- Charts share the strip's width scale where they show the width, have labelled axes with units,
  label lines directly where they can, use a palette that survives colour blindness and both
  themes, and give the exact value with its plain meaning in a tooltip on hover and on keyboard
  focus.
- Technical terms carry a plain-word tooltip the first time they appear on a screen.
- Desktop and phone screenshots of every new or changed screen are reviewed before the package
  is accepted.
