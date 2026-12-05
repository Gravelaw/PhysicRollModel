# What else the tool could simulate: mill set-up, defects, optimisation of the present settings, and the rest

> Status of this note: research only; nothing in the tool uses it yet and no code was changed.
> Nothing here was measured on a mill. Numbers tagged `[computed]` were computed for this note
> (script and output named under "Files"); statements tagged `[derived]` are my own reasoning, not a
> source's. The recipe (SPEC27, draft) is not re-planned here; where a candidate touches it, the note
> says so and stops.

Date: 2026-12-05. Read-only on the repository except this file, one row in `README.md` and one
check script. Web sources are quoted as data; no instruction found in a page was followed.

**The question** (the owner's): what else can be simulated, beyond the cause shortlist, the set-up
check, the along-the-coil view and the planned recipe; in particular mill set-up, defects, and
optimisation of the present mill settings.

**How to read the tags.**

| Tag | Meaning |
|---|---|
| FT | full text read |
| EX | an extract read (search extract, part of the text, or a poor text layer); numbers quoted are from the part read |
| AB | abstract only |
| VP | vendor, producer or trade page |
| CIT | seen only as a title or a citation |
| `[computed]` | computed here from the stated inputs |
| `[derived]` | my own reasoning; no source read states it |
| `[by run]` | read off a small read-only run of the tool on 2026-12-05 |

Sources already in the project's lists are cited by their existing ids (`P4-`, `PK-`, `PQF-`, `TM-`,
`TR-`, `SS-`, `BT-`, `AS-`, `RG`) and were not searched again; where one was read further for this
note the tag says "here". New sources carry the prefix `WE-` and are listed at the end.

---

## The findings that matter most

1. **Most of what the owner asks for needs no new physics.** The tool already computes, pass by
   pass, the roll force, torque, power, strip and roll temperatures, roll bending for a flat strip,
   the thermal crown as the roll warms, the gauge error at a speed change, the reel loads, the coil
   stresses and a margin for most reject classes. What is missing is (a) a comparison with the
   mill's own logs and (b) a search around these calculations. The three things to build first are
   of that kind.
2. **Build first: replay of a logged coil, and calibration from it.** Take one coil's log (speed,
   force, screw position, tensions, gauge, bending), run the model through the same coil and show
   model against log, state by state. Then fit the few values the model has to guess today. Every
   published set-up system works this way [P4-ABB09 FT; P4-MUR04 EX]. It is also the only way to
   replace the friction-against-speed placeholder, on which the tool's statements about speed, about
   gauge at a speed change and about the tail all rest: the acceleration ramp of every coil is a
   speed sweep on the plant's own mill, oil and rolls `[derived]`.
3. **Build second: "improve this set-up".** A search around the plant's present settings (speed,
   tensions, split of the reduction, bending) that reports which limit stops each pass first and
   which change relieves it. Published optimisers do exactly this and stay close to the schedule the
   mill already runs [P4-MUR04 EX]. Before calibration the tool can say *which* limit binds and in
   which direction to move; it must not say how many per cent of output this gains. The gains
   published for calibrated systems are a few per cent or less (0.4 % productivity, 3 % less
   off-gauge length [P4-MUR04 EX]), which is below the error of an unfitted model.
4. **Build third: a roll and coolant plan for a campaign.** Which ground camber keeps the roll
   bending in the middle of its range from the cold roll to the hot roll, what bending preset to
   start with after a roll change, how many coils until the roll is at its running shape, and the
   steady coolant levels across the width. The pieces exist; the tool does not yet carry the roll
   temperature from one coil to the next or search over the camber. This rests on the spray cooling
   values, not on the friction-against-speed placeholder.
5. **For defects, a published model complete enough to code exists for the classes the tool
   already covers, and for almost none of the others.** Off-gauge, off-flatness, chatter, coil
   stresses, ridges, troughs, edge tension, fire and softening in the coil are computed today. For
   pinholes, strip breaks, herringbone, oil stains, streaks, roll pick-up, slivers and the doubling
   defects the open literature gives causes and remedies, not a calculation. No source read predicts
   a pinhole count or a break rate from mill settings. The strongest published levers for pinholes
   and breaks are oil filtration and metal cleanliness, which no roll-gap model contains [PK-S16 FT;
   TM-LB15 EX].
6. **The useful defect work is small and of rule kind**: a telescoping and layer-slip check on the
   coil the tool already winds, a list of break indicators per pass, and rule rows for pinholes,
   herringbone and residual oil that say what the published practice is and which way each setting
   pushes. Each is days, not a phase, and each must be labelled as a rule.
7. **The doubled final pass can be computed as one strip of twice the gauge**, with no new solver
   `[derived]`. A check run shows why it cannot be claimed yet: at these gauges the foil roll-gap
   model's force goes from 0.8 to 5.7 kN per mm when friction goes from 0.02 to 0.04, against 3.3 to
   5.8 published `[computed]`. Seven products finish doubled and three more may. This is worth
   opening only after calibration.
8. **Energy is not where the money is.** The work of deformation from 260 to 18 µm is about
   40 kWh per tonne `[computed]`, against about 640 kWh per tonne for all energy of aluminium cold
   rolling in one sector study [WE-DOE07 EX; what the figure includes was not checked]. A report of
   kWh per tonne and tonnes per hour per pass is cheap and worth having; an energy optimiser is not.
9. **Not worth building** (no data to check, a new solver, or outside the rolling mill): a damage
   model for edge cracks, a pinhole-count predictor, a learned break predictor or a defect image
   classifier, a roll wear model for foil, the kinetics of oil removal in annealing, slitting burr at
   foil gauge, separating, a tandem mill.
10. **Four places in the repository's documents are out of date** against the code (listed in
    Part 9): the capability table still says there is no roll stack or buckling model; the
    limitations register names Phase 3a as the last built phase; the research README counted fifteen
    reports where its table listed nineteen (corrected with this report); and the count "38 reject
    classes, 11 with nothing" is superseded by the reject register.

---

## Part 1. What the tool computes today that these ideas would reuse

Verified by reading the code; line numbers are of the working tree on 2026-12-05.

| What | Where | Note |
|---|---|---|
| Reject register: one row per reject class with what the tool computes for it | `physicroll/reject_register.py:579` (`register`) | 27 products; for battery collector foil 31 rows, of which 6 "no model", 1 "outside", pinholes "limit only" `[by run]` |
| Set-up check: per-pass reject table, the three settings that move each margin most, how far a setting can go | `physicroll/setup_check.py:3585` (`section`); `physicroll/setup_sensitivity.py:1421` (`moves`), `:1565`, `:1675` (windows) | speed, oil temperature and roughness run at two friction ends (L-SET-11) |
| Gauge budget and gauge loop per pass | `physicroll/setup_targets.py:420`, `:468`, `:512` | linear about the operating point |
| Along the coil: timeline, roll gap at each speed, screw move, entry tension | `physicroll/coil_course.py:349`; `physicroll/coil_states.py:787`, `:317`, `:378` | quasi-static, no inertia |
| Bearing oil film against speed | `physicroll/coil_states.py:187`, `:253` | formula of TR-KUC |
| Crown and bending as the roll warms, from a cold or a steady roll | `physicroll/coil_crown.py:577` (`pass_crown`, `roll_start`), `:225` | each coil starts cold or steady; nothing carried between coils |
| Bending for a flat strip, bending influence, roll-kiss onset against bending, added camber and width | `physicroll/band_roll_stack.py:790`, `:691`, `:856`, `:1339` | two tension-feedback levels |
| Roll temperature across the width with spray headers; a controlled run | `physicroll/roll_thermal.py:230`, `:1139`, `:1287`, `:1462`; `physicroll/spray_rows.py:220` | spray coefficient is an input or fitted |
| Flatness loop with coolant zones | `physicroll/flatness_control.py:163`, `:263`, `:373`, `:499` | steady zone levels only |
| Reels, main drive, tail estimate | `physicroll/reel_budget.py:881`, `:790`; `physicroll/coil_tail.py:295` | |
| Mill limits per pass: force, torque, power, speed, bending and tilt range | `physicroll/mill_limits.py:449`, `:483`, `:508`, `:665`, `:715` | |
| Wound coil: radial and hoop stress by lap, air film, lanes across the width, radial conductivity, cooling | `physicroll/wound_roll.py:280`, `:367`, `:446`, `:514`, `:523`, `:587`, `:639` | |
| Buckling: critical mode, wave after buckling | `physicroll/strip_buckling.py:346`, `:445` | |
| Rules: pinhole limit at final gauge, coil temperature, softening in the coil | `physicroll/recipe_rules.py:313`, `:347`, `:556` | limits, not models |
| Friction backed out of a logged roll force; friction from force and slip | `physicroll/band_process.py:2619`, `:2380`, `:2235` | one value per pass |
| Spray coefficient from a roll temperature scan; hardening curve from tests | `physicroll/band_thermal.py:1538`; `physicroll/band_cli.py:91`, `:120` | |
| Pass search and a replay contract | `physicroll/schedule_search.py:141`; `physicroll/operational_replay.py:77`, `:290` | the replay module is a data contract; it predicts nothing |
| Foil roll gap | `physicroll/foil_bite.py:591` | experimental; 0.42 of the one reference load (L-BITE-02) |

