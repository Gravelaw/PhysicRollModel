# Phase 4 literature research: product-first pass schedules, transitions and rejects

Desk research, 2026-11-23, for the owner's Phase 4 decision, before anything of Phase 4 was
built. Nothing here was checked on a mill. It covers the literature side only; what the
repository can already compute is in
[phase4-repo-and-framing.md](phase4-repo-and-framing.md). The script named beside `[computed]`
numbers is `docs/dev/gap-implementation/prototypes/phase4-research/literature/p4_checks.py`
(the report calls it `scripts/p4_checks.py`); the downloaded papers are not kept in the
repository. Part 9 lists statements of the repository's documents that this reading
contradicts or qualifies; see the README of this folder for which are corrected.

## How to read the tags

Every number and claim carries how it was seen. A tag is never upgraded.

| tag | meaning |
|---|---|
| `FT` | full text read; the part read is stated in the source list |
| `EX` | excerpt, or an extract returned by a search reader |
| `AB` | abstract only |
| `VP` | vendor, trade or teaching page |
| `CIT` | seen only as a citation in another source |
| `[from memory]` | recalled, not verified |
| `[derived]` | my own inference or arithmetic, shown in place |
| `[computed]` | my own calculation, `scripts/p4_checks.py` in this folder |

New sources have ids starting `P4-`. Sources that an earlier report in the repository already
lists keep that id (`PK-`, `BF-`, `TM-`, `SS-`, `BT-`, `P3-`, `PT-`, `BG-`); where this research
read more of such a source than the earlier report did, the tag says "here" (for example
`PK-S16 FT here`). Three earlier sources were read much further than before: the foil-rolling
thesis PK-S16 (earlier a snippet, now chapters 5.4, 6 and 7 in full), the aluminium mill-setting
paper TM-LA36 (earlier an excerpt, now all four pages) and the battery-stock paper BF-S52 (earlier
no read tag, now sections 1 to 3.2).

Patents are evidence of what an applicant claimed, not of what a plant measured. Vendor pages are
low confidence. "Model output" marks a number computed in the source, not measured.

---

## The findings that matter most

1. **Published set-up systems decide the pass count by an envelope, not by a formula.** The one
   fully described industrial method computes the largest allowed reduction pass by pass forward
   from the entry gauge and again backward from the final gauge; the two curves bound an
   "optimisation area", and the schedule is the path inside it that best meets one criterion: least
   rolling time, equal rolling load in all passes, constant reduction, falling specific force, or
   equal motor power (reached by shifting reduction or tension). Limits per product group
   ("standard practice": maximum reductions, first and last coiling tension) sit in tables. An odd
   or even pass count and a fixed last-pass reduction can be forced [P4-ABB09 FT]. Academic work
   on tandem steel mills optimises the split of a fixed number of stands (gradient, simplex,
   genetic search) and does not choose the count [P4-WAN00 EX; P4-MUR04 EX; P4-CHE14 AB]. For
   single-stand aluminium mills only abstracts were found [P4-PUC00 AB; P4-LIU10 AB; P4-WAN10 AB].

2. **For foil, no published schedule calculator was found, and the vendors say why.** The only
   aluminium foil set-up system described in print uses Stone's equation for the foil load, needs a
   roll model with the roll kiss because the load cell no longer reads the strip load ("affects
   learning"), and had to replace the iterative gap calculation, which "was hard to converge with a
   thickness of 1 mm or less" [TM-LA36 FT here]. The same vendor writes that for aluminium a
   theory-based model "was avoided" for a long time and that "details of aluminum rolling
   operations were rarely made public, unlike steel rolling" [P4-IHI13 FT; TM-LA36 FT here]. Every
   published foil schedule is close to 50 % per pass; the count follows from the stock gauge
   (finding 3), not from an optimiser.

3. **The pass count of every published foil route is the logarithm rule at about 50 %.**
   `n = ln(H/h) / -ln(1 - r)` `[derived]`. With r = 50 %: 250 -> 12 um needs 4.4 passes, 50 -> 12 um
   2.1 and 50 -> 19 um 1.4 `[computed]`. The newly read plant route 220 -> 116 -> 58 -> 29 -> 14 ->
   2 x 6.5 um has a mean of 50.6 % over five passes [PK-S16 FT here, Table 6.2; computed]. What
   moves the count by one is whether the last pass can be light (29 to 40 % in several battery
   schedules of the catalogue) and whether the product is doubled.

4. **In the foil regime the published control variables are entry tension and speed; load is set
   for other reasons.** Position control "is useless as a consequence of the extremely high strip
   modulus"; back tension is "the most effective manipulated variable" [P4-SMS98 EX]. The
   conventional practice puts the load in a "saturation region" where reduction hardly depends on
   it; there the reachable gauge depends "essentially" on speed and less on mean tension, so the
   target gauge fixes the speed [P4-SUL86 EX]. In a plant study the entry stress was 45 to 59 MPa,
   the exit stress 34 to 50 MPa, and the load (3500 to 4900 kN on 0.84 to 1.48 m width) was kept
   high because below about 4500 kN the doubled pass creased [PK-S16 FT here; computed]. This
   supports the repository's corrected wording that "load is ineffective" is a limit, not a rule.

5. **Transitions are short in length on a foil coil but decide the set-up.** One published foil
   stock pass (0.152 -> 0.128 mm, 20 677 m) shows 46 m of acceleration and 46 m of deceleration,
   0.22 % each, and 49.5 m off gauge above 150 m/min [TM-LC20 VP, read further here; derived]. A
   ramp to 600 m/min at 1 m/s2 covers 50 m `[computed]`. By contrast, reversing steel mills
   report 2.5 % off gauge (single stand) and 1.5 to 3 % threading loss [P4-US915 EX; P4-PRITH VP],
   and for thicker strip the ramps are "up to 50 % of a full pass" [P4-ABB04 FT]. In foil the
   transient that matters is not the ramp length: it is the gauge shift with speed, the tension
   build-up, the settings made during the ramp (ironing roll, steering, shape) and the roll thermal
   state [PK-S16 FT here; P4-ABB09 FT].

6. **The speed effect is documented in sign and in mechanism, hardly in size.** Faster means
   thinner at equal settings [P4-ALC38 EX; P4-SLO EX; P4-SUL86 EX]. Three causes are named: more
   oil drawn in (lower friction), the backup-roll necks floating up in their oil-film bearings, and
   softening of the metal by bite heat [P4-HTM VP; P4-IJCA EX for the bearing]. Measured sizes
   found: 1.8 to 2.4 % thinning on a hot reversing mill ramping 10 -> 130 m/min, cut to 0.2 to
   0.5 % by a gap ramp [BF-S52 EX here; not a foil mill]; "as much as 50 per cent" thicker as an
   aluminium tandem mill slows [P4-IJCA EX, quoting an older text]. For a foil pass only the model
   curve already in the repository exists [BT-S3]. No measured foil gauge-against-speed curve was
   found.

7. **How long the roll thermal crown takes is still not published for a foil mill.** Statements
   found: "5 to 10 coils" after a roll change or long stop [P4-US121 EX, a patent, mill type not
   stated]; a foil coil takes "as long as four hours", so the thermal expansion curve of the rolls
   must be predicted from the ground curve [TM-LA36 FT here]; mills "often run test or startup
   material" that is then scrapped, and one patent pre-heats the rolls with sprays at about 95 C
   [P4-WO17 EX]; fast bending is "needed during mill acceleration and deceleration", slow zone
   cooling for the long-term roll shape [SS-S35 AB]. The three time constants of SS-S35 remain
   unread. The roll surface also changes in hours: ground steel rolls lost up to 30 % of mill speed
   in 8 to 12 h, chromed rolls about 10 % after 36 h [PK-S16 FT here].

8. **A reject taxonomy by pass exists; frequencies almost do not.** One thesis lists 27
   web-failure and surface defects of a foil plant with cause and remedy [PK-S16 FT here, ch. 6],
   one paper traces pinholes to their particles [BT-S40 EX], and the trade association catalogue
   is already in the repository. Numbers found: deep-bed filtered metal halved the break rate and
   cut pinholes from 170 to 50-60 per m2 at 6.5 um; 90 % of 36 roll changes were unplanned, for
   roll marks; passes per roll change rose from 11 to 28 [PK-S16 FT here]. A trade article puts
   final rolling and finishing scrap (slitting, foil rolling, downgraded coils) at 6 to 10 %, basis
   not stated, and the whole packaging route yield at 78 to 82 % [P4-ALC26 VP]. No scrap share by defect was found.

9. **Break rate did not rise with speed in the one plant study that looked.** Breaks per unit of
   metal fell while speed was raised 15 to 20 %; the author puts the fall down to cleaner metal,
   keeping water out and more care upstream, and concludes only that speed is not the driver; "a
   majority of web failures are a result of casting defects"; the oil temperature window was 38 to 42 C (fissures and breaks below,
   herringbone above) until the additive level was changed [PK-S16 FT here]. Chatter "generally
   occurs during acceleration or deceleration" and can break thin foil [same]. No published break
   frequency against tension, edge condition or coil phase was found.

10. **No House of Quality for a rolling process with measured or computed relationship strengths
    was found.** The QFD cases found score relationships 1-3-9 by judgement and stop at the first
    house [P4-VAV13 EX; P4-IRJ19 EX; P4-CHA EX]. The closest published analogues to a matrix "from
    sensitivities" are inside control systems: a "sensitivity model" that takes finite differences
    of process inputs to outputs to set feed-forward gains [P4-ABB09 FT], and stored
    "characteristic lines" of gauge against tension and speed per operating point [P4-SMS98 EX].
    Through-process modelling of aluminium predicts strength and grain size along a given route
    [P4-MAR04 EX] but does not design the route; the one product-first method found picks, from
    plant history, the past route that came closest to the requirement [P4-THA26 EX].

---

## Part 1. Earlier systems for pass schedules and mill set-up

### 1.1 What a level-2 set-up system contains

Two vendor descriptions were read in full. Both are vendor journals: they state structure, not
accuracy.

**System A [P4-ABB09 FT; P4-ABB04 FT]** (single-stand and multi-stand, reversing and
non-reversing, steel, aluminium and "foil rolling").

- Three parts: pass scheduling (number of passes and gauge distribution), preset (all other
  values), adaption.
- A pass is defined as "threading, rolling at constant speed, deceleration and tailout", and the
  preset "produces set-up values for threading-, rolling- and unthreading conditions, of all
  required passes".
- Inputs: entry gauge, width, entry temperature, hot-rolling gauge or last annealing gauge, grade,
  anneal type, strip profile, coil outside diameter; roll diameter, crown, taper, length and
  texture.
