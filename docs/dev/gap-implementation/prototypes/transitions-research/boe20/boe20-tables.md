# TR-BOE20: transcription of tests 5B, 10B, 6 and 11

Source: Boemer D. (2020) "Numerical modeling of friction in lubricated cold rolling", PhD thesis,
University of Liège. Open repository record https://orbi.uliege.be/handle/2268/245441, file
`THESIS_BOEMER_2020.pdf` (591 PDF pages, sha256 `1c32f40b...de12a8`, fetched 2026-11-25).

Read status: **`FT`** throughout, from the text layer of the PDF (`pdftotext -layout`); page 408
was also read as a page image and agrees with the text layer. Printed page number = PDF page
minus 34. Nothing here is `EX`. Values marked `[computed]` are not printed in the thesis; they
are derived here from printed values by `boe20_build_and_check.py`.

Sections read: 3.1 (pp. 51-61), 3.2.1 and 3.2.3 (pp. 61-69), 3.3, appendix E in full
(pp. 399-421), 5.2.1 with Tab. 5.1 (pp. 172-174), Tab. 5.4, 5.3.2.1, 5.4.3, 5.4.4 with Tab. 5.7
and 5.8, appendix P.1 with Tab. P.1, 4.5.2.3/4.5.2.4 (the rate and thermal terms). Not read:
the cited campaign documents (thesis refs [150], a 2018 PhD thesis on ultrasonic roll-gap
measurements, and [188], the 2015 European research-fund report of the roll-gap-sensor project).

---

## 1. Frame and units of every quantity

| quantity | symbol, unit as printed | frame, as the thesis defines it | tag |
|---|---|---|---|
| rolling speed | `v_r`, mm/s and m/min | mean peripheral speed of top and bottom roll (Eq. E.6) | FT p. 400 |
| elongation | `e_x`, % | `(l_out - l_in)/l_in`; a **recorded channel** | FT p. 60, 400 |
| exit thickness | `t_out`, mm | **not gauged**: `t_in/(1 + e_x)` by volume constancy (Eq. E.7) | FT p. 400 |
| reduction | `r`, % | `(t_in - t_out)/t_in` (Eq. E.8) | FT p. 401 |
| back / front tension | `sigma_in`, `sigma_out`, MPa | **stress**: tension load divided by `t_in w_in` and by `t_out w_out` (Eq. E.9). Loads were recorded in t (p. 60; nomenclature says kgf). Only one width `w` per coil is printed, so `w_in = w_out = w` in effect | FT p. 401 |
| strip temperatures | `T_in`, `T_out`, °C | strip temperature at entry and exit (recorded channels); `T` (bar) is their mean (Eq. E.10), "obviously an assumption" for the bite | FT p. 61, 401 |
| rolling force per width | `F_r`, N/mm | `g L_r / w`, `g = 9.81 m/s2`, `L_r` the rolling load in t, `w` the **strip** width (Eq. E.11) | FT p. 401 |
| rolling load | `L_r`, t | recorded channel, mass units | FT p. 60 |
| forward slip | `s_f`, % | `(v_out - v_r)/v_r` (Eq. 2.5); recorded channel | FT p. 60 |
| rolling torque per width | `M_r`, "kN" | "computed by averaging the torque of both rolls (with sign correction due to different torque orientations) and dividing this average torque by the width of the strip". So: **per one roll, per unit strip width**; kN = kN·m per m. Recorded channels are "torque of the top roll" and "of the bottom roll" in N·m. Where it is sensed (spindle, motor) is **not printed** | FT p. 61, 401 |
| motor power | - | **not printed** (only the 300 kW drive rating) | - |
| steady flag | Yes / Almost (x) / No (x) | judged by eye from time plots of speed, exit thickness, tensions, force, slip: "subjective and debatable in a lot of cases" | FT p. 400 |

Reading of the torque frame, checked `[computed]`: with `M_r` taken per roll, the lever arm
`(M_r + R (sigma_out t_out - sigma_in t_in)/2) / F_r` is 0.38 to 0.49 of the undeformed contact
length `sqrt(R (t_in - t_out))` in all 28 rows, and the drive power of both rolls
`2 M_r w v_r / R` stays at or below 152 kW (rating 300 kW). Positive `M_r` is driving.

To convert: tension force `= sigma x t x w` with `w` = 75 mm (S2: tests 5B, 10B) or 100 mm
(S1: tests 6, 11), `t = t_in` at entry and the row's `t_out` at exit. Torque per roll
`= M_r x w`.

---

## 2. Mill (`FT`, Sec. 3.1.1, Tab. 3.1, p. 52)

