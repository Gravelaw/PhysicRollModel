# Beyond band diagnosis: synthetic fault scenarios, new jobs for the tool, and the tandem mill

> Status of this note: research only. Nothing in the tool uses it yet; no code and no repository
> file was changed. Nothing here was measured on a mill. It extends
> `what-else-to-simulate.md` (2026-12-05, source prefix `WE-`) and revises it where stated in
> Part 6; it does not repeat it.

Date: 2026-12-06. Lead case: the single-stand four-high foil mill (single-sheet passes of about
6 to 50 µm, doubled passes, kerosene-type rolling oil, speed and tension as the gauge actuators).
The tandem mill is a short part at the end, by the owner's change of scope.

**The two questions** (the owner's): (1) what else can be added now that the tool "is no longer a
band app", and what about a tandem mill; (2) "if the current foil mill is a simulation, can we not
simulate scenarios which can cause these defects or issues and create synthetic data to study and
improve?"

**How to read the tags.**

| Tag | Meaning |
|---|---|
| FT | full text read |
| EX | an extract read (a long search extract, part of the text, or a table); numbers quoted are from the part read |
| AB | abstract or a search summary only; a number from it is marked as such |
| VP | vendor, producer or trade page |
| CIT | seen only as a title or a citation |
| `[computed]` | computed here from the stated inputs (script and output under "Files") |
| `[derived]` | my own reasoning; no source read states it |
| `[by run]` | read off a small read-only run of the tool on 2026-12-06 |
| `[assumed]` | a value I picked to make an example; no source |

**Words used.**

| Word | Meaning here |
|---|---|
| I-unit | the usual measure of flatness: a length difference of 10 µm per metre between fibres of the strip |
| Shapemeter | the roll after the mill that measures tension zone by zone across the width, shown as flatness |
| Gauge loop | the automatic control that holds thickness: by roll force at sheet gauge, by tension and speed at foil gauge |
| Friction ends | the tool does not know how friction falls with speed, so it computes with friction held and with its unfitted law: two "ends" |
| Feedback levels | two published ways to let the exit tension even out a local thickness error; they give flatness numbers about ten times apart |
| Hoop stress | the stress along a lap of the coil; negative means the lap is squeezed lengthwise and can buckle |
| Toughness `K_c` | how much stress concentration at a crack tip a material stands before the crack runs, in MPa m^0.5 |
| Weakest link | a long strip breaks where its worst flaw meets its highest tension; the count of breaks is a sum over the length |
| Film ratio `Λ` | oil film thickness at the entry of the roll gap divided by the combined roughness of roll and strip |
| Signature | what a cause looks like on the measurements: gauge trace, flatness by zone, force, timing |
| Index | a number that orders cases (higher is worse) and has no unit of rate or count |

Sources already in the project's lists keep their ids (`WE-`, `PK-`, `P4-`, `TM-`, `SS-`, `BT-`,
`TF-`, `RG`, `AS-`, `OD-` (the data sets `D1` to `D10` and `S1` of the open-data report), `L2-`,
`P3-`); new ones carry `BB-`. Code statements carry
`file:line` of the working tree on 2026-12-06. Web search was by technical topic only; no
project, plant, company or person name was used in a query.

---

## The findings that matter most

1. **The owner's idea works today for the faults the engine already models, and needs no new
   physics.** About two dozen causes can be injected through existing case inputs (a weak or
   blocked nozzle, a closed coolant zone, roll run-out, incoming gauge or hardness variation, a
   profile ridge, a friction stripe, wrong camber, a bending or tilt offset, a cold roll, a speed
   ramp, a weak coil start, and more; table in Part 3.1). The tool's own demos are already built
   this way: causes are planted and "the demo observations come from the model itself"
   (`docs/capabilities.md:23`). What is missing is a harness that sweeps them and a record
   format, not equations.
2. **What a synthetic set can teach is the model's own structure: which causes look alike, which
   sensor separates them, and how big a fault must be to rise above sensor noise.** It cannot
   teach how often anything happens, and it cannot confirm the model. Every statement learned
   from it must be of the form "in this model, at this friction end and this feedback level".
   Published work that trains fault classifiers on simulated data alone reports 49 to 60 %
   accuracy on real data against 86 to 93 % once real labelled examples are added [BB-ESR25 EX].
3. **The boundary between the tiers is sharp.** Tier A: the engine computes the observable from
   the cause. Tier B: a published mechanism exists, the engine computes its driver (a tension, a
   pressure, a film thickness, a gauge), but one population or constant is unknown for foil; the
   result is a relative index, never a count. Tier C: no mechanism with numbers; nothing to
   simulate.
4. **Strip breaks have a published, field-checked model, in the paper industry.** The earlier
   note said "nothing predictive from physics". A weakest-link model of web breaks (flaw
   population, strength, the largest tension each metre of web sees) predicts break frequency and
   was compared with 30 000 to 50 000 rolls [BB-UES01 EX]. Its form carries over to foil; its
   numbers do not. For foil the engine supplies the tension along the coil; the flaw population
   and the toughness of hard foil at 6 to 20 µm are not published.
5. **A break needs a flaw of millimetres, and that conclusion is now firmer.** The simple crack
   formula overstates the strength of annealed 6.4 µm foil with a short crack (68.7 against
   46.5 MPa measured); the strip-yield form gives 52.4 MPa `[computed]`. Toughness of as-rolled
   foil exists for one alloy (Al-3Mg, 30 to 250 µm: 13 to 17 MPa m^0.5 [BB-LAM EX]). With a
   toughness scaled from these, the edge crack that runs at 40 MPa in 6.5 µm hard foil is 3 to
   12 mm, and 0.7 to 2.8 mm at 80 MPa `[computed]`: the tension peak in a ramp or at a tight edge
   matters more than the mean.
6. **A pinhole count from a particle size distribution lands in the right order of magnitude
   and still cannot be claimed.** Measured inclusion counts of a filtered melt (4.9 thousand per
   kg above 20 µm [BB-WU24 EX]) give 20 to 110 holes per m² at 9 to 13 µm if a particle holes the
   foil when it is 3 to 5 times the gauge `[computed]`; published allowances there are 3 to
   100 per m². But observed hole-making particles are only 0.8 to 2 times the gauge [TM-LB15 EX],
   which would need only 6 to 30 % of counted inclusions to be hard and compact `[computed]`, and
   below about 8 µm the allowed count rises far faster than any particle model gives. A relative
   index (gauge, cleanliness class, filtration) is a few days of work; a count stays unclaimable.
7. **The layer-slip check proposed earlier would almost always say "no slip".** Run on the
   tool's own winding model, a normally wound 13 µm coil holds 12 to 50 times the torque applied
   in an emergency stop `[by run, computed]`. What the model does show is the weak start: winding
   the first 10 mm at 5 MPa instead of 30 MPa puts the inner laps at -29 MPa hoop stress
   (collapse risk) `[by run]`. For the outer laps the answer is ruled by trapped air (an upper
   bound of 57 to 119 µm of air against 13 µm of foil `[by run]`) and by the ironing roll, which
   the tool cannot compute (L-COIL-10, L-COIL-12).
8. **Of the new jobs, three are views on what exists.** "What can my mill make?" is the product
   survey joined to the pass proposal and the set-up check; today the survey screens one final
   pass and checks no mill limit (`band_survey.py:667`). Two set-ups side by side is a
   difference table over two stored runs. A training view is the sensor sections drawn as fault
   cards; it lacks sensor noise (`band_sensors.py:36`) and a run-out amplitude input
   (`band_diagnosis.py:133`).
9. **Edge-crack damage and the Tier C classes stay where the earlier note put them.** The
   Cockcroft-Latham constant of one foil-type alloy (1050A) was measured at 0.38, 0.73 and 1.37
   in three stress states [BB-WAL20 EX]; the stress state at a strip edge in the roll gap is
   none of them. No mechanism with numbers was found for streaks, gloss stripes or roll pick-up.
10. **Tandem mill: not for a foil plant.** Aluminium tandem cold mills end at 0.15 to 0.2 mm
    (can stock and sheet) [BB-SMSAD VP]; foil is rolled on single stands. A complete published
    model exists for steel with a printed operating point [BB-PIT19 EX], and the project's list
    already holds one open aluminium data set that looks like a two-stand mill (OD-D1). The smallest useful
    step, if a customer with a tandem ever appears, is a steady two-stand coupling on the
    existing roll-gap solver.

---

## Part 3. Synthetic scenarios and synthetic data (the main part)

### 3.0 The idea in one paragraph

The mill in the tool is a model. A cause can be put into it deliberately (one nozzle at half
flow), the model run, and the result stored with the cause as its label. Many such labelled
results make a set that can be studied: what does each cause look like on the gauge trace, on the
shapemeter, in the coil; which causes are told apart by which sensor; how small a fault can be
seen. The tool does this already for single cases; the proposal is to do it systematically and
keep the results.

### 3.1 Tier A: every disturbance that can be injected today

"Key" is the case input; "returns" is the result section; the last column says whether the
signature is its own or shared. Verified by reading the code; where a number is given it is from
one run of the battery-foil demo (`scenarios/band_diagnosis_battery_foil.json`: 50 to 30 µm,
1.2 m wide, 13 m/s) `[by run]`.

