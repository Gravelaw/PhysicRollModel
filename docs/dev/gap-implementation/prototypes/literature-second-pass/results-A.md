# Second literature pass, results for family A: Roll gap and friction

Working file of `literature-second-pass.md`. Read tags: FT full text read, EX extract or part, AB abstract only, REC data-base record or agent digest only, CIT seen as a citation, `[computed]`, `[derived]`. Source ids with `L2-` are new and listed in the note; other ids are the repository's.

## G-RG-01. Friction against rolling speed, aluminium in kerosene-type oil: **still open**

- No fitted law and no table for aluminium in a kerosene-type oil at mill speed was found in any data base.
- L2-KJ97 (AB): the 1997 foil paper with 'speed' and 'friction' in its title is a simulation of a Stribeck curve, not a measurement. The repository already says so; the OpenAlex abstract confirms it.
- L2-WZZ12 (AB): 'Friction and forward slip in high-speed cold rolling of aluminium alloys' (2012). The abstract names no speed, no oil and no number.
- L2-SUN00 (AB, through Exa): a 2000 Chinese paper measures the oil film in the deformation zone of foil rolling against oil viscosity, speed and reduction. The numbers are not in the abstract.
- L2-YIN03 (FT, mirror copy): prints two speeds per coil on a foil pass 85 to 45 µm. They cannot both be strip speeds (the gauge ratio is 1.89, the speed ratio 1.06 to 1.07). If the first is the roll speed, the forward slip is 6.0 to 6.9 %, higher by 0.5 to 0.9 points at 5.7 to 6.0 m/s than at 5.0 m/s `[derived; the source calls them entry and exit speed]`.
- The Exa agent returned the sources the repository already holds (AS-LIU02 is missing from its list; TR-ZHL92, TR-LIM84, AS-LEN92, AS-RS78, AS-TAH03, PQS-BUT11, AS-MIZ68, AS-SUT89, P4-ABB09), all at abstract level.

Still missing: Everything the earlier note asked for. The paywalled papers AS-LS02, AS-TAB96, AS-LEN04, AS-KON75 remain the only route. OpenAlex lists all of them as closed.

Use in the tool: Nothing new to code. The `tribology.speed_law` input stays the way to carry a law.

Results returned: OpenAlex keyword 137 (10 queries); Crossref 80; citations both ways from 6 seeds 256; J-STAGE 49; arXiv 0; OSTI 30; HAL 4; DOAJ 13; Zenodo 50; Figshare 2; DataCite 3. 451 unique records, 103 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 255 unique, 20 passed the screen. Terms: `raw/G-RG-01_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-02. Measured foil pass below 13 µm with every input: **narrowed**

- No pass ending below 13 µm with force, width and roll diameter was found. Three records at thicker gauge are new to the repository.
- L2-EP152 (FT, patent): work rolls 165 mm diameter and 1100 mm barrel, backup rolls 380 mm; alloyed foil 40 to 20 µm; 1100 kN total (1000 N/mm of barrel) at 320 m/min; after a change of the backup rolls the same gauge at 550 N/mm and 450 m/min. Strip width, tensions and slip are not given. It is the only record found with the roll diameter printed.
- L2-YIN03 (FT, mirror): 3A21 (3003 type), 1010 mm wide, 85 to 45 µm, six coils: force 1280 to 1300 kN, that is 1.27 to 1.29 kN/mm `[computed]`; speeds 5.0 to 6.4 m/s; coolant 38 °C in, 42 °C out. Roll diameter and tensions not given (a '1350' foil mill).
- L2-WAN97 (FT, mirror): alloy 1100, 840 mm wide, same mill type: 0.40 to 0.24 mm 1533 kN with 10.4 and 6.7 kN tension; 0.24 to 0.15 mm 1564 kN with 11.7 and 4.9 kN; 0.16 to 0.11 mm 1105 kN with 6.1 and 2.6 kN. A force model fitted to 90 such measurements is printed (see G-MC-02).
- The Exa agent confirmed the trial table of the patent family the repository holds (TF-EP136): doubled 2 x 27 to 2 x 13 µm, 1490 mm, 686 m/min, 373 t. No roll diameter.

Still missing: A pass ending at 5 to 13 µm with force, width and roll diameter together; any measured slip. Unchanged.

Use in the tool: Encode L2-EP152 and L2-YIN03 as two more bounding records in the foil force check (kN/mm against gauge), beside the patent records. L2-EP152 is the one record where the foil models can be run with a printed roll radius.

Results returned: OpenAlex keyword 103 (9 queries); Crossref 40; citations both ways from 2 seeds 252; J-STAGE 58; arXiv 1; OSTI 15; HAL 3; DOAJ 2; Zenodo 50; Figshare 12; DataCite 3. 444 unique records, 94 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 246 unique, 28 passed the screen. Terms: `raw/G-RG-02_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-03. Boundary friction and contact-area law: **still open**

