# Literature re-read steps for SPEC29 (N.R6, N.R1, N.R3, N.R2, N.R8; N.R7 tried)

Date of reading: 2026-12-06. Read levels as in the project: FT, EX, AB, VP, REC. "By eye" is said in words.
Every number below is from the source named, at the place named. `[computed]` and `[derived]` mark my own arithmetic.
Scripts and the digitised points: `docs/dev/gap-implementation/prototypes/literature-reread/` (the fetched papers are not kept).

## Summary of verdicts

| Step | Package | Verdict |
|---|---|---|
| N.R6 | 7 | reference record only: three measured passes with the paper's printed K; the Q model can be encoded only with the product (coefficient x friction) as a fitted quantity; 9.603 against 8.603 is not decidable from the paper |
| N.R1 | 5 | may be a default within 0.4 to 3.8 MPa, loading, 13 µm 8079: `K2 = 76.5`, `K1 = 0.50 MPa`; not to be extended to 7 MPa with the same constants |
| N.R3 | 13 | not usable as a basis: no published model check and no measured aluminium pass below 13 µm was found in the four papers; Stone's printed form may be a context value only |
| N.R2 | 17 | reference record only: the band 1 to 4.7 kW/m²K stands as arithmetic, but its basis is a mean over 0.9 m of roll surface, not the impact patch |
| N.R8 | 14 | reference record only (context): particle sizes corrected, plant densities confirmed, all for pouch foil of about 40 µm |
| N.R7 | none | not obtained: the nozzle marks are symbols lost in the text copy |

---

## 1. N.R6: L2-WAN97, the foil-mill set-up force model (package 7)

### What was read, and how

- Read level: **FT, text copy** (unchanged, not upgraded). The same third-party document-library mirror of the journal PDF as in the first reading, reached through the Exa search and page fetch. It carries two independent OCR layers of every page; I compared both.
- The publisher's own copy was **not** obtained: the DOI resolves to the journal site, which answers every request with a captcha page. The page images were not seen. Table marks that OCR cannot carry (subscripts, table rules) stay unverified.
- The mirror is a document library, not the publisher and not an open repository. Whether that copy is acceptable as a source is the owner's call.

### The model as printed

- Eq. (1), p. 303: `P = B l' K Q_p N_t`. B strip width (mm), l' flattened arc (mm), K deformation resistance (MPa), Q_p stress-state factor, N_t tension factor.
- Eq. (2), p. 304: `l' = sqrt(R' Δh)`, `R' = R (1 + C0 P / (B Δh))`, P in N. **Hitchcock constant `C0 = 2.11e-5 mm²/N`** "for steel rolls" (first OCR layer legible; the exponent is damaged in the second). `[computed]` 16(1-ν²)/(πE) gives 2.11e-5 for E = 220 GPa, ν = 0.3.
- Eq. (3): `K = β σ = 1.15 σ`.
- Eq. (4): `σ = σ0 (U/10)^a1 (e/0.3)^a2`, with `U = v Δh / (l' h0)` (v the strip exit speed in mm/s) and, as printed in the where-clause, `e = ln(h0/h1)`. σ0 is the value at U = 10 1/s and e = 0.3. Tests on a cam plastometer on foil stock of four alloys, listed in the text as 1100, 1199, 3003, 1060. **Temper, test temperature and tested ranges of rate and strain are not printed.**
- Table 1 (p. 304). Header as read in the first OCR layer: "1100, 119[9], 3003, 1060" (the second is printed as "1190" by the OCR; the text list says 1199). The second OCR layer of the header is unreadable.

| Row | 1100 | 1199 | 3003 | 1060 |
|---|---|---|---|---|
| σ0 / MPa | 96.3872 | 76.3526 | 149.3985 | 84.5425 |
| a1 | 0.0309 | 0.0160 | -0.0160 | 0.0173 |
| a2 | 0.3699 | 0.3994 | 0.2643 | 0.3608 |

  The row labels of a1 and a2 also read "/MPa" in the OCR; they are exponents. Whether that is the print or the OCR I cannot say.
- Eq. (5): the pass value is the mean of entry and exit, `K = (K0 + K1)/2`.
- Eq. (6): `N_t = 1 - [λ σ_H + (1 - λ) σ_h] / K`, λ "usually 0.5 to 0.7", σ_H entry tension stress, σ_h exit tension stress. The λ used is not printed.
- Eq. (7), (8): "Bland-Ford" form, `Q_p = a0 + a1 μ ε sqrt(R'/h0) + a2 ε`, `ε = Δh/h0`. Friction μ is the self-learning quantity; **no friction value is printed anywhere**.
- Regression on 90 measured data sets of alloy 1100, eq. (18), p. 306: `Q_p = 0.539 + 9.603 μ ε (R'/h0)^(1/2) - 0.897 ε`.
- Statistics printed: mean Q_p 2.2569, U = 3.8954, Q = 0.4651, N = 90, K = 2, F = 364.32. `[computed]` F = 364.33, consistent.
- Stated error: under 5 % (conclusion 2). Stated practice: front and back tension 25 to 35 % of the deformation resistance (section 1.1).

### 9.603 or 8.603