| # | Cause injected | Input key (where validated) | What the engine returns | Signature; unique or shared |
|---|---|---|---|---|
| 1 | Nozzle partly or fully blocked | `width_model.nozzle_levels`, `width_model.blocked_nozzle_indices` (`band_width.py:126-131`); per row `spray_rows[].blocked_nozzle_indices` (`spray_rows.py:56-58`) | roll radius stripe (`width.thermal_steady.stripes`), flatness in I-units with in-mill and after-release onset (`width.shape`), shapemeter zone readings (`measurement.shapemeter.profiles`, `band_sensors.py:759`), coil ridge | a hot, loose band at a fixed mill position, building over minutes. Demo: one nozzle at 45 % flow gives a 2.96 µm radius stripe and +24.5 I-units in its 52 mm zone. Shared with 6, 9, 11 |
| 2 | Coolant zone valve closed for a time | `width_model.events` (`band_width.py:684`) | time course, peak, band life (`width.thermal_events`), shapemeter reading at the peak | a band that comes and goes with the valve. Demo: two nozzles closed 20 s give +19.3 I-units in two zones. Own signature if valve states are logged |
| 3 | Nozzle layout fault (pitch, standoff, angle, footprint, flow factor, mixed spacing) | `spray_header.*` and `nozzle_positions_m`, `footprint_widths_m`, `flow_factors`, `blocks` (`band_width.py:108-114`) | coverage count and under-covered stripes (`screens.spray_coverage`), ripple of the healthy header | periodic bands at the nozzle pitch; unique by spacing |
| 4 | Coolant temperature, spray coefficient, heat share to the roll | `width_model.coolant_temperature_k`, `spray_header.spray_mean_htc_w_m2k`, `tribology.strip_heat_fraction` | thermal crown, strip and roll temperature, `thermal_check` | low-order (parabolic) flatness drifting over minutes. Shared with 12, 13, 17 |
| 5 | Roll run-out (eccentricity), work or backup roll | no amplitude input: a fixed 1 µm reference (`band_diagnosis.py:133`, `:1354`; disturbance list `chatter.py:74`) | exit gauge per µm of run-out at the roll orders, with and without the gauge loop (`forced_response`, `gauge_control.runout`), mark pitch | gauge ripple at the roll's turning frequency. Unique by frequency (work roll 12.9 Hz, backup 4.6 Hz in the demo). **Missing: amplitude and harmonic content as inputs** |
| 6 | Local friction change across the width (a friction stripe) | `width_model.friction_stripe_screen.stripes[].friction_change_fraction` (`band_width.py:2676-2698`) | local flatness and gauge change (`width.friction_stripes`) | a band at a fixed position, immediate (no thermal delay). Shared with 1, 9 |
| 7 | Bearing or gear frequency | `kinematics.bearings`, `kinematics.gear_meshes` (`band_diagnosis.py:367`) | defect frequencies and strip pitches (`signatures`) | a pitch only. **Missing: any force amplitude**, so no gauge trace |
| 8 | Drive torsional vibration, roll speed ripple | `drive.inertias_kg_m2`, `drive.stiffnesses_n_m_rad` | torsional modes, gauge per unit of speed ripple (`mill_dynamics.py:775`, `:860`) | ripple at 19.6 and 40.1 Hz in the demo; unique by frequency |
| 9 | Ground profile error or a measured roll profile | `width_model.roll_ground_profile`, `roll_stack.work_roll_ground_camber` (`band_roll_stack.py:57-65`) | printed-through profile, flatness at two feedback levels, roll-kiss onset | a band or a low-order error present from the first metre and gone after a roll change. Shared with 1, 6 until the roll is changed |
| 10 | Incoming gauge variation | `forced_response` disturbance `entry_thickness`; `setup_check.disturbances.entry_thickness_fraction`, `stock_thickness_fraction` (`setup_targets.py:37`) | exit gauge per unit, gauge budget per pass | gauge variation at the entry coil's frequency or random. Shared with 11b, 15 |
| 11 | Incoming profile ridge, crown, wedge, flatness | `width_model.incoming_ridges` (`band_width.py:720`), `entry_crown_m`, `roll_stack.entry_profile`, `entry_wedge_m`, `entry_flatness_i_units` | exit ridge, critical coil ridge height, heredity of crown, flatness | a band that follows the strip, not the mill. Shared with 1 until a coil from another source is run |
| 11b | Incoming hardness variation | `incoming_variation.flow_stress_variation_fraction`, `coil_synchronous` (`band_process.py:561`) | gauge shift with and without the gauge loop, coil-synchronous frequencies (`mill_dynamics.py:693`, `:707`) | once per entry-coil turn. Shared with 10, 15 |
| 12 | Wrong ground camber | `roll_stack.work_roll_ground_camber`, `backup_roll_ground_camber` | bending needed for a flat strip, I-units, kiss onset (`band_roll_stack.py:790`, `:856`) | centre or edge waves from the first metre. Shared with 4, 13, 17 |
| 13 | Bending offset | `roll_stack.bending_n_per_chock` | low-order flatness, kiss share | as 12; separated only by the logged bending |
| 14 | Tilt, entry wedge, strip off centre | `roll_stack.screw_position_difference_m`, `entry_wedge_m`, `width_model.strip_centre_m` | one-sided flatness, edge tension indicator (`band_roll_stack.py:1225`) | one loose edge. The three are shared with each other |
| 15 | Entry reel run-out, coil ovality | `foil_gauge_control.reels.*.runout_m` (`foil_gauge.py:1027`, `:1220`) | tension ripple and its gauge ripple, coil-on-span resonance | once per reel turn, frequency rising as the coil shrinks. Shared with 10, 11b |
| 16 | Tension step or loss (the tail) | `pass.entry_tension_pa`, `exit_tension_pa`; `setup_check.disturbances`; tail sweep at 1.0 to 0 of entry tension (`coil_tail.py:48`, `:295`) | gauge change, force, trough thresholds | a gauge step; unique if tension is logged |
| 17 | Cold roll after a roll change | `setup_check.along_coil` key `roll_start` (`coil_course.py:71`; `coil_crown.py:577`) | thermal crown and bending needed against time | flatness drifting from edge waves toward centre waves over the first coil(s). Shared with 4, 12 |
| 18 | Speed ramp, friction change with speed | ramp rates in `setup_check.along_coil` (`coil_course.py:60-67`); `tribology.speed_law`, `friction_closure` | gauge, screw move and entry tension at each speed (`coil_states.py:787`); gauge shift (`mill_dynamics.py:672`) | gauge moving with speed. Rests on the unfitted friction law (L-FRIC-01). Shared with 19 |
| 19 | Bearing oil film against speed | `setup_check.along_coil` film coefficients (`coil_states.py:155`, `:253`) | gap change with speed | as 18; separated by the load dependence |
| 20 | Reel torque error in a ramp | `inertia_compensation_error_fraction` (`coil_course.py:67`) | tension error and gauge error in the ramp (`reel_budget.py:331`, `:638`) | gauge error only while accelerating; unique by timing |
| 21 | Friction level, oil temperature, viscosity, roughness | `pass.friction_coefficient`; `tribology.lubricant`, `inlet_temperature_k`, `surface_finish` | force, slip, chatter margin, film thickness and film ratio (`bite_tribology.py:685-700`, `:670`) | a level shift of force and slip; shared with flow stress when only force is logged |
| 22 | Speed above the chatter limit; gauge-loop setting | `pass.exit_speed_m_s`, `gauge_control.*` | critical speed with and without bite damping, time trace (`chatter.py:913`, `:1049`) | marks at 100 to 300 Hz pitch; unique |
| 23 | Roller misalignment or taper in a span | `width_model.span_alignment` (`band_width.py:896`) | lateral stress, trough status | troughs in a span; isolated-span theory over-predicts wrinkling of wide foil by 7 to 15 times [SS-S55 EX; L-COIL-14] |
| 24 | Weak coil start, tension taper, ironing roll, air | `width_model.coil`, `coil_winding` (`band_width.py:5280`) | radial pressure and hoop stress by lap, flags (`wound_roll.py:358`, `:66`) | inner laps in hoop compression; see 3.4.5 |
| 25 | Grinding feed or chatter marks | `kinematics.grinder_marks`, `width_model.grinding` | mark pitch | unique by pitch |
| 26 | Gauge sensor too slow or too coarse | `measurement.thickness_gauge` (`band_sensors.py:230`, `:297`) | what share of a mark the gauge keeps, shortest pitch it resolves | not a fault of the strip: a fault of seeing |

**Faults a foil plant would name that have no input today** (each is small to add unless
marked): run-out amplitude and out-of-round shape (5); a bearing defect force (7, not small: no
model); friction drifting along a coil or over a roll campaign (only a law in speed exists);
sensor noise (the sensor sections state "NOT modelled: ... measurement noise",
`band_sensors.py:36`); a valve stuck during the along-coil run (events exist in the width model,
not in `along_coil`); a strip break, a hole, an edge crack (Tier B); oil contamination and
filter state (no model).

**Pairs the model itself cannot tell apart on one sensor** `[derived from the table]`: (1, 6, 9,
11) a lengthwise band at one position; (10, 11b, 15) gauge variation once per entry-coil turn;
(4, 12, 13, 17) parabolic flatness error; (14: tilt, wedge, off-centre) one loose edge; (18, 19)
gauge moving with speed; (21: friction, flow stress) from force alone. What separates each group
is a second observable, usually timing or a second signal: does it survive a roll change, does
it follow the valve log, does the force move with it, does it follow the strip to the next coil.
The tool's observation questions already ask these one case at a time
(`band_width.py:172-175`); a synthetic set would put numbers on them.

### 3.2 The data generator

**Sweep plan.** Three layers, in this order.

