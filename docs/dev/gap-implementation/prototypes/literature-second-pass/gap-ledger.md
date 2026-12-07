# Gap ledger for the second literature pass (stage 1)

Written 2026-12-06, before any search of this pass. It lists every gap that is open because a
published model, law, data set, benchmark case or property value was **not found or not verified**
by the earlier research. Gaps that are only "not built yet" (the published input exists) are not
here.

Read for this ledger (all in the repository unless said otherwise):

- `docs/simulation-coverage-gaps.md`, section 11 (rows `NOT_BUILT`, `SCREENING_VERSION`,
  `REDUCED_MODEL_OPT_IN`, `RULE_CHECK`) and section 10;
- `docs/limitations.md`, sections 2.1 to 2.11 and 6;
- the "looked for and not found" and "not verified" parts of the notes in
  `docs/research/band-screening-2026-11/`: `gap-bite-tribology.md` (7), `gap-open-data-codes.md`
  (8), `gap-shape-stack-winding.md` (7), `gap-thermal-material-dynamics.md` (7, 8),
  `phase1-equations.md` (0, 4, 5), `phase3-roll-stack-and-closed-gap.md` (Part 4),
  `phase4-literature.md` (Part 8), `process-temperatures.md` (7), `product-requirements-foil.md`
  (Part 4), `product-requirements-strip.md` ("Looked for and not found"), `roll-grinding.md` (4.4,
  5, 10), `spray-nozzles.md` (5), `thin-foil-4-to-8-micron.md` (Part 5),
  `transitions-models-and-open-data.md` (Part 8), `what-else-to-simulate.md` (Part 10),
  `aluminium-friction-speed-data.md` (1, 5, 6);
- the note not yet in the repository, `thin-foil-lowest-gauge.md` (Part 5.3 and Part 6; source
  prefix `LG-`);
- `docs/dev/gap-implementation/prototypes/equation-audit/report.md`. It sorts relations by whether
  they change a result, not by whether their law is fitted. The unfitted laws it touches are the
  ones the register already names (friction against speed `L-FRIC-01`, roll-gap damping
  `L-DYN-02`, the rate and temperature factor `L-MAT-01`), so it adds no gap of its own.

How to read a gap block:

- **Missing**: one sentence.
- **Where**: file and section, register row or gap-study row.
- **Today**: what the tool does instead.
- **Closes it**: the question, and the kind of source that would answer it.
- **Terms**: search terms; EN English, DE German, ZH Chinese, JA Japanese, RU Russian. A language
  is left out where the field hardly publishes in it.
- **Seeds**: sources already in the repository's lists, with the repository's ids, to follow
  citations from.

Rank: 1 is the gap whose closing would change most what the tool can say. The ten highest ranks
are the ones stage 3 runs through Exa as well.

## Count

47 gaps were found. The 40 below are searched. Seven more are in the table at the end and are not
searched.

| Family | Gaps searched | Ids |
|---|---|---|
| A. Roll gap and friction | 9 | G-RG-01 to G-RG-09 |
| B. Material | 5 | G-MAT-01 to G-MAT-05 |
| C. Thermal and coolant | 6 | G-TH-01 to G-TH-06 |
| D. Shape, stack and winding | 6 | G-SH-01 to G-SH-06 |
| E. Transitions and dynamics | 4 | G-DY-01 to G-DY-04 |
| F. Surface, pinholes and pack rolling | 5 | G-SF-01 to G-SF-05 |
| G. Measurement and control | 2 | G-MC-01, G-MC-02 |
| H. Open data sets and codes | 3 | G-OD-01 to G-OD-03 |

## Ranking (top 10 go to Exa as well)

| Rank | Gap | Why it ranks here |
|---|---|---|
| 1 | G-RG-01 friction against speed, aluminium in kerosene | The speed effect on gauge, the ramp models, the chatter screen and the friction band all rest on a placeholder slope |
| 2 | G-OD-01 open coil log of an aluminium cold or foil mill | Replay and calibration have nothing to run on; the ramp models are checked against equations only |
| 3 | G-RG-02 measured force with width and roll diameter for a pass ending below 13 µm | No foil roll-gap model is validated; below 8 µm nothing runs |
| 4 | G-MAT-01 rate term of the flow stress of foil alloys at rolling rates | Net of rate and temperature unknown; force, slip and heat of every foil pass |
| 5 | G-MAT-02 hardening curves of foil alloys to strain 4 to 6 | Flow stress is an entered value or a synthetic law in every demo |
| 6 | G-TH-01 absolute spray heat-transfer coefficient for kerosene on a work roll | Stripe height falls from 4.67 to 0.85 µm between 2 and 13 kW/m²K |
| 7 | G-TH-02 thermal crown build-up against time, measured | The roll and coolant plan and the 20 s question |
| 8 | G-SF-01 pinhole count against gauge and particle size | Pinholes are the one reject class with a limit and no margin |
| 9 | G-RG-04 roll-gap model of a doubled pass, and matt-side roughness (with G-SF-02) | Gauges below 8 µm are all doubled; the tool marks and does not model |
| 10 | G-DY-01 chatter on an aluminium foil mill | The chatter model's damping is a declared heuristic with no foil case |
| 11 | G-RG-03 boundary friction and contact-area law | Level of the load-sharing friction law |
| 12 | G-SH-01 stack modulus and lap friction of oily aluminium foil | Winding model has no measured stack law |
| 13 | G-DY-02 gauge, tension and force through a ramp; off-gauge lengths | Along-coil part |
| 14 | G-RG-08 roll kiss on a foil mill, measured | Closed-gap load path |
| 15 | G-TH-03 heat partition and interface conductance | Strip exit temperature |
| 16 | G-SH-02 transfer of a narrow roll stripe at foil gauge | The band diagnosis itself |
| 17 | G-OD-02 open shapemeter data | Flatness chain never compared |
| 18 | G-MC-02 published pass schedule of a foil mill with forces and tensions | Recipe check |
| 19 to 40 | the rest, in family order | |

---

## A. Roll gap and friction

### G-RG-01 (rank 1). Friction against rolling speed for aluminium in kerosene-type oil

- **Missing**: a friction law against speed (or against oil film) fitted to aluminium rolled with a
  low-viscosity kerosene-based oil at mill speeds, with printed coefficients or the rows to fit.