- **9.603**: eq. (18), p. 306, the statement of the regression result. Both OCR layers read 9.603.
- **8.603**: p. 307, three places. Eq. (23), friction solved from eq. (18) (first OCR layer 8.603; the second lost the leading digit and reads ".603"). The proportional form `Q_p = (1 + K_Q)(0.539 + 8.603 μ ε (R'/h0)^(1/2) - 0.897 ε)` (both layers). Its inverse for K_Q (both layers).
- So the print has it once as 9.603 and three times as 8.603. An OCR confusion of 9 and 8 is unlikely where two layers agree.
- **The paper's own numbers cannot decide it.** The coefficient enters only as the product `a1 μ`, and μ is not printed. Any recomputation of the three passes fixes the product, never the factor. Shown below.
- Consequence for package 7: the choice moves the implied friction by the factor 9.603/8.603 = 1.116 and nothing else. Encode `c = a1 μ` as the fitted quantity and print μ under both readings.

### The three printed passes (alloy 1100, stock thickness H = 1.5 mm, width B = 840 mm)

Table 2 (measured) and Table 3 (computed), p. 306, both OCR layers agree on every digit.

| Pass | P measured / kN | T (1st column) / N | T (2nd column) / N | h0 / mm | h1 / mm | P computed / kN | "accuracy" / % | K / MPa | reduction |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1533 | 10412 | 6746 | 0.40 | 0.24 | 1463.65 | 4.52 | 189.33 | 0.40 |
| 2 | 1564 | 11726 | 4914 | 0.24 | 0.15 | 1529.86 | 2.28 | 209.61 | 0.37 |
| 3 | 1105 | 6081 | 2641 | 0.16 | 0.11 | 1151.57 | 4.21 | 222.55 | 0.31 |

- The two tension headers are damaged (both read "T/N"). Entry first is the likely order `[derived]`: it gives 31 / 58 / 45 MPa back and 34 / 39 / 29 MPa front; the other order gives a front tension of 93 MPa (44 % of K) in pass 2.
- Pass 3 starts at 0.16 mm, not at the 0.15 mm exit of pass 2, as printed.
- **Not printed: work roll radius, friction, strip speed, λ, the temper and the anneal state of the 1.5 mm stock.**

### Recomputation (`scripts/wan97_recompute.py`, no file input)

1. Accuracy column: |P_meas - P_calc| / P_meas = 4.52, **2.18**, 4.21 %. Pass 2 is printed 2.28: a misprint in the table or in one of its forces.
2. Reduction column: 0.400, 0.375, 0.3125. Agrees with the print (0.40, 0.37, 0.31).
3. The printed K against the flow law. With the strain taken **cumulative from the 1.5 mm stock** (e0 = ln(H/h0), e1 = ln(H/h1)), the mean of eq. (5) and no rate term, the law gives 177.54, 196.55, 208.67 MPa. Printed K divided by that: **1.0664, 1.0665, 1.0665**. With the pass strain ln(h0/h1) the ratio runs 1.61, 1.84, 2.13.
   - So the strain the authors used is cumulative from H = 1.5 mm. The where-clause "e = ln(h0/h1)" names the form, not the reference thickness. This settles the strain definition `[derived, three passes to four digits]`.
   - The constant 1.0665 is not explained by the print. If K = 1.15 σ, the rate factor is 0.9274, which is U = 0.87 1/s in all three passes. If K = σ, it is U = 80 1/s in all three. A rate that is the same to 0.3 % in three passes is not a mill reality; the printed K carries no pass-dependent rate term.
   - Use for package 7: take the **printed K** (σ = K/1.15 = 164.6, 182.3, 193.5 MPa). Then no strain definition, speed or temper has to be assumed.
4. The force identity with the printed K. For an assumed radius R and λ, the Q the printed computed force needs, and `a1 μ = (Q - 0.539 + 0.897 ε) / (ε sqrt(R'/h0))` (flattening at the computed force; entry tension first; λ = 0.6):

| R / mm | Q pass 1, 2, 3 | a1 μ pass 1, 2, 3 | μ if 9.603 | μ if 8.603 |
|---|---|---|---|---|
| 100 | 2.50, 3.19, 2.65 | 0.330, 0.327, 0.244 | 0.034, 0.034, 0.025 | 0.038, 0.038, 0.028 |
| 115 | 2.33, 2.98, 2.47 | 0.286, 0.283, 0.210 | 0.030, 0.030, 0.022 | 0.033, 0.033, 0.025 |
| 130 | 2.19, 2.80, 2.33 | 0.251, 0.249, 0.185 | 0.026, 0.026, 0.019 | 0.029, 0.029, 0.022 |
| 140 | 2.11, 2.70, 2.24 | 0.233, 0.231, 0.171 | 0.024, 0.024, 0.018 | 0.027, 0.027, 0.020 |

   - The Q values lie around the printed mean of 2.26. Both readings give a plausible friction. The implied friction of pass 3 is about 26 % below passes 1 and 2 at every radius: the friction was pass-specific, as the paper says.
   - λ from 0.5 to 0.7 and the other tension order move Q by 2 to 7 %.

### Still missing to reproduce a pass

