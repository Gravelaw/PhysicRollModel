# Second literature pass, results for family C: Thermal and coolant

Working file of `literature-second-pass.md`. Read tags: FT full text read, EX extract or part, AB abstract only, REC data-base record or agent digest only, CIT seen as a citation, `[computed]`, `[derived]`. Source ids with `L2-` are new and listed in the note; other ids are the repository's.

## G-TH-01. Spray heat-transfer coefficient for kerosene on a work roll: **narrowed**

- Still no published absolute coefficient for kerosene on a roll. TR-COL89 lists an internal mill-builder report of 1985 on 'heat transfer measurements of kerosene sprays' (seen as a reference, through Exa). So the measurement exists and is not public.
- SN4 (the nozzle maker's rotating-roll study; its result table read through the Exa search, EX): water, flat-jet nozzles on a heated rotating roll, two rows, 100 mm: 8.7, 10.3, 11.1 kW/m²K at 3, 5, 7 bar (mean over the wetted length of 900 mm of the unrolled surface); one row 6.0, three rows 14.0 kW/m²K; 2.5 m/s instead of 1.0 m/s +5 %.
- L2-YAM60 (not read by me; Exa agent digest): jets of mineral oils, rape oil, petroleum and water on a plate: stagnation coefficient proportional to Re^0.45; water at least four times the oils at equal flow.
- L2-LEL99 (AB): free oil jet, Prandtl number 48 to 445, Reynolds number 109 to 8592, more than 700 points, Nusselt correlations with a property-ratio term; constant-property correlations under-predict by more than 100 % at large wall-to-oil temperature difference. Kerosene (Prandtl about 20 to 30) is below its range.
- L2-DAV96 (lead, closed): the method paper of a 500 mm rotating-roll rig with 42 kW heating; a later trade article from the same group says a 4 % emulsion is 'still very effective compared with mineral oils'.

Still missing: The absolute value for kerosene, its flow exponent and its basis. An estimate can now be bracketed from two sides only.

Use in the tool: A plausibility band for the entered coefficient, stated as derived: water flat jets 6 to 14 kW/m²K on the wetted patch, oils a third to a sixth of water (SN16) or under a quarter (L2-YAM60), so 1 to 4.7 kW/m²K on the same basis `[derived]`. The simulated 2.5 to 4.3 lies inside. It does not replace calibration on the mill.

Results returned: OpenAlex keyword 132 (10 queries); Crossref 40; citations both ways from 2 seeds 7; J-STAGE 49; arXiv 0; OSTI 30; HAL 15; DOAJ 16; Zenodo 50; Figshare 28; DataCite 1. 341 unique records, 127 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 473 unique, 136 passed the screen. Terms: `raw/G-TH-01_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-TH-02. Thermal crown build-up, measured: **still open**

- L2-HAO11 (AB): a finite-difference thermal crown model of a single-stand foil mill, 'computed and measured surface temperature ... good consistence', crown against time. Closed; no number in the abstract.
- Two Chinese master's theses (abstracts through Exa): roll temperature field of a 400 x 1850 aluminium cold mill (2003) and of a 1600 four-high aluminium cold mill (2017), both 'consistent with the measurement'. No numbers in the abstracts.
- TM-LA9 again as abstract only. No open thermal crown record.

Still missing: Unchanged: a crown-against-time curve and time constants.

Use in the tool: None.

Results returned: OpenAlex keyword 100 (9 queries); Crossref 40; citations both ways from 1 seeds 1; J-STAGE 25; arXiv 0; OSTI 30; HAL 1; DOAJ 5; Zenodo 50; Figshare 26; DataCite 30. 274 unique records, 18 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 289 unique, 13 passed the screen. Terms: `raw/G-TH-02_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-TH-03. Heat partition and interface conductance: **narrowed**

- L2-YIN03 (FT, mirror; the paper the repository held as an abstract): conditions of the only measured foil-mill partition are now known. 1350 foil mill, 3A21, 1010 mm, 85 to 45 µm, 5.0 to 6.4 m/s, 1280 to 1300 kN, coolant 38 °C in and 42 °C out, room temperature as strip entry temperature. Strip share 0.111, 0.137, 0.136, 0.174, 0.288, 0.332; roll share 0.668 to 0.889. Method: the strip share is the heat carried out by the strip (from its exit surface temperature), the roll share is the heat carried off by the coolant. The authors say the coolant also takes heat from the strip and that this part cannot be separated.
- L2-STA23 (not read by me; Exa agent digest): 1050 on a four-high mill, 0.5 to 4 m/s: strip temperature rises by 38 K and the roll surface by 10.5 K from the lowest to the highest speed.

Still missing: A value at sheet gauge; an interface conductance. The 0.11 to 0.33 is a net balance after cooling, so it is a lower bound on the share the strip receives in the roll gap `[derived]`.

Use in the tool: Correct the wording in the register (L-HEAT-02 says 'abstract only') and encode the six pairs as a reference record for `bite_tribology.heat_partition` with the pass data.

Results returned: OpenAlex keyword 76 (5 queries); Crossref 40; J-STAGE 30; OSTI 30; HAL 15; DOAJ 15. 192 unique records, 59 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-03_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-TH-04. Footprint profile of a flat-fan nozzle with oil: **still open**

- Leads: oil-spray tests with commercial flat-fan nozzles for electric motor cooling (2024, one open: 10.1016/j.ijthermalsci.2024.109244), with spray angle, coverage and coefficient for a viscous oil; impact pressure distribution of flat-fan nozzles (water, 2016, open). Not read in full.

Still missing: A measured cross-fan profile with numbers for a thin oil.

Use in the tool: None.

Results returned: OpenAlex keyword 104 (4 queries); Crossref 40; arXiv 2; OSTI 30; HAL 11; DOAJ 30; Zenodo 25; Figshare 6; DataCite 6. 206 unique records, 78 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-04_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-TH-05. Roll and strip temperatures on a foil mill; blocked-nozzle band: **narrowed**

- L2-YIN03 (FT, mirror): exit strip surface temperature at five points across 1010 mm, by infra-red, for three nozzle states, two coils each. All zone nozzles open or evenly set: 85 to 87, 82 to 83, 69 to 70 and 65 to 67 °C, flat within 2 K across the width. With the zone nozzles closed over one part of the width (state III) the strip there is 69 to 71 °C against 61 to 62 °C beside it: 7 to 10 K. Which rows are open in which state is in a table that is damaged in the copy.

Still missing: Roll surface temperature; the flatness or gauge that went with the 7 to 10 K; the nozzle table.

Use in the tool: A reference record for the width model: a closed cooling zone gives 7 to 10 K at the strip exit at 85 to 45 µm and 5 to 6 m/s. It can be compared with `width.local_state` on a matching case.

Results returned: OpenAlex keyword 50 (4 queries); Crossref 40; J-STAGE 18; OSTI 30; HAL 13; DOAJ 15; Zenodo 25; Figshare 24; DataCite 0. 213 unique records, 52 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-05_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-TH-06. Cooling of a foil coil: **still open**

- Only steel coils in bell furnaces (radial effective conductivity models, 2002) and a magnesium coil model (2018, open).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 51 (4 queries); Crossref 40; OSTI 15; HAL 15; DOAJ 16. 133 unique records, 9 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-06_all.csv`, column `how`; plan in `harness/gaps.py`.
