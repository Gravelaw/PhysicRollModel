# Four plant defect names against the tool: sticking before annealing, bright spots on a single surface, "line mark", off-gauge in the coil body; and a survey of catalogue names without an entry

Read-only research (2026-12-22). Nothing in the repository was edited, committed or pushed, and nothing was posted to GitHub. Web queries used generic technical terms only; no company, plant, person or project name was put in a query or a fetched address.

**Reading tags**, as in `other-defects-and-nip.md`. FT = read in full. EX = read in part. AB = abstract only. SN = search snippet. VP = vendor, producer, trade or training page. CIT = known only through another source. `[computed here]` = my arithmetic, not a published number. `[our reading]` = an inference of this note, not a published statement. `[from memory]` = recalled, not verified. Earlier ids (OD-, GP-, PG-, SS-, PK-, P4-, BF-, PQF-, TM-, L2-) are those of `docs/research/band-screening-2026-11/`; new sources carry `DG-` and are listed in "Sources" below. Translations from Chinese and Japanese are mine.

**What was read again at first hand for this note:** the Aluminum Association's QCA-1 (all definitions) [OD-AA FT]; chapters 5.3 to 5.9 of the Global Advisory Group's terms [OD-GAG, FT for those chapters]; the European foil rollers' catalogue as its 17-page file [OD-EAFA FT]; both Chinese defect standards through OCR copies [OD-GB4, OD-GB3, FT, figures not seen]; clause 7 of EN 546-4 through a third-party copy [PQF-EN5464, FT for that clause].

---

## The findings that matter most

1. **Sticking before annealing is a published fault, but no catalogue gives it a name of its own and no source gives a limit.** One plant study of foil breaks describes it exactly: two laps adhere in winding, cannot be parted at the next pass and tear; causes heavy oil mixed in locally, oil aged locally, or too little spray locally [DG-SEM EX]. The foil standard's "sticking" names slitting tension and the oil beside the anneal [OD-GB4 FT]. The strip standard has a second form, "sticking trace": point, patch or strip scars mirrored on the two laps [OD-GB3 FT]. One patent gives the only before-and-after number found (5 % to 0.2 % of coils) [DG-CN699 EX].
2. **No winding-pressure, tension, ironing-roll or residual-oil limit for sticking was found, for annealed or hard foil.** This confirms the earlier "not found" (`plant-gaps-equipment-automation-downstream.md`). The only numeric acceptance test, the hanging length of at most 2 m, "applies to fully annealed aluminium foil in the gauge range 6 µm to 50 µm" [PQF-EN5464 FT clause 7]. Hard foil has no standard stickiness test.
3. **The tool's interlayer pressure can still be put beside three published yardsticks**, all indirect: the pressures at which the one stack law was measured (0.4 to 3.8 MPa); the published rule that solid-state welding of aluminium needs a normal stress above the yield stress and a threshold surface stretch [DG-CA14 EX]; and the web-handling statement that pressure near the core is about twice that in the body [DG-GOOD05b EX]. They say where sticking is likely and that pressure alone cannot weld oily laps; they do not say when it starts.
4. **"Bright spot" is defined in every catalogue only for the matt side of doubled foil.** For a single rolled surface there is no catalogue entry of that name [OD-AA, OD-GAG, OD-EAFA, OD-GB4, OD-GB3, all FT]. Five published things can look like one: a roll-borne gloss patch, a place where the oil film broke, a lap-contact mark, a liquid stain, and a smooth dent. A rule row per cause can be written; four of the five checks reuse questions the app already asks.
5. **"Line mark" has at least ten published meanings along the strip.** Eight map to entries the tool has, two of them only in part; two have none: a line at a fixed distance from the edge (knife or gauge-head mark) and short grit scratches from roll grinding. Lines across the strip map as well, except a fine crosswise streak without relief. The nearest catalogue names are "bright line" [OD-GB4] and "mill lines" [DG-CAT92 VP].
6. **Off-gauge in the body: nothing new in numbers.** The gaugemeter relations are textbook and the tool already computes every sensitivity asked for (`foil_gauge.gauge_sensitivities`). No measured sensitivity for a foil mill was found; one 1959 paper measured the response of gauge to a sinusoidal speed change on a foil mill and is closed [DG-JS59 AB].
7. **Survey: 59 rows of names (about 190 single names) have no entry of their own in the tool.** Fifteen rows are worth adding; the rest are outside a cold or foil mill, covered in substance, or have nothing published that would separate causes. Table in Part E.

---

## Part A. Coil sticking or blocking before annealing

### A1. What is published

**Definitions.**

- "Adherence of contacting foil surfaces in a coil sufficient to interfere with the normal ease of unwinding" [OD-GAG FT 5.9.5]. No cause, no temper.
- Foil standard, "sticking" (粘连): a single lap is hard to open, several laps come off as a plate, the free-fall length does not meet the standard. Causes: (a) unsuitable rolling-oil properties; (b) slitting tension too high; (c) unsuitable anneal [OD-GB4 FT 2.13]. Two of the three causes act before the anneal.
- Strip standard, "sticking trace" (粘伤): "scars as points, patches or strips, caused by adhesion between sheets or between laps of a coil. The two sheets or laps are often symmetric, sometimes periodic." Causes: (a) local pressure on hot sheet or strip; (b) coiling tension too high in cold rolling, "arising through annealing"; (c) coiling tension too high in hot rolling [OD-GB3 FT 2.16]. A plant document words it "pressure between laps too high" and adds: tension too high in uncoiling or coiling, coil clamps too tight, annealed coils moved while still hot [DG-CR VP EX].
- The Aluminum Association has no sticking entry for bare sheet. Its nearest is "mottling, pressure: non-uniform surface appearance resulting from uneven pressure distribution between adjacent layers", listed under coated sheet [OD-AA FT].
- The European foil catalogue has no sticking entry. Its "friction marks" (Spanish heading: "welding between laps") are "micro sliding movements under load/pressure due to insufficient tension at recoiler", near the core, in annealing, back-winding or separating [OD-EAFA FT].
- A producer's foil catalogue of 1992 defines stickiness by the test and by the anneal only: residual oil "can polymerise and form weak bonds with the metal" [DG-CAT92 VP EX].

**Causes named for the as-rolled coil (before any anneal).**

| Cause | What the source says | Source |
|---|---|---|
| Heavy oil mixed in locally | Break type "sticking break": laps adhere in winding, cannot be parted at the next pass's unwinding and tear. A layer of aluminium is found stuck on the foil under the microscope. Occasional, a small share of more than 200 break samples of 6 to 6.5 µm 1235 foil, no pattern. | DG-SEM EX |
| Rolling oil aged locally | Same study. | DG-SEM EX |
| Too little spray locally | Same study. The conventional cure for sticking damage in the coil is "to lower the rolling speed or to thicken the oil film on the strip". | DG-SEM EX; DG-CN699 EX |
| Strip moving sideways as it winds | High-speed rolling of high-strength strip: deformation heat, poor shape or uneven lubrication make the strip travel sideways; the laps lie crossed, the stress between laps concentrates, and "coiling sticking damage" follows. | DG-CN699 EX |
| Winding tension too high | Named for cold-rolled strip and for slit foil. | OD-GB3 FT; OD-GB4 FT; DG-CR VP |
| Ironing-roll pressure and rewind tension at the separator | Named as the controls against oil stain and sticking. Nip force too high: laps stick in the anneal. | OD-WANG05 AB; GP note (US 3,680,804, EX) |
| Doubling oil missing or uneven | "When severe, the two sheets cannot be separated." | OD-GB4 FT 2.36 |
| Doubling oil unsuited | A doubling oil with 5 to 10 % of ester or lauryl-alcohol additive is claimed to cure "thin foil that is hard to separate at the slitter". | DG-CN194 AB |
| Uneven residual oil; too much spindle oil in the lubricant | Laps slide a little on uncoiling and rub (listed under rub marks, not sticking). Too much oil on the surface is listed under telescoping. | DG-HB VP EX |
| Other oils entering the rolling oil | Already held: mill oils measured at 0.68 to 5.9 % by weight in nine systems of one plant; "sticky foil" among the consequences. | PG-YAL10 EX |

**Numbers found, with their conditions.**

- 3104 strip at 700 m/min or more: coils with coiling sticking damage about 5 % with a work-roll Ra of 0.4 µm, about 0.2 % with Ra at or above 0.55 µm. The patent's explanation is more friction in the roll gap, so less sideways travel [DG-CN699 EX; one patent, "industrial statistics", no sample size].
- Hard double-zero foil carries a residual oil film of "about 0.02 to 0.2 µm"; no visible white oil trace is allowed at the mill exit; the final pass should not exceed 500 m/min; taper tension at the slitter 6 to 32 % by width [DG-ZN VP FT; a trade repost of a plant paper, its reference for the film not seen].
- Residual oil, three sources that do not agree: about 10 mg/m² before the anneal [SS-S74 EX]; 0.15 to 1.0 mg/m² as rolled in a battery-foil patent [P4-US974 EX]; 0.02 to 0.2 µm, which is 16 to 160 mg/m² at 800 kg/m³ `[computed here]` [DG-ZN]. The spread is three orders of magnitude. No source gives the method for the as-rolled value.
- Stickiness test: hanging length at most 2 m, annealed foil of 6 to 50 µm only, at room temperature, after removing at least 3 mm of build-up [PQF-EN5464 FT clause 7]. The Chinese method is for annealed foil up to 0.05 mm; the coil may be at most 5 °C above room temperature (as I read a clumsy translation); the 2016 edition adds a local method for the edges of coils wider than 800 mm [DG-GB22638 EX]. One plant reports 200 mm or less on 6 to 7 µm foil annealed at 220 to 240 °C, and "sticks easily" at 250 to 280 °C [DG-ZN].
- After the anneal, sticking is put down to polymerised oil residue, not to the oxide, in one thesis and the study it cites [PK-S16 EX here, part 2, 8.2 and 10.1]. This disagrees with the oxide explanation of OD-TOY13 and SS-S74. Both are after-anneal statements.

**Web handling (film and paper, not aluminium).**

- "Many webs, either coated or uncoated, may wring or bond to the next layer in the winding roll when subjected to sufficient pressure ... the web may tear or burst during subsequent unwinding." The force to separate "can be calculated with knowledge of the surface energies". Where these are unknown, a stack is pressed in a testing machine at rising pressure "until the pressure which will cause the layers to bond together can be found", and the winding model is then used to keep below it [OD-GOOD05 EX here; DG-GOOD05b EX]. That is a method. No pressure for any metal is given.
- With constant winding tension the pressure "nearly doubles in the vicinity of the core"; an operator can cure blocking in the body and still have it at the core [DG-GOOD05b EX].
- Storage changes the pressure: "film/paper blocking (increased interlayer pressure) and roll shifting/cinching (decreased interlayer pressure)". A core that expands more than the web raises the pressure near the core when heated and lowers it when cooled [DG-LC01 EX; DG-LC03 AB].
- Quantities named for blocking of coated board: pressure, temperature, time, smoothness, film thickness, electrostatic forces; test at 3.4 kPa and 38 to 67 °C [DG-TJ10 EX; polymer coatings, the mechanism does not carry over].

**Solid-state welding of aluminium (to judge "lap welding").**

- Roll bonding of aluminium needs a threshold reduction: about 21 % for degreased and scratch-brushed commercial-purity strip [DG-EIZ09 AB]; "approximately 35 %" in another reading, "independent of the normal contact stress" [DG-CA14 EX, citing others]. "A normal contact stress above the materials' uniaxial yield stress is necessary to produce a strong bond" [DG-CA14 EX]. Electropolished surfaces "did not bond even with an approximate 80 % deformation"; contaminant films inhibit bonding; clean metal "does not result in bonding unless there is also some shear displacement" [DG-LI08 EX].

**Static charge.** Nothing found for bare aluminium foil coils. The strip standard uses the word for traffic marks in transport ("friction produces static electricity", OD-GB3 2.21), which reads as a loose explanation of fretting.

### A2. Our reading