The work roll radius; the friction of each pass; λ; which tension column is entry (likely the first); and, only if K is to be rebuilt from the law, the strip speed and the origin of the factor 1.0665. With the printed K the force formula has exactly two unknowns (R and `a1 μ`), so it reproduces any force and checks nothing by itself.

### Wrong or incomplete in the earlier reading

- "printed once as 8.603" is the wrong way round: 9.603 once, 8.603 three times.
- The strain definition was held open; it is cumulative from the 1.5 mm stock (above).
- The fourth column is the **second** column of the table (1199), and the header is legible in one OCR layer; the alloy assignment of the first reading is right.
- Table 3's accuracy of pass 2 is a misprint (2.28 for 2.18).

**Verdict for package 7: reference record only.** The three measured passes (with the printed K) are a usable MEASUREMENT record. The published Q model may be shown as PUBLISHED_FORMULA rows only with `a1 μ` fitted per pass and both readings of a1 shown; it is not an independent check.

---

## 2. N.R1: L2-OND20, Fig. 7 digitised (package 5)

### What was read, and how

- Read level: **FT** (open PDF from the conference site by DOI 10.37904/metal.2020.3583, 6 pages, text layer read in full). Fig. 7 was **digitised by script** from the raster image embedded in the PDF (1028 x 544 px, native pixels, no resampling). Fig. 3 was digitised as a cross-check. Fig. 4 and Fig. 6 were looked at, not digitised.
- Script: `scripts/ond20_digitise.py`; summary: `scripts/ond20_summary.py`. Points: `ond20_fig7_digitised.csv` beside this note (69 loading points, 43 dashes of the 54 mm curve, 28 unloading bins, 10 indentation points).

### Conditions as printed

- Foil 13 µm, AA8079, cut from wound coils; bulk modulus printed 52 800 MPa, Poisson ratio 0.34, yield 160.1 MPa (section 2).
- Stacks 0.87, 1.48, 5.72 mm between polished aluminium plates, loaded at 0.1 mm/min to 10 kN "approx. 4 MPa", strain by image correlation over 0.65, 1.00, 2.2 mm (Table 1). One stack of 54.2 mm, loaded at 1 mm/min to 20 kN, strain by video extensometer (section 3.1). `[computed]` 20 kN on 50.2 x 50.7 mm is 7.9 MPa.
- Fig. 7 compares the 5.72 mm stack (loading, unloading), the indentation test on 5.72 mm and "compressive test with extensometer" (the 54.2 mm stack).

### Pixel-to-value mapping and uncertainty

- Gridlines found by script (centroids of the grey lines). Fit: `P = -0.87284 + 0.008945 * column` (111.80 px per MPa), `E_r = 2077.58 - 4.45703 * row` (4.457 MPa per px). Tick residual 0.19 px in x (0.0017 MPa) and 0.21 px in y (0.93 MPa).
- The green loading markers overlap into a band 7 px high (15.6 MPa half-height). Single markers cannot be separated; about 80 scallops at 5 px spacing are counted on the upper edge. The points in the CSV are the **centre line of the band** in bins of 0.05 MPa, with the upper and lower band edges beside them.
- Uncertainty of a point: about ±1 px in y, that is **±5 MPa** (8 % at 0.4 MPa, 1.5 % at 3.8 MPa), and ±0.01 MPa in x. Cross-check: the 70 separate markers of the same curve in Fig. 3 (7.5 MPa per px) lie at -0.1 MPa mean and 4.1 MPa rms from the Fig. 7 fit.

### Loading branch, 5.72 mm stack: the Pfeiffer fit

The tool's form is `E_r = K2 (P + K1)`, `k1_pa` in Pa, `k2` without unit (`physicroll/wound_roll.py`, `radial_modulus_pa`).

| Fit | K2 | K1 / MPa (`k1_pa`) | Range / MPa | rms / MPa | relative rms | largest relative residual |
|---|---|---|---|---|---|---|
| Relative least squares (each point weighted 1/E_r) | **76.45** | **0.4990** (499 000) | 0.40 to 3.80 | 5.4 | 2.9 % | 8.7 % at 0.40 MPa |
| Ordinary least squares | 73.14 | 0.6099 (609 900) | 0.40 to 3.80 | 4.3 | 3.8 % | 16.9 % at 0.40 MPa |
| Ordinary, P ≥ 1.0 MPa only | 70.13 | 0.7555 | 1.00 to 3.80 | 2.7 | 1.5 % | 6.2 % at 1.00 MPa |
| By eye, first reading (35 + 75 P) | 75 | 0.467 | 0.4 to 3.8 | 7.4 | 4.5 % | about 6 % near 1.5 MPa |

- Digitised points: 63.2 MPa at 0.40, 73.7 at 0.50, 116.0 at 1.00, 157.3 at 1.50, 194.8 at 2.00, 228.2 at 2.50, 264.3 at 3.00, 298.8 at 3.50, 316.6 at 3.80 MPa.
- The curve is slightly concave (quadratic fit `31.3 + 89.5 P - 3.90 P²`, rms 2.5 MPa). A straight Pfeiffer line therefore has a patterned residual: -1.3, +2.7, -3.3 MPa in the lower, middle and upper third.
- The by-eye line is not wrong: it lies 5.7 MPa low on average, inside the reading uncertainty at the ends and 5 to 6 % low between 1 and 2 MPa.
- Recommended constants: **K2 = 76.5, K1 = 0.50 MPa** (the relative fit; a winding model uses the modulus as a factor, so relative error is the right measure). At three test pressures: 0.5 MPa 76.4 against 73.7 digitised (+3.6 %); 2.0 MPa 191.0 against 194.8 (-1.9 %); 3.5 MPa 305.7 against 298.8 (+2.3 %). A test tolerance of 10 % covers every point.