- **Where**: `docs/limitations.md` L-FRIC-01, L-DYN-10; `aluminium-friction-speed-data.md` 1 and 5;
  `transitions-models-and-open-data.md` Part 8 items 4 and 5; gap-study row BT-G13.
- **Today**: an unfitted placeholder; only its slope with speed is used. A law form can be entered.
  A steel pilot-mill series is the only encoded benchmark.
- **Closes it**: "What are friction, forward slip or force against speed for aluminium strip or
  foil in a 1.5 to 4 mm²/s oil between 1 and 30 m/s?" A fitted law with range, or a table of
  measurements.
- **Terms**: EN "aluminium cold rolling friction coefficient rolling speed forward slip low
  viscosity oil"; "foil rolling mixed lubrication mill trial load forward slip speed". DE
  "Aluminium Kaltwalzen Reibungszahl Walzgeschwindigkeit Voreilung Walzöl"; "Folienwalzen
  Geschwindigkeitseffekt". ZH "铝箔轧制 摩擦系数 轧制速度 前滑"; "铝冷轧 摩擦系数 模型 速度". JA "アルミニウム
  冷間圧延 摩擦係数 圧延速度 先進率"; "箔圧延 速度効果". RU "холодная прокатка алюминия коэффициент
  трения скорость прокатки опережение".
- **Seeds**: AS-LS02 (10.1115/1.1402179), AS-TAB96 (10.1115/1.2831584), AS-LS01
  (10.1080/10402000108982460), AS-KON75 (10.1115/1.3452532), AS-LEN04
  (10.1016/j.jmatprotec.2004.03.026), AS-SKL21 (10.1115/1.4049621).

### G-RG-02 (rank 3). Measured foil pass below 13 µm with every input

- **Missing**: a measured roll force with strip width and work-roll diameter (and, better, forward
  slip and both tensions) for any pass ending below 13 µm, single sheet or doubled; more widely,
  one fully specified aluminium foil case with measured load, slip and gauge.
- **Where**: `thin-foil-lowest-gauge.md` Part 5.3 and Part 6; `thin-foil-4-to-8-micron.md` Part 5;
  `phase1-equations.md` row 6b; `gap-bite-tribology.md` 7; L-BITE-05, L-BITE-12, L-BITE-13,
  L-BITE-14; `phase4-literature.md` Part 8 item 15.
- **Today**: set-up tables from patents that each lack width, radius or slip; the credibility mark
  compares with 0.9 to 2.3 kN/mm from trade sources; below 8 µm no roll-gap model runs.
- **Closes it**: "Which paper, thesis or data set prints force, width, roll diameter, speed,
  tensions, gauges and slip for a foil pass at 5 to 13 µm?" A table of measurements or a benchmark
  case.
- **Terms**: EN "aluminium foil rolling measured roll load forward slip 6 µm OR 7 µm OR 9 µm work
  roll diameter width"; "thin foil rolling model validation industrial mill". DE "Aluminiumfolie
  Walzen Walzkraft Messung Folienwalzwerk". ZH "双零铝箔 轧制力 实测 工作辊直径"; "铝箔 精轧 轧制力 张力
  速度 模型 验证". JA "アルミニウム箔圧延 圧延荷重 実測". RU "прокатка алюминиевой фольги усилие прокатки
  измерение".
- **Seeds**: BT-S1 Fleck, Johnson, Mear, Zhang 1992 (10.1243/PIME_PROC_1992_206_064_02); AS-LS02;
  PK-S16 / AS-MAN07 (thesis, hdl 10453/44028); BT-S3 to S5 (Le and Sutcliffe; Langlands);
  LG-FJ87 Fleck and Johnson 1987 (10.1016/0020-7403(87)90023-9).

### G-RG-03 (rank 11). Boundary friction and contact-area law

- **Missing**: the fitted curve of boundary friction against smooth film thickness and reduction
  for aluminium, and a closed-form contact-ratio law `A(Λ)`; the four published crushing laws
  disagree.
- **Where**: `phase1-equations.md` rows 2a, 2d, 2e; `gap-bite-tribology.md` 7; L-FRIC-02; gap-study
  BT-G3.
- **Today**: load sharing on one published contact-ratio curve with an entered contact friction.
- **Closes it**: "Printed `mu_c(h_s, r)` and `A(Λ)` for aluminium strip with range." Fitted law.
- **Terms**: EN "semi-empirical friction model cold metal rolling boundary friction film
  thickness"; "asperity flattening bulk deformation mixed lubrication rolling contact area ratio".
  DE "Mischreibung Kaltwalzen Traganteil Rauheit Einebnung". ZH "混合润滑 冷轧 接触面积比 粗糙峰 压平".
  JA "混合潤滑 冷間圧延 接触率". RU "смешанное трение холодная прокатка".
- **Seeds**: AS-LS01, AS-TAB96, AS-LS06 (10.1007/s11249-006-9021-z), E5/TR-BOE20 (thesis, Liège
  2268/245441), E6/AS-SUT89 (thesis, Cambridge 1810/244874).

### G-RG-04 (rank 9). Roll-gap model of a doubled (pack) pass

- **Missing**: a roll-gap model of two sheets with an oiled interface, or a test of the "one strip
  of twice the gauge" treatment.
- **Where**: L-BITE-16; gap-study BT-G14; `thin-foil-4-to-8-micron.md` Part 5;
  `what-else-to-simulate.md` Part 10; `gap-bite-tribology.md` 7.
- **Today**: the doubled pass is marked and not modelled; an estimate as one strip is reported in a
  note only.
- **Closes it**: "Is there a force model of pack or sandwich rolling of thin foil with interface
  friction, checked against a mill?" Model with stated range, or benchmark case.
- **Terms**: EN "pack rolling aluminium foil model"; "double rolling foil interface friction matt
  surface"; "sandwich rolling thin foil roll force". DE "Doppeltwalzen Aluminiumfolie". ZH "铝箔
  合卷 叠轧 轧制力 模型"; "双合轧制 暗面". JA "アルミニウム箔 重ね圧延 合わせ圧延 マット面". RU "сдвоенная
  прокатка фольги".
- **Seeds**: BT-S40 Keles and Dundar 2007 (10.1016/j.jmatprotec.2006.12.027); PK-S16; WE-LI10;
  PQF-SHEN18.

### G-RG-05 (rank 19). Kerosene rolling oil at roll-gap pressure