1. **Three different faults are called sticking before the anneal**, and they have different checks:
   - *a viscous or gummed film between the laps* (heavy oil, aged oil, a drip): local, under a drip point or in a lane; the laps part cleanly when pulled slowly and tear when pulled fast `[our reading: a viscous resistance grows with speed, a weld does not]`;
   - *lap damage with metal transfer* (the "sticking trace", the "aluminium layer stuck on the foil"): points or patches mirrored on the facing lap; needs sliding under pressure with too little oil;
   - *a pack whose two sheets will not part*: doubled passes only; follows the doubling-oil applicator.
2. **Pressure alone cannot weld oily laps in a coil.** The tool's stack law is measured to 3.8 MPa. Hard foil has a strength of about 140 to 260 MPa (the hard-temper values the catalogue holds). The ratio is 0.002 to 0.03 `[computed here]`, against a published need of more than 1, plus a surface stretch of 21 to 35 % that a wound lap does not have. So "tight coil" sticking before the anneal must come through the oil film or through sliding, not through pressure as such. Where the published sources name tension as the cause (OD-GB3, OD-GB4), the route is either the anneal that follows or lap slip under that pressure.
3. **A clean, thin film of rolling oil cannot hold the laps by surface tension to a degree that matters.** Parting two wetted faces costs at most twice the oil's surface tension, about 0.05 N per metre of width with 0.027 N/m `[computed here; surface tension from memory]`. The standard's 2 m of hanging foil weighs 0.33 N/m at 6.3 µm and 0.64 N/m at 12 µm `[computed here: 2700 kg/m³ × 9.81 × gauge × 2 m]`. The plant value of 200 mm at 6 to 7 µm is 0.03 N/m, of the size of the surface-tension term. So a coil that fails by a wide margin has something other than clean rolling oil between its laps. This is an order-of-magnitude argument, not a model.
4. **Where sticking is likely in a coil**, if it comes at all `[our reading from DG-GOOD05b, OD-TOY13, DG-LC01]`: near the core (highest pressure); in a lane where the ironing roll bears harder or the profile has a ridge; at the edges where burr or a raised edge locks the laps. A coil wound warm on a steel core and cooled gains pressure near the core, because aluminium shrinks more than steel (23 against 12 × 10⁻⁶ per K, `[from memory]`); the tool's winding model has no thermal term (`wound_roll.LIMITATIONS`).
5. **Static charge is not a cause for a metal coil** `[our reading]`: the foil conducts and is earthed through the mandrel. No source supports or contradicts this.

### A3. What can be built from existing equations

| Line | Existing number | Criterion beside it | Source of the criterion | How sure |
|---|---|---|---|---|
| Pressure between the laps, highest value and where (core, body, lane) | `wound_roll` radial pressure by layer; lane model | "Inside or outside 0.4 to 3.8 MPa, the pressures at which the stack law was measured" (exists as a flag). New: "about twice the body value near the core is usual". | L2-OND20 FT; DG-GOOD05b EX | The range is a measurement range, not a sticking limit. Say so. |
| The same pressure as a share of the strip's flow stress | pressure ÷ flow stress of the pass | "Far below 1: pressure alone does not weld laps; look for heavy oil or for slip." | DG-CA14 EX (bonding needs normal stress above yield) | Sound as an exclusion. It is not a threshold for sticking. |
| Air film past the ironing roll against the roughness of the two faces | `nip_air_film_*`, strip roughness | "Film below the combined roughness: the laps touch on their peaks." | SS-S58 (traction lost above about three times the combined roughness, earlier note) | Published for traction of webs; its use for sticking is our reading. |
| Lap slip margin | pressure by lap and the torque criterion (exists for an assumed friction range) | Slip under pressure is the published route to sticking damage. | OD-GB3 FT; DG-CN699 EX; OD-EAFA FT | The friction of oily foil laps is still unpublished. |
| Hanging-length yardstick | gauge | "2 m of this foil weigh x N per metre of width" | PQF-EN5464 FT (annealed foil only) | Arithmetic. The standard does not apply to hard foil; show it as a scale only. |

Not buildable without a new input: anything in mg/m² (the app does not ask the residual oil); the thermal change of pressure in storage (no thermal term in the winding model; a published model exists for film, DG-LC01).

### A4. What needs a criterion the search did not find

- A pressure, tension, ironing-roll load or coil density above which hard foil sticks. Not found.
- A residual-oil amount or an oil viscosity above which hard foil sticks. Not found; the three published oil amounts disagree by three orders of magnitude.
- A measured unwinding or peel force of as-rolled foil. Not found. The only forces are for annealed 5 µm laboratory coils (SS-S74, held).
- Storage time and temperature against sticking of hard coils. Not found. Held: the dyne value of hard battery foil falls over 100 days [GP note, CN113385536B], which is a different property.
- The published route to a criterion is a stack test at rising pressure on the plant's own oily foil [DG-GOOD05b]. That is a plant measurement the tool could take as an input.

---

## Part B. Bright spots on a single (not doubled) surface, and on the bright side

### B1. What is published

**Definitions: only the doubled case.**

- "Broken matts: bright spots on matt side of mechanical origin, only visible in double foil at last pass" [OD-EAFA FT]. "Broken matte finish: non-uniform surface on the matte side of pack rolled foil, caused by bright spots" [OD-GAG FT]. "Bright dot (亮点): in doubled rolling, unevenly distributed shining points on the matt side" [OD-GB4 FT]. Trade texts repeat it and call it "peculiar to foil rolling" [DG-MA20 EX; DG-TG VP].
- QCA-1 has no "bright spot". GB/T 26492.3 has none. The European vocabulary standard EN 12258-1 has the same chapter headings as the GAG glossary and, for foil, the same seven terms (roll holes, perforations, pinholes, broken matte finish, sticking, strain mark, looper lines), with the same wording for sticking [DG-EN12258 EX: a national term list of the standard; its full text was not read]. So it has no bright-spot term for a single surface either.

**Published things that give a bright spot or patch on a single surface.**

| What | Published description | Direction, repeat | Source |
|---|---|---|---|
| Roll-borne gloss unevenness | "Roll print, roll hole, uneven gloss: caused by the roll, as points, lines or areas; the most marked feature is that it comes periodically." Causes: wrong grinding, foreign matter damaging the roll, stock faults printing the roll, roll fatigue, rolls striking or skidding on each other. | repeats at a roll circumference | GP-R13 VP; DG-DAL11 VP FT |
| Shallow roll print | "Print not through: shallow, does not tear the foil, leaves only a whitish mark." | repeats | DG-DAL11 VP FT |
| Roll bruise | "A greatly enlarged roll mark whose height or depth is very shallow." | repeats | OD-AA FT; OD-GAG FT |
| Burnish | "A bright region on the sheet caused by excessive roll surface wear." | a region or lane, does not repeat | OD-AA FT |
| Uneven roll roughness or roll damage | "If the roll surface roughness is uneven or damaged, or the stock has flawed places, bright spots also form easily." Said in a passage on doubled foil. | not stated | DG-TG VP |
| Local contact of roll and strip through the oil film | "Crescent": a broken surface "brighter than the base material"; causes direct contact "due to low level of load bearing additive", low viscosity, wrong tensions, heavy reduction (3003 tread sheet, one plant). | at the tread pattern | DG-MAK EX |
| Fewer oil pits | On the bright side of foil, gloss falls as the area of oil pits rises; pit area rises with speed and with oil viscosity (pack of 2 × 13.5 µm, rolls of Ra 0.02 µm, 100 to 500 m/min, 1.21 and 1.76 mm²/s). Pit depth rises linearly with speed and viscosity. | whole surface, measured | DG-SATO1 EX; DG-SATO2 EX; SS-S72 AB |
| Lap contact in the coil | Sticking trace (Part A); pressure mottling. | mirrored on the facing lap | OD-GB3 FT; OD-AA FT |
| Liquid or foreign matter | "Stains: surface appears glossier in scattered areas, randomly distributed with light/dark contrast. Purely visual ... During further rolling stains can become streaks." Cause: contamination by foreign substances. | random | OD-EAFA FT |
| Smooth dent | "Single or periodic depressions or bumps", smooth; from a roll or guide roll, a dirty sleeve or core, matter wound in. | single or repeating | OD-GB4 FT; OD-GB3 FT |
| Uneven incoming surface | "Uneven brightness: uneven roughness of the stock, differences in composition, uneven oxide film; patches of uneven brightness on the roll printed on; poor flatness control; a wrong intermediate anneal." | follows the stock or the roll | DG-DAL11 VP FT |

No source gives a size, a count or a threshold for any of these.

### B2. Our reading

- On a mixed-film surface the bright places are those where the roll touched and burnished the strip, and the dull places are those full of oil pits. So a bright spot on the bright side is either a place of thinner film (local heat, less oil, heavier local load) or a print of a smoother place on the roll. The pit measurements support the first half [DG-SATO1]; no source states the second half for spots.
- For battery foil (single sheet, hard), the three likely readings of "bright spots" are, in the order a plant can check them: roll-borne (measure the spacing), lap contact (look at the facing lap), dent from debris (magnifier). `[our reading]`

### B3. The checks that separate them

| Check | Points to | Already asked in the app |
|---|---|---|
| The spots repeat at a measured spacing | a roll (work roll, backup roll, a roll outside the gap) | yes (`pitch_observations`), not for kind spots |
| Gone after a work-roll change | the work roll | yes |
| A mirror image on the facing lap; stronger near the core | lap contact in the coil | yes (`mirror_image_facing_lap`, `damage_near_core`), for kind scratch |
| It wipes off, or changes after degreasing a sample | a liquid stain | yes (`wipes_off`) |
| Under a magnifier: a smooth dent, or a flat burnished patch with the roll's grinding lines and no pits | dent from debris, against film breakdown or roll print | no |
| It changes with speed or oil temperature | film breakdown | yes (`tracks_speed_changes`) |
| It follows the mother coil | the stock | yes (`follows_mother_coil`) |

### B4. What can be built, and what is missing

- Rule rows only (in "Proposed rule rows and computed lines" below). The pitch matcher serves the roll-borne row as it does for holes and scratches.
- The film ratio the tool computes gives a direction for the film-breakdown row (a thinner film means more roll contact). There is no published model of a spot.
- Missing: any size or count limit; a customer's or standard's definition for single-sheet foil. GB/T 33143 forbids "severe" bright lines and matt-side faults by limit sample (held, BF-S1); it has no bright-spot clause for the single sheet in the part held.

---

## Part C. "Line mark"

### C1. What plants and catalogues mean by it

No catalogue read has an entry "line mark". The published terms a plant may mean:

| Meaning | Published definition | Direction | Repeats? | Named causes | Source |
|---|---|---|---|---|---|
| Bright line (亮线) | "A continuous bright stripe along the foil, with a clear difference in colour from the rest" | along | continuous | bright line already on the stock; a roll wiper not running true scratches the roll; a foreign body scratches the roll | OD-GB4 FT 2.34 |
| Mill lines (线条) | "Fine lines along rolling, wide or narrow, brighter or darker", mostly in finishing passes | along | continuous | too little lubrication between foil and work roll; lines on the backup roll printed onto the work roll; dirty wipers holding foil or dirt. Cures include chromed rolls | DG-CAT92 VP EX |
| Bright line, trade list | as above | along | continuous | additive badly dissolved, uneven or weak lubrication; paired rolls of unlike diameter; a spot of foreign matter on the backup roll that, with time, builds round the whole circumference of the work roll | DG-DAL11 VP FT |
| Roll streak (mill buff streak) | "Non-uniform surface appearance parallel to the rolling direction ... uneven wiping action on the upper backup roll(s)" | along | continuous | backup-roll wiping | OD-AA FT |
| Burnish streak; rolling stripes | "Bright region ... excessive roll surface wear"; "on gloss side only, constant in rolling direction" | along | continuous | local roll wear; roll damaged by foreign material in the foil | OD-AA FT; OD-EAFA FT |
| Two-tone, pass line | "Sharp color demarcation ... rolling wide metal after narrower metal" | along | continuous | work-roll coating | OD-AA FT |
| Grinding streak; feed mark (辊花); roll grind | "Streak with a helical pattern appearance transferred ... from a work roll"; "regular, parallel stripes along rolling or at an angle, from grinder vibration" | along or at an angle | regular spacing | roll grinding | OD-GAG FT; OD-GB3 FT 2.42, 2.24 |
| Grinding-wheel marks (砂轮印) | "Thin scratches about 5 to 10 cm long" printed from grit scratches on the roll; "a scratch of lower gloss" | along | at the roll circumference | coarse or blunt grit, wheel not dressed, dirty grinding fluid | DG-CAT92 VP EX; DG-DAL11 VP FT |
| Black line, black streak (黑条), dirt streak, grease streak | "Black line-shaped defects along rolling"; "narrow discontinuous streak caused by excessive lubricant dripping" | along | broken or continuous | poor or dirty lubrication, scratched strip, dirty guides, sludge (40 % aluminium fines, 60 % oil and its oxides), drips | OD-GB3 FT 2.29; OD-AA FT; OD-GAG FT; DG-SEM EX |
| Light and dark stripes | Dark stripe rougher than the bright one, roughness differing by 17.8 %, more oxygen on the dark stripe; put down to an oil film spread unevenly | along | continuous | uneven oil film | DG-LI18 AB |
| White streak (白条); structural streak | stripes along rolling from the cast strip | along | follows the stock | casting | OD-GB4 FT; OD-AA FT |
| Tension lines | parallel stripes at 5 to 20 mm spacing below 15 µm | along | continuous | low tension | GP-R13 VP (held) |
| Scratch, drag | "Straight, in the rolling direction ... sharp projection on equipment" | along | continuous | fixed point | OD-AA FT |
| Knife mark; mike mark | "Continuous scratch ... near a slit edge"; "narrow continuous line on both rolled surfaces ... near the rolled edge caused by a contacting micrometer" | along | continuous, fixed distance from the edge | slitter knife; contact gauge | OD-AA FT; OD-GB3 FT 2.17 |
| Lines across: chatter, bite mark, roll skid, crosswise streak (横纹), ripple marks | lines across the strip | across | regular | vibration; head end; sudden stop; slip in the gap | OD-AA FT; OD-GB4 FT 2.16; OD-GAG FT |

