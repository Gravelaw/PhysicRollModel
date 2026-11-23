# Phase 4, repository side: what the code can compute toward a product-first recipe, and a first worked framing

Written 2026-11-23 for the owner's Phase 4 decision, before anything of Phase 4 was built; the
literature side is in [phase4-literature.md](phase4-literature.md). The repository was read and
run at commit `c075486` (the end of Phase 3a), not changed. The scripts the report calls
`prototypes/...` are in `docs/dev/gap-implementation/prototypes/phase4-research/repo/`, with
their tables and logs in `out/` there; the full engine results of the single runs (about
600 kB each) are not kept. The appendix lists errors found in the repository; see the README of
this folder for which are corrected.

**Status of every number here.** Nothing in the repository has been compared with plant data,
and nothing in this report has either. The mill is the synthetic mill of
`scenarios/band_diagnosis_mill_data.json`; its limits come from sales listings; the roll
drawing, the reels and the coil cooling inputs are assumed. A number in this report is what
the repository's models give for those inputs. It is not a prediction for any mill, and a
pass "inside the limits" is inside the entered numbers only.

**Tags.** `[computed, prototypes/<script>]`: produced by that script through the repository's
code. `[repo: <path>]`: read from a committed file. `[derived]`: worked out here, with the
working shown. Engine names of inputs and results are in backticks.

**Passes.** F1 is the pass 50 → 30 µm at 13 m/s, F2 the pass 30 → 18 µm at 10 m/s; both are
rows of the scenario. "Pointwise" and "kernel" are the engine's two estimates of the tension
feedback; both are carried.

## The findings that matter most

1. **The repository can answer the product-first question for the steady middle of a coil
   and not for its two ends.** The band engine has, per pass, the roll gap, film, heat, roll
   temperature, roll stack with kiss, mill-limit margins, two recipe rules and gauge
   sensitivities (Part 1: 20 capabilities). All are steady. There is one true transient that
   matters for a recipe, the roll temperature under a given heat history. Threading and
   tail-out have no model in either line; the v1 line has the phase names and a recipe data
   contract for them and evaluates only the phase `steady`.

2. **Pass count: 4 passes from 260 µm to 18 µm under the base rules, against 5 in the
   scenario; 3 to 5, or no answer, over the friction range.** With friction 0.03 the greedy
   search gives 260 → 104 → 41.6 → 18.5 → 18.0 µm, or four equal reductions of 48.7 %
   `[computed, prototypes/p06_pass_count.py]`. What decides is the reduction cap (a rule) on the
   sheet passes and the engine's own credibility range for the foil roll gap on the third
   pass. The mill limits of the record do not bind: the largest force is 46 % of the limit.
   At friction 0.02 the answer is 3; at 0.05 the roll-gap models reject passes and the search
   stops short of 18 µm in three of four flow-stress cases. The count is an output of the friction and flow-stress assumptions (Part 4).

3. **The v1 schedule search is a usable enumerator with too few constraints.** Driven by the
   band engine's roll gap it returns one pass of 64 % from 50 to 18 µm when it has only its
   six maxima, and the plant's two passes once the temperature rule and the credibility range
   are added `[computed, prototypes/p06b_v1_search_adapter.py]`. Its packaged oracle stops at
   300 µm.

4. **House 3 can be filled from the engine by finite differences, and the two step sizes
   agree.** 2 × 93 re-solved states, none failed (Part 3). In the roll gap the elasticities
   are 1.5 to 3: force -2.3 against the exit gauge, +2.0 against flow stress, +1.6 against
   friction on F1; -2.9, +2.7, +2.2 on F2. The kiss force is the outlier: -11.9 against the
   exit gauge, +9.7 against flow stress, +8.0 against friction on F1, because the kiss there
   is near its threshold (12 µm of ground camber opens the gap).

5. **Gauge at a held screw position follows friction and flow stress, hardly the tensions.**
   Re-solved elasticities on F2: +0.73 friction, +0.92 flow stress, +0.60 entry gauge, -0.04
   entry tension, -0.14 exit tension `[computed, prototypes/p05_constant_gap.py]`; they equal
   the engine's linearised `foil_gauge_control` values to the third digit. A ±3 % tolerance is
   used up by a 4 % friction change. With the stack's kiss stiffness beside the strip all
   fall to 0.68 (F2) or 0.73 (F1) of that: the engine has both and uses the open-gap one.

6. **The two feedback levels disagree ten-fold on the flatness error and agree on the
   bending set-point.** Low-order flatness at zero bending: 305 against 2874 I-units on F1,
   159 against 1246 on F2. Bending that flattens it: 118 against 121 kN per chock on F1, 303
   against 306 on F2. A recipe can take the set-point from the model as it is; the margin
   around it cannot be given until the level is known. On F2 with flat rolls the set-point is
   97 kN from the end of the bending range and moves 10 kN per chock per per cent of flow
   stress.

7. **Along a coil the strongest coupling that does not rest on the friction slope is thermal
   crown against bending and kiss.** The crown reaches 26 % of its steady value at the end of
   a 75 s ramp and 95 % after 17 minutes `[computed, prototypes/p07_coil_sweep.py]`. Between a
   cold and a hot roll the bending for a flat profile moves by 79 kN per chock on F1 and 52
   on F2, and the kiss force on F1 falls five-fold `[computed, prototypes/p11_states_along_coil.py]`.
   The ground camber is worth more than either: about 27 µm on radius needs no bending on F1.

8. **Everything about the ramps in the roll gap rests on a placeholder, and at thread speed
   the default foil model has no answer.** With the engine's friction law the exit gauge at
   a held screw position is 31 % thicker at 2 m/s than at 13 m/s on F1; a 10 % tension trim
   covers a speed change of 1.3 %. Somewhere between 2 and 1 m/s on F1 and between 4 and
   2 m/s on F2 the mattress model starts to reject the pass; the half-space model gives 10 MN and 24 MN at thread
   speed, above the 5.97 MN limit. Reel inertia in a ramp is 7 to 44 % of the tension force
   on F1 and up to 70 % on F2 with the assumed reels; no drive model exists to check it
   against (Part 5).

9. **Many empty cells of the houses are empty because of the model, not the physics.**
   Temperature never reaches flow stress or film; bending, camber and entry crown never
   reach force or gauge; with friction as entered, speed, oil and roughness never reach the
   roll gap; the strip's share of the heat has no speed in it, so the coil temperature of
   recipe rule 1 does not move with speed (Part 3.4). A house built from this engine must mark
   these cells.

10. **Of 38 reject classes the documents name, 9 have a margin for every pass, 17 for the
    case pass only, 11 nothing.** The properties the product is sold on (tensile strength,
    elongation, pinholes, surface, wettability) are in the last two groups or are rule checks
    on an input (Part 6). Of 162 register rows, 8 block a product-first calculation outright
    (a ninth for a tandem mill) and 2 more block a prediction of the speed effect (Part 2).

One defect with a numerical effect was found in passing: the roll power of `mill_limits`
steps up by half where the forward slip crosses 0.5 (appendix).

## Part 1. Inventory: what exists that a product-first calculation needs

Two lines live in one package. They share three things: the slab kernel `slab._solve_grid` (the band engine's sheet roll gap calls it inside its own flattening loop), the `Scenario` record and the power hardening law `[repo: physicroll/chatter.py lines 69-70, 284; physicroll/band_process.py lines 44-46]`. Nothing else is shared.

- **The band engine** (`physicroll.band_diagnosis.diagnose(case)` and the modules it calls). One
  stand, one case pass in full, every other pass as a row of `schedule`. Sheet gauge down to
  8 µm exit gauge. It is a forward screen: the passes are inputs.
- **The v1 line** (`physicroll.workflows.run_workflow(RunSpec)`, command
  `python -m physicroll --run-spec ...`). A checked slab solver with a hardening state carried
  from pass to pass, a finite schedule search, an operating-phase data contract and three
  transient kernels. Its public workflows refuse an exit gauge below 300 µm and a reduction
  above 50 % `[repo: physicroll/model.py lines 49-52; physicroll/schedule.py lines 63-66]`.

Run times are wall times on this machine while a four-process test suite was running; read
them as upper values. "Steady" means one steady operating point per pass.

### 1.1 Band engine

| # | capability | entry point | inputs it needs | what it returns | run time | valid range (as coded) | steady only? |
|---|---|---|---|---|---|---|---|
| E1 | whole screen of a case | `band_diagnosis.diagnose(case)`; case files `scenarios/band_diagnosis_*.json` | pass, material, stand, spans, schedule rows, optional sections | one result dict: `bite`, `process`, `width`, `mill_limits`, `recipe_checks`, `foil_gauge_control`, `chatter`, hypotheses | 44 s for the mill-data case as committed, 20 s for the reduced recipe case of this report `[computed, prototypes/p00_time_baseline.py, p02_base_run.py]` | one four-high stand; exit gauge 8 µm or more | yes, plus the transients named in rows E7, E12, E13, E16 |
| E2 | sheet roll gap (slab with circular flattening) | `chatter.derive_bite_response`; nominal solve `band_diagnosis._BiteCache.state(pass, 'hitchcock')` | gauges, width, roll radius, mean flow stress, one friction value, two tensions | force, forward slip, torque, contact length, six sensitivities | 0.07 s per nominal solve `[computed, prototypes/p12_solve_timing.py]` | exit gauge 20 µm or more; reduction 2 to 65 %; flattened radius at most `max_radius_ratio` (1.5 in the scenario) × the roll radius `[repo: physicroll/chatter.py lines 128-130, 152-162]` | yes |
| E3 | foil roll gap, experimental mattress model | `foil_bite.solve_mattress_bite`; `_BiteCache.state(pass, 'mattress')` | as E2 plus roll modulus | as E2 plus slip dissipation | 0.03 s (F1), 0.03 s (F2) per nominal solve `[computed, prototypes/p12_solve_timing.py]` | exit gauge 8 µm or more, reduction up to 65 %; flagged "extended" below 20 µm and above 50 %; 0.42 of the one published reference load `[repo: docs/limitations.md L-BITE-02, L-BITE-12]` | yes |
| E4 | foil roll gap, reduced half-space model | `halfspace_bite.solve_half_space_bite`; case option `model_options.bite_model: half_space` | as E3 plus strip modulus | as E3 plus analytic friction and flow-stress derivatives | 1.04 s (F1), 1.47 s (F2) per nominal solve `[computed, prototypes/p12_solve_timing.py]` | same floor; loads 43 to 111 % above the mattress loads on the battery-foil demo `[repo: docs/simulation-coverage-gaps.md section 11 row BT-G1]` | yes |
| E5 | oil film, film ratio, friction closure | `bite_tribology.friction_at_speed`; `band_process.friction_section`, `friction_curve` | oil viscosity and its temperature and pressure coefficients, roughness, speeds, inlet angle, oil inlet temperature | `film_thickness_m`, `film_ratio`, `computed_friction_coefficient`, slope against speed | milliseconds | smooth isothermal inlet; placeholder closure, not fitted to any mill; only its slope is used `[repo: docs/limitations.md L-FRIC-01, L-FRIC-05]` | yes (a curve against speed) |
| E6 | pass heating and heat partition | `bite_tribology.pass_heating`, `heat_partition`; `band_process.heating_section` | flow stress, gauges, speed, friction power from the roll gap, entered strip heat share (or the computed one, opt-in) | `exit_temperature_k`, bite heat, heat to each roll, computed strip share | milliseconds after the bite | lumped strip; no loss between roll gap and coil `[repo: L-HEAT-04, L-HEAT-06]` | yes |
| E7 | work-roll temperature and thermal camber | `roll_thermal.steady_state`, `roll_thermal.simulate`, `ControlledRun`; `roll_skin.surface_cycle`, `time_scales` | roll properties, spray header (or rows), spray coefficient, bite heat, roll heat share, coolant temperature, valve levels in time | temperature field, `radius_growth_m`, `thermal_crown_m`, stripes, histories | steady state 0.07 s, a 46 min coil with ramps 0.8 s, on a 10 mm × 12 cell grid `[computed, prototypes/p07_coil_sweep.py]` | circumferential mean; inputs are the spray coefficient and heat share `[repo: L-HEAT-01, L-HEAT-02]` | **no: a true transient** for heat and valve histories that are given |
| E8 | strip shape chain (local bands) | `strip_shape`, `band_width.width_section` | roll radius deviation across the width, bite sensitivities, tensions | I-units at four feedback levels, in-mill and after-release band states | part of E1 | local roll deviation up to 1 mm; two feedback estimates a factor 10 apart at foil gauge `[repo: L-SHAPE-02, L-SHAPE-19, L-SHAPE-20]` | yes |
| E9 | roll stack with roll kiss | `roll_stack.solve_stack`, `solve_full_stack`; `band_roll_stack.section`; case option `width_model.roll_stack` | bearing and bender centres, barrel lengths, cambers, bending, entry profile, the case bite | loaded gauge profile, crown, edge drop, kiss force, kiss stiffness, bending influence, bending for a flat low-order profile, kiss onsets | 0.25 s per half-model state, 1.2 s full length `[repo: docs/dev/gap-implementation/SPEC23.md amendment A8]`; 18.5 s of a profiled 107 s run `[computed, prototypes/p01_profile.py]` | **the case pass only**; symmetric four-high; strip law linear about the case bite (10 % range) `[repo: L-SHAPE-21, L-SHAPE-23]` | yes |
| E10 | mill limits per pass | `mill_limits.section`, `pass_quantities`, `pass_checks`; case option `mill_limits` | the limit record; nominal bite states | per pass force, torque, power, speeds, reel forces with margins and statuses; case-wide sizes; bending margin with E9 | milliseconds after the bites | a rule check against entered numbers; one steady speed per pass `[repo: L-LIM-01, L-LIM-02]` | yes |
| E11 | two recipe rules | `recipe_rules.section`; case option `recipe_checks` | coil temperature (entered or from E15), product, final gauge | softening statuses; pinhole acceptance limit by gauge and grade | milliseconds | look-ups; no kinetics, no pinhole model `[repo: L-MAT-11, L-DATA-13]` | not applicable |
| E12 | gauge sensitivities and the tool's own gauge loop | `foil_gauge.foil_gauge_section`; case option `foil_gauge_control` | gap mode, gauge distance, tension loop bandwidth, trim limit, optional reels | `dh/d(tension, friction, flow stress, entry gauge, speed, oil temperature)` at constant force and at position control, with the stack's kiss stiffness beside; loop margins; a 20 s step response; reel ripple | part of E1 | open-gap bite; speed effect rests on the placeholder slope `[repo: L-DYN-09, L-DYN-10, L-DYN-11]` | linear; the step response is a time run |
| E13 | chatter | `chatter.critical_speed`, `chatter.simulate`; `band_process.speed_consistent_critical_speed` | stand masses and stiffnesses, spans, bite sensitivities | critical exit speed with and without the damping heuristic, a time trace | part of E1 | linear; one symmetric mode `[repo: L-DYN-01 to L-DYN-04]` | linear stability, one speed scan |
| E14 | reels on spans | `foil_gauge.reel_section`; `mill_dynamics.reel_inertia_kg_m2` | coil and core radius, motor inertia, run-out | reel inertia, coil-on-span frequency and damping, tension and gauge ripple per revolution | part of E1 | linear; an ideal regulator; no torque limits `[repo: L-DYN-12]` | frequency response only |
| E15 | coil temperature after winding | `band_width.coil_temperature_section`; case option `width_model.coil_thermal` | surface coefficient, ambient, strip conductivity, gap between laps | winding temperature (the strip exit temperature, an upper bound), cooling curve, time above each limit | part of E1 | 1-D radial × axial cooling `[repo: L-COIL-07]` | a cooling transient of the finished coil |
| E16 | flatness loop, zone step test | `flatness_control`, `band_width.flatness_control_section` | shapemeter, valve dwell times, optional bender from E9 | settled or not, valve events, residual | slow (left out of the mill-data demo to keep it short `[repo: scenarios/band_diagnosis_mill_data.json notes]`) | the tool's own control law `[repo: L-LOOP-01]` | a time run on E7 |
| E17 | winding, coil ridge, spans | `wound_roll`, `strip_shape.span_lateral_stress`, `band_width._troughs` | stack law of the wound foil (no default), roller alignment | lane pressure, build-up factor, trough and wrinkle thresholds | not timed | stack law is a required input with no aluminium data `[repo: L-COIL-09]` | steady |
| E18 | flow stress along a route | `band_process.flow_stress_section`; case option `hardening` (laws `power`, `voce`, `tome_voce`; `band_cli --fit-hardening`) | hardening parameters (never defaulted), prior strain | mean flow stress per pass; replaces the entered values when asked | milliseconds | no parameter set per alloy group; no recovery `[repo: L-MAT-04]` | not applicable |
| E19 | product catalogue and material proposal | `band_products`; `band_diagnosis._product_check`, `_material_selection`; `band_survey` | `material.product`, the pass list | published ranges per product (gauge, reduction per pass, speeds, roughness, tolerances, pinholes), nearest published schedules, grade by gauge band | milliseconds; the survey runs one synthetic final pass per product | a literature survey, not plant data `[repo: L-DATA-05]` | not applicable |
| E20 | measuring devices | `band_sensors` | shapemeter zones, gauge spot and lag | what a shapemeter and a thickness gauge would show | part of E1 | zone mean and first-order lag only `[repo: L-MEAS-01, L-MEAS-04]` | steady / linear |

### 1.2 v1 line

| # | capability | entry point | inputs it needs | what it returns | run time | valid range (as coded) | steady only? |
|---|---|---|---|---|---|---|---|
| V1 | checked pass and checked schedule | `workflows.run_checked_spec`; `checked_schedule.run_checked_schedule`; `scenarios/v1_checked_pass.runspec.json` | per pass a full scenario, a hardening law, an initial material state, optional heat boundaries, optional six equipment maxima | force, torque, roll power, slip, exit temperature (with the energy ledger), equipment checks, material state after each pass | 0.1 s `[computed, prototypes/p08_v1_timing.sh]` | exit gauge 300 µm or more, reduction at most 50 %, `h0/R` at most 0.05 `[repo: physicroll/model.py lines 49-54]` | yes |
| V2 | finite schedule search | `schedule_search.search_schedules(space, oracle)`; `workflows.run_schedule_search_spec`; `scenarios/v1_schedule_search.runspec.json` | a descending gauge grid with the start and target, mandatory checkpoints, pass-count bounds, discrete speed and tension choices per pass index, an evaluation cap, an oracle that replays a whole route | every candidate with status; the selected route: fewest passes, then lowest peak utilisation of the declared maxima | 0.2 s for the packaged 3-candidate example `[computed, prototypes/p08_v1_timing.sh]` | the packaged oracle is V1 (sheet only); the enumerator itself takes any oracle | steady |
| V3 | operating plan and envelope | `operating.PassOperatingPlan`, `SignalRange`, `EquipmentLimits`, `assess_pass_operating_plan` | declared ranges per pass and phase, six maxima | range and equipment checks; a range declared for a phase other than `steady` reads `NOT_EVALUATED_PHASE` | milliseconds | the phase names exist (`threading`, `ramp_up`, `steady`, `deceleration`, `tailout`, `reversal`), only `steady` is evaluated `[repo: physicroll/operating.py lines 22-23, 186-190]` | yes |
| V4 | operating replay contract (O0) | `operational_replay.replay_operating_samples`; `scenarios/v1_operating_replay.runspec.json` | recipes with targets per phase, applied references, measured samples | readiness of each sample for a model; no prediction (`predictions_computed` false) `[repo: docs/v1-operating-workflow.md]` | 0.1 s `[computed, prototypes/p08_v1_timing.sh]` | a data contract; steady-model attempts are disabled for every non-steady sample `[repo: docs/operational-replay.md]` | not a model |
| V5 | material state and hardening across passes | `materials.MaterialState`, `PowerHardeningLaw`, `BiteHardening` | a hardening law (synthetic in the examples) | accumulated strain and strength carried from pass to pass | inside V1 | synthetic coefficients `[repo: docs/capabilities.md row "Material history"]` | not applicable |
| V6 | strip and roll energy ledger | `energy_handoff.handoff_pass`; `thermal.py` | supplied partitions, contact and cooling powers | strip enthalpy balance, roll heat storage, interpass handoff | inside V1 | supplied boundaries, no closure `[repo: physicroll/energy_handoff.py docstring]` | steady strip, lumped roll |
| V7 | transport with prescribed speed (T1) | `transient_t1`, `workflows` kind `prescribed_transport_t1` | one speed history, reel and span geometry | parcel positions, reel radius and mass in time, reversal | 0.1 s `[computed, prototypes/p08_v1_timing.sh]` | no reduction, no stretch, no bite `[repo: docs/v1-transient-T1.md]` | a true transient (kinematics only) |
| V8 | torque-driven reel and elastic span (T2) | `transient_t2`, `transient_t2_two_reel`; kinds `torque_driven_span_reel_t2`, `two_reel_span_t2` | torque histories, a span of 1 m with synthetic stiffness (`EA` 10 N) | reel speed, span tension, winding records, energy residuals | 0.3 s and 0.7 s `[computed, prototypes/p08_v1_timing.sh]` | synthetic verification increment, "no rolling bite", zero tension ends the taut-span model `[repo: docs/v1-transient-T2-two-reel.md; docs/v1-transient-T0-design.md]` | a true transient (no bite) |
| V9 | 3-D strip and contact (T3) | none | - | - | - | design candidate, "no engine is implemented" `[repo: docs/v1-transient-T3-3d-verification-candidate.md]` | - |
| V10 | profile diagnostics, equipment bookkeeping, ranking of candidates | `profile.diagnose_profile`, `equipment.py`, `studies.rank_candidates` | supplied width fields; synthetic stand values; candidate scenarios | diagnostics of supplied fields; a ranked list | not timed | fields are inputs, not predictions `[repo: docs/capabilities.md row "Profile and flatness"]` | yes |

### 1.3 Overlaps and gaps between the two lines

| subject | band engine | v1 line | overlap or gap |
|---|---|---|---|
| Roll gap | sheet model to 20 µm, two foil models to 8 µm | slab and circular contact, 300 µm floor | one slab kernel (`slab._solve_grid`) under both, with two different flattening loops and two different guards (20 µm in the band engine, 300 µm in v1); the v1 line has nothing at foil gauge |
| Flow stress along a route | optional hardening law, parameters required, off in every foil scenario | hardening state carried pass to pass, synthetic law | both exist, neither has parameters for a foil alloy; the two are not connected |
| Mill limits | `mill_limits` record, with minima, power curve, bending | `operating.EquipmentLimits`, six maxima | bridged one way: `mill_limits.equipment_limits(section)` builds the v1 record `[repo: physicroll/mill_limits.py lines 234-246]` |
| Pass count | none: the schedule is an input | a search that minimises the pass count on a declared gauge grid | **gap in the band engine, part-answer in v1**: the enumerator is solver-agnostic and can be driven by the band engine's roll gap (shown in Part 4, `prototypes/p06b_v1_search_adapter.py`) |
| Phases of a coil | one steady speed per pass | phase names, recipe targets per phase, sample readiness; no physics off steady | the v1 line has the data contract a recipe needs; the band engine has the physics for steady state only; neither has a model for threading, ramps or tail-out |
| Reels and spans | linear frequency response (`foil_gauge.reel_section`) | non-linear reel and span transients without a roll gap (T1, T2) | complementary; not connected; the T2 span uses synthetic stiffness |
| Roll temperature | 2-D transient roll field with sprays | lumped roll heat store | the band engine supersedes the v1 ledger for this purpose |
| Width direction | roll stack, thermal camber, shape chain, buckling | diagnostics of supplied fields only | band engine only |
| Result contract | a plain dict with flags and limitation lists | `RunSpec` and `ResultBundle` with source hashes, replay and saved runs | v1 has the stricter contract; a Phase 4 recipe result would need to choose one |

## Part 2. Limitations of Phases 1 to 3 against the product-first goal

### 2.1 The ten that matter most

Ranked by how much of a product-first answer each one takes away. Register ids are those of
`docs/limitations.md`; gap ids those of `docs/simulation-coverage-gaps.md`.

1. **Friction is entered, and its change with speed is a placeholder** (L-FRIC-01, L-DYN-10,
   gaps BT-G3, BT-G13). Stages: recipe, threading, both ramps, pass count. Force goes with
   friction to the power 1.6 on the 50 → 30 µm pass, and the kiss force to the power 8.0
   `[computed, prototypes/p03_house3_runs.py]`. The pass count to 18 µm is 3 at friction 0.02,
   4 at 0.03 and 0.04, and has no answer at 0.05 `[computed, prototypes/p06_pass_count.py]`. Every ramp number of
   Part 5 is what an unfitted slope implies.
2. **One steady speed per pass** (L-LIM-02, gap P3-1.6; the v1 contract evaluates the phase
   `steady` only). Stages: threading, acceleration, deceleration, tail-out. Blocks: there is
   no model of threading or tail-out in either line, and no limit check off steady state.
3. **The foil roll gap is order of magnitude** (L-BITE-02, L-BITE-05, L-BITE-12, gap BT-G1).
   Stages: recipe, steady, pass count. The default model gives 0.42 of the one reference
   load; the second model gives 1644 kN where the first gives 1150 kN on the case pass
   `[computed, prototypes/p07b_halfspace_thread.py]`. Force margins, kiss force and the
   bending needed inherit that. Below 20 µm the engine's own credibility range becomes the
   binding constraint of the pass search.
4. **Flow stress along the route is an input, and the final strength is not an output**
   (L-MAT-04, L-MAT-10, L-MAT-03, gaps B2, B7). Stages: recipe, pass count, reject. Force
   goes with flow stress to the power 2.0; a ±3 % gauge tolerance is used up by a 3.5 %
   flow-stress change at a held screw position `[computed, prototypes/p05_constant_gap.py]`.
   Tensile strength and elongation, the properties the product is sold on, have a rule check
   on an input and no model.
5. **The roll-gap model changes along a route, and one of the two rejects high friction**
   (L-BITE-01, L-BITE-11, L-BITE-03). Stages: pass count, threading. Between the sheet model
   and the mattress model force and slip jump, and below 20 µm the engine switches on a
   credibility range: at friction 0.04 that switch, not a mill limit, fixes an intermediate
   gauge of the search at exactly 20.0 µm (Part 4). At friction 0.05, and at thread-speed
   friction on both foil passes, the sheet and mattress models return no roll gap (Part 5).
6. **The tension feedback level is not known** (L-SHAPE-02, L-SHAPE-19, gap G3). Stages:
   recipe, steady, reject. Low-order flatness at zero bending reads 305 I-units at one level
   and 2874 at the other; a 10 kN bending error leaves 8 or 67 I-units
   `[computed, prototypes/p03_house3_runs.py]`. The bending set-point itself is nearly the
   same at both levels (118 and 121 kN per chock), which is the usable part.
7. **The roll stack runs for the case pass only and needs a roll drawing** (L-SHAPE-23,
   L-SHAPE-24, L-SHAPE-25, gap G1). Stages: recipe, pass count. Kiss, bending and crown per
   pass need one run per pass, and the exit profile is not handed on. Whether the rolls touch
   flips with the ground camber: 12 µm on radius opens the gap on F1 and 68 µm on F2
   `[computed, prototypes/p11_states_along_coil.py]`.
8. **Heat share and spray coefficient are inputs; the strip's heat share has no speed in
   it** (L-HEAT-02, L-HEAT-03, L-HEAT-04, L-BITE-03, gaps A3, A5). Stages: recipe, ramps,
   reject. Thermal crown, and with it 79 kN per chock of bending between a cold and a hot
   roll, scale with them. The coil temperature of recipe rule 1 does not move with speed
   unless friction does; the catalogue's one published pair (coil at most 80 °C at 450 m/min
   against 97.9 °C at 600 m/min) cannot be reproduced with the entered share.