- **Missing**: a pressure-viscosity law that holds above 100 MPa and a limiting shear stress for a
  kerosene-type rolling oil with additives.
- **Where**: L-FRIC-07; gap-study A9; `phase1-equations.md` 3.
- **Today**: Barus or Roelands as options; Roelands is low by 12 to 30 times on the one oil with
  data.
- **Closes it**: high-pressure viscometry or traction data for low-viscosity paraffinic oils.
  Table of measurements.
- **Terms**: EN "pressure-viscosity coefficient kerosene OR low viscosity paraffinic rolling oil
  high pressure viscometer"; "limiting shear stress rolling oil". DE "Druck-Viskositäts-Koeffizient
  Walzöl". ZH "轧制油 粘压系数 煤油". JA "圧延油 粘度圧力係数". RU "пьезокоэффициент вязкости
  прокатное масло".
- **Seeds**: E6/AS-SUT89; E5/TR-BOE20; BT-S9.

### G-RG-06 (rank 20). Oil film and the speed effect on gauge, measured

- **Missing**: measured oil film thickness in foil rolling with numbers, and a mill curve of gauge
  against speed at constant load (µm per m/s).
- **Where**: `gap-bite-tribology.md` 7; `phase4-literature.md` Part 8 item 4; gap-study BT-G13;
  L-DYN-10.
- **Today**: `dh/du` from the placeholder friction slope; reference record only.
- **Closes it**: a measured speed-effect curve on a foil mill. Table or figure with conditions.
- **Terms**: EN "foil rolling speed effect gauge"; "oil film thickness measurement cold rolling
  aluminium". DE "Geschwindigkeitseffekt Folienwalzen Dicke". ZH "铝箔轧制 速度效应 厚度". JA "箔圧延
  速度効果 板厚". RU "скоростной эффект прокатка фольги толщина".
- **Seeds**: AS-LS02; AS-SUT89; TM-LC18 (vendor); AS-KON75.

### G-RG-07 (rank 21). Minimum gauge and the validity range of foil roll-gap models

- **Missing**: a statement or test of the thinnest gauge a foil roll-gap model holds for, and a
  verified form of Stone's minimum-gauge formula (coded from memory).
- **Where**: `thin-foil-lowest-gauge.md` 3.1 and Part 6; `thin-foil-4-to-8-micron.md` Part 6 (row
  `foil_bite.py:584`).
- **Today**: guards at 8 µm set by convergence; Stone's formula coded with flow stress less mean
  tension.
- **Closes it**: printed minimum-thickness formulas with their derivation, and a foil model tested
  below 10 µm. Model with stated range.
- **Terms**: EN "minimum rollable thickness thin strip foil"; "limiting producible thickness
  ultra-thin strip rolling". DE "Mindestdicke Walzen Folie". ZH "最小可轧厚度 极薄带". JA "最小圧延
  可能板厚". RU "минимальная толщина прокатки".
- **Seeds**: TF-XIA17 (10.1016/j.ijmecsci.2017.09.039 to be confirmed), TF-REN20
  (10.3901/jme.2020.12.073), TF-WAN21 (10.21203/rs.3.rs-319435/v1), BT-S1, LG-FJ87.

### G-RG-08 (rank 14). Roll kiss on an aluminium foil mill

- **Missing**: a measured kiss force, kiss stiffness or onset gauge on an aluminium foil mill, or a
  model validated against one.
- **Where**: L-BITE-15, L-DYN-09; `gap-bite-tribology.md` 7; `phase3-roll-stack-and-closed-gap.md`
  Part 4; gap-study G2, BT-G2.
- **Today**: kiss in the roll-stack solver, compared with one computed foil case and one steel
  laboratory case.
- **Closes it**: measurement or validated model on aluminium foil. Benchmark case.
- **Terms**: EN "roll kiss OR work roll edge contact thin strip foil rolling"; DE "Walzenkontakt
  Kissing Folienwalzen". ZH "轧辊压靠 铝箔 OR 极薄带". JA "ロールキス 箔圧延". RU "контакт рабочих
  валков вне полосы".
- **Seeds**: P3-JIA11, P3-MAS83 (10.2355/isijinternational1966.23.846), P3-OGA91
  (10.2355/isijinternational.31.599), SS-S24 (10.1155/2014/312382).

### G-RG-09 (rank 22). Starvation, oil supply and friction at thread speed

- **Missing**: a model or measurement linking oil flow at the nozzle to the inlet film in neat-oil
  aluminium rolling, and measured friction, force or gauge at thread speed for foil.
- **Where**: L-FRIC-08, L-FRIC-09; `gap-bite-tribology.md` 7; gap-study TR-HEAD; BT-G12.
- **Today**: a volume balance; the head gauge at thread speed is not built.
- **Closes it**: starvation studies in aluminium cold rolling with numbers. Model with range.
- **Terms**: EN "starvation lubrication cold rolling aluminium oil supply film"; "film strength
  aluminium cold rolling". DE "Mangelschmierung Kaltwalzen". ZH "乏油 轧制 润滑". JA "潤滑油不足 圧延".
- **Seeds**: Reich et al. 2001 and 2008 (named in `aluminium-friction-speed-data.md` 6, not read);
  AS-SUT89; BT-S28.

## B. Material

### G-MAT-01 (rank 4). Rate and temperature term of the flow stress of foil alloys

- **Missing**: flow stress of 1235, 1100, 8011, 8079 or 8021 in the hard (H18, H19) state against
  strain rate up to 10³ to 10⁴ /s and 20 to 150 °C.
- **Where**: L-MAT-01, L-MAT-03; gap-study B1; `gap-thermal-material-dynamics.md` 7;
  `phase1-equations.md` 4.
- **Today**: a law form without data, off by default; one measurement at 10⁻⁵ to 10⁻² /s
  (m about 0.027).
- **Closes it**: split-Hopkinson or high-rate tests on 1xxx or 8xxx in hard temper, or fitted
  Johnson-Cook or similar constants with range. Fitted law or table.
- **Terms**: EN "strain rate sensitivity AA1235 OR AA1100 OR AA8011 OR AA1050 H18 high strain rate
  Hopkinson"; "commercially pure aluminium cold rolled strain rate sensitivity large strain". DE
  "Dehnratenempfindlichkeit Reinaluminium kaltgewalzt". ZH "1235 铝箔 应变速率 敏感性 本构"; "纯铝
  高应变率 流变应力". JA "純アルミニウム ひずみ速度感受性 冷間圧延材". RU "чувствительность к скорости
  деформации алюминий холоднокатаный".
