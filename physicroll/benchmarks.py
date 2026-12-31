"""Published benchmark cases beside the project's own numbers (SI, standard library only).

Status: ``SOFTWARE_COMPARISON_WITH_PUBLISHED_VALUES_NOT_PHYSICAL_VALIDATION``. This module runs
the project's existing solvers (``foil_bite.solve_mattress_bite``,
``strip_shape.narrow_band_buckling_stress_pa``, ``chatter``) on published cases and prints the
result beside the published value. It changes no solver and feeds nothing into ``diagnose()``
or the HTML report. Sources: Appendix A of ``docs/simulation-coverage-gaps.md`` and the gap
reports in ``docs/research/band-screening-2026-11/``; read tags are copied with every number
(FT full text, EX extract, AB abstract, [D] derived, [run] model run here).

How a discrepancy is recorded (rule for this and all later phases)
-----------------------------------------------------------------
A benchmark keeps three things apart, never merged:

1. ``project_value``: computed now by calling the solver.
2. ``recorded_project_value``: a literal in this module with the date and commit it was taken
   at. A test asserts ``project_value == recorded_project_value`` to 1e-6 relative. This is
   SOFTWARE verification: it fails loudly when a later change moves the number; the fix is to
   re-record deliberately (new literal, new date, a line in section 13 of
   ``docs/band-diagnosis.md``), never to loosen the tolerance.
3. ``verdict`` against the published reference, one of ``VERDICTS``. ``agreement_band`` is
   ``(0.9, 1.1)`` on the ratio project / reference for every case [D, analyst choice]: a
   published model-to-model value read from a paper is not expected to be met closer than
   10 %. ``RECORDED_DISCREPANCY`` means the project value lies outside the band; a test that
   passes on it records the gap, it does not say the physics is right.
   ``REFERENCE_NOT_GRID_INDEPENDENT`` [SPEC18 G'5] means the published value comes from a
   calculation whose result depends on a numerical detail the source does not state; the ratio
   is recorded and not judged.

A row (quantity) carries its own ``row_verdict``: by default the case verdict, or
``NO_REFERENCE_VALUE`` when it has no published value; a case may set a row's verdict
explicitly (one of ``VERDICTS``). A cross-check number that is not a published value goes into
the row label, never into ``reference_value``. Each pin carries the date and commit it was
taken at (``recorded_on``).

Formulas [BT-S1 FT, Fleck, Johnson, Mear & Zhang 1992, as restated in gap-bite-tribology.md
section 2.1]::

    W_bar = W * E_R* / (R * Y_s^2)                                  (dimensionless load)
    h_0c  = 12 * R * r^0.5 * mu^1.24 * (Y_s / E_R*)^0.76            (eq. 29)

W roll load per unit width [N/m], E_R* = E/(1 - nu^2) roll plane-strain modulus [Pa], R
undeformed roll radius [m], Y_s plane-strain yield stress of the strip [Pa], r reduction
fraction, mu Coulomb friction, h_0c entry gauge [m] below which a neutral (no-slip) zone
appears (regime I/II boundary of BT-S1).

Input conversions for the mattress solver [D]: it takes a uniaxial flow stress, so
``Y = Y_s*sqrt(3)/2``; it takes a Young's modulus and forms E/(1 - nu^2), so
``E = E_R*(1 - 0.3^2)`` with nu = 0.3 returns E_R* exactly (nu itself is not a BT-S1 input).

Steel chatter case ``TM-LC7`` [E9 FT = Niroomand, Forouzan & Salimi 2015, Tables 1, 3, 4, 5,
transcribed in docs/research/band-screening-2026-11/phase1-equations.md section 6.1]: the
paper's stand structure (two masses per half stack, its eqs (3.13), (3.14)) is the structure of
``chatter.py`` and maps exactly; its process model does not. The case is therefore a
comparison of the paper's structure with the project's own bite under the paper's flattening
assumption, with three stated substitutions (``TM_LC7_SUBSTITUTIONS``), not a re-run of the
paper's model. The equivalent Coulomb coefficient of substitution 2 is the fixed point
[D, SPEC18]::

    mu <- m*k*width*L/F          (same mean friction stress m*k as the friction factor m)

started at 0.025, tolerance 1e-9, at most 50 bite derivations (``equivalent_coulomb_friction``).
The paper's process equations (3.1)-(3.9) are NOT coded (transcribed from a page image at screen
resolution, one flagged as doubtful). The speed comparison is indicative only: it rests on one
of two readings of the reference speed and on the bite damping heuristic of ``chatter.py``.

NOT done here: no figure is digitised; no reference value outside Appendix A of the study, the
reports' own run notes and the research note phase1-equations.md is added; the mattress model is
not tuned towards any reference; no chatter mill parameter is invented.
"""
import argparse
import functools
import json
import math
import sys

from . import boe20_data as boe20
from . import chatter
from .foil_bite import solve_mattress_bite
from .strip_shape import narrow_band_buckling_stress_pa

STATUS = 'SOFTWARE_COMPARISON_WITH_PUBLISHED_VALUES_NOT_PHYSICAL_VALIDATION'
AGREEMENT_BAND = (0.9, 1.1)   # ratio project / reference [D, analyst choice, SPEC17]
VERDICTS = ('RECORDED_DISCREPANCY', 'WITHIN_AGREEMENT_BAND', 'INDICATIVE_ASSUMED_INPUTS',
            'REFERENCE_READ_BY_EYE', 'REFERENCE_ONLY_INPUTS_NOT_RECORDED', 'CONSISTENT_REGIME',
            'REFERENCE_NOT_GRID_INDEPENDENT')
# Row-level verdict of a quantity with no published value: project value recorded only.
NO_REFERENCE_VALUE = 'NO_REFERENCE_VALUE'
REFERENCE_KINDS = ('MODEL_OUTPUT', 'MEASUREMENT', 'PUBLISHED_FORMULA', 'FIGURE_READ_BY_EYE')
CASE_IDS = ('BT-V1', 'BT-V2-R89', 'BT-V2-R135', 'BT-V3-FIG1-140UM', 'BT-V3-EQ29',
            'SS-V2', 'SS-V3', 'TM-LC7', 'BT-V1-HS', 'BT-V2-R89-HS', 'BT-V2-R135-HS',
            'BT-V3-FIG1-140UM-HS', 'BT-V3-EQ29-HS', 'BT-X29-LOAD-EXPONENT-HS',
            'BT-G3-FILM-E6-T42', 'BT-V4-FILM', 'A9-PRESSURE-LAWS-KEROSINE',
            'BT-G3-CRUSHING-LAWS', 'BT-V2-FRICTION-HS', 'TM-LA19-HEAT-SPLIT',
            'TM-LA8-SPRAY-FIT', 'SS-V8-LOOP', 'A6-ZONE-TIME-CONSTANT',
            'SS-V2-LOCAL-PLATE', 'SS-V2-WIDE-STRIP', 'SS-V3-WIDE-STRIP', 'SS-V14',
            'BT-G13-SPEED-EFFECT', 'P3-JIA11-T2-KISS', 'P3-MAS83-F17-KISS',
            'TR-BOE20-5B', 'TR-BOE20-10B', 'TR-BOE20-6', 'TR-BOE20-11',
            # SPEC29 package 7 (A1): reference records, not benchmarks the tool is held to
            'L2-WAN97-P1', 'L2-WAN97-P2', 'L2-WAN97-P3')
RECORDED_ON = '2026-11-19, commit 8f10cbe'
RECORDED_ON_COUNCIL = '2026-12-29, council review, finding 8'
RECORDED_ON_SPEC29_A12 = '2026-12-30, SPEC29 amendment A12 (the foil examples recomputed)'
RECORDED_ON_SPEC18_P1 = '2026-11-20, on commit dc1145a (SPEC18 package 1)'
RECORDED_ON_SPEC18_P4 = '2026-11-20, on commit ec2d7b4 (SPEC18 package 4)'
RECORDED_ON_SPEC18_P5 = '2026-11-20, on commit 624f8e9 (SPEC18 package 5)'
RECORDED_ON_SPEC18_P6 = '2026-11-20, on commit f494de6 (SPEC18 package 6)'
RECORDED_ON_SPEC18_P7 = '2026-11-20, on commit a8160ae (SPEC18 package 7)'
RECORDED_ON_SPEC18_P9 = '2026-11-20, on commit 42bd9c3 (SPEC18 package 9)'
RECORDED_ON_SPEC19_P4 = '2026-11-20, on commit b4248c6 (SPEC19 package 4)'
RECORDED_ON_SPEC19_P5 = '2026-11-20, on commit c73b7f5 (SPEC19 package 5)'
RECORDED_ON_SPEC19_P6 = '2026-11-20, on commit 4eddda0 (SPEC19 package 6)'
RECORDED_ON_SPEC23_P5 = '2026-11-22, on commit 4d0ba4e (SPEC23 package 5)'
RECORDED_ON_SPEC25_P1 = '2026-11-26, on commit f211be1 (SPEC25 package 1)'
RECORDED_ON_SPEC29_P7 = '2026-12-06, on commit ad0f890 (SPEC29 package 7)'
REL_TOL = 1e-6                # software pin, relative
# SPEC25 L21: with every sentence that uses the steel pilot-mill cases TR-BOE20-*
OTHER_METAL_CLAUSE = 'this shows the form of the law, not its size for aluminium foil'

# ---------------------------------------------------------------- published inputs
# BT-S1 FT (Fleck et al. 1992, p.128, Fig. 9; Figs 1, 4, eq. 29): R 89 mm, Y_s 230 MPa
# (plane strain), E_R* 230 GPa, mu 0.03.
FLECK_RADIUS_M = 0.089
FLECK_YS_PA = 230e6
FLECK_ER_STAR_PA = 230e9
FLECK_MU = 0.03
ROLL_NU_FOR_SOLVER = 0.3      # only to pass E_R* through E/(1 - nu^2) [D]
SOLVER_WIDTH_M = 1.0          # W_bar uses load per width; width is not an input [D]
DEMO_ROLL_E_STAR_PA = 210e9 / 0.91   # battery-foil demo mill, E 210 GPa, nu 0.3 [D]

SOURCE_BT_S1 = ('Fleck, Johnson, Mear & Zhang (1992) Cold rolling of foil. Proc. IMechE B '
                '206:119-131')
SOURCE_SS_S19 = ('Dai, Zhang & Qin (2011) Engineering Mechanics 28(10):236-241 (Chinese); '
                 'Zhang et al. (2013) same journal')
SOURCE_TM_LC7 = 'Niroomand, Forouzan, Salimi (2015) ISIJ Int. 55(3):637'

# TM-LC7, stand 2 [E9 FT, Tables 1, 3, 4, 5]. The paper's "work roll spring constant" acts
# between work and backup roll in its eq. (3.13); its "backup roll spring constant" between
# backup roll and housing (3.14).
TM_LC7_SHEAR_YIELD_PA = 535.65e6          # k, stand 2 [E9 FT, Table 3]
TM_LC7_FRICTION_FACTOR = 0.054            # m on k, stand 2 [E9 FT, Table 3]
TM_LC7_STAND = {'work_roll_mass_kg': 14000.0, 'backup_roll_mass_kg': 38000.0,
                'work_backup_contact_stiffness_n_m': 7.01e10, 'housing_stiffness_n_m': 3.64e8,
                'work_backup_damping_n_s_m': 0.0, 'housing_damping_n_s_m': 9.54e5}
TM_LC7_SPANS = {'strip_youngs_modulus_pa': 200e9,          # Table 1
                'entry_span_length_m': 4.725, 'exit_span_length_m': 6.6}   # Table 4
TM_LC7_PASS = {'entry_thickness_m': 324e-6, 'exit_thickness_m': 216e-6, 'width_m': 0.732,
               'work_roll_radius_m': 0.245,
               # the project's K = 2Y/sqrt(3) equals 2k, so Y = sqrt(3)*k [D]
               'mean_flow_stress_pa': math.sqrt(3) * TM_LC7_SHEAR_YIELD_PA,
               'entry_tension_pa': 151e6, 'exit_tension_pa': 81e6}       # Table 4
TM_LC7_ROLL_YOUNGS_MODULUS_PA = 1e14      # substitution 1: upper limit of the derivation
TM_LC7_ROLL_POISSON_RATIO = 0.3
TM_LC7_SPEED_RANGE_M_S = (0.5, 60.0)
TM_LC7_CELLS = 256
TM_LC7_MEASURED_SPEED_M_S = 5.81          # Table 5, "of the first stand" in the text
TM_LC7_MEASURED_FREQUENCY_HZ = 124.6      # Table 5
# 5.81 m/s read as the strip speed between the stands: stand 2 exit speed by mass flow [D]
TM_LC7_SPEED_IF_INTERSTAND_M_S = TM_LC7_MEASURED_SPEED_M_S * 324e-6 / 216e-6
# Other Coulomb coefficients for the sensitivity to substitution 2 (0.054: the factor misread
# as a coefficient) [SPEC18 package 1]
TM_LC7_SENSITIVITY_MU = (0.02, 0.03, 0.054)
TM_LC7_SUBSTITUTIONS = (
    'Substitution 1: rigid rolls, roll Young modulus 1e14 Pa (the upper limit of the '
    'derivation). The paper has no roll flattening; the project\'s Hitchcock flattening '
    'rejects this pass with real rolls (210 GPa).',
    'Substitution 2: Coulomb friction with the same mean friction stress as the paper\'s '
    'friction FACTOR m = 0.054 on the shear yield stress k = 535.65 MPa: mu = m*k*width*L/F by '
    'fixed point [D, SPEC18].',
    'Substitution 3: stand 2 alone with its two spans (lumped, constant-speed far ends); the '
    'paper models two stands with stress waves between them.',
)

# ---------------------------------------------------------------- recorded project values
# [run] at RECORDED_ON; re-record deliberately, never loosen the tolerance.
RECORDED = {
    # SPEC29 package 7, at RECORDED_ON_SPEC29_P7 (a radius with no tool result has no pin)
    'L2-WAN97-P1': {
        'paper_a1_mu_r100mm': 0.3439446002659863,
        'paper_friction_if_a1_9_603_r100mm': 0.03581636991210937,
        'paper_friction_if_a1_8_603_r100mm': 0.03997961179425622,
        'paper_a1_mu_r115mm': 0.2974722820028285,
        'paper_friction_if_a1_9_603_r115mm': 0.03097701572454738,
        'paper_friction_if_a1_8_603_r115mm': 0.03457773823117848,
        'tool_friction_r115mm': 0.10642725577874075,
        'paper_a1_mu_r130mm': 0.26181457516561457,
        'paper_friction_if_a1_9_603_r130mm': 0.027263831632366405,
        'paper_friction_if_a1_8_603_r130mm': 0.030432939110265556,
        'tool_friction_r130mm': 0.09484216246333294,
        'paper_a1_mu_r140mm': 0.2423271297224456,
        'paper_friction_if_a1_9_603_r140mm': 0.025234523557476372,
        'paper_friction_if_a1_8_603_r140mm': 0.028167747265191865,
        'tool_friction_r140mm': 0.0883123907457778,
    },
    'L2-WAN97-P2': {
        'paper_a1_mu_r100mm': 0.33264609747063006,
        'paper_friction_if_a1_9_603_r100mm': 0.03463981021249923,
        'paper_friction_if_a1_8_603_r100mm': 0.038666290534770435,
        'paper_a1_mu_r115mm': 0.28786740666627303,
        'paper_friction_if_a1_9_603_r115mm': 0.029976820438016562,
        'paper_friction_if_a1_8_603_r115mm': 0.033461281723384056,
        'paper_a1_mu_r130mm': 0.25350016547794535,
        'paper_friction_if_a1_9_603_r130mm': 0.026398017856705754,
        'paper_friction_if_a1_8_603_r130mm': 0.029466484421474527,
        'tool_friction_r130mm': 0.0870289933698548,
        'paper_a1_mu_r140mm': 0.23471402271081923,
        'paper_friction_if_a1_9_603_r140mm': 0.024441739322172158,
        'paper_friction_if_a1_8_603_r140mm': 0.027282810962550183,
        'tool_friction_r140mm': 0.08160863162312577,
    },
    'L2-WAN97-P3': {
        'paper_a1_mu_r100mm': 0.23665294002709447,
        'paper_friction_if_a1_9_603_r100mm': 0.0246436467798703,
        'paper_friction_if_a1_8_603_r100mm': 0.027508187844600077,
        'tool_friction_r100mm': 0.08056590249415133,
        'paper_a1_mu_r115mm': 0.20411397517244545,
        'paper_friction_if_a1_9_603_r115mm': 0.02125523015437316,
        'paper_friction_if_a1_8_603_r115mm': 0.023725906680512082,
        'tool_friction_r115mm': 0.07066466880156966,
        'paper_a1_mu_r130mm': 0.17917766302681412,
        'paper_friction_if_a1_9_603_r130mm': 0.018658509114528182,
        'paper_friction_if_a1_8_603_r130mm': 0.020827346626387785,
        'tool_friction_r130mm': 0.0627486307835285,
        'paper_a1_mu_r140mm': 0.16556295528361967,
        'paper_friction_if_a1_9_603_r140mm': 0.01724075343992707,
        'paper_friction_if_a1_8_603_r140mm': 0.019244793128399357,
        'tool_friction_r140mm': 0.05828901578389245,
    },

    'BT-V1': {'w_bar': 49.772441146213005, 'force_per_width_n_m': 1018841.8702629801,
              'forward_slip_fraction': 0.1697791266870894,
              'contact_length_m': 0.0014744706490123272},   # at RECORDED_ON_SPEC18_P1
    'BT-V2-R89': {'w_bar': 41.06882418675794, 'q_bar': 312.40731564929615},
    'BT-V2-R135': {'w_bar': 51.05294649931081, 'q_bar': 264.4163713693005},
    'BT-V3-FIG1-140UM': {'w_bar': 45.968339998547265},
    'BT-V3-EQ29': {'h_0c_bt_v1_mill_m': 3.6238616820408836e-05,
                   'h_0c_fig1_case_m': 5.124914338906394e-05,
                   'h_0c_demo_mill_ys_175_mpa_m': 5.6346776676149275e-05,
                   'h_0c_demo_mill_ys_202_mpa_m': 6.285586351870883e-05},
    'SS-V2': {'critical_stress_pa': 8435559.317170393, 'critical_i_units': 4.016933008176378,
              'assumed_half_wave_m': 0.150},
    'SS-V3': {'assumed_half_wave_m': 0.105},
    # [run] at RECORDED_ON_SPEC18_P1
    'TM-LC7': {'equivalent_coulomb_friction': 0.026566358046062173,
               'separating_force_n': 4104373.065627256,
               'forward_slip_fraction': 0.02935885832187668,
               'contact_length_m': 0.005149830176213278,
               'strip_modulus_n_m': 20051543481.3828,
               'lower_loaded_symmetric_mode_hz': 121.87838720868523,
               'onset_frequency_hz': 122.3032841277549,
               'critical_exit_speed_m_s': 8.10139202893497,
               'critical_exit_speed_without_bite_damping_m_s': 0.5176731218858979,
               'onset_frequency_without_bite_damping_hz': 481.14904834135507},
    # [run] at RECORDED_ON_SPEC18_P4 (reduced half-space bite)
    'BT-V1-HS': {'w_bar_rigid_strip': 88.85871955010157,
                 'w_bar_strip_spring_80_gpa': 92.93604427034032,
                 'contact_length_rigid_strip_m': 0.0019613947598269856,
                 'contact_length_strip_spring_80_gpa_m': 0.0020384344556250494,
                 'peak_pressure_over_ys_rigid_strip': 7.521434258401501,
                 'peak_pressure_over_ys_strip_spring_80_gpa': 7.331458838064114,
                 'peak_position_rigid_strip_m': 0.00030539188604873164,
                 'peak_position_strip_spring_80_gpa_m': 0.0003494098912534436,
                 'contact_start_rigid_strip_m': -0.00111822787627059,
                 'contact_end_rigid_strip_m': 0.0008431668835563955,
                 'no_slip_zone_length_rigid_strip_m': 0.0010120889525228808,
                 'w_bar_printed_end_40_um': 78.01229524577438,
                 'w_bar_printed_end_21_um': 88.62210082746397,
                 'w_bar_printed_end_10_um': 102.61675982282605,
                 'w_bar_printed_end_5_um': 117.47031730128144,
                 'w_bar_printed_end_2.5_um': 134.1517025183796},
    'BT-V2-R89-HS': {'w_bar': 42.79958642116526},
    'BT-V2-R135-HS': {'w_bar': 67.12525266591923},
    'BT-V3-FIG1-140UM-HS': {'w_bar': 46.81955061964358},
    'BT-V3-EQ29-HS': {'entry_gauge_r50_without_no_slip_zone_m': 5.4e-05,
                      'entry_gauge_r50_with_no_slip_zone_m': 5.2e-05,
                      'entry_gauge_r25_without_no_slip_zone_m': 3.4e-05,
                      'entry_gauge_r25_with_no_slip_zone_m': 3.2e-05,
                      'entry_gauge_r10_without_no_slip_zone_m': 2.8e-05,
                      'entry_gauge_r10_with_no_slip_zone_m': 2.6e-05},
    'BT-X29-LOAD-EXPONENT-HS': {'load_exponent_in_friction': 2.460861178126231},
    # [run] at RECORDED_ON_SPEC18_P5 (oil and film)
    'BT-G3-FILM-E6-T42': {'film_thickness_30_m_s_m': 3.242311812633797e-07,
                          'film_thickness_10_m_s_m': 1.0807706042112656e-07,
                          'film_thickness_5_m_s_m': 5.403853021056328e-08,
                          'film_thickness_3_m_s_m': 3.242311812633797e-08,
                          'film_thickness_1_m_s_m': 1.0807706042112656e-08},
    'BT-V4-FILM': {'film_ratio_5_m_s': 0.20932790017290456,
                   'film_ratio_40_m_s': 1.6746232013832365},
    'A9-PRESSURE-LAWS-KEROSINE': {'viscosity_barus_100_mpa_pa_s': 0.003986366773221348,
                                  'viscosity_barus_625_mpa_pa_s': 0.9371845609595059,
                                  'viscosity_barus_945_mpa_pa_s': 26.1310680699495,
                                  'viscosity_barus_1510_mpa_pa_s': 9312.612600414626,
                                  'viscosity_roelands_100_mpa_pa_s': 0.003699132180218143,
                                  'viscosity_roelands_625_mpa_pa_s': 0.18000092137559526,
                                  'viscosity_roelands_945_mpa_pa_s': 1.2282814920250922,
                                  'viscosity_roelands_1510_mpa_pa_s': 24.36294894144888},
    # [run] at RECORDED_ON_SPEC18_P6 (crushing laws)
    'BT-G3-CRUSHING-LAWS': {'w_thesis_fit_eq_3_20_a050_p10': 1.62,
                            'w_thesis_fit_eq_3_20_a050_p06': 0.05,
                            'w_korzekwa_regression_a050_p10': 1.7608874999999997,
                            'w_korzekwa_regression_a050_p06': 0.5869268999999996,
                            'w_marsault_form_a050_p10': 1.62,
                            'w_marsault_form_a050_p06': 0.5832,
                            'w_wilson_sheu_fit_a050_p10': 5.471148310128523,
                            'w_wilson_sheu_fit_a050_p06': 1.1258163257085319},
    # [run] at RECORDED_ON_SPEC18_P7 (friction identified from load)
    'BT-V2-FRICTION-HS': {'friction_r89': 0.030634856980508354,
                          'forward_slip_r89': 0.1965339747892556,
                          'friction_r135': 0.02487972694190181,
                          'forward_slip_r135': 0.25941949751226545},
    # [run] at RECORDED_ON_SPEC18_P9 (computed heat partition)
    'SS-V8-LOOP': {'final_largest_zone_residual': 2.211316417842319},
    'A6-ZONE-TIME-CONSTANT': {'roll_growth_only': 43.42741899373273,
                              'as_measured_hot': 68.91385611288506},
    'TM-LA19-HEAT-SPLIT': {'perfect_contact': 0.16206930854116774,
                           'film_70nm_k0125': 0.22787082470045728,
                           'film_70nm_k025': 0.19523048285294492},
    # [run] at RECORDED_ON_SPEC19_P6 (strip_buckling.critical_mode)
    'SS-V2-LOCAL-PLATE': {'critical_i_units_simply_supported': 5.34111957201328,
                          'critical_i_units_clamped': 8.648935850745435,
                          'half_wave_simply_supported_m': 0.14945731009374366,
                          'half_wave_clamped_m': 0.09955529052211513},
    'SS-V2-WIDE-STRIP': {'critical_peak_i_units_10_mpa': 12.300305469261495,
                         'half_wave_m_10_mpa': 0.17673633584484172,
                         'mode_width_10_percent_m_10_mpa': 0.21999999999999997,
                         'half_wave_over_mode_width_10_mpa': 0.803346981112917,
                         'critical_peak_i_units_30_mpa': 27.220945683205056,
                         'half_wave_m_30_mpa': 0.12883569942778858,
                         'mode_width_10_percent_m_30_mpa': 0.15999999999999998,
                         'half_wave_over_mode_width_30_mpa': 0.8052231214236788},
    'SS-V3-WIDE-STRIP': {'critical_peak_i_units_5_mpa': 18.84549346286839,
                         'half_wave_m_5_mpa': 0.09164717615400875,
                         'mode_width_10_percent_m_5_mpa': 0.11500000000000002,
                         'half_wave_over_mode_width_5_mpa': 0.7969319665565977,
                         'critical_peak_i_units_15_mpa': 42.797197390495455,
                         'half_wave_m_15_mpa': 0.06887118337417297,
                         'mode_width_10_percent_m_15_mpa': 0.08500000000000002,
                         'half_wave_over_mode_width_15_mpa': 0.8102492161667406},
    # [run] at RECORDED_ON_SPEC23_P5 (roll stack with the roll kiss)
    'P3-JIA11-T2-KISS': {'calibrated_strip_load_per_width_n_m_q_factor_0_5': 3395945.553934304,
                          'kiss_force_n_q_factor_0_5': 125941.15572910025,
                          'kiss_length_per_side_m_q_factor_0_5': 0.038566666666666666,
                          'rolling_force_with_kiss_n_q_factor_0_5': 590748.2315624647,
                          'wr_bur_force_with_kiss_n_q_factor_0_5': 716689.3872915651,
                          'crown_10_mm_with_kiss_m_q_factor_0_5': 3.2435920840474995e-05,
                          'crown_10_mm_without_kiss_m_q_factor_0_5': 5.318038627371739e-05,
                          'calibrated_strip_load_per_width_n_m_q_factor_1': 3213376.4799811076,
                          'kiss_force_n_q_factor_1': 111228.99112200901,
                          'kiss_length_per_side_m_q_factor_1': 0.038566666666666666,
                          'rolling_force_with_kiss_n_q_factor_1': 582009.9353516032,
                          'wr_bur_force_with_kiss_n_q_factor_1': 693238.9264736122,
                          'crown_10_mm_with_kiss_m_q_factor_1': 2.4646797958424998e-05,
                          'crown_10_mm_without_kiss_m_q_factor_1': 3.896321189311316e-05,
                          'calibrated_strip_load_per_width_n_m_q_factor_2': 3048416.4034856474,
                          'kiss_force_n_q_factor_2': 98114.08384706972,
                          'kiss_length_per_side_m_q_factor_2': 0.03559999999999999,
                          'rolling_force_with_kiss_n_q_factor_2': 575557.2432069366,
                          'wr_bur_force_with_kiss_n_q_factor_2': 673671.3270540063,
                          'crown_10_mm_with_kiss_m_q_factor_2': 1.683025145914139e-05,
                          'crown_10_mm_without_kiss_m_q_factor_2': 2.5699054173713068e-05},
    'P3-MAS83-F17-KISS': {'kiss_share_minus_40_tf': 0.35499692615024964,
                           'kiss_force_n_minus_40_tf': 1044399.1817494197,
                           'kiss_length_per_side_m_minus_40_tf': 0.2915,
                           'centre_gauge_m_minus_40_tf': 1.777738106975491e-05,
                           'centre_minus_edge_25_mm_minus_40_tf': -5.781201604095971e-07,
                           'kiss_share_minus_20_tf': 0.26490923620318896,
                           'kiss_force_n_minus_20_tf': 779361.6483636008,
                           'kiss_length_per_side_m_minus_20_tf': 0.2915,
                           'centre_gauge_m_minus_20_tf': 1.7637260502791038e-05,
                           'centre_minus_edge_25_mm_minus_20_tf': -2.7550931468928646e-07,
                           'kiss_share_0_tf': 0.17572334844537357,
                           'kiss_force_n_0_tf': 516977.2125095467,
                           'kiss_length_per_side_m_0_tf': 0.2915,
                           'centre_gauge_m_0_tf': 1.750584701155134e-05,
                           'kiss_share_plus_20_tf': 0.09208718043852214,
                           'kiss_force_n_plus_20_tf': 270920.0244142299,
                           'kiss_length_per_side_m_plus_20_tf': 0.18461666666666665,
                           'centre_gauge_m_plus_20_tf': 1.741135629284714e-05,
                           'centre_minus_edge_25_mm_plus_20_tf': -3.2000151988518036e-08},
    # SPEC25 package 1, at RECORDED_ON_SPEC25_P1 (TR-BOE20, printed inputs of every row)
    'TR-BOE20-5B': {
        'friction_from_slip_slowest_found': 0.06307205300069113,
        'force_per_width_at_slip_friction_slowest_found': 9709033.619665539,
        'torque_per_roll_per_width_at_slip_friction_slowest_found': 16439.07887157471,
        'friction_from_slip_fastest_found': 0.02844831216628112,
        'force_per_width_at_slip_friction_fastest_found': 6733802.928889801,
        'torque_per_roll_per_width_at_slip_friction_fastest_found': 11957.414191108319,
        'forward_slip_at_force_friction_slowest_found': 0.058542189215357476,
        'forward_slip_at_force_friction_fastest_found': 0.04087594956170659,
        'force_rms_ratio_error_at_slip_friction': 0.13759493189639518,
        'force_change_slowest_to_fastest_found_at_slip_friction': -0.3064394261391208,
        'friction_law_plateau_exponential_rms': 0.009873638627150731,
        'friction_law_e_folding_speed_m_s': 1.9808255803998285,
        'friction_law_power_rms': 0.029508294546856446,
    },
    'TR-BOE20-10B': {
        'friction_from_slip_slowest_found': 0.05231219362760409,
        'force_per_width_at_slip_friction_slowest_found': 8554550.546113027,
        'torque_per_roll_per_width_at_slip_friction_slowest_found': 14720.182850897821,
        'friction_from_slip_fastest_found': 0.022380241053898606,
        'force_per_width_at_slip_friction_fastest_found': 6348100.091369446,
        'torque_per_roll_per_width_at_slip_friction_fastest_found': 11474.59165947346,
        'forward_slip_at_force_friction_slowest_found': 0.05394758963628865,
        'forward_slip_at_force_friction_fastest_found': 0.03585167378714993,
        'force_rms_ratio_error_at_slip_friction': 0.10464253141262446,
        'force_change_slowest_to_fastest_found_at_slip_friction': -0.2579271047438181,
        'friction_law_plateau_exponential_rms': 0.003264250288223904,
        'friction_law_e_folding_speed_m_s': 0.8970969195168143,
        'friction_law_power_rms': 0.1205179802086815,
    },
    'TR-BOE20-6': {
        'friction_from_slip_slowest_found': 0.057111271561339896,
        'force_per_width_at_slip_friction_slowest_found': 5516741.658362344,
        'torque_per_roll_per_width_at_slip_friction_slowest_found': 16548.92567598834,
        'friction_from_slip_fastest_found': 0.03359027340115664,
        'force_per_width_at_slip_friction_fastest_found': 5170667.18486475,
        'torque_per_roll_per_width_at_slip_friction_fastest_found': 12300.9495249741,
        'forward_slip_at_force_friction_slowest_found': 0.053585875187063925,
        'forward_slip_at_force_friction_fastest_found': 0.06182251483441603,
        'force_rms_ratio_error_at_slip_friction': 0.18720624319858054,
        'force_change_slowest_to_fastest_found_at_slip_friction': -0.06273168020710373,
        'friction_law_plateau_exponential_rms': 0.0179631686288427,
        'friction_law_e_folding_speed_m_s': 0.879506783840014,
        'friction_law_power_rms': 0.03245705369966099,
    },
    'TR-BOE20-11': {
        'friction_from_slip_slowest_found': 0.04323604761660214,
        'force_per_width_at_slip_friction_slowest_found': 5264415.896377756,
        'torque_per_roll_per_width_at_slip_friction_slowest_found': 15110.38424351513,
        'friction_from_slip_fastest_found': 0.026343216539878634,
        'force_per_width_at_slip_friction_fastest_found': 5084629.828531203,
        'torque_per_roll_per_width_at_slip_friction_fastest_found': 12034.531770608266,
        'forward_slip_at_force_friction_slowest_found': 0.052275421686315715,
        'forward_slip_at_force_friction_fastest_found': 0.060796516006313306,
        'force_rms_ratio_error_at_slip_friction': 0.18761403916445393,
        'force_change_slowest_to_fastest_found_at_slip_friction': -0.034151190062748915,
        'friction_law_plateau_exponential_rms': 0.022543237903644084,
        'friction_law_e_folding_speed_m_s': 0.7359319327488574,
        'friction_law_power_rms': 0.0322477755078013,
    },
}

