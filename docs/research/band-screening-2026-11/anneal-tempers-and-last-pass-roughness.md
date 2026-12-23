# Two judgements in "Check a set-up": which tempers show the final anneal, and which roll the foil takes its roughness from

Research note, 2026-12-22. It settles two judgement calls made when `setup_check.final_anneal`
and `setup_check.surface_for_coating` were built (`physicroll/after_mill.py`, register rows
L-SET-20 to L-SET-23). Order of work: the repository's own notes and catalogue first, then the
web, then judgement. Nothing here was checked on a mill. No code was changed.

Tags as in the repository: `FT` full text read, `EX` excerpt, `AB` abstract or snippet, `VP`
vendor, trade or teaching page, `[derived]` and `[computed]` this note's own arithmetic or
inference, "not verified" a statement without a source opened here. A source the repository
already holds keeps its id; new sources are `JA-1` to `JA-27`. Where a page was delivered as a
long passage by a search tool and not opened as a whole, the tag is `EX` and the table of
sources says so.

---

## Summary

**Judgement 1, which tempers show "After the mill: final anneal".**

- Keep the full part for the soft temper (O, soft, dead soft, annealed), as now.
- Show a **short form** for partly annealed tempers (H2x: H21, H22, H24, H26, H28, and the words
  "partly annealed" or "partially annealed"): the anneal temperature beside the oil's end of
  distillation, and the published facts on sticking, stains and partial anneals. **Do not work
  out the patent's time range** for them.
- Do not show it for H1x, H3x, H4x, hard foil or battery collector foil, as now.
- With no temper entered: full form if the catalogue lists the soft temper only (12 products, as
  now); short form if every temper the catalogue lists is O or H2x (3 products: both container
  foils and HVAC fin stock); otherwise nothing until the temper is entered.
- Say nothing computed about anneals between passes; one sentence that they are not covered.
- For battery collector foil add two published lines to "Surface for coating" (a low-temperature
  hold of the coil, and lamps at the slitter). They do not belong in the anneal part.

Strongest evidence: the standards define H2x as strain-hardened **and then partially annealed**
[JA-1 EX, JA-2 EX], so the coil is annealed after the last pass. The oil concern applies at
least as much: a standard for fin stock allows water-brush class A to F for H22, H24 and H26
against A or B for O [PQS-YS951 EX]; an older patent says the temperature that drove the oil out
"fully annealed the foil", so clean foil with less than a full anneal "could not be produced"
[JA-3 FT]; a container-foil patent puts the time the strength needs at 10 to 15 h and the time
the oil needs at 25 to 120 h [JA-5 EX]. The time rule itself is published for soft foil only:
the Japanese text says the final anneal softens the foil, names no hard or partly annealed
temper, and its examples anneal at 300 to 420 °C, 40 to 120 °C above the oil's end point [GP-D2,
re-read here in the original and in translation, EX]. Confidence: high on which tempers are
annealed and on the patent's scope; medium on the exact shape of the short form, which is a
design choice.

**Judgement 2, one work-roll roughness for all passes.**

- Choose (b): add one optional value, **"Work-roll roughness Rq in the last pass"**, read only by
  the coating line and the anneal rule. Without it, fall back to the mill's one roughness and say
  so. Do not reword the existing question to mean the last pass: the friction and oil-film checks
  and "Find causes" read it for the pass under study.
- The anneal rule should use, in this order: the strip roughness entered; the last pass's roll;
  the mill's roll. For a doubled last pass the roll gives the bright faces only and the block
  should say so.
- Published typical finishing roughness may be shown as a reference line, beside the entered
  value and never in its place.
- Two corrections to the words on the page that do not depend on (b): the coating window applies
  along **and** across the rolling direction, and an as-rolled foil is several times smoother
  along than across, so "inside the window" from a roll roughness holds for the across direction
  only [P4-US974, description and Table 1 re-read here, EX]; and the anneal patent's Ra is
  measured along the length of the foil [GP-D2 EX].

Strongest evidence: every source that prints roll roughness by pass shows the rolls getting
smoother toward the last pass, by a factor of about 2 to 10 between roughing and finishing
[RG1, RG2, RG5, RG6, BF-S11 to BF-S16, PQF-CN1129, BF-S34, and here JA-12 FT, JA-6 EX, JA-15 EX]
`[computed]`. Foil "nearly conforms" to the roll after one pass [PK-S27 EX; the conference
draft read in full here] and "tends to assume the surface finish of the work roll" [JA-15 EX],
so the foil's bright surface is the **last** roll's. Confidence: high that one value for all
passes can be wrong by a factor of 2 to 10 for the purpose of the coating line; medium on (b)
against waiting for per-pass rolls (a design choice); low on any number for the transfer ratio
or for roll wear, which are not published for aluminium foil.

---

## Judgement 1. Which tempers count as "annealed"

### 1.1 What the code does now

`after_mill.annealed(product_id, temper)`: shown when the entered temper is O, soft, dead soft or
annealed; with no entered temper, shown when the catalogue lists only soft tempers (12 products);
never for the three battery collector products; H22 and the like do not show it (L-SET-23: "although
it is annealed too: the rule is for driving the oil out at full anneal"). The catalogue's tempers
[read from `physicroll/band_products.py` by script]:

| Tempers listed | Products |
|---|---|
| soft only (O or "soft") | pouch laminate foil, tab foil, high-voltage anode foil, cold-form foil, strip-pack foil, household foil (two), converter foil, cigarette liner, retortable container foil, transformer strip, aseptic carton foil |
| O or H2x only | container foil wrinkle-wall (H21, H22, H24), container foil smooth-wall (H22, O), HVAC fin stock (O, H22, H24, H26) |
| mixed, with and without a final anneal | capacitor cathode foil (soft, hard, O, H18, H22), low-voltage anode foil (soft, hard), dairy lidding (O, semi-hard), brazing sheet (H24, H14, O), plain capacitor foil (O, H18), battery collector foil (H18, H19, O; the O from vendor pages, held as an error [BF-S48]) |
| no final anneal | blister lidding (H18, H19), brazed fin stock (H14, H16, H18), litho sheet (H18, H19), can body (H19), can end (H19, H39, H48), closure sheet (H14, H16, H19, H25), thick and carbon-coated collector foil (H18) |

### 1.2 Evidence

**(a) Which temper designations involve an anneal after the last pass.**

- EN 515:2017, clause 5.2: O "applies to products which are annealed to obtain the lowest
  strength temper". Clause 7.1: H1x "strain hardened only ... without supplementary thermal
  treatment"; H2x "strain-hardened and partially annealed ... strain-hardened more than the
  desired final amount and then reduced in strength to the desired final level by partial
  annealing"; H3x "strain-hardened and stabilized ... either by a low temperature thermal
  treatment or as a result of heat introduced during fabrication ... applicable only to those
  alloys which, unless stabilized, gradually age-soften at room temperature"; H4x
  "strain-hardened and lacquered or painted ... may be subjected to some partial annealing during
  the thermal curing" [JA-1 EX, the standard's preview pages].
- The American system says the same in nearly the same words; H3 "is used only for those alloys
  that will gradually age soften at room temperature if they are not stabilized" [JA-2 EX, a
  handbook chapter revised by the Aluminum Association's own author; ANSI H35.1 itself and
  ISO 2107 were not opened]. The repository already holds "H2x: strain hardened, then partially
  annealed" [BG-G40].
- So: O and H2x have a thermal step after the last cold-rolling pass that sets the temper. H1x
  has none. H3x has a low-temperature stabilising treatment and applies to Al-Mg alloys. H4x is
  heated when the lacquer is cured, on a coating line, not as a coil in a furnace.
- Stabilising, in numbers: 120 to 200 °C in industry, "approximately 4 hours at 150 °C" for 5182
  can end stock; 120 °C for 1 or 4 h did not stabilise in that study, 150 °C did [JA-13 EX]. "4
  hours at 150 °C"; a partly annealed material "would not need this treatment" [JA-14 AB]. The
  repository holds "coil stabilised near 150 °C" [PQS-WIN99]. This is far below the distillation
  range of a rolling oil (end points of 240 to 300 °C in the sources below). The strip is
  lacquered afterwards on a coating line, where it reaches 250 to 260 °C for up to 3 minutes
  [JA-13 EX]. Stabilising is not an oil-removal anneal.

**(b) Temperature and time of a partial anneal against a full soft anneal.**

