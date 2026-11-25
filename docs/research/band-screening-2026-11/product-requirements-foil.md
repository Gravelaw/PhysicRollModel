# Product requirements of the foil families: what each product is rejected on, and which rejects come from rolling

Literature research of 2026-11-25 for the per-pass reject table of `physicroll`. Scope: the 19 foil
products of the catalogue (battery and electronics; packaging and household). The strip families are
not covered here. Nothing in this report was measured on a mill. Web sources are quoted as data; no
instruction found in a page was followed.

In the repository: written for the owner's decision on a per-pass reject table, before anything of it
was built. The script the report calls `scripts/pqf_checks.py` is
`docs/dev/gap-implementation/prototypes/product-requirements-research/pqf_checks.py`; the downloaded
standard and its text are not kept. The strip families are in
[product-requirements-strip.md](product-requirements-strip.md). Part 5 lists statements of the
catalogue that this reading contradicts or qualifies; see the README of this folder for which are
corrected.

## How to read the tags

| Tag | Meaning |
|---|---|
| `FT` | full text read; the part read is stated in the source list |
| `EX` | excerpt, or text returned by a search reader (tables often flattened) |
| `AB` | abstract only |
| `VP` | vendor, trade or teaching page (low confidence) |
| `CIT` | seen only as a citation |
| `[from memory]` | recalled, not verified |
| `[derived]`, `[computed]` | the author's inference or arithmetic (`scripts/pqf_checks.py`) |

Existing sources keep their ids (`PK-`, `BF-`, `BG-`, `PT-`, `TM-`, `BT-`, `SS-`, `P4-`). New
sources start with `PQF-`. "Read further here" means an existing source was read beyond what the
earlier report read; its tag in the catalogue is not changed by this report.

Search tools returned Chinese, Japanese and English text. Translations are mine. Where a table was
flattened by the reader, only rows that could be parsed without doubt are quoted.

---

## The findings that matter most

1. **For most foil products the tested properties are set after the last pass.** Thirteen of the 19
   products are delivered annealed (O, or H2x for containers). Strength, elongation, burst, cupping,
   dead-fold, wettability, stickiness and cube texture are then set by composition, the intermediate
   anneal and the final anneal [PK-S1; PQF-WO99 EX; BF-S32 EX; PQF-CN180 EX]. What rolling still
   decides for these products is thickness, flatness, holes, surface, edge and the oil taken into the
   anneal. Only the hard products take strength from the schedule and the coil temperature: blister
   lidding, the collector foils and their coated base, hard low-voltage anode foil and hard cathode
   foil. A per-pass strength margin is meaningful for those six only `[derived]`.

2. **The general foil standards hold few numbers; most limits are "by agreement".** EN 546-4 gives
   no pinhole limit, no burst value and no Erichsen value. Its only number is the stickiness limit:
   a hanging length of at most 2 m [PQF-EN5464 EX]. JIS H 4160 gives ±10 % thickness, no tensile
   table and no pinhole number [PQF-JIS4160 FT]. Numeric limits come from product standards: IS 16011
   (pharma), GB/T 3198, GB/T 22648 (pouch), GB/T 3615 (capacitor), GB/T 33143 and T/ZZB 1203
   (battery), YS/T 846 (cigarette liner), and from customer specifications.

3. **Thickness is judged by weight, in classes from ±10 % to ±2 %.** ±10 % (JIS H 4160, ASTM B479)
   [PQF-JIS4160 FT; PK-S12]; ±8 % double-rolled (EN 546-3, IS 16011) [PK-S10; PQF-IS16011 FT]; ±5 %
   local for 6 to 9 µm cigarette foil [PQF-YST846 EX]; ±4 % pouch foil [BF-S29]; ±5 % up to 50 µm and
   ±3 % above for capacitor foil [BF-S36, read further here]; ±2 % plus ±1.0 g/m² for power-battery
   collector foil [PQF-TZZB1203 FT]. The referee method is weighing in EN 546-3, JIS H 4160, IS 16011
   and one capacitor-foil works standard. A gauge margin therefore needs the class of the product,
   and it is a mean over an area, not a point value.

4. **Pinhole limits exist by gauge for pharma, cigarette, pouch and battery foil, and were removed
   for capacitor foil.** IS 16011 guideline: 25 / 20 / 10 / 5 per m² at 20 / 25 / 30 / above 40 µm
   [PQF-IS16011 FT]. Battery group standard: none at 15 µm and above, 5 per m² below [PQF-TZZB1203
   FT]. GB/T 3615-2016 deleted its pinhole requirement [BF-S36, read further here]. Published causes
   are mostly upstream (inclusions, coarse particles, oil filter aid, dust). The rolling terms found
   are: the matt-side roughness and bright-side oil pits, a pinhole area ratio that rises with
   rolling speed [PQF-SHEN18 AB], and the cumulative reduction around a hard particle (opens above
   38 %, largest near 50 %, closing at 83 %) [TM-LB15, read further here, EX]. Two-stage melt
   filtration took one plant from 70 to below 18 pinholes per 10⁴ m² [TM-LB15 EX].

5. **The final pass is doubled for seven products and may be doubled for three more.** Doubled by
   default: blister lidding (2 x 32 → 2 x 20 µm [PQF-PTP10 VP]), household, heavy-duty household,
   converter, cigarette liner, pouch foil (one-side-bright unless ordered otherwise [BF-S29]) and
   cold-form foil (listed bright/matt [PK-S18]). Either way: collector foil, strip-pack foil
   ("bright/matte or both bright" [PQF-IS16011 FT]) and dairy lidding. One producer lists one-sided
   lustre for 7 to 60 µm, either for 12 to 60 µm and two-sided for 60 to 150 µm [PQF-UACJF VP]. The
   tool does not model a doubled pass, so for these products it can cover the passes before doubling
   only.

6. **Three published final-pass set-ups carry tension and force.** (a) Lidding foil, doubled pass
   2 x 38 → 2 x 20 µm: tension stress 40 to 50 MPa, 400 to 600 m/min, roll force 150 to 200 t (1471
   to 1961 kN `[computed]`); the passes before: 30 to 40 MPa and 500 to 800 m/min [PQF-CN101 EX].
   (b) Lidding foil, another plant: passes 1 to 3 at 800 to 1200 m/min, doubled pass at 400 to
   450 m/min, work-roll Ra 0.3 µm (roughing) and 0.15 µm (finishing), crown 0.09 and 0.10 mm
   [PQF-PTP10 VP]. (c) Double-zero foil, doubled pass to 2 x 5 µm: 550 to 750 m/min, 2600 to 3000 kN,
   front tension 40 N/mm², back tension 50 to 55 N/mm², oil 50 to 55 °C [PQF-CN102 EX]. The limits
   named for the final speed are residual oil on hard foil, strength loss by bite heat, and bright
   spots on the matt side.

7. **Hard lidding foil gives the only quantified rolling-to-property links found for packaging.**
   Strength 168 N/mm² when rolled at 800 to 1200 m/min; lowering the final pass to 400 to 500 m/min
   helped "not very clearly"; a composition change brought it above 193 N/mm². Raising the finishing
   work-roll Ra from 0.10 to 0.15 µm "greatly improved" heat-seal adhesion. The flatness target-curve
   amplitude was lowered from 25 to 18 I-units against loose edges. As-rolled wetting tension reached
   34 mN/m after changes to oil carry-over [PQF-PTP10 VP]. A second source gives the downstream
   reason for the strength limit: the printing oven at 200 to 230 °C takes 8011-H18 from 185 MPa or
   more to 135 MPa or less [PQF-CN101 EX].

8. **Capacitor anode foil is rejected on things no packaging foil has, and its last pass is light.**
   Cube texture at least 90 % (above 85 to 100 µm) and 95 % (above 100 to 150 µm); corrosion rate of
   hard low-voltage foil at most 0.8 %; no rolling oil left on the surface [BF-S36, read further
   here, EX]. The published drivers of cube texture in rolling are a partial anneal at 210 to 270 °C
   before the last pass and a last pass of 18 to 35 % [PQF-CN180 EX], 20 to 40 % [PQF-PAN05 AB] or
   17 % [PQF-MUR02 EX]; the passes before it are small, 20 to 38 % as printed and 27 to 37 %
   `[computed]` [PQF-CN134 EX]. Rolling marks and rolled-in oxide are sites where etch pits start
   ("rolling-line effect") [PQF-WU26 EX; PQF-OSA99 EX; PQF-LIN EX], so the roll surface is a
   functional reject here, not a visual one.

9. **Pouch and cold-form foil are rejected on cupping and elongation, which rolling can only
   spoil.** Targets: cupping at least 6.5 mm and now 7.5 mm, elongation 16 to 20 % and now 20 % or
   more [BF-S32 EX; BF-S33]. Both follow from chemistry, homogenising, the gauge and temperature of
   the intermediate anneal, and the final anneal at 240 to 270 °C. The rolling terms named are coil
   and oil temperature in cold and foil rolling (softening during rolling coarsens the final grain)
   [PQF-FU25 AB], stock flatness below 12 I-units on 97 % of the length, a stock roughness of
   0.46 ± 0.02 µm and oil cleanliness [PQF-CN23P EX; PQF-CN1096 EX].

10. **Open flow-stress data for the foil alloys is thin.** Found: 8006 twin-roll cast, five points
    from 0 to 97 % reduction (156 to 280 MPa) [PQF-JMMM EX]; 8079, tensile and yield strength flat
    between von Mises strain 1.5 and 4.2 [PK-S3, read further here, EX]; 8011 to 280 MPa under roll
    bonding [PQF-ARB AB]; hardness trends of 3N to 6N aluminium, with softening for 5N and purer
    [PQF-IKE10 EX]; and what the catalogue already holds for 1235-H18, 1200, 1050 and 8021. Not
    found: a hardening curve to foil strains for 8021, 1235, 1145, 3003 foil stock or 1A99.

---

## Part 0. Requirements shared by several products

These apply to more than one product and are not repeated in each section.

### 0.1 EN 546-4:2006, special properties [PQF-EN5464 EX; the earlier read is PK-S11, clauses 1 to 6.3]

- Tests are done "only ... when agreed between supplier and purchaser and stated on the order"
  (clause 4).
- Table 1, which test applies to which group:

| Product group | Pinholes | Roll holes | Wettability | Stickiness | Burst | Erichsen |
|---|---|---|---|---|---|---|
| Light-gauge converter, double rolled, 6 to 70 µm | yes | yes | yes | yes, 6 to 50 µm only | no | no |
| Heavy-gauge converter, single rolled, 35 to 200 µm | no | yes | yes | yes, 35 to 50 µm only | no | no |
| Consumer foil, 10 to 24 µm | no | no | yes | yes | yes | no |
| Container foil, single rolled, 35 to 200 µm | no | no | no | no | no | yes |

- Porosity (clause 5): light box of 1000 to 1500 lux in a room at 20 to 50 lux, matt side to the
  observer, 0.5 m distance; worst field of 1 dm² or a random 1 m²; pinholes below 0.020 mm are
  ignored; pinholes and roll holes reported separately; one full-width sample of about 1 m from
  every three coils; "the maximum acceptable number ... shall be agreed".
- Wettability (clause 6): on fully annealed foil, usually on the matt side, after removing at least
  3 mm of coil build-up. Indices A to C are "acceptable" in the droplet test; the required level is
  agreed.
- Stickiness (clause 7): fully annealed foil, 6 to 50 µm. The reel is turned by hand; foil that
  falls freely is "zero stickiness"; otherwise the value is the hanging length in metres needed to
  unwind it. "The maximum length of foil shall be 2 m."
- Burst strength (clause 8): only consumer foil in O temper. "There is no standard for testing the
  burst strength of aluminium foil"; ISO 2758 may be used; results depend on "alloy, gauge, process
  history and method of test"; acceptance by agreement.
- Erichsen (clause 9): container foil only, to EN ISO 20482; minimum values by agreement.

So the catalogue's open item "EN 546-4 burst and stickiness acceptance values" closes as: no burst
value exists in the standard; the stickiness limit is 2 m.

### 0.2 EN 546-2:2006, mechanical properties [PQF-EN5462 EX, a second copy; the earlier read is PK-S9]

Table 2 (container foil, single rolled, 35 to 200 µm), rows that parse cleanly. Tensile strength
Rm in MPa; elongation minimum A50 or A100 in % for the bands 35-40 / 40-90 / 90-140 / 140-200 µm.

| Alloy | O | H22 | H24 | H26 | H18 |
|---|---|---|---|---|---|
| 8011A | 55-120 then 65-130; A 4 / 7 / 12 / 16 | 90-150; A 2 / 4 / 5 / 6 | 110-165; A 2 / 3 / 4 / 5 | 140-185; A 1 to 3 | 160-220; A 1 |
| 8006 | 85-140 then 90-140; A 6 / 10 / 14 / 15 | no values | 110-170; A 3 / 4 / 5 / 7 | no values | no values |
| 3003 | 85-135; A 5 / 6 / 10 / 13 | 120-160; A 5 / 6 / 8 / 9 | 145-185; A 6 / 7 / 8 / 9 | 150-190; A 2 to 4 | 190-230; A 1 |
| 3005 | 125-165; A 8 / 9 / 10 | no values | 180-225; A 3 to 4 | no values | no values |
| 1200 | 50-105 to 60-105; A 3 / 6 / 10 / 14 | 90-135; A 2 / 4 / 6 / 7 | 110-155; A 2 / 3 / 4 / 5 | 125-180; A 1 | 140-200; A 1 |