| Layer | What is varied | Size | Purpose |
|---|---|---|---|
| 1. One fault at a time | each of the 24 rows above that change the strip (all but 7, 25 and 26) at 3 sizes, on 5 passes of the battery-foil route, at 2 friction ends and 2 feedback levels | 24 × 3 × 5 × 2 × 2 = 1 440 records | the signature library |
| 2. Pairs | the confusable groups above, two faults together at 3 × 3 sizes, 5 passes, 2 × 2 model variants | about 12 pairs × 9 × 5 × 4 = 2 160 | does one fault mask another; which observable separates them |
| 3. Nuisance spread | the 8 most-used faults at one size, with the unmeasured inputs drawn by Latin hypercube (a design that covers each input's range evenly) | 8 × 200 = 1 600 | does the signature survive the uncertainty of the inputs |

About 5 000 records in all `[derived]`. Sizes and ranges, each with where the range comes from:

| Input | Range to sweep | Source of the range |
|---|---|---|
| Nozzle flow | 0, 0.5, 0.8 of full | no published distribution of blockage; blockage practice in words only [spray-nozzle report, section 6] |
| Zone closure time | 10, 20, 60 s | controller minimum on and off times of 10 s in the demo; plant-identified zone response of about 20 s [TM-LA10 EX] |
| Roll run-out | 0.5, 1, 3 µm | roundness achieved 1 to 2 µm, required at most 3 µm on a foil roll [RG7 EX] |
| Hardness variation | 1, 2, 4 % | 2 % once per decoiler turn [TM-LC18 VP] |
| Stock gauge variation | 2, 5 % | ±5 % along the length of foil stock [PK-S1] |
| Tension error | 1.5 % steady, 3 % in a ramp, up to 10 % | ±1.5 % and ±3 % from supplier listings [P3-M2, P3-M4 VP]; 10 % `[assumed]` as a fault |
| Friction | 0.02 to 0.05, and both ends of the speed law | the range over which the pass count changed from 3 to 4 to none (P4R finding 2) |
| Spray coefficient | 3.0 to 4.0 kW/m²K | the one published kerosene band [PT-T18], whose basis is not the model's (README, corrected statements) |
| Oil temperature | 38 to 55 °C | one plant's window [PK-S16 FT] |
| Roll roughness Ra | 0.07 to 0.28 µm by pass group | [BF-S11 to BF-S16] |
| Ground camber error | ±10, ±27 µm on radius | 27 µm on radius removes all bending in the demo (P4R finding 7) |
| Bending offset | ±50, ±100 kN per chock | range -250 to +400 kN per side [P3-M1 VP] |
| Winding tension at the start | 5 to 30 MPa | `[assumed]`; one plant's words on low start tension [PK-S16 FT] |

Joint distributions: none is published for a foil mill. Use independent uniform draws inside the
ranges and say so in every record; do not invent correlations `[derived]`.

**Record schema** (one JSON object per record; proposed, not built):

- `data_origin`: the fixed text `SIMULATED_NOT_PLANT`; `schema`: a new id; `generator_version`,
  the repository commit, the date.
- `cause`: a list of injected causes, each with class id, input key, size and unit, position,
  timing; an empty list for the healthy reference.
- `case`: the full validated case (it already carries `synthetic: true` and a provenance text;
  both are required keys, `band_diagnosis.py:388`, `:424`).
- `model_variant`: roll-gap model used, friction end, feedback level (pointwise or kernel),
  thermal sensitivity mode.
- `observables`: gauge (mean shift, ripple amplitude per frequency, share kept by the gauge),
  flatness by shapemeter zone for each named profile, force, slip, tensions, screw move, chatter
  margin, temperatures, coil pressure and hoop stress, each beside the healthy reference of the
  same case.
- `sensor_view`: the same through the sensor operators, with the noise values used (below) and
  their source and read tag.
- `rests_on`: the limitation ids (`L-...`) and engine flags each observable carries, copied from
  the result, so no number travels without its conditions.
- `status`: the engine's own status words; a refused or failed section stays in the record as
  refused (a record is never dropped because the model refused it).

**Run time** `[by run]`, on this session's machine (4 cores): the full diagnosis of the foil demo,
with its flatness loop over 1 800 s and the full thermal sensitivity, took 96.7 s; one roll-gap
solve with its derivatives 0.48 s; one winding of a coil 0.02 s. The set-up check takes about
18 s quick and 37 s in detail per route (`docs/band-app.md` 11.1), a full state of one pass 20 to
44 s (SPEC27, as quoted in the earlier note). So 5 000 records at 20 to 44 s are 28 to 61
core-hours, 7 to 15 hours on four cores: one night `[computed]`. Records that need only the roll
gap or the coil cost under a second.

**How large a set is useful.** For the signature library, layer 1 is enough (1 440). For
thresholds and confusable pairs, layers 2 and 3. More than about 10 000 adds nothing: the model
is deterministic and smooth, so more records only resample the same assumptions `[derived]`.

**Sensor noise to lay over the observables** (already in the research notes, vendor values):

| Sensor | Value | Source |
|---|---|---|
| X-ray thickness gauge | noise 0.1 %, "not better than ±0.10 µm" at 2 sigma, 10 ms | [TF-IMS VP] |
| Shapemeter | 0.5 I-units "typical"; zones 26 or 52 mm; a band narrower than a zone is diluted | [SS-S29 VP] |
| Tension | ±1.5 % steady, ±3 % accelerating | [P3-M2, P3-M4 VP] |

Two worked thresholds `[computed]`, to show the kind of result: (a) the 45 % nozzle of the demo
reads 24.5 I-units, 49 times the shapemeter figure; scaled linearly, a flow loss of about 3 %
would read three times the figure. The two feedback levels of the flatness model differ ten-fold
(P4R finding 6), so the honest statement is "between 3 % and about 30 % flow loss". (b) A gauge
ripple at one frequency is found in 10 s of 10 ms samples down to about 7 nm amplitude (three
standard deviations). The demo prints 1 µm of backup-roll run-out as 0.41 µm of gauge in the
static formula with the gauge loop on, and as 0.010 µm in the dynamic model with the tension
coupling on `[by run]`: detectable run-out is 0.02 µm by one estimate and 0.7 µm by the other.
In both examples the spread between the model's own two estimates is larger than the sensor
noise. That is itself the most useful thing the set would show: where the answer hangs on a
model choice, not on a sensor.

### 3.3 What can be learned that the tool cannot already say

| Product of the study | What it is | New compared with today |
|---|---|---|
| Signature library | per cause and size: the vector of observables, as a card | today one case at a time; no library |
| Confusable pairs | a table: for each pair of causes, the distance between their signatures in units of sensor noise, per sensor set | today a qualitative question list |
| Detection thresholds | the smallest size of each fault that each sensor shows, at both model ends | none today (no noise) |
| Sensitivity ranking per product | which fault moves which reject margin most, for each of the 29 products' passes | today per case (`setup_sensitivity.py:1425`), settings only, not faults |
| Best next measurement | for a given ambiguous signature, the observable that splits the candidate causes most | today a rule list (`band_diagnosis.py:4750`) |
| Training cases | "here is the screen; what is wrong?" with the answer known | none |

What it cannot give: the frequency of any fault; a probability that a cause is the true one; any
size (I-units, µm) that a plant would see; any proof that the model is right.

### 3.4 Tier B: published mechanism, missing plant input

For each: the mechanism as equations, what the engine already computes, what must be assumed,
how few plant counts fix the scale, what may be claimed, the strongest objection, and what would
falsify it.

#### 3.4.1 Strip breaks

**Mechanism.** A strip breaks when the local tension at a flaw exceeds what the flaw can carry.
Three published pieces.

(a) *Strength of foil with a crack.* For a crack of half-length `a` (centre) or length `a`
(edge) in a foil of flow stress `σ_f` and toughness `K_c` (the stress intensity at which a crack
runs), the strip-yield form (a crack with a yielded strip ahead of it) is

`σ_c = (2 σ_f / π) · arccos[ exp( −π K_c² / (8 σ_f² Y² a) ) ]`, `Y` = 1 (centre), 1.12 (edge),

which for long cracks becomes the simple formula `σ_c = K_c / (Y √(π a))` and for short cracks
tends to `σ_f`. The authors of the one foil study use a strip-yield model for short cracks and
find the simple formula fails below about 10 mm [WE-KAO, EX there, read further here]. Check against their
table (annealed AA1200, 6.42 µm, `σ_b` = 60 MPa, `K_c` = 6.1 MPa m^0.5, panel 95 mm wide)
`[computed]`:

| Half crack length | Measured | Simple formula | Strip-yield form |
|---|---|---|---|
| 2.5 mm | 46.5 MPa | 68.7 | 52.4 |
| 5 mm | 39.4 | 48.3 | 42.2 |
| 10 mm | 33.7 | 33.5 | 31.4 |
| 25 mm | 17.0 | 17.9 | 17.6 |

(b) *Toughness of foil.* Measured: 6.1 MPa m^0.5 for annealed 6.4 µm AA1200, with a crack
opening of about 7 µm, about the gauge: the foil necks to nothing at the crack tip [WE-KAO, here].
As-rolled 97Al-3Mg foil: 13.4 to 17.4, mean 14.5 MPa m^0.5 at 30, 100 and 250 µm, brittle
fracture surfaces [BB-LAM EX]. Copper foil 20 µm to 1 mm: toughness rises with thickness to a
peak near 0.3 mm [BB-KAN05 AB]. For 25 µm annealed aluminium one paper holds that only a
net-section collapse analysis is valid [BB-LAN17 AB]. No value for hard 1xxx or 8xxx foil at 6
to 20 µm was found (unchanged from the earlier note). A scale that fits the one measured point
`[derived]`: if the crack opens by about the gauge `t` before it runs, `K_c ≈ √(E σ_f t)`:
5.2 MPa m^0.5 for the annealed foil against 6.1 measured `[computed]`. Hard foil necks less, so
use `K_c = k √(E σ_f t)` with `k` between 0.5 and 1 `[assumed]`.

(c) *Breaks along a coil: the weakest-link sum.* If flaws are scattered at random and each
metre of web sees a largest tension `T_max(x)`, the expected number of breaks of a roll is the
integral of the local failure probability over its length, `n = (W/δW δL) ∫ F_0(T_max(x)) dx`,
with `F_0` the strength distribution of one small element (a Weibull tail) [BB-UES01 EX, its
equations 4 to 14]. The group's findings: break frequency is "extremely sensitive to applied
tension"; inside the normal tension range there is "virtually no break due to strength
non-uniformity", and a 40 mm crack in every roll gives only "a modest increase"; so "most press
room breaks occur due to tension variations rather than weakness or small defects" [BB-UES99
AB], above all in transients (start-up, reel change, emergency stop) [BB-UES01 EX]. In the
field data tensile strength was the paper property that predicted breaks most consistently
[BB-UES01 EX]. An earlier model with a measured hole count and
fracture mechanics found holes "most detrimental" [BB-SWI95 AB]. A review notes the weakness:
strength scatter of small test pieces cannot predict the number or size of holes and cuts
[BB-GRE05 EX]. For foil, in one plant "a majority of web failures are a result of casting
defects" and the break rate fell by more than half with cleaner metal while speed rose
[PK-S16 FT]. **The two industries disagree on what dominates** (tension variation in paper,
flaws in foil); both terms are in the same sum.

**Written for the foil mill** `[derived]`:

`n_coil = ∫_0^L [ 2 λ_e · P(a > a_c(σ_edge(x))) + W λ_h · P(d > d_c(σ(x))) ] dx`

`λ_e`: edge flaws per metre of edge; `λ_h`: holes per m²; `a_c`, `d_c`: the critical sizes from
(a) at the local tension; `σ(x)`: the tension along the coil.

**What the engine already computes:** the mean tension per pass; the strip-edge tension from
the roll stack (`band_roll_stack.py:1225`); the entry tension at each speed of the ramp
(`coil_states.py:378`); the tension error from reel inertia in a ramp (`reel_budget.py:331`); the
tail sweep (`coil_tail.py:295`); the chatter margin; the flow stress. So `σ(x)` and `σ_f` exist,
phase by phase.

**What must be assumed:** `k` (0.5 to 1); the flaw populations. No size distribution of edge
cracks after trimming, or of holes, was found for foil (slitting data start at 0.2 mm sheet
[WE-LU07 EX]). A defensible form is an exponential or Weibull tail (the paper models use a
Weibull crack length [BB-SWI95 AB; BB-GRE05 EX]) with the mean size as the open number.

**Critical flaw sizes** `[computed]`, edge crack, strip-yield form:

| Foil | `k` | at 30 MPa | 40 MPa | 60 MPa | 80 MPa | 100 MPa |
|---|---|---|---|---|---|---|
| 6.5 µm, `σ_f` 170 MPa | 0.5 | 5.4 mm | 3.0 | 1.3 | 0.7 | 0.4 |
| 6.5 µm | 1.0 | 21.5 | 12.0 | 5.2 | 2.8 | 1.7 |
| 12 µm, `σ_f` 190 MPa | 0.5 | 11.1 | 6.2 | 2.7 | 1.5 | 0.9 |
| 12 µm | 1.0 | 44.5 | 24.9 | 10.8 | 5.8 | 3.6 |

**How strongly the count answers to tension** depends on the unknown tail `[computed]`: with a
mean flaw of 0.5 mm and a critical size of 2 mm, 10 % more tension doubles the count and 50 %
more multiplies it by 9; with a mean flaw of 0.2 mm the same steps give 5.7 and 259. So even
the *ratio* between two set-ups is not fixed before the tail is known.

**Plant counts needed.** One scale per pass class. A count of N breaks fixes a rate to about
1/√N: 10 breaks for ±32 %, 30 for ±18 %, 100 for ±10 % `[computed]`. To test the index (does it
rank passes and coil phases as the breaks rank them) the log must say pass, coil phase and
whether the break started at an edge: one line per break.

**What a simulation may claim:** which pass and which phase of the coil carries the highest
tension relative to what a flaw of a stated size can stand; which setting lowers it (ramp rate,
tension, edge tightness through bending). **What it may not:** breaks per coil or per tonne; a
ratio between two set-ups.

**Strongest objection.** "Foil breaks mostly start in the roll gap: a particle, a fold or a
crease goes through the bite and the hole opens under exit tension. Fracture mechanics of a
crack in a free span is the wrong picture, and nobody has measured millimetre flaws on a foil
edge." *Answer:* conceded in part. The sum covers a flaw that is already there when the tension
peak arrives. Breaks made in the gap (a crease folded at the bite, "tension cuts" [PK-S16 FT])
need a second term from the tool's trough and wrinkle thresholds at the entry, which
over-predict for wide foil by 7 to 15 times (L-COIL-14). The index is worth a row; it is not a
break model.

**What would falsify it.** A break log in which breaks are no more frequent in ramps, at the
tail or on coils run with tight edges than elsewhere.

#### 3.4.2 Pinholes