- Sub-models: flow stress (from tensile tests on strip "at each stage of rolling", as a function
  of deformation, rate and temperature); friction (from "work-roll roughness/texture, speed and
  pass number"); roll gap (Ford-Ellis-Bland with Hitchcock above about 5 % reduction; for
  skin-pass and foil "an online model ... tuned using a non-circular arc model based on the theory
  of Fleck and Johnson"); tension; speed; strip temperature; roll temperature and thermal
  expansion (two-dimensional, transient, "runs continuously"); flatness (finite differences:
  incoming profile, force, width, roll diameter, grinding, deflection, flattening, thermal
  expansion); roll-gap position (stand modulus as a non-linear function of force, width and
  backup-roll diameter); sensitivity model.
- Values sent to level 1: gauges, speed, tensions, force, gap position, torque, bending and
  shifting, cooling quantity. "Preset values for that coil can only be changed when the mill is
  stopped."
- Claimed result of an off-line and on-line version "in some Aluminium mills": 10 to 30 % more
  throughput, product dependent [P4-ABB04 FT]. A reference page for an aluminium tandem cold mill
  says more than 200 set-points and control parameters are preset per coil [P4-ABBREF VP].

**System B [TM-LA36 FT here; P4-IHI13 FT]** (aluminium hot, cold and foil mills; ten systems
delivered 1999 to 2006, seven of them on foil mills with 1800 to 2083 mm barrels).

- Settings: roll gap, entry and delivery tension, speed, flatness-control defaults, coolant spray
  timing and pressure, brush-roll pressure and speed.
- Models: deformation resistance, load, torque, friction coefficient, forward and backward slip,
  temperature, coiling, adaptive learning.
- Load basis: Orowan (hot), Bland and Ford (cold), **Stone's equation (foil)**.
- Level 2 "plays an important role in calculating the rolling load, calculating the strip crown
  ... and predicting the coil winding temperature"; level 1 takes over "in the feedback control
  immediately after rolling is started".
- No optimisation method is described: the pass schedule "does not rely on the experience of
  skilled operators" is all that is said [P4-IHI13 FT].

### 1.2 How the number of passes and the reduction per pass are decided

| Source | Mill, metal | Decides the pass count? | How reductions are split | Objective | Constraints named | Read |
|---|---|---|---|---|---|---|
| P4-ABB09 | reversing and tandem; steel, aluminium, foil | yes, by the envelope | maximum reduction forward from entry gauge and backward from final gauge bound an area; a path is chosen in it (figure: 4 passes, 3.3 -> 0.35 mm) | least rolling time; equal load; constant reduction; declining specific force; equal motor power | mill and drive limits; "standard practice" tables per product group; odd or even count; fixed last-pass reduction | FT (VP) |
| P4-PUC00 | single-stand, twin-roll-cast aluminium (3003) | yes, one pass saved | exit gauge of each pass from Bland-Ford at a constant load of about 800 t (7850 kN `[derived]`) | constant load | needs work hardening and "the change in friction conditions throughout the operation" | AB |
| P4-LIU10 | non-reversing aluminium cold mill | no: "sets the total pass number" | upper and lower bound per pass, an interpolation factor, a range factor | simple and adjustable | bounds per pass | AB |
| P4-WAN10 | non-reversing aluminium cold mill | not stated | dynamic programming | energy | not stated | AB |
| P4-WU26 | multi-pass thin sheet, steel | no | iterate reductions to a required ratio of stand loads, assuming load about proportional to reduction; 3 to 5 iterations | load ratio | total reduction kept | AB |
| P4-MUR04 | 5-stand tandem, steel | no | sequential quadratic programming | stay near the existing schedule; line load and motor current near ideal values | line-load bounds; motor current; reduction balance "from experience"; minimum last-stand reduction for the dull finish | EX (full text, Japanese) |
| P4-WAN00 | tandem, steel | no | genetic search from an empirical schedule | uniform power; "maximum safe level" of tension; flatness condition | roll force, torque, speed, exit gauge, "threading conditions", tension limits | EX (introduction, conclusions) |
| P4-CHE14 | 5-stand tandem, steel | no | Nelder-Mead simplex on a sum of cost functions | distance of force, power, tension and reduction from ideal values | not stated | AB |
| P4-MIR | 5-stand tandem, steel | no | nested derivative-free searches | balance of power, force and reduction; then energy and productivity | not stated | AB |
| P4-IFAC05 | tandem, steel | no | schedule made robust to scatter in strip properties before rolling; "mill balance control" shifts it slowly during rolling | robustness | not stated | EX (search summary) |
| P4-MAL07 | cluster reversing mill | yes: "minimum total number of passes and maximum rolling speed" | optimised together with a fast strip-crown model | passes, speed | thickness profile and flatness | AB (search summary) |
| P4-US630 | reversing mill (patent) | yes | total rolling time has a minimum against pass count: more passes are shorter each but add idle time between passes | time | maximum load per pass | EX (search summary) |
| P4-US368, P4-US474 | reversing mills (patents) | re-plans | later passes recomputed from the deformation resistance or gauge seen in early passes | time | not stated | EX (search summary) |
| P4-VAI16 | single-stand reversing, steel | no (8 passes given) | Taguchi trials on tensions, speed, bending from pass 2 on | gauge variation | force, motor current, reel current, speed | EX |

Remarks.

- The mechanisms found are four: (a) an envelope of per-pass maxima with a criterion, (b) a load
  or power balance for a fixed count, (c) a perturbation of the existing schedule, (d) re-planning
  from measured passes. None of the sources derives the pass count from a product property.
- **Shape rules.** A flatness or crown condition enters two sources as a cost or constraint
  [P4-WAN00 EX; P4-MAL07 AB]. For aluminium foil the shape question is moved to the roll: the
  set-up system is used off line "to determine an initial cutting curve" (ground camber) that lets
  the flatness control cope with the thermal growth over the coil [TM-LA36 FT here]. A
  crown-ratio rule per pass for foil was looked for and not found.
- One review sentence explains the thin literature on reversing mills: optimisation is less common
  there because "in reverse rolling the number of passes required is unknown" and the objectives
  interact [P4-JIM23 EX, search summary only; title not captured].

### 1.3 Tension, speed and other rules

**Tension.**

- Specific tensions are "calculated on the basis of strip thickness and yield stress of the
  material and the tension practice"; the first pay-off and last coiling tension depend on the
  treatment before and after; too little tension causes "coil slipping, unstable rolling and
  sticking during batch annealing"; reel maxima bind [P4-ABB09 FT].
- Plant values, 1145 foil, width 840 to 1480 mm [PK-S16 FT here, ch. 7.2; MPa computed]:

  | Pass | Exit stress | Entry stress | Load |
  |---|---|---|---|
  | 59 -> 29 um | 3.5 to 5.1 kgf/mm2 (34 to 50 MPa); suggested 4.6 (45 MPa) | above 5 (49 MPa); suggested 4.6 | below 400 t; suggested 360 t (3530 kN) |
  | 29 -> 14 um | 4.5 to 5.1 (44 to 50 MPa); suggested 5.0 | "rarely below 6" (59 MPa); suggested 5.0 to 5.5 (49 to 54 MPa) | 470 to 505 t; suggested 460 t (4511 kN) |
  | 2 x 14 -> 2 x 6.5 um | 3.5 to 4.0 (34 to 39 MPa) | 3.8 to 5.3 (37 to 52 MPa) by width | about 500 t (4903 kN); below 460 t "can result in creases on the mill and annealing issues" |

  At 1250 mm these stresses are forces of about 0.6 to 3.6 kN `[computed]`, which fits the
  repository's remark that the minimum controllable reel tension binds at foil gauge, not the
  maximum [P3 section 1.6].
- Against the catalogue's hard-foil strength of 1xxx alloys (minima 135 to 190 MPa [BF-S31,
  BF-S2]) the plant tensions are about 0.2 to 0.4 of the tensile strength `[derived: 34/190 =
  0.18; 59/135 = 0.44]`.
- Bounds in words: "too great a tensile force leads to the danger of tearing ... too low a mean
  tensile force leads to the occurrence of waviness" [P4-SUL86 EX]. On a reversing mill the
  first pass has a weak back tension because of the uncoiler [P4-VAI16 EX].
- Crews differed by nearly 50 % in exit stress on a pass that was new to the mill, and the
  thesis found "no methodology" behind the load settings [PK-S16 FT here]. A tension rule table
  is therefore plant practice, not a published law.

**Speed.**

- The speed model takes the smallest of: drive power (mill and reels), drive speed with the gear
  ratio, maximum exit strip temperature, and a "quality related speed limitation". If the
  coiling temperature exceeds the safety limit at full oil flow ("fire ignition (aluminum)"), "the
  rolling speed distribution over all passes is decreased" [P4-ABB09 FT].
- Foil: "the speed of the stand is increased until the strip tension has reached its control limit
  or the speed has reached a pre-selected technological limit value" [TM-LC18 VP]. Another vendor
  adds "load optimization", which keeps the tension and speed actuators in mid-range [P4-HON VP].
- Speed as a result, not a setting: at a given gauge target, lower entry tension gives higher
  speed; the listed major variables of mill speed are rewind tension, oil viscosity, reduction,
  unwind tension, hardness, roll finish, chromed against plain rolls and load [PK-S16 FT here,
  Table 7.1]. Target 700 m/min, reached about 490 (59 -> 29 um), 600 (29 -> 14 um) and 530 m/min
  (doubled); before the settings were unified 400, 498 and 466 m/min [same, Table 7.2].
- Quality limits on speed already in the catalogue: lustre (about 600 m/min last pass [PK-S1]),
  coil temperature of battery foil (450 m/min against 600 m/min [BF-S11]). New: the doubled-pass
  settings "are valid up to speeds of 500 m/min only" because of ironing-roll pressure and bounce
  [PK-S16 FT here].

**Roll roughness per pass, oil, anneals, doubling.**

- Roughness by pass group is in the catalogue (Ra 0.15-0.28, 0.09-0.17, 0.07-0.135 um for
  roughing, intermediate, finishing [BF-S11 to BF-S16]). New: the roll finish is not constant
  over a campaign (finding 7), and one plant runs chromed rolls ground to "5-7 Ra" (unit not
  printed) after plating 40 to 50 um of chrome [PK-S16 FT here].
- Oil temperature is a schedule variable with a defect window (38 to 42 C in that plant, later
  55 C after raising film strength with alcohol; the limit then was fume) [PK-S16 FT here].
- Anneals: the route descriptions found put the last recrystallisation anneal at sheet gauge and
  none inside the foil mill, as the catalogue says. Two more battery routes: 7 mm cast strip ->
  4 mm, anneal 530 C 23 h + 480 C 9 h, -> 0.6 mm, cool, -> 0.2 mm, foil roughing, intermediate
  and finishing -> 12 um [P4-SHI EX]; 6.8 mm cast strip -> 2.2 -> 0.96 -> 0.46 -> 0.26 -> 0.1 ->
  0.040 -> 0.013 mm, no anneal mentioned [P4-CHE25 EX].
- Doubling: the split pass and the doubled pass take the longest of all passes because the strip
  is longest; "although steps can be taken to speed up the split pass, the same is not true of the
  doubling pass", where "control of tension and edge quality is important if strip breakages are
  to be avoided"; a gauge, profile or flatness mismatch between the two sheets gives slip or
  buckling, "more marked as the thicknesses ... decrease" [P3-US0488 EX, read further here]. A
  second doubled pass 2 x 18 -> 2 x 10.5 um was run at loads and speeds "comparable with those for
  a conventional final pass"; worn rolls then gave repeated breaks [same]. Laboratory pack rolling
  keeps each pass below 40 % to avoid bonding [P4-NIE24 EX]; industrial doubled passes run 50 to
  54 % with separating oil (catalogue; PK-S16).

### 1.4 Adaptation from measured passes

- Measured gauges, tensions, speeds, force and torque are filtered, the model is re-run and
  "adaptive parameters are calculated to bring the predictions into agreement"; short-term
  adaption runs pass to pass, long-term coil to coil and over similar coils; product class
  changes, roll changes and long stops are handled separately. The parameters named as unknown and
  drifting are "yield stress, friction, heat transfer coefficients" [P4-ABB09 FT]. A figure shows
  adapted friction over several passes between 0.01 and 0.10 [same; axis only, no values read].
- Simplest form: multiply the load and motor-current models by measured/calculated before
  optimising [P4-MUR04 EX].
- During a pass the following passes can be recalculated "when ... an intermediate thickness was
  not reached or the material appeared to be harder than estimated" [P4-ABB09 FT].
- Foil-specific obstacle: with roll kiss the measured load is not the strip load, which "affects
  learning for roll gap calculation" [TM-LA36 FT here]. The same point appears in an old control
  patent: forces from "the edges of the rolls being in contact while the strip is in the mill ...
  cannot be used to determine gauge" [P4-WES72 EX].