| item | value |
|---|---|
| type | semi-industrial pilot mill, single stand, used two-high; load by hydraulic screw; tensions by tension bridles between coiler and uncoiler |
| work-roll diameter | 391 mm (model tables use `R0` = 195.5 mm) |
| barrel width | 300 mm |
| load capacity | 1.96 MN |
| maximum rolling speed | 1500 m/min |
| roll gap | 0.05 - 4 mm |
| strip width | 50 - 200 mm |
| mill drive | 300 kW |
| coiler, uncoiler | 110 kW each |
| tension bridles | 70 kW each; max. force 4216 kgf at 100 m/min, 222 kgf at 1500 m/min |
| strip angle at bite entry | 0.7° to the horizontal |
| roll material, roll E and nu | **not printed** as data. The model tables use `E_r` = 210000 MPa, `nu_r` = 0.3, stated as "classical values of steel since no other values could be found in the experimental data" (p. 172) |
| mill modulus, roll crown, roll temperature | not printed |

Campaign date: March 2014 (p. 52).

## 3. Strip (`FT`, Sec. 3.1.2, pp. 52-56)

| | S1 (tests 6, 11) | S2 (tests 5B, 10B) |
|---|---|---|
| grade as printed | "DD14 Ti grade steel after hot rolling" (ref. EN 10111) | "DC06 grade aluminium-killed steel after cold rolling" (ref. EN 10130) |
| entry thickness | 2.8 mm | 0.75 mm |
| width | 100 mm | 75 mm |
| Ludwik law `sigma_Y = A + B (eps_p)^n` (Eq. 3.3, Tab. 3.3b) | A 263 MPa, B 338 MPa, n 0.356 | A 776 MPa, B 147 MPa, n 1.52 |
| Smatch law `sigma_Y = (A + B eps_p)(1 - C exp(-D eps_p)) + E` (Eq. 3.2, Tab. 3.3a) | A 451 MPa, B 152 MPa, C 0.3, D 9.13, E 0 | A 757 MPa, B 156 MPa, C 0, D 0, E 0 |
| strip E, nu, density, specific heat | 210000 MPa, 0.3, 7850 kg/m3, 500 J/(kg °C): **author's assumed standard values**, not measured (p. 172) | same |

- Strain: `eps = (2/sqrt(3)) ln(t_in / t_s)` (Eq. 3.1), from the thickness as delivered to the
  pilot mill. Model tables set the initial plastic strain to 0 (Tab. 5.1). No table of the
  measured curve is printed; only the fitted constants and Fig. 3.3 (strain axis 0 to 1).
- How measured: plane-strain compression tests "at low deformation speeds" (about 0.02 1/s);
  the yield values "were measured during the rolling process and not after the final heat
  treatment". So `sigma_Y` is the effective (von Mises) yield stress; the plane-strain factor
  `2/sqrt(3)` is applied separately in the thesis (Eq. 3.11).
- **Strain-rate term: not measured.** "Thermo-viscoplastic effects were unfortunately not
  measured" (p. 54). Temper or prior cold work of S2: not printed beyond "after cold rolling".
- The Ludwik fit is "very good for important plastic strains, while some discrepancies exist
  at low strains" (p. 56). `[computed]` at zero strain Smatch gives 316 MPa and Ludwik 263 MPa
  for S1; at strain 0.3 they give 487 and 483 MPa.
- A third product S3 (DC06, 0.634 mm x 100 mm; Ludwik 638, 180 MPa, 1.31; Smatch 624, 186, 0, 0,
  0) is not used by the four tests.

## 4. Lubricant (`FT`, Sec. 3.1.3, pp. 56-59)

All four tests: **pure (neat) oil** by the "flexible lubrication" circuit (direct application,
4 nozzles with transverse flow, top and bottom of strip and both rolls; Fig. 3.4 draws these
nozzles upstream of the bite with a 1.5 m dimension), oil at **60 °C**. No recirculated emulsion, no water cooling
stated. Flow rate per test: not printed (pumps: max. 1 m3/h at 10 bar).

| | L1 (tests 10B, 11), the more viscous | L3 (tests 5B, 6) |
|---|---|---|
| product name | not printed | not printed |
| `A1` [°C] | 102.77 | 49.64 |
| `A2` [1/MPa] | 0.000226 | 0.000365 |
| `b1` [1/MPa] | 0.00573 | 0.00578 |
| `b2` | -0.547 | -0.565 |
| `C1` | 15.95 | 16.11 |
| `C2` [°C] | 26.98 | 26.00 |
| `eta_g` | 10^6 MPa·s (= 10^12 Pa·s, Eq. 4.195) | same |
| `Tg(0)` [°C] | -73.16 | -85.96 |
| solidification | above 200 MPa at 40 °C, above 600 MPa at 75 °C | above 200 MPa at 40 °C, above 500 MPa at 75 °C |

