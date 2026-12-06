# Final gauges of 4 to 8 µm: which products they are, what the tool does there today, what is published, what to build

> Status of this note: research only; nothing in the tool uses it yet and no code was changed.
> Nothing here was measured on a mill. Numbers tagged `[run]` are model output of the tool for the
> stated inputs (script and output named under "Files"); numbers tagged `[computed]` are arithmetic
> done for this note; statements tagged `[derived]` are my own reasoning, not a source's.

Date: 2026-12-05. Read-only on the repository except this file, one row in `README.md` and one
check script with its output. The check ran against commit `5f54308` with no uncommitted change
under `physicroll/` or `scenarios/` `[run: commit]`. Web sources are quoted as data; no instruction
found in a page was followed. Searches were made on the technical subject only.

**The question** (the owner's): can the tool's rolling models simulate final gauges between 4 and
8 µm? The owner's own check says this range is not clearly supported.

**The answer.** No, not today. Below 8 µm the tool gives no roll gap at all, and it says so. At
8 µm, which the documents name as the floor, the default foil model refuses a realistic pass on the
demo mill (friction 0.03); it solves only at a friction of 0.02 or less, and its force then changes
sevenfold between friction 0.01 and 0.02 `[run: sweep8]`. A doubled last pass, which is how almost
every product in this range is finished, is marked "not modelled" everywhere. The parts that need
no roll gap run at any gauge. What is missing is listed in Part 2 and what to build in Part 4.

**How to read the tags.**

| Tag | Meaning |
|---|---|
| FT | full text read |
| EX | an extract read (search extract, part of the text, or a patent text returned in part); numbers quoted are from the part read |
| AB | abstract only |
| VP | vendor, producer, trade or news page |
| CIT | seen only as a title or a citation inside another source |
| `[computed]` | arithmetic done here from the stated inputs |
| `[derived]` | my own reasoning; no source read states it |
| `[run: name]` | model output of the tool, read off section `name` of `tf_checks.out` (2026-12-05) |

Sources already in the project's lists are cited by their existing ids (`BF-`, `BG-`, `PK-`, `PQF-`,
`HX-`, `BT-`, `P3-`, `TM-`, `WE-`, `E`) and were not searched again; where one was read further for
this note the tag says "here". New sources carry the prefix `TF-` and are listed at the end.

---

## The findings that matter most

1. **Almost everything sold at 4 to 8 µm is packaging or capacitor foil, soft, and finished
   doubled.** Converter foil for laminates, foil for aseptic cartons, cigarette liner and plain
   capacitor foil all have one bright and one matt side [PK-S9, PK-S24, TF-AMC VP, TF-GB3198 EX].
   The one hard, single-sheet product is thin battery collector foil at 8 µm, in volume production
   at one producer since early 2025 (100 t a month) [TF-STD25 VP], with 7 µm stated as producible
   and 6 µm made in trials or as one-side-bright foil [TF-SMM25b VP, TF-CBEA23 VP].
2. **The 8 µm floor of the tool is a guard, and the default model does not reach it.** With the
   battery-foil demo's mill (roll radius 0.135 m, friction 0.03) a pass 13.8 → 8 µm is refused by
   the default foil model; so are 12 → 8 µm and 10.7 → 8 µm `[run: engine, sweep8]`. At 42 %
   reduction and friction 0.03 the thinnest exit gauge it solves is 11 µm, at 11.4 kN/mm, five
   times the top of the range the tool calls credible `[run: sweep8]`.
3. **The second foil model solves the 8 µm pass and is not credible there either.** The reduced
   half-space model (opt-in) gives 15.5 kN/mm at friction 0.03 and 4.35 kN/mm at 0.02 for
   13.8 → 8 µm `[run: engine, sweep8]`. One published set-up for this very pass prints 3000 to
   4500 kN, strip width not printed [TF-CN1207 EX]. With the 8 µm guard lowered in memory the same
   model still solves 12.1 → 7 µm and 10.3 → 6 µm at friction 0.02 and refuses 6.9 → 4 µm
   `[run: lifted]`.
4. **Friction decides everything at these gauges.** The model force for an 8 µm pass goes from
   0.47 to 3.47 kN/mm when friction goes from 0.01 to 0.02 `[run: sweep8]`. No friction value for
   aluminium foil in kerosene at these gauges is published (unchanged from
   `aluminium-friction-speed-data.md`). A roll-gap result below about 12 µm is therefore not
   usable before friction is fitted from a mill log.
5. **A doubled pass to 2 × 4 to 2 × 7 µm is, as one strip, an 8 to 14 µm pass.** So the doubled
   question rests on the same thin single-strip roll gap as the single-sheet question `[derived]`.
   The "one strip of twice the gauge" estimate already proposed in `what-else-to-simulate.md`
   (rank 7) gives, for a published doubled pass with width, load and both tensions (2 × 27 →
   2 × 13 µm, 2.46 kN/mm [TF-EP136 EX]), 1.2 to 4.0 kN/mm for friction 0.03 to 0.04 and an assumed
   flow stress of 180 to 220 MPa and roll radius of 0.135 m `[run: doubled]`. That brackets the
   record and proves nothing, because radius and flow stress are assumed.
6. **No published model gives the force of a doubled pass.** The published pack-rolling models are
   about the roughness of the matt side, not about load [BT-S28 EX; TF-UTS05 EX]. They show that
   the two sheets move against each other at the interface and that the matt roughness depends on
   the friction between the sheets [TF-UTS05 EX]. Whether one strip of twice the gauge gives the
   right force is stated nowhere.
7. **New open records were found, none complete.** One single-sheet pass to 8 µm with force,
   speed, unwind tension, oil temperature, roll diameter and roughness, without width, rewind
   tension or slip [TF-CN1207 EX]. Four doubled passes with force and tensions, two of them with
   width [TF-EP136 EX, TF-CN1048 EX, TF-CN1011 EX, TF-CN2016 EX]. No record prints forward slip
   measured on a pass ending below 13 µm.
8. **Small errors of range were found in what the tool does today.** The recipe refuses a
   product gauge of exactly 8 µm although the catalogue's battery foil starts at 8 µm
   (`recipe_search.py:307`). The battery pinhole table answers at 4 to 7 µm with the "up to 10 µm"
   limit although the standard starts at 8 µm (`band_products.py:7352`) `[run: pinholes]`. The
   packaging pinhole table has no band between 6.0 and 6.5 µm and none from 12 to 20 µm; the
   standard's own text has both, and it puts 6.5 µm itself in the band of 400 / 600 / 1000 per m²
   where the tool answers 150 / 300 / 500 [TF-GB3198 EX] `[run: pinholes]`.
9. **Two products of this gauge range are missing from the catalogue**: plain capacitor foil of
   4.5 to 6 µm and foil for aseptic cartons of 6 to 6.35 µm. The catalogue's capacitor entries are
   etched electrolytic foil of 15 µm and more.
10. **Order of work.** Marking and tables first (days). Then the roll gap for single-sheet passes
    of 12 down to 6 µm, built so that the replay phase can fit friction on it. Then the doubled
    pass as one strip, after the replay phase, as a marked estimate. The doubled pass is the larger
    gap: nothing is modelled, and it carries most of the tonnage of this gauge range.

---

## Part 1. Which products are 4 to 8 µm, and what they are used for

Trade naming. Chinese sources call foil thinner than 0.01 mm "double-zero" foil and foil of 0.01 to
below 0.1 mm "single-zero" foil [TF-CN2017 EX, TF-CN1011 EX]. European sources say "light gauge" or
"thin" foil. One supplier text: "No other material can be rolled down to a thickness of 5 or 6 µm"
[BT-S47 VP, read here]. One producer's slide names 6.0 µm "the thinnest industrially manufactured
aluminium foil" [TF-SCH22 EX]; Chinese vendors and the national standard list 4.0 to 4.5 µm
[TF-GB3198 EX, TF-NOS VP, TF-SAM VP].

### 1.1 Converter foil for flexible packaging laminates

- **Industry and use.** Flexible packaging: the barrier layer of laminates with paper, PET or PE
  for pouches, sachets, snack and coffee packs, confectionery, chewing-gum and butter wrap [PK-S21,
  PK-S22, PK-S25, PK-S33; TF-V1235 VP]. Buyer: the converter (laminator and printer).
- **Gauge.** 6, 6.35, 6.5, 7, 8 and 9 µm, down to 5.5 µm [PK-S9, PK-S14, PK-S32]. Neighbours above:
  9 to 12 µm sachet foil, 10 to 16 µm household foil [PK-S8].
- **Alloy, temper, width.** 1235, 1145, 1200, 8079, 8011, 8021; O [PK-S9; PQF-YST846 EX]. Width
  200 to 1600 mm (one vendor) [TF-V1235 VP]; a mill of 1850 mm barrel with 260 mm work rolls rolls
  stock of 1000 to 1650 mm to 6 to 9 µm [TF-CN2017 EX].
- **Doubled or single.** Doubled; the last pass is the doubled pass [PK-S2, PK-S3, PK-S16]. One
  side bright, one matt; the order states which side is wound outward [TF-GB3198 EX, clause 3.1.2].
  Reasons given: the doubled thickness reduces the effect of roll flattening, and the longest pass
  is rolled twice as fast per sheet [BT-S28 EX, read here; TF-EP136 EX].
- **Rejected on.** Pinholes: GB/T 3198-2020 Table 8, per m², ultra-high / high / ordinary grade:
  500 / 1000 / 1500 at 6.0 µm; 400 / 600 / 1000 above 6.0 to 6.5 µm; 150 / 300 / 500 above 6.5 to
  7.0 µm; 100 / 150 / 200 above 7.0 to 9.0 µm; "agreed between supplier and purchaser" for 4.0 to
  below 6.0 µm; diameter at most 0.1 / 0.2 / 0.3 mm [TF-GB3198 EX]. EN 546-4: limits by agreement
  [PQF-EN5464 EX]. Local thickness ±5 % (high precision) or ±6 % (ordinary) for 4.0 to 9.0 µm,
  lot average ±5 / 4 / 3 % by lot size [TF-GB3198 EX, Tables 2 and 3]; EN 546-3 single spot ±8 %
  for double-rolled foil [PK-S10]. Tensile strength 45 to 100 MPa (1xxx, O, 6.0 to 9.0 µm) and 45
  to 95 MPa (4.0 to below 6.0 µm); 8011 and 8079 O 50 to 100 MPa with elongation at least 0.5 %
  (5.0 to 9.0 µm) [TF-GB3198 EX, Table 7]. Stickiness: unwinding length at most 1.0 m up to
  1000 mm width, 1.5 m above; wettability class B or better [TF-GB3198 EX, 3.6, 3.8].
- **Market weight (estimates).** Packaging and container foil was 48.8 % (2.45 Mt) of China's
  5.02 Mt of foil in 2022 [TF-CHI24 VP, a market-research page; the tonnage is on a vendor page that
  repeats the same shares].
  China's double-zero foil output was 631 kt in 2023, down about 74 kt on 2022; foil of 7 µm and
  thinner was 50 to 60 kt of it [TF-SMM24 VP]. Europe delivered 892,500 t of foil of all gauges in
  2024, thin gauges not split out below 60 µm [TF-EAFA25 VP].
- **Catalogue.** `converter_foil` (`band_products.py:3584`): final gauge 5.5 to 9 µm,
  `final_pass_doubled: 'yes'`, four published schedules ending 2 × 14 → 2 × 6.5 µm or 2 × 13 to
  2 × 14 → 2 × 6.35 µm, doubled-pass speed 466 to 700 m/min, flow stress 180 MPa "assumed"
  `[run: catalogue]`.

### 1.2 Foil for aseptic liquid cartons

- **Industry and use.** Liquid food packaging: the oxygen and light barrier inside paperboard
  cartons for long-life milk and juice [TF-EP340 EX]. Buyer: the maker of the carton laminate.
- **Gauge.** "From 5 to 9 µm, such as from 5 to 6.5 µm"; 6.3 µm is called the conventional gauge
  [TF-EP340 EX]. One producer offers 6 and 6.3 µm [TF-ASE VP].
- **Alloy, temper, width.** 1235, 8079; O; 900 to 1500 mm [TF-ASE VP].
- **Doubled or single.** Doubled `[derived from the gauge and from 1.1; the producer page does not
  say]`.
- **Rejected on.** Pinholes at most 300 per m² at 6 µm and 150 per m² at 6.3 µm; tensile strength
  at least 75 MPa, elongation at least 1.5 %; mist-spray wetting class A; unwinding length below
  1.0 m; splices ultrasonically welded, at least 80 % of foil strength [TF-ASE VP].
