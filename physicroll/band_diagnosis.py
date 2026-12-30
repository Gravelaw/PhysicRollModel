"""Band / chatter-mark root-cause SCREENING engine (opt-in, standard library only).

Status: ``SCREENING_RESULT_NOT_PLANT_VALIDATED``. This module wires the linear chatter
model (``physicroll.chatter``) and the kinematic / material / lubrication / spray screens
(``physicroll.band_signatures``) to one case file, then tallies observations against twenty
candidate band mechanisms in two families: ten TRANSVERSE (marks across the strip) and ten
LENGTHWISE (bands along the strip at fixed width positions, ``physicroll.band_width``). It
does NOT certify a cause and does NOT produce probabilities: each hypothesis gets an ordinal
evidence tally (score = sum of supports 3/2/1 minus sum of contradictions 6/2/1 for
strong/moderate/weak), and a standing.

Case file: JSON ``physicroll.band_case.v1`` or ``physicroll.band_case.v2`` with strict keys
(see ``docs/band-diagnosis.md``). v2 = v1 plus optional sections ``width_model``,
``tribology``, ``hardening``, ``gauge_control``, ``drive``, ``incoming_variation``, the option
``model_options.bite_model`` and thirteen lengthwise observation fields; the coupled process
sections live in ``physicroll.band_process``, the lengthwise physics and hypotheses in
``physicroll.band_width``. All quantities SI; unit suffix in every field name. ``null``
observations mean "not observed" and always give ``NOT_OBSERVED`` evidence, never a
contradiction.

Physics used (see the two modules for the equations and sign conventions):
- third-octave chatter: tension-feedback instability of the symmetric (gap-changing) stack
  mode; critical exit speed with the supplied bite-damping closure fraction beta and with
  beta = 0 (Tlusty et al. 1982; Hu, Zhao & Ehmann 2006; Kimura et al. 2003);
- pitch laws: fixed frequency F gives pitch p = u_x/F (proportional to speed); roll-borne or
  order-locked marks give p = pi*D*(1+f)/n (speed independent); coil-locked p = pi*D_coil
  (Kim et al. 2012, f = v/p; Krueger, Richard & Peretic 2019, order analysis);
- fifth octave: antisymmetric mode (both work rolls in phase between the backup rolls,
  600-1200 Hz, 10-40 mm pitch, little gauge change; Innoval Technology);
- bearing orders (Randall & Antoni 2011), Lueders / yield-point bending window, herringbone,
  forward slip, inlet film, spray coverage and free thermal growth (see band_signatures).

Interpretations of the evidence rules that the written rules leave open (documented in
``docs/band-diagnosis.md``):
- the set of observed frequencies f_obs is u/p for every pitch observation plus
  ``measured_vibration_hz`` when given (a measured stand frequency at the operating speed);
- a criterion evaluated per observation (frequency band, pitch band, pitch match) is reported
  as ONE evidence item whose verdict is the least favourable over the observations, because a
  single source must explain every observation and repeated observations must not be counted
  as independent evidence;
- coil-locked hypothesis: coil diameters supplied but no pitch match -> CONTRADICTS weak
  (mirrors the drive/bearing rule); coolant data with under-cooled stripes but observed band
  positions matching none of them -> CONTRADICTS weak (mirrors the uniform-coverage rule);
- only ``BLOCKED_NOZZLE`` stripes and ``UNCOVERED`` zones count as band-risk positions; the
  regular ``NOZZLE_PATTERN`` overlap alternation of a healthy header does not.
Rule CHANGED against the written spec: ``CONSISTENT_LEADING`` also needs at least one
SUPPORTS item based on a plant observation (model-only support could otherwise make a
hypothesis 'leading' with every observation null; see ``rank_hypotheses``).

Phase-2 fixes (SPEC6 6.0): lever directions are NOT_ASSESSABLE when the variant input equals
the baseline (zero tension) or both ratios are within 1e-9 of 1; span / damping variants are
built inside the handler, so a rejected variant is a rejected row, not an aborted diagnosis.

Phase 3 (SPEC9, battery foil 25-60 um): the v2 observation schema gains six OPTIONAL fields
(``bw.OBS_FOIL_BOOL``) and ``width_model.shape_inputs``; the width section runs without a bite
(its bite-free parts; shape parts individually NOT_ASSESSABLE); an exit gauge below 100 um adds
the flag ``CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED`` and the ``foil_regime`` block
(closed-gap onset 50-200 um reported, sources disagree [V S8, S16, S17]; NO roll-kissing
model; the lever table and gauge control assume an open gap; wrinkle rule of thumb
I = 1e5 * exit tension / E [V S27; D]); the strip map handles a leading torsional hypothesis
(pitch = u_op / matched computed torsional mode); a new rule-based lengthwise hypothesis
``foil_tension_lines`` [V S27, S28].

NOT modelled: anything band_signatures / chatter / the phase-2 modules do not model (limit
cycles, strip break, roll bending, film dynamics beyond the placeholder closure, time-domain
fifth-octave regeneration), and any plant calibration.
"""
import copy
from dataclasses import replace
import json
import datetime
import math

from . import band_process as bp
from . import band_faults
from . import band_history
from . import band_products
from . import band_signatures as bs
from . import band_thermal
from . import band_width as bw
from . import band_sensors
from . import foil_gauge
from . import mill_limits
from . import recipe_rules
from . import run_stage
from . import setup_check
from . import band_roll_stack
from . import closed_gap_wording as cgw
from .chatter import (BitePass, BiteResponse, StandModel, StripSpans, critical_speed,
                      derive_bite_response, frequency_response, natural_frequencies, simulate,
                      stability)
from .chatter import BITE_MIN_EXIT_THICKNESS_M as chatter_BITE_MIN_EXIT_THICKNESS_M
from .chatter import HITCHCOCK_MIN_EXIT_THICKNESS_M
from .chatter import _converged_bite as chatter_converged_bite
from .chatter import REDUCTION_EXTENDED_FLAG
from .foil_bite import (EXTENDED_GAUGE_FLAG, EXTENDED_GAUGE_LIMITATION,
                        EXTENDED_REDUCTION_LIMITATION, LARGE_SLIP_EXPLANATION, LARGE_SLIP_FLAG,
                        planned_slip, derive_bite_response_mattress, solve_mattress_bite)
from . import halfspace_bite
from . import reject_register
from . import thin_gauge
from . import friction_start

CASE_SCHEMA_V1 = 'physicroll.band_case.v1'
CASE_SCHEMA_V2 = 'physicroll.band_case.v2'
CASE_SCHEMA = CASE_SCHEMA_V1          # phase-1 name kept (the v1 schema)
CASE_SCHEMAS = (CASE_SCHEMA_V1, CASE_SCHEMA_V2)
BITE_MODELS = ('hitchcock', 'mattress', 'auto', 'half_space', 'auto_half_space')
MATTRESS_MIN_CELLS = 200
HALF_SPACE_USED_FLAG = 'BITE_FROM_REDUCED_HALF_SPACE_MODEL'
HALF_SPACE_LIMITATION = (
    'Reduced half-space bite: its load depends on how the bite ends are closed; on the '
    'published foil case it gives 88.9 to 92.9 where the printed model gives 78 to 134 '
    'depending on an unstated end length [computed, SPEC18].')
HALF_SPACE_WARM_START_DISTANCE = 0.25   # SPEC18 package 4: warm start below this distance
STATUS = 'SCREENING_RESULT_NOT_PLANT_VALIDATED'
# SPEC24 package 3: the set-up path of diagnose(); what it leaves out (result paths), each
# reading band_process.not_computed_setup() (the hypotheses: empty lists with a status)
PATHS = ('diagnosis', 'setup')
SETUP_HYPOTHESES_STATUS = 'NOT_COMPUTED_SETUP_PATH'
SETUP_PATH_SKIPPED = (
    'signatures', 'hypotheses', 'leading_hypotheses', 'family_summary', 'strip_map',
    'recommended_next_measurements', 'time_simulation', 'forced_response', 'width.gauge_trend',
    'width.flatness_control', 'width.zone_step_test', 'width.thermal_sensitivity.per_pass',
    'measurement.thickness_gauge.not_detected_note',
    'measurement.thickness_gauge.hypotheses_using_the_observation')
SETUP_PATH_LEAN_SKIPPED = (
    'levers', 'chatter.speed_consistent',
    'width.roll_stack.levels.<level>.kiss_onset.added_camber',
    'width.roll_stack.levels.<level>.kiss_onset.strip_width')
REALISTIC_MAX_EXIT_SPEED_M_S = 35.0     # analyst choice: resonant speeds above are dropped
SPEED_SCAN_M_S = (0.05, 60.0)
GROWTH_CURVE_POINTS = 60
SPECTRUM_POINTS = 150
SPECTRUM_RANGE_HZ = (1.0, 2000.0)
TRACE_PERIODS = 40
TRACE_MAX_SAMPLES = 1200
RUNOUT_REFERENCE_M = 1e-6
TORSIONAL_GENERIC_BAND_HZ = (5.0, 30.0)
LEVER_UNITY_TOLERANCE = 1e-9
WEIGHT_POINTS_SUPPORT = {'strong': 3, 'moderate': 2, 'weak': 1}
WEIGHT_POINTS_CONTRADICT = {'strong': 6, 'moderate': 2, 'weak': 1}
VERDICTS = ('SUPPORTS', 'CONTRADICTS', 'NEUTRAL', 'NOT_OBSERVED')
ORIENTATIONS = ('transverse', 'diagonal', 'chevron', 'longitudinal', 'irregular')
FIRST_SEEN = ('bite_exit', 'incoming_strip', 'after_bending_or_levelling')
SCORE_NOTE = ('The score is an ordinal evidence tally (supports 3/2/1 minus contradictions '
              '6/2/1 for strong/moderate/weak), not a probability and not a certified cause.')

SOURCES = (
    'Tlusty, Chandra, Critchley, Paton (1982) "Chatter in Cold Rolling", CIRP Ann. 31:195, '
    'doi:10.1016/s0007-8506(07)63296-x (abstract only read).',
    'Yun, Wilson, Ehmann (1998) Int. J. Mach. Tools Manuf., doi:10.1016/s0890-6955(97)00133-8 '
    '(cited, not read).',
    'Hu, Zhao, Ehmann (2006) Proc. IMechE B, doi:10.1243/09544054B06804, as reproduced in '
    'Heidari & Forouzan (2013) J. Adv. Res., https://pmc.ncbi.nlm.nih.gov/articles/PMC4260885/',
    'Kimura, Sodani, Nishiura, Ikeuchi, Mihara (2003) ISIJ Int. 43:77 (5-DOF model, stability '
    'index, friction band).',
    'Niroomand, Forouzan, Salimi, Shojaei (2012) ISIJ Int. 52:2245, '
    'doi:10.2355/isijinternational.52.2245; (2015) ISIJ Int. 55:637.',
    'Zeng, Zang, Gao (2016) Shock & Vib., doi:10.1155/2016/2347386 (tension lowers critical '
    'speed).',
    'Innoval Technology (Farley): innovaltec.com mill-vibration, strip-chatter-marks and '
    'chatter-cold-rolling-mill blogs (fifth octave 600-1200 Hz, 10-40 mm pitch; aluminium '
    'case 315 Hz at 470 m/min = 2xBPFI of a work-roll bearing, 20-25 mm pitch).',
    'Krueger, Richard, Peretic (SMS group) AISTech 2019 "Chatter Management at Cold Rolling '
    'Mills Today" (order analysis).',
    'Kim, Kim, Park et al. (2012) ISIJ Int. 52:2042, doi:10.2355/isijinternational.52.2042 '
    '(f = v/p).',
    'Randall & Antoni (2011) MSSP, doi:10.1016/j.ymssp.2010.07.017 (bearing frequencies).',
    'Zhang et al. (2016) IET J. Eng., doi:10.1049/joe.2016.0182 (aluminium single-stand 4-high '
    'geometry).',
    'Heidari, Forouzan, Akbarzadeh (2014) ISIJ Int. 54:2349 (lumped stack values, steel mill).',
    'Aluminum Association (2002) Visual Quality Characteristics of Aluminum Sheet and Plate '
    'QCA-1, 4th ed.',
    'Choi, Jin, Kang (1998) Scripta Mater. 38(6):887 (Type A Lueders below ~40 um grain size).',
    'de Codes, Hopperstad, Engler, Lademo, Embury, Benallal (2011) Metall. Mater. Trans. A 42, '
    'doi:10.1007/s11661-011-0749-1 (5182-O band strain ~0.01).',
    'Reynolds US 4,081,294 (1978); Li et al. (2020) (cold work / pre-stretch removes the '
    'yield plateau).',
    'Mucsi (2018) Eng. Fail. Anal. 83, doi:10.1016/j.engfailanal.2017.09.022 (coil breaks).',
    'Komori (1996) J. Mater. Process. Technol. 60:377, doi:10.1016/0924-0136(96)02357-6 '
    '(herringbone pitch = arc of contact).',
    'Szucs et al. (2020) Mater. Sci. Eng. (Miskolc) 45(1):284; Alcoa US 5,508,119 (1996) citing '
    'Schey (1983) (herringbone onset ~40-45 % reduction).',
    'Reid & Schey (1978) ASLE Trans. 21(3), doi:10.1080/05698197808982874 (full film, negative '
    'forward slip).',
    'Sutcliffe (2002) in Lenard (ed.) Metal Forming Science and Practice, '
    'doi:10.1016/b978-008044024-8/50004-7 (film ratio regimes).',
    'Lloyd (Lechler, 2010) "Fundamentals of roll cooling and control of flatness at primary '
    'cold reduction"; Tucker (Lechler, 2006) "Flatness and profile ... spray actuators".',
)
DISAGREEMENTS = (
    'Effect of friction on chatter is disputed: Yarita (high friction worse), Chefneux (low '
    'friction worse), Kimura et al. 2003 (an optimum band). This model gives whatever its '
    'slab-derived sensitivities give; see the lever table.',
    'Effect of tension is disputed: Heidari (little effect) vs Zeng, Zang & Gao 2016 (higher '
    'tension lowers the critical speed).',
    'The lumped-spring strip span is inaccurate near the span axial wave resonance c/(2L) '
    '(about 640 Hz for a 4 m aluminium span); Niroomand et al. 2015 compare lumped and wave '
    'span models.',
)
LIMITATIONS = (
    'Screening result on unvalidated, uncalibrated models; no plant validation is claimed.',
    SCORE_NOTE,
    'The chatter model is linear: it cannot predict limit-cycle amplitude, mark severity or '
    'strip break, and a forced response at an unstable operating point is formal only.',
    'Strip spans are lumped springs (inaccurate near the span wave resonance c/(2L)).',
    'Circular (Hitchcock) roll flattening is not valid toward foil gauges; thinner passes need '
    'supplied bite sensitivities (model_options.bite_response_override).',
    'The bite-damping closure (fraction beta of transit time) is a declared heuristic; results '
    'without it (beta = 0) are reported alongside.',
    'Friction is an input unless tribology.use_computed_friction is set; the friction-speed '
    'closure of bite_tribology is an unfitted placeholder whose slope, not level, is used.',
    'Fifth-octave regeneration (backup-roll marking) is screened kinematically, not simulated '
    'in time; the antisymmetric mode frequency is an undamped lumped estimate.',
    'Spray coverage is a geometric footprint count; the phase-1 thermal growth is a '
    'free-expansion upper bound with no axial conduction (the v2 width_model solves the '
    'roll temperature field instead).',
    'The lengthwise physics (roll thermal stripes, shape chain, coil ridges, troughs) rests on '
    'planner-derived and memory formulas flagged in each result; no plant validation.',
    # SPEC17 B4 [D, re-derived in SPEC17; r-values TM-LB1 EX]
    'The plane-strain factor is the isotropic 2/sqrt(3); published r-values of one 16 um '
    '1235-H18 foil would move it by -12 % to +1 % under Hill\'s 1948 criterion (table in '
    'docs/thin-gauge-products.md).',
)

# confirming tests and levers per hypothesis (drawn from mill practice; plain words)
HYPOTHESES = (
    ('third_octave_self_excited_chatter', 'Third-octave self-excited gauge chatter',
     'Tension-feedback instability of the symmetric (gap-changing) roll-stack mode: the gap '
     'opens, more strip is drawn in, entry tension rises with a 90 degree lag and the force '
     'component in phase with gap velocity feeds energy into the stack above a critical speed.',
     'Stone the strip and measure the mark pitch at two steady speeds: pitch should scale with '
     'speed (fixed frequency near the loaded symmetric mode); confirm thickness variation on '
     'the exit gauge or X-ray trace at that frequency during a slow speed ramp.',
     ('reduce exit speed below the critical speed', 'raise friction / adjust oil '
      'additive level or viscosity', 'lower the pass reduction', 'lower the entry tension',
      'lengthen or alter the free entry span', 'add damping to the stack')),
    ('fifth_octave_roll_stack_resonance', 'Fifth-octave roll-stack resonance',
     'Forced or resonant vibration of the antisymmetric mode (both work rolls moving together '
     'between the backup rolls, little gauge change), regenerated by marks printed on the '
     'backup roll.',
     'Chock accelerometers during a speed ramp: a resonance near the antisymmetric mode '
     '(500-1200 Hz) with the two work-roll chocks in phase; inspect the backup-roll '
     'barrel for a faint regular pattern.',
     ('change speed away from the resonant speed of the exciting order',
      'regrind or change the backup rolls if they carry a printed pattern',
      'remove the order-locked excitation (bearing, gear, spindle)')),
    ('work_roll_borne_marks', 'Work-roll-borne marks (damage, ovality, grinder chatter)',
     'A mark, flat or grinder-chatter pattern on a work roll prints once (or n times) per '
     'revolution, so the strip pitch is the work-roll circumference over n.',
     'Measure the pitch and compare with the work-roll circumference times (1 + forward '
     'slip); inspect / profile the work roll; roll-change test.',
     ('change the work rolls', 'check grinding (wheel balance, chatter on the grinder)',
      'inspect the work-roll surface for damage or pick-up')),
    ('backup_roll_borne_marks', 'Backup-roll-borne marks',
     'A mark or pattern on a backup roll transfers at equal surface pitch to the work roll and '
     'then to the strip, so the pitch is the backup-roll circumference over n.',
     'Inspect the backup-roll barrel; compare the pitch with the backup-roll circumference '
     'times (1 + forward slip); backup-roll change test.',
     ('change / regrind the backup rolls', 'check backup-roll grinding quality')),
    ('order_locked_drive_or_bearing_excitation', 'Order-locked drive or bearing excitation',
     'A gear mesh, bearing defect or spindle order forces the stack at a fixed multiple of '
     'roll rotation, so the pitch stays constant when speed changes.',
     'Chock accelerometer speed-ramp order map: a line at a fixed order of work-roll rotation '
     'matching the mark pitch; bearing inspection (inner/outer race) or gearbox check.',
     ('replace the defective bearing / gear', 'align spindles and couplings',
      'avoid speeds where the order crosses a stack mode')),
    ('torsional_or_low_frequency_drive_vibration', 'Torsional / low-frequency drive vibration',
     'A drivetrain torsional mode or stick-slip in the 5-30 Hz range modulates roll speed and '
     'tension, printing long-pitch marks.',
     'Motor current / torque and tension signals: a 5-30 Hz component; check whether the '
     'mark pitch scales with speed.',
     ('retune drive speed / tension controllers', 'check couplings and spindle backlash')),
    ('coil_or_mandrel_locked_marks', 'Coil- or mandrel-locked marks',
     'A step, a lap or a mandrel feature repeats once per coil revolution, so the pitch equals '
     'the coil circumference (drifting as the coil builds or pays off).',
     'Measure the pitch at the start and end of the coil: it should follow the coil '
     'circumference; inspect the mandrel, sleeve and tail/lead steps.',
     ('inspect the mandrel / sleeve and coil lead-end step', 'adjust coiling tension')),
    ('yield_point_bending_marks', 'Yield-point (Lueders Type A / coil-break) bending marks',
     'Annealed Al-Mg with a yield plateau yields discontinuously when bent over a roll or '
     'coil inside the yield-point window, leaving Lueders lines or coil-break kinks.',
     'Tensile test of the incoming strip for a yield-point plateau; check where the marks '
     'first appear (incoming coil, deflector roll, leveller).',
     ('light skin pass or stretch (about 1 to 2 %) before bending', 'change deflector / coil '
      'diameters out of the yield-point window', 'raise strip tension at the bend')),
    ('herringbone_lubricant_film_breakdown', 'Herringbone (lubricant film breakdown)',
     'Periodic lubricant-film failure at heavy reduction repeats about once per arc of '
     'contact, giving chevron-shaped marks.',
     'Inspect the mark morphology (chevron); compare the pitch with the arc of contact; '
     'repeat the pass at lower reduction.',
     ('lower the pass reduction', 'raise the oil additive level',
      'change the oil viscosity (sources disagree on the direction for foil)',
      'adjust roll roughness')),
    ('skidding_loss_of_forward_slip', 'Skidding / loss of forward slip',
     'With a thick film, low friction or high speed the neutral point moves to the exit and '
     'the rolls skid on the strip, giving irregular skid marks and a matt surface.',
     'Measure forward slip from roll and strip speed sensors; look for irregular skid marks '
     'and matt patches.',
     ('raise friction (change of rolling oil)', 'lower speed',
      'lower the reduction, or raise the exit tension or lower the entry tension (on a foil '
      'mill tension and speed also move the exit gauge)')),
)
TRANSVERSE_HYPOTHESES = HYPOTHESES
HYPOTHESES = (tuple(h + ('transverse',) for h in TRANSVERSE_HYPOTHESES)
              + tuple(h + (bw.FAMILY,) for h in bw.LENGTHWISE_HYPOTHESES))
HYPOTHESIS_IDS = tuple(h[0] for h in HYPOTHESES)
HYPOTHESIS_FAMILIES = {h[0]: h[5] for h in HYPOTHESES}