One abstract reports scratches and light strips on foil work rolls cured by changing the grinding wheel used for the backup rolls [DG-REN05 AB].

### C2. Mapping to the tool

| Meaning | Existing entry | Fit |
|---|---|---|
| Bright line from a scratched or worn roll; rolling stripes; burnish; two-tone | bands: `roll_surface_band` | good; the wiper and roll-change questions exist. The name "bright line" is not in its text. |
| Line printed from the backup roll; roll streak | bands: `roll_surface_band`, `backup_roll_borne_marks` | partial: `backup_roll_borne_marks` is a repeating mark, not a continuous line |
| Grinding streak, feed mark | bands: `grinding_feed_marks` | good |
| Grinding-wheel marks (short grit scratches) | bands: `work_roll_borne_marks` (by pitch only) | none by name |
| Lubrication line; light and dark stripes | bands: `heat_streak_or_film_variation` | good in mechanism; that cause is worded for bands, not for a fine line |
| Black line, dirt streak, grease streak | bands: `oil_carryover_drips_or_stain`; spots: `drips`, `rolled_in` | partial: kind spots has no "dark line" look |
| White streak, structural streak | spots: `casting_streak` | good |
| Tension lines | bands: `foil_tension_lines` | good |
| Scratch from a fixed point | scratch: `fixed_point` | good |
| Knife mark, mike mark (fixed distance from the edge) | none | none |
| Lines across | bands: chatter causes, `work_roll_borne_marks`; thickness: `stop_mark` | good, except the crosswise streak without relief (none) |

### C3. What can be built

- A question before the causes: "Can you feel the line with a fingernail?" (yes: a scratch; no: a surface line). Then spacing, roll change, wiper cleaning, the stock, the distance from the edge. All but the last are asked today.
- Rule rows for the two meanings without an entry, and the name "line mark, bright line, mill line" added to the wording of `roll_surface_band`. Rows in "Proposed rule rows and computed lines" below.
- Nothing to compute beyond the pitch match. No source gives a width, a depth or a gloss difference for a line.

---

## Part D. Off-gauge in the coil body

### D1. What is published

**Relations.** The gaugemeter (spring) equation `h = S + P/M` is printed for an aluminium single-stand cold mill, with the remark that the stretch is not linear at low force and changes with width [OD-ZHF16 EX here, eq. 4 and 5]. With the strip's plastic stiffness `Q`, a gap move `δS` changes the force by `ΔP = −(M·Q/(M + Q))·δS` [BF-S52 FT, eq. 6], so the exit gauge moves by `δh = δS·M/(M + Q)` `[derived]`. Entry gauge, hardness, tension and friction enter through the force in the same way: `δh = (∂P/∂X)·δX/(M + Q)`. These are the relations `foil_gauge.gauge_sensitivities` already uses (`g_X = F_X/den`, `den = M_eff + K_kiss − F_h`).

**Sizes.**