- **Seeds**: TM-LB1 (16 µm 1235-H18 micro-tensile), E10, E17, AS-SZU20, TM-LB4.

### G-MAT-02 (rank 5). Hardening curves of foil alloys to large strain

- **Missing**: flow stress or tensile strength against cold reduction to true strain 4 to 6 for
  1235, 1100, 8011, 8079, 8021, 1145, in numbers, with the sign of the late slope by alloy.
- **Where**: L-MAT-04, L-MAT-05; gap-study B2; `phase4-literature.md` Part 8 item 12;
  `product-requirements-foil.md` Part 4 item 13; `gap-open-data-codes.md` 8.
- **Today**: parameters must be entered; demo parameters are synthetic; no law by alloy group.
- **Closes it**: a table or data set of strength against reduction beyond 90 %. Table or data set.
- **Terms**: EN "work hardening cold rolling reduction tensile strength AA8011 OR AA8079 OR AA1235
  foil stock"; "work softening Al-Fe alloy cold rolling large strain". DE "Verfestigungskurve
  Aluminium Folienvormaterial Kaltwalzgrad". ZH "8011 OR 1235 OR 8079 铝箔 冷轧 加工硬化 曲线 抗拉强度
  加工率"; "加工软化 铝箔". JA "アルミニウム箔地 加工硬化 圧下率 加工軟化". RU "наклеп алюминиевая фольга
  степень деформации".
- **Seeds**: TM-LB2, TM-LB3, TM-LB7, P4-POO11, E10.

### G-MAT-03 (rank 23). Flow-stress laws for the strip alloys

- **Missing**: flow-stress laws at cold-rolling strain for 3104, 3003, 3105, 5052, 5182 and the
  4xxx liners.
- **Where**: `product-requirements-strip.md` "Looked for and not found".
- **Today**: entered values.
- **Closes it**: fitted laws from plane-strain compression or rolling. Fitted law.
- **Terms**: EN "flow stress AA3104 OR AA5182 OR AA3003 cold rolling large strain constitutive";
  ZH "3104 铝合金 冷轧 变形抗力 模型". JA "アルミニウム 冷間圧延 変形抵抗 数式". DE "Fließkurve
  AA3104 Kaltwalzen". RU "сопротивление деформации алюминиевых сплавов холодная прокатка".
- **Seeds**: PQS-WIN99, PQS-VHA02, P4-POO11, AS-YSA75.

### G-MAT-04 (rank 24). Softening of a hard coil: time and temperature limit per alloy

- **Missing**: a time-temperature limit (or recovery kinetics) for H18 and H19 foil alloys between
  60 and 200 °C.
- **Where**: L-MAT-10, L-MAT-11; gap-study B7.
- **Today**: a rule check against published onsets and one 90 °C statement.
- **Closes it**: isothermal softening curves of cold-rolled 1xxx and 8xxx. Table or fitted
  kinetics.
- **Terms**: EN "recovery kinetics cold rolled AA1235 OR AA8011 OR AA1050 low temperature
  softening"; "battery aluminium foil elongation storage temperature". ZH "电池铝箔 回复 软化 温度
  时间 抗拉强度". JA "アルミニウム箔 回復 軟化 低温". DE "Erholung kaltgewalztes Aluminium
  Entfestigung". RU "возврат холоднокатаный алюминий разупрочнение".
- **Seeds**: PT-T32, TM-LB7, BF-S (battery foil 90 °C statement), TM-LB2.

### G-MAT-05 (rank 25). Toughness and break behaviour of hard thin foil

- **Missing**: fracture toughness or tear resistance of as-rolled foil, and break rate against
  gauge, tension, speed or coil phase.
- **Where**: `what-else-to-simulate.md` Part 10; `phase4-literature.md` Part 8 item 9;
  `thin-foil-lowest-gauge.md` Part 6.
- **Today**: tension as a share of yield; no break model.
- **Closes it**: measured toughness of H18 foil; a plant study of breaks. Table.
- **Terms**: EN "fracture toughness thin aluminium foil essential work of fracture H18"; "strip
  break foil rolling statistics". ZH "铝箔 断带 原因 统计"; JA "箔圧延 破断". DE "Bandriss
  Folienwalzen". RU "обрыв полосы прокатка фольги".
- **Seeds**: WE-KAO, WE-CHE19, WE-CHE20, WE-GHO04 (10.1115/1.1645877).

## C. Thermal and coolant

### G-TH-01 (rank 6). Spray heat-transfer coefficient for kerosene on a work roll

- **Missing**: an absolute measured coefficient (or a correlation with flow, pressure and roll
  temperature of 40 to 100 °C) for kerosene or another neat rolling oil sprayed on a rotating
  roll.
- **Where**: L-HEAT-02, L-HEAT-03, L-HEAT-15; `spray-nozzles.md` 5;
  `gap-thermal-material-dynamics.md` 7 and 8 item 3; `gap-open-data-codes.md` 8; gap-study A5.
- **Today**: an input; a simulated 2.5 to 4.3 kW/m²K on another basis is the only comparison.
- **Closes it**: measured oil-spray coefficients, absolute, with footprint basis. Table or fitted
  law.
- **Terms**: EN "spray cooling heat transfer coefficient oil OR kerosene work roll cold rolling
  aluminium"; "flat fan nozzle oil jet impingement heat transfer rotating cylinder". DE
  "Wärmeübergangskoeffizient Walzenkühlung Walzöl Flachstrahldüse". ZH "轧辊冷却 煤油 换热系数 喷嘴
  铝冷轧". JA "ロール冷却 熱伝達係数 圧延油 スプレー". RU "коэффициент теплоотдачи охлаждение валков
  масло".
- **Seeds**: SN13 = TM-LA15 (slides), TM-LA16 (10.1108/ilt-02-2013-0016), SN14
  (10.13374/j.issn2095-9389.2015.08.018), SN15 (10.13374/j.issn1001-053x.2005.04.023), SN16.

### G-TH-02 (rank 7). Thermal crown build-up, measured

- **Missing**: measured work-roll thermal crown (or roll temperature profile) against time after a
  start on an aluminium cold or foil mill, with time constants.
