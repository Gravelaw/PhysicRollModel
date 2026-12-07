# How thin rolled aluminium foil goes: the floor for a single-sheet last pass and for a doubled last pass

> Status of this note: research only; nothing in the tool uses it yet and no code was changed.
> Nothing here was measured on a mill. Numbers tagged `[run]` are model output of the tool for the
> stated inputs, or a published formula evaluated for stated inputs (script and output named under
> "Files"); numbers tagged `[computed]` are arithmetic done for this note; statements tagged
> `[derived]` are my own reasoning, not a source's.

Date: 2026-12-06. Read-only on the repository. The check ran against commit `2bdecc3`. At its start
there was no uncommitted change under `physicroll/` or `scenarios/` `[run: commit]`. By the end of
the session the working tree held uncommitted edits by someone else in `physicroll/band_plain.py`
and `physicroll/recipe_record.py`; the three modules the script calls (`foil_bite`,
`halfspace_bite`, `chatter`) had none at the start or at the end. Web sources are quoted as data;
no instruction found in a page was followed. Searches were made on the technical subject only.

This note continues [thin-foil-4-to-8-micron.md](thin-foil-4-to-8-micron.md) (2026-12-05). That
note covers 4 to 8 µm: products, what the code does, published mechanics, a build list. It is not
repeated here. This note settles what it left open: the floor, below 4 µm included, by kind of
pass.

**The question** (the owner's): "Look at literature and foil products across industry to figure
out how low we can go. Do single and double pass." The owner has decided that both kinds of pass
will be built. Open is the lowest gauge each should cover.

**The answer.** Gauge is per sheet, at the exit of the last pass.

| Kind of last pass | Sold and rolled in volume: **build to this** | Reported but rare: **cover, with a mark that says so** | Not reported as rolled on a foil mill: **refuse, and say why** |
|---|---|---|---|
| **Single sheet** (both sides bright) | **8 µm** (9 to 10 µm is mature at many producers) | **7 µm** (stated as produced, no set-up published) and **6 µm** (statements of trials only) | **below 6 µm** |
| **Doubled** (two sheets, one matt side) | **2 × 4.5 µm** (the bulk tonnage is 2 × 6 to 2 × 7 µm; 4.5 to 5.5 µm is capacitor foil, small tonnage) | **2 × 4.0 µm** (in one national standard; made by four-sheet and six-sheet packs in two patents) | **below 4.0 µm** |

As a strip in the roll gap the two "build to" floors are the same thing: a single sheet of 8 µm and
a pack of 2 × 4.5 µm are strips of 8 and 9 µm. A pack of 2 × 4.0 µm is a strip of 8 µm. Only the
rare single-sheet gauges of 7 and 6 µm need a roll gap thinner than 8 µm `[derived]`.

Evidence level behind each number, in one line each:

- Single 8 µm: two producers' statements of volume production (100 t a month at one) and two
  patent set-ups [TF-STD25 VP, LG-CBEA24 VP, TF-CN1207 EX, TF-CN1216 EX]. No mill builder page read
  states a single-sheet minimum below 10 µm.
- Single 7 µm: two trade statements [TF-SMM25b VP, LG-CBEA24 VP]. Single 6 µm: trade statements
  that do not say single sheet plainly; one slide asks whether 6 µm is possible only as doubled
  foil [TF-SMM25b VP]. Weak.
- Single below 6 µm: no report of any kind. Two patents state that it is beyond the limit
  [LG-CN45B EX, LG-CN2019 EX].
- Doubled 4.5 µm: a product standard that starts at 4.5 µm [LG-GB22642 EX], producers' sheets in
  Europe and Asia [TF-AMC VP, TF-SAM VP, LG-CNMN21 VP], a mill builder's stated minimum
  [LG-ACHW VP, LG-ACH VP], patents with pass schedules [TF-CN2022 EX, LG-CN45B EX, LG-CN1022 EX].
- Doubled 4.0 µm: the lower limit of one national standard [TF-GB3198 EX], a 1990 review
  ("has begun to be used") [LG-FUK90 EX], two patents that reach it with four and six sheets
  [TF-CN1028 EX, LG-CN6L AB], trade statements [TF-SMM21 VP, TF-CBEA23 VP]. No tonnage, no
  producer's data sheet.
- Below 4.0 µm: one trader's news page claims 3 µm "in large production" in 2012, with no
  producer, no data and no later trace [LG-ZR12 VP]. Everything else below 4 µm is laboratory
  pieces or another process (Part 2.5).

**How to read the tags.**

| Tag | Meaning |
|---|---|
| FT | full text read |
| EX | an extract read (search extract, part of the text, or a patent text returned in part); numbers quoted are from the part read |
| AB | abstract only |
| VP | vendor, producer, mill builder, trade or news page |
| CIT | seen only as a title or a citation inside another source |
| `[computed]` | arithmetic done here from the stated inputs |
| `[derived]` | my own reasoning; no source read states it |
| `[run: name]` | read off section `name` of `lg_checks.out` (2026-12-06): model output of the tool, or a published formula evaluated there |

Sources already in the project's lists are cited by their existing ids (`TF-`, `BF-`, `PK-`,
`PQF-`, `BT-`, `HX-`) and were not searched again; where one was read further for this note the
source list says so. New sources carry the prefix `LG-` and are listed at the end.

---

## The findings that matter most

1. **The single-sheet floor is 8 µm, and it is new.** Until about 2021 the stated single-sheet
   limit was 10 to 12 µm: "from theory the smallest single-sheet gauge is 0.012 mm"; "9 µm
   single sheet has no successful precedent" [LG-CN2019 EX, published 2021]. Mill builders still
   list "1 × 12 µm" or "10 to 12 µm (single pass)" [LG-MINO24 VP, LG-DAN VP, LG-HY VP]. Since then
   8 µm has gone into volume at a few producers and 7 µm is stated as produced [TF-STD25 VP,
   TF-SMM25b VP, LG-CBEA24 VP]. Nothing below 6 µm is reported, as a product or as a trial.
2. **The doubled floor is 4.5 µm and has been for decades; 4.0 µm exists at the edge.** Plain
   capacitor foil of 4.5 to 6 µm is a catalogue product with its own standard range [LG-GB22642 EX,
   TF-AMC VP]. A 1990 review already reports 4 µm "beginning to be used" for capacitors
   [LG-FUK90 EX]. A 2024 patent abstract calls 4.5 µm "the industry's limit rolling thickness" and
   goes to 4.0 µm only by rolling six sheets at once [LG-CN6L AB].
3. **Two different things set the two floors.** For a single sheet it is the roll gap: the load a
   small steel roll can put on a strip that thin, and the tension a sheet that thin can carry. For
   a doubled pack the roll gap is not the limit (the pack is 8 to 9 µm thick at the floor). The
   limit is the sheet itself: pinholes, strength and breaks, because the rough matt side, the
   particles and the grains are no longer small against 4 µm (Part 3) `[derived from the sources
   of Part 3]`.
4. **The published minimum-gauge formulas agree with this picture only in their newer form.**
   Stone's formula gives 14 to 24 µm for a 240 to 270 mm roll at friction 0.02 to 0.03 and a
   flow stress of 185 MPa `[run: formulas]`; 8 µm is rolled on such rolls, so it is too high by a factor of about two or
   more. The 2017 form (0.22 times Stone) gives 3.1 to 6.6 µm for a single sheet and half of that
   per sheet for a pack `[run: formulas]`. So it puts a single sheet of 6 to 8 µm near the limit
   and a pack of 2 × 4.5 µm well inside it. Fleck and Johnson state that no limiting gauge exists
   at all, only a steeply rising load [LG-FJ87 EX].
5. **The tool's second foil model solves far below both floors, and is believable only at a
   friction near 0.015.** With the 8 µm guard lowered in memory, the reduced half-space model
   solves a single sheet down to 2 to 4.5 µm at friction 0.01 to 0.02 and a pack down to 2 × 3 µm
   at friction 0.03 or less `[run: halfspace, doubled]`. Its force is another matter. At friction
   0.03, the demo's value, it gives 14 kN/mm for an 8 µm sheet at 40 % reduction, two to five
   times what a foil mill can apply (about 3 to 6 kN/mm, Part 2.1). The printed forces of the thin single-sheet passes are met at
   friction 0.012 to 0.02 `[run: bounds, bounds2]`. The default foil model stops at 7.5 to 8 µm at
   friction 0.02 and at 11 µm at 0.03 `[run: mattress]`.
6. **One published route prints the same force for a single-sheet pass and for the doubled pass
   after it.** 19 → 9 µm single and 2 × 9 → 2 × 4.5 µm doubled, both at 1800 ± 100 kN
   [LG-CN45B EX]. As one strip the doubled pass is 18 → 9 µm, almost the same pass. The tool's
   models give the two passes forces within 12 to 22 % of each other at equal friction of 0.015
   to 0.02 `[run: bounds2]`. This is the first published support for treating a pack as one strip of twice
   the gauge. It is a patent's set-up table, not a mill log.
7. **Nothing in any other industry asks for rolled aluminium foil below 4 µm.** Where a thinner
   aluminium layer is wanted, another process supplies it: vapour-deposited aluminium on plastic
   film (about 40 nm on insulation film, about 1 µm on battery film), beaten leaf (0.37 µm, beaten
   from 7 µm rolled foil), or foil deposited in vacuum for laboratories (Part 1.3).
8. **For the build list:** the roll gap needs to reach an 8 µm strip to serve both "build to"
   floors, and 6 µm only for the rare single-sheet gauges. The work on a solver start below 6 µm
   falls away. The doubled pass as one strip moves up, next to the roll gap, because the owner has
   decided to build it and because it needs no thinner strip than the single-sheet floor does
   (Part 5.2).

---

## Part 1. Products, across the industries that use thin aluminium foil

The five families of the earlier note are kept short here. New is the thin end of each, the
families it did not have, and the standards.

### 1.1 Table: thinnest gauge by family

"Regular" = listed as a normal gauge by several sources. "Offered at all" = the thinnest found in
any producer page, standard or patent.

