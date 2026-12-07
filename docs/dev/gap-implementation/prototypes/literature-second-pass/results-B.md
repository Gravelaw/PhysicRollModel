# Second literature pass, results for family B: Material

Working file of `literature-second-pass.md`. Read tags: FT full text read, EX extract or part, AB abstract only, REC data-base record or agent digest only, CIT seen as a citation, `[computed]`, `[derived]`. Source ids with `L2-` are new and listed in the note; other ids are the repository's.

## G-MAT-01. Rate and temperature term of the flow stress of foil alloys: **narrowed**

- L2-TAN09 (FT; values read off Fig. 11a): tensile tests from 1e-2 to 1e3 /s on ten aluminium alloys. For 1100-H14 (flow stress about 140 MPa) and 3003-H24 (165 to 200 MPa) the relative rate gradient `C = ((sigma - sigma_s)/sigma_s) / ln(rate / 1e-2 /s)` is 0.004 to 0.008. For 1050-O it is 0.010 to 0.017. It falls as the quasi-static flow stress rises (a hyperbola in the paper's fit). Mg-bearing alloys (5052, 5056) are at or below zero.
- L2-WAN97 (FT, mirror): flow stress law fitted to cam-plastometer tests on foil stock, `sigma = sigma_0 (rate/10)^a1 (strain/0.3)^a2`: 1100: 96.4 MPa, a1 0.0309, a2 0.370; 1060: 84.5 MPa, 0.0173, 0.361; 3003: 149.4 MPa, -0.0160, 0.264; a fourth column (76.4 MPa, 0.0160, 0.399) is for the fourth alloy of the paper's list, 1199 (the table header is damaged in the copy). Test range and temper not stated.
- L2-HIG91 (AB and EX): 1050-O and 3003-O, 1e-3 to 4e3 /s: the flow stress rises with rate, 'rapidly' above 1e3 /s. Annealed material.
- L2-PAN18 (AB): 8011-H18 foil tested from 2e-4 to 40 /s; 'the stress level increases with the strain rate'; no number in the abstract. L2-KAN25 (AB): 1235 sheet on a tensile Hopkinson bar with a Johnson-Cook fit; constants not in the abstract; closed access.
- The repository's TM-LB1 (0.027 between 1e-5 and 1e-2 /s on 16 µm 1235-H18) is confirmed by its thesis version (L2-BON15, AB).

Still missing: Tests on H18 or H19 foil alloys between 1e3 and 1e4 /s, and any temperature term at those rates. The sources disagree by a factor of three to seven on the exponent: 0.004 to 0.008 (half-hard 1100, to 1e3 /s), 0.017 to 0.031 (plastometer fit), 0.027 (thin 1235-H18 foil, slow).

Use in the tool: Give `hardening.rate_temperature` two named published bounds instead of one value: from 1e-2 to 1e4 /s the factor on flow stress is about 1.06 to 1.11 with C = 0.004 to 0.008 and about 1.45 with m = 0.027 `[computed]`. Report both; keep it opt-in.

Results returned: OpenAlex keyword 215 (10 queries); Crossref 40; J-STAGE 30; arXiv 0; OSTI 16; HAL 10; DOAJ 11; Zenodo 50; Figshare 10; DataCite 2. 357 unique records, 45 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 632 unique, 64 passed the screen. Terms: `raw/G-MAT-01_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-MAT-02. Hardening curves of foil alloys to large strain: **narrowed**

- L2-FAN22 (FT): battery-foil alloys of the 1060 and 1100 type rolled to 13 µm. After an anneal at 1.5 mm (true strain 4.75): proof stress 169 to 211 MPa, tensile strength 193 to 238 MPa, ten compositions in a table. For 1060 with 0.04 % Cu annealed at 0.5, 1.5 and 4.0 mm (strain 3.65, 4.75, 5.73 `[computed]`): proof stress 172, 183, 196 MPa and tensile strength 186, 215, 223 MPa. Late slope about 11.5 MPa per unit strain on proof stress `[derived]`. Without copper the hardening rate of 1060 drops above strain 2.5; with 0.04 to 0.08 % Cu it does not.
- L2-HAR21 (FT, pages 1 to 3): hardness against reduction to 95 % for A1050 and an Al-Fe alloy (0.69 mol % Fe): both harden to 60 %; A1050 peaks at 80 % and settles near 43 HV; the Al-Fe alloy peaks at 60 %, falls a little at 80 % and clearly at 90 % and above. A 1977 Japanese paper (L2-TSU77, AB) shows the same for Al-Fe with dispersed particles. This agrees with the repository's alloy-group statement (TM-LB2).
- PK-S3 (FT here): twin-roll-cast 8079 from 8 mm to 6.35 µm: no change of tensile or proof stress between effective strain 1.5 and 4.2; hardness 29 to 42 HV after the anneal, then flat. Values are in figures.

Still missing: Tables for 8011, 8079, 8021 and 1235 as strength against strain; the figures of L2-HAR21 and PK-S3 would have to be digitised.

Use in the tool: A first parameter set for one alloy group: 1xxx battery foil with a little copper, positive late slope about 10 to 18 MPa per unit strain between strain 3.6 and 5.7, level 170 to 240 MPa at 13 µm. It can replace the synthetic demo parameters of the battery-foil demo and feed the Voce late slope with a source.

Results returned: OpenAlex keyword 131 (9 queries); Crossref 40; J-STAGE 31; OSTI 15; HAL 15; DOAJ 15; Zenodo 50; Figshare 0; DataCite 0. 269 unique records, 38 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-02_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-MAT-03. Flow-stress laws for the strip alloys: **narrowed**

- L2-WED21 (FT text, tables in part): 3104-H19 can stock followed through can forming to an effective strain of 2. Proof stress 294 MPa at strain 0.38, 290 at 0.94, 301 at 1.14, 321 at 1.48, 346 MPa after the third ironing step (tensile strength 328 to 374 MPa). Model form `sigma = A eps^m1 exp(m2 eps) (1+eps)^m3 exp(m4 eps)`; room temperature, 0.005 /s; no rate term ('lack of sensitivity to strain rate'). The fitted coefficients are in a table not extracted here.

Still missing: 3003, 3105, 5052, 5182 and the 4xxx liners; coefficients of L2-WED21.

Use in the tool: One more encoded reference curve for the can-body product, if strip products are built on.

Results returned: OpenAlex keyword 125 (5 queries); Crossref 40; J-STAGE 30; OSTI 19; HAL 0; DOAJ 1. 204 unique records, 14 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-03_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-MAT-04. Softening of a hard coil: **narrowed**

- L2-FAN22 (FT): softening at room temperature after very large strain. 1060 with 0.04 % Cu at strain 5.7: proof stress 196, 189, 186 MPa after 0, 2, 4 days; tensile strength 223, 219, 217 MPa. Twin-roll-cast 1100 with 0.26 % Si at strain 5.5: proof stress 218, 216, 215, 213, 211 MPa after 0, 2, 4, 8, 16 days; elongation 4.0 to 3.3 %. The rate falls with time.
- PQF-HEE10 (AB, now with abstract text): static recovery of 8079 between cold rolling passes was measured for several temperatures and built into a flow-stress model; the softening is made up again in the next pass. Closed access.

Still missing: Curves between 60 and 200 °C for hours to days; the figures behind the 90 °C battery-foil statement.

Use in the tool: The recipe's softening rule can add one sourced statement: a hard 1xxx foil loses 3 to 5 % of proof stress in 4 to 16 days at room temperature. It gives the size of the effect a strength test date can hide.

Results returned: OpenAlex keyword 125 (5 queries); Crossref 40; J-STAGE 14; OSTI 30; HAL 6; DOAJ 15. 216 unique records, 18 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-04_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-MAT-05. Toughness and breaks of hard thin foil: **still open**

- Leads: two theses on the fracture of packaging foil and laminates (Blekinge, 2004 and 2012, open; annealed foil, as the repository's WE-KAO). PK-S16 has a figure of break rate against speed for 13 µm doubled foil, already known.

Still missing: Toughness of H18 foil; break rate against tension or gauge.

Use in the tool: None.

Results returned: OpenAlex keyword 77 (5 queries); Crossref 40; citations both ways from 1 seeds 74; J-STAGE 30; OSTI 30; HAL 3; DOAJ 2; Zenodo 25; Figshare 1; DataCite 0. 279 unique records, 6 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-05_all.csv`, column `how`; plan in `harness/gaps.py`.