Table 1 (converter and household foil) as read here agrees with the catalogue: 8011A-O 50-110 MPa
(6-10 µm), 55-115 (10-25 µm), A ≥ 1 %; 8006-O 80-135 (6-10 µm) and 85-140 (10-25 µm), A ≥ 1 and
2 %; H18 minima 135 (1050A), 140 (1200), 160 (8011A), 190 (8006) MPa. A note under Table 1: in H18
the maximum strength and the minimum elongation are by agreement, and H18 may be replaced by H19 by
agreement. Test piece: 15 mm wide, 50 or 100 mm gauge length, 5 to 25 % of the gauge length per
minute.

### 0.3 JIS H 4160:1994 (amended 2006, reaffirmed), aluminium and aluminium alloy foils [PQF-JIS4160 FT]

- Alloys and tempers (Table 1): 1085, 1070, 1050, 1N30, 1100, 3003, 3004, 8021, 8079, each in O and
  H18. Uses named: 1085 / 1070 / 1050 telecommunication, electrolytic capacitors, air conditioning;
  1N30 / 1100 / 8021 / 8079 decoration, telecommunication, building, packaging, air conditioning;
  3003 / 3004 containers, air conditioning.
- Appearance (3.1): good finish, uniform quality, "few" splices, pinholes, slack and camber; no oil
  stains, dirt or other harmful defects. No number.
- Standard gauges (Table 3): 6 to 17 µm only for 1N30, 8021, 8079; from 20 µm also 1085 / 1070 /
  1050 and 1100; from 30 µm also 3003; from 50 µm also 3004; up to 200 µm.
- Tolerances (Table 5): thickness ±10 % for coils (up to 0.2 mm); width ±0.5 mm below 1000 mm and
  ±1 mm from 1000 mm; a one-sided tolerance is twice the value.
- Thickness test (5.2): by mass or micrometer; by mass, a piece of at least 50 cm² is weighed and
  the areal mass divided by the density (2.70 to 2.73 Mg/m³ by alloy, Table 6).
- No tensile table and no pinhole limit in the 1994 text. A vendor page attributes a count threshold
  of 15 µm and a reject size of 45 µm to a "JIS H 4160:2020" [PQF-PINV VP]; no such edition was
  found in the standards catalogues seen (the listing shows 1994, amended 2006).

This replaces the catalogue's memory-only entry for JIS H 4160.

### 0.4 Other general numbers

- GB/T 3198 mechanical table as copied by a vendor [PQF-GB3198V VP]: 1xxx-O 40-100 MPa (6-9 µm),
  40-105 (9-25 µm, A100 ≥ 1.5 %), 50-105 (25-40 µm, ≥ 2 %); 8011 / 8011A / 8079-O 50-100 (6-9 µm,
  ≥ 0.5 %), 55-100 (9-25 µm, ≥ 1 %), 55-110 (25-40 µm, ≥ 4 %), 60-120 (40-90 µm, ≥ 4 %); H22
  90-150, H24 120-170, H26 140-190, H18 ≥ 160 MPa (35 to 200 µm); 3003 H22 90-130, H24 140-170,
  H18 ≥ 190, H19 ≥ 200 MPa.
- GB/T 22647-2008, flexible-packaging foil [PQF-GB22647 EX, garbled]: local thickness ±5 %; lot
  average ±5 / 4 / 3 %; width ±1.0 mm; end-face stagger at most 1 mm, tower at most 2 mm;
  eccentricity at most 4 mm for coils of 600 mm and more; elongation above 1.0 % (6 to 9 µm) and
  above 1.5 % (9 to 12 µm).
- Flatness: no finished-foil limit in I-units was found for any packaging product. In-mill values
  found: a target-curve amplitude of 18 I-units for lidding foil [PQF-PTP10 VP]; foil stock for
  pouch foil below 12 I-units on 97 % of the length [PQF-CN23P EX]. Battery foil has wave-height
  limits (catalogue).

### 0.5 Where rejects arise: statements that hold across products

| Reject | Published origin | Read |
|---|---|---|
| Pinholes (random) | Foreign particles of 10 to 70 µm from the melt, filter aid of the rolling oil and dust; opened in rolling. Interface opens above 38 % cumulative reduction; pinhole area largest near 50 %; closing at 83 %. | TM-LB15 EX, read further here |
| Pinholes (isolated, no particle) | Bright-side oil pit meeting a matt-side pit; torn under the two tensions. Area ratio falls with the number of passes and rises with rolling speed. Remedy: lower matt-side roughness, fewer oil pits. | PQF-SHEN18 AB |
| Pinholes against particle size | Mean Fe-particle diameter 2.5 → 0.65 µm from cast to ultra-light gauge; particle statistics correlate with pinhole density; more cold reduction refines them. | TM-LB16 AB |
| Pinholes against alloy | 8021 has grains of 5 to 10 µm against 30 to 100 µm for 1N30, and "70 %" fewer pinholes at 7 µm (producer statement). | PQF-UACJF VP |
| Bright spots on the matt side ("broken matt") | Doubled pass. Film between the sheets breaks locally. Causes: too little or uneven doubling oil; roughness or diameter mismatch of the two work rolls (the sheets slip); unequal gauge of the two sheets. Severe cases become pinholes. Remedy named: more and even doubling oil, lower speed at doubling, doubling oil of flash point 70 °C instead of 82 °C. | PQF-PTP10 VP; PK-S7 |
| Residual oil, low wetting tension on hard foil | Final pass and exit of the mill. Remedies: roll wipers on the backup rolls, splash guards, blow-off; lower speed and force on the final pass (thinner film), lower oil pressure, higher oil temperature, less additive, lower viscosity. | PQF-PTP10 VP |
| Strength below minimum on hard foil | Bite heat at high speed acts as a recovery anneal; chemistry (Fe : Si, Mn, Cu). | PQF-PTP10 VP; PQF-CN17M EX; PT-T1, PT-T2 |
| Loose edges, local slack | Target shape curve; coolant sprays out of control. | PQF-PTP10 VP |
| Edge cracks on 8011 cast-rolled stock | Fe and Si content and casting; wider trim needed; breaks follow. | PQF-CN23M EX |
| Oil stain, stickiness, wettability class of annealed foil | Final anneal (time, temperature, purge), not the mill; oil amount and viscosity going in. | PK-S1; SS-S74; PQF-WO99 EX |

---

## Part 1. Battery and electronics

### 1.1 `battery_collector_foil` (gaps only)

**Q1, additions to the catalogue.**

- T/ZZB 1203-2019, power-battery collector foil, 1060 / 1070 / 1100, H18 and H19, 10 to 16 µm, width
  up to 1600 mm [PQF-TZZB1203 FT]:
  - thickness ±2 % of nominal (clause 6.3.1); areal density ±1.0 g/m² (6.3.2), which is ±2.8 % at
    13 µm `[computed]`; width ±0.5 mm; end-face stagger at most 1 mm, tower at most 2 mm;
  - wetting tension at least 30 mN/m below 12 µm and 32 mN/m from 12 µm (6.4);
  - no splices (6.5);
  - Rm and A100: 1070 / 1060 H18 ≥ 160 MPa, H19 ≥ 180 MPa, with A ≥ 2.5 % (10 to below 13 µm) and
    ≥ 3.0 % (13 to 16 µm); 1100 H18 ≥ 180 MPa, H19 ≥ 200 MPa, A ≥ 2.0 % (Table 3);
  - pinholes: none at 15 µm and above; at most 5 per m² below 15 µm (6.8);
  - slit edge: no V-shaped notch; other notches at most 50 µm deep; aluminium dust on the coil face
    no larger than 200 µm (6.9, 6.1.4);
  - the standard requires mills with gauge control and flatness control and on-line surface,
    pinhole and width inspection (5.3).
- A provincial new-material list (2025) names, for battery foil: thickness ±3 %, pinholes at most 3
  per m², Rm ≥ 250 MPa, A ≥ 3.5 %, wetting tension ≥ 31 dyn/cm, burr and notch at most 100 µm,
  flatness at most 4 mm [PQF-HEN25 EX].
- GB/T 33143-2022, read again [BF-S1, EX here]: edge, centre and quarter waves are "not permitted";
  the wave-height table applies for widths of 400 mm and more; burr classes 150 / 100 / 50 µm are
  measured from the burr root to its tip; edge cracks by agreement; a thickness range (maximum minus
  minimum) by agreement.

**Q2 to Q4, addition.** A sibling of BF-S11 prints roll roughness and oil temperature per pass for
240 → 125 → 64 → 34 → 20 → 13 µm in 1060 (also 1235, 1100): passes 1 to 3 at 600 ± 20 m/min, Ra
0.20 µm, oil 38 ± 2 °C; pass 4 at 650 ± 20 m/min, Ra 0.15 µm, oil 42 ± 2 °C, then at least 10 h of
cooling to a coil of 75 °C or less; pass 5 at 34 to 36 % reduction, 550 ± 20 m/min, Ra 0.10 µm, oil
42 ± 2 °C, coil 80 °C or less [PQF-CN1129 EX]. The stated purpose is to stop the decay of strength
and elongation with time. No tension is printed.

**Q5.** Unchanged from the catalogue.

### 1.2 `battery_thick_collector_foil` and `battery_carbon_coated_base_foil` (grouped: no standard of their own was found)

**Q1.**
- Thick collector foil above 20 µm: no standard found. GB/T 33143-2022 and T/ZZB 2638 stop at
  20 µm; T/ZZB 1203 stops at 16 µm. The vendor values of the catalogue stay the only numbers
  [BG-G35].
- Carbon-coated base foil: GB/T 33143-2022 treats it as "coated foil" (classes RP for power and
  storage, RC for digital). The base of a coated foil must meet the thickness table of bare foil;
  the wave-height limit for coated foil is given only at 1.5 or 2.0 m roller spacing (10 / 8 / 4 mm);
  the coating must hold at most 0.005 % Fe [BF-S1, EX here]. So the base foil is rejected on the
  bare-foil classes of section 1.1 plus what coating needs.
- What coating needs from the base, from a patent on collector foil [P4-US974]: roughness and
  residual oil windows (catalogue of the Phase 4 report, Part 4).

**Q2 to Q4.** Nothing specific to these two products was found. The collector-foil statements
apply `[derived]`.

**Q5.** Thick collector foil 20 to 50 µm: at these gauges a single-sheet final pass is the plain
choice (two-side-bright), but no source states the mode. Alloys 1235, 1N30, 1085, 3003, H18.
Carbon-coated base 9 to 30 µm, 1070 / 1060 / 1235, H18: as collector foil. Flow stress: as for
collector foil (1235-H18 [TM-LB1]; 3003 not found).

Search terms: "thick current collector aluminium foil 25 30 µm standard", "涂碳铝箔 基材 标准",
"电池铝箔 标准 技术要求".

### 1.3 `battery_pouch_laminate_foil`

**Q1.** GB/T 22648-2023, read again through two more copies [BF-S29, EX here; tables partly
garbled]:
- local thickness ±4 % for pouch foil (±5 % for tube foil); width ±1.0 mm; stagger at most 1 mm,
  tower at most 2 mm;
- pouch foil: no splices allowed;
- brush-water class A of GB/T 22638.5-2016;
- bright-side line roughness Ra at most 0.100 µm, by a contact or a non-contact method, measured
  across the rolling direction at five positions over the width (edges, centre, quarter points);
- stickiness: the foil must unwind without sticking or tearing; a free-hanging length limit is
  printed (values 0.5 m and 1.0 m appear in the garbled table; which product each belongs to could
  not be read);
- supplied one-side-bright unless two-side-bright is ordered; the one-side-bright face must show
  no obvious colour difference or bright spots;
- pinholes off-line counted on ten sheets; on-line by Annex A of GB/T 33143-2022. A secondary
  summary gives at most 30 (ordinary) or 20 (high precision) per m² [BF-S30, self-disclaimed];
- cupping and bend tests (Annex A); contact angle (Annex B).

Patent-level targets: cupping at least 6.5 mm with a 20 mm punch; conventional route 90 to 92 MPa,
12 %, 5.5 to 5.8 mm; improved 101 to 110 MPa, 16 to 23 %, 6.5 to 7.6 mm [BF-S32 EX]. A newer target:
elongation ≥ 20 % and cupping ≥ 7.5 mm, reached 108 MPa / 25 % / 8.2 mm [BF-S33]. Another: 92 to
96 MPa with elongation ≥ 32 % at 40 to 50 µm [PQF-CN25P EX]. Barrier argument: foil below 40 µm lets
water vapour through slowly; a 40 µm foil forms to no more than 4 mm; after forming the foil must
stay above 30 µm [PQF-CN1023 EX].

