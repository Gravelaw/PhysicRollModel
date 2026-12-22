# Plant-level gaps: roll and equipment life, the plant's own automation, after the mill

Research only. Nothing in the repository was edited, committed or pushed, and nothing was posted to GitHub (issues 23 and 67 were read). Searches used generic technical terms only.

**Read tags.** [FT] source read in full. [EX] the source itself, read in part (excerpt delivered by the search or fetch tool, tables or figures missing). [AB] abstract only. [CIT] title or a citation in another source only. [VP] vendor, trade, encyclopaedia or unattributed page. "(steel)" marks a source from steel rolling. `[computed]` and `[derived]` are my own arithmetic or reasoning. Earlier project ids (RG, PK, TM, SS, WE, PT, BF, PQF, P4, ID) are used where the earlier notes already answer a point.

## The findings that matter most

1. **Roll life in aluminium foil mills is still almost unpublished.** I found three aluminium numbers, all weak, and no wear profile, spalling statistic or backup-roll change criterion for an aluminium mill.
2. **Equipment condition as a cause is published with signatures for steel mills only.** The gap hydraulics give fixed frequencies of tens of hertz. "Find causes" has roll, bearing, gear, spindle and drive causes but no hydraulic one.
3. **The control-mode questions that would change the tool's result are few.** The largest is the flatness target: foil is often run with loose edges on purpose. The engine accepts a target per zone; the app does not ask for it.
4. **After the mill, annealed foil has the one new computable rule of this search.** A 1994 patent gives the anneal time for oil removal from coil width and foil roughness. It does not apply to battery collector foil, which is delivered hard.
5. **For battery collector foil the published content is limits and directions, not models.** One derived point is new: published finish-roll roughness for battery foil lies below the roughness window a collector-foil patent claims for coating adhesion.

---

## Topic 1. Roll and equipment life

### (a) What is published

**Work-roll change intervals and roughness decay**

| Statement | Conditions | Source, level |
|---|---|---|
| Uncoated work rolls changed every 300 km of strip; chrome-plated (8–10 µm, HV 900–1200) at least 1500 km; each change with roll warm-up about 1.5 h; speed 950 raised to 1050 m/min. The stated reason for changing is that roughness falls fast and the roll loses grip. | aluminium can body stock, cold mill at 950–1200 m/min | CN application 201910315357 (2019) [EX] |
| Chromed foil rolls hold their finish "for long runs"; polished steel roll loses 30 % of reachable speed in 8–12 h, chromed 10 % in 36 h. | one foil plant, 6.5 µm | already held: PK-S16 [FT] |
| In cold and temper rolling "wear" means loss of roughness or texture; a roughness-evolution model and a damage model exist in the paper. | steel | Bolt et al. 2010, Rev. Métall. 107, doi:10.1051/metal/2010026 [AB]; project RG50 |
| Chromed roll kept its roughness about five times longer than the uncoated one (sampled at 20 to 500 km). | steel temper mill, 1.2 mm strip, 1 % reduction | de Oliveira et al. 2017, doi:10.5151/1983-4764-28100 [EX] |
| Change the work rolls when going from narrow back to wide ("wide first, then narrow"), and on roll pits, roll marks, bright lines or severe dark lines. | 2000 mm four-high foil mill, rolls 280(260)/800 mm, 1500 m/min, product 0.03–0.09 mm | unattributed operating instruction, renrendoc.com/p-85007486 [VP] |
| Roll surface hardness HS 100–105 new, not to be used below HS 90; hardened depth 10–15 mm; pair matched to 0.025 mm; Ra roughing 0.30–0.35, intermediate 0.08–0.09, finishing below 0.03 µm. | foil mills in general, unreferenced | encyclopaedia entry, baike.mysteel.com/doc/view/45942 [VP] |

No roughness-against-length curve for an aluminium roll was found. The steel fit the project holds (WE-ZHQ19) stays the only formula.

**Backup rolls**

- One plant's rule: change backup rolls in pairs after every two months of continuous production; in pairs at once on spalling or scratches; a single roll may be changed for a bright line within the first month [same operating instruction, VP]. This is the only aluminium foil figure found.
- Backup rolls in cold and temper mills wear very unevenly along the barrel; contact fatigue (work hardening, then "crumbly spalls") is the main damage in every mill studied; the wear profile changes the contact stress and "mills struggle to define" a safe campaign length [RFCS BURWEAR project abstract and Flament et al. 2026, doi:10.33313/390/183, AB; steel]. The final report (doi:10.13140/rg.2.2.11550.19527) was not obtained.
- Remove 2 mm on the diameter at each redress to take out surface fatigue cracks, predicted less than 0.7 mm deep [Frolish and Beynon 2004, doi:10.1179/030192304225018181, EX; steel hot strip mill].
- A spalled backup roll after 28 days and 178 723 t had a work-hardened layer 1.2–1.8 mm deep [Servin-Castañeda et al. 2022, Materials 15:3524, EX; steel].
- The grooved-backup-roll experiment shows the backup roll takes part in the roll coating: without contact on the coating the reachable reduction fell by about 10 points (A5182), and flat backup rolls gave more wear debris (A1050) [Sugii and Utsunomiya 2019, J. JILM 69:120, AB; laboratory].