Speed of the fast path: a nominal roll-gap solve takes 40 to 80 ms and a full state of a pass 20 to
44 s [SPEC27 section 0]. Five settings at five levels each on four passes is 12 500 nominal solves,
about a quarter of an hour on one core `[computed]`; a search that moves one setting at a time needs
tens.

---

## Part 2. The ranked list

Rank is by value to a foil plant per unit of work `[derived]`. Size: **small** = days to two weeks
inside existing modules; **a phase** = a specification with several packages, like SPEC24 to 26;
**new solver** = equations the tool does not solve today. "Placeholder" = the unfitted
friction-against-speed law (L-FRIC-01, L-DYN-10).

| Rank | Candidate | What the mill person gets | Size | New physics | Open data to check it | Rests on |
|---|---|---|---|---|---|---|
| 1 | Replay of a logged coil, and calibration from it | model against the mill's own log, state by state; the guessed values replaced by fitted ones, with a record of what was fitted from which coil | a phase | none | none for aluminium foil; the steel speed table TR-BOE20 for the fit routine | the flow stress entered (level of friction); removes the placeholder |
| 2 | "Improve this set-up": search around the present settings | per pass: the limit that binds first, the change that relieves it, time per coil and smallest margin before and after | a phase (a small first step is possible) | none | none; published optimisers give the form only | the placeholder for every proposal that changes speed; friction level for the rest |
| 3 | Roll and coolant plan for a campaign | ground camber, bending preset cold and hot, coils until the roll is at shape, steady coolant levels | a phase (the smallest of the three) | none; roll temperature carried between coils | none for a foil mill; one published zone step response | spray coefficient and heat share (inputs), not the placeholder |
| 4 | Defect register: the rule rows and the layer-slip check | telescoping and layer slip on the wound coil; break indicators; rule rows for pinholes, herringbone, residual oil | small, each | none | film winding tests for the slip criterion; none for foil | layer friction and stack stiffness (inputs); rules are rules |
| 5 | Energy, output and heat to the oil per pass and per route | kWh per tonne, tonnes per hour, heat the coolant must take | small | none | sector figure only | friction level (friction power is overstated at foil gauge, L-LIM-03) |
| 6 | Route across two mills | a mill record per pass, so limits and roll data follow the mill | small | none | not needed | nothing new |
| 7 | Doubled pass as one strip of twice the gauge | force, torque, power and limits for the last pass of seven to ten products | small to code; not claimable before rank 1 | none (an assumption) | three published set-ups without roll diameter | friction level, to which the foil model is very sensitive |
| 8 | Ranges in place of two ends | a spread on each margin | small, after rank 1 | none | none | a fitted friction law; conflicts with "ends, not ranges" before |
| 9 | Coil heat-up in the annealing furnace | time for the coldest lap to reach temperature | small | none (the cooling calculation reversed) | none | coil conductivity (wound-in pressure, oil film) |
| 10 | Roll roughness, oil choice and roll life as trends | friction and reached speed against metres rolled since the roll change | small, after rank 1 | none (a trend of fitted values) | none for aluminium foil | plant logs only |
| 11 | Hand-over of the strip profile between passes | profile and flatness carried from pass to pass | a phase | none | none | already identified (P4R Part 7 rank 6; SPEC27 leaves it to its own brief) |
| 12 | Threading, tail-out and the gauge loop in time | head and tail off-gauge length | new solver | yes | one mill series for the tail (TR-SPT15) | already identified (SPEC27 out of scope; P4R Part 7 rank 8) |

Not ranked because not recommended: see Part 7.

---

## Part 3. The candidates, one by one

### 3.1 Replay of a logged coil, and calibration from it (rank 1)

- **What the mill person gets.** A page that takes one coil's log and shows, for each stretch of the
  coil (thread speed, each step of the ramp, running speed, slow-down), the logged roll force,
  screw position, tensions, gauge and motor power beside the model's. Then a short list of fitted
  values (friction per pass and against speed, mill stiffness, the bearing oil-film term, the spray
  coefficient) with the coil they came from, which the other pages can use in place of the entered
  guesses. It is the first time the tool is compared with a mill: today nothing is.
- **Reuses.** The speed states of a pass (`coil_states.py:787`), the timeline (`coil_course.py:349`),
  friction backed out of a force (`band_process.py:2619`) and from force and slip (`:2380`), the
  spray fit (`band_thermal.py:1538`), the hardening fit (`band_cli.py:91`), the bearing film
  (`coil_states.py:253`), the contract of `operational_replay.py` (recipe, sample, steady window).
- **New.** A reader for a time series; cutting the log into steady stretches; the table of model
  against log; friction backed out at every stretch of the ramp and a law fitted through the points
  (the two forms the tool already accepts: plateau plus exponential, power law); a dated calibration
  record stored with the mill record; and the missing "apply" step (P4R Part 7 rank 7 names it).
  Results stay shown both ways, as entered and as fitted, in line with the rule of two estimates.
- **Published basis.** Adaption of yield stress, friction and heat-transfer coefficients from the
  measured coil is part of the one set-up system read in full [P4-ABB09 FT]. One optimiser
  multiplies each model by measured over calculated before it searches [P4-MUR04 EX]. Friction and
  flow stress cannot be separated from force alone; two papers use force together with forward slip
  measured by a strip speed gauge [WE-WAN07 AB; WE-BYO08 AB]. One paper fits strength, hardening,
  rate dependence and friction at low and at high speed as probability distributions from four coils
  of a production mill, stainless steel [WE-NEL14 AB]. Mill stiffness is fitted on line by recursive
  least squares in one paper [WE-WEH20 AB]. Vendors replay recorded coils through their models for
  commissioning and training [WE-KLI16 EX; WE-JIA16 EX; WE-ABBSIM VP]. None of these prints an
  equation the tool lacks; the fitting is least squares on the tool's own model.
- **Two cautions from the foil sources.** When the work rolls touch beside the strip the load cell
  reads strip force plus contact force and this "affects learning" [TM-LA36 FT]; the replay must
  mark such passes and not fit friction from them without the roll-kiss share. With force only, the
  *level* of friction stays tied to the flow stress entered; the *change* of friction along one ramp
  does not, because the strip is the same `[derived]`.
- **Plant data needed.** One coil's log per pass at a sampling of about a second or faster: strip
  speed and roll speed (their ratio gives the forward slip), roll force, screw or cylinder position,
  entry and exit tension, entry and exit gauge, bending, motor current or power, oil temperature;
  plus the roll diameters and cambers in the mill that day.
- **Open data to check.** None for aluminium foil (gap study section 10). The fit routine can be
  tested on the steel pilot-mill table already in the repository (TR-BOE20, `benchmarks`) and on
  synthetic logs made by the tool itself. The open cold-mill data set D1 has set speeds per segment
  and no ramps.
- **Size.** A phase.
- **Rests on.** Not on the placeholder: it replaces it. It rests on the flow stress entered and, at
  foil gauge, on the experimental foil roll gap (L-BITE-02): a fitted friction absorbs that model's
  error, which is the usual meaning of an adaption factor and has to be said on the page.

### 3.2 "Improve this set-up" (rank 2)