| Anneal | Temperature | Time | Product | Source |
|---|---|---|---|---|
| Full, soft | 250–300 °C metal | 30–60 h by coil size | thin strip and foil, practice of 1980 | SS-S74 (GP-D3), FT here |
| Full, soft | 240–280 °C metal | up to 70 h | packaging foil | PK-S1 |
| Full, soft | 235 °C / 90 h to 285 °C / 2 h | | 6.5 µm foil, one plant | PK-S16 |
| Full, soft | 290 °C | 18–24 h for a coil 30 cm wide | household foil, a patent | PQF-WO99, EX here |
| Full, soft | 260 °C | 60 h | 8011 container foil of 0.098 mm, Rm 94 MPa | JA-5 EX |
| Full, soft | 260–350 °C | 16–20 h up to 500 mm wide, 25–30 h for 500–1000 mm, 40–50 h above 1000 mm | container foil 0.024–0.15 mm, after a wash | JA-6 EX |
| Full, staged | 180–210 °C × 8–12 h, then 220–250 °C × 16–20 h, then 180–210 °C × 12–14 h | | 8011 tape foil 0.028–0.045 mm, Rm 70–85 MPa | JA-7 EX |
| Partial | 240–270 °C | not given | DC-cast 1100 fin stock, 0.10–0.13 mm | HX-S22; EP family member read here, EX |
| Partial | 245–255 °C, furnace at most 10 °C above the metal | under 10 h; examples 250 °C × 7 h, 248 °C × 8 h | continuous-cast fin stock, 0.10 mm | HX-S22, EX here |
| Partial | 200–300 °C | "prolonged times up to 15 hours" | cold-rolled strip in general (background of a patent) | JA-4 EX |
| Partial | 290 °C (325 and 360 °C tried) | 25 h in all, heating included | 8011 air-conditioner foil, half-hard | JA-9 VP |
| Partial | 265–272 °C | 25–30 h | fin stock, Rm 133–136 MPa | HX-S21 |
| Partial | 360–370 °C | not given | 8014-H22 (manganese-bearing) | HX-S23 |

- Read together: a partial anneal of the common foil alloys sits in the same temperature band as
  a full anneal, 240 to 300 °C, and is **shorter** and held closer to a set temperature, because
  the strength falls steeply once recrystallisation starts ("at 500 °C recrystallization takes a
  few seconds, at 380 °C a few minutes and at 280 °C a few hours" [JA-4 EX]; "precipitous decline
  in strength" [HX-S22 EX]). Alloys with manganese need more heat for the same softening
  [JA-9 VP, HX-S23]. `[derived]`
- No source gives a rule for the time of a partial anneal from the coil's width. The time is set
  by the property.

**(c) Does the oil-removal concern apply to a partial anneal?** Yes, and more sharply.

- "The temperature required to effectively remove the rolling oil from the coil was a temperature
  which fully annealed the foil. Therefore a cleaned aluminum foil having less than a full anneal
  could not be produced." The patent's answer is a furnace under partial vacuum, claimed also for
  an anneal "less than the temperature required for a full anneal" [JA-3 FT, 1971; its oils boil
  near 288 °C and its anneals reach 370–400 °C, hotter than today's practice].
- With ozone in the furnace "a foil surface which is completely free of residuals ... can be
  achieved at annealing temperatures as low as 150 °C. Use can be made of this when one does not
  wish to convert the hard rolled foil to a completely soft condition." Without ozone, a short or
  cool anneal left oil and stuck **more**: 5 µm foil, 215 °C for 2 h: droplet 4 mm, sticking
  0.70 g/mm; 215 °C for 6 h: 6.5 mm, 0.85 g/mm; 215 °C for 40 h: 9.5 mm, 0.10 g/mm; 300 °C for
  2 h: 8 mm, 0.41 g/mm; 300 °C for 6 h: 10 mm, 0.15 g/mm [SS-S74 (GP-D3), FT here: the whole
  table]. A larger droplet means better wetting.
- The fin stock standard: "the water-brush result of foil in a finished-annealed temper should
  meet Table 4": temper O, class A or B; H22, H24, H26, class A, B, C, D, E or F [PQS-YS951, the
  2015 text read here through a text copy, EX]. The standard itself calls H22 to H26
  "finished-annealed" tempers and expects less of their wetting.
- "The final anneal has two jobs, the properties and the oil ... long practice shows the
  mechanical properties need 10 to 15 h, while removing the oil takes 25 to 120 h or longer." The
  same patent: ordinary 8011 container foil of 115 to 135 MPa "has no requirement on the
  water-brush test"; where the brush test failed, the coating skipped, "especially on wide coils,
  in the middle of the width near the core" [JA-5 EX].
- "Compared with improving the mechanical properties, removing the oil in the anneal is harder."
  Two practices are named: oil first at low temperature and then the properties (6 µm foil:
  200 °C, then 230 °C), or both at once at 230 °C. "The usual temperature for removing oil is
  220 to 240 °C, which follows from the end point of the rolling oil" [OD-ZHJ08, read here as
  most of the body through a text copy, EX; the repository holds it as AB under one author's name,
  the authors are Sun, Sun, Ma, Wang and Zhang]. Base oil in that study: evaporation from 55.7 °C,
  93.9 % gone by 168.8 °C, then oxidation; a long-chain unsaturated ester additive does not
  evaporate at all and oxidises from 161 °C. Stacked sheets held 1 h: oil left at 160 °C, yellow
  stain at the edges at 220 °C.
- Ways round it that are published for partly annealed or strength-limited foil: wash the strip
  before the anneal, then no oil stage is needed ("because the strip passes a tension-levelling
  and cleaning line before the anneal, no oil-removal stage is used" [JA-9 VP]; a wash before the
  anneal [JA-6 EX]); a hold at 180 to 220 °C for 8 to 16 h and a second at 230 to 258 °C before
  the property temperature, under slight vacuum and purging [WE-CN197, EX here]; furnace under
  partial vacuum [JA-3 FT]; ozone [SS-S74 FT]. A fin-foil cycle: 200–230 °C for 1–3 h, 316–375 °C
  for 80–200 min, 266–300 °C for 3–5 h, "to prevent oil spots" [JA-8 AB].
- A trade page on air-conditioner foil says a lower anneal temperature gave a lower brush class,
  falling further with coil width, and advises an anneal "within the distillation range of the
  rolling oil" so that the oil leaves by evaporation [JA-10 VP, unsigned]. Weak, but it is the one
  statement found that names partly annealed fin foil, temperature and width together.
- Is a partial anneal hot and long enough? Published end points of foil rolling oils: 255 °C
  [JA-5], 260, 280 and 300 °C [GP-D2], "300 °C or less" [JA-11], distillation ranges 230–270 °C
  and 210–240 °C [GP-D6], "above 200 °C" [GP-D6]. A partial anneal at 245 to 270 °C is therefore
  **near** the end point, not 40 to 120 °C above it as in the patent's examples, and is 7 to 15 h
  long, not 25 to 120 h `[derived]`. So the answer is "often not, unless the cycle or the strip is
  prepared for it".

**(d) The patent's own scope** [GP-D2, JP H06-108209 A; re-read here: the Japanese text and the
machine translation, both through summaries of the page; the three tables still did not come
through, EX].

- Field: foil of about 5 to 200 µm for packaging food and medicines, laminated or printed. Alloys
  1N30, 1050, 1100, "also" 3003 and 8079.
- The background says the foil "is softened by the final anneal" and at the same time freed of
  oil. The words for hard, half-hard or temper do not occur; H18 does not occur. An anneal between
  passes is mentioned once, as common practice, and is not part of the invention.
- Claim 1: foil finally annealed in an air furnace, contact angle with pure water at most 30°,
  oxide film at most 3 nm. Claim 2: the method, at or above the oil's distillation end point,
  with `0.1 ≤ w / √(Ra · t) ≤ 0.6`. Time counts while the coil is at or above the end point,
  during heating and cooling too. The claims name no temper.
- Ra is "the mean of both faces of the average roughness **along the longitudinal centre line**":
  measured along the length of the foil. Example 1: doubled face 0.35 µm, bright face 0.13 µm,
  mean 0.24 µm. (This matters for Judgement 2.)