### 1.5 What the authors name as limitations or as needing plant data

| Statement | Source |
|---|---|
| Grade-specific flow-stress parameters "need to be determined in close cooperation with the customer"; flow curves come from tensile tests of strip at each stage | P4-ABB09 FT |
| Yield stress, friction and heat-transfer coefficients "are not all known and vary with time" | P4-ABB09 FT |
| A theory-based aluminium model was long "avoided as it was regarded difficult to create a model that could cover the wide range of grades and sizes" | P4-IHI13 FT |
| Aluminium rolling practice is "rarely made public" | TM-LA36 FT here |
| Foil: load cell reading polluted by roll kiss; iterative gap calculation does not converge below 1 mm; thermal growth over a four-hour coil must be predicted | TM-LA36 FT here |
| Constant-load design needs the hardening law and the friction change through the schedule | P4-PUC00 AB |
| Friction "is very difficult to measure" and is held constant in the trials | P4-VAI16 EX |
| Gradient methods find local minima and depend on the start point; cost weights are set from operator judgement | P4-WAN00 EX; P4-MUR04 EX |
| The schedule is kept near the existing one so that conditions hard to write as constraints (heat scratches) stay satisfied | P4-MUR04 EX |
| "The effect of load on thin-foil rolling is not well understood by the foil rolling crews" | PK-S16 FT here |

### 1.6 Published pass schedules found by this research

The catalogue (`docs/thin-gauge-products.md`) already holds at least 13 battery-foil and 3
converter-foil gauge sequences, most with gauges only. The table adds what is new or more complete. "Measured" means logged
plant values or plant targets as the source prints them.

| Id | Product, alloy | Gauges per pass | Speeds | Tensions | Force, power | Kind | Read |
|---|---|---|---|---|---|---|---|
| PK-S16 (Table 6.2, 7.2) | converter foil 6.5 um, 1145, DC cast, width 840-1480 mm | 220 -> 116 -> 58 -> 29 -> 14 um; 2 x 14 -> 2 x 6.5 um (47.3, 50, 50, 51.7, 53.6 %) | 490, 600, 530 m/min reached on the last three (target 700); 400, 498, 466 before | see 1.3 | 360 t, 460 t, about 500 t on the last three; no power | plant targets and logged ranges | FT here |
| PK-S16 (Table 6.2) | same, 6.35 um variant | 58 -> 27 -> 13 um; 2 x 13 -> 2 x 6.35 um (53.4, 51.9, 51.2 %) | none | none | none | trial plan | FT here |
| BF-S14 = CN113385536A | battery foil 9-10 um | 250 -> 100 -> 59 -> 30 -> 15 -> 9-10 um | none | none | none | patent example | EX (already in the catalogue) |
| P4-SHI | battery foil 12 um, 1100, cast strip | 7 mm -> 4 mm (anneal) -> 0.6 -> 0.2 mm -> foil passes -> 12 um | none | none | none | route description | EX |
| P4-CHE25 | battery foil 13 um, 1100, cast strip | 6.8 -> 2.2 -> 0.96 -> 0.46 -> 0.26 -> 0.1 -> 0.040 -> 0.013 mm (68, 56, 52, 43, 62, 60, 68 % `[derived]`) | none | none | none | sampling gauges of a study; may skip passes | EX |
| P3-US0488 | household foil, 8xxx, 1310 mm | 2 x 18 -> 2 x 10.5 um (second doubled pass, 41.7 % `[derived]`) | "comparable" to a final pass | none | "comparable" | patent example | EX |
| TM-LC20 | foil stock, alloy not stated, 1045 mm | 152 -> 128 um (15.8 % `[derived]`), 20 677 m | 309-313 m/min mean; 46 m acceleration, 46 m deceleration | none | none | one logged pass | VP |
| P4-IHI13 | general | re-roll stock 0.30-0.65 mm, "nearly 50 %" each pass, doubled at 0.01 mm or less | none | none | none | vendor statement | FT |
| P4-OLU12 | sheet, 1200, four-high reversing | 7.0 -> 5.0 -> 3.4 -> 2.4 -> 1.64 -> 1.3 -> 0.78 mm | roll speed printed as 38-145 mm/s | none | 4480-4530, 4700-4750, 5100-5140, 3770-3810, 2710-2830, 2650-3730 kN ("industry") | plant values; width and roll diameter not captured | EX (Table 1) |
| P4-VAI16 | steel sheet (grade WT41), single-stand reversing, 1252 mm | 3.05 -> 2.63 -> 2.296 -> 1.992 -> 1.728 -> 1.499 -> 1.301 -> 1.128 -> 0.97 mm | 610, 279, 225, 322, 261, 391, 307, 261 m/min | entry 11 360 ... 4921 kgf, back 1800 ... 6152 kgf | 750-906 t; motor 1590-2500 A | plant schedule; roll diameter not given | EX (Table 2) |

Not found: any battery or current-collector foil schedule with tensions, forces or powers; any
foil schedule with motor power.

---

## Part 2. Transitions: threading, ramp-up, steady running, deceleration, tail-out

### 2.1 The phases and their share of a coil

- Sequence in a foil plant: set-up, acceleration to steady state, deceleration, reset; breaks
  interrupt it and each costs a short deceleration, cleaning and reset. The acceleration time is
  defined as "the time to reach a zero gauge deviation" and is used "to set the ironing roll
  pressures, check the shape of the metal and set the correct steering". The doubled pass "often
  takes in excess of 2 hours" with steady state "over 90 % of coil rolling time" [PK-S16 FT here].
- Coil length makes the difference to sheet. 5 t of 12 um foil, 1.25 m wide, is 123 km and takes
  3.4 h at 600 m/min `[computed]`; the vendor figure is "as long as four hours" [TM-LA36 FT here].
  A ramp from 1200 m/min in the listed normal stop time of 75 s [P3-M2 VP] covers
  0.5 x 20 m/s x 75 s = 750 m `[derived]`, 0.6 % of such a coil.
- For thicker strip and short coils "acceleration and deceleration phases ... make up to 50 % of a
  full pass depending on mill configuration and product" [P4-ABB04 FT].
- Threading speeds of 10 to 20 m/min and stop times are in the Phase 3 report (section 1.6).

### 2.2 The speed effect

- Definition: "for equal tensions, entry gage, and screw opening, the exit gage will be thinner at
  a higher speed" [P4-SLO EX]. Used on foil since the 1930s: "an increase in speed tending to
  increase the amount of reduction" [P4-ALC38 EX].
- Causes named: (1) oil intake rises with speed, friction falls; (2) "the roller neck will float
  in the bearing" so the rolls move together; (3) softening, with the metal in the bite said to
  reach 200 C at high speed [P4-HTM VP, a trade page; cause 2 also in P4-IJCA EX: "as the mill
  stand speed increases the backup roll will become more centered in its bearing"]. Cause 2 is a
  stand effect and is not in the repository's speed-effect description, which names the oil film
  only.
- Size, measured: head thinning of 2.4 % and 1.8 % on a four-high hot reversing mill (work roll
  860 mm) when the last pass ramps from 10 to 130 m/min; with a sixth-power gap ramp
  `y = -H/t^6 (x - t)^6 + H` it fell to 0.5 % and 0.2 % [BF-S52 EX here]. The gauge sits 2.6 m
  behind the gap. The title says cathode foil; the mill is a hot mill for foil stock, as the
  repository already notes.
- Size, quoted: gauge errors in acceleration "can range from 25 percent to around 400 percent,
  depending on the material, the thickness being rolled, and the mill characteristics" [P4-WES64
  EX; the base of the percentage is not stated in the part read]; "thickness increasing by as much
  as 50 per cent as the mill slows, and tension increasing drastically" on an aluminium tandem mill
  without compensation [P4-IJCA EX, attributed to its reference 2].
- In the saturation regime the speed effect is the gauge actuator: the limiting gauge depends
  "essentially" on speed [P4-SUL86 EX]. Steady plant data: with the same pass, lower entry
  tension needed a higher speed to hold gauge [PK-S16 FT here, Fig. 7.1, schematic].
- Roll finish moves the speed effect over a campaign (finding 7): as the rolls polish, less oil is
  entrained and the speed at target gauge drops [PK-S16 FT here].
- The model curve for 50 -> 25 um at 5 to 40 m/s is in the repository [BT-S3; benchmark BT-V4].

### 2.3 Tension transients and reel inertia

- Mechanism: during acceleration "system inertia must be accelerated consuming part of the motor
  power"; the torque "changes with coil diameter", so "an inertia compensation system is used to
  dynamically calculate inertia". For undriven rolls the acceleration torque comes through the
  web and "little can be done": tension downstream of such a roll rises during acceleration and
  falls during deceleration [PK-S16 FT here, ch. 5.4.3]. Its figures show fixed and variable
  inertia compensation current against coil diameter for a 172 inch x 0.04 inch strip line at
  100 ft/min per second, not for foil.
- Patents give the principle (fixed inertia of reel and gear, variable inertia of the coil from
  tracked diameter) and one names an aluminium foil line [P4-INE EX, search summaries]. No
  measured tension error during a foil ramp was found beyond the listing values already in the
  Phase 3 report (tension +-1.5 % steady, +-3 % accelerating [P3-M2, P3-M4 VP]).
- Tension measured directly is poor at low speed; calculated tension (torque and diameter) is
  better there; a combined loop is used on a single-stand aluminium mill [TM-LC28 EX].
- Coil build faults tied to the start: telescoping from "low coil tension, wedge metal profile ...
  or a cold-mill start-up ... incorrect rewind start"; slipping of the inner wraps
  ("clockspring") from low tension at the inside diameter, heavy oil, smooth sheet, or the ironing
  roll not in contact at the start [PK-S16 FT here, ch. 5.4.1, 6.1.3].
- Start practice on a tension-speed gauge mode: begin with a low stress target and a heavier
  gauge target, set ironing roll and steering, then raise tension, "which in turn decreases the
  gauge" [PK-S16 FT here].

### 2.4 Roll thermal state: cold start, changes, steady state

See finding 7. Further points:

- "The thermal aspect is especially important when using a work roll of large diameter and small
  cooling efficiency combined with high heat input from the roll gap (eg, in aluminum mills)";
  the roll thermal model therefore runs through stops as well [P4-ABB09 FT].
- Three thermal effects with different time constants: the short one "does not affect the thermal
  crown directly"; the medium one serves local shape, the long one overall shape [SS-S35 AB,
  already in the repository; numbers not read].
- Pre-heating: full-width hot sprays (heatant at about 95 C in one example) "build up and
  stabilize thermal crown quickly without the use of startup material"; without it "rolling mill
  startup and changeovers of material ... produce transitional periods" [P4-WO17 EX].
- After a roll change or long stop the thermal crown "gradually increases; it takes from 5 to 10
  coils to reach stable values" [P4-US121 EX, search summary of a patent; coil size and mill type
  not stated].
- Models validated on steel cold mills exist as abstracts [P4-SON13 AB; P4-LI14 AB; SS-S71 AB];
  an analytical roll and strip temperature model has aluminium cold-rolling examples [P4-TSE90 AB].
- Ends of the coil on reversing mills are colder and harder, hence thicker [P4-US455 EX, search
  summary; hot or cold not confirmed].

### 2.5 Flatness during acceleration and at the coil ends

- "Especially at the strip head and the strip tail end, high gradients of the roll force changes
  are occurring"; the shape actuators are then "pilot controlled" from the process model on a
  single-stand aluminium mill [TM-LC28 EX].
- "The bending feed forward parameter describes the dependency of force on bending" and
  attenuates disturbances "during acceleration and deceleration" [P4-ABB09 FT].