| What | Size | Conditions | Source |
|---|---|---|---|
| Guaranteed thickness accuracy, 2 sigma | ±2 µm at 0.1 to 0.2 mm; ±3 µm at 0.2 to 0.4 mm; ±5 µm at 0.4 to 0.6 mm; ±6 µm at 0.6 to 1.0 mm (0.6 to 2 % of gauge `[computed here]`) | single-stand four-high aluminium cold mill, work rolls 370 to 400 mm | OD-ZHF16 EX here, Table 2 |
| Thickness deviation with tension control | "3 %" of product thickness (the abstract's wording is unclear whether at most) | 1350 mm strip and foil mill | DG-ZL06 AB |
| "3 % is hard in foil" | a coil can be several hundred thousand metres and run about 10 h; only tension and speed adjust the gauge | trade text | DG-DAL11 VP FT |
| Speed effect | −1.9 % (range −1.38 to −2.53 %) for 10 to 130 m/min, and −2.4 % (−1.54 to −4.12 %) for 25 to 80 m/min; the steep fall lasts 0.45 to 0.96 s; 0.5 % and 0.2 % after a sixth-power gap ramp | a four-high hot reversing mill for foil stock, work roll 860 mm; not a foil pass | BF-S52 FT here (held) |
| Entry deviation passing to the exit | 5 µm in, 1.5 µm out at 600 m/min and 2 µm out at 1200 m/min with mass-flow control | simulation only | DG-KIM04 EX |
| Hardness | a 2 % variation has "a large impact" on thin strip | supplier page, no figure | OD-ABB VP (held) |

**Causes named for out-of-gauge in the body** (beyond the six the tool has): the incoming coil's own gauge swings; the two coils of a pack differing in gauge; the gauge unsteady or in error; automatic gauge control not switched in; careless control [DG-CAT92 VP EX]. Held already: tension or speed at its limit (GP-R4 VP).

**Leads not read.** A 1959 paper varied the speed of a foil mill sinusoidally while rolling and measured the gauge response against frequency [DG-JS59 AB]: the only measured transfer function found, closed. Three Chinese papers by abstract: a finite-element study of speed on 45 µm entry foil [DG-HE07 AB], one of friction and tension on force and gauge [DG-YANG08 AB], and one on causes of thickness deviation with the mill's spring curve [DG-DONG06 AB]. A design paper for a foil-mill gauge control with a Smith predictor and tension and speed loops gives no sizes in its abstract [DG-SUN14 AB].

### D2. What the tool can compute without new data

- `dh/dh_in`, `dh/dY` (hardness), `dh/ds_e`, `dh/ds_x`, `dh/dμ`, `dh/du`, `dh/dT_oil` and `dh/dS`, at constant force, held position or an entered stiffness (`foil_gauge.gauge_sensitivities`, `speed_sensitivity`). These exist; they are shown in the gauge section, not beside the thickness rules of "Find causes".
- Head and tail off-gauge length and share (exists).
- New from those numbers, no new input: "a 1 % swing in entry gauge gives x % at the exit; a 2 % swing in hardness gives y %; the tolerance of this product is z %", shown beside the rows "Already in the incoming strip" and "Hard or soft place on the coil". The 2 % is the supplier page's example, not a measurement.

### D3. What is thin or missing

- No measured sensitivity of exit gauge to entry gauge, hardness, tension or speed on an aluminium foil mill is open. This repeats the earlier findings (`literature-second-pass.md` G-RG-06; `phase4-literature.md` 2.2 and Part 4) and adds one closed lead.
- No published off-gauge share or length for the body of a foil coil. Held: 49.5 m in 20 677 m on one foil-stock pass, and in-gauge shares on an aluminium tandem mill (TM-LC20, PG-ZHA17).
- The tool's `dh/du` rests on the unfitted friction-speed slope (L-FRIC-01). A line that shows it must carry that warning.

---

## Part E. Survey: catalogue names without an entry in the tool

**Catalogues.** (1) QCA-1, all of its about 105 defined terms and the cross-references of its index [OD-AA FT]. (2) GAG 001, the 134 terms of chapters 5.3 to 5.9 [OD-GAG FT for those chapters]. (3) The European foil catalogue, 12 headings and 6 sub-headings [OD-EAFA FT]. (4) GB/T 26492.4, 40 foil defects, and GB/T 26492.3, 58 plate, sheet and strip defects [OD-GB4, OD-GB3, FT through OCR copies]. (5) A producer's foil defect catalogue of 1992 with a plant's own table of rolling and slitting faults [DG-CAT92 VP, EX: the first 18 000 characters of a 50-page document; its own definitions stop in "water stain"].

**Method.** Every name was held against the 20 band causes (`band_diagnosis.HYPOTHESES`) and the 56 rule rows (`band_faults.RULES`). A name is listed when no entry carries it or its meaning. Synonyms are merged into one row. "Nearest" is the entry a user would land on today. Names the tool does cover under another word are listed after the table.

### E1. Names with no entry of their own

| # | Name (catalogues) | Short definition | Nearest existing entry | Worth adding |
|---|---|---|---|---|
| 1 | Sticking before the anneal (the as-rolled part of "sticking" OD-GB4; "sticking break" DG-SEM) | laps adhere in the coil and tear at the next unwinding | after_anneal: `wound_hard`, `sticky_oil` (after an anneal only) | **yes**: the owner's named gap; published causes exist (Part A) |
| 2 | Sticking trace (OD-GB3); pressure mottling (OD-AA, OD-GAG) | point, patch or strip marks from laps or sheets pressed or stuck together, mirrored on the two faces | scratch: `lap_slip` | **yes**: a second form of 1, with a clear check |
| 3 | Traffic mark, fretting, abrasion (OD-AA, OD-GAG, OD-GB3) | dark abraded oxide from laps moving in transit, mirror image | scratch: `lap_slip` | **yes**, small: a customer-side fault with a published check |
| 4 | Snaking (OD-AA, OD-GB3) | reversing sideways bows along the strip | coil: `alignment` | no: the alignment checks cover it |
| 5 | End-face pattern (OD-GB4; DG-CAT92) | radial lines or light and dark rings on the coil end; edge wave on unwinding; knife groove or setting, wavy shape at the slit | none | **yes**, small: the coil end is a battery-foil requirement (held, PQF-TZZB1203) |
| 6 | Black coil end (DG-CAT92) | black rings on the end face from slight sideways movement in winding | coil: `alignment` | no: one plant document |
| 7 | Pit; indentation; surface pitting; foreign matter wound in (OD-AA, OD-GAG, OD-GB3, DG-CAT92) | a depression not seen from the other side, from debris on finishing equipment or between laps | scratch: `dirty_roll` (repeating only) | no: housekeeping; it enters as a row of the bright-spot rules |
| 8 | Dent from a blow; damage; damaged edge; kink; handling scratch (OD-AA, OD-GAG, OD-GB3, OD-GB4) | impact or bending in handling | none | no: outside the mill |
| 9 | Expansion dent (OD-AA, OD-GAG); blister of foil (OD-GB4); orange-peel effect, exploded areas (DG-CAT92) | bulges, mottling or burst bubbles after annealing a coil, from oil vapour between the laps | after_anneal: `cooled_bulge` (a band, a different thing) | **yes**: three sources give causes (OD-GB4, OD-TOY13, DG-CAT92); fits kind after_anneal |
| 10 | Broken welds; weld wrinkles; thick base wraps; core slipped out; width, length, mass, coil size out (DG-CAT92) | slitting and splicing workmanship | none | no |
| 11 | Soft and hard ridges on the coil (DG-CAT92); grooves, rope pattern (OD-EAFA) | uneven lines on the coil surface, straight or oblique; a rope pattern below 10 µm seen on the reel only | bands: `incoming_ridge_coil_buildup`; wrinkle: `fine_wrinkles` | no: covered in substance |
| 12 | Longitudinal bow; coil set, reversed, differential (OD-AA, OD-GAG) | curvature along the strip from unbalanced stress or bending | none | no: a sheet matter; foil has no bending stiffness to show it |
| 13 | Transverse bow; dish; corner turn-up (OD-AA, OD-GAG) | curvature across the strip | bands: `profile_flatness_mismatch` | no |
| 14 | Trapped buckle, oil can, canning, small waves (OD-AA, OD-GAG, OD-GB3) | small, often round buckles | bands: `profile_flatness_mismatch` (edge and centre forms) | no: nothing published separates causes |
| 15 | Lateral bow, camber (OD-AA, OD-GAG, OD-GB3) | an edge not straight; one edge reduced more | none | **yes**: six causes in OD-GB3; the earlier note lists it as computable from the stack model's exit wedge |
| 16 | Earing; looper lines; strain marks type B; orange peel, coarse grain; roping (OD-AA, OD-GAG, OD-GB3) | appearances in the customer's forming, from texture and grain | bands: `yield_point_bending_marks` (type A only) | no: not the mill pass |
| 17 | Bright line (OD-GB4); mill lines (DG-CAT92) | a continuous bright or dark fine line along rolling | bands: `roll_surface_band` | **yes**, as a name and a routing question: the owner's "line mark" |
| 18 | Roll streak, mill buff streak (OD-AA) | a line from uneven wiping of the backup roll, printed through the work roll | bands: `roll_surface_band` | **yes**, one row: "line from the backup roll" |
| 19 | Grinding-wheel marks (DG-CAT92; DG-DAL11) | short thin scratches of lower gloss, from grit scratches on the roll | bands: `work_roll_borne_marks` | **yes**, small: differs from feed marks in look and cure |
| 20 | Roll grind as a fault (OD-GB3 2.24) | the roll's grinding pattern printed where the grinding was poor | bands: `grinding_feed_marks` | no |
| 21 | Black streak (OD-GB3); dirt streak (OD-AA, OD-GAG); grease streak (OD-GAG); streaks (OD-EAFA) | dark line(s) along rolling holding debris, sludge or dripped lubricant | spots: `rolled_in`, `drips`; bands: `oil_carryover_drips_or_stain` | **yes**, as a look "a dark line along the strip" in kind spots |
| 22 | Knife mark (OD-AA, OD-GAG, OD-GB3); mike mark (OD-AA) | a continuous line near a slit or rolled edge | scratch: `fixed_point` | **yes**, one row: "at a fixed distance from the edge" |
| 23 | Buff streak; leveller streak (OD-AA, OD-GAG) | dull streak from a buff at the shear; streak from leveller rolls | none | no: finishing-line equipment a foil mill does not have |
| 24 | Milling mark (OD-GB3) | stripes in the direction of scalping | spots: `casting_streak` | no |
| 25 | Crosswise streak (OD-GB4 2.16); ripple marks (OD-GAG) | fine, regular, white lines across the strip with no relief | none (bands: herringbone and chatter causes) | **yes**, small: four causes in OD-GB4; slip in the gap or roll-borne in DG-DAL11 |
| 26 | Bite mark (OD-AA, OD-GAG); print of a wrinkle or break on the roll (OD-GB3) | a line or colour patch across, started by the head end or a break, repeating | bands: `work_roll_borne_marks` | no: the pitch match finds it |
| 27 | Whip mark (OD-AA, OD-GAG) | diagonal abrasion from flutter at the entry | none | no: nothing to compute or to ask |
| 28 | Bristle mark (OD-AA) | wire-shaped mark from a hot-mill brush | bands: `work_roll_borne_marks` | no: hot mill |
| 29 | Transverse scratch, "snowball" (OD-EAFA) | scratch across the strip with metal thrown up, in soft foil | scratch: `coil_weave` | no |
| 30 | Dark wandering line (DG-CAT92) | a dark line about 1 cm wide moving across the strip, from an entry fold rolled in | wrinkle: `rolled_over` | no: one plant document |
| 31 | Bright spots on a single surface (no catalogue name; "stains ... glossier in scattered areas" OD-EAFA; "uneven gloss as points" GP-R13; "print not through" DG-DAL11) | bright or shiny spots or patches on one face of single-rolled strip or on the bright side | matt_side: `bright_load`, `bright_surface` (doubled only) | **yes**: the owner's named gap (Part B) |
| 32 | Whiteness, gloss difference across the width (DG-CAT92); uneven brightness (DG-DAL11); white band on the bright side (DG-TG) | gloss that differs across the width, at changing places | bands: `roll_surface_band`, `heat_streak_or_film_variation` | no: the band path covers it |
| 33 | Shoe print (DG-CAT92) | oval tear with a wave pattern near the edge of doubled foil; machine oil on the doubled face | matt_side: `gloss_oil` | no: one plant document; worth a note in that row |
| 34 | Coolant stain; water mark (OD-GB3) | emulsion or wash-water residue lines | spots: `water_stain` | no: emulsion and wash lines |
| 35 | Surface bloom; oxidation (OD-GAG); grey-white oxidation strips where the oil did not cover (DG-SEM) | discolouration from moist air or heat; oxide strips that crack across in later passes | spots: `water_stain` | no: one study for the strips |
| 36 | High lube, low lube (OD-AA, OD-GAG) | lubricant on the product outside the agreed weight per area | spots: `oil_carried` | no: wetting tension is the held requirement |
| 37 | Pickup, galling (OD-GAG); roll pick-up as a rough dull surface (OD-GB3) | rough surface with adhering aluminium powder | bands: `roll_surface_band`; spots: `smudge` | no: covered in substance |
| 38 | Dross; chicken tracks (DG-CAT92) | named in the list; definitions not in the part read | spots: `rolled_in`; none | no: not read |
| 39 | Longitudinal split, splits (OD-GB4, DG-CAT92, DG-DAL11) | the foil splits straight along rolling in the mill, often with metal threads | holes: `gas_channel`; wrinkle: `rolled_over` | **yes**: a break fault with five published causes (OD-GB4 2.25) and seven in DG-CAT92 |
| 40 | Perforations (OD-GAG; EN 546-4) | random holes larger than 0.2 mm | holes: `inclusion`, `roll_hole` | no: the 0.2 mm question already separates |
| 41 | Sliver; peeling; lamination, alligatoring; surface tear, torn surface; internal crack; liquated edge; through pore; core blister; inclusion mark; stringer, razor streak (OD-AA, OD-GAG, OD-GB3) | faults of the ingot, the scalping and the hot mill | holes: `inclusion`; spots: `casting_streak` | no: one row "from the stock" would not separate them |
| 42 | Crazing, broken surface, cross-hatched surface, transverse cracks (OD-AA, OD-GAG) | many fine tears across rolling when the entry angle is large | none (the bite angle is computed) | no: no threshold published (earlier verdict) |
| 43 | Fir-tree structure; flow lines (OD-GAG) | patterns seen after etching or anodising | spots: `casting_streak` | no |
| 44 | Out of gauge, two more causes (DG-CAT92) | gauge or control fault; unequal sheets of a pack | kind thickness (six causes) | **yes**, small: two rows in an existing kind |
| 45 | Rough edge of a doubled pack (DG-CAT92) | aluminium dust on the end face when the two sheets are offset | edge: `burr_knife` | no |
| 46 | Rubber-roll print (DG-CAT92) | periodic holes or prints from a damaged rubber roll at the slitter | scratch: `dirty_roll`; holes: `roll_hole` | no new row; add slitter rolls as pitch sources |
| 47 | Arbor mark as surface damage (OD-AA, OD-GAG) | damage near the coil's inner laps from a rough or non-round arbor | wrinkle: `core_waves`; bands: `coil_or_mandrel_locked_marks` | no: covered in substance |
| 48 | Edge wave released at slitting, as a cause of camber (OD-GB3) | a wave that opens after slitting | bands: `profile_flatness_mismatch` | with row 15 |
| 49 | Double shear notch; stretcher jaw and grip marks; out of register (OD-AA, OD-GAG, OD-GB3) | shearing, stretching and embossing of sheet | none | no |
| 50 | Heat-treat contact mark; friction scratch in quenching; dirt stain after quenching; nitrate stain; burnt; water mark after quenching (OD-AA, OD-GAG, OD-GB3) | solution heat treatment of sheet and plate | none | no |
| 51 | Diffusion streak, diffusion staining; copper diffusion; bond blister; coating blister; clad layer shift; clad flaking (OD-AA, OD-GAG, OD-GB3) | clad products | none | no |
| 52 | Coating build-up; coating drip; coating skip, holiday; dirt (coated); fish eye, cratering, solvent pop; flaking; pick-off; pinhole of a coating; oven scratch; lube spot; starvation; striation; flow lines of paint (OD-AA, OD-GAG) | coated sheet | none | no: coating line |
| 53 | Exfoliation, stress, intergranular, pitting and filiform corrosion (OD-GAG) | corrosion in service | none | no |
| 54 | Drawn-in scratch; die line; pickups (extrusion); carbon mark; snap mark; saw lubricant stain; torn surface (extrusion); reeling marks; stretcher strain markings; hot spot (extrusion); speed cracks; peripheral coarse grain; bearing streak; multi-hole die effect; broken die; back-end and front-end defect; non-fill; mismatch; flash; cold shut; fin (OD-GAG 5.4, 5.5, 5.8) | extruded, drawn and forged products | none | no |
| 55 | Hot and cold crack; shrinkage cavity; porosity; twin columnar grains; butt curl, butt swell; misrun; liquation (OD-GAG 5.2) | ingots and castings | none | no |
| 56 | Roll skid mark as scratch-like roll marks along rolling (OD-AA) | the lengthwise marks that go with a skid line | thickness: `stop_mark` | no: covered |
| 57 | Wrinkling that will not flatten (OD-GB4 2.27) | folds along or across on the coil surface | wrinkle: `fine_wrinkles`, `span_troughs` | no: covered in substance |
| 58 | Pinch marks (OD-GAG) | pressed-in folds along rolling | wrinkle: `rolled_over`, `span_troughs` | no |
| 59 | Loose inside, tight outside as a named coil fault, "bridging" (DG-CAT92) | an arrowhead V on the coil end with a long groove when opened | coil: `hoop_compression` | no: covered |

Count: 59 rows. About 190 single names stand in them, about 100 of these in the 16 rows on handling, finishing lines, the customer's forming and products outside a cold or foil mill (rows 8, 10, 12, 13, 16, 23, 24, 28, 34 and 49 to 55) `[counted by script on this table; synonyms count as names, so the figures are approximate]`. **Fifteen rows are marked yes**: 1, 2, 3, 5, 9, 15, 17, 18, 19, 21, 22, 25, 31, 39, 44.

### E2. Catalogue names the tool covers under another word

So that a search by the catalogue's word finds the entry: hot spots (a continuous buckle from a hot section of a roll, DG-CAT92) = bands `nozzle_thermal_stripe`; heat stripes (OD-EAFA) and heat streak (OD-AA) = `heat_streak_or_film_variation`; tension cuts (DG-CAT92) = wrinkle `rolled_over`; step-outs = coil `alignment`; bridging = coil `hoop_compression`; line of holes, lines of air = holes `gas_channel`; indents = spots `rolled_in`; bruised coil = scratch `lap_slip`, `wrapped_roll_slip`; block marks (OD-GAG) = scratch `lap_slip`; friction marks (OD-EAFA) = scratch `anneal_rub`; black spots (OD-EAFA) = spots `machine_debris`; stop mark (OD-GAG) = thickness `stop_mark`; rolling stripes (OD-EAFA) and burnish streak (OD-AA) = bands `roll_surface_band`; grinding streak (OD-GAG) and feed mark (OD-GB3) = bands `grinding_feed_marks`; arbor buckle = wrinkle `core_waves`; wettability (DG-CAT92) = after_anneal `oil_left`; out of round = coil `collapse`.

---

## Where this reading contradicts or qualifies the repository

- `band_faults.py` puts sticking under kind `after_anneal` only, and the earlier note says kinds M and A "are hidden for a hard single-sheet product". The foil standard's own causes include slitting tension and the oil [OD-GB4], and one plant study describes sticking between passes [DG-SEM]. A hard-foil user has no way in today.
- The after-anneal row `anneal_long` gives the oxide as the mechanism of sticking (from OD-TOY13 and SS-S74). One thesis and the study it cites put it down to polymerised oil residue and find the oxide of little effect [PK-S16 EX here]. Both views are published; the row states one.
- `other-defects-and-nip.md` A7 quotes the standard stickiness limit without its scope. EN 546-4 clause 7 limits the test to fully annealed foil of 6 to 50 µm [PQF-EN5464 FT]. The catalogue's line for the 2 m value should carry that scope where it does not.
- The earlier table of residual oil (GP note, "Units differ between sources") can add the trade value of 0.02 to 0.2 µm for hard double-zero foil [DG-ZN], which is 16 to 160 mg/m² and far above the others.
- The note's part C1 lists "bright line" as covered by "Band on the work-roll surface". The cause text of `roll_surface_band` names wear band, pick-up streak and two-tone step; it does not carry the words bright line, mill line or line mark, so a search by the plant's word finds nothing.

## Looked for and not found, or not verified

- A limit for sticking of hard or annealed foil in winding tension, interlayer pressure, ironing-roll load, coil density, residual oil, oil viscosity, coil temperature or storage time.
- A measured unwinding or peel force of an as-rolled aluminium coil; a blocking (stack) test on aluminium foil.
- Static charge as a cause of sticking in aluminium coils.
- A catalogue definition of "bright spot" for a single-rolled surface, and of "line mark".
- A measured sensitivity of exit gauge to entry gauge, hardness, tension or speed on an aluminium foil mill; an off-gauge share for the body of a foil coil.
- Not read: the full text of EN 12258-1 (its term list only); the JIS and ISO vocabularies; GB/T 33143's clauses on surface for single-sheet foil beyond what the repository holds; the full text of DG-JS59, DG-EIZ09, DG-LI18, DG-REN05, DG-ZL06, DG-SUN14, DG-HE07, DG-YANG08, DG-DONG06, DG-CN194 and OD-WANG05; pages 20 to 50 of DG-CAT92.
- Not verified: the figures of the two Chinese standards (OCR text only); the sample base and the test method behind the 5 % and 0.2 % of DG-CN699; the origin of the 0.02 to 0.2 µm oil film in DG-ZN; my reading of the temperature condition in the translated GB/T 22638.3; the author names of DG-EIZ09; the two values quoted from memory (surface tension of rolling oil, expansion coefficients).

---

## Proposed rule rows and computed lines

For `physicroll/band_faults.py` (`RULES`). Proposals only, as written before the build; what was built, and where it differs, is the last part of this note. Basis and read levels are in the parts above; full references under "Sources" below. Source ids with `DG-` are new and would have to be registered in `band_products` before a row validates. The other ids are held in the research notes; of those used in rule rows, OD-WANG05 is not in the registry today (checked by a search of `band_products.py`), and SS-S58, L2-OND20 and P4-SLO, used only in the computed lines, are not either.

**Marking.** "Published" = the cause and its mechanism are stated in the named source. "Our reading" = an inference of this research. Where a row is published but one of its answers is our reading, the note says which. Read levels after each id: FT, EX, AB, VP as in the note. A row's level is that of its weakest source, as the module computes it.

**Answers.** `(key, value)` pairs follow the module's form. Keys marked *reused* exist today, though some would have to be opened to another kind in `KIND_QUESTIONS`. Keys marked *new* need a question and words in `ANSWER_WORDS`; they are listed at the end of each part.

---

### 1. New kind `stuck_laps`: "Laps that stick before annealing (at the next pass, the separator or the slitter)"

**Why a new kind.** Kind `after_anneal` asks about the anneal and is hidden for hard single-sheet foil; kind `coil` asks about the shape of the coil. The published causes of sticking in the as-rolled coil (oil, slip, tension, doubling oil) fit neither set of questions. Group: "The coil and after".

| kind | cause id | name | speaks for | speaks against | check | mechanism | sources | note | status |
|---|---|---|---|---|---|---|---|---|---|
| stuck_laps | `heavy_oil` | Heavy or aged oil between the laps | (`stuck_where`, `patches`), (`stuck_where`, `in_lane`), (`under_drip_point`, True), (`parts_cleanly_when_slow`, True) | (`stuck_what`, `pack_sheets`) | Look above that place for a drip of machine oil; test the rolling oil for viscosity and for other oils mixed in. | Machine oil or aged rolling oil is far thicker than the rolling oil and holds the laps together where it lies. | DG-SEM EX; PG-YAL10 EX | One plant study of foil breaks (6 to 6.5 µm, 1235); it calls the fault occasional. That laps which part cleanly when pulled slowly point to a thick film is our reading. | published; one answer our reading |
| stuck_laps | `oil_starved` | Too little oil between the laps in one place | (`stuck_where`, `in_lane`), (`stuck_where`, `patches`), (`mirror_image_facing_lap`, True) | (`under_drip_point`, True), (`stuck_what`, `pack_sheets`) | Check the spray bars and the exit blow-off at that place across the width; compare the oil left on the strip there and beside it. | Where the spray falls short the laps meet with too little oil between them and stick as they are wound. | DG-SEM EX; DG-CN699 EX | The patent names a thicker oil film as the usual cure. That a drip speaks against it, and that metal on the facing lap speaks for it, is our reading. | published; two answers our reading |
| stuck_laps | `lap_slip_damage` | Laps sliding on each other under pressure (sticking damage) | (`stuck_where`, `patches`), (`mirror_image_facing_lap`, True), (`coil_tightness`, `hard_wound`), (`followed_stop_or_break`, True) | (`stuck_what`, `pack_sheets`) | Look at the coil end for steps where the patches are; note whether the patches come once per turn; wind one coil with less tension. | When the strip travels sideways or the laps shift under high winding pressure, the load gathers on small areas, the oil film fails there and metal is torn from one lap onto the other. | OD-GB3 FT; DG-CN699 EX; DG-CR VP; OD-EAFA FT | The standard's cause (b) reads "coiling tension too high in cold rolling, arising through annealing"; the patent and the plant document describe it in the as-rolled coil. One patent: about 5 % of coils fell to about 0.2 % with rougher work rolls (Ra 0.4 to 0.55 µm or more, 3104 strip at 700 m/min or more). That a stop or a break points here is our reading. | published |
| stuck_laps | `wound_too_tight` | Coil wound too hard, or the ironing roll harder in a lane | (`coil_tightness`, `hard_wound`), (`stuck_where`, `in_lane`), (`changes_with_ironing_roll_pressure`, True), (`damage_near_core`, True) | (`coil_tightness`, `loosely_wound`) | Wind one coil with less tension or less ironing-roll load; hold the lane that sticks against where the ironing roll bears hardest. | High tension or ironing-roll load presses the laps together, most near the core and where the roll bears harder. | OD-GB4 FT; OD-WANG05 AB; OD-TOY13 VP; DG-GOOD05b EX | Published for coils that are slit and then annealed; the pressure near the core (about twice the body) is from web handling of film and paper. No limit in tension, load or pressure is published. Pressure alone does not weld oily laps (our reading, with the computed line below), so look for one of the first three causes as well. | published for annealed foil; our reading for hard foil |
| stuck_laps | `pack_no_oil` | Doubling oil missing, uneven or unsuited: the pack will not separate | (`stuck_what`, `pack_sheets`), (`material.final_pass_doubled`, True), (`follows_doubling_oil_applicator`, True) | (`material.final_pass_doubled`, False), (`stuck_what`, `coil_laps`) | Lay the stuck places over the nozzles or the roll of the doubling-oil applicator; look at the matt side for two kinds of gloss. | Where the doubling oil is missing the two matt faces meet metal to metal in the roll gap and will not part at the separator. | OD-GB4 FT; OD-EAFA FT; DG-CN194 AB | The standard: "when severe, the two sheets cannot be separated". The patent is read by abstract only. | published |
| stuck_laps | `edge_lock` | Burr or a raised edge locking the laps at the edge | (`stuck_where`, `at_edges`) | (`stuck_where`, `whole_width`) | Feel the coil edge; measure the burr and the coil diameter at the edge against the middle. | Burr or a built-up edge carries the winding load on a narrow band, and the laps catch on each other there. | OD-AA FT | Our reading. The catalogue defines the build-up at the edge; no source names it as a cause of sticking. | our reading |
| stuck_laps | `cooled_on_core` | Coil wound warm and cooled on a steel core | (`damage_near_core`, True) | | Note the coil temperature at winding and at unwinding; compare coils unwound warm with coils left to cool. | Aluminium shrinks more than a steel core on cooling, so the pressure in the inner laps rises after winding. | DG-LC01 EX | Our reading, from a winding model for film on a core of another expansion. Nothing measured on aluminium. The tool's winding model has no thermal term. | our reading |

New questions: `stuck_what` (choice: `coil_laps` "Laps of the coil", `pack_sheets` "The two sheets of a doubled pack"); `stuck_where` (choice: `whole_width`, `in_lane` "In one lane along the strip", `at_edges`, `patches` "In points or patches"); `parts_cleanly_when_slow` (yes/no: "Do the laps part cleanly when pulled slowly?"). Reused: `under_drip_point`, `mirror_image_facing_lap`, `coil_tightness`, `followed_stop_or_break`, `damage_near_core`, `changes_with_ironing_roll_pressure`, `follows_doubling_oil_applicator`, the doubled pass.

Not proposed as a row: static charge (nothing published; a metal coil is earthed); storage time (nothing published for hard coils).

---

### 2. Kind `spots`, new look `bright_spots`: "Bright or shiny spots or patches"

**Why this kind.** It is the kind a user picks for a spot. Kind `matt_side` keeps its two rows for doubled foil. The six rows below carry `(spot_look, bright_spots)` as a supporting answer; the seven existing rows of the kind would take it as a contradicting answer only where their definition is a dark or white look (`smudge`, `machine_debris`, `water_stain`) `[our reading]`.

| kind | cause id | name | speaks for | speaks against | check | mechanism | sources | note | status |
|---|---|---|---|---|---|---|---|---|---|
| spots | `bright_roll_print` | Gloss patch printed by a roll: a bruise, a worn or polished place | (`spot_look`, `bright_spots`), (`pitch_observations`, given), (`disappears_after_work_roll_change`, True) | (`wipes_off`, True) | Compare the spacing with the circumference of each roll; look at the roll at that place. | A bruised, worn or smoother place on a roll prints a patch of another gloss at every turn. | GP-R13 VP; DG-DAL11 VP; OD-AA FT | The trade list: "as points, lines or areas; the most marked feature is that it comes periodically". That it does not wipe off is our reading. | published (trade and catalogue) |
| spots | `bright_film_break` | Oil film broken in places: the roll touched the strip | (`spot_look`, `bright_spots`), (`tracks_speed_changes`, True) | (`wipes_off`, True), (`follows_mother_coil`, True) | Roll one coil slower, then one with cooler oil, and count; check the additive level of the oil. | Where the film is thinner the roll burnishes the strip and leaves fewer oil pits, so the place looks brighter. | DG-MAK EX; DG-SATO1 EX; DG-SATO2 EX | One plant thesis on tread sheet names a bright "crescent" from roll contact. The pit measurements are on the bright side of doubled foil. That this shows as spots on single-sheet foil is our reading. | our reading on a published mechanism |
| spots | `bright_lap_contact` | Laps pressed or stuck together in the coil | (`spot_look`, `bright_spots`), (`mirror_image_facing_lap`, True), (`damage_near_core`, True) | (`disappears_after_work_roll_change`, True) | Open the coil and look at the facing lap at the same place; compare the inner laps with the outer. | Laps pressed together unevenly, or stuck and pulled apart, mark each other in points or patches that mirror on the two faces. | OD-GB3 FT; OD-AA FT | The standard: "the two laps are often symmetric, sometimes periodic". "Near the core" is our reading of where the pressure is highest. See kind `stuck_laps`. | published |
| spots | `bright_stain` | Liquid or other matter on the surface | (`spot_look`, `bright_spots`), (`wipes_off`, True), (`under_drip_point`, True) | | Degrease a sample and look again; look above the strip at that place. | A liquid or other matter on the surface changes the gloss in scattered areas, and the next pass rolls it into a streak. | OD-EAFA FT | The catalogue: "surface appears glossier in scattered areas ... purely visual". | published |
| spots | `bright_dent` | Smooth dent from debris on a roll, a sleeve or between the laps | (`spot_look`, `bright_spots`), (`spot_is_dent`, True) | (`spot_is_dent`, False) | Look under a magnifier; compare the spacing with the guide rolls, the sleeve and one turn of the coil; clean the unloading table. | Debris pressed against the strip leaves a smooth depression that reflects as a bright point. | OD-GB4 FT; OD-GB3 FT; OD-AA FT | That a smooth dent reads as a bright point is our reading of "smooth". | published definition; the look our reading |
| spots | `bright_stock` | Uneven surface of the stock | (`spot_look`, `bright_spots`), (`follows_mother_coil`, True) | (`disappears_after_work_roll_change`, True) | Look at the incoming coil at the same place; compare coils of two casts on the same rolls. | Stock with uneven roughness, oxide film or anneal gives places of another gloss that this pass does not even out. | DG-DAL11 VP | One trade list, under "uneven brightness". | published (one trade list) |

New question: `spot_is_dent` (yes/no: "Under a magnifier, is it a smooth dent?"). Reused: `pitch_observations`, `disappears_after_work_roll_change`, `wipes_off`, `tracks_speed_changes`, `mirror_image_facing_lap`, `damage_near_core`, `under_drip_point`, `follows_mother_coil`. A new answer `bright_spots` in `SPOT_LOOKS`.

---

### 3. New kind `line`: "A line along the strip (line mark, bright line, dark line)"

**Why a new kind.** The band path asks for bands with a width and a spacing; kind `scratch` is for grooves that can be felt. A fine visual line falls between them, and it is the plant's own word. Three rows only point to causes the tool has; they are marked "route". An alternative is to put rows 1 to 3 and 7 into kind `scratch` and add the words "line mark, bright line, mill line" to the text of `roll_surface_band`.

| kind | cause id | name | speaks for | speaks against | check | mechanism | sources | note | status |
|---|---|---|---|---|---|---|---|---|---|
| line | `roll_scratch` | Work roll scratched or worn along one line | (`line_look`, `bright`), (`line_felt`, False), (`disappears_after_work_roll_change`, True), (`changes_after_roll_wiper_cleaning`, True) | (`follows_mother_coil`, True), (`line_edge_fixed`, True) | Look at the work roll at that place across the width; see whether the wipers run true; change the rolls. | A wiper that does not run true or a foreign body scratches the roll, or the roll wears locally, and the roll prints a continuous bright line. | OD-GB4 FT; OD-EAFA FT; DG-CAT92 VP | The foil standard's "bright line"; the European catalogue's "rolling stripes", on the gloss side only. The band cause `roll_surface_band` holds the same mechanism for wider bands. | published |
| line | `backup_roll_line` | Line on the backup roll printed through the work roll | (`line_felt`, False), (`disappears_after_work_roll_change`, False), (`changes_after_roll_wiper_cleaning`, True) | (`follows_mother_coil`, True) | Look at the backup roll at that place; see whether the line comes back at once on fresh work rolls. | Uneven wiping, a line or a spot of foreign matter on the backup roll marks the work roll round its whole circumference, and the work roll prints it. | OD-AA FT; DG-CAT92 VP; DG-DAL11 VP; DG-REN05 AB | That a line which stays after a work-roll change points here is our reading. | published |
| line | `grit_scratches` | Grit scratches from roll grinding | (`line_look`, `short_dull`), (`pitch_observations`, given), (`disappears_after_work_roll_change`, True) | (`follows_mother_coil`, True) | Compare the spacing with the work-roll circumference; look at the roll under a light; ask how the wheel was dressed. | Coarse or blunt grit scratches the roll in grinding, and the roll prints thin scratches of lower gloss, about 5 to 10 cm long. | DG-CAT92 VP; DG-DAL11 VP | Two plant or trade lists. Helical feed lines at a regular spacing are another fault: the band cause `grinding_feed_marks`. | published (plant lists) |
| line | `film_line` | Uneven lubrication along one line (route to `heat_streak_or_film_variation`) | (`line_felt`, False), (`tracks_speed_changes`, True) | (`pitch_observations`, given) | Check the spray at that place; see whether the line moves or fades with speed or oil temperature. | Where the oil film is thinner or thicker the surface takes another roughness and gloss. | DG-CAT92 VP; DG-DAL11 VP; DG-LI18 AB | One study by abstract: the dark stripe rougher by 17.8 % and richer in oxygen. | published; route |
| line | `dirt_line` | Dark line of rolled-in dirt, sludge or dripped oil | (`line_look`, `dark`), (`under_drip_point`, True) | (`line_look`, `bright`) | Look above the strip and at the guides at that place; check how clean the oil is; etch a sample. | Sludge, debris or a drip lands on the strip and is rolled out into a dark line. | OD-GB3 FT; OD-AA FT; OD-GAG FT; DG-SEM EX | The catalogues: "black streak", "dirt streak", "grease streak". Sludge is given as about 40 % aluminium fines and 60 % oil and its oxides in one study. | published |
| line | `stock_line` | Line already on the stock (route to `casting_streak`) | (`follows_mother_coil`, True), (`first_seen`, `incoming_strip`) | (`disappears_after_work_roll_change`, True) | Look at the incoming coil at the same place across the width. | A bright line or a white streak from the stock is carried through this pass. | OD-GB4 FT | The standard's first cause of a bright line. | published; route |
| line | `edge_line` | Line at a fixed distance from the edge: knife or gauge head | (`line_edge_fixed`, True) | (`disappears_after_work_roll_change`, True) | Measure from the edge on several coils; look at the slitter knife and at any contact gauge at that distance. | The strip touches the slitter knife, or a contact gauge rides on it, and leaves a continuous line near the edge. | OD-AA FT; OD-GB3 FT | "Knife mark" and "mike mark". | published |
| line | `groove` | A groove you can feel (route to kind `scratch`) | (`line_felt`, True) | (`line_felt`, False) | Answer the questions of "Scratches or rub marks". | A sharp point draws a groove. | OD-AA FT | Route only. | published; route |
| line | `tension_lines` | Many fine parallel lines at 5 to 20 mm (route to `foil_tension_lines`) | (`worse_at_thinner_gauge`, True), (`changes_with_tension`, True) | (`pitch_observations`, given) | Raise the exit tension in steps and note where the lines go. | As in the band cause. | GP-R13 VP | Route only. | published; route |

New questions: `line_felt` (yes/no: "Can you feel it with a fingernail?"); `line_look` (choice: `bright`, `dark` "Dark or black", `white`, `short_dull` "Short dull scratches, 5 to 10 cm"); `line_edge_fixed` (yes/no: "Is it at the same distance from the edge on every coil?"). Reused: `pitch_observations`, `disappears_after_work_roll_change`, `changes_after_roll_wiper_cleaning`, `follows_mother_coil`, `first_seen`, `under_drip_point`, `tracks_speed_changes`, `changes_with_tension`, `worse_at_thinner_gauge`.

---

### 4. Kind `thickness`: two more rows for off-gauge in the coil body

| kind | cause id | name | speaks for | speaks against | check | mechanism | sources | note | status |
|---|---|---|---|---|---|---|---|---|---|
| thickness | `gauge_or_control` | Thickness gauge in error, or gauge control not in | (`thickness_pattern`, `irregular`) | (`in_entry_gauge_trace`, True) | Check the gauge against a standard sample; confirm from the log that the control ran in automatic; weigh a measured length. | A gauge that reads wrongly or drifts, or a control left in manual, lets the thickness wander without a pattern. | DG-CAT92 VP | One plant list of causes. That an entry trace with the same pattern speaks against it is our reading. | published (one plant list) |
| thickness | `pack_unequal` | The two sheets of a doubled pack differ in gauge | (`material.final_pass_doubled`, True) | (`material.final_pass_doubled`, False) | Measure both coils before doubling; double coils of the same gauge. | The gauge sees the pack; when the sheets enter unequal they leave unequal, and neither is at the target. | DG-CAT92 VP; OD-GB4 FT | The standard names unequal sheets under bright spots; the plant list names them under out-of-gauge. | published (one plant list) |

New answer `irregular` ("Irregular, along the whole coil") in `THICKNESS_PATTERNS`. Held already and not repeated here: tension or speed at its limit (package 2B of the earlier note).

---

### 5. Rows for the other survey names marked "worth adding"

Shorter, for the planner. Sources as in Part E of the note.

| kind | cause id | name | speaks for | speaks against | check | mechanism | sources | note | status |
|---|---|---|---|---|---|---|---|---|---|
| after_anneal | `oil_blister` | Bubbles or burst places from oil vapour between the laps | new answer (`anneal_look`, `blisters`), (`coil_tightness`, `loosely_wound`) | | Weigh the oil on the foil before the anneal; compare a slower heat-up; check the exit blow-off of the last pass. | Oil left between the laps turns to vapour in the anneal and presses the foil out in pockets; loose laps slip there. | OD-GB4 FT; OD-TOY13 VP; DG-CAT92 VP | The three sources disagree on coil tightness: low porosity (tight) in the standard, loose coils in the producer's report, with harsh blisters on hard coils. So no tightness answer should speak against it. | published |
| scratch | `transit_fretting` | Laps fretting in transport (traffic marks) | (`mirror_image_facing_lap`, True), new answer (`scratch_look`, `dark_patch`) | (`scratch_look`, `continuous_line`) | Compare coils before and after transport; look at how the coil was packed and carried. | Laps or sheets move on each other in transit and wear a dark patch of oxide, mirrored on the facing surface. | OD-AA FT; OD-GAG FT; OD-GB3 FT | The Chinese standard explains it by static electricity; the others by abrasion. | published |
| edge | `end_face_pattern` | Pattern on the coil end from the slitter | new answer (`edge_fault_type`, `end_pattern`) | (`edge_fault_type`, `cracks`) | Look at the knife groove and the knife setting; look for a wave at the slit. | A worn groove, a badly set knife or a wavy strip at the slit leaves radial lines or rings on the coil end and a slight edge wave. | OD-GB4 FT; DG-CAT92 VP | | published |
| wrinkle | `entry_fold_split` | Fold at the entry rolled in: the foil splits along rolling | new answer (`fold_direction`, `split_along`), (`changes_with_tension`, True) | | Read the entry tension where the split starts; look at the shape and the folds of the incoming coil; survey the entry guide roll. | A fold that runs into the roll gap is rolled double and the foil parts along it, often with metal threads. | OD-GB4 FT; DG-CAT92 VP; DG-DAL11 VP | Causes in the standard: back tension too low, poor incoming shape, roll-profile control, a gas channel, a fold at entry. | published |
| bands (rule only) | `crosswise_streak` | Fine regular white lines across the strip, no relief | lines across, no gauge signal | a gauge signal at the mark frequency | See whether the lines are on the stock; lower the reduction; check roll roughness and the oil. | Slip in the roll gap from too much or too little lubrication, or lines on the roll, leave lines that cannot be felt. | OD-GB4 FT; DG-DAL11 VP; OD-GAG FT | The band path has no rule-only causes today; this row would be its first. | published |
| new kind or a computed line | `camber` | Lateral bow (camber) | constant direction along the coil; seen after slitting | | Measure the gauge at both edges of the stock; check the tilt; look for a wave that opened at the slit. | One edge is reduced more than the other, or a wave is released at slitting. | OD-AA FT; OD-GB3 FT | The earlier note lists it as computable from the stack model's exit wedge. No check data for foil. | published |

---

### 6. Proposed computed lines

Each line is shown beside the named row and changes no standing, as the coil lines do today.

| # | Shown beside | Existing number | Line as the user reads it | Published criterion | Source | How sure |
|---|---|---|---|---|---|---|
| 1 | `stuck_laps`: `wound_too_tight`, `lap_slip_damage`; `spots`: `bright_lap_contact` | radial pressure by layer and by lane (`wound_roll`, `band_width.coil_beside_fault`) | "Pressure between the laps: x MPa in the body, y MPa near the core, z MPa in the hardest lane." | None for sticking. Beside it: "the stack law behind this was measured from 0.4 to 3.8 MPa" (exists as a flag) and "about twice the body value near the core is usual in wound rolls". | L2-OND20 FT; DG-GOOD05b EX | A location, not a limit. The second statement is from film and paper. |
| 2 | the same rows | line 1 ÷ flow stress of the strip after the pass | "That is x % of the strip's strength. Pressure of this size does not weld laps; sticking needs heavy oil or sliding." | Solid-state bonding of aluminium needs a normal stress above the yield stress and a threshold surface stretch (21 to 35 % reduction in roll bonding). | DG-CA14 EX; DG-EIZ09 AB; DG-LI08 EX | Sound as an exclusion of pressure alone. Not a sticking threshold. Our reading in its use for coils. |
| 3 | `stuck_laps`: `oil_starved`, `lap_slip_damage` | air film past the ironing roll (`nip_air_film_*`) ÷ combined roughness of the two faces | "Air film x µm against y µm of roughness: the laps touch on their peaks / are held apart." | Traction between a web and a roll is lost when the film exceeds about three times the combined roughness. | SS-S58 (held) | Published for traction of plastic webs. Its use for lap contact is our reading. The nip formula itself is an upper estimate (held). |
| 4 | `stuck_laps`: `lap_slip_damage` | lap slip margin from the pressure by lap and the winding torque (exists for an assumed friction range) | "Laps can slide from radius a to b for a lap friction below c." | Slip under pressure is the published route to sticking damage and friction marks. | OD-GB3 FT; DG-CN699 EX; OD-EAFA FT | The friction between oily foil laps is not published; the line stays a range. |
| 5 | kind `stuck_laps`, as a scale | gauge | "For scale: the standard for annealed foil allows 2 m of hanging foil, which at this gauge weighs x N per metre of width." | Stickiness at most 2 m hanging length, fully annealed foil of 6 to 50 µm. | PQF-EN5464 FT clause 7 | Arithmetic on a standard that does not apply to hard foil. Show only with that sentence. |
| 6 | `thickness`: `incoming`, `coil_locked` | `foil_gauge.gauge_sensitivities`: `dh/dh_in`, `dh/dY` | "A 1 % swing in entry gauge gives x % at the exit; a 2 % swing in hardness gives y %; the tolerance of this product is z %." | Gaugemeter relation; "2 %" as one supplier's example of a hardness swing with "a large impact". | OD-ZHF16 EX; BF-S52 FT; OD-ABB VP | The relation is textbook. No measured sensitivity for a foil mill is open; the 2 % is an example, not a measurement. |
| 7 | `thickness`: `speed_effect`, `slow_drift` | `dh/du`, `dh/ds_e`, `dh/dT_oil` of the same section | "10 % more speed gives x % thinner; 1 MPa more entry tension gives y %; 1 K warmer oil gives z %." | Sign only for foil ("for equal tensions, entry gage, and screw opening, the exit gage will be thinner at a higher speed", held). Size on a hot mill: 1.9 to 2.4 % for a ramp. | P4-SLO EX (held); BF-S52 FT | Rests on the unfitted friction-speed slope (L-FRIC-01); the line must say so. |
| 8 | `thickness`: all rows | product tolerance from the catalogue | "Guaranteed on one aluminium single-stand cold mill: ±2 µm at 0.1 to 0.2 mm, 2 sigma." | Published guarantee table. | OD-ZHF16 EX, Table 2 | One mill, sheet gauges. A statement, not a criterion for foil. |

Not proposed: any line in mg/m² of residual oil (not an input; the three published values disagree by three orders of magnitude); a storage or cooling change of coil pressure (no thermal term in the winding model); a peel-force prediction (no measured force for as-rolled foil).

---

## Sources

For the whole note. Read levels: FT = read in full; EX = read in part; AB = abstract only; SN = search snippet; VP = vendor, producer, trade or training page; CIT = known only through another source. A level is the level reached in this research unless "held" is written; a held level was not upgraded. Public sources only. No company, plant, person or project name was used in a query; some documents name their authors or issuers, and these are given only where they are part of a normal citation.

### New sources (`DG-`)

| id | Reference | URL | Read | What it gave |
|---|---|---|---|---|
| DG-SEM | Yi Xinguo, Meng Hongbo, Tian Changjuan, "Analysis of the causes of aluminium foil strip breaks by scanning electron microscopy" (in Chinese; a document copy uploaded 2023, journal and year not shown) | https://www.renrendoc.com/paper/239106225.html | EX (text as returned by the search tool, about four pages; figures and the composition table not seen cleanly) | The only description found of sticking between passes: laps adhere in winding and tear at the next unwinding; three causes; sludge composition; black lines from sludge; oxidation strips |
| DG-CAT92 | "Aluminium foil processing defects and measures" (in Chinese): a plant training compilation with a table of rolling and slitting faults carrying English names, and an appended producer's foil-division defect catalogue dated May 1992 (in English) | https://www.renrendoc.com/p-9918160.html | VP, EX (the first 18 342 characters of a 50-page document; the English catalogue's list of defects in full, its definitions only as far as "water stains") | "Mill lines" with three causes; grinding-wheel marks; out-of-gauge causes; splits; shoe print; whiteness; the catalogue's claim list (stickiness, orange peel, exploded areas, hot spots, tension cuts, chicken tracks and others) |
| DG-DAL11 | "Defects arising in aluminium foil production: analysis and remedies" (in Chinese), trade site article, 2011-01-06. Its second half repeats the text of GP-R13 | https://www.dalilvcai.com/teach/show-htm-itemid-758.html | VP, FT | Bright line causes; uneven brightness; grit scratch of lower gloss; four kinds of roll print; crosswise lines from slip; "3 % thickness difference is hard in foil" |
| DG-ZN | "Stickiness of double-zero foil and its remedies" (in Chinese), two trade reposts of one plant paper; original journal not shown | https://www.ccmn.cn/yszs/216109 ; http://www.qtglld.com/NewsView.asp?id=2160 | VP, FT (its Table 1 partly garbled) | Residual oil film of 0.02 to 0.2 µm on hard foil; exit oil, speed and taper-tension practice; free-fall length 200 mm or less after a 220 to 240 °C anneal |
| DG-CN699 | CN 102151699 A, "Rolling method for aluminium alloy strip" (filed 2010, published 2011) | https://patents.google.com/patent/CN102151699A/zh | EX (abstract, background, claims, the worked example) | "Coiling sticking damage" in the as-rolled coil from sideways travel of the strip; usual cures (slower, thicker oil film); 5 % to 0.2 % of coils with Ra 0.4 to 0.55 µm or more on 3104 at 700 m/min or more |
| DG-CN194 | CN 108655194 B, "Doubling oil that prevents sticking in pack rolling of aluminium foil" (filed 2017, granted 2020) | https://patents.google.com/patent/CN108655194B/zh | AB | Sheets of thin doubled foil "hard to separate at the slitter"; additive 5 to 10 % |
| DG-CR | "Defect analysis of aluminium alloy cold-rolled products" (in Chinese), a plant document, 23 pages | https://www.renrendoc.com/paper/200584363.html | VP, EX (text preview) | Sticking trace worded as "pressure between laps too high"; causes: tension too high in coiling or uncoiling, clamps too tight, annealed coils moved hot |
| DG-HB | Table of the main defects of aluminium plate and strip, reposted from a concise handbook of aluminium alloy fabrication (in Chinese) | https://www.diecasting-tech.com/h-nd-221.html | VP, EX (a repost; the handbook itself not seen) | Uneven residual oil and too much spindle oil under rub marks; too much surface oil under telescoping |
| DG-GB22638 | GB/T 22638.3-2016, "Test methods for aluminium and aluminium alloy foils, Part 3: Determination of stickiness" (translation preview); the 2008 edition through a copy | https://www.chinesestandard.net/PDF.aspx/GBT22638.3-2016 ; http://www.mydoc123.com/p-245745.html | EX (scope, principle, conditions, sampling and both methods of 2016 in a translation preview; sections 1 to 5 of 2008) | Scope: annealed foil up to 0.05 mm; coil temperature condition; local method for edges of coils wider than 800 mm |
| DG-EN12258 | EN 12258-1 (2012), "Aluminium and aluminium alloys. Terms and definitions. Part 1: General terms", through a national standards body's term list | https://www.nlfnorm.cz/terminologicky-slovnik/53160 ; https://www.nlfnorm.cz/terminologicky-slovnik/53165 | EX (the list of headings and terms of chapters 2.7, 3.3 and 5; the definition of 5.9.5 only) | Same chapter 5 structure and the same seven foil terms as OD-GAG; same wording for sticking; no bright-spot term for a single surface |
| DG-GOOD05b | Good J.K. (2005), "Abilities and inabilities of wound roll models to predict winding defects", Proc. 8th Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321908 | EX (the passage on pressure-related defects) | Blocking as bonding under pressure; the stack test at rising pressure as the way to a limit; pressure near the core about double |
| DG-LC01 | Lei H., Cole K.A. (2001), "Thermoelastic winding model with air entrainment", Proc. 6th Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321819 | EX (abstract and the section on the thermoelastic effect) | Storage temperature changes interlayer pressure; a core that expands more than the web raises the pressure near the core when heated and lowers it when cooled |
| DG-LC03 | Lei H., Cole K.A., Weinstein S.J. (2003), "Modeling air entrainment and temperature effects in winding", J. Appl. Mech. 70 | https://doi.org/10.1115/1.1629758 | AB | "Blocking (increased interlayer pressure) and roll shifting/cinching (decreased interlayer pressure)" |
| DG-TJ10 | "A new method for quantifying the blocking of coated paperboard", TAPPI Journal, May 2010 (authors not recorded here) | https://imisrise.tappi.org/download.aspx?key=10MAY29 | EX | The quantities named for blocking of coated board; test pressures and temperatures. Polymer coatings: used only for the list of quantities |
| DG-CA14 | Cooper D.R., Allwood J.M. (2014), "The influence of deformation conditions in solid-state aluminium welding processes on the resulting weld strength", J. Mater. Process. Technol. 214 | https://doi.org/10.1016/j.jmatprotec.2014.04.018 | EX (abstract and passages) | Bonding needs a minimum strain; a normal stress above the uniaxial yield stress for a strong bond; threshold reduction of about 35 % quoted from others |
| DG-LI08 | Li L., Nagai K., Yin F. (2008), "Progress in cold roll bonding of metals", Sci. Technol. Adv. Mater. 9, 023001 | https://doi.org/10.1088/1468-6996/9/2/023001 | EX (open access; the passages on threshold deformation, contaminants, oxide and lubricant) | Contaminant films inhibit bonding; electropolished surfaces did not bond at about 80 %; shear displacement is needed |
| DG-EIZ09 | "Mechanism of warm and cold roll bonding of aluminum alloy strips", Materials and Design 30 (2009) (authors, as I recall them and not verified here: Eizadjou M., Danesh Manesh H., Janghorban K.) | https://www.sciencedirect.com/science/article/abs/pii/S0261306909001848 | AB | Threshold reduction of about 21 % for degreased, scratch-brushed commercial-purity aluminium |
| DG-MAK | Makhanya L., "Optimisation of cold rolling process parameters to improve surface quality of the AA 3003-H22 treadbright coils", dissertation, Nelson Mandela University (year not seen) | https://hdl.handle.net/10948/2015443 | EX | The "crescent" defect: a broken surface brighter than the base, from roll contact through the film; its named causes; one plant's oil window |
| DG-SATO1 | Sato K., Shibata J., Odaka Y. (1999), "Quantitative analysis for surface features of rolled aluminum products (Part 1): two-dimensional analysis by scanning electron microscope", Sekiyu Gakkaishi 42(2):120 (in Japanese) | https://doi.org/10.1627/jpi1958.42.120 | EX (abstract and body text as extracted; figures not seen) | Gloss of the foil's bright side falls as oil-pit area rises; pit area rises with speed and oil viscosity; test conditions |
| DG-SATO2 | the same authors (1999), Part 2: "Three-dimensional analysis by atomic force microscope", Sekiyu Gakkaishi 42:170 (in Japanese) | https://doi.org/10.1627/jpi1958.42.170 | EX (abstract and part of the body) | Pit depth rises linearly with speed and with viscosity |
| DG-TG | Trade page on bright spots, scratches and other surface faults of aluminium strip and foil (in Chinese), 2020 | http://www.sdtgly.com/news/560.html | VP, EX | Bright spots also from uneven or damaged roll surface; a white band on the bright side tied to grinding, local cooling and the wipers |
| DG-MA20 | Ma Zhenhua (2020), "Main defects of aluminium plate, strip and foil and their control" (in Chinese), a general construction journal, 2020(10) | http://www.chinaqking.com/yc/2020/2423361.html | EX | Repeats the doubled-foil definition of bright spots; lists "bright print" and "irregular bright band" among foil faults without defining them |
| DG-LI18 | Li Yan and six others (2018), "Analysis of stripe defects on the cold rolled aluminum strip surface" (venue not seen) | https://discovery.researcher.life/article/analysis-of-stripe-defects-on-the-cold-rolled-aluminum-strip-surface/e6f45dc7163d3f4ca5ba4af9ace22d46 | AB (index page) | Dark stripe rougher by 17.8 % and richer in oxygen than the bright stripe; uneven oil film as the cause |
| DG-REN05 | Ren Qing-hong (2005), "Preliminary investigation on scratch and light strip on work rolls of foil mill" (journal not seen) | https://exa.ai/library/publication/shxq35zbkt5 | AB (index record) | Scratches and light strips on foil work rolls cured through the grinding wheel of the backup roll |
| DG-JS59 | Jones S.J., Sills R.M. (1959), "The use of frequency-response tests in the analysis of a foil mill automatic gage control", Trans. AIEE Part II: Applications and Industry | https://doi.org/10.1109/tai.1959.6371539 | AB | A lead: gauge response to a sinusoidal speed change measured on a foil mill. Numbers not seen |
| DG-ZL06 | Zhang Lei (2006), "Key techniques of automatic gauge control and profile control for aluminium strip and foil", Trans. Nonferrous Met. Soc. China 16, supplement 3 | https://en.cnki.com.cn/Article_en/CJFDTotal-ZYSY2006S3082.htm | AB | "3 %" thickness deviation with fuzzy tension control on a 1350 mm mill (wording unclear) |
| DG-SUN14 | Sun Jie, Hu Yunjian, Li Bingqi, Zhang Dianhua (2014), "Automatic gauge control system and thickness optimization strategy of aluminum foil", J. Northeastern Univ. (Natural Science) 35(4) | https://xuebao.neu.edu.cn/natural/EN/10.12068/j.issn.1005-3026.2014.04.014 | AB | Structure only: Smith predictor, tension and speed loops, two stacked controllers |
| DG-HE07 | He Anrui (2007), "Influence of speed on ultra thin aluminum foil rolling", J. Plasticity Engineering (in Chinese) | https://openalex.org/W2375354790 | AB | A lead: finite elements, 45 µm entry gauge, exit gauge against speed |
| DG-YANG08 | Yang Donghong (2008), "The friction's influence on aluminum foil rolling parameter", Light Alloy Fabrication Technology (in Chinese) | https://openalex.org/W2392830525 | AB | A lead: finite elements, tension against force and gauge |
| DG-DONG06 | Dong Jun-hong (2006), "Analysis on the cause of variation of thickness deviation in aluminum foil rolling", Aluminium Fabrication (in Chinese) | https://openalex.org/W2385579641 | AB | A lead: causes of lengthwise thickness deviation with the mill's spring curve |
| DG-KIM04 | Kim T.-Y., Kwon D.-H., Choi W.-H. (2004), "A study on rolling mill dynamics model and automatic gauge control system", Proc. ICCAS 2004 | https://koreascience.kr/article/CFKO200433239342284.pdf | EX | Simulation only: 5 µm entry deviation to 1.5 and 2 µm at the exit with mass-flow control |