- Examples: 1N30, 7 µm, 0.5, 1.0 and 1.5 m wide, oil end point 260 °C, heated at 50 °C/h to
  300 °C; 1100, 15 µm, 1.0 m, end point 280 °C, to 330 °C; 8079, 80 µm, 0.8 m, Ra 0.16 µm, end
  point 300 °C, at 280, 350 and 420 °C, where 280 °C failed. So every passing example anneals 40,
  50 or 120 °C above the end point `[computed]`, all at temperatures that soften these alloys.
- The mechanism in the text (oil vapour leaves from the middle of the width to both coil ends
  through the gap between laps, a gap "proportional to Ra", over half the width) does not depend
  on the temper. The two constants 0.1 and 0.6 do: they were found on soft foil well above the
  end point. `[derived]`
- Two more sources agree with the rule's direction, none gives the rule: "larger coils, having a
  longer path for the rolling oil vapor to travel, require longer annealing time ... As long as
  the temperature exceeds the boiling point of rolling lubricants ... one can obtain satisfactory
  wettability" [PQF-WO99, EX here]; "the wider the coil, the longer the oil vapour takes from the
  middle to the edge ... 260 °C is above the end point of the rolling oil (255 °C) and ensures
  clean removal" [JA-5 EX]. The hold times of JA-6 by width class, set beside the rule with its
  foil-roll roughness of 0.2 µm and the widths 0.5, 1.0 and 1.2 m, give a ratio of 0.25 to 0.45,
  inside 0.1 to 0.6 `[computed; the widths are this note's choice within each class, and that
  strip is washed before the anneal]`. L-SET-22's "no second source gives the rule" stands; "no
  second source supports its direction" would no longer be true.

**(e) Anneals between passes.**

- Not in the patent's rule or examples (above). The sticking figures are for 5 µm foil in a
  finished coil [SS-S74].
- In the catalogue the anneal between passes sits before the foil mill for the lead product
  (0.7 to 2.5 mm, "no source anneals inside the foil mill" [BF-S15, BF-S18, BF-S20]); inside the
  thin-strip route for fin stock (0.1 to 0.6 mm) and litho [HX-S3 to HX-S6, HX-S25].
- Furnace makers build an oil stage into such cycles: the coil "is heated up step-wise and held
  on defined temperatures so that residual oil can evaporate" [JA-27 VP]. A training text links
  oil carried into the intermediate pass with yellow stains after the anneal [GP-R4 VP].
- No published statement was found on whether a stain from an anneal between passes survives the
  passes that follow, and no time rule.

**(f) Battery collector foil (hard).**

- A patent on exactly this: hold the foil-rolled hard foil "at 80 to 160 °C for 1 hour or more",
  as a coil in a batch furnace. Below 80 °C "degreasing effect becomes poor even if the
  processing is performed for a long time"; above 160 °C the foil softens; beyond 100 h nothing
  more is gained. Preferred: 1xxx alloys 80 to 120 °C for 1 to 50 h, 3xxx 80 to 130 °C. Examples:
  15 µm 1085 and 3003, "H18", oil end point "300 °C or less". Contact angle of N-methylpyrrolidone
  on 1085: 47° untreated; 45° after 80 °C × 24 h; 43° after 100 °C × 30 h; 35° after 120 °C ×
  30 h; 32° after 160 °C × 1 h; 0° after 200 °C × 1 h. Tensile strength: 181 MPa untreated, then
  183, 180, 175, 160 and 137 MPa in the same order, 64 MPa after 300 °C × 1 h [JA-11 FT: claims, description,
  both tables]. The patent calls 160 MPa "within an allowable range"; it is 12 % below the
  untreated foil `[computed]`. It does not say how long the gain lasts.
- A later patent's judgement of it: "low-temperature baking was an early way to raise the wetting
  of battery foil ... far below the distillation point of the oil at normal pressure, so it can
  only improve the oil on the surface and cannot raise the wetting fundamentally". Also there:
  "at slitting, baking and corona steps are added to remove part of the oil"; rolling oils distil
  above 200 °C; above 130 °C the foil recovers, "so after rolling the normal anneal for oil
  removal cannot be used" [GP-D6, read here as the application's text, EX]. The repository's line
  on a vacuum hold at 100 °C is from this patent.
- A second early route: 100 to 200 °C for 5 to 15 min, the web run through a furnace [JA-16 AB].
- A combined recipe: coil kept at 60 to 80 °C, lamps of 300 to 400 °C on the foil at the slitter
  at 300 m/min, corona repeated, vacuum packing within 8 h; 34 to 35 mN/m off the slitter; final
  pass rolls of Ra 0.07 to 0.09 µm [JA-12 FT; no separate size for each measure].
- None of these is an anneal at or above the oil's end point, so the patent's rule does not reach
  them `[derived]`. The 80 to 160 °C window overlaps the softening figures the tool already holds
  for the coil (80 to 90 °C held over time [PT-T1, PT-T2]; 100 to 130 °C recovery in GP-D6): the
  criteria differ, as the earlier note says of the vacuum hold.

### 1.3 Recommendation