**Q2.**
- Upstream: Fe 1.2 to 1.7 % and low Si; Fe : Si ratio and Ti for fine phases; homogenising 580 to
  620 °C; intermediate anneal gauge (0.5 to 1.0 mm) and temperature (350 to 480 °C by source); a full
  recrystallisation anneal between the cold passes is "necessary" so that Fe and Si precipitate and
  the final grain is fine; 350 °C gives a finer grain than 380 °C [PQF-FU25 AB; BF-S32 EX; BF-S33].
- Downstream: final anneal 240 to 270 °C for 40 to 45 h; 250 °C gives a finer grain than 310 °C
  [PQF-FU25 AB].
- Rolling: "controlling ... the coil temperature and the oil temperature in cold and foil rolling
  after the intermediate anneal" avoids softening during rolling and refines the final grain
  [PQF-FU25 AB]; coil at 120 °C or less after each cold pass [BF-S33]; cold rolling breaks the
  grains but hardly the second phase [PQF-FU25 AB].
- Pinholes: section 0.5. Stock makers state "no pinholes" at 20 to 40 µm when the melt is filtered
  in several stages, intermetallics stay below 5 µm, the rolling-oil gum content is at most
  300 mg per 100 ml and its light transmission at least 95 % [PQF-CN1096 EX].
- Light and dark stripes on the foil are named as a stock defect; the remedy was in hot rolling
  (heating practice, hot-band gauge) and the cold reduction [PQF-CN23P EX].

**Q3.** Stock routes: 5.0 → 2.5 → 1.2 → 0.5 mm (50, 52, 58 % `[computed]`), anneal 365 °C for 3 h,
then one pass to 0.22 to 0.30 mm (40 to 56 % `[computed]`); oil at 40 ± 2 °C before start; last
stock pass with roll roughness 0.46 ± 0.02 µm; in-line flatness below 12 I-units on 97 % of the
length; stock tolerance ±0.005 mm (±1.7 to ±2.3 % `[computed]`); burr at most 0.04 mm [PQF-CN23P
EX]. Another: hot band 4.0 mm → 0.9 to 1.0 mm → anneal 380 to 400 °C → 0.2 to 0.3 mm, each as one
pass on a single stand [BF-S33]. Stock as rolled at 0.24 mm: Rm 169 MPa, Rp 151 MPa, A 4.5 %
[PQF-CN1096 EX]. Foil passes from stock to 35 to 55 µm: not published (the catalogue's BF-S34 passes
stay the only ones). Single or doubled at final gauge: not stated in any source read; the standard's
default of one bright side implies a doubled final pass.

**Q4.** Only the two-point statements above (350 against 380 °C; 250 against 310 °C; conventional
against "2 + 1" anneals). No slope from a rolling setting to cupping or elongation.

**Q5.** Final gauge 35 to 55 µm, O temper, 8021 / 8A21 / 8079. Final pass probably doubled (2 x
70-110 → 2 x 35-55 µm `[derived]`); the passes down to about 0.1 mm are single. Flow stress: 8021
end points only (stock 169 / 151 MPa at 0.24 mm [PQF-CN1096 EX]; 47.6 HV at 40 µm [TM-LB18]);
8079 flat between strain 1.5 and 4.2 [PK-S3 EX].

### 1.4 `battery_tab_foil`

**Q1.** No standard found. One process patent states the product values for soft tab strip of 0.1
to 0.4 mm (digital: 0.100, 0.125, 0.150 mm; power: 0.3, 0.4 mm) [PQF-TAB22 EX]:
- Rm 80 to 90 MPa (a hot-rolled route without the measures gives 70 to 80 MPa, which "may affect"
  slitting); elongation ≥ 35 % (power) and ≥ 25 % (digital); 180° bends ≥ 8 (power) and ≥ 10
  (digital); hardness 23 to 28 HV;
- resistivity at most 2.8 x 10⁻⁸ Ω·m; electrolyte resistance of the sealed tab ≥ 1.7 N/mm;
- wetting tension ≥ 35 dyn; surface clean, even texture; as-rolled Ra 0.15 to 0.30 µm;
- slit burr below 0.1 mm; slit widths down to 1 mm without sticking to the knife;
- grain size number above 6, mean grain below 40 µm.
Vendor values: 1070 85 to 100 MPa, ≥ 30 %, ≥ 61 % IACS; 1235 95 to 110 MPa, ≥ 25 %, ≥ 58 % IACS;
gauges 0.03 to 0.10 mm, with 0.03 mm "extremely demanding" on pinholes [PQF-TABV VP; BG-G34].

**Q2.** Upstream and downstream dominate: purity (base metal 99.90 %, Fe 0.43 to 0.45 %, Si 0.13 to
0.16 %), hot rolling instead of strip casting (against pinholes, peeling and segregation), cold
reduction above 80 % between the two anneals, final anneal 300 to 400 °C for 4 to 10 h under nitrogen
or argon, cleaning with a volatile cleaner before the anneal, slitting. Rolling gives the surface
(Ra 0.15 to 0.30 µm) and the gauge [PQF-TAB22 EX].

**Q3.** Hot band 5 to 7 mm → 2 to 3 cold passes to 2.0 to 3.5 mm → anneal 400 to 450 °C, 6 to 12 h →
4 to 8 cold passes to 0.1 to 0.4 mm (hard) → clean at 60 to 100 m/min → slit → final anneal
[PQF-TAB22 EX]. Mean reduction per pass 31 to 42 % `[computed from the end gauges and pass counts]`.
No speed, tension or force. Single sheet.

**Q4.** One: cold reduction above 80 % before the final anneal lifts Rm from 70-80 to 80-90 MPa at
equal elongation class [PQF-TAB22 EX].

**Q5.** Exit gauges 2.0 to 0.1 mm (strip) and, for the vendor product, 30 to 100 µm; single sheet;
1070, 1235 and a 99.3 % grade; O temper after a hard-rolled state. Flow stress: commercial-purity
data of the catalogue (1050, 1200); nothing specific.

### 1.5 Capacitor foil: `capacitor_anode_foil_high_voltage`, `capacitor_anode_foil_low_voltage`, `capacitor_cathode_foil`

**Q1. GB/T 3615-2016** [BF-S36, read further here through three text copies, EX; PQF-GB3615]:
- Table 1: medium- and high-voltage anode foil 1A97, 1A99, O (annealed in protective or inert gas;
  vacuum on request) or H18, 0.050 to 0.150 mm. Low-voltage anode foil 1A85, 1A90, 1A93, 1A95, 1A97,
  1A99, O or H18; all three copies print 0.050 to 0.150 mm for it. Cathode foil 1A90, 1070A, 3003, O,
  H18 or H22, 0.015 to 0.080 mm. Width 200 to 1000 mm.
- Thickness: ±5 % for 0.015 to 0.050 mm; ±3 % above 0.050 to 0.150 mm (Table 2). Width ±0.5 mm.
- Tensile (table partly unreadable): cathode 1A90-H22 60 to 90 MPa; 1A90-H18 above 150 MPa;
  3003-H18 above 185 MPa; a 1070A-H18 minimum is printed but not legible.
- Cube texture (3.7, Table 6): at least 90 % above 0.085 to 0.100 mm; at least 95 % above 0.100 to
  0.150 mm; high-voltage anode foil, O temper.
- Corrosion rate (3.8): hard low-voltage anode foil, at most 0.8 %.
- Surface (3.9): clean and flat; no corrosion, folds, holes, splits, pressed-in metal or
  non-metal, blisters, oil dirt, or "rolling oil adhering so as to affect use"; O-temper foil with
  no oil spots; edges without burr or cracks.
- Changes against 2007: gauge range of high-voltage foil widened from 0.080 to 0.050 mm at the low
  end; H19 deleted; cube texture by gauge added; corrosion rate added; splice rules added; **pinhole
  and adhesion (stickiness) requirements deleted**.

One producer's works standard for anode foil [PQF-QZH EX; values lost in the reader]: thickness by
weighing; no splices; stagger at most 1 mm, tower at most 2 mm; cube texture by an etch-pit count
against reference samples; corrosion weight loss on 60 cm² for hard low-voltage foil; tensile test
for low-voltage foil only on request; "slight" roll marks tolerated; no brown oil stain at the
edges of annealed foil.

Other statements: premium high-voltage foil 99.99 % Al with cube texture above 95 or 96 %; ordinary
99.98 % with above 92 % [PQF-CN134 EX; PQF-CNFA VP]. Raising cube texture from 90 to 95 % raised the
specific capacitance from 29 to 32 µF/dm² [PQF-SAR13 AB]. JIS H 4160 lists 1085 / 1070 / 1050 for
capacitor use without properties (section 0.3). JIS H 4170 (high-purity foil) was not found.

**Q2.**
- High-voltage anode, cube texture. Upstream: purity and trace elements (Fe below 14 ppm, Si below
  14 ppm, Cu 30 to 50 ppm in one patent); homogenising 580 to 620 °C; hot-rolling finish at 270 °C
  or more so that the hot band recrystallises [PQF-CN134 EX; PQF-CN180 EX]. Rolling: "more rolling
  passes lead to homogeneous rolling deformation and benefit the formation of final cube texture"
  [PQF-ZUO05 AB]; reductions per pass kept moderate "to prevent dynamic recovery" [PQF-CN180 EX];
  a partial anneal before the last pass and a light last pass (numbers in Q4). Downstream: final
  anneal 480 to 560 °C in vacuum or inert gas, staged heating [PQF-CN134 EX; PQF-CN180 EX; BF-S38].
- Etch response, all anode foil. Rolling marks, oil contamination and cracks in the oxide film
  "can act as preferential sites for initial pit nucleation", which merges tunnels [PQF-WU26 EX].
  Crystalline oxide particles sit near the ridges left by rolling and start pits [PQF-OSA99 EX].
  Lead collects along rolling lines; etching then runs along the lines and leaves the areas between
  unattacked [PQF-LIN EX]; the lines are traced to pick-up in hot rolling [PQF-OSA22 AB]. Hard
  low-voltage foil is pickled before etching to remove "rolling residues" because surface
  impurities act as active points [PQF-EP0069 EX]. Washing after the last pass with water at 70 °C
  or more evens the oxide film and narrows the spread of capacitance [PQF-CN180 EX].
- Low-voltage anode: the fine etch relief needs a hard foil with 98.8 % total cold reduction and
  no intermediate anneal [PQF-SAR22 AB]. Hard foil reaches a higher roughening factor than annealed
  foil [PQF-EP0069 EX].
- Cathode foil: capacitance and strength come from composition (Cu 0.03 to 0.5 % in a
  continuously cast 99.7 % base) [PQF-EP0049 EX]; for 3003 cathode foil from the homogenising and
  the recrystallisation anneal at 0.3 to 0.5 mm [PQF-CN1015 EX].

**Q3.**
- High-voltage anode, route A [PQF-CN134 EX]: hot band 7 mm; cold and foil rolling 7 → 4.4 → 2.8 →
  1.8 → 1.2 → 0.8 → 0.58 → 0.42 → 0.3 → 0.21 → 0.15 → 0.11 mm (37, 36, 36, 33, 33, 28, 28, 29, 30,
  29, 27 % `[computed]`; the text states 20 to 40 % in cold rolling and 20 to 38 % in foil rolling);
  optional partial anneal inside the foil passes; vacuum anneal in three stages to 520 to 560 °C.
  Cube texture 95.8 to 96.0 % against 89.5 % with a two-stage anneal.
- Route B [PQF-CN180 EX]: hot band 5 to 14 mm (5 to 7 mm preferred); 7 to 11 cold passes; anneal at
  210 to 270 °C for 1 to 4 h before the last pass; last pass 18 to 35 %; hard foil washed, then
  annealed at 480 to 550 °C. Cube texture 98 % or more.
- Route C, laboratory [PQF-MUR02 EX]: 132 µm cold-rolled foil, partial anneal 250 °C for 6 h, light
  rolling to 110 µm (17 %), repeated up to three times, final anneal.
- Route D [PQF-SAR13 AB]: 8 mm hot band → 0.45 mm (94.4 %), anneal 380 °C, → 0.100 mm, final anneal
  550 °C.
- Cathode, 3003 [PQF-CN1015 EX]: cast strip 6.5 to 8.5 mm → 3.5 to 4.3 mm, homogenise 450 to 480 °C
  for 24 to 27 h → 0.3 to 0.5 mm, anneal 275 to 330 °C for 13 to 18 h → final gauge, for example
  0.041 mm, delivered hard.
- Speeds, tensions, forces, roll roughness for capacitor foil: not found. All single sheet.

**Q4.**
- Last-pass reduction against cube texture: above 95 % cube with an additional reduction of 20 to
  40 % [PQF-PAN05 AB]; 18 to 35 % claimed, "outside this range the cube texture falls" and below it
  the pass is hard to roll [PQF-CN180 EX].
- Anneal before the last pass: 200 to 250 °C [PQF-PAN05 AB]; 210 to 270 °C; lower gives no
  recrystallisation nuclei, higher completes recrystallisation and harms the final anneal
  [PQF-CN180 EX].
- Final anneal staging: two stages 89.5 %, three stages 95.8 and 96.0 % cube [PQF-CN134 EX].
- Cold-rolling texture itself: 14 % cube by volume after 96.3 % reduction; 86 % after annealing at
  530 °C [PQF-HUA09 AB].
