# Idealisations against real mills: where the tool assumes a regular, symmetric, new or steady machine

> Status of this note: research only. Nothing in the tool uses it yet; no engine code, test,
> stored result or app file was changed. Nothing here was measured on a mill. The tool is a
> screening model that has never been compared with a mill, so every size below is "in this
> model, for this example pass", not a forecast for a plant.

Date: 2026-12-07. Lead case: the single-stand four-high foil mill, from the roughing foil passes
to the finishing passes. The tandem mill is out of scope.

**The question** (the owner's): "What other aspects of a rolling mill which has not been covered
here ? For example, nozzles were originally equidistant , however actual nozzles are not in such
a way. Similarly what other aspects here of the machines and subsequently the equations using it
are taken as ideal. Could you check and see where this needs to be improved, changed to reflect
actual operations."

**How it was answered.** The engine was read part by part (rolls, stand, actuators, coolant,
incoming strip, reels, drives, measuring devices, control loops, the operation, the
surroundings). For each place where the code takes the machine as regular, symmetric, perfect,
new or steady, the note records what the code assumes, whether an input already exists, what
published sources say real mills do, how much it moves a result, and what kind of fix it needs.
Sizes come from 22 small engine runs with one input changed, from arithmetic on their results,
or from a published figure. Where none of these was cheap the size reads "not quantified".

**How to read the tags.**

| Tag | Meaning |
|---|---|
| FT | full text read |
| EX | an extract read (a long search extract, part of the text, or a table); numbers quoted are from the part read |
| AB | abstract or a search summary only; a number from it is marked as such |
| VP | vendor, producer or trade page |
| `[by run]` | read off a read-only run of the engine on 2026-12-07 (quick profile; script and output under "Files") |
| `[computed]` | arithmetic here on run results or on stated inputs (script and output under "Files") |
| `[derived]` | my own reasoning; no source read states it |
| `[assumed]` | a value I picked to make an example; no source |

**Words used.**

| Word | Meaning here |
|---|---|
| Idealisation | a place where the model takes the machine as regular, symmetric, perfect, new or steady |
| Fix class | "ask for it": the input exists, the app or the default is the gap. "Extend the model": an equation or a structure is missing. "Mark it": say so in the result and stop there. "Leave": too small to matter for foil |
| Fix size | small: days. Medium: a package of a week or two. Large: a phase |
| Mill modulus | the force needed to open the loaded roll gap by one unit of length (the stand as a spring) |
| Strip modulus | the same for the strip in the roll gap: how much the roll force rises per unit of gauge reduction |
| Kiss | the work rolls touching each other outside the strip width, usual at foil gauge |
| Half model, full-length model | the roll stack solved for one half of a symmetric barrel, or for the whole barrel |
| Feedback levels | the tool's two estimates of how the exit tension evens out a thickness error: "pointwise" and "kernel". Their flatness numbers lie about eight to ten times apart |
| Friction ends | the tool computes with friction held and with its own unfitted law of friction against speed: two "ends", neither a bound |
| I-unit | flatness: a length difference of 10 µm per metre between fibres of the strip |
| Gauge at a held screw | the thickness change when a disturbance comes and the screw (gap cylinder) position is not moved |
| Register | `docs/limitations.md`, the tool's list of known limitations (`L-...` ids) and open gaps |

Sources already in the project's lists keep their ids (`TR-`, `TM-`, `PK-`, `P4-`, `PT-`, `RG`,
`SN`, `SS-`, `SH-`, `TF-`); new ones carry `ID-`. Code statements carry `file:line` of the
working tree on 2026-12-07 (head 126db83). Web search was by technical topic only; no project,
plant, company or person name was used in a query.

**The example behind the numbers.** Unless stated, the sizes are for pass F2 of the along-coil
worked example (`scenarios/band_diagnosis_along_coil.json`, route cut to F1 and F2): 30 to 18 µm,
1.2 m wide, 10 m/s, work rolls 270 mm, backup rolls 750 mm. Base values `[by run]`: roll force
1843 kN; strip modulus 3.01e11 N/m against a mill modulus of 2.31e9 N/m (the strip is about
130 times stiffer than the stand); work-roll kiss 511 kN, 21.7 % of the screw load; bending for a
flat strip 303 kN per chock; strip leaves at 339.2 K; thickness budget 5.0 % of gauge with the
gap open and 2.8 % with the rolls touching. The diagnosis runs use the realistic-header example
(50 to 30 µm) and the chatter example (300 to 210 µm).

---

## The findings that matter most

1. **The tool is already less ideal than its defaults.** Many of the inputs a real machine needs
   exist in the engine: mixed nozzle spacing, per-nozzle flow, spray rows, barrel-end loss and
   edge heaters, ground cambers, a measured roll profile, entry profile, wedge, tilt, off-centre
   strip, roller alignment, reel loss torque and inertia, reel run-out, a bearing oil film, a
   cold or a warm roll start, speed states along the coil (list in Part 2). For these the gap is
   that the default is the ideal machine (flat rolls, centred strip, one roll carrying the
   stripe) or that the app does not ask.
2. **42 idealisations were found. The register already lists 25, lists 4 in part, and does not
   list 13** (table in Part 4). The 13 are: one backup-roll diameter for the mark rules; uniform
   thermal growth of the rolls and stack at a held screw; a mill modulus that does not change
   with strip width or at low load; no friction or hysteresis in the stack; no work-roll offset
   or chock clearance; a roll gap alike top and bottom; a bending force that arrives as entered;
   equal pressure along a spray header; oil that does not age; a set-up table that does not read
   the full-length roll model; an exact strip width; tension made from torque without the rolls
   the strip has to turn; surroundings that play no part.
3. **The largest effects for a foil mill are not exotic.** They are the state of the rolls as
   they are today and the temperature of the coil as it arrives: ground camber (bending for a
   flat strip −37 %), backup-roll diameter after regrinding (+20 %), work-roll diameter (force
   −15 %), a coil that waited one hour in place of a cold one (leaves the pass 18 K hotter and
   crosses the published 353 K limit) `[by run]`, `[computed]`. All four have inputs or need a
   small extension. None needs new physics.
4. **For foil gauge the mill modulus hardly matters; for the screw and for chatter it does.**
   A stand 30 % softer changes the thickness budget by less than 1 % of itself, because the
   strip is 130 times stiffer than the stand. It changes the screw move for a held gauge by a
   factor of 1.43 and the critical chatter speed by −13 % `[by run]`. So the width-dependent,
   non-linear stretch curve that the control literature spends most effort on is a "leave" for
   foil gauge and an "ask" for chatter and for sheet-gauge passes.
5. **What moves foil gauge at a held screw is anything that moves the gap by a few µm or the
   force by a few per cent**: thermal growth of the rolls (0.4 % of gauge per 3 K on the work
   rolls), friction in the stack (0.3 to 2.2 % for 1 to 5 % of the force), tension errors (0.14
   to 0.29 % for 1 to 2 % of the exit tension) `[computed]`. None of the three is in the tool.
   Against a thickness tolerance of 3 % these are not small.
6. **Two things looked like plain defects, not idealisations** (Part 6): an app choice that
   leads to a case the engine refuses, and a set-up table that reports "no bending in the range
   gives a flat strip" for an off-centre strip although no search was made.
7. **More realism soon asks for inputs nobody has.** Chock friction, the stiffness of each
   side, the oil left on the strip under the gauge, the top-to-bottom friction difference and
   the flow of each nozzle are not measured in routine production. For these the honest fix is
   to mark the result or to take a size as a disturbance, not to model the mechanism (Part 5).

---

## Part 1. The ranked list for a foil mill

