# Product requirements for the thin strip families: what each product is rejected on, and what in rolling drives it

Research for the planned per-pass reject table of `physicroll`. Date of reading: 2026-11-25.
Products covered (8): `can_body_stock`, `can_end_stock`, `closure_sheet`, `transformer_strip`,
`brazing_sheet_tube`, `brazed_fin_stock`, `hvac_fin_stock`, `litho_sheet`.
The foil families are not covered here.

In the repository: written for the owner's decision on a per-pass reject table, before anything of it
was built. The script the report calls `work/calc.py` is
`docs/dev/gap-implementation/prototypes/product-requirements-research/pqs_calc.py`; the downloads are
not kept. The foil families are in [product-requirements-foil.md](product-requirements-foil.md). The
report lists statements of the catalogue that this reading contradicts or qualifies; see the README
of this folder for which are corrected.

## How to read the tags

Every number carries how it was seen. A tag is never upgraded.

- `FT`: full text read; the part read is named in the source list.
- `EX`: excerpt, search-reader extract, or the machine-extracted text of a standard shown on a
  document-share preview. For such standards the table cells are assigned to rows as read; where
  the extraction scrambled a table this is said.
- `AB`: abstract only.
- `VP`: vendor, trade or teaching page.
- `CIT`: seen only as a citation.
- `[computed]`: my arithmetic; the script is `work/calc.py` in this folder.
- `[derived]`: my inference from quoted statements.
- `[from memory]`: recalled, not verified.
- "as printed": transcribed although it looks odd.

Existing sources keep their ids (`HX-`, `P4-`, `PK-`, `TM-`). New sources start with `PQS-`.
"Tool today" in the matrix is taken from Part 6 of `phase4-repo-and-framing.md`; "not listed"
means the class is not among its 38 rows.

Limits from Chinese product standards are quoted because their text could be read. They are not
the contract of any one customer. Nothing here was checked on a mill.

---

## The findings that matter most

1. **Numeric reject tables now exist for seven of the eight products.** They come from standards
   whose text could be read: GB/T 40319-2021 (can body, end, tab, bottle-cap stock)
   [PQS-GB40319 EX], YS/T 91-2020 (closure) [PQS-YS91 EX], GB/T 32183-2015 and YS/T 421-2017
   (litho) [PQS-GB32183 EX; PQS-YS421 EX], YS/T 95.1-2015 (HVAC fin) [PQS-YS951 EX], JIS Z
   3263:2002 (brazing sheet) [PQS-JISZ3263 FT tables], EN 14121:2009 (electrical strip)
   [PQS-EN14121 FT preview]. EN 541, EN 485-4, EN 683-2 (O and H2x table), ASTM B209 and
   GB/T 3880 were not opened beyond a scope page or a secondary summary. Brazed fin stock has no
   opened standard for clad fin; its numbers are vendor values.

2. **Flatness limits in I-units from a primary text.** Can, end, tab and cap stock: off-line
   reading not above 10 I after tension levelling and not above 60 I without it; on-line
   shapemeter under strip tension, 95 % of readings not above 15 I [PQS-GB40319 EX, clause
   6.2.8; "should not" wording]. CTP litho strip: not above 6 I when the buyer orders flatness
   [PQS-GB32183 EX, clause 4.3.5]. The catalogue lists I-unit limits for litho as "not found".

3. **Thickness tolerance is absolute and tight, 1 to 4 % of gauge.** Can family at 0.160 to
   0.300 mm: ±0.005 mm local and ±0.003 mm coil average [PQS-GB40319 EX, Table 5], which is
   ±1.9 % and ±1.1 % of 0.265 mm `[computed]`. Litho ±0.005 mm at 0.20 to 0.30 mm
   [PQS-GB32183 EX]. Closure ±0.005 mm at 0.150 to 0.250 mm [PQS-YS91 EX]. HVAC fin ±0.004 mm
   at 0.080 to 0.115 mm [PQS-YS951 EX], ±4.2 % of 0.095 mm `[computed]`. Brazing sheet in JIS is
   loose: ±0.03 mm at 0.25 mm and below [PQS-JISZ3263 FT Table 11].

4. **Earing is two-sided and is not a per-pass quantity.** Can makers ask for 0.5 to 3 %
   [PQS-HUM04 FT]; the standard says not above 3 % for body stock [PQS-GB40319 EX, Table 10];
   one producer guarantees not above 4.0 % in its own free-draw test [HX-S38 FT here]. It is
   set by the hot-band texture (hot-mill exit or coiling temperature 260 to 315 °C moved the cube
   share from 16 to 35 %) and by the total cold reduction: lowest earing near 75 % total
   reduction [PQS-HIR08 EX] or near 60 % [PQS-SPR93 AB], while H19 strength needs 87 to 92 %
   [PQS-HUM04 FT; PQS-HIR05 EX]. No link to speed, tension or roll finish was found.

5. **Clad ratio has a published tolerance, and cold rolling moves the clad share.** JIS Z 3263
   Table 10: ±1 point at 5 to 6 %, ±1.5 at over 6 to 8 %, ±2 at over 8 to 13 %, ±3 at over 13 to
   18 % clad per side [PQS-JISZ3263 FT]. One industrial coil of 4343/3003/4343: both-side clad
   share 18.7 % after hot bonding, 24.7 % at 0.3 mm after six cold passes and one interanneal
   [PQS-KRO24 FT]. The catalogue lists clad-ratio tolerance and a brazing-sheet schedule as
   "not found".

6. **Sag resistance depends on the final cold reduction, and the sources disagree on the
   optimum.** Clad Al-Mn sheet: best near 30 %, worse both below and above [PQS-TOH87 EX].
   Production clad fin: "a narrow range of final cold reduction" [PQS-ORT96 AB]. Unclad
   3003-type fin foil at 0.07 mm: sag falls steadily from 20 to 50 % final-pass reduction
   [PQS-JIN18 FT]. A product window must therefore be entered per product; it cannot be a
   constant of the tool.

7. **Litho rejects are surface rejects with numbers.** Transverse Ra 0.15 to 0.28 µm, spread
   inside one coil ±0.02 µm, Rz not above 2.5 µm [PQS-GB32183 EX; PQS-YS421 EX]. Chatter marks
   and roll marks "not visible"; herringbone not allowed [PQS-YS421 EX, Table 9]. The standard
   itself defines feed marks as caused by uneven roll grinding [PQS-YS421 EX, 2007 edition,
   clause 3.1]. The only quantified rolling link remains reduction per pass: 64 % in the first
   pass gave pickling-test scores 3 to 4 against 2 to 3, with torn regions about 20 µm wide
   [HX-S25 EX here].

8. **Published set-ups of the last cold passes** (one each, none with tensions):
   can body on a three-stand tandem, up to 60 % per stand, up to 2000 m/min, loads up to
   1000 t per m width, kerosene with 2 to 5 % additives [PQS-WIN99 FT]; can end 2.7 → 0.77 mm
   in two passes on a four-high, then → 0.27 mm in two or three passes on a six-high, single
   stand, then 150 °C for 4 h [PQS-MOR13 FT]; brazing sheet 6 → 0.3 mm in six passes with an
   interanneal at 0.8 mm, forces 4800 → 1800 kN, coil surface up to 140 °C [PQS-KRO24 FT];
   transformer strip 7.07 → 4.2 → 2.8 → 1.9 mm [PQS-TRV VP].

9. **Many reject classes of these products are made after or before the cold mill.** Residual
   oil, re-oil, DOS and coating weight (can, closure) are set on the finishing line. Burr and
   edge (transformer not above 0.02 to 0.05 mm, litho not above 0.080 mm) are set at slitting.
   Conductivity is set by purity and anneal. H2x properties and the brush-water class of fin
   stock are set by the final anneal. Earing and graining streaks are set mostly in hot
   rolling. For all of these the planned table should print "no model", with the limit.

10. **Against the tool's 38 classes.** A per-pass margin exists today only for chatter, strip
    exit temperature, the herringbone reduction band, forward slip, the ridge criterion and the
    mill limits. Thickness, flatness and profile have case-pass parts but no comparison with
    the product limits found here. Earing, sag, clad ratio, conductivity, lacquer adhesion,
    graining streaks, side camber, surface roughness against a product window, and baked
    strength are not listed in Part 6 at all.

---

## 1. Can body stock (`can_body_stock`)

### 1.1 What it is rejected on

| Class | Limit | Source |
|---|---|---|
| Thickness | ±0.005 mm local, ±0.003 mm average, at 0.160 to 0.300 mm; ±0.008 and ±0.005 mm above 0.300 to 0.560 mm | PQS-GB40319 EX, Table 5 |
| Thickness | ±0.0002 in (±5.08 µm `[computed]`) at 0.0100 to 0.0130 in; ±0.0003 in above, to 0.0200 in | HX-S38 FT here |
| Thickness, history | "within 5·10⁻⁶ m"; 7.5 to 10 µm in 1978, 5 µm in 1993 | PQS-WIN99 FT; PQS-HUM04 FT (unit printed "mm" in the extract; µm meant) |
| Width | +1.5 / 0 mm at over 1000 to 1650 mm; +2.0 / 0 above | PQS-GB40319 EX, Table 6 |
| Side camber | not above 1.0 mm in any 2000 mm | PQS-GB40319 EX, 6.2.5 |
| Waviness, free on a table | body stock: centre or quarter wave height ≤12 mm, edge wave ≤6 mm, ≤6 waves per m | PQS-GB40319 EX, Table 7 (column order as read) |
| Flatness, I-units | off-line ≤10 I levelled, ≤60 I unlevelled; on-line under tension 95 % ≤15 I | PQS-GB40319 EX, 6.2.8 |
| Flatness, producer | "suitable for feeding a cupping press"; no number | HX-S38 FT here |
| Coil build | layer offset ≤2 mm, telescoping ≤5 mm; no collapsed coil | PQS-GB40319 EX, 6.2.9, 6.9.3 |
| Roughness | Ra 0.25 to 0.65 µm ("should be") | PQS-GB40319 EX, 6.2.10 |
| Strength, 3104-H19 | Rm 280 to 330 MPa, Rp0.2 255 to 310 MPa, A50 ≥4 %, at 0.160 to 0.450 mm | PQS-GB40319 EX, Table 8 (row assignment as read) |
| Strength after bake | 205 °C, time by agreement: Rm 260 to 310 MPa, Rp0.2 235 to 290 MPa | PQS-GB40319 EX, Table 9, 7.3.2 |
| Strength, producer | yield 37.0 to 43.0 ksi (255 to 296 MPa), typical target 40.0 ksi; baked yield after 20 min at 400 °F 35.0 ksi (241 MPa), printed under "Typical Min."; elongation ≥4.0 % | HX-S38 FT here |
| Earing | ≤3 % (body); ≤5 % (draw-redraw); cup test GB/T 5125 | PQS-GB40319 EX, Table 10 |
| Earing | 0.5 to 3 % of cup height; a minimum of usually 0.5 % is specified so that 45° ears remain | PQS-HUM04 FT |
| Earing, producer | ≤4.0 % in a free-draw mini die test | HX-S38 FT here |
| Oil | pre-oil 250 ± 75 mg/m² per side ("should be"); washed surface residual ≤30 (unit column lost; mg/m² per side `[derived]`) | PQS-GB40319 EX, Table 11 |
| Oil, producer | re-oil ±50 % around 16 and 25 mg/ft² per side (172 and 269 mg/m² `[computed]`) | HX-S38 FT here |
| Surface, not allowed | dents, holes, rolled-in metal or non-metal, peeling, corrosion; no splice | PQS-GB40319 EX, Table 13, 6.9.4 |
| Surface, slight only | chatter marks, oil dirt, bright and dark stripes, knife-back marks, feed marks, herringbone ("pine-branch pattern"), ridges, bright lines, colour difference, black streaks, pick-up, oil spots | PQS-GB40319 EX, Table 13 |
| Surface, allowed if coating stays whole | roll marks, roll grinding marks, scratches, sticking marks | PQS-GB40319 EX, Table 13 |
| Edge | no edge cracks, raised edge or burr; producer: burr ±0.002 in (0.051 mm) | PQS-GB40319 EX, 6.9.2; HX-S38 FT here |
| Metal cleanliness (informative) | hydrogen ≤0.15 mL per 100 g; LiMCA N20 ≤15 000 per kg | PQS-GB40319 EX, Annex A |