### Earlier sources read again or used here

| id | Reference | URL | Read here | What it gave here |
|---|---|---|---|---|
| OD-AA | Aluminum Association (2002), "Visual Quality Characteristics of Aluminum Sheet and Plate", QCA-1, 4th ed. | https://www.aluminum.org/sites/default/files/2021-10/VisualQualityCharacteristicsSheet%26Plate.pdf | FT (all definitions and both indexes from the file; photographs not examined) | The survey; no "bright spot" and no "line mark"; pressure mottling; roll streak, burnish streak, knife and mike mark |
| OD-GAG | Global Advisory Group, Guidance GAG 001, "Terms and Definitions", 3rd ed. 2011-01 | https://www.aluminum.org/sites/default/files/2021-09/GAG_001_Terms_and_Definitions_3rd_Edition_2011_01_August_21_2011_JW.pdf | FT for chapters 5.3 to 5.9 (held as EX) | The survey; sticking (of foil); broken matte finish; grinding streak; grease streak; ripple marks; "block marks"; off gauge |
| OD-EAFA | European Aluminium Foil Association (2020), "Surface characteristics of aluminium foil", 17 pages | https://www.alufoil.org/surface-characteristics | FT (the file's text) | The survey; "stains ... glossier in scattered areas"; friction marks; rolling stripes; broken matts for doubled foil only |
| OD-GB4 | GB/T 26492.4-2011, defects of wrought aluminium products, Part 4: foils | http://m.mydoc123.com/d-257354.html | FT through a third-party OCR copy; figures not seen | Sticking with its three causes; bright dot for doubled foil only; bright line; crosswise streak; longitudinal split; blister |
| OD-GB3 | GB/T 26492.3-2011, the same, Part 3: plates, sheets and strips | http://m.mydoc123.com/p-257353.html | FT through a third-party OCR copy; figures not seen | Sticking trace; black streak; feed mark; knife mark; lateral bow; traffic mark |
| PQF-EN5464 | EN 546-4:2006, "Aluminium and aluminium alloys. Foil. Part 4: Special property requirements" | https://pdfcoffee.com/bs-en-00546-4-2006-pdf-free.html (a third-party copy); https://cdn.standards.iteh.ai/samples/24066/c2c3207c4f6f4237a44395ee49086090/SIST-EN-546-4-2007.pdf (preview) | FT for clause 7 and Table 1 | The stickiness test applies to fully annealed foil of 6 to 50 µm; at most 2 m; room temperature; 3 mm removed |
| OD-GOOD05 | Good J.K. (2005), "Winding and unwinding webs: a review of the state of the science in 2005" | https://doi.org/10.15376/frc.2005.1.307 | EX (the passage on pressure-related defects) | The same statements as DG-GOOD05b |
| OD-TOY13 | A producer's technical report on annealing quality of aluminium foil (2013, in Japanese) | https://www.toyal.co.jp/research/report/44 (the same report as the file held under this id) | VP, FT (held) | Blocking, blisters and the lane under the touch roll, all after the anneal |
| OD-WANG05 | Wang Yuhai (2005), "Control of aluminium foil surface oil stain and sticking" | https://exa.ai/library/publication/th65gbmtzcc | AB (held) | Rewind tension and ironing-roll pressure at the separator as controls |
| OD-ZHF16 | Zhang F. and others (2016), "Research and application of computer control system for aluminium single-stand 4-high cold rolling mill", J. Eng. 2016(11) | https://digital-library.theiet.org/doi/full/10.1049/joe.2016.0182 | EX (sections 2.2 and Table 2 here) | Gaugemeter equation and its limits; guaranteed thickness accuracy by gauge band |
| BF-S52 | Zuo X., Lv Z. (2024), "Process optimization method for reducing the thickness difference of cathode foil for power batteries", Metals 14(2):156 | https://doi.org/10.3390/met14020156 | FT here (held as EX). The mill is a hot reversing mill; several printed units do not fit each other | Force change for a gap move with plastic stiffness; speed-up thinning in per cent and in seconds |
| PK-S16 | A thesis on thin-foil rolling and a light-gauge foil alloy (2007), part 2 | https://opus.lib.uts.edu.au/bitstream/10453/44028/13/02Whole%20part%202.pdf | EX here (8.2.1 and 10.1) | Stickiness after the anneal put down to polymerised oil residue. Its figure 2.25 on a "sticky unwind" surface (part 1) was not seen; chapter 8.2 treats stickiness after the final anneal |
| GP-R13 | CNFA (2018), "Twelve defects of aluminium foil rolling" | https://www.cnfa.net.cn/research/show-1521.aspx | VP (held; seen again in part) | Roll print and uneven gloss as points, lines or areas, periodic; tension lines |
| SS-S74 | TAPPI paper on adhesion of coatings to foil, and US 4,325,753 | https://www.tappi.org/content/enewsletters/eplace/2004/10-1schub1.pdf | EX (held; the paper's passage on oil and unwinding seen again) | About 10 mg/m² of oil before the anneal; the trade between wettability and unwinding |
| PG-YAL10 | Yalçın A. and others (2010), rolling-oil additives and contaminants by infrared spectroscopy, Vibrational Spectroscopy | https://doi.org/10.1016/j.vibspec.2010.05.002 | EX (held, not read again) | Mill oils in the rolling oil at 0.68 to 5.9 % by weight |
| P4-US974 | Patent on battery-foil roughness and residual oil (held) | see `phase4-literature.md` | EX (held, not read again) | 0.15 to 1.0 mg/m² of oil as rolled |
| OD-ABB, GP-R4, TM-LC20, PG-ZHA17, P4-SLO, SS-S58, SS-S72, L2-OND20, BF-S1, PQF-TZZB1203, OD-LU00 | as in their notes | as in their notes | held, not read again | One held statement each, quoted with its id in the note |