- Cube texture to capacitance: 90 → 95 % gives 29 → 32 µF/dm² [PQF-SAR13 AB]; 89.5 → 96.0 % gives
  0.97 → 1.03 µF/cm² at 375 V [PQF-CN134 EX].

**Q5.**

| Product | Exit gauges of cold and foil passes | Final pass | Alloy, temper | Flow stress in the open literature |
|---|---|---|---|---|
| High-voltage anode | 7 mm → 0.11 mm in about 11 passes; last pass from 0.13 to 0.17 mm `[computed from 18-35 %]` | single, light (17 to 40 %), on partly annealed metal | 1A97, 1A99 (99.97 to 99.99 %); rolled hard, delivered O | hardness trends only: 3N and 4N harden to 90 % reduction, 5N flat after 60 %, 6N softens [PQF-IKE10 EX]; 5N5 after 70 %: 96 MPa, 35.3 HV [PQF-ATL EX]; saturation for super-purity Al [TM-LB5]. No curve for 1A99. |
| Low-voltage anode | to 0.05-0.15 mm; total reduction 98.8 % without anneal | single | 1A85 to 1A99; H18 or O | as above; work softening is likely at this purity and strain `[derived from TM-LB2, PQF-IKE10]` |
| Cathode | to 0.015-0.080 mm | not stated; a doubled pass is possible below about 0.03 mm `[derived]` | 1A90, 1070A, 3003; O, H18, H22 | 3003 and 1070: temper tables only |

A light pass on partly annealed high-purity metal is outside what the tool's hardening laws were
set up for `[derived]`: the entry state is neither annealed nor fully hard.

---

## Part 2. Packaging and household

### 2.1 `pharma_blister_lidding`

**Q1.**
- IS 16011:2012 [PQF-IS16011 FT]: scope 20 to 40 µm, bare, coated or laminated. Bare blister foil
  is 20 to 25 µm and is "supplied in 'as rolled' condition without a final annealing treatment".
  Thickness ±8 %; referee thickness by weighing a 100 x 100 mm piece (thickness in mm = mass in g /
  27.1). Width ±0.5 mm below 1000 mm, ±1.0 mm above. Pinhole guideline (Table 1): 25 / 20 / 10 per
  m² at 20 / 25 / 30 µm; the count itself is by agreement. Freedom from "splits, slivers, wrinkles,
  ragged edges and oil staining". Rolling oils must not harm health, flavour, odour or appearance.
  Coated blister foil: heat-seal lacquer 4 to 6 or 6 to 8 g/m²; one side bright, one matt; sealing
  strength at least 500 g per 25 mm (4.9 N per 25 mm `[computed]`). Burst strength does not apply to
  blister foil.
- China, YBB00152002-2015 (catalogue): no pinholes above 0.3 mm, at most 1 per m² at 0.1 to 0.3 mm,
  burst ≥ 98 kPa, heat seal ≥ 7.0 N per 15 mm. A converter adds: wetting tension at least 32;
  a thickness deviation beyond 10 % changes the coat weight of lacquer and primer [PQF-SUNK VP].
- Strength: EN 546-2 H18 minima (catalogue). One plant's customer needed more than 168 N/mm² and
  accepted above 193 N/mm² [PQF-PTP10 VP]. Strength after the printing oven: 145 MPa or more wanted,
  from 235 MPa or more as rolled [PQF-CN101 EX].

**Q2.** Rolling makes most of this product's rejects, because it is not annealed: strength,
residual oil and wetting tension, bright/matt appearance, bright spots, pinholes and flatness all
leave the mill as they are. Statements and remedies are in section 0.5 [PQF-PTP10 VP]. Upstream:
Fe : Si at least 2.0, Fe 0.8 to 1.0 %, Si at most 0.6 %, Mn 0.02 to 0.05 % for strength; an Al-Fe-Mn
grade (Fe 1.0 to 1.2 %, Mn 0.25 to 0.40 %, Cu 0.08 to 0.12 %) for strength after the oven
[PQF-PTP10 VP; PQF-CN101 EX]. Downstream: corona treatment, printing, oven, lacquer.

**Q3.**
- Schedule A, 8011 [PQF-PTP10 VP]: 0.3 mm (H14) → 0.145 → 0.072 → 0.032 → 2 x 0.020 mm (H18): 52,
  50, 56 and 38 % `[computed]`. Passes 1 and 2 on a roughing mill (work-roll crown 0.09 mm, Ra
  0.3 µm); passes 3 and 4 on an intermediate mill (crown 0.10 mm, Ra 0.15 µm; 0.10 µm before the
  adhesion problem). Speeds 800 to 1200 m/min for passes 1 to 3; 400 to 450 m/min for the doubled
  pass.
- Schedule B, Al-Fe-Mn from hot band [PQF-CN101 EX]: 7 → 0.6 mm cold; anneal (three stages, 380 to
  440 °C soak); 0.6 → 0.3 mm; tension levelling, washing, trimming; 0.30 → 0.080 mm in two passes
  (mean 48 % `[computed]`) at tension stress 30 to 40 MPa, 500 to 800 m/min, 150 to 200 t; 0.080 →
  0.038 mm (53 %) at the same settings; doubling with oil spray matched to speed and width "to
  prevent bright spots"; 2 x 0.038 → 2 x 0.020 mm (47 %) at 40 to 50 MPa, 400 to 600 m/min, 150 to
  200 t.
- Mill type: four-high non-reversing foil mills are named [PQF-CN17M EX]. No six-high or tandem
  statement for this product.
- What limits the final speed: oil film thickness (residual oil), bite temperature (strength), and
  slip between the sheets (bright spots) [PQF-PTP10 VP].

**Q4.** Finding 7. In addition: "at high rolling speed the temperature of the roll bite rises
sharply ... an annealing effect ... lowers the tensile strength of the finished foil" (speeds of
cold passes 950 / 850 / 550 / 360 m/min against 1000 / 900 / 600 / 370 m/min; no strength values)
[PQF-CN17M EX]. A lower final-pass reduction is recommended for hard foil to lower speed, bite
temperature and film thickness, and it "makes work hardening more evident" [PQF-PTP10 VP]; no
number.

**Q5.** Exit gauges 300 → 145 → 72 → 32 µm single, then doubled to 20 µm (also 25, 30 µm). The
doubled pass is outside the tool. 8011 / 8011A, 1200, 8079, Al-Fe-Mn; H18. Flow stress: 8011 end
points (stock H14 at 0.3 mm; 168 to 193 N/mm² at 20 µm [PQF-PTP10 VP]; to 280 MPa under roll bonding
[PQF-ARB AB]).

### 2.2 `pharma_cold_form_foil`

**Q1.** No standard specific to cold-form base foil was found; EN 546-2 (8021B-O above 40 to 90 µm:
75 to 110 MPa, A ≥ 12 %) and the laminate data sheets remain the basis [PK-S9; PK-S19]. Vendor
values for the bare foil: 80 to 100 MPa, elongation ≥ 20 %, thickness tolerance "less than 3 %" or
±5 %, "no pinholes", surface "free from scratches, rolling bands, wrinkles", wettability class A
[PQF-COLDV VP]. For the laminate (OPA 25 / Al 45 / PVC 100 µm): burst ≥ 350 kPa and dome height
≥ 27 mm [PQF-COLDV VP]. IS 16011 does not cover it (it stops at 40 µm; its pinhole guideline gives
5 per m² above 40 µm) [PQF-IS16011 FT].

**Q2 to Q4.** As pouch foil (section 1.3): the same alloys, temper and forming demand. No source
specific to cold-form foil gives a rolling sensitivity. Grain size against gauge: elongation and
strength fall strongly when the grain exceeds one fifth of the gauge [P4-EKS94].

**Q5.** 45 to 60 µm, O; 8021 / 8021B, 8079, 8011. Listed bright/matt by one producer [PK-S18], so
the final pass is probably doubled (2 x 90-120 → 2 x 45-60 µm `[derived]`); another producer offers
12 to 60 µm in either finish [PQF-UACJF VP]. Flow stress as section 1.3.

### 2.3 `pharma_strip_pack_foil`

**Q1.** IS 16011:2012 [PQF-IS16011 FT]: bare strip-pack foil is 30 to 40 µm, "supplied in fully
annealed condition"; the pharma laminate is the same foil with 35 g/m² LDPE and a primer or print.
- thickness ±8 % (foil, and foil plus laminate); width ±0.5 / ±1.0 mm;
- pinhole guideline 10 per m² at 30 µm, 5 per m² above 40 µm (the 40 µm row is printed "> 0.040");
- burst strength minimum, bare foil: 1.4 / 1.7 / 2.0 / 2.6 kg/cm² at 20 / 25 / 30 / 40 µm (137 /
  167 / 196 / 255 kPa `[computed]`); laminated: 2.2 / 2.8 kg/cm² at 30 / 40 µm (216 / 275 kPa);
- peel strength of the laminate at least 250 g per 25 mm; sealing strength at least 500 g per
  25 mm;
- surface: bright/matt or both bright, as ordered;
- sampling: 5 rolls of up to 15, no defective allowed (Table 7).
The catalogue's converter values (1.5 / 1.9-2.3 / 2.5-2.8 kg/cm² at 25 / 30 / 40 µm) sit at or
above the standard's minima.

**Q2.** Burst strength of annealed foil depends on "alloy, gauge, process history and method of
test" [PQF-EN5464 EX]; a heat-seal coating "does not add significantly" to it [PK-S26, EX here].
Its rolling share is the gauge and the holes; the rest is the anneal. No source separates them.

**Q3, Q4.** Nothing found for 25 to 40 µm soft pharma foil. Terms: "strip pack foil rolling
schedule", "药用铝箔 软态 30μm 轧制道次".

**Q5.** 20 to 50 µm, O; 8011, 1200. Either single or doubled (finding 5). Flow stress: 8011 and
1200 as elsewhere.

### 2.4 `dairy_lidding_foil`

**Q1.** No standard found; EN 546-4 excludes lacquered and embossed products. Vendor
specifications only [PQF-DAIRYV VP], and they disagree: gauge 30 to 50 µm (30, 33, 37, 38, 40, 45,
50 µm); 8011, 8021, 8079, 1235 or 3003; O, or H14 / H16 "for crisp die-cutting", or H22 / H24;
thickness ±5 %; pinholes at most 1 per m² above 0.2 mm, or at most 0.2 per m²; wetting tension 32
to 34 dyn; residual oil at most 2.0 mg/dm² (as printed; attributed to GB/T 3198); heat-seal strength
≥ 2.5 N per 15 mm or 6 to 10 N per 15 mm by source; peel 3.5 to 7.5 N per 15 mm. Embossing raises
stiffness and lets cut lids separate [PK-S26, EX here].

**Q2 to Q4.** Nothing published on which rolling value drives lid curl, die-cutting or embossing
response. Terms: "yoghurt lidding aluminium foil die-cut lids curl", "lid foil embossing temper".

**Q5.** 28 to 50 µm; O or half-hard; 8011, 8079, 1200. Single or doubled not stated; one vendor
offers both bright finishes. A half-hard lid needs a controlled last reduction or a partial anneal
`[derived]`; no source says which is used.

### 2.5 `household_foil` and `household_foil_heavy_duty` (grouped: same rejects, different gauge)

**Q1.**
- EN 546-4: consumer foil (10 to 24 µm) is tested for wettability, stickiness (at most 2 m) and
  burst (by agreement, no value) [PQF-EN5464 EX]. No pinhole test applies to consumer foil.
- Dead fold: "foil that can be folded 180° back upon itself with no spring back"; given by the
  final anneal [PQF-WO99 EX]. No test standard was found. Embossing improves it [PK-S26, EX here].
- Strength targets of a high-strength household foil at 15 µm (0.0006 in): yield at least 89.6 MPa,
  tensile at least 103.4 MPa, Mullen burst at least 89.6 kPa [PQF-WO99 EX]. The Mullen rating is the
  hydraulic burst pressure and is "a standard measure of strength and formability" there.
- Gauge: "a typical final gauge for household foil is 0.0015 cm" (15 µm); range 7.6 to 25 µm
  [PQF-WO99 EX]. This is a North American source; it gives no separate heavy-duty gauge.

**Q2.** Dead fold, wettability and stickiness: final anneal (325 to 450 °C conventional; 250 to
325 °C in the patent, matched to an interanneal at 200 to 260 °C that keeps Mn in solution)
[PQF-WO99 EX]; slow anneal at 240 to 280 °C in [PK-S1]. Strength and burst: composition (Mn 0.05 to
0.15 %), interanneal, final anneal, gauge. Rolling: gauge (areal weight is what the buyer pays for),
holes, lustre and the matt-side defects of the doubled pass [PK-S1; PK-S7]. Rolling recovery of the
route is about 80 % [PQF-WO99 EX].