### 1.2 Where each reject arises

- **Earing: upstream, plus total cold reduction.** A hot tandem mill gives heavy deformation
  without recrystallisation between stands; the coil then recrystallises to a strong cube
  texture [PQS-HUM04 FT; PQS-SMS16 VP: recrystallisation above 320 °C]. Hot-band exit
  temperature 260 → 315 °C: rolling-texture share 54 → 6 %, cube share 16 → 35 % [PQS-HIR05 EX].
  Cold rolling then rotates cube toward the rolling texture; 45° ears grow with reduction
  [PQS-HIR05 EX]. Earing also depends on press lubrication, blank-holder pressure and alignment
  [PQS-HUM04 FT], which is why a producer's limit names its own test [HX-S38 FT here].
- **Strength: total cold reduction and coil temperature.** H19 (Rm 295, Rp 285 MPa, A 2 %) by
  87 % cold reduction from about 2.5 mm to 0.3 mm [PQS-HUM04 FT]. The coil is stabilised at
  about 150 °C, in a furnace or "integrated into the cold rolling"; recovery already occurs at
  this temperature [PQS-WIN99 FT]. A water-based route lets the coil self-soften at 160 to
  220 °C [PQS-US458 EX, can-lid strip].
- **Thickness: last stand.** "One of the key aspects"; profile and shape control named with it
  [PQS-WIN99 FT]. Can-stock mills "provide extremely narrow strip gauge and flatness
  tolerances" [HX-S36, text seen in a search extract].
- **Flatness: mill plus tension leveller.** "Very stringent flatness requirements are achieved
  by combinations of mill control and by the use of tension levellers" [PQS-TAL1301 EX].
- **Surface for the body maker: last stand.** Surface finish affects lubricant retention and
  pick-up on dies, "shown to be very important in the production of beverage cans"
  [PQS-TAL1301 EX]. No roll-roughness number for can stock was found; the strip window is Ra
  0.25 to 0.65 µm [PQS-GB40319 EX].
- **Holes and tear-offs: casting.** Particles above 100 µm "may cause holes in the final
  product" [PQS-WIN99 FT].
- **Oil amount: finishing line** (washing, electrostatic pre-oiling at 45 to 65 °C)
  [PQS-GB40319 EX, Annex A.3].

### 1.3 Set-up of the last cold passes

- Three-stand tandem; reduction per stand up to 60 %; speed up to 2000 m/min; roll load up to
  1000 t per m of width; power up to 3000 kW per m; kerosene with 2 to 5 % lubricant additives;
  final gauge 0.25 mm [PQS-WIN99 FT, section 2.1.6].
- Hot band 2.5 mm (3 to 4 stand hot tandem), final 0.3 mm [PQS-HUM04 FT]: 88.0 % total, a mean
  of 50.7 % per stand over three stands `[computed]`. Stand-by-stand gauges were not found.
- Single-stand, two-, three- and four-stand cold mills are all built for can stock; total
  reduction above 90 %; multi-stand mills on rolling oil need extra cooling "to keep the strip
  temperature in a required range" [PQS-SMS16 VP]. A new two-stand mill for can stock is
  ordered with active damping of third-octave chatter because multi-stand mills chatter at high
  speed [PQS-CHAT VP].
- Coolant: kerosene-type oil on the "vast majority" of aluminium cold mills; "a small number"
  use water-based emulsion, which stains unless the strip leaves above about 100 °C
  [PQS-EP237 EX, as printed "1000C"]. Emulsion on a multi-stand mill, applied before the last
  stand and blown off after it, with a 12 % oil emulsion, is an old published practice
  [PQS-ALC64 AB]. Cold-mill metal temperature 20 to 200 °C [PQS-STLE17 VP]; operating
  temperature about 121 °C [PQS-AXA VP].
- Tensions: not found.

### 1.4 Published sensitivities

| Property | Setting | Link | Source |
|---|---|---|---|
| Earing type | total cold reduction | 0/90° ears at 20 %, about zero at 60 %, 45° ears above | PQS-SPR93 AB |
| Earing | total cold reduction, recrystallised hot band | minimum near 75 %; six-ear profile there; only weak 45° ears even at 92 % when the hot band had 35 % cube | PQS-HIR08 EX; PQS-HIR05 EX |
| Earing | hot-band exit temperature | 260 °C (unrecrystallised): strong 45° ears at every reduction | PQS-HIR05 EX |
| Earing | process route | above 2 % conventional, 1 % or less with continuous hot finishing and self-anneal | PQS-SMS16 VP |
| Earing | number of cold passes | 2.3 → 0.58 mm in 5, 7 or 9 passes at equal speed: more passes, smaller texture gradient and less earing (laboratory) | PQS-HU11 EX |
| Strength | total reduction | H19 at 87 %; stage-IV slope about 50 MPa per unit strain measured on 5182, plant curve below laboratory curve | PQS-HUM04 FT; P4-POO11 EX |

### 1.5 Model range

- Cold exit gauges: about 0.245 to 0.30 mm final (0.265 to 0.380 mm in the older standard
  [PQS-YS435 EX]); 0.230 to 0.450 mm in GB/T 40319. Alloy 3104, temper H19.
- Flow stress: only end points found (H19 Rp0.2 255 to 310 MPa). No hardening law for 3104 at
  cold-rolling strain, rate and temperature was found; an as-cast law at low rate exists
  [PQS-VHA02 AB].
- Outside a single-stand four-high screen: the usual mill is a tandem (inter-stand tension and
  speed coupling); some mills run emulsion; strip temperature is managed as a limit.

---

## 2. Can end and tab stock (`can_end_stock`)

### 2.1 What it is rejected on

| Class | Limit | Source |
|---|---|---|
| Thickness | as can body: ±0.005 mm local, ±0.003 mm average at 0.160 to 0.300 mm | PQS-GB40319 EX, Table 5 |
| Thickness, producer | ±0.0002 in at 0.0078 to 0.0129 in, on 99.7 % of readings, bare; ±0.00015 in by inquiry for wide coated end stock | HX-S38 FT here |
| Width, slit | +0.2 / −0.2 mm at ≤100 mm; +0.6 / 0 at over 100 to 200 mm; tab ±0.008 in at 0.70 to 3.5 in | PQS-GB40319 EX; HX-S38 FT here |
| Waviness | wave height ≤3 mm (centre and edge), ≤3 waves per m | PQS-GB40319 EX, Table 7 |
| Waviness, producer | edge wave or buckle height ≤0.125 in (3.2 mm); buckle height to length ≤1 % (bare) | HX-S38 FT here |
| Flatness, I-units | as can body: ≤10 I levelled | PQS-GB40319 EX, 6.2.8 |
| Strength, 5182 | H19 and H39: Rm 400 to 480 MPa, Rp0.2 370 to 440 MPa; H48: 370 to 420 and 320 to 380 MPa; A ≥5 % | PQS-GB40319 EX, Table 8 (row assignment as read) |
| Strength, 5182-H48 coated | min UTS 53.0 ksi and TYS 48.0 to 52.5 ksi at 0.0078 to 0.0090 in; falls by gauge band to 51.5 ksi and 45.0 to 51.5 ksi above 0.0110 in | HX-S38 FT here |
| Strength after bake (20 min at 205 °C) | 5182: Rm 370 to 420, Rp0.2 310 to 380 MPa | PQS-GB40319 EX, Table 9 |
| Coating | inner 2.5 to 22 g/m² by contents, ±1.5; outer 2.5 to 6, ±1.0; adhesion grade 1 or better (cross-cut, tape above 10 N per 25 mm), dry and after retort | PQS-GB40319 EX, Table 12, 7.7.4 |
| Pretreatment | conversion layer 7 to 30 mg/m²; DOS 2 to 20 per side (unit column lost; mg/m² `[derived]`) | PQS-GB40319 EX, 6.6, Table 11 |
| Pretreatment, producer | conversion 5 to 20 mg/ft² per side; DOS 0.8 ± 0.4 mg/ft² per side (8.6 ± 4.3 mg/m² `[computed]`) | HX-S38 FT here |
| Surface | as can body; one taped splice allowed on coated coils, in ≤10 % of coils | PQS-GB40319 EX, 6.9 |

Earing is not specified for easy-open ends in GB/T 40319 Table 10 (only for bodies, draw-redraw
bodies and caps).

### 2.2 Where each reject arises

- **Strength and its stability: cold reduction, then stabilising and coating.** Strength "is
  largely obtained from this strain hardening during cold rolling". The coil is H19 before
  coating and H48 after; cure reaches 250 to 260 °C for up to 3 min at about 150 m/min line
  speed. Recovery starts near 195 to 210 °C; a stabilising treatment of about 150 °C for 4 h
  slows it [PQS-MOR13 FT]. Strain-hardened Al-Mg softens at room temperature, more with more
  cold work and Mg [PQS-MOR13 FT; P4-POO11 EX].
- **Thickness: last passes on the finishing mill**; "without such control it would not be
  possible to produce easy opening can-ends" [PQS-TAL1301 EX].
- **Flatness: mill and leveller**, as can body.
- **Herringbone: cold passes of a hard alloy.** The catalogue's general rule (hard alloys held
  to about 45 % per pass; herringbone at 55 % and above with ground rolls) [HX-S33] applies to
  5182 by alloy class `[derived]`.
- **Coating adhesion, DOS, conversion layer: coating line** [PQS-GB40319 EX, Annex A.3].
- **Lüders lines** concern annealed 5182 (63 % cold work then soft anneal showed Lüders
  elongation; 20 % did not) [PQS-EBE19 EX]; H19 end stock is not annealed, so this class is not
  a rolling reject here `[derived]`.

### 2.3 Set-up of the last cold passes

One published route, single-stand reversing mills [PQS-MOR13 FT, sections 2.3.2 and 2.3.4]:

| Step | Mill | Entry mm | Exit mm | Passes | Reduction |
|---|---|---|---|---|---|
| Hot finishing | 4-high reversing | 23 | 2.7 | at least 3 | 88.3 % `[computed]` |
| Cold roughing | 4-high | 2.7 | 0.77 | 2 | 71.5 %; mean 46.6 % per pass `[computed]` |
| Cold finishing | 6-high | 0.77 | 0.27 | 2 or 3 | 64.9 %; mean 40.8 % (2) or 29.5 % (3) `[computed]` |

Total cold reduction 90.0 %, true strain 2.30 `[computed]`. Lubricant: "certain mineral oils".
Speeds and tensions: not given. An older patent rolls lid strip with water-based emulsion at
large reductions and lets the coil self-soften at 160 to 220 °C [PQS-US458 EX].

### 2.4 Published sensitivities

- Flow stress against rolling strain for 5182: about constant slope of 50 MPa per unit strain
  beyond a strain of 0.5; plant-rolled below laboratory-rolled because of bite heating
  [P4-POO11 EX, Fig. 11.14 described in text].
- No slope from a rolling setting to a can-end reject was found.

### 2.5 Model range

- Cold exit gauges 0.77 mm and 0.18 to 0.30 mm (end), 0.22 to 0.51 mm (tab)
  [PQS-MOR13 FT; PQS-GB40319 EX]. Alloys 5182, 5042, 5052; tempers H19, H39, H48.
- Flow stress: a curve exists for 5182 as a figure [P4-POO11]; no table.
- Outside the screen: finishing on a six-high mill (the roll stack model is four-high); a hard
  Al-Mg alloy at the top of the tool's strength range.

---

## 3. Closure sheet (`closure_sheet`)