# ============================================================================= validation
def _is_num(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def _num(where, value, *, positive=False, nonnegative=False, lo=None, hi=None):
    if not _is_num(value):
        raise ValueError(f'{where} must be a finite number in SI units (not bool/null)')
    value = float(value)
    if positive and value <= 0:
        raise ValueError(f'{where} must be > 0')
    if nonnegative and value < 0:
        raise ValueError(f'{where} must be >= 0')
    if lo is not None and value < lo:
        raise ValueError(f'{where} must be >= {lo}')
    if hi is not None and value > hi:
        raise ValueError(f'{where} must be <= {hi}')
    return value


def _opt_num(where, value, **kw):
    return None if value is None else _num(where, value, **kw)


def _opt_bool(where, value):
    if value is not None and not isinstance(value, bool):
        raise ValueError(f'{where} must be true, false or null')
    return value


def _text(where, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{where} must be a nonempty string')
    return value


def _keys(where, data, required, optional=()):
    if not isinstance(data, dict):
        raise ValueError(f'{where} must be a JSON object')
    missing = set(required) - set(data)
    unknown = set(data) - set(required) - set(optional)
    if missing or unknown:
        raise ValueError(f'{where}: missing keys {sorted(missing)}, unknown keys {sorted(unknown)}')


def _list(where, value):
    if not isinstance(value, list):
        raise ValueError(f'{where} must be a list')
    return value


PASS_KEYS = ('entry_thickness_m', 'exit_thickness_m', 'width_m', 'work_roll_radius_m',
             'mean_flow_stress_pa', 'friction_coefficient', 'entry_tension_pa',
             'exit_tension_pa', 'exit_speed_m_s')
MATERIAL_KEYS = ('alloy', 'temper', 'yield_stress_pa', 'youngs_modulus_pa', 'luders_strain',
                 'magnesium_wt_pct', 'grain_size_m')
# v2 optional (absent = null = not stated): whether the thinnest pass of the case is rolled
# doubled (two sheets in one bite). Only read by the foil-regime block.
MATERIAL_OPTIONAL = ('final_pass_doubled', 'product', 'alloy_temper_stated')
STAND_KEYS = ('work_roll_mass_kg', 'backup_roll_mass_kg', 'work_backup_contact_stiffness_n_m',
              'housing_stiffness_n_m', 'modal_damping_ratio', 'roll_youngs_modulus_pa',
              'roll_poisson_ratio')
SPAN_KEYS = ('strip_youngs_modulus_pa', 'entry_span_length_m', 'exit_span_length_m')
KIN_KEYS = ('backup_roll_diameter_m', 'gear_meshes', 'bearings', 'grinder_marks',
            'deflector_roll_diameters_m', 'entry_coil_diameter_m', 'exit_coil_diameter_m')
LUB_KEYS = ('viscosity_pa_s', 'pressure_viscosity_coefficient_per_pa', 'roll_roughness_rq_m',
            'strip_roughness_rq_m')
COOLANT_KEYS = ('barrel_length_m', 'nozzle_pitch_m', 'standoff_m', 'spray_angle_rad',
                'offset_angle_rad', 'blocked_nozzle_indices', 'roll_expansion_coefficient_per_k',
                'assumed_excess_temperature_k')
OPTION_KEYS = ('bite_damping_transit_fraction', 'max_radius_ratio', 'cells',
               'bite_response_override')
OPTION_OPTIONAL = ('bite_model', 'thermal_sensitivity', 'shear_cap_factor', 'buckling_model')
BUCKLING_MODELS = bw.BUCKLING_MODELS
OBS_KEYS = ('orientation', 'pitch_observations', 'faces', 'gauge_variation_detected',
            'gauge_variation_amplitude_m', 'first_seen', 'disappears_after_work_roll_change',
            'disappears_after_backup_roll_change', 'onset_above_exit_speed_m_s',
            'worse_at_thinner_gauge', 'band_positions_across_width_m', 'measured_vibration_hz')
SCHEDULE_KEYS = ('label', 'entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
                 'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s')
# SPEC26: optional on a route row, kept only when entered (the logged roll force and what
# comes with it; the marker that the flow stress came from the estimate action, A3 (b))
SCHEDULE_OPTIONAL = bp.LOGGED_FORCE_KEYS + (bp.ESTIMATE_MARKER,)
OVERRIDE_KEYS = tuple(k for k in BiteResponse.__dataclass_fields__ if k not in ('source', 'flags'))
TOP_REQUIRED = ('case_schema', 'name', 'synthetic', 'provenance', 'pass', 'material', 'stand',
                'spans', 'kinematics', 'lubrication', 'coolant', 'model_options', 'observation')
TOP_OPTIONAL = ('notes', 'schedule')
V2_SECTIONS = ('width_model', 'tribology', 'hardening', 'gauge_control', 'drive',
               'incoming_variation', 'measurement', 'foil_gauge_control', 'mill_limits',
               'recipe_checks', 'setup_check')
# SPEC30 package 9: a v2 section written to the validated case only when entered (R3), so the
# inputs of a case without it stay as they were
V2_OPTIONAL_SECTIONS = ('roll_set',)


def _speed_value(where, value):
    return _num(where, value, positive=True, hi=bs.MAX_EXIT_SPEED_M_S)


def validate_case(case):
    """Strictly validate a band case dict; returns a normalised deep copy (floats, lists).

    Raises ValueError naming the offending key. Physics-domain checks that need the models
    (bite domain, roll geometry) are repeated by the models themselves.
    """
    if not isinstance(case, dict) or case.get('case_schema') not in CASE_SCHEMAS:
        raise ValueError(f'case_schema must be one of {CASE_SCHEMAS}')
    v2 = case['case_schema'] == CASE_SCHEMA_V2
    if not v2:
        # a validated v1 case carries the v2 sections as null: accept exactly that
        extra = [k for k in V2_SECTIONS if k in case and case[k] is not None]
        if extra:
            raise ValueError(f'sections {extra} need case_schema {CASE_SCHEMA_V2!r}')
        case = {k: v for k, v in case.items() if k not in V2_SECTIONS}
        ob = case.get('observation')
        if isinstance(ob, dict):
            extra = [k for k in bw.OBS_V2_ALL if k in ob and ob[k] is not None]
            if extra:
                raise ValueError(f'observation fields {extra} need case_schema '
                                 f'{CASE_SCHEMA_V2!r}')
            case['observation'] = {k: v for k, v in ob.items() if k not in bw.OBS_V2_ALL}
    _keys('case', case, TOP_REQUIRED, TOP_OPTIONAL + (V2_SECTIONS + V2_OPTIONAL_SECTIONS
                                                      if v2 else ()))
    out = {'case_schema': case['case_schema'], 'name': _text('name', case['name'])}
    if not isinstance(case['synthetic'], bool):
        raise ValueError('synthetic must be true or false')
    out['synthetic'] = case['synthetic']
    out['provenance'] = _text('provenance', case['provenance'])
    notes = case.get('notes', [])
    if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
        raise ValueError('notes must be a list of strings')
    out['notes'] = list(notes)

    p = case['pass']
    _keys('pass', p, PASS_KEYS, bp.LOGGED_FORCE_KEYS + (bp.ESTIMATE_MARKER,))
    if p['friction_coefficient'] is None and p.get('measured_roll_force_n') is None:
        raise ValueError('pass needs friction_coefficient or measured_roll_force_n (the roll '
                         'force the mill logged for this pass, from which the friction is '
                         'backed out)')
    out['pass'] = {k: (None if k == 'friction_coefficient' and p[k] is None else
                       _num(f'pass.{k}', p[k], nonnegative=True)) for k in PASS_KEYS}
    _speed_value('pass.exit_speed_m_s', p['exit_speed_m_s'])
    for k in ('width_m', 'work_roll_radius_m', 'mean_flow_stress_pa', 'friction_coefficient',
              'exit_thickness_m'):
        if p[k] is not None or k != 'friction_coefficient':
            _num(f'pass.{k}', p[k], positive=True)
    out['pass'].update(_logged_force('pass', p))    # SPEC26: keys only when entered
    if bp.ESTIMATE_MARKER in p:                     # SPEC26 review: as on a route row
        if p[bp.ESTIMATE_MARKER] is not True:
            raise ValueError(f'pass.{bp.ESTIMATE_MARKER} must be true: it records that the '
                             'value in mean_flow_stress_pa came from the estimate action; leave '
                             'it out when the value is your own')
        out['pass'][bp.ESTIMATE_MARKER] = True
    if not out['pass']['exit_thickness_m'] < out['pass']['entry_thickness_m']:
        raise ValueError('pass.exit_thickness_m must be below pass.entry_thickness_m')

    m = case['material']
    _keys('material', m, MATERIAL_KEYS, MATERIAL_OPTIONAL)
    doubled = _opt_bool('material.final_pass_doubled', m.get('final_pass_doubled'))
    if doubled is not None and not v2:
        raise ValueError(f'material.final_pass_doubled needs case_schema {CASE_SCHEMA_V2!r}')
    out['material'] = {
        'alloy': _text('material.alloy', m['alloy']),
        'temper': _text('material.temper', m['temper']),
        'yield_stress_pa': _num('material.yield_stress_pa', m['yield_stress_pa'], positive=True),
        'youngs_modulus_pa': _num('material.youngs_modulus_pa', m['youngs_modulus_pa'],
                                  lo=1e9, hi=1e12),
        'luders_strain': _opt_num('material.luders_strain', m['luders_strain'],
                                  nonnegative=True, hi=0.1),
        'magnesium_wt_pct': _opt_num('material.magnesium_wt_pct', m['magnesium_wt_pct'],
                                     nonnegative=True, hi=15.0),
        'grain_size_m': _opt_num('material.grain_size_m', m['grain_size_m'], positive=True,
                                 hi=5e-3)}
    if v2 and 'final_pass_doubled' in m:
        # kept only when given, so results of cases without the key are unchanged
        out['material']['final_pass_doubled'] = doubled
    prod = m.get('product')
    if prod is not None:
        if not v2:
            raise ValueError(f'material.product needs case_schema {CASE_SCHEMA_V2!r}')
        if not isinstance(prod, str):
            raise ValueError('material.product must be a catalogue id string or null')
        try:
            band_products.product(prod)
        except ValueError as exc:
            raise ValueError(f'material.product: {exc}') from exc
    if v2 and 'product' in m:
        out['material']['product'] = prod
    if 'alloy_temper_stated' in m:
        st = m['alloy_temper_stated']
        if not v2:
            raise ValueError(f'material.alloy_temper_stated needs case_schema {CASE_SCHEMA_V2!r}')
        if st is not None and not isinstance(st, bool):
            raise ValueError('material.alloy_temper_stated must be true, false or null')
        out['material']['alloy_temper_stated'] = st

    s = case['stand']
    _keys('stand', s, STAND_KEYS)
    out['stand'] = {k: _num(f'stand.{k}', s[k], nonnegative=True) for k in STAND_KEYS}
    sp = case['spans']
    _keys('spans', sp, SPAN_KEYS)
    out['spans'] = {k: _num(f'spans.{k}', sp[k], positive=True) for k in SPAN_KEYS}

    k = case['kinematics']
    _keys('kinematics', k, KIN_KEYS)
    out['kinematics'] = {
        'backup_roll_diameter_m': _num('kinematics.backup_roll_diameter_m',
                                       k['backup_roll_diameter_m'], positive=True),
        'gear_meshes': [dict(g) if isinstance(g, dict) else g
                        for g in _list('kinematics.gear_meshes', k['gear_meshes'])],
        'bearings': [dict(b) if isinstance(b, dict) else b
                     for b in _list('kinematics.bearings', k['bearings'])],
        'grinder_marks': [dict(g) if isinstance(g, dict) else g
                          for g in _list('kinematics.grinder_marks', k['grinder_marks'])],
        'deflector_roll_diameters_m': [
            _num(f'kinematics.deflector_roll_diameters_m[{i}]', d, positive=True)
            for i, d in enumerate(_list('kinematics.deflector_roll_diameters_m',
                                        k['deflector_roll_diameters_m']))],
        'entry_coil_diameter_m': _opt_num('kinematics.entry_coil_diameter_m',
                                          k['entry_coil_diameter_m'], positive=True),
        'exit_coil_diameter_m': _opt_num('kinematics.exit_coil_diameter_m',
                                         k['exit_coil_diameter_m'], positive=True)}
    _mill(out, structural_modes=()).validate()   # nested gear/bearing/grinder dict checks

    lub = case['lubrication']
    if lub is None:
        out['lubrication'] = None
    else:
        _keys('lubrication', lub, LUB_KEYS)
        out['lubrication'] = {k2: _num(f'lubrication.{k2}', lub[k2], positive=True)
                              for k2 in LUB_KEYS}

    c = case['coolant']
    if c is None:
        out['coolant'] = None
    else:
        _keys('coolant', c, COOLANT_KEYS)
        blocked = _list('coolant.blocked_nozzle_indices', c['blocked_nozzle_indices'])
        for i, b in enumerate(blocked):
            if isinstance(b, bool) or not isinstance(b, int) or b < 0:
                raise ValueError(f'coolant.blocked_nozzle_indices[{i}] must be an int >= 0')
        out['coolant'] = {k2: _num(f'coolant.{k2}', c[k2])
                          for k2 in COOLANT_KEYS if k2 != 'blocked_nozzle_indices'}
        out['coolant']['blocked_nozzle_indices'] = sorted(set(blocked))

    o = case['model_options']
    _keys('model_options', o, OPTION_KEYS, OPTION_OPTIONAL)
    cells = o['cells']
    if isinstance(cells, bool) or not isinstance(cells, int) or not 64 <= cells <= 4096:
        raise ValueError('model_options.cells must be an integer in [64, 4096]')
    override = o['bite_response_override']
    if override is not None:
        _keys('model_options.bite_response_override', override, OVERRIDE_KEYS)
        override = {k2: _num(f'model_options.bite_response_override.{k2}', override[k2])
                    for k2 in OVERRIDE_KEYS}
    out['model_options'] = {
        'bite_damping_transit_fraction': _num('model_options.bite_damping_transit_fraction',
                                              o['bite_damping_transit_fraction'], lo=0, hi=5),
        'max_radius_ratio': _num('model_options.max_radius_ratio', o['max_radius_ratio'],
                                 lo=1.0, hi=3.0),
        'cells': cells, 'bite_response_override': override,
        'bite_model': o.get('bite_model', 'hitchcock')}
    if out['model_options']['bite_model'] not in BITE_MODELS:
        raise ValueError(f'model_options.bite_model must be one of {BITE_MODELS}')
    if 'thermal_sensitivity' in o:      # kept only when given (results without it unchanged)
        if o['thermal_sensitivity'] not in band_thermal.MODES:
            raise ValueError('model_options.thermal_sensitivity must be one of '
                             f'{band_thermal.MODES}')
        out['model_options']['thermal_sensitivity'] = o['thermal_sensitivity']
    if 'buckling_model' in o:           # kept only when given (results without it unchanged)
        if o['buckling_model'] not in BUCKLING_MODELS:
            raise ValueError(f'model_options.buckling_model must be one of {BUCKLING_MODELS}')
        out['model_options']['buckling_model'] = o['buckling_model']
    if 'shear_cap_factor' in o:         # kept only when given (results without it unchanged)
        cap = o['shear_cap_factor']
        if isinstance(cap, bool) or not isinstance(cap, (int, float)) or \
                not math.isfinite(cap) or not 0 < cap <= 1:
            raise ValueError('model_options.shear_cap_factor must be in (0, 1]')
        out['model_options']['shear_cap_factor'] = float(cap)

    ob = case['observation']
    # issue 95: the history answers are optional v2 fields, kept only when given
    _keys('observation', ob, OBS_KEYS + (bw.OBS_V2_KEYS if v2 else ()),
          bw.OBS_V2_OPTIONAL + band_history.OBS_KEYS + band_faults.OBS_KEYS if v2 else ())
    if ob['orientation'] is not None and ob['orientation'] not in ORIENTATIONS:
        raise ValueError(f'observation.orientation must be one of {ORIENTATIONS} or null')
    if ob['faces'] is not None and ob['faces'] not in ('both', 'one'):
        raise ValueError("observation.faces must be 'both', 'one' or null")
    if ob['first_seen'] is not None and ob['first_seen'] not in FIRST_SEEN:
        raise ValueError(f'observation.first_seen must be one of {FIRST_SEEN} or null')
    pitches = []
    for i, item in enumerate(_list('observation.pitch_observations', ob['pitch_observations'])):
        _keys(f'observation.pitch_observations[{i}]', item, ('exit_speed_m_s', 'pitch_m'))
        pitches.append({
            'exit_speed_m_s': _speed_value(f'observation.pitch_observations[{i}].exit_speed_m_s',
                                           item['exit_speed_m_s']),
            'pitch_m': _num(f'observation.pitch_observations[{i}].pitch_m', item['pitch_m'],
                            positive=True, hi=100.0)})
    out['observation'] = {
        'orientation': ob['orientation'], 'pitch_observations': pitches, 'faces': ob['faces'],
        'gauge_variation_detected': _opt_bool('observation.gauge_variation_detected',
                                              ob['gauge_variation_detected']),
        'gauge_variation_amplitude_m': _opt_num('observation.gauge_variation_amplitude_m',
                                                ob['gauge_variation_amplitude_m'],
                                                nonnegative=True),
        'first_seen': ob['first_seen'],
        'disappears_after_work_roll_change': _opt_bool(
            'observation.disappears_after_work_roll_change',
            ob['disappears_after_work_roll_change']),
        'disappears_after_backup_roll_change': _opt_bool(
            'observation.disappears_after_backup_roll_change',
            ob['disappears_after_backup_roll_change']),
        'onset_above_exit_speed_m_s': _opt_num('observation.onset_above_exit_speed_m_s',
                                               ob['onset_above_exit_speed_m_s'], positive=True),
        'worse_at_thinner_gauge': _opt_bool('observation.worse_at_thinner_gauge',
                                            ob['worse_at_thinner_gauge']),
        'band_positions_across_width_m': [
            _num(f'observation.band_positions_across_width_m[{i}]', x, nonnegative=True)
            for i, x in enumerate(_list('observation.band_positions_across_width_m',
                                        ob['band_positions_across_width_m']))],
        'measured_vibration_hz': _opt_num('observation.measured_vibration_hz',
                                          ob['measured_vibration_hz'], positive=True)}
    if v2:
        out['observation'].update(bw.validate_observation_v2(ob))
        # issue 95: what changed before it started, recorded only (no score reads it)
        out['observation'].update(band_history.validate_observation(ob))
        # issue 95 (rank 2): the kind of fault and its answers, only when given (absent or
        # 'bands': the band path, the case of before)
        out['observation'].update(band_faults.validate_observation(ob))
    else:
        out['observation'].update({k: None for k in bw.OBS_V2_ALL})

    sched = case.get('schedule', [])
    labels = set()
    out['schedule'] = []
    for i, row in enumerate(_list('schedule', sched)):
        _keys(f'schedule[{i}]', row, SCHEDULE_KEYS, SCHEDULE_OPTIONAL)
        label = _text(f'schedule[{i}].label', row['label'])
        if label in labels:
            raise ValueError(f'schedule label {label!r} is duplicated')
        labels.add(label)
        entry = {'label': label}
        for k2 in SCHEDULE_KEYS[1:]:
            if k2 in ('friction_coefficient', 'mean_flow_stress_pa') and row[k2] is None:
                entry[k2] = None          # SPEC26: allowed with a logged force / a law in use
                continue
            entry[k2] = _num(f'schedule[{i}].{k2}', row[k2], nonnegative=True)
        if entry['friction_coefficient'] is None and row.get('measured_roll_force_n') is None:
            raise ValueError(f'schedule[{i}] needs friction_coefficient or '
                             'measured_roll_force_n (the roll force the mill logged for this '
                             'pass, from which the friction is backed out)')
        _speed_value(f'schedule[{i}].exit_speed_m_s', row['exit_speed_m_s'])
        entry.update(_logged_force(f'schedule[{i}]', row))    # SPEC26: keys only when entered
        if bp.ESTIMATE_MARKER in row:                         # SPEC26 A3 (b): only when entered
            if row[bp.ESTIMATE_MARKER] is not True:
                raise ValueError(f'schedule[{i}].{bp.ESTIMATE_MARKER} must be true: it records '
                                 'that the value in mean_flow_stress_pa came from the estimate '
                                 'action; leave it out when the value is your own')
            if entry['mean_flow_stress_pa'] is None:
                raise ValueError(f'schedule[{i}].{bp.ESTIMATE_MARKER} needs the estimated '
                                 f'value in schedule[{i}].mean_flow_stress_pa')
            _num(f'schedule[{i}].mean_flow_stress_pa', row['mean_flow_stress_pa'], positive=True)
            entry[bp.ESTIMATE_MARKER] = True
        out['schedule'].append(entry)
    out.update(_validate_v2_sections(case if v2 else {}, out))
    if v2 and case.get('roll_set') is not None:        # SPEC30 package 9 (R3)
        out['roll_set'] = _roll_set(case['roll_set'], out)
    _check_route_flow_stress(out)
    if (out['pass'].get('measured_roll_force_n') is not None
            and out['model_options']['bite_response_override'] is not None):
        raise ValueError('pass.measured_roll_force_n cannot be used with '
                         'model_options.bite_response_override: the supplied roll-gap response '
                         'already fixes the force of the pass under study')
    return out


def _logged_force(where, src):
    """SPEC26 1.1: the logged roll force of a pass and what comes with it, validated; only the
    keys the case enters are returned (kept only when entered, R5)."""
    out = {}
    force = src.get('measured_roll_force_n')
    if 'measured_roll_force_n' in src:
        out['measured_roll_force_n'] = (None if force is None else _num(
            f'{where}.measured_roll_force_n', force, positive=True))
    for key in ('measured_forward_slip_fraction', 'measured_torque_per_work_roll_n_m'):
        if key not in src:
            continue
        v = src[key]
        if v is not None and force is None:
            raise ValueError(f'{where}.{key} needs {where}.measured_roll_force_n: it is read '
                             'with the logged roll force of the same pass')
        if v is None:
            out[key] = None
        elif key == 'measured_forward_slip_fraction':
            out[key] = _num(f'{where}.{key}', v, lo=-0.2, hi=1.0)
            if not -0.2 < out[key] < 1.0:
                raise ValueError(f'{where}.{key} must be in (-0.2, 1): the forward slip as a '
                                 'fraction of the roll speed')
        else:
            out[key] = _num(f'{where}.{key}', v, positive=True)
    prov = src.get('measured_provenance')
    if force is not None:
        out['measured_provenance'] = _text(f'{where}.measured_provenance (required with '
                                           'measured_roll_force_n: where the force was read)',
                                           prov)
    elif 'measured_provenance' in src:
        if prov is not None:
            raise ValueError(f'{where}.measured_provenance needs {where}.measured_roll_force_n')
        out['measured_provenance'] = None
    return out


def _check_route_flow_stress(out):
    """SPEC26 1.1 and A3 (b): a route row without a flow stress is allowed only when the
    case's own hardening law fills every pass (use_computed_flow_stress true and its reference
    gauge at or above the row's entry gauge); otherwise the message names the three ways out."""
    h = out.get('hardening')
    for i, row in enumerate(out['schedule']):
        if row['mean_flow_stress_pa'] is not None:
            continue
        if h is None or not h['use_computed_flow_stress']:
            raise ValueError(
                f'schedule[{i}] needs mean_flow_stress_pa, or a hardening law with '
                'use_computed_flow_stress true. Three ways: enter the flow stress of this pass; '
                f'or take the estimated figure (the value with schedule[{i}].'
                f'{bp.ESTIMATE_MARKER} true); or enter a work-hardening law (hardening) and use '
                'it for every pass')
        if row['entry_thickness_m'] > h['reference_thickness_m'] * (1 + 1e-9):
            raise ValueError(f'schedule[{i}] needs mean_flow_stress_pa: the hardening law fills '
                             'it only from hardening.reference_thickness_m down, and that is '
                             f'below schedule[{i}].entry_thickness_m')


def _validate_v2_sections(case, out):
    """v2 optional sections (null/absent = not supplied), strict keys inside each."""
    sec = {k: case.get(k) for k in V2_SECTIONS}
    res = {}
    res['tribology'] = (None if sec['tribology'] is None
                        else bp.validate_tribology(sec['tribology']))
    res['hardening'] = (None if sec['hardening'] is None
                        else bp.validate_hardening(sec['hardening'], out['material']))
    res['gauge_control'] = (None if sec['gauge_control'] is None
                            else bp.validate_gauge_control(sec['gauge_control']))
    res['drive'] = None if sec['drive'] is None else bp.validate_drive(sec['drive'])
    res['incoming_variation'] = (None if sec['incoming_variation'] is None
                                 else bp.validate_incoming_variation(sec['incoming_variation']))
    res['width_model'] = (None if sec['width_model'] is None
                          else bw.validate_width_model(sec['width_model'], out['pass']))
    res['measurement'] = (None if sec['measurement'] is None
                          else band_sensors.validate_measurement(sec['measurement']))
    tg = (res['measurement'] or {}).get('thickness_gauge')
    if (tg is not None and tg['position_m'] is not None and res['width_model'] is not None
            and tg['position_m'] > res['width_model']['roll']['barrel_length_m']):
        raise ValueError('measurement.thickness_gauge.position_m must be on the barrel '
                         '(in [0, 10] m and not beyond the barrel length) or null')
    res['foil_gauge_control'] = foil_gauge.validate(sec['foil_gauge_control'], tg)
    res['mill_limits'] = (None if sec['mill_limits'] is None      # SPEC23 package 1
                          else mill_limits.validate(sec['mill_limits']))
    if res['mill_limits'] is not None:            # SPEC25 package 5: one source per value
        from . import reel_budget
        reel_budget.check_sources(res['foil_gauge_control'], res['mill_limits'])
    res['recipe_checks'] = (None if sec['recipe_checks'] is None    # SPEC23 package 10
                            else recipe_rules.validate(sec['recipe_checks']))
    res['setup_check'] = (None if sec['setup_check'] is None        # SPEC24 package 4
                          else setup_check.validate(sec['setup_check'], out))
    if res['setup_check'] is not None:              # SPEC30 package 3: packing of the coil
        from . import coil_course
        coil_course.check_packing(res['setup_check'], res['width_model'],
                                  out['pass']['width_m'])
    for i, rec in enumerate((res['measurement'] or {}).get('pass_records') or []):
        h0 = rec['entry_thickness_m'] or out['pass']['entry_thickness_m']
        h1 = rec['exit_thickness_m'] or out['pass']['exit_thickness_m']
        if not h1 < h0:
            raise ValueError(f'measurement.pass_records[{i}].exit_thickness_m must be below its '
                             'entry_thickness_m (null = the case pass value)')
    w = res['width_model']
    if w is not None and (w.get('flatness_control') is not None
                          or w.get('zone_step_test') is not None):   # SPEC19 packages 4, 5
        sm = (res['measurement'] or {}).get('shapemeter')
        if sm is None:
            raise ValueError('width_model.' + ('flatness_control' if w.get('flatness_control')
                                               is not None else 'zone_step_test')
                             + ' needs measurement.shapemeter')
        bw.check_flatness_control_zones(w, sm)
    if w is not None and (w.get('flatness_control') or {}).get('bending_from_roll_stack'):
        _check_bending_from_roll_stack(w, res['mill_limits'])     # SPEC23 package 4
    if w is not None and w['roll_heat_fraction_per_roll'] is None and res['tribology'] is None:
        raise ValueError('width_model.roll_heat_fraction_per_roll is required when tribology '
                         'is null (otherwise it is (1 - tribology.strip_heat_fraction)/2)')
    if (res['hardening'] is not None and res['hardening']['use_computed_flow_stress']
            and out['pass']['entry_thickness_m'] > res['hardening']['reference_thickness_m']
            * (1 + 1e-9)):
        raise ValueError('hardening.reference_thickness_m must be >= pass.entry_thickness_m')
    return res


# SPEC30 package 9: the rolls in the mill today (the grinding card)
ROLL_SET_REQUIRED = ('backup_roll_diameters_m', 'provenance')
ROLL_SET_OPTIONAL = ('work_roll_diameters_m', 'ground_on')
ROLL_SET_ONE_SOURCE_REL = 1e-9
WORK_PAIR_MATCHED_M = 50e-6     # a matched pair is ground to 0.05 mm or better [RG5 EX]
ROLL_NAMES = ('top', 'bottom')
WORK_PAIR_MARK = 'WORK_ROLL_PAIR_NOT_MATCHED'
BACKUP_PAIR_MARK = 'BACKUP_ROLLS_DIFFER_MORE_THAN_MARK_TOLERANCE'
ROLL_SET_STATEMENT = ('The rolls as entered from the grinding card: recorded and marked; the roll '
                      'gap and the roll stack take the mean of each pair, the mark rules test '
                      'each roll of a pair that differs. Not compared with a mill.')


def _pair(where, v, lo, hi):
    if not isinstance(v, list) or len(v) != 2:
        raise ValueError(f'{where} must be [top, bottom] in m')
    out = []
    for i, x in enumerate(v):
        x = _num(f'{where}[{i}]', x, positive=True)
        if not lo < x <= hi:
            raise ValueError(f'{where}[{i}] must be above {lo:g} m and at most {hi:g} m')
        out.append(x)
    return out


def _same(a, b):
    return abs(a - b) <= ROLL_SET_ONE_SOURCE_REL * max(abs(a), abs(b))


def _roll_set(rs, out):
    """``roll_set`` (SPEC30 package 9): the work-roll pair (or null), the backup-roll pair,
    the date ground and the provenance; one source with the pass's work-roll radius, the
    kinematics' backup-roll diameter and the roll stack's backup-roll diameter (R5)."""
    _keys('roll_set', rs, ROLL_SET_REQUIRED, ROLL_SET_OPTIONAL)
    res = {}
    w = rs.get('work_roll_diameters_m')
    res['work_roll_diameters_m'] = (None if w is None else
                                    _pair('roll_set.work_roll_diameters_m', w, 0.02, 2.0))
    b = _pair('roll_set.backup_roll_diameters_m', rs['backup_roll_diameters_m'], 0.02, 10.0)
    big_w = (max(res['work_roll_diameters_m']) if res['work_roll_diameters_m'] is not None
             else 2 * out['pass']['work_roll_radius_m'])
    if min(b) < big_w:
        raise ValueError('roll_set.backup_roll_diameters_m: each backup roll must be at least the '
                         f'larger work roll ({big_w:.6g} m)')
    res['backup_roll_diameters_m'] = b
    if rs.get('ground_on') is not None:
        g = rs['ground_on']
        try:
            datetime.date.fromisoformat(g)
        except (TypeError, ValueError):
            raise ValueError('roll_set.ground_on must be an ISO date (for example 2026-12-01) '
                             'or null') from None
        res['ground_on'] = g
    res['provenance'] = _text('roll_set.provenance', rs['provenance'])
    # one source (R5): the means must be what the other keys carry
    checks = [('kinematics.backup_roll_diameter_m', out['kinematics']['backup_roll_diameter_m'],
               (b[0] + b[1]) / 2, 'the mean of the backup rolls')]
    if res['work_roll_diameters_m'] is not None:
        wd = res['work_roll_diameters_m']
        checks.append(('pass.work_roll_radius_m', out['pass']['work_roll_radius_m'],
                       (wd[0] + wd[1]) / 4, 'half the mean of the work rolls'))
    stack = ((out.get('width_model') or {}).get('roll_stack') or {})
    if stack.get('backup_roll_diameter_m') is not None:
        checks.append(('width_model.roll_stack.backup_roll_diameter_m',
                       stack['backup_roll_diameter_m'], (b[0] + b[1]) / 2,
                       'the mean of the backup rolls'))
    for key, have, want, what in checks:
        if not _same(have, want):
            raise ValueError(f'enter the roll diameters in one place: roll_set gives '
                             f'{want:.6g} m for {key} ({what}); {key} is {have:.6g} m')
    return res


def _equal_compliance(a, b):
    """The diameter of equal bending compliance of two rolls, (2 / (a^-4 + b^-4))^(1/4) [derived
    in SPEC30]; formed with products and square roots only (the same on every machine)."""
    ia, ib = 1.0 / (a * a * a * a), 1.0 / (b * b * b * b)
    return math.sqrt(math.sqrt(2.0 / (ia + ib)))


def roll_pairs(case):
    """{'work': [(name, D), (name, D)] or None, 'backup': ...}: the pairs of a roll set whose
    two rolls differ (an equal pair, or no roll set: None, today's path)."""
    rs = case.get('roll_set')
    out = {'work': None, 'backup': None}
    if rs is None:
        return out
    for k, key in (('work', 'work_roll_diameters_m'), ('backup', 'backup_roll_diameters_m')):
        v = rs.get(key)
        if v is not None and v[0] != v[1]:
            out[k] = list(zip(ROLL_NAMES, v))
    return out


def roll_set_block(case):
    """``roll_set`` of the result (SPEC30 package 9, only with a roll set): the rolls as
    entered, the means the roll gap and the roll stack use, the equal-compliance diameter of the
    backup rolls beside, the marks and the sentences."""
    rs = case['roll_set']
    w, b = rs.get('work_roll_diameters_m'), rs['backup_roll_diameters_m']
    mb = (b[0] + b[1]) / 2
    out = {'status': 'ENTERED', 'statement': ROLL_SET_STATEMENT,
           'work_roll_diameters_m': w, 'backup_roll_diameters_m': list(b),
           'ground_on': rs.get('ground_on'), 'provenance': rs['provenance'],
           'mean_backup_roll_diameter_m': mb,
           'mean_work_roll_diameter_m': None if w is None else (w[0] + w[1]) / 2,
           'work_roll_diameters_from': ('entered' if w is not None else
                                        'not entered: the pass\'s work-roll radius for both'),
           'marks': [], 'sentences': []}
    if w is not None and abs(w[0] - w[1]) > WORK_PAIR_MATCHED_M * (1 + ROLL_SET_ONE_SOURCE_REL):
        d = abs(w[0] - w[1])
        frac = d / out['mean_work_roll_diameter_m']
        out['marks'].append({'mark': WORK_PAIR_MARK, 'difference_m': d,
                             'limit_m': WORK_PAIR_MATCHED_M, 'source': 'RG5 EX',
                             'speed_difference_fraction': frac})
        out['sentences'].append(
            f'The work rolls differ by {d * 1e6:.3g} µm against 50 µm for a matched pair '
            f'[RG5 EX]: not matched. The roll gap takes their mean. Top and bottom differ by '
            f'{frac * 100:.3g} % in speed.')
    if b[0] != b[1]:
        apart = abs(b[0] / b[1] - 1)
        eq = _equal_compliance(b[0], b[1])
        out['equal_compliance_backup_roll_diameter_m'] = eq
        if apart > ROLL_MARK_TOLERANCE:
            out['marks'].append({'mark': BACKUP_PAIR_MARK, 'apart_fraction': apart,
                                 'tolerance_fraction': ROLL_MARK_TOLERANCE,
                                 'source': 'the mark rule\'s tolerance'})
        out['sentences'].append(
            f'Top and bottom backup rolls {b[0] * 1e3:.4g} and {b[1] * 1e3:.4g} mm: the mark '
            f'rules test each roll. The symmetric stack takes their mean, {mb * 1e3:.4g} mm (the '
            f'equal-compliance diameter differs by {(eq / mb - 1) * 100:+.3f} %).')
    out['sentences'].append(ROLL_SET_STATEMENT)
    return out


def _check_bending_from_roll_stack(w, ml):
    """SPEC23 package 4: the bending actuator of the spray loop needs the roll stack and the
    bending range, and the bending in use must lie inside that range (the actuator acts about
    it; a start outside the range would be clipped at the first step, L10)."""
    p = 'width_model.flatness_control.bending_from_roll_stack'
    if w.get('roll_stack') is None:
        raise ValueError(f'{p} needs width_model.roll_stack: the bending influence comes from '
                         'the roll stack')
    rng = (ml or {}).get('bending_force_range_n_per_chock')
    if rng is None:
        raise ValueError(f'{p} needs mill_limits.bending_force_range_n_per_chock: the '
                         'controller must know the bending range')
    j = w['roll_stack']['bending_n_per_chock']
    if not rng[0] <= j <= rng[1]:
        raise ValueError(f'{p}: the bending in use (width_model.roll_stack.bending_n_per_chock, '
                         f'{j / 1e3:.4g} kN per chock) lies outside '
                         f'mill_limits.bending_force_range_n_per_chock ({rng[0] / 1e3:.4g} to '
                         f'{rng[1] / 1e3:.4g} kN per chock)')


def load_case(path):
    """Read and validate a case JSON file (NaN/Infinity literals are rejected)."""
    def reject(token):
        raise ValueError(f'non-finite JSON literal {token} is not allowed')
    with open(path, 'r', encoding='utf-8') as stream:
        raw = json.load(stream, parse_constant=reject)
    return validate_case(raw)


# ============================================================================= helpers
def outside_rolls(case):
    """Issue 95: the rolls outside the roll gap the frequency catalogue matches a mark pitch
    against, from inputs the case already has: the ironing roll when its diameter is given
    (``width_model.coil_winding.ironing_roll.diameter_m``) and the entry-side rolls of "Rolls the
    strip turns" (``setup_check.along_coil.idle_rolls``; the exit-side ones are the deflector
    rolls of ``kinematics``). No pinch roll: no input carries its diameter."""
    out = []
    w = case.get('width_model') if isinstance(case.get('width_model'), dict) else {}
    ir = ((w.get('coil_winding') or {}).get('ironing_roll')
          if isinstance(w.get('coil_winding'), dict) else None)
    if isinstance(ir, dict) and ir.get('diameter_m') is not None:
        out.append({'place': 'ironing', 'name': 'ironing roll', 'diameter_m': ir['diameter_m']})
    sc = case.get('setup_check') if isinstance(case.get('setup_check'), dict) else {}
    ac = sc.get('along_coil') if isinstance(sc.get('along_coil'), dict) else {}
    idle = ac.get('idle_rolls') if isinstance(ac.get('idle_rolls'), dict) else {}
    for i, r in enumerate(idle.get('rolls') or []):
        if isinstance(r, dict) and r.get('side') == 'entry' and r.get('diameter_m'):
            out.append({'place': 'entry', 'name': str(r.get('name') or f'roll {i + 1}'),
                        'diameter_m': r['diameter_m']})
    return tuple(out)


def _mill(case, structural_modes=(), with_outside_rolls=False):
    k = case['kinematics']
    return bs.MillKinematics(
        work_roll_diameter_m=2 * case['pass']['work_roll_radius_m'],
        backup_roll_diameter_m=k['backup_roll_diameter_m'],
        gear_meshes=tuple(k['gear_meshes']), bearings=tuple(k['bearings']),
        grinder_marks=tuple(k['grinder_marks']),
        deflector_roll_diameters_m=tuple(k['deflector_roll_diameters_m']),
        entry_coil_diameter_m=k['entry_coil_diameter_m'],
        exit_coil_diameter_m=k['exit_coil_diameter_m'],
        structural_modes_hz=tuple(structural_modes),
        outside_rolls=outside_rolls(case) if with_outside_rolls else (),
        # SPEC30 package 9: both backup rolls when a roll set enters two that differ
        **({'backup_roll_diameters_m': tuple(d for _, d in roll_pairs(case)['backup'])}
           if roll_pairs(case)['backup'] else {}))


def _stand(case, damping_scale=1.0):
    s = case['stand']
    return StandModel.from_modal_damping(
        s['work_roll_mass_kg'], s['backup_roll_mass_kg'], s['work_backup_contact_stiffness_n_m'],
        s['housing_stiffness_n_m'], s['modal_damping_ratio'] * damping_scale)


def stand_mill_modulus_n_m(case):
    """The stand's mill modulus [N/m] of a validated case: ``_stand(case).mill_modulus_n_m``
    (the public name of what ``coil_states`` and ``setup_check`` read through ``_stand``)."""
    return _stand(case).mill_modulus_n_m


def _spans(case, entry_scale=1.0):
    sp = case['spans']
    return StripSpans(sp['strip_youngs_modulus_pa'], sp['entry_span_length_m'] * entry_scale,
                      sp['exit_span_length_m'])


def _bite_pass(case, row=None):
    p = case['pass']
    src = p if row is None else row
    return BitePass(src['entry_thickness_m'], src['exit_thickness_m'], p['width_m'],
                    p['work_roll_radius_m'], src['mean_flow_stress_pa'],
                    src['friction_coefficient'], src['entry_tension_pa'], src['exit_tension_pa'])


# chatter.BitePass.validate requires exit >= 8 um (SPEC12 stage A; it was 20 um): the slab /
# Hitchcock derivation keeps its own 20 um floor, the experimental mattress model reaches 8 um
# (the lower gauge of GB/T 33143-2022) with the flag EXIT_GAUGE_BELOW_20_UM_EXTENDED_MATTRESS_
# DOMAIN below 20 um. A pass below 8 um has no roll-bite result at all.
SLIP_KINEMATICS_LIMIT = 0.5   # band_signatures accepts |forward slip| < 0.5
SLIP_KINEMATICS_FLAG = 'FORWARD_SLIP_OUTSIDE_KINEMATICS_DOMAIN_ZERO_USED_IN_KINEMATICS'
SLIP_KINEMATICS_LIMITATION = (
    'The bite\'s forward slip is 0.5 or more (experimental mattress model): zero slip is used '
    'in the roll-borne pitch kinematics only (source catalogue, roll-mark and order-locked '
    'pitches); the forward-slip screen is not assessable and every other result uses the '
    'bite\'s actual slip. ' + LARGE_SLIP_EXPLANATION)
BITE_FLOOR_M = chatter_BITE_MIN_EXIT_THICKNESS_M
BITE_FLOOR_FLAG = 'EXIT_GAUGE_BELOW_BITE_MODEL_FLOOR'
BITE_FLOOR_REASON = ('not derivable (exit gauge {:.3g} um below the 8 um floor of the roll-bite '
                     'models: chatter.BitePass.validate requires 8e-06 m <= exit thickness; the '
                     'slab / Hitchcock model stops at 20 um)')
EXTENDED_BITE_FLAGS = (REDUCTION_EXTENDED_FLAG, EXTENDED_GAUGE_FLAG)
PRODUCT_CLUE_GAUGE_M = 2e-5          # collector-foil final gauges (product clue only)
_span_wave_limit_hz = bp.span_wave_limit_hz   # (bp is shadowed inside _schedule_rows)
_chatter_reliability = bp.chatter_reliability


class _BiteCache:
    """Caches bite derivations per (BitePass, options) within one diagnose call.

    ``model_options.bite_model``: 'hitchcock' (slab + circular flattening), 'mattress' (the
    EXPERIMENTAL elastic-foundation model, ``foil_bite``), 'auto' (Hitchcock, and the
    mattress model when Hitchcock rejects the pass), 'half_space' (the reduced half-space foil
    model, ``halfspace_bite``, for every pass) or 'auto_half_space' (Hitchcock, and the
    half-space model when Hitchcock rejects). Mattress bites carry
    ``BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL``, half-space bites
    ``BITE_FROM_REDUCED_HALF_SPACE_MODEL``. Half-space derivations keep their state
    (``states``) and warm-start from the nearest stored solution (distance below 0.25).
    """

    def __init__(self, case):
        self.case = case
        self.store = {}
        self.derivations = 0
        self.fallbacks = {}
        self.thin_fallbacks = set()     # SPEC29 package 11: keys solved by the thin fallback
        self.states = {}
        self.nominal_solutions = []

    def _mattress(self, bite_pass):
        s, o = self.case['stand'], self.case['model_options']
        bite = derive_bite_response_mattress(
            bite_pass, roll_youngs_modulus_pa=s['roll_youngs_modulus_pa'],
            roll_poisson_ratio=s['roll_poisson_ratio'], cells=max(o['cells'], MATTRESS_MIN_CELLS))
        return bp.replace_bite_flags(bite, (bp.MATTRESS_FLAG,))

    def _nearest_state(self, bite_pass):
        best, best_d = None, HALF_SPACE_WARM_START_DISTANCE
        for key, st in self.states.items():
            q = key[0]
            y = bite_pass.mean_flow_stress_pa
            d = (abs(math.log(bite_pass.entry_thickness_m / q.entry_thickness_m))
                 + abs(math.log(bite_pass.exit_thickness_m / q.exit_thickness_m))
                 + abs(math.log(y / q.mean_flow_stress_pa))
                 + abs(math.log(bite_pass.friction_coefficient / q.friction_coefficient))
                 + (abs(bite_pass.entry_tension_pa - q.entry_tension_pa)
                    + abs(bite_pass.exit_tension_pa - q.exit_tension_pa)) / y)
            if d < best_d:
                best, best_d = st, d
        return best

    def _half_space(self, bite_pass, key):
        s, o, m = self.case['stand'], self.case['model_options'], self.case['material']
        warm = self._nearest_state(bite_pass)
        bite, state = halfspace_bite.derive_bite_response_half_space(
            bite_pass, roll_youngs_modulus_pa=s['roll_youngs_modulus_pa'],
            roll_poisson_ratio=s['roll_poisson_ratio'],
            strip_plane_strain_modulus_pa=(m['youngs_modulus_pa']
                                           / (1 - bw.STRIP_POISSON_RATIO ** 2)),
            shear_cap_factor=o.get('shear_cap_factor', 1.0),
            warm_start=None if warm is None else warm['solution'], with_state=True)
        # the values at the digits the iteration reproduces on every machine
        bite, state = halfspace_bite.engine_values(bite, state)
        bite = bp.replace_bite_flags(bite, (bp.HALF_SPACE_FLAG,))
        state['response'] = bite
        self.states[key] = state
        return bite

    def state_for(self, bite):
        """The half-space state of a bite this cache derived, else None."""
        for st in self.states.values():
            if st['response'] is bite:
                return st
        return None

    def state(self, bite_pass, model=None):
        """ONE nominal solve of ``bite_pass`` (no sensitivities), cached by the key of ``get``:
        ``{'force_n', 'forward_slip_fraction', 'torque_per_work_roll_nm' (or None),
        'contact_length_m', 'contact_radius_ratio', 'flags'}`` (SPEC18 package 7: an inversion
        costs solves, not derivations). ValueError when the model rejects the pass."""
        s, o, m = self.case['stand'], self.case['model_options'], self.case['material']
        model = o['bite_model'] if model is None else model
        key = ('state', bite_pass, s['roll_youngs_modulus_pa'], s['roll_poisson_ratio'],
               o['cells'], o['max_radius_ratio'], model, o.get('shear_cap_factor', 1.0))
        if key not in self.store:
            try:
                if bite_pass.exit_thickness_m < BITE_FLOOR_M:
                    raise ValueError(BITE_FLOOR_REASON.format(bite_pass.exit_thickness_m * 1e6))
                bite_pass.validate()
                self.store[key] = self._state(bite_pass, model)
            except ValueError as exc:
                self.store[key] = exc
        value = self.store[key]
        if isinstance(value, Exception):
            raise ValueError(str(value))
        return value

    def _state(self, bp_, model):
        s, o, m = self.case['stand'], self.case['model_options'], self.case['material']
        e, nu = s['roll_youngs_modulus_pa'], s['roll_poisson_ratio']
        args = (bp_.entry_thickness_m, bp_.exit_thickness_m, bp_.width_m, bp_.work_roll_radius_m,
                bp_.mean_flow_stress_pa, bp_.friction_coefficient, bp_.entry_tension_pa,
                bp_.exit_tension_pa)
        if model == 'mattress':
            r = solve_mattress_bite(*args, roll_youngs_modulus_pa=e, roll_poisson_ratio=nu,
                                    cells=max(o['cells'], MATTRESS_MIN_CELLS))
            return {'force_n': r['separating_force_n'],
                    'forward_slip_fraction': r['forward_slip_fraction'],
                    'torque_per_work_roll_nm': r['torque_per_work_roll_nm'],
                    'contact_length_m': r['contact_length_m'], 'contact_radius_ratio': 1.0,
                    'flags': list(r['flags']), 'model': 'experimental_mattress'}
        if model == 'half_space':
            warm = self._nearest_nominal(bp_)
            r, sol = halfspace_bite.solve_half_space_bite(
                *args, roll_youngs_modulus_pa=e, roll_poisson_ratio=nu,
                strip_plane_strain_modulus_pa=(m['youngs_modulus_pa']
                                               / (1 - bw.STRIP_POISSON_RATIO ** 2)),
                shear_cap_factor=o.get('shear_cap_factor', 1.0), warm_start=warm,
                with_solution=True)
            self.nominal_solutions.append((bp_, sol))
            en = halfspace_bite.engine_nominal
            return {'force_n': en(r['separating_force_n']),
                    'forward_slip_fraction': en(r['forward_slip_fraction']),
                    'torque_per_work_roll_nm': en(r['torque_per_work_roll_nm']),
                    'contact_length_m': en(r['contact_length_m']), 'contact_radius_ratio': 1.0,
                    'flags': list(r['flags']), 'model': 'reduced_half_space'}
        if bp_.exit_thickness_m < HITCHCOCK_MIN_EXIT_THICKNESS_M:
            raise ValueError(f'slab/Hitchcock bite domain requires exit thickness >= '
                             f'{HITCHCOCK_MIN_EXIT_THICKNESS_M:g} m')
        compliance = 16 * (1 - nu ** 2) / (math.pi * e)
        try:
            r, ratio = chatter_converged_bite(bp_, bp_.exit_thickness_m, bp_.entry_thickness_m,
                                              bp_.entry_tension_pa, bp_.exit_tension_pa,
                                              o['cells'], compliance, o['max_radius_ratio'])
        except (ArithmeticError, TypeError) as exc:
            raise ValueError(f'slab evaluation failed: {exc}') from exc
        return {'force_n': r['separating_force_n'],
                'forward_slip_fraction': r['forward_slip_fraction'],
                'torque_per_work_roll_nm': r.get('torque_per_work_roll_nm'),
                'contact_length_m': r['contact_length_m'], 'contact_radius_ratio': ratio,
                'flags': list(r.get('flags') or []), 'model': 'hitchcock'}

    def _nearest_nominal(self, bite_pass):
        best, best_d = None, HALF_SPACE_WARM_START_DISTANCE
        cands = list(self.nominal_solutions) + [(k[0], st['solution'])
                                                for k, st in self.states.items()]
        for q, sol in cands:
            y = bite_pass.mean_flow_stress_pa
            d = (abs(math.log(bite_pass.entry_thickness_m / q.entry_thickness_m))
                 + abs(math.log(bite_pass.exit_thickness_m / q.exit_thickness_m))
                 + abs(math.log(y / q.mean_flow_stress_pa))
                 + abs(math.log(bite_pass.friction_coefficient / q.friction_coefficient))
                 + (abs(bite_pass.entry_tension_pa - q.entry_tension_pa)
                    + abs(bite_pass.exit_tension_pa - q.exit_tension_pa)) / y)
            if d < best_d:
                best, best_d = sol, d
        return best

    def get(self, bite_pass, model=None):
        """Bite of ``bite_pass`` with the case's bite model, or with ``model`` ('hitchcock' /
        'mattress' / 'half_space') to keep perturbed bites on the model of a reference bite."""
        s, o = self.case['stand'], self.case['model_options']
        model = o['bite_model'] if model is None else model
        key = (bite_pass, s['roll_youngs_modulus_pa'], s['roll_poisson_ratio'], o['cells'],
               o['max_radius_ratio'], model)
        if key not in self.store:
            try:
                if bite_pass.exit_thickness_m < BITE_FLOOR_M:
                    raise ValueError(BITE_FLOOR_REASON.format(
                        bite_pass.exit_thickness_m * 1e6))
                bite_pass.validate()
                self.derivations += 1
                if model == 'mattress':
                    self.store[key] = self._mattress(bite_pass)
                elif model == 'half_space':
                    self.store[key] = self._half_space(bite_pass, key)
                else:
                    try:
                        self.store[key] = derive_bite_response(
                            bite_pass, roll_youngs_modulus_pa=s['roll_youngs_modulus_pa'],
                            roll_poisson_ratio=s['roll_poisson_ratio'], cells=o['cells'],
                            max_radius_ratio=o['max_radius_ratio'])
                    except ValueError as exc:
                        if model not in ('auto', 'auto_half_space'):
                            raise
                        word = ('experimental mattress' if model == 'auto'
                                else 'reduced half-space')
                        try:
                            self.store[key] = (self._mattress(bite_pass) if model == 'auto'
                                               else self._half_space(bite_pass, key))
                            self.fallbacks[key] = str(exc)
                        except ValueError as exc2:
                            if not (model == 'auto' and thin_gauge.thin_fallback_applies(
                                    bite_pass.exit_thickness_m)):
                                raise ValueError(f'{exc}; {word} fallback also rejected: '
                                                 f'{exc2}') from exc2
                            # SPEC29 package 11: below a 12 um strip exit the second foil
                            # model, where the sheet and the mattress foil model refuse
                            both = (f'sheet model: {exc}; experimental mattress model: '
                                    f'{exc2}')
                            try:
                                self.store[key] = self._half_space(bite_pass, key)
                            except ValueError as exc3:
                                raise ValueError(
                                    f'{exc}; {word} fallback also rejected: {exc2}; reduced '
                                    f'half-space fallback (below a 12 um strip exit) also '
                                    f'rejected: {exc3}') from exc3
                            self.fallbacks[key] = thin_gauge.FALLBACK_REASON.format(
                                thin_gauge.THIN_FALLBACK_BELOW_M * 1e6, both)
                            self.thin_fallbacks.add(key)
            except ValueError as exc:
                self.store[key] = exc
        value = self.store[key]
        if isinstance(value, Exception):
            raise ValueError(str(value))
        return value


def perturbed_bite_model(case, bite):
    """Bite model for the perturbed bites of the levers, the speed-consistent critical speed
    and the sensitivities: the model of the operating bite (mattress when it is a mattress
    bite or ``bite_model`` is 'mattress'; half-space when it is a half-space bite or
    ``bite_model`` is 'half_space'; else Hitchcock; a supplied bite keeps the selected model,
    Hitchcock for 'auto' and 'auto_half_space'). No silent switch: a perturbed pass that model
    cannot solve is reported as not assessable with the reason."""
    option = case['model_options']['bite_model']
    if (bite is not None and bp.is_half_space(bite)) or option == 'half_space':
        return 'half_space'
    return ('mattress' if (bite is not None and bp.is_mattress(bite))
            or option == 'mattress' else 'hitchcock')


class _ModelCache:
    """A view of a ``_BiteCache`` that derives every bite with one fixed model."""

    def __init__(self, cache, model):
        self.cache, self.model = cache, model

    def get(self, bite_pass, model=None):
        return self.cache.get(bite_pass, model=model or self.model)

    def state_for(self, bite):
        return self.cache.state_for(bite)

    def state(self, bite_pass, model=None):
        return self.cache.state(bite_pass, model=model or self.model)


# The engine's model rule of ``model_options.bite_model`` for ONE nominal solve (the order in
# which the models are tried; the first that accepts the pass gives the state). The same rule as
# ``_BiteCache.get`` (the derived bite: 'auto' falls back to the mattress model, 'auto_half_space'
# to the half-space model); ``_BiteCache.state`` itself solves the sheet model only for 'auto'.
THIN_HALF_SPACE = 'half_space_below_12_um'     # SPEC29 package 11: the third entry of 'auto'
NOMINAL_MODEL_ORDER = {'auto': ('hitchcock', 'mattress', THIN_HALF_SPACE),
                       'auto_half_space': ('hitchcock', 'half_space'),
                       'hitchcock': ('hitchcock',), 'mattress': ('mattress',),
                       'half_space': ('half_space',)}
NOMINAL_MODEL_WORDS = {'hitchcock': 'the sheet model (slab with Hitchcock flattening)',
                       'mattress': 'the experimental foil model (elastic foundation)',
                       'half_space': 'the reduced half-space foil model',
                       THIN_HALF_SPACE: ('the reduced half-space foil model below a 12 µm strip '
                                         'exit (SPEC29 package 11; not validated)')}


class NominalPassStates:
    """ONE nominal roll-gap solve per pass (no sensitivities), cached, with the engine's model
    rule (SPEC27 package 1). ``case``: a validated case (``validate_case``); its ``pass`` gives
    the width and the work-roll radius, ``stand`` and ``model_options`` the solve.

    ``state(src, model=None)``: ``src`` has the keys ``band_process.bite_pass`` reads (entry and
    exit thickness, mean flow stress, friction, entry and exit tension); ``model`` None applies
    the rule of ``model_options.bite_model``: 'auto' = the sheet model where it accepts the
    pass, else the experimental foil model; 'auto_half_space' = the sheet model, else the
    reduced half-space model; a named model ('hitchcock', 'mattress', 'half_space') alone. The
    same keys may be passed as ``model``. Returns a copy of ``_BiteCache.state``'s dict for the
    model that accepted the pass (its ``model`` key names it); a pass every model of the rule
    refuses raises ``ValueError`` with each model's reason.

    ``solves``: nominal solves attempted (new cache entries, a refused attempt included);
    ``model_rule``: the rule of the case in plain words.

    This is not the derived bite the engine's rows read (``_BiteCache.get``, with
    sensitivities): for the sheet model the two converge separately, and a pass where they
    accept differently is possible (L-RECIPE-01); where they disagree the derived bite's model
    holds for every row of the set-up check."""

    def __init__(self, case):
        self.case = case
        self.cache = _BiteCache(case)
        self.solves = 0

    def models(self, model=None):
        """The models tried, in order, for ``model`` (None: the case's ``bite_model``)."""
        option = self.case['model_options']['bite_model'] if model is None else model
        if option not in NOMINAL_MODEL_ORDER:
            raise ValueError(f'unknown roll-gap model {option!r}: one of '
                             f'{", ".join(sorted(NOMINAL_MODEL_ORDER))}')
        return NOMINAL_MODEL_ORDER[option]

    @property
    def model_rule(self):
        ms = self.models()
        if len(ms) == 1:
            return f'{NOMINAL_MODEL_WORDS[ms[0]]} for every pass'
        return (f'{NOMINAL_MODEL_WORDS[ms[0]]} where it accepts the pass, else '
                + ', else '.join(NOMINAL_MODEL_WORDS[m] for m in ms[1:]))

    def state(self, src, model=None):
        q = bp.bite_pass(self.case, src)
        reasons = []
        for m in self.models(model):
            known = len(self.cache.store)
            if m == THIN_HALF_SPACE:
                # SPEC29 package 11: the third model of 'auto', below a 12 um strip exit only
                if not thin_gauge.thin_fallback_applies(q.exit_thickness_m):
                    reasons.append(f'{NOMINAL_MODEL_WORDS[m]}: the strip exit is not below '
                                   '12 µm')
                    continue
                m = 'half_space'
            try:
                st = self.cache.state(q, m)
            except ValueError as exc:
                reasons.append(f'{NOMINAL_MODEL_WORDS[m]}: {exc}')
                continue
            finally:
                if len(self.cache.store) > known:
                    self.solves += 1
            return dict(st, flags=list(st.get('flags') or []))
        raise ValueError('no roll-gap model accepts the pass: ' + '; '.join(reasons))


def _opts(beta):
    return {'bite_damping_transit_fraction': beta}


def _crit_pair(stand, bite, spans, beta):
    c = critical_speed(stand, bite, spans, speed_range_m_s=SPEED_SCAN_M_S, **_opts(beta))
    zero = c.get('without_bite_damping', c)
    return c, zero


def _crit_value(c):
    """Critical speed for margin logic: None = stable over scan, lowest scan if unstable."""
    if c['status'] == 'UNSTABLE_AT_LOWEST_SCANNED_SPEED':
        return SPEED_SCAN_M_S[0]
    return c['critical_exit_speed_m_s']


def _outside_scan(u):
    """'above' / 'below' when an exit speed lies outside SPEED_SCAN_M_S, else None. The
    critical-speed search sees only the scanned range: 'no crossing' there says nothing about
    a speed outside it (review finding); the operating-point stability decides there."""
    lo, hi = SPEED_SCAN_M_S
    return 'above' if u > hi else 'below' if u < lo else None


def _outside_scan_note(u, side):
    lo, hi = SPEED_SCAN_M_S
    return (f'operating exit speed {u:.4g} m/s is {side} the scanned range {lo:g}-{hi:g} m/s: '
            'the critical speeds and their status describe the scanned range only; the '
            'operating-point stability (eigenvalues at the operating speed) decides there')


def _roll_freqs(case, exit_speed, slip):
    vr = exit_speed / (1 + slip)
    dw = 2 * case['pass']['work_roll_radius_m']
    db = case['kinematics']['backup_roll_diameter_m']
    return {'work_roll_1x': vr / (math.pi * dw), 'work_roll_2x': 2 * vr / (math.pi * dw),
            'backup_roll_1x': vr / (math.pi * db), 'backup_roll_2x': 2 * vr / (math.pi * db)}


def _logspace(lo, hi, n):
    return [lo * (hi / lo) ** (i / (n - 1)) for i in range(n)]


def _fmt(value, unit='', digits=4):
    if value is None:
        return 'n/a'
    return f'{value:.{digits}g}{(" " + unit) if unit else ""}'


def _ev(criterion, observed, expected, verdict, weight=None, basis='observation'):
    assert verdict in VERDICTS
    if verdict in ('SUPPORTS', 'CONTRADICTS'):
        assert weight in WEIGHT_POINTS_SUPPORT
    else:
        weight = None
    return {'criterion': criterion, 'observed': observed, 'expected': expected,
            'verdict': verdict, 'weight': weight, 'basis': basis}


_RANK = {('CONTRADICTS', 'strong'): 0, ('CONTRADICTS', 'moderate'): 1,
         ('CONTRADICTS', 'weak'): 2, ('NEUTRAL', None): 3, ('SUPPORTS', 'weak'): 4,
         ('SUPPORTS', 'moderate'): 5, ('SUPPORTS', 'strong'): 6}


def _least_favourable(items):
    """items: [(verdict, weight, note)] -> the least favourable one (see module docstring)."""
    return min(items, key=lambda t: _RANK[(t[0], t[1])])


# ============================================================================= sections
def _supplied_bite(case):
    """The operating bite from ``model_options.bite_response_override`` (validated), or None.
    Built once per diagnosis so every section that needs the operating bite uses this object."""
    override = case['model_options']['bite_response_override']
    if override is None:
        return None
    bp = _bite_pass(case)
    bite = BiteResponse(**override, source='supplied',
                        flags=('SUPPLIED_BITE_SENSITIVITIES_NOT_VERIFIED',))
    bite.validate()
    if (abs(bite.entry_thickness_m - bp.entry_thickness_m) > 1e-12
            or abs(bite.exit_thickness_m - bp.exit_thickness_m) > 1e-12):
        raise ValueError('bite_response_override thicknesses must equal the pass thicknesses')
    return bite


def _section_bite(case, cache, flags, supplied=None):
    bp = _bite_pass(case)
    if supplied is not None:
        flags.append('BITE_RESPONSE_SUPPLIED')
        return supplied, None
    try:
        return cache.get(bp), None
    except ValueError as exc:
        flags.append('BITE_DERIVATION_FAILED_CHATTER_NOT_ASSESSABLE')
        return None, str(exc)


def _section_chatter(stand, bite, spans, u_op, beta):
    stab = stability(stand, bite, spans, u_op, **_opts(beta))
    crit, crit0 = _crit_pair(stand, bite, spans, beta)
    uc, uc0 = crit['critical_exit_speed_m_s'], crit0['critical_exit_speed_m_s']
    curve = []
    for u in _logspace(SPEED_SCAN_M_S[0], SPEED_SCAN_M_S[1], GROWTH_CURVE_POINTS):
        s = stability(stand, bite, spans, u, **_opts(beta))
        g0 = s['without_bite_damping']['max_growth_rate_per_s'] if 'without_bite_damping' in s \
            else s['max_growth_rate_per_s']
        curve.append({'exit_speed_m_s': u, 'max_growth_rate_per_s': s['max_growth_rate_per_s'],
                      'max_growth_rate_without_bite_damping_per_s': g0})
    stab0 = stab.get('without_bite_damping', {'max_growth_rate_per_s':
                                              stab['max_growth_rate_per_s'],
                                              'stable': stab['stable'],
                                              'dominant_frequency_hz':
                                              stab['dominant_frequency_hz']})
    out = {
        'status': stab['status'], 'operating_exit_speed_m_s': u_op,
        'bite_damping_transit_fraction': beta,
        'stability': stab, 'critical_speed': crit,
        'with_bite_damping': {
            'bite_damping_transit_fraction': beta, 'critical_exit_speed_m_s': uc,
            'critical_status': crit['status'], 'onset_frequency_hz': crit['onset_frequency_hz'],
            'onset_strip_pitch_m': crit['onset_strip_pitch_m'],
            'speed_ratio': (u_op / uc) if uc else None,
            'stable_at_operating_speed': stab['stable'],
            'max_growth_rate_per_s': stab['max_growth_rate_per_s']},
        'without_bite_damping': {
            'bite_damping_transit_fraction': 0.0, 'critical_exit_speed_m_s': uc0,
            'critical_status': crit0['status'], 'onset_frequency_hz': crit0['onset_frequency_hz'],
            'onset_strip_pitch_m': crit0['onset_strip_pitch_m'],
            'speed_ratio': (u_op / uc0) if uc0 else None,
            'stable_at_operating_speed': stab0['stable'],
            'max_growth_rate_per_s': stab0['max_growth_rate_per_s']},
        'growth_curve': curve,
        'flags': list(crit['flags']), 'limitations': list(crit['limitations'])}
    side = _outside_scan(u_op)
    if side:
        # key only when it applies, so results inside the scan keep their exact content
        out['operating_speed_outside_scanned_range'] = {
            'side': side, 'scanned_range_m_s': list(SPEED_SCAN_M_S),
            'note': _outside_scan_note(u_op, side)}
        out['flags'].append('OPERATING_SPEED_OUTSIDE_SCANNED_RANGE')
    return out


def _section_time(stand, bite, spans, u_op, beta, dominant_hz):
    duration = TRACE_PERIODS / dominant_hz
    sim = simulate(stand, bite, spans, u_op, duration_s=duration,
                   initial_gap_perturbation_m=1e-3 * bite.exit_thickness_m,
                   max_samples=TRACE_MAX_SAMPLES, **_opts(beta))
    f = sim['dominant_frequency_hz']
    sim['duration_requested_s'] = duration
    sim['initial_gap_perturbation_m'] = 1e-3 * bite.exit_thickness_m
    sim['predicted_strip_pitch_from_trace_m'] = (u_op / f) if f else None
    return sim


def _section_forced(case, stand, bite, spans, u_op, beta, unstable):
    h1 = bite.exit_thickness_m
    freqs = _roll_freqs(case, u_op, bite.forward_slip_fraction)
    out = {'reference_disturbance_m': RUNOUT_REFERENCE_M, 'operating_exit_speed_m_s': u_op,
           'operating_point_unstable': unstable, 'flags': [], 'limitations': []}
    if unstable:
        out['flags'].append('FORCED_RESPONSE_AT_UNSTABLE_OPERATING_POINT_FORMAL_ONLY')
        out['limitations'].append('The operating point is linearly unstable: the transfer '
                                  'function exists but no steady forced response does.')
    for dist in ('work_backup_runout', 'entry_thickness'):
        names = sorted(freqs)
        rows = frequency_response(stand, bite, spans, u_op, [freqs[n] for n in names],
                                  disturbance=dist, **_opts(beta))
        table = []
        for name, row in zip(names, rows):
            ripple = row['exit_thickness_per_unit_disturbance'] * RUNOUT_REFERENCE_M
            table.append({'source': name, 'frequency_hz': row['frequency_hz'],
                          'exit_thickness_per_unit_disturbance': row[
                              'exit_thickness_per_unit_disturbance'],
                          'exit_ripple_per_um_m': ripple,
                          'relative_exit_ripple_per_um': ripple / h1})
        spec = frequency_response(stand, bite, spans, u_op,
                                  _logspace(*SPECTRUM_RANGE_HZ, SPECTRUM_POINTS),
                                  disturbance=dist, **_opts(beta))
        out[dist] = {'roll_orders': table,
                     'spectrum': [{'frequency_hz': r['frequency_hz'],
                                   'exit_thickness_per_unit_disturbance':
                                       r['exit_thickness_per_unit_disturbance']} for r in spec]}
    return out


def _section_signatures(case, mill_kw_modes, slip, u_op, h_ratio, obs, flags,
                        slip_basis=None):
    mill = _mill(case, mill_kw_modes, with_outside_rolls=True)     # issue 95
    catalogue = bs.source_catalogue(mill, u_op, slip, entry_exit_thickness_ratio=h_ratio)
    sig = {'forward_slip_fraction_used': slip, 'catalogue': catalogue,
           'pitch_speed_exponent': None, 'law': None, 'observations': []}
    pitches = obs['pitch_observations']
    # distinctness by the helper's own criterion (review finding: an exact-float set let speeds
    # 1e-10 apart through and pitch_speed_exponent then raised)
    if len(pitches) >= 2 and bs.has_distinct_exit_speeds([p['exit_speed_m_s'] for p in pitches]):
        try:
            pse = bs.pitch_speed_exponent([(p['exit_speed_m_s'], p['pitch_m']) for p in pitches])
        except ValueError as exc:
            sig['law_note'] = f'Pitch-speed law not assessable: {exc}.'
            flags.append('PITCH_SPEED_LAW_FAILED')
        else:
            sig['pitch_speed_exponent'] = pse
            sig['law'] = pse['classification']
    elif pitches:
        sig['law_note'] = 'Pitch-speed law needs pitch at two or more distinct exit speeds.'
    for p in pitches:
        cat = bs.source_catalogue(mill, p['exit_speed_m_s'], slip,
                                  entry_exit_thickness_ratio=h_ratio)
        hits = bs.match_observed_pitch(cat, p['pitch_m'])
        sig['observations'].append({
            'exit_speed_m_s': p['exit_speed_m_s'], 'pitch_m': p['pitch_m'],
            'implied_frequency_hz': p['exit_speed_m_s'] / p['pitch_m'],
            'matches': [{'id': h['id'], 'kind': h['kind'], 'strip_pitch_m': h['strip_pitch_m'],
                         'frequency_hz': h['frequency_hz'],
                         'relative_pitch_mismatch': h['relative_pitch_mismatch']}
                        for h in hits]})
        if slip_basis is not None:      # issue 100 (item 14): the slip is not trusted
            found = []
            for e in cat:
                if e['strip_pitch_m'] is None:
                    continue
                f = bs.spacing_fit(e, slip_basis, p['pitch_m'], bs.MATCH_TOLERANCE_FRACTION)
                if f['fit'] == bs.FIT_RANGE:
                    found.append({'id': e['id'], 'kind': e['kind'],
                                  'expected_range_m': f['expected_range_m']})
            if found:
                sig['observations'][-1]['slip_range_matches'] = found
    sig['resonance_speeds'] = {}
    plain = _mill(case, ())
    for m in mill_kw_modes:
        if m['name'] not in ('antisymmetric_upper', 'symmetric_lower_loaded'):
            continue
        rows = bs.resonance_speeds(plain, slip, m['frequency_hz'])
        kept = [r for r in rows if r['resonant_exit_speed_m_s'] <= REALISTIC_MAX_EXIT_SPEED_M_S]
        sig['resonance_speeds'][m['name']] = {
            'mode_frequency_hz': m['frequency_hz'], 'family': m['family'],
            'realistic_max_exit_speed_m_s': REALISTIC_MAX_EXIT_SPEED_M_S,
            'dropped_above_realistic_speed': len(rows) - len(kept), 'crossings': kept}
    return sig


def _section_screens(case, bite, slip, contact_length, contact_radius_ratio, flags):
    p, m, k = case['pass'], case['material'], case['kinematics']
    h0, h1 = p['entry_thickness_m'], p['exit_thickness_m']
    red = (h0 - h1) / h0
    scr = {}
    scr['luders_susceptibility'] = bs.luders_susceptibility(
        m['alloy'], m['temper'], m['magnesium_wt_pct'], m['grain_size_m'],
        luders_strain=m['luders_strain'])
    el = m['luders_strain']
    el_used = 0.0 if el is None else el
    if el is None:
        flags.append('LUDERS_STRAIN_NOT_SUPPLIED_ZERO_USED_IN_WINDOWS')
    windows = []
    bends = [(f'deflector_roll:{i}', d, h1, p['exit_tension_pa'])
             for i, d in enumerate(k['deflector_roll_diameters_m'])]
    if k['entry_coil_diameter_m'] is not None:
        bends.append(('entry_coil', k['entry_coil_diameter_m'], h0, p['entry_tension_pa']))
    if k['exit_coil_diameter_m'] is not None:
        bends.append(('exit_coil', k['exit_coil_diameter_m'], h1, p['exit_tension_pa']))
    for name, d, t, tension in bends:
        try:
            w = bs.yield_point_bending_window(t, d, m['yield_stress_pa'], m['youngs_modulus_pa'],
                                              el_used, tension)
            w = {'location': name, 'diameter_m': d, 'thickness_m': t, **w}
        except ValueError as exc:
            w = {'location': name, 'diameter_m': d, 'thickness_m': t, 'status': 'REJECTED',
                 'error': str(exc)}
        windows.append(w)
    scr['bending_windows'] = windows
    scr['pass_reduction_vs_luders'] = bs.pass_reduction_vs_luders(red, el_used)
    contact_basis = 'derived_bite'
    if contact_length is None:
        contact_length = math.sqrt(p['work_roll_radius_m'] * (h0 - h1))
        contact_basis = 'undeformed_roll_estimate_sqrt_R_draft'
    pitches = case['observation']['pitch_observations']
    hb = bs.herringbone_screen(red, contact_length,
                               pitches[0]['pitch_m'] if len(pitches) == 1 else None,
                               band_applies=bs.hard_al_mg(m.get('alloy'),
                                                          m.get('magnesium_wt_pct')))
    hb['contact_length_basis'] = contact_basis
    scr['herringbone'] = hb
    if bite is None:
        scr['forward_slip'] = None
    elif abs(slip) < SLIP_KINEMATICS_LIMIT:
        scr['forward_slip'] = bs.forward_slip_screen(slip)
    else:
        # band_signatures accepts |slip| < 0.5; a larger (flagged) model slip is
        # not skidding: the screen is not assessable, never 'SKIDDING'
        scr['forward_slip'] = {
            'status': 'NOT_ASSESSABLE', 'forward_slip_fraction': slip,
            'reason': (f'forward slip {slip:.4g} is outside the screen domain (|f| < 0.5): '
                       'strongly positive, not skidding. ' + LARGE_SLIP_EXPLANATION),
            'flags': [], 'limitations': [], 'sources': []}
    lub = case['lubrication']
    if lub is not None and bite is not None:
        vr = p['exit_speed_m_s'] / (1 + slip)
        # contact_radius_ratio here is bp.film_radius_ratio(bite): 1.0 for a mattress bite
        theta = bs.inlet_angle_rad(h0, h1, p['work_roll_radius_m'] * contact_radius_ratio)
        film = bs.inlet_film_thickness_wilson_walowit(
            lub['viscosity_pa_s'], lub['pressure_viscosity_coefficient_per_pa'], vr,
            p['exit_speed_m_s'] * h1 / h0, theta, 2 / math.sqrt(3) * p['mean_flow_stress_pa'])
        film['inlet_angle_rad'] = theta
        film['inlet_angle_basis'] = bp.inlet_angle_basis(bite)
        scr['film'] = film
        scr['film_regime'] = bs.film_ratio_regime(film['film_thickness_m'],
                                                  lub['roll_roughness_rq_m'],
                                                  lub['strip_roughness_rq_m'])
    else:
        scr['film'] = scr['film_regime'] = None
    c = case['coolant']
    if c is not None and (case.get('width_model') or {}).get('spray_rows') is not None:
        # SPEC23 package 9: the coverage check knows one row of identical nozzles; with a header
        # of rows it would assess a header the case no longer describes, so it is not assessed
        # (nothing reads a band-risk stripe from it: the width model's evidence is used)
        scr['spray_coverage'] = {
            'status': COVERAGE_NOT_ASSESSED_ROWS, 'not_supplied': False,
            'reason': ('the coverage check counts the fans of one row of identical nozzles; '
                       'the case enters a header of several rows (width_model.spray_rows), so '
                       'the check is not assessed; the rows are assessed by the roll thermal '
                       'model of the width section')}
        scr['thermal'] = scr['band_position_match'] = None
        scr['coverage_profile'] = None
        scr['band_risk_stripes'] = None
    elif c is not None:
        lay = _width_layout(case)
        if lay is None:
            cov = bs.spray_coverage(c['barrel_length_m'], c['nozzle_pitch_m'], c['standoff_m'],
                                    c['spray_angle_rad'], c['offset_angle_rad'],
                                    tuple(c['blocked_nozzle_indices']),
                                    footprint_width_m=_coverage_width(case))
            tol = 0.25 * c['nozzle_pitch_m']
            length = c['barrel_length_m']
        else:       # SPEC29 package 9 (O14): the width model's nozzles at their positions
            wm = case['width_model']
            h = wm['spray_header']
            length = wm['roll']['barrel_length_m']
            cov = bs.spray_coverage(length, h['nozzle_pitch_m'], h['standoff_m'],
                                    h['spray_angle_rad'], h['offset_angle_rad'],
                                    tuple(wm['blocked_nozzle_indices']),
                                    footprint_width_m=h.get('footprint_width_m'),
                                    nozzle_positions_m=lay['positions_m'],
                                    nozzle_widths_m=lay['footprint_widths_m'])
            cov['layout_status'] = COVERAGE_FROM_LAYOUT
            cov['layout_reason'] = COVERAGE_FROM_LAYOUT_REASON
            tol = 0.25 * lay['smallest_spacing_m']
        risk = [s for s in cov['stripes']
                if s['cause'] == 'BLOCKED_NOZZLE' or (s['kind'] == 'UNCOVERED'
                                                      and not s['at_barrel_edge'])]
        scr['spray_coverage'] = cov
        scr['coverage_profile'] = _coverage_profile(cov, length)
        scr['band_risk_stripes'] = risk
        scr['band_risk_rule'] = ('Band-risk stripes are BLOCKED_NOZZLE stripes and interior '
                                 'UNCOVERED zones; the regular NOZZLE_PATTERN overlap '
                                 'alternation and barrel-edge zones are not counted.')
        scr['thermal'] = bs.thermal_stripe_screen(
            p['work_roll_radius_m'], c['roll_expansion_coefficient_per_k'],
            c['assumed_excess_temperature_k'], h1)
        positions = case['observation']['band_positions_across_width_m']
        if positions and risk:
            match = bs.match_band_positions(risk, positions, tol)
        elif positions:
            match = {'status': 'NO_BAND_RISK_STRIPES', 'tolerance_m': tol, 'matches': []}
        else:
            match = None
        scr['band_position_match'] = match
        scr['band_position_tolerance_m'] = tol
        scr['band_position_tolerance_basis'] = (
            'ANALYST_CHOICE: one quarter of the nozzle pitch' if lay is None else
            'ANALYST_CHOICE: one quarter of the smallest nozzle spacing (SPEC29 O11)')
    else:
        scr['spray_coverage'] = scr['thermal'] = scr['band_position_match'] = None
        scr['coverage_profile'] = None
        scr['band_risk_stripes'] = None
    return scr


SIGNATURES_FAILED_FLAG = 'SIGNATURES_SECTION_FAILED'
SCREENS_FAILED_FLAG = 'SCREENS_SECTION_FAILED'


def _failed_signatures(exc, slip, flags):
    """Fail-soft signatures section: every key the hypotheses and the report read is present."""
    flags.append(SIGNATURES_FAILED_FLAG)
    return {'status': 'FAILED', 'error': f'signatures: {exc}', 'forward_slip_fraction_used': slip,
            'catalogue': [], 'pitch_speed_exponent': None, 'law': None, 'observations': [],
            'law_note': f'Signatures not assessable: {exc}.', 'resonance_speeds': {}}


def _failed_screens(case, exc, slip, contact_length, flags, no_bite=False):
    """Fail-soft screens section: every key the hypotheses, the lengthwise facts and the report
    read is present; status-carrying screens say NOT_ASSESSABLE with the reason."""
    flags.append(SCREENS_FAILED_FLAG)
    p = case['pass']
    reason = f'screens: {exc}'
    na = {'status': 'NOT_ASSESSABLE', 'reason': reason}
    basis = 'derived_bite'
    if contact_length is None:
        contact_length = math.sqrt(p['work_roll_radius_m']
                                   * (p['entry_thickness_m'] - p['exit_thickness_m']))
        basis = 'undeformed_roll_estimate_sqrt_R_draft'
    return {'status': 'FAILED', 'error': reason,
            'luders_susceptibility': dict(na), 'bending_windows': [],
            'pass_reduction_vs_luders': dict(na),
            'herringbone': {**na, 'risk_level': 'NOT_ASSESSABLE',
                            'contact_length_m': contact_length,
                            'contact_length_basis': basis},
            'forward_slip': None if no_bite else {**na, 'forward_slip_fraction': slip,
                                                  'flags': [], 'limitations': [],
                                                  'sources': []},
            'film': None, 'film_regime': None, 'spray_coverage': None, 'thermal': None,
            'band_position_match': None, 'coverage_profile': None, 'band_risk_stripes': None}


# SPEC23 package 9: status of the coverage check when the case enters a header of rows
COVERAGE_NOT_ASSESSED_ROWS = 'NOT_ASSESSED_HEADER_OF_ROWS'
# SPEC29 package 9 (O14): the coverage check on the width model's nozzles at their positions
COVERAGE_FROM_LAYOUT = 'FROM_THE_WIDTH_MODEL_LAYOUT'
COVERAGE_FROM_LAYOUT_REASON = (
    'the width model enters its header by nozzle positions or blocks: the coverage check counts '
    'the fans of those nozzles at their positions, each with its own footprint, and the blocked '
    'nozzles of the width model (the coolant block\'s own pitch and blocked nozzles are not used)')


def _width_layout(case):
    """SPEC29 package 9: the validated layout of the width model's header (None without one,
    or with a header of rows)."""
    w = case.get('width_model') or {}
    if w.get('spray_rows') is not None:
        return None
    return (w.get('spray_header') or {}).get('layout')

def _coverage_width(case):
    """SPEC22: a supplied pattern width of the width model's header, when the coverage check's
    header is the same physical header (same pitch, standoff, angle and offset); else None."""
    w, c = case.get('width_model'), case.get('coolant')
    h = (w or {}).get('spray_header') or {}
    if c is None or h.get('footprint_width_m') is None:
        return None
    same = all(abs(h[k] - c[k]) <= 1e-12 for k in ('nozzle_pitch_m', 'standoff_m',
                                                    'spray_angle_rad', 'offset_angle_rad'))
    return h['footprint_width_m'] if same else None


def _coverage_profile(cov, length):
    """Full piecewise-constant fan-overlap count across the barrel (for plotting)."""
    w = cov['effective_footprint_width_m']
    # SPEC29 package 9: per-nozzle widths when the nozzles are at entered positions
    ws = cov.get('nozzle_footprint_widths_m') or [w] * len(cov['nozzle_positions_m'])
    active = [(x, wi) for i, (x, wi) in enumerate(zip(cov['nozzle_positions_m'], ws))
              if i not in cov['blocked_nozzle_indices']]
    cuts = sorted({0.0, length} | {e for x, wi in active for e in (x - wi / 2, x + wi / 2)
                                    if 0 < e < length})
    zones = []
    for a, b in zip(cuts, cuts[1:]):
        count = sum(1 for x, wi in active if abs((a + b) / 2 - x) < wi / 2)
        if zones and zones[-1]['coverage_count'] == count:
            zones[-1]['end_m'] = b
        else:
            zones.append({'start_m': a, 'end_m': b, 'coverage_count': count})
    return {'barrel_length_m': length, 'zones': zones}


def _lever_rows(case, cache, stand, spans, bite, beta, override):
    p = case['pass']
    h0, h1 = p['entry_thickness_m'], p['exit_thickness_m']
    red = (h0 - h1) / h0
    base_c, base_c0 = _crit_pair(stand, bite, spans, beta)
    base = base_c['critical_exit_speed_m_s']
    specs = []
    for k in (0.7, 1.3):
        specs.append(('friction', 'friction_coefficient', k,
                      {'friction_coefficient': p['friction_coefficient'] * k}))
    for k in (0.8, 1.2):
        specs.append(('reduction', 'reduction_fraction (exit thickness varied, entry fixed)', k,
                      {'exit_thickness_m': h0 * (1 - red * k)}))
    for k in (0.5, 1.5):
        specs.append(('entry_tension', 'entry_tension_pa', k,
                      {'entry_tension_pa': p['entry_tension_pa'] * k}))
    for k in (0.5, 1.5):
        specs.append(('exit_tension', 'exit_tension_pa', k,
                      {'exit_tension_pa': p['exit_tension_pa'] * k}))
    rows = []
    bp = _bite_pass(case)
    for lever, param, k, change in specs:
        row = {'lever': lever, 'parameter': param, 'factor': k,
               'change': f'{param} x{k:g}'}
        variant = replace(bp, **change)
        if variant == bp:
            # SPEC6 6.0 bug 2: a multiplicative change of a zero parameter is no change
            row['variant_equals_baseline'] = True
        try:
            if override is not None:
                raise ValueError('bite sensitivities were supplied: this lever needs a '
                                 're-derived or re-supplied bite response')
            # review fix: same bite model as the operating bite; a variant that model cannot
            # solve is a rejected (not assessable) row, never a silent model switch
            b = cache.get(variant, model=perturbed_bite_model(case, bite))
            c, c0 = _crit_pair(stand, b, spans, beta)
            row.update(critical_exit_speed_m_s=c['critical_exit_speed_m_s'],
                       critical_exit_speed_without_bite_damping_m_s=c0['critical_exit_speed_m_s'],
                       contact_radius_ratio=b.contact_radius_ratio)
        except ValueError as exc:
            row['rejected'] = str(exc)
        rows.append(row)
    # SPEC6 6.0 bug 3: each span / damping variant is built inside the handler, so a rejected
    # variant (e.g. a doubled modal damping ratio >= 1) becomes a rejected row instead of
    # aborting the whole diagnosis
    for lever, param, k, build in (
            ('entry_span', 'entry_span_length_m', 0.5, lambda: (stand, _spans(case, 0.5))),
            ('entry_span', 'entry_span_length_m', 2.0, lambda: (stand, _spans(case, 2.0))),
            ('structural_damping', 'modal_damping_ratio', 0.5, lambda: (_stand(case, 0.5), spans)),
            ('structural_damping', 'modal_damping_ratio', 2.0, lambda: (_stand(case, 2.0), spans))):
        row = {'lever': lever, 'parameter': param, 'factor': k, 'change': f'{param} x{k:g}'}
        try:
            st, sp = build()
            c, c0 = _crit_pair(st, bite, sp, beta)
            row.update(critical_exit_speed_m_s=c['critical_exit_speed_m_s'],
                       critical_exit_speed_without_bite_damping_m_s=c0['critical_exit_speed_m_s'],
                       contact_radius_ratio=bite.contact_radius_ratio)
        except ValueError as exc:
            row['rejected'] = str(exc)
        rows.append(row)
    for row in rows:
        if 'rejected' in row:
            row['ratio_to_baseline'] = None
            continue
        u = row['critical_exit_speed_m_s']
        row['ratio_to_baseline'] = (u / base) if (u is not None and base) else None
        if row['ratio_to_baseline'] is None:
            row['note'] = 'critical speed outside the scanned range for baseline or variant'
    rows.sort(key=lambda r: (r['ratio_to_baseline'] is None,
                             -abs(math.log(r['ratio_to_baseline']))
                             if r['ratio_to_baseline'] else 0.0, r['lever'], r['factor']))
    names = {'friction': 'friction', 'reduction': 'pass reduction',
             'entry_tension': 'entry tension', 'exit_tension': 'exit tension',
             'entry_span': 'entry span length', 'structural_damping': 'structural damping'}
    directions = []
    for lever in ('friction', 'reduction', 'entry_tension', 'exit_tension', 'entry_span',
                  'structural_damping'):
        pair = sorted((r for r in rows if r['lever'] == lever), key=lambda r: r['factor'])
        lo, hi = pair[0], pair[1]
        rl, rh = lo['ratio_to_baseline'], hi['ratio_to_baseline']
        nm = names[lever]
        same_input = all(r.get('variant_equals_baseline') for r in pair)
        unity = (rl is not None and rh is not None and abs(rl - 1) <= LEVER_UNITY_TOLERANCE
                 and abs(rh - 1) <= LEVER_UNITY_TOLERANCE)
        if same_input or unity:
            reason = ('both variants equal the baseline input (the parameter is zero, so a '
                      'multiplicative change has no effect)' if same_input else
                      f'both ratios are within {LEVER_UNITY_TOLERANCE:g} of 1')
            text = f'{nm}: not assessable ({reason})'
            trend = 'NOT_ASSESSABLE'
        elif rl is None and rh is None:
            text = f'{nm}: not assessable (both variants rejected or outside the scan)'
            trend = 'NOT_ASSESSABLE'
        elif rl is not None and rh is not None and (rl - 1) * (rh - 1) > 0:
            text = (f'{nm}: non-monotonic over x{lo["factor"]:g}..x{hi["factor"]:g} '
                    f'(ratios {rl:.3f}, {rh:.3f})')
            trend = 'NON_MONOTONIC'
        else:
            # direction of the critical speed when the parameter is RAISED
            if rh is not None:
                raises = rh > 1
                evidence = f'x{hi["factor"]:g} -> ratio {rh:.3f}'
            else:
                raises = rl < 1
                evidence = f'x{lo["factor"]:g} -> ratio {rl:.3f}'
            if rl is not None and rh is not None:
                evidence = (f'x{lo["factor"]:g} -> ratio {rl:.3f}; '
                            f'x{hi["factor"]:g} -> ratio {rh:.3f}')
            trend = 'RAISES' if raises else 'LOWERS'
            text = (f'lower {nm} {"lowers" if raises else "raises"} the chatter-free (critical) '
                    f'exit speed; higher {nm} {"raises" if raises else "lowers"} it ({evidence})')
        directions.append({'lever': lever, 'raising_parameter_effect_on_critical_speed': trend,
                           'direction': text})
    return {'baseline_critical_exit_speed_m_s': base,
            'baseline_critical_exit_speed_without_bite_damping_m_s':
                base_c0['critical_exit_speed_m_s'],
            'bite_damping_transit_fraction': beta, 'rows': rows, 'directions': directions,
            'note': 'Work-roll radius is not a lever. Ratios are critical exit speed of the '
                    'variant over the baseline with the supplied bite-damping fraction.'}


def _case_bite(case, cache, op_bite, bite_pass_, src):
    """Bite of a schedule pass: the operating bite when the row IS the case pass (every
    bite-defining parameter equal, ``bw.is_case_pass`` on the effective case) and one exists
    (review finding: with a supplied bite the row re-derived a different one); else derived."""
    if op_bite is not None and bw.is_case_pass(case, src):
        return op_bite
    return cache.get(bite_pass_)


def _schedule_rows(case, cache, stand, spans, beta, op_bite=None):
    rows = []
    p = case['pass']
    k = case['kinematics']
    defl = min(k['deflector_roll_diameters_m']) if k['deflector_roll_diameters_m'] else None
    c = case['coolant']
    growth = None
    if c is not None:
        growth = bs.free_thermal_radius_growth_m(p['work_roll_radius_m'],
                                                 c['roll_expansion_coefficient_per_k'],
                                                 c['assumed_excess_temperature_k'])
    for row in case['schedule']:
        h0, h1, u = row['entry_thickness_m'], row['exit_thickness_m'], row['exit_speed_m_s']
        out = {'label': row['label'], 'entry_thickness_m': h0, 'exit_thickness_m': h1,
               'reduction_fraction': (h0 - h1) / h0 if h0 > 0 else None,
               'exit_speed_m_s': u, 'friction_coefficient': row['friction_coefficient'],
               'mean_flow_stress_pa': row['mean_flow_stress_pa'],
               'entry_tension_pa': row['entry_tension_pa'],
               'exit_tension_pa': row['exit_tension_pa'],
               'bending_strain_smallest_deflector': (
                   bs.bending_surface_strain(h1, defl) if defl and 0 < h1 < defl else None),
               'thermal_gap_closure_fraction_upper_bound': (
                   bs.local_gap_closure_fraction(growth, h1) if growth is not None and h1 > 0
                   else None)}
        try:
            bp = _bite_pass(case, row)
            b = _case_bite(case, cache, op_bite, bp, row)
            cr, cr0 = _crit_pair(stand, b, spans, beta)
            uc, uc0 = cr['critical_exit_speed_m_s'], cr0['critical_exit_speed_m_s']
            fr = _roll_freqs(case, u, b.forward_slip_fraction)['work_roll_2x']
            resp = frequency_response(stand, b, spans, u, [fr], **_opts(beta))[0]
            st = stability(stand, b, spans, u, **_opts(beta))
            ripple = resp['exit_thickness_per_unit_disturbance'] * RUNOUT_REFERENCE_M
            out.update(
                separating_force_n=b.separating_force_n,
                separating_force_per_width_n_m=b.separating_force_n / p['width_m'],
                bite_model=bw.bite_model_name(b),
                contact_radius_ratio=b.contact_radius_ratio,
                forward_slip_fraction=b.forward_slip_fraction,
                strip_modulus_n_m=b.strip_modulus_n_m,
                strip_to_mill_modulus_ratio=b.strip_modulus_n_m / stand.mill_modulus_n_m,
                bite_flags=list(b.flags),
                critical_exit_speed_m_s=uc, critical_status=cr['status'],
                critical_exit_speed_without_bite_damping_m_s=uc0,
                # SPEC24 package 4: the scan's status without the heuristic (one null, one
                # meaning: stable over the scan or unstable already at its lowest speed)
                critical_status_without_bite_damping=cr0['status'],
                onset_frequency_without_bite_damping_hz=cr0['onset_frequency_hz'],
                speed_ratio=(u / uc) if uc else None,
                speed_ratio_without_bite_damping=(u / uc0) if uc0 else None,
                onset_frequency_hz=cr['onset_frequency_hz'],
                onset_strip_pitch_m=cr['onset_strip_pitch_m'],
                pitch_at_operating_speed_m=(u / cr['onset_frequency_hz']
                                            if cr['onset_frequency_hz'] else None),
                stable_at_operating_speed=st['stable'],
                work_roll_2x_frequency_hz=fr,
                exit_ripple_per_um_runout_at_work_roll_2x_m=ripple,
                relative_ripple_per_um_runout_at_work_roll_2x=ripple / h1)
            if not st['stable']:
                out['note'] = ('operating point linearly unstable: forced ripple is formal only')
            side = _outside_scan(u)
            if side:
                out['operating_speed_outside_scanned_range'] = side
                out['note'] = ((out['note'] + '; ') if 'note' in out else '') + \
                    _outside_scan_note(u, side)
            ext = [f for f in EXTENDED_BITE_FLAGS if f in b.flags]
            if ext:
                # SPEC12 A3: extended-domain rows say how far their chatter numbers carry (keys
                # only on such rows, so other results keep their content)
                limit = _span_wave_limit_hz(case)
                onsets = [f for f in (cr['onset_frequency_hz'], cr0['onset_frequency_hz'])
                          if f]
                out['chatter_reliability'] = _chatter_reliability(onsets, limit)
                out['extended_domain_note'] = (
                    'roll bite from the extended domain (' + ', '.join(ext) + '): the critical '
                    'speeds of this row are open-gap screening numbers, not predictions')
        except ValueError as exc:
            out['rejected'] = str(exc)
        # same pass at the case (final-pass) friction: separates gauge from friction effects
        ref_mu = p['friction_coefficient']
        same = {'friction_coefficient': ref_mu}
        try:
            b2 = _case_bite(case, cache, op_bite,
                            replace(_bite_pass(case, row), friction_coefficient=ref_mu),
                            dict(row, friction_coefficient=ref_mu))
            c2, c20 = _crit_pair(stand, b2, spans, beta)
            same.update(critical_exit_speed_m_s=c2['critical_exit_speed_m_s'],
                        critical_exit_speed_without_bite_damping_m_s=c20[
                            'critical_exit_speed_m_s'],
                        strip_modulus_n_m=b2.strip_modulus_n_m)
        except ValueError as exc:
            same['rejected'] = str(exc)
        out['at_case_friction'] = same
        rows.append(out)
    return {'bite_damping_transit_fraction': beta, 'rows': rows,
            'smallest_deflector_roll_diameter_m': defl,
            'thermal_radius_growth_upper_bound_m': growth,
            'note': ('Each pass uses its own gauge, flow stress, friction, tensions and speed on '
                     'the case stand and spans. at_case_friction repeats the critical-speed '
                     'calculation at the case pass friction so the gauge effect can be read '
                     'separately from the friction effect. pitch_at_operating_speed_m = '
                     'exit speed / onset frequency (beta as supplied).')}


# ============================================================================= hypotheses
class _Ctx:
    pass


def _orientation_chatter(o):
    if o is None:
        return _ev('orientation', 'not observed', 'transverse', 'NOT_OBSERVED')
    if o == 'transverse':
        return _ev('orientation', o, 'transverse', 'SUPPORTS', 'moderate')
    if o == 'longitudinal':
        return _ev('orientation', o, 'transverse', 'CONTRADICTS', 'strong')
    if o in ('diagonal', 'chevron'):
        return _ev('orientation', o, 'transverse', 'CONTRADICTS', 'moderate')
    return _ev('orientation', o, 'transverse', 'NEUTRAL')


def _law_ev(ctx, sup, contra, label_ff='FIXED_FREQUENCY', criterion='pitch-speed law'):
    """sup/contra: dict law -> weight."""
    if ctx.law is None:
        return _ev(criterion, 'pitch not observed at two distinct speeds', label_ff,
                   'NOT_OBSERVED')
    obs = f'{ctx.law} (exponent {ctx.slope:.3f})'
    if ctx.law in sup:
        return _ev(criterion, obs, label_ff, 'SUPPORTS', sup[ctx.law])
    if ctx.law in contra:
        return _ev(criterion, obs, label_ff, 'CONTRADICTS', contra[ctx.law])
    return _ev(criterion, obs, label_ff, 'NEUTRAL')


def _per_freq(ctx, criterion, expected, rule):
    """Least-favourable observation decides. Single-source review (SPEC13): a rule whose
    candidates are separate physical sources must pick one source for all observations first
    (coil, roll mark count, torsional mode, backup-roll count in the fifth-octave law, order
    source); a frequency or pitch BAND that every observation must fall in, or one fixed model
    frequency, is correctly judged per observation."""
    if not ctx.freqs:
        return _ev(criterion, 'no pitch or vibration frequency observed', expected,
                   'NOT_OBSERVED')
    items = [rule(f) + (label,) for label, f in ctx.freqs]
    v, w, _ = _least_favourable(items)
    observed = '; '.join(f'{label}: {f:.4g} Hz' for label, f in ctx.freqs)
    if len(items) > 1:
        observed += ' (least favourable observation decides)'
    return _ev(criterion, observed, expected, v, w)


def _per_pitch(ctx, criterion, expected, rule, basis='observation'):
    if not ctx.pitches:
        return _ev(criterion, 'pitch not observed', expected, 'NOT_OBSERVED', basis=basis)
    items = [rule(p) for p in ctx.pitches]
    v, w, _ = _least_favourable(items)
    observed = '; '.join(f'{p["pitch_m"] * 1e3:.4g} mm at {p["exit_speed_m_s"]:.4g} m/s'
                         + (f' ({note})' if note else '')
                         for p, (_, _, note) in zip(ctx.pitches, items))
    return _ev(criterion, observed, expected, v, w, basis)


def _faces(ctx, both=None, one=None):
    f = ctx.obs['faces']
    if f is None:
        return _ev('faces', 'not observed', 'both or one face', 'NOT_OBSERVED')
    rule = both if f == 'both' else one
    if rule is None:
        return _ev('faces', f, 'n/a', 'NEUTRAL')
    return _ev('faces', f, rule[2], rule[0], rule[1])


def _speed_margin_outside_scan(ctx, u):
    """Speed-margin item for an operating speed outside the critical-speed scan: decided by
    the operating-point stability with and without bite damping, never by 'no crossing
    inside the scan'."""
    side = _outside_scan(u)
    lo, hi = SPEED_SCAN_M_S
    wb, nb = ctx.chatter['with_bite_damping'], ctx.chatter['without_bite_damping']
    st, st0 = wb.get('stable_at_operating_speed'), nb.get('stable_at_operating_speed')
    where = f'operating {u:.4g} m/s, {side} the scanned range {lo:g}-{hi:g} m/s'
    if st is None or st0 is None:
        return _ev('speed margin', where, 'margin not assessable beyond the scanned range',
                   'NEUTRAL', basis='model')

    def word(stable, g):
        return f'{"stable" if stable else "UNSTABLE"} (growth rate {_fmt(g, "1/s")})'
    obs = (f'{where}; basis: operating-point stability (not the critical-speed scan): '
           f'beta={ctx.beta:g} {word(st, wb.get("max_growth_rate_per_s"))}, '
           f'beta=0 {word(st0, nb.get("max_growth_rate_per_s"))}')
    exp = ('unstable at the operating speed with beta (operating-point stability; the speed '
           'is beyond the scanned range)')
    if not st:
        return _ev('speed margin', obs, exp, 'SUPPORTS', 'strong', 'model')
    if not st0:
        return _ev('speed margin', obs + ' (inside the band set by the unvalidated '
                   'bite-damping closure)', exp, 'SUPPORTS', 'weak', 'model')
    return _ev('speed margin', obs + '; the contradiction rests on the operating point, the '
               'speed being beyond the scanned range', 'unstable at the operating speed with '
               'beta = 0 (operating-point stability; the speed is beyond the scanned range)',
               'CONTRADICTS', 'moderate', 'model')


SPEED_MARGIN_GATE_NOTE = ('; counted only with a supporting observation besides the orientation: '
                          'a computed speed margin with marks across the strip alone does not '
                          'single out chatter')


def _gate_speed_margin(ev, item):
    """Council review of 2026-12-29 (finding 5): a SUPPORTS of the computed speed margin counts
    only when a plant observation other than the orientation (which every cause of marks across
    the strip shares) also supports chatter; else it is NEUTRAL. The rule the lengthwise causes
    have (``band_width._gate_gauge_support``). A contradiction is kept."""
    if item['verdict'] != 'SUPPORTS' or any(
            e['verdict'] == 'SUPPORTS' and e.get('basis', 'observation') == 'observation'
            and e['criterion'] != 'orientation' for e in ev):
        return item
    return _ev(item['criterion'], item['observed'] + SPEED_MARGIN_GATE_NOTE, item['expected'],
               'NEUTRAL', basis=item['basis'])


# SPEC29 A12 fix 7: the weight of an operating speed above the computed onset speed. The model
# leaves out the metal stored in the gap and the moving exit plane, and its onset is 1.5 to 3
# times lower with friction 0.03 than with them; producers run foil stock (0.30 to 0.14 mm) at
# 13 to 17 m/s where it gives an onset of 2 to 3 m/s. The lowest level of the scale.
CHATTER_MARGIN_WEIGHT = 'weak'
CHATTER_ONSET_LOW_NOTE = (' (the model\'s onset speeds are low for thin strip: mills run foil stock '
                          'faster without chatter, so this counts a little only)')


def _h_chatter(ctx):
    o = ctx.obs
    ev = [_orientation_chatter(o['orientation']),
          _law_ev(ctx, {'FIXED_FREQUENCY': 'strong'}, {'SPEED_INDEPENDENT_PITCH': 'strong'})]
    model_f = [] if ctx.chatter_unreliable else [f for f in (ctx.dominant_hz, ctx.onset_hz)
                                                 if f]

    def rule(f):
        if model_f and any(abs(f - m) <= 0.15 * m for m in model_f):
            return ('SUPPORTS', 'strong')
        if 90 <= f <= 300:
            return ('SUPPORTS', 'moderate')
        if f < 60 or f > 400:
            return ('CONTRADICTS', 'strong')
        return ('NEUTRAL', None)
    exp = ('within +-15 % of model frequency ' +
           (', '.join(f'{m:.4g} Hz' for m in model_f) if model_f else
            '(NOT_ASSESSABLE: ' + str(ctx.bite_error) + ')') +
           '; else 90-300 Hz; outside 60-400 Hz contradicts')
    ev.append(_per_freq(ctx, 'observed frequency u/p', exp, rule))
    g = o['gauge_variation_detected']
    ev.append(_ev('gauge variation', 'not observed' if g is None else
                  ('detected' if g else 'not detected'), 'detected',
                  'NOT_OBSERVED' if g is None else ('SUPPORTS' if g else 'CONTRADICTS'),
                  None if g is None else ('strong' if g else 'moderate')))
    ev.append(_faces(ctx, both=('SUPPORTS', 'weak', 'both'), one=('CONTRADICTS', 'moderate',
                                                                  'both')))
    u = ctx.u_op
    if ctx.chatter is None:
        ev.append(_ev('speed margin', f'operating {u:.4g} m/s',
                      f'NOT_ASSESSABLE: {ctx.bite_error}', 'NEUTRAL', basis='model'))
    elif ctx.chatter_unreliable:
        ev.append(_ev('speed margin', f'operating {u:.4g} m/s; onset frequency above the span '
                      'wave limit c/(2L)', 'NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT: no model-based '
                      'evidence', 'NEUTRAL', basis='model'))
    elif _outside_scan(u):
        ev.append(_speed_margin_outside_scan(ctx, u))
    else:
        uc, uc0 = ctx.ucrit, ctx.ucrit0
        obs_txt = (f'operating {u:.4g} m/s; u_crit(beta={ctx.beta:g}) = {_fmt(uc, "m/s")}, '
                   f'u_crit(0) = {_fmt(uc0, "m/s")}')
        if uc is not None and u >= uc:
            ev.append(_ev('speed margin', obs_txt + CHATTER_ONSET_LOW_NOTE,
                          'u_op >= u_crit(beta)', 'SUPPORTS', CHATTER_MARGIN_WEIGHT, 'model'))
        elif uc0 is not None and u >= uc0:
            ev.append(_ev('speed margin', obs_txt + ' (inside the band set by the unvalidated '
                          'bite-damping closure)', 'u_op >= u_crit(beta)', 'SUPPORTS', 'weak',
                          'model'))
        else:
            ev.append(_ev('speed margin', obs_txt, 'u_op >= u_crit(0)', 'CONTRADICTS',
                          'moderate', 'model'))
    on = o['onset_above_exit_speed_m_s']
    if on is None:
        ev.append(_ev('onset speed', 'not observed', 'a speed threshold', 'NOT_OBSERVED'))
    elif ctx.ucrit is not None and 0.6 * ctx.ucrit <= on <= 1.6 * ctx.ucrit:
        ev.append(_ev('onset speed', f'{on:.4g} m/s',
                      f'0.6-1.6 x u_crit(beta) = {0.6 * ctx.ucrit:.4g}-{1.6 * ctx.ucrit:.4g} m/s',
                      'SUPPORTS', 'moderate'))
    else:
        ev.append(_ev('onset speed', f'{on:.4g} m/s', 'a speed threshold (characteristic); '
                      'not within 0.6-1.6 x u_crit(beta)' if ctx.ucrit else
                      'a speed threshold (characteristic)', 'SUPPORTS', 'weak'))
    margin = next(i for i, e in enumerate(ev) if e['criterion'] == 'speed margin')
    wr, br = o['disappears_after_work_roll_change'], o['disappears_after_backup_roll_change']
    if wr is None and br is None:
        ev.append(_ev('roll-change test', 'not observed', 'persists', 'NOT_OBSERVED'))
    elif wr or br:
        ev.append(_ev('roll-change test', f'disappears after work-roll change: {wr}; '
                      f'backup-roll change: {br}', 'persists', 'CONTRADICTS', 'moderate'))
    else:
        ev.append(_ev('roll-change test', f'work-roll change: {wr}; backup-roll change: {br}',
                      'persists', 'NEUTRAL'))
    ev.append(_worse_thin(o, 'SUPPORTS', 'weak'))
    ev[margin] = _gate_speed_margin(ev, ev[margin])
    pred = {'critical_exit_speed_m_s': ctx.ucrit, 'critical_exit_speed_without_bite_damping_m_s':
            ctx.ucrit0, 'speed_ratio': ctx.speed_ratio, 'onset_frequency_hz': ctx.onset_hz,
            'dominant_frequency_at_operating_speed_hz': ctx.dominant_hz,
            'predicted_pitch_at_operating_speed_m': (ctx.u_op / ctx.dominant_hz
                                                     if ctx.dominant_hz else None),
            'bite_error': ctx.bite_error}
    return ev, pred


def _worse_thin(o, verdict, weight):
    w = o['worse_at_thinner_gauge']
    if w is None:
        return _ev('worse at thinner gauge', 'not observed', 'true', 'NOT_OBSERVED')
    if w:
        return _ev('worse at thinner gauge', 'true', 'true' if verdict == 'SUPPORTS' else
                   'false (bending strain t/D falls with gauge)', verdict, weight)
    return _ev('worse at thinner gauge', 'false', 'n/a', 'NEUTRAL')


def _h_fifth(ctx):
    o = ctx.obs
    fa = ctx.anti_upper_hz
    ev = [_orientation_chatter(o['orientation'])]

    def rule(f):
        if abs(f - fa) <= 0.15 * fa:
            return ('SUPPORTS', 'strong')
        if 500 <= f <= 1200:
            return ('SUPPORTS', 'moderate')
        if f < 300:
            return ('CONTRADICTS', 'strong')
        return ('NEUTRAL', None)
    ev.append(_per_freq(ctx, 'observed frequency u/p',
                        f'within +-15 % of antisymmetric upper mode {fa:.4g} Hz; else '
                        '500-1200 Hz; below 300 Hz contradicts', rule))
    ev.append(_per_pitch(ctx, 'pitch 10-40 mm', '10-40 mm',
                         lambda p: ('SUPPORTS', 'moderate', '') if 0.010 <= p['pitch_m'] <= 0.040
                         else ('NEUTRAL', None, '')))
    g = o['gauge_variation_detected']
    ev.append(_ev('gauge variation', 'not observed' if g is None else
                  ('detected' if g else 'not detected'), 'not detected',
                  'NOT_OBSERVED' if g is None else ('CONTRADICTS' if g else 'SUPPORTS'),
                  None if g is None else ('weak' if g else 'moderate')))
    if ctx.law == 'SPEED_INDEPENDENT_PITCH':
        pair = roll_pairs(ctx.case)['backup']
        if pair is None:
            ev.append(_fifth_marked(ctx, ctx.db))
        else:
            # SPEC30 package 9: one count per backup roll, the roll whose evidence ranks
            # better kept (the order of the roll pair on a tie)
            rows = [(VERDICT_RANK[e['verdict']] + 0.5 * (e['weight'] == 'weak'), i, name, d, e)
                    for i, (name, d) in enumerate(pair)
                    for e in [_fifth_marked(ctx, d)]]
            _, _, name, d, e = min(rows)
            e['observed'] += f' (the {name} backup roll, D {d:g} m)'
            ev.append(e)
    else:
        ev.append(_law_ev(ctx, {'FIXED_FREQUENCY': 'moderate'}, {}))
    # issue 95: a roll outside the roll gap marks the strip but does not drive the stand
    near = [e for e in ctx.catalogue if e['kind'] == bs.KIND_ORDER_LOCKED
            and e['source_group'] not in bs.OUTSIDE_ROLL_GROUPS
            and e['frequency_hz'] and abs(e['frequency_hz'] - fa) <= 0.10 * fa]
    near.sort(key=lambda e: (abs(e['frequency_hz'] - fa), e['id']))
    if near:
        e0 = near[0]
        ev.append(_ev('order-locked source near the antisymmetric mode at u_op',
                      f'{e0["id"]} at {e0["frequency_hz"]:.4g} Hz', f'within +-10 % of {fa:.4g} Hz',
                      'SUPPORTS', 'moderate', 'model'))
    else:
        ev.append(_ev('order-locked source near the antisymmetric mode at u_op', 'none',
                      f'within +-10 % of {fa:.4g} Hz', 'NEUTRAL', basis='model'))
    br = o['disappears_after_backup_roll_change']
    ev.append(_ev('backup-roll change', 'not observed' if br is None else str(br).lower(),
                  'disappears', 'NOT_OBSERVED' if br is None else ('SUPPORTS' if br else
                                                                    'NEUTRAL'),
                  'moderate' if br else None))
    ev.append(_faces(ctx, both=('SUPPORTS', 'weak', 'both')))
    res = ctx.signatures['resonance_speeds'].get('antisymmetric_upper', {})
    pred = {'antisymmetric_upper_mode_hz': fa,
            'pitch_at_operating_speed_m': ctx.u_op / fa,
            'resonant_crossings_within_realistic_speed': [
                {'id': r['id'], 'resonant_exit_speed_m_s': r['resonant_exit_speed_m_s'],
                 'strip_pitch_m': r['strip_pitch_m']} for r in res.get('crossings', [])[:6]]}
    return ev, pred


# SPEC20 part 2: once-per-wheel-revolution grinder chatter leaves 12-240 marks per roll
# circumference [RG25 AB, RG26 AB, RG24 VP; range computed from printed settings]. It bounds
# what cannot be excluded without grinder data; it is never used to compute a count or a pitch.
GRINDER_CHATTER_COUNT_RANGE = (12, 240)
GRINDER_CHATTER_FLAG = 'GRINDER_CHATTER_NOT_EXCLUDED_NO_GRINDER_DATA'
GRINDER_CHATTER_NOTE = ('a grinder chatter pattern (12-240 marks per circumference [RG25 AB, '
                        'RG26 AB, RG24 VP; range computed from printed settings]) cannot be '
                        "excluded without the grinder's wheel and roll speeds or a supplied "
                        'count')
GRINDER_TEST_SENTENCE = ("Entering the grinder's last-pass wheel and roll speeds (or a counted "
                         'number of marks around the roll) turns this into a test.')
ROLL_MARK_TOLERANCE = 0.03       # the rule's existing tolerance (3 %)
ORDER_TOLERANCE = 0.05           # the gear / bearing / spindle rule's existing tolerance (5 %)
# Issue 100 (item 14, the owner's decision): where the forward slip comes from the foil roll-gap
# model with its large-slip flag, a spacing between zero slip and that slip still fits a turning
# part, with less weight than a match within the tolerance of the one expected spacing. Council
# review of 2026-12-29 (finding 3): a match at the untrusted slip itself has that weight too.
SLIP_RANGE_WEIGHT = 'weak'       # analyst choice: the lowest level of the scale


def slip_basis(bite, used):
    """The slip of the roll-borne spacings when it is a range and not one value
    (``bs.spacing_fit``), else None. SPEC29 A12 fix 3: every pass of a foil roll-gap model has a
    range, from no slip to the larger of the model's slip and the slip a producer plans with at
    this exit gauge (``foil_bite.planned_slip``), as does a slip the model marks as too large; a
    supplied roll-gap response and a sheet pass have one value."""
    if bite is None or not (LARGE_SLIP_FLAG in bite.flags or bp.is_foil_model(bite)):
        return None
    out = {'used': used, 'model': bite.forward_slip_fraction, 'trusted': False}
    h1 = getattr(bite, 'exit_thickness_m', None)
    if h1 is not None:
        out['high'] = max(out['model'], planned_slip(h1))
    return out


def _slip_of(ctx):
    """The slip argument of ``bs.spacing_fit`` for this case."""
    return getattr(ctx, 'slip_basis', None) or {'used': ctx.kin_slip, 'model': ctx.kin_slip,
                                                'trusted': True}


def _slip_range(ctx, part, zero_m, n, tol, fits, vibration_hz=None):
    """The data of one row judged with an untrusted slip (``bs.slip_range_words`` writes it):
    the spacing without slip and with the model's, and how the least favourable measurement
    lies. ``fits``: one ``spacing_fit`` per pitch, then the vibration's."""
    b = ctx.slip_basis
    worst = max(fits, key=lambda f: (bs.FIT_RANK[f['fit']], f['deviation']))
    return {'part': part, 'marks_per_turn': n,
            'circumference_m': zero_m if part in bs.PART_WORDS else None,
            'pitch_zero_slip_m': zero_m / n, 'pitch_model_slip_m': zero_m / n * (1 + b['model']),
            **({'high_slip': b['high'], 'pitch_high_slip_m': zero_m / n * (1 + b['high'])}
               if b.get('high', b['model']) > b['model'] else {}),
            'model_slip': b['model'], 'used_slip': b['used'], 'tolerance_fraction': tol,
            'fit': worst['fit'], 'deviation': worst['deviation'],
            'observations': [{'pitch_m': p['pitch_m'], 'exit_speed_m_s': p['exit_speed_m_s'],
                              'fit': f['fit']} for p, f in zip(ctx.pitches, fits)],
            'vibration_hz': vibration_hz}


def _slip_needed(zero_m, pitches_m):
    """The largest share by which a spacing differs from the one without slip."""
    return max(abs(p / zero_m - 1) for p in pitches_m)


def _grinder_counts(ctx, roll):
    """[(count, how obtained, basis)] of the grinder_marks entries of ``roll`` (SPEC20)."""
    return [bs.grinder_mark_count(g, i)
            for i, g in enumerate(ctx.case['kinematics']['grinder_marks']) if g['roll'] == roll]


def _mark_fit(ctx, circ, n, p, roll):
    """``bs.spacing_fit`` of one pitch against ``n`` marks per turn of a roll."""
    return bs.spacing_fit({'strip_pitch_m': circ / n, 'source_group': roll}, _slip_of(ctx),
                          p['pitch_m'], ROLL_MARK_TOLERANCE)


def _mark_count(ctx, diameter, roll):
    """Review finding (single source, as for the coil): ONE mark count n must explain every
    pitch. n is the count with the smallest worst relative mismatch over all pitches; on a tie
    a supplied or computed grinder-mark count is preferred, then the smaller n. Returns (n,
    worst mismatch, how chosen, grinder counts) or (None, None, '', counts) without pitches.
    SPEC20: a grinder count may be computed from the grinder's settings and need not be an
    integer (it is never rounded)."""
    entries = _grinder_counts(ctx, roll)
    marks = sorted({c for c, _, _ in entries})
    ns = sorted(set(range(1, 9)) | set(marks))
    if not ctx.pitches:
        return None, None, '', marks
    circ = math.pi * diameter * (1 + ctx.kin_slip)

    def worst(n):
        return max(abs(circ / n - p['pitch_m']) / p['pitch_m'] for p in ctx.pitches)
    w = {n: worst(n) for n in ns}
    key = w
    if getattr(ctx, 'slip_basis', None) is not None:
        # issue 100: the count under which the least favourable spacing fits best: within the
        # slip range, else nearest to it. Of several counts in the range the smaller one needs
        # the least slip and is taken (council review, finding 3).
        fits = {n: [_mark_fit(ctx, circ, n, p, roll) for p in ctx.pitches] for n in ns}
        key = {n: max(f['deviation'] for f in fits[n]) for n in ns}
    lo = min(key[n] for n in ns)
    tied = [n for n in ns if key[n] <= lo * (1 + 1e-9) + 1e-15]
    pref = [n for n in tied if n in marks]
    n = (pref or tied)[0]
    how = 'best single count for all pitches'
    if len(tied) > 1:
        how += (f'; tie between n = {tied}, the supplied grinder-mark count preferred'
                if pref else f'; tie between n = {tied}, the smaller count taken')
    if n in marks:
        obtained = next(h for c, h, _ in entries if c == n)
        if obtained != 'supplied':
            how += f'; grinder count {n:.4g} {obtained}'
    if n == int(n):
        n = int(n)
    return n, w[n], how, marks


def grinder_pitch_check(ctx, diameter, roll):
    """SPEC20 part 2: per observed pitch the implied marks per circumference and whether it lies
    in the typical grinder chatter range (work roll only: the range is from work-roll
    grinding), with the grinder counts entered and how each was obtained."""
    circ = math.pi * diameter * (1 + ctx.kin_slip)
    entries = _grinder_counts(ctx, roll)
    lo, hi = GRINDER_CHATTER_COUNT_RANGE
    rows = []
    for p in ctx.pitches:
        k = circ / p['pitch_m']
        rows.append({'pitch_m': p['pitch_m'], 'implied_marks_per_circumference': k,
                     'in_typical_grinder_chatter_range': (lo <= k <= hi
                                                          if roll == 'work_roll' else None)})
    return {'grinder_data_entered': bool(entries),
            'grinder_counts': [{'marks_per_circumference': c, 'obtained': h, 'basis': b}
                               for c, h, b in entries],
            'pitches': rows,
            'typical_grinder_chatter_range': list(GRINDER_CHATTER_COUNT_RANGE),
            'typical_range_basis': ('[RG25 AB, RG26 AB, RG24 VP; range computed from printed '
                                    'settings] work-roll grinding; bounds what cannot be '
                                    'excluded, never a default grinder'),
            'typical_range_applies': roll == 'work_roll',
            'note': GRINDER_TEST_SENTENCE}


def _roll_mark(ctx, diameter, roll, label):
    n, _, how, marks = _mark_count(ctx, diameter, roll)
    circ = math.pi * diameter * (1 + ctx.kin_slip)
    mixed = len(ctx.pitches) > 1 and len({
        min(sorted(set(range(1, 9)) | set(marks)),
            key=lambda k: abs(circ / k - p['pitch_m'])) for p in ctx.pitches}) > 1
    crit = f'pitch = pi*D_{label}*(1+f)/n'
    expected = (f'within 3 % for one n in 1..8 or grinder marks '
                f'{[int(m) if m == int(m) else round(m, 4) for m in marks]}, the same n for '
                'every pitch')

    def rule(p):
        mis = abs(circ / n - p['pitch_m']) / p['pitch_m']
        note = f'n = {n if isinstance(n, int) else f"{n:.4g}"} ({how}), mismatch {mis:.2%}'
        if mixed:
            note += '; the pitches fit different counts separately, one count is applied to all'
        fit = _mark_fit(ctx, circ, n, p, roll)['fit']
        if fit == bs.FIT_SHARP:             # only with a slip that is trusted
            return ('SUPPORTS', 'strong', note)
        if fit == bs.FIT_RANGE:
            return ('SUPPORTS', SLIP_RANGE_WEIGHT, note + ' to the spacing with the model slip; '
                    'between zero slip and the model slip')
        return ('CONTRADICTS', 'moderate', note)
    # SPEC20 part 2, no grinder data (WORK roll only; the range is from work-roll grinding):
    # when no count in 1..8 explains every pitch but every implied count lies in the typical
    # grinder chatter range, a grinder source cannot be excluded: NEUTRAL, never CONTRADICTS.
    # With grinder data entered the test is decisive (rule above); the neutral case never
    # applies.
    if ctx.pitches and roll == 'work_roll' and not _grinder_counts(ctx, roll):
        lo, hi = GRINDER_CHATTER_COUNT_RANGE
        items = [rule(p) for p in ctx.pitches]
        if any(v == 'CONTRADICTS' for v, _, _ in items) and all(
                lo <= circ / p['pitch_m'] <= hi for p in ctx.pitches):
            ctx.grinder_chatter_not_excluded = True
            observed = '; '.join(
                f'{p["pitch_m"] * 1e3:.4g} mm at {p["exit_speed_m_s"]:.4g} m/s ({note}; '
                f'implied {circ / p["pitch_m"]:.4g} marks per circumference)'
                for p, (_, _, note) in zip(ctx.pitches, items))
            return _ev(crit, observed + '. ' + GRINDER_CHATTER_NOTE + '. '
                       + GRINDER_TEST_SENTENCE, expected, 'NEUTRAL')
    e = _per_pitch(ctx, crit, expected, rule)
    if ctx.pitches and getattr(ctx, 'slip_basis', None) is not None:
        e['slip_range'] = _slip_range(
            ctx, roll, math.pi * diameter, n, ROLL_MARK_TOLERANCE,
            [_mark_fit(ctx, circ, n, p, roll) for p in ctx.pitches])
        if (e['verdict'], e['weight']) == ('SUPPORTS', SLIP_RANGE_WEIGHT):
            e['expected'] += (f'; or, with less weight, between pi*D_{label}/n and '
                              f'pi*D_{label}*(1+f)/n (the slip of a foil pass is known only as a range)')
    return e


def _fifth_marked(ctx, db):
    """The fifth-octave rule "backup roll already marked" for a backup roll of diameter
    ``db``: single source, one backup-roll mark count must explain every pitch (the integer
    with the smallest worst distance), as in _roll_mark."""
    ratios = [math.pi * db * (1 + ctx.kin_slip) / q['pitch_m'] for q in ctx.pitches]
    cands = sorted({max(1, round(x)) for x in ratios})
    n_one = min(cands, key=lambda k: (max(abs(x - k) for x in ratios), k)) if cands else 1
    # issue 100: with an untrusted slip the count may lie anywhere from zero slip to the model's
    # slip. That is a sign only while the range is shorter than the step from one count to the
    # next: at many marks per turn every spacing would lie in it.
    basis, n_range = getattr(ctx, 'slip_basis', None), None
    if basis is not None and ratios:
        ends = [sorted((x / (1 + basis['used']),
                        x / (1 + basis['used']) * (1 + basis.get('high', basis['model']))))
                for x in ratios]
        lo, hi = max(a for a, _ in ends) - 0.05, min(b for _, b in ends) + 0.05
        k = max(1, math.ceil(lo))
        if k <= hi and all(b - a + 0.1 < 1 for a, b in ends):
            n_range = k

    sharp = basis is None and all(x >= 0.95 and abs(x - n_one) <= 0.05 for x in ratios)

    def near_int(p):
        n = math.pi * db * (1 + ctx.kin_slip) / p['pitch_m']
        ok = basis is None and n >= 0.95 and abs(n - n_one) <= 0.05
        if not sharp and n_range is not None:
            return ('SUPPORTS', SLIP_RANGE_WEIGHT, f'pi*D_b*(1+f)/p = {n:.3f}; the count '
                    f'{n_range} lies between zero slip and the model slip')
        return (('SUPPORTS', 'moderate', f'pi*D_b*(1+f)/p = {n:.3f} (one count {n_one} '
                 'for all pitches)') if ok
                else ('NEUTRAL', None, f'pi*D_b*(1+f)/p = {n:.3f} (one count {n_one} for '
                      'all pitches)'))
    e = _per_pitch(ctx, 'pitch-speed law',
                   'FIXED_FREQUENCY, or SPEED_INDEPENDENT_PITCH with pi*D_b*(1+f)/p '
                   'within 0.05 of an integer (backup roll already marked)', near_int)
    e['observed'] = f'SPEED_INDEPENDENT_PITCH (exponent {ctx.slope:.3f}); ' + e['observed']
    return e


# SPEC30 package 9: the order in which the mark-count evidence of two rolls ranks (the better
# roll of a pair that differs is kept; tie: the smaller worst mismatch, with an untrusted slip the
# least slip needed, then the top roll)
VERDICT_RANK = {'SUPPORTS': 0, 'NEUTRAL': 1, 'NOT_OBSERVED': 2, 'CONTRADICTS': 3}


def _h_roll(ctx, which):
    """The work- or backup-roll mark rules (SPEC30 package 9: with a roll set whose two rolls
    of the pair differ, each roll is tested and the roll whose mark-count evidence ranks better
    is kept; its criterion names the roll and the prediction gains ``per_roll`` and
    ``roll_used``). Without a roll set, or with an equal pair, today's rule."""
    work = which == 'work'
    pair = roll_pairs(ctx.case)['work' if work else 'backup']
    if pair is None:
        return _h_roll_one(ctx, which, ctx.dw if work else ctx.db)
    flag0 = getattr(ctx, 'grinder_chatter_not_excluded', False)
    rows = []
    for i, (name, d) in enumerate(pair):
        ctx.grinder_chatter_not_excluded = flag0
        ev, pred = _h_roll_one(ctx, which, d)
        worst = pred.get('mark_count_worst_relative_mismatch')
        sr = ev[1].get('slip_range')        # an untrusted slip: the roll that needs least slip
        rows.append((VERDICT_RANK[ev[1]['verdict']],
                     9.0 if worst is None else worst if sr is None else
                     _slip_needed(sr['pitch_zero_slip_m'],
                                  [o['pitch_m'] for o in sr['observations']]), i, name,
                     d, ev, pred, ctx.grinder_chatter_not_excluded))
    best = min(rows, key=lambda r: r[:3])
    _, _, _, name, d, ev, pred, flag = best
    ctx.grinder_chatter_not_excluded = flag
    kind = 'work' if work else 'backup'
    ev[1]['criterion'] += f' (the {name} {kind} roll, D {d:g} m)'
    pred = dict(pred, roll_used=name,
                per_roll=[{'roll': r[3], 'diameter_m': r[4], 'verdict': r[5][1]['verdict'],
                           'worst_relative_mismatch': (r[6].get(
                               'mark_count_worst_relative_mismatch')),
                           **({'fit': r[5][1]['slip_range']['fit']}
                              if 'slip_range' in r[5][1] else {})} for r in rows])
    return ev, pred


def _h_roll_one(ctx, which, d):
    o = ctx.obs
    work = which == 'work'
    ev = [_law_ev(ctx, {'SPEED_INDEPENDENT_PITCH': 'strong'}, {'FIXED_FREQUENCY': 'strong'},
                  'SPEED_INDEPENDENT_PITCH'),
          _roll_mark(ctx, d, 'work_roll' if work else 'backup_roll', 'w' if work else 'b')]
    own = o['disappears_after_work_roll_change' if work else
            'disappears_after_backup_roll_change']
    name = 'work-roll change' if work else 'backup-roll change'
    ev.append(_ev(name, 'not observed' if own is None else str(own).lower(), 'disappears',
                  'NOT_OBSERVED' if own is None else ('SUPPORTS' if own else 'CONTRADICTS'),
                  None if own is None else 'strong'))
    if not work:
        wr = o['disappears_after_work_roll_change']
        ev.append(_ev('work-roll change', 'not observed' if wr is None else str(wr).lower(),
                      'persists', 'NOT_OBSERVED' if wr is None else
                      ('CONTRADICTS' if wr else 'NEUTRAL'), 'strong' if wr else None))
    ev.append(_faces(ctx, both=('CONTRADICTS', 'weak', 'one'), one=('SUPPORTS', 'moderate',
                                                                     'one')))
    ori = o['orientation']
    ev.append(_ev('orientation', 'not observed' if ori is None else ori, 'not longitudinal',
                  'NOT_OBSERVED' if ori is None else
                  ('CONTRADICTS' if ori == 'longitudinal' else 'NEUTRAL'),
                  'strong' if ori == 'longitudinal' else None))
    n, worst, how, _ = _mark_count(ctx, d, 'work_roll' if work else 'backup_roll')
    pred = {'roll_diameter_m': d, 'pitch_one_mark_m': math.pi * d * (1 + ctx.kin_slip),
            'pitch_two_marks_m': math.pi * d * (1 + ctx.kin_slip) / 2,
            'forward_slip_fraction_used': ctx.kin_slip}
    if n is not None:     # keys only with pitches
        pred.update(mark_count_used=n, mark_count_worst_relative_mismatch=worst,
                    mark_count_basis=how)
        pred['grinder_pitch_check'] = grinder_pitch_check(
            ctx, d, 'work_roll' if work else 'backup_roll')     # SPEC20 part 2
    return ev, pred


def _h_order(ctx):
    o = ctx.obs
    k = ctx.case['kinematics']
    ev = [_law_ev(ctx, {'SPEED_INDEPENDENT_PITCH': 'strong'}, {'FIXED_FREQUENCY': 'strong'},
                  'SPEED_INDEPENDENT_PITCH')]
    cands = [e for e in ctx.catalogue if e['source_group'] in ('gear_mesh', 'bearing')
             or e['id'] == 'work_roll_2x']
    best = None
    crit = 'best gear / bearing / spindle source match'
    # the spindle / coupling candidate (work_roll_2x) follows from the work-roll diameter and
    # speed, so it is matched even without gear or bearing geometry; the missing geometry
    # only qualifies the absence of a gear / bearing match
    no_geometry = not k['gear_meshes'] and not k['bearings']
    if not ctx.pitches and ctx.obs['measured_vibration_hz'] is None:
        ev.append(_ev(crit, 'no pitch or vibration frequency observed', 'match within 5 %',
                      'NOT_OBSERVED'))
    elif not cands:
        ev.append(_ev(crit, 'no drive/bearing geometry supplied', 'match within 5 %',
                      'NOT_OBSERVED', basis='input'))
    else:
        scored, basis = [], getattr(ctx, 'slip_basis', None)
        for e in cands:
            mis = [abs(e['strip_pitch_m'] - p['pitch_m']) / p['pitch_m'] for p in ctx.pitches]
            fm = ctx.obs['measured_vibration_hz']
            if fm is not None:
                mis.append(abs(e['frequency_hz'] - fm) / fm)
            fits = [bs.spacing_fit(e, _slip_of(ctx), p['pitch_m'], ORDER_TOLERANCE)
                    for p in ctx.pitches]
            if fm is not None:          # the vibration as the spacing it leaves at this speed
                fits.append(bs.spacing_fit(e, _slip_of(ctx), ctx.u_op / fm, ORDER_TOLERANCE))
            ranged = basis is not None and all(f['fit'] != bs.FIT_NONE for f in fits)
            # with an untrusted slip: nearest to the range, then the least slip needed
            seen = [p['pitch_m'] for p in ctx.pitches] + ([] if fm is None else [ctx.u_op / fm])
            key = (max(mis),) if basis is None else (
                max(f['deviation'] for f in fits),
                _slip_needed(e['strip_pitch_m'] / (1 + basis['used']), seen))
            scored.append((key, max(mis), e['id'], e, ranged, fits))
        scored.sort(key=lambda t: (t[0], t[2]))
        _, mis, _, e, ranged, fits = scored[0]
        matched = mis <= ORDER_TOLERANCE if basis is None else ranged
        best = {'id': e['id'], 'description': e['description'],
                'order_of_work_roll_rotation': e['order_of_work_roll_rotation'],
                'strip_pitch_m': e['strip_pitch_m'], 'frequency_at_operating_speed_hz':
                e['frequency_hz'], 'worst_relative_mismatch': mis}
        txt = (f'{e["id"]} (order {e["order_of_work_roll_rotation"]:.4g}, pitch '
               f'{e["strip_pitch_m"] * 1e3:.4g} mm, {e["frequency_hz"]:.4g} Hz at u_op), '
               f'mismatch {mis:.2%}')
        if matched:
            if no_geometry:
                txt += ('; no drive/bearing geometry supplied, so only the spindle / coupling '
                        'candidate was checked')
            if ranged:
                txt += '; between zero slip and the model slip'
                ev.append(_ev(crit, txt, 'match within 5 %; or, with less weight, between zero '
                              'slip and the slip of the foil model (not reliable)', 'SUPPORTS',
                              SLIP_RANGE_WEIGHT))
            else:
                ev.append(_ev(crit, txt, 'match within 5 %', 'SUPPORTS', 'strong'))
        elif no_geometry:
            ev.append(_ev(crit, 'no drive/bearing geometry supplied (no gear / bearing match '
                          'assessable); spindle / coupling candidate ' + txt,
                          'match within 5 %', 'NOT_OBSERVED', basis='input'))
        else:
            ev.append(_ev(crit, txt, 'match within 5 %', 'CONTRADICTS', 'weak'))
        if basis is not None:
            ev[-1]['slip_range'] = _slip_range(
                ctx, e['id'], e['strip_pitch_m'] / (1 + basis['used']), 1, ORDER_TOLERANCE, fits,
                fm)
    wr, br = o['disappears_after_work_roll_change'], o['disappears_after_backup_roll_change']
    if wr is None and br is None:
        ev.append(_ev('roll-change test', 'not observed', 'persists after both',
                      'NOT_OBSERVED'))
    elif wr is False and br is False:
        ev.append(_ev('roll-change test', 'persists after work- and backup-roll change',
                      'persists after both', 'SUPPORTS', 'weak'))
    else:
        ev.append(_ev('roll-change test', f'work-roll change: {wr}; backup-roll change: {br}',
                      'persists after both', 'NEUTRAL'))
    ev.append(_faces(ctx, both=('SUPPORTS', 'weak', 'both')))
    ori = o['orientation']
    ev.append(_ev('orientation', 'not observed' if ori is None else ori, 'not longitudinal',
                  'NOT_OBSERVED' if ori is None else
                  ('CONTRADICTS' if ori == 'longitudinal' else 'NEUTRAL'),
                  'strong' if ori == 'longitudinal' else None))
    pred = {'best_match': best, 'candidate_count': len(cands),
            'candidates': [{'id': e['id'], 'strip_pitch_m': e['strip_pitch_m'],
                            'frequency_at_operating_speed_hz': e['frequency_hz']}
                           for e in sorted(cands, key=lambda e: e['id'])]}
    return ev, pred


def _one_roll_turn(ctx):
    """The roll of the gap ('work roll' or 'backup roll') whose ONE turn explains every measured
    spacing, else None (council review of 2026-12-29, finding 4). The same rule as the roll-mark
    causes use, so an untrusted slip counts from zero to the model's slip."""
    if not ctx.pitches:
        return None
    pairs = roll_pairs(ctx.case)
    for kind, group, d in (('work', 'work_roll', ctx.dw), ('backup', 'backup_roll', ctx.db)):
        for diameter in ([d] if pairs[kind] is None else [x for _, x in pairs[kind]]):
            circ = math.pi * diameter * (1 + ctx.kin_slip)
            if all(_mark_fit(ctx, circ, 1, p, group)['fit'] != bs.FIT_NONE
                   for p in ctx.pitches):
                return f'{kind} roll'
    return None


def _h_torsional(ctx):
    o = ctx.obs
    modes = [m['frequency_hz'] for m in ctx.drive_modes]
    # a mark once per turn of a roll passes at a few to some tens of Hz at every mill speed: the
    # generic band and the generic spacing then say nothing about the drive
    turn = None if modes else _one_roll_turn(ctx)
    if modes:
        # SPEC6 6.2: computed torsional modes replace the generic 5-30 Hz band
        top = max(TORSIONAL_GENERIC_BAND_HZ[1] * 2, 1.5 * max(modes))

        # single source: one torsional mode (the best single fit to every observed frequency,
        # as in the strip map) must explain all observations
        one = (min(modes, key=lambda m: (max(abs(fo - m) / m for _, fo in ctx.freqs), m))
               if ctx.freqs else None)

        def rule(f):
            if one is not None and abs(f - one) <= 0.15 * one:
                return ('SUPPORTS', 'strong')
            if f > top:
                return ('CONTRADICTS', 'strong')
            return ('NEUTRAL', None)
        expected = (f'within +-15 % of one torsional mode, the same for every observation '
                    f'({", ".join(f"{m:.4g}" for m in modes)} Hz'
                    + (f'; best single fit {one:.4g} Hz' if one is not None else '')
                    + f'); above {top:.4g} Hz contradicts')
    else:
        def rule(f):
            if 5 <= f <= 30:
                return ('SUPPORTS', 'strong') if turn is None else ('NEUTRAL', None)
            if f > 60:
                return ('CONTRADICTS', 'strong')
            return ('NEUTRAL', None)
        expected = '5-30 Hz; above 60 Hz contradicts'
        if turn is not None:
            expected += f' (not counted: the spacing is one turn of the {turn})'
    ev = [_per_freq(ctx, 'observed frequency u/p', expected, rule),
          _per_pitch(ctx, 'pitch 0.1-3 m', '0.1-3 m',
                     lambda p: ('SUPPORTS', 'weak', '') if 0.1 <= p['pitch_m'] <= 3
                     and turn is None else ('NEUTRAL', None, '')),
          _law_ev(ctx, {'FIXED_FREQUENCY': 'moderate'},
                  {'SPEED_INDEPENDENT_PITCH': 'moderate'})]
    ori = o['orientation']
    ev.append(_ev('orientation', 'not observed' if ori is None else ori, 'not longitudinal',
                  'NOT_OBSERVED' if ori is None else
                  ('CONTRADICTS' if ori == 'longitudinal' else 'NEUTRAL'),
                  'strong' if ori == 'longitudinal' else None))
    pred = {'pitch_range_at_operating_speed_m': [ctx.u_op / 30, ctx.u_op / 5]}
    if modes:
        pred = {'torsional_modes_hz': modes,
                'pitch_at_operating_speed_m': [ctx.u_op / m for m in modes]}
    return ev, pred


def _h_coil(ctx):
    o = ctx.obs
    k = ctx.case['kinematics']
    p = ctx.case['pass']
    targets = []
    if k['exit_coil_diameter_m'] is not None:
        targets.append(('exit coil', math.pi * k['exit_coil_diameter_m']))
    if k['entry_coil_diameter_m'] is not None:
        targets.append(('entry coil', math.pi * k['entry_coil_diameter_m'] *
                        p['entry_thickness_m'] / p['exit_thickness_m']))
    crit = 'pitch = pi*D_exit_coil or pi*D_entry_coil*h0/h1'
    if not targets:
        ev = [_ev(crit, 'coil diameters not supplied', 'within 10 %', 'NOT_OBSERVED',
                  basis='input')]
    else:
        # review finding: one coil must explain every pitch. The coil that fits all the
        # observations best (smallest worst mismatch) is chosen first and every pitch is judged
        # against it; before, each pitch took its own nearest coil, so mixed sources could all
        # 'match'. The entry-coil pitch uses the case pass's h0/h1: the pitch observations are
        # assumed to be taken on the case pass's exit strip.
        if ctx.pitches:
            worst = sorted((max(abs(t - pp['pitch_m']) / pp['pitch_m'] for pp in ctx.pitches),
                            name) for name, t in targets)
            matched, matched_mis = worst[0][1], worst[0][0]
            chosen = [(n, t) for n, t in targets if n == matched]
        else:
            chosen = targets
        mixed = len({min(targets, key=lambda t: abs(t[1] - pp['pitch_m']))[0]
                     for pp in ctx.pitches}) > 1

        def rule(pp):
            name, t = min(chosen, key=lambda t: abs(t[1] - pp['pitch_m']))
            mis = abs(t - pp['pitch_m']) / pp['pitch_m']
            note = f'{name} pitch {t:.4g} m, mismatch {mis:.1%}'
            if mixed:
                note += (f'; the same coil ({name}, the best single fit) is applied to every '
                         'pitch')
            return (('SUPPORTS', 'strong', note) if mis <= 0.10 else
                    ('CONTRADICTS', 'weak', note))
        ev = [_per_pitch(ctx, crit, 'within 10 % (no match: CONTRADICTS weak, filled rule)',
                         rule)]
    fs = o['first_seen']
    ev.append(_ev('first seen', 'not observed' if fs is None else fs, 'incoming_strip',
                  'NOT_OBSERVED' if fs is None else
                  ('SUPPORTS' if fs == 'incoming_strip' else 'NEUTRAL'),
                  'weak' if fs == 'incoming_strip' else None))
    ev.append(_law_ev(ctx, {}, {'FIXED_FREQUENCY': 'moderate'}, 'drifting / speed independent'))
    pred = {'coil_pitches_m': {n: t for n, t in targets}}
    if targets and ctx.pitches:
        pred.update(matched_coil=matched, matched_coil_worst_relative_mismatch=matched_mis)
    return ev, pred


# how the statuses beside the Al-Mg rule score: each named, none by its first letters
LUDERS_EVIDENCE = {
    'SUSCEPTIBLE_MEASURED': ('SUPPORTS', 'moderate'),
    'POSSIBLE_VERY_FINE_GRAIN': ('SUPPORTS', 'weak'),
    'UNLIKELY_FINE_GRAIN_SOURCES_DISAGREE': ('CONTRADICTS', 'weak'),
    'UNLIKELY_GRAIN_SIZE_NOT_ENTERED': ('CONTRADICTS', 'weak'),
    'UNLIKELY_SOME_MAGNESIUM': ('CONTRADICTS', 'weak'),
    'INDETERMINATE_PARTLY_ANNEALED': ('NEUTRAL', None),
    'INDETERMINATE_LACQUER_CURED': ('NEUTRAL', None),
}
# what the item shows in place of the status: marks made in a pass of strip that is heated only
# after it, and annealed strip outside 5xxx ruled out by its grain size
LUDERS_NOT_IN_THIS_PASS = 'NOT_APPLICABLE_IN_THIS_PASS'
LUDERS_COARSE_GRAIN = 'NOT_SUSCEPTIBLE_COARSE_GRAIN'


def _h_yield(ctx):
    o = ctx.obs
    scr = ctx.screens
    sus = scr['luders_susceptibility']['status']
    state = bs.temper_state(scr['luders_susceptibility'].get('temper'))
    if (state and sus != 'SUSCEPTIBLE_MEASURED' and o['first_seen'] == 'bite_exit'
            and ctx.reduction > bs.LUDERS_SUPPRESSING_REDUCTION):
        ev = [_ev('Lueders susceptibility', LUDERS_NOT_IN_THIS_PASS, 'SUSCEPTIBLE', 'NEUTRAL',
                  basis='input')]
    elif sus in LUDERS_EVIDENCE:
        ev = [_ev('Lueders susceptibility', sus, 'SUSCEPTIBLE', *LUDERS_EVIDENCE[sus], 'input')]
    elif sus.startswith('NOT_SUSCEPTIBLE'):
        coarse = state == 'annealed' and sus == 'NOT_SUSCEPTIBLE_ALLOY'
        ev = [_ev('Lueders susceptibility', LUDERS_COARSE_GRAIN if coarse else sus,
                  'SUSCEPTIBLE', 'CONTRADICTS', 'strong', 'input')]
    elif sus.startswith('SUSCEPTIBLE'):
        ev = [_ev('Lueders susceptibility', sus, 'SUSCEPTIBLE', 'SUPPORTS', 'moderate',
                  'input')]
    else:
        ev = [_ev('Lueders susceptibility', sus, 'SUSCEPTIBLE', 'NOT_OBSERVED', basis='input')]
    ori = o['orientation']
    if ori is None:
        ev.append(_ev('orientation', 'not observed', 'diagonal or irregular', 'NOT_OBSERVED'))
    elif ori in ('diagonal', 'irregular'):
        ev.append(_ev('orientation', ori, 'diagonal or irregular', 'SUPPORTS', 'moderate'))
    elif ori in ('chevron', 'longitudinal'):
        ev.append(_ev('orientation', ori, 'diagonal or irregular', 'CONTRADICTS', 'moderate'))
    else:
        ev.append(_ev('orientation', ori, 'diagonal or irregular', 'NEUTRAL'))
    ev.append(_law_ev(ctx, {}, {'FIXED_FREQUENCY': 'moderate',
                                'SPEED_INDEPENDENT_PITCH': 'moderate'},
                      'no regular machine-locked pitch'))
    fs = o['first_seen']
    if fs is None:
        ev.append(_ev('first seen', 'not observed', 'incoming or after bending/levelling',
                      'NOT_OBSERVED'))
    elif fs in ('incoming_strip', 'after_bending_or_levelling'):
        ev.append(_ev('first seen', fs, 'incoming or after bending/levelling', 'SUPPORTS',
                      'strong'))
    elif ctx.reduction > 0.02:
        ev.append(_ev('first seen', f'{fs} with pass reduction {ctx.reduction:.3f}',
                      'not at bite exit after more than 2 % reduction', 'CONTRADICTS', 'strong'))
    else:
        ev.append(_ev('first seen', f'{fs} with pass reduction {ctx.reduction:.3f}',
                      'incoming or after bending/levelling', 'NEUTRAL'))
    wins = [w for w in scr['bending_windows'] if w.get('status') != 'REJECTED']
    inside = [w['location'] for w in wins if w['status'] == 'IN_YIELD_POINT_WINDOW']
    if not wins:
        ev.append(_ev('deflector / coil in yield-point bending window',
                      'no deflector or coil diameters supplied', 'at least one', 'NOT_OBSERVED',
                      basis='input'))
    elif inside:
        ev.append(_ev('deflector / coil in yield-point bending window', ', '.join(inside),
                      'at least one', 'SUPPORTS', 'moderate', 'model'))
    else:
        ev.append(_ev('deflector / coil in yield-point bending window',
                      ', '.join(f'{w["location"]}: {w["status"]}' for w in wins),
                      'at least one', 'CONTRADICTS', 'weak', 'model'))
    ev.append(_worse_thin(o, 'CONTRADICTS', 'moderate'))
    pred = {'luders_susceptibility': sus,
            'bending_windows': [{'location': w['location'], 'status': w['status'],
                                 'bending_surface_strain': w.get('bending_surface_strain')}
                                for w in scr['bending_windows']],
            'pass_reduction_vs_luders': scr['pass_reduction_vs_luders']['status']}
    return ev, pred


# what the reduction is set beside for an alloy the band is not applied to (L-FRIC-11)
HERRINGBONE_NOT_COMPARED = (
    'not compared: the tool applies its band only to Al-Mg alloys with 2 % Mg or more; '
    'on foil herringbone follows the rolling oil, which this item does not judge')


def _h_herringbone(ctx):
    o = ctx.obs
    scr = ctx.screens
    ori = o['orientation']
    if ori is None:
        ev = [_ev('orientation', 'not observed', 'chevron', 'NOT_OBSERVED')]
    elif ori == 'chevron':
        ev = [_ev('orientation', ori, 'chevron', 'SUPPORTS', 'strong')]
    elif ori == 'diagonal':
        ev = [_ev('orientation', ori, 'chevron', 'SUPPORTS', 'weak')]
    elif ori == 'longitudinal':
        ev = [_ev('orientation', ori, 'chevron', 'CONTRADICTS', 'strong')]
    else:
        ev = [_ev('orientation', ori, 'chevron', 'NEUTRAL')]
    red = ctx.reduction
    # one rule with the set-up row and the pass search (``setup_check.herringbone_scope``)
    if scr['herringbone']['status'] == 'NO_COMPARISON_OTHER_ALLOY':
        ev.append(_ev('pass reduction', f'{red:.3f}', HERRINGBONE_NOT_COMPARED, 'NEUTRAL',
                      basis='input'))
    else:
        ev.append(_ev('pass reduction', f'{red:.3f}', '>= 0.40 (< 0.25 contradicts)',
                      'SUPPORTS' if red >= 0.40 else
                      ('CONTRADICTS' if red < 0.25 else 'NEUTRAL'),
                      'moderate' if (red >= 0.40 or red < 0.25) else None, 'input'))
    lc = scr['herringbone']['contact_length_m']

    def rule(p):
        r = p['pitch_m'] / lc
        if 0.5 <= r <= 2:
            return ('SUPPORTS', 'strong', f'{r:.3g} x contact length')
        if r > 5:
            return ('CONTRADICTS', 'moderate', f'{r:.3g} x contact length')
        return ('NEUTRAL', None, f'{r:.3g} x contact length')
    ev.append(_per_pitch(ctx, 'pitch vs contact length',
                         f'0.5-2 x contact length {lc * 1e3:.4g} mm (> 5 x contradicts)', rule))
    g = o['gauge_variation_detected']
    ev.append(_ev('gauge variation', 'not observed' if g is None else
                  ('detected' if g else 'not detected'), 'not detected',
                  'NOT_OBSERVED' if g is None else ('NEUTRAL' if g else 'SUPPORTS'),
                  None if (g is None or g) else 'weak'))
    reg = scr['film_regime']
    if reg is None:
        ev.append(_ev('film regime', 'no lubrication data',
                      'substantial asperity contact (oil film ÷ roughness below 1)', 'NOT_OBSERVED',
                      basis='input'))
    else:
        lam = reg['film_ratio']
        ev.append(_ev('film regime', f'oil film ÷ roughness = {lam:.3g} ({reg["regime"]})',
                      'substantial asperity contact (oil film ÷ roughness below 1)',
                      'SUPPORTS' if lam < 1 else 'NEUTRAL', 'weak' if lam < 1 else None,
                      'model'))
    pred = {'contact_length_m': lc, 'reduction_fraction': red,
            'risk_level': scr['herringbone']['risk_level'],
            'contact_length_basis': scr['herringbone']['contact_length_basis']}
    return ev, pred


def _h_skid(ctx):
    o = ctx.obs
    scr = ctx.screens
    if scr['forward_slip'] is None:
        why = ''
        if 'neutral point' in str(ctx.bite_error):  # council review, finding 10
            why = ('; the model finds no neutral point in the roll gap at these inputs, which can '
                   'mean that the rolls skid')
        ev = [_ev('forward slip', f'NOT_ASSESSABLE: {ctx.bite_error}{why}', '<= 0 or < 0.005',
                  'NEUTRAL', basis='model')]
    elif scr['forward_slip']['status'] == 'NOT_ASSESSABLE':
        ev = [_ev('forward slip', f'{ctx.slip:.4f}; not assessable: '
                  f'{scr["forward_slip"]["reason"]}', '<= 0 or < 0.005', 'NEUTRAL',
                  basis='model')]
    else:
        f = ctx.slip
        if f <= 0:
            v, w = 'SUPPORTS', 'strong'
        elif f < 0.005:
            v, w = 'SUPPORTS', 'moderate'
        elif f >= 0.02 and not getattr(ctx, 'slip_large', False):
            v, w = 'CONTRADICTS', 'moderate'
        else:               # council review, finding 10: an untrusted slip clears nothing
            v, w = 'NEUTRAL', None
        seen = f'{f:.4f}'
        if getattr(ctx, 'slip_large', False):
            seen += (' (from the foil model, larger than a producer plans with at this '
                     'thickness: not counted)')
        ev = [_ev('forward slip', seen, '<= 0 (strong), < 0.005 (moderate); >= 0.02 '
                  'contradicts', v, w, 'model')]
    reg = scr['film_regime']
    if reg is None:
        ev.append(_ev('film regime', 'no lubrication data', 'hydrodynamic (oil film ÷ roughness above 3)',
                      'NOT_OBSERVED', basis='input'))
    else:
        lam = reg['film_ratio']
        ev.append(_ev('film regime', f'oil film ÷ roughness = {lam:.3g} ({reg["regime"]})',
                      'hydrodynamic (oil film ÷ roughness above 3)', 'SUPPORTS' if lam > 3 else 'NEUTRAL',
                      'weak' if lam > 3 else None, 'model'))
    ori = o['orientation']
    if ori is None:
        ev.append(_ev('orientation', 'not observed', 'irregular', 'NOT_OBSERVED'))
    elif ori == 'irregular':
        ev.append(_ev('orientation', ori, 'irregular', 'SUPPORTS', 'weak'))
    elif ori == 'longitudinal':
        ev.append(_ev('orientation', ori, 'irregular', 'CONTRADICTS', 'strong'))
    else:
        ev.append(_ev('orientation', ori, 'irregular', 'NEUTRAL'))
    ev.append(_law_ev(ctx, {}, {'FIXED_FREQUENCY': 'weak', 'SPEED_INDEPENDENT_PITCH': 'weak'},
                      'no regular pitch law'))
    pred = {'forward_slip_fraction': ctx.slip if scr['forward_slip'] else None,
            'forward_slip_status': scr['forward_slip']['status'] if scr['forward_slip'] else None,
            'film_ratio': reg['film_ratio'] if reg else None}
    return ev, pred


_BUILDERS = {
    'third_octave_self_excited_chatter': _h_chatter,
    'fifth_octave_roll_stack_resonance': _h_fifth,
    'work_roll_borne_marks': lambda c: _h_roll(c, 'work'),
    'backup_roll_borne_marks': lambda c: _h_roll(c, 'backup'),
    'order_locked_drive_or_bearing_excitation': _h_order,
    'torsional_or_low_frequency_drive_vibration': _h_torsional,
    'coil_or_mandrel_locked_marks': _h_coil,
    'yield_point_bending_marks': _h_yield,
    'herringbone_lubricant_film_breakdown': _h_herringbone,
    'skidding_loss_of_forward_slip': _h_skid,
}


def score_evidence(evidence):
    """Tallies, score and provisional standing (before the leading rule) of one hypothesis."""
    t = {'supports': 0, 'contradicts': 0, 'neutral': 0, 'not_observed': 0,
         'support_points': 0, 'contradiction_points': 0, 'strong_contradictions': 0,
         'observation_supports': 0}
    for e in evidence:
        v = e['verdict']
        t[v.lower()] += 1
        if v == 'SUPPORTS':
            t['support_points'] += WEIGHT_POINTS_SUPPORT[e['weight']]
            if e.get('basis', 'observation') == 'observation':
                t['observation_supports'] += 1
        elif v == 'CONTRADICTS':
            t['contradiction_points'] += WEIGHT_POINTS_CONTRADICT[e['weight']]
            if e['weight'] == 'strong':
                t['strong_contradictions'] += 1
    score = t['support_points'] - t['contradiction_points']
    if t['strong_contradictions']:
        standing = 'CONTRADICTED'
    elif t['supports'] == 0 and t['contradicts'] == 0:
        standing = 'NOT_ASSESSABLE'
    elif score > 0:
        standing = 'CONSISTENT'
    else:
        standing = 'WEAKENED'
    return t, score, standing


def _marks_per_turn(h):
    """Marks per roll turn with which the mark-spacing evidence of a roll-mark cause explains
    the spacing; None where the cause has no such count or its spacing does not fit."""
    if not any(e['verdict'] == 'SUPPORTS' and e['criterion'].startswith('pitch = pi*D')
               for e in h.get('evidence') or ()):
        return None
    return (h.get('model_prediction') or {}).get('mark_count_used')


def _fewer_marks_first(hyps):
    """Issue 100 (item 14, the owner's decision): of causes with an equal score, one that
    explains the spacing with fewer marks per turn is listed first. Order only. The causes with
    a count share the places they hold in the usual order; a cause without one keeps its place.
    The first cause placed by the rule carries ``order_tie_break``."""
    groups = {}
    for i, h in enumerate(hyps):
        if _marks_per_turn(h) is not None:
            groups.setdefault((h['standing'] == 'CONTRADICTED', h['score']), []).append(i)
    for places in groups.values():
        rows = sorted((hyps[i] for i in places), key=_marks_per_turn)       # stable
        for i, h in zip(places, rows):
            hyps[i] = h
        first = rows[0]
        after = next((h for h in rows if _marks_per_turn(h) > _marks_per_turn(first)), None)
        if after is not None:
            first['order_tie_break'] = {
                'marks_per_turn': _marks_per_turn(first), 'before': after['id'],
                'before_marks_per_turn': _marks_per_turn(after)}


def rank_hypotheses(hyps):
    """Apply standings (incl. CONSISTENT_LEADING) and rank in place; returns leading ids.

    Rule change against the written spec (reported in docs/band-diagnosis.md): a hypothesis
    can only be CONSISTENT_LEADING if at least one SUPPORTS item comes from a plant
    observation. Without it, model-only evidence (e.g. the speed margin, strong support on
    its own) made the chatter hypothesis 'leading' for a case with no observation at all.

    Order: not contradicted first, the higher score first, then fewer marks per turn first
    (``_fewer_marks_first``), else by id.
    """
    alive = [h for h in hyps if h['standing'] != 'CONTRADICTED']
    top = max((h['score'] for h in alive), default=None)
    leading = []
    if top is not None and top >= 3:
        for h in alive:
            if h['score'] == top and h['tallies']['observation_supports'] > 0:
                h['standing'] = 'CONSISTENT_LEADING'
                leading.append(h['id'])
    hyps.sort(key=lambda h: (h['standing'] == 'CONTRADICTED', -h['score'], h['id']))
    _fewer_marks_first(hyps)
    for i, h in enumerate(hyps, 1):
        h['rank'] = i
    return [h['id'] for h in hyps if h['standing'] == 'CONSISTENT_LEADING']


def _failed_hypothesis(exc):
    """Evidence of a hypothesis whose evaluation raised a domain error (ValueError): one
    NEUTRAL item with the reason, so it scores 0 and is NOT_ASSESSABLE."""
    reason = f'evaluation failed: {exc}'
    return ([_ev('hypothesis evaluation', f'NOT_ASSESSABLE: {reason}', 'evaluable inputs',
                 'NEUTRAL', basis='model not assessable')],
            {'evaluation_error': str(exc)})


def _hypotheses(ctx):
    out = []
    ctx.hypothesis_failures = []
    try:
        facts, facts_error = bw.Facts(ctx.case, ctx.width, ctx.screens, ctx.process), None
    except ValueError as exc:
        # review fix: a domain error in the shared lengthwise facts fails those hypotheses
        # softly instead of aborting the diagnosis
        facts, facts_error = None, exc
    for hid, title, mech, test, levers, family in HYPOTHESES:
        try:
            if family == bw.FAMILY:
                if facts is None:
                    raise facts_error
                evidence, pred = bw.LENGTHWISE_BUILDERS[hid](facts)
            else:
                evidence, pred = _BUILDERS[hid](ctx)
        except ValueError as exc:
            evidence, pred = _failed_hypothesis(exc)
            ctx.hypothesis_failures.append({'id': hid, 'error': str(exc)})
        if getattr(ctx, 'credibility_gate_note', None):
            _gate_not_credible(evidence, ctx.credibility_gate_note)
        tallies, score, standing = score_evidence(evidence)
        h = {'id': hid, 'family': family, 'title': title, 'mechanism': mech,
             'model_prediction': pred,
             'evidence': evidence, 'tallies': tallies, 'score': score, 'standing': standing,
             'confirming_test': test, 'levers': list(levers)}
        if hid == 'third_octave_self_excited_chatter' and ctx.lever_directions:
            h['computed_lever_directions'] = [d['direction'] for d in ctx.lever_directions]
        out.append(h)
    leading = rank_hypotheses(out)
    return out, leading


def _next_measurements(hyps, obs, law, exit_thickness_m=None):
    lines = []
    for h in hyps[:3]:
        if h['confirming_test'] not in lines:
            lines.append(h['confirming_test'])
    longitudinal = obs['orientation'] == 'longitudinal'
    if law is None and not longitudinal:
        lines.append('Measure the mark pitch at two clearly different steady speeds (at least '
                     '20 % apart): this single measurement separates fixed-frequency vibration '
                     '(pitch scales with speed) from roll-, order- or coil-locked marks (pitch '
                     'constant).')
    if obs['gauge_variation_detected'] is None and not longitudinal:
        lines.append('Check the exit thickness gauge / X-ray trace for a periodic thickness '
                     'variation at the mark frequency (gauge chatter) or its absence '
                     '(fifth-octave / surface marks).')
    if obs['faces'] is None:
        lines.append('Record whether the marks appear on both strip faces or only one.')
    if (not longitudinal and (obs['disappears_after_work_roll_change'] is None
                              or obs['disappears_after_backup_roll_change'] is None)):
        lines.append('Note whether the marks disappear after a work-roll change and after a '
                     'backup-roll change (roll-change test).')
    if obs['orientation'] is None:
        lines.append('Record the mark orientation (transverse, diagonal, chevron, '
                     'longitudinal or irregular).')
    if obs['orientation'] in (None, 'longitudinal'):
        for line in bw.lengthwise_next_measurements(obs, exit_thickness_m):
            topic = bw.measurement_topic(line)
            if topic is None or not any(topic in x for x in lines):
                lines.append(line)
    out = []
    for line in lines:
        if line not in out:
            out.append(line)
    return out


def _strip_map(hyps, ctx):
    vib = ('third_octave_self_excited_chatter', 'fifth_octave_roll_stack_resonance',
           'work_roll_borne_marks', 'backup_roll_borne_marks',
           'order_locked_drive_or_bearing_excitation',
           'torsional_or_low_frequency_drive_vibration', 'coil_or_mandrel_locked_marks')
    lead = next((h for h in hyps if h['id'] in vib and h['standing'] != 'CONTRADICTED'
                 and h['score'] > 0), None)
    pitch, basis = None, None
    if lead is not None:
        pr = lead['model_prediction']
        if lead['id'] == 'third_octave_self_excited_chatter':
            pitch, basis = pr['predicted_pitch_at_operating_speed_m'], \
                'u_op / dominant frequency at the operating speed'
        elif lead['id'] == 'fifth_octave_roll_stack_resonance':
            pitch, basis = pr['pitch_at_operating_speed_m'], 'u_op / antisymmetric upper mode'
        elif lead['id'] in ('work_roll_borne_marks', 'backup_roll_borne_marks'):
            # the one mark count the hypothesis judged every pitch against (single source)
            n = pr.get('mark_count_used') or 1
            pitch = pr['pitch_one_mark_m'] / n
            basis = f'pi*D*(1+f)/{n}'
        elif lead['id'] == 'order_locked_drive_or_bearing_excitation' and pr['best_match']:
            pitch, basis = pr['best_match']['strip_pitch_m'], pr['best_match']['id']
        elif lead['id'] == 'coil_or_mandrel_locked_marks' and pr['coil_pitches_m']:
            name = pr.get('matched_coil') or sorted(pr['coil_pitches_m'])[0]
            pitch, basis = pr['coil_pitches_m'][name], name
        elif (lead['id'] == 'torsional_or_low_frequency_drive_vibration'
              and pr.get('torsional_modes_hz')):
            # SPEC9 9.5: the computed torsional mode matching the observed frequencies best
            # (smallest worst relative mismatch), else the lowest mode; pitch = u_op / f
            modes = pr['torsional_modes_hz']
            if ctx.freqs:
                f = min(modes, key=lambda m: (max(abs(fo - m) / m for _, fo in ctx.freqs), m))
                how = 'best-matching computed torsional mode'
            else:
                f, how = min(modes), 'lowest computed torsional mode (no observed frequency)'
            pitch = ctx.u_op / f
            basis = f'u_op / {how} ({f:.4g} Hz)'
    observed = None
    if ctx.pitches:
        near = min(ctx.pitches, key=lambda p: (abs(p['exit_speed_m_s'] - ctx.u_op),
                                                p['exit_speed_m_s']))
        observed = near['pitch_m']
    longest = max([v for v in (pitch, observed) if v] or [0.0])
    length = 1.0 if longest <= 0.25 else float(math.ceil(4 * longest))
    return {'hypothesis_id': lead['id'] if lead else None, 'predicted_pitch_m': pitch,
            'predicted_pitch_basis': basis, 'observed_pitch_m': observed,
            'observed_at_exit_speed_m_s': (min(ctx.pitches, key=lambda p: (
                abs(p['exit_speed_m_s'] - ctx.u_op), p['exit_speed_m_s']))['exit_speed_m_s']
                if ctx.pitches else None),
            'strip_length_m': length}


# ============================================================================= main entry
def _process_inputs(eff, cache, flags, supplied=None):
    """Flow stress and friction from the process models (before the bite is derived).

    When ``use_computed_*`` is set the computed value replaces the supplied one in the
    effective case (pass and every schedule pass), and so in every downstream section.
    """
    out = {'flow_stress': None, 'friction': None, 'heating': None, 'friction_speed_curve': None}
    if eff['hardening'] is not None:
        try:
            fs = bp.flow_stress_section(eff, eff['hardening'])
            if eff['hardening']['use_computed_flow_stress']:
                bp.apply_flow_stress(eff, fs)
                flags.append('FLOW_STRESS_FROM_HARDENING_LAW')
                if bp.RATE_FACTOR_APPLIED_FLAG in fs['flags']:       # SPEC18 package 8
                    flags.append(bp.RATE_FACTOR_APPLIED_FLAG)
            else:
                for r in fs['passes']:
                    r['used_mean_flow_stress_pa'] = r['supplied_mean_flow_stress_pa']
            out['flow_stress'] = fs
        except ValueError as exc:
            out['flow_stress'] = bp.failed('process.flow_stress', exc)
    for label, src in bp.pass_rows(eff):          # SPEC26: a row the law was to fill
        if src['mean_flow_stress_pa'] is None:
            raise ValueError(f'route pass "{label}" has no flow stress: the hardening law did '
                             'not fill it (see process.flow_stress); enter the flow stress of '
                             'this pass')
    law = eff['hardening'] is not None and eff['hardening']['use_computed_flow_stress']
    if not law and any(r.get(bp.ESTIMATE_MARKER) for r in eff['schedule']):
        flags.append(bp.ROUTE_FLOW_STRESS_ESTIMATED_FLAG)   # SPEC26 A3 (b): only when entered
    route = bp.route_friction(eff, cache, flags)  # SPEC26: before the friction section
    if eff['tribology'] is not None:
        try:
            fr = bp.friction_section(eff, eff['tribology'], cache, supplied)
            if eff['tribology']['use_computed_friction']:
                bp.apply_friction(eff, fr)
                flags.append('FRICTION_FROM_PLACEHOLDER_CLOSURE')
            else:
                for r in [fr['operating']] + fr['schedule']:
                    r['used_friction_coefficient'] = r['supplied_friction_coefficient']
            out['friction'] = fr
        except ValueError as exc:
            out['friction'] = bp.failed('process.friction', exc)
    if route is not None:                         # key only with a logged force (R5)
        out['route_friction'] = bp.route_friction_finish(route, eff, out['friction'])
    return out


FOIL_GAUGE_M = bw.FOIL_GAUGE_M
CLOSED_GAP_FLAG = 'CLOSED_GAP_ROLLING_LIKELY_ROLL_KISSING_NOT_MODELLED'
DOUBLED_FLAG = 'DOUBLED_FINAL_PASS_NOT_MODELLED'
CLOSED_GAP_ONSET_RANGE_M = (50e-6, 200e-6)
CLOSED_GAP_SOURCES = (
    {'source': 'S8 Mysteel foil-rolling reference', 'tag': 'V',
     'onset_exit_gauge_m': [100e-6, 200e-6], 'text': 'rolls touch outside the strip at 0.1-0.2 mm'},
    {'source': 'S16 Publitec, The engineering design of rolling mill', 'tag': 'V',
     'onset_exit_gauge_m': [50e-6, 100e-6], 'text': 'below 100 um, about 80 um; force '
                                                     'ineffective for gauge below 50 um'},
    {'source': 'S17 Jiangsu Huafeng foil flatness note', 'tag': 'V',
     'onset_exit_gauge_m': [None, 50e-6], 'text': 'below 50 um'})
FOIL_LOAD_RANGE_N_M = (0.9e6, 2.3e6)    # [V S3, S4; kN/mm conversion D]
FOIL_SOURCES = (
    '[S3] alfoilworld.com battery-foil rolling procedure (passes, tensions, speeds, load).',
    '[S4] alfoilworld.com 1235D procedure (passes, roughness, oil, H18 UTS).',
    '[S5] SMM / Shenhuo battery-foil quality note (tension lines, ridge marks, offline sag).',
    '[S8] Mysteel foil-rolling reference (closed gap 0.1-0.2 mm, roll sizes).',
    '[S11] Sutcliffe & Montmitonnet 2001, Rev. Metall. (film ratio 1.76 -> 0.22).',
    '[S16] Publitec, The engineering design of rolling mill (closed gap ~80 um).',
    '[S17] Jiangsu Huafeng foil flatness note (closed gap < 50 um, online vs offline).',
    '[S25] foil defect compilation (hot spot, creasing, mill lines).',
    '[S26] EAFA, Surface Characteristics of Aluminium Foil (2020).',
    '[S27] CNFA foil rolling research note (wrinkle rule, tension lines).',
    '[S28] patent text on battery-foil tension lines.')
BITE_RELIABILITY = {
    'hitchcock': 'Slab model with circular (Hitchcock) flattening: not valid toward foil gauge '
                 '(flag THIN_GAUGE_BELOW_REVIEWED_SLAB_DOMAIN); force, slip and sensitivities '
                 'are indicative only and assume an open roll gap.',
    'experimental_mattress': 'EXPERIMENTAL elastic-foundation (mattress) foil model with a '
                             'foundation modulus from a memory formula and no elastic strip '
                             'zones (a large forward slip); not validated; it '
                             'models the contact on the strip only, not the load the rolls '
                             'carry outside the strip in closed gap.',
    'reduced_half_space': 'REDUCED half-space foil model (halfspace_bite): rolls as elastic '
                          'half-spaces, no longitudinal elastic strain of strip or roll; its '
                          'load depends on how the bite ends are closed; not validated; it '
                          'models the contact on the strip only, not the load the rolls carry '
                          'outside the strip in closed gap.',
    'supplied': 'Supplied bite sensitivities, not verified by the tool.',
    None: 'No bite: chatter, levers, gauge control, forward slip and the derived shape chain '
          'are not assessable.'}


def _largest_model_band(width):
    """(largest linear-feedback |I| of a model band, where) from the width section, or None."""
    best = None
    if not isinstance(width, dict):
        return None
    st = (width.get('shape') or {}).get('steady')
    if isinstance(st, dict) and st.get('status') not in ('FAILED', 'NOT_ASSESSABLE'):
        v = st.get('linear_feedback_peak_i_units', st.get('feedback_peak_i_units'))
        if _is_num(v):
            best = (abs(v), 'steady stripes (linear exit-tension feedback)')
    te = width.get('thermal_events')
    for e in (te.get('events') or []) if isinstance(te, dict) else []:
        ps = e.get('peak_shape')
        v = ps.get('linear_feedback_peak_i_units') if isinstance(ps, dict) else None
        if _is_num(v) and (best is None or abs(v) > best[0]):
            best = (abs(v), f'event {e.get("label")} at its peak (linear exit-tension feedback)')
    return best


def _chain_passes(eff, cache, bite, result):
    """Schedule rows for the pass chain of SPEC19 package 14 (bites from the engine cache:
    the schedule sweep has already derived them)."""
    onsets = {r.get('label'): r.get('onset_frequency_hz')
              for r in (result.get('schedule_sweep') or {}).get('rows') or []}
    out = []
    for row in eff['schedule']:
        cp = {'label': row['label'], 'entry_thickness_m': row['entry_thickness_m'],
              'exit_thickness_m': row['exit_thickness_m'], 'exit_speed_m_s': row['exit_speed_m_s'],
              'onset_frequency_hz': onsets.get(row['label'])}
        try:
            cp['bite'] = _case_bite(eff, cache, bite, _bite_pass(eff, row), row)
        except ValueError as exc:
            cp['bite'], cp['reason'] = None, f'no bite: {exc}'
        out.append(cp)
    return out


def thin_fallback_not_used(eff, result, bite):
    """{label: reason} of the passes (the case pass as 'case pass', and schedule rows) whose
    roll gap is a not-credible thin fallback (``thin_gauge.fallback_not_used``); empty when
    none (every committed result)."""
    option = eff['model_options']['bite_model']
    out = {}
    width = eff['pass']['width_m']
    if bite is not None and thin_gauge.fallback_not_used(
            option, bw.bite_model_name(bite), eff['pass']['exit_thickness_m'], bite.flags,
            bite.separating_force_n / width):
        out['case pass'] = thin_gauge.FALLBACK_NOT_USED_REASON
    for row in (result.get('schedule_sweep') or {}).get('rows') or []:
        if thin_gauge.fallback_not_used(option, row.get('bite_model'), row['exit_thickness_m'],
                                        row.get('bite_flags'),
                                        row.get('separating_force_per_width_n_m')):
            out[row['label']] = thin_gauge.FALLBACK_NOT_USED_REASON
    return out


def _mill_pass_states(eff, result, bite, bite_error, cache, not_used=None):
    """[(label, src, nominal state or None, bite model name, reason)] for the case pass and every
    schedule pass: the state of the model the engine used for that pass (the operating bite;
    the schedule-sweep row's model), read with ``_BiteCache.state`` (solves, no derivation)."""
    not_used = not_used or {}

    def one(label, src, model, reason):
        if label in not_used:       # SPEC29 package 11 (ruling B): shown, not used
            return label, src, None, model, not_used[label]
        if model is None:
            return label, src, None, None, reason or 'no roll-gap result'
        if model == 'supplied':
            return (label, src, None, model, 'the roll-gap values were supplied from outside '
                    'and a supplied roll gap carries no torque')
        try:
            st = cache.state(bp.bite_pass(eff, src), mill_limits.STATE_MODEL[model])
        except ValueError as exc:
            return label, src, None, model, str(exc)
        return label, src, st, model, None
    out = [one('case pass', eff['pass'], bw.bite_model_name(bite), bite_error)]
    rows = (result.get('schedule_sweep') or {}).get('rows') or []
    for src, row in zip(eff['schedule'], rows):
        out.append(one(src['label'], src, row.get('bite_model'), row.get('rejected')))
    return out


def _mill_limits(eff, result, bite, bite_error, cache, not_used=None):
    if eff.get('mill_limits') is None:
        return bp.not_supplied('mill_limits is null or absent')
    try:
        states = _mill_pass_states(eff, result, bite, bite_error, cache, not_used)
        heat = ((result.get('process') or {}).get('heating')
                if isinstance(result.get('process'), dict) else None)
        rows = {}
        if isinstance(heat, dict) and 'operating' in heat:
            rows = {x.get('label'): x for x in [heat['operating']] + list(heat.get('schedule')
                                                                            or [])
                    if isinstance(x, dict)}
        stack = (result.get('width') or {}).get('roll_stack') if isinstance(
            result.get('width'), dict) else None
        stack_rows = (band_roll_stack.mill_limit_rows(stack) if isinstance(stack, dict)
                      and stack.get('status') == band_roll_stack.STATUS else None)
        return mill_limits.section(eff, states, rows, stack_rows)
    except bp.SECTION_ERRORS as exc:
        return bp.failed('mill_limits', exc)


def _recipe_checks(eff, result):
    """SPEC23 package 10: the two recipe rules (look-ups against published limits; after
    thermal_check and width.coil_temperature; evidence-neutral)."""
    if eff.get('recipe_checks') is None:
        return bp.not_supplied('recipe_checks is null or absent')
    try:
        return recipe_rules.section(eff, result)
    except bp.SECTION_ERRORS as exc:
        return bp.failed('recipe_checks', exc)


def _recipe_proposal(case):
    """SPEC27 package 3: (effective case, proposed) of a ``propose`` run. The search runs once
    on the case as the engine would use it (a copy with the process inputs applied when they
    change the flow stress or friction, ``recipe_search.needs_processing``); when it proposes,
    the proposed passes are the route of the effective case (``recipe_search.proposed_case``),
    checked by the set-up check like an entered route. An error is the recipe block's FAILED
    status and the route you entered is checked (L6); ``case`` is never changed (R6)."""
    from . import recipe_search
    try:
        work, rf = copy.deepcopy(case), None
        if recipe_search.needs_processing(case):
            rf = _process_inputs(work, _BiteCache(work), [], _supplied_bite(work)).get(
                'route_friction')
        eff, _ = recipe_search.prepare(case, work, rf)
    except bp.SECTION_ERRORS as exc:
        return recipe_search.failed_pre(case, exc), False
    return eff, eff['setup_check']['recipe'][recipe_search.PRE_KEY]['checked']


def _setup_check(eff, result, gauge_forces=None, back_out=None):
    """SPEC24 package 4: the reject table per pass from the results above (after the
    credibility marks; reads result sections only; evidence-neutral). An error is the section's
    FAILED status, never an aborted diagnosis (L6). ``gauge_forces`` (package 6): a callable
    giving the force derivatives of the pass under study (``_gauge_forces``); ``back_out``
    (SPEC26 package 2): the back-out of a logged force on this run's bite cache."""
    if eff.get('setup_check') is None:
        return bp.not_supplied('setup_check is null or absent')
    try:
        # the back-out only where a pass carries a logged force (the call is otherwise as
        # before SPEC26)
        kw = ({'back_out': back_out} if back_out is not None
              and (result.get('process') or {}).get('route_friction') is not None else {})
        return setup_check.section(eff, result, gauge_forces=gauge_forces, **kw)
    except bp.SECTION_ERRORS as exc:
        out = bp.failed('setup_check', exc)
        if eff['setup_check'].get('along_coil') is not None:
            # SPEC25 package 2: the coil timeline needs only the case and the route; a fault
            # of the table does not take it down (L6, both ways)
            out['along_coil'] = setup_check.along_coil_block(eff)
        if (eff['setup_check'].get('recipe') or {}).get('_proposal') is not None:
            # SPEC27 package 3: a propose run keeps its search when the table fails (L6)
            # (package 4: its record reads the along-coil block formed above)
            out['recipe'] = setup_check.recipe_block(eff, result, None, None, None,
                                                     out.get('along_coil'))
        return out


def _route_friction_roll_contact(eff, result, back_out):
    """SPEC26 package 2: the roll contact of every backed-out friction in
    ``process.route_friction``, so that each text naming a pass's friction carries the same
    condition. With the set-up check computed: each checked pass's ``friction_source`` (from
    its own state) is copied to the rows of that pass (its label; for the pass under study also
    the row of the pass under study). A row of the pass under study left without one (the
    causes path, a set-up check that failed or a route without the pass under study) reads the
    main result's roll stack (section 0 item 5:
    the causes path computes the roll stack for the pass under study only); every other row
    keeps ``NOT_COMPUTED_FOR_THIS_PASS`` and L25's sentence. The words are rebuilt."""
    rf = (result.get('process') or {}).get('route_friction')
    if not isinstance(rf, dict) or not rf.get('rows'):
        return
    sc = result.get('setup_check') or {}
    # keyed by pass identity (``row_index``; 0 the record of the pass under study), never by
    # label: a schedule row may be labelled 'case pass' too
    done = {}
    for p in sc.get('passes') if isinstance(sc.get('passes'), list) else []:
        fs = p.get('friction_source') or {}
        if 'roll_contact' in fs:
            done[p['row_index']] = fs['roll_contact']
            if p.get('is_case_pass'):
                done.setdefault(0, fs['roll_contact'])
    for i, r in setup_check.route_friction_rows(result, eff).items():
        if r['friction_source'] != 'backed_out_of_logged_force':
            continue
        if i not in done and r['is_case_pass']:
            src = eff['pass'] if i == 0 else eff['schedule'][i - 1]
            done[i] = setup_check.roll_contact(
                result, '', r['friction_used'], r['measured']['measured_roll_force_n'],
                lambda f, src=src, m=r['back_out'].get('state_model'): back_out(src, f, m))
        if i in done:
            r['roll_contact'] = copy.deepcopy(done[i])
            r['words'] = bp.route_friction_words(r)


GAUGE_FORCES_STATUSES = ('COMPUTED', 'NOT_ASSESSABLE', 'FAILED')


def _gauge_forces(eff, result, bite, bite_error, stand, local_sens, trib):
    """SPEC24 package 6: the force derivatives of the pass under study for the set-up check's
    gauge budget, formed as ``_foil_gauge_control`` forms them (the bite's own thickness and
    tension derivatives; friction and flow stress by ``local_sens``, in the friction screen's
    own cache, so no other section and no derivation count changes), with the stand's mill
    modulus, the friction closure's mean speed slope and the strain-rate sensitivity (for the
    speed elasticity). Computed after every other section; read only by ``setup_check``."""
    if bite is None:
        return {'status': 'NOT_ASSESSABLE', 'reason': f'no roll-gap result for the pass '
                                                      f'({bite_error})'}
    try:
        ls = local_sens()
        width = eff['pass']['width_m']
        forces = {'h': bite.dforce_dexit_thickness_n_m, 'h_in': bite.dforce_dentry_thickness_n_m,
                  's_e': bite.dforce_dentry_tension_m2, 's_x': bite.dforce_dexit_tension_m2,
                  'mu': ls['dforce_per_width_dfriction_n_m'] * width,
                  'Y': ls['dforce_per_width_dflow_stress_m'] * width}
        proc = result.get('process') if isinstance(result.get('process'), dict) else {}
        curve = proc.get('friction_speed_curve')
        slope = None
        if trib is not None and isinstance(curve, dict) and curve.get('status') != 'FAILED':
            slope = curve.get('mean_slope_per_m_s')
        closure = None if trib is None else ('load_sharing_curve' if bp.is_load_sharing(trib)
                                             else 'placeholder')
        rt = (eff.get('hardening') or {}).get('rate_temperature')
        return {'status': 'COMPUTED', 'forces': forces,
                'stand_mill_modulus_n_m': stand.mill_modulus_n_m,
                'friction_slope_per_m_s': slope, 'friction_closure': closure,
                'rate_sensitivity': None if rt is None else rt['rate_sensitivity'],
                'bite_model': ls['bite_model'], 'basis': ls['basis']}
    except bp.SECTION_ERRORS as exc:
        return {'status': 'FAILED', 'reason': bp.failed('gauge forces', exc)['error']}


def _foil_gauge_control(eff, result, bite, bite_error, stand, local_sens, trib, roll_freqs,
                        cache=None):
    fgc = eff.get('foil_gauge_control')
    if fgc is None:
        return bp.not_supplied('foil_gauge_control is null or absent')
    if bite is None:
        return {'status': 'NOT_ASSESSABLE', 'not_supplied': False,
                'reason': f'no bite for the case pass ({bite_error})', 'flags': []}
    try:
        ls = local_sens()
        width = eff['pass']['width_m']
        forces = {'h': bite.dforce_dexit_thickness_n_m, 'h_in': bite.dforce_dentry_thickness_n_m,
                  's_e': bite.dforce_dentry_tension_m2, 's_x': bite.dforce_dexit_tension_m2,
                  'mu': ls['dforce_per_width_dfriction_n_m'] * width,
                  'Y': ls['dforce_per_width_dflow_stress_m'] * width}
        proc = result.get('process') if isinstance(result.get('process'), dict) else {}
        curve = proc.get('friction_speed_curve')
        if not isinstance(curve, dict) or curve.get('status') == 'FAILED':
            curve = None
        closure = None if trib is None else ('load_sharing_curve' if bp.is_load_sharing(trib)
                                             else 'placeholder')
        fr_row = (proc.get('friction') or {}).get('operating') if isinstance(
            proc.get('friction'), dict) else None
        oil = None
        if trib is not None and isinstance(fr_row, dict) and fr_row.get('film_ratio') is not None:
            oil = bw._friction_placeholder(trib, fr_row)
        rt = (eff.get('hardening') or {}).get('rate_temperature')
        crit = (result.get('chatter') or {}).get('critical_speed') or {}
        onset = crit.get('onset_frequency_hz') if isinstance(crit, dict) else None
        tg = (eff.get('measurement') or {}).get('thickness_gauge')
        return foil_gauge.foil_gauge_section(
            eff, fgc, bite, forces, stand_mill_modulus_n_m=stand.mill_modulus_n_m,
            friction_closure=closure, friction_curve=curve, oil=oil,
            rate_sensitivity=None if rt is None else rt['rate_sensitivity'],
            roll_freqs=roll_freqs, chatter_onset_hz=onset, thickness_gauge=tg,
            closed_gap_range_m=CLOSED_GAP_ONSET_RANGE_M,
            sensitivity_bite_model=ls['bite_model'], sensitivity_basis=ls['basis'],
            bite_model=bp.bite_source_word(bite),
            chain_passes=(_chain_passes(eff, cache, bite, result) if eff['schedule']
                          and cache is not None else None),
            roll_stack=((result.get('width') or {}).get('roll_stack')       # SPEC23 package 4
                        if isinstance(result.get('width'), dict) else None))
    except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
        return bp.failed('foil_gauge_control', exc)


OPEN_GAP_NOTE = (
    'OPEN ROLL GAP ASSUMED: at this exit gauge the mill is in or near closed-gap rolling, which '
    'this section does not model. '
    + cgw.trade_claim('in closed gap the load is no longer a gauge actuator'))
OPEN_GAP_NOTE_NO_STACK = ' ' + cgw.STACK_POINTER


def stack_shares(stack):
    """``[(level, load share or None)]`` of a computed ``width.roll_stack``, else None."""
    if not isinstance(stack, dict) or stack.get('status') != band_roll_stack.STATUS:
        return None
    return [(name, (((stack.get('levels') or {}).get(name) or {}).get('kiss_stiffness') or {})
             .get('load_share_to_strip')) for name in band_roll_stack.LEVELS]


def open_gap_note(stack):
    """``levers.foil_regime_note`` / ``gauge_control.foil_regime_note`` (SPEC23 package 4
    correction): the trade sources' statement worded as theirs, the published counter-evidence
    (``closed_gap_wording``), and, with a computed roll stack, a pointer to its load-step share
    per level."""
    shares = stack_shares(stack)
    if shares is None:
        return OPEN_GAP_NOTE + OPEN_GAP_NOTE_NO_STACK
    full = (stack.get('full_length_inputs') or {}).get('model_used') == 'full_length'
    return OPEN_GAP_NOTE + ' ' + cgw.stack_share_sentence(shares, half_model_reference=full)


def _foil_regime(eff, bite, bite_error, result, flags):
    """SPEC9 9.2 foil-regime block for an exit gauge below 100 um (None otherwise).

    Closed-gap rolling (work rolls touching outside the strip) is reported for exit gauges
    between 50 and 200 um, sources disagree [V S8, S16, S17]; the tool has NO roll-kissing
    model. Wrinkle rule of thumb [V S27] evaluated as I = 1e5 * exit tension / E_strip [D].
    """
    p, m = eff['pass'], eff['material']
    h1 = p['exit_thickness_m']
    below = [{'label': 'case pass', 'exit_thickness_m': h1}] if h1 < BITE_FLOOR_M else []
    below += [{'label': r['label'], 'exit_thickness_m': r['exit_thickness_m']}
              for r in eff['schedule'] if r['exit_thickness_m'] < BITE_FLOOR_M
              and not bw.is_case_pass(eff, r)]
    if below:
        flags.append(BITE_FLOOR_FLAG)
    if h1 >= FOIL_GAUGE_M:
        return None
    flags.append(CLOSED_GAP_FLAG)
    lo, hi = CLOSED_GAP_ONSET_RANGE_M
    if h1 < lo:
        where, where_text = ('BELOW_EVERY_REPORTED_ONSET',
                             f'{h1 * 1e6:.3g} um is below every reported closed-gap onset '
                             '(50-200 um): the work rolls very likely touch outside the strip.')
    else:
        where, where_text = ('INSIDE_REPORTED_ONSET_RANGE',
                             f'{h1 * 1e6:.3g} um lies inside the reported closed-gap onset '
                             'range (50-200 um): the work rolls may touch outside the strip.')
    model = bw.bite_model_name(bite)
    fpw = bite.separating_force_n / p['width_m'] if bite is not None else None
    bite_block = {'model': model, 'reliability': BITE_RELIABILITY[model],
                  'flags': list(bite.flags) if bite is not None else [],
                  'fallback_reason': result.get('bite_fallback_reason'),
                  'bite_error': bite_error,
                  'separating_force_n': bite.separating_force_n if bite is not None else None,
                  'separating_force_per_width_n_m': fpw,
                  'forward_slip_fraction': (bite.forward_slip_fraction if bite is not None
                                            else None),
                  'reported_battery_foil_load_per_width_n_m': list(FOIL_LOAD_RANGE_N_M),
                  'reported_load_basis': '0.9-2.3 kN/mm of width for battery-foil passes '
                                         '[V S3, S4; conversion D]',
                  'force_per_width_within_reported_range': (
                      None if fpw is None else FOIL_LOAD_RANGE_N_M[0] <= fpw
                      <= FOIL_LOAD_RANGE_N_M[1])}
    passes = []
    sw = result.get('schedule_sweep') or {}
    for row in sw.get('rows') or []:
        rf = row.get('separating_force_per_width_n_m')
        entry = {'label': row['label'], 'exit_thickness_m': row['exit_thickness_m'],
                 'bite_model': row.get('bite_model'),
                 'separating_force_per_width_n_m': rf,
                 'rejected': row.get('rejected'),
                 # SPEC29 package 2 (added key): where this pass's roll gap comes from
                 'bite_source': thin_gauge.bite_source(
                     None if row.get('rejected') else row.get('bite_model'),
                     row.get('rejected'))}
        ext = [f for f in EXTENDED_BITE_FLAGS if f in (row.get('bite_flags') or [])]
        if ext:
            # extended-domain rows only (SPEC12 stage A), so earlier foil results keep their keys
            entry['extended_domain_flags'] = ext
            entry['force_per_width_within_reported_range'] = (
                FOIL_LOAD_RANGE_N_M[0] <= rf <= FOIL_LOAD_RANGE_N_M[1])
        passes.append(entry)
    extended = [{'label': x['label'], 'exit_thickness_m': x['exit_thickness_m'],
                 'extended_domain_flags': x['extended_domain_flags'],
                 'separating_force_per_width_n_m': x['separating_force_per_width_n_m'],
                 'force_per_width_within_reported_range':
                     x['force_per_width_within_reported_range'],
                 'bite_source': x['bite_source']}
                for x in passes if x.get('extended_domain_flags')]
    case_ext = [f for f in EXTENDED_BITE_FLAGS if bite is not None and f in bite.flags]
    if case_ext and not any(bw.is_case_pass(eff, r) for r in eff['schedule']):
        extended.insert(0, {'label': 'case pass', 'exit_thickness_m': h1,
                            'extended_domain_flags': case_ext,
                            'separating_force_per_width_n_m': fpw,
                            'force_per_width_within_reported_range':
                                FOIL_LOAD_RANGE_N_M[0] <= fpw <= FOIL_LOAD_RANGE_N_M[1],
                            'bite_source': thin_gauge.bite_source(model, bite_error)})
    all_ext = {f for x in extended for f in x['extended_domain_flags']}
    extended_lims = ([EXTENDED_GAUGE_LIMITATION] if EXTENDED_GAUGE_FLAG in all_ext else []) + \
        ([EXTENDED_REDUCTION_LIMITATION] if REDUCTION_EXTENDED_FLAG in all_ext else [])
    e_strip = m['youngs_modulus_pa']
    wrinkle = 1e5 * p['exit_tension_pa'] / e_strip
    band = _largest_model_band(result.get('width'))
    if band is None:
        comp = 'MODEL_BAND_NOT_ASSESSABLE'
        comp_text = ('No model band I-units available (no width model, or its shape chain is '
                     'not assessable).')
    elif band[0] >= wrinkle:
        comp = 'MODEL_BAND_AT_OR_ABOVE_WRINKLE_ONSET'
        comp_text = (f'The largest model band ({band[0]:.3g} I-units, {band[1]}) reaches the '
                     f'rule-of-thumb wrinkle onset of {wrinkle:.3g} I-units at this tension.')
    else:
        comp = 'MODEL_BAND_BELOW_WRINKLE_ONSET'
        comp_text = (f'The largest model band ({band[0]:.3g} I-units, {band[1]}) stays below '
                     f'the rule-of-thumb wrinkle onset of {wrinkle:.3g} I-units at this '
                     'tension.')
    temper = m['temper']
    doubled = m.get('final_pass_doubled')
    # worded from the case (thinnest exit gauge of the case pass and schedule), never from one
    # plant's statement
    thinnest = min([h1] + [r['exit_thickness_m'] for r in eff['schedule']])
    if thinnest < PRODUCT_CLUE_GAUGE_M:
        gauge_clue = (f'The thinnest pass in this case exits at {thinnest * 1e6:.3g} um; a final '
                      'gauge below about 20 um points to cathode current-collector foil in H18 '
                      'with 25-60 um as intermediate passes. ')
    else:
        gauge_clue = (f'The thinnest pass in this case exits at {thinnest * 1e6:.3g} um, which '
                      'fits any of these products or an intermediate pass. ')
    implications = [
        cgw.trade_claim('in closed gap the load is no longer a gauge actuator, that more '
                        'screw-down only bends the rolls and changes flatness and that the gauge '
                        'is set by tension, speed and lubrication') + ' ' + cgw.STACK_POINTER,
        'The lever table (critical chatter speed against friction, reduction, tensions, '
        'span, damping) and the gauge-control section assume an OPEN roll gap; read them '
        'as open-gap reasoning, not as foil-mill predictions.',
        'The local transfer of a roll stripe to the strip is by roll / strip compliance, '
        'which the shape chain models, but without the load shunted outside the strip '
        'where the rolls touch; the transfer may be misestimated.',
        'Online (shapemeter) and offline flatness diverge at foil gauge: front tension '
        'masks the true shape [V S17, S8]; the in-mill and after-release states of the '
        'shape chain are the tool\'s proxy for that difference.',
        'Foil band defects with no physical model in the tool (tension lines, hot spots '
        'from roll wipers, creasing from ironing rolls) are screened by rules only.']
    floor_tail = ('A foil pass below 20 um may in practice be rolled as a DOUBLED '
                  '(two-sheet) pass, which the tool does not model at all. Ask the plant: '
                  'single-sheet or doubled?')
    product_doubling = ('Ask also whether the last pass is single-sheet or doubled (doubling '
                        'starts at about 18-32 um entry, or not at all for two-side-bright '
                        'foil [V S3]). ')
    flist = [CLOSED_GAP_FLAG] + ([BITE_FLOOR_FLAG] if below else [])
    if doubled is False:
        floor_tail = ('The case states (material.final_pass_doubled false) that this pass is '
                      'rolled single-sheet, so the missing '
                      'roll-bite result is a limit of the tool (the 8 um floor of the bite '
                      'models and no closed-gap load path), not of an unmodelled doubled pass; '
                      'a single-sheet pass at this gauge is closed-gap rolling. '
                      + cgw.trade_claim('the gauge is then set by tension, speed and '
                                        'lubrication rather than load'))
        product_doubling = ('The case states that the final pass is rolled single-sheet '
                            '(material.final_pass_doubled false). ')
        implications.append(
            'Single-sheet final pass (stated in the case): both strip faces run against a work '
            'roll (no matt sheet-to-sheet face), so observation.faces discriminates [D]: a '
            'surface band printed by one work roll (wear band, pick-up, wiper debris) or a '
            'stain from one side can show on one face only, while a flatness or thickness '
            'band (such as a nozzle thermal stripe) shows on both.')
    elif doubled is True:
        flist.append(DOUBLED_FLAG)
        flags.append(DOUBLED_FLAG)
        floor_tail = ('The case states (material.final_pass_doubled true) that the final pass '
                      'is rolled DOUBLED (two sheets in '
                      'one bite); the tool does not model that at all. '
                      + thin_gauge.DOUBLED_STRIP_SENTENCE)
        product_doubling = ('The case states that the final pass is rolled doubled '
                            '(material.final_pass_doubled true). ')
        implications.append(
            'Doubled final pass (stated in the case), NOT modelled: the tool models one sheet in '
            'the bite, so every bite-dependent result for that pass describes a single sheet '
            'of the entered gauge, not two sheets in one bite with a sheet-to-sheet '
            'interface; read observation.faces knowing that one face of each sheet is the '
            'matt sheet-to-sheet face.')
    # SPEC29 package 2: the floor of the case pass (thin_gauge.FLOORS) by kind of last pass
    kind, kind_from = case_last_pass_kind(eff)
    gauge_floor = thin_gauge.record(h1, kind, kind_from, 'case pass')
    # where the roll gap of the pass under study comes from (TF rank 1 (a)), also when it has
    # none and so no row of the schedule or of the extended domain
    gauge_floor['bite_source'] = thin_gauge.bite_source(model, bite_error)
    # SPEC29 package 13 (A1, added key): Stone's printed minimum gauge beside the floor, context
    gauge_floor['stone_minimum_context'] = thin_gauge.stone_context(
        p, p['work_roll_radius_m'], roll_youngs_modulus_pa=eff['stand']['roll_youngs_modulus_pa'],
        roll_poisson_ratio=eff['stand']['roll_poisson_ratio'])
    if h1 < BITE_FLOOR_M:
        floor_tail += ' ' + thin_gauge.floor_level(h1, kind)[1]
    thin_pair = _thin_pass_friction_pairs(eff, kind, kind_from, gauge_floor)
    out = {
        'status': STATUS, 'exit_thickness_m': h1,
        'gauge_floor': gauge_floor,
        'closed_gap_onset_range_m': [lo, hi],
        'closed_gap_onset_sources': [dict(x) for x in CLOSED_GAP_SOURCES],
        'closed_gap_note': 'Reported onsets of closed-gap rolling disagree (50-200 um exit '
                           'gauge); the tool has no roll-kissing model.',
        'case_position': where, 'case_position_text': where_text,
        'implications': implications,
        'bite': bite_block,
        'schedule_bites': passes,
        'extended_bite_domain': {
            'passes': extended,
            'text': (None if not extended else
                     'Roll-bite results in the EXTENDED domain for '
                     + ', '.join(f'{x["label"]} ({", ".join(x["extended_domain_flags"])})'
                                 for x in extended)
                     + '. ' + ' '.join(extended_lims)
                     + ' Chatter, levers and gauge control for these passes are open-gap '
                       'screening only; a critical speed there is not a prediction.')},
        'below_bite_model_floor': {
            'floor_exit_thickness_m': BITE_FLOOR_M,
            'passes': below,
            'case_pass_below_floor': h1 < BITE_FLOOR_M,
            'text': (None if not below else
                     'No roll-bite result exists for '
                     + ', '.join(f'{x["label"]} ({x["exit_thickness_m"] * 1e6:.3g} um)'
                                 for x in below)
                     + ': the exit gauge is below the 8 um floor of the roll-bite models '
                       '(chatter.BitePass.validate; the slab / Hitchcock model stops at 20 um). '
                       'For such a pass the chatter, lever, '
                       'process-friction fixed point (and pass heating) and gauge-control '
                       'sections are not assessable, and its strip-shape chain runs only with '
                       'supplied width_model.shape_inputs (case pass). ' + floor_tail)},
        'wrinkle_rule': {
            'wrinkle_onset_i_units': wrinkle,
            'formula': 'wrinkle_onset_i_units = 1e5 * exit_tension_pa / strip_youngs_modulus_pa '
                       '[D]: residual compression E*I*1e-5 exceeding the tension',
            'source_rule': 'At 20 MPa tension, flatness worse than 30 I-units necessarily '
                           'wrinkles [V S27] (3e-4 x 70 GPa = 21 MPa, the same condition [D]).',
            'exit_tension_pa': p['exit_tension_pa'], 'strip_youngs_modulus_pa': e_strip,
            'model_largest_band_i_units': band[0] if band else None,
            'model_largest_band_basis': band[1] if band else None,
            'comparison': comp, 'comparison_text': comp_text},
        'product_question': _product_question(m, thinnest, gauge_clue, product_doubling,
                                              temper),
        'flags': flist,
        'limitations': [
            'No roll-kissing (closed-gap) model; the bite models see only the strip contact.',
            'Foil facts are cited from a research pass (tags V / D / M), not plant-validated.']
        + extended_lims,
        'sources': list(FOIL_SOURCES),
        # SPEC23 package 3: the onset is not a gauge; the roll stack computes it (opt-in)
        'kiss_onset_basis': band_roll_stack.KISS_ONSET_BASIS,
        'roll_kiss': band_roll_stack.roll_kiss_block(
            (result.get('width') or {}).get('roll_stack')
            if isinstance(result.get('width'), dict) else None)}
    if doubled is not None:
        out['final_pass_doubled'] = doubled
    if not extended:
        del out['extended_bite_domain']
    rng = _friction_ranges(eff, kind)
    if rng is not None:                    # SPEC29 A12 (key only with an entered friction)
        out['friction_range'] = rng
    if thin_pair is not None:              # SPEC29 package 11 (key only with a thin pass)
        out['thin_pass_friction_pair'] = thin_pair
    if doubled is True:
        # SPEC29 package 12 (key only when material.final_pass_doubled is true: the case states
        # that the pass under study is the doubled pass): the case pass as one strip of
        # twice the gauge, information only; the bite above stays one sheet of the entered
        # gauge and DOUBLED_FINAL_PASS_NOT_MODELLED stays (H6: no hypothesis reads it)
        try:
            out['doubled_pass_estimate'] = thin_gauge.one_strip(
                eff, p, 'doubled', label='case pass', kind_from=kind_from)
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            out['doubled_pass_estimate'] = {'status': 'FAILED',
                                            'error': f'doubled_pass_estimate: {exc}'}
    return out


def _friction_ranges(eff, kind):
    """SPEC29 A12: ``foil_regime.friction_range``: every pass with an entered friction (the case
    pass and the schedule rows; none with a logged roll force, whose friction is the plant's
    own) at both ends of the friction range of published passes near its entry gauge
    (``friction_start.range_row``), with the case's model rule (``NominalPassStates``). None
    where no pass has one. Shown beside the passes; changes no row, mark or status."""
    if (eff.get('tribology') or {}).get('use_computed_friction'):
        return None
    p = eff['pass']
    srcs = [(r['label'], r, bw.is_case_pass(eff, r)) for r in eff['schedule']]
    if not any(c for _, _, c in srcs):
        srcs.insert(0, ('case pass', p, True))
    ns, rows = NominalPassStates(eff), []
    for label, src, is_case in srcs:
        if src.get('measured_roll_force_n') is not None or (is_case and (
                kind == 'doubled' or p.get('measured_roll_force_n') is not None)):
            continue

        def solve(mu, src=src):
            return ns.state(dict(src, friction_coefficient=mu))
        row = friction_start.range_row(label, src, solve, width_m=p['width_m'])
        if row is not None:
            rows.append(dict(row, is_case_pass=is_case))
    if not rows:
        return None
    return {'passes': rows, 'model_rule': ns.model_rule, 'sentence': friction_start.SENTENCE,
            'sources': [dict(zip(('pass', 'printed_force', 'friction', 'source'), s))
                        for s in friction_start.SOURCES]}


def _thin_pass_friction_pairs(eff, kind, kind_from, case_floor):
    """SPEC29 package 11: ``foil_regime.thin_pass_friction_pair`` for the passes with a strip
    exit below 12 µm (the case pass and the schedule rows), each at the friction pair of its
    temper and at its own friction (``thin_gauge.friction_pair_block``), with the case's model
    rule (``NominalPassStates``). A doubled case pass is left to the doubled-pass estimate. None
    when no pass is thin (the key is then absent)."""
    srcs = []
    p = eff['pass']
    if thin_gauge.thin_fallback_applies(p['exit_thickness_m']) and kind != 'doubled' \
            and not any(bw.is_case_pass(eff, r) for r in eff['schedule']):
        srcs.append(('case pass', p, case_floor, True))
    for r in eff['schedule']:
        if not thin_gauge.thin_fallback_applies(r['exit_thickness_m']):
            continue
        if bw.is_case_pass(eff, r):
            if kind == 'doubled':
                continue
            floor, is_case = dict(case_floor, **{'pass': r['label']}), True
        else:
            floor, is_case = thin_gauge.record(r['exit_thickness_m'], 'single_sheet',
                                               'a pass of the schedule (single sheet)',
                                               r['label']), False
        srcs.append((r['label'], r, floor, is_case))
    if not srcs:
        return None
    ns = NominalPassStates(eff)
    limit_entered = (eff.get('mill_limits') or {}).get('max_separating_force_n') is not None
    temper = eff['material'].get('temper')
    blocks = []
    for label, src, floor, is_case in srcs:
        def solve(mu, src=src):
            return ns.state(dict(src, friction_coefficient=mu))
        blocks.append(dict(thin_gauge.friction_pair_block(
            label, src, temper, solve, width_m=p['width_m'],
            force_limit_entered=limit_entered, gauge_floor=floor,
            credibility=bite_credibility, option=eff['model_options']['bite_model']),
            is_case_pass=is_case))
    flags = sorted({f for b in blocks for f in b['flags']})
    return {'passes': blocks, 'model_rule': ns.model_rule, 'flags': flags,
            'flag_sentences': {f: thin_gauge.THIN_PASS_FLAGS[f] for f in flags},
            'sentence': thin_gauge.FRICTION_PAIR_SENTENCE, 'basis': thin_gauge.FRICTION_PAIR_BASIS}


def case_last_pass_kind(case):
    """(kind of last pass, where from) for the floors (SPEC29 package 2): with a product
    ``reject_register.last_pass_doubled`` (the entered ``material.final_pass_doubled``, else the
    catalogue's yes / no); without one the entered flag, else not known."""
    m = case['material']
    pid = m.get('product')
    if pid is not None:
        word, src = reject_register.last_pass_doubled(pid, case)
    else:
        d = m.get('final_pass_doubled')
        word = {True: 'yes', False: 'no'}.get(d, 'not_known')
        src = 'material.final_pass_doubled' if d is not None else 'not entered'
    return thin_gauge.kind_from_word(word), src


def _product_question(m, thinnest, gauge_clue, product_doubling, temper):
    """SPEC13 2.2: no longer asks the plant for alloy and temper; with a battery product it
    states the literature proposal for the final gauge (material_selection), without one it asks
    which product this is, using the catalogue's 25-60 um battery products."""
    pid = m.get('product')
    tail = (product_doubling + 'O against H18 changes buckling and winding behaviour; this case '
            f'uses temper {temper}.')
    if pid is not None and band_products.grade_bands(pid):
        g = band_products.gauge_band(pid, thinnest)
        if g['status'] == 'IN_BAND':
            pr = {gr: band_products.proposed_material(pid, thinnest, grade=gr)
                  for gr in band_products.GRADES}
            text = (f'Product {pid} (material.product): the literature proposal for the final '
                    f'gauge {thinnest * 1e6:.3g} um ({g["band_label"]} band) is standard '
                    f'{_proposal_words(pr["standard"])} or high-strength '
                    f'{_proposal_words(pr["high_strength"])}; confirm or correct it with the '
                    'plant (see material_selection). ')
        else:
            text = (f'Product {pid} (material.product): {g["reason"]}, so the tool has no '
                    'literature proposal for this gauge (see material_selection). ')
        return {'case_temper': temper, 'product': pid, 'asks_for_alloy_and_temper': False,
                'text': text + tail}
    names = {k: band_products.product(k) for k in band_products.GRADE_TABLES}

    def span(pid_):
        r = names[pid_].final_gauge_m
        return f'{r.low * 1e6:.3g}-{r.high * 1e6:.3g} um'
    text = ('Ask the plant which product this is, and set material.product: 25-60 um can be '
            f'pouch-laminate barrier foil ({span("battery_pouch_laminate_foil")}; 8021 35-55, '
            '8079 40-55, 8A21 40-50 um by GB/T 22648-2023; O temper, rolled hard then fully '
            'annealed), thick collector foil (1235 / 1N30 / 1085 / 3003, H18, 20-35 um and up to '
            '50 um in one specification; weak evidence), tab foil (1070 / 1235, soft, '
            f'{span("battery_tab_foil")}; one vendor) or an intermediate pass of thinner '
            'collector foil (GB/T 33143-2022: 8-20 um, H18). With material.product the tool '
            'proposes alloy and temper for the final gauge from the literature '
            '(material_selection) for the plant to confirm or correct. ' + gauge_clue)
    return {'case_temper': temper, 'product': None, 'asks_for_alloy_and_temper': False,
            'text': text + tail}


PRODUCT_CHECK_FLAGS = ('CASE_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE',
                       'FINAL_PASS_OUTSIDE_PUBLISHED_PRODUCT_RANGE')
OUTSIDE_VERDICTS = ('BELOW_PUBLISHED_RANGE', 'ABOVE_PUBLISHED_RANGE',
                    'INCONSISTENT_WITH_PUBLISHED_MODE')
ENVELOPE_KEYS = ('final_gauge_m', 'single_sheet_gauge_m', 'rolled_mode', 'per_pass_reduction',
                 'final_pass', 'pass_speed_m_s')


def _alloy_designation(alloy):
    """Catalogue designation of a case alloy: 'AA1235' / 'EN AW-1235' -> '1235' [D]."""
    text = alloy.strip()
    for prefix in ('EN AW-', 'EN AW ', 'ENAW-', 'AA'):
        if text.upper().startswith(prefix):
            return text[len(prefix):].strip()
    return text


ROW_INDEX_CONVENTION = ('row_index: 0 = the case pass, i >= 1 = schedule row i-1; labels are '
                        'display only (a schedule row may be labelled \'case pass\' too)')


def _product_check(eff, flags):
    """SPEC12 B2: the case pass and every schedule row against the published envelope of
    ``material.product`` (``band_products``). Evidence-neutral: it never changes hypothesis
    scores. Returns None for a case with neither a product nor a foil-regime exit gauge, so
    results of sheet cases without a product keep their content."""
    m, p = eff['material'], eff['pass']
    pid = m.get('product')
    if pid is None:
        if p['exit_thickness_m'] >= FOIL_GAUGE_M:
            return None
        return {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                'reason': 'material.product is null or absent',
                'product_ids': list(band_products.product_ids())}
    prod = band_products.product(pid)
    env = band_products._json(prod)
    # identity by position (ROW_INDEX_CONVENTION), never by label: a schedule row may be
    # labelled 'case pass' too
    rows_src = [('case pass', p)] + [(r['label'], r) for r in eff['schedule']]
    thinnest = min(src['exit_thickness_m'] for _, src in rows_src)
    alloy = _alloy_designation(m['alloy'])
    entries = [src['entry_thickness_m'] for _, src in rows_src]

    def route_end(src):
        # no pass of the case enters at this exit gauge: the end of a route (the thinnest pass,
        # and the last pass of any alternative route listed in the schedule)
        h = src['exit_thickness_m']
        return not any(abs(e - h) <= 1e-9 * h for e in entries)
    rows = []
    for i, (label, src) in enumerate(rows_src):
        final = src['exit_thickness_m'] <= thinnest * (1 + 1e-9) or route_end(src)
        findings = band_products.check_pass(
            pid, src['entry_thickness_m'], src['exit_thickness_m'],
            exit_speed_m_s=src['exit_speed_m_s'], mean_flow_stress_pa=src['mean_flow_stress_pa'],
            doubled=m.get('final_pass_doubled') if final else None, is_final_pass=final,
            alloy=alloy, temper=m['temper'])
        outside = [f['item'] for f in findings if f['verdict'] in OUTSIDE_VERDICTS]
        rows.append({'label': label, 'row_index': i,
                     'entry_thickness_m': src['entry_thickness_m'],
                     'exit_thickness_m': src['exit_thickness_m'],
                     'exit_speed_m_s': src['exit_speed_m_s'], 'is_final_pass': final,
                     'outside_published_range': outside, 'findings': findings})
    out_flags = []
    if rows[0]['outside_published_range']:
        out_flags.append(PRODUCT_CHECK_FLAGS[0])
    if any(r['is_final_pass'] and r['outside_published_range'] for r in rows):
        out_flags.append(PRODUCT_CHECK_FLAGS[1])
    flags.extend(out_flags)
    final_row = min((r for r in rows if r['is_final_pass']),
                    key=lambda r: r['exit_thickness_m'])
    for r in rows:
        if r['is_final_pass']:
            r['nearest_published_passes'] = band_products.nearest_published_schedules(
                pid, r['entry_thickness_m'], r['exit_thickness_m'])
    return {
        'status': band_products.STATUS, 'not_supplied': False, 'product_id': pid,
        'product_name': prod.name, 'family': prod.family,
        'alloy_designation_used': alloy, 'temper_used': m['temper'],
        'envelope': {k: env.get(k) for k in ENVELOPE_KEYS}
        | {'alloys': [a['name'] for a in env.get('alloys') or []],
           'tempers': [t['name'] for t in env.get('tempers') or []]},
        'rows': rows,
        'final_pass_label': final_row['label'],
        'final_pass_labels': [r['label'] for r in rows if r['is_final_pass']],
        'final_pass_row_index': final_row['row_index'],
        'final_pass_row_indices': [r['row_index'] for r in rows if r['is_final_pass']],
        'row_index_convention': ROW_INDEX_CONVENTION,
        'final_pass_rule': 'final passes: the thinnest pass of the case and the last pass of any '
                           'route listed in the schedule (no pass enters at its exit gauge); '
                           'material.final_pass_doubled applies to them; final_pass_label is '
                           'the thinnest',
        'nearest_published_schedules': {
            'case_pass': band_products.nearest_published_schedules(
                pid, p['entry_thickness_m'], p['exit_thickness_m']),
            'final_pass': band_products.nearest_published_schedules(
                pid, final_row['entry_thickness_m'], final_row['exit_thickness_m'])},
        'flags': out_flags,
        'note': 'Evidence-neutral literature check: it never changes hypothesis scores. A value '
                'inside a published span is not evidence that a pass is good.',
        'limitations': list(band_products.LIMITATIONS)}


MATERIAL_SELECTION_FLAGS = ('MATERIAL_NOT_STATED_LITERATURE_PROPOSAL_SHOWN',
                            'CASE_STRENGTH_BELOW_STANDARD_MINIMUM_FOR_GAUGE')
MATERIAL_SELECTION_HINT = (
    'Set material.product to a battery product of the catalogue ('
    + ', '.join(pid for pid in band_products.GRADE_TABLES) + ') to get the literature '
    'proposal for alloy and temper at the final gauge, for the plant to confirm or correct.')
FLOW_INDICATOR_CAVEAT = ('INDICATOR ONLY: the comparison puts the rolling flow stress of a pass '
                         'against the finished tensile strength of the foil, which is not the '
                         'same quantity; it never changes a number or a score.')
_MPa = 1e-6


def _strength_verdict(value, smin, tlo, thi):
    """Where a strength sits against the standard minimum and the typical producer range."""
    if smin is None and tlo is None and thi is None:
        return 'NO_PUBLISHED_VALUE'
    if smin is not None and value < smin * (1 - 1e-9):
        return 'BELOW_STANDARD_MINIMUM'
    if thi is not None and value > thi * (1 + 1e-9):
        return 'ABOVE_TYPICAL_RANGE'
    if tlo is not None and value < tlo * (1 - 1e-9):
        return ('BETWEEN_STANDARD_MINIMUM_AND_TYPICAL_RANGE' if smin is not None
                else 'BELOW_TYPICAL_RANGE')
    if tlo is not None or thi is not None:
        return 'INSIDE_TYPICAL_RANGE'
    return 'AT_OR_ABOVE_STANDARD_MINIMUM_NO_TYPICAL_PUBLISHED'


def _ms_option(opts, alloy, proposal):
    """The option the comparison uses: the case alloy if it is an option of the band, else the
    standard proposal's alloy."""
    by = {o['alloy'].upper(): o for o in opts['options']}
    if alloy.upper() in by:
        return by[alloy.upper()], 'the case alloy (an option of this band)'
    if proposal.get('alloy') and proposal['alloy'].upper() in by:
        return (by[proposal['alloy'].upper()],
                f'the standard proposal {proposal["alloy"]} (the case alloy {alloy} is not an '
                'option of this band)')
    return None, 'no option to compare with'


def _proposal_words(p):
    if p.get('status') != band_products.BG_STATUS:
        return f'none ({p.get("reason")})'
    t = p['tensile_strength_pa']
    rm = ('tensile strength not published' if t['value_pa'] is None
          else f'Rm {t["value_pa"] * _MPa:.0f} MPa')
    if 'no usual choice' in p['rule']:
        ev = ('evidence WEAK: no usual choice of this grade is published for this band, so the '
              'fallback rule (highest standard minimum) chose it')
    else:
        ev = f'evidence {p["evidence"]}'
    return f'{p["alloy"]}-{p["temper"]} ({rm}; {ev})'


def _material_selection(eff, flags):
    """SPEC13 2.1: literature alloy and temper for the final gauge, and the case against it.

    Evidence-neutral: it never changes a number in the case or a hypothesis score. Returns None
    for a case with neither a product nor a foil-regime exit gauge (results unchanged)."""
    m, p = eff['material'], eff['pass']
    pid = m.get('product')
    if pid is None:
        if p['exit_thickness_m'] >= FOIL_GAUGE_M:
            return None
        return {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                'reason': 'material.product is null or absent', 'hint': MATERIAL_SELECTION_HINT}
    if not band_products.grade_bands(pid):
        return {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                'reason': f'no gauge-by-gauge alloy and temper table is published for {pid}',
                'hint': MATERIAL_SELECTION_HINT}
    # identity by position (ROW_INDEX_CONVENTION), never by label: a schedule row may be
    # labelled 'case pass' too (review of ac2e7df)
    rows_src = [(0, 'case pass', p)] + [(i + 1, r['label'], r)
                                        for i, r in enumerate(eff['schedule'])
                                        if not bw.is_case_pass(eff, r)]
    final_idx, final_label, final_src = min(rows_src, key=lambda x: x[2]['exit_thickness_m'])
    h_final = final_src['exit_thickness_m']
    final_band = band_products.gauge_band(pid, h_final)
    case_band = band_products.gauge_band(pid, p['exit_thickness_m'])
    options = band_products.grade_options(pid, h_final)
    props = {g: band_products.proposed_material(pid, h_final, grade=g)
             for g in band_products.GRADES}
    alloy = _alloy_designation(m['alloy'])
    stated = m.get('alloy_temper_stated')
    out_flags = []

    def band_brief(g):
        return {'status': g['status'], 'band_id': g.get('band_id'),
                'band_label': g.get('band_label'), 'reason': g.get('reason', '')}

    # alloy and temper
    cmp_alloy = {'value': m['alloy'], 'designation': alloy}
    if options['status'] == 'IN_BAND':
        opt = next((o for o in options['options'] if o['alloy'].upper() == alloy.upper()), None)
        if opt is None:
            cmp_alloy.update(verdict='NOT_AN_OPTION_OF_THE_BAND',
                             text=f'{alloy} is not an option of the {options["band_label"]} band.')
        else:
            cmp_alloy.update(
                verdict='USUAL_CHOICE' if opt['usual'] else 'OPTION_NOT_USUAL_CHOICE',
                evidence=opt['evidence'],
                text=(f'{alloy} is an option of the {options["band_label"]} band'
                      + (f', a usual choice ({opt["usual_for"]})' if opt['usual'] else
                         ', not a usual choice there') + f'; evidence {opt["evidence"]}.'))
        cmp_alloy['matches_proposal'] = [g for g, pr in props.items()
                                         if (pr.get('alloy') or '').upper() == alloy.upper()]
    else:
        cmp_alloy.update(verdict='FINAL_GAUGE_OUTSIDE_PUBLISHED_BANDS', text=final_band['reason'])
    t = m['temper'].strip().upper()
    labels = sorted({x for o in options['options'] for x in o['temper_labels']})
    if not labels:
        tv, ttxt = 'NO_PUBLISHED_VALUE', 'no grade table at the final gauge'
    elif t in labels:
        tv = 'CONSISTENT'
        ttxt = (f'{m["temper"]} is a temper label of this band ({"/".join(labels)}).'
                + (' ' + band_products.TEMPER_NAMING.text if t in ('H18', 'H19') else ''))
    else:
        tv = 'NOT_A_TEMPER_OF_THE_BAND'
        ttxt = f'{m["temper"]} is not a temper label of this band ({"/".join(labels)}).'
    cmp_temper = {'value': m['temper'], 'verdict': tv, 'text': ttxt}

    # pass strengths, each against its own exit-gauge band
    passes = []
    for idx, label, src in rows_src:
        h = src['exit_thickness_m']
        g = band_products.grade_options(pid, h)
        row = {'label': label, 'row_index': idx, 'exit_thickness_m': h,
               'is_final_pass': idx == final_idx,
               'mean_flow_stress_pa': src['mean_flow_stress_pa'], 'band_id': g['band_id'],
               'band_label': g['band_label']}
        if g['status'] != 'IN_BAND':
            row.update(verdict='OUTSIDE_PUBLISHED_BANDS', option=None, compared_with='')
        else:
            pr = band_products.proposed_material(pid, h, grade='standard')
            o, why = _ms_option(g, alloy, pr)
            if o is None:
                row.update(verdict='NO_PUBLISHED_VALUE', option=None, compared_with=why)
            else:
                tlo, thi = o['typical_rm_pa']
                smin = o['standard_min_rm_pa']
                v = _strength_verdict(src['mean_flow_stress_pa'], smin, tlo, thi)
                row.update(verdict=v, option=o['alloy'], compared_with=why,
                           standard_min_pa=smin, typical_rm_pa=[tlo, thi],
                           sources=o['sources'])
                if v == 'BELOW_STANDARD_MINIMUM':
                    out_flags.append(MATERIAL_SELECTION_FLAGS[1])
        passes.append(row)
    # yield stress against the assumed / published proof strength of the matching proposal
    target = next((pr for pr in props.values() if (pr.get('alloy') or '').upper()
                   == alloy.upper() and pr.get('status') == band_products.BG_STATUS),
                  props['standard'])
    ys = m['yield_stress_pa']
    if target.get('status') == band_products.BG_STATUS and \
            target['proof_strength']['range_pa'] is not None:
        lo, hi = target['proof_strength']['range_pa']
        yv = ('BELOW_RANGE' if lo is not None and ys < lo * (1 - 1e-9) else
              'ABOVE_RANGE' if hi is not None and ys > hi * (1 + 1e-9) else 'INSIDE_RANGE')
        cmp_yield = {'value_pa': ys, 'verdict': yv, 'proposal_grade': target['grade'],
                     'proof_range_pa': [lo, hi],
                     'published': target['proof_strength']['published'],
                     'basis': target['proof_strength']['basis']}
    else:
        cmp_yield = {'value_pa': ys, 'verdict': 'NO_PUBLISHED_VALUE',
                     'basis': 'no proof strength for this band'}

    # the last pass of every other route of the schedule (no pass enters at its exit gauge)
    entries = [src['entry_thickness_m'] for _, _, src in rows_src]
    others = []
    for idx, label, src in rows_src:
        h = src['exit_thickness_m']
        if idx == final_idx or any(abs(e - h) <= 1e-9 * h for e in entries):
            continue
        g = band_products.gauge_band(pid, h)
        if g['status'] != 'IN_BAND':
            continue
        pr = {gr: band_products.proposed_material(pid, h, grade=gr)
              for gr in band_products.GRADES}
        others.append({'label': label, 'row_index': idx, 'exit_thickness_m': h,
                       'band_id': g['band_id'],
                       'band_label': g['band_label'], 'proposals': pr,
                       'text': (f'{label} ({h * 1e6:.3g} um, {g["band_label"]} band): standard '
                                f'{_proposal_words(pr["standard"])}; high-strength '
                                f'{_proposal_words(pr["high_strength"])}')})
    # the plain sentence
    final_row = next(r for r in passes if r['row_index'] == final_idx)
    ftxt = (f'the final pass ({final_label}, {h_final * 1e6:.3g} um) is in the '
            f'{final_band.get("band_label")} band' if final_band['status'] == 'IN_BAND'
            else f'the final pass ({final_label}, {h_final * 1e6:.3g} um) is outside every '
                 'published band')
    prop_txt = (f'standard proposal {_proposal_words(props["standard"])}; high-strength '
                f'proposal {_proposal_words(props["high_strength"])}')
    if stated is True:
        sentence = (f'The case states the material (material.alloy_temper_stated true): '
                    f'{m["alloy"]}-{m["temper"]}; {ftxt}; the literature gives {prop_txt}.')
        if others:
            sentence += ' Other route ends: ' + '; '.join(o['text'] for o in others) + '.'
    else:
        out_flags.insert(0, MATERIAL_SELECTION_FLAGS[0])
        fs = final_src['mean_flow_stress_pa']
        cands = [(abs(fs - pr['tensile_strength_pa']['value_pa']), g, pr)
                 for g, pr in props.items() if pr.get('status') == band_products.BG_STATUS
                 and pr['tensile_strength_pa']['value_pa'] is not None]
        if cands:
            _, g, pr = min(cands, key=lambda c: (c[0], c[1] != 'standard'))
            closest = (f'The final-pass flow stress of the case, {fs * _MPa:.0f} MPa, is closest '
                       f'to the {g.replace("_", "-")} proposal ({pr["alloy"]}, '
                       f'{pr["tensile_strength_pa"]["value_pa"] * _MPa:.0f} MPa; indicator '
                       'only).')
        else:
            closest = 'No proposal with a tensile value to compare the case numbers with.'
        sentence = (f'Alloy and temper are not stated by the plant (the case uses '
                    f'{m["alloy"]}-{m["temper"]}); {ftxt}; LITERATURE PROPOSAL TO CONFIRM OR '
                    f'CORRECT WITH THE PLANT: {prop_txt}. {closest}')
        if others:
            sentence += (' Other route ends of the schedule: '
                         + '; '.join(o['text'] for o in others) + '.')
    flags.extend(dict.fromkeys(out_flags))
    return {
        'status': band_products.BG_STATUS, 'not_supplied': False, 'product_id': pid,
        'final_pass_label': final_label, 'final_pass_row_index': final_idx,
        'row_index_convention': ROW_INDEX_CONVENTION, 'final_exit_thickness_m': h_final,
        'final_pass_band': band_brief(final_band), 'case_pass_band': band_brief(case_band),
        'final_pass_rule': 'the final pass is the thinnest pass of the case (case pass and '
                           'schedule)',
        'options': options, 'proposals': props, 'other_route_ends': others,
        'stated': {'alloy': m['alloy'], 'alloy_designation': alloy, 'temper': m['temper'],
                   'yield_stress_pa': ys, 'alloy_temper_stated': stated,
                   'pass_flow_stresses': [{'label': r['label'],
                                           'mean_flow_stress_pa': r['mean_flow_stress_pa']}
                                          for r in passes]},
        'comparison': {'alloy': cmp_alloy, 'temper': cmp_temper, 'yield_stress': cmp_yield,
                       'passes': passes, 'final_pass': final_row,
                       'flow_stress_caveat': FLOW_INDICATOR_CAVEAT},
        'sentence': sentence, 'flags': list(dict.fromkeys(out_flags)),
        'note': 'Evidence-neutral literature proposal: it never changes a number in the case or '
                'a hypothesis score. Confirm or correct alloy, temper and strength with the plant.',
        'limitations': [
            'A literature synthesis with the stated evidence ratings; no source gives a hard '
            'gauge-to-alloy rule.',
            'Finished tensile strength is used as an indicator of the rolling flow stress.',
            'Several standard tables were read from mirrors or producer pages reproducing them.']}


CREDIBILITY_OUTSIDE = 'FORCE_OUTSIDE_REPORTED_RANGE'
CREDIBILITY_INSIDE = 'FORCE_INSIDE_REPORTED_RANGE_UNVALIDATED'
CASE_NOT_CREDIBLE_FLAG = 'CASE_BITE_FORCE_OUTSIDE_REPORTED_RANGE_MODEL_NOT_CREDIBLE'
CREDIBILITY_BASIS = ('applied only to extended-domain mattress bites (exit gauge below 20 um); '
                     'the 0.9-2.3 kN/mm range is the one reported for battery-foil passes '
                     '[V S3, S4; conversion D]')

CREDIBILITY_BASIS_HALF_SPACE = CREDIBILITY_BASIS.replace(
    'extended-domain mattress bites', 'extended-domain foil-model bites (mattress or reduced '
    'half-space)')

# Model-based evidence items that do not use the case-pass roll bite (tension-trough screen,
# Shohet-Townsend dead band, yield-point bending window): left alone by the credibility gate.
BITE_FREE_MODEL_CRITERIA = ('model trough status (either span)',
                            'crown change vs Shohet-Townsend dead band',
                            'deflector / coil in yield-point bending window')
NOT_CREDIBLE_BASIS = 'model not credible'


def _credibility_gate_note(fpw):
    return (f' [NOT CREDIBLE BASIS: the case-pass bite force {fpw * 1e-6:.3g} kN/mm lies '
            'outside the 0.9-2.3 kN/mm reported for battery-foil passes; model results '
            'resting on this bite are not credible]')


def _gate_not_credible(evidence, note):
    """SPEC12 C follow-up 1: with a not-credible case-pass bite, every model-based item that
    rests on the bite becomes NEUTRAL with basis 'model not credible' (as 'model not
    assessable' does); its verdict without the gate is kept for the reader."""
    for e in evidence:
        if e.get('basis') != 'model' or e['criterion'] in BITE_FREE_MODEL_CRITERIA:
            continue
        e['observed'] += note
        e['verdict_without_credibility_gate'] = e['verdict']
        e['weight_without_credibility_gate'] = e['weight']
        e['verdict'], e['weight'], e['basis'] = 'NEUTRAL', None, NOT_CREDIBLE_BASIS


def _bite_credibility(bite_flags, force_per_width):
    """(mark, ratio) of an extended-domain bite below 20 um exit gauge, else (None, None).

    ratio = force / the nearer end of the reported battery-foil range (> 1 above it, < 1
    below it); a bite outside the range is not credible and must not carry a trend."""
    if EXTENDED_GAUGE_FLAG not in (bite_flags or []) or force_per_width is None:
        return None, None
    lo, hi = FOIL_LOAD_RANGE_N_M
    if force_per_width > hi:
        return CREDIBILITY_OUTSIDE, force_per_width / hi
    if force_per_width < lo:
        return CREDIBILITY_OUTSIDE, force_per_width / lo
    return CREDIBILITY_INSIDE, None


def bite_credibility(flags, force_per_width_n_m):
    """Public name of ``_bite_credibility``: ``(mark, ratio)`` of an extended-domain bite below
    20 um exit gauge against the reported 0.9-2.3 kN/mm battery-foil range, else
    ``(None, None)``."""
    return _bite_credibility(flags, force_per_width_n_m)


def _credibility_note(label, fpw, ratio):
    return (f'{label} (extended-domain bite force {fpw * 1e-6:.3g} kN/mm, x{ratio:.2g} the '
            'nearer end of the 0.9-2.3 kN/mm reported for battery-foil passes)')


def _apply_credibility(result, eff, bite, flags):
    """SPEC12 B, coordinator item 2: mark extended-domain bites whose force lies outside the
    reported battery-foil range, keep their rows and numbers, exclude them from the generated
    gauge-trend statement, and flag a case pass resting on such a bite (its bite-dependent
    model evidence is gated to NEUTRAL in ``_hypotheses``, before scoring).

    SPEC29 package 3 (added keys): beside every mark, ``force_records``, the published force
    records of the pass's strip exit gauge class (``thin_gauge.force_records_view``); reference
    only, the mark and the gate are unchanged."""
    limit_entered = (eff.get('mill_limits') or {}).get('max_separating_force_n') is not None

    def records(exit_m, fpw):
        return thin_gauge.force_records_view(exit_m, thin_gauge.KIND_OF_MODEL_BITE, fpw,
                                             force_limit_entered=limit_entered)
    for row in (result.get('schedule_sweep') or {}).get('rows') or []:
        mark, ratio = _bite_credibility(row.get('bite_flags'),
                                        row.get('separating_force_per_width_n_m'))
        if mark:
            row['bite_credibility'] = mark
            row['bite_force_ratio_to_reported_range'] = ratio
            row['force_records'] = records(row['exit_thickness_m'],
                                           row['separating_force_per_width_n_m'])
    w = result.get('width')
    g = w.get('gauge_trend') if isinstance(w, dict) else None
    if isinstance(g, dict) and isinstance(g.get('rows'), list):
        excluded = []
        for row in g['rows']:
            mark, ratio = _bite_credibility(row.get('bite_flags'),
                                            row.get('separating_force_per_width_n_m'))
            if mark:
                row['bite_credibility'] = mark
                row['bite_force_ratio_to_reported_range'] = ratio
                row['bite_credibility_basis'] = CREDIBILITY_BASIS
                row['force_records'] = records(row['exit_thickness_m'],
                                               row['separating_force_per_width_n_m'])
            if mark == CREDIBILITY_OUTSIDE:
                excluded.append(_credibility_note(row['label'],
                                                  row['separating_force_per_width_n_m'], ratio))
        if excluded:
            credible = [r for r in g['rows'] if r.get('bite_credibility') != CREDIBILITY_OUTSIDE]
            g['text'] = (bw._trend_text(credible, g['reference_stripe_peak_m'])
                         + ' Not credible (excluded from the trend): ' + '; '.join(excluded)
                         + '.')
            g['excluded_not_credible'] = excluded
    # SPEC17 BT-G4: the friction-stripe screen's per-pass rows, marked as the gauge trend's
    fs = w.get('friction_stripes') if isinstance(w, dict) else None
    if isinstance(fs, dict) and isinstance(fs.get('per_pass'), list):
        excluded = []
        for row in fs['per_pass']:
            if 'rejected' in row:
                continue
            mark, ratio = _bite_credibility(row.get('bite_flags'), row.get('force_per_width_n_m'))
            if mark:
                row['bite_credibility'] = mark
                row['bite_force_ratio_to_reported_range'] = ratio
                row['bite_credibility_basis'] = CREDIBILITY_BASIS
                row['force_records'] = records(row['exit_thickness_m'],
                                               row['force_per_width_n_m'])
            if mark == CREDIBILITY_OUTSIDE:
                excluded.append(_credibility_note(row['label'], row['force_per_width_n_m'],
                                                  ratio))
        if excluded:
            credible = [r for r in fs['per_pass']
                        if r.get('bite_credibility') != CREDIBILITY_OUTSIDE]
            fs['trend_text'] = (bw.friction_trend_text(credible)
                                + ' Not credible (excluded from the trend): '
                                + '; '.join(excluded) + '.')
            fs['excluded_not_credible'] = excluded
    fr = result.get('foil_regime')
    if isinstance(fr, dict) and fr.get('extended_bite_domain'):
        notes = []
        for x in fr['extended_bite_domain']['passes']:
            fl = x['extended_domain_flags']
            mark, ratio = _bite_credibility(fl, x['separating_force_per_width_n_m'])
            if mark:
                x['bite_credibility'] = mark
                x['bite_force_ratio_to_reported_range'] = ratio
                x['force_records'] = records(x['exit_thickness_m'],
                                             x['separating_force_per_width_n_m'])
            if mark == CREDIBILITY_OUTSIDE:
                notes.append(_credibility_note(x['label'], x['separating_force_per_width_n_m'],
                                               ratio))
        if notes:
            fr['extended_bite_domain']['text'] += (
                ' NOT CREDIBLE (force outside the range reported for battery-foil passes; kept '
                'in the tables, excluded from every trend statement): ' + '; '.join(notes) + '.')
    fpw = bite.separating_force_n / eff['pass']['width_m'] if bite is not None else None
    mark, ratio = _bite_credibility(bite.flags if bite is not None else None, fpw)
    result['case_bite_credibility'] = None
    if mark:
        result['case_bite_credibility'] = {'mark': mark, 'force_per_width_n_m': fpw,
                                           'ratio_to_reported_range': ratio,
                                           'basis': (CREDIBILITY_BASIS_HALF_SPACE
                                                     if bp.is_half_space(bite)
                                                     else CREDIBILITY_BASIS),
                                           # SPEC29 package 3 (added key)
                                           'force_records': records(
                                               eff['pass']['exit_thickness_m'], fpw)}
    if mark == CREDIBILITY_OUTSIDE:
        flags.append(CASE_NOT_CREDIBLE_FLAG)
        result['limitations'].append(
            ('The case-pass roll bite is an extended-domain reduced half-space bite whose '
             'force lies ' if bp.is_half_space(bite) else
             'The case-pass roll bite is an extended-domain mattress bite whose force lies ') +
            'outside the range reported for battery-foil passes: every model result resting on '
            'it (chatter, levers, shape chain, onsets, model evidence) is not credible; the '
            'model evidence that rests on the bite is scored NEUTRAL (basis "model not '
            'credible"), its verdict without the gate is kept in the item.')
    if result.get('case_bite_credibility') is None:
        del result['case_bite_credibility']


def _family_summary(obs, hyps, leading):
    ori = obs['orientation']
    fam = (bw.FAMILY if ori == 'longitudinal' else None if ori is None else 'transverse')
    lead_fam = HYPOTHESIS_FAMILIES[leading[0]] if leading else None
    if fam is None:
        text = ('The observed orientation is not recorded, so the observations do not yet '
                'point to the transverse (across the strip) or the lengthwise (along the '
                'strip) family.')
    else:
        text = (f'The observed orientation ({ori}) points to the {fam} family of band '
                'mechanisms' + (' (bands along the rolling direction at fixed width '
                                'positions).' if fam == bw.FAMILY else
                                ' (marks across the strip, repeating along its length).'))
    if lead_fam is not None:
        text += f' The leading hypothesis ({leading[0]}) belongs to the {lead_fam} family.'
    counts = {f: sum(1 for h in hyps if h['family'] == f and h['standing'] != 'CONTRADICTED')
              for f in ('transverse', bw.FAMILY)}
    return {'observed_family': fam, 'leading_family': lead_fam,
            'not_contradicted_per_family': counts, 'text': text}


POSITION_MERGE_TOLERANCE_M = 1e-3   # band positions closer than 1 mm are one band
DUPLICATE_POSITIONS_FLAG = 'DUPLICATE_BAND_POSITIONS_MERGED'
HYPOTHESIS_FAILED_FLAG = 'HYPOTHESIS_EVALUATION_FAILED'
# SPEC24 package 3: flags only the hypothesis step raises (absent on the set-up path, as are
# its 'Hypothesis ... could not be evaluated' limitation sentences)
SETUP_PATH_HYPOTHESIS_FLAGS = (GRINDER_CHATTER_FLAG, HYPOTHESIS_FAILED_FLAG)


def merge_band_positions(positions, tol=POSITION_MERGE_TOLERANCE_M):
    """(positions used, number merged): positions within ``tol`` of the previous one (sorted)
    are one band at their mean; the list is returned unchanged when nothing merges."""
    srt = sorted(positions)
    if all(b - a > tol for a, b in zip(srt, srt[1:])):
        return list(positions), 0
    groups = [[srt[0]]]
    for x in srt[1:]:
        if x - groups[-1][-1] <= tol:
            groups[-1].append(x)
        else:
            groups.append([x])
    return [sum(g) / len(g) for g in groups], len(srt) - len(groups)


def case_pass_heat_row(case):
    """(effective case, case-pass heating row or None, reason) built exactly as ``diagnose``
    builds them (process inputs, bite, pass heating) without the rest of the diagnosis: the
    bite heat of the steady thermal problem for ``band_thermal.calibrate_spray_coefficient``."""
    case = validate_case(case)
    eff = copy.deepcopy(case)
    cache = _BiteCache(eff)
    flags = []
    supplied = _supplied_bite(eff)
    process = _process_inputs(eff, cache, flags, supplied)
    process.pop('route_friction', None)
    bite, bite_error = _section_bite(eff, cache, flags, supplied)
    if bite is None:
        return eff, None, bite_error
    s_ = eff['stand']
    state = cache.state_for(bite) if bp.is_half_space(bite) else None
    fr = process.get('friction')
    fr_row = fr.get('operating') if isinstance(fr, dict) and 'operating' in fr else None
    row = bp.heating_row(eff, eff['pass'], bite, eff['tribology'],
                         eff['model_options']['cells'], s_['roll_youngs_modulus_pa'],
                         s_['roll_poisson_ratio'], state, fr_row)
    return eff, row, None


def diagnose(case, *, path='diagnosis', lean=False, setup_forces=False, heat_share_anchor=None):
    """Run the band screening on a case dict (validated here). Returns a JSON-safe dict.

    ``path`` (SPEC24 package 3): ``'diagnosis'`` (default, the full result) or ``'setup'``, the
    set-up path: the diagnosis-only sections (``SETUP_PATH_SKIPPED``) are not computed and
    each reads ``band_process.not_computed_setup()`` (for the hypotheses: empty lists with
    ``hypotheses_status: 'NOT_COMPUTED_SETUP_PATH'``); every other value is the one the full
    path gives (the same arithmetic in the same order; ``tests/test_band_setup_path.py``).
    ``lean=True`` (set-up path only; for the per-pass sub-states) also leaves out
    ``SETUP_PATH_LEAN_SKIPPED``. ``result['path']`` is ``'setup'`` or ``'setup_lean'`` (key
    only then). Nothing is cached between calls. ``setup_forces=True`` (set-up path only; for
    the set-up check's per-pass sub-states, SPEC24 package 6) adds ``setup_gauge_forces``, the
    force derivatives of the pass under study, computed after every other section.
    ``heat_share_anchor`` (set-up path only; for the set-up check's sensitivity states at a
    friction-law end, SPEC24 package 8): the computed strip share of the bite heat partition at
    the operating point; the case pass's strip share then follows the computed share by the
    offset form (``band_process.heating_row``)."""
    if path not in PATHS:
        raise ValueError("path must be 'diagnosis' or 'setup'")
    if heat_share_anchor is not None:
        if path != 'setup':
            raise ValueError("heat_share_anchor needs path='setup' (it is a set-up-path option)")
        if not bp._is_num(heat_share_anchor):
            raise ValueError('heat_share_anchor must be a number or None')
    if not isinstance(lean, bool):
        raise ValueError('lean must be true or false')
    if not isinstance(setup_forces, bool):
        raise ValueError('setup_forces must be true or false')
    if setup_forces and path != 'setup':
        raise ValueError("setup_forces=True needs path='setup' (it is a set-up-path option)")
    if lean and path != 'setup':
        raise ValueError("lean=True needs path='setup' (it is a set-up-path option)")
    setup = path == 'setup'
    setup_path = ('setup_lean' if lean else 'setup') if setup else None
    case = validate_case(case)
    if not setup and band_faults.kind_of(case) != band_faults.BANDS:
        # issue 95 (ranks 2, 6 and 8): every other kind is answered from published rule rows; the
        # band screening (roll gap, scores, standings) is not run for them
        return _fault_result(case)
    flags = []
    # review fix: repeated band positions (closer than 1 mm) are one band, merged before any
    # gap, count or spacing is derived; every consumer reads the merged list from the case
    merged, n_merged = merge_band_positions(
        case['observation']['band_positions_across_width_m'])
    adjustments = None
    if n_merged:
        adjustments = {'band_positions_supplied_m':
                       list(case['observation']['band_positions_across_width_m']),
                       'band_positions_used_m': merged, 'merged_count': n_merged,
                       'merge_tolerance_m': POSITION_MERGE_TOLERANCE_M,
                       'note': 'band positions closer than the merge tolerance are one band '
                               '(their mean); every section uses the merged list'}
        case['observation']['band_positions_across_width_m'] = merged
        flags.append(DUPLICATE_POSITIONS_FLAG)
    if not case['synthetic']:
        flags.append('USER_SUPPLIED_INPUTS_NOT_VERIFIED')
    else:
        flags.append('SYNTHETIC_INPUTS')
    if case['model_options']['bite_model'] != 'hitchcock':
        flags.append(f'BITE_MODEL_{case["model_options"]["bite_model"].upper()}')
    eff = copy.deepcopy(case)          # effective inputs (computed values may replace supplied)
    proposed = False
    if ((eff.get('setup_check') or {}).get('recipe') or {}).get('mode') == 'propose':
        # SPEC27 package 3: the recipe's search, and its proposed route as the route checked
        run_stage.reached('recipe')
        eff, proposed = _recipe_proposal(case)
    if not lean:                       # a sub-state is part of the stage that asked for it
        run_stage.reached('pass' if setup else 'gap')
    cache = _BiteCache(eff)
    supplied = _supplied_bite(eff)
    process = _process_inputs(eff, cache, flags, supplied)
    route_friction = process.pop('route_friction', None)
    p, obs = eff['pass'], eff['observation']
    beta = eff['model_options']['bite_damping_transit_fraction']
    u_op = p['exit_speed_m_s']
    h0, h1 = p['entry_thickness_m'], p['exit_thickness_m']
    stand, spans = _stand(eff), _spans(eff)
    bite, bite_error = _section_bite(eff, cache, flags, supplied)
    override = eff['model_options']['bite_response_override']
    trib = eff['tribology']

    result = {'status': STATUS, 'case_schema': case['case_schema'], 'case_name': case['name'],
              'synthetic': case['synthetic'], 'provenance': case['provenance'],
              'score_note': SCORE_NOTE, 'inputs': case}
    if adjustments is not None:        # key only then
        result['observation_adjustments'] = adjustments
    if eff.get('roll_set') is not None:  # SPEC30 package 9 (added key, a roll set only)
        result['roll_set'] = roll_set_block(eff)
    if eff['pass'] != case['pass'] or eff['schedule'] != case['schedule']:
        result['effective_inputs'] = {
            'pass': eff['pass'], 'schedule': eff['schedule'],
            'note': 'Computed flow stress and/or friction replaced the supplied values; every '
                    'downstream section uses these.'}
        if proposed:                   # SPEC27 package 3 (a propose run only)
            result['effective_inputs']['note'] = (
                'The route the recipe proposed (setup_check.recipe, mode "propose") replaced the '
                'route and the pass under study (its last pass); the set-up check and every '
                'section use these. The values you entered are under inputs.')
    result['bite'] = bite.to_dict() if bite is not None else None
    result['bite_error'] = bite_error
    if bite is not None and bp.is_foil_model(bite):
        fb = [v for k, v in cache.fallbacks.items() if k[0] == _bite_pass(eff)]
        result['bite_fallback_reason'] = fb[0] if fb else None
    state = cache.state_for(bite) if bite is not None and bp.is_half_space(bite) else None
    result['bite_extras'] = (dict(state['extra']) if state is not None else
                             bp.not_supplied('only the reduced half-space bite returns these'))

    q_s = bite.strip_modulus_n_m if bite is not None else 0.0
    nf = natural_frequencies(stand, q_s)
    km = stand.mill_modulus_n_m
    modes = [{'name': 'antisymmetric_lower', 'frequency_hz': nf['antisymmetric_hz'][0],
              'family': 'antisymmetric'},
             {'name': 'antisymmetric_upper', 'frequency_hz': nf['antisymmetric_hz'][1],
              'family': 'fifth_octave_antisymmetric'}]
    if bite is not None:
        modes = [{'name': 'symmetric_lower_loaded', 'frequency_hz': nf['symmetric_hz'][0],
                  'family': 'third_octave_symmetric'},
                 {'name': 'symmetric_upper_loaded', 'frequency_hz': nf['symmetric_hz'][1],
                  'family': 'symmetric'}] + modes
    drive_modes = []
    if eff['drive'] is not None:
        _, drive_modes = bp.drive_modes(eff['drive'])
        modes = modes + drive_modes
    result['stand_modes'] = {
        'natural_frequencies': nf, 'mill_modulus_n_m': km,
        'strip_modulus_n_m': q_s if bite is not None else None,
        'strip_to_mill_modulus_ratio': (q_s / km) if bite is not None else None,
        'structural_modes_for_catalogue': modes,
        'note': None if bite is not None else
        'Symmetric (loaded) modes need the strip modulus: NOT_ASSESSABLE without a bite.'}

    ctx = _Ctx()
    ctx.case, ctx.obs, ctx.u_op, ctx.beta = eff, obs, u_op, beta
    ctx.bite_error = bite_error
    ctx.reduction = (h0 - h1) / h0
    ctx.dw, ctx.db = 2 * p['work_roll_radius_m'], eff['kinematics']['backup_roll_diameter_m']
    ctx.anti_upper_hz = nf['antisymmetric_hz'][1]
    ctx.drive_modes = drive_modes
    ctx.chatter_unreliable = False
    # two values (review finding): ctx.slip is the bite's actual forward slip, used by the
    # evidence and the screens; ctx.kin_slip is the value of the roll-borne pitch kinematics,
    # whose helpers (band_signatures) accept |slip| < 0.5 only. An experimental mattress bite
    # can report a slip of 0.5 or more (constant Coulomb friction with a no-slip zone; elastic
    # strip zones are not the cause, SPEC17 X20): then only the kinematics use zero.
    if bite is not None:
        ctx.slip = bite.forward_slip_fraction
        ctx.kin_slip = ctx.slip if abs(ctx.slip) < SLIP_KINEMATICS_LIMIT else 0.0
        if ctx.kin_slip != ctx.slip:
            flags.append(SLIP_KINEMATICS_FLAG)
    else:
        ctx.slip = ctx.kin_slip = 0.0
    ctx.slip_basis = slip_basis(bite, ctx.kin_slip)     # issue 100: None where it is one value
    ctx.slip_large = bite is not None and LARGE_SLIP_FLAG in bite.flags
    if bite is None:
        flags.append('FORWARD_SLIP_UNKNOWN_ZERO_USED_IN_KINEMATICS')

    if bite is not None:
        chat = _section_chatter(stand, bite, spans, u_op, beta)
        limit = bp.span_wave_limit_hz(eff)
        onset = [f for f in (chat['with_bite_damping']['onset_frequency_hz'],
                             chat['without_bite_damping']['onset_frequency_hz'],
                             chat['stability']['dominant_frequency_hz']) if f]
        chat['span_wave_limit_hz'] = limit
        chat['span_wave_limit_basis'] = (f'c/(2L) of the shorter span, c = sqrt(E/rho), rho = '
                                         f'{bp.STRIP_DENSITY_KG_M3:g} kg/m3')
        chat['reliability'] = bp.chatter_reliability(onset, limit)
        if chat['reliability'] == bp.CHATTER_NOT_RELIABLE:
            flags.append('CHATTER_NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT')
            ctx.chatter_unreliable = True
        result['chatter'] = chat
        ctx.chatter = chat
        ctx.ucrit = _crit_value(chat['critical_speed'])
        ctx.ucrit0 = _crit_value(chat['critical_speed'].get('without_bite_damping',
                                                            chat['critical_speed']))
        ctx.onset_hz = chat['with_bite_damping']['onset_frequency_hz']
        ctx.dominant_hz = chat['stability']['dominant_frequency_hz']
        ctx.speed_ratio = chat['with_bite_damping']['speed_ratio']
        unstable = not chat['stability']['stable']
        if unstable:
            flags.append('OPERATING_POINT_LINEARLY_UNSTABLE')
        if 'operating_speed_outside_scanned_range' in chat:
            flags.append('OPERATING_SPEED_OUTSIDE_SCANNED_RANGE')
        if lean:
            chat['speed_consistent'] = bp.not_computed_setup()
        elif trib is not None and override is None:
            try:
                # review fix: the perturbed bites use the operating bite's model
                sc = bp.speed_consistent_critical_speed(
                    eff, trib, _ModelCache(cache, perturbed_bite_model(eff, bite)), stand,
                    spans, beta, bite, SPEED_SCAN_M_S)
                sc['fixed_friction_critical_exit_speed_m_s'] = \
                    chat['with_bite_damping']['critical_exit_speed_m_s']
                sc['fixed_friction_critical_exit_speed_without_bite_damping_m_s'] = \
                    chat['without_bite_damping']['critical_exit_speed_m_s']
                sc['fixed_friction_coefficient'] = p['friction_coefficient']
                if perturbed_bite_model(eff, bite) == 'half_space':   # key only then
                    sc['perturbed_bite_model'] = 'reduced_half_space'
                chat['speed_consistent'] = sc
            except ValueError as exc:
                chat['speed_consistent'] = bp.failed('chatter.speed_consistent', exc)
        else:
            chat['speed_consistent'] = bp.not_supplied(
                'needs tribology and a derived (not supplied) bite')
        if setup:
            result['time_simulation'] = bp.not_computed_setup()
            result['forced_response'] = bp.not_computed_setup()
        else:
            try:
                result['time_simulation'] = (_section_time(stand, bite, spans, u_op, beta,
                                                           ctx.dominant_hz)
                                             if ctx.dominant_hz else None)
            except ValueError as exc:
                # e.g. an extended-domain foil bite whose stiff stack gives a trace longer
                # than chatter.simulate accepts: the section fails, the diagnosis does not
                result['time_simulation'] = bp.failed('time_simulation', exc)
            result['forced_response'] = _section_forced(eff, stand, bite, spans, u_op, beta,
                                                        unstable)
        if lean:
            result['levers'] = bp.not_computed_setup()
            ctx.lever_directions = None
        else:
            levers = _lever_rows(eff, cache, stand, spans, bite, beta, override)
            if perturbed_bite_model(eff, bite) == 'half_space':       # key only then
                levers['perturbed_bite_model'] = 'reduced_half_space'
            result['levers'] = levers
            ctx.lever_directions = levers['directions']
    else:
        na = {'status': 'NOT_ASSESSABLE', 'reason': bite_error}
        result['chatter'] = result['time_simulation'] = result['forced_response'] = na
        result['levers'] = na
        ctx.chatter = None
        ctx.ucrit = ctx.ucrit0 = ctx.onset_hz = ctx.dominant_hz = ctx.speed_ratio = None
        ctx.lever_directions = None

    if setup:
        # the hypotheses, which alone read the signatures, are not evaluated either
        result['signatures'] = bp.not_computed_setup()
        ctx.signatures, ctx.catalogue, ctx.law, ctx.slope = None, [], None, None
    else:
        try:
            sig = _section_signatures(eff, modes, ctx.kin_slip, u_op, h0 / h1, obs, flags,
                                      ctx.slip_basis)
        except ValueError as exc:
            sig = _failed_signatures(exc, ctx.kin_slip, flags)
        result['signatures'] = sig
        ctx.signatures = sig
        ctx.catalogue = sig['catalogue']
        ctx.law = sig['law']
        ctx.slope = (sig['pitch_speed_exponent']['slope'] if sig['pitch_speed_exponent']
                     else None)
    ctx.pitches = obs['pitch_observations']
    ctx.freqs = [(f'u/p at {q["exit_speed_m_s"]:.4g} m/s', q['exit_speed_m_s'] / q['pitch_m'])
                 for q in ctx.pitches]
    if obs['measured_vibration_hz'] is not None:
        ctx.freqs.append(('measured vibration', obs['measured_vibration_hz']))

    contact = bite.contact_length_m if bite is not None else None
    ratio = bp.film_radius_ratio(bite) if bite is not None else 1.0
    try:
        result['screens'] = _section_screens(eff, bite, ctx.slip, contact, ratio, flags)
    except ValueError as exc:
        result['screens'] = _failed_screens(eff, exc, ctx.slip, contact, flags, bite is None)
    ctx.screens = result['screens']

    result['schedule_sweep'] = (_schedule_rows(eff, cache, stand, spans, beta, bite)
                                if eff['schedule'] else None)
    # SPEC29 package 11 (ruling B): passes whose roll gap is a not-credible thin fallback
    thin_not_used = thin_fallback_not_used(eff, result, bite)

    # ---- v2 process sections
    s_ = eff['stand']
    heat_row = None
    if trib is not None:
        # review of cc3fa5f: per-pass heating whatever the operating bite; each schedule pass
        # uses its own bite and only the operating row is rejected without one. heat_row (the
        # operating row the width section uses) stays None when that row is rejected
        try:
            process['heating'] = bp.heating_section(
                eff, trib, cache, bite, eff['model_options']['cells'],
                s_['roll_youngs_modulus_pa'], s_['roll_poisson_ratio'],
                friction=process.get('friction'),
                **({'heat_share_anchor': heat_share_anchor}
                   if heat_share_anchor is not None else {}))
            op = process['heating']['operating']
            if bite is None:
                op['rejected'] = f'no roll bite for the case pass: {bite_error}'
                ok = [x['label'] for x in process['heating']['schedule']
                      if not x.get('rejected')]
                process['heating']['operating_pass_note'] = (
                    f'The operating pass has no roll bite ({bite_error}), so it has no pass '
                    'heating; schedule passes assessed with their own bites: '
                    + (', '.join(ok) if ok else 'none') + '.')
            heat_row = None if op.get('rejected') else op
        except ValueError as exc:
            process['heating'] = bp.failed('process.heating', exc)
    elif bite is not None and eff['width_model'] is not None:
        try:
            heat_row = bp.heating_row(eff, p, bite, None, eff['model_options']['cells'],
                                      s_['roll_youngs_modulus_pa'], s_['roll_poisson_ratio'])
        except ValueError as exc:
            process['heating'] = bp.failed('process.heating', exc)
    if trib is not None and bite is not None and (
            abs(bite.forward_slip_fraction) > bp.bt.CURVE_FORWARD_SLIP_LIMIT):
        # an input outside the range the curve is formed for: a refusal, not a failure
        process['friction_speed_curve'] = bp.friction_curve_not_formed(
            bite.forward_slip_fraction)
    elif trib is not None and bite is not None:
        try:
            process['friction_speed_curve'] = bp.friction_curve(eff, trib, bite)
        except ValueError as exc:
            process['friction_speed_curve'] = bp.failed('process.friction_speed_curve', exc)
    if eff['tribology'] is None and eff['hardening'] is None:
        result['process'] = bp.not_supplied('tribology and hardening are null or absent')
    else:
        process.update(status=STATUS, not_supplied=False)
        result['process'] = process
    # SPEC18 package 7: friction identified from entered pass records, REPORTED only (no pass,
    # lever or evidence item uses it); not supplied without records
    records = (eff['measurement'] or {}).get('pass_records')
    if records:
        try:
            fid = bp.friction_identification(eff, records, cache, bite,
                                             perturbed_bite_model(eff, bite))
            flags.extend(f for f in fid['flags'] if f not in flags)
        except ValueError as exc:
            fid = bp.failed('process.friction_identification', exc)
    else:
        fid = bp.not_supplied('measurement.pass_records is null or absent')
    result['process']['friction_identification'] = fid
    if route_friction is not None:     # SPEC26: only with a logged roll force (R5)
        result['process']['route_friction'] = route_friction
    # SPEC18 package 8 (D): the rate share of the heuristic bite damping, reported only
    if bite is not None:
        rt = (eff['hardening'] or {}).get('rate_temperature')
        fs = (result['process'] or {}).get('flow_stress')
        if rt is None:
            rsd = bp.not_supplied('hardening.rate_temperature is null or absent')
        else:
            try:
                if not isinstance(fs, dict) or fs.get('status') == 'FAILED':
                    raise ValueError('the flow-stress section is not available')
                st = cache.state_for(bite) if bp.is_half_space(bite) else None
                if st is not None:
                    f_y = st['extra']['dforce_dflow_stress_m2']
                else:
                    model = perturbed_bite_model(eff, bite)
                    f_y = bp.flow_stress_sensitivity(
                        lambda q: cache.get(q, model=model), _bite_pass(eff))[
                        'dforce_dflow_stress_m2']
                rsd = bp.rate_sensitivity_damping(eff, bite, fs, f_y, beta)
            except ValueError as exc:
                rsd = bp.failed('chatter.rate_sensitivity_damping', exc)
        result['chatter']['rate_sensitivity_damping'] = rsd
    ctx.process = result['process']

    # perturbed bites of the sensitivities: same bite model as the operating bite (a supplied
    # bite keeps the selected model, Hitchcock for 'auto')
    sens_model = perturbed_bite_model(eff, bite)

    def sens_bite(bite_pass_):
        return cache.get(bite_pass_, model=sens_model)
    gc = eff['gauge_control']
    if gc is None:
        result['gauge_control'] = bp.not_supplied('gauge_control is null or absent')
    elif bite is None:
        result['gauge_control'] = {'status': 'NOT_ASSESSABLE', 'not_supplied': False,
                                   'reason': bite_error}
    else:
        try:
            result['gauge_control'] = bp.gauge_control_section(
                eff, gc, stand, bite, spans, beta, _roll_freqs(eff, u_op, ctx.slip), trib,
                sens_bite, SPEED_SCAN_M_S)
            flags.append('AGC_CHATTER_INTERACTION_DEPENDS_ON_LOOP_ROLL_OFF')
        except ValueError as exc:
            result['gauge_control'] = bp.failed('gauge_control', exc)
    if eff['drive'] is None:
        result['drive'] = bp.not_supplied('drive is null or absent')
    else:
        try:
            result['drive'] = bp.drive_section(eff, eff['drive'], stand, bite, spans, beta, gc)
        except ValueError as exc:
            result['drive'] = bp.failed('drive', exc)
    iv = eff['incoming_variation']
    if iv is None:
        result['incoming_variation'] = bp.not_supplied('incoming_variation is null or absent')
    elif bite is None:
        result['incoming_variation'] = {'status': 'NOT_ASSESSABLE', 'not_supplied': False,
                                        'reason': bite_error}
    else:
        try:
            result['incoming_variation'] = bp.incoming_section(eff, iv, stand, bite, spans,
                                                               beta, gc, sens_bite)
        except ValueError as exc:
            result['incoming_variation'] = bp.failed('incoming_variation', exc)

    for key in ('gauge_control', 'incoming_variation'):
        sec = result.get(key)
        if isinstance(sec, dict) and bp.SENSITIVITY_MIX_FLAG in (sec.get('flags') or []):
            flags.append(bp.SENSITIVITY_MIX_FLAG)     # also on the rendered top-level list

    def get_bite(src):
        return cache.get(bp.bite_pass(eff, src))

    # SPEC17 BT-G4: the friction-stripe screen derives its bites in a cache of its own, so the
    # result's bite_derivations count (and every other section) is the same with or without it
    fs_cache = _BiteCache(eff)

    def fs_get_bite(src):
        return fs_cache.get(bp.bite_pass(eff, src))

    def friction_sens(src):
        # dF/dmu of the pass's bite model (the case pass: the operating bite's model)
        if src is eff['pass']:
            return bp.friction_force_sensitivity(lambda q: fs_cache.get(q, model=sens_model),
                                                 bp.bite_pass(eff, src))
        model = perturbed_bite_model(eff, fs_get_bite(src))
        return bp.friction_force_sensitivity(lambda q: fs_cache.get(q, model=model),
                                             bp.bite_pass(eff, src))
    def local_sens():
        # SPEC19 package 2: dF/dmu and dF/dY of the case-pass bite per width. A reduced
        # half-space bite gives its analytic derivatives (bite_extras); otherwise central
        # differences in the friction screen's own cache with the operating bite's model, so
        # bite_derivations and every other section are unchanged
        width_ = eff['pass']['width_m']
        st_ = cache.state_for(bite) if bp.is_half_space(bite) else None
        if st_ is not None:
            f_mu, f_y = st_['extra']['dforce_dfriction_n'], st_['extra']['dforce_dflow_stress_m2']
            model_, basis_ = 'reduced_half_space', ('analytic derivatives of the reduced '
                                                   'half-space bite (bite_extras)')
        else:
            fr_ = friction_sens(eff['pass'])
            fy_ = bp.flow_stress_sensitivity(lambda q: fs_cache.get(q, model=sens_model),
                                             bp.bite_pass(eff, eff['pass']))
            f_mu, f_y = fr_['dforce_dfriction_n'], fy_['dforce_dflow_stress_m2']
            model_ = fr_['bite_model']
            basis_ = (f'central differences of the {model_} bite (friction +-2 %, flow stress '
                      '+-0.5 %)')
        return {'dforce_per_width_dfriction_n_m': f_mu / width_,
                'dforce_per_width_dflow_stress_m': f_y / width_,
                'flow_stress_pa': eff['pass']['mean_flow_stress_pa'],
                'force_per_width_n_m': bite.separating_force_n / width_,
                'bite_model': model_, 'basis': basis_}
    proc = result.get('process') if isinstance(result.get('process'), dict) else {}
    fr_row = (proc.get('friction') or {}).get('operating') if isinstance(
        proc.get('friction'), dict) else None
    if not (setup or lean):
        run_stage.reached('width')
    try:
        result['width'] = bw.width_section(eff, bite, get_bite, heat_row, trib, flags,
                                           bite_error, friction_sensitivity=friction_sens,
                                           friction_row=fr_row, friction_get_bite=fs_get_bite,
                                           local_sensitivity=(local_sens if bite is not None
                                                              else None),
                                           setup_path=setup_path)
    except bp.SECTION_ERRORS as exc:
        result['width'] = bp.failed('width', exc)
    ctx.width = result['width']
    # SPEC18 package 10 -> 9: the case pass's heat partition takes the roll surface at bite
    # entry from the surface cycle (strip centre; one pass, no iteration; reported values only)
    rsc = (result['width'] or {}).get('roll_surface_cycle') if isinstance(
        result.get('width'), dict) else None
    op_heat = ((proc.get('heating') or {}).get('operating') if isinstance(
        proc.get('heating'), dict) else None)
    if isinstance(rsc, dict) and rsc.get('status') == 'UNVALIDATED_ROLL_SURFACE_CYCLE' and \
            isinstance(op_heat, dict) and isinstance(op_heat.get('heat_partition'), dict) and \
            op_heat['heat_partition'].get('status') == 'UNVALIDATED_COMPUTED_HEAT_PARTITION':
        try:
            centre = rsc['cycles'][0]
            old = op_heat['heat_partition']
            new = bp.pass_heat_partition(
                eff, p, bite, trib, op_heat['plastic_power_per_width_w_m'],
                op_heat['friction_power_per_width_w_m'], fr_row,
                roll_entry=(centre['bite_entry_temperature_k'],
                            'width.roll_surface_cycle bite_entry_temperature_k at the strip '
                            'centre (one pass, no iteration)'))
            if bp.use_computed_heat_partition(trib):
                new['strip_heat_fraction_used_by_pass_heating'] = old[
                    'strip_heat_fraction_computed']
            # SPEC24 package 8: the share pass heating saw (the anchor of the offset form)
            new['strip_heat_fraction_computed_before_surface_cycle'] = old[
                'strip_heat_fraction_computed']
            op_heat['heat_partition'] = new
            if 'supplied_minus_computed_strip_heat_fraction' in op_heat:
                op_heat['supplied_minus_computed_strip_heat_fraction'] = (
                    trib['strip_heat_fraction'] - new['strip_heat_fraction_computed'])
        except (ValueError, KeyError, IndexError) as exc:
            op_heat['heat_partition_surface_cycle_error'] = str(exc)
    if setup:
        ts = (result.get('width') or {}).get('thermal_sensitivity')
        if isinstance(ts, dict) and ts.get('status') == 'EVALUATED':
            ts['per_pass'] = bp.not_computed_setup()      # as attach_per_pass's guard
    else:
        try:
            band_thermal.attach_per_pass(result)
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            ts = (result.get('width') or {}).get('thermal_sensitivity')
            if isinstance(ts, dict):
                ts['per_pass'] = None
                ts['per_pass_note'] = f'per-pass extension failed: {exc}'
            flags.append('THERMAL_SENSITIVITY_PER_PASS_FAILED')
    # SPEC17 package 4: what a shapemeter would show (evidence-neutral, read by no hypothesis)
    try:
        result['measurement'] = band_sensors.measurement_section(eff, result)
    except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
        result['measurement'] = bp.failed('measurement', exc)
        flags.append('MEASUREMENT_SECTION_FAILED')
    flags.extend(result['measurement'].get('flags') or [])
    # SPEC19 package 13: foil gauge control by speed and entry tension (opt-in, beside the
    # gaugemeter section; evidence-neutral; its bites in the friction screen's own cache)
    result['foil_gauge_control'] = _foil_gauge_control(
        eff, result, bite, bite_error, stand, local_sens, trib, _roll_freqs(eff, u_op, ctx.slip),
        cache)
    flags.extend(f for f in (result['foil_gauge_control'].get('flags') or [])
                 if f not in flags)
    # SPEC23 package 1: the passes against the entered mill limits (a rule check, no physics;
    # evidence-neutral; nominal bite states only, so bite_derivations is unchanged)
    result['mill_limits'] = _mill_limits(eff, result, bite, bite_error, cache, thin_not_used)
    flags.extend(f for f in (result['mill_limits'].get('flags') or [])
                 if f in mill_limits.TOP_FLAGS and f not in flags)

    if bite is not None:
        fpw_case = bite.separating_force_n / eff['pass']['width_m']
        if _bite_credibility(bite.flags, fpw_case)[0] == CREDIBILITY_OUTSIDE:
            ctx.credibility_gate_note = _credibility_gate_note(fpw_case)
    ctx.grinder_chatter_not_excluded = False
    if setup:
        # SPEC24 package 3: no hypothesis is evaluated; the lists are empty with a status
        hyps, leading = [], []
        ctx.hypothesis_failures = []
        result['hypotheses'] = hyps
        result['leading_hypotheses'] = leading
        result['hypotheses_status'] = SETUP_HYPOTHESES_STATUS
        result['hypotheses_reason'] = bp.SETUP_PATH_REASON
        # the full path completes the not-detected note from the hypotheses
        # (band_sensors.name_gauge_hypotheses): here the whole note and its companion key are
        # not computed, never a shorter sentence
        tg = (result.get('measurement') or {}).get('thickness_gauge')
        if isinstance(tg, dict) and 'not_detected_note' in tg:
            tg['not_detected_note'] = bp.not_computed_setup()
            tg['hypotheses_using_the_observation'] = bp.not_computed_setup()
        result['family_summary'] = bp.not_computed_setup()
    else:
        if not lean:
            run_stage.reached('scores')
        hyps, leading = _hypotheses(ctx)
        if ctx.grinder_chatter_not_excluded:          # SPEC20 part 2
            flags.append(GRINDER_CHATTER_FLAG)
        result['hypotheses'] = hyps
        result['leading_hypotheses'] = leading
        band_sensors.name_gauge_hypotheses(result)      # text only; the tally is unchanged
        if ctx.hypothesis_failures:          # keys only then
            result['hypothesis_evaluation_failures'] = ctx.hypothesis_failures
            flags.append(HYPOTHESIS_FAILED_FLAG)
        result['family_summary'] = _family_summary(obs, hyps, leading)
    result['foil_regime'] = _foil_regime(eff, bite, bite_error, result, flags)
    if thin_not_used and isinstance(result['foil_regime'], dict):
        # SPEC29 package 11 (key only then): the thermal check and the set-up check read it
        result['foil_regime']['thin_fallback_not_used'] = [
            {'label': k, 'reason': v} for k, v in thin_not_used.items()]
    pc = _product_check(eff, flags)
    if pc is not None:
        result['product_check'] = pc
    try:
        ms = _material_selection(eff, flags)
    except ValueError as exc:
        ms = {'status': 'FAILED', 'error': f'material_selection: {exc}', 'not_supplied': False}
        flags.append('MATERIAL_SELECTION_FAILED')
    if ms is not None:
        result['material_selection'] = ms
    try:
        tc = band_thermal.thermal_check(result, eff)
    except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
        tc = {'status': 'FAILED', 'error': f'thermal_check: {exc}', 'not_supplied': False}
        flags.append('THERMAL_CHECK_FAILED')
    if tc is not None:
        result['thermal_check'] = tc
        flags.extend(tc.get('flags') or [])
    # SPEC19 package 11: the coil temperature (after thermal_check, which holds the coil limits;
    # key only with width_model.coil_thermal; thermal_check gains rows BESIDE its verdicts)
    wsec = result.get('width')
    if isinstance(wsec, dict) and (eff.get('width_model') or {}).get('coil_thermal') is not None:
        try:
            ctsec = bw.coil_temperature_section(eff, result)
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            ctsec = bp.failed('coil_temperature', exc)
        wsec['coil_temperature'] = ctsec
        flags.extend(f for f in (ctsec.get('flags') or []) if f in bw.CT_TOP_FLAGS
                     and f not in flags)
        if isinstance(tc, dict) and ctsec.get('status') == bw.CT_STATUS:
            tc['coil_temperature_beside'] = bw.coil_temperature_beside_thermal_check(ctsec)
    # SPEC23 package 10: softening of the coil and the pinhole limit by gauge (rule checks
    # against published limits; no model; evidence-neutral)
    result['recipe_checks'] = _recipe_checks(eff, result)
    flags.extend(f for f in (result['recipe_checks'].get('flags') or [])
                 if f in recipe_rules.TOP_FLAGS and f not in flags)
    if result['foil_regime'] is not None:
        note = open_gap_note((result.get('width') or {}).get('roll_stack')
                             if isinstance(result.get('width'), dict) else None)
        for key in ('levers', 'gauge_control'):
            sec = result.get(key)
            if (isinstance(sec, dict) and not sec.get('not_supplied')
                    and sec.get('status') not in ('NOT_ASSESSABLE', 'FAILED')):
                sec['foil_regime_note'] = note
    if setup:
        result['recommended_next_measurements'] = bp.not_computed_setup()
        result['strip_map'] = bp.not_computed_setup()
    else:
        try:
            result['recommended_next_measurements'] = _next_measurements(hyps, obs, ctx.law,
                                                                         h1)
            for line in band_thermal.thermal_measurements(eff):
                if line not in result['recommended_next_measurements']:
                    result['recommended_next_measurements'].append(line)
        except ValueError as exc:
            result['recommended_next_measurements'] = [f'not available: {exc}']
            flags.append('NEXT_MEASUREMENTS_FAILED')
        try:
            result['strip_map'] = _strip_map(hyps, ctx)
        except ValueError as exc:
            result['strip_map'] = {'status': 'FAILED', 'error': f'strip_map: {exc}',
                                   'hypothesis_id': None}
            flags.append('STRIP_MAP_FAILED')
    if setup:                              # key only then (SPEC24 package 3)
        result['path'] = setup_path
    result['bite_derivations'] = cache.derivations
    if bite is not None:
        flags.extend(bite.flags)
    result['flags'] = sorted(set(flags))
    result['limitations'] = list(LIMITATIONS)
    for f_ in ctx.hypothesis_failures:
        result['limitations'].append(
            f'Hypothesis {f_["id"]} could not be evaluated ({f_["error"]}); it is '
            'NOT_ASSESSABLE with score 0, the other hypotheses and sections are unaffected.')
    ext_flags = set(flags) | {f for x in (result.get('schedule_sweep') or {}).get('rows') or []
                              for f in x.get('bite_flags') or []}
    if any(bp.is_half_space(b) for b in cache.store.values() if isinstance(b, BiteResponse)):
        ext_flags.add(HALF_SPACE_USED_FLAG)
    if EXTENDED_GAUGE_FLAG in ext_flags:
        result['limitations'].append(EXTENDED_GAUGE_LIMITATION)
    if REDUCTION_EXTENDED_FLAG in ext_flags:
        result['limitations'].append(EXTENDED_REDUCTION_LIMITATION)
    if SLIP_KINEMATICS_FLAG in flags:
        result['limitations'].append(
            SLIP_KINEMATICS_LIMITATION.replace('experimental mattress', 'reduced half-space')
            if bite is not None and bp.is_half_space(bite) else SLIP_KINEMATICS_LIMITATION)
    if HALF_SPACE_USED_FLAG in ext_flags or (bite is not None and bp.is_half_space(bite)):
        result['limitations'].append(HALF_SPACE_LIMITATION)
    _apply_credibility(result, eff, bite, flags)
    # SPEC24 package 4: the set-up check reads the sections above, the credibility marks
    # included; nothing it computes feeds a hypothesis or a score
    # SPEC24 package 6: the force derivatives of the pass under study, once, for the set-up
    # check of this case and (``setup_forces``) for a set-up check's own sub-state
    forces_memo = []

    def gauge_forces():
        if not forces_memo:
            forces_memo.append(_gauge_forces(eff, result, bite, bite_error, stand, local_sens,
                                             trib))
        return forces_memo[0]
    if setup_forces:
        result['setup_gauge_forces'] = gauge_forces()
    def back_out(src, force_n, state_model):     # SPEC26 package 2: on this run's cache
        return bp.route_back_out(cache, eff, src, force_n, state_model=state_model)
    result['setup_check'] = _setup_check(eff, result, gauge_forces, back_out)
    _route_friction_roll_contact(eff, result, back_out)
    flags.extend(f for f in (result['setup_check'].get('flags') or [])
                 if f in setup_check.TOP_FLAGS and f not in flags)
    result['flags'] = sorted(set(flags))
    result['sources'] = list(SOURCES)
    result['source_disagreements'] = list(DISAGREEMENTS)
    json.dumps(result, allow_nan=False)
    return result


GAUGE_BESIDE_CELLS = 64          # a two-figure answer needs no finer roll gap
_GAUGE_BESIDE = {}               # the last cases worked out, by the inputs read


def _gauge_beside_fault(case):
    """Issue 101: how much the exit gauge of the case's pass answers to what comes in, to the
    speed, the entry tension and the oil temperature, for the rows of "Thickness that varies":
    the force derivatives of the set-up path (``_gauge_forces``) in
    ``foil_gauge.gauge_sensitivities`` with the screw held (the stand's own stiffness), as
    fractions of the exit gauge. Only the pass under study is solved. None when the pass has no
    roll gap or no static answer."""
    sub = copy.deepcopy(case)
    for k in ('setup_check', 'foil_gauge_control', 'width_model', 'gauge_control', 'drive'):
        if k in sub:
            sub[k] = None
    sub['schedule'], sub['name'], sub['notes'] = [], 'gauge beside a fault', []
    sub['observation'] = {k: ([] if isinstance(v, list) else None) for k, v in
                          case['observation'].items() if k not in band_faults.OBS_KEYS}
    sub['model_options'] = dict(sub['model_options'], thermal_sensitivity='off', cells=min(
        sub['model_options']['cells'], GAUGE_BESIDE_CELLS))
    key = json.dumps(sub, sort_keys=True)
    if key not in _GAUGE_BESIDE:
        if len(_GAUGE_BESIDE) >= 32:
            _GAUGE_BESIDE.clear()
        try:
            _GAUGE_BESIDE[key] = _gauge_answers(sub)
        except (ValueError, KeyError, TypeError, ArithmeticError):
            _GAUGE_BESIDE[key] = None
    return copy.deepcopy(_GAUGE_BESIDE[key])


def _gauge_answers(sub):
    r = diagnose(sub, path='setup', lean=True, setup_forces=True)
    f = r.get('setup_gauge_forces') or {}
    if f.get('status') != 'COMPUTED':
        return None
    p = r['inputs']['pass']
    eff = (r.get('effective_inputs') or {}).get('pass') or p
    h1, u, y = p['exit_thickness_m'], p['exit_speed_m_s'], eff['mean_flow_stress_pa']
    g = foil_gauge.gauge_sensitivities(f['forces'], f['stand_mill_modulus_n_m'])
    out = {'entry_1_percent': g['dh_dentry_thickness'] * 0.01 * p['entry_thickness_m'] / h1,
           'hardness_2_percent': g['dh_dflow_stress_m_per_pa'] * 0.02 * y / h1,
           'entry_tension_1_mpa': g['dh_dentry_tension_m_per_pa'] * 1e6 / h1,
           'speed_10_percent': None, 'oil_1_k': None}
    if f.get('friction_slope_per_m_s') is not None:
        s = foil_gauge.speed_sensitivity(g['dh_dfriction_m'], f['friction_slope_per_m_s'],
                                         g['dh_dflow_stress_m_per_pa'], y,
                                         f.get('rate_sensitivity'), u)
        out['speed_10_percent'] = s['dh_du_m_per_m_s'] * 0.1 * u / h1
    row = ((r.get('process') or {}).get('friction') or {}).get('operating') or {}
    if sub.get('tribology') is not None and row.get('film_ratio') is not None:
        per_k = bw._friction_placeholder(r['inputs']['tribology'], row)[
            'friction_change_per_kelvin_oil']
        out['oil_1_k'] = g['dh_dfriction_m'] * per_k / h1
    return out


def _fault_result(case):
    """Issue 95 (rank 2): the result of a case whose fault is not bands (``band_faults``). The
    pitch matcher needs the mill's rolls only; when they cannot be laid out the spacing is not
    matched (said in the row). A badly wound coil (rank 6) also gets what the winding model gives
    without any band section (``band_width.coil_beside_fault``), and wrinkles (rank 8) the span
    formula of the trough check (``band_width.spans_beside_fault``). Issue 101: laps that stick
    and bright spots get the pressure between the laps (``band_width.laps_beside_fault``), thickness the
    answer of the exit gauge (``_gauge_beside_fault``)."""
    try:
        mill = _mill(case, (), with_outside_rolls=True)
        mill.validate()
    except (ValueError, TypeError, KeyError, ArithmeticError):
        mill = None
    kind = band_faults.kind_of(case)
    winding = bw.coil_beside_fault(case) if kind in ('coil', 'stuck_laps') else None
    spans = bw.spans_beside_fault(case) if kind == 'wrinkle' else None
    shiny = kind == 'spots' and case['observation'].get('spot_look') == 'bright_spots'
    laps = bw.laps_beside_fault(case) if kind == 'stuck_laps' or shiny else None
    gauge = _gauge_beside_fault(case) if kind == 'thickness' else None
    return band_faults.result(case, mill, STATUS, winding, spans, laps, gauge)


def result_json(result):
    """Deterministic JSON text (sorted keys, no NaN) for saving."""
    return json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n'