| Family and end use | Thinnest regular gauge | Thinnest offered at all | Alloy, temper | Single or doubled | Who lists it |
|---|---|---|---|---|---|
| Converter foil for laminates (flexible packaging) | 6 to 6.35 µm | 5 to 5.5 µm: mills and separators specified for 2 × 5.3 and 5 µm [LG-GLS VP, LG-ASAS VP]; "5.5 microns" [LG-PRI VP]; 2 × 5 µm at 1695 mm width in volume, coil over 14 t, pinholes within 300 per m² (a news item of 2026-12-03, read as a snippet) [LG-NEWS26 VP] | 1235, 8079, 8011, 8021; O | doubled | EN 546-1 from 6 µm [LG-EN5461 AB]; ASTM B479 from 6.35 µm, with a 5.1 µm row in its table [LG-B479 EX]; GB/T 3198 from 4.0 µm [TF-GB3198 EX] |
| Aseptic carton foil | 6 to 6.3 µm [TF-ASE VP] | "from 5 to 9 µm" in a patent [TF-EP340 EX] | 1235, 8079; O | doubled | as the earlier note |
| Cigarette and confectionery liner | 6 to 7 µm | 6.0 µm, the start of the product standard [PQF-YST846 EX] | 1235, 8011, 8079; O | doubled | as the earlier note |
| **Plain capacitor foil** (film, paper and power capacitors) | **4.5 to 6 µm** | **4.0 µm**: "foil of 4 µm has also begun to be used" (1990) [LG-FUK90 EX]; GB/T 3198 from 4.0 µm | 1235, 1145, 1070A and other 1xxx; O, also H18 [LG-GB22642 EX] | doubled: "one-sided bright" [LG-TMR VP]; bright outside, matt inside [TF-AMC VP] | GB/T 22642-2008: 4.5 to 9.0 µm, width up to 1050 mm [LG-GB22642 EX]; producers in Europe, Korea, Japan (chart from 5 µm) and China [TF-AMC VP, TF-SAM VP, LG-TOY VP, LG-CNMN21 VP] |
| Battery collector foil, two bright sides | 8 µm at a few producers; 9 to 10 µm mature [TF-SMM25b VP] | 7 µm "can also be produced" [TF-SMM25b VP]; one producer names 2021 for 8 µm in volume and 2023 for 7 µm, with 8 µm up to about 1.6 m wide [LG-CBEA24 VP] | 1100, 1235, 1060, 1070; H18 | **single sheet** | GB/T 33143-2022 (the thickness table was not legible in the extract) [LG-GB33143 EX] |
| Battery collector foil, one bright side | none regular | 6 µm [TF-CBEA23 VP]; 4.5 µm hard, for a laminated "composite" collector (foil, 2 µm polymer, foil), in a patent [LG-CN45B EX]; 4.0 µm from a six-sheet pack, in a patent abstract [LG-CN6L AB] | 1235, 8021; hard | doubled, or six sheets | patents; the 2022 standard does name one-side-bright foil beside two-side-bright foil [LG-GB33143 EX] |
| Supercapacitor carrier foil | not found | 4 µm doubled from 7 µm in a patent that says the use is moving "below 0.004 mm" [LG-CN2023 EX] | Al with 0.7 to 1.2 % Fe; annealed | doubled | one patent |
| Cryogenic multilayer insulation | 6.5 and 9 µm foil interleaved with glass-fibre paper [LG-MLI VP] | "6 to 12 µm" [LG-MLI VP] | 99.45 % Al; soft | doubled `[derived from the gauge]` | insulation suppliers. The common alternative is not rolled aluminium: polyester film of 6 µm with about 40 nm of deposited aluminium per side [LG-MLI VP] |
| Cable wrap and shielding tape | 9 µm on polyester film [LG-CAB VP] | 7 µm on polyester film [LG-CAB VP]; cable foil from 6 µm [HX-S39] | 1235, 8011; O | doubled | tape makers |
| Building insulation facing, household foil | 8 to 10 µm [PK-S18, PK-S30] | the same | 8011, 1235; O | doubled | as the earlier note |
| Lidding, heat-seal and blister foil | 17 to 20 µm hard for blister lidding [LG-UACJ20 EX] | one vendor offers its 4.5 µm foil "for pharmaceutical packaging" with no standard or user named [LG-CHAL VP] | 8011, 8021; H18 or O | single above about 12 µm | outside the question |
| Decorative leaf | not rolled at final gauge | 0.37 µm, beaten from rolled foil of 7.1 µm in packs of about 1500 leaves with paper between [LG-KIT89 EX] | pure Al | beaten | not rolled foil |
| Laboratory foil | 15 to 30 µm rolls [LG-LAB VP] | pieces listed "as thin as 0.0004 mm"; thickness tolerance ±25 % below 10 µm; how the thinnest are made is not stated [LG-LAB VP] | 99 to 99.9999 % Al | not stated | laboratory suppliers |

Width at the thin end. 4.5 µm: up to 1000 to 1350 mm on vendor pages [LG-CHAL VP]; up to 1050 mm in
the standard [LG-GB22642 EX]; one producer is described as rolling 4.5 to 12 µm at 110 to 1900 mm
[LG-CNMN21 VP]. 5 µm: 950 mm on a 1350 mm mill in 2006 [LG-BM06 VP]; 1695 mm in 2026
[LG-NEWS26 VP]. 8 µm single sheet: about 1.6 m [LG-CBEA24 VP].

Tonnage at the thin end, as far as found. One producer sold 300 t of 4.5 µm capacitor foil in 2016
[LG-CNMN21 VP]. Another planned over 1000 t of 5 µm capacitor foil for export in 2006
[LG-BM06 VP]. China's foil of 7 µm and thinner was 50 to 60 kt in 2023 [TF-SMM24 VP]. Thin battery
foil of 10 µm and less was about 50 kt worldwide in 2024 [TF-SMM25b VP, read further here]. So
"volume" at 4.5 µm means hundreds of tonnes a year at a specialist producer, against tens of
thousands of tonnes at 6 to 7 µm.

### 1.2 What the product standards allow as the thinnest gauge

| Standard | Thinnest gauge | Read |
|---|---|---|
| EN 546-1:2006 (foil, delivery conditions) | 6 µm ("the gauge range covered is 6 µm to 200 µm"); the order states single-rolled or double-rolled | LG-EN5461 AB (catalogue abstract; parts 2 to 4 not read again) |
| ASTM B479-19 (annealed foil for flexible barrier) | 0.00025 in (6.35 µm) in the scope; the covering-area table also has a row for 0.00020 in (5.1 µm); thickness tolerance ±10 % per roll; "present test methods for determining pinholes do not permit the establishment of quantitative limits in thin foil" | LG-B479 EX (scope, definitions, Table 2, note 5) |
| GB/T 3198-2020 (foil, general) | 4.0 µm; pinholes of 4.0 to below 6.0 µm by agreement | TF-GB3198 EX |
| GB/T 22642-2008 (foil for electronic and power capacitors) | 4.5 µm (4.5 to 9.0 µm); tolerance ±6 % at 5 µm and below; elongation at 4.5 to 6 µm by agreement, "usually not less than 0.5 %" | LG-GB22642 EX (tables partly garbled in the copy) |
| GB/T 3616-1999 (power capacitor foil; replaced by GB/T 3198-2003) | 6 µm (6 to 16 µm) | LG-GB3616 EX |
| GB/T 33143-2022 (lithium-ion battery foil; replaces the 2016 edition) | not legible in the extract; the property and pinhole bands that are legible start "above 0.010 mm"; the catalogue holds 8 µm from the 2016 edition [BF-S1] | LG-GB33143 EX |
| GB/T 22638 (test methods, in parts: thickness, pinholes, adhesion, wetting, brushing, resistance, mass per area) | a test standard; no gauge limit of its own was seen | named in LG-GB22642 EX and LG-GB33143 EX; not read |
| JIS H 4160 (foil) | not read: the copy found shows no tables. A mill builder's page says foil is "0.006 mm to 0.2 mm as defined by" the international standard [LG-HY VP]; not verified | CIT |

No standard read covers rolled aluminium foil below 4.0 µm. None covers single-sheet foil below
8 µm as far as could be read.

### 1.3 Where rolled foil ends and other routes begin

- **Vapour-deposited aluminium on film.** Insulation film carries about 40 nm of aluminium per side
  [LG-MLI VP]. Battery "composite" collectors by this route carry about 1 µm of aluminium, built up
  in several deposition runs; a patent calls the layer "not dense, easy to peel" and proposes
  laminating rolled 4.5 µm foil to both sides of a 2 µm polymer instead [LG-CN45B EX]. Not rolled
  foil.
- **Beaten leaf.** 0.37 µm from 7.1 µm rolled foil, in two beating steps [LG-KIT89 EX]. Not rolled
  at final gauge.
- **Foil deposited in vacuum for laboratories**, 0.1 µm to a few µm, in pieces of 25 mm to 200 mm
  [LG-LAB VP]. A target laboratory rolls aluminium degrader foil of 1.2 to 2.5 mg/cm² (4.4 to
  9.3 µm `[computed]`) and reports that foil of 50 µg/cm² "was not possible by using the rolling
  machine" [LG-LIN15 EX].
- **Electrodeposited copper foil** for lithium cells is sold at 4.5 to 6 µm [LG-CUED VP]. It is
  plated, not rolled, and it is copper. It is the reason "4.5 µm battery foil" turns up in
  searches. One market-research page of 2026 speaks of "4.5 to 6.5 µm two-side-bright aluminium
  foil" in stable volume production [LG-MR26 VP]. No producer page, patent or talk read supports
  that; it contradicts all of them and is not used.
- **Other metals, rolled**, for comparison only. Copper foil is rolled single sheet to 6 µm on a
  six-high mill with 110 mm work rolls, 400 to 650 mm wide [LG-MINOCU VP]. Stainless steel, nickel
  and copper alloys are rolled to 2 to 5 µm as narrow precision foil [LG-PROT VP]; a stainless
  strip of 10 µm by 200 mm was rolled on a 20-roll mill in 2021 [LG-HUA23 EX]. These use rolls far
  smaller than the 240 to 280 mm of a wide aluminium foil mill.

---

## Part 2. What mills are reported to roll

### 2.1 Mill builders' stated minimum exit gauge