**Damage after a strip break or incident**

- Already held: incident rolls rest at least 240 h, eddy-current test every 0.5 mm removed, a further 0.2–0.3 mm after a clean test [RG5 EX, aluminium].
- An aluminium reversing cold mill recorded 5 roll changes for scratches and marks against 26 for aluminium pick-up (4 severe). A break, skidding or pick-up overheats the roll locally; the thermal shock leads to spalling. A spalled band on the backup roll, 80 mm wide and 350 mm long, printed onto the work roll and the strip [Li and Li, repost, journal not shown, knowcat.cn/p/20240522/1138567, VP].
- Steel tandem mill: 80 % of service defects were 0.2–0.8 mm deep, over 20 % were 1.0–2.5 mm; nominal removal is 0.5 mm; untested rolls failed 2.5–3 times as often [Singh et al. 2011, eprints.nmlindia.org/4611, EX; steel].
- Roll-borne foil defects recur at the roll's period; named causes are wrong grinding, foreign matter, incoming defects, roll fatigue, rolls striking each other and slipping [CNFA 2018, VP, unreferenced].

**Condition of the gap hydraulics, chocks, bearings and spindles**

| Source of trouble | Published symptom and signature | Source, level |
|---|---|---|
| Servo valve and servo loop | The loop behaves as a second-order system with a resonance near 40 Hz. Oil contamination, spool wear, blocked nozzles or an amplifier fault change its damping; too little damping gave thickness hunting on a plate mill. Damping 0.6–0.8 was held as healthy on a cold mill; outside it the gain was retuned or the valve changed. | Kitamura et al. 1991, doi:10.5687/iscie.4.235 [EX; steel] |
| Two gap cylinders interfering | A limit cycle between operator-side and drive-side gap control; 34 Hz in the simple model. | Hayama et al. 2000, doi:10.1299/kikaic.66.1810 [AB; steel] |
| Servo valve and stand coupling | 80 Hz vibration at the top of the stand and in the pressure behind the valve. | Liu et al. 2024, doi:10.1007/s12541-024-01017-4 [AB; steel cold mill] |
| Cylinder seal leakage | More leakage adds damping and slows the response (laboratory rig); a simulation paper finds more vibration with leakage. The two disagree. | Kővári 2015, doi:10.12700/aph.12.3.2015.3.8 [EX]; Processes 7:792 [EX, simulation] |
| Chock and liner clearance | Too large: lower horizontal stiffness, more vibration, thickness differences, bright and dark stripes, crossed rolls. "Generally within 1 mm". One hot mill's levels: work roll below 1.5 mm good, liners replaced from 2.0–2.5 mm; backup roll below 2.0 mm, replaced from 2.5–3.0 mm. | Sensors 25:1887 (2025) [EX; steel]; Metals 9:727 (2019) [EX; steel hot mill] |
| Roll bending and chocks | Bearings in stands with bending last half as long; vibration rose above 50 % of the bending range. | article on a 2030 mm tandem mill, author not shown in the part read [EX; steel] |
| Backup-roll eccentricity | Also thermally induced at roll changes and stops; shows at the backup roll's rotation and harmonics. | already held: TM-LC18 [EX], aluminium |
| Work-roll bearing | 315 Hz at 470 m/min, twice the inner-race frequency, 20–25 mm pitch. | already held: TM-LC14 [FT], aluminium |
| Gears, couplings | 5–90 Hz band for couplings and gearing; gear mesh with sidebands; fifth-octave marks need such a forced source. | Dragomir 2014 [EX; steel]; Kim et al. 2012 [EX; steel]; project LC13, LC14 |

Nothing was found on spindle wear by itself, on Morgoil-type bearings in foil mills, or on any of these for an aluminium foil mill.

### (b) What the tool already has

- **Causes in "Find causes"** (`band_diagnosis.py`): work-roll-borne marks (line 245), backup-roll-borne marks (252), order-locked drive or bearing excitation (258, with the spindle candidate at 2508), torsional or low-frequency drive vibration (265, 5–30 Hz), fifth-octave resonance with the "backup roll already marked" rule (235, 2408). Lengthwise causes in `band_width.py`: roll-surface band "wear band, pick-up streak, two-tone step" (8444), grinding feed marks (8451).
- **Questions** (`band_plain.py`): "gone after work-roll change" (473), "gone after backup-roll change" (475), positions move after a work-roll change (420), appeared after a narrower coil (509), follows previous strip edges (496), changes after wiper cleaning (450), measured vibration in Hz (520), gauge variation (468), gear meshes (821), roll bearings (826), grinder marks (836), the second backup-roll diameter.
- **Not there:** any cause or question on the gap hydraulics, servo valves, chocks or liners; the age of the roll set; whether a break or pick-up preceded the marks; spalling. The register says so in part: L-DYN-05 (cylinder is a first-order loop), L-MACH-04 and -05 (no stack friction, no chock clearance), L-GRIND-05 (no wear model), gaps C4, C6, G13.
- **Already proposed:** issue 23 (roll and coolant plan for a campaign: camber, bending preset, coils to running shape) and issue 67 (roughness and oil viscosity per roll set and oil sample; stack friction; mill modulus for chatter). Neither covers roll age, incidents or the hydraulics.