- **Where**: `phase4-literature.md` Part 8 item 7; `transitions-models-and-open-data.md` Part 8
  item 10; `process-temperatures.md` 7; `gap-thermal-material-dynamics.md` 7; L-HEAT-09; gap-study
  G8, A6.
- **Today**: the model's own three time scales; a plant value of about 20 s is not explained.
- **Closes it**: a measured crown-against-time curve with mill data. Benchmark case.
- **Terms**: EN "work roll thermal crown aluminium cold rolling measured transient time constant";
  "thermal camber foil mill". DE "thermische Balligkeit Arbeitswalze Aluminium Kaltwalzen
  instationär". ZH "铝箔轧机 工作辊 热凸度 瞬态 实测"; "铝冷轧 热辊型". JA "サーマルクラウン アルミニウム
  冷間圧延 箔圧延". RU "тепловой профиль рабочих валков холодная прокатка алюминия".
- **Seeds**: TM-LA9 (Davies, Sivilotti, Tulett 1975), TM-LA13, TM-LA10
  (10.9746/sicetr.48.193), TM-LA36, SN14.

### G-TH-03 (rank 15). Heat partition and interface conductance

- **Missing**: the share of roll-gap heat going to strip and roll at sheet gauge, and a measured
  roll-strip interface conductance for cold aluminium rolling with a thin oil.
- **Where**: L-HEAT-02, L-HEAT-04; `phase1-equations.md` 5; gap-study A3;
  `gap-thermal-material-dynamics.md` 8 item 4.
- **Today**: an input; a reduced computed option without an asperity term.
- **Closes it**: measured or inverse-fitted conductance, or a heat balance on a mill. Table.
- **Terms**: EN "interface heat transfer coefficient cold rolling aluminium roll strip"; "heat
  partition roll bite cold rolling". DE "Wärmeübergang Walzspalt Kaltwalzen". ZH "铝箔轧制 热量分配
  轧辊 带材"; "冷轧 界面换热系数". JA "冷間圧延 ロールバイト 熱伝達". RU "теплообмен очаг деформации
  холодная прокатка".
- **Seeds**: E12, E14 (Tseng), TM heat-partition paper on cje.ustb.edu.cn (PT §7), SN15.

### G-TH-04 (rank 26). Footprint profile of a flat-fan nozzle with oil

- **Missing**: a measured transverse flux or impact profile of a flat-fan nozzle, and the change
  of spray angle with oil viscosity, in numbers.
- **Where**: L-HEAT-13, L-HEAT-14; `spray-nozzles.md` 5.
- **Today**: flat-topped footprint by default; a parabola as an option.
- **Closes it**: measured distribution curves. Table or fitted profile.
- **Terms**: EN "flat fan nozzle liquid distribution profile impact pressure measured"; "spray
  angle viscosity flat fan". DE "Flachstrahldüse Flüssigkeitsverteilung Spritzbild". ZH "扇形喷嘴
  流量分布 冲击力分布". JA "フラットスプレーノズル 流量分布". RU "плоскофакельная форсунка
  распределение".
- **Seeds**: SN2, SN8, SN13, SN38.

### G-TH-05 (rank 27). Roll and strip temperatures on a foil mill; blocked-nozzle band

- **Missing**: measured work-roll surface or bulk temperature and cross-width strip temperature on
  a foil mill, and a quantified blocked-nozzle case.
- **Where**: `process-temperatures.md` 7; `spray-nozzles.md` 5; `gap-open-data-codes.md` 8.
- **Today**: model values only.
- **Closes it**: a measured profile with conditions. Benchmark case.
- **Terms**: EN "work roll surface temperature measurement aluminium foil mill"; "strip temperature
  profile foil rolling infrared". ZH "铝箔轧机 轧辊温度 测量"; DE "Walzentemperatur Messung
  Folienwalzwerk". JA "箔圧延 ロール温度 測定". RU "температура валков прокатка фольги".
- **Seeds**: PT-T3, PT-T17 = SN15, TM-LA36, the two titles of the Japanese maker's reports named
  in `aluminium-friction-speed-data.md` 5.

### G-TH-06 (rank 28). Cooling of a foil coil

- **Missing**: coil cooling curves and the radial conductivity of an oil-wet foil coil.
- **Where**: `gap-thermal-material-dynamics.md` 7; L-COIL-07; gap-study A8.
- **Today**: an upper-bound estimate from a gap in series.
- **Closes it**: measured radial conductivity of aluminium coils. Table or model.
- **Terms**: EN "effective radial thermal conductivity aluminium coil"; "coil cooling aluminium
  foil". ZH "铝卷 径向导热系数". DE "radiale Wärmeleitfähigkeit Bund Aluminium". JA "コイル 半径方向
  熱伝導率". RU "радиальная теплопроводность рулона".
- **Seeds**: TM (A8 sources), PT-T32.

## D. Shape, stack and winding

### G-SH-01 (rank 12). Stack law and lap friction of wound aluminium foil

- **Missing**: the radial stack modulus (Pfeiffer constants or equivalent) of oily aluminium foil
  laps, the friction between laps, and measured ridge build-up or interlayer pressure in a coil.
- **Where**: L-COIL-09, L-COIL-01, L-COIL-03; `gap-shape-stack-winding.md` 7;
  `what-else-to-simulate.md` Part 10; `gap-open-data-codes.md` 8; gap-study G9.
- **Today**: an entered stack law; film data and steel thresholds stand in.
- **Closes it**: stack compression tests on aluminium foil or strip. Table or fitted law.
- **Terms**: EN "radial modulus stack compression aluminium foil OR strip coil winding"; "coil
  interlayer pressure aluminium strip". DE "Wickelspannung Radialmodul Aluminiumband Bund". ZH
  "铝箔 卷取 层间压力 径向弹性模量"; JA "コイル 巻取り 層間圧力 半径方向ヤング率 アルミニウム". RU
  "радиальный модуль рулона намотка".
- **Seeds**: SS-S44 to SS-S47, SS-S49 (10.1299/jamdsm.4.214), Hakiel 1987.

### G-SH-02 (rank 16). Transfer of a narrow roll stripe at foil gauge

- **Missing**: a computed or measured transfer of a narrow roll bump to the strip at foil gauge,
  and the size of the exit-tension feedback for a narrow band.