**Mechanisms published.** (i) A hard particle that the foil thins around: the interface opens
above 38 % cumulative reduction; particles of 32 µm (filter aid) and 55 × 83 µm (inclusion) made
holes in 40 µm foil, 2 to 3 µm intermetallics did not; two-stage melt filtration took the count
from 70 to below 18 per 10⁴ m², and a filter cloth of 10 instead of 20 µm pore is among the oil
measures [TM-LB15 EX, read again here]. Hole-making size over gauge in that paper: 0.8 to 2.1.
(ii) Oil-borne particles above 10 µm in the thinnest foil [WE-LI10 AB]. (iii) The matt side of a
doubled pass: roughness comparable with the gauge [BT-S28 EX]; in a finite-element study the
matt roughness rises as the friction between the two sheets falls below 0.1, and fine grain
helps [BB-UTS05 AB; P4-NIE24 EX, read here]; free-surface roughness grows in proportion to
strain and with grain size [BB-KAW86 AB]. (iv) Overload cracks of 5 to 20 µm [BT-S40 AB].
One abstract says particles above 2 µm make pinholes at 14 µm [WE-PAK19 AB], which disagrees
with (i) by an order of magnitude in size over gauge; the two cannot be reconciled from what was
read.

**As an equation** `[derived]`: holes per m² of foil of gauge `h`

`n(h) = ρ · h · η · N(> k·h)`

`ρ h`: kg of metal per m²; `N(>d)`: particles per kg larger than `d`; `k`: hole-making size over
gauge; `η`: the share of counted particles that are hard and compact enough to hole the foil.

**A defensible size distribution.** An in-line particle counter in a casthouse (3xxx alloy,
recycling plant) [BB-WU24 EX, its Table 2], thousands per kg above each size:

| Above | 20 µm | 30 | 40 | 50 | 60 | 70 | 80 |
|---|---|---|---|---|---|---|---|
| after degassing only | 23.2 | 21.0 | 17.9 | 13.7 | 9.1 | 5.1 | 2.5 |
| after one filter | 6.75 | 6.03 | 4.89 | 3.20 | 1.42 | 0.38 | 0.09 |
| after two filters | 4.90 | 4.15 | 3.14 | 1.93 | 0.91 | 0.30 | 0.07 |

**Count against gauge** `[computed]`, two filters, `η` = 1:

| Gauge | kg/m² | `k` = 3 | `k` = 5 | `k` = 5, one filter | `k` = 5, no filter | Allowed per m² (in the tool) |
|---|---|---|---|---|---|---|
| 6.5 µm | 0.0175 | 86 | 68 | 100 | 354 | 400 to 1 000 (packaging, 6 to 6.5 µm) |
| 9 µm | 0.0243 | 106 | 60 | 96 | 380 | 100 to 200 (packaging); 15 to 30 (battery, 8 to 10 µm) |
| 13 µm | 0.0351 | 113 | 18 | 26 | 239 | 10 to 50 (packaging); 3 to 15 (battery) |
| 18 µm | 0.0486 | 69 | 0.8 | 1.0 | 60 | 10 to 50 (packaging, 12 to 18 µm); 0 to 3 (battery) |

Allowances per m², lowest to highest grade: `band_products.PINHOLE_LIMITS`
(`band_products.py:7550`; GB/T 3198 and GB/T 33143, both read as extracts there). Plant counts at 6.5 µm: 170 per m² with one filter type, 50 to 60 with deep-bed filtered
metal [PK-S16 FT].

**What the table shows** `[derived]`. With `k` = 5 the model is in the right order from 9 to
18 µm and reproduces the factor of 1.5 to 5 that filtration gives. But (1) the observed `k` is
0.8 to 2, and with `k` = 1.5 at 13 µm the count would be 172, so `η` would have to be 0.06 to
0.3 to meet 10 to 50 per m² `[computed]`: `k` and `η` cannot be told apart without a plant count
at two gauges. (2) The counter does not see below 20 µm, so below about 7 µm gauge the model is
a floor, not a count. (3) The allowance curve has two slopes: about -2.2 in log-log from 8 to
15 µm and -7 from 6 to 8 µm `[computed from the table in the tool]` (the earlier research found
-3.1 from 7 to 18 µm in another source [P4-MUR06 EX]). A particle model with a size tail
`N(>d) ∝ d^-q` gives a slope of `1 − q`; the thick-gauge slope needs `q` of 3 to 4, and no
single tail gives both. The steep part is where every packaging foil is rolled doubled, so a
second mechanism (the matt side, the pack) is the plain reading. No equation with constants was
found for it.

**What the engine computes:** gauge and cumulative reduction per pass. Nothing else in this
mechanism is in the roll gap.

**Plant counts needed:** the on-line or light-box count of two coils from the same cast at two
gauges fixes the product `η·N` and `k`; a count before and after a filter change fixes the
filtration lever. A handful of coils.

**May claim:** how the count moves with gauge on the particle branch; the direction and rough
size of the filtration lever; that a doubled gauge below about 8 µm is on another branch.
**May not:** a count for a set-up; any effect of speed, tension or reduction split (none is in
the mechanism beyond the 38 % threshold).

**Strongest objection.** "The count is set in the casthouse and the oil house. The rolling model
adds nothing, and no plant knows its particle counts per coil." *Answer:* conceded. The value is
a what-if table and the separation of two branches, not a simulation of rolling. It should be
called a pinhole exposure index and sit with the rule rows.

**Falsified if** the count of single-sheet foil from one cast does not fall with gauge along a
slope between -2 and -4, or if filtration changes move the count by other than the ratio of the
particle counts.

#### 3.4.3 Edge cracks

**Mechanism.** At the free edge the strip is not held sideways, so the edge fibres are stretched
by their neighbours and carry "secondary" tension; cracks follow where ductility is used up
[BB-DOD80 CIT; a textbook retelling read as EX]. The usual indicator is the normalised
Cockcroft-Latham integral, damage `D = ∫ max(σ_1, 0)/σ̄ dε̄`, crack when `D ≥ C` (`σ_1` largest
principal stress, `σ̄` and `ε̄` equivalent stress and strain).

**Constants.** For 1050A, cold: `C` = 0.384 in upsetting (no crack reached), 0.733 in tension,
1.368 in rotary compression: a factor of 3.6 with the stress state [BB-WAL20 EX]. For 1050-O
sheet in a cupping test: 61.5 MJ/m³ in the unnormalised form, with necking at 0.53 of it
[BB-MMS25 EX]. For rolling, the authors of a damage-mechanics study of edge cracks write that
"the experimental determination of the model parameters remains a challenging task, since the
stress and strain history at the edge of a rolled sheet is substantially different from the
situation in a tensile test" [BB-RIE07 AB]. For 5052, three passes to 60 % gave the shortest
cracks, 1.3 mm [BB-WEN19 AB]. No constant for hard 1235, 8011 or 8079 foil stock was found.

**What the engine computes:** the far-field strip-edge tension and the cumulative strain. It
does not compute `σ_1` at the edge inside the roll gap; that is a three-dimensional field.

**Why the friction effect is unsettled:** the two abstracts of one group still disagree in sign
[WE-SUN14 AB; WE-YAN15 AB]; a 2025 review of edge cracking in steel strip lists friction among
many coupled factors and was read as an abstract only [BB-CAI25 AB]. Nothing new settles it.

**Verdict.** The earlier note's "not worth building" stands for a damage model. A relative row
is possible: `I = Σ_passes (σ_edge/σ_f) · Δε̄` since the last trim or anneal `[derived]`, labelled
as an index with no threshold. Its use is as the growth term of the break index, since edge
cracks matter mainly as break starters "accentuated by tight edges" [PK-S16 FT].

**Strongest objection.** "An index without a threshold tells the operator nothing he does not
know: trim late, run loose edges." *Answer:* conceded; it earns its place only inside the break
row.

#### 3.4.4 Herringbone, oil pits and other lubrication marks

**What the engine computes** (checked): the inlet oil film
`h_s = 6 η_0 α U / (θ_0 (1 − exp(−α(Y − σ_back))))` (`bite_tribology.py:685-700`), the film ratio
`Λ = h_s / R_q` and a regime label (below 1 "substantial contact", 1 to 3, above 3
"hydrodynamic"; `bite_tribology.py:670`). Demo pass `[by run]`: film 95 nm, `Λ` = 0.38, inside
the "common industrial window" of 0.01 to 0.5. The herringbone screen reads the reduction only
(elevated from 40 %, high from 45 %; `band_signatures.py:125-126`, `:782`) and says itself that
oil, hardness and roughness are not inputs. The asperity-contact and flow-factor fits are
transcribed and deliberately not assembled into a model (`asperity_contact.py:1-31`). The
tribology module lists as not modelled: "micro-plasto-hydrodynamic lubrication, film collapse
through the bite" (`bite_tribology.py:74`).

**Published.** One plant's two-sided window: oil at 38 to 42 °C, with fissures ("ladder" cracks:
oil pockets bursting a thin web) and breaks below, herringbone above; a curve of film thickness
against film strength for 6.5 µm foil; the window moved to 55 °C after the film strength was
raised by an additive [PK-S16 FT; contents page read again here]. Herringbone spacing equals the
arc of contact; onset from about 30 % reduction in a laboratory [AS-SZU20 FT]. Remedies with
their trade against oil pits and gloss [WE-HB12 VP]. Oil pits: oil trapped in surface valleys is
squeezed out as the strip deforms (micro-plasto-hydrodynamic lubrication), modelled by finite
elements for cold rolling [BB-MPH AB]; a thesis on aluminium foil gives film thickness under the
asperities and in the valleys [E6 FT in the project's list].

**Check of the film picture against the plant window** `[computed]`: with the oil's temperature
coefficient of 0.015 per K (`bite_tribology.py:16-17`), the film changes by 6 % between 38 and
42 °C and by 22 % between 38 and 55 °C. A 6 % change in film is also a 6 % change in speed, yet
the mill passes through twenty-fold speed changes in every ramp. So the hydrodynamic film alone
cannot be what the window controls `[derived]`; the thesis's own second axis, film strength (a
property of the additive), is not in the engine.

**What could be built honestly.** A "window transfer" `[derived]`: when a plant knows one good
window (oil temperature at one pass and speed), compute `Λ` at its two ends with the engine and
show where other passes, speeds or a new oil sit relative to that pair of values. It claims a
direction (thinner or thicker film than the known-good window) and nothing about onset.

**Strongest objection.** The check above: the window is narrower than the model's error, and
the dominant variable (film strength) is missing. *Answer:* conceded; this is why it ranks low
and must be labelled as a comparison of film thickness only.

**Falsified if** a plant's herringbone or ladder events do not order by computed `Λ` at all.

#### 3.4.5 Telescoping, layer slip and coil collapse

**Criterion.** A wound coil can pass a torque through lap radius `r` up to
`T_cap(r) = 2π · μ · σ_r(r) · r² · W` (`μ` friction between laps, `σ_r` the pressure between
laps, `W` width); laps slip when the applied torque exceeds it [BB-GOO95 EX, its equations 1 and
2; BB-VAI96 EX]. The applied torque is the winding tension times the outer radius plus the
inertia torque of the laps outside `r` in a speed change `[derived]`. Slip along the strip
("cinching") comes first; once laps slide, any sideways push moves them: "the layers move
laterally much like squeezing toothpaste out a tube" [BB-WAL13 EX]. Separately, while a lap is
being wound, air drawn in with the strip can float it: "air lubrication telescoping", common for
non-porous webs including foils [BB-WAL13 EX]. The same criterion as a slip factor is in the
earlier note [WE-MOL15 EX; SS-S49 EX].