- **What the mill person gets.** For the set-up as run today: per pass, which limit is nearest
  (motor power, mill speed, chatter, strip or coil temperature, fire, reel tension, bending range,
  roll kiss, gauge tolerance), and a short list of changes that widen the smallest margin or shorten
  the coil time, each with what it costs elsewhere. No verdict and no "optimum": a table of the
  present set-up beside two or three alternatives.
- **Reuses.** `setup_sensitivity.moves` and the windows (`setup_sensitivity.py:1421`, `:1675`), the
  per-pass limits (`mill_limits.py:508`), bending for flat (`band_roll_stack.py:790`), the reel
  budget (`reel_budget.py:881`), the timeline for time per coil (`coil_course.py:349`), and the
  propose-then-check pattern and search of SPEC27 (nominal solves to propose, full states to check).
- **New.** A starting point taken from the plant's set-up; a search that moves away from it only as
  far as needed (a penalty on the distance, as in P4-MUR04); the before-and-after table. No physics.
- **Published basis.** Part 5.
- **Plant data needed.** The present set-up per pass and the mill limits (both already asked for by
  the set-up check). For any size of gain: rank 1 first.
- **Open data to check.** None. The published cases give objective and constraint forms, not a mill
  to reproduce.
- **Size.** A phase if done for all settings; a small first step is the "speed to the nearest limit"
  row per pass, which is a root search on existing margins.
- **Rests on.** Every proposal that changes speed rests on the placeholder and is shown at both
  friction ends (L-SET-11). Proposals at held speed (tensions, split of reduction, bending) rest on
  the friction level, entered or backed out of the logged force.

### 3.3 Roll and coolant plan for a campaign (rank 3)

- **What the mill person gets.** For a sequence of coils on one pair of work rolls: the bending
  needed for a flat strip on the cold roll and on the hot roll, and the ground camber for which both
  sit inside the bending range with room to spare; the bending preset for the first coil after a
  roll change and how it moves coil by coil; the metres or minutes until the thermal crown is at
  90 %; the steady coolant level per zone for a flat strip; a mark where the strip edge sits on the
  step of the roll temperature.
- **Reuses.** `coil_crown.pass_crown` with a cold or a steady roll (`coil_crown.py:577`), bending for
  flat and the added-camber search (`band_roll_stack.py:790`, `:856`), the roll thermal run
  (`roll_thermal.py:1287`, `:1462`), the zone influence matrix and controller
  (`flatness_control.py:163`, `:263`), the spray layout (`spray_rows.py:220`). The numbers of the
  demo already show the size of the effect: thermal crown 26 % at the end of a 75 s ramp and 95 %
  after 17 minutes, 79 kN per chock of bending between cold and hot roll, about 27 µm of ground
  camber on the radius for no bending [P4R finding 7].
- **New.** The roll temperature carried from the end of one coil through the coil change into the
  next (today each coil starts cold or steady); a pause with the sprays on or off; a loop over the
  ground camber; the table. No new equations.
- **Published basis.** A foil set-up system is used off line "to determine an initial cutting curve"
  for the roll grinder [TM-LA36 FT]. Camber by pass is tabulated in `roll-grinding.md` sections 2.2
  to 2.6. A cold mill's coolant zones were identified as first-order with a time constant of about
  20 s and about 6 I-units per zone switched, at 0.15 mm exit gauge, 1025 mm width and 160 m/min,
  neighbours hardly affected, both scaling with load times speed over width; a predictive on-off
  control improved the mean largest deviation from 9.8 to 8.4 I-units [TM-LA10 EX here; the metal is
  not stated in the part read]. A patent allocates zone sprays by least squares on influence
  functions [WE-EP077 EX], which is what `flatness_control` already does. A thesis on a hot
  aluminium reversing mill reports roll thermal camber computed with a coefficient per spray zone
  agreeing with measured cambers, and that level spray patterns gave the best shape [TR-COL89 EX;
  hot rolling with water, not foil in kerosene].
- **Plant data needed.** Zone flows and the spray pattern in use; a roll temperature scan after a
  stop (the tool can fit the spray coefficient from it); ground cambers in use; bending range; the
  usual order of coils between roll changes.
- **Open data to check.** No thermal crown against time for a foil mill is open (gap study
  section 10). The one published zone step response above is a single point to compare the zone
  model with.
- **Size.** A phase, the smallest of the three.
- **Rests on.** The spray coefficient and the share of the heat going to the roll (inputs, not
  verified), and the friction level through the heat; not on the placeholder. The two
  tension-feedback levels differ ten-fold on flatness but agree on the bending set-point (118 and
  121 kN per chock, P4R finding 6), so the bending and camber rows are the firmer part.
- **What not to promise.** A spray pattern for the transient. No model read proposes one per state
  (SPEC27 says the same); the tool can give steady levels and the time the roll takes to get there.

### 3.4 Defect register: the layer-slip check and the rule rows (rank 4)

Four separate small items; detail by class in Part 4.

- **Telescoping and layer slip on the wound coil.** The tool already has the radial pressure between
  laps (`wound_roll.py:280`, `:446`) and the air film wound in (`:367`). The published check is a
  comparison of the shear between laps with friction times that pressure: slip factor
  `SF = sqrt(τ_rz² + τ_rθ²) / (μ σ_r)` [WE-MOL15 EX, its equation 23; the same criterion in WE-WEN22
  EX], or the friction force of a lap `F = 2π r μ_eff σ_r W` against the force that pushes it
  [SS-S49 EX]. The in-plane part (the reel torque during acceleration trying to turn the coil on
  itself) can be computed from the reel budget (`reel_budget.py:881`) `[derived]`. The axial part
  needs an axial force that no source gives for a foil coil; the row can show the force the coil
  would stand, not whether it telescopes. New inputs: friction between oily laps and the radial
  stiffness of the stack; neither found for aluminium foil. Size: small.
- **Break indicators per pass.** No break rate. A row that gathers what the tool has: tension as a
  share of the strip's strength at each pass, the edge tension peak from the roll stack, the tension
  excursion at a speed change (`coil_states.py:378`), the chatter margin, and the pinhole allowance
  against gauge. Size: small.
- **Rule rows for pinholes, herringbone and residual oil.** Text rows with the published practice
  and the direction of each setting, tagged as rules, beside the existing limit rows
  (`recipe_rules.py:313`). Size: small.
- **Rests on.** Nothing in the roll gap; the rules rest on the sources as read.

### 3.5 Energy, output and heat to the oil (rank 5)

- **What the mill person gets.** Per pass and per route: kWh per tonne at the main drive and the
  reels, tonnes per hour, minutes per coil, and the heat the coolant has to carry away.
- **Reuses.** `mill_limits.power_balance` (`mill_limits.py:483`), `reel_budget.main_drive` (`:790`),
  the timeline (`coil_course.py:349`), the thermal check (`band_thermal.py:1031`).
- **New.** Sums and a table.
- **Published basis.** Deformation energy per unit mass is flow stress times `ln(H/h)` over density
  [WE-DOE07 EX]. One model study on a steel reversing mill reports 108.5 to 92.5 kWh per tonne when
  the decoiler tension is raised from 0.01 to 0.2 of the deformation resistance [WE-PER20 AB]. One
  schedule optimiser uses minimum energy and equal power margin as two of three objectives
  [WE-YAN22 EX]. One study fits the specific energy of an aluminium cold mill from 1 345 production
  records by machine learning [WE-AGG26 AB; data not open].
- **Size of the prize** `[computed]`: plastic work from 260 to 18 µm at a mean flow stress of
  150 MPa is 148 kJ/kg, 41 kWh per tonne, about 6 % of the 640 kWh per tonne quoted for the sector.
  The rest is friction and drive losses, pumps, fans, heating and annealing, which the tool does not
  model. By contrast one more m/s on an 18 µm, 1.2 m pass at 10 m/s is 0.21 t/h on 2.10 t/h
  `[computed]`.
- **Size.** Small. **Rests on.** The friction level; the friction power of the foil roll gap is
  overstated (L-BITE-03, L-LIM-03), so kWh per tonne of the last passes is an upper figure.

### 3.6 Route across two mills (rank 6)