- **Where**: L-SHAPE-02, L-SHAPE-19; `gap-shape-stack-winding.md` 7;
  `phase3-roll-stack-and-closed-gap.md` Part 4; gap-study G3.
- **Today**: three feedback levels reported side by side.
- **Closes it**: a model or measurement of local shape defects from local roll profile. Model with
  range or benchmark case.
- **Terms**: EN "local shape defect ridge buckle cold rolling roll profile local thermal crown
  transfer"; "high-order flatness defect foil". DE "lokaler Planheitsfehler Kaltwalzen". ZH "局部
  板形缺陷 起筋 铝箔 冷轧". JA "局部伸び 形状不良 冷間圧延". RU "локальные дефекты плоскостности
  холодная прокатка".
- **Seeds**: P3-ZHA23 (10.3390/app13116781), P3-WAN14 (10.1002/srin.201400048), SS-S24,
  P3-OGA91.

### G-SH-03 (rank 29). Validated shape model and bender influence for a foil mill

- **Missing**: a roll-stack or shape model for closed-gap aluminium foil rolling checked against a
  measured profile or flatness; bender influence functions of a foil mill.
- **Where**: `gap-shape-stack-winding.md` 7; `phase3-roll-stack-and-closed-gap.md` Part 4;
  gap-study G1.
- **Today**: the slit-beam stack checked against one computed foil case.
- **Closes it**: benchmark case.
- **Terms**: EN "aluminium foil rolling flatness model profile measurement validation"; "foil mill
  flatness control mathematical model". ZH "铝箔轧机 板形 模型 辊系 弹性变形". JA "箔圧延 形状制御
  モデル". DE "Planheitsmodell Folienwalzwerk". RU "плоскостность прокатка фольги модель".
- **Seeds**: SS-S24, P3-MAS83, P3-IHI09, P3-JIA11.

### G-SH-04 (rank 30). Air film and nip in foil winding

- **Missing**: measured entrained air in aluminium foil winding at mill speed, a nip (ironing
  roll) film formula and a traction coefficient for oily foil.
- **Where**: L-COIL-10, L-COIL-12; `gap-shape-stack-winding.md` 7; gap-study G10.
- **Today**: two bounds (all air expelled, none).
- **Closes it**: a nip air-film model with tests on metal foil. Model.
- **Terms**: EN "air entrainment winding nip roller model film thickness"; "wound roll air film
  aluminium foil". JA "巻取り 空気巻き込み ニップ". DE "Lufteinzug Wickeln Anpresswalze". ZH "卷取
  空气夹带 压辊".
- **Seeds**: SS-S49, SS-S46, Good and Roisum (book, not read).

### G-SH-05 (rank 31). Tension lines in battery foil

- **Missing**: a physical model of tension lines.
- **Where**: L-COIL-06; `gap-shape-stack-winding.md` 7; gap-study G12.
- **Today**: a rule set; one candidate pitch for comparison.
- **Closes it**: a paper on wrinkles or lines in thin metal foil under tension in winding.
- **Terms**: EN "tension lines aluminium foil"; "wrinkling thin metal foil under tension roller".
  ZH "电池铝箔 张力线 起皱". JA "アルミニウム箔 しわ 張力".
- **Seeds**: SS-S55, BF-S sources on tension lines.

### G-SH-06 (rank 32). Roll grinding: cambers, marks and wear in numbers

- **Missing**: ground camber tables for foil mills, amplitudes of feed lines and grinder chatter
  on foil rolls, measured wear profiles and roughness decay of foil work rolls.
- **Where**: `roll-grinding.md` 4.4, 5, 10; L-GRIND-01, L-GRIND-05; `what-else-to-simulate.md`
  Part 10.
- **Today**: printed grinder settings from patents; no wear model.
- **Closes it**: measured roll profiles or roughness against tonnage. Table or data set.
- **Terms**: EN "work roll roughness decay cold rolling aluminium wear"; "roll grinding chatter
  marks foil roll amplitude"; "roll camber aluminium foil mill". DE "Walzenschliff Balligkeit
  Folienwalzwerk"; "Rattermarken Walzenschleifen". ZH "铝箔轧辊 磨削 凸度"; "轧辊 粗糙度 衰减".
  JA "ロール研削 クラウン 箔圧延". RU "шлифовка валков профилировка фольгопрокатный стан".
- **Seeds**: RG1 to RG5, RG20, WE-STR17, RG50.

## E. Transitions and dynamics

### G-DY-01 (rank 10). Chatter on an aluminium foil or cold mill

- **Missing**: a chatter study on an aluminium foil mill (frequency, critical speed, mechanism),
  and third-octave threshold speeds for aluminium strip.
- **Where**: `gap-thermal-material-dynamics.md` 7; `product-requirements-strip.md` "Looked for and
  not found"; `gap-open-data-codes.md` 8; L-DYN-01, L-DYN-02.
- **Today**: a linear screen with a heuristic roll-gap damping; a steel benchmark.
- **Closes it**: measured chatter events on aluminium with mill data. Benchmark case or data set.
- **Terms**: EN "chatter aluminium foil mill"; "third octave chatter aluminium cold rolling
  critical speed". DE "Rattern Aluminium Kaltwalzwerk Folienwalzwerk". ZH "铝箔轧机 振动 颤振";
  "铝冷轧机 垂直振动 临界速度". JA "チャタリング アルミニウム 冷間圧延 箔". RU "вибрации стана
  холодной прокатки алюминия".
- **Seeds**: TM-LC7 (10.2355/isijinternational.52.2245), TM-LC5, TM-LC9, TM-LC6, Tamiya 1980
  (cited only).

### G-DY-02 (rank 13). Gauge, tension and force through a ramp; off-gauge lengths

- **Missing**: measured gauge, tension or force of a foil or aluminium cold mill through
  acceleration and deceleration, and head and tail off-gauge lengths on a single-stand mill.
- **Where**: `phase4-literature.md` Part 8 items 4, 5, 6, 8; `transitions-models-and-open-data.md`
  Part 8 items 7, 9; gap-study TR-7, TR-8.
- **Today**: models built against equations only; TR-7 and TR-8 not built.
- **Closes it**: a published record or a data set through a ramp. Data set or benchmark case.
- **Terms**: EN "acceleration deceleration thickness deviation cold rolling compensation";
  "off-gauge length reversing cold mill head tail". DE "Beschleunigungsphase Dickenabweichung
  Kaltwalzen". ZH "铝箔轧机 升速 降速 厚度 补偿"; "头尾 厚度超差 长度". JA "加減速 板厚変動 冷間圧延".
  RU "разгон торможение разнотолщинность холодная прокатка".