**Q3.** The catalogue's schedule (PK-S2: 450 → 215 → 100 → 47 → 23 → 2 x 10.5 µm, doubled pass at
600 m/min) stays the only one. Route statements added: 8006 from DC ingot, hot band 2 to 3.8 mm,
interanneal at 0.05 to 0.5 mm, 80 to 99 % reduction after it; continuous-cast 1100, 1200, 8111, 8015
with one interanneal after one to three cold passes [PQF-WO99 EX]. One 8006 trial: exit
gauges 215, 116, 55 µm on the first mill, then two doubled passes to 27 and 13 µm [PK-S2,
search extract here]. Last-pass speed limit for lustre about 600 m/min [PK-S1].

**Q4.** None found for household foil.

**Q5.** 10 to 16 µm and 18 to 25 µm, O; 8011, 8006, 1235, 8079, 8111. Doubled final pass (from 2 x
20-50 µm). Flow stress: 8006 five points to 97 % [PQF-JMMM EX]; 8011 and 1235 end points.

### 2.6 `converter_foil` and `cigarette_liner_foil` (grouped: same gauge band, same doubled pass; the liner has its own standard)

**Q1.**
- Cigarette liner, YS/T 846-2012 [PQF-YST846 EX; replaced by YS/T 846-2025 on 2025-11-01]: 1235,
  1145, 8011, 8111, 8021, 8079; O; 6.0 to 9.0 µm; width below 1700 mm.
  - local thickness ±5 %; lot average ±5 / 4 / 3 % for up to 3 t / 3 to 10 t / above 10 t; average
    thickness from net mass, length, width and density; width ±1 mm up to 1200 mm, ±2 mm above;
  - stickiness (unwinding length) at most 1.0 m up to 1000 mm width, 1.5 m above;
  - brush-water class A up to 1000 mm width, A or B above; no oil spots;
  - splices: ultrasonic weld or heat-resistant tape, marked; count limited by coil diameter;
    spacing at least 1000 m;
  - one bright and one matt side, bright side outward; surface colour by agreement when the foil
    is to be coated gold;
  - no corrosion, roll marks, scuffs, scratches, oil spots, dents, wrinkles or obvious colour
    difference; edges without burr; coil wound tight (no slip between laps under hand force);
  - the tensile and pinhole tables (Tables 5 to 7) were not in the extract.
  - A test-equipment vendor says of the 2025 edition: pinhole diameter at most 0.2 mm; 1000 per m²
    allowed below 6 µm and 150 per m² for 7.5 to 9 µm [PQF-YST846V VP].
  - One producer: 6 to 6.5 µm, Rm ≥ 75 MPa, A ≥ 1 %, pinholes at most 500 at 6 µm and 300 at 6.3 to
    6.5 µm (printed "/mm²", read as per m²), class A, weld strength at least 80 % of the foil
    [PQF-CIGV VP].
- Converter foil: EN 546-4 group "light gauge converter" (section 0.1): pinholes, roll holes,
  wettability and stickiness apply, all by agreement. GB/T 22647-2008 numbers in section 0.4. The
  GB/T 3198 pinhole table and vendor counts are in the catalogue.

**Q2.** Catalogue and the Phase 4 literature report cover this group (PK-S16; Part 3 and 4). Added
here: section 0.5 (pinholes against speed, matt roughness, particle refinement); on-line stroboscope
inspection for scratches and roll marks in a liner-foil plant, with "surface, flatness and gauge
stability" named as the difficult items [PQF-STD26 VP].

**Q3.** One more doubled-pass record [PQF-CN102 EX], "double-zero" foil to 5 µm: 0.3 → 0.14 → 0.07
→ 0.038 mm (roughing; 53, 50, 46 % `[computed]`), 0.038 → 0.013 mm (intermediate; printed as one
step, 66 % `[computed]`, probably two passes), doubling, intermediate anneal, oil wash at the entry,
then 2 x 0.013 → 2 x 0.005 mm at 550 to 750 m/min, 2600 to 3000 kN, front tension 40 N/mm², back
tension 50 to 55 N/mm², oil raised to 50 to 55 °C. The reduction is printed as 51.8 %; the gauges
give 61.5 % `[computed]`; one of the two is wrong as printed. Oil: base oil 92.1 % with 7 % and
0.9 % additives in passes 1 to 3, 94.2 % with 3.8 % and 2 % in passes 4 and 5; viscosity 2.044 mm²/s
(roughing) and 1.948 mm²/s (finishing); filter fineness 5 to 6 µm and 3 µm. Result: 60 to 90 MPa,
elongation above 1.5 %, yield 86.82 %.

**Q4.** Nothing beyond the Phase 4 report, Part 4.

**Q5.** 5.5 to 9 µm, O; doubled final pass from 2 x 13 to 2 x 14 µm (outside the tool); single
passes down to 13 to 14 µm are inside it by gauge. 1235, 1145, 1200, 8079, 8011, 8111, 8021. Flow
stress: 8079 flat between strain 1.5 and 4.2, annealed 6.5 µm foil 71 MPa tensile and 55 MPa yield,
elongation 1.2 % as rolled and 2.3 % annealed [PK-S3, read further here, EX]; 1235 quasi-static
yield 164.63 MPa for cold-rolled sheet and a Johnson-Cook fit [PQF-KAN25 AB].

### 2.7 `container_foil_wrinkle_wall`, `container_foil_smooth_wall`, `container_foil_retortable` (grouped: one set of standards; the three differ in alloy, temper and gauge)

**Q1.**
- EN 546-2 Table 2 (section 0.2) is the property basis. Note what it does not hold: 8006 has
  values for O and H24 only; 8150, 8026 and 3305 (catalogue alloys for smooth-wall and retortable
  foil) are not in the table as read.
- EN 546-4: only the Erichsen test applies, by agreement (section 0.1). No earing test.
- EN 16773:2016 exists: a guideline for foil stock for semi-rigid food containers. Its contents
  list covers selection of pre-lubrication oils, smell evaluation of the strip and a cleanliness
  level by a rub test [PQF-EN16773 EX, contents page only]. The limits were not read.
- GB/T 22649-2019 exists: container foil, bare and roll-coated. Its foreword lists local and
  average thickness, mechanical properties, a pinhole requirement for the base foil (new in 2019)
  and the oil amount on the surface with a test method (new in 2019) [PQF-GB22649 EX, foreword
  only]. The values were not read.
- Vendor values: lubricant 250 mg/m² per side on lacquered container foil of 90 µm plus 10 µm
  lacquer, in 3105-O, 8011-O, 8006-O and H24 [PQF-LACQ VP] (the catalogue has 100 to 900 mg/m²);
  3003-H24 135 to 155 MPa with about 12 % and 8006-H24 105 to 130 MPa with ≥ 5 %, thickness ±5 %,
  width ±1 mm [PQF-CONTV VP]. A need of at least 17 % elongation for 3003 foil of 0.06 to 0.08 mm
  that is punched continuously, against 5 to 10 % from the conventional route [PQF-CN1037 EX].
- Deep-drawn (smooth-wall) containers: the design balance is strength times elongation in both
  directions, plus yield strength for wall stiffness and strain hardening against necking
  [PQF-EP1902 EX]. No acceptance number.

**Q2.** Temper and formability come from the final (partial) anneal and the route before it:
batch anneal 250 to 300 °C for a partial anneal, 200 to 430 °C for 30 h or more in a two-stage
practice; interanneal or none; continuous casting gives fine intermetallics of 0.1 to 1.5 µm after
rolling, which set the annealing response [PQF-EP1902 EX]. For twin-roll cast 3003: a two-stage
anneal at 4.0 to 5.0 mm (400 to 450 °C, then 500 to 530 °C) lifts the final elongation from 5-10 %
to 20-30 % at 140 to 160 MPa [PQF-CN1037 EX]. Rolling gives gauge, flatness, surface cleanliness and
smell (rolling-oil residue), and the lubricant is applied after rolling. Earing: no source for
container foil was found; for can stock it is set by hot-band texture and cold reduction (strip
family, other report).

**Q3.** 3003 container foil: cast strip 6 to 7 mm → 4.0 to 5.0 mm, anneal → 0.2 to 0.5 mm → foil
rolled to 0.06 to 0.08 mm → anneal 280 to 300 °C [PQF-CN1037 EX]. Foil passes "with a gauge
reduction of 50 % or more for each pass"; an anneal at about 75 % reduction, at 600 to 1000 °F for
eight hours or more; container gauges 0.002 to 0.008 in (51 to 203 µm) [PQF-AFCMA VP]. No speed,
tension, force or roughness for a container-foil pass was found. Single sheet throughout.

**Q4.** The two-point anneal result above. Nothing from a rolling setting.

**Q5.**

| Product | Final gauge | Final pass | Alloy, temper | Flow stress |
|---|---|---|---|---|
| Wrinkle-wall | 33 to 160 µm | single | 8006, 8011, 3003, 3104, 8079; H22, H24 (8006: O, H24 in EN 546-2) | 8006 five points [PQF-JMMM EX]; 3003 temper table |
| Smooth-wall | 90 to 200 µm | single | 8006, 8150, 3005; H22, O | as above; 8150 and 3005 not found |
| Retortable | 70 to 120 µm | single | 8026, 3305; O | not found |

These are the foil products whose every pass the tool can cover by gauge and mode. Their rejects,
however, sit almost wholly in the anneal and in the lubrication step `[derived]`.

---

## Part 3. Matrix: product, reject class, limit, origin, drivers, tool today

"Tool today" is taken from Part 6 of `phase4-repo-and-framing.md` where the class is listed there:
*margin per pass*, *case pass only*, *rule only*, *nothing*; else *not listed*. "Input check" is
that report's wording for strength: the entered flow stress of the final pass against a standard
minimum, which exists for the battery standards only. "Doubled" marks a class that arises in a
doubled pass, which the tool does not model. Limits "by agreement" have no number in the standard.

