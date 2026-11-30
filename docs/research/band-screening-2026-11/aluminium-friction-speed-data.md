# Aluminium speed series for the friction-against-speed law: what is openly readable

> Status of this note: research only; nothing in the tool uses it yet. The transcribed and
> digitised numbers were read by the researcher and have not been checked a second time
> against the sources; statements tagged `[derived]` are estimates, not measurements. The
> downloads, figure crops and scripts named under "Files" were working files of the search
> session and are not in the repository.

Date of the search: 2026-11-30. Read-only on the repository; nothing committed or posted.

Read tags: **FT** full text read (text layer and, where numbers are quoted, the page image); **EX** extract or snippet; **AB** abstract only; **VP** vendor page; **CIT** cited by someone else, not seen. `[digitised]` = read from a figure by the script named, with the uncertainty given. `[computed]` = computed here from transcribed or digitised numbers. `[derived]` = my own reasoning from stated assumptions, not in any source.

---

## 1. Answer

- **There is no aluminium data set of the quality of the steel one in open text**: no source prints rows of speed, tensions, gauge, force, slip and torque for aluminium, and nothing open holds measurements at foil gauge or in kerosene at mill speed.
- **The best open thing is a laboratory series on thick strip**: a 2002 thesis (AS-LIU02) with force, torque and forward slip against speed for 6060-T5, 3 mm strip, 0.035 to 0.77 m/s (a factor of 22), four reductions, no tensions, hardening law printed. The numbers are in figures (digitised here) plus seven printed friction values. It can be run, as a check of form only.
- **It shows the same form as the steel series** (friction and slip fall quickly, then level), but its e-folding speed is 0.07 to 0.23 m/s, five to ten times below the steel 0.7 to 2.0 m/s, on a viscous oil. With thin oils two other open lab series show a small or mixed speed effect below 1.7 m/s.
- **The aluminium sources agree that the law belongs on oil film, not on speed.** One open 1968 paper gives friction against a film parameter for aluminium (e-fold about 3 to 4 nm of that parameter, level 0.07-0.10 falling to 0.013-0.015). Scaled to foil in kerosene this puts the e-folding speed at several m/s, inside the running range `[derived]`.
- **The sources that would settle it are paywalled**: the foil-mill trials (Le & Sutcliffe 2002), the friction-against-film measurements (Tabary et al. 1996) and the thin-oil lab series with slip (Lenard 2004). Section 5 ranks them.

---

## 2. Sources found

Class: A = per-test speed series with at least one of slip, force, torque and the inputs; B = friction backed out by the authors against speed (or against oil film); C = fitted law with printed coefficients; D = statements only. "(fig)" = the numbers are in figures, not tables.