### 3.1 What it is rejected on

| Class | Limit | Source |
|---|---|---|
| Thickness | ±0.005 mm at 0.150 to 0.250 mm; ±0.010 mm at over 0.250 to 0.500 mm | PQS-YS91 EX, Table 2 |
| Thickness, producer | ±0.0002 in at 0.0078 to 0.0095 in, 99.7 % of readings | HX-S38 FT here |
| Width | +0.5 / 0 mm at ≤800 mm; +1.0 / 0 above | PQS-YS91 EX, Table 3 |
| Waviness | wave height 1.5 to 3.0 mm and 2 to 4 waves per m, by thickness band and direction (table scrambled; cells not resolved) | PQS-YS91 EX, Table 4 |
| Waviness, cap stock in the can standard | ≤3 mm, ≤3 waves per m; ≤10 I levelled | PQS-GB40319 EX |
| Waviness, producer | edge wave or buckle ≤0.125 in (3.2 mm); height to length ≤1 % | HX-S38 FT here |
| Coil build | layer offset ≤1.0 mm, telescoping ≤5.0 mm; no loose laps, no collapsed coil | PQS-YS91 EX, 4.3.6, 4.7 |
| Strength | 8011 and 8011A H14/H16: Rm 130 to 165 MPa; H18 ≥165; 3105 H14/H24 160 to 190, H16/H26 175 to 225, H18 ≥195; 5052 H18/H19 280 to 320 or ≥285 | PQS-YS91 EX, Table 5 (row assignment as read) |
| Strength, cap stock in the can standard | 8011-H16: Rm 130 to 165, Rp0.2 110 to 150 MPa, A ≥2 %; 3105-H19: 220 to 270 and 210 to 260 MPa; 5151-H38: 205 to 225 and 165 to 185 MPa | PQS-GB40319 EX, Table 8 |
| Strength, producer | 3105-H19 UTS 34 to 37.5 ksi (234 to 259 MPa); 3105-H25 24 to 32 ksi; 5352-H26 38 to 43 ksi | HX-S38 FT here |
| Strength after stoving | 8011: Rm ≥120 MPa after five times 10 min at 210 °C; cap stock 8011-H16 after 20 min at 205 °C: Rm ≥110, Rp0.2 ≥90 MPa | PQS-YS91 EX, 4.6, 5.5; PQS-GB40319 EX, Table 9 |
| Earing | 8011 and 8011A ≤3 %; 3105-H14 ≤3 %, other 3105 tempers ≤4 %; 3003 ≤4 %; 5052 ≤4 %; 1100 ≤3 %; 1060-O ≤6 % (assignment by row order) | PQS-YS91 EX, Table 6 |
| Earing | cap stock ≤3 %; producer ≤4 % | PQS-GB40319 EX, Table 10; HX-S38 FT here |
| Lacquer | adhesion grade 1 or better; conversion layer 7 to 30 mg/m²; DOS 2 to 20 per side (unit as in 2.1) | PQS-GB40319 EX |
| Surface | no cracks, corrosion, creases; slight scratches, herringbone, rolled-in particles allowed if they do not affect use; no evident burr | PQS-YS91 EX, 4.7 |

EN 541:2006 covers this product (0.150 to 0.500 mm; clauses 5 mechanical properties, 6
tolerances, 7 surface finish). Only pages 1 to 7 of a preview were opened; no table was seen
[PQS-EN541 FT preview].

### 3.2 Where each reject arises

- **Earing: homogenising and interanneal, with the final cold reduction as the balance.**
  Twin-roll-cast 8011 for caps: 6.0 to 6.5 mm → 3.8 mm → homogenise → 0.43 mm → interanneal →
  0.21 mm (51 % final reduction `[computed]`). Homogenising at 530 °C gave 2.2 % earing in the
  product; at 480 °C, 8.0 to 8.9 %. Interanneal 250 to 360 °C made little difference once
  recrystallised [PQS-CLV VP, reporting a trial]. 8011 cold rolled 78 % had 8.3 % earing at
  45°; annealing at 350 °C brought 2.1 % [PQS-SHI21 EX].
- **Strength: final cold reduction after the interanneal** (H14, H16), and stoving loss in the
  lacquer oven.
- **Thickness, flatness, roughness: last cold pass and levelling.** No closure-specific
  statement was found.
- **Lacquer adhesion: cleaning, conversion and coating line.** No published link to rolling
  oil residue was found for closure sheet.

### 3.3 Set-up of the last cold passes

- Only the cast-rolled route above [PQS-CLV VP]: 3.8 → 0.43 mm (88.7 % `[computed]`, pass count
  not given), interanneal, 0.43 → 0.21 mm (51.2 %).
- A design-of-experiments thesis on 0.22 mm 8011 cap stock varied homogenising gauge and
  temperature and annealing gauges, with the anneal fixed at 350 °C for 4 h [PQS-BOZ12 AB].
- Mill type, speeds, tensions, roll finish: not found.

### 3.4 Published sensitivities

- Earing against homogenising temperature and against final anneal temperature: values in 3.2.
- 8011A: more total cold reduction and more reduction after the interanneal lowered anisotropy
  when the final anneal was continuous; less reduction was better with a batch anneal
  [PQS-KRA23 EX]. Sign only.

### 3.5 Model range

- Cold exit gauges 0.15 to 0.50 mm; 0.20 to 0.26 mm for caps in GB/T 40319. Alloys 8011,
  8011A, 3105, 5052, 5151, 5352, 3003, 1100; tempers H14 to H19, H2x.
- Flow stress: end points by temper only. No law for 8011 or 3105 was found.
- Inside a single-stand four-high screen as far as published.

---

## 4. Transformer strip (`transformer_strip`)

### 4.1 What it is rejected on

| Class | Limit | Source |
|---|---|---|
| Conductivity at 20 °C | 1350-O and 1350A-O ≥35.4 MS/m (61.0 % IACS `[computed]`); 1370-O ≥35.8 MS/m (61.7 %); 1350-H19 ≥34.0 MS/m (58.6 %); H24 and H26 ≥34.5 MS/m (59.5 %) | PQS-EN14121 FT, Table 1 |
| Conductivity, vendor | 1050 ≥60 %, 1060 ≥61.5 %, 1070 ≥62.7 %, 1350 ≥62 % IACS; resistivity ≤0.02825 Ω·mm²/m | PQS-YS713 VP |
| Strength, O temper | 1350-O: Rm 65 to 105 MPa, Rp0.2 ≥20 MPa, A50 ≥20 % at 0.2 to 0.5 mm, ≥22 % at 0.5 to 1.5 mm, ≥26 % at 1.5 to 3.0 mm | PQS-EN14121 FT, Table 1 |
| Strength, buyer document | 1050-O: Rm 65 to 95 MPa, proof stress ≤55 MPa, A50 ≥22 %, about 20 HB, ≥61.1 % IACS | PQS-TRD VP |
| Thickness | EN 485-4: ±0.02 mm at over 0.2 to 0.4 mm, ±0.03 at 0.4 to 0.8, ±0.04 at 0.8 to 1.2, ±0.05 at 1.2 to 3.2 mm, width ≤1000 mm | PQS-TRD VP (table reproduced from EN 485-4) |
| Thickness, vendor | ±8 % at 0.08 to 0.20 mm; then as above | PQS-YS713 VP |
| Width | ±0.3 mm at ≤100 mm, ±0.4 at 100 to 300, ±0.5 at 300 to 500, ±1 above | PQS-TRD VP |
| Burr, slit edge | ≤0.02 mm at ≤0.4 mm and above 0.4 mm; ≤0.05 mm above 1.25 mm | PQS-TRD VP |
| Burr, vendor | ≤0.03 mm at ≤0.20 mm, ≤0.05 mm above; other vendors 0.01 to 0.03 mm, or 0.005 mm with edge rounding | PQS-YS713 VP; PQS-TRV VP |
| Side camber, layering | ≤0.5 and ≤4 at ≤0.20 mm; ≤2 and ≤5 above (units not printed) | PQS-YS713 VP |
| Edge | rounded or chamfered by option; free of edge cracks and notches | PQS-TRD VP |
| Surface | free of holes, blisters, bumps; "free of grease"; EN 14121 allows light scratches, stripes, roll marks, discolouration | PQS-TRD VP; PQS-EN14121 FT, 5.5 |
| Residual oil | ≤15 mg/m², ≤10 mg/m² for cast-resin windings; wetting ≥38 dyn/cm | PQS-TRV VP (two vendor pages) |

EN 14121 covers thickness over 0.20 mm only and, in the table as extracted, the alloys 1350,
1350A, 1370, 1370A and 6101B. 1050, 1060 and 1070 are not in that table; a buyer document that
cites EN 14121 for 1050-O [PQS-TRD VP] goes beyond what was read. YS/T 713-2009 covers 1050,
1050A, 1060, 1070, 1070A and 1350 at 0.08 to 3.00 mm [PQS-YS713 EX, Table 1]; its limits were
seen only through vendor reproductions.

### 4.2 Where each reject arises

- **Conductivity: metal purity and final anneal.** Stated in trade terms only: "alloy chemistry
  alone does not confirm electrical performance after processing" [PQS-TRV VP]. No measured
  curve of conductivity against cold work or anneal for strip was found in this search.
- **Burr and edge: slitting and edge conditioning**, after rolling [PQS-TRV VP].
- **Softness (O temper): final anneal.** One vendor route prints anneals of 480 °C for 8 h and
  420 °C for 4 h (as printed; two furnace stages) [PQS-TRV VP]; another 380 to 420 °C in inert
  gas, also to burn off rolling oil [PQS-TRV VP].
- **Thickness and flatness: cold rolling and levelling.** No transformer-specific statement.

### 4.3 Set-up of the last cold passes

- One vendor route: cast-rolled 1070 at 7.0 mm; three cold passes 7.07 → 4.2 → 2.8 → 1.9 mm
  (40.6 %, 33.3 %, 32.1 % `[computed]`); then levelling, slitting, edge treatment, anneal
  [PQS-TRV VP].
- Speeds, tensions, roll finish, coolant: not found.

### 4.4 Published sensitivities

None found.

### 4.5 Model range

- Cold exit gauges 0.08 to 3.0 mm; alloys 1050, 1060, 1070, 1350, 1370; delivered O.
- Flow stress: the catalogue's 1050 and 1100 data apply [TM-LB12, TM-LB13, TM-LB2]. Also
  AA1100: σ = 174·ε^0.30 MPa [PQS-BUT11 EX].
- Inside the screen. The rejects that matter most (conductivity, burr) are outside it.

---

## 5. Brazing sheet and brazed fin stock (`brazing_sheet_tube`, `brazed_fin_stock`)

These two share the answers on clad ratio, sag and the effect of cold work on brazing. They
differ in gauge, in thickness tolerance and in that some fin is unclad. Differences are marked.

### 5.1 What they are rejected on