| Product | Reject class | Acceptance limit (number, unit, standard) | Arises in | Driving process values | Read | Tool today |
|---|---|---|---|---|---|---|
| `battery_collector_foil` | Thickness and areal weight | ±2 % of nominal; ±1.0 g/m² (T/ZZB 1203-2019, 6.3). Catalogue: ±3 to ±5 % (GB/T 33143) | rolling, final pass decides | speed, tensions, entry gauge, gauge control | FT | case pass only (no tolerance check) |
| `battery_collector_foil` | Pinholes | none at ≥ 15 µm; ≤ 5 per m² below (T/ZZB 1203, 6.8); ≤ 3 per m² (provincial list) | upstream; opened in rolling | melt and oil filtration; cumulative reduction; speed | FT; EX | rule only (limit, no margin) |
| `battery_collector_foil` | Wetting tension | ≥ 30 mN/m below 12 µm, ≥ 32 mN/m from 12 µm (T/ZZB 1203, 6.4) | final pass, mill exit; slitter (corona); storage | oil additive level, oil carry-over, speed | FT | nothing |
| `battery_collector_foil` | Strength, elongation | 1070 / 1060 H18 ≥ 160 MPa, H19 ≥ 180 MPa, A100 ≥ 2.5 to 3.0 %; 1100 H18 ≥ 180, H19 ≥ 200 MPa, A ≥ 2.0 % (T/ZZB 1203, Table 3) | rolling: total reduction, coil temperature | reduction, speed, oil temperature, cooling time between passes | FT; EX | input check (final pass); coil temperature margin per pass |
| `battery_collector_foil` | Waves | edge, centre, quarter waves "not permitted"; wave height by class (GB/T 33143, 5.2.6) | final pass; slitting | roll camber, bending, cooling | EX | case pass only |
| `battery_collector_foil` | Slit edge | no V notch; notch ≤ 50 µm; dust ≤ 200 µm (T/ZZB 1203); burr ≤ 150 / 100 / 50 µm (GB/T 33143) | downstream (slitting) | none in rolling | FT; EX | nothing |
| `battery_collector_foil` | Splices | none (T/ZZB 1203, 6.5; GB/T 33143) | breaks in rolling; slitting | break rate | FT | nothing (no break model) |
| `battery_thick_collector_foil` | All classes | no standard above 20 µm found; vendor: 170 to 200 MPa, A ≥ 1.6 % | as collector foil `[derived]` | as collector foil | VP (BG-G35) | as collector foil |
| `battery_carbon_coated_base_foil` | Thickness of the base | bare-foil thickness table applies to the base (GB/T 33143, 5.2.1) | rolling | as collector foil | EX | case pass only |
| `battery_carbon_coated_base_foil` | Flatness | wave height ≤ 10 / 8 / 4 mm at 1.5 or 2.0 m roller spacing (GB/T 33143, Table 8, coated classes) | final pass; slitting; coating | camber, bending, cooling | EX | case pass only |
| `battery_carbon_coated_base_foil` | Surface for coating | no number in a standard; patent windows for Ra and residual oil [P4-US974] | final pass | work-roll Ra, oil | EX (P4) | nothing |
| `battery_pouch_laminate_foil` | Thickness | ±4 % local (GB/T 22648-2023) | rolling | speed, tension, entry gauge | EX | case pass only |
| `battery_pouch_laminate_foil` | Cupping | ≥ 6.5 mm, newer target ≥ 7.5 mm (patents; 20 mm punch). Standard value not read | upstream chemistry and anneals; final anneal; rolling only through softening in the coil | intermediate-anneal gauge and temperature; coil and oil temperature | EX; AB | not listed (coil temperature per pass exists) |
| `battery_pouch_laminate_foil` | Elongation | ≥ 16 to 20 % (patent targets); EN 546-2 8021B-O ≥ 12 % (above 40 to 90 µm) | as cupping | as cupping | EX | not listed (O temper) |
| `battery_pouch_laminate_foil` | Pinholes | ≤ 30 (ordinary), ≤ 20 (high) per m² (secondary summary of GB/T 22648) | upstream; opened above 38 % cumulative reduction | filtration of melt and oil; dust; reduction | EX (self-disclaimed); EX | rule only (gauge partly outside the tool's tables) |
| `battery_pouch_laminate_foil` | Bright-side roughness | Ra ≤ 0.100 µm across rolling direction, five positions (GB/T 22648, Table 12) | final pass | work-roll Ra, oil film | EX | nothing |
| `battery_pouch_laminate_foil` | Wettability | brush-water class A; contact angle ≤ 20° (recommended) | final anneal; oil going in | oil amount and viscosity | EX | nothing |
| `battery_pouch_laminate_foil` | Splices | none | breaks in rolling and separating | break rate | EX | nothing |
| `battery_pouch_laminate_foil` | Stripes, colour difference, bright spots | none "obvious" on the one-side-bright face | hot rolling (stripes); doubled pass (bright spots) | doubling oil, roll match | EX | nothing (doubled) |
| `battery_tab_foil` | Strength, elongation, bends | Rm 80 to 90 MPa; A ≥ 35 % (power), ≥ 25 % (digital); ≥ 8 or 10 bends of 180° (one patent) | final anneal; cold reduction before it | total reduction above 80 % | EX | not listed |
| `battery_tab_foil` | Slit burr | below 0.1 mm (patent) | downstream (slitting) | strength of the strip | EX | nothing |
| `battery_tab_foil` | Surface, wetting | Ra 0.15 to 0.30 µm as rolled; ≥ 35 dyn (patent) | last cold passes; cleaning; anneal | work-roll Ra; cleaner | EX | nothing |
| `battery_tab_foil` | Resistivity | ≤ 2.8 x 10⁻⁸ Ω·m (patent); ≥ 58 to 61 % IACS (vendor) | upstream (purity) | none in rolling | EX; VP | not listed |
| `capacitor_anode_foil_high_voltage` | Cube texture | ≥ 90 % above 85 to 100 µm; ≥ 95 % above 100 to 150 µm (GB/T 3615-2016, 3.7) | upstream; last pass and the anneal before it; final anneal | last-pass reduction 18 to 35 %; number of passes; hot finish temperature | EX; AB | not listed |
| `capacitor_anode_foil_high_voltage` | Thickness | ±3 % above 50 µm; ±5 % at 15 to 50 µm (GB/T 3615, Table 2) | rolling | speed, tension, entry gauge | EX | case pass only |
| `capacitor_anode_foil_high_voltage` | Surface (etch sites) | no rolling oil adhering, no pressed-in particles, no oil spots (GB/T 3615, 3.9); roll marks "slight" (works standard) | every pass; pick-up from hot rolling; washing after the last pass | roll surface, oil cleanliness, wash | EX | rule only (roll marks); nothing (oil) |
| `capacitor_anode_foil_low_voltage` | Corrosion rate | ≤ 0.8 % for H18 (GB/T 3615, 3.8) | upstream (purity); total cold reduction | 98.8 % total reduction without anneal | EX; AB | not listed |
| `capacitor_anode_foil_low_voltage` | Thickness | ±3 % above 50 µm (GB/T 3615) | rolling | as above | EX | case pass only |
| `capacitor_anode_foil_low_voltage` | Surface residues | no rolling oil adhering (GB/T 3615, 3.9) | final pass; pickling downstream | oil, roll surface | EX | nothing |
| `capacitor_cathode_foil` | Thickness | ±5 % at 15 to 50 µm; ±3 % above (GB/T 3615) | rolling | as above | EX | case pass only |
| `capacitor_cathode_foil` | Strength | 1A90-H22 60 to 90 MPa; 1A90-H18 above 150 MPa; 3003-H18 above 185 MPa (GB/T 3615, partly legible) | H18: total reduction; H22: anneal | reduction after the last anneal | EX | not listed (input check covers battery standards only) |
| `capacitor_cathode_foil` | Pinholes | requirement deleted in GB/T 3615-2016 | n/a | n/a | EX | rule only (no table for this product) |
| `pharma_blister_lidding` | Thickness | ±8 %, referee by weighing (IS 16011, 11 and 13.1; EN 546-3) | rolling, including the doubled pass | speed, tension; equal gauge of the two sheets | FT | case pass only; doubled |
| `pharma_blister_lidding` | Pinholes | guideline 25 / 20 / 10 per m² at 20 / 25 / 30 µm (IS 16011, Table 1); none above 0.3 mm and ≤ 1 per m² at 0.1 to 0.3 mm (YBB) | upstream; doubled pass (bright spots grow into holes) | doubling oil, roll roughness and diameter match, sheet gauge match, speed | FT; VP | rule only; doubled |
| `pharma_blister_lidding` | Strength as rolled | ≥ 160 MPa 8011A-H18 (EN 546-2); customers 168 to 193 N/mm²; ≥ 145 MPa after a 200 to 230 °C oven | rolling: bite heat at speed, reduction of the last pass; chemistry | final speed (400 to 600 m/min), reduction | EX; VP | input check; coil temperature per pass; doubled |
| `pharma_blister_lidding` | Heat-seal strength | ≥ 7.0 N per 15 mm (YBB); ≥ 500 g per 25 mm (IS 16011, Table 6) | final-pass surface and residual oil; lacquer downstream | work-roll Ra (0.10 → 0.15 µm), oil carry-over | FT; VP | nothing |
| `pharma_blister_lidding` | Wetting tension, residual oil | ≥ 32 (converter); 34 mN/m reached as rolled | final pass, mill exit | speed, force, oil pressure, temperature and additive, roll wipers | VP | nothing |
| `pharma_blister_lidding` | Bright spots, gloss difference | visual; none on the matt side | doubled pass | doubling oil amount and evenness, roll match, speed | VP; PK-S7 | nothing (doubled) |
| `pharma_blister_lidding` | Flatness for printing | no number; target curve 25 → 18 I-units in the mill | last passes | target curve, sprays | VP | case pass only |
| `pharma_blister_lidding` | Splits, slivers, wrinkles, ragged edges, oil staining | none (IS 16011, clause 6) | rolling; slitting | edge condition, tension, oil | FT | rule only |
| `pharma_cold_form_foil` | Thickness | 45 ± 3.6 µm (catalogue); ±3 to ±5 % (vendors) | rolling | as above | VP | case pass only |
| `pharma_cold_form_foil` | Elongation, forming | A ≥ 12 % (EN 546-2, 8021B-O, above 40 to 90 µm); vendors ≥ 20 % | upstream; final anneal; grain below one fifth of the gauge | none published for rolling | EX; VP | not listed |
| `pharma_cold_form_foil` | Pinholes | "none" (vendors); 5 per m² above 40 µm (IS 16011 guideline, outside its scope) | upstream; rolling | as pouch foil | VP; FT | rule only (gauge above the tool's tables) |
| `pharma_cold_form_foil` | Surface | free from scratches, rolling bands, wrinkles (vendor); wettability A | rolling; anneal | roll surface; anneal | VP | rule only; nothing (wettability) |
| `pharma_strip_pack_foil` | Thickness | ±8 % (IS 16011, 13.1) | rolling | as above | FT | case pass only |
| `pharma_strip_pack_foil` | Burst strength | ≥ 137 / 167 / 196 / 255 kPa at 20 / 25 / 30 / 40 µm (IS 16011, Table 4: 1.4 / 1.7 / 2.0 / 2.6 kg/cm²) | gauge from rolling; the rest from the final anneal and alloy | gauge | FT | not listed |
| `pharma_strip_pack_foil` | Pinholes | guideline 10 per m² at 30 µm, 5 per m² above 40 µm (IS 16011); "nil" (converters) | upstream; rolling | as above | FT; VP | rule only |
| `pharma_strip_pack_foil` | Peel and seal of the laminate | ≥ 250 g per 25 mm; ≥ 500 g per 25 mm (IS 16011, Tables 5, 6) | downstream | none in rolling | FT | not listed |
| `dairy_lidding_foil` | Thickness | ±5 % (vendor) or ±8 % (catalogue) | rolling | as above | VP | case pass only |
| `dairy_lidding_foil` | Pinholes | ≤ 1 per m² above 0.2 mm, or ≤ 0.2 per m² (vendors) | upstream; rolling | as above | VP | rule only |
| `dairy_lidding_foil` | Residual oil, wetting | ≤ 2.0 mg/dm² as printed; 32 to 34 dyn (vendors) | final anneal; final pass if half-hard | oil | VP | nothing |
| `dairy_lidding_foil` | Heat seal, peel | ≥ 2.5 or 6 to 10 N per 15 mm; peel 3.5 to 7.5 N per 15 mm (vendors) | downstream (lacquer) | none in rolling | VP | not listed |
| `dairy_lidding_foil` | Temper for die-cutting | O, or H14 to H24 (vendors); no number | anneal or last reduction | not published | VP | not listed |
| `household_foil`, `household_foil_heavy_duty` | Stickiness | hanging length ≤ 2 m (EN 546-4, 7.3) | final anneal; oil taken in | oil amount and viscosity, coil tightness | EX | nothing |
| `household_foil`, `household_foil_heavy_duty` | Burst strength | by agreement (EN 546-4, 8); ≥ 89.6 kPa at 15 µm (patent target) | gauge; alloy; anneals | gauge | EX | not listed |
| `household_foil`, `household_foil_heavy_duty` | Dead fold | 180° fold without spring-back; no test standard | final anneal | none in rolling | EX | not listed |
| `household_foil`, `household_foil_heavy_duty` | Wettability | index A to C acceptable; level by agreement (EN 546-4, 6) | final anneal | oil | EX | nothing |
| `household_foil`, `household_foil_heavy_duty` | Thickness | ±8 % spot, ±8 / 6 / 4 % lot average (EN 546-3, catalogue) | rolling, including the doubled pass | speed, tension | PK-S10 | case pass only; doubled |
| `household_foil`, `household_foil_heavy_duty` | Lustre, broken matt, gloss difference | visual | doubled pass | speed (about 600 m/min for lustre), doubling oil | PK-S1; PK-S7 | nothing (doubled) |
| `household_foil`, `household_foil_heavy_duty` | Strength | 8011A-O 55 to 115 MPa, 8006-O 85 to 140 MPa at 10 to 25 µm (EN 546-2, Table 1) | final anneal | none in rolling | EX | not listed (O temper) |
| `converter_foil` | Pinholes | by agreement (EN 546-4, 5.3); GB/T 3198 table in the catalogue | upstream; doubled pass | filtration; matt-side roughness; speed; particle refinement by reduction | EX; AB | rule only; doubled |
| `converter_foil` | Roll holes | above 0.2 mm and periodic; by agreement (EN 546-4, 3.2, 5.3) | any pass after roll damage | roll surface, breaks | EX | not listed (a roll-pitch rule exists) |
| `converter_foil` | Stickiness, wettability | ≤ 2 m; A to C (EN 546-4) | final anneal | oil | EX | nothing |
| `converter_foil` | Thickness | ±8 % (EN 546-3); ±5 % local (GB/T 22647-2008) | rolling | speed and tension (PK-S16) | PK-S10; EX | case pass only; doubled |
| `converter_foil` | Elongation | above 1.0 % at 6 to 9 µm, above 1.5 % at 9 to 12 µm (GB/T 22647-2008) | final anneal; gauge; grain | gauge | EX | not listed |
| `cigarette_liner_foil` | Thickness | ±5 % local; ±5 / 4 / 3 % average (YS/T 846-2012, 3.3.1) | rolling | as converter foil | EX | case pass only; doubled |
| `cigarette_liner_foil` | Pinholes | table not read; ≤ 500 (6 µm), ≤ 300 (6.3 to 6.5 µm) per m² (producer); 2025 edition 1000 below 6 µm and 150 at 7.5 to 9 µm (vendor summary) | upstream; doubled pass | as converter foil | VP | rule only; doubled |
| `cigarette_liner_foil` | Stickiness | ≤ 1.0 m up to 1000 mm width; ≤ 1.5 m above (YS/T 846-2012, Table 8) | final anneal | oil | EX | nothing |
| `cigarette_liner_foil` | Wettability, oil spots | brush-water A (A or B above 1000 mm); no oil spots (YS/T 846-2012, 3.7) | final anneal | oil | EX | nothing |
| `cigarette_liner_foil` | Splices | count by coil diameter; spacing ≥ 1000 m (YS/T 846-2012, 3.8) | breaks in rolling and separating | break rate | EX | nothing (no break model) |
| `cigarette_liner_foil` | Surface | no roll marks, scratches, wrinkles, obvious colour difference (YS/T 846-2012, 3.11) | rolling; separating | roll surface | EX | rule only |
| `container_foil_wrinkle_wall`, `container_foil_smooth_wall`, `container_foil_retortable` | Strength and elongation by temper | EN 546-2, Table 2, e.g. 8011A-H22 90 to 150 MPa and A 2 to 6 %; 8006-H24 110 to 170 MPa and A 3 to 7 %; 3003-H24 145 to 185 MPa and A 6 to 9 % | final partial anneal; route before it | cold reduction after the last anneal | EX | not listed |
| same three | Erichsen cupping | by agreement (EN 546-4, 9; EN ISO 20482) | anneal, grain, gauge | none published | EX | not listed |
| same three | Thickness | ±6 % single-rolled (EN 546-3, catalogue); ±5 % (vendor) | rolling, single passes | speed, tension, load | PK-S10; VP | case pass only |
| same three | Surface lubricant, cleanliness, smell | 250 mg/m² per side (vendor); 100 to 900 mg/m² (catalogue); rub test and smell test of EN 16773 (limits not read) | downstream (lubrication); rolling-oil residue | oil | VP; EX | nothing |
| same three | Earing | no number found for container foil | hot-band texture, cold reduction `[derived from the strip family]` | reduction after the last anneal | none | not listed |
| same three | Flatness | no number found | rolling | camber, bending, cooling | none | case pass only |
| `container_foil_smooth_wall` | Deep-draw balance | strength times elongation in both directions; no acceptance number | anneal | none in rolling | EX | not listed |
| `container_foil_retortable` | Any | nothing found beyond gauge, alloy, temper | n/a | n/a | none | n/a |

---

## Part 4. Looked for and not found

Search terms are given so that the search can be repeated. Bibliographic and technical terms only.

1. **A standard for thick collector foil above 20 µm, for carbon-coated base foil, or for tab
   foil.** Terms: "电池极耳用铝带 铝箔 标准 技术要求", "涂碳铝箔 标准 基材", "thick current collector
   aluminium foil standard 25 30 µm". Only GB/T 33143 (coated classes), one group standard (10 to
   16 µm) and one process patent.
2. **The tables of GB/T 22648-2023** (tensile, cupping, pinholes, stickiness) in readable form.
   Two more text copies were tried; the tables are garbled in both.
3. **Tables 5 to 7 of YS/T 846-2012** (tensile, pinholes) and the text of YS/T 846-2025.
4. **The limits of EN 16773:2016 and the values of GB/T 22649-2019** (container foil). Contents
   and foreword only.
5. **JIS H 4170** (high-purity aluminium foil) and any JIS text with tensile or pinhole numbers
   for foil. Terms: "JIS H 4160 aluminium and aluminium alloy foils thickness tolerance pinholes".
6. **A numeric flatness limit for finished packaging or capacitor foil.** Only in-mill targets.
7. **A dead-fold test standard or acceptance value.** Terms: "dead fold aluminium foil test".
   A definition in one patent only.
8. **Earing limits or test for container foil.** Terms: "smoothwall aluminium foil container
   stock earing requirements".
9. **Speeds, tensions, forces or roll roughness for capacitor-foil, tab-foil, pouch-foil (below
   0.2 mm), cold-form, strip-pack, dairy or container-foil passes.** Terms as in the product
   sections. Gauges and anneals only.
10. **Whether pouch foil and cold-form foil are doubled at 35 to 60 µm** in a primary source.
    Inferred from "one-side-bright" and "bright/matt" only.
11. **A quantified link from a rolling setting to cupping, burst, stickiness, cube texture
    (beyond the last-pass reduction window) or lid curl.**
12. **Pinhole count against rolling speed, tension or matt-side roughness as numbers.** One
    abstract gives signs.
13. **Hardening curves to foil strains for 8021, 1235, 1145, 3003 foil stock and 1A99.** Terms:
    "work hardening curve cold rolling reduction tensile strength AA8011 AA8079 AA8021 AA8006 foil
    stock", "high purity aluminium 99.99 % cold rolling work softening flow stress large strain".
14. **Rejects and requirements specific to retortable container foil** (8026, 3305).
15. **ASTM B479 or B373 beyond what the catalogue holds.** Not searched again.

Not opened in this session: the full PDFs behind the Chinese standard mirrors (previews only);
EN standards other than through previews and document mirrors.

---

## Part 5. Where this reading contradicts or qualifies the repository's catalogue

All in `docs/thin-gauge-products.md`.

1. **"What was not found", collector foil: "JIS H 4160 lists 1N30, 1085, 1100, 3003, 8021 and 8079
   in O and H18 (the researcher's memory only, unverified)" and "EN 546-3 tolerance values and JIS
   H 4160 content".** The 1994 text was read: the list is right and short by three alloys (1070,
   1050, 3004 are also listed). The standard holds ±10 % thickness, no tensile table and no pinhole
   number [PQF-JIS4160 FT].
2. **"What was not found", heavy-duty household foil: "EN 546-4 burst and stickiness acceptance
   values".** The standard was read to its end: it has no burst value (and says no test standard
   exists); stickiness is limited to a hanging length of 2 m [PQF-EN5464 EX].