**What the engine computes:** pressure and hoop stress by lap (`wound_roll.py:358`), the wound-in
tension with an ironing roll (`:592`), an upper bound of the air film (`:445`), and a flag for
inner laps in hoop compression (`:66`). Its own limitation list says "No interlayer slip; no
telescoping or V-buckle margin" (`wound_roll.py:133`).

**Run on the tool's model** `[by run, computed]`: 13 µm foil, core radius 0.15 m, outer 0.45 m,
1.2 m wide, wound at 30 MPa with the one published stack law (largest pressure 2.36 MPa).

| Case | Largest slip factor (applied / capacity), `μ` = 0.1 | Where | Smallest hoop stress |
|---|---|---|---|
| uniform 30 MPa, stop from 10 m/s in 5 s | 0.040 | r = 0.160 m | -0.9 MPa |
| tension tapered from 30 to 15 MPa | 0.038 | r = 0.160 m | -0.1 MPa |
| first 10 mm wound at 5 MPa, then 30 MPa | 0.108 | r = 0.152 m | **-29.4 MPa** |

With `μ` from 0.05 to 0.2 the first row is 0.08 to 0.02. Pressure in the last 6 mm of the coil
falls from 352 to 133 kPa toward the surface. Air film bound at the coil surface: 57, 91 and
119 µm at 5, 10 and 15 m/s; the limitation register calls this an upper bound that the real
film falls well below (L-COIL-10).

**What this says** `[derived]`. (1) In a normally wound coil the bulk does not slip by a wide
margin, so a slip check there is uninformative. (2) A weak start shows up strongly, as hoop
compression of the inner laps: the published "clockspring" and collapse of the inner wraps from
"low tension at the inside diameter" [PK-S16 FT]. The engine flags it today; it has no limit to
compare with. (3) The outer laps are ruled by air, by the ironing roll and by how fast air
leaks out sideways, which the tool cannot compute (L-COIL-12). (4) The published causes of
telescoping in a foil plant are low coil tension, a wedge profile and a wrong rewind start
[PK-S16 FT]; the sideways push from a wedge is not in any model read.

**Assumed:** `μ` between oily foil laps. None found (looked for again); 0.05 to 0.2 `[assumed]`.

**May claim:** which start tension and taper keep the inner laps out of hoop compression; that
a stated stop does or does not approach the torque capacity for a stated `μ`. **May not:**
whether a coil telescopes.

**Strongest objection.** "Telescoping on a foil mill is strip wander, wedge and air at the
start, with the ironing roll off; a torque criterion on the finished coil answers a question
nobody asks." *Answer:* conceded for the torque criterion. The weak-start and collapse indicator
is the part worth showing.

**Falsified if** coils with a logged low start tension do not show more inner-wrap faults.

#### 3.4.6 Oil stains and residual oil after annealing

No mechanism with numbers for transport between the laps was found. Read: the gap between laps
is below 1 µm, the oil must leave across up to 0.8 m, and the path "resembles more a porous
structure than a tunnel" [SS-S65 VP, read again here]; annealing times of about 30 to 60 hours
for degreasing in one patent, 5 hours or more at 250 to 400 °C in another [BB-US753 AB, search
summary]; a finite-element study of oil vaporisation on a coil in a furnace, for plate
[BB-PSU AB]. A scaling `[derived]`: an evaporation front moving in from the edge, with the
vapour leaving by molecular flow in the gap, gives a time proportional to
`(half width)² × oil load / (gap² × vapour pressure)`. With an assumed oil cut, loads of 5 to
20 mg/m² and gaps of 0.3 to 1 µm it spans 0.4 to 119 hours `[computed]`: the published times lie
inside, and so does almost anything else. The gap enters squared and no plant knows it.
**Verdict: Tier C in practice. Do not build.** The coil heat-up time (Part 1.5) is the only
annealing quantity the tool can stand behind.

#### 3.4.7 Wrinkles and creases

Mostly Tier A already, with a known error. The engine computes, for the entry and exit span, the
lateral stress at which troughs form and the stress at which a trough folds into a wrinkle on a
roller (`strip_shape.py:1694`, `:1724`, `:1735`; register class `troughs_creases`), from an
entered lateral stress or a roller alignment survey (row 23 of 3.1), and again at the falling
entry tension of the tail (`coil_tail.py:150`). The published correction is large: on aluminium
foil below 25 µm and wider than 0.6 to 1 m, wrinkles needed about 15 times the misalignment the
theory predicts [SS-S55 EX; L-COIL-14]. So a synthetic sweep of misalignment and tension gives
the right ordering (thinner, wider, lower tension: sooner) and a threshold that is wrong by an
order of magnitude in a known direction. Not modelled, and Tier C until something is published:
a crease folded into the roll gap ("tension cuts", "splits" from bad incoming shape
[PK-S16 FT]), wrinkles at threading, and creases of the doubled pass (one plant's remark: below
about 4 500 kN the pack creased [PK-S16 FT]).

### 3.5 Tier C: no published mechanism

Confirmed after a second look: surface streaks, gloss stripes, roll pick-up (aluminium
transferred to the roll), rolled-in fines, tension lines, separating faults, and the kinetics of
oil staining. For gloss there is a qualitative link to the film (thick film, more pits, duller
surface) which belongs to 3.4.4, not to a model of stripes. One correction of emphasis: oil
pits and matt-side roughness do have finite-element models [BB-MPH AB; BB-UTS05 AB]; they are
Tier C for this tool because a standard-library engine cannot carry them, not because nothing
is published.

### 3.6 Across the tiers

**Circular reasoning.** A study of synthetic data returns the assumptions put into it. A
classifier trained on the set learns the model's partition of causes; a "sensitivity ranking"
is the model's derivative table in another form. Guards `[derived]`:

1. Report a finding only if it holds at both friction ends and both feedback levels; otherwise
   report it as "depends on" the assumption, by name.
2. Never report how often a fault occurs: the sweep sizes are the author's.
3. Hold out by model variant: thresholds found on one feedback level are tested on the other.
4. For each library entry state the plant test that would contradict it (the tool already
   prints recommended next measurements, `band_diagnosis.py:4750`).
5. Keep the healthy reference and the refused cases in the set.
6. No statistics across Tier B indices: their scales are assumed, so a count of "risky" records
   means nothing.

**Published work and the pitfalls it reports.** A physics model of a five-stand tandem cold mill
was used to publish six synthetic data sets of 20 000 records with four injected anomaly types
(reduction schedule, work-roll friction, bearing torque, motor efficiency), made by changing
model parameters; the authors state the data "may not fully reflect the noise, production
variability, and unexpected anomalies" of a real process and should be treated as a benchmark
for methods; the best standard detector reached a score of 0.82 out of 1 (the F1 score, which counts both missed faults and false alarms) on the simplest of the sets, on the
model's own data [OD-S1, paper read further here as a long extract]. A hybrid method for chatter on a 20-high mill pretrains on a physics model's
synthetic signals and calibrates with limited measured data [OD-D5, abstract read here]. A fault
model of a mill's hydraulic gauge cylinder uses simulated faults as source and real faults as
target, with a transform "to reduce data differences" [BB-ZAN24 AB]. A digital-twin platform for
hot-strip temperature faults was validated by agreement with technicians' opinions (92 %), not
with known causes [BB-CHE23 EX]. For bearings, where real data exist to compare: simulation
alone 49 to 60 %, real data 86 to 92 %, pretraining on simulation then real data 88 to 93 %
[BB-ESR25 EX]; a review concludes that simulated signals help as a first stage but "accurate
diagnosis results were achieved only when real examples from the tested machine were added", and
names the transmission path and interference as what simulations leave out [BB-MAT24 EX];
transfer from simulation to real is harder than between real operating conditions
[BB-SON22 EX]. Suppliers replay recorded coils through mill models for training and
commissioning [WE-ABBSIM VP; WE-KLI16 EX]. No source was found that builds a fault signature
library for an aluminium foil mill.

**Labelling.** Every record and every export row carries `data_origin: SIMULATED_NOT_PLANT`,
the generator version and the model variant; synthetic sets live in their own folder, never in
the run store; file names begin with `synthetic-`; every chart made from them prints "simulated
set, not plant data" in its title, as the worked examples already say "synthetic, not a mill".
The case schema already forces a `synthetic` flag (`band_diagnosis.py:424`).

**Calibration by a later plant log.** Tier A: the replay of the earlier note's rank 1 is the
link. A logged event with a known cause (a nozzle found blocked, a roll change, a ramp) is
replayed and its measured signature set beside the library's; the ratio is a correction for
that observable on that mill, stored with its date. One event per observable is enough to turn
"3 to 30 %" into a number for that mill `[derived]`. Tier B: the index is the exposure, the
plant count is the outcome; one scale per class by a fit of counts (a Poisson fit: 10 events give about ±30 %),
and a test of whether the index ranks the strata at all.

**Open data as a partial check.** From the project's list: OD-D1 (an aluminium strip cold mill:
entry thickness deviation, forces, positions, three tensions and exit thickness deviation, but
no units, no time base, no gauge and no alloy) can check signs and ratios of rows 5, 10 and 16,
nothing more; OD-D5 (vibration data, 20-high mill) row 22; OD-D3 is steel, OD-D7 is a hot mill. The
synthetic tandem sets [OD-S1] are a pattern for the record format, not a check. Pinholes: the
allowance tables and two plants' counts (above). Breaks, telescoping, lubrication marks: none.
Surface images: no aluminium foil set (gap study, unchanged). Web handling: no open data set of
wrinkling or telescoping was found beyond the tabulated factor of SS-S55.

**If a learned model is ever proposed.** It could be used (a) as a fast stand-in for the engine
inside the app (a surrogate: same answers, sooner), (b) to sort a new plant signature against
the library and list the nearest causes with their separating measurement, (c) as pretraining
for a model later corrected with plant data. It could not be used to state the probability of a
cause, to detect faults on a mill without plant examples, or as evidence that the physics is
right. The published numbers above (about 50 to 60 % on real data without real examples) are the
expectation to set.

---

## Part 1. New jobs for the tool

### 1.1 "What can my mill make?"

**Today.** `band_survey` builds one synthetic final pass per catalogue product and screens it on
one mill per gauge class: the two packaged demo mills, or the user's own case file through
`--mill`, `--foil-mill`, `--sheet-mill` (`band_survey.py:1-45`, `:65-75`, `:415`, `:1930`). The
split of case keys into machine and product is written down (`:326-351`). Per product it
returns the roll-gap model and its flags, force per width, a credibility mark, the closed-gap
flag, flatness and coil thresholds, the response to a reference roll stripe, chatter speeds, and
the product-check verdicts (`:667-833`); then a ranking per mechanism (`:924`). It does **not**
check any mill limit (the module imports neither `mill_limits` nor `setup_check`), builds no
route from stock, marks a doubled final pass "not modelled" with a one-strip estimate beside it
(`:774-781`), and rejects a row when the mill's model guards refuse the pass (`:763-768`). In
the guided app it is not a job; the app only takes its two typical mills from it
(`band_plain.py:2882-2890`).