Ranked first by how much the idealisation moves a result of the tool, then by how cheaply it is
fixed. "Plant" says what a plant must supply and whether a process engineer can get it.

### 1. The coil arrives at one entered temperature, the same for every pass

- **Assumed.** One `tribology.strip_entry_temperature_k` for the case (`band_process.py:413`),
  used for every pass of the route (register `L-SET-05`). It reaches only the strip temperature,
  not the flow stress or the oil film (`L-SET-10`). The tool also computes how the wound coil
  cools (`width_model.coil_thermal`), but the next pass does not read it.
- **Input exists?** Yes, one value. The app asks for it. No per-pass value, no wait time.
- **Real mills.** A cold pass heats the strip to about 100 °C and coils are cooled for several
  hours between passes [ID-ACHB EX]. Pre-set models take the entry temperature as an input and
  lower the speed when the coiling temperature limit is reached [ID-ABBM EX].
- **Size.** The base case enters F2 at 313.2 K and leaves at 339.2 K. With the tool's own coil
  cooling estimate, an F1 coil rolled again after 1 h would enter at 331.1 K (+17.9 K) and leave
  at 357.1 K, above the 353.15 K "leaving the final pass" limit the tool carries [PT-T1, PT-T2];
  after 4 h it leaves at 351.2 K; after 24 h at 331.6 K `[computed]` (R0e; the cooling fractions
  of the F2 coil applied to the F1 coil, same coil size). A coil 20 K warmer moves the exit
  temperature by exactly 20 K and nothing else `[by run]` (R2): force, film and thickness rows
  do not move. Output moved: the fire and coil temperature row, which flips.
- **Fix.** Extend the model, small: a wait time per pass, and the entry temperature of pass n+1
  taken from the coil cooling of pass n that the tool already computes. Then ask for the wait.
- **Plant.** Wait time between passes and hall temperature. Easy: both are in the production
  log. A coil surface temperature at the unwind (hand pyrometer) checks the estimate.

### 2. The rolls are flat unless a camber is entered

- **Assumed.** `work_roll_ground_camber` and `backup_roll_ground_camber` are zero when not
  entered (`L-SHAPE-23`). When entered the shape is a parabola, an entered profile or the
  measured grinder trace (`band_roll_stack.py:70`, `:421`).
- **Input exists?** Yes, and the app asks; with "don't know" the tool takes the rolls as ground
  flat "and the result says so" (`band_plain.py:1595`).
- **Real mills.** Rolls of an aluminium cold mill are ground to a profile error of 6 µm or less
  [RG5 EX]. No camber value for foil work rolls was looked up here; the 20 µm of the run below
  is `[assumed]`.
- **Size** `[by run]` (R4). 20 µm of camber on the radius: kiss force −33 % (511 to 342 kN);
  bending for a flat strip −37 % (303 to 190 kN per chock; margin to the bending range 23.5 to
  52.1 %); flatness row −41 % (72 to 42 I-units pointwise, 560 to 328 kernel); thickness budget
  with the rolls touching +23 % (2.83 to 3.47 % of gauge).
- **Fix.** Ask for it: built. The idealisation is only the default. Because the default moves
  the bending and kiss rows this much, the set-up table could repeat the "rolls taken flat" mark
  on those rows (small).
- **Plant.** The grinding card of the roll set in the mill. Easy.

### 3. Roll diameters are the entered ones, once, and both backup rolls are the same

- **Assumed.** One `work_roll_radius_m` per pass (`band_diagnosis.py:355`) and one
  `backup_roll_diameter_m` (`band_diagnosis.py:367`), used for the roll gap, the stack and the
  spacing of roll marks. The mark rule has a 3 % tolerance (`band_diagnosis.py:2154`).
- **Input exists?** Yes for the diameters (the app asks; `mill_limits` holds the listed diameter
  ranges). No for a second backup-roll diameter.
- **Real mills.** Rolls are ground down through their life; a work-roll pair is matched to
  50 µm or better [RG5 EX], backup rolls are not a matched pair.
- **Size** `[by run]`. Work rolls 250 mm in place of 270 mm (R3): force −14.9 % (F1 −11.5 %),
  kiss −21 %, bending for a flat strip −12.6 %, thickness budget +3 % (gap open) and +6 % (rolls
  touching). Backup rolls 700 mm in place of 750 mm (R11): bending for a flat strip +19.7 %
  (303 to 363 kN per chock), which takes the margin to the bending range from 23.5 to 8.2 %; kiss
  +17 %. Marks from a 720 mm backup roll with 750 mm entered (R16): the pitch check says
  "contradicts" (mismatch 4.17 %) and the score of the backup-roll cause falls from 8 to 3; two
  backup rolls more than 3 % apart cannot both pass the rule `[computed]`.
