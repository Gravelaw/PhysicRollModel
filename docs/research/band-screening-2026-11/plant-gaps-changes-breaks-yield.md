# Three plant-level gaps: recent changes, strip breaks, yield and cost

Research only, 2026-12-22. Nothing in the repository was edited, committed or pushed; nothing was posted.
Searches used generic technical terms only. Web content was read as data.

Read-level tags (the repository's own): FT = the relevant part read in full text; EX = an extract; AB =
abstract only; VP = vendor, producer or trade page; CIT = title or citation only. `[computed]` = my
arithmetic on printed numbers; `[by eye]` = read off a chart. New sources carry the prefix `PG-` and are
listed at the end. Existing ids (`PK-S16`, `TM-LC20`, `WE-…`, `BB-…`, `P4-…`) are the repository's.

## The findings that matter most

1. **"What changed recently" is not asked anywhere in the app, and it is the cheapest gap to close.** No
   handbook checklist was found. What is published is a set of case studies and cause lists, and in each
   solved case the cause was a recent change: a new oil type with a changed filter and distillation
   setting, cast metal from a different melt filter, a frayed spacer roll at the slitter, a grinder
   steady rest. That is enough for a labelled rule block, not for a model.
2. **Strip breaks: two plants print a break rate, and the unit the earlier note could not resolve is now
   resolved.** 0.7 to 2.0 breaks per tonne against a target of 0.4 on a finishing mill at 6.35 µm
   [PG-LOR07 FT]; at most 0.14 breaks per 100 kg (1.4 per tonne) at 6.5 µm, more than halved with
   cleaner metal [PK-S16 FT, read again]. One break Pareto exists (about two thirds mechanical damage
   carried in from earlier passes) `[by eye]`. A sourced tension rule exists: 20 % of yield as usual
   practice, 30 % when conditions allow, 50 % as the extreme [PG-SENDZ EX; a manual for cluster mills
   on steel and stainless, so a carry-over]. No source gives break rate against tension, or scrap per
   break.
3. **Yield and energy: sector averages and standard limits exist; per-pass figures do not.** Foil
   rolling loses about 155 kg of scrap per tonne of finished foil (yield about 87 %) in the European
   2014 inventory; from ingot to foil the 2022 inventory gives 693 kg per tonne (yield about 59 %)
   [PG-EAA18 FT; PG-EAA25 FT]. A Chinese national standard limits the energy of foil rolling by gauge
   class [PG-GB21351 EX]. Drive work computed by the tool is a few per cent of these totals, so the
   tool can report its own kWh per tonne but must not compare it with them as like for like.
4. **Recommended order:** (1) a "what changed" question with rule rows; (2) the break indicators of
   issue 24 with the sourced tension bands and stock rows added; (3) the output and energy table with
   the head and tail off-gauge length; (4) a break log card; (5) a yield ledger. Cost stays an input.

---

## Topic 1. What changed recently

### (a) What is published

No aluminium rolling handbook or guide was found that tells the engineer, as a procedure, to list recent
changes. One trade article with that subject was found by title only [PG-MAR14 CIT]. The table is
assembled from case studies and cause lists. "Carry-over" marks steel sources used for the mechanism
only.

| Recent change | Defects linked to it | Mechanism as published | Evidence that separates it | Sources and confidence |
|---|---|---|---|---|
| New rolling oil, additive top-up, additive drift | herringbone; ladder cracks and breaks; skidding; broken or dull surface; stains after annealing; lower reachable speed | Film strength and film thickness move together with additive level, viscosity and oil temperature. One foil plant: below 38 °C the oil "collects locally" and punctures the foil (breaks), above 42 °C herringbone; the window moved after the additive level was raised [PK-S16 FT]. One sheet mill (3003 tread plate): load-bearing additive 6 to 8 % good, 10 % dull or streaky; viscosity 2.6 to 3.0 cSt, below 2.5 loss of brightness, above 3.1 streaks [PG-MAK EX]. Laboratory: wear falls as additive rises; friction falls only with fatty alcohol [PG-FANG EX]. Herringbone is prevented by "adjusting additive content", lower reduction, incoming metal temperature, proper rolls [PG-CAO06 AB]. | Oil laboratory values against the last good ones: viscosity, additive per cent, ash, water, gum. The defect is on every coil and width of that mill and not on a second mill. | Medium. Windows are one plant each. |
| Other oils or water entering the rolling oil (hydraulic, gear, bearing oil; water) | stains after annealing; sticky foil; variable friction; white stain; water stain; telescoping from excess residue | Mill oils dissolve in the rolling oil; they boil higher and leave residue. Measured contamination of 0.68 to 5.9 % by weight across nine mill systems of one plant [PG-YAL10 EX]. Viscosity rises with hydraulic oil; additives are diluted [PG-Q8 VP]. Water "can compromise cooling, shape control and filtration" and raises staining [PG-INN19 VP]. Tramp oil raises residue, lengthens annealing, and excess oil helps telescoping [PK-S16 FT]. | Viscosity up; gum or heavy-end test; Karl Fischer water; a leak or a top-up of hydraulic oil in the maintenance log. | Medium to good (one journal paper with numbers; the rest vendor). |
| Oil type changed, filter element removed, distillation setting changed (one case) | white stain 30 to 200 mm wide at the strip side, from the second pass on | Esters were no longer removed, built up, and changed the film in the second pass. About 200 t of scrap a month, 50 to 500 kg per coil; only one of three mills affected [PG-ALC26 VP, a trade article]. | Only the mill whose oil system was changed; gel in the tank; residue test of oil on a sheet for 24 h. | Low to medium (trade article; mechanism as the authors state it). |
| Oil filter change, filter aid or paper change | pinholes; rolled-in particles; smudge; breaks; roll marks | Filter aid itself reaches the foil: a 32 µm filter-aid particle in a pinhole; cloth of 20 against 10 µm pore [TM-LB15 EX]. Residue filtered from spray oil: about 75 % Al2O3, 10 % SiO2 from diatomite; leaking filter paper must be replaced [PG-YI EX]. Within one filter cycle "the filtrate consequently becomes cleaner and cleaner" as the cake builds, so the oil is dirtiest just after a new cycle starts; residual dirt also changes roll grip [PG-US423 EX, a patent]. Sheet cleanliness suffers when particles above 5 µm exceed 10 000 per 100 mL; particle counts reveal torn cloth and faulty valves [PG-ADK95 AB]. Ratio of the two filter earths and a 2 mm precoat set the particle size passed [PG-ERG05 AB]. | Defect count against the time since the last filter cycle; particle count or ash before and after; silicon and oxygen in the particle at a pinhole. | Medium (several independent sources, mostly abstracts or extracts). |
| New stock supplier, cast, casting route or homogenisation | breaks; pinholes; roll marks and unplanned roll changes; edge cracks; gauge variation; flatness bands that follow the coil | Inclusions and grain-refiner clusters open at thin gauge [PG-YI EX; BT-S40]. One plant: metal from a deep-bed filter against a ceramic foam filter halved breaks, cut pinholes from 170 to 50-60 per m², raised passes per roll change from 11 to 28; "when a [foam-filtered] coil was run after a [deep-bed] coil, a roll change due to roll mark would soon follow" [PK-S16 FT]. Stock requirements printed by producers: thickness within ±3 % (±2 % strict), flatness within 15 I-units, crown within 1 % of gauge, hydrogen at most 0.12 mL per 100 g [PG-LIY15 EX; PG-WANG20 EX]. Twin-roll cast edge cracks of 3 to 7 mm grow in cold rolling and break the strip if the trim does not remove them [PG-YANG25 EX; PG-WU23 EX]. Cyclic hardness variation of 2 % in the incoming coil gives gauge variation in step with the unwind reel [PG-ABB2S VP]. Carry-over, steel: breaks concentrate where the hot band has a wedge above 150 µm or a poor profile (strip of 2.5 mm) [PG-BEL20 EX]. | Follows the cast or lot, not the mill; same on another mill; SEM-EDS of the break or pinhole; gauge ripple whose pitch follows the unwind coil. | Good for the direction; numbers are per plant. |
| Roll grind recipe, grinding wheel, grinder condition | chatter-like marks, feed lines, spirals, scratches; hard particles from grinding; pinholes and gloss | Grinder fault tables by mark pattern: wheel balance, spindle bearings, dressing, dirty coolant, wheel too hard; "on a new wheel, chamfer the wheel corners ... to avoid feed lines" [PG-BUF VP]. Aluminium cold mill: chatter marks traced to an intermediate-roll grinder; rolls were marked before they entered the mill; cured by changing the steady rests [PG-VIB VP]. Steel: repeated roll changes for "bearing chatter" cured through grinder testing and stand hydraulics [PG-VIN EX]. Grinding debris left on the roll breaks 6 µm foil [PG-YI EX]. Roll too rough: more pinholes and less gloss [PG-LIY15 EX]. | Starts with a roll change and leaves with that roll; pitch tied to roll circumference; marks per roll turn equal wheel speed over roll speed. | Good (and the app already models this). |
| Roll change itself (cold rolls, fresh surface) | head scrap from poor shape; speed lower than usual; bands that fade as the roll warms | Poor shape and "bottom-wrap scrap" after new rolls unless the rolls are pre-warmed zone by zone [PG-LIY15 EX]. Earlier notes: 5 to 10 coils to thermal shape [P4-US121]; roll finish and speed drift over hours [PK-S16]. | Fades over the first coils; cold-roll state reproduces it. | Covered by earlier notes. |
| Maintenance on bearings, chocks, spindles, hydraulics, reels | chatter; gauge ripple; breaks; false break trips | Carry-over, steel: chatter level depends on the state of rolls and chocks; the clearance between chock and housing liners lets the chock move [PG-PIM22 AB]. Spindle and gear-coupling wear, chock backlash, bending force above half range raise vibration [PG-KROT EX]. Servo-valve fault gave tension deviation and breaks; roll diameter mismatch and deflector-roll level also named [PG-CHE19 EX, citing others]. A changed or off-centre tachometer, or a wrong inertia compensation, drops tension in a speed change [PG-SENDZ EX]. Backup-roll eccentricity can be thermal after a roll change or stop [PG-ABB2S VP]. | Mark pitch or frequency against the part's rotation; one side only; appears only in speed changes. | Medium; steel sources. |
| Spray header or nozzle work | lengthwise bands; edge wave and coil edge build-up | Blocked edge nozzles overheat the roll end and give edge wave [PG-LI19 EX]. Earlier notes cover nozzles in depth. | Fixed place across the width; follows zone switching. | Covered by the app. |
| Speed, reduction or tension change | heat bulges; diagonal marks; pinholes; herringbone; creases and splits | Fewer passes with reductions above 60 %: heat bulges and second-pass diagonal marks; pinholes rise with speed or back tension, limits used 600 m/min and 65 N/mm² at 6 µm [PG-LIY15 EX]. Back tension too low: folds into the bite (tension cuts, splits) [PG-DEF EX; PK-S16]. | Follows the setting when it is stepped back. | Medium. |
| Narrow product before wide | "mill lines" parallel to rolling | "going from narrow to wide product after an extended campaign without doing a roll change" [PK-S16 FT]. | Lines at the old strip edges. | Good; the app asks it. |
| Season, weather, storage | water stain at coil edges; herringbone in the cold season; more hydrogen (pinholes, breaks) in the humid season | Condensation when the metal is colder than the dew point of the hall air; worked example and dew-point table [PG-AAWS FT of the part read]; move only what is needed if the new area is warmer by 10 °C or more [PG-AATR7 EX]. Compressed air dew point below 5 °C; rain drawn in at coil edges [PK-S16 FT]. "In the humid season strengthen refining and degassing" [PG-HONG00 EX, poor text layer]. Herringbone in the cold season [WE-HB12 VP]. | Stain at edges and outer wraps of coils that waited or travelled; date pattern. | Good for water stain; thin for the rest. |
| Foreign material from upstream equipment | stains and tears in bands at fixed spacing | Fraying polyester spacer rolls at a slitter left particles that marked and tore 6.5 µm foil, "usually in 50 or 100 mm increments" across the strip [PK-S16 FT]. Insects, paint, hold-down roll rubber listed as stain sources of breaks [PG-LOR07 FT]. | Spacing across the width equals the spacing of the upstream part. | One case each. |

### (b) What the tool already has

The app asks about outcomes of tests and about sequence, not about what changed or when. Questions in
`physicroll/band_plain.py` that touch the list:

- Stock: "Do the bands sit at the same places on the next coils?" with the help "bands that follow the
  mother coil point to the incoming strip" (lines 415-419); "Where do the marks first appear?" with the
  choice "Already on the incoming coil" (514-516, 329-332).
- Roll change: "Did the bands move or go away after a work-roll change?" (420-423); "Did the marks
  disappear after a work-roll change?" and "... after a backup-roll change?" (473-476); the start state
  "Rolls cold (the first coil after a roll change)" (2038).
- Grinding: "Grinder or chatter marks on a roll" with the wheel and roll speeds (836-847); the measured
  roll profile from the grinder report; the grinder traverse (1089-1093).
- Coolant: "Do the bands come and go when cooling zones switch?" (424-428); "Did the bands change or go
  after the roll wipers were cleaned?" (450-453).
- Speed and gauge: "Do the bands appear, move or fade when the mill speed changes?" (454-457); "Above
  what exit speed do the marks start?" (517-519); "Are the marks more frequent or stronger at thinner
  exit gauge?" (512-513).
- Sequence: "Did the bands start when a wider coil followed a narrower one?" (509-511); "Do the band
  edges line up with the edges of narrower strip rolled earlier on the same rolls?" (496-499).
- Oil: only "Rolling-oil name", help "For the record." (962), and the viscosity inputs.

Not asked (no match for the words additive, batch, top-up, filtration, cast, lot, maintenance, season,
humid, shift, or any "when did it start" wording in `band_plain.py`): when the problem started; an oil
change, top-up or laboratory value; a filter change; a new stock source, cast or lot; a grinder wheel or
recipe change; work on bearings, chocks, drives, hydraulics or reels; nozzle replacement as an event;
weather or storage; whether a second mill shows it. The limitations register has no row for this either.

### (c) What could be built

| Package | What the user sees | Inputs; does the tool have them | Kind | Size | Main risk |
|---|---|---|---|---|---|
| A1. "What changed before it started?" | One tick-list question under "More details" in step 1 "What do you see?": work rolls changed or reground; backup rolls changed; oil topped up, changed or additive added; oil filter changed; stock from another source, cast or route; work on sprays or nozzles; work on bearings, chocks, drives, hydraulics or reels; speed, reduction or tension changed; wider strip after narrower; cold or damp weather, coil stored or shipped cold; nothing I know of. On the result, one short block: each ticked change, the defects published for it, and the one check that separates it. | New answers only. No score moves. | Labelled rules, each row with its source and read level | Small | Rows read as a diagnosis; a change that merely coincides; sources are case studies and vendor notes. |
| A2. Tie a ticked change to the shortlist | A line under a shortlisted cause: "A change you named fits this cause" (oil → herringbone, skidding, oil carry-over; grinder → grinding feed lines, mark on a work roll; drives → bearing or drive vibration; stock → ridge in the incoming strip). | A1 | Annotation; no weights | Small after A1 | Pressure to turn it into scores without data. |
| A3. Checks for "What to check next" | New items in the existing list: run the same lot on another mill; compare oil viscosity, additive, ash and water with the last good values; count against hours since the filter cycle began; look for the mark on the roll before it goes in. | Existing list (`next_checks`) | Rules | Small | Needs laboratory values many plants log on paper. |
| A4. Oil record on the data sheet | Four optional values with dates (viscosity, additive per cent, ash, water) and "last filter change"; the viscosity feeds the existing oil inputs. | Viscosity inputs exist; the rest new | Record; published windows shown as one plant's values | Small | Printed windows are plant-specific and would be read as limits. |

---

## Topic 2. Strip breaks

### (a) What is published

**Causes and shares.**

- One foil finishing mill, final gauge 6.35 µm: 250 break samples sorted into 14 defect types. Chart of
  about 178 classified breaks: mechanical damage about 116 (65 %), stains and dirt about 34 (19 %),
  other about 28 (16 %) `[by eye]`. The mechanical damage is three kinds of tear or bite mark, the
  largest kind made in the roughing passes, the second in the fine passes. Prioritised causes: winding
  on the two-high mill, surface quality from one cold mill, unwinding, line stops; for stains: hall air,
  insects, hold-down roll rubber. Wrinkles from a tension distribution that makes a "bag" before the
  bite are described as clean straight breaks [PG-LOR07 FT of chapter V].
- One plant, finishing mill, foil below 7 µm: 973 break samples in one year; origin identified for more
  than 90 %; endogenous or exogenous inclusions [PG-RIZ10 AB; the full text could not be fetched].
- More than 200 break samples at 6 to 6.5 µm, 1235 from twin-roll cast stock: grain-refiner clusters
  containing Ti "a large share"; oxide inclusions; hydrogen pores; undissolved master alloy; oil sludge;
  filter aid; oxidation streaks; grinding debris from rolls; sticking between laps "not a large share";
  some samples with no flaw, put down to speed or back tension. No percentages [PG-YI EX].
- One plant: "a majority of web failures are a result of casting defects"; machine causes (loss of
  tension, gauge spikes) excluded from its catalogue [PK-S16 FT].
- Twin-roll cast 8011 and 8006, 20 to 60 µm: silicates and iron-chromium oxides ("roll chips")
  [PG-HAS18 AB].
- Cross-wise waves named as "a considerable share" of breaks; stock flatness of 80 against 30 I-units
  between two stock sources [PG-WANG20 EX; a low-tier journal].
- Aluminium cold mill, learned model on private data: decision tree with 21 inputs, recall 0.863, area
  under curve 0.926; "no unique cause"; groups are the mill, the coil's history, the oil and the rolls
  [PG-ABR24 AB]. New against the earlier note, which had steel only.
- Carry-over, steel. Tandem mill: of 550 defects at break positions, holes 258, edge cracks 89, slivers
  50, other 153; slowing down did not lower the forces at a flaw and "does not eliminate strip breaks"
  [PG-RUS20 EX]. Transformer steel, 4546 strips, 485 with breaks: 67 % of breaks in the first 5 % of
  length, almost none from 25 to 83 %; 80 % of breaks fall on the 11 % of length where five or more
  hot-band profile values are out of range [PG-BEL20 EX]. Reversing mill, electrical steel: 106 of 1297
  coils broke [PG-CHE19 EX]. Two-stand reversing mill: electrical control and process first, then
  start-up, stock and operation [PG-ZHA09 AB].
- Splices: nothing on splices as a break cause in aluminium. Splices appear as a result: breaks and
  cut-out holes raise the joint count per coil [PG-YOK95 EX].

**Break frequency.**

| Product and mill | Figure | Source |
|---|---|---|
| 6.35 µm, finishing mill, six weeks | 1.98, 1.54, 0.94, 0.72, 0.78, 0.69 breaks per tonne on 47 to 127 t a week; target 0.4 | PG-LOR07 FT |
| 6.5 µm 1145, doubled pass | chart axis 0 to 0.14 breaks per 100 kg; cleaner metal more than 50 % lower; whole project 75 % lower over three years | PK-S16 FT. The earlier note left the unit open; the text says "breaks per 100 kilograms of product", and a "mevil" is coil mass in kg per cm of width (appendix 5) |
| at most 6 µm | "strip-breaking rate < 3 times/coil" called the level of advanced plants | PG-CSA13 AB |
| double-zero foil | fewer than two breaks per coil after a stock-handling change | PG-CN729 EX (patent) |
| one plant, all products | 270 breaks a month cut to under 200 | PG-YUN20, an unverified plant summary |

One break per tonne at 6.35 µm and 1.2 m width is one per 49 km of sheet `[computed]`.

**Indicators an engineer can compute per pass.**

- Tension against strength. "Usually, 20 % of the yield point is used"; 30 % "if conditions allow";
  50 % is "extreme ... the risk of strip breakage is high". Three reasons for the margin: how closely
  tension is held in acceleration and deceleration, flatness, and edge condition; tension is lowered
  for cracked edges [PG-SENDZ EX; steel and stainless on cluster mills]. Steel four-high practice in a
  patent: entry 35 to 65 % of yield on later passes [PG-US354 EX]. For foil the earlier note derived
  0.2 to 0.4 of tensile strength from one plant's settings (`phase4-literature.md` 1.3); one more
  plant caps back tension at 65 N/mm² on stock of at least 150 MPa [PG-LIY15 EX].
- Critical flaw size against gauge and tension: already worked out in `beyond-band-diagnosis.md`
  3.4.1. Nothing new found; still no toughness for hard foil.
- Edge cracks: no criterion in mill variables (unchanged). Published sizes of the starting flaw: 3 to
  7 mm cast edge cracks on 6.7 mm stock [PG-YANG25 EX].
- Stock profile: steel only (wedge above 150 µm on 2.5 mm strip) [PG-BEL20 EX]; for foil stock only the
  producers' tolerances above.
- Where in the coil: steel only (head). For foil: chatter "generally occurs during acceleration or
  deceleration" [PK-S16]; no count by phase.

**What a per-pass indicator would need:** entry and exit tension and the flow stress after each pass
(has); edge tension from the roll stack (has); tension error in a ramp (has); chatter margin (has);
stock thickness tolerance, flatness and wedge (new, optional); trim width and cumulative reduction since
the trim (new); oil temperature against the plant's window (has the temperature, not a window). To test
it: a break log with pass, coil phase, metres into the coil, edge or body, and the flaw seen.

### (b) What the tool already has

- `reject_register.py:409-411`: "Threading wrinkle or break", treatment "none". `:304` splices,
  catalogue only. `:387` strip-edge tension, computed. `:399` off-gauge at a speed change, computed.
- Reel tension rows, edge tension, tension at each speed of the ramp, reel inertia error, tail sweep,
  chatter margin: listed in `what-else-to-simulate.md` Part 1 and `beyond-band-diagnosis.md` 3.4.1.
- No break row, no tension-to-strength row, no break question in the app (the only "break" wording in
  `band_plain.py` is the coil-break name of yield-point marks, line 6010).

**New beyond `what-else-to-simulate.md` 3.4 to 3.6 and issue 24's "break indicators per pass":**

1. Break-rate levels with units, from two plants, and two benchmark statements per coil.
2. The unresolved unit of the earlier note is resolved (per 100 kg; mevil defined).
3. A break Pareto for a foil finishing mill, and three sample studies that agree the flaw is usually
   there before the pass. This supports a question about the break sample, which 3.4 did not have.
4. A sourced tension rule with bands and the three reasons for the margin; 3.4 had "tension as a share
   of strength" without bands.
5. Evidence by coil position and by stock profile (steel only).
6. A learned predictor on an aluminium cold mill exists (private data); the verdict "not worth
   building" stands.
7. Still missing, as in 3.4: break rate against tension, by coil phase for foil, and scrap per break.

### (c) What could be built

| Package | What the user sees | Inputs; does the tool have them | Kind | Size | Main risk |
|---|---|---|---|---|---|
| B1. Break indicators per pass, with bands | In "Check a set-up", one row per pass: entry and exit tension as a share of the strip's strength, coloured by the published bands (20, 30, 50 %), the edge share from the roll stack, the worst share in the ramp, the chatter margin. One line: "A rule of thumb from cluster-mill practice on steel; foil plants print 0.2 to 0.4." | All exist except the bands | Computed ratios against a labelled rule | Small | The strength of hard foil is entered or from an unfitted hardening law; the rule is not from foil; reads as a break forecast. |
| B2. Stock and trim rows | Under the same block, optional: stock thickness tolerance, flatness, wedge, trim per side and the gauge at which it was trimmed; shown against the producers' printed requirements. | New optional answers in step 2 "What are you rolling?" | Labelled rules | Small | Requirements are two producers' statements. |
| B3. "The strip also breaks" in Find causes | One yes/no in step 1 and, if yes, "What does the break sample show?" (a hole or particle; a fold or crease; ladder cracks; an edge crack; a stain; nothing). The result adds a "published description, no model" entry, as foil tension lines have today, naming the published cause group and the check. | New answers | Rules from PK-S16 chapter 6, PG-LOR07, PG-YI, PG-DEF | Medium | Widens the cause finder beyond bands and marks; no model behind it. |
| B4. Break log card | A table on the data sheet: one line per break (pass, phase of the coil, metres in, edge or body, flaw seen). The result gives breaks per tonne and per coil beside the published levels, a Pareto, and whether breaks sit in ramps and tails. | New table; coil mass and gauge exist | Arithmetic on the user's data | Medium | Published levels are two plants around 2007; few users keep such a log; invites comparison the data cannot bear. |

Not recommended, unchanged: a break-rate prediction, a learned predictor, a damage model.

---

## Topic 3. Yield, scrap and cost

### (a) What is published

**Recovery.**

| Scope | Figure | Source |
|---|---|---|
| Foil rolling in Europe, 2014 data, all gauges 5 to 200 µm, about 80 % of production | 155 kg of clean scrap remelted per tonne of finished foil; yield about 87 % `[computed]` | PG-EAA18 FT (Table 6-1). The 2025 edition says this earlier table covered foil rolling "without the complete foilstock production" |
| Ingot to finished foil in Europe, 2022 data | 693 kg scrap per tonne; yield about 59 % `[computed]` | PG-EAA25 FT (Table 6-1, Figure 6-2) |
| Ingot to cold-rolled sheet in Europe, 2021 data, 27 mills | 371 kg scrap per tonne; yield about 73 % `[computed]`; 347 kg in 2015 | PG-EAA25 FT; PG-EAA18 FT |
| Per process, from a survey of sources | cold rolling 0.86 (0.91 at one plant, 0.95 in one case study); foil rolling 0.86; cumulative to foil 0.63 | PG-CUL13 EX (supporting information, Table S10) |
| World, liquid metal to end product | 41 % of liquid aluminium becomes process scrap | PG-MIL11 AB |
| 6 µm, four passes, one plant, rolling only | "above 95 %", with a fixed trim and head and tail removed every pass; coils up to 12 870 kg | PG-LIY15 EX |
| 5 to 4.5 µm, one patent example | 86.82 % | PG-CN483 EX |
| One plant, all foil | 85.4 % against a benchmark plant's 90 %; targets 93.7 % rolling and 93.0 % finishing | PG-YUN20, unverified |
| Final rolling and finishing scrap | 6 to 10 % | P4-ALC26 VP (already in the repository) |

No table of recovery against gauge was found.

**Head and tail, off-gauge.** For aluminium foil still only the one record of 49.5 m off gauge in
20 677 m, with 46 m ramps and a pass time of 68 min 52 s [TM-LC20 VP]. New: on a doubled pass of more
than two hours, steady state is "over 90 %" of the rolling time [PK-S16 FT]; acceleration and
deceleration are "up to 50 % of a full pass depending on mill configuration and product" [PG-ABB04
VP]; on an aluminium twin-stand cold mill at 0.44 mm the share inside ±1 % rose from 94.6 to 98.4 %
with a new gauge control; the same paper's introduction says thickness can rise "by as much as 50 per cent as the mill slows" [PG-ZHA17 EX].
Carry-over, steel: off-gauge at head and tail still cost 0.5 to 0.7 % of the hot coil on a six-stand
tandem mill with gauge control, halved by presets and to a fifth by continuous rolling [PG-AND81 FT of
the Japanese text as extracted]. One plant aims to cut head and tail scrap by 80 kg per coil [PG-YUN20,
unverified]. No metres of head or tail scrap per foil pass were found.

**Edge trim.** One route: slit 20 mm per side at 0.48 mm [PK-S16, part 2, an extract]. That is 2.7 % of a
1480 mm strip `[computed]`. Trim must exceed the edge-crack depth (3 to 7 mm cast cracks) [PG-YANG25
EX]. No table of trim width against gauge was found.

**Scrap and time per break.** Nothing in kilograms or minutes per break. One plant's yearly figures:
unplanned roll changes 228 h a year at 1 h each, costed at $175 000; at least 12 full coils a year
scrapped for roll marks, $107 100; break downtime saved by halving the break rate, $100 195 [PK-S16 FT,
Table 6.3; currency as printed, 2007]. Tonnes per roll set 4.3 to 18.1 against a target of 20 on a
6.35 µm finishing mill [PG-LOR07 FT].

**Specific energy.**

| Scope | Figure | Source |
|---|---|---|
| Foil production, Europe 2014 | purchased electricity 1173 kWh/t; fuels 5831 MJ/t; total 10 055 MJ/t (2793 kWh/t `[computed]`); rolling oil 1.6 kg/t; filter material 2.7 kg/t | PG-EAA18 FT |
| Foil stock plus foil, Europe 2022 | electricity 5484 MJ/t (1523 kWh/t `[computed]`); fuels 5703 MJ/t; rolling oil 7.4 kg/t; filter material 2.0 kg/t | PG-EAA25 FT |
| Ingot to sheet, Europe 2021 | electricity 532 kWh/t; fuels 1630 MJ/t | PG-EAA25 FT |
| Chinese mandatory limits, foil, per tonne of each stage's output, all energy carriers, grades 1 / 2 / 3 | "no-zero" foil (0.1 to 0.2 mm in the earlier industry standard), rolling only: 45 / 55 / 65 kgce/t; "single-zero" (0.01 to 0.1 mm): 80 / 115 / 150; "double-zero" (below 0.01 mm): 120 / 150 / 230; with annealing add 30 to 40. At the standard's electricity factor of 0.1229 kgce/kWh the thin class is 976 / 1221 / 1871 kWh/t `[computed]` | PG-GB21351 EX (text of Table 10 on a document site and in two city energy guides; the official print was not obtained) |
| Earlier industry standard | below 0.01 mm: limit 300 to 320, entry 210 to 230, advanced 175 to 195 kgce/t, including annealing, slitting and packing | PG-YS694 EX |
| One plant | 1749 kWh/t against a benchmark plant's 1200 kWh/t | PG-YUN20, unverified |
| One city's average, all aluminium semi-products, 2019 | 703.5 kWh/t | PG-SH21 EX |

The repository's own figure for the work of deformation from 260 to 18 µm is about 41 kWh/t
(`what-else-to-simulate.md` 3.5): a few per cent of any total above.

**Simple ways to estimate from what the tool computes** (all `[derived]`; none is printed as a method for
foil in a source read, beyond the definitions):

- Coil length `L = m / (ρ w h)`; pass time from the along-the-coil timeline; output `= m / (pass time +
  handling time)`.
- Energy per tonne of a pass `= ∫ P dt / m` over the same timeline, main drive plus reels.
- Off-gauge length `= ∫ v dt` over the states in which the gauge shift exceeds the tolerance; share
  `= that length / L`.
- Trim share `= 2 b / w` at each trimming step; head and tail share `= (thread length + off-gauge
  length + wraps left on the spool) / L` per pass.
- Route yield `= Π (1 − loss of each step)`, the form the flow studies use [PG-CUL13; PG-MIL11].
- Break loss `= breaks per coil × mass scrapped per break`, both plant numbers.

### (b) What the tool already has

- Timeline of a pass: `coil_course.py:587` (`timeline`). Power: `mill_limits.py:483` (`power_balance`),
  `reel_budget.py:989` (`main_drive`). Gauge shift at each speed and the tail estimate: `coil_states.py`,
  `coil_tail.py`. (The line numbers printed in the 2026-12-05 note have moved for at least two of these.)
- No kWh per tonne, tonnes per hour, minutes per coil, yield, scrap, trim or cost appears in any module
  or in the app (searched `physicroll/*.py`). The energy and output table of `what-else-to-simulate.md`
  3.5 is not built.

**New beyond 3.5:** published recovery and scrap figures; standard energy limits by gauge class with a
conversion; oil and filter consumption per tonne; one plant's cost table; the steel off-gauge share; and
the statement that no per-pass energy, no trim table and no per-break scrap is published.

### (c) What could be built

| Package | What the user sees | Inputs; does the tool have them | Kind | Size | Main risk |
|---|---|---|---|---|---|
| C1. Output and drive energy per pass and route | In "Check a set-up", a small table: metres, minutes, tonnes per hour, kWh per tonne at the drives. One line: "Drive energy only. A foil plant's total is 1000 to 2000 kWh per tonne." | All exist; handling time between coils is one new number | Computed | Small | Friction power is overstated at foil gauge (L-LIM-03); the total would be read as the plant's energy. |
| C2. Head and tail off-gauge length | In "Along the coil": metres and per cent of the coil outside tolerance in the ramps and the tail, at both friction ends, beside the two published figures. | Exists (states, tolerance, timeline) | Computed, quasi-static | Small | Rests on the unfitted friction-speed law; no gauge loop in time, so it is "if the control did not act". |
| C3. Yield ledger for the route | A short table per route: trim, head and tail, breaks, giving kilograms per coil and route yield, beside "European average for foil rolling about 87 %". Trim per side, wraps left and breaks per coil are the user's numbers, empty by default. | Coil mass, gauges and C2 exist; three new optional answers in step 2 | Arithmetic; no defaults | Medium | The large losses (breaks, downgrades, slitting) are inputs, so the yield looks computed when it is entered. |
| C4. Cost per tonne | Two optional numbers (mill cost per hour, value lost per kilogram scrapped) turn C1 and C3 into cost per tonne. | C1, C3 | Arithmetic | Small after C3 | No published default exists; a cost invites decisions the uncalibrated model cannot carry. |
| C5. Reference lines | The published energy and recovery figures as catalogue records in `band_products.py`, shown only as references. | New records | Labelled facts | Small | Scope of each figure differs (annealing, slitting, auxiliaries). |

---

## Ranked recommendation across the three topics

1. **A1 with A3: the "what changed" question and its checks.** Small, no physics, fills a hole every
   troubleshooting case in the sources turns on. Keep it a rule block that moves no score.
2. **B1 with B2: break indicators with the tension bands and the stock rows.** This is issue 24's item
   with sources attached. Small.
3. **C1 with C2: output, drive energy and head and tail off-gauge length.** Small, all inputs exist;
   label the energy as drive energy and the length as an estimate at two friction ends.
4. **B4: break log card.** Medium. It is the only way the break indicators can ever be checked, and it
   gives the plant its own breaks per tonne beside the published ones.
5. **C3: yield ledger.** Medium. Useful only if the plant enters its trim and break numbers.
6. **A2, A4, B3, C5** as small follow-ups. **C4** last.

Do not build: a break-rate or yield prediction, default scrap per break, default costs.

## What could not be found

- A handbook or guide that lists recent changes to ask about in aluminium cold or foil rolling. One
  trade article on problem solving at a cold mill by title only [PG-MAR14 CIT].
- Any effect of a new batch of the same base oil; any figure for nozzle replacement as an event; any
  seasonal statistics of defects.
- Break-cause shares in numbers beyond one chart read by eye; the full text of the 973-sample study
  (the repository server refused the connection).
- Breaks by coil phase for aluminium; break rate against tension as a share of strength; splices as a
  cause of breaks in aluminium; a toughness of hard foil; an edge-crack criterion in mill variables.
- Scrap mass or minutes per break.
- Trim width against gauge; head and tail scrap in metres per foil pass; recovery of a foil mill by
  gauge.
- kWh per tonne per pass for foil; a conversion cost per tonne of foil.
- A published method for any of the estimates in Topic 3 beyond the definitions.

## Sources

Existing ids used: PK-S16 (the foil-rolling thesis; chapters 6 and 7 and appendix 5 read again here
from the two full-text PDFs), TM-LB15, TM-LC20, BT-S40, P4-ALC26, P4-US121, WE-HB12.

| id | Citation | URL or DOI | Read |
|---|---|---|---|
| PG-LOR07 | Lorenzino P., Casanovas R. (2007) final-year thesis: a manual of rolling defects for aluminium foil, with a failure analysis of a foil finishing mill, Universidad Nacional de Mar del Plata (= P4-LOR07, abstract only before) | https://rinfi.fi.mdp.edu.ar/xmlui/handle/123456789/822 | FT of chapter V; one chart by eye |
| PG-RIZ10 | Rizzi C.A. (2010) master's dissertation on SEM and AFM characterisation of aluminium products to cut rejection, Universidade Federal de Pernambuco | https://repositorio.ufpe.br/handle/123456789/1275 | AB |
| PG-YI | Yi X., Meng H., Tian C., "Analysis of the causes of aluminium foil strip breaks by scanning electron microscopy" (in Chinese; venue not established; read on a document-sharing site) | https://www.renrendoc.com:8443/paper/239106225.html | EX |
| PG-WANG20 | Wang H. (2019/2020) "Causes of strip breaks of aluminium foil in production and use" (in Chinese), a general engineering journal | http://www.chinaqking.com/yc/2020/2174901.html | EX |
| PG-HAS18 | Hasankhani M., Mohamadi M., Bagherpour A. (2018) "Investigation of mechanism and causes pinhole and strip break formation in thin aluminum foil", 5th Iran International Aluminium Conference | https://civilica.com/doc/897793/ | AB |
| PG-ABR24 | Abreu T.R., Maciel A.M.A. (2024) "Development of machine learning models to predict strip breakage during the aluminium cold rolling process", IEEE SMC | https://doi.org/10.1109/smc54092.2024.10831609 | AB |
| PG-RUS20 | Rusnák J., Malega P., Svetlík J., Rudy V., Šmajda N. (2020) "The research of the rolling speed influence on the mechanism of strip breaks in the steel rolling process", Materials 13 (= P4-PMC, title only before) | https://pmc.ncbi.nlm.nih.gov/articles/PMC7475901/ | EX |
| PG-BEL20 | Belskiy S.M., Shopin I.I. (2020) "On issue of strip's break during cold rolling" and "Statistical regression analysis of breakages in cold rolling", IOP Conf. Ser. Mater. Sci. Eng. 969 | https://doi.org/10.1088/1757-899x/969/1/012072 ; https://iopscience.iop.org/article/10.1088/1757-899X/969/1/012074 | EX |
| PG-CHE19 | Chen Z., Liu Y., Valera-Medina A., Robinson F. (2019) "Characterizing strip snap in cold rolling process using advanced data analytics", Procedia CIRP | https://doi.org/10.1016/j.procir.2019.03.078 | EX |
| PG-ZHA09 | Zhao X. (2009) "Strip break and control of double stand reversing cold rolling mill", Shandong Metallurgy | https://en.cnki.com.cn/Article_en/CJFDTOTAL-SDYJ200903013.htm | AB |
| PG-CSA13 | Shi H., Yu Z., Chen B. (2013) "Development of super-thin < 6 µm aluminum foils", Mining & Metallurgy (Taiwan) 57(4):27-47 | https://www.airitilibrary.com/Article/Detail/04510011-201312-201401270033-201401270033-27-47 | AB |
| PG-CN729 | CN102921729A, method to improve the surface quality of double-zero foil stock (patent) | https://www.xjishu.com/zhuanli/23/201210453230.html | EX |
| PG-CN483 | CN102284483B, production process for rolling light gauge aluminium foil (patent) | https://patents.google.com/patent/CN102284483B/en | EX |
| PG-YOK95 | Yokote T., Fukui K., Miyanaga M., Watuji T. (1995) "Production of aluminum foil and powder", J. Japan Inst. Light Metals 45 | https://doi.org/10.2464/jilm.45.162 | EX |
| PG-SENDZ | "The Sendzimir Manual" (2000), chapters 10 and 13 (tension), read on a document-sharing copy | https://pdfcoffee.com/the-sendzimir-manual-5-pdf-free.html | EX |
| PG-US354 | US 6,003,354 "Extrusion rolling method and apparatus" (patent; prior-art paragraph on tensions) | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6003354 | EX |
| PG-LIY15 | Li Y., Yan X. (2015) "Rolling process for double-zero aluminium foil in four passes" (conference paper, in Chinese; read on a document mirror) | https://faveira.com/doc/ZVKvKfag3Wk | EX |
| PG-DEF | Table of common foil rolling defects, causes and measures (in Chinese; author and venue not established) | https://www.renrendoc.com/paper/526943083.html | EX |
| PG-YANG25 | Yang J., Li Z. (2025) "Control of edge cracks in 1060 twin-roll cast stock" (in Chinese) | https://doi.org/10.33142/aem.v7i1.15243 | EX |
| PG-WU23 | Wu S. et al. (2023) "Twin-roll casting of extra-wide fin stock" (in Chinese) | https://www.fx361.com/page/2023/1102/24073936.shtml | EX |
| PG-LI19 | Li Z. (2019) "Causes of edge build-up on cold-rolled double-zero foil stock and measures" (in Chinese) | https://doi.org/10.33142/aem.v1i5.1151 | EX |
| PG-HONG00 | Hong Q., Lu D. (2000) "Producing 6.0 µm foil from twin-roll cast stock", Light Alloy Fabrication Technology 28(9) (in Chinese; poor text layer) | https://www.doc88.com/p-90926485612.html | EX |
| PG-MAK | Makhanya L., "Optimisation of cold rolling process parameters to improve surface quality of the AA 3003-H22 treadbright coils", master's treatise, Nelson Mandela University | https://hdl.handle.net/10948/2015443 | EX |
| PG-FANG | Fang L., "Study of additive for aluminum cold rolling lubrication", master's thesis, University of Windsor | https://www.collectionscanada.gc.ca/obj/thesescanada/vol2/OWA/TC-OWA-5135.pdf | EX |
| PG-CAO06 | Cao Y. (2006) "Analysis of herringbone marks defect during aluminum foil rolling" | https://exa.ai/library/publication/l4jz1sv2jfq (index record) | AB |
| PG-YAL10 | Yalçın A., Ergün D., İnanç Uçar Ö., Özdemir D. (2010) "Determination of aluminum rolling oil additives and contaminants using infrared spectroscopy ...", Vibrational Spectroscopy | https://doi.org/10.1016/j.vibspec.2010.05.002 | EX |
| PG-INN19 | "Cold and foil rolling lubricants: monitoring" (consultancy article, 2019) | https://www.innovaltec.com/rolling-lubricants-monitoring/ | VP |
| PG-Q8 | "Maintenance of cold rolling oils in use" (oil supplier article, 2024) | https://www.q8oils.com/metalworking/cold-rolling-oils/maintenance-of-cold-rolling-oils-in-use/ | VP |
| PG-ALC26 | Trade article on white stain on aluminium coil (April 2026) | https://www.alcircle.com/blog/aluminium-coil-surface-defects-investigating-white-stain-formation-causes | VP |
| PG-US423 | US 6,358,423 "Method of treating and conditioning circulated rolling oil" (patent) | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6358423 | EX |
| PG-ADK95 | Adkins D. (1995) "Using automatic particle counting to monitor aluminum cold mill coolant", Lubrication Engineering | https://osti.gov/scitech/biblio/111276 | AB |
| PG-ERG05 | Ergun D., Dundar M., Keles O., Celebi E. (2005) "The role of rolling lubrication cleanliness on the surface quality of cold rolled aluminum sheets", STLE Annual Meeting | https://research.itu.edu.tr/en/publications/the-role-of-rolling-lubrication-cleanliness-on-the-surface-qualit/ | AB |
| PG-BUF | A grinding-wheel maker's roll grinding manual (fault tables) | https://www.buffaloabrasives.com/pdf/Roll%20Grinding%20Manual.pdf | VP |
| PG-VIB | A vibration consultancy's three-part case on chatter marks of an aluminium cold mill (2025) | https://www.vibremo.com/post/chatter-marks-solution-confirmed | VP |
| PG-VIN | Vines D., "Diagnosing cold mill chatter through mill stand hydraulic monitoring and roll shop grinder testing", Iron & Steel Technology | https://www.altasol.com/wp-content/uploads/2018/09/case_study_mill_chatter.pdf | EX |
| PG-PIM22 | Pimenov V.A. (2022) "Analysis of the influence of technological modes and the state of equipment on the occurrence of vibrations during continuous cold rolling", Chernye Metally | https://doi.org/10.17580/chm.2022.05.08 | AB |
| PG-KROT | Paper on chatter in tandem cold mills (drive couplings, chock backlash, bending) | https://metaltehnomash.com.ua/PDFiles/article_05.pdf | EX |
| PG-ABB2S | "Improvement of thickness tolerances for a two-stand aluminum cold rolling mill" (supplier paper) | https://library.e.abb.com/public/5760448a863657428525796500748dea/Improvement_Thickness_Tolerances_3BDD017154EN_final.pdf | VP |
| PG-ABB04 | "Advanced mill control" (supplier review article, 2004) | https://library.e.abb.com/public/76bffa60a31d625cc1256f57004df84c/44-49%204M891.pdf | VP |
| PG-ZHA17 | Zhang F., Wang X., Zong S., Ling Z., Pei H. (2017) "Application of comprehensive AGC system for aluminum twin-stand cold rolling mill", Int. J. Control and Automation 10(6) | https://doi.org/10.14257/ijca.2017.10.6.06 | EX |
| PG-AND81 | Andou N., Saiki T. (1981) "Methods of reducing off gauge lengths in cold rolling", Tetsu-to-Hagané 67(15):2532 | https://doi.org/10.2355/tetsutohagane1955.67.15_2532 | FT as extracted (Japanese) |
| PG-AAWS | "Guidelines for minimizing water staining of aluminum" (a trade association) | https://www.aluminum.org/sites/default/files/2021-11/WaterStainingGuidelines.pdf | FT of the part read |
| PG-AATR7 | "Guidelines for in-plant handling of aluminum plate, flat sheet and coil" (the same association) | https://www.aluminum.org/sites/default/files/2021-10/Guidelines_for_in_plant_handling_of_aluminum_plate_flat_sheet_and_coil.pdf | EX |
| PG-EAA18 | "Environmental profile report: life-cycle inventory data for aluminium production and transformation processes in Europe" (February 2018) | https://european-aluminium.eu/wp-content/uploads/2023/01/European-Aluminium_Environmental-Profile-Report-2018_full-version.pdf | FT of Tables 5-2 and 6-1 |
| PG-EAA25 | The same report, version 2.0 (May 2025) | https://european-aluminium.eu/wp-content/uploads/2025/05/European-Aluminium-Environmental-Profile-Report_v2.0_May-2025.pdf | FT of Tables 5-1 and 6-1 |
| PG-CUL13 | Cullen J.M., Allwood J.M. (2013) "Mapping the global flow of aluminum: from liquid aluminum to end-use goods", Environ. Sci. Technol. 47, with supporting information | https://doi.org/10.1021/es304256s | EX |
| PG-MIL11 | Milford R.L., Allwood J.M., Cullen J.M. (2011) "Assessing the potential of yield improvements, through process scrap reduction, ...", Resources, Conservation & Recycling 55(12):1185-1195 | https://doi.org/10.1016/j.resconrec.2011.05.021 | AB |
| PG-GB21351 | GB 21351-2023, norm of energy consumption per unit production of wrought aluminium and aluminium alloys, Table 10 | https://www.docin.com/p-5019824662.html ; reprinted in https://fgw.wuhan.gov.cn/zfxxgk/zfxxgk_1/qtzdgkwj/202507/P020250815407653042237.pdf | EX |
| PG-YS694 | YS/T 694.3-2017, the same subject, part 3: foils | https://www.duodown.com/biaozhun/2714893.html | EX |
| PG-SH21 | A city's industrial energy-efficiency guide, 2021 edition | http://www.csrcare.com/Law/ShowPdf?id=228428 | EX |
| PG-YUN20 | A foil division's half-year work summary for 2020, posted on a document site; not a publication | https://www.jiaolianx.com/lunwen7/8076.html | EX, unverified |
| PG-MAR14 | Martín V., Farley T. (2014) "Problem solving at a cold rolling mill", Aluminium International Today | https://dialnet.unirioja.es/servlet/articulo?codigo=4595269 | CIT |