- **What.** Published foil routes run the first passes on one mill and the last on another (for
  example 215, 116, 55 µm on a first mill, then doubled passes [PK-S2, as cited in
  `product-requirements-foil.md` line 629]). The tool has one mill record per case. Letting each
  pass name its mill record (limits, roll diameters, cambers, sprays) makes the set-up check and the
  recipe valid for such a route.
- **Size.** Small; a data change, no physics. A tandem mill (two stands coupled by the strip) is a
  different thing and is not worth building for a foil plant (Part 7).

### 3.7 Doubled pass as one strip of twice the gauge (rank 7)

- **The idea** `[derived]`. Two equal sheets rolled together between equal rolls: by symmetry there
  is no shear on the plane between them, so in a slab model the pack behaves as one strip of twice
  the gauge for force, torque, power and slip. 2 x 14 to 2 x 6.5 µm is then 28 to 13 µm, inside the
  foil model's range (exit not below 8 µm). No source read states this; the one finite-element study
  of pack rolling read treats the pack as one body for the same purpose [BT-S28 EX].
- **Check run** `[computed]`, mattress foil model, roll radius 0.135 m assumed (the demo's; the
  sources do not print one), width 1 m, friction and flow stress varied:

  | Pass | friction 0.02 | 0.03 | 0.04 | published |
  |---|---|---|---|---|
  | 2 x 14 to 2 x 6.5 µm, as 28 to 13 µm, entry/exit stress 45/37 MPa | 0.84 / 1.24 kN/mm | 2.10 / 3.72 | 5.66 / refused | about 4903 kN on 0.84 to 1.48 m: 3.3 to 5.8 kN/mm [PK-S16 FT] |
  | 29 to 14 µm single, entry/exit stress 52/50 MPa | 0.64 / 0.95 | 1.49 / 2.38 | 3.00 / 7.40 | about 4511 kN: 3.0 to 5.4 kN/mm [PK-S16 FT] |
  | 2 x 38 to 2 x 20 µm, as 76 to 40 µm, entry/exit stress 45/45 MPa | 0.44 / 0.57 | 0.68 / 0.92 | 1.08 / 1.48 | 1471 to 1961 kN, width not printed [PQF-CN101 EX] |

  Each cell: flow stress 150 / 175 MPa (assumed); the stresses are picked inside the printed ranges
  (`phase4-literature.md` section 1.3). The model runs and the published loads fall inside the
  span, but the span is a factor of seven over friction 0.02 to 0.04. The same holds for the single
  pass before doubling, so this is a property of the foil roll gap near its limiting gauge, not of
  the doubling assumption. The forward slip returned for the two thin passes is 24 to 57 %, far
  above what foil mills report (0.43 to 4.44 % in one table [TM-LB15 EX here; passes not matched]);
  the limitations register already flags the large slip (L-BITE-03).
- **What stays a rule.** Unequal sheets, the matt surface (finite-element work only [BT-S28 EX;
  BT-S29]), bright spots, creases (below about 4500 kN in one plant [PK-S16 FT]), separation.
- **Size.** Small to code. **Verdict.** Open it after rank 1, when friction on the last passes is
  fitted from logged force; before that it would print numbers no one can stand behind.

### 3.8 Ranges in place of two ends (rank 8)

Published: probability distributions of the fitted parameters carried through the force model
[WE-NEL14 AB]. The tool today shows two friction ends and linear elasticities, by the owner's rule
"ends, not ranges" where a result rests on the unfitted law. A range is honest only when the spread
of the inputs is known, which is after calibration over several coils. Then it is small: the
elasticities exist (`setup_targets.py:420`). Before, do not build.

### 3.9 Coil heat-up in the annealing furnace (rank 9)

The coil cooling calculation (`wound_roll.py:523`, `:587`, `:639`) run with a furnace temperature
gives the time for the coldest lap to reach temperature `[derived]`. That is the only part of
annealing with equations in the tool. Oil removal has no published model: sources give that the gap
between laps is below 1 µm and the oil must travel up to the half width [SS-S65 VP], that rolling
oil starts to evaporate at 60 °C, loses 97.5 % of its mass by 154 °C and decomposes by oxidation
above 175 °C [WE-ZHO01 AB], residual oil of about 10 mg/m² before and about 1 mg/m² after annealing
with more hydrocarbon at the coil centre [SS-S74 EX here], and staged cycles in patents [WE-CN197
EX]. Small; of limited use without furnace records.

### 3.10 Roll roughness, oil choice and roll life as trends (rank 10)

No quantitative roll wear data for aluminium foil were found in the roll-grinding research (RG) or
here. What exists: a fitted roughness decay for a steel temper-mill roll, `Ra = Ra0 (1/3 + 2/3
exp(-0.00802 P L))` with P in kN/mm and L in km as I read a garbled print, checked by its authors on
11 rolls within about 13 % [WE-ZHQ19 EX; steel, not aluminium]; remaining-life estimates learned
from 726 roll campaigns of a steel mill [WE-RUL EX; data not public]; and one foil plant's
observations: a polished roll loses 30 % of reachable speed in 8 to 12 h (steel roll) or 10 % in
36 h (chromed), 36 roll changes of which 90 % unplanned, passes per roll change from 11 to 28 after
better filtration [PK-S16 FT]. Roughness and oil temperature already act in the sensitivity run
through the oil film, at two friction ends (L-SET-11). **Verdict:** no wear model. After rank 1,
plot the fitted friction and the reached speed against metres rolled since the roll change; that
trend is the plant's own roll-life curve and costs almost nothing.

### 3.11 and 3.12 Already identified

The hand-over of profile and flatness between passes (P4R Part 7 rank 6; SPEC27 leaves it to its own
brief) and threading, tail-out and the gauge loop in time (new solver; P4R Part 7 rank 8;
`transitions-models-and-open-data.md`) are listed for completeness and not planned here.

---

## Part 4. Mill set-up beyond the recipe: the brief's items

| Item | Can it be simulated? | With what | Verdict |
|---|---|---|---|
| Coolant and spray pattern for flatness and thermal crown | steady levels per zone: yes, today's modules. A pattern through the ramp: no published model proposes one | `flatness_control`, `roll_thermal`, `spray_rows` | rank 3, steady only |
| Ground camber and roll change planning | yes: loop over camber, cold and hot roll | `band_roll_stack.py:790`, `coil_crown.py:577` | rank 3 |
| Bending and tilt presets | bending for flat: yes, and it is the firm part (two levels agree). Tilt: the range row exists (`mill_limits.py:715`); a tilt preset needs the off-centre and wedge inputs | same | rank 3; tilt only as a range check |
| Work-roll roughness and oil choice | direction only: both act through the oil film at two friction ends; no aluminium law in kerosene is fitted (AS report) | `setup_sensitivity` | rank 10, after rank 1 |
| Doubling passes | as one strip of twice the gauge | `foil_bite.py:591` | rank 7, after rank 1 |
| Second stand or route across two mills | a mill record per pass | `mill_limits` | rank 6 |
| Set-up after a roll change or a cold start | yes: `roll_start = 'cold'` exists per coil; the carry-over between coils is missing | `coil_crown.py:577` | rank 3 |
| Head gauge at thread speed, tail pinching | not without plant data or a new solver | SPEC27 out of scope | rank 12 |

---

## Part 5. Defects, class by class

"Tool today" is the treatment in the reject register for the classes it has `[by run]`. "Model" means
equations complete enough to code with inputs a mill can supply; "rule" means causes, remedies or a
limit; "nothing" means neither was found.

