# Second literature pass through open research data bases (2026-12-06)

Research only. Nothing in the repository was changed. Search was by technical topic only: no
plant, company, person or project name went into any request. Everything read from the web was
treated as data.

Read tags: `FT` full text read (the part is stated), `EX` extract or part, `AB` abstract only,
`REC` data-base record or search-agent digest only (not opened by me), `VP` vendor or trade page,
`CIT` seen only as a citation, `[computed]` my arithmetic on printed numbers, `[derived]` my own
reasoning. New sources carry the prefix `L2-`; other ids are the repository's and keep the read
level of the report that owns them unless "here" is said.

## The answer

The owner's question was whether the gaps left by the earlier research can be closed by going
through open research data bases instead of web search, and whether Exa's list-building helps.

**Short answer.** Of the 40 gaps searched, 1 is closed, 10 are narrowed and 29 are still open.
The data bases are systematic and cheap, and they confirm that most of the earlier "not found"
entries are true absences in the open literature, not misses of the search. The gaps that moved
are in material data, winding and heat. The three gaps that matter most (friction against speed
for aluminium in kerosene, an open coil log of an aluminium mill, a measured foil pass below
13 µm with every input) did not move. They need a library for four paywalled papers, or a plant.

| Family | Gaps | Closed | Narrowed | Still open |
|---|---|---|---|---|
| A. Roll gap and friction | 9 | 0 | 1 | 8 |
| B. Material | 5 | 0 | 4 | 1 |
| C. Thermal and coolant | 6 | 0 | 3 | 3 |
| D. Shape, stack and winding | 6 | 1 | 0 | 5 |
| E. Transitions and dynamics | 4 | 0 | 0 | 4 |
| F. Surface, pinholes and pack rolling | 5 | 0 | 1 | 4 |
| G. Measurement and control | 2 | 0 | 1 | 1 |
| H. Open data sets and codes | 3 | 0 | 0 | 3 |
| **All** | **40** | **1** | **10** | **29** |

The gap ledger with the 40 gaps, their ranks and seven more that were not searched is in
`gap-ledger.md` (delivered with this note).

### The findings that matter most

1. **A measured stack law for wound aluminium foil exists** (closes G-SH-01, register row
   `L-COIL-09` "no value"). Stacks of 13 µm 8079 foil cut from coils: effective radial modulus
   about 70 MPa at 0.4 MPa rising nearly linearly to 320 MPa at 3.8 MPa on loading, roughly
   `E_r = 35 + 75 P` in MPa `[fit by eye]`, and 4 to 6 times stiffer on unloading [L2-OND20 FT].
   The winding model can take this as a sourced default for foil near that gauge.
2. **The rate term of the flow stress now has three published values for 1xxx alloys, and they
   disagree** (narrows G-MAT-01). Half-hard 1100-H14 and 3003-H24 tested to 1e3 /s give a
   relative gradient of 0.004 to 0.008 per unit of ln(rate) [L2-TAN09 FT]. A plastometer fit for
   foil stock on a foil mill gives exponents 0.031 (1100) and 0.017 (1060) [L2-WAN97 FT]. The
   repository's value is 0.027 for 16 µm 1235-H18 foil at slow rates [TM-LB1]. Between 1e-2 and
   1e4 /s that is a factor of about 1.06 to 1.11 against about 1.45 on the flow stress
   `[computed; one decade beyond the tests of L2-TAN09]`. No test on H18 foil alloys between 1e3
   and 1e4 /s was found.
3. **A hardening curve to true strain 5.7 for battery-foil alloys is printed** (narrows G-MAT-02
   and G-MAT-04). 1060 with 0.04 % Cu rolled to 13 µm from anneals at 0.5, 1.5 and 4.0 mm: proof
   stress 172, 183, 196 MPa, tensile strength 186, 215, 223 MPa; ten 1060 and 1100 variants at
   strain 4.75 lie at 169 to 211 MPa proof stress. The same paper shows a loss of 3 to 5 % of
   proof stress in 4 to 16 days at room temperature after such strains [L2-FAN22 FT].
4. **The one measured foil-mill heat partition was read in full, with its pass data and strip
   temperatures** (narrows G-TH-03 and G-TH-05). 85 to 45 µm, 1010 mm wide, 5.0 to 6.4 m/s,
   1280 to 1300 kN; strip exit temperature 61 to 87 °C at five points across the width; with the
   zone nozzles closed over part of the width the strip is 7 to 10 K hotter there; strip share
   0.11 to 0.33 by a balance that counts the coolant's heat as the roll's [L2-YIN03 FT].
5. **Three foil-mill force records are new, none below 13 µm** (narrows G-RG-02). A patent
   prints the work roll diameter (165 mm) with 1000 and 550 N/mm at 40 to 20 µm [L2-EP152 FT];
   the heat paper gives 1.27 to 1.29 kN/mm at 85 to 45 µm `[computed]`; a force-model paper
   gives three measured passes of 1100 at 0.40 to 0.11 mm with tensions and a set-up model fitted
   to 90 passes [L2-WAN97 FT].
6. **For the kerosene spray coefficient the measurement exists and is not public.** A thesis in
   the repository's lists cites an internal 1985 report on kerosene sprays [TR-COL89, reference
   list, EX]. Published oil-jet and water-on-roll data bracket a value of 1 to 4.7 kW/m²K on the
   wetted patch `[derived]`, which contains the simulated 2.5 to 4.3 the tool compares with.
7. **Exa and the data bases found different things.** The data bases gave the citation network,
   abstracts, open-access links, licences and file sizes. Exa gave what no open index holds:
   Chinese journal papers through text mirrors, patents with trial tables, and table contents.
   Five of the eight sources that carry this note's new numbers came from Exa.

## Method

**Stage 1.** The gap ledger was written before any search (`gap-ledger.md`): 47 gaps from the gap
study ([simulation-coverage-gaps.md](../../simulation-coverage-gaps.md) section 11), the register
([limitations.md](../../limitations.md)), the "looked for and not found" parts of the reports in
this folder, the lowest-gauge note and the equation audit. 40 were searched.

**Stage 2.** A harness in Python (standard library only; `harness/lit.py`, `gaps.py`,
`run_gaps.py`, `round2.py`, `read.py`) ran, per gap: keyword queries in OpenAlex (title and
abstract, and full-text search) and Crossref; citations both ways from the seed papers in OpenAlex
with a second step from the three best citing papers; arXiv; the J-STAGE search interface; OSTI,
HAL and DOAJ; and for data sets Zenodo, Figshare and DataCite. Requests carried a generic client
name and no address, were throttled per host and cached on disk.

- 227 OpenAlex keyword queries: 129 English, 9 German, 81 Chinese or Japanese, 8 Russian.
- 11 262 results in the first round, 10 433 unique. A keyword screen kept 2 119 (20 %). I read
  the screened titles, up to 120 per gap, about 4 000 lines. A second round of 8 gaps with
  targeted terms added 2 845 unique records, 292 through the screen.
- 29 records were looked up for their abstract and open-access locations. 14 downloads of open
  full texts were tried: 8 worked at once, 1 by a second route, 1 gave only a landing page, 2
  failed, and the site of one Chinese journal returned an empty page twice. Those two papers were
  then read through Exa's page fetch.
- About 1 190 requests in all; 8 minutes of machine time for the first round. Cache 82 MB (not
  delivered), result tables 14 MB (`raw/`, one CSV per gap).

**What the data bases cover and do not.**

| Data base | Reached | Use here | Result |
|---|---|---|---|
| OpenAlex | yes | keywords, citations, abstracts, open-access links | The backbone. 4 335 unique records, 25 % through the screen. 69 % of the screened records are flagged open access. |
| Crossref | yes | keywords | 1 585 records, 22 % through the screen. Good for old papers (1957 to 1975 trade and society journals) that OpenAlex ranks low. No abstracts for most. |
| J-STAGE search interface | yes | Japanese and English terms | 880 records. The only working route to Japanese titles. |
| arXiv | yes | preprints | 9 records in all for 40 gaps. Of no use in this field. |
| OSTI | yes | reports | 949 records, 2 % on the subject. Of no use here. |
| HAL, DOAJ | yes | open archives | Need short queries. A few French theses and open journals. |
| Zenodo, Figshare, DataCite | yes | data sets | DataCite is the widest (it also lists Mendeley Data, IEEE DataPort, Dryad and a code-archive mirror). Figshare search returns mostly figure fragments of open papers (5 % on subject). |
| Mendeley Data | yes, by its search route `api/research-data/search` | one check | Nothing beyond DataCite. |
| CORE | one probe answered; the site search answers 403 | not used | |
| OpenAIRE, a university Dataverse, a space-agency report server, a standards-institute data portal | reached | not used | No reason to expect rolling data; left out for time. |
| Semantic Scholar | 429 without a key | skipped, as instructed | |
| The Lens | 401 (token needed) | not used | |
| Espacenet and the patent office's search service | 403 | not used | One patent was read on the patent office's publication server, found through Exa. No patent index could be searched by the harness. |
| Open thesis indexes | one answered 403, one answered with a redirect that was not followed, one has no working search route, the national UK service's search route answers 404 | not used | Theses came through OpenAlex (it indexes university repositories), HAL and Exa. |
| Materials Project | documentation reached; the interface answers 401 without a personal key | read only | See below. |

