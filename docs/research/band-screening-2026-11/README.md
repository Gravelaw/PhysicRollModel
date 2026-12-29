# Band screening research reports (November 2026)

These are the research reports written for the band screening work: the nine literature reports
of the first round, and the later research notes and reports listed in the table below (the
equations and constants the gap reports cite, roll grinding, spray nozzles, the Phase 3 research
and the two Phase 4 reports, literature side and repository side, the two product-requirements
reports, the coil transitions, the aluminium friction-against-speed data, what else the tool
could simulate, final gauges of 4 to 8 µm, the lowest foil gauge by kind of last pass, the second
literature pass through open research data bases, spray headers by product, the re-read of
five sources for the engine build, the audit of idealisations against real mills, the two
reports on plant-level gaps, the report on other defects and nip defects, the note on two
judgements of the set-up check: annealed tempers and the last pass's roll roughness, and the note on
herringbone on foil), thirty-two in all. They are kept as they were
delivered: only file names in cross-references were changed when they were moved here. They are
working research notes, not maintained documents. Where a later check corrected a statement,
the maintained documents below carry the correction and the report does not.

Maintained documents built from these reports:

- [thin-gauge-products.md](../../thin-gauge-products.md), generated from the product catalogue in
  `physicroll/band_products.py`. It holds the product, alloy-and-temper and process-temperature
  facts, each with its source id and how the source was read.
- [simulation-coverage-gaps.md](../../simulation-coverage-gaps.md), the merged gap study.
- [band-diagnosis.md](../../band-diagnosis.md), the user and theory guide for the screening tool.

## The reports

