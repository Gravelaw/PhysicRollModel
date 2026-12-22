# Other defects of aluminium cold-rolled strip and foil: published causes, nip defects, and what could be built

Read-only research. Nothing in the repository was edited, committed or pushed, and nothing was posted to GitHub. Web queries used generic technical terms only.

**Reading tags.** FT = source read in full. EX = read in part (long extract). AB = abstract only. SN = search snippet. VP = vendor, producer or trade page. CIT = known only through another source. `[computed here]` = my arithmetic on a published formula, not a published number. Earlier project ids (SS-, PK-, WE-, BB-, TM-, PQF-, BT-) are those of `docs/research/band-screening-2026-11/`; they were not searched again unless marked "here".

---

## The findings that matter most

1. **Two public catalogues give definitions plus causes for almost every defect the tool cannot start from.** They are the Chinese national standards GB/T 26492.4-2011 (foil, 40 defects) and GB/T 26492.3-2011 (plate, sheet, strip, 58 defects) [OD-GB4, OD-GB3; full text through third-party OCR copies, figures not seen, translation mine]. With the Aluminum Association's QCA-1 [OD-AA FT] and the European foil rollers' catalogue [OD-EAFA FT] they are enough to write labelled rule rows. None gives numbers or thresholds.
2. **A nip air-film formula is published, in two forms, and it replaces the tool's bracket.** Both give a residual film of about 1 to 4 µm at 5 to 20 m/s, against the 13 to 95 µm of the no-nip foil-bearing bound the tool uses today `[computed here]`. Neither was verified on aluminium foil or with a steel ironing roll. Details in Part B (1).
3. **The tool's ironing-roll "traction coefficient" has a published identity that differs from the app's label.** In the published wound-on-tension rule, `WOT = T_w + μ_k·N/h`, `μ_k` is the kinetic friction between the outer lap and the lap beneath, not between roll and foil. The rule is an upper limit that holds at low nip load only [OD-GOOD01 EX, OD-JOR01 EX, OD-REN13 EX]. The app asks for "Friction between the ironing roll and the foil" (`band_plain.py:1452`).
4. **The ironing roll appears as a named cause of six catalogue defects**: loose coil, staggered laps, telescoping, fine wrinkles, lengthwise bulge and scratches [OD-GB4, OD-GB3]. A producer's report adds local blocking after annealing where the touch roll bears harder [OD-TOY13 VP, FT]. No published source gives an ironing-roll load for a foil mill.
5. **Most "other" defects are rule-only.** Thirteen of the 33 classes sorted in Part C can use what the engine already computes (nine fully, four in part); the other twenty are rules or have too little published.
6. **Battery collector foil is hard, single-sheet and not annealed.** Its published rejects beyond bands are pinholes, slit-edge burr and notches, end-face stagger and tower, wetting tension of the hard foil, thickness, and dust on the coil face [PQF-TZZB1203 FT, earlier note]. The proposal in Part C orders the new kinds that way.

---

## Part A. Defects the tool cannot start from

Columns: what it looks like (published definition); causes with mechanism; what separates the causes; numbers with conditions; where it originates.

### A1. Holes, slivers, inclusions, blisters

| Defect (catalogue names) | Looks like | Published causes and mechanism | Separating evidence | Numbers (conditions) | Origin |
|---|---|---|---|---|---|
| **Pinhole** | "Voids in foil of gauge below 20 µm, round or oval, maximum diameter below 0.2 mm, randomly distributed" [OD-GAG EX]. "Irregular small holes visible against the light" [OD-GB4]. | Stock with internal structure defects; roll roughness too high or roll surface faults; unclean rolling oil; scratched incoming surface; wrong rolling parameters; unclean surroundings [OD-GB4]. By particle type in twin-roll-cast 1200 foil of 7 to 75 µm: TiB2 clusters, silicates (filter earth of the oil filter, dirt), MgO, Al2O3 films, hydrogen, rolled-in aluminium fines and trim burr carried by the oil, roll marks, overload [OD-KD07 EX]. | Particle found at the hole under magnification, and its chemistry. Same position on both sheets of a doubled pair and repeating at a roll circumference means a roll mark, not a particle [OD-KD07]. Count against gauge from one cast; count before and after a filter change [BB note 3.4.2]. | Overload holes are 5 to 20 µm, "few thousands" per m², from small surface cracks; cure is a stronger material or less reduction (1200 foil) [OD-KD07 EX]. 70 → below 18 per 10⁴ m² with two-stage melt filtration at 40 µm [TM-LB15]. 170 → 50 to 60 per m² at 6.5 µm with deep-bed filtration [PK-S16]. Matt-side valleys about 2 µm deep at 6.5 µm foil [OD-MOT02 SN]. | Casting (most), oil house, this pass (overload, roll marks), doubling |
| **Roll hole; perforation** | Roll holes: larger than 0.2 mm "at regular intervals". Perforations: larger than 0.2 mm, random [OD-GAG EX]. "Periodic small holes with rolling traces, some net-like, usually larger than pinholes" [OD-GB4 辊眼]. | Roll holes already on incoming stock; a foreign body bruised the roll during rolling [OD-GB4]. Hole (孔洞): damaged roll, a rolled-in object that fell out, inclusions, gas channels or deep scratches in the stock, uneven deformation from too much reduction [OD-GB4]. | Repeat length against roll circumference; gone after a work-roll change. | None published. | This pass; earlier pass |
| **Tear grown from a hole; longitudinal split** (开缝) | Foil splits lengthwise on its own after rolling [OD-GB4]. | Back tension too low; poor incoming shape; poor roll-profile control; gas channel in the stock; fold at entry or folded incoming strip [OD-GB4]. | Where the split starts: at a fold, a gas channel (a crushed stripe of some width along rolling [OD-GB4 气道]) or a loose lane. | Fracture of annealed 6 to 9 µm foil: a flaw of millimetres, not a pinhole, runs at mill tensions [WE-KAO, earlier note]. | This pass; stock |
| **Sliver** | "Thin fragment of aluminum which is part of the material but only partially attached" [OD-AA]. | Surface damage or residual liquation that is rolled later [OD-AA]. Peeling (起皮): uneven or badly scalped ingot surface, long preheat with heavy oxidation [OD-GB3]. | Runs along rolling; lifts with a fingernail; follows the mother coil. | None. | Ingot, scalping, hot mill |
| **Inclusion; rolled-in dirt; rolled-in metal** | Stringer: "short narrow streak parallel to the direction of rolling" that can open as a pinhole in forming [OD-AA]. Rolled-in dirt: point or strip-shaped yellow-black marks; rolled-in metal: chips pressed in, a pit remains when scraped off [OD-GB4]. | Dirt: unclean equipment or surroundings, unclean oil, foreign matter in the stock, oil sludge left in scratches, matter dropping on the strip [OD-GB4, OD-GB3]. Metal: older YS/T text names edge-crack chips, trim burr dropping on the strip, and aluminium picked up on the roll and pressed back [OD-YS SN]. | Dirt is shallow and removable by etching [OD-AA "streak, dirt"]. Metal leaves a pit. Position under an overhead source; after a trim-knife problem. | Angular oxides 10 to 20 µm; TiB2 always in clusters (spent-filter survey, twin-roll casting) [OD-BIR10 AB]. | Casting; mill housekeeping; trimming |
| **Blister** | Foil: "irregular round or strip-shaped hollow bumps, smooth edges, not symmetric on the two faces, no pattern" [OD-GB4]. Strip: core blister from gas in the metal [OD-AA]. | Foil: anneal too hot or too long, poor shape, much residual oil, low porosity of the coil (tight wind) [OD-GB4]. Producer view: a temperature difference through the coil radius makes laps expand and contract across the width, loosely wound laps slip locally, the slipped place is the blister [OD-TOY13]. Strip: hydrogen, uneven or dirty ingot surface, too hot [OD-GB3, OD-AA]. "Expansion dent": vapour expanding in a cold-rolled coil during thermal treatment [OD-AA]. | Only after annealing and worse in large coils, outer to middle laps: anneal blister [OD-TOY13]. Present before annealing or on both faces through the gauge: gas porosity [OD-GB3 贯穿气孔]. | Hydrogen bubbles shown on annealed 260 µm foil stock [OD-KD07, figure caption]. No rates. | Anneal; casting |

Note. No source relates pinhole count to mill settings. That finding of the earlier notes stands [what-else note 3; beyond-band 3.4.2].

### A2. Edges

| Defect | Looks like | Causes | Separating evidence | Numbers | Origin |
|---|---|---|---|---|---|
| **Edge crack** (broken edge) | "Edge containing crack, split, and/or tear ... inability to deform without fracturing" [OD-AA]. Foil: edge split lengthwise, notches when severe [OD-GB4]. | Foil: roll-profile control puts tension on the edge; incomplete intermediate anneal; cracked edge not trimmed off; pass reduction too high; dull or badly set trim knife [OD-GB4]. Strip adds cold ingot, skewed feed into the shear, incomplete side cladding, wrong coiling tension [OD-GB3]. | One edge or both; cumulative reduction since the last trim or anneal; crack pitch against trim-knife circumference; tight edge in the flatness reading. | 5052: three passes to 60 % gave the shortest cracks, 1.3 mm [BB-WEN19 AB]. 4004: cracks easy above 50 % cumulative reduction [WE-ZHA14 AB]. No constant for foil alloys [BB 3.4.3]. | Stock; trimming; this pass |
| **Burr; slitter hair** | "Thin ridge of roughness left by a cutting operation" [OD-AA]. Hair: "minute hair-like slivers along edge(s)" [OD-AA]. | Dull knife, poor knife lubrication, wrong clearance or overlap [OD-GB4, OD-GB3]. | Which face carries the burr tells which knife [WE-LU07 EX here]. Burr against clearance. | 1050-H18, 0.28 mm: burr 0.01 to 0.02 mm below 0.076 mm clearance, rising abruptly above a critical clearance of about 0.06 mm; 5182-H19, 0.20 mm: about 0.05 mm (laboratory slitter, 35 ft/min) [WE-LU07 EX here]. A critical clearance exists; too much overlap also raises burr [OD-MA06 AB]. Battery foil classes 150 / 100 / 50 µm [BF-S1 in the earlier note]. No burr data below 0.2 mm gauge found. | Trimming, slitting, separating |
| **Belled edge; raised edge** (翘边) | "Excessive buildup of material on edge(s) during a rewinding operation" [OD-AA]. Foil: coil edge turned up, felt by hand [OD-GB4]. | Edge burr, turned edge, "dog bone" profile [OD-AA]. Foil: pass reduction too high, uneven oil distribution, knife setting, poor shape [OD-GB4]. | Coil diameter at the edge against the middle; burr height; thickness profile at the edge. | None. | Slitting; profile from this pass |
| **Edge wave at the customer** | Undulations along the edge [OD-AA "buckle, edge"]. | Mismatch of entering profile and roll gap [OD-AA "buckle"]. Unbalanced roll force, wrong reduction split, wrong roll shape, abnormal spray [OD-GB4 板型不良]. A wave that opens after slitting causes camber [OD-GB3]. | In the mill under tension or only after release; one side or both. | Battery foil: edge, centre and quarter waves "not permitted" [BF-S1]. | This pass (already modelled); released at slitting |
| **End-face pattern** (端面花纹) | Radial pattern on the coil end near the core; slight edge wave on unwinding [OD-GB4]. | Knife groove or knife setting; wavy shape at the slit [OD-GB4]. | At the slit position only. | None. | Slitting |
| **Knife mark; mike mark** | Continuous scratch near a slit edge; narrow line on both faces near the edge from a contact micrometer [OD-AA]. | Strip touching the knife; the gauge head. | Fixed distance from the edge. | None. | Slitting; measuring |