Law (Eq. 3.4, extended WLF), `p` in MPa, `T` in °C:
`log10 eta = log10 eta_g - C1 (T - Tg(p)) F(p) / (C2 + (T - Tg(p)) F(p))`,
`Tg(p) = Tg(0) + A1 ln(1 + A2 p)`, `F(p) = (1 + b1 p)^b2`.
Measured by a coaxial-cylinder rheometer at atmospheric pressure and a falling-ball viscometer
at pressure (thesis ref. [44]); the measured points are shown only in Fig. 3.5 (40, 75, 110,
150 °C; 0 to 1000 MPa).

- **Viscosity at stated temperatures: no single value is printed**, and no pressure coefficient.
  `[computed]` from the printed law at atmospheric pressure: L3 0.0443 Pa·s at 40 °C, 0.0212 at
  60 °C, 0.0135 at 75 °C; L1 0.132, 0.0546, 0.0321 Pa·s. Tangent pressure coefficient
  `d ln(eta)/dp` at `p = 0`, 60 °C: L3 1.61e-8 1/Pa, L1 1.70e-8 1/Pa.
- Density: 0.91 g/cm3 at 20 °C for all three oils, with a Tait equation (Eq. 3.5-3.8, constants
  from the literature: thermal expansion 0.0008 1/°C, `K0' = 11`, `K00 = 9000 MPa`,
  `beta_K = -0.0065 1/°C`).

## 5. Roughness assigned to each test (`FT`, Tables E.20, E.38, E.23, E.41)

Not measured in the test itself: roll values are those "measured closest in time", strip values
those of a measured coil of the same material. Profilometer on a cast of the roll surface.

| test | rolls after coil / strip of coil | `Ra` roll top, bottom [µm] | `Ra` strip [µm] | `Rq` roll, strip, composite (triangular) [µm] | `Rq` roll, strip, composite (Christensen) [µm] | peaks/cm: roll top, bottom, strip, composite | half spacing `l` [µm] |
|---|---|---|---|---|---|---|---|
| 5B | 5 / 4 | 0.651, 0.617 | 0.101 | 0.732, 0.117, 0.741 | 0.773, 0.123, 0.783 | 103.0, 92.0, 0.0, 97.5 | 51.28 |
| 10B | 11 / 4 | 0.577, 0.563 | 0.101 | 0.658, 0.117, 0.668 | 0.695, 0.123, 0.706 | 73.0, 75.0, 0.0, 74.0 | 67.57 |
| 6 | 5 / 2 | 0.651, 0.617 | 1.505 | 0.732, 1.738, 1.886 | 0.773, 1.835, 1.991 | 103.0, 92.0, 75.0, 87.7 | 57.00 |
| 11 | 11 / 2 | 0.577, 0.563 | 1.505 | 0.658, 1.738, 1.858 | 0.695, 1.835, 1.962 | 73.0, 75.0, 75.0, 74.5 | 67.11 |

- "As printed": the top and bottom labels of the roll values after coil 5 and after coil 11 are
  **exchanged between Table 3.2 (p. 55) and appendix E**. Table 3.2 gives top 0.617 µm / 92
  peaks, bottom 0.651 / 103 after coil 5, and top 0.563 / 75, bottom 0.577 / 73 after coil 11.
  The mean used downstream is unaffected.
- Strip detail (Table 3.4): coil 2 (S1) `Ra` 1.505, `Rz` 9.653, `Rmax` 12.09, `Rt` 12.50 µm,
  75 peaks/cm, `Rsk` -0.09; coil 4 (S2) 0.101, 1.136, 1.360, 1.481 µm, 0 peaks/cm, -2.38.
- Roll detail after coil 5 (Table 3.2, labels as printed there): top `Rz` 4.621, `Rmax` 5.841,
  `Rt` 5.841 µm, `Rsk` -0.34; bottom 4.567, 5.494, 5.917 µm, -0.18. After coil 11: top 4.204,
  4.882, 5.194 µm, -0.53; bottom 4.065, 4.823, 4.991 µm, -0.33.
- Surface lay (Peklenik parameter): not measured (p. 172).

---

## 6. The speed points

Columns as printed. All rows `FT`. `sigma` are stresses, `M_r` is per roll per unit strip width.

### Test 5B - S2, pure L3 at 60 °C. Tables E.19-E.21, p. 408. Coil 5, `t_in` 0.75 mm, `w` 75 mm