### The 54.2 mm stack (dashed curve)

- 43 dashes found, 1.23 to 7.96 MPa. The four below 1.8 MPa are partly hidden under the green markers (visible part only, biased low) and are marked in the CSV. From 1.87 MPa the dashes are complete.
- Own fit, 1.87 to 6.84 MPa (32 dashes): `E_r = 50.3 + 62.2 P`, that is **K2 = 62.2, K1 = 0.81 MPa**, rms 4.3 MPa, largest relative residual 2.4 %.
- Values: 168 MPa at 1.87; 236 at 2.98; 295 at 3.93; 359 at 5.06; 394 at 5.55; 423 at 6.03; 482 at 6.84; 504 at 7.01; then flat: 494 at 7.49, 519 at 7.96 MPa.
- Against the 5.72 mm law it is **softer by 7 to 13 % between 1.9 and 3.9 MPa, by 13 to 16 % between 4 and 7 MPa, and by about 20 % at 7.5 to 8 MPa** `[computed]`. The paper calls the two "similar"; the first reading's "follows the same line to 4 MPa" is too strong.

### Unloading and indentation (reference)

- Unloading, 5.72 mm: 181 MPa at 0.5; 398 at 1.0; 662 at 1.5; 935 at 2.0; 1289 at 2.5; 1659 MPa at 2.9 MPa (bins of 0.1 MPa; the markers scatter above 2 MPa). Ratio to the loading law: 2.4 at 0.5, 3.5 at 1.0, 4.3 at 1.5, 4.9 at 2.0, 5.6 at 2.5, 6.4 at 2.9 MPa. The paper's "4 to 6 times" holds between about 1.3 and 2.7 MPa, not "in the whole range".
- Indentation, 5.72 mm (10 points): 179 MPa at 2.93; 232 at 3.64; 304 at 4.64; 384 at 5.39; 449 at 5.93; 513 at 6.29; 558 at 6.65; 631 at 6.95; 714 at 7.20; 798 MPa at 7.45 MPa.
- Stack thickness (Fig. 3, by eye, not digitised): the 1.48 mm stack runs from about 170 MPa at 0.5 to about 450 MPa at 3.95 MPa; the 0.87 mm stack reaches about 1000 MPa from 2.5 MPa.

### Is the digitised fit good enough to be a default?

**Yes, within 0.4 to 3.8 MPa, loading, for foil near 13 µm.** The digitising error (about ±5 MPa, at most 9 % against the straight line) is smaller than what the source itself leaves open: the stack thickness (the 54 mm stack is 7 to 13 % softer in the same range, the 1.48 mm stack stiffer), one gauge, one alloy, one oil state, and the unloading branch 2.4 to 6.4 times stiffer.
**No for the stretch to 7 MPa with the same constants.** There the only measurement (54 mm stack) is 13 to 16 % below the line. Either end the default's range at 3.8 MPa and raise the outside-range flag above it, or carry the 54 mm constants (K2 = 62.2, K1 = 0.81 MPa, 1.9 to 6.8 MPa) as a second named law.

**Verdict for package 5: may be a default within 0.4 to 3.8 MPa** (K2 = 76.5, K1 = 0.50 MPa = 500 000 Pa; source tag "L2-OND20 FT, Fig. 7 digitised by script").

---

## 3. N.R3: the open minimum-thickness papers (package 13)

The ledger gives no ids for these; the ids below are proposed here.

### R3-PLOS14. Tang D., Liu X., Song M., Yu H. (2014) PLoS ONE 9(9) e106637, 10.1371/journal.pone.0106637