- Citation following from AS-LS01, AS-TAB96 and AS-LS06 returns the known family (two-wavelength model 2000 and 2003, surface roughness measurements 2000, a 2007 department report). All closed access. No printed curve.

Still missing: The fitted `mu_c(h_s, r)` curve and a single agreed crushing law.

Use in the tool: None.

Results returned: OpenAlex keyword 76 (5 queries); Crossref 40; citations both ways from 3 seeds 169; J-STAGE 30; arXiv 0; OSTI 30; HAL 2; DOAJ 1. 283 unique records, 123 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-03_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-04. Roll-gap model of a doubled pass: **still open**

- No force model of two sheets with an oiled interface. The data bases return only the matt-surface models (2004 to 2014, closed access) that the repository already names.
- L2-NIE24 (EX, through Exa): laboratory pack rolling of aluminium to about 2 µm between cover sheets, 50 mm work rolls. No force, speed or tension.

Still missing: Unchanged: a model, or a test of 'one strip of twice the gauge'. The same-force pair of LG-CN45B stays the only indication.

Use in the tool: None.

Results returned: OpenAlex keyword 109 (9 queries); Crossref 40; citations both ways from 1 seeds 190; J-STAGE 2; arXiv 0; OSTI 30; HAL 0; DOAJ 0; Zenodo 25; Figshare 1; DataCite 0. 377 unique records, 65 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-04_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-05. Kerosene rolling oil at roll-gap pressure: **still open**

- One lead: 'Measurements of the rheological properties of a kerosene metal-rolling lubricant' (1991, closed), found as a reference of AS-LS02 and AS-TAB96. It is most likely the journal form of the thesis data the repository already uses (E6).
- Recent open papers give limiting shear stress methods for gear and base oils, not for a 2 mm²/s oil.

Still missing: High-pressure viscosity above 100 MPa and a limiting shear stress for a kerosene oil with additives.

Use in the tool: None.

Results returned: OpenAlex keyword 76 (5 queries); Crossref 40; J-STAGE 9; OSTI 30; HAL 16; DOAJ 18; Zenodo 25; Figshare 6; DataCite 1. 216 unique records, 69 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-05_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-06. Oil film and the speed effect on gauge, measured: **still open**

- L2-EP152 (FT): states that in the saturated range the final gauge is set mainly by strip speed and less by mean tension, and gives one pair at 20 µm: 1000 N/mm at 320 m/min against 550 N/mm at 450 m/min. The backup rolls were changed between the two, so it is not a clean speed test.
- L2-SUN00 (AB): film thickness in foil rolling measured against speed and viscosity; no numbers seen.

Still missing: A curve of gauge against speed at constant load on a foil mill.

Use in the tool: None.

Results returned: OpenAlex keyword 81 (5 queries); Crossref 40; J-STAGE 3; OSTI 30; HAL 15; DOAJ 17. 174 unique records, 45 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-06_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-07. Minimum gauge and validity of foil roll-gap models: **still open**

- Open-access leads, located and not read: a 2014 study of the minimum foil thickness in asymmetric rolling with experiments (PLoS ONE, 10.1371/journal.pone.0106637; steel foil), a 2018 energy-method paper and a 2024 force-model paper for ultra-thin strip (ISIJ Int., open), a 2026 'minimal producible thickness' model (Metals, open). TF-XIA17 and its 2019 follow-up are closed.
- No author of a foil roll-gap model states a lowest gauge (Exa agent, same result as the repository).

Still missing: A verified printed form of Stone's formula was not sought again; a test of a foil model below 10 µm.

Use in the tool: None yet. The open papers are worth one reading session before the 8 µm floor is moved.

Results returned: OpenAlex keyword 135 (5 queries); Crossref 40; citations both ways from 2 seeds 102; J-STAGE 30; arXiv 0; OSTI 30; HAL 0; DOAJ 0. 303 unique records, 53 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-07_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-08. Roll kiss on an aluminium foil mill: **still open**

- The data bases return the known steel thin-strip family (edge contact models 2003 to 2018, mostly closed). Nothing measured on an aluminium foil mill.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 87 (5 queries); Crossref 40; citations both ways from 3 seeds 59; J-STAGE 30; OSTI 30; HAL 1; DOAJ 1. 225 unique records, 23 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-08_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-RG-09. Starvation, oil supply, friction at thread speed: **still open**

- Leads, not read: 'Film formation analysis with starvation in the inlet zone of cold rolling interface at high roll speeds' (Tribology Online 2009, free to read), 'Influence of plate-out oil film on lubrication characteristics in cold rolling' (ISIJ Int. 2012, open). Both are steel with emulsion.
- A 2001 paper on starvation in aluminium cold rolling is with an oil-in-water emulsion, not neat oil.

Still missing: Neat-oil starvation on aluminium; any friction at thread speed for foil.

Use in the tool: None.

Results returned: OpenAlex keyword 102 (4 queries); Crossref 40; OSTI 30; HAL 1; DOAJ 1. 165 unique records, 26 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-09_all.csv`, column `how`; plan in `harness/gaps.py`.