### Searched and not used

- A patent on a doubling oil cited by DG-CN194 (CN103409216) and a steel report on the adhesiveness of cold-strip windings (1990, title only): not read; the second concerns stickers after batch annealing of steel.
- A simulation paper on feed-forward gauge control (a compensation factor of 0.66 without feed-forward): steel, simulation, an unreliable venue; left out.
- Vendor glossaries of aluminium coil terms (three): they repeat QCA-1.

---

## What was built from this note (issue 101)

Added after the research. The rows live in `physicroll/band_faults.py`; sources a row or a computed line cites are registered in `physicroll/band_products.py`.

**Built.** A kind of fault of its own for laps that stick before annealing (seven causes), always offered, for hard single-sheet foil too. In the kinds that were there: bright spots (six causes), a dark line and residue from the rolling oil among the spots (the last from PG-ALC26 and PG-YAL10 as read in `plant-gaps-changes-breaks-yield.md`); six causes of line marks and other names among the scratches; two causes of irregular thickness; a pattern on the coil end and camber among the edge faults; a fold that splits among the wrinkles; blisters after the anneal. Seven new questions; the others are questions the tool had. The plant's words stand beside the kinds and the causes, so a text search finds them.

**Choices where the note left one open.**

- Line marks are rows of "Scratches or rub marks", not a kind of their own. That kind now asks first whether a fingernail feels the line; "no" shows one sentence and a button to the band questions, which look closer at a line that repeats or stays at one place. The groove row was joined to the row for a fixed point. The lubrication line, the streak from the stock and tension lines got no row of their own: the band questions and "White or light stripes from the cast strip" hold them.
- Bright spots ask nine questions, not all that the rows could use: "under something above the strip" is not asked there, and "after a stop" is not asked for laps that stick.
- An irregular thickness speaks against the four causes that name another pattern (our reading).
- A doubled pack alone never speaks for a cause; foil rolled single speaks against the two causes of a doubled pack.