- The shape loop has a speed-dependent dead time; one paper switches the bending loop to a
  Smith-predictor mode during ramps [P4-GRI16 AB]. A finite-element study of a six-high steel
  mill proposes bending compensation by speed interval (model output) [P4-YAN25 EX].
- Foil: 2 x 6.5 um foil "is often rolled with wavy edges to prevent the material from breaking",
  target 30 I-units, accuracy within 6 I-units at steady speed [SS-S31, already in the
  repository]. No flatness record through a foil ramp was found.

### 2.6 Head and tail off-gauge length

| Statement | Value | Source |
|---|---|---|
| Foil stock pass, 152 -> 128 um, with mass-flow control | 49.5 m off gauge above 150 m/min of 20 677 m (0.24 % `[derived]`); 46 m acceleration + 46 m deceleration; 2 sigma 0.22 %, 3 sigma 0.44 % | TM-LC20 VP |
| Reversing cold mills, steel | off-gauge rate about 6.0 % (two-stand reversing), 2.5 % (single stand), 0.2 % (tandem) | P4-US915 EX (search summary) |
| Reversing cold mills, threading | yield loss 1.5 to 3 % "or more" at each coil threading; 0.6 % or more gained by head-end threading without tension | P4-PRITH VP |
| Roll-gap control package | off-gauge weight or length down by up to 50 %; yield up to +1.5 % | P4-SMSRG VP |
| Tandem steel mill, new schedule | off-gauge length reduced by 3 % | P4-MUR04 EX |
| Old practice | feedback gauge control "usually ... not turned on until the strip has reached approximately one-half speed"; "the first portion of the strip is lost" | P4-WES72 EX |

For foil the unrolled head and tail (the wraps on the spools) and the doubled-pass mismatch are
separate losses; no figure was found for either.

### 2.7 The feed-forward compensations in use

- Speed feed-forward: a gap or force trim as a function of speed, parameter from the model's
  sensitivity of force to speed [P4-ABB09 FT; TM-LC18 VP]; programmed screw or tension changes
  against speed, and a gauge-loop gain scheduled with speed because the transport delay changes
  [P4-WES64 EX; P4-WES72 EX; P4-ASA81 AB].
- Gap compensations for known stand effects: bearing oil film against speed, roll heating, roll
  wear, bending force, load-cell drift, and "the strip thickness changes when strip tension
  changes" [P4-IJCA EX]. A bending-to-gap factor of 1.6 over-compensated and was reduced to 1.0
  on the hot mill of BF-S52 [EX here].
- Entry-gauge feed-forward: on strip mills to the gap; on foil mills to back tension or speed,
  with the gain taken from stored characteristic lines for the operating point (exit gauge, speed,
  forward tension, roll diameter, lubrication) or from an on-line model; an entry deviation
  appears at the exit "directly proportional to the reduction" [P4-SMS98 EX].
- Mass-flow gauge estimate from entry gauge and the two strip speeds [TM-LC18 VP; TM-LC20 VP].
- Reel inertia and friction compensation (2.3); tension feed-forward to the coiler torque from
  entry gauge deviation [TM-LC18 VP].
- Reversing single-stand cold mills with these functions report +-1 % relative gauge error
  [P4-CNK AB, three abstracts]. Speed changes "can be taken in steps" so that gauge settles at
  each level [P4-WES64 EX].

### 2.8 Strip breaks against speed, tension and edge condition

- Speed: no rise of break rate with speed in the plant study (finding 9). A trade page says a
  conservative speed gives fewer pinholes at 6 to 9 um [P4-HTQ VP]; no data behind it.
- Tension: higher entry tension is used to slow the mill and to suppress "tension cuts" and
  "splits" (creases folded at the bite, from bad incoming shape, uneven coolant or wrong unwind
  tension); narrow coils ran at lower stress, read as more confidence against breaks [PK-S16 FT
  here]. Overload gives fine cracks and pinholes of 5 to 20 um, "few thousands" per m2 [BT-S40
  EX].
- Edges: edge cracks come "generally" from poor slit edge quality upstream "but are accentuated by
  tight edges" [PK-S16 FT here]; loose-edge targets are the countermeasure [SS-S31]. Lamination
  from hot rolling shows as a row of edge cracks in foil rolling [PK-S16 FT here].
- Metal and oil: casting inclusions (grain refiner TiB2, oxides, coarse intermetallics), filter
  aid from the oil, dust; a piece of foil falling on the strip can rupture it [PK-S16 FT here;
  BT-S40 EX; P4-IHI13 FT]. Alloy: excess Mn, Cu, Fe or Si raised work hardening and gave cuts in
  foil rolling [P4-UAC EX, search summary of two collector-foil patents].
- Vibration: chatter in ramps can break thin strip [PK-S16 FT here].
- Worn rolls gave repeated breaks in a doubled pass [P3-US0488 EX].
- Steel: break prediction from logged signals by machine learning exists [P4-CAR, search
  summaries only]; causes are grouped as feedstock, equipment, process and operation settings. A
  paper on speed and breaks in steel rolling was seen by title only [P4-PMC].

### 2.9 What interacts with what, by phase (literature view)

Strength: **S** strong (a number or several independent sources), **M** medium (one source or
words only), **W** weak or indirect.

| Phase | Interaction | Direction and size | Strength | Sources |
|---|---|---|---|---|
| Threading | gap position preset <- stand modulus (force, width, backup-roll diameter), roll thermal state | wrong preset = off-gauge head or threading stop | M | P4-ABB09 FT |
| Threading | rewind start, tension at inner wraps -> telescoping, clockspring | words | M | PK-S16 FT here |
| Threading | head threading without tension -> yield | 1.5-3 % loss per threading (steel reversing) | M | P4-PRITH VP |
| Ramp-up | speed -> friction and film -> gauge | thinner with speed; 1.8-2.4 % (hot mill, 10 -> 130 m/min) | S in sign, W in size for foil | P4-ALC38, P4-SUL86, BF-S52 |
| Ramp-up | speed -> bearing oil film -> gap | rolls close with speed | M | P4-IJCA EX; P4-HTM VP |
| Ramp-up | speed -> force -> roll deflection -> flatness | bending feed-forward needed | M | P4-ABB09 FT; SS-S35 AB; TM-LC28 EX |
| Ramp-up | acceleration -> reel inertia torque -> tension -> gauge (foil) | tension +-3 % against +-1.5 % steady (listing) | M | PK-S16 FT here; P3-M2 VP |
| Ramp-up | speed-dependent transport delay -> gauge and shape loop stability | gain or mode scheduled with speed | M | P4-ASA81 AB; P4-GRI16 AB |
| Ramp-up, ramp-down | passing through chatter speeds -> marks, breaks | words | M | PK-S16 FT here |
| Steady | entry tension <-> speed at target gauge | lower tension = higher speed; +15-20 % speed from unified settings | S (one plant) | PK-S16 FT here |
| Steady | roll polishing over hours -> oil entrainment -> speed at gauge | -30 % in 8-12 h (steel rolls), -10 % after 36 h (chromed) | S (one plant) | PK-S16 FT here |
| Steady | bite heat -> roll thermal crown over a 2-4 h coil -> profile, flatness | words; 5-10 coils after a change (patent) | M | TM-LA36 FT here; P4-US121 EX |
| Steady | oil temperature -> film thickness and strength -> ladder cracks or herringbone | window 38-42 C in one plant | S (one plant) | PK-S16 FT here |
| Steady | speed, oil flow -> coil temperature -> fire limit, properties | speed cut over all passes if the limit is exceeded | M | P4-ABB09 FT; BF-S11 |
| Steady | load in doubled pass -> creases | below about 4500 kN creases | M (one plant) | PK-S16 FT here |
| Ramp-down | as ramp-up, reversed: thicker, tension rises | "as much as 50 per cent" thicker uncompensated (tandem, quoted) | W | P4-IJCA EX |
| Tail-out | loss of back tension at the tail; unrolled tail | no number for foil | W | P4-ABB09 FT (phase named only) |
| Between passes | coil cooling time, storage -> strength, elongation | catalogue: elongation decay above 90 C coil temperature | M | PT-T1, PT-T2; P4-SHI EX |
| Between passes | profile, gauge and flatness mismatch of the two sheets -> doubled pass slip, buckling | words | M | P3-US0488 EX |

---

## Part 3. Rejects after each pass

### 3.1 Taxonomy by where a defect arises and where it is found

Sources: PK-S16 FT here (chapter 6, with cause and remedy), BT-S40 EX, the trade catalogue
already in the repository [PK-S7, SS-S66], two trade lists [P4-AMD VP; P4-HTQ VP]. "Model" means
a physical quantity the tool could compute and compare with a limit; "rule" means only a check of
a setting against a practice range.