9. **No closed-gap load path in the roll gap and the gauge section** (L-BITE-15, L-DYN-09,
   gaps G2, BT-G2, C1). Stages: recipe, ramps, steady. Gauge sensitivities fall to 0.72
   (F1) and 0.68 (F2) of their open-gap values when the stack's kiss stiffness is put beside
   them; the engine shows both and uses the open-gap one.
10. **Reject classes without any model** (L-DATA-13, L-COIL-06, L-FRIC-08, L-GRIND-05,
    L-BITE-16, gaps B5, G12, BT-G8 to BT-G11, G14). Stage: reject after a pass. Pinholes,
    tension lines, surface roughness and gloss, wettability and residual oil, strip break,
    and everything in a doubled pass. Eleven of 38 named reject classes have nothing computed
    (Part 6).

Standing above all ten: nothing has been compared with plant data (L-DATA-01), and the mill
limits are a synthetic record (L-LIM-01). Two more that a recipe will meet early: the
chatter speed limit depends on a damping heuristic (L-DYN-02: stable over the scan with it,
6.4 m/s without it on the case pass), and the reels are a linear frequency response without
torque limits (L-DYN-12), so no ramp can be checked against a drive.

### 2.2 Full table: the limitations register (`docs/limitations.md` part 2, 162 rows)

Class: **B** blocks a product-first calculation (there is no number, or the number cannot be
used); **D** degrades it (what gets wider or wrong is stated); **–** does not matter for this
goal. Stage: R recipe set-up, T threading, A acceleration, S steady running, D deceleration and
tail, J reject after a pass, N pass count. The texts are this report's reading of the rows
`[repo: docs/limitations.md]`; they add no measurement.

**Roll bite**

| id | class | stage | what it does to a product-first calculation |
|---|---|---|---|
| L-BITE-01 | D | N, R | The sheet model stops at 20 µm and at a flattened radius of 1.5 roll radii; along a route the model changes (here between 85→50 µm and 50→30 µm), so force and slip jump at the hand-over. |
| L-BITE-02 | D | N, R, S | Foil force is order of magnitude (0.42 of the one reference load). Every force margin, the kiss force and the pass count where force binds carry that factor. |
| L-BITE-03 | D | R, S, J | Forward slip about 0.19 is too large; friction heat, strip exit temperature and so the coil temperature of recipe rule 1 are too high; roll power is an upper value. |
| L-BITE-04 | – | – | Mark spacings only. |
| L-BITE-05 | D | N, R | The second foil model is unvalidated too; it gives a second force (43 to 111 % higher), not a better one. |
| L-BITE-06 | D | R | Its load depends on how the contact ends are closed (78 to 134 in one published case). |
| L-BITE-07 | – | – | 4.6 %. |
| L-BITE-08 | D | N | 1.7 % at the model boundary; small against L-BITE-02. |
| L-BITE-09 | D | R | Only for light passes (below 10 % reduction), for example a sizing pass. |
| L-BITE-10 | – | – | No output of a recipe reads the peak pressure. |
| L-BITE-11 | D | T, A | The sheet and mattress models reject a pass whose friction exceeds the shear strength; at thread speed the friction rises and a pass may have no roll-gap result. |
| L-BITE-12 | D | N, R, S | The final pass of battery foil (below 20 µm) lies in the unvalidated extension: order of magnitude at 18 µm, not credible at 12 µm. |
| L-BITE-13 | B | N | No roll gap below 8 µm exit or above 65 % reduction: a product thinner than 8 µm cannot be scheduled. |
| L-BITE-14 | D | N | The credibility range is a trade-source band; used as a constraint it decides the pass count at 12 µm without being a mill limit. |
| L-BITE-15 | D | R, A, S | No closed-gap load path in the roll-gap models: the screw load to strip force split and the gauge response to load come from the stack beside, not from the bite. |
| L-BITE-16 | B | N | A doubled final pass has no roll gap: one-side-bright products and gauges below about 9 µm are outside. Not needed for single-sheet 18 µm. |
| L-BITE-17 | D | R | Elasticities near the model boundary or near zero tension depend on the step. |
| L-BITE-18 | – | – | Only with supplied roll-gap values. |

**Friction and oil**

| id | class | stage | what it does |
|---|---|---|---|
| L-FRIC-01 | D (B for the speed effect) | R, T, A, D, N | Friction is entered; its change with speed is a placeholder slope. Force goes with friction to the power 2 to 2.6 at foil gauge, so the level sets force and pass count, and the slope sets every ramp result. |
| L-FRIC-02 | D | R, A | The second closure gives a slope too, no level. |
| L-FRIC-03 | D | R, S | One friction through the gap over-states slip (see L-BITE-03). |
| L-FRIC-04 | D | R | A friction identified from pass records is shown, never applied: the calibration path is open at the last step. |
| L-FRIC-05 | D | A, S | Film over-stated at high speed (no inlet heating by default). |
| L-FRIC-06 | D | J | The film ratio is a label; brightness and roughness of the foil are not outputs. |
| L-FRIC-07 | D | R | Oil viscosity at gap pressure is off by a factor 12 to 30 with the optional law. |
| L-FRIC-08 | B | J | No film collapse, plate-out or pick-up: heat streaks, smudge and roll coating have no margin. |
| L-FRIC-09 | D | R | Oil supply is a volume balance; a minimum spray level for lubrication is a flag only. |
| L-FRIC-10 | – | S | A matter of the flatness loop's valve events. |

**Flow stress and material**

| id | class | stage | what it does |
|---|---|---|---|
| L-MAT-01 | D | A, D, S | A rate and temperature term exists as a form without data: the speed effect on flow stress is unknown. |
| L-MAT-02 | – | – | A guard. |
| L-MAT-03 | D | N, J | No recovery between passes (the published 24 h rests) or in the coil. |
| L-MAT-04 | D | N, R | Flow stress along the route is an input per pass; a hardening law runs only with supplied parameters. It is the first-order input of every force. |
| L-MAT-05 | D | N | For purified Al-Fe and high-purity grades the late hardening slope may be negative beyond 80 % reduction: the sign of the trend along a foil route is not settled. |
| L-MAT-06 | D | R | -12 to +1 % on the roll-gap stress. |
| L-MAT-07 | D | R | The alloy and temper by gauge are a literature proposal: house 1 inherits it. |
| L-MAT-08 | – | – | A table. |
| L-MAT-09 | – | – | Yield-point marks; not this product. |
| L-MAT-10 | B | J | Tensile strength and elongation after the last pass, the properties battery foil is sold on, are not computed. |
| L-MAT-11 | D | J | Softening is a temperature comparison; the coil temperature it uses is an upper bound. |

**Roll cooling and heat**

| id | class | stage | what it does |
|---|---|---|---|
| L-HEAT-01 | D | R, S | Thermal camber from a circumferential-mean model with insulated ends. |
| L-HEAT-02 | D | R, A, S | Roll heat share and spray coefficient are inputs; thermal crown, roll temperature and the bending needed scale with them. |
| L-HEAT-03 | D | R | The demos' spray coefficient may be several times too high. |
| L-HEAT-04 | D | A, S, J | The speed dependence of the strip's heat share exists only in the opt-in interface model. |
| L-HEAT-05 | – | – | An input check. |
| L-HEAT-06 | D | J | No heat loss between roll gap and coil. |
| L-HEAT-07 | – | – | One-way, reported only. |
| L-HEAT-08 | – | R | A calibration routine; it helps. |
| L-HEAT-09 | D | T, A, D | The model's thermal times (minutes) and the one plant value (about 20 s) are not reconciled. |
| L-HEAT-10 | – | – | Superseded by the roll temperature model. |
| L-HEAT-11 | D | R | Fire limits are a comparison with entered limits. |
| L-HEAT-12 | – | – | A reporting threshold. |
| L-HEAT-13 | – | – | Local stripes. |
| L-HEAT-14 | – | – | Local stripes. |
| L-HEAT-15 | D | R | Cooling against flow has an exponent 0.5 to 1.0: the effect of a spray level is known within that span. |
| L-HEAT-16 | D | R | Rows of a header are entered, not designed; no valve dynamics. |
| L-HEAT-17 | D | R, S | Edge heat paths in part; matters for edge tension. |

**Strip shape and flatness**

| id | class | stage | what it does |
|---|---|---|---|
| L-SHAPE-01 | D | S | The local chain has no bending; the stack now carries the low-order part beside it. |
| L-SHAPE-02 | D | R, S, J | The tension feedback level is not validated; a local band is 10 times larger with the second estimate. |
| L-SHAPE-19 | D | R, S, J | Same; also sets how much crown the strip keeps (0.66 to 0.99). |
| L-SHAPE-03 | D | J | Buckling onset from one assumed mode. |
| L-SHAPE-04 | D | J | After-release mode is an upper bound. |
| L-SHAPE-05 | D | J | At foil gauge nearly any reportable stripe reads "visible after release": no usable margin. |
| L-SHAPE-06 | – | – | A detail of stripes. |
| L-SHAPE-07 | – | – | Band diagnosis. |
| L-SHAPE-08 | D | J | The model's trend with gauge runs against the plant observation. |
| L-SHAPE-09 | – | – | Events. |
| L-SHAPE-10 | D | J | Flatness measured hot against flatness after cooling needs a supplied temperature scan. |
| L-SHAPE-11 | – | – | A scan detail. |
| L-SHAPE-12 | – | – | A screen. |
| L-SHAPE-13 | – | – | Reported only. |
| L-SHAPE-14 | – | – | Reported only. |
| L-SHAPE-16 | D | J | The wavelength search runs on the model profile; half-waves about twice too long. |
| L-SHAPE-17 | D | J | Wave height is a one-mode upper estimate; the product limit is a wave height at 8 N/mm² over a 1 m span, which the tool does not form. |
| L-SHAPE-18 | D | J | A table criterion, not the standard's test. |
| L-SHAPE-15 | D | R | Crown screens and one lateral-flow constant for steel. |
| L-SHAPE-20 | – | – | A range guard. |
| L-SHAPE-21 | D | R, S | The stack's strip law is the bite's tangent; no lateral flow; a symmetric four-high only. |
| L-SHAPE-22 | – | – | Solver settings. |
| L-SHAPE-23 | D | R, N | The stack runs for the case pass only, with entered bearing and bender centres and cambers; bending and kiss per pass of a route need one run per pass. |
| L-SHAPE-24 | D | R | The kiss onset moves with camber, bending and width: a set-up result, usable. |
| L-SHAPE-25 | D | N, R | Crown heredity comes out of the stack for one pass; the exit profile is not handed to the next pass. |
| L-SHAPE-26 | D | R, T | Tilt and off-centre strip exist; levelling at threading is not a model. |
| L-SHAPE-27 | D | J | The edge is slack in the linear model on the demo; no edge tension, so no strip-break margin. |

**Measurement**

| id | class | stage | what it does |
|---|---|---|---|
| L-MEAS-01 | D | S | A shapemeter operator without vendor processing. |
| L-MEAS-02 | – | – | Off by default. |
| L-MEAS-03 | – | – | An option. |
| L-MEAS-04 | D | S, J | What the gauge shows of a thickness mark; tolerance checks read the model gauge, not the instrument. |
| L-MEAS-05 | – | – | Band diagnosis. |
| L-MEAS-06 | – | – | Coordinates. |

**Flatness control loop**

| id | class | stage | what it does |
|---|---|---|---|
| L-LOOP-01 | D | S | The loop is the tool's own; it shows whether spray zones have authority, not what the plant's control does. |
| L-LOOP-02 | D | R, S | The bender enters as a tangent; on the demo it misses by 17 % because the kiss changes. |
| L-LOOP-03 | D | S | No feed-forward with speed: nothing for ramps. |
| L-LOOP-04 | – | – | Bookkeeping. |
| L-LOOP-05 | D | S | Settled or trimming depends on analyst choices. |
| L-LOOP-06 | – | – | A grid flag. |
| L-LOOP-07 | – | – | A step-test emulation. |
| L-LOOP-08 | – | – | A guard. |

**Coil, winding, web handling**

| id | class | stage | what it does |
|---|---|---|---|
| L-COIL-01 | D | J | Coil ridge from a constant compaction factor. |
| L-COIL-02 | – | – | Only without a roll gap. |
| L-COIL-03 | D | J | Ridge threshold from steel. |
| L-COIL-04 | D | T, S | Troughs and wrinkles need a lateral stress that is entered or part-computed. |
| L-COIL-05 | – | – | Evidence rule. |
| L-COIL-06 | B | J | Tension lines (the battery-foil defect below 15 µm) have no model and no onset. |
| L-COIL-07 | D | J | Coil temperature starts from an upper bound; its cooling time rests on an assumed gap between laps (18 h to 330 h). |
| L-COIL-08 | – | – | Evidence rule. |
| L-COIL-09 | D | J | Winding needs the stack law of oily foil; no value exists. |
| L-COIL-10 | D | J | Air film is an upper bound. |
| L-COIL-11 | D | J | The direction of the build-up depends on the stack law. |
| L-COIL-12 | D | J | Two bounds for the nip. |
| L-COIL-13 | D | T, S | Lateral stress from misalignment and taper only. |
| L-COIL-14 | D | T, S | Wrinkle thresholds are low by a factor of about 15 at foil gauge. |
| L-COIL-15 | – | – | Evidence rule. |
| L-COIL-16 | D | T | With no span tension (threading, tail) the trough and wrinkle checks are not assessed. |
| L-COIL-17 | – | – | A guard. |

**Mill dynamics and chatter**

| id | class | stage | what it does |
|---|---|---|---|
| L-DYN-01 | D | A, S | Onset only; no severity. |
| L-DYN-02 | D | R, A, S | With the damping heuristic the case pass is stable over the scan; without it the critical exit speed is 6.4 m/s: the speed limit of a recipe is not decided. |
| L-DYN-03 | D | S | Not reliable above the span-wave limit. |
| L-DYN-04 | D | S | One symmetric mode. |
| L-DYN-05 | D | S | The gaugemeter section is for an open gap. |
| L-DYN-06 | – | – | A scan range. |
| L-DYN-07 | – | – | Band diagnosis. |
| L-DYN-08 | – | – | Band diagnosis. |
| L-DYN-09 | D | R, A, S | Gauge sensitivities are open-gap values; with the stack's kiss stiffness they fall to 0.72 of that. Both are carried here. |
| L-DYN-10 | D (B for a prediction) | T, A, D | Gauge against speed rests on the placeholder slope. |
| L-DYN-11 | D | S | The gauge loop is the tool's own. |
| L-DYN-12 | D | T, A, D | Reels are a linear frequency response: no torque limit, no inertia compensation, no tension build-up. |
| L-DYN-13 | D | N | A thickness ripple is carried through passes with the case pass's loop settings. |
| L-DYN-14 | – | – | A guard. |

**Roll grinding and roll surface**

| id | class | stage | what it does |
|---|---|---|---|
| L-GRIND-01 | – | – | Mark amplitudes; band diagnosis. |
| L-GRIND-02 | – | – | Band diagnosis. |
| L-GRIND-03 | D | R | A measured roll profile can be entered as the camber of the stack; cold and off the mill. |
| L-GRIND-04 | – | – | De-trending. |
| L-GRIND-05 | B | J | No roll wear and no surface-finish model: foil roughness, gloss and wettability have no output. |

**Products and data**

| id | class | stage | what it does |
|---|---|---|---|
| L-DATA-01 | D | all | Nothing is compared with plant data: every number in the houses is a model sensitivity. |
| L-DATA-02 | – | – | Evidence weights. |
| L-DATA-03 | D | R | Entered values pass unchecked. |
| L-DATA-04 | D | N | The product survey is one synthetic final pass per product, not a route. |
| L-DATA-05 | D | R | House 1 is a literature survey. |
| L-DATA-06 | D | N | The plant's route is known in four statements only. |
| L-DATA-07 | D | R | See L-HEAT-02. |
| L-DATA-08 | D | R | Foil facts from trade sources. |
| L-DATA-09 | – (B for a tandem mill) | – | One stand. |
| L-DATA-10 | – | – | Failure handling; useful. |
| L-DATA-11 | – | – | Band positions. |
| L-DATA-12 | – | – | Benchmarks are software comparisons. |
| L-DATA-13 | B | J | Pinholes: the acceptance limit is known, the count is not predicted. |

**The guided app**

| id | class | stage | what it does |
|---|---|---|---|
| L-APP-01 to L-APP-11 | – | – | Limits of the diagnosis app (ranking, trust level, quick runs, what it asks). None touches a product-first calculation, which the app does not offer. L-APP-03 (quick runs use coarser stack slices: kiss force 58.7 to 65.2 kN instead of 54.4 to 61.1 kN) is the size of numerical setting effects to expect. |

**Mill limits**

| id | class | stage | what it does |
|---|---|---|---|
| L-LIM-01 | D | R, N | A check against numbers as entered; the demo's record is synthetic, so which limit binds is a property of that record. |
| L-LIM-02 | B | T, A, D | One steady speed per pass: threading, acceleration, deceleration and tail-out are not checked. |
| L-LIM-03 | D | R, N | Power from a roll gap with too much slip is an upper value; no drive losses. |
| L-LIM-04 | D | R | One point of a power curve; bending margin only with the stack; tilt margin only with a tilt entered. |
| L-LIM-05 | – | – | Coil mass density. |

Counts `[derived: counted from the table above]`: B 9 rows (L-BITE-13, L-BITE-16, L-FRIC-08,
L-MAT-10, L-COIL-06, L-GRIND-05, L-DATA-13, L-LIM-02, and L-DATA-09 for a tandem mill only);
two more block a *prediction* of the speed effect while a sensitivity remains (L-FRIC-01,
L-DYN-10).

### 2.3 Full table: "still open" entries of the gap study, section 11 (62 rows)

`[repo: docs/simulation-coverage-gaps.md lines 889-950]`. Rows whose "still open" cell is "-"
are text corrections and are listed once at the end.

| gap | class | stage | what the open part does to a product-first calculation |
|---|---|---|---|
| BT-G17 | D | R, N | Two benchmark cases not encoded; the half-space model is not the default: the foil force has no agreed reference. |
| G16 | D | J | No measured kiss force; no uncertainty statement for the shape chain: flatness margins carry no error bar. |
| G3 | D | R, S, J | Which feedback level holds is open; no strip-element model, no finite spans, no lateral-flow strength for aluminium foil. |
| G4 | D | J | No tension-release path, no measured wave height: the standard's wave-height test cannot be formed. |
| G9 | D | J | No measured stack law; no telescoping or V-buckle margins; no creep. |
| G10 | D | J | No nip film formula. |
| G11 | D | T, S | Lateral stress from roller deflection and slack edges not computed. |
| C1 | D | S, A | No closed gap in the gauge section; the plant's controller is unknown. |
| BT-G13 | D (B for a prediction) | A, D | No speed slope of friction checked on a mill. |
| C2 | D | T, A, D | The plant's tension regulator, reel friction, torque limits. |
| C8 | D | N | Each pass's own loop settings; phase through trimming. |
| A8 | D | J | No creep, no recovery, no heat loss before the coil, no measured gap. |
| BT-G7 | D | R | The film formula itself and the closure behind it. |
| BT-G8 | B | J | No film-collapse test. |
| X19-X24 | – | – | Text done; the models behind are BT-G1, BT-G3, BT-G5, BT-G6. |
| A5 | D | R | No measured footprint; no flow scaling from pressure; no valve dynamics. |
| A10 | D | R | No oil-mist model; a rule check only. |
| B3 | D | N | No parameter sets by alloy group in a hardening law. |
| B4 | D | R | No anisotropic yield in the roll gap. |
| X3, X7, X12 | – | – | Text done; the models behind are A5, C1, G11. |
| C7 | D | S | No accelerometer placement; gauge filters. |
| G5 (operator) | D | S | No vendor controller, no temperature compensation. |
| G5 (loop) | D | S | Spray zones and bender only; no tilt actuator, no feed-forward with speed. |
| A6 | D | A, D | The plant's step test is not known: thermal response times unchecked. |
| A1 | D | J | No heat balance across the width. |
| G6 | D | J | No computed strip temperature across the width. |
| BT-G4 | – | – | Local friction bands; diagnosis. |
| G13 | D | R | No wear growth; a measured camber can be entered. |
| G12 | B | J | Tension lines: pitch only, no onset. |
| X31 | – | – | A steel chatter case. |
| BT-G1 | D | N, R | No validation on a measured foil pass; no friction varying through the gap. |
| BT-G5 | D | T, A | Sheet and mattress models still reject a pass above the shear limit. |
| BT-G3 | D (B for a level) | R, A | No inlet analysis: the friction level cannot be computed from oil and roughness. |
| A9 | D | R | No pressure law to gap pressure. |
| BT-G6 | D | R | No friction distribution; no app questions for the pass records that would calibrate friction. |
| B1 | D | A, D | No flow-stress data at rolling rates. |
| B2 | D | N | No parameter set per alloy group; no recovery term. |
| A3 | D | A, S, J | Heat partition not calibrated, not across the width. |
| X4 | – | – | Text. |
| A4 | – | – | Reported only. |
| G8 | D | A, D | The three thermal time constants are the model's own. |
| X5 | – | – | Text. |
| X16 | – | – | Text. |
| BT-G12 | D | R | No oil spreading: the minimum spray level for lubrication is not known. |
| A2 | – | – | Local state; diagnosis. |
| C4 | – | – | Grinder marks. |
| P3-1.6 | B | T, A, D | "threading, acceleration and tail-out; a measured motor power and the drive losses; the plant's own data sheet". |
| G1 | D | R | No tilt actuator in the loop; no roll shifting or CVC; no mill to compare with. |
| G2, BT-G2 | D | R, S | The roll-gap models have no closed-gap load path; no measured kiss force. |
| G15 | D | J | No lateral flow at the edge; no measured edge drop. |
| C1, part 7 | – | – | Text. |
| SS-V9, BT-V11 | – | – | Text. |
| A7 | D | R | Neck and chock heat paths. |
| G7 | D | J | No strip law beyond a slack edge; no edge tension limit: no strip-break margin. |
| B7 | B | J | No time-temperature limit per alloy exists in any source; no recovery model. |
| B5 | B | J | No relation between pinhole count and gauge, stock or filtration in any source. |
| X7, X8, X17, X11, X13, X9 | – | – | Text corrections with nothing open. |