| steady | `v_r` mm/s | m/min | `e_x` % | `r` % | `t_out` mm | `sigma_in` MPa | `sigma_out` MPa | `T_in` °C | `T_out` °C | `T` mean °C | `F_r` N/mm | `L_r` t | `s_f` % | `M_r` kN | data file |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Yes | 8303 | 498.2 | 30.0 | 23.1 | 0.577 | 113.2 | 189.0 | 25 | 111 | 68 | 7061 | 54.0 | 3.59 | 16.4 | 2014-03-05_16.26.43 |
| Yes | 6647 | 398.8 | 29.9 | 23.0 | 0.577 | 117.3 | 187.3 | 25 | 108 | 67 | 7172 | 54.8 | 3.97 | 16.6 | same |
| Yes | 4964 | 297.8 | 29.3 | 22.7 | 0.580 | 116.7 | 185.3 | 25 | 104 | 65 | 7372 | 56.4 | 4.56 | 16.9 | same |
| Yes | 3291 | 197.5 | 28.4 | 22.1 | 0.584 | 122.0 | 184.3 | 25 | 94 | 60 | 7655 | 58.5 | 5.31 | 17.0 | same |
| Yes | 1633 | 98.0 | 29.5 | 22.8 | 0.579 | 119.6 | 180.0 | 25 | 82 | 54 | 8801 | 67.3 | 6.69 | 19.3 | same |
| Yes | 794 | 47.6 | 29.5 | 22.8 | 0.579 | 117.4 | 183.0 | 25 | 63 | 44 | 9836 | 75.2 | 7.75 | 20.8 | same |
| Yes | 375 | 22.5 | 29.7 | 22.9 | 0.578 | 120.5 | 199.9 | 26 | 40 | 33 | 10713 | 81.9 | 8.69 | 21.6 | same |
| Yes | 371 | 22.2 | 30.1 | 23.2 | 0.576 | 120.2 | 198.0 | 25 | 53 | 39 | 10753 | 82.2 | 8.79 | 21.6 | 2014-03-05_17.44.35 |

### Test 10B - S2, pure L1 at 60 °C. Tables E.37-E.39, p. 414. Coil 10, `t_in` 0.75 mm, `w` 75 mm

| steady | `v_r` mm/s | m/min | `e_x` % | `r` % | `t_out` mm | `sigma_in` MPa | `sigma_out` MPa | `T_in` °C | `T_out` °C | `T` mean °C | `F_r` N/mm | `L_r` t | `s_f` % | `M_r` kN | data file |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Yes | 8311 | 498.7 | 30.1 | 23.1 | 0.576 | 113.2 | 188.1 | 25 | 103 | 64 | 6756 | 51.7 | 2.69 | 15.6 | 2014-03-07_15.20.05 |
| Yes | 6632 | 397.9 | 30.0 | 23.1 | 0.577 | 116.4 | 187.2 | 25 | 100 | 62 | 6679 | 51.1 | 2.65 | 15.5 | same |
| Yes | 4964 | 297.8 | 29.4 | 22.7 | 0.580 | 121.0 | 186.8 | 25 | 93 | 59 | 6555 | 50.1 | 2.62 | 15.4 | same |
| Yes | 3297 | 197.8 | 29.5 | 22.8 | 0.579 | 120.0 | 184.8 | 25 | 82 | 53 | 6587 | 50.4 | 3.18 | 15.2 | same |
| Yes | 1623 | 97.4 | 28.3 | 22.0 | 0.585 | 116.4 | 178.6 | 25 | 55 | 40 | 7034 | 53.8 | 4.93 | 15.5 | same |
| Yes | 792 | 47.5 | 30.0 | 23.1 | 0.577 | 118.5 | 186.6 | 25 | 38 | 32 | 7885 | 60.3 | 6.59 | 17.2 | same |
| Yes | 373 | 22.4 | 30.1 | 23.1 | 0.576 | 122.1 | 200.1 | 25 | 31 | 28 | 8768 | 67.0 | 7.84 | 18.3 | same |

"As printed": the coil table in this section is captioned "Table E.37: Test 10A - coil." It
sits in Sec. E.13 (Test 10B) and lists coil 10, S2, 0.75 mm, 75 mm; a caption slip.

### Test 6 - S1, pure L3 at 60 °C. Tables E.22-E.24, p. 409. Coil 6, `t_in` 2.8 mm, `w` 100 mm