| Defect | Arises | Found | Published cause | Acceptance (where published) | Model or rule |
|---|---|---|---|---|---|
| Pinholes (random) | casting (inclusions), oil (filter aid, fines), dust; opened by rolling at thin gauge | light box after separating; on-line at the slitter | TiB2, oxides, silicates, MgO, coarse intermetallics, aluminium fines and edge burr; matt-side valleys; overload cracks | counts per m2 by gauge (catalogue tables; P4-MUR06) | rule (gauge against class; cleanliness as input); no predictive model |
| Roll holes, roll marks (periodic) | any pass after a foreign body or a break damaged a roll; ironing or bridle roll | strobe light on the mill; light box | damaged roll surface | none allowed in barrier foil; "full coils scrapped" | rule (pitch = roll circumference identifies the roll; the repository has this) |
| Off-gauge head and tail, gauge bands | ramps, threading, tension or speed loop hunting | exit gauge, coil report | speed effect, delay, tension | +-3 to +-5 % classes (catalogue); in-gauge length share | model (speed and tension sensitivities, ramp length) |
| Cross-profile, crown mismatch | stock, ground camber, thermal crown | scanning gauge, coil build | roll shape | wedge and crown limits of the stock | model (roll stack) |
| Edge wave, centre buckle, quarter buckle, creases | every pass; creases at doubled pass with low load | shapemeter, visual, coil | roll shape, thermal crown, incoming shape | wave height classes (catalogue) | model (stack, thermal crown, buckling) |
| Splits, tension cuts | foil passes | break | wrinkle folded into the bite; heat with bad shape; unwind tension | break | rule with model inputs (entry flatness, tension) |
| Web break | mostly final single and doubled pass | mill stop | inclusions; edge cracks with tight edges; ladder cracks; chatter; gauge spike; loss of tension | break rate per mass | rule; margin of tension against strength is computable |
| Edge cracks | slitting or trimming upstream; laminations from hot rolling | visual, breaks | slit edge quality, tight edges | burr limits (catalogue) | rule; edge tension from the stack is computable |
| Herringbone | any cold or foil pass, mainly at the edges | visual, bright side | local lubrication breakdown: oil too thin or weak, reduction too high | "severe" forbidden | rule (film ratio, reduction limit); the repository has a rule |
| Ladder (transverse fissures) | thin foil with too thick and strong a film | visual, then breaks | oil pockets burst the web; oil too cold or viscous | break | rule (oil temperature window) |
| Chatter marks | ramps mostly | visual, gauge | stand resonance, film breakdown, wrong load, tension, speed | none stated | model (the repository's chatter screen) plus rule on ramp speeds |
| Rolled-in dirt, rolled-in metal, slivers, dross | hot and cold rolling, handling | visual; later holes or laminations | contamination, pick-up, scalping | none stated | rule only |
| Mill lines | going narrow to wide without roll change | visual | edge wear marks on the roll | visual | rule (width sequence) |
| Broken matt, streaky matt, gloss difference | doubled pass | visual after separating | separating oil too little or uneven; low roughness of the previous pass; unequal gauge, roughness or tension of the two sheets; local flatness | visual | rule only |
| Grain streaking | casting; shows after rolling | matt side | coarse elongated grains | visual | rule (reduction since last anneal) |
| Tension lines | below 15 um | visual | tension, roll roughness, air entrainment | "severe" forbidden | rule; candidate model already listed in the gap study |
| Telescoping, stepouts, bridging, clockspring, coil ridges | winding, start of the coil | coil | tension profile, wedge, oil carry-over, ironing-roll vibration, eccentric core | coil build limits | model in part (winding), else rule |
| Water stain, oil stain, sticking, poor wettability | compressed air, coolant carry-over; anneal | visual; water-brush or dyne test | water on strip; too much oil or too tight a coil at anneal | wettability class or dyne value (catalogue) | rule only |
| Property out of range (strength, elongation) | total reduction, coil temperature, storage; anneal | tensile test | work hardening, recovery in the coil, grain size against gauge | minima by gauge band (catalogue) | model in a light form (hardening law, temperature rule) |

### 3.2 Published loss and frequency figures

| Figure | Value | Source |
|---|---|---|
| Whole packaging route, slab to finished packaging | yield 78 to 82 %; scrap by stage: slab preparation 5-7 %, hot rolling 6-8 %, cold rolling 3-5 %, final rolling and finishing (slitting, foil rolling, downgraded coils) 6-10 %, conversion 2-4 % | P4-ALC26 VP |
| Roll changes for roll marks | 36 changes in the trial, 90 % unplanned; 11 passes per change with cake-filtered metal, 28 with deep-bed filtered; 1 h per unplanned change, about 228 h per year | PK-S16 FT here |
| Full coils scrapped for roll marks | at least 12 per year, expected to halve | PK-S16 FT here |
| Break rate | more than 50 % lower with deep-bed filtered metal over 10 weeks; axis of the chart 0 to 0.14 breaks per unit (unit read as breaks per "mevil" or per 100 kg; not resolved) | PK-S16 FT here |
| Pinholes, 6.5 um | 170 per m2 (cake filter) against 50-60 (deep bed); "typical ... several hundred"; 12-36 (steel rolls) against 24-48 (chromed) in six samples | PK-S16 FT here |
| Roll campaign | chromed rolls: 2.5 changes per week, later 1.5 | PK-S16 FT here |
| Off-gauge and threading | see 2.6 | |
| Defect manual of a foil plant | 140 defects described; breaks in the last pass at 6.35 um were the case study | P4-LOR07 AB |

Not found: a Pareto of foil scrap by cause; the share of breaks by coil phase; any figure for
battery foil.

---

## Part 4. Product requirement to process value: sensitivities

Only what the catalogue does not hold. A slope is given where a source allows one.

| Product value | Process value | Published link | Size or range | Source | Read |
|---|---|---|---|---|---|
| Thickness (mean) | rolling speed | faster = thinner at equal load and tension | 1.8-2.4 % for 10 -> 130 m/min on a hot mill; foil: sign only | P4-ALC38; P4-SUL86; BF-S52 | EX |
| Thickness (mean) | entry (back) tension | "most effective" variable in foil | no slope published; characteristic lines are plant data | P4-SMS98 | EX |
| Thickness (mean) | load | foil: weak in the saturation region, by choice of operating point | no number | P4-SUL86; PK-S16 | EX; FT here |
| Thickness tolerance | control functions | reversing cold mills with ramp compensation | +-1 % relative | P4-CNK | AB |
| Thickness tolerance | mass-flow control, foil stock 128 um | in-gauge share | 99.76 % above 150 m/min; 2 sigma 0.22 % | TM-LC20 | VP |
| Thickness tolerance | best quoted | "min thickness tolerance" of cold mills | 0.5 to 1.0 % | P4-ABB04 | FT (VP) |
| Thickness tolerance | entry gauge deviation | passes through in proportion to the reduction | relative deviation about kept `[derived from the quoted sentence]` | P4-SMS98 | EX |
| Tensile strength | total cold reduction | temper names by reduction | H18 about 80 %, H19 about 90 % reduction | P4-AG | VP (teaching slides) |
| Tensile strength | strain beyond full hard | stage IV hardening continues at a low, about constant rate | about 50 MPa per unit true strain (5182 can-end stock); foil strains reach 6 to 7 | P4-POO11 | EX |
| Tensile strength | total strain, 1100 battery foil | 6.8 mm -> 13 um (true strain 6.3 `[derived: ln(6.8/0.013)]`) | 250 MPa, 3.5 % | P4-CHE25 | EX |
| Tensile strength, elongation | process change against property decay, 1100, 12 um | improved route after 5 days against degraded product | 263.8 +- 3.7 MPa and 6.4 +- 0.4 % against about 252 MPa and 3.5 % `[derived: 263.8 - 11.8; 6.4 - 2.9]` | P4-SHI | EX |
| Tensile strength | plant against laboratory rolling | plant-rolled flow stress lies below laboratory-rolled (bite heating); cold-rolled sheet can soften at room temperature | no number in the part read | P4-POO11 | EX |
| Elongation, strength (O temper) | grain size against gauge | strong fall when grain size exceeds one fifth of the foil gauge | threshold 0.2 | P4-EKS94 | EX |
| Hard-temper minimum by alloy (sheet) | alloy | H18 minima: 1050 110, 1235 138, 1200 140, 1100 150, 8011 175 MPa | one producer's table | P4-NAL | VP |
| Pinholes | gauge | allowed count falls steeply with gauge | 423 / 211 / 85 / 21 / 0 per m2 (average) at 7 / 9 / 13 / 18 / 25 um; log-log slope -3.1 between 7 and 18 um `[computed]`; the catalogue's GB/T 3198 ultra-high grade gives -5.4 between 6 and 10.5 um `[computed from PK-S14]` | P4-MUR06 | EX |
| Pinholes | metal filtration | 170 -> 50-60 per m2 at 6.5 um | factor about 3 | PK-S16 | FT here |
| Pinholes | roll surface | chromed 24-48 against steel 12-36 per m2 (six samples) | not significant against "several hundred" typical | PK-S16 | FT here |
| Pinholes | load per pass | overload cracks the bright surface | thousands per m2, 5-20 um | BT-S40 | EX |
| Pinholes | cumulative reduction around a hard particle | interface opens above 38 % | already in the catalogue | TM-LB15 | EX |
| Surface roughness | roll roughness | foil roughness about equals roll roughness after one pass | already in the catalogue | PK-S3, PK-S27 | |
| Surface roughness, brightness | reduction per pass | below 25 to 35 % reduction the foil Ra is governed by oil pits | threshold only | P4-PIT | EX (search summaries of patents) |
| Surface roughness, brightness | oil viscosity, roll Ra | window for a litho final pass: roll Ra 0.2-0.5 um, oil 1-6 cSt; pits rise at both ends | window only | P4-PIT | EX |
| Brightness | speed, viscosity, reduction | more oil pits with higher speed, higher viscosity, lower reduction per pass | sign only (copper foil patent) | P4-PIT | EX |
| Brightness | oil temperature | below 38 C duller surface with fissures; above 42 C herringbone | one plant | PK-S16 | FT here |
| Adhesion of electrode coating | foil Ra both directions | Ra below 0.15 um along the rolling direction failed the peel limit of 2.0 N/25 mm (1.93, 1.98) | window 0.15-2.0 um, ratio 0.5-1.5 | P4-US974 | EX (Table 1) |
| Adhesion, wettability | residual rolling oil (hard foil) | window 50-1000 ug/m2; as rolled 150-1000 ug/m2; 894 -> 2.79 N/25 mm, 38 -> 2.27 N/25 mm at equal Ra | slope small inside the window | P4-US974 | EX (Table 2) |
| Wettability (hard foil) | storage time | dyne value "will decay with storage time": 32 needed after rolling for 31 at use | 1 dyn/cm allowance | BF-S14 = CN113385536A | EX |
| Wettability (annealed foil) | anneal | oil about 10 mg/m2 before, about 1 mg/m2 (as carbon) after; wettability trades against unwinding | two points | SS-S74 | EX (search summary here) |
| Flatness | control | 6 I-units at steady speed on 2 x 6.5 um with a 30 I-unit loose-edge target; below 10 I-units with staged cooling on a 1400 mm mill | two plants | SS-S31; P4-ZHA06 | EX; AB |
| Productivity | final gauge | 6.5 -> 6.0 um at equal speed: +7.5 % rolling time as printed; 8.3 % `[computed]` | | PK-S16 | FT here |
| Productivity | settings | unified tension, load and oil temperature: +15 to 20 % speed | one plant | PK-S16 | FT here |
| Roll life | metal cleanliness | 11 -> 28 passes per roll change | one plant | PK-S16 | FT here |

What the table shows: slopes exist for pinholes against gauge (as allowances), for strength
against strain (one alloy family, not foil alloys), and for a few before-and-after plant changes.
Most links are a sign, a threshold or a window. A relationship matrix built from the literature
alone would be filled mostly with signs.

---

## Part 5. Product-first or inverse approaches already tried

**Through-process modelling (TPM) of aluminium.**

- European projects chained casting, homogenisation, hot rolling, coil cooling, cold rolling and
  annealing models to predict microstructure and properties [P4-HIR06 AB; P4-HIR00 AB]. A paper
  from that work uses "cold rolling of foil" as one of two examples and lists "current knowledge
  gaps in theory and modelling capability" [P4-CRU06 AB; the gaps were not read]. A book from the
  projects has a chapter on foil requirements and the route for 1200 foil [P4-HIRB, contents
  only].
- A worked case on 3103 sheet: yield strength after hot rolling 110 MPa predicted against 107
  measured; after two cold passes 4.2 -> 2.1 mm about 200 against 195 MPa; soft grain size 17
  against 23 um. The authors state that the models have "several tuning parameters" fitted on
  laboratory tests of that alloy, and that the through-thickness grain size and its drop between
  two hot gauges were not reproduced [P4-MAR04 EX].
- A recent chain for 6xxx alloys reduces a three-dimensional finite-element cold-rolling model to
  plane strain for multi-pass work and compares forces with industrial schedules [P4-PAC24 EX,
  abstract and introduction].
- All of these run forward along a given route.

**Goal-driven selection.**

- A data-based chain for can stock defines requirements (gauge 0.243 mm, proof stress 283 MPa,
  uniform and low earing), scores every past production run with an evaluation function and
  returns the best past route: "model-free and gradient-free" [P4-THA26 EX]. It needs the plant's
  production history.
- The envelope method of finding 1 is goal-driven for gauge only.
- No inverse design of a foil schedule from product properties was found. No digital twin of a
  foil mill with published content was found (search terms in Part 8).

**QFD and House of Quality.**

- Method papers: four cascaded phases (product planning, part deployment, process planning,
  production planning); the relationship matrix is filled from "expert engineering experience,
  customer responses, and tabulated data from statistical studies or controlled experiments"; the
  roof holds the interactions between the technical measures [P4-HBR EX; P4-CHAN EX].
- Steel rolling: one case, hot-rolled plate, five customer statements, relationships scored 1-3-9,
  first house only [P4-VAV13 EX]. The engineering characteristics it lists ("cutting", "control of
  charge", "heat treatment") are process steps, not measurable values.
- Aluminium: cases on cookware made from sheet and on a small roll machine, not on rolling
  [P4-IRJ19 EX; two more seen as abstracts]. A two-phase study on profile products links
  requirements to "external" and then "internal" properties and passes the first house's result
  on as the weights of the second [P4-CHA EX].
- A related tool from plant maintenance practice: a "QA matrix" that sets final quality
  characteristics against facility conditions to place the checks per machine [P4-QAM EX, one
  sentence of a book].
- What did not work, in the authors' own words: nothing is reported as failed. The cases do not
  test their matrices against data.

---

## Part 6. Checkable data for a pass-count or schedule calculator

| Case | What is given | What is missing | Use |
|---|---|---|---|
| PK-S16: 1145 foil, 220 um -> 2 x 6.5 um, five passes | gauges; for the last three passes load, entry and exit stress, reached speed; width range; oil temperature; roll finish class | work-roll and backup-roll diameters, cambers, oil viscosity unit, flow curve, power | pass count and reduction split; order of magnitude of load (2.8 to 3.9 kN per mm of a 1250 mm strip `[computed]`); tension rule |
| TM-LC20: 152 -> 128 um, 1045 mm, 20 677 m | speed, ramp lengths, gauge statistics | alloy, load, tension | ramp length and off-gauge share of a transition model |
| P4-OLU12: 1200 sheet, 7 -> 0.78 mm, six passes | gauges, loads | width, roll diameter, tensions (to be read from the paper) | sheet-gauge load balance; the loads are near constant (4500 to 5100 kN) in the first three passes, a constant-load practice |
| P4-VAI16: steel, 3.05 -> 0.97 mm, eight passes | gauges, tensions, loads, motor current, speeds, width | roll diameter, grade data | structure of a reversing schedule: tension and speed per pass |
| BF-S52: hot reversing mill | speed step and thinning before and after compensation | load, gauges per pass (units inconsistent in the paper) | form of a speed-effect compensation only |
| Already in the repository | foil bite theory case and mill point [BT-S1], 50 -> 25 um speed sweep [BT-S3], 5052 three passes [SS-S70], foil kiss case [P3-MAS83] | see the gap study, section 7.2 | bite and stack checks |

No published case has inputs complete enough to run a foil schedule and compare force and power.
The best available check of a pass-count calculator is against the gauge sequences (at least 16 in
the catalogue, 2 more here); the best check of a tension and load rule is the PK-S16 table.

---

## Part 7. What this means for a product-first calculator

Candidate building blocks, ranked by how well the literature supports them.

| Rank | Building block | Literature support | Needs as input | Not supported by any source found |
|---|---|---|---|---|
| 1 | **Pass-count envelope.** Largest allowed reduction per pass forward from the stock and backward from the product; feasible count and split inside; one criterion picks the path (equal load, equal power, falling force, least time). | Strong: described in full by one vendor; the criteria recur in six papers | flow curve by alloy and prior strain; friction per pass; mill limits; practice limits per product group (maximum reduction, last-pass reduction, odd or even count) | which criterion suits foil; any validation of the envelope on a foil mill |
| 2 | **Phase list per pass.** Threading, ramp-up, steady, ramp-down, tail-out as separate set-up states with their own values and checks. | Strong as structure (two vendor papers define a pass this way) | threading speed, ramp rates, gauge position, reel data | numbers for foil ramps other than one logged pass |
| 3 | **Speed as the minimum of limits.** Drive power, drive speed, strip and coil temperature, quality limit (lustre, ironing roll, chatter), tension control range. | Strong as structure; numbers from the catalogue and one plant | motor curves, oil flow, coil temperature limit by product | a published quality-speed limit for battery foil other than the coil-temperature patents |
| 4 | **Regime switch at foil gauge.** Gauge set by entry tension and speed; load set for flatness, creases and kiss; closed gap. | Strong in words (patents, thesis, vendor); weak in numbers | the tool's own bite sensitivities; roll finish; oil | measured gauge-against-speed or gauge-against-tension curves for foil |
| 5 | **Reject rule base per pass.** Each defect with the pass where it can arise, the driver values, and "model" or "rule". | Strong as taxonomy (Part 3); weak in frequencies | product class, gauge, roll and oil state, metal cleanliness class | probabilities; scrap shares by cause |
| 6 | **Tension rule table.** Entry and exit stress by pass type as a share of strength, with reel minimum and maximum. | Medium: one plant table, vendor wording, listing limits | strength after each pass; reel torque range | a published rule; values for battery foil |
| 7 | **Transition sensitivities.** Gauge shift per speed step (film, bearing, softening), tension error from inertia, bending needed against force. | Medium in mechanism; weak in size | friction closure, bearing type, reel inertia, stack model | sizes for a foil mill; share of each of the three speed-effect causes |
| 8 | **Property block.** Strength from true strain since the last anneal plus a coil-temperature rule; grain-size-to-gauge rule for soft foil. | Medium: stage IV rate for one alloy, two battery-foil end points, the 1/5 rule | hardening parameters by alloy; last anneal gauge; coil temperature | hardening curves of 1235, 1100, 8011, 8021 to strain 6; a time-temperature limit (as the catalogue already says) |
| 9 | **Roll thermal trajectory.** Thermal crown over a multi-hour coil, after a roll change, after a stop; ground camber chosen for it. | Medium in words; no numbers | the tool's roll thermal model; spray data; coil length | time constants and crown sizes for a foil mill |
| 10 | **Adaptation hook.** Friction and flow-stress multipliers learned pass to pass and coil to coil. | Strong that it is needed; the method is simple | measured force, torque, slip, gauges per pass | how to learn under roll kiss |
| 11 | **Surface, wettability and pinhole rules.** Windows and thresholds only. | Rule level | roll Ra, oil viscosity, reduction, residual oil, gauge class | any regression of gloss, dyne or pinhole count on process values |
| 12 | **House of Quality cascade with sensitivities.** | Not supported as such: the QFD cases use judged 1-3-9 scores; the nearest analogues are the control-system sensitivity model and stored characteristic lines | the tool's own finite differences per operating point | a published rolling HoQ with numeric relationships or a roof; any validation of one |

Consequences for the three houses.

- **House 1 (application needs x foil properties)** can be filled from standards and customer
  practice already in the catalogue. The literature adds two links that are not in standards:
  coating adhesion against Ra in both directions and against residual oil [P4-US974], and the
  storage decay of dyne value [BF-S14].
- **House 2 (foil properties x per-pass process values)** is where the literature is thinnest in
  numbers (Part 4). The relationship strengths would have to come from the tool's sensitivities;
  the literature can give signs, thresholds and, in a few cells, a check value.
- **House 3 (process values x mill set-up and control)** matches what level-2 systems do. The
  roof (interactions) is Part 2.9; the published pattern for computing the cells is finite
  differences around the operating point [P4-ABB09 FT], re-done per operating point because the
  lines differ with gauge, speed, tension, roll diameter and lubrication [P4-SMS98 EX].
- **The pass count** is not a property-driven result in any source. It follows from stock gauge,
  final gauge and the practice reduction, with single or doubled finish and a light or full last
  pass as the discrete choices (finding 3).

---

## Part 8. Looked for and not found

Search terms are given so that the search can be repeated. Bibliographic terms only were used.

1. **A published pass-schedule calculator or optimiser for an aluminium foil mill**, with
   method. Terms: "aluminium foil rolling pass schedule optimization model reduction distribution
   speed tension", "foil mill pass schedule speed tension rolling force table um". Found only
   vendor descriptions and three abstracts for cold mills.
2. **A battery or current-collector foil schedule with tensions, forces or powers.** Terms:
   "aluminium foil rolling patent pass schedule table unwinding tension coiling tension rolling
   speed rolling force each pass battery foil 12 um". Gauges only.
3. **A crown-ratio or shape rule per pass for foil schedules.** Terms: "pass schedule optimization
   cold rolling crown ratio OR flatness constraint reversing mill". One cluster-mill abstract.
4. **Measured gauge against speed for a foil pass** (the speed effect in micrometres per m/s).
   Terms: "aluminium foil rolling speed effect acceleration deceleration gauge deviation
   compensation tension speed AGC head tail off-gauge length". Sign and mechanisms only.
5. **Head and tail off-gauge length for foil** beyond one vendor record. Terms: "cold rolling
   reversing mill head end tail end off-gauge length metres percent of coil yield loss".
6. **Tension error during a foil ramp, measured.** Terms: "coiler reel tension control inertia
   compensation acceleration tension deviation percent foil mill". Principle patents only.
7. **Thermal-crown time constants and sizes on an aluminium cold or foil mill, measured.** Terms:
   "aluminium cold rolling mill work roll thermal crown time to steady state start-up cold rolls
   thermal camber minutes coils", "measured work roll thermal crown evolution aluminium cold
   rolling mill crown in micrometres versus rolling time". One patent ("5 to 10 coils"). Two
   theses that may hold measurements could not be opened (hosts below).
8. **Flatness recorded through a foil-mill acceleration.** Terms: "flatness control during mill
   acceleration cold rolling roll force change bending feedforward thermal crown aluminium foil
   mill threading flatness".
9. **Break frequency against speed, tension, edge condition or coil phase.** Terms: "aluminium
   foil rolling strip breaks causes statistics speed tension edge cracks break rate foil mill",
   "strip break cold rolling causes statistics prediction acceleration deceleration phase share of
   breaks". One plant study (no rise with speed); nothing by phase or tension.
10. **Scrap or yield loss of a foil plant by cause.** Terms: "aluminium foil defects
    classification pinholes web breaks causes by process stage yield loss recovery percent foil
    plant". One trade article by process stage.
11. **Regressions for House 2 cells:** gloss or reflectance against roll roughness, speed and oil
    viscosity for aluminium foil; dyne value against residual oil; pinhole count against gauge for
    one stock. Terms: "aluminium foil rolling surface brightness gloss versus work roll roughness
    rolling speed oil viscosity oil pits quantitative study", "aluminium foil wettability dyne
    level residual rolling oil annealing temperature time degreasing mg/m2". Patent windows and
    allowance tables only.
12. **Hardening curves of foil alloys to true strain 6** (1235, 1100, 8011, 8079, 8021). Terms:
    "work hardening curve AA1235 AA1100 AA8011 foil stock tensile strength versus cold rolling
    reduction 90 95 99 percent H18 H19". End points and temper tables only.
13. **QFD or House of Quality applied to a rolling process with data-based relationship
    strengths.** Terms: "quality function deployment house of quality applied to rolling mill
    process aluminium foil or steel strip", "QFD house of quality cold rolled steel sheet OR
    aluminium sheet process parameters relationship matrix case study".
14. **Digital twin or inverse schedule design of a foil mill.** Terms: "digital twin OR inverse
    design OR goal-driven rolling schedule aluminium foil mill OR cold rolling process design from
    product requirements backward planning".
15. **A complete, runnable foil case with measured force and power** (Part 6).

**Hosts that could not be opened from this session** (name resolution refused; the search reader
returned extracts for some): `spiral.imperial.ac.uk` (a 1975 thesis on shape control that may
hold thermal-camber measurements), `orca.cardiff.ac.uk` (a 2012 engineering doctorate and the
strip-break papers), `www.mdpi.com`, `link.springer.com`, `www.osti.gov`, `ufascience.com`,
`pmc.ncbi.nlm.nih.gov`. They would have to be allowed in the session's network settings.

---

## Part 9. Where this reading contradicts or qualifies the repository's documents

1. **Doubled final pass speed of the converter-foil record.** `docs/thin-gauge-products.md`,
   converter foil, "Final pass": "Speed, doubled final pass: 490-700 m/min [PK-S2, PK-S16]. 700
   m/min in the PK-S2 schedule; Alcoa Yennora target 700 m/min, actual about 490-600 m/min
   [PK-S16]." In the thesis the 490 and 600 m/min belong to the two single-sheet passes (59 -> 29
   and 29 -> 14 um); the doubled pass reached about 530 m/min (466 m/min before the settings were
   unified) [PK-S16 FT here, Table 7.2 and section 7.3]. The same line under "Rolling route and
   schedules" ("target 700 m/min, actual about 490-600 m/min") is right for the three passes
   together.
2. **Oil temperature of the same record.** Same document: "coolant viscosity 1.9 (unit not shown),
   38-55 C". The thesis gives 38 to 42 C as the working window set by two defects and 55 C as the
   value reached only after the additive level was changed; its Table 7.2 prints ">45 C" [PK-S16
   FT here, 6.2.1 and 7.2.4]. A qualification, not an error.
3. **The schedule of that record is longer than recorded.** The catalogue's "PK-S16 Alcoa Yennora
   1145, 29 um -> 2 x 6.5 um" has two steps. The thesis prints the route from 0.22 mm in five
   passes with reductions, and a 6.35 um variant [PK-S16 FT here, Table 6.2]. Its read status in
   the catalogue ("abstract_or_snippet") and the note that the host was outside the allowed
   domains no longer hold for this session.
4. **The cause of the speed effect.** `docs/thin-gauge-products.md`, "Closed gap": "speed the
   coarse control (the 'speed effect', through oil-film hydrodynamics)". Two sources add a stand
   cause, the backup-roll necks rising in their oil-film bearings with speed, and one adds metal
   softening by bite heat [P4-IJCA EX; P4-HTM VP]. The repository's speed sensitivity rests on
   the friction slope alone; on a mill with oil-film bearings the measured speed effect would
   contain a part the bite model cannot give.
5. **"Roll force is ineffective below about 50 um" as a trade statement.** Supported in its
   corrected form (a limit, not a rule): the load-insensitive region is described as a chosen
   operating point, and a mill can be run below it [P4-SUL86 EX]; the plant still set and argued
   about loads of 3500 to 4900 kN at 29 to 6.5 um, with a lower bound from creasing [PK-S16 FT
   here].
6. **BF-S52.** The catalogue's note that it "describes a hot mill" despite its title is confirmed
   by the mill data (work roll 860 mm, 250 m/min maximum, 25 000 kN) [BF-S52 EX here].
7. **Gap study, section 7 headline** ("There is no public dataset of an aluminium foil mill"):
   still true. PK-S16 gives plant settings and bar charts, not a dataset.

---

## Sources

Ids of earlier reports are listed where this research read more than the earlier report.

### Read further than before (earlier ids)

| id | reference | URL | read here |
|---|---|---|---|
| PK-S16 (= PT-T3) | Mansell M. (2007) "A study of thin-foil rolling and the development of an Al-Fe-Mn-Si light gauge foil alloy", PhD thesis, University of Technology Sydney | https://opus.lib.uts.edu.au/handle/10453/44028 | FT of contents, chapter 5.4 (tension, torque, inertia), chapter 6 (web failure), chapter 7 (steady-state speed variables); OCR text of a scan, figures not legible |
| TM-LA36 | Sato K. (2009) "Mill setting calculation system for aluminum rolling mill", IHI Engineering Review 42(1):50-53 | https://www.ihi.co.jp/en/technology/techinfo/contents_no/__icsFiles/afieldfile/2023/06/18/7cf1a559f1a1c3adb06d539ffe29c98f.pdf | FT, all four pages |
| BF-S52 | Zuo X., Lv Z. (2024) "Process optimization method for reducing the thickness difference of cathode foil for power batteries", Metals 14:156 | https://doi.org/10.3390/met14020156 | EX: sections 1 to 3.2 through a search reader |
| TM-LC20 | Metals-Tech, "Mass flow control improves aluminium foil rolling quality" | https://www.metals-tech.com/mass-flow-control-improves-aluminium-foil-rolling-quality/ | VP, long extract with the tables |
| TM-LC18 | ABB, "Technological controls for cold rolling processes" (brochure) | https://library.e.abb.com/public/04580d2383cc4b53b8573d1bb8eda2e8/Technological_Controls_for_Cold_Rolling_Mill_190815_LowRes.pdf | VP, extract (gauge-control modes, foil speed-tension optimisation) |
| TM-LC28 | Zhang F., Wang X., Zong S., Xiang X. (2016) "Research and application of computer control system for aluminium single-stand 4-high cold rolling mill", IET J. Eng. | https://doi.org/10.1049/joe.2016.0182 | EX (introduction, control functions) |
| P3-US0488 | US 2004/0088840 A1, "Aluminium foil rolling method" | https://patents.google.com/patent/US20040088840A1/en | EX (background, embodiment, example) |
| BT-S40 | Keles O., Dundar M. (2007) "Aluminum foil: its typical quality problems and their causes", J. Mater. Process. Technol. 186:125-137 | https://doi.org/10.1016/j.jmatprotec.2006.12.027 | EX (figure captions and passages of a repository copy) |
| SS-S31, SS-S35, SS-S71, SS-S74, BT-S3, BF-S14, TM-LB15 | as listed in the gap study and the catalogue | | abstracts or extracts seen again; no upgrade except SS-S74 (search summary of the adhesion paper) |

### New sources

| id | reference | URL or DOI | read |
|---|---|---|---|
| P4-ABB09 | Feldmann F., Gerdau M., Vollmer A. (2009) "Rolling models: adaptive setup models for cold rolling mills", ABB Review 1/2009:43-48 | https://library.e.abb.com/public/77efb4c9677e46c5c125759100274942/43-48%201M924_ENG72dpi.pdf | FT, all six pages (vendor journal) |
| P4-ABB04 | Kroll A., Vollmer A. (2004) "Industrial IT for cold rolling mills", ABB Review 4/2004:44-49 | https://library.e.abb.com/public/76bffa60a31d625cc1256f57004df84c/44-49%204M891.pdf | FT, pages 45-48 (vendor journal) |
| P4-ABBREF | ABB reference page, aluminium tandem cold mill automation | https://new.abb.com/metals/abb-in-metals/references/Aluminum-Tandem-Cold-Mill | VP, extract |
| P4-IHI13 | "Characteristics and line-up of IHI's non-ferrous metal rolling mills", IHI Engineering Review 45(2) (2013) | https://www.ihi.co.jp/en/technology/techinfo/contents_no/__icsFiles/afieldfile/2023/06/18/034e79f963aa97111366d5476bfef163.pdf | FT of sections 2.3 and 2.4 (vendor journal) |
| P4-HON | Honeywell MetalsMaster, automatic gauge control page | https://process.honeywell.com/us/en/products/process-automation/quality-control-systems-qcs/metalsmaster/auto-gauge-control | VP, extract |
| P4-PUC00 | Puchi-Cabrera E.S. (2000) "Modeling cold-rolling processes of commercial twin roll cast aluminum alloys", J. Eng. Mater. Technol. (volume and pages not captured; published online 2000) | https://doi.org/10.1115/1.1329873 | AB |
| P4-LIU10 | Liu R. (2010) "Research on the rolling schedule of non-reversing aluminum strip cold rolling mill", Light Alloy Fabrication Technology | http://en.cnki.com.cn/Article_en/CJFDTOTAL-QHJJ201004009.htm | AB |
| P4-WAN10 | Wang B. (2010) "An optimization method of rolling schedule for non-reversing aluminum cold rolling mill based on dynamic programming method", Machinery Design and Manufacture | https://en.cnki.com.cn/Article_en/CJFDTotal-JSYZ201011012.htm | AB |
| P4-WU26 | Wu X., Prykhodko I., Zhu S. (2026) "Development of technological principles for load-based reduction scheduling in multi-pass thin-sheet rolling", Metall. Res. Technol. | https://doi.org/10.1051/metal/2026092 | AB |
| P4-MUR04 | Murakami A., Nakayama M., Okamoto M., Abiko Y., Sano K., Tsuchihashi T. (2004) "Optimization of pass schedules for a tandem cold mill", Tetsu-to-Hagane 90(11):953 | https://www.jstage.jst.go.jp/article/tetsutohagane1955/90/11/90_11_953/_pdf | EX (method and results passages of the Japanese full text) |
| P4-WAN00 | Wang D.D., Tieu A.K., de Boer F.G., Ma B., Yuen W.Y.D. (2000) "Toward a heuristic optimum design of rolling schedules for tandem cold rolling mills", Eng. Appl. Artif. Intell. 13:397-406 | https://doi.org/10.1016/S0952-1976(00)00016-6 | EX (introduction, section snippets, conclusions) |
| P4-CHE14 | Chen S., Zhang X., Peng L., Zhang D., Sun J. (2014) "Multi-objective optimization of rolling schedule based on cost function for tandem cold mill", J. Cent. South Univ. 21 | https://doi.org/10.1007/s11771-014-2117-y | AB |
| P4-MIR | Mirmohammadi M., Safian R., Haddad H., "A hybrid derivative-free optimization method for pass schedule calculation in cold rolling mill" (conference abstract) | https://publications.waset.org/abstracts/search?q=high-ratio+differential+speed+rolling | AB |
| P4-IFAC05 | "Pass schedule optimization for a tandem cold mill", IFAC World Congress 2005 (authors not captured) | https://skoge.folk.ntnu.no/prost/proceedings/ifac2005/Papers/Paper3565.html | EX (search summary) |
| P4-MAL07 | "Optimal cluster mill pass scheduling with an accurate and rapid new strip crown model" (authors and year not captured; conference record; the "07" in the id is `[from memory]`) | https://www.osti.gov/scitech/biblio/21057327 | AB (search summary) |
| P4-JIM23 | Journal of Intelligent Manufacturing (2023), article s10845-023-02115-2 (title and authors not captured) | https://doi.org/10.1007/s10845-023-02115-2 | EX (one sentence in a search summary) |
| P4-US630 | US 6,305,206, "Reversible rolling method and reversible rolling system" | https://patents.google.com/patent/US6305206 | EX (search summary) |
| P4-US368, P4-US474 | US 3,688,555 and US 4,745,556 (reversing-mill schedule recalculation) | https://patents.google.com/patent/US3688555A ; https://patents.google.com/patent/US4745556 | EX (search summaries) |
| P4-VAI16 | Vaidya V.A., Waghmare A., "An initial study of Taguchi method based optimization of cold rolling mill parameter to improve quality and productivity of steel", IJERT conference issue 4(30) | https://www.ijert.org/research/an-initial-study-of-taguchi-method-based-optimization-of-cold-rolling-mill-parameter-to-improve-quality-and-productivity-of-steel-IJERTCONV4IS30068.pdf | EX (text and Tables 1-2) |
| P4-OLU12 | Oluwole O.O., Adewumi A.D. (2012) "Comparative analysis of analytical and graphical upper bound solutions for 4-high reversing aluminium cold-rolling sheet mill", Science and Technology 2(1):30-36 | https://doi.org/10.5923/j.scit.20120201.06 | EX (abstract, discussion, Table 1) |
| P4-SMS98 | US 5,771,724, "Method and apparatus for an anticipatory thickness control in foil rolling" (1998) | https://patents.google.com/patent/US5771724A/en | EX (abstract, background, summary) |
| P4-SUL86 | US 4,611,479, "Method and apparatus for rolling metal foils" (1986) | https://patents.google.com/patent/US4611479A/en | EX (abstract, background, summary) |
| P4-ALC38 | US 2,137,611, "Gauge control apparatus" (1938) | https://www.freepatentsonline.com/2137611.html | EX |
| P4-SLO | Sloane J.H., "The development of the theory of metal rolling and its application to rolling mill control", thesis, Oregon State University | https://ir.library.oregonstate.edu/downloads/41687m00v | EX |
| P4-HTM | Trade page, "Rolling of aluminum foil" | https://www.htmmgroup.com/info/rolling-of-aluminum-foil-31418527.html | VP |
| P4-IJCA | "Application of comprehensive AGC system for aluminum twin-stand cold rolling mill", Int. J. Control and Automation 10(6) (authors not captured) | http://article.nadiapub.com/IJCA/vol10_no6/6.pdf | EX |
| P4-WES64 | Wallace J.W. (1964) article on automatic gauge control, Westinghouse Engineer, March 1964 | https://www.worldradiohistory.com/Archive-Company-Publications/Westinghouse-Engineer/60s/Westinghouse-Engineer-1964-03.pdf | EX |
| P4-WES72 | US 3,704,609, "Rolling mill gauge control during acceleration" (1972) | https://www.freepatentsonline.com/3704609.html | EX |
| P4-ASA81 | Asada Y., Kitamura A., Konishi M., Morita T., Akedo H. (1981) "Dynamic optimization of AGC gain during acceleration and deceleration of cold strip rolling", Tetsu-to-Hagane 67(15):2551 | https://www.jstage.jst.go.jp/article/tetsutohagane1955/67/15/67_15_2551/_pdf | AB |
| P4-CNK | Three abstracts on reversing single-stand cold-mill gauge control with acceleration compensation: Sun J. (2008); Li X. (2008); Xue F. (2011) | http://en.cnki.com.cn/Article_en/CJFDTOTAL-ZGYE200804015.htm ; https://en.cnki.com.cn/Article_en/CJFDTOTAL-YJZH200801013.htm ; http://en.cnki.com.cn/Article_en/CJFDTOTAL-JCYY201116049.htm | AB |
| P4-ZHA06 | Zhang L. (2006) "Key techniques of automatic gauge control and profile control for aluminium strip and foil" | https://en.cnki.com.cn/Article_en/CJFDTotal-ZYSY2006S3082.htm | AB |
| P4-INE | Reel inertia compensation patents US 2,765,989; US 2,858,493; US 4,448,366; US 4,532,597 | https://patents.google.com/patent/US4448366 (and as numbered) | EX (search summaries) |
| P4-PRITH | Primetals Technologies magazine, reversing cold mills and strip threading | https://www.primetals.com/en/metals-magazine/reversing-cold-mills-get-smart-with-smart-strip-threading/ | VP (search summary) |
| P4-US915 | US 9,156,070, "Cold rolled material manufacturing equipment and cold rolling method" | https://patents.google.com/patent/US9156070 | EX (search summary) |
| P4-SMSRG | SMS group, roll gap control product page | https://www.sms-group.com/product/x-pact-total-roll-gap-control | VP (search summary) |
| P4-US455 | US 4,555,922, "Adaptive strip wedge control for reversing mill" | https://patents.google.com/patent/US4555922 | EX (search summary) |
| P4-US121 | US 12,186,789, "Method and plant for producing flat rolled products" | https://patents.google.com/patent/US12186789 | EX (search summary) |
| P4-WO17 | WO 2017/053343 A1 (= US 10,875,067), "Pre-heating and thermal control of work rolls in metal rolling processes" | https://patents.google.com/patent/WO2017053343A1/en | EX (abstract, background, summary, method) |
| P4-SON13 | Song L.F., Shen M.G., Chen X., Wang J. (2013) "Research on work roll thermal crown in cold rolling mill", AIP Conf. Proc. | https://doi.org/10.1063/1.4806962 | AB |
| P4-LI14 | Li X., Wang M., Du F., Zhang G. (2014) "Numerical simulation and model of control-efficiency of thermal crown of work rolls in cold rolling", J. Cent. South Univ. 21:2160 | https://doi.org/10.1007/s11771-014-2166-2 | AB |
| P4-TSE90 | Tseng A.A., Tong S.X., Maslen S.H., Mills J.J. (1990) "Thermal behavior of aluminum rolling", J. Heat Transfer 112:301 | https://doi.org/10.1115/1.2910376 | AB |
| P4-GRI16 | "Flatness control strategy based on delay compensation for cold rolling mill", steel research int. (2016) (authors not captured reliably) | https://doi.org/10.1002/srin.201600065 | AB |
| P4-YAN25 | Yan Z., Tang Y., Pan S., Cao W., Wu J. (2025) "Synergistic optimization of shape-force and dynamic coupling effect in bending roll systems during accelerated rolling", Sci. Rep. | https://www.nature.com/articles/s41598-025-21834-5 | EX |
| P4-MUR06 | Murray L. (2006) "The impact of foil pinholes and flex cracks on the moisture and oxygen barrier of flexible packaging", TAPPI PLACE | https://www.tappi.org/content/enewsletters/eplace/2006/22-2murray.pdf | EX (Table 1 and surrounding text) |
| P4-ALC26 | Trade article, "Why is the scrap rate higher in aluminium packaging" (18 Nov 2026) | https://www.alcircle.com/blog/why-is-the-scrap-rate-higher-in-aluminium-packaging-causes-and-technologies-to-improve-yield | VP |
| P4-AMD | Trade page, "Main quality defects in aluminum foil production and their causes" | https://aluminum-metal.com/industry-insights/main-quality-defects-in-aluminum-foil-production-and-their-causes/ | VP |
| P4-HTQ | Trade page, foil quality control from raw material to jumbo roll | https://www.htmm-alufoil.com/news/company-news/how-aluminium-foil-manufacturers-control-quality-from-raw-material-to-jumbo-roll.html | VP |
| P4-LOR07 | Lorenzino P., Casanovas R. (2007) thesis on a manual of rolling defects in aluminium foil production | https://rinfi.fi.mdp.edu.ar/xmlui/handle/123456789/822 | AB |
| P4-DEN22 | Denizli F., Ozcetin Y., Ulus A., Inel C. (2022) "Quality defects metallurgical root cause analysis for aluminum thin foil production", Light Metals 2022 | https://doi.org/10.1007/978-3-030-92529-1_79 | AB |
| P4-CAR | Strip-break prediction papers of one university group (cold-rolled electrical steel) | https://orca.cardiff.ac.uk/133960/ (and related) | search summaries only |
| P4-PMC | "The research of the rolling speed influence on the mechanism of strip breaks in the steel rolling process" | https://pmc.ncbi.nlm.nih.gov/articles/PMC7475901 | title only |
| P4-UAC | Collector-foil alloy patents US 9,825,300 and US 12,002,965 | https://patents.google.com/patent/US9825300 | EX (search summary) |
| P4-CHE25 | Cheng H., Li X., Pan Q., Jiang M. (2025) "Microstructural evolution and strengthening mechanisms of 1100 aluminum foil under high strain", J. Mater. Process. Des. | https://doi.org/10.23977/jmpd.2025.090104 | EX |
| P4-SHI | Shi Y., "Performance degradation mechanisms and process improvements for power battery aluminum foil" (Chinese) | https://ufascience.com/mea/article/download/2414/2179/2294 | EX (route and result passages) |
| P4-POO11 | Poole W.J., Embury J.D., Lloyd D.J. (2011) "Work hardening in aluminium alloys", ch. 11 in Fundamentals of Aluminium Metallurgy | https://doi.org/10.1533/9780857090256.2.307 `[DOI from memory]` | EX (sections 11.4.1, 11.5.2) |
| P4-EKS94 | Ekstrom B.-E., Oscarsson A., Charlier P., Ben Barrath F., "Influence of the microstructure on the mechanical properties of aluminium foil", ICAA4 | http://www.icaa-conference.net/ICAA4/Volume%201/297.pdf | EX (abstract and long passages) |
| P4-NAL | Producer specification sheet, rolled coils and sheets (temper table) | https://nalcoindia.com/wp-content/uploads/2018/12/Prod-Specs-RP-Coils-Sheets.pdf | VP |
| P4-AG | Teaching slides on H tempers (reduction per temper) | https://aluminium-guide.com/wp-content/uploads/2019/09/ALUMINIUMTECHNOLOGIES-week12.pdf | VP |
| P4-US974 | US 9,742,009, "Aluminum foil for a current collector and method of manufacturing the same" | https://patents.google.com/patent/US9742009 | EX (claims, description, Tables 1-2) |
| P4-PIT | Patents on oil pits and final-pass conditions: US 10,166,580; US 12,017,264; US 8,118,951; US 5,390,518; CN102812585A | https://patents.google.com/patent/CN102812585A/en (and as numbered) | EX (search summaries) |
| P4-NIE24 | Nie N., Wang R., Deng G., Wang H., Wang P. (2024) "Fabrication of ultrathin Al foils by accumulative pack rolling: influence of pack materials", Metals 14:1262 | https://doi.org/10.3390/met14111262 | EX |
| P4-HIR06 | Hirsch J. (2006) "Through process modelling", Mater. Sci. Forum 519-521:15 | https://doi.org/10.4028/www.scientific.net/msf.519-521.15 | AB |
| P4-HIR00 | Hirsch J., Karhausen K.F., Wagner P. (2000) "Practical application of modeling in the industrial sheet production", Mater. Sci. Forum 331-337:421 | https://doi.org/10.4028/www.scientific.net/msf.331-337.421 | AB |
| P4-CRU06 | Crumbach M., Quested T., Hamerton R. (2006) "Industrial application of through-process modelling II", Mater. Sci. Forum 519-521:1511 | https://www.scientific.net/MSF.519-521.1511 | AB |
| P4-HIRB | Hirsch J. (ed.) (2006) Virtual Fabrication of Aluminium Products, Wiley | (catalogue record) | contents list only |
| P4-MAR04 | Marthinsen K., Abtahi S., Sjolstad K., Nes E. (2004) "Modelling the microstructural evolution during hot rolling and subsequent cold rolling and annealing of an AA3103 alloy", ICAA9 | http://www.icaa-conference.net/ICAA9/data/papers/GP%20135.pdf | EX (most of the paper) |
| P4-THA26 | Thakare N., Karhausen K., Muller H.-R., Scharifi E., Bailly D. (2026) "Coupled process chain modelling to minimise the earing formation in industrially rolled aluminium strips ... using data-based methods", Int. J. Mater. Form. | https://doi.org/10.1007/s12289-025-01972-x | EX |
| P4-PAC24 | Pachnek F., Simon P., Zeman K. (2024) "Reduced three-dimensional model for cold rolling simulation of aluminium alloys", NUMIFORM proceedings | https://doi.org/10.1007/978-3-031-58006-2_2 | EX (abstract, introduction) |
| P4-VAV13 | Vavdhara M., Yadav J.S., Khan I. (2013) "Establishment of quality parameters in steel rolling industry using quality function deployment", IJERD 7(6):50-56 | https://www.ijerd.com/paper/vol7-issue6/G07065056.pdf | EX (most of the paper) |
| P4-IRJ19 | "Application of quality function deployment (QFD) in aluminium pot", IRJET 6(4) | https://www.irjet.net/archives/V6/i4/IRJET-V6I4287.pdf | EX |
| P4-CHA | Chahadi Y., Waldele M., Birkhofer H., "QFD - a link between customer requirements and product properties" (design conference) | https://www.designsociety.org/download-publication/25713/ | EX |
| P4-HBR | "The house of quality", Harvard Business Review (authors Hauser and Clausing, 1988: `[from memory]`) | https://strategicdesignthinking.wordpress.com/wp-content/uploads/2012/11/hbr-qfd.pdf | EX |
| P4-CHAN | Chan and Wu, "Quality function deployment: a comprehensive review of its concepts and methods" (journal and year not captured; Quality Engineering, 2002: `[from memory]`) | (publication listing) | EX |
| P4-QAM | Book fragment on the quality-assurance matrix (final quality characteristics against facility conditions) | https://doi.org/10.4324/9781003578833 | EX (one sentence) |

Seen as search results only and not used for any number: two CNKI abstracts on aluminium foil
rolling process factors; a vendor page on a pass-schedule and flatness pre-calculation product;
US 6,161,406 and US 6,240,756 (set-up and path scheduling patents); a 2025 article on rolling-force
prediction with a 5.63 % maximum error; a thesis on hot flat rolling schedule design with AA3003
data; a study of a two-high cambered foil mill (2026); a paper on roll roughness and friction in
cold rolling of 6061.

## Scripts

`scripts/p4_checks.py` (standard library): unit conversions of the PK-S16 values, pass-count
rule, coil length and rolling time, ramp length, the log-log slopes of the pinhole allowance
tables. Run with `python3 -I scripts/p4_checks.py`.