### A3. Wrinkles and creases not in "tension troughs or creases"

| Defect | Looks like | Causes | Separating evidence | Numbers | Origin |
|---|---|---|---|---|---|
| **Rolled-over wrinkle, bite wrinkle** (压折) | "A wrinkle that was rolled over, at an angle to the rolling direction, bright pattern at the fold" [OD-GB4, OD-GB3]. | Foil: back tension too low; poor roll-profile control and uneven thickness; strip fed off line [OD-GB4]. Strip: uneven thickness and poor shape in cold rolling, skewed feed [OD-GB3]. | Angle to rolling; bright ironed line; entry tension at the time (tail of the coil); incoming loose lane. | One plant: below about 4 500 kN the doubled pack creased [PK-S16]. Foil wrinkled in a span only at about 15 times the misalignment the span theory predicts [SS-S55]. No onset rule for a fold entering the roll gap. | This pass, entry side |
| **Print of a wrinkle or break on the roll** (压花) | Colour difference printed periodically after a wrinkle or strip break marked the roll [OD-GB3]. | The fold or break changes the roll coating locally. | Starts at a known event; repeats at the work-roll circumference; gone after roll change. | None. | This pass |
| **Fine wrinkles** (皱纹) | Small smooth grooves, lengthwise or oblique, one or several [OD-GB4]. | Reduction too high or winding tension too low; poor roll-profile control or roll force too low; uneven stock gauge, poor shape, ridges; reel shaft or sleeve not round; **ironing-roll pressure badly controlled** [OD-GB4]. | Changes with ironing-roll pressure; changes with winding tension; follows a ridge. | None. | This pass, winding |
| **Wrinkling that will not flatten** (起皱) | Lengthwise or transverse folds on the coil surface [OD-GB4]. | Poor or folded incoming strip; roll-profile control; rolling and slitting parameters; mill roll-stack accuracy; sleeve or core accuracy [OD-GB4]. | Same place every coil points to the machine; follows the mother coil points to stock. | None. | Winding, slitting |
| **Grooves, rope pattern** | "Sharp deviation from flatness ... deformation in rolling direction"; below 10 µm a rope-like pattern seen on the reel only [OD-EAFA]. | Unfavourable flatness profile, deviating roll line, material movement in annealing, slitter setting [OD-EAFA]. | Seen on the reel only; re-forms at the same lateral places on rewinding [SS-S53]. | None. | Winding, anneal, slitting |
| **Heat wrinkles** (熱ジワ) | Lengthwise wrinkles around the outside of an annealed coil [OD-TOY13]. | The outer laps are chilled in furnace cooling or just after discharge and shrink across the width. Worse with a hotter discharge, a cold hall in winter and a hard-wound coil [OD-TOY13]. | Outer laps only; after anneal only; season. | None. | Anneal |
| **Lengthwise bulge** (起鼓) | Strip-shaped raised band along the coil, felt by hand; sometimes gone after the outer laps are removed, sometimes through the whole coil [OD-GB4]. | Poor shape control; a bright line on the surface; cooling too fast after annealing; **uneven ironing-roll surface** [OD-GB4]. | Depth into the coil; position against a mark on the ironing roll. | None. | Winding, anneal |
| **Arbor mark, transverse wave near the core** (起棱) | Waves or ridges across the foil [OD-GB4]. Arbor buckle: repeating bends across the strip, fading away from the core [OD-AA]. | Winding tension loose then tight; inaccurate sleeve or core, bad first laps; unequal coil diameters on one slitter shaft [OD-GB4]. Plastic bending over the head-end step on the mandrel [OD-AA]. | Pitch equals the coil circumference and fades with distance from the core. | None. | Winding |
| **Crease, pinch mark** | "Sharp deviation from flat ... transferred from processing equipment subsequent to the roll bite. If longitudinal: idler rolls, leveler rolls, segmented rolls, slitter spacers. If transverse: mandrels, coil ends, racks" [OD-AA]. | See Part B (1). | Direction, then the roll or support that matches the position or pitch. | None. | After the gap |

### A4. Scratches, marks, roll coating, smudge, streaks of metallurgical origin

| Defect | Looks like | Causes | Separating evidence | Numbers | Origin |
|---|---|---|---|---|---|
| **Scratch (drag, machine)** | Single straight groove along rolling [OD-AA, OD-GB4]. | Sharp point on a roll or guide, or hard matter stuck on it; guides of doubler or slitter; packing [OD-GB4]. Strip: ironing roll or guide plate with a sharp projection [OD-GB3]. | Continuous at one cross-width place: a fixed part. Repeating: a turning roll. | None. | Any line |
| **Tension scratch, slippage scratch, cinching** | "Short longitudinal indentation parallel to the rolling direction ... relative movement between adjacent wraps of a coil during unwinding or rewinding" [OD-AA]. | Lap-on-lap slip: loose coil, wrong tension, speed change. | Short dashes, mirror image on the facing lap, worse near where laps slid. | Slip criterion in Part B (1). | Winding, unwinding |
| **Rub mark, friction marks** | "A large number of very fine scratches" [OD-AA]. Foil: random shallow damage, mostly near the core [OD-EAFA]. Bundles of marks [OD-GB4]. | Laps moving in annealing, back-winding or separating with irregular tension; micro-sliding under pressure from too little rewind tension; expansion and contraction in annealing [OD-EAFA]. Loose stock coil; wrong rolling tension so laps shift on unwinding [OD-GB4]. | Near the core; after anneal; on facing laps. | None. | Anneal, winding |
| **Oscillation scratch; traffic mark** | Oscillation: at an angle to rolling, from coil weave [OD-AA]. Traffic: dark abraded oxide, mirror image on the facing surface [OD-AA, OD-GB3]. | Lateral lap movement in winding; fretting in transit. | Angle; dark colour; transport history. | None. | Winding; transport |
| **Rolled-in scratch** | "Greyish white ladder" inside a lengthwise groove [OD-AA]. | A scratch from an earlier step rolled over. | Ladder pattern shows it predates the pass. In a doubled pass a scratch on one sheet prints through to the other [OD-KD07, figure caption]. | None. | Earlier step |
| **Dent, repeating dent, roll mark, roll bruise** | Dent: sharp impression; repeating when a particle sticks to a roll [OD-AA]. Roll mark: small repeating raised or depressed area [OD-AA]. Impression (印痕): single or periodic [OD-GB4]. | Faulty or dirty work roll **or guide roll**; dirty or bumpy sleeve or core; matter stuck to the foil at winding [OD-GB4]. | Repeat distance "is a function of the offending roll diameter" [OD-AA]. | None. | This pass; rolls outside the gap |
| **Roll pick-up, roll coating streak, two-tone** | Pick-up: "small particle of aluminum and aluminum oxide generated in the roll bite which subsequently transfers to the rolled product", even or in streaks [OD-AA]. Coating streak: banded, from "non-uniform adherence of roll coating" [OD-AA]. Two-tone: sharp colour edge after narrow then wide strip [OD-AA]. Pick-up (粘铝): rough, dull surface with adhering powder [OD-GB3]. | Ingot too hot in hot rolling; too much reduction at high speed; poor lubricant [OD-GB3]. A coating streak attaching or detaching makes a defect for several hundred roll turns (hot rolling, laboratory) [OD-DAV78 AB]. The backup roll takes part: with grooved backup rolls the reachable reduction fell by about 10 points and debris fell (5182, 1050, laboratory) [OD-SUG19 AB]. | Gone after roll change; follows earlier strip edges (already a tool question). | Debris rises with reduction; at light reduction it splits evenly between sheet and roll, at heavy reduction most stays on the roll (laboratory) [OD-REI96 AB]. Steel, pilot mill: wear particles 9 times higher from 5 to 35 % reduction with rough rolls, 3 times with smooth; 99 % of particles below 5 µm; speed no effect in the boundary regime [OD-MEK20 EX; steel, mechanism carries over, numbers do not]. | This pass |
| **Smudge, black streak, black spots, dirty surface** | Smudge: "dark film of debris ... deposited on the sheet during rolling" [OD-AA]. Black streak along rolling (黑条) [OD-GB3]. Black spots: abraded aluminium and oxide transferred to the surface [OD-EAFA]. | Poor or dirty lubrication, scratched surface, dirty guides, segregation on cast strip or poor scalping, inclusions, oxide powder from breakdown rolling pressed in [OD-GB3]. | Wipes off (smudge) or not (rolled in); oil cleanliness; wiper state. | Aluminium fines fell once the oil-film strength exceeded 290 N (one plant, foil stock) [OD-GAO12 AB; test method not seen]. | This pass; oil house |
| **Bright line** (亮线); **rolling stripe; burnish streak** | Continuous bright stripe along rolling [OD-GB4]. Rolling stripes: on the gloss side only, constant along rolling [OD-EAFA]. Burnish streak: "bright region ... excessive roll surface wear" [OD-AA]. | Bright line on the stock; roll wiper not running true and scratching the roll; foreign body scratching the roll [OD-GB4]. Local roll wear; roll damaged by foreign material in the stock [OD-EAFA]. Uneven wiping on the upper backup roll, passed to the work roll [OD-AA "streak, roll"]. | Roll change; wiper cleaning (both already tool questions). | None. | This pass (covered by "Band on the work-roll surface") |
| **Structural streak; white streak; light-dark stripes; matt-side streak** | Structural: non-uniform appearance after etching or anodising from "heterogeneities ... remaining from the casting, thermal and/or hot rolling stages" [OD-AA]. White streak (白条): white stripes along rolling, usually on the face that was the bottom of the cast strip, mostly centre and quarter positions, stronger as the foil gets thinner [OD-GB4]. | White streak: Ti/B segregation and settling in the cast strip; slower cooling at centre and quarters; uneven caster-roll cooling [OD-GB4]. Light-dark stripes: poor ingot surface, coarse grain or segregation bands, bright band on the roll, narrow then wide [OD-GB3]. Grain-refiner agglomerates cause streaks [OD-KD05 AB]. Centre and surface segregation bands of twin-roll-cast 1235 give uneven Al-Fe(-Si) particles and matt defects; hot-rolled stock does not show them [OD-ZHU11 AB]. | Follows the mother coil and the cast face; unchanged by roll change; stronger at thinner gauge; visible after etching. | None. | Casting |
| **Diffusion streak; mottling; orange peel** | Clad products only; pressure mottling on coated sheet; coarse grain [OD-AA]. | Outside a foil mill's pass. | — | — | Heat treatment |