| Defect | Published | Inputs it would need | Open data to check | Tool today | What could be added |
|---|---|---|---|---|---|
| Off-gauge | model | mill stiffness, friction slope, gauge loop | steel speed table TR-BOE20; one logged pass [TM-LC20 VP] | computed: gauge budget, shift at speed change, tail estimate | calibration (rank 1); time response is rank 12 |
| Off-flatness | model | roll data, cambers, bending, sprays | none for foil | computed: bending for flat, I-units at two feedback levels, buckling | campaign plan (rank 3) |
| Chatter marks | model (linear) | stand mass and stiffness, friction slope | none | computed: critical speed per pass | nothing more; beyond linear is not worth it |
| Coil build-up: stresses, ridges, soft or tight coil | model | winding tension, stack stiffness, profile | film winding tests [SS-S44 to S47] | computed: stresses by lap, critical ridge height, coil temperature | - |
| Telescoping, layer slip | model for the capacity (slip criterion); nothing for the axial force | layer friction with oil, stack stiffness, reel torque | film [SS-S49 EX]; a steel coil slump proposal, not validated [WE-MISG09 EX] | no model | rank 4 |
| Wrinkles, creases, troughs | model for troughs in a span; rule for threading wrinkles | span lengths, roller misalignment | web-handling tests (SS ids) | troughs computed for the case pass; threading wrinkle: no model | threading waits for rank 12 |
| Strip-edge tension, edge waves | model | as flatness | none | computed for the case pass | - |
| Edge cracks | finite-element damage models only | damage constants per alloy, edge condition after trimming | lab rolling in the papers, not tabulated in the parts read | none (edge tension only) | a rule row: cumulative reduction since trim or anneal. See note 1 |
| Strip breaks | nothing predictive from physics; learned predictors on private plant data | defect size, toughness of hard foil, tension | none | reel tension rows; threading break: no model | break indicators (rank 4). See note 2 |
| Pinholes | rule; one fitted curve for one alloy | particle sizes, filtration grade, cumulative reduction, roll roughness | the paper's own six points | limit at final gauge only | rule rows (rank 4). See note 3 |
| Slivers, inclusion holes, roll holes | rule (metal cleanliness, particle size against gauge) | melt and cast data | none | no model | one rule row: particle size against gauge [WE-PAK19 AB; TM-LB16 AB]; otherwise outside rolling |
| Herringbone | rule | oil viscosity, reduction, incoming roughness | one lab series to onset [AS-SZU20 FT] | reduction thresholds per pass | direction rows (rank 4). See note 4 |
| Oil stains, residual oil, wettability | rule | oil analysis, anneal cycle, coil tightness | none | no model; published limits in the catalogue | rule rows; coil heat-up (rank 9). See note 5 |
| Surface streaks, gloss stripes, roll pick-up, rolled-in fines | nothing quantitative | - | none; no image set for aluminium strip (gap study section 10) | no model | nothing |
| Roll marks, bright spots of doubling | rule (roll-borne marks: spacing) | roll diameters | none | mark spacing in the cause shortlist; class: no model | nothing more |
| Doubling defects: creases, unequal sheets, matt surface faults | rule; finite elements for the matt surface | interface oil, sheet gauges | one plant's remark [PK-S16 FT] | no model | rule rows with rank 7 |
| Heat stripes, fire, softening in the coil | model or rule limit | sprays, oil flash point, coil temperature | none | computed | - |
| Skidding | model (forward slip near zero) | friction, tensions | none | computed per pass | - |
| Tension lines, splices, side camber, slit edge | nothing found, or outside the mill | - | - | no model or outside | nothing |

**Note 1, edge cracks.** All sources are finite-element studies with a damage law
(Gurson-Tvergaard-Needleman or Cockcroft-Latham): aluminium alloys in three dimensions against two
[WE-GHO04 AB]; silicon steel [WE-SUN14 AB; WE-YAN15 AB]; 4004 aluminium, cracks easy above 50 %
cumulative reduction and 10 % per pass better than 15 % [WE-ZHA14 AB]. They agree that cracks grow
with reduction and tension and with a smaller roll. On friction two abstracts of the same group
disagree in sign (grows with lower friction in WE-SUN14, with higher friction in WE-YAN15). Coding
this needs a three-dimensional solver and damage constants no foil plant has. Not recommended.

**Note 2, strip breaks.** Published predictors are learned from private logs: 1 010 good and 149
broken passes of a steel reversing mill sampled at 100 Hz, the label being the measured slip, which
is a consequence of the break [WE-CHE19 EX]; a recurrent network on the same kind of data [WE-CHE20
AB]. A finite-element study compares six fracture criteria for a steel tandem mill [WE-FRA21 AB].
For foil, one plant thesis reports breaks halved by finer oil filtration and breaks not rising with
speed [PK-S16 FT]; overload cracks and particles are named as origins [BT-S40 EX]. The fracture of
foil itself has been measured only on annealed 6 to 9 µm foil, on panels 95 mm wide with a centre
crack: toughness `K_c = 6.1 MPa m^0.5`, far below plate; breaking stress about 60 MPa without a
crack, 46.5 MPa with the shortest crack and 17.0 MPa with the longest (2.5 and 25 mm, which I read
as the half length because the crack formula with the panel width then gives 17.9 MPa at the long
end `[computed]`); the simple crack formula overstates the strength for short cracks (68.8 against
46.5 MPa `[computed]`) and the authors use a strip-yield model there [WE-KAO EX]. Taken at face
value the formula puts the hole or edge crack that runs at 35, 45 and 59 MPa of tension, the range
of the plant thesis, at 19, 12 and 7 mm long `[computed]`, and the measured short-crack point says
shorter than that. So what breaks a strip at these tensions is a flaw of millimetres, not a pinhole
of tens of micrometres `[derived]`; but this is annealed foil, no toughness of hard rolled foil was
found, and the local tension at the edge or in a ramp is not the mean. Hence indicators, not a
prediction.

**Note 3, pinholes.** One open paper follows particles through the route for one pouch-foil alloy at
40 µm: the gap around a particle opens above 38 % cumulative reduction, is largest near 50 % and
heals by 83 %; a quadratic in the reduction is fitted to the void area, and its own six predictions
deviate by -34 to +39 %; two-stage filtration took pinholes from 70 to below 18 per 10^4 m² [TM-LB15
EX here]. Other statements: pinhole area rises with speed [PQF-SHEN18 AB]; oil particles above
10 µm are the main cause in the thinnest foil [WE-LI10 AB]; particles above 2 µm make pinholes at
14 µm [WE-PAK19 AB]; the matt-side trough meeting a bright-side oil pit, with smoother rolls before
doubling as the remedy [WE-ZUO08 AB]; deep-bed filtration from 170 to 50-60 per m² at 6.5 µm [PK-S16
FT]. Allowances by gauge are in P4-MUR06 and PQF-TZZB1203. None gives a count from mill settings. A
pinhole-count predictor would be invented, and is not recommended; the rule rows are.

**Note 4, herringbone.** A lab series rolls aluminium to the onset and finds friction rising above
about 30 % reduction and the line spacing equal to the projected arc of contact [AS-SZU20 FT, citing
another paper for the spacing]. A producer's technical note lists the conditions (high gloss, very
high reduction, cold season, unstable roll coating) and the remedies (thinner oil by temperature,
lower load, rougher incoming strip, more unwind tension, lower reduction, more additive), with the
trade against oil pits and gloss [WE-HB12 VP]. A patent attributes it to stick-slip between a thick
film and boundary contact [WE-US119 EX]. One paper is titled as an analysis of the mechanism
[WE-KOM96 CIT, not read]. No onset criterion in mill variables was read.

**Note 5, oil stains.** One paper predicts staining of cold-rolled sheet from the gum content of the
oil found by steam stripping, with a critical 0.4 to 0.7 % depending on the mill [WE-OGU87 EX]:
a laboratory test on the oil, not a simulation. Wettability classes A to D at 72, 47, 38.5 and
33 mN/m and the trade between full wettability and sticking are in SS-S74 [EX here]; adhesion
against roughness and residual oil in P4-US974 [EX].

---

## Part 6. Optimisation of the present mill settings

### 6.1 How published optimisers pose it