| Class | Limit | Applies to | Source |
|---|---|---|---|
| Clad ratio per side | ±1 point at 5 to 6 %; ±1.5 at over 6 to 8 %; ±2 at over 8 to 13 %; ±3 at over 13 to 18 %. Example in the standard: 10 % means 8 to 12 % | sheet and strip 0.10 to 5.0 mm | PQS-JISZ3263 FT, Table 10 |
| Clad ratio, vendor | ±1.2 at 3 to 6 %; ±1.5 at 6 to 8 %; ±2.0 at 8 to 13 %; ±3.0 at 13 to 25 %. A second page: ±0.6, ±1.0, ±1.5, ±2.0 for 1.5 to 20 % | strip 0.05 to 3.0 mm | PQS-CHV VP |
| Clad ratio, measurement | five fields about 3 mm apart on a 20 mm section at ×100; largest and smallest clad thickness | sheet | PQS-JISZ3263 FT, clause 7 |
| Thickness | ±0.03 mm at ≤0.25 mm and width ≤450 mm; ±0.04 at 450 to 900 mm; ±0.06 above. ±0.04 mm at over 0.25 to 0.45 mm (≤900 mm wide) | tube and plate stock | PQS-JISZ3263 FT, Table 11 |
| Thickness, vendor | ±0.006 mm at 0.050 to 0.100 mm; ±0.015 mm at over 0.100 to 0.200 mm; ±0.020 mm at over 0.200 to 0.400 mm (≤1000 mm wide) | fin and tube strip | PQS-CHV VP |
| Thickness, unclad fin | EN 683-3: ±6 % single reading, lot average ±5, ±4, ±3 % | unclad fin 60 to 400 µm | HX-S17 (catalogue) |
| Clad thickness and edge register, vendor | clad thickness ±0.003 mm; edge alignment ±0.2 mm; slit width ±0.3 mm | strip | PQS-CHV VP |
| Sag | no limit in an opened standard; reported values 15 to 35 mm, test-dependent | both | HX-S3, HX-S9, HX-S13 (catalogue) |
| Strength, flux-brazing types | O: Rm 95 to 155 N/mm², A ≥10 % at 0.1 to 0.3 mm. H12 and H22: 120 to 185, A ≥1 % at 0.07 to 0.3 mm. H14 and H24: 135 to 205, A ≥1 % at 0.07 to 0.3 mm, ≥2 % at over 0.3 to 0.8 mm. No proof stress required in the thinnest band (printed "—"); ≥120 N/mm² appears for H14/H24 in the thicker bands | sheet and strip | PQS-JISZ3263 FT, Table 7 |
| Strength, vacuum-brazing types | O: 95 to 165; H12 and H22: 125 to 205; H14 and H24: 145 to 225 N/mm²; elongation as above | sheet and strip | PQS-JISZ3263 FT, Table 7 |
| Strength, fin | catalogue values by temper | fin | HX-S10, HX-S11, HX-S17 |
| Standard items to inspect per lot | chemistry, clad-ratio deviation, dimensions, tensile, cupping, core, appearance | clad sheet, strip, foil | PQS-GB33369 EX, 6.4 |

GB/T 33369-2016 covers clad sheet, strip and foil for brazing at 0.050 mm and above, with
typical clad ratios of 3 to 25 %, and has a clad-ratio deviation clause and an informative
annex for fin foil, tube strip and deep-drawing sheet. Its tolerance tables were not seen
[PQS-GB33369 EX].

### 5.2 Where each reject arises

- **Clad ratio: hot roll bonding first, then drift in cold rolling.** After hot rolling the
  clad thickness is uneven across the width, "with certain regularity and heredity"
  [PQS-LU09 AB]. Hot cladding gives variation "across the width and the length of the coil"
  because liner and core flow differently [PQS-INP EX, patent text]. One industrial coil:
  both-side clad share 18.7 % at 6 mm, 19 % at 3.5 mm, 22 % and 19.9 % at two later gauges,
  22.2 % before and 20.5 % after the interanneal at 0.8 mm, above 24 % at 0.3 mm
  [PQS-KRO24 FT, section 3.3]. Part of the change at the anneal is a blurred boundary, by the
  authors' own reading.
- **Sag: final cold reduction, interanneal, and for some products a final anneal.**
  - Clad Al-Mn core sheet, final cold reduction varied: best at about 30 %; 3003 core hangs
    nearly vertical both below and above; Zr in the core removes most of the sensitivity
    [PQS-TOH87 EX].
  - Production clad 3003 fin: a narrow range of final reduction; pre-braze tensile strength
    can stand in for it [PQS-ORT96 AB].
  - Unclad modified 3003 fin foil, 0.07 mm, interanneal 330 °C for 2 h, last-pass reduction 20,
    30, 40, 50 %: sag falls with reduction, best at 50 %; recrystallisation start 550, 475,
    450, 425 °C. A final anneal improves it further, best at 500 °C for 3 h [PQS-JIN18 FT].
    The same for cold-rolled foil in [PQS-LIU17 AB].
  - Four-layer 4343/3003/6111/3003 sheet: cold reduction 10 → 40 % raised sag from 3 to
    15.7 mm (anneal 360 °C) and from 3.1 to 20.8 mm (410 °C); post-braze grain 156 → 55 µm;
    filler erosion depth 7.5 → 14.3 % [PQS-KAN21 EX]. The order of rolling and annealing in
    the text is ambiguous; read as "more stored work before brazing, finer grain, more sag".
  - Sag falls in proportion to grain size; a final anneal after the last cold pass removes
    sub-grains and improves sag [PQS-TU11 AB].
- **Brazing response after forming: stored strain.** Small strains leave a recovered core that
  suffers liquid-film migration; above a critical strain the core recrystallises coarse and
  sag is small [PQS-BEN18 AB]. This is the same mechanism as the reduction window above.
- **Thickness, flatness, surface: last cold passes.** No clad-specific statement found.
- **Edge register and burr: slitting.**

### 5.3 Set-up of the last cold passes

- **Brazing sheet, one industrial schedule** [PQS-KRO24 FT]: slab 490 mm 3003 plus two 50 mm
  4343 plates; hot bonded in 19 passes, 500 → 380 °C, to 6 mm; cold rolled in six passes to
  0.3 mm with one interanneal at 0.8 mm (380 °C, 1 h). Total 95.0 %; mean 39.3 % per pass; 86.7 %
  before and 62.5 % after the interanneal `[computed]`. Measured force followed the model for
  clad 3003, from about 4800 kN in pass 1 to 1800 kN in pass 6 (width not given in the part
  read). Coil surface temperature highest after pass 4, 140 °C; the model for clad material
  predicted up to 190 °C. Product at 0.3 mm: Rm 215 MPa, Rp0.2 199 MPa, A 2.4 %, earing 5.4 %;
  after 600 °C for 3 min: 146 MPa, 57 MPa, 18.1 %, 2.0 %.
- **Fin stock**: the catalogue's totals after the interanneal stand (20 to 40 % DC route; 45 %
  and above TRC route). New: last-pass reductions of 20 to 50 % at 0.07 mm, entry gauges
  0.0875 to 0.140 mm `[computed]` [PQS-JIN18 FT]; 115 µm → 70 µm (40 %) after a 98 % reduction
  and interanneal at 300 to 420 °C [PQS-WAN24 AB].
- **Cold roll bonding** (not the common route): bonding pass 40 to 70 %, 2 to 600 m/min, exit
  50 to 150 °C, hardness ratio core to clad 0.8 to 1.2; claimed clad-thickness variation ±0.4 %
  [PQS-INP EX, patent claims].
- Mill type, speeds, tensions, roll finish for conventional clad strip: not found.

### 5.4 Published sensitivities

| Property | Setting | Link | Source |
|---|---|---|---|
| Sag distance | final cold reduction, clad 3003 | minimum at about 30 % | PQS-TOH87 EX |
| Sag distance | last-pass reduction, unclad 3003M foil | falls from 20 to 50 % | PQS-JIN18 FT |
| Recrystallisation start in the braze cycle | last-pass reduction | 550 / 475 / 450 / 425 °C at 20 / 30 / 40 / 50 % | PQS-JIN18 FT |
| Sag distance | interanneal 500 against 350 °C | 32 against 24 mm | HX-S3 (catalogue) |
| Clad share | cold rolling 6 → 0.3 mm | 18.7 → above 24 % (one coil) | PQS-KRO24 FT |
| Pre-braze strength | reduction after anneal | +23 and +31 MPa per 10 points | HX-S40 (catalogue) |

### 5.5 Model range

- Cold exit gauges: tube stock 0.20 to 0.40 mm; fin 0.04 to 0.20 mm; one schedule passes
  3.5 mm and 0.8 mm. Core 3003, 3005, modified 3xxx; clad 4343, 4045, 4004, 4104; liner 7072.
  Tempers H14, H24, O.
- Flow stress: a Hensel-Spittel fit exists for clad and for unclad 3003 from compression at
  25 and 200 °C and 0.1, 1 and 10 per s; peak stress 211 MPa at 25 °C and 151 MPa at 200 °C
  [PQS-KRO24 FT text; its Table 2 with the constants was not in the extract]. No separate law
  for the 4xxx liner was found.
- Outside the screen: the strip is layered. One bite with one flow stress does not give the
  clad share, and the published case needed the clad law for force and the unclad law for
  temperature. Sag is a property of the braze cycle, not of the pass.

---

## 6. HVAC fin stock (`hvac_fin_stock`)

### 6.1 What it is rejected on

| Class | Limit | Source |
|---|---|---|
| Thickness | ±0.004 mm at 0.080 to 0.115 mm; ±0.006 mm at over 0.115 to 0.200 mm | PQS-YS951 EX, Table 2 (2015 edition) |
| Thickness, 2025 edition | ±4.0 % of thickness at 0.080 to 0.115 mm | PQS-YS951 VP (summary of the 2025 edition) |
| Width | ±1.0 mm for coil bore below 405 mm; ±2.0 mm at 405 mm and above (trimmed in the last pass) | PQS-YS951 EX, Table 3 |
| Coil build | layer offset ≤1 mm; telescoping ≤5 mm; wound tight, no dents | PQS-YS951 EX, 3.3.3, 3.9.2 |
| Roughness | Ra ≤0.40 µm ("should") | PQS-YS951 EX, 3.4 |
| Brush-water class after final anneal | O temper: class A or B; H22, H24, H26: A to F ("should"); method GB/T 22638.5 | PQS-YS951 EX, Table 4 |
| Strength and cupping | by alloy and temper. Read reliably from the coated-strip part: 1100 and 1200-O at over 0.100 to 0.200 mm: Rm 80 to 110 MPa, Rp0.2 ≥40 MPa, A ≥20.0 %, cupping ≥6.5 mm; 1050-H18: 140 to 175 MPa, A ≥1.0 %; 8011-O at 0.100 to 0.200 mm: 85 to 125 MPa, ≥50 MPa, ≥20.0 %, ≥6.5 mm; 3102-H44 (coated temper): 125 to 150 MPa, ≥100 MPa, A ≥10 to 12 %, cupping ≥5.0 to 5.5 mm | PQS-YS952 EX, Table 3 (draft of the coated-strip part; refers to Part 1 for the base) |
| Splices | in ≤10 % of coils, one per coil | PQS-YS951 EX, 3.6 |
| Surface | flat, clean; no scratches, holes, corrosion or yellow-brown oil spots; no evident burr | PQS-YS951 EX, 3.9 |
| Coating (coated strip) | first contact angle ≤5 to 10°; after process oil ≤10 to 20°; coat weight 0.05 to 3.0 g/m² per side by type; no flaking in cupping; sticking test ≤1.5 m | PQS-YS952 EX, Table 4, 5.6 |
| Flatness | "shape" requirement added in 2015; number not seen | PQS-YS951 EX, foreword |
| Flatness, residual oil, wetting (vendor) | within 10 I-units; oil ≤5 mg/m²; ≥32 mN/m bare | PQS-HAO VP |

The 2015 edition lists 1050, 1100, 1200, 3102, 7072 and 8011; 8006 was removed, 7072 added
[PQS-YS951 EX, foreword]. The 2025 edition extends the gauge to 0.350 mm and adds a texture
clause by agreement [PQS-YS951 VP].

### 6.2 Where each reject arises

- **Strength, elongation, cupping: final partial anneal**, as in the catalogue (245 to 255 °C
  with furnace overshoot under 10 °C [HX-S22]). Press cracking is tied to the second-phase
  distribution and to anneal temperature "measured in contact with the coils" [PQS-GUA03 AB];
  also to alloy and temper, foil shape, thickness and surface roughness [PQS-JIN11 AB].
- **Brush-water class: final anneal burning off the rolling oil** `[derived from the clause
  wording "foil in the final-annealed state"]`. No published curve was found.
- **Thickness, roughness, flatness: last cold pass.** No fin-specific statement found.
- **Coating properties: coating line.**

### 6.3 Set-up of the last cold passes