| steady | `v_r` mm/s | m/min | `e_x` % | `r` % | `t_out` mm | `sigma_in` MPa | `sigma_out` MPa | `T_in` °C | `T_out` °C | `T` mean °C | `F_r` N/mm | `L_r` t | `s_f` % | `M_r` kN | data file |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Yes | 6643 | 398.6 | 29.7 | 22.9 | 2.158 | 37.4 | 119.9 | 25 | 86 | 56 | 6885 | 70.2 | 3.39 | 22.3 | 2014-03-06_11.01.26 |
| Yes | 4972 | 298.3 | 30.0 | 23.1 | 2.154 | 37.6 | 119.8 | 25 | 83 | 54 | 6816 | 69.5 | 3.39 | 22.1 | same |
| Yes | 3297 | 197.8 | 30.5 | 23.4 | 2.146 | 36.6 | 120.3 | 25 | 80 | 53 | 6767 | 69.0 | 3.59 | 21.5 | same |
| Yes | 1629 | 97.7 | 30.3 | 23.3 | 2.148 | 37.9 | 117.9 | 25 | 75 | 50 | 6566 | 66.9 | 3.73 | 20.8 | same |
| Yes | 791 | 47.5 | 29.9 | 23.0 | 2.155 | 37.3 | 117.5 | 25 | 70 | 47 | 6361 | 64.8 | 4.24 | 19.0 | same |
| Yes | 379 | 22.7 | 29.7 | 22.9 | 2.158 | 43.7 | 115.8 | 25 | 66 | 46 | 6138 | 62.6 | 4.29 | 19.6 | same |
| Yes | 377 | 22.6 | 29.7 | 22.9 | 2.159 | 44.5 | 115.5 | 25 | 63 | 44 | 6115 | 62.3 | 4.32 | 19.7 | 2014-03-06_11.11.28 |

### Test 11 - S1, pure L1 at 60 °C. Tables E.40-E.42, p. 415. Coil 11, `t_in` 2.8 mm, `w` 100 mm

| steady | `v_r` mm/s | m/min | `e_x` % | `r` % | `t_out` mm | `sigma_in` MPa | `sigma_out` MPa | `T_in` °C | `T_out` °C | `T` mean °C | `F_r` N/mm | `L_r` t | `s_f` % | `M_r` kN | data file |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **No (`sigma_in`)** | 6641 | 398.4 | 29.4 | 22.7 | 2.164 | 39.4 | 118.5 | 25 | 95 | 60 | 6663 | 67.9 | 2.40 | 22.1 | 2014-03-10_14.51.03 |
| Yes | 4974 | 298.4 | 30.1 | 23.1 | 2.153 | 36.5 | 119.0 | 25 | 94 | 60 | 6636 | 67.6 | 2.47 | 21.3 | same |
| Yes | 3295 | 197.7 | 30.5 | 23.4 | 2.146 | 37.2 | 118.7 | 25 | 90 | 58 | 6555 | 66.8 | 2.46 | 21.0 | same |
| Yes | 1621 | 97.2 | 30.4 | 23.3 | 2.148 | 37.2 | 117.9 | 25 | 84 | 55 | 6380 | 65.0 | 2.84 | 19.9 | same |
| Yes | 789 | 47.4 | 29.9 | 23.0 | 2.156 | 37.3 | 117.5 | 25 | 75 | 50 | 6170 | 62.9 | 3.32 | 18.3 | same |
| Yes | 371 | 22.2 | 29.5 | 22.8 | 2.163 | 43.9 | 115.4 | 26 | 56 | 41 | 5977 | 60.9 | 3.52 | 19.0 | same |

Things to note in these rows:

- Tensions are not constant along a series. Entry: 113 to 122 MPa (S2), 36.5 to 44.5 MPa (S1).
  Exit: 179 to 200 MPa (S2), 115 to 120 MPa (S1). The slowest point of each series has the
  largest deviation (exit +12 MPa on S2, entry +7 MPa on S1).
- Exit thickness varies point to point (S2 0.576 to 0.585 mm, S1 2.146 to 2.164 mm) because
  the elongation does (28.3 to 30.5 %). The thesis itself reruns its model with each row's
  `t_out`, `sigma_in`, `sigma_out` and warns against the "ideal" constant set (Sec. 5.3.2.1).
- The torque does not follow the force: in 5B force falls 34 %, torque 24 %; in 6 force rises
  12 %, torque 14 %; in 6 and 11 the torque has a minimum at 47 m/min.
- Strip exit temperature rises with speed (40 to 111 °C in 5B). The two repeat rows at the
  slowest speed differ in `T_out` (5B: 40 against 53 °C; 6: 66 against 63 °C) with force and
  slip within 0.4 % and 0.1 %-point.
- Sec. 3.1.4 says the force is converted "in kN/mm"; the tables print N/mm ("as printed").

---

## 7. How forward slip was measured; uncertainties

