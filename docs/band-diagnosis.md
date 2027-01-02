# Band root-cause screening (lengthwise bands, transverse chatter marks, battery foil)

Status of every result: `SCREENING_RESULT_NOT_PLANT_VALIDATED`. This is an opt-in,
standard-library-only screening tool built on synthetic, uncalibrated models. It ranks
candidate mechanisms for strip bands by an **ordinal evidence tally** and shows which mill
quantities move the model result. It does not produce probabilities and does not certify a
cause. Nothing in it has been compared with plant data.

Formula tags, used throughout and carried over from the module docstrings and the result
`basis` / `formula_basis` / `threshold_basis` texts: **[V]** read in a cited source,
**[D]** derived in this project (by the planner or in the module), **[M]** quoted from memory
and not verified. A tag such as "[V reconstructed]" or "[V second-hand]" keeps the
qualifier the code gives. The phase-1 modules `chatter.py` and `band_signatures.py` carry no
explicit tags; for their formulas the tag below is assigned from the citations and
statements in their docstrings. The battery-foil facts (section 3) come from a research pass
and carry its source labels, as the code does (`FOIL_SOURCES` in `physicroll/band_diagnosis.py`;
list in section 15): "[V S27]" means read in source S27. A foil fact that the research pass
gave without a source is tagged [M] here.

Every demo number in this document is read from the generated results
`artifacts/band_diagnosis/*.result.json`; the file is named at each table. Numbers from
probes run for this document (not demo files) are labelled as such.

**Foil examples since SPEC29 A12 (2026-12-30).** The eight foil examples (battery foil, mill
data, realistic header, set-up check, set-up check with forces, along the coil, recipe, machine
today) now take a friction by entry gauge, the half-space foil model where the sheet model stops,
and the computed heat share; before, 0.03 on every pass, the mattress model and the entered share
of 0.22. The numbers printed for them in sections 3, 7, 8 and 9 of this guide were
computed with the inputs before the change, which are kept in
`tests/fixtures/scenarios_before_a12/`; section 3.3 has the two sets side by side, and the
committed results hold the new ones. The sheet, bearing and chatter examples keep their inputs.

## 1. Purpose, scope and what is established

The tool answers one question for a cold-mill process engineer: given what has been observed
on the strip, which band mechanisms are consistent with the observations, which are
contradicted, and what measurement would separate the remaining ones. It covers two
families of bands:

- **Lengthwise bands**: stripes that run along the rolling direction at fixed positions
  across the width (loose or tight bands, buckles, shade stripes, creases), continuous along
  the coil or present only for a while. Mechanisms: a blocked or partly blocked spray nozzle,
  cooling-zone switching, roll-surface bands, grinding feed lines, incoming ridges that
  build up in the coil, tension troughs and creases, profile / flatness mismatch, heat
  streaks and friction or oil-film bands, oil stain, and foil tension lines.
- **Transverse marks**: marks across the strip that repeat along its length at a pitch
  (chatter marks). Mechanisms: third-octave self-excited chatter, fifth-octave stack
  resonance, roll-borne marks, bearing / gear orders, torsional drive vibration, coil-locked
  marks, yield-point bending marks, herringbone, skidding.

What is established, and what is not. The software is verified: the equations are
implemented as written and reproduce their analytic limits (section 13). The physics is
not validated: no number from this tool has been compared with a measurement on a mill.
Several inputs are placeholders (the friction closure), supplied guesses (the heat split
between strip and rolls, the spray heat-transfer coefficients) or analyst choices
(evidence weights, thresholds). The ranking is an evidence tally: a leading hypothesis is
the one most consistent with the observations as entered, not a confirmed cause. The
"confirming test" listed with each hypothesis is the step that can confirm it on the mill.

**At battery-foil gauge (16-60 um), plainly.** The tool was built and documented at sheet
gauge (final pass 0.30 -> 0.21 mm) and then extended so that it runs at foil gauge and says
what it cannot assess there. For a foil mill it can: screen the twenty band mechanisms
against your observations, including a rule-based foil tension-line hypothesis; compute the
thermal stripes your spray header leaves on the work roll and whether such a stripe is hidden
under mill tension or visible after tension release; compute the tension-trough, roller-wrinkle
and coil-ridge thresholds; and list the observations that would separate the candidates. It
cannot: model closed-gap rolling (work rolls touching outside the strip), which published
sources place somewhere between 200 and 50 um exit gauge; solve the roll bite of a pass with an
exit gauge below 8 um or a reduction above 65 %; give a validated roll bite anywhere below
about 60 um; model a doubled (two-sheet) pass (this plant rolls its final pass single-sheet,
section 3.1, so that gap does not apply to it); or model tension lines physically. Below about
60 um the roll bite comes from an experimental model whose numbers are order of magnitude only;
below 20 um exit gauge and above 50 % reduction that model runs in an EXTENDED domain (flags
`EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN`, `REDUCTION_ABOVE_50_PERCENT_EXTENDED_BITE_DOMAIN`;
section 3.3), and a bite there whose force lies outside the range reported for battery-foil
passes is marked not credible and kept out of every trend statement. And one model result runs
against the plant observation "worse at thinner gauge": in the foil demo the cooling-stripe
mechanism becomes **harder** to see in the mill as the gauge thins (section 3.5).

**For this plant's route** (plant statements: 50 um input, two single-sheet passes, final gauge
usually 17-19 um and down to 12 um; intermediate gauge, alloy and temper not stated): the
first pass (50 um to about 30 um, an assumed intermediate) gets a roll bite from the
experimental mattress model. The final pass gets one too, in the extended domain: at 18 um its
force lies inside the range reported for battery-foil passes (still unvalidated, order of
magnitude only); at 12 um (route 50 -> 25 -> 12 um, 25 um assumed) the force is 2.7 times the
top of that range and the bite is marked NOT CREDIBLE. Both passes lie in closed-gap rolling,
which the tool does not model. The bite-free screens (tension troughs and creases, coil ridge
build-up, position and spacing matching, thermal stripes) and the rule-based hypotheses do not
depend on any of this. With `material.product` the result also checks every pass against the
published product envelope (section 3.1; `docs/thin-gauge-products.md`).

The tool was built in three phases. Phase 1: the transverse family (chatter model, pitch
signatures, levers, schedule sweep). Phase 2: the lengthwise family (roll thermal model,
strip shape and flatness), coupled process models (lubricant-dependent friction, pass
heating, hardening), gauge control and drive dynamics, an experimental thin-gauge roll-bite
model, case schema v2, nine lengthwise hypotheses and new report sections. Phase 3 (battery
foil): the width section runs without a roll bite, optional supplied shape inputs, the
closed-gap and below-floor warnings and the `foil_regime` result block, six foil
observations, the `foil_tension_lines` hypothesis, extended roll-surface, trough and
friction-band rules, a gate on case-wide supports, and a battery-foil demo; then, from a
literature survey of thin-gauge products, an extended roll-bite domain (exit gauge to 8 um,
reduction to 65 %, flagged, with a credibility mark), the product catalogue and the
evidence-neutral product check (`material.product`), and tension-line rules from the
published description.

## 2. Which path to read

| your product and bands | read |
|---|---|
| **battery foil** (exit gauge below 100 um), bands along the strip | section 3 first (what the tool can and cannot say at foil gauge, which observations to record, the foil demo); then sections 4-5 (run, template), 6.2 (lengthwise rules), 12 (report), 14 (limitations); the sheet-gauge physics in 7-10 as needed |
| sheet: bands run **along** the strip at fixed width positions | sections 4-5 (run, observations), 6.2 (lengthwise rules), 7 (lengthwise physics, including thin gauge and short-lived bands), 12 (report), 14 (limitations) |
| sheet or foil: marks run **across** the strip and repeat along it | sections 4-5, 6.3 (transverse rules), 11 (chatter physics), 8-10 as needed |
| not sure | record the orientation first (section 5.1); the report states which family the observations point to |

Both families are always evaluated: a lengthwise case also reports the chatter results, and
the transverse hypotheses are then contradicted by the longitudinal orientation.

## 3. Battery foil: what the tool can and cannot tell you

This section is for a foil-mill engineer making aluminium foil for EV batteries (final gauge
usually 17-19 um and down to 12 um, reached from a 50 um input in two single-sheet passes;
intermediate or thicker products 25-60 um) whose bands run along the length at
several width positions, sometimes continuous and sometimes short-lived, and are worse at
thinner gauge. Code: `physicroll/band_diagnosis.py` (`_foil_regime`, bite floor),
`physicroll/band_width.py` (width section without a bite, foil rules); demo:
`scenarios/band_diagnosis_battery_foil.json`.

### 3.1 Which product this probably is, and what to tell the tool

Two kinds of product fit "battery foil at 16-60 um": current-collector foil (rolled hard,
H18 / H19) and pouch-laminate barrier foil (8021 / 8079 / 8A21, annealed O); tab foil and thick
collector foil also sit at 20-100 um. The catalogue's second battery survey
(`docs/thin-gauge-products.md`, "Battery foil: alloy and temper by gauge"; sources `BG-`)
answers which alloy and temper are used at each gauge. Its three findings: no source gives a
hard "gauge X -> alloy Y" rule, only a GB/T 33143-2022 strength floor that rises as gauge
falls, met by moving from 1085 / 1070 / 1060 / 1235 to Cu-bearing 1100- or 1C30-type alloys;
the first survey's 8011 minimum was wrong (180 MPa, not 220-230); and "H18" on battery foil is a
label for a strength table that European producers call H19 (the foil gets 97-99 % cold
reduction after the last anneal).

Collector foil by gauge band (minimum tensile strength by GB/T 33143-2022, MPa, read from a
producer page reproducing the table; the proposals the tool uses; numbers read from
`physicroll.band_products` by script):

| gauge band | standard minimum Rm by alloy | usually chosen | standard proposal | high-strength proposal | evidence |
|---|---|---|---|---|---|
| ≤10 um | 1100 230, 1C30 220, 1070 185, 8011 180 | 1100-type or 1C30-type; 8021 at 10 µm one-side-bright. | 1070-H18 185 MPa (fallback rule, evidence WEAK) | 1100-H18 262 MPa (evidence medium) | minima strong, choice medium |
| >10–13 um | 1100 230, 1235 180, 1060 190, 1C30 230, 1050 190, 1070 185, 8011 180 | 1100-type for EV; 1235 or 1060 where 180–190 MPa suffices. | 1235-H18 180 MPa (evidence medium) | 1100-H18 250 MPa (evidence medium) | minima strong, choice medium |
| >13–15 um | 1235 185, 1060 190, 1100 220, 1C30 225, 1050 190, 1070 180, 8011 180, 8A21 165 | 1235, 1060, 1N30 standard; 1085 for high power; 1100-type or 3003 when ≥250 MPa is specified. | 1235-H18 185 MPa (evidence strong) | 1100-H18 220 MPa (evidence strong) | minima strong, choice strong |
| >15–20 um | 1235 175, 1060 185, 1070 175, 1050 185, 1100 220, 1C30 220 | 1235, 1060, 1070, 1085 (same grades as at 15 µm). | 1235-H18 210 MPa (evidence vendor_level) | 1100-H18 220 MPa (fallback rule, evidence WEAK) | minima strong, choice vendor_level |
| >20–30 um | none (GB/T 33143 stops at 20 um) | 1235, 1N30, 1085, 3003. | 1235-H18 185 MPa (evidence weak) | 3003-H18, Rm not published (evidence weak) | minima not_rated, choice weak |

**The two bands that matter for this plant.** The usual 17-19 um final gauge is in the
**>15–20 um** band: standard proposal 1235-H18 210 MPa (evidence vendor_level)
(range 175-220 MPa); the research names no usual
high-strength choice there, so the high-strength proposal 1100-H18 220 MPa (fallback rule, evidence WEAK) comes
from the fallback rule and is less supported than the 12 um one. 12 um is in the
**>10–13 um** band: standard minimum 180 MPa for 1235 and
190 MPa for 1060, 230 MPa for the 1100 / 1C30 type that EV practice favours; standard
proposal 1235-H18 180 MPa (evidence medium), high-strength proposal 1100-H18 250 MPa (evidence medium).

**What the tool does with it.** With `material.product` set to a battery product, the result
section `material_selection` gives the gauge band of the final pass (the thinnest pass of the
case) and of the case pass, every alloy option of the final band (temper labels, standard
minimum, typical producer values, usual choice, evidence rating, sources), the standard and
high-strength proposals (status `LITERATURE_PROPOSAL_TO_CONFIRM_WITH_PLANT`), the last pass of any other route in the
schedule with its own proposals, and the case compared with the band: alloy (usual choice /
option / not an option), temper (H18 and H19 both consistent), `material.yield_stress_pa`
against the proof-strength range, and every pass's flow stress against the standard minimum
and the typical range of its own exit-gauge band (INDICATOR ONLY: finished tensile strength is
not the rolling flow stress). Flags, evidence-neutral: `MATERIAL_NOT_STATED_LITERATURE_PROPOSAL_SHOWN`
(unless `material.alloy_temper_stated` is `true`) and
`CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE`. It never changes a number in the case or a
hypothesis score. **The plant confirms or corrects** by entering its alloy, temper and
strengths and setting `material.alloy_temper_stated: true` (optional, v2; `null` or absent =
not stated). In the tool the temper acts through the numbers entered:
`material.yield_stress_pa` (coil-ridge yield, critical ridge height) and the pass flow stress
(bite).

The result's `foil_regime.product_question` is worded from the case, not from any plant
statement, and no longer asks the plant for alloy and temper. With a battery
`material.product` it states the literature proposal for the thinnest exit gauge of the case
and points to `material_selection` (in the demo: "the literature proposal for the final gauge
12 um (>10–13 µm band) is standard 1235-H18 ... confirm or correct it with the plant").
Without a product it asks which product this is (pouch-laminate barrier foil, thick collector
foil, tab foil, or an intermediate pass of thinner collector foil, with the catalogue's gauges
and tempers) and to set `material.product`, and names the thinnest exit gauge of the case
pass and schedule (below about 20 um it points to collector foil in H18). Texts that depend on
`material.final_pass_doubled` say "the case states" (the key is the plant's answer as
entered), not "the plant states".

**Answered: the final pass (usually 17-19 um, down to 12 um) is rolled single-sheet** (plant
statement). Published
schedules start doubling at about 18-32 um entry gauge, or not at all for two-side-bright
foil [V S3]; this plant does not double. What follows from it:

- the tool's doubled-pass gap (it has no model of two sheets in one bite with a
  sheet-to-sheet interface) does not apply to this plant;
- the binding limits for the final pass are the experimental, unvalidated roll bite in its
  extended domain below 20 um (section 3.3; at 12 um not credible) and the missing closed-gap
  model: a single-sheet pass at this gauge is closed-gap rolling; trade sources state that the
  gauge is then set by tension, speed and lubrication rather than load [V S8, S16, S17], which
  is the limit of a long, hard kiss, not the rule (P3-MAS83 Fig. 18 [FT]; section 3.2);
- both strip faces run against a work roll (no matt sheet-to-sheet face), so
  `observation.faces` is worth recording [D]: a surface band printed by one work roll or a
  stain from one side can show on one face only, a flatness or thickness band shows on both
  (the rules: `faces` one S moderate for `roll_surface_band` and
  `oil_carryover_drips_or_stain`, both S weak for `nozzle_thermal_stripe`, section 6.2).

Record the answer in the case as `material.final_pass_doubled` (optional, v2): `null` or
absent = not stated (the foil block asks the plant), `false` = single-sheet stated (the
block records it, drops the question and adds the faces implication), `true` = doubled stated
(flag `DOUBLED_FINAL_PASS_NOT_MODELLED` in `foil_regime.flags` and the top-level flags: the
tool models one sheet in the bite, so every bite-dependent result for that pass describes a
single sheet of the entered gauge, not the doubled pass, and one face of each sheet is the
matt sheet-to-sheet face). "Final pass" is the thinnest pass of the case (the product check
also applies the key to the last pass of every route in the schedule); the key has no
effect without a `foil_regime` block. The foil demo sets it to `false`. The plant has not
stated the alloy and temper; the demo uses the literature proposal 1235-H18 (standard grade
of both final-gauge bands) and says so (`material.alloy_temper_stated: false`).

**The plant's route** (plant statements): the foil mill takes a **50 um input** and reaches
final gauge in **two single-sheet passes**; the final gauge is **usually 17-19 um** and can
go **down to 12 um**. The intermediate gauge, the alloy and the temper were not stated. The demo
ASSUMES 30 um for the usual product (50 -> 30 -> 18 um, 40 % per pass; the published
single-sheet passes 59 -> 30 um [BF-S14], 34 -> 20 um [BF-S11] and 32 -> 17 um [BF-S13] are its
neighbours) and 25 um for the thinnest
(50 -> 25 -> 12 um, 50 % then 52 %, matching the published 50 -> 25 um [BF-S15] and
55 -> 25 -> 12 um [BF-S12] passes) [product catalogue, `docs/thin-gauge-products.md`; reductions
D, computed from the gauges]. What the tool can say for each pass:

| plant pass | gauges | roll bite | what runs |
|---|---|---|---|
| first pass | 50 -> about 30 um (30 um assumed) | experimental mattress model (Hitchcock rejects it); order of magnitude only; closed gap already likely (below every reported onset) | everything, as a case pass: chatter (flagged unreliable at foil gauge), open-gap levers and gauge control, thermal stripes, the strip-shape chain, gauge trend, all hypotheses |
| final pass | about 30 -> 17-19 um | experimental mattress model in its extended domain (exit below 20 um, flagged); force inside the reported battery-foil range at 18 um in the demo, still unvalidated | everything a schedule row gets: bite, gauge-trend row, bite-free thresholds; as a case pass also chatter and the shape chain, with the extended-domain caveat |
| thinnest product | 50 -> about 25 -> 12 um (25 um assumed) | first pass mattress at 50 %; final pass mattress in the extended domain (52 %, 12 um, both flags) | in the demo the 12 um bite force is 6.19 kN/mm, 2.7 times the top of the reported range: marked NOT CREDIBLE, kept in the tables, excluded from every trend statement; its bite-free thresholds stand |

**Published single-sheet battery-foil practice** (the product catalogue, `physicroll/band_products.py`
and `docs/thin-gauge-products.md`, which cites every value with its source id and read
status): per-pass reductions 29-64 %; final-pass entry gauge 15-32 um and final-pass reduction
29-57 %; final single-sheet pass speed 450 +/- 20 m/min [BF-S11, a patent that keeps the coil
at or below 80 C against foil softening] and 600-650 m/min [BF-S16], with 1000-1200 m/min
claimed in a third patent [BF-S12]; earlier passes 550-1000 m/min [BF-S11, BF-S16, BF-S17].
All of these sources are read as excerpts or trade pages, not full text, except BF-S15. **Correction:** earlier versions of this document quoted
260 -> 135 -> 65 -> 30 um and 280 -> 120 -> 55 -> 24 um as single-sheet battery-foil practice
[S3, S4]. On the trade page they come from (catalogue source BF-S17) the next pass is doubled
(30x2 -> 15x2 um and 24x2 -> 12x2 um), so 30 um and 24 um are doubling-entry gauges for
one-side-bright foil, not single-sheet final gauges (the catalogue's
`BATTERY_SCHEDULE_CAVEAT`). Other facts quoted from the research pass of phase 3: work roll
230-330 mm diameter (260-280 mm typical), backup roll 2.4-2.8 times that [V S8]; entry tension
29-49 MPa, exit tension 34-44 MPa [V S3]; load about 0.9-2.3 kN per mm of width [V S3, S4;
conversion D]; work-roll Ra 0.11-0.125 um on intermediate and finishing passes [V S3, S4];
rolling oil 1.8-2.1 mm2/s at 35-55 C [V S3, S4]. Sutcliffe & Montmitonnet use plane-strain
flow stress 150 MPa, tensions 20 / 20 MPa and combined roughness 0.3 um for a foil case
[V S11]. The catalogue is a literature survey with vendor-level sources for much of the route
data; nothing in it was measured on a plant.

**The product check** (`material.product`, optional, v2): a catalogue id (unknown ids are
rejected with the list of valid ids). The result then carries `product_check`: the product's
published envelope (final gauge, single-sheet gauge, rolled mode, per-pass and final-pass
spans, speeds, alloys, tempers) and, for the case pass and every schedule row,
`band_products.check_pass` findings with the verdicts `WITHIN_PUBLISHED_RANGE`,
`BELOW_PUBLISHED_RANGE`, `ABOVE_PUBLISHED_RANGE`, `NO_PUBLISHED_RANGE`,
`INCONSISTENT_WITH_PUBLISHED_MODE`, each with its source ids and read status; final passes are
the thinnest pass and the last pass of any route the schedule lists (no pass enters at its
exit gauge), and `material.final_pass_doubled` applies to them; the nearest published passes
for the case pass and the final pass. `material.alloy` may carry a prefix (AA1235, EN AW-1235):
the check uses the bare designation. Flags `CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE` and
`FINAL_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE` are evidence-neutral: the product check never
changes a hypothesis score, and a value inside a published span is not evidence that a pass
is good. Without a product, a foil-regime case gets `product_check` `NOT_SUPPLIED` with the
list of ids; a sheet case without a product gets no `product_check`.

What to tell the tool: a case pass the roll-bite models can solve (exit gauge at least
8 um, reduction at most 65 %; below 20 um and above 50 % flagged as extended; section 3.3),
the whole schedule including the final pass, `model_options.bite_model: "auto"` (the
Hitchcock model keeps its own 20 um floor, so `"hitchcock"` rejects a thinner pass), a
`width_model` with your spray header, a `tribology` section with your oil and roughness,
`material.product`, and the foil observations of section 3.8. If a plant foil model gives the
strip stiffness, the exit-tension force sensitivity and the bite half-length of your pass,
supply them in `width_model.shape_inputs` (section 3.4).

**Pinhole limits by product (a recipe rule, SPEC23 package 10).** With the optional case section
`recipe_checks` (section 5.3) the result section `recipe_checks.pinholes` states the pinhole
ACCEPTANCE limit the product must meet at the final gauge, by product standard and grade: the
limit the product must meet at this gauge; the tool does not predict pinholes. The final gauge
is the one entered (`final_gauge_m`) or the smallest exit gauge of the pass list (the case pass,
then the schedule rows; the first such row at a tie). The standard is the one entered
(`pinhole_standard`) or follows `material.product`: battery collector foil (the products whose
coil limits the thermal check applies) gets GB/T 33143-2022 [BF-S2 EX, a draft English
translation read as excerpts] and T/ZZB 2638-2022 [BG-G3 FT]; packaging and household foil
gets GB/T 3198-2020 [PK-S14; since SPEC29 package 2 the bands from 4.0 to 20 um are Table 8 of
the standard's own text read as an extract, TF-GB3198 EX, and the band 20-40 um is still a
third-party transcription, V]; any other product has no table. The tables (per m², as the
standards state them) are printed in `docs/thin-gauge-products.md` ("Recipe rules"). Look-up
[D, SPEC23: analyst choice]: the band whose closed range holds the gauge within 1e-12 m; at an
end shared by two bands the LOWER band (10 um is in 8-10 um of T/ZZB 2638, 7 um in "above 6.5
to 7 um" of GB/T 3198; GB/T 3198 states its bands as "above a to b", so 6.5 um is in "above
6.0 to 6.5 um", 400 / 600 / 1000 per m²). Each row has a status: `LIMIT_FOUND`;
`GAUGE_NOT_COVERED_BY_TABLE` (a gauge in no band, for example below 4.0 um or above 40 um for
GB/T 3198, below 8 um, where the scope of GB/T 33143 starts [BF-S1], or above 20 um for the
battery standards: no published limit for this gauge, never extrapolated, flag
`FINAL_GAUGE_NOT_COVERED_BY_PINHOLE_TABLE`); `GRADE_NOT_CAPTURED_IN_SOURCE` (the ordinary
grade at 15-20 um of GB/T 33143 as read); `BY_AGREEMENT_NO_NUMBER` (GB/T 3198 from 4.0 to below
6.0 um: the standard gives the band and no number, the count is by agreement; no limit is
assumed). With no grade entered every grade is listed;
T/ZZB 2638 has one limit for every grade. **This is a limit of the sources, not a choice**: no
source relates pinhole count to gauge for a given stock, alloy or oil filtration grade, and no
filtration-grade data was found, so the rule states the applicable limit and does not predict
pinholes (open point O16; register L-DATA-13). On the mill-data demo (product battery collector
foil, smallest exit gauge 12 um at the ALT2 row) the limits are 6 / 10 / 15 per m² (ultra-high /
high / ordinary, GB/T 33143-2022, band 10-13 um) and 10 per m² (T/ZZB 2638-2022). Two more
tables can be entered as `pinhole_standard` (SPEC24 package 1); no product selects them, so the
committed results are unchanged: IS 16011:2012 [PQF-IS16011 FT], a guideline of 25 / 20 / 10
per m² at 20 / 25 / 30 um and 5 per m² above 40 um (the band taken to 60 um, the largest pharma
final gauge [derived]), and T/ZZB 1203-2019 [PQF-TZZB1203 FT], at most 5 per m² below 15 um and
none from 15 to 16 um (the band below 15 um is open at 15 um, so 15 um reads 0).
Since SPEC29 package 14 the result carries `recipe_checks.pinholes.context` (for a product or
standard with a table), never used by the rule: the repository's particle statement (foreign
particles of 10 to 70 um perforate 40 um foil, aluminium-iron particles of 2 to 3 um do not)
[TM-LB15]; what the full paper adds for 40 um pouch foil, read as a text copy in research step
N.R8 (holes started by a silica particle of about 10 um, a filter-aid particle of about 32 um
and melt inclusions of 55 x 83 and 61 x 71 um; one plant's counts 70, under 18, under 1 per
10 000 m²), said to be counts for 40 um foil and not for thin foil; and at a final gauge of 6 to
7 um the measured count of about 10 per dm² (1000 per m²) at 6.35 um, twin-roll-cast 8079 [PK-S3
FT], a reference. The report shows it as one note under the pinhole table (register L-DATA-13).

**What each product is rejected on (the catalogue's acceptance limits, SPEC24 package 1).** The
catalogue now carries, for all 27 products, every reject class of the two product-requirements
reports' matrices as a sourced record (`band_products.Product.reject_limits`; 152 matrix lines,
171 product rows, 176 records: the two lines that name no class give none, and thick collector
foil takes the seven collector-foil classes "as collector foil", with its own vendor strength
of 170-200 MPa only). The two vendor-level products of SPEC29 package 8 add seven records of
their own, written from the thin-foil notes in the same form (183 in all; section 3.10). Each record holds the limit as published with its numbers as sourced
ranges in SI units, how it is judged, where the reject arises (rolling, upstream, downstream,
the doubled pass), the read tag and the report's "tool today"; the generated guide prints them
per product under "What the product is rejected on". The limits are literature values: many
are by agreement or vendor-level, and a line with no number says "no number found" and carries
none (register L-DATA-14). Foil thickness is judged by weight in the foil standards (a mean
over a weighed piece, 100 x 100 mm in IS 16011), strip thickness as an absolute local or
coil-average deviation in mm (L-DATA-15). For battery collector foil this adds T/ZZB 1203-2019
[PQF-TZZB1203 FT]: thickness ±2 % of nominal and ±1.0 g/m² areal density, wetting tension at
least 30 mN/m below 12 um and 32 mN/m from 12 um, strength minima by alloy and temper. Each
product also says whether its final pass is doubled (collector foil: either; pouch foil:
probably, inferred from one-side-bright) and whether it is usually rolled outside a single-stand
four-high screen (can body: a tandem; can end: a six-high) or is a layered strip outside it
(brazing sheet, clad brazed fin). Nothing in the tool compares a pass with these limits yet.

### 3.2 Closed-gap rolling

In closed-gap rolling the work rolls touch each other outside the strip width, so part of the
roll load passes from roll to roll instead of through the strip. The sources disagree on
where it starts: at 0.1-0.2 mm exit gauge [V S8]; below 100 um, about 80 um, with the roll
force ineffective for gauge control below 50 um [V S16]; below 50 um [V S17]. The trade
sources say that in closed gap more screw-down only bends the rolls and changes flatness and
that the reduction is set by tension, speed and lubrication [V S8, S16, S17]. That is the limit
of a long, hard kiss, not the rule (SPEC23 package 3): in the research prototype 71 % of a load
step still reaches the strip at a 14 % kiss share, positive bending keeps its authority and
only negative bending is shunted [P3 1.2 computed]; P3-MAS83 Fig. 18 [FT] shows the load still
moving the thickness at closed gap.

**The onset is not a gauge.** The gauge range above is a trade-source statement. On one and the
same mill the onset moves from about 100 um to under 30 um with 38 um of radius camber [P3 1.2
computed]: whether the work rolls touch depends on the ground camber, the bending and the strip
width, so the gauge range cannot stand in for it. With `width_model.roll_stack` (section 7.16)
the tool computes the onset for the entered mill as an added camber, a bending and a strip
width. On the mill-data demo pass (30 um, flat ground rolls plus the healthy thermal camber,
bearing and bender centres assumed 2.2 and 2.0 m) the work rolls touch: kiss force 54.43 kN
(4.51 % of 1206.5 kN, 130 mm per side) at the pointwise level and 61.13 kN (4.98 %) at the
kernel level; the kiss vanishes above +27.59 kN per chock of bending (+29.53 kernel), above
12.03 um of added work-roll camber on radius (12.56) or above 1.439 m of strip width (1.442);
the order-2 flatness is zero at +111.0 kN per chock (+114.0). All inputs but the bite are
assumptions; none of this is a statement about the plant. Every foil result carries the
sentence `foil_regime.kiss_onset_basis`, and `foil_regime.roll_kiss` holds the stack's kiss and
onsets per level (not supplied without the stack).

The tool has **no roll-kissing load path**: both roll-bite models see only the contact with
the strip. What this means for the results, as the `foil_regime.implications` list states it:

- the trade sources' statement that the roll load is no longer a gauge actuator, as the limit
  of a long, hard kiss and not the rule (P3-MAS83 Fig. 18 [FT] shows the load still moving the
  thickness at closed gap); how much of a load step reaches the strip depends on the kiss, and
  `width_model.roll_stack` computes it for an entered mill (then `foil_regime.roll_kiss` gives,
  per level, the share of a load step that reaches the strip and a sentence on the local
  transfer); the lever table (critical chatter speed against
  friction, reduction, tensions, span, damping) and the gauge-control section (section 9)
  assume an open roll gap and are open-gap reasoning only; in a foil case both carry the note
  "OPEN ROLL GAP ASSUMED", which words the trade sources' statement as theirs [V S8, S16, S17],
  as the limit of a long, hard kiss and not the rule (P3-MAS83 Fig. 18 [FT]), and, when the case
  has a computed roll stack, points to its share of a load step per level (SPEC23 package 4);
- the local transfer of a roll stripe to the strip by roll and strip compliance is what the
  shape chain models, but without the load shunted outside the strip where the rolls touch,
  so the transfer may be misestimated;
- online (shapemeter) and offline flatness diverge at foil gauge because front tension masks
  the true shape [V S17, S8]; the in-mill and after-release band states of the shape chain
  are the tool's proxy for that difference;
- foil defects with no physical model in the tool (tension lines, hot spots from roll
  wipers, creasing from ironing rolls) are screened by rules only.

Even the open-gap model says the load hardly moves the gauge at the demo's case pass: the
strip is 38.4 times stiffer than the mill (`schedule_sweep` row F1,
`strip_to_mill_modulus_ratio`), so a gap change moves the exit gauge by about
`M/(M+Q)` = 2.5 % of the stroke [D, gaugemeter relation of section 9].

**The `foil_regime` block.** For a case-pass exit gauge below 100 um the result carries
`foil_regime` (else `null`) and the flag `CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED`.
It holds: the exit gauge; `closed_gap_onset_range_m` (50-200 um) with the three sources;
`case_position` (`BELOW_EVERY_REPORTED_ONSET` below 50 um, else `INSIDE_REPORTED_ONSET_RANGE`)
and its text; `implications` (the list above); `bite` (which roll-bite model produced the
numbers, its reliability text and flags, the reason Hitchcock rejected the pass, separating
force per width against the reported 0.9-2.3 kN/mm and whether it lies inside, forward slip,
or the bite error); `schedule_bites` (bite model and force per width for each schedule pass);
`extended_bite_domain` (the passes whose bite lies in the extended domain, each with its
flags, force per width, whether that force lies inside the reported range, and its
credibility mark, section 3.3, plus a text that says what the extended numbers are worth);
`below_bite_model_floor` (the passes below the 8 um floor of the mattress model, flag
`EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR`, and a text that asks whether the last pass is doubled,
or, with `material.final_pass_doubled` stated, records the answer: `false` says the missing
bite is a limit of the tool, not of an unmodelled doubled pass; `true` adds the flag
`DOUBLED_FINAL_PASS_NOT_MODELLED`; empty in the demo); `final_pass_doubled` when stated; with
`false` also a sixth implication on `observation.faces` (section 3.1);
`wrinkle_rule` (section 3.6); `product_question` (section 3.1: with a battery
`material.product` it states the literature proposal for the final gauge, without one it asks
which product this is; it no longer asks for alloy and temper); flags, limitations and the
foil sources. Above 100 um exit gauge there is no foil block, although one source puts the
onset of closed-gap rolling at up to 200 um.

### 3.3 Where the roll-bite models stand at these gauges

**With the friction by entry gauge and the half-space model (SPEC29 A12).** Source:
`artifacts/band_diagnosis/battery-foil-demo.result.json`, `schedule_sweep.rows` and
`foil_regime.friction_range`. The last column is the force at both ends of the friction of
published passes near that gauge (`physicroll/friction_start.py`).

| pass | friction | bite model | force per width [kN/mm] | contact radius ratio | forward slip | mark on the bite | force at both ends of the friction range [kN/mm] |
|---|---|---|---|---|---|---|---|
| S1 0.260 → 0.135 mm | 0.045 | Hitchcock | 0.962 | 1.17 | 0.0916 |  | 0.87 to 1.18 (friction 0.04 to 0.055) |
| S2 0.135 → 0.085 mm | 0.045 | Hitchcock | 0.876 | 1.39 | 0.089 |  | 0.772 to 1.28 (friction 0.04 to 0.055) |
| S3 0.085 → 0.050 mm | 0.0304 | Hitchcock | 0.748 | 1.47 | 0.0943 |  | 0.666 to 0.963 (friction 0.0274 to 0.0341) |
| F1 0.050 → 0.030 mm | 0.0249 | half-space | 0.845 | 2.11 | 0.137 |  | 0.673 to 1.11 (friction 0.0216 to 0.0281) |
| F2 0.030 → 0.018 mm | 0.022 | half-space | 1.38 | 3.6 | 0.284 | inside the reported range, unvalidated | 0.773 to 2.17 (friction 0.018 to 0.026) |
| ALT1 0.050 → 0.025 mm | 0.0249 | half-space | 1.45 | 2.45 | 0.284 |  | 0.969 to 2.18 (friction 0.0216 to 0.0281) |
| ALT2 0.025 → 0.012 mm | 0.022 | half-space | 3.82 | 7.73 | 0.489 | outside the reported range: not credible | 2.11 to 6.4 (friction 0.018 to 0.026) |

The one printed force of a single sheet leaving at 13 to 20 µm is 1.44 to 2.92 kN/mm (the width is not
printed): F2 at 1.38 lies just below it, and the range over the friction reaches into it.

The two changes go together: the mattress model gives too little force on thin foil, and 0.03 is
too high a friction there, so the old numbers were partly right for two wrong reasons. On the thick
stock passes friction rises and so does the force. No foil number here has been compared with a mill.

**With the inputs before the change** (friction 0.03 supplied on every pass, `bite_model: auto`;
`tests/fixtures/scenarios_before_a12/band_diagnosis_battery_foil.json`), which the rest of this
section discusses:

| pass | reduction | bite model | force per width [kN/mm] | contact radius ratio | forward slip | credibility |
|---|---|---|---|---|---|---|
| S1 0.260 -> 0.135 mm (assumed stock route) | 48 % | Hitchcock (slab + circular flattening) | 0.709 | 1.125 | 0.0453 | |
| S2 0.135 -> 0.085 mm (assumed stock route) | 37 % | Hitchcock | 0.612 | 1.270 | 0.0664 | |
| S3 0.085 -> 0.050 mm (assumed stock route) | 41 % | Hitchcock | 0.736 | 1.464 | 0.0934 | |
| F1 0.050 -> 0.030 mm (plant pass 1, case pass; 30 um assumed) | 40 % | experimental mattress; Hitchcock rejected it (contact radius ratio 2.481 above 1.5) | 0.959 (inside 0.9-2.3) | 2.105 | 0.190, flagged implausible | |
| F2 0.030 -> 0.018 mm (plant pass 2, final) | 40 % | experimental mattress, extended domain (exit below 20 um) | 1.54 (inside 0.9-2.3) | 3.313 | 0.308 | `FORCE_INSIDE_REPORTED_RANGE_UNVALIDATED` |
| ALT1 0.050 -> 0.025 mm (thinnest product, alternative first pass; 25 um assumed) | 50 % | experimental mattress | 1.49 (inside 0.9-2.3) | 2.256 | 0.315 | |
| ALT2 0.025 -> 0.012 mm (thinnest product, alternative final pass) | 52 % | experimental mattress, extended domain (exit below 20 um and reduction above 50 %) | 6.19 (2.7 x the 2.3 top) | 11.14 | 0.422 | `FORCE_OUTSIDE_REPORTED_RANGE`: NOT CREDIBLE |

- **Force per width.** The case pass gives 0.959 kN/mm, inside the 0.9-2.3 kN/mm reported for
  battery-foil passes [V S3, S4]; the three Hitchcock passes give 0.709, 0.612 and
  0.736 kN/mm, below it; F2 and ALT1 give 1.54 and 1.49 kN/mm, inside it; ALT2 gives
  6.19 kN/mm, 2.7 times its top. The force rises steeply with friction (probe below), so
  "inside the reported range" holds because friction 0.03 was supplied, and says nothing about
  whether the friction is right.
- **Forward slip** of the mattress bite is 0.190 at the case pass and 0.308-0.422 on the
  thinner passes; it carries the flag `FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL`
  (renamed in SPEC17 from `FORWARD_SLIP_IMPLAUSIBLY_LARGE_NO_ELASTIC_STRIP_ZONES`; threshold
  0.15 unchanged). Large forward slip is what a constant Coulomb friction model with a
  no-slip zone gives: one published model computes 5 % to 45 % on a 50 -> 25 um pass and
  describes such values as met in practice (model output) [BT-S3 EX]; mill trials show that
  constant friction over-estimates forward slip and that friction varying through the bite
  repairs it [BT-S5 AB]. Elastic strip zones do not explain it: they are negligible for
  reductions above 10 % [BT-S1 FT]. The slip enters the interface slip
  dissipation, so the pass heating is inflated [D]: at the case pass friction power 47.1 kW/m
  against 40.3 kW/m plastic power, strip exit temperature 333.4 K (+20.3 K) at the strip
  heat share 0.22 (`process.heating.operating`; 390.6 K at the former 0.84); F2, ALT1 and ALT2
  reach 339.2 K, 345.6 K and 346 K (`process.heating.schedule`), all below the 393.15 K limit
  supplied in the demo and below the published 80 C battery coil limit (section 3.12). Since
  SPEC17 the heat-streak rule supports only on an exit temperature above the supplied limit
  (a film ratio below 1 is normal mixed-regime operation, section 6.4), so the inflated
  temperature could raise that hypothesis on a case with a lower limit; in the demo it does
  not reach the limit.
- **The extended roll-bite domain.** `chatter.BitePass.validate` keeps a 20 um floor and a
  50 % reduction limit for the slab and Hitchcock path; the mattress model
  (`foil_bite.py`) accepts an exit gauge down to 8 um (`BITE_FLOOR_M`) and a reduction up to
  65 %. The 8 um is a guard on the strip in the roll gap, not a range the model solves: a
  single sheet of 8 um meets it, and so does a doubled pack of 2 x 4.0 um (one strip of 8 um;
  the doubled pass itself is not modelled); only a single-sheet last pass of 7 or 6 um needs a
  roll gap below it. On this demo mill at the demo friction (0.03) and a 42 % pass the default
  foil model refuses an 8 um exit and its solved range ends near 11 um [TF Part 2.2, run on the
  tool; not a mill value]. The gauge floors by kind of last pass (what the tool builds to,
  covers with a mark and refuses) are a separate table, section 10.1. Probe runs of this project found its solution converged and continuous across 20 um
  and across 50 %, and published foil passes reach 64 % (section 3.1); no source validates it
  there. A bite below 20 um exit gauge carries `EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN`,
  one above 50 % `REDUCTION_ABOVE_50_PERCENT_EXTENDED_BITE_DOMAIN` (both in the row's
  `bite_flags` and in `foil_regime.extended_bite_domain`); each such row also carries an
  `extended_domain_note`. What the numbers are worth: the same experimental model and the same
  missing closed-gap load path as at 30 um, order of magnitude only, and nothing validated.
- **The credibility mark.** A bite in the extended domain below 20 um exit gauge is compared
  with the 0.9-2.3 kN/mm reported for battery-foil passes (the range applies to battery-foil
  passes; it is not a general foil limit). Inside it the row carries
  `bite_credibility: FORCE_INSIDE_REPORTED_RANGE_UNVALIDATED` (the demo's F2 at 18 um: usable,
  still unvalidated); outside it `FORCE_OUTSIDE_REPORTED_RANGE` with
  `bite_force_ratio_to_reported_range` (force over the nearer end of the range; the demo's ALT2
  at 12 um: 2.7). A not-credible row stays in every table, marked, and is excluded from the
  gauge-trend text, the report's direction sentence and its charts (section 3.5). When the
  case pass itself is not credible the result carries `case_bite_credibility`, the flag
  `CASE_BITE_FORCE_OUTSIDE_REPORTED_RANGE_MODEL_NOT_CREDIBLE`, a limitations sentence, and
  every model-based evidence item that rests on the bite is gated: it becomes `NEUTRAL` with
  basis `model not credible` and the note "[NOT CREDIBLE BASIS: ...]", and keeps its verdict
  and weight without the gate in `verdict_without_credibility_gate` and
  `weight_without_credibility_gate` (section 6.1). Below 8 um, or above 65 %, the pass has no bite: its schedule-sweep,
  pass-heating and gauge-trend rows are reported as not derivable with the reason, flag
  `EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR` for the floor; for a case pass also chatter, levers,
  gauge control and the derived shape chain. Bite-free parts still run (section 3.4).
- **Chatter on the thin passes.** F2 is stable over the scanned speed range with bite damping
  (4.67 m/s critical speed without it) and flagged `NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT`; ALT2 is
  stable over the scanned range with and without it. Neither is evidence, ALT2 because its bite
  is not credible.
- **Time simulation.** A very stiff bite can make the time simulation exceed its step limit
  (a 12 um case pass does); the section then reads `FAILED` with the reason instead of
  stopping the diagnosis.
- **Friction.** Probe run for this document on the demo mill (not a demo file): the mattress
  model solves the case pass 0.050 -> 0.030 mm at friction 0.03, 0.035, 0.04 and 0.05 with
  0.959, 1.25, 1.60 and 2.49 kN/mm (the last above the reported range) and rejects it at 0.06
  ("Coulomb shear mu*p reaches 1.38 x the material shear yield K/2 in a slip zone;
  sticking/shear-friction model required ..."); 60 -> 30 um and 50 -> 25 um passes at 170 MPa solve at 0.04 and are rejected at
  0.05. The test `tests/test_band_foil.py` (`NoBiteWidthTests`) pins the rejection of the
  60 -> 30 um pass at 0.05. The tool holds no foil friction value from a read source; the
  demo's 0.03 is supplied. A rejection at the plant's friction is therefore possible; it is
  reported with its reason, not hidden.

Where Hitchcock still solves at foil gauge (S1-S3 here) it carries
`THIN_GAUGE_BELOW_REVIEWED_SLAB_DOMAIN`; its numbers are indicative only and assume an open
gap. Mattress numbers are order of magnitude only (section 10.2).

**The third model: the reduced half-space bite** (`model_options.bite_model:
"half_space"` or `"auto_half_space"`, section 10.3; the foil starting points use the second
since SPEC29 A12). The same passes, the same friction 0.03
[run, `python -m physicroll.benchmarks --bite-comparison` on the demo; pinned in
`tests/test_halfspace_bite_sensitivity.py`]:

| pass | Hitchcock | experimental mattress | reduced half-space | half-space zone structure |
|---|---|---|---|---|
| F1 50 -> 30 um (case pass) | rejected | 0.96 kN/mm, slip 0.190 | 1.37 kN/mm, slip 0.237 | `A F` (at the regime boundary) |
| F2 30 -> 18 um | rejected (below 20 um) | 1.54 kN/mm, slip 0.308 | 3.24 kN/mm, slip 0.367: NOT CREDIBLE | `A B E F` |
| ALT2 25 -> 12 um | rejected | 6.19 kN/mm, slip 0.422: NOT CREDIBLE | 10.13 kN/mm, slip 0.553: NOT CREDIBLE | `A B F` |

On the sheet-like passes S1-S3 the three models agree within 6 to 9 % in force. At foil gauge
the half-space loads are 43 % (30 um) to 111 % (18 um) above the mattress loads and its strip
stiffness 2.6 times higher; with friction 0.03 the 18 um and 12 um loads leave the reported
battery-foil range, and the existing credibility mark says so (`FORCE_OUTSIDE_REPORTED_RANGE`).
With a load exponent in friction of about 3 at these gauges, the 18 um pass would return into
the range at a friction of about 0.027 [computed, SPEC18 prototype]: friction is the larger
unknown, and the spread between the models measures what is not known. The half-space model
is not a validated one: its published reference value is itself not a defined number (section
10.3), and switching would move every foil force, stiffness, slip and heat.

Measured roll force, forward slip and torque of your own passes can narrow the friction:
section 8.5 identifies it from entered pass records with any of the three bite models, reports
which measurement carries the information at these gauges, and applies nothing.

### 3.4 What still runs without a roll bite, and supplying shape inputs

When neither roll-bite model solves the case pass (a rejection, an exit gauge below
8 um or a reduction above 65 %), the width section still evaluates everything that does not need a bite
(`width.shape_chain.parts_without_it`): tension troughs in both spans; coil ridge build-up and
the critical ridge height; positions and spacing analysis; two-tone and grinding pitch; the
Shohet-Townsend window; and the roll thermal steady state and switching events when
`width_model.bite_heat_per_width_w_m` and the roll heat fraction are supplied (otherwise
`thermal_steady` is not assessable, flag `WIDTH_THERMAL_NOT_ASSESSABLE_NO_BITE_HEAT`). An
incoming ridge's exit height then comes from the proportional-transfer estimate
`dh = (h/H)*dH` (the dominant-tension-feedback limit of the transfer of section 7.2; an
estimate, not a bound [D]; flag `RIDGE_EXIT_HEIGHT_FROM_PROPORTIONAL_LIMIT_NO_BITE`).

The strip-shape chain (thickness transfer, flatness, band states, onset heights, the case-pass
gauge-trend row, ridge flatness in the pass) needs the strip stiffness per width `Q`, the
exit-tension force sensitivity per width `N_x'` and the bite half-length `a`. Without them
`width.shape_chain.status` is `NOT_ASSESSABLE` with the bite error as the reason, flag
`WIDTH_SHAPE_CHAIN_NOT_ASSESSABLE_NO_BITE`, and each part is individually not assessable.
Hypothesis rules that use a model band then give `NEUTRAL` with basis
`model not assessable`, never a contradiction; a coil-ridge result from the proportional
estimate supports only weakly and never contradicts.

**`width_model.shape_inputs`** (optional, `null` = derive from the bite):
`{strip_stiffness_per_width_pa (> 0), exit_tension_force_sensitivity_per_width_m (0 to 1),
bite_half_length_m (> 0, at most 0.1), provenance (non-empty text)}`, from a plant foil model.
A sensitivity of 0 means no exit-tension feedback (the compliance-only limit): the feedback
stiffness is 0, the with-feedback level equals the compliance-only level exactly, no band is
saturated, `tension_feedback_applied` stays true and the reasons say "Supplied exit-tension
force sensitivity is zero: no feedback"; a negative value is rejected. (A derived bite gives a
positive sensitivity even at zero exit tension in probes of both bite models.)
They take precedence over a derived bite for the case pass only (other schedule passes use
their own bite), set the flag `SHAPE_INPUTS_SUPPLIED`, and the report says "Strip-shape chain
from SUPPLIED shape inputs (not verified by the tool)" with the provenance. The incoming-ridge
transfer still needs the bite's entry-thickness force sensitivity, which `shape_inputs` does
not carry, so without a bite it uses the proportional estimate. For orientation, the demo's
derived case-pass values (mattress bite, `width.inputs_used`): `Q` = 7.39e10 Pa,
`N_x'` = 6.31e-3 m, `a` = 1.19 mm.

### 3.5 What the model says about "worse at thinner gauge" in foil

Source: `artifacts/band_diagnosis/battery-foil-demo.result.json`, `width.gauge_trend`. As in
section 7.3, the demo's steady stripe (2.96 um at 0.6225 m, isolated; strip heat share
0.22, section 3.12) is carried through every schedule pass with that pass's own bite and
tension; a smooth Gaussian reference stripe (half-peak width 0.1 m) is evaluated alongside. This
holds the case-pass stripe unchanged on every pass (the question "what does the same roll
stripe do at each gauge"); the stripe each pass would itself produce is a different question,
answered below and in section 3.12. S1-S3 are the assumed stock route, F1 is the plant's first
pass (the case pass), F2 the plant's final pass (extended domain, force inside the reported
range, unvalidated), ALT1 and ALT2 the thinnest product's alternative route 50 -> 25 -> 12 um;
ALT2's bite is NOT CREDIBLE (force 2.7 times the top of the range reported for battery-foil
passes, section 3.3). The rows are listed in schedule order; the trend statements order them by
exit gauge and leave ALT2 out.

| pass | exit gauge [um] | exit tension [MPa] | rigid bound [I] | compliance only [I] | linear feedback [I] | feedback stiffness per width [Pa] (x `Q`) | in-mill state | after release | stripe / in-mill onset |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 135 | 35 | 2192 | 1746 | 131.8 | 6.82e11 (286) | MANIFEST (buckles) | manifest | 2.51 |
| S2 | 85 | 37 | 3481 | 2478 | 95.51 | 1.39e12 (171) | MANIFEST (buckles) | manifest | 1.73 |
| S3 | 50 | 39 | 5917 | 3375 | 63.74 | 3.53e12 (164) | MANIFEST (buckles) | manifest | 1.12 |
| F1 (case) | 30 | 40 | 9862 | 3128 | 25.13 | 1.47e13 (199) | latent | manifest | 0.434 |
| F2 (extended, unvalidated) | 18 | 42 | 1.644e+04 | 2082 | 10.06 | 6.09e13 (243) | latent | manifest | 0.169 |
| ALT1 | 25 | 40 | 1.183e+04 | 2669 | 15.53 | 2.97e13 (234) | latent | manifest | 0.273 |
| ALT2 (NOT CREDIBLE) | 12 | 42 | 2.466e+04 | 296.7 | 0.779 | 1.40e15 (386) | below reporting threshold | below reporting threshold | - |

| pass | in-mill onset, model stripe [um] | in-mill onset, Gaussian [um] | after-release onset, model stripe [um] | after-release onset, Gaussian [um] | reporting onset (2 I), model stripe [um] |
|---|---|---|---|---|---|
| S1 | 1.18 | 1.11 | 0.0456 (upper bound) | 0.0415 (upper bound) | 0.045 |
| S2 | 1.71 | 1.58 | 0.063 (upper bound) | 0.0573 (upper bound) | 0.0622 |
| S3 | 2.64 | 2.45 | 0.0945 (upper bound) | 0.086 (upper bound) | 0.0934 |
| F1 | 6.81 | 6.3 | 0.239 (upper bound) | 0.218 (upper bound) | 0.237 |
| F2 | 17.5 | 16.2 | 0.59 (upper bound) | 0.537 (upper bound) | 0.59 |
| ALT1 | 10.8 | 10.1 | 0.387 (upper bound) | 0.352 (upper bound) | 0.383 |
| ALT2 (NOT CREDIBLE) | not reached within the 50 um scan | not reached within the 50 um scan | 7.6 (upper bound) | 6.91 (upper bound) | 7.6 |

The bite-free thresholds per pass, all from `width.gauge_trend.rows`: every row carries the
flatness dead band (`shohet_townsend_half_width_i_units`), the critical coil ridge height, and,
for a foil-regime case or a schedule with a pass without a roll bite, the trough onset and
roller-wrinkle thresholds of both spans with that pass's gauges and tensions
(`trough_critical_lateral_stress_{exit,entry}_span_pa`,
`roller_wrinkle_critical_lateral_stress_{exit,entry}_span_pa`; the same
`strip_shape.tension_trough_screen` call as the case-pass `troughs` section, deflector radius
0.125 m; the exit-span trough value equals the row's `trough_critical_lateral_stress_pa`).
They need no bite, so the credibility mark does not apply to them: ALT2's thresholds stand.

| pass | exit gauge [um] | dead-band half-width [I] | critical ridge height [um] | trough onset lateral stress, exit / entry span [kPa] | roller-wrinkle threshold, exit / entry span [MPa] |
|---|---|---|---|---|---|
| S1 | 135 | 0.271 | 0.694 | -135 / -241 | -46.2 / -89.1 |
| S2 | 85 | 0.115 | 0.437 | -87.6 / -129 | -29.1 / -46.2 |
| S3 | 50 | 0.0428 | 0.257 | -52.9 / -84 | -17.1 / -29.1 |
| F1 | 30 | 0.0165 | 0.154 | -32.2 / -50.1 | -10.3 / -17.1 |
| F2 | 18 | 0.00639 | 0.0926 | -19.8 / -31.3 | -6.17 / -10.3 |
| ALT1 | 25 | 0.0118 | 0.129 | -26.8 / -50.1 | -8.56 / -17.1 |
| ALT2 | 12 | 0.00301 | 0.0617 | -13.2 / -26.1 | -4.11 / -8.56 |

The result states the trend in `width.gauge_trend.bite_free_text`, ordered by exit gauge
(S1, S2, S3, F1, ALT1, F2, ALT2): "Bite-free thresholds (no roll bite needed), thickest to thinnest pass, S1 0.260->0.135 mm (assumed stock route) (135 um) to ALT2 0.025->0.012 mm (thinnest product, alternative final pass) (12 um): flatness dead band half-width 0.271 -> 0.00301 I-units (x0.011, falls on every pass); critical coil ridge height 0.694 -> 0.0617 um (x0.089, falls on every pass); trough onset lateral stress, exit span -135 -> -13.2 kPa (x0.097, in magnitude falls on every pass); trough onset lateral stress, entry span -241 -> -26.1 kPa (x0.11, in magnitude not monotonic); roller-wrinkle threshold, exit span -46.2 -> -4.11 MPa (x0.089, in magnitude falls on every pass); roller-wrinkle threshold, entry span -89.1 -> -8.56 MPa (x0.096, in magnitude not monotonic)." The entry-span values are not monotonic because, ordered
by exit gauge, the rows interleave two routes: ALT1 (entry 50 um) lies between F1 and F2
(entry 30 um).

**The model does not reproduce "worse at thinner gauge" through cooling stripes buckling in
the mill.** Ordered by exit gauge over the credible rows, the same 2.96 um roll stripe gives
132, 95.5, 63.7, 25.1, 15.5, 10.1 I-units with the exit-tension feedback at 135, 85, 50, 30, 25 and 18 um; its in-mill onset
height rises 1.18 -> 1.71 -> 2.64 -> 6.81 -> 10.8 -> 17.5 um (Gaussian reference 1.11 -> 16.2 um). At the measured heat partition
(section 3.12) the stripe is large enough to **buckle in the mill on the three assumed stock
passes S1, S2, S3** (stripe / onset 2.51, 1.73, 1.12) and stays **hidden under tension on the
plant's passes F1, ALT1, F2** (0.434, 0.273, 0.169); it is visible after release on all six. (At the
old strip share 0.84 and 2 kW/m2K the stripe was 0.959 um and hidden on all six.) The result's text
(`width.gauge_trend.text`) ends: "Not credible (excluded from the trend): ALT2 0.025->0.012 mm (thinnest product, alternative final pass) (extended-domain bite force 6.19 kN/mm, x2.7 the nearer end of the 0.9-2.3 kN/mm reported for battery-foil passes)." The report's direction sentence says: "the in-mill onset stripe height rises from 1.18 µm to 17.5 µm (x15, on every pass), and the after-release onset rises from ≤ 0.0456 µm to ≤ 0.59 µm (x13, on every pass; reporting-threshold upper bounds); thinner is less sensitive for this mechanism in the model." The 18 um point is an
extended-domain bite (force inside the reported range, unvalidated); the 12 um point is not
usable at all.

**Two questions, two answers.** The table above holds the case-pass stripe on every pass. The
stripe each pass would itself produce scales with that pass's bite heat (same spray, same
partly blocked nozzle, steady state; `width.thermal_sensitivity.per_pass`): at the case share it
would buckle in the mill on S1, S2, S3 (stripe / onset 6, 2.26, 1.4) and stay latent on
F1, ALT1, F2 (0.434, 0.364, 0.1); at share 0.84 with the same
spray coefficient it would already be 1.23 on S1. Both answers
assume the steady state: from a healthy header the stripe needs 116 s to reach 50 % and
551 s to reach 90 % of its steady height (`width.thermal_sensitivity.steady_build_up`), so a pass must
last about ten minutes for the steady numbers to apply; shorter passes carry less. In one
sentence: in this model a partly blocked nozzle gives a stripe that shows in the mill on the
thick stock passes but stays hidden under tension on the plant's 30, 25 and 18 um passes, so a
foil band of this kind is expected after tension release, and thinner foil hides it better in
the mill. That rests on the pointwise tension feedback: the second estimate of it (section 7.14)
can put the same stripe above its onset, and since SPEC29 A12 the state of such a foil band reads
"undecided" and counts for no source of marks.

Why, in the model [D, from the transfer of section 7.2]: the exit-tension feedback stiffness
per width `N_x'*E_strip*xi/h_exit` grows as the gauge falls, from 6.82e11 Pa at S1 to 1.47e13 Pa
at F1 and 6.09e13 Pa at F2 (x89 from S1 to F2) while the gauge falls x7.5. A locally
over-rolled fibre loses exit tension, which raises the local roll force and flattens the roll
bump; at foil gauge this effect wins, so the elongation a given stripe leaves falls with
gauge, although the rigid bound rises x7.5 from S1 to F2 and the compliance-only level is not
monotonic (3375 at S3, 3128 at F1, 2082 at F2). For a broad stripe the in-mill onset needs the
residual compression to exceed the mill tension (35-42 MPa here), so it is reached at ever
larger stripes. At sheet gauge (section 7.3) the same feedback made the elongation nearly
gauge-independent; at foil gauge it makes it fall.

What the model does make easier at thinner gauge:

- **Bands that appear after tension release.** On every credible foil pass any stripe large
  enough to be reported (2 I-units) already buckles once tension is released: the
  after-release onsets 0.0456, 0.063, 0.0945, 0.239, 0.387 and 0.59 um coincide with the
  reporting onsets and are upper bounds set by the 2 I-unit threshold. They rise in
  micrometres only because a stripe gives fewer I-units per micrometre at thinner gauge; read
  them as "every reported band is visible on the coil, at the slitter or on the table", not as
  a falling trend. (At sheet gauge the same onsets fell with gauge, section 7.3; across the
  foil passes they do not.) On a table the dead load changes this at sheet gauge and not at
  foil gauge (SPEC19 finding 4; the opt-in estimate of section 7.13): with the demos' profiles
  a band below about 2.2 I-units of peak lies flat on a table under its own weight for the
  0.21 mm sheet demo, against about 0.75 I-units for the 30 um battery-foil profile, so at foil
  gauge a reportable band (2 I-units) still lifts. "Lies flat on a table" is not "no defect":
  the length difference is still there and may show when the sheet is hung or slit.
- **The flatness dead band** half-width falls from 0.271 to 0.115 to 0.0428 to 0.0165 I-units
  at 30 um, 0.0118 at 25 um, 0.00639 at 18 um and 0.00301 at 12 um: a relative crown change
  that lateral flow absorbs in thicker strip shows as flatness in foil.
- **The critical coil ridge height** falls in proportion to gauge, 0.694 -> 0.437 -> 0.257 ->
  0.154 um, and to 0.129 um at 25 um, 0.0926 um at the plant's 18 um final pass and 0.0617 um at
  12 um (they need no bite).
- **The trough onset lateral stress** falls with gauge (it scales as the gauge times the
  square root of the span tension, section 7.2), -135 -> -87.6 -> -52.9 -> -32.2 kPa, to
  -19.8 kPa at 18 um and -13.2 kPa at 12 um, and the roller-wrinkle threshold falls in
  proportion to gauge, -46.2 MPa at 135 um to -10.3 MPa at 30 um, -6.17 MPa at 18 um and
  -4.11 MPa at 12 um (at the case pass the result gives -17.1 MPa on the entry span, 50 um, and
  -10.3 MPa on the exit span, 30 um; `width.troughs`).
- **Outside the model: tension lines**, which the literature reports for battery foil below
  about 30 um [V S28] (below 15 um in another source [V S27]; "below 15 um" in the excerpt of a
  trade report of a producer talk, catalogue source BF-S21), more visible at low tension: the
  plant's final pass (17-19 um, down to 12 um) is inside that range.

What this implies for where to look first on the mill (a screening order, not a diagnosis):
if your bands get worse as the gauge thins, a cooling stripe that buckles **in the mill** is
not the first candidate in this model, because a given stripe is hidden more, not less, at
thinner gauge (at the measured heat partition it shows in the mill on the thick stock passes
and not on the foil passes). This rests on the pointwise exit-tension feedback: the
independent width-coupling kernel of section 7.14 gives only 0.10 of it at the battery-foil
case pass, and the steady band would then read about nine times larger. The thin-gauge-sensitive candidates are bands seen only after tension
release (a thermal stripe can be one of them), tension troughs and creases in the spans and
at the ironing roll, coil ridges, a crown change outside the shrinking dead band, and tension
lines. The first observations to take are therefore: is the band visible in the mill or only
after tension release (compare the online shapemeter with the offline sag of a sample), and
does it fade above some exit tension (step the exit tension); then the ironing-roll,
blow-off, wiper and speed tests of section 3.8. Note that the rule weights for
`worse_at_thinner_gauge` are inherited from sheet gauge: "true" still supports the nozzle and
zone hypotheses weakly although the foil model trend runs the other way (section 14).
The trough and roller-wrinkle thresholds come from isolated-span formulas: for aluminium
and copper foil below 25 um and wider than 0.6-1 m, wrinkles needed about 15 times the
predicted roller misalignment [SS-S55 EX], so at foil gauge these thresholds are
conservative screening values (key `wide_foil_note` on each span of `width.troughs` below
100 um, printed under the trough table; SPEC17 X12).
A roller alignment survey (`width_model.span_alignment`, misalignment in mm/m, taper from the
roller grinding report) gives the lateral stress that misalignment and taper put into each
span (section 7.2; SPEC19 package 12); at foil gauge the same factor 15 is quoted beside the
critical misalignments and not applied, and a computed stress that reaches the trough
threshold counts only as weak support.

**A second band source: a friction or oil-film stripe** (section 7.8). The bite report argues
that a local friction difference at one width position grows as gauge falls. With the existing
models that holds for the load exponent in friction (0.64 at 135 um to 2.16 at 18 um in the
battery demo) and for the compliance-only level (55 to 566 I-units per 1 % friction), and not
with the exit-tension feedback (2.7 to 4.4 I-units per 1 %, no trend). So whether this source
explains "worse at thinner gauge" depends on the feedback, the least supported element of the
shape chain; the screen changes no score.

**A hot roll stripe at foil gauge: three parts, two signs** (SPEC19 package 2, section 7.11).
With `width_model.local_coupling` the battery-foil demo shows what the stripe of the weak
nozzle does besides growing the roll: roll growth +25.1 I-units (loose), the thinner oil film
-3.7 (tight; -7.5 with the inlet weight 1), the softer metal +0.57, the strip temperature +4.1
read while hot; mechanical net +21.9 (+18.2 with weight 1), loose either way. Twenty seconds
after zone 18-19 closes the parts are +18.0, -10.0 (-19.7), +1.5 and +11.0, and the net is
+9.5 at weight 0.5 but -0.2 (below the reporting threshold) at weight 1: in the first tens of
seconds the sign depends on an input nobody has measured. Every part rests on the exit-tension
feedback (compliance only the film part is -463 I-units against -3.7) and the film part on a
friction slope with no support in data. The terms are reported beside the band; they change no
score and no band state.

### 3.6 The wrinkle rule of thumb

"At 20 MPa tension, flatness worse than 30 I-units necessarily wrinkles" [V S27]. The
model's in-mill rule (section 7.2) asks whether the net compression of a band exceeds its
buckling stress; for a broad band at foil gauge the buckling stress is a few kPa, so the
condition is that the residual compression `E*I*1e-5` exceeds the tension: 3e-4 x 70 GPa =
21 MPa at 30 I-units, the same condition as the rule of thumb [D]. The model differs in that
tension beside a compressed zone stabilises it (Rayleigh quotient) and the buckling stress
depends on the band width. The result evaluates
`wrinkle_onset_i_units = 1e5 * exit_tension / E_strip` [D] beside the largest model band
(`foil_regime.wrinkle_rule`). Demo: 57.1 I-units at 40 MPa exit tension; the largest model
band (steady stripe, linear feedback) is 25.1 I-units, below it, consistent with that band
being hidden under tension.

### 3.7 Foil band vocabulary and the hypotheses it maps to

The mapping of each term to a hypothesis is this project's reading [D]; the descriptions are
from the sources given.

| term | what the sources describe | hypothesis in the tool |
|---|---|---|
| hot spot / local loose band (起鼓) | local roll expansion; a blocked nozzle or low coolant pressure; debris in the roll wiper; a wide coil run after a narrow one without a backup-roll change; ironing-roll shape or pressure; excess forward slip [V S25] | by cause: `nozzle_thermal_stripe` or `cooling_zone_switching_transient` (roll expansion, nozzle, coolant pressure); `roll_surface_band` (wiper debris, wide after narrow); `tension_troughs_or_creases` (ironing roll); excess forward slip has no hypothesis |
| tension lines (张力线) | parallel lengthwise stripes at 5-20 mm pitch, wider and more visible at low tension, vanishing above a threshold tension, worse at thinner gauge; remedies: more front tension (risks ridging), higher roll roughness, ironing-roll pressure per side, reduced or redirected exit air blow-off [V S27, S28]; a typical battery-foil flatness defect [V S5] | `foil_tension_lines` (rule-based, no physical model) |
| mill lines / gloss bands (色差) | backup-roll lines printed onto the work roll; wiper debris; roughness non-uniformity; rolling wide after narrow; mainly in finishing passes [V S25, S17] | `roll_surface_band` (backup-roll lines, wiper, wide after narrow); `heat_streak_or_film_variation` (roughness non-uniformity) |
| ridge marks (板型棱印) | a typical battery-foil flatness defect, listed with tension lines [V S5] | `incoming_ridge_coil_buildup` (ridges that build up in the coil) |
| EAFA heat stripes | straight to snaking grey stripes from temperature or flatness differences across the width or a locally overheated roll [V S26] | `nozzle_thermal_stripe`, `cooling_zone_switching_transient`, `heat_streak_or_film_variation` |
| EAFA rolling stripes | gloss side only, constant along the coil, from local work-roll wear [V S26] | `roll_surface_band` |
| EAFA grooves | sharp flatness deviations in the rolling direction [V S26] | no dedicated hypothesis; the model's thermal stripes are smooth, so a sharp groove points away from them; nearest are `roll_surface_band` and `grinding_feed_marks` |
| creasing | possible at any exit gauge below 50 um; from a local loose band, ironing-roll pressure imbalance or misalignment, low rewind tension [V S25] | `tension_troughs_or_creases` |
| friction or oil-film band | in foil the oil film is comparable to the roughness (film ratio 1.76 at 40 m/s falling to 0.22 at 5 m/s in Sutcliffe's case [V S11]), so a cross-width difference in roughness or oil film gives a flatness band without a roll bump; it tracks speed changes [V S17 for the roughness cause; mechanism D] | `heat_streak_or_film_variation` |

**Tension lines: no established model; one candidate pitch is reported** (SPEC17 G12, X16).
Entrained-air corrugation in winding has the same remedies and the same thin-gauge trend as
foil tension lines [SS-S53 EX, SS-S66 EX], so the shell-buckling wavelength of a wound lap or
of the strip on a roller is a candidate pitch: `2*pi*sqrt(R*t)/(12*(1 - nu^2))^(1/4)`, about
`3.47*sqrt(R*t)` for nu = 0.33 (quoted from memory in the shape report; re-derived in SPEC17
from the axisymmetric buckling of a thin cylindrical shell, `D*w'''' + N*w'' + (E*t/R^2)*w = 0`,
least `N` at `k^4 = 12*(1-nu^2)/(R^2*t^2)`; its critical stress is the roller-wrinkle value
the tool already uses). `foil_tension_lines` reports it per radius of the case (deflector
roll, coil inner and outer radius, exit coil) in `model_prediction.candidate_shell_buckling_
pitch`; in the battery demo (30 um) it gives 6.7 mm at the 0.125 m deflector roll, 7.4 mm and
14.7 mm at the coil radii, 12.8 mm at the exit coil. **It is a candidate, not evidence**: almost
any foil coil gives a pitch inside the published 5-20 mm, so a match proves nothing. What it
offers is a ruler test: measure the pitch at two coil radii and two gauges; this candidate
predicts a pitch proportional to sqrt(radius x gauge). No onset condition and no air-film model
(G9, G10); the rule set and its weights are unchanged.

### 3.8 Which observations to record at foil gauge, and why each discriminates

The six foil fields are optional nullable booleans in schema v2 (absent = `null`; v2 files
written before them still load; a v1 case may not carry them). The rules quoted are those of
`physicroll/band_width.py` (section 6.2); "S" supports, "C" contradicts.

| observation (field) | how to take it | what it separates |
|---|---|---|
| visible in the mill or only after tension release (`visible_only_after_tension_release`, `appearance`) | look at the strip in the mill and at the coil, slitter or inspection table; compare the online shapemeter with the offline sag of a sample laid flat (examples of offline requirements: sag at most 4 mm over a 2 m span [V S5]; 8-10 I-units achieved at 1500 m/min [V S17]) | the most informative foil observation in the model: in the foil demo every reported model band is hidden in the mill and visible after release. "Only after release" true supports the nozzle and zone hypotheses (moderate, when the model band is latent in the mill and manifest after release), the ridge and profile hypotheses (weak) |
| does the band fade above some exit tension (`worse_at_lower_tension`) | step the exit tension and note the tension at which the bands fade | true: S strong `foil_tension_lines`, C weak `tension_troughs_or_creases` (troughs need tension); false: C strong `foil_tension_lines`. Not specific: a latent thermal stripe's in-mill onset also falls with tension (section 14) |
| ironing-roll pressure (`changes_with_ironing_roll_pressure`) | change the pressure per side, one side at a time | true: S moderate `foil_tension_lines` and `tension_troughs_or_creases` |
| exit air blow-off (`changes_with_exit_air_blowoff`) | reduce or redirect the blow-off, alone | true: S moderate `foil_tension_lines`; NEUTRAL for the friction / oil-film band |
| roll wiper cleaning (`changes_after_roll_wiper_cleaning`) | clean the wipers and watch the bands | true: S strong `roll_surface_band` (wiper debris), C weak `nozzle_thermal_stripe`; false: C weak `roll_surface_band` |
| does it track speed changes (`tracks_speed_changes`) | note whether the band appears, moves or fades when the mill speed changes | true: S strong `heat_streak_or_film_variation` (friction or oil-film band); false: C weak for it; NEUTRAL for the nozzle hypothesis (a thermal stripe follows the heat input slowly) |
| did a wider coil follow a narrower one (`appeared_after_narrower_coil`) | check the rolling sequence before the bands started | true: S strong `roll_surface_band` (wide after narrow, without a backup-roll change) |
| band spacing (`band_spacing_m`, or the observed positions) | measure the distance between neighbouring fine lines | regular 5-20 mm (the published pitch [BF-S21, excerpt]; a stated `band_spacing_m` counts as regular): S strong `foil_tension_lines`; 3-30 mm or irregular: S weak; above 60 mm: C weak for it; also tested against the nozzle, zone and trough pitches |
| disappears after a backup-roll change (`disappears_after_backup_roll_change`) | note whether the bands go with a backup-roll change | true: S moderate `roll_surface_band` (backup-roll lines printed through the work roll) and then "positions stay after a work-roll change" counts only as a weak contradiction |

The existing lengthwise observations of section 5.1 (positions on consecutive coils, work-roll
change, zone switching, duration) keep their weight at foil gauge. For a lengthwise case with
an exit gauge below 100 um `recommended_next_measurements` adds one line per foil observation
still `null` (step the exit tension; ironing-roll pressure and blow-off one at a time; clean
the wipers; speed changes; wide after narrow) and always the online / offline comparison.

### 3.9 The battery-foil demo

(The roll stack of section 7.16 is not in this demo: its foil block carries
`foil_regime.kiss_onset_basis` and `foil_regime.roll_kiss` not supplied. The mill-data demo of
section 3.13 is this demo with the mill limits and the roll stack.)

`scenarios/band_diagnosis_battery_foil.json` (`synthetic: true`; its `provenance` gives the
reasoning for every input). The route is the plant's (plant statements: 50 um input, two
single-sheet passes, final usually 17-19 um, down to 12 um; intermediate gauge, alloy and
temper not stated); the intermediates 30 um and 25 um and the stock route down to 50 um are
assumed, and every mill and material number is synthetic. Mill: single-stand four-high foil
mill, work roll 0.27 m diameter, backup roll 0.75 m, barrel 1.5 m, strip 1.2 m centred;
half-stack masses 1100 / 9000 kg, work-backup contact 2.0e10 N/m, housing 6.0e9 N/m (planner
estimates scaled from the sheet demo mill [D]); 3 m spans. Schedule: S1-S3
0.26 -> 0.135 -> 0.085 -> 0.050 mm at 9.5, 10.5 and 11.5 m/s (assumed stock route), F1
0.050 -> 0.030 mm at 13 m/s and F2 0.030 -> 0.018 mm at 10 m/s (the plant's two passes), and the
thinnest product's alternative route ALT1 0.050 -> 0.025 mm at 13 m/s (50 %, 25 um assumed) and
ALT2 0.025 -> 0.012 mm at 10 m/s (52 %). The speeds follow the published practice of section 3.1:
final single-sheet passes 600 m/min (inside 450-650 m/min), earlier passes 570-780 m/min (inside
550-1000 m/min). Case pass F1, tensions 35 / 40 MPa, supplied flow stress 175 MPa, friction 0.03
on every pass, `bite_model: auto`. Flow stress 150-185 MPa along the schedule (no hardening law):
180 MPa on F2 (18 um) and 185 MPa on ALT2 (12 um) lie inside the ranges of the standard
proposal 1235-H18 (175-220 MPa at 18 um, at least 180 MPa at 12 um), so they were kept;
the plant has not stated the alloy and temper, so `material.alloy` AA1235 and temper H18 are
the literature proposal to confirm (`material.alloy_temper_stated: false`). `material.product:
"battery_collector_foil"` (section 3.1); `material.final_pass_doubled: false` (plant
statement). Neat-oil spray header of 28 nozzles at 52 mm
pitch, mean spray coefficient 3.4 kW/m2K (the middle of the SIMULATED 2.5-4.3 kW/m2K for
kerosene on a work roll [PT-T18], read as an excerpt of a garbled mirror; 2 kW/m2K before
SPEC14); oil 1.6 mPa s, work-roll Rq 0.15 um, strip Rq 0.2 um. Strip heat share
0.22 (each work roll 0.39): the middle of the only measured foil-mill partition, strip
0.11-0.33 [PT-T16], read as an ABSTRACT only and a net balance (0.84 before SPEC14, as in the
sheet demo). `model_options.thermal_sensitivity: "full"` keeps the old values as rows of the
sensitivity block (section 3.12).

Planted causes: nozzle 11 (0.62 m) partly blocked at flow level 0.45, and a 20 s closure of
the zone valve of nozzles 18-19. Observations were generated from the model itself at the
case pass F1: positions 0.623 and 0.988 m (the model steady stripe and event stripe peaks),
continuity both, intermittent duration 310 s (the model's after-release visible time at the
moved heat partition, rounded to 10 s; 80 s before), loose / buckle, visible only after tension
release, positions repeat across coils and do not move after a work-roll change, change with
zone switching, do not change after roll wiper cleaning, do not track speed changes; the final
pass is rolled single-sheet (`material.final_pass_doubled: false`, plant statement);
`worse_at_thinner_gauge` and `worse_at_lower_tension` are left `null` (the model gauge trend
does not reproduce the first, and the second does not separate tension lines from a latent
stripe).

Results (`artifacts/band_diagnosis/battery-foil-demo.result.json`): bite heat 87.4 kW/m at
the case pass; healthy thermal crown 8.96 um (9.63 um with the actual header); one steady
stripe, peak 2.96 um at 0.6225 m, half-peak width 0.18 m, next to nozzle 11; 25.1 I-units
with the feedback (not saturated), 3.12e+03 compliance only, 8304 rigid bound; hidden under mill
tension (utilisation 0) and visible after release (utilisation 6269); in-mill onset 6.81 um,
after-release onset 0.239 um (reporting-limited). The whole-sheet released indicator reads
`GLOBAL_BUCKLE_AFTER_RELEASE` (utilisation 1.894e+04) for this 25.1 I-unit band. The valve event:
local spray coefficient 4293 -> 2171 W/m2K, net surface flux change 2.289e+04 W/m2, initial growth
0.145 um/s analytic against 0.12 um/s simulated; peak 2.12 um at the monitor (1.01 m)
after 20 s (stripe peak 2.33 um at 0.9875 m), 21 I-units, hidden in the mill and visible
after release; the in-mill threshold (5.89 um) is never reached; the after-release threshold
(0.206 um, reporting-limited) is crossed 1.62 s after the valve closes and the band stays
visible after release for 311 s (band life 315 s): a 20 s valve closure leaves a band for
about five minutes. Troughs: wavelength 0.161 m (entry span) and 0.12 m (exit span); thresholds
only, the lateral compressive stress is not supplied. Chatter is flagged
`CHATTER_NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT`: with bite damping (beta 0.5) the case pass is
stable over the whole scanned speed range; without it the critical speed is 6.36 m/s against
13 m/s operating, and the onset frequency 2133 Hz lies above the 849 Hz span-wave limit of the
3 m spans. Energy residuals: steady 1.1e-9, events 7.8e-14.

| rank | hypothesis | standing | score (before SPEC12 stage B) |
|---|---|---|---|
| 1 | `nozzle_thermal_stripe` | CONSISTENT_LEADING | 19 (19) |
| 2 | `cooling_zone_switching_transient` | CONSISTENT | 16 (16) |
| 3 | `profile_flatness_mismatch` | CONSISTENT | 5 (5) |
| 4 | `tension_troughs_or_creases` | CONSISTENT | 4 (4) |
| 5 | `heat_streak_or_film_variation` | CONSISTENT | 3 (4; 4 before SPEC17) |
| 6 | `incoming_ridge_coil_buildup` | CONSISTENT | 1 (1) |
| 7 | `oil_carryover_drips_or_stain` | CONSISTENT | 1 (1) |
| 8 | `coil_or_mandrel_locked_marks` | NOT_ASSESSABLE | 0 (0) |
| 9 | `foil_tension_lines` | WEAKENED | 0 (-1) |
| 10-20 | `grinding_feed_marks`, `roll_surface_band` and the nine other transverse hypotheses | CONTRADICTED | -3 to -9 (unchanged) |

Both planted causes come first and second. The nozzle hypothesis matches the position
0.623 m and the zone hypothesis 0.988 m; the gap 0.365 m is 7 nozzle pitches. Also consistent:
the profile / flatness mismatch scores 5 from the orientation, the loose / buckle appearance
and "visible only after tension release"; the heat-streak hypothesis scores 3 from the
orientation, the continuity and the film ratio 0.38 (inside 0.3-3), less two weak
contradictions (positions repeat, does not track speed changes); the tribology regime item is
`NEUTRAL` since SPEC17 (score 4 before, film ratio 0.551 with the former inlet angle,
section 8.1); tension troughs score 4 from
the orientation, the continuity and the exit gauge below 50 um (weak, counted because the
continuity supports): the 365 mm gap lies at 2.27 x the entry-span and 3.03 x the exit-span
trough wavelength, outside the 0.5-2 band, so it gives no spacing support.
`foil_tension_lines` is weakened by the 365 mm spacing (C weak under the revised rule of
section 6.2, moderate before; hence 0 instead of -1) and the loose / buckle appearance (C weak),
and its gauge support is gated (section 6.1). `roll_surface_band` is contradicted strongly by
"positions do not change after a work-roll change". Adding the alternative route and the
product did not change any other score.

**Shapemeter** (`measurement.shapemeter`, section 7.6; 24 synthetic zones of 52 mm): the
loose band would show 24.49 of its 25.09 I-units in zone 9 (97.6 %), the tight edges almost all
of theirs; the event's two tight side bands would probably not show (1.83 of 3.51 I-units); the
nozzle-pattern ripple reads at most 0.53. No flatness controller is modelled.

**Product check** (`product_check`, section 3.1): alloy designation used `1235`, temper H18;
no flag. The final passes are F2 (the last pass of the plant's route) and ALT2 (the thinnest);
both are inside every published span checked (final gauge, per-pass and final-pass reduction,
final-pass entry gauge, exit speed, rolled mode, single-sheet final gauge, alloy and temper
against the grade-table row of the pass's exit-gauge band (H18 and H19 both consistent), mean
flow stress as an indicator against that row: standard minimum to the top of the typical
producer range). The case pass, F1 and ALT1
are inside too; S1-S3 read `BELOW_PUBLISHED_RANGE` for the flow-stress indicator only (150-168 MPa
against the finished-foil span; an indicator, and no flag, because they are neither the case
pass nor a final pass). Nearest published passes: for the case pass 59 -> 30 um [BF-S14,
excerpt], 50 -> 25 um [BF-S15, full text] and 55 -> 25 um [BF-S12, excerpt]; for the final pass
(ALT2) 25 -> 12 um [BF-S12, excerpt], the doubled 24x2 -> 12x2 um [BF-S17, trade page] and
26 -> 13 um [BF-S12, excerpt]. The check is evidence-neutral: it changes no score.

**Material selection** (`material_selection`, section 3.1): final pass ALT2 at 12 um in the
>10–13 um band, case pass in the >20–30 um band; standard proposal
1235-H18 (180 MPa, the standard minimum; evidence medium),
high-strength proposal 1100-H18 (250 MPa; evidence medium); the other route end F2
(18 um) has standard 1235-H18 (210 MPa, evidence vendor-level) and high-strength 1100-H18
(220 MPa, evidence WEAK: fallback rule). The case's AA1235-H18 is the usual standard choice
(alloy `USUAL_CHOICE`, temper `CONSISTENT`); flow stresses: F2
`BETWEEN_STANDARD_MINIMUM_AND_TYPICAL_RANGE`, ALT2 `AT_OR_ABOVE_STANDARD_MINIMUM_NO_TYPICAL_PUBLISHED`, F1 (the case pass) and ALT1 `INSIDE_TYPICAL_RANGE` (>20-30 um band),
S1-S3 outside every published band; yield stress 165 MPa `INSIDE_RANGE`
of the assumed proof-strength range. Flag `MATERIAL_NOT_STATED_LITERATURE_PROPOSAL_SHOWN` (the plant has not stated the
material). It changes no number and no score.

What the demo shows the tool cannot say: the 18 um final pass F2 has a bite only in the
extended domain (force inside the reported range, unvalidated); the 12 um ALT2 bite is NOT
CREDIBLE (6.19 kN/mm, 2.7 times the top of the reported range) and is kept out of the trend
statements, while its bite-free thresholds stand; the 30 um case pass lies below every reported
closed-gap onset (`BELOW_EVERY_REPORTED_ONSET`) with no roll-kissing model, and the lever and
gauge-control sections carry the open-gap note. The CLI run of this demo took about 56 s on
this container (the full thermal sensitivity block included). It tests the screening logic at foil gauge, not the physics.

Since SPEC19 the demo also carries a synthetic closed spray loop (`width_model.flatness_control`:
valves in 5 % steps, 10 s minimum on and off times, a 2 I-unit dead band, 14 control zones of
two nozzles; an assumption, not a plant setting). With the tool's own control law the loop
reduces the largest zone error from 19.3 to 2.4-4.6 I-units and keeps trimming
(`TRIMMING_WITHIN_BAND`, 89 valve changes in 1800 s); the smooth overall shape it leaves is the
bender's and the tilt's (section 7.12). It changes no score.

### 3.10 Product survey

`physicroll/band_survey.py` builds one synthetic **final pass per catalogue product** (29
products, every one with a published final gauge) from catalogue data only and evaluates it
with the engine's own models, on one stated synthetic mill per gauge class: the battery-foil
demo mill (work roll radius 0.135 m, strip 1.2 m) for an exit
gauge below 0.2 mm and the lengthwise demo mill (radius
0.2 m, strip 1.5 m) above. Run it with

```
python -m physicroll.band_survey --out artifacts/band_diagnosis
python -m physicroll.band_cli --product-survey --out artifacts/band_diagnosis
```

To run it on your own machine instead of the demo mills, with your own pass values or with starter case files, see section 5.3. It writes `product-survey.result.json` (schema `physicroll.band_survey.v1`, status `SYNTHETIC_SURVEY_LITERATURE_INPUTS_UNVALIDATED`) and
`product-survey.report.html` (about 27 s on this container).

**How the survey pass is built** (every row lists, in `catalogue_values_used`, each value taken
from the catalogue with its source ids and read status, and, in `assumed_values`, each
assumption; `vendor_level_input` marks a row resting on vendor or trade-page data):

- gauges: the last pass of a published schedule whose last step is one published pass
  (preferring an exit inside the published final-gauge span, the product's own rolling mode,
  then the exit nearest the middle of that span); otherwise the geometric middle of the
  published final-gauge span as exit, with the entry from the middle of the published
  final-pass reduction span, else the per-pass span, else (foil families) the general
  packaging-foil per-pass span, else an assumed 30 %;
- flow stress: the as-rolled strength of the pass, the median of the published
  tensile-strength numbers of an H1x temper (standard grade where both are published). For O,
  H2x and other annealed final tempers the final cold pass is rolled hard and annealed
  afterwards: a published as-rolled H1x strength of the product is used if there is one,
  otherwise an ASSUMED 180 MPa, labelled
  (17 of the 29 rows); annealed strength is never used as rolling flow stress;
- tensions 0.2 / 0.23 of the flow stress, friction by entry gauge on the
  foil mill (SPEC29 A12; `physicroll/friction_start.py`) and 0.03 on the sheet mill, speed from the middle of the published final-pass (or pass) speed span, else the demo
  mill's speed;
- a doubled (pack-rolled) final pass is not modelled: its bite-dependent cells read "doubled
  pass not modelled" and its bite-free thresholds are per sheet;
- credibility: the engine's marks; the force range (0.9-2.3 kN/mm) is reported for
  battery-foil passes only, so for another product an extended-domain bite is marked
  `NO_REPORTED_LOAD_RANGE_IN_CATALOGUE` (unvalidated) instead.

Per product it reports the bite model and flags, force per width, the closed-gap flag (exit
below 100 um), the strip-to-mill modulus ratio, the bite-free thresholds (flatness dead band,
critical coil ridge height at the outer coil radius, trough onset and roller-wrinkle
thresholds of the exit span), the response to a 1 um Gaussian roll stripe at the strip
centre (linear-feedback I-units, in-mill and after-release onset heights), the chatter critical
speeds with and without bite damping against the survey speed with the span-wave reliability
flag, the product-check verdicts of the survey pass and the catalogue's named defects.

Survey table (from `artifacts/band_diagnosis/product-survey.result.json`; force in kN/mm,
dead band in I-units, ridge height in um, trough onset in kPa, roller-wrinkle threshold in
MPa, stripe: I-units of the 1 um stripe; in-mill / after-release onset height in um;
chatter: critical speed with / without bite damping at the survey speed, m/s):

| product | survey pass | bite | dead band | ridge | trough | roller wrinkle | 1 um stripe | chatter | marks |
|---|---|---|---|---|---|---|---|---|---|
| 1 `battery_collector_foil` | 20 -> 13, foil, 180 MPa | mattress, 2.4 | 0.00349 | 0.0743 | -14.2 | -4.45 | 1.1 I; not reached / 1.83 | stable / 4.11 at 13.6, not reliable | NOT CREDIBLE (x1); extended domain; closed gap; vendor-level input |
| 2 `battery_pouch_laminate_foil` | 64 -> 30, foil, 180 MPa | mattress, 1.41 | 0.0165 | 0.171 | -32.7 | -10.3 | 7.1 I; 8.46 / 0.285 | stable / 5.33 at 7.92, not reliable | extended domain; closed gap; flow stress assumed |
| 3 `battery_thick_collector_foil` | 65.8 -> 31.6, foil, 185 MPa | mattress, 1.38 | 0.0182 | 0.187 | -34.9 | -10.8 | 7.54 I; 8.2 / 0.268 | stable / 5.59 at 10, not reliable | extended domain; closed gap; vendor-level input |
| 4 `battery_carbon_coated_base_foil` | 34.2 -> 16.4, foil, 140 MPa | mattress, 1.48 | 0.00538 | 0.0687 | -15.8 | -5.62 | 3.95 I; 11.8 / 0.507 | stable / 3.55 at 10, not reliable | extended domain; closed gap; vendor-level input |
| 5 `battery_tab_foil` | 114 -> 54.8, foil, 180 MPa | Hitchcock, 0.951 | 0.0507 | 0.313 | -59.7 | -18.8 | 24.3 I; 2.52 / 0.0833 | 8.58 / 3.42 at 10 | extended domain; closed gap; flow stress assumed; vendor-level input |
| 6 `capacitor_anode_foil_high_voltage` | 180 -> 86.6, foil, 115 MPa | Hitchcock, 0.533 | 0.119 | 0.28 | -75.5 | -29.7 | 42.1 I; 0.952 / 0.0482 | 3.65 / 0.609 at 10 | extended domain; closed gap; vendor-level input |
| 7 `capacitor_anode_foil_low_voltage` | 169 -> 81.2, foil, 132.5 MPa | Hitchcock, 0.624 | 0.105 | 0.317 | -76 | -27.8 | 38.9 I; 1.19 / 0.0521 | 4.32 / 0.79 at 10 | extended domain; closed gap; vendor-level input |
| 8 `capacitor_cathode_foil` | 72.1 -> 34.6, foil, 180 MPa | mattress, 1.25 | 0.0216 | 0.198 | -37.7 | -11.9 | 8.8 I; 6.85 / 0.23 | 24.9 / 5.68 at 10, not reliable | extended domain; closed gap; flow stress assumed |
| 9 `pharma_blister_lidding` | 55.8 -> 26.8 per sheet, foil, 150 MPa | doubled pass not modelled | 0.0134 | 0.123 | -26.7 | -9.18 | doubled pass not modelled | doubled pass not modelled | closed gap; vendor-level input |
| 10 `pharma_cold_form_foil` | 108 -> 52, foil, 180 MPa | Hitchcock, 0.967 | 0.046 | 0.297 | -56.7 | -17.8 | 22.9 I; 2.67 / 0.0886 | 9.22 / 4.06 at 10 | extended domain; closed gap; flow stress assumed; vendor-level input |
| 11 `pharma_strip_pack_foil` | 65.8 -> 31.6, foil, 180 MPa | mattress, 1.32 | 0.0182 | 0.181 | -34.5 | -10.8 | 7.78 I; 7.79 / 0.26 | stable / 5.51 at 10, not reliable | extended domain; closed gap; flow stress assumed; vendor-level input |
| 12 `household_foil` | 23 -> 10.5 per sheet, foil, 180 MPa | doubled pass not modelled | 0.00235 | 0.06 | -11.4 | -3.6 | doubled pass not modelled | doubled pass not modelled | closed gap; flow stress assumed; vendor-level input |
| 13 `household_foil_heavy_duty` | 44.2 -> 21.2 per sheet, foil, 180 MPa | doubled pass not modelled | 0.00867 | 0.121 | -23.1 | -7.26 | doubled pass not modelled | doubled pass not modelled | closed gap; flow stress assumed |
| 14 `converter_foil` | 14 -> 6.5 per sheet, foil, 180 MPa | doubled pass not modelled | 0.000961 | 0.0371 | -7.09 | -2.23 | doubled pass not modelled | doubled pass not modelled | closed gap; flow stress assumed; vendor-level input |
| 15 `cigarette_liner_foil` | 13.5 -> 6.48 per sheet, foil, 180 MPa | doubled pass not modelled | 0.000956 | 0.037 | -7.07 | -2.22 | doubled pass not modelled | doubled pass not modelled | closed gap; flow stress assumed; vendor-level input |
| 16 `dairy_lidding_foil` | 77.9 -> 37.4, foil, 180 MPa | mattress, 1.19 | 0.0249 | 0.214 | -40.8 | -12.8 | 9.77 I; 6.21 / 0.207 | 19.6 / 5.8 at 10, not reliable | extended domain; closed gap; flow stress assumed; vendor-level input |
| 17 `container_foil_wrinkle_wall` | 151 -> 72.7, foil, 180 MPa | Hitchcock, 0.899 | 0.0858 | 0.415 | -79.3 | -24.9 | 31.8 I; 1.94 / 0.0637 | 6.29 / 1.58 at 10 | extended domain; closed gap; flow stress assumed; vendor-level input |
| 18 `container_foil_smooth_wall` | 279 -> 134, foil, 180 MPa | Hitchcock, 0.902 | 0.267 | 0.766 | -146 | -45.9 | 51.1 I; 1.26 / 0.0397 | 3.17 / 0.469 at 10 | extended domain; flow stress assumed; vendor-level input |
| 19 `container_foil_retortable` | 191 -> 91.7, foil, 180 MPa | Hitchcock, 0.888 | 0.132 | 0.524 | -100 | -31.4 | 38.2 I; 1.63 / 0.0531 | 4.95 / 0.937 at 10 | extended domain; closed gap; flow stress assumed; vendor-level input |
| 20 `brazed_fin_stock` | 128 -> 89.4, foil, 148 MPa | Hitchcock, 0.484 | 0.126 | 0.4 | -88.2 | -30.6 | 37.9 I; 1.36 / 0.0534 | 6.87 / 2.31 at 10 | closed gap; vendor-level input |
| 21 `brazing_sheet_tube` | 404 -> 283, sheet, 180 MPa | Hitchcock, 1.05 | 0.709 | 1.94 | -231 | -80.8 | 30 I; 2.29 / 0.0676 | 7.8 / 2.24 at 12 | flow stress assumed; vendor-level input |
| 22 `hvac_fin_stock` | 130 -> 82.46, foil, 175 MPa | Hitchcock, 0.676 | 0.108 | 0.456 | -88.7 | -28.2 | 33.6 I; 1.81 / 0.0604 | 7.34 / 2.45 at 10 | closed gap |
| 23 `litho_sheet` | 494.5 -> 272, sheet, 135 MPa | Hitchcock, 0.955 | 0.659 | 1.34 | -193 | -77.6 | 39.7 I; 1.32 / 0.0511 | 3.76 / 0.878 at 12 | – |
| 24 `can_body_stock` | 414 -> 290, sheet, 305 MPa | Hitchcock, 1.94 | 0.742 | 3.54 | -309 | -82.8 | 25.4 I; 4.47 / 0.0799 | 11.1 / 3.41 at 12 | – |
| 25 `can_end_stock` | 391 -> 274, sheet, 440 MPa | mattress, 3.05 | 0.668 | 4.93 | -350 | -78.2 | 16.3 I; 9.82 / 0.124 | 20.2 / 8.23 at 12 | – |
| 26 `closure_sheet` | 303 -> 212, sheet, 148 MPa | Hitchcock, 0.782 | 0.415 | 1.16 | -157 | -60.5 | 29.7 I; 1.85 / 0.0683 | 7.28 / 2.14 at 12 | vendor-level input |
| 27 `transformer_strip` | 756 -> 529, sheet, 180 MPa | Hitchcock, 1.26 | 2.27 | 3.63 | -433 | -151 | 35.4 I; 2.17 / 0.114 | 6.73 / 1.91 at 12 | flow stress assumed; vendor-level input |
| 28 `plain_capacitor_foil` | 13.3 -> 6.36 per sheet, foil, 180 MPa | doubled pass not modelled | 0.000923 | 0.0363 | -6.93 | -2.18 | doubled pass not modelled | doubled pass not modelled | closed gap; flow stress assumed; vendor-level input |
| 29 `aseptic_carton_foil` | 12.8 -> 6.15 per sheet, foil, 180 MPa | doubled pass not modelled | 0.000867 | 0.0351 | -6.71 | -2.11 | doubled pass not modelled | doubled pass not modelled | closed gap; flow stress assumed; vendor-level input |

**Rankings** (most sensitive first; a ranking uses only rows carrying the quantity, never mixes
a not-credible bite with credible ones, and lists every excluded row with its reason):

- **Coil ridges (critical ridge height at the outer coil radius)**: most sensitive aseptic_carton_foil (0.0351 um), plain_capacitor_foil (0.0363 um), cigarette_liner_foil (0.037 um); rank correlation with thinner gauge +0.99; none excluded.
- **Troughs and creases in the exit span (trough onset lateral stress, magnitude)**: most sensitive aseptic_carton_foil (6.71 kPa), plain_capacitor_foil (6.93 kPa), cigarette_liner_foil (7.07 kPa); rank correlation with thinner gauge +0.99; none excluded.
- **Roller wrinkles on the deflector roll (threshold magnitude)**: most sensitive aseptic_carton_foil (2.11 MPa), plain_capacitor_foil (2.18 MPa), cigarette_liner_foil (2.22 MPa); rank correlation with thinner gauge +1.00; none excluded.
- **Cooling stripes visible in the mill (in-mill onset height of a roll stripe)**: most sensitive capacitor_anode_foil_high_voltage (0.952 um), capacitor_anode_foil_low_voltage (1.19 um), container_foil_smooth_wall (1.26 um); rank correlation with thinner gauge -0.47; 8 excluded (bite NOT CREDIBLE (force outside the range reported for battery foil); doubled pass not modelled).
- **Cooling stripes visible after tension release (after-release onset height, an upper bound where reporting-limited)**: most sensitive container_foil_smooth_wall (0.0397 um), capacitor_anode_foil_high_voltage (0.0482 um), litho_sheet (0.0511 um); rank correlation with thinner gauge -0.57; 8 excluded (bite NOT CREDIBLE (force outside the range reported for battery foil); doubled pass not modelled).
- **Chatter margin (survey speed over the critical speed without bite damping)**: most sensitive container_foil_smooth_wall (21.3), capacitor_anode_foil_high_voltage (16.4), litho_sheet (13.7); rank correlation with thinner gauge -0.06; 14 excluded (bite NOT CREDIBLE (force outside the range reported for battery foil); chatter onset above the span-wave limit (not reliable); doubled pass not modelled).

The generated summary (`summary`): "29 catalogue products, one synthetic final pass each: 22 with a roll bite, 7 doubled (bite not modelled), 1 with a bite marked not credible, 17 with an assumed flow stress. Coil ridges (critical ridge height at the outer coil radius): most sensitive aseptic_carton_foil (6.15 um), plain_capacitor_foil (6.36 um), cigarette_liner_foil (6.48 um); the thinner the product, the more sensitive (rank correlation +0.99). Troughs and creases in the exit span (trough onset lateral stress, magnitude): most sensitive aseptic_carton_foil (6.15 um), plain_capacitor_foil (6.36 um), cigarette_liner_foil (6.48 um); the thinner the product, the more sensitive (rank correlation +0.99). Roller wrinkles on the deflector roll (threshold magnitude): most sensitive aseptic_carton_foil (6.15 um), plain_capacitor_foil (6.36 um), cigarette_liner_foil (6.48 um); the thinner the product, the more sensitive (rank correlation +1.00). Cooling stripes visible in the mill (in-mill onset height of a roll stripe): most sensitive capacitor_anode_foil_high_voltage (86.6 um), capacitor_anode_foil_low_voltage (81.2 um), container_foil_smooth_wall (134 um); no clear gauge order (rank correlation -0.47); 8 excluded. Cooling stripes visible after tension release (after-release onset height, an upper bound where reporting-limited): most sensitive container_foil_smooth_wall (134 um), capacitor_anode_foil_high_voltage (86.6 um), litho_sheet (272 um); no clear gauge order (rank correlation -0.57); 8 excluded. Chatter margin (survey speed over the critical speed without bite damping): most sensitive container_foil_smooth_wall (134 um), capacitor_anode_foil_high_voltage (86.6 um), litho_sheet (272 um); no clear gauge order (rank correlation -0.06); 14 excluded. These are model sensitivities on one synthetic mill per gauge class with literature inputs, not plant defect rates."

**The doubled rows, estimated as one strip of twice the gauge** (SPEC29 package 12; register
L-THIN-05). Each doubled row keeps "doubled pass not modelled" (`bite_status`
`DOUBLED_PASS_NOT_MODELLED`, no force key) and gains `one_strip_estimate`: its survey pass as one
strip of twice the gauge on the foil mill (`thin_gauge.one_strip`), with status, model, force per
strip width, forward slip, the published force records of doubled passes in the strip's class,
the floor per sheet and the sentence "an estimate"; its friction is the starting value of published
double passes at the entry gauge of the pack (SPEC29 A13, L-FRIC-13). No ranking, count or summary reads it; the
report adds one line per doubled row under the table ("The doubled pass, estimated as one strip
of twice the gauge").

**How to read it.** The bite-free thresholds fall with gauge, so the thinnest products
(aseptic carton, plain capacitor, cigarette liner and converter foil, all doubled) are the most
sensitive to coil ridges, troughs and roller wrinkles. The two vendor-level products of SPEC29
package 8 (rows 28 and 29) are the two thinnest survey passes, so they head these three
rankings and every other product moves down two places; their order and values are unchanged. The cooling-stripe and chatter rankings show no clear gauge
order across the two mills; within the foil mill the in-mill ranking runs against gauge (rank
correlation of "more sensitive" with "thinner" -0.93 over 15 foil products; softer strip
at the same gauge shows a stripe sooner, which is why the two capacitor anode foils now lead),
the finding of section 3.5: a given roll stripe is hidden more, not less, in thinner foil. The
battery collector foil's survey pass (published 20 -> 13 um) has a bite force of
2.4 kN/mm, x1.04 the top of the range reported for battery-foil passes, so its
bite is NOT CREDIBLE and it is excluded from every bite-dependent ranking.

**What it is not.** One synthetic mill per gauge class, the same friction and tension fractions
for every product, literature inputs (many from excerpts, patents, standards previews and
vendor or trade pages), many assumed flow stresses, open-gap models in the closed-gap regime,
nothing validated. It compares model sensitivities, not plant defect rates.

**Catalogue corrections and the survey (SPEC24 package 1).** Fifteen catalogue statements that
the product-requirements reports contradict or qualify were corrected, each against the source
text the report quotes (listed in `docs/thin-gauge-products.md`, "Corrections from the
product-requirements reading"). Where a correction would move a value the survey reads, the
report's statement is added beside the kept value: the strip-pack and tab-foil final gauges,
the wrinkle-wall temper order, the HVAC fin first alloy and the can-stock rolling mode and
schedules are unchanged. One survey row moved, in its sources only: the closure sheet's 8011
rows cite YS/T 91-2020 and GB/T 40319-2021 [PQS-YS91, PQS-GB40319 EX] instead of the can-sheet
producer specification, so its flow-stress basis, its alloy check and its flow-stress indicator
list HX-S39, PQS-YS91 and PQS-GB40319 (before: HX-S38, HX-S39); the values and the weakest read
status (vendor or trade page) are unchanged, and the survey's source list gains the two ids.

**Two vendor-level products and the battery entry's one-side-bright note (SPEC29 package 8).**
The catalogue gains two products from the thin-foil notes, appended after the 27 so that every
earlier product keeps its number, each marked a vendor-level entry:

- **Plain capacitor foil** (`plain_capacitor_foil`, battery and electronics; the plain,
  unetched foil of film, paper and power capacitors, not the electrolytic foils): 4.5 to 9.0 um
  per sheet and ±6 % at 5 um and below [LG-GB22642 EX, tables partly garbled in the copy read];
  elongation at 4.5 to 6 um by agreement, "usually not less than 0.5 %" [LG-GB22642 EX]; width
  up to 1050 mm in the standard [LG-GB22642 EX], 1000 to 1350 mm on vendor pages [LG-CHAL VP];
  1235, 1145, 1070A in O and H18 (the H18 strength is not entered: not legible); doubled, rolled
  one side bright [LG-TMR VP, TF-AMC VP]; pinholes "thousands per m² published, by agreement"
  [LG-CNMN21 VP, LG-CN45B EX] as a statement, no limit.
- **Aseptic carton foil** (`aseptic_carton_foil`, packaging and household): 6 to 6.3 um
  [TF-ASE VP]; "from 5 to 9 um" in a patent [TF-EP340 EX]; 1235 and 8079, O; width 900 to
  1500 mm; pinholes at most 300 per m² at 6 um and 150 per m² at 6.3 um, Rm at least 75 MPa,
  elongation at least 1.5 %, unwinding length below 1.0 m [TF-ASE VP]; doubled, derived from the
  gauge (neither source states it).

Their acceptance limits are seven records of their own (`band_products.SPEC29_REJECT_LINES`);
a class without a source reads "no published limit" (the carton foil's thickness). The pinhole
rule of the recipe checks maps the carton foil to the GB/T 3198-2020 table (family packaging and
household) and the capacitor foil to none: no capacitor-foil pinhole table is encoded, so its
rule reads `NO_TABLE_FOR_PRODUCT`. The battery entry's caveats gain "one-side-bright (doubled) collector
foil: 6 um [TF-CBEA23 VP]; 4.5 um hard for a laminated composite collector [LG-CN45B EX]; 4.0 um
from a six-sheet pack [LG-CN6L AB]", and the mill-minimum statement ("1×12 um or 2×6 um") a
second one beside it: "producers roll 8 um single sheet [TF-STD25 VP, LG-CBEA24 VP]; the
builders' figure is the mill's stated minimum". Neither is copied into a diagnosis or set-up
result. The product survey has two more rows (both doubled, so their bite-dependent cells read
"doubled pass not modelled"). The app's product list shows the two products, each at the end of
its group, without an app edit (the list is built from the catalogue). Register L-DATA-05 and
L-DATA-14.

### 3.12 Process temperatures

The plant asked for process temperatures because thermal interaction with the material and the
coolant affects mechanical properties, roll wear and surface finish. A third research pass
(sources `PT-`, `docs/thin-gauge-products.md`, "Process temperatures in foil rolling") gives
the temperature map below; the tool compares the case with it in `thermal_check`
(`physicroll/band_thermal.py`, evidence-neutral, never changes a score) and shows how the
cooling-stripe result depends on the two least certain inputs in `width.thermal_sensitivity`.
**The tool has no roll-wear model, no temperature-to-surface-finish (dyne, gloss) model and no
model of property change after rolling**: what the research says about those is carried as
literature statements, not model outputs.

**Temperature map** (from `physicroll.band_products.TEMPERATURE_MAP`, by script):

| temperature | typical | limit |
|---|---|---|
| Coil entering a pass | Not stated for foil; 60–100 °C entry gave exit above 150 °C at sheet gauge. [PT-T3] | ≤75 °C before the battery-foil final pass (≥10 h natural cooling). [PT-T1] |
| Strip inside the bite | Calculated to reach about 200 °C at high speed. [PT-T4] | Above 200 °C needed before softening shows. [PT-T4] |
| Coil off the final pass, battery foil (20→13 µm, 35 %, oil 42 °C) | 77.2 °C at 550 m/min; 97.9 and 99.7 °C at 600 m/min; prior art "above 90 °C". [PT-T1, PT-T2] | ≤80 °C (≤90 °C at the least), also when slit within 30 min. [PT-T1, PT-T2] |
| Coil off any pass before the last, foil | 70 to 110 °C on every pass, one patent on Al-Fe foil. [PT-T40] | ≤110 °C: 2.5 to 3.5 strip breaks per tonne above it against 0 to 1.0 below (the patent's trials). For other foil alloys it is the tool's own step. [PT-T40] |
| Coil leaving a cold-mill pass (sheet gauge) | "About 121 °C"; cold rolling defined as below 129 °C; metal at 20–200 °C. [PT-T14, PT-T13, PT-T37] | No stated limit; trouble above 150–160 °C. [PT-T3] |
| Oil supply, roughing and intermediate | 30–40 °C and 40–50 °C. [PT-T5, PT-T6] | - |
| Oil supply, finishing | 50–60 °C general foil; 40–45 °C battery foil. [PT-T5, PT-T1, PT-T6] | Window 38–55 °C at one plant; legal cap 68 °C (cold mill), 71 °C (foil mills) in one US rule. [PT-T3, PT-T13] |
| Hot edge spray | Oil up to 120 °C in 25 mm zones. [PT-T21, PT-T5] | - |
| Work-roll surface and bulk | Not found measured; a cold-mill model uses 50 °C surface with 35 °C oil. [PT-T18] | Thermal load 40–50 kcal/m²s of roll surface (167–209 kW/m², computed by the report). [PT-T4] |

**Fitting the spray coefficient to your roll.** With a roll surface temperature scan after a
stop or a measured thermal camber, `--calibrate-spray` fits the circumferential-mean spray
coefficient of this model for your mill (section 7.1); the value is entered by hand, and it is
not comparable with the published coefficients above, whose basis is not established.

**How cooling becomes a band in this tool** (one chain, section 7 for the physics): bite heat
per width (plastic work plus interface slip, section 8.2) -> the share that goes into each work
roll, `(1 - strip share) / 2` -> the spray header (nozzle footprints, flow level of each
nozzle, spray coefficient) -> the roll temperature field (axial and radial conduction,
`roll_thermal.py`) -> thermal expansion, compared with the same roll under a healthy header ->
a local change of the roll gap, turned into a local thickness change by the roll compliance,
the strip stiffness and the exit-tension feedback (`strip_shape.py`) -> extra length of that
fibre (I-units) -> latent under the mill tension or buckled in the mill, and visible or not
after tension release. A short event (a valve closure, an intermittent blockage) is the
transient of the same chain. **Not modelled**: any effect of temperature on flow stress or on
the oil film across the width, the per-revolution surface temperature cycle, the
roll-strip heat coupling (bite heat is computed from the pass, not fed back), property change
after rolling, roll wear and surface finish.

**The heat-partition finding and what it did to the demo.** The only measured foil-mill heat
balance puts 0.67-0.89 of the heat into the rolls and 0.11-0.33 into the strip [PT-T16, read as
an ABSTRACT only; a net balance, not necessarily the split inside the bite]. The battery demo
used a strip share of 0.84 (that of the sheet demo); it now uses the middle of the measured
range, 0.22 (each work roll 0.39), and the middle of the simulated spray range,
3.4 kW/m2K (no measured value on a roll exists; [PT-T18] simulated 2.5-4.3 kW/m2K on an aluminium
cold mill, read as an excerpt of a garbled mirror; a plate test gives about 5-13 kW/m2K,
computed [PT-T19]). With several times more heat in the roll the planted steady stripe grows
from 0.959 to 2.96 um and the valve event from 0.495 to 2.12 um; both stay hidden under
tension at the case pass and visible after release; the event is visible after release for
311 s instead of 81 s (the demo observation was regenerated from the model to 310 s); every
hypothesis score and the leader (`nozzle_thermal_stripe`) are unchanged. Sensitivity at the
case pass (`width.thermal_sensitivity`, `model_options.thermal_sensitivity: "full"`; stripe and
event scaled linearly with the roll heat at a fixed spray coefficient, checked by a direct
solve; the stripe is detected on every row's own scaled profile and its flatness states and, in
`full` mode, its onsets over its own extent are recomputed for every row, as a direct run at that
share would; in the default `partition` mode one onset window per spray coefficient is used, about
1 % from a direct run). Scaling is exact only while the roll-gap heat is the one source. With a
source that does not scale with it (surface heaters, an end exchange at its own end temperature,
spray rows at their own coolant temperature; `independent_sources`) each steady row is the
solution without roll-gap heat plus the share ratio times the rest, every other share's valve
events are a direct run, each row's onsets are its own, and the per-pass table gives stripe
heights without onset ratios; when the check against a direct solve misses by more than 1e-3 of
the largest deviation (the iterated roll solution itself agrees to about 1e-5) the block is `NOT_EVALUATED_SCALING_CHECK_FAILED` with its reason and shows
no rows (register row L-HEAT-18). The share the interface model computes for the case pass, 0.338
(section 8.2), is shown beside these rows as `computed_strip_share`; it moves no stripe unless
`tribology.use_computed_heat_partition` is set):

| strip share (per roll) | spray [kW/m2K] | stripe [um] | I-units | in mill / after release | stripe / in-mill onset | event peak [um] | event visible after release [s] |
|---|---|---|---|---|---|---|---|
| 0.22 (0.39) | 3.4 | 2.96 | 25.1 | latent under tension / manifest after tension release | 0.434 | 2.12 | 311 |
| 0.33 (0.335) | 3.4 | 2.54 | 21.5 | latent under tension / manifest after tension release | 0.373 | 1.82 | 276 |
| 0.11 (0.445) | 3.4 | 3.38 | 28.7 | latent under tension / manifest after tension release | 0.496 | 2.42 | 343 |
| 0.84 (0.08) | 3.4 | 0.607 | 5.12 | latent under tension / manifest after tension release | 0.0901 | 0.435 | 51.6 |
| 0.22 (0.39) | 2.5 | 3.87 | 32.7 | latent under tension / manifest after tension release | 0.567 | 2.3 | 371 |
| 0.33 (0.335) | 2.5 | 3.32 | 28.1 | latent under tension / manifest after tension release | 0.487 | 1.98 | 332 |
| 0.11 (0.445) | 2.5 | 4.42 | 37.4 | latent under tension / manifest after tension release | 0.647 | 2.63 | 406 |
| 0.84 (0.08) | 2.5 | 0.794 | 6.67 | latent under tension / manifest after tension release | 0.116 | 0.473 | 67.2 |
| 0.22 (0.39) | 4.3 | 2.4 | 20.4 | latent under tension / manifest after tension release | 0.356 | 1.96 | 272 |
| 0.33 (0.335) | 4.3 | 2.06 | 17.5 | latent under tension / manifest after tension release | 0.306 | 1.69 | 240 |
| 0.11 (0.445) | 4.3 | 2.73 | 23.3 | latent under tension / manifest after tension release | 0.406 | 2.24 | 301 |
| 0.84 (0.08) | 4.3 | 0.492 | 4.16 | latent under tension / manifest after tension release | 0.0731 | 0.403 | 41.8 |
| 0.22 (0.39) | 13 | 0.851 | 7.28 | latent under tension / manifest after tension release | 0.127 | 1.12 | 136 |
| 0.33 (0.335) | 13 | 0.731 | 6.25 | latent under tension / manifest after tension release | 0.109 | 0.959 | 116 |
| 0.11 (0.445) | 13 | 0.971 | 8.31 | latent under tension / manifest after tension release | 0.145 | 1.27 | 155 |
| 0.84 (0.08) | 13 | 0.175 | - | below reporting threshold / below reporting threshold | 0.0261 | 0.229 | 9.14 |
| 0.22 (0.39) | 2 | 4.67 | 39.4 | latent under tension / manifest after tension release | 0.684 | 2.41 | 421 |
| 0.33 (0.335) | 2 | 4.02 | 33.8 | latent under tension / manifest after tension release | 0.587 | 2.07 | 379 |
| 0.11 (0.445) | 2 | 5.33 | 45.1 | latent under tension / manifest after tension release | 0.78 | 2.76 | 459 |
| 0.84 (0.08) | 2 | 0.959 | 8.02 | latent under tension / manifest after tension release | 0.14 | 0.495 | 80.9 |

Only one combination changes a state: share 0.84 with 13 kW/m2K, where the stripe falls below the
reporting threshold. At the measured partition the same stripe held on every pass buckles in the
mill on the three assumed stock passes and stays latent on the plant's passes; the stripe each
pass would itself produce gives the same split (section 3.5, "two questions"). Both assume the
steady state, which takes 116 s to reach 50 % and 551 s to reach 90 % from a healthy header.

**Strip exit temperatures** (pass heating, `process.heating`; reused by `thermal_check`): at the
strip share 0.22, S1 54.8, S2 51.5, S3 57.1, F1 60.3, F2 66.1, ALT1 72.4, ALT2 72.9 C; at the former 0.84, S1 96.4, S2 84.1, S3 105, F1 117, F2 140, ALT1 164, ALT2 166 C. The measured partition brings
every modelled exit temperature below the published 80 C battery coil limit [PT-T1, PT-T2],
which the old partition exceeded on every pass. Two caveats stand: a strip exit temperature is
not a coil temperature, and the experimental mattress bite inflates the friction heat.

**`thermal_check` for the battery demo** (inputs, then outputs):

| item | case value | published | verdict | read status |
|---|---|---|---|---|
| strip heat fraction | 0.22 | 0.11-0.33 | `WITHIN_PUBLISHED_RANGE` | abstract_or_snippet |
| spray heat transfer coefficient | 3.4 kW/m2K | 2.5-4.3 kW/m2K | `WITHIN_PUBLISHED_RANGE` | excerpt |
| coolant temperature as oil supply | 45 C | 40-45 | `WITHIN_PUBLISHED_RANGE` | excerpt |
| oil inlet temperature | 45 C | 40-45 | `WITHIN_PUBLISHED_RANGE` | excerpt |
| oil viscosity 40c | 1.6 mPa s (dynamic) | 1.5-2.0 cSt (kinematic) | `NO_PUBLISHED_RANGE` | vendor_or_trade_page |
| spray footprint overlap | 0.688 | 0.1-0.3 | `ABOVE_PUBLISHED_LIMIT` | vendor_or_trade_page |

| pass (modelled strip exit) | value | published | verdict | final pass |
|---|---|---|---|---|
| S1 | 54.8 C | <= 80 | `WITHIN_PUBLISHED_RANGE` | no |
| S2 | 51.5 C | <= 80 | `WITHIN_PUBLISHED_RANGE` | no |
| S3 | 57.1 C | <= 80 | `WITHIN_PUBLISHED_RANGE` | no |
| F1 | 60.3 C | <= 80 | `WITHIN_PUBLISHED_RANGE` | no |
| F2 | 66.1 C | <= 80 | `WITHIN_PUBLISHED_RANGE` | yes |
| ALT1 | 72.4 C | <= 80 | `WITHIN_PUBLISHED_RANGE` | no |
| ALT2 | 72.9 C | <= 80 | `WITHIN_PUBLISHED_RANGE` | yes |

| output | value | published | verdict |
|---|---|---|---|
| stripe height on diameter | 5.92 um | 3.6-4.2 um | `ABOVE_PUBLISHED_RANGE` |
| thermal crown | 19.3 um | <= 30 um | `WITHIN_PUBLISHED_RANGE` |

The modelled stripe on diameter is above the simulated zone-cooling authority (about +-4 um on
diameter 20 revolutions after a zone change [PT-T18]) because a partly blocked nozzle is a
permanent, not a 20-revolution, disturbance; the thermal crown is inside the 30 um maximum
measured on a foil mill [PT-T25] (whether that is on diameter or radius is not stated). The
spray footprint overlap of the demo header, 69 %, is above the published 10-30 % (never above
50 %) [PT-T22, PT-T21]; the definition varies between sources: 10-30 % or 10-50 % of the
pattern width [PT-T21; PT-T22; SN7; SN13], and the demo verdict stands under every reading
(0.69, 2.2 or 3.2 [SN; computed]); the tool's spray screen has no overlap threshold (it flags only gaps
between fans) and is left as it is. The oil viscosity is not compared: the case gives a dynamic
viscosity, the literature a kinematic one, and the density is not a case input. Growth: the short event reaches half its peak in 9.25 s (axial decay time constant of a 52 mm stripe about 23 s, computed); the steady stripe builds up to 50 % in 116 s and to 90 % in 551 s (radial time constant 4-7 min computed for a 260 mm roll). A plant-identified flatness response of about 20 s is of the order of the short local (axial) time scale and of an event's rise, not of the minutes a steady stripe needs to build.
`thermal_check.quarter_barrel_note` is a positional note only (bands at 1/5-1/4 of the barrel from
each end, the quarter looseness of [PT-T38]); it changes no score. If
`width_model.roll_heat_fraction_per_roll` is given and disagrees with
`tribology.strip_heat_fraction` the result flags `HEAT_PARTITION_INPUTS_INCONSISTENT` (the roll
thermal model uses the first, pass heating the second); leave it null to derive it.

**Basis of the spray coefficient (SPEC17 A5, X3).** The model applies
`spray_mean_htc_w_m2k` as a mean around the roll circumference (`roll_thermal.py`). The
published 2.5-4.3 kW/m2K [PT-T18, simulated; = SN14 FT, read from a garbled mirror] is the CFD
average over the roll-wall patch of one cooling zone with two nozzles (a sprayed-area basis;
the mill has two rows of 34 nozzles at 52 mm per work roll, entry side only, and the rise from
3.0 to 4.0 kW/m2K is in time, not across space) [SN14 FT]: since SPEC22 the basis is settled as
far as the sources allow, and the two are NOT comparable. The spray finding of `thermal_check`
keeps its verdict word (which must not be read as agreement) and carries `value_basis`,
`published_basis`, `basis_comparable: NOT_COMPARABLE`, `basis_comparable_reason` and
`basis_comparable_source`, with the flag `SPRAY_COEFFICIENT_BASIS_NOT_COMPARABLE` (renamed from
`SPRAY_COEFFICIENT_BASIS_NOT_ESTABLISHED`); the report prints "The two are not on the same basis
and are not comparable". For arcs of 20 to 90 degrees the circumferential mean of the published
value is 0.14 to 1.07 kW/m2K [computed]. Conversion [D, re-derived in SPEC17]: a
spray wetting an arc `phi` of the circumference with `h_fp` and leaving the rest at `h_bg` has
the mean `h_bg + (h_fp - h_bg)*phi/(2pi)`; the model writes `h_bg + spray_mean_htc`, so
`h_fp = h_bg + spray_mean_htc*2pi/phi`. With the optional `width_model.spray_wetted_arc_rad`
the finding also gives `footprint_equivalent_w_m2k` and its verdict against the same range.
For the battery-foil demo values (3400 and 50 W/m2K) a 60 degree arc would give 20450 W/m2K,
`ABOVE_PUBLISHED_RANGE` (pinned by `test_wetted_arc_conversion_and_range`); conversely 2.5-4.3
kW/m2K inside a 60 degree jet zone is a mean of 0.42-0.72 kW/m2K [D]. The demo carries no arc
(no plant value) and no coefficient was changed.

**Reference bands for the entered spray coefficient** (SPEC29 package 17 as amended by A1,
after research step N.R2; register L-HEAT-03). The spray finding also carries
`plausibility_band`: first the basis of your coefficient (a mean around the work roll under one
header), then two bands, each compared only on its own basis. The band 1 to 4.7 kW/m²K is a mean
over about 0.9 m of roll surface per header (water flat jets on a rotating roll averaged over 900
mm [SN4 FT], divided by the water-to-oil ratio of 3 to 6 [SN16 FT, L2-YAM60 FT] `[derived]`); it
is set against your coefficient only when the work roll's circumference is within 20 % of 0.9 m
[D, SPEC29: analyst choice] (inside, below or above the band), else "not compared: averaged over
another length". The band 4 to 14 kW/m²K is published for oil on the directly sprayed patch
[SN16 FT by figure, L2-YAM60 FT by correlation]; it is set against the footprint-equivalent
coefficient only when the wetted arc is entered, and that holds only if the arc is the surface
the spray and its run-off cover. Nothing is marked above a band on a basis its sources do not
use; the verdict and the basis keys above are unchanged; the band does not replace a calibration
on the mill. On the demos (3.4 kW/m²K on a roll 0.85 m around) the coefficient is inside the
mean band and the patch band needs the wetted arc; on the lengthwise-bands demo (a roll 1.26 m
around) the mean band is not compared. The report adds one note after the basis sentence.

**Strip temperature across the width** (SPEC17 A1): a supplied scan gives the flatness a
shapemeter measures hot against the flatness after cooling, about 2.4 I-units per kelvin
[computed]; section 7.7.

**Fire limits (SPEC17 A10).** With `tribology.oil_flash_point_k` and / or
`tribology.oil_supply_temperature_cap_k` (user limits, 250-700 K, never defaulted)
`thermal_check.fire_limits` compares the oil inlet temperature and the coolant temperature
(read as the oil supply) with both, and the modelled strip exit temperature of every pass with
a pass-heating row with the flash point: rows with value, limit, margin and `BELOW_LIMIT` /
`AT_OR_ABOVE_LIMIT`, flags `STRIP_EXIT_TEMPERATURE_AT_OR_ABOVE_OIL_FLASH_POINT`,
`OIL_TEMPERATURE_AT_OR_ABOVE_OIL_FLASH_POINT`, `OIL_SUPPLY_TEMPERATURE_ABOVE_SITE_CAP`
(evidence-neutral). Without either input the block is `NOT_SUPPLIED` and the report says "not
checked: no flash point given"; the catalogue's flash-point and fire statements (`context`,
[PT-T9, PT-T10, PT-T11, PT-T15, PT-T14]) and the levers that raise temperature (reduction,
friction, a weak coolant zone or flow, oil supply temperature, speed) are shown either way.
A modelled strip exit temperature is an indicator, not a coil temperature (EXIT_IS_NOT_COIL);
there is no oil-mist or vapour model. Hand check: flash point 80 C against a 45 C oil inlet
gives a margin of 35.0 K. Since SPEC19 package 11 an opt-in `width_model.coil_thermal` estimates the coil temperature after winding (an upper bound at winding: it starts from the modelled strip exit temperature) and its time to fall below each published coil limit, beside these verdicts, which are unchanged (section 7.15).

**Roll wear and surface finish (literature, not modelled).** More aluminium fines with higher oil
temperature, speed, reduction and roll roughness [PT-T15]; adsorbed films desorb as temperature
rises and the roll coating is re-deposited [PT-T37, PT-T27]; a small circumferential temperature
swing reduces thermal fatigue and wear (a general cold-mill statement) [PT-T23]; harder rolls
(115-125 HSD) held shape on strong foil [PT-T29]. Surface: heat stripes, stripes between spray
footprints, buckles after a spray is turned down and quarter looseness are documented in words
only; dyne is set mainly by the oil carried out and can fall from above 32 to below 30 within
12-24 h [PT-T29, PT-T30]; no source links oil, roll or strip temperature directly to dyne, gloss
bands or white streaks.

**Logs worth taking** (added to `recommended_next_measurements` for foil gauge or a battery
product): coil temperature before and after the final pass (<= 75 / <= 80 C), oil supply
temperature against 38-45 C (battery collector foil only, the product its sources are about;
without a window for any other), dyne at 0 h and 24 h.

**Softening of the coil (a recipe rule beside the coil limits, SPEC23 package 10).** With the
optional case section `recipe_checks` (section 5.3) the result section
`recipe_checks.softening` compares a coil temperature with published temperatures; the coil
limits of the thermal check and of `width.coil_temperature` and their verdicts are unchanged.
The coil temperature is the one entered (`coil_temperature_k`, with an optional `hold_time_s` at
that temperature), else the highest temperature of `width.coil_temperature` (the winding
temperature of a cooling coil, an upper bound, its flag repeated; the hottest point at the
longest hold time of a coil that warms), else the check is `NOT_ASSESSABLE` and says that it
needs a coil temperature (entered, or `width_model.coil_thermal`). Two rows, each with a status
and a sentence:

- Battery collector foil (`thermal_check.battery_coil_limits_apply`): above 90 C
  `ABOVE_90_C_ELONGATION_DECAY_REPORTED` with the published magnitudes (elongation falls with
  time above 90 C, by over 20 % at worst; a 98 C coil decays for over 60 days; coils at
  or below 80 C settle in 16-20 days [PT-T1 PT-T2 EX; the report did not see the figures]; flag
  `COIL_ABOVE_ELONGATION_DECAY_TEMPERATURE`), else `NOT_ABOVE_90_C`; the time above 90 C is the
  entered hold time, or the computed cooling curve's time to fall below 90 C (its own status
  when the coil warms, is at ambient, sits in surroundings at or above 90 C, or is still above at
  the longest hold time). The statement gives no minimum time: a hold time of zero still reports
  the statement. Other products: `NOT_APPLICABLE_NOT_BATTERY_FOIL`. The boundary itself is not
  defined by the source: the same report writes "above 90 C" and "elongation drops at >= 90 C",
  beside the limit "<= 90 C at the least" [PT-T1 PT-T2]. A coil at exactly 90 C is therefore
  read as within, by the one rule that the thermal check, the coil temperature section and this
  row share (`band_products.exceeds_published_maximum`: strictly above, relative tolerance
  1e-9), so the three never judge the same limit differently.
- Softening onset of the alloy group of `material.alloy` (`band_products.SOFTENING_ONSETS`):
  200-220 C for 8079 / 8021 and above 260 C for 1050 [TM-LB6 EX, figure values partly
  unreadable], 180 C for 8021 foil of 40 um heated at 40 C/h (heated at 10 C/h it softens from
  the start) [TM-LB18 EX]; and 1235-H18 "softens fast above 220 C", **a vendor statement**
  [BG-G43 VP] (listed by the second battery report under "not found"), applied only when the
  case enters temper H18 (another or no temper: `ONSET_STATED_FOR_ANOTHER_TEMPER`, the statement
  is not stretched; with `material.alloy_temper_stated` false the row says that the alloy and
  temper are a literature proposal). Per row `BELOW_PUBLISHED_SOFTENING_ONSET`,
  `INSIDE_PUBLISHED_ONSET_RANGE` (inside a range, at a single published temperature, or above an
  onset given as "above" a temperature) or `ABOVE_PUBLISHED_SOFTENING_ONSET`; the alloy's status
  is the highest of its rows (flag `COIL_ABOVE_PUBLISHED_SOFTENING_ONSET` inside or above); an
  alloy with nothing in the research (3104, for example) gets `NO_PUBLISHED_ONSET_FOR_THIS_ALLOY`,
  never a pass. The heating condition of each source is printed beside it: the onsets come from
  heating tests, not from a coil cooling down, so they are a rough guide, not a limit.

**This is a limit of the sources, not a choice**: only onset temperatures and the 90 C battery
statement are published, and no source gives a time-temperature limit per alloy for a coil, so
the check has no kinetics (no recovery or softening model, no equivalent time from the
activation energy of PT-T32; open point O17; register L-MAT-11). The mill-data demo has no coil
temperature (none entered and no `width_model.coil_thermal`): its softening check is
`NOT_ASSESSABLE`, the battery row says that it needs a coil temperature, and the onset row lists
the 1235-H18 vendor statement (above 220 C [BG-G43 VP]; the demo's H18 is a literature proposal)
as not compared for want of a coil temperature.

### 3.13 Mill limits and pass margins

A recipe check asks, per pass, whether the mill can do it. The opt-in case section
`mill_limits` (SPEC23 package 1; `physicroll/mill_limits.py`) is a record of the limits a mill
data sheet gives, and the result section `mill_limits` checks every pass against them: a rule
check, no physics [P3 section 1.6: "a mill-limit record ... and a rule check per pass. No
physics"]. Nothing in it changes a pass, a score or an evidence item, and no limit has a
default: an empty limit is unknown, not unlimited, and its row says it was not checked.

**The record.** Maxima (`max_separating_force_n`, `max_torque_per_work_roll_nm`,
`max_roll_mechanical_power_w`, `max_roll_surface_speed_m_s`, `max_exit_speed_m_s`,
`max_entry_thickness_m`, `max_coil_mass_kg`, `max_coil_outer_diameter_m`), one minimum
(`min_exit_thickness_m`), ranges `[min, max]` (`entry_reel_tension_range_n`,
`exit_reel_tension_range_n`, `bending_force_range_n_per_chock`,
`screw_position_difference_range_m`, `work_roll_diameter_range_m`,
`backup_roll_diameter_range_m`, `strip_width_range_m`), the main-drive power curve
(`main_drive_power_curve`, 1-20 points of roll surface speed and motor power), the
`drive_efficiency`, the `spool_diameters_m` and the required `provenance`. The six fields of
the older `operating.EquipmentLimits` keep exactly their names, units and meaning there;
`mill_limits.equipment_limits(section)` returns that record (the reel maxima are the tops of the
reel ranges). A maximum of zero is refused; a minimum of zero is allowed (no fraction of it is
formed).

**Frames.** Force: total roll force (both sides). Torque: one work roll, roll shaft. Roll power:
both work rolls at the rolls, `P_roll = 2*T*V_r/R` [D] with the roll surface speed
`V_r = u_x/(1 + f)` (`u_x` strip exit speed, `f` forward slip of the roll gap at any value, so
speed and power are continuous in the reduction; with `f` unknown, `V_r = u_x`, flag
`FORWARD_SLIP_UNKNOWN_ZERO_USED_IN_KINEMATICS`). A slip of 0.5 or more is unusually large: it is
used here all the same and flagged per pass (`FORWARD_SLIP_HALF_OR_MORE_USED_IN_ROLL_SPEED`; doubt
the roll-gap result of that pass); the 0.5 limit belongs to the roll-mark spacings only
(L-BITE-04). Motor power: `P_roll/efficiency`
on the motor shaft (no efficiency entered: equal to `P_roll`, flag `DRIVE_LOSSES_NOT_INCLUDED`).
The power curve is linear between its points and not extrapolated (one point: that power from
zero up to its speed). Reel tension FORCES over the whole width: entry `sigma_e*B*H`, exit
`sigma_x*B*h` (the case's tensions are stresses). Force, slip and torque are the nominal state
of the roll-gap model the engine used for that pass (the operating bite's model; the schedule
sweep row's model), read without a new bite derivation; a pass without a roll-gap result, or a
case pass with supplied roll-gap values (which carry no torque), is not checked where the check
needs one. Coil (case-wide): the exit coil of `width_model.coil`, mass `rho*pi*(R_o^2 -
R_i^2)*B` with 2700 kg/m3 [M: textbook value, not in the reports; flag
`COIL_MASS_DENSITY_FROM_MEMORY`], outer diameter and core against the spools (within 1 um); the
entry coil's outer diameter `kinematics.entry_coil_diameter_m` only. Self-check: `P_roll` equals
the bite's dissipation minus the net tension power of the pass heating to 1e-4 on every pass of
the demo (`power_balance` per pass).

**Statuses.** Per check `WITHIN_DECLARED_LIMIT` (equality is within), `OUTSIDE_DECLARED_LIMIT`,
`BELOW_DECLARED_MINIMUM`, `OUTSIDE_ENTERED_POWER_CURVE` (the speed lies outside the entered
curve), `FITS_A_DECLARED_SPOOL` / `NO_MATCHING_SPOOL`, and the not-checked words
`NOT_EVALUATED_LIMIT_NOT_ENTERED`, `NOT_EVALUATED_NO_BITE`,
`NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN` (negative torque), `NOT_EVALUATED_NO_MODEL`
(bending without `width_model.roll_stack`; tilt without the full-length stack, which runs only
with a tilt, an entry wedge or an off-centre strip, section 7.16; with it the tilt for a level
strip per level against the entered range, SPEC23 package 7),
`NOT_EVALUATED_ROLL_STACK_UNDECIDED` (with the roll stack: a level whose bending search or
state gave no value, with that search's own sentence; section 7.16),
`NOT_EVALUATED_ENTRY_COIL_MASS_UNKNOWN`, `NOT_EVALUATED_COIL_NOT_ENTERED`. Per pass
`pass_status`: `SOME_OUTSIDE`, `ALL_EVALUATED_WITHIN`, `WITHIN_WHERE_EVALUATED` or
`NONE_EVALUATED`; the same for the case-wide rows. `summary` gives the tightest margin of each
quantity and its pass. Top-level flags: `MILL_LIMITS_CHECKED`, `MILL_LIMIT_EXCEEDED_IN_A_PASS`,
`REEL_TENSION_BELOW_MINIMUM_IN_A_PASS`, `MILL_LIMIT_NOT_MET_CASE_WIDE` (a roll, strip or coil
size), `DRIVE_LOSSES_NOT_INCLUDED`, `COIL_MASS_DENSITY_FROM_MEMORY` and
`POWER_FROM_FOIL_BITE_WITH_LARGE_SLIP` (a foil pass whose bite carries the large-slip flag of
L-BITE-03: its power may be too high or too low, L-LIM-03).

**The mill-data demo.** `scenarios/band_diagnosis_mill_data.json` is the battery-foil demo with
a synthetic record from one second-hand foil mill listing [P3-M1 VP] (maximum force 5970 kN,
bending -250 to +400 kN "per side", 25 m/s, main drive 650 kW up to 25 m/s, unwind 1125-4355 N,
rewind 1875-2485 N, width 0.7-1.4 m) and the work-roll range of six listings, 230-280 mm
[P3 section 1.6 VP]; not this mill. The flatness loop, the zone step test and the friction-stripe
screen are left out, and the heat-share table uses its default, to keep the run short (about
38 s on this container with the roll stack of section 7.16, 33 s without); the passes and bites are those of the battery-foil demo. From
`artifacts/band_diagnosis/mill-data-demo.result.json`:

| pass | model | force kN | torque per work roll N m | forward slip | V_r m/s | P_roll kW | unwind / rewind reel N | outside or below | pass status |
|---|---|---|---|---|---|---|---|---|---|
| case pass (= F1) | experimental mattress | 1150.3 | 633.1 | 0.1896 | 10.928 | 102.50 | 2100 / 1440 | rewind reel minimum | `SOME_OUTSIDE` |
| S1 | hitchcock | 851.1 | 1807.8 | 0.0453 | 9.089 | 243.41 | 9360 / 5670 | unwind and rewind reel maximum | `SOME_OUTSIDE` |
| S2 | hitchcock | 734.7 | 899.8 | 0.0664 | 9.846 | 131.26 | 5184 / 3774 | unwind and rewind reel maximum | `SOME_OUTSIDE` |
| S3 | hitchcock | 883.7 | 814.8 | 0.0934 | 10.518 | 126.96 | 3468 / 2340 | - | `WITHIN_WHERE_EVALUATED` |
| F2 | experimental mattress | 1843.3 | 541.3 | 0.3079 | 7.646 | 61.32 | 1368 / 907 | rewind reel minimum | `SOME_OUTSIDE` |
| ALT1 | experimental mattress | 1785.2 | 940.6 | 0.3148 | 9.887 | 137.78 | 2100 / 1200 | rewind reel minimum | `SOME_OUTSIDE` |
| ALT2 | experimental mattress | 7425.3 | 496.6 | 0.4219 | 7.033 | 51.74 | 1140 / 605 | force (margin -1455.3 kN); rewind reel minimum | `SOME_OUTSIDE` |

Exit coil 2316 kg, 1.0 m outer and 0.3 m core diameter (no coil limit entered); work-roll
diameter 270 mm and width 1.2 m within the entered ranges; bending: since SPEC23 package 3 the
demo also carries `width_model.roll_stack` (assumed bearing and bender centres 2.2 and 2.0 m,
flat ground rolls), so the bending row compares the bending for a flat low-order profile with
the entered range: +111.0 kN per chock at the pointwise level and +114.0 at the kernel level,
within -250 / +400 (`WITHIN_DECLARED_LIMIT`, margins 289 and 286 kN per chock); the case pass
gains the stack's screw load per level (1206.5 and 1228.0 kN) against the 5970 kN maximum
(section 7.16).
Every power is far inside the 650 kW curve and every roll speed inside 25 m/s. Two readings:
the sheet passes S1 and S2 of the ASSUMED stock route need more reel tension than a foil-mill
listing allows (an assumed sheet route against a foil mill, not a finding), and **the reel's
lowest steady tension binds at foil gauge**, not its maximum: every foil pass asks the rewind
reel for less than its 1875 N minimum, as the research foresaw (P3 section 1.6: 750 kgf on
1.3 m x 12 um would be 471 MPa). The 12 um ALT2 force is above the listing's maximum; that bite
is already marked not credible (section 3.3).

### 3.14 Checking a set-up

The rest of this guide starts from what you see on the strip and shortlists causes. The set-up
check turns the same models round: for a product, a route and a mill, it lists per pass every
reject class the product can be rejected on, with the value the tool computes, the limit and
where it comes from, the margin and a plain status. It adds no physics: every value is read from
a result the engine already computes. **It is a margin from a screening model against a
literature or entered limit, not a verdict**: nothing sums the rows into a pass or a fail, and
nothing says whether a product is rejected. Register rows L-SET-02 to L-SET-08.

**How to ask for it.** The optional case section `setup_check` (section 5.3) needs only a
`provenance`; the product comes from `material.product` (or `setup_check.product`), the route
from `setup_check.route_labels` or, when null, from the schedule: the rows in order from the
first, each starting at the exit gauge of the one before, ending at the first row that does
not (the mill-data schedule gives S1 to F2 and leaves out ALT1 and ALT2, which restart at
50 um). An empty schedule checks the case pass alone. Without the section the result carries
`setup_check` as not supplied and nothing else changes.

**What a row is.** One row per reject class of the product's register (the reject register of
SPEC24 package 2: the product's acceptance-limit classes, the pass-and-mill classes and the mark
classes with an engine result). The status is one of 17 words: within or outside the limit;
within or outside for every estimate, or depending on the estimate, where the tool has two
estimates (the two tension-feedback levels of the roll model, the critical chatter speed with
and without the roll-gap damping heuristic, the roll force of the roll-gap model and the screw
load of the roll model), which are always shown together; no published limit; no limit
entered; a published limit without a model (pinholes at the last checked gauge, from the
product's own tables); a published window of the route, for information (earing, sag, cube
texture, torn surface, corrosion rate against the route's reductions); no model; set before or
after rolling (the tool cannot say); arises in the doubled pass; not known whether the last
pass is doubled; computed for the pass under study only; not assessable, with the reason; a
limit in another unit or condition, not compared (a wave height, a sag, an areal weight, a lot
average, a flatness after levelling); and "not assessed: needs your value" where the size of the
disturbance behind a value is neither entered nor published (the thickness change at a speed
change). The margin is `limit - value` for a maximum, `value - limit` for a
minimum, the smaller of the two for a range, and its fraction is over the limit (none for a
zero limit). A value at a limit is within it. A temperature has no ratio scale: its margin is
given in kelvin only, both temperatures in °C, and the temperature closest to its limit is named
apart by that margin.

**Where a limit comes from.** Every row says it, and the report's status column says it at a
glance: from the data sheet you entered, published (a standard, a catalogue limit, a published
screen band), computed by the tool itself (the critical chatter speed of the linear chatter
screen, the bending at which the roll model makes the work rolls touch, the trough threshold of
an isolated-span formula, the critical ridge height of the winding model), or a threshold the
tool sets (the forward slip of 0.005 for skidding). A limit the tool computes is a screening
number with the weaknesses of its model (register L-DYN-01 to L-DYN-04 for chatter); a chatter
row whose onset lies above the span-wave limit, where the engine itself says its chatter numbers
do not hold, is not assessable, and a scan unstable already at its lowest speed is outside, never
within. Rows against a computed or tool-set limit never head the table: they are listed apart as
"closest to a limit the tool computes itself". No sentence gives a margin as more than 100 % of
a limit; it gives the two numbers.

**Compared only where the limit applies** (owner's decision of 2026-12-22, issue 88). Three rows
show their value and the limit side by side, without a margin or a status against it, where the
limit does not apply:

- *Herringbone* (`NO_COMPARISON_OTHER_ALLOY`): the band is our reading of one laboratory
  series; the tool applies it only to Al-Mg alloys with 2 % Mg or more, here a 5xxx alloy (`band_signatures.hard_al_mg`: the magnesium entered
  decides, else a list of designations). Any other alloy, and one the tool does not know, is not
  compared.
- *Strength and elongation* (`NO_COMPARISON_NEEDS_TENSILE_STRENGTH`): the minimum is a tensile
  strength; it is compared with `setup_check.measured_strength.tensile_strength_pa`. Without one
  the flow stress of the last checked pass stands beside it for information.
- *Skidding* (`FORWARD_SLIP_NOT_USED`): where the foil roll-gap model marks its forward slip as too
  large (above `foil_bite.LARGE_SLIP`, 0.15), the slip is shown and not used.

**Per pass.** Every checked pass gets the mill-limit rows (force, torque, power, speed, the two
reel tensions, copied from the mill-limit check of section 3.13), chatter (operating speed
against the critical speed, both estimates), herringbone (pass reduction against the
0.40 / 0.45 bands, our reading of one laboratory series, applied to Al-Mg alloys with 2 % Mg or more), skidding (forward slip against the screen's 0.005),
the strip exit temperature against the published coil limit and against the oil flash point,
and the roll-gap model's range. The roll stack (bending for a flat strip against the bending
range, the bending at which the work rolls touch, the edge tension), the heat stripes, the
troughs, the coil ridge height, the reel gauge marks, the thickness change at a speed change and
the profile mismatch are results the engine computes for the pass under study only; the set-up
check gives them to every other checked pass by computing that pass on its own (below, "Every
pass"). With `per_pass: "case_pass_only"` they read "computed for the pass under study only" on
the other passes. The coil ridge height is the critical ridge height of the winding model for
the pass at hand with the coil sizes entered for the case (the gauge trend that gives it for
every schedule row is not computed on the set-up path). A pass whose roll-gap model gave no result, or whose foil-model force
lies outside the 0.9 to 2.3 kN/mm reported for battery-foil passes, is marked doubtful; its
rows stay (decision 7). The route rows hold pinholes, the strength (the entered mean flow stress
of the last checked pass against the standard minimum of its gauge band: a check of the entered
value, not a computed strength), the route windows, and the classes with no model or set before
or after rolling.

**Every pass (SPEC24 package 5).** Each checked pass other than the pass under study is
computed as the pass under study of its own case, on the lean set-up path (section 4): the case
with the pass replaced by that schedule row, an empty schedule and no set-up check. What each
such state takes from where (the result says it in `setup_check.per_pass_engine`, with a
sentence among the section's sentences):

| from the pass itself | from the case, the same for every pass | not carried to the other passes |
|---|---|---|
| entry and exit gauge, mean flow stress, friction coefficient, entry and exit tension, exit speed | strip width and work-roll radius; the roll stack as drawn (rolls, cambers, bending in use); the spray header, its nozzle levels and the roll thermal inputs; the coil sizes and coil cooling inputs; the oil, surface finish and strip entry temperature; the material and hardening law; stand, spans, gauge control, foil gauge control and mill limits | inputs entered for the pass under study alone: shape inputs, an entered bite heat, a measured strip temperature, the sideways stress in the spans, the loaded gap crown, the incoming crown, the incoming ridges, an entered roll-gap response |

The coil sizes of `width_model.coil` serve every pass (open point O13: a pass rolled onto another
coil is not described); so do the roll set, cambers and header (register L-SET-05). The pass under
study itself reads the main result. A pass whose own computation did not finish has its rows
"not assessable" with the error; a roll-stack level that did not converge is never read (its rows
are not assessable with the solver's reason); no row ever takes a number of another pass. The
pass's own coil winding temperature is shown beside its softening row where the product has one.
The sub-state of the pass under study, computed this way, gives exactly the main run's values,
and the sub-state of a pass equals a run with that pass as the pass under study
(`tests/test_setup_check_passes.py`).

*Which passes and how fast.* `per_pass` is `"all"` (default), `"case_pass_only"`, or a list of
route labels (only those passes are computed on their own; the others read "computed for the
pass under study only"). The states run in a process pool of the spawn context, `min(4, cores)`
processes or `per_pass_workers` (1 to 8); the number of processes never changes a number. A
script that calls `diagnose` with the set-up check must guard its top level with
`if __name__ == "__main__":`, as every spawn pool requires on Windows and macOS (the command
line and the app do), or set `per_pass_workers` to 1. Run time on the development machine (4
cores): the set-up demo (five passes, four of them computed on their own) takes
about 46 s with `per_pass: "case_pass_only"`, about 62 to 67 s with the default pool of four and
about 108 s with one process (each lean state 15 to 19 s for a sheet pass and 10 to 12 s for a
foil pass, one at a time); the pooled and the one-process results are identical.

**The doubled pass and products outside the screen.** A product whose last pass is doubled
(`material.final_pass_doubled` true, or the catalogue's "yes") is checked up to the pass before
it, and there the doubled pass's classes read "arises in the doubled pass, not modelled"; the
doubled pass itself is checked apart, as an estimate (below). Where the product gauge lies below the
last gauge of the route, the doubled pass is not in the route: every pass is checked and
`route.doubled_pass_in_route` is false. Where the
catalogue leaves it open and nothing is entered, the last pass is kept and its rows read "not
known whether the last pass is doubled" with the single-sheet reading beside. Can body and can
end stock (tandem or six-high mills) and brazing sheet and clad fin stock (layered strip) are
checked as entered with the catalogue's scope sentence first and the flag
`PRODUCT_USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE`.

**The doubled pass, estimated as one strip of twice the gauge** (SPEC29 package 12; register
L-THIN-05). When the last pass is doubled ("yes") the route is still checked up to the pass
before it, with `LAST_PASS_DOUBLED_NOT_CHECKED`, and the result gains `setup_check.doubled_pass`:
the doubled pass of the route as one strip of twice the gauge (`thin_gauge.one_strip`: entry and
exit gauge twice the sheet's, tensions as stresses, width and flow stress as entered, the case's
model rule with the half-space foil model below a 12 µm strip exit), with force, torque per work roll
and roll power against the entered mill limits (`limit_rows`, each status an estimate:
"estimate within the entered limit", "estimate above the entered limit", "estimate; no limit
entered"; where the one strip's roll gap is a not-credible thin fallback, "not credible: not
used" and no comparison), and per-sheet rows that need no roll gap (`per_sheet_rows`: the floor of the doubled
pass per sheet, the wrinkle rule, the pinhole tables at the sheet's gauge). Troughs and the gauge
tolerance per sheet are not formed (`not_built`, with the reason). The block says "an estimate",
names what it leaves out (the sheet-to-sheet interface, how the matt sides form, unequal sheets),
gives the pass heating [derived in SPEC29: the pack's strip temperature is that of one strip of
twice the gauge, each sheet carries half the heat] and the published force records of doubled
passes in the strip's class. It is never the headline (`headline` false, not in `sentences`) and
never counted (`counted` false, not in `status_counts`; its flag
`ESTIMATE_ONE_STRIP_OF_TWICE_THE_GAUGE` stays inside the block). The report adds the collapsed
part "The doubled pass, estimated as one strip of twice the gauge" at the end of the set-up part.

**The same checks for the double pass** (SPEC29 A13; register L-THIN-09, L-FRIC-13). When every pass
is computed on its own (`setup_check.per_pass` "all"), the double pass is too: `doubled_pass.pack`
holds the rows of the set-up table, formed from a state in which the two sheets are one strip of
twice the gauge (`physicroll/doubled_pack.py`). For a symmetric pack the plane between the sheets
carries no shear, so this is exact for the roll force of a slab model; it does not hold for unequal
sheets or slip between them. Force, power, speed, reel tension, bending, touching rolls, flatness,
chatter, skidding and temperature are those of the pack; the thickness tolerance is compared per
sheet, each sheet taken as half the pack, with the gauge variation the pass before leaves carried in.
Troughs, coil ridges and the build of the coil are left out with the reason (`left_out`). All rows
stay estimates: not the headline, not counted, read by no cause.

The friction decides the force. `doubled_pass.friction_range` gives the force at both ends of the
range of published double passes. A double pass proposed by the tool starts at 0.016 for a pack of 18
to 30 µm (`friction_start.PACK_ANCHORS`), backed out of eight published double passes with the
half-space foil model; the single-sheet value of 0.022 gave a median of 2.9 times the printed force
for the six thin ones, 0.016 gives 1.0 times, with 0.37 to 2.1 for one pass. That is a fit to
those records, not a check of the model. With it, 2 × 11 → 2 × 5.5 µm gives 1.5 kN/mm and 2 × 10 →
2 × 5 µm 1.8 kN/mm (`[run, SPEC29 A13, not a mill value]`), against 0.9 to 3.1 kN/mm printed for
doubled passes.

**Gauge measurement noise beside the budget** (SPEC29 package 15; register L-THIN-08). The
thickness row of the last checked pass carries `measurement_noise`: the thickness gauge's own
noise at two sigma, entered as `measurement.thickness_gauge.noise_m` (metres, above 0 and up to
10 um; kept in the validated case only when entered) or, without it, one supplier's stated
figure for a foil-mill X-ray gauge, ±0.10 um [TF-IMS VP], marked "a vendor's stated figure,
not your gauge's". It gives the noise as a share of the gauge and, where the row compares a
tolerance band, as a share of that band (±0.10 um uses 62 % of ±2 % at 8 um, 83 % of ±2 % at
6 um, 19 % of ±3 % at 18 um). It is not added to the budget's sum or root-sum-square: the
budget is the strip's variation, the noise is the reading's; the row's status, value and
sentence are unchanged. When the last pass is doubled, the record says that there the gauge
reads the two sheets together and the tolerance per sheet is judged by weight. The report shows
it as one sentence in the row's details.

**Rule rows of the doubled pass** (SPEC29 package 14; register L-THIN-07). The block carries
`rules`: published practice of the doubled pass, each row a rule that marks and never blocks,
with its source and read level and a status in words (inside published practice; outside it, a
mark; needs this input; for another case; shown with no published limit; refused, not modelled;
a reference). The rows: the reduction of the doubled pass against at most 50 % for a hard pack
[LG-CN45B EX] and against the 50 to 62 % of the published doubled passes [TF Part 3.1]; the exit
speed against their 350 to 750 m/min; the finishing work roll's roughness Ra (the arithmetic mean
height of the surface profile) against 0.03 to 0.06 um at 6.5 um per sheet and thinner; the
mismatch of the two entry gauges (no published limit; a cause of slip and buckling between the
sheets [TF-EP136 EX]); the partner of a 4.5 um sheet at most 6.5 um [TF-CN2022 EX]; the number of
sheets (more than two is refused as not modelled, and the estimate is then not formed); the width
at 4.5 um per sheet against 1050 mm (the standard) and 1350 mm (vendor pages); the matt side's
measured roughness Ra 0.45 to 0.62 um as a reference. The other sheet's gauges, the number of
sheets and the finishing roll's roughness are the optional case section
`setup_check.doubled_inputs` (`provenance`, `partner_sheet_entry_thickness_m`,
`partner_sheet_exit_thickness_m`, `sheets`, `finishing_roll_ra_m`; kept in the validated case
only when entered); without them their rules read "needs this input": none has a default. A rule
outside published practice adds `DOUBLED_PASS_OUTSIDE_PUBLISHED_PRACTICE` to the block's own
flags. The report shows the rows as a table in the doubled-pass part.
The engine writes the same estimate for a doubled case pass as `foil_regime.doubled_pass_estimate`
(information only: the cause path's bite stays one sheet of the entered gauge and
`DOUBLED_FINAL_PASS_NOT_MODELLED` stays). Probe on the battery-foil demo mill (185 MPa, 38 / 42
MPa, width 1 m; `[run, SPEC29 package 12, not a mill value]`), force per strip width of the pack
as one strip at friction 0.015 / 0.02 / 0.03:

| doubled pass (per sheet) | as one strip | kN/mm | model |
|---|---|---|---|
| 2 × 10.3 → 2 × 6 µm | 20.6 → 12 µm | 0.67 / 1.18 / 4.79 | mattress foil model at all three |
| 2 × 8.6 → 2 × 5 µm | 17.2 → 10 µm | 0.80 / 1.58 / 10.1 | mattress; half-space foil model at 0.03 |
| 2 × 9 → 2 × 4.5 µm | 18 → 9 µm | 1.08 / 2.49 / 16.15 | mattress; half-space foil model at 0.03 |
| 2 × 7.74 → 2 × 4.5 µm | 15.5 → 9 µm | 0.90 / 2.05 / 12.3 | mattress; half-space foil model at 0.03 |
| 2 × 7.22 → 2 × 4.2 µm | 14.4 → 8.4 µm | 1.00 / 2.66 / 14.0 | mattress; half-space foil model at 0.03; covered with a mark (4.0 to 4.5 µm per sheet) |
| 2 × 6.71 → 2 × 3.9 µm | – | refused below the doubled floor (4.0 µm per sheet) | – |

LG-CN45B prints 1800 ± 100 kN for 2 × 9 → 2 × 4.5 µm on a width it does not print (1.06 to 1.9
kN/mm on the 1.0 to 1.6 m assumed): the estimate at 0.015 lies inside, at 0.02 and 0.03 above
(a records view, not a judgement).

**Bending beyond the entered range (SPEC24 package 7 review).** Where the bending for a flat
strip lies beyond the data sheet's bending range at a roll-model level (the roll model then
searches exactly that range and finds no bending inside it), that estimate is outside the limit
by an amount not known: no margin number is given for it, and the row reads outside for every
estimate, or depending on the estimate when the other level is within. Without a data sheet the
roll model searches its own range of -500 to 500 kN per chock, which is no limit of the mill; a
level beyond it has no value. A row outside by an amount not known is named in the smallest-margin
lists after the rows outside by a known amount and before every row within, in class order among
such rows (it cannot be ranked by size).

**The smallest margin** among the rows against an entered or published limit is named per pass
and for the route (a range: its lower end; ties by the register's class order). It is named to
read first, never as a verdict on the pass.

**The two estimates of the roll model by name** (SPEC24 package 9). Each checked pass carries
`estimate_names`, the plain name of each roll-model level on that pass, read from the pass's
own feedback stiffness as the app does: the level with the larger stiffness reads "if strip
tension acts strongly on the gauge", the other "if strip tension acts weakly on the gauge" (in
the demo the pointwise level is the strong one on every pass). The row sentences keep the
internal names; the report shows them under these names (section 12) and keeps the internal
names in its provenance lines only.

**Product targets, the gauge budget and flatness (SPEC24 package 6).** The product's targets
are the catalogue's acceptance limits (its thickness tolerance classes and flatness limits, each
with its source and read tag); `setup_check.targets` (section 5.3) confirms them, picks one
thickness class, or replaces them with your own tolerance or flatness limit, and
`setup_check.targets_used` lists every target the table compares with and where it comes from
(`catalogue`, `catalogue_confirmed`, `entered`). Thickness and flatness are compared on the last
checked pass; earlier passes show their value only (the product's limit applies to the finished
strip), and behind a doubled last pass nothing is compared.

*Thickness* is a gauge-tolerance budget (`setup_check.gauge_tolerance`, formula in section 8.6):
the gauge variation the model expects from the stated disturbances at a held setting (the gap
mode of the foil gauge control, or a held screw position), **not a prediction of the mill's
gauge performance**. Each pass's gauge elasticities come from its own state; each disturbance
size times its elasticity is a contribution; the entry gauge of a pass varies as the pass before
leaves it (the first pass starts from the stock). The status uses the worst-case sum ("every
disturbance at once in the worst direction"); the root-sum-square ("if they are independent") is
printed beside. Two gauge responses are always shown together: with the gap open, and with the
work rolls touching outside the strip (the roll model's kiss stiffness of that pass; its other
level beside); where the rolls touch on no pass up to this one the two are the same number and
the row says so. Disturbance sizes are inputs: the tool's sources give a typical size for two
only, offered with source and read tag, never as your mill's: a hardness variation of 2 %, once
per revolution of the entry coil [TM-LC18 VP], and, for foil products, a stock thickness
variation of 5 % along the length [PK-S1 F]. Friction, tensions and speed read "not assessed:
needs your value" until you enter them, and the row names what it does not count. The
product's classes are read from the catalogue with the gauge and width band each names: a class
for another gauge or width, a lot or coil average (set by the mean gauge the mill holds, not by
the variation) and an areal weight are listed and not compared; the row takes the tightest class
that applies and says how many apply. A class judged by weight keeps the share of the
once-per-revolution part its mean over the weighed piece keeps (the piece of the standard,
taken as square, or `weighed_piece_length_m`; not stated: counted at full size, an upper bound);
a local class, and one whose standard does not say how it is judged (read as local, said in the
row), adds the edge drop of the roll model. No gauge control is credited unless you enter the
foil gauge loop; then only its effect on the once-per-revolution part, at that pass's speed, and
only where the loop is stable and its tension trim stays inside its limit (the row says which
case applies). The thickness change at a speed change is the speed term of the same budget for
the speed change you state (none published: "needs your value"); it rests on the tool's
placeholder law of friction against speed. Where the sensitivity run (Part B, below) re-solves
the pass's exit speed, the row takes its speed term from those states, at each friction end
(package 8); elsewhere it says that its term is the budget's own estimate, the mean slope of
the placeholder law between 2 and 25 m/s.

*Flatness* (`setup_check.flatness`) is the low-order shape of the roll model at the bending in
use plus the steady heat stripes, in the mill under tension, per roll-model level (the sum of
the two peaks, an upper bound on the peak of their sum), with the bending that would take out
the order-2 shape beside. It is not the whole flatness of the strip. It is compared with a
product limit in I-units measured in the mill, on-line under tension (the row says the line's
tension is not stated and the tool compares its steady peak, not a statistic of readings),
off-line without levelling (the row says the strip may relax after release) or without a stated
condition; a limit after tension levelling, a wave height, a number of waves per metre, a sag or
a height-to-length ratio reads "limit in another unit or condition: not compared" with the
limit named: no conversion from I-units is built (open point O6).

**What moves it, and how far a setting can go (Part B, SPEC24 package 7).** With
`setup_check.sensitivity` entered (section 5.3; null: not run) the check re-solves the chosen
pass, by default the last checked pass (every checked pass with `passes: "all"`, about five times
the states), as the pass under study of its own case on the lean set-up path, once per setting,
step and direction, and forms the table rows of every state with the same fillers as the table.
Twelve settings, each moved alone with the others held: exit speed, entry and exit tension (2 %
and 5 %), the exit gauge of the pass (2 % and 5 %; the next checked pass is re-solved from the
moved intermediate gauge and its margins are differenced too), oil inlet temperature (2 and 5 K),
bending (10 and 25 kN per chock), an added parabolic work-roll camber (2 and 5 um on radius),
spray level (the spray heat-transfer coefficient stands for it, 2 % and 5 %; the flow exponent of
SPEC22 links the two), coolant temperature (2 and 5 K), work-roll radius (2 % and 3.5 %, a
regrind), roll roughness (2 % and 5 %) and the strip temperature at the entry coil (2 and 5 K);
tilt is left out (open point O10). A setting whose input is not entered (no roll stack: bending
and camber) reads not available with the input it needs. Every cell (`cells[]`: pass, setting,
class, estimate) is a central difference of the table's margin in its own unit per unit of the
setting, at the small and the large step; nothing is divided by a base value, and a temperature
gets kelvin per unit. Statuses: **linear** (the two steps agree within 15 %, plus what the model
resolves), **not linear** (both slopes printed), **"the model has no link here"** (the register's
table of links has no path from the setting to the class, and the four states give exactly the
base value), **"no effect at this point (below what the model resolves)"** (linked, but the change
is at most ten times the largest difference between the base state and the base state re-solved
with the roll-stack, roll-gap and search tolerances tightened tenfold; stored per class in
`accuracy`; no number is printed), **changes within the step** (the roll-gap model, the rolls
touching outside the strip, the active check, the nearer end of a window or the estimates change
between the states of a difference; a margin that only crosses its limit keeps its slope),
**failed** (a state did not finish; its reason; the run goes on) and **not assessable** (the row is
not assessable at the operating point). Speed, oil temperature and roughness, which act through
the oil film (P4R 3.5), run at two friction ends (package 8, below). "What
moves it" (`moves[]`): for each margin at risk of the pass (the five smallest margin fractions and
any below 10 %, and the temperature closest to its limit) the three settings with the largest
change per step, with the direction, and the settings without a link listed apart. Windows
(`windows[]`), per setting and direction: the linear estimate of the change at which the first
margin against an entered or published limit is used up, over every estimate of every such row
(the smallest names the row and the estimate that sets it), then one re-solved state at that
change: the window holds when the named margin is within 2 % of its limit there and no other is
beyond 2 % of its own; otherwise it reads "the linear estimate does not hold" with the bracket the
two states give. A window is bounded by the bending range and the work-roll diameter range of the
data sheet where entered, the roll model's own search ranges for bending and camber, the gauges
of the pass and the next for the exit gauge, else +-50 % of the setting or +-20 K (never below
0 °C); "no margin ... is used up within the range searched" is a result, checked by one state at
the range end. A row that has a margin at the operating point and none in the check state ends the
window: it reads "not established beyond the steps of the difference", with the row, its status
there and the reason. A row that is outside its limit in the check state by an amount not known
(the bending for a flat strip beyond the data sheet's bending range) is not a lost row: at the
linear estimate the window holds when an estimate of that row with a number is within 2 % of the
limit there, else it reads "used up by this change, by an amount not known"; at the range end the
margin is used up somewhere between the larger step and the end of the range, which the sentence
gives (no further state). A setting with no link to any
margin of the table gets no window and no state ("the tool has no link from it ... a gap of the
model"); one linked only below what the model resolves says so and is checked at the range end.
Once per pass (`pass_statements[]`): the margins already outside their limit at the operating
point, each with the settings that would bring it back within (linear estimates from the two
steps, not checked by a re-solved state, and what the same move uses up first), and the rows not
assessable at the operating point, which no window counts; the windows are then given among the
margins within their limits, one line per setting (`setting_windows[]`, both directions in one
where they agree). In "what moves it" the margins against entered or published limits come
first, those against limits the tool computes itself after them, said so. Register rows L-SET-09
and L-SET-10.

**Speed made to act: two friction ends (SPEC24 package 8).** With friction as an input (always,
in a band case) and the strip's share of the bite heat as entered, speed reaches neither the
roll gap nor the strip temperature, and oil temperature and roughness reach nothing at all. The
exit speed, the oil inlet temperature and the work-roll roughness are therefore run at each
friction end that applies, each end with cells, windows and its own words in the one line per
setting: **"friction held"** (the case as entered: package 7's states, its cells reproduced
exactly), and **"friction from the tool's unfitted placeholder law"**: in every moved state the
friction is set by the offset law of the speed-consistent chatter scan (section 8.4; one helper,
`band_process.offset_friction_law`, shared with the scan, whose results are unchanged),
`mu = mu_used + [mu_law(state) - mu_law(operating point)]`, floored at the law's valley
friction, with the inlet-angle radius, forward slip and mean pressure held at the pass's own
base bite; and the strip heat share follows the computed share of the heat partition in the
same offset form, `share = share_used + [share_computed(state) - share_computed(operating
point)]` [derived in SPEC24] (exact for the bite as the only heat source; with roll-end heaters
entered the computed share does not hold their heat, and the cells and the line carry
`HEATERS_NOT_IN_HEAT_SHARE` and "the edge heaters' heat is not in this estimate"). With the
load-sharing closure entered its law is a third end ("friction from the load-sharing law");
with `use_computed_friction` the case's own end is the law's fixed point and "friction held"
holds friction (and the heat share) at the base state's values; every state of the run then
solves the fixed point at a tenth of its tolerance and the accuracy state at a hundredth (at the
default tolerance its convergence, 42.3 kN of roll force on the coarse F1 test pass, hid the 15
kN the force moves over the 2 % speed step), and the table is compared with the run within its
own convergence, measured by one more base state at the default tolerance. A link the table of links
declares absent at an end is checked by equal states at that end (exactly, or within four
floating-point spacings at the row's scale where the model's own arithmetic cancels only to
rounding); "no link" at one end
is never read as a clean window: the line gives each end its own outcome. Once per pass the
statement says what the ends are and are not: "Friction at this pass is your value 0.03; how
it changes with speed is not known", the two ends, each one of the tool's assumptions and not
a limit of what the mill does, the law's slope at the pass, and that the placeholder law is not
fitted, that published measurements on steel show another shape (friction falls quickly with
speed, then levels off, measured on a steel pilot mill, TR-BOE20; this shows the form of the
law, not its size for aluminium foil), so a mill can lie outside both ends, and that the tool's
sources hold no such measurement for aluminium in kerosene (A2). The speed term of the gauge budget (`speed_terms`) is
the run's own cell of the roll force against the exit speed at each end over the budget's gauge
responses; the speed-change row uses it (an end with no link gives no number and is named) and
the roll-force margin cell gives the same slope (checked). The thickness sum keeps the budget's
own speed term and says so. Register row L-SET-11.

**A friction law you enter** (`tribology.speed_law`, SPEC25 package 1; input in section 5.3,
the law in section 8.1). With a law entered, the exit speed gets one more named end, "friction
from the law you entered", with its own cells, window and words in the line per setting, after
the tool's ends; it is never merged with them into a range. In every moved state the friction is
the law's at the state's exit speed, anchored at the friction the pass's base state used at its
own exit speed (at that speed it gives that friction exactly), and the strip's share of the bite
heat follows the computed share as at the other law ends. The oil inlet temperature and the
roughness do not enter the law, so they are not run at this end. Where the law gives no friction
(below the speed a power law is valid from) or one the roll gap refuses (not above zero, or
above 0.3), no state is run: the cell reads "no value" with the reason (statuses
`OUTSIDE_LAW_RANGE`, `BITE_REFUSED`), never a clamped friction or another end's number. The
once-per-pass sentence keeps its words for the tool's ends and adds, for example: "With the law
you entered, the exit speed is shown at one more end, "friction from the law you entered"
(power law, exponent 0.3, used from 0.4 m/s; anchored at the friction of this pass at its exit
speed; -0.000692 per m/s at this pass). That law is your statement about the mill, from: ...
The tool does not check it, and the oil inlet temperature and the work-roll roughness do not act
through it. A mill can lie outside every end, this one included." The report's windows table and
the app's window cards show the end as one more named row. Without the law every result is
unchanged. `tests/test_speed_law.py`.

**The demo.** `scenarios/band_diagnosis_setup_check.json` is the mill-data demo with the planted
causes removed (every nozzle at full flow, no valve event, no strip-temperature scan, no band
observations), the case pass moved to the final pass F2, the route S1 to F2 entered, and the
coil temperature and foil gauge control sections ASSUMED with the tool's own test values.
`artifacts/band_diagnosis/setup-check-demo.result.json` holds 119 rows over five passes and
the route: 27 within the limit, 6 outside, 8 within for both estimates, 6 outside for both
estimates, 8 not compared because their limit does not apply (5 herringbone, 2 skidding, 1 strength), 18 without a published limit, 11 without an entered limit, 1 pinhole limit without a
model, 6 without a model, 1 set after rolling, 21 not assessable, 1 limit in another unit and 5
"needs your value"; since every pass is computed on its own (package 5) none reads "for the pass
under study only" (before: 36 such rows), and since package 6 none reads "comparison not in this
version" (before: 15: thickness, flatness and the speed-change gauge on each pass). Thickness on
F2 with the two typical sizes only (hardness 2 %, stock 5 % at the S1 entry) is 6.64 % of the
gauge with the gap open and 3.76 % with the work rolls touching outside the strip (worst-case
sum, the edge drop of 0.237 % included because the standard does not say how it judges; 3 % and
1.86 % root-sum-square), against the ±3 % of GB/T 33143 ultra-high precision, the tightest of the
three classes that apply at 18 µm (T/ZZB 1203's ±2 % is for 10 to 16 µm): outside for both
estimates. Since SPEC29 A12 the standard's ordinary class (±5 %) is the one compared when no class
is entered, and a tighter class reads "not ordered". F2's own hardness term is 1.83 % (gap open) and 1.26 % (rolls touching); with F1's
hardness carried and nothing else the arithmetic gives 2.87 % and 1.77 %, the planner's worked
budget. The entered foil gauge loop is credited on no pass: the tension trim it would need (34 to
48 MPa on F1 and F2) is far above its 10 % limit. On S1 to F1 the gauge rows show their value
only (7.08, 8.23, 8.23 and 7.6 % with the gap open). Flatness on F2 is 72.7 and 568 I-units at
the two roll-model levels (low-order shape at no bending in use; no heat stripes above the
reporting threshold), with the bending that would take out the order-2 shape, 303 to 306 kN per
chock, beside; battery foil's limits are wave heights, so it is not compared. The speed-change
rows read "needs your value". The smallest room to an entered or published limit is still the
rewind tension on S1. Per pass S1, S2, S3, F1, F2 the force between the work
rolls outside the strip is 0, 0, 0, 54.4 / 61.1 and 507 / 513 kN (pointwise / kernel level),
the bending for a flat strip 0.7 / 1.2, 38.2 / 38.5, 61.4 / 61.8, 118 / 121 and 303 / 306 kN per
chock, and the coil winding temperature 54.8, 51.5, 57.1, 60.3 and 66.1 °C. The work rolls touch
outside the strip on F1 and F2 (no bending in use against an onset at 27.6 / 29.5 and 241 /
244 kN per chock); on S1 to S3 they would touch only below -125, -70.4 and -36.6 kN per chock.
On F2: the roll force 1.84 MN against the
5.97 MN maximum from the data sheet (room 4.13 MN); the rewind tension 0.907 kN, outside the
1.88 kN minimum by 0.968 kN; the bending for a flat strip 303 and 306 kN per chock, inside the
-250 to 400 kN per chock range at both levels; the work rolls touch outside the strip at both
levels (no bending in use against an onset the roll model computes at 241 and 244 kN per chock);
the herringbone reduction 40 % beside the 40 to 45 % band, not compared (AA1235 is not a hard
Al-Mg alloy); the flow stress 180 MPa beside the 175 MPa minimum tensile strength of the 15-20 µm
band, not compared (none entered); the forward slip 30.8 %, not used; pinholes: the
product's own table (T/ZZB 1203) has no number at 18 µm. The chatter rows of F1 and F2 are not
assessable: their onset without the damping heuristic lies above the 849 Hz up to which the span
model holds. The smallest room to an entered or published limit on the route is the rewind
tension on S1 (5.67 kN against the 2.48 kN maximum of the data sheet); the closest to a limit the
tool computes itself are the chatter rows of S1, S2 and S3. These are a synthetic route checked
against a synthetic mill record, not a finding about any mill.

Part B of the demo (`setup_check.sensitivity: {passes: "last_checked"}`, every setting) runs on F2: 68 lean states (the base, the tightened base, 48 stencil states and 18 window checks; the oil inlet temperature, the roll roughness and the coil start temperature have no link to any margin of the table, so they get no window and no state), about 3.2 min with four processes on the development machine (the whole demo 4.2 to 4.5 min, of which about 65 s are the table). Every one of the twelve settings is available. Of the 216 margin cells, 70 are linear, 80 read "the model has no link here", 6 "no effect at this point" and 60 are not assessable (the chatter, edge-tension, trough, coil-ridge and profile-mismatch rows, not assessable in the table); none is not linear, none changes within the step and no state failed. The research's F2 cells come back (P4R 3.4): the strip exit temperature falls 3.69 K per 100 % of entry tension, the pointwise kiss force has an elasticity of -4.38 / -4.42 to the product gauge, the roll force -2.94 / -2.96 to it and +2.16 to the work-roll radius. The pass statement: the thickness budget and the rewind tension are outside their limits at the operating point; a fall of the exit gauge of about 5.31 um would bring the thickness budget with the rolls touching back within (linear estimate, not checked), but the same move first uses up the bending for a flat strip after about 1.58 um (since the herringbone band is not compared for AA1235, issue 88; before: the band, on which the pass sits); no setting brings the rewind tension back within its range searched. What moves the margins at risk most: the thickness budget by the exit gauge, the work-roll radius and the exit tension; the rewind tension by the exit tension and the exit gauge only; beside, the touching rolls (a limit the tool computes) by the exit gauge, the roll radius and the bending. Windows, one setting at a time: the entry tension can fall by about 6.75 MPa (17.8 %) before the unwind tension reaches its minimum (checked); the exit gauge lowered by about 1.58 um takes the bending for a flat strip above 400 kN per chock; the exit speed (with friction held), the bending, the spray level, the roll radius and the coolant temperature (its link below what the model resolves) use up no margin in their ranges either way, and the entry tension, the exit tension and the exit gauge none when raised (each checked at the range end); lowering the exit tension to 21 MPa and adding 200 um of camber take the bending for a flat strip beyond the data sheet's bending range (above 400 and below -250 kN per chock) at both levels, by an amount not known, so that margin is used up somewhere between the larger step (2.1 MPa, 5 um) and the end of the range; taking camber off uses it up at about 16.3 um (kernel level; pointwise 17.1 um), checked: in that state the pointwise level needs 397 kN per chock, within 2 % of the 400 kN limit, and the kernel level lies beyond the range.

With package 8 the demo's Part B runs 86 states: the 68 above (the cells and windows with friction held are those of package 7, unchanged) and 18 at the placeholder law's end (four stencil states for each of the exit speed, the oil inlet temperature and the roll roughness, and six window checks); Part B took about 4.1 min instead of 3.3 min with four processes on the development machine (the whole demo about 5.1 min). On F2 the placeholder law falls by 0.00204 per m/s at the pass. With friction held the exit speed uses up no margin in its range either way, and the oil temperature and the roughness have no link; with friction from the placeholder law the exit speed uses up none when raised, but lowered by about 1.61 m/s (16.1 %) the bending for a flat strip goes beyond the 400 kN per chock top of the data sheet's range at both levels, by an amount not known (used up between 0.5 and 1.61 m/s); a rise of the oil inlet temperature of about 11.6 K and of the roughness of about 48 % do the same, and their falls use up no margin in the range. The roll force changes by -271 kN per m/s at the law's end (a force elasticity to speed of -1.47), which gives a speed elasticity of the gauge of -0.496 with the gap open and -0.34 with the rolls touching, against the budget's own -0.451 and -0.308 from the mean slope (the 0.045 of section 8.6); the speed-change rows still read "needs your value". On the coarse F1 test fixture the force elasticity to speed at the placeholder end is -1.14, the research's figure (P4R 3.4).

**Roll force in place of friction.** A plant knows per pass the roll force its load cells
show, not the friction. A route row and the pass under study may carry that force
(`measured_roll_force_n`) with the friction left empty (section 8.5.1): the friction is backed
out of the force in the pass's own roll-gap model and every checked pass is computed with it.
Each checked pass then carries its friction and where it came from
(`setup_check.passes[].friction_source`: `entered`, `backed_out_of_logged_force`,
`computed_closure`, with its words). A logged force is the screw load: where the pass's own
roll-stack state (the main result for the pass under study, its own sub-state for the others; a
level that did not converge is not read) carries a force on the screws other than the strip's
(roll contact outside the strip, or a bender share), the friction backed out of the whole force
is the upper end of what the force allows, and the pass's own state is computed there; the lower
end is the friction backed out of the force less the largest such force of that state, on the
same model (`roll_contact`: `ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT`; `ROLL_CONTACT_NOT_IN_FORCE`
when the whole force is on the strip; `ROLL_CONTACT_NOT_ESTABLISHED`; `NOT_COMPUTED_FOR_THIS_PASS`
without a roll stack, with the sentence that the friction is lower if the rolls touch). The
interval is stated, not refined; it is a lower end only because the roll contact grows with
friction at a held gauge, measured on the demo's two foil passes only. It is named wherever the
pass's friction is named and kept apart from the flow-stress dependence: one uncertainty comes
from the roll contact, the other from the flow stress, and they are not added. The logged force
holds only the roll force against the mill's maximum; the rows that rest on the split between
flow stress and friction are marked (from `band_process.FORCE_HELD_RESULTS`).

**A row's status over the friction range.** The range is all the logged force tells, so a row's
status is stated only where it holds over the whole range. A pass whose range comes from the roll
contact is computed once more at the lower end (one more lean state per touching pass, solved as
Part B solves its states, through the same pool of processes), and every row of its table is
formed at both ends (`setup_check.merge_friction_ends`; the roll model's two levels stay inside
each end). The same kind of status at both ends (within, outside, or depends on the estimate):
the row keeps it, its value cell shows the value over the range ("1.63 to 2.35 MN over the
friction range") and its margin cell both ends ("at 0.0283: within the limit, 4.34 MN of room
...; at 0.0334: ..."); its margin is the smaller room. Different kinds: the status
`DEPENDS_ON_THE_FRICTION_RANGE` ("depends on the friction within the range your force allows",
the mark of a row that depends on an estimate; register `reject_register`), with both ends in
words; such a row is never named "outside" or "within", and the headline orders it as a row that
depends on an estimate: by its smaller room (an end outside by a known amount first, an end
outside by an amount not known after those, then by room), and names it in its own words. A
lower-end state that fails, or one in which a level of the roll stack that converged at the upper
end does not converge, makes every row that comes from the state read "not established over the
friction range" with that end's reason, never the upper end's status alone; a row that uses
neither friction nor flow stress (the reel tensions, the herringbone screen) keeps its status.
The route rows, the gauge variation a pass carries into the later passes, the along-coil parts,
the sensitivity run and, for the pass under study, every section of the result outside the
set-up check read the pass at the upper end only and are not repeated at the lower end; the
condition line names those of the pass.

The demo `scenarios/band_diagnosis_setup_check_forces.json`
is the set-up demo with the sensitivity run off and every route friction left empty, the logged
forces being the screw loads the tool computes for the set-up demo at its own friction, rounded to
three figures (synthetic, not a mill). Since SPEC29 A12: S1 1.15 MN, S2 1.05 MN, S3 898 kN, F1
1.08 MN, F2 2.09 MN. S1, S2 and S3 back out 0.0448, 0.0449 and 0.0304 in the sheet model (made
with 0.045, 0.045 and 0.0304); F1 0.0257 (made with 0.0249) and F2 0.024 (made with 0.022, 9 %
above it) in the half-space foil model, because part of the force goes through the roll contact.
The logged forces allow 0.0246 to 0.0257 on F1 and 0.0211 to 0.024 on F2 (a strip force of 1.47
to 2.09 MN over the friction range on F2). Every row of both passes has the same kind of status at
both ends.

With the inputs before that change (`tests/fixtures/scenarios_before_a12/`), which show a row that
depends on the friction range, the forces were those at friction 0.03: S1 852 kN, S2 736 kN, S3 885 kN, F1 1.21 MN, F2 2.35 MN.
That run (56 s on the development machine,
4 cores, of which about 9 s are the two lower-end states of F1 and F2): S1, S2 and S3 back out 0.03, 0.0301 and 0.03 in the sheet model (the whole force on the
strip; within the rounding of the force); F1 0.0309 and F2 0.0334 in the mattress foil model,
F2 11.3 % above the 0.03 the forces were made with, because part of the force goes through the
roll contact (in F2's own state at that friction 723 kN, the larger of the two levels); the
intervals the forces allow are 0.0297 to 0.0309 on F1 and 0.0283 to 0.0334
on F2, both around 0.03. Every row of F1 has the same kind of status at both ends. On F2 one row
does not: the bending for a flat strip is within the bending range at the lower end (137 to 140
kN per chock of room) and above its 400 kN per chock top by an amount not known at the upper
end, so it reads "depends on the friction within the range your force allows" (at 0.03, in the
set-up demo, it is within: 303 to 306 kN per chock). Computed at the upper end alone it read
outside: the reason the rows are formed at both ends. On F2 the route rows and the sections of
the result outside the set-up check are at 0.0334 only. The headline of the route (the rewind
tension on S1) is unchanged; F2's own closest row is the thickness, outside the limit for both
estimates at both ends. Register L-FORCE-04; `tests/test_setup_check_forces.py`.

**The full-length roll model beside the rows** (SPEC30 package 8; register L-MACH-10). The rows of the table read the symmetric half roll model. Where the full-length model applies
(a tilt, an entry wedge, a strip off centre or a one-sided header), the profile, bending
range, roll kiss, edge tension, flatness and thickness rows carry `one_sided`: per level the
tilt for a level strip, the kiss force near and far side, the edge I-units near and far, the
exit wedge and why the model applies, with one sentence ("The one-sided part is not in this
row: the full-length roll model needs 0.927 µm of tilt for a level strip (pointwise level),
and the rolls touch with 270 kN on the near side and 269 kN on the far side."). The row's
value, status and margin are unchanged. `setup_check.full_length` lists the same facts per
pass for one short table. With a strip off centre the thickness row says why it lost the
estimate with the rolls touching and the roll model's edge drop (`rolls_touching_reason`).
No bending or kiss search is made on the full-length model.

**Between the passes** (SPEC30 package 6; register L-SET-13). A coil waits between two passes
and cools, but the table takes every pass at the strip entry temperature you entered. Enter the
waits of the production log as `setup_check.between_passes`: `wait_before_s`, seconds per route
pass after the first (0 to 1e7; 0 is straight on), and `provenance`. The pass after a wait
enters at the coil temperature the coil section's own cooling gives: the coil wound at the exit
of the pass before, at its exit gauge, on the coil sizes of the case (`width_model.coil`), with
the coil cooling inputs (`width_model.coil_thermal`, including the gap between the laps). The
coil mean is used; the hottest point and the outer surface are shown beside. Every strip
temperature of that pass moves by the difference (exact with the heat share entered; with the
computed heat share or the rate-temperature flow stress `exactness` reads
`ENTRY_TEMPERATURE_CHAIN_APPROXIMATE`). The block `setup_check.between_passes` lists per pass the
wait, the entry (mean, hottest point, outer surface), the exit, the shift and where the entry
comes from; the fire row, the softening row and the speed states read the shifted value (added
keys `entry_temperature_offset_k`, `value_at_entered_entry_k`,
`strip_exit_temperature_with_waits_k`). For a battery collector product the final checked pass is
compared with the published 75 °C entering and 80 °C leaving it and the 90 °C elongation
statement [PT-T1, PT-T2 EX], with "at least 10 h of natural cooling before the final pass" [PT-T1
EX] beside. On the along-coil worked example, 4 h before every pass after S1 gives F2 in at
65.1 °C (hottest point 68.6 °C) and out at 91.2 °C; 10 h gives 43.0 °C and 69.0 °C. The main
result, the recipe's proposal (its record says so) and the search for sources of marks keep the entered
value. Without the coil inputs the block reads not computed and nothing moves. A screening
estimate, not compared with a mill.

**Strip break indicators** (issue 95; register L-SET-14 to L-SET-16; `break_indicators.py`). The
block `setup_check.break_indicators` sets rules of thumb beside each checked pass. It is formed
last, from the finished rows, and nothing reads it: `status_counts`, `weakest`, the flags and the
sensitivity run are the same with and without it. Per pass `passes[].rows[]`, each with a
`status` of its own (`IN_A_PUBLISHED_BAND`, `STATED_FACT`, `SEE_THE_ROW`, `NOT_ASSESSED` with the
reason), its `share`, `share_range` where two estimates differ, and `band`:

- `entry_tension_share`, `exit_tension_share`: the tension over the strip's strength, in the
  bands of a manual for cluster mills on steel [PG-SENDZ EX]: up to 20 % usual, 20 to 30 % when
  conditions allow, 30 to 50 % high, above 50 % extreme.
- `edge_tension_share`: the exit tension plus the deviation of the row `edge_tension`, at the
  tighter edge, per level of the roll model.
- `ramp_tension_share`: the set tension of a reel plus the largest tension error of the along-coil
  block that raises it while speeding up or slowing down, without and with inertia compensation.
- `chatter`: a pointer to the row `chatter_marks`.
- `trim_reduction` (only with `stock.trim_thickness_m`): 1 - h_exit / h_trim, a fact; no
  threshold is published.

The strength (`passes[].strength`) is uniaxial, as the rule is on the yield point: the hardening
law's flow stress before the pass (entry tension) and after it (the others) where that law sets
the flow stress, without the rate and temperature factor of the roll gap; else the mean flow
stress of the pass for all, and the row says which way that errs. `stock` sets the entered stock
beside two producers' printed requirements [PG-LIY15, PG-WANG20 EX]: thickness within ±3 %
(strict ±2 %; `disturbances.stock_thickness_fraction`, only when entered), flatness within 15
I-units, crown within 1 % of the thickness. On the along-coil worked example F2 has 21.1 %
(entry), 23.3 % (exit) and 24 to 42.1 % in the speed changes (with and without inertia
compensation).

**Output and drive energy** (issue 95 rank 7; register L-SET-17, L-SET-18; `output_energy.py`). The
block `setup_check.output_energy` is formed after the break indicators and, like them, read by
nothing else. With the density `rho` = 2700 kg/m³, the width `w`, the exit thickness `h`, the exit
speed `u` and the coil mass `m`, per checked pass (`passes[]`) and for the route (`route`):

- `strip_length_out_m` = m / (rho w h) and `rolling_time_s` = length / u; where the along-coil block
  has a timeline for the pass, the strip it rolls and its total time (`time_from`).
- `output_t_per_h` = the mass rolled over that time; `output_with_handling_t_per_h` (only with
  `setup_check.handling`) = over the rolling time plus the handling time, once per pass.
- `energy.mill_drive_kwh_per_t` = `mill_limits.passes[].motor_power_w` / (rho w h u), the low and the
  high value (they differ where a logged force gives a friction range);
  `energy.rewind_reel_kwh_per_t` = exit tension / rho; `energy.together_kwh_per_t` their sum;
  `energy.unwind_reel_braking_kwh_per_t` = entry tension / rho, given and not taken off.

The coil (`coil`) is the entry coil of the first computed timeline, else the wound coil of
`width_model.coil`, the same on every pass; without either the time is per kilometre
(`rolling_time_s_per_km`) and the length is null. The route adds the times and the energies; a pass
without an energy leaves the route's `NOT_ASSESSED`. On the set-up example the mill drive needs 16.3,
12.6, 18.9, 22.5 and 29.2 kWh per tonne on S1 to F2 and the rewind reel 3.6 to 4.3, together 119 for
the route, against published foil plant totals of 1000 to 2000 [PG-EAA18, PG-EAA25 FT; PG-GB21351
EX]; F2 rolls 2.1 t/h.

**Surface for coating** and **final anneal** (issue 95 rank 9; register L-SET-20 to L-SET-24;
`after_mill.py`; the two judgements in
[anneal-tempers-and-last-pass-roughness.md](research/band-screening-2026-11/anneal-tempers-and-last-pass-roughness.md)).
Two blocks formed last, read by nothing else, each present only where it applies:

- `setup_check.surface_for_coating`, for the three battery collector foils. `wetting`: the
  requirement of the reject register, the published lines that move the wetting tension (`movers[]`
  with `text`, `read`, `sources` and `applies`, which the inputs `corona_at_slitter` and
  `time_to_coating_s` set), and no predicted value. `roughness`: `foil_roughness_m`, the roughness
  of the last pass's work roll (`status` `LAST_PASS_ROLL`: `last_pass_roll_roughness_rq_m`), else
  the mill's (`MILL_ROLL`: `tribology.surface_finish`, else `lubrication`), taken as about equal
  across the rolling direction after one pass [PK-S3, PK-S27], and its `relation` (`BELOW`,
  `INSIDE`, `ABOVE`) to the claim Ra 0.15 to 2.0 µm [P4-US974 EX]. The claim is for both directions;
  the relation is for the across direction only. `hint` is set when a mill value above 0.17 µm
  stands in, `reference` gives the published finishing rolls and foils, `caveats[]` the notes;
  `NOT_ENTERED` without a roll roughness or with a starting point's typical value.
- `setup_check.final_anneal`, for a product annealed after the last pass. `annealed_from` is
  `ENTERED_TEMPER` or `CATALOGUE` (`form` `FULL`, soft tempers) or `ENTERED_PARTIAL_TEMPER` or
  `CATALOGUE_PARTIAL` (`form` `SHORT`: an H2 temper, or every temper of the catalogue O or H2).
  Full form: the rule 0.1 <= w / sqrt(Ra t) <= 0.6 [GP-D2 EX], w the width in m, Ra the mean of
  both faces in µm, t in hours, read as `time_range.time_s` = [w² / (0.36 Ra), w² / (0.01 Ra)] hours
  in seconds. `time_range.roughness_from` is, in this order, `STRIP_ROUGHNESS`, `LAST_PASS_ROLL` or
  `ROLL_ROUGHNESS` (the mill's roll; all Rq, read as Ra); `doubled_sentence` is set when a roll's
  figure stands for a last pass rolled doubled (`material.final_pass_doubled`, else the catalogue).
  For w = 1.2 m and Ra = 0.2 µm: 20 to 720 h. `temperature.status` is `BELOW_THE_END_POINT`,
  `AT_OR_ABOVE_THE_END_POINT`, `MORE_THAN_100_K_ABOVE` or `ONE_NOT_ENTERED`; `time.status` is
  `SHORTER`, `INSIDE`, `LONGER` or `NO_RANGE`; `facts[]` are the published lines on sticking and
  stains. Short form: `rule_sentence`, `rule_range`, `time_range` and `time` are null,
  `time_range_sentence` says why, and `facts[]` adds what is published on partial anneals.

### 3.14.1 Along the coil

The table above is for one steady speed per pass. A coil is not rolled at one speed: it is
threaded slowly, tension comes on, the mill speeds up, runs, slows down near the end of the
entry coil and rolls the tail slowly, and a heel of a few laps stays on the entry spool. The
optional block `setup_check.along_coil` (SPEC25 package 2; inputs in section 5.3) follows a pass
through these phases. **The timeline is kinematics only**: times and lengths that follow from
the speeds, ramps and coil sizes you enter, not a record of the mill, and nothing of the strip,
the rolls or the reels is solved along it in time; the speed states below solve the roll gap at
each speed as if it ran steady there. The block feeds no row of the table and no margin.
Register rows L-COIL-RUN-02 to L-COIL-RUN-07 and L-COIL-16.

**The timeline.** Per pass of the block (the last checked pass by default, `passes`), the phases
threading, tension coming on, speeding up, the run at the pass's exit speed, slowing down, the
tail and the heel, each with its start and end time, duration, length of exit and of entry
strip, its share of the coil and of the time, the exit speed at its start and end and the entry
and exit coil radius at its start and end. Lengths and speeds are of the exit strip unless a key
says entry. The entry strip on the spool is pi (R^2 - r^2) / H (no packing factor), the exit
strip follows from the mass balance (L H / h), the heel is 2 pi N (r + N H / 2) of entry strip;
its exit-gauge equivalent is listed as the last phase, with no time and no speed, so the
phases add up to the coil. The ramps have constant acceleration, from a rate or a time you enter
(one of the two per ramp; both are refused). A coil too short to reach the run speed with these
ramps is ramped to the speed where the two ramps meet and says so ("the coil is too short to
reach the run speed of ... with these ramps; it peaks at ..."). With several passes the coil
mass is that of the first pass's entry coil, and each later pass's entry coil is the exit coil
of the pass before, wound on the entered entry core (trimming ignored).

**The slow-down trigger.** The slow-down must start when the entry strip left on the spool is
the strip of the slow-down and the tail (at the entry gauge) plus the heel; the block gives the
entry coil radius at that moment, its height above the core and the number of laps.

**A coil that is not solid (SPEC30 package 3).** Without `setup_check.along_coil.packing` the coil
is solid metal, as before. With it, one of three forms: `packing_factor` (metal volume over coil
volume, above 0.5 and at most 1, the same for every coil), `lap_gap_m` (the gap between the laps,
above 0 and at most 10 µm; the factor is h / (h + g) at the gauge each coil is wound at, so a
thinner coil packs less) or `weighed_coil` (`mass_kg`, `outer_diameter_m`, `inner_diameter_m` of
the first pass's entry coil from the scale; the factor is m / (rho pi (R^2 - r^2) b) with the
tool's 2700 kg/m³ from memory and the case width; above 1 is refused, "the coil weighs more than
a solid coil of these sizes", and 0.5 or below as not credible), each with `provenance`. The
timeline then holds phi pi (R^2 - r^2) / H of entry strip, the coil radii and the slow-down
trigger take the factor of their coil, the heel's radius grows by H / phi a wrap (the tool's
choice), the next pass's entry coil follows by mass, the reel inertia takes the factor on its
coil term and the mill limits' exit coil mass takes it at the case pass's exit gauge. The
timeline's coil record carries `packing` and `solid_exit_length_m`. On the along-coil example's
F2 a gap of 0.5 µm gives 39 055 m of exit strip instead of 39 706 m (−1.64 %) and a coil of
4029 s instead of 4095 s. The coil cooling keeps its own gap
(`width_model.coil_thermal.interlayer_gap_m`); the two must not differ when both are entered, and
the cooling gap alone does not change the timeline (register L-COIL-RUN-08).

**The rolls the strip turns (SPEC30 package 4).** Without `setup_check.along_coil.idle_rolls` the
tension at the roll gap is the tension the reel makes, as before. With it (`{"rolls": [...],
"provenance": ...}`), each roll the strip wraps between a reel and the roll gap is entered with
`name`, `side` (`entry`: between the unwind and the roll gap; `exit`: between the roll gap and the
rewind), `diameter_m` and either `inertia_kg_m2` or `mass_kg` with `form` (`thin_shell` m R²,
`solid` m R² / 2, `tube` m (R² + (R − t)²) / 2 with `wall_m`), and an optional `drag_torque_n_m`
(from a spin-down test, J times the deceleration, or the bearing maker). List every roll between
the place where the tension is made or measured and the roll gap: with the tension made by the
reel's torque, every roll between the reel and the roll gap; with a tension-measuring roll, only
the rolls after it. The deflector diameters of the mark rules are not read here. Across each roll
the tension changes by (J / R²) a + M_drag / R [ID-SHE07 EX; ID-LYN17 EX; ID-DOB97 AB]: the exit
strip at the roll gap carries less than the rewind makes while speeding up, the entry strip more
than the unwind makes; the drag always lowers the exit and raises the entry tension at the roll
gap. The reels carry `idle_rolls` per point and per pass (`ramps`, `steady`), with the gauge
error dh/h = e_s dF / F per gauge response beside the coil's own inertia error (both, and the sum
of magnitudes), never added to the thickness budget; the quick stop of the recipe record carries
the terms at its stop rate. For a steel shell of 250 mm (J/R² 82.0 kg) on the exit side of the
along-coil example's F2 in a 0.5 m/s² ramp: 41.0 N, 4.52 % of the 907.2 N set tension, 0.653 % of
the gauge with the gap open. A screening estimate from the roll data you entered, not compared
with a mill (register L-MACH-12, L-COIL-RUN-05).

**No default for a mill value.** A value you have not entered is not filled in: the pass reads
"The coil timeline of ... is not computed: it needs ..." with the plain name and key of each
missing value. Two values may come from another input, and the basis says when: the entry coil
radius of the pass under study (half of `kinematics.entry_coil_diameter_m`) and the core radii
(`foil_gauge_control.reels`).

**Ramps.** "Ramps are taken as constant acceleration; a foil mill's ramp is set inside its gauge
loop, which the tool does not model."

**What it does not cover.** The gauge of the strip head at thread speed on foil and tail
pinching or fold-over are not computed: they are not buildable without plant data (the foil
roll-gap models stop at the friction of thread speed, L-BITE-11; no pinching model for cold
strip exists). A time simulation of the strip span between reel and roll gap and a gauge loop
whose delay changes with speed are planned later. The report and the result say so wherever the
block appears.

**Speed states (SPEC25 package 3).** Each pass of the block also gets `speed_states`: the roll
gap solved again at the thread speed, at 0.1, 0.2, 0.4, 0.6 and 0.8 of the run speed where above
it, and at the run speed, **at each speed as if it ran steady there** (no inertia of strip or
rolls; register L-COIL-RUN-03). The run gauges, tensions, flow stress and screw position are
held; the pass keeps its own roll-gap model. Friction against speed is not known for a mill, so
every speed is solved once per friction end of the sensitivity run (section 3.14, "Speed made to
act"): friction held, the tool's unfitted placeholder law, and the load-sharing law or the law
you entered under `tribology.speed_law` when entered. Each end is one of the tool's assumptions
(or your own statement, shown with its provenance and not checked), and a mill can lie outside
all of them; nothing is merged into a range over the ends. Each end's friction and the strip's
share of the bite heat come from the same helpers as in the sensitivity run. Per state: the
friction, roll force, forward slip, torque per work roll, roll and motor power, oil film and
regime, bite heat and strip exit temperature, all at the run exit gauge. Each state is then read
in **two readings, kept apart and labelled**: "if the gauge is held at the run gauge" (the roll
force at the run gauge and the screw move that holds it, -(F(u) - F_run)/M, the same for both
gauge responses in this equation) and "if the screw stays at its run position" (the exit gauge
for the two gauge responses of the gauge budget, the gap open and the work rolls touching outside
the strip at the level named "if strip tension acts strongly on the gauge" or "weakly", each with
the roll force at its own gauge, from (M + K)(h - h_run) = F(h) - F_run [derived in SPEC25 from
P4R 5.2]). A screw move is the mill-modulus arithmetic of an unfitted friction law, not a set-up
value; where the work rolls touch, the roll contact takes K / (K + S) of the load a screw move
adds and the strip the rest. The entry tension that would hold both the gauge and the screw at
their run values is given too, with its reel force against the entered reel range. Values
between the grid speeds are not interpolated: on the test fixture a straight line between two
grid speeds misses a state solved half way by up to 4.25 % of the force (F2 at 5 m/s). With friction held, speed does not reach the roll gap: force, slip and
gauge are the same at every speed and only power and heat change. At the run speed every end
gives the pass's own set-up state exactly. A state the roll-gap model refuses reads "not
computed" with the reason (the foil model stops where friction reaches the strip's shear
strength, L-BITE-11) and is never filled from another end or model. The state at thread speed
keeps the run tensions and the run screw position: it is **not** the gauge of the strip head
while threading, which stays out of scope (above). The speed states need the thread speed and
the pass's own state (the pass under study, or a pass computed on its own with
`setup_check.per_pass`); they cost a few seconds per foil pass.

**The bearing oil film (SPEC25 package 4).** The oil film in the backup-roll bearings thickens
with speed and closes the gap, h = S + P/M - O(V, P) [TR-TIE16 EX eq. 3; sign TR-IJCA9 EX]. It is
off unless you enter `along_coil.bearing_oil_film` (section 5.3), in one of two forms: saturating,
O = a x / (x + b) with x the roll surface speed over the roll force [TR-KUC FT eq. 5, in SI], or a
speed curve times a force modifier as a bearing maker gives it (factor 1 at the zeroing force)
[TR-IJCA9 EX], linear between the points and not extrapolated (a speed or force outside them
reads "outside the entered curve"). It enters as its change from the run state, so it adds
nothing at the run speed, and every speed state then carries a second gauge "with the bearing
film" beside the one without. No coefficients are published for a cold mill; they come from a
kiss-roll speed test or the bearing maker. Without them the block says once: "The bearing oil
film is not included: its coefficients come from a kiss-roll speed test or the bearing maker, and
none were entered." Register row L-COIL-RUN-04.

**Reels (SPEC25 package 5).** Each pass of the block with a timeline also gets `reels`: per reel
(the unwind on the entry strip, the rewind on the exit strip) and per phase with tension
(tension coming on, speeding up, the run, slowing down, the tail), at the phase's start and end
coil radius from the timeline, the torque balance of the reel [TR-SOL08 FT eq. 11, 12; TR-ABBAN
VP]: rewind (driving) M_reel = F_x R + J a/R + N M_loss, unwind (braking, a positive torque
holds back) M_reel = F_e R - J a_e/R - N M_loss, with the inertia at the reel shaft J = N^2
J_motor + 0.5 pi rho b (R^4 - r^4) (rho 2700 kg/m3 from memory), the acceleration of that strip
(the entry strip's is the exit strip's times h/H) and the loss torque M_s + k w_motor at the
motor shaft when you enter it (else it is left out and the block says so). **Frames are in every
key and every sentence**: a torque, inertia or speed is at the motor shaft or at the reel shaft
(N = motor speed over reel speed; M_motor = M_reel / N, w_motor = N v / R, J_motor = J_reel /
N^2, one conversion in the code). The motor torque is the torque that holds the set tension
while the coil speeds up or slows down; it is checked against the drive limits you enter under
`mill_limits.entry_reel_drive` and `exit_reel_drive` (section 5.3: maximum and lowest steady
torque, maximum power and speed, all at the motor shaft); a limit you have not entered reads
"Not checked: needs the rewind reel motor's maximum torque at the motor shaft
(mill_limits.exit_reel_drive.max_motor_torque_n_m)". A braking torque below zero (the unwind
would have to drive) or a driving torque below zero (the rewind would have to brake) is not
checked: a limit for that is not known. The gear ratio and the motor inertia come from the drive
record, else from the gauge loop's reel record `foil_gauge_control.reels` (the basis says so),
**the gear ratio there only when you entered it**: that record reads a reel without a gear ratio
as a direct drive (1) for the gauge loop, as before, and the validated record says whether it was
entered (`gear_ratio_entered`); the reel budget never takes that 1. When both records enter a
value they must be equal; a gear ratio entered only under the drive is used by the reel budget
while the gauge loop still reads its own record as a direct drive (the basis says so). With no
entered gear ratio (or motor inertia) the reel reads "The torque of the rewind reel is not
computed: it needs the rewind reel's gear ratio (motor speed over reel speed)
(mill_limits.exit_reel_drive.gear_ratio or foil_gauge_control.reels.exit.gear_ratio)", and only
what needs neither is shown, at the reel shaft: the tension torque F R, the reel speed v / R and
the coil's own inertia torque 0.5 pi rho b (R^4 - r^4) a / R; the motor's inertia seen at the
reel shaft (N^2 J_motor), everything at the motor shaft, the tension error, the lowest tension
held and the gauge error are not. The headline of a reel is its closest margin to a limit you
entered.

**The tension error through a ramp, two estimates** [TR 1.2 (g)]: dF = e J a / R^2, the rewind
tension low and the unwind tension high while speeding up, reversed while slowing down;
**without inertia compensation** e = 1; **with compensation** e as you enter it
(`along_coil.inertia_compensation_error_fraction`), else +-3 % of the set tension, the band one
foil-mill listing states for its tension while accelerating (TR-DHM [VP]; P3-M2 [VP]): that
listing's figure, not your mill, and never a limit. A drive entered with `inertia_compensation:
"off"` shows the first estimate only, and the sentence says why. **The lowest tension a reel
holds during a ramp**, F_hold = e J |a| / R^2 at the phase's worst radius, is computed by the
tool and shown beside the entered reel-tension minimum, never as the headline; a set tension
below it reads "the inertia error alone would be larger than the set tension: the strip would go
slack on the rewind reel while speeding up" (or "the unwind tension would more than double"
where the error raises the tension). With the listing's band the error is a share of the set
tension, so it sets no lowest tension.

**The gauge error the tension errors leave**: dh/h = e_se dF_e/F_e + e_sx dF_x/F_x with the
relative gauge elasticities to the entry and exit tension of the gauge budget (section 3.14), for
each tension estimate and each gauge response (gap open; work rolls touching), the signed sum and
the sum of magnitudes. On the final checked pass the sum of magnitudes is compared with the
product's thickness tolerance **during the ramp only, over the ramp's length of strip, at the
budget's held screw position with no gauge control credited**; the status cell carries that
condition, so "outside" is never read without it. It is not added to the thickness budget and
changes no row of the table.

**The main drive through the ramps**: at each speed of the speed states (as if steady, the
reading "if the gauge is held at the run gauge"), per friction end, the torque per work roll and
the motor power against `max_torque_per_work_roll_nm` and the main-drive power curve (the
mill-limit rules); a speed whose state the roll-gap model refuses reads "Not checked at this
speed: the roll-gap model refuses the pass"; no value between the grid speeds is used. The main
drive's own inertia torque is not modelled (the mill limits hold no roll or motor inertia).
Register rows L-LIM-02 and L-COIL-RUN-05.

**Roll crown and bending along the coil (SPEC25 package 6).** Each pass of the block with a
timeline and speed states also gets `crown`: per friction end of its speed states whose heat is
defined over the whole coil, the roll temperature as a **time simulation** through the coil and
the roll stack solved again on the crown of each stack time. "The roll temperature is a time
simulation; the roll gap at each speed is solved as if steady" (once per pass).

- **Heat history.** Threading and tension coming on at the thread speed, each ramp in 10 parts
  at their middle speeds, the run and the tail at the tail speed [D, SPEC25: analyst choice];
  the bite heat per width and the roll's share of each part are **solved at that part's speed**
  with the speed states' own helper (the end's friction, the pass's roll-gap model, the engine's
  heating row, the width section's heat inputs), never read between the grid speeds of the speed
  states (a straight line would miss them by up to 0.85 % at the placeholder end, measured). With
  friction held the heat per width over the speed is the same at every speed to rounding.
- **Transient.** `roll_thermal.simulate` on the width section's grid, time step and barrel ends,
  the healthy header (every nozzle at 1) at the case's strip position and coolant, from a cold
  roll (`along_coil.roll_start: "cold"`, the default) or from the steady state at run heat
  (`"steady"`), or after a standstill (`"after_standstill"`, SPEC30 package 5: with
  `standstill_s`, 60 s to 604800 s, and `coolant_during_standstill`, `"on"` or `"off"`, both
  required and read only with it): from the steady state at run heat the roll stands for the
  time entered with no bite heat, the healthy header at its levels (coolant on) or only its
  background coefficient (coolant off), toward the coolant temperature (the roll model has no
  separate air temperature; the tool's choice), then the coil runs from that state. The crown
  block carries `standstill` (`duration_s`, `coolant`, `crown_at_end_of_standstill_m` per
  friction end, `basis`) and each end `crown_at_end_of_standstill_m`; the words read "From rolls
  that stood 15 min with the coolant off after running warm". Published: rolls need 5 to 10 coils
  to settle after a roll change or a long stop [P4-US121 EX], a reference. On the quick profile
  (F2, friction held, pointwise, head of the coil) 15 min off gives 4.263 µm and 315.4 kN per
  chock, 15 min on 0.351 µm and 351.5 kN, between the cold start (0 µm, 354.7 kN) and the warm
  one (5.304 µm, 303.2 kN). With `recipe.roll_starts: "both"` the record reruns the cold start
  as the other end. Records every 5 s in threading, ramps and tail, every 30 s in the run and at
  every phase boundary.
- **Stack times.** Every phase boundary and the first record at which the crown has moved by a
  further eighth of its range over the coil since the last stack time.
- **Roll stack.** At each stack time and at both levels of the roll model, the stack of the width
  section with that time's radius growth as its thermal camber (`band_roll_stack.along_history`):
  the base state with **the centre gauge held at the run gauge** (the reading "if the gauge is held
  at the run gauge" of the speed states), the bending for a flat low-order profile with the
  section's held quantity (the screw position when the gauge loop holds position) over the
  section's range. With friction held the strip law is the run state's at every speed (speed does
  not reach the roll gap); at a law end the bite is derived at each stack time's speed, because
  keeping the run state's strip stiffness and bite half-length with the law's force moves the
  bending by 8 to 23 kN per chock (measured on the test fixture). The feedback stiffness of each
  level is the run state's throughout: every pass's sub-state now carries it
  (`per_pass_engine.passes[].values.roll_stack_levels.<level>.feedback_stiffness_per_width_pa`).
- **Against the bender range** (the set-up table's rule): a bending found inside the range you
  entered is within it, with its room to the nearer end; a search that ends at the end of that
  range is outside it by an amount not known; without an entered range the bending is shown
  without a limit, and beyond the roll model's own search range it has no value. Per level: the
  bending at the cold start and at the end of the run as a share of the range, its closest
  approach to an end of the range with the time and phase, the times outside or not assessed,
  and whether the work rolls touch outside the strip, a change reported between two consecutive
  stack times (no time inside that interval is searched).
- **Not formed.** A friction end whose state the roll gap refuses anywhere on the timeline (or
  whose law gives no friction there) is not formed, the speeds named; no other end's heat is
  used in its place. Without `width_model.roll_stack.include_thermal_camber` the pass reads "not
  assessable: the roll stack does not include the thermal camber"; with the bite heat entered
  for the run (`width_model.bite_heat_per_width_w_m`) it is not known at the other speeds and the
  pass reads not assessable.
- **On the steady growth at run heat the stack gives the width section's kiss force and bending
  for a flat strip exactly** (`tests/test_coil_crown.py`).

The transients run one job per pass and end, the stacks one job per pass, end and level, in the
set-up check's process pool (`setup_check.per_pass_workers`). Register row L-COIL-RUN-06.

**The tail (SPEC25 package 7).** At the tail the entry coil runs out and the entry tension falls.
Each pass of the block also gets `tail`: the roll gap solved again at 1, 0.5, 0.25, 0.1, 0.02 and 0
of the pass's entry tension [D, SPEC25: analyst choice], the exit tension, gauges and flow stress
held, at the tail speed of the timeline (the run speed when the timeline is not computed; the
basis says so), once per friction end of the speed states (the end's friction at that speed, from
the speed states' own helper; the tension enters the roll gap, not the friction). **The tail is a
tension sweep, not a time course**: "This is the roll gap solved as if steady at each tension; how
fast the tension falls is not modelled" (once per pass), and the strip's end leaving the entry
coil, tail pinching and fold-over, is not computed (the out-of-scope statement above holds). Each
state is read in the two readings of the speed states, kept apart: "if the gauge is held at the
run gauge" (the roll force, and the screw move that holds the gauge) and "if the screw stays
at its run position" (the exit gauge with the gap open and with the work rolls touching outside
the strip, each with the roll force at its own gauge, from (M + K)(h - h_run) = F(h) - F_run).
Beside them: the gauge budget's linear estimate, e_se (fraction - 1) with its gauge elasticity to
the entry tension (section 3.14), so you can see where the straight line stops holding (it agrees
at 0.98 of the tension and overstates the large falls: the response saturates); and the trough
threshold of the entry span as a share of its run value, which falls with the square root of
the tension. At zero tension: "no tension: the entry span has no trough threshold; any lateral
compression creases it". With a lateral compression of the entry span entered
(`width_model.lateral_compressive_stress_pa`) or computed from the roller alignment, the
fractions between which troughs are expected are given. This threshold is about the strip in
the entry span: it is not the lowest tension a reel holds during a ramp, nor the reel-tension
range you entered (reels, above). On the final checked pass the exit gauge at the held screw
position is compared with the product's thickness tolerance: per friction end and gauge
response, the two fractions of the grid between which it leaves the tolerance ("between 10 % and
25 % of the entry tension"; no root is searched), and a status at no entry tension that carries
its condition, "at the tail only, over 15 m of strip, at a held screw position, no gauge control
credited"; it is not added to the thickness budget. On an earlier pass it reads "not compared".
A state the roll gap refuses reads refused with its reason, at that tension alone, and is never
filled from another end, tension or model. Register rows L-COIL-16 and L-COIL-RUN-07.

**The demo.** `scenarios/band_diagnosis_along_coil.json` is the set-up check demo with
`along_coil` added for F2 (thread 12 m at 0.3 m/s, 20 s of tension coming on, 0.5 m/s2 up and
down, tail 15 m at 0.3 m/s, 10 laps of heel, entry coil 0.5 m on 0.15 m cores; assumed, not
this mill) and the sensitivity run switched off (it takes about four minutes and has nothing to
do with the timeline). `artifacts/band_diagnosis/along-coil-demo.result.json`: the coil holds
39700 m of exit strip (23800 m at entry) and takes 4090 s (68.2 min) from threading to the end
of the tail; speeding up from 0.3 m/s (18 m/min) to 10 m/s (600 m/min) takes 19.4 s and 99.9 m,
the run 3950 s (65.8 min) and 39500 m (99.4 % of the coil); the slow-down starts when the entry
coil is down to a radius of 152 mm, 2.47 mm above the core (82.5 laps of the entry strip), at
4030 s, with 115 m of exit strip to the end of the tail; the exit coil ends at 500 mm on its
150 mm core. With 75 s ramps instead (one listing's normal stop) each ramp takes 386 m and the
trigger is 7.76 mm above the core (`tests/test_coil_course.py`). Speed states of F2 (two ends;
14 states, about 4 s of the run): with friction held the roll force is 1.84 MN and the gauge
and screw stay at their run values at every speed from 0.3 m/s (18 m/min) to 10 m/s; at the
placeholder end the foil model refuses the pass at 0.3, 1 and 2 m/s (friction 0.0537, 0.0517 and
0.0489 reach the strip's shear strength). At 4 m/s (240 m/min), friction 0.0437: if the gauge is
held at the run gauge, the roll force would be 5.38 MN and the screw would close the gap by
1.53 mm (a force rise of 3.54 MN over the mill modulus, not a set-up value); if the screw stays
at its run position, the exit gauge would be 26 % thicker with the gap open (roll force 1.85 MN)
and 19.6 % thicker with the work rolls touching outside the strip (2.35 MN; the roll contact
takes about 14 % of the load a screw move adds there). The demo enters no bearing film. Reels
of F2: **the demo assumes a direct drive for both reels**: it enters `mill_limits.entry_reel_drive`
and `exit_reel_drive` with gear ratio 1 only ("synthetic demonstration: a direct drive (gear ratio
1) is assumed for both reels so that the reel rows can be shown; not a mill"), every other drive
value null. The motor inertia (50 kg m² at the motor shaft) is the gauge-loop reel record's
(assumed); every drive limit reads "not checked: needs ..." and the loss torque is not included;
the basis says the gear ratio is the drive record's while the gauge loop reads its own reel
record, which enters none, as a direct drive. Speeding up, the rewind starts on its bare 150 mm
core and drives with 303 N m at the motor shaft (tension 136 N m plus inertia 166 N m at the
reel shaft); without inertia compensation its tension would drop by 1.11 kN, 122 % of the set
907 N, above the set tension: the strip would go slack; the unwind at 500 mm brakes with
465 N m (684 N m less 219 N m) and its tension would rise by 438 N (32.1 %). The gauge error both
reels leave while speeding up is up to 19 % of the gauge with the gap open and 13 % with the work
rolls touching without compensation, 0.562 % and 0.385 % with the listing's ±3 % band; against
the product's ±3 % tolerance, during the ramp only over 99.9 m of strip, within for some estimates
and outside for others. The main drive's motor power runs from 1.84 kW at thread speed to
61.3 kW at 10 m/s with friction held, within the entered power curve; its torque is not checked
(no torque limit entered). Without an entered gear ratio (`tests/test_reel_budget.py`) both reels
read "not computed: it needs the ... reel's gear ratio" and show only the reel-shaft parts. The
section 0 numbers of SPEC25 (rewind at 0.45 m: 256.1 kg m², 408.2 and 284.6 N m, 632 N) are for
a coil radius the timeline does not pass through while ramping (the test pins them). Roll crown
and bending of F2 (SPEC25 package 6; `crown`): with friction held, from the cold start the crown
grows from 0 to 5.32 µm through the run (7.6 % of the steady crown of 5.32 µm at the end of
speeding up, 93.4 % at the end of slowing down, 3.93 µm at the end of the tail); the bending that
keeps the low-order flatness flat falls from 354 to 303 kN per chock if strip tension acts
strongly on the gauge (357 to 306 kN if it acts weakly), 7.96 % of the bender range of -250 to
400 kN per chock entered in the mill data, with its closest approach to the upper end, 45.6 kN
per chock (42.6 kN), at the cold start; the work rolls touch outside the strip at all 14 stack
times (648 to 507 kN). The placeholder end is not formed: the roll gap refuses the pass at 0.3,
1 and 2 m/s. The crown adds about 20 s to the run. The tail of F2 (SPEC25 package 7; `tail`, 12
states, about 3 s of the run, which takes about 90 s): with friction held, if the entry tension
falls to zero at the tail with the screw where it was in the run, the strip comes out 3.71 %
thicker with the gap open (roll force 1.84 MN) and 2.54 % thicker with the work rolls touching
outside the strip (1.91 MN); if the gauge is held at the run gauge instead, the roll force
rises by 11.4 % to 2.05 MN. The gauge budget's linear estimate gives 4.28 % and 2.93 % at no
entry tension (2.14 % against 1.99 % re-solved at half the tension). The entry-span trough
threshold of 31.3 kPa falls to 70.7 % at half the tension and 31.6 % at a tenth; the demo enters
no lateral compression, so where troughs start is not known. Against the ±3 % tolerance, at the
tail only, over 15 m of strip: with the gap open the gauge leaves it between 10 % and 25 % of the
entry tension, with the work rolls touching it stays within it down to no entry tension. The
placeholder end is refused at the tail speed of 0.3 m/s at every tension.

**Head and tail outside the thickness tolerance** (issue 95 rank 7; register L-SET-19;
`output_energy.py`). `setup_check.off_gauge_length` (not supplied without this block) counts, for
the last checked pass, the strip of the threading, the two ramps and the tail where the thickness
change of the speed states (`held_screw`, with the bearing film where entered) is larger than the
tolerance the reels' gauge error uses (the entered one, else the tightest catalogue class). The
change between two computed speeds is a straight line, and a ramp from u1 to u2 at the rate a holds
(u2² - u1²) / (2 a) of strip. Per friction end (`passes[].ends[]`): `outside_m` and `outside_share`,
each the range over the two gauge responses, and `no_thickness_m` for speeds without a computed
state (the smaller of the two responses, as a response without a gauge at a speed adds to its own). It is the length if the control did not correct it. With only the friction-held end, on an
earlier pass, or before a doubled last pass it reads `NOT_ASSESSED` with the reason. On this example,
against ±5 %: nothing with friction held; with the placeholder law 101 to 131 m (0.26 to 0.33 % of
the coil) and 65 m more without a thickness, of 233 m rolled in those phases. Beside it stand 0.24 %
of one foil-stock coil with its control on [TM-LC20 VP] and 0.5 to 0.7 % on a steel tandem mill
[PG-AND81 FT]. The row "Thickness change at a speed change" is separate: it takes the size of the
speed change you enter.

### 3.14.2 A recipe: proposed and checked

With `setup_check.recipe` (section 5.3) and `mode: "propose"` the tool proposes the passes from a
stock gauge to a product gauge (SPEC27 package 2, `physicroll/recipe_search.py`). The result
block `setup_check.recipe` has the status `RECIPE_SCREENING_NOT_A_VERDICT`: a screening proposal
from a model on the rules stated, not a set-up for a mill. Without the section the block reads
`not_supplied` and nothing else changes; with `mode: "check_entered"` (the default) the search is
not run. In a run of the tool the proposed passes are then checked by the set-up check itself
(SPEC27 package 3, "Propose, then check" below): the tables of the set-up check in the same result
are for the proposed passes.

**The rules** (the tool's, not a mill's; register L-RECIPE-02). Every pass takes its flow stress
from the entered route's passes, interpolated in ln(exit gauge) (or from the points you enter, or
from the entered work-hardening law), its friction by entry gauge from the pass under study and the
route (entered or backed out of a logged force, interpolated in ln(entry gauge); one value where
the route gives only one, or from the friction law), its entry and exit tension as shares of its flow stress
(entered, else those of the route row with the nearest exit gauge) and its exit speed from the
route by gauge. A tension that falls outside an entered reel range is moved onto the reel's end
(`reel_range: "move_tension"`, the default) and says so; that check is then set by the rule and
left out of the margins. With `"report_minimum"` the rule's tension is kept and the pass reads
below the entered minimum, as the plant's own foil passes do. A reduction is at most 0.60 (two
mill listings) and at least 0.02. A rule that has no source (no route, nothing entered) reads
"needs your input" with its key (`RECIPE_NOT_PROPOSED_NEEDS_INPUT`); nothing is assumed.

**The tiers** (register L-RECIPE-04). The roll gap giving a state always blocks. The entered mill
limits (force, torque, power curve, roll surface speed, reel ranges; with the entered drive
efficiency) and the exit temperature limit of the pass block by default. That limit (SPEC29 A14,
`physicroll/exit_temperature.py`) is 110 °C on every pass before the last of a route that ends at
foil gauge (0.2 mm or thinner) [PT-T40], 80 °C on the last pass of a battery collector foil
[PT-T1, PT-T2] and the limit of the other passes on the last pass of any other product; a value
you enter replaces it for its passes (`exit_temperature_limit_k`,
`last_pass_exit_temperature_limit_k`). The 110 °C comes from one patent on Al-Fe foil, which
holds the coil to 70 to 110 °C on every pass and reports more strip breaks above it; using it for
other foil alloys is the tool's own step. Every pass is taken to enter at the strip entry
temperature you gave, so the coil must cool to it between passes. Before a doubled last pass every
proposed pass is a pass before the last; the doubled pass is not compared. The thermal check and
the coil-temperature row of the set-up table use the same limits. The roll-gap model's range (0.9 to 2.3 kN/mm on foil) and, for an Al-Mg
alloy with 2 % Mg or more, the herringbone band (0.40 reduction) mark: a pass outside them is
listed with the mark, never hidden, unless `blocking` names them. For another alloy, or one the
tool does not know, the reduction stands beside the band and is not compared, as in the set-up
table (`NO_COMPARISON_OTHER_ALLOY`): the band neither marks nor stops a pass there and is in no
count (SPEC29 amendment A9). The count is shown for the chosen tiers, the default and every tier
that applies to the alloy together.

**The search** (register L-RECIPE-03). A log gauge grid (36 steps by default, with every
transfer gauge you enter on it and never skipped); for each pass a nominal roll-gap solve
(`band_diagnosis.NominalPassStates`, L-RECIPE-01); fewest passes first, then the largest
smallest margin over the limits that stop a pass (a temperature ranked against the room from the strip's
entry temperature to the limit; the result gives the room in K). When no route is found the grid
is refined once to twice its steps; "not found on the grid" is never "no route exists". The
proposal is equal reductions per segment between the transfer gauges when every pass of that
split is within the limits that stop a pass, else the grid route (`split`).

**What binds each value.** Every proposed value has `binds`: the gauges (the split rule, a
transfer gauge you entered), the reduction headroom from the pass's entry gauge (the largest
reduction within the limits that stop a pass and what ends it), the friction, the flow stress, each
tension (the share rule or the reel end it was moved onto, with how far that lies from one
plant's practice of 0.18 to 0.44 of the strength) and the speed. Each pass names its tightest
check per tier and the marks outside a limit that only marks.

**Speed windows** (register L-RECIPE-05). Per pass and per friction end of the sensitivity run
(friction held; the placeholder law; an entered law) the lowest and highest exit speed from 0.3
to 40 m/s within the limits that stop a pass, gauge and tensions held, and what ends each side. A window
is reported, never used to move the speed, and says nothing about plant speeds: no quality limit
on speed is modelled.

**The plant's own route** is put through the same evaluation (`search.entered_route`): each
route row with the same tiers, at the search's level only. With `friction_levels` the search
runs again at the friction times each factor and says the count rests on it.

**Worked examples** (stock 260 µm, product 18 µm, the tension shares entered as 0.20 and 0.23;
`tests/test_recipe_search.py`; inputs before SPEC29 A12). Since A14 the recipe demo proposes 4
passes in equal reductions of 48.7 %, 260 → 133 → 68.4 → 35.1 → 18 µm, strip exit 95.5, 105,
89.2 and 75.6 °C, within 110 °C on the first three and 80 °C on the last. Between A12 and A14 it
proposed 6 passes, since the 80 °C was then held on every pass; with 80 °C entered for the passes
before the last and 85 °C for the last it proposes 5. Before A12, battery-foil example: 4 passes in equal reductions, 260 → 133.4 →
68.4 → 35.1 → 18 µm, roll force 858, 921, 1291 and 2389 kN, strip exit 55.2, 59.4, 65.6 and
75.3 °C, smallest margin 0.119 (the coil limit on pass 4, 4.7 K of room), no mark: the alloy is
AA1235, so 48.7 % per pass stands beside the herringbone band without a comparison; with the
model's range stopping a pass too, the same 4 passes. With the alloy set to AA5182 the band marks
all four passes, and 6 passes in equal reductions of 35.9 % when it stops a pass. With
friction held and no mill data sheet no window has an entered or published limit up to 40 m/s.
Mill-data scenario: the same 4 passes, roll force 1017, 977, 1256 and 1557 kN, strip exit 55.8,
59.8, 65.5 and 74.4 °C; the tensions of passes 1 and 2 moved onto the reel maxima and the exit
tensions of passes 3 and 4 onto the rewind minimum (86.8 MPa on pass 4, 0.48 of the flow
stress, above one plant's practice); smallest margin 0.141 (the coil limit on pass 4). Its speed
windows with friction held end at 23.5 m/s on pass 1 (the entered power curve) and at 27.3, 30.1
and 35.9 m/s on passes 2 to 4 (the entered 25 m/s roll surface speed, reached at a higher exit
speed through the forward slip). With the default tension shares (those of the nearest route
row) the numbers differ. One search on the 36-step grid with its per-pass details took 795 nominal solves
and 52 s on the battery-foil example and 1826 solves and 116 s on the mill-data scenario (where
the 72-step retry ran for every tier blocking; both before SPEC29 amendment A9, with the
herringbone band among the tiers; the recipe demo now takes 782), measured on a 4-core machine busy with another
run.

**Propose, then check** (SPEC27 package 3; register L-RECIPE-06). In a run of the tool
(`band_diagnosis.diagnose`, either path) the search runs once, before anything else is computed,
on the case as the engine uses it, and when it proposes, the proposed passes become the route of
the run: the effective case (`effective_inputs`) has them as its schedule and as
`setup_check.route_labels`, labelled `P1 260→133 µm (proposed)` and so on, each row with exactly
the values the search solved (gauges, flow stress, friction, tensions, reference speed);
the pass under study is the last proposed pass. Then the set-up check runs unchanged: every
proposed pass is its own lean state, the along-coil block (section 3.14.1) runs on the last
proposed pass (`states_for: "all"`: on every one), and nothing of the search replaces a row of
the check. `inputs` keeps the case as you entered it. Where the case asks for a computed flow
stress or friction, the proposed rows already carry the values the search took from those models,
so they are not applied again; a roll force logged for the entered pass under study is not used;
each such change is said in the block (`check_case_changes`). One run checks one route: the
route you entered is kept in `setup_check.recipe.entered_route` and evaluated at the search's
level only; to check it fully, run it as your passes.

The block compares the search's values with the check's, pass by pass (`check_identity`): the
roll force, main-drive power and reel forces of the check's mill-limit rows are equal to the
search's (the same nominal state and the same arithmetic), the strip exit temperature of the
search's power balance agrees with the engine's pass heating within 0.001 K, and the roll-gap
model is the same; a difference would read `DIFFERS` with the values, and the check's value holds
for every row. The check adds what the search does not weigh (chatter, roll contact, the
thickness budget, flatness, the bending range): read the set-up table of each proposed pass.
Where a row of the check finds a proposed pass outside a limit the search blocks on (an entered
mill limit, the exit temperature limit; the model's range or the herringbone band when you made
them block), the block reads `CHECK_DISAGREES_WITH_THE_SEARCH` and names the rows; the search is
not run again. When the search does not propose (an input missing, no route found on the grid)
the set-up check runs on the route you entered and the block says so. `tests/test_recipe_check.py`
pins this on two foil passes proposed from 50 µm to 18 µm through the 30 µm transfer gauge.

A product whose last pass is doubled (`last_pass_doubled` "yes": `material.final_pass_doubled`
true, or the catalogue's household, heavy-duty household, converter, cigarette-liner and blister
lidding foils) is not proposed to the product gauge: the tool does not model the doubled pass, so
the search stops at the gauge before doubling, the entry gauge of the doubled last pass of your
route, and says so (`doubled_pass`, status `DOUBLED_PASS_NOT_PROPOSED`, and a sentence). The
doubled pass stays the last pass of the proposed route, so the set-up check names it and checks
the proposed passes before it. An entered `final_thickness_m` is then the exit gauge of the
doubled pass and must equal it. Without a route that ends with the doubled pass (SPEC29 package
12, open point O5; register L-RECIPE-10) the gauge before doubling is proposed as the product
gauge per sheet / (1 − 0.5) [rule: at most 50 % for a hard doubled pass, LG-CN45B EX; the same 50 %
for other tempers is the tool's rule], or with the entered `setup_check.recipe.doubled_reduction`
(0.02 to 0.65, kept only when entered), and the search runs to it (`gauge_before_doubling_from`,
`doubled_reduction`, `doubled_reduction_from` in the block); only without a product gauge as well
does the block read `NOT_PROPOSED_NEEDS_INPUT`, naming `setup_check.recipe.final_thickness_m`. The
catalogue's published final-pass entry span, where it has one, is quoted and not used. In every
case the doubled pass follows the proposal as an estimate: `doubled_pass.estimate` (one strip of
twice the gauge, as in section 3.14; the route's doubled pass, or without a route the gauges
before and after doubling with the flow stress, tensions and speed of the pass under study as
entered and the friction of `doubled_pass.friction`, said in `pass_from`) and the record's `doubled_pass_row`; the report's recipe
part adds one sentence. The search itself, its tiers and its counts are unchanged. A product
that may be doubled (`either`, `inferred_yes`, `not_published`, as the battery foils) is proposed
and checked to the product gauge, with its last pass read as "whether the last pass is doubled is
not entered".

The product gauge against the gauge floors (SPEC29 package 2, section 10.1): accepted from
4.0 µm per sheet; a single sheet from 8 µm (closed); a single sheet of 6 to below 8 µm reads
"covered with a mark, not proposed: the roll gap reaches 8 µm of strip today"; below 6 µm single
sheet, or below 4.0 µm per sheet doubled, it is refused with the floors' sentence; below 8 µm with
the kind of last pass not known (a battery foil without `material.final_pass_doubled`) the block
asks for the kind; a doubled product needs a gauge before doubling the roll gap reaches, and a
gauge per sheet of 4.0 to below 4.5 µm adds the mark to the doubled block's sentence. Each of
these is a line of the block's `missing` list (status `NOT_PROPOSED_NEEDS_INPUT`), except the
doubled mark.

**What it cannot do.** It does not propose a speed from the windows, model a quality limit on
speed, see a route between grid gauges, know a mill's own practice beyond the rules entered, or
check the proposed route and the route you entered in one result.

### 3.14.3 The recipe record: a table per state of the coil

With `setup_check.recipe` (any mode) the block also carries the recipe record (SPEC27 package 4,
`physicroll/recipe_record.py`): the values the set-up check and its along-coil block (section
3.14.1) already return, laid out per pass and per state of the coil, each with its source. It
solves nothing again; it is a screening record from a screening model, never a set-up for a mill.

- `setup_check.recipe.passes[]`, one **run row** per checked pass: the entry and exit gauge, the
  reduction, the run speed, the entry and exit tension (stress and reel force), the mean flow
  stress and the friction with their sources, the expected roll force, the main-drive motor
  power, the roll surface speed, the strip exit temperature, the bending for a flat strip (hot
  roll), the two limits that only mark (the roll-gap model's range; the herringbone band, compared only for
  Al-Mg alloys with 2 % Mg or more) and the weakest
  margin of the pass in the set-up table. For a proposed pass (section 3.14.2) each value also
  says what bound it in the search (`binds`); for an entered pass it reads "entered".
- `setup_check.recipe.states.<label>`, for the passes of the along-coil block (the last pass, or
  every pass with `states_for: "all"`): the **cells** of the states threading, tension coming on,
  speeding up, reaching the run speed, the run (its cells are the run row), the trigger of the
  slow-down, slowing down, the tail, the heel and a quick stop (`order`, `state_words`).

Every cell carries its value with its unit and `source` (the result path it was read from,
`build: "TODAY"`; or the helper of the record that formed it, `"NEW"`; or the reason of a cell
with no model, `"NO_MODEL"`), the limit that binds with its origin (entered, published, the
tool's) and the margin, and a plain `sentence`. A value that depends on the friction is given per
friction end (`by_end`: friction held, and the end "friction from the tool's unfitted placeholder
law", named in every sentence), with `spread` naming the ends that gave a value and those that
were refused; an end the roll gap refuses reads `REFUSED` with its reason and is never filled
from the other end (so does an end whose state has no heating, in the strip exit temperature: the
cell needs the oil inputs when they are missing). The two readings of the along-coil block stay apart ("if the gauge is held at
the run gauge", "if the screw stays at its run position").

Statuses of a cell: `COMPUTED`; `NEEDS_INPUT` (the input named with its key; nothing assumed in
its place); `NO_MODEL` (the reason); `NO_VALUE_AT_ANY_END` (the model exists and refuses at every
friction end, the reasons named); `NOT_COMPUTED` (the part of the result the cell is read from was
not formed or failed; or, on a coil too short to reach the run speed, a cell of the state at the
run speed: the time it is reached, the screw move and roll force there, each saying at which speed
the coil peaks). Each pass and state table has its `counts` by status and by build.

Six cells are formed from values already computed: the largest draft a closed gap draws in
(friction squared times the roll radius, against the pass's draft: at foil drafts the head is laid
through an open gap); the bending move from reaching the run speed to the hot roll (two crown
rows); the time until 90 % of that move (between two stack times of the crown, never
interpolated); the bending for a warm roll at threading and in the run (with `roll_starts:
"both"` the crown part runs a second time with the other roll start, about half a minute on the
demo; otherwise "needs this input"); and a quick stop (with `stop_time_s`: per reel the motor
torque and the tension error without compensation at the rate run speed over the stop time, at
the radii of the normal slow-down, by the reel arithmetic of section 3.14.1; a mill listing gives
25, 28 and 75 s for its emergency, quick and normal stops).

Fixed cells with no model (`recipe_record.NO_MODEL_CELLS`, the same whatever else is entered,
register L-RECIPE-08): the tensions while threading, the head gauge at thread speed, the coolant
and spray setting per state, the tension build-up in the spans and first laps, the gauge loop
through the ramps, tail pinching, the press board, and the laps before tension is applied (plant
practice that no input of the tool sets: the plant's own value can be entered with the plant's
recipe values, section 3.14.4, where it is shown and not compared). The columns `plant` and
`comparison_status` of a run row or a cell are null unless a value of the plant's recipe reached
it (section 3.14.4).

On the along-coil demo's F2 (30 → 18 µm) the table has 86 cells: 72 read, 6 formed, 8 fixed; 75
computed, 3 needing an input and 8 with no model (76 and 2 with `stop_time_s` 75). Threading:
bending for a flat strip 354.4 kN per chock pointwise and 357.4 kN kernel (cold start), 45.6 kN of
room to the +400 kN end of the entered range; the largest draft drawn in 122 µm with friction held
against a 12 µm draft (389 µm from the placeholder law's own friction at thread speed, where the
roll gap itself is refused at that end). The bending moves -47.5 kN per chock to the hot roll and has moved 90 % of
the way between 480 s and 870 s after reaching the run speed. The slow-down starts at an entry
coil radius of 152.47 mm; the tail force is 2.05 MN at no entry tension; the heel is 9.43 m of
entry strip. A stop in 75 s brakes at 0.133 m/s². `tests/test_recipe_record.py` pins this from the
committed demo; every value read from the result equals the value at its source path.

**What it cannot do.** Everything the along-coil block cannot (register L-RECIPE-07: quasi-static
states, a prescribed ramp, one roll start per run of the crown part); it gives no value where no
model exists. The plant's own values are set beside it in section 3.14.4, compared and never
corrected.


### 3.14.4 The plant's own recipe beside the tool's

With `setup_check.recipe.plant` (SPEC27 package 5) the plant's own recipe values are set beside
the tool's in `setup_check.recipe.comparison`. It is a comparison, never a verdict and never a
correction: no value of yours is changed, replaced or written into the inputs, and the effective
case is the same with or without it. The difference is your value minus the tool's
(`recipe_record.compare`, exactly 0 where the two are equal); one at rounding level reads "no
difference beyond rounding".

- **What is compared with what.** In a propose run whose proposal was checked (section 3.14.2),
  your values are set beside the proposal: your passes are matched to the proposed ones in order
  when the counts agree, else by the nearest exit gauge, one to one (`passes.matched_by`
  `by_order` or `by_nearest_exit_gauge`; the passes left over are named, and a pass of yours left
  over is still set against the search's tiers alone, with no proposed value beside it). In a
  "Use my passes" run (`mode: "check_entered"`), or a propose run whose proposal was not checked,
  they are set beside the values computed for your route (`against: "computed"`).
- **Your route** (`route: "entered"`): the route you entered is the plant's run set-points. Per
  pass the run rows gauges, reduction, run speed, entry and exit tension (stress and reel
  force), flow stress, friction and the herringbone band are compared; in a propose run also the
  expected roll force, main-drive power and strip exit temperature of your passes, from the
  search's evaluation of your route (`search.entered_route`, at the search's level only). In a
  check run those three are computed from your own set-points and not compared.
- **Your cells** (`cells[]`): any cell of the record (section 3.14.3) with a single value, by
  pass (`"last"` for the last pass of your route), state and cell id, each with its provenance.

The **window** exists only from an entered or published limit: the cell's own limit, or in a
propose run the search's tiers on your pass (a limit that only marks says "it does not stop
a pass"). A limit the tool computes (the draft drawn in, the search's reduction headroom) is not
a window. Where the tool's value depends on the friction, your value is set beside each friction
end, never beside a range; an end the roll gap refuses is named with its reason. Statuses, each
with its sentence:

| status | example sentence (along-coil demo, synthetic values) |
|---|---|
| `INSIDE_WINDOW` | "Bending for a flat strip, cold roll (threading), your pass F2 ...: your value 300 kN per chock is inside the window the tool computes from the entered bending range of -250 kN per chock to 400 kN per chock (entered); friction held: pointwise level the computed value 354 kN per chock, difference -54.4 kN per chock; ..." |
| `OUTSIDE_WINDOW` | "Expected roll force, gauge held (threading), your pass F2 ...: your value 6.5 MN is outside the window the tool computes from the mill's maximum roll force of 5.97 MN (entered); friction held: the computed value 1.84 MN, difference 4.66 MN; friction from the tool's unfitted placeholder law: no value at this end (...)." |
| `NO_WINDOW_COMPARED_WITH_THE_PROPOSAL` | "Strip speed while threading (threading), your pass F2 ...: your value 0.25 m/s; no window: compared with the computed value only (the computed value 0.3 m/s, difference -0.05 m/s); the tool has no entered or published limit for this value." |
| `NOT_COMPARED_NO_MODEL` | "Laps on the rewind before tension (tension coming on), your pass F2 ...: your value 2 laps is shown; the tool has no model for this (...), so nothing is compared." |
| `NOT_COMPARED_NO_VALUE` | "Roll force at no entry tension, gauge held (the tail), your pass S1 ...: your value 2 MN is shown; the tool has no value to compare it with (the state table is formed for the passes of the along-coil block only ...)." |

Each comparison is also written beside the tool's value: `plant` and `comparison_status` (lists,
one entry per value of yours that reached it) on the run row or state cell, and on each matched
pass of `recipe.passes[]` the plant pass it was matched to and its counts by status.
`comparison.full_check` says what was checked: in a propose run your route is evaluated at the
search's level only (`AT_THE_SEARCH_LEVEL`), and a full check of your route is a second run with
"Use my passes"; in a check run it is the route checked in the result
(`CHECKED_IN_THIS_RESULT`). Not comparable (refused when the case is read, with the reason): the
ramps' screw schedules, the time to 90 % of the bending move, the model range, the weakest
margin, the quick stop, the tail tolerance and the trough threshold. A failure of the comparison
reads `FAILED` in `comparison` alone; the record stands.

**What it cannot do.** It does not say which value is right: the tool's value carries every
limitation of the record (register L-RECIPE-07, L-RECIPE-09), most cells have no entered or
published limit and read "no window", and in a check run your route's rows equal the computed
values by construction. A setting in words (a cell with no unit) is shown only.

**In the report.** The part "Recipe" of the set-up part shows the proposal, the state table and
the comparison (section 12; SPEC27 package 6). The demo `scenarios/band_diagnosis_recipe.json`
(`artifacts/band_diagnosis/recipe-demo.report.html`) proposes the passes from a 260 µm stock to
the 18 µm product on the along-coil demo's mill and sets eight synthetic plant values beside the
tool's; every value in it is synthetic.

### 3.14.5 The machine as it is: a worked example

The demo `scenarios/band_diagnosis_machine_today.json` (SPEC30 package 13;
`artifacts/band_diagnosis/machine-today-demo.result.json` and `.report.html`) is the along-coil
demo (section 3.14.1) with every SPEC30 input entered, each invented and marked "synthetic
demonstration, not a mill" in its provenance: `setup_check.between_passes` (10 h before S2, S3,
F1 and F2; the coil cooling reads the demo's `width_model.coil` and `coil_thermal`), `roll_set`
(work rolls 270.00 and 270.04 mm, so `pass.work_roll_radius_m` is 135.01 mm; backup rolls 750
and 720 mm, so `kinematics.backup_roll_diameter_m` is their mean, 735 mm; `ground_on`
2026-11-30), `width_model.roll_stack.work_roll_ground_camber` (parabolic, 20 µm on the radius),
`setup_check.along_coil` (`roll_start` `after_standstill`, `standstill_s` 3600 with
`coolant_during_standstill` `off`; `packing.weighed_coil` 2270 kg on the 1000 mm coil and 300 mm
core, a packing factor of 0.980; `idle_rolls`: one exit deflector roll, a steel tube of 250 mm,
wall 10 mm, 88.8 kg, drag torque 1.0 N·m) and `width_model.spray_header.feed` (fed at the near
end, `pressure_fall_fraction` 0.068, no nozzle flow factors entered). In the result
`setup_check.between_passes` is computed and exact (every published battery-foil limit within:
F2 enters at 43.0 °C and leaves at 69.0 °C), `setup_check.full_length` holds the one-sided facts
of all five passes (the rolls touch outside the strip on F2 only), `roll_set.marks` has the backup
pair 4.2 % apart (`BACKUP_ROLLS_DIFFER_MORE_THAN_MARK_TOLERANCE`) and no work-pair mark (40 µm, a
matched pair), and the along-coil block of F2 starts after the stop and counts the deflector
roll. The demo's observations are those of the along-coil demo and its 20 scores and standings
are the same as there. The committed file is made on Python 3.12. Python 3.10 reads the same
inputs and gives the same statuses, verdicts and words, but its stored numbers differ in their
last digits (as for the along-coil demo; SPEC30 amendment A4).

## 4. How to run

```
python -m physicroll.band_cli scenarios/band_diagnosis_battery_foil.json --out artifacts/band_diagnosis
python -m physicroll.band_cli scenarios/band_diagnosis_lengthwise_bands.json --out artifacts/band_diagnosis
python -m physicroll.band_cli scenarios/band_diagnosis_thin_gauge_chatter.json --out artifacts/band_diagnosis
python -m physicroll.band_cli scenarios/band_diagnosis_bearing_order.json --out artifacts/band_diagnosis
python -m physicroll.band_cli scenarios/band_diagnosis_mill_data.json --out artifacts/band_diagnosis   # section 3.13
python -m physicroll.band_cli scenarios/band_diagnosis_realistic_header.json --out artifacts/band_diagnosis   # section 7.1
python -m physicroll.band_cli scenarios/band_diagnosis_setup_check.json --out artifacts/band_diagnosis   # section 3.14
python -m physicroll.band_cli scenarios/band_diagnosis_along_coil.json --out artifacts/band_diagnosis   # section 3.14.1
python -m physicroll.band_cli scenarios/band_diagnosis_setup_check_forces.json --out artifacts/band_diagnosis   # section 3.14
python -m physicroll.band_cli scenarios/band_diagnosis_recipe.json --out artifacts/band_diagnosis   # section 3.14.2
python -m physicroll.band_cli scenarios/band_diagnosis_machine_today.json --out artifacts/band_diagnosis   # section 3.14.5
python -m physicroll.band_cli my_case.json --out my_output_dir
python -m physicroll.band_cli --product-survey --out artifacts/band_diagnosis   # section 3.10
python -m physicroll.band_cli my_case.json --calibrate-spray my_scan.json        # section 7.1
python -m physicroll.band_cli --fit-hardening my_strengths.json                   # section 8.3
```

`--calibrate-spray` and `--fit-hardening` only print a JSON result; they never write into a
case, and `diagnose` never runs them.

Each run validates the case, writes `<case-name-slug>.result.json` (deterministic: sorted
keys, no timestamps) and `<case-name-slug>.report.html` atomically, and prints the ranked
standings. The committed result and report files are the output of the twelve commands above
that write into `artifacts/band_diagnosis` (the eleven demos and the product survey), made on
Python 3.12, where they come out byte for byte the same again (SPEC30 amendment A5). On the
development machine, three running at once, they took from 8 s (bearing order) and 14 s
(thin-gauge chatter) to 249 s (recipe) and 356 s (set-up check); expect different times on
other machines. From Python:
`from physicroll.band_diagnosis import load_case, diagnose`.

**The set-up path.** `diagnose(case, path='setup')` (Phase 4a) computes what a set-up check
reads and leaves out the diagnosis: the signatures, the causes (`hypotheses` and
`leading_hypotheses` are empty lists with `hypotheses_status: NOT_COMPUTED_SETUP_PATH`), the
family summary, the strip map, the next measurements, the time simulation, the forced
response, `width.gauge_trend`, `width.flatness_control`, `width.zone_step_test` and the
per-pass extension `width.thermal_sensitivity.per_pass`. Each part left out reads
`NOT_SUPPLIED` with the one reason "not computed on the set-up path"; it is never `FAILED` or
empty. `lean=True` (for the per-pass states of a set-up check) also leaves out `levers`,
`chatter.speed_consistent` and the kiss-onset searches by added camber and by strip width of
`width.roll_stack` (the onset by bending stays). The result then carries `path: "setup"` or
`"setup_lean"` (the key is absent on the default path). A lean result can have a smaller solve count
(`width.roll_stack.numerics.full_solves`) and lacks the flags that only the skipped searches
raise, such as `STACK_CONVERGED_WITH_DAMPED_STEPS`. The thickness gauge's not-detected note,
which the full path completes from the causes, is not computed on the set-up path as a whole
(`measurement.thickness_gauge.not_detected_note` and `hypotheses_using_the_observation`). Everything the set-up path computes is
the full path's value exactly (section 13); `width.thermal_events` is computed on both paths
because the shapemeter profiles, the local sources, the positions, the thermal sensitivity,
the thermal check and the foil-regime wrinkle comparison read it. The default,
`path='diagnosis'`, is the full result and is unchanged. Register row L-SET-01.

Which demo to look at:

| demo | schema | what it shows |
|---|---|---|
| `scenarios/band_diagnosis_battery_foil.json` | v2 | battery (current-collector) foil on the plant's route (50 um input, two single-sheet passes): case pass 0.050 -> 0.030 mm, the final pass to 18 um and an alternative 12 um final pass: lengthwise bands at two width positions from a partly blocked nozzle (continuous) and a zone-valve closure (short-lived), hidden under mill tension and visible after release; the `foil_regime` block, the experimental mattress bite and its extended domain with the credibility mark (18 um inside the reported force range, 12 um not credible), the product check, the foil gauge trend (section 3.9) |
| `scenarios/band_diagnosis_lengthwise_bands.json` | v2 | lengthwise bands at three width positions, one continuous (a partly blocked nozzle) and two short-lived (cooling-zone switching), worse at thinner gauge; every phase-2 section (roll thermal, shape, gauge trend, events, process, gauge control, drive, incoming hardness) |
| `scenarios/band_diagnosis_thin_gauge_chatter.json` | v1 | transverse third-octave chatter at the final pass of a six-pass schedule; the chatter schedule sweep and levers |
| `scenarios/band_diagnosis_bearing_order.json` | v1 | transverse marks from a work-roll bearing order (speed-independent pitch) |
| `scenarios/band_diagnosis_mill_data.json` | v2 | the battery-foil demo with a synthetic mill-limit record (`mill_limits`): every pass against the force, power-against-speed, speed, reel-tension, roll, width and coil limits of a mill data sheet (section 3.13); and the roll stack of the mill (`width_model.roll_stack`, assumed bearing and bender centres, flat ground rolls; section 7.16), since SPEC23 package 6 with an assumed 1 um entry crown, the entry-tension level and the lateral-flow filter at the steel value (sections 7.2, 7.14, 7.16); about 40 s |
| `scenarios/band_diagnosis_realistic_header.json` | v2 | the battery-foil demo with a spray header chosen to match nozzle makers' overlap practice (footprint 1.3 nozzle pitches, a parabolic stand-in fan profile); it shows how much a wide-overlap header smooths a blocked nozzle (section 7.1) |
| `scenarios/band_diagnosis_setup_check.json` | v2 | the set-up check (section 3.14): the mill-data demo without the planted causes, case pass F2, the route S1 to F2; per pass every reject class of battery collector foil with value, limit, margin and status, the gauge budget and flatness of every pass against the product's limits on F2; coil temperature and foil gauge control assumed; every pass computed on its own (four in a pool of four processes); about 65 s (about 110 s in one process) |
| `scenarios/band_diagnosis_along_coil.json` | v2 | the set-up check demo with the coil timeline (section 3.14.1): F2 followed through threading, tension coming on, the ramps, the run, the slow-down, the tail and the heel, with the slow-down trigger radius; thread, ramp, tail, heel and coil values assumed; the sensitivity run switched off; with the speed states, reels and the roll crown and bending along the coil (SPEC25 packages 3 to 6); about 85 s |
| `scenarios/band_diagnosis_setup_check_forces.json` | v2 | the set-up check with logged roll forces in place of friction (section 3.14): the set-up demo with every route friction left empty and the screw loads the tool computes for it at friction 0.03 logged instead; per pass the friction backed out and where it came from, and on F1 and F2, where the work rolls touch outside the strip, the interval the force allows; the sensitivity run switched off; about 47 s |
| `scenarios/band_diagnosis_recipe.json` | v2 | a proposed recipe (section 3.14.2, the part "Recipe" of section 12): the along-coil demo with `setup_check.recipe` in propose mode from a 260 um stock to the 18 um product, so the set-up check checks the proposed passes; the state table of the last pass; and eight synthetic plant values beside the tool's (the entered route S1 to F2 as the plant's passes); every value synthetic, not a recipe sheet of any mill; the pass under study is the last proposed pass (35.1 -> 18 um), whose forward slip (0.43) lies outside the range the friction-against-speed curve is formed for, so that curve reads not assessable with the slip named (section 8.1); about 3 to 4 minutes on four cores |
| `scenarios/band_diagnosis_machine_today.json` | v2 | the machine as it is (section 3.14.5, SPEC30 package 13): the along-coil demo with waits of 10 h between the passes, a roll set (two backup rolls 4.2 % apart), a ground work-roll camber of 20 µm on the radius, a stop of 60 min with the sprays off before the coil, a weighed coil, one exit deflector roll and a spray header fed from one end; every added value synthetic, not a mill; made on Python 3.12 |

All of them are `synthetic: true` and their observations were generated from the model
itself, so they test the screening logic, not the physics.

**Product, alloy and temper lookups.** The product catalogue answers from the command line:

```
python -m physicroll.band_products --list
python -m physicroll.band_products --grades battery_collector_foil --gauge-um 18
python -m physicroll.band_products --temperatures
```

- `--list` prints the 29 catalogue product ids with their group and name.
- `--grades battery_collector_foil --gauge-um 18` prints the alloy and temper options for that
  gauge band with their evidence ratings, and a standard and a high-strength proposal (a
  literature proposal to confirm with the plant).
- `--temperatures` prints the literature map of process temperatures in foil rolling, with
  limits and source ids.

The full catalogue is in `docs/thin-gauge-products.md`.

## 5. Filling in the template for your mill

Copy `scenarios/band_diagnosis_template.json` (schema `physicroll.band_case.v2`,
`synthetic: false`, which adds the flag `USER_SUPPLIED_INPUTS_NOT_VERIFIED`). Its `notes`
explain every field. Replace the mill, pass and material numbers with your own, in SI
units (m, Pa, kg, N/m, m/s, Hz, rad, K); the values in the template are the synthetic demo
mill. Keys are strict: unknown or missing keys are rejected, except the six optional foil
observations (section 3.8), `width_model.shape_inputs` and `material.final_pass_doubled`
(whether the thinnest pass is rolled doubled: `null` not stated, `false` single-sheet, `true`
doubled; read only in the foil regime, section 3.1), which may be absent. **Leave an observation `null`
when nobody has looked**: `null` always gives `NOT_OBSERVED` evidence and never counts
against a hypothesis. Band positions closer than 1 mm to each other (exact repeats included)
are one band at their mean: the merged list is used everywhere (position and interval
matching, spacing, trough and tension-line rules, the report chart), the result keeps both
lists in `observation_adjustments` and sets `DUPLICATE_BAND_POSITIONS_MERGED`. Rejected at
validation on purpose: `intermittent_duration_s` of 0 (no observation: use `null`),
`band_spacing_m` above 10 m (beyond any strip) and a cooling-zone event of zero duration
(it switches nothing).

Schema v2 is v1 plus six optional sections (`null` = not supplied; the result section then
says `NOT_SUPPLIED`), the option `model_options.bite_model`, thirteen lengthwise
observation fields and six optional foil observation fields (absent = `null`, so v2 files
written before them still load; a v1 case may not carry them). v1 case files still load and
run unchanged.

| section | what it switches on |
|---|---|
| `width_model` | work-roll thermal model and strip-shape chain (lengthwise bands): roll properties, spray header, coolant temperature, nozzle levels or blocked nozzles, switching events, and optional crowns, incoming ridges, coil, previous strip widths, grinding, cooling-zone pitch, deflector radius, lateral compressive stress, and `shape_inputs` (strip stiffness, exit-tension force sensitivity and bite half-length supplied from a plant foil model, section 3.4) |
| `tribology` | rolling-oil viscosity law, roughness, temperatures, strip heat fraction: film thickness, placeholder friction, pass heating; also supplies the roll heat fraction to `width_model` |
| `hardening` | power or Voce law; with `use_computed_flow_stress` the computed flow stress replaces the supplied one on every pass (schedule rows are matched to passes by their position in the schedule, not by label) |
| `gauge_control` | gaugemeter AGC compensation gain, cylinder bandwidth, optional force filter |
| `drive` | drive-train inertias and shaft stiffnesses (torsional modes) |
| `incoming_variation` | relative hardness variation of the incoming coil, once per decoiler revolution or not |

`width_model.roll_heat_fraction_per_roll` may stay `null` only when `tribology` is given
(it is then `(1 - strip_heat_fraction)/2`); leave it `null` when `tribology` is given: if both are
supplied and disagree the result flags `HEAT_PARTITION_INPUTS_INCONSISTENT` (the roll thermal
model uses the width-model value, pass heating the tribology value; neither is changed).
`bite_heat_per_width_w_m` may stay `null`: it is
computed from the pass (section 8.2), except when no roll bite solves the case pass: then it
must be supplied for the roll thermal model to run (section 3.4).

### 5.1 Which observations matter most for lengthwise bands

In order of how much they separate the lengthwise hypotheses (section 6.2):

1. **Band positions on the barrel coordinate, on three consecutive coils**
   (`band_positions_across_width_m`, `positions_repeat_across_coils`). Measure from the
   header start (0 = start of the coolant header), after removing the strip tracking
   offset. A position on a weak nozzle or on a modelled stripe is strong support for the
   nozzle hypothesis; positions that stay put from coil to coil point to the mill (nozzle,
   roll), positions that follow the incoming coil point to incoming ridges.
2. **Do the positions move after a work-roll change?**
   (`positions_change_after_work_roll_change`). Moving or vanishing points to the roll
   surface (wear band, pick-up, grinding); staying put points to the coolant header.
3. **Do the bands follow cooling-zone switching?** (`changes_with_coolant_zone_switching`).
   Log the flatness-control valve states against the shapemeter zones and the times the
   bands appear and fade. This is the strongest single test for short-lived bands.
4. **Visible under tension, or only after release?**
   (`visible_only_after_tension_release`, `appearance`). A band seen on the coil, at the
   slitter or on the inspection table but not in the mill is a latent band: flat under
   strip tension, buckled once tension is removed. The model computes both states
   (section 7.2) and the evidence rules compare them with this observation.
5. **Spacing against the nozzle and zone pitch** (`band_spacing_m`, or the gaps between
   observed positions). Gaps that are integer multiples of the nozzle pitch or the
   cooling-zone pitch support the coolant hypotheses; a regular fine spacing near the
   grinder traverse per revolution supports grinding feed marks; a spacing of 0.5-2 x the
   computed trough wavelength supports tension troughs.
6. **How long a short-lived band lasts** (`intermittent_duration_s`), seconds of rolling.
   It is compared with the model's visible time of a band after a zone switch (section 7.4).
7. **Thin-gauge dependence** (`worse_at_thinner_gauge`), the **coolant header** geometry and
   flow levels in `width_model`, and for coil-related causes `worse_toward_outer_wraps`.

At foil gauge add the observations of section 3.8 (tension at which the bands fade,
ironing-roll pressure, exit air blow-off, roll wiper cleaning, speed changes, wide after
narrow, online against offline flatness).

Lengthwise observation fields in plain words:

| field | meaning |
|---|---|
| `orientation` | `longitudinal` for bands along the rolling direction (the other values are for transverse marks) |
| `band_positions_across_width_m` | centre of each band on the header's barrel coordinate [m] |
| `lengthwise_continuity` | `continuous` (along the whole coil), `intermittent` (only for a while), `both` |
| `intermittent_duration_s` | typical time a short-lived band lasts [s] |
| `band_width_m`, `band_spacing_m` | width of one band across the strip; distance between neighbouring bands when roughly regular [m] |
| `positions_repeat_across_coils` | the bands sit at the same width positions on successive coils |
| `positions_change_after_work_roll_change` | the bands move or vanish after a work-roll change |
| `changes_with_coolant_zone_switching` | the bands come and go when coolant zones switch |
| `appearance` | `gloss_or_shade` (bright or dull stripe), `loose_or_buckle` (wavy loose band), `tight`, `stain` (often after annealing), `crease_or_flute` (sharp fold) |
| `visible_only_after_tension_release` | invisible in the mill, visible on the coil or after slitting |
| `worse_toward_outer_wraps` | stronger toward the outside of the wound coil |
| `changes_with_tension` | changing the strip tension changes the bands |
| `follows_previous_strip_edges` | band edges line up with the edges of narrower strip rolled earlier on the same rolls |
| `worse_at_higher_speed` | the bands get worse as the mill speeds up |
| `worse_at_thinner_gauge` | the bands are more frequent or stronger at thinner exit gauge |
| `faces` | `both` or `one` strip face |
| `worse_at_lower_tension` (foil, optional) | the bands are more visible at lower strip tension and fade above some tension |
| `changes_with_ironing_roll_pressure` (foil, optional) | the bands change when the ironing-roll pressure (per side) is changed |
| `changes_with_exit_air_blowoff` (foil, optional) | the bands change when the exit air blow-off is reduced or redirected |
| `changes_after_roll_wiper_cleaning` (foil, optional) | true: the bands change or go after the roll wipers are cleaned; false: they stay |
| `tracks_speed_changes` (foil, optional) | true: the bands appear, move or fade when the mill speed changes; false: they ignore it |
| `appeared_after_narrower_coil` (foil, optional) | the bands started when a wider coil was rolled after a narrower one (without a backup-roll change) |

### 5.2 Which observations matter most for transverse marks

1. **Pitch at two clearly different steady speeds** (`pitch_observations`, at least two
   speeds 20 % or more apart). If the pitch grows in proportion to speed (exponent of
   ln pitch against ln speed >= 0.7) the source is a fixed-frequency vibration (chatter or a
   structural resonance); if the pitch stays the same (|exponent| <= 0.3) the source is
   locked to a roll, bearing, gear or coil. Speeds closer than 5 % apart are not classified.
   The pitch also gives the frequency `f = u/p`, compared with the stand modes and with the
   order-locked source catalogue.
2. **Gauge variation** at the mark frequency on the exit thickness gauge / X-ray: present for
   third-octave chatter, largely absent for fifth-octave and surface marks.
3. **Roll-change test**: does the mark disappear after a work-roll change, after a
   backup-roll change, or neither?
4. **Faces** (both or one) and **orientation** (transverse, diagonal, chevron, irregular).
5. Onset speed, where the marks first appear (`first_seen`: bite exit, incoming coil, after
   bending or levelling), a chock-accelerometer frequency if one exists.
6. Geometry for the catalogue: work-roll and backup-roll bearings, gear meshes,
   grinder-mark counts, deflector roll and coil diameters. Without bearings and gears only
   the spindle / coupling candidate (twice work-roll rotation, from the work-roll diameter)
   is checked: a match still supports the drive/bearing hypothesis, a mismatch is
   `NOT_OBSERVED` rather than a contradiction.

### 5.3 Using your own mill

The question this section answers: *"I have a machine of a different spec making these
products; how do I change the values?"* A case file holds three kinds of input: the
**machine** (stand and line), the **product and pass**, and the **observations**. For one
diagnosis you edit all three in one case file. For the product survey (section 3.10) you
give the tool a case file of your machine and it takes only the machine keys from it.

**In the guided app** the route (`schedule`) is one list question on both paths with the field
"Roll force (measured)" (`measured_roll_force_n`, kN in the app; a force typed there gets
`measured_provenance` "entered in the band app"); flow stress and friction may be left empty
where the force or a hardening law used for every pass stands in, and a row without a flow stress
can take the product's estimated figure through the explicit action "Use an estimated figure"
(`mean_flow_stress_estimated: true` on the row). The pass under study takes its route row's
force when its friction is left at the typical value (register L-APP-14). Forward slip and
torque of a logged pass stay case-file keys. See `docs/band-app.md`, section 11.7.

**(a) The machine specification.** These keys describe the stand and the line; the product
survey takes exactly these from your file (`physicroll/band_survey.py`, `MACHINE_KEYS`, and
the result lists them under `mills.<kind>.keys_taken`). All values are SI units.

| key | what it is, in plain words | unit | where a mill engineer finds it |
|---|---|---|---|
| `pass.work_roll_radius_m` | work-roll radius (half the ground diameter; use the current roll, not the new-roll size) | m | roll shop records, roll grinder log |
| `pass.width_m` | strip width rolled on this mill (one value for the survey) | m | production schedule, order book |
| `width_model.circumferential_layout` | optional: where the sprays (and a backup-roll contact) sit around the work roll, as angles in the direction of rotation measured from the bite exit (section 7.10); a wrong arc changes the surface cycle, so the layout used is printed in the result | rad | header position and fan width on the stand drawing (angle of the header centre from the bite exit, fan opening angle at the roll), the direction of rotation of the top work roll |
| `tribology.interface_conductance_w_m2k`, `tribology.use_computed_heat_partition` | optional: a heat-transfer coefficient between strip and roll in the bite (else oil conductivity over film thickness), and whether the computed heat share replaces the entered one (section 8.2) | W/(m2 K), - | leave empty unless measured |
| `tribology.speed_law` | optional: your law of friction against the strip exit speed (a law fitted against roll speed differs by the forward slip, a few per cent on the steel benchmark), `form` `plateau_exponential` (`e_folding_speed_m_s` in (0, 100], `standstill_excess` in [0, 0.3]) or `power` (`exponent` in [0, 2], `valid_from_m_s` or null), with `provenance`; used only as one more friction end of the exit speed in the set-up check's sensitivity run (sections 3.14, 8.1) | m/s, - | a fit to your own forward slip or force against speed; leave empty otherwise |
| `hardening.rate_temperature` | optional strain-rate and temperature factor of the flow stress (section 8.3); no default number; enter the rate and temperature terms together or not at all | – | rate-jump and warm tensile tests on your stock |
| `hardening.anneals` | optional (SPEC29 package 16; kept only when entered): 1 to 10 anneal steps of the route, each `{after_exit_thickness_m, kind, flow_stress_drop_fraction, provenance}`; `kind` `"full"` (the strain restarts at zero after that gauge; no drop fraction) or `"partial"` (`flow_stress_drop_fraction` in (0, 1): the strain is set where the law's flow stress is that much lower); an anneal acts between passes (one inside a pass is refused); no default drop. Read by `process.flow_stress` (rows gain `anneals_applied`, the section `anneals` with published anneal steps as references, never used) and by the recipe search's flow-stress rule (register L-MAT-04) | m, – | the plant's route sheet: the gauges after which coils are annealed, and the strength before and after a partial (temper) anneal |
| `pass.friction_coefficient` | Coulomb friction in the roll bite; no catalogue value exists; the foil demos take it from published passes by entry gauge (`physicroll/friction_start.py`: 0.045 at 0.12 to 0.45 mm, 0.0275 at 80 um, 0.022 at 30 um and below), the sheet demos 0.03 to 0.08 | – | back-calculated from measured roll force and forward slip, or the mill's setup model; enter measured passes in `measurement.pass_records` and the tool reports the friction they imply (section 8.5); or leave it null and enter the roll force you logged (`measured_roll_force_n`): the tool backs the friction out of it and uses it (section 8.5.1) |
| `stand.work_roll_mass_kg`, `stand.backup_roll_mass_kg` | moving mass of one work-roll and one backup-roll assembly (roll, necks, chocks, bearings) | kg | roll and chock drawings |
| `stand.work_backup_contact_stiffness_n_m` | stiffness of the work-roll / backup-roll contact | N/m | stand designer's data, or a roll-contact calculation |
| `stand.housing_stiffness_n_m` | stiffness of housing, screws or cylinders of one half stack; not the mill modulus of the whole stand, which is `K = 1/(2*(1/k_contact + 1/k_housing))` | N/m | the stand designer, or backed out of the mill-modulus (stretch) test: `1/(1/(2K) - 1/k_contact)`, as the app does |
| `stand.modal_damping_ratio` | damping of the stand vibration modes | – | modal or tap test; 0.03 is the demo value |
| `stand.roll_youngs_modulus_pa`, `stand.roll_poisson_ratio` | roll material elasticity | Pa, – | roll supplier certificate (forged steel about 210 GPa, 0.3) |
| `spans.entry_span_length_m`, `spans.exit_span_length_m` | free strip length from the bite to the first roll on each side | m | line layout drawing |
| `spans.strip_youngs_modulus_pa` | strip modulus used for the span waves (70 GPa for aluminium) | Pa | material data |
| `kinematics.backup_roll_diameter_m`, `gear_meshes`, `bearings`, `grinder_marks`, `deflector_roll_diameters_m`, `entry_coil_diameter_m`, `exit_coil_diameter_m` | roll and drive geometry that sets the pitches of roll-, gear- and bearing-borne marks | m, teeth, – | drive and bearing drawings, gearbox data sheet, roll shop |
| `lubrication` | rolling-oil viscosity and pressure coefficient, roll and strip roughness (simple film screen) | Pa s, 1/Pa, m | oil supplier sheet, roughness measurements |
| `coolant` (except `blocked_nozzle_indices`) | spray header for the coverage screen: barrel length, nozzle pitch, stand-off, spray and offset angles, roll expansion, assumed excess roll temperature | m, rad, 1/K, K | spray header drawing, nozzle supplier data |
| `tribology` | oil viscosity law, roughness, inlet and strip temperatures, strip heat fraction, friction closure (pass heating and the friction-speed slope) | SI | oil supplier, process data; the strip heat fraction is an assumption unless measured |
| `gauge_control` | gaugemeter AGC compensation gain, cylinder bandwidth, force filter | –, Hz | AGC commissioning sheet |
| `drive` | drive-train inertias and shaft stiffnesses (torsional modes) | kg m², N m/rad | drive-train data, torsional analysis |
| `model_options` (except `bite_response_override`) | bite model choice, bite-damping fraction, flattening limit, cells | – | analyst choices; keep the defaults unless you know why |
| `tribology.friction_closure.model: "load_sharing_curve"`, `contact_friction`, `valley_model`, `contact_ratio_curve`, `valley_film_curve` | the second friction law (section 8.1); the contact friction is REQUIRED with it; the curves default to the published foil pass | – | contact friction from your measured force, torque or slip, or a strip-drawing test; no default |
| `tribology.lubricant.viscosity_table`, `pressure_law`, `roelands_z`, `eyring_stress_pa`, `eyring_stress_pressure_coefficient`, `limiting_shear_stress_pa`, `limiting_shear_pressure_coefficient` | oil viscosity at several temperatures (list of `{"temperature_k", "viscosity_pa_s"}`); the pressure law (`barus` default, `roelands` option); the oil's Eyring and limiting shear stress (no defaults) | K, Pa s, Pa, – | oil supplier data sheet; the shear stresses only from oil tests (section 8.1) |
| `model_options.buckling_model: "sine_mode_and_fe"` | also compute buckling with a wavelength search, a one-mode wave height and the dead load on a table (section 7.13) beside the standard band states; default `"sine_mode"` (absent: no section) | – | slower by about a second; the standard states stay the ones the evidence uses |
| `model_options.bite_model: "half_space"` / `"auto_half_space"`, `model_options.shear_cap_factor` | the reduced half-space foil model for every pass / where Hitchcock stops; the largest friction stress as a share of the shear strength (0 to 1, default 1, used only by that model) | – | `"auto_half_space"` in the foil starting points since SPEC29 A12; run the case with `"auto"` (the mattress model) too to see how far the conclusions depend on the roll-bite model (section 3.3) |
| `width_model.roll` | work-roll barrel length and thermal properties (conductivity, density, specific heat, expansion) | m, W/(m K), kg/m³, J/(kg K), 1/K | roll drawing and roll supplier |
| `foil_gauge_control.reels` (`entry`, `exit`: `coil_radius_m`, `core_radius_m`, `motor_inertia_kg_m2`, `gear_ratio` (1 for the gauge loop when not entered; the validated record adds `gear_ratio_entered`, and the reel budget of section 3.14.1 uses only an entered gear ratio), `runout_m`, `regulator` `"none"`/`"direct"`, `regulator_bandwidth_hz`; `strip_density_kg_m3` (2700)), `ripple_pitches_m` | reels and coil run-out, and the pitches a ripple is chained with through the schedule (section 9.5) | m, kg m², –, m, Hz, kg/m³ | coil and core radii, motor inertia and gear ratio from the drive data; run-out of the coil (dial gauge on the coil surface); the tension regulator's bandwidth |
| `foil_gauge_control` (`gap_mode` required: `"constant_force"`, `"position"` or `"supplied_modulus"` with `effective_mill_modulus_n_m`; `kiss_stiffness_n_m`; `gauge_distance_m`, `gauge_time_constant_s` (or from `measurement.thickness_gauge`), `tension_loop_bandwidth_hz`, `tension_trim_limit_fraction` required; `integral_crossover_rad_s`, `smith_predictor`, `speed.ramp_limit_m_s2`; `provenance` required) | foil gauge control by speed and entry tension beside the gaugemeter section: sensitivities at constant force and constant tension and the tool's own loop (section 9.5) | –, N/m, m, s, Hz, –, rad/s, m/s² | the distance from the roll gap to the thickness gauge and its response time; the tension loop's bandwidth and how far the entry tension may be trimmed (controller documentation); the speed ramp limit; the roll-to-roll stiffness is not known (Phase 3) |
| `width_model.span_alignment` (`entry_span`, `exit_span`: each null or `misalignment_m_per_m` 0 to 0.1, `taper_radius_difference_m` 0 to 1e-3, `roller_radius_m` (default `deflector_roll_radius_m`), `roller` {`outer_diameter_m`, `wall_thickness_m`, `face_length_m`, `youngs_modulus_pa`, `wrap_angle_rad`}; `provenance` required) | the lateral stress that roller misalignment and taper put into the span, for the trough and roller-wrinkle screens; the roller deflection as beam quantities only (section 7.2) | m/m (a survey reading of 0.5 mm/m is 0.0005), m, Pa, rad | roller alignment survey in mm per metre (laser tracker or optical survey of the deflector, idler and coiler rollers); taper from the roller grinding report (radius difference across the strip width) |
| `width_model.coil_winding.ironing_roll` (`load_per_width_n_m`, `traction_coefficient` = the friction between laps; optional `diameter_m`, `cover`, `cover_modulus_pa`), `.air` (`mode`, `viscosity_pa_s`); `width_model.deflector_roll_roughness_rq_m`; `width_model.coil_thermal` (`surface_htc_w_m2k`, `ambient_temperature_k`, `strip_conductivity_w_mk`, `gap_medium`, `interlayer_gap_m`, `hold_times_s`, `provenance`) | the ironing roll and air in the coil (the two bounds of the nip effect), traction on the deflector roll, and the coil temperature after winding against the published coil limits (section 7.15) | N/m, –, m, W/m2K, K, W/mK, m, s | ironing-roll load from the coiler set-up; coil surface temperature against time with a contact probe after winding; the traction coefficient and the surface coefficient are assumptions unless measured |
| `width_model.coil_winding` (`radial_law`: required except for a strip of 9 to 20 µm, where the one published law of 13 µm foil is the default inside its measured pressures, SPEC29 package 5; `provenance` required; `core_stiffness_pa`, `lane_width_m`, `layers`, `tension_taper`, `thickness_profile`, `include_length_profile`, `air_gap_m`, `allocation_radius`) | the coil wound lane by lane beside the present criterion (section 7.15) | Pa, m, – | the stack law from a press test on 50 to 200 laps of the oily foil (pressure against strain); winding tension and taper from the coiler set-up; one stack law for aluminium foil is published (13 µm 8079, loading, 0.4 to 3.8 MPa), `{"kind": "published", "name": "ond20_8079_13um_loading"}` |
| `width_model.spray_header.footprint_profile` (`"tophat"` default / `"parabolic"`), `footprint_width_m` (null = geometric), `htc_flow_exponent` (0.5 to 1.0, default 1) | SPEC22 opt-in header options: the fan profile (parabolic is a stand-in, no measured profile is published), the pattern width along the barrel as built, how cooling follows flow (section 7.1) | –, m, – | nozzle data sheet: the catalogue spray width at your standoff; leave the profile and the exponent at their defaults unless a pressure-film print or a measurement says otherwise |
| `width_model.spray_header`, `coolant_temperature_k`, `roll_heat_fraction_per_roll`, `numerics`, `rolls_carrying_stripe`, `shape_disturbing_coefficient`, `heredity_coefficient`, `cooling_zone_pitch_m`, `strip_centre_m` | spray header and cooling zones of the roll thermal model, coolant temperature, heat share into each roll, numerics | m, W/(m² K), K, – | spray header drawing, coolant system data; flatness-controller zone map; the spray coefficient can be fitted to a roll temperature scan or camber with `--calibrate-spray` (section 7.1) |
| `width_model.coil`, `width_model.deflector_roll_radius_m`, `width_model.grinding` | coil inner and outer radius, winding tension and compaction; deflector (or ironing) roll radius; grinder traverse | m, Pa, m/s, Hz | winder data, line drawing, roll-grinder settings |

Three inputs give coil sizes, and they must describe the same coil.
`kinematics.entry_coil_diameter_m` and `kinematics.exit_coil_diameter_m` are typical diameters of
the coil being unwound and of the coil being wound: they set the pitch of marks that repeat once
per coil turn, and the mill-limit check (section 3.13) reads the entry value as the size of the
entry coil. `width_model.coil` is the finished exit coil (core and outer radius), from which the
coil checks and the exit coil mass are formed. Strip wound from the entry coil onto the same core
and width keeps its volume, so the finished exit coil has the entry coil's outer diameter (the
mill-data demo: a 1.0 m entry coil and an exit coil of 0.3 m core and 1.0 m outer diameter,
2316 kg).

**(a2) The mill data sheet (`mill_limits`, optional, section 3.13).** Not a machine key of the
product survey; a diagnosis checks every pass against it.

| key | what it is | where a mill engineer finds it |
|---|---|---|
| `max_separating_force_n` | the highest total roll force | data sheet or nameplate of the stand ("rolling force") |
| `bending_force_range_n_per_chock` | work-roll bending, decrease (negative) to increase, per chock | data sheet ("bending force"; a listing's "per side" may mean per chock or per side of the mill: ask) |
| `screw_position_difference_range_m` | the tilt range | the screw-down or HGC description |
| `max_roll_surface_speed_m_s`, `max_exit_speed_m_s` | top roll surface speed; top strip exit speed | data sheet ("rolling speed", which may mean either) |
| `main_drive_power_curve`, `drive_efficiency` | motor power against roll surface speed (base and top speed); the drive efficiency | main-drive data sheet and motor nameplate; gearbox data |
| `max_torque_per_work_roll_nm`, `max_roll_mechanical_power_w` | torque at one work roll and power at both rolls | drive and spindle design data |
| `entry_reel_tension_range_n`, `exit_reel_tension_range_n` | the lowest steady and the highest tension FORCE of the unwind and rewind reels | reel data sheet ("tension range"); at foil gauge the lowest value matters |
| `entry_reel_drive`, `exit_reel_drive` | null, or the unwind or rewind reel drive (SPEC25 package 5, read only by the along-coil block, section 3.14.1): `gear_ratio` (above 0, motor speed over reel speed), `motor_inertia_kg_m2` (0 or more, at the motor shaft, as `foil_gauge_control.reels`), `max_motor_torque_n_m` (above 0) and `min_motor_torque_n_m` (0 or more, below the maximum: the lowest torque the drive holds steadily), `max_motor_power_w`, `max_motor_speed_rad_s` (above 0), `loss_torque_static_n_m` and `loss_torque_per_rad_s` (0 or more; M_loss = M_s + k w_motor), all at the motor shaft; `inertia_compensation` (`"on"`, `"off"` or null); `provenance` (required). Every value null unless entered; the gear ratio and motor inertia may instead come from `foil_gauge_control.reels`, and when both give one they must be equal | reel drive data sheet and motor nameplate; the drive's tuning record for the losses and the compensation |
| `work_roll_diameter_range_m`, `backup_roll_diameter_range_m` | scrap size to new size | roll drawings, roll shop |
| `strip_width_range_m`, `max_entry_thickness_m`, `min_exit_thickness_m` | the product range | data sheet ("width", "entry gauge", "exit gauge") |
| `max_coil_mass_kg`, `max_coil_outer_diameter_m`, `spool_diameters_m` | coil limits and the spool (core) sizes the reels take | data sheet ("coil weight", "coil OD", "sleeve" or "spool") |

**(a2b) Two recipe rules (`recipe_checks`, optional, SPEC23 package 10, sections 3.1 and
3.12).** Rule checks against published limits, no model; nothing changes a score.

| key | what it is | where a mill engineer finds it |
|---|---|---|
| `provenance` | required: where the values come from | - |
| `coil_temperature_k` | null or 250-600 K: the coil temperature to check (null = the winding temperature of `width_model.coil_thermal` when given, else not assessable) | a contact probe on the coil after the final pass |
| `hold_time_s` | null or 0 to 1e8 s: the time the coil stays at the entered temperature (needs `coil_temperature_k`) | the coil temperature log |
| `pinhole_standard` | null (by `material.product`) or `"GB/T 3198-2020"`, `"GB/T 33143-2022"`, `"T/ZZB 2638-2022"`, `"IS 16011:2012"`, `"T/ZZB 1203-2019"` | the customer's specification |
| `pinhole_grade` | null (every grade listed) or `ultra_high`, `high`, `ordinary` | the customer's specification |
| `final_gauge_m` | null (the smallest exit gauge of the pass list) or (0, 1e-3] m | the order |

**(a2c) The set-up check (`setup_check`, optional, SPEC24 packages 4 to 7, section 3.14).** The table
of reject classes per pass; nothing changes a score. Messages read "setup_check.<key> must be
...".

| key | what it is | where a mill engineer finds it |
|---|---|---|
| `provenance` | required: where the route and product come from | - |
| `product` | null (= `material.product`) or a catalogue product id; one of the two is needed | the order |
| `route_labels` | null (the schedule rows that chain from the first) or 1 to 12 distinct schedule labels in rolling order, each starting at the exit gauge of the one before | the pass schedule |
| `per_pass` | `"all"` (default: every checked pass computed on its own, section 3.14 "Every pass"), `"case_pass_only"` (the other passes read "computed for the pass under study only"), or a list of route labels (those passes only) | - |
| `per_pass_workers` | null (`min(4, cores)`) or 1 to 8: the processes that compute the passes; never changes a number | - |
| `targets` | null (the catalogue's limits of the product) or an object (SPEC24 package 6, section 3.14 "Product targets"): `thickness_tolerance` (null or `{kind: "relative" or "absolute", plus_minus > 0 (a share up to 0.5, or metres up to 1 mm), judged_by: "local", "absolute_local", "by_weight", "average", "absolute_average" or "not_stated", piece_area_m2: null or (0, 1], provenance}`: replaces the catalogue's classes), `thickness_class` (null or words of one of the product's tolerance classes, e.g. `"ordinary"`, `"local"`, `"T/ZZB 1203"`; null: every class that applies; not with `thickness_tolerance`), `flatness_limit` (null or `{value_i_units > 0, measured_as: "in_mill", "on_line_under_tension", "off_line_unlevelled" or "off_line_levelled", provenance}`), `pinhole_standard`, `pinhole_grade` (as `recipe_checks`), `weighed_piece_length_m` (null or > 0: the length along the strip of the piece the standard weighs), `confirmed` (false by default: true says the catalogue targets are yours), `provenance` (optional) | the order, the customer's specification, the standard the product is sold to |
| `disturbances` | null or an object of shares, each null or in (0, 0.5] (0.02 is 2 %; a zero is refused): `flow_stress_fraction` (null: 2 %, a typical hardness variation from the literature), `stock_thickness_fraction` (null: 5 % for a foil product, from one foil producer's stock; none for strip), `friction_fraction`, `entry_tension_fraction`, `exit_tension_fraction`, `exit_speed_fraction` (null: not assessed, "needs your value"), `entry_thickness_fraction` (null: as the passes before leave it; entered: the measured entry-gauge variation of the pass under study, used there instead), `provenance` (optional) | coil records of hardness and stock gauge; tension and speed logs; the speed ramp at the head and tail |
| `sensitivity` | null (Part B not run) or an object (SPEC24 package 7, section 3.14 "What moves it"): `passes` (`"last_checked"`, the default; `"all"`; or a list of route labels), `settings` (null: all twelve; or a list of `exit_speed`, `entry_tension`, `exit_tension`, `reduction`, `oil_inlet_temperature`, `bending`, `work_roll_camber`, `spray_level`, `coolant_temperature`, `work_roll_radius`, `roll_roughness`, `coil_start_temperature`), `workers` (null: `min(4, cores)`, or 1 to 8; never changes a number); the steps are fixed | - |
| `along_coil` | null (the block is not supplied) or an object (SPEC25 package 2, section 3.14.1 "Along the coil"): `passes` (`"last_checked"`, the default; `"all"`; or a list of route labels in rolling order), `thread_speed_m_s` (0, 5], `thread_length_m` (0, 1000] (strip run at thread speed before tension comes on: the gap to the reel plus the wraps), `tension_on_time_s` [0, 600], the ramps as a rate `ramp_up_m_s2`, `ramp_down_m_s2` (0, 10] or a time `ramp_up_time_s`, `ramp_down_time_s` (0, 1000] (one of the two per ramp), `tail_speed_m_s` (0, 5], `tail_length_m` [0, 5000], `heel_wraps` [0, 1000], `entry_coil_radius_m` (above the entry core; the entry coil of the first pass of `passes`; null: half of `kinematics.entry_coil_diameter_m` when that pass is the pass under study), `entry_core_radius_m`, `exit_core_radius_m` (above 0; null: `foil_gauge_control.reels.<side>.core_radius_m` when entered), `roll_start` (`"cold"` default, `"steady"`, or `"after_standstill"` with `standstill_s` [60, 604800] and `coolant_during_standstill` `"on"`/`"off"`, SPEC30 package 5) and `inertia_compensation_error_fraction` [0, 1] (the share of the inertia force a reel's compensation leaves, read by the reels, SPEC25 package 5; null: the reels show one listing's stated band beside the uncompensated error), `bearing_oil_film` (null: off; or an object, SPEC25 package 4: `form` `"saturating"` with `a_m` (0, 1e-3] and `b_m_s_per_n` above 0, or `"speed_curve_times_force_modifier"` with `speed_curve` 2 to 20 points `{roll_surface_speed_m_s, film_m}` with the speeds increasing, `force_modifier` 2 to 20 points `{force_n, factor}` with the forces increasing and the factor 1 at `zeroing_force_n` (above 0); every point above zero; the keys of the other form null; `provenance` required), `packing` (SPEC30 package 3: one of `packing_factor` (0.5, 1], `lap_gap_m` (0, 1e-5] or `weighed_coil` `{mass_kg, outer_diameter_m, inner_diameter_m}`, with `provenance`), `idle_rolls` (SPEC30 package 4: `{rolls, provenance}`, each roll `name`, `side`, `diameter_m` (0, 2], `inertia_kg_m2` or `mass_kg` with `form` and for a tube `wall_m`, optional `drag_torque_n_m`), `provenance` (required). Every value is null unless entered: none has a default that stands for your mill | m/s, m, s, m/s2, wraps | the mill's thread and ramp settings (level-2 or drive set-points), the tail and heel practice, the spool cores and the coil sizes |
| `recipe` | null (the block reads `not_supplied`) or an object (SPEC27 package 2, section 3.14.2 "A recipe: proposed and checked"): `mode` (`"check_entered"`, the default: no search; `"propose"`), `stock_thickness_m` (0, 10 mm], `final_thickness_m` (from 4.0 µm per sheet to below 10 mm, below the stock, and checked against the gauge floors of the product's kind of last pass, section 10.1 and SPEC29 package 2; null: the route's first entry and last exit gauge), `transfer_thickness_m` (a list of gauges strictly between them, each a pass's exit), `max_reduction` [0.05, 0.65] (null: 0.60), `min_reduction` [0.02, 1) below the maximum (null: 0.02), `max_passes` (null: 10; a whole number from 1 to 12), `flow_stress` (null or `"route"`: the route's passes by gauge; `"hardening"`: the entered work-hardening law; or 2 to 12 points `{exit_thickness_m, mean_flow_stress_pa}`), `speed_by_gauge` (null: the route by gauge; or 1 to 12 points `{exit_thickness_m, exit_speed_m_s}`), `tension_share` (null: the route row with the nearest exit gauge; or `{entry, exit}` shares of the flow stress in (0, 0.9)), `reel_range` (`"move_tension"`, the default, or `"report_minimum"`), `blocking` (a list from `model_range`, `herringbone_band`, added to the entered mill limits and the exit temperature limits), `exit_temperature_limit_k` and `last_pass_exit_temperature_limit_k` (313.15 to 473.15 K, kept only when entered, SPEC29 A14: the hottest the strip may leave a pass before the last, and the last pass; not entered: 110 °C for foil, and 80 °C on the last pass of a collector foil), `split` (`"equal_reductions_else_margin"`, the default, or `"largest_smallest_margin"`: the grid route always), `grid_steps` (null: 36; 18 to 72), `friction_levels` (null or 1 to 4 factors in [0.5, 2] on the case friction), `states_for` (`"last"`, the default, or `"all"`; read by the check of the proposal, SPEC27 package 3), `plant` (null, the default; or an object `{route, cells, provenance}` with strict keys: the plant's own recipe values to set beside the tool's, SPEC27 package 5, section 3.14.4; `route` null or `"entered"`, `cells` 0 to 200 objects `{pass, state, quantity_id, value, unit, provenance}` with `pass` a schedule label or `"last"`, `state` one of the record's states, `quantity_id` a cell of that state (a part named for a cell of several parts, e.g. `exit_tension.reel_force_n`), `value` a finite number in the cell's SI unit (a text only for a cell with no unit), `unit` that SI unit exactly; a value in another unit is refused naming both units; messages read `setup_check.recipe.plant.<key> must be ...`), `roll_starts` (`"as_entered"`, the default: the crown part runs the along-coil block's roll start only; `"both"`: also the other start, for the warm-roll bending cells of the record, SPEC27 package 4, section 3.14.3), `stop_time_s` (null, the default: the quick-stop cell of the record needs it; or seconds from the run speed to standstill, more than 0 and up to 120), `provenance` (required). Messages name the key (`setup_check.recipe.<key> must be ...`) | - | the stock and product gauges of the order; the mill's own rules where you have them |
| `doubled_inputs` | null (absent from the validated case) or an object (SPEC29 package 14, "Rule rows of the doubled pass"): `provenance` (required), `partner_sheet_entry_thickness_m`, `partner_sheet_exit_thickness_m` (the other sheet of the doubled pass; the route's gauges are the first sheet's; above 0 and below 1 mm, the exit below the entry), `sheets` (a whole number from 2 to 6; more than two is refused as not modelled), `finishing_roll_ra_m` (the finishing work roll's roughness Ra, above 0 and below 5 µm). Each null unless entered; none has a default. Read only by the rule rows of `setup_check.doubled_pass` (and `sheets` by its estimate) | m, sheets | the plant's doubled-pass practice: the two sheets' gauges, the pack, the finishing roll's grinding |
| `roll_set` (top level, SPEC30 package 9) | null (absent from the validated case) or `{work_roll_diameters_m: [top, bottom] or null, backup_roll_diameters_m: [top, bottom], ground_on: ISO date (optional), provenance}`: the rolls in the mill today. One source: `pass.work_roll_radius_m` must be half the mean of the work pair, `kinematics.backup_roll_diameter_m` the mean of the backup pair and `width_model.roll_stack.backup_roll_diameter_m` null or that mean (refused otherwise, naming the key and the value). With two rolls that differ the mark rules test each roll and keep the better one; the catalogue lists each backup roll; a work pair more than 50 µm apart is marked; the roll gap and the stack take the means | m | the grinding card |
| `between_passes` | null (absent from the validated case) or an object (SPEC30 package 6, section 3.14 "Between the passes"): `wait_before_s` (an object of route labels and seconds, 0 to 1e7; not the first pass of the route; at least one), `provenance` (required). The pass after a wait enters at the coil temperature of the tool's own coil cooling; needs `width_model.coil_thermal` with the gap between the laps and `width_model.coil` | s | the production log: the time from the end of one pass to the start of the next |
| `stock` | null (absent from the validated case, also when no value is given) or an object (issue 95, section 3.14 "Strip break indicators"): `flatness_i_units` [0, 10000], `crown_fraction` [0, 0.5] (the larger of crown and wedge as a share of the thickness), `trim_per_side_m` [0, 1], `trim_thickness_m` (0, 0.1] (the thickness at the last edge trim), each null unless entered, and `provenance` (required with a value). Read only by `setup_check.break_indicators` | I-units, shares, m | the stock's certificate; the trimming line's record |
| `handling` | null (absent from the validated case, also when no value is given) or an object (issue 95, section 3.14 "Output and drive energy"): `time_s` [0, 100000] (the time the mill stands between two coils, the same for every pass) and `provenance` (required with a value). Read only by `setup_check.output_energy` | s | the production log |
| `measured_strength` | null (absent from the validated case, also when no value is given) or an object (issue 88): `tensile_strength_pa` (0, 2e9] (measured on the strip after the last pass; after the pass before it when the last one is doubled) and `provenance` (required with a value). Read only by the row "Strength and elongation" | Pa | the tensile test of the coil |
| `after_mill` | null (absent from the validated case, also when no value is given) or an object (issue 95, section 3.14 "Surface for coating and final anneal"): `corona_at_slitter` (true / false), `time_to_coating_s` [0, 1e9], `oil_distillation_end_point_k` [350, 800], `anneal_temperature_k` [300, 900], `anneal_time_s` (0, 1e8], `last_pass_roll_roughness_rq_m` (0, 1e-4] and `provenance` (required with a value). The first two are read only by `setup_check.surface_for_coating`, the next three only by `setup_check.final_anneal`, the roughness of the last pass's work roll by both and by nothing else | s, K, m | the slitter and furnace records; the rolling oil's data sheet; the roll shop's record |

**(a3) The roll stack (`width_model.roll_stack`, optional, sections 3.2 and 7.16).** The rolls
as drawn and the bender as built; the stack is computed for the case pass at both feedback
levels, beside the shape chain. Messages name the key (`width_model.roll_stack.<key> must be
...`).

| key | what it is | where a mill engineer finds it |
|---|---|---|
| `bearing_centre_distance_m` (required; > backup barrel, <= 10 m) | distance between the backup-roll bearing centres | stand drawing, backup-roll chock drawing |
| `bending_centre_distance_m` (required; >= work barrel, <= 10 m) | distance between the work-roll bending cylinders (bender centres) | stand drawing, work-roll chock and bending block drawing |
| `work_barrel_length_m`, `backup_barrel_length_m` (null: the thermal model's barrel; the work barrel) | barrel lengths | roll drawings |
| `backup_roll_diameter_m` (null: `kinematics.backup_roll_diameter_m`) | backup-roll diameter of this campaign | roll shop record |
| `bending_reaction` (`"housing"` default or `"backup_chock"`) | what carries the bender's reaction: the housing (then the screw load is strip force + kiss force + twice the bending per chock) or the backup chock | bending block drawing; ask the mill builder |
| `bending_n_per_chock` (default 0) | the bending in use on this pass, PER CHOCK; positive opens the gap at the barrel ends ("increase bending"), negative closes it ("decrease bending") | bending set-point of the pass in the level-2 log; a listing's "per side" may mean per chock or per mill side: ask |
| `work_roll_ground_camber`, `backup_roll_ground_camber` (null: flat; `{"form": "parabolic", "radius_amplitude_m"}` centre minus barrel end on radius; `{"form": "profile", "x_m", "radius_deviation_m"}` from the mill centre; work roll only: `{"form": "roll_ground_profile"}` = the measured `width_model.roll_ground_profile`, not de-trended, its symmetric part) | the ground camber of one roll as a radius deviation, positive = larger roll | roll grinding record or roll drawing (a crown on DIAMETER is twice the radius amplitude) |
| `include_thermal_camber` (default true) | add the healthy-header thermal camber of the roll thermal model | - |
| `held_when_actuator_moves` (null: the screw position when `foil_gauge_control.gap_mode` is `"position"`, else the screw load; or `"screw_load"`, `"screw_position"`, `"centre_gauge"`) | what the mill holds while the bender or the load moves | how the gauge control runs: force control holds the load, position control the screw position |
| `numerics` (null: 20 mm body, 10 mm in the last 60 mm of the strip and outside it; or `body_slice_m`, `edge_zone_m`, `edge_slice_m`, `overhang_slice_m` in [0.002, 0.1] m) | slice layout | - |
| `provenance` (required) | where the values come from | - |
| `entry_profile` (SPEC23 package 6; null: flat; `{"form": "parabolic", "crown_m"}` centre minus edge of the incoming strip within +/- 0.2 x the entry gauge; `{"form": "from_entry_crown"}` parabolic with `width_model.entry_crown_m`; `{"form": "profile", "x_m", "thickness_deviation_m"}` 2-200 increasing positions from the strip centre to the strip edge) | the thickness profile of the incoming strip (both sides), taken relative to its width-weighted mean | a thickness scan of the incoming coil (an X-ray or isotope profile gauge at the entry, or the exit profile of the previous pass) |
| `entry_flatness_i_units` (null: flat; `{"x_m", "i_units"}` 2-200 positions from the strip centre) | the latent flatness of the incoming coil, longer fibre positive, mean removed by width | the shapemeter of the previous pass (its zone readings, mirrored about the centre) |
| `include_entry_tension_feedback` (default false) | also show the stack with the entry-tension term of the pointwise feedback, as a third level | - |
| `screw_position_difference_m` (SPEC23 package 7; default 0; in [-5e-4, 5e-4] m) | the tilt: screw position at the far side minus the near side, of the upper roll pair (the model's screw positions; the lower pair mirrors it, so the roll gap at the bearing centres opens by this at the far side and closes by it at the near side), counted from the state with equal screw loads per side at the case exit gauge; positive opens the gap at the far end. The NEAR side is the barrel end `z = 0` of the width model's barrel coordinate (where the header's first nozzle is), the FAR side `z = L`; the tool does not know which is the drive side | the tilt (levelling) set-point of the screw-down or HGC, as a difference between the sides; a mill whose screws act on one roll pair only shows twice this as its cylinder difference for the same gap |
| `entry_wedge_m` (SPEC23 package 7; default 0; within +/- 0.2 x the entry gauge) | entry thickness at the far strip edge minus the near edge, linear across the strip | a thickness scan of the incoming coil |

With a tilt, an entry wedge or a strip off the mill centre (`width_model.strip_centre_m`, barrel
coordinate `z`; the mill centre is `L/2`) the stack is also solved over the whole barrel
(section 7.16, `levels.<level>.full_length`); a strip whose edge leaves the shorter barrel is
refused (`width_model.strip_centre_m: a strip edge leaves the roll barrel ...`). A tilt range in
`mill_limits.screw_position_difference_range_m` is read in the same frame (per roll pair, from
the equal-load state).

**(a4) The lateral-flow filter (`width_model.lateral_flow`, optional, SPEC23 package 6,
section 7.2).** Null, or `{"beta": (0, 1], "provenance"}`. `beta` has no default: the one
published value, 0.05, is for steel [P3-OGA91 FT eq. 18], and none is known for aluminium foil.
With it the steady profile is also shown with sideways metal flow in the roll gap
(`width.shape.lateral_flow`); nothing else changes.

**(a5) Roll ends, edge heaters and the strip-edge tension limit (`width_model.roll_ends`,
optional, SPEC23 package 8, sections 7.1 and 7.16).** Null, or

| key | what it is | where a mill engineer finds it |
|---|---|---|
| `end_htc_w_m2k` (default 0 = insulated) | heat-transfer coefficient over the end face of the work-roll barrel, one number or `[near end z = 0, far end z = L]`, W/m2K | a roll temperature scan past the strip edge to the barrel end; there is no published value for a roll neck and chock path |
| `end_temperature_k` (default null = the coolant temperature) | temperature the end faces exchange heat with, K | the chock or neck temperature |
| `heaters` (default none; at most 4) | hot-edge inductors or other surface heat inputs: `{"start_m", "end_m", "power_w"}`, zone in the barrel coordinate `z` (from the near barrel end), the power entering ONE work roll's surface over the zone (circumferential mean), W; inside the barrel, not overlapping | the edge-heater data sheet and setting: the power AT THE ROLL (the tool has no efficiency model), the zone length along the barrel and its distance from the strip edge |
| `edge_tension_limit_pa` (default null: none) | the largest strip-edge tension ABOVE the mean exit tension the plant accepts, Pa; without it the edge indicator is reported and not judged | the plant's break or edge-crack experience; one patent quotes tight edges "in excess of 1000 psi" (6.9 MPa) above the body, as context only [P3-EP199 EX] |
| `provenance` | where these come from | - |

Without the key every roll temperature, camber and flatness number is unchanged, bit for bit.
Hot-edge SPRAY rows (oil up to 120 C in 26 mm zones [P3-LEC VP]) are a separate option of the
multi-row header (package 9), not a heater. No published hot-edge system gives its power,
temperature rise or distance from the edge (research 1.4); a roll temperature scan past the
strip edge (the fall-off of section 7.1) is the data that would check the end loss.

**(a6) A spray header of several rows (`width_model.spray_rows`, optional, SPEC23 package 9,
sections 7.1 and 7.11).** Null (the default) is the single row of `width_model.spray_header`,
every number as before; the tool assumes no row layout. Otherwise `{"rows": [1 to 4 rows],
"provenance"}`, the rows of ONE work roll's header (the same header on both work rolls, as
`spray_header`). Each row:

| key | what it is | where a mill engineer finds it |
|---|---|---|
| `role` | `basic` (lubrication, set to the strip width), `selective` (switched by the flatness zones), `edge`, `hot_edge` | the header drawing |
| `flow_share` | the row's fraction of the header's TOTAL flow, (0, 1]; the shares sum to 1 (within 1e-9). The spray coefficient `spray_header.spray_mean_htc_w_m2k` and the oil flow `local_coupling.oil_flow_per_nozzle_m3_s / spray_header.nozzle_pitch_m` are the header totals | the nozzle flows of each row at the header pressure; published: basic 20-30 %, selective 70-80 % [P3-WEN EX] |
| `nozzle_pitch_m`, `standoff_m`, `spray_angle_rad`, `offset_angle_rad`, `first_nozzle_position_m`, `footprint_profile`, `footprint_width_m`, `htc_flow_exponent` | the row's geometry; null = the header's value | the header drawing and the nozzle catalogue |
| `zone_controlled` | whether the zone valves switch the row; null = by role (basic no, the others yes) | the valve list |
| `stays_on_when_zone_closes` | whether the row keeps spraying when a zone closes; null = by role (basic yes, the others no). A zone-controlled row cannot also stay on (refused) | the header drawing (does a lubrication row stay on?) |
| `coolant_temperature_k` | the row's own coolant temperature, [200, 600] K; null = the case coolant (a hot-edge row carries its own: oil up to 120 C [P3-LEC VP]) | the hot-edge spray set-up |
| `nozzle_levels`, `blocked_nozzle_indices` | per row, as for the single-row header | the fault state of each row |

With rows every nozzle reference is `(row, index)`: `events[].row`,
`flatness_control.control_zone_nozzles` as `[[row, index], ...]` lists, `zone_step_test.row`; a
nozzle index beyond its row is refused with the row named. With one row the plain index keeps
working; without `spray_rows` a `row` key is refused. With more than one row the header-level
`nozzle_levels` and `blocked_nozzle_indices` are refused (give them per row). The results give
flat nozzle indices over the rows in order (row 0's nozzles first) with `row` and
`row_nozzle_indices` beside them. The flatness loop and the step test act only on
zone-controlled rows; by default control zone `k` takes nozzles `k*m` to `k*m + m - 1` of every
zone-controlled row (`m` = round(`cooling_zone_pitch_m` / row pitch), 1 without it), so rows of
the same layout switch together; enter `control_zone_nozzles` for another layout. The spray-bar
drawing (`band_width.spray_layout`, the app's drawing) gains the rows: per row its nozzles, its
levels, whether the flatness control switches it and whether it stays on. Valve types are not a
key: the loop's `valve_levels` hold what a valve can do (on/off, steps; a pulse-width valve as
levels of its duty ratio, 10-90 % drawn [P3-LEC VP]); no valve dynamics, pulse timing or minimum
on and off time (none found in an open source). The simple coverage check of the screens
(`coolant`, one row of identical nozzles) is not assessed when rows are entered
(`screens.spray_coverage.status` `NOT_ASSESSED_HEADER_OF_ROWS`, with the reason): it would count a
header the case no longer describes, and no evidence item reads it (the width model's own results
are used).

**(a7) Nozzles that are not all the same distance apart (SPEC29 package 9, optional; register
L-HEAT-19).** `width_model.spray_header`, or any row of `spray_rows`, takes one of two forms
beside its other keys, never both:

| key | what it is | where a mill engineer finds it |
|---|---|---|
| `nozzle_positions_m` | the position of every nozzle from the barrel end of nozzle 1, strictly increasing, on the barrel (at least 2); with it, optional parallel lists `footprint_widths_m` (null entries: the header's width) and `flow_factors` (the nozzle's flow against the reference nozzle, 0.01 to 100) | a header measured on the mill or its drawing: positions, not a spacing |
| `blocks` | a list of `{count, spacing_m}` from the barrel end of nozzle 1, in any order (fine at both edges, at one edge, in the middle); each block may carry `footprint_width_m` or `spray_angle_rad` (its nozzle type) and `flow_factor`; `first_nozzle_position_m` places nozzle 1, else the nozzles are centred on the barrel as an equal header (first and last nozzle equally far from the ends) | the header drawing: how many nozzles at which spacing, in order |
| `side` | `entry`, `exit` or null: the side of the roll the header or row sprays from; recorded and reported, not modelled | the mill layout |
| `feed` | SPEC30 package 7 (L-HEAT-19, L-MACH-08): `{end, pressure_fall_fraction, provenance}`, where the header (or row) is fed (`near`: the barrel end of nozzle 1, `far`, `centre`, `both`) and how much lower the pressure is at the low point (above 0, at most 0.6). Each nozzle's flow factor is then sqrt(1 - dp (1 - (1 - xi)^3)), xi from the fed nozzle to the farthest one, normalised to a mean of 1; a header without positions or blocks gets one block of its own equal nozzles. Not with entered flow factors. One spray-bar guide's example loses 6.8 % at the far nozzle [ID-BJ VP] (a reference, not your header): flow factors 1.0262 at nozzle 1 and 0.9907 at nozzle 28 | two pressure gauges on the header, or the header maker |

With a layout `nozzle_pitch_m` may be left out: the validated header carries the mean spacing
(covered length over the nozzle count) for display only, and `layout` (positions, widths, flow
factors, covered length, the blocks in words). Two blocks join at the mean of their spacings:
each nozzle owns half the distance to each neighbour, so a block of `count` nozzles at
`spacing_m` covers `count × spacing_m` of barrel. The owner's example, 40 nozzles with 18 at
about 26 mm and 22 at about 35 mm, is `"blocks": [{"count": 18, "spacing_m": 0.026},
{"count": 22, "spacing_m": 0.035}]` (or with the fine nozzles split over both edges,
`[{"count": 9, ...0.026}, {"count": 22, ...0.035}, {"count": 9, ...0.026}]`): it covers
468 + 770 = 1238 mm, mean spacing 30.95 mm, the gap at the join 30.5 mm. Where the fine block
sits on a given header is an input; the tool assumes no placement. The cooling weight is
normalised so that a healthy header averages 1 over the length its nozzles own [derived in
SPEC29]: with equal nozzles the 26 mm block gets 35/26 = 1.35 times the weight (and the liquid)
per metre of the 35 mm block. A different nozzle type per block (`footprint_width_m`, e.g. a
wider fan where the spacing is wider) and flow factors enter the same sum. The vendor-overlap
flag and the footprint description are formed per block and name the block. Without a layout
every number is the equal-spacing one, bit for bit; the committed headers entered as positions
give the same steady solution to 1e-12 relative (`tests/test_spray_layout.py`).

**Typical headers per mill class (SPEC29 package 10; register L-HEAT-20).**
`physicroll.spray_rows.typical_header(mill_class, barrel_length_m, rows=None,
edge_nozzles_per_side=None)` returns a `width_model` fragment (`spray_header`, `spray_rows`)
with the provenance "typical header from the literature (SPEC29), not your mill's" and every
value tagged published (source id and read level) or assumed. Classes: `foil_mill` (one
selective row at 52 mm [SN6 VP]; option `basic_and_selective`, 25 % and 75 % [SN2 FT]; fan 30°
and twist 15° [SN5 VP]; nozzle to roll 0.13 m and 10 l/min per nozzle assumed; entry side
[SH-2 FT]), `foil_mill_fine_edges` (26 mm at both edges [SH-3 EX], 52 mm in the body; the edge
count is assumed, 6 per side, and is a parameter), `four_high_cold` (two selective rows, equal
share, 52 mm, 31.6 l/min at 5 bar, entry side [SN14 FT]), `six_high_cold` (two work-roll rows,
30 l/min [SH-4 FT]; 52 mm assumed; side not set: the sources disagree) and `can_stock_mixed`
(25 × 26, 16 × 52, 25 × 26 mm [SH-1 EX], covering 2132 mm; a can-stock cold mill outside the
single-stand screen, an example of a published mixed header). The fragment has no spray
coefficient: enter your own (its basis is the problem of L-HEAT-03). The flow per nozzle and
the pressure are tagged values beside the fragment, not header keys. Nothing in the engine reads
a typical header; the product survey's presets are unchanged.

**(b) The product and the pass.** `pass` gauges (`entry_thickness_m`, `exit_thickness_m`),
`mean_flow_stress_pa`, `entry_tension_pa`, `exit_tension_pa`, `exit_speed_m_s`; `material`
(alloy, temper, yield stress, modulus, Lüders strain, magnesium, grain size,
`final_pass_doubled`, `product`); `hardening`; `schedule` (the other passes of the route);
`incoming_variation`; and the case-specific width inputs `bite_heat_per_width_w_m`, crowns,
incoming ridges, previous strip widths, lateral compressive stress and `shape_inputs`. Take
them from the pass schedule, the material certificate and the process data of the coil you
are diagnosing.

**The roll force you logged, in place of friction (SPEC26).** `pass` and every `schedule[i]`
row may carry, each optional and kept in the result only when entered:
`measured_roll_force_n` (above zero: the total roll force the mill displays for that pass,
from the load cells; this is the screw load, see section 8.5.1), `measured_provenance` (required
with a force: where it was read), `measured_forward_slip_fraction` (in (-0.2, 1), needs a force)
and `measured_torque_per_work_roll_n_m` (above zero, needs a force). With a force,
`friction_coefficient` may be null: the tool backs the friction out of the force (section
8.5.1); without a force a null friction is refused ("schedule[i] needs friction_coefficient or
measured_roll_force_n"). An entered friction is always used as entered and the backed-out value
is shown beside it. `schedule[i].mean_flow_stress_pa` may be null only when `hardening` is
entered with `use_computed_flow_stress` true and its `reference_thickness_m` is at or above the
row's entry gauge; otherwise the message names the three ways out: enter the flow stress; take
the estimated figure, entered as the value with `schedule[i].mean_flow_stress_estimated: true`
(the marker records that the value came from the estimate action; it is the finished strip's
strength from `band_products.estimated_flow_stress`, too high for an earlier pass); or a
hardening law used for every pass. `pass.mean_flow_stress_pa` stays required. A logged force on
the pass under study cannot be combined with `model_options.bite_response_override`.

**(c) The observations.** `observation` (sections 5.1, 5.2 and 3.8), plus the fault state of
the cooling system you know of: `width_model.blocked_nozzle_indices`, `nozzle_levels`,
`events` and `coolant.blocked_nozzle_indices`. Leave an observation `null` when nobody has
looked.

**(d) One diagnosis on your mill.** Copy the template, replace the machine keys of (a) with
your mill's, the pass and material of (b) with the coil's, record the observations of (c),
and run it:

```
cp scenarios/band_diagnosis_template.json my_mill.json
python -m physicroll.band_cli my_mill.json --out my_output
```

**(e) The product survey on your mill.** The survey keeps its rules for the product side
(section 3.10) and takes the machine keys from your file; the pass, material, schedule,
observations and case-specific inputs of that file are ignored. The file is validated by the
engine's own case validation; it must be a `physicroll.band_case.v2` case with a
`width_model` and with `model_options.bite_response_override` null. A product whose survey
pass your mill cannot take (for example the bite model's guards `h0/R <= 0.05` and
`width/h0 >= 20`) appears as a row with the reason, not as an error. Fill in
`width_model.coil` and `width_model.deflector_roll_radius_m` (both `null` in the template) to
get the coil-ridge and roller-wrinkle thresholds; without them the survey reports those two as
not assessable.

```
python -m physicroll.band_survey --out my_survey --mill my_mill.json
python -m physicroll.band_survey --out my_survey --foil-mill scenarios/band_diagnosis_battery_foil.json --sheet-mill my_mill.json
python -m physicroll.band_survey --out my_survey --mill my_mill.json --products battery_collector_foil,household_foil,litho_sheet
python -m physicroll.band_survey --out my_survey --mill my_mill.json --products battery_collector_foil,household_foil --overrides scenarios/band_survey_overrides_example.json
python -m physicroll.band_survey --out my_survey --mill my_mill.json --products battery_collector_foil,litho_sheet --write-cases my_cases
python -m physicroll.band_cli my_cases/litho_sheet.case.json --out my_output
python -m physicroll.band_cli --product-survey --out my_survey --mill my_mill.json --products litho_sheet
```

- `--mill` uses one file for both gauge classes; `--foil-mill` (exit gauge below 0.2 mm) and
  `--sheet-mill` (0.2 mm and above) supply them separately and take precedence over `--mill`.
  The friction of your file's pass is used for every product, and its pass speed where the
  catalogue publishes none. The result records the file and the keys taken
  (`options.mill_files`, `mills.<kind>.source`, `keys_taken`, `keys_not_taken`).
- `--products` takes catalogue ids (`docs/thin-gauge-products.md`); an unknown id is an
  error that lists the valid ones. Rows keep their catalogue number.
- `--overrides FILE.json` replaces survey-pass values per product with your own:
  `{"product_id": {"key": value}}` with the keys `entry_thickness_m`, `exit_thickness_m`,
  `mean_flow_stress_pa`, `exit_speed_m_s`, `entry_tension_pa`, `exit_tension_pa`,
  `friction_coefficient`, `width_m` and `doubled`; other keys are rejected. Each overridden
  value is listed in the row's `user_supplied_values` ("user-supplied (overrides file ...)")
  and the catalogue or assumed entry it replaces is dropped from the row's provenance.
  `scenarios/band_survey_overrides_example.json` is a synthetic example (the battery-foil
  demo's 30 -> 18 um final pass).
- `--write-cases DIR` writes one ready-to-edit case per surveyed product
  (`DIR/<product_id>.case.json`): the survey pass on the chosen mill, `material.product` set,
  every observation null, the case-specific inputs reset, and `notes` that say which values
  came from the catalogue (with source ids and read status), which were assumed, which came
  from your mill file and which you supplied. It is a starting point: replace the pass and
  material with plant values and record the observations before reading a diagnosis from it.

Without any of these options the survey is the one of section 3.10, unchanged. Its two default mills ship
with the code (`physicroll/band_survey_mills.py`, the machine sections of
`scenarios/band_diagnosis_battery_foil.json` and `scenarios/band_diagnosis_lengthwise_bands.json`;
a test checks that they agree), so the default survey also runs from an installed wheel without
the repository's `scenarios` directory; the scenario files stay the demo sources.

**(f) What stays synthetic or literature-based, and what matters most.** Unless you replace
them: the product side of the survey is the literature catalogue plus the stated assumptions
(the 0.20 / 0.23 tension fractions, 180 MPa where no as-rolled strength is published, 30 %
where no reduction is published, the starting friction on the demo mills); the demo mills and the
template are synthetic; the strip heat fraction (`tribology.strip_heat_fraction`) and the
bite-damping fraction (`model_options.bite_damping_transit_fraction`) are assumptions in
every case. What the code shows the results depend on most:

- the roll-bite force rises steeply with friction (section 3.3 probe: 0.959 to 2.49 kN/mm
  from friction 0.03 to 0.05 at the demo case pass), and the bite is rejected above a
  friction limit; supply your friction if you have it;
- the chatter critical speed: each diagnosis's lever table (`levers.rows`, section 11.5)
  gives its change with friction, reduction, entry and exit tension, entry span length and
  structural damping on your mill, and the speed margin is given with and without bite
  damping because the closure is unvalidated;
- the strip-to-mill modulus ratio, and hence how far the roll gap moves the gauge, follows
  `housing_stiffness_n_m` and `work_backup_contact_stiffness_n_m`;
- the thermal stripe heights scale with the heat share into the rolls
  (`roll_heat_fraction_per_roll` or `1 - strip_heat_fraction`) and the spray coefficients
  (section 3.9);
- the bite-free thresholds follow closed-form expressions of the inputs: the trough onset
  stress scales as `(h/a)*sqrt(E*sigma)` (gauge, span length, span tension), the
  roller-wrinkle threshold with the deflector radius, the critical coil ridge height with the
  gauge, the coil radii, the yield stress minus the winding tension and the compaction factor
  (section 7.2), and the dead band with gauge over width.

Optional section added in SPEC17 package 4: `measurement` (v2 only; `null` = not supplied)
with `shapemeter`: `zone_width_m` (0-0.5 m) and `zone_count` (1-400) from the shapemeter data
sheet or the level-2 configuration, optional narrower `edge_zone_width_m` with
`edge_zone_count_per_side`, `centre_m` (null = the strip centre of the width section),
`neighbour_spreading_fraction` (0-0.25, keep 0 unless the vendor states it),
`resolution_i_units` (null unless the vendor gives one; then the tool's 2 I-unit band
threshold is used) and `provenance`. `thickness_gauge` (SPEC17 package 5, section 11.6):
`spot_length_m` along the strip (0-1 m; with `foil_gauge_control` at most twice its
`gauge_distance_m`, the spot being centred on the gauge) and `time_constant_s` of the first-order response
(0-10 s) from the gauge data sheet, optional `sample_interval_s`, `position_m` on the barrel
(null = strip centre), `spot_width_m` across the width, and `provenance`. Section 7.6.
Optional since SPEC29 package 15: `noise_m`, the gauge's own noise at two sigma (above 0 and up
to 10 um; kept only when entered), read only by the set-up check's `measurement_noise`.

Optional keys added in SPEC17 package 3 (absent and `null` give the same result; the template
lists them with `null`): `width_model.spray_wetted_arc_rad` (arc of the circumference the spray
wets, in (0, 2*pi]; only expresses the spray coefficient on a jet-zone basis, section 3.12; it
does not enter the roll thermal model), `tribology.oil_flash_point_k` (oil data sheet) and
`tribology.oil_supply_temperature_cap_k` (a site or insurer cap), both 250-700 K, used only by
the fire-limit check (section 3.12); the guided app asks for the two oil limits.
`width_model.strip_temperature` (SPEC17 package 6, section 7.7; null = no scan):
`positions_m` (at least 3, increasing, on the barrel), `temperature_k` (one per position,
250-700 K), `expansion_coefficient_per_k` (null = the textbook 23.6e-6 /K, flagged) and
`provenance`. Take the scan at the exit, near the shapemeter, with a line-scan pyrometer or a
contact probe across the strip, or on the coil face; the low and variable emissivity of
aluminium makes pyrometer readings difficult (gap study section 7.4), so calibrate against a
contact probe. `width_model.friction_stripe_screen` (SPEC17 package 7, section 7.8; null = no
screen): `reference_half_peak_width_m` (null = 0.1 m) and `stripes` (may be empty), each
`position_m` on the barrel, `half_peak_width_m`, `friction_change_fraction` (relative change of
the pass friction, -0.9 to 5, not 0) and an optional `label`; a stripe can come from a roll
roughness or coating map, an oil-flow or oil-temperature map per zone.
`width_model.roll_ground_profile` (SPEC17 package 8, section 7.9; null = none): `positions_m`
(at least 5, increasing, on the barrel), `radius_deviation_m` (radius, one per position, within
+-1 mm), `detrend_order` (0-6 or null, default 4 since SPEC20; 2 before), `rolls_carrying` (1 or
2, default 1) and `provenance`; from a roll grinder's profile report of the work roll in the
mill (grinder gauges read diameter: halve the deviations). A profile that lies entirely outside
the strip is `NOT_ASSESSABLE` (its held end values would read as a flat roll). `kinematics.grinder_marks` entries
(SPEC20) give the roll and EITHER `marks_per_circumference` (counted around the roll) OR the
grinder's last-pass settings: `roll_rotation_hz` with `wheel_rotation_hz` (or
`vibration_frequency_hz`), from the grinder's program sheet; the guided app asks for them in
r/min in the group "A roll grinder report".
`measurement.shapemeter.temperature_compensated` (true / false / null) says
whether the shapemeter corrects for strip temperature.
`width_model.flatness_control` (SPEC19 package 4, section 7.12; null = none; needs
`measurement.shapemeter`): `valve_levels` (the steps a valve can take: two for on / off, 21 for
5 % steps), `initial_level`, `minimum_on_time_s`, `minimum_off_time_s`, `dead_band_i_units`,
optional `control_zone_nozzles`, `integral_gain`, `control_interval_s`, `low_order_removed`,
`target_i_units` (one value per shapemeter zone, positive = longer, loose) or, instead of it,
`target_edge_i_units` (above 0 to 200: how much looser the strip edges are than the middle; the
engine makes the zone values of it, a parabola with its mean removed, and reports them under
`target`; an analyst choice), `supplied_actuators` (influence vectors of bender or tilt, measured or from a
roll-stack model; not modelled here), `horizon_s`, `shapemeter_distance_m`,
`display_time_constant_s`, `include_local_sources`, `bending_from_roll_stack` (true / false,
default false; SPEC23 package 4, section 7.12: the bender as a computed actuator from
`width_model.roll_stack`; needs `width_model.roll_stack` and
`mill_limits.bending_force_range_n_per_chock`, the bending in use inside that range, and no
supplied actuator named `"bending"`) and `provenance`. The loop needs at least
max(2, p + 2) shapemeter zones over the strip (p = `low_order_removed`; 4 for the default 2) and
a supplied actuator with an effect on some zone; otherwise it is `NOT_ASSESSABLE` (a zone reads
its mean minus the strip mean; with fewer zones nothing is left to control). A control group
whose nozzles are all blocked has no authority: it is held at its starting level, the loop runs
with the others (`control_zones_without_authority`, flag `CONTROL_ZONE_WITHOUT_AUTHORITY`, "no
authority (blocked)" in the valve map); with no group of authority, or groups that act alike over
the measured zones, the loop is not assessed and the reason names them. The valve steps, dead band
and minimum times are in the flatness control system's parameter list or commissioning report;
the grouping of nozzles into zones in the coolant piping drawing.
`width_model.zone_step_test` (SPEC19 package 5, section 7.1; null = none; needs
`measurement.shapemeter`): describe the plant's own test: `nozzle_indices` (the zone switched),
`level`, `hold_s` (the test length), `fit_windows_s`, `time_step_s`, `shapemeter_distance_m`
(from the roll gap to the shapemeter; the line drawing) and `display_time_constant_s` (the
shapemeter display or controller input filter, from its parameter list) and `provenance`.
`width_model.local_coupling` (SPEC19 package 1, section 7.11; null = none):
`inlet_roll_temperature_weight` ([0, 1], default 0.5: the share of a roll surface temperature
difference that reaches the oil at the inlet; an assumption, no measurement exists),
`flow_stress_temperature_coefficient_per_k` ([0, 0.01] /K or null = the coefficient of
`hardening.rate_temperature` when that is given, else no flow-stress change; from tensile tests
of your alloy at 20 and 100 C), `strip_roll_temperature_coupling` ([0, 1.5] or null = computed
from the bite heat partition), `oil_flow_per_nozzle_m3_s` ((0, 0.1] m3/s or null = no supply
check; the oil flow per zone from the coolant system display divided by the nozzles of the
zone), `oil_capture_fraction` ((0, 1], default 1), `event_oil_supply` (`"held"`, the default:
the oil supply stays as before a valve change; `"follows_valves"`: it follows the valves at once;
used by the zone step test and the flatness loop, events always report both; with spray rows
an entered value is also the bound the events take, section 7.11) and `provenance`.
It changes no score.

## 6. Hypotheses and evidence rules

### 6.1 Scoring

Twenty hypotheses are evaluated for every case, v1 or v2: ten transverse and ten
lengthwise (phase 1 had twelve; its two lengthwise hypotheses, coolant/thermal band and
roll-surface band, were replaced by nine in phase 2; phase 3 added `foil_tension_lines`). Each hypothesis carries `mechanism`,
`model_prediction`, `evidence` items `{criterion, observed, expected, verdict, weight,
basis}`, tallies, `score`, `standing`, `confirming_test` and `levers`. `basis` is
`observation` (a plant observation), `model` (a model result), `input` (mill data) or
`model not assessable` (a model part that could not be computed, always `NEUTRAL`) or
`model not credible` (a model item resting on a case-pass bite whose extended-domain force
lies outside the range reported for battery-foil passes, section 3.3; always `NEUTRAL`). The
credibility gate leaves alone the three model items that do not use the bite: the
tension-trough status, the crown change against the Shohet-Townsend dead band and the
yield-point bending window. Observation and input items are never gated, and the leading
rule (a supporting plant observation) is unchanged.

Verdicts: `SUPPORTS`, `CONTRADICTS`, `NEUTRAL`, `NOT_OBSERVED`; weights strong / moderate /
weak. **Score = sum of supports (3/2/1) - sum of contradictions (6/2/1).** Standing:
`CONTRADICTED` if any strong contradiction; `NOT_ASSESSABLE` if nothing but
`NOT_OBSERVED`/`NEUTRAL`; `CONSISTENT_LEADING` for the non-contradicted hypotheses with the
highest score, provided that score is at least 3 **and the hypothesis has at least one
supporting plant observation** (a model result alone never makes a hypothesis lead);
`CONSISTENT` if score > 0; else `WEAKENED`. The orientation counts as a plant observation
here, so for a lengthwise case the leading rule alone is met by "longitudinal". Rank: non-contradicted first, then score
descending, then id. **The score is an ordinal tally, not a probability**: a score of 20
against 17 says one hypothesis collected more weighted agreement with the observations as
entered, not that it is more likely by any stated amount. The weights are engineering
judgement (section 14).

**Gate on case-wide supports (phase 3 rule change).** Some supports come from a quantity
that describes the whole pass, not a band: the exit gauge (basis `input`: tension lines at
or below 30 um, creasing below 50 um) and the operating-point tribology regime, exit
temperature and film ratio (basis `model`, heat-streak / friction-band hypothesis). Such a
`SUPPORTS` counts only when the same hypothesis also has a `SUPPORTS` from a plant
observation **other than the orientation**; otherwise it is reported as `NEUTRAL` with the
note "counted only with a band-specific supporting observation". Contradictions from these
quantities are kept. Reason (from the engine work): at foil gauge these quantities hold for
practically every pass, and without the gate the orientation plus the exit gauge alone made a
hypothesis lead (`_gate_gauge_support` in `physicroll/band_width.py`; pinned by
`test_orientation_and_gauge_alone_do_not_lead`).

`family_summary` states which family the recorded orientation points to and which family
the leading hypothesis belongs to. `recommended_next_measurements` collects the confirming
tests of the top three ranked hypotheses plus one line per key missing observation (for a
lengthwise case below 100 um exit gauge also the foil lines of section 3.8).

### 6.2 Lengthwise hypotheses

Common rule: orientation `longitudinal` supports moderately; any other recorded orientation
contradicts every lengthwise hypothesis strongly. Position match tolerance: one quarter of
the nozzle pitch (analyst choice). "S" = supports, "C" = contradicts, with the weight.

| hypothesis | mechanism | supports | contradicts | confirming test |
|---|---|---|---|---|
| `nozzle_thermal_stripe` | A blocked, partly blocked or mis-aimed nozzle leaves an under-cooled stripe; the work roll grows there and over-rolls the strip into a loose band (latent under tension, manifest once it buckles). | position on a modelled stripe or a weak nozzle, or (without a width model) inside a coverage band-risk interval widened by the tolerance (S str); continuity continuous or both (S mod); positions repeat across coils (S mod); positions stay after a work-roll change (S mod); gaps all multiples of the nozzle pitch (S mod); appearance loose_or_buckle (S mod); model band at an observed position (S mod, model); tension-release observation agrees with the model states (S mod); loose_or_buckle with a band manifest in the mill (S mod); worse at thinner gauge (S weak); both faces (S weak); tracks speed changes NEUTRAL (a thermal stripe follows heat input slowly) | no observed position on a predicted one (C weak); only intermittent (C weak); positions do not repeat (C mod); positions move after a work-roll change (C mod); stain or crease (C weak); tension-release observation disagrees with the model (C weak); changes after roll wiper cleaning (C weak) | spray footprint check and header inspection; band positions on three consecutive coils against nozzle positions; shapemeter zone map |
| `cooling_zone_switching_transient` | Zone cooling valves or an intermittently blocking nozzle switch a zone off and on; each switch grows a stripe for tens of seconds and it fades over about a minute: short-lived bands. | continuity intermittent or both (S str); changes with zone switching (S str); observed duration within 0.3-3 x the model visible time (S mod, model; without events, 0.3-3 x the 20-120 s literature range, S weak); position on an event nozzle or event stripe (S str); gaps multiples of the zone pitch (S weak); positions do not repeat (S weak); loose_or_buckle or tight (S weak); worse at thinner gauge (S weak); tension-release rules as above | only continuous (C mod); does not change with zone switching (C str); tension-release disagreement (C weak) | log valve states against shapemeter zones and band times; compare band duration with valve-off intervals |
| `roll_surface_band` | A wear band, pick-up streak or two-tone step at the edges of earlier narrower strip prints at a fixed width position until the rolls are changed; in foil also wiper debris, a wide coil after a narrow one and backup-roll lines printed through the work roll [V S25, S17]. | positions change (or band disappears) after a work-roll change (S str); follows previous strip edges or on a two-tone position (S str); repeat across coils (S mod); continuous (S mod); gloss_or_shade (S mod); one face (S mod); changes after roll wiper cleaning (S str); appeared after a narrower coil (S str); disappears after a backup-roll change (S mod) | positions stay after a work-roll change (C str; "does not disappear" C mod; both only C weak when the band disappeared after a backup-roll change, see below); intermittent (C mod); loose_or_buckle (C weak); changes with zone switching (C mod); does not change after wiper cleaning (C weak) | roll-surface inspection at the band positions; work-roll change test; compare with earlier narrower widths |
| `grinding_feed_marks` | Helical feed lines from the roll grinder; the lateral pitch is the traverse per roll revolution. | every gap within 10 % of 1-3 x the feed pitch (S str); regular spacing (CV < 0.15) below 60 mm (S weak; SPEC20: printed final-pass feeds are 9-25 mm on an aluminium cold-mill roll [RG5] and 24-53 mm on a foil roll [RG7, computed from the printed settings], so the ceiling sits just above the largest, an analyst choice [D]; the prediction's `feed_range_note` says so and that a wide, irregular spiral from table float does not follow the feed law and belongs with `roll_surface_band` [RG8 FT]); positions change after a work-roll change (S mod); gloss_or_shade (S mod); continuous (S weak) | gaps not matching (C mod); positions stay after a work-roll change (C str) | measure the spacing against the grinder traverse per revolution; roll inspection; roll change |
| `incoming_ridge_coil_buildup` | A local high spot in the incoming profile stacks up lap by lap in the coil, stretches the band beyond yield and leaves a tight-then-loose band, worse toward the outer laps. | positions do not repeat across coils (S mod); worse toward outer wraps (S str); position on a supplied ridge (S str); model ridge yields the strip (S mod, model); intermittent with 5-95 % of the coil length affected (S weak); worse at thinner gauge (S mod); visible only after release (S weak) | positions repeat (C mod); positions change after a work-roll change (C weak); not worse toward outer wraps (C mod); model ridge does not yield (C weak, model) | entry profile scan of the incoming coil and outside-profile scan of the wound coil |
| `tension_troughs_or_creases` | Lateral buckling of thin strip under tension in a free span (troughs), which a roll can iron into a crease. | spacing 0.5-2 x the computed trough wavelength of either span (S str when the spacing is established: a stated `band_spacing_m` or at least two regular gaps, CV <= 0.1; S weak for one gap or irregular gaps, with the text "cannot establish a spacing"); crease_or_flute (S str); changes with tension (S str); model troughs expected (S mod, model; needs `lateral_compressive_stress_pa`; rule extended in SPEC19: from a stress computed from `width_model.span_alignment` S weak, model, "(lateral stress computed from the entered roller alignment)"); intermittent or both (S weak); worse at thinner gauge (S mod); changes with ironing-roll pressure (S mod); exit gauge below 50 um, creasing possible [V S25] (S weak, input, gated) | spacing outside 0.25-4 x both wavelengths (C mod, only for an established spacing); stain (C mod); does not change with tension (C str); model below the trough threshold (C weak; supplied stress only: below from a computed stress is NEUTRAL, since the computed stress covers only misalignment and taper); positions change after a work-roll change (C weak); worse at lower tension (C weak: troughs need tension; a crease from a loose band is the exception, so it stays weak) | vary the span tension and watch the bands; check deflector / idler alignment and crown; measure the trough spacing |
| `profile_flatness_mismatch` | Relative crown change between entry and exit outside the Shohet-Townsend dead band: smooth edge waves or a centre buckle rather than narrow stripes. | crown change outside the dead band (S str, model); all positions within 15 % of the width of an edge or of the centre (S mod); band width > 150 mm (S weak); loose_or_buckle (S mod); visible only after release (S weak); worse at thinner gauge (S mod) | crown change inside the dead band (C mod, model); two or more interior positions (C mod); band width < 60 mm (C weak) | entry and exit profile measurements; shapemeter map; compare relative crowns |
| `heat_streak_or_film_variation` (title "Heat streak / friction or oil-film band (no roll bump)") | Local oil-film or friction variation across the width: milky heat streaks that wander in width and position (QCA-1), or, in foil where the oil film is comparable to the roughness, a cross-width difference in roughness or oil film that gives a flatness band without a geometric roll bump and tracks speed changes [V S11, S17; mechanism D]. | gloss_or_shade (S mod); no gauge variation (S weak); positions do not repeat (S mod); intermittent or both (S mod); worse at higher speed (S mod); tracks speed changes (S str); exit temperature above a supplied limit (S weak, model, gated; otherwise NEUTRAL: since SPEC17 the film-ratio label no longer counts, a film ratio below 1 being normal mixed-regime operation [BT-S3 EX, BT-S9 EX]; the film-collapse test of the gap study is not built, it needs BT-G3 / BT-G11); film ratio 0.3-3 at the operating point, from `tribology` or else the phase-1 lubrication screen (S weak, model, gated); exit air blow-off NEUTRAL | crease_or_flute (C mod); positions repeat (C weak); positions change after a work-roll change (C weak); does not track speed changes (C weak) | compare band appearance with oil temperature and speed (does the band appear, move or fade with a speed change?); check whether the bands wander between coils; measure the work-roll roughness across the barrel |
| `oil_carryover_drips_or_stain` | Coolant carried past the wipers, drips, or staining seen after annealing. | stain (S str); one face (S mod); intermittent (S weak); positions repeat (S weak) | loose_or_buckle or crease_or_flute (C mod); changes with tension (C weak) | anneal a sample and look for stain; inspect wipers and drip shields |
| `foil_tension_lines` | **Published description, not a model** (the mechanism text says so): longitudinal stripes at 5-20 mm pitch that appear below 15 um and worsen as gauge falls; drivers tension, roll roughness, roll parallelism, roll pressure and pass reduction [BF-S21, excerpt of a trade report of a producer talk; catalogue `TENSION_LINES`]; wider and more visible at low strip tension and vanishing above a threshold tension [V S27, S28]. The tool has no physical model of them (`model_prediction.model` says so); rule weights [D]. | spacing (`band_spacing_m`, else the mean observed gap) regular 5-20 mm (S str; a stated spacing counts as regular), 3-30 mm or irregular (S weak); exit gauge below 15 um (S mod, input, gated), 15-30 um (S weak, input, gated); worse at lower tension (S str); changes with tension (S mod, used only when `worse_at_lower_tension` is null); changes with ironing-roll pressure (S mod); changes with exit air blow-off (S mod); positions do not repeat across coils (S weak); gloss_or_shade or crease_or_flute (S weak); worse at thinner gauge (S weak) | spacing above 60 mm (C weak); exit gauge above 100 um (C mod, input); not worse at lower tension (C str); loose_or_buckle or stain (C weak) | raise the exit tension in steps and note the tension at which the lines vanish; vary the ironing-roll pressure per side and the exit air blow-off one at a time; check roll parallelism |

The tension-release rule used by the two coolant hypotheses compares the observation with
the model states of the bands at the observed positions (steady stripes for the nozzle
hypothesis, event peaks for the zone hypothesis): observation "only after release" true
supports moderately when a model band is latent in the mill and manifest after release, and
contradicts weakly when a model band is manifest in the mill; observation false supports
moderately when a model band is manifest in the mill and contradicts weakly when all model
bands are latent in the mill. When the shape chain is not assessable (no bite, section 3.4)
both this rule and "model band at an observed position" are `NEUTRAL` with basis
`model not assessable`.

**Roll-surface band and backup-roll print-through (phase 3).** Backup-roll lines are printed
through the work roll onto the strip, so they persist across a work-roll change. When
`disappears_after_backup_roll_change` is true, "positions do not change after a work-roll
change" (or "does not disappear after a work-roll change") counts only as a weak
contradiction, with the reason written into the item, instead of strong (or moderate); the
backup-roll observation itself supports moderately. Without it, the strong contradiction
stands, as in the foil demo.

Gated items ("gated" in the table) follow the gate of section 6.1. The levers listed with
`foil_tension_lines` are: raise front (exit) tension (risks ridging), adjust ironing-roll
pressure per side, reduce or redirect the exit air blow-off, check roll parallelism, raise
work-roll roughness.

**Stage-B check against the EAFA defect catalogue** [PK-S7, catalogue `FOIL_DEFECTS`]. The
rules of `roll_surface_band`, `nozzle_thermal_stripe`, `heat_streak_or_film_variation` and
`profile_flatness_mismatch` were compared with the EAFA descriptions using only the existing
observation keys; none was changed. Rolling stripes (gloss side only, constant along the
coil, local work-roll wear) are already covered by `roll_surface_band` (gloss_or_shade
appearance, one face, continuous). Heat stripes (grey, straight to snaking, from temperature
or flatness differences or an overheated roll) are covered by the nozzle and heat-streak rules
(gloss_or_shade appearance; positions that do not repeat for the heat streak). Gloss
difference and broken matt are matt-side defects of doubled rolling with no observation key
that separates them. Chatter marks belong to the transverse family. Grooves (sharp flatness
deviations from an unfavourable profile) would need an observation of band sharpness, which
the schema does not have; `profile_flatness_mismatch` stays a rule for smooth edge or centre
waves.

### 6.3 Transverse hypotheses

Notation: `f_obs = u/p` per pitch observation (plus `measured_vibration_hz` when given);
`law` = pitch-speed classification (needs two distinct speeds); `red` = pass reduction;
`u_op` = operating exit speed.

| # | id | rules (verdict, weight) |
|---|---|---|
| 1 | `third_octave_self_excited_chatter` | transverse S mod; longitudinal C str; diagonal/chevron C mod. law FIXED_FREQUENCY S str; SPEED_INDEPENDENT C str. `f_obs` within +-15 % of model dominant/onset frequency S str, else 90-300 Hz S mod, outside 60-400 Hz C str. gauge variation detected S str, not detected C mod. faces both S weak, one C mod. `u_op >= u_crit(beta)` S str; `u_crit(0) <= u_op < u_crit(beta)` S weak; `u_op < u_crit(0)` C mod. A support by this computed margin is NEUTRAL unless an observation other than the orientation supports chatter (L-DYN-15). onset speed within 0.6-1.6 x `u_crit(beta)` S mod, otherwise S weak. disappears after any roll change C mod. worse at thinner gauge S weak. **Phase 2:** when the model onset or dominant frequency lies above the span-wave limit `c/(2L)` the speed-margin item is NEUTRAL and the model-frequency match is skipped (flag `CHATTER_NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT`). **Scan range:** the critical speeds come from a search over 0.05-60 m/s, so "no crossing" (`STABLE_OVER_SCANNED_RANGE`) says nothing about an operating speed outside it; there the speed-margin item is decided by the operating-point stability with and without bite damping (unstable with beta S str; unstable only with beta = 0 S weak; stable in both C mod, the text saying it rests on the operating point; stability unavailable NEUTRAL), the result carries `chatter.operating_speed_outside_scanned_range`, the flag `OPERATING_SPEED_OUTSIDE_SCANNED_RANGE` and a note on such schedule rows, and the report's chatter section warns that the scan status does not mean stable at the operating speed. |
| 2 | `fifth_octave_roll_stack_resonance` | orientation as 1. `f_obs` within +-15 % of the antisymmetric upper mode S str, else 500-1200 Hz S mod, below 300 Hz C str. pitch 10-40 mm S mod. gauge variation not detected S mod, detected C weak. law FIXED_FREQUENCY S mod; SPEED_INDEPENDENT S mod if `pi*D_b*(1+f)/p` within 0.05 of an integer, else NEUTRAL. order-locked source within +-10 % of the antisymmetric upper mode at `u_op` S mod. disappears after backup-roll change S mod. faces both S weak. |
| 3 | `work_roll_borne_marks` | law SPEED_INDEPENDENT S str, FIXED_FREQUENCY C str. pitch = `pi*D_w*(1+f)/n` within 3 % for ONE n (1..8 or a grinder-mark count, supplied or computed) that fits every pitch best (smallest worst mismatch; a grinder count preferred on a tie), S str, no match C mod; SPEC20: a grinder count may be computed as `f/n_roll` from the grinder's last-pass wheel (or vibration) and roll speeds [RG25 AB, RG26 AB, RG24 VP] and is not rounded (grinder chatter is a spiral on the roll); with grinder data entered the test is decisive as before; without it, on the work roll, a pitch that fits no n in 1..8 but implies 12-240 marks per circumference for every pitch (the typical range of printed grinder settings, [computed]) gives NEUTRAL, not C, with the flag `GRINDER_CHATTER_NOT_EXCLUDED_NO_GRINDER_DATA`; the range bounds what cannot be excluded and is never used as a default grinder; `grinder_pitch_check` in the prediction lists the implied count per pitch and says that entering the wheel and roll speeds turns it into a test; orientation: wheel-spindle vibration leaves a spiral on the roll, work-rest, tailstock or headstock an axial one [RG24 VP], so a slightly oblique transverse mark is compatible with a grinder source; the same n in the prediction and the strip map. work-roll change: disappears S str, persists C str. faces one S mod, both C weak. longitudinal C str. |
| 4 | `backup_roll_borne_marks` | as 3 with `D_b`; backup-roll change disappears S str, persists C str; disappears after work-roll change C str. |
| 5 | `order_locked_drive_or_bearing_excitation` | law SPEED_INDEPENDENT S str, FIXED_FREQUENCY C str. best gear / bearing / spindle source within 5 % S str (named). The spindle / coupling candidate `work_roll_2x` is scored whether or not gear or bearing geometry is supplied: with no gear and no bearing supplied, a spindle match S str (the text says only the spindle was checked) and no match NOT_OBSERVED; with geometry supplied but no match C weak. No pitch and no vibration frequency observed: NOT_OBSERVED. persists after both roll changes S weak. faces both S weak. longitudinal C str. |
| 6 | `torsional_or_low_frequency_drive_vibration` | `f_obs` 5-30 Hz S str, above 60 Hz C str. **Phase 2:** with a `drive` section, within +-15 % of ONE computed torsional mode (the best single fit to every observed frequency) S str, above max(60 Hz, 1.5 x highest mode) C str. pitch 0.1-3 m S weak. law FIXED_FREQUENCY S mod, SPEED_INDEPENDENT C mod. Without computed modes, where ONE turn of a work or backup roll explains every pitch, the 5-30 Hz band and the generic pitch are NEUTRAL (L-DYN-16). longitudinal C str. **Phase 3:** when it leads and torsional modes are computed, the strip map draws the pitch `u_op / f` with `f` the computed mode that best matches the observed frequencies (else the lowest mode) [D]. |
| 7 | `coil_or_mandrel_locked_marks` | One coil for all pitches (review fix): the coil with the smallest worst-case mismatch over the observed pitches is chosen first (`matched_coil`, `matched_coil_worst_relative_mismatch`, also drawn in the strip map), then every pitch is judged against it: within 10 % of `pi*D_exit_coil` or `pi*D_entry_coil*h0/h1` S str; coil diameters not supplied NOT_OBSERVED; supplied but no match C weak (gap filled, 6.4). When different pitches would have matched different coils, the text says the same coil is applied to every pitch. The entry-coil pitch uses the case pass's h0/h1: the pitch observations are assumed to be taken on the case pass's exit strip. first seen incoming S weak. law FIXED_FREQUENCY C mod. |
| 8 | `yield_point_bending_marks` | not susceptible C str, susceptible S mod, unknown NOT_OBSERVED. An entered yield-point strain above zero S mod for any alloy and temper; H21 to H28 and H41 to H48 NEUTRAL for any alloy. The temper is the delivered one: for O, H2x and H4x with marks first seen at bite exit and `red > 0.02` the item is NEUTRAL (NOT_APPLICABLE_IN_THIS_PASS). O temper outside 5xxx with Mg below 2 %, by grain size: below 3 µm S weak, 3 to below 15 µm C weak, from 15 µm on C str (C weak with 0.5 % Mg or more, or 3004 / 3104), not entered C weak (L-MAT-12). diagonal/irregular S mod, chevron/longitudinal C mod. a regular law C mod. first seen incoming or after bending/levelling S str; at bite exit with `red > 0.02` C str. a deflector/coil in the yield-point window S mod, none C weak. worse at thinner gauge C mod (`t/D` falls with gauge). |
| 9 | `herringbone_lubricant_film_breakdown` | chevron S str, diagonal S weak, longitudinal C str. `red >= 0.40` S mod, `red < 0.25` C mod, for an Al-Mg alloy with 2 % Mg or more; neutral (not compared) for any other (L-FRIC-11). pitch 0.5-2 x contact length S str, > 5 x C mod. gauge variation not detected S weak. film ratio < 1 S weak. |
| 10 | `skidding_loss_of_forward_slip` | forward slip <= 0 S str, < 0.005 S mod, >= 0.02 C mod (NEUTRAL where the slip is not reliable, L-BITE-19). film ratio > 3 S weak. irregular S weak, longitudinal C str. a regular law C weak. |

Each transverse hypothesis has a confirming test from mill practice (stone the strip and
measure pitch at two speeds; chock accelerometer speed-ramp order map; roll-change test;
backup-roll barrel inspection; tensile test for a yield plateau; ...).

### 6.4 Interpretations where the written rules were open, and two changed rules

- **Several observations, one evidence item.** A frequency band, pitch band or pitch-match
  criterion is evaluated for each observation and reported as one item with the **least
  favourable** verdict: one source has to explain every observation, and repeated
  observations are not independent evidence. In the bearing demo the same 24.9 mm pitch at
  6.0 and 7.83 m/s gives 241 Hz and 314 Hz; the 241 Hz observation (below 300 Hz)
  contradicts the fifth-octave hypothesis strongly.
- **One source for all observations (review fix).** Where the candidates are separate
  physical sources, one source is chosen first, the one with the smallest worst mismatch over
  every observation, and every observation is judged against it: the coil (entry or exit),
  the roll mark count n (work and backup roll; a supplied grinder-mark count preferred on a
  tie, named in the evidence text, used in the prediction and the strip map), the backup-roll
  count in the fifth-octave pitch-law item, the torsional mode, and the gear / bearing /
  spindle order (already so). Before, two pitches matching n = 2 and n = 3 both supported the
  work-roll hypothesis strongly. Per-observation matching is kept where it is physically
  right: a frequency or pitch band every observation must fall in (chatter 90-300 Hz,
  fifth-octave 500-1200 Hz, pitch 10-40 mm or 0.1-3 m), one fixed model frequency (the
  fifth-octave mode; the chatter dominant and onset frequencies, which are one mode at two
  speeds), one contact length (herringbone), the grinding feed pitch (one pitch; each gap may
  be a different multiple of it), the signatures' per-observation catalogue listing (a
  listing, not evidence) and band positions, each matched to its own nozzle or stripe.
- **A forward slip that is not reliable (issue 100, register L-BITE-19).** When the operating
  bite carries `FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL` (a foil model with a
  slip above 0.15), the roll-mark and the gear / bearing / spindle rules have no one expected
  pitch: they accept a pitch anywhere from `pi*D/n` to `pi*D*(1+f)/n`, widened by the rule's
  tolerance (3 %, 5 %) at both ends: S **weak** (`SLIP_RANGE_WEIGHT`). The pitch at the model's
  slip has that weight too (council review of 2026-12-29; before, it was S str and could put a
  backup roll at three marks per turn above a work roll at one).
  Outside it the pitch contradicts as before. One function decides for every source whose pitch
  carries the slip, `band_signatures.spacing_fit` (`SLIP_CARRYING_GROUPS`: work roll, backup
  roll, gear mesh, bearing, grinder marks; not deflector, ironing and entry-side rolls or
  coils). One mark count still has to explain every pitch, and the least favourable pitch
  decides; of several counts that fit in the range the smallest is taken, which needs the least
  slip. A measured
  vibration frequency is judged as the pitch it leaves at the operating speed. The
  fifth-octave item "backup roll already marked" takes a range match (S weak instead of S mod)
  only where the range is shorter than the step between two counts. The evidence item gains
  `slip_range` (both pitches, the slip, how each observation lies), `per_roll` rows gain `fit`,
  and `signatures.observations` lists `slip_range_matches`. A supplied bite and every bite
  without the flag give the results of before, byte for byte. At a slip of 0.5 or more the
  range still runs from zero slip to the model's slip.
  The strip map block keeps its one `predicted_pitch_m` (with the model's slip); where the cause
  it draws fits only within the slip range, page and report draw ranges instead
  (`band_signatures.strip_map_range`: mark k from `k*pi*D/n` to `k*pi*D*(1+f)/n`, up to the
  first overlap), a view of the result that changes no number in it.
- **Equal scores: fewer marks per turn first (issue 100, register L-BITE-19).** The order of the
  hypotheses is: not contradicted first, the higher score first, then by id. Where the work-roll
  and the backup-roll marks have an equal score and the spacing item of both supports, the one
  with the smaller `mark_count_used` takes the first of the places the two hold
  (`band_diagnosis._fewer_marks_first`); a hypothesis without a count keeps its place, and equal
  counts keep the order by id. Order and `rank` only: no score, standing or weight changes. What
  reads the order follows it (the leading list, the strip map, the next measurements). The
  hypothesis placed first carries `order_tie_break` (its count, the other hypothesis and its
  count); page and report turn it into one sentence. Reason: published backup-roll marks are one
  damaged place (one per turn) or a chatter or grinding pattern (12 to 240 per turn, printing at
  10 to 40 mm); a few evenly spaced marks per turn is neither, one per work-roll turn is the
  standard fault. It is this tool's own choice and does not rule the backup roll out.
- **Band-risk stripes of the v1 coolant screen.** Only `BLOCKED_NOZZLE` stripes and interior
  `UNCOVERED` zones count; the regular overlap alternation of a healthy header does not.
  Without a `width_model`, the lengthwise nozzle hypothesis uses these stripes **as
  intervals**: an observed position matches when it lies inside a stripe widened by the
  position tolerance, by the same `band_signatures.match_band_positions` that gives
  `screens.band_position_match`, so the two cannot disagree (review fix; before, only the
  stripe centres were compared and a band inside a wide uncovered zone but away from its
  centre was contradicted). The evidence text and `model_prediction.model_intervals_m` then
  show the intervals. Point sources (modelled stripe peaks, blocked or low-level nozzle
  axes) are still matched by centre within the tolerance.
- **Two gaps filled by mirroring an existing rule** (CONTRADICTS weak): coil diameters
  supplied but the pitch matches neither coil; predicted lengthwise positions exist but no
  observed position is on one.
- **Bite derivation failure.** Chatter-dependent criteria become `NEUTRAL` with expected
  text `NOT_ASSESSABLE: <reason>`; forward slip is then taken as 0 in the kinematics (flag
  `FORWARD_SLIP_UNKNOWN_ZERO_USED_IN_KINEMATICS`). A bite whose forward slip is 0.5 or more
  (the experimental mattress model reports such values, as a constant-friction model with a
  no-slip zone does, section 3.3; a supplied bite may too) keeps two values: zero is used only in the roll-borne pitch
  kinematics (source catalogue, roll-mark and order-locked pitches, the work- and backup-roll
  hypotheses; `band_signatures` accepts |slip| < 0.5), flag
  `FORWARD_SLIP_OUTSIDE_KINEMATICS_DOMAIN_ZERO_USED_IN_KINEMATICS` and a limitation sentence;
  the forward-slip screen is `NOT_ASSESSABLE` with the reason (never skidding), the skidding
  hypothesis's slip item is `NEUTRAL`, and every other result (bite, film inlet roll speed,
  gauge-control roll frequencies, schedule rows, the roll speed and power of the mill-limit
  check (section 3.13), survey, report) uses the actual slip.
  The friction-speed curve accepts a slip of at most 0.4 and otherwise reads `FAILED` with
  the reason.
- **Rule changed against the written specification:** `CONSISTENT_LEADING` requires at
  least one `SUPPORTS` item with basis `observation`. As written, the chatter speed-margin
  criterion (a model result worth 3 points) made third-octave chatter lead in the template
  case with every observation `null`. Scores are unchanged by the rule.
- **Second rule change (phase 3):** the gate on case-wide supports (section 6.1). It changes
  scores: a gated item contributes nothing. In the foil demo it holds the tension-line gauge
  support at `NEUTRAL`; in the sheet lengthwise demo the trough gauge item is `NEUTRAL`
  anyway (210 um is not below 50 um).
- **Rule changed in SPEC17: the film-ratio label no longer supports the heat-streak
  hypothesis** (BT-G8, X21). A film ratio below 1 was labelled `BOUNDARY` and counted as weak
  support; in the sources it is the condition for a good roll imprint inside the mixed regime
  and 0.01-0.5 is the common industrial window [BT-S3 EX, BT-S9 EX]. The item now supports
  (weak, model, gated) only when the exit temperature exceeds a supplied limit, else it is
  `NEUTRAL`; the criterion string is unchanged. Score changes: battery-foil demo
  `heat_streak_or_film_variation` 4 -> 3 (rank 4 -> 5, `tension_troughs_or_creases` moves up),
  lengthwise demo 4 -> 3 (rank 4 -> 5, `profile_flatness_mismatch` moves up); leaders, every
  other score and every standing are unchanged. The herringbone rule keeps its film-ratio
  item "oil film ÷ roughness below 1" (weak support) with the wording "substantial asperity contact" (section
  14).
- **A hypothesis that cannot be evaluated does not stop the diagnosis.** A domain error
  (`ValueError`) raised while one hypothesis is evaluated makes that hypothesis
  `NOT_ASSESSABLE` with score 0 and one `NEUTRAL` item carrying the reason; the result lists
  it in `hypothesis_evaluation_failures` with the flag `HYPOTHESIS_EVALUATION_FAILED` and a
  limitation sentence, and every other hypothesis and section is returned. The next
  measurements and the strip map fail the same way (flags `NEXT_MEASUREMENTS_FAILED`,
  `STRIP_MAP_FAILED`). Other errors are not caught.
- **Missing model parts never contradict.** With no bite or no roll thermal solution the
  model-band items are `NEUTRAL` (`model not assessable`), the duration rule of the zone
  hypothesis likewise, and a coil-ridge result from the proportional estimate supports only
  weakly (pinned by `test_missing_model_parts_never_contradict`).

## 7. Lengthwise physics

The lengthwise result (`result['width']`) is built in this order: steady roll temperature
and radius with the actual and with a healthy spray header (7.1); the difference between
the two gives the stripes; each stripe goes through the strip-shape chain to thickness,
elongation, flatness and buckling (7.2); the same stripe shape is carried through every
pass of the schedule (7.3); switching events are simulated in time (7.4); with an angular
layout the roll surface within one revolution is added on top (7.10). Integration code:
`physicroll/band_width.py`; equations: `physicroll/roll_thermal.py`,
`physicroll/strip_shape.py`.

### 7.1 Roll thermal model (`roll_thermal.py`)

*Calibrating the spray coefficient* (SPEC18 package 11, gap row A5): see the end of this
section.

Circumferentially averaged, axisymmetric conduction in a solid work roll of radius `R` and
barrel length `B`; `z` along the barrel, `r` radial [V: Yamaguchi et al. 2016; Li et al.
2024]:

```
rho*c*dT/dt = k_r*(1/r)*d/dr(r*dT/dr) + k_z*d2T/dz2                      [V]
r = R:   -k_r*dT/dr = h(z,t)*(T - T_coolant) - q(z,t)                    [V]
r = 0:   symmetry;   z = 0, B: adiabatic unless an end loss is entered (below)   [V]
q = roll_heat_fraction_per_roll * bite_heat_per_width / (2*pi*R)         [D] (under the strip only)
h = background_htc + spray_mean_htc * weight(z,t)                        [D]
```

Spray header: nozzle `i` at `z_i` with flow level `s_i` in [0, 1] adds `s_i*pitch/W_eff`
to `weight` inside its footprint, `W_eff = 2*standoff*tan(angle/2)*cos(offset)` [D] geometric;
neither paper prints it [SN1 FT; SN3 FT]; catalogue widths are 6-14 % larger [SN5 VP; computed].
The footprint is a top hat by default, so a healthy header averages to 1 away from the barrel
ends. Three opt-in header keys (SPEC22; defaults reproduce the earlier numbers bit for bit):
`footprint_profile: "parabolic"` uses the density `1.5*(1 - (2x/W)^2)` on `[-W/2, W/2]` (same
total as the top hat; cell averages by the exact integral): "parabolic" is the makers' word
[SN2 FT; SN5 VP], the function is a STAND-IN, no measured profile is published (flag
`FOOTPRINT_PROFILE_STAND_IN`); `footprint_width_m` is the pattern width along the barrel as
built (the catalogue width at the standoff) in place of the geometric one; `htc_flow_exponent`
`n` (0.5 to 1.0) makes a nozzle at level `s` cool as `s^n` (flag `SPRAY_FLOW_EXPONENT_APPLIED`;
published exponents are 0.5 to 1.0, for water and one kerosene CFD [computed from SN4, SN16,
SN14]). The exponent is about cooling only: the oil that LANDS (the local oil supply of
section 7.11, `local_state.supplied_film_m`, and the supply the zone step test, the flatness loop
and the events take when it follows the valves) is linear in the flow level whatever `n`
(`SprayHeader.flow_profile`, the same footprint geometry as the cooling profile
`SprayHeader.weight_profile`; equal for `n = 1`). Readers of the header profile: cooling
(`weight_profile`) in the bulk model, the surface layer (`spray_weight` of `width.thermal_steady`)
and the event heat transfer; liquid volume (`flow_profile`) in the local oil supply and its
transient helper. Every reader of the header takes the width from one property
(`SprayHeader.effective_footprint_width_m`): the bulk model, the surface layer, the controlled
run and its influence matrix, the spray coverage check, the spray layout, the nozzle map and
the app's drawing. `width.thermal_steady` and the spray layout report `footprint_profile`,
`footprint_width_source`, `footprint_width_over_pitch` and `htc_flow_exponent`; a footprint
wider than 1.5 nozzle pitches sets `FOOTPRINT_WIDER_THAN_VENDOR_PRACTICE` ("fans overlap more
than makers recommend (1.1 to 1.5 nozzle pitches [SN2; SN7; SN13]); a blocked nozzle is
smoothed more than on such a header"): the four older demos' headers have 3.2 and carry it. With
`n = 1` and a nozzle level strictly between 0 and 1 the section notes that the stripe of that
partly blocked nozzle would be 7 to 45 % smaller with the published exponents [computed]. The
offset angle may reach 70 degrees (catalogue nozzles [SN5 VP]). Default layout: `n = floor(B/pitch)` nozzles centred on the barrel, index 0
nearest the header start. A blocked nozzle is level 0, a partly blocked one a level between
0 and 1 (`nozzle_levels`), and a switching event sets the listed nozzles to `level` for
`duration_s`.

Thermal radius growth per axial station:

```
dR(z,t) = factor*(2*alpha/R) * integral_0^R (T - T_ref) r dr                       [V/D]
factor = 1 ('axially_free', default) or (1 + nu) ('plane_strain')                 [V/D]
```

The sources disagree on the expansion factor: Yamaguchi et al. (2016) use 1 [V], Li et al.
(2024) write `2(1+nu)` for an infinitely long cylinder [V]; in this formula `(1+nu)` is the
plane-strain (`eps_z = 0`) result and 1 the axially free result [D]. The choice changes
every radius and every flatness number by the factor 1.3 (`nu = 0.3`). Each axial station
uses its own radial integral (axial mechanical coupling ignored, flagged). Thermal crown =
growth at strip centre minus the mean growth at the two strip edges.

**Why stripes are found by differencing.** A smooth crown with a sharp roll-off at the strip
edges (bite heat stops there) leaves residual waves of a few micrometres under a polynomial
de-trend even for a healthy header. The engine therefore solves the same pass twice, with
the actual header and with a healthy one (all levels 1), and thresholds the difference
directly at 0.1 um (`STRIPE_THRESHOLD_M`, analyst choice). The difference has a zero
background, so subtracting its mean would itself create a spurious cold stripe; it is not
de-trended.

**Nozzle-pattern ripple.** With idealised top-hat footprints, a healthy header gives a
heat-transfer coefficient that varies at the nozzle pitch whenever the overlap is not a
whole number of pitches. The ripple is of unknown size: with a parabolic profile a healthy
header still ripples by about -12 % / +7 % at 1.43 pitches and about +/-5 % at 3.2 [computed];
the top-hat value is not representative. It is reported separately (healthy growth minus its moving
average over one nozzle pitch) and fed through the shape chain so that its size can be
judged, but it is never counted as a band. In the lengthwise demo it is 0.242 um peak to
peak in radius, 6.48 I-units with the exit-tension feedback (58.8 compliance only, 70.6
rigid bound), 35 latent bands above the 2 I-unit reporting threshold, flat after tension
release (`width.shape.nozzle_pattern_ripple`).

**Realistic-header demo (SPEC22).** `scenarios/band_diagnosis_realistic_header.json` is the
battery-foil demo with one change, the spray header: pitch 0.052 m, spray angle 30 degrees and
offset 15 degrees (catalogue values [SN5 VP]), standoff 0.1306 m so that the geometric footprint
is 1.300 nozzle pitches (vendor practice 1.1 to 1.5), the parabolic stand-in profile, exponent
1.0, the same partly blocked nozzle 11 (level 0.45) and the same valve event (the flatness loop,
step test and friction screen are left out and the heat-share table uses its default; the
observations are the battery-foil demo's, generated for its header). The header is synthetic:
chosen to match vendor overlap practice, not a mill specification. Blocked-nozzle results of
the two artifacts (`artifacts/band_diagnosis/*.result.json`; cooling deficit = (background +
spray mean - `htc_w_m2k`) / spray mean around nozzle 11):

| quantity (nozzle 11, level 0.45) | battery-foil demo (top hat, 3.21 pitches) | realistic-header demo (parabolic, 1.30 pitches) |
|---|---|---|
| cooling deficit peak, of the spray mean | 0.236 | 0.599 |
| cooling deficit half-width | 135 mm | 45 mm |
| steady stripe height (radius) | 2.96 um | 6.83 um |
| stripe half-peak width | 180 mm | 90 mm |
| band, linear feedback | 25.1 I-units | 63.4 I-units |
| band, with feedback (after the band-wise saturation) | 25.1 I-units | 772 I-units |
| 52 mm shapemeter zone reading / band peak | 0.976 | 0.985 |
| state in the mill; after release | latent; visible after release | buckled in the mill; visible after release |

The wide-overlap headers of the older demos smooth a blocked nozzle: on the realistic header
the same partly blocked nozzle gives a deficit 2.5 times deeper and a third as wide, a stripe
2.3 times higher and half as wide, and a band that buckles in the mill. The zone reading of
this band stays near its peak (98.5 %) because the band is still wider than one 52 mm zone; a
narrower source would read less (the dilution table of section 7.6).

Numerics: conservative finite volumes (uniform axial cells, geometric radial cells refined
toward the surface), Peaceman-Rachford ADI with a backward-Euler start-up after each
discontinuity, internal step capped at `dz^2/a_z`; steady state by the same ADI operator
used as an iterative solver. Energy is conserved exactly by the scheme; the demo steady
solution has a relative energy residual of 9.4e-10 and the event simulation 5.7e-13.

**Barrel ends and surface heaters (SPEC23 package 8, gap rows A7 and G7; opt-in).** By default
the barrel ends are insulated (`BARREL_ENDS_ADIABATIC`). `width_model.roll_ends` (and the
argument `ends=RollEnds(...)` of `steady_state`, `simulate` and `ControlledRun`) adds two things;
without it, and with both end coefficients zero and no heater, the code path and every number are
the adiabatic ones, bit for bit (a test compares the floats of both demo headers with the
committed artifacts):

- an end loss: the end face of the first and last axial cell column exchanges
  `h_end*(T_s - T_end)` per unit area through the series conductance of the half cell,
  `1/(1/h_end + dz/(2*k_z))` (the rule the module already uses on the mantle) [D];
  `end_htc_w_m2k` is one number or `[z = 0, z = L]` (0 = insulated); `end_temperature_k` null is
  the coolant temperature. An end warmer than the roll heats it (the heat into the roll is
  positive, `end_heat_into_roll_near_w`/`_far_w`). Neck and chock conduction paths are not
  modelled (`BARREL_END_LOSS_ENTERED`);
- surface heaters (hot-edge inductors): up to 4 zones `{"start_m", "end_m", "power_w"}` in the
  barrel coordinate `z` (from the near end `z = 0`, the side `x < 0` of the roll stack), inside
  the barrel and not overlapping; `power_w` is the power entering ONE work roll's surface over
  the zone, circumferential mean, uniform over the zone, so the flux is
  `power_w/(2*pi*R*(end_m - start_m))`, cell-averaged at the zone ends [D]. No inductor
  efficiency is modelled: the power is entered at the roll (`ROLL_SURFACE_HEATERS_ENTERED`).
  The published hot-edge systems give no power, temperature rise or distance from the edge
  (research 1.4, "not found"; edge inductors "90 % efficiency", "<10 % of the energy used by hot
  edge sprays" are vendor statements [P3-PRI VP]).

The energy ledger includes both: `heat_in` is the surface heat (bite and heaters), `heat_out`
the mantle loss minus the heat into the roll through the end faces; a transient run closes to
round-off (7e-14 relative in the tests), a steady run to its stop rule (below 3e-8).

**A header of several rows (SPEC23 package 9, register L-HEAT-16; opt-in).** By default the
header is one row of identical nozzles per work roll. `width_model.spray_rows` (and the argument
`rows=[(SprayHeader, flow_share, coolant_temperature_k or None), ...]` of `steady_state`,
`simulate` and `ControlledRun`) enters 1 to 4 rows per work roll. The mantle coefficient is the
sum over rows [derived in SPEC23]

```
h(z) = h_bg + h_spray * sum_r share_r * weight_r(z)
coolant term: h_bg*(T - T_c) + sum_r h_spray*share_r*weight_r(z)*(T - T_r)   (a heat flux)
```

with each row's weight its own `weight_profile` at its own levels (`level**n`, so a healthy row
averages to 1 and a healthy header to 1) and its liquid its own `flow_profile` (linear in its
level; the oil supply of section 7.11 reads `sum_r share_r*flow_r(z)`). `h_spray` and `h_bg` are
the header totals; a row's own coefficients are not read. A row with its own coolant temperature
exchanges heat with it: a row hotter than the roll heats it (the row's `heat_out_w` is then
negative; `ROW_COOLANT_TEMPERATURES_ENTERED`). Frames: per work roll; flow share of the header
total; nozzle levels and flat indices over the rows in order; coolant temperatures in K;
circumferential mean, so which side of the roll a row sprays from and the arc it wets are not
resolved. Without the key the code path is the single-row one; one row of share 1 with the
header's geometry and no own coolant temperature (the roles a single-row header implies:
selective, switched, does not stay on) reproduces `weight_profile`, `flow_profile`, the steady
state, the transient, the controlled run and, through the engine, every float of the thermal,
event and local-coupling sections of the single-row header (`tests/test_spray_rows.py`). Two
identical rows of share 0.5, or a basic row split into two identical halves, give the same
growth to 1e-12. Under a closed selective zone a basic row of share `b` that stays on leaves the
weight `b` instead of 0 (exactly, with a footprint as wide as the pitch): the cooling deficit is
`1 - b` of the single-row deficit, 0.80 / 0.75 / 0.70 for `b` = 0.2 / 0.25 / 0.3, the published
20-30 % basic share [P3-WEN EX] (the planner's `p3a/rows.py` gives the same three numbers). On the
short-roll test fixture (0.6 m barrel, eight nozzles at 75 mm, wide fans) a zone of two nozzles
closed for 20 s peaks at 2.79 um of radius on the single-row header and 1.75 um with a basic
row of share 0.25 that stays on. `width.thermal_steady.rows` (not supplied without the key) gives
per row the role, share, settings, coolant temperature, mean weight over the strip (actual and
healthy levels) and the heat the row removes, beside the header's choice of the oil-supply bound
(section 7.11). Rows as published (research 1.5):

| row role | zone-controlled? | typical share | stays on when a zone closes |
|---|---|---|---|
| basic / lubrication, aimed toward the bite | set to the strip width, not to flatness | 20-30 % of the header flow [P3-WEN EX]; lubrication alone under 10 l/min [P3-EP237 EX] | yes [P3-LEC VP; P3-WEN EX; P3-EP237 EX] |
| selective, one or more rows per zone | yes, at the shapemeter pitch | 70-80 % | no |
| level rows 1 : 2 : 4 | yes, in steps | 5 / 10 / 20 l/min [P3-HOB EX] | the lowest level may be the floor: not stated |
| edge rows at 26 mm | yes | not found | not found |
| hot-edge rows | yes, outside the strip edge | not found | not found |

Not modelled: interaction between rows or banks (published: higher levels can cool less), valve
dynamics, pulse timing and minimum on and off times (none found in an open source), the side and
arc of a row. The surface cycle of section 7.10 takes one coolant temperature for every spray
arc, so with rows that carry their own coolant temperature it is not assessable.

*Fall-off beyond the strip edge* [derived in SPEC23 package 8]. Heat enters the roll only under
the strip; beyond the edge the growth falls off along the barrel. In a steady field away from
heat input the separable mode `T ~ J0(beta*r/R)*exp(-x/l)` satisfies the conduction equation
with the mantle condition `-k_r*dT/dr = h*T` when

```
beta*J1(beta) = Bi*J0(beta),   Bi = h*R/k_r,   l = (R/beta)*sqrt(k_z/k_r)        [derived in SPEC23]
Bi -> 0:  beta^2 -> 2*Bi,  l -> sqrt(k*R/(2*h))  (the fin length of the research, the lumped limit)
Bi -> inf: beta -> 2.404826 (first zero of J0),  l -> R/2.4048
```

`beta` is the smallest positive root in `(0, 2.404826)` (bracket verified, bisection to 1e-12,
residual checked; `J0`, `J1` by their power series). For `R` 0.135 m and `k` 40 W/mK
(`tests/test_roll_ends.py`):

| mantle coefficient W/m2K | Biot | beta | decay length (closed form) | fin length (small Biot) | strong-cooling limit |
|---|---|---|---|---|---|
| 50 | 0.169 | 0.56891 | 237.3 mm | 232.4 mm | 56.1 mm |
| 500 | 1.69 | 1.51569 | 89.1 mm | 73.5 mm | 56.1 mm |
| 3400 | 11.5 | 2.20655 | 61.2 mm | 28.2 mm | 56.1 mm |

So whether the roll beyond the strip is sprayed decides whether the camber falls off over about
60 mm or over about 240 mm. The research's 232 mm is the small-Biot limit and its 56 mm the
strong-cooling limit; at the demo's Biot the length is about 61 mm. The steady solver agrees: on
a 2 m barrel with a 0.6 m strip and 5 mm cells two points 50 and 250 mm beyond the edge give
88.8 and 60.5 mm (within 1.2 %); the result's own fit (below) is 0.3 % short at 500 and 3.4 %
short at 3400 W/m2K, because at Biot 11.5 the second radial mode is still present at half a
decay length. `width.thermal_steady.edge_falloff` reports per strip edge (`near`: toward
`z = 0`, `far`: toward `z = L`) the overhang, the mean mantle coefficient over it (weighted by
cell length), the Biot number, `beta`, the closed-form decay length and a fitted one (least
squares of the logarithm of the radius growth between 0.5 and 2.5 decay lengths beyond the edge,
weighted by the cell length inside that window; it reads the solver's field, end loss and
heaters included). Statuses: `NO_OVERHANG`, `NO_MANTLE_COOLING_ON_OVERHANG` (no decay length);
fit `OVERHANG_SHORTER_THAN_FIT_WINDOW` (the barrel ends first; the battery-foil and mill-data
demos: 150 mm of roll beyond the edge against 2.5 x 62.5 mm), `FITTED_HEAT_INPUT_IN_WINDOW` (a
heater in the window: the fit is not the closed form's). On the battery-foil demo the mean
coefficient beyond the edge is 2704 W/m2K, Biot 9.13, decay length 62.5 mm.

**Growth rate after a spray change, and the correction it forced.** Radius growth follows
the radial heat integral. Differentiating the growth formula and using the heat balance of
the cross-section, the stripe starts to grow at

```
dR/dt = 2*alpha*factor*dq/(rho*c),   dq = (h_before - h_after)*(T_surface - T_coolant)   [D]
```

whatever the radial temperature distribution. A radially resolved roll therefore does
**not** grow a stripe faster than a radially lumped one; it only changes the surface
temperature faster. An earlier statement in this project (a commit message) said a lumped
roll gets the response time wrong by an order of magnitude; that is true for surface
temperature but not for radius, and was corrected. The roll-thermal test checks it: the
initial growth in the resolved and the lumped model both follow this law (the resolved one
starts slightly slower because its skin heats within seconds), the resolved surface
temperature reacts more than five times faster, and after re-cooling the resolved stripe
decays faster (half-decay about 79 s against about 113 s lumped in the reference case),
still in minutes.

**Open discrepancy, revisited.** Dohmae & Okamura (2012) identified on a plant a first-order
flatness response to one cooling zone with a time constant of about 20 s. This model fades
stripes over about a minute (section 7.4: half-decay 57 s and 84 s after the two lengthwise
demo events) and builds a steady stripe over minutes (battery demo: 116 s to 50 %,
551 s to 90 %, `width.thermal_sensitivity.steady_build_up`); a short event rises faster (half its
peak in 9.25 s in the battery demo). The literature's computed time scales are about 23 s for the
axial decay of a 52 mm stripe and 4-7 min radially for a 260 mm roll [PT-T18, PT-T25,
computed]: the plant's 20 s is of the order of the axial (local) scale, the model's steady
build-up of the radial one. Plant time constants themselves were not found (abstract only,
[PT-T26]). Partly open (the per-revolution layer of 7.10 gives a surface-film scale of 15.9 s
for this demo's inputs: a comparison, not a resolution). Possible causes, none modelled: bite heat that depends
on the roll surface temperature, emulsion-level heat transfer, per-revolution effects. The
literature adds two candidates (gap study X5): the surface time scale of the roll, and the
strip-temperature term in measured flatness (section 7.7; a hot fibre reads loose while hot).

**The emulated step test (SPEC19 package 5, `width.zone_step_test`; finding 2).** With
`width_model.zone_step_test` the tool emulates the plant's test: one zone switched from the
steady state, the reading of the shapemeter zone over it (the operator of 7.12), a transport
delay `distance/speed` and a display filter, and a first order plus dead time fitted per test
length [D, SPEC19: least squares on a fixed grid of time constants with ratio 1.08; no plant
fitting protocol is recorded]. It fits each combination of terms: roll growth alone (the roll
body), roll growth plus the strip temperature term read hot, roll growth plus the film and
flow-stress terms (`mechanical_net`), and all four (`as_measured_hot`); the surface terms
follow the roll surface (the circumferential mean of the bulk model; the per-revolution layer
of 7.10 is not used in the test). Battery-foil, nozzles 18-19, shapemeter zone 17, no delay,
1 s filter (`tests/test_band_step_test_demos.py`, the planner's table reproduced exactly).
The record runs in whole time steps to the first step at or after the hold time (hold 10 s at
3 s steps: 12 s), so every fit window is covered. A window that holds too few points
(`RECORD_TOO_SHORT_FOR_WINDOW`) or a constant at an end of the search grid is named in the
finding as such, not as a value; nozzles already at the test level give `NOT_ASSESSABLE`
(nothing is switched). Any failure inside the section is its `FAILED` status with the message
(the exception type is named for a programming error); the diagnosis goes on.

| series | 20 s test | 40 s | 60 s | 120 s | 600 s |
|---|---|---|---|---|---|
| roll growth alone | 63.8 s | 63.8 | 74.4 | 101.3 | 173.5 |
| + strip temperature, coupling 1.0 | 16.0 | 25.3 | 34.5 | 59.1 | 137.8 |
| + strip temperature, coupling 0.5 | 23.5 | 34.5 | 46.9 | 68.9 | - |
| lengthwise demo, nozzles 20-21, roll growth alone | 109.4 | 93.8 | 93.8 | 118.1 | - |
| lengthwise, + strip temperature, coupling 1.0 | 29.6 | 43.4 | 59.1 | 86.8 | - |

What this shows: the fitted constant depends on the test length (a first-order fit to a
response with several time scales: it grows over longer tests) and on which physics is on. Roll
growth alone gives about a minute or more; the plant's 20 s lies inside the range only with the
strip-temperature term on and a test of 20 to 40 s. What it does not show: that this is what the
plant measured. The coupling factor (0.84 computed on the battery-foil pass, 0.51 on the sheet
pass), the inlet weight and the display filter are assumptions; no plant protocol is recorded.
The fit over a short test is also ill-conditioned: dead time and constant trade off, and the
demo's own 2 m to the shapemeter (0.15 s at 13 m/s) moves the 20 s roll-growth fit from 63.8 to
43.4 s (the demo artifact: 43.4 s roll growth alone, 18.6 s with the strip term at the computed
coupling 0.84, 34.5 s as measured hot with the film and flow-stress terms; 60 s: 74.4, 37.2 and
63.8 s). The film term of the battery-foil pass opposes the roll path and makes the mechanical
net response not first order (flagged). This supports the reading of gaps A6 and X5; it is not a
resolution. Benchmark `A6-ZONE-TIME-CONSTANT` records both 20 s ratios
(`INDICATIVE_ASSUMED_INPUTS`). Cost: about 3 s per test of 120 s at full numerics, 1.0 s on the
quick grid.

Not modelled: the per-revolution surface temperature cycle, the bite contact conductance
and roll-strip temperature coupling (`q` is supplied or computed from the pass, not coupled
back), the flow distribution inside a fan, spray drift, temperature-dependent properties,
neck and chock losses, axial mechanical coupling of the expansion, roll wear, bending and
flattening. No measured spray heat-transfer coefficient for kerosene-based coolant is
published (planner estimate 0.5-2 kW/m2K [D]; an Innoval blog gives 4.65-5.5 kW/m2K overall for
an unspecified coolant); a mill builder measured kerosene sprays in 1985 and did not publish the
result [TR-COL89, reference list, EX]; the coefficients are inputs.

**Fitting the spray coefficient to a measurement (A5).**
`python -m physicroll.band_cli my_case.json --calibrate-spray my_scan.json [--numerics case]`
(`band_thermal.calibrate_spray_coefficient`) fits the ONE coefficient
`width_model.spray_header.spray_mean_htc_w_m2k` of the case's steady roll thermal problem
(built exactly as the width section builds it, `band_width.thermal_heat_inputs` and
`_Thermal`) to an entered measurement: `kind` `roll_surface_temperature_after_stop` (a barrel
surface temperature scan `seconds_after_stop` after the mill stopped; the model then runs that
long with sprays off and no bite heat) or `thermal_camber` (radius growth; both profiles
reduced by their own mean, because the reference of a measured camber is unknown [D]);
`positions_m` (at least 5, on the barrel), `values` (K or m), `provenance`, optionally
`search_range_w_m2k` (default 500-20000) and `uncertainty` (one standard deviation of a
measured value). Search: 9 geometric values, then golden section in `ln h` until the bracket
is within 2 % (at most 12 more evaluations) [D, SPEC18]. **The fitted value is the
circumferential-mean coefficient of this model for this mill** (top-hat footprints, the case's
background coefficient, heat share and bite heat), not a jet-zone value; it is not compared with
published spray coefficients, whose basis is not established (X3); with
`spray_wetted_arc_rad` the result also gives the footprint equivalent
`background + h*2*pi/arc`.

*What it holds fixed, and how to read the result.* The background coefficient, the coolant
temperature, the roll properties, the heat share and the bite heat come from the case
(`assumed_inputs`), so their errors go into the fitted value; `heat_share_sensitivity` refits
with a 10 % higher roll heat fraction and gives the exponent `d ln h / d ln(heat fraction)`
(about 0.95 for a camber and 1.08 for a scan 30 s after a stop on the battery-foil roll [run]:
a heat share 10 % too high gives a coefficient about 10 % too high, and the stripe heights
scale with that heat share). `misfit_curve` lists every evaluation; a flat curve means the
measurement does not determine the coefficient. With `uncertainty` the result gives
`range_within_measurement_uncertainty_w_m2k`, the coefficients whose RMS misfit stays within
`sqrt(minimum^2 + u^2)` [D]. Refusals, with a named `outcome` and no number: `TOO_FEW_POINTS`
(fewer than 5), `NO_CONTRAST` (a profile that spans no more than the entered uncertainty),
`NOT_DETERMINED_FLAT_MISFIT` (the misfit within 10 % of its minimum over the whole range, e.g.
the header was off), `AT_SEARCH_LIMIT` (the minimum at an end of the range: widen the range or
check the inputs). Twin tests (the model at 3400 W/m2K as the measurement) recover 3390
W/m2K with both kinds (the 2 % bracket), and with noise of the stated uncertainty the true value
lies inside the reported interval. Cost on the battery-foil roll: 5 s for the case-pass bite
heat, then 37 evaluations of 0.012-0.016 s with quick numerics (20 mm cells, 6 radial cells) or
0.20-0.26 s on the case grid. The grid matters by a few per cent (3390 quick against 3269
W/m2K on the case grid for the same camber): fit with `--numerics case` for the value you enter.
*To use it*, enter the value by hand as `width_model.spray_header.spray_mean_htc_w_m2k`;
nothing is changed automatically.

*How to take the scan* (gap study 7.4): a barrel surface temperature scan at 25-50 mm pitch
within 60 s of roll-out, with the preceding 30 min of spray-zone states, flows and oil
temperature logged, the time after the stop noted; or the roll's thermal camber measured after
a pass.

### 7.2 Strip shape and flatness (`strip_shape.py`)

Sign conventions: `z` across the width; a positive radius deviation `dR` is a locally larger
roll (hot stripe), which over-rolls the strip (`dh < 0`). Elongation `eps > 0` = the fibre is
longer = loose; residual stress `sigma_res = -E*(eps - mean(eps))` is then compressive.
Tension positive.

**Roll compliance to a narrow line load** [D]. Boussinesq point load integrated over the
bite half-length `a`, displacement on the bite centre line, valid for `2a << lam << R`:

```
C(lam) = (2*(1-nu^2)/(pi*E)) * (ln(lam/(pi*a)) + (1 - gamma_Euler))   [m2/N]    [D]
```

(plane-strain check `p* = pi*E_star*Delta/lam`, Johnson s13.2, read second-hand). Wavelengths
below `4a` are taken at `C(4a)`, above `R` (including the mean) at `C(R)`.

**Three transfer levels.** With strip stiffness per unit width `Q = -d(F/width)/dh_exit` and
`n` rolls carrying the bump (`rolls_carrying_stripe`, 1 or 2):

```
rigid bound:              I = 1e5*n*dR/h                                       [D]
compliance only:          T = 1/(1 + 2*C*Q),        dh = -n*T*dR               [D]
with exit-tension feedback:
  dp' = -Q*dh - N_x'*dsigma_x,  dsigma_x = -E_strip*eps,  eps = -xi*dh/h_exit  [D]
  Q_eff = Q + N_x'*E_strip*xi/h_exit,  T = 1/(1 + 2*C*Q_eff)                   [D]
```

`N_x' = -dF/dsigma_exit / width` [m] comes from the bite derivation. The transfer is applied
per Fourier component; the mean component keeps `Q`, because a uniform elongation does not
change the reel-controlled mean tension.

**Why the feedback is mandatory.** A locally over-rolled fibre is longer, so its exit
tension drops, which raises the local roll force and flattens the bump. Without it the chain
overstates every band. Worked example from `tests/test_strip_shape.py` (0.5 um, 50 mm wide
stripe on both rolls, 0.21 mm exit gauge, 30 MPa tension, `Q` = 1.1e10 Pa,
`N_x'` = 5.9e-3 m): rigid bound 476 I-units; compliance only 411 I-units,
`MANIFEST_BUCKLE`; with the feedback 28.6 I-units, latent under tension (values from running
the test's inputs through `thermal_stripe_flatness`; the test asserts 410.58 I-units without
the feedback, the latent state with it and a ratio below 0.1). In the lengthwise demo the
feedback stiffness per width is 76 to 140 times `Q` on every pass (gauge-trend table, 7.3).
The engine always applies it and reports all three levels. An independent estimate of the
feedback (the width-coupling kernel, section 7.14) gives 0.69 of it at sheet gauge and 0.10 at
foil gauge in the demos; it is reported beside the levels and the tally keeps this one.

When the feedback term dominates, `eps -> n*dR/(2*C*N_x'*E_strip)`, independent of gauge
[D]: the raw elongation from a given stripe no longer rises as `1/h`.

**Saturation when a band goes slack** [D, planner, approximate]. A loose band that the
linear feedback leaves manifest cannot lose more tension than `sigma_T + sigma_cr(b)`. Its
force increase is capped at `dP'_max = N_x'*(sigma_T + sigma_cr)` and its peak thickness
change becomes `|dh| = (n*dR_peak - 2*C(2b)*dP'_max)/(1 + 2*C(2b)*Q)`; the band's samples are
scaled by one factor and flatness recomputed (flag `TENSION_FEEDBACK_SATURATED_BAND_SLACK`).
The linear-feedback profile (`i_units_linear_feedback`) is reported alongside and is the one
to plot.

**Differential elongation, I-units, residual stress.**

```
eps(z) = xi*(dH(z)/H_mean - dh(z)/h_mean)          [M form; xi per US 5,927,117 V]
I(z) = 1e5*(eps(z) - mean(eps))                    [V: IHI; Vollmer 2019]
wave: I = (pi*H_w/(2*L_w))^2 * 1e5                 [V: QCA-1; Bailey]
sigma_res(z) = -E*(eps(z) - mean(eps))             [D]  (0.7 MPa per I-unit at E = 70 GPa)
```

Bands are contiguous runs above the reporting threshold of 2 I-units (analyst choice).

**Buckling in the mill: tension beside a compressed zone stabilises it** [D]. Only net
compression can buckle. With the signed compression `q = -(sigma_T + sigma_res)` and an
assumed mode `w = sin(pi*(x-x1)/b)*sin(pi*y/lam)` on an interval `[x1, x1+b]` across the
width, the Rayleigh quotient is minimised at `lam = b` and gives

```
q_w = (2/b)*integral q*sin^2(pi*(x-x1)/b) dx  >=  sigma_cr(b)                       [D]
sigma_cr(b) = k*pi^2*E/(12*(1-nu^2))*(t/b)^2,  k = 4                                [M, Timoshenko]
```

The band's utilisation `U` is the maximum of `q_w/sigma_cr(b)` over intervals overlapping
it; `U >= 1` is `MANIFEST_BUCKLE`, else `LATENT_UNDER_TENSION` (a latent band is a stress
stripe a shapemeter can see when the band is at least about one zone wide (section 7.6)). Tension enters with its sign, so a compressed zone flanked by
tension is held flat. Latent / manifest description [V: Abdelkhalek et al. 2008; Lloyd
2010].

**After tension release.** On the coil surface, at the slitter or on an inspection table
`q = -sigma_res`. The per-band released state uses a **local** mode whose width is at most
2 x the band's half-peak width of residual compression (analyst choice); this mode carries
the `t^2` gauge trend. The unrestricted **whole-sheet** mode (`released_global_*`) is
reported for information only: it is the overall wave or centre fullness of the whole
sheet, scales with strip width, ignores the sheet's weight flattening it on a table and its
finite unsupported length, and is an upper-bound indicator, not a prediction of a visible
band. Known limit: on a sharp-edged (top-hat) stripe at thin gauge the half-peak width can
lock onto an 11 mm edge spike, so the local released mode reports flat where a smooth
stripe of the same height buckles (pinned by `test_released_gaussian_and_top_hat`); smooth
stripes are unaffected.

**Shohet-Townsend dead band** [V: Qu et al. 2025; Zambrano et al. 2006; Hajduk & Bernardes
2009]: `-80*(h/w)^beta < C_H/H - C_h/h < +40*(h/w)^beta`, `beta` = 1.86 (attributed to
Somers et al. 1984) or 2 (original). Inside the window lateral flow absorbs a relative crown
change; the window shrinks steeply with `h/w`.

**Crown heredity** [V: Qu et al. 2025, eq. 4]: `C_h = (1-eta)*C_gap + eta*(h/H)*C_H`. The gap
crown used is the supplied mechanical gap crown minus 2 x the healthy thermal crown. The
classification needs `gap_crown_m`, `entry_crown_m` and `heredity_coefficient`.

**Coil ridge build-up** [D criterion; V mechanism: Zhang et al. 2016, Sun et al. 2016, Melfo
2006]: `N(R) = (R - R_i)/h` laps; build-up `dRad = c*N*r`; yield when
`dRad/R > (sigma_y - sigma_T)/E`; critical ridge height
`r_crit(R) = h*R*(sigma_y - sigma_T)/(E*c*(R - R_i))`; onset radius
`R_on = c*r*R_i/(c*r - s*h)` with `s = (sigma_y - sigma_T)/E`. The compaction factor `c` is an
analyst choice (default 0.5; interwrap gaps vary by up to about 4 um under load [V: Zhu et
al. 2009]). Incoming ridges pass the bite as
`dh = 2*C*(F_hin/W + N_x'*E*xi/H)*dH/(1 + 2*C*Q_eff)` [D, integration layer], then wind into
the coil. The lane winding model of section 7.15 (opt-in) computes the factor instead: 0.02 to 0.77 for a 0.1 um lane depending on the radial stack stiffness, for which no aluminium value is published; the coil verdicts keep this linear criterion.

**Tension troughs and roller wrinkles.** Wavelength and amplitude
`lam = sqrt(2*pi*L*t)/(3*(1-nu^2)*gamma)^(1/4)`,
`A = sqrt(nu*L*t)*(16*gamma/(3*pi^2*(1-nu^2)))^(1/4)`, `gamma = sigma_x/E` [V reconstructed:
Cerda & Mahadevan 2003, cross-checked against Panaitescu et al.]; trough onset in a free span
`sigma_y_cr = -(pi*h/a)*sqrt(E*sigma_x/(3*(1-nu^2)))` and roller wrinkle
`sigma_y_cr = -E*h/(R*sqrt(3*(1-nu^2)))` [V: Good, Beisel & Yurtcu 2009, isotropic
reduction]. A status other than "thresholds only" needs a supplied
`lateral_compressive_stress_pa` or a roller alignment survey (below). The trough and roller-wrinkle thresholds come from isolated-span formulas: for aluminium
and copper foil below 25 um and wider than 0.6-1 m, wrinkles needed about 15 times the
predicted roller misalignment [SS-S55 EX], so at foil gauge these thresholds are
conservative screening values (key `wide_foil_note` on each span of `width.troughs` below
100 um, printed under the trough table; SPEC17 X12).

**Lateral stress from roller misalignment and taper** (SPEC19 package 12, G11, opt-in
`width_model.span_alignment`; [D, re-derived in SPEC19], `strip_shape.span_lateral_stress`).
The thresholds above need an acting lateral stress, which a plant cannot measure. Two of the
generators the literature lists are computed from a roller alignment survey: the span of
length `a` is a beam bending in its own plane (`I = t*W^3/12`). A downstream roller
misaligned by `theta` in the strip plane: the strip leaves the upstream roller straight
(`v(0) = v'(0) = 0`), enters the downstream roller normal to its axis (`v'(a) = theta`) and
carries no moment there (`v''(a) = 0`), so `v = theta*x^2/a - theta*x^3/(3*a^2)`, shear force
`V = 2*E*I*theta/a^2` and mean shear stress `tau = E*W^2*theta/(6*a^2)`. A roller taper (radius
difference `dR` across the width on radius `R`) is a curvature `m = dR/(R*W)` of the strip at
the roller and gives the shear of a misalignment `m*a`; the two angles add in magnitude
(worst case). The lateral compression is the second principal stress
`sigma_2 = sigma_x/2 - sqrt(sigma_x^2/4 + tau^2)` (about `-tau^2/sigma_x`); the critical
misalignment for a threshold `s` is `theta_cr = (6*a^2/(E*W^2))*sqrt(s*(sigma_x + s))`.
Tension stiffening is neglected: its parameter `K*a = (a/W)*sqrt(12*sigma_x/E)` is 0.19-0.21
in the demos (flag `SPAN_TENSION_STIFFENING_NOT_NEGLIGIBLE` above 0.5); a span shorter than
the width is flagged `SPAN_SHORTER_THAN_WIDTH_BEAM_MODEL_INDICATIVE`. Worked numbers
(E 70 GPa, nu 0.33):

| span | trough threshold | critical shear | critical misalignment (troughs) | wrinkle threshold | critical misalignment (wrinkles) | x 15 |
|---|---|---|---|---|---|---|
| battery-foil exit: 30 um, 3 m, 1.2 m, 40 MPa, roller radius 0.125 m | 32152 Pa | 1.1345 MPa | 0.6078 mm/m | 10.275 MPa | 12.18 mm/m | 183 mm/m |
| battery-foil entry: 50 um, 35 MPa | 50125 Pa | 1.3255 MPa | 0.7101 mm/m | 17.125 MPa | 16.01 mm/m | 240 mm/m |
| lengthwise exit: 0.21 mm, 4 m, 1.5 m, 30 MPa, 0.15 m | 146182 Pa | 2.0992 MPa | 1.2795 mm/m | 59.94 MPa | 44.75 mm/m | 671 mm/m |

On the battery-foil exit span 0.1 mm/m gives a shear of 186667 Pa and `sigma_2` = -871.1 Pa,
below the trough threshold; a 10 um taper over 1.2 m on a 0.125 m roller is equivalent to
0.2 mm/m. Without a supplied `lateral_compressive_stress_pa` the computed stress drives the
trough screen of that span (`lateral_stress_basis`: "computed from span_alignment
(misalignment and taper only)"); a supplied plant value keeps driving the screen exactly as
before (`"supplied"`), and the computed value is then reported beside it with the status it
would give (`generators.supplied_vs_computed`). Each span of `width.troughs` carries
`generators` (`NOT_SUPPLIED` without the key). The factor 15 (copper 7-10) of the wide-foil
trials [SS-S55 EX] is quoted beside the critical angles (`foil_factor_context`) and applied
to no threshold: isolated-span theory over-predicts wrinkling of wide aluminium foil by about
fifteen times, so a computed stress above a threshold is a screening result, not a
prediction that the foil wrinkles. With a `roller` (outer diameter, wall, face length,
modulus, wrap angle) the roller deflection is reported as beam quantities only: load
`q = 2*T*sin(wrap/2)`, `I_r = pi*(D^4 - (D - 2*w)^4)/64`, mid-length curvature
`q*L^2/(8*E_r*I_r)`, end slope `q*L^3/(24*E_r*I_r)`, mid deflection `5*q*L^4/(384*E_r*I_r)`
(a 0.25 m x 10 mm x 1.5 m steel tube under 1200 N/m at 90 degrees wrap: `q` 1697.06 N/m,
`I_r` 5.4381e-5 m4, curvature 4.179e-5 1/m, end slope 2.090e-5 rad, 0.021 mm/m). No lateral
stress is derived from the deflection. Not covered: roller deflection, a tension drop over a
driven roller, a bent coil or a baggy lane as a source of lateral stress, moment transfer to
the next span, a slack edge, the traction limit on the rollers.

**Positions and spacing.** Two-tone band edges at the edges of earlier narrower strips [V:
QCA-1]; grinding feed pitch = traverse per revolution [V: EN 12258-1 grinding streak; trade
sources]; gaps between observed positions are tested as integer multiples (up to 8) of the
nozzle pitch, cooling-zone pitch, grinding feed pitch and trough wavelengths (analyst
tolerances); a gap beyond 8 candidate pitches is "not comparable".

**Spacing evidence on a header of mixed spacing (SPEC29 package 9; register L-HEAT-19).** When
the header or a row is entered by nozzle positions or blocks (section 5.3, (a7)), one pitch does
not describe it. The position tolerance is then a quarter of the smallest spacing (O11). The
"spacing vs nozzle pitch" rule compares each gap between neighbouring observed band positions
with the distance between the real nozzles nearest its two ends (`MATCHES_REAL_NOZZLE_DISTANCE`
within the tolerance: SUPPORTS with the rule's own weight when every gap matches, else NEUTRAL);
on the owner's example (18 at 26 mm, 22 at 35 mm) a gap over the fine block matches a multiple
of 26 mm, one over the coarse block a multiple of 35 mm, and one across the join the real
distance (for example 26 + 30.5 + 35 = 91.5 mm). A band spacing entered without positions is
`NOT_COMPARABLE_MIXED_SPACING`, NEUTRAL (O13). The cooling-zone pitch, where entered, is
compared as before. The result says so with `SPRAY_LAYOUT_SPACING_EVIDENCE_FROM_POSITIONS` in
`width.positions.flags` and `nozzle_spacing_rule`; the ripple of a healthy header uses the local
spacing as its window; without entered control zones the flatness loop takes one nozzle per zone
(O12); the coverage screen of `coolant` counts the width model's nozzles at their positions, each
with its own footprint (`screens.spray_coverage.layout_status` `FROM_THE_WIDTH_MODEL_LAYOUT`,
O14). No committed result has a layout, so no shortlist moves.

**Lateral-flow filter (option, SPEC23 package 6; `width_model.lateral_flow`).** The published
lateral-flow relation `w = -beta*E*r*(l_d^2/k_f)*d2eps/dz2` [P3-OGA91 FT eq. 18, attributed to
Matsumoto et al., not read; "ad hoc" in the source's own word; written for steel, `E` 206 GPa
there; unverified for aluminium foil] with `eps + w = eps_h` filters a component `cos(kappa*z)`
by `F = 1/(1 + beta*E*r*(l_d*kappa)^2/k_f)` [derived from P3-OGA91 eq. 18] (`r` the pass
reduction, `l_d` the bite's arc of contact, `k_f` the pass mean flow stress). The filter acts on
the LENGTH strain and the exit tension follows the length strain, so per component both the
elongation and the feedback scale: `eps_k = xi*F*eps_h,k`, `Q_eff,k = Q + N_x'*E*xi*F/h`
[derived in SPEC23]. `strip_shape.transfer_radius_profile` and `thermal_stripe_flatness` take it
as one optional argument (default: bit for bit the chain without it; with it the chain is
linear, no band-wise saturation). `width.shape.lateral_flow` (`NOT_SUPPLIED` without the key)
gives the linear-feedback level with the filter (I-units, peak, bands and states), its peak
against the unfiltered one, the kernel level with the filter (the kernel called with `xi*F` per
component, since it takes `xi` in K3 and K4) and the band ratio with / without the filter for
one cosine at 20 / 50 / 100 / 300 mm per feedback level. On the mill-data demo pass (beta 0.05,
the steel value; `r` 0.4, `l_d` 2.38 mm, `k_f` 175 MPa): filter 0.182 / 0.582 / 0.848 / 0.980;
band ratio without feedback the same, pointwise 0.954 / 0.994 / 0.999 / 1.000; kernel level
1.074 / 1.023 / 1.007 / 1.001. The kernel's feedback falls faster than `F` when it is called
with `xi*F` (it is affine in `xi` with a negative intercept: the slip term `f_h` is not scaled),
so at the kernel level the filtered band is slightly LARGER; the planner's estimate, which
scaled the kernel stiffness with `F`, gave 0.698 / 0.944 / 0.987 / 0.999 (section 7.14). The
steady band of the demo is wide (0.31 m), so the linear-feedback level keeps 0.9999 of its peak;
the kernel level with the filter is not formed on that profile (`OUTSIDE_THE_KERNELS_RANGE`):
called with `xi*F` the kernel has no linear steady state for components shorter than 11.3 mm
(filter below 0.066), which the profile contains, and no component is dropped. Nothing reads the
block; flag `LATERAL_FLOW_FILTER_REPORTED`. On a flat steady profile (a healthy header, no
stripe) there is no band to filter: the kernel entry then reads `NOT_DEFINED` with the reason
"the steady profile is flat at this level, so there is no band to filter" (its flatness state
kept as `flatness_status`), the linear-feedback entry gives the same reason beside its missing
ratio (`peak_ratio_reason`), and the finding says so. Before SPEC24 package 5 this case raised an
error in the finding and the whole width section read `FAILED` (it hit the sheet passes of the
set-up demo's route as passes under study; no committed demo has it). The block is also computed
inside its own guard: an error there reads `shape.lateral_flow: FAILED` in `width.failures` and
never fails the width section.

Not modelled: lateral metal flow beyond the constant `xi` (and the optional filter above),
entry-tension redistribution,
the feedback beyond its linear form and the band-wise saturation, shear lag of the tension
field, roll bending and the backup-roll contact, post-buckling stress relief, plasticity
outside the bite, interlayer slip in coils, strip tracking that spreads ridges, orthotropy,
roll friction in troughs.

### 7.3 What the model says about thin gauge for lengthwise bands

Source: `artifacts/band_diagnosis/lengthwise-bands-demo.result.json`,
`width.gauge_trend`. The same 2.715 um roll stripe (the demo's steady stripe at 0.6675 m,
isolated and scaled; it is a what-if, not each pass's own thermal state) is carried through
the six passes of the schedule, each with its own derived bite (all
`derived_slab_hitchcock`), tension and computed flow stress. A smooth Gaussian reference
stripe (half-peak width 0.1 m, about one cooling zone) is evaluated alongside. Onset heights
are the stripe heights at which a band first buckles, found by bisection on a grid of
0.00997 m. The search decides from the level with the exit-tension feedback only (review
fix: before, a scale at which the optional compliance-only bound left its domain, or any
error, counted as "buckled", which could set an onset where the feedback result was still
latent; in the demos this moved onsets only within the 1.5 % search tolerance, e.g. the
foil demo's S3 in-mill onset from 2.65 to 2.66 um). It has three outcomes: an onset at a
valid, manifest feedback result; not reached within the 50 um search ceiling; or not reached
before the feedback calculation itself leaves its domain (thickness change or elongation
outside the model), reported with that height in `*_domain_limit_m` keys and in the texts
("not reached before the feedback model leaves its domain at about X um"), never as an onset
and never as "above 50 um" in the direction sentence.

| pass | exit gauge [mm] | exit tension [MPa] | rigid bound [I] | compliance only [I] | linear feedback [I] | reported [I] | in-mill state (U) | after release (U, local mode) |
|---|---|---|---|---|---|---|---|---|
| P1 | 1.40 | 20 | 193.8 | 158.6 | 33.17 | 33.17 | latent (0.117) | manifest (4.35) |
| P2 | 0.90 | 25 | 301.4 | 238.5 | 34.70 | 34.70 | latent (0) | manifest (11.0) |
| P3 | 0.60 | 25 | 452.2 | 342.0 | 36.24 | 36.24 | latent (0.0045) | manifest (25.9) |
| P4 | 0.42 | 30 | 645.9 | 467.0 | 39.59 | 39.59 | latent (0) | manifest (57.7) |
| P5 | 0.30 | 30 | 904.3 | 628.2 | 43.84 | 43.84 | latent (0.0545) | manifest (125.4) |
| P6 | 0.21 | 30 | 1292 | 879.1 | 50.73 | 148.3 (saturated) | manifest (1377) | manifest (2424) |

| pass | in-mill onset, model stripe [um] | in-mill onset, Gaussian [um] | after-release onset, model stripe [um] | after-release onset, Gaussian [um] | reporting onset (2 I), model stripe [um] | dead-band half-width [I] | critical ridge height [um] | trough onset lateral stress [MPa] | band buckling stress [MPa] (width basis) |
|---|---|---|---|---|---|---|---|---|---|
| P1 | 3.61 | 4.65 | 0.626 | 2.07 | 0.164 | 13.9 | 15.9 | -0.796 | 13.6 (Rayleigh b = 0.193 m) |
| P2 | 3.60 | 4.13 | 0.248 | 0.815 | 0.156 | 6.10 | 10.2 | -0.572 | 1.93 (reporting width 0.329 m) |
| P3 | 3.19 | 3.40 | 0.151 (upper bound) | 0.348 | 0.150 | 2.87 | 6.81 | -0.381 | 39.5 (Rayleigh b = 0.0485 m) |
| P4 | 3.28 | 3.34 | 0.139 (upper bound) | 0.156 | 0.137 | 1.48 | 4.77 | -0.292 | 0.421 (reporting width 0.329 m) |
| P5 | 2.88 | 2.82 | 0.125 (upper bound) | 0.111 (upper bound) | 0.124 | 0.791 | 3.41 | -0.209 | 5.88 (Rayleigh b = 0.0629 m) |
| P6 | 2.44 | 2.33 | 0.108 (upper bound) | 0.0964 (upper bound) | 0.107 | 0.407 | 2.39 | -0.146 | 0.0209 (Rayleigh b = 0.738 m) |

What these numbers say, plainly:

- **The raw elongation from a given stripe is nearly gauge-independent with the
  exit-tension feedback.** From 1.40 mm to 0.21 mm the linear-feedback flatness rises only
  from 33.2 to 50.7 I-units (x1.53), against x6.67 for the rigid bound and x5.54 for the
  compliance-only level. A model without the feedback would show a strong `1/h` trend in
  I-units that this model does not support.
- **The in-mill buckling onset falls only modestly with gauge.** For this broad cooling
  stripe a band can buckle in the mill only once its residual compression exceeds the mill
  tension (20-30 MPa here). The onset stripe height falls from 3.61 to 2.44 um for the model
  stripe (x1.48, and not monotonically: 3.19 um at P3, 3.28 um at P4) and from 4.65 to
  2.33 um for the Gaussian reference (x2.0). The 2.715 um stripe exceeds the onset only at
  P6, so it is latent in the mill on P1-P5 and manifest at the final pass; the in-mill
  utilisation is 0 to 0.12 on P1-P5 and 1377 at P6.
- **The strong thin-gauge trend is in the after-tension-release state and in the
  thresholds.** The after-release onset falls from 0.626 to 0.108 um for the model stripe
  (x5.8) and from 2.07 to 0.0964 um for the Gaussian (x21). But the after-release onsets of
  the model stripe on P3-P6 and of the Gaussian on P5-P6 coincide with the height at which
  the band first exceeds the 2 I-unit reporting threshold: they are **upper bounds**, and
  from P3 on any stripe large enough to be reported already buckles after release. The
  flatness dead band half-width falls from 13.9 to 0.407 I-units, the critical coil ridge
  height from 15.9 to 2.39 um and the trough onset lateral stress from -0.796 to -0.146 MPa:
  all scale with gauge.
- **The buckling stress column does not fall monotonically**, although `sigma_cr` scales as
  `t^2` at a fixed width. It is evaluated at the width that maximises the utilisation, which
  changes from pass to pass (0.0485 m to 0.738 m), and on P2 and P4, where the band holds no
  net compression in the mill, at the reporting-contour width (0.329 m). Between those two
  passes at equal width the ratio 1.93/0.421 = 4.59 equals `(0.90/0.42)^2`.
- So in the model, "worse at thinner gauge" for lengthwise bands is carried by bands that
  appear once tension is released (coil, slitter, table), by the shrinking dead band, by
  the critical ridge height and by the trough threshold, and at the final pass by a stripe
  that crosses the in-mill onset; it is not carried by a larger raw elongation. Which of
  these applies on a given mill has to be settled by the observation "visible only after
  tension release" (section 5.1).

At foil gauge the same chain gives a different picture: the linear-feedback I-units and the
in-mill buckling fall, not rise, toward the thin pass, and the after-release onsets are set by
the reporting threshold on every pass (section 3.5).

### 7.4 Short-lived bands

A switching event (`width_model.events`) sets the listed nozzles to a level for a duration;
the engine starts from the steady state, simulates all events as one transient followed by
a recovery of at least 600 s, and differences the radius against the steady state it started
from. At the monitor position it reports the analytic initial growth rate (7.1) beside the
simulated rate over the first 5 s, the time to each threshold (in-mill manifest onset,
after-release onset, reporting threshold, all as stripe heights from the peak profile
scaled), the time above the in-mill threshold (`visible_time_s`), the fade time after the
event, and the band life (event duration plus the time after the event to fall below the
manifest threshold). Valve events can now also be predicted by a simulated flatness loop
(section 7.12), and a zone step test emulated (7.1); only the typed `width_model.events` drive
this section and the evidence.
With `width_model.local_coupling` each event row also carries
`local_sources` (section 7.11): the film, flow-stress and strip-temperature terms beside the
roll-growth term at the snapshot nearest `start + min(20 s, duration)` (the fast path,
`FAST_PATH_TIME_S` [D, SPEC19: analyst choice; the surface time scale is 8-25 s]) and at the
peak snapshot, from the surface temperature and radius differences against the starting steady
state; the simulation and every other event value are the same with and without the key. The
oil supply after a valve change is not known for a single-row header (the oil already on the
roll and strip, a lubrication row that may stay on), so an event gives two bounds of the
film effect (with spray rows the header can choose one, section 7.11). The main values hold the supply as before the event (`oil_supply_basis`, lower
bound). With `oil_flow_per_nozzle_m3_s` and an event that changes a nozzle level,
`with_supply_following_valves` gives the same terms with the supply of the nozzle levels at the
snapshot's time (a valve counts as switched from its start to its end inclusive; steady supply
model, no carry-over: upper bound), `net_bounds_i_units` the two nets at the entered inlet weight
and the smallest and largest over weights 0 to 1, and `sign_depends_on_oil_supply_bound` whether
the bounds' sign words differ (flag `LOCAL_NET_SIGN_DEPENDS_ON_OIL_SUPPLY_BOUND`: "Whether the band
after a spray zone closes is loose or tight depends on whether the oil on that lane stops with the
cooling"). Realistic-header demo, 20 s after the zone closes: +21.5 I-units held, -224 following
the valves (range -224 to +48.4 I-units over the inlet weights and both bounds); the battery-foil demo's two bounds are
equal (the neighbours still supply more than the smooth film). The zone step test and the flatness
loop with `include_local_sources` (with its influence matrix) use one bound,
`width_model.local_coupling.event_oil_supply` (`"held"`, the default, or `"follows_valves"`),
and say which in `oil_supply`, with a note that the other bound was not run.
These are integration choices of `band_width.py` [D]:

- **Stripes.** Each connected group of adjacent switched nozzles is one stripe with its own
  monitor; an event that switches separated nozzles therefore gives several stripes. The
  stripe with the largest peak radius deviation governs the event's metrics
  (`governing_stripe_index`); all stripes are listed under `stripes` with their nozzles,
  monitor position, peak, time of peak and time to half peak.
- **Attribution window.** An event's metrics use the monitor history only from its start to
  `attribution_window_end_s` (measured from the event start): the start of the next event
  that switches nozzles within the isolation margin (0.1 m) of this one, else the end of the
  run. Beyond the window a fade gives only a lower bound (`band_life_lower_bound_s`,
  `visible_time_lower_bound_s`, flag `FADE_BEYOND_ATTRIBUTION_WINDOW`; at the end of the run
  `FADE_BEYOND_SIMULATED_RECOVERY`). Flags `LATER_EVENT_IN_SAME_REGION`,
  `PEAK_TRUNCATED_BY_LATER_EVENT` (the later event starts during this one),
  `EARLIER_EVENT_IN_SAME_REGION` (an earlier event leaves its residual in this history) and
  `CONCURRENT_EVENT_IN_SAME_REGION` say what could not be separated.
- **Peak profile.** Event boundaries are always recorded as snapshots, and the peak profile
  (shape and thresholds) is the snapshot at the governing stripe's measured peak time; if
  that time falls between records the transient is run a second time to record it
  (`peak_snapshots_recorded_by_second_run`). A short event is therefore never evaluated on
  the unchanged initial state.
- **Band at the stripe.** Thresholds, times, visible time and band life are the onsets of the
  band at the stripe peak, the position where the peak states are read. A restored nozzle (a
  level above the steady one) over-cools the roll: its stripe is tight at its own position
  and the loose bands sit in the compensating lanes beside it. Those lanes are reported
  separately (`neighbour_bands`: onset, offsets from the event nozzles, time above;
  `neighbour_bands_text`) and never used as evidence.

Demo events (`width.thermal_events`; the nearest switched nozzles of the two events are
0.728 m apart, so each event's window runs to the end of the run at 1050 s, no event carries a flag, each has one stripe, nozzles 20 and 21
being adjacent, and no second run was needed):

| quantity | event 1: nozzles 20-21 off | event 2: nozzle 6 off |
|---|---|---|
| start, duration | 0 s, 60 s | 300 s, 150 s |
| attribution window end, from the event start [s] | 1050 (end of run) | 750 (end of run) |
| local heat-transfer coefficient before / during [W/m2K] | 3794 / 1922 | 2858 / 1922 |
| net surface flux change [W/m2] | 14805 | 8185 |
| initial growth rate, analytic / simulated (first 5 s) [um/s] | 0.0939 / 0.0793 | 0.0519 / 0.0403 |
| peak radius deviation [um] | 3.56 at 60 s | 2.53 at 150 s |
| time to half peak [s] | 25.8 | 50.0 |
| in-mill manifest threshold [um]; time to it [s] | 2.23; 33.6 | 2.32; 128.5 |
| after-release threshold [um]; time to it [s] | 0.0977 (upper bound); 1.16 | 0.102 (upper bound); 2.37 |
| time above the in-mill threshold (visible time) [s] | 59.0 | 26.8 |
| fade time after the event, below the in-mill threshold [s] | 32.6 | 5.31 |
| band life [s] | 92.6 | 155.3 |
| half-decay after the event [s] (from `history`, interpolated) | 57 | 84 |
| state at peak, in mill / after release | manifest / manifest | manifest / manifest |

The simulated initial rate is 0.84 and 0.78 of the analytic one: the skin heats within
seconds and loses part of the flux change, and axial conduction spreads the stripe.

What makes a band short-lived in the model: the stripe crosses the in-mill threshold after
tens of seconds of zone-off time (33.6 s, 128.5 s) and drops back below it within seconds
to tens of seconds after the zone returns (32.6 s, 5.3 s), while the stripe itself decays
over about a minute (half-decay 57 s, 84 s). A band is short-lived because the stripe
spends only a short time above the threshold, not because the roll skin responds fast.
After tension release the threshold is reached within 1-3 s, so a band that is only seen
after release would last almost as long as the stripe itself. The model decay is slower
than the ~20 s plant-identified response (7.1, open discrepancy).

### 7.5 Lengthwise demo case

`scenarios/band_diagnosis_lengthwise_bands.json` (`synthetic: true`): the same single-stand
four-high mill as the chatter demo, final pass 0.30 -> 0.21 mm at 12 m/s, 1.5 m wide, work
roll radius 0.2 m, friction 0.03 supplied, flow stress computed from a synthetic Voce law,
schedule 2.2 -> 0.21 mm in six passes. Header: 32 nozzles at 52 mm pitch, 0.2 m standoff,
0.8 rad fans, mean spray coefficient 3000 W/m2K; nozzle 12 at 0.668 m partly blocked (flow
level 0.45); events: nozzles 20-21 off for 60 s, nozzle 6 off for 150 s. The roll heat share
(0.08 per roll from `strip_heat_fraction` 0.84) and the spray coefficient were chosen so that
the thermal crown lands in the 2-16 um reported for mills; the share is kept at 0.84 because the
process-temperature research found a measured partition for foil mills only (0.11-0.33 to the
strip), none for sheet-gauge cold rolling (section 3.12). Observations were generated from
the model itself (positions 0.357, 0.667, 1.093 m; duration 40 s; continuity both;
loose/buckle, visible in the mill; positions repeat and do not move after a work-roll
change; worse at thinner gauge).

Results (`artifacts/band_diagnosis/lengthwise-bands-demo.result.json`): bite heat
406 kW/m at the final pass; healthy thermal crown 8.80 um (9.24 um with the actual header);
one steady stripe, peak 2.715 um at 0.6675 m, half-peak width 0.195 m, next to nozzle 12; at
the final pass 147.5 I-units with the feedback (saturated), 878 compliance only, 1087 rigid
bound, manifest in the mill and after release. Ranking:

| rank | hypothesis | standing | score |
|---|---|---|---|
| 1 | `nozzle_thermal_stripe` | CONSISTENT_LEADING | 20 |
| 2 | `cooling_zone_switching_transient` | CONSISTENT | 17 |
| 3 | `tension_troughs_or_creases` | CONSISTENT | 6 |
| 4 | `profile_flatness_mismatch` | CONSISTENT | 4 |
| 5 | `heat_streak_or_film_variation` | CONSISTENT | 3 (4 before SPEC17, section 6.4) |
| 6 | `incoming_ridge_coil_buildup` | CONSISTENT | 2 |
| 7 | `oil_carryover_drips_or_stain` | CONSISTENT | 1 |
| 8 | `coil_or_mandrel_locked_marks` | NOT_ASSESSABLE | 0 |
| 9 | `foil_tension_lines` | WEAKENED | -1 |
| 10-20 | `roll_surface_band`, `grinding_feed_marks` and the other nine transverse hypotheses | CONTRADICTED | -3 to -11 |

Both planted causes come first and second. `foil_tension_lines` is weakened by the 368 mm
spacing (C weak; moderate, and the score -2, before the stage-B rule of section 6.2), the
210 um exit gauge (C mod) and the loose / buckle appearance (C weak).
Tension troughs score 6: the mean
observed gap (368 mm) lies at 0.745 and 0.932 x the computed trough wavelengths of the two
spans (494 mm and 395 mm), but the two gaps are irregular (coefficient of variation 0.158)
and come from bands of different causes, so the spacing gives only a weak support (it gave
a strong one, and the score 8, before the review fix of section 6.2); the lateral
compressive stress is not supplied, so the trough model gives thresholds only. The nozzle hypothesis matches only one
of the three positions (0.667 m), the zone hypothesis the other two; the "least favourable"
rule (6.4) is not applied to position matching, so each coolant hypothesis is supported by
the positions it explains.

### 7.6 What a shapemeter would show

`physicroll/band_sensors.py` (SPEC17 package 4; gap rows C7 zone part, G5 sensor part, X9).
With the optional case section `measurement.shapemeter` the result gains
`measurement.shapemeter`: what each zone of a flatness roll with that zone width **would show**
for every modelled band. It is a measurement operator only: it applies **no flatness controller** (no actuator
fitting, no valve logic), so it does not predict what the plant's control would have done with
these readings (a spray-zone loop with the tool's own control law is the separate opt-in
section `width.flatness_control`, section 7.12), and the readings are not a forecast of the
operator's screen. No hypothesis reads the section.

What the literature says about shapemeters [SS-S29, SS-S30 VP; SS-S31, SS-S32 EX]: zones of 26
or 52 mm on rolls, 25-100 mm on rotors, with force spreading to the neighbouring zones; a band
narrower than a zone is diluted, and a tight edge beside a loose pocket in one zone is missed.
Vendor accuracy is quoted as 0.5 I-units typical [SS-S29 VP]; it is never used as a default.
This qualifies the sentence of section 7.2 that a latent band is a stripe a shapemeter can
see: that holds when the band is at least about one zone wide.

The operator [D, re-derived in SPEC17]: a stress-measuring roll senses the radial force per
zone, i.e. the mean tension over the zone, and shows its deviation from the mean over the
zones. Zone edges `e_0 = centre - sum(widths)/2`, `e_{j+1} = e_j + w_j` (optional narrower edge
zones; the centre defaults to the width section's strip centre). Each sample of the modelled
profile is constant over its cell, clipped to the strip; the zone mean is
`m_j = sum_i(I_i*o_ij)/sum_i(o_ij)` with `o_ij` the overlap of cell, zone and strip; coverage
`c_j` = fraction of the zone over the strip (an uncovered zone reads null); roll mean
`m_bar = sum(c_j*w_j*m_j)/sum(c_j*w_j)`; reading `u_j = m_j - m_bar`. Neighbour spreading
`r_j = (1 - 2s)*u_j + s*(u_{j-1} + u_{j+1})` is an interpretation of the vendor sentence
"max. 2 x 12.5 % force spreading to adjacent measurement zones" [SS-S29 VP; the vendor
algorithm was not read], **off by default** (`neighbour_spreading_fraction` 0). Each band of
`levels.with_feedback` is read in the zone holding its peak; it "would show" when the reading
reaches the threshold (`resolution_i_units` if supplied, else the tool's own 2 I-unit band
threshold) and "would probably not show" otherwise; a band below the threshold can still be on the
strip. Profiles read: the steady stripe profile, each cooling-zone event at its peak,
and the healthy header's nozzle-pattern ripple. The compliance-only and rigid levels are not
read.

**Dilution table** (always printed; zone mean of a band of peak 1): a top-hat of width `b`
reads `min(b, w)/w` centred in a zone and `min(b/2, w)/w` on a zone boundary; a Gaussian of
half-peak width `b` reads `(b/w)*k*erf(sqrt(ln 2)*w/b)` centred and
`(b/(2w))*k*erf(2*sqrt(ln 2)*w/b)` on a boundary, `k = sqrt(pi/(4 ln 2))`. For a 52 mm zone:
a 20 mm top-hat reads 0.3846 centred and 0.1923 on a boundary (25 I-units read 9.6 and 4.8; the
report's "about 10" [D]); a 20 mm Gaussian 0.4085 / 0.2047, 40 mm 0.7158 / 0.4085, 80 mm
0.9104 / 0.7158; a 26 mm zone reads a 20 mm Gaussian at 0.7158 / 0.4085. A narrow source matters:
a 20 mm band of 3.1 I-units centred in a 52 mm zone reads 1.2 (pinned by
`test_narrow_band_reads_a_fraction_of_its_peak`).

**Nozzle map.** From the width section's own geometry (`band_width.spray_layout`): the nozzles
inside each zone with their effective levels, nozzles per zone, zones without a nozzle and the
ratio of `width_model.cooling_zone_pitch_m` to the zone width. Cooling zones are built at the
shapemeter pitch and each spray is driven by its zone [SS-S31 EX, SS-S33 EX, SS-S34 EX]; the
tool has one header row and no controller.

**Battery-foil demo** (`measurement.shapemeter`: 24 synthetic zones of 52 mm on the mill
centre line, edges 0.126-1.374 m over the 0.15-1.35 m strip, the two end zones 54 % covered;
each zone holds exactly one nozzle at its centre, zone j nozzle j + 2). Steady profile: the
loose band of 25.09 I-units at 0.6225 m (half-peak width 160 mm) reads 24.49 in zone 9, 97.6 %
of its peak, so the demo's thermal stripe is wide enough for a 52 mm shapemeter; zones 7-11
read 6.60, 20.45, 24.49, 20.45, 6.60; the tight edges -5.18 and -5.22 read -5.18 and -5.21. With
spreading 0.125 zone 9 would read 23.48 (93.6 %). The 20 s valve event at its peak: 21.01
I-units read 19.33 in zone 16; its two tight side bands (-3.51) read -1.83, below the 2 I-unit
threshold, so the result carries `MODEL_BAND_BELOW_SHAPEMETER_THRESHOLD`. The nozzle-pattern
ripple of the healthy header (3.14 I-units peak) reads at most 0.53: a pattern at the nozzle
pitch is averaged out by zones of the same pitch. The 98 % of the demo stripe must not be read
as "dilution never matters": it matters for narrow sources (ground marks, friction stripes),
see the dilution table.

Not modelled: roll wrap, measurement noise, calibration, temperature compensation, shapemeter
dynamics and filters, the stress evolution between bite and shapemeter [SS-S22 EX], the stress
relief of a buckled band, vendor edge rules, any controller.

The thickness gauge of the same `measurement` section (the transverse side: what a gauge keeps
of a mark pitch) is described in section 11.6.

### 7.7 Strip temperature across the width

SPEC17 package 6 (gap rows A1, G6; `strip_shape.thermal_flatness_term`,
`band_width.strip_temperature_section`). A strip fibre hotter than its neighbours at the
shapemeter is longer by `alpha*dT`: it reads loose in the mill and the difference disappears
when the coil cools [TM-LA13 EX; for steel 1 C = 1.2 I-units, TM-LA30 EX; SS-S40 VP]. With the
optional `width_model.strip_temperature` (a measured or assumed scan across the width; **the
profile is supplied, not computed**: the per-width heat balance that would compute it needs the
heat split, gap A3, Phase 1) the result gains `width.strip_temperature`.

Formula [TM report gap A1]: `eps_T(z) = alpha*(T(z) - mean(T))` (arithmetic mean over the strip
samples), `I_T = 1e5*eps_T`. The default `alpha = 23.6e-6 /K` is a textbook value used by the
gap reports and tagged from memory there [M]; it is used with the flag
`STRIP_EXPANSION_COEFFICIENT_FROM_MEMORY_DEFAULT` unless `expansion_coefficient_per_k` is
supplied. That gives 2.36, about 2.4, I-units per kelvin [computed], above the tool's 2 I-unit
band threshold. The scan is interpolated linearly onto the strip samples of the steady shape;
outside its range the end value is held (`scan_coverage.extrapolated_width_m`, flag
`STRIP_TEMPERATURE_SCAN_DOES_NOT_COVER_STRIP` when that exceeds one grid cell).

Which profile means what [D, re-derived in SPEC17]: with `eps_m` the model's mechanical
elongation (what the roll gap printed, referred to a uniform temperature), the stress a
shapemeter senses in the hot strip follows `eps_m + eps_T`; after the coil has cooled to a
uniform temperature only `eps_m` is left. The model has no flatness controller, so:

| profile | elongation | meaning |
|---|---|---|
| `mechanical` | `eps_m` | the model's flatness as it is today (`width.shape.steady`, with feedback) |
| `as_measured_hot` | `eps_m + eps_T` | what a shapemeter without temperature compensation senses; also the strip in the mill and a sample released while hot |
| `after_cooling` | `eps_m` | equal to `mechanical` (no controller in the model); listed so that the reader sees it |
| `after_cooling_if_hot_reading_held_flat` | `-eps_T` | BOUNDING CASE only: if a flatness control had removed everything the hot shapemeter showed, the cold strip would carry the negative of the thermal term (a hot fibre becomes tight); it needs the controller of G5 to be more than a bound |

Each profile is evaluated by `flatness_from_elongation` (bands, in-mill state, state after
release). `state_changes` compares every band of `mechanical` and `as_measured_hot` with the
band of the other at its peak (flag `STRIP_TEMPERATURE_CHANGES_A_BAND_STATE`). The term is
reported beside the width section: it is not added to `width.shape.steady`, the onsets, the
gauge trend or any evidence item, so no latent / manifest verdict and no score moves. Without a
mechanical profile the hot profile is the thermal term alone (flag
`STRIP_TEMPERATURE_TERM_WITHOUT_MECHANICAL_PROFILE`). The shapemeter of section 7.6 also reads
`steady_as_measured_hot`; with `measurement.shapemeter.temperature_compensated: true` that
profile is labelled "before the shapemeter's own temperature compensation; a compensated system
shows the mechanical profile" (flag `SHAPEMETER_TEMPERATURE_COMPENSATED`).

**Battery-foil demo** (synthetic scan, marked so in its provenance and notes: +3 K at the partly
blocked nozzle, a Gaussian of 0.10 m half-peak width at 0.6225 m on 353.15 K, 25 points at
50 mm pitch; an assumption, not a model output). Mean 353.416 K, largest deviation 2.33 K;
thermal term +5.50 / -0.63 I-units (alone: one loose band 0.560-0.685 m, peak 5.50 at
0.6025 m, latent in the mill, manifest after release). `mechanical` equals the steady profile
(peak 25.09 I-units at 0.6225 m, latent / manifest after release). `as_measured_hot`: 30.47
I-units at 0.6175 m (band 0.495-0.745 m), latent / manifest after release, tight edges -5.81
and -5.85; no band state changes. Bounding case: one tight band of -5.50 I-units, latent, flat
after release. A 24-zone shapemeter reads 29.81 I-units hot in zone 9 against 24.49 for the
mechanical profile. The report's warning: flatness measured hot and after cooling differ by
5.5 I-units at 602.5 mm.

Limits: the temperature profile is an input; the thermal strain is not fed back into the bite
or the exit-tension feedback; where the mechanical profile was saturation-scaled the sum is
indicative; the temperature at the shapemeter is taken equal to the scan; the after-cooling
profile assumes no creep or set in the coil (A8); no target-curve offset [TM-LA30], no
controller, no coil cooling model.

### 7.8 A friction or oil-film stripe as a band source

SPEC17 package 7 (gap BT-G4, screening version; `strip_shape.transfer_force_profile`,
`band_width.friction_stripes_section`). The roll bump is the only band source of the shape
chain. The bite report argues that a local difference of friction at one width position
(roughness, roll coating, oil supply or oil temperature) acts like a roll bump, because the
load depends on friction with an exponent of about 2 to 2.6 [derived, slope read by eye from
BT-S1 Fig. 6a], and that it "grows as gauge falls" [BT-S1 FT, BT-S3 EX; mechanism derived].
The full model needs BT-G1 and BT-G3; this is the screening version from the existing bites.

Transfer [D, re-derived in SPEC17]: a local change of roll force per width at an unchanged gap,
`dp0'(z) = M_mu*dmu(z)` with `M_mu = (dF/dmu)/width` of the pass's bite (central difference
+-2 %, `band_process.friction_force_sensitivity`), is answered by the strip with
`-Q_eff*dh`; both rolls indent under the net force, so per Fourier component
`dh_k = G(lam_k)*dp0'_k`, `G = 2*C/(1 + 2*C*Q_eff)`, with the compliance `C`, the clamps and
`Q_eff` of the roll-bump transfer (section 7.2). More friction makes the strip locally thicker,
the fibre shorter: tight. With the feedback dominant the elongation tends to
`-dp0'/(N_x'*E_strip)`, independent of gauge. The elongation and I-units follow as in the
shape chain; the band-wise saturation is not applied (flag
`FRICTION_STRIPE_LINEAR_FEEDBACK_NOT_SATURATED` when a supplied stripe buckles in the mill).

With the optional `width_model.friction_stripe_screen` the result gains
`width.friction_stripes`: per pass the load exponent `M_mu*mu/(F/width)` and the I-units at the
centre of a 1 % friction stripe (Gaussian, half-peak width 0.1 m by default) with the
exit-tension feedback and compliance only (both levels always together), the trend text, the
sign note and each supplied stripe with its band states. The battery-foil demo carries an empty
screen (no stripe; the table only):

| pass | exit gauge [um] | F/w [N/m] | load exponent | I per +1 %, with feedback | compliance only |
|---|---|---|---|---|---|
| S1 | 135 | 709291 | 0.637 | -4.13 | -54.6 |
| S2 | 85 | 612275 | 0.666 | -3.01 | -78.0 |
| S3 | 50 | 736445 | 1.194 | -4.44 | -235.2 |
| F1 (case pass) | 30 | 958605 | 1.609 | -3.15 | -392.0 |
| ALT1 | 25 | 1487662 | 1.917 | -3.47 | -596.6 |
| F2 | 18 | 1536047 | 2.159 | -2.74 | -566.1 |
| ALT2 (not credible, excluded from the trend) | 12 | 6187753 | 6.870 | -2.29 | -871.4 |

**The finding, reported by the tool:** the bite report's "grows as gauge falls" holds for the
load exponent (0.64 to 2.16, rising on every credible pass) and for the compliance-only level
(55 to 566 I-units per 1 %; along the plant's route S1-S3, F1, F2 it rises on every pass, and
across the two routes it is not monotonic because ALT1 at 25 um gives 597), and it does NOT hold
with the exit-tension feedback (2.7 to 4.4 I-units per 1 %, no trend). The trend text says
so and ends: "Whether a friction stripe grows as gauge falls therefore depends on the
exit-tension feedback, the least supported element of the shape chain." Case pass: about
0.64 % of friction difference reaches the 2 I-unit threshold with the feedback; the feedback
limit is -3.49 I-units per 1 %. A supplied stripe of -10 % friction (half-peak width 60 mm at
0.988 m) on the case pass gives a thickness change of -78.7 nm and a loose band 0.935-1.04 m of
+32.9 I-units, latent in the mill and manifest after release; +10 % gives -32.7, tight, latent,
flat after release (`tests/test_band_friction_stripes.py`).

Sign: a locally higher friction makes the strip locally thicker and the fibre tight; a locally
lower friction makes it loose. For a hot roll stripe the film path (thinner film, more friction)
acts against the roll-growth path (larger roll, thinner strip). With
`width_model.local_coupling` the model gives the film, flow-stress and strip-temperature terms
of a hot roll stripe beside the roll-growth term, each on its own and summed, with two inlet
weights (section 7.11, second part); their sign rests on an assumed inlet weight. With `tribology` a separate, flagged block (`PLACEHOLDER_FRICTION_CLOSURE_NOT_FITTED`)
converts the placeholder closure's slope into a friction change per kelvin of oil temperature
(`dmu/dLambda*Lambda*(-beta)`: +3.2e-4, about 1.1 % of the friction 0.03 at the case pass) and
per +10 % roll roughness; the closure's slope is not supported by data (X22), so these are
orders of magnitude only.

What it rests on: `dF/dmu` of a constant-friction bite, at foil gauge the experimental mattress
bite, which returns 0.42 of the reference load on the one published benchmark (section 10.2);
an exit-tension feedback that published mill models use in this form [P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19, on entry and exit; P3-MAS83 FT flow chart]; none of them validates its size for a narrow band at foil gauge, and P3-ZHA23 [EX] names the assumption that the stress at the bite exit equals the far-field stress, which the kernel removes
(SPEC23 package 3; formerly "neither supported nor contradicted", X17); friction uniform
through the bite, no film model across the width, no starvation (BT-G12), no coupling to the
roll temperature (A2). No evidence item: `heat_streak_or_film_variation` gets no model item from
this screen (SPEC17 open decision 3); the supplied stripes are also read by the shapemeter
(section 7.6) as `friction_stripe_<k>`. The screen derives its perturbed bites in a cache of its
own, so the result's `bite_derivations` count is unchanged.

### 7.9 A measured roll profile

SPEC17 package 8 (gap G13; `band_width.roll_profile_section`). Grinding residuals and local
wear are narrow diameter deviations that transfer like thermal stripes and that bending cannot
remove [SS-S3 FT, model output; SS-S72 EX]. With the optional `width_model.roll_ground_profile`
a measured profile goes through the existing transfer (`shape_levels`, the same function as the
steady thermal stripe; `transfer_radius_profile` is unchanged) and the result gains
`width.roll_profile`.

How to enter a grinder report: give the RADIUS deviation (half of a diameter deviation) from
the intended ground shape, positive where the roll is larger, at `positions_m` measured from the
barrel end where the spray header starts (the width section's barrel coordinate);
`detrend_order` (default 4 since SPEC20; 2 before) removes the crown or camber by a polynomial over the strip, which
belongs to the crown model and is only reported (`removed_polynomial_m`, drawn in the report);
use `null` to keep the whole profile, a higher order only for a wavy roll. `rolls_carrying` is
1 for a profile of one roll, 2 when both work rolls carry it.

The profile is interpolated onto the width grid (end values held), de-trended by
`roll_thermal.local_stripes`, and the local deviation gives the three levels (rigid bound,
compliance only, with exit-tension feedback), the stripe table with states and onsets, the
combination with the thermal stripes of the same roll, the observed-position match (information
only) and a stiffness indicator: the strip foundation modulus `(F/width)/(h_entry - h_exit)`
(Patel's `kf1` as the report restates it [SS-S3 FT]) against the roll term `1/(2*C(lam))` at
twice the half-peak width of the largest stripe (the project's analogue, not Patel's `kf2`,
whose definition was not recorded), with the published ratios (thin aluminium 0.236 mm: 176 /
57.8 kN/mm2, ratio 3.04; thin stainless: ratio 28, transfer almost negligible; model output).

**De-trending order (SPEC20).** A polynomial of order 2 removes a parabolic crown only. On a
cosine-ground roll (80 um crown on diameter, 70 degree half angle) it leaves a W-shaped residual
of 0.68 um peak to peak on radius, order 4 under 0.02 um [computed, curve form assumed; the
unit test reproduces 0.660 um and 0.006 um on a 1.7 m barrel with the strip over 0.79 of it]:
larger than the 0.3 um bump below. The default is therefore 4, and the section always reports
`detrend_sensitivity`: the bands with order 2 and with order 4, the largest difference of the
local deviation and `bands_depend_on_order`; when the bands differ (by position within the
position tolerance, or by state) the flag `ROLL_PROFILE_BANDS_DEPEND_ON_DETREND_ORDER` is set and
the report says: subtract the grinder's target curve before entering the profile, or state the
curve. **Grid (SPEC20).** A 21-station grinder report has stations 70-100 mm apart on a foil
barrel [RG16 VP, computed]; `grid` reports the largest station spacing inside the strip and the
smallest resolvable width (two samples per feature [D]), and the flag
`ROLL_PROFILE_GRID_TOO_COARSE` is set when that exceeds the observed band width, or 30 mm when
none is given (the narrow stripe of this worked case [D]): "this profile cannot show a mark
narrower than X mm; a missing band here does not mean the roll has none". No band computation
changes with the grid.

**Worked case** (`tests/test_band_roll_profile.py` keeps the 2 um crown and order 2; no demo
carries a profile): a hand profile on the battery-foil mill with an example crown of 40 um on
radius (an example from plant-level sources that cannot be defended as a default; report
section 2.2), a 0.3 um bump of 20 mm half-peak width at 0.50 m and a -0.2 um dip of 30 mm at
0.95 m, 10 mm stations, one roll, with the committed demo's shape parameters [run].
`detrend_order: 2`: the local deviation peaks at +0.258 um at 0.5025 m (half-peak width
22.7 mm) and -0.182 um at 0.9475 m; with feedback a loose band of +3.13 I-units at 0.5025 m
(latent in the mill, manifest after release) and a tight one of -2.04 at 0.9475 m (latent, flat
after release); compliance only 361 I-units, rigid bound 861. `detrend_order: 4` (the default):
+0.243 um and -0.169 um; one loose band of +2.98 I-units at 0.5025 m (latent / manifest after
release), the dip now below the reporting threshold; compliance only 341, rigid bound 811. The
two orders differ in the local deviation by up to 0.038 um, the dip's band depends on the order
and the flag is set: the parabolic crown is removed by either order, the order-4 polynomial also
takes part of the narrow dip. The 10 mm grid resolves 20 mm (no grid flag). With order 2 (the
2 um crown of the test case gives the same local deviation to 0.1 nm): **a shapemeter of 23
zones of 52 mm reads 1.18 (38 % of the peak) and -1.10 (54 %): both below 2 I-units, so the shapemeter would
probably not show a band that is there** (section 7.6; this is the narrow-band case where zone
dilution matters). Stiffness indicator: strip foundation 47.9 kN/mm2 against a roll term of
62.1 kN/mm2 at 45 mm (ratio 0.77).

Limits: one roll's ground shape, measured cold and off the mill; marks narrower than about two
grid cells or than 4a are smoothed; no wear growth during the campaign; no barrel-position
modulation by roll bending (G1). `roll_surface_band` and `grinding_feed_marks` stay rule-based
and do not read the section; it is never evidence. A report taken on a roll not thermally
settled carries a thermal profile of the size of the grinding tolerance: 3.3 um per K on a
280 mm roll [computed; rest time about a day, RG5]; grinder gauges measure diameter, so
deviations are halved for the radius input.

### 7.10 Roll surface within one revolution

The roll model of 7.1 is a circumferential mean: the temperature the oil and the strip see at
the bite is the surface value after the last spray, not the mean (gap rows A4, G8). With
`width_model.circumferential_layout` (null by default; no demo has one, because no plant value
of the angles exists) `width.roll_surface_cycle` adds a periodic surface layer per axial
station (`physicroll/roll_skin.py`) [D, re-derived in SPEC18; the reports name a Fourier method
and a "phase shift" method without equations]: one-dimensional conduction under the surface,
curvature neglected, the deep boundary at `D = 6*sqrt(a*t_rev)` held at the steady
circumferential-mean temperature; the revolution `t_rev = 2*pi*R/V_r` is a sequence of arcs:
the bite (the roll's share of the bite heat over the contact length, no cooling), the spray
arcs (coefficient `background + spray_mean_htc*weight*2*pi/phi`, so that its angular mean is
the mean model's), an optional backup-roll contact (entered conductance and backup
temperature) and air (background coefficient). 24 geometric cells, backward Euler, at least 8
steps per arc, revolutions marched until the history changes by less than 1e-3 K. The scheme
is linear, so per station `T_s - T_c = q_b*A + (T_D - T_c)*B` (+ the backup term), with `A`
and `B` computed for 9 spray weights and interpolated [D].

**Layout input.** `{"spray_arcs": [{"start_rad", "arc_rad"}], "backup_contact": null | {...},
"provenance"}`: angles in the direction of rotation measured from the bite exit; 1 to 6 spray
arcs, sorted, overlapping neither each other, the backup contact nor the bite (the bite's arc
is the case-pass contact length over the radius); a region crossing the bite or one revolution
is rejected with a message naming the two regions; when `spray_wetted_arc_rad` is entered the
spray arcs must add up to it. The result tabulates the layout used (`layout_used`) and the
report draws the three cycles against the angle.

**Checks** (`tests/test_roll_skin.py`; k 40 W/mK, `rho*c` 7850*470, R 0.135 m, 10 m/s:
`t_rev` 0.0848230 s, `e` 12148.25, skin depth 0.5410 mm): a flux `q1*cos(omega*t)` gives the
half-space amplitude `q1/(e*sqrt(omega))` = 0.95643 K for 1e5 W/m2 to 0.13 % with a lag of
45.2 degrees; a constant flux 1e7 W/m2 for 0.2 ms raises the surface by 13.154 K against the
exact 13.136 K (13.136 with 48 cells); after a step in `h` the surface covers 0.57264 of its
change at `t* = k*rho*c/h^2` (12.766 s at 3400 W/m2K) against the exact 0.5724. Cycle with a
2 mm bite at 1e7 W/m2, one spray arc from 90 to 150 degrees at 20450 W/m2K, background 50,
coolant 313.15 K, deep 330 K: 327.154 K before the bite, 340.545 K after it, lowest 325.05 K,
mean 327.06 K, mean flux -20533 W/m2 (the deep flux within 0.74 %), 60 revolutions; mean
coefficient 3450 W/m2K, effective `<h*(T_s - T_c)>/(<T_s> - T_c)` 3171.2 W/m2K, ratio 0.919:
**the circumferential-mean model over-states the cooling of this layout by 8 %**.
Superposition: `313.15 + 0.713895*16.85 + 1.966099 = 327.145 K` (converged cycle 327.145 K).
With sprays all round, averaged over a nozzle pitch, the layer mean equals the mean model
within 1 % of the surface excess in the strip interior (pointwise up to 0.4 K at the nozzle
scale and 0.5 K at the strip edges: the layer has no axial conduction).

**What it says about X3 and the "20 s" question.** The bias of the mean coefficient
(`mean_coefficient_ratio`, flag `CIRCUMFERENTIAL_MEAN_COEFFICIENT_BIASED` beyond 5 %) is the
error of the circumferential averaging for a given layout; the bulk model is not corrected with
it. The section's `time_scales` are the model's own three: one revolution (`per_revolution_s`,
the skin cycle), the surface film `k*rho*c/h_mean^2` (`surface_film_s`, a step in the spray
coefficient reaches 0.57 of its surface change) and the roll body `rho*c*R/(2*h_mean)`
(`bulk_s`), each event's duration divided by each. The published "three thermal effects" have
no numbers in the abstract read [TM-LA9 AB]. For the demos' own inputs the surface-film scale
of this model is **15.9 s** (lengthwise demo, `h_mean` 3050 W/m2K; body 121 s, revolution
0.11 s) and **12.4 s** (battery demo, 3450 W/m2K; body 72 s, revolution 0.078 s) [run, with a
scratch layout]: of the order of the plant's 20 s, as a comparison, not an explanation; the
emulation of the plant's step test that could support a claim (A6) is not built.

The case pass's computed heat partition (8.2) takes its roll entry temperature from the cycle
at the strip centre when the section exists (one pass, no iteration; flag
`ROLL_ENTRY_TEMPERATURE_FROM_SURFACE_CYCLE`; reported values only). Nothing else uses the
cycle: not the bulk, the stripes, the shape, the viscosity, the film or the flow stress. Cost:
about 2.0 s (lengthwise demo) and 1.6 s (battery demo) per diagnosis with a layout; nothing
without one.

### 7.11 What a hot roll stripe does besides growing the roll: local state

SPEC19 package 1 (gap rows A2 inputs, BT-G12, A1 / G6 computed; `physicroll/band_local.py`).
A roll stripe that is hotter than its neighbours does more than grow the roll: the oil at that
width position is warmer and thinner, the film and the friction change, the metal is softer,
and the strip leaves the bite hotter. SPEC18 built the single-station pieces (viscosity law,
friction closure, heat partition, roll surface cycle); with the optional
`width_model.local_coupling` the result gains `width.local_state`, which evaluates them at every
strip sample of the steady thermal grid. **It makes no band** (SPEC19 package 2 turns the
changes into I-units) and feeds nothing back into the bite, the heat row or the roll
temperature.

**Difference method.** Every quantity of the steady local state and the steady local sources is
relative to a healthy, fully supplied header at the same pass (a uniform lane at the smooth film
of the pass), as the radius stripes are (section 7.1): a healthy header gives zero everywhere, and
the levels (the pass friction, the inlet temperature, the film of the friction row) stay those of
the pass. These are not changes from the case's starting state: a lane already starved at the
start shows its starvation here. `band_local.local_changes` takes temperature differences from the
healthy-header reference; where the local terms are turned into a change over time (valve
events, the zone step test) both states are evaluated against that reference and subtracted
(`band_local.change_between`: the start at `d0` = starting surface minus healthy surface, the
later state at `d0 + dT`), because the film response is non-linear in temperature; a change of
nothing reads zero. The flatness loop reads deviations from the healthy, fully supplied header,
as its mechanical reading does, so its local terms take the surface minus the healthy surface.

The nine formulas, per strip sample `z` (`ref` = healthy header):

| # | formula | tag |
|---|---|---|
| 1 | `dT_r = T_r,actual - T_r,healthy`: the roll surface the bite meets, from `width.roll_surface_cycle` (bite entry minus the new `healthy_bite_entry_temperature_k`, same unit solutions) when a layout is entered, else the circumferential-mean surface (flag `LOCAL_STATE_FROM_CIRCUMFERENTIAL_MEAN_SURFACE_TEMPERATURE`) | [D, SPEC19] |
| 2 | `T_in = tribology.inlet_temperature_k + w_in*dT_r` | `w_in` [D, SPEC19: analyst choice] |
| 3 | `v = eta0(T_in)/eta0(T_in,ref)` with the oil's temperature law (exponential or table) | SPEC18 |
| 4 | `h_s = h_s,ref*v`, `Lambda_s = Lambda_ref*v` (the inlet film is proportional to `eta0`) | [BT-S9 EX eq. 4.1 as coded] |
| 5 | `h_sup = Q*capture*weight/(pitch*u_bar)`, `u_bar = (V_r + u_entry)/2`; `h = min(h_s, h_sup)`, `Lambda = Lambda_s*h/h_s`, starved where `h_sup < h_s` | [D, re-derived in SPEC19: volume balance] |
| 6 | `dmu = mu_cl(Lambda) - mu_cl(Lambda_ref)` with the case's closure (placeholder or load sharing); `Lambda <= 0` evaluated at 1e-6 | closure as section 8.1 |
| 7 | `dY_rel = -c_T*dT_b`, `dT_b = 0.5*eta_x*dT_r` | form: gap A2; mid-bite temperature as SPEC18 |
| 8 | `eta_x = T_x(T_r0 + 1 K) - T_x(T_r0)` from the case pass's heat partition (section 8.2); exact, the model is linear in `T_r0` | [D, SPEC19] |
| 9 | `dT_x = eta_x*dT_r`, `T_x = T_x,ref + dT_x` (`T_x,ref` the pass heating exit temperature); the change of friction heat with `dmu` is left out (second order) | [D, SPEC19] |

**The inlet weight is an assumption.** The film forms between the roll and the strip; the strip
enters at one temperature across the width, so `w_in = 0.5` is the mean of the two surfaces and
`w_in = 1` is the bound the bite report uses ("a roll surface that is locally hotter thins the
film at once", gap BT-G4 [derived]). Nobody has measured the oil temperature at the inlet
across the width; package 2 always evaluates 0, the entered value and 1.

**Oil supply (BT-G12) is a volume balance, not a starvation model.** Oil arriving per unit
barrel length `q' = Q*capture*weight/pitch` (`weight` the FLOW profile of the header, linear in the nozzle level, `SprayHeader.flow_profile`: the cooling exponent `htc_flow_exponent` does not apply to the oil volume; before review round 10 it did, and exponent 0.5 at all levels 0.25 doubled every supplied film) cannot form a film thicker than `q'/u_bar`. On the
battery-foil demo (10 l/min per nozzle, assumed) a healthy nozzle delivers a film of 3.42e-4 m,
3602 times the smooth inlet film (95.0 nm): a nozzle is a film band by supply only when its
level falls below 2.78e-4, that is when it is practically dry; the weak nozzle at 0.45 is not
starved (2.62e-4 m supplied under it). A fully blocked nozzle gives zero supplied film because
the model has no spreading or carry-over (flag
`ZERO_OIL_SUPPLY_UNDER_BLOCKED_NOZZLE_NO_SPREADING_MODEL`); no inlet meniscus position is
computed. So gap BT-G12 reduces to a flag (SPEC19 finding 9).

**Strip temperature (A1 computed).** `strip_exit_temperature_k` across the width goes through
the strip-temperature term of section 7.7 (`thermal_flatness`, about 2.4 I-units per K); the
supplied-scan section `width.strip_temperature` is not changed or replaced.

**Battery-foil demo** (synthetic `local_coupling`: weight 0.5, softening 0.15 %/K from the
1100-H18 strengths at 20 and 100 C [PT-T31, PT-T39; coefficient derived], 10 l/min per nozzle
assumed; no circumferential layout, so the circumferential-mean surface is used): the largest
`dT_r` is 2.358 K at 0.6225 m (the weak nozzle). There the inlet oil is 1.179 K warmer, the
viscosity ratio 0.982469, the film ratio 0.373409 (from 0.380072), the friction 3.7487e-4
higher (1.25 % of the pass friction 0.03, placeholder closure, flag
`LOCAL_FRICTION_FROM_PLACEHOLDER_CLOSURE_SLOPE`), the flow stress 0.149 % lower; the
strip-to-roll coupling is 0.8442 (contact time 0.218 ms, `C_s` 43.4 J/m2K, film conductance
1.37e6 W/m2K) and the strip leaves 1.991 K hotter (335.42 K against 333.43 K). The
strip-temperature term of this computed profile peaks at 4.06 I-units at 0.6225 m (mean
removed; -0.64 elsewhere). Planner's prototype (s25/local.py, eta.py): 2.358 K, 0.982470,
0.373410, +3.748e-4, 0.844, -1.49e-3; with weight 1.0 the ratio is 0.965246 and the friction
change +7.45e-4 (both reproduced in `tests/test_band_local.py`). Lengthwise demo (not carried by its scenario; run with a
scratch key): 1.664 K at 0.6675 m, coupling 0.510. Cost: about 0.06 s per diagnosis.

Limits: differences from the healthy header only; the inlet weight is an assumption; one-way
(the local force, slip and heat changes do not return to the roll temperature: loop I1 stays
open); friction heat change left out; no lateral spreading or carry-over of oil; roughness
uniform across the barrel (a rougher or coated zone is entered through the friction stripe
screen of section 7.8); the strip entry temperature is uniform. Flags (also on the top-level
list): `LOCAL_STATE_COMPUTED`, `LOCAL_STATE_FROM_CIRCUMFERENTIAL_MEAN_SURFACE_TEMPERATURE`,
`LOCAL_FRICTION_FROM_PLACEHOLDER_CLOSURE_SLOPE`, `OIL_SUPPLY_BELOW_SMOOTH_FILM` (a starved
station under a nozzle whose level is above 0), `ZERO_OIL_SUPPLY_UNDER_BLOCKED_NOZZLE_NO_SPREADING_MODEL`,
`LOCAL_FRICTION_CHANGE_ABOVE_20_PERCENT_LINEAR_SOURCE_INDICATIVE`.

**Second part: the local sources as a band** (SPEC19 package 2; gap rows A2, BT-G4 in full,
I2; `band_local.source_terms`, `width.local_sources`). The film and flow-stress changes act as
a local change of roll force per width at an unchanged gap, transferred as in section 7.8
[D, re-derived in SPEC17]:

```
dp0'_film(z) = M_mu*dmu(z),   dp0'_flow(z) = M_Y*Y_pass*dY_rel(z)       M = (dF/dX)/width
dh_X,k = G(lam_k)*dp0'_X,k,   G = 2*C/(1 + 2*C*Q_eff)                   (with the feedback)
I_X = 1e5*(eps_X - mean),     eps_X = -xi*dh_X/h_exit                    (flat entry)
I_T = thermal_flatness_term(z, T_x)                                     (first part)
I_roll = width.shape.steady.i_units_linear_feedback                      (before saturation)
mechanical_net = I_roll + I_film + I_flow       (what stays after the coil has cooled)
as_measured_hot = mechanical_net + I_T          (a shapemeter without temperature compensation)
```

`M_mu` and `M_Y` come from the case-pass bite: central differences of its model (+-2 % friction,
+-0.5 % flow stress) in the friction screen's own bite cache, or the analytic derivatives of the
reduced half-space bite (`bite_extras`) when that is the operating bite; the section names the
model (`sensitivities.sensitivity_bite_model`). Every term is reported **separately**, with what
it rests on (`terms_rest_on`) and the time scale it follows (`time_scales`: roll growth the roll
body, `bulk_s`; film, flow stress and strip temperature the roll surface, `surface_film_s`, both
from `roll_skin.time_scales`), and at both transfer levels (with the exit-tension feedback,
used in the sums, and compliance only). The sums are never printed alone: every band row and
event row carries the net at the inlet weights 0, entered and 1 with their sign words (`LOOSE`
/ `TIGHT` at +-2 I-units, else `BELOW_REPORTING_THRESHOLD`), `sign_depends_on_inlet_weight`,
the size of the mechanical terms against the net, and a `net_text` sentence. A term that cannot
be evaluated (no softening coefficient, no strip-to-roll coupling) counts as zero, is named in
`missing_terms`, and the sentence says "the net is incomplete" (flag
`LOCAL_NET_INCOMPLETE_TERM_MISSING`, added beside the brief's flags). Two profiles go to the
shapemeter (`local_mechanical_net`, `local_as_measured_hot`).

Battery-foil demo (regenerated artifact; `M_mu` 5.1403e7 N/m, `M_Y` 0.011165 m, load
exponents 1.609 in friction and 2.038 in flow stress, experimental mattress bite):

| I-units at the band of 0.6225 m | roll growth | film (w 0.5 / 1.0) | flow stress | strip temperature | mechanical net (w 0.5 / 1.0) | as measured hot |
|---|---|---|---|---|---|---|
| steady stripe, `dT_r` 2.36 K | +25.1 | -3.7 / -7.5 | +0.57 | +4.1 | +21.9 / +18.2 | +26.0 |
| 20 s after zone 18-19 closes, `dT_r` 6.47 K | +18.0 | -10.0 / -19.7 | +1.5 | +11.0 | +9.5 / -0.2 | +20.5 |
| planner (peak estimates, SPEC19), steady | +25.1 | -4.3 / -8.6 | +0.7 | +4.7 | +21.5 / +17.2 | +26.2 |
| planner, 20 s | +19.2 | -11.5 / -22.6 | +1.8 | +12.5 | +9.5 / -1.6 | +22.0 |

The planner used one transfer gain at the stripe's dominant wavelength and no mean removal;
the implementation works on whole profiles with the mean removed (the strip term's background
is -0.64 I-units), and its flow-stress term uses formula 7 (`0.5*eta_x*dT_r`, 0.42 of `dT_r`)
where the prototype took half of `dT_r`. Compliance only, the steady film term is -463 I-units
(planner about -590). **Read the signs, not the digits.** Roll growth makes the strip thinner
and the fibre loose; a thinner oil film raises friction and force, makes the strip thicker and
the fibre tight; softer metal lowers the force and makes it loose; a hotter fibre reads loose
while hot and that part is gone after cooling. In the steady state the net is loose with
either weight. Twenty seconds after a zone closes the surface under it is 6.5 K hotter; the
film term then nearly cancels the roll path at weight 1, and the mechanical net is +9.5 or
-0.2: its sign in the first tens of seconds depends on an input nobody has measured (SPEC19
finding 7; flag `LOCAL_NET_SIGN_DEPENDS_ON_INLET_WEIGHT`). All of it rests on the exit-tension
feedback, which an independent check does not confirm at foil gauge (SPEC19 package 8), and on
the friction-closure slope of X22. No evidence item reads these terms (open decision 2); the
steady shape, the band states, the onsets, the gauge trend and every score are unchanged.
Flags: `LOCAL_SOURCES_COMPUTED`, `LOCAL_NET_SIGN_DEPENDS_ON_INLET_WEIGHT`,
`LOCAL_SOURCES_REVERSE_A_BAND` (a roll-growth band whose net has the other sign or falls below
the threshold), `LOCAL_SOURCES_SUMMED_ON_LINEAR_PROFILE_SATURATION_NOT_APPLIED`,
`LOCAL_NET_INCOMPLETE_TERM_MISSING`. No published case of a film or flow-stress band exists
(benchmarks `NOT_ENCODED` `A2-LOCAL-SOURCES`).

**The oil-supply bound by header type (SPEC23 package 9, register L-FRIC-10).** A single-row
header cannot say whether oil keeps arriving on a lane whose zone closes: every event reports both
bounds as before (the supply held as before the event, the supply following the valves), the
step test and the loop use `event_oil_supply` (default `held`), and nothing else changes. With
`width_model.spray_rows` the header says it: the rows that stay on (`stays_on_when_zone_closes`,
by default the basic rows; every published description that separates the functions keeps a
basic or lubrication flow on over the strip width and switches only the selective rows
[P3-LEC VP; P3-WEN EX; P3-EP237 EX; P3-TUC EX], none for a named foil mill) keep supplying, the
switched rows stop. That is the steady supply of the header as entered, so when the rows that stay
on wet every strip cell the bound the result calls chosen by the header, and that the step test
and the loop use by default, is the supply following the valves (`oil_supply_bound` of each
event: `chosen: "follows_valves"`, `chosen_by: "header"`, basis "the entered rows say which keep
supplying when a zone closes (steady supply, no carry-over)"; flag
`OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON`: "The oil that reaches a lane when a zone closes is taken
from the spray rows you entered: the rows that stay on keep supplying it."), and
`LOCAL_NET_SIGN_DEPENDS_ON_OIL_SUPPLY_BOUND` is not raised for that event. The keys keep their
meaning: the event's main values are the supply held as before the event, now labelled the
carry-over bound (oil already on the roll and strip), and `with_supply_following_valves` is the
chosen block. (SPEC23 first had the header choose `held`; the review changed it: `held` keeps the supply at 100 % and hides the oil of the selective rows that did close.) Per event
`oil_supply_bound` also gives `bounds` (`COINCIDE` when the rows still supplying cover the film's
need, the smooth film at the lane's temperature, on every strip lane at both snapshots, so the film
is starved in neither bound; else `DIFFER`) and `supply_to_need_ratio_at_worst_lane` with its
position. An entered `event_oil_supply` keeps precedence (`chosen_by: "entered"`). No choice is
made (`chosen` null, both bounds open, the reason in plain words) when no row stays on, when the
rows that stay on leave strip cells dry (a zone closing over them then starves its lane in the
following bound), or for an event that switches a nozzle of a row that stays on. On the short-roll
fixture (zone of nozzles 3 and 4 closed for 20 s, inlet weight 0.5; `tests/test_spray_rows.py`),
net 20 s after the switch:

| header, oil per nozzle | held (carry-over) | following the valves | taken | supply / need at the worst lane |
|---|---|---|---|---|
| single row, 3e-9 m3/s | +37.9 | +33.2 | both reported | - |
| basic 0.25 + selective, 3e-9 m3/s | +23.2 | +19.8 | following the valves | 0.029 (differ) |
| basic 0.25 + selective, 3e-8 m3/s | +21.4 | -9.29 | following the valves | 0.29 (differ, opposite signs) |
| basic 0.25 + selective, 2e-7 m3/s | +21.4 | +21.4 | following the valves | 1.95 (coincide) |

### 7.12 Flatness control loop (parts)

SPEC19 package 3 (gap row G5 core; `roll_thermal.ControlledRun`, `physicroll/flatness_control.py`).
Nothing in the diagnosis uses these parts yet; SPEC19 package 4 wires them into the width
section. **The control law is the tool's own** [D, SPEC19: analyst design]: the reports give the
structure of a flatness controller in words only (least squares on actuator influence vectors,
dead bands, valve minimum on / off times, a target curve [SS-S34 EX, SS-S33 EX, SS-S31 EX]) and
no law. What the loop does is therefore what this tool simulates, not what a vendor's system or
the plant's controller does.

**Thermal run with changing valves.** `ControlledRun(roll, header, base_segment, initial=...)`
steps the roll temperature field with the operators of `simulate`; `advance(levels, duration,
time_step)` may change the nozzle levels at every call. The first step after a change is the
start-up of `simulate` (two backward-Euler half steps), the others Peaceman-Rachford steps.
Driven with the levels of a list of segments it reproduces `simulate` bit for bit (the test asks
1e-12 K and m and the energy ledger to 1e-9). Cost on the battery-foil roll (300 x 16 cells):
about 1.9 ms per step, 0.11 s per simulated minute at 1 s steps [run], against 12 ms for each
call of `simulate`.

**Control law** (per control zone: a demand, a valve level, the time of its last change):

1. zone error `e = reading - target` (zones without strip left out);
2. supplied actuators (the interface for the bender and tilt of Phase 3): their least-squares
   part is removed, settings clipped to their limits; with `bending_from_roll_stack` the bender
   is one of them, computed from the roll stack (below);
3. the low-order part (order 2: mean, tilt, parabola) is removed "as if by ideal bending and
   tilt"; its coefficients are reported, never controlled;
4. correction `d = G*rho`, `G = (B^T W B + lam*I)^-1 B^T W` with the influence matrix `B` of
   the spray zones (one-sided difference of steady readings per unit level; the diagonal is
   negative: more cooling, smaller roll, tight fibre) and `lam = 0.01 x max diag(B^T W B)`;
5. dead band: a correction whose largest reading change is within the dead band is dropped;
6. demand `u* <- clip(u* - 0.1*d, lowest, highest level)`;
7. the valve takes the allowed level nearest the demand only if it is closer by more than 0.1 of
   the step between the levels and the valve has held its level for the minimum on time (after
   going up) or off time (after going down).

The three analyst constants (integral gain 0.1, hysteresis 0.1, regularisation 0.01) are
[D, SPEC19: analyst choice] and are named in the result's `basis`. The loop runs on a fixed
control interval over a fixed horizon (no adaptive step, no wall-clock limit) with an optional
transport delay and display filter; its status is `SETTLED` (no valve change in the last
window), `TRIMMING_WITHIN_BAND` (changes, but the largest residual there within 3 x the dead
band) or `NOT_SETTLED`, with the flags `CONTROL_INCREASES_RESIDUAL` and `CONTROL_ZONE_AT_LIMIT`.
A loop that does not settle is a result, never an error, and the dwell times bound the valve
changes by horizon / dwell per zone. On a synthetic first-order plant (four zones, diagonal
influence -10 I-units per unit level, time constant 20 s, a demand of 0.5) valves in 5 % steps
settle and two-level valves switch at the dwell bound without settling
(`tests/test_flatness_control.py`).

**In the engine (SPEC19 package 4).** With `width_model.flatness_control` (it needs
`measurement.shapemeter`) the result gains `width.flatness_control`: **what such a loop would do
with these settings on this model**, never what the plant's controller did. The plant: each
nozzle's effective level is its own level (weak and blocked nozzles stay so) times the valve
level of its control zone (default: groups of `cooling_zone_pitch_m/nozzle_pitch_m` adjacent
nozzles). The run starts at the steady state with every valve at `initial_level`; the flat
reference is the steady radius growth of a HEALTHY header at the same valve levels. The loop
reads the mechanical flatness by default: the linear exit-tension-feedback transfer of the
radius difference (no band-wise saturation), then the zone means, roll-mean removal and
neighbour spreading of the shapemeter operator of section 7.6, as one matrix (the transfer is
symmetric; the operator equals the direct route to 1e-9). With `include_local_sources` (needs
`local_coupling`) it reads as measured hot: plus the film and flow-stress terms and, unless the
shapemeter is temperature-compensated, the strip temperature term of section 7.11. The
influence matrix comes from steady solves (one per control zone); the thermal run is
`ControlledRun`. The section reports the status and its sentence, the valve changes in total
and per control zone, the history of the largest zone error, a valve map, up to four zone
histories, the zone outcomes (`REMOVED`, `REMAINS`, `MADE`: a band the switching itself makes,
above the 2 I-unit reporting threshold for more than 20 s [D, analyst choice; the literature
band life is 20-120 s], so a shapemeter would show it; `NONE`), for an unsettled loop an
estimate of the repeating pattern's period and amplitude and the sentence that its end state is
not the flatness the mill would have, the low-order part left to bending and tilt, and the
predicted valve events.

**Predicted events** are the intervals in which a control zone's valve is away from its initial
level, in the key names of `width_model.events` (`start_s`, `duration_s` — null when still open
at the horizon —, `nozzle_indices`, `level` = the time-weighted mean valve level). They are
predicted by the loop with the tool's own law, not a log; they never enter
`width.thermal_events` or any evidence item (open decision 3). To see the short-lived-band
analysis of one, copy it into `width_model.events` (with a duration).

| demo (full numerics) | valves | start: largest residual / reading [I] | status | valve changes | last change | last 300 s residual [I] | end reading [I] |
|---|---|---|---|---|---|---|---|
| battery-foil, 24 zones, 14 control zones | 5 % steps | 19.27 / 24.33 | `TRIMMING_WITHIN_BAND` | 89 | 1756 s | 2.39 - 4.60 | 79.3 |
| battery-foil | on / off | 19.27 / 24.33 | `NOT_SETTLED`, `CONTROL_INCREASES_RESIDUAL` | 425 | - | 9.3 - 35.5 | 71.0 |
| lengthwise (29 assumed zones of 52 mm), 16 control zones | 5 % steps | 39.02 / 47.97 | `TRIMMING_WITHIN_BAND` | 121 | 1738 s | 2.24 - 3.35 | 128.1 |
| lengthwise | on / off | 39.02 / 47.97 | `NOT_SETTLED`, `CONTROL_INCREASES_RESIDUAL` | 431 | - | 24.6 - 54.4 | 331.9 |

Findings (SPEC19 finding 1). **On / off valves do not settle on either demo**: hundreds of
switches in 1800 s and a zone error at the end larger than at the start; the control makes the
flatness worse. **Valves in 5 % steps reduce the zone error from about 19 (39) to 2-5 I-units
and keep trimming by single steps**: a quantisation limit cycle against a residual the zones
cannot reach (one weak nozzle inside a two-nozzle zone). The planner's prototype settled on the
battery-foil demo (65 changes, last at 1382 s, 2.46-2.56 I-units, end reading 59.07); it
weighted every covered zone equally and let the first valve change happen at once. The
engine's law weights the zones by their coverage (the two edge zones cover half their width)
and counts the initial level as set at time 0; with the prototype's choices the same code
reproduces the planner's numbers exactly (`tests/test_band_flatness_demos.py`). **Whether the
loop settles therefore depends on choices of the control law nobody has measured**: read the
status as a property of this law, not of the plant. In every run the low-order part grows
(battery-foil: edge minus centre -116 I-units at the end) because the mean cooling falls: that
part belongs to the bender and the tilt (Phase 3). The battery-foil run with the demo's 5 %
valves predicts 12 valve events and three zones where the switching itself makes a band for a
while (zones 1, 11 and 19). Benchmark `SS-V8-LOOP` records the end residual (3.25 I-units)
against a published control band of 6 I-units on another foil mill [SS-S31 EX; MEASUREMENT]:
`INDICATIVE_ASSUMED_INPUTS`, order of magnitude only. Cost: about 6.5 s (battery-foil) and 9 s
(lengthwise) per loop at full numerics, 0.7 s on the quick profile's grid (battery-foil
diagnosis 17.1 s quick).

**The bender as a computed actuator (SPEC23 package 4, option).** With
`width_model.flatness_control.bending_from_roll_stack: true` (and `width_model.roll_stack`,
`mill_limits.bending_force_range_n_per_chock`) the loop's step 2 gains an actuator `bending`:
its influence on the shapemeter readings per N per chock is the pointwise level's bending
influence of `width.roll_stack` (section 7.16; per kN per chock there, divided by 1000 and
passed through the loop's own shapemeter operator), and it may move the bending from the
bending in use to either end of the bending range. Both feedback levels stay computed, but
**one level must drive a controller**: the loop's spray readings use the pointwise transfer, so
the pointwise influence drives it [D, SPEC23: analyst choice; open point O4]; the kernel level's
influence is printed beside it (`bending.other_level`, with its weighted ratio to the one used)
and not used. Frames: bending per chock, positive opens the gap at the barrel ends; the result
reports the bending CHANGE (the law's step 2 subtracts setting x influence from the error, so
its internal setting is minus the change, and its limits are the range mirrored about the
bending in use). **The influence is a tangent at the base state** (one re-solved state at +10
kN per chock; flag `BENDING_INFLUENCE_LINEARISED_AT_BASE_STATE`, always set with the actuator)
and is not updated as the bending moves; when the kiss onset in bending lies inside the range,
the influence changes there (`KISS_CHANGES_WITHIN_BENDING_RANGE`). A bending the fit asks for
beyond the range is clipped to it and counted (`control_steps_at_range_limit`,
`range_limit_sentence`), never silently. A bender without authority (no change of any zone over
the strip) is reported (`NO_AUTHORITY`) and the loop runs without it, exactly as without the
option; so does a stack that gave no pointwise influence (`NOT_ASSESSABLE`). The low-order
removal still acts after the fit: the result gives the order 0-2 coefficients before and after
the bender's fit at the start and the end (`low_order_left_to_bending_after_fit`) and, beside
the unchanged `low_order.sentence`, `low_order.low_order_with_bending` ("The bender takes this
part as far as its range allows; the tilt is not modelled."). **Recommended: `low_order_removed:
1` with the bender on** (otherwise the ideal order-2 removal takes the parabola before the
sprays see it, and the bender only shares it). No committed scenario sets the option. On the
mill-data demo pass (the battery-foil pass and the battery-foil demo's flatness control, full
numerics, `low_order_removed: 1`; `tests/test_band_stack_couplings.py`) the loop settles after
456 s with 48 valve changes, the largest zone residual falls from 23.13 to 4.62 I-units, and the
bending change goes from -7.10 to -27.24 kN per chock (the order-2 part at the end -22.87
I-units before the bender's fit, -0.50 after); the kiss onset (+27.6 kN per chock) is inside the
range, and at the end bending the tangent misses the re-solved stack by about 17 % of the
largest zone change because the kiss grows (54 to 120 kN) [run]. **That check is in every
result with the bender** (`bending.tangent_check`): the stack is re-solved at the bending the
loop ends at (A4: a re-solved state, never a linear step) and compared with the straight-line
effect through the same shapemeter operator (predicted and re-solved zone and order-2 changes,
the relative miss over the largest zone change, the kiss force and length at the start and at
the end). Above `BENDING_TANGENT_MISS_FRACTION` = 10 % [D, SPEC23: analyst choice] the flag
`BENDING_RESULT_INDICATIVE_ROLL_CONTACT_CHANGED` is set, and the bending sentence and
`low_order.low_order_with_bending` say that the bending result is indicative because the roll
contact changed along the way (on the demo pass it is). The tilt is not modelled and is not an
actuator (open point O4).

### 7.13 Buckling with a wavelength search (`strip_buckling.py`)

**Opt-in, beside the present states.** With `model_options.buckling_model: "sine_mode_and_fe"`
the result gains `width.shape.buckling_fe` (absent otherwise; `"sine_mode"` gives a not-supplied
section). The present band states (`state`, `state_after_tension_release`), onsets, gauge trend
and every score are unchanged and stay the ones the evidence uses; the section says so in
`used_by_the_evidence` and `not_in_the_tally`. Since SPEC19 package 7 it also gives a wave
height, the saturated stress profile and the dead load on a table (second part below).

**Model** `[D, re-derived in SPEC19]`; the reports describe the method [SS-S15 EX, SS-S12 AB] and
give no equations. A long strip with a longitudinal pre-stress `sigma(z) = sigma_T +
lambda*sigma_res(z)` across the width, mode `w = f(z)*cos(k*x)`, second variation of the plate
energy

    P(f, k) = D*Int[ f''^2 + k^4*f^2 - 2*nu*k^2*f*f'' + 2*(1 - nu)*k^2*f'^2 ] dz
            + t*k^2*Int[ sigma(z)*f^2 ] dz

The critical multiplier at one `k` is the smallest positive `lambda` of `A(k)*a =
lambda*G(k)*a` (bending plus tension against the residual stress); the critical state is the
minimum over `k`. Utilisation = 1/multiplier: at or above 1 the given profile waves.

**Method** (standard library): Hermite cubic elements across the width (`f` and `f'` per node),
exact 4-point Gauss integrals, free / simply supported / clamped edges, banded storage; the
largest eigenvalue of `G*a = mu*A*a` by bisection on the inertia of `G - mu*A` (Sylvester,
banded `L*D*L^T`), relative tolerance 1e-6; 14 wavenumbers geometric between `pi/L_long` and
`pi/L_short`, then 10 golden-section steps in `ln k`; the mode by three inverse iterations. Cost
one critical-mode search: 0.2-0.3 s at 120 nodes, 0.4-0.6 s at 200 nodes; in the engine
0.25-0.3 s per profile and state (battery-foil demo with the option: 1.0 s for the steady
profile and its event, lengthwise 1.8 s for the steady profile and two events; at most four
events are searched).

**Closed forms recovered** (`tests/test_strip_buckling.py`): uniform compression of a long plate
with simply supported edges, `4*pi^2*D/(t*b^2)` = 8435559.3 Pa for steel 0.5 mm, 150 mm: 1.9e-7
relative with 16 elements (8.8e-6 with 8), half-wave `b`; the same with 20 MPa tension, shifted by
exactly the tension (7e-8); clamped edges, coefficient 6.971 and half-wave 0.661 `b` against the
textbook 6.97 and 0.66 [M]; simply supported / free at a half-wave of 20 `b`, 0.42796 against
`0.425 + (b/a)^2` = 0.4275 [M].

**In the engine.** The profile is `i_units_linear_feedback` of the steady shape and of each
event's peak shape (the modelled far-field profile before the band-wise saturation, not a
measured one), `sigma_res = -E*1e-5*I` on a node grid of at least 10 mm, free strip edges. In
the mill: the exit tension held fixed, half-waves from four node spacings to twice the strip
width. After release: tension zero, half-waves up to the strip width (`RELEASED_SAMPLE_LENGTH_FACTOR`
1.0, an analyst choice: a square sample). Per profile and state: utilisation, critical peak,
half-wave and wavelength, mode peak, mode width at 10 % and 50 % of its peak, `LOCAL` or
`WHOLE_SHEET`. Per present band: its sine-mode states beside what the search says. The search
gives ONE mode, the most critical: when it waves, the band it peaks in is "waves" and the other
bands are "not decided (one mode)"; when it does not, every band is flat. After release the mode
is nearly always a whole-sheet mode at the longest half-wave searched; it is compared with the
sine mode's whole-sheet indicator (`released_global_status`), not with a band. A disagreement
is written per band ("the wavelength search says ..., the sine mode says ...; the evidence uses
the sine mode") and flagged (`BUCKLING_FE_IN_MILL_STATE_DIFFERS_FROM_SINE_MODE`,
`BUCKLING_FE_RELEASED_STATE_DIFFERS_FROM_SINE_MODE`); `BUCKLING_FE_REPORTED_BESIDE_SINE_MODE` is
always set.

| demo (committed profiles) | in the mill | after release |
|---|---|---|
| battery-foil (30 µm, 40 MPa, peak 25.09 I-units) | utilisation 0.435, flat; half-wave 40 mm (the shortest searched), mode 30 mm wide at 0.623 m; the sine mode also says latent: agree | whole-sheet mode, utilisation 29810 (search limit 1.19 m); the sine mode's whole-sheet indicator also buckles |
| lengthwise (0.21 mm, 30 MPa, peak 50.59) | utilisation 1.113, waves; half-wave 107 mm, mode 130 mm wide at 0.672 m, in the band the sine mode calls buckled: agree; the two tight bands are not decided | whole-sheet mode, utilisation 1800 (search limit 1.49 m) |

**Finding (SPEC19 finding 3), unsoftened: linear buckling under tension does not reproduce the
measured short wavelengths.** For SS-V2 (steel 0.5 x 1000 mm) and SS-V3 (aluminium 0.3 x
270 mm) a Gaussian loose band in a free-edged strip under tension buckles with a half-wave of
0.80 to 0.81 of the width over which the mode exceeds 10 % of its peak; the measurements are 0.40
and 0.36 of the buckle width, the present sine mode 1.0. The model is closer, not close. As a
LOCAL plate of the buckle width (150 mm) with a Gaussian compression of half-peak width 75 mm (an
assumption), it gives 5.34 I-units simply supported and 8.65 clamped against the published 5.3
and 8.92, with half-waves 2.49 and 1.66 times the measured one: the published critical values are
local-plate values without tension. Without tension both wide strips buckle in the longest
half-wave searched (a whole-sheet mode) at 0.7 and 1.6 I-units. No benchmark row supports
replacing the present band states; the new model is reported beside them.

| benchmark | inputs (ASSUMED where not in the reports) | project | reference | verdict |
|---|---|---|---|---|
| `SS-V2-LOCAL-PLATE` | steel 0.5 mm, E 210 GPa, nu 0.3 (ASSUMED), plate 150 mm, no tension, Gaussian compression of half-peak width 75 mm (ASSUMED), 60 elements | 5.341 / 8.649 I-units (simply supported / clamped); half-waves 149.5 / 99.6 mm | 5.3 / 8.92 computed [SS-S19 FT, formulas garbled]; half-wave 60 mm measured | `INDICATIVE_ASSUMED_INPUTS`; ratios 1.008 / 0.970; half-waves 2.49 / 1.66 times the measured |
| `SS-V2-WIDE-STRIP` | the same strip 1000 mm wide, free edges, mean-free Gaussian loose band of half-peak width 75 mm, tension 10 / 30 MPa (ASSUMED), 200 elements | critical peak 12.30 / 27.22 I-units; half-wave 176.7 / 128.8 mm; mode width 220 / 160 mm; ratio 0.80 / 0.81 | waves at 7.5-8 I-units; half-wave 60 mm on a 150 mm buckle (0.40) | `RECORDED_DISCREPANCY` (ratio about 2.0 times the measured) |
| `SS-V3-WIDE-STRIP` | aluminium 0.3 mm, E 70 GPa, nu 0.33, 270 mm wide, free edges, half-peak width 50 mm, tension 5 / 15 MPa (ASSUMED), 108 elements | critical peak 18.85 / 42.80 I-units; half-wave 91.6 / 68.9 mm; mode width 115 / 85 mm; ratio 0.80 / 0.81 | buckle width 105 mm, wavelength about 75 mm (0.357) | `RECORDED_DISCREPANCY` |

`SS-V1` stays not encoded (geometry and temperatures are in the study; the bifurcation force is
not); `SS-V4` needs the stress profile of the paper. Not used by any band state, onset, gauge
trend row or evidence item. Limits: linear bifurcation of a flat, infinitely long strip; one
mode; longitudinal pre-stress only (no lateral stress, no shear); elastic; the wavelength of a
wave seen after buckling can differ from the critical one; no edge restraint "between simply
supported and clamped" (the published one is not in the reports).

**Second part (SPEC19 package 7): wave height, saturated stress, dead load on a table.** The gap
row's Koiter expansion and its "elastic foundation for the table" are not in the reports; the
planner replaced them by a ONE-MODE RITZ ESTIMATE and a GRAVITY CRITERION `[D, re-derived in
SPEC19]`, and the result carries those labels.

*Wave height.* Fibre membrane model: each fibre carries longitudinal stress only. A wave
`w = a*f(z)*cos(k*x)` of the frozen critical mode lengthens a fibre by `k^2*a^2*f^2/4`, so at
fixed tension `sigma(z; a) = sigma_T + sigma_res(z) + (E*k^2*a^2/4)*(f^2 - m)`, `m = Int f^2/W`.
The energy per length `Pi(a) = -(t*k^2/4)*(N - R)*a^2 + (E*t*k^4*Phi/32)*a^4` (`N` the net
compression the mode carries, `R` its value at buckling, `Phi = Int f^4 - (Int f^2)^2/W`) gives
`a^2 = 4*(N - R)/(E*k^2*Phi)` above the critical state and 0 below; peak to valley `H = 2*a`.
Self-check (`tests/test_strip_buckling.py`, to 1e-6): a top-hat mode over a band of compression
`sigma_c` gives `(pi*H/(2*L_w))^2 = (sigma_c - sigma_cr)/(E*(1 - m))` (the I-unit wave formula
for a narrow band) and `sigma = -sigma_cr` inside the band: the Counhaye rule [SS-S8 EX], here a
consequence. The mode shape is frozen, the fibres are independent (no in-plane shear, no lateral
stress, softer than a plate): the amplitude is an UPPER ESTIMATE, written "of the order of",
with the mode it belongs to and the support (in the mill under tension; hanging free after
release, weightless; on a table). It is not a height a person would measure on a sample.

*Saturated stress* (interaction I12): the stress of the buckled band from the same estimate. For
a steady profile that buckles in the mill, `measurement.shapemeter` gets one ADDITIONAL reading,
`steady_saturated`; the existing readings are unchanged and nothing reads it. It is not fed
into the thickness transfer (the bite is hardly changed by buckling [SS-S8 EX]).

*Dead load on a rigid table.* The sheet can only lift: `w = a*|f|*(1 + cos(k*x))`. Gravity adds
`g1*a`, `g1 = rho*g*t*Int |f|`, and the bending of the mean lift adds `R_s = 2*D*Int f''^2/(t*k^2)`.
With `c2 = t*k^2*(N - R - R_s)/2` and `c4 = E*t*k^4*Phi/8`, `Pi_t(a) = -(c2/2)*a^2 + (c4/4)*a^4 +
g1*a`; the sheet lifts when the lowest `Pi_t` is below the flat state, i.e. `N - R - R_s >=
(2/(t*k^2))*(3*g1*sqrt(3*c4/2))^(2/3)`. The lift limit is the smallest scale of the profile at
which some wavenumber lifts (24 wavenumbers, half-waves 1/40 to 4 times the strip width);
height on the table: the largest root of `c4*a^3 - c2*a + g1 = 0`. A gravity criterion, not an
elastic foundation; weightless mode shape at each wavenumber; aluminium 2700 kg/m3 [M, flag
`DENSITY_FROM_MEMORY_DEFAULT`]; no friction, adhesion or finite sample length.

Per band (one mode): the band the in-mill mode peaks in gets the wave height when it buckles;
on a table the band the lifting mode peaks in "lifts", the others are "not decided (one mode)";
when the profile lies flat every band does, and a band the sine mode calls visible after
release is then flagged `DEAD_LOAD_KEEPS_REPORTED_BAND_FLAT_ON_TABLE` with "lies flat on a table
under its own weight in this estimate; the length difference is still there". None of this
changes a band state, onset, gauge-trend row, evidence item or score.

| demo (committed profiles) | in the mill | released, weightless, half-wave up to the width | on a table |
|---|---|---|---|
| battery-foil (30 um, 40 MPa, peak 25.09) | multiplier 2.301, flat; no wave | whole-sheet mode at 1.19 m (search limit); of the order of 21 mm peak to valley; reading at the peak 17.3 instead of 25.1 I-units | lifts above about 0.75 I-units of peak (scale 0.0298, at the shortest half-wave searched, 30 mm); of the order of 0.72 mm on the table |
| lengthwise (0.21 mm, 30 MPa, peak 50.59) | multiplier 0.898, buckles; half-wave 107 mm; of the order of 1.2 mm peak to valley (amplitude 0.584 mm); reading 43.6 instead of 50.6 I-units | whole-sheet mode at 1.49 m (search limit); of the order of 34 mm | lifts above about 2.2 I-units (scale 0.0435); half-wave 90 mm; of the order of 3 mm |

Beside, for the lengthwise demo: the project's saturation step raises the same band to 147.5
I-units with sine-mode utilisation of 1 or more (it calls it buckled); the wavelength search on
the unsaturated profile has it just buckled (0.898) with a wave of the order of 1.2 mm. Both
are printed. **Finding 4 (SPEC19), unsoftened: on a table the dead load does not hide a
reportable foil band** (lift limit below 0.75 I-units at the battery-foil profile), while at
sheet gauge a band below about 2.2 I-units lies flat. No amplitude or table measurement with its
stress profile is in the reports (`SS-S14-TABLE` not encoded). Cost of the second part: about
0.3 s per profile for the table scan (battery-foil section 1.3 s, lengthwise 2.6 s in all).

### 7.14 Width coupling: a second estimate of the tension feedback (`strip_shape.width_coupling_kernel`)

**Why.** The exit-tension feedback of section 7.2 multiplies the strip stiffness 76 to 386 times
in the demos and decides every thin-gauge band height, yet it is pointwise and uses the
far-field stress; published mill models use the pointwise feedback in this form [P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19, on entry and exit; P3-MAS83 FT flow chart]; none of them validates its size for a narrow band at foil gauge, and P3-ZHA23 [EX] names the assumption that the stress at the bite exit equals the far-field stress, which the kernel removes (SPEC23 package 3 corrects the earlier "the literature neither supports
nor contradicts it", gap study X17). The gap
row asks for a plane-stress solution of the span that maps the exit velocity profile to the
stress. It is derived here `[D, re-derived in SPEC19]` from the eight bite sensitivities the
engine already has.

**Model.** Per Fourier component `cos(kappa*z)` across the width, small perturbations of a
uniform pass; unknowns `dh`, the exit and entry stress at the bite `ds_x`, `ds_e`, and the
relative exit and entry speeds `d_x`, `d_e`:

- (K1) `dF' = -Q*dh - N_x'*ds_x - N_e'*ds_e`, `N_e' = -F_se/width`;
- (K2) `d_x = f_h*dh + f_sx*ds_x + f_se*ds_e` (roll speed uniform);
- (K3) `d_e = d_x + xi*dh/h`;
- (K4) exit span: far downstream `s_inf = -E*e`, `e = -xi*dh/h` (the pointwise value); near
  the bite a decaying plane-stress field `phi = (a + b*x)*exp(-kappa*x)*cos(kappa*z)`; in a
  steady flow the speed excess is the total strain: `d_x = chi*(ds_x - s_inf)/E`;
- (K5) entry span (flat incoming strip): `d_e = chi*ds_e/E`.

`chi = E*eps_xx/sigma_xx` of the field at the bite depends on how the strip is held laterally
there, the LATERAL CLOSURE, an analyst choice:

| closure | condition at the bite | `chi` | `nu` 0.33 |
|---|---|---|---|
| `no_lateral_velocity` (the kernel level) | the strip leaves the bite moving straight, `d(u_z)/dx = 0` | `(3 - nu)*(1 + nu)/(3 + nu)` | 1.066396 |
| `uniaxial` | `sigma_zz = 0` | 1 | 1.0 |
| `shear_free` | `sigma_xz = 0` | `1 - nu` | 0.67 |

Solution: `A_x = ds_x/dh = (f_h + chi*xi/h + f_se*(E*xi/h)*(1 - chi)/chi)/(chi/E - f_sx -
f_se)`, `A_e = A_x + (E*xi/h)*(1 - chi)/chi`, feedback stiffness `K = N_x'*A_x + N_e'*A_e`
against the pointwise `N_x'*E*xi/h`; `Q_eff = Q + K`. **No wavenumber remains in the elastic
spans**: a half-infinite span has no length but `1/kappa`, so for bands the kernel is a factor on
the feedback, not the wavenumber-dependent kernel the gap row supposed. That holds for the
elastic spans only (corrected by SPEC23 package 6, the Phase 3 research's part 4 item 2): the
published lateral-flow relation is a wavelength filter in the bite (0.58 at 50 mm for the demo
pass) [P3-OGA91 FT eq. 18; derived]; with the tension feedback included its effect on a band is
small, because the exit tension follows the length strain and the feedback is filtered with it:
0.994 at the pointwise level for a 50 mm band [derived in SPEC23; computed]. At the kernel level
the planner's estimate (kernel stiffness scaled with the filter) gave 0.944; the engine calls the
kernel with `xi*F` and gets 1.023, a slightly larger band, because the kernel's feedback falls
faster than `F` (section 7.2). The research's "roughly 0.6 on top of whichever feedback level
holds" is the value without feedback. `kappa` only sets where the
far-field stress is reached: `sigma_xx(x) = s_inf + (ds_x - s_inf)*(1 + c*kappa*x)*exp(-kappa*x)`,
`c = b/(kappa*a)`, 95 % at `kappa*x = 3.94` (0.63 wavelengths) for the first closure [the
profile "keeps changing outside the bite", SS-S22 EX]. A non-positive denominator or `Q + K`
means no linear steady state for that closure: reported, never clipped.

| demo | `Q` Pa | pointwise | `no_lateral_velocity` | `uniaxial` | `shear_free` |
|---|---|---|---|---|---|
| lengthwise (0.21 mm, Hitchcock bite) | 1.186e10 | 1.009e12 | 6.957e11, ratio 0.690; `A_x*h/E` 0.260, `A_e*h/E` 0.198 | 2.432e11, ratio 0.241 | -3.446e12 (not defined) |
| battery-foil (30 um, mattress bite) | 7.389e10 | 1.472e13 | 1.500e12, ratio 0.102; `A_x*h/E` 0.0864, `A_e*h/E` 0.0241 | 1.280e11, ratio 0.0087 | -1.074e13 (not defined) |

**Finding 6 (SPEC19), unsoftened: the independent check of the exit-tension feedback does not
confirm it at foil gauge.** The kernel gives 0.69 of the pointwise feedback on the sheet demo
and 0.10 on the battery-foil demo; the result depends on the lateral closure (0.24 and 0.009
uniaxial, negative and undefined shear-free). With the kernel level the steady band reads 71.6
instead of 50.7 I-units on the lengthwise demo (1.41 times) and 230 instead of 25.1 on the
battery-foil demo (9.2 times; the planner's single-gain estimate gave 1.43 and 9.2). The
feedback is what suppresses a band, so a smaller feedback means a larger band: the rigid bound,
the compliance-only level, the kernel level and the with-feedback level bracket the answer.
Neither estimate is validated; a roll stack with a closed gap or a plant test with a known
stripe would decide it.

**In the engine (always on, beside).** `width.shape.width_coupling` for every v2 case with a
derived case-pass bite (`NOT_ASSESSABLE` with supplied shape inputs, which carry no slip
sensitivities): the three closures, the pointwise value, the kernel level (the linear chain of
section 7.2 with `Q_eff = Q + K`, no band-wise saturation), the development length (wavelength
twice the half-peak width of the largest band, distance to 95 %, the share reached at a
`shapemeter_distance_m` of the flatness loop or step test when given: 1.0 at 2 m on the
battery-foil demo, distance to 95 % 0.19 m), a plain `finding` sentence, `meaning`,
`used_by_the_evidence` (the with-feedback level), basis, flags and limitations. Every gauge-trend
row gains `kernel_feedback_ratio_to_pointwise` (0.64 to 0.73 on the lengthwise schedule, 0.10 to
0.50 on the battery-foil schedule, not defined for its pass without a roll gap). Flags: `WIDTH_COUPLING_KERNEL_REPORTED`,
`KERNEL_FEEDBACK_BELOW_HALF_OF_POINTWISE`, `KERNEL_CLOSURES_DISAGREE_IN_SIGN`,
`KERNEL_STEADY_STATE_NOT_DEFINED`. **No level, state, onset, screen, local source, loop, step
test or evidence item reads it**; the demo artifacts changed only additively. Cost: about 0.05 s
per diagnosis (quick profile the same or less).

**Entry-tension term (SPEC23 package 6).** P3-OGA91 eq. 19 [FT] takes the same strain on the
entry and the exit side, which gives the pointwise feedback `K = (N_x' + N_e')*E*xi/h` [derived
from P3-OGA91 FT eq. 19]. `width.shape.width_coupling.pointwise_with_entry_tension` gives it
beside the closures for every v2 case with a derived bite (battery-foil demo pass: `N_x'`
6.3088e-3 m, `N_e'` 4.0600e-3 m, `K` 2.4194e13 Pa, 1.644 times the standard value); the kernel
already contains the entry side (K5); nothing reads it. With
`width_model.roll_stack.include_entry_tension_feedback` the roll stack shows it as a third level
(section 7.16).

**Span check (SPEC23 package 6; finite spans are checked, not built).**
`width.shape.width_coupling.span_check` gives `kappa*L` for each span of the case
(`spans.entry_span_length_m`, `spans.exit_span_length_m`) and for the wavelength of the largest
band (twice its half-peak width, as the development length) and of the low-order shape (twice
the strip width), with the flag `SPAN_SHORTER_THAN_DEVELOPMENT_LENGTH` below 3 [D, SPEC23:
analyst choice; the kernel's criterion]. On the demos every span is long enough: 7.85 for the
low-order shape and 60.8 for the 0.31 m band in the 3 m spans of the battery-foil and mill-data
demos, so the half-infinite span stands. The boundary condition at a roller was not derived
(open point O10).

Limits: linear; lateral closure assumed; half-infinite spans (checked, not built); slip
sensitivities of a constant-friction bite (mattress or reduced half-space at foil gauge); the
roll stack and the closed gap are section 7.16; lateral metal flow only as the optional filter
of section 7.2; no per-fibre non-linear bite (Phase 3b).

### 7.15 Winding model (`wound_roll.py`)

SPEC19 package 9 (gap G9 core, G10 film): the module; package 10 (second part below) winds
lanes in the engine; the nip, air and coil temperature of package 11 follow. The present
coil criterion (`strip_shape.coil_ridge_buildup`, compaction factor 0.5) and every coil verdict
and score are unchanged.

**Model** `[D, re-derived in SPEC19]` (the gap rows quote the classical model from memory; the
equation is restated in SS-S42 EX). Axisymmetric wound roll, pressure `P = -sigma_r`; one added
lap gives the increments `y = d_sigma_r`, `d_sigma_t = y + r*y'`, with equilibrium and an
orthotropic law `eps_t = (d_sigma_t - nu*d_sigma_r)/E_t`, `eps_r = d_sigma_r/E_r -
nu*d_sigma_t/E_t`:

    r^2*y'' + 3*r*y' - (E_t/E_r - 1)*y = 0,   y(s) = -T_w*h/s,   r_c*y'(r_c) = y*(E_t/E_c - 1 + nu)

(rigid core `E_t/E_c = 0`; a thin-walled tube `E_c = E_core*wall/r_c` [D]). After a lap
`sigma_r += y`, the hoop stress of every lap below `+= y + r*y'`, the radial displacement
`u = r*((y + r*y') - nu*y)/E_t` accumulates per node.

**The radial stack law: one published law, one gauge (SPEC29 package 5).** One radial stack
stiffness of wound aluminium foil is published and is in the tool as the named law
`{"kind": "published", "name": "ond20_8079_13um_loading"}` (`wound_roll.PUBLISHED_STACK_LAWS`):
the Pfeiffer form `E_r = K2*(P + K1)` with `K2 = 76.5` (no unit) and `K1 = 0.50 MPa`
(`k1_pa` 500 000), `P` in Pa, fitted by relative least squares to the loading branch of a 5.72 mm
stack of 13 µm 8079 foil, oily, cut from wound coils, from 0.4 to 3.8 MPa (69 points digitised
by script from Fig. 7; relative rms 2.9 %, largest residual 8.7 % at 0.4 MPa) [L2-OND20 FT;
SPEC29 N.R1, `docs/research/band-screening-2026-11/literature-reread-steps.md` section 2]. It is
one measured law, one gauge: the authors say thinner foil gives a softer stack and give no law;
the 54 mm stack of the same foil is 7 to 16 % softer from 1.9 to 6.8 MPa, so the law is not
stretched above 3.8 MPa with these constants; unloading is 2.4 to 6.4 times stiffer and the
winding model has no unloading. In this module every law is an input (no default). In the
engine's section (second part below) the named law is the default when no `radial_law` is
entered, only for a strip exit of 9 to 20 µm `[D, SPEC29: analyst choice]` and only while the
coil's peak pressure stays inside 0.4 to 3.8 MPa; otherwise the default is withdrawn (not
assessable, with the peak pressure) and the law can still be chosen by name. The other laws
stay inputs: `constant` (`E_r`), `ratio_of_hoop_modulus` (`E_r = E_t/ratio`; context
only: "about two orders of magnitude softer than the bulk" for metal coils [SS-S40 VP, a
retelling]) or `pfeiffer` (`E_r = K2*(P + K1)` [SS-S42 EX]). What to measure for another foil:
a press test on a stack of 50 to 200 laps of the oily foil; pressure against strain gives `K1`
and `K2`. The validation message says so. No demo or scenario carries a stack law. The planner's lane model
(package 10, SPEC19 finding 5) shows why this matters: one 0.1 um thicker lane gives a radius
difference of 0.77 of laps x thickness difference with an isotropic stack, 0.12 with
`E_r = E_t/100` and 0.02 with an assumed Pfeiffer stack (`K2` 30): the project's constant 0.5
lies inside this range and is neither supported nor contradicted. That range holds for a lane
that differs in thickness only. A lane that is also longer than its neighbours (a model band is
both thinner and longer) is wound at a lower tension, and with a soft stack it is then pressed
in less than they are: the factor can be negative, which means the thin lane stands higher on the
coil, not lower. One run of the battery-foil demo with a stack law added gave 0.41 with an
isotropic stack and -1.08 with `E_r = E_t/100` in every lane `[computed, one run 2026-11-21, not
a committed artifact]`. The sign of the build-up therefore depends on the stack law as well as
its size; the lane model's verdicts are reported beside the linear criterion and move no score.
The effective compaction
factor of a given stack is reported by the lane model (package 10), not by this single-lane
module. Flag (on every result) `RADIAL_STACK_LAW_IS_AN_INPUT_NO_ALUMINIUM_DATA_FOUND` for an
entered law of the three input kinds (it now reads "a law you entered; one published law exists
for 13 µm foil"), `RADIAL_STACK_LAW_PUBLISHED_ONE_GAUGE` for the published law.

**Air layer** `[D: isothermal gas law and springs in series; the idea in SS-S49 EX, SS-S50 AB]`:
an air gap `g0` per lap at 101325 Pa thins to `g(P) = g0*P_a/(P + P_a)` with modulus `P + P_a`;
`1/E_r,eq = (h/(h + g))/E_r + (g/(h + g))/(P + P_a)`. The gap enters the stiffness only, not the
radius [D, analyst choice].

**Method.** Laps lumped into layers of `n_l` laps; nodes at the layer tops; central differences
at interior nodes with `E_r` from the present pressure, a one-sided core condition, the outer
condition at the top node; a tridiagonal (Thomas) solve per layer; hoop increment at mid layer;
first order in the layer thickness. Cost O(layers^2): 150 layers about 0.05 s, 400 about 0.2 s.
A failed solve (zero pivot) is returned as `SOLVE_FAILED` with the layer reached.

**Closed form and checks** (`tests/test_wound_roll.py`). `E_r = E_t`, rigid core, constant
`T_w`: `sigma_r(r) = -(T_w/2)*(1 + beta*r_c^2/r^2)*ln((R^2 + beta*r_c^2)/(r^2 + beta*r_c^2))`,
`beta = (1 - nu)/(1 + nu)`. Core 0.15 m, outer 0.60 m, 30 MPa, `nu` 0.33, 30 um strip, at 0.15 /
0.2625 / 0.375 / 0.4875 m: exact -54.04 / -26.76 / -14.48 / -6.28 MPa; 100 layers -54.24 /
-26.71 / -14.43 / -6.26 (within 0.4 %); 400 layers -54.09 / -26.75 / -14.47 / -6.28 (the error
falls as 1/layers). Hoop stress of the first layer: exact 11.79, model 13.46 MPa (100 layers);
12.07 against 12.50 (400). Uniform strip with `E_r = E_t/100`: largest pressure 5.779 MPa,
lowest hoop stress -2.98 MPa (inner laps in hoop compression, flag
`INNER_LAPS_IN_HOOP_COMPRESSION`).

**Entrained air film** `[D, re-derived in SPEC19; formula quoted in SS-S58 EX/AB]`: a web of
tension `T` [N/m] on a cylinder of radius `R`, surfaces moving at `U`:
`h0 = C*R*(6*mu_g*U/T)^(2/3)`, `C` from `H''' = (1 - H)/H^3` integrated by RK4 (step 1e-3, from
`1 + 1e-6*exp(-xi)` until `H > 1e4`): 0.6430393 (0.6430399 with `1e-8` and `1e5`). Air
viscosity 1.8e-5 Pa s [M]. `R` 0.125 m, 10 + 10 m/s, 720 N/m: 16.72 um; `R` 0.30 m: 40.12 um.
An UPPER BOUND: smooth, wide, impermeable web, no side leakage or roughness venting (gap study,
note to G10); no nip film.

Limits: elastic laps; plane model per lane (no axial stress); no interlayer slip; stack law
supplied; lumped layers; no thermal or creep term.

**Second part (SPEC19 package 10): winding by lanes in the engine.** With
`width_model.coil_winding` (needs `width_model.coil`; null = none) the result gains
`width.coil_winding`: the exit profile of the case pass wound lane by lane, BESIDE the present
linear criterion (`coil_ridge_buildup` with its compaction factor), which the coil verdicts, the
ridge hypothesis and every score keep using. Keys: `radial_law` (the laws of the first part;
absent, the published law is the default for a strip exit of 9 to 20 µm, as below; at any other
gauge it is required and the message says how to measure one and that the published law may be
chosen by name), `core_stiffness_pa` (null = rigid), `lane_width_m` (default the shapemeter zone
width, else 0.05 m [D]), `layers` (20 to 400, default 150; a coil with fewer laps than that is
wound in one layer per whole lap, `floor(laps)`, the fractional lap shared among them, so the
undeformed outer radius is always the entered one: `layers_requested`, `layers_used`), `tension_taper`,
`thickness_profile` (null = the model's own exit profile), `include_length_profile` (true),
`air_gap_m` (0), `allocation_radius` (`mid_layer`, the specification; `layer_top` reproduces the
planner's prototype [D, analyst choice]) and `provenance`. No committed demo carries a stack
law.

With the published law (default or chosen by name) the section carries `stack_law`: the law as
entered in the tool (form, `K2`, `K1`, units, pressure range, gauge, alloy, condition, fit,
source and read level, the mark "one measured law, one gauge"), where it came from (`origin`:
`default` or `entered_by_name`), the coil's peak pressure against 0.4 to 3.8 MPa, the share of
the wound length below 0.4 MPa (the outermost laps of every coil; there the law is extrapolated
to its intercept, 38 MPa), the strip gauge against 9 to 20 µm, and the sentence; the flags
`RADIAL_STACK_LAW_PUBLISHED_ONE_GAUGE`, `RADIAL_STACK_LAW_OUTSIDE_MEASURED_PRESSURES` (peak
pressure outside the range) and `RADIAL_STACK_LAW_OTHER_GAUGE` (chosen by name outside 9 to
20 µm) stay inside the section (the guided app does not translate them yet). The `stack_sentence`
of the report names the law and its limits. A default whose coil leaves the measured range is
withdrawn: the section reads `NOT_ASSESSABLE` with the peak pressure and keeps `stack_law`. A
probe (rigid core 0.1 m, outer radius 0.3 m, 13 µm, 40 layers): the peak pressure is 3.2 MPa at a
winding tension of 10 MPa (the default applies; 55 % of the wound length below 0.4 MPa), 7.7 MPa
at 30 MPa and 16 MPa at 60 MPa (the default is withdrawn) `[run, SPEC29 package 5, not a mill
value]`: at usual winding tensions the coil leaves the measured range.

Lanes: equal lanes across the strip (the last one shortened, at least four); per lane the exit
thickness plus the lane mean of `width.shape.steady.local_thickness_change_m` (with feedback)
plus the exit ridge height of every incoming ridge over the lane, and a natural-length excess
`1e-5` times the lane mean of `i_units_linear_feedback`. Every mean over the lanes is weighted by
lane width (the strip's mean thickness, which sets the lap count `(R - r_c)/h`; the mean mid
radius for the taper and the air gap; the radius, compaction and unwinding references) and the
coil's mean air gap by lane width x lap length, so cutting an unchanged strip into other lanes
changes no result (`tests/test_band_coil_lane_invariance.py`). Tension allocation `[D, re-derived in
SPEC19: the "relaxation radius" of the pseudo-2D models, SS-S44 AB, SS-S45 EX, written as a
strain allocation]`: a new layer lies on lane `j` at mid radius `s_j`; all lanes of one lap share
the unstrained circumference `2*pi*s0` apart from their length excess, so
`eps_j = (s_j - s0)/s0 - e_j`, `sigma_j = min(max(E*eps_j, 0), sigma_y)` (no compression, yield
cap), `eps_p,j = max(0, eps_j - sigma_y/E)`, and `s0` balances the force (bisection between
the exact ends, every lane slack at `max s_j/(1 + e_j)` and every lane at yield at
`min s_j/(1 + e_j + sigma_y/E)`; the bracket is checked before and the force residual after, at
1e-9 of the yield force, `ALLOCATION_FORCE_TOL`; a zero mean tension gives zero in every lane).
Self-check: a uniform profile gives the mean tension in every lane and reproduces the single-lane
result. Section: lanes, wound-on tension, hoop stress, pressure and plastic strain per lane at up
to 60 radii, per lane the largest wound-on tension, lowest hoop stress, largest pressure, first
yield radius and laps, yielding and slack length shares, outer radius deviation and the
EFFECTIVE COMPACTION FACTOR (radius deviation over laps x thickness deviation, beside the present
0.5); `after_unwinding` (the plastic stretch of the outer laps and its length mean per lane, and
the mechanical lane profile plus it: an ADDITIONAL profile, not read by the shapemeter section,
which describes the strip in the mill); `beside_linear_criterion` (for each incoming ridge and the
largest model band: the linear status, critical height and factor beside the lane model's
`YIELDS` / `ELASTIC`, its effective factor and `agrees`; a disagreement is written out and flagged
`WINDING_DISAGREES_WITH_LINEAR_RIDGE_CRITERION`, and the tally uses the linear criterion). Flags:
`COIL_WINDING_MODEL_REPORTED_BESIDE_LINEAR_CRITERION`, `WINDING_LANE_YIELDS`, `WINDING_LANE_SLACK`,
`WINDING_INNER_LAPS_IN_HOOP_COMPRESSION`, `RADIAL_STACK_LAW_IS_AN_INPUT_NO_ALUMINIUM_DATA_FOUND`.
Cost: lanes x layers single-lane solves, about 0.5 s for 24 lanes of 150 layers (budget 2 s); the
quick profile leaves it as it is. The effective compaction factor of a lane is its outer radius
minus the lanes' mean, over laps x its thickness minus the lanes' mean, both means weighted by lane
width (a narrower last lane counts by its width; equal lanes: the plain mean).

Worked case (24 lanes of 50 mm, 30 um, coil 0.15 -> 0.6 m, 30 MPa, yield 165 MPa, 150 layers of
100 laps, one lane thicker; `tests/test_band_coil_winding.py`). Effective compaction factor and
wound-on tension of the thicker lane at 1000 / 5000 / 15000 laps:

| thicker by | stack (stated assumption) | mid-layer allocation (the specification) | layer-top allocation (planner's prototype) |
|---|---|---|---|
| 0.1 um | isotropic `E_r = E_t` | factor 0.772; 65.6 / 131.6 / 159.8 MPa | 0.772; 67.1 / 132.1 / 159.9 |
| 0.1 um | `E_t/100` | 0.124; 53.0 / 51.9 / 51.3 | 0.121; 53.8 / 51.9 / 51.3 |
| 0.1 um | Pfeiffer `K2` 100, `K1` 10 kPa | 0.066; 46.4 / 44.1 / 41.7 | 0.062; 47.2 / 44.1 / 41.7 |
| 0.1 um | Pfeiffer `K2` 30, `K1` 10 kPa | 0.023; 38.3 / 36.1 / 34.5 | 0.019; 38.5 / 36.1 / 34.5 |
| 1 um | isotropic | 0.970; yields from the 4th layer (by 400 laps), 98 % of the layers, up to 2227 I-units | 0.970; the same, up to 2229 |
| 1 um | `E_t/100` | 0.437; yields by 400 laps, 98 %, up to 899 I-units | 0.437; up to 904 |
| 1 um | Pfeiffer `K2` 100 | 0.493; yields by 400 laps, 98 %, up to 1051 I-units | 0.494; up to 1058 |
| 1 um | Pfeiffer `K2` 30 | 0.034; does NOT yield (peak 158.4 MPa, 4 % below yield); 155.7 / 120.6 / 93.4 | 0.031; yields in 5 % of the layers, up to 17 I-units; 165 / 120.6 / 93.4 |

**Finding 5 (SPEC19), unsoftened: the winding result hangs on the radial stack stiffness, for
which no aluminium value exists.** For a 0.1 um thicker lane the coil takes up between about 0.02
and 0.77 of laps x thickness difference depending on the stack; the project's constant 0.5 lies
inside this range and has no better and no worse support than before (X8: contradicted in form,
confirmed in that the factor is an outcome). A 1 um thicker lane yields the strip within the first
few hundred laps with every stack but the softest; with the softest the two allocation radii
disagree on whether it yields at all. The answer turns on the stack stiffness: a press test on a
stack of the oily foil decides it.

**Verdict of a lane (decision after package 10).** The other allocation point is run beside
the chosen one (`allocation_sensitivity`: per lane the effective compaction factor and the yield
verdict under both). A lane whose verdict differs reads "not decided: depends on the allocation
point" (flag `WINDING_YIELD_VERDICT_DEPENDS_ON_ALLOCATION_POINT`); a lane whose peak stress is
within 5 % of the yield stress without yielding reads "close to yield, not decided"
(`CW_CLOSE_TO_YIELD_FRACTION`, an analyst choice [D]). The softest stack's 1 um lane of the table
above (158.4 against 165 MPa mid layer, yielding at the layer top) is such a lane. Cost: the
winding runs twice (about 1 s for 24 lanes of 150 layers).

**Third part (SPEC19 package 11): ironing roll, air in the coil, coil temperature.**
`width_model.coil_winding` takes `ironing_roll` (`load_per_width_n_m`, `traction_coefficient`):
the wound-in tension `T_w + mu_n*N/h` [gap row G10, from SS-S49 EX; no formula for `mu_n`, it is
an input], capped just below yield (`WOUND_IN_TENSION_CAPPED_AT_YIELD`), and `air` (`mode`
`entrained_film`, `none` or `both`; `viscosity_pa_s`). With `entrained_film` each layer carries
the foil-bearing film at its radius at twice the exit speed and the winding tension per width
(upper bound); its gap closes under pressure in the stack (first part). NO nip film formula is in
the reports: with an ironing roll and no mode the section is computed for the two BOUNDS, "the nip
removes all the air" (`none`, the main result) and "the nip removes none of the air" (the full
entrained film), and `air_cases` gives both (`AIR_CASES_BRACKET_THE_NIP_EFFECT`); a coil diameter
profile across the width, or a measured air content of the wound coil, would narrow them. The
section also gives `air_entrainment` (film at the core and the outer radius, over the strip
thickness; `ENTRAINED_AIR_FILM_EXCEEDS_STRIP_THICKNESS`; 20.6 and 82.4 um at the battery-foil
coil, 13 m/s and 900 N/m, 0.69 to 2.7 strip thicknesses; set by the web tension at the wrap, the
baseline winding tension, `tension_used_pa`: an ironing roll adds its traction at the nip, after
the wrap; with no web tension `NOT_ASSESSABLE` with the reason, and the winding results stay;
each of these two supplementary blocks fails on its own, never the winding result) and
`deflector_roll` (film on
`deflector_roll_radius_m`; with the strip roughness and the new
`width_model.deflector_roll_roughness_rq_m` the traction is `LIKELY_LOST` above three times the
combined roughness [SS-S58 EX/AB], else `KEPT`; without them `NOT_ASSESSABLE`).

**The air past the nip (issue 95).** `ironing_roll` also takes `diameter_m`, `cover` (`steel` or
`rubber`) and, for a rubber cover, `cover_modulus_pa` (all optional; without `diameter_m` nothing
changes). `mu_n` (`traction_coefficient`, asked in the app as the friction between one lap of foil
and the next under the ironing roll) is the friction between laps of the published rule, which is
an upper limit holding at low nip load [OD-GOOD01 EX, OD-JOR01 EX]. With a diameter and a steel
roll the upper air case is the film past the nip of two rigid rolls with compressible air
[OD-LEE01 eq. 10, after Chang, Chambers and Shelton 1994]:
`h_c/R = 2.4*mu*u/F + 2.408*(mu*u/(p_a*R))^(2/3) - 1.8e-6`, `R = 2*R1*R2/(R1 + R2)` (R1 the coil
radius of the layer, R2 the ironing roll radius, F the roll load per width, `u` the mean surface
speed of the two rolls, both at the strip exit speed: half of the `surface_speed_sum_m_s` of the
foil-bearing film). With a rubber cover and its modulus, the elastic fit of Chang, Chambers and
Shelton (1996) as printed in OD-TG97 (eq. 11 for E* of 4.8 to 34.47 MPa,
`h_c = r_e*12.5*U'^0.71*W'^-0.2*G^-0.23`; eq. 13 for 0.69 to 4.8 MPa,
`h_c = r_e*7.4*U'^0.66*W'^-0.21*G^-0.33`; `U' = eta*V/(p_a*r_e)`, `W' = F/(p_a*r_e)`,
`G = E*/p_a`, `1/r_e = 1/R1 + 1/R2`), where E* combines the cover (Poisson ratio 0.5) with the
coil's stack modulus at zero pressure [D, analyst choice: the larger film]. A covered roll
without its modulus, or with E* outside the fits, keeps the two bounds and says why
(`nip_film.reason`). The lower case stays "no air". `nip_film` gives the film at the core and the
full coil, the form, its source and what lies outside what the source computed (rigid: radii
51 to 203 mm, 7.6 to 12.7 m/s, loads up to 370 N/m; elastic: U' 5.9e-9 to 7.36e-8, W' 3.0e-3 to
0.142); flags `NIP_AIR_FILM_FROM_PUBLISHED_FORMULA` (in place of
`AIR_CASES_BRACKET_THE_NIP_EFFECT`) and `NIP_AIR_FILM_OUTSIDE_SOURCE_RANGE`. Both forms are for
smooth surfaces with no side leakage and were not checked on aluminium foil: an upper estimate.
Check: coil radius 0.15 m, roll radius 0.1 m, 5 m/s, 200 N/m gives 1.01 um. The ironing roll's
diameter and the entry-side rolls of "Rolls the strip turns" are also sources of a repeating mark
in the frequency catalogue (`ironing_roll`: pitch pi*D on the wound strip; `entry_roll:<i>`: pi*D
stretched by h_in/h_out), not of a stand resonance.

Coil temperature: `width_model.coil_thermal` (`surface_htc_w_m2k`, `ambient_temperature_k`,
`strip_conductivity_w_mk`, `gap_medium` oil / air, `interlayer_gap_m`, `hold_times_s`,
`provenance`; no defaults for the coefficient, gap or conductivity). The coil starts at the
modelled strip exit temperature of the case pass (`process.heating`, from the heat partition):
an UPPER BOUND at winding (no loss between roll gap and coil;
`COIL_WINDING_TEMPERATURE_TAKEN_AS_STRIP_EXIT_UPPER_BOUND`); per lane the lane mean of
`width.local_state.strip_exit_temperature_k` when package 1 ran. `k_r = (h + g)/(h/k_s + g/k_g)`
(series), `k_z = k_s*h/(h + g)` (parallel), `rho*c` of aluminium times `h/(h + g)` [D, SPEC19;
`k_r << k_z`: gap A8, TM-LA33 EX, TM-LA32 EX]; the gap is supplied, or the mean gap under pressure
of the winding section when it ran with air (it then couples to the wound-roll model; with the
two bounds, the entrained-film bound's gap). Cooling of a uniformly hot hollow cylinder (core side
adiabatic, convection on the outer surface and both end faces) as the product of a radial and an
axial 1-D solution, exact for this start and these conditions [D, classical]; backward Euler on 40
cells, integrated hold time by hold time: 400 equal steps from each hold time to the next (from 0 to
the first), so a step ends exactly on every hold time and a row does not depend on which later hold
times are asked for (`COOLING_STEPS`; with one hold time, 400 equal steps to it). The solution is
of the normalised excess over ambient; the physical hottest and coldest points are taken after
conversion, and `regime` says which way the coil goes (`cooling`, `warming` when the surroundings
are hotter than the winding temperature, `at_ambient`, with `regime_words`); in the warming and
at-ambient regimes the limit rows carry `COIL_WARMS_NOT_COOLS` or `AT_AMBIENT_ALREADY` and a reason
instead of a time. Surface values are reconstructed at the boundary: the outer surface and the
end face from the last cell through the same two resistances the scheme uses
(`theta_s = theta_cell/(1 + h*half cell/k)`); the hottest point (core side and mid width,
adiabatic and symmetry planes) is the first cell centre, equal to the boundary value to second
order; the coldest point (outer corner) is the product of the two boundary values. Rows per hold
time: hottest point, coil mean,
outer surface at mid width; `limit_rows` against the published coil limits read from
`thermal_check.coil_limits_c` (75 C entering the final pass, 80 C leaving it, 90 C elongation
decay, with their sources): above or below at winding and the time for the hottest point to fall
below, with `time_to_fall_below_status` (`FOUND`, `BELOW_AT_WINDING`, `LIMIT_BELOW_AMBIENT`: the
limit is under the surrounding temperature and is never reached, `NOT_REACHED_WITHIN_LONGEST_HOLD`
beside `longest_hold_time_s`), each worded on its own in the report and the app. `thermal_check` gains `coil_temperature_beside` with these rows; its verdicts, which
compare the strip exit temperature, are unchanged. Stress between lanes on cooling to a common
temperature: `E*alpha*(T_j - T_ref)` (1.652 MPa per K; `T_ref` the lane temperatures' mean
weighted by lane width x thickness, `lane_reference_temperature_k`, so the changes carry no net
force: a narrower last lane does not shift it), added to the lane's hoop stress of the
winding section and compared with yield (`COIL_COOLING_STRESS_REACHES_YIELD`), an upper bound.
Worked numbers (30 um, `k_s` 200 W/mK): oil gap 0.5 um, `k_r` 7.63 W/mK; air gap 2 um, 0.415 W/mK.
Coil 0.15 -> 0.6 m, 1.2 m wide, 8 W/m2K, oil: radial time scale 17.6 h, axial 1.22 h, lumped
15.9 h, Biot 0.47 radial and 0.024 axial (the planner's 17.9 h and 16.2 h leave the gap share out
of `rho*c`). Not modelled: heat from the next laps while winding, radiation beyond the
coefficient, creep of the hoop stress and recovery of the foil properties in the coil (A8 stress
part and B7, Phase 3). Cost below 0.05 s; the quick profile is unchanged.

### 7.16 Roll stack and roll kiss (`roll_stack.py`)

SPEC23 package 2 (gaps G1, G2, BT-G2, G15): a solver module and its self-checks; package 3 runs
it in the engine behind `width_model.roll_stack` (`width.roll_stack`, below). Status
`UNVALIDATED_ROLL_STACK_SCREENING`. Sources: the Phase 3 research report
`docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md`, sections 1.1 and 1.2
(ids `P3-...`, tags as printed there).

**Model.** The symmetric four-high slit-beam stack with influence functions, half model of the
upper roll pair, `x` from the mill centre, strip centred, top and bottom alike. Both rolls are
beams with shear: cantilever influence `x<^2*(3*x> - x<)/(6*E*I) + kappa*x</(G*A)` [P3-JIA11 FT
eq. 4, operators restored by derivation in the research], `kappa = 4/3` [derived]; the backup
roll is reacted at its bearing centre [derived]. The work roll and backup roll touch through
the pointwise approach `delta(q) = (2*q*(1 - nu^2)/(pi*E))*(2/3 + ln(4*D_w*D_b/b^2))` [P3-IHI09 FT
eq. 14; P3-JIA11 FT eq. 16-17]; the sources disagree on the constant (P3-JIA11 as extracted is
smaller by `ln 4`; Johnson's form, from memory, has -1 for +2/3) and the module uses P3-IHI09's.
The strip side and the roll kiss share one axial half-space kernel [P3-OGA91 FT eq. 6; closed form
derived in the research], with the bite half-length on a strip slice and the Hertz half-width of
two equal cylinders [derived] on a kiss slice; P3-JIA11 [FT] uses a pointwise cylinder approach
for the kiss instead and P3-OGA91 [FT] a second kernel matrix; the benchmarks of SPEC23 package 5
do not decide between them. The strip law is linear about the case bite, `p = p_ref - Q*(h -
h_ref) + Q_in*(H - H_bar)`, with the tension feedback `- K*[(h - h_bar) - (h_bar/H_bar)*(H -
H_bar)]` [P3-IHI09 FT eq. 17 in the repository's form]; the work roll is in balance [P3-JIA11 FT
eq. 21]. The kiss is one more contact set in the same matrix: a slice outside the strip either
touches (`h = 0`) or is open (`s = 0`).

**Slices.** Breakpoints at the mill centre, the strip edge, the shorter barrel's end, the work
barrel's end and (with an edge zone) the start of the edge zone; each interval is cut into equal
slices of at most its target width. No physical edge falls inside a slice, so the strip width
does not depend on the slice width. Default: strip body 20 mm, last 60 mm of the strip and the
overhang 10 mm (48 slices on the demo pass).

**Contact and stop rule.** Each step linearises the approach (Newton, at `max(q, 1e-6*p_ref)`)
and lags the kiss patch widths (at `max(s, 1e-3*p_ref)`); both floors are linearisation points
only [D, SPEC23: analyst choice] and the residual uses the exact laws (`delta(0) = 0`). Every row
is scaled by its largest coefficient before a dense elimination with partial pivoting. Then a
WR-BUR slice with negative load and a kiss slice with negative force are released, a possible
WR-BUR slice with negative gap and an open kiss slice with negative gap are closed [P3-OGA91 FT
p.600], with a tie band of 1e-12 of the largest line load (or of the gauge) so that round-off
never flips a set. The state is `CONVERGED` when the sets stay, the loads move by less than 1e-9
of the largest, and the scaled nonlinear residual is at most 1e-7. A set pair that comes back
switches once to damped steps (relaxation 0.5 [D, SPEC23: analyst choice]):
`CONVERGED_WITH_DAMPED_STEPS`; a second repetition is `ACTIVE_SET_CYCLING`; 80 steps without
convergence `NOT_CONVERGED_ITERATION_LIMIT`; a vanishing pivot `SINGULAR_SYSTEM`. Each of these
returns the last state with its residual. A state whose strip gauge leaves `h_ref` by more than
10 % is `OUTSIDE_LINEAR_STRIP_LAW_RANGE` [D, SPEC23: analyst choice]; a gauge at or below zero is
`NEGATIVE_GAUGE`. Because the kiss widths are lagged, one step from a converged state is a tangent
only with the gap open; with the kiss active a sensitivity must be formed from re-solved states.

**Held quantity and bender.** One of: the centre gauge, the screw load, or the screw position
with the housing stiffness of the half stack (force on the upper pair per unit bearing
displacement); `screw_position_of(state, K_h)` gives the position that holds a state. A soft
housing makes the screw position hold the load, a stiff one holds the bearing axis (the test
checks both limits; SPEC23 states the stiff limit as equal to the held load, which is the other
way round). The bender force per chock is reacted by the housing (default: screw load = strip
force + kiss force + twice the bending force, as P3-JIA11 FT eq. 21 reacts it through the roll
contact) or by the backup chock (screw load = strip force + kiss force; "the usual design" from
memory in the research). How a plant reacts it is not known.

**Where the gauge is known.** At slice centres only; between them the gauge is interpolated
linearly (mirror-symmetric about the centre), and the centre gauge is the even quadratic through
the first two slice centres [derived in SPEC23]. Crown is the centre gauge minus the gauge 25 mm
from the edge [D, SPEC23: analyst choice; a C25-type crown, convention from memory]; edge drop is
the gauge 115 mm from the edge minus the gauge 15 mm from it [P3-WEI23 EX]. A feature shorter
than about ten slice widths is not resolved.

**Checks** (`tests/test_roll_stack.py`, `tests/test_roll_stack_refinement.py`). The kernel
matches brute-force integration to 1e-6 and its two-dimensional limit to 1.2e-6; a uniform load on
the cantilever converges to the textbook form with order 2. With rigid beams and an open gap the
stack reproduces the repository's cosine transfer `1/(1 + 2*C*(Q + K))` within 0.46 % at 20 mm
slices and 0.21 % at 10 and 5 mm (0.30 m from the centre), and within 0.23 % at the centre at 10
and 5 mm, at all three feedback levels; an entry-profile cosine gives the crown-heredity form within 5e-4. On the demo
mill (flat rolls, 1150.3 kN, no feedback, 10 mm) the kiss carries 164.8 kN (14.33 %, the whole
150 mm overhang) and the centre gauge is 34.715 um (34.369 um without the kiss). Halving the
slices from 40 to 5 mm gives kiss forces 167.333 / 165.784 / 164.827 / 164.657 kN and edge drops
7.266 / 4.352 / 4.116 / 4.127 um; cutting the same stack into 7 / 13 mm or 12 / 5 mm slices moves
the kiss force by at most 0.12 %, the gauge at 0.30 and 0.55 m by at most 2.2e-4 and the crown by
0.43 %. On the demo pass with the pointwise feedback the default layout is within 0.70 % (kiss
force), 1.63 % (crown) and 0.84 % (edge drop) of a 5 mm layout. The three held quantities
reproduce one state to 1e-9; a kiss floor ten times and an approach floor a hundred times lower
change nothing to 1e-9; the P3-MAS83
geometry at -40 tf of bending cycles with full steps and converges with damped steps in 37
steps (35.50 % kiss share).

**Cost.** One converged state at the default layout: 0.2-0.3 s on the development machine
(13-14 steps); uniform 10 mm 0.8 s; uniform 5 mm 7 s.

**Benchmarks** (SPEC23 package 5; `python -m physicroll.benchmarks`, section 13; the research's
section 1.7). Two published cases with a roll kiss are run through `solve_stack`; neither is
reproduced, and both are model outputs of the papers, not measurements. Every input the source
does not print is listed with its value and the reason in the case's `inputs.assumed`, the
quantities the source does not give in `inputs.not_given_by_the_source`.

- `P3-JIA11-T2-KISS` [P3-JIA11 FT, section 3 and Table 2]: laboratory four-high (WR 63 mm, BUR
  228 mm, both barrels 249 mm, screw and bending centres 340 mm, `E` 22000 kg/mm2), steel strip
  0.2 -> 0.12 mm x 160 mm, no tension, no bending, flat rolls; uniform 3 mm slices (42). The
  source does not print its rolling-force formula, so the strip law is ASSUMED linear, `p = p_c -
  Q*(h - 0.12 mm)` with `Q = factor*p_c/(H - h)` (factor 1; 0.5 and 2 recorded as the
  sensitivity row), `p_c` calibrated so that the open-gap rolling force is 620.25 kN (secant in
  a verified bracket, 1e-9 in force), the bite half-length from Hitchcock at `p_c`, the 0.12 mm
  exit gauge held at the centre (whether it is the centre gauge is not stated). At factor 1:
  kiss force 111.2 kN against 65.30 kN (ratio 1.70), kiss length 38.6 against 36.0 mm (1.07),
  rolling force with the kiss 582.0 against 595.99 kN (0.977), WR-BUR force 693.2 against
  661.29 kN (1.048), crown 10 mm from the edge 24.65 against 36.54 um with the kiss (0.675) and
  38.96 against 45.56 um without it (0.855); factors 0.5 / 2 give kiss forces 125.9 / 98.1 kN
  and crowns with the kiss 32.44 / 16.83 um. Verdict `RECORDED_DISCREPANCY`: the kiss force is 1.5
  to 1.9 times the published one for every assumed strip stiffness; rows inside the band carry
  `INDICATIVE_ASSUMED_INPUTS`, since an agreement under a calibrated, assumed law is no evidence.
  The missing force formula and the different flattening constants are enough to explain the
  gap, which is not the same as showing it (P3 1.7). The operators of P3-JIA11 eq. 4, 16 and 17
  were lost in extraction and restored by derivation in the research (P3 Part 4).
- `P3-MAS83-F17-KISS` [P3-MAS83 FT pp. 849, 852]: WR 270 mm, BUR 635 mm, barrels 1683 mm, screw
  centres 2184 mm, bending centres 2123 mm, foil 30 -> 15 um x 1100 mm, screw load 300 tf held,
  bending -40 / -20 / 0 / +20 tf read as the total (half per chock: ASSUMED); uniform 10 mm
  slices (85). ASSUMED: strip stiffness `p/(H - h)`, bite half-length 2 mm, no tension
  feedback, steel rolls, the housing reaction, and the work-roll camber that makes the strip
  flat (centre gauge = gauge 25 mm from the edge) at zero bending, 154.2 um on radius, found by
  a verified bisection and stored (the search, about 40 s, runs in a test only with
  `PHYSICROLL_SLOW_TESTS=1`). Kiss share of the screw load 35.5 % at -40 tf against "about 22 %
  of the whole" (1.61); 26.5 / 17.6 / 9.2 % at -20 / 0 / +20 tf (no published value: the
  source gives no share at zero bending). As the source states, the rolls kiss at every bending
  of the range, and the edges come out thicker than the centre under decrease bending (centre
  minus edge -0.578 um at -40 tf; "a slight concave"). The -40 tf state cycles between two
  contact sets with full steps and is reported `CONVERGED_WITH_DAMPED_STEPS`; the entry records
  every state's status. Verdict `INDICATIVE_ASSUMED_INPUTS`, not reproduced.

In both cases every solved state lies outside the range the module states for its linear strip
law (the strip gauge leaves the reference gauge by more than 10 %: the crown of the steel case
is 14-44 % of its gauge, and the held screw load leaves the foil at 17.4-17.8 um against 15 um);
the flag `STACK_OUTSIDE_LINEAR_STRIP_LAW` is in both entries. Not encoded, with the reason in the
harness: the indentation test case of P3-OGA91 (figures; the kernel is checked against
brute-force integration instead), the aluminium gauge cases of P3-IHI09 (plots; the per-pass
inputs are garbled in the extraction) and the copper-foil edge drop of P3-LEE14 (six-high,
figures only).

**In the engine: `width.roll_stack`** (SPEC23 package 3; `physicroll/band_roll_stack.py`,
called by `band_width.roll_stack_section` after the width-coupling block). Opt-in with
`width_model.roll_stack` (section 5.3); without it the section is `NOT_SUPPLIED` and nothing is
computed. Evidence-neutral: no band state, onset, screen, bite, thermal result or evidence item
reads it; `used_by_the_evidence` says so. An error inside it is the section's own `FAILED`
status; a case without a case-pass bite is `NOT_ASSESSABLE` with the reason. A strip that is not
on the mill centre was `NOT_ASSESSABLE` up to SPEC23 package 7; now the full-length model takes it
(below) and the half-model blocks of each level say why they are not formed.

*Inputs taken from the case.* Work-roll diameter twice `pass.work_roll_radius_m`; roll modulus and
Poisson ratio from `stand`; the housing stiffness `stand.housing_stiffness_n_m` (for a held screw
position); the strip law of the case bite: `p_ref = F/B`, `Q = -dF/dh/B`, `Q_in = dF/dH/B`, the
bite half-length (supplied `shape_inputs` replace `Q` and the half-length, as everywhere). Every
value used is listed with the key it came from (`geometry_used`). The work-roll camber is the
entered ground camber plus, with `include_thermal_camber` (default), the symmetric part about the
strip centre of the healthy-header steady radius growth of `width.thermal_steady`, never the
striped one: the stripes stay with the shape chain.

*Flat rolls, said (SPEC30 package 2).* With no ground camber entered the rolls are taken as ground
flat, and the result says so: `cambers.ground_camber` (`entered` false, the sentence "Made with
flat rolls: ...", and the published work-roll crowns as a reference: 40 to 90 µm by pass, basis
not stated [RG1 FT]; 40 then 60 for a battery-foil route [RG2 VP, unit printed as per mille]; 90
and 120 µm on the diameter on a 1600 mm face [RG3 VP]; read on the diameter 20 to 45 µm on the
radius). The set-up rows whose value came from the roll stack (thickness with the rolls touching,
flatness, bending range, roll kiss, edge tension, profile) carry `camber_basis`, the crown block
along the coil carries `ground_camber`, and the report says it once after the roll-stack heading
and once in the notes of the set-up table. With one camber entered the record names it and says
the other rolls are taken as flat. The mark is information: it changes no number, status, margin
or score, and the published crowns are never filled in (their basis, diameter or radius, is not
stated: a factor of two; 20 µm on the radius moves the bending for a flat strip by −37 % in one
worked example).

*Two feedback levels, always both.* `pointwise`: `K = N_x'*E_strip*xi/h`, the shape chain's
feedback [form: P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19; P3-MAS83 FT flow chart]; `kernel`: the
`no_lateral_velocity` closure of `width.shape.width_coupling` [D, re-derived in SPEC19]. A level
whose `K` is not defined (supplied shape inputs carry no slip sensitivities) is `NOT_DEFINED`
with its reason and the other level still runs. How to read them: the pointwise level is the
published mill models' form; the kernel level is this tool's second estimate; the truth for
low-order shape is not known. Neither is chosen, and the report never prints one without the
other.

*Per level.* (1) The base state, held at the case exit gauge (centre gauge): screw load, strip
force, kiss force and its share of the screw load, kiss length per side, centre and mean gauge,
crown 25 mm from the edge, edge drop, the gauge, I-unit and line-load profiles, the shapemeter
zone readings (overlap-weighted over the strip and its mirror image) and the order-0..2
coefficients of the zone readings (`flatness_control.low_order_basis`; of the slice profile,
weighted by slice width, when there is no shapemeter). (2) The kiss stiffness from a state
re-solved at +1 % screw load, bending unchanged: `-dF_kiss/dh_mean` and `-dF_kiss/dh_centre`
beside it, and the share of the load step that reaches the strip; status `COMPUTED`, `OPEN_GAP`
(zero, a number), `KISS_SET_CHANGED_WITHIN_STEP` (value given, flagged),
`NOT_DEFINED_NO_GAUGE_CHANGE` or `NOT_CONVERGED`. (3) The bending influence from a state re-solved
at +10 kN per chock under the held quantity, per kN per chock, of the zone readings, the crown and
the kiss force; statuses as in (2). Both sensitivities come from re-solved states, never from
one linear step (with the kiss active one step is not a tangent). (4) The bending at which the
order-2 coefficient is zero, over the bending range of `mill_limits` when entered, else -500 to
+500 kN per chock [D, SPEC23: analyst choice] (flag `BENDING_SEARCH_RANGE_NOT_ENTERED`): Illinois
on full warm-started solves after a verified bracket, at most 40 solves; `FOUND` (with the kiss
force and the zone reading left at the strip edge), `BEYOND_MAXIMUM_BENDING` /
`BEYOND_MINIMUM_BENDING` (flag `BENDING_FOR_FLAT_STRIP_OUTSIDE_BENDING_RANGE`),
`NOT_FOUND_IN_RANGE`, `NOT_CONVERGED`. (5) The kiss onset on the open-gap model (kiss switched
off, held at the case exit gauge): the smallest roll-surface gap outside the strip is zero at an
added parabolic work-roll camber in -200 to +200 um on radius, at a bending over the range of (4),
and at a strip width from half the strip to the shorter barrel less four overhang slices; each
its own search with `FOUND` (and the side on which the rolls touch), `ROLLS_TOUCH_THROUGHOUT_RANGE`,
`GAP_OPEN_THROUGHOUT_RANGE` or `NOT_CONVERGED`, each with its range. The onset is never a gauge.

*Held quantity when an actuator moves.* Entered (`held_when_actuator_moves`) or by rule: the screw
position (stiff-housing limit: the bearing axis is held) when `foil_gauge_control.gap_mode` is
`"position"`, else the screw load (open point O1). It changes every sensitivity (P3 open decision
4); the result says which was used and why. So switching on `foil_gauge_control` with `gap_mode:
"position"` also changes the roll-stack numbers: the stack then holds the screw position instead of
the screw load when an actuator moves (`width.roll_stack.held_when_actuator_moves`), and the
bending for a flat low-order profile reads differently. On the mill-data demo it reads about 118 /
121 kN per chock (pointwise / kernel level) instead of the committed 111 / 114 kN per chock
(Phase 4 research, repository appendix item 5, computed with the gauge section switched on);
register row L-SHAPE-23.

*Couplings, beside.* `width.shape.crown.gap_crown_from_roll_stack` (the stack's crown per level,
`used: false`; with a supplied `gap_crown_m` also `difference_to_supplied_m` against the supplied
gap crown less twice the healthy thermal crown) and `heredity_with_roll_stack` (the crown-heredity
law with the stack's crown when `entry_crown_m` and `heredity_coefficient` are given); the supplied
gap crown keeps driving `heredity` and `classification`. `foil_regime.roll_kiss` (kiss and onsets
per level) and, in every foil result, `foil_regime.kiss_onset_basis`. In `mill_limits` the bending
row becomes the bending for a flat low-order profile per level against the entered range
(`WITHIN_DECLARED_LIMIT`, `OUTSIDE_DECLARED_LIMIT` or `NOT_EVALUATED_ROLL_STACK_UNDECIDED` with
the search's own sentence), and the case pass gains `screw_load_from_roll_stack_n` per level
against the maximum force (the screw load of the state that applies: the half model's base here,
the full-length state's with a tilt, an entry wedge or an off-centre strip, section 7.16).

*Mill-data demo* (`artifacts/band_diagnosis/mill-data-demo.result.json`; case pass 50 -> 30 um,
flat ground rolls plus the healthy thermal camber, bearing and bender centres assumed 2.2 and 2.0
m, bender reacted by the housing, held quantity the screw load; default layout, 48 slices):

| quantity | pointwise | kernel |
|---|---|---|
| feedback stiffness per width | 1.4721e13 Pa | 1.4999e12 Pa |
| screw load / strip force / kiss force | 1206.5 / 1152.1 / 54.43 kN | 1228.0 / 1166.9 / 61.13 kN |
| kiss share, length per side | 4.51 %, 130 mm | 4.98 %, 130 mm |
| crown at 25 mm, edge drop 115-15 mm | 0.0554 um, 0.0175 um | 0.5199 um, 0.1630 um |
| edge zone reading (zone 23 of 24) | 140.5 I-units | 1318.9 I-units |
| kiss stiffness (mean / centre gauge), share of a load step to the strip | 3.4370e10 / 3.4410e10 N/m, 0.7207 | 3.5027e10 / 3.5412e10 N/m, 0.7168 |
| bending influence, zone 12 / zone 23, I-units per kN per chock | +0.0350 / -0.8250 (kiss length changes within the step) | +0.2344 / -7.2096 (same) |
| bending for a zero order-2 coefficient (range -250 / +400 of the mill limits) | `FOUND` +111.00 kN/chock, edge zone -95.5 I-units | `FOUND` +114.04 kN/chock, edge zone -895.9 I-units |
| onset: added camber, bending, strip width (rolls touch below each) | 12.034 um, +27.59 kN/chock, 1.4389 m | 12.559 um, +29.53 kN/chock, 1.4424 m |

These are the planner's numbers to the last printed digit (SPEC23 package 3). With a range of
-50 / +50 kN per chock the bending search gives `BEYOND_MAXIMUM_BENDING` at both levels (test).
The mill-limits bending row reads within the range at both levels (margins 289 and 286 kN per
chock to the maximum). The demo flags `ROLL_STACK_COMPUTED`, `ROLL_KISS_IN_STACK_MODEL` and
`KISS_SET_CHANGED_WITHIN_STEP` (the +10 kN bending step shortens the kiss from 130 to 110 mm per side at the pointwise level). Kiss
stiffness: the research's 4.1-4.3e10 N/m is `-dF_kiss/dh_centre` on flat rolls without thermal
camber or feedback; against the mean gauge (the gauge of the one-dimensional gauge model) the
same runs give 3.60-3.78e10 N/m [computed, SPEC23 section 0 point 6]; on this pass with the
healthy thermal camber about 72 % of a load step reaches the strip at both levels. Finding 1 of
the research, re-checked with this solver (SPEC23 section 0 point 1): the stack changes the local
transfer of a 50 mm roll bump by 2-3.5 % in the body of the strip and up to 5 % near the edge at
either level, far less than the ten-fold spread between the levels (`transfer_note`); the local
transfer stays the shape chain's.

*The incoming strip and crown heredity out of the model* (SPEC23 package 6; options, default
off). `entry_profile` (a thickness profile of the incoming strip, from the strip centre, taken
relative to its width-weighted mean) and `entry_flatness_i_units` (the incoming coil's latent
flatness, longer fibre positive, mean removed by width) enter the strip rows [derived in
SPEC23]: `s_i = p_ref - Q*(h_i - h_ref) + Q_in*(H_i - H_bar) - K*[(h_i - h_bar) - (h_bar/H_bar)*(H_i -
H_bar)] + K_e*e_in,i`, `K_e = N_x'*E` (`(N_x' + N_e')*E` at the entry-tension level). Lengths
multiply and small strains add, so the exit elongation is `eps_i = e_in,i + xi*((H_i -
H_bar)/H_bar - (h_i - h_bar)/h_bar)`; the pointwise exit tension falls by `E*eps_i` and the force
rises by `N_x'*E*eps_i`. At the kernel level the entry-flatness term is not derived (the kernel's
entry span assumes a flat incoming strip, K5): it is applied in its pointwise form there and
flagged `ENTRY_FLATNESS_POINTWISE_AT_KERNEL_LEVEL`. Per level, `with_entry_profile` gives the base
state re-solved with them (cold start, the same held centre gauge, so a flat entry gives exactly
the base state: test), its change against the flat-entry base (the one change helper), the entry
crown 25 mm from the edge on the same slice operator as the exit crown, the exit crown change,
the proportional crown `(h/H)*C_H` and the effective heredity coefficient `exit crown change /
proportional crown` (`NO_ENTRY_CROWN` without an entry crown), beside the entered
`heredity_coefficient` when there is one.

*The entry-tension level* (`include_entry_tension_feedback`, default false):
`pointwise_with_entry_tension`, `K = (N_x' + N_e')*E*xi/h` [derived from P3-OGA91 FT eq. 19], run
through every step of the two levels and reported BESIDE them; the owner's two levels are not
replaced and the couplings (crown rows, foil block, mill limits, the loop) keep using the two.
Flag `ENTRY_TENSION_FEEDBACK_LEVEL_REPORTED`.

Mill-data demo (an ASSUMED parabolic entry crown of 1 um on the 50 um entry, the planner's case):

| quantity | pointwise | kernel | pointwise with entry tension |
|---|---|---|---|
| feedback stiffness per width | 1.4721e13 Pa | 1.4999e12 Pa | 2.4194e13 Pa |
| kiss force (flat entry), share | 54.43 kN, 4.51 % | 61.13 kN, 4.98 % | 54.13 kN, 4.49 % |
| bending for a zero order-2 coefficient | +111.00 kN/chock | +114.04 kN/chock | +110.86 kN/chock |
| entry crown 25 mm from the edge (on the slices) | 0.9184 um | 0.9184 um | 0.9184 um |
| exit crown change / proportional crown | 0.5461 / 0.5510 um | 0.5356 / 0.5510 um | 0.5466 / 0.5510 um |
| effective heredity coefficient | 0.9911 | 0.9719 | 0.9920 |
| kiss force change with the entry crown | +7.86 kN | +8.03 kN | +7.85 kN |

Without feedback the same stack gives 0.6582 (test). At foil gauge the strip keeps its relative
crown, as the heredity law says for thin hard strip (eta -> 1); how close to 1 depends on the
feedback level. The planner's prototype gave 0.9983 / 0.9837 / 0.6258 (pointwise / kernel /
none) measured at the last strip slice of a uniform 20 mm layout; with that measure the
implementation reproduces the value without feedback to four digits, and the feedback levels
are 0.7 % and 1.2 % lower because the strip row of package 2 takes `h_bar/H_bar` with the
state's mean gauge (29.78 and 29.62 um) where the prototype took the reference 30/50.
All inputs but the bite are assumptions; none of this is a statement about the plant.

*Cost.* The section takes about 5 s on the development machine at the default layout (71 full
solves on the demo; 111 with the entry profile and the entry-tension level of package 6, about
7.6 s), under 1 s with the quick layout (0.04 / 0.02 / 0.02 m); a `diagnose` without the input
does no work. The mill-data demo ran 32.9 s before and 37.7 s after this
package on this container.

*Two backup rolls* (SPEC30 package 9, register L-MACH-01). The stack is symmetric top to
bottom: with a roll set of two backup rolls that differ it takes their mean, and its basis says
so with the diameter of equal bending compliance beside (-0.104 % at 750 / 720 mm). The mark
rules (section 7 of the transverse marks) test each roll: `model_prediction.per_roll` lists
both, `roll_used` and the criterion name the one kept.

*A one-sided header* (SPEC30 package 7, register L-SHAPE-26). When the healthy roll growth
differs from its mirror about the strip centre by more than 0.01 µm on the strip
(`ONE_SIDED_GROWTH_M`, a header fed from one end, entered flow factors or a layout fine at one
edge) and the stack includes the thermal camber, the full-length model is switched on as for a
tilt: `full_length_inputs.reason_full_length` reads `one_sided_header` and
`one_sided_header` gives the largest difference; `width.thermal_steady.one_sided` says the same
for any header with a layout or a feed. On the along-coil example (F1 and F2, quick profile) a
near-end feed with 6.8 % gives growth 7.793 / 7.978 µm 30 mm inside the near and far edge and a
tilt of 0.93 µm for a level strip. It costs about 2.2 s per pass on the quick profile.

*The full-length model: tilt, entry wedge, off-centre strip* (SPEC23 package 7;
`roll_stack.solve_full_stack`, `band_roll_stack.full_length_level`). The half model is used
whenever it applies; the full-length model runs only when `screw_position_difference_m` or
`entry_wedge_m` is not zero or the strip is off the mill centre (then
`levels.<level>.full_length`; otherwise it is `NOT_SUPPLIED` with the reason, and
`full_length_inputs.model_used` says `half`). Model [derived in SPEC23; P3 Part 3 item 5 made
precise]: `x` over the whole work barrel from the mill centre, slice breakpoints at both barrel
ends, both backup-barrel ends, both strip edges (and their edge zones), the strip centre and the
mill centre; each roll axis of the upper pair is `y(x) = a + theta*x + sum_j c(|x|, |x_j|)*F_j`
over the loads on the same side of the mill centre (`c` the cantilever influence of the half
model), exact for a free beam whose loads balance; unknowns `q_j`, `s_j`, `a_w`, `theta_w`, `a_b`,
`theta_b`, `R_L`, `R_R`; equations: the WR-BUR and gap-side rows of the half model with `y_b -
y_w` and no mirror term in the kernel, force and moment balance of each roll, one bearing
condition per side (a screw load, or a screw position `y_b(+-L_s/2) - R_side/k_side = S_side`,
`k_side = K_h/2` [D, SPEC23: analyst choice]) or, for the base state, the gauge at the strip
centre (linear between the slice centres beside it) with `R_R = R_L`. Stop rule, damped steps,
floors and statuses are the half model's. Frames (L7): near side `x < 0` (the barrel end `z = 0`
of the width model, `x = z - L/2`), far side `x > 0`; the tool does not know which side is the
drive side. The tilt is `S_far - S_near` of the upper pair (the lower pair mirrors it), counted
from the base state, positive opens the gap at the far end; screw loads are per side (backup
chock) and sum to the screw load; the entry wedge is the entry thickness at the far strip edge
minus the near edge, linear across the strip, through the entry-deviation path of package 6. The
cambers over the whole barrel are the entered ground camber and the healthy-header thermal camber
as computed (it moves with the strip; not made symmetric).

Per level: `base` (case exit gauge at the strip centre, equal screw loads, the entry profile and
flatness of package 6 included, no tilt and no wedge), `state` (the base state's screw positions held, the
entered tilt and wedge applied: gauge, line loads, kiss force and length per side, screw loads and
positions per side, the work-roll rotation, the exit wedge = gauge at the far edge slice minus the
near edge slice, crown and edge drop at each edge, zone readings without a mirror image and the
order-0..2 coefficients; order 1 positive = longer fibres toward the far side), `tilt_influence`
(per um of screw position difference from a state re-solved at +10 um [D, SPEC23: analyst choice,
step size], per zone, of the low-order coefficients, the kiss and the screw load per side and the
exit wedge; `COMPUTED`, `KISS_SET_CHANGED_WITHIN_STEP` or `NOT_CONVERGED`) and
`tilt_for_level_strip` (the screw position difference at which the order-1 coefficient is zero,
Illinois on full warm-started solves after a verified bracket over
`mill_limits.screw_position_difference_range_m` or -200 to +200 um [D, SPEC23: analyst choice];
`FOUND`, `BEYOND_MAXIMUM_TILT` / `BEYOND_MINIMUM_TILT` (flag
`TILT_FOR_LEVEL_STRIP_OUTSIDE_TILT_RANGE`), `NOT_FOUND_IN_RANGE`, `NOT_CONVERGED`). With an
off-centre strip the half model does not apply: each level is `FULL_LENGTH_ONLY` with its reason,
and the kiss stiffness, the bending influence and search, the kiss onsets and the heredity are not
formed (the couplings read that as a reason). With a tilt range entered, the mill-limits tilt row
becomes the tilt for a level strip per level against it (`WITHIN_DECLARED_LIMIT`,
`OUTSIDE_DECLARED_LIMIT` or `NOT_EVALUATED_ROLL_STACK_UNDECIDED`); without the full-length model it
stays `NOT_EVALUATED_NO_MODEL` with the reason (with the full-length model applying but not formed
it is `NOT_EVALUATED_ROLL_STACK_UNDECIDED` with that reason).

*Which state the pass runs in.* Whenever the full-length model applies, the pass runs in its state
(`full_length.state`), and every consumer reads that state, never the half model's `base` in its
place (`band_roll_stack.operating_state`). The mill-limits screw-load row checks the full-length
state's TOTAL screw load (both screws) against the entered maximum force, which a data sheet gives
as the largest total rolling force; the two screw loads, which differ with a tilt, are given per
side beside it and not checked (no limit per screw exists). When the full-length state was not
formed (the block failed, its base or the tilted state did not converge, or the level is not
defined) the level is `NOT_EVALUATED_ROLL_STACK_UNDECIDED` with that reason, never the half
model's load. Each row says in `basis` (and per level in `load_from`) which model its load comes
from. `foil_regime.roll_kiss` gives the full-length kiss (total and per side), the top flags for
the kiss, the strip-law range and the edge come from the full-length state, and the report's and
the guided app's kiss, edge and screw-load words take the full-length numbers. The kiss stiffness
and load-step share (gauge section, closed-gap sentence), the bending influence of the flatness
loop, the bending for a flat low-order profile (mill-limits bending row), the kiss onsets and the
crown and heredity rows exist in the half model only: with a tilt or a wedge they are kept as its
symmetric reference and every text says so (with an off-centre strip they are not formed). On a
tilt of 100 um on the mill-data demo pass (quick numerics) the half model's screw load is 1.207 /
1.228 MN and the full-length state's 1.235 / 1.255 MN at the two levels; a maximum force of
1.23 MN is exceeded at both (`tests/test_band_stack_operating_state.py`). Flags
`ROLL_STACK_FULL_LENGTH`,
`KISS_ON_ONE_SIDE_ONLY` ("In the roll stack model the work rolls touch on one side of the strip
only."), `TILT_FOR_LEVEL_STRIP_OUTSIDE_TILT_RANGE`. The flatness loop gets no tilt actuator (open
point O4); top and bottom roll pairs stay alike (O11).

Checks (`tests/test_roll_stack_full.py`, `tests/test_roll_stack_full_refinement.py`): with
symmetric inputs the full-length model reproduces the half model at both levels (gauges at slice
centres and by position, crown, edge drop, kiss force, screw load and screw position; measured
below 1e-16 m of gauge and 2.3e-13 of the kiss force); a tilt of +t and -t and a strip offset of
+e and -e give mirror-image states (1e-12 measured); force and moment balance of both rolls to
1e-9 of the screw load; a uniform camber does not turn the rolls; the three held quantities give
one state; the planner's numbers (demo pass, 20 mm uniform, screw load 1206.6 kN, `k_side` 3e9
N/m): kiss 54.8329 kN on both models; a tilt of +10 um gives screw loads 609.2 / 597.4 kN, kiss
31.70 / 23.31 kN (near / far), an I-unit slope of -11.09 per m and edge slices 151.4 / 135.9
I-units; a strip 20 and 50 mm off centre gives kiss 42.95 / 17.64 and 72.10 / 6.71 kN, all the
planner's numbers to the printed digit. Refinement: with the tilt, 20 mm against 10 mm differ by
0.94 / 1.04 % in the kiss per side; with the strip 20 mm off centre and the tilt the uniform 20 mm
layout is 2.0 / 1.3 % off 10 mm, the default layout 0.07 / 0.09 % (the edge zone matters). One
state takes 1.2-1.4 s at the default layout (96 slices) against 0.25 s for the half model.

*Mill-data demo pass with an assumed tilt* (test fixture `tests/test_band_roll_stack_full.py`,
quick layout, the two levels; no committed scenario is tilted or off centre, so every artifact
carries `full_length` as not supplied): a tilt of +10 um gives kiss 35.90 / 27.27 kN (near / far)
and screw loads 622.2 / 610.4 kN at the pointwise level; the order-1 flatness moves by -1.836
I-units per um (pointwise) and -16.90 (kernel); the strip is level at the base screw positions.
A strip 30 mm off centre gives kiss 60.06 / 18.14 kN (pointwise) and a tilt of -10.80 um
(pointwise) or -10.07 um (kernel) levels it. Cost: the section with a tilt takes about 26 s at the
default layout with the three levels of the mill-data demo (7.8 s without it), 2.9 s with the
quick layout and two levels. All inputs but the bite are assumptions.

*Edge tension indicator* (SPEC23 package 8, gap row G7; `band_roll_stack.edge_tension`). Per
level (`levels.<level>.edge_tension`, from the base state; with the full-length model also
`levels.<level>.full_length.edge_tension`, from its state) and per strip edge (`near`: toward the
barrel end `z = 0`, `x < 0`; `far`: toward `z = L`; the half model's two edges are mirror images,
reported as such): the width-weighted MEAN over the last 25 mm of the strip (weighted by the part
of each slice inside that band) of the stack's I-units, of the exit tension deviation in the
pointwise form `dsigma = -E_strip*1e-5*I` (positive = tighter than the mean exit tension; the
pointwise form at the kernel level too) and of the line load over the line load at the strip
centre (linear at the strip centre in both models, so they agree on a centred strip). The 25 mm
mean is an analyst choice [D, SPEC23]: a point value 5 mm from the edge does not settle with the
slice width (169.7 / 178.8 / 157.1 I-units at 10 / 5 / 2.5 mm edge slices [computed,
p3a/edge.py]); the mean does (143.1 / 147.2 / 149.2, pointwise). Statuses per edge: `TIGHT_EDGE`
(`dsigma > 0`), `TIGHT_EDGE_ABOVE_ENTERED_LIMIT` (above `width_model.roll_ends.edge_tension_limit_pa`,
the largest edge tension ABOVE the mean exit tension the plant accepts; flag
`STRIP_EDGE_TIGHT_ABOVE_LIMIT`), `EDGE_AT_MEAN_TENSION`, `LOOSE_EDGE` (`-sigma_x < dsigma < 0`) and
`EDGE_SLACK_OUTSIDE_LINEAR_MODEL` (`dsigma <= -sigma_x`, the mean exit tension: the edge would
carry no tension, which the linear feedback cannot describe; NO tension is given, only the
I-units, the bound `sigma_x/(E_strip*1e-5)` and the line load; flag
`STRIP_EDGE_SLACK_OUTSIDE_LINEAR_MODEL`, "At the strip edge the model's tension falls below zero;
the edge would be slack, which this model cannot describe."), and on the tight side
`EDGE_TIGHT_OUTSIDE_LINEAR_MODEL` (`sigma_x + dsigma >= k_f`, the mean flow stress of the pass:
the edge would yield, which the elastic strip law cannot describe; no tension is given, only the
I-units and the bound `(k_f - sigma_x)/(E_strip*1e-5)`; flag
`STRIP_EDGE_TIGHT_OUTSIDE_LINEAR_MODEL`; SPEC24 package 5 review: on the sheet pass S1 of the
set-up demo the indicator had read 488 and 937 MPa above a 35 MPa body, from an exit profile
about 1 and 2 um thicker over the last 25 mm of a 135 um strip). `limit_status` says separately
whether a limit was entered (`NO_LIMIT_ENTERED`: reported, not judged), met or exceeded; no limit
has a default. Context printed beside, never a default: tight edges "in excess of 1000 psi" (6.9
MPa) above the body, "approximately 500 psi or less" with edge induction heating [P3-EP199 EX].
On the mill-data demo pass (`artifacts/band_diagnosis/mill-data-demo.result.json`) the mean over
the last 25 mm is 143.1 I-units at the pointwise level, 1343 at the kernel level and 87.2 with
the entry-tension term, all beyond the 57.1 I-units at which the 40 MPa edge would go slack, so
every level reports `EDGE_SLACK_OUTSIDE_LINEAR_MODEL`; the line load there is 2.39 / 2.36 / 2.39
times the centre value. Limitations: no lateral metal flow, and the edge is where the metal flows
[SS-S21], so these are upper values; the uniform-patch half-space has an edge singularity;
pointwise tension form at the kernel level. Checks (`tests/test_roll_ends.py`): the planner's
numbers within 5 % (measured to the printed digit at 10 mm, 0.1 % at 5 and 2.5 mm), 10 mm
against 2.5 mm edge slices within 5 % (measured 4.1 % pointwise, 4.0 % kernel), the same strip
cut with a longer edge zone, coarser body or overhang slices (below 0.01 %, 0.13 %, 0.05 % in the
I-units; 0.8 % in the line-load ratio with 30 mm body slices), the full-length model on a centred
strip against the half model (1e-6 I-units), the weighted mean on graded slices, every status on
hand profiles with its sentence.

**Left out.** Top and bottom roll pairs that differ (open point O11), a tilt actuator in the
flatness loop (open point O4); a strip law beyond its
tangent; lateral metal flow; the barrel-end correction of the half-space kernel `2.4*(1 -
r_neck/R_barrel)` [SS-S8 EX, not re-read], so near the barrel end the roll surface is too stiff;
roll shifting, CVC, crossing, six-high and cluster mills; in the engine one pass only and no
feedback into the bite, the thermal model or the shape chain. Not compared with a mill. Register:
L-SHAPE-21 to L-SHAPE-26.

## 8. Process models

Integration code: `physicroll/band_process.py`; equations: `physicroll/bite_tribology.py`.
These sections appear only in v2 cases with `tribology` and/or `hardening`.

### 8.1 Lubricant, film and friction

```
eta0(T) = eta_ref*exp(-beta*(T - T_ref)),   eta(T,p) = eta0(T)*exp(alpha*p)                 [D]
h_s = 6*eta0*alpha*U_mean/(theta0*(1 - exp(-alpha*(Y_ps - sigma_back))))                     [V restated]
U_mean = (u_roll + u_strip_entry)/2,  theta0 = sqrt((h_entry - h_exit)/R_c) [D],  Y_ps = 2Y/sqrt(3)
R_c = R' (Hitchcock arc) or R (mattress bite: undeformed roll)                [BT-S3 EX; D, SPEC17]
Lambda = h_s/sqrt(Rq_roll^2 + Rq_strip^2)
  MIXED_SUBSTANTIAL_CONTACT < 1 <= MIXED_FIRST_CONTACT <= 3 < HYDRODYNAMIC   [V: Sutcliffe 2002; BT-S9 EX]
  common industrial window 0.01 <= Lambda <= 0.5                             [BT-S3 EX, BT-S9 EX]
mu(Lambda) = mu_v + (mu_b - mu_v)*exp(-Lambda/Lambda0)                                        [D] PLACEHOLDER
```

The film formula is Wilson & Walowit (1972) as restated by Sutcliffe (2002) and Le &
Sutcliffe (2000/2001) (original not read). The exponent uses the bite-entry pressure
`Y_ps - sigma_back` [D]; Sutcliffe and Le write `Y_ps` alone, Yarita (1984) writes the entry
pressure; the disagreement is recorded and the `Y_ps`-only value is reported alongside.
(The phase-1 film screen in `band_signatures.py` uses the same form with `Y_ps` alone,
flagged `FORMULA_QUOTED_FROM_MEMORY_VERIFY_BEFORE_USE` [M].) Viscosity data for
kerosene-based oils: 3.0 / 1.4 / 0.7 cSt at 20 / 70 / 130 C [V: US 4,844,830; Petroyag data
sheet], giving `beta` about 0.015 /K (20-70 C) [D]. Optional thermal thinning factor (off by
default) [V: Ghosh & Hamrock 1985 for the loading parameter; M for the factor form].

**The friction closure is a labelled placeholder, not fitted.** No closed-form mixed-film
law was found in a read source. Defaults: `mu_b` = 0.09 [V: Tabary, Sutcliffe et al. 1996,
abstract: about 0.09 at lowest speeds on aluminium strip, below 0.01 at the highest];
`mu_v` = 0.008 [D within 0.005-0.01]; `Lambda0` = 1.0 [D]. Its end values 0.09 and 0.008
match the one abstract on aluminium [BT-S6 AB], but it keeps friction near 0.09 over most of
the common industrial window, so **neither its level nor its slope with speed is supported**
(only the slope was ever meant to be used, and that is not supported either). The computed friction is shown beside the supplied one and replaces it
only with `tribology.use_computed_friction: true` (then by a fixed point friction -> bite ->
contact radius -> friction).

Lengthwise demo (`process.friction`, `process.friction_speed_curve`): final pass film
70.3 nm, film ratio 0.180, `MIXED_SUBSTANTIAL_CONTACT`; placeholder friction 0.0765 against
0.03 supplied (not used); slope -1.03e-3 per m/s at 12 m/s, mean -1.01e-3 per m/s between 2
and 25 m/s. Every schedule pass has a film ratio below 1 (0.0139 to 0.180).

The curve is formed for a forward slip of the pass under study from -0.4 to 0.4
(`bite_tribology.CURVE_FORWARD_SLIP_LIMIT`). A pass outside that range (the recipe demo's last
proposed pass, 35.1 -> 18 um at 48.7 %, has 0.432) gets no curve: `process.friction_speed_curve`
reads `NOT_ASSESSABLE` with `forward_slip_fraction`, `forward_slip_range` and a reason naming
both, not `FAILED`; the friction of the pass is unchanged, the gauge loop's speed effect reads
"not formed" with the same reason, and the report says "Friction-speed curve not assessable".

**Two corrections of SPEC17.** (1) Regime labels (BT-G8, X21): a film ratio below 1 was
labelled `BOUNDARY`. In the sources it is the condition for a good roll imprint inside the
mixed regime, and 0.01-0.5 is the common industrial window [BT-S3 EX, BT-S9 EX]; no source
read gives a film-ratio threshold for boundary lubrication, so no result carries that label.
The labels are `MIXED_SUBSTANTIAL_CONTACT` (< 1), `MIXED_FIRST_CONTACT` (1-3) and
`HYDRODYNAMIC` (> 3), with `in_common_industrial_window` beside every film ratio. (2) Inlet
angle (BT-G7, X23): for a mattress bite the film used `R*contact_radius_ratio`, but that ratio
is `L^2/(R*draft)`, not a radius, so the angle was `draft/L`, the mean slope of the whole bite.
The literature uses the undeformed-roll inlet slope [BT-S3 EX]: for a bite
`h = h1 + x^2/R_c` the inlet slope of each roll is `sqrt(draft/R_c)` [D, re-derived in
SPEC17], with `R_c = R` for a mattress bite and `R'` (unchanged) for a Hitchcock bite
(`band_process.film_radius_ratio`; key `inlet_angle_basis` in the results). The film was
over-stated by `sqrt(contact_radius_ratio)`. Battery-foil demo, before -> after (regenerated
artifact): case pass F1 film ratio 0.551 -> 0.380, film 137.9 -> 95.0 nm, placeholder friction
0.0552 -> 0.0641 (not used); F2 / ALT1 / ALT2 film ratio 0.647 / 0.444 / 0.979 -> 0.356 /
0.296 / 0.293; screen film ratio 0.564 -> 0.389, inlet angle 8.39e-3 -> 1.217e-2 rad; mean
friction-speed slope -2.04e-3 -> -1.65e-3 per m/s; speed-consistent critical speed 16.29 ->
16.77 m/s (beta 0.5), and without bite damping from "unstable at the lowest assessable speed"
to 5.16 m/s; speed-change gauge shift -8.28 -> -6.48 um. S1-S3 (Hitchcock) and the whole
lengthwise demo keep their film numbers; the demos use `use_computed_friction: false`, so no
bite or force moves.

**Oil properties (SPEC18 package 5, all optional; nothing changes unless a case enters them).**

| oil property | what is available | read tag | how the tool uses it |
|---|---|---|---|
| viscosity against temperature | data-sheet points of your oil; one published example (below) | data sheet; E6 FT | `tribology.lubricant.viscosity_table`: `ln eta0` linear in T between the points, the end slope outside [D] (flags `VISCOSITY_FROM_TABLE`, `VISCOSITY_TABLE_EXTRAPOLATED`); the single value and rate are then not used for `eta0` |
| viscosity against pressure | Barus (default); Roelands `eta = eta0*exp{(ln eta0 + 9.67)*[(1 + p/196.2 MPa)^z - 1]}`, `z` entered or `196.2 MPa*alpha/(ln eta0 + 9.67)` | E5 FT (L.3), (4.194) | `pressure_law: "roelands"` (flag `ROELANDS_PRESSURE_LAW`) changes the viscosity at pressure only; the inlet film formula keeps its Barus closed form |
| Eyring stress | 4.5 / 6.0 / 11.7 MPa at 625 / 945 / 1510 MPa and 40 C for one kerosine base oil | E6 FT | `eyring_stress_pa` + `eyring_stress_pressure_coefficient*p`: supplied only, no default |
| limiting shear stress | no value in any source; for that oil none was seen up to 0.045 of the pressure | E6 FT | `limiting_shear_stress_pa` + `limiting_shear_pressure_coefficient*p`: supplied only; below 0.045 of the mean pressure the flag `LIMITING_SHEAR_BELOW_PUBLISHED_LOWER_BOUND` |
| oil conductivity | 0.125 W/mK at ambient pressure (assumed equal to another oil by the source), 0.25 W/mK in the nip | E6 FT | context for the heat partition (a later package) |

What to enter: the viscosity table and the pressure coefficient come from your oil supplier's
data sheet. The published example (`bite_tribology.EXAMPLE_KEROSINE_BASE_OIL`, Somentor 31,
every value tagged [E6 FT]) is a base oil with no additives, not the rolling oil of a plant: it
illustrates the inputs and is never a default.

**Which pressure law.** The one foil-rolling oil with published high-pressure data
(`A9-PRESSURE-LAWS-KEROSINE`, 40 C, `eta0` 1.409e-3 Pa s, `alpha` 10.40e-9 /Pa, `z` 0.657):

| pressure [MPa] | measured [Pa s] (E6 FT) | Barus (ratio) | Roelands (ratio) |
|---|---|---|---|
| 100 (viscometer) | 3.985e-3 | 3.986e-3 (1.000) | 3.699e-3 (0.928) |
| 625 (disc machine) | 2.5 | 0.937 (0.375) | 0.180 (0.072) |
| 945 | 15.0 | 26.1 (1.742) | 1.228 (0.082) |
| 1510 | 740 | 9313 (12.6) | 24.4 (0.033) |

Neither law carries this oil from the inlet to bite pressure; the textbook Roelands law with
the index from the low-pressure slope is low by a factor 12 to 30 there (the thesis says the
same of its own fit). Barus therefore stays the default and Roelands is an option; every
result names the law used (`viscosity_law` in the friction rows when it is not the default).
If you need the viscosity at bite pressure, enter `roelands_z` or a Barus coefficient fitted
at the pressure of interest, and read any friction built on it as an order of magnitude.

The film formula is also compared with the published table of a foil pass
(`BT-G3-FILM-E6-T42`: 0.3242 / 0.1081 / 0.0540 / 0.0324 / 0.0108 um at 30 / 10 / 5 / 3 / 1 m/s
against 0.323 / 0.108 / 0.054 / 0.032 / 0.011, with one assumed speed ratio) and with the
film ratios of another (`BT-V4-FILM`: 0.209 and 1.675 against 0.22 and 1.76 at 5 and 40 m/s,
speeds and inlet temperature assumed) [run]: the same closed form, not a check of the film
physics.

**The second friction law: load sharing on a published curve (SPEC18 package 6, opt-in:
`tribology.friction_closure.model: "load_sharing_curve"`).** `mu = A*mu_c + (1 - A)*mu_v`
[BT-S9 EX; E7 FT]: `A` is the share of the surface where roll and strip touch, read from a
curve of `A` against the film ratio; `mu_c` the friction on those contacts; `mu_v` the friction
of the oil between them (`valley_model`: `constant` = `mu_v` 0.008, `eyring` = the Eyring shear
of the valley film [E6 FT (4.32)], `newtonian_capped` = a Newtonian shear capped at the oil's
limiting stress; the last two need the oil data of package 5 and the bite's mean pressure and
sliding speed). The default curve is the only published one: five points of contact ratio
against film ratio for one foil pass (20 -> 15 um, roughness 0.1 um, wavelength 15 um, one oil)
[E6 FT, Table 4.2], interpolated linearly in `ln(Lambda)`; outside its range (0.14 to 2.37) the
end value is held, not extrapolated, with the flag `FILM_RATIO_OUTSIDE_CONTACT_RATIO_CURVE`.

| film ratio | contact ratio | load sharing, `mu_c` 0.09 (slope) | load sharing, `mu_c` 0.03 (slope) | placeholder (slope) |
|---|---|---|---|---|
| 0.1 (below the curve) | 0.880 | 0.0802 (0) | 0.0274 (0) | 0.0822 (-0.074) |
| 0.2 | 0.808 | 0.0743 (-0.082) | 0.0258 (-0.022) | 0.0751 (-0.067) |
| 0.380 (battery-foil case pass) | 0.670 | 0.0629 (-0.081) | 0.0227 (-0.022) | 0.0641 (-0.056) |
| 0.5 | 0.566 | 0.0544 (-0.062) | 0.0205 (-0.017) | 0.0577 (-0.050) |
| 1.0 | 0.271 | 0.0302 (-0.025) | 0.0140 (-0.007) | 0.0382 (-0.030) |
| 2.0 | 0.061 | 0.0130 (-0.012) | 0.0094 (-0.003) | 0.0191 (-0.011) |
| 3.0 (above the curve) | 0.010 | 0.0088 (0) | 0.0082 (0) | 0.0121 (-0.004) |

[run, `tests/test_bite_tribology.py`] **The contact friction must be entered; there is no
default.** The sources give 0.013 to 0.1 (a boundary-film shear strength over pressure 0.013 to
0.036 [E6 FT p.72, derived], 0.09 [BT-S6 AB], 0.1 or a factor 0.25 [E4 EX]); the demo's
supplied 0.03 at its film ratio needs `mu_c` 0.041, 0.027 needs 0.036. It is best taken from
your mill's own records: measured roll force, torque or forward slip (friction identification,
a later package), or a strip-drawing test with your oil and roll finish. A missing value is a
validation error that says so.

**What this closure is and is not.** It is a REDUCED closure, not a mixed-lubrication model:
its shape is the published curve and its level is your entered number, so read the change of
friction with speed, not the level. Because the published curve is its INPUT, it returns the
published contact ratios exactly at the five points; that is a software identity, not a
benchmark, and no independent published friction value exists to compare it with. The
inlet analysis that would compute the curve is not built: the transcribed height-distribution
relation gives 0.91 to 0.50 of the source table's own mean film, and the four transcribed
asperity-crushing laws differ by up to two orders of magnitude away from one point
(`BT-G3-CRUSHING-LAWS`; `physicroll/asperity_contact.py` holds them as tested functions that
nothing uses). The film ratio entered is the smooth inlet film over the composite roughness,
while the table's abscissa came from the thesis's full inlet integration (its own closed-form
film is 0.79 to 1.36 of that), so the abscissa carries that much mismatch. The curve belongs
to one foil pass: another roughness, oil, wavelength or reduction has another curve.

**X22 answered.** The placeholder's level and slope have no support; the new closure has a
published shape for one foil pass and an entered level. Under the option every place that
takes friction from the closure uses it: the friction rows and the fixed point (with either
bite model), the friction-speed curve and its slope in the speed-consistent critical speed
(floored at the closure's valley friction), the speed-change gauge shift, the friction stripe
screen's conversion block; each says so (`status`, flags, `friction_closure` /
`closure_note` keys). Pass heating takes the friction used for the pass, which is the closure's
only when `tribology.use_computed_friction` replaces the supplied value.

**The speed range of the set-up check (SPEC24 package 8).** The offset law of the
speed-consistent chatter scan (section 8.4) is one helper, `band_process.offset_friction_law`:
the closure supplies the change of friction from the operating point, the friction used there
the level, floored at the closure's valley friction, with the inlet-angle radius, forward slip
and mean bite pressure held at the operating bite; a moved oil temperature or roughness enters
through the closure's own inputs. The chatter scan and the set-up check's sensitivity run both
call it (the scan's results are bit for bit those before). In the sensitivity run the exit
speed, oil inlet temperature and roll roughness get two ends, "friction held" and "friction
from the tool's unfitted placeholder law" (and "friction from the load-sharing law" when that
closure is entered); they are two of the tool's assumptions, not bounds. The transitions
research fitted force and slip measured on a steel pilot mill between 22 and 498 m/min [TR-BOE20
FT]: friction falls quickly with speed and then levels off (a plateau plus an exponential,
e-folding 0.7 to 3.3 m/s), the opposite curvature to the placeholder law, so a mill can lie
outside both ends; this shows the form of the law, not its size for aluminium foil, and the
tool's sources hold no such measurement for aluminium in kerosene (register L-FRIC-01, L-SET-11).

**A law of friction against speed you enter** (`tribology.speed_law`, SPEC25 package 1). Two
printed forms [TR 1.2 a (i), (ii): TR-ZEN15 EX after a 1952 paper, CIT; TR-MIK26 EX], anchored at
the friction `mu_op` the pass uses at its operating exit speed `u_op` [derived in SPEC25]:

```
plateau_exponential:  mu(u) = mu_op + A [exp(-u/u0) - exp(-u_op/u0)]      u0 in (0, 100] m/s, A in [0, 0.3]
power:                mu(u) = mu_op (u/u_op)^(-n),   u >= valid_from_m_s    n in [0, 2]
```

`u` is the strip exit speed (a law printed against the roll speed, as TR-MIK26's 0.4 to 2.5 m/s,
differs by the forward slip). One helper, `bite_tribology.speed_law_friction`, returns the
friction with a status: below `valid_from_m_s` it is `OUTSIDE_LAW_RANGE` and gives no value. The
law is used only as one more friction end of the exit speed in the set-up check's sensitivity run
(section 3.14); the chatter scan, the foil gauge speed sensitivity and the schedule sweep keep the
placeholder law. The steel benchmark (section 10.2, after the benchmark table) gives:
On a steel pilot mill the friction backed out from the measured forward slip falls with speed and levels off (plateau plus exponential, e-folding speed 0.736 to 1.98 m/s over four tests, fitted against roll speed; the difference to the strip exit speed is the forward slip, a few per cent here); this shows the form of the law, not its size for aluminium foil. You can enter a law of this form under Tribology; it takes the strip exit speed.
The law you enter is your statement about the mill; the tool does not check it.

### 8.2 Pass heating

```
w_pl = (2/sqrt(3))*Y_mean*ln(h_entry/h_exit)        [D]   (homogeneous, no redundant shear)
Q = w_pl*h_exit*u_exit + P_friction                  [D]   per unit width [W/m]
T_exit = T_entry + f_s*Q/(rho*c*h_exit*u_exit),  rho*c = 2.43e6 J/(m3 K)   [D]
each work roll receives (1 - f_s)/2 of Q             [D]
```

`P_friction` is the interface slip dissipation of the slab (or mattress) solution. The
strip heat fraction `f_s` is **supplied** (a computed one is reported beside it, below): foil mills put 0.11-0.33 of the
bite heat into the foil [V abstract: Yin et al. 2003]; thicker strip keeps much more [M]. The
roll heat fraction derived from it drives the roll thermal model, so the stripe heights scale
with this guess. Lengthwise demo (`process.heating.operating`): plastic power 293 kW/m,
friction power 113 kW/m, total 406 kW/m; strip 313.15 -> 368.9 K (+55.7 K); 32.5 kW/m to each
work roll.

**Computed heat partition (SPEC18 package 9, gap row A3).** Beside the entered share each
heating row carries `heat_partition`: the strip's share computed by an interface model
(`bite_tribology.heat_partition`) [D, re-derived in SPEC18; the gap row's series formula
`q = (T_s - T_r)/(1/h_c + sqrt(pi*t)/(2*e))` is its time-averaged form]. One roll side per unit
contact area, over the contact time `t_c = l_d/V_r`: a lumped strip of capacity
`C_s = rho_c*h1*u1/(2*V_r)` (half the neutral thickness per side) on a roll that is a half-space
(effusivity `e = sqrt(k*rho*c)`), coupled through the interface conductance `h_c`; plastic heat
`P_pl/(2*l_d)` released in the strip, friction heat `P_f/(2*l_d)` at the interface with **half
of it released on the strip side of the film (phi = 0.5) [D, SPEC18 analyst choice]**. 400
time steps, the half-space response exact for a flux constant over a step, the strip by
backward Euler; the share is `f_s = C_s*(T_s(t_c) - T_e)/(heat input)`, reported as computed
even outside [0, 1] (flag `HEAT_SHARE_OUTSIDE_0_1_TEMPERATURE_DIFFERENCE_DOMINATES`). With
perfect contact and equal entry temperatures it has the closed form
`T(t) = (g/e)*(2*sqrt(t/pi) - sqrt(tau)*(1 - exp(t/tau)*erfc(sqrt(t/tau))))`, `tau = (C_s/e)^2`
(`perfect_contact_strip_share`, the test of the scheme).

Inputs in the engine: contact length and forward slip of the pass's bite; the film thickness
of the pass's friction row (smooth inlet film at that bite with the case's friction closure;
the row's `interface_conductance_basis` names the bite model and the closure); `h_c =
k_oil/h_film` [row A3] with the oil conductivity of the case (default 0.13 W/mK [M], unchanged),
or `tribology.interface_conductance_w_m2k` when entered (1e3 to 1e9; models use 25-40 kW/m2K,
measurements span 7-800 [PT-T34]); roll properties of `width_model.roll` (else the defaults of
`roll_thermal.RollThermalProperties`); roll surface at bite entry = the coolant temperature
(else the oil inlet temperature), flag `ROLL_ENTRY_TEMPERATURE_ASSUMED_COOLANT_OR_OIL`. The
row also gives the share at the two published conductivities of a kerosine foil base oil,
**0.125 W/mK at ambient pressure and 0.25 W/mK in the nip [E6 FT]**
(`strip_heat_fraction_at_published_oil_conductivities`). No interface-conductance
correlation is coded: a mixed-lubrication conductance model was found only as a publisher
preview without its equations (E12 AB), the Tseng papers as abstracts (E14 AB), and the
Cooper-Mikic-Yovanovich correlation on teaching pages (E13 VP), where it is a correlation for
dry rough contacts at far lower pressures than a roll bite. The gap row's "asperity term" has
no formula in the reports and is not built.

Worked numbers (the thermal report's check case: steel `k` 43 W/mK, `rho*c` 3.6e6 J/m3K,
24 um, `t_c` 0.2 ms; `C_s` 29.16 J/m2K, `tau` 5.4929e-6 s): perfect contact 0.162070 (the
scheme 0.162060 / 0.162069 / 0.162070 with 50 / 400 / 800 steps; the report's capacity-ratio
estimate gives 0.128); a 70 nm film with 0.13 W/mK 0.2254, 200 nm 0.3352, 40 kW/m2K 0.8775,
60 % plastic and 40 % friction heat at 70 nm 0.2113; with 0.125 W/mK 0.2279 (70 nm) and
0.3414 (200 nm), with 0.25 W/mK 0.1952 and 0.2553. The roll's transient resistance
`sqrt(pi*t_c)/(2e)` is 1.0073e-6 m2K/W against 5.385e-7 for the 70 nm film: the roll, not the
film, limits the heat flow. Sheet check, 0.25 mm and 0.4 ms, perfect contact: 0.6063.
Benchmark `TM-LA19-HEAT-SPLIT`: 0.1621, 0.2279 and 0.1952, inside the measured 0.11-0.33
(film and conductivity assumed).

**The entered share keeps driving every result** unless `tribology.use_computed_heat_partition`
is true: then pass heating uses `min(1, max(0, f_s))` of each pass (flag
`STRIP_HEAT_FRACTION_COMPUTED_FROM_INTERFACE_MODEL` instead of
`STRIP_HEAT_FRACTION_SUPPLIED_NOT_COMPUTED`) and the width model's default roll heat fraction
becomes the case pass's computed `(1 - f_s)/2` (basis "computed"). The foil examples and the foil
starting point use it since SPEC29 A12, and the roll surface entering the roll gap is then the
one the pass itself heats: each work roll takes in its share of the heat and gives it to the spray,
and the share and that temperature are solved together (`band_process.coupled_heat_partition`, flag
`ROLL_ENTRY_TEMPERATURE_FROM_SPRAY_BALANCE`; the coolant or oil temperature only where no spray
coefficient is given). Otherwise each heating row
gains `supplied_minus_computed_strip_heat_fraction`, `width.thermal_sensitivity.
computed_strip_share` shows the computed share beside the rows (which keep their own shares) and
`thermal_check.computed_heat_partition` states both and the measured range.

**X4.** The entered 0.84 of the sheet demo is not supported: the computed value for that pass is
0.662 (0.663 / 0.638 at the published oil conductivities; earlier passes 0.73 to 0.78) [run,
`artifacts/band_diagnosis/lengthwise-bands-demo.result.json`]. For the battery demo the computed
share of the case pass F1 is 0.338 against the entered 0.22 (F2 0.210, ALT2 0.117); the stripe
heights stay those of the entered 0.22.

**The measured foil-mill heat split, as a record** (SPEC29 package 4,
`bite_tribology.MEASURED_FOIL_PARTITION_RECORD`; register L-HEAT-02). The only measured
foil-mill partition, held so far as an abstract (PT-T16 in the product survey, TM-LA19 in the gap
study, `yin_2003` in `bite_tribology.SOURCES`), has been read in full [L2-YIN03 FT, through a
text copy of the journal PDF whose nozzle table is damaged]; one paper, one record, three ids.
What it is: six coils of 3A21 (3003 type), 1010 mm wide, one pass 85 -> 45 um at 5.0 to 6.4 m/s
and 1280 to 1300 kN on a "1350" foil mill (the force column stands under a header that reads MN;
kN is meant [derived: 1300 MN is not a mill force]), coolant 38 C in and 42 C out, strip entering
at room temperature. Strip share per coil 0.111, 0.137, 0.136, 0.174, 0.288, 0.332; roll share
0.668 to 0.889. Method: the strip share is the heat the strip carries out, from its exit surface
temperature; the roll share is the heat the coolant carries off; the authors say the coolant
also takes heat from the strip and that part cannot be separated. What it is not: a split inside
the roll gap. It is a net balance after cooling, so a lower bound on the share the strip
receives in the roll gap [derived]; it is one foil pass of a 3xxx alloy, with no value at sheet
gauge and no interface conductance. The demos' 0.22 (L-DATA-07) and the measured high and low
of the sensitivity rows (0.33, 0.11) stay. Each measured-share row of
`width.thermal_sensitivity` (`shares[]` and `rows[]` whose basis begins "measured") carries
`published_record` pointing at this record; the row's basis words ("abstract only") are kept as
they were, because changing them is not additive.

**A closed cooling zone, as a record** (`band_thermal.CLOSED_ZONE_RECORD`, the same paper and
pass). Strip exit surface temperatures by infra-red at five points across the 1010 mm, three
nozzle states, two coils each. With every zone nozzle open or evenly set, four coil levels of
85 to 87, 82 to 83, 69 to 70 and 65 to 67 C, each flat within 2 K across the width; with the
zone nozzles closed over one part of the width (state III) the strip there is 69 to 71 C against
61 to 62 C beside it: 7 to 10 K hotter, at 85 -> 45 um and 5 to 6 m/s. Which nozzles were closed
in which state is in the damaged table, and the roll surface temperature and the flatness or
gauge that went with it are not given. The record is shown here only; a comparison with
`width.local_state` on a matching case waits for the nozzle table to be re-read (SPEC29 N.R7).

### 8.3 Work hardening

Equivalent strain `eps = prior + (2/sqrt(3))*ln(h_ref/h)` (as `physicroll.materials`). Laws:
power `sigma = sigma_y + K*eps^n` and a generalised Voce law with a stage-IV term
`sigma = s0 + (ss - s0)*(1 - exp(-eps/eps_c)) + theta4*eps` [D form; Hirsch et al., Ryen et
al. 2006, read second-hand], with the analytic pass mean. Strain-rate sensitivity is taken as
zero [M] unless a rate and temperature factor is entered (below). Literature fits shipped for reference:

| fit id | alloy, temper | law | yield [MPa] | K [MPa] | n | tag |
|---|---|---|---|---|---|---|
| `1100-O_kalpakjian` | 1100-O | Hollomon | 0 | 180 | 0.20 | [V via secondary source] |
| `5052-O_kalpakjian` | 5052-O | Hollomon | 0 | 210 | 0.13 | [V via secondary source] |
| `1050-annealed_batorfi` | 1050 annealed | Ludwik | 15.3 | 144.6 | 0.37 | [V: Batorfi et al. 2023] |

Warning carried with every fit: tensile-fitted power laws over-predict beyond `eps` about 0.3
[V: Kazaoka et al. 2015] and are not calibrated for rolling; a final pass of a schedule reaches
`eps` well above 2. The demo Voce parameters are synthetic (not fitted); final-pass flow
stress 282.6 MPa computed against 270 MPa supplied (`process.flow_stress`).

Hardening and softening data found by alloy group (gap study B3) and the anisotropy table
(B4) are in `docs/thin-gauge-products.md` ("Alloy groups: hardening and softening data found",
"Anisotropy and the plane-strain factor"; `band_products.alloy_group_reference`,
`anisotropy_reference`). They are tables only: nothing is fitted or passed to a hardening law
or a bite. A positive stage-IV slope is wrong in sign for purified Al-Fe and high-purity
grades beyond 80 % reduction [TM-LB2 EX] (gap study X2); since SPEC18 package 8 the slope may
be entered negative (below). The plane-strain
factor stays the isotropic `2/sqrt(3)`; the r-values 0.2 / 1.5 / 1.1 of one 16 um 1235-H18 foil
[TM-LB1 EX] would move it by -12 % to +1 % under Hill's 1948 criterion
(`plane_strain_factor_hill48`, [D, re-derived in SPEC17]); Hill-type criteria are known to be
poor for aluminium [M].

**Strain rate and temperature (SPEC18 package 8, gap rows B1 and X1).** The optional
`hardening.rate_temperature` (null by default; no demo has one) multiplies the computed flow
stress of each pass by

    factor = (rate/rate_ref)^m(T) * (1 - c_T*(T - T_ref)),   m(T) = m + dm/dT*(T - T_ref) >= 0

[form: TM report gap B1, "as the minimum"]; keys `rate_sensitivity`,
`reference_strain_rate_per_s`, `temperature_coefficient_per_k`, `reference_temperature_k`,
`rate_sensitivity_slope_per_k`, `provenance`, `use_rate_temperature` (true needs
`use_computed_flow_stress`). There is no default number: what has been measured, each with its
source, is

| quantity | value | conditions | source |
|---|---|---|---|
| rate sensitivity m | about 0.027 | 16 um 1235-H18 foil, 1e-5 to 1e-2 /s | TM-LB1 EX |
| m against temperature | 0.04 at 100 C, 0.07 at 200 C | 1050-H14, slow tensile tests | TM-LB10 EX |
| c_T | 0.0015 to 0.0019 /K | 1100-H18: 165 -> 145 and 150 -> 130 MPa between about 20 and 100 C, 165 -> 125 MPa at 150 C | [D from PT-T31, PT-T39]; the report states 0.15-0.3 %/K |

Worked numbers: `(1e-2/1e-5)^0.027 = 1.205036` (160 -> 192.806 MPa over the measured range;
the source reads "about 200"); `(2.6e3/1e-3)^0.027 = 1.490062` (the report's "about 1.5");
`c_T` 1.5152e-3, 1.6667e-3 and 1.8648e-3 /K from the three pairs above; at 10 m/s, contact
length 2 mm and 30 -> 18 um the mean bite strain rate `(u/l_d)*ln(h0/h1)` is 2554.128 /s, the
rate factor (m 0.027, reference 1e-3 /s) 1.489346 and, with `c_T` 0.0015 and 60 K above the
reference, the combined factor 1.355305. **The measurement stops at 1e-2 /s; rolling rates are
five decades higher** (flag `RATE_SENSITIVITY_EXTRAPOLATED_BEYOND_MEASURED_RATES` on every real
pass, by design). Rate raises and temperature lowers the flow stress: **the net of rate and
temperature at rolling conditions is not known; enter both or neither.**

Each row of `process.flow_stress.passes` then carries `strain_rate_per_s` (contact length of
the undeformed arc `sqrt(R*(h0 - h1))`, flag `STRAIN_RATE_FROM_UNDEFORMED_ARC`: strain rate
from the undeformed arc, which avoids a fixed point with the bite [D, SPEC18]),
`bite_temperature_k` (strip entry temperature plus half the strip's share of the plastic work
of the unfactored flow stress, the mid-bite strip temperature [D, SPEC18]; without `tribology`
the reference temperature and flag `BITE_TEMPERATURE_NOT_AVAILABLE_REFERENCE_USED`; the
computed heat partition of package 9 is not used here), `rate_factor`, `temperature_factor`,
`rate_temperature_factor` and `flow_stress_with_rate_temperature_pa`; a factor outside 0.2 to
5 is not used (`rate_temperature_rejected`, flag `RATE_TEMPERATURE_FACTOR_REJECTED`). With
`use_rate_temperature` true the factored value becomes the pass flow stress (flag
`FLOW_STRESS_RATE_TEMPERATURE_FACTOR_APPLIED`, also at the top level). Which consumers take it
(`process.flow_stress.rate_temperature.consumers`):

| consumer | uses the factored flow stress | how the result shows it |
|---|---|---|
| `schedule_flow_stress` | no | unchanged; its `STRAIN_RATE_SENSITIVITY_IGNORED` stays in its own result |
| every bite model (Hitchcock, mattress, half-space), case pass and schedule | yes | the effective pass flow stress (`effective_inputs`, `used_mean_flow_stress_pa`) |
| bite sensitivities | yes, perturbed about it | the rate term is not a force term of the stability calculation; `chatter.rate_sensitivity_damping` reports it (section 11.4) |
| speed-change gauge shift | yes, through the bite | the factor is not re-evaluated at the changed speed |
| pass heating | yes | plastic work from the effective flow stress |
| shape inputs and yield checks | yes | through the bite and the effective flow stress |
| the bite temperature of the factor | no | plastic work from the unfactored flow stress |

**Law forms (B2, X2).** The late (stage-IV) slope of the Voce law may be negative (down to
-5e9 Pa; the flow stress must stay positive up to strain 10), for the work softening of
purified-matrix Al-Fe and high-purity grades beyond 80 % reduction [TM-LB2 EX]; flag
`NEGATIVE_LATE_HARDENING_SLOPE_WORK_SOFTENING`. A second form, `law: tome_voce`,
`sigma = (s_v + theta4*eps)*(1 - exp(-theta0*eps/s_v))` [form: TM-LB4 EX] (keys
`saturation_scale_pa`, `stage_iv_slope_pa`, `initial_hardening_rate_pa`; pass mean by
composite Simpson with 64 panels [D]: within 1e-9 of 512 panels on passes away from the steep
start, 2e-7 to 5e-7 on a first pass from zero strain with `theta0/s_v` 13). Nothing selects a
law by alloy group: `process.flow_stress.alloy_group_context` gives the X2 sentence and no
table row, because the alloy-group table has no alloy matching of its own. No recovery term:
the gap row gives no formula for it. The logarithmic rate law of E10 is not added (no parameter
set for a foil alloy).

**Fit to pass strengths.** `python -m physicroll.band_cli --fit-hardening FILE.json` (keys
`gauges_m`, `strengths_pa`, `reference_thickness_m`, `prior_equivalent_strain`) fits the
generalised Voce law (`bite_tribology.fit_voce_to_pass_strengths`): for 60 characteristic
strains from 0.05 to 5 the law is linear in `(s0, d, theta4)` and solved by least squares
(`theta4` 0 with 3 points), the best one refined by repeated parabolas in `ln(eps_c)` (one
parabola leaves `theta4` about 1e-3 off on exact data). It prints the parameters, residuals,
RMS, the sign of the late slope and flags (`FIT_TO_ENTERED_STRENGTHS_NOT_VERIFIED`,
`FIT_UNDERDETERMINED_FEWER_THAN_5_POINTS`, `TENSILE_STRENGTH_USED_AS_FLOW_STRESS`: an
as-rolled tensile strength of a hard temper is taken as the flow stress at that strain [D]);
with fewer than 3 points it refuses (`NOT_FITTED`, outcome
`UNDERDETERMINED_FEWER_POINTS_THAN_PARAMETERS`) and returns no number. When the fitted saturation
stress equals the initial one (identical strengths: no rise) the characteristic strain has no
effect: it is null, flag `FIT_CHARACTERISTIC_STRAIN_NOT_DETERMINED` with
`characteristic_strain_reason`, and `law_rejected_by_validation` says so. A best characteristic
strain at an end of the searched grid (0.05 or 5) carries `FIT_CHARACTERISTIC_STRAIN_AT_SEARCH_LIMIT`. Nothing is written into
a case.

**Published references (SPEC29 package 6; register L-MAT-01, L-MAT-04).** None of these changes
a flow stress, a status or a demo.

- *Battery-foil hardening values* (`band_products.HARDENING_REFERENCES`) [L2-FAN22 FT, printed
  tables]: 1060 with 0.04 % Cu annealed at 0.5, 1.5 and 4.0 mm and rolled to 13 um (thickness
  strains 3.65, 4.75 and 5.73, computed from the anneal gauges): proof stress 172, 183, 196 MPa,
  tensile strength 186, 215, 223 MPa; ten 1060 and 1100 type compositions at strain 4.75: proof
  stress 169 to 211 MPa, tensile 193 to 238 MPa. Without copper the hardening rate of 1060 drops
  above a strain of about 2.5; with 0.04 to 0.08 % Cu it does not.
- *A named preset, never a default*: `band_products.hardening_preset('battery_1xxx_cu_fan22',
  prior_equivalent_strain=..., reference_thickness_m=..., use_computed_flow_stress=...)` returns
  a `hardening` section of law `voce` fitted to the three proof stresses [derived in SPEC29]. The
  tool's laws take the equivalent strain (2/sqrt(3) times the thickness strain), so the points sit
  at equivalent strains 4.21, 5.48 and 6.62; three points fix a straight line only, so the
  initial stress equals the saturation stress (no Voce transient; the characteristic strain, 1.0,
  has no effect): 129.5 MPa plus 9.97 MPa per unit equivalent strain (11.5 MPa per unit
  thickness strain, the late slope of L2 G-MAT-02), residuals +0.53, -1.13 and +0.60 MPa. Fitted
  here to three printed points of one alloy; a tensile fit, which over-predicts the rolling flow
  stress beyond about 0.3 strain (L-MAT-04); outside that strain range and for other alloys it is
  not supported. No scenario and no demo uses it.
- *Softening in storage*: for a product of `THERMAL_COLLECTOR_PRODUCTS` the softening rule of the
  recipe checks carries `recipe_checks.softening.storage_softening`, a context line, not a limit
  and without a status: "a hard 1xxx foil rolled to very large strain loses 3 to 5 % of its proof
  stress in 4 to 16 days at room temperature [L2-FAN22 FT: 1060 with 0.04 % Cu at strain 5.7,
  196 -> 186 MPa in 4 days; 1100 with 0.26 % Si at strain 5.5, 218 -> 211 MPa in 16 days]: a
  strength measured days after rolling can be that much below the as-rolled value". The report
  shows it under the softening table.
- *Published bounds of the rate term*: with `hardening.rate_temperature` entered (no demo has
  one), `process.flow_stress.rate_temperature.published_rate_bounds` lists the published terms,
  each on its own reference rate as published, and their factors at each pass's strain rate:
  `(rate/10 /s)^a1` with a1 = 0.0173 (1060) and 0.0309 (1100) [L2-WAN97 FT through a text copy;
  cam-plastometer tests on foil stock, test range and temper not stated]; `(rate/1e-2 /s)^m` with
  m = 0.027 [TM-LB1 EX; 16 um 1235-H18, 1e-5 to 1e-2 /s] (1.45 at 1e4 /s); and the form
  `1 + C ln(rate/1e-2 /s)` of L2-TAN09 (half-hard 1100 and 3003, tensile tests to 1e3 /s), listed
  but NOT entered as a value, because the research note read C off a figure by eye. The sources
  disagree; none tested H18 foil between 1e3 and 1e4 /s. Reference only: the entered factor is the
  one used.

### 8.4 Speed-consistent chatter critical speed

With friction falling as speed rises, the critical speed is the speed `u` with
`u = u_crit(mu(u))` [D], where `mu(u) = mu_used + [mu_closure(u) - mu_closure(u_op)]` (the
placeholder supplies the slope, the operating friction the level), scanned and bisected in
log speed with the inlet-angle radius of the film (section 8.1) and forward slip held at
the operating bite (`band_process.offset_friction_law`, shared with the set-up check's
sensitivity run since SPEC24 package 8). The perturbed
bites use the operating bite's model (review fix; section 10.2); scan speeds that model cannot
solve are rejected rows, and when the lowest assessable speed is already unstable the status
is `UNSTABLE_AT_LOWEST_ASSESSABLE_SPEED` with `lowest_assessable_exit_speed_m_s` (the crossing
lies at or below it), never a crossing. A crossing whose refinement stops before its bracket
closes to the tolerance (a rejected speed inside it, or the iteration limit) is
`CROSSING_BRACKETED_NOT_REFINED` with the estimate and `crossing_bracket_m_s`. Lengthwise demo (`chatter.speed_consistent`): the
higher placeholder friction below the operating speed makes Hitchcock reject the slow scan
speeds, and at the lowest assessable speed, 19.9 m/s, the pass is already unstable with
and without bite damping, so no speed-consistent critical speed is given (fixed friction
0.03: 13.85 m/s, beta 0.5; 5.16 m/s, beta 0). Before the fix those slow scan speeds fell back
to the mattress model and gave 13.30 and 8.79 m/s, mixing the two bite models.

The same placeholder slope sets the speed effect on foil gauge, `dh/du = g_mu*dmu/du` at
constant force and constant tension (section 9.5): -3.8 % of gauge per m/s on the battery-foil
case pass; the number is what the closure implies, not a mill's speed effect, and neither
closure's speed slope has been checked against a mill.

### 8.5 Friction from load, torque and forward slip

`measurement.pass_records` (case schema v2, null by default; no demo has records) takes 1 to 8
records of a measured pass: `label`, `separating_force_n` and `provenance` (required),
`forward_slip_fraction` (-0.2 to 1) and `torque_per_work_roll_nm` (optional), the pass values
that differ from the case pass (`exit_speed_m_s`, gauges, tensions, `mean_flow_stress_pa`; null
takes the case pass) and three uncertainties: force 5 %, slip 0.01 absolute and torque 10 % by
default (analyst choices [D], stated in the result). The result is
`process.friction_identification`; it is REPORTED only: no pass, lever, sensitivity or evidence
item uses it, and `declaration.calibrated` stays false because the tool cannot verify the
entered numbers. To use a value, enter it as `pass.friction_coefficient`.

**Method.** Each record is solved with the bite model of the operating bite (Hitchcock, the
experimental mattress bite or the reduced half-space bite; `bite_model` in the result), one
nominal solve at a time (`_BiteCache.state`, no sensitivities):

1. `friction_from_force`: the friction whose model force equals the measured force (secant in
   `ln mu` from the case friction, tolerance 1e-4 relative in force, at most 12 solves, inside
   0.003 to 0.3; otherwise `NOT_FOUND` with the reason).
2. `friction_from_slip`, `friction_from_torque`: the same for the measured slip and torque, on a
   9-point scan from 0.4 to 2.5 times the friction from force, the root nearest it refined by
   regula falsi; `multiple_roots` when the scan holds several.
3. `friction_joint`: the minimiser of the sum of squared normalised residuals (force and torque
   in `ln`, slip absolute, each divided by its uncertainty) over the scan, refined by repeated
   parabolas; `consistent` when every normalised residual is at most 2 in magnitude. (One
   parabola through the scan points, as first specified, lands 6 % off on exact half-space data
   and is repeated until it moves less than 1e-4 in `ln mu`.)
4. `friction_and_flow_stress`: with force and slip, the pair (friction, flow-stress scale)
   that reproduces both exactly (Newton, scale 0.5 to 2) - two unknowns from two numbers: there
   is no redundancy to check them.
5. `load_exponent_in_friction`, `slip_exponent_in_friction` (and the torque exponent) at the
   friction from force, by central differences at +-1 %.

Every single-quantity value carries a first-order interval `mu*exp(+-u)`, `u` = the entered
uncertainty divided by the local sensitivity `|d(quantity)/d ln mu|` [D, first-order
propagation]. `agreement.outcome` names the result: `MEASUREMENTS_AGREE` (joint fit
consistent and every pair within twice its combined uncertainty), `MEASUREMENTS_CONTRADICT`,
`SINGLE_MEASUREMENT` or `FORCE_NOT_MATCHED`.

**What a disagreement means.** The three values come from one constant-friction bite. When they
disagree, either a measurement is off or the bite cannot reproduce the pass with one friction
value: foil forward slip is over-estimated by constant friction, and a friction varying
through the bite is the published remedy [BT-S5 AB] (not built). A slip residual above 2 at the
friction from force gives `MEASURED_SLIP_NOT_REPRODUCED_BY_CONSTANT_FRICTION_BITE`. An
identified friction also absorbs the bite model's own error: on the published foil case the
printed model gives W_bar 78 to 134 depending on an unstated end length, about 12 % in a
friction from load and 30 % in one from slip.

**Which measurement carries the friction information.** It depends on the regime (reduced
half-space bite [run], `tests/test_band_friction_identification.py`):

| case | structure | load exponent | forward-slip exponent |
|---|---|---|---|
| published foil case, 20 -> 15 um, friction 0.03, strip spring 80 GPa | A B F | 2.461 | 0.378 |
| same, strip rigid in thickness | A B E F | 2.455 | 0.436 |
| BT-V2, 73 -> 31.39 um, friction 0.026, R 89 mm | A F | 1.570 | 2.473 |

With a no-slip zone the forward slip hardly depends on friction; the force is the better
indicator there (flag `FORWARD_SLIP_INSENSITIVE_TO_FRICTION_IN_THIS_REGIME` when the slip
exponent is below 0.5, and the slip value is marked `weakly_determined`: its interval is several
times wider than the force-based one). Without a no-slip zone the slip is the sharper indicator.
The forward slip of the reduced half-space bite is defined to elastic order only (section 10);
records whose bite carries `NO_SLIP_ZONE_CREEP_ABOVE_ONE_PERCENT` add that limitation.

**BT-V2 inverted** (benchmark `BT-V2-FRICTION-HS`): the reduced half-space bite reproduces the
measured W_bar 58 with friction 0.03063 for an assumed roll radius of 89 mm (forward slip
0.1965; 4 solves) and 0.02488 for 135 mm (slip 0.2594; 5 solves), ratios 1.178 and 0.957 to the
0.026 the source infers with its own model ("about 0.03" from mill tests [BT-S1 FT]); verdict
`INDICATIVE_ASSUMED_INPUTS`. (The root itself is 0.030636; the secant stops at 1e-4 in force.)

**Summary and contact friction.** `summary` lists the frictions from force, their median and
spread, and with two or more exit speeds the least-squares slope `d mu / d ln(u)`; the flag
`IDENTIFIED_FRICTION_DIFFERS_FROM_CASE_FRICTION` marks a median more than 20 % from the case
friction. With `tribology`, each record gets the film ratio of the bite at its friction, the
contact ratio `A` of the closure's curve (the published one by default, section 8.1) and the
contact friction `mu_c = (mu - (1 - A)*mu_v)/A` (constant valley friction, 0.008 by default;
null below `A` 0.05) [D, SPEC18: package 6's load sharing solved for the contact friction]: for
example friction 0.03 at film ratio 0.380072 gives `A` 0.6695 and `mu_c` 0.04086.
`suggested_contact_friction` is their median, with the slope against `ln(Lambda)` when the film
ratios differ by more than 20 % (one value does not fit a speed range, E7 FT); entering it in
`tribology.friction_closure.contact_friction` is your choice.

**Cost.** One record with force, slip and torque: 18 solves, 0.4 s with the mattress bite on the
battery-foil case pass; 21 solves, 5.4 s with the half-space bite (budget 42 solves, 3 s and
10 s). The app does not ask for records yet.

**How to log a record.** Take a steady window of 5-10 s at constant speed and tensions; average
the roll force (both sides) and the motor torque per work roll net of losses; measure forward
slip from the exit strip speed (laser velocimeter) and the work-roll surface speed to 0.1 %
absolute; note the gauges, tensions, speed and coil, and the oil temperature; see section 7.4
of the [coverage study](simulation-coverage-gaps.md) for the measurements the gap rows ask
for.

### 8.5.1 Friction of a route pass from its logged roll force

SPEC26 package 1 (`band_process.friction_from_force`, `route_back_out`, `route_friction`;
register L-FORCE-01 to L-FORCE-03). A plant knows per pass the gauges, the tensions, the speed
and the roll force the mill displays. A route row (`schedule[i]`) and the pass under study
(`pass`) may therefore carry `measured_roll_force_n` and leave `friction_coefficient` null
(section 5.3 for the keys). The tool then backs the friction out of the force, before the
friction section, and the run proceeds as if that friction had been entered: the schedule
sweep, the mill-limit rows, the set-up check (every checked pass takes the backed-out friction
into its own sub-state) and the along-coil block all use it. One force cannot give both flow
stress and friction: the flow stress is held as given.

**The search.** 13 frictions geometric over 0.003 to 0.3; on the first sign change of
ln(F_model/F_logged) between two accepted neighbours, Illinois in ln(friction) to 1e-6; with no
sign change, six halvings of the accepted run's edge on the side the force points to, then the
reach is stated (`ABOVE_MODEL_REACH` or `BELOW_MODEL_REACH`, with the force and friction at the
edge and the model's own reason in plain words). The secant of the pass-records identification
fails on the demo route although a root exists (from a start of 0.01 on S1 and S2, 0.05 on S3
and F2: the sheet model accepts only 0.020 to 0.065 on S1, 0.014 to 0.044 on S2, 0.014 to 0.030
on S3); that identification now falls back to this search and says `search: bracketed`.
Identity (`tests/test_route_friction.py`): forward-solved at 0.0237 and 0.0371 (not scan points)
on every demo pass whose model accepts them, the friction comes back within 1.2e-5 relative
(ten times the 1.16e-6 measured at the tolerance). 13 to 20 solves, 0.2 to 1 s per pass.

**Which model.** The model of the pass as the engine derives it at the found friction:
`bite_model` 'hitchcock', 'mattress' or 'half_space' that model; 'auto' the sheet model first
and, when it finds the force, that is the pass's model; else the experimental foil model, and if
the sheet model accepts the foil model's root the pass is not filled
(`MODEL_SWITCH_AT_THIS_FRICTION`); 'auto_half_space' likewise with the half-space model. On F1
of the demo route the sheet model accepts only 0.0095 to 0.016 and cannot reach the force, so
the foil model takes the pass; on S3 a force 10 % above the demo's is beyond the sheet model's
flattening limit and is reached in the foil model. The same force through the foil model gives
8.7 % less friction on S1, 7.0 % on S2 and 2.5 % on S3: a backed-out friction is a property of
the model it came from.

**How much the flow stress matters.** Each backed-out friction carries its two flow-stress ends
(the back-out at 0.95 and 1.05 times the flow stress, re-solved): a 5 % lower flow stress gives
11.9 % more friction on S1, 11.7 % on S2, 7.7 % on S3, 6.6 % on F1, 6.7 % on F2 (5 % higher:
-10.7, -11.0, -7.3, -6.1, -6.0 %). The flow stress is the larger risk. Measured on the demo route
with every pass logging its own strip force and the whole set-up check and along-coil block
recomputed (`docs/dev/gap-implementation/prototypes/route-friction/a08_flow_stress_split.py`):
**only the roll force against the mill's maximum is held by the logged force** (it moves at most
8.3e-7 for a 10 % different flow stress, within ten times what the search resolves); the reel
tensions, the herringbone screen and the coil timeline use neither friction nor flow stress.
**Everything else moves, the roll-stack rows included**: the roll contact outside the strip up
to 4.5 %, the bending for a flat strip 0.1 to 2.4 % (five-fold on S1, whose bending need is near
zero), the screw load 0.23 %, drive power 4.1 %, torque 1.9 %, roll speed 2.3 %, the thickness
budget 48 %, flatness up to seven-fold, the chatter limit 72 %, skidding 59 %, the edge tension
73 %, the exit temperature 0.18 %; along the coil the crown 10 %, the reel budget 9.7 %, the
speed states 31 %, the tail 15 %. The table is in the code (`band_process.FORCE_HELD_RESULTS`)
and per pass in `rests_on_flow_stress`; the moves are the demo's, not a bound for another route.

**An estimated flow stress.** Where a route row's flow stress is not known it may take the
estimated figure through an explicit action, recorded as `mean_flow_stress_estimated: true`
beside the value (`band_products.estimated_flow_stress`: the product's published as-rolled
tensile strength with its read tag, for 12 of the 29 products; else the survey's assumed 180 MPa).
It is the finished strip's strength and the same figure for every pass: earlier passes are
softer, so the estimate is too high and the friction too low there. On the demo route (180 MPa
against 150 to 180) S1 backs out 0.0193, S2 0.0222, S3 0.0269, F1 0.0289 against the true 0.03;
S1 then sits at the lower edge of the sheet model's window, its gauge sensitivities cannot be
formed and the thickness budget of every later pass is not assessable. Every sentence of such a
pass says "with an estimated flow stress". Without the marker and without a value a row is
refused, naming the three ways out (enter it; the estimate; a hardening law used for every
pass).

**Where the rolls touch.** A logged force is the load-cell force, the screw load. Where the work
rolls touch outside the strip, part of it does not go through the strip: taken whole, the screw
load of the demo's F2 (21.5 % roll contact) backs out 0.0334 against the true 0.03 (+11.4 %;
F1 +2.9 %), and the roll-force row then reads 27.5 % high on F2, the roll contact 43 % and
flatness 27 %. Every sentence says "if the work rolls touch outside the strip in this pass, the
friction is lower than this", unless the pass's own roll-stack state was read: the set-up check
reads it for every checked pass, the causes path for the pass under study only, and either
states the interval the force allows (section 3.14, "Roll force in place of friction"; on the
forces demo F2 0.0283 to 0.0334) or that the whole force is on the strip.

**Reported only.** With forward slip logged, the pair friction and flow stress that reproduce
force and slip, with its spread for a 1 % force and a 10 % slip error (on the demo route a 10 %
slip error moves the pair's friction 4 to 18 %); with torque logged, the friction from torque.
Neither is used. An entered friction is always used as entered; the backed-out value is shown
beside it with the difference. A pass with no friction after the back-out stops the run with a
message naming the pass, its force and why, and what to do ("enter a friction for this pass, or
check the logged force and the flow stress").

**Result.** `process.route_friction` (present only with a logged force): per pass, the pass
under study first, `measured`, `flow_stress_used_pa` and `flow_stress_source` (`entered`,
`estimated`, `hardening_law`; `flow_stress_estimate` for an estimate), `model`, `back_out`
(status, value, solves, reach, bracket, the models tried), `friction_used`, `friction_source`
(`entered`, `backed_out_of_logged_force`, `computed_closure`), `entered_friction` and
`difference_fraction`, `flow_stress_ends`, `pair`, `friction_from_torque`, `roll_contact`,
`rests_on_flow_stress` and `words`; `held_by_logged_force`, `basis`, `flags`, `limitations`.

### 8.6 The gauge-tolerance budget of the set-up check

SPEC24 package 6 (`physicroll/setup_targets.py`; section 3.14; register L-SET-06 to L-SET-08).
For each checked pass `k`, its own roll-gap force derivatives (the bite's thickness and tension
derivatives; friction and flow stress by central differences of the bite, as the foil gauge
control forms them, in the friction screen's own cache) give the gauge sensitivities of
`foil_gauge.gauge_sensitivities` at the held setting of the gap mode (`foil_gauge_control.gap_mode`;
without it, position control with the stand's mill modulus), with `K_kiss` = 0 (the gap open, or
the kiss stiffness entered there) and with the kiss stiffness of the roll stack of that pass at
each level (the work rolls touching outside the strip). Relative elasticities
`e_x = (x/h) dh/dx` for the entry gauge, flow stress, friction, entry and exit tension and speed
(`dh/du = g_mu dmu/du + g_Y Y m/u` with the mean slope of the friction closure's speed curve).

```
c_x       = |e_x| d_x                      own contribution of disturbance x (size d_x)
c_hin,k   = |e_hin,k| v_(k-1)              the entry gauge as pass k-1 leaves it; v_0 = stock
sum_k     = fsum(c)                        status ("every disturbance at once, worst direction")
rss_k     = sqrt(fsum(c^2))                beside ("independent"); each carried in its own form
lambda_k  = pi D_entry_coil H_stock / h_k  wavelength of the once-per-revolution hardness part
A         = |sin(pi L/lambda) / (pi L/lambda)|   mean over a weighed piece of length L
```

The hardness part (the only disturbance with a stated period) is carried apart from the rest:
the mean over a weighed piece (a class judged by weight; the piece of the record, taken as
square, or `weighed_piece_length_m`; not stated: `A` = 1, "counted at full size") and an entered
gauge loop (`|S|` of `foil_gauge.Loop` at `u_k / lambda_k`, when the loop is stable at that speed
and the tension trim it needs, the periodic variation times `h_k/|g_se|`, stays inside
`tension_trim_limit_fraction` times the entry tension) act on it alone; without either, the two
parts add up to the rule above exactly. A local class (and one whose standard does not say how
it is judged) is compared with the sum plus the larger edge drop of the two roll-model levels
over `h_k`. An absolute class is a share of the exit gauge, `plus_minus / h_k`. The carry is one
helper (`setup_targets.chain`): a pass's numbers depend only on the passes before it, and a
route given with one pass more after it, or with its first pass left out and that pass's exit
entered as the carry-in, gives the same numbers exactly (`tests/test_setup_check_targets.py`).
The linear elasticities of F1 and F2 of the demo route equal the research's re-solved ones
(P4R 3.4) within 1e-4 at 2 % steps and 1e-3 at 5 %; the speed elasticity, from the mean slope of
the friction curve, differs by 0.045 on F2. An elasticity below 1e-3 prints "no effect at this
point (below what the model resolves)". Where the sensitivity run re-solves the exit speed of a
pass (section 3.14, package 8), the speed-change row takes the speed term from those states at
each friction end instead (on F2 -0.496 with the gap open at the placeholder law's end, the
research's re-solved kind of value); the thickness sum keeps the budget's own speed term and says so.

## 9. Mill dynamics (`mill_dynamics.py`)

Status `UNVALIDATED_LINEAR_MILL_DYNAMICS_SCREEN`; wraps `chatter.py` without changing it.
The results never change hypothesis evidence.

> **Not for foil passes.** Gaugemeter control acts through roll force and an open gap. At foil
> gauge the gauge is controlled by speed and tension [TM-LC18 VP]. Do not read this section
> for passes below the closed-gap onset (section 3.2); the result carries `foil_regime_note`
> on the gauge-control section there (SPEC17 X7). Gauge control by speed and entry tension is
> [section 9.5](#95-foil-gauge-control-by-speed-and-tension-foil_gaugepy) (opt-in, SPEC19
> package 13).

**Gaugemeter AGC** [V: BISRA gaugemeter `h = S + F/M`, correction `dS = -alpha*dF/M`, IJCA
9(2); cylinder closed-loop bandwidth 20-30 Hz, Scheidl et al. 2016, Karl et al. 2011]. The
half stack gets a seventh state, the housing-spring anchor `x_s` (positive = gap opening):

```
M_b*x_b'' = K_wb*(x_w - x_b) + C_wb*(x_w' - x_b') - K_h*(x_b - x_s) - C_h*x_b'      [D]
dF_meas = K_h*(x_b - x_s),   x_s' = omega_c*(x_s_ref - x_s),   x_s_ref = -alpha*dF_meas/(2*M)   [D]
```

Static limits, **tension held constant** (reel regulators; "tension coupling off") [D]:

```
run-out e:        dh = -2e*M/(M + (1-alpha)*Q)                       [D]
bite input dF0:   dh = (1-alpha)*dF0/(M + (1-alpha)*Q)               [D]
                  (entry thickness dF0 = F_hin*dh_in; flow stress dF/dY*dY; friction dF/dmu*dmu)
```

`alpha = 0` recovers `chatter.py`; `alpha = 1` prints run-out through in full, an
amplification `(M+Q)/M` over `alpha = 0` [V: Ichiryu, J. JHPS 26(6):778]. With tension
coupling on, the constant-speed spans act as integral mass-flow control at DC [D]: run-out,
flow-stress and roll-speed inputs give `dh -> 0`, incoming gauge `dh -> (h1/h0)*dh_in`.

Lengthwise demo (`gauge_control`, alpha 0.9, 25 Hz, `M` = 5.19e9 N/m, `Q` = 1.78e10 N/m):
run-out transfer -0.451 without AGC and -1.489 with it (eccentricity amplification 3.30);
entry-thickness transfer 0.584 without and 0.193 with AGC.

**AGC-chatter interaction, and why it depends on the loop roll-off** [D, finding of this
module]. Well above its bandwidth a first-order loop lags 90 degrees, so the anchor force on
the backup roll is in phase with its velocity: an equivalent negative damping of about
`alpha*K_h^2*omega_c/(2*M*omega^2)`. Real servo-valve, oil-column and filter dynamics roll off
faster. The engine therefore reports the supplied loop and the same loop with a 25 Hz
first-order force filter (an analyst option, flag
`ANALYST_FORCE_FILTER_OPTION_NOT_FROM_CITED_SOURCE`). Lengthwise demo
(`gauge_control.chatter_with_loop`):

| loop | critical speed, beta 0.5 [m/s] | change | critical speed, beta 0 [m/s] |
|---|---|---|---|
| no AGC | 13.85 | | 5.16 |
| supplied first-order loop | 9.70 | -29.9 % (unstable at 12 m/s) | unstable at the lowest scanned speed |
| with 25 Hz force filter | 13.62 | -1.6 % (stable at 12 m/s) | 4.87 (-5.6 %) |

Which of the two applies to a real mill depends on its actual loop dynamics, which the model
does not have.

**Incoming hardness variation** [V: about 2 % cyclic, once per decoiler revolution, ABB
"Improvement of thickness tolerances"]. `dF/dY` by central differences (+-0.5 % of the flow
stress) [D], taken through the engine's own bite cache with the same bite model as the
operating pass (`sensitivity_bite_model`), so it also works for a pass solved by the mattress
model (10.2); static gauge change by the bite-input formula above (tension held constant); decoiler
frequency `n*u_e/(pi*D_coil)`, exit pitch `pi*D_coil*h0/(h1*n)` [D]. Demo
(`incoming_variation`): 2 % = 5.65 MPa flow-stress amplitude; static exit-gauge change 3.68 um
without AGC, 1.22 um with it; decoiler 2.23 Hz, exit pitch 5.39 m (first harmonic). A coil-locked
mark from reel run-out through the tension (not the hardness) is in section 9.5 (reels).

**Drive torsional modes** [D; benchmark V: J. Phys. Conf. Ser. 2419 (2022) 012027; first-mode
guidance 10-20 Hz V: Gao et al.]: free-free chain `J*theta'' + K*theta = 0`; reel inertia
reflected to the motor `J = J_motor + pi*rho*W*(R^4 - R_m^4)/(2*N^2)` [V: Soler, Isermann &
Feldmann 2008]. Roll-speed ripple enters the tension rows only:
`du_x = (1+f)*dV_r`, `du_e = (1+f)*(h1/h0)*dV_r` [D]. Demo (`drive`): modes 18.47 and 37.56 Hz,
strip pitch 0.650 and 0.319 m at 12 m/s; the computed modes replace the generic 5-30 Hz band
in the torsional rule (6.3).

**Speed-change gauge shift** [V context: Zhang et al. 2017 IJCA 10(6); formula D, tension held
constant]: `dh = (1-alpha)*dF0/(M + (1-alpha)*Q)` with `dF0 = dF/dmu*dmu` from the friction-speed
slope; `dF/dmu` is a central difference (+-2 % of the friction) through the bite cache with the
operating bite model, as for `dF/dY`. In the demo both sensitivities report
`sensitivity_bite_model` `derived_slab_hitchcock`. Demo (`gauge_control.speed_change_gauge_shift`, 6 -> 12 m/s): placeholder friction
0.0829 -> 0.0765, force -242 kN, exit gauge -4.68 um with AGC, -14.2 um without; the
absolute friction values are placeholders (8.1). At foil gauge the speed effect at constant
force and constant tension is in section 9.5 (`foil_gauge_control.speed`).

Not modelled: the cylinder as anything but a first-order loop, AGC monitor / feed-forward /
mass-flow AGC, eccentricity compensation, tension regulators between the two idealisations,
motor and drive control loops, gear backlash, strip elastic recovery, thermal effects, roll
bending and cross-width variation.

### 9.5 Foil gauge control by speed and tension (`foil_gauge.py`)

Status `UNVALIDATED_FOIL_GAUGE_LOOP_ANALYST_CONTROL_LAW`; opt-in (case section
`foil_gauge_control`, SPEC19 package 13, gaps C1 and BT-G13); evidence-neutral. The
gaugemeter section above describes gauge control by roll force at an open roll gap and stays as
it is; this section describes the gauge steered by entry tension and speed, the actuators at
foil gauge [TM-LC18 VP; TM-LC19 AB; TM-LA36 EX], and says so in `regime`.

**Sensitivities** [D, re-derived in SPEC19]. Static force balance of the linearised bite with
two extra inputs, `dF = F_h*dh + F_hin*dh_in + F_se*ds_e + F_sx*ds_x + F_mu*dmu + F_Y*dY`,
against the structure `dF = M_eff*(dh - dS) + K_kiss*dh`; with `den = M_eff + K_kiss - F_h`,
`g_X = dh/dX = F_X/den` and `dh/dS = M_eff/den`. `M_eff` is 0 for a mill run at constant strip
force (`gap_mode: "constant_force"`), the stand's mill modulus for position control
(`"position"`), or an entered value (`"supplied_modulus"`); both standard modes are always
printed side by side. `K_kiss` stands for the stiffness of the roll-to-roll contact outside
the strip at a closed gap: the model has **no closed-gap load path** (roll kiss is Phase 3,
gap BT-G2), so `kiss_stiffness_n_m` is an input, zero when not given (flag
`KISS_STIFFNESS_NOT_MODELLED_ZERO_USED` in or below the closed-gap onset range). Zero is right
only when the camber keeps the gap open: for the demo mill with flat rolls the roll stack gives
about 3.4e10 N/m (section 7.16: 3.437e10 N/m against the mean gauge at the pointwise level and
3.503e10 at the kernel level on the mill-data demo pass, `width.roll_stack.levels.<level>.
kiss_stiffness`). **With the roll stack, its kiss stiffness is shown beside** (SPEC23 package
4): `foil_gauge_control.with_roll_stack` gives per level the kiss stiffness `-dF_kiss/dh_mean`
from a +1 % screw-load step of the stack, the value against the centre gauge beside it (section
0 point 6 of SPEC23: the research's 4.1-4.3e10 N/m was against the centre gauge on other runs),
the share of a load step that reaches the strip, and `gauge_sensitivities` of the selected gap
mode with it (with the percent block); `compared_with` says whether the main sensitivities use
an entered value or zero, `ratio_stack_to_entered` compares with an entered value
(`ratio_status: ENTERED_ZERO` for an entered zero). Frame: `gauge_sensitivities` takes `K_kiss`
against the uniform gauge of a one-dimensional model, so the stack's value is formed with the
mean gauge. The main sensitivities, the loop and the disturbance rows keep the entered value or
zero (flag `KISS_STIFFNESS_FROM_ROLL_STACK_REPORTED_BESIDE`; `KISS_STIFFNESS_NOT_MODELLED_ZERO_USED`
still describes the main ones). A stack whose gap stays open gives 0 ("the gap stays open in the
stack: no kiss stiffness"). At constant strip force every `g_X` falls by the factor
`-F_h/(K_kiss - F_h)`, which equals the stack's own load share to the strip: on the mill-data
demo pass 0.7207 (pointwise), and `dh/ds_e` -5.49e-14 becomes -3.96e-14 m/Pa
(`tests/test_band_stack_couplings.py`). What this
section may claim about closed gap is only this: the sensitivities at constant force and
constant tension of the open-gap foil bite. `F_mu` and `F_Y` come from the bite model actually
selected (analytic derivatives of the reduced half-space bite, else central differences of the
operating bite model; `sensitivity_bite_model`, `sensitivity_basis`), and the bite's flags are
repeated in the section. Battery-foil case pass (mattress bite of the demo; mill modulus
2.3077e9 N/m, strip modulus 8.8665e10 N/m, `dh/dS` 0.0254):

| sensitivity | constant strip force | position control |
|---|---|---|
| `dh/ds_e` | -5.4948e-14 m/Pa (-0.183 % of gauge per MPa) | -5.3555e-14 |
| `dh/ds_x` | -8.5384e-14 m/Pa | -8.3218e-14 |
| `dh/dmu` | 6.9569e-4 m (0.696 % per 1 % friction) | 6.7804e-4 |
| `dh/dY` | 1.5110e-13 m/Pa (0.881 % per 1 % flow stress) | 1.4727e-13 |
| `dh/dh_in` | 0.4397 | 0.4286 |

**Speed and oil temperature.** `dh/du = g_mu*dmu/du + g_Y*Y*m/u`, with `dmu/du` the mean
slope of the friction closure's speed curve (`process.friction_speed_curve`, needs
`tribology`) and `m` the rate sensitivity of `hardening.rate_temperature` (else the rate term
is 0); `dh/dT_oil = g_mu*dmu/dLambda*Lambda*(-beta)` (section 7.8). The speed effect rests
entirely on how friction falls with speed: by default that slope is the placeholder closure's,
which is fitted to no mill, or the load-sharing closure's with the contact friction you enter;
neither has been checked against a mill. The result says this in plain words beside the number
(`speed.words`, flag `SPEED_EFFECT_FROM_PLACEHOLDER_FRICTION_SLOPE`). On the battery-foil case
pass the placeholder slope -0.0016462 per m/s gives -1.145e-6 m per m/s, -3.8 % of gauge per
m/s: what this closure implies, not this mill's speed effect.

**The loop** [D, SPEC19: analyst design; the sources give the structure, no gains or
equations]. Exit gauge -> integral entry-tension trim (fast, limited to
`tension_trim_limit_fraction` of the entry tension) -> speed (slow, at most
`speed.ramp_limit_m_s2`, while the trim is held at its limit). Per unit of gauge error, without
limits, `L(s) = (w_c/s)*1/(1 + s/w_T)*G_gauge(s)*exp(-s*theta)`, `theta =
gauge_distance_m/u_exit`, `w_T = 2*pi*tension_loop_bandwidth_hz`, `G_gauge` the thickness-gauge
transfer of section 11.6 (`band_sensors.gauge_transfer`: the first-order lag, and the spot
average when `measurement.thickness_gauge` describes the gauge), `w_c` entered or
`0.5/(theta + tau_g + 1/w_T)` (about 60 degrees). `S = 1/(1 + L)` is the gauge error left of a
disturbance. With `smith_predictor` (a perfect model) the internal model is the tension loop
and the gauge LAG only, without the spot average: a spot centred on the gauge position needs
samples from the future of the undelayed model, so it cannot be built there, while the removed,
delayed model output does carry the spot (its window lies inside the delay). Then
`S = 1 - spot(jw)*T1(jw)*exp(-jw*theta)`, `T1 = L1/(1 + L1)`, `L1 = (w_c/s)*1/(1 + s/w_T)*
1/(1 + s*tau_g)` (no delay, no spot), `w_c = 0.5/(tau_g + 1/w_T)`; the error sees only `L1`, so
the margins, crossovers and phase come from `L1`, and the spot only filters what the loop is
told (`loop.loop_structure` names the structure; the time run implements the same one, checked
in `tests/test_model_cross_checks.py`). Without a spot this is the earlier
`S = 1 - T0*exp(-s*theta)`; before review round 10 the frequency results put the spot inside
the design loop while the time run did not (at 0.5 Hz, `|S|` 1.958 reported against 1.628
simulated for a 1 m spot). Margins, the band
the loop reduces and the peak of `|S|`: a scan of 1200 frequencies (1 % resolution) brackets
each crossing and the peak, bisection (golden section for the peak) refines it, and the REFINED
values are the ones reported at the top level of `loop`, used for `stable` and quoted in the
report, the app card and every flag or reason text; the scan samples stay beside under
`loop.scan` (review round 11: before, `stable` and the quoted margins were the scan sample after
each crossing, which near the boundary can lie on the other side of it:
`Loop(1, 1, 0, 5, integral_crossover_rad_s=1.524)` was called unstable with a phase margin of
-0.852 degrees while its refined margins are +0.0095 degrees and 1.0001). A slow loop whose crossing lies below the first scan point
(0.01 rad/s) is bracketed below it (down by decades to 1e-9 rad/s, then the same bisection): the
refined value is then given in both the scan and the refined keys, with
`crossover_below_scan_start` (likewise `phase_crossover_below_scan_start`,
`attenuation_edge_below_scan_start`) true, and the peak of `|S|` is searched from a decade below
the lowest such crossing. A gain crossover not found within the bound leaves the phase margin
null and `stable` null (not assessed, not unstable); the time runs are then not made, with the
reason "the gain crossover was not found". Three numbers the plant must supply: where the gauge is
(`gauge_distance_m`), how fast it reads (`gauge_time_constant_s`, under 10 ms [TM-LC24 VP]),
and how fast and how far the tension can be trimmed (`tension_loop_bandwidth_hz`,
`tension_trim_limit_fraction`). Battery-foil case pass, gauge 1.5 m at 13 m/s, 10 ms, tension
loop 5 Hz (assumed): `theta` 0.1154 s, `w_c` 3.180 rad/s (0.506 Hz), phase margin 61.5
degrees, gain margin 3.34 at 10.06 rad/s; `|S| < 1` below 0.516 Hz; peak 1.565 at 1.13 Hz
(refined; the scan samples 61.4 degrees, 10.08 rad/s, 0.521 Hz).
**Finding 8**: at the entry coil's once-per-revolution frequency (7.8 m/s, 1.0 m: 2.483 Hz) the
loop amplifies a tension ripple 1.123 times (a 20 s time run: 1.13); a ripple from 0.1 mm of
coil run-out (93966 Pa, SPEC19 package 14, an input here) gives 0.0172 % gauge ripple open loop,
0.019 % with the loop (`foil_gauge.tension_ripple_gauge`). A 1 % entry gauge step (0.5 um)
gives 0.2199 um at the exit at first, within 5 % after 0.54 s with 4 % overshoot without
limits, and needs 4.00 MPa of trim, 114 % of a 10 % limit on 35 MPa: the trim saturates.
Time runs: explicit steps `dt = theta/max(40, ceil(theta/1 ms))` (at most 1 ms and the dead
time a whole number of steps; before round 11 `min(1 ms, theta/40)` with the delay rounded to
the nearest step) for 20 s (at most `TIME_RUN_MAX_STEPS`
= 200000 steps: a dead time below 4 ms gives `TIME_RUN_NOT_MADE_TOO_MANY_STEPS` and no time run,
the frequency results kept); statuses `SETTLED`,
`TRIM_SATURATED_HELD_BY_SPEED`, `TRIM_SATURATED_ERROR_REMAINS`, `OSCILLATING`,
`NOT_SETTLED_WITHIN_HORIZON`; settings with a refined phase margin at or below 0 (or gain
margin at or below 1) are reported as `UNSTABLE_LOOP_SETTINGS` with the crossover frequency and
not run. `loop.stability_status` is `STABLE`, `MARGINALLY_STABLE`, `UNSTABLE` or `NOT_ASSESSED`:
a stable loop with a phase margin below 10 degrees or a gain margin below 1.5 (3.5 dB; analyst
choices `MARGINAL_PHASE_MARGIN_DEG`, `MARGINAL_GAIN_MARGIN`) is stable on paper and rings for a
long time in practice; it carries `MARGINALLY_STABLE_LOOP_SETTINGS` ("The entered gauge-loop
settings are stable, but only just ...") and the report and the app card say so, and its time
runs ARE made. The gauge spot is centred on the gauge, so with the gauge control it may be at
most twice `gauge_distance_m`: a longer spot would reach back past the roll gap, a geometry that
cannot exist, and validation refuses it naming both lengths (`foil_gauge.check_spot`, also in
`Loop` for direct callers). Before round 11 the time run silently shortened such a spot to
twice the distance while the frequency results kept it (a 1 m spot at 0.1 m: `|S|` 1.0 at 1 Hz
reported, 1.113 simulated).
With no entry tension (or a zero trim fraction) the trim range is zero: each disturbance row
has `trim_share_of_limit` null, `trim_saturates` true whenever a trim is needed and the reason
"no entry tension to trim: the tension trim cannot compensate for this disturbance", flag
`FOIL_GAUGE_NO_TENSION_TRIM_RANGE` ("The entry tension is zero (or no trim was allowed), so
there is no tension to trim: the tension trim cannot correct a gauge change here."); the run
with limits holds the trim at zero, so only speed acts. When the gauge does not respond to entry
tension (`dh/d(entry tension)` zero) the trim rows are null with a reason, flag
`FOIL_GAUGE_TENSION_TRIM_NOT_ASSESSABLE` ("The gauge does not respond to entry tension in this
bite, so the tension trim needed for a gauge change cannot be worked out."), and no time run;
the sensitivities and the loop analysis are given in both cases.
The result also gives the gauge error left at the roll, coil and chatter-onset frequencies and
rows for a 1 % entry gauge, 1 % flow stress, 1 % friction, 1 K oil and a 10 % speed change
(open-loop gauge change, trim needed and its share of the limit, the speed change that would
replace it). Report: block "Gauge control by speed and tension" after the gaugemeter block,
which then points to it.

**Reels and coil run-out** (SPEC19 package 14, gap C2; `foil_gauge_control.reels`) [D,
re-derived in SPEC19]. The strip spans of the chatter model end at constant-speed nodes and
stay so; this block adds, beside them, what is at the far end: the reel with its inertia on the
reel shaft, `J = N^2*J_motor + J_coil` (`mill_dynamics.reel_inertia_kg_m2`, which is at the motor
shaft, times `N^2`, N = motor speed / reel speed = `gear_ratio`; it changes with the coil
radius; `motor_inertia_kg_m2` is entered at the motor shaft), the span as a
spring, the bite as a damper and coil run-out `e_c` as the input. Entry side (the exit side
with its own signs, the exit gauge and the exit slip sensitivity):
`s_e' = (E/L_e)*(du_e - R*dw - v_d)`, `du_e = k_e*s_e`,
`k_e = u_e*((f_se + f_h*g_se)/(1 + f) + g_se/h1)` (negative: the bite gives way),
`J*dw' = A*R*s_e - dM`, `v_d = w_rev*e_c*sin(w_rev*t)`, `w_rev = u_e/R`, so
`s_e(jw)/v_d = -(E/L_e)/(jw + lam_b + (E/L_e)*A*R^2/(J*jw))`, `lam_b = -(E/L_e)*k_e`,
coil-on-span frequency `w_n = sqrt((E*A/L_e)*R^2/J)`, damping ratio `lam_b/(2*w_n)` (a bite
whose strip speed rises with the span tension gives a negative ratio: reported as
`REEL_SPAN_NEGATIVELY_DAMPED_BY_BITE` with `negative_damping_note`, not refused), gauge
ripple `|g_se|*|s_e|*|S(j*w_rev)|`. The regulator is the tool's own: `"none"` or `"direct"`, an
ideal high-pass `s/(s + w_b)` on the tension with the entered bandwidth [D: the simplest form
of "cannot attenuate a once-per-revolution disturbance near its own bandwidth"]. A resonance
of the coil on the span is a result: its frequency, its damping and where during the coil it
meets the once-per-revolution forcing (`radius_sweep`, 8 radii from the coil radius to the
core, `resonance_crossing` where the two frequencies come within 10 % while the damping ratio
is below 0.5, or cross between two radii; flag `COIL_ON_SPAN_RESONANCE_CROSSED_DURING_COIL`).
Battery-foil case pass, entry coil radius 0.5 m, core 0.15 m, motor 50 kg m² (assumed), span
3 m, run-out 0.1 mm: `k_e` -1.649e-8 m/s per Pa; leak rate 384.7 1/s (2.6 ms); reel inertia
365.5 kg m²; coil-on-span 4.925 Hz, damping ratio 6.2; once per revolution 2.483 Hz; run-out
speed 1.56e-3 m/s; tension ripple 93966 Pa (94551 Pa with the reel speed held); gauge ripple
5.163e-9 m (0.0172 %) open loop, 5.798e-9 m with the loop. **Finding 8, second part**: the
resonance is overdamped here because the bite's slip and gauge give way to tension (the leak
rate); a bite much less sensitive to tension, as at a closed gap, would lower the damping and
let the resonance show. What a plant person would see (`band_connection`): a tension ripple
the regulator cannot remove writes a gauge mark locked to the coil, one per revolution, at an
exit pitch that changes with the coil diameter (`exit_strip_pitch_m` per sweep radius: shorter
as an entry coil unwinds, longer as the exit coil builds). The coil-locked hypothesis keeps
its own rules (6.3); this block does not enter the tally.

**Pass chaining** (gap C8; `foil_gauge_control.pass_chain`). A thickness ripple of pitch `p`
on the entry strip of a pass passes at `f = u_e/p`; exit amplitude `a_out =
|g_hin|*|S(j*2*pi*f)|*a_in`, exit pitch `p*h0/h1`; the exit ripple of pass `n` is the entry
ripple of pass `n + 1`, and the relative ripple `a/h` changes by `|g_hin|*(h0/h1)*|S|` per pass
(0.733 statically on the battery-foil case pass: `|g_hin|` 0.4397, `h0/h1` 1.667). Chained:
the schedule rows in order from the first, each starting at the previous row's exit gauge
(the chain ends at a row without a bite, with its reason, or at the first row that does not
continue the route); ripples: the first pass's entry-coil circumference (from `reels.entry`,
else `kinematics.entry_coil_diameter_m`) and each of `ripple_pitches_m`. Assumed: the whole
coil passes from one pass to the next (no trimming or splicing, amplitudes only, phases not
tracked); the case pass's loop settings and crossover for every pass, the dead time following
each pass's exit speed; the gauge sensor's transfer is not applied in the chain. A chained
ripple within 10 % of a pass's chatter onset frequency (`schedule_sweep`) or of its loop's
peak is flagged (`ENTRY_RIPPLE_NEAR_STAND_RESONANCE`, `ENTRY_RIPPLE_NEAR_TENSION_LOOP_PEAK`)
and listed in `resonance_meetings` with the pass and the speed; a cumulative relative ratio
above 1 sets `RELATIVE_RIPPLE_GROWS_FROM_PASS_TO_PASS`. Cost: a few milliseconds; the bites
are the schedule sweep's (no new bite derivation), so the quick profile changes nothing here.

Not modelled: a closed-gap load path; decoupling, adaptive and feed-forward control and any
vendor's controller; reel friction, binding and ovality harmonics; a speed slope of friction measured
on a mill. Benchmark: `BT-G13-SPEED-EFFECT` is a reference record (the BT-V4 speed curves
[BT-S3 EX] are not digitised; section 13).

## 10. Thin-gauge roll bite

### 10.1 Where the Hitchcock path stops

The bite sensitivities normally come from the slab model with circular Hitchcock flattening
(`chatter.derive_bite_response`), which is rejected above a contact radius ratio of 1.5
(`max_radius_ratio`, may be raised to 3.0 with the flag
`HITCHCOCK_RATIO_BEYOND_REVIEWED_ENVELOPE`) and rejects with "sticking model required" when
Coulomb shear exceeds the shear yield. Probe on the demo mill (R = 0.2 m, width 1.5 m, 30 %
reduction, tensions 10 / 11 % of flow stress, 64 cells; phase-1 probe, not a demo file):

| flow stress | friction | entry gauge that still derives | first rejected (reason) |
|---|---|---|---|
| 270 MPa | 0.03 | 0.30 mm (ratio 1.453) | 0.25 mm (ratio 1.536) |
| 270 MPa | 0.05 | none of 0.10-0.30 mm | 0.30 mm (ratio 1.654); 0.15 mm and below: sticking model required |
| 150 MPa | 0.03 | 0.15 mm (ratio 1.408) | 0.10 mm (ratio 1.644) |
| 150 MPa | 0.05 | 0.20 mm (ratio 1.467) | 0.15 mm (ratio 1.721); 0.10 mm: sticking model required |

For hard alloys the derived path stops at about 0.3 mm entry gauge and only at low friction.
Passes below 0.3 mm carry the flag `THIN_GAUGE_BELOW_REVIEWED_SLAB_DOMAIN`. On the softer,
smaller-roll foil demo mill Hitchcock still solves 0.135, 0.085 and 0.050 mm exit gauge and
rejects 0.030 mm (section 3.3).

**Domain limits** (SPEC12 stage A): the slab and Hitchcock path (`chatter.BitePass.validate`)
keeps an exit thickness of at least 2e-5 m (its **20 um floor**) and a reduction between 0.02
and 0.5, so `bite_model: "hitchcock"` rejects a thinner or heavier pass. The mattress model
(`foil_bite.py`) accepts an exit thickness down to 8e-6 m (`BITE_FLOOR_M`, the **8 um floor**;
the engine checks it first and reports `EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR`) and a reduction
up to 0.65. The floor is a guard on the strip in the roll gap, which a single sheet of 8 um and
a doubled pack of 2 x 4.0 um (one strip of 8 um) both meet; it is not the gauge to which the
model solves: at friction 0.03 on the battery-foil demo mill the mattress foil model's solved
range ends near 11 um exit for a 42 % pass [TF Part 2.2, run on the tool]. Between 8 and 20 um, and between 50 and 65 %, its bite is in the **extended
domain**, flagged `EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_DOMAIN` and
`REDUCTION_ABOVE_50_PERCENT_EXTENDED_BITE_DOMAIN` and, below 20 um, given a credibility mark
against the force range reported for battery-foil passes (section 3.3). Below the 8 um floor no
bite exists for the pass, whatever `bite_model` says.

**The gauge floors by kind of last pass** (SPEC29 package 2, `physicroll/thin_gauge.py`,
`FLOORS`; register L-THIN-01). A second table, separate from the 8 um guard: what the tool
builds to, covers with a mark and refuses, by kind of last pass, as a gauge PER SHEET at the
exit of the last pass. It is the owner's scope decision on the research's reading of published
reports [LG Part 5.1 of `thin-foil-lowest-gauge.md`], not a physical limit; no cell was
measured on a mill.

| kind of last pass | built to | covered, with a mark | refused |
|---|---|---|---|
| single sheet (both sides bright) | 8 um and above: producers' statements of volume [TF-STD25 VP, TF-SMM25b VP, LG-CBEA24 VP], two patent set-ups ending at 8 and 9 um [TF-CN1207 EX, LG-CN45B EX]; no standard read below 8 um; no measured pass | 6 um to below 8 um: 7 um stated as produced by few, 6 um an open question; no published set-up [LG-CBEA24 VP, TF-SMM25b VP, TF-CBEA23 VP] | below 6 um: no report as product or trial; two patents call 4.5 um single sheet beyond the rolling limit [LG-CN45B EX, LG-CN2019 EX] |
| doubled (two sheets, one matt side each) | 4.5 um per sheet and above: a product standard [LG-GB22642 EX], producers' sheets and a mill builder [TF-AMC VP, TF-SAM VP, LG-CNMN21 VP, LG-ACH VP], patents with schedules [LG-CN45B EX, TF-CN2022 EX, PQF-CN102 EX] | 4.0 um to below 4.5 um per sheet: a standard's lower limit [TF-GB3198 EX], one review [LG-FUK90 EX], two patents (one abstract only) [TF-CN1028 EX, LG-CN6L AB], trade statements [LG-BM06 VP, TF-SMM21 VP, TF-CBEA23 VP] | below 4.0 um per sheet: not reported as a product of a foil mill; laboratory and other-process evidence only [TF-NIE24 FT, LG-KIT89 EX, LG-LAB VP] |

As a strip in the roll gap the two "built to" floors are strips of 8 and 9 um, and a pack of
2 x 4.0 um is a strip of 8 um; only a single sheet of 6 to below 8 um needs a roll gap below the
guard (`ROLL_GAP_REACH_M`, 8 um today), so it has none yet. With the kind of last pass not known
(`reject_register.last_pass_doubled`: the entered `material.final_pass_doubled`, else the
catalogue's yes / no) a gauge from 4.0 to below 8 um reads `NEEDS_KIND` ("enter whether the last
pass is doubled"); below 4.0 um every kind refuses, from 8 um up every kind is built to. The
engine writes the record of the pass under study as `foil_regime.gauge_floor` (kind and where it
came from, level, evidence, sources, sentence, and a flag inside the block:
`GAUGE_FLOOR_COVERED_WITH_MARK`, `GAUGE_BELOW_FLOOR_REFUSED` or
`LAST_PASS_KIND_NEEDED_BELOW_8_UM`; none when built to); for a pass under study below the guard
the floor sentence is added to `below_bite_model_floor.text`, and for a doubled case that text
says that the guard is on the strip and that the pack is not modelled, only shown as an estimate (SPEC29 package 12). The set-up check
writes the same record as `gauge_floor` on each checked pass's model-domain row (the last
checked pass takes the kind of last pass, every other pass is a single sheet; the row's status
and reason are unchanged). The recipe search reads it for the product gauge (section 3.14.2):
accepted from 4.0 um per sheet; a single sheet from 8 um (closed); 6 to below 8 um single sheet
"covered with a mark, not proposed: the roll gap reaches 8 um"; refused below the refuse floor
with the floors' sentence; below 8 um with the kind not known the kind is asked for; a doubled
product is searched to the gauge before doubling, which must be one the roll gap reaches, and a
gauge per sheet of 4.0 to below 4.5 um adds the mark to the doubled block's sentence.

**Where a pass's roll gap comes from** (`bite_source` on every entry of
`foil_regime.schedule_bites` and `foil_regime.extended_bite_domain.passes`, and for the pass
under study inside `foil_regime.gauge_floor`, also when it has no roll gap):
`DEFAULT_FOIL_MODEL` (the experimental mattress model), `SECOND_FOIL_MODEL_ONLY_UNVALIDATED`
(only the reduced half-space model gave it, not validated), `NO_ROLL_GAP` (no model gave a
result: every part that needs one is not assessed); a sheet-gauge pass reads
`SHEET_GAUGE_MODEL` and supplied values `SUPPLIED_ROLL_GAP`. Each carries its sentence.

**Published force records by gauge** (SPEC29 package 3, `thin_gauge.FORCE_RECORDS`,
`force_records_view`; register L-THIN-02). Beside the credibility mark, which stays the
0.9 to 2.3 kN/mm range of section 3.3 with its gate (L-BITE-14; open point O1 of SPEC29), every
marked pass carries `force_records`: the published records of single-sheet passes in its class
of strip exit gauge (below 10, 10 to 13, 13 to 20, 20 to 50 um, lower end included; a record
printed with a range of exit gauges is classed by its thinnest exit) [D, SPEC29: analyst
choice], its `position` against their span of force per strip width (`INSIDE_PRINTED_RECORDS`,
`ABOVE_PRINTED_RECORDS`, `BELOW_PRINTED_RECORDS`, `NO_RECORD_FOR_THIS_CLASS`), the count of
records and how many have a printed width, the records of other kinds of pass in the class
(counted, not compared), the line "printed forces are load-cell totals; with the rolls touching
beside the strip part of the load passes roll to roll (L-BITE-15): force per strip width is an
upper bound on the strip's share", and, only when no mill force limit is entered
(`mill_limits.max_separating_force_n`), the mill-capacity reference of about 3 to 6 kN/mm
derived from builders' force and width ranges [LG-HY VP, LG-VIG VP; derived]
(`ABOVE_MILL_CAPACITY_REFERENCE` above 6 kN/mm, `INSIDE_MILL_CAPACITY_REFERENCE`,
`BELOW_MILL_CAPACITY_REFERENCE`). The roll gap of the tool is one sheet of the entered gauge, so
it is compared with single-sheet records. The keys sit on every schedule row, gauge-trend row,
friction-stripe row and extended-domain entry that carries `bite_credibility`, in
`case_bite_credibility`, and on the set-up check's model-domain row of a marked pass; the
report's foil part adds one sentence after each pass it marks not credible. Nothing here changes
a number, a mark or a status. In the demos the 12 um pass ALT2 (6.19 kN/mm) has no single-sheet
record in its class and lies above the capacity reference where it is shown; the 18 um final
passes (1.54 and 1.96 kN/mm) lie inside the one single-sheet record of their class and the
recipe's P4 (1.29 kN/mm) below it.

| source, read level | kind | pass (gauge per sheet) | class (strip exit) | force as printed | width | kN/mm (per strip width unless said) | lacks |
|---|---|---|---|---|---|---|---|
| TF-CN1207 EX | single | 13.8 → 8 µm | below 10 µm | 3000 to 4500 kN | not printed; 1.2 to 1.6 m assumed in TF Part 3.1 | 1.88 to 3.75 | strip width, exit (rewind) tension, forward slip, ranges, not one operating point |
| TF-CN1207 EX | single | 30 → 13.8 µm | 13 to 20 µm | 2300 to 3500 kN | not printed; 1.2 to 1.6 m, the range TF Part 3.1 assumes for the same patent's last pass [D, SPEC29: analyst choice] | 1.44 to 2.92 | strip width, exit (rewind) tension, roll diameter of this pass, forward slip, ranges, not one operating point |
| LG-CN45B EX | single | 19 → 9 µm | below 10 µm | 1800 ± 100 kN | not printed; 1.0 to 1.6 m assumed in LG Part 4.3 | 1.06 to 1.9 | strip width, roll diameter, speed, forward slip |
| LG-CN45B EX | doubled | 2 × 9 → 2 × 4.5 µm | below 10 µm | 1800 ± 100 kN | not printed; 1.0 to 1.6 m assumed in LG Part 4.3 | 1.06 to 1.9 | strip width, roll diameter, speed, forward slip |
| TF-CN1048 EX | doubled | (14 + 11.8) → (6 + 5) µm, unequal sheets | 10 to 13 µm | 250 to 350 t on 1240 mm | 1240 mm, printed | 1.98 to 2.77 | roll diameter, forward slip, flow stress |
| PK-S16 FT | doubled | 2 × 14 → 2 × 6.5 µm | 13 to 20 µm | about 500 t (4903 kN) | 840 to 1480 mm, the range of widths rolled (not per coil) | 3.31 to 5.84 | roll diameter, forward slip, flow stress, the width of the coil the force belongs to |
| PQF-CN102 EX | doubled | 2 × 13 → 2 × 5 µm | 10 to 13 µm | 2600 to 3000 kN | not printed; 1.0 to 1.6 m assumed in LG Part 4.3 | 1.62 to 3 | strip width, roll diameter, forward slip, flow stress |
| TF-CN1011 EX | doubled | 2 × 14.5 → 2 × 6 µm | 10 to 13 µm | 1400 kN | not printed; 1.0 to 1.6 m assumed as in LG Part 4.3 [D, SPEC29: analyst choice] | 0.875 to 1.4 | strip width, roll diameter, forward slip |
| TF-CN2016 EX | doubled | 2 × 14 to 2 × 15 → 2 × 6 to 2 × 6.5 µm | 10 to 13 µm | 2700 to 3100 kN | not printed; 1.0 to 1.6 m assumed as in LG Part 4.3 [D, SPEC29: analyst choice] | 1.69 to 3.1 | strip width, roll diameter, tensions, forward slip |
| TF-EP136 EX | doubled | 2 × 27 → 2 × 13 µm | 20 to 50 µm | 373 t on 1490 mm | 1490 mm, printed | 2.45 | roll diameter, forward slip, flow stress |
| TF-EP136 EX | doubled | 2 × 55 → 2 × 27 µm | above 50 µm (no class) | 363 t on 1520 mm | 1520 mm, printed | 2.34 | roll diameter, forward slip, flow stress |
| TF-CN1028 EX | four sheets | 4 × 10 to 12 → 4 × 4 to 4.8 µm | 13 to 20 µm | 250 to 350 t | not printed; 1.0 to 1.6 m assumed in LG Part 4.3 | 1.53 to 3.43 | strip width, roll diameter, forward slip |
| L2-EP152 FT | single | 40 → 20 µm | 20 to 50 µm | 1100 kN total, 1000 N/mm of barrel (barrel 1100 mm) | strip width not printed; force per barrel length of 1100 mm | 1 per barrel length (a lower bound per strip width) | strip width, tensions, forward slip |
| L2-EP152 FT | single | 40 → 20 µm | 20 to 50 µm | 550 N/mm of barrel (barrel 1100 mm) | strip width not printed; force per barrel length of 1100 mm | 0.55 per barrel length (a lower bound per strip width) | strip width, tensions, forward slip |
| L2-YIN03 FT | single | 85 → 45 µm | 20 to 50 µm | 1280 to 1300 kN (the table header reads MN; kN inferred [derived]) | 1010 mm, printed | 1.27 to 1.29 | roll diameter, tensions, forward slip (the two printed speeds per coil contradict mass flow as labelled; not used) |
| L2-WAN97 FT | single | 0.40 → 0.24 mm | above 50 µm (no class) | 1533 kN | 840 mm, printed | 1.82 | roll radius, friction |
| L2-WAN97 FT | single | 0.24 → 0.15 mm | above 50 µm (no class) | 1564 kN | 840 mm, printed | 1.86 | roll radius, friction |
| L2-WAN97 FT | single | 0.16 → 0.11 mm | above 50 µm (no class) | 1105 kN | 840 mm, printed | 1.32 | roll radius, friction |
| S3, S4 V | route | battery-foil routes of 260 or 280 µm down to doubled passes of 2 × 15 and 2 × 12 µm | none | about 0.9 to 2.3 kN per mm of width (conversion D) | not given per pass | 0.9 to 2.3 | the pass each load belongs to, strip width, roll diameter, tensions per pass |

Widths: "assumed in" the research note where the note assumed them; three records without a
printed or a noted width take 1.0 to 1.6 m (or the range the note assumes for the same patent)
[D, SPEC29: analyst choice]. 1 t (force) = 9.80665 kN. The three L2-WAN97 passes are the only
measured ones; the paper's set-up force model is not used until it is re-read (SPEC29 N.R6).
The 0.9 to 2.3 kN/mm of S3, S4 is a load range over battery-foil routes, not given per pass,
and is in no class. Stone's minimum gauge as printed is `3.58 mu D (1.15 sigma_s - sigma_p) /
E` [TF-REN20 EX, TF-WAN21 EX]; the tool's coded form (flow stress less mean tension, without the
factor 1.15) is about 15 % lower at the scenario's inputs and still drives the flag
`BELOW_STONE_MINIMUM_THICKNESS_CONTEXT_ONLY` (SPEC29 O7).

**Single-sheet passes to an 8 um strip: the half-space foil model below 12 um, at two friction
values** (SPEC29 package 11; register L-THIN-03, L-THIN-04). Under the model rule `auto` a pass
whose strip exit is below 12 um (`thin_gauge.THIN_FALLBACK_BELOW_M`) and that the sheet model
and the mattress foil model both refuse is solved by the reduced half-space model, not validated
anywhere [D, SPEC29: analyst choice: where the mattress foil model's solved range ends at the
demo friction, TF Part 2.2]. The derived bite (`_BiteCache.get`, a third try with the existing
warm start) and one nominal solve (`NOMINAL_MODEL_ORDER['auto']`, its third entry
`half_space_below_12_um`, read by the recipe search through `NominalPassStates`) follow the same
rule; `bite_fallback_reason` names the sheet model's and the mattress foil model's refusals. At
and above 12 um, and under `hitchcock`, `mattress`, `half_space` and `auto_half_space`, nothing
changes; below 8 um nothing runs. A thin half-space bite is marked by the credibility gate as
before (outside 0.9 to 2.3 kN/mm it is gated on the cause path).

For each pass with a strip exit below 12 um (the pass under study and each schedule row; a
doubled pass under study is left to the doubled-pass estimate) the result carries
`foil_regime.thin_pass_friction_pair`: nominal solves at the friction pair of the temper (H18,
H19: 0.015 and 0.02; other tempers 0.02 and 0.03; `thin_gauge.THIN_FRICTION_PAIRS`) and at the
pass's own friction, each with force per strip width, forward slip, model, `bite_source`, the
marks (the flag `THIN_PASS_SECOND_FOIL_MODEL_FALLBACK` where the half-space model gave it; the
large-slip mark at a forward slip of 0.4 or more) and the force records; the floor record of the
pass; and the sentence "friction values at which the tool's model meets the printed forces of
published thin passes (fits with assumed width and radius); not measured, not the friction of
your mill" [LG Part 4.3, run: bounds, bounds2]. A friction at which no model gives a result is a
row with its reason ("the half-space foil model gives no result at this friction"), never retried.
The set-up check copies the block onto the pass's model-domain row
(`thin_pass_friction_pair`). Nothing reads it: the case's friction stays the case's (SPEC29 O3).
No committed demo has a pass below 12 um, so no committed result carries it.

Probe on the battery-foil demo mill (work roll radius 0.135 m, 185 MPa, tensions 38 / 42 MPa,
H18; a 42 % pass ending at each gauge; force per strip width; `[run, SPEC29 package 11, not a
mill value]`):

| strip exit (pass) | friction 0.015 | friction 0.02 | friction 0.03 (the demo's) | friction 0.05 |
|---|---|---|---|---|
| 12 um (20.7 → 12) | 0.67, mattress foil model | 1.18, default | 4.81, default (no fallback at 12 um) | default refuses; no fallback at 12 um |
| 10 um (17.2 → 10) | 0.80, default | 1.58, default | 10.1, half-space model (slip 0.42) | 58.1, half-space model |
| 9 um (15.5 → 9) | 0.90, default | 2.06, default | 12.3, half-space model (slip 0.42) | 72.5, half-space model |
| 8 um (13.8 → 8) | 1.08, default | 3.47, default | 15.5, half-space model (slip 0.42) | 92.7, half-space model |

At 0.015 and 0.02 the mattress foil model solves every pass. Against the published records:
the passes ending at 12 and 10 um have no single-sheet record in their class (10 to 13 um); in
the class below 10 um (1.06 to 3.75 kN/mm per strip width) the 9 um pass reads below at 0.015,
inside at 0.02 and above at 0.03, the 8 um pass inside at 0.015 and 0.02 and above at 0.03;
every fallback lies above the mill-capacity reference of 3 to 6 kN/mm. LG Part 5.2 reports that the half-space model stops between 7 and 10 um at friction
0.05; on these inputs it gave results down to 8 um (58 to 93 kN/mm). The half-space model returns a
force at every friction tried, so a number from it is no evidence that the pass is rollable;
every row carries the credibility mark, and a force outside 0.9 to 2.3 kN/mm reads "not
credible, not used". When the friction entered gives a fallback or a not-credible force while a
friction of the pair gives a credible force inside or near the published records, the block's
`conclusion` says it in words, for the 13.8 → 8 um pass at 0.03: "At the friction entered (0.03)
the mattress foil model gives no roll gap at this gauge and the half-space model's force (15.5 kN/mm)
is not credible; at 0.015, the friction values fitted to published set-ups for this temper, the
force is 1.08 kN/mm, inside the published records. The friction entered is the first thing to
check." No status and no score come from it.

**A not-credible fallback is shown, not used** (SPEC29 package 11). A roll gap from the thin-pass
fallback that is marked not credible is listed in `foil_regime.thin_fallback_not_used` (label and
reason; key only when there is one) and is not used by the mill-limit check (the pass reads
`NO_BITE` with the reason), the thermal check against the coil limit (`NOT_ASSESSABLE`, no
temperature), the set-up check's rows of that pass (mill force, torque, power, chatter, strip
temperature, fire: not assessable with the reason) and the recipe search (the candidate is
refused, as a pass without a roll gap). The reason reads "the roll gap of this pass is the second
foil model's and is not credible: shown, not used". Before the package such a pass had no roll
gap at all, so each of these reads what it read then. A fallback roll gap inside 0.9 to 2.3 kN/mm
is used like any experimental roll gap in the extended domain, with its marks. A roll gap from
the mattress foil model marked not credible is still compared with the mill limits and the coil
limit as before (register L-LIM-06, an open point). One lean set-up state of the 13.8 → 8 um
pass (coarse numerics of the set-up tests) took about 5 s, a full set-up run of the two-pass
fixture with the per-pass states of the pass under study only about 38 s.

**A single sheet from 8 down to 6 um: covered with a mark, not solved** (SPEC29 package 13 as
amended by A1; register L-THIN-06). Research step N.R3 read the open minimum-thickness papers
(PLoS ONE 2014, ISIJ International 2018 and 2024, Metals 2026 as an abstract only) and found no
published model check and no measured aluminium pass below 13 um; the one force validation of a
Fleck-type model (stainless, 15 to 50 um) is 46 to 60 % off with a fixed friction
[`docs/research/band-screening-2026-11/literature-reread-steps.md` section 3]. So the roll-gap
reach stays at 8 um of strip for every model (`thin_gauge.ROLL_GAP_REACH_M`), a single sheet of
6 to below 8 um stays "covered with a mark, not solved", and below 6 um nothing runs. Not built
for want of a published basis: the half-space foil model's reach to 6 um, a start-only floor of the
mattress foil model, results or a friction pair between 6 and 8 um, and the recipe proposing such
a product. What is added is **Stone's minimum gauge in its printed form as context**:
`h_min = 1.5441 C0 f R K` with `C0 = 16 (1 - nu^2) / (pi E)` of the steel roll (the roll term
only) and `K = 1.15` x flow stress, which is `3.58 f D K / E` [R3-PLOS14 FT eq. (1); the constant
1.5441 is the minimum of `(e^m - 1)/m^2`, checked in N.R3]. The engine writes it beside the floor
of the pass under study (`foil_regime.gauge_floor.stone_minimum_context`: the value, the value
less the mean tension, the pass's exit gauge, the form, source and sentence), and the floors'
table (`thin_gauge.table()`) carries the form and the sentence. On the battery-foil demo's inputs
(R 0.135 m, 185 MPa, steel rolls 210 GPa) it gives 14.7, 19.6, 29.4 and 48.9 um at friction
0.015, 0.02, 0.03 and 0.05 (the coded form of `foil_bite._stone` 10.0 to 33.4 um): 20 to 29 um at
the demo's friction, above what routes already make, so it is context and not a floor. It moves no
floor, mark or status; the coded form still drives `BELOW_STONE_MINIMUM_THICKNESS_CONTEXT_ONLY`
(SPEC29 O7).

### 10.2 Experimental mattress (elastic-foundation) model (`foil_bite.py`)

Status `UNVALIDATED_EXPERIMENTAL_MATTRESS_FOIL_BITE`. A planner reduction [D]: a plain
Winkler-foundation ("mattress") bite, in the non-dimensional form of the MISG report "A simple
model for the cold rolling of metal foil" [V, `(h - G2)p' + mu*p = x`]. Fleck & Johnson
(1987) used a foundation only for the perturbation of a Hertzian pressure and rejected the
plain mattress [BT-S2 FT]; Fleck et al. (1992) abandoned it because it under-predicts load by
up to a factor 2 and torque by up to a factor 10 [BT-S1 FT]. Fleck & Johnson's modulus is
`8E*/(3*pi*a0) = 0.849 E*/a0`; this module uses `(3*pi/8)E*/a = 1.178 E*/a`. It is **not** the
Fleck-Johnson hybrid model: the strip is
rigid-perfectly-plastic (no elastic strip zones) and the roll a local Winkler foundation.

```
h(x) = g0 + x^2/R + 2*p(x)/K_p                                          [D]
p'*(h - 2K/K_p) = K*(2x/R) + s*2*mu*p,   yield p + sigma = K,  K = 2Y/sqrt(3)   [D]
h' = [ (2x/R)*h + s*4*mu*p/K_p ] / (h - 2K/K_p)   (s = +1 entry side, -1 exit side)   [D]
K_p = (3*pi/8)*E*/a = 1.178*E*/a,   E* = E/(1 - nu^2),  a = half the contact length   [D]
```

The foundation modulus comes from equating a Winkler layer under a rigid cylinder with Hertz
line contact [D; the specification quoted 1.18 E*/a from memory, M]; applying a Hertz
calibration to a non-Hertzian bite is itself an assumption, and the force scales strongly
with it. `a -> K_p -> solution` is iterated to a fixed point. The slab denominator must stay
positive: `h > 2K/K_p` is the mattress limiting gauge. Regimes: CONVENTIONAL (the branch
pressures meet at a neutral point) or FOIL (a no-slip zone of constant thickness `h_n` with
`|tau| <= mu*p`, forward slip `h_n/h_exit - 1`). Stone's `t_min = 3.58*mu*D*(Y - sigma_mean)/E_roll`
[M] is reported for context only.

**Contact end zones, added to make the model self-consistent** [D, this module; default
`contact_end_zones=True`]. The specification ended contact abruptly at the plastic entry and
exit points. With a local foundation the roll surface just outside them would spring back to
`g0 + x^2/R`, about 6 um thinner than the strip at sheet gauge: the rolls would overlap the
strip. The completion keeps the strip rigid where the foundation still presses it,
`p = K_p*(h_side - g0 - x^2/R)/2`, out to zero pressure: on the exit side the rigid strip
moves faster than the roll (`tau_f = -mu*p`, `h*sigma' = 2*mu*p`, `sigma` reaches the exit
tension at the contact end), and the specification's exit condition `h' = 0` is exactly the
smooth junction with this zone; on the entry side the strip is slower than the roll and
yields where `p + sigma = K`. `contact_end_zones=False` reproduces the specification and flags
`SPEC_LITERAL_END_CONDITIONS_OVERLAP`.

**Agreement with Hitchcock where both solve** (computed from the test inputs of
`tests/test_foil_bite.py`, not from a demo file): 0.6 -> 0.42 mm, 250 MPa, friction 0.05,
tensions 25 / 30 MPa: separating force 3.696 MN against 3.556 MN (+3.9 %), forward slip
0.0416 against 0.0553, contact radius ratio 1.547 against 1.291; 0.30 -> 0.21 mm, 270 MPa,
friction 0.03: 2.836 MN against 2.787 MN (+1.7 %), forward slip 0.0339 against 0.0510. The
tests assert only the same order (force ratio 0.5-2, the eight sensitivities of the same sign
and within a factor 5). The same 0.30 -> 0.21 mm pass at friction 0.05, rejected by
Hitchcock, solves in the conventional regime.

**Where it rejects** (ValueError, never numbers): exit gauge at or below the limiting gauge
`2K/K_p`; Coulomb shear above the shear yield in any slip zone (a 50 -> 25 um pass at a
NOMINAL friction of 0.10 is rejected for this reason; this is not the published case, where
0.1 acts on asperity contact areas only, weighted by the contact-area ratio and capped at
shear yield [BT-S3 EX]); an exit that would have
to stick (zero forward slip); a fixed point that does not converge; a force that changes by
more than 1e-3 on grid refinement.

**How far to trust it.** The model is verified for internal consistency only (rigid limit,
junction continuity, Coulomb limits, energy identity, grid convergence, trends). One
published foil-bite case has every input stated: Fleck, Johnson, Mear & Zhang 1992, Fig. 9
(BT-V1 [FT]: entry 20 um, 25 %, R 89 mm, `Y_s` 230 MPa, `E_R*` 230 GPa, friction 0.03, no
tensions). On it the mattress bite returns `W_bar = W*E_R*/(R*Y_s^2)` = 49.77 [run], **0.42 of
the half-space reference load** of 118 and 0.80 of the authors' own mattress value 62. This is
a recorded discrepancy, not a validation; the model is not tuned towards 118. The caption value
118 is itself not a grid-independent number: the printed end conditions of the source (a
pressure step at the exit with zero slope there) give 78 to 134 for end lengths of 40 to 2.5 um
in two independent re-implementations [computed, re-implementation of E1; computed, SPEC18
prototype]; 118 corresponds to about 5 um, and the element size the paper states (about 21 um)
to 88-89. Against every member of that family the mattress value 49.8 is low by a factor 1.6 to
2.7, so the verdict stays a recorded discrepancy. The contact length of the same published
solution, 2.14 mm (`b/R` = 0.0241 [E6 FT, thesis p.54]), gives a second reference row: 1.474 mm
[run], ratio 0.689. The source's strip modulus `E_s*` = 80 GPa enters only its longitudinal
no-slip equations and none of its loads [E1 FT].
`python -m physicroll.benchmarks` prints the encoded cases (`physicroll/benchmarks.py`, status
`SOFTWARE_COMPARISON_WITH_PUBLISHED_VALUES_NOT_PHYSICAL_VALIDATION`; agreement band 0.9-1.1 on
the ratio project / reference, an analyst choice [D]); the rows of `benchmarks.table_rows()`
(a row without a published value has the row verdict `NO_REFERENCE_VALUE`: project value
recorded only; the case verdict is unchanged):

| id | quantity | project [run] | reference (kind, read) | ratio | verdict |
|---|---|---|---|---|---|
| `BT-V1` | `W_bar` | 49.7724 | 118, half-space (model output, FT) | 0.4218 | `RECORDED_DISCREPANCY` |
| `BT-V1` | `W_bar` | 49.7724 | 120, perturbation (model output, FT) | 0.41477 | `RECORDED_DISCREPANCY` |
| `BT-V1` | `W_bar` | 49.7724 | 62, Fleck-Johnson mattress (model output, FT) | 0.802781 | `RECORDED_DISCREPANCY` |
| `BT-V1` | force per width [N/m] | 1.01884e6 | 2.42e6 [derived from 118] | 0.421009 | `RECORDED_DISCREPANCY` |
| `BT-V1` | forward slip | 0.169779 | - | - | `NO_REFERENCE_VALUE` |
| `BT-V1` | contact length [m] | 1.47447e-3 | 2.14e-3, same published solution (model output, E6 FT) | 0.689005 | `RECORDED_DISCREPANCY` |
| `BT-V2-R89` | `W_bar` | 41.0688 | 58 measured (FT); radius 89 mm assumed | 0.708083 | `INDICATIVE_ASSUMED_INPUTS` |
| `BT-V2-R89` | `q_bar` | 312.407 | 480 measured (FT); radius 89 mm assumed | 0.650849 | `INDICATIVE_ASSUMED_INPUTS` |
| `BT-V2-R135` | `W_bar` | 51.0529 | 58 measured (FT); radius 135 mm assumed | 0.880223 | `INDICATIVE_ASSUMED_INPUTS` |
| `BT-V2-R135` | `q_bar` | 264.416 | 480 measured (FT); radius 135 mm assumed | 0.550867 | `INDICATIVE_ASSUMED_INPUTS` |
| `BT-V3-FIG1-140UM` | `W_bar` | 45.9683 | "about 50", Fig. 4 read by eye | 0.919367 | `REFERENCE_READ_BY_EYE` |
| `BT-V3-EQ29` | `h_0c` [m], BT-V1 mill | 3.62386e-5 | - | - | `NO_REFERENCE_VALUE` |
| `BT-V3-EQ29` | `h_0c` [m], Fig. 1 case | 5.12491e-5 | - | - | `NO_REFERENCE_VALUE` |
| `BT-V3-EQ29` | `h_0c` [m], demo mill, 175 MPa | 5.63468e-5 | - | - | `NO_REFERENCE_VALUE` |
| `BT-V3-EQ29` | `h_0c` [m], demo mill, 202 MPa | 6.28559e-5 | - | - | `NO_REFERENCE_VALUE` |
| `SS-V2` | critical stress [Pa] | 8.43556e6 | - | - | `NO_REFERENCE_VALUE` |
| `SS-V2` | critical I-units | 4.01693 | 5.3 simply supported (SS-S19 FT) | 0.757912 | `INDICATIVE_ASSUMED_INPUTS` |
| `SS-V2` | critical I-units | 4.01693 | 6.38 elastic restraint (FT) | 0.629613 | `INDICATIVE_ASSUMED_INPUTS` |
| `SS-V2` | critical I-units | 4.01693 | 8.92 clamped (FT) | 0.450329 | `INDICATIVE_ASSUMED_INPUTS` |
| `SS-V2` | half-wave [m] | 0.15 | 0.06 measured (FT) | 2.5 | `INDICATIVE_ASSUMED_INPUTS` |
| `SS-V3` | half-wave [m] | 0.105 | 0.0375 (half of about 75 mm measured, FT) | 2.8 | `RECORDED_DISCREPANCY` |
| `SS-V2-LOCAL-PLATE` | critical I-units, simply supported / clamped | 5.34112 / 8.64894 | 5.3 / 8.92 (FT) | 1.00776 / 0.969612 | `INDICATIVE_ASSUMED_INPUTS` |
| `SS-V2-LOCAL-PLATE` | half-wave [m], simply supported / clamped | 0.149457 / 0.0995553 | 0.06 measured (FT) | 2.49095 / 1.65926 | `INDICATIVE_ASSUMED_INPUTS` |
| `SS-V2-WIDE-STRIP` | half-wave / mode width (10 %), 10 / 30 MPa | 0.803347 / 0.805223 | 0.4 measured (FT) | 2.00837 / 2.01306 | `RECORDED_DISCREPANCY` (critical peak 12.3003 / 27.2209 I-units against 7.5 and half-waves, `INDICATIVE_ASSUMED_INPUTS`; section 7.13) |
| `SS-V3-WIDE-STRIP` | half-wave / mode width (10 %), 5 / 15 MPa | 0.796932 / 0.810249 | 0.357 measured (FT) | 2.23141 / 2.2687 | `RECORDED_DISCREPANCY` (section 7.13) |
| `BT-G13-SPEED-EFFECT` | load ratio between 10 and 40 m/s, foil 50 -> 25 um | - | up to 40 (model output, BT-S3 EX) | - | `REFERENCE_ONLY_INPUTS_NOT_RECORDED` (curves not digitised; section 9.5) |
| `SS-V14` | measured / isolated-span critical misalignment, aluminium foil; copper low / high | - | 15; 7 / 10 (measurement, SS-S55 EX) | - | `REFERENCE_ONLY_INPUTS_NOT_RECORDED` (quoted beside the critical misalignments, section 7.2; `SS-V15` not encoded: critical values not quoted in the reports) |
| `P3-JIA11-T2-KISS` | kiss force [N], strip stiffness factor 1 of an assumed law | 1.11229e5 | 65.30e3 (model output, P3-JIA11 FT Table 2) | 1.70335 | `RECORDED_DISCREPANCY` (all rows: section 7.16) |
| `P3-MAS83-F17-KISS` | kiss share of the screw load at -40 tf | 0.354997 | about 0.22 (model output, P3-MAS83 FT p.852) | 1.61362 | `INDICATIVE_ASSUMED_INPUTS` (section 7.16) |
| `TM-LC7`* | equivalent Coulomb friction | 0.0265664 | - (substitution 2) | - | `NO_REFERENCE_VALUE` |
| `TM-LC7`* | separating force [N] | 4.10437e6 | - | - | `NO_REFERENCE_VALUE` |
| `TM-LC7`* | forward slip | 0.0293589 | - | - | `NO_REFERENCE_VALUE` |
| `TM-LC7`* | contact length [m] | 5.14983e-3 | - | - | `NO_REFERENCE_VALUE` |
| `TM-LC7`* | strip modulus `Q_s` [N/m] | 2.00515e10 | - (2.1325e10 would put the mode at 124.6 Hz [D]) | - | `NO_REFERENCE_VALUE` |
| `TM-LC7`* | lower loaded symmetric mode [Hz] | 121.878 | 124.6 measured (E9 FT) | 0.978157 | `WITHIN_AGREEMENT_BAND` |
| `TM-LC7`* | onset frequency, bite damping 0.5 [Hz] | 122.303 | 124.6 measured (E9 FT); paper's model 129 / 132 | 0.981567 | `WITHIN_AGREEMENT_BAND` |
| `TM-LC7`* | critical exit speed, bite damping 0.5 [m/s] | 8.10139 | 8.715, if 5.81 is the speed between the stands [D] | 0.929592 | `INDICATIVE_ASSUMED_INPUTS` |
| `TM-LC7`* | critical exit speed, bite damping 0.5 [m/s] | 8.10139 | 5.81 measured (E9 FT), if it is stand 2's exit speed; paper's model 6.42 / 6.57 | 1.39439 | `INDICATIVE_ASSUMED_INPUTS` |
| `TM-LC7`* | critical exit speed, no bite damping [m/s] | 0.517673 | - | - | `NO_REFERENCE_VALUE` |
| `TM-LC7`* | onset frequency, no bite damping [Hz] | 481.149 | - | - | `NO_REFERENCE_VALUE` |
| `TR-BOE20-5B` | force per width at the friction from slip, slowest / fastest row reached [N/m] | 9.70903e+06 / 6.7338e+06 | 7.655e+06 / 7.061e+06 measured (FT) | 1.26833 / 0.953661 | `RECORDED_DISCREPANCY` / `WITHIN_AGREEMENT_BAND` |
| `TR-BOE20-5B` | forward slip at the friction from force, slowest / fastest row | 0.0585422 / 0.0408759 | 0.0879 / 0.0359 measured (FT) | 0.666009 / 1.13861 | `RECORDED_DISCREPANCY` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-5B` | torque per work roll per width at the friction from slip, slowest / fastest [N] | 16439.1 / 11957.4 | 17000 / 16400 measured (FT) | 0.967005 / 0.729111 | `WITHIN_AGREEMENT_BAND` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-5B` | force change, slowest to fastest row reached | -0.306439 | -0.0775963 measured (FT) | 3.94915 | `RECORDED_DISCREPANCY` |
| `TR-BOE20-5B` | friction from slip, slowest / fastest row reached | 0.0630721 / 0.0284483 | - | - | `NO_REFERENCE_VALUE` |
| `TR-BOE20-5B` | law of the friction from slip: e-folding speed [m/s]; rms plateau plus exponential / power | 1.98083; 0.00987364 / 0.0295083 | - | - | `NO_REFERENCE_VALUE` (case verdict `RECORDED_DISCREPANCY`) |
| `TR-BOE20-10B` | force per width at the friction from slip, slowest / fastest row reached [N/m] | 8.55455e+06 / 6.3481e+06 | 7.034e+06 / 6.756e+06 measured (FT) | 1.21617 / 0.939624 | `RECORDED_DISCREPANCY` / `WITHIN_AGREEMENT_BAND` |
| `TR-BOE20-10B` | forward slip at the friction from force, slowest / fastest row | 0.0539476 / 0.0358517 | 0.0784 / 0.0269 measured (FT) | 0.688107 / 1.33278 | `RECORDED_DISCREPANCY` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-10B` | torque per work roll per width at the friction from slip, slowest / fastest [N] | 14720.2 / 11474.6 | 15500 / 15600 measured (FT) | 0.949689 / 0.735551 | `WITHIN_AGREEMENT_BAND` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-10B` | force change, slowest to fastest row reached | -0.257927 | -0.0395223 measured (FT) | 6.52611 | `RECORDED_DISCREPANCY` |
| `TR-BOE20-10B` | friction from slip, slowest / fastest row reached | 0.0523122 / 0.0223802 | - | - | `NO_REFERENCE_VALUE` |
| `TR-BOE20-10B` | law of the friction from slip: e-folding speed [m/s]; rms plateau plus exponential / power | 0.897097; 0.00326425 / 0.120518 | - | - | `NO_REFERENCE_VALUE` (case verdict `RECORDED_DISCREPANCY`) |
| `TR-BOE20-6` | force per width at the friction from slip, slowest / fastest row reached [N/m] | 5.51674e+06 / 5.17067e+06 | 6.115e+06 / 6.885e+06 measured (FT) | 0.902165 / 0.751005 | `WITHIN_AGREEMENT_BAND` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-6` | forward slip at the friction from force, slowest / fastest row | 0.0535859 / 0.0618225 | 0.0432 / 0.0339 measured (FT) | 1.24041 / 1.82367 | `RECORDED_DISCREPANCY` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-6` | torque per work roll per width at the friction from slip, slowest / fastest [N] | 16548.9 / 12300.9 | 19700 / 22300 measured (FT) | 0.840047 / 0.551612 | `RECORDED_DISCREPANCY` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-6` | force change, slowest to fastest row reached | -0.0627317 | 0.12592 measured (FT) | -0.498187 | `RECORDED_DISCREPANCY` |
| `TR-BOE20-6` | friction from slip, slowest / fastest row reached | 0.0571113 / 0.0335903 | - | - | `NO_REFERENCE_VALUE` |
| `TR-BOE20-6` | law of the friction from slip: e-folding speed [m/s]; rms plateau plus exponential / power | 0.879507; 0.0179632 / 0.0324571 | - | - | `NO_REFERENCE_VALUE` (case verdict `RECORDED_DISCREPANCY`) |
| `TR-BOE20-11` | force per width at the friction from slip, slowest / fastest row reached [N/m] | 5.26442e+06 / 5.08463e+06 | 5.977e+06 / 6.636e+06 measured (FT) | 0.880779 / 0.766219 | `RECORDED_DISCREPANCY` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-11` | forward slip at the friction from force, slowest / fastest row | 0.0522754 / 0.0607965 | 0.0352 / 0.0247 measured (FT) | 1.4851 / 2.4614 | `RECORDED_DISCREPANCY` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-11` | torque per work roll per width at the friction from slip, slowest / fastest [N] | 15110.4 / 12034.5 | 19000 / 21300 measured (FT) | 0.795283 / 0.565001 | `RECORDED_DISCREPANCY` / `RECORDED_DISCREPANCY` |
| `TR-BOE20-11` | force change, slowest to fastest row reached | -0.0341512 | 0.110256 measured (FT) | -0.309745 | `RECORDED_DISCREPANCY` |
| `TR-BOE20-11` | friction from slip, slowest / fastest row reached | 0.043236 / 0.0263432 | - | - | `NO_REFERENCE_VALUE` |
| `TR-BOE20-11` | law of the friction from slip: e-folding speed [m/s]; rms plateau plus exponential / power | 0.735932; 0.0225432 / 0.0322478 | - | - | `NO_REFERENCE_VALUE` (case verdict `RECORDED_DISCREPANCY`) |

\* `TM-LC7` project values rest on three substitutions: (1) rigid rolls (roll modulus 1e14 Pa;
the paper has no flattening, and Hitchcock flattening rejects this pass with real rolls);
(2) a Coulomb coefficient with the same mean friction stress as the paper's friction factor
0.054 on the shear yield stress; (3) stand 2 alone with its two spans instead of the paper's two
stands with stress waves. Case verdict `INDICATIVE_ASSUMED_INPUTS`; the speed rows are
indicative only (section 11.4).

**The steel speed benchmark** `TR-BOE20-5B`, `TR-BOE20-10B`, `TR-BOE20-6`, `TR-BOE20-11`
(SPEC25 package 1; register L-COIL-RUN-01): four speed series of a steel pilot mill [TR-BOE20
FT, appendix E], 22 to 499 m/min, pure oil, thin hard strip 0.75 mm x 75 mm (5B, 10B) and thick
soft strip 2.8 mm x 100 mm (6, 11), work rolls 391 mm. Each row runs on its printed entry and
exit tension and exit gauge (computed in the thesis from the measured elongation, not gauged),
copied into `physicroll/boe20_data.py`; the roll's elastic constants are the thesis's own
assumption, the flow stress is the mean of the printed hardening law over the pass held through
the bite [derived in SPEC25], with no strain-rate term (not measured), and the forward slip has
no stated method or uncertainty. Per row the friction is backed out from the measured forward
slip, then the force and torque at it are compared with the measured ones, and from the measured
force, then the slip at it is compared; each root has a verified bracket and a checked residual,
and a slip the model cannot reach gets its status and the model's edge, never a clamped value.
All four cases are `RECORDED_DISCREPANCY`: one friction does not give both measured signals; on
the thin strip the measured slip is out of reach at 98 m/min and below (5B) and 47.5 m/min and
below (10B); on the thick strip the model's force falls with speed where the measured force
rises (no rate term, L-DYN-10). The friction backed out from the slip falls with speed and levels
off on all four tests (rows above; fitted against roll speed, while `tribology.speed_law` takes
the strip exit speed: the difference is the forward slip, a few per cent here). The cases are on steel, on a pilot mill: this shows the form of the law, not its size for aluminium foil, and
they are not a check of the tool's speed results. `python -m physicroll.benchmarks --json` gives
every row's values (`points`) and the law fits (`law_fit`); `tests/test_benchmarks_boe20.py`.

Apart from these benchmarks, `python -m physicroll.published_check` runs a set of published cases
as published: measured passes on other mills, and faults whose cause was confirmed. The outcomes,
misses included, are in [Published cases](validation/published-cases.md); the data are in
`physicroll/published_cases.py`, pinned by `tests/test_published_cases.py`. Nothing in the engine
was set from them, and a hit there raises no trust level (L-DATA-17).

`BT-V3-EQ29` evaluates the regime boundary `h_0c = 12*R*r^0.5*mu^1.24*(Y_s/E_R*)^0.76` (eq. 29
[FT]): 36.24 um for the BT-V1 mill (entry 20 um below it; the project's regime is `foil`) and
51.25 um for the Fig. 1 case (entry 140 um above it; regime `conventional`), verdict
`CONSISTENT_REGIME`; for the battery-foil demo mill 56.35 um (`Y_s` 175 MPa) and 62.86 um
(175*2/sqrt(3) MPa), where the bite report gives "54-63 um" [derived] (its lower end is not
reproduced with these inputs). The steel chatter onset `TM-LC7` is run with the paper's stand-2
inputs and three substitutions; what it shows is in section 11.4. In the foil regime the model gives large forward slip (flag
`FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL`, above 0.15): that is what a constant
Coulomb friction model with a no-slip zone gives (section 3.3); elastic strip zones are not
the cause, they are negligible above 10 % reduction [BT-S1 FT]. Treat foil-regime numbers as order
of magnitude only.

**`model_options.bite_model`**: `hitchcock` (default; slab + circular flattening), `mattress`
(always the experimental model, at least 200 cells), `auto` (Hitchcock, and the mattress
model only when Hitchcock rejects the pass; the reason is kept in `bite_fallback_reason`),
`half_space` (the reduced half-space model, section 10.3, for every pass) or
`auto_half_space` (Hitchcock, and the half-space model where Hitchcock rejects). `auto` never
falls back to the half-space model.
Mattress bites carry the flag `BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL`, and the report's key
numbers name their source `experimental_mattress`. The perturbed bites of the flow-stress and
friction sensitivities (section 9) use the model of the operating bite: the mattress model
when the operating bite is a mattress bite or `bite_model` is `mattress`, else Hitchcock
(also for `auto` with a Hitchcock operating bite, and for a supplied bite). The lever table
and the speed-consistent critical speed follow the same rule (review fix): a perturbed pass
the operating model cannot solve is reported as rejected (not assessable) with the reason
instead of falling back to the other model. Before the fix this mixing did occur in the
lengthwise demo: the friction x1.3, reduction x0.8 and entry-tension x0.5 levers and the
slow speed-consistent scan speeds were derived with the mattress model while the operating
bite is Hitchcock; they are now rejected rows. The lengthwise demo uses `auto`; every pass derived with Hitchcock. The battery-foil demo
uses `auto_half_space` (SPEC29 A12; `auto` before); S1-S3 derive with Hitchcock and the case pass
F1 falls back to the half-space model (section 3.3). A bite from a plant or foil-mill model can still be
supplied in `model_options.bite_response_override`; for the strip-shape chain alone,
`width_model.shape_inputs` is the lighter alternative (section 3.4).

### 10.3 Reduced half-space model (`halfspace_bite.py`)

Status `UNVALIDATED_REDUCED_HALF_SPACE_FOIL_BITE`. `diagnose()` uses it with
`model_options.bite_model` set to `half_space` or `auto_half_space`; the second is the setting of
the foil demos and the foil starting point since SPEC29 A12. It is a REDUCED form of the foil-bite model of Fleck,
Johnson, Mear & Zhang (1992) [E1 FT, transcribed in
`docs/research/band-screening-2026-11/phase1-equations.md`].

**Model.** The rigid-plastic strip runs between two rolls that deform as elastic half-spaces:
the roll gap is `g = g0 + x^2/R - (4/(pi*E_R*)) Int p ln|x - x'| dx'` [E1 eq. (8)], so the
pressure at one point flattens the roll everywhere, not only under itself as in the mattress.
Equilibrium, yield and Coulomb slip are E1 eqs (1), (3a), (9a), with the friction stress
capped at `m*K/2`. The zones are those of E1: an entry contact zone, A (plastic reduction,
backward slip), B (no-slip zone of constant thickness, E1 eq. (16)), E (a short backward-slip
zone before the pressure peak), F (plastic reduction, forward slip) and an exit contact zone.
A pass is solved as `A F` (E1's regime I, sheet-like), `A B F` or `A B E F` (regimes II and
III); the zone boundaries are unknowns of one Newton system on a grid fitted to them. The
start comes from the mattress bite, whose Winkler roll is blended into the half-space in
steps; where the mattress bite rejects the pass (high friction), the solver starts at a
friction of 0.03, 0.02 or 0.01 and steps the friction to the entered value (flag
`COLD_START_BY_FRICTION_CONTINUATION`). A solution of a neighbouring pass can be given as a
warm start.

**Which zone structure is used.** The candidate is tested by six rules in a fixed order, and
the first that passes is used: (1) `A F` if the strip never thickens in A and F; (2) `A B F`
if the shear the no-slip zone needs (E1 eq. (16)) stays within the friction limit in every
element; (3) otherwise zone E is inserted where the no-slip zone first needs more than the
limit, accepted if the pressure in the no-slip zone stays under the two friction hills (within
`0.02*K`, an analyst tolerance); (4) otherwise `A F` again from the middle of B and E; (5)
`A B E F` built from that `A F` where its thickness rises; (6) otherwise the pass is rejected
with every step listed. Every candidate must also pass a rule of this project's own
(`SLIP_CONSISTENCY`, from E1 eq. (9a) and its zone description): the strip must leave faster
than the roll and enter slower (forward and backward slip positive), and every reduction zone
must have a length. It rejects a degenerate branch the Newton iteration can reach, in which
zone F collapses to nothing, the strip leaves at roll speed and the load is 8.6 to 12.5 times
the mattress load; the discrete equations hold there only because the rows of a zone without
length hold trivially. With the rule the result does not depend on the Newton budget (tests
with 20, 40 and 80 iterations per step). Every step of the selection is in the result
(`structure_selection`); at the regime boundary, where neither the no-slip structure nor
zone E is admissible and `A F` is used (rule 4 or 5), the result carries
`ZONE_STRUCTURE_AT_REGIME_BOUNDARY` and the nearest rejected candidate with its force: on the
battery-foil case pass F1 (50 -> 30 um) the `A B F` candidate is 1.7 % above the `A F` load
that is used [run].

**Three misprints of E1** are not used: its influence coefficient (30) has the wrong sign
(the kernel here is re-derived and recovers Hertz line contact to 2.6e-3 of the indentation
depth on 80 elements, 1.1e-3 on 160 [run]); its element formula (20) has the friction terms
with the wrong sign; its finite-difference form (36) of eq. (16) has a misprinted bracket.

**Why the bite ends are closed by contact zones.** The printed model ends the bite with a
pressure step from `Y_s - sigma` to zero and asks for a zero thickness slope there. On a
half-space a pressure step has a logarithmically infinite surface slope, so that condition
depends on the length over which the step is smeared, which the source does not state: two
independent re-implementations give `W_bar` 78 to 134 on the published case for end lengths
of 40 to 2.5 um [computed]. This model keeps the strip in contact beyond the plastic zone at
constant thickness until the pressure has fallen to zero (E1's elastic end zones, eq. (13),
which E1 neglects), and its load is grid-converged: 0.37 % change when every zone count is
doubled [run].

The printed end conditions are kept as a benchmark mode only (never reachable from the
engine): one pressure element of prescribed length outside each end, rigid strip, `A B F`.
On the published case [run, tests/test_halfspace_bite_cases.py]:

| end length [um] | 40 | 30 | 21 | 15 | 10 | 7 | 5 | 3.5 | 2.5 |
|---|---|---|---|---|---|---|---|---|---|
| `W_bar` | 78.01 | 82.57 | 88.62 | 94.73 | 102.62 | 110.04 | 117.47 | 125.82 | 134.15 |
| thickening before the exit, of the exit gauge | 0.00026 | 0.00064 | 0.00118 | 0.00175 | 0.00252 | 0.00326 | 0.00401 | 0.00485 | 0.00568 |

The load has no limit as the end shortens. The caption value 118 corresponds to an end of
about 5 um; at the element size the paper states (about 21 um) the printed model gives 88.6,
the value this model gives with a rigid strip (88.86) [run]. So "118" is the result of one
unstated numerical length, not a target; and every member of the family makes the strip
thicken before the exit, which the model itself forbids.

**The strip thickness spring is the planner's addition, not the source's.** The strip is
given a thickness compliance `h_p = g + c_s*p`, `c_s = (h0 + h1)/2/E_s*`. E1 neglects the
elastic thickness change of the strip. It is kept because the strip does compress and because
without it the entry contact zone has no length; it raises the load on the published case by
4.6 % (`W_bar` 88.86 with a rigid strip [computed, SPEC18 prototype], 92.94 at 80 GPa [run]).
Every result carries the flag `STRIP_THICKNESS_SPRING_NOT_IN_PUBLISHED_MODEL` unless
`strip_plane_strain_modulus_pa` is 1e13 Pa, which switches the spring off.

Numbers [run, tests/test_halfspace_bite.py] (R 89 mm, `Y_s` 230 MPa, `E_R*` 230 GPa,
`E_s*` 80 GPa, friction 0.03, no tensions unless stated):

| pass | structure | `W_bar` | force [N/m] | forward slip | contact length [mm] | `p_max/K` |
|---|---|---|---|---|---|---|
| 20 -> 15 um (published case) | A B F | 92.936 | 1902401 | 0.2037 | 2.038 | 7.33 |
| 140 -> 70 um | A F | 46.820 | 958396 | 0.0709 | 3.058 | 2.20 |
| 60 -> 30 um | A F | 68.034 | 1392662 | 0.2180 | 2.446 | 5.75 |
| 30 -> 15 um | A B F | 207.127 | 4239893 | 0.4769 | 3.156 | 11.30 |
| 20 -> 10 um | A B F | 408.602 | 8364086 | 0.5091 | 4.217 | 11.86 |
| 73 -> 31.39 um, friction 0.026, tensions 0.107 / 0.132 `Y_s`, R 89 / 135 mm | A F | 42.800 / 67.125 | 876108 / 2084239 | 0.1295 / 0.3103 | 2.490 / 3.618 | 3.10 / 6.48 |
| battery-foil demo ALT2, 25 -> 12 um | A B F | - | 10128540 | 0.5527 | 5.710 | 11.86 |

Regime boundary [run, tests/test_halfspace_bite_cases.py] (`W_bar`, structure, rule):

| reduction | thicker entry | thinner entry | E1 eq. (29) |
|---|---|---|---|
| 0.5 | 56 um: 75.68 `A F` (1); 54 um: 81.20 `A F` (4) | 52 um: 87.86 `A B E F` (3); 48 um: 100.19; 44 um: 114.74 | 51.2 um |
| 0.25 | 36 um: 40.19 `A F` (1); 34 um: 43.98 `A F` (4) | 32 um: 48.35 `A B E F` (3); 28 um: 58.00 | 36.2 um |
| 0.10 | 30 um: 21.86 `A F` (1); 28 um: 23.71 `A F` (4) | 26 um: 25.92 `A B E F` (3); 22 um: 31.51 | 22.9 um |

The no-slip zone appears between 54 and 52 um, 34 and 32 um and 28 and 26 um, close to eq. (29)
of E1, and the load is continuous across the boundary. Zone E changes the load by under 0.1 %
(rigid strip, published case: 88.86 against 88.94 for the `A B F` candidate) but makes the
passage between the regimes continuous. Forward slip with zone E is taken at the slip reversal
(the E/F boundary); the no-slip zone is thicker by an elastic-order amount, which raises the
slip by 1 to 2.5 % of its value if that thickness is used instead (the planner's prototype
quoted the latter).

Shear cap (50 -> 25 um, `K` 150 MPa, tensions 20 MPa, R 135 mm [E4 EX, Table I pass]; the
mattress bite rejects it at friction 0.05): 1.52 MN/m at friction 0.03, 7.72 MN/m at 0.05,
48.65 MN/m at 0.10 with a contact length of 12.15 mm and a peak of 34 times `K` (flags
`SHEAR_CAP_ACTIVE`, `PEAK_PRESSURE_ABOVE_16_PLANE_STRAIN_YIELD`) [run]. As X24 says, a nominal
friction of 0.10 is not the published case: no mill runs a foil pass at 32 times the load of
0.03.

On the published case the mattress bite gives 49.77, the reduced half-space 92.94 (88.86
with a rigid strip [computed, SPEC18 prototype]); the caption value 118 is one member of the
family 78-134 and is not a target (section 10.2). Left out: the longitudinal elastic equations of E1 ((4), (10)-(14)), hence stress
and traction inside the no-slip zone and the regime-III zones C and D; friction varying
through the bite; hardening, rate and temperature inside the bite; the lubricant film; the
closed gap. One cold solve with the selection takes 0.3 to 2.5 s, a warm start about 0.2 s.

**What "118" means (finding 1 of the Phase 1 brief, in full).** The printed model ends the
bite with a pressure step from `Y_s` to zero and asks for `db/dx = 0` there. A pressure step on
a half-space has a logarithmically infinite surface slope, so the condition means something
only relative to the length over which the step is smeared. Two independent
re-implementations (the research note's in numpy, the planner's in the standard library) give
the same family: 78 to 134 for 40 to 2.5 um, no limit. 118 is obtained at about 5 um; at the
element size the paper states, 88 to 89. "118" is the caption value of one unstated end length;
it is recorded, not used as a target.

**In the engine.** `derive_bite_response_half_space` returns the same `BiteResponse` as the
other models: force, slip, contact length and the eight sensitivities, by central differences
whose perturbed solutions are found by chord iterations with the factorised Jacobian of the
nominal solution (half steps of 1e-3; the planner checked chord against full Newton to 7
digits, a test to 1e-6). It also returns, in `result.bite_extras`, the friction and
flow-stress derivatives (`dforce_dfriction_n`, `dforce_dflow_stress_m2`, the slip and
contact-length derivatives, the load exponents), the torque and the slip dissipation; for any
other bite `bite_extras` is `NOT_SUPPLIED`. Every consumer of the bite uses the half-space
model when the operating bite is a half-space bite: the friction fixed point, the lever rows
and the speed-consistent critical speed (`perturbed_bite_model: reduced_half_space`), pass
heating (its own slip dissipation), the gauge trend, the schedule sweep and the friction
stripe screen (`bite_model` / `sensitivity_bite_model: reduced_half_space` per row). With
`auto_half_space` a pass Hitchcock solves stays Hitchcock and says so in its row. A pass the
half-space model cannot solve is a rejected row with the solver's reason (stage and rule), as
for the other models; it never stops `diagnose`. Derivations within one run warm-start from
the nearest solved pass. Cost per derivation on the 13 demo passes: cold 0.89 s mean, 1.74 s worst; warm-started 0.49 s mean, 1.58 s worst on F2 (30 -> 18 um), where the zone-E selection re-runs, above the 0.6 s the Phase 1 brief budgets [run]; the
battery-foil demo with `auto_half_space` took 92 s (88 s with `half_space`) against 105 s
with the default [run, one core].

**Benchmarks** (`python -m physicroll.benchmarks`, section 13): `BT-V1-HS` (the published case:
`W_bar` 88.86 with a rigid strip and 92.94 with the 80 GPa spring against the caption 118,
verdict `REFERENCE_NOT_GRID_INDEPENDENT`, ratio recorded and not judged; contact length 1.961
and 2.038 mm against 2.14 mm of the same published solution, 0.917 and 0.953, within the
agreement band; peak, peak position and contact ends against the figure read by eye; the
printed-end family 78.0 / 88.6 / 102.6 / 117.5 / 134.2 at 40 / 21 / 10 / 5 / 2.5 um),
`BT-V2-*-HS` (42.80 and 67.13 against the measured 58 with an assumed radius),
`BT-V3-FIG1-140UM-HS` (46.82 against about 50 by eye), `BT-V3-EQ29-HS` (the regime boundary:
consistent for r 0.5 and 0.25, 14-22 % above eq. 29 for r 0.10, recorded) and
`BT-X29-LOAD-EXPONENT-HS` (load exponent in friction 2.461, inside the 2 to 2.6 read from the
master curve).

## 11. Transverse physics (chatter)

### 11.1 Third-octave chatter model (`chatter.py`)

`x_w`, `x_b`: upper work / backup roll displacement, positive away from the pass line; the
lower half mirrors it, so `dh = 2*x_w` (no strip elastic recovery). `dF`: separating-force
perturbation, positive pushes the rolls apart. `sigma_e`, `sigma_x`: entry / exit tensile
stress perturbations. `V_r` roll surface speed (held constant), forward slip
`f = u_x/V_r - 1`. Model built in this project on the mechanism of Tlusty et al. (1982), Yun,
Wilson & Ehmann (1998) and Niroomand et al. (2012) [D]:

```
M_w*x_w'' = -K_wb*(x_w - x_b) - C_wb*(x_w' - x_b') + dF                        [D]
M_b*x_b'' = +K_wb*(x_w - x_b) + C_wb*(x_w' - x_b') - K_h*x_b - C_h*x_b'        [D]
K_mill = 1/(2*(1/K_wb + 1/K_h))                                                [D]
dF = F_h*dh + F_hdot*dh' + F_se*sigma_e + F_sx*sigma_x + F_hin*dh_in,   Q_s = -F_h > 0   [D]
df = f_h*dh + f_se*sigma_e + f_sx*sigma_x + f_hin*dh_in                         [D]
F_hdot = F_h*beta*l_d/u_x          [D] bite-damping closure, declared heuristic
du_x = V_r*df                                                                  [D]
du_e = V_r*[(h1/h0)*df + ((1+f)/h0)*dh - ((1+f)*h1/h0**2)*dh_in]              [D]
sigma_e' = +(E/L_e)*du_e,          sigma_x' = -(E/L_x)*du_x                    [D]
```

The gap opens, more strip is drawn in, the entry tension rises as the integral of the gap
opening (90 degree lag), the force drops, and the force component in phase with gap velocity
feeds energy into the stack: negative damping that grows with speed. The critical exit speed
is the lowest speed where the largest eigenvalue real part crosses zero. Results are given for
the supplied `beta` (default 0.5) **and** for `beta = 0`, because much of the margin rests on
the bite-damping closure (its 1/speed scaling as reported by Hu, Zhao & Ehmann 2006 and
Kimura et al. 2003). Single-DOF benchmark [D]: `u_crit = C*(K+Q_s)*L*h0/(M*N*E)` at
`omega = sqrt((K+Q_s)/M)`. Phase 2 adds a reliability check: when the onset frequency exceeds
the span-wave limit `c/(2L)`, `c = sqrt(E/rho)` (636 Hz for the 4 m demo spans), the lumped span
is not reliable and the result is flagged (6.3).

### 11.2 Pitch laws and signatures (`band_signatures.py`)

```
fixed frequency F:            p = u_x/F                         [V: Kim et al. 2012, f = v/p]
n marks on a roll of dia. D:  p = pi*D*(1+f)/n                  [V: Krueger, Richard & Peretic 2019]
order k of work-roll speed:   p = pi*D_w*(1+f)/k                [V: Krueger, Richard & Peretic 2019]
exit coil:                    p = pi*D_coil;  entry coil: p = pi*D_coil*h0/h1     [D]
later pass:                   p_out = p_in*h_in/h_out                            [D]
                              (amplitude carried through the gauge loop: 9.5, pass chaining)
bearing orders, r = (d/D)*cos(phi):  BPFO = n/2*(1-r), BPFI = n/2*(1+r),
                              FTF = (1-r)/2, BSF = D/(2d)*(1-r^2)                 [V: Randall & Antoni 2011]
```

Other screens: bending strain `t/D` against the yield-point window
`[t/(eps_y+eps_L), t/(eps_y - sigma_t/E)]` [V sources: QCA-1; Choi, Jin & Kang 1998; de Codes
et al. 2011]; herringbone pitch about the arc of contact at reduction >= 0.40 [V: Komori 1996;
Szucs et al. 2020]; forward slip <= 0 skidding [V: Reid & Schey 1978]; inlet film [M] (8.1);
flat-fan coverage `W = 2*s*tan(angle/2)`, `W_eff = W*cos(offset)` [D] geometric (neither Lloyd
2010 nor Tucker 2006 prints it [SN1 FT; SN3 FT]; a supplied pattern width replaces it);
free thermal growth `dR = alpha*R*dT` (upper bound) and gap closure `2*dR/h_exit` [D]. In v2
cases with a `width_model` the solved roll temperature field (7.1) replaces the free-growth
screen for the lengthwise hypotheses.

### 11.3 Transverse demo cases

Both use the synthetic single-stand four-high aluminium mill: work roll 0.40 m, backup roll
1.15 m, half-stack masses 3000 / 22000 kg, `K_wb` = 4e10 N/m, `K_h` = 1.4e10 N/m, 3 % modal
damping, strip E 70 GPa, 4 m spans, beta 0.5, 256 cells, max radius ratio 1.5. Unloaded
antisymmetric modes 118.8 and 621.1 Hz.

**Thin-gauge chatter** (`artifacts/band_diagnosis/thin-gauge-chatter-demo.result.json`):
AA3104-H19 final pass 0.30 -> 0.21 mm, flow stress 270 MPa, friction 0.03, tensions 25 /
30 MPa, 16 m/s; observations generated from the model (pitch 76.5 and 84.1 mm at 14.5 and
16 m/s, exponent 0.964; these speeds are about 10 % apart, so the result carries the flag
`NARROW_SPEED_RANGE_BELOW_20_PERCENT`). Result: `third_octave_self_excited_chatter`
CONSISTENT_LEADING, score 18; every other transverse hypothesis WEAKENED or CONTRADICTED and
every lengthwise hypothesis CONTRADICTED by the transverse orientation.

**Bearing order** (`artifacts/band_diagnosis/bearing-order-demo.result.json`): modelled on a
published aluminium case (Innoval: 20-25 mm bands, pitch independent of speed, 315 Hz at
470 m/min = 2 x BPFI of a work-roll bearing); work roll 0.284 m (with 0.40 m the same bearing
gives 35 mm and 221 Hz). Pass 1.0 -> 0.70 mm at 7.83 m/s; pitch 24.92 mm at 6.0 and 7.83 m/s;
measured 314.3 Hz. Result: `order_locked_drive_or_bearing_excitation` CONSISTENT_LEADING,
score 8, best match `bearing:WR_chock_4row_TRB:2x_bpfi` (mismatch 0.007 %). This pass is
stable with beta = 0.5 (`u_op/u_crit` = 0.650) but would be unstable with beta = 0
(`u_crit(0)` = 4.10 m/s, ratio 1.91): the margin of a mill that by construction shows no
chatter rests on the bite-damping closure.

### 11.4 What the model says about thin gauge for chatter

Source: `artifacts/band_diagnosis/thin-gauge-chatter-demo.result.json`, `schedule_sweep`.
Six passes with speeds rising and friction falling as mills run them; flow stress
190 -> 270 MPa; tensions 15/20, 20/25, 20/25, 25/30, 25/30, 25/30 MPa.

| pass | gauge [mm] | speed [m/s] | friction | R'/R | Q_s/K_mill | u_crit beta 0.5 [m/s] | u_crit beta 0 [m/s] | u_op/u_crit | u_op/u_crit(0) | onset [Hz] | pitch at u_op [mm] | rel. ripple per um run-out (WR 2x) | thermal gap closure (upper bound) | t/D on 0.30 m deflector |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | 2.20 -> 1.40 | 3.0 | 0.08 | 1.090 | 0.68 | 12.55 | 3.37 | 0.239 | 0.89 | 145.2 | 20.7 | 4.06e-4 | 0.017 | 4.67e-3 |
| P2 | 1.40 -> 0.90 | 5.0 | 0.07 | 1.140 | 1.13 | 13.60 | 3.63 | 0.368 | 1.38 | 156.9 | 31.9 | 4.69e-4 | 0.027 | 3.00e-3 |
| P3 | 0.90 -> 0.60 | 7.5 | 0.06 | 1.212 | 1.76 | 14.89 | 4.38 | 0.504 | 1.71 | 169.7 | 44.2 | 5.41e-4 | 0.040 | 2.00e-3 |
| P4 | 0.60 -> 0.42 | 10.0 | 0.05 | 1.298 | 2.41 | 15.48 | 5.20 | 0.646 | 1.92 | 179.6 | 55.7 | 6.31e-4 | 0.057 | 1.40e-3 |
| P5 | 0.42 -> 0.30 | 13.0 | 0.04 | 1.389 | 2.99 | 15.24 | 5.61 | 0.853 | 2.32 | 186.6 | 69.7 | 7.23e-4 | 0.080 | 1.00e-3 |
| P6 | 0.30 -> 0.21 | 16.0 | 0.03 | 1.456 | 3.22 | 13.27 | 4.83 | 1.206 | 3.31 | 189.1 | 84.6 | 8.34e-4 | 0.114 | 0.70e-3 |

The same passes at the final-pass friction 0.03 (`at_case_friction`): critical speed (beta
0.5) 5.96, 8.27, 10.43, 12.19, 13.27 m/s for P2..P6 (P1 at friction 0.03 rejects: no unique
interior neutral point).

- **At equal friction a thinner pass is more stable in this model**, not less: 5.96 m/s (P2)
  to 13.27 m/s (P6), because the plastic strip stiffness `Q_s` grows faster than the entry
  gauge falls (`Q_s/K_mill` 1.13 -> 3.22).
- With the schedule's own friction the critical speed is nearly flat (12.55-15.48 m/s) and
  drops on the last pass, where friction is lowest. What rises steadily is the
  operating-to-critical speed ratio, 0.239 -> 1.206, because thin passes are run fastest; only
  the final pass crosses it.
- **Without the bite-damping closure** every pass except P1 is above its critical speed
  (ratios 1.38-3.31).
- The relative gauge ripple per micrometre of run-out at 2 x work-roll rotation doubles
  (4.06e-4 -> 8.34e-4 per um), and the free-expansion thermal gap-closure fraction of a 5 K
  stripe rises from 0.017 to 0.114; the bending strain `t/D` falls (yield-point bending marks
  become less likely at thin gauge).

**The one measured chatter onset with mill parameters (`TM-LC7`, X31).** Niroomand, Forouzan &
Salimi (2015) [E9 FT] give a two-stand steel mill with every structural input and a measured
onset of 124.6 Hz and 5.81 m/s. Its stand structure is the one of `chatter.py`; its process
model is not, so `benchmarks.py` runs stand 2 with three substitutions (rigid rolls; a Coulomb
coefficient 0.026566 with the paper's mean friction stress; stand 2 alone) [run]. The frequency
agrees (lower loaded symmetric mode 121.88 Hz, onset 122.30 Hz, ratio 0.98) because it is set by
the stand and the strip stiffness. The critical speed does not settle anything: 8.10 m/s is 0.93
of the reference if the paper's 5.81 m/s is the strip speed between the stands (stand 2 then
exits at 8.715 m/s [D]) and 1.39 of it if 5.81 m/s is stand 2's exit speed; it moves from 5.73
to 9.26 m/s for a Coulomb coefficient of 0.02 to 0.03 [run] and rests on the bite-damping
heuristic: without it the model is unstable from about 0.52 m/s in its upper mode (481 Hz), at
the low end of the scanned speeds. So the case checks the stand and strip-stiffness part of the screen on a steel mill; it
does not check the speed at which chatter starts, and it is not a validation on an aluminium
foil mill.

**The rate share of the bite damping (B1; C3 itself is not implemented).** A rate-sensitive
flow stress gives a force in phase with gap velocity [D, re-derived in SPEC18]: the bite strain
rate gains `-h_dot/h_mean` when the gap moves, so `F_hdot_rate = -F_Y*Y*m*l_d/(h_mean*u*
ln(h0/h1))` and the transit fraction it alone would justify is
`beta_rate = F_Y*Y*m/(Q*h_mean*ln(h0/h1))` (`F_Y = dF/dY` of the operating bite model,
`Q = -F_h`). With `hardening.rate_temperature` the result carries it as
`chatter.rate_sensitivity_damping` beside the heuristic `bite_damping_transit_fraction`;
reported only, the stability results use the heuristic unchanged. On the published foil case
(half-space bite, 80 GPa strip spring, m 0.027: `F_Y*Y` 4.8213e6 N/m, `Q` 5.57561e11 Pa)
`beta_rate` is 0.046375, 9.3 % of a heuristic 0.5: the measured rate sensitivity explains a
tenth of the damping the heuristic assumes.

### 11.5 Levers and coolant for chatter

Lever table of the thin-gauge demo (`levers`; baseline 13.27 m/s, 4.83 m/s with beta 0):

| change | u_crit [m/s] | u_crit beta 0 [m/s] | ratio to baseline |
|---|---|---|---|
| entry span x2 | 19.59 | 9.04 | 1.477 |
| entry span x0.5 | 9.04 | 2.50 | 0.681 |
| friction x0.7 | 9.69 | 2.96 | 0.731 |
| structural damping x2 | 16.79 | 9.94 | 1.265 |
| structural damping x0.5 | 11.81 | 2.40 | 0.890 |
| reduction x1.2 | 12.10 | 3.93 | 0.912 |
| entry tension x1.5 | 12.23 | 4.24 | 0.922 |
| entry tension x0.5 | 14.30 | 5.46 | 1.078 |
| exit tension x1.5 | 13.49 | 4.98 | 1.017 |
| exit tension x0.5 | 13.06 | 4.70 | 0.985 |
| friction x1.3 | rejected (radius ratio 1.532) | | |
| reduction x0.8 | rejected (radius ratio 1.507) | | |

Directions are generated from these numbers: lower friction, higher reduction and higher
entry tension lower the critical speed; exit tension has a small opposite effect; a longer
entry span and more structural damping raise it. The literature disagrees on the friction and
tension effects (section 15). Coolant acts on chatter through friction and film thickness;
with a `tribology` section the friction-speed slope enters the speed-consistent critical speed
(8.4). It acts on lengthwise bands through the roll temperature field (section 7).

### 11.6 What the thickness gauge keeps of a mark (`measurement.thickness_gauge`)

SPEC17 package 5 (gap C7, gauge part; `physicroll/band_sensors.py`). A gauge with a
few-millisecond response at 10 m/s averages over centimetres, so 10-40 mm marks are invisible
to it (gap study C7; foil gauge response under 10 ms [TM-LC24 VP]). With
`measurement.thickness_gauge` the result gives, for every pitch observation at its own speed,
the measured vibration frequency and the modelled chatter onset frequency at the operating
speed, about how much of a mark of that pitch the gauge keeps [D, re-derived in SPEC17]: a mark
`A*cos(2*pi*x/p)` passing at `u` has frequency `f = u/p`; a spot of length `L` keeps
`|sin(pi*L/p)/(pi*L/p)|`, a first-order response with time constant `tau` keeps
`1/sqrt(1 + (2*pi*f*tau)^2)` (an averaging length `u*tau`); sampling at `dt` aliases when
`f > 1/(2*dt)`. A pitch is resolvable when the product is at least 0.5 (analyst choice [D])
and it is not aliased; the shortest resolvable pitch at the operating speed is given in the same
sense: every pitch at or above it is resolvable, every shorter one is not
(`band_sensors.resolvable_pitch`: the one root of `G = 0.5` on `[L, 10 m]`, exact by bisection,
since `G` rises monotonically with the pitch there and the side lobes of the spot average stay
below 0.5; with a sample interval at least `2*u*dt`). `shortest_resolvable_pitch_status` is
`FOUND` or `NONE_IN_SEARCH_RANGE` (no pitch up to 10 m), `shortest_resolvable_pitch_limited_by`
names the limit (`spot_and_time_constant` or `sampling`), and the report and the app word each
outcome on its own. With
`gauge_variation_amplitude_m` each row gives the amplitude before the gauge, a lower bound of
the true amplitude if the mark has that pitch; below a gain of 0.01 (`GAUGE_AMPLITUDE_MIN_GAIN`,
analyst choice [D]: near a zero of the spot average the ratio grows without bound) it is null
with a note. This is a spot average and a first-order lag
only; real gauges have other filters (scanning frames, digital filters, noise), which are not
modelled. Worked numbers (spot 10 mm, 5 ms, 1 ms sampling; `tests/test_band_sensors_gauge.py`):
the thin-gauge demo's 84.08 mm pitch at 16 m/s (190.3 Hz) is kept at 0.161 (spot 0.977, time
constant 0.165), 76.47 mm at 14.5 m/s at 0.161, the bearing demo's 24.92 mm at 7.83 m/s
(314.3 Hz) at 0.076; `u*tau` at 10 m/s is 50 mm.

Flags: `GAUGE_TRANSFER_APPLIED`; `GAUGE_KEEPS_LESS_THAN_HALF_OF_OBSERVED_MARK`;
`GAUGE_NOT_DETECTED_BUT_MARK_NOT_RESOLVABLE` when `gauge_variation_detected` is false and no
observed pitch is resolvable: "not detected" then carries no information, the note names the
hypotheses whose evidence uses that observation, and **the tally is not changed** (SPEC17 open
decision 2: flag only; the item "gauge variation not detected" counts as before); and
`LENGTHWISE_MODEL_BAND_NOT_UNDER_GAUGE` when modelled lengthwise bands exist and none passes
under the gauge (`bands_under_gauge`, from the steady profile of section 7.6). No demo carries
a gauge description. Not built: accelerometer position and detection lead time (no formula in
the reports), gauge noise, calibration, scanning frames.

## 12. The report

How to read the report, in short:

- Start with the first page. It stands alone: when the run was made and with what version, the
  result, what was entered, what the result is and is not, and how to read the source codes.
- Then read "The causes that fit best" (the candidate causes the observations support, with what
  speaks for and against each) and "What to check next" (the tests that would separate the
  remaining candidates). All the engineering detail follows as appendices.
- The score is an **ordinal evidence tally, not a probability**. A higher score means more
  weighted agreement with the observations as entered, not a stated likelihood.
- Flags say how far to trust a number. For example: `BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL`
  (the roll bite comes from the experimental foil model, an order of magnitude only),
  `CHATTER_NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT` (the model chatter frequency lies above the
  span-wave limit, so the chatter speed margin is not used as evidence) and
  `USER_SUPPLIED_INPUTS_NOT_VERIFIED` (a case with `synthetic: false`: the tool has not
  checked your inputs). Every flag is listed in the flag index of `docs/limitations.md`.
- Every result carries the status `SCREENING_RESULT_NOT_PLANT_VALIDATED`.

If the case describes the mill's shapemeter (`measurement.shapemeter`: zone width and count),
the report also shows what each zone would read for every modelled band, with a table of how
much a band narrower than a zone is diluted. These are zone means of the model, not a forecast
of the shapemeter screen: no flatness controller is modelled (section 7.6).
A supplied strip temperature scan across the width (`width_model.strip_temperature`) adds
the flatness a shapemeter measures hot beside the flatness after cooling (section 7.7).
With `width_model.flatness_control` the tool also simulates a closed spray loop on that
shapemeter with its own control law (section 7.12): whether such a loop would settle with the
entered valve steps and times, and which valve events it would make. It is not what the plant's
controller did, and it changes no score.

The rest of this section describes every part of the report.

`<slug>.report.html` is a self-contained page (inline SVG, no scripts), produced by
`physicroll/band_report.py`; its first page and its two keys are made by
`physicroll/report_front.py`. The order is: the first page, one A4 page with the words of the app's
own summary; then what the page of the app shows first (the causes and what to check next; for a
set-up result the closest limit of each pass, the last checked pass, strip breaks and output); then
the appendices: "What was entered, in full", every cause with its evidence, the engineering
sections, "Limitations and sources", "About this report" (the status, the provenance, the notes on
the result in plain words and its flags) and "Key to the source codes, in full".

The date and the version on the first page are those of the run's own record. In the app they come
from the run's `meta.json`. A report made on the command line says "not recorded", so the same case
always gives the same file; `--run-record` writes the date of the run and the version.

"Inputs" on the first page says where the values come from: a worked example or a test case whose
file marks its values as made up (`synthetic: true`), a case file given as real, or a form a person
filled in, with how many values the person entered and whether the mill values are marked as the
mill's own.

For a foil case (a `foil_regime` block in the result) a red-framed box headed "Foil gauge:
closed-gap rolling likely, not modelled" stands with the engineering sections (described below). A
v1 result has the phase-1 sections. A v2 result adds the case notes, the family statement and the
lengthwise, process and dynamics sections; when the observed or leading family is
lengthwise the appendices lead with the lengthwise sections and move the transverse (chatter)
sections into a block headed "Marks across the strip (chatter): supporting detail for this
case". Sections of the lengthwise demo report
(`artifacts/band_diagnosis/lengthwise-bands-demo.report.html`):

| section | what it shows |
|---|---|
| Along or across the strip | the `family_summary` text, the observed family and the family of the leading hypothesis, the number of non-contradicted hypotheses per family, and a one-line summary of the key observations as entered |
| The causes that fit best | each `CONSISTENT_LEADING` hypothesis with the criteria that support and contradict it; up to three other `CONSISTENT` hypotheses of the observed family with theirs |
| What to check next | `recommended_next_measurements` (the confirming tests of the top three and the key missing observations) |
| Across the width: predicted against observed bands | upper panel: steady roll radius growth with the actual and with a healthy header, nozzle positions; lower panel: flatness at the three levels of the shape chain (the thick line is the linear-feedback level), dashed lines at the observed positions; a note on a saturated band and on the whole-sheet indicator. Tables: Steady stripes (peak, half-peak width, I-units per level, state in the mill and after tension release, buckling utilisation, stripe heights for a band in the mill, after release and at 2 I-units); the nozzle-pattern ripple; Flatness levels of the steady profile (rigid, compliance only, with width coupling (kernel), with feedback) with the warn paragraph of section 7.14; Which predicted source each observed band matches; Which pitch the gaps are multiples of; Tension troughs (span wrinkling); then two-tone, grinding feed, incoming ridges and crown lines; with an angular layout, the block "Roll surface within one revolution" (the layout used, a chart of the surface temperature against the angle at three stations, a table before / after the bite, lowest, mean and the mean model's value, the time-scale line beside the published 20 s, the bias sentence) |
| What the flatness control would do (SPEC19 package 4) | at the end of the shapemeter section, only with `width_model.flatness_control`: the statement that this is what such a loop would do with the tool's own law on this model, the set-up, the status sentence, the end-state warning for an unsettled loop, the repeating pattern, a chart of the largest zone error against time with the dead band, a valve map, the zone outcomes ("could the control" remove, make or leave a band), the first ten predicted events and the low-order sentence |
| A zone step test, emulated (SPEC19 package 5) | after the flatness-control block, only with `width_model.zone_step_test`: the test set-up, the reading of the zone for each series with its 60 s fit, the table of fitted constants per series and test length, the finding with the window dependence and the statement that a match is not evidence, the model's three time scales |
| Measured roll profile (SPEC20 additions) | inside the width section: the bands with de-trending orders 2 and 4 and the largest difference, the warning "subtract the grinder's target curve before entering the profile, or state the curve" with `ROLL_PROFILE_BANDS_DEPEND_ON_DETREND_ORDER`, and "this profile cannot show a mark narrower than X mm" with `ROLL_PROFILE_GRID_TOO_COARSE`; `GRINDER_CHATTER_NOT_EXCLUDED_NO_GRINDER_DATA` appears in the flag list when a work-roll pitch fits no simple count but a grinder pattern |
| What the rolls do (SPEC23 package 3) | inside the width section, only with `width_model.roll_stack`: how to read the two levels, the held quantity and its source, one chart of the exit gauge across the strip at both feedback levels, a table with both levels side by side (feedback stiffness, screw load, strip and kiss force, kiss share and length, crown, edge drop, kiss stiffness, share of a load step to the strip, bending for a flat low-order profile, the three kiss onsets with the side on which the rolls touch, or the status in words), the sentences of every step and search per level, and the transfer note; one level is never printed without the other (mill-data demo report) |
| Full length: tilt, entry wedge, off-centre strip (SPEC23 package 7) | inside "What the rolls do", only when a level carries a computed `full_length` block: the strip centre, tilt and wedge as entered with the frame, a table per level (status, screw load and kiss force per side, gauge at the strip centre, exit wedge, crown at each edge, work-roll rotation, tilt influence on the order-1 flatness, tilt for a level strip or the search status in words) and the sentences of the state, the tilt influence and the tilt search per level; nothing is drawn when the half model applies (test fixture in `tests/test_band_roll_stack_full.py`) |
| Roll ends and strip edges (SPEC23 package 8) | in the width section after the steady stripes, "Roll growth beyond the strip edges" in every v2 report with a steady roll temperature: a sentence on the barrel ends (insulated, or the end coefficients, heater power and heat through the ends as entered) and a table per strip edge (roll beyond the edge, mean cooling there, Biot number, decay length from the closed form, fitted decay length or the fit status in words); in "What the rolls do" four rows per level (the mean I-units over the last 25 mm, the edge tension above the mean exit tension or "not given (slack edge)", the line load over the centre value, the edge status in words), the edge sentence per level, a note with the published context and whether a limit was entered, and in the full-length table the same per edge (near / far) (mill-data demo report; render tests in `tests/test_roll_ends.py`) |
| Spray rows (SPEC23 package 9) | in the width section after "Roll growth beyond the strip edges", "Spray rows of the header" only when `width_model.spray_rows` is entered: a sentence with the header's mean weight over the strip and the oil-supply bound in words (taken from the rows entered with the held supply beside it as the carry-over bound, as entered, or not decided by this header with the reason), and a table per row (role, share of the flow, whether the zone valves switch it, whether it stays on, coolant and whether it is the row's own, nozzles and pitch, mean weight over the strip actual / healthy, heat removed); in the local-sources event lines a sentence on which bound the header or the entry took and the supply-to-need ratio at the worst lane (the two values coincide or differ); in the screens, "Coolant spray coverage" as not assessed with the reason when rows are entered (render tests in `tests/test_spray_rows.py`; no demo carries rows) |
| Strip coupling (SPEC23 package 6) | in the width-coupling paragraph: the pointwise feedback with the entry-tension term and the span check (a table of `kappa x span` per span and wavelength, with its sentence); with `width_model.lateral_flow` a block "Sideways metal flow in the roll gap": how to read it, the finding, the peaks with and without the filter at the linear-feedback and the kernel level (or the reason the kernel level is not formed), the single-cosine band ratios per level, the limitations; in "What the rolls do" a third column for the entry-tension level when it is on, and with an entry profile the rows entry crown, exit crown change, proportional crown and effective heredity coefficient with their sentences (mill-data demo report) |
| A hot stripe: roll growth, oil film, softer metal, strip temperature | only with `width_model.local_coupling` (inside the width section, after the friction-stripe block): the local state at the largest roll surface difference and the oil supply, a chart of the four terms and both sums, the band and event tables (both transfer levels, the net at inlet weights 0 / entered / 1 and the sign words), one sentence per row, the force sensitivities with their bite model and time scales, the sign note, and the warning "Read the signs, not the digits." |
| Short-lived bands (cooling-zone switching events) | per event: radius deviation against time with the in-mill, after-release and reporting thresholds, and the event table of 7.4 (rows for the stripes of an event with several groups of adjacent nozzles, and for attribution flags, appear only when present; a fade beyond the attribution window reads "not attributable after ... s: a later event switches nozzles in the same neighbourhood"); the growth-rate note and the open discrepancy |
| How the result changes with gauge | a generated direction sentence, then the gauge-trend text, two charts and the table of 7.3 |
| Every cause, with its evidence | every hypothesis grouped by family (observed family first) with standing, score, evidence items and confirming test |
| Marks across the strip (chatter): supporting detail | Main numbers of the roll-gap model, What the model predicts on the strip, Chatter: the speed where vibration starts to grow, The chatter check for every pass of the route, Vibration sources against speed, How much roll run-out shows on the strip, What moves the chatter speed, and other checks (with coolant spray coverage and other screens) |
| Process: friction, flow stress, pass heating | section 8: friction against speed, flow stress per pass (supplied, computed, used), pass heating, speed-consistent critical speed; with pass records, the block "Friction from your pass records" (section 8.5: one row per record with the friction from force, slip and torque and their first-order intervals, the joint value, the agreement, the load and slip exponents; the summary sentence; the implied contact friction; a warning that nothing is applied); with a logged roll force on any pass (`process.route_friction`), the table "Friction of the route passes" (section 8.5.1: per pass the friction used and where it came from, the roll-gap model, the flow stress used and its source, the friction at a 5 % lower and higher flow stress, the logged force; under it each pass's sentence, with the roll-contact line, and the block's limitations); a friction left empty in the case is printed in every table that shows it (the key numbers, the pass-schedule sweep, the friction per pass and its chart, the speed-consistent critical speed) as the friction used with its source, for example "0.0334, backed out of your logged roll force (computed at the upper end: from the roll contact alone 0.0283 to 0.0334)"; with `mill_limits`, the block "Mill limits" (section 3.13: one table with the passes as columns, the roll-gap model, force, torque, slip, roll speed, roll and motor power and reel tensions, then every check as a word (within, above the limit, below the minimum, no limit entered, ...) and the pass status; a table of the roll, strip and coil checks with their reasons; the flags and limitations of the section) |
| Recipe rules: softening of the coil, pinhole limit by gauge | with `recipe_checks` (sections 3.1 and 3.12): the coil temperature and where it comes from; a table of the battery 90 C row, the alloy's softening-onset status and each published onset row (status in words and the plain sentence); the pinhole limits at the final gauge per standard and grade (gauge band, maximum per m², status, source and read tag, sentence); what the sources do not give; flags and limitations. Nothing without the section |
| Set-up check: the closest limits | with `setup_check` (section 3.14); laid out block by block under "The set-up check part" below: the answer first (product, route, the margin closest to an entered or published limit per checked pass, the statement that it is not a verdict), one table per checked pass (the last open), the route rows, then Part B with `setup_check.sensitivity`. Nothing without the section |
| Gauge control, drive and incoming variation | section 9 |
| Limitations and sources | result limitations, known disagreements in the literature, sources |

**The foil box** (`artifacts/band_diagnosis/battery-foil-demo.report.html`) shows, from
`foil_regime`: where the case sits against the reported closed-gap onsets and the three
disagreeing sources; the implications list (the trade statement on load at closed gap as the limit of a long, hard kiss, open-gap levers and
gauge control, compliance transfer without the shunted load, online against offline
flatness, rule-only foil defects); the bite model of the case pass with its reliability
text, force per width against the reported 0.9-2.3 kN/mm, forward slip and the reason
Hitchcock rejected it; a table of bite model and force per width per schedule pass, with the
rejection reason for a pass without a bite; an "Extended roll-bite domain." paragraph when a
pass lies below 20 um exit gauge or above 50 % reduction, with the `extended_bite_domain` text
(what the numbers are worth, and "NOT CREDIBLE ..." for a pass whose force lies outside the
0.9-2.3 kN/mm reported for battery-foil passes); a "Below the roll-bite model floor" paragraph
when a pass is under 8 um, asking whether that pass is single-sheet or doubled (or, with
`material.final_pass_doubled` set, stating the plant's answer; the foil demo shows the
single-sheet statement there, in the implications and in the product question); the wrinkle
rule of thumb against the largest model band; and the product question. Directly after the
foil box comes **"Product check (published envelope, literature survey)"** when the result
has `product_check`: the product, the alloy designation and temper used, the evidence-neutral
note, a table of verdict words per pass and item (upper case for a value outside the published
span, "(final pass)" marked), the nearest published passes for the case pass and the final
pass with their read status, the flags and the catalogue limitations; without a product it
says "not supplied" and lists the catalogue ids. After it, **"Material selection (literature
proposal, to confirm with the plant)"** when the result has `material_selection`: the plain
sentence, the bands of the final and the case pass, the options table at the final gauge
(GB minimum, typical Rm, usual choice, evidence, sources), the two proposals (a fallback
proposal marked "evidence WEAK"), the case against the band (alloy, temper, yield stress, a
verdict per pass) with the indicator-only caveat, flags and limitations. For a v2 case with a
width model or tribology, a **"Process temperatures"** section follows the process section:
the case's thermal inputs and the modelled outputs against the literature (`thermal_check`,
section 3.12), the battery coil limit line, the growth-time text, any property-risk statement,
the quarter-barrel note and the heat-partition / spray sensitivity table; since SPEC17 a line
under the inputs table on the basis of the spray coefficient ("The two are not on the same
basis", with the jet-zone equivalent when `spray_wetted_arc_rad` is given) and a "Fire limits"
table (or "Fire limits not checked: no flash point given"). The width section prints the
wide-foil note under the tension-trough table below 100 um; since SPEC19 package 12 the table has two more columns (the lateral compression from the roller alignment and the critical misalignment for troughs in mm/m, "no alignment survey" without one) and, for each span with a survey, one line with the misalignment, the taper and its equivalent angle, the critical misalignments, the roller deflection (beam quantities, no stress derived), the foil factor and, with a supplied plant stress, the comparison of the two. Since SPEC19 package 13 the section "Gauge control, drive and incoming variation" has, when the case has `foil_gauge_control`, the block **"Gauge control by speed and tension"** after the gaugemeter block (which then ends with a pointer to it): the regime sentence, the bite model, sensitivity basis and friction closure, the sensitivity table for both gap modes (with percent of gauge), the speed effect with its basis in plain words, the loop line (dead time, crossover, margins, attenuation band, peak), the gauge error left at the roll, coil and chatter frequencies, the disturbance table with the trim needed and whether it saturates, the step response, with `reels` the table "Reels and coil run-out" (per reel the once-per-revolution and coil-on-span frequencies, damping, tension and gauge ripple, the mark pitch at the coil radius and at the core, whether the resonance is met) and with a schedule the table "Ripple carried from pass to pass", and the limitations; without the section nothing is printed. A v2 report has a section **"What a
shapemeter would show"** right after the width section (section 7.6): the set-up sentence, a
chart of the zone readings of the steady profile (bars) over the fine model profile (line) with
the threshold (dashed) and the nozzles (ticks), a table per profile (band position, model peak,
half-peak width, zone, zone reading, reading / peak, "would show" or "would probably not
show"), the dilution table, the nozzle map sentence and the "no flatness controller" warning.
Without a shapemeter the section is one paragraph ("No shapemeter was described ...", with the
38 % of a 20 mm band in a 52 mm zone computed by the top-hat formula). With a thickness gauge
the section adds a table "What the thickness gauge keeps" (source, pitch, speed, frequency,
spot, time-constant and combined fraction kept, aliased, resolvable), the shortest resolvable
pitch, the not-detected note (the tally is not changed) and the bands under the gauge
(section 11.6). The width section ends with
"Strip temperature and flatness" (section 7.7): with a scan, the scan points, a chart of the
mechanical and the as-measured-hot profiles with the thermal term, the table of the four
profiles (meaning, largest band, in-mill state, state after release) and the warning "The
temperature profile was supplied, not computed. Flatness measured hot and flatness after the
coil has cooled differ by the thermal term: X I-units at Y mm."; without a scan one line ("a
1 K hotter fibre reads about 2.4 I-units loose", the textbook coefficient). Then "A friction or
oil-film stripe as a band source" (section 7.8): the per-pass table (gauge, force, load
exponent, I-units per 1 % with feedback and compliance only, marks), the trend text, the sign
note, the supplied stripes with their states, the flagged placeholder conversion and the
limitations; without a screen one line. Then "Measured roll profile" (section 7.9): the profile
chart (measured, removed polynomial, local deviation), the stripe table with I-units and
states, the shapemeter readings and the stiffness indicator in one sentence; without a profile
one line. In a v2 report the tension-lines hypothesis shows the candidate pitch as a short
table (radius, candidate pitch, "candidate, not evidence", the ruler test). The v1 report is
unchanged. Further down, the
chatter-speed and Gauge control sections carry the warning "OPEN ROLL GAP ASSUMED ..." (the trade
statement as the sources', the published counter-evidence and, with a computed stack, its
load-step share per level; SPEC23 package 4). With the bender as a computed actuator the
flatness-loop block ends with "The bender as a computed actuator": the level that drives the
controller (pointwise) and the kernel level's effect beside it, the bending range, the bending
change at the start and the end, the order-2 part before and after the bender, the check
against the recomputed rolls (predicted and recomputed order-2 change, the miss against the 10 %
threshold, the kiss force at the start and the end) and the caveat; the foil gauge block shows
"Kiss stiffness from the roll stack, beside" (both levels side by side, the stack value over
the entered one, the note that the sensitivities above keep the entered value or zero). When
the shape chain is not assessable the width section opens with "Strip-shape chain not
assessable: <reason>" and lists what is still evaluated; with supplied shape inputs it says
"Strip-shape chain from SUPPLIED shape inputs (not verified by the tool)" with the
provenance; an incoming ridge without a bite is marked "(proportional estimate, no bite)".

The gauge-trend section is headed "How the result changes with gauge", which asserts no
direction. Directly under the heading one sentence, generated from the `width.gauge_trend`
rows of the model stripe (first against last assessable pass, a ratio within 1/1.1-1.1
counting as roughly unchanged), states the direction of the in-mill onset and of the
after-release onset separately, says whether each changes on every pass or only overall and
whether the after-release values are reporting-threshold upper bounds, gives the verdict
(both falling toward the thin pass: "thinner is worse for this mechanism in the model"; both
rising: "thinner is less sensitive for this mechanism in the model"; otherwise mixed) and
names any pass that was not assessable and, after "Not credible (excluded from the
direction):", any pass whose extended-domain bite force lies outside the range reported for
battery-foil passes (the rows are taken thick to thin by exit gauge; a not-credible row is
also left out of the two charts). The gauge-trend text follows unchanged, then, when
the result has it, a paragraph "Bite-free thresholds." with `gauge_trend.bite_free_text`
(section 3.5). In the gauge-trend table a pass without a roll bite keeps its bite-free cells
(dead-band half-width, critical ridge height, and the trough-onset and roller-wrinkle columns
of both spans, which appear when the rows carry them); its bite-dependent cells read "no
roll-bite result", the first one with the rejection reason; an extended-domain row is labelled
"(bite NOT CREDIBLE: force xR outside the reported battery-foil range; excluded from the
direction)" or "(extended-domain bite: force inside the reported battery-foil range,
unvalidated)". In the sheet
demo: "... the in-mill onset stripe height falls from 3.61 µm to 2.44 µm (x0.68, overall, not
on every pass), and the after-release onset falls from 0.626 µm to ≤ 0.108 µm (x0.17, on every
pass; reporting-threshold upper bounds); thinner is worse for this mechanism in the model." In
the foil demo: "... to F2 0.030->0.018 mm (plant pass 2, final)): the in-mill onset stripe
height rises from 1.19 µm to 17.5 µm (x15, on every pass), and the after-release onset rises
from ≤ 0.046 µm to ≤ 0.594 µm (x13, on every pass; reporting-threshold upper bounds); thinner
is less sensitive for this mechanism in the model. Not credible (excluded from the
direction): ALT2 0.025->0.012 mm (thinnest product, alternative final pass) (extended-domain
bite force 6.19 kN/mm, x2.7 the nearer end of the 0.9-2.3 kN/mm reported for battery-foil
passes)." (section 3.5). When the time simulation fails (a very stiff bite can exceed its
step limit) its section shows the failed state with the reason.

**The main numbers of the roll-gap model show the values actually used.** The rows "mean flow stress used" and
"friction coefficient used" give the value every section used; when it differs from the
supplied one (computed flow stress, or computed friction with
`tribology.use_computed_friction`) the supplied value follows in brackets, as in the demo:
"2.826e+08 Pa (computed; supplied 2.7e+08 Pa)". The "bite source" row reads
`experimental_mattress` for a mattress bite, `reduced_half_space` for a half-space bite
(option `half_space` or `auto_half_space`), otherwise the bite's own source
(`derived_slab_hitchcock` in the lengthwise demo; `experimental_mattress` in the foil
demo). In the result JSON a mattress bite's own `source` field reads `supplied` (for example
`chatter.critical_speed.bite_source` and the gauge-trend `bite_source` of the foil case pass);
the `bite_model` fields (`experimental_mattress`, `reduced_half_space`) are the ones to read.
With a half-space operating bite the result also carries `bite_extras` (section 10.3).

**Reading in-mill against after-release.** Every band state comes in pairs, written in plain
words in the tables. *In the mill*: "hidden under mill tension" (`LATENT_UNDER_TENSION`: flat,
a stress stripe a shapemeter can see when the band is at least about one zone wide, section
7.6) or "buckled in the mill" (`MANIFEST_BUCKLE`; "(feedback
saturated)" is added when the saturation step of 6.2 applied). *After tension release*:
"visible after tension release" (`MANIFEST_AFTER_TENSION_RELEASE`) or "flat after tension
release" (`FLAT_AFTER_TENSION_RELEASE`), from the local mode. A band hidden in the mill and
visible after release is a band that appears on the coil, at the slitter or on the table;
compare it with the observation `visible_only_after_tension_release`. Buckling utilisation is
printed only below 1 ("≥ 1" otherwise), because once a band buckles the saturation inflates
the number. The reported flatness level is the one with the exit-tension feedback; the rigid
and compliance-only levels are bounds for comparison, not predictions. When a bound's
thickness change would reach the exit gauge (a roll bump times the number of striped rolls of
at least the gauge for the rigid bound; a very soft strip for the compliance-only level) that
bound is reported as not defined (state `RIGID_BOUND_NOT_DEFINED` or
`COMPLIANCE_ONLY_LEVEL_NOT_DEFINED`, its numbers null, a reason, the flag
`RIGID_BOUND_NOT_DEFINED_BUMP_REACHES_GAUGE` or `COMPLIANCE_ONLY_LEVEL_NOT_DEFINED_CHANGE_REACHES_GAUGE`),
its curve is left out of the chart with a note, the gauge-trend text says "rigid bound not
defined on ...", and the level with the feedback, the states, the onsets and the scores are
unchanged. Onset heights limited
by the reporting threshold are printed as "≤ ... (limited)" and are upper bounds. The global
(whole-sheet) released mode is printed as an indicator only, not charted, and is not a band
prediction (7.2).

**The set-up check part** (SPEC24 package 9; `artifacts/band_diagnosis/setup-check-demo.report.html`)
is one part of the report, shown only when the result carries `setup_check` (the page of a
result without it is unchanged, its style included). It is built so that the first screen gives
the answer and everything else opens on demand (`<details>`, no script); it prints with the
collapsed headings visible. Block by block:

1. **The answer, on one screen.** The product (and the product's scope sentence where the tool's
   single-stand screen does not cover it, framed as a warning); the route in short labels with
   the pass under study, the passes checked, the rows left out and whether the last pass is
   doubled (hover a label for the full schedule label); then one line per checked pass: the
   row closest to an entered or published limit, its value against its limit and where the
   limit comes from, the status in words with the margin, and, for a thickness row, its
   condition ("at a held screw position, no gauge control credited"). The route's closest row
   is marked. Directly under it: "A margin from a screening model compared with a literature
   limit; not a verdict on the product." A legend gives the six kinds of status (mark, colour
   and words) and the four origins of a limit.
2. **How to read this part** (collapsed): what a margin and a status are, why a limit the tool
   computes itself is read apart, and the two estimates of the roll model by name.
3. **Closest to a limit the tool computes itself** (collapsed): the rows against the chatter
   critical speed, the kiss bending, the critical ridge height or the trough threshold, each
   with its status and full sentence (A6 (b): they never enter the headline).
4. **The table, pass by pass.** One collapsible block per checked pass; its heading carries the
   pass, "pass under study", "doubtful" where the roll-gap model is outside its range, and the
   row count per kind of status. The last checked pass is open. Rows are grouped: what the
   product must meet, the pass and the mill, marks and defects on the strip. Columns: what is
   checked, value (a range where there are estimates), limit with its kind ("at most", "at
   least", a window) and a mark saying where it comes from (entered, published, computed by the
   tool, threshold set by the tool; the source and its tag in the mark's title and in the
   details), margin ("room ...", "outside by ...", "none: at the limit"; a share of the limit
   only up to 100 %; a percentage quantity in percentage points), and status. A row with a
   status and no number says what kind of check it is ("inside its range", "a check without a
   number" for the roll-gap model's range); a row without a model reads "no model", one that
   needs an input "needs your value". The roll-kiss row reads as what it compares: "bending in
   use: 0 kN per chock", "the rolls clear above 241 to 244 kN per chock" (computed by the tool:
   the work rolls touch below it) and "241 to 244 kN per chock short", with no share of the
   limit anywhere (the value is a setting, so the share carries no information). The status is in
   words with a mark (✓ within, ▲ close: within with less than 10 % of the limit left, ✕
   outside, ◐ depends on the estimate, ⊖ not assessed, dashed circle: no comparison) and a
   colour, all three formed from the same status (L17). Under the status a few words of
   condition: the gauge budget's ("at a held screw position, no gauge control credited", or
   the loop credited for the once-per-revolution part only), "against a limit the tool computes
   itself", or the plain reason a row is not assessable. A row's "details" (closed) holds the
   long sentence, the estimates, for a thickness row what the gauge variation is made of and
   the disturbances, the limit's source line and a provenance line (where the values come
   from, the engine paths and the internal names of the roll model's estimates; the only
   place those appear). Directly under the pass heading, above the table (SPEC26 package 2):
   the friction of the pass and where it came from, in the words of section 8.5.1 ("Friction
   0.03 as you entered it."; for a friction backed out of the logged roll force: the force,
   the roll-gap model, the flow stress and the friction at a 5 % different flow stress, then
   the roll-contact line: the whole force is on the strip, or "Computed at the upper end of
   the friction your force allows: ..." with the interval, or the sentence that the friction is
   lower if the work rolls touch); for a backed-out friction a second line says that the
   logged force holds only the roll force against the mill's maximum and how many rows are
   marked "rests on the flow stress"; those rows carry that mark beside their name. No value,
   margin or status changes.
5. **The route and the final gauge**: the classes judged once for the route in the same
   table; the classes with no model, set before or after rolling or of the doubled pass
   collapsed with their sentences.
6. **How this check was made, and its limits** (collapsed): the section's own sentences, rows
   by status, the limitations and the provenance of the inputs (an input path in the app's
   words: "the product under What are you rolling").
7. **Part B** (only with `setup_check.sensitivity`): the number of re-solved states; per pass
   what is already outside at the operating point with what would bring each back (a linear
   estimate, not checked, and what the same move uses up first), the rows not counted in any
   window collapsed with their reasons, and the full statement collapsed; the box **Friction
   ends** with the once-per-pass sentence on the tool's two assumptions on friction, placed
   above everything that shows an end (A2, A10); **What moves it**: one table per group of
   limits (entered or published first, then "beside, against a limit the tool computes
   itself"), per margin at risk its status and margin, then the settings that move it most
   with the step, the estimate and the friction end where they apply, the change of the margin
   ("more room" / "less room" in the margin's unit) and a bar to the right (more room) or left
   (less room) scaled to the largest change of that margin, and a line with the settings the
   model has no link from ("a gap of the model that says nothing about the mill") and those
   below what it resolves; **How far each setting can go**: one table, a line on the margins
   already outside first; per setting its value now, a range bar, how far down, how far up,
   what ends it and the status of each direction ("↕" when both agree); a setting's name is
   short, its qualifier on a second line. A setting with two
   friction ends has a heading row and one row per end, each named. The range bar draws only
   what the run holds: the range searched (grey), the operating point (tick), solid to where a
   margin is used up (with an end mark), solid to the range end where none is, light over a
   bracket where the amount is not known, nothing where there is no window. The status words
   are short ("ends here (checked)", "linear estimate only", "none used up in range", "no link in the
   model", "amount not known", "not established", "others already outside"), each explained in
   the legend under the table; "no link" reads "no window: a gap of the model" in the row. The
   full sentence of each setting, the speed term of the gauge budget, the full sentence of each
   margin and the matrix of every cell (margin against setting, the change for the smaller step
   or the cell status in words, both friction ends) are collapsed below, with Part B's
   limitations.
8. **Along the coil** (only with `setup_check.along_coil`; SPEC25 packages 2 to 7 compute it,
   package 8 lays it out; section 3.14.1; `artifacts/band_diagnosis/along-coil-demo.report.html`;
   render tests in `tests/test_band_report_along_coil.py`). One part at the end of the set-up
   part, in its design: the answer first, the tables on demand. The along-coil demo's part is
   about 2 300 px tall at 1280 px with the timeline open and the other parts collapsed (about
   11 100 px as a plain run of tables before package 8); its first box is about 770 px.
   - **First box, nothing to open.** "A screening of one coil run from the values entered: not
     a record of the mill and not a verdict."; the ramp sentence; then per pass at most six
     lines, one per part that was computed, each a takeaway with its status as word, mark and
     colour from the same status (the kinds of the set-up part's legend): *the coil* (the time
     from threading to the end of the tail, the share of the strip at the run speed, when the
     slow-down starts and how far above its core the entry coil is then); *the roll gap at lower
     speed* (per friction end: with friction held "nothing changes with speed"; at a law end the
     lowest speed with a state, the gauge there "if the screw stays at its run position", and
     the speeds refused with the reason); *the reels* (the closest entered reel-drive limit, or
     that the reel drive limits are not entered; then, labelled "computed by the tool", the
     largest tension error without inertia compensation through the ramps and whether the strip
     would go slack); *the main drive (the rolls)*, its own line so that its status never
     reads as covering the reels (per friction end with states, its closest entered limit with
     the speed and the room left, the speeds it is not checked at, and the limits not entered);
     *crown and bending* (per friction end formed, whether the bending for a
     flat strip stays within the bender range you entered and its closest approach with time and
     phase, per estimate of the roll model by its plain name; an end not formed with its reason);
     *the tail* (against the thickness tolerance, with its condition, where the tail gauge
     leaves it per gauge response; or why it is not compared, with the gauge change at no entry
     tension). The lines without a limit (the coil, the roll gap at lower speed) carry their own
     neutral mark, "computed, no limit"; "no comparison" stays for a comparison looked for
     without a limit. A part that was not computed is one line saying what it needs. Under the lines:
     the friction-ends box (each end is one of the tool's assumptions, a mill can lie outside all
     of them) with the steel benchmark sentence and its clause, and a legend of the kinds used.
     The headline rule of the set-up part holds: only an entered or published limit gives a
     line its "within" or "outside"; a value against a limit the tool computes is labelled so.
   - **The coil: phases, times and speeds** (open on the last pass). The timeline's statement,
     then the speed profile: the whole coil, and below it the start and the end drawn again,
     magnified ("Start, magnified: the first 100 s", "End, magnified: the last 100 s"), each with
     its own time axis, the magnified windows shaded on the whole coil and named in a caption.
     Its points are the phase boundaries of the table; between them the line is straight
     (constant acceleration). Phase names above each panel, boundaries dashed. Then the table
     (phase, start, duration, exit strip, share of the coil, exit speed) and the timeline's
     sentences.
   - **The roll gap at each speed, as if steady** (collapsed). The L19 sentence, then the two
     readings, each in its own table so that a row never holds a number of the other: "if the
     gauge is held at the run gauge" (speed, friction end, friction, roll force, screw move) and
     "if the screw stays at its run position" (exit gauge and the roll force there, with the gap
     open and with the work rolls touching outside the strip; with the bearing oil film when it
     is entered); friction held in one row, consecutive speeds refused for the same reason in
     one row. A third small table: "the entry tension that would hold both the gauge and the
     screw at their run values", each cell the speed states' own sentence for its status
     (`entry_tension_to_hold_gauge_and_screw.sentence`: the tension with its change against the
     run and its reel force against the unwind tension range you entered; or none below the
     flow stress, none above zero, or not found, each with its reason). The pass's
     sentences, the bearing-film sentence, and "how this part is computed" (limitations, basis
     as provenance) collapsed.
   - **The reels: torque and tension through the ramps** (collapsed). Per reel one small table
     (phase and point, coil radius, motor torque at the motor shaft, its tension, inertia and
     loss parts at the reel shaft, against the drive's limits when any is entered, the tension
     error without compensation, computed by the tool, and with compensation, each with the
     gauge it leaves on a second line in words ("1.37 % thinner": more tension leaves a thinner
     strip; a band without a sign reads "up to ... either way"), the lowest tension held, computed by the tool);
     one line above it when the limits or the loss torque are not entered, and the reel's
     sentences below it, which name each missing value by its plain name with its key in
     parentheses. A reel that is not computed shows its "needs" line and the values at the reel
     shaft only. Then the gauge error both reels leave (the two reels' parts added at their
     worst, a sum of magnitudes, labelled so) against the thickness tolerance, its
     status as word, mark and colour with the condition ("during the ramp only, over ... m of
     strip ..."), and the main drive at each speed.
   - **Roll crown and bending along the coil** (collapsed). Per friction end formed one chart:
     the bending for a flat strip against time, one line per estimate of the roll model under its
     plain name (no band over the friction ends, A3 (a)), points only where computed; an end of
     the bender range is drawn as a line when it lies within one data span of the points and is
     otherwise stated under the chart with its distance ("Lower end of the bender range, -250 kN
     per chock: 553 kN below the lowest point, off the chart"); the roll crown on its own small
     panel (a line through every recorded time, points at the times of the table); phase
     boundaries dashed and named ("start", "run at speed", "end"). An end not formed is named
     with its reason and not drawn. Then per estimate the table (time, phase, exit speed, roll
     crown, whether the work rolls touch outside the strip, bending for a flat strip, room to
     the bender range) and the part's sentences.
   - **The tail: the entry tension falling to zero** (collapsed). Per friction end with a state
     one chart: the exit gauge change at a held screw position against the entry tension (0 to
     100 % of its run value), the re-solved points per gauge response, the gauge budget's linear
     estimate as a dotted line in the colour of its response, the thickness tolerance as a
     horizontal line when it is compared; an end refused at every tension is named, not drawn.
     Then the two readings in their own tables, in the speed states' wording ("if the gauge is
     held at the run gauge", "if the screw stays at its run position"), the linear estimate beside the re-solved gauge, the trough threshold of
     the entry span in its own small table, and the tail's sentences.
   - **How the timeline was formed** (collapsed): the inputs used (plain name, value, entered or
     from another input), the block's limitations, its basis and provenance.
   - **Not covered along the coil** (visible, closing the part): the three out-of-scope
     sentences.
   Charts are inline SVG without script, drawn in the set-up part's colour tokens (both themes);
   every chart point carries the value of its table row, and a test compares them. At a phone's
   width the charts scale to the column and the tables scroll inside their own box. A result
   without the block renders as before; a set-up-path result (section 12, the set-up check
   report) carries the same part.

**The part "Recipe"** (only with `setup_check.recipe` supplied; SPEC27 package 6; section
3.14.2; `artifacts/band_diagnosis/recipe-demo.report.html`, from
`scenarios/band_diagnosis_recipe.json`; render tests in `tests/test_band_report_recipe.py`). It
opens the set-up part, above the answer of item 1, because with a proposal the set-up check's
tables are for the proposed passes. In order:

1. **The statement and the search, on the first screen.** One sentence first: a proposal within
   the limits the tool knows of, from a screening model on the values entered, not a set-up for
   a mill and not a verdict. Then the search's own sentences (the proposal from stock to product
   gauge, the fewest passes under each set of blocking limits, the closest blocking limit and
   its room) and the sentence that the set-up check below checks the proposed passes.
2. **The proposed passes.** One overview table (pass, entry and exit gauge, reduction, run
   speed, entry and exit tension, roll force, main drive, strip exit), then per pass
   (collapsed) what set each value and what binds it: the search's sentences of the pass and a
   table of quantity, value, what set it, limit and room, and the row's status in the pass's
   set-up table, in the set-up table's own words and colours. Room is a share of the limit and
   never above 100 %; a value at its limit is marked as close, not as within.
3. **The states of the coil** (per pass the record covers; with the default
   `states_for: "last"` the last pass). A count of cells per status and the friction ends
   named, then:
   - **The recipe at a glance**: one compact table, the states as the ten columns in time order
     (threading, tension coming on, speeding up, reaching the run speed, the run, the slow-down
     trigger, slowing down, a quick stop, the tail, the heel) and as rows only the settings and
     expected values that recur across the states, one row per family: strip speed, rate of
     speed change, screw move from the run position, roll force, entry and exit tension as reel
     forces, unwind and rewind reel motor torque, bending for a flat strip (cold, hot and warm
     roll), main-drive power, strip exit temperature, coolant and spray (one setting for every
     state). The families are data of the record (`recipe_record.FAMILIES`, `CELL_FAMILY`: one
     family per cell id at most), so the app reads the same rows. A cell gives the value in
     short (smallest to largest where it has several parts or speeds; per friction end on its
     own line, "no value" where an end is refused) or its status mark ("no model", "needs this
     input"); where a state has two cells of a family (the start and end of a ramp) both are
     shown, and the row's name says what a state-specific cell is (the largest roll force
     during the ramp, the tail at no entry tension). A state a family does not belong to reads
     "not applicable"; a blank cell is a state the record gives no value of it in. An entered or
     published limit sits under the row's name. The table fits a 1366 px screen without
     sideways scrolling (about one screen tall on the demo); on a phone each row becomes a card
     that lists only the states with a value or a mark.
   - **Every value, state by state**: one collapsible list per state (the first open) with
     every cell of that state, also those not in the table at a glance, each value per friction
     end with a refused end's reason as its hover text.
   - **Every cell in words** (collapsed): each cell's sentence, with its limit and reason.
4. **Your recipe values beside the tool's** (only with `recipe.plant`): the comparison's
   sentences and provenance, a table of your entered values (quantity and state, your value,
   the tool's value per reading, the status: inside or outside the window the tool computes
   (with the limit it comes from), with no window, shown with no model or no value of the tool
   to compare), and per
   plant pass (collapsed) the run rows matched by exit gauge. It is a comparison, never a
   verdict on either value.
5. **How the recipe was formed** (collapsed): the block's and the record's sentences, its
   limitations, the basis and the provenance.
6. **Not covered by the recipe** (visible, closing the part): head gauge and tail pinching; the
   build-up over the spans and the gauge loop; the profile handed from pass to pass; coolant per
   state; doubled passes and products outside the single-stand screen; the speed term of the flow
   stress and the friction law.

   What it does not show: no number in the part is validated against a mill (the demo's values,
   its plant values included, are synthetic); "inside the window" says only that two numbers
   fall in one entered window; a cell with no model or no value is named, never filled. A block
   that failed or was not run reads as one state sentence under the statement. A result without
   `setup_check.recipe` (or with it `not_supplied`) renders as before, its style included; a
   set-up-path result carries the same part. The recipe demo runs the search, the check of the
   proposal, the state table and the comparison in about 3 to 4 minutes on four cores.

The roll model's two estimates are named in the part by what they mean for the pass, as in the
app: "if strip tension acts strongly on the gauge" (the roll model with tension acting at each
place across the width on its own, the published form; in the engine the pointwise level) and
"if strip tension acts weakly on the gauge" (tension spreading sideways across the width, the
tool's second estimate; the kernel level). Which one acts strongly is read from each pass's own
feedback stiffness (`setup_check.passes[].estimate_names`). The page has a dark theme (it follows
the reader's system setting; the charts of the other sections keep a light card) and keeps text
contrast at 4.5:1 or more in both themes; at a phone's width the wide tables scroll inside their
own box.

## 13. Verification evidence

The tests check that the code implements its equations and that the screening logic recovers
causes planted from the same models. They say nothing about whether the models describe a
real mill.

| module / test file | what is checked |
|---|---|
| `chatter.py` / `tests/test_chatter.py` | eigenvalue solver (diagonal, rotation, companion, defective cases); single-DOF critical speed and onset frequency with and without bite damping against the Routh-Hurwitz closed form; closed-form undamped modes; bite-derived force against the independent contact solver; sensitivity signs; time trace against eigenvalues; static and resonant frequency-response limits |
| `band_signatures.py` / `tests/test_band_signatures.py` | pitch doubling with speed; exponent classification and the < 5 % speed-spread guard; bearing-order identities; catalogue pitches and resonance round trip; AA5182 bending window; spray coverage of uniform, non-overlapping and blocked headers; free thermal growth rising with thinner gauge; film-ratio labels and status strings `MIXED_SUBSTANTIAL_CONTACT_LUBRICATION` / `MIXED_FIRST_CONTACT_LUBRICATION` / `HYDRODYNAMIC_LUBRICATION` and the common-industrial-window flag (SPEC17) |
| `roll_thermal.py` / `tests/test_roll_thermal.py` | steady uniform `T = Tc + q/h` at every radius; lumped-limit exponential approach and axial decay length `sqrt(k_z*R/(2h))`; pure radial transient against the Bessel series; long transient reaching steady state; energy conservation to round-off; grid and time-step convergence; blocked-nozzle stripe position and size; zone-off-then-on growth law `2*alpha*dh*(Ts-Tc)/(rho*c)` in the resolved and lumped models, faster surface temperature and faster decay in the resolved model (`test_zone_off_then_on_grows_then_decays_and_skin_effects`); healthy header weight averages to 1; expansion constraints differ by `1 + nu`; difference-profile stripe detection |
| `strip_shape.py` / `tests/test_strip_shape.py` | zero exit-tension force sensitivity reproduces the compliance-only transfer and I-units exactly and a tiny positive value is continuous with it, a negative value is rejected (`test_zero_sensitivity_is_the_compliance_only_limit`); compliance and transfer check values; sinusoid as eigenfunction; feedback-off numbers unchanged; `Q_eff` formula; gauge-independent feedback limit (`test_gauge_independent_limit`); mean component keeps `Q`; worked example latent with feedback; saturation formula; 3 um stripe states at three gauges; Rayleigh limits (uniform compression, embedded zone); released local / global modes and the top-hat edge-spike limit; heredity and Shohet-Townsend check values; coil-ridge formula, yield onset and thin-gauge scaling; trough and wrinkle check values and scalings; spacing and position matching |
| `bite_tribology.py` / `tests/test_bite_tribology.py` | viscosity `beta` from the kerosene data points; film check case (62.8 nm, film ratio 0.209, within 5 % of the quoted 65 nm); film linear in speed and viscosity; closure limits and slope; friction falling monotonically with speed; pass heating check (49.35 K) and energy closure; Voce mean against quadrature; literature fits carry the warning; regime labels and window (`test_regime_labels_and_window`: 0.005, 0.01, 0.5, 0.99 `MIXED_SUBSTANTIAL_CONTACT` with the window false / true / true / false, 1.0 and 3.0 `MIXED_FIRST_CONTACT`, 3.01 `HYDRODYNAMIC`, no result contains `BOUNDARY`; SPEC17) |
| `mill_dynamics.py` / `tests/test_mill_dynamics.py` | static run-out and stroke transfer; full compensation prints run-out through; amplification rising with `alpha`; entry-thickness limit; mass-flow limit with tension coupling; `alpha = 0` reproduces `chatter.py`; first-order loop interaction reported and removed by roll-off; neutral mode at `alpha = 1`; hardness sensitivity and static limit; coil-synchronous frequencies; three-mass torsional benchmark; reel inertia; roll-speed DC limit; speed-change gauge shift |
| `foil_bite.py` / `tests/test_foil_bite.py` | rigid limit reproduces the slab force, slip and torque within 1e-3; sheet case conventional and of the same order as Hitchcock; foundation modulus is the fixed point of the contact length; end-zone equilibrium and smooth exit junction; work identity and grid convergence; Hitchcock-rejected pass solves; foil regime with shear within Coulomb; rejection of a 50 -> 25 um pass at a nominal friction of 0.10 (not the published case, where 0.1 acts on asperity contact areas only, weighted by the contact-area ratio and capped at shear yield [BT-S3 EX]), the limiting gauge and a sticking exit; the large-slip flag `FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL` (renamed in SPEC17); force trends; sensitivity signs match Hitchcock |
| `halfspace_bite.py` / `tests/test_halfspace_bite.py` | influence coefficients against the uniform-grid closed form (`kappa`) and a quadrature of one hat, their slope against a central difference; Hertz line contact recovered (80 elements: 2.6e-3 of the indentation depth at all nodes, 7.6e-4 inside 0.8a; 160 elements 1.1e-3 and 2.7e-4); equations equal unknowns for `A F`, `A B F`, `A B E F`; the Winkler limit reproduces the mattress solver (force within 1 %, slip within 0.002); the planner's worked numbers pinned (published case `W_bar` 92.936, seven sheet and foil rows, a sheet pass within 8 % of the mattress); work identity below 1e-4; the three A B F candidates beyond the friction limit (eq. (16) shear 1.446, 1.030, 2.941) replaced by A B E F or A F; the strip-modulus trend (40 GPa 96.751, 160 GPa A B F candidate 90.933); a doubled grid moves the load by 0.37 %. `tests/test_halfspace_bite_cases.py`: the selection table of fifteen passes (structure, rule, `W_bar` to 1e-4 of the planner's values), the regime boundary against E1 eq. (29), load continuity, zone E under 0.3 % of the load, path independence and warm start equal to cold start, rule 6 message, the battery-foil and lengthwise schedules (13 passes in under 30 s), the shear-cap march where the mattress rejects, the printed-end family (W_bar 88.62 / 102.62 / 117.47 at 21 / 10 / 5 um, thickening before the exit). `tests/test_halfspace_bite_branch.py`: the same three passes with a Newton budget of 20, 40 and 80 per march step give the same load; the degenerate branch is rejected by rule `SLIP_CONSISTENCY`. Software checks only: a value near a published load would not validate the model |
| friction closure and fits / `tests/test_bite_tribology.py` (`LoadSharingClosureTests`), `tests/test_asperity_contact.py`, `tests/test_band_v2_sections.py` (`LoadSharingClosureSectionTests`) | the closure table of section 8.1 (contact ratios, friction and slopes at `mu_c` 0.09 and 0.03, the placeholder beside it) to 5e-6; the five published points returned exactly (an identity, not a benchmark) and continuity across each; valley films; the Eyring, Newtonian and capped valley numbers; the 0.045 flag on a low cap; the required contact friction, bite state and cap; the default closure unchanged; the Christensen, Wilson-Sheu, crushing-rate and flow-factor values, and that no engine module imports the fits; with the new closure the friction rows carry its keys and flags while bite and scores stay those of the placeholder case, and the fixed point converges; `tests/test_benchmarks.py`: `BT-G3-CRUSHING-LAWS` |
| oil properties / `tests/test_bite_tribology.py` (`OilPropertyTests`), `tests/test_band_v2_sections.py` (`ViscosityTableSectionTests`) | viscosity table: the planner's interpolated and extrapolated values (1.206440e-3 Pa s at 50 C ... 1.921860e-3 at 20 C) and segment coefficients, the local coefficient against a finite difference, a two-point table equal to the exponential law to 1e-12 (also through the friction section), flags, validation; Roelands: the index 0.657133 and the viscosities of section 8.1, its slope at zero pressure equal to the Barus coefficient, its domain error; Eyring and limiting stresses default to none, validate, and the flag below 0.045; the example oil carries a tag on every entry; `tests/test_benchmarks.py`: `BT-G3-FILM-E6-T42`, `BT-V4-FILM`, `A9-PRESSURE-LAWS-KEROSINE` |
| half-space bite in the engine / `tests/test_halfspace_bite_sensitivity.py`, `tests/test_band_halfspace.py`, `tests/test_band_halfspace_default.py` | the sensitivity tables of the published case (spring and rigid strip) and 140 -> 70 um pinned and within 1e-3 of the planner's prototype; chord equals full Newton (1e-6); signs; the one-sided tension flag; the three-model comparison on the battery-foil demo within 1 % of the planner's table; with `half_space` (coarse battery-foil case, S3 and F2) the operating bite, `bite_extras`, the levers, the speed-consistent block, gauge trend, schedule sweep, friction stripe screen and pass heating all name the half-space model, and F2 (3.24 kN/mm) is marked not credible; `auto_half_space` falls back where Hitchcock stops; the template case with the default option gives the same result as before this package apart from the not-supplied `bite_extras` (sha256 pinned); a solver failure makes the bite not assessable without stopping `diagnose`. Software checks only |
| roll surface cycle / `tests/test_roll_skin.py` | the half-space closed forms (sinusoid amplitude within 0.5 % and lag within 1 degree; constant flux within 4 % and 1.5 % with 48 cells; step in `h` 0.5724 within 0.5 %); the planner's cycle (before / after the bite, lowest, mean, flux, 60 revolutions, mean coefficient and its ratio); energy (deep flux within 1.5 %); superposition to 2e-3 K; nine unit solutions within the 3 s budget; layout validation messages naming the two regions and the wetted-arc consistency; in the engine (template case, supplied bite) the section, `not_supplied` without a layout, every other width result, the bite and the hypotheses identical with and without it, the reduction to the mean model with sprays all round (pitch-averaged, 1 % of the surface excess) and the report block |
| spray calibration / `tests/test_band_spray_calibration.py` | twin tests on the battery-foil roll (quick numerics): both kinds recover 3400 W/m2K within 2 % and the misfit curve has its minimum there; with noise of the stated uncertainty the true value lies inside the reported interval; footprint equivalent with a wetted arc; a measurement beyond the range gives `AT_SEARCH_LIMIT`, a header-off scan an hour after the stop `NOT_DETERMINED_FLAT_MISFIT`; the refusals `TOO_FEW_POINTS` and `NO_CONTRAST`; validation messages; the CLI prints and writes nothing; `tests/test_benchmarks.py`: `TM-LA8-SPRAY-FIT` (reference only) |
| a published foil-mill set-up force model, a reference record / `tests/test_literature_wan97.py` | SPEC29 package 7 as amended by A1 (research step N.R6): the three measured passes of L2-WAN97 (alloy 1100, 840 mm, 0.40 → 0.24, 0.24 → 0.15, 0.16 → 0.11 mm at 1533, 1564, 1105 kN) as cases `L2-WAN97-P1` to `-P3` in `physicroll/benchmarks.py`, with the paper's printed deformation resistance (no strain, speed or temper assumed); the paper's model has two unknowns, the radius and its coefficient times the friction, so that product is fitted per pass at assumed radii of 100 to 140 mm (lambda 0.6) and the friction is printed under both printed readings of the coefficient (9.603 and 8.603); beside it the friction the tool's sheet model needs to meet the measured force. Checked: the cases run, their values are pinned, the verdict is "published value only; inputs not recorded" and never within the band, the re-read's table is reproduced (0.330 / 0.327 / 0.244 at 100 mm), both readings are printed, the implied friction against the radius is stated, and what is missing to reproduce a pass is listed. It shows that the tool's sheet model needs about three times the friction the paper's model implies (0.058 to 0.106 against 0.017 to 0.040); it does not show that either is right: the radius and the friction are not printed |
| heat partition / `tests/test_bite_tribology.py` (`HeatPartitionTests`), `tests/test_band_heat_partition.py` | the closed form against the scheme (1e-5) and its asymptotic branch; the worked numbers of section 8.2 (1e-4); energy balance to 1e-9; zero conductance gives share 1, zero heat changes nothing, a hotter roll gives a share above 1 and the flag; in the engine the heating rows carry the block, with the option absent the result without the new keys equals the result with the partition switched off, with it set pass heating and the width model's roll heat fraction follow; the report line; `tests/test_benchmarks.py`: `TM-LA19-HEAT-SPLIT` |
| flow stress law forms / `tests/test_bite_tribology.py` (`FlowStressRateTemperatureTests`), `tests/test_band_rate_temperature.py` | the worked numbers of section 8.3 (1e-6); `m(T)` and its floor; factor limits; a negative late slope accepted with the positivity rule and its flag; the Tome form against a hand value (169999724 Pa to 1 Pa) and Simpson against 512 panels; the fit recovers a Voce law from 6 exact points (1e-3, positive and negative slope), flags 4 points and refuses 2; in the engine the rows carry the factor, `use_rate_temperature` needs computed flow stress, with it false nothing else differs, `chatter.rate_sensitivity_damping` equals the formula, and the worked damping share 0.046375 |
| friction from pass records / `tests/test_band_friction_identification.py`, `tests/test_band_friction_identification_scan.py` | force, slip and torque generated at friction 0.027 on the battery-foil case pass return 0.027 from each quantity and jointly (1e-3), consistent, with a flow-stress scale of 1.000, for the mattress and the half-space bite (at most 42 solves); the load and slip exponents of the three regime cases of section 8.5 (1e-3) and the weak-slip mark on the published case; an unreachable slip gives `NOT_FOUND` and `MEASURED_SLIP_NOT_REPRODUCED_BY_CONSTANT_FRICTION_BITE`; two records at two speeds give the slope and a contact friction that reproduces each friction through the load-sharing closure (1e-6); the worked contact friction 0.04086; validation messages; `not_supplied` without records; hypotheses, scores, bite, chatter, levers, screens and process identical with and without records; the report block renders and escapes; `tests/test_benchmarks.py`: `BT-V2-FRICTION-HS` |
| `benchmarks.py` / `tests/test_benchmarks.py` | software pins and recorded discrepancies against published cases (BT-V1 with the caveat that its caption value 118 is not grid-independent and a contact-length row, BT-V2 at two assumed radii, BT-V3 Fig. 1 and eq. 29, SS-V2, SS-V3, TM-LC7 run on stand 2 with three substitutions (rigid rolls, equivalent Coulomb friction, one stand): mode 121.878 Hz, onset 122.303 Hz against 124.6 Hz measured, critical exit speed 8.1014 m/s against 8.715 or 5.81 m/s, indicative only; `test_tm_lc7_hitchcock_rejects_the_pass_with_real_rolls` keeps substitution 1 necessary; the chatter harness reproduces the thin-gauge demo's 13.267836 / 4.829571 m/s and 189.109442 / 188.911169 Hz; the reduced half-space rows BT-V1-HS (verdict `REFERENCE_NOT_GRID_INDEPENDENT`; `test_bt_v1_hs_reference_not_grid_independent` passes because the load at a 5 um end is more than 1.3 times the load at 21 um, which records that the published value depends on an unstated end length and does not mean the physics is right), BT-V2-R89/R135-HS, BT-V3-FIG1-140UM-HS, BT-V3-EQ29-HS and BT-X29-LOAD-EXPONENT-HS, pinned on 2026-11-20). Each project value is pinned to a literal recorded with its date and commit (1e-6 relative): a failing pin is re-recorded deliberately, with a line here, never loosened. A separate verdict against the published value is asserted; `test_bt_v1_recorded_discrepancy_mattress_is_0_42_of_half_space_load` passes because the model is 0.42 of the reference, which records the gap and does not validate the physics. SPEC23 package 5 (section 7.16, pinned on 2026-11-22): `P3-JIA11-T2-KISS` with the three strip stiffness factors 0.5 / 1 / 2 of the assumed law and the planner's numbers to their printed digits; `test_p3_jia11_t2_kiss_recorded_discrepancy_kiss_force_is_1_7_of_the_published` passes because the kiss force is 1.70 of the published one, which records the gap and does not validate the stack; the calibrated `p_c` gives 620.25 kN to 1e-9 by a full solve and a bracket without a sign change is `BRACKET_NOT_VERIFIED`; `P3-MAS83-F17-KISS`: the -40 tf state `CONVERGED_WITH_DAMPED_STEPS` recorded in the entry, the other three `CONVERGED`, the shares 35.5 / 26.5 / 17.6 / 9.2 %, the stored camber flat at zero bending to 1e-12 m (the camber search itself in `test_slow_p3_mas83_camber_search_returns_the_stored_camber`, run with `PHYSICROLL_SLOW_TESTS=1`, about 40 s); a published value of zero is refused as a reference (no ratio). |
| `band_diagnosis.py` / `tests/test_band_diagnosis.py` | planted third-octave chatter, bearing order, backup-roll mark, yield-point bending and blocked-nozzle band lead; healthy header not a band risk; missing observations never contradict; scoring, standings and the leading rule of 6.4; graceful bite failure; supplied bite; lever directions computed; zero-tension lever not assessable; rejected damping variant is a row; strict validation; determinism; report escaping; v1 report unchanged; CLI; the three scenario files load and the two v1 demos lead; review fixes (`ReviewFindingTests`): the coil strip map uses the matching coil (`test_coil_strip_map_uses_the_matching_coil`), the spindle candidate is matched without drive geometry (`test_spindle_candidate_matched_without_drive_geometry`) |
| `band_width.py` / `tests/test_band_lengthwise.py` | planted truth for each of the nine lengthwise hypotheses; three shape levels with the feedback always on; healthy header gives no stripes; gauge trend (buckling stress and dead band fall, after-release onset carries the trend, in-mill onset falls less); tension-release rule table; spacing beyond 8 pitches not comparable; any non-longitudinal orientation contradicts every lengthwise hypothesis; lengthwise demo leads with `nozzle_thermal_stripe` at coarse settings; event attribution (`EventAttributionTests`): a later event on the same nozzle is not attributed to the earlier one (`test_later_event_on_same_nozzle_not_attributed_to_earlier`), a short event's peak profile is the snapshot at the measured peak (`test_short_event_peak_profile_is_the_measured_peak`), separated nozzles are monitored per stripe (`test_separated_nozzles_monitored_per_stripe`); heat-streak tribology item (`test_heat_streak_regime_item`, SPEC17): with tribology and no temperature limit `NEUTRAL`, with a limit below the modelled exit temperature `SUPPORTS` / weak, the planted case still leads |
| `band_process.py`, report / `tests/test_band_v2_sections.py` | computed values replace supplied ones only when flagged; speed-consistent critical speed; gauge-control amplification; drive and incoming sections; `auto` falls back to the mattress model; missing sections not supplied and v1 unchanged; v2 validation; determinism, report and CLI; report section order and escaping; key numbers show the values actually used (`test_key_numbers_show_the_values_actually_used`); the engine's central-difference sensitivities equal the `mill_dynamics` ones for a Hitchcock bite (`test_hitchcock_sensitivities_unchanged_by_engine_central_difference`); review fixes (`ReviewFindingTests`): a schedule row labelled like the case pass keeps its computed flow stress (`test_schedule_row_labelled_case_pass_keeps_operating_flow_stress`), mattress-bite sensitivities use the mattress model (`test_mattress_bite_sensitivities_use_the_mattress_model`); speed margin beyond the 0.05-60 m/s scan (`SpeedMarginScanRangeTests`): the reviewer's case (supplied bite, damping 0.21, 100 m/s, scan `STABLE_OVER_SCANNED_RANGE`, operating point unstable) supports strongly with the basis named and the chatter score 5 instead of 0; 10 m/s with no crossing still contradicts as before; zero slip in the pitch kinematics only (`KinematicSlipOnlyTests`: a supplied slip of 0.6 gives a not-assessable screen showing 0.6 and no skidding support; a slip of -0.01 still skids); coverage band-risk stripes matched as intervals (`CoverageIntervalMatchTests`: the reviewer's 0.065 m band in the 0.06-0.14 m gap supports and agrees with the screen, a band 0.045 m from every interval contradicts, modelled point sources still match by centre); 100 m/s stable at the operating point (damping 0.6) contradicts with the new wording; supplied `shape_inputs` with a zero exit-tension force sensitivity (`ZeroFeedbackSensitivityTests`): the steady shape and the case-pass gauge-trend row are assessed, feedback-level numbers equal the compliance-only ones, no nan / inf, a negative value is rejected at validation; inlet angle of the film (`InletAngleTests`, SPEC17): a mattress operating bite has `film_inlet_radius_ratio` 1.0 and its film ratio times `sqrt(contact_radius_ratio)` equals the former call to 1e-9; a Hitchcock bite keeps `film_inlet_radius_ratio == contact_radius_ratio` and the lengthwise demo's film ratio 0.180115 |
| foil phase (`band_diagnosis.py`, `band_width.py`, `band_report.py`) / `tests/test_band_foil.py` | **width section without a bite** (`NoBiteWidthTests`, a 60 -> 30 um pass at friction 0.05 that both bite models reject as sticking): troughs, coil ridge (proportional estimate, ratio 0.5), positions and thermal stripes present, shape parts individually not assessable with the bite error, flag set (`test_width_section_runs_without_a_bite`); model-based and not-assessable items never contradict (`test_missing_model_parts_never_contradict`); without bite heat the thermal parts are not assessable and the rest runs (`test_without_bite_heat_thermal_not_assessable_rest_runs`); supplied shape inputs take precedence for the case pass, flag and report note, provenance escaped (`test_shape_inputs_supplied`); shape-input validation (`test_shape_inputs_validation`); `foil_regime` block, closed-gap flag, `BELOW_EVERY_REPORTED_ONSET`, wrinkle onset `1e5*40e6/70e9` (`test_foil_regime_block_without_bite`); determinism, foil box, no nan/inf in the report (`test_determinism_and_report`). **Rules** (`FoilRulesTests`): every `foil_tension_lines` branch including the gate (`test_tension_lines_rules`); the nozzle, roll-surface (backup-roll downgrade to weak), trough and heat-streak extensions, the film-ratio gate and the heat-streak tribology item (regime label never supports; exit temperature above the limit supports weakly; SPEC17) (`test_extended_rules`); foil measurement lines only below 100 um (`test_next_measurements_for_foil`); the wide-foil trough note below 100 um only, trough numbers unchanged (`WideFoilTroughNoteTests`, SPEC17 X12). **Planted truth**: regular 10 mm lines on 50 -> 25 um foil lead with `foil_tension_lines` (`test_tension_lines_lead`); orientation plus exit gauge, or plus film ratio, alone never lead (`test_orientation_and_gauge_alone_do_not_lead`). **Case-pass identity, zone-duration fallback, supplied-bite tables, sensitivity-mix flag** (`CasePassIdentityTests`, `ZoneDurationFallbackTests`, `SuppliedBiteGaugeTrendTests`, `SuppliedBiteScheduleTablesTests`, `SensitivityMixFlagTests`). **Torsional strip map**: 10 Hz mode, predicted pitch 1.0 m at 10 m/s, no foil block at sheet gauge (`test_torsional_strip_map_pitch`). **Schema**: v1 and earlier v2 files still load, a v1 case may not carry foil fields (`test_v1_and_existing_v2_files_still_load`). **Foil demo** (`FoilDemoTests`, coarse numerics, the plant's passes and the alternative route, no AGC or drive): the route in the file (S1-S3 assumed stock route, F1 50 -> 30 um = case pass, F2 to 18 um, ALT1 50 -> 25 um and ALT2 25 -> 12 um at 52 %, assumed gauges labelled, every other pass at or below 50 %, speeds inside the published spans, `material.product`), leads with `nozzle_thermal_stripe`, zone hypothesis consistent, mattress bite inside the reported load range, wrinkle comparison, latent in the mill and manifest after release, open-gap note, no floor flag, mattress bites on F2, ALT1 and ALT2 with their extended-domain flags, `extended_bite_domain` listing 18 and 12 um with the credibility marks (ALT2 ratio above 2, "NOT CREDIBLE" in the text), no case-pass mark, the product check (alloy `1235`, final passes F2 and ALT2, nothing outside the published range on the case and final passes, nearest published passes present), the extended-domain limitation, single-sheet statement, foil box before the leading hypotheses, "Extended roll-bite domain" and "Product check" in the report (`test_foil_demo_leads_with_planted_cause`); the **direction of the foil gauge trend** (`test_foil_gauge_trend_direction_runs_against_thinner_is_worse`): seven rows, ALT2 marked not credible with ratio above 2, the credible rows ordered by exit gauge S1, S2, S3, F1, ALT1, F2, along which the in-mill onset and rigid bound rise and linear-feedback I-units fall, the exit-span bite-free thresholds fall on every row, the text names ALT2 after "Not credible (excluded from the trend):" and spans 0.135 -> 0.018 mm, and the report's direction sentence ends at F2, says "thinner is less sensitive for this mechanism in the model", names ALT2 as not credible and marks its table row. **Final pass doubled or not** (`FinalPassDoubledTests`): absent or null keeps the question, `false` records single-sheet with the faces implication and no flag, `true` adds `DOUBLED_FINAL_PASS_NOT_MODELLED`, non-boolean values rejected, ignored at sheet gauge, the demo carries `false`. The direction test also pins the **bite-free values**: dead band, ridge height, trough onset and roller-wrinkle thresholds of both spans on every row, and the bite-free sentence ("falls on every pass" four times; the two entry-span quantities are not monotonic across the two routes). The **product question** is worded from the case ("The thinnest pass in this case exits at 18 um" or "... 30 um, which fits ..."; no "16-18"; `FinalPassDoubledTests`, `test_foil_regime_block_without_bite`); a sheet schedule with every pass assessable gets no span-threshold keys and no bite-free sentence (`test_case_pass_row_keeps_the_supplied_bite`). **Rules** (`test_tension_lines_rules`) also pin the stage-B tension-line weights: regular 5-20 mm strong, 25 mm weak, 80 mm a weak contradiction, irregular weak; exit gauge 12 um moderate, 25 um weak, 45 and 80 um neutral, 210 um a contradiction. **Not pinned by a test:** the forward-slip and pass-heating values of the mattress bite and the friction at which the mattress model rejects |
| product survey (`band_survey.py`) / `tests/test_band_survey.py` | the survey computed once: every catalogue product appears, with its catalogue values (sources, read status) and assumptions, the as-rolled flow stress assumed for O temper (`test_every_catalogue_product_appears`); on the foil mill at equal flow stress a thinner product has a lower critical ridge height, trough onset and roller-wrinkle threshold, and the three bite-free rankings correlate with thinner gauge above 0.9 (`test_thinner_product_lower_ridge_and_trough_thresholds`); doubled products have no bite and keep their per-sheet thresholds (`test_doubled_products_have_no_bite`); credibility marks equal the engine's (`_bite_credibility`), the load range applied to battery collector foil only, no bite-dependent ranking contains a not-credible row, ranked plus excluded rows cover every product (`test_credibility_marks_consistent_with_the_engine`); one row recomputed is identical, and the committed result and report equal a fresh run (`test_determinism_and_committed_artifacts`); the report renders, escapes text and has no nan / inf (`test_report_renders_escapes_and_is_finite`); on the user's own mill (`UserMillSurveyTests`, three products): `--products` restricts and keeps catalogue numbers, unknown ids list the valid ones; a different mill (roll radius 0.11 m, housing 9e9 N/m, 2 m spans) changes the force per width, the strip-to-mill ratio and the trough onset while the catalogue provenance stays; overrides are applied and marked user-supplied, the replaced provenance dropped, and a pass too narrow for the bite model is a row with the reason; an invalid mill file and invalid override keys or values give clear errors; a starter case written with `--write-cases` loads and diagnoses |
| packaging / `tests/test_band_products.py` | the packaged default survey mills equal the machine sections of the two demo scenarios (skipped when `scenarios/` is absent); a copy of the package run with `python -I` outside the checkout surveys a foil and a sheet product and renders the report, and `band_products --list` runs, with no `scenarios` directory (the code before the fix raised `FileNotFoundError` there) |
| robustness / `tests/test_band_robustness.py` | the reviewer's duplicate positions on the lengthwise demo case (`[0.6, 0.6, 0.7]`, which raised `gaps_m[0] must be > 0`): returns, flag set, merged list `[0.6, 0.7]` used and recorded, nozzle spacing evidence on the 0.1 m gap; the merge rule; a planted `ValueError` in one lengthwise and one transverse hypothesis leaves the others intact and shows the escaped reason in the result and the report; a sweep of accepted degenerate observations on a small v1 and a small v2 case (duplicate, identical, single, unsorted, edge and out-of-strip positions; tiny spacing and spacing at the 10 m limit; band width larger than the strip; duplicate pitch observations, two pitches at one speed, a pitch larger than a coil circumference; a huge intermittent duration; duplicated and barrel-end blocked nozzles in the coolant screen and the width model; all observations null, every boolean true, every boolean false): `diagnose` returns and the report renders; the inputs rejected at validation are rejected with their message. Also the coil single-source, trough-spacing and perturbed-bite-model tests, moved here from `tests/test_band_v2_sections.py` |
| extended domain, product check, credibility / `tests/test_band_extended_domain.py` | **extended domain** (`CollectorFoilExtendedDomainTests`, 30 -> 17 um case pass): `bite_model: "hitchcock"` keeps its 20 um floor (`test_hitchcock_only_keeps_its_20_um_floor`); the mattress bite, its extended-domain flags and limitation (`test_extended_bite_flags_and_limitations`); tension lines lead, no model contradiction (`test_tension_lines_lead_and_no_model_contradiction`); report renders (`test_report_renders`). **Below the 8 um floor** (`BelowBiteFloorTests`, 12 -> 7 um): loads and diagnoses, floor and closed-gap flags, chatter and levers not assessable, shape chain not assessable, bite-free parts present (`test_loads_diagnoses_and_flags`, `test_report_renders`). **Product check** (`ProductCheckTests`): unknown ids, non-string and v1 use rejected with the list of ids (`test_validation`); `NOT_SUPPLIED` with the ids at foil gauge, absent at sheet gauge (`test_not_supplied_at_foil_gauge_absent_at_sheet_gauge`); a 36 -> 30 um pass reads `BELOW_PUBLISHED_RANGE` for the per-pass reduction, with the case and final-pass flags, and every score equals the run without a product (`test_findings_flags_and_no_score_change`). **Credibility gate** (`CredibilityGateTests`, the demo's final-pass material on the foil mill): a 25 -> 12 um case pass gets no model-based support or contradiction from the bite-dependent items, the gated items keep their verdict without the gate, scores are the tally of the gated evidence and the leading rule is unchanged; a 30 -> 18 um case pass (force inside the range) keeps its model evidence. **Coil, trough spacing, perturbed bites** (now in `tests/test_band_robustness.py`): one coil for all pitches (`CoilSingleSourceTests`: the reviewer's pitches 1 m at 2 m/s and 1.4 m at 20 m/s on coils of 1 m and 1.4 m pitch no longer give two exact matches; the coil hypothesis contradicts weakly and does not lead; two pitches on one coil still support; a single pitch as before); trough spacing (`TroughSpacingEstablishedTests`: one gap weak and never contradicting, irregular gaps weak, regular or stated spacing strong, a stated spacing outside a factor 4 still contradicts); perturbed bites (`PerturbedBiteModelTests`: an `auto` case with a mattress operating bite has every lever row equal to a direct mattress derivation; a Hitchcock operating bite reports the friction x1.3 variant Hitchcock rejects as a rejected row). **Onset search** (`OnsetSearchDomainTests`): the reviewer's soft-strip case (1e9 Pa, 9 um bump) no longer reports the old 4.28 um in-mill onset: the reported onset is manifest with feedback and the scale just below is not; a stubbed feedback calculation that leaves its domain before buckling gives the domain-limit outcome with its height, one that buckles first gives the onset, one that stays latent gives not-reached; a sheet-gauge case gives exactly the onset of the old search. **Undefined bound levels** (`UndefinedBoundLevelTests`, the reviewer's 8 um pass, one striped roll, 9 um bump, shape inputs 1e12 Pa / 1 mm / 0.01 m): `shape_levels` keeps both compliant levels with the rigid bound not defined and its reason, a very soft strip (1e9 Pa) keeps the feedback level with the compliance-only level not defined, a normal bump reports the rigid bound exactly as the direct calculation; through `diagnose` the steady shape and the gauge-trend row are assessed, the trend text names the pass without a rigid bound, the report omits the rigid curve with a note and has no nan / inf. **Large forward slip** (`LargeForwardSlipTests`, the reviewer's 30 -> 12 um pass on a 0.14 m roll): the mattress slip is at least 0.5, `diagnose` returns, both slip flags are set, the signatures use slip 0, the schedule row keeps its slip; the forward-slip screen is not assessable with the actual slip, the skid evidence does not support. **Case-pass credibility** (`CaseBiteCredibilityTests`): a 25 -> 12 um case pass with `auto` gets `FORCE_OUTSIDE_REPORTED_RANGE` with ratio above 2, the top flag, the limitation, the gated items (`model not credible`, "NOT CREDIBLE BASIS", `NEUTRAL`) and only bite-free model items left with basis `model`, a failed time simulation instead of an exception, and a report (`test_not_credible_case_pass`); a 30 -> 18 um case pass is marked inside the range with no flag (`test_credible_case_pass_has_no_mark`) |
| `band_products.py` / `tests/test_band_products.py` | catalogue integrity (unique ids, sources with URLs and valid read status, every fact sourced and its status never upgraded, ordered ranges with units, products validate, JSON round trip, battery depth); published reductions of the battery, pouch, packaging, litho and heat-exchanger schedules; `check_pass` on 50 -> 30 um, the 30 -> 18 um final pass, a 70 % pass, mode checks, flow-stress, alloy and fallbacks, errors and JSON; nearest published passes; `docs/thin-gauge-products.md` matches the generator and is complete; CLI; alloy-group and anisotropy tables (`AlloyAndAnisotropyTests`, SPEC17): the nine `TM-` sources with the read tags of the gap study and never an upgraded read status, ten alloy-group rows, the Hill 1948 plane-strain factor 1.154701 / 1.014185 / 1.046734 / 1.169130 for (1, 1), (0.2, 0.2), (0.2, 1.1), (1.075, 1.075) and `ValueError` for r <= 0, both sections in the generated document |
| acceptance limits and corrections / `tests/test_reject_limits.py`, `tests/test_band_products.py` (`CorrectionTests`) | the 152 matrix lines of the two product-requirements reports read from the reports and compared cell by cell with the catalogue (171 product rows, 176 records); the count per product; every record's class, ranges and kind valid, its read status never stronger than the printed tags or its sources; the class and "arises in" rules; spot values against the report text (T/ZZB 1203 ±2 % and ±1.0 g/m², GB/T 40319 ±0.005 / ±0.003 mm, GB/T 32183 ≤6 I-units, JIS Z 3263 ±1 point at 5-6 %, IS 16011 25 per m² at 20 um, a computed kg/cm² conversion, EN 14121 35.4 MS/m); the doubled-pass and mill-type facts; the two new pinhole tables (open band end at 15 um) with the recipe rule's product mapping unchanged; the 15 corrections (new statement and source; the memory-only entry gone; kept survey values); the generator `--check` |
| `band_sensors.py` / `tests/test_band_sensors.py` | zone edges and coverage (body and edge zones, centre default, end zones 54 % covered); a 20 mm top-hat of 25 reads 9.6154 as the mean of a 52 mm zone; a 20 mm band of 3.1 I-units reads 1.19; a uniform profile reads zero; the roll mean of a mean-free, fully covered profile is zero; spreading conserves the sum and s = 0 is the identity; the dilution closed forms against the numbers of SPEC17 and a sampled Gaussian; on the committed battery-foil profile the zone readings 6.5973 / 20.4506 / 24.4912 / 20.4517 / 6.5979, the tight edges, the half-peak width 0.160 m, spreading 23.4812, the event 19.3326, the ripple 0.5296 and 23 zones 23.5348; one nozzle per zone (zone j holds nozzle j + 2 at its centre) from `band_width.spray_layout` and the boundary rule; every validation message, v1 and a non-null thickness gauge rejected; a small case with and without a shapemeter differs only in `measurement`, `inputs` and the new flags, hypotheses identical, the report escapes the provenance; no width model is not assessable with the dilution table |
| `band_width.roll_profile_section` / `tests/test_band_roll_profile.py` | the hand profile of SPEC17: local deviation +2.5827e-7 m at 0.4975 m (half-peak 22.7 mm) and -1.8181e-7 m at 0.9525 m, bands +3.1289 (latent / manifest after release) and -2.0433 (latent / flat), compliance only 360.27, rigid 860.90; a 23-zone shapemeter reads 1.1780 (0.3765) and -1.0989 (0.5378), "would probably not show"; strip foundation modulus 958605/20e-6, roll term 6.212e10 Pa at 45.4 mm (the brief's 6.493e10 is the same formula at 40 mm); no de-trending keeps the crown, two rolls double the rigid bound, the combination with the thermal stripe, not assessable without shape parameters, validation; a small case with and without a profile differs only in `width.roll_profile`, `inputs` and its flags, hypotheses identical |
| `band_width.candidate_tension_line_pitch` / `tests/test_band_foil.py` (`CandidateTensionLinePitchTests`) | coefficient 3.4746; the pitches 6.7285 / 7.3707 / 12.766 / 14.7414 mm at 30 um, 5.2119 / 5.7093 / 11.4187 at 18 um, 4.2555 at 12 um; the critical stress 10.2751 MPa = minus the roller-wrinkle value; the three statuses; the battery-foil block; every evidence item and the score of `foil_tension_lines` equal the committed ones |
| `strip_shape.transfer_force_profile` / `tests/test_strip_shape.py` (`TransferForceProfileTests`) | a single sinusoid of force `-n*dR/(2*C(lam))` gives the roll-bump transfer of `dR` to 1e-9, with and without feedback; zero force gives zero; the mean component keeps Q; positive force gives a thicker strip; the feedback-dominated limit `-dp0'/(N_x'*E)` at two gauges; validation; the radius transfer unchanged |
| `band_width.friction_stripes_section` / `tests/test_band_friction_stripes.py` | the battery-foil per-pass table (force, load exponent, I-units per 1 % with feedback and compliance only, pinned within 1 % of the planner's prototype); exponent and compliance-only magnitude rise along the plant's route S1-F2, the with-feedback values lie within a factor 2; the trend text and its fixed last sentence; the reporting-threshold fraction 0.00635 and the feedback limit -3.49; supplied stripes of -10 % / +10 % (-78.7 nm, +32.9 / -32.7 I-units, loose manifest after release / tight flat); the flagged placeholder conversion (+3.2e-4 per K); ALT2 marked not credible and left out of the trend; validation messages; not assessable without a bite; a small case with and without a screen differs only in `width.friction_stripes`, `inputs` and the flag, hypotheses identical; the report renders |
| `strip_shape.thermal_flatness_term`, `band_width.strip_temperature_section` / `tests/test_band_strip_temperature.py` | a 1 K step over half the strip gives 2.36 I-units (1e-9), a custom coefficient scales linearly, the default sets the flag; a uniform temperature gives zero and equal profiles; on the committed battery-foil profile with the demo scan: 2.36 I-units/K, mean 353.416125 K, deviation 2.332175 K, thermal +5.5039 / -0.6281 (alone one band 0.560-0.685 m, peak 5.5039 at 0.6025 m), mechanical bands and states equal to the width section's, as measured hot 30.4694 at 0.6175 m (0.495-0.745 m) and tight -5.8106 / -5.8524, held-flat bound -5.5039, no state change, shapemeter zone 9 29.8136 hot against 24.4912; the committed section equals a fresh one; without a mechanical profile the thermal term alone with its flag; a hand case where the term lifts a 1.5 I-unit band above the threshold is a reported state change; a scan not covering the strip holds its end values and reports 0.6 m; every validation message; a small case with and without a scan differs only in `width.strip_temperature`, `measurement`, `inputs` and flags, hypotheses identical; the report renders |
| `band_sensors.py` (gauge) / `tests/test_band_sensors_gauge.py` | the three worked gains of SPEC17 to 1e-6 (190.2950 Hz: 0.976894, 0.164980, 0.161168; 189.6168 Hz: 0.160936; 314.3253 Hz: 0.076109); limits (L -> 0 and tau = 0 give 1, L = p gives 0); aliasing; the shortest resolvable pitch is a root of G = 0.5 with every longer pitch kept; amplitude before the gauge; validation messages and the barrel check; bands under a gauge at 0.75 m on the battery-foil profile ([0.49, 0.75] m) and none at 0.77 m (flag); on a v2 copy of the thin-gauge chatter demo with "gauge variation not detected" the three flags are set, the note names the hypotheses, and every hypothesis, evidence item and score equals the run without the gauge; the report table renders and escapes |
| `band_thermal.py` / `tests/test_band_thermal_check.py` | the thermal check against the literature (SPEC14); SPEC17 (`SprayBasisAndFireLimitTests`): the spray finding keeps `WITHIN_PUBLISHED_RANGE` and carries the basis keys and the flag; a 60 degree arc gives 20450 W/m2K `ABOVE_PUBLISHED_RANGE`, an arc outside (0, 2*pi] is rejected; fire limits not supplied without inputs (context sources present), a 80 C flash point gives a 35.0 K margin on the 45 C oil inlet, a pass at 95 C reads `AT_OR_ABOVE_LIMIT` with its flag, a 40 C site cap flags the oil, limits outside 250-700 K are rejected |
| local state across the width / `tests/test_band_local.py` | formulas 2-7 against their closed forms to 1e-9 on a hand profile (0, 1, 2.358 K), with the exponential law and a two-point viscosity table that reproduces it; the planner's numbers of section 7.11 (2 %, coupling 5 %) and the implementation's own pinned to 1e-4; the friction change equals the closure slope times the film-ratio change within 1 % for 0.1 K (placeholder and load-sharing closures); a zero profile gives zeros and no conditional flag; supply: the three numbers, a level of 1e-4 starved, a blocked nozzle gives zero film and its flag; supplied against computed coupling, and the coupling independent of the roll entry temperature (linearity); flow-stress coefficient from the key, from `hardening.rate_temperature` or absent with the reason; validation messages; a healthy header gives zero; one coarse diagnosis: section present, with the key absent every other result key equal and the hypotheses identical; with a layout the healthy bite entry temperature of the surface cycle is used (equal to the actual one for a healthy header) |
| step test emulation / `tests/test_band_flatness_loop.py` (`FitTests`, `StepTestSectionTests`), `tests/test_band_step_test_demos.py` | the fit recovers K 10, tau 20 s, theta 2 s from exact samples, a two-time-scale response fits a constant between them that grows with the window, a ramp to a plateau fits inside the grid, a slow response sets the limit flag, noise, a too-short record is refused (`RECORD_TOO_SHORT_FOR_WINDOW`); the section on the short roll (window growth, series absent without local coupling, hot faster than roll growth alone, validation); the planner's table on both demos reproduced (pinned to 1e-3) |
| flatness loop in the engine / `tests/test_band_flatness_loop.py`, `tests/test_band_flatness_demos.py`, `tests/test_band_flatness_demos_lengthwise.py` | short roll (0.6 m, 8 nozzles, 4 control zones, 600 s): the reading operator equals the direct route to 1e-9, the influence diagonal is negative, a healthy header makes no valve change, a weak nozzle with 5 % valves trims with the error more than halved and with on / off valves does not settle, predicted events account for every valve change, zone outcome words, a supplied actuator removes a parabolic target, validation messages, NOT_ASSESSABLE without shape inputs; a coarse diagnosis with and without the key (everything else identical, events identical, report); both demos at full numerics with the pinned outcomes of the table in 7.12, and the planner's prototype variant reproducing 65 / 1382 s / 2.46-2.56 / 59.07 |
| ironing roll, air, coil temperature / `tests/test_wound_roll.py` (`CoilTemperature`), `tests/test_band_coil_temperature.py`; allocation sensitivity / `tests/test_band_coil_winding.py` | series and parallel conductivities (7.63 and 0.415 W/mK); slab alone and cylinder alone against their lumped limit at small Biot number (2 %); the product against an independent 2-D solve (1 %); monotone cooling; nip tension and its cap; the demo coil's entrained film; a per-layer air gap softens the stack; in the engine the two air bounds (the entrained case softer), the coil temperature with and without package 1, limit rows with their sources, absent keys and `thermal_check` unchanged, report, validation; the softest stack's 1 um lane not decided, the verdict rules |
| lateral stress in spans (SPEC19 package 12) / `tests/test_strip_shape.py` (`SpanLateralStressTests`), `tests/test_band_foil.py` (`SpanAlignmentEvidenceTests`), `tests/test_benchmarks.py` | the beam solution meets its four conditions and `V = 2*E*I*theta/a^2`; every worked number of section 7.2 to its quoted digit and 1e-4 against the closed forms; `theta_cr` inserted forward returns the threshold (1e-9); taper equals a misalignment `m*a`; small-shear limit `-tau^2/sigma_x`; roller deflection beam quantities; flags, foil factor, limitations, rejections. In the engine: 1 mm/m on the exit span gives `TROUGHS_EXPECTED` and the item `SUPPORTS` weak (one point), 0.1 mm/m `NEUTRAL`, a supplied plant stress gives the branches of before with the computed value compared beside it, without the key every result identical; report columns and lines; validation messages in mm per metre; `SS-V14` reference only (factors 15 and 7-10), `SS-V15` not encoded |
| foil gauge control (SPEC19 package 13) / `tests/test_foil_gauge.py` | the sensitivity table of section 9.5 (1e-4) from the committed battery-foil bite; an infinite mill modulus gives `dh/dS -> 1` and every `g_X -> 0`; a kiss stiffness lowers every `g_X`; signs; the rate term; the loop numbers (1e-3), `|S|` 1.123 at the entry coil frequency, the tension-ripple input (0.0172 %); `S -> j*w/w_c` at low frequency; the pure delay-integrator margins against their closed forms; the Smith identity at zero delay; the gauge transfer equals `band_sensors`; a time run equals the frequency response for a sinusoid (2 %; `tests/test_model_cross_checks.py`: eight loops with and without the Smith predictor and the spot, two gauge lags, three frequencies, amplitude and phase within 2 %, measured worst 1.15 %, first order in the step; at the stability limit the time run decays 5 % below and grows 5 % above the critical gain, oscillating at the phase crossover within 3 %; `span_tension_response` against an RK4 integration of the span equations, 0.2 %; spots at and just below twice the gauge distance within 1 %); `tests/test_foil_gauge_margins.py`: the refined margins decide `stable` (the reviewer's loop at `w_c` 1.524 is stable and `MARGINALLY_STABLE`, 1.53 is unstable), the thresholds, a comfortable loop pinned, the refined peak, the dead time in whole steps, a marginal loop in the engine flagged, run and named in the report and app card, a spot past the roll gap refused naming both lengths; the step response (0.54 s, 4 %, 4.00 MPa), the trim clip, speed relief; unstable settings reported and not run. Reels (`ReelTests`, `ReelEngineTests`): the reel worked numbers (1e-3); an undamped resonance at `w_n` without bite response and regulator; the held reel and `J -> inf` against `(E/L)*v_d/sqrt(w^2 + lam^2)`; the regulator gain `w/sqrt(w^2 + w_b^2)`; the sweep monotonic in frequency and pitch, a lightly damped case flagged; the chain (product of `g_hin` with `|S| = 1`, pitch stretching, a pass without a bite ends the chain, a stand resonance met); in the engine both blocks, the chained passes, hypotheses, chatter, schedule sweep and bite derivations unchanged, the report tables. Engine: section present with the bite model and closure named, absent key identical, hypotheses and bite derivations unchanged, unstable settings, report block only with the section, v1 results not supplied with byte-identical HTML, validation; `tests/test_benchmarks.py`: `BT-G13-SPEED-EFFECT` reference only |
| winding by lanes / `tests/test_band_coil_winding.py`, `tests/test_band_coil_winding_section.py` (the engine section) | allocation: uniform lanes get the mean (1e-9), force balance (1e-9), a longer lane less, slack, yield cap and plastic strain; a uniform profile reproduces the single-lane model; the planner's table with the layer-top allocation; the specification's mid-layer values pinned; orderings (factor below 1, tension stops rising for soft stacks, softer stack smaller factor); the engine section beside the linear criterion; absent key changes nothing; report; validation; flag sentences |
| winding model / `tests/test_wound_roll.py` | the closed form (radial stress within 0.5 % at 100 layers and 0.12 % at 400 at four radii; first-layer hoop within 2 and 0.5 MPa); first-order convergence (error ratio 200 -> 400 layers 1.7-2.3); outer and core conditions of the increment (1e-9); a soft core lowers the core pressure; a softer stack lowers the inner pressure and the lowest hoop stress (5.779 MPa, -2.98 MPa at `E_t/100`); the Pfeiffer modulus rises with pressure; air layer (no gap equals no air, a gap softens, it closes under pressure); taper; the film constant 0.6430 and the two films (1e-3); the stack law required with the press-test message; rejections; JSON safety |
| spray header options / `tests/test_spray_header_options.py` | the defaults give the same floats as the old weight formula for both v2 demos' headers (equality); the parabola integrates to the top hat's total and a healthy parabolic header averages to 1 away from the ends; one blocked nozzle at 1.43 pitches: deficit peak 1.05 and half-width 1.0 pitch against 0.70 and 1.43 for the top hat, 0.47 against 0.31 at 3.21 pitches (2 %); `s^n` 0.49-0.62 for s = 0.45; validation (offset 70 degrees, profile, width, exponent); one width property for the layout, the coverage check and the thermal model; the realistic-header artifact equals a regeneration and its blocked nozzle is deeper and narrower than the battery-foil demo's |
| width coupling / `tests/test_strip_shape.py` (`WidthCouplingKernelTests`), `tests/test_band_width_coupling.py` | the three closures' `chi` in closed form and from the stress function (the closure condition zero to 1e-9 of the stress scale); both demo rows to 1e-3; the limits (`f_se = 0`, `chi = 1`; `f_sx -> -inf`); `xi` scaling; a negative denominator reported, not clipped; the development fraction (0 at the bite, 0.95 at `kappa*x = 3.94`, monotonic); a supplied stiffness equal to `N_x'*E*xi/h` reproduces the pointwise transfer to 1e-12; in the engine the demo sections (stiffnesses 0.1 %, kernel-level peak ratios 1.41 and 9.2 within 15 % of the planner's), the plain words and the level the tally uses, and with the kernel stubbed every other key equal |
| strip coupling (SPEC23 package 6) / `tests/test_band_strip_coupling.py`, `tests/test_strip_shape.py` (`LateralFlowFilterTests`) | validation messages; a uniform entry deviation and no entry flatness give exactly the flat-entry state (every change exactly zero, `NO_ENTRY_CROWN`); entry flatness alone gives `NO_ENTRY_CROWN`; the effective heredity coefficient rises toward 1 with the feedback (none, kernel, pointwise), pinned, the feedback levels within 2 % of the planner and the planner's measure without feedback reproduced; nearly linear in the entry crown, and the existing heredity law with the stack's coefficient gives the stack's crown (frames); entry flatness alone on a rigid-beam stack with `K = 0` gives the force change `N_x'*E*e_in` at the gauge reached; the solver bit for bit without the inputs; the entry-tension `K` of the demo (2.4194e13, 1e-4) and its level only with the option; every status of the entry block with its sentence; the filter against the four research values (1e-3); the transfer and the flatness chain bit for bit without the option and the zero-strength filter equal to no filter; one cosine through the filtered chain equals `xi*F*2*T_F/h` (1e-9); the no-feedback ratio equals `F`; the planner's band ratios reproduced with the stiffness scaled by `F` and the pointwise ratio at 50 mm within 0.005 of 0.994; the kernel called with `xi*F` pinned, falling faster than `F`, the bound of its range verified on both sides; the kernel row with a zero-strength filter equal to the kernel level without it; refusals; the span check on the demo spans and on a short span (flag); the demo artifacts and the report forms for every status |
| wavelength search / `tests/test_strip_buckling.py`, `tests/test_band_buckling_fe.py` | the four closed forms (simply supported 1e-6, with tension 1e-6, clamped and simply supported / free 0.2 %), 8 -> 16 element convergence, tension shifts a uniform plate by exactly the tension, mesh independence of a Gaussian case (120 against 240 elements, 0.5 %), `multiplier_at` equals the scan, no compression gives no buckling, search-limit flags, a mirrored profile gives the mirrored mode, non-uniform nodes, rejections, JSON safety; in the engine: the demo profiles (battery-foil flat at 0.435, lengthwise waves at 1.113 with a 107 mm half-wave), after release a whole-sheet mode compared with the global indicator, per-band disagreement wording, run-time budget, and with the option every other key and every score unchanged; package 7: top-hat self-check (wave formula and saturated stress `-sigma_cr` to 1e-6), amplitude zero below and growing as the square root above the critical state, mean saturated stress equals the tension, lift scale above the weightless multiplier, the lift condition `Pi_t = 0`, `dPi_t/da = 0` (1e-6), heavier or thicker sheet raises the limit, table height below the weightless height, the planner's two demo rows (2 %), the saturated profile as an additional shapemeter reading only; `tests/test_benchmarks.py`: the three rows pinned and their verdicts |
| flatness loop parts / `tests/test_roll_thermal.py` (`ControlledRunTests`), `tests/test_flatness_control.py` | `ControlledRun` equals `simulate` over a two-segment valve event to 1e-12 (field, radius, surface; ledger 1e-9; same steps and start-ups); constant levels from a steady start stay steady (radius 1e-11 m, surface within the steady solver's 1e-6 K, equal to `simulate`); one start-up per level change, cache cap; weighted-orthonormal low-order basis, a parabola removed at order 2 and not at order 1; the two-zone hand case (gain, corrections, demands to 1e-6, dead band, dwell); hysteresis; a fast square-wave demand cannot switch a valve faster than its dwell; clipping; a supplied actuator removes its own vector; a synthetic first-order plant settles with 5 % valves and switches at the dwell bound with two-level valves; delay FIFO, display filter, history thinning, JSON safety |
| grinding rules / `tests/test_band_grinding.py` | feed-mark ceiling (45 and 53 mm support weakly, 70 mm neutral, an irregular spacing stays neutral; the criterion string and its plain entry; the feed note's tags); grinder chatter: a 6 mm pitch on a 280 mm work roll without grinder data is neutral with the flag, the backup roll and implied counts of 10 or 300 keep the old rule, a count computed from wheel and roll speed (146.6, not rounded) supports and a non-fitting computed count contradicts (never neutral), vibration frequency in place of the wheel, validation messages naming the entry, the catalogue order, the app round trip in r/min; the cosine crown (0.660 um after order 2 within 10 % of 0.68, 0.006 um after order 4, no band with the default order); the 21-station grid flag and the observed band width as reference |
| local sources / `tests/test_band_local_sources.py` | a single sinusoid of friction gives `-1e5*xi*G(lam)*M_mu*dmu/h` to 1e-9 with the feedback and compliance only (compliance only larger); signs (more friction tight, softer metal loose, hotter fibre loose); zero changes give zero terms and the net equals the roll term; sums; a missing term named and "the net is incomplete"; the sign words; on a coarse case with a valve event: the section, event rows with the key and not-supplied rows without it, event histories and every other result identical, the report block only with the key and without `nan`; the battery-foil artifact against the planner's peaks (15 %, the flow-stress term 20 %) and pinned to 1e-6 |
| mill limits / `tests/test_mill_limits.py` | validation of every key (a zero maximum refused with its reason, a zero minimum accepted, unordered ranges, a non-increasing power curve, a curve point of zero power); `equipment_limits()` returns a validated `EquipmentLimits` with the six shared values; checks on hand tables (equality is within, a zero minimum forms no fraction, negative torque, a speed above the curve and below its first point, a pass without a roll gap, the large-slip rule, coil, spools, case-wide statuses); the mill-data demo against the planner's table (half a unit of its last digit) and its statuses; roll power equals the dissipation minus the net tension power to 1e-4 on every demo pass; every sentence for every status is plain; the v1 demos carry the not-supplied entry and render the same page; one coarse diagnose with and without the record differs only by the entry and its flags (hypotheses and bite derivations identical); a supplied roll gap is not read; an error stays in the section |
| recipe rules (SPEC23 package 10) / `tests/test_recipe_rules.py` | the two tables row by row against the research text (values, source ids, read tags); units converted once (1 per dm² = 100 per m²; Celsius to kelvin); every worked look-up of the brief; the lower band at the shared ends 10, 13 and 15 um and the tolerance either side; a gauge in a gap, a grade not captured, a single-limit standard; the product mapping and the final gauge (first row at a tie); the onset statuses at 179, 181, 205, 221 and 265 C for 8021, 8079, 1050 and an alloy with nothing in the research (3104), and at the range ends; the 1235-H18 vendor statement for H18 (at and above 220 C), for another temper and for none; the battery 90 C row from an entered temperature and hold time (a hold time of zero, a coil already below), and 90 C exactly read as within both in the rule and in the coil temperature section and the thermal check (one shared helper) and from the computed cooling curve (time equal to `wound_roll.time_to_fall_below` to 1e-12; a coil that warms, at ambient, in surroundings above 90 C); no coil temperature as its own status; every sentence for every status plain (no None, null or n/a); the report block; validation; the generated product guide; the mill-data demo; the v1 demos render the same; one coarse diagnose with and without the section differs only by the entry and its flags; an error stays in the section |
| roll stack in the engine (SPEC23 package 3) / `tests/test_band_roll_stack.py` | validation messages name the key; at function level on the mill-data demo pass with the default layout the planner's table within 3 % (onsets within 2 %, the bending within 3 kN per chock) and pinned against the committed artifact (1e-6); the quick layout within 3 % of the default for the kiss force and 1 kN per chock for the bending; time budgets (three times the planner's); every status of the kiss stiffness, the bending influence, the bending search and the three onsets reached on a hand case or a stub, each with its own sentence and none with n/a, None or null; the bracket check (a root outside the range gives a status, never a value); the change helper gives exactly zero on one state and a zero bending step zero influence; positive bending lowers the kiss force; kernel level `NOT_DEFINED` with supplied shape inputs while the pointwise level runs; no bite and no thermal state `NOT_ASSESSABLE` (an off-centre strip: the half model alone, as the loop's tangent check uses it, refuses it; the section takes it since package 7); an error is the section's own `FAILED`; the held quantity from `foil_gauge_control.gap_mode` and as entered; the default bending range and its flag; the crown rows beside an unchanged supplied heredity; flags in `band_plain.FLAGS` and the register; one coarse `diagnose` of the mill-data scenario (no schedule, quick layout) with and one without the input: section, foil block, crown rows and mill-limit rows per level present, everything else equal, hypotheses and leaders identical, the report shows both levels without `nan`; the battery-foil artifact carries `kiss_onset_basis` and a not-supplied `roll_kiss` |
| full-length roll stack (SPEC23 package 7) / `tests/test_roll_stack_full.py`, `tests/test_roll_stack_full_refinement.py`, `tests/test_band_roll_stack_full.py` | with symmetric inputs the full-length model reproduces the half model at both levels (gauge 1e-12 m, kiss force 1e-9, crown, edge drop, gauges by position, screw load and position; measured below 1e-16 m and 2.3e-13); mirror identity of a tilt of +-t and a strip offset of +-e; force and moment balance of both rolls to 1e-9 of the screw load with either bender reaction; a uniform camber does not turn the rolls; the three held quantities give one state; the planner's tilt and off-centre numbers within 2 % (measured to the printed digit); the sign conventions (a positive tilt opens the far end: far edge thicker, less kiss and load there; a positive offset moves the strip to the far side); refinement 20 against 10 mm (0.94 / 1.04 % in the kiss per side with a tilt; 2.0 / 1.3 % off centre, the default layout 0.07 / 0.09 %) and invariance of the cut; a strip edge off the barrel refused by name; one state below 3 s at the default layout; in the engine: validation by name, the half-model blocks unchanged by a tilt and `full_length` not supplied without one, the state, tilt influence and tilt search at both levels with a tilt, an entry wedge and an off-centre strip (levels `FULL_LENGTH_ONLY`), every status of the tilt search on a stub with its own plain sentence, the flags, the mill-limit tilt row (within, outside, undecided, no model, not entered), a failure of the block that keeps the level, the report form, the time budget |
| the state the pass runs in (SPEC23 package 7, review fix) / `tests/test_band_stack_operating_state.py` | a tilt of 100 um on the mill-data demo pass (quick numerics): the screw-load row reads the full-length state's total (1.235 / 1.255 MN against the half model's 1.207 / 1.228 MN, pinned to 1e-3) and is outside a maximum of 1.23 MN and within 1.26 MN at both levels, with the per-side loads beside; a full-length block that failed, a base or tilted state that did not converge and a level not defined each give a not-checked level with the reason and never the half model's load; an off-centre level is checked on its full-length state; the tilt row is not decided (not "no model") when the full-length block failed; the bending row, the kiss stiffness beside the gauge section, the closed-gap share sentence, the loop's bending actuator and the crown rows name the symmetric half model; `foil_regime.roll_kiss`, the top flags, the report and the guided app's roll-stack and mill-limit views take the full-length numbers; without a tilt, wedge or offset the mill-data artifact's rows, kiss block and closed-gap note are reproduced exactly |
| roll ends and strip edges (SPEC23 package 8) / `tests/test_roll_ends.py`, `tests/test_roll_thermal.py` (`RollEndsDefaultTests`) | the default is bit-identical: without ends, with zero ends, a zero-power heater and an end coefficient of 1e-300 every float of the steady state, the transient and the controlled run equals the adiabatic one, and on both demo headers the committed artifacts' healthy radius growth and surface temperature (Python 3.12 and later); the energy ledger with an end loss and a heater (transient to 1e-9 relative, steady to its stop rule); a large end coefficient holds the end face at the end temperature (below 1e-3 K at 1e8 W/m2K); an end that gains heat; a null end temperature is the coolant; a heater puts exactly its power into its zone, raises its zone and decays outside no slower than the fall-off formula (and at its length within 3 %); a heater stronger than the bite heat; refusals by name; `beta` against the planner's three values (1e-5) and both limits, the root verified; the planner's two-point fit on the solver (88.8 / 60.5 mm, within 2 % of R/beta); the result's fit within 1 % (500 W/m2K) and 4 % (3400, measured 3.4 %); 5 against 10 mm cells (0.04 / 0.12 %); the overhang statuses; the engine input by name and its plumbing; the edge indicator (section 7.16): the planner's numbers, refinement, invariance, the full-length against the half model, weighted means, every status and sentence, the flags; the report forms of both blocks for every status |
| multi-row spray header (SPEC23 package 9) / `tests/test_spray_rows.py` | one row of share 1 with the header's geometry equals the single-row header bit for bit (`weight_profile`, `flow_profile`, steady state, transient, controlled run; through the engine every float of the thermal, event and local-coupling sections); two identical rows of share 0.5 and a basic row split into two identical halves change nothing (1e-12); a closed selective zone under a basic row of share 0.2 / 0.25 / 0.3 leaves exactly that weight; the energy ledger with a row hotter than the roll (rows' heat plus the background equal the mantle loss to 1e-9, steady to its stop rule, transient 1e-9; the hot row heats the roll); the oil-supply bound by header type (the supply following the valves of the rows as entered with a basic row over the strip width, the held supply beside it; entered value first; no choice without a row that stays on, with a row that leaves the strip dry, or for an event on that row; a basic row that suffices makes the bounds coincide, ratio 1.95; one that does not makes them differ, ratio 0.29, here in sign; the step test and the loop name the bound they used); the coverage check not assessed with rows, no hypothesis moves; the supply following the valves keeps the basic row's share (exactly 0.25) and an unchanged state gives exactly zero; `(row, index)` references and refusals by name; the loop and the step test act only on zone-controlled rows, and a zone whose zone-controlled nozzles are blocked has no authority although a basic row still sprays; flags, register and the report form for every status |
| roll stack into the flatness loop and the gauge section (SPEC23 package 4) / `tests/test_band_stack_couplings.py` | validation messages (no roll stack, no bending range, the bending in use outside it, a supplied actuator named bending, not a boolean); the bender's influence equals package 3's pointwise vector (and the kernel vector beside it) to 1e-9 and a direct re-solved stack step to 1e-6; on a synthetic short-roll loop a parabolic error is removed by the bender with the right sign (an error of +K x influence needs -K kN per chock), the limits are taken about the bending in use and a bending beyond them is clipped and counted; a bender without authority gives the loop without it exactly (rel/abs 0); a stack without a pointwise influence runs the loop without it, sentences without n/a, None or null; the tangent check in the result below (an exact stand-in: `WITHIN_THRESHOLD`, no flag) and above
the threshold (a 1.5 times stand-in: miss 1/3, flag, indicative wording), and on the demo equal to
the direct re-solve; both report blocks rendered for every status without n/a, None, nan or a
raw status word; the mill-data demo loop with `low_order_removed: 1` pinned (settled at 456 s, 48 changes, 23.13 to 4.62 I-units, bending change -7.10 to -27.24 kN per chock) with both flags, and the tangent against the re-solved stack at the end bending (about 17 %); the frame of the kiss stiffness (`K_kiss*dh_mean = -dF_kiss` to 1e-9, centre-gauge value different); the planner's 3.437e10 / 3.503e10 N/m and `dh/ds_e` -5.49e-14 -> -3.96e-14 m/Pa within 3 %; the factor on every sensitivity against the stack's load share (1e-3); `ENTERED_ZERO`, `OPEN_GAP`, `NOT_FORMED`, `NOT_AVAILABLE`, `KISS_SET_CHANGED_WITHIN_STEP`; flags in `band_plain.FLAGS` and the register; one coarse `diagnose` with an entered kiss stiffness with and without the stack: the foil gauge section equal but for the beside block and its flags, and the corrected `foil_regime_note` of the levers and gauge-control sections (with the stack's shares per level, without them no percentage) |
| roll stack / `tests/test_roll_stack.py`, `tests/test_roll_stack_refinement.py` | the half-space patch kernel against brute-force integration (1e-6) and its two-dimensional limit; the demo magnitudes (flattening, WR-BUR approach and foundation modulus, beam length); the cantilever sum against the uniform-load closed form (order 2); refusals naming the key and the zero inputs that are handled; slices ending on the strip edge and both barrel ends; rigid beams and an open gap against the cosine transfer of `strip_shape` at three feedback levels and three slice widths, and an entry-profile cosine against the crown-heredity form; the mean gauge from the strip force in closed form; the three held quantities reproducing one state to 1e-9 and a bending step under each, with the soft- and stiff-housing limits; the same input twice gives exactly zero change; the linearisation floors do not change the answer; the bender reaction frames; one Newton step against the re-solve (second order, open gap); every status (negative gauge, outside the linear law, iteration limit, singular system, the set memory) JSON-safe; the profile helpers; the demo pins of the kiss (onset table, widths, kiss off); refinement 40 to 5 mm and invariance of the cut; the default layout against 5 mm on the demo pass; the damped restart on the P3-MAS83 geometry; the run time per state |
| absent optional inputs / `tests/test_band_absent_inputs.py` | the template diagnosed with the SPEC17 optional keys set to `null` and with them absent gives the identical `result_json` |
| set-up path (SPEC24 package 3) / `tests/test_band_setup_path.py` | on a coarse battery-foil case, every result leaf the full and the set-up path both compute is equal exactly (value and type; the same arithmetic in the same order), and the same for the lean path; the parts left out are exactly the listed ones, each `NOT_SUPPLIED` with the one reason; the set-up flags are the full path's less flags raised inside the parts left out, the limitations are the same; on the coarse half-space fixture every leaf is equal exactly and the bite derivations are the same (measured largest difference 0, so no tolerance); the lean roll stack keeps the kiss onset by bending equal and marks the two other searches; refused arguments; the run time of a set-up and a lean state within three times the development-machine time |
| set-up check (SPEC24 package 4) / `tests/test_setup_check.py` | on the coarse mill-data case with one sheet and two foil passes: the validation messages; the route rule on the mill-data schedule (S1 to F2, ALT1 and ALT2 left out) and an empty schedule; a sentence for every status, plain (no None, null, n/a, internal names or verdict words) and with the doubtful ending; the estimate statuses on hand values, a tie within, a zero limit without a fraction, the published temperature maximum; every row's status allowed by the register; the case-pass classes on the other passes and the critical ridge height; a doubled last pass (household foil), an open one (battery collector foil), can body and brazing sheet scope; a pass without a bite (doubtful, rows kept, reason kept); rows against a limit the tool computes say so and never head the table; a chatter row the engine marks unreliable is not assessable; a scan unstable at its lowest speed is outside, a stable one within, and the per-pass scan carries the status; a temperature row has its room in kelvin and no fraction; no sentence gives more than 100 % of a limit; for all 27 products every register class once with an allowed status, deterministic; an error in one row and in the section; the section equal on the full and the set-up path (exact); without the input every key outside the section, the inputs and the flags equal and the hypotheses identical; the report block for every status; the v1 report unchanged; the demo pair; every band, set-up and reject test module named in the local test helper |
| set-up check on every pass (SPEC24 package 5) / `tests/test_setup_check_passes.py` | on the coarse set-up demo with one sheet and two foil passes (F1 the pass under study): every other pass computed on its own (S3, F2), none "for the pass under study only"; a pool of two and one process give the same result exactly; the S3 rows from S3's own state equal the rows of a run with S3 as the pass under study (exact), and the state of the pass under study gives the main run's values (exact); every row's status allowed by the register, the sentences plain and never above 100 % of a limit; a failed pass is not assessable with its reason and the other pass stands; a roll-stack level that did not converge is never read; each pass's coil temperature is its own; a state that raises is failed; a pool that cannot start runs in the process with the same result; a list of passes and the input messages; the sub-case (the pass's own values, the case's roll stack and coil, the inputs of the pass under study not carried); the rows that read no state equal the table of `per_pass: "case_pass_only"`; the lateral-flow block on a flat profile (`NOT_DEFINED` with its reason, the width section not failed) and an error there fails that block only; the sub-states within three times the measured time |
| set-up check, targets and comparisons (SPEC24 package 6) / `tests/test_setup_check_targets.py` | the budget on hand elasticities: sum and root-sum-square, the carry of the pass before, the periodic part alone taking the loop and the piece, a missing elasticity named; the carry rule unchanged with one pass more after or with the first pass left out and its exit entered (exact), nothing stated gives exactly zero, a pass without elasticities stops the chain; the averaging factor (1 for a short piece, 2/pi at half a wavelength, 0 at one, a zero length refused); an absolute class at the pass gauge; "no effect" below the measured resolution; the gauge loop credited, saturating, without a period, without a tension lever, not entered; every gauge and width band of the catalogue's classes read; the validation messages; on a coarse two-pass run (F1, F2): the rows, the disturbance statuses with their sources, the chain carrying F1, the route with one pass more and with the first pass left out; entered, confirmed and catalogue targets, a picked class, by weight with and without the piece, flatness under each condition, a doubled last pass, a stated speed change, every status allowed by the register; on the committed demo: the F1 and F2 elasticities against the research's re-solved ones (1e-3), the planner's worked budget, the fifteen rows given their result, the headline |
| set-up check, Part B (SPEC24 package 7) / `tests/test_setup_check_sensitivity.py` | on the coarse set-up demo cut to the final pass F2 with three settings (entry tension, the exit gauge, coolant temperature): the research's three F2 cells reproduce within the method's 15 % (strip exit temperature against entry tension -3.69 K per 100 %, the pointwise kiss force against the product gauge -4.35 / -4.39, the roll force against friction +2.16 from four friction states; P4R 3.4: -3.69, -4.38 / -4.42, +2.16), pinned; a declared zero (coolant temperature against the force) gives exactly the base force in all four states and every declared zero of the run is confirmed; the accuracy of every class is measured by the tightened base state and a change at or below it prints the words, not a number; the state count is bounded (base, accuracy, four per setting, at most one check per setting and direction); a pooled state equals the same state in this process exactly; a failed state makes its setting's cells FAILED and leaves the others unchanged; the base state agrees with the table; the table rows are unchanged by Part B; on stated cells the window's linear estimate, the computed limits beside, the check outcomes, a row lost in the check state ending the window (planted check table: its own status, the row, its status and reason there), a setting without a link given no window and no state, a link below what the model resolves said so, no margin above 100 % of its limit as a fraction, the temperature search range (+-20 K, not below 0 °C), and every cell and window status worded per direction and per setting without a null or an engine token; on the run, the margins outside and the rows not assessable stated once per pass and never in a window sentence, and the rows against computed limits after the others in "what moves it", said so | exact (re-solved states, same arithmetic); 1e-3 relative for the pinned cells |
| steel speed benchmark (SPEC25 package 1) / `tests/test_benchmarks_boe20.py` | the four TR-BOE20 cases on the printed rows: verdicts with their reasons (all `RECORDED_DISCREPANCY`), software pins (1e-6), every row of the tables as a point (the not-steady row of test 11 listed and left out), the slow rows of the thin strip out of reach with their sentences, verified roots (residual within 1 % of the printed rounding; a fabricated slip above and below reach gives its status), 128 against 256 cells within ten times the measured differences (7.5e-7 in friction, 1.2e-5 relative in force), the law forms, torque compared, the wording rule (steel, pilot mill and the clause wherever TR-BOE20 is named), and the copied constants against the transcription file |
| a friction law you enter (SPEC25 package 1) / `tests/test_speed_law.py` | the validation messages of `tribology.speed_law` (each key, each form's required keys, a zero e-folding speed refused); the helper exact at the operating speed, falling for a positive excess or exponent, no value below the power law's range; the entered end on stated values (no state where the law gives none, the cell's status and words, the once-per-pass sentence); one coarse engine run with the law entered: three named ends of the exit speed with their own cells, windows and words, every moved friction the helper's, the report's windows table and the app's window cards with three named rows; without the law no added key |
| coil timeline (SPEC25 package 2) / `tests/test_coil_course.py`, `tests/test_along_coil.py` | without the engine: the validation messages of `setup_check.along_coil` (each key, a zero refused where it would divide, a ramp's rate and time together refused naming both, the passes in rolling order); the F2 worked numbers of the brief (30 -> 18 um at 10 m/s, entry coil 0.5 m on 0.15 m cores) for a ramp rate and a ramp time against the closed forms written out again; the identities (the phases add up to the coil and to the total time, entry length times entry gauge equals exit length times exit gauge per phase, the entry coil at the start of the slow-down is the trigger radius, which never lies below the heel); a short coil (the peak speed where the ramps meet), coils too short for the heel or for the phases; each missing value named with its key, the two named fallbacks with their basis; the mass chain over two passes and over a pass between; a doubled last pass; the phase names against the operating phases; every sentence plain (no None, null, n/a, engine token, verdict or forbidden word; three figures) and the report block for every status. Through the engine (one coarse set-up run of F1 and F2): the block in the result equals the block formed from the case, the table is the same with and without it, a fault in the block leaves the table and a fault in the table leaves the block; the committed demos with and without the block; the app's summaries and a stored set-up run read a result with the block | 1e-9 relative for the closed forms, 1e-12 for the sums; exact for the engine block |
| speed states and bearing oil film (SPEC25 packages 3 and 4) / `tests/test_coil_states.py` | one coarse set-up run of F1 and F2, each computed on its own: the run state of every end equals the pass's set-up state (force, slip, torque, motor power, heat, strip temperature, film; gauge change and screw move zero, the entry tension the run tension); each held-screw gauge carries the force at its own gauge, which satisfies that response's gauge equation within the accepted residual, and the report table never puts the held-gauge force in a held-screw cell; with friction held force, slip, torque and gauge the same at every speed; the placeholder end at 9 m/s on F1 reproduces the research's p07 row (friction 0.0370, force 1650 kN, gauge 13.4 % thicker with the gap open) and is pinned; the midpoints of the speed grid against the straight line between its states; a refused state reads refused with its reason and leaves the other end and the faster states; an entered law as one more end (below its speed range no state); the statuses without a state or an input; a fault in the speed states leaves the timeline; the wording (once per pass, the thread-speed state not the head gauge, no engine token, verdict or forbidden word); the report table. Without the engine: the bearing film's two forms, its validation (a zero refused, the factor 1 at the zeroing force), zero at the run state, the curve not extrapolated, the sign (the gauge with the film thinner as speed rises), the root-finders' statuses; with the engine and fixture coefficients the same sign on F2 | exact where the arithmetic is the same; 1e-12 relative for the heat over the speed with friction held (measured 2e-16); 5e-5 against p07's five printed figures (measured 2.6e-5); 5 % of the force and 0.002 of the gauge for the speed grid (measured 4.25 % and 0.0015) |
| reel torque and tension budget (SPEC25 package 5) / `tests/test_reel_budget.py` | without the engine: the worked numbers of SPEC25 section 0 item 6 (F2 rewind at 0.45 m: 256.1 kg m², 408.2 and 284.6 N m, 632 N, 70 %; at the bare core 1111 N, 122 %; unwind at 0.5 m: 219.3 on 684.0 N m, 439 N, 32 %); the one frame conversion (gear ratio 1 gives equal values; N for torque and speed, N^2 for inertia; the reel inertia equal to N^2 times `mill_dynamics.reel_inertia_kg_m2` and to the gauge loop's reel-shaft value; every torque, inertia and speed key names its shaft); the signs per phase and the regenerative cases; the drive validation and the two sources refused when they differ; a missing gear ratio, inertia, limit or loss torque read with its plain name and key; an error share of zero gives no error; the bare core gives a set tension below the lowest tension held; compensation "off"; the gauge error against the gauge budget's own elasticities by hand, its condition in every status cell, not compared on an earlier pass; the main drive at the grid speeds only, refused states not checked; the committed demo's reels formed again from its own timeline, speed states and gauge budget; the wording and the report tables | 1e-9 relative for the closed forms; the printed figures of the brief; 1e-12 for the gauge identity; the committed demo through `tests/json_close` |
| roll crown and bending along the coil (SPEC25 package 6) / `tests/test_coil_crown.py`, `tests/test_coil_crown_refinement.py` | on the along-coil fixture (F1 and F2, quick roll-stack slices, the 10 mm / 12-cell thermal grid, thread and tail at 5 m/s so that the placeholder law has a state at every speed of F2): the roll stack on the pass's steady growth at run heat gives the width section's kiss force and bending for a flat strip exactly, the steady growth and the run heat are the main result's exactly; a run of 66 min ends at the steady crown; the heat with friction held is proportional to speed to rounding and at a law end the heat of each ramp part is the state solved at its speed (a straight line between grid speeds would be off by up to 0.85 %); at a law end the bite is derived at each stack time (the package text's approximation measured 8.2 / -8.6 kN per chock off at F2's thread speed); the time step halved, the ramps in twice the parts and stack times at each sixteenth of the crown's range; cold against steady start; a kiss that ends as the roll warms reported between two stack times; an end refused at low speed not formed with its speeds named; without the thermal camber or with an entered bite heat not assessable; the row and summary rules against the bender range; the words, the report part (every chart mark from a computed value) and a fault that stays in the part; the committed demo's trajectory and the feedback stiffness of every sub-state | exact for the identity; ten times the measured difference otherwise (crown 16 / 12 nm, bending 100 / 75 N per chock, sampling 500 N, cold and steady 0.15 nm) |
| tail estimate (SPEC25 package 7) / `tests/test_coil_tail.py` | on the along-coil fixture (F1 and F2, both computed on their own, thread and tail at 0.3 m/s): SPEC25 section 0 item 7 on the fixture's own passes (with friction held at no entry tension, force +11.4 % and +13.6 %, gauge at the run screw position with the gap open +3.71 % and +5.32 %, at 10 % of the tension +3.38 % and +4.86 %; the fixture's values pinned); at the full entry tension the run state and the speed state at the same speed exactly; the force beside each held-screw gauge is the force at that gauge and satisfies its gauge equation; the gauge budget's linear estimate at 0.98 of the tension, and its difference falling by four when the step halves (the curvature); the trough threshold's share of its run value against the square root of the fraction and its run value against the width section's; the tolerance interval per end and gauge response with its condition, not compared on the earlier pass; a refused end at every tension and a refusal at one tension alone; the interval and trough rules without the engine; the words, the report part and a fault that stays in the part; the committed demo's tail and register row L-COIL-16 | exact for the identities; the prototype's printed figures (plus 0.1 to 0.2 points for the cells); 0.5 % relative for the linear estimate at 0.98 (measured 0.36 %); four floating-point spacings for the square root (measured one) |
| friction from a logged roll force (SPEC26 package 1) / `tests/test_route_friction.py`, `tests/test_route_friction_closure.py` | on the demo route S1..F2 (each pass its own sub-case): identity at 0.0237 and 0.0371 within 1.2e-5 relative on every pass whose model accepts them; the reach statuses (S3 at 1.10 times its force on the sheet model: above the reach, the flattening limit named; F2 at 0.15 times: below); the two flow-stress ends against section 8.5.1 within 0.5 percentage points; the 'auto' rule on F1 and a model switch on stated values; the validation messages of every new key and the two changed rules; inputs of committed results unchanged; an entered friction kept bit for bit; a row equal to the pass gets the same friction and stays the case pass; a failed back-out stops with the plain message; the pass-records fallback; the words for every status (three parts, no internal token); the estimated figure for all 27 products against the survey; the held table against the measurement (a08); one coarse set-up run with three passes on forces (about 10 s) |
| the set-up check with logged roll forces (SPEC26 package 2) / `tests/test_setup_check_forces.py`, `tests/test_setup_check_forces_range.py` | a coarse two-pass foil fixture (F1, F2) logging the screw loads of its own states at friction 0.0315: on both passes the interval the force allows brackets 0.0315, the lower end backed out of the force less the largest roll contact on the same model; the rows of that run equal a run with the backed-out frictions entered; the roll-contact condition in every text that names the friction of a touching pass and nowhere else, under each pass heading of the report and in the process table, worded apart from the flow-stress dependence; the other roll-contact statuses, rounding and a level that did not converge (not read) on stated values; a pass with an estimated flow stress; the committed forces demo: S1 to S3 within 1 % of 0.03 with the whole force on the strip, F1 and F2 intervals around 0.03, the rows marked as resting on the flow stress against the measured table, the report lines; the set-up and along-coil demos read "entered"; the guide's figures read from the artifact |
| the plant's recipe beside the tool's (SPEC27 package 5) / `tests/test_recipe_verify.py` | without the engine, from the committed along-coil demo and a propose block put together in the test: every validation message of `setup_check.recipe.plant` (strict keys, provenance, route, the cell list, pass, state, an unknown cell id naming the state's cells, a wrong unit naming both units, a cell of several parts naming its parts, a cell with no single value, a number or a text only for a cell with no unit, a repeated value); the case with and without the plant differs by the plant key only and the comparison changes neither the case nor the result; `compare` exactly 0 on equal values, a rounding-level difference never printed; pass matching in order and by the nearest exit gauge (one pass left over named); SPEC27 section 0 item 8 on F2 (bending 300 kN per chock and the rewind 1.9 kN inside the entered ranges; thread speed, ramp rate, run speed, screw move, trigger radius and heel wraps with no window, the screw move set beside each friction end with the refused end named; the wraps before tension shown with no model; 6.5 MN outside the 5.97 MN maximum; a cell of a pass with no state table shown with the reason); the run rows of the entered route (S1 and S2 reel forces outside the entered ranges, the F1 and F2 rewind below its minimum, the herringbone band marking on S1 and S3); in a propose block the expected values of your passes against the search's tiers and the full-check sentence; one plain sentence per status with no verdict word; a failure of the comparison alone `FAILED` with the record standing |

`tests/test_band_diagnosis.py` also checks that twenty hypotheses are evaluated for every
case. Run, for example, `python -m unittest tests.test_band_lengthwise -v` or
`python -m unittest tests.test_band_foil -v`.

## 14. Limitations and open discrepancies

The register [`docs/limitations.md`](limitations.md) collects these limitations, the
exceptions, the analyst choices, the recorded benchmark discrepancies and the flags in one
place, one row each, and is kept in step with the code by a test; this section stays as the
guide's own list.

- **No plant validation.** Synthetic, uncalibrated stand, spans, bite, thermal and shape
  parameters; every demo's observations were generated from the model.
- **Friction from a logged roll force: an inference from a screening model** (SPEC26 package 1,
  section 8.5.1; register L-FORCE-01 to L-FORCE-03). One force gives one unknown: the friction
  carries every error of the flow stress (a 5 % flow-stress error is a 6 to 12 % friction error
  on the demo route), of the model and of the force; only the roll force against the mill's
  maximum is held by the logged force, every other roll-gap result rests on the flow stress; a
  logged force is the screw load, too high for the strip where the rolls touch.
- **Mill limits: a rule check against the limits as entered** (SPEC23 package 1, section 3.13; register L-LIM-01 to L-LIM-05). No physics; the limits are not verified and an empty limit is not checked; one steady speed per pass (threading, acceleration and tail-out are not checked); torque and power come from the selected roll-gap model (at foil gauge the experimental model, whose slip overstates the friction power); the power curve is not extrapolated; the coil mass uses a density from memory; the bending range is checked only with the roll stack (`width_model.roll_stack`), the tilt range only with the full-length roll stack (a tilt, an entry wedge or an off-centre strip entered). The mill-data demo's record is synthetic, from sales listings.
- **Set-up check: model values against literature limits, not a verdict** (SPEC24 packages 4 to 6, section 3.14; register L-SET-02 to L-SET-08). Neither side is a plant measurement; the roll stack, shape, trough, coil-ridge and reel classes of the other passes come from each pass computed on its own with the case's roll stack, header and coil sizes (a pass rolled with another roll set, bending, header or coil is not described; open point O13); thickness is a gauge budget of stated disturbances at a held setting (two sizes from the literature, the rest yours; linear; not a prediction of the mill's gauge performance), flatness the low-order shape at the bending in use plus the steady heat stripes in the mill, and a limit as a wave height, a sag or after levelling is not compared (no conversion from I-units); classes without a model or set before or after rolling are listed, not assessed; the doubled pass is not checked; tandem and layered products are checked as entered.
- **Speed states along the coil: the roll gap as if steady at each speed** (SPEC25 package 3,
  section 3.14.1; register L-COIL-RUN-03). No inertia and no time; each friction end is one of
  the tool's assumptions and a mill can lie outside all of them; the state at thread speed is
  not the gauge of the strip head while threading. The bearing oil film enters only from your
  coefficients (L-COIL-RUN-04).
- **Roll crown along the coil: a time simulation of the roll temperature with quasi-static heat
  and roll stack** (SPEC25 package 6, section 3.14.1; register L-COIL-RUN-06). The heat of each
  part of the coil is that of a speed state solved as if steady at its speed, the roll stack at
  each stack time is solved as if steady on that time's crown with the run state's feedback
  stiffness, and the bending between stack times is not searched; no plant thermal crown against
  time is published to check it.
- **The tail: a sweep of the entry tension, not a time course** (SPEC25 package 7, section
  3.14.1; register L-COIL-16, L-COIL-RUN-07). Each tension is solved as if steady; how fast the
  tension falls is not modelled, and tail pinching and fold-over are not computed. Where the
  gauge leaves the tolerance is given between two tensions of the grid, at the tail only, at a
  held screw position, with no gauge control credited.
- **Steel speed benchmark: the form of a law on steel, not its size for foil** (SPEC25 package 1, section 10.2; register L-COIL-RUN-01, L-DYN-10). Four speed series measured on a steel pilot mill run on their printed tensions and gauges; one friction does not give both measured signals, the slow rows of the thin strip are out of the model's reach and the thick strip's force has the wrong trend (no rate term). What they show is the form of the friction-against-speed law backed out from measured slip, on steel, on a pilot mill: this shows the form of the law, not its size for aluminium foil.
- **A friction law you enter is your statement** (SPEC25 package 1, sections 3.14 and 8.1; register L-FRIC-01, L-SET-11). It is one more named end of the exit speed in the sensitivity run, not checked by the tool; a mill can lie outside every end.
- **The coil timeline is kinematics with a prescribed ramp shape** (SPEC25 package 2, section 3.14.1; register L-COIL-RUN-02, L-LIM-02). Times and lengths follow from the speeds, ramps (constant acceleration) and coil sizes entered; a foil mill's ramp is set inside its gauge loop, which the tool does not model; nothing of the strip, the rolls or the reels is solved along the timeline, and the head gauge at thread speed and tail pinching are not modelled.
- **Set-up check, Part B: linear about the set-up, one setting at a time** (SPEC24 package 7, section 3.14; register L-SET-09, L-SET-10). Every cell is a central difference of re-solved states of the pass at two step sizes; a window is the linear estimate of how far one setting can move with the others held before the first margin against an entered or published limit is used up, checked by one re-solved state there, not a search; two settings moved together are not described. "The model has no link here" is a missing path of the model, not of the mill. Speed, oil inlet temperature and roll roughness act with friction held (package 8 adds the effect of friction changing with speed).
- **Recipe rules: published limits, not models** (SPEC23 package 10, sections 3.1 and 3.12; register L-MAT-11, L-DATA-13, L-MAT-10). Softening: onset temperatures from heating tests and the battery-foil 90 C statement only, no kinetics (no time-temperature limit per alloy for a coil is published); a coil below an onset is not shown to be safe. Pinholes: the acceptance limit by gauge and grade of three product standards (one table a third-party transcription, one a draft translation read as excerpts), not a prediction; no stock, alloy cleanliness or filtration data is published. A gauge or grade outside the tables gets its own status.
- **Strip-edge tension indicator** (SPEC23 package 8, section 7.16; register L-SHAPE-27). A mean over the last 25 mm of the strip (an analyst choice: a value at the edge does not settle with the slice width); the tension is the pointwise form at both levels; no lateral metal flow, which is where the edge flows, so the values are upper values; the uniform-patch half-space has an edge singularity; an edge the linear model takes below zero tension is reported as slack, and one it takes to the flow stress of the pass as so tight it would yield, both outside the model, with no tension given; a tension limit is an input without a default (without it the edge is reported and not judged). On the mill-data demo the edge is slack at every level.
- **Multi-row spray header and the oil-supply bound** (SPEC23 package 9, sections 7.1 and 7.11; register L-HEAT-16, L-FRIC-10). Rows as entered, without a default layout; no interaction between rows or banks, no valve dynamics, pulse timing or minimum on and off time; the side and arc of a row are not resolved. A header of rows takes the steady supply of its rows (the rows that stay on keep supplying; no carry-over of the oil already on the roll, which is the held bound reported beside it); that rows stay on rests on vendor and patent descriptions [P3-LEC VP; P3-WEN EX; P3-EP237 EX], none for a named foil mill; a single-row header keeps both bounds until the plant says which header it has. The single-row coverage check of the screens is not assessed for a header of rows.
- **Roll stack, beside the shape chain** (SPEC23 packages 2, 3 and 7, section 7.16; register L-SHAPE-21 to L-SHAPE-26). The half model needs a symmetric mill and a centred strip; with a tilt, an entry wedge or an off-centre strip the full-length model runs (the zero of the tilt is the equal-load state, the housing stiffness is split equally between the sides, the tool does not know the drive side, the loop has no tilt actuator); top and bottom alike; strip law linear about the case bite; no lateral metal flow; half-space kernel without the barrel-end correction; the WR-BUR constant of one of two disagreeing sources; the bender reaction as entered; the gauge known at slice centres only; not compared with a mill. In the engine (opt-in): the case pass only, at both feedback levels and neither chosen; the cambers as entered plus the healthy-header thermal camber (the stripes stay with the shape chain); the held quantity is an input and changes every sensitivity; step sizes and search ranges are analyst choices; the kiss onset is defined on the open-gap model and reported as a camber, a bending and a width, never a gauge; nothing feeds back into the bite, the thermal model, the shape chain or the shortlist.
- **Strip coupling as far as Phase 3a goes** (SPEC23 package 6, sections 7.2, 7.14, 7.16; register L-SHAPE-15, L-SHAPE-19, L-SHAPE-25). The entry profile and entry flatness pass through the linear strip law of the stack (crown heredity comes out of the model, at both feedback levels, neither chosen); at the kernel level the entry flatness is in its pointwise form. The entry-tension term is a third level beside the two. The lateral-flow filter is the published relation for steel ("ad hoc" in its source), an option without a default strength, linear, and at the kernel level it can leave the kernel's range for short components. Finite spans are checked, not built (the boundary condition at a roller was not derived); a per-fibre non-linear bite is left to Phase 3b. None of this settles which feedback level holds, and the ten-fold spread of the local stripe transfer between the levels stays: it is reported, not closed.
- **Foil gauge control: an analyst loop on open-gap sensitivities** (SPEC19 package 13, C1,
  BT-G13). The sensitivities are those of the open-gap foil bite at constant force and constant
  tension; the model has no closed-gap load path, and the kiss stiffness is an input (with
  `width_model.roll_stack` the stack's kiss stiffness against the mean gauge and the
  sensitivities with it are shown beside, never used; SPEC23 package 4, register L-DYN-09). The
  speed effect follows the friction closure's speed slope (placeholder by default), which has not been
  checked against a mill: `dh/du` is not a mill's speed effect. The loop is the tool's own
  structure, not the plant's controller. Reels (package 14): linear span spring, the tool's
  own ideal regulator, no reel friction or ovality; pass chaining carries amplitudes only with
  the case pass's loop settings and assumes the whole coil passes on.
- **Lateral stress in spans: misalignment and taper only** (SPEC19 package 12, G11). The
  stress computed from `width_model.span_alignment` is a beam model of an isolated span; roller
  deflection is reported as beam quantities with no stress derived from it, and a tension drop
  over a driven roller, a bent coil or a baggy lane as a source, moment transfer, a slack edge
  and the traction limit are not modelled. Isolated-span theory over-predicts wrinkling of
  wide aluminium foil by about fifteen times [SS-S55 EX]; the factor is quoted, not applied.
  So a computed "expected" counts as weak support only and a computed "below" never
  contradicts.
- **Evidence rules are engineering judgement.** Weights, thresholds (pitch exponent bands,
  0.005 slip, quarter-pitch position tolerance, 2 I-unit reporting threshold, 0.1 um stripe
  threshold, 0.3-3 x duration window, 15 % edge/centre band, 35 m/s resonance envelope) are
  analyst choices; the score is an ordinal tally.
- **Linear chatter model**: no limit cycle, mark severity or strip break; a forced response
  at an unstable operating point is formal only; lumped spans are unreliable near `c/(2L)`.
- **Bite-damping closure** is a heuristic; beta = 0 results are always shown.
- **The spray calibration fits one number of this model** (section 7.1): a circumferential-mean
  coefficient for the whole header, with the background coefficient, heat share, bite heat,
  coolant temperature and roll properties taken from the case (their errors go into the fit);
  end effects not modelled; the after-stop phase uses the background coefficient only; the
  grid changes the value by a few per cent; command line only, never applied.
- **The roll surface cycle is one-way** (section 7.10): it never changes the bulk field, the
  stripes or the shape; one-dimensional per axial station (no axial conduction in the layer);
  uniform flux in the bite; no backup contact unless entered; wipers and oil carry-over not
  modelled; the layout angles are entered, not measured by the tool; its time scales are a
  comparison with the plant's 20 s, not an explanation (A6 not built).
- **The computed heat partition is a reduced interface model** (section 8.2): lumped strip,
  uniform heat over the contact, roll curvature neglected, no asperity conduction (no formula
  in the reports), film from the smooth inlet formula, roll entry temperature assumed, not
  coupled back into flow stress or film, not calibrated and not width-resolved; the entered
  share drives every result unless the option is set.
- **Flow stress against rate and temperature is a form without data** (section 8.3): the rate
  sensitivity was measured five decades below rolling rates, the net of rate and temperature
  at rolling conditions is not known, the strain rate uses the undeformed arc, the bite
  temperature is a mid-bite estimate, no law is selected by alloy group, no recovery term,
  and the rate share of the bite damping is reported only.
- **Friction from pass records is reported, never applied** (section 8.5): it is identified
  with a constant friction through the bite (a friction distribution is the published remedy
  for foil slip and is not built), it absorbs the bite model's own error (12 % from load and
  30 % from slip on the published case), the flow stress is taken as entered, the entered
  numbers are not verified (`calibrated` false), and with a no-slip zone the slip carries
  little friction information.
- **Placeholder friction closure**: absolute friction values are placeholders; only the
  slope with speed is used.
- **Alloy and temper selection is a literature synthesis.** The grade table by gauge band
  and its proposals come from published standards, producer pages, patents and broker reports
  with the stated evidence ratings (strong to vendor-level); no source gives a hard
  gauge-to-alloy rule; several standard tables (GB/T 33143-2022 Table 9, GB/T 22648-2023) were
  read from mirrors or producer pages reproducing them; finished tensile strength is used as an
  indicator of the rolling flow stress and the proof strength is assumed from a ratio where not
  published. The plant must confirm or correct the proposal.
- **Supplied heat partition and spray coefficients.** Both are inputs. The only measured
  foil-mill partition puts 0.11-0.33 of the heat into the strip [PT-T16], read as an abstract
  only and a net balance (not necessarily the split inside the bite); no sheet-gauge value was
  found. For kerosene on a rotating work roll only a SIMULATED 2.5-4.3 kW/m2K was found
  [PT-T18, excerpt of a garbled mirror]; a plate test gives about 5-13 kW/m2K (computed,
  [PT-T19]). Stripe heights scale with the roll heat share and fall with the spray
  coefficient; `width.thermal_sensitivity` shows how far (section 3.12).
- **No roll-wear model and no temperature-to-surface-finish model.** What the research says
  about temperature, roll wear, roll coating, fines and dyne is carried as literature
  statements in the catalogue and in `thermal_check`, not computed. No property change after
  rolling (the battery-foil elongation decay above 90 C is a literature statement).
- **Thermal model against the plant-identified response**: a first-order flatness response
  of about 20 s was identified on a plant (Dohmae & Okamura 2012). In the model a short local
  event rises fast (the battery demo's valve event reaches half its peak in 9.25 s; the computed
  axial decay time of a 52 mm stripe is about 23 s), while a steady stripe needs minutes to
  build (116 s to 50 %, 551 s to 90 % in the battery demo; radial time constant 4-7 min
  computed for a 260 mm roll [PT-T25]) and the lengthwise demo's events fade over about a
  minute (half-decay 57 s and 84 s). The 20 s is of the order of the local time scale, not of
  the steady build-up; plant time constants were not found (only an abstract, [PT-T26]).
  Partly open; the emulated step test (7.1, `width.zone_step_test`) puts the plant's 20 s
  inside the model's range only with the strip-temperature term on and a test of 20-40 s, with
  an assumed coupling and filter: a consistent reading, not evidence.
  The strip-temperature term in measured flatness (section 7.7) is one of two
  candidate causes the literature adds (X5); it is not tested here.
- **The roll thermal model** is circumferentially averaged, with top-hat footprints by default
  (the nozzle-pattern ripple is of unknown size; a parabolic profile is a stand-in), one row of
  identical nozzles per roll unless spray rows are entered (SPEC23 package 9: rows as entered, each adding its cooling with its share; no interaction between rows, no valve dynamics, pulse timing or minimum on and off time; register L-HEAT-16), adiabatic barrel ends unless an end loss is entered (SPEC23 package 8: the end face through a half-cell conductance; no neck or chock path; heaters as the power entered at the roll, no inductor model; register L-HEAT-01, L-HEAT-17), constant properties, per-station
  expansion with a source-dependent factor (1 or 1 + nu), and no coupling of roll temperature
  back into the bite heat.
- **The tension feedback is not checked for its size** (section 7.14): published mill models
  use the pointwise exit-tension feedback that every thin-gauge band height, state and the trend
  "hidden more in the mill" rest on, in this form [P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19, on
  entry and exit; P3-MAS83 FT flow chart], but none of them validates its size for a narrow band
  at foil gauge, and P3-ZHA23 [EX] names the assumption that the stress at the bite exit equals
  the far-field stress, which the kernel removes; an independent width-coupling kernel gives 0.69
  of it at sheet gauge and 0.10 at foil gauge in the demos (with an assumed lateral closure), so
  at foil gauge a band may be several times larger than the with-feedback level shows. The tally
  uses the with-feedback level.
- **The flatness chain is elastic and local**: half-space roll compliance, linear exit-tension
  feedback with an approximate band-wise saturation step (one scale factor, no iteration), no
  roll bending, no entry-tension redistribution, no post-buckling relief, a single assumed
  buckle mode (Rayleigh quotient, k = 4 [M]), stresses above yield indicative only.
- **Buckling with a wavelength search (opt-in, section 7.13) does not reproduce the measured
  short wavelengths**: its half-wave is about 0.8 of the mode width against the measured 0.36 to
  0.40 of the buckle width (`SS-V2-WIDE-STRIP`, `SS-V3-WIDE-STRIP`, recorded discrepancies); as a
  local plate it gives 5.34 / 8.65 I-units against the published 5.3 / 8.92 with half-waves 2.5 /
  1.7 times the measured one. One linear mode on the modelled (not measured) far-field profile,
  no amplitude; reported beside the present states, which the evidence keeps using.
- **Wave height and table (opt-in, section 7.13)**: a one-mode Ritz estimate with a fibre
  membrane model (an upper estimate, of the order of) and a gravity criterion on a rigid table
  (not an elastic foundation; density 2700 kg/m3 from memory); no amplitude or table
  measurement exists to compare with; changes no band state or score.
- **After-release whole-sheet mode** is an upper-bound indicator, not a band prediction; the
  local mode's width limit (2 x half-peak width) is an analyst choice.
- **Sharp-edged stripes** can lock the local released width onto an edge spike and report
  flat where a smooth stripe of the same height buckles.
- **After-release onsets** limited by the reporting threshold are upper bounds.
- **Gauge trend** carries one stripe shape through all passes; it does not re-solve the roll
  temperature for each pass.
- **Measured roll profile** (section 7.9): one roll, measured cold and off the mill; narrow
  marks smoothed by the grid and by 4a; no wear growth, no roll-stack modulation; never
  evidence.
- **Candidate tension-line pitch** (section 3.7): a candidate, not evidence; no onset condition,
  no air-film or winding model.
- **Friction-stripe screen** (section 7.8): linear, from `dF/dmu` of a constant-friction bite
  (at foil gauge the mattress bite, 0.42 of the reference load on the one benchmark) and an
  unconfirmed exit-tension feedback; the with-feedback level shows no gauge trend while the
  compliance-only level grows; no film model across the width, no starvation, no coupling to
  the roll temperature; no evidence item.
- **Strip temperature term** (section 7.7): the scan is supplied, not computed (no per-width
  heat balance, A3); the expansion coefficient defaults to a textbook value from memory;
  without a controller `after_cooling` equals the mechanical profile, and the held-flat case
  is only a bound; no coil cooling or creep.
- **Thickness gauge transfer** keeps about a fraction of a mark: a spot average and a
  first-order lag only; real gauges have other filters; the evidence is not changed when the
  gauge cannot resolve the observed pitch (flag only); no accelerometer model (section 11.6).
- **Shapemeter readings are zone means of a model**: the shapemeter operator applies no flatness
  controller (it does not predict what the plant's control would have done; the spray-zone loop
  of section 7.12 is a separate opt-in section), no shapemeter dynamics, filter, noise,
  calibration or temperature compensation; neighbour spreading is an interpretation of one
  vendor sentence and off by default (section 7.6).
- **Spray-coefficient basis not comparable**: the model's coefficient is a circumferential
  mean, the published 2.5-4.3 kW/m2K is an average over the roll-wall patch of one cooling zone
  [SN14 FT]; the `thermal_check` verdict compares two different bases (flag
  `SPRAY_COEFFICIENT_BASIS_NOT_COMPARABLE`; section 3.12). For arcs of 20-90 degrees the published
  value is a circumferential mean of 0.14-1.07 kW/m2K [computed]: the demos' coefficient would
  then be several times too high and the modelled stripes too low.
- **Fire limits are a rule check**: no oil-mist or vapour model; the limits are the user's and
  the modelled strip exit temperature is not a coil temperature (inflated at foil gauge by the
  mattress slip).
- **Isotropic plane-strain factor** `2/sqrt(3)` in every bite; published r-values of one foil
  would move it by -12 % to +1 % under Hill 1948 (section 8.3); no alloy-group hardening data
  enters any law.
- **No film-collapse test** for the heat-streak hypothesis: the gap study's test (film against
  additive length or contact temperature) needs the friction closure BT-G3 and BT-G11; since
  SPEC17 only a supplied exit-temperature limit can support that item. The herringbone rule
  keeps its weak support for a film ratio below 1 (worded "substantial asperity contact"),
  although a film ratio below 1 is normal mixed-regime operation [BT-S3 EX, BT-S9 EX] (open
  decision 1 of SPEC17: scoring left, wording changed).
- **Mattress bite model is experimental**: on the one published case with every input stated
  (BT-V1, Fleck et al. 1992 Fig. 9 [FT]) it returns 0.42 of the half-space reference load
  [run], a recorded discrepancy (10.2, `physicroll/benchmarks.py`); no elastic strip zones,
  Hertz-calibrated foundation modulus; foil-regime numbers are order of magnitude only.
- **Supplied bite with derived force sensitivities**: with `bite_response_override` the
  gauge-control speed-change shift and the incoming-variation hardness response take their
  force sensitivities from perturbed bites of the derived (slab or mattress) model while the
  strip modulus is the supplied one, so the two may be inconsistent (flag
  `FORCE_SENSITIVITY_DERIVED_NOT_FROM_SUPPLIED_BITE` on both sections and in the top-level flags).
- **Short-lived bands close together in width**: an event's metrics stop at the start of the
  next event in the same neighbourhood (7.4); what lies beyond is only a lower bound.
- **Coil ridge compaction factor** is an analyst choice (default 0.5). The lane winding model
  (opt-in, section 7.15) gives 0.02 to 0.77 for a 0.1 um lane depending on the radial stack
  stiffness, which is not published for aluminium foil; the tally keeps 0.5.
- **Mill dynamics**: first-order cylinder loop (the AGC-chatter result depends on the loop
  roll-off, 9.70 against 13.62 m/s in the demo); static formulas hold tension constant.
- **Hardening**: literature fits are tensile fits, over-predicting beyond `eps` about 0.3; demo
  Voce parameters are synthetic; rate sensitivity zero.
- **Tribology**: inlet-film exponent disputed between sources; no starvation, film collapse,
  plate-out or roughness evolution.

At battery-foil gauge, in addition (each checked against the code and
`artifacts/band_diagnosis/battery-foil-demo.result.json`):

- **The gauge trend of the cooling-stripe mechanism runs opposite to the plant observation.**
  In the foil demo the in-mill onset of a given stripe rises toward the thin pass (1.19 ->
  1.71 -> 2.66 -> 6.83 -> 11.0 -> 17.5 um from 135 to 18 um) and its linear-feedback I-units
  fall (42.3 -> 30.6 -> 20.4 -> 8.05 -> 4.98 -> 3.23); the model does not reproduce "worse at
  thinner gauge" through stripes buckling in the mill (section 3.5). The 18 um point comes
  from an unvalidated extended-domain bite; the 12 um pass is not credible and is left out.
  The rule weights for `worse_at_thinner_gauge` are inherited from sheet gauge: "true" still
  supports `nozzle_thermal_stripe` and `cooling_zone_switching_transient` weakly.
- **After-release onsets are set by the reporting threshold.** At the foil case pass they are
  about 0.2 um of stripe (0.239 um steady, 0.206 um for the event), equal to the 2 I-unit
  reporting onset, so nearly any reportable stripe reads "visible after tension release", and
  a 20 s valve closure shows a band after release for 311 s. The whole-sheet after-release
  indicator reads `GLOBAL_BUCKLE_AFTER_RELEASE` for bands of 25.1 and 21 I-units.
- **"Worse at lower tension" is not specific to tension lines.** A latent thermal stripe's
  in-mill onset also falls with tension: 6.83 um at 40 MPa in the result; about 1.6 um at
  8 MPa according to the demo's scenario notes (a probe with the bite re-derived at 8 MPa; not
  in the result file). The demo therefore leaves the observation `null`.
- **The experimental mattress bite at foil gauge**: forward slip 0.190 at the case pass,
  flagged implausible; it enters the slip dissipation and so inflates the friction power
  (47.1 kW/m against 40.3 kW/m plastic) and the pass-heating exit temperature (333.4 K at
  strip share 0.22) [D];
  force per width scales steeply with the supplied friction (section 3.3); no closed-gap load
  path in either bite model.
- **No roll-kissing model.** The `foil_regime` block appears below 100 um exit gauge, while
  one source puts the onset of closed-gap rolling at up to 200 um; the lever table and the
  gauge-control section are open-gap reasoning only.
- **Chatter at foil gauge is flagged unreliable**: in the foil demo the onset frequency
  without bite damping (2133 Hz) lies above the span-wave limit (849 Hz).
- **Trough spacing from few bands.** A trough spacing now needs a stated `band_spacing_m` or
  at least two regular gaps; one gap, or irregular gaps, between bands that may have
  different causes give at most a weak support and never a contradiction (review fix). Two
  or more equal gaps between bands of different causes would still count as a spacing.
- **Without a bite the ridge transfer is an estimate**: the proportional limit
  `dh = (h/H)*dH` is used for the exit ridge height (a no-bite estimate, not a bound); its
  coil result supports only weakly.
- **Domain limits**: below 8 um exit gauge or above 65 % reduction no bite at all; doubled
  passes are not modelled (`material.final_pass_doubled` true flags it; the plant rolls
  single-sheet).
- **The friction level is not known.** Neither friction law has a published level for your
  mill: the placeholder is unfitted, and the load-sharing closure takes its level from an
  entered contact friction (0.013 to 0.1 in the sources) on a contact-ratio curve published for
  one foil pass; no inlet analysis is built (section 8.1).
- **Oil properties at bite pressure are not known.** For the one foil oil with data neither
  the Barus law (default) nor the Roelands law (option) follows the measured viscosity above
  100 MPa (Roelands low by a factor 12 to 30); no source gives a limiting shear stress for a
  rolling oil (only a lower bound 0.045 of the pressure for one base oil); the Eyring stress
  is known for one base oil without additives (section 8.1).
- **The emulated step test fits a constant that belongs to the test** (section 7.1): it
  grows with the test length, depends on which terms are on, and over a short test trades off
  against the dead time (a 0.15 s delay moves it by a third); the coupling, inlet weight and
  display filter are assumptions and no plant protocol is recorded.
- **The simulated flatness loop is the tool's own law on this model** (section 7.12): one
  header on one roll, spray zones only, the low-order part assumed removed by bending and tilt
  (not modelled), linear readings, no feed-forward; whether it settles depends on analyst
  choices (zone weights, the first dwell) that change the battery-foil outcome from settled to
  trimming. It is never what the plant's controller did and never evidence. With the roll
  stack the bender can be a computed actuator (option, SPEC23 package 4; register L-LOOP-02):
  the pointwise level's bending influence drives it (one level must; the kernel level's is shown
  beside), as a tangent at the base state that is not updated as the bending moves; the tilt
  is still not modelled.
- **Grinding rules (SPEC20)**: no amplitude of grinder marks on foil rolls is published (the open
  figures are for hot-mill rolls and slender shafts); the feed-mark ceiling of 60 mm and the
  12-240 count range come from printed grinder settings in patents and trade pages; none of
  this was checked on a mill.
- **The local sources of a hot stripe are linear and rest on the exit-tension feedback**
  (section 7.11): their sum is taken on the linear-feedback profile; `dF/dmu` and `dF/dY` are
  those of a constant-friction bite; the film term's sign against the roll path depends on the
  assumed inlet weight in the first tens of seconds after a valve change; nothing feeds back to
  the roll temperature and no evidence item reads them.
- **The local state across the width is one-way and rests on an assumed inlet weight**
  (section 7.11): differences from the healthy header only; the share of a roll temperature
  difference that reaches the inlet oil (default 0.5) has not been measured; the local friction,
  force and heat changes do not return to the roll temperature (loop I1 open); no oil spreading
  or carry-over, no inlet meniscus position (the oil supply is a volume balance); the friction
  heat change is left out; the strip entry temperature and the roughness are uniform across the
  width.
- **The reduced half-space bite (`halfspace_bite.py`) is opt-in** (`model_options.bite_model`)
  and unvalidated: it leaves out the longitudinal elastic equations of its source, closes
  the bite ends by contact zones where the source uses a pressure step (the published loads
  depend on an unstated end length), and carries a strip thickness spring that is the
  planner's addition (+4.6 % load on the published case). At the regime boundary neither
  the no-slip structure nor zone E is admissible and the sheet-like structure is used, with
  the other candidate reported (1.7 % apart in force on the battery-foil case pass); its
  rule against the degenerate branch (`SLIP_CONSISTENCY`) is the project's own (section 10.3).
- **Extended-domain bites are unvalidated.** Between 8 and 20 um exit gauge and between 50 and
  65 % reduction the mattress model gives numbers only because its solution stays converged
  and continuous in probes; no source validates it there, and the closed-gap load path is
  missing as everywhere in foil. The plant's 18 um final pass (force inside the range reported
  for battery-foil passes) is usable as order of magnitude only; the 12 um pass of the demo
  (force 2.7 times the top of that range) is not credible at all.
- **The credibility mark rests on one reported range.** It compares a bite below 20 um with the
  0.9-2.3 kN/mm reported for battery-foil passes [V S3, S4]; that range comes from trade
  sources, applies to battery-foil passes only, and a force inside it does not make the bite
  right. A not-credible case pass flags itself, and its bite-dependent model evidence is
  scored `NEUTRAL` (basis `model not credible`), so the ranking then rests on the
  observations, the inputs and the bite-free model items; a credible extended-domain bite
  (inside the range) is not gated, although it is still unvalidated.
- **The product survey is one synthetic mill per gauge class** (section 3.10): the same
  friction, tension fractions and mill for every product, many assumed flow stresses (18 of 24
  rows), doubled passes without a bite; it ranks model sensitivities, not plant defect rates.
- **Product ranges are a literature survey.** The product catalogue and the product check
  (`docs/thin-gauge-products.md`) collect published values, most read as excerpts, patents
  or vendor and trade pages, not full texts; nothing in it was measured on a plant, the
  sources disagree (for example on final-pass speed), and a pass inside a published span is
  not thereby a good pass. The check is evidence-neutral and changes no score.
- **The plant facts are few.** 50 um input, two single-sheet passes, usual final 17-19 um, down
  to 12 um. The intermediate gauges (30 um, 25 um), the alloy (1235-like) and the temper (H18)
  of the demo are assumptions from the nearest published passes and the standard grade.
- **Per-pass span thresholds only where they matter**: the per-pass trough onset and
  roller-wrinkle thresholds of both spans and the bite-free trend sentence are added to
  `width.gauge_trend` only for a foil-regime case or a schedule with a pass without a roll
  bite, so that sheet results without such passes keep their exact content; a sheet case
  sees the roller-wrinkle threshold only for the case pass's spans (`width.troughs`).
- **Tension lines have no established model**; `foil_tension_lines` is a rule set with analyst
  weights [D] on a published description [BF-S21, excerpt of a trade report of a producer
  talk; V S27, S28]; one candidate pitch (shell buckling of the wound lap, section 3.7) is
  reported for comparison only, never as evidence.
- **Demo heat partition**: the foil demo uses the middle (0.22) of the only measured
  foil-mill strip share, 0.11-0.33 [PT-T16, abstract only, net balance], with 0.84 and the
  measured ends kept as sensitivity rows; the sheet-gauge lengthwise demo keeps 0.84 because no
  published sheet-gauge partition was found.
- **Foil facts** come from a research pass over trade, association, patent and journal
  sources (section 15), some not peer-reviewed; product ranges given there without a source
  are tagged [M]. None is plant-validated.

## 15. Sources and disagreements

How each source was read is given in brackets, as the module docstrings record it.

Chatter and transverse marks: Tlusty, Chandra, Critchley & Paton (1982) CIRP Ann. 31:195
(abstract only); Yun, Wilson & Ehmann (1998) Int. J. Mach. Tools Manuf. (cited, not read); Hu,
Zhao & Ehmann (2006) Proc. IMechE B, doi:10.1243/09544054B06804 (as reproduced in Heidari &
Forouzan 2013, J. Adv. Res.); Kimura et al. (2003) ISIJ Int. 43:77; Niroomand et al. (2012)
ISIJ Int. 52:2245 and (2015) 55:637; Zeng, Zang & Gao (2016) Shock & Vib.,
doi:10.1155/2016/2347386; Innoval Technology (Farley) mill-vibration and chatter blogs; Krueger,
Richard & Peretic (SMS group) AISTech 2019; Kim et al. (2012) ISIJ Int. 52:2042; Randall &
Antoni (2011) MSSP, doi:10.1016/j.ymssp.2010.07.017; Zhang et al. (2016) IET J. Eng.; Heidari,
Forouzan & Akbarzadeh (2014) ISIJ Int. 54:2349; Aluminum Association (2002) QCA-1; Choi, Jin &
Kang (1998) Scripta Mater. 38:887; de Codes et al. (2011) Metall. Mater. Trans. A 42; Reynolds US
4,081,294; Li et al. (2020); Mucsi (2018) Eng. Fail. Anal. 83; Komori (1996) J. Mater.
Process. Technol. 60:377; Szucs et al. (2020); Alcoa US 5,508,119 citing Schey; Reid & Schey
(1978) ASLE Trans. 21(3); Sutcliffe (2002); Lloyd (Lechler, 2010); Tucker (Lechler, 2006).

Set-up check, gauge budget (sections 3.14 and 8.6): the two typical disturbance sizes, a cyclic
hardness variation of 2 % once per decoiler revolution [TM-LC18 VP; the gap-thermal report prints
EX in C-iv and VP in C-iii, the weaker is used] and foil stock thickness ±5 % along the length
[PK-S1 F, packaging report, Kerth]; the product tolerance and flatness classes as the catalogue's
acceptance-limit records carry them (`docs/thin-gauge-products.md`).

Roll thermal: Yamaguchi et al. (2016) ISIJ Int., doi:10.2355/isijinternational.isijint-2016-173;
Li et al. (2024) Metals 14(2):166; Dohmae & Okamura (2012) Trans. SICE 48(4),
doi:10.9746/sicetr.48.193; Yin et al. (2003) (abstract only); Innoval roll-cooling blogs
(coolant unspecified).

Winding (section 7.15): the accretion equation as restated in SS-S42 [EX] (Pfeiffer stack law);
"about two orders of magnitude softer" [SS-S40 VP, a retelling]; air in the stack [SS-S49 EX,
SS-S50 AB]; foil-bearing film [SS-S58 EX/AB]; air viscosity [M].

Buckling with a wavelength search (section 7.13): Rammerstorfer, Fischer & Friedl (2001) J.
Appl. Mech. 68:399 [SS-S12 AB]; Fischer, Rammerstorfer & Friedl (2003) J. Appl. Mech.,
doi:10.1115/1.1532322 [SS-S13 AB]; Kpogan & Potier-Ferry (2014) Key Eng. Mater. 611-612:221
[SS-S15 EX]; Dai, Zhang & Qin (2011) Engineering Mechanics 28(10):236 [SS-S19 FT, formulas
garbled]; the closed-form coefficients 6.97 and 0.425 are textbook values [M].

Strip shape: Johnson, Contact Mechanics s13.2 (second-hand); Qu et al. (2025) ISIJ Int. 65(9),
doi:10.2355/isijinternational.isijint-2024-371; Li et al. (2022) Int. J. Adv. Manuf. Technol.,
doi:10.1007/s00170-022-08997-5; US 5,927,117; IHI Sheetflat; Vollmer (2019); QCA-1; Bailey;
Abdelkhalek et al. (2008); Lloyd (2010); Timoshenko plate buckling (from memory); Zambrano et
al. (2006); Hajduk & Bernardes (2009); Somers et al. (1984) (as attributed in later sources);
Lorin (fabricator quoting the Aluminum Association limit); Zhang et al. (2016) La Metallurgia
Italiana; Sun et al. (2016) IJSIMM; Melfo (2006) PhD thesis, Wollongong; Zhu et al. (2009);
Cerda & Mahadevan (2003) Phys. Rev. Lett. 90, 074302 (reconstructed); Panaitescu et al.,
arXiv:1906.10054; Good, Beisel & Yurtcu (2009), doi:10.15376/frc.2009.1.517; Jacques et al.
(2007) J. Mater. Process. Technol.; EAFA (2020); EN 12258-1.

Tribology and hardening: US 4,844,830; Petroyag data sheet; Sutcliffe & Montmitonnet (2001)
Rev. Metall.; Wilson & Walowit (1972) (as restated by Sutcliffe 2002 and Le & Sutcliffe; original
not read); Le & Sutcliffe (2000/2001); Yarita (1984); Ghosh & Hamrock (1985); Murch & Wilson (from
memory); Tabary, Sutcliffe et al. (1996) J. Tribol. 118:629 (abstract); Achenbach rolling basics;
ABB Review; Kazaoka et al. (2015); Kalpakjian (via secondary source); Batorfi et al. (2023);
Hirsch et al. (second-hand); Ryen et al. (2006) (abstract).

Mill dynamics: IJCA 9(2) AGC paper; Scheidl et al. (2016); Karl et al. (2011); Ichiryu, J. JHPS
26(6):778; ABB "Improvement of thickness tolerances"; J. Phys. Conf. Ser. 2419 (2022) 012027;
Gao et al.; Soler, Isermann & Feldmann (2008); Zhang et al. (2017) IJCA 10(6).

Thin-gauge bite: Fleck & Johnson (1987) Int. J. Mech. Sci. 29:507 (poor OCR copy only); MISG
report "A simple model for the cold rolling of metal foil"; Stone (from memory); Fleck,
Johnson, Mear & Zhang (1992) Cold rolling of foil, Proc. IMechE B 206:119-131 (full text, scan;
read by the bite gap report, BT-S1; benchmark cases of `benchmarks.py`).

Phase 1 equation note (`docs/research/band-screening-2026-11/phase1-equations.md`, prefix `E`;
read tags as the note gives them): E1 Fleck, Johnson, Mear & Zhang (1992), the same paper as
BT-S1 [FT, scan read as images; eqs (20), (30)-(32), (36), Appendix 3 and Fig. 9 re-read on
enlarged crops; the governing set of `halfspace_bite.py`, section 10.3]; E6 Sutcliffe (1989) Friction and lubrication in metal rolling, PhD thesis,
Cambridge [FT for chapter 2, sections 3.2.1 (part), 3.3, 3.4, 4.2-4.3, 4.7-4.8, Tables 2.1, 4.1,
4.2, Fig. 2.7]; E9 Niroomand, Forouzan & Salimi (2015) ISIJ Int. 55(3):637-646, the TM-LC7 mill
[FT, sections 3-5 and all tables; section 2 skimmed]; E5 Boemer (2020) Numerical modeling of
friction in lubricated cold rolling, PhD thesis, Liege [FT for the sections read, among them
4.8.1.3-4.8.3 and Appendix L: the Roelands law, and 4.7.1, 4.8.1.3: the crushing and
flow-factor fits]; E4 Sutcliffe & Montmitonnet (2001) [EX: Table I, friction laws]; E7 Le &
Sutcliffe, semi-empirical friction model (author manuscript) [FT of the manuscript text,
equations partly damaged: the load-sharing law, its eq. 7]; E6 also for the kerosine base oil data
(Table 2.1, Fig. 2.7) and the film table (Table 4.2).

Battery foil (phase 3; labels as in the code's `FOIL_SOURCES`, read in a research pass for
this project): [S3] alfoilworld.com, battery-foil rolling procedure
(https://alfoilworld.com/knowledge/knowledge-a38e503a/?lang=zh) (passes, tensions, speeds,
load, doubling); [S4] alfoilworld.com, 1235D procedure
(https://alfoilworld.com/knowledge/1235d-1-8f6aaef7/?lang=zh) (passes, roughness, oil, H18
UTS); [S5] SMM / Shenhuo battery-foil quality note (https://news.smm.cn/news/102941219)
(tension lines, ridge marks, offline sag); [S8] Mysteel foil-rolling reference
(https://baike.mysteel.com/doc/view/45942.html) (closed gap 0.1-0.2 mm, roll sizes, online
against offline flatness); [S11] Sutcliffe & Montmitonnet (2001) Rev. Métall.
(https://minesparis-psl.hal.science/hal-00574224v1/document) (film ratio 1.76 -> 0.22, foil
case inputs); [S16] Publitec, "The engineering design of rolling mill"
(https://www.publiteconline.it/ael/the-engineering-design-of-rolling-mill/) (closed gap about
80 um); [S17] Jiangsu Huafeng foil flatness note (http://www.jiangsuhuafeng.com/case_show.aspx?id=51)
(closed gap below 50 um, online against offline flatness, roughness-driven bands); [S25] foil
defect compilation (https://www.renrendoc.com/paper/526943083.html) (hot spot, creasing, mill
lines); [S26] EAFA, Surface Characteristics of Aluminium Foil (2020) (rolling stripes, heat
stripes, grooves); [S27] CNFA foil rolling research note
(https://www.cnfa.net.cn/research/show-1521.aspx) (wrinkle rule of thumb, tension lines);
[S28] patent text on battery-foil tension lines (https://www.xjishu.com/zhuanli/23/202321734907.html).

Mill limits (section 3.13; ids of the Phase 3 research report
`docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md`, section 1.6, tags
as printed there): P3-M1 to P3-M8, sales listings and vendor pages of foil and thin-strip
mills, one mill each [VP]; P3-MAS83 and P3-IHI09 for roll sizes, bending ranges and tensions
in use [FT]. The demo record uses P3-M1 and the work-roll range of six listings.

Recipe rules (sections 3.1 and 3.12; ids of the product reports, tags as printed there): pinhole
limits GB/T 3198-2020 [PK-S14: standard text F as excerpts; the pinhole table from 4.0 to 20 um
Table 8 of the standard's text, TF-GB3198 EX (SPEC29 package 2), above 20 um a third-party
transcription V], GB/T 33143-2022 [BF-S2 EX, a draft English translation], T/ZZB 2638-2022
[BG-G3 FT]; softening PT-T1 and PT-T2 [EX; figures not seen] (battery-foil 90 C statement),
TM-LB6 [EX, figure values partly unreadable] and TM-LB18 [EX] (onsets), BG-G43 [VP] (1235-H18
above 220 C, a vendor statement); context only, not used:
PT-T4 (above 200 C before softening shows, the strip in the roll gap, no alloy named), PT-T32
(recovery kinetics of 1050), PT-T31 and PT-T39 (1100-H18 after long holding), TM-LB15 (particles
that perforate foil). Not found: a time-temperature limit per alloy for a coil; a pinhole table
by stock, alloy or filtration grade (12-20 um, missing from the GB/T 3198 transcription, was
found in the standard's own text, SPEC29 package 2).

Set-up check (section 3.14): no new source. Its limits are the acceptance limits of the two product-requirements reports as the catalogue records them (ids `PQF-`, `PQS-` and the earlier ids, tags as printed), the mill data sheet as entered, and the thresholds of the existing screens with their own sources (herringbone [Szucs et al. 2020; Alcoa citing Schey], the battery-foil force range [V S3, S4], the coil limits [PT-T1, PT-T2]). Part B (SPEC24 package 7) adds none either: its steps, its list of settings and its structural zeros are those of the Phase 4 framing report's house 3 (`docs/research/band-screening-2026-11/phase4-repo-and-framing.md`, P4R 3.4), whose F2 cells the test reproduces; the 15 % linearity mark is the report's.

Roll stack and roll kiss (section 7.16; ids of the same Phase 3 report, sections 1.1 and 1.2, tags as printed there): P3-JIA11 Jiang (2011), "Mechanics of cold rolling of thin strip", InTech [FT for sections 1-3 and Table 2, equation operators partly lost; EX for 4.2-5] (beam influence eq. 4, WR-BUR approach eq. 16-17, work-roll balance eq. 21); P3-OGA91 Ogawa et al. (1991) ISIJ Int. 31:599 [FT for pp. 600-603 and 605; EX for the rest] (half-space kernel eq. 6, contact rule p.600); P3-IHI09 Tazoe et al. (2009) IHI Engineering Review 42(1) [FT] (WR-BUR approach eq. 14, tension feedback eq. 17); P3-MAS83 Masui et al. (1983) Trans. ISIJ 23:846 [FT for pp. 849 and 852; EX for the rest] (the foil-mill geometry of the damped-restart check); P3-WEI23 Wei et al. (2023) steel research int. [EX] (edge drop at 115 and 15 mm); P3-ZHA23 Zhang et al. (2023) Appl. Sci. 13:6781 [EX] (the bite-exit stress taken equal to the far-field stress); P3-MAS83 Fig. 18 [FT] (the load still moves the thickness at closed gap) and p.852 (the 22 % kiss share at -40 tf). Benchmarks of the stack (sections 7.16, 13): P3-JIA11 Table 2 [FT] and P3-MAS83 Fig. 17 with p.852 [FT] (model outputs of the papers, not measurements; neither reproduced); not encoded: the indentation case of P3-OGA91 (figures), the gauge cases of P3-IHI09 (tables garbled in the extraction) and P3-LEE14 Lee et al. (2014) Adv. Mech. Eng. art. 312382 [EX] (six-high copper foil, figures only). Disagreement: the constant of the WR-BUR approach (P3-IHI09 against P3-JIA11 as extracted, smaller by ln 4; Johnson's form from memory) and the kiss contact law (one kernel here; P3-JIA11 a pointwise cylinder approach; P3-OGA91 a second kernel matrix).
Roll ends and strip edges (sections 7.1 and 7.16; ids of the same Phase 3 report, section 1.4, tags as printed there): the fall-off length is derived in SPEC23 package 8 (the research's fin length and strong-cooling limit are its two limits); P3-EP199 EP 1991375 A1, "Application of induction heating to control sheet flatness in cold rolling mills" [EX] (tight edges over 1000 psi, under 500 psi with edge heating: context of the edge indicator, never a default); P3-PRI and P3-LEC [VP] (edge inductors and hot-edge sprays as vendor statements); SS-S21 (lateral flow at the edge, the reason the edge values are upper values). Not found: the power, temperature rise or distance from the edge of any hot-edge system, a neck or chock loss, a published strip-edge tension limit.

Spray rows (sections 5.3, 7.1 and 7.11; ids of the same Phase 3 report, section 1.5, and of `spray-nozzles.md`, tags as printed there): the sum of the rows' weights with their shares and the coolant term per row are derived in SPEC23 package 9; P3-LEC [VP] (basic cooling keeps the rolls from running dry, the selective nozzles follow flatness; hot sprays up to 120 C; pulse-width ratios 10-90 % drawn), P3-WEN [EX] (= SN2: two rows, basic 20-30 % of the header flow, selective 70-80 %), P3-EP237 [EX] (= SN23: separately controlled lubrication sprays nearer the nip, under 10 l/min), P3-TUC [EX] (= SN1: the 80/20 scheme, 2 or 3 rows for cold aluminium), P3-HOB [EX] (= SN13: level rows 1 : 2 : 4). Not found: a minimum on or off time used by a flatness controller, the power or temperature rise of a hot-edge system, a foil-mill statement with numbers that a lubrication row stays on.

Known disagreements:

- Effect of friction on chatter (Yarita: high friction worse; Chefneux: low friction worse;
  Kimura: an optimum band); this model gives "lower friction lowers the critical speed".
- Effect of tension on chatter (Heidari: little; Zeng, Zang & Gao: higher tension lowers the
  critical speed); this model gives a modest lowering with higher entry tension.
- Lumped span against a wave model near `c/(2L)` (Niroomand et al. 2015).
- Thermal expansion factor: 1 (Yamaguchi et al. 2016) against `2(1+nu)` (Li et al. 2024).
- Inlet-film exponent: `Y_ps` alone (Sutcliffe; Le & Sutcliffe) against the entry pressure
  (Yarita).
- Shohet-Townsend exponent: 1.86 (attributed to Somers et al.) against 2 (original).
- Foundation modulus coefficient: 1.18 quoted from memory in the specification against
  `3*pi/8` = 1.178 derived here (agree to the quoted precision).
- Onset of closed-gap rolling: 0.1-0.2 mm [S8] against below 100 um, about 80 um [S16],
  against below 50 um [S17]; the tool reports the range 50-200 um.
- Onset gauge of tension lines: below 15 um [S27] against below 30 um for battery foil [S28].

Transitions along the coil (SPEC25; ids of the transitions research [`transitions-models-and-open-data.md`](research/band-screening-2026-11/transitions-models-and-open-data.md), tags as printed there): TR-BOE20 Boemer D. (2020) "Numerical modeling of friction in lubricated cold rolling", PhD thesis, University of Liege [FT of sections 3.1, 3.2 and appendix E; the four speed series transcribed in the repository, tensions and torque included]: steel, a pilot mill; it gives the steel speed benchmark (section 10.2), and this shows the form of the law, not its size for aluminium foil. TR-MIK26 Mikhaylyuk, Bazzaro & Gasparetto (2026) Appl. Sci. 16:1262 [EX]: the power form of friction against roll speed, printed for 0.4 to 2.5 m/s on a steel tandem mill. TR-ZEN15 Zeng, Zang, Gao, Liu & Liu (2015) J. Vibroengineering [EX], citing Sims & Arthur (1952) [CIT]: the plateau-plus-exponential form. Both forms are what `tribology.speed_law` takes (section 8.1); no coefficient of theirs is a default. The coil timeline (section 3.14.1) is the kinematics of TR 1.3 (a) [derived in SPEC25]; the along-coil demo's thread speed of 0.3 m/s is inside one foil-mill listing's 10 to 20 m/min (TR-DHM [VP]) and its ramp of 0.5 m/s2 is the tool's own foil gauge control test value; neither is a default. The speed states (section 3.14.1) are the quasi-static sweep of the Phase 4 research [P4R 5.2, prototype p07] in the engine. The bearing oil film: TR-KUC Kucsera & Béres, "Hot rolling mill hydraulic gap control (HGC) thickness control improvement", Acta Polytechnica Hungarica [FT of sections 1.4 and 2]: steel, a hot mill; the saturating form (eq. 5), written here in SI. TR-TIE16 Tie, Bi & Ding (2016) IET Control Theory Appl. 10(12):1420 [EX]: steel, a cold tandem mill; the stand equation with the film, h = S + P/M - Q (eq. 3); its own film form is garbled in the extract and not coded. TR-IJCA9 Zhang, Zhang & Chen (2016) Int. J. Control and Automation 9(2):143 [EX]: steel, a plate mill; the speed curve times a force modifier and the sign (the rolls close as speed rises). None gives a coefficient for a cold mill. The roll crown along the coil (section 3.14.1, SPEC25 package 6) is the engine's roll-temperature model run through the coil timeline with the heat of the speed states and the engine's roll stack re-solved on its crown; the time scales are those of the Phase 4 research [P4R 5.3]; no plant thermal crown against time is published (TR Part 5). The reels (section 3.14.1, SPEC25 package 5): TR-SOL08 [FT] eq. 11, 12 (steel tandem mill; the reel torque balance), TR-ABBAN [VP] (a drive maker; the coil inertia and the static plus speed-proportional loss torque), the tension error through a ramp of TR 1.2 (g) [derived there]; the +-3 % of the set tension while accelerating is one foil-mill listing's stated figure (TR-DHM [VP]; P3-M2 [VP]), shown as that listing's figure, not a mill's, and never a limit.

Product requirements (SPEC24 package 1): the two product-requirements reports, foil families
[`PQF-`] and strip families [`PQS-`], with the sources they cite from the Phase 4 literature
report [`P4-US974` EX, `P4-PIT` EX]; their standards read as excerpts of document mirrors or
previews unless marked FT (IS 16011:2012, T/ZZB 1203-2019, JIS H 4160:1994, JIS Z 3263:2002
tables, EN 14121:2009 preview). Disagreements carried, not resolved: litho final-pass work-roll
Ra 0.07-0.18 um [HX-S34] against 0.2-0.5 um [P4-PIT]; can-body earing <=3 % (GB/T 40319)
against 0.5-3 % (can makers) against <=4 % (one producer's own test); blister-lidding pinholes
from vendors against the IS 16011 guideline.