**What it takes.** Per product: propose the passes from a stock gauge to the product gauge
(`recipe_search.py:1721`), check them (`setup_check.py:3679`) against the user's mill limits
(`mill_limits.py:228`), collect one verdict. New: a stock gauge per product family where the
catalogue has none, the loop, the page. No physics.

**What the user would see per product:** "not stopped by anything the tool knows", with the pass
count at each friction end; or what stops it and on which pass: roll force, torque, motor power,
mill speed, bending range, roll kiss, reel tension range, smallest gauge or width range of the
mill, coil mass, the roll-gap model's own range or the gauge floor (`thin_gauge.py`), or "needs
your passes" for a doubled product.

**Cost** `[computed]`: a set-up check takes about 18 s and a proposal adds about 68 s on a quick
run (`docs/band-app.md` 11.1, 11.8; `band_plain.py:9450`): 29 products × 86 s is 42 minutes on
one core, 76 minutes in detail; the survey already runs products in parallel (`:1347`).

**How far to trust each verdict before calibration.**

| Verdict rests on | Trust | Why |
|---|---|---|
| width, gauge range, coil mass, speed limit | firm | entered values against catalogue values |
| force, torque, power at sheet gauge (above about 0.1 mm) | moderate | slab model; one unfitted friction, an assumed flow stress for many products |
| force, torque, power at foil gauge | weak | the foil roll gap gives 0.42 of the one reference load (L-BITE-02) and a factor of seven over friction 0.02 to 0.04 on thin passes (earlier note 3.7) |
| pass count | weak | 3, 4 or none over friction 0.02 to 0.05 (P4R finding 2) |
| bending range, roll kiss | moderate | the two feedback levels agree on the bending set-point |
| flatness, coil, chatter | ranking only | ten-fold spread on I-units; linear chatter screen |
| product limits | as read | many from extracts and vendor pages |

So "cannot, because of a hard limit" is trustworthy; "can" means "not stopped by what the tool
knows". Three states are honest: stopped at every friction end, stopped at one end only, not
stopped. Size: medium.

### 1.2 Two set-ups side by side

Every run is stored with its case and result; "Previous runs" lists them (`docs/band-app.md`
section 7). No view compares two (no such function in `band_plain.py` or `band_app.py`). The
set-up table has one value, limit, margin and status per reject class and pass, for each
friction end (`setup_check.py:2971`). A comparison is: pick two stored runs, align passes, show
what was changed in the inputs (a difference of the two case files), and the margins side by
side with the sign of the change. Guards: same engine version, same friction ends; a difference
smaller than the solver tolerance shown as "no change". No engine work. Size: small. It is also
the cheapest way to deliver "what if": change one value, run again, compare.

### 1.3 A training view: what the sensors would show for a fault