### (c) What could be built

| Package | The user would see | Inputs | Kind | Size | Main risk |
|---|---|---|---|---|---|
| **1A. History questions in "Find causes"** | Three yes / no / don't know questions in the existing "More details" group: "Did it start after a strip break, a wrap on the roll or a pick-up?"; "Does it get worse the longer the rolls are in?"; "Did the gauge swing appear after a roll change or a stop, and fade over a few coils?" They add evidence to causes that exist; no new cause. | none held today | labelled rules (RG5, CNFA page, TM-LC18, the pick-up article) | small | the weights are analyst choices; sources are weak or from steel |
| **1B. Roll set record** | In the roll set group: hours, km or coils since the work-roll change; weeks since the backup-roll change; chromed or not. Shown beside the set-up rows as a fact, with the published practice next to it marked as one plant's practice, never as a limit. | not held (the roll set has diameters only) | recorded fact; labelled practice | small | invites reading "two months" or "300 km" as limits; depends on issue 67 for any use in the friction |
| **1C. Gap hydraulics named in the low-frequency cause** | The existing low-frequency cause gains a second named source, "gap control hunting", with its own separating measurement: servo spool or cylinder pressure signal against motor torque; try constant force. Frequency fixed, not tied to roll speed, tens of hertz. | vibration in Hz, pitch at two speeds, gauge variation: all held | labelled rule | small to medium | every source is a steel mill; a foil pass at closed gap in force mode may not behave so |
| **1D. Chock clearance as a help text in the chatter result** | One sentence: the tool cannot see chock play; published limits are of the order of 1 to 2.5 mm on steel mills. | none | statement | very small | steel hot-mill numbers on a foil tool |

Not worth building: a roll wear law, a backup-roll campaign or spalling model, a regrind planner. There is nothing for aluminium to fit or check them with (this confirms `roll-grinding.md` section 5 and `what-else-to-simulate.md` 3.10).

---

## Topic 2. The plant's own automation

The earlier notes already cover most of this (`gap-thermal-material-dynamics.md` 2.C; `phase4-literature.md` 1.1, 1.4, 2.3, 2.7). I add only what is new or what bears on the question "which few questions change the result".

### (a) What is published

**Gauge control by pass**