Nothing beyond the catalogue (HX-S21 foil passes 0.23 → 0.13 → 0.080 to 0.085 mm; HX-S22;
HX-S23). Mill type, speed, tension, roll finish: not found.

### 6.4 Published sensitivities

None found beyond the catalogue's anneal windows.

### 6.5 Model range

- Cold exit gauges 0.08 to 0.20 mm (to 0.35 mm in the 2025 edition), with 0.23 and 0.13 mm
  before the last pass in one route. Alloys 8011, 1100, 1200, 1050, 3102, 7072; rolled hard,
  delivered O or H2x.
- Flow stress: 1050 and 1100 data as in section 4.5; nothing for 8011 or 3102.
- Inside the screen. The properties are set by the anneal, which the tool does not model.

---

## 7. Lithographic sheet (`litho_sheet`)

### 7.1 What it is rejected on

| Class | Limit | Source |
|---|---|---|
| Thickness, CTP strip | ±0.005 mm at 0.200 to 0.300 mm; ±0.008 mm at over 0.300 to 0.500 mm | PQS-GB32183 EX, Table 3 |
| Thickness, offset-plate strip | ±0.005 mm (a summary) or ±0.006 mm (preview text) at 0.130 to 0.300 mm; ±0.010 mm above | PQS-YS421 EX, Table 3 (two readings) |
| Width | ±0.5 mm at 500 to 1030 mm; ±0.7 mm (CTP) or ±1.0 mm above | PQS-GB32183 EX; PQS-YS421 EX |
| Waviness, free on a table | CTP: wave height ≤2 mm, ≤3 waves per m. Offset plate: ≤3 mm, ≤3 per m (as read) | PQS-GB32183 EX, Table 5; PQS-YS421 EX, Table 5 |
| Flatness, I-units | ≤6 I recommended when ordered; defined on a sinusoidal wave | PQS-GB32183 EX, 3.1, 4.3.5 |
| Waviness, user view | gap to a plane ≤1 mm, ≤3 waves per m; camber ≤1 mm per m | PQS-YAO06 EX |
| Side camber | ≤1.0 mm per 2000 mm | PQS-GB32183 EX, 4.3.6 |
| Coil build | layer offset ≤1 mm (≤5 mm on inner 5 and outer 3 laps); telescoping ≤3 mm | PQS-GB32183 EX, 4.3.7 |
| Roughness, across rolling direction | Ra 0.15 to 0.28 µm; within one coil ±0.02 µm; Rz ≤2.5 µm (CTP) | PQS-GB32183 EX, 4.4; PQS-YS421 EX, 4.4 |
| Strength, 1050, 1060, 1110-H18 | Rm 145 to 220 MPa, Rp0.2 135 to 210 MPa, A50 ≥1 % | PQS-YS421 EX, Table 7 |
| Strength after plate bake | 240 °C: Rm 125 to 200, Rp0.2 110 to 190 MPa, A ≥2.0 %; 280 °C: 120 to 190 and 110 to 180 MPa; no visible warping | PQS-YS421 EX, Table 8, 4.6.5 |
| Burr | ≤0.080 mm | PQS-YS421 EX, 4.6.1 |
| Surface, not allowed in the usable width | cracks, blisters, corrosion, peeling, creases, periodic marks, streaks of roll grit marks, coiling scuffs, rolled-in metal or non-metal, rolled-over scratches, herringbone, pick-up with depth | PQS-YS421 EX, Table 9 |
| Surface, not visible | chatter marks, roll marks | PQS-YS421 EX, Table 9 |
| Surface, slight | pale black streaks; "pressed pattern" and bright-dark stripes; feed marks unless severe and cloth-like | PQS-YS421 EX, Table 9 |
| Referee test | anodising test (sulphuric acid, 50 to 100 A, 5 to 10 min) when the eye cannot decide | PQS-YS421 EX, Annex A |

Definitions printed in the 2007 edition [PQS-YS421 EX, clause 3]: feed marks are straight,
parallel, regular lines "caused by uneven grinding of the roll surface"; "pressed pattern" is a
periodic colour difference left on the roll by a strip crease or break; colour difference comes
from a wrong roll gap setting, poor local lubrication, or slip against a rubber roll in
finishing; chatter marks are dark bands across the width from mill vibration.

### 7.2 Where each reject arises

- **Graining streaks: mostly upstream** (hot-band grain and texture, ingot structure), as in
  the catalogue [HX-S27, HX-S29 to HX-S32].
- **Topography and its uniformity: the last cold pass.** "The topography of the litho strip
  surface is essentially an imprint of the rolling topography of the final cold rolling step."
  Quality depends on roll grinding and on roll wear; rolls are reground often. Very smooth
  rolls give little friction and can slip, "which causes a disruption to the rolling process or
  damage to the litho strip" [HX-S34 EX here, application US 2013/0263749].
- **Torn, streaky surface: any cold pass with too much reduction** [HX-S25 EX here]. The torn
  regions run across the rolling direction and are about 20 µm wide.
- **Rolled-in oxide and the disturbed surface layer: hot rolling, thinned and spread by cold
  rolling** [PQS-BUY06 AB]; oxide pockets are pickled off before graining [HX-S34 EX here].
  Below about 13 % reduction, metal extruded through oxide cracks does not reach the roll
  [PQS-LE04 AB].
- **Flatness: mill, then tension levelling.** Route in a user paper: scalping, hot roughing,
  hot finishing, cold rolling, stretch-bend levelling, slitting [PQS-YAO06 EX]. Uneven flatness
  makes the graining current uneven and can short the strip to the electrode [PQS-YAO06 EX].
- **Strength and bake strength: alloy, interanneal, total cold reduction** (catalogue).
- **Heat: the reason for single-stand rolling.** Litho strip is "not usually rolled in roll
  stands with multiple passes" because of the temperature rise; coils are cooled between passes
  [HX-S25 EX here].

### 7.3 Set-up of the last cold passes

- Catalogue values stand: single stand, one pass per coiling, polished or fine-ground rolls,
  three to five passes, last pass not above 52 %, last-pass roll Ra 0.07 to 0.18 µm with at
  least 20 % reduction [HX-S25, HX-S34].
- The Phase 4 report holds a second window for a litho final pass: roll Ra 0.2 to 0.5 µm and
  oil 1 to 6 cSt [P4-PIT EX]. The two roll-roughness windows do not overlap. The strip must
  come out at Ra 0.15 to 0.28 µm [PQS-GB32183 EX]; with strip roughness about equal to roll
  roughness after one pass [PK-S3, PK-S27], neither window alone gives the whole strip window
  `[derived]`.
- Speeds and tensions: not found.

### 7.4 Published sensitivities

| Property | Setting | Link | Source |
|---|---|---|---|
| Streakiness in the pickling test (0 good, 5 streaky) | first-pass reduction 64 % against 57 to 60 % | 3 to 4 and 3, against 2 to 3 and 3 | HX-S25 EX here |
| Surface defects | first pass above 65 % | "risk rises significantly" | HX-S25 EX here |
| Strip roughness | roll roughness, reduction | strip takes the roll roughness with rising reduction, independent of speed | PQS-VT EX, citing earlier work |
| Hydrodynamic pits and slip marks | speed, viscosity, roll finish (laboratory, kerosene 1 cP against oil 5 cP, 16 to 59 %) | more pits at higher speed and viscosity and with rough rolls; slip marks with smooth rolls and at 59 % in every case | PQS-VT EX |
| Roll webs after rolling | pickling removal 0.25 to 0.6 g/m² | removes high webs | HX-S34 EX here |

### 7.5 Model range