- **Market weight.** "The biggest use of double-zero aluminum foil is food packaging. Its demand
  changes are highly related to the consumption of milk, dairy products" [TF-SMM24 VP]. No tonnage
  for cartons alone was found.
- **Catalogue.** Not a product of its own. It falls inside `converter_foil` by gauge; the word
  "aseptic" does not occur in `band_products.py`.

### 1.3 Cigarette inner-liner foil

- **Industry and use.** Tobacco packaging: foil laminated to paper as the inner liner of the pack,
  for aroma and moisture barrier, embossing and dead fold [TF-EAFAT VP]. Buyer: the liner
  laminator.
- **Gauge.** 6.0 to 9.0 µm in the product standard [PQF-YST846 EX]; 6.5 and 7 µm [PK-S24]; 6.3 µm
  typical in one trade text [TF-LIN26 VP]; 7 to 9 µm in another [TF-LIN24 VP].
- **Alloy, temper, width.** 1235, 1145, 8011, 8111, 8021, 8079; O; below 1700 mm [PQF-YST846 EX].
- **Doubled or single.** Doubled: "one bright and one matt side, bright side outward"
  [PQF-YST846 EX].
- **Rejected on.** Local thickness ±5 %; stickiness at most 1.0 to 1.5 m; brush-water class A;
  splices at least 1000 m apart [PQF-YST846 EX]. Pinholes at most 500 per m² at 6.5 to 7 µm
  [PK-S24]; a vendor's reading of the 2025 edition gives 1000 per m² below 6 µm and 150 per m² at
  7.5 to 9 µm [PQF-YST846V VP].
- **Market weight (estimate).** A liner maker puts China's inner-liner market at about 80,000 t a
  year (paper included), over 90 % of it containing aluminium, and names the move to metallised
  and coated paper [TF-LIN24 VP]. An older trade page says 70 % of British and 50 % of German
  cigarettes used aluminised paper [TF-OCT17 VP]. This use is shrinking.
- **Catalogue.** `cigarette_liner_foil` (`band_products.py:3644`): 6 to 7 µm,
  `final_pass_doubled: 'yes'`, no schedule, flow stress "assumed" `[run: catalogue]`.

### 1.4 Plain capacitor foil (film, paper and power capacitors)

- **Industry and use.** Electrical: the plain, unetched electrode foil wound with plastic film or
  paper in power capacitors for power-factor correction and in film capacitors for electronics
  [TF-AMC VP]. Buyer: the capacitor maker. It is a different product from the etched electrolytic
  anode and cathode foils.
- **Gauge.** 4.5, 5, 6, 7 and 8 µm, then 10 to 20 µm [TF-AMC VP]; 4.5, 5, 5.5 and 6 µm
  [TF-NOS VP]; 4.5 to 6 µm in 1235 for high-voltage capacitors [TF-SAM VP].
- **Alloy, temper, width.** Al 99.2 % (corresponding to 1200) [TF-AMC VP]; 1235, 1145 [TF-NOS VP].
  Soft, "dry and soft annealed" [TF-AMC VP]. Slit width 2 to 800 mm [TF-AMC VP]; mother coil up to
  1700 mm [TF-NOS VP].
- **Doubled or single.** Doubled: "surface is bright on the outside of the reel and matt on the
  inside" [TF-AMC VP]. One patent rolls 4.5 µm capacitor foil doubled against a thicker sheet of 5.5
  to 6.5 µm [TF-CN2022 EX].
- **Rejected on.** Pores larger than 0.02 mm: at most 40 per dm² at 4.5 to 5 µm, 15 per dm² at 6
  to 8 µm, 5 per dm² at 9 to 13 µm [TF-AMC VP], which is 4000, 1500 and 500 per m² `[computed]`.
  A vendor table: 8000 / 4000 / 2000 / 1000 per m² at 4.5 / 5 / 5.5 / 6 µm, diameter at most
  0.2 mm [TF-NOS VP]. Thickness ±0.5 µm below 7 µm and ±8 % from 7 µm [TF-AMC VP], or ±5 %
  [TF-NOS VP]. Tensile strength 55 to 85 MPa, elongation at least 1 %; wettability at most B;
  smooth, straight edges (laser slitting offered); clean surface; unwinding at most 1 m [TF-AMC VP,
  TF-NOS VP].
- **Market weight.** No figure found.
- **Catalogue.** Missing. `capacitor_cathode_foil` (15 to 80 µm) and the two anode foils (50 to
  150 µm) are electrolytic foils [BF-S36, BF-S37].

### 1.5 Thin battery current-collector foil

- **Industry and use.** Lithium-ion cells: the cathode current collector. The 8 µm gauge goes to
  "mobile phone batteries, 3C batteries, robot batteries" [TF-STD25 VP, TF-SMM25b VP]; power cells
  use mostly 12, 13 and 15 µm [TF-CBEA23 VP]. Buyer: the cell maker, or a coater for carbon-coated
  foil.
- **Gauge.** In the range: 8 µm, in volume production at one producer (100 t a month, February
  2025) [TF-STD25 VP]. "9 to 10 µm is mature; 8 µm double-side bright is in mass production at a
  few leading producers; 7 µm double-side bright can also be produced" [TF-SMM25b VP]. 6 µm: made
  as one-side-bright foil by one producer [TF-CBEA23 VP]; "has not yet been applied on a large
  scale" [TF-GNE25 VP]. Neighbours above: 9, 10, 12, 13, 15 µm.
- **Alloy, temper, width.** 1100, 1235, 1060, 1070 and producer alloys with Fe 0.40 to 0.445 % and
  Cu 0.15 to 0.18 % [TF-CN1207 EX]; H18. Width up to 1600 mm in the standard [BF-S1]; 400 to
  1320 mm on one vendor page [TF-V8BF VP].
- **Doubled or single.** Single sheet, both sides bright, today: "only single-sheet (double-side
  bright) foil has the mechanical properties and pinhole level that current cell production needs"
  [TF-CBEA23 VP]. The same speaker proposes doubled rolling for thinner foil: twice the mill
  output, easier shape control, a rougher matt side with a higher dyne value, and reach to 6 µm;
  against it a faster fall of elongation, more pinholes and bright spots on the matt side
  [TF-CBEA23 VP]. One patent rolls doubled to 2 × 6 µm and then skin-passes each sheet to make both
  sides bright [TF-CN2025 EX]. Why single: both sides are coated with electrode and the buyer wants
  two equal surfaces `[derived]`.
- **Rejected on.** Thickness: ±3 to ±5 % by class [BF-S2]; ±2 % asked by cell makers
  [TF-SMM21 VP, TF-SMM25b VP]; mass per area 21.02 to 22.33 g/m² for 8 µm [TF-CN1207 EX], which is
  21.6 g/m² ±3 % `[computed]`. Strength at least 260 to 280 MPa with elongation at least 3 to 3.5 %
  [TF-GNE25 VP, TF-CN1207 EX]. Wetting tension at least 32 to 35 mN/m [TF-V8BF VP, TF-CN1207 EX].
  Pinholes: 15 / 20 / 30 per m² at 10 µm and below in GB/T 33143 [BF-S2]; 20 per m² at 8 to 10 µm
  in T/ZZB 2638 [BG-G3]; cell makers do not relax the pinhole limit as the foil gets thinner
  [TF-SMM25b VP]. Flatness: sag at most 5 mm across the width zones on an off-line table
  [TF-SMM25b VP]. No splices [BF-S1].