**Computed lines.** The pressure between the laps and its share of the yield stress; the air film against the roughness; the weight of 2 m of hanging foil; the answer of the exit gauge to entry gauge, hardness, speed, entry tension and oil temperature. None is a limit and each line says so. The note speaks of a lap slip margin the tool already has; it has none. The line shown is worked out from the computed pressure: the friction between laps below which the winding torque alone can turn them, without the outermost quarter of the build-up. The gauge answers are taken with the screw held and no gauge control. The ones for speed and oil temperature rest on a friction law that is not fitted to any mill.

**Left as gaps.** Rolls of cluster and six-high mills that carry marks; a lane spacing that equals the spacing of a machine part; "follows the coil" for holes; vibration from the electrical supply; the bearing sleeve of a backup roll; oil temperature for herringbone. Cooling of a coil on its core is a row but is not computed.

**Not registered as sources**, because no row or line cites them: DG-ZN, DG-HB, DG-GB22638, DG-EN12258, DG-LC03, DG-TJ10, DG-TG, DG-MA20, DG-LI18, DG-JS59, DG-ZL06, DG-SUN14, DG-HE07, DG-YANG08, DG-DONG06, DG-KIM04, PG-ZHA17, SS-S72. DG-MAK is the source the catalogue holds as PG-MAK.