Not started at all (gap study section 5, register part 6.1) `[repo: docs/limitations.md lines 641-653]`:

| gap | class | stage | what it does |
|---|---|---|---|
| B6 | – | – | Elastic strip zones: light passes only. |
| C3 | D | A, S | Chatter beyond the linear screen: no severity, no dynamic roll-gap damping. |
| C5 | D | A | Torsional self-excitation and drive loops: ramps through drive resonances. |
| C6 | D | S | Eccentricity compensation; gauge at closed gap. |
| G14 | B | J | Slitting, separating, annealing: rejects made after rolling (burr, residual oil, wettability). |
| BT-G9 | B | J | Roughness transfer: foil roughness and gloss. |
| BT-G10 | B | J | Oil pits. |
| BT-G11 | B | J | Boundary film, pick-up, fines: surface cleanliness, residual carbon. |
| BT-G14 | B | N | Doubled rolling. |
| BT-G15 | – | R | Elastic zones, recovery. |
| BT-G16 | D | N, R | Hardening, rate and temperature inside the foil roll gap. |

## Part 3. Three houses, worked for one product

### 3.1 Product, mill and what was run

**Product.** `battery_collector_foil` of the catalogue (Li-ion cathode current-collector
foil), final gauge 18 µm, single sheet, two-side bright, alloy and temper 1235-H18 as the
catalogue's literature proposal for the 15 to 20 µm band
`[repo: scenarios/band_diagnosis_mill_data.json provenance; docs/thin-gauge-products.md section 1]`.
Reasons for this choice: it is the lead product; the plant's usual final gauge is 17 to 19 µm;
the mill-data scenario already carries its two foil passes (F1 50 → 30 µm, F2 30 → 18 µm); the
engine marks the 18 µm roll gap as inside the force range reported for battery foil, while it
marks the 12 µm roll gap as not credible `[repo: docs/limitations.md L-BITE-12]`. The 12 µm
variant is carried only in the pass-count search (Part 4).

**Mill.** The mill of `scenarios/band_diagnosis_mill_data.json`: four-high, work roll 0.27 m,
backup roll 0.75 m, barrel 1.5 m, strip 1.2 m, with the synthetic limit record and the assumed
roll-stack geometry of that file. It is not a real mill `[repo: the scenario's provenance and notes]`.