**Languages.** OpenAlex returned 56 records for 81 Chinese and Japanese queries and none for 8
Russian ones. Of its screened records 1 037 are in English, 25 in Chinese, 9 in Japanese, 3 in
German. Chinese journals with their own DOI prefix (the two papers that matter most here) are not
in OpenAlex at all. The Chinese index that holds this field is not open. So the "systematic" pass
is systematic for English-language journals and for Japanese society journals, and not for
Chinese, German and Russian trade literature.

**Materials Project.** It holds properties computed from first principles for crystalline
compounds: formation energy, crystal structure, elastic tensor of the perfect crystal, phonons,
surfaces, some grain boundaries. Its interface needs a personal key, which was not available.
None of the 40 gaps is about such a property. It could serve only side questions: elastic
constants of aluminium and of the particles in foil alloys (Al13Fe4, Al6Fe, the Al-Fe-Si phases)
for a particle model of pinholes or of work softening, which the tool does not have. Flow stress,
friction, heat transfer and winding behaviour are not in it and cannot be. Open sources that fit
alloy data better, each checked as really open: the Zenodo set of 51 tensile tests on 9 µm 8079
foil (the repository's M1; 2 MB, licence "other-open"); a Mendeley Data set of 154 stress-strain
curves of 6061-T651 at six temperatures (10.17632/rd6jm9tyb6.1; another alloy); Zenodo sets of
6082 flow curves and of 6061 hot torsion (other alloys, hot); a standards institute's benchmark
tensile data for 6xxx sheet. No open data base of flow curves for 1xxx or 8xxx alloys exists in
the indexes searched. Commercial property data bases were not used; two answered 403.

**Stage 3.** Exa: six research-agent runs (list-building), eight web searches and one page fetch
on the ten highest-ranked gaps. Digest in `raw/exa_runs.md`.

## Results per gap

Each block gives the status, what was found with its read level, what is still missing, what the
tool could do with it, and what was searched, so that nobody repeats it. The same text is in the
working files `results-A.md` to `results-H.md`.

### A. Roll gap and friction

#### G-RG-01. Friction against rolling speed, aluminium in kerosene-type oil: **still open**

- No fitted law and no table for aluminium in a kerosene-type oil at mill speed was found in any data base.
- L2-KJ97 (AB): the 1997 foil paper with 'speed' and 'friction' in its title is a simulation of a Stribeck curve, not a measurement. The repository already says so; the OpenAlex abstract confirms it.
- L2-WZZ12 (AB): 'Friction and forward slip in high-speed cold rolling of aluminium alloys' (2012). The abstract names no speed, no oil and no number.
- L2-SUN00 (AB, through Exa): a 2000 Chinese paper measures the oil film in the deformation zone of foil rolling against oil viscosity, speed and reduction. The numbers are not in the abstract.
- L2-YIN03 (FT, mirror copy): prints two speeds per coil on a foil pass 85 to 45 µm. They cannot both be strip speeds (the gauge ratio is 1.89, the speed ratio 1.06 to 1.07). If the first is the roll speed, the forward slip is 6.0 to 6.9 %, higher by 0.5 to 0.9 points at 5.7 to 6.0 m/s than at 5.0 m/s `[derived; the source calls them entry and exit speed]`.
- The Exa agent returned the sources the repository already holds (AS-LIU02 is missing from its list; TR-ZHL92, TR-LIM84, AS-LEN92, AS-RS78, AS-TAH03, PQS-BUT11, AS-MIZ68, AS-SUT89, P4-ABB09), all at abstract level.

Still missing: Everything the earlier note asked for. The paywalled papers AS-LS02, AS-TAB96, AS-LEN04, AS-KON75 remain the only route. OpenAlex lists all of them as closed.

Use in the tool: Nothing new to code. The `tribology.speed_law` input stays the way to carry a law.

Results returned: OpenAlex keyword 137 (10 queries); Crossref 80; citations both ways from 6 seeds 256; J-STAGE 49; arXiv 0; OSTI 30; HAL 4; DOAJ 13; Zenodo 50; Figshare 2; DataCite 3. 451 unique records, 103 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 255 unique, 20 passed the screen. Terms: `raw/G-RG-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-02. Measured foil pass below 13 µm with every input: **narrowed**

- No pass ending below 13 µm with force, width and roll diameter was found. Three records at thicker gauge are new to the repository.
- L2-EP152 (FT, patent): work rolls 165 mm diameter and 1100 mm barrel, backup rolls 380 mm; alloyed foil 40 to 20 µm; 1100 kN total (1000 N/mm of barrel) at 320 m/min; after a change of the backup rolls the same gauge at 550 N/mm and 450 m/min. Strip width, tensions and slip are not given. It is the only record found with the roll diameter printed.
- L2-YIN03 (FT, mirror): 3A21 (3003 type), 1010 mm wide, 85 to 45 µm, six coils: force 1280 to 1300 kN, that is 1.27 to 1.29 kN/mm `[computed]`; speeds 5.0 to 6.4 m/s; coolant 38 °C in, 42 °C out. Roll diameter and tensions not given (a '1350' foil mill).
- L2-WAN97 (FT, mirror): alloy 1100, 840 mm wide, same mill type: 0.40 to 0.24 mm 1533 kN with 10.4 and 6.7 kN tension; 0.24 to 0.15 mm 1564 kN with 11.7 and 4.9 kN; 0.16 to 0.11 mm 1105 kN with 6.1 and 2.6 kN. A force model fitted to 90 such measurements is printed (see G-MC-02).
- The Exa agent confirmed the trial table of the patent family the repository holds (TF-EP136): doubled 2 x 27 to 2 x 13 µm, 1490 mm, 686 m/min, 373 t. No roll diameter.

Still missing: A pass ending at 5 to 13 µm with force, width and roll diameter together; any measured slip. Unchanged.

Use in the tool: Encode L2-EP152 and L2-YIN03 as two more bounding records in the foil force check (kN/mm against gauge), beside the patent records. L2-EP152 is the one record where the foil models can be run with a printed roll radius.

Results returned: OpenAlex keyword 103 (9 queries); Crossref 40; citations both ways from 2 seeds 252; J-STAGE 58; arXiv 1; OSTI 15; HAL 3; DOAJ 2; Zenodo 50; Figshare 12; DataCite 3. 444 unique records, 94 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 246 unique, 28 passed the screen. Terms: `raw/G-RG-02_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-03. Boundary friction and contact-area law: **still open**

- Citation following from AS-LS01, AS-TAB96 and AS-LS06 returns the known family (two-wavelength model 2000 and 2003, surface roughness measurements 2000, a 2007 department report). All closed access. No printed curve.

Still missing: The fitted `mu_c(h_s, r)` curve and a single agreed crushing law.

Use in the tool: None.

Results returned: OpenAlex keyword 76 (5 queries); Crossref 40; citations both ways from 3 seeds 169; J-STAGE 30; arXiv 0; OSTI 30; HAL 2; DOAJ 1. 283 unique records, 123 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-03_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-04. Roll-gap model of a doubled pass: **still open**

- No force model of two sheets with an oiled interface. The data bases return only the matt-surface models (2004 to 2014, closed access) that the repository already names.
- L2-NIE24 (EX, through Exa): laboratory pack rolling of aluminium to about 2 µm between cover sheets, 50 mm work rolls. No force, speed or tension.

Still missing: Unchanged: a model, or a test of 'one strip of twice the gauge'. The same-force pair of LG-CN45B stays the only indication.

Use in the tool: None.

Results returned: OpenAlex keyword 109 (9 queries); Crossref 40; citations both ways from 1 seeds 190; J-STAGE 2; arXiv 0; OSTI 30; HAL 0; DOAJ 0; Zenodo 25; Figshare 1; DataCite 0. 377 unique records, 65 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-04_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-05. Kerosene rolling oil at roll-gap pressure: **still open**

- One lead: 'Measurements of the rheological properties of a kerosene metal-rolling lubricant' (1991, closed), found as a reference of AS-LS02 and AS-TAB96. It is most likely the journal form of the thesis data the repository already uses (E6).
- Recent open papers give limiting shear stress methods for gear and base oils, not for a 2 mm²/s oil.

Still missing: High-pressure viscosity above 100 MPa and a limiting shear stress for a kerosene oil with additives.

Use in the tool: None.

Results returned: OpenAlex keyword 76 (5 queries); Crossref 40; J-STAGE 9; OSTI 30; HAL 16; DOAJ 18; Zenodo 25; Figshare 6; DataCite 1. 216 unique records, 69 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-05_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-06. Oil film and the speed effect on gauge, measured: **still open**

- L2-EP152 (FT): states that in the saturated range the final gauge is set mainly by strip speed and less by mean tension, and gives one pair at 20 µm: 1000 N/mm at 320 m/min against 550 N/mm at 450 m/min. The backup rolls were changed between the two, so it is not a clean speed test.
- L2-SUN00 (AB): film thickness in foil rolling measured against speed and viscosity; no numbers seen.

Still missing: A curve of gauge against speed at constant load on a foil mill.

Use in the tool: None.

Results returned: OpenAlex keyword 81 (5 queries); Crossref 40; J-STAGE 3; OSTI 30; HAL 15; DOAJ 17. 174 unique records, 45 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-06_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-07. Minimum gauge and validity of foil roll-gap models: **still open**

- Open-access leads, located and not read: a 2014 study of the minimum foil thickness in asymmetric rolling with experiments (PLoS ONE, 10.1371/journal.pone.0106637; steel foil), a 2018 energy-method paper and a 2024 force-model paper for ultra-thin strip (ISIJ Int., open), a 2026 'minimal producible thickness' model (Metals, open). TF-XIA17 and its 2019 follow-up are closed.
- No author of a foil roll-gap model states a lowest gauge (Exa agent, same result as the repository).

Still missing: A verified printed form of Stone's formula was not sought again; a test of a foil model below 10 µm.

Use in the tool: None yet. The open papers are worth one reading session before the 8 µm floor is moved.

Results returned: OpenAlex keyword 135 (5 queries); Crossref 40; citations both ways from 2 seeds 102; J-STAGE 30; arXiv 0; OSTI 30; HAL 0; DOAJ 0. 303 unique records, 53 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-07_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-08. Roll kiss on an aluminium foil mill: **still open**

- The data bases return the known steel thin-strip family (edge contact models 2003 to 2018, mostly closed). Nothing measured on an aluminium foil mill.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 87 (5 queries); Crossref 40; citations both ways from 3 seeds 59; J-STAGE 30; OSTI 30; HAL 1; DOAJ 1. 225 unique records, 23 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-08_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-RG-09. Starvation, oil supply, friction at thread speed: **still open**

- Leads, not read: 'Film formation analysis with starvation in the inlet zone of cold rolling interface at high roll speeds' (Tribology Online 2009, free to read), 'Influence of plate-out oil film on lubrication characteristics in cold rolling' (ISIJ Int. 2012, open). Both are steel with emulsion.
- A 2001 paper on starvation in aluminium cold rolling is with an oil-in-water emulsion, not neat oil.

Still missing: Neat-oil starvation on aluminium; any friction at thread speed for foil.

Use in the tool: None.

Results returned: OpenAlex keyword 102 (4 queries); Crossref 40; OSTI 30; HAL 1; DOAJ 1. 165 unique records, 26 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-RG-09_all.csv`, column `how`; plan in `harness/gaps.py`.

### B. Material

#### G-MAT-01. Rate and temperature term of the flow stress of foil alloys: **narrowed**

- L2-TAN09 (FT; values read off Fig. 11a): tensile tests from 1e-2 to 1e3 /s on ten aluminium alloys. For 1100-H14 (flow stress about 140 MPa) and 3003-H24 (165 to 200 MPa) the relative rate gradient `C = ((sigma - sigma_s)/sigma_s) / ln(rate / 1e-2 /s)` is 0.004 to 0.008. For 1050-O it is 0.010 to 0.017. It falls as the quasi-static flow stress rises (a hyperbola in the paper's fit). Mg-bearing alloys (5052, 5056) are at or below zero.
- L2-WAN97 (FT, mirror): flow stress law fitted to cam-plastometer tests on foil stock, `sigma = sigma_0 (rate/10)^a1 (strain/0.3)^a2`: 1100: 96.4 MPa, a1 0.0309, a2 0.370; 1060: 84.5 MPa, 0.0173, 0.361; 3003: 149.4 MPa, -0.0160, 0.264; a fourth column (76.4 MPa, 0.0160, 0.399) is for the fourth alloy of the paper's list, 1199 (the table header is damaged in the copy). Test range and temper not stated.
- L2-HIG91 (AB and EX): 1050-O and 3003-O, 1e-3 to 4e3 /s: the flow stress rises with rate, 'rapidly' above 1e3 /s. Annealed material.
- L2-PAN18 (AB): 8011-H18 foil tested from 2e-4 to 40 /s; 'the stress level increases with the strain rate'; no number in the abstract. L2-KAN25 (AB): 1235 sheet on a tensile Hopkinson bar with a Johnson-Cook fit; constants not in the abstract; closed access.
- The repository's TM-LB1 (0.027 between 1e-5 and 1e-2 /s on 16 µm 1235-H18) is confirmed by its thesis version (L2-BON15, AB).

Still missing: Tests on H18 or H19 foil alloys between 1e3 and 1e4 /s, and any temperature term at those rates. The sources disagree by a factor of three to seven on the exponent: 0.004 to 0.008 (half-hard 1100, to 1e3 /s), 0.017 to 0.031 (plastometer fit), 0.027 (thin 1235-H18 foil, slow).

Use in the tool: Give `hardening.rate_temperature` two named published bounds instead of one value: from 1e-2 to 1e4 /s the factor on flow stress is about 1.06 to 1.11 with C = 0.004 to 0.008 and about 1.45 with m = 0.027 `[computed]`. Report both; keep it opt-in.

Results returned: OpenAlex keyword 215 (10 queries); Crossref 40; J-STAGE 30; arXiv 0; OSTI 16; HAL 10; DOAJ 11; Zenodo 50; Figshare 10; DataCite 2. 357 unique records, 45 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 632 unique, 64 passed the screen. Terms: `raw/G-MAT-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-MAT-02. Hardening curves of foil alloys to large strain: **narrowed**

- L2-FAN22 (FT): battery-foil alloys of the 1060 and 1100 type rolled to 13 µm. After an anneal at 1.5 mm (true strain 4.75): proof stress 169 to 211 MPa, tensile strength 193 to 238 MPa, ten compositions in a table. For 1060 with 0.04 % Cu annealed at 0.5, 1.5 and 4.0 mm (strain 3.65, 4.75, 5.73 `[computed]`): proof stress 172, 183, 196 MPa and tensile strength 186, 215, 223 MPa. Late slope about 11.5 MPa per unit strain on proof stress `[derived]`. Without copper the hardening rate of 1060 drops above strain 2.5; with 0.04 to 0.08 % Cu it does not.
- L2-HAR21 (FT, pages 1 to 3): hardness against reduction to 95 % for A1050 and an Al-Fe alloy (0.69 mol % Fe): both harden to 60 %; A1050 peaks at 80 % and settles near 43 HV; the Al-Fe alloy peaks at 60 %, falls a little at 80 % and clearly at 90 % and above. A 1977 Japanese paper (L2-TSU77, AB) shows the same for Al-Fe with dispersed particles. This agrees with the repository's alloy-group statement (TM-LB2).
- PK-S3 (FT here): twin-roll-cast 8079 from 8 mm to 6.35 µm: no change of tensile or proof stress between effective strain 1.5 and 4.2; hardness 29 to 42 HV after the anneal, then flat. Values are in figures.

Still missing: Tables for 8011, 8079, 8021 and 1235 as strength against strain; the figures of L2-HAR21 and PK-S3 would have to be digitised.

Use in the tool: A first parameter set for one alloy group: 1xxx battery foil with a little copper, positive late slope about 10 to 18 MPa per unit strain between strain 3.6 and 5.7, level 170 to 240 MPa at 13 µm. It can replace the synthetic demo parameters of the battery-foil demo and feed the Voce late slope with a source.

Results returned: OpenAlex keyword 131 (9 queries); Crossref 40; J-STAGE 31; OSTI 15; HAL 15; DOAJ 15; Zenodo 50; Figshare 0; DataCite 0. 269 unique records, 38 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-02_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-MAT-03. Flow-stress laws for the strip alloys: **narrowed**

- L2-WED21 (FT text, tables in part): 3104-H19 can stock followed through can forming to an effective strain of 2. Proof stress 294 MPa at strain 0.38, 290 at 0.94, 301 at 1.14, 321 at 1.48, 346 MPa after the third ironing step (tensile strength 328 to 374 MPa). Model form `sigma = A eps^m1 exp(m2 eps) (1+eps)^m3 exp(m4 eps)`; room temperature, 0.005 /s; no rate term ('lack of sensitivity to strain rate'). The fitted coefficients are in a table not extracted here.

Still missing: 3003, 3105, 5052, 5182 and the 4xxx liners; coefficients of L2-WED21.

Use in the tool: One more encoded reference curve for the can-body product, if strip products are built on.

Results returned: OpenAlex keyword 125 (5 queries); Crossref 40; J-STAGE 30; OSTI 19; HAL 0; DOAJ 1. 204 unique records, 14 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-03_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-MAT-04. Softening of a hard coil: **narrowed**

- L2-FAN22 (FT): softening at room temperature after very large strain. 1060 with 0.04 % Cu at strain 5.7: proof stress 196, 189, 186 MPa after 0, 2, 4 days; tensile strength 223, 219, 217 MPa. Twin-roll-cast 1100 with 0.26 % Si at strain 5.5: proof stress 218, 216, 215, 213, 211 MPa after 0, 2, 4, 8, 16 days; elongation 4.0 to 3.3 %. The rate falls with time.
- PQF-HEE10 (AB, now with abstract text): static recovery of 8079 between cold rolling passes was measured for several temperatures and built into a flow-stress model; the softening is made up again in the next pass. Closed access.

Still missing: Curves between 60 and 200 °C for hours to days; the figures behind the 90 °C battery-foil statement.

Use in the tool: The recipe's softening rule can add one sourced statement: a hard 1xxx foil loses 3 to 5 % of proof stress in 4 to 16 days at room temperature. It gives the size of the effect a strength test date can hide.

Results returned: OpenAlex keyword 125 (5 queries); Crossref 40; J-STAGE 14; OSTI 30; HAL 6; DOAJ 15. 216 unique records, 18 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-04_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-MAT-05. Toughness and breaks of hard thin foil: **still open**

- Leads: two theses on the fracture of packaging foil and laminates (Blekinge, 2004 and 2012, open; annealed foil, as the repository's WE-KAO). PK-S16 has a figure of break rate against speed for 13 µm doubled foil, already known.

Still missing: Toughness of H18 foil; break rate against tension or gauge.

Use in the tool: None.

Results returned: OpenAlex keyword 77 (5 queries); Crossref 40; citations both ways from 1 seeds 74; J-STAGE 30; OSTI 30; HAL 3; DOAJ 2; Zenodo 25; Figshare 1; DataCite 0. 279 unique records, 6 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MAT-05_all.csv`, column `how`; plan in `harness/gaps.py`.

### C. Thermal and coolant

#### G-TH-01. Spray heat-transfer coefficient for kerosene on a work roll: **narrowed**

- Still no published absolute coefficient for kerosene on a roll. TR-COL89 lists an internal mill-builder report of 1985 on 'heat transfer measurements of kerosene sprays' (seen as a reference, through Exa). So the measurement exists and is not public.
- SN4 (the nozzle maker's rotating-roll study; its result table read through the Exa search, EX): water, flat-jet nozzles on a heated rotating roll, two rows, 100 mm: 8.7, 10.3, 11.1 kW/m²K at 3, 5, 7 bar (mean over the wetted length of 900 mm of the unrolled surface); one row 6.0, three rows 14.0 kW/m²K; 2.5 m/s instead of 1.0 m/s +5 %.
- L2-YAM60 (not read by me; Exa agent digest): jets of mineral oils, rape oil, petroleum and water on a plate: stagnation coefficient proportional to Re^0.45; water at least four times the oils at equal flow.
- L2-LEL99 (AB): free oil jet, Prandtl number 48 to 445, Reynolds number 109 to 8592, more than 700 points, Nusselt correlations with a property-ratio term; constant-property correlations under-predict by more than 100 % at large wall-to-oil temperature difference. Kerosene (Prandtl about 20 to 30) is below its range.
- L2-DAV96 (lead, closed): the method paper of a 500 mm rotating-roll rig with 42 kW heating; a later trade article from the same group says a 4 % emulsion is 'still very effective compared with mineral oils'.

Still missing: The absolute value for kerosene, its flow exponent and its basis. An estimate can now be bracketed from two sides only.

Use in the tool: A plausibility band for the entered coefficient, stated as derived: water flat jets 6 to 14 kW/m²K on the wetted patch, oils a third to a sixth of water (SN16) or under a quarter (L2-YAM60), so 1 to 4.7 kW/m²K on the same basis `[derived]`. The simulated 2.5 to 4.3 lies inside. It does not replace calibration on the mill.

Results returned: OpenAlex keyword 132 (10 queries); Crossref 40; citations both ways from 2 seeds 7; J-STAGE 49; arXiv 0; OSTI 30; HAL 15; DOAJ 16; Zenodo 50; Figshare 28; DataCite 1. 341 unique records, 127 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 473 unique, 136 passed the screen. Terms: `raw/G-TH-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-TH-02. Thermal crown build-up, measured: **still open**

- L2-HAO11 (AB): a finite-difference thermal crown model of a single-stand foil mill, 'computed and measured surface temperature ... good consistence', crown against time. Closed; no number in the abstract.
- Two Chinese master's theses (abstracts through Exa): roll temperature field of a 400 x 1850 aluminium cold mill (2003) and of a 1600 four-high aluminium cold mill (2017), both 'consistent with the measurement'. No numbers in the abstracts.
- TM-LA9 again as abstract only. No open thermal crown record.

Still missing: Unchanged: a crown-against-time curve and time constants.

Use in the tool: None.

Results returned: OpenAlex keyword 100 (9 queries); Crossref 40; citations both ways from 1 seeds 1; J-STAGE 25; arXiv 0; OSTI 30; HAL 1; DOAJ 5; Zenodo 50; Figshare 26; DataCite 30. 274 unique records, 18 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 289 unique, 13 passed the screen. Terms: `raw/G-TH-02_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-TH-03. Heat partition and interface conductance: **narrowed**

- L2-YIN03 (FT, mirror; the paper the repository held as an abstract): conditions of the only measured foil-mill partition are now known. 1350 foil mill, 3A21, 1010 mm, 85 to 45 µm, 5.0 to 6.4 m/s, 1280 to 1300 kN, coolant 38 °C in and 42 °C out, room temperature as strip entry temperature. Strip share 0.111, 0.137, 0.136, 0.174, 0.288, 0.332; roll share 0.668 to 0.889. Method: the strip share is the heat carried out by the strip (from its exit surface temperature), the roll share is the heat carried off by the coolant. The authors say the coolant also takes heat from the strip and that this part cannot be separated.
- L2-STA23 (not read by me; Exa agent digest): 1050 on a four-high mill, 0.5 to 4 m/s: strip temperature rises by 38 K and the roll surface by 10.5 K from the lowest to the highest speed.

Still missing: A value at sheet gauge; an interface conductance. The 0.11 to 0.33 is a net balance after cooling, so it is a lower bound on the share the strip receives in the roll gap `[derived]`.

Use in the tool: Correct the wording in the register (L-HEAT-02 says 'abstract only') and encode the six pairs as a reference record for `bite_tribology.heat_partition` with the pass data.

Results returned: OpenAlex keyword 76 (5 queries); Crossref 40; J-STAGE 30; OSTI 30; HAL 15; DOAJ 15. 192 unique records, 59 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-03_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-TH-04. Footprint profile of a flat-fan nozzle with oil: **still open**

- Leads: oil-spray tests with commercial flat-fan nozzles for electric motor cooling (2024, one open: 10.1016/j.ijthermalsci.2024.109244), with spray angle, coverage and coefficient for a viscous oil; impact pressure distribution of flat-fan nozzles (water, 2016, open). Not read in full.

Still missing: A measured cross-fan profile with numbers for a thin oil.

Use in the tool: None.

Results returned: OpenAlex keyword 104 (4 queries); Crossref 40; arXiv 2; OSTI 30; HAL 11; DOAJ 30; Zenodo 25; Figshare 6; DataCite 6. 206 unique records, 78 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-04_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-TH-05. Roll and strip temperatures on a foil mill; blocked-nozzle band: **narrowed**

- L2-YIN03 (FT, mirror): exit strip surface temperature at five points across 1010 mm, by infra-red, for three nozzle states, two coils each. All zone nozzles open or evenly set: 85 to 87, 82 to 83, 69 to 70 and 65 to 67 °C, flat within 2 K across the width. With the zone nozzles closed over one part of the width (state III) the strip there is 69 to 71 °C against 61 to 62 °C beside it: 7 to 10 K. Which rows are open in which state is in a table that is damaged in the copy.

Still missing: Roll surface temperature; the flatness or gauge that went with the 7 to 10 K; the nozzle table.

Use in the tool: A reference record for the width model: a closed cooling zone gives 7 to 10 K at the strip exit at 85 to 45 µm and 5 to 6 m/s. It can be compared with `width.local_state` on a matching case.

Results returned: OpenAlex keyword 50 (4 queries); Crossref 40; J-STAGE 18; OSTI 30; HAL 13; DOAJ 15; Zenodo 25; Figshare 24; DataCite 0. 213 unique records, 52 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-05_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-TH-06. Cooling of a foil coil: **still open**

- Only steel coils in bell furnaces (radial effective conductivity models, 2002) and a magnesium coil model (2018, open).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 51 (4 queries); Crossref 40; OSTI 15; HAL 15; DOAJ 16. 133 unique records, 9 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-TH-06_all.csv`, column `how`; plan in `harness/gaps.py`.

### D. Shape, stack and winding

#### G-SH-01. Stack law of wound aluminium foil: **closed**

- L2-OND20 (FT, with figures read): compression of stacks of 13 µm 8079 foil cut from wound coils, with oil and air between the laps. Effective radial modulus against pressure, loading, 5.7 mm stack: about 70 MPa at 0.4 MPa, 110 at 1, 190 at 2, 260 at 3, 320 MPa at 3.8 MPa, nearly a straight line `E_r = 35 + 75 P` (MPa) `[fit by eye to Fig. 7]`. A 54 mm stack with an extensometer follows the same line to 4 MPa and reaches about 400 MPa at 5.5 and 500 MPa at 7 MPa. Unloading is 4 to 6 times stiffer (about 400 MPa at 1 MPa, 1000 at 2, 1700 at 2.9 MPa). Thin stacks are stiffer: 1.5 mm gives about 150 to 440 MPa between 0.5 and 4 MPa, 0.9 mm reaches 1000 MPa at 2.5 MPa. Gaps of about one foil thickness between laps are seen. Bulk values printed: modulus 52.8 GPa (as printed), Poisson ratio 0.34, proof stress 160 MPa.
- Its references name the aluminium winding work to follow: a 2008 Light Metals paper 'Optimizing the winding of aluminum strip' and a 2005 Aachen thesis on the simulation of winding aluminium strip. Neither is in OpenAlex; not read.

Still missing: Friction between oily laps; other gauges and oils; measured ridge build-up. The authors say thinner foil is softer and give no law for it.

Use in the tool: A sourced default for the winding model's stack law for foil near 13 µm: slope about 75 (dimensionless) with an offset of about 35 MPa on loading, and the 4 to 6 times stiffer unloading as the second bound. L-COIL-09 can be reworded from 'no value' to 'one measured law, one gauge'.

Results returned: OpenAlex keyword 101 (7 queries); Crossref 40; citations both ways from 1 seeds 61; J-STAGE 2; arXiv 0; OSTI 30; HAL 0; DOAJ 0; Zenodo 50; Figshare 29; DataCite 42. 329 unique records, 61 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 407 unique, 20 passed the screen. Terms: `raw/G-SH-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SH-02. Transfer of a narrow roll stripe at foil gauge: **still open**

- The only quantitative paper remains RG34 (2022), re-found by search. A 2020 paper on a work roll contour against a flatness defect of electronic foil (repository copy, not read) and RG5 are the foil leads.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 75 (5 queries); Crossref 40; citations both ways from 2 seeds 162; J-STAGE 30; OSTI 30; HAL 3; DOAJ 0. 323 unique records, 118 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-02_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SH-03. Validated shape model and bender influence for a foil mill: **still open**

- 'Mathematical models and flatness control of an aluminum foil rolling mill' (SICE 2003) is in OpenAlex without abstract, closed. A 2013 conference paper on flatness control of a foil mill (AB) gives no validation data.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 81 (5 queries); Crossref 40; citations both ways from 1 seeds 22; J-STAGE 30; OSTI 30; HAL 0; DOAJ 0. 184 unique records, 10 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-03_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SH-04. Air film and nip in foil winding: **still open**

- Open leads from one web-handling archive: 'Entrained air films in center wound rolls, with and without the nip' (1997), 'Air entrainment during film winding with layon rolls' (1995), 'A computational analysis of air entrainment with a nip roller' (2002), and a 2008 model with a grooved nip roll. All for plastic film. Abstracts only.

Still missing: A test on oily aluminium foil; a traction coefficient.

Use in the tool: The 1997 and 2002 papers likely hold the nip film formula the gap study says is missing from the reports. Worth reading before G10 is taken further.

Results returned: OpenAlex keyword 54 (3 queries); Crossref 40; J-STAGE 21; OSTI 30; HAL 0; DOAJ 4. 129 unique records, 32 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-04_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SH-05. Tension lines in battery foil: **still open**

- Nothing beyond the repository's TR-ZUO24 and the web-handling wrinkle papers.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 52 (3 queries); Crossref 40; J-STAGE 21; OSTI 30; HAL 0; DOAJ 1. 141 unique records, 12 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-05_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SH-06. Roll grinding: cambers, marks and wear in numbers: **still open**

- Nothing with numbers for foil rolls. 'Analysis of surface roughness of cold-rolled aluminium foil' (Wear 2000, closed) and a thesis on the grindability of roll steels for aluminium mills (HAL, 2014) are leads.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 87 (7 queries); Crossref 40; J-STAGE 30; OSTI 30; HAL 0; DOAJ 1; Zenodo 50; Figshare 24; DataCite 0. 257 unique records, 64 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SH-06_all.csv`, column `how`; plan in `harness/gaps.py`.

### E. Transitions and dynamics

#### G-DY-01. Chatter on an aluminium foil or cold mill: **still open**

- For foil: one abstract only (L2-XIA03, 2003, 'third type vibration', no number).
- For aluminium strip the repository already holds the field test on a 1850 mm four-high mill and the tandem-mill case study. New at abstract level: a 1986 study of a 1600 mm high-speed aluminium strip mill (600 Hz vertical resonance printed on the strip, excited by harmonics of the 50 Hz supply; L2-ZHO86, AB through Exa) and a 2014 paper on main-drive vibration of a six-high aluminium mill (AB).

Still missing: Frequency, speed and gauge of a chatter event on a foil mill; open vibration data from an aluminium mill.

Use in the tool: None.

Results returned: OpenAlex keyword 81 (9 queries); Crossref 40; citations both ways from 1 seeds 113; J-STAGE 36; arXiv 0; OSTI 19; HAL 0; DOAJ 0; Zenodo 50; Figshare 2; DataCite 2. 275 unique records, 102 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 305 unique, 5 passed the screen. Terms: `raw/G-DY-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-DY-02. Gauge, tension and force through a ramp: **still open**

- L2-NEU14 (AB): a gauge control system for a foil mill with Smith predictor, variable gain, tension adaptation and 'variable acceleration control in rolling speed AGC'. No record, no number. BF-S52 is the repository's own source.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 82 (5 queries); Crossref 40; J-STAGE 30; OSTI 15; HAL 0; DOAJ 1; Zenodo 25; Figshare 4; DataCite 0. 190 unique records, 17 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-DY-02_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-DY-03. Threading and tail-out mechanics: **still open**

- Two leads the repository does not have: 'Experimental study on the mechanism of pinching in cold-rolling processes' (Cometa and co-authors, steel research int. 2022, open, 10.1002/srin.202100812) and a 2019 conference paper on pinching of thin steel sheet. Steel; not read.

Still missing: A model for foil; plant practice.

Use in the tool: Read the 2022 paper before TR-TAIL is called not buildable.

Results returned: OpenAlex keyword 67 (4 queries); Crossref 40; J-STAGE 18; OSTI 30; HAL 0; DOAJ 0. 148 unique records, 16 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-DY-03_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-DY-04. Oil-film bearing compensation: **still open**

- One closed Chinese paper on oil film compensation in the gauge control of a tandem cold mill (2011).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 25 (3 queries); Crossref 40; J-STAGE 6; OSTI 15; HAL 15; DOAJ 15. 116 unique records, 6 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-DY-04_all.csv`, column `how`; plan in `harness/gaps.py`.

### F. Surface, pinholes and pack rolling

#### G-SF-01. Pinholes against gauge, particles and settings: **narrowed**

- TM-LB15 read further (Exa agent digest of the open full text; the repository holds it as EX): pinhole area against cumulative reduction for four engineered holes (grows to about 50 %, heals near 83 %); onset above 38 %; Al-Fe particles of 2 to 3 µm do not perforate; particles of 55 to 83 µm do; plant pinhole density 70, then under 18, then under 1 per 10 000 m² as melt and oil filtration were upgraded; filter cloth from 20 to 10 µm nominal pore. `[agent digest; the density figures are not checked against the paper by me]`
- PK-S3 (FT here): 6.35 µm 8079 foil: on average 10 pinholes per dm², hole diameter about 1 µm, counted by the EN 546-4 method.
- A 1991 Japanese producer paper on the mechanism (WE-MAT91) and a 2012 Chinese paper on measures for doubled foil are in OpenAlex without abstract or with a general abstract.

Still missing: A count against gauge for one stock. Still not found in any data base.

Use in the tool: The pinhole rule can carry a particle-size screen with a source: particles of some tens of micrometres perforate at 15 to 40 µm, particles of 2 to 3 µm do not.

Results returned: OpenAlex keyword 97 (8 queries); Crossref 40; citations both ways from 1 seeds 24; J-STAGE 47; arXiv 0; OSTI 0; HAL 0; DOAJ 0; Zenodo 25; Figshare 1; DataCite 0. 207 unique records, 20 passed the keyword screen and their titles were read (the top 120 by score where there were more). Second round (OpenAlex and Crossref, targeted): 238 unique, 6 passed the screen. Terms: `raw/G-SF-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SF-02. Matt-side roughness in pack rolling: **still open**

- The matt-surface model family (2004 to 2006, 2014; closed) says roughness follows the ratio of grain size to gauge and is little affected by roll friction and roll diameter (abstracts). A German thesis on the roughening of pure aluminium in rolling and tension (Aachen 2004, open) is a lead, not read. TF-EP136's roughness table is already in the repository.

Still missing: A relation with numbers and range.

Use in the tool: None.

Results returned: OpenAlex keyword 70 (5 queries); Crossref 40; J-STAGE 15; OSTI 30; HAL 0; DOAJ 0. 132 unique records, 18 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SF-02_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SF-03. Roughness transfer and surface generation: **still open**

- Transfer models exist for steel skin-pass rolling (2015, 2020, 2021; some open). For aluminium: 'Multi-scale roughness transfer in cold metal rolling' (1999, closed) and the foil roughness paper of 2000 (closed).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 105 (8 queries); Crossref 80; J-STAGE 60; OSTI 30; HAL 4; DOAJ 5. 252 unique records, 36 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SF-03_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SF-04. Roll coating, pick-up, fines: **still open**

- 'Roll bite conditions controlling formation of wear debris during cold rolling of aluminum' (1994, closed) and 'Transfer layer and friction in cold metal strip rolling processes' (2000; record on HAL) are leads.

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 78 (5 queries); Crossref 40; J-STAGE 30; OSTI 30; HAL 0; DOAJ 0. 170 unique records, 27 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SF-04_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-SF-05. Oil removal in annealing; separating and slitting: **still open**

- One conference abstract on wettability after high-temperature annealing (2024).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 75 (5 queries); Crossref 40; J-STAGE 4; OSTI 15; HAL 0; DOAJ 1. 132 unique records, 6 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-SF-05_all.csv`, column `how`; plan in `harness/gaps.py`.

### G. Measurement and control

#### G-MC-01. Zone influence and valve timing: **still open**

- Only TM-LA10 and recent vendor conference papers on selective cooling (closed).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 50 (4 queries); Crossref 40; citations both ways from 1 seeds 1; J-STAGE 25; OSTI 30; HAL 0; DOAJ 0. 142 unique records, 7 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MC-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-MC-02. Foil pass schedule with forces; set-up models: **narrowed**

- L2-WAN97 (FT, mirror): the structure of a set-up force model for a foil mill, fitted to 90 measured passes: `P = B l' K Q N`, with the flattened arc from Hitchcock's formula (constant 2.11e-5 mm²/N), `K = 1.15 sigma` with the rate law of G-MAT-01, a tension factor `N = 1 - (lambda sigma_back + (1 - lambda) sigma_front)/K` with lambda 0.5 to 0.7, and a regression `Q = 0.539 + 9.603 mu eps sqrt(R'/h) - 0.897 eps` (printed once as 8.603). Friction is the quantity the mill adapts from pass to pass. Stated rule: front and back tension 25 to 35 % of the flow stress. Stated error under 5 % on its three printed passes (0.40 to 0.11 mm).
- No published schedule for battery foil with forces was found.

Still missing: A schedule at foil gauge with force, tensions and power per pass.

Use in the tool: A small benchmark: run the three printed passes of L2-WAN97 through the sheet model with its flow law, with the roll radius as the one unknown.

Results returned: OpenAlex keyword 75 (6 queries); Crossref 40; J-STAGE 36; arXiv 1; OSTI 15; HAL 0; DOAJ 0; Zenodo 25; Figshare 14; DataCite 2. 198 unique records, 24 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MC-02_all.csv`, column `how`; plan in `harness/gaps.py`.

### H. Open data sets and codes

#### G-OD-01. Open coil log of an aluminium cold or foil mill: **still open**

- No new aluminium set. OD-D1 stays the only one (one CSV of 1.36 GB, CC BY 4.0). Every other record returned by Zenodo, Figshare, DataCite and Mendeley Data is already in the repository (OD-D2, TCM, the synthetic tandem set, RAL_TCM, PRESAGE, the six-high reversing set) or is not a mill log.
- RAL_TCM: the DataCite record carries no size and no file list; licence CC BY 4.0; its landing page was not opened. Content still unknown.
- One new small set: L2-ROUGH, experimental runs of roughness control in cold rolling of steel with forces, tensions and roughness (a code-hosting repository, BSD-3; found by Exa, not by the data bases).

Still missing: An aluminium foil or cold mill record through a ramp.

Use in the tool: None. The replay work needs a plant log.

Results returned: OpenAlex keyword 77 (3 queries); Crossref 40; arXiv 4; OSTI 30; HAL 2; DOAJ 7; Zenodo 352; Figshare 277; DataCite 187. 744 unique records, 144 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-OD-01_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-OD-02. Open shapemeter, roll temperature, vibration and image data: **still open**

- Nothing new with flatness channels or roll temperatures. Vibration: the bearing set of a steel bar mill and the 20-high chatter set, both known. Images: one more aluminium surface-defect set on Figshare (10.6084/m9.figshare.27922929, 1.39 GB, CC BY 4.0; profiles, not strip).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 86 (3 queries); Crossref 40; arXiv 1; OSTI 15; HAL 1; DOAJ 1; Zenodo 200; Figshare 153; DataCite 105. 540 unique records, 140 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-OD-02_all.csv`, column `how`; plan in `harness/gaps.py`.

#### G-OD-03. Open-source rolling codes; open alloy property data: **still open**

- Codes: only the groove-rolling framework the repository already lists. Property data: no open flow-curve data base for 1xxx or 8xxx. Open sets exist for 6061 (154 curves at six temperatures, Mendeley Data), 6082 flow curves and one 6061 hot-torsion set (Zenodo), and the 9 µm 8079 foil tensile set the repository lists (M1).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 53 (2 queries); Crossref 0; OSTI 15; HAL 4; DOAJ 14; Zenodo 225; Figshare 124; DataCite 91. 502 unique records, 194 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-OD-03_all.csv`, column `how`; plan in `harness/gaps.py`.


## Exa against the data bases

Same ten gaps, same questions.

| | Data-base harness | Exa (agent, search, fetch) |
|---|---|---|
| Calls | about 420 requests for these ten gaps (about 1 100 for all 40 by the plan; 1 190 cached responses with probes, look-ups and downloads) | 6 agent runs, 8 searches, 1 fetch |
| Time and cost | 8 minutes of machine time for all 40 gaps; no fee; my reading of about 4 000 title lines was the real cost | each call back within minutes; reported cost 0.30 USD for the six agent runs |
| Results returned | 3 739 unique records in round one and 2 438 in round two for the ten gaps | about 80 sources in the agent lists, 55 search results |
| Share on the subject | 20 % pass a keyword screen; about one screened title in ten was worth opening | agent lists about 90 %; searches 47 of 55 (85 %) |
| Share already in the repository | high among the records worth opening: about two in three | about half of every agent list |
| Readable full text | open-access link for 69 % of screened OpenAlex records; of 14 downloads tried 9 gave a readable text | the agent reports full text seen for about half its items; the page fetch returned both Chinese papers through mirror copies |
| Found and the other did not | the complete citation family around a seed (for example the 124 records citing the six friction seed papers), abstracts of closed papers, exact licences and file sizes of data sets, L2-OND20 (not asked of Exa), L2-WED21, L2-HAR21, L2-HAO11, the pinching experiments | L2-WAN97 and L2-YIN03 in full (not in OpenAlex), L2-EP152 and the patent trial tables, L2-FAN22 and L2-TAN09 (both were inside the data-base results or indexes and were not picked from titles), the result table of SN4, the reference to the unpublished kerosene report, thesis abstracts from a Chinese thesis index, a data set on a code host |
| Weak points | no patents, no Chinese journals, no table contents; keyword search in other languages nearly empty; the screen needs a reader | no completeness (it returns a good list, not all there is); it repeats what is already known; one agent answered in German and one in Japanese; numbers in an agent digest still have to be checked in the source |

**Which to use for what.**

- "Is there anything at all on X, and who cites the key paper?": the data bases. A negative from
  OpenAlex plus Crossref plus citation following is worth more than a negative from a web search.
- "Give me the numbers in a paper, a patent table, a Chinese or Japanese source, or a list of
  data sets with their columns": Exa. Its search extracts surface table contents that no index
  holds, and the agent builds a usable list for a few cents.
- Best order next time: the Exa agent first for the list, then the data bases to follow
  citations from what it found and to prove the negative, then Exa's page fetch for the sources
  the harness cannot reach.

## Build items the findings make possible

Ranked by value per unit of work. Size: small is a day or two, medium about a week.

| Rank | Item | Size | Belongs to | Rests on |
|---|---|---|---|---|
| 1 | A sourced default stack law for foil in the winding model (loading line and the stiffer unloading bound), and a reworded `L-COIL-09` | small | roll and coolant plan (winding); small items | L2-OND20 |
| 2 | Battery-foil hardening parameters from a printed table in place of the synthetic demo values; the late slope with its sign; a storage-softening statement in the recipe check | small | improve this set-up | L2-FAN22 |
| 3 | Two published bounds for the rate term in `hardening.rate_temperature`, reported side by side | small | replay and calibration; small items | L2-TAN09, L2-WAN97, TM-LB1 |
| 4 | Reference records: heat partition with pass data and the strip temperatures across the width with a closed zone; two force-per-width records with gauge, one with roll diameter | small | small items | L2-YIN03, L2-EP152 |
| 5 | A benchmark of a published foil-mill set-up force model on its three printed passes, with the roll radius as the unknown | medium | replay and calibration | L2-WAN97 |
| 6 | A plausibility band for the entered spray coefficient, marked as derived, beside the present comparison | small | roll and coolant plan | SN4, SN16, L2-YAM60 (to be read first) |
| 7 | A particle-size statement in the pinhole rule; the 6.35 µm count as a reference value | small | gauges below 8 µm | TM-LB15, PK-S3 |
| 8 | Reading tasks before building: the nip air-film papers (for G10), the pinching experiments (for TR-TAIL), the open minimum-thickness papers (before the 8 µm floor is moved) | medium | roll and coolant plan; gauges below 8 µm | leads in G-SH-04, G-DY-03, G-RG-07 |

Nothing found makes a large item possible. Replay and calibration still need a coil log from a
mill.

## Data sets worth downloading

Nothing was downloaded except papers (each under 4 MB).

| Data set | What | Licence | Size | Worth it |
|---|---|---|---|---|
| Zenodo 2646505 (the repository's M1) | 51 tensile tests on 9 µm 8079 foil, ten directions | "other-open" | 2.0 MB | yes: anisotropy and flow curve of a thin foil |
| Zenodo 11469702 | synthetic five-stand tandem mill, one row per coil, 66 columns (gauges, width, strength, roll diameters, reductions, tensions, speeds, forces, torques, gaps, powers) | CC BY 4.0 | 6 files of 10.3 MB, 61.9 MB together | one file, as a format test for the log reader; it is simulated |
| Zenodo 10685675 (OD-D1) | aluminium cold mill, control trajectories | CC BY 4.0 | 1.36 GB | above the 50 MB limit; listed only. Still the only aluminium set |
| Zenodo 8085933 (OD-D2) | cold mill, window means at steady state, Python pickle | CC BY 4.0 | 149.5 MB | above the limit; listed only; open only in an isolated interpreter |
| IEEE DataPort 10.21227/6gd8-2s52 (TR-RAL) | steel tandem cold mill, level-2 and fast logger data | CC BY 4.0 as registered | not stated in the record | content still unknown |
| L2-ROUGH | 17 runs of roughness control in cold rolling of steel | BSD-3 | not stated | only if roughness transfer is built |
| Zenodo 17493399 | bearing vibration of a steel bar mill | CC0 | 3 files, about 30 MB | no |
| Figshare 10.6084/m9.figshare.27922929 | aluminium surface defect images (profiles) | CC BY 4.0 | 1.39 GB | no; above the limit |

## Where this reading contradicts or qualifies the repository's documents

Nothing was edited.

| Where | What it says | What was found |
|---|---|---|
| [limitations.md](../../limitations.md) `L-COIL-09`; [gap-shape-stack-winding.md](gap-shape-stack-winding.md) 7; [gap-open-data-codes.md](gap-open-data-codes.md) 8 | no measured stack compressibility for aluminium foil | one measured law for 13 µm 8079 foil [L2-OND20 FT] |
| `L-HEAT-02`; [gap-thermal-material-dynamics.md](gap-thermal-material-dynamics.md) 7; [process-temperatures.md](process-temperatures.md) 7 | the foil-mill partition 0.11 to 0.33 is known from an abstract; gauge, speed and method not known; no quantified blocked-nozzle case on foil | full text read: 85 to 45 µm, 5.0 to 6.4 m/s, net balance with the coolant counted to the roll; a closed zone gives 7 to 10 K at the strip exit [L2-YIN03 FT]. The flatness that went with it is not given |
| `L-MAT-01`; gap study row B1 | the rate sensitivity "was measured five decades below rolling rates" | true of TM-LB1. Two more sources exist: tests to 1e3 /s on 1100-H14 with a much smaller sensitivity [L2-TAN09 FT] and a plastometer law for foil stock [L2-WAN97 FT]. The sources disagree; show all three |
| `L-MAT-04`; gap study row B2; [phase4-literature.md](phase4-literature.md) Part 8 item 12; [product-requirements-foil.md](product-requirements-foil.md) Part 4 item 13 | no hardening curve of foil alloys to large strain; demo parameters synthetic | three points to strain 5.7 for 1060 with copper, and ten compositions at strain 4.75 [L2-FAN22 FT]. Still nothing tabulated for 8011, 8079, 8021, 1235 |
| [spray-nozzles.md](spray-nozzles.md) 5 | no measured coefficient for kerosene on a rotating roll in absolute numbers | still true of what is published. A reference list shows that a mill builder measured kerosene sprays in 1985 [TR-COL89 reference list, EX through Exa] |
| `L-BITE-14` | credibility range 0.9 to 2.3 kN/mm for passes below 20 µm | not contradicted, but the range depends on the roll: 0.55 to 1.0 kN/mm of barrel at 20 µm on 165 mm rolls [L2-EP152 FT], 1.27 to 1.29 kN/mm at 45 µm exit [L2-YIN03 FT, computed] |
| [aluminium-friction-speed-data.md](aluminium-friction-speed-data.md) 2, row AS-MAT90: foil forward slip "generally 10 to 15 %" | | if the two speeds of L2-YIN03 are roll and strip exit speed, the slip at 85 to 45 µm is 6.0 to 6.9 % `[derived; the source labels them entry and exit speed, which mass flow rules out]`. Both shown; not settled |
| gap study row TR-TAIL: "no pinching model for cold strip or foil was found" | | an open experimental study of pinching in cold rolling of steel exists (2022) and a 2019 conference paper; not read. "Not found" should read "not found for foil" |
| gap study row G10: no nip film formula in the reports | | three open web-handling papers on entrained air with a nip roller are in OpenAlex (1995, 1997, 2002); not read |

## Not found, and where it was looked for

For each still-open gap the block above gives the data bases, counts and the file with the terms.
In short, searched without result in OpenAlex, Crossref, J-STAGE, arXiv, OSTI, HAL, DOAJ, and for
data in Zenodo, Figshare and DataCite, in English, German, Chinese, Japanese and Russian terms,
and for the ten highest-ranked gaps also through Exa:

- a friction law or table against speed for aluminium in a kerosene-type oil (G-RG-01);
- an open time series of an aluminium cold or foil mill with ramps (G-OD-01), and any open
  flatness, roll temperature or aluminium-mill vibration data (G-OD-02);
- a foil pass ending below 13 µm with force, width and roll diameter (G-RG-02);
- a roll-gap model of a doubled pass (G-RG-04);
- a measured thermal crown against time on an aluminium cold or foil mill (G-TH-02);
- a pinhole count against gauge for one stock (G-SF-01);
- a chatter event on a foil mill with frequency, speed and gauge (G-DY-01);
- flow stress of H18 or H19 foil alloys between 1e3 and 1e4 /s (G-MAT-01).

Not verified:

- L2-YAM60, L2-STA23, L2-SUN00 and L2-ROUGH are known to me only through the Exa agent's digest.
  Their numbers are quoted as such and must be read in the source before use.
- The plant pinhole densities quoted for TM-LB15 are from the agent's digest of the open full
  text, not from my reading.
- L2-WAN97 and L2-YIN03 were read in text mirrors of the journal PDFs, with damaged table
  headers. The force column of L2-YIN03 stands under a header that reads MN; kN is meant
  `[derived: 1300 MN is not a mill force]`. The alloy of the fourth column of the flow-law table
  of L2-WAN97 is inferred from the paper's list of four alloys.
- Values of L2-OND20 and L2-TAN09 were read off figures by eye.
- The coefficient tables of L2-WED21 were not extracted.
- Open-access leads named as "not read" were judged from title and abstract only.

## Sources

### New sources (`L2-`)

| id | Citation | DOI or record | Where read | Level |
|---|---|---|---|---|
| L2-OND20 | Ondráček J., Materna A., Karlík M., Kovářík O., Čech J., Cieslar M. (2020) 'Measurements of effective elastic modulus in wound rolls of thin aluminum foil', METAL 2020 conference, Brno | 10.37904/metal.2020.3583; OpenAlex W3105355519 | conference site, open PDF | FT (6 pages, figures read) |
| L2-FAN22 | Fang X., Ren J., Chen D., Cao C., He Y., Liu J. (2022) 'Effect of alloying elements and processing parameters on microstructure and properties of 1XXX aluminium alloys', Rare Metal Materials and Engineering 51(5):1565-1571 | journal article id 20210204 (no DOI seen) | journal site, open PDF | FT (tables 1 to 5 and discussion) |
| L2-TAN09 | Tanimura S., Hayashi H., Yamamoto T., Mimura K. (2009) 'Dynamic tensile properties of steels and aluminum alloys for a wide range of strain rates and strain', J. Solid Mech. Mater. Eng. 3(12):1263-1273 | 10.1299/jmmp.3.1263; OpenAlex W2070273378 | J-STAGE, open PDF | FT (sections 3 to 5; Fig. 11 read off) |
| L2-WAN97 | Wang B., Zhang Z., Li M., Liu S., Wang G. (1997) 'Mathematical model for rolling force of 1350 foil mill' (in Chinese), J. Univ. Sci. Technol. Beijing 19(3):302-307 | 10.13374/j.issn1001-053x.1997.03.018 (not in OpenAlex) | text mirror of the journal PDF, through the Exa page fetch; the journal site returned an empty page | FT (whole text; one table header damaged) |
| L2-YIN03 | Yin F., Li M., Zhang S., Li D. (2003) 'Distribution of heat production in aluminum foil mills' (in Chinese), J. Univ. Sci. Technol. Beijing 25(6):568-571 (the repository's heat-partition paper, held there as an abstract) | 10.13374/j.issn1001-053x.2003.06.020 (not in OpenAlex) | text mirror of the journal PDF, through the Exa page fetch | FT (whole text; nozzle table damaged) |
| L2-EP152 | EP 0 152 810 A1 (1985) 'Verfahren zum Walzen von Aluminium-Folien' (a mill builder's application) | EP0152810A1 | patent office publication server, full text in German | FT |
| L2-WED21 | Wędrychowicz P., Kustra P., Paćko M., Milenin A. (2021) 'A flow stress model of the AA3104-H19 alloy for the FEM simulation of the beverage can manufacturing process under large plastic deformations', Materials 14:6408 | 10.3390/ma14216408; OpenAlex W3208230388 | open-access full-text XML | FT (text and Table 3; coefficient tables not extracted) |
| L2-HAR21 | Hara T., Egusa D., Mihara M., Tanaka H., Ohnuma I., Abe E. (2021) 'Work softening phenomena in Al-Fe alloys: the impurity-scavenging effect of the theta-Al13Fe4 phase', Materials Transactions 62(4) | 10.2320/matertrans.MT-M2020349; OpenAlex W4214548658 | J-STAGE, free PDF | FT (sections 1 to 3.1) |
| L2-TSU77 | Tsumuraya K., Honma K., Watanabe S. (1977) 'Work softening phenomenon in cold rolled Al-Fe alloys' (in Japanese), J. Japan Inst. Light Metals 27(12):599 | 10.2464/jilm.27.599 | OpenAlex record | AB |
| L2-HIG91 | Higashi K., Mukai T., Kaizu K., Tsuchida S., Tanimura S. (1991) 'Strain rate dependence on mechanical properties in some commercial aluminum alloys', J. Phys. IV 1(C3):341 | 10.1051/jp4:1991349 | OpenAlex abstract; excerpt through Exa search | AB and EX |
| L2-PAN18 | Pan Z., Zhao P., Wei X., Yu H., Xia Y. (2018) 'Characterization of metal foil in anisotropic fracture behavior with dynamic tests', SAE Int. J. Mater. Manuf. | 10.4271/2018-01-0108 | OpenAlex abstract | AB |
| L2-KAN25 | Kang J., Ye K., Jia R., Zhou L. (2025) 'Construction of J-C intrinsic model based on high temperature dynamic mechanical response of 1235 aluminium plate', Integrated Ferroelectrics | 10.1080/10584587.2024.2325875 | OpenAlex abstract | AB |
| L2-BON15 | Bonatti C. (2015) 'Testing and modeling of the viscoplastic and fracture behavior of metallic foils used in lithium-ion batteries', thesis (the thesis behind TM-LB1) | hdl 1721.1/101332; OpenAlex W2340324305 | OpenAlex abstract | AB |
| L2-KJ97 | Keife H., Jonsäter T. (1997) 'Influence of rolling speed upon friction in cold rolling of foils', J. Tribol. 119(2):349-357 (in the repository's list of gap-bite-tribology, AB) | 10.1115/1.2833228 | OpenAlex abstract | AB |
| L2-WZZ12 | Wang Q., Zhu Y., Zhao Y. (2012) 'Friction and forward slip in high-speed cold rolling process of aluminum alloys', Appl. Mech. Mater. 229-231:361 | 10.4028/www.scientific.net/amm.229-231.361 | OpenAlex abstract | AB |
| L2-SUN00 | Sun J., Kang Y., Zhang X. (2000) 'Study on the film thickness of the deformation zone in rolling', Light Alloy Fabrication Technology | index record CJFDTOTAL-QHJJ200007012 | Exa agent digest of the index abstract | AB (not read by me) |
| L2-NIE24 | Nie N. and co-authors (2024) 'Fabrication of ultrathin Al foils by accumulative pack rolling: influence of pack materials', Metals 14:1262 | 10.3390/met14111262 | excerpt through Exa search | EX |
| L2-YAM60 | Yamamoto A. (1960) 'On the heat transfer properties of the cutting fluids (part 2)', J. Japan Soc. Precision Eng. 26:461 | 10.2493/jjspe1933.26.461 | Exa agent digest | REC (not read by me) |
| L2-LEL99 | Leland J.E., Pais M.R. (1999) 'Free jet impingement heat transfer of a high Prandtl number fluid under conditions of highly varying properties', J. Heat Transfer | 10.1115/1.2826020 | OpenAlex abstract | AB |
| L2-DAV96 | Davenport C.J. (1996) 'Method of measuring heat transfer between a rotating roll and a cooling spray', Ironmaking and Steelmaking 23(1) | not looked up | cited in a trade article read as an excerpt through Exa | CIT |
| L2-STA23 | Stachowicz F. (2023) 'Influence of rolling speed on the temperature field during cold rolling of aluminium sheets', Acta Metall. Slovaca 29(4) | 10.36547/ams.29.4.1954 | Exa agent digest; the landing page was fetched, the PDF not | REC (not read by me) |
| L2-HAO11 | Hao L., Di H., Gong D. (2011) 'Study on model of thermal crown of single-stand irreversible foil mill', Appl. Mech. Mater. 117-119:303 | 10.4028/www.scientific.net/amm.117-119.303 | OpenAlex abstract | AB |
| L2-XIA03 | Xiang Z. (2003) 'The production and prevention of vibration track on the aluminium foil surface', Light Alloy Fabrication Technology | index record CJFDTOTAL-QHJJ200305012 | abstract through Exa search | AB |
| L2-ZHO86 | Zhong J., Yang Y. (1986) study of the transverse vibration of a 1600 mm high-speed aluminium strip mill (in Chinese), J. Central-South Inst. Mining and Metallurgy 1986(4) | document-share record | abstract through Exa search | AB |
| L2-NEU14 | Sun J. (as indexed) (2014) 'Automatic gauge control system and thickness optimization strategy of aluminum foil', J. Northeastern Univ. | OpenAlex W2381562937 | OpenAlex abstract | AB |
| L2-ROUGH | Data set for roughness control in cold rolling (steel DC04, DC05; 17 experimental runs), with its 2025 paper in J. Manuf. Processes | code-hosting repository `Don-Chris/data_set_roughness_control_in_cold_rolling`; BSD-3 | Exa agent digest | REC (not opened) |

### Repository ids used

AS-LIU02, AS-LS01, AS-LS02, AS-LS06, AS-TAB96, AS-LEN04, AS-KON75, AS-MIZ68, AS-SUT89, AS-TAH03,
AS-RS78, AS-LEN92, AS-MAT90, TR-ZHL92, TR-LIM84
([aluminium-friction-speed-data.md](aluminium-friction-speed-data.md),
[transitions-models-and-open-data.md](transitions-models-and-open-data.md)); TR-COL89 (EX there;
**its reference list seen here through an Exa search extract**), TR-ZUO24, TR-RAL
([transitions-models-and-open-data.md](transitions-models-and-open-data.md)); TM-LB1, TM-LB2,
TM-LB15 (**read further here through the agent digest**), TM-LA9, TM-LA10
([gap-thermal-material-dynamics.md](gap-thermal-material-dynamics.md)); SN4 (**result table read
here through an Exa search extract**), SN13, SN16 ([spray-nozzles.md](spray-nozzles.md)); PK-S3
(**full text read here**: https://doi.org/10.17222/mit.2015.134), PK-S16
([products-packaging-foil.md](products-packaging-foil.md)); TF-EP136, TF-XIA17
([thin-foil-4-to-8-micron.md](thin-foil-4-to-8-micron.md)); LG-CN45B (the lowest-gauge note);
PQF-HEE10 (**abstract read here**), PQS-BUT11 ([product-requirements-foil.md](product-requirements-foil.md),
[product-requirements-strip.md](product-requirements-strip.md)); RG5, RG34
([roll-grinding.md](roll-grinding.md)); WE-KAO, WE-MAT91
([what-else-to-simulate.md](what-else-to-simulate.md)); P4-ABB09
([phase4-literature.md](phase4-literature.md)); OD-D1, OD-D2, M1
([gap-open-data-codes.md](gap-open-data-codes.md)); E6 ([phase1-equations.md](phase1-equations.md));
register rows `L-...` = [limitations.md](../../limitations.md); gap-study rows =
[simulation-coverage-gaps.md](../../simulation-coverage-gaps.md).

## Files

In `docs/dev/gap-implementation/prototypes/literature-second-pass/`:

- `gap-ledger.md`: stage 1, the ledger of gaps, written before any search.
- `results-A.md` to `results-H.md`: the per-family working files.
- `harness/`: the search scripts (`lit.py` the cached clients, `gaps.py` the search plan,
  `run_gaps.py`, `round2.py`, `read.py`, `results_data.py`, `build_results.py`). Standard library
  only. They were run from a scratch folder; set the output folder before running them again.
- `raw/`: per gap `G-..._top.txt` (the records that passed the screen), `_stats.json`,
  `_stats_round2.json`, `_read_log.jsonl` and `exa_runs.md`.

Not kept in the repository: the full per-gap result tables (`G-..._all.csv`, `G-..._round2.csv`,
about 13 MB; the scripts make them again), the papers fetched for reading (12 MB; third-party
texts) and the request cache (82 MB).