- **Market weight (estimates).** China shipped 358 kt of battery foil in 2023, over 30 % more than
  in 2022 [TF-SMM24b VP, a panel statement citing the publisher's data]; battery foil was 5.58 %
  (0.28 Mt) of China's foil output in 2022 [TF-CHI24 VP]. Nearly all of it is 10 µm and thicker.
  One trade text says the main gauge "has evolved from 12 µm to 8 µm", with the 8 µm yield rising
  from 40 % to 78 % at one producer [TF-SMM25a VP]; another says 2025 is the year 8 µm spreads
  [TF-GNE25 VP]. These are trade statements, not statistics.
- **Catalogue.** `battery_collector_foil` (`band_products.py:2945`): final gauge 8 to 20 µm
  [BF-S1]; single-sheet gauge 9 to 20 µm [BF-S18]; `final_pass_doubled: 'either'`; thirteen
  schedules, the thinnest single-sheet one ending 15 → 9 to 10 µm [BF-S14]; mill minimum "1 × 12 µm
  or 2 × 6 µm" [BF-S25] `[run: catalogue]`.

### 1.6 Others, at the edge of the range

- **Household foil.** 10 to 16 µm, "budget 9 µm" [PK-S30]; doubled. Just above the range.
  `household_foil`.
- **Cable wrap and shielding foil.** Cable foil 0.006 to 0.20 mm in 1235 and 8011 [HX-S39]; cable
  wrap 9 to 23 µm with PET, doubled [PK-S33]. Only the thinnest end touches the range. A note under
  `transformer_strip` and one catalogue statement (`band_products.py:4289`).
- **Insulation facing and tape.** 8 to 70 µm double-rolled [PK-S18]. The low end touches the range.
  A catalogue statement only (`band_products.py:4295`).
- **Pharmaceutical lamination.** Thin soft foil of 9 to 25 µm in child-resistant laminates
  [PK-S21]; blister lidding is 18 to 40 µm hard. Outside the range.
- **Foil below 4 µm** (0.8 to 2 µm for electronics, by pack rolling between other metals or by
  other routes) [TF-EMG VP, TF-NIE24 EX] is outside this note.

### 1.7 Summary table

| Product | Industry and end use | Gauge in the range (neighbours) | Last pass | Key reject limits | In the catalogue |
|---|---|---|---|---|---|
| Converter foil | flexible packaging laminates; converter | 6, 6.35, 6.5, 7, 8 µm (9, 12) | doubled, bright and matt | pinholes 500 to 1500 per m² at 6.0 µm, 400 to 1000 above 6.0 to 6.5 µm, 150 to 500 above 6.5 to 7 µm; local thickness ±5 or ±6 % [TF-GB3198 EX] | `converter_foil` |
| Aseptic carton foil | liquid food cartons; laminate maker | 6, 6.3 µm (5 to 9) | doubled `[derived]` | pinholes ≤ 300 per m² at 6 µm, ≤ 150 at 6.3 µm; Rm ≥ 75 MPa [TF-ASE VP] | no (inside converter foil by gauge) |
| Cigarette inner liner | tobacco pack liner; laminator | 6, 6.3, 6.5, 7 µm (to 9) | doubled, bright side outward | local thickness ±5 %; pinholes ≤ 500 per m² at 6.5 to 7 µm [PQF-YST846 EX, PK-S24] | `cigarette_liner_foil` |
| Plain capacitor foil | power and film capacitors; capacitor maker | 4.5, 5, 5.5, 6, 7, 8 µm (10 to 20) | doubled, bright outside | pores ≤ 40 per dm² at 4.5 to 5 µm, ≤ 15 at 6 to 8 µm; ±0.5 µm below 7 µm [TF-AMC VP] | **missing** |
| Thin battery collector foil | lithium-ion cathode collector; cell maker | 8 µm; 7 and 6 µm in development (9, 10, 12) | single sheet, two bright sides; doubled proposed | thickness ±2 to ±3 %; pinholes 15 to 30 per m²; Rm ≥ 260 to 280 MPa; wetting ≥ 32 mN/m [BF-S2, TF-CN1207 EX] | `battery_collector_foil` (from 8 µm; single sheet from 9 µm) |
| Cable wrap, insulation facing, budget household foil | electrical, building, household | touch the range at 6 to 9 µm | doubled | as converter or by agreement | notes only |

For a foil mill whose lead product is battery foil, the product that matters most in this range is
single-sheet collector foil at 8 µm (with 9 and 10 µm next to it and 7 µm ahead); the doubled
packaging and capacitor foils matter when the same mills fill capacity with double-zero foil or
when a one-side-bright battery foil is tried, and they are the larger tonnage `[derived]`.

---

## Part 2. What the code does today

Verified by reading the code and by running it; line numbers are of commit `5f54308`. All numbers
in this part are model output or catalogue entries.

### 2.1 The catalogue

Four entries have a final gauge or a note inside 4 to 8 µm `[run: catalogue]`:

| Product id | Final gauge | Single-sheet gauge | `final_pass_doubled` | What the register reads | Schedules | Flow stress estimate |
|---|---|---|---|---|---|---|
| `battery_collector_foil` | 8 to 20 µm [BF-S1] | 9 to 20 µm [BF-S18] | `either` | not known | 13; none ends below 9 µm | 180 MPa, published, vendor page |
| `converter_foil` | 5.5 to 9 µm | none | `yes` | yes | 4, all doubled last pass | 180 MPa, assumed |
| `cigarette_liner_foil` | 6 to 7 µm | none | `yes` | yes | none | 180 MPa, assumed |
| `transformer_strip` | 0.08 to 3.5 mm; note "cable foil 0.006 to 0.20 mm" | none | `no` | no | none | 180 MPa, assumed |

`single_stand_scope` is empty for all four. `household_foil` starts at 10 µm and
`battery_carbon_coated_base_foil` at 9 µm.

### 2.2 A single-sheet pass ending at 8, 7, 6, 5 and 4 µm

Run: `band_diagnosis.diagnose(case, path='setup', lean=True)` on a copy of
`scenarios/band_diagnosis_battery_foil.json`. Changed: entry and exit gauge (42 % reduction, the
reduction of the published 13.8 → 8 µm pass [TF-CN1207 EX]); flow stress 185 MPa, tensions 38 and
42 MPa and speed 10 m/s, which are the scenario's own values for its thinnest row; the schedule
emptied to keep each run under a second. Kept: roll radius 0.135 m, friction 0.03, width 1.2 m,
1235 H18, product `battery_collector_foil`, `final_pass_doubled: false` `[run: engine]`.

| Pass | Roll gap | Model and reason | Flags and statuses |
|---|---|---|---|
| 13.8 → 8 µm | **not solved** | sheet model: below its 20 µm floor; foil model: "the entry slip branch already reaches the no-slip state at h_n = 7.920e-06 m ... a structure this experimental model does not represent" | `BITE_DERIVATION_FAILED_CHATTER_NOT_ASSESSABLE`, `WIDTH_SHAPE_CHAIN_NOT_ASSESSABLE_NO_BITE`, `WIDTH_THERMAL_NOT_ASSESSABLE_NO_BITE_HEAT`, `CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED`; not flagged as below the floor; product check: single-sheet final gauge below the published 9 to 20 µm, entry gauge below the published 15 to 32 µm |
| 12.1 → 7 µm | not solved | "exit gauge 7 um below the 8 um floor of the roll-bite models" | the same, plus `EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR`; final gauge below the published 8 to 20 µm |
| 10.3 → 6 µm | not solved | below the floor | as at 7 µm |
| 8.6 → 5 µm | not solved | below the floor | as at 7 µm |
| 6.9 → 4 µm | not solved | below the floor | as at 7 µm |
| 13.8 → 8 µm, `bite_model: 'auto_half_space'` | solved in 35 s | reduced half-space model: 15.47 kN/mm, forward slip 0.424 | `CASE_BITE_FORCE_OUTSIDE_REPORTED_RANGE_MODEL_NOT_CREDIBLE` (6.7 times the top of 0.9 to 2.3 kN/mm), `EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN`, `FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL`; chatter, gauge control and shape chain evaluated on a force the tool itself marks not credible |
| 10.7 → 8 µm (25 %) | not solved | foil model refuses, same reason as the first row | as the first row |
| 12.1 → 7 µm, `final_pass_doubled: true` | not solved | below the floor | plus `DOUBLED_FINAL_PASS_NOT_MODELLED`: "the final pass is rolled DOUBLED (two sheets in one bite); the tool does not model that at all" |

In every run the status is `SCREENING_RESULT_NOT_PLANT_VALIDATED`, the foil block reads
`BELOW_EVERY_REPORTED_ONSET`, and chatter, levers and gauge control are `NOT_ASSESSABLE` where no
roll gap exists. Below 8 µm the block's text says that the missing roll gap "is a limit of the tool
(the 8 um floor of the bite models and no closed-gap load path), not of an unmodelled doubled pass"
`[run: engine]`.

**What comes in at these gauges.**

- *Roll flattening and the no-slip zone.* Every thin pass the foil models solve is in their foil
  regime, with a zone of constant thickness and no slip. In the half-space solution of 13.8 → 8 µm
  this flat zone is 89 % of a contact 6.87 mm long at friction 0.03 and 74 % of 3.73 mm at 0.02; the
  peak pressure is 13.6 and 8.0 times the plane-strain strength `[run: sweep8]`.
- *Rolls touching beside the strip.* No model for it in the roll gap (`L-BITE-15`). The roll stack
  (`band_roll_stack.py:856`, `kiss_onset`) computes the onset for an entered mill, but it reads the
  roll gap's tangent (`band_roll_stack.py:1100`), so a pass without a roll gap has no roll stack
  result either. The scenario carries no roll stack; the block reads `roll_kiss: NOT_SUPPLIED`. A
  roll stack run on a thin pass was not made for this note.
- *The force range.* The "reported range" of 0.9 to 2.3 kN/mm (`band_diagnosis.py:2817`) comes
  from two trade pages on battery-foil passes. It is applied to every foil-model result below
  20 µm (`band_diagnosis.py:3779`) and through `setup_check.py:793` it becomes the set-up check's
  model-range row. It has no gauge dependence.
- *Minimum gauge.* The foil model refuses at or below its own limiting gauge (`foil_bite.py:362`)
  and when the no-slip state is reached before the exit (`foil_bite.py:427`). Stone's formula is
  computed for context only (`foil_bite.py:584`, flag `BELOW_STONE_MINIMUM_THICKNESS_CONTEXT_ONLY`):
  for the scenario mill it gives 20.0 µm at friction 0.03 and 13.3 µm at 0.02 `[run: context]`, so
  every pass of this note is below it.

**How far the two foil models go when called directly** (width 1 m; mattress = the default foil
model) `[run: sweep8, lifted]`:

| Pass | Inputs | Default foil model | Reduced half-space model |
|---|---|---|---|
| 13.8 → 8 µm | R 0.135 m, 185 MPa, 38 / 42 MPa, friction 0.01 | 0.47 kN/mm, slip 0.13 | not run |
| the same | friction 0.02 | 3.47 kN/mm, slip 0.25 | 4.35 kN/mm, slip 0.39 |
| the same | friction 0.03 | refused | 15.47 kN/mm, slip 0.42 |
| the same | friction 0.04 | refused | not run |
| 13.8 → 8 µm | R 0.120 m, 250 MPa, friction 0.01 / 0.02 | 0.82 kN/mm / refused | not run |
| 12 → 8 µm | R 0.135 m, 185 MPa, friction 0.02 / 0.03 | 2.84 kN/mm / refused | 3.33 / 11.16 kN/mm |
| 12.1 → 7 µm, guard lowered | friction 0.005 / 0.01 / 0.02 / 0.03 | refused / 0.53 kN/mm / refused / refused | 5.51 kN/mm at 0.02 |
| 10.3 → 6 µm, guard lowered | friction 0.01 / 0.02 | 0.63 kN/mm / refused | 7.20 kN/mm at 0.02 |
| 6.9 → 4 µm, guard lowered | friction 0.005 / 0.01 / 0.02 | 0.27 kN/mm / refused / refused | refused (its cold start goes through the default model) |

The rows marked "guard lowered" are a probe: the 8 µm constant was lowered in the memory of the
check process only, to see whether the floor is a guard or a failure of the equations. It is a
guard for the half-space model down to 6 µm at friction 0.02. For the default model the solved
region below 10 µm is patchy: a pass can be refused at friction 0.005, solved at 0.01 and refused
again at 0.02. At 42 % reduction on the scenario mill the thinnest exit gauge the default model
solves is 8 µm at friction 0.01 and 0.02, 11 µm at 0.03 and 15 µm at 0.04 `[run: sweep8]`.

### 2.3 A doubled pass

- **Engine.** `material.final_pass_doubled: true` adds `DOUBLED_FINAL_PASS_NOT_MODELLED`
  (`L-BITE-16`); the roll gap is still computed as one sheet of the entered gauge, or not at all
  below 8 µm `[run: engine]`.
- **Set-up check.** When the register reads the last pass as doubled (`reject_register.py:519`:
  entered, or the catalogue's `yes`), the route is checked up to the pass before it
  (`setup_check.py:3604`), the flag is `LAST_PASS_DOUBLED_NOT_CHECKED` (`setup_check.py:98`), and
  the reject classes of the doubled pass read `ARISES_IN_DOUBLED_PASS_NOT_MODELLED`
  (`setup_check.py:3511`). For `either` and `inferred_yes` the last pass is kept and reads
  `NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED` (`setup_check.py:3464`). Register row `L-SET-04`.
- **Recipe.** The search ends at the gauge entering the doubled pass and carries
  `DOUBLED_PASS_NOT_PROPOSED` (`recipe_search.py:123`, `:457`; SPEC27 amendment A2). Without an
  entered route that ends with the doubled pass the block reads `NOT_PROPOSED_NEEDS_INPUT`.
- **Product survey.** Doubled final passes are counted as "doubled (bite not modelled)"
  (`band_survey.py:1024`; `L-DATA-04`).
- **Not modelled, in full:** two sheets in one roll gap; the interface between the sheets (its
  friction, the doubling oil, slip between the sheets); unequal sheets; the matt side and its
  roughness; pinholes that open in the doubled pass; the heat balance of two sheets with one
  roll-side face each; the gauge reading of two sheets together; separation and its effect on the
  wound coil. No doubled pass as "one strip of twice the gauge" exists in the engine; the check of
  `what-else-to-simulate.md` and section `doubled` of this note's script call the roll-gap model
  directly.

### 2.4 Every other place where gauge enters

| Part | What happens between 4 and 8 µm | Where |
|---|---|---|
| Recipe input | A product gauge must be above 8 µm, open at 8: 8.5 µm is accepted, 8 µm refused ("must be in (8e-06, 0.01)") `[run: recipe]`. The app says "The product gauge must be above 8 µm: the roll-gap models of the tool stop there." | `recipe_search.py:307`, `:553`; `band_plain.py:3380` |
| App questions | Entry and exit gauge of a pass have no lower bound of their own; a 6 µm pass can be entered and returns the results of 2.2. Mill limits take a "thinnest strip the mill rolls". | `band_plain.py:563`, `:566`, `:1529`; `mill_limits.py:583` |
| Flow stress | One mean flow stress per pass, entered or from a hardening law; strain-rate sensitivity is taken as zero unless entered. The catalogue's estimate for the two doubled packaging products is an assumed 180 MPa. No flow-stress datum of the repository is for foil below 10 µm; the measured rate sensitivity ends at 1e-2 per second. | `bite_tribology.py:68` to `:72`; `band_products.py:8521`; `band_process.py:786` |
| Friction and oil film | The inlet film formula and the placeholder friction closure run at any gauge. At 12.1 → 7 µm: film 0.156 µm, film ratio 0.62, regime `MIXED_SUBSTANTIAL_CONTACT`, closure friction 0.052 against the entered 0.03; evaluated at the undeformed roll radius because no roll gap exists `[run: side]`. The closure is unfitted at every gauge (`L-FRIC-01`). | `bite_tribology.py:21` to `:52` |
| Pinhole rule | GB/T 3198 table: "gauge not covered" at 4, 4.5, 5 and 6.3 µm; limits at 6.0 µm, from 6.5 to 7 µm (6.5 µm included) and from 7 to 9 µm. GB/T 33143 table: returns 15 / 20 / 30 per m² at 4 to 9 µm from an open "up to 10 µm" band, although the standard's scope starts at 8 µm. T/ZZB 2638: from 8 µm. T/ZZB 1203: from 10 µm `[run: pinholes]`. | `recipe_rules.py:313`; `band_products.py:7334` to `:7362` |
| Thickness tolerance classes | Classes come from the catalogue's records per product; none is specific to gauges below 9 µm except the GB/T 3198 "at most 9 µm" pair. In absolute terms ±2 % of 8 µm is ±0.16 µm and ±5 % of 6 µm is ±0.30 µm `[run: context]`. | `setup_targets.py:297` |
| Gauge-tolerance budget and gauge loop | Linear about the operating point from the roll gap's force derivatives (`L-SET-08`); no roll gap, no budget. | `setup_targets.py:420`, `:468`, `:512` |
| Thickness gauge | A spot length and a time constant filter a mark; "no measurement noise, no calibration". Nothing depends on gauge; no noise floor in micrometres. | `band_sensors.py:36`, `:230` |
| Foil gauge control by speed and tension | Sensitivities of the open-gap roll gap; roll-to-roll stiffness is an input, zero when not given (`L-DYN-09`). Not assessable without a roll gap `[run: side]`. | `foil_gauge.py:262`, `:87` |
| Roll stack and roll kiss | Needs the roll gap's tangent; not run below the floor. | `band_roll_stack.py:1100`, `:856` |
| Tension troughs and wrinkle thresholds | Run without a roll gap at any gauge: at 12.1 µm entry the wrinkle wavelength is 77 mm `[run: side]`. Thresholds scale with gauge. | `band_width.py:3124`; guide 3.6 |
| Wound coil | Layer thickness is any positive value up to 10 mm; the radial stack modulus and the air gap are inputs. "No published radial modulus of wound aluminium foil (oily, with entrained air)" is the module's own statement. At 6 µm a tonne at 1.2 m width is 51 km of foil `[run: context]`. | `wound_roll.py:24`, `:167` |
| Buckling | Any positive thickness. | `strip_buckling.py:307` |
| Pass heating and roll heat | Need the roll gap; "rejected, no roll gap" at 7 µm `[run: side]`. At foil gauge the slip heat is overstated (`L-BITE-03`). | `band_diagnosis.py:4231`; `band_width.py:6661` |
| Chatter | Needs the roll gap; `NOT_ASSESSABLE` without one. With the half-space roll gap at 8 µm it runs on a force marked not credible `[run: engine]`. | `chatter.py:152` |
| Product check | Compares the pass with the catalogue's published spans: at 8 µm single sheet it flags the pass as below the published single-sheet range (9 µm). | `band_diagnosis.py:3412` |

### 2.5 Table: each part at 4 to 8 µm

| Model or part | State | Where | Evidence |
|---|---|---|---|
| Sheet roll gap (slab with circular flattening) | refuses | `chatter.py:129` (20 µm) | bite error text `[run: engine]` |
| Default foil roll gap, exit 8 µm | refuses for friction 0.03 and above on the demo mill; runs outside any check at 0.02 and below | `foil_bite.py:427`, `:362` | `[run: sweep8]` |
| Default foil roll gap, exit below 8 µm | refuses (guard) | `chatter.py:128`; `foil_bite.py:219` | `[run: engine]` |
| Reduced half-space roll gap, exit 8 µm | runs but outside its stated range; force marked not credible | `halfspace_bite.py:1408`; `band_diagnosis.py:3779` | 15.47 kN/mm `[run: engine]` |
| Reduced half-space roll gap, exit below 8 µm | refuses (same guard, `halfspace_bite.py:805`); behind the guard it solves to 6 µm at friction 0.02 | `halfspace_bite.py:805`, `:893` | `[run: lifted]` |
| Force credibility range 0.9 to 2.3 kN/mm | runs but outside its stated range (battery-foil passes of two trade pages; no gauge dependence) | `band_diagnosis.py:2817` | code |
| Roll kiss in the roll gap | absent | `L-BITE-15` | register |
| Roll stack kiss onset | refuses without a roll gap | `band_roll_stack.py:1100` | code; not run here |
| Doubled pass, engine | marks | `L-BITE-16` | `[run: engine]` |
| Doubled pass, set-up check | marks; route checked to the pass before | `setup_check.py:3604`, `:3511` | code |
| Doubled pass, recipe | marks; stops at the gauge before doubling | `recipe_search.py:457` | code; SPEC27 A2 |
| Sheet-to-sheet interface, matt side, separation | absent | none | search of the code |
| Recipe product gauge | refuses 8 µm and below | `recipe_search.py:307` | `[run: recipe]` |
| Flow stress by gauge | runs but outside its fitted range (no datum below 10 µm; assumed 180 MPa for the doubled products) | `band_products.py:8521` | `[run: catalogue]` |
| Inlet film and friction closure | runs as at thicker gauges (unfitted at every gauge) | `bite_tribology.py:21` | `[run: side]` |
| Pinhole rule, packaging table | marks 4 to below 6 µm and 6.0 to 6.5 µm as not covered | `band_products.py:7340` | `[run: pinholes]` |
| Pinhole rule, battery table | runs but outside its stated range below 8 µm | `band_products.py:7352` | `[run: pinholes]` |
| Thickness tolerance classes | works as at thicker gauges | `setup_targets.py:297` | code |
| Gauge budget, gauge loop, foil gauge control | refuses without a roll gap | `setup_targets.py:420`; `foil_gauge.py:262` | `[run: side]` |
| Thickness gauge noise floor | absent | `band_sensors.py:36` | code |
| Troughs, wrinkle rule, buckling | works as at thicker gauges | `strip_buckling.py:307` | `[run: side]` |
| Wound coil | works as at thicker gauges; stack modulus an input with no published value | `wound_roll.py:167`, `:24` | code |
| Pass heating, roll heat, thermal crown | refuses without a roll gap | `band_diagnosis.py:4231`; `band_width.py:6661` | `[run: side]` |
| Chatter | refuses without a roll gap | `chatter.py:152` | `[run: engine]` |
| App: pass gauges | works (no bound); result as above | `band_plain.py:563` | code |
| App: recipe product gauge | refuses 8 µm and below | `band_plain.py:3380` | code |

---

## Part 3. What is published for 4 to 8 µm

### 3.1 How these gauges are rolled: routes and set-ups

**Single sheet to 8 µm (battery foil).**

| Source | Route | Last pass | Set-up of the last pass |
|---|---|---|---|
| TF-CN1207 EX | cast-rolled 6.5 to 7 mm; cold rolled to 0.20 mm; foil 200 → 80 → 30 µm, anneal 210 °C for 12 to 16 h, 30 → 13.8 → 8 µm | 13.8 → 8 µm, 42 % `[computed]` | force 3000 to 4500 kN; 600 to 850 m/min; unwind tension 45 to 85 N/mm²; oil 40 to 48 °C, 1.90 to 2.0 cSt; work roll Ra 0.06 to 0.08 µm, crown 50 µm, diameter 240 mm; width and rewind tension not printed |
| the same, pass before | | 30 → 13.8 µm, 54 % | 2300 to 3500 kN; 850 to 1150 m/min; unwind 30 to 85 N/mm²; oil 30 to 35 °C |
| TF-CN1216 EX | 1100 H18 stock 0.21 mm: 0.21 → 0.10 → 0.044 → 0.020 → 0.012 → 0.008 mm | 12 → 8 µm, 33 % | work roll Ra 0.07 to 0.09 µm; oil pressure 4 to 5 bar; ester 15 to 18 % and alcohol 4 to 5 % in the oil; entry tension 50 to 60 N/mm² on the pass before; no force, no speed |
| TF-SMM25a VP | not given | not given | 800 m/min, six-high mill; thickness within ±0.08 µm (a producer's statement) |

The patent TF-CN1207 says the second roughing pass at 62.5 % "has reached the largest reduction of
battery foil rolling" and that the small finishing roll (240 mm against 270 to 280 mm for roughing)
"reduces the bite angle, which helps the rolling of ultra-thin stock". On widths of 1.2 to 1.6 m
its force would be 1.9 to 3.75 kN/mm `[derived; the widths are assumed]`.

For comparison one gauge class up: 24 → 12, 26 → 13 and 32 → 15 µm single sheet at 1000 to
1200 m/min, oil 60 to 65 °C, finishing roll Ra 0.12 to 0.135 µm [TF-CN1162 EX].

**Doubled to 2 × 4.5 to 2 × 7 µm.**

| Source | Doubled pass | Force and width | Speed | Tensions (unwind / rewind) | Rolls and oil |
|---|---|---|---|---|---|
| PK-S16 FT (in the repository) | 2 × 14 → 2 × 6.5 µm, 1145 | about 4903 kN on 0.84 to 1.48 m: 3.3 to 5.8 kN/mm [WE, computed there] | 466 to 530 m/min | 37 to 52 / 34 to 39 MPa | oil 38 to 42 °C |
| PQF-CN102 EX (in the repository) | 2 × 13 → 2 × 5 µm | 2600 to 3000 kN, width not printed | 550 to 750 m/min | 50 to 55 / 40 N/mm² | Ra 0.03 to 0.04 µm; oil 50 to 55 °C |
| TF-CN1048 EX | (14 + 11.8) → (6 + 5) µm, unequal sheets, after an anneal at 170 to 190 °C | 250 to 350 t on 1240 mm: 2.0 to 2.8 kN/mm `[computed]` | 400 to 600 m/min | 4.5 to 5.5 / 3.0 to 4.0 kgf/mm² (44 to 54 / 29 to 39 MPa `[computed]`) | Ra 0.05 to 0.06 µm, crown 0.06 mm; oil 50 to 55 °C; pinholes 1000 to 1500 per m² at 4.7 to 5.1 µm |
| TF-CN1011 EX | 2 × 14.5 → 2 × 6 µm (59 %) | 1400 kN, width not printed | 580 m/min | back 30 / front 45 N/mm² | oil 55 °C |
| the same, quoting a 2002 journal article | 2 × 13.5 → 2 × 6.5 µm (51.8 %) | above 1800 kN | 400 m/min | back 50 to 55 / front 35 N/mm² | oil 50 to 55 °C |
| TF-CN2016 EX | 2 × 14 to 2 × 15 → 2 × 6 to 2 × 6.5 µm | 2700 to 3100 kN, width not printed | 350 to 650 m/min | not printed | Ra 0.06 µm; oil 42 to 56 °C |
| TF-CN2017 EX | 6 to 9 µm on a 1850 mm mill | 1700 to 2900 kN over the route | 500 to 750 m/min | 25 to 60 N/mm² over the route | work rolls 260 mm; finishing Ra 0.06 µm for 6 to 6.5 µm, 0.073 for 7 µm, 0.085 for 9 µm; crown 44 per mille; the per-pass tables were not in the extract |
| TF-CN2022 EX | (12 + 14) → (4.5 + 5.5) µm, unequal sheets | not printed | not printed | entry at most 50 N/mm² | Ra 0.05 to 0.06 µm; doubling oil: base oil with 5 to 10 % additive, dripped between the sheets; pinholes 5000 to 7000 per m² at 4.5 µm and at most 200 per m² at 6 µm on the partner sheet |
| TF-CN1028 EX | four sheets, 4 × 12 → 4 × 4 µm | 250 to 350 t, width not printed | 600 to 700 m/min | 35 to 50 / 30 to 45 N/mm² | Ra 0.03 to 0.05 µm, crown 0.06 mm; oil 50 to 55 °C, additive 9 to 10 % |
| TF-EP136 EX (one gauge class up) | 2 × 27 → 2 × 13 µm, 8006, second doubled pass | 373 t on 1490 mm: 2.46 kN/mm `[computed]` | 686 m/min | 7.23 / 4.83 kgf/mm² (70.9 / 47.4 MPa) | not printed |
| the same | 2 × 55 → 2 × 27 µm, first doubled pass | 363 t on 1520 mm: 2.34 kN/mm `[computed]` | 582 m/min | 3.97 / 5.10 kgf/mm² (38.9 / 50.0 MPa) | not printed |

What these records have in common: reductions of 50 to 62 % on the doubled pass (67 % on the
four-sheet pass `[computed]`); speeds of 350 to 750 m/min, below the 800 to 1500 m/min of the
single-sheet passes before it; oil 50 to 55 °C, hotter than on the earlier passes; the smoothest
rolls of the route (Ra 0.03 to 0.06 µm for 6.5 µm and thinner); unwind tension above rewind tension
in most. TF-EP136 gives the reason for the speed: "at the thin foil gauges involved during the
doubling pass, control of tension and edge quality is important if strip
breakages are to be avoided". The patent PK-S2 / TF-EP136 also prints a set of forward slips (10,
15, 20, 25 and 25 % for the five passes 450 → 2 × 10.5 µm) in a table of pass times; they are the
patent's worked example, not stated as measured.

**Doubling oil and separation.** A release medium between the sheets is needed "so that the two
sheets can be separated"; too much of it causes "flecking and blisters"; mismatch of gauge or
flatness between the two sheets "can cause slippage between the sheets or even buckling", and "the
effect is more marked as the thicknesses of the sheets decreases" [TF-EP136 EX]. Amounts found: 5
to 15 ml per m² sprayed at doubling [TF-CN2025 EX]; base oil with 5 to 10 % additive [TF-CN2022 EX]
or with 5 to 15 % lubricating oil [TF-CN1048 EX]. Bright spots on the matt side from too little or
uneven doubling oil are already in the repository [PQF-PTP10 VP, PK-S7]. Separation and slitting
are a separate operation after the pass [TF-EP136 EX]; no source read gives a separation force, a
separating speed or a rule that sets a rolling parameter from it, beyond "wound tight" and the
unwinding-length limits of Part 1.

### 3.2 The roll gap at these gauges

- **The foil regime.** Below a critical gauge the plastic reduction happens in two short zones at
  entry and exit, separated by a zone in which the rolls are pressed flat and the strip does not
  slip [BT-S1 FT; TF-FLE25 EX]. Fleck and co-authors computed pressure and shape for entry gauges of
  140, 60, 48, 30, 20 and 13 µm at 50 % reduction on an 89 mm roll radius at friction 0.03
  [BT-S1 FT, repository row BT-V3], that is to an exit gauge of 6.5 µm `[computed]`. These are model
  results; the paper's one mill comparison is a pass 73 → 31 µm [BT-V2].
- **Stated validity of the published models.** Fleck et al.: homogeneous deformation and a constant
  Coulomb friction coefficient; elastic strip zones neglected, negligible above 10 % reduction
  [BT-S1 FT]. Le and Sutcliffe (2001): follows Fleck et al. but replaces the flat neutral zone by an
  explicit pressure equation from the sticking condition; one method for circular and for strongly
  deformed rolls; equal entry and exit tension act like a lower yield stress [BT-S4 AB, read here
  again as abstract]. Le and Sutcliffe (2002): with a mixed-lubrication model the load agrees
  reasonably with industrial mill trials for thin strip and foil; "for rolling of foil, forward slip
  is overestimated. This is greatly improved if a variation of friction through the bite is
  considered" [BT-S5 AB, read here again as abstract]. Sutcliffe and Montmitonnet (2001):
  conditions "typical of rolling aluminium foil from a thickness of 50 to 25 μm" [BT-S3 EX]. Dixon
  and Yuen (2003): a fast model with a circular arc, later extended to the deformed roll profile,
  for on-line roll force prediction; no foil validation in the abstract [BT-S19 AB]. Ren et al.
  (2017): experiment and finite elements show "a clear neutral zone" as the strip gets thinner; the
  elastic unloading zone can be ignored; a simplified Fleck-type model is "verified by the measured
  rolling force" [TF-REN17 AB; the material and gauges are not in the abstract]. None of these
  states a lower gauge limit of validity, and none read here shows a comparison with a measured
  pass ending below 13 µm.
- **What the tool's own second model does there.** It is a reduced form of Fleck et al. (guide
  10.3). Its published reference value is not a defined number (guide 10.2). At 8 µm its force
  rises from 4.35 to 15.47 kN/mm between friction 0.02 and 0.03 `[run: sweep8]`, an exponent of
  about 3.1 `[computed]`, in line with the exponent of about 3 the guide reports at 18 µm.

### 3.3 Minimum gauge

- **Stone.** `h_min = 3.58 µ D (1.15 σ_s − σ_p) / E`, with µ friction, D work roll diameter, σ_s
  yield strength, σ_p tension and E the roll modulus, as printed in a 2020 review [TF-REN20 EX]. A
  2021 preprint prints the same form [TF-WAN21 EX]. The tool's context value uses the mean flow
  stress less the mean tension without the factor 1.15 (`foil_bite.py:584`, tagged from memory
  there).
- **Corrections.** Mill experience contradicts the formula: strip on a mill with 300 mm rolls still
  took nearly 10 % reduction at a gauge far below Stone's value; one test series found the formula
  almost twice too high [TF-REN20 EX, citing Pawelski and Tateno]. Fleck: the earlier theories
  "all assumed that full slip occurs between the foil and rolls ... slip occurs over only a small
  portion of the
  contact region" [TF-FLE25 EX]. Xiao, Ren and Liu (2017) derive from the Fleck theory a
  "theoretical minimum" of the same form with 0.78 in place of 3.58, 22 % of Stone, and a
  "conditional minimum" that depends on the largest roll force the mill can give [TF-XIA17 CIT, as
  printed in TF-REN20 EX and TF-WAN21 EX]. Earlier work held that the load rises steeply but no
  minimum exists [TF-REN20 EX, citing Zhu].
- **For the scenario mill** (R 0.135 m, 185 MPa, 42 MPa tension) `[run: context; the formulas are
  the sources', the evaluation is mine]`: Stone as printed gives 23.6 µm at friction 0.03 and
  15.7 µm at 0.02; the 0.78 form gives 5.1 µm and 3.4 µm. With 250 MPa and a 240 mm roll the 0.78
  form gives 6.6 µm at 0.03 and 4.4 µm at 0.02. So by the newer formula a single sheet of 4 to 8 µm
  sits at or near the theoretical limit of a 240 to 270 mm roll for a friction of 0.02 to 0.03, and
  a doubled pass of twice that thickness does not. This matches the practice of Part 1.
- **What sets the practical lower limit.** Sources name, without a common number: the work roll
  diameter ("the smallest gauge of double-side bright foil depends mainly on the work roll diameter,
  usually not less than 0.01 mm"; one-side foil "can reach 0.004 mm") [TF-SMM21 VP]; the roll force
  the mill can give [TF-REN20 EX]; pinholes and strip breaks, which rise as the gauge falls
  [BT-S40 AB, read here; TF-SMM25b VP]; and the fall of elongation in doubled foil
  [TF-CBEA23 VP]. A mill builder's list gives "1 × 12 µm or 2 × 6 µm" as a battery finishing mill's
  minimum [BF-S25].

### 3.4 Friction and lubrication

- The published foil lubrication model is for 50 → 25 µm: film ratio 0.22 to 1.76 over 5 to 40 m/s
  [BT-S3 EX]. No source read gives a film thickness, a film ratio or a friction coefficient for a
  pass ending below 13 µm. The tool's inlet film formula gives 0.156 µm and a film ratio of 0.62
  for 12.1 → 7 µm at 10 m/s with the scenario's roughness `[run: side]`; with finishing rolls of Ra
  0.03 to 0.06 µm [Part 3.1] the ratio would be higher `[derived]`.
- Practice moves three things on the thinnest passes: smoother rolls, hotter oil (50 to 55 °C) and
  more additive (9 to 10 % on a four-sheet pass, 15 to 18 % ester for 8 µm battery foil) [TF-CN1028
  EX, TF-CN1216 EX]. One patent removes the acid additive and holds the per-pass reduction at 58 %
  or less to keep the film from breaking [TF-CN2016 EX].
- A thesis on the 2 × 6.5 µm product describes web breaks and surface marks on the final pass
  against film strength and film thickness (its own curve) and reports a 75 % fall in strip breaks
  over three years with filtration and settings [PK-S16 FT, summary read here].
- Friction varying through the bite is needed to bring model forward slip down to measured values
  on foil [BT-S5 AB].

### 3.5 Pack rolling mechanics

- **Why doubled.** "Firstly the increase in effective strip thickness reduces the effect of elastic
  flattening of the rolls, allowing thinner foil to be produced. Secondly, by rolling two sheets at
  once there is a doubling in productivity on the final time-consuming pass" [BT-S28 EX, read
  here].
- **The matt side.** Shear bands that start at weak grains and run at 45° through both sheets
  roughen the interface; fine grains give a smoother matt side [BT-S28 EX]. The first models treat
  the pack as one piece of metal and take the mid-plane as the matt surface; the later model has
  two sheets with friction between them and shows "relative displacement between the two sheets at
  their interface" [TF-UTS05 EX]. The matt side is rougher the lower the friction between the
  sheets while that friction is below 0.1, and the effect levels off above 0.1 [TF-UTS05 EX and
  the review sentence quoted on its page; TF-NIE24 EX]. One paper says doubled foil needs "a
  small reduction per pass, usually less than 40 %" to keep the sheets from bonding [TF-NIE24 EX];
  the industrial records of 3.1 run at 50 to 62 % with doubling oil. Roughening is "insensitive
  to changes in both the friction on the roll surface and the roll diameter" in experiments
  [TF-UTS05 EX, citing
  earlier work].
- **Measured matt roughness.** 8xxx foil, two doubled passes: matt Ra 0.45 to 0.46 µm at 18 µm and
  0.57 to 0.58 µm at 10.5 µm, against 0.24 to 0.25 µm on the bright side at both gauges; 8006 at
  13 µm: matt Ra 0.54 to 0.62 µm with Rz up to 12.9 µm [TF-EP136 EX, Tables 4 and 6]. An Rz of
  several micrometres on a sheet of 6 µm is the reason the matt side matters for strength and
  pinholes `[derived]`.
- **Consequences named.** The matt roughness "may be associated with a reduction in strength and
  the formation of pinhole defects" [TF-NIE24 EX]; a pinhole forms where a bright-side oil pit
  meets a matt-side pit [PQF-SHEN18 AB]; a pinhole in pack-rolled 6.35 µm foil shows a hole in one
  sheet and a bump in the other [TF-ICAA EX]; with a partner sheet thicker than 7 µm the pinholes
  of a 4.5 µm sheet "increase several times" and breaks increase [TF-CN2022 EX].
- **One strip of twice the gauge.** No source read states or tests this treatment for the roll
  force. For a symmetric pack with no slip between the sheets the mid-plane carries no shear, so a
  slab model of one strip of twice the gauge is exact for it `[derived, as in
  what-else-to-simulate.md]`. It fails where the sheets slip against each other (unequal gauge or
  hardness, the published 14 + 11.8 µm and 12 + 14 µm packs), where the interface roughens and
  takes up thickness, and for everything that is per sheet: the matt surface, pinholes, the tension
  each sheet carries when their gauges differ, and heat, since each sheet touches a roll on one
  side only `[derived]`.

### 3.6 Pinholes against gauge

| Gauge | Limit or level | Source |
|---|---|---|
| 4.5 µm | at most 8000 per m² (vendor); at most 40 per dm² (producer); 5000 to 8000 per m² achieved in a patent | TF-NOS VP; TF-AMC VP; TF-CN2022 EX |
| 5 µm | at most 4000 per m²; 1000 to 1500 per m² achieved at 4.7 to 5.1 µm | TF-NOS VP; TF-CN1048 EX |
| 4.0 to below 6.0 µm | by agreement | TF-GB3198 EX, Table 8 |
| 6.0 µm | 500 / 1000 / 1500 per m² by grade; at most 300 per m² for cartons | TF-GB3198 EX; TF-ASE VP |
| above 6.0 to 6.5 µm | 400 / 600 / 1000 per m² | TF-GB3198 EX |
| above 6.5 to 7.0 µm | 150 / 300 / 500 per m² | TF-GB3198 EX |
| 7 µm | average 423, maximum 1584 per m² (a North American producer's table) | TF-MUR06 EX |
| above 7.0 to 9.0 µm | 100 / 150 / 200 per m² | TF-GB3198 EX |
| 8 µm battery foil | 15 / 20 / 30 per m² ("10 µm and below"); 20 per m² (8 to 10 µm) | BF-S2; BG-G3 |
| above 9.0 to 12 µm | 20 / 50 / 100 per m² | TF-GB3198 EX |
| above 12 to 18 µm; above 18 to 20 µm | 10 / 30 / 50; 3 / 20 / 30 per m² | TF-GB3198 EX |

The count rises by about a factor of two per half micrometre below 6 µm in the vendor table, and
battery foil at 8 µm is held to a count ten times lower than packaging foil of the same gauge. A
producer's talk calls 1000 pinholes per m² "typical ... for thin foil" and shows that a laminate
with them still has a low oxygen transmission [TF-SCH22 EX; TF-MUR06 EX]. Causes named: inclusions
of 10 to 70 µm from the melt, filter aid from the rolling oil and dust [TM-LB15 EX, read here
again]; rolling-oil particles above 10 µm and hydrogen [WE-LI10 AB]; centre-line segregation of
cast-rolled stock [TF-ICAA EX]. Melt filtration cut one plant's count from 70 to below 18 and then
below 1 per 10⁴ m² on thicker pouch foil [TM-LB15 EX]. No source predicts a count from mill
settings (unchanged from `what-else-to-simulate.md`).

### 3.7 Gauge and flatness measurement and control

- **Gauge.** X-ray transmission gauges are the foil mill standard. One supplier's foil-mill gauge:
  typical range 12 µm to 0.4 mm "but not limited to"; statistical noise 0.1 % at 10 ms, "not better
  than ±0.10 µm" (2 sigma); linearity 0.05 %, not better than ±0.075 µm; time constant 5 or 10 ms
  [TF-IMS VP]. Another: ±0.1 % of the measured value, range from 2 µm [TF-EMG VP]. A noise floor of
  ±0.10 µm is ±1.25 % of 8 µm, ±1.7 % of 6 µm and ±2.2 % of 4.5 µm `[computed]`; against a
  customer tolerance of ±2 % at 8 µm (±0.16 µm) the gauge itself uses most of the band
  `[derived]`. On a doubled pass the gauge reads both sheets together `[derived]`; the referee
  method for average thickness is weighing [PK-S10; TF-GB3198 EX, clause 4.2.3].
- **Control.** In closed gap the gauge is trimmed by tension and set by speed [PK-S1, PK-S4; guide
  3.2]; one foil mill uses constant force on the doubled pass [PK-S28]. A producer reports ±0.08 µm
  at 8 µm on a six-high mill with shapemeter control [TF-SMM25a VP, a statement]. One cell-side
  figure: thickness within ±0.5 µm below 10 µm as the difficulty threshold, ±2 % asked
  [TF-SMM25b VP].
- **Flatness.** Battery foil is judged off line: 50 m on a table at 0.6 to 0.8 kgf/mm², highest
  minus lowest point within 5 mm per width zone [TF-SMM25b VP]. For 8 µm one patent sets a target
  curve of 12 to 15 N/mm² and reports the "soft bar" winding defect as the main shape problem,
  solved with a soft flattening roll of 75 to 80 Shore [TF-CN1216 EX]. Tension lines appear below
  15 µm at a spacing of 5 to 20 mm and get stronger as the foil gets thinner; lower tension makes
  them wider [TF-SMM25b VP]. No finished-foil flatness limit in I-units was found for the packaging
  products (unchanged from `product-requirements-foil.md`).

### 3.8 Strip breaks

Breaks and pinholes both rise as the gauge falls, on foil of 7 to 75 µm from cast-rolled 1200
[BT-S40 AB]. At 9 to 10 µm battery foil pinholes begin to cause breaks in rolling and in the cell
maker's calendering [TF-SMM25b VP]. Worn rolls caused "repeated breaking" in a doubled pass to
10.5 µm [TF-EP136 EX]. One producer states a break rate below 0.5 % at 8 µm, basis not given
[TF-SMM25a VP]. No break rate against a mill setting was found.

### 3.9 Open data to check a model against

The repository's benchmark list (gap study, Appendix A) has no pass ending below 15 µm with a
measured force: BT-V1 and BT-V3 are model results (20 → 15 µm and thinner), BT-V2 is a measured
73 → 31 µm pass with the roll radius not stated, BT-V4 is a model result for 50 → 25 µm.

New beyond those:

| Record | Ends at | Has | Lacks |
|---|---|---|---|
| TF-CN1207 EX, single sheet | 8 µm | gauges, force range, speed range, unwind tension range, oil temperature and viscosity, roll diameter, roughness, crown, alloy, product strength | width, rewind tension, forward slip; ranges, not one operating point |
| TF-CN1048 EX, doubled, unequal sheets | 6 + 5 µm | gauges, force range, width, speed range, both tensions, roughness, crown, oil temperature, anneal before the pass | roll diameter, forward slip, flow stress |
| TF-EP136 EX, doubled | 2 × 13 µm (and 2 × 27 µm) | gauges, average force, width, average speed, both tensions, alloy; matt and bright roughness | roll diameter, forward slip, flow stress |
| TF-CN1011 EX, doubled | 2 × 6 µm (and 2 × 6.5 µm quoted) | gauges, force, speed, both tensions, oil temperature | width, roll diameter, slip |
| TF-CN2016 EX, TF-CN1028 EX | 2 × 6 to 2 × 6.5 µm; 4 × 4 µm | force range, speed range, roughness | width, roll diameter, slip |

Together with PK-S16 and PQF-CN102 this makes seven doubled passes and one single-sheet pass with a
printed force. Two carry a width. None carries roll diameter, width and force together, and none
carries a measured forward slip. They can bound a model (is the force within a factor of two for a
plausible friction?). They cannot validate one.

### 3.10 What is not published

Stated plainly, from the searches of this note and of the earlier ones:

- A roll-gap model of two sheets with an interface that gives roll force, torque or slip.
- Any test of the "one strip of twice the gauge" treatment against a measured force.
- A measured forward slip, torque or pressure distribution for a pass ending between 4 and 8 µm.
- A complete pass record in this range: gauge, reduction, force, width, roll diameter, speed, both
  tensions and slip in one place.
- A friction coefficient, film thickness or friction-against-speed curve for aluminium foil in
  kerosene below 13 µm.
- A flow curve of a foil alloy at the strains and strain rates of these passes; a hardness or
  strength of doubled stock after the intermediate anneal some routes use.
- The friction between two foil sheets with doubling oil, as a number.
- A pinhole count or a break rate as a function of mill settings.
- A lower validity limit stated by the authors of any foil roll-gap model.
- A gauge-control or flatness-control performance figure for 6 to 8 µm from a measurement series
  (only producers' single statements).
- The radial stiffness of a wound coil of doubled, oily foil; a separation force.
- A product standard for battery foil below 8 µm, or for plain capacitor foil below 6 µm other
  than "by agreement".

---

## Part 4. What to build

Two questions, kept apart:

- **(S) Single-sheet passes down to about 8 µm and a little below.** Serves: thin battery
  collector foil (Part 1.5). A roll-gap model that reaches there exists in the tool (the reduced
  half-space model) and is switched off by default; the default model stops near 11 µm at the demo's
  friction. The gap is reach, friction and a force range to judge by.
- **(D) A doubled last pass to 4 to 7 µm per sheet.** Serves: converter foil, aseptic carton foil,
  cigarette liner, plain capacitor foil, and a one-side-bright battery foil if it comes (Part 1.1 to
  1.5). Nothing is modelled; every part of the tool stops one pass early.

**(D) is the larger gap**: no model against a model that exists, five product families against
one, and no published mechanics for the interface. **(S) comes first** all the same, because as one
strip a doubled pass to 2 × 4 to 2 × 7 µm is a pass ending at 8 to 14 µm, the gauge range that (S)
opens, and because the owner's lead product is on the (S) side `[derived]`.

Size: **small** = days to two weeks inside existing modules; **medium** = a specification with two
to four packages; **large** = a phase or a new solver.

### 4.1 Ranked list

| Rank | Item | Kind | Question | Products served (Part 1) | Size |
|---|---|---|---|---|---|
| 1 | Say what is and is not supported at 4 to 8 µm; correct the range errors; complete the catalogue | honest marking; rules from published limits | S and D | all | small |
| 2 | Roll gap for single-sheet passes from 12 to 6 µm | extension of a range | S | thin battery foil; base of rank 5 | medium |
| 3 | Friction for thin passes from a mill log, with the roll-kiss share | part of the replay phase | S and D | all | inside the replay phase |
| 4 | A force range by gauge to judge thin passes by | rule from published records | S and D | all | small |
| 5 | The doubled last pass as one strip of twice the gauge, through set-up check, recipe and app | new use of an existing model, on a stated assumption | D | converter, carton, liner, capacitor foil | medium |
| 6 | Rule rows for the doubled pass | rules from published practice | D | the same | small |
| 7 | Gauge measurement at these gauges in the gauge budget | extension | S and D | thin battery foil first | small |
| 8 | Flow stress for thin foil routes | extension of data; an anneal step in a route | S and D | all | small to medium |

### 4.2 The items

**Rank 1. Marking, range errors, catalogue (small).**

- *Adds.* (a) One sentence per pass in the foil block and in the set-up check's model-range row
  that states the three cases: roll gap from the default foil model; roll gap only from the second
  model, unvalidated; no roll gap. Today a refused 8 µm pass reads as an ordinary model failure and
  is not tied to gauge. (b) Guide 3.3 and 10.1 and register rows `L-BITE-12` and `L-BITE-13` say
  "accepts an exit gauge down to 8 um"; add that at the demo's friction the default model's solved
  range ends near 11 µm. (c) The recipe accepts a product gauge of 8 µm (closed bound), since the
  catalogue's battery foil starts there. (d) The GB/T 33143 pinhole band stops at the standard's
  8 µm. (e) The GB/T 3198 pinhole table from the standard's own text: add "above 6.0 to 6.5 µm",
  "above 12 to 18 µm", "above 18 to 20 µm" and "4.0 to below 6.0 µm: by agreement"; move 6.5 µm
  itself to the band that ends there; change the read tag from a third-party transcription to an
  extract of the standard. (f) Two catalogue entries:
  plain capacitor foil and aseptic carton foil; the battery entry's single-sheet span and
  schedules extended with the 8 µm records.
- *Touches.* `band_diagnosis.py` (foil block text), `setup_check.py:793`, `recipe_search.py:307`,
  `band_plain.py:3380`, `band_products.py` (pinhole tables, products), `docs/limitations.md`,
  guide.
- *Published basis.* TF-GB3198 EX; BF-S1; TF-AMC VP; TF-ASE VP; TF-CN1207 EX; TF-STD25 VP.
- *Check.* `tf_checks.py` sections `engine`, `recipe`, `pinholes` rerun and read differently.
- *Needs from a mill.* Nothing.
- *Out of scope.* Changing any model result.

**Rank 2. Roll gap for single-sheet passes from 12 to 6 µm (medium).**

- *Adds.* Under `bite_model: 'auto'` the reduced half-space model becomes the second fallback
  where the default foil model refuses a pass below 20 µm (today `auto` never falls back to it).
  Its guard moves from 8 µm to where it converges, with every result below 8 µm marked "below every
  published check". Its cold start no longer depends on the default model solving (the friction
  continuation it already has is the route), which removes the refusal at 4 µm seen in the probe or
  turns it into a stated limit. Each thin result is shown at two friction values, as the set-up
  check already does for speed (`L-SET-11`), because one friction value is not known to a factor of
  two. The cost is known: a cold solve takes 1 to 2 s and the full lean state 35 s at 8 µm
  `[run: sweep8, engine]`.
- *Touches.* `halfspace_bite.py` (start, guard), `chatter.py:128`, `band_diagnosis.py` (fallback
  order, flags), `recipe_search.py` (nominal solves), tests.
- *Kind.* Extension of a range of an existing model.
- *Published basis.* BT-S1 FT (the model), its computed cases to 13 µm entry at 50 % [BT-V3];
  TF-REN17 AB (a neutral zone confirmed by experiment and finite elements on ultra-thin strip).
- *Benchmark.* Internal: load continuity across 8 µm, grid convergence, the work identity it
  already checks. Published: the BT-V3 curves at entry 13 and 20 µm (model against model, to be
  digitised); TF-CN1207 as a bound (3000 to 4500 kN, width unknown).
- *Needs from a mill.* For any claim: one pass at 8 to 10 µm with roll force, strip width, work
  roll diameter, roll and strip speed (their ratio is the slip), both tensions.
- *Out of scope.* The longitudinal elastic equations of Fleck et al. (stress inside the no-slip
  zone); friction varying through the bite (rank 3 fits one value; the published remedy for slip
  [BT-S5 AB] needs a lubrication model inside the bite, which is a new solver without data to
  check).

**Rank 3. Friction for thin passes from a mill log (inside the replay phase).**

- *Adds.* In the replay and calibration phase already proposed: thin passes are the ones where it
  cannot be skipped. Back friction out of roll force and of forward slip on each thin pass, with
  the roll stack's kiss share taken off the load cell reading first where the stack says the rolls
  touch (the caution of [TM-LA36 FT] quoted in `what-else-to-simulate.md` 3.1). Store one friction
  per pass and gauge class.
- *Touches.* `band_process.py:2619`, `:2380` (existing inversions), `band_roll_stack.py` (kiss
  share), the replay modules to come.
- *Published basis.* As rank 1 of `what-else-to-simulate.md`; BT-S5 AB for what force and slip
  together show on foil.
- *Benchmark.* None for foil; the steel pilot-mill table for the routine (TR-BOE20).
- *Needs from a mill.* A coil log of a thin pass, as rank 2.
- *Out of scope.* A friction law from first principles for these gauges.

**Rank 4. A force range by gauge (small).**

- *Adds.* The single range 0.9 to 2.3 kN/mm is replaced by a short table of published forces per
  width by exit gauge and by single or doubled, each row with its source and what it lacks: 12 to
  30 µm single from the two trade pages; 8 µm single 3000 to 4500 kN, width not printed; doubled
  2.0 to 2.8, 2.46 and 3.3 to 5.8 kN/mm. The credibility mark then reads "inside, above or below
  the published records for this gauge class", and says how many records that is.
- *Touches.* `band_diagnosis.py:2817`, `:3779`; `setup_check.py:793`.
- *Published basis.* Part 3.1 of this note.
- *Needs from a mill.* Nothing; the plant's own forces replace it after rank 3.
- *Out of scope.* A fitted force formula.

**Rank 5. The doubled pass as one strip of twice the gauge (medium).**

- *Adds.* A doubled last pass is solved as one strip of twice the entry and exit gauge at the
  entered tensions (stresses), with rank 2's roll gap. The set-up check keeps the pass and fills
  its rows as "model output on the one-strip assumption, not validated": force, torque, power, mill
  limits, pass heating split over two sheets, reel tensions at twice the cross-section. The recipe
  proposes the doubled pass instead of stopping before it. Per-sheet rows (troughs, wrinkle rule,
  tolerance, pinholes) use the single-sheet gauge. Unequal sheets are entered as two gauges and
  solved at their sum, marked as outside the symmetry argument. This is rank 7 of
  `what-else-to-simulate.md` carried through the three places that stop today.
- *Touches.* `setup_check.py:3604` and the `DOUBLED` treatment, `reject_register.py:531`,
  `recipe_search.py:457`, `band_plain.py:3409`, `band_survey.py`, the report.
- *Kind.* New use of an existing model on a stated assumption.
- *Published basis.* None states the assumption (Part 3.5). The matt-surface models first take the
  pack as one piece [BT-S28 EX] and then show slip at the interface [TF-UTS05 EX].
- *Benchmark.* The records of Part 3.1 as bounds: with roll radius 0.135 m assumed, the one-strip
  model gives 1.21 to 2.24 kN/mm (180 MPa) and 2.00 to 3.95 kN/mm (220 MPa) at friction 0.03 to 0.04
  against 2.46 kN/mm for 2 × 27 → 2 × 13 µm, and 1.5 to 3.3 kN/mm at friction 0.03 (120 to 150 MPa)
  against 2.0 to 2.8 kN/mm for (14 + 11.8) → (6 + 5) µm `[run: doubled]`. Radius and flow stress
  are assumed in both, so this is "not contradicted", no more.
- *Needs from a mill.* One doubled pass with force, width, roll diameter, speeds and tensions; the
  hardness of the stock entering it.
- *Out of scope.* A two-sheet solver with an oiled interface: no published force model, no friction
  value for the interface, no data to check, and for a symmetric pack it would change the matt
  surface and not the force `[derived]`. Four-sheet rolling [TF-CN1028 EX, TF-BOR24 VP]. Separation
  and slitting.

**Rank 6. Rule rows for the doubled pass (small).**

- *Adds.* Rows in the reject register and the recipe rules, each labelled as a rule: reduction of
  the doubled pass against the published 50 to 62 %; speed against the published 350 to 750 m/min;
  finishing roll roughness against Ra 0.03 to 0.06 µm; mismatch of the two entry gauges (the
  published cause of slip and buckling between the sheets [TF-EP136 EX]); partner sheet at most
  7 µm for a 4.5 µm sheet [TF-CN2022 EX]; matt-side roughness as a published level (Ra 0.45 to
  0.62 µm) with the direction of grain size and interface friction [TF-EP136 EX, TF-UTS05 EX];
  doubling oil amounts; pinhole limits of Part 3.6 by gauge and product.
- *Touches.* `reject_register.py`, `recipe_rules.py`, `band_products.py`.
- *Needs from a mill.* Nothing; the plant's own windows replace the published ones.
- *Out of scope.* Predicting matt roughness or a pinhole count (a grain-level finite-element
  model, no data in mill variables).

**Rank 7. Gauge measurement in the gauge budget (small).**

- *Adds.* An absolute noise term of the thickness gauge in micrometres (default the supplier's
  ±0.10 µm at 2 sigma [TF-IMS VP], marked as a vendor value) beside the model's disturbances, so
  that at 8 µm and ±2 % the budget shows how much of the band the measurement uses. On a doubled
  pass the reading is the two sheets together, and the row says that the tolerance per sheet is
  then judged by weight.
- *Touches.* `setup_targets.py:420`, `band_sensors.py:230`.
- *Needs from a mill.* The gauge's own noise figure.
- *Out of scope.* A gauge calibration or alloy compensation model.

**Rank 8. Flow stress for thin foil routes (small to medium).**

- *Adds.* The hardening schedule accepts an anneal step inside a route (some routes anneal before
  the doubled pass at 170 to 190 °C [TF-CN1048 EX] or after roughing at 210 °C [TF-CN1207 EX]);
  the catalogue's assumed 180 MPa for the doubled products is replaced by a sourced span or marked
  per alloy; the strength of thin hard battery foil (at least 260 to 280 MPa as product [TF-CN1207
  EX, TF-GNE25 VP]) is offered as the upper end for its last pass.
- *Touches.* `band_products.py:8521`, the hardening section of `band_process.py`.
- *Needs from a mill.* Tensile tests of the stock before the last two passes.
- *Out of scope.* Rate and temperature dependence inside the bite (no data above 1e-2 per second,
  `band_process.py:786`).

### 4.3 Where it fits against the phases already proposed

| Proposed phase (`what-else-to-simulate.md`) | Thin-foil items | Why |
|---|---|---|
| Small items | ranks 1, 4, 6, 7 now | They change no model result and remove statements that read as support the tool does not have. |
| Replay of a logged coil and calibration | rank 2 **before** it; rank 3 **inside** it | A thin pass cannot be replayed without a roll gap that solves at the plant's friction; and the roll gap is not usable without the friction the replay fits. |
| "Improve this set-up" | nothing new; it inherits rank 2 | The search reads the same roll gap. |
| Roll and coolant plan | nothing new | It rests on the roll thermal chain, which needs the bite heat of rank 2 for thin passes. |
| After the replay phase | rank 5, then rank 8 | The doubled pass as one strip is worth showing only with a fitted friction; `what-else-to-simulate.md` reached the same order. |

### 4.4 Questions for the owner, each with the default I would take

1. **Which of the two questions is the plant's?** Single-sheet battery foil at 8 to 10 µm, doubled
   foil at 6 to 7 µm, or both. *Default:* single sheet first, doubled second.
2. **Is the plant's thinnest battery foil two-side bright (single sheet) or one-side bright
   (doubled)?** *Default:* two-side bright, single sheet, as the product is sold today
   [TF-CBEA23 VP].
3. **Work roll diameter and strip width of the finishing mill, and can one coil log of a pass
   ending at 10 µm or below be had** (force, roll and strip speed, both tensions, gauge)?
   *Default:* 240 to 280 mm rolls as published; no log, so every thin result stays marked
   unvalidated and shown at two friction values.
4. **May the second foil model become the fallback where the default refuses?** It changes no
   existing demo result, only passes that have none today. *Default:* yes.
5. **How far down should single-sheet results be given?** *Default:* to where the model converges,
   marked "below every published check" under 8 µm; no result below 6 µm single sheet until a log
   exists.
6. **Is "one strip of twice the gauge" acceptable as a marked estimate for the doubled pass?**
   *Default:* yes, after the replay phase, as an estimate with a friction range and never as a
   margin verdict.
7. **Add plain capacitor foil and aseptic carton foil to the catalogue?** *Default:* yes, as
   vendor-level entries.
8. **Which pinhole limit should a battery foil below 8 µm show?** *Default:* none ("no standard
   band below 8 µm"), with the customer's limit to be entered.

---

## Part 5. Looked for and not found; not verified

Search was by technical topic only; no plant, company, person or project name was used.

- A roll-gap model of a doubled pass with an interface, or a test of the one-strip treatment. Terms:
  pack rolling double rolling aluminium foil model two sheets interface friction. Confirms the
  earlier "not found" of the gap study and of `what-else-to-simulate.md`.
- A measured forward slip or torque for a pass ending at 4 to 8 µm. Terms as above and the Chinese
  terms for double-zero foil, doubled rolling, rolling force, tensions, work roll diameter.
- A statement of a lower gauge limit by the authors of a foil roll-gap model.
- A tonnage for plain capacitor foil, for carton foil or for cigarette foil alone.
- A product standard for battery foil below 8 µm. Not searched beyond what the catalogue holds;
  whether a newer edition extends the range was not checked.
- EN 546 parts were not read again; their numbers are the repository's.

Not verified:

- The roll stack and its roll-kiss onset on a thin pass were not run (cost on a shared machine); the
  statement that it needs a roll gap is from the code.
- The full diagnosis path and the set-up check section (`setup_check` with per-pass states and
  sensitivities) were not run on a thin pass; one attempt on the set-up demo exceeded 100 s and was
  stopped. The lean set-up path was run.
- The patents were read as extracts returned by the search tool, not as full documents; tables not
  in the extract are named as such. Their numbers are claims of the applicants.
- The strip width of the 8 µm single-sheet record; the roll diameter of every doubled record.
- Market figures are from trade publishers and a market-research page; none was checked against
  the association statistics they cite.
- The BT-V3 curves at 13 and 20 µm entry were not digitised.

---

## Part 6. Where this reading contradicts or qualifies the repository's documents

| Where | What it says | What I found |
|---|---|---|
| Guide 3.3 and 10.1; `L-BITE-12`, `L-BITE-13` | the foil model "accepts an exit gauge down to 8 um"; between 8 and 20 µm it gives numbers | true of the guard; on the demo mill at friction 0.03 it refuses 13.8 → 8, 12 → 8 and 10.7 → 8 µm, and at 42 % its solved range ends at 11 µm `[run: sweep8]` |
| `band_products.py:2945`, `single_sheet_gauge_m` | single-sheet battery foil 9 to 20 µm [BF-S18] | 8 µm two-side bright is in volume production and has a published set-up [TF-STD25 VP, TF-CN1207 EX]; the entry's own `common_gauges` already says so [BF-S21]. The product check therefore flags an 8 µm single-sheet pass as below the published range |
| `band_products.py:7352`, GB/T 33143 pinhole band "up to 10 µm" | open at the lower end | the standard's scope starts at 8 µm [BF-S1]; the lookup answers at 4 to 7 µm `[run: pinholes]` |
| `band_products.py:7340`, GB/T 3198 pinhole table | "not covered: below 6.0 µm; between 6.0 and 6.5 µm; between 12 and 20 µm (not in the transcription)"; read tag V | the standard's Table 8 has "above 6.0 to 6.5 µm: 400 / 600 / 1000", "above 12 to 18 µm: 10 / 30 / 50", "above 18 to 20 µm: 3 / 20 / 30" and "4.0 to below 6.0 µm: by agreement" [TF-GB3198 EX]. The other bands agree, with one exception: the tool's band "6.5-7 µm" includes 6.5 µm and returns 150 / 300 / 500 there `[run: pinholes]`, while in the standard 6.5 µm is the upper end of the band above it (400 / 600 / 1000) |
| `recipe_search.py:307`; `band_plain.py:3380` | product gauge above 8 µm | excludes the 8 µm of the catalogue's own battery foil |
| `products-packaging-foil.md` and the catalogue, PK-S2 | read for the two schedules and their speeds | the European member of the same patent family also prints a trial table with load, width, speed and tensions for two doubled passes and a roughness table for the matt and bright sides [TF-EP136 EX]; not in the catalogue |
| `what-else-to-simulate.md` finding 7 | the doubled pass as one strip: 0.8 to 5.7 kN/mm for friction 0.02 to 0.04 against 3.3 to 5.8 published | reproduced (0.84 to 5.66 kN/mm at 150 MPa) `[run: doubled]`; two more records with width now exist, and at friction 0.01 the default model refuses the PQF-CN102 pass, so the estimate needs rank 2 first |
| `foil_bite.py:584` | Stone's formula "from memory", with flow stress less mean tension | printed in two sources read here with 1.15 times the yield strength less the tension [TF-REN20 EX, TF-WAN21 EX]; the coded value is 15 % lower at the scenario's inputs `[run: context]` |

---

## Sources

### Existing ids used (not searched again; tag is the level read in the report that owns the id unless "here")

BF-S1, BF-S2, BF-S14, BF-S18, BF-S21, BF-S25, BF-S36, BF-S37 (`products-battery-foil.md`); BG-G3
(`battery-foil-grades-by-gauge.md`); PK-S1, PK-S2 FT, PK-S3, PK-S4, PK-S7, PK-S8, PK-S9, PK-S10,
PK-S14, PK-S18, PK-S21, PK-S22, PK-S24, PK-S25, PK-S28, PK-S30, PK-S32, PK-S33
(`products-packaging-foil.md`); PK-S16 FT (thesis; **summary pages read here**:
https://opus.lib.uts.edu.au/bitstream/10453/44028/13/02Whole%20part%202.pdf); PQF-YST846 EX,
PQF-YST846V VP, PQF-EN5464 EX, PQF-CN102 EX, PQF-PTP10 VP, PQF-SHEN18 AB
(`product-requirements-foil.md`); HX-S39 (`products-heat-exchanger-litho.md`); BT-S1 FT, BT-S3 EX,
BT-S4 AB (**abstract read here**), BT-S5 AB (**abstract read here**), BT-S19 AB (**abstract read
here**), BT-S28 (EX there and **EX here**, the introduction and conclusions of the publisher
preview), BT-S40 AB (**abstract read here**), BT-S47 VP (**read here**), rows BT-V1 to BT-V4
(`gap-bite-tribology.md`); TM-LA36 FT, TM-LB15 (EX there and **EX here**)
(`gap-thermal-material-dynamics.md`); TR-BOE20 FT (`transitions-models-and-open-data.md`); WE-LI10
AB and the computed doubled-pass values (`what-else-to-simulate.md`); limitation rows `L-...` =
`docs/limitations.md`; guide = `docs/band-diagnosis.md`.

### New sources (`TF-`)

| id | Citation | URL | Read |
|---|---|---|---|
| TF-GB3198 | GB/T 3198-2020, Aluminium and aluminium alloy foils (Chinese text, a copy on a food-contact information site) | https://www.foodcontactscience.com/uploads/20230517/1a7d21c14a7d15e5b723fcb613cd09c4.pdf | EX (long: foreword, scope, Tables 1 to 9 and 12, clauses 3 to 5 and 8, annex A) |
| TF-AMC | "Capacitor and electronic foil", a producer's product sheet (2017 copy on a distributor site) | https://www.daco.fi/wp-content/uploads/2017/07/INT-APKRE_PB_CAPACITOR_ELECTRONIC_FOIL-lowres.pdf | VP (the sheet as returned) |
| TF-NOS | "1235 capacitor aluminum foil", a vendor page with a specification table | https://www.nosindametal.com/1235-capacitor-aluminum-foil-product/ | VP |
| TF-SAM | "Aluminium foil for electrical capacitor", a producer page (4.5 to 6 µm, 1235) | https://www.sama-al.com/eng/business/foil/capacitor | VP |
| TF-V1235 | "1235 aluminum foil", a vendor page with gauge and width by use | https://www.alucnfactory.com/products/foil/1235 | VP |
| TF-V8BF | "8 micron battery foil", a vendor page | https://www.ysaluminummill.com/aluminum-foil/thin-gauge-aluminum-foil/8-micron-battery-foil.html | VP |
| TF-ASE | "Aseptic packaging", a producer page (6 and 6.3 µm) | http://chinalcofoil.com/product/Aseptic-Packaging.html | VP |
| TF-EP340 | EP 3409462 B1, Laminated packaging material, packaging containers manufactured therefrom | https://patents.google.com/patent/EP3409462B1/en | EX (background, paragraphs 0085 to 0088, 0124) |
| TF-EAFAT | "Tobacco", a foil rollers' association page | https://www.alufoil.org/tobacco | VP |
| TF-LIN24 | "Structural comparison of different inner lining paper products" (2024-10-15), a liner maker's page | https://shinerinc.com/page160.html | VP |
| TF-LIN26 | "Cigarette packaging materials: paperboard, foil, inserts and outer cartons", a packaging vendor's article | https://www.wellpaperbox.com/news/cigarette-packaging-materials-paperboard-foil-inserts-and-outer-cartons/ | VP |
| TF-OCT17 | "To know more about cigarette aluminum foil paper" (2017), a packaging vendor's page | https://www.octpak.com/cigarette-aluminum-foil-paper-knowledge/ | VP |
| TF-STD25 | "8 µm double-side bright battery foil reaches volume production" (2025-02-24), a national science daily, on a government portal (in Chinese) | https://www.ncsti.gov.cn/kjdt/kjrd/qtrd_kjrd/202502/t20250224_196577.html | VP (news; read in full) |
| TF-SMM25a | "Rolling ultra-thin lithium battery aluminum foil is 'the art of microns'" (2025-04-10), a metals market publisher | https://news.metal.com/newscontent/HLCOA7XILHMT2NCVXV6R4POOUTMRO25IO3RFYGA-aice-expert-insights-rolling-ultra-thin-lithium-battery-aluminum-foil-is-the-art-of-microns | VP (extract) |
| TF-SMM25b | Report of a conference talk on rolling and properties of ultra-thin battery foil of 10 µm and below (2025-04-16; in Chinese), the same publisher | https://news.smm.cn/news/103277336 | VP (long extract) |
| TF-SMM21 | "New development of aluminum foil for lithium-ion battery" (2021-11-16), the same publisher, from a non-ferrous metals daily | https://news.metal.com/newscontent/101665499/new-development-of-aluminum-foil-for-lithium-ion-battery | VP (extract) |
| TF-CBEA23 | Report of a talk on the state and trend of battery foil production (2023-11-30; in Chinese), a battery industry site | http://www.cbea.com/cbis2307/202311/612789.html | VP (long extract) |
| TF-GNE25 | "Power battery aluminum foil enters the 6 µm era" (2025-05-31), a vendor's news page | https://www.aluminumfoilchina.com/news/power-battery-aluminum-foil-enters-the-6-m-era-85102041.html | VP |
| TF-SMM24 | "The market demand for double zero foil is bleak, and high-precision ultra-thin aluminum foil has emerged" (2024-04-02), a metals market publisher | https://news.metal.com/newscontent/102692483/ | VP |
| TF-SMM24b | Report of a panel on battery foil (2024-06-11; in Chinese), the same publisher | https://news.smm.cn/news/3BTD4UY2LHMGDI2JJWYFKASQPUXYAJGHRBN3IDQ | VP (extract) |
| TF-CHI24 | "State of the aluminium foil industry in 2024" (2024-02-27; in Chinese), a market-research page; the same 2022 shares are on a vendor page | http://www.chinairn.com/hyzx/20240227/171431786.shtml | VP |
| TF-EAFA25 | "European foil rollers with significant recovery in 2024" (2025-03-25), a foil rollers' association release | https://www.alufoil.org/media-release/european-foil-rollers-with-significant-recovery-in-2024 | VP (release; read in full) |
| TF-CN1207 | CN 120796783 A (published 2025-10-17), Ultra-thin high-performance 8 µm double-side bright battery aluminium foil and preparation method | https://www.xjishu.com/zhuanli/24/202510719302.html | EX (long: summary of the invention, steps a to i, effects) |
| TF-CN1216 | CN 121649236 A (published 2026-03-13), Process for producing high-strength double-bright 8 µm battery foil with a high additive concentration | https://www.xjishu.com/zhuanli/23/202511886667.html | EX (long: steps s1 to s4, preferred embodiments) |
| TF-CN1162 | CN 116237363 A (2023), Four-pass process for high-strength double-bright lithium battery foil (12 to 15 µm) | https://patents.google.com/patent/CN116237363A/zh | EX (long: claims, three examples) |
| TF-CN2025 | CN application 202510077528 (published 2025-04-22), Processing method for double-side bright ultra-thin aluminium foil (doubled, separated, skin-passed) | https://www.xjishu.com/zhuanli/23/202510077528.html | EX |
| TF-EP136 | EP 1365868 B1, Improved aluminium foil rolling method (the European member of the family of PK-S2, US 2004/0088840) | https://data.epo.org/publication-server/rest/v1.2/patents/EP1365868NWB1/document.html | EX (long: background, description, Tables 1, 2, 4, 5 and 6, trials 1 and 2) |
| TF-CN1048 | CN 104858233 A (2015), Double-zero aluminium foil thickness-difference rolling method | https://patents.google.com/patent/CN104858233A/en | EX (long: abstract, the example with all five steps, roll and oil data) |
| TF-CN1011 | CN 101168168 A (2008), Double-zero aluminium foil large-reduction rolling process; quotes a 2002 journal article on rolling 0.0065 mm foil in its background | https://patents.google.com/patent/CN101168168A/en | EX (abstract, background with Tables 1 and 2, embodiment 4 Tables 11 and 12) |
| TF-CN1028 | CN 102899531 B (2012), Double-zero aluminium foil of 0.004 to 0.0048 mm and preparation method (four sheets) | https://patents.google.com/patent/CN102899531B/en | EX (steps I to M) |
| TF-CN2016 | CN application 201610810811, Rolling process for food-packaging aluminium foil of high peel strength (6 to 6.5 µm) | https://www.xjishu.com/zhuanli/23/201610810811.html | EX; the doubled-pass speed is printed "350 to 6500 m/min", read as 650 |
| TF-CN2017 | CN application 201710187822, Method for rolling double-zero foil on a mill of 1850 mm width | https://www.xjishu.com/zhuanli/23/201710187822.html | EX (text without its tables) |
| TF-CN2022 | CN application 202210625345 (published 2022-09-03), Doubled rolling process for 4.5 µm ultra-thin aluminium foil | https://www.xjishu.com/zhuanli/23/202210625345.html | EX (long: steps, three examples) |
| TF-UTS05 | Utsunomiya H., Sutcliffe M.P.F., Shercliff H.R., Bate P.S., Miller D.B. (2005) "Influence of friction on roughening of the matt surface in aluminium pack rolling", Int. J. Mach. Tools Manuf. 45:803-809 | https://www.sciencedirect.com/science/article/abs/pii/S0890695504002810 | EX (publisher preview: introduction, section snippets, the first conclusion cut off; one sentence of a citing review on the same page) |
| TF-NIE24 | Nie N. et al. (2024) "Fabrication of ultrathin Al foils by accumulative pack rolling: influence of pack materials", Metals 14(11):1262 | https://www.mdpi.com/2075-4701/14/11/1262 | EX (abstract and introduction) |
| TF-REN17 | Ren Z., Xiao H., Liu X., Wang G. (2017) "Experimental and theoretical analysis of roll flattening in the deformation zone for ultra-thin strip rolling", Ironmaking and Steelmaking | https://doi.org/10.1080/03019233.2017.1339395 | AB |
| TF-REN20 | Ren Z. et al. (2020) "Research progress and prospects of precision ultra-thin strip rolling theory", J. Mech. Eng. (in Chinese) 56(12):73 | https://doi.org/10.3901/jme.2020.12.073 | EX (sections on roll force theory and minimum thickness; the conditional formula is garbled in the extract and not used) |
| TF-XIA17 | Xiao H., Ren Z., Liu X. (2017) "New mechanism describing the limiting producible thickness in ultra-thin strip rolling", Int. J. Mech. Sci. 133:788-793 | https://www.sciencedirect.com/science/article/abs/pii/S0020740317314029 | CIT (its formulas as printed in TF-REN20 and TF-WAN21) |
| TF-WAN21 | Wang J., Liu X. (2021) "Study on minimum rollable thickness in asymmetrical rolling", preprint | https://doi.org/10.21203/rs.3.rs-319435/v1 | EX (abstract, introduction, parts of the results; stainless steel) |
| TF-FLE25 | Fleck N.A. (2025) acceptance speech for a mechanics medal, a university news file | https://www.eng.cam.ac.uk/uploads/news/files/fleck-speech-v1.pdf | EX (the paragraph on foil rolling) |
| TF-IMS | "XR centreline thickness measuring system, non-retractable gauge (foil mill)", a gauge supplier's page | https://www.ims-experts.com/en/measuring-system/xray-centreline-thickness-measurement-non-retractable-gauge-aluminium/ | VP |
| TF-EMG | "Precise thickness measurement for aluminium foils and strips" (2023-10-04) and "Thickness measurement ... xray" (2023-03-13), a gauge supplier's news pages | https://www.emg.elexis.group/news/precise-thickness-measurement-for-aluminium-foils-and-strips-with-emg-itim | VP |
| TF-MUR06 | Murray L. (2006) "The impact of foil pinholes and flex cracks on the moisture and oxygen barrier of flexible packaging", TAPPI PLACE | https://www.tappi.org/content/enewsletters/eplace/2006/22-2murray.pdf | EX (abstract, background, Table 1) |
| TF-SCH22 | Schubert G., "Barrier robustness of aluminium foil", slides, 18th TAPPI European PLACE (year 2022 read from the URL, not from the slides) | https://www.tappi.org/content/events/22europeanplace/15_01_Guenter%20Schubert.pdf | EX (several slides) |
| TF-ICAA | Invited paper INV 6 of the 9th International Conference on Aluminium Alloys, on foil from twin-roll cast strip (title and authors not in the extract) | http://www.icaa-conference.net/ICAA9/data/papers/INV%206.pdf | EX |
| TF-BOR24 | "A new, patented process for aluminium foil rolling" (2024-10-17), an interview in a trade journal (four sheets rolled together) | https://aluminium-journal.com/a-new-patented-process-for-aluminium-foil-rolling | VP |

---

## Files

- `docs/dev/gap-implementation/prototypes/thin-foil-4-to-8-micron/tf_checks.py`: the check script
  (run from the repository root with `PYTHONPATH=. python3.12 ... [section ...]`; read-only; it
  imports `physicroll`, reads one committed scenario and the catalogue, and prints). Section
  `lifted` lowers the 8 µm guard in the memory of its own process and restores it; nothing on disk
  changes.
- `docs/dev/gap-implementation/prototypes/thin-foil-4-to-8-micron/tf_checks.out`: its output of
  2026-12-05 against commit `5f54308`, made in two calls (sections `commit`, `catalogue`, `engine`;
  then `sweep8`, `lifted`, `doubled`, `context`, `recipe`, `pinholes`, `side`), each under a
  minute on one core.

Every `[run: name]` number above is in section `name` of that output. The `[computed]` numbers are
unit conversions (1 kgf/mm² = 9.807 MPa; 1 t of force = 9.807 kN), forces divided by widths,
percentages of gauges, and reductions formed from printed gauge pairs.