| Report | What it covers | Source prefix in the maintained documents |
|---|---|---|
| [products-battery-foil.md](products-battery-foil.md) | Battery and electronics foil: gauges, alloys, tempers, rolling routes | `BF-` |
| [products-packaging-foil.md](products-packaging-foil.md) | Packaging and household foil: gauges, alloys, tempers, rolling routes, named stripe defects | `PK-` |
| [products-heat-exchanger-litho.md](products-heat-exchanger-litho.md) | Heat-exchanger stock, litho sheet and other thin strip | `HX-` |
| [battery-foil-grades-by-gauge.md](battery-foil-grades-by-gauge.md) | Battery foil: which alloy and temper at which gauge | `BG-` |
| [process-temperatures.md](process-temperatures.md) | Strip, oil and roll temperatures in foil rolling and their effects | `PT-` |
| [gap-bite-tribology.md](gap-bite-tribology.md) | Gap study: roll bite, friction, lubrication, surface generation | `BT-` |
| [gap-shape-stack-winding.md](gap-shape-stack-winding.md) | Gap study: strip shape, roll stack, web handling, winding, flatness control | `SS-` |
| [gap-thermal-material-dynamics.md](gap-thermal-material-dynamics.md) | Gap study: thermal modelling and coolant, material behaviour, mill dynamics and control | `TM-` |
| [gap-open-data-codes.md](gap-open-data-codes.md) | Open datasets, open-source codes, published benchmark data, validation plan | `OD-` |
| [phase1-equations.md](phase1-equations.md) (2026-11-19) | Equations and constants the gap reports cite without giving | `E` (ids `E1`-`E19`) |
| [roll-grinding.md](roll-grinding.md) (2026-11-20) | Roll grinding for foil and thin-strip mills: ground camber, accuracy and roughness, grinding marks that print, wear, open data | `RG` (ids `RG1`-`RG51`) |
| [spray-nozzles.md](spray-nozzles.md) (2026-11-20) | Coolant nozzles and spray headers on aluminium cold and foil mills: nozzle types, rows and pitch, zone control and valves, flow and pressure, footprint and heat transfer, the basis of published coefficients | `SN` |
| [phase3-roll-stack-and-closed-gap.md](phase3-roll-stack-and-closed-gap.md) (2026-11-21) | Research for Phase 3, before it is built: the four-high roll stack, the closed gap (roll kiss), the width-coupled strip model, edge drop and roll ends, spray rows, mill limits, published cases to check against, and a ranked plan | `P3` |
| [phase4-literature.md](phase4-literature.md) (2026-11-23) | Research for Phase 4, before it is built, literature side: published pass-schedule and set-up systems, the transitions of a coil (threading, ramps, steady running, tail-out), rejects by pass, links from product property to process value, product-first approaches already tried, checkable data | `P4` |
| [phase4-repo-and-framing.md](phase4-repo-and-framing.md) (2026-11-23) | Research for Phase 4, repository side: what the code can already compute toward a product-first recipe, the recorded limitations against that goal, three Houses of Quality worked for one product with computed sensitivities, a pass-count search, a speed sweep along a coil, which rejects have a margin, and candidate packages | none (repository results and its own calculations only) |
| [product-requirements-foil.md](product-requirements-foil.md) (2026-11-25) | What each of the 19 foil products is rejected on, with numbers; which rejects arise in rolling and what drives them; published last-pass set-ups; a matrix of product against reject class | `PQF` |
| [product-requirements-strip.md](product-requirements-strip.md) (2026-11-25) | The same for the 8 thin strip products (fin stock, brazing sheet, litho sheet, can stock, closure sheet, transformer strip) | `PQS` |
| [transitions-models-and-open-data.md](transitions-models-and-open-data.md) (2026-11-25) | Threading, acceleration, deceleration and tail-out: which published equations are complete enough to code, which open data exist to check them (one steel pilot-mill table for the steady speed effect; no time series through a ramp), a judgement per phase, and the plant measurements that would close the gap | `TR` |
| [aluminium-friction-speed-data.md](aluminium-friction-speed-data.md) (2026-11-30) | Friction against rolling speed for aluminium: what is openly readable (one laboratory speed series on thick strip, read off figures; friction against an oil-film measure from a 1968 paper; thin-oil laboratory cases), what the sources say together about the form, level and speed scale of the law, an estimate for foil in kerosene, and the paywalled sources that would settle it | `AS` |
| [what-else-to-simulate.md](what-else-to-simulate.md) (2026-12-05) | What the tool could simulate after the recipe, ranked by value to a foil plant per unit of work: mill set-up beyond the recipe (roll and coolant plan, cambers, presets, doubled pass, two mills), defects class by class (published model, rule only or nothing; what the tool has today), optimisation of the present mill settings (how published optimisers pose it; inside the model against calibrate first), replay and calibration from a coil log, energy, roll life, downstream steps, and what is not worth building | `WE` |
| [thin-foil-4-to-8-micron.md](thin-foil-4-to-8-micron.md) (2026-12-05) | Final gauges of 4 to 8 µm: which products they are and what each is rejected on (converter, aseptic-carton, cigarette-liner and plain capacitor foil, all finished doubled; thin battery collector foil at 8 µm, single sheet); what the code does there today, by reading and by run (no roll gap below 8 µm; the default foil model refuses a realistic 8 µm pass; the doubled pass marked and not modelled; a table per part); what is published (set-ups of single-sheet and doubled passes with force and tensions, foil roll-gap models and their stated validity, minimum gauge, pack rolling, pinholes against gauge, gauge measurement) and what is not; a ranked build list with the questions for the owner | `TF` |
| [thin-foil-lowest-gauge.md](thin-foil-lowest-gauge.md) (2026-12-06) | How thin rolled aluminium foil goes, separately for a single-sheet and for a doubled last pass, as the floor the tool should be built to: three levels for each (sold and rolled in volume, reported but rare, not reported as rolled: single sheet 8 µm, 7 and 6 µm, below 6 µm; doubled 2 × 4.5 µm, 2 × 4.0 µm, below 4.0 µm) with the evidence level behind each number; the thinnest gauge by product family across industries and what the standards allow; what mill builders, producers and patents report (set-ups ending at 4 to 9 µm, four-sheet and six-sheet packs, laboratory records, the line to beaten leaf and deposited film); what sets each floor by mechanism (roll flattening and load for the single sheet; pinholes, strength and breaks for the pack); how far the tool's two foil models solve below 8 µm with the guard lowered, and where their force leaves the published forces; what changes in the build list of the 4 to 8 µm note and what data a check at the floor needs | `LG` |
| [literature-second-pass.md](literature-second-pass.md) (2026-12-06) | A second, systematic pass at the gaps the earlier research left open, through open research data bases (OpenAlex, Crossref, J-STAGE, arXiv, OSTI, HAL, DOAJ, Zenodo, Figshare, DataCite) and, for the ten highest-ranked gaps, through Exa's search, page fetch and research agent: a ledger of 40 gaps in eight families; per gap whether it is closed, narrowed or still open (1, 10 and 29), with the numbers found and what was searched; a measured stack law for wound 13 µm foil, three disagreeing values of the rate term of the flow stress, a hardening table to strain 5.7 for battery-foil alloys, the foil-mill heat partition read in full with strip temperatures across the width, three more foil force records; what the data bases cover and do not (no Chinese journals, no patents); a comparison of the data bases with Exa; build items; data sets with licence and size; contradictions with the repository's documents | `L2` |
| [spray-headers-by-product.md](spray-headers-by-product.md) (2026-12-06) | Work-roll spray headers for the mills that roll each of the 27 catalogue products: where finely spaced nozzles sit, rows per roll, entry or exit side, angles and flows as far as published, which nozzles switch as one zone; the 35 mm spacing question (not found); a typical default header per mill class and what the tool cannot enter yet | `SH-` (reuses `SN`) |
| [literature-reread-steps.md](literature-reread-steps.md) (2026-12-06) | Five sources re-read before engine packages use their numbers (SPEC29, N.R1, N.R2, N.R3, N.R6, N.R8; N.R7 tried): the published stack law for wound foil digitised by script from its figure (usable within 0.4 to 3.8 MPa near 13 µm); a published foil-mill set-up force model whose leading coefficient is printed two ways and cannot be settled from the paper; four minimum-thickness papers, none of which gives a basis for a single-sheet roll gap between 8 and 6 µm; the spray coefficient band, whose basis is a mean over about 0.9 m of roll surface, not the wetted patch; and the pinhole particle sizes, where an earlier "55 to 83 µm" range was a misreading of one 55 × 83 µm inclusion. The digitised points and the recomputation scripts are in `docs/dev/gap-implementation/prototypes/literature-reread/`. |
| [beyond-band-diagnosis.md](beyond-band-diagnosis.md) (2026-12-06) | What the tool could add now that it is more than a band app, foil mill first: synthetic fault scenarios and data in three tiers (faults the engine already models, with the injectable inputs, a generator design and what a set can and cannot teach; defects with a published mechanism but a missing plant input: breaks, pinholes, edge cracks, lubrication marks, coil slip and collapse, wrinkles, oil stains; classes with no mechanism), new jobs (what can my mill make, two set-ups side by side, a training view, the coil after the mill), options for the front page and a rename, a short verdict on the tandem mill, a ranked build list, and where it revises `what-else-to-simulate.md` | `BB-` |
| [idealisations-against-real-mills.md](idealisations-against-real-mills.md) (2026-12-07) | Where the engine takes the machine as regular, symmetric, perfect, new or steady and a real foil mill is not, part by part (rolls, stand, actuators, coolant, incoming strip, reels, drives, measuring devices, control loops, the operation, the surroundings): 42 idealisations with the code evidence, whether an input exists, what published sources say, the size from 22 small engine runs or arithmetic, the fix class and what the plant must supply; a ranked list of 15 for a foil mill; what is already built away; which 13 the limitations register does not list; two plain defects seen in the code; check scripts under `docs/dev/gap-implementation/prototypes/idealisations-audit/` | `ID-` |
| [plant-gaps-changes-breaks-yield.md](plant-gaps-changes-breaks-yield.md) (2026-12-22) | What the tool does not look at around the stand, first part: which recent changes published cases link to defects (oil, filter, stock, grinder, maintenance, weather) and the check that separates each; strip breaks (rates from two foil plants, cause shares, a tension rule from steel cluster mills); yield, scrap and energy (sector averages, standard limits); what the app already asks; candidate packages and a ranked recommendation; what could not be found. Issue 95 | `PG-` |
| [plant-gaps-equipment-automation-downstream.md](plant-gaps-equipment-automation-downstream.md) (2026-12-22) | Second part: roll and equipment life (roll change intervals, backup rolls, damage after a break, gap hydraulics, chocks: mostly steel sources), the plant's own automation (gauge control by pass, flatness targets with loose edges), after the mill (separating, final anneal with one patent's rule for the anneal time, battery foil wetting and roughness, slitting, pinhole inspection); candidate packages and a ranked recommendation; what could not be found. Issue 95 | `GP-` |
| [other-defects-and-nip.md](other-defects-and-nip.md) (2026-12-22) | Defects the cause finder cannot start from (holes, edges, wrinkles, scratches, smudge and streaks, thickness variation, the coil, after the anneal, the matt side of doubled foil) with the published causes and what separates them, from four public defect catalogues; nip defects at rolls outside the roll gap (ironing, pinch, bridle, deflector), with two published nip air film formulas and the wound-on tension rule, and in the roll gap itself; every defect sorted into computed, rule only or too little published; a proposal for one front question "What kind of fault is it?" with questions and rule rows per kind. Issue 95 | `OD-` |
| [anneal-tempers-and-last-pass-roughness.md](anneal-tempers-and-last-pass-roughness.md) (2026-12-22) | Two judgements in "Check a set-up": which tempers show "After the mill: final anneal" (what O, H1, H2, H3 and H4 mean, partial against full anneals, whether the oil concern applies to a partial anneal, the scope of the one patent with a time rule, low-temperature holds of hard battery foil), and which roll the foil takes its roughness from (roll roughness by pass, foil against roll, along against across rolling, the matt face, Rq against Ra, roll wear); the recommendation and the words for the app for each, and what stays open. Issue 95 | `JA-` |
| [defect-names-and-gaps.md](defect-names-and-gaps.md) (2026-12-22) | The words a plant uses (line mark, bright spots, off-gauge, sticky coil, blocking) against the tool's causes, laps that stick in an as-rolled coil, bright spots on a single surface, and other catalogue names the tool did not carry; proposed rule rows and computed lines, and what was built from them (issue 101) | `DG` |
| [herringbone-on-foil.md](herringbone-on-foil.md) (2026-12-29) | Whether a limit on the reduction per pass is published for herringbone on foil alloys, what a foil producer names as conditions and remedies, the mark spacing against the contact length, and the sources that disagree on the oil temperature | `WE-` |