- **Forward slip method: not printed.** The thesis lists "Forward slip `s_f` in [%]" among the
  channels "recorded by the mill control system" (p. 60) and defines it by Eq. 2.5. Which two
  speeds are compared and by which sensors (roll encoder against a deflector roll, laser
  velocimeter, marks) is not said in the sections read; the campaign documents [150], [188]
  would hold it.
- The same holds for the elongation channel (from which `t_out` is derived) and for the
  temperature and torque sensors: named, not described.
- **Measurement uncertainties: none stated** for any channel.
- What is printed instead: (a) one reproducibility pair, Chap. 5 footnote 1 (p. 171): nominally
  identical conditions at 400 m/min in Tests 4B and 5A (emulsion plus 20 % L3) differ by 3 % in
  force (7511 against 7281 N/mm) and 8 % in forward slip (4.59 against 4.22 %); (b) the steady
  flag is subjective; (c) values are rounded as printed (force to 1 N/mm, slip to 0.01 %-point,
  torque to 0.1 kN, tensions to 0.1 MPa, temperatures to 1 °C, elongation to 0.1 %-point, which
  alone is ±0.0002 mm (S2) and ±0.0008 mm (S1) of exit thickness `[computed]`).

## 8. The author's own model inputs and fits (not measurements)

Given so that nobody mistakes them for data. `FT` Tab. 5.1, 5.4, 5.7, 5.8, P.1 and Sec. 5.4.3.

| test | row modelled | boundary friction `mu_C` | thermal softening `m` | rate coefficient `eta_s` | oil temperature in model |
|---|---|---|---|---|---|
| 5B | 197.5 m/min ("5B-4") | 0.08 first, 0.11 fitted | 0.65 fitted | off | 60, then 65 °C fitted |
| 10B | 197.8 m/min ("10B-4") | 0.11 (taken from 5B) | 0.65 | off | 65 °C |
| 6 | 197.8 m/min ("6-3") | 0.11 at start, 0.08 fitted | 0.48 fitted | 0.06 chosen as "realistic" | 60 °C |
| 11 | 197.7 m/min ("11-3") | 0.08 (taken from 6) | 0.48 | 0.06 | 60 °C |

Law used for those fits: `sigma_Y (1 + eta_s ln(D/D0)) (1 - ((T - T0)/(Tm - T0))^m)`, `D0` 1 1/s,
`T0` 25 °C, `Tm` 1500 °C (Eq. 4.59-4.62; defaults stated in Sec. 4.5.2.3-4). The thesis says of
these constants that they "were not measured in the context of the data in Chap. 3". For 10B it
reports that its full-film model did not converge at about 400 and 500 m/min.

Thesis readings relevant to a benchmark: the force rise in tests 6 and 11 is attributed to rate
hardening (Sec. 3.2.1.2); the slight rise of force and slip "at higher rolling
speeds" in 10A and 10B to viscous friction, roll heating or, less likely, starvation (Sec. 3.2.3).

---

## 9. All tests of the campaign (`FT`, Tab. 3.6 and appendix E)

FL = direct application ("flexible lubrication"), RE = recirculated emulsion. Rolls 391 mm in
all. Rows counted from the text layer by the script.