- Position control of the screw down to about 0.1 mm; "especially below 40 µm" more force changes nothing. Force is then held constant and gauge is controlled by speed and tension; speed-tension optimisation raises speed until tension reaches its limit. Reduction starts at about 100–200 m/min. Loss-to-tension ratio 1:2 on a foil mill against 1:20 on a reduction mill [Knauth and Roskowetz, ABB, Aluminium World 2009, EX; probably the project's P4-ABB09].
- Closed gap from about 80 µm; force ineffective below 50 µm. Actuator bandwidths: gap cylinders up to 20 Hz, tension "low", zone cooling up to 2 Hz. Spray zones of 52 mm, pulse-width valves. Gauge performance 2 sigma ±1.0 % at 0.2 mm [Moschini, Sinagra, Gioachin 2019, A&L Alluminio e Leghe, FT; a foil producer and a mill builder].
- Gap control above 0.2 mm; force loses effect below 0.1 mm; many mills steer tension open-loop from a torque limit, so the tension drifts from its target [CN application 201710820816, EX].
- Position above 0.1 mm, tension below 0.15 mm, speed for the last passes; tension and speed each have only about ±10 % of range, so two controllers are stacked; loop response about 3 Hz [integrator slides for a 1700 mm foil mill, VP; "Multistage hydraulic AGC", Nonferrous Metals Processing 1997(4), snippet].
- A review by a foil producer: gauge control acts on load, speed and unwind tension and reaches about ±3 % [Matsuoka, Higashi et al. 2017, J. JILM 67:641, EX].
- Operator's view, from a training text of an unnamed plant [VP, read nearly in full]:
- gap mode: gauge and shape good;
- force mode: entry gauge swings pass straight to the exit, shape stable, no creasing;
- tension/speed mode: force by hand; the system trims unwind tension first and moves speed when tension reaches its upper or lower limit; speed changing too fast breaks the foil; tension at its lower limit gives creases;
- for foil below 0.1 mm "force has no clear effect on gauge, it only steadies the shape";
- when tension is over its limit the operator raises force or speed;
- accelerate in one go, because gauge and shape move during the ramp.

The sources disagree on where the change-over lies: 40, 50, 80, 100, 150 or 200 µm. It depends on roll diameter, width and alloy; no source gives a rule.

**Flatness control**

- Already held: target of 30 I-units loose edge on 2 × 6.5 µm foil, held within 6 I-units [SS-S31].
- Operator practice [same training text, VP]: against edge cracks set the shape target to its maximum, cut the edge sprays, lower bending by hand, keep tension low, set the edge correction to "loose"; a lace-like coil end face is the sign of loose-edge rolling. Bending in manual for crease-prone coils. Bending stuck at its positive limit with the edge still wrong means the ground camber is too small.
- The shapemeter is put in service only below 0.4 mm exit gauge on the foil mills (4.0 mm on the cold mill); 27 or 28 rings of 52 mm; an edge ring covered less than 35 % is not shown [same, VP].
- A variable-crown backup roll and side-to-side push-up difference for overall and one-sided shape; sensor zones 25–50 mm [J. JILM 67:641, EX].

**Set-up models and adaptation.** Nothing new beyond `phase4-literature.md` 1.1 and 1.4. One 1997 paper describes set-up from stored expert values with a second correction after the pass reaches speed, and three optimising modes (quality, area, weight) that shift the gauge target inside the tolerance [Liu et al. 1997, J. Univ. Sci. Technol. Beijing 19 suppl.:52, EX, garbled scan].

### (b) What the tool already has

- **Asked** (`band_plain.py`): "How the roll gap is held on this pass" (1488: constant force, held position, entered stiffness); gauge distance and response (1502, 1506); tension loop bandwidth (1509); tension trim limit (1512); Smith predictor (1515); speed ramp limit (1518); cylinder gain, bandwidth and force filter (1070–1074); what stays the same when the bender moves (1687); whether the flatness control moves the bender (1764); valve steps and times (1359 on); shapemeter zones, edge zones and resolution (1150–1174).
- **The tool's own gauge loop** is an entry-tension trim with speed relief at the trim limit (L-DYN-11). That is the published tension/speed mode, so the structure question is already answered by construction.
- **Not asked:** the flatness target. The engine takes one per zone (`width_model.flatness_control.target_i_units`, `band_width.py:309`, `388–398`), but no app question writes it. Also not asked: whether tension or speed sat at its limit when the trouble showed; whether flatness control ran in automatic.
- Register: L-DYN-05, L-DYN-11, L-LOOP-01 to -03, L-MEAS-01; gaps C1, G5.

### (c) What could be built

| Package | The user would see | Inputs | Kind | Size | Main risk |
|---|---|---|---|---|---|
| **2A. Flatness target question** | In the flatness control group: "Is the flatness target flat, or set for loose edges?" and, if loose, "How loose at the edge (I-units)?" The flatness rows, the edge tension row and the cause "profile / flatness mismatch" then read a deliberate loose edge as intended. | edge value new; the engine field exists | input to an existing option | small to medium | one number must become a curve across the zones: the shape is an analyst choice |
| **2B. "At its limit" question in "Find causes"** | One question: "When it shows, is the unwind tension or the speed at its limit?" (tension low, tension high, speed changing, no, don't know). Adds evidence to creases and to gauge swings; the result names the published operator remedy. | none held | labelled rule (training text, ABB paper) | small | the only source for the crease and break links is unattributed |
| **2C. "In automatic?" record** | One yes / no beside the simulated loop: "Was the flatness control in automatic?" Changes wording only: the simulated loop is then plainly not what happened. | none | recorded fact | very small | adds a question that moves no number |

Not recommended: any emulation of feed-forward, mass flow or a vendor's flatness law. The published descriptions give structure and no gains (C1, G5 stay open), and the register already says the loops are the tool's own.

---

## Topic 3. After the mill

### (a) What is published

**Separating a doubled pack**

- Separating runs with trimming and slitting, and the full length is inspected for pinholes and surface there. The winding is set by tension (unit tension and taper), touch-roll pressure and speed (air drawn between laps); together they set coil hardness. A coil not wound evenly hard slips or gives surface faults after the heat treatment. Razor blades for thin foil, round knives for thick [J. JILM 67:641, sections 2.7–2.8, EX].
- Nip force of the ironing roll too high: the laps stick together in the anneal. Too low: the web goes out of control [US 3,680,804, EX].
- Already held (PK-S2): the two sheets rarely match in gauge, flatness and profile; a profile is mirrored when the coils pay off in opposite senses; mismatch gives slip between the sheets or buckling; too much release oil gives flecking and blisters.
- No speed, tension or break figure for separating below 10 µm was found.

**Final anneal and degreasing (annealed foil; not battery collector foil)**

- **A computable rule.** Anneal at or above the distillation end point of the rolling oil (the description suggests not more than 100 °C above it), for a time t in hours with `0.1 ≤ w / √(Ra · t) ≤ 0.6`, w the coil width in metres, Ra the mean of both faces in µm. Above 0.6 the contact angle stays over 30° and adhesive is repelled, worst at the coil centre; below 0.1 the oxide grows past 3 nm and bond strength falls at the coil edge. Examples: 1N30 at 7 µm, widths 0.5 to 1.5 m, Ra 0.24 µm, oil end point 260 °C, anneal 300 °C; 1100 at 15 µm; 8079 at 80 µm, Ra 0.16 µm, where 280 °C failed against a 300 °C end point [JP H06-108209 A, 1994, EX: claims and examples through a machine translation; the table values did not come through].
- Read as a time: `t ≥ w² / (0.36 · Ra)`. That is 2.9, 11.6 and 26.0 h for 0.5, 1.0 and 1.5 m at Ra 0.24 µm, and 71 h for 1.6 m at Ra 0.10 µm `[computed]`. The width-squared form fits the project's note that the oil must travel up to half the width through a lap gap below 1 µm [SS-S65].
- Practice: 250–300 °C metal temperature for 30–60 h depending on coil size. Sticking rises strongly above 250 °C; discolouring above about 400 °C. Laboratory table on 5 µm foil: sticking force 0.10 g/mm after 40 h at 215 °C, 0.15 after 6 h at 300 °C, 0.35 after 2 h at 400 °C; a short anneal that leaves oil sticks more (0.85 after 6 h at 215 °C) [US 4,325,753, 1982, EX].
- A producer's fault list, causes only, no numbers [Toyo Aluminium technical report, winter 2013, FT]:
- oil residue: fine foil roughness, coil wound too dense, much oil carried in, heavy oil fractions, too little heat;
- blocking (sticking): too hot or too long, winding tension or touch-roll pressure too high, local touch-roll contact, oil with much additive baked on;
- blisters: fast heating or cooling, much oil carried in, loose coils (hard coils give harsh blisters), large coils;
- heat wrinkles at the outer laps on fast cooling, worse on hard coils.
- The anneal recipe must be set from the oil's properties, the foil roughness, the oil carried and the coil hardness [J. JILM 67:641, EX].
- High-voltage capacitor foil: oil carried into the intermediate or final pass gives yellow stains after the anneal and sticking [training text, VP].

**Battery collector foil: wetting, residual oil, cleaning**

- Battery foil is delivered hard, so the dyne value matters far more than for annealed packaging foil, and it "attenuates with storage time". Measured at 0 and 100 days (25 °C, 50 % humidity): 32 → 31, 33 → 32, 35 → 35 for the patent's oil with corona (10–12 kW) and 5–7 h at 40–45 °C; comparison oils 28 → 25, 25 → 20, 30 → 27, 29 → 23, 30 → 26 [CN113385536B, EX; the A document is the project's BF-S14].
- Normal anneal degreasing cannot be used, because of softening. One route: clean with light white oil, then hold below the foil's recovery temperature (100 °C in both examples) under vacuum (below 0.5 or 2 mmHg) for 2–10 h; result above 36 dyn; 1070 at 12 µm and 1235 at 15 µm [CN114798771B, EX through a summary]. The patent puts the recovery range at 100–130 °C; the tool holds 80–90 °C for the coil (PT-T1, PT-T2). The two are different criteria (property loss over time against a 2–10 h hold) and should not be merged.
- Oil viscosity and additive ratio set the oil carried out, and that sets the dyne value; customers ask for a stable 32 mN/m; pens of three makes read differently on the same sample [Qin and Li 2020, AB: only the introduction is open; the table is an image].
- Less oil carried by shielding the backup roll and air nozzles at the roll gap [CN114345937B, AB]. Chemical degreasing to 5 mg/m² per side or less [CN114381741B, AB]. On severe carry-over check wipers, oil guide plates, splash guards, blow-off angle and air volume [training text, VP].
- Laboratory surface energy of untreated collector foil: 37 dyn/cm, above 72 after corona [Li et al. 2011, ECS abstract, AB]; 47.9 mJ/m² untreated against a water-based slurry of 62.9 mN/m [Li et al. 2012, J. Electrochem. Soc. 159:A1152, EX]. With corona the slurry contact angle fell from 83.0° to 28.5° and adhesion rose from 5.7 to 48.6 N/m [Li et al. 2015, ECS abstract, AB]. Plasma-cleaned foil loses wettability again with time [Strohmeier 1989, 1992, AB].

**Roughness against coating adhesion**

- Already held (P4-US974): Ra 0.15–2.0 µm in both directions, ratio 0.5–1.5, oil 50–1000 µg/m², peel at least 2.0 N/25 mm. Two samples with along-rolling Ra of 0.06 and 0.11 µm failed (1.93, 1.98).
- Rougher (etched) foil: contact angle 47.4° → 39.7°, adhesion 15.3 → 79.6 N/m [Zhu et al. 2023, Green Chem. 25:3503, EX; laboratory].
- **Derived.** Published finish-roll Ra for battery foil is 0.04–0.05 µm [CN113385536B], 0.10 µm [PQF-CN1129] and 0.07–0.135 µm [BF]. With "foil roughness about equals roll roughness" (catalogue fact) the as-rolled foil sits below the 0.15 µm floor of that patent, which is why the patent roughens the foil separately `[derived]`. A patent claim is not a requirement; a producer's specification of Ra 0.07–0.22 µm (BF-S9) overlaps it only at the top.
- Units differ between sources: µg/m² of oil in P4-US974, below 5 mg/m² of carbon in BF-S9, 5 mg/m² per side after degreasing, about 10 mg/m² before and 1 mg/m² after an anneal in SS-S74.

**Slitting**

- Already held: burr classes 150 / 100 / 50 µm, no V notch, dust at most 200 µm, tower and stagger limits. Read again in the English draft of GB/T 33143 [BF-S2, EX]: burr is measured under a microscope on a 30 cm edge sample; no dense aluminium powder visible by reflected light on the end face; end-face stagger at most 1 mm; visible oil spots not allowed, volatile ones allowed.
- One slitting window for 9–12 µm battery foil: winding tension 50–70 (unit printed incompletely), tension gradient 70–90 %, ceramic blade side clearance 0.1–0.4 mm, angle 40°, speed raised in three steps to 450–650 m/min, contact roll crown 0.15–0.3 mm. Wrong settings give burr, turned edges, pits, stagger, arrow marks and loose coils; no burr size is given [CN108393954A, EX].
- Burr limits of 7–8 µm seen on the web are cell makers' limits for slit coated electrode, not for bare foil [equipment brochures, VP]. They must not be mixed with the foil standard.
- No published link from a rolling setting to slit burr was found. The standards' own links are flatness and coil build.

**Pinhole and surface inspection**

- GB/T 33143-2022 has an on-line pinhole method (Annex A) and on-line surface methods (Annex B); on-line pinhole results are "agreed between supplier and purchaser"; the table limits are for the off-line test [BF-S2 and a text copy, EX].
- What detectors resolve, by makers' data sheets [VP]: 5 µm in foil with a camera cluster and LED backlight, to 1000 m/min; below 15 µm (10 µm optional) with laser lines and photodiodes at separators and slitters, to 1400 m/min, 80 mm across the web; 25 µm with line cameras on battery-foil slitters, to 1200 m/min; 5 µm with a laser system on doubled foil at separators. An off-line analyser counts down to 5 µm on a 100 × 100 mm sample to EN 546-4. One maker offers a mill-mounted system that finds periodic work-roll marks and holes above 200 µm at up to 2000 m/min.
- A count therefore depends on the smallest hole the detector sees `[derived]`.

### (b) What the tool already has

- `band_products.py`: the property `surface_oil_wettability` (559; aliases 584–587) and `slit_edge`, `stickiness`, `splices` (562). For battery collector foil: wetting tension at least 30 / 32 mN/m (4505–4515), customer and mill-design values and "corona adds 1–3 dyn" (3156–3160), slit edge with burr classes and dust (4543–4556), splices, pinholes (4496–4504), "Surface for coating" naming P4-US974 without its numbers (4597–4606). The thermal row "Wettability (dyne)": additive 3.5 % gives 29–30 dyn, 8 % gives 28, falling within 12–24 h (2909–2912), with the note that no source links temperature to dyne (2917). General facts: separation, trim and slit at 300–600 m/min (4355); final anneal 240–280 °C up to 70 h (4358); dryness against stickiness (4361); EN 546-4 stickiness at most 2 m hanging length (3589–3592).
- App: coil hold temperature and time (1768, 1773), pinhole standard and grade (1776, 1781), winding tension (1079), ironing roll load (1449), doubled final pass (651). Cause "Oil carry-over, drips or stain" (`band_width.py:8487`).
- Register: G14 not built; L-BITE-16 (doubled pass not modelled); B5, B7; A10.
- **New against this:** the anneal-time rule; the sticking table against temperature; the producer's fault list tying winding tension, touch-roll pressure and foil roughness to oil residue, blocking and blisters; the 0 and 100 day dyne table; the vacuum hold below recovery temperature; the surface-energy and adhesion measurements; the derived roughness gap; detector resolutions and the on-line annexes; the slitting window.

### (c) What could be built

| Package | The user would see | Inputs | Kind | Size | Main risk |
|---|---|---|---|---|---|
| **3A. Anneal window for annealed foil** | In "Check a set-up", for products in O temper only, one block "After the mill: final anneal": the shortest anneal time for oil removal from coil width and foil roughness; a mark if the anneal temperature is below the oil's distillation end point; the published sticking facts beside it; with the coil heat-up time of `what-else-to-simulate.md` 3.9 if that is built. | coil width and strip roughness held (Rq, to be read as Ra); oil distillation end point, anneal temperature and time new and optional | computed from a labelled patent rule | medium | one patent, read through a translation with its tables missing; could be taken for a furnace recipe |
| **3B. "What moves it" lines for battery foil wetting** | Under the wetting-tension requirement: the published movers with their sizes (additive level, storage time, corona, vacuum hold, oil carry-over devices), and two optional inputs: "Corona at the slitter?" and "Days between rolling and coating". No predicted dyne value. | additive level and oil grade partly held; two new | labelled rules | small | all patents; pens of different makes disagree; no model |
| **3C. Roughness note for coating** | One line in "Surface for coating": the final-pass roll roughness entered, the foil roughness it implies, and where that lies against the patent window. | final-pass roll roughness held | derived from two catalogue facts | small | Ra against Rq, and across against along rolling; a claim shown beside a requirement |
| **3D. Coil build to downstream rows** | In the coil results: a sentence when winding tension or ironing load is high or low, naming the published consequences (sticking and harsh blisters when hard; blisters, sagging and slip when loose). Direction only. | winding tension, ironing roll load held | labelled rules (Toyo report, separator patent, review) | small | no threshold is published; "high" and "low" would be the tool's own |
| **3E. Catalogue statements** | Added source lines: detector resolutions and "on-line counts by agreement"; the slitting window; the electrode burr limits marked as not foil limits; the doubled-pack mismatch facts in the doubled-pass panel. | none | statements | small | vendor data sheets |

Not recommended: a burr predictor, a dyne predictor, an oil-removal simulation, a separator break model. None has a published basis.

---

## Ranked recommendation across the three topics

1. **2A, flatness target question.** Small; the engine field exists; it changes how flatness rows and one cause read; the evidence (30 I-unit loose-edge target, operator practice) is the firmest here.
2. **1A, history questions in "Find causes".** Small; three questions feeding causes that exist; closes the most visible hole of topic 1 without a model.
3. **3A, anneal window for annealed foil.** The only new computed content. Medium. Build it behind the temper so it never shows for battery collector foil, and label it as one patent's rule.
4. **3B with 3C, battery foil wetting and roughness lines.** Small; serves the lead product; rules and one derived note.
5. **2B, "at its limit" question.** Small; uses the tool's existing tension-then-speed loop.
6. **1B, roll set record.** Small, but only useful together with issue 67 (roughness per roll set) and issue 23; best built there.
7. **1C, gap hydraulics as a named source.** Small to medium; steel-only evidence, so it needs a plain label.
8. **3D, 3E, 2C, 1D.** Statements and help texts; do them when the neighbouring code is touched.

## What could not be found

- A roughness-against-length or wear-depth curve for an aluminium cold or foil work roll; a measured worn profile; roll-coating build-up in numbers.
- A backup-roll campaign length, wear profile or change criterion for an aluminium mill beyond one plant's "two months".
- Roll change statistics by cause for a foil mill beyond PK-S16 and one reversing cold mill.
- Roll damage after a foil break, quantified (depth, share of rolls scrapped).
- Any fault signature of servo valves, gap cylinders, chocks, liners, oil-film bearings or spindles measured on an aluminium foil mill; chock clearance limits for such a mill.
- A rule for the gauge at which a given mill passes from gap to tension and speed control.
- Gains, limits or adaptation laws of any commercial gauge, flatness or set-up system; how often operators override them.
- Hot-edge spray flows, temperatures or powers (still open, as in G7).
- Separating speeds, tensions and break rates below 10 µm; any model of separating.
- A link from a rolling setting to slit burr height; burr against foil strength or flatness.
- Residual oil in mg/m² against dyne value for battery foil as a table; the body of the one paper on it is closed.
- Wetting tension against oil viscosity grade in numbers; against coil temperature or winding tension.
- A sticking threshold in winding tension, ironing load or coil density.
- The table values of JP H06-108209 A, the BURWEAR final report, the full text of Bolt et al. 2010, Kitamura et al. beyond the part read, and the papers tagged AB.
- Treverton and Thomas 1989 on contaminants on annealed foil and adhesion was seen by title only.

## New sources

| Id | Citation | URL or DOI | Level |
|---|---|---|---|
| GP-R2 | CN application 201910315357 (2019), production method for can body stock in aluminium cold rolling | https://www.xjishu.com/zhuanli/23/201910315357.html | EX |
| GP-R3 | Mill operating instruction, 2000 mm four-high foil mill, author and plant not shown | https://www.renrendoc.com/p-85007486.html | VP |
| GP-R4 | Mill operators' training material (questions and answers), unnamed plant | https://www.renrendoc.com/paper/124683850.html | VP |
| GP-R5 | "Rolling of aluminium foil", encyclopaedia entry | https://baike.mysteel.com/doc/view/45942.html | VP |
| GP-R6 | de Oliveira et al. (2017), A critical evaluation of hard chrome covered rolling mill rolls, ABM seminar | doi:10.5151/1983-4764-28100 | EX, steel |
| GP-R7 | Singh, Mondal, Choudhary, Mishra, Prasad (2011), Detection of defects on cold rolling mill rolls, NDESAI 2011 | https://eprints.nmlindia.org/id/eprint/4611/ | EX, steel |
| GP-R8 | Frolish, Beynon (2004), Design criteria for rolling contact fatigue resistance in back-up rolls, Ironmaking and Steelmaking 31 | doi:10.1179/030192304225018181 | EX, steel |
| GP-R9 | Flament et al. (2026), AISTech; RFCS BURWEAR final report (2025) and project abstract | doi:10.33313/390/183; doi:10.13140/rg.2.2.11550.19527 | AB, steel |
| GP-R11 | Servin-Castañeda et al. (2022), Materials 15(10):3524 | https://pmc.ncbi.nlm.nih.gov/articles/PMC9147539/ | EX, steel |
| GP-R12 | Li Binbin, Li Na, Analysis and treatment of aluminium pick-up on cold-mill work rolls (repost) | http://www.knowcat.cn/p/20240522/1138567.html | VP |
| GP-R13 | CNFA (2018), Twelve defects of aluminium foil rolling | https://www.cnfa.net.cn/research/show-1521.aspx | VP |
| GP-R14 | Sugii, Utsunomiya (2019), J. JILM 69(2):120–124 | doi:10.2464/jilm.69.120 | AB |
| GP-R15 | Kitamura, Nakayama, Konishi, Yabumoto (1991), Trans. ISCIE 4:235 | doi:10.5687/iscie.4.235 | EX, steel |
| GP-R16 | Hayama, Nishizaki, Mohri (2000), Trans. JSME C 66:1810 | doi:10.1299/kikaic.66.1810 | AB, steel |
| GP-R17 | Liu, Wang, Qi, Wang, Yan (2024), Int. J. Precis. Eng. Manuf. 25:1557 | doi:10.1007/s12541-024-01017-4 | AB, steel |
| GP-R18 | Kővári (2015), Acta Polytechnica Hungarica 12(3); Processes 7(11):792 (2019) | doi:10.12700/aph.12.3.2015.3.8; https://www.mdpi.com/2227-9717/7/11/792 | EX |
| GP-R19 | Real-time measurement of bearing housing clearance in a rolling mill, Sensors 25(6):1887 (2025) | https://www.mdpi.com/1424-8220/25/6/1887 | EX, steel |
| GP-R20 | Effect of clearances in mill stands on strip end motion, Metals 9(7):727 (2019) | https://www.mdpi.com/2075-4701/9/7/727 | EX, steel |
| GP-R21 | Dragomir, Mechanical Testing and Diagnosis 2014 (IV) 3:5–12; Kim et al. (2012), ISIJ Int. 52:2042 | https://ojs.ugal.ro/index.php/mtd/en/article/download/2383/2019/3919; doi:10.2355/isijinternational.52.2042 | EX, steel |
| GP-R23 | Article on chatter in a 2030 mm tandem mill, author not shown in the part read | https://metaltehnomash.com.ua/PDFiles/article_05.pdf | EX, steel |
| GP-A1 | Knauth, Roskowetz (2009), Tension control for ultra-thin aluminium strip, Aluminium World | ABB library, document "Aluminium World 2009_JK.pdf" | EX |
| GP-A2 | Moschini, Sinagra, Gioachin (2019), The engineering design of rolling mill, A&L Alluminio e Leghe | https://www.publiteconline.it/ael/the-engineering-design-of-rolling-mill/ | FT |
| GP-A3 | CN application 201710820816, control system for aluminium foil rolling thickness | https://www.xjishu.com/zhuanli/23/201710820816.html | EX |
| GP-A4 | Integrator slides (2003), drives, gauge control and automation for a 1700 mm foil mill | https://max.book118.com/html/2015/1228/32140633.shtm | VP |
| GP-A5 | Liu, Li, Tong, Mu, Xu (1997), J. Univ. Sci. Technol. Beijing 19 suppl.:52–55 | doi:10.13374/j.issn1001-053x.1997.s1.014 | EX |
| GP-A8 | Matsuoka, Higashi et al. (2017), Aluminum foil, J. JILM 67(12):641 | doi:10.2464/jilm.67.641 | EX |
| GP-D1 | Toyo Aluminium (2013), On the softening quality of aluminium foil, technical report | https://www.toyal.co.jp/assets/rd/tech_report/pdf/haku_material/tr_hkm2013_020-ja.pdf | FT |
| GP-D2 | JP H06-108209 A (1994), Aluminium foil excellent in surface cleanliness and its production | https://patents.google.com/patent/JPH06108209A/en | EX |
| GP-D3 | US 4,325,753 (1982), Process for degrease annealing thin strip and foil | https://patents.google.com/patent/US4325753A/en | EX |
| GP-D4 | US 3,680,804, Foil separator and rewind machine | https://www.freepatentsonline.com/3680804.html | EX |
| GP-D6 | CN114798771B, improving surface cleanliness and wetting of battery foil | https://patents.google.com/patent/CN114798771B/en | EX |
| GP-D7 | CN113385536B, battery foil with a higher surface dyne value | https://patents.google.com/patent/CN113385536B/en | EX |
| GP-D8 | CN108393954A, slitting control method for battery aluminium foil | https://patents.google.com/patent/CN108393954A/en | EX |
| GP-D10 | Qin Xinzhi, Li Zhengdong (2020), Factors affecting the surface wetting tension of lithium battery aluminium foil | https://www.fx361.com/page/2020/1224/13090269.shtml | AB |
| GP-D11 | CN114345937B (air nozzles and shields against oil carry-over); CN114381741B (degreasing agent) | https://patents.google.com/patent/CN114345937B/zh | AB |
| GP-D13 | Li, Rulison, Kiggans, Daniel, Wood (2012), J. Electrochem. Soc. 159:A1152; ECS abstracts 2011 and 2015 | doi:10.1149/2.018208jes; doi:10.1149/ma2011-02/7/405; doi:10.1149/ma2015-01/2/552 | EX; AB |
| GP-D14 | Zhu et al. (2023), Green Chemistry 25:3503 | https://pubs.rsc.org/gc/article/25/9/3503/770163/ | EX |
| GP-D15 | Strohmeier (1989), J. Vac. Sci. Technol. A; (1992), J. Adhes. Sci. Technol. | doi:10.1116/1.576342; doi:10.1163/156856192x01051 | AB |
| GP-D17 | Pinhole detector data sheets (three makers) | https://www.ims-experts.com/en/measuring-system/ccs-pinhole-detection-system-aluminium-cold-rolling-mills/; https://www.struck.de/phd0711.pdf; https://www.arck-sensor.com/our-products/abell/ | VP |
| GP-D18 | Wang Yuhai (2005), Control of aluminium foil surface oil stain and sticking; Li Guangwen (2007), Light Alloy Fabrication Technology | abstracts only | AB |