NOT_ENCODED = (
    {'id': 'BT-V4', 'reason': 'film ratio encoded as BT-V4-FILM; load and slip curves need '
                              'digitising and a friction distribution through the bite'},
    {'id': 'BT-V9', 'reason': 'the published rows give forward slip without load, flow stress '
                              'or tension values, so the friction identification of BT-G6 '
                              '(force required) cannot give a friction per row'},
    {'id': 'SS-V1', 'reason': 'geometry and temperatures are in the study; the bifurcation force '
                              'is not, so there is nothing to compare'},
    {'id': 'SS-V4', 'reason': 'needs the stress profile of the paper'},
    {'id': 'SS-V5', 'reason': 'needs the roll profiles of the paper'},
    {'id': 'SS-V11', 'reason': 'already encoded: physicroll/literature.py, '
                               'tests/test_literature.py (cross-reference only)'},
    {'id': 'A2-LOCAL-SOURCES', 'reason': 'no published case of a film or flow-stress band '
                                         'exists (gap study, I2)'},
    {'id': 'SS-V15', 'reason': 'polyester troughs and wrinkles against taper and misalignment '
                               '[SS-S54 EX]: critical values not quoted in the reports'},
    {'id': 'SS-S14-TABLE', 'reason': 'no wave height or table measurement with its stress '
                                     'profile is in the reports (dead load on a table, SPEC19 '
                                     'package 7)'},
    # SPEC23 package 5: the roll-stack cases of the Phase 3 research (section 1.7)
    {'id': 'BT-V11', 'reason': 'the same published case is encoded from the Phase 3 reading as '
                               'P3-JIA11-T2-KISS (barrels 249 mm as printed, not 254 mm)'},
    {'id': 'SS-V9', 'reason': 'the same published case is encoded from the Phase 3 reading as '
                              'P3-MAS83-F17-KISS (30 um is the entry gauge, 15 um the exit '
                              'gauge)'},
    {'id': 'P3-OGA91-INDENTATION', 'reason': 'the test case of the indentation kernel is printed '
                                             'as figures; the closed form is checked against '
                                             'brute-force integration in '
                                             'tests/test_roll_stack.py instead'},
    {'id': 'P3-IHI09-GAUGE', 'reason': 'calculated against measured centre gauge from plots; the '
                                       'per-pass inputs of the aluminium cases are garbled in '
                                       'the extraction'},
    {'id': 'P3-LEE14-EDGE-DROP', 'reason': 'six-high copper foil, figures only'},
) + tuple(
    {'id': i, 'reason': 'needs a model of a later phase or data not in the repository'}
    for i in ('BT-V5', 'BT-V6', 'BT-V7', 'BT-V8', 'BT-V10', 'BT-V12', 'BT-V13',
              'BT-V14', 'BT-V15', 'BT-V16', 'BT-V17', 'SS-V6', 'SS-V7',
              'SS-V10', 'SS-V12', 'SS-V13', 'SS-V16', 'SS-V17', 'SS-V18', 'SS-V19'))

LIMITATIONS = [
    'Software comparison only: a published model-to-model value or one measurement read from a '
    'paper; nothing here validates a model against a mill.',
    'A test that passes on a RECORDED_DISCREPANCY case records the gap; it does not mean the '
    'physics is right.',
    'Assumed inputs (roll radius of BT-V2, steel modulus and Poisson ratio of SS-V2) are named '
    'in input_notes; such cases are indicative only.',
    'TM-LC7 (two-stand steel mill chatter onset) is run on stand 2 alone with three stated '
    'substitutions (rigid rolls, an equivalent Coulomb friction, one stand); it compares the '
    'paper\'s stand structure with the project\'s own bite and is not a re-run of the paper\'s '
    'model. Its speed comparison is indicative only. A tandem mill is outside the single-stand '
    'chatter model.',
    'P3-JIA11-T2-KISS and P3-MAS83-F17-KISS (roll stack with the roll kiss) are not reproduced: '
    'the strip law, and for P3-MAS83 the roll cambers and the bite length, are assumed because '
    'the sources do not print them; every assumed input is listed in the case\'s inputs.',
    'TR-BOE20-5B, TR-BOE20-10B, TR-BOE20-6 and TR-BOE20-11 (steel strip on a pilot mill, '
    'measured roll force, forward slip and torque at 22 to 499 m/min) run on the printed '
    'tensions and exit gauges of every row; the roll\'s elastic constants are assumed (as in '
    'the thesis), the flow stress has no strain-rate term and the forward slip has no stated '
    'uncertainty. The sheet roll gap does not give the measured force and forward slip with one '
    'friction; what the cases check is the form of the friction-against-speed law backed out '
    'from the measured slip, on steel, on a pilot mill, and ' + OTHER_METAL_CLAUSE + '; they '
    'are not a check of the tool\'s speed results.',
]