### A5. Thickness variation as a symptom

| Pattern | Published causes | Separating evidence | Numbers | Origin |
|---|---|---|---|---|
| **Periodic, at a roll circumference** | Backup-roll or work-roll eccentricity from grinding and assembly; also thermally induced at roll changes and stops [OD-ABB VP]. | The period follows roll speed; spectrum of the gauge trace against roll circumferences [OD-INN VP]. | None for foil. | This pass |
| **Periodic, at the coil rotation** | A hard or soft region on the coil circumference from uneven cooling; coil bump or eccentric coil acting through tension [OD-ABB VP]. | "The frequency increases steadily even at constant rolling speed" as the unwind coil shrinks [OD-ABB VP]. | Hardness variation of 2 % in thin strip has "a large impact" [OD-ABB VP, no figure]. | Earlier step; reels |
| **Head and tail** | Friction changes with speed at threading and run-out [OD-ZHF16 EX]. | Off-gauge only in ramps. | "Thickness increasing by as much as 50 per cent as the mill slows" (aluminium two-stand mill, general statement) [OD-ZHF16 EX]. | This pass |
| **Drift along the coil** | Roll thermal growth and wear, backup-roll bearing float with speed, load-cell drift [OD-ZHF16 EX]. | Slow, one direction, follows mill temperature. | None. | This pass |
| **Incoming pattern** | "Some pattern of thickness variations characteristic of the hot mill" [OD-ZHF16 EX]. | Entry gauge trace shows it; period stretches by the reduction. | None. | Earlier step |
| **Across the width** | Profile is set in the hot mill; the edge reading varies by a different amount than the centre line [OD-INN VP]. | Edge against centre-line gauge. | None. | Hot mill, this pass |
| **Step with a transverse wave** (横波, roll skid mark) | Mill stopped in the pass or screw-down moved fast [OD-GB3]. A full-width line repeating at the work-roll circumference, from a speed difference between work and backup roll at sudden stops [OD-AA]. | Coincides with a stop; repeats at the work-roll circumference. | None. | This pass |
| **Fine regular transverse lines, no relief** (横纹) | Transverse lines on the stock; too much pass reduction; wrong roll roughness; wrong oil properties [OD-GB4]. | Not felt, no gauge signal; local or all over. | None. | This pass |

### A6. Camber, tracking and the coil

| Defect | Looks like | Causes | Separating evidence | Numbers | Origin |
|---|---|---|---|---|---|
| **Camber (lateral bow)** | "Deviation from straight of a longitudinal edge. Usually caused by greater reduction of one edge than the other" [OD-AA]. | Unequal screw-down at the two ends; skewed feed; stock thicker on one side; poor roll preheat or coolant flow control; lubricant too rich so the strip skids; a wave that opens after slitting [OD-GB3]. | Direction constant along the coil (wedge, tilt) or changing (snaking); appears only after slitting. | None found for foil. | This pass; slitting |
| **Snaking; oscillation, staggered laps** (错层) | Snaking: reversing lateral bows [OD-AA]. Oscillation: uneven wrap, lateral travel in winding [OD-AA]. | Roll misalignment before the rewind and low rewind tension [OD-AA]. Poor incoming shape, wrong winding tension, **badly adjusted ironing roll**, centring system fault, speed too high [OD-GB4]. Strip adds uneven reduction, sleeve movement, roll parallelism [OD-GB3]. | Regular period or random; follows speed; follows shape. | Battery foil: stagger at most 1 mm [PQF-TZZB1203]. | Winding |
| **Telescoping (tower)** | "Lateral stacking, primarily in one direction" [OD-AA]. | Roll misalignment before the rewind [OD-AA]. Poor shape, centring fault, **ironing-roll system in poor state or badly adjusted**, wrong tension [OD-GB4]. Head end not stuck down [OD-GB3]. Web handling: (I) torque makes laps slip along the strip first, which frees them sideways; test by striking a radial line on the coil end mid-wind and looking afterwards; (II) pure sideways slip on a lubricated layer [OD-ROI19 EX]. Air trapped under the laps [OD-EP481 EX]. | The radial-line test. End-face shape "curve, straight, curve". Outer laps still line up with the core for type I [OD-ROI19]. Dishing differs: the outer lap stays on the guide point and the laps shift after being wound in [OD-GOOD05 EX]. | Centre winding "becomes impossible" below a lap friction coefficient of 0.159, and air can lower the effective friction below it [OD-GOOD05 EX; statement read, derivation not]. Battery foil: tower at most 2 mm [PQF-TZZB1203]. | Winding |
| **Loose or soft coil** | "Small void between adjacent wraps" from low tension [OD-AA]. Laps shift when the coil is stood on end; dents under a finger [OD-GB4]. | Tension too low or uneven at slitting; speed too high; **ironing-roll pressure too low** [OD-GB4]. Strip: tension uneven or low; pressure-roll force too low at unwinding; loose strapping [OD-GB3]. | Changes with ironing-roll load and speed (air). | Web-handling column: "excessive wound-in air may form soft roll defects" [OD-WALK VP]. | Winding |
| **Collapse; coil sag** | "Out-of-round condition of coil" [OD-AA]. Core badly deformed [OD-GB3]. Sag (巻ダレ): a round coil annealed hanging turns oval [OD-TOY13]. | Wrong coiling tension, outside force, weak core, coreless coil after anneal [OD-GB3]. Sag at low coil density [OD-TOY13]. For metal coils core crush is usually a **loose-coil** defect: outside loads pass through to the core, and tight winding protects it [OD-ROI19 EX]. | During winding (tight wind on a weak core) or in handling and anneal (loose wind). | None for aluminium foil. | Winding, handling, anneal |
| **Starring, spoking, buckled inner laps; arrowhead, swallow's nest** (箭头, 燕窝) | Star: inner laps buckled [OD-ROI19]. Arrowhead: a bulge on the coil end over a number of laps at one place, fading inward or outward [OD-GB4]. Swallow's nest: local V on the coil end, during coiling, after unloading or after standing [OD-GB3]. | Tension low first then high; inaccurate sleeve or core; wrong tension after a strip break [OD-GB4]. Expanding ring or first laps not round; poor core [OD-GB3]. Web handling: too little taper, a winder stop, unsupported laps from offset or a narrow core, air escaping at the edges, thickness profile, rough handling [OD-ROI19 EX]. Buckling of laps in hoop compression, often after a disturbance [OD-GOOD05 EX]. | Where in the radius; whether it followed a stop or break; whether it appeared later. | None. "Spoking" as a separate published term for aluminium coils: not found. | Winding, storage |
| **Poor tracking** | No catalogue entry of its own; appears under oscillation and telescoping. | As above. | — | — | Winding |

### A7. After annealing, storage, wettability, and the matt side