- **Seeds**: P4-ABB09, TR-KUC, TR-SPT15, TR-BOE20.

### G-DY-03 (rank 33). Threading and tail-out mechanics

- **Missing**: models or measurements of threading, first wraps, tail pinching and fold-over for
  cold strip or foil.
- **Where**: `transitions-models-and-open-data.md` Part 8 items 7 and 8; gap-study TR-TAIL.
- **Today**: not built.
- **Closes it**: model with stated range.
- **Terms**: EN "tail-out cold rolling model"; "threading cold mill strip head tension build-up".
  DE "Ausfädeln Kaltwalzen Bandende". ZH "甩尾 冷轧"; JA "尻抜け 通板 冷間圧延". RU "выпуск заднего
  конца полосы".
- **Seeds**: TR-SPT15, TR-COL89, TR-US580.

### G-DY-04 (rank 34). Oil-film bearing and speed compensation coefficients

- **Missing**: coefficients of the backup-roll bearing oil-film compensation on a cold mill.
- **Where**: `transitions-models-and-open-data.md` Part 8 item 6.
- **Today**: not modelled.
- **Closes it**: fitted law.
- **Terms**: EN "oil film bearing thickness compensation rolling speed roll force model". ZH "油膜
  厚度补偿 模型 冷轧". JA "油膜補償 圧延". DE "Ölfilmlager Kompensation Walzgeschwindigkeit". RU
  "компенсация всплытия подшипников жидкостного трения".
- **Seeds**: P4-ABB09, TR-KUC.

## F. Surface, pinholes and pack rolling

### G-SF-01 (rank 8). Pinholes against gauge, particles and settings

- **Missing**: a table or model of pinhole count against gauge for a given stock (particle size,
  filtration grade), or against speed, tension or matt-side roughness.
- **Where**: gap-study B5; `product-requirements-foil.md` Part 4 item 12;
  `what-else-to-simulate.md` Part 10; `thin-foil-lowest-gauge.md` 3.3 and Part 6;
  `phase4-literature.md` Part 8 item 11.
- **Today**: the acceptance limit of the product standard only.
- **Closes it**: counts against gauge with the stock described. Table or model.
- **Terms**: EN "pinhole aluminium foil gauge intermetallic particle size"; "pinhole formation
  mechanism foil rolling". DE "Porigkeit Aluminiumfolie Dicke". ZH "铝箔 针孔 厚度 关系 数量";
  "双零箔 针孔 第二相". JA "アルミニウム箔 ピンホール 厚さ 金属間化合物". RU "пористость алюминиевой
  фольги толщина".
- **Seeds**: TM-LB15 (10.3390/coatings15040472), TM-LB16, PQF-SHEN18, BT-S40, WE-PAK19, WE-ZUO08,
  WE-MAT91.

### G-SF-02 (rank 9, with G-RG-04). Matt-side roughness in pack rolling

- **Missing**: a relation of matt-side roughness to gauge, reduction, grain size or interface oil.
- **Where**: gap-study BT-G14; `thin-foil-lowest-gauge.md` 3.4.
- **Today**: nothing.
- **Closes it**: measured matt roughness against reduction or gauge; a model of free-surface
  roughening. Table or model.
- **Terms**: EN "matt surface aluminium foil pack rolling roughness"; "free surface roughening
  thin foil grain". ZH "铝箔 暗面 粗糙度 合卷". JA "アルミニウム箔 マット面 粗さ". DE "matte Seite
  Aluminiumfolie Rauheit".
- **Seeds**: BT-S40, PQF-SHEN18, TF-EP136.

### G-SF-03 (rank 35). Roughness transfer and surface generation

- **Missing**: roughness transfer ratios for aluminium against film ratio and reduction; gloss
  against roll roughness, speed and viscosity; an onset criterion for herringbone.
- **Where**: gap-study BT-G9, BT-G10; `gap-bite-tribology.md` 7; `phase4-literature.md` Part 8
  item 11; `what-else-to-simulate.md` Part 10; L-FRIC-06.
- **Today**: screens on the film ratio.
- **Closes it**: fitted regressions with range. Fitted law.
- **Terms**: EN "roughness transfer cold rolling aluminium"; "surface brightness oil pits aluminium
  cold rolling"; "herringbone defect aluminium rolling". DE "Rauheitsübertragung Kaltwalzen
  Aluminium". ZH "铝箔 表面 光泽度 轧辊粗糙度"; "人字纹 铝". JA "ヘリングボーン 圧延 アルミニウム";
  "オイルピット". RU "перенос шероховатости холодная прокатка".
- **Seeds**: WE-KOM96, BT-S28, AS-DOM82, PQS-VT.

### G-SF-04 (rank 36). Roll coating, pick-up, fines and smudge

- **Missing**: a quantitative model of transfer-layer growth, fines or smudge.
- **Where**: gap-study BT-G11; `gap-bite-tribology.md` 7; L-FRIC-08; L-GRIND-05.
- **Today**: literature statements only.
- **Closes it**: measured coating or fines against rolled length. Table.
- **Terms**: EN "roll coating aluminium cold rolling transfer layer"; "wear debris fines aluminium
  rolling oil". ZH "铝粉 轧制油 冷轧". JA "ロールコーティング アルミニウム 圧延". DE "Walzenbelag
  Aluminium Kaltwalzen".
- **Seeds**: BT-S28, PQS-LE04, PQS-BUY06.

### G-SF-05 (rank 37). Oil removal in annealing; separating and slitting

- **Missing**: a model of oil removal from a coil in annealing, wettability against residual oil,
  and numbers for separating or slitting foil.
- **Where**: `what-else-to-simulate.md` Part 10; `phase4-literature.md` Part 8 item 11;
  `gap-shape-stack-winding.md` 7; `thin-foil-lowest-gauge.md` Part 6; gap-study G14.
- **Today**: not built.
- **Closes it**: model or table.
- **Terms**: EN "aluminium foil annealing rolling oil removal wettability"; "degreasing annealing
  foil coil". ZH "铝箔 退火 除油 润湿性 达因". JA "アルミニウム箔 焼鈍 脱脂 ぬれ性". DE "Entfetten
  Glühen Aluminiumfolie Benetzbarkeit".