Inside each report the sources carry the report's own numbering (for example `S12`, `G7`,
`T25`). The maintained documents put the prefix above in front of that number.

## How to read them

- Every source is tagged with how it was read: full text, excerpt, abstract or snippet, vendor or
  trade page, landing page, or seen only as a citation. A tag was never upgraded later.
- Numbers marked "computed", "derived" or "from memory" are the report author's own arithmetic or
  recollection, not literature values.
- Nothing in these reports was checked on a mill. The screening tool itself has not been compared
  with plant data.

Tags of [phase1-equations.md](phase1-equations.md), from its own list (never upgraded):

- `FT`: full text read; the part read is stated.
- `EX`: excerpt only.
- `AB`: abstract or snippet only.
- `VP`: vendor, trade or teaching page.
- `CIT`: seen only as a citation inside another source.
- `[derived]`: computed or inferred by the note's author, with the derivation or the script named.
- `[from memory]`: recalled without a source, not verified.
- "as printed": transcribed although it looks wrong, with the reason given beside it.

## Statements later corrected

- **Done: found by the product-requirements research, corrected in the catalogue** (SPEC24
  package 1; `physicroll/band_products.py`, `CATALOGUE_CORRECTIONS`; the generated guide
  `docs/thin-gauge-products.md` lists them under "Corrections from the product-requirements
  reading"). Each was checked against the source text the report quotes; a qualification keeps
  the catalogue's fact with the report's statement beside it, and no value the product survey
  reads was changed. Foil report, part 5: (1) the JIS H 4160 alloy list, read in full (collector
  foil, "Standards"; the memory-only entry removed from "What was not found"); (2) EN 546-4,
  stickiness at most 2 m and no burst value (heavy-duty household foil, "Quality requirements");
  (3) the GB/T 3615 low-voltage anode gauge, 0.050-0.150 mm in three copies (low-voltage anode
  foil, "Disagreements" and "Standards"); (4) the wrinkle-wall tempers, a caveat (no H21 column;
  8006 in O and H24 only); (5) the 8006-O strength, 80-135 / 85-140 MPa by gauge band (household
  foil, "Caveats"); (6) the lidding pinhole limits, the IS 16011 guideline beside the vendor
  values ("Quality requirements", "Disagreements"); (7) the strip-pack gauge, a caveat (IS 16011
  30-40 um); (8) the tab-foil gauge, a caveat (tab strip 0.1-0.4 mm). Strip report: (9) 8011 as a
  closure alloy, re-sourced to YS/T 91-2020 and GB/T 40319-2021 (closure sheet, "Alloys and why",
  "Tempers and properties", "Caveats"); (10) the can-body earing limit, qualified with <=3 % and
  0.5-3 % ("Quality requirements"); (11) the edge wave and buckle ratio for closure sheet (strip
  report item 3, which the earlier pending list had left out; "Quality requirements"); (12) the
  three "not found" items: clad ratio by JIS Z 3263 (brazing sheet and brazed fin, "Quality
  requirements"), one brazing-sheet schedule as a statement ("Rolling route and schedules"), CTP
  litho <=6 I-units ("Quality requirements"; fin stock still vendor only); (13) "Rolled: not
  published": can body on a three-stand tandem, can end on a four-high then a six-high ("Rolling
  route and schedules"); (14) the fin alloys 8006 and 7072 (strip report item 6, also left out
  earlier; HVAC fin stock, "Alloys and why" and "Caveats"); (15) the two litho roll-roughness
  ranges, carried as a disagreement (litho sheet, "Disagreements"). Fifteen in all.
- **The count of reject classes** (Phase 4 repository report, finding 10 and Part 6.4). "Of 38
  reject classes ... 9 have a margin for every pass, 17 for the case pass only, 11 nothing" adds
  up to 37. Recounted from the three tables of Part 6 (9 rows in 6.1, 20 in 6.2, 9 in 6.3: 38),
  with the report's own grouping: 9 classes with a margin for every pass, 17 for the case pass
  only, 11 with nothing computed, and 1 more, pinholes, with a limit and no margin (Part 6.4 says
  so in its last sentence; finding 10 leaves it out). Two of the nine "every pass" classes carry a
  narrower scope in their table row: the entered strength against the standard minimum is for the
  final pass (a check of an input), and the herringbone screen runs for the case pass (the
  reduction it reads is known per pass). The report is not changed.

- **Roll power at a forward slip of 0.5** (Phase 4 repository report, appendix item 1;
  corrected after the Phase 4 research). `mill_limits` took the roll surface speed as the strip
  exit speed where the forward slip was 0.5 or more, so the roll and motor power stepped up by the
  factor 1 + slip. The roll speed and power now use the roll gap's own slip at any value and are
  continuous in the reduction; a slip of 0.5 or more is flagged per pass
  (`FORWARD_SLIP_HALF_OR_MORE_USED_IN_ROLL_SPEED`). Corrected in `physicroll/mill_limits.py`,
  register row L-BITE-04, guide 3.13 ("Frames") and the bite-failure paragraph of guide 6.4;
  test `tests/test_mill_limits.py` (power continuous across the crossing).
- **Two register tables that did not render** (Phase 4 repository report, appendix item 2).
  Blank lines cut the tables of `docs/limitations.md` sections 2.8 and 2.9 before L-COIL-13 and
  L-DYN-09, and two headings followed a table row. Corrected in `docs/limitations.md` (hand-written
  part); `tests/test_limitations_register.py` now checks every register row and heading.
- **Two stale sentences** (Phase 4 repository report, appendix item 3). The gap study's section 8
  now says it was the proposal as written and points to section 11 for what was built (Phases 0
  to 3a); `docs/limitations.md` section 6 now names the phases built through Phase 3a.
- **Coil sizes of the mill-data scenario** (Phase 4 repository report, appendix item 4). The
  finished exit coil `width_model.coil.outer_radius_m` is now 0.5 m (was 0.6 m), the size a coil
  wound from the 1.0 m entry coil on the same 0.3 m core has; the mill-limit check reads an exit
  coil of 1.0 m and 2316 kg (was 1.2 m and 3435 kg). Corrected in
  `scenarios/band_diagnosis_mill_data.json`, the mill-data artifact pair, guide 3.13 and 5.3 (what
  each of the three coil inputs means) and `tests/test_mill_limits.py`; no score moved.
- **The converter-foil record PK-S16** (Phase 4 literature report, part 9 items 1 to 4). The
  doubled final pass ran at 466 m/min and, after the settings were unified, about 530 m/min (490
  and 600 m/min belong to the two single-sheet passes); the oil window was 38 to 42 C, 55 C only
  after the film strength was raised by additions; the route from 0.22 mm in five passes and the
  6.35 um variant are added; the speed effect has three named causes, and the tool's speed
  sensitivity covers the friction part only; the read status records the OCR reading of
  2026-11-23. Corrected in `physicroll/band_products.py`, `docs/thin-gauge-products.md`
  (generated), the product-survey artifact pair and `tests/test_band_products.py`.
- **Gauge section and roll stack** (Phase 4 repository report, appendix item 5, not an error).
  Guide 7.16 now says that `foil_gauge_control` with `gap_mode: "position"` changes what the roll
  stack holds when an actuator moves, and with it the bending for a flat profile (about 118 / 121
  against 111 / 114 kN per chock on the mill-data demo), with a pointer to L-SHAPE-23.
- **The tension feedback and the literature** (Phase 3 research, part 4 item 1; corrected by
  SPEC23 package 3). The guide (7.8, 7.14, 14) and register rows L-SHAPE-02, L-SHAPE-19 and part
  3 said the literature neither supports nor contradicts the pointwise exit-tension feedback.
  Published mill models use it in this form [P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19, on entry and
  exit; P3-MAS83 FT flow chart]; none of them validates its size for a narrow band at foil gauge,
  and P3-ZHA23 [EX] names the assumption that the stress at the bite exit equals the far-field
  stress, which the kernel removes. The guide sections 7.8, 7.14 and 14, the register rows and
  the width-coupling and friction-screen limitation sentences now say so.
- **What is lost at closed gap** (Phase 3 research, part 4 items 3, 4, 7 and 8; corrected by
  SPEC23 package 3). The gap study (G2) and guide 3.2 said that in closed gap more screw-down only
  bends the rolls and the bender hardly reaches the strip: in the research prototype 71 % of a
  load step still reaches the strip at a 14 % kiss share, positive bending keeps its authority
  and only negative bending is shunted [P3 1.2 computed], and P3-MAS83 Fig. 18 [FT] shows the
  load still moving the thickness at closed gap. The quoted 22 % load share is at the largest
  decrease bending of the range (-40 tf); the source gives no share at zero bending [P3-MAS83 FT
  p.852] (register L-BITE-15, gap study section 11). A kiss stiffness of zero (L-DYN-09, guide
  9.5) is right only when the camber keeps the gap open. Closed gap is not set by gauge alone:
  it depends on ground camber, bending and strip width (guide 3.2 and 7.16; the roll stack
  computes the onset as a camber, a bending and a width). The note "OPEN ROLL GAP ASSUMED" of the
  lever and gauge-control sections stated the trade claim as fact ("where load is no longer a
  gauge actuator"); SPEC23 package 4 words it as the trade sources' statement [V S8, S16, S17],
  the limit of a long, hard kiss and not the rule, with P3-MAS83 Fig. 18 [FT], and points to the
  roll stack's load-step share when the case has one (guide 3, 12).
- **The P3-MAS83 foil kiss case: entry and exit gauge** (Phase 3 research, part 4 item 5;
  corrected by SPEC23 package 5). [gap-shape-stack-winding.md](gap-shape-stack-winding.md) 2.1
  and the gap study's Appendix A row SS-V9 describe the computed case as "30 um x 1100 mm": 30 um
  is the entry gauge; the figure caption reads "15 um thickness" [P3-MAS83 FT Fig. 17]. The case
  is now a benchmark entry (`P3-MAS83-F17-KISS`, `physicroll/benchmarks.py`; gap study section 11,
  row SS-V9).
- **The P3-JIA11 thin-strip kiss case: barrel length** (Phase 3 research, part 4 item 6;
  corrected by SPEC23 package 5). [gap-bite-tribology.md](gap-bite-tribology.md) row V11 and the
  gap study's Appendix A row BT-V11 give a barrel of 254 mm: the simulation conditions print
  work-roll and backup-roll barrels of 249 mm [P3-JIA11 FT section 3]; 254 mm was not seen in the
  part the Phase 3 research read. The case is now a benchmark entry (`P3-JIA11-T2-KISS`, with
  249 mm; gap study section 11, row BT-V11).
- **Width coupling and lateral flow** (Phase 3 research, part 4 item 2 of
  [phase3-roll-stack-and-closed-gap.md](phase3-roll-stack-and-closed-gap.md); corrected by SPEC23
  package 6). The guide (7.14) said that for bands the width-coupling kernel is only a factor on
  the feedback. That holds for the elastic spans; the published lateral-flow relation is a
  wavelength filter in the bite, 0.58 at 50 mm for the demo pass [P3-OGA91 FT eq. 18; derived].
  The research adds that it "would lower a 50 mm band by roughly 0.6 on top of whichever feedback
  level holds"; that is the value without feedback: the filter acts on the length strain and the
  exit tension follows the length strain, so it scales the feedback too, and with the feedback a
  50 mm band keeps 0.994 of its height at the pointwise level [derived in SPEC23; computed]. At
  the kernel level the planner's estimate gave 0.944; the engine, which calls the kernel with
  `xi*F`, gives 1.02 (the kernel's feedback falls faster than the filter). The guide (7.2, 7.14)
  and register rows L-SHAPE-15 (the filter as an option) and L-SHAPE-19 (the entry-tension term
  and the span check) now say so. With this the statements of part 4 are all corrected.

- **8011 minimum strength.** The first battery-foil report grouped 8011 with the high-strength
  grades of the collector-foil standard, at about 220–230 MPa or more. The grade report found the
  standard's minimum for 8011 to be 180 MPa; the catalogue records the correction with both
  sources.
- **"No foil-bite benchmark with fully known inputs was found."** The bite gap study found one
  (Fleck et al. 1992) and ran the tool's foil model on it: 0.42 of the reference load. The merged
  gap study records this.
- **Feed-mark spacing below 30 mm** (`grinding_feed_marks`): printed final-pass feeds reach
  53 mm on foil rolls (roll-grinding report, 4.1); the ceiling is now 60 mm (guide 6.2).
- **One mark count from 1 to 8** (`work_roll_borne_marks`): grinder chatter leaves 12-240 marks
  per circumference; the count can now be computed from the grinder's wheel and roll speeds, and
  without grinder data such a pitch is neutral, not a contradiction (roll-grinding report 4.2;
  guide 6.3).
- **De-trending order 2 for a measured roll profile**: it leaves a residual of a cosine crown
  larger than the worked case's bump; the default is now 4 with both orders reported, and the
  worked case's 2 um crown is replaced by an example of 40 um on radius (roll-grinding report
  3.4, 8 (b); guide 7.9).
- **"At least five positions" for a measured roll profile**: a 21-station report cannot carry a
  20-30 mm stripe; the section now reports the smallest resolvable width and flags a coarse grid
  (roll-grinding report 3.4; guide 7.9).
- **Footprint formula tag** `[V: Lloyd 2010; Tucker 2006]`: neither paper prints
  `2*standoff*tan(angle/2)*cos(offset)`; it is geometric [D], and catalogue widths are 6-14 %
  larger (spray-nozzle report 2.5, 3 (e) 1; guide 7.1).
- **"The nozzle-pattern ripple is an artefact"**: with a parabolic fan a healthy header still
  ripples by about -12 % / +7 % at 1.43 pitches and about +/-5 % at 3.2; its size is unknown
  (spray-nozzle report 3 (a), 3 (e) 2; guide 7.1).
- **Overlap 10-30 %, never above 50 %**: the definition varies between sources; 10-30 % or
  10-50 % of the pattern width (spray-nozzle report 3 (e) 3; guide 3.12).
- **Basis of the published kerosene spray coefficient (PT-T18)**: an average over the roll-wall
  patch of one cooling zone, so not comparable with the model's circumferential mean; the mill
  has two rows of 34 nozzles at 52 mm per work roll, entry side only, and the rise from 3.0 to
  4.0 kW/m2K is in time, not across space (spray-nozzle report 3 (c), 3 (e) 4; flag renamed
  `SPRAY_COEFFICIENT_BASIS_NOT_COMPARABLE`; guide 3.12).
- **"The spray coefficient is about linear in flow"**: between flow to the power 0.5 and 1.0, for
  water and one kerosene CFD (spray-nozzle report 3 (e) 5; gap study A5).
- **"Oil 3-6 times lower" (PT-T19)**: the same paper's conclusions say about 3-5 times; both are
  cited (spray-nozzle report 3 (e) 6; products guide).
- **Disagreements between the gap reports** (the size of the elastic strip zones at foil gauge,
  the share of load carried outside the strip in a closed gap, which gap best explains "worse at
  thin gauge") are listed in the merged gap study and were not resolved.

Found by the second literature pass ([literature-second-pass.md](literature-second-pass.md), its
last table) and the two thin-foil notes ([thin-foil-4-to-8-micron.md](thin-foil-4-to-8-micron.md)
Part 6, [thin-foil-lowest-gauge.md](thin-foil-lowest-gauge.md) Part 7), corrected in the
maintained documents by SPEC29 package 1 (the notes themselves are not edited):

- **Stack law of wound foil "not published"**: one measured law for 13 µm 8079 foil, oily, given
  as figures [L2-OND20 FT, read by eye]; register `L-COIL-09`, gap study section 11 row G9.
- **Foil-mill heat partition "abstract only"**: read in full through a text copy, with its pass
  data and a closed-zone strip temperature of 7 to 10 K [L2-YIN03 FT]; register `L-HEAT-02`
  and `L-DATA-07`, gap study section 7.2, section 10 and appendix A.1.
- **Rate sensitivity "measured five decades below rolling rates"**: true of TM-LB1; two more
  sources disagree with it [L2-TAN09 FT by figure, L2-WAN97 FT]; register `L-MAT-01`, gap study
  section 11 row B1.
- **"No hardening curve of foil alloys to large strain"**: one printed table for 1xxx battery
  foil to strain 5.7 [L2-FAN22 FT]; register `L-MAT-04`, gap study section 11 row B2.
- **"No measured spray coefficient for kerosene"**: still none published; a 1985 measurement is
  known from a reference list [TR-COL89 EX]; register part 4 (spray coefficient row) and
  `L-HEAT-02`, guide 7.1.
- **"No pinching model for cold strip or foil was found"**: not found for foil; two steel leads
  not read (N.R5 of SPEC29); gap study section 11 row TR-TAIL.
- **"No nip film formula in the reports"**: three open web-handling papers not read (N.R4 of
  SPEC29); gap study section 11 row G10.
- **The 0.9 to 2.3 kN/mm credibility range** (qualified, not contradicted): it depends on roll and
  gauge [L2-EP152 FT, L2-YIN03 FT]; register `L-BITE-14`.
- **Foil forward slip "generally 10 to 15 %"** (qualified, not settled): 6.0 to 6.9 % on one
  reading of L2-YIN03's speeds [derived]; gap study section 6 row X34.
- **"The foil model accepts an exit gauge down to 8 µm"**: the 8 µm is a guard on the strip in
  the roll gap, which a 2 × 4.0 µm pack meets; at the demo friction the default foil model's
  solved range ends near 11 µm [TF Part 2.2, run]; register `L-BITE-12`, `L-BITE-13`, guide 3.3
  and 10.1.
- **"Which 13 the limitations register does not list"** (idealisations note, Part 4): listed
  since SPEC30 package 1 as register area 2.17 "The machine as it is", rows `L-MACH-01` to
  `L-MACH-13`, in the order of the note's Part 4.

Found by the note on annealed tempers and the last pass's roughness
([anneal-tempers-and-last-pass-roughness.md](anneal-tempers-and-last-pass-roughness.md)), corrected
in the catalogue (the notes themselves are not edited):

- **`OD-ZHJ08` "Zhang Jun (2008)"**: the authors are Sun Jianlin, Sun Yanwei, Ma Yanli, Wang Lu and
  Zhang Jun, J. Univ. Sci. Technol. Beijing 30(2), 137-140.
- **`GP-D3` and `SS-S74`** are the same patent (US 4,325,753), since read in full; the catalogue
  carries it as `SS-S74`.
- **`RG6` and `BF-S13`** are the same patent (CN111438187A); the catalogue carries it as `BF-S13`.
- **`GP-D2`** (the anneal time rule), added to its account: Ra is measured along the length of the
  foil; the faces of Example 1 are 0.35 µm (doubled) and 0.13 µm (bright); the background says the
  final anneal softens the foil; Example 2 is 1.0 m wide and Example 3 is 0.8 m wide.