def _finite_positive(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or \
            not math.isfinite(value) or value <= 0:
        raise ValueError(f'{name} must be a finite positive number')
    return float(value)


def fleck_dimensionless_load(force_per_width_n_m, roll_radius_m, plane_strain_yield_pa,
                             roll_plane_strain_modulus_pa) -> float:
    """``W_bar = W*E_R*/(R*Y_s^2)`` [BT-S1 FT as restated in gap-bite-tribology.md 2.1]."""
    w = _finite_positive('force_per_width_n_m', force_per_width_n_m)
    r = _finite_positive('roll_radius_m', roll_radius_m)
    ys = _finite_positive('plane_strain_yield_pa', plane_strain_yield_pa)
    er = _finite_positive('roll_plane_strain_modulus_pa', roll_plane_strain_modulus_pa)
    return w * er / (r * ys ** 2)


def fleck_dimensionless_torque(torque_per_width_n, roll_radius_m, plane_strain_yield_pa,
                               roll_plane_strain_modulus_pa) -> float:
    """``Q_bar = Q*E_R*^2/(R^2*Y_s^3)``, ``Q`` the torque of one roll per width [BT-S1 FT as
    restated in phase1-equations.md, eq. 26 and 28]."""
    q = _finite_positive('torque_per_width_n', torque_per_width_n)
    r = _finite_positive('roll_radius_m', roll_radius_m)
    ys = _finite_positive('plane_strain_yield_pa', plane_strain_yield_pa)
    er = _finite_positive('roll_plane_strain_modulus_pa', roll_plane_strain_modulus_pa)
    return q * er ** 2 / (r ** 2 * ys ** 3)


def fleck_regime_boundary_entry_gauge_m(roll_radius_m, reduction, friction_coefficient,
                                        plane_strain_yield_pa,
                                        roll_plane_strain_modulus_pa) -> float:
    """Eq. 29 of BT-S1 [FT]: ``h_0c = 12*R*r^0.5*mu^1.24*(Y_s/E_R*)^0.76``.

    Entry gauge [m] below which a neutral (no-slip) zone appears (regime I/II boundary).
    """
    r = _finite_positive('roll_radius_m', roll_radius_m)
    red = _finite_positive('reduction', reduction)
    if red >= 1:
        raise ValueError('reduction must be a fraction in (0, 1)')
    mu = _finite_positive('friction_coefficient', friction_coefficient)
    ys = _finite_positive('plane_strain_yield_pa', plane_strain_yield_pa)
    er = _finite_positive('roll_plane_strain_modulus_pa', roll_plane_strain_modulus_pa)
    return 12 * r * red ** 0.5 * mu ** 1.24 * (ys / er) ** 0.76


def _mattress(h0, h1, radius, ys, er, mu, tb=0.0, tf=0.0, cells=400):
    """Mattress bite on a BT-S1 case: returns (W_bar, solver result) [run]."""
    y = ys * math.sqrt(3) / 2                       # uniaxial flow stress [D]
    e = er * (1 - ROLL_NU_FOR_SOLVER ** 2)          # E such that E/(1 - nu^2) = E_R* [D]
    res = solve_mattress_bite(h0, h1, SOLVER_WIDTH_M, radius, y, mu, tb, tf,
                              roll_youngs_modulus_pa=e, roll_poisson_ratio=ROLL_NU_FOR_SOLVER,
                              cells=cells, contact_end_zones=True)
    return fleck_dimensionless_load(res['force_per_width_n_m'], radius, ys, er), res


def _ratio(project, reference):
    if project is None or reference is None:
        return None
    return project / reference


def _quantity(name, unit, project, recorded, reference, label, row_verdict=None,
              recorded_on=None):
    """One row. ``row_verdict`` (one of ``VERDICTS`` or ``NO_REFERENCE_VALUE``) overrides the
    case verdict for this row; ``recorded_on`` overrides ``RECORDED_ON`` for a later pin."""
    if row_verdict is not None and row_verdict not in VERDICTS + (NO_REFERENCE_VALUE,):
        raise ValueError(f'unknown row verdict {row_verdict!r}')
    if row_verdict is not None and (row_verdict == NO_REFERENCE_VALUE) != (reference is None):
        raise ValueError('NO_REFERENCE_VALUE exactly when the reference value is None')
    if reference is not None and reference == 0:   # L1: a published zero has no ratio
        raise ValueError(f'{name}: a published value of zero has no ratio project / reference; '
                         'state it in the label of a row without a reference value')
    q = {'name': name, 'unit': unit, 'project_value': project,
         'recorded_project_value': recorded,
         'recorded_on': (recorded_on or RECORDED_ON) if recorded is not None else None,
         'reference_value': reference, 'reference_label': label,
         'ratio_project_to_reference': _ratio(project, reference)}
    if row_verdict is not None:
        q['row_verdict'] = row_verdict
    return q


def _band_verdict(ratio):
    lo, hi = AGREEMENT_BAND
    return 'WITHIN_AGREEMENT_BAND' if lo <= ratio <= hi else 'RECORDED_DISCREPANCY'


def _case(case_id, title, source, source_id, read_status, kind, inputs, input_notes,
          quantities, verdict, note, flags):
    for q in quantities:   # row verdict: set by the case, else the case verdict or NO_REF...
        if 'row_verdict' not in q:
            q['row_verdict'] = NO_REFERENCE_VALUE if q['reference_value'] is None else verdict
    return {'id': case_id, 'title': title, 'source': source, 'source_id': source_id,
            'read_status': read_status, 'reference_kind': kind, 'inputs': inputs,
            'input_notes': input_notes, 'quantities': quantities, 'verdict': verdict,
            'agreement_band': list(AGREEMENT_BAND), 'note': note, 'flags': flags}


def _fleck_inputs(h0, h1, radius, mu, ys=FLECK_YS_PA, er=FLECK_ER_STAR_PA, tb=0.0, tf=0.0):
    return {'entry_thickness_m': h0, 'exit_thickness_m': h1, 'work_roll_radius_m': radius,
            'plane_strain_yield_pa': ys, 'mean_flow_stress_pa': ys * math.sqrt(3) / 2,
            'roll_plane_strain_modulus_pa': er,
            'roll_youngs_modulus_pa': er * (1 - ROLL_NU_FOR_SOLVER ** 2),
            'roll_poisson_ratio': ROLL_NU_FOR_SOLVER, 'friction_coefficient': mu,
            'entry_tension_pa': tb, 'exit_tension_pa': tf, 'width_m': SOLVER_WIDTH_M}


_CONVERSION_NOTES = [
    'Uniaxial flow stress for the mattress solver Y = Y_s*sqrt(3)/2 [D].',
    'Roll Young modulus E = E_R*(1 - 0.3^2) with nu 0.3, so the solver\'s E/(1 - nu^2) is '
    'E_R* exactly [D]; nu is not a BT-S1 input.',
    'Width 1 m: W_bar uses the load per unit width; the width is not an input [D].',
]
_ES_NOTE = ('E_s* = 80 GPa enters only the longitudinal no-slip equations of the source and '
            'none of its loads [E1 FT].')
_BT_V2_UNSTATED_NOTE = ('Roll radius, roll modulus, speed and width are not stated in the '
                        'source [E1 FT, confirmed by a second full reading].')

# Contact length of the Fig. 9 case in Sutcliffe's thesis, which used the Mear and Zhang
# pressure distribution: b/R = 0.0241 with R 88.9 mm [E6 FT, thesis p.54; MODEL_OUTPUT].
BT_V1_CONTACT_LENGTH_E6_M = 2.14e-3
BT_V1_REFERENCE_CAVEAT = (
    'The caption value 118 is not a grid-independent number: the printed end conditions '
    '(pressure step at exit, zero slope there) give 78 to 134 for end lengths of 40 to 2.5 um in '
    'two independent re-implementations [computed, re-implementation of E1; computed, SPEC18 '
    'prototype]; 118 corresponds to about 5 um, the element size stated in the paper (about '
    '21 um) to 88-89. See case BT-V1-HS.')
BT_V1_FIG9_LANDMARKS = (
    'Fig. 9 landmarks of the full numerical solution, read by eye by the research note (no '
    'rows here; compared by the half-space case): entry -1.18 mm, p/Y_s about 6.1 at the centre '
    'line, peak about 7.7 at +0.41 mm, exit +0.95 mm; reading error about 0.03 mm and 0.2 '
    '[E1 FT figure, read by eye].')


def _bt_v1(cells=400):
    h0, h1 = 20e-6, 15e-6
    w_bar, res = _mattress(h0, h1, FLECK_RADIUS_M, FLECK_YS_PA, FLECK_ER_STAR_PA, FLECK_MU,
                           cells=cells)
    rec = RECORDED['BT-V1']
    q = [
        _quantity('w_bar', '1', w_bar, rec['w_bar'], 118.0,
                  'half-space solution of BT-S1 (MODEL_OUTPUT, FT, Fig. 9 and p.128)'),
        _quantity('w_bar', '1', w_bar, rec['w_bar'], 120.0,
                  'perturbation solution (MODEL_OUTPUT, FT)'),
        _quantity('w_bar', '1', w_bar, rec['w_bar'], 62.0,
                  'Fleck-Johnson mattress (MODEL_OUTPUT, FT)'),
        _quantity('force_per_width_n_m', 'N/m', res['force_per_width_n_m'],
                  rec['force_per_width_n_m'], 2.42e6,
                  '2.42 kN/mm from W_bar 118 [derived in the report]'),
        _quantity('forward_slip_fraction', '1', res['forward_slip_fraction'],
                  rec['forward_slip_fraction'], None, 'no published value'),
    ]
    contact_ratio = _ratio(res['contact_length_m'], BT_V1_CONTACT_LENGTH_E6_M)
    q.append(_quantity(
        'contact_length_m', 'm', res['contact_length_m'], rec['contact_length_m'],
        BT_V1_CONTACT_LENGTH_E6_M,
        'contact length of the same published solution, b/R = 0.0241 with R 88.9 mm '
        '(MODEL_OUTPUT, E6 FT, thesis p.54)', row_verdict=_band_verdict(contact_ratio),
        recorded_on=RECORDED_ON_SPEC18_P1))
    ratio = q[0]['ratio_project_to_reference']
    notes = ['Every input is stated by the source (BT-S1 FT, p.128, Fig. 9): entry 20 um '
             '(b0 0.01 mm), r 25 %, R 89 mm, Y_s 230 MPa, E_R* 230 GPa, mu 0.03, no tensions.',
             'The source\'s strip modulus E_s* = 80 GPa is not an input of the rigid-plastic '
             'mattress (no elastic strip zones).', _ES_NOTE] + _CONVERSION_NOTES
    note = (f'The project\'s mattress bite is {ratio:.3f} of the half-space reference load '
            f'and {q[2]["ratio_project_to_reference"]:.3f} of the authors\' own mattress value '
            '[run]. Recorded discrepancy, not a validation; the mattress model is not tuned '
            'towards 118. ' + BT_V1_REFERENCE_CAVEAT + ' The mattress ratio stays a '
            'RECORDED_DISCREPANCY: against every member of that family (78 to 134) the mattress '
            f'value {w_bar:.1f} is low by a factor {78 / w_bar:.1f} to {134 / w_bar:.1f} [D]. '
            f'Contact length {res["contact_length_m"] * 1e3:.3f} mm against 2.14 mm of the same '
            f'published solution [E6 FT, thesis p.54]: ratio {contact_ratio:.3f}. '
            + BT_V1_FIG9_LANDMARKS)
    return _case('BT-V1', 'Foil bite, fully specified theory case (Fig. 9)', SOURCE_BT_S1,
                 'BT-S1', 'FT', 'MODEL_OUTPUT',
                 _fleck_inputs(h0, h1, FLECK_RADIUS_M, FLECK_MU), notes, q,
                 _band_verdict(ratio), note, ['MODEL_TO_MODEL_REFERENCE'] + res['flags'])


def _bt_v2(case_id, radius):
    h0 = 73e-6
    h1 = h0 * (1 - 0.57)
    mu = 0.026
    tb, tf = 0.107 * FLECK_YS_PA, 0.132 * FLECK_YS_PA
    w_bar, res = _mattress(h0, h1, radius, FLECK_YS_PA, FLECK_ER_STAR_PA, mu, tb, tf)
    q = [_quantity('w_bar', '1', w_bar, RECORDED[case_id]['w_bar'], 58.0,
                   'measured W_bar, AA1100 third foil pass (MEASUREMENT, FT, Fig. 8, p.127)'),
         _quantity('q_bar', '1', fleck_dimensionless_torque(
             res['torque_per_work_roll_nm'] / SOLVER_WIDTH_M, radius, FLECK_YS_PA,
             FLECK_ER_STAR_PA), RECORDED[case_id]['q_bar'], 480.0,
                   'measured torque Q_bar of the same pass, strain gauges in the drive shafts, '
                   'within 10 % (MEASUREMENT, FT, p.127); the source\'s own model gives 370',
                   recorded_on=RECORDED_ON_COUNCIL)]
    notes = [f'Roll radius {radius * 1e3:g} mm ASSUMED: the source does not state the radius, '
             'the speed or the width.',
             'Friction 0.026 was inferred by the authors from this measured load, so the '
             'comparison is not independent of the reference.',
             'Entry 73 um, r 57 % (exit 31.39 um), Y_s 230 MPa, E_R* 230 GPa (as BT-S1), '
             'tensions 0.107 and 0.132 Y_s (FT).', _ES_NOTE, _BT_V2_UNSTATED_NOTE] + \
        _CONVERSION_NOTES
    note = (f'W_bar {w_bar:.2f} against measured 58 and Q_bar {q[1]["project_value"]:.0f} against '
            'measured 480 with an assumed radius; indicative only. The torque of the model is '
            'below the measured one, although its large forward slip adds friction power: no '
            'upper estimate.')
    return _case(case_id, f'Foil mill point AA1100 73 -> 31 um, R {radius * 1e3:g} mm assumed',
                 SOURCE_BT_S1, 'BT-S1', 'FT', 'MEASUREMENT',
                 _fleck_inputs(h0, h1, radius, mu, tb=tb, tf=tf), notes, q,
                 'INDICATIVE_ASSUMED_INPUTS', note,
                 ['ASSUMED_ROLL_RADIUS', 'FRICTION_INFERRED_FROM_REFERENCE_LOAD'] + res['flags'])


def _bt_v3_fig1():
    h0, h1 = 140e-6, 70e-6
    w_bar, res = _mattress(h0, h1, FLECK_RADIUS_M, FLECK_YS_PA, FLECK_ER_STAR_PA, FLECK_MU)
    q = [_quantity('w_bar', '1', w_bar, RECORDED['BT-V3-FIG1-140UM']['w_bar'], 50.0,
                   '"about 50", read by eye by the bite report from the r = 50 % curve of '
                   'Fig. 4 (FIGURE_READ_BY_EYE)')]
    notes = ['Entry 140 um, r 50 %, R 89 mm, Y_s 230 MPa, E_R* 230 GPa, mu 0.03, no tensions '
             '(BT-S1 FT, Fig. 1, regime I).'] + _CONVERSION_NOTES
    note = (f'W_bar {w_bar:.2f} against a reference read by eye; the ratio is shown but no '
            'agreement is claimed.')
    return _case('BT-V3-FIG1-140UM', 'Regime I case of Fig. 1 (140 um, 50 %)', SOURCE_BT_S1,
                 'BT-S1', 'FT; reference read by eye from Fig. 4', 'FIGURE_READ_BY_EYE',
                 _fleck_inputs(h0, h1, FLECK_RADIUS_M, FLECK_MU), notes, q,
                 'REFERENCE_READ_BY_EYE', note, ['REFERENCE_READ_BY_EYE'] + res['flags'])


def _bt_v3_eq29():
    rec = RECORDED['BT-V3-EQ29']
    ys_demo_2 = 175e6 * 2 / math.sqrt(3)
    rows = (
        ('h_0c_bt_v1_mill_m', (FLECK_RADIUS_M, 0.25, FLECK_MU, FLECK_YS_PA, FLECK_ER_STAR_PA),
         '(a) BT-V1 mill, r 0.25; entry 20 um lies below'),
        ('h_0c_fig1_case_m', (FLECK_RADIUS_M, 0.5, FLECK_MU, FLECK_YS_PA, FLECK_ER_STAR_PA),
         '(b) Fig. 1 case, r 0.5; entry 140 um lies above'),
        ('h_0c_demo_mill_ys_175_mpa_m', (0.135, 0.4, 0.03, 175e6, DEMO_ROLL_E_STAR_PA),
         '(c) battery-foil demo mill, Y_s 175 MPa'),
        ('h_0c_demo_mill_ys_202_mpa_m', (0.135, 0.4, 0.03, ys_demo_2, DEMO_ROLL_E_STAR_PA),
         '(c) battery-foil demo mill, Y_s 175*2/sqrt(3) MPa'),
    )
    q = [_quantity(name, 'm', fleck_regime_boundary_entry_gauge_m(*args), rec[name], None,
                   label + ' (PUBLISHED_FORMULA eq. 29, FT; evaluated here)')
         for name, args, label in rows]
    _, res_a = _mattress(20e-6, 15e-6, FLECK_RADIUS_M, FLECK_YS_PA, FLECK_ER_STAR_PA, FLECK_MU)
    _, res_b = _mattress(140e-6, 70e-6, FLECK_RADIUS_M, FLECK_YS_PA, FLECK_ER_STAR_PA,
                         FLECK_MU)
    regime_a, regime_b = res_a['regime'], res_b['regime']
    below_a = 20e-6 < q[0]['project_value']
    above_b = 140e-6 > q[1]['project_value']
    consistent = below_a and regime_a == 'foil' and above_b and regime_b == 'conventional'
    flags = [f'PROJECT_REGIME_{regime_a.upper()}_AT_20_UM_ENTRY',
             f'PROJECT_REGIME_{regime_b.upper()}_AT_140_UM_ENTRY']
    if not consistent:
        flags.append('PROJECT_REGIME_DISAGREES_WITH_EQ29')
    note = (f'(a) h_0c {q[0]["project_value"] * 1e6:.2f} um: entry 20 um is below, project '
            f'regime {regime_a}; (b) h_0c {q[1]["project_value"] * 1e6:.2f} um: entry 140 um '
            f'is above, project regime {regime_b}. (c) {q[2]["project_value"] * 1e6:.2f} and '
            f'{q[3]["project_value"] * 1e6:.2f} um with the stated inputs; the bite report\'s '
            'own figure for (c) is "54-63 um" [derived], whose lower end is not reproduced '
            'here. Inputs were not adjusted to match.')
    inputs = {name: dict(zip(('roll_radius_m', 'reduction', 'friction_coefficient',
                              'plane_strain_yield_pa', 'roll_plane_strain_modulus_pa'), args))
              for name, args, _ in rows}
    notes = ['(a), (b): BT-S1 inputs (FT). (c): the battery-foil demo mill, R 0.135 m, r 0.4, '
             'mu 0.03, E_R* = 210e9/0.91 Pa, with Y_s 175 MPa and with 175*2/sqrt(3) MPa (the '
             'demo flow stress read as uniaxial) [D].',
             'Project regimes from the mattress bite on the BT-V1 and Fig. 1 cases [run].']
    return _case('BT-V3-EQ29', 'Regime boundary, eq. 29', SOURCE_BT_S1, 'BT-S1', 'FT',
                 'PUBLISHED_FORMULA', inputs, notes, q,
                 'CONSISTENT_REGIME' if consistent else 'RECORDED_DISCREPANCY', note, flags)


def _ss_v2():
    t, b, e, nu = 0.5e-3, 0.150, 210e9, 0.3
    stress = narrow_band_buckling_stress_pa(t, b, e, nu)
    i_units = 1e5 * stress / e
    rec = RECORDED['SS-V2']
    q = [_quantity('critical_stress_pa', 'Pa', stress, rec['critical_stress_pa'], None,
                   'no published stress; compared in I-units below'),
         _quantity('critical_i_units', 'I', i_units, rec['critical_i_units'], 5.3,
                   'computed critical, simply supported (SS-S19 FT, formulas garbled)'),
         _quantity('critical_i_units', 'I', i_units, rec['critical_i_units'], 6.38,
                   'computed critical, elastic restraint (SS-S19 FT)'),
         _quantity('critical_i_units', 'I', i_units, rec['critical_i_units'], 8.92,
                   'computed critical, clamped (SS-S19 FT); waves seen at 7.5-8, none below 6'),
         _quantity('half_wave_m', 'm', b, rec['assumed_half_wave_m'], 0.060,
                   'measured half wavelength 60 mm (SS-S19 FT); project mode: half-wave = '
                   'buckle width')]
    notes = ['Steel 0.5 x 1000 mm, buckle half-width 75 mm (buckle width b 150 mm), half '
             'wavelength 60 mm (SS-S19 FT).',
             'E 210 GPa and nu 0.3 ASSUMED (not stated in the record); uniform compression over '
             'b ASSUMED.',
             'Project: strip_shape.narrow_band_buckling_stress_pa (k = 4, simply supported), '
             'I-units = 1e5*sigma/E.']
    note = (f'{i_units:.3f} I-units against the published 5.3 (simply supported), ratio '
            f'{q[1]["ratio_project_to_reference"]:.4f}; the assumed half-wave is '
            f'{q[4]["ratio_project_to_reference"]:.2f} times the measured one.')
    return _case('SS-V2', 'Local interior buckle, steel (industrial)', SOURCE_SS_S19,
                 'SS-S19', 'FT (formulas garbled)', 'MODEL_OUTPUT',
                 {'thickness_m': t, 'band_width_m': b, 'youngs_modulus_pa': e,
                  'poisson_ratio': nu}, notes, q, 'INDICATIVE_ASSUMED_INPUTS', note,
                 ['ASSUMED_MODULUS_AND_POISSON_RATIO', 'STEEL_CASE'])


def _ss_v3():
    b = 0.105
    measured_half_wave = 0.075 / 2          # wavelength about 75 mm (FT); half of it [D]
    q = [_quantity('half_wave_m', 'm', b, RECORDED['SS-V3']['assumed_half_wave_m'],
                   measured_half_wave,
                   'half of the measured wavelength of about 75 mm (MEASUREMENT, SS-S19 FT)')]
    ratio = q[0]['ratio_project_to_reference']
    notes = ['Aluminium sheet 270 mm wide, 0.4 -> 0.3 mm (25 %), ground roll profile, buckle '
             'width 105 mm, wavelength about 75 mm (SS-S19 FT).',
             'Project mode: half-wave = buckle width (k = 4, simply supported band edges).']
    note = (f'Assumed half-wave / measured half-wave = {ratio:.2f}: recorded discrepancy of '
            'the mode shape only; no critical value is compared.')
    return _case('SS-V3', 'Local buckle, aluminium (laboratory rolling)', SOURCE_SS_S19,
                 'SS-S19', 'FT', 'MEASUREMENT', {'buckle_width_m': b,
                                                 'measured_wavelength_m': 0.075},
                 notes, q, _band_verdict(ratio), note, ['MODE_SHAPE_ONLY'])


def _tm_lc7_compare(mu):
    """chatter_onset_comparison of stand 2 with substitutions 1 and 3 at Coulomb ``mu``."""
    return chatter_onset_comparison(
        TM_LC7_STAND, TM_LC7_SPANS, dict(TM_LC7_PASS, friction_coefficient=mu),
        measured_critical_speed_m_s=TM_LC7_MEASURED_SPEED_M_S,
        measured_frequency_hz=TM_LC7_MEASURED_FREQUENCY_HZ, bite_damping_transit_fraction=0.5,
        roll_youngs_modulus_pa=TM_LC7_ROLL_YOUNGS_MODULUS_PA,
        roll_poisson_ratio=TM_LC7_ROLL_POISSON_RATIO, cells=TM_LC7_CELLS,
        speed_range_m_s=TM_LC7_SPEED_RANGE_M_S)


def _strip_modulus_for_lower_symmetric_mode(stand, frequency_hz):
    """Q_s that puts the lower loaded symmetric mode of ``stand`` at ``frequency_hz`` [D]:
    the determinant of ``chatter.natural_frequencies`` solved for K11 = K_wb + 2*Q_s."""
    w2 = (2 * math.pi * frequency_hz) ** 2
    kwb, kh = stand.work_backup_contact_stiffness_n_m, stand.housing_stiffness_n_m
    k11 = w2 * stand.work_roll_mass_kg + kwb ** 2 / (kwb + kh - w2 * stand.backup_roll_mass_kg)
    return (k11 - kwb) / 2


def _fmt_onset(onset):
    speed, freq = onset['critical_exit_speed_m_s'], onset['onset_frequency_hz']
    if speed is None or freq is None:
        return onset['critical_status']
    return f'{speed:.3f} m/s, {freq:.2f} Hz'


def _tm_lc7():
    eq = equivalent_coulomb_friction(
        TM_LC7_PASS, TM_LC7_FRICTION_FACTOR, TM_LC7_SHEAR_YIELD_PA,
        roll_youngs_modulus_pa=TM_LC7_ROLL_YOUNGS_MODULUS_PA,
        roll_poisson_ratio=TM_LC7_ROLL_POISSON_RATIO, cells=TM_LC7_CELLS)
    mu = eq['friction_coefficient']
    run = _tm_lc7_compare(mu)
    bite, w, z = run['bite'], run['with_bite_damping'], run['without_bite_damping']
    stand = _stand(TM_LC7_STAND)
    lower_mode = chatter.natural_frequencies(stand, bite['strip_modulus_n_m'])['symmetric_hz'][0]
    q_for_measured = _strip_modulus_for_lower_symmetric_mode(stand,
                                                             TM_LC7_MEASURED_FREQUENCY_HZ)
    rec = RECORDED['TM-LC7']
    subs = '; project value with the three substitutions of input_notes'
    nr = NO_REFERENCE_VALUE
    q = [
        _quantity('equivalent_coulomb_friction', '1', mu, rec['equivalent_coulomb_friction'],
                  None, 'substitution 2: same mean friction stress as m = 0.054 on k = 535.65 '
                  'MPa [E9 FT, Table 3; D, SPEC18]; no published value' + subs,
                  row_verdict=nr,
                  recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('separating_force_n', 'N', bite['separating_force_n'],
                  rec['separating_force_n'], None, 'not given in the paper' + subs,
                  row_verdict=nr, recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('forward_slip_fraction', '1', bite['forward_slip_fraction'],
                  rec['forward_slip_fraction'], None, 'not given in the paper' + subs,
                  row_verdict=nr, recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('contact_length_m', 'm', bite['contact_length_m'], rec['contact_length_m'],
                  None, 'not given in the paper' + subs, row_verdict=nr,
                  recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('strip_modulus_n_m', 'N/m', bite['strip_modulus_n_m'],
                  rec['strip_modulus_n_m'], None,
                  f'no published value; {q_for_measured:.5g} N/m would put the lower loaded '
                  f'symmetric mode at 124.6 Hz [D] (project / that value '
                  f'{bite["strip_modulus_n_m"] / q_for_measured:.3f})' + subs,
                  row_verdict=nr, recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('lower_loaded_symmetric_mode_hz', 'Hz', lower_mode,
                  rec['lower_loaded_symmetric_mode_hz'], TM_LC7_MEASURED_FREQUENCY_HZ,
                  'measured onset frequency (MEASUREMENT, E9 FT, Table 5)' + subs,
                  row_verdict=_band_verdict(lower_mode / TM_LC7_MEASURED_FREQUENCY_HZ),
                  recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('onset_frequency_hz', 'Hz', w['onset_frequency_hz'],
                  rec['onset_frequency_hz'], TM_LC7_MEASURED_FREQUENCY_HZ,
                  'measured onset frequency (MEASUREMENT, E9 FT, Table 5; the paper\'s model '
                  '129 Hz with stress waves, 132 Hz without); bite damping 0.5' + subs,
                  row_verdict=_band_verdict(w['onset_frequency_hz'] /
                                            TM_LC7_MEASURED_FREQUENCY_HZ),
                  recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('critical_exit_speed_m_s', 'm/s', w['critical_exit_speed_m_s'],
                  rec['critical_exit_speed_m_s'], TM_LC7_SPEED_IF_INTERSTAND_M_S,
                  'reading (a): 5.81 m/s [E9 FT, Table 5] is the strip speed between the '
                  'stands, so stand 2 exits at 5.81*324/216 m/s [D]; bite damping 0.5; '
                  'indicative only' + subs, row_verdict='INDICATIVE_ASSUMED_INPUTS',
                  recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('critical_exit_speed_m_s', 'm/s', w['critical_exit_speed_m_s'],
                  rec['critical_exit_speed_m_s'], TM_LC7_MEASURED_SPEED_M_S,
                  'reading (b): 5.81 m/s (MEASUREMENT, E9 FT, Table 5; the paper\'s model 6.42 '
                  'm/s with stress waves, 6.57 m/s without) is stand 2\'s exit speed; bite '
                  'damping 0.5; indicative only' + subs,
                  row_verdict='INDICATIVE_ASSUMED_INPUTS', recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('critical_exit_speed_without_bite_damping_m_s', 'm/s',
                  z['critical_exit_speed_m_s'],
                  rec['critical_exit_speed_without_bite_damping_m_s'], None,
                  'no bite damping (heuristic off); onset in the upper mode' + subs,
                  row_verdict=nr, recorded_on=RECORDED_ON_SPEC18_P1),
        _quantity('onset_frequency_without_bite_damping_hz', 'Hz', z['onset_frequency_hz'],
                  rec['onset_frequency_without_bite_damping_hz'], None,
                  'no bite damping (heuristic off); the upper mode' + subs, row_verdict=nr,
                  recorded_on=RECORDED_ON_SPEC18_P1),
    ]
    sens = [(m_c, _tm_lc7_compare(m_c)['with_bite_damping']) for m_c in TM_LC7_SENSITIVITY_MU]
    sens_text = '; '.join(f'{m_c:g} -> {_fmt_onset(o)}' for m_c, o in sens)
    notes = list(TM_LC7_SUBSTITUTIONS) + [
        f'Substitution 1 gives R\'/R = {bite["contact_radius_ratio"]:.3f} [run].',
        f'Substitution 2: mu = {mu:.6f} at a mean pressure of {eq["mean_pressure_pa"] / 1e6:.1f} '
        f'MPa after {eq["derivations"]} bite derivations [run].',
        'Reference speed, two readings [E9 FT, Table 5 and text]: the paper gives 5.81 m/s as '
        'the recorded critical speed "of the first stand". (a) If 5.81 m/s is the strip speed '
        f'between the stands, stand 2 exits at 5.81*324/216 = '
        f'{TM_LC7_SPEED_IF_INTERSTAND_M_S:.3f} m/s [D]; (b) if it is stand 2\'s exit speed, '
        'the reference is 5.81 m/s. Both are recorded; neither is asserted.',
        'Inputs [E9 FT, Tables 1, 3, 4, 5], stand 2: roll masses 14000 / 38000 kg; "work roll '
        'spring constant" 7.01e10 N/m between work and backup roll; "backup roll spring '
        'constant" 3.64e8 N/m to the housing; damping 0 / 9.54e5 N s/m; 324 -> 216 um; width '
        '0.732 m; work roll radius 0.245 m; k 535.65 MPa, so the mean flow stress sqrt(3)*k '
        '(the project\'s K = 2Y/sqrt(3) = 2k) [D]; tensions 151 / 81 MPa; strip E 200 GPa; '
        'spans 4.725 / 6.6 m.',
        'Bite damping comes from the paper\'s dynamic process model there and from the declared '
        'transit-fraction heuristic of chatter.py here: 0.5 and 0 are both reported.',
        'The paper\'s process equations (3.1)-(3.9) are not coded. The reduced half-space bite '
        'cannot stand in for them either (with rigid rolls and the shear cap as a friction '
        'factor the forward slip falls to 0.004 and the friction march fails '
        '[computed, SPEC18 prototype]).',
    ]
    if z['critical_exit_speed_m_s'] is not None and z['onset_frequency_hz'] is not None:
        no_damping_text = (f'the model is unstable from about {z["critical_exit_speed_m_s"]:.2f} '
                           f'm/s in its upper mode ({z["onset_frequency_hz"]:.0f} Hz)')
    else:
        no_damping_text = f'the scan gives {z["critical_status"]}'
    speed_a = w['critical_exit_speed_m_s'] / TM_LC7_SPEED_IF_INTERSTAND_M_S
    speed_b = w['critical_exit_speed_m_s'] / TM_LC7_MEASURED_SPEED_M_S
    note = ('Comparison of the paper\'s stand structure with the project\'s own bite under the '
            'paper\'s no-flattening assumption, with three substitutions; not a re-run of the '
            'paper\'s model and not a validation of the chatter screen. The frequency agrees '
            'because it is set by the stand and the strip stiffness. The speed depends on the '
            'friction substitution (5.7 to 9.3 m/s for 0.02 to 0.03) and on a damping '
            f'heuristic; without the heuristic {no_damping_text}. Project, bite damping 0.5: '
            f'{_fmt_onset(w)}; without bite damping: '
            f'{_fmt_onset(z)}; speed ratio {speed_a:.3f} on reading (a) and {speed_b:.3f} '
            'on reading (b), '
            'indicative only. Sensitivity to substitution 2 (other Coulomb coefficients, bite '
            f'damping 0.5) [run]: {sens_text} (0.054 is the friction factor misread as a '
            'coefficient). Unloaded modes of this stand: '
            + ', '.join(f'{f:.4f}' for f in chatter.natural_frequencies(stand)['symmetric_hz'])
            + ' Hz [run].')
    inputs = {'stand': dict(TM_LC7_STAND), 'spans': dict(TM_LC7_SPANS),
              'bite_pass': dict(TM_LC7_PASS, friction_coefficient=mu),
              'friction_factor': TM_LC7_FRICTION_FACTOR,
              'shear_yield_pa': TM_LC7_SHEAR_YIELD_PA,
              'roll_youngs_modulus_pa': TM_LC7_ROLL_YOUNGS_MODULUS_PA,
              'roll_poisson_ratio': TM_LC7_ROLL_POISSON_RATIO,
              'speed_range_m_s': list(TM_LC7_SPEED_RANGE_M_S), 'cells': TM_LC7_CELLS,
              'bite_damping_transit_fraction': [0.5, 0.0]}
    return _case('TM-LC7', 'Chatter onset, two-stand steel mill, stand 2 with three '
                 'substitutions', SOURCE_TM_LC7, 'TM-LC7 (= OD-22; E9)',
                 'FT (E9: sections 3-5 and all tables; section 2 skimmed)', 'MEASUREMENT',
                 inputs, notes, q, 'INDICATIVE_ASSUMED_INPUTS', note,
                 ['SUBSTITUTED_RIGID_ROLLS', 'SUBSTITUTED_EQUIVALENT_COULOMB_FRICTION',
                  'SUBSTITUTED_SINGLE_STAND', 'REFERENCE_SPEED_TWO_READINGS',
                  'TANDEM_MILL_OUTSIDE_SINGLE_STAND_MODEL'] + run['flags'])


# ------------------------------------------------- reduced half-space bite (SPEC18 package 4)
# E_s* of the strip thickness spring: 80 GPa is the source's strip modulus of Fig. 9 [E1 FT],
# used here for the planner's addition (the spring); 1e13 Pa = rigid strip, the source's
# assumption. The printed end conditions are the benchmark mode of halfspace_bite (package 3).
HS_STRIP_MODULUS_PA = 80e9
HS_RIGID_STRIP_PA = 1e13
# cross-check of the printed-end family by the research note's own numpy re-implementation
# [computed, re-implementation of E1]: end length um -> W_bar (not a published value)
PRINTED_END_CROSS_CHECK = {21: 88.0, 10: 101.9, 5: 116.6, 2.5: 133.2}
BT_V1_HS_NOTE = (
    'The printed model closes the bite with a pressure step; its load is not defined without an '
    'end length (78 at 40 um, 88.6 at 21 um, 102.6 at 10 um, 117.5 at 5 um, 134.2 at 2.5 um, '
    'computed twice independently). The caption value 118 corresponds to about 5 um; the paper '
    'states an element size of about 21 um. This solver keeps the exit contact zone instead; '
    'its value for a strip rigid in thickness, 88.86, equals the printed model at 21 um. A ratio '
    'to 118 is recorded and not judged. The published contact length (2.14 mm) corresponds to '
    'about 103 in the same family.')
_HS_NOTES = ['Reduced half-space bite (physicroll.halfspace_bite): zone structure selected by '
             'the rules of SPEC18 package 3; the strip thickness spring (planner\'s addition, '
             'not in E1) at the stated E_s*; E_s* = 1e13 Pa is a strip rigid in thickness.',
             _ES_NOTE] + _CONVERSION_NOTES


def _half_space(h0, h1, radius, mu, es, ys=FLECK_YS_PA, er=FLECK_ER_STAR_PA, tb=0.0, tf=0.0):
    """Reduced half-space bite on a BT-S1 case: (W_bar, result) [run]."""
    from .halfspace_bite import solve_half_space_bite
    y = ys * math.sqrt(3) / 2
    e = er * (1 - ROLL_NU_FOR_SOLVER ** 2)
    res = solve_half_space_bite(h0, h1, SOLVER_WIDTH_M, radius, y, mu, tb, tf,
                                roll_youngs_modulus_pa=e, roll_poisson_ratio=ROLL_NU_FOR_SOLVER,
                                strip_plane_strain_modulus_pa=es)
    return fleck_dimensionless_load(res['force_per_width_n_m'], radius, ys, er), res


def _hq(name, unit, project, key, reference, label, verdict, rec_case):
    return _quantity(name, unit, project, RECORDED[rec_case][key], reference, label,
                     row_verdict=verdict, recorded_on=RECORDED_ON_SPEC18_P4)


def _bt_v1_hs():
    from .halfspace_bite import _printed_end_condition_family
    h0, h1 = 20e-6, 15e-6
    w_r, rigid = _half_space(h0, h1, FLECK_RADIUS_M, FLECK_MU, HS_RIGID_STRIP_PA)
    w_s, spring = _half_space(h0, h1, FLECK_RADIUS_M, FLECK_MU, HS_STRIP_MODULUS_PA)
    ys = FLECK_YS_PA
    ng, eye, band = 'REFERENCE_NOT_GRID_INDEPENDENT', 'REFERENCE_READ_BY_EYE', _band_verdict
    cl = BT_V1_CONTACT_LENGTH_E6_M
    q = [
        _hq('w_bar_rigid_strip', '1', w_r, 'w_bar_rigid_strip', 118.0,
            'caption value of Fig. 9 (MODEL_OUTPUT, E1 FT); not grid-independent', ng, 'BT-V1-HS'),
        _hq('w_bar_strip_spring_80_gpa', '1', w_s, 'w_bar_strip_spring_80_gpa', 118.0,
            'caption value of Fig. 9 (MODEL_OUTPUT, E1 FT); not grid-independent', ng, 'BT-V1-HS'),
        _hq('contact_length_rigid_strip_m', 'm', rigid['contact_length_m'],
            'contact_length_rigid_strip_m', cl, 'contact length of the same published solution '
            '(MODEL_OUTPUT, E6 FT, thesis p.54)', band(rigid['contact_length_m'] / cl),
            'BT-V1-HS'),
        _hq('contact_length_strip_spring_80_gpa_m', 'm', spring['contact_length_m'],
            'contact_length_strip_spring_80_gpa_m', cl, 'contact length of the same published '
            'solution (MODEL_OUTPUT, E6 FT, thesis p.54)', band(spring['contact_length_m'] / cl),
            'BT-V1-HS'),
        _hq('peak_pressure_over_ys_rigid_strip', '1', rigid['max_pressure_pa'] / ys,
            'peak_pressure_over_ys_rigid_strip', 7.7, 'about 7.7, Fig. 9 read by eye by the '
            'research note (E1 FT figure)', eye, 'BT-V1-HS'),
        _hq('peak_pressure_over_ys_strip_spring_80_gpa', '1', spring['max_pressure_pa'] / ys,
            'peak_pressure_over_ys_strip_spring_80_gpa', 7.7, 'about 7.7, Fig. 9 read by eye',
            eye, 'BT-V1-HS'),
        _hq('peak_position_rigid_strip_m', 'm', rigid['peak_pressure_position_m'],
            'peak_position_rigid_strip_m', 0.41e-3, 'about +0.41 mm, Fig. 9 read by eye', eye,
            'BT-V1-HS'),
        _hq('peak_position_strip_spring_80_gpa_m', 'm', spring['peak_pressure_position_m'],
            'peak_position_strip_spring_80_gpa_m', 0.41e-3, 'about +0.41 mm, Fig. 9 read by '
            'eye', eye, 'BT-V1-HS'),
        _hq('contact_start_rigid_strip_m', 'm', rigid['contact_start_m'],
            'contact_start_rigid_strip_m', -1.18e-3, 'entry about -1.18 mm, Fig. 9 read by eye',
            eye, 'BT-V1-HS'),
        _hq('contact_end_rigid_strip_m', 'm', rigid['contact_end_m'], 'contact_end_rigid_strip_m',
            0.95e-3, 'exit about +0.95 mm, Fig. 9 read by eye', eye, 'BT-V1-HS'),
        _hq('no_slip_zone_length_rigid_strip_m', 'm', rigid['flat_zone_length_m'],
            'no_slip_zone_length_rigid_strip_m', None, 'regime: the figure shows regime II/III '
            '(a no-slip zone); the project finds a foil structure with a no-slip zone '
            f'({rigid["zone_structure"]}): consistent, no number to compare', NO_REFERENCE_VALUE,
            'BT-V1-HS'),
    ]
    rows = _printed_end_condition_family(h0, h1, SOLVER_WIDTH_M, FLECK_RADIUS_M,
                                         ys * math.sqrt(3) / 2, FLECK_MU, 0.0, 0.0,
                                         roll_youngs_modulus_pa=FLECK_ER_STAR_PA *
                                         (1 - ROLL_NU_FOR_SOLVER ** 2),
                                         roll_poisson_ratio=ROLL_NU_FOR_SOLVER,
                                         end_lengths_m=(40e-6, 21e-6, 10e-6, 5e-6, 2.5e-6))
    family = {}
    for row in rows:
        um = round(row['end_length_m'] * 1e6, 1)
        um = int(um) if um == int(um) else um
        w = fleck_dimensionless_load(row['force_per_width_n_m'], FLECK_RADIUS_M, ys,
                                     FLECK_ER_STAR_PA)
        family[um] = w
        cross = PRINTED_END_CROSS_CHECK.get(um)
        label = (f'printed end conditions, end length {um} um (benchmark mode); no published '
                 'value' + (f'; cross-check {cross} [computed, re-implementation of E1], ratio '
                            f'{w / cross:.3f}' if cross else ''))
        q.append(_hq(f'w_bar_printed_end_{um}_um', '1', w, f'w_bar_printed_end_{um}_um', None,
                     label, NO_REFERENCE_VALUE, 'BT-V1-HS'))
    notes = ['Every input as BT-V1 (E1 FT, Fig. 9).'] + _HS_NOTES + [
        'Printed end conditions: one pressure element of the stated length outside each end, '
        'strip rigid, structure A B F (benchmark mode, never used by the engine).']
    flags = ['MODEL_TO_MODEL_REFERENCE', 'REFERENCE_NOT_GRID_INDEPENDENT',
             'CONSISTENT_REGIME_WITH_FIGURE' if rigid['regime'] == 'foil'
             else 'REGIME_DIFFERS_FROM_FIGURE']
    note = BT_V1_HS_NOTE + (f' [run] W_bar {w_r:.3f} (rigid strip), {w_s:.3f} (80 GPa spring); '
                            f'printed-end family {family[40]:.2f} to {family[2.5]:.2f}.')
    case = _case('BT-V1-HS', 'Foil bite, published case in the reduced half-space bite',
                 SOURCE_BT_S1, 'BT-S1 (= E1)', 'FT', 'MODEL_OUTPUT',
                 _fleck_inputs(h0, h1, FLECK_RADIUS_M, FLECK_MU), notes, q, ng, note, flags)
    return case


def _bt_v2_hs(case_id, radius):
    h0 = 73e-6
    h1 = h0 * (1 - 0.57)
    mu = 0.026
    tb, tf = 0.107 * FLECK_YS_PA, 0.132 * FLECK_YS_PA
    w, res = _half_space(h0, h1, radius, mu, HS_STRIP_MODULUS_PA, tb=tb, tf=tf)
    q = [_hq('w_bar', '1', w, 'w_bar', 58.0, 'measured W_bar, AA1100 third foil pass '
             '(MEASUREMENT, E1 FT, Fig. 8)', 'INDICATIVE_ASSUMED_INPUTS', case_id)]
    notes = [f'Roll radius {radius * 1e3:g} mm ASSUMED: ' + _BT_V2_UNSTATED_NOTE,
             'Friction 0.026 was inferred by the authors from this measured load.'] + _HS_NOTES
    return _case(case_id, f'Foil mill point, reduced half-space bite, R {radius * 1e3:g} mm '
                 'assumed', SOURCE_BT_S1, 'BT-S1 (= E1)', 'FT', 'MEASUREMENT',
                 _fleck_inputs(h0, h1, radius, mu, tb=tb, tf=tf), notes, q,
                 'INDICATIVE_ASSUMED_INPUTS', f'W_bar {w:.2f} against measured 58 with an '
                 f'assumed radius ({res["zone_structure"]}); indicative only.',
                 ['ASSUMED_ROLL_RADIUS', 'FRICTION_INFERRED_FROM_REFERENCE_LOAD'])


def _bt_v3_fig1_hs():
    w, res = _half_space(140e-6, 70e-6, FLECK_RADIUS_M, FLECK_MU, HS_STRIP_MODULUS_PA)
    q = [_hq('w_bar', '1', w, 'w_bar', 50.0, '"about 50", read by eye by the bite report from '
             'the r = 50 % curve of Fig. 4 (FIGURE_READ_BY_EYE)', 'REFERENCE_READ_BY_EYE',
             'BT-V3-FIG1-140UM-HS')]
    return _case('BT-V3-FIG1-140UM-HS', 'Regime I case of Fig. 1, reduced half-space bite',
                 SOURCE_BT_S1, 'BT-S1 (= E1)', 'FT; reference read by eye from Fig. 4',
                 'FIGURE_READ_BY_EYE', _fleck_inputs(140e-6, 70e-6, FLECK_RADIUS_M, FLECK_MU),
                 _HS_NOTES, q, 'REFERENCE_READ_BY_EYE',
                 f'W_bar {w:.2f} ({res["zone_structure"]}) against a reference read by eye.',
                 ['REFERENCE_READ_BY_EYE'])


def _bt_v3_eq29_hs():
    """The regime boundary of the reduced half-space bite against eq. 29 of E1."""
    q, flags, ok = [], [], True
    for red, thick, thin in ((0.5, 54, 52), (0.25, 34, 32), (0.10, 28, 26)):
        h0c = fleck_regime_boundary_entry_gauge_m(FLECK_RADIUS_M, red, FLECK_MU, FLECK_YS_PA,
                                                  FLECK_ER_STAR_PA)
        verdict = 'CONSISTENT_REGIME' if red >= 0.25 else 'RECORDED_DISCREPANCY'
        for gauge, want in ((thick, 'conventional'), (thin, 'foil')):
            _, res = _half_space(gauge * 1e-6, gauge * 1e-6 * (1 - red), FLECK_RADIUS_M,
                                 FLECK_MU, HS_STRIP_MODULUS_PA)
            if res['regime'] != want:
                ok = False
                flags.append(f'REGIME_AT_{gauge}_UM_R_{red:g}_IS_{res["regime"].upper()}')
            name = (f'entry_gauge_r{int(red * 100):02d}_'
                    + ('without' if want == 'conventional' else 'with') + '_no_slip_zone_m')
            q.append(_hq(name, 'm', gauge * 1e-6, name, h0c,
                         f'eq. 29 of E1 (PUBLISHED_FORMULA, FT): h_0c {h0c * 1e6:.1f} um for r '
                         f'{red:g}; project structure {res["zone_structure"]} at {gauge} um',
                         verdict, 'BT-V3-EQ29-HS'))
    if not ok:
        flags.append('PROJECT_REGIME_DISAGREES_WITH_THE_PLANNER_BRACKETS')
    note = ('No-slip zone absent at 54 / 34 / 28 um and present at 52 / 32 / 26 um for r 0.5 / '
            '0.25 / 0.10 [run]; eq. 29 gives 51.2 / 36.2 / 22.9 um. For r 0.5 and 0.25 the '
            'bracket lies 2-5 % above and 6-12 % below eq. 29 (consistent); for r 0.10 it lies '
            '14-22 % above (recorded discrepancy).')
    return _case('BT-V3-EQ29-HS', 'Regime boundary of the reduced half-space bite, eq. 29',
                 SOURCE_BT_S1, 'BT-S1 (= E1)', 'FT', 'PUBLISHED_FORMULA',
                 {'friction_coefficient': FLECK_MU, 'work_roll_radius_m': FLECK_RADIUS_M,
                  'plane_strain_yield_pa': FLECK_YS_PA,
                  'roll_plane_strain_modulus_pa': FLECK_ER_STAR_PA,
                  'strip_plane_strain_modulus_pa': HS_STRIP_MODULUS_PA}, _HS_NOTES, q,
                 'CONSISTENT_REGIME', note, flags)


def _bt_x29_load_exponent_hs():
    from .halfspace_bite import derive_bite_response_half_space
    y = FLECK_YS_PA * math.sqrt(3) / 2
    _, state = derive_bite_response_half_space(
        chatter.BitePass(20e-6, 15e-6, SOLVER_WIDTH_M, FLECK_RADIUS_M, y, FLECK_MU, 0.0, 0.0),
        roll_youngs_modulus_pa=FLECK_ER_STAR_PA * (1 - ROLL_NU_FOR_SOLVER ** 2),
        roll_poisson_ratio=ROLL_NU_FOR_SOLVER, strip_plane_strain_modulus_pa=HS_STRIP_MODULUS_PA,
        with_state=True)
    e = state['extra']['load_exponent_in_friction']
    eye = 'REFERENCE_READ_BY_EYE'
    label = ('of the range 2 to 2.6 the bite report derives from the master curve (slope read '
             'by eye) [BT-S1 FT as restated in gap-bite-tribology.md]')
    q = [_hq('load_exponent_in_friction', '1', e, 'load_exponent_in_friction', 2.0,
             'lower end ' + label, eye, 'BT-X29-LOAD-EXPONENT-HS'),
         _hq('load_exponent_in_friction', '1', e, 'load_exponent_in_friction', 2.6,
             'upper end ' + label, eye, 'BT-X29-LOAD-EXPONENT-HS')]
    inside = 2.0 <= e <= 2.6
    return _case('BT-X29-LOAD-EXPONENT-HS', 'Load exponent in friction, published case',
                 SOURCE_BT_S1, 'BT-S1 (= E1)', 'FT; slope read by eye', 'FIGURE_READ_BY_EYE',
                 _fleck_inputs(20e-6, 15e-6, FLECK_RADIUS_M, FLECK_MU), _HS_NOTES, q, eye,
                 f'd ln W / d ln mu = {e:.3f} [run] ' + ('inside' if inside else 'outside') +
                 ' the range 2 to 2.6 read from the master curve.',
                 ['INSIDE_READ_RANGE' if inside else 'OUTSIDE_READ_RANGE'])


# ------------------------------------------------------- oil and film (SPEC18 package 5)
E6_FILM_SPEEDS_M_S = (30.0, 10.0, 5.0, 3.0, 1.0)
E6_FILM_UM = (0.323, 0.108, 0.054, 0.032, 0.011)     # h_w, MODEL_OUTPUT [E6 FT, Table 4.2]
E6_INLET_SLOPE = 0.0058                              # published inlet slope [E6 FT]
E6_STRIP_SPEED_FRACTION = 0.88                       # ASSUMED (note: 0.93-0.96 of u_r mean)


def _pq(name, unit, project, rec_key, reference, label, verdict, case_id):
    return _quantity(name, unit, project, RECORDED[case_id][rec_key], reference, label,
                     row_verdict=verdict, recorded_on=RECORDED_ON_SPEC18_P5)


def _bt_g3_film_e6():
    from . import bite_tribology as bt
    lub = bt.Lubricant(1.0e-3, 333.15, 0.015, 1.0e-8, name='thesis foil-case oil')
    radius = 5e-6 / E6_INLET_SLOPE ** 2
    q = []
    for u, ref in zip(E6_FILM_SPEEDS_M_S, E6_FILM_UM):
        res = bt.inlet_film_thickness(
            lub, roll_surface_speed_m_s=u, strip_entry_speed_m_s=E6_STRIP_SPEED_FRACTION * u,
            entry_thickness_m=20e-6, exit_thickness_m=15e-6, contact_radius_m=radius,
            plane_strain_yield_pa=230e6, back_tension_pa=0.0, inlet_temperature_k=333.15)
        key = f'film_thickness_{u:g}_m_s_m'
        q.append(_pq(key, 'm', res['film_thickness_m'], key, ref * 1e-6,
                     f'h_w at {u:g} m/s (MODEL_OUTPUT, E6 FT, Table 4.2)',
                     'INDICATIVE_ASSUMED_INPUTS', 'BT-G3-FILM-E6-T42'))
    notes = ['Oil 1.0e-3 Pa s at 60 C, 1.0e-8 /Pa, plane-strain yield 230 MPa, no tension; '
             'contact radius 5e-6/0.0058^2 = 0.148633 m so that the inlet angle is the published '
             'slope 0.0058 (E6 FT).',
             'Strip entry speed 0.88 of the roll speed ASSUMED: the research note reproduces the '
             'table with a mean speed of 0.93 to 0.96 of the roll speed.',
             'Project: bite_tribology.inlet_film_thickness without the thermal factor.']
    return _case('BT-G3-FILM-E6-T42', 'Inlet film of the thesis foil case (Table 4.2)',
                 'Sutcliffe (1989) PhD thesis, Cambridge (E6)', 'E6', 'FT', 'MODEL_OUTPUT', {
                     'viscosity_pa_s': 1.0e-3, 'pressure_viscosity_coefficient_per_pa': 1.0e-8,
                     'plane_strain_yield_pa': 230e6, 'contact_radius_m': radius,
                     'strip_entry_speed_fraction': E6_STRIP_SPEED_FRACTION}, notes, q,
                 'INDICATIVE_ASSUMED_INPUTS', 'The smooth inlet film formula against the '
                 'thesis table with one assumed speed ratio; a software comparison of the same '
                 'closed form, not a check of the film physics.', ['ASSUMED_STRIP_SPEED_RATIO'])


def _bt_v4_film():
    from . import bite_tribology as bt
    lub = bt.Lubricant(2.5e-3, 313.15, 0.015, 1.2e-8, name='E4 Table I oil')
    q = []
    for u, ref in ((5.0, 0.22), (40.0, 1.76)):
        res = bt.inlet_film_thickness(
            lub, roll_surface_speed_m_s=u, strip_entry_speed_m_s=0.5 * u,
            entry_thickness_m=50e-6, exit_thickness_m=25e-6, contact_radius_m=0.135,
            plane_strain_yield_pa=150e6, back_tension_pa=20e6, inlet_temperature_k=313.15)
        key = f'film_ratio_{u:g}_m_s'
        q.append(_pq(key, '1', res['film_thickness_m'] / 0.3e-6, key, ref,
                     f'film ratio at {u:g} m/s (MODEL_OUTPUT, BT-S3 EX)',
                     'INDICATIVE_ASSUMED_INPUTS', 'BT-V4-FILM'))
    notes = ['50 -> 25 um, plane-strain yield 150 MPa, tensions 20 MPa, R 135 mm, oil 2.5e-3 Pa s '
             'and 1.2e-8 /Pa, composite roughness 0.3 um [E4 EX, Table I].',
             'Roll surface speed = the quoted speed, strip entry speed half of it, contact radius '
             '= R, inlet 40 C: ASSUMED.']
    return _case('BT-V4-FILM', 'Film ratio of the E4 foil pass (film only)',
                 'Sutcliffe & Montmitonnet (2001) (E4 = BT-S3)', 'BT-S3 (= E4)', 'EX',
                 'MODEL_OUTPUT', {'entry_thickness_m': 50e-6, 'exit_thickness_m': 25e-6,
                                  'composite_roughness_m': 0.3e-6}, notes, q,
                 'INDICATIVE_ASSUMED_INPUTS', 'Film ratio only; the load and slip curves of the '
                 'source are not encoded.', ['ASSUMED_SPEEDS_AND_INLET_TEMPERATURE'])


def _a9_pressure_laws():
    from . import bite_tribology as bt
    eta0, alpha, t = 1.409e-3, 10.40e-9, 313.15
    laws = {'barus': bt.Lubricant(eta0, t, 0.0155, alpha),
            'roelands': bt.Lubricant(eta0, t, 0.0155, alpha, pressure_law='roelands')}
    measured = ((100e6, 3.985e-3, 'viscometer'), (625e6, 2.5, 'disc machine'),
                (945e6, 15.0, 'disc machine'), (1510e6, 740.0, 'disc machine'))
    q = []
    for law, lub in laws.items():
        for p, ref, how in measured:
            v = lub.dynamic_viscosity_pa_s(t, p)
            key = f'viscosity_{law}_{p / 1e6:g}_mpa_pa_s'
            q.append(_pq(key, 'Pa s', v, key, ref,
                         f'measured at {p / 1e6:g} MPa and 40 C, {how} (MEASUREMENT, E6 FT)',
                         _band_verdict(v / ref), 'A9-PRESSURE-LAWS-KEROSINE'))
    z = laws['roelands'].roelands_index(t)
    notes = ['Somentor 31, a kerosine base oil without additives (not a plant\'s rolling oil), '
             '40 C: eta0 1.409e-3 Pa s, alpha 10.40e-9 /Pa [E6 FT, Table 2.1].',
             f'Roelands index from the low-pressure slope [E5 FT (4.194)]: z = {z:.6f} [run].']
    note = ('Neither law carries this oil from the inlet to bite pressure: Barus is 0.37 to 12.6 '
            'times the measured value above 100 MPa, Roelands with the index from the '
            'low-pressure slope 0.03 to 0.08 times (low by a factor 12 to 30). Barus stays the '
            'default; enter roelands_z or a Barus coefficient fitted at the pressure of interest '
            'and read any valley friction as an order of magnitude.')
    return _case('A9-PRESSURE-LAWS-KEROSINE', 'Viscosity against pressure: Barus and Roelands '
                 'on a kerosine base oil', 'Sutcliffe (1989) thesis (E6); Boemer (2020) thesis '
                 '(E5, Roelands form)', 'E6, E5', 'FT', 'MEASUREMENT',
                 {'viscosity_pa_s': eta0, 'pressure_viscosity_coefficient_per_pa': alpha,
                  'temperature_k': t}, notes, q, 'RECORDED_DISCREPANCY', note,
                 ['ONE_OIL_WITH_DATA'])


def _bt_g3_crushing_laws():
    """The four transcribed crushing laws against the thesis's theory values [E6 FT p.38]."""
    from . import asperity_contact as ac
    laws = {'thesis_fit_eq_3_20': lambda a, p: ac.crushing_rate_thesis(a, p),
            'korzekwa_regression': lambda a, p: ac.crushing_rate_from_strain_rate(
                ac.plastic_strain_rate_korzekwa(a, ac.hardness_from_mean_pressure(a, p))),
            'marsault_form': lambda a, p: ac.crushing_rate_from_strain_rate(
                ac.plastic_strain_rate_marsault(a, ac.hardness_from_mean_pressure(a, p))),
            'wilson_sheu_fit': lambda a, p: ac.crushing_rate_from_strain_rate(
                ac.plastic_strain_rate_wilson_sheu(a, ac.hardness_from_mean_pressure(a, p)))}
    refs = {1.0: (1.47, 0.67), 0.6: (0.16, 0.32)}   # (new field, Wilson & Sheu's field)
    q = []
    for name, fun in laws.items():
        for p_ in (1.0, 0.6):
            ref = refs[p_][1] if name == 'wilson_sheu_fit' else refs[p_][0]
            key = f'w_{name}_a050_p{int(p_ * 10):02d}'
            q.append(_quantity(key, '1', fun(0.5, p_), RECORDED['BT-G3-CRUSHING-LAWS'][key],
                               ref, f'theory value at A 0.5, p_bar/2k {p_:g} '
                               + ("(Wilson & Sheu's field)" if name == 'wilson_sheu_fit'
                                  else '(new velocity field)') + ' (MODEL_OUTPUT, E6 FT p.38)',
                               recorded_on=RECORDED_ON_SPEC18_P6))
    notes = ['Laws: the thesis fit [E6 FT (3.20), clipped to 0.05-2.5], the regression of '
             'Korzekwa et al.\'s results [E5 FT (4.97)-(4.100)], the Marsault form [E5 FT '
             '(4.96)], Wilson & Sheu\'s fit [E5 FT (4.92)]; W = 1/E_p, p_bar/2k = A*H_a/2 '
             '[derived].',
             'physicroll/asperity_contact.py; nothing in the engine uses these functions.']
    return _case('BT-G3-CRUSHING-LAWS', 'Asperity crushing laws against the thesis theory '
                 'values', 'Sutcliffe (1989) thesis (E6); Boemer (2020) thesis (E5)', 'E6, E5',
                 'FT', 'MODEL_OUTPUT', {'contact_area_ratio': 0.5,
                                        'p_over_2k': [1.0, 0.6]}, notes, q,
                 'RECORDED_DISCREPANCY', 'The transcribed fits do not agree with one another or '
                 'with the theory values away from one point; they are not assembled into a '
                 'model.', ['NOT_ASSEMBLED_INTO_A_MODEL'])


# ------------------------------------------- friction identified (SPEC18 package 7, BT-G6)
BT_V2_MEASURED_W_BAR = 58.0     # measured W_bar, AA1100 third foil pass [E1 FT, Fig. 8]


def _bt_v2_friction_hs():
    """BT-V2 inverted: the friction with which the reduced half-space bite reproduces the
    measured W_bar 58, for the two assumed roll radii [run, band_process.identify_record]."""
    from . import band_process as bproc
    from .halfspace_bite import solve_half_space_bite
    h0 = 73e-6
    h1 = h0 * (1 - 0.57)
    tb, tf = 0.107 * FLECK_YS_PA, 0.132 * FLECK_YS_PA
    y = FLECK_YS_PA * math.sqrt(3) / 2
    rec, q, parts = RECORDED['BT-V2-FRICTION-HS'], [], []
    for radius in (0.089, 0.135):
        mm = round(radius * 1e3)
        warm = [None]

        def solve(mu, scale, radius=radius, warm=warm):
            res, sol = solve_half_space_bite(
                h0, h1, SOLVER_WIDTH_M, radius, y * scale, mu, tb, tf,
                roll_youngs_modulus_pa=FLECK_ER_STAR_PA * (1 - ROLL_NU_FOR_SOLVER ** 2),
                roll_poisson_ratio=ROLL_NU_FOR_SOLVER,
                strip_plane_strain_modulus_pa=HS_STRIP_MODULUS_PA, warm_start=warm[0],
                with_solution=True)
            warm[0] = sol
            return {'force_n': res['separating_force_n'],
                    'forward_slip_fraction': res['forward_slip_fraction'],
                    'torque_per_work_roll_nm': res['torque_per_work_roll_nm'],
                    'zone_structure': res['zone_structure']}
        solver = bproc._Solver(solve)
        force = BT_V2_MEASURED_W_BAR * radius * FLECK_YS_PA ** 2 / FLECK_ER_STAR_PA
        found = bproc._secant_force(solver, 0.026, force)
        mu = found['value']
        st = solver(mu)
        q.append(_quantity(f'friction_from_force_r{mm}', '1', mu, rec[f'friction_r{mm}'], 0.026,
                           'friction the source infers with its own model from the same '
                           'measured load (MODEL_OUTPUT, E1 FT); "about 0.03" from mill tests',
                           row_verdict='INDICATIVE_ASSUMED_INPUTS',
                           recorded_on=RECORDED_ON_SPEC18_P7))
        q.append(_quantity(f'forward_slip_at_friction_r{mm}', '1', st['forward_slip_fraction'],
                           rec[f'forward_slip_r{mm}'], None, 'no published value',
                           recorded_on=RECORDED_ON_SPEC18_P7))
        parts.append(f'R {mm} mm: mu_F {mu:.5f} ({st["zone_structure"]}, forward slip '
                     f'{st["forward_slip_fraction"]:.4f}, {found["solves"]} solves)')
    notes = ['Inputs as BT-V2-R89-HS / BT-V2-R135-HS (73 -> 31.39 um, tensions 0.107 and 0.132 '
             'Y_s, Y_s 230 MPa, E_R* 230 GPa, E_s* 80 GPa); the measured W_bar 58 is the target; '
             'the roll radius is ASSUMED (89 or 135 mm).',
             'Secant in ln(mu) from 0.026, tolerance 1e-4 relative in force '
             '(band_process.identify_record, step 1).',
             'The source\'s 0.026 comes from its own model on the same load: the comparison is '
             'model to model, not a measurement of friction.'] + _HS_NOTES
    return _case('BT-V2-FRICTION-HS', 'Friction identified from the measured BT-V2 load, '
                 'reduced half-space bite', SOURCE_BT_S1, 'BT-S1 (= E1)', 'FT', 'MODEL_OUTPUT',
                 _fleck_inputs(h0, h1, 0.089, 0.026, tb=tb, tf=tf), notes, q,
                 'INDICATIVE_ASSUMED_INPUTS', '; '.join(parts) + '; indicative only (assumed '
                 'radius).', ['ASSUMED_ROLL_RADIUS', 'MODEL_TO_MODEL_REFERENCE'])


# --------------------------------------------- computed bite heat partition (SPEC18 package 9)
TM_LA19_MEASURED_STRIP_SHARE = (0.11, 0.33)     # MEASUREMENT, abstract only [TM-LA19 AB]


def _tm_la19_heat_split():
    """The computed strip share of the bite heat against the measured foil-mill range."""
    from . import bite_tribology as bt
    kw = dict(plastic_power_per_width_w_m=1.0, friction_power_per_width_w_m=0.0,
              contact_length_m=2e-3, roll_surface_speed_m_s=10.0, exit_thickness_m=24e-6,
              exit_speed_m_s=10.0, entry_thickness_m=36e-6, strip_entry_temperature_k=300.0,
              roll_entry_surface_temperature_k=300.0, roll_conductivity_w_mk=43.0,
              roll_density_kg_m3=7200.0, roll_specific_heat_j_kgk=500.0)
    rec, q, parts = RECORDED['TM-LA19-HEAT-SPLIT'], [], []
    for key, hc, label in (('perfect_contact', 1e12, 'perfect contact (conductance 1e12)'),
                           ('film_70nm_k0125', 0.125 / 70e-9,
                            '70 nm film, oil 0.125 W/mK (ambient [E6 FT])'),
                           ('film_70nm_k025', 0.25 / 70e-9,
                            '70 nm film, oil 0.25 W/mK (in the nip [E6 FT])')):
        f = bt.heat_partition(interface_conductance_w_m2k=hc, **kw)[
            'strip_heat_fraction_computed']
        parts.append(f'{label}: {f:.4f}')
        for end, ref in zip(('low', 'high'), TM_LA19_MEASURED_STRIP_SHARE):
            q.append(_quantity(f'strip_share_{key}_vs_{end}_end', '1', f, rec[key], ref,
                               f'{label}; against the {end} end of the measured strip share '
                               '0.11-0.33 (MEASUREMENT, AB; gauge and speed not in the '
                               'abstract)', row_verdict='INDICATIVE_ASSUMED_INPUTS',
                               recorded_on=RECORDED_ON_SPEC18_P9))
    notes = ['Function inputs: exit thickness 24 um (entry 36 um, not used without a strip '
             'conductivity), exit speed = roll surface speed = 10 m/s, contact length 2 mm, '
             'roll k 43 W/mK, density 7200 kg/m3, specific heat 500 J/kgK (the thermal '
             'report\'s own check case), equal entry temperatures, 1 W/m of plastic work.',
             'Film thickness 70 nm and the oil conductivities are assumed; the measured range is '
             'a net balance on a foil mill whose gauge and speed the abstract does not give.']
    return _case('TM-LA19-HEAT-SPLIT', 'Strip share of the bite heat, computed interface model '
                 'against the measured foil-mill range', 'Measured heat partition on a foil mill '
                 '(abstract) [TM-LA19 AB; PT-T16]', 'TM-LA19', 'AB', 'MEASUREMENT',
                 kw, notes, q, 'INDICATIVE_ASSUMED_INPUTS',
                 '; '.join(parts) + '; inside the measured range; film thickness and '
                 'conductivity are assumed.', ['ASSUMED_FILM_AND_CONDUCTIVITY'])


# ---------------------------------------- spray coefficient calibration (SPEC18 package 11)
def _tm_la8_spray_fit():
    """Reference record only: published spray coefficients fitted to measured cambers; the
    inputs of that fit are not recorded, so nothing is run."""
    q = [_quantity(f'fitted_spray_htc_{end}_w_m2k', 'W/m2K', None, None, ref,
                   f'{end} end of 17.5-22 kW/m2K fitted to measured thermal cambers of a hot '
                   'aluminium mill, water or emulsion (MODEL_OUTPUT of a fit, TM-LA8 EX); basis '
                   'of the coefficient (circumferential mean or jet zone) not established',
                   row_verdict='REFERENCE_ONLY_INPUTS_NOT_RECORDED')
         for end, ref in (('low', 17500.0), ('high', 22000.0))]
    notes = ['The routine band_thermal.calibrate_spray_coefficient fits the circumferential-mean '
             'coefficient of this model for one mill; the published fit is of another model, '
             'mill and coolant, with inputs not recorded: nothing to run, no comparison.']
    return _case('TM-LA8-SPRAY-FIT', 'Spray coefficient fitted to measured thermal cambers '
                 '(reference only)', 'Spray coefficient calibration on a hot aluminium mill '
                 '[TM-LA8 EX]', 'TM-LA8', 'EX', 'MODEL_OUTPUT', {}, notes, q,
                 'REFERENCE_ONLY_INPUTS_NOT_RECORDED',
                 'Reference only: the published fit\'s inputs are not recorded and its basis is '
                 'not established; the project value is not computed.',
                 ['INPUTS_NOT_RECORDED', 'SPRAY_COEFFICIENT_BASIS_NOT_COMPARABLE'])


# ------------------------------------- foil wrinkling factor (SPEC19 package 12, G11)
def _ss_v14_foil_factor():
    """Reference record only: the ratio of the measured critical misalignment to the
    isolated-span prediction for wide foil; the tension and geometry of the trials are not in
    the reports, so the project's critical misalignment is not computed for them."""
    q = [_quantity(name, '1', None, None, ref, label,
                   row_verdict='REFERENCE_ONLY_INPUTS_NOT_RECORDED')
         for name, ref, label in (
             ('aluminium_foil_factor', 15.0, 'measured / isolated-span critical misalignment, '
              'aluminium foil below 25 um wider than 0.6-1 m (MEASUREMENT, SS-S55 EX)'),
             ('copper_foil_factor_low', 7.0, 'low end of 7-10, copper foil (SS-S55 EX)'),
             ('copper_foil_factor_high', 10.0, 'high end of 7-10, copper foil (SS-S55 EX)'))]
    notes = ['strip_shape.span_lateral_stress quotes these factors beside the critical '
             'misalignments (foil_factor_context) and applies them to no threshold; the '
             'tension, span and roller geometry of the trials are not in the reports: nothing to '
             'run, no comparison.']
    return _case('SS-V14', 'Foil wrinkling against roller misalignment (reference only)',
                 'Walker, Cole, Zagar & Quass (2011), wrinkling of foils [SS-S55 EX]', 'SS-S55',
                 'EX', 'MEASUREMENT', {}, notes, q, 'REFERENCE_ONLY_INPUTS_NOT_RECORDED',
                 'Reference only: the isolated-span model under-predicts the misalignment that '
                 'wrinkles wide foil by these factors; trial inputs not recorded.',
                 ['INPUTS_NOT_RECORDED'])


# ------------------------------------- speed effect on foil gauge (SPEC19 package 13)
def _bt_g13_speed_effect():
    """Reference record only: the published speed effect on a foil pass (load ratio up to 40
    between 10 and 40 m/s, model results) is in figure curves that are not digitised, so the
    project's dh/du at constant force and tension is not compared."""
    q = [_quantity('load_ratio_10_to_40_m_s', '1', None, None, 40.0,
                   'upper end of the load ratio between 10 and 40 m/s, aluminium foil 50 -> 25 '
                   'um (MODEL_OUTPUT, BT-V4 [BT-S3 EX], Figs 6-7)',
                   row_verdict='REFERENCE_ONLY_INPUTS_NOT_RECORDED')]
    notes = ['foil_gauge.speed_sensitivity gives dh/du at constant force and constant tension '
             'from the selected bite and the friction closure\'s speed slope; the published '
             'curves of load and slip against speed are not digitised and the friction '
             'distribution through the bite is not modelled: nothing to run, no comparison.']
    return _case('BT-G13-SPEED-EFFECT', 'Speed effect on a foil pass (reference only)',
                 'Sutcliffe & Montmitonnet (2001), Table I, Figs 6-7 [BT-S3 EX]', 'BT-S3', 'EX',
                 'MODEL_OUTPUT', {}, notes, q, 'REFERENCE_ONLY_INPUTS_NOT_RECORDED',
                 'Reference only: the speed curves are not digitised; the project value is '
                 'not computed for this case.', ['INPUTS_NOT_RECORDED'])


# ------------------------------------------------ flatness loop (SPEC19 package 4, G5)
SS_V8_PUBLISHED_BAND_I_UNITS = 6.0    # "within 6 I-units around a 30 I-unit target at steady
#                                       speed", 2 x 6.5 um foil [SS-S31 EX; MEASUREMENT]


def _ss_v8_loop():
    """The battery-foil demo's simulated loop (committed artifact) against the published control
    band of a foil mill: order of magnitude only (a synthetic mill, the tool's own law)."""
    import json
    from pathlib import Path
    path = (Path(__file__).resolve().parents[1] / 'artifacts' / 'band_diagnosis'
            / 'battery-foil-demo.result.json')
    project, src = None, 'artifact not present (installed package): project value not read'
    if path.is_file():
        fc = (json.loads(path.read_text(encoding='utf-8')).get('width') or {}).get(
            'flatness_control') or {}
        project = (fc.get('final') or {}).get('max_abs_residual_i_units')
        src = (f'width.flatness_control of the committed battery-foil artifact, status '
               f'{fc.get("status")}')
    q = [_quantity('final_largest_zone_residual', 'I-units', project,
                   RECORDED['SS-V8-LOOP']['final_largest_zone_residual'],
                   SS_V8_PUBLISHED_BAND_I_UNITS,
                   'published control band of 6 I-units around a 30 I-unit target at steady '
                   'speed on 2 x 6.5 um foil (MEASUREMENT, SS-S31 EX); project: the largest zone '
                   'residual (after the low-order part) at the end of the simulated loop',
                   recorded_on=RECORDED_ON_SPEC29_A12)]
    notes = [src, 'The mill, the valves and the control law are the tool\'s own (synthetic demo '
                  'inputs, an analyst control law); the published mill, gauge and controller '
                  'differ. Order of magnitude only.']
    return _case('SS-V8-LOOP', 'Simulated flatness loop against a published foil-mill control '
                 'band', 'Flatness control on a foil mill [SS-S31 EX]', 'SS-S31', 'EX',
                 'MEASUREMENT', {'demo': 'battery_foil', 'valve_levels': '5 % steps'}, notes, q,
                 'INDICATIVE_ASSUMED_INPUTS', 'A synthetic mill with the tool\'s own control law '
                 'against a measured band on another mill: order of magnitude only.',
                 ['ANALYST_CONTROL_LAW', 'SYNTHETIC_MILL'])


def _a6_zone_time_constant():
    """The battery-foil demo's emulated zone step test (committed artifact): the first-order
    constant a 20 s test would fit, roll growth alone and as measured hot, against the
    published 20 s. Order of magnitude only (synthetic mill, assumed coupling and filter)."""
    import json
    from pathlib import Path
    path = (Path(__file__).resolve().parents[1] / 'artifacts' / 'band_diagnosis'
            / 'battery-foil-demo.result.json')
    vals, src = {}, 'artifact not present (installed package): project values not read'
    if path.is_file():
        zt = (json.loads(path.read_text(encoding='utf-8')).get('width') or {}).get(
            'zone_step_test') or {}
        for name in ('roll_growth_only', 'as_measured_hot'):
            fits = ((zt.get('series') or {}).get(name) or {}).get('fits') or []
            f = next((x for x in fits if x.get('window_s') == 20.0), None)
            vals[name] = None if f is None else f.get('time_constant_s')
        src = 'width.zone_step_test of the committed battery-foil artifact, 20 s window'
    rec = RECORDED['A6-ZONE-TIME-CONSTANT']
    q = [_quantity(f'time_constant_20s_test_{name}', 's', vals.get(name), rec[name], 20.0,
                   f'{label} against the plant-identified first-order flatness response of '
                   '20 s [Dohmae & Okamura 2012, as cited by the project]',
                   recorded_on=RECORDED_ON_SPEC29_A12)
         for name, label in (('roll_growth_only', 'roll growth alone'),
                             ('as_measured_hot', 'as measured hot (roll growth, film, flow '
                                                 'stress and strip temperature terms)'))]
    notes = [src, 'Synthetic mill; the strip-to-roll coupling (computed), the inlet weight, the '
                  'shapemeter distance and the display filter are assumptions; no plant test '
                  'protocol (length, zone, filter) is recorded. Order of magnitude only.']
    return _case('A6-ZONE-TIME-CONSTANT', 'Emulated zone step test against the published 20 s',
                 'Dohmae & Okamura 2012, as cited by the project', 'A6', 'AS_CITED',
                 'MEASUREMENT', {'demo': 'battery_foil', 'test_s': 20.0}, notes, q,
                 'INDICATIVE_ASSUMED_INPUTS', 'Both ratios recorded; a match is not evidence '
                 'that this is what the plant measured.', ['ASSUMED_COUPLING_AND_FILTER'])


# ------------------------------------------------- SPEC19 package 6: buckling under tension
# Inputs marked ASSUMED are not in the reports (SS-S19 FT): steel E 210 GPa, nu 0.3 (as SS-V2),
# the Gaussian half-peak widths and the tensions. Not tuned: recorded as the assumptions give.
SSV2_GAUSS_HALF_PEAK_M = 0.075       # ASSUMED
SSV3_GAUSS_HALF_PEAK_M = 0.050       # ASSUMED
SSV2_WIDE_TENSIONS_PA = (10e6, 30e6)  # ASSUMED
SSV3_WIDE_TENSIONS_PA = (5e6, 15e6)   # ASSUMED


def _gauss_loose_band(z, centre, half_peak):
    """Mean-free elongation (I-units per unit peak) of a loose Gaussian band."""
    g = [math.exp(-4 * math.log(2) * ((x - centre) / half_peak) ** 2) for x in z]
    width = z[-1] - z[0]
    mean = sum(0.5 * (g[i] + g[i + 1]) * (z[i + 1] - z[i]) for i in range(len(z) - 1)) / width
    return [v - mean for v in g]


def _ss_v2_local_plate():
    from . import strip_buckling as sb
    t, b, e, nu, n = 0.5e-3, 0.150, 210e9, 0.3, 60
    z = [b * i / n for i in range(n + 1)]
    s = [-e * 1e-5 * math.exp(-4 * math.log(2) * ((x - b / 2) / SSV2_GAUSS_HALF_PEAK_M) ** 2)
         for x in z]
    res = {bc: sb.critical_mode(z, s, thickness_m=t, youngs_modulus_pa=e, poisson_ratio=nu,
                                edges=(bc, bc), half_wave_range_m=(b / 8, 4 * b))
           for bc in ('simply_supported', 'clamped')}
    rec = RECORDED['SS-V2-LOCAL-PLATE']
    q = [_quantity('critical_i_units_simply_supported', 'I',
                   res['simply_supported']['critical_multiplier'],
                   rec['critical_i_units_simply_supported'], 5.3,
                   'computed critical, simply supported (SS-S19 FT, formulas garbled)',
                   recorded_on=RECORDED_ON_SPEC19_P6),
         _quantity('critical_i_units_clamped', 'I', res['clamped']['critical_multiplier'],
                   rec['critical_i_units_clamped'], 8.92,
                   'computed critical, clamped (SS-S19 FT)', recorded_on=RECORDED_ON_SPEC19_P6),
         _quantity('half_wave_simply_supported_m', 'm',
                   res['simply_supported']['half_wavelength_m'],
                   rec['half_wave_simply_supported_m'], 0.060,
                   'measured half wavelength 60 mm (MEASUREMENT, SS-S19 FT)',
                   recorded_on=RECORDED_ON_SPEC19_P6),
         _quantity('half_wave_clamped_m', 'm', res['clamped']['half_wavelength_m'],
                   rec['half_wave_clamped_m'], 0.060,
                   'measured half wavelength 60 mm (MEASUREMENT, SS-S19 FT)',
                   recorded_on=RECORDED_ON_SPEC19_P6)]
    notes = ['Local plate of the buckle width (150 mm) with both edges simply supported or '
             'clamped, no tension, Gaussian compression of half-peak width 75 mm per I-unit '
             '(ASSUMED); 60 elements; strip_buckling.critical_mode.',
             'Steel E 210 GPa and nu 0.3 ASSUMED (as SS-V2). The published critical values are '
             'local-plate values without tension.']
    ratios = [x['ratio_project_to_reference'] for x in q]
    note = (f'{q[0]["project_value"]:.3f} and {q[1]["project_value"]:.3f} I-units against the '
            f'published 5.3 and 8.92 (ratios {ratios[0]:.3f}, {ratios[1]:.3f}); the half-waves '
            f'are {ratios[2]:.2f} and {ratios[3]:.2f} times the measured one.')
    return _case('SS-V2-LOCAL-PLATE', 'Local plate with a Gaussian compression, steel '
                 '(industrial buckle)', SOURCE_SS_S19, 'SS-S19', 'FT (formulas garbled)',
                 'MODEL_OUTPUT', {'thickness_m': t, 'plate_width_m': b, 'youngs_modulus_pa': e,
                                  'poisson_ratio': nu,
                                  'gauss_half_peak_width_m': SSV2_GAUSS_HALF_PEAK_M,
                                  'elements': n}, notes, q, 'INDICATIVE_ASSUMED_INPUTS', note,
                 ['ASSUMED_MODULUS_AND_POISSON_RATIO', 'ASSUMED_STRESS_PROFILE', 'STEEL_CASE'])


def _wide_strip(case_id, title, t, width, e, nu, half_peak, tensions, n, ref_half_wave,
                ref_ratio, ref_label, ref_waves, read_status, notes, flags):
    from . import strip_buckling as sb
    z = [width * i / n for i in range(n + 1)]
    s = [-e * 1e-5 * v for v in _gauss_loose_band(z, width / 2, half_peak)]
    rec = RECORDED[case_id]
    q = []
    for st in tensions:
        r = sb.critical_mode(z, s, thickness_m=t, youngs_modulus_pa=e, poisson_ratio=nu,
                             mean_tension_pa=st, edges=('free', 'free'),
                             half_wave_range_m=(4 * width / n, 2 * width))
        tag = f'{st / 1e6:g}_mpa'
        vals = {'critical_peak_i_units': r['critical_multiplier'],
                'half_wave_m': r['half_wavelength_m'],
                'mode_width_10_percent_m': r['mode_width_10_percent_m'],
                'half_wave_over_mode_width': r['half_wave_over_mode_width']}
        refs = {'critical_peak_i_units': ref_waves, 'half_wave_m': (ref_half_wave, ref_label),
                'mode_width_10_percent_m': None,
                'half_wave_over_mode_width': (ref_ratio, 'measured half-wave over buckle width '
                                              '(MEASUREMENT, SS-S19 FT)')}
        for name, v in vals.items():
            ref = refs[name]
            key = f'{name}_{tag}'
            unit = 'I' if name == 'critical_peak_i_units' else (
                '1' if name == 'half_wave_over_mode_width' else 'm')
            if ref is None:
                q.append(_quantity(key, unit, v, rec.get(key), None, 'no published value',
                                   recorded_on=RECORDED_ON_SPEC19_P6))
            else:
                verdict = None if name == 'half_wave_over_mode_width' else (
                    'INDICATIVE_ASSUMED_INPUTS')
                q.append(_quantity(key, unit, v, rec.get(key), ref[0], ref[1],
                                   row_verdict=verdict, recorded_on=RECORDED_ON_SPEC19_P6))
    ratios = [x['project_value'] for x in q if x['name'].startswith('half_wave_over')]
    note = ('Half-wave over mode width (10 %) ' + ', '.join(f'{v:.3f}' for v in ratios)
            + f' against the measured {ref_ratio:.3f}: the linear wavelength search does not '
            'reproduce the measured short wavelength (recorded discrepancy, SPEC19 finding 3). '
            'Without tension the strip buckles in the longest half-wave searched (a '
            'whole-sheet mode).')
    return _case(case_id, title, SOURCE_SS_S19, 'SS-S19', read_status, 'MEASUREMENT',
                 {'thickness_m': t, 'strip_width_m': width, 'youngs_modulus_pa': e,
                  'poisson_ratio': nu, 'gauss_half_peak_width_m': half_peak,
                  'mean_tensions_pa': list(tensions), 'elements': n, 'edges': 'free'},
                 notes, q, 'RECORDED_DISCREPANCY', note, flags)


def _ss_v2_wide_strip():
    return _wide_strip(
        'SS-V2-WIDE-STRIP', 'Loose band in a wide free-edged steel strip under tension',
        0.5e-3, 1.0, 210e9, 0.3, SSV2_GAUSS_HALF_PEAK_M, SSV2_WIDE_TENSIONS_PA, 200, 0.060,
        0.060 / 0.150, 'measured half wavelength 60 mm (MEASUREMENT, SS-S19 FT)',
        (7.5, 'waves seen at 7.5-8 I-units, none below 6 (SS-S19 FT); low end'),
        'FT (formulas garbled)',
        ['Steel 0.5 x 1000 mm, free edges, mean-free Gaussian loose band of half-peak width '
         '75 mm at the centre (ASSUMED), tension 10 and 30 MPa (ASSUMED); 200 elements.',
         'E 210 GPa and nu 0.3 ASSUMED. The critical peak is the band peak in I-units at which '
         'the strip buckles at that tension.'],
        ['ASSUMED_MODULUS_AND_POISSON_RATIO', 'ASSUMED_STRESS_PROFILE', 'ASSUMED_TENSION',
         'STEEL_CASE'])


def _ss_v3_wide_strip():
    return _wide_strip(
        'SS-V3-WIDE-STRIP', 'Loose band in a free-edged aluminium strip under tension',
        0.3e-3, 0.27, 70e9, 0.33, SSV3_GAUSS_HALF_PEAK_M, SSV3_WIDE_TENSIONS_PA, 108, 0.075 / 2,
        (0.075 / 2) / 0.105, 'half of the measured wavelength of about 75 mm (MEASUREMENT, '
        'SS-S19 FT)', None, 'FT',
        ['Aluminium 0.3 x 270 mm, free edges, mean-free Gaussian loose band of half-peak '
         'width 50 mm at the centre (ASSUMED), tension 5 and 15 MPa (ASSUMED); 108 elements.',
         'E 70 GPa, nu 0.33. The measured buckle width is 105 mm, the wavelength about 75 mm.'],
        ['ASSUMED_STRESS_PROFILE', 'ASSUMED_TENSION'])


# ------------------------------------- roll stack with the roll kiss (SPEC23 package 5)
# Source of every fact: docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md
# section 1.7 and Part 4 (ids P3-..., tags as printed there; a tag is never upgraded). Solver:
# physicroll.roll_stack.solve_stack. Inputs the sources do not print are ASSUMED (named, with the
# reason, in the case's ``inputs['assumed']``); nothing is tuned toward a published number.
SOURCE_P3_JIA11 = ('Jiang Z.Y. (2011) Mechanics of cold rolling of thin strip, in Numerical '
                   'Analysis - Theory and Application, InTech, pp. 439-462')
SOURCE_P3_MAS83 = ('Masui T., Yamada J., Nagai T., Nishino T. (1983) Trans. ISIJ 23:846-853 '
                   '(variable crown roll; title wording not verified)')
KGF_N = 9.80665                       # one kgf in N (definition)
TF_N = 1000.0 * KGF_N                 # one metric tonne-force in N (definition)

# P3-JIA11 FT, section 3 and Table 2: laboratory four-high, thin steel strip.
JIA11_GEOMETRY = {'work_roll_diameter_m': 0.063, 'backup_roll_diameter_m': 0.228,
                  'work_barrel_length_m': 0.249, 'backup_barrel_length_m': 0.249,
                  'bearing_centre_distance_m': 0.340, 'bending_centre_distance_m': 0.340,
                  'youngs_modulus_pa': 22000.0 * KGF_N * 1e6,     # 22000 kg/mm2
                  'poisson_ratio': 0.3}
JIA11_STRIP_WIDTH_M = 0.160
JIA11_ENTRY_M = 0.2e-3
JIA11_EXIT_M = 0.12e-3
JIA11_FRICTION = 0.1                  # given; not used (the force formula is not printed)
JIA11_OPEN_GAP_FORCE_N = 620.25e3     # rolling force without the kiss model [P3-JIA11 FT Table 2]
JIA11_PUBLISHED = {                   # with the kiss model [P3-JIA11 FT Table 2]
    'kiss_force_n': 65.30e3, 'kiss_length_per_side_m': 36.0e-3,
    'rolling_force_with_kiss_n': 595.99e3, 'wr_bur_force_with_kiss_n': 661.29e3,
    'crown_10_mm_with_kiss_m': 36.54e-6, 'crown_10_mm_without_kiss_m': 45.56e-6}
JIA11_CROWN_EDGE_DISTANCE_M = 0.010   # crown 10 mm from the edge, as in the table
# ASSUMED (the source's rolling-force formula is not printed): strip stiffness per width
# Q = factor*p_c/(H - h), factor 1 the case, 0.5 and 2 the sensitivity row.
JIA11_Q_FACTORS = (0.5, 1.0, 2.0)
JIA11_CASE_Q_FACTOR = 1.0
# Secant on p_c: bracket verified by a sign change (L3), stop at |F - 620.25 kN| <= 1e-9 of it
JIA11_P_C_BRACKET_N_M = (3.0e6, 3.5e6)
JIA11_CALIBRATION_TOLERANCE = 1e-9
JIA11_CALIBRATION_MAX_SOLVES = 30
JIA11_SLICE_M = 0.003                 # slice layout of SPEC23 package 5: uniform 3 mm, 42 slices

# P3-MAS83 FT pp. 849 and 852: production-size aluminium foil mill, Fig. 17.
MAS83_GEOMETRY = {'work_roll_diameter_m': 0.270, 'backup_roll_diameter_m': 0.635,
                  'work_barrel_length_m': 1.683, 'backup_barrel_length_m': 1.683,
                  'bearing_centre_distance_m': 2.184, 'bending_centre_distance_m': 2.123,
                  'youngs_modulus_pa': 210e9, 'poisson_ratio': 0.3}   # E, nu ASSUMED (steel)
MAS83_STRIP_WIDTH_M = 1.1
MAS83_ENTRY_M = 30e-6
MAS83_EXIT_M = 15e-6
MAS83_SCREW_LOAD_N = 300.0 * TF_N     # 300 tf, held
MAS83_BENDINGS_TF = (-40.0, -20.0, 0.0, 20.0)   # TOTAL; -20 tf is a project point only
MAS83_PUBLISHED_SHARE_MINUS_40_TF = 0.22        # "about 22 % of the whole" [P3-MAS83 FT p.852]
MAS83_BITE_HALF_LENGTH_M = 2e-3                 # ASSUMED (no strip data in the source)
MAS83_CROWN_EDGE_DISTANCE_M = 0.025             # flat strip: centre gauge = gauge 25 mm in
# ASSUMED work-roll camber (radius, parabolic over the barrel) that makes the strip flat at zero
# bending; found by mas83_flat_strip_camber() (verified bisection), stored so the module runs
# in seconds; tests/test_benchmarks.py re-runs the search when PHYSICROLL_SLOW_TESTS=1.
MAS83_FLAT_STRIP_CAMBER_M = 0.00015419788528233774   # ASSUMED; [run] at RECORDED_ON_SPEC23_P5
MAS83_CAMBER_BRACKET_M = (0.0, 400e-6)
MAS83_CAMBER_BISECTION_STEPS = 30
MAS83_SLICE_M = 0.010                 # slice layout of SPEC23 package 5: uniform 10 mm, 85 slices


def _uniform_numerics(width_m):
    from . import roll_stack as rs
    return rs.StackNumerics(body_slice_m=width_m, edge_zone_m=0.0, edge_slice_m=width_m,
                            overhang_slice_m=width_m)


def _jia11_bite_half_length_m(p_c):
    """Hitchcock at the strip load per width ``p_c`` (ASSUMED with the strip law):
    ``a = 0.5*sqrt(R*(1 + C0*p_c/(H - h))*(H - h))``, ``C0 = 16*(1 - nu^2)/(pi*E)``."""
    g = JIA11_GEOMETRY
    c0 = 16.0 * (1.0 - g['poisson_ratio'] ** 2) / (math.pi * g['youngs_modulus_pa'])
    dh = JIA11_ENTRY_M - JIA11_EXIT_M
    radius = g['work_roll_diameter_m'] / 2.0
    return 0.5 * math.sqrt(radius * (1.0 + c0 * p_c / dh) * dh)


def _jia11_state(p_c, q_factor, kiss):
    from . import roll_stack as rs
    dh = JIA11_ENTRY_M - JIA11_EXIT_M
    strip = rs.StripLaw(JIA11_STRIP_WIDTH_M, JIA11_EXIT_M, JIA11_ENTRY_M, p_c,
                        q_factor * p_c / dh, 0.0, _jia11_bite_half_length_m(p_c))
    return rs.solve_stack(rs.StackGeometry(**JIA11_GEOMETRY), strip,
                          held=('centre_gauge', JIA11_EXIT_M), kiss=kiss,
                          numerics=_uniform_numerics(JIA11_SLICE_M))


def jia11_calibrate_strip_load(q_factor):
    """The strip load per width ``p_c`` (N/m) at which the open-gap rolling force is 620.25 kN
    (the one calibrated number of P3-JIA11-T2-KISS). Secant from the two ends of a bracket whose
    sign change is verified first by full solves (L3); the returned ``p_c`` is the last full
    solve, whose force misses the target by ``residual_n``. ``status``: ``CONVERGED``,
    ``BRACKET_NOT_VERIFIED``, ``STACK_NOT_CONVERGED`` (a solve of the search did not converge)
    or ``NOT_CONVERGED`` (no solve within the tolerance in the allowed solves)."""
    from . import roll_stack as rs
    target = JIA11_OPEN_GAP_FORCE_N
    solves = 0

    def f(p_c):
        nonlocal solves
        solves += 1
        st = _jia11_state(p_c, q_factor, False)
        return st['strip_force_n'] - target, st['status']

    x0, x1 = JIA11_P_C_BRACKET_N_M
    (f0, s0), (f1, s1) = f(x0), f(x1)
    out = {'q_factor': q_factor, 'bracket_n_m': [x0, x1], 'target_force_n': target,
           'tolerance': JIA11_CALIBRATION_TOLERANCE}
    if s0 not in rs.CONVERGED_STATUSES or s1 not in rs.CONVERGED_STATUSES:
        return dict(out, status='STACK_NOT_CONVERGED', p_c_n_m=None, residual_n=None,
                    solves=solves)
    if not f0 < 0.0 < f1:
        return dict(out, status='BRACKET_NOT_VERIFIED', p_c_n_m=None, residual_n=None,
                    solves=solves)
    while solves < JIA11_CALIBRATION_MAX_SOLVES:
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        x0, f0 = x1, f1
        x1 = x2
        f1, s1 = f(x1)
        if s1 not in rs.CONVERGED_STATUSES:
            return dict(out, status='STACK_NOT_CONVERGED', p_c_n_m=x1, residual_n=f1,
                        solves=solves)
        if abs(f1) <= JIA11_CALIBRATION_TOLERANCE * target:
            return dict(out, status='CONVERGED', p_c_n_m=x1, residual_n=f1, solves=solves)
    return dict(out, status='NOT_CONVERGED', p_c_n_m=x1, residual_n=f1, solves=solves)


_JIA11_ROWS = (   # (row name stem, published key, unit, label)
    ('kiss_force_n', 'kiss_force_n', 'N', 'kiss force 65.30 kN'),
    ('kiss_length_per_side_m', 'kiss_length_per_side_m', 'm',
     'kiss length 36.0 mm (project: whole slices outside the strip, 2.97 mm each)'),
    ('rolling_force_with_kiss_n', 'rolling_force_with_kiss_n', 'N',
     'rolling force with the kiss 595.99 kN'),
    ('wr_bur_force_with_kiss_n', 'wr_bur_force_with_kiss_n', 'N',
     'WR-BUR force with the kiss 661.29 kN (project: the screw load)'),
    ('crown_10_mm_with_kiss_m', 'crown_10_mm_with_kiss_m', 'm',
     'crown 10 mm from the edge with the kiss 36.54 um'),
    ('crown_10_mm_without_kiss_m', 'crown_10_mm_without_kiss_m', 'm',
     'crown 10 mm from the edge without the kiss model 45.56 um'))


def _range_sentence(ranges):
    """How many solved states lie outside the linear strip law's range (roll_stack: the strip
    gauge leaves h_ref by more than 10 %), worded from the statuses."""
    out = sum(1 for r in ranges if r != 'INSIDE')
    if not out:
        return ' Every state lies inside the linear strip law\'s range.'
    return (f' {out} of {len(ranges)} solved states lie outside the linear strip law\'s range '
            '(strip gauge more than 10 % from the reference gauge): the assumed law is used '
            'beyond the range roll_stack states for it.')


def _factor_tag(qf):
    return f'q_factor_{qf:g}'.replace('.', '_')


def _p3_jia11_t2_kiss():
    """P3-JIA11 Table 2 [FT] through the roll stack with a calibrated linear strip law. Not
    reproduced: the kiss force is 1.5 to 1.9 times the published one for every assumed strip
    stiffness (recorded discrepancy)."""
    from . import roll_stack as rs
    rec = RECORDED['P3-JIA11-T2-KISS']
    q, parts, statuses, flags, ranges = [], [], [], set(), []
    for qf in JIA11_Q_FACTORS:
        tag = _factor_tag(qf)
        cal = jia11_calibrate_strip_load(qf)
        statuses.append(f'factor {qf:g}: calibration {cal["status"]}')
        if cal['p_c_n_m'] is None:
            flags.add('CALIBRATION_FAILED')
            continue
        p_c = cal['p_c_n_m']
        open_st = _jia11_state(p_c, qf, False)
        kiss_st = _jia11_state(p_c, qf, True)
        for name, st in (('open gap', open_st), ('kiss', kiss_st)):
            statuses.append(f'factor {qf:g} {name}: {st["status"]}, range {st["range_status"]}')
            flags.update(st['flags'])
            ranges.append(st['range_status'])
        vals = {'kiss_force_n': kiss_st['kiss_force_n'],
                'kiss_length_per_side_m': kiss_st['kiss_length_per_side_m'],
                'rolling_force_with_kiss_n': kiss_st['strip_force_n'],
                'wr_bur_force_with_kiss_n': kiss_st['screw_load_n'],
                'crown_10_mm_with_kiss_m': rs.crown_m(kiss_st, JIA11_CROWN_EDGE_DISTANCE_M),
                'crown_10_mm_without_kiss_m': rs.crown_m(open_st, JIA11_CROWN_EDGE_DISTANCE_M)}
        q.append(_quantity(f'calibrated_strip_load_per_width_n_m_{tag}', 'N/m', p_c,
                           rec[f'calibrated_strip_load_per_width_n_m_{tag}'], None,
                           f'p_c at which the open-gap rolling force is 620.25 kN, strip '
                           f'stiffness factor {qf:g} (calibrated; no published value)',
                           recorded_on=RECORDED_ON_SPEC23_P5))
        for stem, key, unit, label in _JIA11_ROWS:
            ref = JIA11_PUBLISHED[key]
            ratio = vals[stem] / ref
            verdict = ('INDICATIVE_ASSUMED_INPUTS' if AGREEMENT_BAND[0] <= ratio
                       <= AGREEMENT_BAND[1] else 'RECORDED_DISCREPANCY')
            q.append(_quantity(f'{stem}_{tag}', unit, vals[stem], rec[f'{stem}_{tag}'], ref,
                               f'{label} (MODEL_OUTPUT, P3-JIA11 FT Table 2); strip stiffness '
                               f'factor {qf:g} (ASSUMED)', row_verdict=verdict,
                               recorded_on=RECORDED_ON_SPEC23_P5))
        parts.append(f'factor {qf:g}: kiss {vals["kiss_force_n"] / 1e3:.4g} kN '
                     f'({vals["kiss_force_n"] / JIA11_PUBLISHED["kiss_force_n"]:.3g} of '
                     f'65.30), crown with kiss {vals["crown_10_mm_with_kiss_m"] * 1e6:.4g} um')
    flags.update(('ASSUMED_STRIP_LAW', 'CALIBRATED_STRIP_LOAD', 'MODEL_TO_MODEL_REFERENCE',
                  'NOT_REPRODUCED'))
    g = JIA11_GEOMETRY
    inputs = {
        'geometry': dict(g), 'bending_reaction': 'housing (no bending in the case)',
        'strip_width_m': JIA11_STRIP_WIDTH_M, 'entry_thickness_m': JIA11_ENTRY_M,
        'exit_thickness_m': JIA11_EXIT_M, 'friction_coefficient_given_not_used': JIA11_FRICTION,
        'tension_pa': 0.0, 'bending_n_per_chock': 0.0, 'roll_cambers': 'flat',
        'held': 'centre gauge 0.12 mm', 'open_gap_rolling_force_target_n': JIA11_OPEN_GAP_FORCE_N,
        'slice_layout': 'uniform 3 mm, 42 slices (SPEC23 package 5)',
        'feedback_stiffness_per_width_pa': 0.0,
        'assumed': [
            {'name': 'centre gauge held at 0.12 mm', 'value': JIA11_EXIT_M,
             'why': 'whether the printed exit gauge 0.12 mm is the centre gauge is not stated'},
            {'name': 'strip law', 'value': 'linear p = p_c - Q*(h - 0.12 mm)',
             'why': 'the source\'s rolling-force formula is not printed (P3 1.7)'},
            {'name': 'strip stiffness factor Q/(p_c/(H - h))', 'value': list(JIA11_Q_FACTORS),
             'why': 'not printed; 1 is the case, 0.5 and 2 the sensitivity row (all reported)'},
            {'name': 'p_c (calibrated)', 'value': 'open-gap rolling force 620.25 kN (secant)',
             'why': 'one calibrated number in place of the missing force formula'},
            {'name': 'bite half-length', 'value': 'Hitchcock at p_c: 0.5*sqrt(R*(1 + C0*p_c/'
                                                  '(H - h))*(H - h)), C0 = 16*(1 - nu^2)/(pi*E)',
             'why': 'follows the assumed strip law; the source\'s flattening constants are '
                    'not known'},
            {'name': 'kiss contact law', 'value': 'one half-space kernel with the Hertz '
                                                  'half-width (roll_stack)',
             'why': 'P3-JIA11 uses a pointwise cylinder approach; its modified half-space '
                    'constants as used are not known'}],
        'not_given_by_the_source': ['the rolling-force formula', 'whether 0.12 mm is the '
                                    'centre gauge', 'the modified half-space constants as used']}
    notes = [
        'Mill and strip as printed [P3-JIA11 FT section 3, Table 2]: WR 63 mm, BUR 228 mm, both '
        'barrels 249 mm, screw and bending centres 340 mm, E 22000 kg/mm2, nu 0.3, strip 0.2 -> '
        '0.12 mm x 160 mm, friction 0.1, no tension, no bending, flat rolls; the flow stress '
        '740*(eps + 0.01)^0.23 MPa and the friction are given but not used (no force formula).',
        'ASSUMED: the strip law (linear, Q = factor*p_c/(H - h), factor 0.5 / 1 / 2), the centre '
        'gauge held at 0.12 mm, the bite half-length from Hitchcock at p_c; p_c is calibrated on '
        'the open-gap rolling force 620.25 kN (secant in a verified bracket, tolerance 1e-9 '
        'relative in force).',
        'Not verified in the source (P3 Part 4): the operators of P3-JIA11 eq. 4, 16 and 17 were '
        'lost in text extraction and restored by derivation in the research; the beam influence '
        'and the WR-BUR approach of roll_stack use those restored forms (the approach with the '
        'P3-IHI09 constant). Section 4.2 onward was read through a search reader only (EX).',
        'Missing from the source: the rolling-force formula; whether 0.12 mm is the centre gauge; '
        'the modified half-space constants as used.',
        'Rows inside the agreement band carry INDICATIVE_ASSUMED_INPUTS: with an assumed and '
        'calibrated strip law an agreement is not evidence.',
        'Solver: ' + '; '.join(statuses) + '.']
    kr = [x['ratio_project_to_reference'] for x in q if x['name'].startswith('kiss_force_n_')]
    note = ('Not reproduced; the missing force formula and the different flattening constants '
            'are enough to explain it, which is not the same as showing it (P3 1.7). '
            + '; '.join(parts) + (f'. The kiss force is {min(kr):.2g} to {max(kr):.2g} times '
                                  'the published one over the assumed strip stiffnesses.'
                                  if kr else '.') + _range_sentence(ranges))
    return _case('P3-JIA11-T2-KISS', 'Thin steel strip with the roll kiss, laboratory four-high '
                 '(P3-JIA11 Table 2)', SOURCE_P3_JIA11, 'P3-JIA11 (= BT-S24)',
                 'FT (sections 1-3 and Table 2; equation operators partly lost)', 'MODEL_OUTPUT',
                 inputs, notes, q, 'RECORDED_DISCREPANCY', note, sorted(flags))


def _mas83_camber(amplitude_m):
    half = MAS83_GEOMETRY['work_barrel_length_m'] / 2.0
    return lambda x: amplitude_m * (1.0 - (x / half) ** 2)


def _mas83_state(camber_m, bending_tf):
    from . import roll_stack as rs
    p = MAS83_SCREW_LOAD_N / MAS83_STRIP_WIDTH_M
    strip = rs.StripLaw(MAS83_STRIP_WIDTH_M, MAS83_EXIT_M, MAS83_ENTRY_M, p,
                        p / (MAS83_ENTRY_M - MAS83_EXIT_M), 0.0, MAS83_BITE_HALF_LENGTH_M)
    return rs.solve_stack(rs.StackGeometry(**MAS83_GEOMETRY), strip,
                          work_roll_camber=_mas83_camber(camber_m),
                          bending_n_per_chock=bending_tf * TF_N / 2.0,
                          held=('screw_load', MAS83_SCREW_LOAD_N),
                          numerics=_uniform_numerics(MAS83_SLICE_M))


def _centre_minus_edge(state):
    from . import roll_stack as rs
    return rs.crown_m(state, MAS83_CROWN_EDGE_DISTANCE_M)


def mas83_flat_strip_camber():
    """The ASSUMED work-roll camber (m on radius, parabolic over the barrel) at which the
    P3-MAS83 strip is flat at zero bending (centre gauge = gauge 25 mm from the edge).
    Bisection in ``MAS83_CAMBER_BRACKET_M`` after a verified sign change at both ends (L3),
    ``MAS83_CAMBER_BISECTION_STEPS`` halvings; ``residual_m`` is the centre minus edge of a
    full solve at the returned camber. About 40 s. ``status``: ``CONVERGED``,
    ``BRACKET_NOT_VERIFIED`` or ``STACK_NOT_CONVERGED``."""
    from . import roll_stack as rs
    lo, hi = MAS83_CAMBER_BRACKET_M

    def f(c):
        st = _mas83_state(c, 0.0)
        return _centre_minus_edge(st), st['status']

    (flo, slo), (fhi, shi) = f(lo), f(hi)
    out = {'bracket_m': [lo, hi], 'steps': MAS83_CAMBER_BISECTION_STEPS}
    if slo not in rs.CONVERGED_STATUSES or shi not in rs.CONVERGED_STATUSES:
        return dict(out, status='STACK_NOT_CONVERGED', camber_m=None, residual_m=None)
    if not flo > 0.0 > fhi:
        return dict(out, status='BRACKET_NOT_VERIFIED', camber_m=None, residual_m=None)
    for _ in range(MAS83_CAMBER_BISECTION_STEPS):
        mid = 0.5 * (lo + hi)
        fm, sm = f(mid)
        if sm not in rs.CONVERGED_STATUSES:
            return dict(out, status='STACK_NOT_CONVERGED', camber_m=mid, residual_m=fm)
        lo, hi = (mid, hi) if fm > 0.0 else (lo, mid)
    cam = 0.5 * (lo + hi)
    res, st = f(cam)
    return dict(out, status='CONVERGED' if st in rs.CONVERGED_STATUSES else
                'STACK_NOT_CONVERGED', camber_m=cam, residual_m=res,
                interval_m=hi - lo)


def _tf_tag(tf):
    return ('minus_' if tf < 0 else 'plus_' if tf > 0 else '') + f'{abs(tf):g}_tf'


def _tf_words(tf):
    return f'{tf:+g} tf' if tf else '0 tf'


def _p3_mas83_f17_kiss():
    """P3-MAS83 Fig. 17 [FT pp. 849, 852] through the roll stack with assumed strip law,
    bite length and camber. Indicative; not reproduced."""
    rec = RECORDED['P3-MAS83-F17-KISS']
    q, statuses, flags, states = [], [], set(), {}
    cam = MAS83_FLAT_STRIP_CAMBER_M
    for tf in MAS83_BENDINGS_TF:
        st = _mas83_state(cam, tf)
        states[tf] = st
        statuses.append(f'{_tf_words(tf)}: {st["status"]}, range {st["range_status"]}')
        flags.update(st['flags'])
    for tf in MAS83_BENDINGS_TF:
        st, tag = states[tf], _tf_tag(tf)
        share = st['kiss_force_n'] / st['screw_load_n']
        if tf == -40.0:
            q.append(_quantity(f'kiss_share_{tag}', '1', share, rec[f'kiss_share_{tag}'],
                               MAS83_PUBLISHED_SHARE_MINUS_40_TF,
                               'kiss force "about 22 % of the whole" at -40 tf (MODEL_OUTPUT, '
                               'P3-MAS83 FT p.852); project: kiss force over the screw load; '
                               f'solver {st["status"]}', recorded_on=RECORDED_ON_SPEC23_P5))
        else:
            q.append(_quantity(f'kiss_share_{tag}', '1', share, rec[f'kiss_share_{tag}'],
                               None, 'not given by the source; kiss force over the screw load; '
                               f'solver {st["status"]}', recorded_on=RECORDED_ON_SPEC23_P5))
        for name, unit, val in (('kiss_force_n', 'N', st['kiss_force_n']),
                                ('kiss_length_per_side_m', 'm', st['kiss_length_per_side_m']),
                                ('centre_gauge_m', 'm', st['centre_gauge_m'])):
            q.append(_quantity(f'{name}_{tag}', unit, val, rec[f'{name}_{tag}'], None,
                               'not given by the source', recorded_on=RECORDED_ON_SPEC23_P5))
        if tf != 0.0:   # zero bending: zero by the assumed camber (residual in the notes)
            q.append(_quantity(f'centre_minus_edge_25_mm_{tag}', 'm', _centre_minus_edge(st),
                               rec[f'centre_minus_edge_25_mm_{tag}'], None,
                               'not given by the source as a number (profiles in small '
                               'figures, not digitised)', recorded_on=RECORDED_ON_SPEC23_P5))
    kiss_everywhere = all(states[tf]['kiss_force_n'] > 0.0 for tf in MAS83_BENDINGS_TF)
    concave = all(_centre_minus_edge(states[tf]) < 0.0 for tf in MAS83_BENDINGS_TF if tf < 0)
    flags.add('KISS_AT_EVERY_BENDING_AS_THE_SOURCE_STATES' if kiss_everywhere else
              'KISS_NOT_AT_EVERY_BENDING_UNLIKE_THE_SOURCE')
    flags.add('EDGES_THICKER_UNDER_DECREASE_BENDING_AS_THE_SOURCE_STATES' if concave else
              'EDGES_NOT_THICKER_UNDER_DECREASE_BENDING_UNLIKE_THE_SOURCE')
    flags.update(('ASSUMED_STRIP_LAW', 'ASSUMED_BITE_LENGTH', 'ASSUMED_ROLL_CAMBER',
                  'ASSUMED_BENDING_READING', 'NO_TENSION_FEEDBACK', 'MODEL_TO_MODEL_REFERENCE',
                  'NOT_REPRODUCED'))
    share40 = q[0]['project_value']
    g = MAS83_GEOMETRY
    inputs = {
        'geometry': dict(g), 'bending_reaction': 'housing',
        'strip_width_m': MAS83_STRIP_WIDTH_M, 'entry_thickness_m': MAS83_ENTRY_M,
        'exit_thickness_m': MAS83_EXIT_M, 'screw_load_n': MAS83_SCREW_LOAD_N,
        'held': 'screw load 300 tf', 'bendings_total_tf': list(MAS83_BENDINGS_TF),
        'tension_kgf_mm2_given': 10.0, 'feedback_stiffness_per_width_pa': 0.0,
        'slice_layout': 'uniform 10 mm, 85 slices (SPEC23 package 5)',
        'assumed': [
            {'name': 'strip stiffness per width Q', 'value': 'p/(H - h), p = 300 tf / 1.1 m',
             'why': 'flow stress, friction and the strip formula (the source\'s refs 4 and 11) '
                    'are not given'},
            {'name': 'bite half-length', 'value': MAS83_BITE_HALF_LENGTH_M,
             'why': 'no strip data to compute it'},
            {'name': 'work-roll camber (radius, parabolic over the barrel)', 'value': cam,
             'why': 'roll cambers are not given; taken as the camber that makes the strip flat '
                    '(centre gauge = gauge 25 mm from the edge) at zero bending, found by a '
                    'verified bisection and stored; not chosen toward the 22 %',
             # the criterion at the stored camber, from the 0 tf state of this run (not pinned)
             'centre_minus_edge_at_zero_bending_m': _centre_minus_edge(states[0.0])},
            {'name': 'backup-roll camber, thermal camber, entry profile', 'value': 'none',
             'why': 'not given'},
            {'name': 'bending -40 / -20 / 0 / +20 tf read as the TOTAL, half per chock',
             'value': [tf * TF_N / 2.0 for tf in MAS83_BENDINGS_TF],
             'why': 'whether the printed bending is per chock or total is not stated'},
            {'name': 'bender reacted by the housing', 'value': 'screw load = strip force + '
                                                              'kiss force + 2*bending per chock',
             'why': 'not stated in the source'},
            {'name': 'no tension feedback', 'value': 0.0,
             'why': 'the tensions (10 kgf/mm2) are given, the source\'s feedback model is not '
                    'printed; as the research run'},
            {'name': 'roll modulus and Poisson ratio', 'value': [g['youngs_modulus_pa'],
                                                                  g['poisson_ratio']],
             'why': 'steel rolls; not in the research\'s reading of the source'},
            {'name': 'kiss share basis', 'value': 'kiss force / screw load',
             'why': '"of the whole" is not defined further'}],
        'not_given_by_the_source': ['flow stress', 'friction', 'roll cambers', 'entry profile',
                                    'the strip formula (its refs 4 and 11)',
                                    'a kiss share at any bending but -40 tf',
                                    'profile values other than in small figures (not '
                                    'digitised)']}
    notes = [
        'Mill and strip as printed [P3-MAS83 FT pp. 849, 852]: WR 270 mm, BUR 635 mm, barrels '
        '1683 mm, screw centres 2184 mm, bending centres 2123 mm, foil 30 -> 15 um x 1100 mm '
        '(30 um is the entry gauge; the Fig. 17 caption reads 15 um thickness), 300 tf, tensions '
        '10 kgf/mm2, bending -40 / 0 / +20 tf in the figure; "about 22 % of the whole" at -40 tf; '
        'kiss at every bending of the range; "a slight concave ... a phenomenon peculiar to the '
        'kiss rolling" under decrease bending.',
        'ASSUMED (see inputs.assumed): strip stiffness p/(H - h), bite half-length 2 mm, no '
        'tension feedback, the flat-strip work-roll camber at zero bending '
        f'({cam * 1e6:.4g} um on radius), no thermal or backup camber, the bending read as '
        'total, the housing reaction, steel rolls.',
        'Missing from the source: flow stress, friction, roll cambers, entry profile, the strip '
        'formula (in its refs 4 and 11); a share at zero bending; profile values only in small '
        'figures, not digitised.',
        'Centre minus edge (25 mm) at zero bending is zero by the assumed camber: the stored '
        'camber was found by a bisection of 30 halvings in 0-400 um (final interval 3.7e-13 m) '
        'and its centre minus edge is below 1e-12 m (tests/test_benchmarks.py); not a row.',
        'Solver: ' + '; '.join(statuses) + '.' + (
            ' A state with CONVERGED_WITH_DAMPED_STEPS cycled between two contact sets with '
            'full steps and converged after the one damped restart (relaxation 0.5).'
            if any(states[tf]['status'] == 'CONVERGED_WITH_DAMPED_STEPS'
                   for tf in MAS83_BENDINGS_TF) else '')]
    shares = ', '.join(f'{states[tf]["kiss_force_n"] / states[tf]["screw_load_n"] * 100:.3g} % '
                       f'at {_tf_words(tf)}' for tf in MAS83_BENDINGS_TF)
    note = (f'Not reproduced: the share is {share40 / MAS83_PUBLISHED_SHARE_MINUS_40_TF:.3g} '
            'times the published one at -40 tf with cambers, strip law and bite length '
            'assumed; the source gives no share at zero bending. Kiss shares ' + shares
            + '. Kiss at every bending: ' + ('yes' if kiss_everywhere else 'no')
            + ' (source: yes); edges thicker than the centre under decrease bending: '
            + ('yes' if concave else 'no') + ' (source: yes, "a slight concave").'
            + _range_sentence([states[tf]['range_status'] for tf in MAS83_BENDINGS_TF]))
    return _case('P3-MAS83-F17-KISS', 'Aluminium foil with the roll kiss, production-size '
                 'four-high (P3-MAS83 Fig. 17)', SOURCE_P3_MAS83, 'P3-MAS83 (= SS-S26)',
                 'FT (pp. 849 and 852, page images); EX for the rest', 'MODEL_OUTPUT', inputs,
                 notes, q, 'INDICATIVE_ASSUMED_INPUTS', note, sorted(flags))


# ------------------------------------------- TR-BOE20, steel speed effect (SPEC25 package 1)
# The four speed series of TR-BOE20 appendix E [TR-BOE20 FT] through the sheet roll gap
# (``chatter.converged_bite_state``: slab + Hitchcock fixed point) on the printed inputs of every
# row (``boe20_data``): per row, friction backed out from the measured forward slip (then the
# force and torque at it) and from the measured force (then the slip at it); law forms fitted
# to the friction from slip. Steel on a pilot mill: OTHER_METAL_CLAUSE goes with every sentence
# that uses these cases (SPEC25 L21).
BOE20_CASES = (('TR-BOE20-5B', '5B'), ('TR-BOE20-10B', '10B'), ('TR-BOE20-6', '6'),
               ('TR-BOE20-11', '11'))
BOE20_CELLS = 128                 # L4: SPEC25 section 0 item 2; checked against 256 in the tests
BOE20_MAX_RADIUS_RATIO = 3.0      # the largest derive_bite_response allows; the S2 states need it
BOE20_FRICTION_SEARCH = (0.005, 0.29)   # the brief's search range of the friction
BOE20_START_FRICTION = 0.04       # [D, SPEC25: analyst choice] first state of a search
BOE20_MARCH_STEP = 0.01           # [D, SPEC25: analyst choice] step towards a sign change
BOE20_EDGE_TOLERANCE = 1e-5       # the brief's tolerance on the friction the model accepts
BOE20_ROOT_TOLERANCE = 1e-7       # the brief's root tolerance in friction (Illinois)
BOE20_ROOT_ITERATIONS = 100
# residual after a root (L3): 1 % of the printed rounding of the signal (forward slip to
# 0.01 %-point, force to 1 N/mm) [derived in SPEC25]
BOE20_RESIDUAL = {'forward_slip_fraction': 1e-6, 'force_per_width_n_m': 10.0}
BOE20_FIT_MIN_POINTS = 4          # the brief's smallest number of points for a law fit
BOE20_E_FOLDING_GRID_M_MIN = (5.0, 3000.0, 1.02)   # tr_checks.fit_exp: from, to, factor
BOE20_ENVELOPE_RATIO = 1.5        # the reviewed Hitchcock envelope (derive_bite_response)
ROOT_STATUSES = ('FOUND', 'NOT_REACHABLE_ABOVE_MODEL_LIMIT', 'NOT_REACHABLE_BELOW_MODEL_LIMIT',
                 'NOT_FOUND_IN_SEARCH_RANGE', 'NO_ACCEPTED_START', 'RESIDUAL_NOT_MET',
                 'NOT_CONVERGED')
FIT_STATUSES = ('FITTED', 'TOO_FEW_POINTS', 'E_FOLDING_AT_THE_END_OF_THE_GRID')


def steel_law_sentence():
    """The sentence on the steel benchmark's law form for the guide (and the app, SPEC25
    package 9), from the pinned e-folding speeds of the four cases (no run)."""
    v = [RECORDED[cid]['friction_law_e_folding_speed_m_s'] for cid, _ in BOE20_CASES]
    return ('On a steel pilot mill the friction backed out from the measured forward slip falls '
            'with speed and levels off (plateau plus exponential, e-folding speed '
            f'{min(v):.3g} to {max(v):.3g} m/s over four tests, fitted against roll speed; the '
            'difference to the strip exit speed is the forward slip, a few per cent here); '
            + OTHER_METAL_CLAUSE + '. You can enter a law of this form under Tribology; it '
            'takes the strip exit speed.')


def boe20_flow_stress_pa(strip, entry_m, exit_m):
    """Mean of the printed Ludwik law over the pass, ``A + B e1^n/(n+1)`` with
    ``e1 = (2/sqrt(3)) ln(H/h)`` and zero prior strain, read as uniaxial [derived in SPEC25]."""
    s = boe20.STRIPS[strip]
    e1 = 2.0 / math.sqrt(3.0) * math.log(entry_m / exit_m)
    n = s['ludwik_n']
    return s['ludwik_a_pa'] + s['ludwik_b_pa'] * e1 ** n / (n + 1.0)


def boe20_rows(test):
    """The printed rows of one test as dicts (``boe20_data.ROW_FIELDS``), fastest first."""
    return [dict(zip(boe20.ROW_FIELDS, r)) for r in boe20.ROWS[test]]


class _Boe20Bite:
    """The slab + Hitchcock state of one row as a function of friction (warm started at the
    last converged contact radius; the fixed point is the same)."""

    def __init__(self, test, row, cells):
        t = boe20.TESTS[test]
        self.strip = boe20.STRIPS[t['strip']]
        self.row = row
        self.cells = cells
        h0, h1 = self.strip['entry_thickness_m'], row['exit_thickness_m']
        self.flow_stress_pa = boe20_flow_stress_pa(t['strip'], h0, h1)
        self.width = self.strip['width_m']
        self.ratio = None
        self.solves = 0
        self.memo = {}

    def __call__(self, mu):
        """``{'forward_slip_fraction', 'force_per_width_n_m', 'torque_per_roll_per_width_n',
        'contact_radius_ratio'}`` or ``{'refused': reason}``."""
        if mu in self.memo:
            return self.memo[mu]
        s, r = self.strip, self.row
        p = chatter.BitePass(s['entry_thickness_m'], r['exit_thickness_m'], self.width,
                             boe20.WORK_ROLL_RADIUS_M, self.flow_stress_pa, mu,
                             r['entry_tension_pa'], r['exit_tension_pa'])
        self.solves += 1
        try:
            st = chatter.converged_bite_state(
                p, cells=self.cells, max_radius_ratio=BOE20_MAX_RADIUS_RATIO,
                roll_youngs_modulus_pa=boe20.ROLL_YOUNGS_MODULUS_PA,
                roll_poisson_ratio=boe20.ROLL_POISSON_RATIO, start_radius_ratio=self.ratio)
        except ValueError as exc:
            out = {'refused': str(exc)}
        else:
            slab = st['slab']
            self.ratio = st['contact_radius_ratio']
            out = {'forward_slip_fraction': slab['forward_slip_fraction'],
                   'force_per_width_n_m': slab['separating_force_n'] / self.width,
                   'torque_per_roll_per_width_n': slab['torque_per_work_roll_nm'] / self.width,
                   'contact_radius_ratio': st['contact_radius_ratio']}
        self.memo[mu] = out
        return out


def _accept_edge(bite, ok, bad):
    """The friction at the edge of what the model accepts, between an accepted ``ok`` and a
    refused ``bad``, by bisection to ``BOE20_EDGE_TOLERANCE``; (edge, state there, refusal)."""
    why = bite(bad)['refused']
    while abs(bad - ok) > BOE20_EDGE_TOLERANCE:
        mid = 0.5 * (ok + bad)
        st = bite(mid)
        if 'refused' in st:
            bad, why = mid, st['refused']
        else:
            ok = mid
    return ok, bite(ok), why


def _pct(x):
    return f'{100.0 * x:.3g} %'


def _unreachable(status, key, target, edge, st, why):
    above = status == 'NOT_REACHABLE_ABOVE_MODEL_LIMIT'
    if key == 'forward_slip_fraction':
        what, val, at = 'forward slip', _pct(target), _pct(st[key])
    else:
        what, val, at = 'roll force', f'{target / 1e6:.4g} MN/m', f'{st[key] / 1e6:.4g} MN/m'
    reach = ('reaches before it refuses the pass' if above
             else 'gives at the lowest friction it accepts')
    sentence = (f'the measured {what} of {val} is {"above" if above else "below"} the {at} the '
                f'model {reach} (friction {edge:.4g}, R\'/R {st["contact_radius_ratio"]:.3g})')
    return {'status': status, 'friction_coefficient': None, 'model_limit': {
        'friction_coefficient': edge, 'value': st[key], 'contact_radius_ratio':
        st['contact_radius_ratio'], 'refusal_beyond': why}, 'sentence': sentence}


def boe20_root(bite, key, target, start):
    """Friction at which ``bite(mu)[key]`` equals ``target`` (L3): from ``start`` the search
    steps by ``BOE20_MARCH_STEP`` towards a sign change inside ``BOE20_FRICTION_SEARCH``; a
    refused state ends the march at the model's edge (bisection to ``BOE20_EDGE_TOLERANCE``),
    where the target out of reach is its own status with the side named and the edge's value;
    the bracket's two signs are verified before the Illinois iteration to
    ``BOE20_ROOT_TOLERANCE``, and the residual is checked after (``BOE20_RESIDUAL``)."""
    lo_s, hi_s = BOE20_FRICTION_SEARCH
    a = start
    sa = bite(a)
    if 'refused' in sa:                       # a start the model refuses: the first accepted
        k, n = 0, int(round((hi_s - lo_s) / BOE20_MARCH_STEP))
        while 'refused' in sa and k <= n:
            a = lo_s + k * BOE20_MARCH_STEP
            sa = bite(a)
            k += 1
        if 'refused' in sa:
            return {'status': 'NO_ACCEPTED_START', 'friction_coefficient': None,
                    'sentence': 'the model refuses this pass at every friction of the search',
                    'refusal': sa['refused']}
    ga = sa[key] - target
    step = BOE20_MARCH_STEP if ga < 0 else -BOE20_MARCH_STEP
    while ga != 0:
        b = min(hi_s, max(lo_s, a + step))
        if b == a:
            return {'status': 'NOT_FOUND_IN_SEARCH_RANGE', 'friction_coefficient': None,
                    'side': 'above' if step > 0 else 'below',
                    'sentence': 'no friction of the search range gives the measured value'}
        sb = bite(b)
        if 'refused' in sb:
            edge, se, why = _accept_edge(bite, a, b)
            ge = se[key] - target
            if (ge < 0) == (ga < 0) and ge != 0:
                return _unreachable('NOT_REACHABLE_ABOVE_MODEL_LIMIT' if step > 0 else
                                    'NOT_REACHABLE_BELOW_MODEL_LIMIT', key, target, edge, se, why)
            b, sb = edge, se
        gb = sb[key] - target
        if gb == 0 or (gb < 0) != (ga < 0):
            break
        a, ga = b, gb
    else:
        b, gb = a, 0.0
    if gb == 0 or ga == 0:
        x = b if gb == 0 else a
        return _root_out(bite, key, target, x, 0)
    lo, glo, hi, ghi = a, ga, b, gb
    # the bracket [lo, hi] has opposite signs here: verified above (L3)
    side, x = 0, a
    for it in range(1, BOE20_ROOT_ITERATIONS + 1):
        x = (lo * ghi - hi * glo) / (ghi - glo)
        sx = bite(x)
        if 'refused' in sx:
            return {'status': 'NOT_CONVERGED', 'friction_coefficient': None,
                    'sentence': 'the model refuses a state inside the bracket',
                    'refusal': sx['refused']}
        gx = sx[key] - target
        if gx == 0:
            break
        if (gx < 0) == (ghi < 0):
            hi, ghi = x, gx
            if side == -1:
                glo *= 0.5
            side = -1
        else:
            lo, glo = x, gx
            if side == 1:
                ghi *= 0.5
            side = 1
        if abs(hi - lo) <= BOE20_ROOT_TOLERANCE:
            break
    else:
        return {'status': 'NOT_CONVERGED', 'friction_coefficient': None,
                'sentence': 'the root search did not converge'}
    return _root_out(bite, key, target, x, it)


def _root_out(bite, key, target, x, iterations):
    st = bite(x)
    res = st[key] - target
    ok = abs(res) <= BOE20_RESIDUAL[key]
    return {'status': 'FOUND' if ok else 'RESIDUAL_NOT_MET', 'friction_coefficient': x,
            'residual': res, 'residual_tolerance': BOE20_RESIDUAL[key],
            'iterations': iterations, **{k: v for k, v in st.items()}}


def _linfit(xs, ys):
    n = len(xs)
    mx, my = math.fsum(xs) / n, math.fsum(ys) / n
    sxx = math.fsum((x - mx) ** 2 for x in xs)
    b = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b


def _rms_rel(ys, fs):
    return math.sqrt(math.fsum(((f - y) / y) ** 2 for y, f in zip(ys, fs)) / len(ys))


def boe20_fit(speeds_m_s, frictions):
    """Plateau plus exponential ``mu = c + a exp(-v/v0)`` (``v0`` on the grid of
    ``tr_checks.fit_exp``, linear least squares in (c, a)) and power ``mu = k v^-n`` (log-log),
    each with its relative rms; ``v`` the printed roll speed [TR-BOE20 FT]."""
    if len(speeds_m_s) < BOE20_FIT_MIN_POINTS:
        return {'status': 'TOO_FEW_POINTS', 'points': len(speeds_m_s),
                'minimum': BOE20_FIT_MIN_POINTS}
    vs = [v * 60.0 for v in speeds_m_s]       # the grid is in m/min (tr_checks.fit_exp)
    lo, hi, f = BOE20_E_FOLDING_GRID_M_MIN
    best, v0, k = None, lo, 0
    while v0 < hi:
        xs = [math.exp(-v / v0) for v in vs]
        c, a = _linfit(xs, frictions)
        e = _rms_rel(frictions, [c + a * x for x in xs])
        if best is None or e < best[0]:
            best = (e, v0, c, a, k)
        v0 *= f
        k += 1
    e, v0, c, a, kbest = best
    c2, b2 = _linfit([math.log(v) for v in speeds_m_s], [math.log(m) for m in frictions])
    pw = [math.exp(c2 + b2 * math.log(v)) for v in speeds_m_s]
    return {'status': ('E_FOLDING_AT_THE_END_OF_THE_GRID' if kbest in (0, k - 1)
                       else 'FITTED'), 'points': len(vs),
            'plateau_exponential': {'plateau_friction': c, 'standstill_excess': a,
                                    'e_folding_speed_m_s': v0 / 60.0, 'rms_relative': e},
            'power': {'coefficient_at_1_m_s': math.exp(c2), 'exponent': -b2,
                      'rms_relative': _rms_rel(frictions, pw)}}


def _boe20_backout_uncached(test, cells):
    rows = boe20_rows(test)
    points, start_s, start_f = [], BOE20_START_FRICTION, BOE20_START_FRICTION
    solves = 0
    for row in rows:
        bite = _Boe20Bite(test, row, cells)
        fs = boe20_root(bite, 'forward_slip_fraction', row['forward_slip'], start_s)
        ff = boe20_root(bite, 'force_per_width_n_m', row['force_per_width_n_m'], start_f)
        if fs['status'] == 'FOUND':
            start_s = fs['friction_coefficient']
        if ff['status'] == 'FOUND':
            start_f = ff['friction_coefficient']
        solves += bite.solves
        points.append({'roll_speed_m_s': row['roll_speed_m_s'],
                       'roll_speed_m_min_as_printed': row['roll_speed_m_min'],
                       'steady_flag_as_printed': row['steady_flag_as_printed'],
                       'used': row['steady_flag_as_printed'] == 'Yes',
                       'data_file': row['data_file'],
                       'exit_thickness_m': row['exit_thickness_m'],
                       'entry_tension_pa': row['entry_tension_pa'],
                       'exit_tension_pa': row['exit_tension_pa'],
                       'mean_flow_stress_pa': bite.flow_stress_pa,
                       'measured': {k: row[k] for k in ('force_per_width_n_m', 'forward_slip',
                                                        'torque_per_roll_per_width_n')},
                       'friction_from_slip': fs, 'friction_from_force': ff})
    used = [p for p in points if p['used'] and p['friction_from_slip']['status'] == 'FOUND']
    fit = boe20_fit([p['roll_speed_m_s'] for p in used],
                    [p['friction_from_slip']['friction_coefficient'] for p in used])
    if fit['status'] != 'TOO_FEW_POINTS':
        pe = fit['plateau_exponential']
        for p, row in zip(points, rows):
            mu = pe['plateau_friction'] + pe['standstill_excess'] * math.exp(
                -p['roll_speed_m_s'] / pe['e_folding_speed_m_s'])
            bite = _Boe20Bite(test, row, cells)
            st = bite(mu)
            solves += bite.solves
            p['through_the_fitted_law'] = (
                {'status': 'REFUSED', 'friction_coefficient': mu, 'refusal': st['refused']}
                if 'refused' in st else dict(st, status='COMPUTED', friction_coefficient=mu))
    return {'test': test, 'cells': cells, 'points': points, 'fit': fit, 'solves': solves}


@functools.lru_cache(maxsize=None)
def _boe20_backout_cached(test, cells):
    return json.dumps(_boe20_backout_uncached(test, cells), allow_nan=False)


def boe20_backout(test, cells=BOE20_CELLS):
    """The back-out of one TR-BOE20 test (JSON-safe; computed once per (test, cells) in a
    process and copied out, so ``run_all`` and ``table_rows`` do not recompute it)."""
    if test not in boe20.ROWS:
        raise ValueError(f'unknown TR-BOE20 test {test!r}; known: {", ".join(boe20.ROWS)}')
    return json.loads(_boe20_backout_cached(test, cells))


def _slowest_fastest(pts, which):
    """(slowest, fastest) of the used points whose root ``which`` is FOUND (ties by the order
    printed; the repeat rows near 22 m/min are both used)."""
    found = [p for p in pts if p['used'] and p[which]['status'] == 'FOUND']
    if not found:
        return None, None
    slow = min(found, key=lambda p: p['roll_speed_m_s'])
    fast = max(found, key=lambda p: p['roll_speed_m_s'])
    return slow, fast


def _speed_words(p):
    return f'{p["roll_speed_m_min_as_printed"]:g} m/min'


def _boe20_case(case_id, test):
    bo = boe20_backout(test)
    t = boe20.TESTS[test]
    strip = boe20.STRIPS[t['strip']]
    rec = RECORDED.get(case_id, {})
    pts = bo['points']
    used = [p for p in pts if p['used']]
    q, flags = [], {'OTHER_METAL_STEEL', 'PILOT_MILL', 'NO_STRAIN_RATE_TERM',
                    'CONSTANT_MEAN_FLOW_STRESS', 'ROLL_ELASTIC_CONSTANTS_ASSUMED'}
    band_rows = []

    def row(name, unit, project, reference, label, verdict=None):
        verdict = (NO_REFERENCE_VALUE if reference is None else verdict
                   or (_band_verdict(project / reference) if project is not None else
                       'RECORDED_DISCREPANCY'))
        qq = _quantity(name, unit, project, rec.get(name) if project is not None else None,
                       reference, label, row_verdict=verdict, recorded_on=RECORDED_ON_SPEC25_P1)
        q.append(qq)
        if reference is not None:
            band_rows.append(qq)
        return qq

    s_slow, s_fast = _slowest_fastest(pts, 'friction_from_slip')
    f_slow, f_fast = _slowest_fastest(pts, 'friction_from_force')
    for tag, p in (('slowest_found', s_slow), ('fastest_found', s_fast)):
        if p is None:
            continue
        fs = p['friction_from_slip']
        row(f'friction_from_slip_{tag}', '1', fs['friction_coefficient'], None,
            f'friction backed out from the measured forward slip at {_speed_words(p)}; R\'/R '
            f'{fs["contact_radius_ratio"]:.3g}')
        row(f'force_per_width_at_slip_friction_{tag}', 'N/m', fs['force_per_width_n_m'],
            p['measured']['force_per_width_n_m'],
            f'measured roll force per width at {_speed_words(p)} (MEASUREMENT, TR-BOE20 FT); '
            'project: at the friction backed out from the measured forward slip')
        row(f'torque_per_roll_per_width_at_slip_friction_{tag}', 'N',
            fs['torque_per_roll_per_width_n'], p['measured']['torque_per_roll_per_width_n'],
            f'measured torque per work roll per metre of strip width at {_speed_words(p)} '
            '(MEASUREMENT, TR-BOE20 FT: the mean of the two rolls; where it is sensed is not '
            'printed); project: at the friction backed out from the measured forward slip')
    for tag, p in (('slowest_found', f_slow), ('fastest_found', f_fast)):
        if p is None:
            continue
        ff = p['friction_from_force']
        row(f'forward_slip_at_force_friction_{tag}', '1', ff['forward_slip_fraction'],
            p['measured']['forward_slip'],
            f'measured forward slip at {_speed_words(p)} (MEASUREMENT, TR-BOE20 FT; method and '
            'uncertainty not printed); project: at the friction backed out from the measured '
            f'roll force ({ff["friction_coefficient"]:.4g})')
    ratios = [p['friction_from_slip']['force_per_width_n_m'] / p['measured'][
        'force_per_width_n_m'] for p in used if p['friction_from_slip']['status'] == 'FOUND']
    if ratios:
        row('force_rms_ratio_error_at_slip_friction', '1',
            math.sqrt(math.fsum((r - 1.0) ** 2 for r in ratios) / len(ratios)), None,
            f'rms of (model force / measured force - 1) over the {len(ratios)} steady rows '
            'where the measured forward slip is reached; no published value')
    trend = None
    if s_slow is not None and s_fast is not s_slow:
        model = (s_fast['friction_from_slip']['force_per_width_n_m']
                 / s_slow['friction_from_slip']['force_per_width_n_m'] - 1.0)
        meas = (s_fast['measured']['force_per_width_n_m']
                / s_slow['measured']['force_per_width_n_m'] - 1.0)
        trend = (model, meas)
        opposite = (model < 0) != (meas < 0)
        if opposite:
            flags.add('FORCE_TREND_OPPOSITE_TO_THE_MEASURED')
        row('force_change_slowest_to_fastest_found_at_slip_friction', '1', model,
            meas if meas != 0 else None,
            f'measured change of the roll force from {_speed_words(s_slow)} to '
            f'{_speed_words(s_fast)} (MEASUREMENT, TR-BOE20 FT); project: the same at the '
            'friction backed out from the forward slip at each speed; opposite signs are a '
            'recorded discrepancy whatever the ratio',
            'RECORDED_DISCREPANCY' if opposite else None)
    fit = bo['fit']
    if fit['status'] != 'TOO_FEW_POINTS':
        pe, pw = fit['plateau_exponential'], fit['power']
        lab = (f'fitted to the friction backed out from the forward slip at the {fit["points"]} '
               'steady rows where it is reached, against the printed roll speed (not the strip '
               'exit speed: the difference is the forward slip, a few per cent here); no '
               f'published value; fit {fit["status"]}')
        row('friction_law_plateau_exponential_rms', '1', pe['rms_relative'], None, lab)
        row('friction_law_e_folding_speed_m_s', 'm/s', pe['e_folding_speed_m_s'], None, lab)
        row('friction_law_power_rms', '1', pw['rms_relative'], None, lab)
    else:
        flags.add('TOO_FEW_POINTS_FOR_A_LAW_FIT')
    not_reached = [p for p in used if p['friction_from_slip']['status'] != 'FOUND']
    not_reached_f = [p for p in used if p['friction_from_force']['status'] != 'FOUND']
    if not_reached:
        flags.add('MEASURED_SLIP_NOT_REACHED_AT_SOME_SPEEDS')
    if not_reached_f:
        flags.add('MEASURED_FORCE_NOT_REACHED_AT_SOME_SPEEDS')
    radii = [p[k]['contact_radius_ratio'] for p in pts for k in ('friction_from_slip',
                                                                  'friction_from_force')
             if p[k]['status'] == 'FOUND']
    radii += [p[k]['model_limit']['contact_radius_ratio'] for p in pts
              for k in ('friction_from_slip', 'friction_from_force') if 'model_limit' in p[k]]
    if radii and max(radii) > BOE20_ENVELOPE_RATIO:
        flags.add('HITCHCOCK_RATIO_BEYOND_REVIEWED_ENVELOPE')
    outside = [x for x in band_rows if x['row_verdict'] == 'RECORDED_DISCREPANCY']
    verdict = 'RECORDED_DISCREPANCY' if outside or not_reached else 'WITHIN_AGREEMENT_BAND'
    flags.add('ONE_FRICTION_DOES_NOT_GIVE_BOTH_SIGNALS' if any(
        x['name'].startswith(('force_per_width_at', 'forward_slip_at'))
        for x in outside) else 'ONE_FRICTION_GIVES_BOTH_SIGNALS_WITHIN_THE_BAND')
    inputs = {
        'test': test, 'strip': t['strip'], 'grade_as_printed': strip['grade'],
        'entry_thickness_m': strip['entry_thickness_m'], 'strip_width_m': strip['width_m'],
        'work_roll_radius_m': boe20.WORK_ROLL_RADIUS_M, 'lubricant': t['lubricant'],
        'oil_temperature_degc': t['oil_temperature_degc'], 'where': t['where'],
        'ludwik_law_pa': [strip['ludwik_a_pa'], strip['ludwik_b_pa'], strip['ludwik_n']],
        'rows': 'physicroll.boe20_data.ROWS (every row as printed)',
        'model': 'chatter.converged_bite_state: slab + Hitchcock fixed point',
        'cells': BOE20_CELLS, 'max_radius_ratio': BOE20_MAX_RADIUS_RATIO,
        'friction_search': list(BOE20_FRICTION_SEARCH), 'solves': bo['solves'],
        'assumed': [
            {'name': 'roll Young modulus and Poisson ratio',
             'value': [boe20.ROLL_YOUNGS_MODULUS_PA, boe20.ROLL_POISSON_RATIO],
             'why': 'the roll material is not printed; the thesis assumes the same "classical '
                    'values of steel"'},
            {'name': 'mean flow stress over the pass, held through the bite',
             'value': [min(p['mean_flow_stress_pa'] for p in pts),
                       max(p['mean_flow_stress_pa'] for p in pts)],
             'why': 'the mean of the printed Ludwik law over each row\'s pass with zero prior '
                    'strain, read as uniaxial [derived in SPEC25]; no rate or temperature term'}],
        'not_given_by_the_source': [
            'a strain-rate term of the flow stress ("not measured")', 'the roll material',
            'the method and the uncertainty of the forward-slip measurement',
            'a gauged exit thickness (computed from the elongation)', 'motor power',
            'the mill modulus']}
    left_out = [p for p in pts if not p['used']]
    notes = [
        f'Inputs as printed [TR-BOE20 FT, {t["where"]}], every row on its own: entry and exit '
        f'tension, the exit gauge (the thesis computes it from the measured elongation by '
        'volume constancy; it is not gauged), the measured force, forward slip and torque per '
        f'work roll per metre of width; strip {strip["width_m"] * 1e3:g} mm wide, '
        f'{strip["entry_thickness_m"] * 1e3:g} mm entry gauge, work roll 391 mm, pure oil '
        f'{t["lubricant"]} at {t["oil_temperature_degc"]:g} degC.',
        'ASSUMED or derived (see inputs.assumed): roll modulus 210 GPa and Poisson ratio 0.3, '
        'the thesis\'s own assumption; the mean flow stress of the printed Ludwik law over each '
        'pass [derived in SPEC25], held constant through the bite.',
        'Not printed in the thesis, so not in the model: a strain-rate term ("not measured"), '
        'the roll material, how the forward slip was measured and its uncertainty (the only '
        'printed repeat: 3 % in force and 8 % in forward slip between two nominally identical '
        'tests at 400 m/min, Chap. 5 footnote 1), motor power.',
        'Method: per row the friction at which the model gives the measured forward slip (then '
        'the force and torque there) and the one at which it gives the measured force (then the '
        'slip there): a bracket with both signs verified before the Illinois iteration to 1e-7 '
        'in friction, the residual checked after (1 % of the printed rounding); a value the '
        'model cannot reach gets its status and the edge of what the model accepts (bisection '
        'to 1e-5), never a clamped value. 128 cells (the change to 256 cells is checked in '
        'tests/test_benchmarks.py); R\'/R up to 3 accepted, beyond the reviewed 1.5.',
        'The law forms are fitted against the printed roll speed (the mean peripheral speed of '
        'the rolls), not the strip exit speed that tribology.speed_law takes; the difference is '
        'the forward slip, ' + _pct(min(p['measured']['forward_slip'] for p in used)) + ' to '
        + _pct(max(p['measured']['forward_slip'] for p in used)) + ' here.']
    if left_out:
        notes.append('Listed and left out of the fit and of the rows: ' + ', '.join(
            f'{_speed_words(p)} (steady flag "{p["steady_flag_as_printed"]}" as printed)'
            for p in left_out) + '.')
    for p in used:
        for k, what in (('friction_from_slip', 'slip'), ('friction_from_force', 'force')):
            if p[k]['status'] != 'FOUND':
                notes.append(f'At {_speed_words(p)} no friction gives the measured {what}: '
                             f'{p[k]["sentence"]}.')
    note = _boe20_note(test, strip, pts, used, s_slow, s_fast, trend, not_reached)
    title = f'Steel pilot mill, speed effect (TR-BOE20 test {test})'
    return dict(_case(case_id, title, boe20.SOURCE, boe20.SOURCE_ID, boe20.READ_STATUS,
                      'MEASUREMENT', inputs, notes, q, verdict, note, sorted(flags)),
                points=pts, law_fit=fit)


def _boe20_note(test, strip, pts, used, s_slow, s_fast, trend, not_reached):
    """One sentence per case (L21: steel, pilot mill and the clause)."""
    thin = strip['entry_thickness_m'] < 1e-3
    ratios = [p['friction_from_slip']['force_per_width_n_m'] / p['measured'][
        'force_per_width_n_m'] for p in used if p['friction_from_slip']['status'] == 'FOUND']
    lo, hi = (min(ratios), max(ratios)) if ratios else (None, None)
    head = ('Steel pilot mill, thin hard strip' if thin else
            'Steel pilot mill, thick soft strip') + ', on the printed tensions: '
    if ratios:
        body = (f'with friction backed out from the forward slip the force is {lo:.3g} to '
                f'{hi:.3g} times the measured')
    else:
        body = 'the model does not reach the measured forward slip at any steady row'
    sr = [p['friction_from_force']['forward_slip_fraction'] / p['measured']['forward_slip']
          for p in used if p['friction_from_force']['status'] == 'FOUND']
    if sr:
        body += (f'; with friction backed out from the force the forward slip is '
                 f'{min(sr):.3g} to {max(sr):.3g} times the measured')
    if not_reached:
        top = max(p['roll_speed_m_min_as_printed'] for p in not_reached)
        body += (f'; at {top:g} m/min and below the model cannot reach the measured forward '
                 'slip at all')
    if trend is not None and (trend[0] < 0) != (trend[1] < 0):
        body += (f'; from {_speed_words(s_slow)} to {_speed_words(s_fast)} the model\'s force '
                 f'{"falls" if trend[0] < 0 else "rises"} by {abs(trend[0]) * 100:.2g} % where '
                 f'the measured force {"rises" if trend[1] > 0 else "falls"} by '
                 f'{abs(trend[1]) * 100:.2g} %: the model has no strain-rate term (register '
                 'L-DYN-10)')
    return head + body + '; ' + OTHER_METAL_CLAUSE + '.'


# ----------------------------------- a published foil-mill set-up force model (SPEC29 package 7)
# L2-WAN97 [FT through a text copy of a third-party document library, two OCR layers compared;
# research step N.R6, literature-reread-steps.md section 1; SPEC29 A1]. A REFERENCE RECORD, not
# a benchmark the tool is held to: three passes of alloy 1100 measured on a foil mill (Table 2),
# encoded with the paper's printed deformation resistance K (Table 3), so that no strain
# definition, speed or temper has to be assumed. The paper's force model
#     P = B l' K Q N_t,  l' = sqrt(R' dh),  R' = R (1 + C0 P / (B dh)),  C0 = 2.11e-5 mm2/N,
#     N_t = 1 - (lambda s_H + (1 - lambda) s_h) / K,  Q = 0.539 + a1 mu e sqrt(R'/h0) - 0.897 e
# has exactly two unknowns for a printed pass: the work-roll radius R (not printed) and the
# product a1 mu (mu is the paper's self-learning quantity, never printed; a1 is printed once as
# 9.603 and three times as 8.603, and the paper cannot settle it). So the product a1 mu is the
# fitted quantity, per pass and radius, and the implied friction is printed under BOTH readings.
# Beside it, the tool's sheet model (slab with Hitchcock flattening) gives the friction at which
# its force meets the measured force on the same grid of radii. Nothing here is a verdict on
# either model, and nothing feeds diagnose().
WAN97_SOURCE = ('L2-WAN97: a foil-mill set-up force model and three measured passes of alloy '
                '1100 (journal paper, full text read through a text copy of a document '
                'library; SPEC29 N.R6)')
WAN97_WIDTH_MM = 840.0                 # B, printed [L2-WAN97 FT]
WAN97_STOCK_MM = 1.5                   # H, the stock of the three passes, printed
WAN97_C0_MM2_N = 2.11e-5               # Hitchcock constant "for steel rolls", printed
WAN97_ROLL_E_PA = 220e9                # [derived] 16(1 - nu^2)/(pi E) = 2.11e-5 mm2/N with nu 0.3
WAN97_ROLL_NU = 0.3
WAN97_Q = (0.539, -0.897)              # the constant and the reduction term of eq. (18), printed
WAN97_A1_READINGS = (9.603, 8.603)     # eq. (18) once, p. 307 three times [L2-WAN97 FT; N.R6]
WAN97_LAMBDA = 0.6                     # [D, SPEC29: analyst choice] the middle of the printed "usually 0.5 to 0.7"; the value used is not printed
WAN97_RADII_M = (0.100, 0.115, 0.130, 0.140)   # [D, SPEC29: analyst choice] a grid over the 0.10 to 0.14 m of the brief; the radius is not printed
WAN97_CELLS = 128
WAN97_MAX_RADIUS_RATIO = 3.0
# (label, h0 mm, h1 mm, measured force kN, first tension N, second tension N, the paper's
# computed force kN, printed accuracy %, printed K MPa) [L2-WAN97 FT, Tables 2 and 3]
WAN97_PASSES = (
    ('L2-WAN97-P1', 0.40, 0.24, 1533.0, 10412.0, 6746.0, 1463.65, 4.52, 189.33),
    ('L2-WAN97-P2', 0.24, 0.15, 1564.0, 11726.0, 4914.0, 1529.86, 2.28, 209.61),
    ('L2-WAN97-P3', 0.16, 0.11, 1105.0, 6081.0, 2641.0, 1151.57, 4.21, 222.55))
WAN97_MISSING = ('the work-roll radius', 'the friction of each pass (the paper\'s self-learning '
                 'quantity)', 'the lambda used (printed only as usually 0.5 to 0.7)',
                 'the strip speed', 'the temper and anneal state of the 1.5 mm stock',
                 'which tension column is the entry tension (the headers are damaged; entry '
                 'first is taken, the other order gives a front tension of 44 % of K in pass 2)')
WAN97_BASIS = ('reference record (SPEC29 A1, N.R6): the measured forces are the reference; the '
               'paper\'s model is shown only with a1 mu fitted per pass and radius, so it is not '
               'an independent check; the tool\'s friction is the one its sheet model needs to '
               'meet the measured force at an assumed radius; neither is a verdict')


def wan97_fitted_product(h0_mm, h1_mm, force_n, t_entry_n, t_exit_n, k_mpa, radius_mm,
                         lam=WAN97_LAMBDA):
    """``(a1 mu, Q, R' mm, N_t)`` that the paper's force model needs to give ``force_n`` on a
    printed pass at an assumed work-roll radius (eqs. 1, 2, 6, 18 of L2-WAN97; flattening at
    that force; entry tension the first column)."""
    b = WAN97_WIDTH_MM
    dh = h0_mm - h1_mm
    rp = radius_mm * (1 + WAN97_C0_MM2_N * force_n / (b * dh))
    length = math.sqrt(rp * dh)
    s_entry, s_exit = t_entry_n / (b * h0_mm), t_exit_n / (b * h1_mm)
    nt = 1 - (lam * s_entry + (1 - lam) * s_exit) / k_mpa
    q = force_n / (b * length * k_mpa * nt)
    e = dh / h0_mm
    c = (q - WAN97_Q[0] - WAN97_Q[1] * e) / (e * math.sqrt(rp / h0_mm))
    return c, q, rp, nt


def _wan97_tool_friction(h0_mm, h1_mm, force_n, t_entry_n, t_exit_n, k_mpa, radius_m):
    """The friction at which the tool's sheet model (slab + Hitchcock, ``chatter``) gives the
    measured force on the pass at ``radius_m`` (``band_process.friction_from_force``); the
    uniaxial flow stress is the printed K / 1.15 (the paper's K = 1.15 sigma)."""
    from . import band_process as bproc
    w = WAN97_WIDTH_MM * 1e-3
    h0, h1 = h0_mm * 1e-3, h1_mm * 1e-3
    y = k_mpa * 1e6 / 1.15
    te, tx = t_entry_n / (w * h0), t_exit_n / (w * h1)

    def solve(mu):
        p = chatter.BitePass(h0, h1, w, radius_m, y, mu, te, tx)
        return chatter.converged_bite_state(
            p, cells=WAN97_CELLS, max_radius_ratio=WAN97_MAX_RADIUS_RATIO,
            roll_youngs_modulus_pa=WAN97_ROLL_E_PA,
            roll_poisson_ratio=WAN97_ROLL_NU)['slab']['separating_force_n']
    return bproc.friction_from_force(solve, force_n)


def _wan97_case(case_id):
    lab, h0, h1, pm, t1, t2, pc, acc, k = next(p for p in WAN97_PASSES if p[0] == case_id)
    rec = RECORDED[case_id]
    f_meas = pm * 1e3
    q = [_quantity('roll_force_n', 'N', None, None, f_meas,
                   f'measured roll force {pm:g} kN (MEASUREMENT, L2-WAN97 FT through a text '
                   f'copy, Table 2); the paper\'s own model printed {pc:g} kN (Table 3)',
                   row_verdict='REFERENCE_ONLY_INPUTS_NOT_RECORDED',
                   recorded_on=RECORDED_ON_SPEC29_P7)]
    tool_mu, paper_mu = [], []
    for r_m in WAN97_RADII_M:
        rmm = r_m * 1e3
        tag = f'r{rmm:.0f}mm'
        c, qp, rp, nt = wan97_fitted_product(h0, h1, f_meas, t1, t2, k, rmm)
        q.append(_quantity(f'paper_a1_mu_{tag}', '1', c, rec.get(f'paper_a1_mu_{tag}'), None,
                           f'the product a1 mu the paper\'s model needs for the measured force '
                           f'at an assumed radius of {rmm:.0f} mm (lambda {WAN97_LAMBDA:g}, '
                           f'entry tension first; Q {qp:.3f}); fitted, not measured',
                           recorded_on=RECORDED_ON_SPEC29_P7))
        for a1 in WAN97_A1_READINGS:
            q.append(_quantity(f'paper_friction_if_a1_{a1:.3f}_{tag}'.replace('.', '_'), '1',
                               c / a1, rec.get(f'paper_friction_if_a1_{a1:.3f}_{tag}'
                                               .replace('.', '_')), None,
                               f'the friction implied if a1 is {a1:.3f} (radius {rmm:.0f} mm); '
                               'the paper prints a1 once as 9.603 and three times as 8.603',
                               recorded_on=RECORDED_ON_SPEC29_P7))
        paper_mu.append(c / WAN97_A1_READINGS[0])
        tf = _wan97_tool_friction(h0, h1, f_meas, t1, t2, k, r_m)
        val = tf['value'] if tf['status'] == 'FOUND' else None
        tool_mu.append(val)
        q.append(_quantity(f'tool_friction_{tag}', '1', val,
                           rec.get(f'tool_friction_{tag}'), None,
                           f'the friction at which the tool\'s sheet model (slab with Hitchcock '
                           f'flattening, steel rolls of 220 GPa) meets the measured force at an '
                           f'assumed radius of {rmm:.0f} mm, flow stress the printed K / 1.15 '
                           f'({k / 1.15:.4g} MPa); search status {tf["status"]}',
                           recorded_on=RECORDED_ON_SPEC29_P7))

    def monotone(xs):
        found = [x for x in xs if x is not None]
        return len(found) >= 2 and all(b < a for a, b in zip(found, found[1:]))
    no_tool = [f'{r * 1e3:.0f} mm' for r, x in zip(WAN97_RADII_M, tool_mu) if x is None]
    recomputed_acc = abs(pm - pc) / pm * 100
    notes = [
        f'Pass {lab[-2:]} as printed [L2-WAN97 FT, Tables 2 and 3]: alloy 1100, stock '
        f'{WAN97_STOCK_MM:g} mm, width {WAN97_WIDTH_MM:g} mm, {h0:g} -> {h1:g} mm, measured force '
        f'{pm:g} kN, tensions {t1:g} N and {t2:g} N (entry first taken), printed K {k:g} MPa, '
        f'the paper\'s computed force {pc:g} kN with a printed accuracy of {acc:g} % '
        f'({recomputed_acc:.2f} % recomputed from the two forces'
        + ('; the printed 2.28 is a misprint' if lab.endswith('P2') else '') + ').',
        'The printed K is used as it is: rebuilt from the paper\'s flow law with the strain '
        'cumulative from the 1.5 mm stock it is 1.0665 times that law in all three passes, a '
        'factor the print does not explain (N.R6), so no strain, speed or temper is assumed.',
        'The tension weight lambda of 0.6 and the radii 100, 115, 130 and 140 mm are assumed [D, '
        'SPEC29: analyst choice]; lambda 0.5 to 0.7 and the other tension order move Q by 2 to 7 % (N.R6).',
        'Still missing to reproduce the pass: ' + '; '.join(WAN97_MISSING) + '.']
    flags = ['MEASUREMENT_REFERENCE_RECORD', 'RADIUS_AND_FRICTION_NOT_PRINTED',
             'A1_PRINTED_TWO_WAYS', 'NOT_A_BENCHMARK_THE_TOOL_IS_HELD_TO']
    inputs = {'alloy': '1100', 'stock_thickness_mm': WAN97_STOCK_MM,
              'width_mm': WAN97_WIDTH_MM, 'entry_thickness_mm': h0, 'exit_thickness_mm': h1,
              'measured_force_kn': pm, 'tension_first_column_n': t1,
              'tension_second_column_n': t2, 'printed_k_mpa': k,
              'paper_computed_force_kn': pc, 'printed_accuracy_percent': acc,
              'recomputed_accuracy_percent': recomputed_acc,
              'hitchcock_constant_mm2_n': WAN97_C0_MM2_N, 'lambda_assumed': WAN97_LAMBDA,
              'radii_assumed_m': list(WAN97_RADII_M), 'a1_readings': list(WAN97_A1_READINGS),
              'tool_roll_youngs_modulus_pa': WAN97_ROLL_E_PA,
              'tool_flow_stress_pa': k * 1e6 / 1.15,
              'implied_friction_falls_with_radius': {'paper_if_9_603': monotone(paper_mu),
                                                     'tool': monotone(tool_mu)},
              'missing_to_reproduce': list(WAN97_MISSING), 'basis': WAN97_BASIS}
    note = (f'Reference record: the measured force {pm:g} kN; at radii of 100 to 140 mm the '
            f'paper\'s model needs its coefficient a1 times the friction to be '
            f'{min(paper_mu) * 9.603:.3g} to '
            f'{max(paper_mu) * 9.603:.3g} (friction {min(paper_mu):.3g} to '
            f'{max(paper_mu):.3g} if a1 is 9.603, {min(paper_mu) * 9.603 / 8.603:.3g} to '
            f'{max(paper_mu) * 9.603 / 8.603:.3g} if 8.603), and the tool\'s sheet model meets '
            'the force at friction '
            + (f'{min(x for x in tool_mu if x is not None):.3g} to '
               f'{max(x for x in tool_mu if x is not None):.3g}'
               if any(x is not None for x in tool_mu) else 'none in its search range')
            + (f' (no result at {", ".join(no_tool)}: the friction would reach the strip\'s '
               'shear strength)' if no_tool else '')
            + '; the implied friction '
            + ('falls as the radius grows in both, where found'
               if monotone(paper_mu) and monotone(tool_mu)
               else 'does not fall with the radius in every series')
            + '. Not a check of either model: the radius and the friction are not printed.')
    return _case(case_id, f'Foil-mill pass {h0:g} -> {h1:g} mm, alloy 1100: measured force and '
                 'the friction two models need to meet it (reference record)', WAN97_SOURCE,
                 'L2-WAN97', 'FT', 'MEASUREMENT', inputs, notes, q,
                 'REFERENCE_ONLY_INPUTS_NOT_RECORDED', note, flags)


_CASES = {'BT-V1': _bt_v1, 'BT-V2-R89': lambda: _bt_v2('BT-V2-R89', 0.089),
          'BT-V2-R135': lambda: _bt_v2('BT-V2-R135', 0.135),
          'BT-V3-FIG1-140UM': _bt_v3_fig1, 'BT-V3-EQ29': _bt_v3_eq29, 'SS-V2': _ss_v2,
          'SS-V3': _ss_v3, 'TM-LC7': _tm_lc7, 'BT-V1-HS': _bt_v1_hs,
          'BT-V2-R89-HS': lambda: _bt_v2_hs('BT-V2-R89-HS', 0.089),
          'BT-V2-R135-HS': lambda: _bt_v2_hs('BT-V2-R135-HS', 0.135),
          'BT-V3-FIG1-140UM-HS': _bt_v3_fig1_hs, 'BT-V3-EQ29-HS': _bt_v3_eq29_hs,
          'BT-X29-LOAD-EXPONENT-HS': _bt_x29_load_exponent_hs,
          'BT-G3-FILM-E6-T42': _bt_g3_film_e6, 'BT-V4-FILM': _bt_v4_film,
          'A9-PRESSURE-LAWS-KEROSINE': _a9_pressure_laws,
          'BT-G3-CRUSHING-LAWS': _bt_g3_crushing_laws,
          'BT-V2-FRICTION-HS': _bt_v2_friction_hs,
          'TM-LA19-HEAT-SPLIT': _tm_la19_heat_split,
          'TM-LA8-SPRAY-FIT': _tm_la8_spray_fit, 'SS-V8-LOOP': _ss_v8_loop,
          'A6-ZONE-TIME-CONSTANT': _a6_zone_time_constant,
          'SS-V2-LOCAL-PLATE': _ss_v2_local_plate, 'SS-V2-WIDE-STRIP': _ss_v2_wide_strip,
          'SS-V3-WIDE-STRIP': _ss_v3_wide_strip, 'SS-V14': _ss_v14_foil_factor,
          'BT-G13-SPEED-EFFECT': _bt_g13_speed_effect,
          'P3-JIA11-T2-KISS': _p3_jia11_t2_kiss, 'P3-MAS83-F17-KISS': _p3_mas83_f17_kiss,
          **{cid: functools.partial(_boe20_case, cid, test) for cid, test in BOE20_CASES},
          **{p[0]: functools.partial(_wan97_case, p[0]) for p in WAN97_PASSES}}


def run_case(case_id: str) -> dict:
    """One benchmark case (JSON-safe dict). ValueError for an unknown id."""
    if case_id not in _CASES:
        raise ValueError(f'unknown benchmark case {case_id!r}; known: {", ".join(CASE_IDS)}')
    return _CASES[case_id]()


def run_all() -> dict:
    """Every encoded case, the not-encoded list and the limitations."""
    return {'status': STATUS, 'cases': [run_case(i) for i in CASE_IDS],
            'not_encoded': [dict(e) for e in NOT_ENCODED], 'limitations': list(LIMITATIONS)}


def table_rows(result=None) -> list:
    """Rows for the guide: id, quantity, project, reference, ratio, verdict.

    ``verdict`` is the row verdict: ``NO_REFERENCE_VALUE`` for a quantity without a published
    value (project value recorded only), else the verdict the case set for the row or, by
    default, the case verdict (also in ``case_verdict``).
    """
    result = run_all() if result is None else result
    rows = []
    for case in result['cases']:
        for q in case['quantities']:
            rows.append({'id': case['id'], 'quantity': q['name'], 'unit': q['unit'],
                         'project': q['project_value'], 'reference': q['reference_value'],
                         'reference_label': q['reference_label'],
                         'ratio': q['ratio_project_to_reference'], 'verdict': q['row_verdict'],
                         'case_verdict': case['verdict']})
    return rows


def _stand(stand):
    """``StandModel`` from a stand dict: directly when it carries the two damping coefficients
    (``work_backup_damping_n_s_m``, ``housing_damping_n_s_m``), else from
    ``modal_damping_ratio``."""
    if 'work_backup_damping_n_s_m' in stand or 'housing_damping_n_s_m' in stand:
        model = chatter.StandModel(*(stand[k] for k in (
            'work_roll_mass_kg', 'backup_roll_mass_kg', 'work_backup_contact_stiffness_n_m',
            'housing_stiffness_n_m', 'work_backup_damping_n_s_m', 'housing_damping_n_s_m')))
        model.validate()
        return model
    return chatter.StandModel.from_modal_damping(
        stand['work_roll_mass_kg'], stand['backup_roll_mass_kg'],
        stand['work_backup_contact_stiffness_n_m'], stand['housing_stiffness_n_m'],
        stand['modal_damping_ratio'])


_PASS_KEYS = ('entry_thickness_m', 'exit_thickness_m', 'width_m', 'work_roll_radius_m',
              'mean_flow_stress_pa', 'friction_coefficient', 'entry_tension_pa',
              'exit_tension_pa')


def _bite_pass(bite_pass):
    try:
        return chatter.BitePass(*(bite_pass[k] for k in _PASS_KEYS))
    except KeyError as exc:
        raise ValueError(f'missing key {exc} in bite_pass') from exc


def equivalent_coulomb_friction(bite_pass: dict, friction_factor, shear_yield_pa,
                                **bite_options) -> dict:
    """Coulomb coefficient with the same mean friction stress as a friction factor [D, SPEC18].

    Fixed point ``mu <- m*k*width*L/F`` on ``chatter.derive_bite_response`` (``bite_options``
    are passed to it), started at 0.025, tolerance 1e-9 on mu, at most 50 derivations; the
    returned ``friction_coefficient`` is the one the last bite was derived with. ``bite_pass``:
    the ``chatter.BitePass`` fields except ``friction_coefficient`` (ignored if present).
    ValueError when it does not converge or a derivation is rejected.
    """
    m = _finite_positive('friction_factor', friction_factor)
    k = _finite_positive('shear_yield_pa', shear_yield_pa)
    mu = 0.025
    for n in range(1, 51):
        bite = chatter.derive_bite_response(_bite_pass(dict(bite_pass, friction_coefficient=mu)),
                                            **bite_options)
        p_mean = bite.separating_force_n / (bite_pass['width_m'] * bite.contact_length_m)
        new = m * k / p_mean
        if abs(new - mu) <= 1e-9:
            return {'friction_coefficient': mu, 'mean_pressure_pa': p_mean,
                    'mean_friction_stress_pa': m * k, 'friction_factor': m,
                    'shear_yield_pa': k, 'derivations': n,
                    'basis': 'mu*p_mean = m*k by fixed point mu <- m*k*width*L/F on the '
                             'slab + Hitchcock bite [D, SPEC18]'}
        mu = new
    raise ValueError('equivalent Coulomb friction not converged in 50 bite derivations')


def _onset(c, measured_speed, measured_freq):
    speed, freq = c['critical_exit_speed_m_s'], c['onset_frequency_hz']
    return {'bite_damping_transit_fraction': c['bite_damping_transit_fraction'],
            'critical_status': c['status'], 'critical_exit_speed_m_s': speed,
            'onset_frequency_hz': freq,
            'speed_ratio_to_measured': _ratio(speed, measured_speed),
            'frequency_ratio_to_measured': _ratio(freq, measured_freq)}


def chatter_onset_comparison(stand: dict, spans: dict, bite_pass: dict, *,
                             measured_critical_speed_m_s, measured_frequency_hz,
                             bite_damping_transit_fraction=0.5, roll_youngs_modulus_pa=210e9,
                             roll_poisson_ratio=0.3, cells=256,
                             speed_range_m_s=(0.05, 60.0)) -> dict:
    """Predicted chatter onset (with and without bite damping) beside a measured pair.

    ``stand``: the keys of a band case's ``stand`` section (masses, stiffnesses,
    ``modal_damping_ratio``), or the masses and stiffnesses with ``work_backup_damping_n_s_m``
    and ``housing_damping_n_s_m`` (the stand is then built directly); ``spans``:
    ``strip_youngs_modulus_pa``, ``entry_span_length_m``, ``exit_span_length_m``;
    ``bite_pass``: the eight ``chatter.BitePass`` fields. Uses ``StandModel.from_modal_damping``
    (or the direct constructor), ``derive_bite_response`` (slab + Hitchcock) and
    ``critical_speed`` over ``speed_range_m_s``. A harness: it holds no mill of its own.
    """
    speed_m = _finite_positive('measured_critical_speed_m_s', measured_critical_speed_m_s)
    freq_m = _finite_positive('measured_frequency_hz', measured_frequency_hz)
    try:
        model = _stand(stand)
        sp = chatter.StripSpans(spans['strip_youngs_modulus_pa'], spans['entry_span_length_m'],
                                spans['exit_span_length_m'])
        bp = chatter.BitePass(*(bite_pass[k] for k in _PASS_KEYS))
    except KeyError as exc:
        raise ValueError(f'missing key {exc} in stand, spans or bite_pass') from exc
    sp.validate()
    bite = chatter.derive_bite_response(bp, roll_youngs_modulus_pa=roll_youngs_modulus_pa,
                                        roll_poisson_ratio=roll_poisson_ratio, cells=cells)
    crit = chatter.critical_speed(model, bite, sp, speed_range_m_s=speed_range_m_s,
                                  bite_damping_transit_fraction=bite_damping_transit_fraction)
    zero = crit.get('without_bite_damping', crit)
    return {'status': STATUS,
            'measured_critical_speed_m_s': speed_m, 'measured_frequency_hz': freq_m,
            'with_bite_damping': _onset(crit, speed_m, freq_m),
            'without_bite_damping': _onset(zero, speed_m, freq_m),
            'bite': bite.to_dict(), 'flags': list(crit['flags']),
            'limitations': ['Linear single-stand negative-damping screen (chatter.py); bite '
                            'damping is the declared beta heuristic, shown with and without.',
                            'A tandem mill is outside the single-stand model.']}


def _model_row(derive, bite_pass, width):
    try:
        out = derive(bite_pass)
    except ValueError as exc:
        return {'rejected': str(exc)}
    bite, extra = out if isinstance(out, tuple) else (out, None)
    row = {'force_per_width_n_m': bite.separating_force_n / width,
           'forward_slip_fraction': bite.forward_slip_fraction,
           'contact_length_m': bite.contact_length_m,
           'strip_modulus_per_width_pa': bite.strip_modulus_n_m / width,
           'exit_tension_force_sensitivity_per_width_m': -bite.dforce_dexit_tension_m2 / width,
           'flags': list(bite.flags)}
    if extra is not None:
        row['zone_structure'] = extra['extra']['zone_structure']
        row['load_exponent_in_friction'] = extra['extra']['load_exponent_in_friction']
    return row


def bite_model_comparison(case) -> dict:
    """Hitchcock, experimental mattress and reduced half-space bite of the case pass and every
    schedule pass, side by side, with the same inputs (each model's own rejection reason where
    it has no solution). A comparison of models with each other, not a correction of any of
    them: the spread is a measure of what is not known [SPEC18 package 4].

    ``case``: a band case dict (validated by ``band_diagnosis.validate_case``). The strip
    modulus of the half-space thickness spring is ``material.youngs_modulus_pa/(1 - 0.33^2)``.
    """
    from . import band_diagnosis as bd
    from . import band_process as bproc
    from .foil_bite import derive_bite_response_mattress
    from .halfspace_bite import derive_bite_response_half_space
    eff = bd.validate_case(case)
    st, o, m = eff['stand'], eff['model_options'], eff['material']
    e, nu = st['roll_youngs_modulus_pa'], st['roll_poisson_ratio']
    width = eff['pass']['width_m']
    es = m['youngs_modulus_pa'] / (1 - bd.bw.STRIP_POISSON_RATIO ** 2)
    models = {
        'hitchcock': lambda bp_: chatter.derive_bite_response(
            bp_, roll_youngs_modulus_pa=e, roll_poisson_ratio=nu, cells=o['cells'],
            max_radius_ratio=o['max_radius_ratio']),
        'experimental_mattress': lambda bp_: derive_bite_response_mattress(
            bp_, roll_youngs_modulus_pa=e, roll_poisson_ratio=nu,
            cells=max(o['cells'], bd.MATTRESS_MIN_CELLS)),
        'reduced_half_space': lambda bp_: derive_bite_response_half_space(
            bp_, roll_youngs_modulus_pa=e, roll_poisson_ratio=nu,
            strip_plane_strain_modulus_pa=es,
            shear_cap_factor=o.get('shear_cap_factor', 1.0), with_state=True)}
    rows = []
    for label, src in bproc.pass_rows(eff):
        bp_ = bproc.bite_pass(eff, src)
        row = {'label': label, 'entry_thickness_m': src['entry_thickness_m'],
               'exit_thickness_m': src['exit_thickness_m'],
               'friction_coefficient': src['friction_coefficient']}
        for name, derive in models.items():
            row[name] = _model_row(derive, bp_, width)
        rows.append(row)
    return {'status': STATUS, 'case_name': eff['name'], 'rows': rows,
            'strip_plane_strain_modulus_pa': es,
            'note': 'The same inputs in three bite models. The models disagree by up to a factor '
                    'of about 2 in force at foil gauge; the spread measures what is not known '
                    '(friction, with a load exponent of about 3 there, is the larger unknown). '
                    'Not a correction of the mattress or the Hitchcock numbers.',
            'limitations': ['Each model has its own domain and status; none is validated on a '
                            'mill.']}


def _fmt(value):
    if value is None:
        return '-'
    return f'{value:.6g}'


def main(argv=None):
    """``python -m physicroll.benchmarks [--json] [--bite-comparison CASE.json]``."""
    parser = argparse.ArgumentParser(
        description='Project values beside published benchmark values (software comparison, '
                    'not physical validation)')
    parser.add_argument('--json', action='store_true', help='print the full result as JSON')
    parser.add_argument('--bite-comparison', metavar='CASE.json',
                        help='print the three bite models side by side for a band case')
    args = parser.parse_args(argv)
    if args.bite_comparison:
        with open(args.bite_comparison, encoding='utf-8') as fh:
            comp = bite_model_comparison(json.load(fh))
        if args.json:
            print(json.dumps(comp, indent=1, allow_nan=False))
            return 0
        print(comp['note'])
        print(f'{"pass":40} {"model":22} {"F/w N/m":>12} {"slip":>8} {"L mm":>7} '
              f'{"Q/w Pa":>11}  structure')
        for row in comp['rows']:
            for name in ('hitchcock', 'experimental_mattress', 'reduced_half_space'):
                r = row[name]
                if 'rejected' in r:
                    print(f'{row["label"][:40]:40} {name:22} rejected: {r["rejected"][:60]}')
                    continue
                print(f'{row["label"][:40]:40} {name:22} {r["force_per_width_n_m"]:12.6g} '
                      f'{r["forward_slip_fraction"]:8.4f} {r["contact_length_m"] * 1e3:7.3f} '
                      f'{r["strip_modulus_per_width_pa"]:11.4g}  {r.get("zone_structure", "")}')
        return 0
    result = run_all()
    if args.json:
        print(json.dumps(result, indent=1, allow_nan=False))
        return 0
    print(STATUS)
    print(f'agreement band on project / reference: {AGREEMENT_BAND[0]}-{AGREEMENT_BAND[1]}')
    rows = table_rows(result)
    width = max([28] + [len(r['quantity']) for r in rows])
    print(f'{"id":18} {"quantity":{width}} {"project":>12} {"reference":>12} {"ratio":>8}  '
          'verdict')
    for r in rows:
        print(f'{r["id"]:18} {r["quantity"]:{width}} {_fmt(r["project"]):>12} '
              f'{_fmt(r["reference"]):>12} {_fmt(r["ratio"]):>8}  {r["verdict"]}')
    print('TM-LC7 project values rest on three substitutions; its speed rows are indicative '
          'only:')
    for line in TM_LC7_SUBSTITUTIONS:
        print('  ' + line)
    print('not encoded:')
    for e in result['not_encoded']:
        print(f'  {e["id"]}: {e["reason"]}')
    for line in result['limitations']:
        print('- ' + line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