| Source | Mill | Stated minimum | Other data |
|---|---|---|---|
| LG-DAN VP | roughing foil mill | "10-12 µm (single pass)" | |
| the same | universal, intermediate and finishing foil mills | "2 x 6 µm (double pass)" | |
| LG-MINO24 VP | battery foil finishing mill, barrel 1700 mm | "1 x 0.012 mm, or 2 x 0.006 mm" | entry width 1500 mm; probably the source of BF-S25 (not checked) |
| LG-MINO18 VP | foil finishing mill | "2 x 0,006 mm" | 1750 mm; 2250 m/min at the coiler |
| LG-HY VP (two pages of one builder) | finishing foil mill | doubled 0.005 to 0.007 mm; single 0.01 to 0.014 mm; another model "2x0.006 mm" | roll force 500 to 700 t on widths of 1450 to 2300 mm; 1500 m/min |
| LG-HZ VP | foil mill | finishing "0.007×2 mm" | work rolls 140 to 280 mm |
| LG-VIG VP | foil mills | "2x0.006 mm" | loading force up to 8000 kN; width to 2150 mm |
| LG-PRI VP | foil mills | "finished thickness of 0.0055 millimeters"; "6 microns and below have become standard" | 2000 m/min |
| LG-ACH VP | finishing mills | "between 0.05 mm and < 0.006 mm"; "special rolling mills, such as the one for the production of 4.5 µm condenser foils" | |
| LG-ACHW VP (a chamber of commerce page on the same builder) | | "rolled down to a minimum thickness of 4.5 µm" | over 2000 m/min |
| LG-GLS VP (a producer's brochure) | finishing mill, 2200 mm | "2 x 0.0053 mm" | separators for 2 × (0.0053 to 0.02) mm and 1 × (0.008 to 0.05) mm |
| LG-ASAS VP (a producer's catalogue) | foil mill; separating and slitting lines | "down to 0,005 mm"; lines for 0.005 to 0.3 mm | product range listed from 6 µm |

Read together: every builder states the doubled minimum, most at 2 × 6 µm, some at 2 × 5 to
2 × 5.5 µm, one at 4.5 µm on a special mill. Where a single-sheet minimum is stated it is 10 to
12 µm. No builder page read states 8 µm single sheet. The producers have gone below the builders'
single-sheet figure; the builders' doubled figure and the producers' agree.

From the same pages: the force a foil mill can apply is 500 to 700 t or up to 8000 kN on widths of
1450 to 2300 mm. That is about 3 to 6 kN per mm of strip width for strips of 1.2 to 1.7 m
`[derived; computed from LG-HY VP and LG-VIG VP]`. Part 4 uses this as a ceiling.

### 2.2 Single sheet: the thinnest reported in production and in trial

- **Production: 8 µm.** As the earlier note: 100 t a month at one producer since early 2025
  [TF-STD25 VP]; "a few leading producers" [TF-SMM25b VP]. New: a second producer dates its 8 µm
  volume production to 2021, with width to about 1.6 m [LG-CBEA24 VP].
- **Stated as produced: 7 µm** (2023 at one producer) [LG-CBEA24 VP]; "7 µm two-side bright can
  also be produced" [TF-SMM25b VP]. No pass schedule, force or speed for a single-sheet pass ending
  at 7 µm was found.
- **6 µm single sheet: not established.** The talk that reports 7 µm puts the question on a slide:
  "thinning to 6 µm: is it only possible as a one-side-bright product?" [TF-SMM25b VP]. Another
  speaker's 6 µm is one-side bright, that is doubled [TF-CBEA23 VP].
- **What the sources say about the limit.** "The smallest gauge of two-side-bright foil depends
  mainly on the work roll diameter, usually not less than 0.01 mm" [TF-SMM21 VP]. "From theory,
  the smallest gauge of single-sheet foil is 0.012 mm ... 0.009 mm two-side bright corresponds to
  0.0045 mm in doubled rolling; doubled rolling is already very hard" [LG-CN2019 EX]. "To produce
  4.5 µm foil, single-sheet rolling has exceeded the rolling thickness limit; two sheets must be
  rolled doubled" [LG-CN45B EX]. "If 9 or 8 µm is rolled doubled it is 4.4 or 4.5 µm; very
  difficult" [TF-CBEA23 VP, read further here].
- **Worked examples with numbers, single sheet.**

| Source | Pass | Force | Tensions (entry / exit) | Rolls, oil, speed | Lacks |
|---|---|---|---|---|---|
| TF-CN1207 EX (earlier note) | 13.8 → 8 µm | 3000 to 4500 kN | 45 to 85 N/mm² entry | roll 240 mm, Ra 0.06 to 0.08 µm; 600 to 850 m/min | width, exit tension |
| LG-CN45B EX (new) | 19 → 9 µm, 52.6 %, hard 1235 | 1800 ± 100 kN | 50 to 70 / 35 to 45 N/mm² | intermediate roll Ra 0.13 µm, crown 60 µm; oil 35 to 40 °C | width, roll diameter, speed |
| LG-CN2019 EX (new) | 11 to 13 → 9 µm (18 to 31 %) `[computed]`, 1100 H18 | not printed | not printed | finishing roll Ra 0.10 to 0.13 µm; additive 7 to 10 % | force, speed, tensions |

### 2.3 Doubled: the thinnest reported in production and in trial

- **Production: 2 × 4.5 µm.** Capacitor foil of 4.5 µm from cast-rolled stock "in batches", used
  since 2014, exported since 2015, 300 t in 2016, thickness within ±3 %, pinholes below 5000 per m²
  [LG-CNMN21 VP]. A European producer's sheet lists 4.5 µm [TF-AMC VP]; a Korean producer "is
  currently supplying 4.5 µm" [TF-SAM VP]. A mill builder names a special mill for it [LG-ACH VP].
- **Reported, rare: 2 × 4.0 µm.** "The thinnest foil the leading foil countries produce
  commercially is 0.004 mm with a plus tolerance. Technically 4 µm is not very difficult, by
  multi-layer pack rolling or by unequal-gauge rolling; to do it in volume at a profit is another
  matter" (2006) [LG-BM06 VP]. "The smallest gauge of one-side-bright foil can now reach 0.004 mm"
  [TF-SMM21 VP]. "At present the thinnest that can be produced is 4 µm and 4.5 µm" [TF-CBEA23 VP].
- **Worked examples ending at 4 to 5 µm.**

| Source | Last pass | Force | Tensions (entry / exit) | Rolls and oil | Result claimed |
|---|---|---|---|---|---|
| LG-CN45B EX (new) | 2 × 9 → 2 × 4.5 µm, at most 50 %, hard 1235 after a temper anneal of 120 °C for 15 h at 9 µm | 1800 ± 100 kN | 35 to 40 / 30 to 40 N/mm² | finishing roll Ra 0.09 µm, crown 60 µm; oil 35 to 40 °C | strength 192 MPa, elongation 1.3 %, pinholes at most 1000 per m²; earlier practice, as the patent describes it: over 5000 per m² and elongation below 0.5 % |
| TF-CN2022 EX (read further) | (12 + 14) → (4.5 + 5.5) µm, unequal sheets | not printed | entry at most 50 N/mm² | Ra 0.05 to 0.06 µm; mill of 600 to 1200 mm | 4.45 to 4.6 µm with 5000 to 7000 pinholes per m²; the partner sheet at most 6.5 µm, or pinholes "multiply", breaks rise and slitting gets hard |
| LG-CN1022 EX (new) | 2 × 13 → 2 × 5 µm, 62 % `[computed]`, after an anneal of the doubled stock | not printed | not printed | not printed | 4.5 to 5 µm, strength 60 to 90 MPa, yield of the route 86.8 % |
| PQF-CN102 EX (earlier note) | 2 × 13 → 2 × 5 µm | 2600 to 3000 kN | 50 to 55 / 40 N/mm² | Ra 0.03 to 0.04 µm | |
| LG-CN2023 EX (new) | 2 × 7 → 2 × 4 µm, 43 % `[computed]` | not printed | not printed | not printed | a claim, no data |
| TF-CN1028 EX (read further) | **four sheets**, 4 × 10 to 12 → 4 × 4 to 4.8 µm | 250 to 350 t | 35 to 50 / 30 to 45 N/mm² | Ra 0.03 to 0.05 µm | 4 µm, pinholes below 500 per m² (a claim); the patent's own background: doubled rolling "produces only 0.005 to 0.05 mm" |
| LG-CN6L AB (new) | **six sheets** of three gauges | not in the abstract | not in the abstract | not in the abstract | "batch production of 4.0 µm ... breaks through the industry's limit rolling thickness of 4.5 µm" |

A coil at the thin end, for scale: 14 t of a 2 × 5 µm pack at 1695 mm is 306 km of pack
`[computed from LG-NEWS26 VP]`. In 2006 a run of 1800 m of 5 µm foil without a break was news
[LG-BM06 VP]; that is 23 kg per sheet at 950 mm `[computed]`.

### 2.4 Three, four and six sheets

Four sheets: one patent with a force and tensions [TF-CN1028 EX] and one trade interview
[TF-BOR24 VP], both in the earlier note. Six sheets: one patent abstract [LG-CN6L AB]. Three
sheets: not found. In both patents the many-sheet pack is the way to 4.0 µm, not a way below it.

### 2.5 Laboratory records below 4 µm (named as such)

- Aluminium foil of about 2 µm, from 0.1 mm, by "accumulative pack rolling": a piece of 80 mm by
  80 mm folded into a pack sheet of aluminium, tantalum or stainless steel, rolled on a laboratory
  four-high mill with 50 mm work rolls at less than 20 % a pass, the pack sheet replaced at least
  three times. The foil is then two to five grains thick [TF-NIE24, now read in full].
- Other metals for nuclear targets by the same kind of pack between steel sheets: copper and iron
  0.5 µm, magnesium 0.86 µm, tungsten 3.0 µm, at 5 to 15 % a pass [CIT inside TF-NIE24].
- These are pieces, rolled between other sheets that carry the load and the tension. They say
  that aluminium does not stop deforming at 2 µm. They say nothing about a coil on a foil mill
  `[derived]`.

---

## Part 3. What limits the floor, by mechanism

### 3.1 Roll flattening and load: minimum-gauge theory

- **Stone (1953)**: `h_min = 3.58 µ D (1.15 σ_s − σ_p) / E` [TF-REN20 EX]. Faults named by a 2023
  review: it uses the circular-arc contact length where the arc is no longer circular, and a
  plastic analysis where the gap has turned elastic [LG-HUA23 EX].
- **Ford and Alexander; Bland and Ford.** They predict a limiting gauge. Fleck and Johnson call
  the conclusion a consequence of "their erroneous assumption that slip, and hence limiting
  friction, exists throughout the contact zone" [LG-FJ87 EX].
- **Fleck and Johnson (1987)**: with a zone of no slip in the middle of the contact "no limiting
  gauge would be reached; a conclusion which is consistent with practice in rolling aluminium
  foil". At a fixed gauge more load always gives more reduction. They add: "we express caution
  with regard to the quantitative results" because the load is sensitive to how the roll is
  modelled, and note that speed changes the reduction at fixed load, which a constant friction
  coefficient cannot show [LG-FJ87 EX].
- **Sutcliffe and Rayner (1998)**: model experiments with plasticine and rubber rolls confirm the
  flat middle zone; for the thinnest strips the measured loads are "almost an order of magnitude
  lower than predicted" [LG-SR98 AB]. The only direct test of the theory at the thin end therefore
  says its load is too high there, in a model material.
- **Xiao, Ren and Liu (2017)**: a "theoretical minimum" of Stone's form at 22 % of its value, and
  a "conditional minimum" set by the largest force the mill can give [TF-XIA17 CIT, as printed in
  TF-REN20 EX and LG-HUA23 EX]. A 2026 paper adds that below a critical reduction a neutral zone
  remains and part of the force goes into elastic deformation, "though rolling remains viable
  within limits" [LG-LIU26 AB].
- **Later foil models** (Le and Sutcliffe; Sutcliffe and Montmitonnet; Dixon and Yuen): as the
  earlier note, Part 3.2. No new comparison with a measured pass ending below 13 µm was found.

**What the formulas give for a small steel roll** (roll modulus 210 GPa, tension 40 MPa)
`[run: formulas; the formulas are the sources', the evaluation is mine]`:

| Roll radius, flow stress | Friction | Stone | 0.22 × Stone (the 2017 form), single sheet | the same per sheet of a doubled pack |
|---|---|---|---|---|
| 0.120 m, 185 MPa | 0.02 / 0.03 / 0.05 | 14.1 / 21.2 / 35.3 µm | 3.1 / 4.6 / 7.7 µm | 1.5 / 2.3 / 3.9 µm |
| 0.120 m, 250 MPa | 0.02 / 0.03 / 0.05 | 20.3 / 30.4 / 50.6 µm | 4.4 / 6.6 / 11.0 µm | 2.2 / 3.3 / 5.5 µm |
| 0.135 m, 185 MPa | 0.02 / 0.03 / 0.05 | 15.9 / 23.9 / 39.8 µm | 3.5 / 5.2 / 8.7 µm | 1.7 / 2.6 / 4.3 µm |
| 0.135 m, 150 MPa | 0.02 / 0.03 / 0.05 | 12.2 / 18.3 / 30.5 µm | 2.7 / 4.0 / 6.6 µm | 1.3 / 2.0 / 3.3 µm |
| 0.100 m, 185 MPa | 0.02 / 0.03 / 0.05 | 11.8 / 17.7 / 29.5 µm | 2.6 / 3.9 / 6.4 µm | 1.3 / 1.9 / 3.2 µm |
| 0.150 m, 185 MPa | 0.02 / 0.03 / 0.05 | 17.7 / 26.5 / 44.2 µm | 3.9 / 5.8 / 9.6 µm | 1.9 / 2.9 / 4.8 µm |

Reading `[derived]`:

- Stone is contradicted by practice. An 8 µm sheet is rolled on a 240 mm roll [TF-CN1207 EX]. For
  Stone to allow that, friction would have to be 0.011 at 185 MPa or 0.008 at 250 MPa
  `[computed]`.
- The 2017 form fits the reported floors. For a single sheet it gives 3 to 7 µm at friction 0.02
  to 0.03: 8 µm is feasible, 6 to 7 µm is at the edge for a hard alloy, 4.5 µm is beyond unless
  friction is 0.02 or less. For a pack it gives 1.3 to 3.3 µm per sheet: the reported floor of 4.0
  to 4.5 µm is above it. So roll flattening explains the single-sheet floor and does not explain
  the doubled floor.
- The reason the pack helps is stated in the sources: "the increase in effective strip thickness
  reduces the effect of elastic flattening" [BT-S28 EX]; "the minimum achievable thickness reduces
  by half" [TF-NIE24 FT].
- Roll diameter is the lever in every formula. Copper is rolled single sheet to 6 µm on 110 mm
  rolls [LG-MINOCU VP]. A wide aluminium foil mill has 240 to 280 mm rolls; smaller rolls of that
  length bend too much without more support rolls [LG-HUA23 EX].

### 3.2 Tension and strip breaks

- The thinnest passes run at 30 to 55 N/mm² [Part 2]. On a sheet of 4.5 µm, 35 N/mm² is 158 N per
  metre of width; on the pack it is twice that `[computed]`. A soft finished sheet of 4.5 µm with
  a strength of 50 to 100 MPa breaks at 225 to 450 N per metre of width `[computed from
  LG-GB22642 EX]`.
- A hole takes a large share of so small a cross-section, so pinholes and breaks rise together:
  "pinholes ... may cause breaks during foil rolling" from 9 to 10 µm down [TF-SMM25b VP]; a
  partner sheet that is too thick multiplies the pinholes of the 4.5 µm sheet and "breaks
  increase" [TF-CN2022 EX]; "in case of overloading, material breaks from weak points" and leaves
  thousands of pinholes of 5 to 20 µm per m² [BT-S40, read further here as EX].
- "When the thickness of the aluminium foil is less than 4 µm, the mechanical strength of the
  aluminium foil cannot be maintained, and wrinkles are generated" (a patent on foil as a product,
  not on rolling) [LG-WO17 EX].
- No break rate against gauge or against a mill setting was found (unchanged). Two single numbers:
  below 0.5 % at 8 µm, basis not given [TF-SMM25a VP]; no break in a 14 t coil at 2 × 5 µm
  [LG-NEWS26 VP].

### 3.3 Pinholes against gauge, grains and particles

- **Counts.** As the earlier note, Part 3.6, with these additions. At 4.5 µm: below 5000 per m² in
  production [LG-CNMN21 VP]; at most 1000 per m² claimed for hard foil with a temper anneal
  [LG-CN45B EX]. At 5 µm: within 300 per m² (a 2026 news item) [LG-NEWS26 VP]. At 4.0 µm: below
  500 per m² claimed for the four-sheet route [TF-CN1028 EX]. The vendor table still doubles the
  limit for each half micrometre below 6 µm (1000, 2000, 4000, 8000 per m²) [TF-NOS VP,
  LG-TMR VP].
- **Shape of the curve.** Pinholes "increase sharply" below 7 µm [LG-FUK90 EX] or below 10 µm
  [LG-UACJ20 EX]; foil of 50 µm and more is "virtually free of pinholes" [LG-B479 EX].
- **The matt side.** Pack-rolled foil has a wavy matt side with thin places; a pinhole forms where
  a thin place meets a defect of the bright side [LG-UACJ20 EX]. Excessive matt roughness is a
  named cause [LG-FUK90 EX]. Measured matt roughness is Ra 0.45 to 0.62 µm at 10 to 18 µm gauge
  [TF-EP136 EX]. Against a sheet of 4.5 µm that is a tenth of the gauge as an average, and more at
  the valleys `[computed]`. Fine grains and fine particles give a finer matt side and fewer
  pinholes, "especially in very thin foil": one alloy has grains of 5 to 10 µm against 30 to
  100 µm in the conventional one [LG-UACJF VP]. "Surface roughening during rolling prevents a
  further reduction in thickness, and even results in the fracture of foils" [TF-NIE24 FT].
- **Grains.** "If the grain size is larger than 10 to 20 % of the foil thickness the foil
  properties are reduced"; "when the number of grains within a thickness is below five, the
  elongation significantly decreases" [PK-S16 FT, read further here]. A foil of 2 µm is two to five
  grains thick [TF-NIE24 FT]. The capacitor standard asks only 0.5 % elongation at 4.5 to 6 µm
  [LG-GB22642 EX].
- **Particles.** The iron-bearing particles of foil alloys are 0.5 to 5 µm long in 12 µm foil
  [PK-S16 FT]; their mean diameter falls from 2.5 to 0.65 µm through foil rolling [LG-TMS27 AB].
  They are no longer small against a sheet of 4 µm `[derived]`. Particles of 2 to 3 µm do not
  pierce foil of 40 µm; foreign particles of 10 to 83 µm do [LG-ZHA25 EX]. The melt for 4 to 5 µm
  foil is asked to be free of solid particles above 0.5 µm [LG-BM06 VP].
- No source gives a pinhole count as a function of gauge and particle size together. The floor of
  4 to 4.5 µm is where the count the buyer accepts (thousands per m²) is reached `[derived]`.

### 3.4 Oil film, roll roughness and speed

- The published rule: a good surface needs mixed lubrication, "where the oil film thickness is
  smaller than the surface roughness"; above a ratio of about 1 the surface roughens
  [LG-LE00 EX].
- The smooth-inlet film formula printed there, evaluated for thin passes with an undeformed roll
  of 0.135 m radius, gives a film of 0.06 to 0.19 µm at 300 to 600 m/min for 2 × 9 → 2 × 4.5 µm.
  That is 1.3 to 4.2 % of one sheet's gauge, and 0.6 to 2.1 times the combined roughness of a
  finishing roll of Ra 0.05 µm `[run: film]`. A flattened roll has a flatter inlet and a thicker
  film, so these are lower bounds; heating in the inlet, which the formula leaves out, works the
  other way.
- Reading `[derived]`: at the gauge floor the film is no longer small against the roughness of
  the smoothest rolls, at ordinary foil speeds. That is consistent with what the patents do on the
  thinnest pass: lower speed (350 to 750 m/min), hotter and thinner oil, the smoothest rolls
  (Ra 0.03 to 0.09 µm). It is also how thin foil is thinned at all once the rolls are flat: "as
  roll speed rises, more oil is drawn in, the friction coefficient falls, the film thickens and
  the foil gets thinner" [TF-CN1028 EX, read further here]. The same film that lowers friction
  roughens the surface and opens pits, so the window narrows with gauge: "thinner gauges reduce
  the good operational window" [PK-S16 FT].
- No film thickness or friction coefficient measured on a pass ending below 13 µm was found
  (unchanged).

### 3.5 Gauge measurement and control at a few µm

- X-ray gauges for foil mills: noise "0.1 %, not better than ±0.10 µm" [TF-IMS VP]; repeatability
  "±0.05 % of thickness or ±0.1 µm", measuring range stated from 0.01 mm [LG-GAU VP]; another
  supplier states a range from 0.5 µm [TF-EMG VP, read further here]. A gauge maker's seminar
  slides name alloy dependence as the X-ray gauge's "outstanding disadvantage" and give ±0.2 to
  3 µm relative accuracy over 0.01 to 4 mm [LG-GAU VP].
- ±0.10 µm is ±2.2 % of 4.5 µm and ±2.5 % of 4.0 µm `[computed]`. Stated tolerances at 4.5 µm:
  ±0.2 µm (vendors) [LG-HM VP, LG-CHAL VP], ±3 % (a producer) [LG-CNMN21 VP], ±6 % (the standard,
  at 5 µm and below) [LG-GB22642 EX]. The gauge is not the limit at the doubled floor; the reading
  is of the pack, 9 µm, and the sheet is judged by weight `[derived]`.
- For single-sheet 8 µm with ±2 % asked (±0.16 µm) the gauge noise is most of the band (earlier
  note, Part 3.7). At 6 µm, ±2 % is ±0.12 µm, about the gauge's own floor `[computed]`. So gauge
  measurement is a second limit for thin single-sheet battery foil, after the roll gap
  `[derived]`.

### 3.6 Separation and slitting after doubling

- Separation is "tension, contact pressure and speed"; thin foil is slit with razor blades
  [LG-MAT17 EX]. Separating and slitting lines are specified down to 2 × 5.3 µm and 5 µm
  [LG-GLS VP, LG-ASAS VP].
- "Broken matt" (bright patches where the sheets stuck) comes from too little or uneven doubling
  oil, a smooth previous pass, unequal sheets, unequal roll roughness or diameter [PK-S16 FT, read
  further here]. With too many pinholes "slitting is difficult" [TF-CN2022 EX].
- No source gives a separation force or a gauge below which a pack cannot be parted. Four-sheet
  and six-sheet routes part the pack in two or three steps [TF-CN1028 EX, LG-CN6L AB].

### 3.7 Which mechanism sets which floor

| | Single sheet | Doubled |
|---|---|---|
| Sets the floor | The roll gap. Roll flattening makes the load rise steeply as the gauge falls; the mill's force and the roll diameter cap it (the 2017 form gives 3 to 7 µm for 240 to 270 mm rolls). The sheet must also carry the tension alone, at twice the stress of a pack for the same pull. | The sheet. Pinholes and loss of elongation, from a matt side, particles and grains that are no longer small against 4 µm; then breaks, because holes take cross-section. |
| Comes next | Gauge measurement against ±2 %; flatness and winding ("soft bar") [TF-CN1216 EX]; pinholes held to 15 to 30 per m² | The lubrication window (film against roughness); separation and slitting; gauge of the single sheet known only by weight |
| Does not set it | Pinholes as such: the buyer's limit is strict, but the cause is melt and oil cleanliness, not gauge alone | Roll flattening: the pack at the floor is an 8 to 9 µm strip, which mills roll single sheet |

All of this table is `[derived]` from the sources named in 3.1 to 3.6. No source read states the
two floors side by side with their causes.

---

## Part 4. What the tool's own models do below 8 µm, by a run

**This part is model output, not evidence about a mill.** Script: `lg_checks.py`. It calls the two
foil roll-gap models directly, as `tf_checks.py` does. It lowers the 8 µm guard
(`foil_bite.BITE_MIN_EXIT_THICKNESS_M`) to 0.5 µm in the memory of its own process and restores
it; nothing on disk changes. Mill: the battery-foil demo
(`scenarios/band_diagnosis_battery_foil.json`): work roll radius 0.135 m, steel. Strip: flow
stress 185 MPa, tensions 38 and 42 MPa, width 1 m. Doubled rows: one strip of twice the gauge, an
assumption, at 150 MPa and at 185 MPa.

### 4.1 Single sheet: the thinnest exit gauge each model solves

Scanned from 20 µm (default model) or 12 µm (half-space model) down to 1 µm.

**Default foil model** `[run: mattress]`:

| Reduction | Friction 0.01 | 0.02 | 0.03 | 0.05 |
|---|---|---|---|---|
| 30 % | 4 µm | 7.5 µm | 11 µm | 18 µm |
| 40 % | 4.5 µm | 7.5 µm | 11 µm | none (refused at every gauge from 20 µm down: friction shear above the shear strength) |
| 50 % | 4.5 µm | 8 µm | 11 µm | none |

Its force near its own limit is not smooth: at 30 % and friction 0.03 it gives 3.5 kN/mm at 12 µm
and 8.7 kN/mm at 11 µm, then refuses `[run: mattress]`.

**Reduced half-space model** (opt-in in the tool) `[run: halfspace]`. Where a cold start failed, the
solution of the next thicker gauge was used as the start (the solver's own `warm_start` argument):

| Reduction | Friction 0.01 | 0.02 | 0.03 | 0.05 |
|---|---|---|---|---|
| 30 % | 2 µm | 3 µm | 4 µm | 6.5 µm |
| 40 % | 2.5 µm | 3 µm | 4.5 µm | 7.5 µm (6.5 µm solved again, 7 µm refused) |
| 50 % | 2 µm | 4.5 µm (3.5 µm solved again, 4 µm refused) | 4.5 µm | 9 µm (7 µm solved again; 8 and 7.5 µm refused) |

Below about 4.5 µm most solutions exist only by the warm start: the cold start goes through the
default model, which has stopped. So the equations of the half-space model have solutions far
below the guard, and the guard, not the equations, is what stops the tool at 8 µm.

**Its force**, kN per mm of width `[run: halfspace]`:

| Exit gauge | 40 %, friction 0.01 | 40 %, 0.02 | 40 %, 0.03 | 40 %, 0.05 | 30 %, 0.02 | 50 %, 0.02 |
|---|---|---|---|---|---|---|
| 12 µm | 0.42 | 2.13 | 6.83 | 37.1 | 1.57 | 2.75 |
| 10 µm | 0.48 | 2.83 | 9.46 | 53.7 | 2.07 | 3.69 |
| 8 µm | 0.67 | 4.10 | 14.4 | 85.1 | 2.98 | 5.39 |
| 7 µm | 0.81 | 5.17 | 18.7 | refused | 3.74 | 6.82 |
| 6 µm | 1.01 | 6.84 | 25.4 | refused | 4.93 | 9.05 |
| 5 µm | 1.33 | 9.63 | 36.8 | refused | 6.93 | 12.8 |
| 4.5 µm | 1.58 | 11.8 | 45.6 | | 8.48 | 15.7 |
| 4 µm | 1.91 | 14.9 | refused | | 10.7 | refused |
| 3 µm | 3.16 | 26.6 | | | 19.0 | refused |

The force goes about as the inverse square of the gauge (4.10 to 14.9 kN/mm from 8 to 4 µm) and
about as the third power of friction (0.67, 4.10, 14.4 kN/mm at 8 µm) `[computed from the
table]`. Forward slip is about 0.2 to 0.5 from 8 µm down. At friction 0.02 and above, from 7 µm
down, the middle zone without slip is 79 to 98 % of the contact and the peak pressure 7 to 44 times
the plane-strain strength `[run: halfspace]`.

### 4.2 Doubled: one strip of twice the gauge

Packs 7 + 7, 6 + 6, 5 + 5, 4 + 4 and 3 + 3 µm at the exit, reductions 30 to 60 %
`[run: doubled]`.

- The half-space model solves every pack down to 3 + 3 µm at friction 0.01, 0.02 and 0.03, and
  down to 3 + 3 to 5 + 5 µm at 0.05.
- The default model solves down to 3 + 3 µm at friction 0.01 and 0.02 (4 + 4 µm at 185 MPa and
  0.02), down to 4.5 + 4.5 µm (150 MPa) or 5.5 + 5.5 to 6 + 6 µm (185 MPa) at 0.03, and nothing at
  0.05.

Force at 50 % reduction and 150 MPa, kN per mm `[run: doubled]`:

| Pack at exit | Default model, friction 0.02 | 0.03 | Half-space model, 0.02 | 0.03 | 0.05 |
|---|---|---|---|---|---|
| 7 + 7 µm | 0.73 | 1.67 | 1.16 | 4.04 | 22.2 |
| 6 + 6 µm | 0.83 | 2.04 | 1.50 | 5.22 | 29.8 |
| 5 + 5 µm | 1.00 | 3.04 | 2.00 | 7.15 | 42.8 |
| 4.5 + 4.5 µm | 1.13 | 4.91 | not run | not run | not run |
| 4 + 4 µm | 1.34 | refused | 2.87 | 10.7 | 67.6 |
| 3 + 3 µm | 3.44 | refused | 4.70 | 18.7 | refused |

At 185 MPa the half-space forces are about 1.9 times these (2.16, 2.75, 3.69, 5.39 kN/mm at
friction 0.02) `[run: doubled]`. A pack of 4 + 4 µm at 185 MPa is, as one strip, exactly the
single sheet of 8 µm at 50 % in 4.1: 5.39 kN/mm in both tables.

### 4.3 Against the published forces: where the result stops being credible

Three yardsticks. (a) Printed forces of thin passes, divided by a width that is printed in two
cases and assumed in the others. (b) What a foil mill can apply: about 3 to 6 kN/mm
(Part 2.1). (c) Printed forces are load-cell totals. In a closed gap part of the load passes from
roll to roll beside the strip (`L-BITE-15`), so force over strip width is an upper bound on the
strip's share `[derived]`.

The published passes, solved with an assumed roll radius and flow stress
`[run: bounds, bounds2]`:

| Published pass | Printed force per width | Half-space model | Default model |
|---|---|---|---|
| single 13.8 → 8 µm, roll 240 mm [TF-CN1207 EX] | 1.9 to 3.75 kN/mm on an assumed 1.2 to 1.6 m | 185 MPa: 0.39 / 2.66 / 9.51 kN/mm at friction 0.01 / 0.02 / 0.03; 250 MPa: 1.07 / 7.13 / 25.5 | 185 MPa: 0.33 / 1.66 / refused; 250 MPa: 0.72 / refused / refused |
| single 19 → 9 µm [LG-CN45B EX] | 1.1 to 1.9 kN/mm on an assumed 1.0 to 1.6 m | 190 to 210 MPa, radius 0.115 to 0.135 m: 0.37 to 0.76 at 0.01; 1.18 to 2.48 at 0.015; 2.86 to 6.04 at 0.02 | 0.35 to 0.58; 0.77 to 1.57; 1.61 to 2.94 or refused |
| doubled 2 × 9 → 2 × 4.5 µm, the same route [LG-CN45B EX] | the same printed force | 0.49 to 0.98 at 0.01; 1.44 to 2.91 at 0.015; 3.29 to 6.80 at 0.02 | 0.43 to 0.69; 0.87 to 1.79; 1.80 to 3.46 or refused |
| doubled (14 + 11.8) → (6 + 5) µm [TF-CN1048 EX] | 2.0 to 2.8 kN/mm (width printed) | 120 to 150 MPa: 0.59 to 1.97 at 0.02; 2.61 to 7.67 at 0.03 | 0.44 to 1.08 at 0.02; 1.10 to 3.34 at 0.03 |
| doubled 2 × 14 → 2 × 6.5 µm [PK-S16 FT] | 3.3 to 5.8 kN/mm (width printed) | 150 MPa: 0.90 to 1.40 at 0.02; 3.34 to 5.13 at 0.03 | 0.62 to 0.84 at 0.02; 1.46 to 2.10 at 0.03 |
| doubled 2 × 13 → 2 × 5 µm [PQF-CN102 EX] | 1.6 to 3.0 kN/mm on an assumed 1.0 to 1.6 m | 150 MPa: 1.47 to 2.29 at 0.02; 6.02 to 9.44 at 0.03 | 0.86 to 1.21 at 0.02; 2.40 to 4.19 at 0.03 |
| four sheets 4 × 12 → 4 × 4 µm [TF-CN1028 EX] | 1.5 to 3.4 kN/mm on an assumed 1.0 to 1.6 m | refused: 67 % is above the models' 65 % reduction limit | refused, the same |

Both models refuse the three doubled passes of 57 to 62 % reduction at friction 0.01 and solve them
at 0.02 `[run: bounds]`; the solved region is patchy, as the earlier note found.

Reading `[derived]`:

- **Friction implied by the printed forces, inside these models.** Hard single-sheet passes to 8
  and 9 µm, and the hard doubled pass to 2 × 4.5 µm: about 0.012 to 0.02 in the half-space model.
  The softer doubled passes: about 0.02 to 0.03, with the flow stress assumed at 120 to 150 MPa.
  These are fits of a model to set-up tables with unknown width, radius and roll-to-roll share.
  They are not friction measurements.
- **Single sheet, half-space model.** At friction 0.03, the demo's value, no result below 12 µm is
  credible: 6.8 kN/mm at 12 µm and 14 kN/mm at 8 µm are above what a mill can apply. At 0.02 the
  force passes 5 kN/mm at 8 µm (50 %), 7 µm (40 %) or just under 6 µm (30 %); below that it is
  not credible. At 0.015 the 9 µm pass sits in the printed band `[run: bounds2]`. At 0.01 the force stays under 2 kN/mm
  down to 4 µm, which looks harmless and is unsupported: nothing says friction is 0.01, and no
  sheet of 4 µm is rolled single.
- **Single sheet, default model.** It reaches the 8 µm floor only at friction 0.02 or less, and
  its force there (3.3 kN/mm at 40 %) is inside the printed band. It cannot serve 7 or 6 µm.
- **Doubled.** Both models reach 2 × 4 µm at friction 0.02 with forces of 1.3 to 2.9 kN/mm
  (150 MPa), inside the printed band of the doubled passes. At 0.03 the half-space model passes
  5 kN/mm at 6 + 6 µm and reaches 10.7 kN/mm at 4 + 4 µm. The doubled floor is therefore an easier case for the tool than the
  single-sheet floor, in solving and in force.
- **Forward slip** of 0.3 to 0.6 is not credible anywhere in these runs. The published remedy is
  friction that varies through the bite [BT-S5 AB]; the one published set of slips for foil passes
  is 10 to 25 % [TF-EP136 EX].
- **The two passes of one route.** At equal friction of 0.015 to 0.02, equal radius and equal
  flow stress the models put the doubled pass 2 × 9 → 2 × 4.5 µm 12 to 22 % above the single pass
  19 → 9 µm (for example 2.18 against 1.81 kN/mm at friction 0.015); at friction 0.01 the
  difference is about 30 % `[run: bounds2]`. The source prints 1800 ± 100 kN for
  both. The lower tensions of the doubled pass account for the model's difference `[derived]`.
  The one-strip treatment is not contradicted, and for the first time by a source that prints
  both kinds of pass on the same mill class.

---

## Part 5. The recommendation

### 5.1 The floors

**Single-sheet last pass.**

| Level | Gauge | What the tool does | Evidence level |
|---|---|---|---|
| Build to | 8 µm and above | solves and reports as for thicker foil, with the thin-gauge marks it has | producers' statements of volume, VP; two patent set-ups, EX; no standard read below 8 µm; no measured pass |
| Cover with a mark | 6 µm to below 8 µm | solves if the model does; every result carries "reported as produced by few (7 µm) or only as trials (6 µm); no published set-up; below every published check" | trade statements, VP; weak for 6 µm |
| Refuse | below 6 µm | no result; text: "no single-sheet aluminium foil below 6 µm is reported, as product or as trial; two patents state that 4.5 µm single sheet is beyond the rolling limit; such gauges are rolled doubled" | absence of any report, plus LG-CN45B EX and LG-CN2019 EX |

**Doubled last pass** (gauge per sheet; the pack is twice that).

| Level | Gauge | What the tool does | Evidence level |
|---|---|---|---|
| Build to | 4.5 µm and above | solves the pack as one strip (9 µm and above) with the mark "one strip of twice the gauge; not validated"; at 4.5 to below 6 µm adds "capacitor-foil gauge; pinholes by agreement, thousands per m² published" | a product standard, EX; producers' sheets, VP; a mill builder's stated minimum, VP; three patents with schedules, EX; one with a force |
| Cover with a mark | 4.0 µm to below 4.5 µm | solves the pack (8 µm strip and above); mark: "at the limit of doubled rolling; published routes use four or six sheets or unequal sheets; no producer's data sheet" | a standard's lower limit, EX; one review, EX; two patents (one abstract only); trade statements, VP |
| Refuse | below 4.0 µm | no result; text: "rolled aluminium foil below 4 µm is not reported as a product of a foil mill; thinner layers are made by beating, by vapour deposition or as laboratory pieces rolled inside other sheets" | one unverified trader's claim against it (3 µm, 2012); laboratory and other-process evidence, FT and VP |

Three more limits belong with the floors, as rules `[derived from Part 2]`:

- A pack of unequal sheets: the partner of a 4.5 µm sheet at most 6.5 µm [TF-CN2022 EX].
- More than two sheets in a pack: refuse as "not modelled", and say that this is the published
  route to 4.0 µm.
- Width: at 4.5 µm the published widths end at 1050 to 1350 mm; a wider pack gets a mark.

### 5.2 What changes in the ranked build list of the earlier note (its Part 4)

The owner's decision that both kinds of pass will be built, and the floors above, change the list
as follows.

| Old rank | Item | New rank | What changes |
|---|---|---|---|
| 1 | Marking, range errors, catalogue | 1 | **Larger, still small.** The floors become one table of data read by the engine, the set-up check, the recipe and the app: two kinds of pass, three levels each. The recipe's product gauge (today "above 8 µm") becomes: single sheet from 8 µm closed, 6 to below 8 µm with the mark, refused below 6 µm; doubled from 4.5 µm per sheet, 4.0 to below 4.5 µm with the mark, refused below 4.0 µm. The capacitor-foil entry takes its range from GB/T 22642 (4.5 to 9 µm, O and H18). The battery entry gets a one-side-bright note (6 µm; 4.5 µm hard for laminated collectors). Guide and register: the 8 µm figure is a floor of strip gauge in the roll gap, which a 2 × 4 µm pack meets. |
| 4 | A force range by gauge | 2 | **Moves up; small.** It is the judge of every thin result, and Part 4.3 shows it decides between friction values. Add: the mill-capacity ceiling of about 3 to 6 kN/mm from the builders' pages; the two new records of LG-CN45B; a line that printed forces include the roll-to-roll share. |
| 2 | Roll gap for single-sheet passes from 12 to 6 µm | 3 | **Split, and smaller.** (a) To an 8 µm strip: this serves both "build to" floors. The half-space model becomes the fallback where the default refuses, as proposed. Thin results are shown at two friction values. From Part 4.3 the pair that brackets the printed forces is 0.015 and 0.02 for hard passes and 0.02 and 0.03 for soft doubled passes; they are model fits, to be replaced by the plant's. (b) From 8 down to 6 µm strip: serves only the rare single-sheet gauges; the model already solves there `[run: halfspace]`; every result marked. **Dropped:** any work on solving below a 6 µm strip. The earlier note's item "its cold start no longer depends on the default model" is not needed: down to 6 µm the model starts cold at friction 0.03 or less `[run: halfspace]`; at friction 0.05 it stops between 7 and 10 µm, which becomes a stated limit. |
| 5 | The doubled pass as one strip of twice the gauge | 4 | **Moves up, to follow the roll gap directly; medium, unchanged.** It no longer waits for the replay phase to be built, only to be believed. Range: 4.5 µm per sheet and above, 4.0 to below 4.5 µm with the mark. It needs no thinner strip than rank 3 (a) gives. The published basis is no longer "none": one route prints equal forces for a single and a doubled pass of nearly the same strip geometry [LG-CN45B EX], and the models agree within 12 to 22 % at friction 0.015 to 0.02 `[run: bounds2]`. Still out of scope: a two-sheet solver, more than two sheets, separation. |
| 3 | Friction for thin passes from a mill log | 5 | Unchanged, inside the replay phase. It now has a stated target: confirm or replace the two friction pairs above, per kind of pass. |
| 6 | Rule rows for the doubled pass | 6 | **A little larger; small.** Add the rules of 5.1 (partner sheet, number of sheets, width), the reduction of at most 50 % for a hard doubled pass [LG-CN45B EX], and the pinhole levels at 4.0 to 5 µm of Part 3.3. |
| 7 | Gauge measurement in the gauge budget | 7 | Unchanged. Add the figures of Part 3.5 for 4.0, 4.5 and 6 µm. |
| 8 | Flow stress for thin foil routes | 8 | Unchanged in size. Add the temper anneal before a hard doubled pass (120 °C for 15 h, strength 200 → 180 MPa) [LG-CN45B EX]. |

Order of work: ranks 1 and 2 at once (they change no model result); rank 3 (a); rank 4; rank 3 (b);
then 5 to 8 with the replay phase.

### 5.3 Data needed to check a model at the floor

**Open data that exist.** None is complete; all are set-up tables or thesis figures, none a coil
log.

| Floor | Record | Has | Lacks |
|---|---|---|---|
| Single 8 µm | TF-CN1207 EX: 13.8 → 8 µm | force range, speed range, entry tension, roll diameter, roughness, oil | width, exit tension, slip |
| Single 8 to 9 µm | LG-CN45B EX: 19 → 9 µm | force, both tensions, roughness, crown, oil temperature, strength of the stock | width, roll diameter, speed, slip |
| Doubled 4.5 µm | LG-CN45B EX: 2 × 9 → 2 × 4.5 µm | the same items | the same |
| Doubled 5 to 6.5 µm | TF-CN1048 EX, PK-S16 FT (its chapter 7 has figures of load, speed and both tensions for the single and the doubled pass), PQF-CN102 EX, TF-CN1011 EX | force; width in the first two | roll diameter, slip, flow stress |
| Doubled 4.0 µm | TF-CN1028 EX (four sheets) | force range, tensions | width, roll diameter; beyond the models' reduction limit |
| Single 7 and 6 µm | none | | everything |

They can bound a model within a factor of about two. They cannot separate friction from flow
stress, or the strip's load from the roll-to-roll share. The pair of LG-CN45B is the best open
check of the one-strip treatment.

**What would have to come from a mill**, per floor one coil:

- roll force from the load cells, and the force with the rolls closed on each other without strip
  at the same gap setting, to take off the roll-to-roll share;
- strip width; work roll diameter and ground crown; roll roughness;
- roll speed and strip exit speed (their ratio is the forward slip);
- both tensions;
- entry and exit gauge; on a doubled pass the gauge of the pack and the weighed gauge of each
  sheet;
- oil temperature and viscosity;
- the strength of the stock entering the pass.

The passes that matter: a single-sheet pass ending at 8 µm (and at 7 µm if the plant has one), and
a doubled pass ending at 2 × 4.5 to 2 × 6 µm, if possible on the same mill within a short time so
that the pair of 4.3 can be repeated with known width and radius.

---

## Part 6. Looked for and not found; not verified

Search was by technical topic only; no plant, company, person or project name was used.

Looked for and not found:

- Any single-sheet aluminium foil below 6 µm, in production or trial. Terms in English, Chinese
  and Japanese: two-side bright, single-sheet rolling, 6 µm, 5 µm, rolling limit, work roll
  diameter.
- A worked example (schedule with force, speed, tensions) of a single-sheet pass ending at 7 or
  6 µm.
- A mill builder's stated single-sheet minimum below 10 µm, or a six-high aluminium foil mill
  with small work rolls and its minimum gauge. One unreliable page says 20-roll mills roll "below
  6 µm" foil; not used.
- Rolled aluminium foil below 4 µm as a coil. Found: one unverified trader's claim (3 µm, 2012).
- Three-sheet pack rolling.
- A producer's data sheet for 4.0 µm foil; a tonnage for 4.0 or 4.5 µm foil beyond the two single
  figures of Part 1.
- A measured force with width and roll diameter for any pass ending below 13 µm; a measured
  forward slip, film thickness or friction coefficient there (unchanged from the earlier note).
- A break rate against gauge; a pinhole count as a function of gauge and particle size together.
- A separation force, or a gauge below which a doubled pack cannot be parted.
- A statement by the authors of a foil roll-gap model of the thinnest gauge it holds for. Fleck
  and Johnson say only that conventional models fail below about 100 µm [LG-FJ87 EX].

Not verified:

- Patents were read as extracts from patent text pages; LG-CN6L as an abstract only. Their numbers
  are the applicants' claims. The strip width and roll diameter of LG-CN45B are not printed.
- GB/T 33143-2022 and GB/T 22642-2008 were read in copies whose tables are partly lost; the
  thickness range of the first and the H18 strength of the second could not be read.
- EN 546 parts 2 to 4, JIS H 4160, GB/T 22638 and ASTM B373 were not read.
- LG-NEWS26 was read as a search snippet of a news index, not as the article.
- "Volume" is the producers' and the trade press's word. No shipment statistic by gauge below
  6 µm was found.
- Whether LG-MINO24 is the source of the catalogue's BF-S25 was not checked.
- Table 6.1 of the thesis PK-S16 (pinholes at 6.02, 6.65, 7.16 and 8.25 µm) was found; its counts
  are not legible in the scan's text.
- The friction values in 4.3 and 5.2 are fits of the tool's models to printed set-ups with assumed
  width, radius and flow stress.
- The engine path (`band_diagnosis.diagnose`) was not run for this note; the earlier note did that
  at 4 to 8 µm. Chatter, heat and the roll stack below 8 µm were not run.

---

## Part 7. Where this reading qualifies the earlier note and the repository's documents

| Where | What it says | What I found |
|---|---|---|
| Earlier note, finding 6 and Part 3.5 | "No source read states or tests" the one-strip treatment | One patent route prints the same force for a single pass 19 → 9 µm and the doubled pass 2 × 9 → 2 × 4.5 µm [LG-CN45B EX]; the models agree within 12 to 22 % at friction 0.015 to 0.02 `[run: bounds2]`. A set-up table, not a test. |
| Earlier note, Part 1.5 and finding 1 | 6 µm battery foil "made in trials or as one-side-bright foil" | The sources read give 6 µm only as one-side-bright (doubled) foil or as an open question; 7 µm is the thinnest stated single-sheet gauge [TF-SMM25b VP, LG-CBEA24 VP, TF-CBEA23 VP]. |
| Earlier note, Part 4.2, rank 2 | the half-space model's guard "moves from 8 µm to where it converges"; cold start to be freed from the default model | It converges to 2 to 4.5 µm `[run: halfspace]`, below every reported floor. The floors of this note, not convergence, should set the guard: 6 µm strip, marked below 8 µm. |
| Earlier note, Part 4.4, question 5 | default: "no result below 6 µm single sheet until a log exists" | Agrees; this note gives the reason (no report of rolling) and makes it a refusal in the recipe too. |
| Earlier note, Part 3.3 | Stone "almost twice too high" in one test series | For 8 µm on a 240 mm roll Stone needs friction 0.008 to 0.011 `[computed]`; at 0.02 it is 1.8 to 2.5 times too high `[run: formulas]`. |
| `band_products.py`, `battery_collector_foil`, mill minimum "1 × 12 µm or 2 × 6 µm" [BF-S25] | a builder's figure | Still what builders publish [LG-MINO24 VP, LG-DAN VP]; producers roll 8 µm single sheet. The catalogue should hold both and say which is which. |
| `band_diagnosis.py:2817`, force range 0.9 to 2.3 kN/mm | applied to every foil-model result below 20 µm | The printed thin passes span 1.1 to 5.8 kN/mm per strip width, and a mill's capacity is about 3 to 6 kN/mm (Parts 2.1, 4.3). |
| `recipe_search.py:307`, product gauge above 8 µm | one bound for every product | Should depend on the kind of last pass (5.1). |
| Guide 10.1, `L-BITE-12`, `L-BITE-13` | the foil models' floor is 8 µm | As a floor of strip gauge in the roll gap this is exactly the pack of 2 × 4.0 µm and the single sheet of 8 µm. It needs to move only for single-sheet 7 and 6 µm. |

---

## Sources

### Existing ids used (not searched again unless "here")

TF-STD25, TF-SMM21 (**read further here**: the sentences on the smallest gauge by kind of
rolling), TF-SMM24, TF-SMM25a, TF-SMM25b (**read further here**: the slide question on 6 µm, the
2024 tonnage), TF-CBEA23 (**read further here**: "4 µm and 4.5 µm", "9, 8 µm doubled"),
TF-GB3198, TF-AMC, TF-NOS, TF-SAM, TF-ASE, TF-EP340, TF-EP136, TF-CN1207, TF-CN1216, TF-CN1048,
TF-CN1011, TF-CN1028 (**read further here**: background and results of the granted text
CN 102899531 B), TF-CN2022 (**read further here**: the three examples), TF-NIE24 (**now FT**: all
sections of the open-access paper), TF-REN20, TF-XIA17 (still CIT), TF-BOR24, TF-IMS, TF-EMG
(**read further here**: range from 0.5 µm), TF-ICAA (**identified here**: Sanders R.E.,
Hollinshead P.A., Simielli E.A. (2004) "Industrial development of non-heat treatable aluminum
alloys", Proc. ICAA9, p. 53) (`thin-foil-4-to-8-micron.md`); BF-S1, BF-S25
(`products-battery-foil.md`); PK-S16 FT (**the thesis file was downloaded and text-searched
here**: grain size and elongation, Table 6.1, broken matt, chapter 7), PK-S18, PK-S30
(`products-packaging-foil.md`); PQF-YST846, PQF-CN102 (`product-requirements-foil.md`); HX-S39
(`products-heat-exchanger-litho.md`); BT-S5 AB, BT-S28 EX, BT-S40 (**EX here**: abstract, figure
captions and text fragments of Keleş and Dündar 2007 on an academic file-sharing page), BT-S47
(`gap-bite-tribology.md`); limitation rows `L-...` = `docs/limitations.md`; guide =
`docs/band-diagnosis.md`.

### New sources (`LG-`)

| id | Citation | URL | Read |
|---|---|---|---|
| LG-FUK90 | Fukui K., Shimizu J., Makimoto S. (1990) "Aluminum foil", J. Japan Inst. Light Metals 40:712 (in Japanese) | https://doi.org/10.2464/jilm.40.712 | EX (sections 2.1 to 2.5 as returned) |
| LG-MAT17 | Matsuoka H., Higashi N. (2017) "Aluminum foil", J. Japan Inst. Light Metals 67(12):641-652 (in Japanese) | https://www.jstage.jst.go.jp/article/jilm/67/12/67_671206/_pdf | EX (sections 2.5 to 2.9) |
| LG-UACJ20 | Nishio H., Yamamoto K., Hashimura T. (2020) "Material quality specification for PTP aluminum foil", a producer's technical reports 7:68-73 (in Japanese) | https://www.uacj.co.jp/development/rd/review/vol7no1/pdf/vol7no1_10.pdf | EX (section 3) |
| LG-UACJF | "Plain foil", a foil producer's product page (alloys, gauges, alloy 8021) (in Japanese) | https://ufo.uacj-group.com/products/foil.html | VP |
| LG-TOY | A foil producer's business guide (thickness chart from 5 µm) (in Japanese) | https://www.toyal.co.jp/common/img/company/pdf/business_guide-ja.pdf | VP (extract) |
| LG-HM | "Ultra thin aluminum foil 4.5 micron", a vendor page | https://www.aluminum-hm.com/application/ultra-thin-aluminum-foil/ | VP |
| LG-CHAL | "0.0045mm ultra-thin aluminum foil", a vendor page | https://www.chalcoaluminum.com/knowledge/ultra-thin-aluminum-foil-2505-lx/ | VP |
| LG-TMR | "Aluminium foil for capacitor", a vendor page with a specification table | https://www.tmraluminum.com/market/aluminium-foil-for-capacitor/ | VP |
| LG-CNMN21 | "New progress in aluminium foil for lithium-ion batteries (3)" (2021-11-04), a non-ferrous metals daily (in Chinese); part of the series of TF-SMM21 | https://www.cnmn.com.cn/ShowNews1.aspx?id=431394 | VP (long extract) |
| LG-CBEA24 | Report of a talk on battery foil market and technology (2024-11-19), a battery industry site (in Chinese) | http://www.cbea.com/cbis2404/202411/817779.html | VP |
| LG-BM06 | "The thinnest aluminium foil of the country produced in batches" (2006-06-26), a building-materials news page (in Chinese) | http://www.bmlink.com/news/462017.html | VP |
| LG-NEWS26 | News item on 0.005 mm × 2 × 1695 mm foil in volume production (2026-12-03), an aluminium news index (in Chinese) | https://news.cnal.com/enterprise/ | VP (snippet only) |
| LG-ZR12 | "Latest thin aluminium foil" (2012-06-11), a trader's news page claiming 0.003 mm foil | http://zrindustrial.com/html_news/0003mm-aluminum-foil-3.html | VP (unverified claim) |
| LG-MR26 | A market-research page on battery foil (2026-08-22) (in Chinese) | https://m.inwwin.com.cn/2189/view-1208619-1.html | VP (extract; not used, contradicted) |
| LG-CUED | Half-year report 2026 of a copper foil producer (electrodeposited lithium-battery copper foil of 4.5 to 6 µm) (in Chinese) | https://disc.static.szse.cn/disc/disk03/finalpage/2026-08-27/bc440546-fb6b-4456-b2ca-256b8f3807ae.PDF | VP (extract) |
| LG-ACH | "Aluminium foil rolling mills", a mill builder's page | https://www.achenbach.de/en/machines-equipment/optimill-rolling-mills/optimill-foil-rolling-mills/ | VP |
| LG-ACHW | A chamber of commerce page on the same mill builder | https://weltmarktfuehrer-sw.de/en/unternehmen/achenbach/ | VP |
| LG-DAN | "Aluminium foil rolling mills", a mill builder's page | https://www.danieli.com/en/products/products-processes-and-technologies/product-lines/aluminium-foil-rolling-mills_26_177.htm | VP |
| LG-PRI | "Aluminum foil rolling mills", a mill builder's page | https://www.primetals.com/en/portfolio/solutions/cold-rolling/non-ferrous/aluminum/aluminum-foil-rolling-mill/ | VP |
| LG-MINO18 | "New foil finishing mill" (2018-01-12), a mill builder's news page | https://mino.it/laminazione-sottile-foil-finishing-mill/ | VP |
| LG-MINO24 | "The all-under-one-roof plant manufacturer, Part II" (2024-11-08), a trade journal (battery foil finishing mill) | https://aluminium-journal.com/the-all-under-one-roof-plant-manufacturer-part-ii | VP |
| LG-MINOCU | "New state of the art copper foil rolling mill" (2020-02-28), a mill builder's news page | https://mino.it/lingbao-jinyuan-zhaohui-copper/ | VP |
| LG-HY | Two pages of one mill builder: "Aluminum foil rolling mill" and "Foil finishing rolling mill" | https://etwinternational.com/1-5-aluminum-foil-rolling-mill-c6319j17813.html ; https://www.hykjgs.net/rolling-equipment/aluminum-foil-rolling-mill/foil-finishing-rolling-mill.html | VP |
| LG-HZ | "Aluminum foil rolling mill", a mill builder's page | https://www.hengzhongheavy.com/products_details_1/Aluminum_foil_rolling_mill.html | VP |
| LG-VIG | "Rolling mills", a mill builder's page | https://vigaluminyumsistemleri.com/en/urunler/detay/rolling-mills | VP |
| LG-GLS | A foil producer's corporate brochure (mills and separators) | https://www.glsind.com/public/storage/media/175611145250.pdf | VP (extract) |
| LG-ASAS | A flat-products catalogue of a producer (foil mill, separating and slitting lines) | https://www.asasaluroll.com.tr/sites/1/upload/files/yassi-mamuller-katalog-151.pdf | VP (extract) |
| LG-PROT | "Ultra-thin metal foil (precision rolled foil)", a producer's page (in Japanese) | https://www.metals.proterial.com/technology/mat/02.html | VP |
| LG-B479 | ASTM B479-19, Annealed aluminum and aluminum-alloy foil for flexible barrier, food contact, and other applications | https://store.astm.org/b0479-19.html ; text of scope, Table 2 and notes in a copy at https://www.normadoc.com/media/file/1b/ef/26213ef991a09691757eaa3e6c37.pdf | EX |
| LG-EN5461 | EN 546-1:2006, Aluminium and aluminium alloys, Foil, Part 1 | https://standards.iteh.ai/catalog/standards/cen/49cf9fe5-40c2-47d8-a003-1e632f2ad140/en-546-1-1996 | AB (catalogue abstract and summary) |
| LG-GB22642 | GB/T 22642-2008, Aluminium foil for electronic and power capacitors (in Chinese) | https://www.guifanku.com/935182.html | EX (scope, Tables 1 to 7, partly garbled) |
| LG-GB3616 | GB/T 3616-1999, Aluminium foil for power capacitors (replaced) (in Chinese) | https://www.bzxz.net/bzxz/60737.html | EX |
| LG-GB33143 | GB/T 33143-2022, Aluminium and aluminium alloy foils for lithium ion batteries (in Chinese) | https://www.bzxz.net/bzxz/195767.html | EX (text without most table contents) |
| LG-CN45B | CN application 202510876590 (published 2025-10-17), Production method of ultra-thin 4.5 µm battery aluminium foil and use in a composite current collector | https://www.xjishu.com/zhuanli/23/202510876590.html | EX (long: background, the technical scheme with all five passes, effects) |
| LG-CN2019 | CN application 201911382279 (published 2021-06-29), Production method of two-side-bright aluminium foil for lithium battery collectors (0.009 mm) | https://www.xjishu.com/zhuanli/23/201911382279.html | EX (long) |
| LG-CN6L | CN 118045862 A (published 2024-05-17), Aluminium foil preparation method based on six-layer rolling | https://exa.ai/library/legal/patent/6hpwb33fd12 | AB |
| LG-CN2023 | CN application 202310972354 (published 2023-11-08), Ultra-thin aluminium foil, preparation and use (supercapacitors) | https://www.xjishu.com/zhuanli/24/202310972354.html | EX |
| LG-CN1022 | CN 102284483 B (2011), Production process for rolling light gauge (double-zero) aluminium foil | https://patents.google.com/patent/CN102284483B/en | EX |
| LG-WO17 | WO 2017/158989 A1, Aluminum foil for ultraviolet light reflecting materials | https://patents.google.com/patent/WO2017158989A1/en | EX (one paragraph) |
| LG-FJ87 | Fleck N.A., Johnson K.L. (1987) "Towards a new theory of cold rolling thin foil", Int. J. Mech. Sci. 29(7):507-524 | https://doi.org/10.1016/0020-7403(87)90012-9 ; text read on https://www.academia.edu/56249922/ | EX (long: sections 1, 2, 4 to 6 and 8 of a scanned copy) |
| LG-SR98 | Sutcliffe M.P.F., Rayner P.J. (1998) "Experimental measurements of load and strip profile in thin strip rolling", Int. J. Mech. Sci. 40(9):887-899 | https://doi.org/10.1016/s0020-7403(97)00138-0 | AB (as shown on a citing page) |
| LG-LE00 | Le H.R., Sutcliffe M.P.F. (2000) "Analysis of surface roughness of cold-rolled aluminium foil", Wear | https://www.sciencedirect.com/science/article/abs/pii/S0043164800004415 | EX (publisher preview: abstract, introduction, conclusions) |
| LG-HUA23 | Huang Q. (2023) "Research progress on key equipment and technology of high quality steel plate and strip rolling", J. Mech. Eng. 59(20):34 (in Chinese) | https://doi.org/10.3901/jme.2023.20.034 | EX (the part on multi-roll mills and limiting thickness) |
| LG-LIU26 | Liu X. et al. (2026) "Theoretical investigation on the critical thickness conditions and development of a minimal producible thickness model for thin strip rolling", Metals 16(8):874 | https://doi.org/10.3390/met16080874 | AB |
| LG-ZHA25 | Zhang K. et al. (2025) "Study on the formation and evolution mechanism of pinhole in aluminum foil for the lithium-ion battery soft packaging", Coatings 15(4):472 | https://www.mdpi.com/2079-6412/15/4/472 | EX |
| LG-TMS27 | Khot S. et al., "Evolution and fragmentation of Fe-containing intermetallic particles during processing of 8xxx series aluminium alloy from casting to ultra-light gauge foil", abstract for a 2027 annual meeting | https://www.programmaster.org/PM/PM.nsf/ApprovedAbstracts/0130B06C9AEEA62185258E3400411C96?OpenDocument= | AB |
| LG-KIT89 | Kitagawa K. (1989) "(001) texture in aluminum leaf fabricated by hammering", J. Japan Inst. Light Metals 39:169 (in Japanese) | https://doi.org/10.2464/jilm.39.169 | EX (abstract and method) |
| LG-LIN15 | Linda S.B. et al. (2015) "Fabrication of thin Al-foils using vacuum evaporation technique", Proc. DAE-BRNS Symp. Nucl. Phys. 60:998 | http://www.sympnp.org/proceedings/60/G48.pdf | EX |
| LG-GAU | Gauge pages: a foil thickness gauge product page; a gauge maker's aluminium page; seminar slides "Strip thickness measurement in cold rolling mills" (2025) | https://www.thermofisher.com/order/catalog/product/10144550 ; https://globalgauge.com/industries/aluminum/ ; https://www.coppercouncil.org/wp-content/uploads/2025/03/TS25-Roller.pdf | VP (two pages); EX (slides) |
| LG-MLI | Multilayer insulation: a supplier's materials reference and product sheet; a laboratory's materials specification (2011); a supplier's product list | https://www.efcryo.com/engineering-guide/mli-materials-technical-reference/ ; https://indico.gsi.de/event/1420/attachments/2979/3746/F-TG-K-2.34e_MLI_Materials_20110404.pdf ; https://www.kk-inoue.co.jp/data/pdf/super_insulation_en.pdf | VP |
| LG-CAB | Two cable shielding tape makers' pages | https://taokron.com/duct-materials/cable-shielding-foil ; https://shenglanmat.com/product-28/ | VP |
| LG-LAB | Laboratory foil: a laboratory roll programme; a research-materials supplier's foil pages; a thin-foil maker's notes on deposited foil | https://www.alujet-universal.de/fileadmin/user_upload/Sortimente/Alujet-Universal_Sortimente_Laborprogramm_EN.pdf ; https://www.goodfellow.com/usa/aluminium-foil-light-tight-group ; https://lebowcompany.com/about-foils-2 | VP |

---

## Files

- `docs/dev/gap-implementation/prototypes/thin-foil-lowest-gauge/lg_checks.py`: the check script
  (run from the repository root with
  `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python3.12 ... [section ...]`; read-only; it imports
  `physicroll`, reads one committed scenario for its header line and prints). Sections `mattress`,
  `halfspace`, `doubled`, `bounds` and `bounds2` lower the 8 µm guard in the memory of the process
  and restore it. Sections `formulas` and `film` evaluate published formulas and call no model.
  Each half-space solve is stopped by the script after 120 s; none reached that.
- `docs/dev/gap-implementation/prototypes/thin-foil-lowest-gauge/lg_checks.out`: its output of
  2026-12-06 against commit `2bdecc3`, made in five calls (`commit formulas mattress`; `halfspace`;
  `doubled bounds`; `bounds2`; `film`). The half-space and doubled sections take about 25 minutes
  each on one core; the rest under two minutes together.

Every `[run: name]` number above is in section `name` of that output. The `[computed]` numbers
are: forces divided by widths; reductions from printed gauge pairs; percentages of gauges; lengths
and masses at 2700 kg/m³; tension in N per metre as stress times gauge; mg/cm² converted at
2.70 g/cm³; and the friction at which Stone's formula returns 8 µm, by proportion from
`[run: formulas]`.