- **Seeds**: SS-S74, T1 (CN112934967B), WE (annealing sources).

## G. Measurement and control

### G-MC-01 (rank 38). Zone influence and valve timing in flatness control

- **Missing**: published spray-zone influence functions for aluminium mills and minimum valve
  on and off times of a flatness controller.
- **Where**: `gap-shape-stack-winding.md` 7; `spray-nozzles.md` 5;
  `phase3-roll-stack-and-closed-gap.md` Part 4; gap-study A5, A6.
- **Today**: an emulated step test.
- **Closes it**: identified zone responses. Table or model.
- **Terms**: EN "spray cooling zone influence function flatness control aluminium cold rolling";
  "selective roll cooling flatness model identification". DE "Zonenkühlung Planheitsregelung
  Einflussfunktion". ZH "分段冷却 板形控制 铝箔 影响函数". JA "ゾーンクーラント 形状制御 アルミニウム".
  RU "зонное охлаждение регулирование плоскостности".
- **Seeds**: TM-LA9, TM-LA10, TM-LA30, Tucker 2006 (Lechler, excerpt).

### G-MC-02 (rank 18). A published foil pass schedule with forces and tensions; set-up models

- **Missing**: a pass-schedule calculation or optimiser for an aluminium foil mill with method,
  and a schedule with tensions, forces or powers per pass.
- **Where**: `phase4-literature.md` Part 8 items 1, 2, 3, 15; `product-requirements-foil.md` Part 4
  item 9.
- **Today**: the recipe is checked against gauges and anneals only.
- **Closes it**: a paper with a schedule table. Benchmark case.
- **Terms**: EN "aluminium foil rolling pass schedule optimization"; "foil mill setup model rolling
  force tension speed". DE "Stichplan Folienwalzen Optimierung". ZH "铝箔轧制 道次 规程 优化 轧制力
  张力"; JA "箔圧延 パススケジュール". RU "режим обжатий прокатка алюминиевой фольги".
- **Seeds**: TM-LA36, P4-ABB09, P4-MUR04, P4-WAN10, P4-CHE14.

## H. Open data sets and codes

### G-OD-01 (rank 2). Open coil log of an aluminium cold or foil mill

- **Missing**: an open time series (speed, force, tensions, gauge) of an aluminium cold or foil
  mill, with ramps kept; and what the two known sets (OD-D1, OD-D2) and TR-RAL really hold.
- **Where**: `gap-open-data-codes.md` 8; `transitions-models-and-open-data.md` Part 8 items 1 and
  2; `what-else-to-simulate.md` Part 10.
- **Today**: replay is built for an entered log; nothing public to run.
- **Closes it**: a data set with licence and documented columns. Data set.
- **Terms**: EN "cold rolling mill dataset", "rolling mill process data time series", "aluminium
  strip cold rolling dataset", "foil rolling data". DE "Kaltwalzwerk Datensatz Prozessdaten". ZH
  "冷轧 数据集"; "铝带 轧制 数据". JA "冷間圧延 データセット". RU "набор данных стан холодной
  прокатки".
- **Seeds**: OD-D1 (10.5281/zenodo.10685675), OD-D2 (10.5281/zenodo.8085933), TR-RAL
  (10.21227/6gd8-2s52).

### G-OD-02 (rank 17). Open shapemeter, roll-temperature, vibration and surface-image data

- **Missing**: open data with flatness channels, roll temperatures or coolant zone states,
  vibration of an aluminium mill, or images of aluminium strip and foil defects.
- **Where**: `gap-open-data-codes.md` 8.
- **Today**: nothing to compare the flatness chain or the chatter screen with.
- **Closes it**: data set.
- **Terms**: EN "flatness data cold rolling dataset shapemeter"; "rolling mill vibration dataset
  chatter"; "aluminium strip surface defect dataset". ZH "板形 数据集"; "铝带 表面缺陷 数据集".
- **Seeds**: OD (section 1 list), the 20-high chatter set named there.

### G-OD-03 (rank 39). Open-source rolling codes and open alloy property data

- **Missing**: an open-source flat-strip cold-rolling simulator, foil roll-gap solver, roll-stack
  or wound-roll code; an open, tabulated flow-curve data base for 1xxx and 8xxx alloys.
- **Where**: `gap-open-data-codes.md` 8; `transitions-models-and-open-data.md` Part 8 item 3;
  `gap-thermal-material-dynamics.md` 7.
- **Today**: the tool's own code only.
- **Closes it**: a repository with a licence; a property data base that is really open.
- **Terms**: EN "cold rolling simulation open source code", "rolling model software Zenodo",
  "aluminium alloy flow curve database open".
- **Seeds**: OD (sections 3 and 4).

---

## Gaps found and not searched in this pass

| Gap | Where | Why not searched |
|---|---|---|
| Product standards not opened (EN 541 tables, EN 485-4, EN 683-2, GB/T 22648, YS/T 846 tables, EN 16773, GB/T 22649, JIS H 4170) | `product-requirements-foil.md` Part 4 items 1 to 5; `product-requirements-strip.md` | Standards are sold documents; research data bases do not hold them |
| Dead-fold, earing, cupping, burst and lid-curl links to a rolling setting | `product-requirements-foil.md` Part 4 items 7, 8, 11 | Product tests after rolling; small effect on what the tool says about a pass |
| QFD or House of Quality with data-based strengths; digital twin or inverse schedule design | `phase4-literature.md` Part 8 items 13, 14 | Framing, not a model input |
| Oil-mist concentration limits tied to a rolling parameter | `gap-thermal-material-dynamics.md` 7; L-HEAT-11 | Safety rule; the tool has a rule check and wants no model |
| Tonnage of 4.0 to 4.5 µm foil, of capacitor, carton or cigarette foil | `thin-foil-lowest-gauge.md` Part 6; `thin-foil-4-to-8-micron.md` Part 5 | Market figures |
| Elastic modulus of thin foil against temperature; anisotropy of the plane-strain factor (B4) | `gap-thermal-material-dynamics.md` 7; L-MAT-06 | Small effect (the register gives -12 % to +1 %) |
| Lacquer adhesion, residual carbon on litho strip, conductivity against cold work of 1xxx strip, sag limits of fin stock | `product-requirements-strip.md` | Strip products are not the lead product; downstream of rolling |