3. **"Disagreements", low-voltage anode foil: "GB/T 3615 low-voltage anode gauge: 0.015–0.080 mm
   in one summary, 0.050–0.150 mm in another."** Three text copies of the standard print 0.050 to
   0.150 mm for low-voltage anode foil; 0.015 to 0.080 mm is the cathode row [BF-S36 and PQF-GB3615,
   EX; tables flattened]. The first summary appears to have shifted the row `[derived]`.
4. **Container foil, wrinkle-wall: tempers "H21, H22, H24" with 8006 as first alloy.** EN 546-2
   Table 2 as read here has no H21 column and gives 8006 values for O and H24 only (H22, H26, H18
   are dashes) [PQF-EN5462 EX]. A qualification of a vendor statement, not an error of the
   catalogue.
5. **Household foil caveat: 8006-O "Rm 85–140 MPa in its summary table and ... '80–140 MPa' in its
   alloy notes".** Table 1 as read: 80 to 135 MPa for 6 to 10 µm and 85 to 140 MPa for 10 to 25 µm.
   "80 to 140" is in neither band [PQF-EN5462 EX].
6. **Pharma blister lidding: "Pinholes: 0 per m² at 25–30 µm; ≤10 per m² at 20 µm" (vendors).**
   The Indian standard's guideline is looser: 25, 20 and 10 per m² at 20, 25 and 30 µm
   [PQF-IS16011 FT]. A disagreement between sources, to be carried.
7. **Pharma strip-pack foil: "Final gauge: 20–50 µm".** IS 16011 defines strip-pack foil as 30 to
   40 µm and blister foil as 20 to 25 µm [PQF-IS16011 FT]. A qualification.
8. **Battery tab foil: "Final gauge: 30–100 µm".** A process patent treats tab material as strip
   of 0.1 to 0.4 mm (0.100 to 0.150 mm digital, 0.3 to 0.4 mm power) [PQF-TAB22 EX]. Both exist.
9. **General reference, flatness: "no numeric foil limit found".** Still true for finished
   packaging foil. Two in-mill numbers are added (section 0.4).
10. **Recipe rule tables (pinholes).** They hold GB/T 3198, GB/T 33143 and T/ZZB 2638. Three more
    tables with numbers exist: IS 16011 (20 to above 40 µm), T/ZZB 1203 (10 to 16 µm) and, unread,
    YS/T 846 (6 to 9 µm). An addition, not a contradiction.

Nothing read here contradicts a number of the catalogue's quality-requirement entries.

---

## Sources

### Existing sources read further here

| id | Reference | Read here |
|---|---|---|
| PK-S11 | EN 546-4:2006 | see PQF-EN5464 |
| PK-S9 | EN 546-2:2006 | see PQF-EN5462 |
| BF-S36 | GB/T 3615-2016, text mirror https://www.guifanku.com/911932.html | EX: foreword, clauses 1 to 3.9, Tables 1, 2, 6 legible; Tables 4, 5 partly |
| BF-S29, BF-S30 | GB/T 22648-2023, mirrors https://www.duodown.com/biaozhun/2164044.html , https://www.guifanku.com/784986.html ; summary https://m.antpedia.com/standard/1936982121-10.html | EX: foreword, clauses 1 to 7.1, Tables 1, 2, 10 to 13 partly; summary as before |
| BF-S1 | GB/T 33143-2022, mirror https://www.duodown.com/biaozhun/2046559.html | EX: foreword, clauses 1 to 5.3 (classes, burr, waves, wave-height table) |
| BF-S32 | CN106011708, heat treatment of 8021 foil for flexible packaging, https://www.xjishu.com/zhuanli/24/CN106011708.html | EX: summary, examples 1 to 5, comparative examples |
| BF-S33 | 8021 alloy and pouch-foil stock method, https://www.xjishu.com/zhuanli/24/202511388492.html | EX: summary and claims |
| PK-S2 | US 2004/0088840 A1, https://patents.justia.com/patent/20040088840 | one sentence of a search extract (8006 trial gauges) |
| PK-S3 | Can, Arikan, Çınar (2016) Mater. Tehnol. 50:861, https://doi.org/10.17222/mit.2015.134 | EX: abstract, material, mechanical properties, conclusions |
| PK-S26 | Kerry, "Aluminium foil packaging" (book chapter) | EX: sections 9.6, 9.7 |
| TM-LB15 | Zhang, Chen, Fan, Chen, Xiao (2025) Coatings 15:472, https://www.mdpi.com/2079-6412/15/4/472 | EX: abstract, methods, sections 3.2, Tables 6, 7, filtration result |
| TM-LB16 | TMS abstract, Fe-particle evolution to ultra-light gauge foil | AB, as before |
| Others cited unchanged | PK-S1, PK-S7, PK-S10, PK-S12, PK-S16, PK-S18, PK-S19, BF-S38, BG-G34, BG-G35, PT-T1, PT-T2, SS-S74, TM-LB1, TM-LB2, TM-LB5, TM-LB18, P4-EKS94, P4-US974 | not re-read |

### New sources