**Available today.** Shapemeter: zone readings for each named profile (steady, each coolant
event at its peak, the healthy header's ripple, as measured hot), the dilution of a narrow band
in a wide zone, which nozzle feeds which zone (`band_sensors.py:588`, `:572`, `:734`, `:759`).
Thickness gauge: what share of a mark of a given pitch the gauge keeps through its spot and time
constant, the shortest pitch it resolves, which causes it would or would not show (`:297`,
`:326`, `:457`). Gauge in time: a 20 s run of the gauge error under a disturbance with the
tension trim and speed loop (`foil_gauge.py:551`), reel ripple (`:1220`). Chatter: a time trace
(`chatter.py:1049`). Flatness loop history and coolant event time course; gauge, screw move and
tension against speed along the coil (`coil_states.py:787`).

**Missing for a training view:** sensor noise (`band_sensors.py:36`); run-out amplitude as an
input; one time axis across the sensors (each section has its own); the plant's own controllers
(the tool simulates its own stated control law, not a vendor's: `band_sensors.py:65-68`).

**The job:** a "fault card" per Tier A cause: what the gauge trace, the shapemeter bars, the
force and the coil would show, at two sizes, with the noise band drawn, and one line on what
else looks the same. It is the reader of the signature library of Part 3. Size: small to medium,
after the generator.

### 1.4 Output, energy and heat per route

Unchanged from the earlier note (its rank 5): power per pass (`mill_limits.py:483`), main drive
(`reel_budget.py:790`), minutes per coil (`coil_course.py:349`), bite heat and its split
(`bite_tribology.py:1134`, `:1258`). New here only: the heat to the oil per pass gives the
coolant flow needed for a stated temperature rise by one division, a useful row beside the spray
inputs `[derived]`. Friction power at foil gauge is overstated (L-LIM-03), so kWh per tonne of
the last passes is an upper figure. Size: small.

### 1.5 The coil after the mill

- **Cooling time before the next pass:** exists as a case option: radial conduction through
  laps and gaps, time to fall below a limit (`wound_roll.py:665`, `:717`; inputs
  `band_width.py:5947`). Missing: carrying the cooled coil's temperature into the next pass as
  its entry temperature. Small.
- **Heat-up in the annealing furnace:** the earlier note called this "the cooling calculation
  reversed". The section does run with hotter surroundings (L-COIL-17), but its input stops at
  400 K (`band_width.py:5986`), below any anneal, and the surface coefficient is one entered
  number where a furnace has forced convection and radiation. Small to open; the result hangs on
  the coil's radial conductivity, that is on the gap between laps, which changes as the oil
  leaves. Label: an estimate of the coldest lap's time to temperature; nothing about oil.
- **Layer slip, telescoping, collapse:** 3.4.5. Build the weak-start and collapse indicator;
  drop the plain torque check from the plan.

### 1.6 What else the equation inventory supports

Modules the guided app has no question for: the product survey as a job (1.1); the older
time-domain reel and span prototypes (`transient_t1.py`, `transient_t2*.py`: prescribed strip
transport, a torque-driven elastic span with one and two reels; no roll gap); the finite
candidate ranking (`studies.py`, `schedule_search.py`); the sensor taxonomy (`sensors.py`); the
flowing energy ledger (`energy_handoff.py`). Three ideas neither list names:

1. **"What should I measure first?"** The tool already distinguishes typical, estimated and
   measured values, can fit the spray coefficient from a roll temperature scan
   (`band_thermal.py:1615`), emulate a plant zone step test (`width_model.zone_step_test`,
   `flatness_control.py:499`), back friction out of one logged force, and fit a hardening curve
   from tests. A job that ranks the unmeasured inputs by how far each moves the margins of the
   user's own set-up, and names the afternoon's measurement that replaces it, needs no coil log.
   It is the earlier rank 1 in small coin. Size: small to medium; no physics.
2. **Gauge-loop check for a foil mill.** Loop margins, the effect of gauge distance and time
   constant, a Smith predictor, saturation of the tension trim (`foil_gauge.py:438`, `:551`).
   The inputs are in the app; a job framed as "why does my gauge hunt after a speed change"
   would reach users who never open the detail folds. Label: the tool's own control law.
3. **Roll surface temperature within one turn** (`roll_skin.py`): the peak surface temperature
   against the oil's flash point per pass is computed and is the basis of the fire margin; as a
   job it belongs with 1.4.

---

## Part 4. The front page and the name (options, not a choice)

**Today:** one list of two cards (`band_plain.py:10582-10590`): find causes; check a set-up
(which holds "along the coil" and the proposed passes). The address carries the way in
(`?way=causes`), stored runs open on their own path (`docs/band-app.md` section 2).

| Option | Front page | Cost | Risk |
|---|---|---|---|
| A. More cards | one flat list: find a cause; check a set-up; what can my mill make; compare two set-ups; see what a fault looks like; output and energy | smallest: one list, one path each; tests of the front page and of stored runs | six cards of unequal weight; some are views on runs, not runs |
| B. Three questions | "Something is wrong on the strip" (find a cause, fault cards); "Set up or change a pass" (check, propose, along the coil, compare); "Plan" (what can my mill make, output and energy, the coil after the mill) | a second level of navigation; addresses and history entries change; worked examples re-homed | users of today's two cards must find them again |
| C. Mill first | "My mill" entered once and kept; the jobs are tabs on that mill | largest: a stored mill record apart from the case (the machine and product key split exists only in the survey, `band_survey.py:326`), migration of stored runs | best for a repeat user, worst for a first visit; touches every path |

**What a rename touches.**

| Item | Where | Note |
|---|---|---|
| Display name, page title, footer | `band_desktop.py:61` (`APP_NAME = 'Band Screening'`); `docs/band-app.md` | cheap |
| Installer name, Start-menu entry, program folder | `packaging/windows/band-app.iss:25`, `:33-34`, `:43`, `:68` | cheap to change; the `AppId` must stay (`:7-8`, `:24`) or the new installer will not update the old program |
| Data folder on users' PCs | `%LOCALAPPDATA%\Band Screening` (`band_desktop.py:14`, `:100`): runs, logs, settings | either keep the folder (name mismatch) or move it at first start and leave a pointer; a failed move loses a user's runs from view |
| Single-instance marks | mutex name (`band_desktop.py:86`); the `Server: band-app` answer the launcher looks for (`packaging/README.md:99`) | changing them lets an old and a new instance run side by side on one data folder |
| Launchers, spec files, log names | `start-band-app.*`, `band-app.spec`, `band-app.log` | cosmetic; scripts and docs refer to them |
| Document titles | `docs/band-app.md`, `docs/band-diagnosis.md`, README, third-party notices | text |
| Schema ids and stored runs | `physicroll.band_case.v2`, `physicroll.band_survey.v1` | should not change: stored runs and users' case files carry them |
| Module names `band_*.py` | 18 modules, the tests, the CLI | no user value; high cost |
| Python package name `physicroll` | `pyproject.toml:6`; about 630 files import or call it `[computed: a count by search]` | staying costs nothing; changing breaks every import and `python -m physicroll...` |

Three levels, each with its cost: (1) display name only (name, titles, installer text), keeping
folder, schema and package: days, low risk; (2) plus executable name and data folder with a
move at first start: a package of its own with an installer test on a machine that has runs;
(3) plus module prefix and schema ids: weeks, breaks stored runs, no benefit to a user.

---

## Part 2. Tandem mill (short, by the change of scope)

**What a coupled-stand model needs beyond one stand.** (a) Mass flow: the strip leaving stand
`i` enters stand `i+1`, so `h·v` is common. (b) Interstand tension as a state:
`dσ_i/dt = (E / L_0) · (V_in,i+1 − V_out,i)`, with `L_0` the stand spacing [BB-PIT19 EX, its
equation 9]. (c) The speed cascade: each stand's exit speed is roll speed times one plus forward
slip, and slip depends on both tensions. (d) Transport delay `L_0 / V` between stands. (e) Gauge
control across stands: feed-forward from the entry gauge, a gauge estimate from mass flow using
strip speed sensors, feedback from the exit gauge on the speed ratio; interstand tension held by
the next stand's gap or by speed. (f) Threading and tail-out: stands load one after another, with
part of the strip untensioned. (g) Flatness per stand, the last stand as the shape stand, and
strip temperature carried from stand to stand.

**Published models complete enough to code.** One article prints the whole set for control
studies: specific roll force with the Hitchcock radius, the gauge-meter relation
`h_out = S + S_0 + F/M`, forward slip after Ford, Ellis and Bland, the tension equation, first-
order actuators, the delay, and a five-stand operating point (0.140 to 0.062 inch, interstand
tensions 5.6 to 6.0 tons per square inch, 4 000 feet per minute; steel) [BB-PIT19 EX]. It rests
on a 2006 thesis and on Bryant's 1973 model [BB-PIT06 AB; Bryant CIT]. An open-access paper
gives a linear state-space model of a five-stand mill with the delay [BB-MRS AB].

**Data to check.** The printed steel operating point of BB-PIT19. In the project's list: OD-D1,
an open aluminium strip data set whose columns (suffixes 1 and 2, an entry, a "medium" and an
output tension) look like a two-stand mill; that reading is the open-data report's inference,
and the file has no units, time base, gauge or alloy, so only signs and ratios can be tested.
The synthetic five-stand sets [OD-S1] are a model's output, not a check. No aluminium tandem
data with units was found.

**Reused as it is:** the sheet roll-gap solver and its derivatives (force and slip against
gauge and both tensions are exactly the coefficients of the state equations,
`chatter.py:397`); the span element (`foil_gauge.py:1166`); mill limits, roll stack and roll
thermal per stand; the set-up table (a pass becomes a stand). **Changes:** the case (one pass
per case today), a simultaneous solve of the interstand tensions and speed ratios, a larger
state matrix with delays, no reels between stands. **Size:** steady coupled set-up: a phase;
dynamics and gauge control: a second phase; threading and tail-out: a new solver.

**Does a foil plant need it.** Aluminium tandem cold mills have two to four stands and roll can
stock and sheet down to 0.15 mm (one supplier's reference: a two-stand mill for can stock, 0.15
to 3.5 mm; another two-stand mill for automotive sheet from 0.5 mm) [BB-SMSAD VP]; a two-stand
aluminium mill with exit gauges of 0.2 to 1.5 mm is in the project's list [TM-LC18, search
summary read here], as is a four-stand aluminium tandem rolling can stock to 0.15 mm
[open-data report, section 2.4, a snippet there]. Foil below 0.2 mm is rolled on single stands. In the catalogue only the
can-body product names a tandem (README, correction 13).

**Verdict.** Not for the foil tool. The earlier note's reason ("the lead plant is single stand")
stands, with a firmer one: tandem gauges end where foil rolling begins. **Smallest useful first
step**, only if a strip customer with a tandem appears: a steady two-stand coupling (one unknown
interstand tension, mass flow, the existing solver twice), checked on two adjacent stands of the
printed steel operating point. Before that, the route across two mills (earlier note 3.6) gives
a foil plant what it needs.

---

## Part 5. What to build (ranked, for the foil mill)

Rank by value to a foil plant per unit of work `[derived]`. This list sits beside the earlier
note's: its rank 1 (replay of a logged coil and calibration) remains the gate for any size or
count.

| Rank | What | What the user gets | Size | New physics | Rests on | Must be labelled |
|---|---|---|---|---|---|---|
| 1 | Fault scenario generator and signature library (Tier A) | for each cause: what it looks like on each sensor, what it is confused with, the smallest size each sensor shows, at both model ends | medium | none; three small inputs (run-out amplitude, sensor noise, a stuck valve along the coil) | the engine's models and their two ends; vendor noise values | "simulated set, not plant data"; no frequencies, no probabilities |
| 2 | Fault cards (the training view) | a page per fault with the gauge trace, shapemeter bars, force and coil, at two sizes, with noise bands | small to medium | none | rank 1 | "what this model shows; your controller is not modelled" |
| 3 | "What can my mill make?" | per catalogue product: not stopped, or what stops it on which pass, at each friction end | medium | none | recipe, set-up check, mill limits; weak at foil gauge | "not stopped by what the tool knows", never "can make" |
| 4 | Two set-ups side by side | changed inputs and every margin of two stored runs | small | none | stored runs | margins of a screening model |
| 5 | Break exposure row (Tier B) | per pass and coil phase: tension against what a flaw of a stated size can stand; which setting lowers it | small | the strip-yield formula and a toughness scale | tensions computed; toughness and flaw size assumed | "index, not a break rate; flaw size assumed" |
| 6 | Coil start and collapse indicator | inner laps in hoop compression against start tension and taper; outer-lap pressure; air bound | small | none (a limit to compare with is missing) | winding model, one stack law for one gauge | "indicator; whether the coil telescopes is not predicted" |
| 7 | Pinhole exposure index (Tier B) | how the particle-borne count moves with gauge and with a cleanliness class; a mark where the doubled branch begins | small | one formula | a particle table from another alloy and plant | "index; the count needs two plant counts" |
| 8 | "What should I measure first?" | unmeasured inputs ranked by how far they move the user's margins, with the measurement that replaces each | small to medium | none | sensitivity runs | ordering only |
| 9 | Output, energy, heat and coolant flow per route; coil cooling carried to the next pass; furnace heat-up | tables | small each | none | friction level; coil conductivity | upper figure at foil gauge; heat-up says nothing about oil |
| 10 | Lubrication window transfer | where each pass sits in film thickness relative to a plant's known-good window | small | none | film formula; film strength missing | "film thickness only; not an onset" |

Outside the ranking: **tandem mill**: not for a foil plant; a steady two-stand coupling is the
first step if ever needed.

**Still not worth building, and why.**

| Not to build | Why |
|---|---|
| A break rate, a pinhole count, a "will it telescope" verdict | each needs a population or constant no foil source gives; an index is the honest form |
| An edge-crack damage model | constant varies 3.6-fold with stress state; edge stress in the gap is three-dimensional |
| A classifier trained on the synthetic set, as a product | learns the model's own partition; 50 to 60 % on real data in the one field with a comparison |
| Oil removal or staining in the anneal | scaling spans 0.4 to 119 h on unknowable gap |
| Herringbone onset, oil-pit density, gloss | the missing variable (film strength) is not in the engine; pits need finite elements |
| A torque slip check on the finished coil | 12 to 50 times margin in the tool's own model |
| A tandem mill | gauges end where foil begins |

---

## Part 6. Where this reading contradicts or revises earlier statements

**The earlier note (`what-else-to-simulate.md`).**

| There | Here |
|---|---|
| Finding 5, Part 5 row "Strip breaks: nothing predictive from physics; learned predictors on private plant data" | A physics-and-statistics break model exists and was field-checked, for paper webs [BB-UES01 EX; BB-UES99 AB; BB-SWI95 AB]. Its form applies; "not predictive for foil" stays true because the foil inputs are missing |
| Note 2: "no toughness of hard rolled foil was found" | One exists for as-rolled Al-3Mg foil, 30 to 250 µm [BB-LAM EX]; still none for 1xxx or 8xxx at 6 to 20 µm |
| Note 2: crack sizes from the simple formula, "the measured short-crack point says shorter" | The strip-yield form reproduces that point within 13 %; critical sizes are given with it (3.4.1) |
| Part 7: "Pinhole count from mill settings: no source gives one" | Still true from *mill settings*. From a particle size distribution a count of the right order can be written (3.4.2); it stays unclaimable. Revised from "not worth building" to "an index, small" |
| Part 7: "Learned break predictor, defect image classifier: need thousands of labelled plant records" | Stands. Added: hybrid methods that pretrain on simulated data and correct with few plant records are published for mills [OD-D5; BB-ZAN24 AB]; they still need plant records |
| Part 7: "Damage model for edge cracks" not worth building | Confirmed, with a measured reason (3.4.3) |
| Part 7: "Tandem mill: the lead plant is single stand" | Confirmed; firmer reason: aluminium tandem gauges end at 0.15 to 0.2 mm |
| 3.4, rank 4: "Telescoping and layer slip on the wound coil ... Size: small" | The torque criterion is uninformative on a normal coil (factor 0.02 to 0.11 by run). Replace by the weak-start and collapse indicator; the outer laps hang on air the tool cannot compute |
| 3.9: coil heat-up "the cooling calculation reversed ... small" | The input is capped at 400 K (`band_width.py:5986`) and a furnace-side coefficient is needed; still small, but not just a sign change |
| Part 1 table: `setup_check.py:3585` (`section`), `setup_sensitivity.py:1421` (`moves`) | Now at `:3679` and `:1425`; line numbers of a moving tree |
| Part 5 note 3: [WE-PAK19 AB] "particles above 2 µm make pinholes at 14 µm" listed beside TM-LB15 | The two disagree by an order of magnitude in particle size over gauge (TM-LB15: 2 to 3 µm particles do not hole 40 µm foil); not reconcilable from the parts read |

**The repository's documents and code comments.**

| Where | What it says | What I found |
|---|---|---|
| `physicroll/halfspace_bite.py`, module docstring | "Opt-in: nothing in `diagnose()` calls this module" | `band_diagnosis.py:95` imports it and `:923`, `:980` call it |
| `physicroll/band_sensors.py:4-7` | "There is no flatness controller (actuator fitting, valve logic; gap G5, Phase 2)" | a spray-zone loop with the tool's own law exists and the same file says so further down (`:65-68`); the opening sentence is from before it |
| `physicroll/wound_roll.py:133` | "No interlayer slip; no telescoping or V-buckle margin" | correct, and the reason the earlier rank 4 needed the check above |
| `docs/capabilities.md:18`, `:27-28` | no roll stack, buckling or bending model | still out of date, as the earlier note's Part 9 found |
| `docs/limitations.md` L-COIL-17 | the coil section warms when the surroundings are hotter | true, but only up to an ambient of 400 K (`band_width.py:5986`); the register does not say so |

---

## Part 7. Looked for and not found

- **Toughness or crack resistance of hard (H18, H19) 1xxx or 8xxx foil at 6 to 20 µm.** Terms:
  fracture toughness thin aluminium foil hard temper; essential work of fracture aluminium foil.
- **A size distribution of edge cracks or holes in aluminium foil** (after trimming, after a
  pass). Only words.
- **Break frequency of a foil mill against tension, pass or coil phase**, beyond the one plant
  chart with an unresolved unit [PK-S16].
- **Friction between oily aluminium foil laps**, and any telescoping or winding test on
  aluminium foil coils with numbers.
- **An equation with constants for matt-side roughness** against strain, grain size and
  interface friction, usable without finite elements. The constant of the strain-times-grain-
  size law was not read.
- **An onset criterion for herringbone or ladder cracks in film thickness and film strength**;
  the plant curve is a figure in a thesis, not read as numbers.
- **A model of oil transport between laps in the anneal**, or a stain criterion.
- **A fault signature library, a labelled fault set or a training simulator for an aluminium
  foil mill**; an open data set of foil-mill sensor traces with faults; an open web-handling
  data set (wrinkles, telescoping).
- **Published blockage statistics of roll coolant nozzles** (how many, how often).
- **Inclusion counts of foil stock by size**; the table used is from a 3xxx recycling
  casthouse.
- **Aluminium tandem cold mill data with units**, and any tandem mill for foil gauges.

Found but not read: BB-DOD80 (the classic paper on causes of edge cracking), Bryant (1973), the
full texts behind every AB above; the supplier's general tandem-mill page (refused the request);
the plant thesis's chapter 5 on web handling was not re-read here (its chapters 5.4, 6 and 7
were read for the Phase 4 report).

---

## Sources

### Existing ids used (tag as in the owning report unless "here")