- Read level: **FT** (publisher's open PDF, text layer; Tables 3 and 4 are rotated and were read in part; figures not read).
- Model: Stone's mean-pressure formula with Hitchcock flattening, extended by a cross-shear ratio ω for asymmetric rolling (eqs. 13 to 20).
- Formula: conventional rolling, eq. (1): **`h_min = 1.5441 C0 f R K`**; asymmetric, eq. (24): `h_min = (-1.3 ω² - 0.25 ω + 1.54) C0 f K R`. `C0 = 8(1-ν1²)/(πE1) + 8(1-ν2²)/(πE2)`, index 1 the strip, 2 the roll; `K = 1.15 σ`; f friction; R roll radius. No tension term (the tests were without tension).
- `[computed, scripts/stone_demo.py]` 1.5441 is the minimum of (e^m - 1)/m² at m = 1.5936 (the paper prints both numbers). For strip and roll of the same steel, 1.5441 C0 R = 3.58 D/E: eq. (1) **is Stone's formula `h_min = 3.58 μ D K / E`** with K = 1.15 σ. This is a printed, derivable form; the ledger asked for one.
- Checked on: low-carbon steel Q195, 0.35 mm start, a four-high laboratory mill with work rolls of 50 mm (actual radius 24.3 mm), 200 kN maximum force, no tension, speed ratios 1.0 to 1.3. Smallest thickness reached: 53.7 to 54.0 µm (ratio 1.0), 45.7 (1.1), 24.7 (1.2), 18.0 µm (1.3) (Table 3). Strip width and forces are not printed.
- The paper's own check: theory 47.5 µm against 53.8 µm measured at ratio 1.0, with f = 0.15, C0 = 2.3e-11 (no unit printed; 1/Pa by dimension), K = 240 MPa, R = 24.3 mm. `[computed]` these printed constants give **31.1 µm**, not 47.5; a friction of 0.229 would be needed. The printed K values (240, 260 MPa) also do not equal 1.15 times the printed yield (230, 240 MPa). The check cannot be reproduced from the print.
- Aluminium foil below 13 µm: **none**.

### R3-ISIJ18. Ren Z., Xiao H., Liu X., Yan Z. (2018) ISIJ Int. 58(2):309-315, 10.2355/isijinternational.ISIJINT-2017-519

- Read level: **FT obtained** (open PDF, J-STAGE); abstract, introduction, experiment, simulation, conclusions and Table 1 read; the derivation (section 2) scanned by keyword only; figures not read.
- Model: transverse metal flow (strip shape) by the energy method on top of a Fleck-type gap. Not a force or minimum-gauge model. No minimum-gauge formula.
- Checked on: 304 stainless steel, a 20-high laboratory mill with work rolls of 11.5 mm. Measured transverse displacement at 0.30 to 0.25 mm and 0.20 to 0.165 mm, width 85 mm, tensions 78 to 118 MPa. Finite elements only at 0.05 to 0.037 mm and 0.04 to 0.033 mm, width 65 mm, friction 0.08 assumed.
- Aluminium, forces, gauges below 33 µm: **none**.

### R3-ISIJ24. Zhang J., Wang T., Wang Z., Liu X. (2024) ISIJ Int. 64(13):1899-1908, 10.2355/isijinternational.ISIJINT-2024-214

- Read level: **FT obtained** (open PDF, J-STAGE); abstract, sections 1, 2.1 to 2.3.1, 3, 4, Tables 1 to 3 and conclusions read; the neural-network subsection skimmed; figures not read.
- Model: a Fleck-type gap (non-circular roll, neutral zone) with a changed exit iteration for small reductions, and a friction coefficient predicted per pass by a trained network from back-calculated values. No minimum-gauge formula.
- Checked on: production data of a 280 mm 20-high mill, stainless SUS316 150 mm wide 0.05 to 0.021 mm in 6 passes, SUS304 200 mm wide 0.05 to 0.015 mm in 9 and in 8 passes (Table 1). The work roll diameter and the measured forces are not printed as numbers (forces in figures).
- Result that matters here (Table 2): with one Coulomb friction value the force error (MAPE) is **46 to 60 %**; with a fitted friction law 22 to 41 %; with friction learned per pass 8 to 16 %, and 3.3 to 15 % after correction (Table 3; best case rms 13 kN). The authors say the force prediction "is essentially a prediction of the friction coefficient".
- Aluminium: **none**. Thinnest exit gauge 15 µm (stainless).

### R3-MET26. Liu X., Xu L., Wang T., Ren Z., Xiao H., Ji J. (2026) Metals 16(8):874, 10.3390/met16080874

- Read level: **AB** (abstract from the index record). The publisher's site refused my fetch tools (HTTP 403); no other open copy was found; I did not look for the file elsewhere.
- From the abstract only: a numerical study of thin-strip rolling over initial thickness and reduction; a "limiting producible thickness model" built on Stone's formula with a deformation-efficiency term; a critical single-pass reduction, as a function of the ratio of entry thickness to Stone's minimum thickness, above which no neutral zone forms and Stone's model applies. No material, mill, formula constant or experiment is given in the abstract. **Formula and validation: not read.**
- The two closed papers of the same group (Int. J. Mech. Sci. 2017, 10.1016/j.ijmecsci.2017.09.046; J. Mater. Process. Technol. 2019, 10.1016/j.jmatprotec.2019.116537) stay unread.

### What the printed formula gives at the tool's battery-foil demo

Inputs from `scenarios/band_diagnosis_battery_foil.json`, pass ALT2 25 to 12 µm: R = 0.135 m, flow stress 185 MPa, tensions 38 and 42 MPa, friction 0.03, steel rolls 210 GPa. `[computed, scripts/stone_demo.py]`

| Friction | Tool's coded form, 3.58 μ D (Y - mean tension)/E | Printed form (R3-PLOS14 eq. 1), roll term only, K = 1.15 σ | Same, less the mean tension | Printed C0 with the aluminium strip term |
|---|---|---|---|---|
| 0.05 | 33.4 µm | 48.9 µm | 39.7 µm | 96.4 µm |
| 0.03 | 20.0 µm | 29.4 µm | 23.8 µm | 57.8 µm |
| 0.02 | 13.3 µm | 19.6 µm | 15.9 µm | 38.5 µm |
| 0.015 | 10.0 µm | 14.7 µm | 11.9 µm | 28.9 µm |

- A Stone minimum of 6 µm needs a friction of 0.009, of 8 µm 0.012 (coded form). Every reading of the formula puts the minimum **above** the 12 to 18 µm the demo's own route makes at friction 0.03. Stone's formula is therefore a context value and no floor; this is the known gap between the formula and foil practice that the Fleck-type models address.
- The printed C0 of R3-PLOS14 adds the strip's elastic term. For an aluminium strip on steel rolls that doubles the result; the paper tested steel on steel only.

### Answer to the package's question

**No published basis was found for solving a single-sheet roll gap from 8 down to 6 µm, and no validation.** In the four papers: no aluminium, no measured pass below 15 µm, no pass with force, width and roll diameter together. The one force validation of a Fleck-type model (R3-ISIJ24, stainless, 15 to 50 µm) works only with a friction fitted per pass, and is 46 to 60 % off with a fixed friction. Nothing read contradicts the tool's floors (they are scope decisions); nothing supports results between 6 and 8 µm beyond the tool's own model. The cover mark "below every published check" stays true. One paper is unread beyond its abstract.

**Verdict for package 13: not usable as a basis** (no validated model or measured pass in the range). Stone's printed form may be shown as a reference record beside the tool's value.

---

## 4. N.R2: the spray coefficient band (package 17)

### L2-YAM60. Yamamoto A. (1960) J. Japan Soc. Precision Eng. 26, no. 8 (issue 307):461-469, 10.2493/jjspe1933.26.461

- Read level: **FT** (open PDF from J-STAGE by DOI; a 9-page image scan in Japanese without a usable text layer; read on rendered page images). English abstract, symbols, Tables 2.1 to 2.3, eqs. (1) to (15), figure captions and the numbered conclusions read, the tables and eq. (5) at high zoom; the running Japanese text read in part. Figures not digitised. This replaces REC.
- What it is: a **single round liquid jet** from a glass tube (d0 = 2.45 mm, also 1.75 to 7.46 mm, height 10 d0) falling on a horizontal Bakelite plate. Local coefficient α on a 3 mm copper probe heated by steam from below (probe near 95 °C at most, liquid 25 to 30 °C, also near 10 and 50 °C). The plate is not heated; a footnote (p. 462) says α is the value without a thermal boundary layer and near the impact point close to the heated-plate value. It is not a spray and not a roll.
- Fluids (Table 2.1, p. 463): water; **white kerosene** (the abstract's "petroleum": 25.5 °C, specific gravity 0.783, c = 0.476 cal/g°C, K = 3.50e-4 cal/cm s °C, ν = 1.16e-2 cm²/s, Pr = 12.5); two spindle oils; a machine oil; rape oil; three sulphurised or chlorinated oils. Water: K = 14.6e-4, ν = 0.852e-2, Pr = 5.80. Range: Re0 about 10 to 3e4, Pr about 3 to 1100.
- Printed correlations: impact point, eq. (5): **`Nu0 = α0 d0/K = 1.25 Pr^0.45 Re0^0.45`**, `Re0 = 4Q/(π d0 ν)`. Means from the impact point to x = r/r0, eq. (13) with Table 2.2: `Nu = a Re0^b Pr^0.45`; area mean to x = 10: a = 0.21, b = 0.61; area mean to x = 20: 0.051, 0.74; radial mean to 10: 0.27, 0.59; radial mean to 20: 0.127, 0.65.
- Printed values (Table 2.3, Q = 1000 cm³/min, d0 = 2.45 mm): 60 spindle oil α0 = 0.28, α at x = 10 = 0.1 cal/cm² s °C, that is 11.7 and 4.2 kW/m²K `[computed, 1 cal/cm² s °C = 41 868 W/m²K]`. Eq. (5) gives 0.30 for that row: my reading of the equation is consistent with the table.
- Water against oils, as the paper says it: at equal flow, α0 and the means are "about 4 times or more" larger for water than for the water-insoluble oils (conclusion 5, p. 469; also p. 468). The oils have nearly the same α0; the more viscous, the lower the mean.
- `[computed, scripts/yam60_eval.py]` From the printed correlations and properties, water over kerosene is **3.4** at the impact point and **3.6 to 3.7** for the means; water over the spindle oils 3.5 at the impact point and 5 to 8 for the means.
- `[computed]` Kerosene, area mean within 12 mm of the jet axis: 4.3, 9.0, 13.8 kW/m²K at 0.3, 1.0, 2.0 l/min (mean impact density 11, 35, 71 l/m²s); water 15, 32, 49 kW/m²K. Basis: the small wetted disc under one jet.

### SN16. Horák et al. (2011) Engineering Mechanics 18(2):81-89

- Read level: **FT** (the journal's open PDF, text layer read in full; Figs. 5 to 8 read **by eye** on the rendered pages).
- What it is: a static austenitic steel plate 80 x 80 x 30 mm, heated to 250 °C and cooled by one full-cone nozzle (60°) at 150 mm, impingement density 12.75 l/m²s at 5 bar; coefficient from an inverse calculation, **averaged over the cooling history** (25 to 250 °C surface). Basis: the plate inside the spray footprint.
- Fluids: water (1, 3, 5, 7, 10 bar); "Oil 1 as an essential Al-plate rolling coolant" (1, 3, 5 bar; properties not printed; 15 % more flow than water at equal pressure); two emulsions; salt solutions.
- Text: water 3 to 6 times the oil at equal impingement density (p. 85); "about 3-5 times smaller cooling intensity" for low-viscosity oils (conclusions). Emulsion 2 % and 4 %: 84 and 79 % of water.
- By eye from Figs. 5 and 7: water about 16, 21 to 23, 30, 35 to 37, 43 to 44 kW/m²K at 1, 3, 5, 7, 10 bar; **oil about 4, 5.5 to 6.5, 10 kW/m²K at 1, 3, 5 bar** (8 to 15 kg/m²s). Fig. 8: oil 87, 82 and 65 % below water at 5 bar. Ratio at equal pressure about 4.1, 3.6, 3.0; at equal impingement density (Fig. 6) about 4 to 5.
- So an absolute coefficient for a low-viscosity aluminium rolling oil on a sprayed plate **is** published here, as a figure. The repository holds only the ratio.

### SN4. Tucker D., the nozzle maker's rotating-roll study (no date)

- Read level: **FT** (the maker's open PDF, text layer read in full, Table 3 in the source; Table 1 read on the rendered page; the curves of Figs. 15 to 26 not read). This replaces "EX through a search extract" for the result table.
- What it is: **water** on a rotating test roll at 1.0 m/s (also 2.5 m/s), test plate heated to 340 °C before each run, flat-jet nozzles of 60° (19.76 or 15.81 l/min at 5 bar, run at 4.2 and 6.5 bar for equal flow) or full cones (18.03 l/min at 5 bar), 100 or 150 mm stand-off, one to three rows. Nozzle pitch along the bar and the roll diameter are not printed (sensors at 55 mm centres).
- **Basis, as printed under Table 3: the average over the surface interval from +200 to -700 mm**, that is 900 mm of roll surface around the header, across all seven sensors. It is not the impact patch: the axes of the printed local curves run to 40 000 and 50 000 W/m²K (the curves themselves were not read here; the repository's spray note gives peaks of about 40 kW/m²K).
- Table 3, flat jets (the header prints "W/m2K"; the values are kW/m²K `[derived]`): one row 5.991 and 5.328 (6.797 at 150 mm); two rows 8.722, 10.255, 11.100 at 3, 5, 7 bar (larger nozzle) and 9.008, 10.942, 12.027 (smaller nozzle); three rows 14.040 and 15.004 (14.542 at 150 mm); 2.5 m/s 10.782 against 10.255 (+5 %). Full cones 10.030 to 16.706.
- The first reading's numbers (8.7, 10.3, 11.1; 6.0; 14.0; +5 %) are **confirmed** in the source.

### The band restated

- Arithmetic `[derived]`: water flat jets 6.0 to 14.0 kW/m²K (SN4, one to three rows, larger nozzle, 100 mm) divided by 3 to 6 (SN16) gives **1.0 to 4.7 kW/m²K**. With every flat-jet row of Table 3 (5.3 to 15.0) it is 0.9 to 5.0. L2-YAM60 supports the divisor: 3.4 to 3.7 for kerosene by its correlations, "4 or more" in its text.
- **Basis, corrected:** the band is a mean over **0.9 m of roll surface per header** (the averaging interval of SN4), for a surface cooled from 340 °C by water, scaled to oil by plate and jet tests. It is **not** a coefficient "on the wetted patch". On a work roll of 270 mm (the demo) the whole circumference is 0.85 m, so on a foil mill roll the band is close to a mean around the roll for one header `[derived]`.
- On the impact patch itself the measured oil values are higher: 4 to 10 kW/m²K (SN16, by eye, plate under a full cone at 8 to 15 kg/m²s) and 4 to 14 kW/m²K for a kerosene jet at 11 to 71 l/m²s (L2-YAM60, from its correlations). A footprint-equivalent coefficient compared with 1 to 4.7 would be marked ABOVE in cases that these two sources support.
- Suggested wording for `plausibility_band`: "1 to 4.7 kW/m²K as a mean over about 0.9 m of roll surface per header [derived from SN4 FT, SN16 FT, L2-YAM60 FT]; on the directly sprayed patch published oil values are 4 to 14 kW/m²K (SN16 by figure, L2-YAM60 by correlation)". The comparison through the wetted arc is right only if the arc is the surface length the spray and its run-off cover, not the impact line.
- Still missing: kerosene on a rotating roll, with flow exponent and averaging length.

**Verdict for package 17: reference record only**, with the corrected basis. The numbers 1 to 4.7 stand.

---

## 5. N.R8: TM-LB15 in full (package 14)

- Zhang K., Chen W., Fan Z., Chen X., Xiao C., Chen Y., Xu Y., Ni R., Wu H. (2025) Coatings 15(4):472, 10.3390/coatings15040472.
- Read level: **FT, text copy** (the complete article text, introduction to conclusions with Tables 1 to 9, in a third-party re-publication of the open-access article, reached through the Exa page fetch; the publisher's site refused my fetch tools with HTTP 403). The abstract is missing in that copy; figures were not seen. A long extract of the publisher's own HTML page (Exa search) agrees with it word for word in the passages below.
- Material: AA8021 foil for battery pouch laminate; foil thickness in the particle study **40 µm** (section 3.1.1; Table 8: 40, 38, 28, 22, 16 µm).

### Particle sizes

| Statement in the earlier digest | In the paper | Where |
|---|---|---|
| "particles of 55 to 83 µm do [perforate]" | **Wrong reading.** One melt inclusion, particle A, measured **55 µm x 83 µm**; it penetrated the foil. A second inclusion measured 61 µm (rolling direction) x 71 µm (transverse) | section 3.1.1, Figs. 2 and 4 |
| "Al-Fe particles of 2 to 3 µm do not perforate" | Confirmed: second-phase Al-Fe particles of 2 to 3 µm, "significantly smaller than ... the foil thickness (40 µm)", no perforation | section 3.1.1 |
| not in the digest | Filter-aid particle: about 32 µm, with a groove about 250 µm long; penetrated | section 3.1.2, Fig. 5 |
| not in the digest | Dust: SiO2 of about 10 µm started pinholes directly; Fe-Cr particles of about 35 µm made surface defects and are given a "limited contribution" | section 3.1.3, Table 5 |
| onset above 38 % | Confirmed: interface opens when the cumulative reduction exceeds 38 % (planted 461 x 435 µm oxide particle; pinhole at 75 %; a hole at 81 %, foil 15 µm) | section 4.1.1, conclusion 4 |
| pinhole area grows to about 50 %, heals near 83 % | Confirmed, Table 6 (four engineered holes at 0, 16, 51, 78, 83 %) and section 3.2.2 | Table 6 |

So perforating particles observed were about 10 µm (hard SiO2), 32 µm (filter aid) and 55 to 83 µm in their two axes (melt inclusions), all on 40 µm foil. The repository's own statement "10 to 70 µm" is a fair summary; "55 to 83 µm" as a range is not.

### Plant pinhole densities (section 4.2)

- "dual-stage filtration system (replacing conventional single-stage foam ceramic filters) reduces the pinhole density from **70 to <18 defects/10⁴ m²**. Post-optimization through system upgrades, pinhole occurrence is further suppressed to **<1 defect/10⁴ m²**." **Confirmed.**
- Correction of the digest: the step 70 to under 18 is the **melt** filter. The step to under 1 is "system upgrades", not specified. The oil filtration is described separately with no density number: filter cloth 90 to 110 g/m², pore about 20 to about 10 µm (confirmed); diatomite to bleaching earth 4:1, oil transparency 82 % to over 95 %.
- Not in the digest: an 8-month record that starts at **6 defects/10⁴ m²** and meets a premium benchmark of at most 1 defect/10⁴ m² from the fourth month (Fig. 13; the text copy prints "=1", the publisher's page "≤1").
- The gauge, product width and the plant of these densities are not stated in section 4.2; the paper's subject is pouch foil of about 40 µm. They are **not** counts for 6 to 7 µm foil.
- Table 9 (forward slip 0.43, 1.41, 3.06, 4.44, 4.25 % at 2, 38, 63, 75, 81 %) is as the repository has it; these are values of a formula without tension, not measurements.

**Verdict for package 14: reference record only (context).** The rule may quote: "on 40 µm pouch foil, perforation by a 10 µm silica particle, a 32 µm filter-aid particle and melt inclusions of 55 x 83 and 61 x 71 µm; 2 to 3 µm Al-Fe particles did not perforate; plant counts 70, under 18, under 1 per 10⁴ m² [TM-LB15 FT, text copy]", with the gauge stated.

---

## 6. N.R7 (tried, cheap): L2-YIN03, the nozzle-state table

- Read level: **FT, text copy** (the same document-library mirror, two OCR layers; unchanged).
- Table 1 "Status of the nozzles" lists nozzles 1 to 23 against the banks and the three states I, II, III. The open or closed marks are **symbols that the text copy does not carry**; only stray asterisks survive at nozzles 11, 16, 19, 20, with no legend. **Which nozzles were closed is not readable.**
- Readable beside it (p. 569): bank A cools the backup roll and stays open; bank B is the shape-control cooling; bank C is lubrication and base cooling and stays open; bank D is extra shape-control cooling; three states, two coils each. Eq. (1)'s text speaks of a centre nozzle zone and two edge zones.
- The footnote of Table 2 says the two speeds are the strip entry and exit speed, and the force header reads MN; both as the first reading found.
- It needs the page image, which sits behind the journal's captcha. **Not obtained.**

---

## What could not be obtained, and why

- The publisher's PDF or page image of L2-WAN97 and L2-YIN03: the journal site answers with a captcha. Everything on these two rests on OCR text of a third-party mirror.
- R3-MET26 beyond its abstract: the publisher's site returned HTTP 403 to every fetch tool I have; I did not try other hosts.
- The two closed minimum-thickness papers of 2017 and 2019: paywalled, not sought.
- The figures of TM-LB15, SN4 (curves) and L2-YAM60 (curves): not read or not digitised.
- Kerosene on a rotating roll: still not published as far as these sources go.