| test | sec., pp. | coil, strip | lubrication (temperature) | varied | rows (steady "Yes") | speed m/min | elongation % |
|---|---|---|---|---|---|---|---|
| 1 | E.1, 402 | 1, S1 2.8 x 100 | RE 1.95 % L2 (50 °C) | speed | 7 (3) | 22.5 - 398.8 | 27.2 - 31.1 |
| 2 | E.2, 403 | 2, S1 | RE 1.95 % L2 (50) + FL emulsion 20 % L3 (60) | speed | 6 (5) | 22.4 - 397.9 | 29.0 - 30.6 |
| 3 | E.3, 404 | 3, S1 | three lubrication states, down to none | lubrication | 3 (3) | 298 | 29.7 - 30.2 |
| 4A | E.4, 405 | 4, S2 0.75 x 75 | RE 2.25 % L2 (50) | speed | 9 (9) | 22.6 - 499.3 | 28.8 - 30.1 |
| 4B | E.5, 406 | 4, S2 | RE 1.95 % L2 (50) + FL emulsion 20 % L3 (60) | speed | 7 (7) | 22.4 - 499.0 | 29.5 - 30.3 |
| 5A | E.6, 407 | 5, S2 | RE 2 % L2 + FL emulsion 0 / 5 / 20 % L3 | lubrication | 4 (4) | 398 (3), 22.6 (1) | 29.6 - 29.9 |
| **5B** | E.7, 408 | 5, S2 | FL pure L3 (60) | speed | 8 (8) | 22.2 - 498.2 | 28.4 - 30.1 |
| **6** | E.8, 409 | 6, S1 | FL pure L3 (60) | speed | 7 (7) | 22.6 - 398.6 | 29.7 - 30.5 |
| 7 | E.9, 410 | 7, S1 | FL pure L3 (60) | elongation | 6 (6) | 97 | 5.1 - 40.0 |
| 8 | E.10, 411 | 8, S2 | FL pure L3 (60) | elongation | 5 (5) | 97 | 4.9 - 40.0 |
| 9 | E.11, 412 | 9, S3 0.634 x 100 | FL pure L3 (**40**) | speed | 3 (1) | 696.7 - 1195.4 | 29.6 - 30.7 |
| 10A | E.12, 413 | 10, S2 | FL pure L1 (**40**) | speed | 4 (3) | 22.5 - 499.0 | 29.7 - 30.0 |
| **10B** | E.13, 414 | 10, S2 | FL pure L1 (60) | speed | 7 (7) | 22.4 - 498.7 | 28.3 - 30.1 |
| **11** | E.14, 415 | 11, S1 | FL pure L1 (60) | speed | 6 (5) | 22.2 - 398.4 | 29.4 - 30.5 |
| 12A | E.15, 416 | 12, S3 | FL pure L1 (40) | speed | 6 (4) | 22.4 - 1197.2 | 29.8 - 31.2 |
| 12B | E.16, 417 | 12, S3 | RE 2 % L1 (50) | - | 1 (1) | 22.7 | 30.3 |
| 13 | E.17, 418 | 13, S1 | RE 2 % L1 (50) | speed | 6 (5) | 22.5 - 398.3 | 29.0 - 30.3 |
| 14A | E.18, 419 | 14, S2 | FL pure L1 (60) | elongation | 9 (7) | 97 | 4.9 - 49.5 |
| 14B | E.19, 420 | 14, S2 | FL pure L1 (60) | elongation | 4 (1) | 499 | 9.6 - 39.2 |
| 15 | E.20, 421 | 8 (rest), S2 | FL pure L3 (60) | elongation | 3 (3) | 48 | 11.1 - 50.5 |

Pure-oil speed series of the same kind, beyond the four: **10A** (L1 at 40 °C, S2, four points),
**12A** (L1 at 40 °C, S3, six points up to 1197 m/min) and **9** (L3 at 40 °C, S3, three points,
one steady). Few points, so they are given here (`FT`, Tables E.36, E.45, E.33; same columns):

| test | steady | m/min | `e_x` % | `t_out` mm | `sigma_in` | `sigma_out` | `T_in` | `T_out` | `F_r` N/mm | `L_r` t | `s_f` % | `M_r` kN |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10A | Yes | 499.0 | 30.0 | 0.577 | 113.1 | 190.2 | 25 | 100 | 6870 | 52.5 | 3.01 | 15.8 |
| 10A | No (`t_out`) | 197.7 | 29.8 | 0.578 | 118.7 | 184.0 | 25 | 81 | 6596 | 50.4 | 3.25 | 15.6 |
| 10A | Yes | 47.8 | 29.7 | 0.578 | 116.3 | 183.3 | 25 | 33 | 7935 | 60.7 | 6.63 | 17.2 |
| 10A | Yes | 22.5 | 29.8 | 0.578 | 123.1 | 202.7 | 25 | 35 | 8605 | 65.8 | 7.84 | 17.9 |
| 12A | Almost (`sigma_in`) | 1197.2 | 29.8 | 0.488 | 137.0 | 221.9 | 25 | 105 | 5314 | 54.2 | 3.92 | 11.8 |
| 12A | Yes | 695.6 | 30.1 | 0.487 | 136.4 | 226.4 | 25 | 95 | 5217 | 53.2 | 4.15 | 11.5 |
| 12A | No (`sigma_out`) | 398.4 | 30.2 | 0.487 | 133.5 | 221.1 | 25 | 89 | 5092 | 51.9 | 3.99 | 11.3 |
| 12A | Yes | 198.2 | 30.0 | 0.488 | 141.4 | 223.9 | 25 | 69 | 4825 | 49.2 | 3.69 | 11.0 |
| 12A | Yes | 97.2 | 31.2 | 0.483 | 137.6 | 220.3 | 25 | 42 | 5018 | 51.1 | 5.90 | 10.6 |
| 12A | Yes | 22.4 | 30.7 | 0.485 | 147.3 | 235.6 | 25 | 26 | 5827 | 59.4 | 8.28 | 11.8 |
| 9 | Yes | 1195.4 | 29.9 | 0.488 | 137.3 | 227.5 | 25 | 102 | 5436 | 55.4 | 2.24 | 14.0 |
| 9 | No (`F_r`) | 995.9 | 30.7 | 0.485 | 135.4 | 232.3 | 25 | 107 | 5028 | 51.3 | 3.50 | 11.3 |
| 9 | Almost (`s_f`) | 696.7 | 29.6 | 0.489 | 139.1 | 230.0 | 25 | 100 | 4938 | 50.3 | 3.96 | 10.5 |