1. **Soft tempers** (O, soft, dead soft, annealed): the full part, unchanged.
2. **Partly annealed tempers** (H2 followed by a digit, with or without a third digit; "partly
   annealed", "partially annealed"): a short form of the same part.
   - Keep: the anneal temperature beside the oil's end of distillation; the sticking figures and
     the causes; the caveat line.
   - Add: the published partial-anneal cycles, the 10 to 15 h against 25 to 120 h statement, the
     fin stock standard's classes, the older patent's statement, and the published ways round.
   - Leave out: the time range and the judgement of the entered time. Reason: the rule's two
     constants were found on foil annealed soft, 40 to 120 °C above the oil's end point; a partial
     anneal sits near the end point and its time is set by the strength. A range worked out for
     it would read short by an unknown amount and would be taken for a recipe. A "for comparison"
     line with the soft-foil time was considered and is not recommended for the same reason.
   - Word the temperature line without "the patent asks": for a partial anneal three sources say
     the same about temperature [GP-D2, PQF-WO99, JA-5] and the patent is only one of them.
3. **Not shown**: H1x, H3x, H4x, "hard", "F", battery collector foil. For H3x and H4x the thermal
   step is not an oil-removal anneal (1.2 a). "Semi-hard", "half-hard" and the like are not
   recognised: they can mean H14 (rolled to temper) or H24 (annealed back) [vendors give "O, or
   H14 to H24" for dairy lidding, PQF-DAIRYV].
4. **No temper entered**: full form if the catalogue lists soft tempers only (as now); short form
   if every listed temper is O or H2x (wrinkle-wall and smooth-wall container foil, HVAC fin
   stock), since the short form is true of each; otherwise not shown, with one line among the
   questions saying why (words below).
5. **Anneals between passes**: nothing computed. One sentence in the part's limitations.
6. **Battery collector foil**: keep it out of the anneal part, also when "O" is typed (the
   catalogue holds O for this product as a vendor error). Add to "Surface for coating" the two
   lines of 1.2 (f), with the patent's own softening figures and the later patent's judgement,
   and a basis line that the 80 to 160 °C window is not the tool's coil temperature limit.

### 1.4 Exact words

The title stays "After the mill: final anneal".

Why it is shown (`annealed_sentence`):

| Case | Words |
|---|---|
| soft temper entered | Shown because the temper entered is {temper}: the coil is annealed soft after the last pass. |
| catalogue, soft only | Shown because the catalogue lists this product in the soft temper only. |
| H2x entered | Shown in short form because the temper entered is {temper}. An H2 temper is rolled harder than wanted and then annealed part of the way back, so this coil too is annealed after the last pass. |
| catalogue, all O or H2x, O among them | Shown in short form because every temper the catalogue lists for this product ({list}) is annealed after the last pass. Enter the temper O to see the time range of the rule as well. |
| catalogue, H2x only | Shown in short form because every temper the catalogue lists for this product ({list}) is annealed after the last pass. |

The line that replaces the time range in the short form:

> The time rule is not worked out for a partly annealed temper. It was published for foil
> annealed soft, with anneals 40 to 120 °C above the temperature at which the oil has fully
> distilled. The time of a partial anneal is set by the strength wanted.

The temperature line in the short form:

> Your anneal at {a} is below the {b} at which your oil has fully distilled. Published practice
> drives the oil out at or above that temperature.

> Your anneal at {a} is at or above the {b} at which your oil has fully distilled, where
> published practice drives the oil out. *(more than 100 °C above:)* It is more than 100 °C above
> it, which one patent on soft foil advises against.

Facts added in the short form (each with "read" and sources as the others have):

- "Published partial anneals: 240 to 270 °C for fin stock of 0.10 to 0.13 mm; 245 to 255 °C for
  under 10 hours with the furnace at most 10 °C hotter than the metal; 200 to 300 °C for up to 15
  hours." (patents, from excerpts) [HX-S22, JA-4]
- "A partial anneal is rarely long enough for the oil: one patent on 8011 container foil puts the
  time the strength needs at 10 to 15 hours and the time the oil needs at 25 to 120 hours or
  more." (a patent, from an excerpt) [JA-5]
- "The fin stock standard expects less of partly annealed foil: water-brush class A or B for
  temper O, A to F for H22, H24 and H26." (a standard, from a text copy) [PQS-YS951]
- "A 1971 patent: the temperature that drove the oil out of a coil was one that fully annealed
  the foil; it used a furnace under partial vacuum to get clean foil with less than a full
  anneal." (a patent, read in full) [JA-3]
- "Other published ways: washing the strip before the anneal; a hold at 180 to 220 °C for 8 to 16
  hours before the property temperature." (a trade article; a patent, from an excerpt)
  [JA-9, WE-CN197]

One fact the full form should gain too, because it is the evidence that a short anneal sticks
more (already in the table the tool quotes): "At 215 °C the same foil stuck at 0.70 g/mm after 2
hours and 0.85 after 6, and wetted poorly." [SS-S74]

Limitation line, both forms:

> An anneal between passes is not looked at: the rule and the figures here are for the last
> anneal of the finished coil.

Where it is not shown. The result carries nothing (a part that does not apply is not in the
result). The words below are for the page's question step, where the three anneal questions are
hidden, and for the register:

| Case | Words |
|---|---|
| label of the rule (`SHOW_RULES['annealed']`) | only for a product annealed after the last pass (temper O, or an H2 temper such as H22 or H24) |
| several tempers, none entered | The questions on the final anneal are not asked yet: this product is sold with and without an anneal after the last pass ({list}). Enter the temper. |
| H1x, hard | Not asked: {temper} foil is rolled to its strength and not annealed after the last pass. |
| H3x | Not asked: an H3 temper is stabilised at a low temperature, not annealed; the part is for anneals that drive the oil out. |
| H4x | Not asked: an H4 temper gets its heat when the lacquer is cured, not in a coil anneal. |
| battery collector foil | Not asked: battery collector foil is delivered hard. What is published on warming the coil or the foil to raise the wetting value is under "Surface for coating". |
| words not recognised ("semi-hard") | Not asked: the tool cannot tell from "{temper}" whether the coil is annealed after the last pass. Write the temper as O, H14, H24 and so on. |

Register row L-SET-23, proposed text of the first cell: "Which products count as annealed: full
form when the temper entered is O, soft or annealed, or, without an entered temper, the catalogue
lists soft tempers only; short form (no time range) when the temper entered is an H2 temper or
'partly annealed', or every temper the catalogue lists is O or H2x. Battery collector foil never
counts. H1, H3 and H4 tempers and words such as 'semi-hard' do not count."

For "Surface for coating" (battery collector foil), two more lines under "What is published to
move it":

- "A hold of the coil at 80 to 160 °C for 1 hour or more after rolling: on 15 µm 1085 foil the
  contact angle of the coating solvent went from 47° to 43° (100 °C, 30 hours), 35° (120 °C, 30
  hours) and 32° (160 °C, 1 hour), with the strength at 180, 175 and 160 MPa against 181. A later
  patent calls this an early method that improves the wetting but cannot cure it." (a patent, read
  in full; the judgement from another patent's text) [JA-11, GP-D6]
- "Lamps of 300 to 400 °C on the foil at the slitter at 300 m/min, with the coil kept at 60 to
  80 °C before and corona repeated: 34 to 35 mN/m off the slitter. No size is given for each step
  alone." (a patent, read in full) [JA-12]

Basis line to go with them: "The 80 to 160 °C of the coil hold is one patent's window; its own
table shows the strength falling as the hold gets hotter. It is not the coil temperature limit
of this check."

### 1.5 How sure

- H2x is annealed after the last pass, H1x is not, H3x is stabilised: **high** (two standards'
  texts, in excerpt).
- The oil concern applies to a partial anneal: **high** (a standard, three patents, one journal
  paper; all but one from excerpts).
- The time rule is published for soft foil only: **high** for the examples and the background;
  the claims themselves name no temper, so "only" rests on the examples.
- The short form as designed: **medium**. It is the reading of the evidence that asks least of
  one patent. Showing the full form for H2x would be defensible on the mechanism and is not
  recommended.
- Battery foil lines: **medium**; one patent read in full, one judgement from a second.

---

## Judgement 2. One work-roll roughness for all passes

### 2.1 What the code does now

One "Work-roll roughness Rq" (`tribology.surface_finish.roll_roughness_rq_m`, step "Your mill",
group "Rolling oil", help "Measured on the roll."). The friction and film checks read it for
every pass (L-SET-05: every pass uses the case's mill). "Surface for coating" takes the foil as
rough as that roll and sets it beside Ra 0.15 to 2.0 µm [P4-US974]; "After the mill: final anneal"
uses the strip roughness entered, else that roll. The limitation printed: "One roughness is
entered for the mill; whether it is that of the final pass's rolls is yours to say."

What the two cited catalogue sources say: PK-S27 (Le and Sutcliffe, Wear 244:71) is the
measurement behind "about equal after one pass"; PK-S3 (Can et al.) carries a foil schedule and
is cited beside it in the catalogue for the same sentence, but no roughness statement of PK-S3
was found in the repository's notes on it [not verified that PK-S3 states it]. BF-S9 is a
producer's patent: foil Ra 0.07 to 0.22 µm on both sides, difference between the sides at most
0.03 µm.

### 2.2 Evidence

**(a) Work-roll roughness by pass** (Ra, µm; ground rolls, aluminium foil).

| Source | Roughing | Intermediate | Finishing or last pass | Product |
|---|---|---|---|---|
| RG1 FT (overview article) | 0.25–0.30 | 0.16–0.25 | 0.03–0.05 | read as packaging foil |
| RG2 VP | 0.3 | 0.12 | 0.12 (doubled 2 × 28 → 2 × 15 µm) | battery foil procedure |
| RG5 EX | 0.22–0.32 (pass 1) | 0.11–0.18 (passes 2–4) | 0.037–0.078 (passes 5–6) | 3xxx foil to 8–10 µm |
| RG6 = BF-S13 EX, re-read here | 0.25 (0.23 with a 120 grit wheel) | 0.10 (220 grit) | 0.07 (320 grit) | battery foil 12 µm |
| BF-S11, BF-S12, BF-S13, BF-S16 EX | 0.15–0.28 | 0.09–0.17 | 0.07–0.135 | battery foil |
| PQF-CN1129 EX | 0.20 (passes 1–3) | 0.15 (pass 4) | 0.10 (pass 5) | battery foil 13 µm |
| BF-S34 EX | | 0.12–0.14 | 0.07–0.09 | 8021 foil |
| GP-D7 EX | | | 0.04–0.05 | battery foil |
| JA-12 FT | "the roughness of roughing, intermediate and finishing rolls is stepped down" | | 0.07–0.09, ground in the reverse direction | battery foil |
| JA-6 EX | cold mill 0.4–0.5, then 0.35–0.4 | | 0.2–0.25 above 0.07 mm final gauge; 0.18–0.2 below | container foil |
| JA-15 EX (1985) | | about 3.5 µin "commonly" on the pass before doubling: 0.089 µm `[computed]` | 1.4–1.6 µin on the doubling mill: 0.036–0.041 µm `[computed]` | thin packaging foil |
| RG49 EX here | | | 0.04 or less (0.03 preferred), reduction at least 35 % | foil for electronics |
| JA-25 EX | | | target 0.08–0.10 at one foil plant's last pass | foil, product not stated in the part seen |
| PK-S16 FT | | | "5–7 Ra" and "14–16 Ra" on two foil mills, unit not shown; if micro-inches, 0.13–0.18 and 0.36–0.41 µm `[computed]` | 6.5 µm foil |
| PQF (lidding) | 0.3 | | 0.15; raising 0.10 to 0.15 improved heat-seal adhesion | lidding foil |

- Roughing to finishing within one source: 5 to 10 (RG1), 2.8 to 8.6 (RG5), 3.6 (RG6), 2.0
  (PQF-CN1129), 2.2 to 2.5 between the last two passes alone (JA-15) `[computed]`. So "about 2 to
  10 times".
- "Gray rolls typically are utilized only prior to pack rolling and polished rolls are utilized
  in the pack rolling step" because "gray rolls run faster" and "the rolled product tends to
  assume the surface finish of the work roll" [JA-15 EX]. Too smooth a roll costs speed [RG1 FT,
  RG17 VP].
- Mill builders sell foil lines as roughing, intermediate and finishing mills, and "universal"
  single mills for 0.7 or 0.8 mm down to 6 µm [JA-26 VP]. **No source was found that says what a
  single-stand mill does between passes**: change the rolls by pass group, or run one compromise
  roll. The published figures above are all by pass or by mill.

**(b) How close the foil is to the roll, and in which direction.**

- 1200 alloy, 0.4 mm, two passes of about 50 %, industrial mill, freshly ground rolls: both sides
  "have nearly conformed to the roll surface after the first pass, so that the difference between
  the two sides is then negligible. In the second pass, the surface roughness is slightly further
  reduced." Rolling speed (106 to 608 m/min in the figure captions) had no effect beyond the
  scatter [PK-S27; the journal's preview EX, and the conference draft read in full here, in which
  the roughness values are left as "?"]. The roughness is r.m.s.; no ratio is printed.
- With a mirror roll the foil can read **below** the roll: roll Ra at most 0.04 µm gives foil Ra
  at most 0.01 µm, but the roll is measured along a line and the foil over a small area [RG49, EX
  here]. Not a transfer ratio.
- Steel pilot mill: conformity to the roll rises with reduction [JA-20 EX, steel].
- Direction. "Conventional aluminum foil ... a striped pattern is formed in the direction
  parallel to the rolling direction. Therefore, the arithmetic mean roughness Ra in the direction
  parallel to the rolling direction is extremely small relative to [that] at a right angle ... it
  is common to measure the value ... at a right angle to the rolling direction" [P4-US974, the
  European family member's description read here, EX]. Its Table 1, across (A) and along (B):
  0.24 and 0.06; 0.30 and 0.11 µm for the two foils that failed the peel test (1.93 and 1.98
  N/25 mm). Along over across: 0.25 and 0.37 `[computed]`. Their **across** values are inside the
  window of 0.15 to 2.0 µm; they fail on the **along** value alone.
- The same in two more sources, without numbers that came through: Ra and Rq "are significantly
  lower in the rolling direction than in any other direction" [JA-23 AB]; on 37 µm 8079 foil "a
  big difference" between parallel and perpendicular on the bright side, "not so noticeable on
  the matt side" [JA-24 VP; the table is an image].
- A roll's roughness is taken across its grinding lines, that is along the roll axis: this is
  the usual practice and matches the foil's across direction, but no source stating it for rolls
  was opened [not verified]. The repository holds that the lay of a ground roll is
  circumferential and transfers as a lengthwise lay [BT-S9].

**(c) The matt face of doubled foil.**

| Bright | Matt | Foil | Source |
|---|---|---|---|
| Ra 0.13 µm | 0.35 µm | 7 µm 1N30, along the length | GP-D2 EX |
| Ra 0.237–0.254 µm | 0.450–0.580 µm | 8xxx, 2 × 18 and 2 × 10.5 µm, area average | P3-US0488, the European family member's Table 4 read here, EX |
| Ra 0.24 µm | 0.61–0.62 µm | 8006, 13 µm | same, Table 6 |
| Sa 0.18–0.25 µm | 0.23–0.53 µm | 8079 and 8011, 6.3 and 9 µm, five foils | JA-17 EX |
| Ra 0.045, 0.052 µm | 0.242, 0.299 µm | 12 µm, probe microscope over about 50 µm | PK-S16 FT, Table 9.3 read here |
| Ra at most 0.40 (0.24 typical) | 0.35–0.75 (0.40 typical) | a seller's sheet, 15 and 16 µm | JA-22 VP |

- The matt face is 1.1 to 6 times the bright face `[computed]`, and is not set by the roll: "the
  matte surface had a far more prominent effect than the roll surface Ra ... roll grind has a
  secondary influence" [PK-S16 FT]; it grows with strain and grain size [OD-SCHE04, held].
- Mean of both faces over the bright face: 1.85 (GP-D2), 1.4 to 1.8 (P3-US0488), 1.06 to 1.55
  (JA-17, five foils), 3.2 to 3.4 (PK-S16) `[computed]`.

**(d) Rq against Ra.**

- For a Gaussian height distribution Rq = √(π/2) Ra ≈ 1.25 Ra [JA-18 EX, open access; JA-19 EX: a
  national laboratory takes "25 % larger ... based on the ratio of Rq/Ra for a Gaussian random
  surface"]. A sine wave gives 1.11 [JA-21 VP].
- By process, a metrology maker's table: surface grinding 1.22 to 1.27, plunge grinding 1.26 to
  1.28, "for most processes 1.25" [JA-21 VP].
- On foil: 1.29 and 1.20 on the bright face, 1.28 and 1.25 on the matt face [computed from
  PK-S16 Table 9.3].
- So "Rq is never the smaller" in the app is right, and "about a quarter larger for ground
  surfaces" can be said beside it.

**(e) Battery collector foil.**

- Rolled single for two bright faces: "the aluminium strip is cold-rolled in a single layer to
  its final thickness ... not doubled ... similar texture on both sides, in particular comparable
  roughness, which has a positive effect on the uniform coatability"; and less oil, since doubling
  needs oil between the sheets [BF-S9; the US family member read here, EX]. Foil Ra 0.07 to
  0.22 µm on both sides, sides within 0.03 µm, by ISO 4287 with a stylus instrument [BF-S9].
- The Chinese standard covers both: bare foil is "a general term for single-sided [bright] foils
  and double-sided [bright] foils" [BF-S2, a passage of the draft translation seen here, AB; the
  page itself did not open]. The repository: single rolling feasible for 9 to 20 µm, pack rolling
  covers 5 to 20 µm [BF-S18]; one patent says "doubled rolling" on the finishing mill for a foil
  it calls two-side-bright [BF-S13, seen again here].
- Measured foil: Ra 0.094 µm on 13 µm 1070-H18 [BF-S51]. Finishing rolls: 0.04 to 0.135 µm
  (table above). The standard GB/T 33143 was not found to set a roughness [not verified: only
  passages seen].
- A general remark from a consultancy, on foil and not on battery foil: "a small surface
  roughness value of the order of a tenth of a micron is usually preferable" [JA-26b VP].

**(f) Roll wear through a campaign.**

- Aluminium, held already: uncoated work rolls changed every 300 km of strip because "roughness
  falls fast and the roll loses grip" (can stock) [GP-R2 EX]; a polished steel roll loses 30 % of
  the reachable speed in 8 to 12 h, a chromed one 10 % in 36 h [PK-S16 FT]; wear moves foil-mill
  speed through a campaign [RG17 VP].
- Aluminium foil, new here: "short wavelength components are most rapidly reduced in amplitude as
  the roll wears", and foil from worn rolls shows less of them [PK-S27, conference draft]. One
  direct comparison: 6.3 µm 8079 foil from newly ground and from worn work rolls, five
  measurements a face: bright Sa 0.249 against 0.248 µm, matt 0.525 against 0.510 µm; "the wear
  of work rollers have no influence on the surface parameters", but "a more worn work roller
  creates less clear rolling lines" [JA-17 EX]. Worn rolls gave repeated breaks in a doubled pass
  [P3-US0488].
- Steel: "the roughness of a freshly ground roll decreases rapidly in the start of the roll-life,
  after that it remains constant" [JA-20 EX]; in cold rolling "wear" means mainly loss of
  roughness [RG50 AB]; textured rolls lost 33 to 53 % of their roughness in a campaign [JA-20b EX,
  a review citing one study]. Not ground foil rolls.
- So the ground value is the roll's roughest state. By how much it overstates late in a campaign
  is not published for aluminium foil; the one foil comparison found no change in the height
  parameter. `[derived]`

**(g) Which roughness the anneal rule means.** The foil's: the mean of both faces, along the
length [GP-D2 EX]. For single-rolled foil both faces come from the last pass's rolls. For doubled
foil the mean is 1.1 to 3.4 times the bright face (c). A roll roughness is an across-direction
figure and an Rq; the patent's is an along-direction Ra. The three mismatches do not point the
same way: Rq for Ra and across for along make the entered figure too high (times read short); a
doubled last pass makes it too low (times read long). `[derived]` The rule's window spans a factor
of 36 in time, so a roughness wrong by 2 to 3 still places most coils, but not one near an end.

### 2.3 Recommendation

1. **(b) now, (c) later.** Add an optional "Work-roll roughness Rq in the last pass", stored with
   the other after-mill answers (for example `setup_check.after_mill.last_pass_roll_roughness_rq_m`),
   asked where either after-mill part applies, never filled from a starting point. It is read by
   the coating line and by the anneal rule only. When per-pass rolls are built (the open issue on
   rolls and sprays per pass), this value becomes the last pass's roll and the question goes.
   - Not (a): the existing question feeds friction and the oil film for the pass under study, in
     both "Check a set-up" and "Find causes". Rewording it to mean the last pass would make every
     earlier pass run on a finishing roll, 2 to 10 times too smooth by the published figures.
   - Not (c) alone: the lead product's coating line is where the factor of 2 to 10 lands today,
     and the fix is one optional number.
2. **Fallback**: with no last-pass value, use the mill's one roughness as now and say so in the
   sentence itself, not only in the limitations.
3. **The anneal rule**: strip roughness entered; else the last pass's roll; else the mill's roll.
   When the last pass is doubled (`material.final_pass_doubled`, or the catalogue's entry) and the
   figure comes from a roll, keep the range and add the sentence that it stands for the bright
   faces and reads long. Not computing at all was considered; it would empty the part for most
   soft products, which are doubled, and the window is wide.
4. **Reference line**: allowed and recommended. Published finishing rolls and published foil,
   shown beside the entered value. If a mill value used as fallback is above the published
   finishing band, a hint that it may be an earlier pass's roll. No published value is ever used
   in place of an entered one.
5. **Wording corrections whatever is built**: say "across the rolling direction" in the foil
   sentence; replace the direction caveat with the patent's own two foils; say what Rq is against
   Ra in size; add the wear sentence.

### 2.4 Exact words

New question:

- Wording: **Work-roll roughness Rq in the last pass**
- Help: "Measured on the rolls that roll the final gauge. Used only for the foil's surface under
  'Surface for coating' and 'After the mill: final anneal'; friction and the oil film use the
  roughness under 'Rolling oil'. 'Don't know': that roughness is used here too, and the result
  says so."
- Unit µm, as the other roughness questions.

Existing question "Work-roll roughness Rq", new help: "Measured on the roll, for the pass you are
looking at. The tool has one value for all passes."

The roughness sentence under "Surface for coating":

| Case | Words |
|---|---|
| last-pass value entered | Roughness: the work roll of the last pass has Rq {v}. Across the rolling direction foil comes out about as rough as its last roll, so about {v} too: {below / inside / above} the window one patent claims for coating, Ra 0.15 to 2.0 µm. |
| fallback | Roughness: no roughness was entered for the rolls of the last pass, so the one entered for the mill is used, Rq {v}. Across the rolling direction foil comes out about as rough as its last roll: about {v} if the last pass runs on these rolls, {below / inside / above} the window one patent claims for coating, Ra 0.15 to 2.0 µm. |
| nothing entered | Enter "Work-roll roughness Rq in the last pass" to see the foil roughness it implies beside the published window for coating. A typical value is not used here. |

Notes under it (in this order; the fourth only in the fallback case, the sixth only for a doubled
last pass):

1. "You enter Rq and the window is in Ra. Rq is never the smaller of the two; for ground surfaces
   it is usually about a quarter larger. So the foil's Ra lies at or below the figure here."
2. "The patent asks for the window both across and along the rolling direction. Rolled foil is
   smoother along the rolling direction than across it: two of the patent's own foils had Ra 0.24
   and 0.30 µm across but 0.06 and 0.11 µm along, and missed its peel strength of 2.0 N per 25 mm
   (1.93 and 1.98). A roll roughness speaks for the across direction only."
3. "A patent's claim is not a requirement on your foil. The patent roughens the foil separately:
   published finishing rolls for battery foil have Ra 0.04 to 0.135 µm, below its window. One
   producer's patent gives its foil Ra 0.07 to 0.22 µm on both sides."
4. "Published roll sets get smoother pass by pass: roughing 0.15 to 0.32 µm, intermediate 0.09 to
   0.25 µm, finishing 0.03 to 0.135 µm Ra. If the value you entered is a roughing or intermediate
   roll's, the foil is smoother than the figure here."
5. "A roll gets smoother as it runs, so the ground value is its roughest. No figure is published
   for aluminium foil rolls; one comparison on 6.3 µm foil found the same foil roughness from new
   and from worn rolls."
6. "This is the bright face, the one the roll touches. The matt face of a doubled foil is rougher
   and is not set by the roll: published pairs, bright and matt, are 0.13 and 0.35 µm, and 0.24
   and 0.45 to 0.62 µm."

Reference line: "For reference, published for battery collector foil: finishing rolls Ra 0.04 to
0.135 µm; foil Ra 0.07 to 0.22 µm on both sides (one producer), 0.094 µm measured on 13 µm 1070
foil."

Hint, fallback case only, when the entered Rq is above 0.17 µm (0.135 µm × 1.25 `[computed]`):
"Your value is above the published finishing rolls for battery foil. It may be the roll of an
earlier pass."

Limitation line, replacing "One roughness is entered for the mill; whether it is that of the
final pass's rolls is yours to say.":

> The foil takes its roughness from the rolls of the last pass. Without a value for them the
> mill's one roughness stands in; published roll sets differ between the first and the last pass
> by a factor of about 2 to 10.

"After the mill: final anneal", the roughness in the range sentence:

| From | Words inside "For a coil {w} m wide and ..." |
|---|---|
| strip roughness | the strip roughness you entered ({v}) |
| last-pass roll | the roughness of the last pass's work roll ({v}; foil comes out about as rough) |
| mill roll | the work-roll roughness entered for the mill ({v}; no value was entered for the last pass's rolls) |

Added after it when the last pass is doubled and the figure is a roll's:

> The last pass is rolled doubled, so the roll sets the bright faces only. The matt faces are
> rougher (published: 0.35 against 0.13 µm in the patent's own 7 µm foil), the mean of both faces
> is higher than the roll's figure, and the times here read long. Enter "Strip roughness Rq" as
> the mean of the bright and the matt face to see the range for your foil.

Second line of the basis, replacing the present one:

> The patent's Ra is the mean of both faces, measured along the length of the foil. Used here, in
> this order: the strip roughness you entered; the roughness of the last pass's work roll; the
> one work-roll roughness of the mill. All are Rq, read as Ra. Rq is never the smaller, and foil
> is smoother along its length than across it, where rolls are usually measured: both make the
> times here read short rather than long.

`ANNEAL_MISSING`: 'Enter "Strip roughness Rq" or "Work-roll roughness Rq in the last pass" to see
the time range of the rule for your coil. A typical value is not used here.'

### 2.5 How sure

- Rolls differ by pass by about 2 to 10 times: **high** that they differ (some fifteen sources,
  most of them patents read as excerpts); the band itself is as wide as the sources.
- The foil's bright face follows the last roll: **high** in words, **no number**. No transfer
  ratio for aluminium foil was found.
- Along against across: **medium**. One patent's table and text, two abstracts. The factor 0.25
  to 0.37 is two foils.
- (b) against (c): **medium**, a design choice. If per-pass rolls are close to being built, (b)
  is a short-lived question; the wording corrections of 2.3 item 5 stand either way.
- Roll wear: **low**. Words for aluminium, numbers for steel, and one foil comparison that found
  no change.

---

## What the app should change (short list)

Judgement 1:

1. `after_mill.annealed`: return a third and fourth origin for partial tempers
   (entered `H2\d\d?`, "partly annealed", "partially annealed"; catalogue with every temper O or
   H2x). Keep `None` for battery products, H1x, H3x, H4x and unrecognised words.
2. `anneal_section`: for the partial origins build the short form: no `time_range`, no `time`
   judgement; the replacement line; the temperature sentence in its second wording; the extra
   facts; sources HX-S22, PQS-YS951, PQF-WO99, WE-CN197 and the new ones.
3. `annealed_sentence`: the five wordings of 1.4. `SHOW_RULES['annealed']`: the new label.
   `show_rule_data`: pass the partial pattern and the three catalogue products to the page.
4. Optional line among the questions when they are hidden (1.4, second table).
5. Limitation line on anneals between passes, both forms.
6. `MOVERS` of "Surface for coating": the two lines of 1.4, with a basis line. Sources JA-11,
   JA-12, GP-D6.
7. Register: L-SET-23 reworded; L-SET-22 "no second source gives the rule" kept, with "two
   sources support its direction (wider coils need longer; at or above the oil's end point)"
   added; L-SET-20 gains the two movers.
8. Tests: `test_annealed` expects `None` for H22 today and must change; add the three catalogue
   products; add the short form's shape.

Judgement 2:

9. New optional answer "Work-roll roughness Rq in the last pass" under `setup_check.after_mill`,
   validated like the other roughness inputs, shown under both show rules, never preset.
10. `_roughness` (coating): last-pass value, else mill value; the three sentences; notes 1 to 6;
    the reference line; the hint. Status values to tell the cases apart (for example
    `LAST_PASS_ROLL`, `MILL_ROLL`, `NOT_ENTERED`).
11. `_range` (anneal): order strip, last-pass roll, mill roll; `roughness_from` gains a value;
    the doubled sentence when `material.final_pass_doubled` is true or the catalogue says doubled.
12. `ANNEAL_BASIS` second line, `ANNEAL_MISSING`, `ROUGHNESS_MISSING`, `COATING_LIMITATIONS`
    second line, the help of the existing roughness question: new words (2.4).
13. `COATING_BASIS` third line: say that the two failing foils were inside the window across the
    rolling direction (0.24 and 0.30 µm).
14. Register: L-SET-21 reworded (last-pass value, fallback, direction, doubled face, wear).

Corrections to the repository's own documents found on the way (not made here):

- OD-ZHJ08 is cited as "Zhang Jun (2008)"; the authors are Sun Jianlin, Sun Yanwei, Ma Yanli,
  Wang Lu and Zhang Jun, J. Univ. Sci. Technol. Beijing 30(2), 137–140.
- The account of GP-D2 can add: Ra is measured along the length of the foil; Example 1's faces are
  0.35 µm (doubled face) and 0.13 µm (bright face); the background says the final anneal softens
  the foil; Example 2 is 1.0 m wide and Example 3 is 0.8 m wide.
- GP-D3 and SS-S74 are the same patent (US 4,325,753), now read in full.
- RG6 and BF-S13 are the same patent (CN111438187A).

---

## Sources

Existing ids, with what was read here:

| Id | What | URL | Read here | Supports |
|---|---|---|---|---|
| GP-D2 | JP H06-108209 A (1994), aluminium foil of good surface cleanliness and its production | https://patents.google.com/patent/JPH06108209A/en ; .../ja | EX: abstract in full; description and claims of the translation and of the Japanese text through page summaries; tables not delivered | the rule, its scope, Ra along the length, 0.35 and 0.13 µm |
| SS-S74 = GP-D3 | US 4,325,753 (1982), degrease annealing of thin strip and foil | https://patents.google.com/patent/US4325753A/en | FT | practice 250–300 °C, 30–60 h; the whole sticking table; 150 °C with ozone for foil not to be softened |
| P4-US974 | US 9,742,009; family member EP 2 822 068 B1 | https://data.epo.org/publication-server/rest/v1.2/patents/EP2822068NWB1/document.html | EX: abstract, the passage on direction, the roughening process, Table 1 | window in both directions; across and along values of the failing foils |
| PK-S27 | Le, Sutcliffe (2000) Wear 244:71–78; conference draft "Surface finish of cold rolled aluminium foils" (1999) | https://www.sciencedirect.com/science/article/abs/pii/S0043164800004415 ; https://docest.com/doc/651515/surface-finish-of-cold-rolled-aluminium-foils | EX (preview); the draft FT, its numbers left blank | conforms after one pass; worn rolls lose short wavelengths |
| PK-S16 | Mansell (2007), doctoral thesis, part 2 | https://opus.lib.uts.edu.au/bitstream/10453/44028/13/02Whole%20part%202.pdf | EX: section 9.1.1 and Table 9.3 | bright and matt Ra and Rq; roll finish secondary to the matt face |
| P3-US0488 | US 2004/0088840 A1; family member EP 1 365 868 B1 | https://data.epo.org/publication-server/rest/v1.2/patents/EP1365868NWB1/document.html | EX: Trials 1 and 2, Tables 4 to 6 | bright and matt Ra of doubled foil |
| BF-S9 | producer's battery foil patent; family member US 12,046,758 B2 | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12046758 | EX: claims, passages on single-layer rolling and roughness | single rolling, Ra 0.07–0.22 µm both sides |
| BF-S2 | GB/T 33143 draft English translation | http://www.cnsmq.com/uploadfile/2025/0227/20250227042900196.pdf | AB: scope and Table 1 passages through a search tool; the page returned an error when opened | one-side and two-side bright foil |
| RG6 = BF-S13 | CN111438187A | https://patents.google.com/patent/CN111438187A/zh | EX: abstract, claims, examples 1 and 2 | 0.25 / 0.10 / 0.07 µm by pass |
| RG49 | US 10,166,580 | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10166580 | EX: claim and the passage on the final roll | roll 0.04 µm, foil 0.01 µm, different measures |
| HX-S22 | fin stock patent family; EP 1 297 194 B1 read here | https://data.epo.org/publication-server/rest/v1.2/patents/EP1297194NWB1/document.html | EX: claims, the passages on the partial anneal, one table | partial anneal 240–270 °C; 245–255 °C under 10 h |
| PQS-YS951 | YS/T 95.1-2015, fin stock | https://www.duodown.com/biaozhun/2642187.html | EX: scope, Table 1, clauses 3.4 and 3.5 with Table 4, through a text copy | water-brush classes by temper; Ra at most 0.40 µm |
| PQF-WO99 | WO 99/42628 A1 | https://patents.google.com/patent/WO1999042628A1/en | EX: the passages on the final anneal | above the oil's boiling point; wider coils need longer; 290 °C, 18–24 h at 30 cm |
| WE-CN197 | CN110195197B | https://patents.google.com/patent/CN110195197B/en | EX: claims, description, example 1 | staged oil removal before the property temperature |
| OD-ZHJ08 | Sun, Sun, Ma, Wang, Zhang (2008) J. Univ. Sci. Technol. Beijing 30(2):137–140 | http://www.hezhiquan.com/docs/view/82b203170af34aba84dc1e98714dc76c.html | EX: introduction, results and conclusions through a text copy; figures not seen | oil removal harder than softening; 220–240 °C; evaporation then oxidation |
| GP-D6 | CN114798771B; the application's text | https://www.xjishu.com/zhuanli/23/202210377191.html | EX: background, steps, both examples | baking and corona at the slitter; low-temperature baking "an early way" |

New sources:

| Id | What | URL | Read | Supports |
|---|---|---|---|---|
| JA-1 | EN 515:2017, wrought aluminium temper designations (a national body's preview) | https://preview.sist.si/sist-preview/30410/3f4c2fd1d1e24d9daa4bafd715efaf82/SIST-EN-515-2017.pdf | EX: clauses 5.2, 5.3, 7.1 | definitions of O, H1x, H2x, H3x, H4x |
| JA-2 | "Aluminum alloy nomenclature and temper designations", ASM Handbook vol. 2A (2018), revised by the Aluminum Association (sample pages) | https://www.normsplash.com/Samples/ASM/142338749/ASM-Handbook-Volume-2A-2018-en.pdf | EX: basic tempers and H subdivisions | the American definitions (restating ANSI H35.1) |
| JA-3 | US 3,615,907 (1971), annealing and cleaning coiled metal foil | https://www.freepatentsonline.com/3615907.html | FT | clean foil with less than a full anneal "could not be produced"; vacuum furnace |
| JA-4 | EP 2 267 171 B1, annealing of cold rolled aluminium strip | https://data.epo.org/publication-server/rest/v1.2/publication-dates/20150128/patents/EP2267171NWB1/document.html | EX: background paragraphs 2 to 5 | partial anneal 200–300 °C up to 15 h; recrystallisation times |
| JA-5 | CN application 201710192599, 8011 stock and foil for coated wrinkle-free container foil | https://www.xjishu.com/zhuanli/24/201710192599.html | EX: long passage through a search tool (background, steps, experiments, the sections on oil, slitting and the final anneal) | 10–15 h against 25–120 h; end point 255 °C; width; winding tension and brush class |
| JA-6 | CN application 202311730057, clean-surface foil for containers | https://www.xjishu.com/zhuanli/24/202311730057.html | EX: summary of the invention through a search tool | anneal time by width class; roll roughness by step; wash before the anneal |
| JA-7 | CN application 202011056876, staged oil-removal anneal for 8011 tape foil | https://www.xjishu.com/zhuanli/24/202011056876.html | EX: through a search tool | staged cycle; "oil defects are harder to remove than properties are to improve" |
| JA-8 | CN101429634B, anneal of cast-rolled fin foil | https://exa.ai/library/legal/patent/7ktgzl6kc2b | AB | a three-step fin cycle against oil spots |
| JA-9 | Trade article, anneal of 8011 air-conditioner foil | https://www.smm.cn/mkds/71041 | VP: read as delivered | half-hard at 290 °C, 25 h; washed before the anneal, so no oil stage |
| JA-10 | Trade page, oil sticking on air-conditioner foil (unsigned) | http://www.lzkongtiao.com/html/cjwt_1257_828.html | VP | lower anneal temperature and wider foil, lower brush class |
| JA-11 | US 2009/0269609 A1, degreasing of aluminium hard foil | https://patents.google.com/patent/US20090269609A1/en | FT: claims, description, Tables 1 and 2 | 80–160 °C for 1 h or more; contact angles and strengths |
| JA-12 | CN application 202011072731, raising the dyne value of battery foil | https://www.xjishu.com/zhuanli/23/202011072731.html | FT | 60–80 °C coil hold, lamps at the slitter, corona; final roll 0.07–0.09 µm; stepped roughness |
| JA-13 | Morrison (2013), The effect of stabilization heat treatment on AA5182, dissertation | https://hdl.handle.net/11427/4961 | EX: sections 2.3.3 and 3.2, conclusions | stabilising 120–200 °C, 4 h at 150 °C; then cleaning and lacquer |
| JA-14 | Parsons (1967), The partial annealing of aluminum-magnesium alloys, thesis | https://doi.org/10.82308/52377 | AB | stabilising 4 h at 150 °C; not needed after a partial anneal |
| JA-15 | US 4,530,230 (1985), foil rolling method and apparatus | https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4530230 | EX: claims, background, embodiment | roll finish before and in the doubling pass; foil assumes the roll's finish |
| JA-16 | JP application (published 2008), degreasing of battery foil by 100–200 °C for 5–15 min | https://www.zhangqiaokeyan.com/patent-detail/06130433713547.html | AB | a continuous low-temperature treatment |
| JA-17 | Larsson (2016), Surface topography measurements of thin aluminium foil, master's thesis | https://lup.lub.lu.se/student-papers/record/8883739 | EX: the PDF's text extracted; read: abstract, the foils (Table 2), section 5.1.4 on roll wear, the printed values of Figures 21 to 36 | bright and matt Sa; new against worn rolls |
| JA-18 | Persson (2023), On the use of surface roughness parameters, Tribology Letters | https://link.springer.com/article/10.1007/s11249-023-01700-z | EX: sections 2 and 4 | Rq ≈ 1.25 Ra for a Gaussian surface |
| JA-19 | Vorburger et al., surface roughness and step height calibrations (a national laboratory) | https://www.nist.gov/system/files/documents/pml/div683/grp02/nistsurfcalib.pdf | EX | the 25 % ratio as used in an uncertainty budget |
| JA-20 | Mekicha et al. (2019), J. Mater. Process. Technol., contact models for cold rolling | https://doi.org/10.1016/j.jmatprotec.2019.116371 | EX: preview; steel | fresh ground roll loses roughness fast, then steady; conformity rises with reduction |
| JA-20b | Monteiro, Costa (2025), Lubricants 13(6):253, review of surface texturing | https://www.mdpi.com/2075-4442/13/6/253 | EX: two passages; steel | textured rolls lose 33–53 % of roughness in a campaign |
| JA-21 | Tabenkin (2003), "Apples, oranges and surface finish parameters", trade magazine | https://www.qualitymag.com/articles/84224-apples-oranges-and-surface-finish-parameters | VP | Rq/Ra by process; 1.11 for a sine |
| JA-22 | A seller's data sheet for 15 and 16 µm battery foil | https://kinteksolution.com/products/high-purity-15-and-16-micron-aluminum-foil-for-battery-cathode-current-collector/pdf/high-purity-15-and-16-micron-aluminum-foil-for-battery-cathode-current-collector-fz16-kintek-solution-en.pdf | VP: figures through a search tool | shiny and matt Ra of a doubled battery foil |
| JA-23 | Ryan (2000), Microscopy and Microanalysis 6:137–144 | https://academic.oup.com/mam/article-abstract/6/2/137/6905538 | AB | Ra and Rq lowest in the rolling direction |
| JA-24 | Sinagra, Bravaccino, Velotti (2016), "Aluminium foil: focus on the surfaces", trade article | https://packmedia.net/node/6957 | VP: text read; the table is an image | direction difference on the bright face; 280 °C for 30 h on 37 µm 8079 |
| JA-25 | Yıldız (2011), The effect of surface grinding of rolls on the foil product parameters, thesis | https://hdl.handle.net/11527/9328 | EX: passages through a search tool, in Turkish | target roll Ra 0.08–0.10 µm at a last pass |
| JA-26 | Two mill builders' pages on foil mills | https://www.achenbach.de/en/machines-equipment/optimill-rolling-mills/optimill-foil-rolling-mills/ ; https://www.danieli.com/en/products/products-processes-and-technologies/product-lines/aluminium-foil-rolling-mills_26_177.htm | VP | universal, roughing, intermediate and finishing mills by gauge |
| JA-26b | A consultancy's article on surface roughness (2022) | https://www.innovaltec.com/the-importance-of-surface-roughness-blog/ | VP: passages | "of the order of a tenth of a micron" |
| JA-27 | A furnace maker's brochure on aluminium thermal processes | https://tenova.com/sites/default/files/files/solutions/2023/Tenova%20LOI%20Thermprocess_Casting%20Holding%20Furnace_Brochure_ENG_0.pdf | VP: one passage | stepwise oil evaporation in coil annealing furnaces |

Searches made (all generic; no name of the tool, the repository, a person, a company or a plant
of this project, and no repository text): temper designation definitions; partial annealing of
foil against the full anneal and oil removal; the same in Chinese for H22 and H24 foil and the
water-brush test; low-temperature degreasing of hard battery foil, in Chinese; the fin stock
standard's brush classes; work-roll roughness by pass in foil rolling; roughness transfer in
cold-rolled aluminium foil; roughness loss of work rolls through a campaign; Rq against Ra;
battery foil surface roughness; foil roughness along and across rolling; oil in anneals between
passes; finished anneal of container foil, in Chinese; stabilising treatment of Al-Mg sheet.

---

## What stays open

- The table values of JP H06-108209 A (anneal times, contact angles, oxide thickness; Example 2's
  roughness). Still not delivered by any copy reached.
- Whether "along the longitudinal centre line" in that patent is the rolling direction as read
  here. If its 0.13 µm bright face is an along-direction value, the across value would be
  unusually rough for a 7 µm foil; the tables or a paper by the same authors would settle it.
- ANSI H35.1 and ISO 2107 themselves (a handbook restating the first and EN 515's preview were
  read); EN 546-4's wording on wettability for tempers other than O.
- Any published time rule, or any wetting-against-time table, for a partial anneal.
- Whether a stain from an anneal between passes survives the passes after it.
- How long the gain of a low-temperature hold on battery foil lasts in store, and its size in
  mN/m (the patent measures a contact angle of the solvent).
- What a single-stand foil mill does with its rolls between passes: one set, or a set per pass
  group. No source found. The plant can say.
- A transfer ratio, foil over roll, for aluminium foil as a number, by direction and by
  reduction; the journal figures of PK-S27 would give the first.
- Roughness against rolled length for a ground aluminium foil work roll. Only steel has numbers.
- That roll roughness is by convention measured along the roll axis: assumed here, not sourced.
- Whether GB/T 33143 sets a foil roughness (not seen in the passages read).
- The unit of the roll finish in PK-S16 ("5–7 Ra", "14–16 Ra").