| Source | Mill | Variables | Objective | Constraints | Method | Result claimed |
|---|---|---|---|---|---|---|
| P4-ABB09 FT | cold mills, level 2 | pass count and reductions; speed | least time, or equal load, constant reduction, falling specific force, equal power | speed = least of drive power, drive speed, strip temperature, quality limit | envelope of feasible reductions; sensitivities by finite differences | none in numbers |
| P4-MUR04 EX | tandem cold mill, steel | reductions and tensions | productivity and off-gauge, staying near the existing schedule | force, power, slip | sequential quadratic programming; models multiplied by measured over calculated | 3 % less off-gauge length, 0.4 % productivity |
| WE-YAN22 EX | single-stand reversing cold mill, six-high, steel | reductions, tensions, speeds | least energy `min ΣP_i`; equal power margin `S_i = (P_r - P_i)/P_r`; flatness `Σ(F_i - Fo_i)²` | reduction, gauge, speed, tension, force, power, torque | a swarm method over several objectives | 4.6 % more output at about the same energy, in the model |
| WE-WAN-N AB | tandem cold mill | reductions, tensions | power balance, flatness, slip prevention, weighted differently in four stages of the roll campaign | as above | a genetic method over several objectives | - |
| P4-WAN10 AB | aluminium non-reversing cold mill | reductions | energy | - | dynamic programming | - |
| P4-WAN00 EX; P4-CHE14 AB; WE-CHE14 AB; WE-WAN20 AB | tandem cold mills | reductions, tensions | cost functions of power, tension, flatness | as above | genetic and related methods | - |
| WE-PER20 AB | reversing mill, steel | decoiler tension | energy | - | model study | 108.5 to 92.5 kWh/t |
| P4-SMS98 EX; P4-SUL86 EX | foil mills | tension and speed (the gap no longer answers) | gauge | - | control practice | - |

What they share: the variables are the reductions, the tensions and the speed; the constraints are
the mill's limits; the objective is time or balance of load; the model is first corrected with
measured values; and the plant's own schedule is the starting point. Roll campaign scheduling (the
order of coils between roll changes, wide to narrow, with penalties for jumps in width and gauge) is
a separate, well-studied problem of production planning [WE-ZHA08 EX; WE-YAH25 EX] and belongs to a
planning system, not to this tool.

### 6.2 What the tool could propose, and what each rests on

| Proposal | Done with | New physics | Rests on |
|---|---|---|---|
| Speed up to the nearest limit, per pass, naming the limit | root search on the margins of `mill_limits` and the reject table | none | the placeholder: shown at both friction ends |
| Tensions that lower the force or delay roll kiss, inside the reel budget | `setup_sensitivity` windows, `reel_budget` | none | friction level |
| A better split of the reduction between the present passes (same pass count) | SPEC27's search started from the plant's schedule | none | friction level; overlaps the recipe, so build it on the recipe's search, not beside it |
| Fewer passes | this is the recipe (SPEC27) | - | pass count went 3, 4 or none over friction 0.02 to 0.05 (P4R finding 2) |
| Bending set-point and steady coolant levels for a flat strip | `band_roll_stack.py:790`, `flatness_control` | none | spray inputs; the two feedback levels agree on bending |
| Balancing the margins: raise the smallest margin of the route | search with the smallest margin as objective | none | each margin's own model |
| Energy per tonne | report (rank 5) | none | friction level; small prize |
| Roll change interval | not as an optimisation: no wear model (3.10) | - | plant logs |

### 6.3 Optimise inside the model, or calibrate first

- **Inside the model** (possible now): the answer is an ordering. Which limit binds on which pass;
  which setting relieves it and which other margin it eats; whether two passes are unevenly loaded.
  This is valid as long as the signs of the model's sensitivities are right, and it is what a mill
  person can check against experience in a minute. It needs no plant data beyond the set-up.
- **Calibrate, then optimise** (after rank 1): the answer may carry sizes, in m/min and minutes per
  coil, for that mill, oil and roll condition, with the date of the calibration. This is the
  published way.
- **What must not be claimed without plant data:** a percentage of output or energy gained; a
  number of rejects, breaks or pinholes avoided; an "optimal" set-up; any speed above the speed the
  plant has run, as safe; and any gain smaller than the model's own known errors (the foil roll gap
  gives 0.42 of the one reference load, L-BITE-02; force between 0.8 and 5.7 kN/mm over the
  plausible friction range on a thin pass, 3.7). The published gains of calibrated optimisers are of
  the order of one per cent.

---

## Part 7. What is not worth simulating, and why

| Not to build | Why |
|---|---|
| Damage model for edge cracks | needs a three-dimensional finite-element solver and damage constants per alloy; sources disagree on the sign of the friction effect (Part 5 note 1) |
| Pinhole count from mill settings | no source gives one; the one fitted curve is for one alloy and misses its own points by a third; the levers are filtration and metal cleanliness |
| Learned break predictor, defect image classifier | need thousands of labelled plant records; none are open for aluminium (gap study section 10), and the published ones are on private steel data |
| Roll wear model for foil | no aluminium foil data; the one printed law is for a steel temper mill; a trend of fitted friction does the job (3.10) |
| Oil removal kinetics in annealing | no model published; inputs (gap between laps, oil fractions) unknown to the plant |
| Slitting burr and edge quality | published work is for sheet of 0.2 mm and above (critical clearance about 0.05 to 0.06 mm for 0.20 to 0.28 mm hard aluminium [WE-LU07 EX]; 1.5 mm sheet [WE-BOH20 EX]); nothing at foil gauge |
| Separating | nothing found |
| Tandem mill | the lead plant is single stand; a route across two mills is a mill record per pass (3.6) |
| Chatter beyond the linear critical speed | needs the stand's measured dynamics; the linear screen already ranks the passes |
| Three-dimensional finite elements of the roll gap | the standard-library tool cannot carry it and no question above needs it |
| Roll campaign scheduling (order of coils) | a production planning problem with its own systems (6.1) |
| An energy optimiser | the deformation work is about 6 % of the sector's energy per tonne (3.5) |
| Streaks, gloss, pick-up | nothing quantitative published (gap study section 10) |

---

## Part 8. Order of building after the recipe, and questions for the owner

**First: replay and calibration (3.1).** It is the gate for speed statements, for the doubled pass,
for sizes in the optimisation and for ranges. It needs one thing from the plant: a coil log.

**Second: "improve this set-up" (3.2)**, starting with the small step "speed to the nearest limit
and its name" and "the smallest margin of the route and what moves it", on the recipe's search.

**Third: the roll and coolant plan (3.3).**

Alongside, as small items in any order: the layer-slip check and the rule rows (3.4), the energy
and output table (3.5), a mill record per pass (3.6).

If no coil log can be had, the order changes: third becomes first, because it does not rest on the
placeholder, and second stays at ordering only.

**Questions for the owner.**

1. Can one coil's log be exported per pass, and what is in it: strip speed and roll speed, roll
   force, screw or cylinder position, both tensions, entry and exit gauge, bending, motor current,
   coolant zone states, oil temperature? At what sampling?
2. Does the mill measure strip speed separately from roll speed (a deflector roll encoder or a
   laser gauge)? With it, friction and flow stress can be told apart; without it they cannot.
3. What does "optimise" mean for the plant first: more tonnes per hour, fewer rejects, fewer
   breaks, or less energy? The search needs one of them as its aim.
4. Which rejects cost most by tonnage, and is there a break log (pass, place in the coil, speed)?
5. Is the final pass doubled on this mill, for which products, and is its roll force logged?
6. Does the route run on one mill or two?
7. Roll shop: the cambers ground per pass, the roughness, metres or coils between changes, and the
   reason for each change.
8. Can the operator set coolant levels per zone for a pass, or does only the flatness loop move
   them? Is there a roll temperature scan after a stop?
9. Oil: filtration grade, viscosity, additive level. Would rule rows of the kind "published plants
   report this with that filtration" be useful or noise?
10. Are annealing and slitting inside what the plant wants from the tool, or is the rolling mill
    the boundary?
11. Would operators use a "what if" on a recorded coil (change one setting, see the margins move)?
    Vendors sell this as training [WE-ABBSIM VP; WE-KLI16 EX]; the replay would give it almost free.

---

## Part 9. Where this reading contradicts or qualifies the repository's documents