These three were typed from the text layer and are **not** covered by the row-by-row check of
the script (it checks the four tests only); they are not in the JSON. Roughness for them:
10A as 10B; 12A rolls after coil 12 (`Ra` 0.563, 0.569 µm), strip of coil 12 (0.189 µm); 9 rolls
after coil 5, strip of coil 12. "As printed" in other tests, seen in passing: test 13, last row
(22.5 m/min) has `sigma_out` 52.2 MPa, slip 1.69 %, torque 32.2 kN against about 117 MPa, 4 %
and 19 kN in the row above; test 15 prints `T_out` 25 °C in all three rows; test 7 has negative
torques (-12.7, -6.7, -13.9 kN) at 5 to 10 % elongation, as the tension difference requires.

---

## 10. Checks (`boe20_build_and_check.py`, output in `check_output.txt`)

Run: `python3 -I boe20_build_and_check.py txt/thesis_layout.txt <repo>/docs/dev/gap-implementation/prototypes/transitions-research/tr_checks.py boe20_tables.json`. **Mismatches: 0.**

| check | result |
|---|---|
| A. hand transcription against the text layer, 28 rows x 15 fields | identical |
| B. `v` m/min from mm/s (Eq. E.6 output) | within rounding (max 0.06 m/min) |
| B. `t_out = t_in/(1 + e_x)` | within rounding of `e_x` (max 0.0005 mm S2, 0.0009 mm S1) |
| B. `r = (t_in - t_out)/t_in` | max 0.06 %-point; the printed `r` was evidently computed from unrounded values |
| B. mean temperature | exact to the printed rounding |
| B. `F_r = 9.81 L_r / w` | max 6.4 N/mm (`L_r` is rounded to 0.1 t, worth 13 N/mm on 75 mm); confirms `w` = 75 mm for S2 and 100 mm for S1 as the divisor |
| C. `Rq`, composite `Rq`, composite peak count, `l` from `Ra` and peak counts | reproduce the printed values |
| C. roll labels against Table 3.2 | top and bottom exchanged for the measurements after coil 5 and 11 (all four tests) |
| D. means quoted in Sec. 5.3.2.1 for 5B (118.1 MPa, 187.0 MPa, 0.577 mm) | reproduced from the first seven rows |
| D. model-table rows (Tab. 5.1/5.4, 5.7, 5.8, P.1) | each equals its appendix row |
| D. footnote percentages 3 % and 8 % | 3.1 % and 8.1 % |
| F. `[computed]` drive power of both rolls | 5 to 152 kW, below the 300 kW rating |

Not printed in the thesis, hence nothing to recompute: mean flow stress, power, tension forces.
`[computed]` mean of the Ludwik law over each pass (`A + B e1^n/(n+1)`): 784.7 to 785.6 MPa for
S2, 424.9 to 426.7 MPa for S1 over the rows' actual exit thicknesses.

## 11. Against the repository's transcription (`tr_checks.py`) and SPEC25 assumptions

- Every speed, force and slip value in `tr_checks.py` equals the thesis. No digit differs.
- Three thesis rows are absent from `tr_checks.py`: the 5B repeat at 22.2 m/min (10753 N/mm,
  8.79 %, second data file), the test 6 repeat at 22.6 m/min (6115 N/mm, 4.32 %, second data
  file), and the test 11 point at 398.4 m/min (6663 N/mm, 2.40 %), which the thesis flags
  "No (`sigma_in`)", not steady.
- Tensions assumed 100 MPa both sides in SPEC25: the thesis has entry 113 to 122 MPa and exit
  179 to 200 MPa for 5B and 10B, entry 36.5 to 44.5 MPa and exit 115 to 120 MPa for 6 and 11.
- Exit gauges taken as 0.578 and 2.16 mm in SPEC25: per row 0.576 to 0.585 mm and 2.146 to
  2.164 mm (S1 mean 2.155 mm), and derived from elongation, not gauged.
- Width taken as 0.1 m for all four in SPEC25: 75 mm for 5B and 10B, 100 mm for 6 and 11.
- Roll E 210 GPa, nu 0.3: the thesis uses the same, and also as an assumption.
- Part 2.2 of the research note says "Each row: ... torque": confirmed, and the frame is per
  roll per unit strip width.