- Cold exit gauges about 1.2, 0.55 and 0.13 to 0.50 mm. Alloys 1050, 1060, 1110 (and the
  catalogue's Mg-bearing grades); H18, H19.
- Flow stress: the catalogue's 1050 data; H18 end point Rm 145 to 220 MPa.
- Inside the screen by mill type: this is the one product stated to be rolled on a single
  stand on purpose. The rejects are surface rejects for which the tool has no roughness
  transfer.

---

## The matrix

"Arises in": R = cold rolling (pass named where published), U = upstream, D = downstream.
"Tool today" from Part 6 of the repository report: "per pass", "case pass" (a result for the
entered pass only), "rule only", "nothing", "limit, no margin", or "not listed".

| Product | Reject class | Acceptance limit (number, unit, standard) | Arises in | Driving process values | Read | Tool today |
|---|---|---|---|---|---|---|
| can_body_stock | Thickness | ±0.005 mm local, ±0.003 mm average (GB/T 40319 T5); ±0.0002 in (producer) | R, last stand | gauge control, entry gauge, speed changes | EX; FT | case pass (parts; no tolerance check) |
| can_body_stock | Flatness | ≤10 I levelled, ≤60 I unlevelled, on-line 95 % ≤15 I; edge wave ≤6 mm (GB/T 40319 6.2.7, 6.2.8) | R, then D (leveller) | roll bending, zone cooling, entry profile | EX | case pass (no conversion to these limits) |
| can_body_stock | Profile, crown | no number found | R and U | hot-band profile, roll camber | - | case pass (no target) |
| can_body_stock | Strength | 3104-H19 Rm 280 to 330, Rp0.2 255 to 310 MPa, A ≥4 % (GB/T 40319 T8); yield 255 to 296 MPa (producer) | R, total reduction; coil temperature; D stabilise | total cold reduction 87 to 92 %, strip exit temperature | EX; FT | per pass (final pass; check of an entered value) |
| can_body_stock | Strength after bake | Rm 260 to 310, Rp0.2 235 to 290 MPa after 205 °C (T9); baked yield 241 MPa after 20 min at 204 °C (producer, "Typical Min.") | R and D | as above; recovery | EX; FT | not listed |
| can_body_stock | Softening in the coil | no product limit; coil stabilised near 150 °C | R | strip exit temperature | FT | per pass (strip exit temperature; limits are for another product) |
| can_body_stock | Earing | ≤3 % (GB/T 40319 T10); 0.5 to 3 % (can makers); ≤4.0 % (producer test) | U (hot-band texture); R only through total reduction | hot-mill exit and coiling temperature; total cold reduction | EX; FT | not listed |
| can_body_stock | Roughness | Ra 0.25 to 0.65 µm (6.2.10) | R, last stand | roll roughness, reduction | EX | nothing |
| can_body_stock | Chatter marks | slight only (T13) | R | speed, stand resonance | EX | per pass |
| can_body_stock | Herringbone | slight only (T13) | R | reduction per pass, oil film | EX | per pass (reduction band) |
| can_body_stock | Bright and dark stripes, bright lines, colour difference | slight only (T13) | R | not published for this product | EX | nothing |
| can_body_stock | Roll marks, roll grinding marks, feed marks | allowed if coating stays whole; feed marks slight only (T13) | R | roll surface, grinding | EX | rule only |
| can_body_stock | Black streaks, pick-up, rolled-in particles | slight only; rolled-in metal not allowed (T13) | R and U | roll coating, oil cleanliness | EX | nothing |
| can_body_stock | Holes | not allowed (T13) | U | inclusions above 100 µm | EX; FT | limit, no margin (pinhole row; foil gauges only) |
| can_body_stock | Residual oil, pre-oil | pre-oil 250 ± 75 mg/m² per side; washed ≤30; re-oil 172 and 269 mg/m² ± 50 % (producer) | D | washer, oiler | EX; FT | nothing |
| can_body_stock | Coil build | layer offset ≤2 mm, telescoping ≤5 mm (6.2.9) | R (winding) | tension, profile | EX | nothing (telescoping); per pass (ridge criterion) |
| can_body_stock | Side camber | ≤1.0 mm per 2000 mm (6.2.5) | R and D (slitter) | wedge, tilt | EX | not listed |
| can_end_stock | Thickness | ±0.005 mm local, ±0.003 mm average (GB/T 40319 T5); ±0.0002 in on 99.7 % (producer) | R, finishing passes | as can body | EX; FT | case pass (parts) |
| can_end_stock | Flatness | wave ≤3 mm, ≤3 per m; ≤10 I levelled (GB/T 40319); ≤3.2 mm and ≤1 % height to length (producer) | R, then D | as can body | EX; FT | case pass |
| can_end_stock | Strength | 5182-H19 Rm 400 to 480, Rp0.2 370 to 440 MPa; H48 370 to 420 and 320 to 380 MPa (T8) | R total reduction; D stabilise and coating cure | total cold reduction about 90 %; coil temperature; cure 250 to 260 °C | EX; FT | per pass (final pass; entered value) |
| can_end_stock | Softening in storage or cure | covered by the H48 range | R and D | cold work, Mg, stabilising 150 °C 4 h | FT | per pass (strip exit temperature only) |
| can_end_stock | Herringbone | slight only (T13) | R | reduction per pass on a hard alloy | EX; HX-S33 | per pass (reduction band; the band is for hard Al-Mg) |
| can_end_stock | Chatter marks | slight only (T13) | R | speed | EX | per pass |
| can_end_stock | Coating weight and adhesion | 2.5 to 22 g/m² ± 1.5 inner; adhesion grade ≥1 dry and wet (T12) | D | pretreatment, coating line | EX | not listed |
| can_end_stock | Conversion layer, DOS | 7 to 30 mg/m²; DOS 2 to 20 (6.5, 6.6); 8.6 ± 4.3 mg/m² (producer) | D | finishing line | EX; FT | nothing |
| can_end_stock | Slit width, burr | ±0.2 mm at ≤100 mm; burr ±0.051 mm (producer) | D | slitting | EX; FT | nothing |
| closure_sheet | Thickness | ±0.005 mm at 0.150 to 0.250 mm (YS/T 91 T2) | R, last pass | gauge control | EX | case pass (parts) |
| closure_sheet | Flatness | wave 1.5 to 3.0 mm, 2 to 4 per m (YS/T 91 T4, cells unresolved); ≤3.2 mm, ≤1 % (producer) | R, then D | bending, cooling | EX; FT | case pass |
| closure_sheet | Strength | 8011-H14/H16 Rm 130 to 165 MPa; 3105-H19 220 to 270 MPa (YS/T 91 T5; GB/T 40319 T8) | R, reduction after interanneal | final cold reduction (51 % in one route) | EX; VP | per pass (final pass; entered value) |
| closure_sheet | Strength after stoving | 8011 Rm ≥120 MPa after 5 × 10 min at 210 °C (YS/T 91 4.6) | R and D | cold work; oven | EX | not listed |
| closure_sheet | Earing | 8011 ≤3 %; 3105 ≤3 to 4 % (YS/T 91 T6); ≤3 % (GB/T 40319); ≤4 % (producer) | U (homogenising), interanneal; R through final reduction | homogenise 530 against 480 °C: 2.2 against 8 to 8.9 % | EX; VP | not listed |
| closure_sheet | Lacquer adhesion | grade ≥1 (GB/T 40319 T12) | D | cleaning, conversion, coating | EX | not listed |
| closure_sheet | Surface | no cracks, corrosion, creases; slight scratches and herringbone tolerated (YS/T 91 4.7) | R | reduction per pass | EX | per pass (herringbone band); else nothing |
| closure_sheet | Coil build | layer offset ≤1.0 mm, telescoping ≤5.0 mm | R (winding) | tension | EX | nothing |
| transformer_strip | Conductivity | 1350-O ≥35.4 MS/m; 1370-O ≥35.8 MS/m (EN 14121 T1); 1060 ≥61.5 % IACS (vendor) | U (purity), D (anneal) | chemistry, anneal | FT; VP | not listed |
| transformer_strip | Strength, O temper | Rm 65 to 105 MPa, Rp0.2 ≥20 MPa, A ≥20 to 26 % (EN 14121 T1) | D (anneal) | anneal | FT | not listed (the strength row checks a hard-temper minimum) |
| transformer_strip | Thickness | ±0.02 mm at 0.2 to 0.4 mm (EN 485-4 via buyer document); ±8 % below 0.20 mm (vendor) | R, last pass | gauge control | VP | case pass (parts) |
| transformer_strip | Burr | ≤0.02 mm to 1.25 mm, ≤0.05 mm above (buyer document); ≤0.03 mm (vendor) | D (slitting, edge rounding) | knife clearance, edge conditioning | VP | nothing |
| transformer_strip | Side camber | ≤0.5 or ≤2 (vendor table, unit not printed) | R and D | wedge, slitting | VP | not listed |
| transformer_strip | Residual oil, wetting | ≤15 or ≤10 mg/m²; ≥38 dyn/cm (vendors) | D (anneal) | oil, anneal atmosphere | VP | nothing |
| transformer_strip | Surface | free of holes, blisters, bumps; EN 14121 tolerates light roll marks and stripes | R | not published | VP; FT | nothing |
| brazing_sheet_tube | Clad ratio | ±1 / ±1.5 / ±2 / ±3 points by band (JIS Z 3263 T10) | U (hot bonding); drifts in R | liner and core flow stress, reduction; 18.7 → above 24 % in one coil | FT; FT | not listed |
| brazing_sheet_tube | Thickness | ±0.03 mm at ≤0.25 mm (JIS Z 3263 T11); ±0.020 mm at 0.2 to 0.4 mm (vendor) | R, last pass | gauge control | FT; VP | case pass (parts) |
| brazing_sheet_tube | Sag in brazing | no standard limit; 17 to 22 mm in one test (catalogue) | R (final reduction), interanneal, D (final anneal) | final cold reduction: best near 30 % for clad 3003 | EX; AB | not listed |
| brazing_sheet_tube | Strength by temper | H14 and H24: Rm 135 to 205 N/mm² (flux types), 145 to 225 (vacuum types), A ≥1 % at ≤0.3 mm (JIS Z 3263 T7) | R after interanneal; D partial anneal | reduction, anneal | FT | per pass (final pass; entered value) |
| brazing_sheet_tube | Core erosion, liquid-film migration | no limit | R and forming strain | stored strain below a critical value | AB | not listed |
| brazing_sheet_tube | Flatness, surface | not found for clad strip | R | - | - | case pass (flatness) |
| brazed_fin_stock | Clad ratio (clad fin) | as brazing sheet; vendor ±2.0 points at 8 to 13 % | U; drifts in R | as brazing sheet | FT; VP | not listed |
| brazed_fin_stock | Thickness | ±0.006 mm at 0.050 to 0.100 mm (vendor); EN 683-3 ±6 % single reading (unclad) | R, last pass | gauge control | VP; HX-S17 | case pass (parts) |
| brazed_fin_stock | Sag in brazing | no standard limit; 15 to 35 mm, test-dependent (catalogue) | R (last-pass reduction), interanneal, D (final anneal) | last-pass reduction 20 to 50 %: sag falls (unclad); "narrow range" (clad) | FT; AB | not listed |
| brazed_fin_stock | Pre-braze strength | catalogue ranges by temper | R after interanneal | final reduction | HX-S10, HX-S17 | per pass (final pass; entered value) |
| brazed_fin_stock | Slit width, edge register | ±0.3 mm; ±0.2 mm (vendor) | D | slitting | VP | nothing |
| hvac_fin_stock | Thickness | ±0.004 mm at 0.080 to 0.115 mm; ±0.006 mm above (YS/T 95.1-2015 T2) | R, last pass | gauge control | EX | case pass (parts) |
| hvac_fin_stock | Strength, elongation, cupping | by alloy and temper; for example 8011-O 85 to 125 MPa, A ≥20 %, cupping ≥6.5 mm | D (final anneal) | anneal temperature within about 10 °C | EX; HX-S22 | not listed (anneal not modelled) |
| hvac_fin_stock | Roughness | Ra ≤0.40 µm (YS/T 95.1-2015 3.4) | R, last pass | roll roughness | EX | nothing |
| hvac_fin_stock | Brush-water class | O: A or B; H2x: A to F (T4) | D (anneal), R (oil left on strip) | oil, anneal | EX | nothing |
| hvac_fin_stock | Flatness | number not seen in the standard; 10 I (one vendor) | R, then D | bending, cooling | VP | case pass |
| hvac_fin_stock | Coil build, splices | layer offset ≤1 mm, telescoping ≤5 mm; splices in ≤10 % of coils | R (winding), D | tension | EX | nothing |
| hvac_fin_stock | Surface | no scratches, holes, corrosion, yellow-brown oil spots | R and D | oil carry-over, anneal | EX | rule only (oil stain) |
| litho_sheet | Thickness | ±0.005 mm at 0.200 to 0.300 mm (GB/T 32183 T3) | R, last pass | gauge control | EX | case pass (parts) |
| litho_sheet | Flatness | ≤6 I recommended; wave ≤2 mm, ≤3 per m (GB/T 32183 4.3.4, 4.3.5) | R, then D (leveller) | bending, cooling | EX | case pass |
| litho_sheet | Roughness and its spread | Ra 0.15 to 0.28 µm across; ±0.02 µm in a coil; Rz ≤2.5 µm (GB/T 32183 4.4) | R, last pass | roll Ra and wear, reduction ≥20 %, oil viscosity | EX | nothing |
| litho_sheet | Chatter marks | not visible (YS/T 421 T9) | R | speed, vibration | EX | per pass |
| litho_sheet | Roll marks, periodic marks, roll grit streaks | not visible or not allowed (YS/T 421 T9) | R | roll surface | EX | rule only |
| litho_sheet | Feed marks | no severe cloth-like pattern (YS/T 421 T9) | R; cause: uneven roll grinding | grinding | EX | rule only (pitch rule) |
| litho_sheet | Herringbone | not allowed (YS/T 421 T9) | R | reduction per pass, oil film | EX | per pass (reduction band) |
| litho_sheet | Torn, streaky surface | visual; pickling score | R, first and second pass | reduction per pass ≤60 to 65 % | EX | not listed (a reduction check would be a rule) |
| litho_sheet | Graining streaks | visual after graining or anodising test | U (hot band, ingot) | hot rolling, interanneal | catalogue | not listed |
| litho_sheet | Bright-dark stripes, colour difference | slight, not evident (YS/T 421 T9) | R | roll gap setting, local lubrication | EX | nothing |
| litho_sheet | Pick-up, rolled-in particles | not allowed with depth (YS/T 421 T9) | R and U | roll coating, cleanliness | EX | nothing |
| litho_sheet | Strength and bake strength | Rm 145 to 220 MPa; 125 to 200 MPa after 240 °C (YS/T 421 T7, T8) | R total reduction; interanneal | cold reduction, coil temperature | EX | per pass (final pass; entered value) |
| litho_sheet | Burr | ≤0.080 mm (YS/T 421 4.6.1) | D | slitting | EX | nothing |
| litho_sheet | Side camber | ≤1.0 mm per 2000 mm (GB/T 32183 4.3.6) | R and D | wedge | EX | not listed |

---

## Where this reading qualifies the repository's catalogue

1. `docs/thin-gauge-products.md`, section 26, alloy table: "| 8011 | Closure alloy. | HX-S38,
   HX-S39 |" and "8011 H14/H16 ... 130–165 MPa [HX-S38, HX-S39]". The HX-S38 document as read
   here (revision dated 14 October 2026) lists 3104, 3105, 5042, 5182 and 5352 only; its
   closure sheet is 3105-H19, 3105-H25 and 5352-H26. The 8011 values are in YS/T 91-2020 and
   GB/T 40319-2021 [EX], not in HX-S38.
2. Same file, section 24: "Other: Earing ≤4 %. [HX-S38]". This is one producer's limit in its
   own free-draw test. The standard read here gives ≤3 % and can makers give a two-sided 0.5 to
   3 %. A single upper limit of 4 % would pass coils that a can maker rejects.
3. Same file, section 25: "Flatness: Edge wave ≤3.2 mm. [HX-S38]" is listed for can end only.
   HX-S38 prints the same 0.125 in limit, with a 1 % buckle height to length ratio, for closure
   sheet and food end stock too.
4. Same file, "What was not found": "Clad-ratio tolerances", "A pass schedule for brazing
   sheet" and "Primary-source I-unit specifications for litho or fin stock". The first is in
   JIS Z 3263 Table 10 [FT]; one six-pass schedule is in PQS-KRO24 [FT]; an I-unit value for
   CTP litho strip is in GB/T 32183 4.3.5 [EX]. For fin stock an I-unit value is still vendor
   only.
5. Same file, sections 24 to 27, "Rolled: not published". Published: can body on a three-stand
   tandem [PQS-WIN99 FT]; can end on single-stand four-high then six-high [PQS-MOR13 FT].
6. Same file, section 22: the 2015 fin standard removed 8006 and added 7072
   [PQS-YS951 EX, foreword]; the catalogue's alloy list (from vendors) carries 8006 and not
   7072. Both are in use by different sources.
7. `phase4-literature.md` Part 4 gives a litho final-pass roll Ra of 0.2 to 0.5 µm [P4-PIT];
   the catalogue gives 0.07 to 0.18 µm [HX-S34]. The two are not reconciled anywhere.

---

## Looked for and not found

- **EN 541 tables** (tensile, earing, thickness, flatness, surface). Only the preview pages 1
  to 7 open. Terms: "EN 541 rolled products for cans closures lids thickness tolerance earing".
- **EN 485-4 flatness for strip, EN 683-2 O and H2x table, ASTM B209, GB/T 3880.3.** Not opened.
  EN 485-4 thickness values were seen only as reproduced in a buyer document.
- **A standard limit for sag**, and the clad-ratio and thickness tables of GB/T 33369-2016 and
  YS/T 446-2011. Terms: "GB/T 33369 包覆率允许偏差 厚度允许偏差 翅片用复合箔 下垂".
- **Tensions for any of the eight products**, and speeds for all but can body. Terms: "cold
  rolling tandem mill can stock speed lubricant work roll roughness", "litho strip cold rolling
  mill single stand speed rolling oil viscosity final pass".
- **Stand-by-stand gauges of a can-stock tandem mill.**
- **Roll roughness for can body, can end, closure, fin or transformer strip.** Only strip
  roughness windows were found.
- **A measured link from rolling speed, tension or coolant to flatness, streaks or reject rate**
  for these products. Terms: "litho strip cold rolling surface defects streaks roll grinding",
  "fin stock collar crack rolling oil residue flatness".
- **Third-octave chatter threshold speeds for aluminium strip.** Found for steel tandem mills
  only (600 to 1400 m/min at exit gauges under 0.8 to 0.9 mm) and vendor statements for
  aluminium. Terms: "third octave chatter aluminium cold rolling can stock speed limit".
- **Conductivity against cold work or anneal for 1xxx strip**, as data. Terms: "aluminium
  transformer strip annealing conductivity 1060 O temper paper".
- **Lacquer adhesion against rolling-oil residue or surface state** for closure or end stock.
- **Residual carbon or oil limits for litho strip** in mg/m².
- **Flow-stress laws at cold-rolling strain** for 3104, 8011, 3105, 3102 and the 4xxx liners.
  Terms: "flow stress work hardening AA3104 AA5182 AA3003 AA8011 cold rolling large strain".
- **Profile or crown limits** for any of the eight products.
- **Reject or scrap shares by cause** for any of the eight products.

---

## Sources

### Existing ids read further here

| Id | What was read here | Tag |
|---|---|---|
| HX-S38 | Producer specification "Rolled Aluminum Can Sheet Products", imperial version, revision dated 14 October 2026: all product pages as extracted (body, bottle, closure, end, coated end, food end, tab, coil general). https://online.kaiseraluminum.com/depot/PublicProductInformation/Document/1081/Kaiser_Aluminum_Can_Sheet_Products.pdf | FT here |
| HX-S25 | US 10,696,040, litho strip with high cold-rolling pass reduction: background, description of Fig. 3, the two streak tests and the discussion of experiments 1 to 14 (tables not in the extract). https://exa.ai/library/legal/patent/65pnqk7f4cy ; https://trea.com/information/litho-strip-with-high-cold-rolling-pass-reduction/patentapplication/aa3a85b4-064a-4b9b-9455-24973e3e827e | EX here |
| HX-S34 | US 2013/0263749, same title and applicant as the catalogue's second entry under this id (`[derived]` that it is the same family): background and the removal range. https://www.patents-review.com/a/20130263749-litho-strip-electrochemical-roughening-method-manufacture.html | EX here |
| HX-S36 | Achenbach book extract: one sentence on can-stock mills, seen in a search extract | EX here |
| P4-POO11 | Poole, Embury, Lloyd, "Work hardening in aluminium alloys" (2011): section 11.5.2 text on 5182 | EX here |
| HX-S3, HX-S9, HX-S10, HX-S11, HX-S13, HX-S17, HX-S22, HX-S33, HX-S40, P4-PIT, PK-S3, PK-S27, TM-LB2, TM-LB12, TM-LB13 | cited from the catalogue or the Phase 4 report, not re-read | as there |

### New sources

| Id | Title, authors or issuer, year, venue | URL or DOI | Part read | Tag |
|---|---|---|---|---|
| PQS-GB40319 | GB/T 40319-2021, Aluminium alloy sheets, strips and foils for drawn cans (拉深罐用铝合金板、带、箔材). SAMR/SAC | https://www.renrendoc.com/paper/529272397.html | clauses 1 to 10 and Annex A as machine-extracted from a document-share preview; Tables 2, 5 to 16; annexes B to G not shown | EX |
| PQS-YS435 | YS/T 435-2009, Wrought aluminium alloy strips for can body. MIIT | https://www.chinesestandard.net/PDF/English.aspx/YST435-2009 ; https://www.gb-gbt.com/PDF/Chinese.aspx/YST435-2009 | foreword, scope, Table 1 | EX |
| PQS-YS91 | YS/T 91-2020, Aluminium and aluminium alloy sheets, strips and foils for twist caps. MIIT | https://www.duodown.com/biaozhun/2048184.html | foreword, clauses 1 to 5, Tables 1 to 6 (Tables 4 to 6 scrambled) | EX |
| PQS-YS421 | YS/T 421-2017, Aluminium sheets, strips and foils for indirect offset plate; and YS/T 421-2007, clause 3 | https://max.book118.com/html/2023/0802/6104154224005205.shtm ; https://www.antpedia.com/standard/2053301443-10.html ; https://www.renrendoc.com/paper/240603178.html | 2017: foreword, clause 4, Tables 1 to 9 in part; a third-party summary; 2007: foreword and definitions 3.1 to 3.4 | EX |
| PQS-GB32183 | GB/T 32183-2015, Aluminium strips for computer-to-plate printing plates. AQSIQ/SAC | https://www.guifanku.com/949956.html | clauses 1 to 4.4, Tables 1 to 5 | EX |
| PQS-YS951 | YS/T 95.1-2015, Aluminium foil for air conditioner fins, Part 1: finstock; with a summary of the 2025 edition | https://www.duodown.com/biaozhun/2642187.html ; https://kpt-bj.com/ys-t-95-1-2025-aluminium-and-aluminium-alloys-strip-and-foil-for-air-conditioner-radiator-part-1-finstock-1031956520.html | 2015: foreword, clauses 1 to 3.9, Tables 1 to 5 (Table 5 scrambled); 2025: vendor-style summary | EX; VP |
| PQS-YS952 | YS/T 95.2 (draft "202×"), Aluminium strips and foils for air conditioner fins, Part 2: coated | https://www.renrendoc.com/paper/518971700.html | clauses 1 to 7, Tables 2 to 6 | EX |
| PQS-JISZ3263 | JIS Z 3263:2002, Aluminium alloy brazing filler metals and brazing sheets. JSA | https://kikakurui.com/z3/Z3263-2002-01.html | clauses 1 to 7 text; Tables 7 to 12 read from page images (pages 8 to 10); cell spans of the proof-stress column of Table 7 not certain | FT (tables 7 to 12) |
| PQS-GB33369 | GB/T 33369-2016, Aluminium alloy clad sheets, strips and foils for brazing | https://www.guifanku.com/951402.html ; https://www.chinesestandard.net/PDF.aspx/GBT33369-2016 | scope, definitions, Table 1 in part, clauses 5 and 6 in part; tolerance tables not shown | EX |
| PQS-EN14121 | EN 14121:2009, Aluminium and aluminium alloys - Sheet, strip and plate for electrotechnical applications. CEN | https://cdn.standards.iteh.ai/samples/31662/eddbe2eb36ba49a5be78d00be8c65af1/SIST-EN-14121-2009.pdf | preview: scope, clauses 4 to 6, Table 1 | FT (preview) |
| PQS-EN541 | EN 541:2006, Rolled products for cans, closures and lids - Specifications. CEN | https://cdn.standards.iteh.ai/samples/26715/59c7cc66ae04416c903facd09283056f/SIST-EN-541-2007.pdf | preview pages 1 to 7: contents, foreword, scope, definitions, clause 4 start. No table | FT (preview; tables not seen) |
| PQS-YS713 | YS/T 713-2009, Aluminium strips and foils for dry-type transformers; with vendor reproductions of its tolerance and burr tables | https://www.chinesestandard.net/PDF/English.aspx/YST713-2009 ; https://www.chalcoaluminum.com/knowledge/aluminum-foil-transformer-winding/ | scope and Table 1 of the standard; vendor tables | EX; VP |
| PQS-TRD | "Aluminium foil for transformer windings", material standard DL/ZY07-001 of a transformer-equipment maker (2018) | https://cnimg-bjyyb.oss-cn-qingdao.aliyuncs.com/sites/33000/33334/20180929083739222.pdf | whole document as extracted | VP |
| PQS-TRV | Vendor and trade pages on transformer strip: route, burr, oil, edge | https://www.jianhuimetals.com/round-edge-transformer-aluminum-foil-strip-production-proces.html ; https://www.hm-alu.com/a/aluminum-strip-for-transformer-winding.html ; https://tasuu-windingwire.com/product/high-strength-aluminium-foil-for-hv-lv-transformer-windings-excellent-electrical-conductivity-annealed-edge-condition/ ; https://www.lpwindingwires.com/1060-transformer-aluminum-foils/ ; https://www.aluminiumstrips.com/a/astm-standard-1060-ho-o-aluminum-strip-for-power-transformer-applications.html | search extracts | VP |
| PQS-WIN99 | M. R. van der Winden, "Laboratory simulation and modelling of the break-down rolling of AA3104", PhD thesis, University of Sheffield, 1999 | https://etheses.whiterose.ac.uk/id/eprint/15043/1/301279.pdf | sections 1 and 2.1.1 to 2.2 | FT |
| PQS-HUM04 | F. J. Humphreys, M. Hatherly, "Recrystallization and Related Annealing Phenomena", 2nd ed., 2004, chapter 15 | http://users.encs.concordia.ca/~mmedraj/tmg-books/Recrystallization%20and%20Related%20Annealing%20Phenomena/Chapter%2015%20-%20Control%20of%20Recrystallization.pdf | section 15.2.2 | FT |
| PQS-HIR05 | J. Hirsch, "Texture evolution and earing in aluminium can sheet", Materials Science Forum 495-497 (2005) 1565-1572 | https://www.researchgate.net/publication/250345094_Texture_Evolution_and_Earing_in_Aluminium_Can_Sheet | long extract: text and Table 1 | EX |
| PQS-HIR08 | J. Hirsch, "Texture evolution during rolling of aluminium alloys" (2008) | https://www.researchgate.net/publication/286952758_Texture_evolution_during_rolling_of_aluminium_alloys | extract of the can-stock part | EX |
| PQS-SPR93 | "Effect of cold working and annealing on mechanical properties and microstructure of hot rolled Al alloy 3104" (authors and year not shown in the extract) | https://doi.org/10.1007/BF02833243 | abstract | AB |
| PQS-HU11 | Hu, Zhang, Zuo, Wang, "An earing control method for 3104 aluminium alloy sheet through cold rolling texture modification" (2011) | https://pdf.hanspub.org/ms20110300000_50754121.pdf | extract | EX |
| PQS-SMS16 | R. Ohrndorf, "Rolling plant technology for can stock and aluminium body sheet", conference slides, 2016 | https://middleeastmetals.ir/Panel_EN/Attachments/636001565324574136.pdf | slide text | VP |
| PQS-TAL1301 | R. Woodward, TALAT Lecture 1301, "The rolling of aluminium: the process and the product", EAA, 1994 | https://afcma.org/wp-content/uploads/2021/02/aluminum_rolling.pdf | extract | EX |
| PQS-MOR13 | G. K. Morrison, "Tensile strength anisotropy in AA5182 aluminium can end stock: the effect of coil coating on microstructure", MSc thesis, University of Cape Town, 2013 | https://open.uct.ac.za/server/api/core/bitstreams/285cc3a2-8d74-4d53-9137-20eff215b14d/content | abstract and section 2.3 | FT |
| PQS-EBE19 | "Effect of compositional and processing variations in new 5182-type AlMgMn alloys on mechanical properties and deformation surface quality", Materials 12 (2019) 1645 (authors not shown in the extract) | https://www.mdpi.com/1996-1944/12/10/1645 | extract | EX |
| PQS-US458 | US 4,582,541, Process for producing strip suitable for can lid manufacture (1986) | https://exa.ai/library/legal/patent/xmh76vjs247 | one-paragraph extract | EX |
| PQS-ALC64 | GB 1,006,388 / US 3,192,752, Cold rolling aluminum and product (1964) | https://www.freepatentsonline.com/3192752.html | abstract | AB |
| PQS-EP237 | EP 2 376 241 A1, Rolling mill temperature control | https://patents.google.com/patent/EP2376241A1 | background paragraphs | EX |
| PQS-STLE17 | A. Hobbis, "Roll cooling in aluminum hot and cold rolling mills", STLE 2017 slides | https://www.stle.org/images/pdf/STLE_ORG/AM2017%20Presentations/Nonferrous%20Metals/STLE2017_Nonferrous%20Metals%20II_Session%206L_A.%20Hobbis_Roll%20Cooling%20in%20Novelis%20Aluminum%20Hot%20and%20Cold%20Rolling%20Mills.pdf | slide text | VP |
| PQS-AXA | Property risk guideline PRC.17.13.1, Aluminum rolling mills | https://axaxl.com/prc-guidelines/-/media/axaxl/files/pdfs/prc-guidelines/prc-17/prc17131aluminumrollingmillsv1.pdf | cold-mill paragraphs | VP |
| PQS-CHAT | Mill-builder news on a two-stand cold mill with active chatter damping (2025); Prihod'ko et al., vibration monitoring of a five-stand steel tandem mill | https://www.sms-group.com/insights/all-insights/novelis-new-tandem-cold-mill-is-taking-shape ; https://metaltehnomash.com.ua/PDFiles/article_05.pdf | extracts | VP |
| PQS-VHA02 | van Haaften, Magnin, Kool, Katgerman, "Constitutive behavior of as-cast AA1050, AA3104, and AA5182", Metall. Mater. Trans. A (2002) | https://link.springer.com/article/10.1007/s11661-002-0030-8 | abstract | AB |
| PQS-KRO24 | B. Kropf, P. Cvahte, M. Arzenšek, J. Kraner, "Cold rolling technology optimization for EN AW 4343/3003/4343 cladded aluminum alloys ...", Metals 14 (2024) 230 | https://doi.org/10.3390/met14020230 | whole text; tables and figures not in the extract | FT (text) |
| PQS-TOH87 | K. Tohma, M. Asano, Y. Takeuchi, "Sagging resistance of Al-Mn alloy core brazing sheet", J. Japan Inst. Light Metals 37 (1987) 119 | https://doi.org/10.2464/jilm.37.119 | English abstract; parts of the results text and the conclusions | EX |
| PQS-ORT96 | A. Örtnäs, K. Schölin, "Sagging resistance of braze clad fin material for evaporators and condensers", SAE 960246 (1996) | https://doi.org/10.4271/960246 | abstract | AB |
| PQS-JIN18 | Jin Danping, Liu Huanhuan, Zhao Jie, "Influence of heat treatment on sagging resistance of brazing aluminium fin foil", Nonferrous Metal Materials and Engineering 39(5) (2018) 19-23 | https://snm.usst.edu.cn/html/2018/5/20180504.htm | whole HTML text | FT |
| PQS-LIU17 | Liu et al., "Effect of microstructural evolution on sagging behavior of cold-rolled aluminum foil during the brazing thermal cycle", J. Mater. Eng. Perform. (2017) | https://www.osti.gov/biblio/22860815 | abstract | AB |
| PQS-KAN21 | Kang, Zhou, Deng, Lei, "Effects of annealing and deformation on sagging resistance of a hot-rolled, four-layered Al alloy clad sheet", Adv. Mater. Sci. Eng. (2021) 6625548 | https://doi.org/10.1155/2021/6625548 | abstract and results extract | EX |
| PQS-TU11 | Tu, Liu, Zhang, Zhang, "Improving brazeability of AA3003+Zn brazing aluminum sheets by final annealing", Adv. Mater. Res. 197-198 (2011) 1555 | https://www.scientific.net/AMR.197-198.1555 | abstract | AB |
| PQS-WAN24 | Wang et al., "The influence of annealing process on the sagging resistance of AA3003 foil and laminated AA4343/AA3003/AA4343 composite foil materials", J. Mater. Res. Technol. (2024) | https://doi.org/10.1016/j.jmrt.2024.08.207 | abstract | AB |
| PQS-BEN18 | M. J. Benoit, R. Kaur, M. Wells, H. Jin, S. Winkler (names as listed on the page read; order not confirmed), "Sagging resistance of warm formed aluminum brazing sheet", J. Mater. Process. Technol. (2018) | https://doi.org/10.1016/J.JMATPROTEC.2017.11.041 | abstract | AB |
| PQS-LU09 | Lu Yong-hong, "Research on change rule of cladding rate of hot-rolled aluminum matrix brazing sheet", Aluminium Fabrication (2009) | http://en.cnki.com.cn/Article_en/CJFDTOTAL-LJGO200904015.htm | abstract | AB |
| PQS-INP | Indian patent application 202121040156, "Method of making aluminium brazing sheet" (2021) | https://www.quickcompany.in/patents/method-of-making-aluminium-brazing-sheet | claims and description extract | EX |
| PQS-CHV | Vendor pages on brazing strip and sheet: clad-ratio and thickness tolerances | https://www.chalcoaluminum.com/knowledge/aluminum-brazing-strip-2506-lx/ ; https://www.chalcoaluminum.com/knowledge/aluminum-brazing-sheet-2506-zmy/ | search extracts | VP |
| PQS-CLV | Trade article reporting a trial: "Influence of annealing process on earing rate of 8011 cast-rolled aluminum alloy for bottle caps" | https://hw-alu.com/blog/influence-of-annealing-process-on-earing-rate-of-8011-cast-rolled-aluminum-alloy-for-bottle-caps.html | whole page as extracted | VP |
| PQS-SHI21 | Shi, Mao, Shen, "Microstructure, texture and earing of 8011 cold rolled sheets ...", J. Phys.: Conf. Ser. 1802 (2021) 022045 | https://iopscience.iop.org/article/10.1088/1742-6596/1802/2/022045/pdf | abstract and section 3.2.3 | EX |
| PQS-KRA23 | Kraner, Kim, Kim, Paulin, "Relevance of cold-rolling technology for the texture and anisotropy of EN AW-8011A aluminum alloys" (2023) | https://www.researchgate.net/publication/376436295 | abstract, Table 2, conclusions | EX |
| PQS-BOZ12 | V. Bozkurt, "Process parameter optimization of A8011 pilfer-proof material using response surface methodology", thesis, 2012 | https://polen.itu.edu.tr/entities/publication/cc2267a4-2120-44ee-b11b-6decd9c2e327 | abstract | AB |
| PQS-GUA03 | L. Z. Guan, "Air conditioning foil formability and fin stamping defects", master's thesis, 2003 | https://www.globethesis.com/?t=2191360062986247 | abstract | AB |
| PQS-JIN11 | Jin Lin-bao, "Analysis on the defects produced during the aluminum foil fin for the air conditioner performing", Light Alloy Fabrication Technology (2011) | http://en.cnki.com.cn/Article_en/CJFDTOTAL-QHJJ201105012.htm | abstract | AB |
| PQS-HAO | Vendor page on fin foil | https://www.aluminum-foil.net/aluminum-foil-for-heat-exchanger-fins/ | search extract | VP |
| PQS-YAO06 | Yao Qun, Wang Shiqin, Wang Huaigong, "Quality needs of aluminium sheet used for presensitized plate", Light Alloy Fabrication Technology 34(9) (2006) 30 | https://max.book118.com/html/2017/0521/108126690.shtm | extract of pages 30 to 31 | EX |
| PQS-BUY06 | "Investigation of the (sub)surface of commercially pure rolled aluminium alloys by means of total reflectance, r.f. GDOES, SEM/EDX and FIB/TEM analysis", Surf. Interface Anal. (2006) (authors not confirmed from the extract) | https://doi.org/10.1002/sia.2205 | abstract | AB |
| PQS-LE04 | "Surface oxide fracture in cold aluminium rolling" (authors not shown in the extract; published 2003 to 2004) | https://orthoarchives.com/en/orthoscience/article/W2023954488 | abstract | AB |
| PQS-VT | "The effect of forward slip on the surface finish of cold rolled aluminum", MSc thesis, Virginia Polytechnic Institute (author and year not shown in the extract) | https://vtechworks.lib.vt.edu/server/api/core/bitstreams/9f04ee8a-1732-4f77-bbfd-3e18e0db7573/content | introduction, method and conclusions extract | EX |
| PQS-BUT11 | S. T. Button, "Numerical and experimental analysis of lubrication in strip cold rolling", J. Braz. Soc. Mech. Sci. Eng. (2011) | https://www.scielo.br/j/jbsmse/a/MZg5Sd9hHhw87FrgXxhZ7Ht/?lang=en | test conditions and conclusions | EX |

### Standards not opened

| Standard | What a secondary source says it contains |
|---|---|
| EN 541:2006 (tables) | Clause 5 mechanical properties with 5.1 tensile and 5.2 earing; clause 6 tolerances with 6.1 thickness; clause 7 surface finish; scope 0.150 to 0.500 mm [own contents page; a catalogue listing] |
| EN 485-4 | thickness tolerance by gauge and width (values in PQS-TRD and HX-S18); strip flatness not specified [HX-S18] |
| EN 683-2 | O, H22, H24 table for finstock not read [HX-S17] |
| EN 573-3 | chemistry only [catalogue] |
| ASTM B209 | cited by vendors for alloy and temper of 1060 strip and fin stock; no clause seen |
| GB/T 3880.3 | the method for wave height and side camber named by GB/T 40319, YS/T 91 and GB/T 32183; no value seen |
| GB/T 33369-2016, YS/T 446-2011, YS/T 69-2012 | clad-ratio deviation, thickness, burr and camber tables exist by their contents lists; values not seen |
| YS/T 713-2009 | tolerance and burr tables seen only as vendor reproductions |

## Scripts

`work/calc.py` in this folder: reductions, unit conversions, conductivity in % IACS and the
tolerance percentages marked `[computed]`. Standard library only.

Downloads, not executed: `downloads/jis_z3263/` (one HTML page and three page images),
`downloads/en541_preview/` (one HTML page, the preview PDF and its extracted text),
`downloads/kropf2024/` (a blocked-request stub; the article was read through the search reader).