| id | Reference | URL or DOI | Read |
|---|---|---|---|
| PQF-EN5464 | EN 546-4:2006, Aluminium and aluminium alloys, Foil, Part 4: Special property requirements (CEN); British Standard copy | https://pdfcoffee.com/bs-en-00546-4-2006-pdf-free.html ; preview https://preview.sist.si/sist-preview/24066/c2c3207c4f6f4237a44395ee49086090/SIST-EN-546-4-2007.pdf | EX: reader text of clauses 1 to 9 and Table 1; figures not seen |
| PQF-EN5462 | EN 546-2:2006, Part 2: Mechanical properties (CEN); document mirror | http://m.mydoc123.com/d-712371.html | EX: clauses 1 to 5, Tables 1 and 2 as flattened text, Annex A |
| PQF-JIS4160 | JIS H 4160:1994, Aluminium and aluminium alloy foils (JSA; amended 2006) | https://kikakurui.com/h4/H4160-2006-01.html ; https://jis.eomec.com/jish41601994 | FT: reader text of pages 1 to 5 of 6 (clauses 1 to 8, Tables 1 to 6) |
| PQF-IS16011 | IS 16011:2012, Aluminium and aluminium alloy foil for pharmaceutical packaging, Specification (Bureau of Indian Standards) | https://law.resource.org/pub/in/bis/S10/is.16011.2012.pdf | FT: all clauses 1 to 18, Tables 1 to 7 (PDF in `downloads/is16011/`) |
| PQF-GB3615 | GB/T 3615-2016, Aluminium foils for electrolytic capacitor, two more text copies | https://www.gb-gbt.com/PDF/Chinese.aspx/GBT3615-2016 ; https://www.chinesestandard.net/PDF/English.aspx/GBT3615-2016 | EX: foreword, clauses 1 to 3.1 |
| PQF-QZH | Q/ZH 02.36-2017, Aluminium foil for electrolytic capacitor anodes (a producer's works standard) | https://www.renrendoc.com/paper/520401581.html | EX: clause structure and wording; table values lost |
| PQF-TZZB1203 | T/ZZB 1203-2019, Aluminium and aluminium alloy foil for lithium-ion power batteries (group standard, Zhejiang) | https://qxb-img-osscache.qixin.com/standards/e7007ea8cb458ac1eb6e98d305058bfd.pdf | FT: reader text of clauses 1 to 7.9, Tables 1 to 4 |
| PQF-HEN25 | Provincial guidance catalogue of key new materials, 2025 edition (row "battery aluminium foil") | https://gxt.henan.gov.cn/2025/04-03/3144738.html | EX: one row |
| PQF-YST846 | YS/T 846-2012, Aluminium foils for cigarette packaging (industry standard); status page of YS/T 846-2025 | https://www.duodown.com/biaozhun/2414862.html ; https://std.samr.gov.cn/hb/search/stdHBDetailed?id=3A1D7F9CDB32CF67E06397BE0A0AE45F | EX: clauses 1 to 3.3.3, 3.6 to 3.12, 4, 5.1, 5.2; Tables 5 to 7 missing |
| PQF-YST846V | Test-equipment vendor note on YS/T 846-2025 pinhole limits | http://www.sumspring17.com/Article-4100577.html | VP |
| PQF-CIGV | Producer page, cigarette foil | http://chinalcofoil.com/product/Cigarette-Foil.html | VP |
| PQF-STD26 | News item on liner-foil quality work at a foil plant (2026-10-21) | https://www.stdaily.com/web/gdxw/2026-10/21/content_600320.html | VP |
| PQF-GB22647 | GB/T 22647-2008, Aluminium and aluminium alloy foil for flexible packaging | https://www.guifanku.com/935187.html | EX: clauses 4.3 to 4.5, tables flattened |
| PQF-GB22649 | GB/T 22649-2019, Aluminium and aluminium alloys foil for container | https://www.chinesestandard.net/PDF/English.aspx/GBT22649-2019 | EX: foreword and scope only |
| PQF-EN16773 | EN 16773:2016, Guideline for the production of foil-stock in the field of semi rigid foodstuff containers (CEN) | https://www.normsplash.com/Samples/DIN/157413522/DIN-EN-16773-2016-en.pdf | EX: title and contents page only |
| PQF-GB3198V | Vendor copy of the GB/T 3198 mechanical-property table | https://www.hnkyal.com/en/media/common-aluminum-alloy-chemical-composition-physical-2573 | VP |
| PQF-PINV | Vendor page on pinhole definitions by standard | https://www.aluminumfoilroll.com/udm/precise-definition-and-multi-dimensional-classification-analysis-of-aluminum-foil-pinholes/ | VP |
| PQF-CN134 | CN1341765A, Production process of aluminium foil for high-voltage anode of electrolytic capacitor (2001) | https://patents.google.com/patent/CN1341765A/zh | EX: abstract, description, example, Tables 1, 2 |
| PQF-CN180 | CN1807673A, Manufacturing method of aluminium foil for high-voltage anode of electrolytic capacitor (2005) | https://www.xjishu.com/zhuanli/24/200510120932.html | EX: summary and discussion of the steps |
| PQF-PAN05 | Pan F.S., Peng J., Tang A.T., Lu Y. (2005) "Increasing cube texture in high purity aluminium foils for capacitors", Mater. Sci. Technol. 21(12) | https://doi.org/10.1179/174328405x71648 | AB |
| PQF-MUR02 | Murakami T. (2002) "Influence of repeating of partial annealing and light rolling process on cube texture in high purity aluminum foil", J. Jpn. Inst. Light Met. 52:541 | https://doi.org/10.2464/jilm.52.541 | EX: abstract and fragments of the experimental section (garbled) |
| PQF-ZUO05 | Zuo H., Mao W., Feng H. (2005) "Development and examination of ultra-thin high voltage anode aluminum foil with strong cube texture", Physics Examination and Testing | https://en.cnki.com.cn/article_en/cjfdtotal-wlcs200502003.htm | AB |
| PQF-HUA09 | Huang L., Lü X., He H. (2009) "Study on the texture of high purity aluminum foil for electrolytic capacitor", Electronic Components and Materials | http://en.cnki.com.cn/Article_en/CJFDTOTAL-DZAL200907015.htm | AB |
| PQF-SAR13 | Sarkisov T.S., Belov N.A., Sarkisov S.S., Dolbachev A.P., "Improving physical and mechanical properties of foil for anodes of high-voltage electrolytic capacitors by introducing an intermediate annealing", Tsvetnye Metally (year not captured) | https://www.rudmet.ru/journal/2013/article/33808/ | AB |
| PQF-SAR22 | Sarkisov S.S. et al. (2022) "Study of a complex of physical, crystallographic and mechanical properties of aluminum foil for electrolytic capacitors", Tsvetnye Metally | https://doi.org/10.17580/tsm.2022.01.07 | AB |
| PQF-WU26 | Wu J., Tao H., Yang W., Zhang B., Wu J. (2026) "Alkaline chemical polishing combined with silane electrodeposition for improving etched tunnel distribution in aluminum foil", Materials 19:1922 | https://pmc.ncbi.nlm.nih.gov/articles/PMC13208853/ | EX: abstract, introduction, sections 2.1, 2.2, results, conclusions |
| PQF-OSA99 | Osawa N., Fukuoka K. (1999) "Effects of crystalline oxide on pit nucleation of aluminum foil for electrolytic capacitors during D.C. etching", J. Surf. Finish. Soc. Jpn. 50:643 | https://doi.org/10.4139/sfj.50.643 | EX: results passages and conclusions (Japanese) |
| PQF-OSA22 | Osawa N. et al. (2022) "Segregation of lead on high purity aluminum foil for electrolytic capacitors", J. Surf. Finish. Soc. Jpn. 73:504 | https://doi.org/10.4139/sfj.73.504 | AB |
| PQF-LIN | "The effect of lead impurity on the DC-etching behaviour of aluminum foil for electrolytic capacitor usage" (authors and journal not captured; university repository copy) | https://ir.lib.nycu.edu.tw/server/api/core/bitstreams/d6b8f381-1f26-4b26-8023-e2b5d62667c0/content | EX: abstract and one results passage |
| PQF-EP0069 | EP 0069974 A2, Method of making an electrode foil, especially for low-voltage electrolytic capacitors | https://patents.google.com/patent/EP0069974A2/en | EX |
| PQF-EP0049 | EP 0049115 B1, Aluminium alloy foil for cathode of electrolytic capacitors | https://data.epo.org/publication-server/rest/v1.2/publication-dates/19890510/patents/EP0049115NWB1/document.html | EX |
| PQF-CN1015 | CN101519760B, Production method of 3003 cathode aluminium foil | https://patents.google.com/patent/CN101519760B/en | EX: summary, example 1, claims |
| PQF-CNFA | Trade-association explainer on electronic aluminium foil (2018) | https://www.cnfa.net.cn/research/show-1523.aspx | VP |
| PQF-CN1129 | CN112934967B, Battery aluminium foil and its processing method (sibling of BF-S11) | https://patents.google.com/patent/CN112934967B/zh | EX: summary, embodiment, table |
| PQF-CN23P | 8021 alloy battery soft-pack foil production process (application 202310427417) | https://www.xjishu.com/zhuanli/24/202310427417.html | EX: summary steps 1 to 8 |
| PQF-CN25P | High-stamping 8021 foil for lithium-battery soft packs (application 202511571770) | https://www.xjishu.com/zhuanli/24/202511571770.html | EX: summary |
| PQF-CN1096 | CN109694963B, Cold-rolled strip for aluminium-plastic-film foil and its preparation | https://patents.google.com/patent/CN109694963B/zh | EX: abstract, background, steps, example |
| PQF-CN1023 | CN102329985B, Aluminum foil for flexible package of polymer lithium ion battery | https://patents.google.com/patent/CN102329985B/en | EX |
| PQF-FU25 | Fu S., Zhang J., Liao B., Jiang G. (2025) "Effect of cold rolling and annealing process on microstructure and properties of aluminium-plastic film foils for new energy batteries", Heat Treatment of Metals 50(9):181-190 (may be the catalogue's PT-T36) | http://www.jsrcl.net/CN/10.13251/j.issn.0254-6051.2025.09.029 | AB |
| PQF-TAB22 | Manufacturing method of positive aluminium foil material for pure-aluminium battery tabs (application 202210534792) | https://www.xjishu.com/zhuanli/24/202210534792.html | EX: background, steps, effects |
| PQF-TABV | Producer note on tab foil selection (2026) | https://www.mt6061lb.com/lvbannews/1102.html | VP |
| PQF-PTP10 | Trade article, "Production difficulties of pharmaceutical PTP aluminium foil and preventive measures" (2010) | https://www.dalilvcai.com/teach/show-htm-itemid-720.html | VP: whole page |
| PQF-CN101 | CN101338392A, Method of producing aluminium alloy pharmaceutical foil by hot rolling (2008) | https://www.xjishu.com/zhuanli/23/200810140960.html | EX: description and claims |
| PQF-CN17M | High-elongation pharmaceutical foil preparation method (application 201711402013) | https://www.xjishu.com/zhuanli/23/201711402013.html | EX: full description as shown |
| PQF-CN23M | Processing technology of 8011 pharmaceutical foil (application 202310046773) | https://www.xjishu.com/zhuanli/24/202310046773.html | EX: background and steps |
| PQF-SUNK | Converter article on PTP foil printing and coating (2014) | https://www.sunkeycn.com/detail1877.html | VP |
| PQF-COLDV | Vendor pages on 8021 cold-form foil | https://www.hw-aluminum.com/aluminum-for-packaging/8021-aluminum-cold-forming-foil.html ; https://m.mingtai-al.com/Pharmaceutical-Cold-Forming-Foil-8021.html | VP |
| PQF-UACJF | Producer page, bare foil and alloy 8021 | https://ufo.uacj-group.com/en/products/foil.html | VP |
| PQF-DAIRYV | Vendor pages on dairy lidding foil | https://www.al-foils.com/product/heat-sealable-aluminum-foil-for-dairy-and-beverage-lids.html ; https://www.aluminum-closure-caps.com/a/specifications-of-aluminum-foil-for-yogurt-lids.html ; https://www.alufoil-china.com/aluminum-foil/heat-sealing-aluminium-foil/ | VP |
| PQF-WO99 | WO 99/42628 A1, Process of manufacturing high strength aluminum foil (1999) | https://patents.google.com/patent/WO1999042628A1/en | EX: abstract, background, summary |
| PQF-EP1902 | EP 1902149 B1, Aluminium alloy foil and its production process | https://patents.google.com/patent/EP1902149B1/en | EX: abstract and background (prior art) |
| PQF-CN1037 | CN103741082A, Production method of 3003 aluminium alloy medium gauge foil | https://patents.google.com/patent/CN103741082A/en | EX |
| PQF-AFCMA | Trade-association primer on aluminium foil containers | https://afcma.org/wp-content/uploads/2021/02/welcome_to_aluminum.pdf | VP: search extract |
| PQF-LACQ | Vendor page, lacquered container foil | https://www.tomorrowal.com/news/aluminium-lacquered-container-foil | VP |
| PQF-CONTV | Vendor article on evaluating container foil quality | https://www.lumsourcing.com/test-aluminum-foil-quality/ | VP |
| PQF-CN102 | CN102284483B, Production process for rolling light gauge (double-zero) aluminium foil | https://patents.google.com/patent/CN102284483B/en | EX: abstract, steps, claims |
| PQF-SHEN18 | Shen X., Liu X., Xu L., Zhao P., Yao X. (2018) "Characteristics and formation mechanism of an isolated aluminium foil pinhole", J. Xihua Univ. (Nat. Sci.) | https://aj.xhu.edu.cn/xhdxxbzkb/article/doi/10.3969/j.issn.1673-159X.2018.04.015 | AB |
| PQF-JMMM | "Tailoring mechanical response of AA8006 aluminum alloy through severe cold rolling", J. Met. Mater. Miner. 37(1) e2614 (year printed as 2027; authors not captured) | https://jmmm.material.chula.ac.th/index.php/jmmm/article/download/2614/1506/24483 | EX: abstract, experimental, section 3.2 |
| PQF-ARB | Slámová M., Homola P., Sláma P., Karlík M., Cieslar M. (2006) "Accumulative roll bonding of AA8006, AA8011 and AA5754 sheets", Mater. Sci. Forum 519-521:1227 | https://www.scientific.net/MSF.519-521.1227 | AB |
| PQF-HEE10 | Heering C., Li X., Bambach M., Hirt G. (2010) "Physical and numerical simulation of cold rolling of an AlFeSi alloy in consideration of static recovery", Adv. Eng. Mater. | https://doi.org/10.1002/adem.201000024 | AB (not used for a number) |
| PQF-IKE10 | Ikeda A., Yoshida K., Takeda M. (2010) "Work hardening and softening of 4-6N aluminum in the processing of cold rolling and heat treatments", ICAA12, pp. 2162-2167 | http://www.icaa-conference.net/ICAA12/pdf/P100.pdf | EX: abstract, sections 2, 3.1 to 3.3 |
| PQF-ATL | "Effect of rolling and annealing on microstructure and mechanical properties of high purity aluminum" (5N5; proceedings; authors not captured) | https://www.atlantis-press.com/article/25876441.pdf | EX: abstract, section 2.2 |
| PQF-KAN25 | Kang J.C., Ye K., Jia R., Zhou L. (2025) "Construction of J-C intrinsic model based on high temperature dynamic mechanical response of 1235 aluminium plate", Integrated Ferroelectrics | https://doi.org/10.1080/10584587.2024.2325875 | AB |

Seen as search results only and not used for a number: two CNKI abstracts on 8011-H18 pharmaceutical
foil technology (2009, 2010); a Korean abstract on cube orientation after intermediate annealing and
secondary rolling (1997); a 2018 abstract on inter-annealing and heating rate for high-voltage anode
foil; a 2000 abstract on oxide films from the final anneal and etching; a TMS 2024 abstract comparing
twin-roll cast 1235, 3003, 8006 and 8011; a book chapter on recrystallisation of commercial-purity
alloys; vendor pages on 8006 foil and on 1235 foil for battery wrapping; a web primer on the first
electrolytic-capacitor foils.

## Files

- `scripts/pqf_checks.py` (standard library): the arithmetic behind every `[computed]` value.
- `downloads/is16011/is.16011.2012.pdf`: the one document downloaded; `text/is16011.txt` is its
  text. Neither was executed.