WE-KAO (EX there; **read further here**: sections 3 and 4 of the second document,
https://www.diva-portal.org/smash/get/diva2:837812/FULLTEXT01.pdf), WE-MOL15 EX, WE-KLI16 EX, WE-ABBSIM VP, WE-HB12 VP, WE-LI10 AB, WE-PAK19 AB, WE-LU07
EX, WE-SUN14 AB, WE-YAN15 AB (`what-else-to-simulate.md`); PK-S16 FT (`phase4-literature.md`;
**contents page read here** at
https://opus.lib.uts.edu.au/bitstream/10453/44028/10/01Front%20part%201.pdf), PK-S1; P4-MUR06 EX,
P4-NIE24 (EX there, **EX here**, https://www.mdpi.com/2075-4701/14/11/1262); TM-LB15 (EX there,
**EX here** again, https://www.mdpi.com/2079-6412/15/4/472), TM-LA10 EX, TM-LC18 VP (**search
summary here**); SS-S29 VP, SS-S49 EX, SS-S55 EX, SS-S65 (VP, **read here** as an extract,
https://www.innovaltec.com/aluminium-foil-quality-blog/); BT-S28 EX, BT-S40 AB; TF-IMS VP; RG7
EX; AS-SZU20 FT; E6 FT (`phase1-equations.md`); P3-M1, P3-M2, P3-M4 VP; PT-T18; BF-S11 to S16;
OD-D1, OD-D3, OD-D7, OD-D5 (**abstract here**), OD-S1 (LP and paper EX there; **paper read
further here**, https://pmc.ncbi.nlm.nih.gov/articles/PMC13079315/: generation, anomalies,
Tables 1 to 3), and the aluminium four-stand tandem case study listed there as a snippet
(`gap-open-data-codes.md`); P4R =
`phase4-repo-and-framing.md`; `L-...` = `docs/limitations.md`.

### New sources (`BB-`)

| id | Citation | URL | Read |
|---|---|---|---|
| BB-LAM | Lamberson L., "Fatigue and fracture of thin metallic foils with aerospace applications", thesis, Georgia Institute of Technology (year not noted) | https://repository.gatech.edu/server/api/core/bitstreams/886929f7-0e4b-4bd5-8484-985eb0acdded/content | EX (sections 3.5, 4.1, Tables 3.2, 4.1) |
| BB-KAN05 | Kang Y.-L., Zhang Z., Wang H., Qin Q.-H. (2005) "Experimental investigations of the effect of thickness on fracture toughness of metallic foils", Mater. Sci. Eng. A 394:312 | https://doi.org/10.1016/j.msea.2004.11.044 | AB (search summary) |
| BB-LAN17 | Lanning W.R., Javaid S.S., Muhlstein C.L. (2017) "Reconciling fracture toughness parameter contradictions in thin ductile metal sheets", Fatigue Fract. Eng. Mater. Struct. | https://doi.org/10.1111/ffe.12600 | AB |
| BB-UES01 | Uesaka T., Ferahi M., Hristopulos D., Deng N., Moss C. (2001) "Factors controlling pressroom runnability of paper", 12th Fundamental Research Symposium | https://doi.org/10.15376/frc.2001.2.1423 | EX (long: equations 1 to 14, parametric and field study) |
| BB-UES99 | Uesaka T., Ferahi M. (1999) "Principal factors controlling press room breaks", TAPPI International Paper Physics Conference | https://imisrise.tappi.org/TAPPI/Products/IPP/IPP99229.aspx | AB |
| BB-SWI95 | Swinehart D.E., Broek D. (1995) "Tenacity, fracture mechanics, and unknown coater web breaks", Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321705 | AB |
| BB-GRE05 | Gregersen Ø.W. (2005) "Review: runnability, fracture and pressroom breaks", 13th Fundamental Research Symposium | https://doi.org/10.15376/frc.2005.2.797 | EX (one passage) |
| BB-WU24 | Wu Y., Yan H., Wang J., Zheng J., Na X., Wang X. (2024) "Research on online monitoring technology and filtration process of inclusions in aluminum melt", Sensors 24(9):2757 | https://pmc.ncbi.nlm.nih.gov/articles/PMC11086163/ | EX (section 4.2, Tables 2 and 3) |
| BB-UTS05 | Utsunomiya H., Sutcliffe M.P.F., Shercliff H.R., Bate P.S., Miller D.B. (2005) "Influence of friction on roughening of the matt surface in aluminium pack rolling", Int. J. Mach. Tools Manuf. 45:803 | https://doi.org/10.1016/j.ijmachtools.2004.11.009 | AB (introduction and first conclusion; the friction value from a citing review) |
| BB-KAW86 | Kawai N., Nakamura T., Ukai Y. (1986) on surface roughening of aluminium sheet under plastic strain, Bull. JSME 29(250):1337 | https://www.jstage.jst.go.jp/article/jsme1958/29/250/29_250_1337/_article/-char/en | AB (search summary; constant and its unit not read) |
| BB-GOO95 | Good J.K., Vaidyanathan N. (1995) "Importance of torque capacity in predicting crepe wrinkles and starring in wound rolls", Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321713 | EX |
| BB-VAI96 | Vaidyanathan N. (1996) "Wound roll slippage" / "Study on wound roll slippage", thesis, Oklahoma State University | https://hdl.handle.net/11244/34046 | EX (the equation) |
| BB-WAL13 | Walker T.J. (2013) "Machine and transverse direction errors in webs: diagnosis and remedies", Int. Conf. on Web Handling | https://hdl.handle.net/11244/322016 | EX (the sections on slip of layers) |
| BB-DOD80 | Dodd B., Boddington P. (1980) "The causes of edge cracking in cold rolling", J. Mech. Working Technol. 3:239 | https://doi.org/10.1016/0378-3804(80)90045-5 | CIT |
| BB-RIE07 | Riedel H., Andrieux F., Walde T., Karhausen K.-F. (2007) "The formation of edge cracks during rolling of metal sheet", Steel Res. Int. 78:818 | https://doi.org/10.1002/srin.200706291 | AB |
| BB-WAL20 | Walczuk-Gągała P., Pater Z., Wójcik Ł. (2020) "Determination of the value of the damage function in 1050A aluminium alloy", Adv. Sci. Technol. Res. J. 14(2):49 | https://doi.org/10.12913/22998624/118105 | EX (methods and results) |
| BB-MMS25 | "Determination of the critical effective strain of AA1050-O alloy to predict necking under cold plastic deformation", MM Science Journal, June 2025 (authors not noted) | https://www.mmscience.eu/journal/issues/june-2025/articles/determination-of-the-critical-effective-strain-of-aa1050-o-alloy-to-predict-necking-under-cold-plastic-deformation/download | EX |
| BB-WEN19 | Wen J., He J., Liu Y. (2019) "Numerical simulation and experimental research of the aluminum alloy rolling edge crack at room temperature", Procedia Manuf. | https://doi.org/10.1016/j.promfg.2019.12.029 | AB |
| BB-CAI25 | Cai S., Zhang Q. et al. (2025) "Research progress on edge cracking behavior and mechanisms of steel strip during rolling process: a review", J. Manuf. Processes 156:683 | https://doi.org/10.1016/j.jmapro.2025.11.008 | AB |
| BB-MPH | Laugier et al., as indexed (2014) "Micro-plasto-hydrodynamic lubrication, a fundamental mechanism in cold rolling", Adv. Mater. Res. 966-967:228 | https://doi.org/10.4028/www.scientific.net/AMR.966-967.228 | AB (search summary) |
| BB-US753 | US 4,325,753 "Process for degrease annealing thin strip and foil made of aluminum and aluminum alloys" | https://patents.google.com/patent/US4325753A/en | AB (search summary) |
| BB-PSU | "Vaporization rates for rolling oil using computer simulation" (a university publication record) | https://pure.psu.edu/en/publications/vaporization-rates-for-rolling-oil-using-computer-simulation-impr/ | AB (search summary) |
| BB-ZAN24 | Zang J. (2024) "Research on fault diagnosis model method of AGC hydraulic system based on transfer learning" | https://doi.org/10.1109/spic62469.2024.10691494 | AB |
| BB-CHE23 | Chen D., Shao J., Li M., Xiang S. (2023) "Digital twin-based fault diagnosis platform for final rolling temperature in hot strip production", Materials | https://pmc.ncbi.nlm.nih.gov/articles/PMC10648113/ | EX |
| BB-ESR25 | "A study on the use of simulation data for data-driven fault diagnosis of various rolling bearings using transfer learning", ESREL-SRA-E 2025, paper P8201 (authors not noted) | https://rpsonline.com.sg/proceedings/esrel-sra-e2025/pdf/ESREL-SRA-E2025-P8201.pdf | EX (results and conclusion) |
| BB-MAT24 | Matania O. et al. (2024) "A systematic literature review of deep learning for vibration-based fault diagnosis of critical rotating machinery: limitations and challenges" (journal not noted) | (a copy on a user forum; see the reply's working notes) | EX (section 6) |
| BB-SON22 | Song M.-M. et al. (2022) "Research on fault diagnosis method of planetary gearbox based on dynamic simulation and deep transfer learning", Sci. Rep. | https://www.nature.com/articles/s41598-022-21339-5 | EX |
| BB-PIT19 | Pittner J., Simaan M.A. (2019) "Improved advanced control for fault-tolerant operation of a tandem cold rolling mill", a steel association's technical article | https://www.ece.ucf.edu/simaan/Mill-Project/2019-P02.pdf | EX (process model, Tables 1 and 2, equations 1 to 11) |
| BB-PIT06 | Pittner J. (2006) doctoral thesis on control of a tandem cold metal rolling mill, University of Pittsburgh | https://core.ac.uk/download/12206553.pdf | AB (search summary) |
| BB-MRS | "Modeling, simulation and identification for control of tandem cold metal rolling", Materials Research (open access; authors not noted) | https://scielo.br/j/mr/a/JxXk6gdTgLzqt9R9WW4QvSy/?lang=en | AB (search summary) |
| BB-SMSAD | A mill builder's reference page for an aluminium cold rolling complex (single-stand mill and two two-stand tandem mills) | https://www.sms-group.com/plants/reference-detail/aluminum-cold-rolling-complex-aluminum-dynamics-llc-usa-96 | VP |

BB-MAT24 was read from a copy at
https://community.jmp.com/kvoqx44227/attachments/kvoqx44227/discussions/103945/7/Matania%20et%20al%20Lit%20Review%202024.pdf
(the publisher's page was not opened).

---

## Files

- `beyond-band-diagnosis.md`: this note.
- `docs/dev/gap-implementation/prototypes/beyond-band-diagnosis/bb_checks.py` and `bb_checks.out`: the check calculations behind every `[computed]` number (the
  strip-yield check, critical flaw sizes, the weakest-link ratios, the pinhole counts, the torque
  capacity on the tool's winding model, the oil scaling, set sizes and run times, the gauge-noise
  thresholds). Run from the repository root with
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 docs/dev/gap-implementation/prototypes/beyond-band-diagnosis/bb_checks.py`; read-only; under a
  second. Two `[computed]` numbers are plain arithmetic in the text: the film change with oil
  temperature (`exp(-0.015 × 4)`, `exp(-0.015 × 17)`) and the survey run time (29 × 86 s).
- Not kept in the repository (1.1 MB, reproducible): the result of the one full run of the battery-foil demo
  (`band_diagnosis.diagnose` on `scenarios/band_diagnosis_battery_foil.json`, 96.7 s), from which
  the `[by run]` signature numbers were read. The weak-start winding runs and the air-film values
  were made with `wound_roll.wind_uniform` and `wound_roll.entrained_air_film_m` in one-line
  calls (inputs in 3.4.5).

No test suite was run for this note.