| Defect | Looks like | Causes | Separating evidence | Numbers (conditions) | Origin |
|---|---|---|---|---|---|
| **Sticking, blocking** (粘连) | "Adherence of contacting foil surfaces in a coil sufficient to interfere with ... unwinding" [OD-GAG]. Single laps hard to open, plate-like [OD-GB4]. | Oil properties; slitting tension too high; wrong anneal [OD-GB4]. Oxide films of adjacent laps join [OD-TOY13]: too hot or too long; coil wound too hard by excess **touch-roll pressure** or tension; **heavier touch-roll contact in places gives locally higher coil density and local blocking**; oil with much additive burnt on [OD-TOY13 VP]. Oxide of adjacent laps interlinks "especially close to the edges" when annealed as dry as possible [SS-S74 EX here]. | Edges against centre; a lane across the width matching the ironing-roll contact; hard-wound coils. | 5 µm pure aluminium, laboratory coils of 35 mm width: sticking force 0.10 g/mm after 40 h at 215 °C, 0.15 after 6 h at 300 °C, 0.35 after 2 h at 400 °C; "increases strongly with increasing annealing temperature" above 250 °C [SS-S74 patent, EX here]. | Anneal, winding tightness |
| **Sticky oil** (粘油) | Oil oxidised and polymerised to a viscous residue [OD-GB4]. | Wrong anneal; oil properties; high-viscosity oil dripped on the foil [OD-GB4]. | Localised under a drip; whole coil if the oil cut is heavy. | Additive butyl palmitate/stearate boils at 343 °C and "is very difficult to remove completely" at 260 to 300 °C; up to 330 °C it degrades to polymers [OD-US830 EX]. | Anneal, oil |
| **Oil stain (brown stain, bloom); incomplete degreasing** | "Dark brown to white ... incomplete evaporation and/or oxidation of lubricants" [OD-AA]. "Brown stains usually on the edge of the foil" [OD-EAFA]. Degreasing: fails the water-brush class [OD-GB4]. | Oil properties; poor blow-off leaving too much oil; machine oil drips; **slitting tension too high, coil too tight** [OD-GB4]. Degreasing: too much oil, coil porosity too low, oil properties, anneal [OD-GB4]. Oil leaves through the gaps between laps, so a smoother foil and a denser coil keep more; not enough heat [OD-TOY13]. The oil first evaporates, then oxidises; the oxidation makes the stain [OD-ZHJ08 AB]. | Pattern across the width (edges or centre); under a drip source; coil density. | About 10 mg/m² of oil before, about 1 mg/m² as carbon after; slightly more in the centre, so wettability is lower there ("non-wettable width") [SS-S74 EX here]. Classes A to D at 72, 47, 38.5, 33 mN/m [SS-S74]. Chains above 14 carbons "tend to give rise to brown stains" [OD-US830 EX]. Critical gum 0.4 to 0.7 % [WE-OGU87]. | Anneal; oil; winding |
| **Residual oil, low wetting on hard foil** (battery) | Wetting tension below the limit; oil soil (油污) [OD-GB4]. | Rolling parameters; roll wiper fault; drips from the gauge head or the mill; dirty oil [OD-GB4]. | Position under a drip; wiper state; speed and force of the last pass [PQF-PTP10 VP, earlier note]. | At least 30 mN/m below 12 µm, 32 from 12 µm [PQF-TZZB1203]. | This pass |
| **Water stain, corrosion** | "Superficial oxidation ... with a water film in the absence of circulating air, held between ... wraps"; iridescent to white, grey or black [OD-AA]. White stains [OD-EAFA]. | Damp storage or transport, rain; water or alkalinity in the oil; drips from the gauge-head cooling; wet compressed air [OD-GB4]. | Position (under the gauge head; coil ends; whole laps after transport). | None read. Not searched beyond the catalogues. | Storage; mill |
| **Heat-treat stain** | "Discoloration due to non-uniform oxidation" [OD-AA]. | Thermal treatment. | — | Discolouration above about 400 °C [SS-S74 patent]. | Anneal |
| **Matt side: bright spots (broken matt)** | "Bright spots on matt side of mechanical origin, only visible in double foil at last pass" [OD-EAFA]. | "Too much deformation strength applied; too high rolling speed" [OD-EAFA]. Uneven roughness, roll marks or transverse waves on the foil before doubling; uneven roll roughness; wrong doubling oil; the two sheets differ too much in gauge [OD-GB4]. Local abnormal friction between the two matt faces [OD-LU00 AB]. | Same place on both sheets; changes with doubling oil; changes with speed. | None. | Doubling pass |
| **Matt side: colour or gloss difference** | "Usually two different kinds of glosses on the matt side only", long in rolling direction [OD-EAFA]. | "Instability of separating oil application" [OD-EAFA]. No or uneven doubling oil; when severe the sheets cannot be separated [OD-GB4]. | Follows the oil applicator pattern. | None. | Doubling pass |
| **Matt side: streaks** (暗面条纹) | Light and dark stripes along rolling on the matt side [OD-GB4]. | Stock grain not refined enough; wrong intermediate anneal; wrong composition [OD-GB4]. | Follows the mother coil, not the rolls. | Matt roughness rises exponentially with strain, whatever sets the strain; rolling speed and rolling-oil viscosity have no direct effect; a thinner separating oil lowers it; fine round grain helps [OD-SCHE04 EX]. Matt Rz 1 095 nm against 61 nm on the bright side in one study; pinhole count falls exponentially with matt roughness [OD-NIE21 EX, citing others]. Roughness falls as friction between the sheets rises, levelling off above 0.1 (finite elements) [OD-NIE21, BB-UTS05]. | Stock; doubling |
| **Matt-side mottling, flecking** | Not catalogue terms. The nearest are "broken matt" and "gloss difference" above. | — | — | Nothing under these names was found. | — |

---

## Part B. Nip defects

### B (1). Rolls outside the roll gap that press on the strip or the coil

**What the catalogues attribute to these rolls.**

| Symptom | Roll | Published cause | Separating check | Source |
|---|---|---|---|---|
| Single or periodic impression, dent | Guide roll, sleeve, core | Faulty surface or matter stuck on it | Repeat equals that roll's circumference | OD-GB4 印痕; OD-AA dent |
| Lengthwise crease, pinch mark | Idler, leveller, segmented roll, slitter spacer | Transferred after the roll gap | Cross-width position matches the roll or segment | OD-AA crease |
| Transverse crease | Mandrel, coil end, rack | Bending over a step | Pitch equals the coil circumference, fades from the core | OD-AA crease, arbor buckle |
| Scratch | Ironing roll, guide plate | Sharp projection or stuck debris | Fixed cross-width place | OD-GB3 划伤 |
| Fine wrinkles | Ironing roll | Pressure badly controlled | Changes with ironing-roll pressure | OD-GB4 皱纹 |
| Lengthwise bulge on the coil | Ironing roll | Uneven roll surface | Position matches the roll | OD-GB4 起鼓 |
| Loose coil | Ironing roll | Pressure too low | Changes with load and speed | OD-GB4 松卷 |
| Staggered laps, tower | Ironing roll | Badly adjusted or in poor state | Changes with ironing-roll set-up | OD-GB4 错层, 塔形 |
| Local blocking after anneal | Touch roll | Heavier contact gives locally denser coil | Lane across the width | OD-TOY13 |
| Oil stain, sticking | Ironing roll at separating | Pressure and rewind tension named as controls | — | OD-WANG05 AB |

**Mechanisms published for the ironing roll on foil.**

- Purpose: expel air; trapped air causes "coil weave, telescoping, low density coils, breaks and transverse waves" [OD-EP481 EX] and flatness loss and lower coil weight [OD-US005 EX].
- Position: pressed on the coil slightly downstream of the point where the strip meets the coil. On a known winder that angle grows from 1.6° at 665 mm coil diameter to 7.6° at about 2 000 mm, and more air is wound in as it grows [OD-US005 EX]. Conventional arrangements are "relatively ineffective in preventing air entrainment in the winding of thin metal foils" because of that displacement [OD-US404 EX].
- Dynamics: an eccentric reel makes the roll bounce once per turn; at some speeds this behaves as a resonance and telescopes the reel. A wobble of the roll ends gives rapid telescoping. On braking, the roll's momentum overruns the reel and loosens the outer laps, causing wrinkling [OD-US448 EX]. At 800 m/min a foil mill's ironing roll "often creates telescope, dish, wrinkle and break" [OD-ZHJY05 AB].
- One finite-element study of winding 4N6 foil with an ironing roll (1 050 mm wide; gauge and speed not stated; no air in the model; agreement with the plant is claimed qualitatively only). More ironing force reduces edge wrinkling up to about 4.3 N/mm, beyond which the gain is small and the break risk rises. Less friction between roll and foil reduces it. A roll crown matching the coil crown (2 mm in the model) gave the least wrinkling, and a larger crown made it much worse [OD-ZUO24 EX; units in the paper are inconsistent between text and tables].
- Ballooning: when the web meets the wound roll before the nip, a bubble can form just ahead of the nip and vent sideways. It "is typically unstable and may intermittently be drawn into the nip causing web creases" [OD-GOOD05 EX]. Computation finds a critical nip force above which the balloon forms, none at a small incoming wrap angle, and a height that depends on wrap angle, tension and speed [OD-LEE01 FT]. No closed form for the critical force is printed.

**Nip air film: the formulas.**

*(a) Rigid rolls, compressible air.* Printed as equation 10 of [OD-LEE01 FT] and attributed there to Chang, Chambers and Shelton (1994). I saw the formula in OD-LEE01; the 1994 original was not found.

`h_c / R = 2.4·μ·u / F + 2.408·(μ·u / (p_a·R))^(2/3) − 1.8×10⁻⁶`, with `R = 2·R_e = 2·R1·R2 / (R1 + R2)`

- `h_c`: air passing the nip on one side of the web, as a film height [m]. `R1`, `R2`: radii of wound roll and nip roll [m]. `μ`: air viscosity [Pa s]. `u`: surface speed [m/s]. `F`: nip force per width [N/m]. `p_a`: atmospheric pressure [Pa].
- Stated basis: no elastic deformation, no roughness contact, no side leakage. The cases computed in the paper: radii 0.051 to 0.203 m, speed 7.6 to 12.7 m/s, web tension 263 to 438 N/m, nip force up to 370 N/m. The paper says the equation "appears to underpredict" at low nip force and agrees better at higher force. Its conclusions include "a nip roller with a smaller radius is more effective" and "the effect of web tension ... is not significant".
- The first term falls with nip force; the second does not. So at high nip force a residual remains that depends on speed and radius only.

*(b) Elastic rolls.* Chang, Chambers and Shelton (1996) [OD-CCS96 AB], formulas as printed in equations 10 to 17 of [OD-TG97], which I read as page images.

- For combined modulus `E*` from 4.8 to 34.47 MPa: `h_o = r_e·8.5·U'^0.72·W'^−0.5·G^−0.48` (film in the nip centre) and `h_c = r_e·12.5·U'^0.71·W'^−0.2·G^−0.23` (after expansion to atmospheric pressure).
- For `E*` from 0.69 to 4.8 MPa: `h_o = r_e·4.8·U'^0.66·W'^−0.35·G^−0.47` and `h_c = r_e·7.4·U'^0.66·W'^−0.21·G^−0.33`.
- `U' = η·V / (P_atm·r_e)`, `W' = F / (P_atm·r_e)`, `G = E* / P_atm`, `1/r_e = 1/s + 1/r_nip`, `E* = 1 / ((1−ν_r²)/E_r + (1−ν_nip²)/E_nip)`. `V` is the mean surface speed, `F` nip load per width, `E_r` the radial modulus of the wound roll.
- Stated fit range: `U'` from 5.9×10⁻⁹ to 7.36×10⁻⁸, `W'` from 3.0×10⁻³ to 1.42×10⁻¹.
- Verification: polyester film rolls with wax-sealed edges unwound under water; "very good agreement" at 876 and 1 401 N/m, less at 525 N/m (attributed to stiction of the loading piston) [OD-TG97]. The review adds that the equations "do not account for the presence of the outer layer of web" [OD-GOOD05 EX].
- Two older forms, for comparison. Rigid hydrodynamic: `h ≈ 4·η·V·r_e / L` [OD-TG97 eq. 3, after Bertram and Eshel]; it gave 13 to 211 nm for 12.2 µm polyester at 150 to 600 m/min and 100 to 400 N/m, less than measured [OD-GC95 EX]. Hamrock and Dowson's soft-contact fit: `h = r_e·7.32·U^0.64·W^−0.22` [OD-TG97 eq. 4, seen]; it gave 380 to 1 200 nm, more than measured, being used outside its fit range [OD-GC95 EX]. Unsealed rolls of that film held air between the two, a few tenths of a micrometre.

**What these give for a foil coil** `[computed here]`, air viscosity 1.8×10⁻⁵ Pa s, nip roll radius 0.1 m:

| Coil radius | Speed | No nip (foil-bearing bound at 720 N/m, the tool's estimate) | Rigid nip, 200 N/m | Rigid nip, 500 N/m | Rigid nip, 2 000 N/m |
|---|---|---|---|---|---|
| 0.15 m | 5 m/s | 12.6 µm | 1.01 µm | 0.93 µm | 0.89 µm |
| 0.15 m | 20 m/s | 31.8 µm | 3.07 µm | 2.76 µm | 2.60 µm |
| 0.30 m | 10 m/s | 40.1 µm | 1.93 µm | 1.74 µm | 1.64 µm |
| 0.45 m | 20 m/s | 95.5 µm | 3.48 µm | 3.05 µm | 2.84 µm |

Elastic form at coil radius 0.30 m and 10 m/s: `h_c` is 4.1, 3.4, 2.9 µm at `E*` = 2 MPa and 2.2, 1.9, 1.6 µm at 20 MPa, for 200, 500 and 1 000 N/m.

Limits of this use, stated plainly:

- With a steel ironing roll, `E*` is about the foil stack's own radial modulus. By the tool's one published stack law that is 38 to 115 MPa between 0 and 1 MPa of pressure `[computed here]`, above the 34.47 MPa top of the elastic fit. The rigid form is then the natural one. A rubber-covered roll of 3 to 10 MPa puts `E*` at 3.7 to 10.3 MPa, inside the fit `[computed here]`.
- The speed range of the elastic fit ends near 31 m/s and its load range near 1 080 N/m at these radii `[computed here]`.
- Both are smooth-surface, no-leakage values. The speeds and nip forces above 370 N/m lie outside the cases computed in OD-LEE01.
- Published statements disagree on whether a nip placed after the tangent point excludes air: "the effectiveness of the nip roller ... can be lost" [OD-GOOD05] against "when the nip force is large, the amounts ... on the two sides of the web tend to approach the same curve" [OD-LEE01].
- A squeeze-film decay relation for the air after winding is printed in OD-TG97 (their equation 21; example 8.5 µm falling to 7.6 µm in 2.4 s) but it is an image I did not transcribe.

**Nip-induced tension.** Centre winding with an undriven nip: `WOT = T_w + μ_k·N/h` as a stress, or `T_w + μ_k·N` per width. `μ_k` is the kinetic friction between web layers, `N` the nip load per width, `h` the web thickness [OD-GWF94 AB; OD-GOOD01 EX; printed also in OD-REN13 EX]. "The NIT could never exceed the product of the kinetic coefficient of friction between layers and the nip loading"; at high nip load or high friction the rule overestimates and the tension "could become nearly independent of nip load" [OD-GOOD01 EX]. For newsprint with `μ_k` = 0.19 the rule held below about 1 kN/m; measured nip-induced tension was 72, 142, 230, 345 and 459 N/m at 350, 876, 1 751, 3 502 and 5 837 N/m, nearly independent of web tension [OD-JOR01 EX]. The mechanism is slip of the incoming lap in the nip, sensitive to the shear modulus [OD-JOR01]. No value for aluminium foil was found.

**Wrinkle and slip criteria at a nip or on a wrapped roll.**

- *Lap slip inside the coil*: friction force of a lap `F_i = 2π·r_i·μ_eff·σ_r·W` against a critical force, and hoop stress not negative to avoid star wrinkles. In that paper the critical force was 5 kN, set by a drop test, for 50 µm polyester 0.28 m wide; the optimised nip load came out at 81.4 N in a 0 to 100 N range [OD-HAS10 FT here; same criterion in the earlier notes].
- *Slip on a wrapped roll (deflector, bridle, idler)*: the tension ratio can take any value up to the capstan limit `exp(μ·θ)`. Four states are described: stick (no scratches); microslip at the exit ("possibly very small scratches"); slip ("scratches are likely", web prone to lateral movement); floating on air (large speed difference, "no scratching") [OD-JON01 EX]. Traction falls with speed and with a smooth, impermeable web because of the air film; example 40 µm of air on a 0.125 m radius roller at 5 m/s and 100 N/m [OD-JON01]. Traction is lost when the film exceeds about three times the combined roughness [SS-S58, earlier note].
- *Steel, mechanism carries over, numbers do not*: a slip-risk ratio (tangential force over friction force) for a bridle roll in a speed-up. It fell from 2.28 to 0.46 as friction rose from 0.03 to 0.15. Raising roll roughness, halving the tension difference and lowering the acceleration from 0.6 to 0.5 m/s² cut slip events from 3.33 % to 0.17 % per month [OD-WAN21 EX]. Scratch marks in a tandem cold mill need both slip and metal fines on the roll [OD-BAI14 AB].
- *Wrinkles formed at a nip*: no closed criterion found. Empirical study on ultra-thin webs: fewer nip wrinkles at higher speed, lower wrap angle and lower tension; the effect of nip load was inconclusive; a deflected straight nip has an hourglass footprint (11 mm at the edges, 8 mm in the centre at 700 N/m) that spreads the web, and "a heavy nip in the center would cause wrinkling" [OD-RICE05 EX].
- *Uneven nip pressure across the width*: deflection moves load to the roll ends, and without compliance "forces and pressures in the centerline of the nip will quickly go to zero". Design criterion: roller deflection over cover indentation below 1, target 0.2 to 0.5; typical deflection 0.05 to 0.15 mm, indentation 0.25 to 0.50 mm [OD-WALK17 EX; the deflection and indentation formulas were garbled in the copy read and are not reproduced]. A side-to-side difference in nip load on rubber-covered rollers gives a speed difference across the width, a moment, lateral steering and finally a slack edge that creases in the next nip [OD-AHM97 EX; OD-BAL05 AB].
- *Trapped-air blisters* as a named nip defect in aluminium winding: not found as a term. The published consequences of trapped air are soft coils, weave, telescoping and transverse waves.
- *Pinch-roll and bridle-roll marks on aluminium strip specifically*: nothing beyond the catalogue definitions was found.

### B (2). The roll gap itself: bite defects not among the 20 causes

| Defect | Published | Conditions and numbers | Tool today |
|---|---|---|---|
| **Wrinkle or pleat entering the gap** | 压折, 开缝, 压花 [OD-GB4, OD-GB3]; whip mark, "diagonal ... fluttering action of the metal as it enters the rolling mill" [OD-AA] | Low back tension, uneven gauge, off-line feed. No onset rule. | Troughs in the entry span are computed; a fold into the gap is not. |
| **Bite mark** | "A line generally perpendicular to the rolling direction ... leading end ... entering the rolling mill resulting in a minor surface disruption. This disruption then transfers ... in subsequent rotations" [OD-AA] | None. | Pitch match to the work roll would find it. |
| **Tail mark, roll bruise** | "A greatly enlarged roll mark whose height or depth is very shallow" [OD-AA] | None. Fishtail marks in cold rolling: nothing found. | As above. |
| **Roll skid or stop mark** | Speed difference between work and backup roll at sudden stops [OD-AA]; stop in the pass or fast screw-down, with a gauge step [OD-GB3] | None. | The skidding cause is strip-on-roll slip, a different thing. |
| **Pick-up, welding, coating streak** | See A4. | Reduction and roll roughness dominate; speed does not in the boundary regime [OD-MEK20, steel]. | Carried as text only (L-GRIND-05). |
| **Hydrodynamic pits, matt patches** | With full separation "hydrodynamic pits may be formed, resulting in a dull surface" [OD-LUGT93 SN]. 6061 with plain mineral oils: at full film forward slip went negative, the strip was matte with "deep hydrodynamic pockets", and onset "could not be predicted from current theories" [OD-REID78 AB]. Unalloyed H18, two-high laboratory mill: more pitting with higher viscosity, speed and rough rolls; horseshoe "forward-slip marks" about 0.01 mm long, more with smooth rolls and at 59 % reduction [OD-DOM82 EX]. Industrial foil: pit area falls through the pass schedule and rises with speed within a pass [SS-S72 AB here]. | As quoted. | Film ratio is computed; no pit model (BT-G10). |
| **Ladder fissures** | Oil pockets deform the surface locally; the good window between ladder and herringbone narrows with gauge; lower roll roughness and colder oil gave more fissures in one comparison [PK-S16 EX here] | Oil 38 to 42 °C in one plant, moved to 55 °C after an additive change [PK-S16]. | Not modelled; window comparison proposed in the earlier note. |
| **Crazing, transverse surface cracks** | Cracks "transverse to the rolling direction, which can occur when the entry angle into the cold mill work rolls is large" [OD-AA] | Oxide film cracks across rolling at the bite entry; metal extrudes through; below about 13 % reduction the extruded metal does not reach the roll (anodised strip, laboratory) [OD-LE04 AB]. 5052, 6 → 3 mm in three passes with emulsion: fragment aspect ratio about 7 predicted, about 10 seen [OD-ZHA11 EX]. | Bite angle is computed; no threshold is published. |
| **Overload cracks in thin foil** | Small cracks on the bright side that become 5 to 20 µm pinholes [OD-KD07 EX] | "Strengthening of the material or decreasing pass reductions would prevent" them. | Reduction per pass only. |
| **Shear bands** | Shear banding through the pack makes the matt surface (finite elements) [OD-UTS04 EX]. As a named surface-cracking defect of single-sheet thin foil: nothing found. | — | — |
| **Thickness ripple not from chatter** | Roll eccentricity, coil-locked hardness, stop marks, visual-only transverse lines (A5) | — | Pitch and reel checks exist. |
| **Heat streak by "angulation into the roll nip"** | The Aluminum Association gives this as a second cause beside local oil-film variation [OD-AA] | None. | The tool's heat-streak description names film and friction only. |
| **Matt-surface structure** | See A7. | — | Doubled pass not modelled (L-BITE-16). |

---

## Part C. What could be built

### C1. Every defect sorted

**(i) The existing models can already reason about it**

| Defect | Module or result | What is missing |
|---|---|---|
| Repeating dent, roll mark, roll hole, bite mark, print of a wrinkle on the roll | `band_signatures.roll_mark_pitch_m`, the source catalogue, the roll-change questions | Holes and dents as an appearance; rolls outside the gap as sources |
| Mark repeating at an ironing, deflector, pinch or guide roll | Same pitch matcher; `kinematics.deflector_roll_diameters_m` exists | A source row with pitch `π·D` (no forward slip; stretched by `h0/h1` if the roll is before the gap); the ironing roll's diameter as a source |
| Arbor mark, transverse crease at the coil pitch | `coil_or_mandrel_locked_marks` | Only the wording |
| Periodic thickness variation | Pitch laws for work and backup roll; `foil_gauge_control.reels` | Thickness as the starting symptom |
| Head and tail off-gauge | `gauge_control.speed_change_gauge_shift`, `coil_tail` | A way in from the symptom |
| Edge wave, centre and quarter buckle | `band_roll_stack`, `profile_flatness_mismatch`, edge tension | None |
| Camber | Full-length stack model with tilt and entry wedge (`exit_wedge_m`) | Wedge to curvature, a geometric step `[derived]`; no published check data |
| Wrinkle in a span before or after the gap | `width.troughs`, alignment survey | The foil correction of about 15 times [SS-S55] |
| Collapse and starring of inner laps | `wound_roll` flag `INNER_LAPS_IN_HOOP_COMPRESSION`, taper, core stiffness | No limit to compare with |
| Loose or soft coil, air | `wound_roll.entrained_air_film_m`, ironing-roll load | The nip film formula of B (1) |
| Layer slip, tension scratches, telescoping type I | Pressure by lap plus the torque criterion | Lap friction of oily foil (not published) |
| Hydrodynamic pits, ladder | Film ratio in `bite_tribology` | Direction only |
| Overload cracks | Reduction per pass, tension against strength | No threshold |

**(ii) Only a labelled rule from a published source.** Rule rows are in C3.

Pinholes by cause; perforations; longitudinal split; slivers; rolled-in dirt and metal; blisters; edge cracks; burr; belled edge; knife and mike marks; rolled-over wrinkle; fine wrinkles; heat wrinkles; bulge; scratches; rub and friction marks; pick-up and smudge; white streak and matt-side streak; roll skid mark; staggered laps and tower (machine causes); sag; sticking; oil stain; incomplete degreasing; residual oil on hard foil; water stain; bright spots; matt gloss difference.

**(iii) Too little published to build on**

- Pinhole count from mill settings.
- A fold entering the roll gap; wrinkles formed at a nip (no criterion).
- Pinch-roll and bridle marks on aluminium.
- Trapped-air blisters.
- Fishtail and tail-end marks.
- Shear-band surface cracking in single-sheet foil.
- Matt-side mottling and flecking (no such catalogue terms).
- Water-stain kinetics.
- Oil-removal kinetics in the coil (earlier verdict stands).
- "Spoking".
- Crazing threshold.

### C2. How "Find causes" can take other defects and stay simple

Keep two ways in on the front page. Inside "Find causes", the step is already called "What do you see?" (`STEPS`, `band_plain.py:134`), and its first question is "Which way do the marks run?" (`orientation`, line 405). Put one question before it:

**"What kind of fault is it?"** (one choice; the first answer leads to today's questions unchanged)

| Group | Choice shown | Leads to |
|---|---|---|
| On the surface | Bands, stripes or repeating marks | today's path, starting with "Which way do the marks run?" |
| On the surface | Scratches or rub marks | kind S |
| On the surface | Spots, dirt, dark film or stains | kind D |
| Through the foil | Holes (light shows through) | kind H |
| Shape | Wrinkles, creases or folds | kind W |
| Shape | Edge faults (cracks, burr, raised edge) | kind E |
| Shape | Thickness that varies | kind T |
| The coil | A badly wound coil (loose, stepped, towered, collapsed) | kind C |
| Foil only (shown when the product is foil) | Matt-side fault of doubled foil | kind M |
| Foil only | After annealing: stains, sticking, poor wetting | kind A |

That is ten choices in five groups, eight for strip. For battery collector foil the order shown would be: bands, holes, edge, coil, spots and residual oil, scratches, thickness, wrinkles; kinds M and A are hidden for a hard single-sheet product.

Each new kind asks 3 to 6 yes / no / don't know questions and returns the same kind of shortlist as today (cause, standing, the check that would separate), with every cause marked "published rule, no model" unless it is in list (i).

### C3. The kinds, their questions and rule rows

Reused questions are quoted from `band_plain.py`.

**Kind H, holes. Battery first.**

Questions:
1. Reused: `pitch_observations`, "How far apart are the marks along the strip, and at what speed?"
2. Reused: `gone_after_wr_change`, "Did the marks disappear after a work-roll change?"
3. New: "Under a magnifier, is there a particle or a dark rim at the hole?"
4. New: "Are the holes larger than 0.2 mm?" (the published line between pinhole and perforation [OD-GAG])
5. Reused: `worse_at_thinner_gauge`, "Are the marks more frequent or stronger at thinner exit gauge?"
6. Reused input: `doubled`, "Is the thinnest pass rolled doubled (two sheets in one roll gap)?", then new "Are the holes at the same place on both sheets?"

| Pattern | Cause | Separating check | Source |
|---|---|---|---|
| Regular spacing, larger than pinholes, gone after roll change | Roll hole from a bruised roll | Spacing against roll circumference | OD-GB4, OD-GAG, OD-KD07 |
| Random, particle at the hole | Inclusion from melt, filter aid or dust | Chemistry of the particle; count before and after a filter change | OD-KD07, TM-LB15 |
| Random, no particle, very many, 5 to 20 µm, heavy pass | Overload cracks | Lower the reduction; count again | OD-KD07 |
| Doubled, no particle, matt side rough | Matt-side valley meeting an oil pit | Matt roughness; doubling oil | PQF-SHEN18, OD-NIE21 |
| Doubled, same place on both sheets, lengthwise | A scratch on one sheet printed through | Look for the ladder pattern | OD-KD07 |
| Crushed stripe along rolling, then a split | Gas channel | Follows the mother coil | OD-GB4 |

Reuses `recipe_checks.pinholes` (the acceptance limit), the pitch matcher, the product, the exit gauge. Size: **small to medium**. Main risk: it cannot rank the random causes without a microscope answer, and it must not look like a count prediction.

**Kind E, edge.**

Questions:
1. New: "Which is it: cracks, burr, or a raised edge on the coil?"
2. New: "On one edge or both?"
3. New: "Was the edge trimmed since the last anneal?"
4. New: "Is the burr on the same face along the whole coil?"
5. Reused: `only_after_release`, "Are the bands invisible in the mill and only seen on the coil, at the slitter or on the table?" (reworded for waves)

| Pattern | Cause | Check | Source |
|---|---|---|---|
| Cracks, untrimmed, high cumulative reduction | Ductility used up | Reduction since trim or anneal | OD-GB4, OD-GB3 |
| Cracks with a tight edge | Roll profile puts tension on the edge | Flatness reading; the tool's edge tension | OD-GB4 |
| Cracks at a regular pitch | Trim knife | Pitch against knife circumference | OD-GB4 |
| Burr on one face | That knife: dull, clearance or overlap | Measure the clearance | WE-LU07, OD-MA06 |
| Raised edge on the coil | Burr, turned edge or thick edge building up | Diameter at edge against middle | OD-AA |

Reuses the edge-tension result of the roll model, cumulative reduction of the route, and the burr classes already in `band_products`. Size: **small**. Risk: no threshold for cracks in any foil alloy.

**Kind C, the coil.**

Questions:
1. New: "What does the coil end look like: steps both ways, a tower one way, or flat but soft?"
2. New: "Did it happen while winding, or later in handling, storage or annealing?"
3. Reused: `ironing_roll`, "Do the bands change when the ironing-roll pressure is changed?" (reworded "Does it change ...")
4. Reused: `worse_at_higher_speed`, "Do the bands get worse as the mill speeds up?"
5. New: "Did it follow a stop or a strip break?"
6. New: "Is the damage near the core?"

| Pattern | Cause | Check | Source |
|---|---|---|---|
| Soft, worse with speed, better with ironing load | Air wound in | Nip film estimate; step the load | OD-GB4, OD-EP481, B (1) |
| Tower one way, from the start | Head end, centring, roll alignment | Alignment survey (input exists) | OD-AA, OD-GB3 |
| Tower that grows, outer laps still line up with the core | Laps slip along the strip first | Radial line struck on the coil end mid-wind | OD-ROI19 |
| Steps at the speed of coil rotation | Ironing roll bouncing on an eccentric coil | Change speed; look for a resonance | OD-US448 |
| V on the end, bulge over some laps, after a break or with loose-then-tight tension | Inner laps in hoop compression | The tool's flag; taper | OD-GB4, OD-GB3, OD-GOOD05 |
| Out of round after handling or anneal | Loose coil on a weak core; sag | Coil density | OD-ROI19, OD-TOY13 |

Reuses `winding_tension`, `winding_taper`, `core_stiffness`, `ironing_roll_load` ("Load of the ironing roll on the coil"), the wound-roll results, and the limits already in the catalogue (stagger 1 mm, tower 2 mm). Size: **medium**. Risk: the lap friction of oily foil is unknown, so the slip row stays a comparison for an assumed range.

**Kind D, spots, dirt, dark film, stains (hard foil and strip).**

Questions:
1. New: "Does it wipe off?"
2. New: "Is it at one place across the width, under something above the strip?"
3. Reused: `wiper_cleaning`, "Did the bands change or go after the roll wipers were cleaned?"
4. Reused: `faces`, "Are the marks on both strip faces or only one?"
5. New: "Does it follow the mother coil onto the next pass or the next coil of the same cast?"

| Pattern | Cause | Check | Source |
|---|---|---|---|
| Dark film that wipes off, whole width | Smudge: fines from the bite | Reduction, roll roughness, oil cleanliness | OD-AA, OD-REI96, OD-MEK20 |
| Black spots, random | Abraded aluminium and oxide from the machine | Guides, wipers | OD-EAFA |
| Drop or comet shapes; streaks after the next pass | Drips of oil or water | Position under the gauge head or the housing | OD-EAFA, OD-GB4 |
| Yellow-black points, pit when scraped | Rolled-in dirt or metal | Trim knife state; housekeeping | OD-GB4 |
| White stain, whole laps or coil ends | Water: condensation, drips, wet air | Storage history | OD-AA, OD-GB4 |
| Low wetting tension on hard foil | Carried-over oil | Wipers, blow-off, last-pass speed | PQF-PTP10, OD-GB4 |
| White or light-dark stripes that follow the cast | Casting segregation, grain | Etch a sample; roll change does nothing | OD-GB4, OD-ZHU11 |

Reuses the existing cause "Oil carry-over, drips or stain" and the wetting limits in the catalogue. Size: **small**, rule only. Risk: the tool has no model here at all; it is a checklist.

**Kind S, scratches and rub marks.**

Questions:
1. New: "One continuous line, short dashes, or a patch of fine lines?"
2. Reused: `first_seen`, "Where do the marks first appear?" with its three answers "Straight out of the roll gap", "Already on the incoming coil", "Only after a deflector roll, coiler or leveller"
3. New: "Is there a mirror image on the facing lap?"
4. New: "Is there a ladder pattern inside the scratch?"
5. Reused: `pitch_observations`

| Pattern | Cause | Check | Source |
|---|---|---|---|
| Continuous, fixed place | Sharp point or debris on a fixed guide or a seized roll | Walk the line at that position | OD-GB4, OD-GB3 |
| Short dashes, mirror image | Laps slipping in the coil | Loose coil; tension steps; speed changes | OD-AA |
| Fine patch near the core, after anneal | Laps moving in annealing | Coil tightness | OD-EAFA |
| Ladder inside | Scratch from an earlier step, rolled over | Inspect the incoming coil | OD-AA |
| Repeating, after a wrapped roll, in ramps | Slip on a deflector or idler | Capstan margin; ramp rate | OD-JON01, OD-WAN21 (steel) |
| At an angle to rolling | Coil weaving in winding | Edge guide | OD-AA |

Reuses `idle_rolls` ("Rolls the strip turns between a reel and the roll gap"), whose result already gives the tension the strip must supply to turn them in a ramp. A capstan margin from that tension, the wrap angle and a friction value is a small addition `[derived]`. Size: **small**. Risk: wrap angles are not an input today.

**Kind W, wrinkles and creases.**

Questions:
1. New: "Does the fold run along, across or at an angle?"
2. New: "Is the fold ironed bright (rolled over)?"
3. Reused: `changes_with_tension`, "Does changing the strip tension change the bands?"
4. Reused: `ironing_roll`
5. Reused: `worse_outer_wraps`, "Is the band stronger toward the outside of the wound coil?"
6. New: "Only after annealing?"

It routes to the existing "Tension troughs or creases" cause where the span model applies. It adds rule causes: rolled-over wrinkle from low back tension, ironing-roll wrinkles, heat wrinkles, bulge from an uneven ironing roll, arbor marks. Sources OD-GB4, OD-TOY13, OD-AA. Size: **small**. Risk: overlap with the existing cause confuses unless the first question separates "in the mill" from "on the coil".

**Kind T, thickness that varies.**

Questions:
1. New: "Is it regular along the coil, only at the head and tail, or a slow drift?"
2. New: "If regular, what is the repeat length, and does it change through the coil at steady speed?"
3. Reused: `gauge_variation`, "Does the exit thickness gauge show a repeating thickness change at the mark frequency?"
4. New: "Was it already in the entry gauge trace?"
5. New: "Did it start at a stop?"

Rows: backup or work roll eccentricity (period follows roll speed); coil-locked hardness or eccentric coil (period drifts as the coil shrinks); speed effect at head and tail; thermal drift; incoming pattern stretched by the reduction; stop mark. Sources OD-ABB VP, OD-ZHF16, OD-GB3, OD-AA. Reuses the pitch laws, the reel check and the speed-change gauge shift. Size: **small**. Risk: the published support is mostly supplier pages.

**Kind M, matt side of doubled foil.**

Questions:
1. New: "Bright spots, two-tone gloss, or stripes along rolling?"
2. New: "At the same place on both sheets?"
3. New: "Does it follow the doubling-oil applicator pattern?"
4. Reused: `tracks_speed`, "Do the bands appear, move or fade when the mill speed changes?"
5. New: "Does it follow the mother coil?"

Rows as in A7. Size: **small**, rule only. Risk: the doubled pass has no roll-gap model, and the catalogues disagree on bright spots (force and speed in OD-EAFA; roughness, oil and unequal gauges in OD-GB4).

**Kind A, after annealing.**

Questions:
1. New: "Stain, sticking laps, bumps, or wrinkles on the outside?"
2. New: "At the edges, in the middle, or in a lane?"
3. New: "Hard-wound or loose coil?"
4. New: "Under a known drip?"
5. Reused: `ironing_roll`

Rows as in A7. Reuses the coil heat-up idea of the earlier note only as context. Size: **small**, rule only. Risk: the cause sits in the furnace and the oil, outside what the tool computes; the earlier verdict "do not build a model" stands.

**The nip package (no new question).**

- Replace the air bracket of L-COIL-12 with the published nip film. Use the rigid form for a steel roll and the elastic form for a covered roll. Keep "no air" as the lower bound, and print the range of validity and "not verified on aluminium foil".
- Rename the traction input to the friction between laps, and say the rule is an upper limit at low load.
- Add rolls outside the gap as sources in the pitch matcher.

Size: **small to medium**. Risk: a narrower bracket reads as more certainty than the sources support. The measured thin-film values sit below the formulas [OD-GC95], so the formula should be shown as an upper estimate.

### C4. Ranked recommendation

1. **Nip package.** It answers the owner's nip question with the only real model gain found, corrects one mislabelled input, and touches code that exists.
2. **The front question plus kind H (holes) and kind E (edge)**, for battery collector foil. Small, mostly reused questions, and the catalogue already holds the limits.
3. **Kind C (the coil).** It uses the wound-roll results that today reach the user only through band causes; it depends on item 1.
4. **Kind T (thickness) and kind S (scratches).** Almost all reuse.
5. **Kinds D and W.** Checklists that mainly prevent wrong use of the band path.
6. **Kinds M and A**, for thin packaging foil. Rule only; build last.

One design point for all of them: store the rule rows as data with pattern, cause, check, source and read tag, so that the shortlist shows "published rule [source]" beside each cause and the register of limitations gains one row per kind. This matches what issue 24 already proposes for pinholes, herringbone and residual oil.

---

## Where this reading contradicts or qualifies the repository

- `wound_roll.NIP_BASIS` and L-COIL-12 say no nip film formula is in the reports. Two are published; see B (1).
- `band_plain.py:1452` asks for "Friction between the ironing roll and the foil" and says "Not published for foil; 0.1 is a common first guess". The published rule uses friction between laps. No value for foil exists either way.
- The earlier notes put telescoping causes as low tension, wedge and a wrong rewind start [PK-S16]. The catalogues add the ironing roll, the centring system and roll alignment; the patents add ironing-roll dynamics.
- The heat-streak cause has a second published origin, "angulation into the roll nip" [OD-AA], not in the tool's description.
- For metal coils, core crush is described as a loose-coil defect [OD-ROI19]; the tool's only collapse signal is hoop compression of inner laps, a tension-history signal.

## Looked for and not found, or not verified

- A nip air film measured on aluminium foil, or with a steel ironing roll; an ironing-roll load for any foil mill (one finite-element paper uses 2 N/mm on a cleaning line).
- A side-leakage formula for air in a wound foil coil.
- Kinetic friction between oily aluminium foil laps.
- A closed criterion for wrinkles at a nip, and for the critical nip force of ballooning.
- Pinch-roll or bridle-roll mark studies on aluminium; trapped-air blisters as a named defect; "spoking"; fishtail or tail-end marks in cold rolling.
- Shear-band surface cracking of single-sheet thin foil; a crazing threshold in entry angle.
- Matt-side "mottling" and "flecking" as defined terms.
- Burr data below 0.2 mm gauge; camber numbers for foil.
- Any frequency ranking of defects in a foil plant.
- Not searched: JIS and ISO defect terminology; water-stain kinetics beyond the catalogues. EN 546-4 has no defect catalogue according to the earlier note; I did not re-read it.
- Not verified: the figures of the two GB/T standards (text only, OCR copies with some garbled characters); the 1994 origin of the rigid nip formula; whether `h_c` in that formula is stated at atmospheric pressure; the unit of the rubber modulus rule in OD-WALK17.

## Sources

| id | Citation | URL | Read |
|---|---|---|---|
| OD-AA | Aluminum Association (2002) Visual Quality Characteristics of Aluminum Sheet and Plate, QCA-1, 4th ed. (earlier id SS-S67) | https://www.aluminum.org/sites/default/files/2021-10/VisualQualityCharacteristicsSheet%26Plate.pdf | FT (all definitions; photographs not examined) |
| OD-EAFA | European Aluminium Foil Association (2020) Surface characteristics of aluminium foil (earlier id SS-S66) | https://www.alufoil.org/surface-characteristics | FT (text) |
| OD-GB4 | GB/T 26492.4-2011, Defects for wrought aluminium and aluminium alloys ingots and products, Part 4: Defects for foils | http://m.mydoc123.com/d-257354.html | FT through a third-party OCR copy; figures not seen |
| OD-GB3 | GB/T 26492.3-2011, same, Part 3: Defects for plates, sheets and strips | http://m.mydoc123.com/p-257353.html | FT through a third-party OCR copy; figures not seen |
| OD-YS | YS/T 417.2-1999 and 417.3-1999 (predecessors) | https://www.antpedia.com/standard/1018171.html | SN (index summaries) |
| OD-GAG | Global Advisory Group, Guidance GAG 001 "Terms and Definitions", 3rd ed. 2011-01 | https://www.aluminum.org/sites/default/files/2021-09/GAG_001_Terms_and_Definitions_3rd_Edition_2011_01_August_21_2011_JW.pdf | EX |
| OD-KD07 | Keles Ö., Dündar M. (2007) "Aluminum foil: Its typical quality problems and their causes", J. Mater. Process. Technol. 186:125-137, doi:10.1016/j.jmatprotec.2006.12.027 | https://www.academia.edu/4664785/ | EX (abstract, figure captions, text fragments) |
| OD-KD05 | Keles, Dündar (2005) "A study on surface defects caused by grain refiners", in Continuous Casting, Wiley-VCH | https://doi.org/10.1002/9783527607969.ch2 | AB |
| OD-BIR10 | Birol Y. (2010) "Survey of inclusions in twin roll casting of wrought aluminium alloys", Int. J. Cast Metals Res. | https://doi.org/10.1179/136404610x12693537269930 | AB |
| OD-ZHU11 | Zhu Y.Z. et al. (2011) comparative study of hot-rolled and twin-roll-cast 1235 on foil surface quality, Mater. Sci. Technol. | https://doi.org/10.1179/174328408x307382 | AB |
| OD-TOY13 | A producer's technical report (2013, Japanese) on annealing quality of aluminium foil | https://www.toyal.co.jp/assets/rd/tech_report/pdf/haku_material/tr_hkm2013_020-ja.pdf | VP, FT |
| OD-US830 | US 4,844,830 "Lubricant and method of cold-rolling aluminum" | https://patents.google.com/patent/US4844830A/en | EX |
| OD-ZHJ08 | Zhang Jun (2008) "Effect of rolling oil on the surface quality of annealed aluminum foils", J. Univ. Sci. Technol. Beijing | https://en.cnki.com.cn/Article_en/CJFDTOTAL-BJKD200802005.htm | AB |
| OD-WANG05 | Wang Yuhai (2005) "Control of aluminium foil surface oil stain and sticking" | https://exa.ai/library/publication/th65gbmtzcc | AB (index record) |
| OD-REI96 | Reich R.A., Epp J.M., Gantzer D.E. (1996) debris in the roll bite and its partitioning as smudge, Tribol. Trans. 39(1):23-32 | https://doi.org/10.1080/10402009608983498 | AB |
| OD-MEK20 | Mekicha M.A. et al. (2020) "Understanding the generation of wear particles in cold rolling processes", Tribol. Int. (steel) | https://doi.org/10.1016/j.triboint.2020.106789 | EX |
| OD-DAV78 | Davies N.C. et al. (1978) "The mechanism of roll-coating buildup during hot rolling of aluminum", ASLE Trans. 21(3):226-230 | https://www.tandfonline.com/doi/abs/10.1080/05698197808982878 | AB |
| OD-SUG19 | Sugii H., Utsunomiya H. (2019) "Effects of back-up rolls on lubrication in cold rolling of aluminum alloy", J. Japan Inst. Light Metals 69:120 | https://doi.org/10.2464/jilm.69.120 | AB |
| OD-GAO12 | Gao J.Z. et al. (2012) surface dirty defect of untrimmed aluminium foil, Adv. Mater. Res. 485:433 | https://www.scientific.net/AMR.485.433 | AB |
| OD-SCHE04 | Scheele G. (2004) dissertation on roughening of pure aluminium in rolling and tension, RWTH Aachen | https://doi.org/10.18154/rwth-conv-123697 | EX (abstract and summary passages) |
| OD-NIE21 | Nie N. et al. (2021) review of deformation-induced surface roughening, J. Mater. Res. Technol. | https://doi.org/10.1016/j.jmrt.2021.11.087 | EX |
| OD-UTS04 | Utsunomiya H. et al. (2004) "Evolution of matt surface topography in aluminium pack rolling. Part I", Int. J. Mech. Sci. 46:1349 | https://www.sciencedirect.com/science/article/abs/pii/S0020740304001778 | EX (introduction, section openings) |
| OD-LU00 | Lu De (2000) bright-spot defect on the matt surface in double rolling, Light Alloy Fabrication Technology | https://en.cnki.com.cn/Article_en/CJFDTOTAL-QHJJ200010006.htm | AB |
| OD-MOT02 | Motoi T., Fukuoka K. (2002) intermetallics and corrugation wave of double-rolled foil, J. Japan Inst. Light Metals 52:226 | https://doi.org/10.2464/jilm.52.226 | SN (garbled) |
| OD-LE04 | Le H.R., Sutcliffe M.P.F., Wang P.Z., Burstein G.T. (2004) "Surface oxide fracture in cold aluminium rolling", Acta Mater. 52:911 | https://ui.adsabs.harvard.edu/abs/2004AcMat..52..911L/abstract | AB |
| OD-ZHA11 | Zhang C., Liu S., Zhang C. (2011) "Micro crack of aluminum sheet during cold rolling", World J. Mech. 1:169 | https://www.scirp.net/journal/paperinformation?paperid=7125 | EX |
| OD-DOM82 | Domermuth D.H. (1982) "The effect of forward slip on the surface finish of cold rolled aluminum", thesis, Virginia Tech | https://hdl.handle.net/10919/87104 | EX |
| OD-REID78 | Reid J.V., Schey J.A. (1978) "Full fluid film lubrication in aluminum strip rolling", ASLE Trans. | https://doi.org/10.1080/05698197808982874 | AB |
| OD-LUGT93 | Lugt P.M. et al. (1993) lubrication in cold rolling, Wear | https://doi.org/10.1016/0043-1648(93)90263-l | SN |
| OD-TG97 | Taylor R.M., Good J.K. (1997) "Entrained air films in center wound rolls, with and without the nip", Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321744 | FT for the model section (formulas seen as page images); results in part |
| OD-GC95 | Good J.K., Covell S.M. (1995) "Air entrapment and residual stresses in rolls wound with a rider roll", Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321712 | EX |
| OD-CCS96 | Chang Y.B., Chambers F.W., Shelton J.J. (1996) "Elastohydrodynamic lubrication of air-lubricated rollers", J. Tribol. 118:623 | https://doi.org/10.1115/1.2831582 | AB (formulas through OD-TG97) |
| OD-LEE01 | Lee J.-Y., Shelton J.J., Chang Y.B. (2001) "Air entrainment on two sides of a web passing through the nip of two rigid rolls", Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321818 | FT (text; equation 10 seen as page image) |
| OD-GOOD05 | Good J.K. (2005) "Winding and unwinding webs: a review" (earlier id SS-S42) | https://doi.org/10.15376/frc.2005.1.307 | EX here |
| OD-HAS10 | Hashimoto H., Jeenkour P., Mongkolwongrojn M. (2010) J. Adv. Mech. Des. Syst. Manuf. 4:214 (earlier id SS-S49) | https://www.jstage.jst.go.jp/article/jamdsm/4/1/4_1_214/_pdf | FT here |
| OD-GWF94 | Good J.K., Wu Z., Fikes M.W.R. (1994) "The internal stresses in wound rolls with the presence of a nip roller", J. Appl. Mech. | https://doi.org/10.1115/1.2901395 | AB |
| OD-GOOD01 | Good J.K. (2001) "Modeling nip induced tension in wound rolls", Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321843 | EX |
| OD-JOR01 | Jorkama M. (2001) "Contact mechanical model for winding nip", dissertation, Helsinki Univ. of Technology | https://aaltodoc.aalto.fi/handle/123456789/2315 | EX |
| OD-REN13 | Ren Y., Kandadai B.K., Good J.K. (2013) "Effect of winder type and web material properties on wound-on-tension", Int. Conf. on Web Handling | https://hdl.handle.net/11244/322009 | EX |
| OD-RICE05 | Rice B. (2005) "Wrinkle-free conveyance in nips", Int. Conf. on Web Handling | https://hdl.handle.net/11244/321895 | EX |
| OD-WALK17 | Walker T.J. (2017) "Optimizing nipped roller systems", Int. Conf. on Web Handling | https://hdl.handle.net/11244/322067 | EX (formulas garbled) |
| OD-WALK | Walker T.J., collected web-handling columns 2003-2014 | https://www.webhandling.com/wp-content/uploads/TJWA-WOW8-Web-Lines-2003-2014.pdf | VP, SN |
| OD-AHM97 | Ahmad M.N. (1997) "Lateral deflection of a web due to a differentially loaded nip", thesis, Oklahoma State Univ. | https://hdl.handle.net/11244/12173 | EX |
| OD-BAL05 | Balaiyan K. (2005) lateral steering in a differentially loaded nip of rubber covered rollers, thesis, Oklahoma State Univ. | https://hdl.handle.net/20.500.14446/9888 | AB |
| OD-JON01 | Jones D.P. (2001) "Traction in web handling: a review", Int. Conf. on Web Handling | https://hdl.handle.net/20.500.14446/321814 | EX |
| OD-ROI19 | Roisum D.R. (2019) "Taxonomy of web and winding defects" | https://doi.org/10.15763/11244/320259 | EX |
| OD-ZUO24 | Zuo X., Lv Z. (2024) "Influence of ironing roller on the wrinkling of a 4N6 aluminum foil during the coiling process of cleaning line", Metals 14:1073 | https://doi.org/10.3390/met14091073 | EX (through a page summary; units inconsistent in the paper) |
| OD-ZHJY05 | Zhang Jiu-yan (2005) "Solutions for stability of ironing roll for high speed foil mill" | https://exa.ai/library/publication/l637t58vp0g | AB (index record) |
| OD-US448 | US 3,602,448 "Web-winding apparatus" | https://www.freepatentsonline.com/3602448.html | EX |
| OD-EP481 | EP 2134481 "Dual pivot ironing roll" | https://data.epo.org/publication-server/rest/v1.2/patents/EP2134481NWB1/document.html | EX |
| OD-US404 | US 5,957,404 "Ironing roll with cam for following coil/strip tangent point" | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5957404 | EX |
| OD-US005 | US 2008/0257005 "Winding assembly for a rolling mill" | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/20080257005 | EX |
| OD-WAN21 | Wang Y. et al. (2021) strip slip on the bridle roll of a skin-pass mill, J. Phys.: Conf. Ser. 1944:012029 (steel) | https://doi.org/10.1088/1742-6596/1944/1/012029 | EX |
| OD-BAI14 | Bai Z.H. et al. (2014) "Scratch defect mechanism and control measures in cold tandem mill", Iron & Steel 49(6):59 (steel) | https://www.chinamet.cn/gt/en/article/id/gt_147739 | AB |
| OD-ABB | Supplier articles on thickness tolerances of a two-stand aluminium cold mill and on quality analysis for cold mills | https://library.e.abb.com/public/5760448a863657428525796500748dea/Improvement_Thickness_Tolerances_3BDD017154EN_final.pdf | VP |
| OD-INN | "Thickness control in aluminium rolling" (consultancy blog, 2016) | https://www.innovaltec.com/thickness-control-aluminium-rolling-blog/ | VP |
| OD-ZHF16 | Zhang F. et al. (2016) control system for an aluminium single-stand cold mill, J. Eng.; and (2017) AGC for a twin-stand mill, Int. J. Control Autom. | https://digital-library.theiet.org/doi/full/10.1049/joe.2016.0182 ; https://doi.org/10.14257/ijca.2017.10.6.06 | EX |
| OD-MA06 | Ma J., Lu H., Li M., Wang B. (2006) "Burr height in shear slitting of aluminum webs", J. Manuf. Sci. Eng. 128:46 | https://asmedigitalcollection.asme.org/manufacturingscience/article-abstract/128/1/46/476099/ | AB |

Earlier ids read further here: SS-S74 (TAPPI paper on adhesion of coatings to foil, and US 4,325,753), PK-S16 (thin-foil thesis, part 2), SS-S72 (Le and Sutcliffe 2000, abstract), WE-LU07 (block-knife slitting).
