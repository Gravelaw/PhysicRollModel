# Second literature pass, results for family D: Shape, stack and winding

Working file of `literature-second-pass.md`. Read tags: FT full text read, EX extract or part, AB abstract only, REC data-base record or agent digest only, CIT seen as a citation, `[computed]`, `[derived]`. Source ids with `L2-` are new and listed in the note; other ids are the repository's.

## G-SH-01. Stack law of wound aluminium foil: **closed**

- L2-OND20 (FT, with figures read): compression of stacks of 13 µm 8079 foil cut from wound coils, with oil and air between the laps. Effective radial modulus against pressure, loading, 5.7 mm stack: about 70 MPa at 0.4 MPa, 110 at 1, 190 at 2, 260 at 3, 320 MPa at 3.8 MPa, nearly a straight line `E_r = 35 + 75 P` (MPa) `[fit by eye to Fig. 7]`. A 54 mm stack with an extensometer follows the same line to 4 MPa and reaches about 400 MPa at 5.5 and 500 MPa at 7 MPa. Unloading is 4 to 6 times stiffer (about 400 MPa at 1 MPa, 1000 at 2, 1700 at 2.9 MPa). Thin stacks are stiffer: 1.5 mm gives about 150 to 440 MPa between 0.5 and 4 MPa, 0.9 mm reaches 1000 MPa at 2.5 MPa. Gaps of about one foil thickness between laps are seen. Bulk values printed: modulus 52.8 GPa (as printed), Poisson ratio 0.34, proof stress 160 MPa.
- Its references name the aluminium winding work to follow: a 2008 Light Metals paper 'Optimizing the winding of aluminum strip' and a 2005 Aachen thesis on the simulation of winding aluminium strip. Neither is in OpenAlex; not read.

Still missing: Friction between oily laps; other gauges and oils; measured ridge build-up. The authors say thinner foil is softer and give no law for it.

Use in the tool: A sourced default for the winding model's stack law for foil near 13 µm: slope about 75 (dimensionless) with an offset of about 35 MPa on loading, and the 4 to 6 times stiffer unloading as the second bound. L-COIL-09 can be reworded from 'no value' to 'one measured law, one gauge'.

Results returned: OpenAlex keyword 101 (7 queries); Crossref 40; citations both ways from 1 seeds 61; J-STAGE 2; arXiv 0; OSTI 30; HAL 0; DOAJ 0; Zenodo 50; Figshare 29; DataCite 42. 329 unique records, 61 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 407 unique, 20 passed the screen. Terms: `raw/G-SH-01_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-SH-02. Transfer of a narrow roll stripe at foil gauge: **still open**

- The only quantitative paper remains RG34 (2022), re-found by search. A 2020 paper on a work roll contour against a flatness defect of electronic foil (repository copy, not read) and RG5 are the foil leads.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 75 (5 queries); Crossref 40; citations both ways from 2 seeds 162; J-STAGE 30; OSTI 30; HAL 3; DOAJ 0. 323 unique records, 118 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-02_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-SH-03. Validated shape model and bender influence for a foil mill: **still open**

- 'Mathematical models and flatness control of an aluminum foil rolling mill' (SICE 2003) is in OpenAlex without abstract, closed. A 2013 conference paper on flatness control of a foil mill (AB) gives no validation data.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 81 (5 queries); Crossref 40; citations both ways from 1 seeds 22; J-STAGE 30; OSTI 30; HAL 0; DOAJ 0. 184 unique records, 10 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-03_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-SH-04. Air film and nip in foil winding: **still open**

- Open leads from one web-handling archive: 'Entrained air films in center wound rolls, with and without the nip' (1997), 'Air entrainment during film winding with layon rolls' (1995), 'A computational analysis of air entrainment with a nip roller' (2002), and a 2008 model with a grooved nip roll. All for plastic film. Abstracts only.

Still missing: A test on oily aluminium foil; a traction coefficient.

Use in the tool: The 1997 and 2002 papers likely hold the nip film formula the gap study says is missing from the reports. Worth reading before G10 is taken further.

Results returned: OpenAlex keyword 54 (3 queries); Crossref 40; J-STAGE 21; OSTI 30; HAL 0; DOAJ 4. 129 unique records, 32 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-04_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-SH-05. Tension lines in battery foil: **still open**

- Nothing beyond the repository's TR-ZUO24 and the web-handling wrinkle papers.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 52 (3 queries); Crossref 40; J-STAGE 21; OSTI 30; HAL 0; DOAJ 1. 141 unique records, 12 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-05_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-SH-06. Roll grinding: cambers, marks and wear in numbers: **still open**

- Nothing with numbers for foil rolls. 'Analysis of surface roughness of cold-rolled aluminium foil' (Wear 2000, closed) and a thesis on the grindability of roll steels for aluminium mills (HAL, 2014) are leads.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 87 (7 queries); Crossref 40; J-STAGE 30; OSTI 30; HAL 0; DOAJ 1; Zenodo 50; Figshare 24; DataCite 0. 257 unique records, 64 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-06_all.csv`, column `how`; plan in `harness/gaps.py`.