**Recipe case.** The houses were computed on a copy of the scenario changed in four ways
(`prototypes/p4common.py`, function `base_case`): (1) the planted faults are removed (nozzle 11
back to full flow, no valve event, no synthetic strip-temperature scan, no band observations),
because a recipe is written for a healthy mill; (2) `foil_gauge_control` is switched on with
the values of the repository's test fixture (position control) and two assumed reels; this
also makes the roll stack hold the screw position when an actuator moves, so the bending for
a flat low-order profile reads 118 / 121 kN per chock on F1 where the committed demo, which
holds the screw load, reads 111 / 114; (3)
`width_model.coil_thermal` is switched on with the test fixture's values and an oil gap of
0.5 µm, so that recipe rule 1 has a coil temperature; (4) the heat-share sensitivity table is
switched off to save time. Two cases: case pass F1 with F2 as the one schedule row ("next
pass"), and case pass F2 alone. The added inputs are assumptions of this report.

**Method.** Every sensitivity is a central difference of two full `diagnose()` runs, each a
re-solved state, at two step sizes (`prototypes/p03_house3_runs.py`,
`prototypes/p04_house3_tables.py`). Gauge at constant gap is not an engine output: it is
re-solved from nominal roll-gap states at a held screw position (`prototypes/p05_constant_gap.py`).

### 3.2 House 1: application needs × foil properties

The repository holds the right-hand side of this house (the property requirements of the
product, from standards and producer pages) and nothing on the left-hand side: it has no
record of what a cell maker's coating, calendering or cell process needs, and no strength of
any link. The rows below are this report's reading of the catalogue's quality requirements
`[derived]`; the second researcher's literature work should replace them. A cross marks a
property whose requirement the catalogue states for this product; it is not a strength.

Columns, with the requirement the catalogue carries for 18 µm
`[repo: docs/thin-gauge-products.md section 1 "Quality requirements", "Tempers and properties", "Rolls, oil and surface", and "Recipe rules"]`:

| col | foil property | requirement in the catalogue |
|---|---|---|
| P1 | thickness and tolerance | 18 µm; ±5 % ordinary, ±4 % high, ±3 % ultra-high precision (GB/T 33143); some customers ask ±2 % |
| P2 | flatness | wave height at 8 N/mm²: at most 5 / 3 / 2 mm at 1.0 m span; customer practice sag at most 5 to 8 mm at 2 m |
| P3 | profile (crown, edge drop) | no product value in the catalogue |
| P4 | tensile strength | GB/T 33143 minima "about" 175 to 190 MPa for 1070, 1060, 1050, 1235 H18 (table partly garbled in the source read) |
| P5 | elongation | minima 1 to 3 % depending on gauge and gauge length |
| P6 | pinholes | 15 to 20 µm: 0 per m² (ultra-high), 3 (high), ordinary grade not captured (GB/T 33143); 0 for every grade (T/ZZB 2638) |
| P7 | wettability | at least 30 mN/m (standard, recommended); customers 32; mill design 33; corona treated 34 |
| P8 | surface | Ra 0.07 to 0.22 µm both sides, side-to-side difference at most 0.03 µm; no severe bright lines, white streaks, stripes, herringbone, ridges |
| P9 | residual oil | residual carbon below 5 mg/m² |
| P10 | edges and joins | burr at most 150 / 100 / 50 µm; no splices |
| P11 | conductivity | typical 58 to 60 % IACS for 1N30, 1085, 8021 at 15 µm; no value for 1235 in the table read |
| P12 | property stability | coil leaving the final pass at most 80 °C; elongation falls with time above 90 °C |

| row | application need `[derived: this report's reading]` | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | P11 | P12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N1 | even coating weight across and along the web | × | × | × | | | | | | | | | |
| N2 | slurry wets and the coating adheres | | | | | | | × | × | × | | | |
| N3 | web runs through coater, dryer and calender without break or wrinkle | | × | | × | × | | | | | × | | × |
| N4 | no metal defect that can short a cell | | | | | | × | | × | | × | | |
| N5 | low resistance of the collector | × | | | | | | | | | | × | |
| N6 | high energy density (thin collector) | × | | | | | | | | | | | |
| N7 | the same properties from coil to coil and over storage time | × | | | × | × | | | | | | | × |

What the repository can compute toward the columns is the subject of house 2. Seven of the
twelve columns (P6 to P11, and P4 and P5 as computed values) have no model behind them (Part 6).

### 3.3 House 2: foil properties × per-pass process values

Columns: the process values of one pass that the engine computes. Base values of the two foil
passes of the recipe case `[computed, prototypes/p03_house3_runs.py, base runs]`. They are
screening values of unvalidated models (foil roll gap: order of magnitude, L-BITE-02; F2 in the
extended domain, L-BITE-12).

| col | process value (engine name) | F1 50 → 30 µm, 13 m/s | F2 30 → 18 µm, 10 m/s |
|---|---|---|---|
| V1 | separating force `force_n` | 1150 kN (0.96 kN/mm) | 1843 kN (1.54 kN/mm) |
| V2 | motor power `motor_power_w` (at the rolls, no drive losses) | 102.5 kW | 61.3 kW |
| V3 | forward slip `forward_slip_fraction` | 0.190 | 0.308 |
| V4 | oil film `film_thickness_m`, `film_ratio`, regime | 95.0 nm, 0.380, mixed with substantial contact | 88.9 nm, 0.356, same |
| V5 | strip exit temperature `exit_temperature_k` (entered strip heat share 0.22) | 333.4 K (60.3 °C), rise 20.3 K | 339.2 K (66.1 °C), rise 26.1 K |
| V6 | coil: winding temperature (= V5, an upper bound); hottest point after 24 h | 333.4 K; 308.0 K | 339.2 K; 310.9 K |
| V7 | work-roll thermal crown `thermal_crown_m`; surface excess temperature | 8.96 µm; 12.1 K | 5.32 µm; 7.2 K |
| V8 | strip crown 25 mm from the edge, flat entry (pointwise / kernel) | 0.055 / 0.520 µm | 0.018 / 0.139 µm |
| V9 | edge drop `edge_drop_m` (pointwise / kernel) | 0.017 / 0.163 µm | 0.005 / 0.043 µm |
| V10 | low-order flatness, order 2, at zero bending (pointwise / with entry tension / kernel) | 305 / 186 / 2874 I-units | 159 / 120 / 1246 I-units |
| V11 | bending for a flat low-order profile (pointwise / kernel); range -250 to +400 kN | 118 / 121 kN per chock | 303 / 306 kN per chock |
| V12 | kiss force (pointwise / kernel); share of the screw load | 54.4 / 61.1 kN; 4.5 % | 507 / 513 kN; 21.5 % |
| V13 | share of a load step that reaches the strip (pointwise) | 0.721 | 0.683 |
| V14 | crown heredity coefficient, 1 µm entry crown (pointwise / kernel) | 0.991 / 0.972 | 0.988 / 0.978 |
| V15 | chatter critical exit speed: with the damping heuristic; without it; speed-consistent | none in the scan; 6.36 m/s; 16.8 m/s | none in the scan; 4.67 m/s; 17.6 m/s |
| V16 | tension ripple per coil revolution, 0.1 mm run-out (entry / exit) | 95 / 134 kPa | 108 / 80 kPa |
| V17 | margins to the mill limits: force; power; roll speed; exit reel minimum | 0.81; 0.84; 0.56; -0.23 | 0.69; 0.91; 0.69; -0.52 |

Relationship matrix. A cell holds the link the engine computes, with its size at the pass
that makes the property (F2 unless stated). "none" means the repository has no computed
link, although the trade literature in the catalogue names one. "rule" means a comparison
with a published limit, no model. All numbers `[computed, prototypes/p03_house3_runs.py; p05_constant_gap.py]`.

| foil property | process values that carry it | size of the link in the engine | scope |
|---|---|---|---|
| P1 thickness and tolerance | gauge response at a held screw position to friction, flow stress, tensions, entry gauge, speed | F2, position control, open gap: +0.73 % of gauge per % friction; +0.92 per % flow stress; +0.60 per % entry gauge; -0.043 per % entry tension; -0.145 per % exit tension; -0.45 per % speed (placeholder slope); with the stack's kiss stiffness beside the strip all fall to 0.68 of that. F1: +0.68; +0.86; +0.71; -0.062; -0.111; -0.48; kiss factor 0.73 | every pass through the engine's `foil_gauge_control`; a ±3 % tolerance is used up by a 4 % friction change or a 3 % flow-stress change at a held screw position |
| P1, along the coil | tension ripple per revolution (V16); entry-gauge ripple carried through the passes | open-loop gauge ripple 0.012 % (entry reel) and 0.028 % (exit reel) of gauge at F2 for 0.1 mm run-out | case pass; `pass_chain` over the rows |
| P2 flatness, low order | V10, V11 | bending influence at F2: -0.157 (pointwise) and -1.21 (kernel) I-units per kN per chock; at F1: -0.78 and -6.74. The bending that flattens the profile moves at F2 by +10 kN per chock per % of flow stress, +8 per % of friction, -11 per % of product gauge and -5.7 per µm of ground camber; its base value, 303 kN per chock with flat rolls, leaves 97 kN to the +400 kN end of the range | case pass |
| P2 flatness, local bands | I-units per µm of roll stripe (shape chain) | nozzle-pattern ripple of a healthy header: 3.1 I-units at F1, 0.75 at F2 (pointwise level) | case pass; `gauge_trend` for one stripe |
| P2 as the standard's wave height | none | no conversion from I-units to a wave height under 8 N/mm² | - |
| P3 profile | V8, V9, V14 | the strip keeps 97 to 99 % of its incoming relative crown; the stack's own crown at flat entry is below 0.6 µm | case pass |
| P4, P5 strength, elongation | none computed; flow stress is an input (R1 of Part 4) | rule: entered flow stress of the final pass against the standard minimum | final pass |
| P4, P5 after storage | V6 | rule: coil 66.1 °C against 90 °C (decay statement) and 80 °C (coil leaving the final pass): margins 23.9 K and 13.9 K; at F2 the strip exit temperature rises 0.25 K per % of flow stress, 0.20 K per % of friction and falls 0.65 K per % of product gauge (tables A1, A3) | per pass for the strip exit temperature |
| P6 pinholes | the final gauge only | rule: 0 (ultra-high) or 3 (high) per m² allowed at 18 µm | final gauge |
| P7 wettability, P9 residual oil | none | - | - |
| P8 surface | V4 | a regime label; film ratio 0.36 to 0.38 on both passes | per pass |
| P8 chatter marks | V15 | stable over the scan with the damping heuristic; unstable above 4.7 m/s (F2) without it | per pass |
| P10 burr, splices | none | - | - |
| P11 conductivity | none | set by the alloy | - |
| P12 stability | V6 | as P4, P5 after storage | per pass |

What this house says: of twelve property columns, three (thickness, flatness, profile) have
computed links to process values; one (property stability) has a rule with a computed
temperature; the rest have a rule on an input or nothing. The engine is a model of gauge,
shape and heat. It is not a model of the surface or of the metal.

### 3.4 House 3: per-pass process values × mill set-up and control

Rows: process values of the pass (the columns of house 2, with the margins). Columns: what a
recipe sets before the mill starts, then what comes with the strip, then model assumptions
that are not set-up values but move every row. Each cell is a central difference of two
re-solved engine states. Two step sizes are printed in each cell, the smaller first.

Conventions. `E` is an elasticity, per cent of the output per per cent of the input. For an
input given in kelvin, in kN of bending or in µm of camber the cell is the fraction of the
output per unit (0.017 per K means 1.7 % per K). Rows marked "abs" are plain differences in
the unit shown, because the output can be zero or change sign (margins are fractions of the
limit, so +0.45 under a relative step means 0.45 percentage points of margin per per cent of
input). "0" means the difference is at rounding level: the engine has no path from that
input to that output. "nl" marks cells whose two steps differ by more than 15 %.

Two friction treatments, shown as two columns where the oil film is involved:

- **friction as entered**: the case's own setting (`tribology.use_computed_friction` false);
  speed, oil temperature, viscosity and roughness then cannot move the roll gap;
- **friction following the closure**: `mu(x) = 0.03 + [closure(x) - closure(base)]`, the
  engine's own law for speed (`chatter.speed_consistent.friction_law`), applied here to oil
  temperature, viscosity and roughness too, one step without a fixed point. The closure is
  the placeholder, not fitted to any mill.

Two feedback levels: "pointwise" and "kernel" rows are the same roll-stack quantity at the
two tension-feedback levels; neither is chosen.

#### Case pass F1, 50 → 30 µm at 13 m/s

Base values of case pass F1 `[computed, prototypes/p03_house3_runs.py]`:

| output | base value | unit |
|---|---|---|
| separating force `force_n` | 1.1503e+06 | N |
| torque per work roll | 633.14 | N m |
| motor power `motor_power_w` | 1.025e+05 | W |
| forward slip | 0.18965 | 1 |
| oil film `film_thickness_m` | 9.5018e-08 | m |
| closure friction `computed_friction_coefficient` | 0.064073 | 1 |
| strip temperature rise | 20.281 | K |
| strip exit temperature `exit_temperature_k` | 333.43 | K |
| computed strip heat share | 0.33821 | 1 |
| coil hottest point after 24 h | 308.04 | K |
| thermal crown `thermal_crown_m` | 8.9634e-06 | m |
| roll surface excess temperature | 12.066 | K |
| strip crown, pointwise | 5.5403e-08 | m |
| strip crown, kernel | 5.1987e-07 | m |
| edge drop, pointwise | 1.7486e-08 | m |
| edge drop, kernel | 1.6302e-07 | m |
| kiss force, pointwise | 54429 | N |
| kiss force, kernel | 61129 | N |
| screw load, pointwise | 1.2065e+06 | N |
| low-order flatness (order 2), pointwise | 304.73 | I-units |
| low-order flatness (order 2), kernel | 2873.6 | I-units |
| bending for a flat low-order profile, pointwise | 1.1813e+05 | N per chock |
| bending for a flat low-order profile, kernel | 1.2129e+05 | N per chock |
| roll-surface gap outside the strip (open-gap model) | -2.1702e-05 | m |
| kiss stiffness, pointwise | 3.437e+10 | N/m |
| share of a load step reaching the strip | 0.72065 | 1 |
| crown heredity coefficient, pointwise | 0.99112 | 1 |
| crown heredity coefficient, kernel | 0.97192 | 1 |
| margin to the force limit | 0.80732 | fraction |
| margin to the power curve | 0.84231 | fraction |
| margin to the roll speed limit | 0.5629 | fraction |
| margin to the entry reel maximum | 0.5178 | fraction |
| margin to the exit reel minimum | -0.232 | fraction |
| chatter critical speed without bite damping | 6.3631 | m/s |
| speed-consistent chatter critical speed | 16.766 | m/s |
| gauge response to entry tension (position control) | -5.3555e-14 | m/Pa |
| entry tension ripple per revolution | 95000 | Pa |
| next pass: separating force | 1.8433e+06 | N |
| next pass: motor power | 61317 | W |
| next pass: strip exit temperature | 339.21 | K |

**A1. Set-up values, relative steps. Cells: E at the smaller step / at the larger step (per cent per per cent); rows marked "abs": change of the output per 100 % of the input.**

| output | mode | exit gauge of this pass (= entry gauge of the next) | exit speed | exit speed, friction following the closure | entry tension | exit tension | oil viscosity | oil viscosity, friction following the closure | spray coefficient | work roll radius | roll roughness Rq | roll roughness Rq, friction following the closure |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | -2.31 / -2.32 | 0 / 0 | -1.14 / -1.14 | -0.148 / -0.148 | -0.263 / -0.263 | 0 / 0 | -1.14 / -1.14 | 0 / 0 | +1.62 / +1.62 | 0 / 0 | +0.411 / +0.411 |
| torque per work roll | E | -2.42 / -2.42 | 0 / 0 | -0.839 / -0.839 | +0.000318 / +0.000315 | -0.217 / -0.217 | 0 / 0 | -0.839 / -0.839 | 0 / 0 | +1.68 / +1.68 | 0 / 0 | +0.302 / +0.302 |
| motor power `motor_power_w` | E | -1.92 / -1.92 | +1 / +1 | +0.341 / +0.342 | +0.0421 / +0.0421 | -0.229 / -0.229 | 0 / 0 | -0.659 / -0.659 | 0 / 0 | +0.503 / +0.503 | 0 / 0 | +0.237 / +0.237 |
| forward slip | E | -3.12 / -3.13 | 0 / 0 | -1.13 / -1.13 | -0.262 / -0.262 | +0.0703 / +0.0703 | 0 / 0 | -1.13 / -1.13 | 0 / 0 | +1.12 / +1.12 | 0 / 0 | +0.406 / +0.406 |
| oil film `film_thickness_m` | E | +1.46 / +1.46 | +1 / +1 | +1.11 / +1.11 | +0.0898 / +0.0898 | -0.00654 / -0.00654 | +1 / +1 | +1.11 / +1.11 | 0 / 0 | +0.396 / +0.396 | 0 / 0 | -0.0378 / -0.0378 |
| closure friction `computed_friction_coefficient` | E | -0.485 / -0.485 | -0.333 / -0.333 | -0.368 / -0.368 | -0.0299 / -0.0299 | +0.00217 / +0.00217 | -0.333 / -0.333 | -0.368 / -0.368 | 0 / 0 | -0.132 / -0.132 | +0.12 / +0.12 | +0.132 / +0.132 |
| strip temperature rise | E | -2.86 / -2.86 | 0 / 0 | -0.645 / -0.644 | -0.115 / -0.115 | -0.0449 / -0.0449 | 0 / 0 | -0.645 / -0.644 | 0 / 0 | +0.492 / +0.492 | 0 / 0 | +0.232 / +0.232 |
| strip exit temperature `exit_temperature_k` | abs, K | -58 / -58.1 | 0 / 0 | -13.1 / -13.1 | -2.33 / -2.33 | -0.911 / -0.911 | 0 / 0 | -13.1 / -13.1 | 0 / 0 | +9.98 / +9.97 | 0 / 0 | +4.71 / +4.7 |
| computed strip heat share | E | +1.58 / +1.58 | +0.591 / +0.591 | +0.769 / +0.768 | +0.0336 / +0.0336 | +0.0436 / +0.0436 | +0.191 / +0.191 | +0.368 / +0.368 | 0 / 0 | -0.299 / -0.299 | 0 / 0 | -0.0638 / -0.0638 |
| coil hottest point after 24 h | abs, K | -17.9 / -17.9 | 0 / 0 | -3.66 / -3.66 | -0.654 / -0.654 | -0.255 / -0.255 | 0 / 0 | -3.66 / -3.66 | 0 / 0 | +2.8 / +2.79 | 0 / 0 | +1.32 / +1.32 |
| thermal crown `thermal_crown_m` | E | -1.86 / -1.86 | +1 / +1 | +0.355 / +0.356 | -0.115 / -0.115 | -0.0449 / -0.0449 | 0 / 0 | -0.645 / -0.644 | -0.988 / -0.99 | +0.478 / +0.478 | 0 / 0 | +0.232 / +0.232 |
| roll surface excess temperature | E | -1.86 / -1.86 | +1 / +1 | +0.355 / +0.356 | -0.115 / -0.115 | -0.0449 / -0.0449 | 0 / 0 | -0.645 / -0.644 | -0.968 / -0.97 | -0.509 / -0.51 | 0 / 0 | +0.232 / +0.232 |
| strip crown, pointwise | E | +2.37 / +2.35 | -0.239 / -0.24 | +0.505 / +0.494 | +0.0517 / +0.0517 | -0.0501 / -0.0499 | 0 / 0 | +0.749 / +0.747 | +0.273 / +0.274 | -0.998 / -0.994 | 0 / 0 | -0.269 / -0.269 |
| strip crown, kernel | E | +2.04 / +2 | -0.224 / -0.222 | +0.177 / +0.161 | -0.0602 / -0.0602 | +0.13 / +0.13 | 0 / 0 | +0.401 / +0.397 | +0.258 / +0.258 | -0.888 / -0.881 | 0 / 0 | -0.142 / -0.144 |
| edge drop, pointwise | E | +3.56 / +3.52 | -1.15 / -1.15 | -0.282 / -0.304 | +0.1 / +0.1 | -0.123 / -0.122 | 0 / 0 | +0.881 / +0.877 | +1.21 / +1.22 | -1.55 / -1.55 | 0 / 0 | -0.316 / -0.317 |
| edge drop, kernel | E | +3.31 / +3.21 | -1.1 / -1.1 | -0.524 / -0.566 | -0.00776 / -0.00778 | +0.067 / +0.0683 | 0 / 0 | +0.573 / +0.567 | +1.16 / +1.16 | -1.49 / -1.48 | 0 / 0 | -0.2 / -0.205 |
| kiss force, pointwise | E | -11.9 / -11.9 | -3.28 / -3.27 | -8.93 / -8.88 | -0.643 / -0.644 | -1.62 / -1.62 | 0 / 0 | -5.69 / -5.68 | +3.03 / +3.03 | +7.52 / +7.5 | 0 / 0 | +2.04 / +2.05 |
| kiss force, kernel | E | -11.1 / -11 | -3.02 / -3.03 | -8.42 / -8.32 | -0.619 / -0.619 | -1.5 / -1.5 | 0 / 0 | -5.39 / -5.38 | +2.8 / +2.81 | +7.15 / +7.12 | 0 / 0 | +1.93 / +1.94 |
| screw load, pointwise | E | -2.74 / -2.75 | -0.148 / -0.148 | -1.49 / -1.49 | -0.171 / -0.171 | -0.324 / -0.325 | 0 / 0 | -1.35 / -1.35 | +0.137 / +0.137 | +1.88 / +1.88 | 0 / 0 | +0.485 / +0.485 |
| low-order flatness (order 2), pointwise | abs, I-units | +377.2 / +372.3 | -42.3 / -42.5 | +181.2 / +178.5 | +14.3 / +14.3 | -12.9 / -12.8 | 0 / 0 | +224.5 / +224.1 | +51.6 / +51.9 | -288.8 / -287.8 | 0 / 0 | -80.8 / -80.8 |
| low-order flatness (order 2), kernel | abs, I-units | +2608 / +2522 | -364.9 / -360.5 | +748.5 / +708.7 | -189.1 / -189.2 | +395.9 / +396.8 | 0 / 0 | +1111 / +1104 | +455.3 / +453.7 | -2404 / -2388 | 0 / 0 | -395.4 / -399.1 |
| bending for a flat low-order profile, pointwise | abs, N per chock | -3.7e+05 / -3.717e+05 | -7.385e+04 / -7.381e+04 | -2.697e+05 / -2.695e+05 | -2.322e+04 / -2.322e+04 | -5.256e+04 / -5.258e+04 | 0 / 0 | -1.961e+05 / -1.961e+05 | +7.245e+04 / +7.254e+04 | +2.044e+05 / +2.042e+05 | 0 / 0 | +7.054e+04 / +7.053e+04 |
| bending for a flat low-order profile, kernel | abs, N per chock | -3.771e+05 / -3.779e+05 | -7.485e+04 / -7.495e+04 | -2.771e+05 / -2.765e+05 | -2.42e+04 / -2.42e+04 | -5.346e+04 / -5.348e+04 | 0 / 0 | -2.021e+05 / -2.022e+05 | +7.345e+04 / +7.365e+04 | +2.095e+05 / +2.091e+05 | 0 / 0 | +7.264e+04 / +7.27e+04 |
| roll-surface gap outside the strip (open-gap model) | abs, m | +0.000161 / +0.000162 | +4.32e-05 / +4.32e-05 | +0.000122 / +0.000122 | +8.98e-06 / +8.98e-06 | +2.22e-05 / +2.22e-05 | 0 / 0 | +7.87e-05 / +7.87e-05 | -4.02e-05 / -4.02e-05 | -8.53e-05 / -8.53e-05 | 0 / 0 | -2.83e-05 / -2.83e-05 |
| kiss stiffness, pointwise | E | -6.78 / -5.73 nl | -1.34 / -0.927 nl | -4.54 / -4.32 | -0.464 / -0.452 | -0.999 / -0.864 | 0 / 0 | -3.19 / -3.39 | +1.24 / +0.846 nl | +4.55 / +4.63 | 0 / 0 | +1.47 / +1.19 nl |
| share of a load step reaching the strip | E | +1.15 / +0.912 nl | +0.378 / +0.263 nl | +0.796 / +0.764 | +0.0819 / +0.079 | +0.192 / +0.155 nl | 0 / 0 | +0.412 / +0.469 | -0.349 / -0.239 nl | -0.686 / -0.714 | 0 / 0 | -0.236 / -0.159 nl |
| crown heredity coefficient, pointwise | E | +0.0038 / +0.00241 nl | +0.00141 / +0.00177 nl | +0.00281 / +0.00215 nl | -0.000111 / -0.000118 | +0.000718 / +0.000839 | 0 / 0 | +0.000778 / +0.000705 | -0.00125 / -0.00157 nl | -0.00275 / -0.00247 | 0 / 0 | -1.42e-05 / -0.000259 nl |
| crown heredity coefficient, kernel | E | +0.0272 / +0.0281 | +0.017 / +0.0131 nl | +0.0218 / +0.0204 | +0.00287 / +0.00287 | +0.00599 / +0.00553 | 0 / 0 | +0.0118 / +0.00789 nl | -0.0154 / -0.0124 nl | -0.0174 / -0.0162 | 0 / 0 | -0.00743 / -0.00492 nl |
| margin to the force limit | abs, fraction | +0.446 / +0.447 | 0 / 0 | +0.22 / +0.22 | +0.0286 / +0.0286 | +0.0507 / +0.0507 | 0 / 0 | +0.22 / +0.22 | 0 / 0 | -0.312 / -0.312 | 0 / 0 | -0.0793 / -0.0792 |
| margin to the power curve | abs, fraction | +0.304 / +0.303 | -0.158 / -0.158 | -0.0537 / -0.0539 | -0.00664 / -0.00664 | +0.036 / +0.036 | 0 / 0 | +0.104 / +0.104 | 0 / 0 | -0.0794 / -0.0793 | 0 / 0 | -0.0374 / -0.0374 |
| margin to the roll speed limit | abs, fraction | -0.218 / -0.218 | -0.437 / -0.437 | -0.516 / -0.516 | -0.0183 / -0.0183 | +0.0049 / +0.0049 | 0 / 0 | -0.0787 / -0.0787 | 0 / 0 | +0.078 / +0.078 | 0 / 0 | +0.0283 / +0.0283 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | -0.482 / -0.482 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | +0.768 / +0.768 | 0 / 0 | 0 / 0 | 0 / 0 | +0.768 / +0.768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | +1.5 / +1.51 | 0 / 0 | +0.231 / +0.23 | -0.0134 / -0.0134 | -0.0881 / -0.0881 | 0 / 0 | +0.231 / +0.23 | 0 / 0 | -0.464 / -0.464 | 0 / 0 | -0.0832 / -0.0831 |
| speed-consistent chatter critical speed | E | -0.508 / -0.509 | +0.611 / +0.611 | -0.00996 / -0.01 | -0.0914 / -0.0914 | -0.0991 / -0.0992 | -0.0948 / -0.0949 | -0.716 / -0.717 | 0 / 0 | +0.527 / +0.527 | +0.0341 / +0.0341 | +0.257 / +0.257 |
| gauge response to entry tension (position control) | E | -0.00638 / -0.0078 nl | 0 / 0 | +0.918 / +0.92 | +0.362 / +0.362 | +0.032 / +0.0321 | 0 / 0 | +0.918 / +0.92 | 0 / 0 | -0.776 / -0.777 | 0 / 0 | -0.33 / -0.33 |
| entry tension ripple per revolution | E | +1.27 / +1.27 | +0.0384 / +0.0388 | -0.684 / -0.683 | -0.354 / -0.354 | +0.0611 / +0.0611 | 0 / 0 | -0.723 / -0.723 | 0 / 0 | +0.436 / +0.437 | 0 / 0 | +0.26 / +0.26 |
| next pass: separating force | E | +1.78 / +1.78 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | -1.47 / -1.47 | 0 / 0 | +2.16 / +2.16 | 0 / 0 | +0.529 / +0.529 |
| next pass: motor power | E | +2.24 / +2.24 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | -0.519 / -0.519 | 0 / 0 | +0.299 / +0.299 | 0 / 0 | +0.187 / +0.187 |
| next pass: strip exit temperature | abs, K | +57.5 / +57.5 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | -13.3 / -13.3 | 0 / 0 | +7.68 / +7.68 | 0 / 0 | +4.81 / +4.8 |

**A2. Set-up values, absolute steps. Cells: fraction of the output per unit named in the column head; rows marked "abs": change of the output per that unit.**

| output | mode | oil inlet temperature [per K] | oil inlet temperature [per K], friction following the closure | bending [per 10 kN per chock] | ground camber, radius [per um] | coolant temperature [per K] | coil start temperature [per K] |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | 0 / 0 | +0.0171 / +0.0171 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| torque per work roll | E | 0 / 0 | +0.0126 / +0.0126 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | 0 / 0 | +0.00989 / +0.00987 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| forward slip | E | 0 / 0 | +0.0169 / +0.0169 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -0.015 / -0.015 | -0.0166 / -0.0166 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.00499 / +0.00499 | +0.00551 / +0.00551 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | 0 / 0 | +0.00967 / +0.00964 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | 0 / 0 | +0.196 / +0.196 | 0 / 0 | 0 / 0 | 0 / 0 | +1 / +1 |
| computed strip heat share | E | -0.00287 / -0.00287 | -0.00553 / -0.00554 | 0 / 0 | 0 / 0 | +0.0271 / +0.0271 | -0.0271 / -0.0271 |
| coil hottest point after 24 h | abs, K | 0 / 0 | +0.0549 / +0.0548 | 0 / 0 | 0 / 0 | 0 / 0 | +0.28 / +0.28 |
| thermal crown `thermal_crown_m` | E | 0 / 0 | +0.00967 / +0.00964 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| roll surface excess temperature | E | 0 / 0 | +0.00967 / +0.00964 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip crown, pointwise | E | 0 / 0 | -0.0112 / -0.0112 | -0.0377 / -0.0402 | -0.0307 / -0.0309 | 0 / 0 | 0 / 0 |
| strip crown, kernel | E | 0 / 0 | -0.00599 / -0.00583 | -0.0358 / -0.0378 | -0.0302 / -0.0304 | 0 / 0 | 0 / 0 |
| edge drop, pointwise | E | 0 / 0 | -0.0131 / -0.013 | -0.123 / -0.129 | -0.0387 / -0.0391 | 0 / 0 | 0 / 0 |
| edge drop, kernel | E | 0 / 0 | -0.00857 / -0.00814 | -0.117 / -0.122 | -0.037 / -0.0377 | 0 / 0 | 0 / 0 |
| kiss force, pointwise | E | 0 / 0 | +0.085 / +0.0843 | -0.451 / -0.43 | -0.12 / -0.118 | 0 / 0 | 0 / 0 |
| kiss force, kernel | E | 0 / 0 | +0.0807 / +0.0797 | -0.414 / -0.398 | -0.114 / -0.112 | 0 / 0 | 0 / 0 |
| screw load, pointwise | E | 0 / 0 | +0.0202 / +0.0201 | -0.00378 / -0.00285 nl | -0.00545 / -0.00537 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | 0 / 0 | -3.36 / -3.36 | -8.71 / -9.35 | -8.76 / -8.81 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | 0 / 0 | -16.6 / -16.2 | -77.8 / -82.8 | -81.9 / -82.5 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | 0 / 0 | +2938 / +2930 | -852.4 / -712 nl | -5111 / -5098 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, kernel | abs, N per chock | 0 / 0 | +3030 / +3019 | -962.1 / -846.2 | -5243 / -5227 | 0 / 0 | 0 / 0 |
| roll-surface gap outside the strip (open-gap model) | abs, m | 0 / 0 | -1.18e-06 / -1.18e-06 | +7.91e-06 / +7.91e-06 | +1.81e-06 / +1.81e-06 | 0 / 0 | 0 / 0 |
| kiss stiffness, pointwise | E | 0 / 0 | +0.0519 / +0.0485 | -0.0988 / -0.131 nl | -0.0371 / -0.0342 | 0 / 0 | 0 / 0 |
| share of a load step reaching the strip | E | 0 / 0 | -0.00734 / -0.00671 | +0.0281 / +0.0422 nl | +0.0105 / +0.00997 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, pointwise | E | 0 / 0 | -1.49e-05 / -7.33e-06 nl | +0.000179 / +0.000235 nl | +7.6e-05 / +7.15e-05 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, kernel | E | 0 / 0 | -0.000138 / -0.000115 nl | +0.00124 / +0.00179 nl | +0.00058 / +0.000598 | 0 / 0 | 0 / 0 |
| margin to the force limit | abs, fraction | 0 / 0 | -0.0033 / -0.0033 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | 0 / 0 | -0.00156 / -0.00156 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | 0 / 0 | +0.00118 / +0.00118 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | 0 / 0 | -0.00346 / -0.00343 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| speed-consistent chatter critical speed | E | +0.00142 / +0.00142 | +0.0107 / +0.0107 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| gauge response to entry tension (position control) | E | 0 / 0 | -0.0138 / -0.0139 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| entry tension ripple per revolution | E | 0 / 0 | +0.0108 / +0.0109 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: separating force | E | 0 / 0 | +0.0221 / +0.0221 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: motor power | E | 0 / 0 | +0.00779 / +0.00779 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: strip exit temperature | abs, K | 0 / 0 | +0.2 / +0.2 | 0 / 0 | 0 / 0 | 0 / 0 | +1 / +1 |

**A3. Incoming strip and model assumptions, relative steps (as A1).**

| output | mode | entry gauge | entry crown | flow stress | friction coefficient | strip heat share | housing stiffness |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | +1.69 / +1.7 | 0 / 0 | +2.04 / +2.04 | +1.61 / +1.61 | 0 / 0 | 0 / 0 |
| torque per work roll | E | +2.74 / +2.74 | 0 / 0 | +1.4 / +1.4 | +1.18 / +1.18 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | +2.42 / +2.42 | 0 / 0 | +1.26 / +1.26 | +0.928 / +0.927 | 0 / 0 | 0 / 0 |
| forward slip | E | +2 / +2 | 0 / 0 | +0.842 / +0.842 | +1.59 / +1.59 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -1.86 / -1.87 | 0 / 0 | -0.456 / -0.458 | -0.148 / -0.148 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.617 / +0.621 | 0 / 0 | +0.152 / +0.152 | +0.0492 / +0.0492 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | +2.37 / +2.37 | 0 / 0 | +1.24 / +1.24 | +0.907 / +0.906 | +1 / +1 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | +48 / +48 | 0 / 0 | +25.1 / +25.1 | +18.4 / +18.4 | +20.3 / +20.3 | 0 / 0 |
| computed strip heat share | E | -1.07 / -1.08 | 0 / 0 | -0.412 / -0.413 | -0.249 / -0.249 | 0 / 0 | 0 / 0 |
| coil hottest point after 24 h | abs, K | +13.5 / +13.5 | 0 / 0 | +7.03 / +7.02 | +5.16 / +5.15 | +5.68 / +5.68 | 0 / 0 |
| thermal crown `thermal_crown_m` | E | +2.37 / +2.37 | 0 / 0 | +1.24 / +1.24 | +0.907 / +0.906 | -0.282 / -0.282 | 0 / 0 |
| roll surface excess temperature | E | +2.37 / +2.37 | 0 / 0 | +1.24 / +1.24 | +0.907 / +0.906 | -0.282 / -0.282 | 0 / 0 |
| strip crown, pointwise | E | -0.368 / -0.37 | 0 / 0 | -0.0388 / -0.0295 nl | -1.05 / -1.05 | +0.0676 / +0.0675 | 0 / 0 |
| strip crown, kernel | E | -0.145 / -0.145 | 0 / 0 | -0.488 / -0.468 | -0.563 / -0.551 | +0.0632 / +0.0632 | 0 / 0 |
| edge drop, pointwise | E | -1.71 / -1.72 | 0 / 0 | -0.316 / -0.306 | -1.23 / -1.23 | +0.325 / +0.325 | 0 / 0 |
| edge drop, kernel | E | -1.49 / -1.5 | 0 / 0 | -0.845 / -0.792 | -0.807 / -0.775 | +0.311 / +0.311 | 0 / 0 |
| kiss force, pointwise | E | +3.25 / +3.24 | 0 / 0 | +9.71 / +9.67 | +7.99 / +7.96 | +0.923 / +0.924 | 0 / 0 |
| kiss force, kernel | E | +3.07 / +3.09 | 0 / 0 | +9.19 / +9.08 | +7.58 / +7.52 | +0.853 / +0.853 | 0 / 0 |
| screw load, pointwise | E | +1.76 / +1.76 | 0 / 0 | +2.39 / +2.38 | +1.9 / +1.9 | +0.0417 / +0.0417 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | -64.5 / -65.1 | 0 / 0 | -2.93 / -0.785 nl | -315.7 / -315 | +12 / +11.9 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | +34.5 / +36.1 | 0 / 0 | -1306 / -1258 | -1563 / -1533 | +102.9 / +102.9 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | +1.817e+05 / +1.818e+05 | 0 / 0 | +3.424e+05 / +3.425e+05 | +2.759e+05 / +2.758e+05 | +2.082e+04 / +2.083e+04 | +4756 / +4757 |
| bending for a flat low-order profile, kernel | abs, N per chock | +1.853e+05 / +1.856e+05 | 0 / 0 | +3.514e+05 / +3.509e+05 | +2.845e+05 / +2.841e+05 | +2.111e+04 / +2.111e+04 | +4841 / +4842 |
| roll-surface gap outside the strip (open-gap model) | abs, m | -4.89e-05 / -4.91e-05 | 0 / 0 | -0.000135 / -0.000135 | -0.000111 / -0.000111 | -1.22e-05 / -1.22e-05 | 0 / 0 |
| kiss stiffness, pointwise | E | +1.82 / +1.66 | 0 / 0 | +5.79 / +5 | +4.68 / +4.59 | +0.409 / +0.391 | 0 / 0 |
| share of a load step reaching the strip | E | -0.35 / -0.306 | 0 / 0 | -0.986 / -0.811 nl | -0.634 / -0.631 | -0.115 / -0.11 | 0 / 0 |
| crown heredity coefficient, pointwise | E | +0.00493 / +0.00462 | -0.0066 / -0.0066 | -0.00448 / -0.00333 nl | -0.00138 / -0.000684 nl | -0.000391 / -0.00038 | 0 / 0 |
| crown heredity coefficient, kernel | E | -0.0195 / -0.0128 nl | -0.00676 / -0.00676 | -0.0182 / -0.0156 | -0.013 / -0.0102 nl | -0.0048 / -0.00479 | 0 / 0 |
| margin to the force limit | abs, fraction | -0.327 / -0.327 | 0 / 0 | -0.393 / -0.393 | -0.31 / -0.31 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | -0.382 / -0.382 | 0 / 0 | -0.199 / -0.199 | -0.146 / -0.146 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | +0.14 / +0.14 | 0 / 0 | +0.0586 / +0.0587 | +0.111 / +0.111 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | -0.482 / -0.482 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | -1.04 / -1.05 | 0 / 0 | +0.498 / +0.499 | -0.325 / -0.323 | 0 / 0 | +0.000223 / +0.000219 |
| speed-consistent chatter critical speed | E | +0.0275 / +0.0245 | 0 / 0 | +0.863 / +0.863 | +0.874 / +0.874 | 0 / 0 | +0.15 / +0.15 |
| gauge response to entry tension (position control) | E | +1.78 / +1.78 | 0 / 0 | -1.65 / -1.66 | -1.29 / -1.3 | 0 / 0 | -0.0195 / -0.0195 |
| entry tension ripple per revolution | E | -1.72 / -1.74 | 0 / 0 | +1.13 / +1.13 | +1.02 / +1.02 | 0 / 0 | +0.00825 / +0.00825 |
| next pass: separating force | E | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: motor power | E | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| next pass: strip exit temperature | abs, K | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | +26.1 / +26.1 | 0 / 0 |

Steps used (relative steps as fractions; temperatures in K, bending in N per chock, camber in m): exit gauge of this pass (= entry gauge of the next): 0.02 and 0.05; exit speed: 0.02 and 0.05; entry tension: 0.02 and 0.05; exit tension: 0.02 and 0.05; oil inlet temperature: 2 and 5; oil viscosity: 0.02 and 0.05; bending: 10000 and 25000; ground camber, radius: 2e-06 and 5e-06; spray coefficient: 0.02 and 0.05; coolant temperature: 2 and 5; coil start temperature: 2 and 5; work roll radius: 0.02 and 0.035; roll roughness Rq: 0.02 and 0.05; entry gauge: 0.02 and 0.05; entry crown: 0.02 and 0.05; flow stress: 0.02 and 0.05; friction coefficient: 0.02 and 0.05; strip heat share: 0.02 and 0.05; housing stiffness: 0.02 and 0.05.

Largest elasticities (relative steps, |E| at the smaller step):

- kiss force, pointwise against exit gauge of this pass (= entry gauge of the next): -11.9 (larger step -11.9)
- kiss force, kernel against exit gauge of this pass (= entry gauge of the next): -11.1 (larger step -11)
- kiss force, pointwise against flow stress: +9.71 (larger step +9.67)
- kiss force, kernel against flow stress: +9.19 (larger step +9.08)
- kiss force, pointwise against exit speed, friction following the closure: -8.93 (larger step -8.88)
- kiss force, kernel against exit speed, friction following the closure: -8.42 (larger step -8.32)
- kiss force, pointwise against friction coefficient: +7.99 (larger step +7.96)
- kiss force, kernel against friction coefficient: +7.58 (larger step +7.52)
- kiss force, pointwise against work roll radius: +7.52 (larger step +7.5)
- kiss force, kernel against work roll radius: +7.15 (larger step +7.12)
- kiss stiffness, pointwise against exit gauge of this pass (= entry gauge of the next): -6.78 (larger step -5.73)
- kiss stiffness, pointwise against flow stress: +5.79 (larger step +5)
- kiss force, pointwise against oil viscosity, friction following the closure: -5.69 (larger step -5.68)
- kiss force, kernel against oil viscosity, friction following the closure: -5.39 (larger step -5.38)
- kiss stiffness, pointwise against friction coefficient: +4.68 (larger step +4.59)
- kiss stiffness, pointwise against work roll radius: +4.55 (larger step +4.63)
- kiss stiffness, pointwise against exit speed, friction following the closure: -4.54 (larger step -4.32)
- edge drop, pointwise against exit gauge of this pass (= entry gauge of the next): +3.56 (larger step +3.52)
- edge drop, kernel against exit gauge of this pass (= entry gauge of the next): +3.31 (larger step +3.21)
- kiss force, pointwise against exit speed: -3.28 (larger step -3.27)
- kiss force, pointwise against entry gauge: +3.25 (larger step +3.24)
- kiss stiffness, pointwise against oil viscosity, friction following the closure: -3.19 (larger step -3.39)
- forward slip against exit gauge of this pass (= entry gauge of the next): -3.12 (larger step -3.13)
- kiss force, kernel against entry gauge: +3.07 (larger step +3.09)
- kiss force, pointwise against spray coefficient: +3.03 (larger step +3.03)

Status words, flags or sections that changed inside a stencil (run key: input | step | sign | a = friction as entered, b = friction following the closure):

- exit_speed|0.05|-1|b: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- oil_inlet_temperature|5|+1|b: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- bending_per_chock|25000|-1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- work_roll_ground_camber|5e-06|-1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- flow_stress|0.05|+1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']
- flow_stress|0.05|-1|a: flags differ from base: ['CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE']
- friction_coefficient|0.05|+1|a: flags differ from base: ['KISS_SET_CHANGED_WITHIN_STEP']


#### Case pass F2, 30 → 18 µm at 10 m/s (the pass that makes the product)

Base values of case pass F2 `[computed, prototypes/p03_house3_runs.py]`:

| output | base value | unit |
|---|---|---|
| separating force `force_n` | 1.8433e+06 | N |
| torque per work roll | 541.31 | N m |
| motor power `motor_power_w` | 61317 | W |
| forward slip | 0.30787 | 1 |
| oil film `film_thickness_m` | 8.893e-08 | m |
| closure friction `computed_friction_coefficient` | 0.065455 | 1 |
| strip temperature rise | 26.063 | K |
| strip exit temperature `exit_temperature_k` | 339.21 | K |
| computed strip heat share | 0.21016 | 1 |
| coil hottest point after 24 h | 310.88 | K |
| thermal crown `thermal_crown_m` | 5.3163e-06 | m |
| roll surface excess temperature | 7.1562 | K |
| strip crown, pointwise | 1.7859e-08 | m |
| strip crown, kernel | 1.3925e-07 | m |
| edge drop, pointwise | 5.4864e-09 | m |
| edge drop, kernel | 4.2589e-08 | m |
| kiss force, pointwise | 5.0661e+05 | N |
| kiss force, kernel | 5.1322e+05 | N |
| screw load, pointwise | 2.3519e+06 | N |
| low-order flatness (order 2), pointwise | 159.44 | I-units |
| low-order flatness (order 2), kernel | 1246.2 | I-units |
| bending for a flat low-order profile, pointwise | 3.0267e+05 | N per chock |
| bending for a flat low-order profile, kernel | 3.0569e+05 | N per chock |
| roll-surface gap outside the strip (open-gap model) | -0.00010851 | m |
| kiss stiffness, pointwise | 1.3987e+11 | N/m |
| share of a load step reaching the strip | 0.68273 | 1 |
| crown heredity coefficient, pointwise | 0.98753 | 1 |
| crown heredity coefficient, kernel | 0.97751 | 1 |
| margin to the force limit | 0.69125 | fraction |
| margin to the power curve | 0.90567 | fraction |
| margin to the roll speed limit | 0.69416 | fraction |
| margin to the entry reel maximum | 0.68588 | fraction |
| margin to the exit reel minimum | -0.51616 | fraction |
| chatter critical speed without bite damping | 4.6717 | m/s |
| speed-consistent chatter critical speed | 17.62 | m/s |
| gauge response to entry tension (position control) | -2.0289e-14 | m/Pa |
| entry tension ripple per revolution | 1.0768e+05 | Pa |

**A1. Set-up values, relative steps. Cells: E at the smaller step / at the larger step (per cent per per cent); rows marked "abs": change of the output per 100 % of the input.**

| output | mode | exit gauge of this pass (the product gauge) | exit speed | exit speed, friction following the closure | entry tension | exit tension | oil viscosity | oil viscosity, friction following the closure | spray coefficient | work roll radius | roll roughness Rq | roll roughness Rq, friction following the closure |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | -2.94 / -2.96 | 0 / 0 | -1.47 / -1.47 | -0.127 / -0.127 | -0.428 / -0.428 | 0 / 0 | -1.47 / -1.47 | 0 / 0 | +2.16 / +2.16 | 0 / 0 | +0.529 / +0.529 |
| torque per work roll | E | -2.17 / -2.16 | 0 / 0 | -0.693 / -0.692 | -0.0638 / -0.0638 | -0.116 / -0.116 | 0 / 0 | -0.693 / -0.692 | 0 / 0 | +1.47 / +1.47 | 0 / 0 | +0.249 / +0.249 |
| motor power `motor_power_w` | E | -1.53 / -1.52 | +1 / +1 | +0.481 / +0.481 | -0.00964 / -0.00964 | -0.141 / -0.141 | 0 / 0 | -0.519 / -0.519 | 0 / 0 | +0.299 / +0.299 | 0 / 0 | +0.187 / +0.187 |
| forward slip | E | -2.69 / -2.69 | 0 / 0 | -0.737 / -0.737 | -0.23 / -0.23 | +0.108 / +0.108 | 0 / 0 | -0.737 / -0.737 | 0 / 0 | +0.743 / +0.743 | 0 / 0 | +0.265 / +0.265 |
| oil film `film_thickness_m` | E | +1.54 / +1.55 | +1 / +1 | +1.1 / +1.1 | +0.0987 / +0.0987 | -0.0142 / -0.0142 | +1 / +1 | +1.1 / +1.1 | 0 / 0 | +0.402 / +0.402 | 0 / 0 | -0.035 / -0.035 |
| closure friction `computed_friction_coefficient` | E | -0.482 / -0.483 | -0.312 / -0.312 | -0.343 / -0.343 | -0.0308 / -0.0308 | +0.00443 / +0.00444 | -0.312 / -0.312 | -0.343 / -0.343 | 0 / 0 | -0.126 / -0.126 | +0.112 / +0.112 | +0.123 / +0.123 |
| strip temperature rise | E | -2.5 / -2.49 | 0 / 0 | -0.512 / -0.511 | -0.142 / -0.142 | +0.00668 / +0.0067 | 0 / 0 | -0.512 / -0.511 | 0 / 0 | +0.295 / +0.295 | 0 / 0 | +0.184 / +0.184 |
| strip exit temperature `exit_temperature_k` | abs, K | -65.1 / -64.9 | 0 / 0 | -13.3 / -13.3 | -3.69 / -3.69 | +0.174 / +0.175 | 0 / 0 | -13.3 / -13.3 | 0 / 0 | +7.68 / +7.68 | 0 / 0 | +4.81 / +4.8 |
| computed strip heat share | E | +1.78 / +1.79 | +0.591 / +0.591 | +0.856 / +0.856 | +0.0359 / +0.0359 | +0.0857 / +0.0857 | +0.166 / +0.166 | +0.431 / +0.431 | 0 / 0 | -0.461 / -0.461 | 0 / 0 | -0.0952 / -0.0952 |
| coil hottest point after 24 h | abs, K | -23.1 / -23.1 | 0 / 0 | -4.14 / -4.13 | -1.14 / -1.14 | +0.054 / +0.0541 | 0 / 0 | -4.14 / -4.13 | 0 / 0 | +2.38 / +2.38 | 0 / 0 | +1.49 / +1.49 |
| thermal crown `thermal_crown_m` | E | -1.5 / -1.49 | +1 / +1 | +0.488 / +0.488 | -0.142 / -0.142 | +0.00668 / +0.0067 | 0 / 0 | -0.512 / -0.511 | -0.988 / -0.99 | +0.281 / +0.281 | 0 / 0 | +0.184 / +0.184 |
| roll surface excess temperature | E | -1.5 / -1.49 | +1 / +1 | +0.488 / +0.488 | -0.142 / -0.142 | +0.00668 / +0.0067 | 0 / 0 | -0.512 / -0.511 | -0.968 / -0.97 | -0.706 / -0.706 | 0 / 0 | +0.184 / +0.184 |
| strip crown, pointwise | E | +2.58 / +2.59 | -0.07 / -0.07 | +0.953 / +0.954 | +0.0203 / +0.0203 | +0.164 / +0.164 | 0 / 0 | +1.02 / +1.02 | +0.0883 / +0.0885 | -1.72 / -1.72 | 0 / 0 | -0.368 / -0.368 |
| strip crown, kernel | E | +4.28 / +4.28 | -0.0694 / -0.0694 | +1.46 / +1.46 | -0.181 / -0.181 | +0.786 / +0.786 | 0 / 0 | +1.53 / +1.53 | +0.0877 / +0.0879 | -2.98 / -2.98 | 0 / 0 | -0.551 / -0.551 |
| edge drop, pointwise | E | +3.62 / +3.64 | -0.392 / -0.392 | +0.932 / +0.933 | +0.088 / +0.088 | +0.179 / +0.179 | 0 / 0 | +1.32 / +1.33 | +0.432 / +0.433 | -2.3 / -2.31 | 0 / 0 | -0.477 / -0.477 |
| edge drop, kernel | E | +5.29 / +5.31 | -0.391 / -0.391 | +1.43 / +1.43 | -0.113 / -0.113 | +0.797 / +0.797 | 0 / 0 | +1.82 / +1.83 | +0.43 / +0.431 | -3.55 / -3.55 | 0 / 0 | -0.657 / -0.656 |
| kiss force, pointwise | E | -4.38 / -4.42 | -0.276 / -0.276 | -2.44 / -2.44 | -0.165 / -0.165 | -0.66 / -0.661 | 0 / 0 | -2.16 / -2.16 | +0.255 / +0.255 | +3.07 / +3.08 | 0 / 0 | +0.777 / +0.777 |
| kiss force, kernel | E | -4.31 / -4.35 | -0.273 / -0.273 | -2.41 / -2.41 | -0.167 / -0.167 | -0.648 / -0.648 | 0 / 0 | -2.14 / -2.14 | +0.252 / +0.252 | +3.03 / +3.03 | 0 / 0 | +0.769 / +0.769 |
| screw load, pointwise | E | -3.25 / -3.28 | -0.0595 / -0.0595 | -1.68 / -1.68 | -0.135 / -0.135 | -0.478 / -0.478 | 0 / 0 | -1.62 / -1.62 | +0.0549 / +0.055 | +2.36 / +2.36 | 0 / 0 | +0.582 / +0.582 |
| low-order flatness (order 2), pointwise | abs, I-units | +247.1 / +248.4 | -4.73 / -4.73 | +158.9 / +159.1 | +2.58 / +2.59 | +27.5 / +27.5 | 0 / 0 | +163.6 / +163.8 | +7.48 / +7.51 | -272.8 / -272.7 | 0 / 0 | -58.9 / -58.9 |
| low-order flatness (order 2), kernel | abs, I-units | +4062 / +4075 | -36.6 / -36.6 | +1880 / +1881 | -231.6 / -231.6 | +992.8 / +992.7 | 0 / 0 | +1917 / +1918 | +58.1 / +58.3 | -3712 / -3709 | 0 / 0 | -690 / -689.7 |
| bending for a flat low-order profile, pointwise | abs, N per chock | -1.079e+06 / -1.089e+06 | -5.124e+04 / -5.124e+04 | -5.969e+05 / -5.979e+05 | -4.255e+04 / -4.255e+04 | -1.659e+05 / -1.659e+05 | 0 / 0 | -5.457e+05 / -5.467e+05 | +4.995e+04 / +5.005e+04 | +5.876e+05 / +5.881e+05 | 0 / 0 | +1.964e+05 / +1.963e+05 |
| bending for a flat low-order profile, kernel | abs, N per chock | -1.077e+06 / -1.087e+06 | -5.13e+04 / -5.13e+04 | -5.984e+05 / -5.994e+05 | -4.362e+04 / -4.362e+04 | -1.651e+05 / -1.651e+05 | 0 / 0 | -5.472e+05 / -5.481e+05 | +5.004e+04 / +5.013e+04 | +5.85e+05 / +5.855e+05 | 0 / 0 | +1.969e+05 / +1.968e+05 |
| roll-surface gap outside the strip (open-gap model) | abs, m | +0.000409 / +0.000412 | +2.59e-05 / +2.59e-05 | +0.00023 / +0.000231 | +1.56e-05 / +1.56e-05 | +6.26e-05 / +6.26e-05 | 0 / 0 | +0.000204 / +0.000205 | -2.41e-05 / -2.41e-05 | -0.000214 / -0.000214 | 0 / 0 | -7.36e-05 / -7.36e-05 |
| kiss stiffness, pointwise | E | -3.62 / -3.68 | -0.0263 / -0.0263 | -2.04 / -2.05 | -0.126 / -0.126 | -0.598 / -0.598 | 0 / 0 | -2.01 / -2.02 | +0.0244 / +0.0244 | +2.84 / +2.85 | 0 / 0 | +0.724 / +0.724 |
| share of a load step reaching the strip | E | +0.0378 / +0.0381 | +0.00835 / +0.00835 | +0.0283 / +0.0283 | +0.00279 / +0.00279 | +0.00449 / +0.0045 | 0 / 0 | +0.02 / +0.0199 | -0.00773 / -0.00774 | -0.0206 / -0.0206 | 0 / 0 | -0.00719 / -0.00718 |
| crown heredity coefficient, pointwise | E | -0.000442 / -0.000441 | +9.73e-06 / +9.73e-06 | -0.000721 / -0.000721 | -0.00014 / -0.00014 | +0.000264 / +0.000264 | 0 / 0 | -0.000731 / -0.000731 | -1.24e-05 / -1.25e-05 | +0.00047 / +0.00047 | 0 / 0 | +0.000263 / +0.000263 |
| crown heredity coefficient, kernel | E | -0.0232 / -0.0235 | +7.46e-05 / +7.46e-05 | -0.0115 / -0.0115 | +0.00125 / +0.00125 | -0.00518 / -0.00518 | 0 / 0 | -0.0116 / -0.0116 | -9.55e-05 / -9.58e-05 | +0.0183 / +0.0183 | 0 / 0 | +0.00417 / +0.00417 |
| margin to the force limit | abs, fraction | +0.909 / +0.915 | 0 / 0 | +0.454 / +0.455 | +0.0392 / +0.0392 | +0.132 / +0.132 | 0 / 0 | +0.454 / +0.455 | 0 / 0 | -0.667 / -0.668 | 0 / 0 | -0.163 / -0.163 |
| margin to the power curve | abs, fraction | +0.145 / +0.144 | -0.0943 / -0.0943 | -0.0453 / -0.0454 | +0.000909 / +0.00091 | +0.0133 / +0.0133 | 0 / 0 | +0.049 / +0.0489 | 0 / 0 | -0.0282 / -0.0282 | 0 / 0 | -0.0176 / -0.0176 |
| margin to the roll speed limit | abs, fraction | -0.193 / -0.193 | -0.306 / -0.306 | -0.359 / -0.359 | -0.0166 / -0.0166 | +0.00775 / +0.00775 | 0 / 0 | -0.0531 / -0.0531 | 0 / 0 | +0.0535 / +0.0535 | 0 / 0 | +0.0191 / +0.0191 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | -0.314 / -0.314 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | +0.484 / +0.484 | 0 / 0 | 0 / 0 | 0 / 0 | +0.484 / +0.484 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | +1.39 / +1.39 | 0 / 0 | +0.527 / +0.526 | +0.0901 / +0.0901 | -0.138 / -0.138 | 0 / 0 | +0.527 / +0.526 | 0 / 0 | -0.752 / -0.751 | 0 / 0 | -0.19 / -0.19 |
| speed-consistent chatter critical speed | E | -0.589 / -0.589 | +0.622 / +0.622 | -0.0208 / -0.0208 | -0.0906 / -0.0906 | -0.0682 / -0.0682 | -0.214 / -0.214 | -0.857 / -0.859 | 0 / 0 | +0.324 / +0.324 | +0.077 / +0.077 | +0.308 / +0.308 |
| gauge response to entry tension (position control) | E | +0.739 / +0.744 | 0 / 0 | +1.11 / +1.11 | +0.353 / +0.353 | +0.184 / +0.184 | 0 / 0 | +1.11 / +1.11 | 0 / 0 | -1.22 / -1.22 | 0 / 0 | -0.399 / -0.399 |
| entry tension ripple per revolution | E | +1.63 / +1.64 | +0.0509 / +0.0515 | -0.338 / -0.337 | -0.362 / -0.362 | +0.19 / +0.19 | 0 / 0 | -0.389 / -0.389 | 0 / 0 | -0.0177 / -0.018 | 0 / 0 | +0.14 / +0.14 |

**A2. Set-up values, absolute steps. Cells: fraction of the output per unit named in the column head; rows marked "abs": change of the output per that unit.**

| output | mode | oil inlet temperature [per K] | oil inlet temperature [per K], friction following the closure | bending [per 10 kN per chock] | ground camber, radius [per um] | coolant temperature [per K] | coil start temperature [per K] |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | 0 / 0 | +0.0221 / +0.0221 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| torque per work roll | E | 0 / 0 | +0.0104 / +0.0104 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | 0 / 0 | +0.00779 / +0.00779 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| forward slip | E | 0 / 0 | +0.0111 / +0.0111 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -0.015 / -0.015 | -0.0165 / -0.0165 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.00468 / +0.00468 | +0.00514 / +0.00514 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | 0 / 0 | +0.00768 / +0.00768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | 0 / 0 | +0.2 / +0.2 | 0 / 0 | 0 / 0 | 0 / 0 | +1 / +1 |
| computed strip heat share | E | -0.00249 / -0.0025 | -0.00647 / -0.00648 | 0 / 0 | 0 / 0 | +0.0369 / +0.0369 | -0.0369 / -0.0369 |
| coil hottest point after 24 h | abs, K | 0 / 0 | +0.0621 / +0.062 | 0 / 0 | 0 / 0 | 0 / 0 | +0.31 / +0.31 |
| thermal crown `thermal_crown_m` | E | 0 / 0 | +0.00768 / +0.00768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| roll surface excess temperature | E | 0 / 0 | +0.00768 / +0.00768 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| strip crown, pointwise | E | 0 / 0 | -0.0154 / -0.0154 | -0.0194 / -0.0194 | -0.0211 / -0.0211 | 0 / 0 | 0 / 0 |
| strip crown, kernel | E | 0 / 0 | -0.023 / -0.023 | -0.0192 / -0.0192 | -0.0211 / -0.0211 | 0 / 0 | 0 / 0 |
| edge drop, pointwise | E | 0 / 0 | -0.0199 / -0.02 | -0.0684 / -0.0684 | -0.022 / -0.022 | 0 / 0 | 0 / 0 |
| edge drop, kernel | E | 0 / 0 | -0.0274 / -0.0274 | -0.068 / -0.0681 | -0.022 / -0.022 | 0 / 0 | 0 / 0 |
| kiss force, pointwise | E | 0 / 0 | +0.0324 / +0.0324 | -0.0573 / -0.0573 | -0.017 / -0.017 | 0 / 0 | 0 / 0 |
| kiss force, kernel | E | 0 / 0 | +0.032 / +0.032 | -0.0566 / -0.0566 | -0.0171 / -0.0171 | 0 / 0 | 0 / 0 |
| screw load, pointwise | E | 0 / 0 | +0.0243 / +0.0243 | -0.00383 / -0.00383 | -0.00368 / -0.00368 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | 0 / 0 | -2.46 / -2.46 | -2.22 / -2.22 | -3.25 / -3.25 | 0 / 0 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | 0 / 0 | -28.8 / -28.7 | -17.2 / -17.2 | -25.5 / -25.5 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | 0 / 0 | +8182 / +8183 | -1520 / -1519 | -5707 / -5707 | 0 / 0 | 0 / 0 |
| bending for a flat low-order profile, kernel | abs, N per chock | 0 / 0 | +8205 / +8205 | -1526 / -1525 | -5776 / -5775 | 0 / 0 | 0 / 0 |
| roll-surface gap outside the strip (open-gap model) | abs, m | 0 / 0 | -3.07e-06 / -3.07e-06 | +7.75e-06 / +7.75e-06 | +1.83e-06 / +1.83e-06 | 0 / 0 | 0 / 0 |
| kiss stiffness, pointwise | E | 0 / 0 | +0.0302 / +0.0303 | -0.00253 / -0.00254 | -0.00172 / -0.00172 | 0 / 0 | 0 / 0 |
| share of a load step reaching the strip | E | 0 / 0 | -0.000299 / -0.000298 | +0.000802 / +0.000807 | +0.000546 / +0.000547 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, pointwise | E | 0 / 0 | +1.1e-05 / +1.11e-05 | +6.02e-06 / +6.05e-06 | +7.65e-06 / +7.65e-06 | 0 / 0 | 0 / 0 |
| crown heredity coefficient, kernel | E | 0 / 0 | +0.000174 / +0.000175 | +4.63e-05 / +4.66e-05 | +5.89e-05 / +5.89e-05 | 0 / 0 | 0 / 0 |
| margin to the force limit | abs, fraction | 0 / 0 | -0.00681 / -0.00681 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | 0 / 0 | -0.000735 / -0.000734 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | 0 / 0 | +0.000796 / +0.000798 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | 0 / 0 | -0.0079 / -0.00789 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| speed-consistent chatter critical speed | E | +0.00321 / +0.00321 | +0.0129 / +0.0129 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| gauge response to entry tension (position control) | E | 0 / 0 | -0.0166 / -0.0167 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| entry tension ripple per revolution | E | 0 / 0 | +0.00584 / +0.00585 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

**A3. Incoming strip and model assumptions, relative steps (as A1).**

| output | mode | entry gauge | entry crown | flow stress | friction coefficient | strip heat share | housing stiffness |
|---|---|---|---|---|---|---|---|
| separating force `force_n` | E | +1.78 / +1.78 | 0 / 0 | +2.72 / +2.73 | +2.16 / +2.16 | 0 / 0 | 0 / 0 |
| torque per work roll | E | +2.69 / +2.69 | 0 / 0 | +1.11 / +1.11 | +1.02 / +1.01 | 0 / 0 | 0 / 0 |
| motor power `motor_power_w` | E | +2.24 / +2.24 | 0 / 0 | +0.986 / +0.984 | +0.762 / +0.76 | 0 / 0 | 0 / 0 |
| forward slip | E | +1.94 / +1.95 | 0 / 0 | +0.526 / +0.524 | +1.08 / +1.08 | 0 / 0 | 0 / 0 |
| oil film `film_thickness_m` | E | -1.95 / -1.97 | 0 / 0 | -0.443 / -0.445 | -0.143 / -0.143 | 0 / 0 | 0 / 0 |
| closure friction `computed_friction_coefficient` | E | +0.608 / +0.612 | 0 / 0 | +0.138 / +0.139 | +0.0446 / +0.0446 | 0 / 0 | 0 / 0 |
| strip temperature rise | E | +2.21 / +2.21 | 0 / 0 | +0.972 / +0.97 | +0.752 / +0.75 | +1 / +1 | 0 / 0 |
| strip exit temperature `exit_temperature_k` | abs, K | +57.5 / +57.5 | 0 / 0 | +25.3 / +25.3 | +19.6 / +19.5 | +26.1 / +26.1 | 0 / 0 |
| computed strip heat share | E | -1.06 / -1.08 | 0 / 0 | -0.631 / -0.633 | -0.388 / -0.389 | 0 / 0 | 0 / 0 |
| coil hottest point after 24 h | abs, K | +17.8 / +17.8 | 0 / 0 | +7.85 / +7.84 | +6.07 / +6.06 | +8.08 / +8.08 | 0 / 0 |
| thermal crown `thermal_crown_m` | E | +2.21 / +2.21 | 0 / 0 | +0.972 / +0.97 | +0.752 / +0.75 | -0.282 / -0.282 | 0 / 0 |
| roll surface excess temperature | E | +2.21 / +2.21 | 0 / 0 | +0.972 / +0.97 | +0.752 / +0.75 | -0.282 / -0.282 | 0 / 0 |
| strip crown, pointwise | E | +0.0764 / +0.0751 | 0 / 0 | -0.889 / -0.889 | -1.5 / -1.51 | +0.0197 / +0.0197 | 0 / 0 |
| strip crown, kernel | E | -0.366 / -0.364 | 0 / 0 | -3.12 / -3.12 | -2.25 / -2.25 | +0.0196 / +0.0196 | 0 / 0 |
| edge drop, pointwise | E | -0.642 / -0.649 | 0 / 0 | -1.39 / -1.39 | -1.95 / -1.95 | +0.111 / +0.111 | 0 / 0 |
| edge drop, kernel | E | -1.08 / -1.08 | 0 / 0 | -3.6 / -3.61 | -2.68 / -2.68 | +0.11 / +0.11 | 0 / 0 |
| kiss force, pointwise | E | +2.1 / +2.1 | 0 / 0 | +3.95 / +3.98 | +3.17 / +3.18 | +0.0779 / +0.0779 | 0 / 0 |
| kiss force, kernel | E | +2.07 / +2.08 | 0 / 0 | +3.9 / +3.92 | +3.14 / +3.14 | +0.077 / +0.077 | 0 / 0 |
| screw load, pointwise | E | +1.85 / +1.85 | 0 / 0 | +2.98 / +3 | +2.38 / +2.38 | +0.0168 / +0.0168 | 0 / 0 |
| low-order flatness (order 2), pointwise | abs, I-units | +20.9 / +20.8 | 0 / 0 | -142.7 / -142.8 | -240.3 / -240.9 | +1.33 / +1.33 | 0 / 0 |
| low-order flatness (order 2), kernel | abs, I-units | -388.8 / -385.7 | 0 / 0 | -3908 / -3906 | -2814 / -2815 | +10.3 / +10.3 | 0 / 0 |
| bending for a flat low-order profile, pointwise | abs, N per chock | +5.722e+05 / +5.725e+05 | 0 / 0 | +1.005e+06 / +1.011e+06 | +8.01e+05 / +8.03e+05 | +1.445e+04 / +1.445e+04 | +8131 / +8133 |
| bending for a flat low-order profile, kernel | abs, N per chock | +5.739e+05 / +5.741e+05 | 0 / 0 | +1.006e+06 / +1.011e+06 | +8.032e+05 / +8.051e+05 | +1.447e+04 / +1.447e+04 | +8205 / +8207 |
| roll-surface gap outside the strip (open-gap model) | abs, m | -0.000199 / -0.000199 | 0 / 0 | -0.000375 / -0.000376 | -0.0003 / -0.000301 | -7.3e-06 / -7.3e-06 | 0 / 0 |
| kiss stiffness, pointwise | E | +0.777 / +0.778 | 0 / 0 | +3.5 / +3.54 | +2.96 / +2.97 | +0.00742 / +0.00742 | 0 / 0 |
| share of a load step reaching the strip | E | -0.0208 / -0.021 | 0 / 0 | -0.0335 / -0.0336 | -0.0293 / -0.0292 | -0.00235 / -0.00235 | 0 / 0 |
| crown heredity coefficient, pointwise | E | +0.0105 / +0.0105 | -0.011 / -0.011 | -0.000819 / -0.00082 | +0.00107 / +0.00108 | -2.75e-06 / -2.75e-06 | 0 / 0 |
| crown heredity coefficient, kernel | E | +0.012 / +0.012 | -0.0107 / -0.0107 | +0.0196 / +0.0199 | +0.017 / +0.0171 | -2.1e-05 / -2.1e-05 | 0 / 0 |
| margin to the force limit | abs, fraction | -0.55 / -0.55 | 0 / 0 | -0.839 / -0.843 | -0.666 / -0.668 | 0 / 0 | 0 / 0 |
| margin to the power curve | abs, fraction | -0.211 / -0.211 | 0 / 0 | -0.093 / -0.0928 | -0.0719 / -0.0717 | 0 / 0 | 0 / 0 |
| margin to the roll speed limit | abs, fraction | +0.14 / +0.14 | 0 / 0 | +0.0379 / +0.0378 | +0.0779 / +0.0779 | 0 / 0 | 0 / 0 |
| margin to the entry reel maximum | abs, fraction | -0.314 / -0.314 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| margin to the exit reel minimum | abs, fraction | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| chatter critical speed without bite damping | E | -0.642 / -0.65 | 0 / 0 | +0.319 / +0.328 | -0.773 / -0.771 | 0 / 0 | +1.71e-05 / +2.05e-05 nl |
| speed-consistent chatter critical speed | E | +0.282 / +0.28 | 0 / 0 | +0.684 / +0.684 | +0.944 / +0.944 | 0 / 0 | +0.0991 / +0.0992 |
| gauge response to entry tension (position control) | E | +1.48 / +1.48 | 0 / 0 | -2.35 / -2.36 | -1.63 / -1.63 | 0 / 0 | -0.00585 / -0.00585 |
| entry tension ripple per revolution | E | -1.64 / -1.65 | 0 / 0 | +0.546 / +0.543 | +0.572 / +0.571 | 0 / 0 | +0.00129 / +0.00129 |

Steps used (relative steps as fractions; temperatures in K, bending in N per chock, camber in m): exit gauge of this pass (the product gauge): 0.02 and 0.05; exit speed: 0.02 and 0.05; entry tension: 0.02 and 0.05; exit tension: 0.02 and 0.05; oil inlet temperature: 2 and 5; oil viscosity: 0.02 and 0.05; bending: 10000 and 25000; ground camber, radius: 2e-06 and 5e-06; spray coefficient: 0.02 and 0.05; coolant temperature: 2 and 5; coil start temperature: 2 and 5; work roll radius: 0.02 and 0.035; roll roughness Rq: 0.02 and 0.05; entry gauge: 0.02 and 0.05; entry crown: 0.02 and 0.05; flow stress: 0.02 and 0.05; friction coefficient: 0.02 and 0.05; strip heat share: 0.02 and 0.05; housing stiffness: 0.02 and 0.05.

Largest elasticities (relative steps, |E| at the smaller step):

- edge drop, kernel against exit gauge of this pass (the product gauge): +5.29 (larger step +5.31)
- kiss force, pointwise against exit gauge of this pass (the product gauge): -4.38 (larger step -4.42)
- kiss force, kernel against exit gauge of this pass (the product gauge): -4.31 (larger step -4.35)
- strip crown, kernel against exit gauge of this pass (the product gauge): +4.28 (larger step +4.28)
- kiss force, pointwise against flow stress: +3.95 (larger step +3.98)
- kiss force, kernel against flow stress: +3.9 (larger step +3.92)
- edge drop, pointwise against exit gauge of this pass (the product gauge): +3.62 (larger step +3.64)
- kiss stiffness, pointwise against exit gauge of this pass (the product gauge): -3.62 (larger step -3.68)
- edge drop, kernel against flow stress: -3.6 (larger step -3.61)
- edge drop, kernel against work roll radius: -3.55 (larger step -3.55)
- kiss stiffness, pointwise against flow stress: +3.5 (larger step +3.54)
- screw load, pointwise against exit gauge of this pass (the product gauge): -3.25 (larger step -3.28)
- kiss force, pointwise against friction coefficient: +3.17 (larger step +3.18)
- kiss force, kernel against friction coefficient: +3.14 (larger step +3.14)
- strip crown, kernel against flow stress: -3.12 (larger step -3.12)
- kiss force, pointwise against work roll radius: +3.07 (larger step +3.08)
- kiss force, kernel against work roll radius: +3.03 (larger step +3.03)
- screw load, pointwise against flow stress: +2.98 (larger step +3)
- strip crown, kernel against work roll radius: -2.98 (larger step -2.98)
- kiss stiffness, pointwise against friction coefficient: +2.96 (larger step +2.97)
- separating force `force_n` against exit gauge of this pass (the product gauge): -2.94 (larger step -2.96)
- kiss stiffness, pointwise against work roll radius: +2.84 (larger step +2.85)
- separating force `force_n` against flow stress: +2.72 (larger step +2.73)
- torque per work roll against entry gauge: +2.69 (larger step +2.69)
- forward slip against exit gauge of this pass (the product gauge): -2.69 (larger step -2.69)

Status words, flags or sections that changed inside a stencil (run key: input | step | sign | a = friction as entered, b = friction following the closure):

- flow_stress|0.05|-1|a: flags differ from base: ['CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE', 'CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE', 'FINAL_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE']


#### Gauge at constant gap (re-solved, three holds)

Not an engine output. The screw position of the base state is held and the exit gauge
re-solved from nominal roll-gap states `[computed, prototypes/p05_constant_gap.py]`. Holds:
position with an open gap (gaugemeter with the stand's mill modulus, 2.31 GN/m); constant
strip force; position with the stack's kiss force and kiss stiffness as a linear spring
beside the strip (the pointwise and the kernel value). Cells: elasticity of the exit gauge at
the 2 % step / at the 5 % step. Speed acts through the friction law above. The last column
is the engine's own linearised value (`foil_gauge_control.sensitivities`, position control)
for comparison.

**F1, 50 → 30 µm.** Base force 1150 kN (experimental_mattress); kiss stiffness 3.44e+10 / 3.5e+10 N/m and kiss force 54.4 / 61.1 kN (pointwise / kernel, from the base run); 745 roll-gap solves.

| input | position, open gap | constant strip force | position, kiss spring (pointwise) | position, kiss spring (kernel) | engine, linear, position |
|---|---|---|---|---|---|
| entry gauge | +0.7143 / +0.7143 | +0.7329 / +0.7329 | +0.5185 / +0.5187 | +0.5158 / +0.5160 | +0.7143 |
| entry tension | -0.0625 / -0.0624 | -0.0641 / -0.0641 | -0.0453 / -0.0453 | -0.0451 / -0.0451 | -0.0625 |
| exit tension | -0.1109 / -0.1109 | -0.1138 / -0.1138 | -0.0805 / -0.0805 | -0.0801 / -0.0800 | -0.1110 |
| friction coefficient | +0.6783 / +0.6796 | +0.6960 / +0.6974 | +0.4922 / +0.4925 | +0.4896 / +0.4899 | +0.6780 |
| flow stress | +0.8592 / +0.8600 | +0.8816 / +0.8824 | +0.6236 / +0.6239 | +0.6203 / +0.6206 | +0.8591 |
| work roll radius | +0.6820 / +0.6829 | +0.6998 / +0.7007 | +0.4949 / +0.4952 | +0.4923 / +0.4926 | - |
| exit speed (friction following the closure) | -0.4817 / -0.4817 | -0.4942 / -0.4943 | -0.3496 / -0.3494 | -0.3477 / -0.3476 | -0.4837 |

**F2, 30 → 18 µm.** Base force 1843 kN (experimental_mattress); kiss stiffness 1.4e+11 / 1.4e+11 N/m and kiss force 506.6 / 513.2 kN (pointwise / kernel, from the base run); 752 roll-gap solves.

| input | position, open gap | constant strip force | position, kiss spring (pointwise) | position, kiss spring (kernel) | engine, linear, position |
|---|---|---|---|---|---|
| entry gauge | +0.6009 / +0.6007 | +0.6055 / +0.6053 | +0.4113 / +0.4114 | +0.4111 / +0.4112 | +0.6009 |
| entry tension | -0.0428 / -0.0428 | -0.0432 / -0.0431 | -0.0293 / -0.0293 | -0.0293 / -0.0293 | -0.0428 |
| exit tension | -0.1445 / -0.1445 | -0.1457 / -0.1456 | -0.0989 / -0.0989 | -0.0989 / -0.0988 | -0.1446 |
| friction coefficient | +0.7288 / +0.7298 | +0.7344 / +0.7354 | +0.4987 / +0.4988 | +0.4984 / +0.4986 | +0.7288 |
| flow stress | +0.9172 / +0.9180 | +0.9242 / +0.9250 | +0.6276 / +0.6276 | +0.6273 / +0.6273 | +0.9171 |
| work roll radius | +0.7292 / +0.7299 | +0.7348 / +0.7355 | +0.4990 / +0.4991 | +0.4988 / +0.4988 | - |
| exit speed (friction following the closure) | -0.4963 / -0.4962 | -0.5001 / -0.5001 | -0.3397 / -0.3395 | -0.3395 / -0.3393 | -0.4507 |


The re-solved values agree with the engine's linear ones to the third digit, and the two
step sizes agree to the third digit, so near the operating point the linear block of
`foil_gauge_control` can stand in for a re-solve. One exception: for speed on F2 the re-solve
gives -0.50 and the engine -0.45, because the engine takes the mean slope of the closure
between 2 and 25 m/s and the re-solve the local one. The kiss spring lowers every gauge
elasticity by the same factor, 0.73 on F1 and 0.68 on F2.

#### Reading house 3

Largest elasticities. The kiss force is by far the most sensitive row: on F1 -11.9 against
the exit gauge of the pass, +9.7 against flow stress, +8.0 against friction, +7.5 against the
work roll radius, and -8.9 against speed when friction follows the closure; -45 % per 10 kN
per chock of bending and -12 % per µm of ground camber. It is the small difference between
the deflection of the rolls under load and the gap the cambers leave, so it behaves like a
threshold: on F1 12 µm of camber on radius or +28 kN per chock of bending opens the gap
(`kiss_onset`). Outside the kiss rows the largest are the edge drop against the exit gauge
(+3.6), the forward slip against the exit gauge (-3.1), the strip temperature rise against
the exit gauge (-2.9) and the torque against the entry gauge (+2.7).

What sets what, by set-up value (F1; the F2 table has the same pattern with the sizes
printed there):

| set-up value | acts on | size (F1) | acts through |
|---|---|---|---|
| reduction split (exit gauge of F1 = entry gauge of F2) | force, power and strip temperature of both passes, in opposite directions | +1 % of intermediate gauge: F1 force -2.3 %, F2 force +1.8 %; F1 strip exit -0.58 K, F2 +0.58 K; F1 power -1.9 %, F2 +2.2 % | the draft of each pass |
| exit speed, friction as entered | motor power, oil film, roll heat, thermal crown; through the crown the kiss force and the bending needed | power +1.0; film +1.0; thermal crown +1.0; kiss force -3.3; bending for a flat profile -0.74 kN per chock per %; strip temperature 0 | throughput only: heat goes with speed, the strip's share of it does not change |
| exit speed, friction following the closure | everything in the roll gap | force -1.14; gauge at constant gap -0.48; slip -1.13; strip temperature rise -0.65; kiss force -8.9; bending for a flat profile -2.7 kN per % | the film ratio (one shared quantity with oil viscosity, oil temperature and roughness) |
| entry tension | force, gauge, entry reel margin | force -0.15; gauge at constant gap -0.062; reel maximum margin -0.48 points per % | the roll-gap pressure |
| exit tension | force, gauge, exit reel margins | force -0.26; gauge -0.11; reel minimum margin +0.77 points per % | the roll-gap pressure |
| oil inlet temperature | film; with the closure: friction, force | film -1.5 % per K; with the closure friction +0.55 % per K and force +1.7 % per K | viscosity (0.015 per K in the scenario) |
| oil viscosity | as oil temperature | film +1.0; with the closure force -1.14 | the film ratio |
| roll roughness | with the closure: friction, force | friction +0.13; force +0.41 | the film ratio |
| spray coefficient | thermal crown, roll temperature; through them kiss and bending | thermal crown -0.99; kiss force +3.0; bending for a flat profile +0.72 kN per % | roll heat over cooling |
| coolant temperature | nothing but the computed strip heat share (+2.7 % per K) | 0 everywhere else | the crown is measured from the coolant temperature; nothing feeds back |
| coil start temperature | strip exit and coil temperature | +1 K per K | added on; no effect on flow stress or film |
| bending | kiss force, low-order flatness, crown, edge drop | per 10 kN per chock: kiss -45 %; low-order flatness -8.7 (pointwise) and -78 (kernel) I-units; edge drop -12 % | the roll-surface gap and the roll bending line |
| ground camber | as bending | per µm on radius: kiss -12 %; low-order flatness -8.8 and -82 I-units; bending for a flat profile -5.1 kN per chock | the same gap |
| work roll radius (regrind) | force, torque, slip, kiss, chatter | force +1.6; kiss +7.5; chatter critical speed without damping -0.46 | contact length |

Structural zeros. An empty relationship in a house can mean "no physical link" or "link not
in the model". These zeros are of the second kind, and a reader of the house must know it:

- temperature never reaches the flow stress or the oil film on its own: the coil start
  temperature and the coolant temperature move nothing in the roll gap;
- bending, camber and the entry crown never reach force, gauge or strip temperature: the
  stack is computed beside the roll gap and feeds nothing back (L-SHAPE-23);
- with friction as entered, speed, oil and roughness never reach force or gauge;
- the spray coefficient never reaches the oil film or friction;
- speed never reaches the strip's share of the heat unless the interface model is switched
  on; that model, printed in the row "computed strip heat share", says +0.59 per % of speed.

The final pass F2 differs from F1 in three ways `[computed, prototypes/p03_house3_runs.py F2]`.
The roll gap is stiffer in every direction: force -2.9 against the product gauge, +2.7
against flow stress, +2.2 against friction and against the roll radius (F1: -2.3, +2.0, +1.6,
+1.6). The kiss is no longer near its threshold (507 kN, 21.5 % of the screw load, onset
camber 68 µm on radius), so its elasticities are 3 to 4.4 instead of 8 to 12 and all cells
are linear. And the bender is the scarce actuator: with flat rolls the bending for a flat
low-order profile is 303 / 306 kN per chock (pointwise / kernel) against a +400 kN limit, and
it moves by +10.1 kN per chock per % of flow stress, +8.0 per % of friction, +5.7 per % of
entry gauge, -10.8 per % of product gauge, -1.7 per % of exit tension, -5.7 per µm of ground
camber and -0.5 per % of speed. A coil 10 % harder than planned takes the bender to its limit.
The largest elasticities at F2 are the edge drop (kernel) against the product gauge (+5.3),
the kiss force against the product gauge (-4.4) and the strip crown (kernel) against the
product gauge (+4.3).

Linearity. Away from the kiss rows the two steps agree within about 1 %. Cells marked "nl"
are of three kinds: the kiss stiffness and the load share (each is itself a difference of
two stack states, and the contact set changes inside the stencil, flag
`KISS_SET_CHANGED_WITHIN_STEP`); the heredity coefficient (changes in the fourth digit);
and signed quantities near zero (the strip crown against flow stress). The status changes
found inside the stencils are listed under each table. None of the 2 × 93 states failed and
no section of any state reported FAILED or NOT_EVALUATED where the base state had a value.
One state per pass crossed a rule of the product check: at -5 % flow stress the entered
strength falls below the standard minimum (`CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE`
on F2).

### 3.5 The roof: which set-up values interact

Two kinds of entry. Where two values act through one shared quantity, the roof entry is that
quantity and the exchange rate between them; a mixed difference adds nothing. Where they do
not, the entry is a mixed difference from four re-solved states.

**Pairs that act through one shared quantity** (F1; `[computed, prototypes/p03_house3_runs.py, p10_roof_engine.py]`)

| pair | shared quantity | exchange rate at the operating point | check |
|---|---|---|---|
| exit speed, oil viscosity, oil inlet temperature | the smooth inlet film (viscosity × speed), then the film ratio | +1 % speed = +1 % viscosity = -0.67 K of oil temperature | film elasticity +1.0 to speed and to viscosity, -1.5 % per K; closure friction -0.333 to speed and to viscosity |
| the three above and roll roughness | the film ratio | +1 % roll roughness = -0.36 % speed | closure friction +0.12 to roughness, -0.333 to speed |
| bending and ground camber | the roll-surface gap outside the strip, and the roll bending line | 10 kN per chock = 4.4 µm of camber on radius for the gap (7.91 µm per 10 kN, 1.81 µm per µm); 10 kN per chock = 1.0 µm of camber for the low-order flatness (-9.8 and -9.4 I-units, pointwise) | mixed difference of the gap 0.2 % of the main effects: additive |
| spray coefficient and speed (friction as entered) | roll heat over cooling, then the thermal crown | +1 % speed = +1 % spray coefficient for the crown (+1.00 and -0.99) | mixed difference of the crown 5 % of the main effects |
| thermal crown and ground camber | the same roll gap profile | 79 kN per chock of bending between a cold and a hot roll (Part 5) against 5.1 kN per chock per µm of camber: the 9 µm thermal crown is worth about 15 µm of ground camber for the bending needed | `[derived: 78.75 / 5.11]` |
| reduction split between two passes | the intermediate gauge | +1 % intermediate gauge: -2.3 % force on the first pass, +1.8 % on the second | table A1, rows "separating force" and "next pass: separating force" |
| coolant temperature and oil inlet temperature | on a neat-oil foil mill one fluid; in the engine two inputs with no common path | none: the coolant temperature moves nothing in the roll gap, the oil temperature moves only the film | a structural zero (3.4) |

**Mixed differences at roll-gap level** (F1, steps of ±3 %; `[computed, prototypes/p09_roof_bite.py]`).
`M` is the mixed second difference of the force, normalised by the force: how many per cent
the effect of a 1 % move of one input changes for a 1 % move of the other. For a pure
product of powers `M` equals the product of the two elasticities, printed beside it; the
difference is the interaction beyond that.

| pair | `M` for the force | product of the elasticities | reading |
|---|---|---|---|
| exit gauge × friction | -5.74 | -3.73 | a heavier draft makes the force more friction-sensitive than a power law says |
| exit gauge × flow stress | -5.40 | -4.72 | close to a product |
| exit gauge × work roll radius | -5.00 | -3.75 | stronger than a product |
| exit gauge × entry gauge | -1.36 | -3.93 | the force is not a function of the reduction alone |
| friction × flow stress | +3.97 | +3.28 | stronger than a product |
| friction × work roll radius | +3.61 | +2.60 | stronger than a product |
| flow stress × work roll radius | +4.06 | +3.30 | stronger than a product |
| entry gauge × friction | +3.73 | +2.73 | stronger than a product |
| entry tension × exit tension | +0.041 | +0.039 | the two tensions add; no interaction |
| entry tension × friction | -0.17 | -0.24 | small |
| exit tension × friction | -0.61 | -0.42 | small |

For the exit gauge at constant gap the mixed terms are below 1 in size and often opposite in
sign to the product (friction × flow stress -0.38 against +0.58): the gauge response
saturates, it does not compound. The force compounds: friction, flow stress, roll radius
and draft each raise the sensitivity to the others, and each has a positive second
difference of its own (+1.8 to +6.4 on F1). On F2 the same pattern is stronger
`[computed, prototypes/p09_roof_bite.py F2]`: friction × flow stress +8.1 against a product
of +5.9, product gauge × flow stress -10.1 against -8.0, product gauge × friction -8.5
against -6.4, and a second difference of +10.3 for the product gauge alone.

**Mixed differences at engine level** (F1; `[computed, prototypes/p10_roof_engine.py]`; steps:
bending ±20 kN per chock, camber ±4 µm, spray ±5 %, speed ±5 %, exit tension ±5 %, exit
gauge ±3 %, entry crown ±5 %). The last column is the mixed term times both steps over the
larger main effect: the share of the response that is interaction at these step sizes.

| pair | output | effect of the first | effect of the second | interaction share |
|---|---|---|---|---|
| bending × camber | kiss force (pointwise) | -22.7 kN per 10 kN per chock | -5.5 kN per µm | 14 % |
| bending × camber | low-order flatness (pointwise) | -9.8 I-units per 10 kN | -9.4 I-units per µm | 10 % |
| bending × camber | bending for a flat profile | - | -5.0 kN per chock per µm | 4 % |
| bending × exit gauge | low-order flatness (pointwise) | -9.5 I-units per 10 kN | +3.2 I-units per % | 23 % |
| bending × exit gauge | strip crown (pointwise) | -2.3 nm per 10 kN | +1.2 nm per % | 24 % |
| bending × exit gauge | kiss force (pointwise) | -23.5 kN per 10 kN | -5.7 kN per % | 10 % |
| bending × speed | kiss force (pointwise) | -23.9 kN per 10 kN | -1.6 kN per % | 4 % |
| bending × exit tension | kiss force (pointwise) | -24.0 kN per 10 kN | -0.8 kN per % | 2 % |
| camber × spray coefficient | kiss force (pointwise) | -6.4 kN per µm | +1.6 kN per % | 4 % |
| spray coefficient × speed | thermal crown | -0.089 µm per % | +0.090 µm per % | 5 % |
| bending × entry crown | exit crown with the entry profile | -2.0 nm per 10 kN | +5.4 nm per % of entry crown | 0.04 % |

On F2 the same seven pairs were run `[computed, prototypes/p10_roof_engine.py F2]`. Every
interaction share is below 9 %: the largest are bending × product gauge on the low-order
flatness (8 %) and spray coefficient × speed on the thermal crown (5 %). Main effects there:
kiss force -29.0 kN per 10 kN per chock of bending, -8.6 kN per µm of camber and -22.2 kN per
% of product gauge; roll-surface gap 7.75 µm per 10 kN per chock and 1.83 µm per µm of camber.
With the kiss far from its threshold the stack is close to linear in its set-up values.

Reading: on F1 the stack quantities respond almost additively to bending, camber, tension, speed
and spray at these steps; the interactions that reach a fifth of the response are bending
with the draft (the load changes the roll bending line that the bender works on) and
everything that touches the kiss force. The entry crown passes through without interacting
with the bender.

## Part 4. Pass count as a search

### 4.1 The calculation

`prototypes/p06_pass_count.py`. Stock 260 µm (the scenario's assumed stock gauge; the
catalogue gives foil stock of 0.22 to 0.36 mm), product 18 µm, and 12 µm beside it. Width
1.2 m, work roll 0.27 m. Roll gap: the engine's nominal states (`_BiteCache.state`), the
sheet model where it accepts the pass, else the experimental mattress model. Mill limits: the
functions `mill_limits.pass_quantities` and `mill_limits.pass_checks` on the limit record of
the scenario. Strip exit temperature: `bite_tribology.pass_heating` with the entered strip
heat share 0.22 and the dissipation from the roll power balance, with the roll gap's own
slip (see the appendix, item 1). On the five passes of the scenario this gives the engine's own strip
exit temperatures (54.8, 51.5, 57.1, 60.3, 66.1 °C).

Stated rules (all are choices of this prototype, written at the head of the script):

- R1 flow stress: the mean flow stress of a pass follows its exit gauge, linear in the
  logarithm of the gauge through the six values the scenario supplies (150 MPa at 135 µm to
  185 MPa at 12 µm), times a factor `kY`.
- R2 friction: one coefficient for every pass (0.03 in the scenario).
- R3 tensions: entry 0.20 and exit 0.23 of the flow stress (the scenario's ratios on the case
  pass), each lowered to the reel's maximum force.
- R4 speed: 13 m/s, and 10 m/s when the exit gauge is below 20 µm.
- R5 reduction: greedy from the stock. Each pass takes the largest reduction, not above a cap
  `r_cap`, that meets every hard constraint. The cap is 60 % (the per-pass maximum of two mill
  listings `[repo: docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md section 1.6]`;
  the catalogue's published span is 29.4 to 63.6 %; the roll-gap models stop at 65 %).

Hard constraints: C1 a roll-gap model runs; C2 force; C3 motor power against the power curve;
C4 roll surface speed; C5 strip exit temperature at most 363.15 K (recipe rule 1, the 90 °C
battery-foil statement, with the strip exit temperature as winding temperature); C6 force per
width at most 2.3 kN/mm below 20 µm exit gauge (the engine's credibility range for an
extended-domain mattress bite: a limit of the model, not of the mill). Reported and not
enforced: the reel minimum tensions, and the published 80 °C for a coil leaving the final pass.
Recipe rule 2 (pinholes) constrains nothing the models compute; its acceptance limit is
printed with the result.

If feasibility falls monotonically with reduction, the greedy route reaches the thinnest
gauge possible after each number of passes, so its count is the minimum under these rules.
That monotony does not hold everywhere: a roll-gap model can reject a pass on either side
(see 4.4). The script therefore scans 30 reductions per pass before it bisects.

Cost: one greedy route takes 17 to 40 nominal roll-gap solves (0.03 s each for the mattress
model, 0.07 s for the sheet model); the whole script with 50 routes runs in 2.5 min
`[computed, prototypes/p06_pass_count.py, p12_solve_timing.py]`.

### 4.2 Result under the base assumptions

`[computed, prototypes/p06_pass_count.py]`; friction 0.03, `kY` 1, `r_cap` 0.60, all constraints.
These are screening numbers, not a schedule for a mill.

**260 → 18 µm: 4 passes.** The greedy route:

| pass | gauges [µm] | reduction | model | force [kN] (per width [kN/mm]) | motor power [kW] | strip exit [°C] | tensions entry / exit [MPa] | what decided the reduction |
|---|---|---|---|---|---|---|---|---|
| 1 | 260.0 → 104.0 | 60.0 % | sheet | 1177 (0.98) | 442 | 65.2 | 14.0 / 19.9 | the cap `r_cap`; entry tension sits on the reel maximum |
| 2 | 104.0 → 41.6 | 60.0 % | sheet | 1348 (1.12) | 268 | 77.8 | 34.1 / 39.2 | the cap `r_cap` |
| 3 | 41.6 → 18.5 | 55.5 % | mattress | 2760 (2.30) | 104 | 82.9 | 35.9 / 41.3 | C6, the credibility range of the foil model |
| 4 | 18.5 → 18.0 | 2.8 % | mattress | 272 (0.23) | 1 | 40.9 | 36.0 / 41.4 | the target |

Three passes fall 0.5 µm short of the product gauge. A route of three equal reductions
(58.9 % each) fails on its last pass on C6 (2.61 kN/mm); its strip exit temperature there is
87.5 °C, below the 90 °C of rule 1 and above the published 80 °C for a coil leaving the final
pass. The sensible four-pass route is the balanced one, four reductions of 48.7 %
(260 → 133.4 → 68.4 → 35.1 → 18.0 µm): forces 1017, 977, 1291, 2389 kN; strip exit 55.8,
59.8, 65.6, 75.3 °C; every hard constraint met; the exit reel asks for less than its minimum
on the last two passes (margins -0.11 and -0.52 of the minimum).

**260 → 12 µm: 5 passes** (260 → 104.0 → 41.6 → 18.5 → 13.0 → 12.0 µm; reductions 60, 60,
55.5, 30.0, 7.4 %), the last three decided by C6. Five equal reductions (45.9 %) fail on
the last pass: 6253 kN is above the 5970 kN force limit (C2) and 5.21 kN/mm is far above C6.
Under these rules a 12 µm route needs light last passes; the published five-pass routes end
with 29 to 35 % `[repo: docs/thin-gauge-products.md, schedules BF-S11, BF-S13]`. The engine
calls its own 12 µm roll gap not credible, so this row says more about the model than about
the product.

**What binds.** On this limit record the mill's force (5970 kN), power (650 kW) and roll
speed (25 m/s) never decide a reduction under the base assumptions: the largest force is
46 % of the limit and the largest power 68 %. The count is decided by the reduction cap
(a rule) on the two sheet passes and by the credibility range and the temperature rule on
the foil passes. The reel maxima decide the tension level on the first pass (14 MPa instead
of 30 MPa at 260 µm).

Pinhole acceptance limits at the final gauge (recipe rule 2, a look-up
`[computed, prototypes/p06_pass_count.py through recipe_rules.pinhole_lookup]`): 18 µm, GB/T
33143-2022: 0 per m² (ultra-high), 3 (high), ordinary grade not captured; T/ZZB 2638-2022: 0;
GB/T 3198-2020: gauge not covered. 12 µm: 6 / 10 / 15 per m² (GB/T 33143), 10 (T/ZZB 2638),
20 / 50 / 100 (GB/T 3198).

### 4.3 Comparison with the schedule of the mill-data scenario

The scenario runs 260 → 135 → 85 → 50 → 30 → 18 µm: five passes of 48, 37, 41, 40 and 40 %
`[repo: scenarios/band_diagnosis_mill_data.json]`. Through the same checks, with its own
tensions, speeds and flow stresses `[computed, prototypes/p06_pass_count.py]`:

| pass | reduction | model | force [kN] (per width) | power [kW] | strip exit [°C] | result |
|---|---|---|---|---|---|---|
| S1 260 → 135 | 48.1 % | sheet | 851 (0.71) | 243 | 54.8 | reel maxima exceeded (entry margin -1.15, exit -1.28): 30 and 35 MPa are too much for these reels at this gauge |
| S2 135 → 85 | 37.0 % | sheet | 735 (0.61) | 131 | 51.5 | reel maxima exceeded (-0.19, -0.52) |
| S3 85 → 50 | 41.2 % | sheet | 884 (0.74) | 127 | 57.1 | within |
| F1 50 → 30 | 40.0 % | mattress | 1150 (0.96) | 102 | 60.3 | within; exit reel below its minimum (-0.23) |
| F2 30 → 18 | 40.0 % | mattress | 1843 (1.54) | 61 | 66.1 | within; exit reel below its minimum (-0.52) |

The scenario uses one pass more than the search. Its foil passes keep a distance from every
constraint the search pushes against: force per width 1.54 kN/mm against the 2.3 kN/mm
range on the last pass, 66 °C against 90 °C. The plant's statement is two foil passes from
50 µm; the search agrees with two when the route is forced through 50 µm (4.5). One pass
from 50 to 18 µm (64 %) breaks C5 (94.5 °C) and C6 (3.01 kN/mm).

### 4.4 How the count moves with friction and flow stress

`[computed, prototypes/p06_pass_count.py]`. "stops" means the greedy route reached a gauge
from which no reduction between 2 % and the cap is feasible.

| friction | `kY` 0.9 | `kY` 1.0 | `kY` 1.1 | `kY` 1.2 |
|---|---|---|---|---|
| 0.02, to 18 µm | 3 | 3 | 3 | 3 |
| 0.03, to 18 µm | 3 | **4** | 4 | 4 |
| 0.04, to 18 µm | 4 | 4 | 4 | stops at 18.2 µm after 5 passes |
| 0.05, to 18 µm | 5 | stops at 18.3 µm after 6 | stops at 20.0 µm after 5 | stops at 21.5 µm after 5 |
| 0.02, to 12 µm | 4 | 4 | 4 | 4 |
| 0.03, to 12 µm | 4 | **5** | stops at 12.5 µm after 6 | stops at 14.1 µm after 5 |
| 0.04, to 12 µm | stops at 13.3 µm | stops at 15.1 µm | stops at 16.6 µm | stops at 18.2 µm |
| 0.05, to 12 µm | stops at 16.6 µm | stops at 18.3 µm | stops at 20.0 µm | stops at 21.5 µm |

| other change (friction 0.03, `kY` 1) | to 18 µm | to 12 µm | what decides |
|---|---|---|---|
| `r_cap` 0.50 | 4 (260, 130, 65, 32.5, 18) | 6 | the cap on the first three passes; then C6 |
| `r_cap` 0.65 | 3 (260, 91, 31.8, 18) | 5 | the cap; then C6 |
| without C5 (temperature) | 4 | 5 | C6: the temperature rule decides nothing at the base assumptions |
| without C6 (credibility) | 3 | 4 | the cap only |
| without C5 and C6 | 3 | 4 | the cap only |
| work roll radius 115 mm | 3 | 4 | the cap only |
| work roll radius 140 mm | 4 | stops at 12.1 µm | C6 |
| tensions halved (0.10 / 0.115 of flow stress) | 4 | stops at 12.8 µm | C6 |
| tensions 0.30 / 0.345 of flow stress | 3 | 4 | the cap only |

Reading:

- At friction 0.02 nothing but the reduction rule decides: three passes to 18 µm. At 0.03
  the foil model's credibility range adds a pass. At 0.04 the third pass stops at exactly
  20.0 µm, the gauge below which the engine applies its credibility range; just below it the
  same pass would read 2.9 to 4.9 kN/mm. At 0.04 with the highest flow stress and at 0.05
  the first pass is held by the power curve (650 kW), the second by the temperature rule,
  and then the roll-gap models reject passes ("Coulomb shear exceeds the shear yield",
  L-BITE-11): the search stops short of the product gauge in four of the sixteen cells.
- The pass count to 18 µm runs from 3 to 5 over friction 0.02 to 0.05 and flow stress -10 to
  +20 %, with no answer in four cells. Friction is entered, not known (L-FRIC-01), so the
  count is an output of an assumption.
- With the credibility range removed the count is set by the reduction cap alone. Then the
  question "how many passes" is answered by the rule, and the mill limits of this record are
  not what holds the count up.
- A smaller work roll and a higher tension each save a pass. Both are set-up values, so they
  belong in house 3 as well.
- Two artefacts were met and are part of the result. The gauge at which the credibility range
  switches on (20 µm) fixes an intermediate gauge. And the power that `mill_limits` reports
  steps up by half where the forward slip crosses 0.5 (appendix, item 1); a search that reads
  that power sees a wall there.

### 4.5 Does the v1 schedule search already do part of this?

Yes, a part. `schedule_search.search_schedules(space, oracle)`
`[repo: physicroll/schedule_search.py lines 140-198]` enumerates every route on a declared
gauge grid with a declared number of passes, keeps the routes whose checks are not violated,
and selects the one with the fewest passes, then the lowest peak utilisation of the declared
maxima. Three things separate it from the calculation above:

1. Its packaged oracle is the v1 checked schedule: the sheet line, with gauge guards at
   300 µm and 50 % reduction. It cannot evaluate a foil pass.
2. Its constraints are six maxima (force, torque, roll power, roll speed, two reel forces).
   It has no reel minimum, no power curve, no temperature rule, no reduction cap and no
   model-credibility range.
3. Its operating choices (entry speed, two tensions) are a table per pass index, not a rule
   that depends on the gauge.

The enumerator itself is independent of the solver. `prototypes/p06b_v1_search_adapter.py`
drives it with an oracle built from the band engine's roll gap and the unchanged
`operating.assess_pass_operating_plan`, for the foil-mill part 50 → 18 µm, with 35 and 40 MPa
and an entry speed of 6.5 m/s on every pass `[computed, prototypes/p06b_v1_search_adapter.py]`:

| constraints given to the search | grid | candidates | selected route | note |
|---|---|---|---|---|
| the six v1 maxima only | 6 and 10 log steps | 16 and 46 | **one pass**, 50 → 18 µm, peak utilisation 0.72 | 64 % in one pass: 3.6 MN (3.0 kN/mm), 94.5 °C at the strip exit; nothing in the v1 checks objects |
| plus C5 and C6 | 6 log steps | 16 | two passes, 50 → 21.3 → 18 µm | the one-pass route and one two-pass route are `VIOLATED` |
| plus C5 and C6 | 10 log steps | 46 | two passes, 50 → 24.5 → 18 µm | |
| plus C5 and C6 | 16 log steps | 121 | two passes, 50 → 24.8 → 18 µm | 20 s for all five searches, 206 roll-gap solves |

With the two rules added, the v1 search gives the plant's two passes. Its choice of the
intermediate gauge is not meaningful here: the peak utilisation it minimises is 0.482 in all
three runs, the entry reel force over its maximum, which the fixed tension sets and the
gauge split does not change. The plant's assumed 30 µm is among the feasible routes.

So a Phase 4 pass search can reuse the v1 enumerator and its result contract, and needs a new
oracle, a wider constraint set and gauge-dependent operating rules.

## Part 5. Along a coil

### 5.1 What kind of model each piece is

| piece | kind | where | what it cannot do |
|---|---|---|---|
| Roll gap against speed (force, slip, torque, gauge at constant gap, tension needed) | **quasi-static sweep**: a steady roll gap re-solved at each speed, friction from the engine's law with the placeholder slope | `prototypes/p07_coil_sweep.py`, `p07b_halfspace_thread.py` | no inertia of strip or rolls, no film dynamics; the slope is not fitted to any mill |
| Oil film, film ratio, closure friction against speed | quasi-static | `bite_tribology.friction_at_speed` | isothermal smooth inlet |
| Strip exit temperature against speed | quasi-static, entered heat share | `bite_tribology.pass_heating` | the share of heat to the strip does not change with speed unless the opt-in interface model is on |
| Work-roll temperature and thermal crown in time | **true transient** (two-dimensional conduction in the roll, sprays, a heat history that is given) | `roll_thermal.simulate` | the heat history comes from the quasi-static sweep; no feedback of the crown on the roll gap |
| Roll surface within one revolution; three time scales | closed forms and a periodic layer | `roll_skin.time_scales`, `surface_cycle` | one-way |
| Roll stack with a cold or a hot roll, at run speed | quasi-static states at the two ends of the warm-up | `prototypes/p11_states_along_coil.py` through `diagnose()` | nothing between the two ends unless the stack is re-run with the crown of each time |
| Gauge loop after a step disturbance | true transient of a linear loop (20 s time run) | `foil_gauge.simulate` | the tool's own loop; small signals about one operating point |
| Reel on a span | linear frequency response | `foil_gauge.reel_section` | no ramp, no torque limit |
| Reel inertia torque in a ramp | derived here from the engine's inertia formula | `mill_dynamics.reel_inertia_kg_m2`; `prototypes/p07_coil_sweep.py` | no drive model |
| Strip and reel kinematics with prescribed speed, reversal, coil radius | true transient, kinematics only (v1 T1) | `physicroll/transient_t1.py` | no reduction, no roll gap |
| Torque-driven reel with an elastic span | true transient with synthetic stiffness (v1 T2) | `physicroll/transient_t2*.py` | "no rolling bite"; a 1 m span with `EA` 10 N |
| Chatter growth | true transient of a linear model (0.15 s) | `chatter.simulate` | onset only |
| Coil cooling after winding | true transient (1-D radial × axial) | `band_width.coil_temperature_section` | starts after the pass |
| **Threading** (strip into an open gap, gap closing, tension build-up, first laps on the rewind) | **missing** | - | no model in either line |
| **Tail-out** (loss of entry tension, tail through the gap) | **missing** | - | no model; with zero span tension the trough check reads not assessable |
| Acceleration and deceleration as a coupled process (speed, tension, gauge, thermal crown, bending together) | **missing** | - | only the pieces above, one at a time |
| Head and tail off-gauge length | **missing** | - | follows from the three rows above |

### 5.2 Quasi-static speed sweep of the case pass F1 (50 → 30 µm)

`[computed, prototypes/p07_coil_sweep.py]`. Assumed for the sweep, not in the scenario:
thread speed 0.3 m/s (18 m/min, one mill listing `[repo: phase3-roll-stack-and-closed-gap.md section 1.6, P3-M4 VP]`).
Run speed 13 m/s. The down-ramp passes through the same states in reverse order, because
nothing in a quasi-static roll gap has memory. Friction follows the engine's law
`mu(u) = 0.03 + [closure(u) - closure(13 m/s)]` with the placeholder closure. Every number in
this table rests on that slope; **it is what the closure implies, not a prediction for a mill.**

| exit speed [m/s] | friction | oil film [nm] | film ratio | exit gauge at the run-speed screw position, open gap | same with the stack's kiss spring | force at 30 µm [kN] | screw move that holds 30 µm [µm] | entry tension that holds 30 µm at fixed screw [MPa] | motor power [kW] | strip exit [°C] | steady thermal crown [µm] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 13.0 | 0.0300 | 95.0 | 0.380 | 30.0 µm (0 %) | 0 % | 1150 | 0 | 35.0 | 102.5 | 60.3 | 8.99 |
| 11.0 | 0.0334 | 80.4 | 0.322 | +7.0 % | +5.2 % | 1376 | -98 | 71.6 (+104 %; reel force 4294 N, inside its range) | 96.2 | 62.4 | 8.42 |
| 9.0 | 0.0370 | 65.8 | 0.263 | +13.4 % | +10.2 % | 1654 | -218 | 99.4 (+184 %; reel force 5964 N, above the 4355 N maximum) | 87.3 | 64.8 | 7.62 |
| 6.5 | 0.0417 | 47.5 | 0.190 | +20.5 % | +16.0 % | 2083 | -404 | not attainable below the flow stress | 71.3 | 68.0 | 6.21 |
| 4.0 | 0.0469 | 29.2 | 0.117 | +26.8 % | +21.4 % | 2623 | -638 | not attainable | 48.9 | 71.2 | 4.25 |
| 2.0 | 0.0513 | 14.6 | 0.058 | +31.3 % | +25.4 % | 3153 | -868 | not attainable | 26.3 | 73.5 | 2.29 |
| 1.0 | 0.0536 | 7.3 | 0.029 | FAILED | FAILED | FAILED | - | - | - | - | - |
| 0.5 | 0.0547 | 3.7 | 0.015 | FAILED | FAILED | FAILED | - | - | - | - | - |
| 0.3 | 0.0552 | 2.2 | 0.009 | FAILED | FAILED | FAILED | - | - | - | - | - |

The three FAILED rows are recorded as they came: the mattress model rejects the pass
("Coulomb shear mu*p reaches 1.09 to 1.16 x the material shear yield K/2 in a slip zone;
sticking/shear-friction model required"), register row L-BITE-11. The full engine gives the
same refusal at thread speed: `diagnose()` returns no roll gap, no chatter result and no
shape chain (flags `BITE_DERIVATION_FAILED_CHATTER_NOT_ASSESSABLE`,
`WIDTH_SHAPE_CHAIN_NOT_ASSESSABLE_NO_BITE`) `[computed, prototypes/p11_states_along_coil.py]`.

The second roll-gap estimate, the reduced half-space model, caps the friction stress and
runs at every speed `[computed, prototypes/p07b_halfspace_thread.py]`:

| exit speed [m/s] | friction | mattress force at 30 µm [kN] | half-space force at 30 µm [kN] | half-space flag |
|---|---|---|---|---|
| 13.0 | 0.0300 | 1150 | 1644 | `ZONE_STRUCTURE_AT_REGIME_BOUNDARY` |
| 9.0 | 0.0370 | 1654 | 3104 | |
| 4.0 | 0.0469 | 2623 | 6229 | `SHEAR_CAP_ACTIVE` |
| 2.0 | 0.0513 | 3153 | 8146 | `SHEAR_CAP_ACTIVE` |
| 0.3 | 0.0552 | FAILED | 10187 | `SHEAR_CAP_ACTIVE` |

Reading, with the caveat on the slope repeated:

- **Gauge at constant gap.** From thread to run speed the exit gauge at a fixed screw
  position falls by a quarter to a third (open gap +31 % at 2 m/s, with the stack's kiss
  spring +25 %). Near run speed the elasticity is -0.48 % of gauge per % of speed (open gap)
  and -0.35 with the kiss spring (Part 3). The mill modulus of the scenario (2.3 GN/m) is 38
  times softer than the strip in the gap, so the screw position hardly constrains the gauge.
- **What can hold the gauge.** The screw must move by 0.87 mm between 2 m/s and run speed
  (0.10 mm for the last 2 m/s). Entry tension alone cannot: at 11 m/s it would have to double,
  below about 9 m/s it would exceed the reel maximum and then the flow stress. With the
  10 % trim range of the gauge-control fixture, tension covers a speed change of about 1.3 %
  `[derived: 10 % × 0.0625 / 0.48, the two elasticities of Part 3]`, that is 0.17 m/s at run
  speed. In this model the ramps are a job for the gap (or for a scheduled tension and speed
  profile), and the head and tail of the coil run thick.
- **Force at thread speed.** At the product gauge the force at 2 m/s is 2.7 times the run
  value (mattress), and at 0.3 m/s 6.2 times the half-space model's own run value: 10.2 MN,
  above the 5.97 MN of the limit record. Both estimates say the same thing in different sizes:
  with this friction slope the pass cannot be threaded at its run reduction. Whether that is
  a property of mills or of the placeholder slope cannot be told without a measured force or
  slip at two speeds.
- **Film and friction.** The film grows in proportion to speed (95 nm at 13 m/s, 2 nm at
  thread speed); the film ratio stays below 1 over the whole range (mixed regime with
  substantial contact).
- **Strip temperature.** With the gauge held by the gap the strip exit temperature is 13 K
  higher at 2 m/s than at run speed (73.5 against 60.3 °C), because friction work per metre of
  strip rises. With friction held at 0.03 the model gives no change of strip temperature
  with speed at all (elasticity 0, Part 3): the entered heat share has no speed in it.
- **Power** falls with speed less than in proportion (26 kW at 2 m/s, 102 kW at 13 m/s).

**The final pass F2 (30 → 18 µm, run speed 10 m/s)**, same method
`[computed, prototypes/p07_coil_sweep.py, p07b_halfspace_thread.py]`:

| exit speed [m/s] | friction | oil film [nm] | exit gauge at the run-speed screw position, open gap | with the kiss spring | mattress force at 18 µm [kN] | half-space force at 18 µm [kN] | screw move that holds 18 µm [µm] | entry tension that holds 18 µm [MPa] | strip exit [°C] |
|---|---|---|---|---|---|---|---|---|---|
| 10.0 | 0.0300 | 88.9 | 18.0 µm (0 %) | 0 % | 1843 | 3893 | 0 | 38.0 | 66.1 |
| 8.0 | 0.0342 | 71.1 | +9.5 % | +6.7 % | 2494 | 5718 | -282 | 105.3 (+177 %) | 68.4 |
| 6.0 | 0.0388 | 53.4 | +18.1 % | +13.2 % | 3494 | 8344 | -715 | not attainable | 69.8 |
| 4.0 | 0.0437 | 35.6 | +26.0 % | +19.6 % | 5379 | 12118 | -1532 | not attainable | 69.5 |
| 2.0 | 0.0489 | 17.8 | FAILED | FAILED | FAILED | 17493 | - | - | - |
| 1.0 | 0.0517 | 8.9 | FAILED | FAILED | FAILED | 20939 | - | - | - |
| 0.3 | 0.0537 | 2.7 | FAILED | FAILED | FAILED | 23728 | - | - | - |

On the final pass the mattress model rejects the pass somewhere between 4 and 2 m/s (1.05 to
1.24 times the shear yield at 2 m/s and below). The half-space force is 2.1 times the mattress force already at run speed
(3.24 kN/mm, outside the engine's credibility range) and passes the 5.97 MN force limit
between 8 and 6 m/s. The pattern of F1 repeats with larger numbers: at a held screw position
the head and the tail of the coil are a fifth to a quarter thicker at 4 m/s, and the screw
would have to travel 1.5 mm.

### 5.3 The true transient: roll body and thermal crown through a coil

`[computed, prototypes/p07_coil_sweep.py through roll_thermal.simulate]`. Cold rolls at the
coolant temperature, 60 s at thread speed, a linear ramp to 13 m/s in ten heat steps, a run
to the end of a 35.3 km coil (the 1.2 m exit coil of the scenario at 30 µm; 2641 s at run
speed), a ramp down. Heat per width from the sweep above (87.4 kW/m at run speed, 39 % to
each work roll). Grid 10 mm × 12 radial cells, 2 s steps; energy residual below 1e-12; 0.8 s
of computing.

| time [s] | event | thermal crown [µm] | share of the steady run value (8.99 µm) |
|---|---|---|---|
| 0 | cold start | 0.00 | 0 % |
| 60 | end of threading | 0.62 | 7 % |
| 135 | end of a 75 s ramp | 2.35 | 26 % |
| 255 | 2 min at run speed | 4.67 | 52 % |
| 375 | 4 min | 5.99 | 67 % |
| 615 | 8 min | 7.52 | 84 % |
| 1035 | 15 min | 8.57 | 95 % |
| 1935 | 30 min | 8.97 | 99.7 % |
| 2776 | start of the down-ramp | 8.99 | 100 % |
| 2851 | end of a 75 s down-ramp | 7.76 | 86 % |

With the faster ramp of the fixture (0.5 m/s², 25 s) the crown at the end of the ramp is
1.39 µm (15 %). On the final pass F2 the steady crown is 5.33 µm, the coil is 58.9 km long
and runs 97 min; the crown stands at 28 % after a 75 s ramp and at 95 % after 17 min, the
same clock as F1, because the roll and the sprays are the same.

The model's own time scales `[computed, prototypes/p07_coil_sweep.py through roll_skin.time_scales]`:
one revolution 0.078 s; surface film 12.4 s; roll body (lumped) 72 s; mean spray coefficient
over the strip 3449 W/m²K. A 75 s ramp is 1.04 body time scales and 6.0 surface time
scales; a 25 s ramp is 0.35 and 2.0. The crown needs about 17 minutes to reach 95 % because
the heat also has to spread along the barrel beyond the strip. The one plant value the
repository records is a flatness response of about 20 s to a zone step
`[repo: docs/limitations.md L-HEAT-09]`; it is not reconciled with these minutes.

**What the lag does to the set-up.** The roll stack at run speed, once with the steady (hot)
roll and once with a cold roll `[computed, prototypes/p11_states_along_coil.py through diagnose()]`:

| quantity | F1 hot roll (steady) | F1 cold roll (first minute at speed) | F2 hot roll | F2 cold roll |
|---|---|---|---|---|
| thermal crown [µm] | 8.96 | 0.00 | 5.32 | 0.00 |
| kiss force, pointwise / kernel [kN] | 54.4 / 61.1 | 261.8 / 270.6 | 507 / 513 | 648 / 655 |
| kiss share of the screw load, pointwise | 4.5 % | 18.5 % | 21.5 % | 26.0 % |
| screw load, pointwise [kN] | 1207 | 1414 | 2352 | 2493 |
| low-order flatness (order 2), pointwise / kernel [I-units] | 305 / 2874 | 333 / 3125 | 159 / 1246 | 164 / 1282 |
| bending for a flat low-order profile, pointwise / kernel [kN per chock] | 118.1 / 121.3 | 196.9 / 200.4 | 302.7 / 305.7 | 354.4 / 357.4 |
| roll-surface gap outside the strip, open-gap model [µm] | -21.7 | -65.0 | -108.5 | -134.4 |
| camber that just opens the gap (kiss onset), pointwise [µm on radius] | 12.0 | 36.4 | 68.2 | 85.3 |

Between the first minute and the steady state the bending that keeps the low-order shape
flat moves by 79 kN per chock on F1 and by 52 kN per chock on F2, 12 % and 8 % of the 650 kN
bending range of the limit record, and the kiss force on F1 falls five-fold. On F2 with flat
rolls the cold-roll value, 354 kN per chock, is 46 kN from the end of the range.

Ground camber changes this picture more than anything else in the recipe
`[computed, prototypes/p11_states_along_coil.py, camber sweep, hot roll, pointwise / kernel]`:

| ground camber on radius [µm] | F1 kiss force [kN] | F1 bending for a flat profile [kN per chock] | F2 kiss force [kN] | F2 bending for a flat profile [kN per chock] |
|---|---|---|---|---|
| 0 | 54.4 / 61.1 | 118.1 / 121.3 | 507 / 513 | 302.7 / 305.7 |
| 5 | 24.8 / 29.1 | 93.1 / 95.5 | 464 / 470 | 274.2 / 276.9 |
| 10 | 3.9 / 5.9 | 69.3 / 71.1 | 421 / 426 | 245.9 / 248.2 |
| 15 | 0 / 0 | 47.7 / 48.8 | 379 / 383 | 217.8 / 219.8 |
| 20 | 0 / 0 | 26.8 / 27.5 | 337 / 341 | 189.8 / 191.5 |
| 35 | 0 / 0 | -28.1 / -28.3 | 215 / 216 | 105.8 / 106.5 |
| 60 | 0 / 0 | -87.7 / -87.2 | 26.4 / 25.3 | -154.8 / -155.3 |

The camber that needs no bending is about 27 µm on F1 and between 35 and 60 µm on F2. The
catalogue quotes work-roll crowns of 35 to 60 µm for battery-foil practice without saying
whether on radius or diameter `[repo: docs/thin-gauge-products.md section 1, "Rolls, oil and surface"]`.
The agreement in size is not a validation: bearing and bender centres are assumed. Over a coil the bender has to follow the warming roll for
about a quarter of an hour. This is the strongest coupling along a coil that the existing
models show without the friction slope: it rests on the heat share and the spray
coefficient (L-HEAT-02), not on the placeholder.

### 5.4 Reel inertia terms

The engine carries the reel inertia (`foil_gauge_control.reels.<side>.reel_inertia_kg_m2`,
from `mill_dynamics.reel_inertia_kg_m2`) and uses it for the coil-on-span resonance only. The
torque a ramp needs is derived here `[derived in prototypes/p07_coil_sweep.py: torque = J × strip acceleration / R; force at the strip = torque / R]`,
with the assumed reels of this report (motor inertia 50 kg m² at the reel shaft, core radius
0.15 m, entry coil radius 0.5 m, exit coil radius 0.45 m):

| reel | inertia [kg m²] | steady tension force [N] | ramp 13 m/s in 75 s: inertia force at the strip [N] (share of the tension) | ramp 0.5 m/s²: [N] (share) | near the bare core, 75 s ramp / 0.5 m/s² (share) |
|---|---|---|---|---|---|
| entry | 365.5 | 2100 | 149 (7.1 %) | 439 (20.9 %) | 10.8 % / 31.7 % |
| exit | 256.1 | 1440 | 214 (14.9 %) | 632 (43.9 %) | 26.1 % / 77.2 % |

On the final pass F2 the tensions are lower (1368 N entry, 907 N exit) and the same inertia
forces weigh more: 8 % and 18 % of the tension for the 75 s ramp, 32 % and 70 % at 0.5 m/s²,
and near the bare core of the rewind 122 % at 0.5 m/s²: the inertia force alone would exceed
the tension.

Without inertia compensation a ramp would shift the strip tension by 7 to 44 % of its set
value on F1 and by 8 to 70 % on F2. The gauge elasticity to entry tension is -0.06 and to exit
tension -0.11 (Part 3), so a 20 % tension error is a gauge error of 1.2 to 2.2 %, the same
size as the product tolerance. One listing quotes a tension accuracy of ±3 % while
accelerating `[repo: phase3-roll-stack-and-closed-gap.md section 1.6, P3-M2, M4 VP]`. Neither
line has a drive model with a torque limit, and the limit record has no reel motor rating, so
no margin can be formed.

## Part 6. Rejects: which margin the repository already gives

"Margin" means a number with a limit beside it, so that a distance to the limit can be read.
"Per pass" means the result exists for every row of `schedule`; "case pass" means only for the
pass entered as `pass`. Sources of the class names: the product catalogue
`[repo: docs/thin-gauge-products.md, sections "Quality requirements", "Named band and streak
defects", "Foil surface defects (EAFA catalogue)", "General cold-rolling streak causes"]`, the
hypothesis lists `[repo: docs/band-diagnosis.md sections 6.2, 6.3]`, the process-temperature
check `[repo: docs/band-diagnosis.md section 3.12]` and the Phase 3 research
`[repo: docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md Part 0]`.
None of these margins has been compared with a reject rate.

### 6.1 Product requirements (what a customer rejects on)

| reject class | named in | result, flag or rule that gives a margin | scope | what is missing |
|---|---|---|---|---|
| Thickness outside tolerance (±3 to ±5 %, ±2 % asked) | catalogue, quality requirements | Parts only: `foil_gauge_control.sensitivities` and `disturbances` (gauge error left by a 1 % entry-gauge, tension or friction change), `foil_gauge_control.reels` (`gauge_ripple_*`), `pass_chain`, `gauge_control.speed_change_gauge_shift` | case pass; `pass_chain` over the rows | **No tolerance check**: no result compares a gauge deviation with the tolerance class of the product. The head and tail of a coil (ramps) are not in any result. |
| Flatness (wave height at 8 N/mm² over 1 m span; sag) | catalogue | `width.shape` band states (latent, manifest in mill, manifest after release) with onset heights; `width.roll_stack.levels.<level>.base.low_order`, `bending_for_flat_low_order` and the bending row of `mill_limits.case_wide`; `foil_regime.wrinkle_rule`; opt-in `width.shape.buckling_fe` (wave height, lies flat on a table) | case pass; `width.gauge_trend.rows` carries one stripe through the passes | No conversion to the standard's wave height under 8 N/mm²; the two feedback levels differ ten-fold for a local band (L-SHAPE-19). |
| Profile: crown, edge drop | Phase 3 research Part 0 | `width.roll_stack.levels.<level>.base.crown_25_mm_m`, `edge_drop_m`; `with_entry_profile.effective_heredity_coefficient`; `width.shape.crown.shohet_townsend_window` | case pass | No target profile to compare with; no hand-over of the exit profile to the next pass. |
| Pinholes per m² | catalogue; recipe rule 2 | `recipe_checks.pinholes`: the acceptance limit at the final gauge by standard and grade; flag `FINAL_GAUGE_NOT_COVERED_BY_PINHOLE_TABLE` | final gauge of the pass list | **No margin**: a limit without a predicted count (L-DATA-13, gap B5). |
| Tensile strength and elongation below the minimum | catalogue (GB/T 33143 minima by gauge) | `material_selection.comparison`, flag `CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE`: the *entered* flow stress of the final pass against the standard minimum | final pass | A check of an input, not of a computed strength (L-MAT-10). |
| Elongation decay of a hot coil (softening) | catalogue; recipe rule 1 | `recipe_checks.softening` (`battery_90_c.status`, `time_above_90_c`, onset rows; flags `COIL_ABOVE_ELONGATION_DECAY_TEMPERATURE`, `COIL_ABOVE_PUBLISHED_SOFTENING_ONSET`); `thermal_check.strip_exit_temperatures` per pass against the published coil limits (entering the final pass 75 °C, leaving it 80 °C, decay above 90 °C `[repo: artifacts/band_diagnosis/mill-data-demo.result.json thermal_check.coil_limits_c]`); `width.coil_temperature.limit_rows` | strip exit temperature **per pass**; coil cooling for the case pass | The winding temperature is the strip exit temperature (an upper bound, inflated at foil gauge by the slip, L-BITE-03); no kinetics. |
| Wettability (dyne), residual oil and carbon | catalogue | none | - | No model of the oil left on the foil or of the surface state (gaps BT-G11, G14). |
| Surface roughness and gloss, side-to-side difference | catalogue | `process.friction.*.film_ratio` and `regime` (a label) | per pass | No roughness transfer (gap BT-G9). |
| Burr, splices | catalogue | none | - | Slitting is outside (gap G14). |

### 6.2 Named band, streak and mark defects

| reject class | named in | result, flag or rule that gives a margin | scope | what is missing |
|---|---|---|---|---|
| Heat stripes; under-cooled stripe of a weak nozzle (`nozzle_thermal_stripe`) | EAFA; hypotheses | `width.thermal_steady.stripes`; `width.shape.steady` (stripe height against the in-mill and after-release onset heights); `width.thermal_sensitivity` | case pass; `gauge_trend` per pass for one stripe | After release nearly every reportable stripe reads "visible" at foil gauge (L-SHAPE-05). |
| Short-lived bands after valve switching (`cooling_zone_switching_transient`) | hypotheses | `width.thermal_events` (peak height, visible time) | case pass | Valve events are inputs; the oil-supply bound (L-FRIC-10). |
| Edge waves, centre buckle (`profile_flatness_mismatch`) | hypotheses | crown window and roll-stack low order as in 6.1; bending margin in `mill_limits` | case pass | - |
| Heat streak, friction or oil-film band (`heat_streak_or_film_variation`) | hypotheses; EAFA | `width.local_state`, `width.local_sources` (reported, no limit); support only from an entered exit-temperature limit | case pass | No film-collapse test (gap BT-G8): no margin. |
| Rolling stripes, roll wear band (`roll_surface_band`) | EAFA; hypotheses | rule-based only; `width.roll_profile` when a measured roll profile is entered (`ROLL_GROUND_PROFILE_BAND_ABOVE_THRESHOLD`) | case pass | No wear model: no margin without a measured roll. |
| Grinding feed marks (`grinding_feed_marks`) | hypotheses | pitch rule; `width.roll_profile` | case pass | No amplitude of grinder marks (L-GRIND-01). |
| Ridges, coil build-up (`incoming_ridge_coil_buildup`) | battery list ("ridges"); hypotheses | `width.coil` ridge criterion (`critical_ridge_height_m` per pass in `gauge_trend.rows`); opt-in `width.coil_winding` (`WINDING_LANE_YIELDS`) | per pass for the critical height; case pass for winding | Needs incoming ridges and a stack law (L-COIL-09). |
| Troughs, creases, wrinkles (`tension_troughs_or_creases`) | hypotheses | `width.troughs.<span>` (trough and roller-wrinkle critical lateral stress); `foil_regime.wrinkle_rule` | case pass, both spans | The lateral stress is an input or part-computed; thresholds off by about 15 times for wide foil (L-COIL-14). |
| Tension lines (`foil_tension_lines`) | battery list; hypotheses | one candidate pitch, "never as evidence" | - | **No margin** (L-COIL-06, gap G12). |
| Oil carry-over, drips, stain (`oil_carryover_drips_or_stain`) | hypotheses | rule-based only | - | No margin. |
| Chatter marks, third octave | EAFA; hypotheses | `chatter.critical_speed`, `chatter.speed_consistent`; per pass `schedule_sweep.rows[].critical_exit_speed_m_s`, `speed_ratio`, `stable_at_operating_speed`; flag `OPERATING_POINT_LINEARLY_UNSTABLE` | **per pass** | The margin depends on the damping heuristic (stable over the scan with it, 6.4 m/s without it on the case pass) (L-DYN-02). |
| Fifth-octave, roll-borne, order-locked, torsional marks | hypotheses | `signatures.resonance_speeds`, `drive.torsional`, the pitch catalogue | case pass | Kinematics and frequencies; no amplitude. |
| Coil- or mandrel-locked gauge marks | hypotheses | `foil_gauge_control.reels` (`tension_ripple_pa`, `gauge_ripple_closed_loop_fraction`, flags `LOOP_AMPLIFIES_COIL_FREQUENCY`, `COIL_ON_SPAN_RESONANCE_CROSSED_DURING_COIL`) | case pass, opt-in | The ripple is not compared with a tolerance. |
| Herringbone (`herringbone_lubricant_film_breakdown`) | battery list; general streaks (55 % per pass on hard alloys); hypotheses | `screens.herringbone` (`risk_level` from the reduction bands 0.40 and 0.45; film ratio) | case pass; the reduction is known per pass | The bands are for hard Al-Mg; the screen reads `HERRINGBONE_RISK_ELEVATED` for the scenario's 40 % passes. |
| Skidding (`skidding_loss_of_forward_slip`) | hypotheses | `screens.forward_slip`; forward slip per pass in `schedule_sweep.rows` and `mill_limits.passes` | per pass | The foil model's slip is too large (L-BITE-03), so the margin is optimistic. |
| Yield-point marks | hypotheses | `screens.luders_susceptibility`, `bending_windows` | case pass | Not this alloy. |
| Bright lines, white streaks, matte-side colour difference, stripes (GB/T 33143 names) | battery list | none ("Not described beyond the name in the report") | - | No description, no model. |
| Gloss difference, broken matt | EAFA | none | - | Defects of doubled rolling, which is not modelled (L-BITE-16). |
| Grooves | EAFA | none | - | Would need band sharpness; the guide says so `[repo: docs/band-diagnosis.md section 6.2, "Stage-B check"]`. |
| Rolled-in dirt, black streaks, smut | general streaks | none | - | Roll coating and pick-up (gap BT-G11). |

### 6.3 Pass and mill rejects (the pass cannot be run, or damages strip or mill)

| reject class | named in | result, flag or rule that gives a margin | scope | what is missing |
|---|---|---|---|---|
| Force, power, roll speed, reel tension outside the mill's limits | guide 3.13 | `mill_limits.passes[].checks` (`margin_fraction`), `pass_status`, `summary`; flags `MILL_LIMIT_EXCEEDED_IN_A_PASS`, `REEL_TENSION_BELOW_MINIMUM_IN_A_PASS` | **per pass** | Steady speed only (L-LIM-02). |
| Bending or tilt out of range | guide 3.13, 7.16 | `mill_limits.case_wide` rows `bending_force_n_per_chock`, `screw_position_difference_m` with per-level values; `BENDING_FOR_FLAT_STRIP_OUTSIDE_BENDING_RANGE` | case pass | The stack runs for the case pass only. |
| Work rolls touch outside the strip (roll kiss), roll marking outside the strip | guide 3.2, 7.16 | `width.roll_stack.levels.<level>.base.kiss_force_n`, `kiss_onset` (as a camber, a bending and a width), `foil_regime.roll_kiss` | case pass | Needs the roll drawing and ground camber. |
| Tight or slack strip edge, edge break | Phase 3 research Part 0 ("strip break risk at the edges") | `width.roll_stack.levels.<level>.edge_tension` against an entered `edge_tension_limit_pa`; `STRIP_EDGE_SLACK_OUTSIDE_LINEAR_MODEL`, `STRIP_EDGE_TIGHT_ABOVE_LIMIT` | case pass | No limit by default; slack is outside the model (L-SHAPE-27). **No strip-break model at all.** |
| Strip or oil too hot: fire | guide 3.12 | `thermal_check.fire_limits` against an entered flash point and site cap; `STRIP_EXIT_TEMPERATURE_AT_OR_ABOVE_OIL_FLASH_POINT` | per pass (strip exit temperature) | No limit entered in the scenario; no vapour model. |
| Roll gap not solvable: pass outside the model | guide 3.3 | `bite_error`, `EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR`, `CASE_BITE_FORCE_OUTSIDE_REPORTED_RANGE_MODEL_NOT_CREDIBLE`, `schedule_sweep.rows[].bite_credibility` | per pass | A model limit, not a mill limit. |
| Off-gauge at a speed change (head and tail) | guide 9.5 | `gauge_control.speed_change_gauge_shift` (half speed to full speed), `foil_gauge_control.speed` | case pass | Placeholder slope; no ramp, no threading, no tail-out. |
| Coil telescoping, V-buckle | gap study section 11 row G9 ("still open") | none | - | Not modelled. |
| Wrinkle or break at threading and tail-out | Phase 3 research Part 0 | none | - | Not modelled; with zero span tension the trough check reads `NOT_ASSESSABLE` (L-COIL-16). |

### 6.4 Count

`[derived: counted from the three tables, 38 rows]` Nine classes have a margin for every pass:
the mill limits, the strip exit temperature against the published coil limits, the fire
limits (when a flash point is entered), the chatter critical speed, the forward slip, the
critical ridge height, the model domain, the reduction against the herringbone bands and the
entered strength against the standard minimum. Seventeen have a result for the case pass
only. Eleven have nothing computed: wettability and residual oil, roughness and gloss, burr
and splices, tension lines, oil stain, the four GB/T 33143 names, the two doubling defects,
grooves, rolled-in dirt and smut, telescoping, and wrinkles or breaks at threading and
tail-out. Pinholes have a limit and no margin.

## Part 7. What a Phase 4 build would need

Candidate packages, ranked by what they unlock per unit of new code. "Reuses" names what is
in the repository today; "new" is what has to be written. Sizes are this report's estimate
from the prototypes, not a plan.

| rank | package | what a user gets | reuses | new |
|---|---|---|---|---|
| 1 | **Pass search** (pass count and reduction split) | "N passes, these gauges; pass k is held by limit X with margin m"; the same for a range of friction and flow stress | nominal roll-gap states (`_BiteCache.state`), `mill_limits.pass_quantities` / `pass_checks`, `bite_tribology.pass_heating`, `recipe_rules`, the catalogue's published spans, the v1 enumerator `schedule_search.search_schedules` and its candidate records | a public nominal-state call (the prototype uses a private class); a rule set (flow stress along the route, tensions, speeds, reduction cap) as data; the constraint set of Part 4 with the reel minimum and the model-domain limits kept apart from mill limits; a report of what binds; handling of the roll-gap model hand-over (a jump in force and temperature between the sheet and the foil model can decide a pass today) |
| 2 | **Sensitivity runner and the three houses** | house 3 for every pass of a route, house 2 as the engine's links, the roof from mixed differences, with linearity and status checks | `diagnose()`, every result section; the prototype runner, extractor and table writer (`p03`, `p04`, `p09`, `p10`) | a light path through the engine that skips the diagnosis-only sections (hypotheses, signatures, chatter time trace, gauge trend) to bring a state from 20 s to a few seconds; one fixed list of outputs with units; the house as a result block and a report page; gauge at constant gap as an engine result (re-solved, three holds) |
| 3 | **Recipe case and result contract** | one input record: product (from the catalogue, with tolerance class and pinhole grade), mill (limits, roll drawing, header, reels), stock (gauge, profile, strength); one result per pass and per phase | case schema v2 and its validators; `band_products`; `mill_limits`; `recipe_checks`; the v1 phase names, `operational_replay.OperatingRecipe` and `PhaseTarget`, `operating.SignalRange` | the recipe schema; the choice between the band result dict and the v1 `RunSpec` / `ResultBundle`; one coil geometry record (the scenario carries two exit coil sizes) |
| 4 | **Reject margins after every pass** | a table per pass: each reject class of Part 6 with value, limit, margin, or "no model" | Part 6 mapping; `mill_limits`, `thermal_check`, `recipe_checks`, `schedule_sweep`, `screens`, the roll stack | a gauge-tolerance budget (sensitivities × stated disturbance sizes against the tolerance class); a conversion from I-units to the standard's wave height under 8 N/mm² (not in any report); the roll stack and coil temperature for every pass, not the case pass only; an explicit "no model" row for the eleven classes without one |
| 5 | **Coil phases, quasi-static** | per pass a table thread / accelerate / steady / decelerate: gauge at constant gap, screw and tension moves, force and power margins, bending against the warming roll, kiss on and off, reel inertia torque | `p07`, `p11` prototypes; `roll_thermal.simulate`; `band_roll_stack`; `foil_gauge`; `mill_dynamics.reel_inertia_kg_m2` | phase limits in the mill record (thread speed, ramp rates, stop times, reel motor torque and power); the stack re-solved with the crown of each time; a roll-gap model that runs at thread-speed friction by default (today only the half-space option does); inertia compensation as a computed feed-forward |
| 6 | **Profile hand-over between passes** | crown and edge drop carried from pass to pass; bending and camber set-up per pass | `width_model.roll_stack.entry_profile`, `with_entry_profile`, heredity | a loop over passes that feeds the exit profile of pass k into pass k+1; ground camber per pass as a recipe value |
| 7 | **Calibration hooks** | a plant pass log tightens the houses: friction per pass, flow stress per pass, spray coefficient | `band_process.friction_identification`, `band_cli --fit-hardening`, `band_thermal.calibrate_spray_coefficient` | the "apply" step (today each routine reports and nothing is applied), a record of what was calibrated on which data; the friction slope from forward slip at two speeds |
| 8 | **Threading and tail-out sequence** | tension build-up, gap closing, head and tail off-gauge length, strip-break and wrinkle margins at zero tension | v1 T1 (kinematics, coil radius) and T2 (reel and span) as kernels; the phase contract of v1 | the physics: a roll-gap port in the span model (the v1 documents list "bite/drive engagement, slack" as open), real stiffnesses, a sequence controller; this is the one package that needs a new solver |

Order: packages 1 and 2 are small and reuse the most; 3 fixes the contract before 4 to 6
multiply the outputs; 7 can run beside any of them; 8 is a phase of its own. Each of the
first seven adds no physics that has not been in the repository since Phase 3a; they turn
the forward screen round. Without a plant pass log (package 7) the pass count and every
ramp number stay outputs of the friction assumption.

## Part 8. Open questions for the owner

1. **Product scope.** 18 µm single-sheet only, or also 12 µm and the doubled route? The
   engine marks its 12 µm roll gap as not credible and has no doubled pass.
2. **Friction.** Is a forward-slip or force record at two speeds available for one pass?
   Without it the ramp results and the pass count rest on the placeholder slope and an
   entered level. Should Phase 4 show them at all before then, or only as ranges?
3. **Flow stress along the route.** Per-pass tensile values of the plant's alloy would let
   the hardening fit replace rule R1. Are they available, with the rest times between passes?
4. **Mill record.** The limit record is synthetic. Which of these does the plant have: force,
   power curve, reel tension ranges and reel motor ratings, bending range, thread speed, ramp
   rates? Is the rewind minimum (1875 N in the record, above every foil pass's tension) a
   real constraint?
5. **Roll drawing and grinding.** Bearing and bender centres and the ground camber decide
   whether the rolls touch. With flat rolls the model has a kiss; the catalogue's 35 to 60 µm
   crown would open the gap. What is ground on the plant's rolls, per pass?
6. **Which temperature limit binds a recipe:** 80 °C for a coil leaving the final pass (a
   published limit the thermal check carries) or the 90 °C decay statement (recipe rule 1)?
7. **Two feedback levels.** The houses carry both. Should the user see both everywhere, or
   should a plant test with a known roll stripe decide first?
8. **Model limits as constraints.** The credibility range of the foil model decides the pass
   count at 12 µm and adds a pass at 18 µm. Should a model-domain limit ever block a route,
   or only mark it?
9. **A fixed transfer gauge.** The plant's foil mill takes 50 µm. Is that a mandatory
   checkpoint of the search (the v1 search has such a field), and which mill makes the stock
   route?
10. **House 1.** Who sets the strength of the links between application needs and foil
    properties? The repository has only the property requirements.
11. **Result contract.** Band result dict, or the v1 `RunSpec` and `ResultBundle` with saved
    runs and source hashes?
12. **Run time.** One full state costs 20 to 44 s here. A house for every pass of a
    five-pass route at two step sizes is about 400 states. Is an overnight run acceptable, or
    is the light engine path of package 2 a precondition?

## Appendix. Errors and inconsistencies found in the repository

Nothing in the repository was changed. Five items, the first with a numerical effect.

1. **Roll power steps up by half where the forward slip crosses 0.5**
   (`physicroll/mill_limits.py` lines 386 to 392, function `pass_quantities`). With a forward
   slip of 0.5 or more the roll surface speed is taken as the strip exit speed (the rule of the
   roll-mark kinematics), and the roll power `2*T*V_r/R` and the motor power step up by the
   factor `1 + f`. On a 41.6 µm entry pass at friction 0.04 the roll power reads 150.5 kW at
   49.7 % reduction (slip 0.4995) and 226.3 kW at 49.8 % (slip 0.5015), with a continuous
   torque `[computed, prototypes/p13_slip_half_power_step.py]`. The guide states the rule
   (`docs/band-diagnosis.md` section 3.13, "Frames"); the register row L-BITE-04 says the
   opposite ("every other result uses the roll gap's slip", `docs/limitations.md` line 45).
   Effect: the power margin of `mill_limits` is not continuous in the reduction; a search that
   reads it can stop at that step. The first version of the pass search in this work did
   (its strip temperature was formed from that power); the prototype now forms the heat with
   the roll gap's own slip and says so.
2. **Two tables of the register do not render** (`docs/limitations.md`). A blank line at line
   186 cuts the table of section 2.8 before row L-COIL-13, and one at line 204 cuts the table
   of section 2.9 before row L-DYN-09. In Markdown a table ends at a blank line, so the eleven
   rows L-COIL-13 to L-COIL-15 (five rows) and L-DYN-09 to L-DYN-14 (six rows) follow without
   a header and show as plain text. The headings at lines 192 and 211 also follow a table row
   with no blank line between. The register test reads row ids by pattern and does not see it.
3. **Two stale sentences.** `docs/simulation-coverage-gaps.md` line 435: "This is a proposal.
   Nothing in it has been started.", above a phase list whose Phases 0 to 3a section 11 of the
   same file reports as built. `docs/limitations.md` lines 635 to 636: "still open after
   Phase 0, Phase 1 and the Phase 2 packages done so far", although the tables below it carry
   the Phase 3a rows (B5, B7, G7).
4. **Three coil sizes in one scenario that do not fit together**
   (`scenarios/band_diagnosis_mill_data.json`). `kinematics.entry_coil_diameter_m` is 1.0 m,
   `kinematics.exit_coil_diameter_m` is 0.9 m, and `width_model.coil.outer_radius_m` is 0.6 m
   (1.2 m diameter, core 0.3 m). The result section `mill_limits.case_wide.coil` reports the
   entry coil as 1.0 m and the exit coil as 1.2 m and 3435 kg. A coil rolled from a 1.0 m
   entry coil on the same core has the same volume, so its outer diameter is 1.0 m and its mass
   2316 kg `[derived: pi × (0.5² - 0.15²) m² × 1.2 m × 2700 kg/m³]`. The scenario is synthetic
   and the case-wide check says the entry coil mass is not evaluated; the sizes still
   contradict each other.
5. **A side effect worth a line in the guide, not an error.** Adding `foil_gauge_control`
   with `gap_mode: "position"` changes what the roll stack holds when an actuator moves, from
   the screw load to the screw position (`width.roll_stack.held_when_actuator_moves`). The
   bending for a flat low-order profile then reads 118.1 / 121.3 kN per chock where the
   committed demo reads 111.0 / 114.0 `[computed, prototypes/p02_base_run.py; repo: artifacts/band_diagnosis/mill-data-demo.result.json]`.
   The register row L-SHAPE-23 states the rule; a user who switches the gauge section on
   will still see the roll-stack numbers move.