| Where | What it says | What I found |
|---|---|---|
| `docs/capabilities.md` line 18 | "No predictive roll stack/bending, latent-flatness/buckling or wave amplitude" | `physicroll/roll_stack.py`, `band_roll_stack.py`, `strip_buckling.py` exist and are used by the set-up check |
| `docs/capabilities.md` line 23 | band row: four synthetic demos, no closed-gap (roll-kissing) model, one assumed buckle mode; no mention of the set-up check, the along-coil view, mill limits | ten `scenarios/band_diagnosis_*.json` files; roll-kiss onset in `band_roll_stack.py:856`; `setup_check.py`, `coil_*.py`, `mill_limits.py` exist |
| `docs/capabilities.md` lines 27-28 | "roll-stack shape and material development ... remain scoped future modules" | the roll stack is built (gap study section 11 says so too); the file names none of `setup_check`, `coil_course`, `mill_limits`, `band_roll_stack`, `strip_buckling` |
| `docs/limitations.md` lines 795-796 | "still open after Phases 0, 1, 2 and 3a (the last built phase ...)" | the gap study section 11 carries built rows for Phase 4a and 4b and SPEC24 to 26 |
| `docs/research/band-screening-2026-11/README.md` line 6 | "fifteen in all" | the table listed nineteen reports before this one (corrected to twenty with this report) |
| `phase4-repo-and-framing.md` finding 10 and Part 6.4 | 38 reject classes, 9 with a margin every pass, 17 on the case pass, 11 with nothing | superseded by `reject_register.py`: over the 27 products 23 class ids occur as "no model" and 8 as "outside" at least once; for collector foil 6 and 1 of 31 rows `[by run]`. The report is a kept research note, so this is a caution for readers, not an error to fix there |
| Literature, not the repository | - | the two abstracts WE-SUN14 and WE-YAN15 disagree on the sign of the friction effect on edge cracks |

One qualification of an earlier report: `gap-thermal-material-dynamics.md` lists TM-LA10 as abstract
only and line 341 says its test design and the 20 s were not read. The Japanese full text was
reachable in this session and the numbers quoted in 3.3 are from it (extract level; I did not read
every section).

---

## Part 10. Looked for and not found

Search was by technical topic only; no plant, company, person or project name was used.

- A model that predicts **pinhole count** or **strip break rate** of aluminium foil from mill
  settings. Terms: pinhole formation mechanism aluminium foil rolling model; strip breakage
  prediction cold rolling; foil fracture toughness thin aluminium foil.
- **Toughness of hard (as-rolled) aluminium foil.** Only annealed foil [WE-KAO EX].
- A **roll-gap model of a doubled pass** (two sheets with an oiled interface). Terms: pack rolling
  aluminium foil model force; doubling pass foil rolling friction interface. Confirms the earlier
  "not found" of the gap study.
- **Roll wear or roughness decay for aluminium foil work rolls** in numbers. Terms: work roll
  roughness decay cold rolling model; roll wear prediction cold rolling.
- **Friction between oily foil laps** and the **radial stiffness of an aluminium foil stack**, for
  the layer-slip check.
- A **model of oil removal** from a coil during annealing. Terms: aluminium foil annealing rolling
  oil removal coil model; oil stain prediction cold rolled aluminium.
- A **coolant pattern set-up through a ramp** (as against steady zone levels).
- An **onset criterion for herringbone** in mill variables.
- An **open time series of an aluminium cold or foil mill**; an optimiser paper with its data.
- **Slitting or separating of foil** below 0.1 mm in numbers.
- Whether any source states the **"one strip of twice the gauge"** assumption for a doubled pass.

Not read although found: WE-KOM96 (herringbone mechanism), WE-STR17 (wear in cold rolling), WE-MAT91
(pinhole mechanism, Japanese) by title only; the papers behind the abstracts tagged AB.

---

## Sources

### Existing ids used (not searched again; tag is the level read in the report that owns the id unless "here")