| id | citation | URL | material, mill, lubricant, gauge, speed | printed | read | access |
|---|---|---|---|---|---|---|
| AS-LIU02 | Liu Y.J. (2002) "Friction at strip-roll interface in cold rolling", PhD thesis, University of Wollongong | https://ro.uow.edu.au/theses/1827 (file: https://ndownloader.figshare.com/files/50348244) | 6060-T5 (also 5052-H34, steel); two-high lab mill, rolls 225 mm; "Rolkleen 485" oil; 3 mm x 100 mm strip; 0.024 to 0.77 m/s | **A (fig)**: force, torque, forward slip against speed at 11, 18, 27, 38 %; **B**: friction against speed, 7 values printed, more in figures; hardening law printed | FT of ch. 4.4-4.7, 5.2, tables 4.5, 5.1, 5.2, 8-1, 8-2 (thesis pp. 61-130); rest searched by text layer | open download; "All rights reserved" |
| AS-SKL18 | Szűcs M., Krállics G., Lenard J. (2018) "A comparative evaluation of predictive models of the flat rolling process", Period. Polytech. Mech. Eng. 62(2):165-172 | https://doi.org/10.3311/PPme.11847 | 6061-T6; two-high lab mill, rolls 150 mm; mineral seal oil 4.4 mm2/s at 40 C + 5 % oleyl alcohol; 1.6 mm x 25 mm; 0.184 to 0.796 m/s; 17.9 to 62.4 % | **C**: regression of measured force and torque on speed and reduction with coefficients; flow curve, oil, roll data printed. No slip, no per-test table | FT (8 pages) | open access, CC BY |
| AS-LEN04 | Lenard J.G. (2004) "The effect of roll roughness on the rolling parameters during cold rolling of an aluminum alloy", J. Mater. Process. Technol. 152(2):144-153 (the data behind AS-SKL18) | https://doi.org/10.1016/j.jmatprotec.2004.03.026 | same mill, alloy and oil; roll roughness 0.3 to 2.4 um; "various speeds" | per abstract: force, torque and forward slip measured, friction by Hill's formula (class A or B expected) | AB | paywalled; no open copy listed |
| AS-SZU20 | Szűcs M., Szabó G., Krállics G., Bereczki P., Puskás C., Khan M.G.I. (2020) "Investigation of tribological conditions for cold rolling of aluminium", Materials Science and Engineering (Miskolc) 45(1):284-294 | https://real.mtak.hu/221795/ | AA5754-O; two-high lab mill with coilers, rolls 220 mm; paraffinic rolling oil + 7 % fatty alcohol; 2.02 mm x 150 mm down to 0.64 mm in 9-10 passes; 10 and 100 m/min; tensions 4 kN each side | **A (fig), two speeds only**: force and torque against reduction; **B**: friction factor against reduction for both speeds; flow law with rate term printed | FT (11 pages) | open (repository copy; licence not stated on the pages read) |
| AS-MIZ68 | Mizuno T., Matsubara K., Kimura H. (1968) "Friction and lubrication in the cold rolling of thin sheet metals" (in Japanese), J. Japan Soc. Mech. Eng. 71(595):1037-1044 | https://doi.org/10.1299/jsmemag.71.595_1037 | commercial aluminium O, 1/2H, H; lab mill, rolls 300 mm (80 mm in one figure); plain mineral oils 12 to 110 cSt; 0.4 to 1.6 mm; **one speed, 35 m/min** | **B (fig)**: friction from measured forward slip against an oil-film parameter (viscosity x speed / (bite angle x yield stress)); mill, material and oil tables printed | FT (8 pages, page images) | open on J-STAGE |
| AS-DOM82 | Domermuth D.H. (1982) "The effect of forward slip on the surface finish of cold rolled aluminum", MSc thesis, Virginia Polytechnic Institute | https://vtechworks.lib.vt.edu/items/413ecd17-a8aa-4585-ae84-c712194878e3 | unalloyed aluminium, hard temper; two-high lab mill, rolls 127 mm; **kerosene + 5 % butyl stearate** and an oil; 1.63 mm x 50.8 mm; two speeds 0.217 and 0.819 m/s | **A, minimal**: Table 2, forward slip at 4 reductions, two speeds; no force, no torque | FT (text layer, 49 pages) | open |
| AS-SUT89 | Sutcliffe M.P.F. (1989) "Friction and lubrication in metal rolling", PhD thesis, University of Cambridge | https://www.repository.cam.ac.uk/handle/1810/244874 | 1200 aluminium (and lead); two-high experimental mill, rolls 157.5 mm; viscous base oil; 0.115 to 2.8 mm; 0.014 to 0.92 m/s | measured **oil film** against speed (tables 5.1a-c, about 100 rows), not friction; a **model** table of contact ratio against speed 1 to 30 m/s for foil in kerosene; a printed property table of a kerosene rolling oil | FT of tables 2.1, 4.1, 4.2, 5.1 and sections 4.8-4.9, 5.1 (text layer); rest searched | open download; "All rights reserved" |
| AS-TAB96 | Tabary P.E., Sutcliffe M.P.F., Porral F., Deneuville P. (1996) "Measurements of friction in cold metal rolling", J. Tribol. 118(3):629-636 | https://doi.org/10.1115/1.2831584 | aluminium strip, experimental mill; conditions as quoted by AS-LS01: rolls of radius 30 mm, entry 0.35 mm, 25 %, oil 0.077 Pa s, strip Rq 0.5 um, roll 0.06 um | per abstract: friction against film ratio; 0.09 at the slowest speeds, below 0.01 at the highest (class B expected) | AB; conditions EX via AS-LS01 | paywalled; no open copy listed |
| AS-LS01 | Le H.R., Sutcliffe M.P.F. (2001) "A semi-empirical friction model for cold metal rolling", Tribol. Trans. 44(2):284-290 | https://doi.org/10.1080/10402000108982460 ; author manuscript text at https://studylib.net/doc/7558620/friction4 | 1050 aluminium strip drawing, 0.016 m/s, three oils; compared with AS-TAB96 | text: boundary friction rises as the smooth film falls from 100 to 1 nm, higher at 25 % than at 12.5 % reduction; oil property table printed; the curve itself is a figure not in the text | EX (manuscript text without figures) | journal paywalled; manuscript on a document-sharing site |
| AS-LS02 | Le H.R., Sutcliffe M.P.F. (2002) "Rolling of thin strip and foil: application of a tribological model for 'mixed' lubrication", J. Tribol. 124(1):129-136 | https://doi.org/10.1115/1.1402179 | aluminium thin strip and foil, **industrial mill trials** (two passes, "A" and "B") | per abstract: load and forward slip against speed, measured and predicted (class A or B expected) | AB | paywalled; no open copy listed |
| AS-LS06 | Le H.R., Sutcliffe M.P.F. (2006) "A multi-scale model for friction in cold rolling of aluminium alloy", Tribol. Lett. 22(1):95-104 | https://doi.org/10.1007/s11249-006-9021-z | aluminium; said elsewhere to predict "industrial rolling experiments" | not seen | CIT (title and reference list) | paywalled |
| AS-KON75 | Kondo S. (1975) "An improvement of rolling stability during cold rolling of aluminum", J. Lubr. Technol. 97(1):37-43 | https://doi.org/10.1115/1.3452532 | aluminium; **production and experimental mills** | per abstract: forward slip against speed, tension, oil viscosity, additives, roll roughness, roll diameter (class A or B expected) | AB | paywalled; no open copy listed |
| AS-ZHA95 | Zhang S. (1995) "Effects of process parameters on friction in cold strip rolling", PhD thesis, University of Waterloo (247 p.) | catalogue record at library-archives.canada.ca (OCLC 46496869) | aluminium alloys; lab mill; 14 lubricants; speed, reduction, viscosity, roughness varied | per abstract: forward slip and friction against six parameters, dimensional analysis | AB (catalogue) | microfiche / thesis vendor; the national library host did not resolve from this session |
| TR-ZHL92, AS-LZ97, TR-LIM84, AS-LEN92 | Zhang & Lenard (1992) J. Mater. Process. Technol. 30:197-209; Lenard & Zhang (1997) "A study of friction during the lubricated cold rolling of an aluminum alloy", same journal; Lim & Lenard (1984) J. Eng. Mater. Technol.; Lenard (1992) "Friction and forward slip in cold strip rolling", Tribol. Trans. | DOIs 10.1016/0924-0136(92)90346-T; 10.1016/S0924-0136(97)00183-0; 10.1115/1.3225688; 10.1080/10402009208982138 | aluminium 1100, 5052, commercially pure, an aluminium alloy; lab mills | per abstracts: forward slip, force, torque against speed, viscosity, reduction | AB | all paywalled; no open copy listed |
| AS-SKL21 | Szűcs M., Krállics G., Lenard J. (2021) "The difficulties of predicting the coefficient of friction in cold flat rolling", J. Tribol. | https://doi.org/10.1115/1.4049621 | aluminium and steel lab data | per abstract: friction from an inverse model "accounting for ... varying speeds", statistical fit (class C expected) | AB | paywalled |
| AS-RS78 | Reid J.V., Schey J.A. (1978) "Full fluid film lubrication in aluminum strip rolling", ASLE Trans. 21:191-200 | https://doi.org/10.1080/05698197808982874 | 6061-O and T6; plain mineral oils; forward slip from slightly positive to -80 % | per abstract: onset of skidding against viscosity, speed, flow stress | AB | paywalled |
| AS-SS74 | Sargent L.B., Stawson C.J. (1974) "Laboratory evaluation of lubricants for cold rolling aluminum alloys", J. Lubr. Technol. | https://doi.org/10.1115/1.3452509 | 1100, 5182; five mineral-oil lubricants; lab mill | per abstract: friction energy against a Sommerfeld number | AB | paywalled |
| AS-KS94 | Keife H., Sjögren C. (1994) "A friction model applied in the cold rolling of aluminium strips", Wear 179:137-142 | https://doi.org/10.1016/0043-1648(94)90231-3 | aluminium; model with measured force and forward slip | per abstract: model and experiment compared for force and slip | AB | paywalled |
| AS-YSA75 | Yokota S., Sekiguchi K., Adachi T. (1975) "Mathematical model of aluminium cold rolling, part 4: analysis of the friction coefficient in aluminium cold rolling" (in Japanese), J. Japan Soc. Technol. Plast., August 1975 | index record http://ci.nii.ac.jp/naid/40002251145 | aluminium cold mill model (parts 2-3 give the deformation resistance) | title only (class C expected) | CIT | not on J-STAGE for that year; library |
| AS-MAN07 | Mansell M. (2007) "A study of thin-foil rolling and the development of an Al-Fe-Mn-Si light gauge foil alloy", PhD thesis, University of Technology Sydney | http://hdl.handle.net/10453/44028 | production foil mill; passes 59 to 29, 29 to 14, 28 to 13 um doubled; 400 to 600 m/min | operating points only (Table 7.2): gauge, load, tensions, speed; speed is treated as the result of tension, load and viscosity | FT of ch. 7 passages (text layer); rest searched | open |
| AS-STE08 | Stephany A. (2008) PhD thesis, University of Liège (already in the project's lists) | https://orbi.uliege.be/handle/2268/315004 | Table 3.2: an "aluminium case" after Marsault (1998): 1.0 to 0.7 mm, R 200 mm, 0.04 m/s, oil 0.01 Pa s, yield 200 MPa, no hardening | a **model test case**, not a measurement | FT of that table and the application list | open |
| AS-MAT90, AS-JILM80, AS-SUZ81 | Matsui K. (1990) "Rolling of aluminum", J. JILM 40:156; technical lecture, J. JILM 30(5):287 (1980); Suzuki M. (1981) J. JILM 31:739 (all in Japanese) | https://doi.org/10.2464/jilm.40.156 ; https://www.jstage.jst.go.jp/article/jilm1951/30/5/30_5_287/_pdf ; https://doi.org/10.2464/jilm.31.739 | production practice, Japan | D: cold rolling friction "0.01 to 0.05"; cold rolling oil 1.5 to 4.0 cSt at 40 C; foil forward slip "generally 10 to 15 %"; in foil rolling "the speed effect is large" | EX | open on J-STAGE |
| AS-TAH03 | Tahir M. (2003) "Some aspects on lubrication and roll wear in rolling mills", PhD thesis, KTH | https://www.diva-portal.org/smash/get/diva2:9473/fulltext01.pdf | AA3003, 4 mm, rolls R 82.8 mm, one speed 0.115 m/s | forward slip against reduction for five lubricants; **not a speed series** | EX | open |

Not opened on purpose: copies of the 2002 Elsevier book "Metal Forming Science and Practice" (chapters by Sutcliffe and by Lenard, which review these measurements) on file-sharing sites; they are unauthorised uploads. An author manuscript of the Sutcliffe chapter on a document-sharing site was truncated after its section 4.2.

---

## 3. The class A and B sources in detail

### 3.1 AS-LIU02: 6060-T5 on a laboratory mill, 0.035 to 0.77 m/s

**Set-up** [FT, thesis pp. 61-71; PDF page = thesis page + 31]. Hille 100 two-high mill, rolls 225 mm diameter x 254 mm, 75 hp variable-speed motor, limits 1500 kN, 13 kN m, 70 rpm (0.8 m/s). One roll is a split "sensor roll" with embedded pins. Strip 3 x 100 x 1000-2000 mm, no coilers, so no tensions. Speeds set in rpm: 3, 5, 7, 15, 30, 50, 65 (and 2, 10, 60 for one series); 1 rpm = 0.01178 m/s. Forward slip by roll marks on the strip (mark spacing against the 706.5 mm roll circumference) and, in Table 4.5, by two laser velocimeters. Friction from slip by a Ford-and-Bland-type formula with Hitchcock flattening (thesis Eq. 4-13), and directly as the mean of |shear/pressure| over the bite from the pins.

**Printed numbers** [FT, page images].

Table 4.5 (p. 93), 6060-T5 (per the text above the table), lubricated:

| case | entry mm | exit mm | reduction % | roll speed m/s | exit speed m/s | slip, velocimeter % | slip, marks % | friction (from marks) |
|---|---|---|---|---|---|---|---|---|
| 1 | 3.081 | 2.895 | 6.04 | 0.11543 | 0.11623 | 0.74 | 0.65 | 0.127 |
| 2 | 3.084 | 2.738 | 11.22 | 0.11520 | 0.11643 | 1.07 | 1.23 | 0.133 |
| 3 | 3.075 | 2.541 | 17.37 | 0.11510 | 0.11693 | 1.60 | 1.80 | 0.154 |
| 4 | 3.080 | 2.388 | 22.47 | 0.11413 | 0.11670 | 2.24 | 2.37 | 0.177 |

Mean friction from the sensor roll, printed in the titles of Figs. 4.32-4.44 (pp. 82-86), 6060-T5 (the figure titles say "6065-T5"), lubricated with Rolkleen 485:

| rpm | roll speed m/s `[computed]` | reduction % | mean friction |
|---|---|---|---|
| 3 | 0.0353 | 36.82 | 0.1374 |
| 5 | 0.0589 | 37.01 | 0.1372 |
| 7 | 0.0825 | 37.61 | 0.1226 |
| 15 | 0.1767 | 40.45 | 0.0939 |
| 30 | 0.3534 | 40.38 | 0.0865 |
| 50 | 0.5890 | 40.21 | 0.079 |
| 65 | 0.7658 | 40.12 | 0.0757 |

At 30 rpm and above the pins give only 3 to 6 samples in the bite (the thesis says so, p. 115).

Tables 5.1 and 5.2 (p. 138), 5052-H34, one speed: lubricated 3.080 to 2.172 mm (29.48 %) at 115.4 mm/s: friction 0.0808 (sensor), 0.0658 (marks), 0.0725 (velocimeter); measured force 179.00 kN, torque 1.492 kN m. Dry 3.094 to 2.546 mm (17.71 %) at 114.2 mm/s: 0.1314 / 0.1027 / 0.114; 160.00 kN, 1.232 kN m.

Hardening laws (Eqs. 5-3, 5-14, pp. 124, 129; uniaxial true stress in MPa against effective strain, plane-strain value = 1.15 x; no rate term, the author neglects it for roll speeds below 1 m/s): 6060-T5 `155.34 (1 + 26.57 eps)^0.3056` (fitted to the author's tensile test, strain up to 0.15); 5052-H34 `199.60 (1 + 201.8 eps)^0.097` (taken from an earlier paper). The 6060-T5 constants were read from the text layer; they reproduce the level of Fig. 5.5 (231 MPa at strain 0.1 `[computed]`).

**Digitised speed series** [digitised, `scripts/digitise_liu.py` + `scripts/liu_convert.py`, from 300 dpi renders of pp. 92, 95, 98; calibration on the figures' own grid lines]. Speeds are the nominal rpm values; the marker positions agree with them within 0.004 m/s. Reading uncertainty: force 3 kN, torque 0.04 kN m, slip 0.1 % (absolute), friction 0.002. The scatter of the measurements themselves is larger (the thesis gives about 10 % between its two slip methods).

Force (kN, total, 100 mm width), Fig. 4.58; torque (kN m), Fig. 4.59; forward slip (%, roll marks), Fig. 4.65. Nominal reductions as labelled in the legends.

| rpm | m/s | F 38 % | F 27 % | F 18 % | F 11 % | M 38 % | M 27 % | M 18 % | M 11 % | slip 38 % | slip 27 % | slip 18 % | slip 11 % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 0.024 | - | 285 | - | - | - | 2.83 | - | - | - | 3.1 | - | - |
| 3 | 0.035 | 391 | - | 244 | 187 | 4.27 | - | 1.93 | 1.04 | 6.6 | - | 2.6 | 2.1 |
| 5 | 0.059 | 381 | 289 | 244 | 191 | 4.45 | 3.07 | 2.04 | 1.18 | 6.5 | 3.6 | 2.6 | 2.1 |
| 7 | 0.082 | 359 | - | 244 | 191 | 4.44 | - | 2.04 | 1.26 | 6.2 | - | 2.8 | 2.0 |
| 10 | 0.118 | - | 293 | - | - | - | 3.34 | - | - | - | 3.5 | - | - |
| 15 | 0.177 | 328 | 293 | 243 | 194 | 4.59 | 3.53 | 2.30 | 1.36 | 4.1 | 3.2 | 2.7 | 2.1 |
| 30 | 0.353 | 325 | 289 | 244 | 190 | 4.69 | 3.62 | 2.45 | 1.56 | 3.5 | 2.8 | 2.5 | 1.9 |
| 50 | 0.589 | 321 | 288 | 240 | 190 | 4.75 | 4.06 | 2.65 | 1.63 | 3.1 (*) | 2.8 | 2.5 | 1.9 |
| 60 | 0.707 | - | 290 | - | - | - | 4.01 | - | - | - | 2.9 | - | - |
| 65 | 0.766 | 321 | 289 | 244 | 183 | 4.88 | 4.10 | 2.75 | 1.68 | 2.85 (*) | 2.75 (*) | 2.3 | 1.8 |

(*) markers overlap another series; read by eye, 0.2 %.

Friction from roll marks at 11.65 % reduction, Fig. 4.55 (p. 92): 0.132, 0.117, 0.111, 0.109, 0.096, 0.096, 0.085 at 0.035, 0.059, 0.09, 0.177, 0.353, 0.589, 0.766 m/s. Figs. 4.86 and 4.87 (p. 110, not digitised) show sensor and marks agreeing: at 27.36 % from about 0.105 to 0.075, at 38.94 % from about 0.14 to 0.075, over 0.03 to 0.77 m/s.

**Inputs for the roll-gap model.**

| input | status |
|---|---|
| roll diameter, strip width, entry gauge | printed (225 mm; 100 mm; nominal 3 mm, 3.075-3.084 mm in Table 4.5) |
| exit gauge per test | **not printed** for the speed series; only the nominal reduction in the legend (and 36.8 to 40.5 % for the seven sensor-roll tests) |
| tensions | none (strip pieces, no coilers) |
| hardening law | printed; from a tensile test to strain 0.15, rolling strains reach 0.55, so it is extrapolated |
| rate term | not measured; neglected by the author |
| lubricant | name printed (Rolkleen 485, an oil used at a tin mill). Viscosity **not tied to the name** in the part read: Table 8-1 gives "base viscosity 0.058 Pa s", and the steel tests list 0.0086, 0.058, 0.089, 0.93 Pa s for four oils; which is Rolkleen was not found |
| roll and strip roughness | roll "0.68" (p. 100, the unit is cut off in the scan, presumably um); strip not found for aluminium |
| what the torque is | not stated; Table 5.2 is consistent with the total of both rolls (2 x force x about 0.45 of the contact length `[computed]`) |
| roll elastic constants | not found; steel roll (hot-work tool steel, composition in Table 4.1) |
| temperature | strip and roll surface temperatures against speed are in Figs. 4.76-4.78 (not digitised) |

**What the author concludes** [FT, pp. 95-121]. Friction decreases with speed "for most of rolling experiment" and "drops quickly at low rolling speed range"; forward slip decreases with speed and is higher at higher reduction; at 38 % the force "drops dramatically" up to 0.24 m/s and is stable above; at lower reductions the force hardly changes; torque rises with speed at all reductions. A regression of the local friction for about 39 % reduction carries a linear speed term (Eq. 4-26; the text layer reads it as -0.0005 times the speed, unit not checked).

**Fits** [computed, `scripts/fits.py`; v in m/s].

| series | plateau plus exponential | rms | power law | rms |
|---|---|---|---|---|
| friction, sensor roll, 37-40 % | `0.0777 + 0.0851 exp(-v/0.126)` | 3.5 % | `0.070 v^-0.213` | 4.4 % |
| friction, marks, 11.65 % | `0.0873 + 0.0441 exp(-v/0.225)` | 4.1 % | `0.0856 v^-0.121` | 3.3 % |
| forward slip, 38 % | `2.94 + 5.13 exp(-v/0.143)` % | 4.6 % | `2.61 v^-0.304` % | 6.3 % |
| force, 38 % | `321 + 120 exp(-v/0.073)` kN | 0.9 % | `307 v^-0.068` kN | 2.6 % |

With seven points the two forms cannot be told apart on friction; the force curve does level off.

**Oddities to know before running it.** Torque rises by 14 % (38 %) to 60 % (11 %) over the speed range while force and slip fall or stay; one friction value will not give all three signals, as on the steel series. The seven sensor-roll tests are not at one reduction (36.8 to 40.5 %).

### 3.2 AS-SKL18 (data of AS-LEN04): 6061-T6 with a thin oil, 0.18 to 0.80 m/s

**Set-up** [FT, pp. 168-169]. STANAT two-high mill, 12 kW, up to 1100 mm/s; rolls 150 mm diameter x 203 mm, tool steel, roughness Ra 0.3 (printed "mm", meaning um); force transducers over the top-roll bearing blocks, torque transducers in both spindles; exit speed from two photodiodes 50.68 mm apart (so forward slip was measured, but it is not given in this paper). Strip 6061-T6, 1.6 x 25 x 300 mm, Ra 0.2 um; no tensions. Oil: light paraffinic mineral seal oil with 5 % v/v oleyl alcohol, 4.4 mm2/s at 40 C, 1.53 mm2/s at 100 C, 850 kg/m3 at 40 C, temperature-viscosity parameter 0.0176 /C, brushed on the strip. Flow curve from isothermal compression at room temperature, "essentially independent of the rate of strain": `sigma = 270.8 (1 + 77.7 eps)^0.143` MPa. Range of the tests (Fig. 1): roll speed 0.184 to 0.796 m/s, reduction 17.86 to 62.35 %; Figs. 2 and 3 show eight test points.

**Printed regression of the measurements** [FT, Eqs. 3 and 4, p. 167; n in rpm, r in %]:

- force per width, N/mm (R2 0.985): `F = 2355.81 + 0.083 n + 6.093 r + 0.046 n^2 + 1.285 r^2 - 0.342 n r`
- torque per width, N m/mm, "for both rolls" (R2 0.995): `M = 5.85 - 0.00285 n + 0.16 r + 2.607e-5 n^2 + 0.0078 r^2 - 7.974e-4 n r`

Evaluated inside the tested range [computed, `scripts/fits.py`; 1 rpm = 0.00785 m/s]:

| rpm | m/s | F, r=20 | r=30 | r=40 | r=50 | r=60 | M, r=20 | r=30 | r=40 | r=50 | r=60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 23.4 | 0.184 | 2859 | 3482 | 4363 | 5500 | 6894 | 11.74 | 17.06 | 23.93 | 32.36 | 42.36 |
| 40 | 0.314 | 2795 | 3362 | 4185 | 5266 | 6604 | 11.46 | 16.64 | 23.38 | 31.68 | 41.54 |
| 60 | 0.471 | 2752 | 3250 | 4005 | 5018 | 6287 | 11.14 | 16.16 | 22.74 | 30.88 | 40.58 |
| 80 | 0.628 | 2746 | 3175 | 3862 | 4806 | 6007 | 10.83 | 15.70 | 22.12 | 30.10 | 39.64 |
| 101.3 | 0.796 | 2779 | 3136 | 3750 | 4621 | 5749 | 10.53 | 15.23 | 21.48 | 29.29 | 38.66 |

Force falls by 3 % (r = 20) to 17 % (r = 60) from 0.18 to 0.80 m/s and flattens (the fitted surface has its minimum at 73 rpm for r = 20 and beyond the range for r >= 30); torque falls by 9 to 11 %. This is a surface through eight points, not eight rows: it cannot replace the tests.

**Friction** [FT, Fig. 1]. The authors back out multipliers of a friction law that depends on the local sliding speed; the fitted values scatter between about 0.1 and 0.25 against a mixed variable, and they write that "since no sufficient data points are shown, these trends are not discernible". No friction-against-speed curve is given.

**Inputs**: roll, strip, flow curve, oil and tensions (none) printed; per-test exit gauge, force, torque and slip **not printed here** (they are in AS-LEN04); roll elastic constants E 210 GPa, nu 0.3 are the authors' model values.

### 3.3 AS-SZU20: AA5754 with tensions and a rolling oil, 10 and 100 m/min

**Set-up** [FT, pp. 286-289]. Von Roll two-high mill, rolls 220 mm diameter x 220 mm, with decoiler and coiler; strip AA5754 fully annealed, 150 mm x 2.02 mm, Ra about 0.3 um; front and back tension 4000 N each, constant; speeds 10 and 100 m/min (0.167 and 1.67 m/s); rolls pre-heated to 62 C, strip at 23 C. Oil: 93 % paraffinic aluminium rolling base oil with 7 % lauryl alcohol (A) or 70/30 lauryl/myristyl alcohol (B); "kinematic viscosity and temperature- and pressure-viscosity parameters were unknown". Exit gauges per pass (Table 2, set values; the measured ones "were also recorded" but are not printed):

| pass | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| exit mm (first row as printed) | 1.78 | 1.584 | 1.41 | 1.255 | 1.117 | 0.994 | 0.885 | 0.787 | 0.701 | |
| exit mm (second row as printed) | 1.8 | 1.604 | 1.43 | 1.273 | 1.134 | 1.011 | 0.901 | 0.803 | 0.715 | 0.637 |

(The table caption says "for 10 and 100 m/min"; which row is which speed is not labelled.) Flow law, Eq. 1, built from a materials database, with rate and temperature terms: `kf = (A + B eps^n)(1 + C ln(rate/1 per s))(1 - T*^m)`, `T* = (T - 293)/(913 - 293)`, A 72.025, B 281.43 (MPa), n 0.323, C 0.0167, m 2.1012.

**Results** [FT, Figs. 4-6; read from the page image at screen resolution, friction factor to 0.02]. Force rises from about 130 to 480 and torque from about 150 to 1050 over reductions of 8 to 46 % per pass. The axes are labelled N and N m; for a 150 mm strip the force can only be in kN `[derived]`, and the torque unit was not checked. The backed-out friction factor m (shear stress = m x shear yield stress, rigid rolls, slab model) is 0.43 to 0.66 in the first pass (8 %), 0.13 to 0.20 between 15 and 35 % for both speeds and both oils, and rises to 0.25-0.33 above 40 %. Between 10 and 100 m/min the difference is at most about 0.05 and of mixed sign: with oil A the higher speed gives the higher m everywhere, with oil B the higher speed gives higher m below 30 % and lower m above. The authors: with oil B "the higher roll velocity produces the lower roll force and torque", oil A "shows an inconsistent trend".

**Inputs**: roll, strip, tensions, flow law with rate term printed; oil viscosity, measured exit gauges, numbers behind the figures, forward slip (not measured) missing.

### 3.4 AS-MIZ68: friction against an oil-film parameter, aluminium, one speed

**Set-up** [FT, pp. 1037-1039, Tables 1-3]. Four-high test mill used as two-high: rolls high-carbon chromium steel, hardness above Hs 85, roughness Hmax about 0.5 um, 300 mm diameter x 250 mm, peripheral speed 35 m/min (0.583 m/s), fixed. Commercial aluminium sheet, width 100 x thickness, length 600 to 1000 mm:

| temper | gauge mm | tensile strength kgf/mm2 | uniform elongation % | roughness um |
|---|---|---|---|---|
| O | 0.4 to 1.6 | about 9.5 | about 35 | 0.2-0.3 |
| 1/2H | same | 12-14 | 8-14 | 0.2-0.4 |
| H | same | 17-20 | 3-5 | 0.2-0.4 |

Plain mineral oils without additives: #60 spindle oil 12 cSt at 28 C, 18 at 20 C, 22 at 15 C; #150 spindle oil 55 at 20 C, 70 at 15 C; #90 turbine oil 43 at 30 C; #180 turbine oil 110 at 29 C. Forward slip from slotted discs on an exit roller and on the roll (and from roll marks 100 mm apart); friction from the slip by the Bland-and-Ford relation with the flattened radius (their Eq. 1); negative slip counted as zero slip.

**The film parameter** [FT, Eq. 2]: `t_d = eta (U0 + U1) / (alpha p1)`, with eta the oil viscosity, U0 and U1 the roll speed and strip entry speed, alpha the bite angle `sqrt(dh/R')`, p1 the plane-strain yield stress. Friction is plotted against `t_d (1 - 2r/3)`, the mean over the bite, in units of 10^-3 um, that is nm (the unit checks against the conditions: 12 cSt, 1 m/s, 0.04 rad, 200 MPa give 1.3 nm `[computed]`).

**Digitised points** [read by eye from 300 dpi crops of Fig. 17; uncertainty 0.3 nm and 0.003]. Fig. 17, 1.0 mm aluminium, spindle oils at 15 C, two strip finishes of equal strength:

- smooth strip (Hmax about 0.1 um), (nm, friction): (1.3, 0.098) (1.9, 0.070) (2.0, 0.084) (2.3, 0.065) (2.8, 0.062) (3.5, 0.048) (4.3, 0.045) (4.6, 0.042) (4.8, 0.038) (6.8, 0.029) (8.0, 0.022) (8.9, 0.021) (12.6, 0.017) (13.0, 0.017) (18.8, 0.014)
- rough strip (Hmax about 1 um): (1.0, 0.066) (1.3, 0.058) (1.9, 0.045) (1.9, 0.060) (2.4, 0.048) (2.7, 0.039) (3.4, 0.034) (4.4, 0.040) (4.8, 0.027) (7.1, 0.023) (7.8, 0.025) (8.4, 0.021) (19.8, 0.013)

Fits [computed, `scripts/fits.py`; t in nm]: smooth strip `0.0145 + 0.1205 exp(-t/3.00)` (rms 6.2 %; power law `0.129 t^-0.785`, 7.7 %); rough strip `0.0132 + 0.0637 exp(-t/3.81)` (11.4 %; power law `0.071 t^-0.55`, 10.3 %).

Fig. 15 (not digitised point by point) gives four curves of the same shape for H and O temper with the 12 cSt and 43 cSt oils, gauges 0.4 to 1.6 mm: about 0.08 at 1 to 2.5 nm falling to 0.01-0.02 at 4 to 20 nm; at equal film parameter the hard temper has the lower friction, by a factor of about two to three in the abscissa.

**What the authors conclude** [FT, section 4]. (i) With equal strip finish the oil drawn in is measured by `t_d`. (ii) For aluminium the friction depends strongly on that oil quantity and, for one temper and one oil, is "nearly uniquely" tied to `t_d (1 - 2r/3)`. (iii) Hard temper needs less oil for the same friction (its surface roughens less in the bite). (iv) Other metals (copper, mild steel) sit higher at the same film. Also: friction rises with reduction and falls with roll diameter and with thinner strip, all through the bite angle (Figs. 11, 13, 14); a rougher strip carries more oil mechanically and has lower friction at the same `t_d` (Fig. 17); with the 110 cSt oil on soft strip the slip went to -75 to -80 % and rolling above 30 % failed.

**Limits.** The film parameter was varied through viscosity, gauge, reduction and temper; **speed was not varied**. So this tests "friction is a function of the film parameter" over a factor of about 20 in film, and says nothing direct about speed. Oils have no additives.

**Inputs**: mill, strip and oil tables printed; per-test gauge, force and slip only in figures; no flow curve beyond the tensile strengths; no tensions (sheets).

### 3.5 AS-DOM82: forward slip with kerosene at two speeds

**Set-up** [FT, text layer]. Laboratory two-high mill, rolls 127 mm diameter x 197 mm; strips 508 x 50.8 x 1.63 mm of unalloyed aluminium (H18 in the abstract, "H16" in the text); kerosene with 5 % butyl stearate ("one centipoise") and a motor oil ("five centipoises" as printed, which is low for such an oil); roll speed 217.1 mm/s (low) and 819 mm/s (high) from strip timing at zero reduction; forward slip from the transit time between two photo-transistors and the exit gauge by volume constancy; gauge tolerance 0.025 mm. No force or torque. Roll roughness: arithmetic averages 0.574 and 0.5 um are quoted for the two roll finishes (which is which was not checked).

**Table 2, forward slip in %** [FT, as printed; values are averages over repeated strips]:

| reduction % | rough rolls, kerosene, low | rough, oil, low | smooth rolls, kerosene, low | smooth, kerosene, high | smooth, oil, low | smooth, oil, high |
|---|---|---|---|---|---|---|
| 16.4 | 3.3 | 2.4 | 1.4 | 1.95 | 0.42 | -0.44 |
| 34.4 | 6.5 | 3.16 | 2.8 | 3.3 | 0.02 | -2.6 |
| 50 | 12.2 | 3.73 | 11.1 | 5.0 | 2.68 | (not rolled) |
| 59 | 15.57 | 4.4 | 21.46 | 10.99 | 10.34 | (not rolled) |

**Reading.** With kerosene, going from 0.22 to 0.82 m/s changes the slip by a factor 1.4 and 1.2 upwards at 16 and 34 % reduction and halves it at 50 and 59 % `[computed]`; with the thicker oil the slip goes negative at the higher speed. Two speeds and no force: this fixes nothing about a law. The author notes only that the values "are in accordance with previous experiments".

### 3.6 AS-SUT89: measured oil film against speed, and a model table for foil in kerosene

Not a friction measurement, but the nearest open thing to "foil in kerosene".

**Measured films** [FT, section 5.1 and Tables 5.1a-c]. Two-high experimental mill, rolls 157.5 mm x 178 mm, ground to 0.70 um or 0.08 um rms; 1200 aluminium, work-hardened (plane-strain yield 200 MPa) and annealed plus 5 % (85 MPa), and lead; strips 0.115 to 2.82 mm, about 300 x 60 mm (foil pieces 85 x 20 mm); viscous base oil (1.915 Pa s at 20 C, pressure coefficient 3.29e-8 /Pa); speeds 0.014 to 0.92 m/s; film from the spread area of a weighed oil drop. Tables 5.1a-c print about 100 rows of entry gauge, exit gauge, roll speed, temperature, oil weight, oil patch area, film thickness (0.18 to 9 um) and the film-to-roughness ratios. Forward slip, force and torque were not measured.

**A kerosene rolling oil, measured** [FT, Table 2.1, from the thesis's reference 19]:

| | 40 C | 60 C | 100 C |
|---|---|---|---|
| viscosity at 0 MPa, mPa s | 1.409 | 1.033 | 0.632 |
| at 25 MPa | 1.905 | 1.386 | 0.844 |
| at 50 MPa | 2.481 | 1.784 | 1.080 |
| at 75 MPa | 3.157 | 2.192 | 1.342 |
| at 100 MPa | 3.985 | 2.699 | 1.625 |
| pressure coefficient, 1e-9 /Pa | 10.40 | 9.60 | 9.44 |

**Model results for foil rolling** [FT, Tables 4.1 and 4.2; calculations, not measurements]. Conditions: entry gauge 0.020 mm, 25 % reduction, roll radius 88.9 mm, roll modulus 230 GPa, oil 1.0e-3 Pa s at 60 C with pressure coefficient 1.0e-8 /Pa, combined roughness 0.1 um with 15 um wavelength, yield stress 230 MPa.

| roll speed m/s | smooth film um | area of contact ratio |
|---|---|---|
| 1 | 0.014 | 0.88 |
| 3 | 0.036 | 0.69 |
| 5 | 0.055 | 0.53 |
| 10 | 0.097 | 0.28 |
| 30 | 0.237 | 0.01 |

The author's reading (section 4.9): if friction on the contacts is set by the boundary film, it scales with this contact ratio; with the oil's own rheology under the contacts the friction at 5 m/s is 0.002 to 0.05 depending on pressure; a boundary soap alone would give 0.007 to 0.019. From 1 to 10 m/s the contact ratio falls with an e-folding speed of about 8 m/s `[computed]`.

### 3.7 Operating points on a production foil mill (AS-MAN07, class D with numbers)

[FT of the passages, text layer.] Table 7.2, "suggested rolling parameters", one foil mill:

| exit gauge um | gauge mode | load t | exit stress kgf/mm2 | entry stress kgf/mm2 | speed target m/min | speed reached m/min |
|---|---|---|---|---|---|---|
| 29 (from 59) | tension-speed | 360 | 4.6 | 4.6 | 700 | about 490 |
| 14 (from 29) | tension-speed | 460 | 5.0 | 5.0-5.5 | 700 | about 600 |
| 13 doubled (from 28) | tension-speed | - | - | - | 700 | about 530 |

Coolant above 45 C; widths 1000 to 1460 mm. Text: "Entry tension is the principal lever to control mill speeds"; "a common mill practice to reduce speed is to increase tension"; the listed major influences on the speed reached are rewind tension, coolant viscosity, reduction, unwind tension, hardness, roll finish, roll load. Here speed is what the gauge loop arrives at, not an independent variable: no series can be taken from it.

---

## 4. What the aluminium sources say together

**Shape.** Where speed was really varied over a wide range (AS-LIU02), friction from the pins, friction from slip, and the slip itself all fall quickly and then level, the form of the steel series. A plateau plus an exponential fits to 3.5 to 4.6 % rms; a power law fits as well on seven points, except for the force, which plainly levels. The abstracts agree in direction [AS-TAB96 AB; TR-ZHL92 AB; TR-LIM84 AB; AS-KON75 AB]. No aluminium source read in full reaches the rising branch at high speed.

**The variable is oil film, not speed.** Three independent groups put aluminium friction on a film measure: the ratio of smooth film to roughness [AS-TAB96 AB], the smooth film itself for the boundary part, 1 to 100 nm [AS-LS01 EX], and `eta (U0+U1)/(alpha p1)` [AS-MIZ68 FT]. In the only one with open numbers the e-fold is 3.0 to 3.8 nm of `t_d (1 - 2r/3)` and the curve is flat beyond about 15 nm. The usual smooth-film formula is larger than `t_d` by the factor `3 a Y / (1 - exp(-a Y))` with a the pressure coefficient of viscosity `[derived]`: 7 for a Y = 2. So that e-fold is roughly 25 to 70 nm of smooth film `[derived, with an assumed pressure coefficient of 2e-8 /Pa for those oils]`, well below the roughness heights quoted for that mill (roll Hmax about 0.5 um, strip 0.2 to 0.4 um), which is the mixed regime.

**Speed scale that follows** `[derived]`. `v_e = t_e alpha p1 / (eta (2 - r) (1 - 2r/3))`.

- Viscous oil, thick strip: AS-LIU02 measures 0.07 to 0.23 m/s. In film-parameter terms that is 0.5 to 2 nm if the oil is the 0.058 Pa s one (not certain), the same order as 3 to 4 nm.
- Thin oil, strip gauge, below 1.7 m/s: small or mixed speed effect [AS-SZU20 FT; AS-DOM82 FT]; force down 3 to 17 % over 0.18 to 0.80 m/s with a 4.4 cSt oil [AS-SKL18 FT]. Consistent with a film still of a few nm.
- Foil in kerosene: with 1.0 to 1.4 mPa s [AS-SUT89 FT], a bite angle of 0.006 to 0.014 rad, 150 to 230 MPa and 50 % reduction, `t_e` of 3 to 4 nm gives an e-folding roll speed of about 2 to 12 m/s, 6 m/s for mid values. On the repository's own film values (7 nm at 1 m/s, 95 nm at 13 m/s) a 25 to 70 nm e-fold sits at about 3.5 to 10 m/s. The 1989 model table gives about 8 m/s for the contact ratio between 1 and 10 m/s. Independent routes, same order: **for foil in kerosene the friction drop is spread over the running range, not finished below 1 to 2 m/s.** This revises the reading in the earlier report (Part 4, "most of the friction drop below 1 to 2 m/s"), which took the 3 nm of the Tabary abstract as a smooth-film value; in AS-MIZ68 the comparable number is 3 to 4 nm of a parameter that is about seven or more times smaller than the smooth film. Which meaning the 3 nm of AS-TAB96 has can only be settled from its full text. The estimate ignores inlet heating, additives and the foil regime of the bite.
- Against the steel series (0.74 to 1.98 m/s on pure oils at 60 C): the aluminium lab series is five to ten times faster to saturate, the foil-in-kerosene estimate several times slower. The oil viscosity moves the scale by more than the metal does.

**Level.**

| end | value | source |
|---|---|---|
| thinnest films, slowest speeds | 0.09 | AS-TAB96 AB (boundary value from a disc machine) |
| | 0.07 to 0.10 at 1 to 1.5 nm | AS-MIZ68 FT `[digitised]` |
| | 0.13 to 0.14 at 0.035 m/s, 37 %; 0.13 to 0.18 at 0.115 m/s, 6 to 22 % | AS-LIU02 FT |
| thick films, highest speeds | below 0.01 | AS-TAB96 AB |
| | 0.013 to 0.015 | AS-MIZ68 FT `[digitised]` |
| | 0.076 to 0.085 at 0.77 m/s (fitted plateau 0.078 to 0.087) | AS-LIU02 FT, `[computed]` |
| production cold rolling, stated | 0.01 to 0.05 | AS-MAT90 EX |
| model, foil in kerosene, 5 m/s | 0.002 to 0.05 | AS-SUT89 FT (calculation) |

The lab mill with thick strip (AS-LIU02) sits five times above the others at its high-speed end; its plateau is not a hydrodynamic floor.

**Dependences.**

- Viscosity: lowers friction and slip in every source; in AS-MIZ68 it is interchangeable with speed by construction (not tested), in AS-DOM82 a thicker oil drives the slip negative.
- Reduction: friction **rises** with reduction for aluminium [AS-MIZ68 FT; AS-LIU02 FT, Table 4.5: 0.127 to 0.177 from 6 to 22 %; AS-SZU20 FT above 30 %; AS-TAB96 AB], through the bite angle and, in strip drawing, through more fresh surface [AS-LS01 EX]. The speed effect on force grows with reduction [AS-SKL18 FT; AS-LIU02 FT: -18 % at 38 %, within about 3 % at 27 % and below].
- Roughness: the ratio of film to combined roughness governs, and which surface is the rough one does not matter [AS-TAB96 AB]; a rougher strip carries oil in and lowers friction at equal film parameter [AS-MIZ68 FT].
- Temper: at equal film parameter hard temper has the lower friction [AS-MIZ68 FT]; at equal rolling conditions soft strip draws in more oil and has the lower friction (same source).
- Oil temperature 40 to 60 C: secondary [AS-TAB96 AB].
- Tension: front tension raises forward slip [AS-KON75, as summarised in AS-DOM82; CIT].

**Spread.** Between sources the level differs by a factor of five and the speed scale by more than ten, and both differences go with oil viscosity, gauge and roughness. No two sources share a mill, so none of this is a measured spread of one law.

**What is the same as on steel.** The form (fall, then level). The fact that one friction does not reproduce force, slip and torque together (AS-LIU02 torque rises while force and slip fall). Force against speed can go either way at light reductions.

**What is different.** Friction rises with reduction on aluminium. The scale is carried by a film of a few nm to a few tens of nm.

---

## 5. Recommendation

**Is any open source good enough for an aluminium benchmark?** One, with reservations.

- **AS-LIU02** can be built as a case of the same kind as the steel one: back the friction out of the digitised slip per speed, compare force and torque, fit the law forms. It would show the form on aluminium with slip, force and torque from one mill over a factor of 22 in speed, without tensions. It would not show anything about foil, kerosene or speeds above 0.8 m/s. Missing or weak: rows are digitised, not printed; exit gauge per test is only a nominal reduction; the hardening law is extrapolated from strain 0.15 and has no rate term; the oil viscosity is not tied to the oil name; what the torque is must be assumed; the torque trend contradicts the slip trend. The seven printed sensor-roll friction values are the firmest numbers and can be used directly as a class B check of a law form.
- **AS-MIZ68** is the better basis for the *law* than for a benchmark: it supports writing the aluminium law on the film parameter with a plateau, and it gives a level for both ends. It is the first source in the project's lists with a readable aluminium level. It rests on plain oils at one speed, so it stays a statement of form and order of magnitude.
- **AS-SKL18** gives a fully specified thin-oil case (roll, strip, flow curve, oil) and a regression of force and torque; useful as a sanity check of the sign and size of the force change with speed for a thin oil (-3 to -17 % over 0.18 to 0.80 m/s), not as rows.
- **AS-SZU20** is the only open aluminium case with tensions and a rate term in the flow law; two speeds only. Useful as the check that with a rolling oil below 1.7 m/s the speed effect is inside the scatter.

**Worth obtaining through a library, in this order.**

1. **AS-LS02** (J. Tribol. 124:129). The only source found with industrial thin-strip and foil mill trials of load and forward slip against speed. If it prints the pass data it is the aluminium counterpart of the steel thesis for the regime that matters.
2. **AS-TAB96** (J. Tribol. 118:629). The measured friction-against-film-ratio curves with a boundary additive, 0.35 mm strip; it would settle what the "3 nm" refers to and turn the placeholder into a fitted curve.
3. **AS-LEN04** (J. Mater. Process. Technol. 152:144). The per-test force, torque and forward slip behind AS-SKL18: thin oil (4.4 cSt), several reductions and roll roughnesses; every other input is already open.
4. **AS-KON75** (J. Lubr. Technol. 97:37). Forward slip against speed, tension and viscosity on production mills.
5. **AS-YSA75** (J. JSTP 1975, Japanese) and **AS-SKL21** (J. Tribol. 2021): fitted friction laws for aluminium cold rolling.
6. **AS-ZHA95** (thesis, 247 p.) with TR-ZHL92 and AS-LZ97: the largest lab data set on aluminium (six parameters), most likely with tables.
7. **AS-LS01** and **AS-LS06** for the boundary-friction-against-film curve and the comparison with industrial data.

The 2002 Elsevier book chapters (Sutcliffe; Lenard) review items 2, 3 and 6 with figures and are a quicker first look if a library has the book.

**By-products for other open points of the project** (not followed here).

- A measured property table of a kerosene rolling oil (section 3.6).
- The technical-report archive of a Japanese aluminium maker is open as one PDF per volume (index: https://www.uacj.co.jp/development/rd/review/sumitomo_im/bn.html). Its title list has "Thermal crown in aluminium foil rolling" (vol. 26, 1985, p. 123) and "Roll surface temperature change and heat input in cold rolling" (vol. 37, 1996, p. 63); neither was opened. They bear on the thermal-crown gap of the earlier report (Part 5).

---

## 6. Searches made

Bibliographic and technical terms only.

**Web search (two engines).**
- Titles with "full text" or "pdf": "Measurements of friction in cold metal rolling"; "A semi-empirical friction model for cold metal rolling"; "Rolling of thin strip and foil: application of a tribological model"; "Surface finish and friction in cold metal rolling"; "A friction model applied in the cold rolling of aluminium strips"; "Friction at strip-roll interface in cold rolling"; "Effects of process parameters on friction in cold strip rolling"; the French title of the 1998 Paris thesis on mixed lubrication and of the 2001 Revue de Métallurgie paper.
- Topic phrases: thesis + Waterloo + cold rolling aluminium + friction + forward slip + tables; aluminium foil rolling mill trial + roll load + forward slip + rolling speed + kerosene; aluminium cold rolling coefficient of friction + rolling speed + low viscosity mineral oil + laboratory mill; open access + aluminium strip cold rolling + friction model + rolling speed + regression coefficients; Virginia Tech thesis + aluminium cold rolling + lubricant viscosity + forward slip; validation of a mixed-lubrication code on the Tabary or Marsault aluminium cases; figure captions of the 2002 foil paper; Miskolc thesis + cold rolling friction + 6061-T6 data.
- Japanese: aluminium foil rolling + rolling speed + friction coefficient + forward slip + rolling load (in Japanese); the maker's technical reports + forward slip + rolling speed + rolling oil viscosity + rolling stability; "aluminium cold rolling mathematical model part 4".

**J-STAGE search interface** (titles): aluminium + cold rolling + friction coefficient; aluminium + rolling + forward slip; foil rolling; aluminium + rolling + lubrication (+ speed); aluminium + rolling oil; aluminium + rolling + friction; and the English equivalents. The plasticity journal of 1975 is not held there. Script: `scripts/jstage_search.py`.

**Open-access index** (by DOI): AS-TAB96, AS-LS01, AS-LS02, AS-LS06, TR-ZHL92, AS-LZ97, TR-LIM84, AS-LEN92, AS-LEN04, AS-KON75, AS-KS94, AS-RS78, AS-SKL21, the three 1990-91 papers of the Cambridge thesis, Sutcliffe & Rayner 1998, Le & Sutcliffe 2002 (strip drawing), Reich et al. 2008. All listed as closed, no open copy.

**Repositories opened**: Wollongong (thesis downloaded through the repository's file service), Cambridge (thesis downloaded), Virginia Tech (thesis downloaded), Sydney UTS (thesis part 1 downloaded; part 2, the alloy development, not), Liège (2008 thesis downloaded), the Hungarian academy repository (paper downloaded), J-STAGE (1968 paper downloaded), the Budapest journal site (paper downloaded), the Japanese maker's archive (title list downloaded; its 1970s volumes hold no forward-slip paper by title).

**Not reachable or not open**: the Canadian national library host (library-archives.canada.ca) and the Cambridge department's personal web host did not resolve from this session (the first has to be allowed in the session's network settings to check whether the 1995 thesis is digitised); ASME, Taylor & Francis, Elsevier, Sage and Springer pages give abstracts only; one document-sharing preview of the Sutcliffe chapter stops after its section 4.2.

**Leads not followed**: the 2017 Miskolc thesis (in Hungarian) behind AS-SKL18; other Wollongong theses on mixed-film rolling; the 1970 paper on lubricant viscosity and the reduction of aluminium foil (Lubrication Engineering 26:26, cited in AS-DOM82); Reich et al. (2001, 2008) on starvation and film strength in aluminium cold rolling; Tsao & Sargent (1977-78); Domanti, Edwards and Yuen on foil rolling models; the trade journals (Light Metals, Aluminium, Iron and Steel Engineer). None of these showed an open full text in the searches above.

---

## Files

All under `/tmp/claude-0/-home-user-PhysicRollModel/2f99237c-57ca-5a74-a3d6-b1fb23e86cf7/scratchpad/alu-speed/` (no `report.md` there; see the note at the top).

- `dl_liu2002/`, `dl_szucs2018/`, `dl_szucs2020/`, `dl_mizuno1968/`, `dl_vt1982/`, `dl_sutcliffe1989/`, `dl_mansell2007/`, `dl_stephany2008/`, `dl_uacj/`: one folder per download. Nothing in them was executed.
- `work/*.txt`: text layers; `work/img/`: 300 dpi renders and crops of the digitised figures.
- `scripts/digitise_liu.py` (grid lines and marker centroids from a crop; needs the imaging and array packages), `scripts/liu_convert.py` (pixels to values; standard library), `scripts/fits.py` (law fits and the regression table; standard library), `scripts/jstage_search.py`. Run with `python3 -I`.