- **Fix.** Ask for it (the app's question should say "diameter today", not the drawing value).
  Extend the model, small: a top and a bottom backup-roll diameter in the mark rules.
- **Plant.** Diameters from the roll shop record at each roll change. Easy.

### 4. Roll roughness and oil viscosity stay as entered through a campaign

- **Assumed.** One roll roughness and one viscosity (`band_diagnosis.py:369`); no wear model
  (`L-GRIND-05`, `L-FRIC-08`); with friction held they reach nothing (`L-SET-10`, `L-SET-11`).
- **Input exists?** Yes; the app asks for both.
- **Real mills.** The roll finish drifts over a campaign and chromed rolls hold it longer
  [PK-S16 FT]; roll wear changes the speed a foil pass can run through a campaign [ID-INN17
  VP]; the oil is held in a temperature window, 38 to 55 °C at one plant [PK-S16 FT], and by
  pass type at another [ID-TOM VP].
- **Size** `[by run]`. Roughness Rq 0.15 to 0.10 µm (R7): film ratio +11.8 %; at the unfitted
  friction-law end the force at 4 m/s (the slow end of the coil) rises from 5379 to 6112 kN
  (+14 %). Viscosity +20 % (R8): film ratio +20 %, the same force 6703 kN (+25 %). At the
  friction-held end nothing moves. Output moved: the speed states along the coil at one friction
  end, and the friction slope of the thickness budget (+6 % and +10 %).
- **Fix.** Ask for it per roll set and per oil sample; mark the speed states with the roughness
  and viscosity they used. Small. A wear law is not worth building: no data to fit it.
- **Plant.** Roughness after grinding and at roll change (roll shop, portable tester); oil
  viscosity from the routine oil analysis. Realistic.

### 5. The rolls and the stack do not grow as a whole

- **Assumed.** The roll temperature model gives a growth across the barrel; the stack reads its
  shape (the thermal camber) with the centre gauge held (`coil_crown.py:24`, `:71`). The mean
  growth is not put into the gauge at a held screw. The coolant temperature is the zero of
  growth (`roll_thermal.py:1273`). Backup rolls and housing have no temperature.
- **Input exists?** No.
- **Real mills.** Three thermal time constants act on a cold mill, and bending is used for the
  fast changes and coolant for the slow ones [ID-DAV75 AB]. Backup-roll eccentricity appears
  after stoppages from uneven cooling [TM-LC18 VP].
- **Size** `[computed]` (R0a, from the base run). Steady growth of both work rolls above coolant
  temperature, 2 × 10.35 µm: gauge −0.88 % with the gap open, −0.60 % with the rolls touching,
  screw load +48 kN. Work rolls 3 K warmer: 0.40 % and 0.27 %. Work and backup rolls 3 K warmer
  with the housing unchanged: 3.0 % and 2.1 %, +164 kN. Output moved: gauge along the coil at a
  held screw, and the screw load.
- **Fix.** Extend the model, small to medium: add the mean growth of the work rolls, which the
  thermal model already has, to the "screw held" reading of the speed states, in the same
  gaugemeter form the tool uses for the bearing oil film, `h = S + P/M − O` [TR-TIE16 EX eq. 3,
  register `L-COIL-RUN-04`], with the growth in place of `O` `[derived]`. Mark backup rolls and
  housing as not included.
- **Plant.** Nothing new for the work rolls. Backup-roll and housing temperatures are not
  measured in routine work; that part stays marked.

### 6. No friction in the stack and none in the bender

- **Assumed.** The stand is two linear springs (`chatter.py:20`, `:249`). The roll force and the
  bending force are the entered or computed ones; nothing is lost between cylinder and roll.
- **Input exists?** No.
- **Real mills.** Friction of chocks, jacks and cylinders is "often in the range of 1.0-5.0
  percent of the total force sensed" and its hysteresis depends on roll offset, tensions and
  liners [ID-FAP84 EX]. A bending force taken from the hydraulic pressure "due to hysteresis,
  cannot be directly converted" to the force at the roll [ID-BND12 EX]. The housing stretch is
  not linear at low forces [ID-ZHA16 EX].
- **Size** `[computed]` (R0b, R0d). 1, 2 and 5 % of the screw load (24, 47, 118 kN): gauge
  0.43, 0.86 and 2.2 % with the gap open (0.30, 0.59, 1.5 % with the rolls touching), the same
  as a screw error of 10, 20 and 51 µm. A bending error of 2 and 5 % of 303 kN per chock:
  1.0 and 2.4 I-units pointwise, 7.4 and 18.6 kernel.
- **Fix.** Mark it; and ask for it as a disturbance size in the thickness budget (a force
  hysteresis in per cent), which the budget's structure already allows. Small. Modelling liner
  friction is not worth it: it changes with wear and tension.
- **Plant.** The hysteresis loop of a roll-on-roll stretch test (force up, force down).
  Realistic at a roll change if the control system records it; not available day to day.

### 7. Strip tension is the set tension, and the reel only turns the coil

- **Assumed.** Every roll-gap calculation takes the set tensions. The reel budget balances
  torque with the coil inertia and an entered loss torque (`reel_budget.py:111`, `L-COIL-RUN-05`)
  and says it has "no bridle, no span dynamics and no torque ripple" (`reel_budget.py:150`). The
  deflector and flatness rolls the strip turns have diameters for the mark rules
  (`band_diagnosis.py:367`) but no inertia and no bearing drag.
- **Input exists?** Loss torque and motor inertia of each reel: yes, and the app asks. Idle
  rolls: no.
- **Real mills.** A roll turned by the web changes the tension by `ΔT = (J/R²) a` in a ramp, and
  its bearing drag adds a steady term [ID-SHE07 EX; ID-LYN17 EX; ID-DOB97 AB]. Tension made from
  motor torque is the least accurate method, and friction losses can exceed the tension torque at
  low tension [ID-GIL VP]. One foil mill reports ±1 % static and ±2 % dynamic after friction
  tests and inertia measurement [ID-ZHD11 AB]. A single-stand aluminium mill combines direct and
  torque-based control because the direct one is poor at low speed [ID-ZHA16 EX].
- **Size** `[computed]` (checks 1 and 2, R0c). In the 0.5 m/s² ramp of the example an idle roll
  adds 12 N (aluminium shell), 41 N (steel shell) or 93 N (solid steel roll, all three
  `[assumed]` rolls) to an exit tension of 907 N: 1.3, 4.5 and 10.2 %, or 0.2, 0.65 and 1.5 % of
  gauge. A loss torque of 10 N m not compensated is 7.3 % of the tension at 0.15 m coil radius
  and 2.4 % at 0.45 m. A tension error of 1 and 2 % is 0.14 and 0.29 % of gauge (exit) and 0.04
  and 0.09 % (entry). For scale: the tool's band for a compensated reel is 3 %, or 27 N.
- **Fix.** Extend the model, small: one more term in the reel budget for the rolls the strip
  turns, `(J/R²) a` plus a drag torque over the roll radius. Ask for mass and diameter of each.
- **Plant.** Roll drawings give mass and diameter. Drag torque needs a coast-down test or the
  bearing maker's figure; realistic but rarely on file.

### 8. Cooling is the same on both sides, and the set-up table reads only the symmetric model

- **Assumed.** Every nozzle of a header sees the same pressure; a "healthy" header is normalised
  to a mean of 1 (`roll_thermal.py:433`). The half model keeps only the symmetric part of the
  thermal camber (`L-SHAPE-23`). The full-length model applies only when a tilt, an entry wedge
  or an off-centre strip is entered (`band_roll_stack.py:2090`), and the set-up table never reads
  its state (`setup_check.py` has no reference to it).
- **Input exists?** Per-nozzle `flow_factors` exist in the engine; the app does not ask for
  them. Strip centre, wedge and tilt exist and the app asks.
- **Real mills.** A spray bar fed from one end loses pressure along its length; one worked
  example gives 6.8 % less at the far nozzle, 1.0 % with a centre feed [ID-BJ VP]. Strip
  centring holds ±5 mm, and ±1 mm with fine steering [ID-DAN15 EX, a steel line]; the strip
  centre is measured to ±1 mm [ID-EMG VP]. Foil stock is supplied with a wedge within about
  0.7 % [ID-FS1 VP].
- **Size** `[by run]`. A header falling from 1.10 to 0.90 of nominal flow (R10, R10b): 1.16 µm
  more growth on one side of each roll; the half model moves by 0.2 %; the full-length model
  needs 6.1 µm of tilt for a level strip, which is about 4 I-units (pointwise) or 33 I-units
  (kernel) of one-sided flatness `[computed]`. A flow fall of 20 % along the header needs a
  pressure fall of 36 % `[computed]` (check 7), so the run is an upper end against the 6.8 % of
  the published example. Strip 10 mm off centre (R5): 6.4 µm of tilt for a
  level strip, and the set-up rows for flatness, bending range and roll kiss turn to "not
  assessable". Entry wedge of 1 % (R6): 3.7 µm of tilt; the set-up rows do not move at all.
- **Fix.** Extend the model, small: let the set-up table read the full-length state (tilt for a
  level strip as a row; kiss per side), and let a header whose flow factors are not symmetric
  switch the full-length model on. Ask which end the header is fed from.
- **Plant.** Header drawing (feed end, bore), pressure at both ends if gauges exist. Strip
  position from the centring system. Realistic.

### 9. A nozzle fault sits on one work roll only

- **Assumed.** One header for both work rolls (`spray_rows.py:9`); `rolls_carrying_stripe`
  defaults to 1 (`band_width.py:129`); the second roll's own header is not modelled
  (`band_width.py:68`, `L-LOOP-02`).
- **Input exists?** Yes (1 or 2), and the app asks.
- **Real mills.** Top and bottom headers are separate pipes with their own nozzles; a blocked
  nozzle is on one of them, a closed zone valve usually on both. Not sourced; `[derived]`.
- **Size** `[by run]` (R13). The same weak nozzle on both rolls: the stripe's flatness doubles
  in the linear reading (61 to 123 I-units) and rises 8.5 times with feedback (777 to 6573). The
  ranking of causes does not change.
- **Fix.** Ask for it: built. The gap is only that the default is the mild case.
- **Plant.** Which header the faulty nozzle is on. Easy once found.

### 10. The thickness gauge reads the metal and nothing else

- **Assumed.** Spot size, time constant, position and noise (`band_sensors.py:235`); "no
  calibration" is a listed limitation (`L-MEAS-04`). No bias from oil on the strip, alloy, air
  temperature or pass line.
- **Input exists?** No bias input. Gauge noise exists; the app shows it but takes it from a case.
- **Real mills.** A transmission gauge must be characterised per alloy and is disturbed by oil
  and coolant films, by the air temperature in its gap (+30 K is about 0.15 %) and by pass-line
  movement (0.1 % per 10 mm) [ID-ZIP10 EX]. 0.1 % of zinc or copper changes an X-ray reading by
  1 % [ID-ABB14 EX]. Foil gauges state ±0.05 % or ±0.1 µm repeatability [ID-THM VP] and a noise
  not better than ±0.10 µm [TF-IMS VP].
- **Size** `[computed]` (check 3, from the NIST attenuation tables [ID-NIST FT]). 1 µm of oil
  on the strip (`[assumed]`, both faces together) reads as 0.024 to 0.037 µm of aluminium on an
  X-ray gauge at 10 to 20 keV: 0.13 to 0.21 % at 18 µm and 0.39 to 0.62 % at 6 µm. On a gauge
  that reads mass per area it is 0.30 µm: 1.6 % at 18 µm and 4.9 % at 6 µm.
- **Fix.** Mark it, and ask for the gauge type. Small. A bias model needs the oil left on the
  strip, which nobody measures on line.
- **Plant.** Gauge type and energy from the data sheet (easy). Oil on the strip: by weighing
  samples before and after degreasing (possible, not routine).

### 11. The coil is solid metal

- **Assumed.** Coil length is `π (R² − r²) / H` with no packing factor (`coil_course.py:15`,
  `:120`; `L-COIL-RUN-02`).
- **Input exists?** No. The coil temperature model already takes a lap gap
  (`width_model.coil_thermal.interlayer_gap_m`), which the timeline does not use.
- **Real mills.** Coil diameter is measured (by laser at one foil mill [ID-ZHD11 AB]) because
  it cannot be counted from the gauge; foil is sold by weight when length and gauge disagree
  [ISO 7271, EX]. No packing figure for foil coils was found.
- **Size** `[computed]` (check 5). A lap gap of 0.5 µm (the value of the worked example's own
  coil temperature input): length and run time −1.6 % at 30 µm, −2.7 % at 18 µm and −7.7 % at
  6 µm.
- **Fix.** Ask for it, small: use the lap gap the case already holds, or a packing factor.
- **Plant.** Coil weight, width and diameters give the packing factor directly. Easy.

### 12. The stand is one constant spring

- **Assumed.** `M = 1/(2 (1/K_wb + 1/K_h))` from the two springs of the chatter model
  (`chatter.py:20`); no change with strip width, load or speed. A bearing oil film can be
  entered (`L-COIL-RUN-04`). A measured modulus can be entered for the gauge control
  (`foil_gauge.py:66`), and the app offers that choice without asking the value (Part 6).
- **Real mills.** The stretch curve is taken from a roll-on-roll test, is curved at low force,
  and its coefficients depend on strip width [TR-IJCA9 EX; ID-ZHA16 EX]. The modulus falls with
  speed through the backup-roll bearing film and with narrower strip [ID-KUN65 EX, measured 1220
  to 600 mm]; it varies 15 to 25 % from the widest to the narrowest strip [ID-COO83 EX].
- **Size** `[by run]`. Modulus −30 % on the foil pass (R1): gauge elasticities +0.2 %, thickness
  budget +0.4 to +0.7 % of itself, bending for a flat strip −1.1 %; the screw move for a held
  gauge grows by a factor of 1.43. On the chatter example (R17, 300 to 210 µm): third-octave
  frequency 188.5 to 172.9 Hz, critical speed 13.3 to 11.5 m/s (−13 %; −30 % without the
  roll-gap damping rule); the ranking does not change.
- **Fix.** Leave for foil gauge. Ask for a measured stretch value for chatter and for
  sheet-gauge passes. Repair the app's dead choice (small).
- **Plant.** The stretch test of the mill's own control system. Realistic at commissioning or a
  roll change; the width dependence needs several strips and is the supplier's calibration.

### 13. A coil starts on cold rolls or on fully warm rolls

- **Assumed.** `roll_start` is 'cold' or 'steady' (`coil_course.py:54`; `L-COIL-RUN-06`). No
  stop, no roll change in the middle of a shift, no warm-up coil.
- **Input exists?** Yes, the two ends; the app asks.
- **Real mills.** Rolls need 5 to 10 coils after a roll change or long stop to reach stable
  values [P4-US121 EX]; mills "often run test or startup material" to warm the rolls [ID-PRE20
  EX]; one vendor claims no warm-up coils with a variable-crown backup roll, 8 I-units after
  90 m after a 16 h stop [ID-DSR VP].
- **Size** `[by run]` (R0, R9). Bending for a flat strip at the head of the coil: 355 kN per
  chock on cold rolls, 303 on warm rolls. With a warm start the crown dips from 5.3 to 3.9 µm
  during threading and recovers.
- **Fix.** Built as two ends. Ask which it is; a third start ("after a stop of N minutes") is a
  small extension with the transient model the tool already has.
- **Plant.** Time since the last coil and since the roll change. Easy.

### 14. Every healthy nozzle gives its nominal flow

- **Assumed.** A header of identical nozzles (`L-HEAT-16`); flow factors only for faults.
- **Real mills.** New flat-fan nozzles are within about 5 % of nominal flow and are replaced
  when 10 % over [ID-TJ VP; ID-LEA VP; both for agricultural nozzles]; wear raises the flow and
  narrows the fan [SN8 VP].
- **Size** `[by run]` (R14). Every nozzle within ±10 % (one fixed draw): the healthy ripple
  grows by 25 % (0.39 to 0.48 µm peak to peak; 2.7 to 3.0 I-units, still latent under tension);
  the planted stripe changes by 1 %; no score moves.
- **Fix.** Leave. A bench flow test of every nozzle is not a routine input.

### 15. The roll gap is the same top and bottom, and the rolls sit exactly in line

- **Assumed.** One radius, one friction, one roughness for both rolls (`band_diagnosis.py:355`,
  `:369`); "both work rolls in phase" (`mill_dynamics.py:22`); vertical motion only, the lower
  half a mirror image (`chatter.py:9`); roll speed held constant (`chatter.py:13`).
- **Real mills.** Work rolls are offset from the backup-roll centre line by 1 mm or more and
  chocks have clearances of 0.5 to 2.4 mm that grow with wear and take part in chatter [ID-FAN16
  EX; ID-USS07 EX; ID-XIN25 EX; all steel mills]. Unequal work-roll diameters on a pinion stand
  give unequal spindle torques [ID-HOW77 EX; ID-TAO83 AB].
- **Size.** A matched pair 50 µm apart differs by 0.0185 % in surface speed; rolls 2 K apart
  differ by 6.3 µm `[computed]` (check 6). The effect on force, torque split or chatter: not
  quantified; the tool has no asymmetric roll gap.
- **Fix.** Leave for gauge and flatness. Mark it in the chatter result: horizontal play is a
  published chatter cause the tool cannot see.
- **Plant.** Chock clearances are a maintenance measurement; realistic but not a process input.

---

## Part 2. What is already built away

These were ideal once and are inputs today. Where the app does not ask, a case file can carry
the input.

| Part | No longer ideal | Where | App asks |
|---|---|---|---|
| Spray header | Nozzles at entered positions or blocks of spacing, each with its own footprint (SPEC29 packages 9, 10, 19) | `nozzle_positions_m`, `L-HEAT-19` | spacing blocks yes; per-nozzle list no |
| Spray header | Flow of each nozzle | `flow_factors` | weak or blocked nozzles yes; a full list no |
| Spray header | 1 to 4 rows per roll, each with its share and coolant temperature | `width_model.spray_rows`, `L-HEAT-16` | yes |
| Work roll | Heat loss at the barrel ends; surface heaters at the edges | `width_model.roll_ends`, `L-HEAT-17` | yes |
| Work roll | Ground camber of work and backup rolls as a parabola, a profile or the measured grinder trace | `roll_stack`, `roll_ground_profile`, `L-GRIND-03` | yes |
| Stack | Tilt, entry wedge and off-centre strip through the full-length model | `L-SHAPE-26` | yes |
| Stack | Where the bender reacts (housing or backup chock) | `bending_reaction` | yes |
| Stand | Bearing oil film against speed and force | `along_coil.bearing_oil_film`, `L-COIL-RUN-04` | no |
| Stand | A measured mill modulus and a kiss stiffness for the gauge control | `foil_gauge.py:69` | no (see Part 6) |
| Strip | Entry profile and entry flatness as entered | `roll_stack.entry_profile` | yes |
| Strip | Variation of entry gauge and hardness as disturbance sizes (5 % and 2 % from the literature, the rest the user's) | `setup_targets.py:43`, `L-SET-06` | yes |
| Web path | Misaligned rollers of a span | `width_model.span_alignment` | yes, except the roller tube (`L-APP-08`) |
| Reels | Loss torque, motor inertia, gear ratio; coil inertia in the ramps | `reel_budget.py`, `L-COIL-RUN-05` | entry reel yes |
| Reels | Reel run-out | `foil_gauge_control.reels`, `L-DYN-12` | entry reel yes, exit reel no |
| Coil | Tension taper, ironing roll, core stiffness, air between laps; coil cooling | `coil_winding`, `coil_thermal` | yes, except the air mode |
| Operation | A coil followed from threading to tail-out with ramps and speed states | `along_coil`, `L-COIL-RUN-02`, `-03` | yes |
| Operation | Cold or warm roll start | `roll_start`, `L-COIL-RUN-06` | yes |
| Measuring | Shapemeter zones, a partly covered edge zone, spreading, temperature compensation flag | `band_sensors.py:52` | yes |
| Measuring | Thickness gauge spot, time constant, position, noise | `band_sensors.py:235` | noise no |
| Limits | Mill limits are never defaulted; a missing one reads "limit not entered" | `mill_limits.py` | yes |

---

## Part 3. What the runs showed about the model itself

- **With friction held, speed changes nothing**, not even the strip exit temperature (339.21 K
  at 0.3 m/s and at 10 m/s, R0), because the heat share is an input. With the unfitted law the
  roll gap is refused at 2 m/s and below and the force at 4 m/s is 5379 kN against 1843 kN at
  run speed. The truth lies somewhere the tool cannot place; register `L-SET-11` says so.
- **The half model hides anything one-sided.** A header gradient, a wedge and a tilt reach the
  set-up rows only through the full-length model, which the set-up table does not read (item 8).
- **The two feedback levels disagree by a factor of about eight** on every flatness number here
  (72 against 560 I-units in the base). Every flatness size in this note is given at both.
- **Kiss carries a fifth of the load in the example** (21.7 %). Anything that changes the kiss
  (camber, roll diameter, thermal crown) changes the bending and the thickness budget with the
  rolls touching, which is why items 2 and 3 rank high.

---

## Part 4. All 42 idealisations, part by part

"Reg." says whether the register already lists it: yes, partly, or no. "Top" points to Part 1.
Sizes carry their tag; "n.q." is not quantified.

### 4.1 Work rolls and backup rolls

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 1 | One work-roll radius and one backup-roll diameter, as entered once (`band_diagnosis.py:355`, `:367`) | yes; app asks | ground down through life [RG5 EX] | force −15 %, bending +20 % `[by run]`; Top 3 | ask (small) | partly (`L-SET-05`) |
| 2 | Rolls flat unless a camber or a profile is entered (`band_roll_stack.py:70`) | yes; app asks | profile error ≤ 6 µm [RG5 EX] | bending −37 %, kiss −33 % `[by run]`; Top 2 | ask (built) | yes (`L-SHAPE-23`) |
| 3 | Top and bottom rolls alike in the stack: diameter, camber, temperature (`band_roll_stack.py:2061`) | no | pair matched to ≤ 50 µm [RG5 EX] | 0.0185 % in speed `[computed]`; rest n.q. | leave | yes (`L-SHAPE-21`, `-26`, O11) |
| 4 | Both backup rolls have one diameter in the mark rules (`band_diagnosis.py:367`, `:2154`) | no | not a matched pair `[derived]` | pitch check flips above 3 % difference `[by run]`; Top 3 | extend (small) | no |
| 5 | Roll run-out is a 1 µm reference, no entered amplitude (`band_diagnosis.py:133`) | no | thermal bow after a stop [TM-LC18 VP] | n.q. | ask (small) | yes (gap C6) |
| 6 | One roughness for both rolls, constant over a campaign (`band_diagnosis.py:369`) | yes; app asks | drifts; chromed rolls hold it [PK-S16 FT; ID-INN17 VP] | law-end force +14 % `[by run]`; Top 4 | ask; mark (small) | yes (`L-GRIND-05`, `L-FRIC-08`) |
| 7 | Roll temperature is the mean around the roll; ends lose no heat unless entered; start cold or steady (`roll_thermal.py:16`, `coil_course.py:54`) | partly | 5 to 10 coils to settle [P4-US121 EX] | bending 355 against 303 kN per chock `[by run]`; Top 13 | ask; extend (small) | yes (`L-HEAT-17`, `L-COIL-RUN-06`) |
| 8 | Rolls, stack and housing do not grow as a whole at a held screw (`coil_crown.py:24`) | no | three thermal time constants [ID-DAV75 AB] | gauge 0.4 % per 3 K, up to 3 % `[computed]`; Top 5 | extend (small to medium); mark | no |

### 4.2 The stand

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 9 | One constant mill modulus: no strip width, no curve at low load (`chatter.py:20`) | a measured value for the gauge control; not asked | curved, width-dependent, 15 to 25 % [TR-IJCA9 EX; ID-ZHA16 EX; ID-COO83 EX; ID-KUN65 EX] | foil budget < 1 %; chatter speed −13 % `[by run]`; Top 12 | leave for foil; ask for chatter | no (bearing film: `L-COIL-RUN-04`) |
| 10 | No friction or hysteresis in chocks, liners and cylinders; the measured force is the roll-gap force | no | 1 to 5 % of the force [ID-FAP84 EX] | gauge 0.3 to 2.2 % `[computed]`; Top 6 | mark; ask as a disturbance (small) | no |
| 11 | Operator side and drive side equally stiff (`band_roll_stack.py:2017`) | no | not found | n.q.; tilt for a level strip | leave | yes (`L-SHAPE-26`) |
| 12 | Work rolls exactly over the backup rolls; no chock clearance; no horizontal motion (`chatter.py:9`) | no | offset ≥ 1 mm; clearance 0.5 to 2.4 mm [ID-FAN16 EX; ID-USS07 EX] | n.q.; chatter | mark | no |
| 13 | The roll gap is alike top and bottom: speed, friction, torque (`band_diagnosis.py:355`, `mill_dynamics.py:22`) | no | unequal diameters give unequal torques [ID-HOW77 EX] | n.q. | leave | no |

### 4.3 Gap cylinders, bending and other shape actuators

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 14 | The gap cylinder is a first-order position loop that reaches its set position (`mill_dynamics.py:86`) | time constant | servo valve, oil column | n.q. | leave | yes (`L-DYN-05`) |
| 15 | The bending force at the roll is the entered force | no | hysteresis between pressure and force [ID-BND12 EX] | 1 to 19 I-units for 2 to 5 % `[computed]`; Top 6 | mark (small) | no |
| 16 | The zero of the tilt is the model's level state, not the mill's levelling; tilt is not a loop actuator | tilt yes | levelled by the operator | n.q. | leave | yes (`L-SHAPE-26`, `L-LOOP-02`) |
| 17 | No roll shifting, shaped rolls or variable-crown backup roll | no | a variable-crown backup roll on aluminium cold mills [SS-S27 AB] | n.q.; out of scope for a plain four-high | leave | yes (gap G1) |

### 4.4 Coolant and sprays

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 18 | Every healthy nozzle gives its nominal flow | `flow_factors`; app asks faults only | ±5 % new, replaced at +10 % [ID-TJ VP; ID-LEA VP] | ripple +25 %, 3 I-units latent `[by run]`; Top 14 | leave | yes (`L-HEAT-16`) |
| 19 | The same pressure at every nozzle; a one-sided header is invisible to the half model (`roll_thermal.py:433`, `band_roll_stack.py:2090`) | `flow_factors` | far nozzle −6.8 % when fed from one end [ID-BJ VP] | 6 µm of tilt at ±10 % `[by run]`; Top 8 | extend (small); ask | no |
| 20 | The same header and nozzle state on both work rolls (`spray_rows.py:9`, `band_width.py:129`) | 1 or 2 rolls; app asks | separate headers `[derived]` | stripe flatness × 2 to × 8.5 `[by run]`; Top 9 | ask (built) | yes (`L-LOOP-02`) |
| 21 | One coolant temperature, constant, and the zero of roll growth (`roll_thermal.py:1273`) | yes; app asks | window 38 to 55 °C [PK-S16 FT]; by pass type [ID-TOM VP] | gauge 0.4 % per 3 K `[computed]`, with item 8 | with item 8 | yes (`L-SET-10`) |
| 22 | One oil viscosity; no ageing, no tramp oil (`band_diagnosis.py:369`) | yes; app asks | checked by oil analysis | law-end force +25 % for +20 % `[by run]`; Top 4 | ask per sample (small) | no |
| 23 | Zone valves switch at once | no | none found in an open source | n.q. | leave | yes (`L-HEAT-16`) |
| 24 | Spray averaged around the roll; the side a row sprays from is recorded, not modelled (`spray_rows.py:123`) | side recorded | entry-side and exit-side rows | n.q. | leave | yes (`L-HEAT-03`, `-16`) |

### 4.5 The incoming strip

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 25 | Entry gauge and hardness are single values; their variation is a size the user enters (`setup_targets.py:43`) | yes; two defaults | stock ±3 to ±5 % [ID-FS1 VP; ID-FS2 VP; PK-S1] | the thickness budget itself | built | yes (`L-SET-06`) |
| 26 | Entry profile flat and strip flat unless entered | yes; app asks | crown 0 to 0.6 %, flatness ≤ 15 to 20 I-units [ID-FS1 VP; ID-FS2 VP]; 2.4 % relative crown on one foil strip [ID-YU20 EX] | n.q. here | ask (built) | yes (`L-SHAPE-23`) |
| 27 | The set-up table reads only the half model: a wedge or tilt does not reach it, an off-centre strip empties three rows (`setup_check.py:1079`, `:1098`, `:2280`) | wedge, tilt, centre: yes | wedge within 0.7 % [ID-FS1 VP] | rows lost; 3.7 to 6.4 µm of tilt unseen `[by run]`; Top 8 | extend (small) | no |
| 28 | The strip runs on one line for the whole coil: no sideways bow, no wander | `strip_centre_m` | ±1 mm with fine steering [ID-DAN15 EX, steel]; a wedge-shaped strip drifts from pass to pass [ID-EMG VP] | stripe matches lost at 15 mm, scores unchanged `[by run]` (R15) | leave; ask the offset | partly (`L-MEAS-06`) |
| 29 | One entry temperature for all passes, not tied to the coil cooling the tool computes (`band_process.py:413`) | one value | hours of cooling between passes [ID-ACHB EX] | +18 K after 1 h; limit crossed `[computed]`; Top 1 | extend (small); ask | partly (`L-SET-05`, `L-SET-10`) |
| 30 | The strip width is exact and constant; the edges are perfect (`band_diagnosis.py:355`) | one width | trimmed edges; tolerance by standard [ISO 7271, EX] | n.q. | leave | no |

### 4.6 Reels and web path

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 31 | The coil is solid metal (`coil_course.py:15`) | no | diameter measured [ID-ZHD11 AB] | length −1.6 to −7.7 % `[computed]`; Top 11 | ask (small) | yes (`L-COIL-RUN-02`) |
| 32 | Tension is the set tension; the strip turns no idle roll (`reel_budget.py:150`) | loss torque yes; idle rolls no | `ΔT = (J/R²) a` [ID-SHE07 EX]; ±1 to ±2 % at best [ID-ZHD11 AB] | 1 to 10 % of exit tension in the ramp `[computed]`; Top 7 | extend (small); ask | no |
| 33 | Exit reel run-out and regulator only through a case file (`foil_gauge.py`, reels) | yes; not asked | — | n.q. | ask (small) | yes (`L-APP-08`, `L-DYN-12`) |
| 34 | Ramps of constant acceleration (`coil_course.py:105`) | rate or time | rounded ramps | n.q. | leave | yes (`L-COIL-RUN-02`) |

### 4.7 Drives

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 35 | Motor power is roll power over an entered efficiency; the main drive has no inertia; roll speed is held exactly (`mill_limits.py:470`, `reel_budget.py:156`, `chatter.py:13`) | efficiency | drive losses, speed droop | n.q. | leave | yes (`L-LIM-03`, `L-COIL-RUN-05`) |

### 4.8 Measuring devices

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 36 | The thickness gauge has no bias from oil, alloy, air temperature or pass line (`band_sensors.py:235`) | noise only | alloy and film errors [ID-ZIP10 EX; ID-ABB14 EX] | 0.13 to 0.62 % X-ray, 1.6 to 4.9 % by mass `[computed]`; Top 10 | mark; ask gauge type (small) | partly (`L-MEAS-04`) |
| 37 | The shapemeter reads the modelled stress: no force floor at foil tension, no wrap angle (`band_sensors.py:52`) | zones, resolution | from 3 N per zone, 0.02 to 0.03 N resolved, wrap ≥ 10° [ID-ABBR VP]; < 0.1 N [ID-IHIS EX] | 1 I-unit is 0.02 to 0.11 N per zone at 6 to 18 µm `[computed]` (check 4) | mark (small) | yes (`L-MEAS-01`) |
| 38 | Band positions share one coordinate; a strip offset is the user's to remove | — | — | matches lost at 15 mm `[by run]` (R15) | leave | yes (`L-MEAS-06`) |

### 4.9 Control loops

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 39 | The gauge control is the tool's own structure: no feed-forward, mass flow or eccentricity compensation (`mill_dynamics.py:114`) | gap mode | the supplier's system [ID-ZHA16 EX] | n.q. | leave | yes (`L-DYN-05`, `L-DYN-11`) |
| 40 | The flatness control is the tool's own spray loop on one roll, without tilt | options | the supplier's system | n.q. | leave | yes (`L-LOOP-02`, `-03`) |

### 4.10 The operation and the surroundings

| # | The tool assumes (evidence) | Input today | Real mills | Size; output moved | Fix (size) | Reg. |
|---|---|---|---|---|---|---|
| 41 | Every coil is like the last: no stop in the coil, no warm-up coil, no roll change within the sequence (`coil_course.py:54`) | two starts | warm-up material [ID-PRE20 EX] | with item 7 | ask; extend (small) | yes (`L-COIL-RUN-06`) |
| 42 | The surroundings act only on the wound coil: no hall temperature on the housing, no floor vibration | ambient for the coil | not found for a foil mill | n.q. | leave | no |

Count: 42 rows; register "yes" 25, "partly" 4 (rows 1, 28, 29, 36), "no" 13 (rows 4, 8, 9, 10,
12, 13, 15, 19, 22, 27, 30, 32, 42).

---

## Part 5. Limits of this audit and of more realism

- **Nothing was compared with a mill.** The sizes are the model's answer to its own inputs. The
  foil roll-gap model is experimental (`L-BITE-02`); the gauge elasticities used for every
  "per cent of gauge" figure come from it. A different strip modulus would scale items 5, 6, 7
  and 12 together.
- **One example pass.** 30 to 18 µm at 1.2 m. At 6 µm the gauge-related percentages grow where
  stated (gauge bias, packing); the others were not run at 6 µm.
- **Quick profile.** All runs use the coarse grid. Stripe positions within one 20 mm cell do not
  move a score (R15), which is a property of the grid, not of the mill.
- **One change at a time.** No combination was run. Camber, roll diameter and thermal state act
  on the same kiss and will not simply add.
- **Inputs nobody can supply.** These would make the model look more real without making its
  answers better:
  - chock and liner friction as a mechanism (changes with wear, tension and roll offset);
  - separate stiffness of the two sides of the stand;
  - friction or speed of the top roll against the bottom roll;
  - the flow of every nozzle in a header;
  - the oil film left on the strip under the gauge;
  - backup-roll and housing temperatures through a shift;
  - a wear law for roll roughness.
  For these a size entered as a disturbance, or a sentence in the result, is the right depth.
- **Inputs a process engineer can supply** and that move results most: grinding card (camber,
  diameters, roughness), wait time between passes, header drawing, gauge type, coil weight and
  diameters, time since the last coil, idle-roll masses.
- **Sources.** Only the NIST tables were read in full. Every other new source is an extract, an
  abstract or a vendor page (list below). Several are for steel mills or for web handling in
  general and are used only for the mechanism, not for a foil-mill number.

---

## Part 6. Things in the code that looked like plain defects (reported, not changed)

1. **An app choice the engine refuses.** The gap-mode question offers "With a mill stiffness I
   enter" (`band_plain.py:1438`, value `supplied_modulus`). The app has no question for
   `foil_gauge_control.effective_mill_modulus_n_m`. The engine then refuses the case:
   "effective_mill_modulus_n_m is needed with gap_mode "supplied_modulus"" (`foil_gauge.py:204`).
   Checked by building a case from the app's answers. Not in the register.
2. **A wrong reason in the set-up table for an off-centre strip.** With the strip 10 mm off
   centre the roll stack reports level status `FULL_LENGTH_ONLY` with its own reason
   (`band_roll_stack.py:1212`) and the full-length state has kiss forces, edge flatness and a
   tilt for a level strip. The set-up table says "no bending in the range the roll model searches
   gives a flat strip", "the roll stack gave no low-order profile for this pass" and "the roll
   stack gave no roll-contact state for this pass" (`setup_check.py:1079`, `:2280`, `:1098`). No
   search was made, and a roll-contact state exists. `[by run]` (R5).

Not a defect, but easy to misread: with friction held the strip exit temperature is the same at
every speed (Part 3).

---

## Part 7. Looked for and not found

- A measured stack friction or hysteresis on an aluminium foil mill (the 1 to 5 % is from a
  patent on mills in general).
- A packing factor, or a lap gap, of wound aluminium foil coils.
- The flow tolerance of rolling-mill coolant nozzles from a mill nozzle maker (the ±5 % and
  +10 % are for agricultural flat-fan nozzles).
- Pressure along a real mill spray header (the 6.8 % is a worked example of a spray-bar guide).
- The difference in stiffness between the operator side and the drive side of a stand.
- Housing or backup-roll temperature drift through a shift on a foil mill.
- The oil film thickness left on foil at the thickness gauge.
- Tension accuracy of a foil mill with tension-measuring rolls, as opposed to torque control.
- Work-roll offset and chock clearance of an aluminium foil mill (the figures are for steel).
- How far a foil strip wanders sideways along a coil.

---

## Sources

### Existing ids used (tag as in the owning report)

RG5 EX (roll grinding: profile error, pairing difference); SN8 VP (nozzle wear); TR-IJCA9 EX,
TR-TIE16 EX (stretch curve, gaugemeter equation); TM-LC18 VP (hardness variation, thermal
run-out after a stop); PK-S1, PK-S16 FT (stock gauge variation; roll finish and oil temperature
at one plant); P4-US121 EX (coils to settle after a roll change); PT-T1, PT-T2 (temperature
limits of battery foil, as carried by the tool); TF-IMS VP (foil X-ray gauge noise); SS-S27 AB
(variable-crown backup roll on aluminium mills). None was re-read here.

### New sources (`ID-`)

| Id | Source | Where found | Read |
|---|---|---|---|
| ID-ZHA16 | Zhang F., Wang X., Zong S., Xiang X. (2016) Research and application of computer control system for aluminium single-stand 4-high cold rolling mill. J. Eng. (IET) | https://digital-library.theiet.org/doi/full/10.1049/joe.2016.0182 | EX |
| ID-KUN65 | Kuno I., Misono K. (1965) Tetsu-to-Hagane 51(5):931 (mill spring against rolling speed and strip width) | https://www.jstage.jst.go.jp/article/tetsutohagane1955/51/5/51_5_931/_pdf/-char/en | EX |
| ID-COO83 | US patent 4,415,976 (1983) Method and apparatus for automatic mill zero correction for strip width | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4415976 | EX |
| ID-FAP84 | US patent 4,487,044 (1984) Friction compensation in a rolling mill having automatic gage control | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4487044 | EX |
| ID-BND12 | US patent 8,302,445 (2012) Roll stand and method for rolling a rolled strip | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8302445 | EX |
| ID-SHE07 | Shelton J.J. (2007) Applying hundreds of years of scientific and engineering knowledge in 50 years of time. Int. Conf. on Web Handling | https://hdl.handle.net/11244/321922 | EX |
| ID-LYN17 | Lynch R.M. (2017) Optimizing idler diameter. Int. Conf. on Web Handling | https://hdl.handle.net/11244/322054 | EX |
| ID-DOB97 | Dobbs J.N., Kedl D.M. (1997) Measurement and modeling of bearing drag in idler rollers. Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321751 | AB |
| ID-GIL | Gilbert W.B., Designing drive systems for low-web-speed applications (trade article, year not captured) | https://ik.imagekit.io/agmamedia/issues/1212/designing_drive_systems.pdf | VP |
| ID-ZHD11 | Zhang D. (2011) Research and application on high accuracy aluminum foil tension control strategy | https://en.cnki.com.cn/Article_en/CJFDTOTAL-DJKZ201112014.htm | AB |
| ID-ZIP10 | Zipf M.E., Radiation transmission-based thickness measurement systems: theory and applications to flat rolled strip products (book chapter, InTech; year not captured) | https://cdn.intechopen.com/pdfs/9946/InTech-Radiation_transmission_based_thickness_measurement_systems_theory_and_applications_to_flat_rolled_strip_products.pdf | EX |
| ID-ABB14 | Accurate thickness gauging for aluminium clad materials (vendor paper, 2014 by its file name) | https://library.e.abb.com/public/fe68b435f3566b7685257cee0052b690/FM-G2014-000091%20Accurate%20thickness%20gauging%20for%20aluminium%20clad%20materials_Paper.pdf | EX |
| ID-THM | Aluminium foil thickness gauge data sheet (vendor) | https://assets.thermofisher.com/TFS-Assets/CAD/Datasheets/rm210-aluminum-thickness-gauge-datasheet.pdf | VP |
| ID-NIST | NIST X-ray mass attenuation coefficients: aluminium; polyethylene | https://physics.nist.gov/PhysRefData/XrayMassCoef/ElemTab/z13.html ; https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/polyethylene.html | FT (the tables) |
| ID-ABBR | Flatness measuring roll, vendor pages and data sheet | https://www.abb.com/global/en/areas/automation/measurement-analytics/force-measurement/flatness-measurement/measuring-roll | VP |
| ID-IHIS | Flatness control system of cold rolling process with pneumatic bearing type shape roll (vendor technical review; year not captured) | https://www.ihi.co.jp/en/technology/techinfo/contents_no/__icsFiles/afieldfile/2023/06/18/e66183a7b7832fe902c826e949d1ff1b.pdf | EX |
| ID-PRE20 | US patent 10,875,067 (2020) Pre-heating and thermal control of work rolls in metal rolling processes | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10875067 | EX |
| ID-DAV75 | Davies W.E., Sivilotti O.G., Tulett M.W. (1975) Prediction and control of strip flatness in cold rolling. Metals Technology | https://doi.org/10.1179/030716975803277735 | AB |
| ID-DSR | Trade journal article on a variable-crown backup roll on aluminium mills (2013) | https://www.slideshare.net/slideshow/aluminium-world-journal-2013/51344991 | VP |
| ID-ABBM | Rolling models (vendor review article) | https://library.e.abb.com/public/77efb4c9677e46c5c125759100274942/43-48%201M924_ENG72dpi.pdf | EX |
| ID-ACHB | Basics of aluminium rolling mill technology (mill builder's text, extract in a foil association library) | https://www.alufoil.org/files/images_alufoil/about_alufoil/reference_library/achenbach_extract.pdf | EX |
| ID-TOM | Aluminium foil rolling oil (producer page) | https://www.tomorrowal.com/news/aluminium-foil-rolling-oil | VP |
| ID-INN17 | Why roll grinding is critical to foil rolling (consultancy page, 2017) | https://www.innovaltec.com/roll-grinding-foil-rolling-blog/ | VP |
| ID-FAN16 | Fan X., Zang Y., Sun Y., Wang P. (2016) Impact analysis of roller system stability for four-high mill horizontal vibration. Shock and Vibration | https://doi.org/10.1155/2016/5693584 | EX |
| ID-USS07 | US patent 7,225,657 (2007) Elimination of rolling mill chatter | https://www.freepatentsonline.com/7225657.html | EX |
| ID-XIN25 | Xing J., Peng Y., Zhao X., Hou X. (2025) Real-time measurement technology of bearing housing clearance in a rolling mill | https://pmc.ncbi.nlm.nih.gov/articles/PMC11945522/ | EX |
| ID-HOW77 | US patent 4,056,957 (1977) Drive arrangement for the rolls of a rolling mill | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4056957 | EX |
| ID-TAO83 | Tao H., Liu B., Xu Q. (1983) Single-roll drive and unequal diameter rolling for cold strip mill | http://cje.ustb.edu.cn/en/article/doi/10.13374/j.issn1001-053x.1983.03.008 | AB |
| ID-TJ | A user's guide to spray technology (nozzle maker, agricultural) | https://www.teejet.com/-/media/dam/agricultural/usa/sales-material/product-market-bulletin/li-tj416_a-users-guide-to-spray-technology.pdf | VP |
| ID-LEA | Agricultural nozzle catalogue 2025 (nozzle maker) | https://www.lechler.com/fileadmin/media/kataloge/pdfs/agrar/EN/lechler_agriculture_catalogue_2025_en.pdf | VP |
| ID-BJ | Spray bars and manifolds: layout, balance, sizing (guide page) | https://borejet.com/guides/spray-bar-manifold-layout/ | VP |
| ID-EMG | Strip guiding on the uncoiler (vendor application sheet) | https://www.emg.elexis.group/fileadmin/user_upload/emg/Landingpages/EMG-Application_Uncoiler.pdf | VP |
| ID-DAN15 | Svetina M., Vignolo L., Turchetto M. (2015) Three-stand PLTCM: technology and field results (steel line) | https://doi.org/10.5151/1983-4764-26669 | EX |
| ID-FS1 | 1235 aluminium foil stock, producer specification sheet | https://www.lichenalu.com/uploads/file/1235-lichen-aluminum-foil.pdf | VP |
| ID-FS2 | Aluminium foil stock AA1235/8011, trader specification | https://www.burrillandco.com/pz6589f58-cz5b0a521-aluminium-foilstock-aa1235-8011-h14-h16.html | VP |
| ID-YU20 | Yu H., He A., Chen C., Wang X., Liu Y. (2020) Research on work roll contour for improving the flatness defect of electronic aluminum foil. Trans. CSME | https://doi.org/10.1139/tcsme-2020-0014 | EX |
| ISO 7271 | ISO 7271:2011 Aluminium foil and thin strip: dimensional tolerances (preview) | https://standards.iteh.ai/catalog/standards/iso/2478ad10-ce04-41fb-8f17-dbf301143f4e/iso-7271-2011 | EX |

### What was read in full and what was not

Read in full: the two NIST tables (ID-NIST) and the engine modules named in the text. Not read
in full: every other new source. EX means a long search extract; the sentences and numbers
quoted are from that extract and the rest of the document was not checked. AB means an abstract
or search summary only (ID-DOB97, ID-ZHD11, ID-DAV75, ID-TAO83). VP sources are vendor, producer
or trade pages (ID-GIL, ID-THM, ID-ABBR, ID-DSR, ID-TOM, ID-INN17, ID-TJ, ID-LEA, ID-BJ, ID-EMG,
ID-FS1, ID-FS2). ID-FAN16, ID-USS07, ID-XIN25 and ID-DAN15 are about steel mills; ID-SHE07,
ID-LYN17, ID-DOB97 and ID-GIL are about web handling in general; ID-TJ and ID-LEA are about
agricultural nozzles.

### Where each number comes from

- Engine runs `[by run]`: every figure marked R0 to R17 (22 runs, quick profile, one input
  changed per run).
- Arithmetic `[computed]`: R0a to R0e (on the base run's elasticities, moduli and coil cooling)
  and checks 1 to 8 of `ia_checks.py` (idle rolls, loss torque, oil under the gauge, shapemeter
  zone force, coil packing, roll pairs, header pressure, modulus against width).
- Literature: stack friction 1 to 5 %; modulus 15 to 25 % with width; tension ±1 and ±2 %;
  gauge errors per alloy, air temperature and pass line; shapemeter force range; nozzle flow
  ±5 % and +10 %; header 6.8 %; centring ±1 and ±5 mm; stock tolerances; 5 to 10 coils; chock
  clearances and offsets.
- `[assumed]`: 20 µm camber; the three idle rolls; 1 µm of oil on the strip; the ±10 % header
  gradient and the ±10 % nozzle draw; 3 K; the 250 mm and 700 mm rolls.

---

## Files

- `docs/dev/gap-implementation/prototypes/idealisations-audit/ia_runs.py`: the 22 engine runs
  (at most three at once; `--work DIR` for the results, which stay outside the repository;
  `--report` prints the comparison from stored summaries without running).
- `docs/dev/gap-implementation/prototypes/idealisations-audit/ia_checks.py`: the arithmetic
  checks 1 to 8.
- `docs/dev/gap-implementation/prototypes/idealisations-audit/ia_audit.out`: the output of both.
- Engine runs made for this note: 27 in all (22 in the harness, 5 exploratory before it), all
  on the quick profile, all with results written outside the repository.