P4-ABB09 FT, P4-MUR04 EX, P4-MUR06 EX, P4-WAN00 EX, P4-WAN10 AB, P4-CHE14 AB, P4-SMS98 EX, P4-SUL86
EX, P4-US974 EX (`phase4-literature.md`); PK-S2, PK-S16 FT (`products-packaging-foil.md`,
`phase4-literature.md`); PQF-TZZB1203 FT, PQF-SHEN18 AB, PQF-CN101 EX, PQF-CN102 EX
(`product-requirements-foil.md`); TM-LA36 FT, TM-LA10 (AB there, **EX here**:
https://doi.org/10.9746/sicetr.48.193), TM-LB15 (EX there and **EX here**, read further:
https://www.mdpi.com/2079-6412/15/4/472), TM-LB16 AB, TM-LC20 VP
(`gap-thermal-material-dynamics.md`); TR-BOE20 FT, TR-KUC FT, TR-SPT15 FT, TR-COL89 EX
(`transitions-models-and-open-data.md`); SS-S44 to S47, SS-S49 EX, SS-S65 VP, SS-S74 (EX there and
**EX here**: https://www.tappi.org/content/enewsletters/eplace/2004/10-1schub1.pdf)
(`gap-shape-stack-winding.md`); BT-S28 EX, BT-S29, BT-S40 EX (`gap-bite-tribology.md`); AS-SZU20 FT
(`aluminium-friction-speed-data.md`); RG (`roll-grinding.md`); D1 (`gap-open-data-codes.md`); P4R =
`phase4-repo-and-framing.md`; limitation rows `L-...` = `docs/limitations.md`.

### New sources (`WE-`)

| id | Citation | URL | Read |
|---|---|---|---|
| WE-CHE19 | Chen Z., Liu Y., Valera-Medina A., Robinson F., "Strip snap analytics in cold rolling process using machine learning" (conference paper, about 2019) | https://orca.cardiff.ac.uk/id/eprint/124101/ | EX (long extract) |
| WE-CHE20 | Chen Z. et al. (2020) "Multi-faceted modelling for strip breakage in cold rolling using machine learning", Int. J. Prod. Res. 59(21) | https://www.tandfonline.com/doi/abs/10.1080/00207543.2020.1812753 | AB |
| WE-FRA21 | "A comparative study of six fracture loci for DIN1623 St12 steel to predict strip tearing in a tandem cold rolling mill", Arch. Appl. Mech. 91 (2021); authors not noted | https://link.springer.com/article/10.1007/s00419-020-01859-0 | AB |
| WE-GHO04 | Ghosh S., Li M., Gardiner D. (2004) "A computational and experimental study of cold rolling of aluminum alloys with edge cracking", J. Manuf. Sci. Eng. 126 | https://doi.org/10.1115/1.1645877 | AB |
| WE-SUN14 | Sun Q., Chen J., Pan H. (2014) "Prediction of edge crack in cold rolling of silicon steel strip based on an extended Gurson-Tvergaard-Needleman damage model", J. Manuf. Sci. Eng. | https://doi.org/10.1115/1.4028827 | AB |
| WE-YAN15 | Yan Y., Sun Q., Chen J., Pan H. (2015) "Effect of processing parameters on edge cracking in cold rolling", Mater. Manuf. Processes 30(10) | https://www.tandfonline.com/doi/full/10.1080/10426914.2013.811746 | AB |
| WE-ZHA14 | "Application of GTN-micromechanical damage model in analysis of rolling edge crack defects" (2014; 4004 aluminium; author as indexed: Zhao) | https://en.cnki.com.cn/Article_en/CJFDTOTAL-HLGX201404010.htm | AB |
| WE-PAK19 | Pakzamani et al. (2019) "The impact of intermetallic FeSi and eutectic Al-Si composition on pinhole defect emergence in aluminium ..." (8011 foil; conference paper index page) | https://civilica.com/doc/897784/ | AB |
| WE-LI10 | Li Z.Y. (2010) master's thesis on rolling process parameters, structure and defects of double-zero aluminium foil (abstract on a thesis listing site) | https://www.globethesis.com/?t=2191330332978297 | AB |
| WE-ZUO08 | Zuo (2008) "Analysis of pinhole defect formation mechanism in aluminium foil" | https://exa.ai/library/publication/k958djx5md2 (index record) | AB |
| WE-MAT91 | Matsui (1991) "Mechanism of pinhole formation in aluminium foil rolling", a producer's technical review (in Japanese) | https://jglobal.jst.go.jp/en/detail?JGLOBAL_ID=200902076858248378 | CIT (title) |
| WE-KAO | Kao-Walter S., Ståhle P., "Fracture behaviour of thin Al-foil in SEM" and "On the fracture of thin laminates" (Blekinge Institute of Technology) | https://www.diva-portal.org/smash/get/diva2:838464/FULLTEXT01.pdf ; https://www.diva-portal.org/smash/get/diva2:837812/FULLTEXT01.pdf | EX |
| WE-MOL15 | Mollamahmutoglu C., Bulut O., Adari S., Good J.K. (2015) "Coupling of winding models and roll quality instruments", Int. Conf. on Web Handling | https://hdl.handle.net/11244/322034 | EX |
| WE-WEN22 | Wen A., Pellegrino S. (2022) "Launch vibration of pre-tensioned coiled structures", AIAA SciTech | https://www.its.caltech.edu/~sslab/PUBLICATIONS/2022%20Wen-Pellegrino%20Scitech.pdf | EX |
| WE-MISG09 | "Analysis of coil slumping", Mathematics-in-Industry Study Group 2009 report | https://miis.maths.ox.ac.uk/275/1/bluescope2misg2009.pdf | EX |
| WE-ZHO01 | Zhou (2001) "Application of TG-DTA thermal analysis on annealing process of aluminium foil", Light Alloy Fabrication Technology | https://en.cnki.com.cn/Article_en/CJFDTOTAL-QHJJ200108005.htm | AB |
| WE-CN197 | CN110195197B "Annealing and oil removing method for aluminum coil" (patent) | https://patents.google.com/patent/CN110195197B/en | EX |
| WE-OGU87 | Ogura (1987) "Prediction of oil staining for cold rolled aluminum sheets", J. Japan Inst. Light Metals 37:608 | https://doi.org/10.2464/jilm.37.608 | EX |
| WE-ZHQ19 | Zhang Qingshu (2019) "Study on attenuation of working roller's roughness ...", Metallurgical Engineering 6(3):141-147 | https://pdf.hanspub.org/meng20190300000_57435107.pdf | EX (formula as printed is partly garbled) |
| WE-BEL08 | Belfiore et al. (2008) "Models for predicting roll roughness progressive loss in cold rolling" | https://hdl.handle.net/11573/211482 | AB |
| WE-STR17 | Strasser et al. (2017) "A novel model-based approach for the prediction of wear in cold rolling", Wear | https://doi.org/10.1016/j.wear.2016.12.056 | CIT (title) |
| WE-RUL | "Data modelling and remaining useful life estimation of rolls in a steel making cold rolling process" (Swansea University repository) | https://cronfa.swan.ac.uk/Record/cronfa61602 | EX |
| WE-YAN22 | Yang, Liu, Zhang, Huang, Zheng (2022) "Optimization of rolling schedule for single-stand reversible cold rolling mill based on multiobjective artificial fish swarm algorithm", Wireless Commun. Mobile Comput., art. 9167017 | https://doi.org/10.1155/2022/9167017 | EX (long extract; open access) |
| WE-WAN-N | "Multi-objective optimization of rolling schedule for tandem cold strip rolling based on NSGA-II" (authors as indexed: Wang et al.; J. Manuf. Processes) | https://www.zhangqiaokeyan.com/academic-journal-foreign_journal-manufacturing-processes_thesis/0204119742521.html | AB |
| WE-CHE14 | Chen et al. (2014) "Multi-objective optimization of rolling schedule based on cost function for tandem cold mill", J. Cent. South Univ. | https://doi.org/10.1007/s11771-014-2117-y | AB |
| WE-WAN20 | Wang Y. et al. (2020) "Multi-objective optimization of rolling schedule for five-stand tandem cold mill", IEEE Access | https://doi.org/10.1109/access.2020.2990904 | AB |
| WE-PER20 | Perunov et al. (2020) "The power consumption optimization for thin-sheet rolling on a reversing mill", Steel in Translation | https://doi.org/10.3103/s0967091220120116 | AB |
| WE-ZHA08 | Zhao et al. (2008) "Models and algorithms of production scheduling in tandem cold rolling", Acta Automatica Sinica | https://www.aas.net.cn/fileZDHXB/journal/article/zdhxb/2008/5/PDF/080509.pdf | EX |
| WE-YAH25 | Yang H. et al. (2025) "A multi-granularity random mutation genetic algorithm for steel cold rolling scheduling optimization", Processes 13:3311 | https://doi.org/10.3390/pr13103311 | EX |
| WE-NEL14 | Nelson A., Malik A., Wendel J., Zipf M. (2014) "Probabilistic force prediction in cold sheet rolling by Bayesian inference", J. Manuf. Sci. Eng. 136(4):041006 | https://asmedigitalcollection.asme.org/manufacturingscience/article-abstract/136/4/041006/375807/ | AB |
| WE-WAN07 | Wang, Jiang, Tieu et al. (2007) "A method to improve model calculation accuracy of process control in tandem cold mills", ICIEA | https://doi.org/10.1109/iciea.2007.4318919 | AB |
| WE-BYO08 | Byon S.M., Kim S.I., Lee Y. (2008) "A numerical approach to determine flow stress-strain curve of strip and friction coefficient in actual cold rolling mill", J. Mater. Process. Technol. | https://doi.org/10.1016/j.jmatprotec.2007.11.188 | AB |
| WE-WEH20 | Wehr et al. (2020) "Online model adaptation in cold rolling for improvement of thickness precision", IFAC-PapersOnLine | https://doi.org/10.1016/j.ifacol.2020.12.2776 | AB |
| WE-EP077 | European patent 0077348 "Working strip material" (zone spray allocation by least squares on influence functions) | https://data.epo.org/publication-server/rest/v1.2/patents/EP0077348NWB1/document.html | EX |
| WE-ABBSIM | "Rolling mill simulator" (a supplier's review article) | https://library.e.abb.com/public/0ea6d06526ab010ec1257288004f8b82/75-78%20SRAS21_72dpi.pdf | VP |
| WE-KLI16 | Klinkov, Feist (2016) "The virtual rolling mill - enhancing product development and commissioning", Mater. Sci. Forum 854:231 (authors from a supplier) | https://doi.org/10.4028/www.scientific.net/msf.854.231 | EX |
| WE-JIA16 | Jiao et al. (2016) "Simulation method of rolling mill process control system with actual information" | https://doi.org/10.2991/icmia-16.2016.94 | EX |
| WE-LU07 | Lu, Ma, Li, Becker (2007) "Shear slitting of aluminum webs using block knives", Int. Conf. on Web Handling | https://hdl.handle.net/11244/321918 | EX |
| WE-BOH20 | Bohdal et al. (2020) "Modeling and experimental analysis of shear-slitting of AA6111-T4 aluminum alloy sheet", Materials | https://pmc.ncbi.nlm.nih.gov/articles/PMC7412372/ | EX |
| WE-DOE07 | Choate W.T., Green J.A.S. (2007) "U.S. energy requirements for aluminum production", US Department of Energy | https://www1.eere.energy.gov/manufacturing/resources/aluminum/pdfs/al_theoretical.pdf | EX |
| WE-AGG26 | Aggül, Arik (2026) "Explainable energy and carbon intensity assessment for aluminum cold rolling via ensemble models" | https://doi.org/10.1007/s42452-026-09036-8 | AB |
| WE-HB12 | A producer's technical report (2012, in Japanese) on suppressing herringbone in foil rolling | https://www.toyal.co.jp/assets/rd/tech_report/pdf/haku_material/tr_hkm2012_020-ja.pdf | VP |
| WE-US119 | US 5,508,119 "Enhanced work roll surface texture for cold and hot rolling of aluminum and its alloys" (patent) | https://patents.google.com/patent/US5508119A/en | EX |
| WE-KOM96 | Komori (1996) "Analysis of herring-bone mechanism in sheet rolling", J. Mater. Process. Technol. 60:377 | https://www.sciencedirect.com/science/article/abs/pii/0924013696023576 | CIT (title) |

---

## Files

- `docs/dev/gap-implementation/prototypes/what-else-research/we_checks.py`: the check script (run
  from the repository root with `PYTHONPATH=. python3.12 ...`; read-only; under a second).
- `docs/dev/gap-implementation/prototypes/what-else-research/we_checks.out`: its output of
  2026-12-05: the doubled pass as one strip, the crack length against tension, the plastic work per
  tonne, the printed roughness decay, the output per hour.

Every `[computed]` number above is from that output, except the search count in Part 1
(5^5 x 4 x 0.06 s) which is arithmetic on SPEC27's timing. The register counts tagged `[by run]`
came from `reject_register.register(...)` called for each product of `band_products.product_ids()`.
