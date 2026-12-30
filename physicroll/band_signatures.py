"""Kinematic band signatures and non-vibration screens for transverse/lengthwise strip bands.

Opt-in, standard-library-only screening helpers. Every quantity is SI; every result is a
plain JSON-serialisable dict (or float/list of dicts). Nothing here is plant-validated: the
screens tally kinematic and rule-based consistency, they do not assign probabilities or
certify a root cause. Independent of ``physicroll.chatter``.

Sign conventions and symbols
----------------------------
- ``u_x`` exit strip speed [m/s]; ``V_r`` roll surface speed; forward slip
  ``f = u_x/V_r - 1`` (negative = strip slower than roll = neutral point at/after exit).
- Strip pitch ``p`` [m] = distance between successive marks measured on the exit strip.
- Work-roll rotation frequency ``f_wr = V_r/(pi*D_w)`` with ``V_r = u_x/(1+f)``; the backup
  roll has the same surface speed, so ``f_br = V_r/(pi*D_b)``.

Pitch laws (``f = v/p``, Kim et al. 2012; order analysis, Krueger, Richard & Peretic 2019)
------------------------------------------------------------------------------------------
- fixed frequency F (structural resonance, self-excited chatter): ``p = u_x/F`` (pitch
  proportional to speed);
- roll-borne marks, n per circumference of a roll of diameter D (work or backup roll; a
  backup-roll mark transfers at equal surface pitch to the work roll and then to the
  strip): ``p = pi*D*(1+f)/n`` (speed independent); an excitation at ``order`` x the
  work-roll rotation: ``p = pi*D_w*(1+f)/order``;
- coil/mandrel-locked (exit coil): ``p = pi*D_coil`` (drifts as the coil builds);
  entry coil: ``p = pi*D_coil*h_in/h_out`` on the exit strip;
- a later pass stretches an existing pitch by ``h_in/h_out``.

Bearing defect orders (Randall & Antoni 2011), ``r = (d/D)*cos(phi)``:
``BPFO = n/2*(1-r)``, ``BPFI = n/2*(1+r)``, ``FTF = (1-r)/2``, ``BSF = D/(2d)*(1-r^2)``,
all as multiples of the shaft frequency (nominal, no rolling-element slip).

Material screens (Al-Mg yield-point marks; Aluminum Association QCA-1; Choi, Jin & Kang
1998; de Codes et al. 2011; Reynolds US 4,081,294; Li et al. 2020; Mucsi 2018):
bending surface strain ``eps_b = t/D``; yield strain ``eps_y = sigma_y/E``; onset with
tension ``eps_on = max(eps_y - sigma_t/E, 0)``; plateau end ``eps_y + eps_L``; risky
diameter window ``[t/(eps_y+eps_L), t/eps_on]``.

Lubrication screens: forward-slip screen (Reid & Schey 1978 for full-film negative slip);
herringbone (Komori 1996; Szucs et al. 2020; Alcoa US 5,508,119 citing Schey); inlet film
``h_s = 3*eta0*alpha*(U_r+U_s)/(theta*(1-exp(-alpha*Y_ps)))`` attributed in the project
spec to Wilson & Walowit (1972) and QUOTED FROM MEMORY (not in the verified source list;
flagged in every result); film ratio ``Lambda = h_s/sqrt(Rq_r^2+Rq_s^2)`` labelled as in
``bite_tribology``: mixed with substantial asperity contact below 1 (the normal condition for
a roll imprint), mixed with first contact 1-3, hydrodynamic above 3 (Sutcliffe 2002; BT-S9
EX); common industrial window 0.01-0.5 (BT-S3 EX, BT-S9 EX). No boundary-regime threshold.

Coolant sprays (Lloyd, Lechler 2010; Tucker, Lechler 2006): flat-fan footprint
``W = 2*s*tan(angle/2)`` [D] geometric; neither paper prints it [SN1 FT; SN3 FT]; catalogue
widths are 6-14 % larger [SN5 VP; computed]; along-header width ``W_eff = W*cos(offset)``, taken
from ``roll_thermal.SprayHeader.effective_footprint_width_m`` (a supplied pattern width replaces
it); overlap ``(W_eff - pitch)/W_eff`` (definition varies between sources; 10-30 % or 10-50 %
of the pattern width [PT-T21; PT-T22; SN7; SN13]); free thermal radius growth ``dR = alpha*R*dT`` (upper bound);
local gap closure fraction ``2*dR/h_exit`` (both work rolls grow).

NOT modelled: roll-stack dynamics (see ``physicroll.chatter``), strip wave propagation,
rolling-element slip, gear transmission error amplitude, mark severity/amplitude, any
temperature field (axial conduction, spray heat-transfer coefficients), plate-out
chemistry, non-circular contact, strain-rate/ageing kinetics of yield-point materials.
Analyst-chosen thresholds are labelled in each result's ``threshold_basis``.
"""
from dataclasses import dataclass
import json
import math
import re

from . import after_mill
from .bite_tribology import (REGIME_BOUNDARIES, _REGIME_WORDS, _regime,
                             in_common_industrial_window)

SOURCES = {
    'kim_2012': 'Kim, Kim, Park et al. (2012) ISIJ Int. 52:2042, '
                'doi:10.2355/isijinternational.52.2042 (f = v/p)',
    'kruger_2019': 'Krueger, Richard, Peretic (SMS group) AISTech 2019 "Chatter Management at '
                   'Cold Rolling Mills Today" (order analysis, mark distance = '
                   'circumference/order)',
    'innoval': 'Innoval Technology (Farley): innovaltec.com mill-vibration, strip-chatter-marks '
               'and chatter-cold-rolling-mill blogs (fifth octave 600-1200 Hz, 2xBPFI case)',
    'randall_antoni_2011': 'Randall & Antoni (2011) MSSP, doi:10.1016/j.ymssp.2010.07.017 '
                           '(bearing frequencies)',
    'aa_qca1': 'Aluminum Association (2002) Visual Quality Characteristics of Aluminum Sheet '
               'and Plate QCA-1, 4th ed.',
    'choi_1998': 'Choi, Jin, Kang (1998) Scripta Mater. 38(6):887 (Type A Luders below ~40 um '
                 'grain size)',
    'de_codes_2011': 'de Codes, Hopperstad, Engler, Lademo, Embury, Benallal (2011) Metall. '
                     'Mater. Trans. A 42, doi:10.1007/s11661-011-0749-1 (5182-O band strain ~0.01)',
    'reynolds_patent': 'Reynolds US 4,081,294 (1978) (>= 2 % cold reduction suppresses Type A; '
                       '5182-O yield ~139 MPa)',
    # a yield point in annealed strip outside 5xxx (1xxx, 3xxx, 8xxx)
    'lloyd_1980': 'Lloyd (1980) Metal Sci. 14:193, doi:10.1179/msc.1980.14.5.193 (inhomogeneous '
                  'yielding below about 3 um grain size, absent above; abstract)',
    'mahmudi_1994': 'Mahmudi (1994) Mater. Lett. 19:243, doi:10.1016/0167-577X(94)90164-3 (AA8014: '
                    'yield point below 2 um, recovered condition; abstract)',
    'mahmudi_1998': 'Mahmudi (1998) J. Mater. Process. Technol. 82:46, '
                    'doi:10.1016/S0924-0136(98)00017-X (partly annealed AA3003 and AA8014; '
                    'introduction and conclusions)',
    'nijs_2008': 'Nijs, Holmedal, Friis, Nes (2008) Mater. Sci. Eng. A 483-484:51, '
                 'doi:10.1016/j.msea.2006.11.166 (introduction: sharp yield point below 10-15 um; '
                 'own data on Al-1 % Mg)',
    'terada_2010': 'Terada, Houda, Tsuji (2010) J. Phys. Conf. Ser. 240:012111, '
                   'doi:10.1088/1742-6596/240/1/012111 (99 % Al: below 6 um yes, above 8 um no; '
                   'grain size at 70 % of the cumulative volume, not the mean)',
    'adachi_2019': 'Adachi, Terada, Tsuji (2019) J. JILM 69:555 (A1100: 2.0 um yes, 5.3 um no)',
    'zhu_2026': 'Zhu et al. (2026) Metals 16:368 (annealed Al-Fe-Si pouch foil, grain 5.2-9.6 um: '
                'uniform flow)',
    'inagaki_1998': 'Inagaki, Komatsubara, Inagaki (1998) J. JILM 48:312, doi:10.2464/jilm.48.312 '
                    '(the yield-point elongation rises with Mg from zero)',
    'li_2020': 'Li et al. (2020) (1 % pre-stretch removes the yield plateau)',
    'mucsi_2018': 'Mucsi (2018) Eng. Fail. Anal. 83, doi:10.1016/j.engfailanal.2017.09.022 '
                  '(coil breaks)',
    'komori_1996': 'Komori (1996) J. Mater. Process. Technol. 60:377, '
                   'doi:10.1016/0924-0136(96)02357-6 (herringbone pitch = arc of contact)',
    'szucs_2020': 'Szucs et al. (2020) Mater. Sci. Eng. (Miskolc) 45(1):284 (herringbone onset '
                  '~40-45 % reduction on 5754-O)',
    'alcoa_patent': 'Alcoa US 5,508,119 (1996) citing Schey (1983)',
    'reid_schey_1978': 'Reid & Schey (1978) ASLE Trans. 21(3), doi:10.1080/05698197808982874 '
                       '(full-film lubrication, negative forward slip, matte surface)',
    'sutcliffe_2002': 'Sutcliffe (2002) in Lenard (ed.) Metal Forming Science and Practice, '
                      'doi:10.1016/b978-008044024-8/50004-7 (film ratio regimes)',
    'lloyd_2010': 'Lloyd (Lechler, 2010) "Fundamentals of roll cooling and control of flatness '
                  'at primary cold reduction"',
    'tucker_2006': 'Tucker (Lechler, 2006) "Flatness and profile ... spray actuators"',
    # issue 95: impressions whose repeat equals a guide roll's or sleeve's circumference
    'gbt_26492': 'GB/T 26492.4-2011 and 26492.3-2011, defects of aluminium foil and strip '
                 '(impression, dent, scratch from rolls outside the roll gap; OD-GB4, OD-GB3)',
}
OUTSIDE_ROLL_PLACES = ('ironing', 'entry')
OUTSIDE_ROLL_GROUPS = ('ironing_roll', 'entry_roll')

KIND_ORDER_LOCKED = 'order_locked'
KIND_FIXED_FREQUENCY = 'fixed_frequency'
KIND_COIL_LOCKED = 'coil_locked'
LAW_INDEPENDENT = 'independent_of_speed'
LAW_PROPORTIONAL = 'proportional_to_speed'
LAW_COIL = 'drifts_with_coil_diameter'

FIXED_FREQUENCY_MIN_SLOPE = 0.7
SPEED_INDEPENDENT_MAX_ABS_SLOPE = 0.3
MIN_LN_SPEED_SPREAD = math.log(1.05)  # analyst choice: speeds within 5 % give no pitch law
# numerical criterion: exit speeds whose ln-spread is below this are not distinct (no fit at all)
DISTINCT_LN_SPEED_TOLERANCE = 1e-9


def has_distinct_exit_speeds(speeds_m_s):
    """True when positive finite exit speeds span more than ``DISTINCT_LN_SPEED_TOLERANCE`` in
    ln(speed): the criterion ``pitch_speed_exponent`` uses to accept a fit. Use it before calling
    that function so near-equal speeds take the 'needs two distinct speeds' path."""
    xs = [math.log(u) for u in speeds_m_s]
    return len(xs) >= 2 and max(xs) - min(xs) >= DISTINCT_LN_SPEED_TOLERANCE
MARGINAL_FORWARD_SLIP = 0.005
HERRINGBONE_ELEVATED_REDUCTION = 0.40
HERRINGBONE_HIGH_REDUCTION = 0.45
# the alloys the tool applies the herringbone band to (its own reading): wrought alloys whose nominal
# magnesium is at or above MG_SUSCEPTIBLE_WT_PCT. 5754 is the alloy of Szucs et al. 2020; 5182 by
# alloy class [derived, product-requirements-strip.md]. The magnesium limits of all seventeen are
# those of EN 573-3:2019, Table 5 (identical with the registration record, the "Teal Sheets"),
# checked on 2026-12-23 in excerpts and a secondary table; each lower limit is 2.2 % or more.
# Left out on purpose: 5251 (1.7 to 2.4 %) and 5049 (1.6 to 2.5 %), whose range spans the 2 %.
# An alloy that is not listed counts once its magnesium content is entered.
HARD_AL_MG_ALLOYS = ('5042', '5052', '5056', '5082', '5083', '5086', '5154', '5182', '5252',
                     '5254', '5352', '5356', '5383', '5454', '5456', '5554', '5754')
LUDERS_SUPPRESSING_REDUCTION = 0.02
COLD_WORK_SUPPRESSION_FRACTION = 0.01
FINE_GRAIN_LIMIT_M = 40e-6
COARSE_GRAIN_RULE_LIMIT_M = 70e-6
MG_SUSCEPTIBLE_WT_PCT = 2.0
# annealed strip outside 5xxx: near the lower end (2 to 3 um) and the upper end (10 to 15 um) of a
# published range that disagrees, and the magnesium from which the tool counts it (the published
# effect rises from zero, Inagaki et al. 1998)
YIELD_POINT_FINE_GRAIN_M = 3e-6       # analyst choice: below it a weak match
YIELD_POINT_COARSE_GRAIN_M = 15e-6    # analyst choice: from it on no source read shows one
YIELD_POINT_SOME_MG_WT_PCT = 0.5      # analyst choice: from it on never a strong mismatch
# their nominal magnesium lies between that line and MG_SUSCEPTIBLE_WT_PCT: counted so while no
# magnesium is entered
SOME_MG_ALLOYS = ('3004', '3104')
GAP_CLOSURE_NOTABLE_FRACTION = 1e-3
MAX_EXIT_SPEED_M_S = 200.0  # input sanity envelope (analyst choice), far above real mills
WILSON_WALOWIT_FLAG = 'FORMULA_QUOTED_FROM_MEMORY_VERIFY_BEFORE_USE'


# --------------------------------------------------------------------------- helpers
def _num(name, value, *, positive=False, nonnegative=False, lo=None, hi=None,
         lo_open=False, hi_open=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite SI number (not bool)')
    value = float(value)
    if positive and value <= 0:
        raise ValueError(f'{name} must be > 0')
    if nonnegative and value < 0:
        raise ValueError(f'{name} must be >= 0')
    if lo is not None and (value <= lo if lo_open else value < lo):
        raise ValueError(f'{name} must be {">" if lo_open else ">="} {lo}')
    if hi is not None and (value >= hi if hi_open else value > hi):
        raise ValueError(f'{name} must be {"<" if hi_open else "<="} {hi}')
    return value


def _int(name, value, *, lo=None, hi=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f'{name} must be an int (not bool)')
    if lo is not None and value < lo or hi is not None and value > hi:
        raise ValueError(f'{name} must be an int in [{lo}, {hi}]')
    return value


def _name(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{name} must be a nonempty string')
    return value.strip()


def _speed(value, name='exit_speed_m_s'):
    return _num(name, value, positive=True, hi=MAX_EXIT_SPEED_M_S)


def _slip(value, name='forward_slip_fraction'):
    return _num(name, value, lo=-0.5, hi=0.5, lo_open=True, hi_open=True)


def _diameter(name, value):
    return _num(name, value, positive=True, hi=10.0)


def _checked(result):
    json.dumps(result, allow_nan=False)
    return result


# --------------------------------------------------------------------------- 2.1 pitch laws
def fixed_frequency_pitch_m(exit_speed_m_s, frequency_hz):
    """Strip pitch ``p = u_x/F`` of a fixed-frequency source (proportional to speed)."""
    return _speed(exit_speed_m_s) / _num('frequency_hz', frequency_hz, positive=True, hi=1e6)


def roll_mark_pitch_m(roll_diameter_m, forward_slip_fraction, marks_per_circumference=1):
    """Pitch ``p = pi*D*(1+f)/n`` of n marks on a work or backup roll (speed independent)."""
    d = _diameter('roll_diameter_m', roll_diameter_m)
    n = _int('marks_per_circumference', marks_per_circumference, lo=1, hi=100000)
    return math.pi * d * (1 + _slip(forward_slip_fraction)) / n


def order_locked_pitch_m(work_roll_diameter_m, forward_slip_fraction, order):
    """Pitch ``p = pi*D_w*(1+f)/order`` of an excitation at order x work-roll rotation."""
    d = _diameter('work_roll_diameter_m', work_roll_diameter_m)
    k = _num('order', order, positive=True, hi=1e5)
    return math.pi * d * (1 + _slip(forward_slip_fraction)) / k


def coil_locked_pitch_m(coil_diameter_m):
    """Pitch ``p = pi*D_coil`` of a coil/mandrel-locked source (drifts with coil diameter)."""
    return math.pi * _diameter('coil_diameter_m', coil_diameter_m)


def stretched_pitch_m(pitch_m, entry_thickness_m, exit_thickness_m):
    """Pitch after a later pass: ``p_out = p_in*h_in/h_out`` (volume constancy, no spread)."""
    p = _num('pitch_m', pitch_m, positive=True, hi=100.0)
    h0 = _num('entry_thickness_m', entry_thickness_m, positive=True, hi=0.1)
    h1 = _num('exit_thickness_m', exit_thickness_m, positive=True, hi=0.1)
    if h1 > h0:
        raise ValueError('exit_thickness_m must not exceed entry_thickness_m')
    return p * h0 / h1


def _observation_pair(index, item):
    if isinstance(item, dict):
        if set(item) - {'exit_speed_m_s', 'pitch_m'} or len(item) != 2:
            raise ValueError(f'observation {index} needs exactly keys exit_speed_m_s, pitch_m')
        speed, pitch = item['exit_speed_m_s'], item['pitch_m']
    elif isinstance(item, (tuple, list)) and len(item) == 2:
        speed, pitch = item
    else:
        raise ValueError(f'observation {index} must be (exit_speed_m_s, pitch_m) or a dict')
    return (_speed(speed, f'observation {index} exit_speed_m_s'),
            _num(f'observation {index} pitch_m', pitch, positive=True, hi=100.0))


def pitch_speed_exponent(observations):
    """Least-squares slope of ln(pitch) vs ln(exit speed); ~1 fixed frequency, ~0 roll-borne.

    Returns status == classification: 'FIXED_FREQUENCY' (slope >= 0.7),
    'SPEED_INDEPENDENT_PITCH' (|slope| <= 0.3) or 'INDETERMINATE'. Thresholds are the
    project-spec analyst choices, not literature values. If the ln(speed) spread is below
    ``MIN_LN_SPEED_SPREAD`` (ln 1.05, analyst choice) the slope is reported but the result is
    'INDETERMINATE' with flag SPEEDS_TOO_CLOSE_FOR_PITCH_SPEED_LAW.
    """
    if isinstance(observations, (str, bytes, dict)) or not hasattr(observations, '__iter__'):
        raise ValueError('observations must be a sequence of (exit_speed_m_s, pitch_m) pairs')
    pairs = [_observation_pair(i, item) for i, item in enumerate(observations)]
    if len(pairs) < 2:
        raise ValueError('at least two observations are required')
    xs = [math.log(u) for u, _ in pairs]
    ys = [math.log(p) for _, p in pairs]
    if not has_distinct_exit_speeds([u for u, _ in pairs]):
        raise ValueError('observations need at least two distinct exit speeds')
    distinct = len({round(x, 12) for x in xs})
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    intercept = my - slope * mx
    rms = math.sqrt(sum((y - intercept - slope * x) ** 2 for x, y in zip(xs, ys)) / len(xs))
    spread = max(xs) - min(xs)
    too_close = spread < MIN_LN_SPEED_SPREAD
    if too_close:
        status = 'INDETERMINATE'
        reasons = [f'Exit speeds span only {math.expm1(spread) * 100:.3g} % (< 5 %): the '
                   'speeds are too close together to determine a pitch-speed law; measure '
                   'pitch at two clearly different steady speeds. The fitted exponent '
                   f'{slope:.3g} is reported but not classified.']
    elif slope >= FIXED_FREQUENCY_MIN_SLOPE:
        status = 'FIXED_FREQUENCY'
        reasons = [f'Pitch rises with speed (exponent {slope:.3f} >= 0.7): consistent with a '
                   'fixed-frequency source such as a structural resonance or self-excited chatter.']
    elif abs(slope) <= SPEED_INDEPENDENT_MAX_ABS_SLOPE:
        status = 'SPEED_INDEPENDENT_PITCH'
        reasons = [f'Pitch roughly independent of speed (|exponent| {abs(slope):.3f} <= 0.3): '
                   'consistent with a roll-borne, order-locked or coil-locked source.']
    else:
        status = 'INDETERMINATE'
        reasons = [f'Exponent {slope:.3f} lies between the classification bands; mixed sources, '
                   'coil drift or measurement scatter are possible.']
    flags = []
    if len(pairs) == 2:
        flags.append('TWO_POINT_FIT_NO_RESIDUAL_CHECK')
    if too_close:
        flags.append('SPEEDS_TOO_CLOSE_FOR_PITCH_SPEED_LAW')
    if spread < math.log(1.2):
        flags.append('NARROW_SPEED_RANGE_BELOW_20_PERCENT')
    if slope > 1.3 and not too_close:
        flags.append('EXPONENT_ABOVE_UNITY_UNEXPLAINED')
    try:
        unit_pitch = math.exp(intercept)
    except OverflowError:
        unit_pitch = None
    if unit_pitch is not None and not (unit_pitch > 0 and math.isfinite(unit_pitch)):
        unit_pitch = None
    if unit_pitch is None:
        flags.append('UNIT_SPEED_PITCH_NOT_REPRESENTABLE')
    obs = [{'exit_speed_m_s': u, 'pitch_m': p, 'implied_frequency_hz': u / p} for u, p in pairs]
    return _checked({
        'status': status, 'classification': status,
        'slope': slope, 'intercept_ln_pitch': intercept,
        'pitch_at_unit_speed_m': unit_pitch, 'residual_rms_ln': rms,
        'observation_count': len(pairs), 'distinct_speed_count': distinct,
        'observations': obs, 'implied_frequency_hz': [o['implied_frequency_hz'] for o in obs],
        'thresholds': {'fixed_frequency_min_slope': FIXED_FREQUENCY_MIN_SLOPE,
                       'speed_independent_max_abs_slope': SPEED_INDEPENDENT_MAX_ABS_SLOPE,
                       'min_ln_speed_spread': MIN_LN_SPEED_SPREAD},
        'threshold_basis': 'ANALYST_CHOICE_PROJECT_SPEC (classification bands are not sourced); '
                           'min_ln_speed_spread = ln(1.05) is an ANALYST_THRESHOLD',
        'reasons': reasons, 'flags': flags,
        'limitations': ['Pitch-speed regression discriminates kinematic families only; it does '
                        'not identify which source within a family.',
                        'Coil-locked pitch drifts with coil diameter and can mimic intermediate '
                        'exponents if observations come from different coil positions.'],
        'sources': [SOURCES['kim_2012'], SOURCES['kruger_2019']]})


# --------------------------------------------------------------------------- 2.2 bearings
def bearing_defect_orders(elements, element_diameter_m, pitch_diameter_m, contact_angle_rad):
    """Nominal bearing defect orders (multiples of shaft frequency), Randall & Antoni 2011."""
    n = _int('elements', elements, lo=3, hi=1000)
    d = _num('element_diameter_m', element_diameter_m, positive=True, hi=2.0)
    pd = _num('pitch_diameter_m', pitch_diameter_m, positive=True, hi=5.0)
    phi = _num('contact_angle_rad', contact_angle_rad, nonnegative=True, hi=math.pi / 2,
               hi_open=True)
    if d >= pd:
        raise ValueError('element_diameter_m must be smaller than pitch_diameter_m')
    if n * d > math.pi * pd:
        raise ValueError('elements do not fit on the pitch circle (n*d > pi*D)')
    r = d / pd * math.cos(phi)
    return _checked({
        'status': 'NOMINAL_KINEMATIC_ORDERS',
        'geometry_ratio': r,
        'bpfo_order': n / 2 * (1 - r), 'bpfi_order': n / 2 * (1 + r),
        'ftf_order': (1 - r) / 2, 'bsf_order': pd / (2 * d) * (1 - r * r),
        'flags': [],
        'limitations': ['Nominal kinematics with no rolling-element slip; measured defect '
                        'frequencies typically deviate by a percent or two.',
                        'A rolling-element defect contacting both races repeats at 2 x BSF.'],
        'sources': [SOURCES['randall_antoni_2011']]})


# --------------------------------------------------------------------------- 2.3 catalogue
def _seq(name, value):
    if not isinstance(value, (tuple, list)):
        raise ValueError(f'{name} must be a tuple')
    return tuple(value)


def _keys(name, item, required):
    if not isinstance(item, dict) or set(item) != set(required):
        raise ValueError(f'{name} entries must be dicts with exactly keys {sorted(required)}')


# SPEC20 part 2: grinder chatter leaves n = f/n_roll marks per roll circumference
# [RG25 AB, RG26 AB, RG24 VP]; f = the vibration frequency when given, else the wheel rotation
# frequency (once-per-wheel-revolution forcing). The count need not be an integer: grinder
# chatter is a spiral on the roll and the strip carries its local pitch circumference/n.
GRINDER_SETTING_KEYS = ('wheel_rotation_hz', 'roll_rotation_hz', 'vibration_frequency_hz')
GRINDER_COUNT_BASIS = '[RG25 AB, RG26 AB, RG24 VP] n = f/n_roll'


def grinder_mark_count(g, index=0):
    """(count, how obtained, basis) of one validated ``grinder_marks`` entry."""
    if g.get('marks_per_circumference') is not None:
        return float(g['marks_per_circumference']), 'supplied', 'supplied count'
    nr = g['roll_rotation_hz']
    if g.get('vibration_frequency_hz') is not None:
        return (g['vibration_frequency_hz'] / nr,
                'computed from vibration frequency and roll speed', GRINDER_COUNT_BASIS)
    return (g['wheel_rotation_hz'] / nr, 'computed from wheel and roll speed',
            GRINDER_COUNT_BASIS)


def validate_grinder_mark(g, i):
    """One ``grinder_marks`` entry: ``roll`` and EITHER ``marks_per_circumference`` OR the
    grinder's last-pass settings (``roll_rotation_hz`` with ``wheel_rotation_hz`` and/or
    ``vibration_frequency_hz``)."""
    where = f'grinder_marks[{i}]'
    allowed = {'roll', 'marks_per_circumference'} | set(GRINDER_SETTING_KEYS)
    if not isinstance(g, dict) or 'roll' not in g or set(g) - allowed:
        raise ValueError(f'{where} must be a dict with roll and either marks_per_circumference '
                         'or wheel_rotation_hz / vibration_frequency_hz with roll_rotation_hz')
    if g['roll'] not in ('work_roll', 'backup_roll'):
        raise ValueError(f"{where}: grinder mark roll must be 'work_roll' or 'backup_roll'")
    count = g.get('marks_per_circumference')
    settings = {k: g.get(k) for k in GRINDER_SETTING_KEYS if g.get(k) is not None}
    if (count is None) == (not settings):
        raise ValueError(f'{where}: give exactly one of marks_per_circumference or the '
                         'grinder settings (roll_rotation_hz with wheel_rotation_hz or '
                         'vibration_frequency_hz)')
    if count is not None:
        _int(f'{where}.marks_per_circumference', count, lo=1, hi=100000)
        return
    if 'roll_rotation_hz' not in settings or len(settings) < 2:
        raise ValueError(f'{where}: the grinder settings need roll_rotation_hz and '
                         'wheel_rotation_hz or vibration_frequency_hz')
    for k, v in settings.items():
        _num(f'{where}.{k}', v, positive=True, hi=1e5)


@dataclass(frozen=True)
class MillKinematics:
    """Rotating-element geometry of one stand; diameters in m, all optional lists as tuples."""
    work_roll_diameter_m: float
    backup_roll_diameter_m: float
    gear_meshes: tuple = ()
    bearings: tuple = ()
    grinder_marks: tuple = ()
    deflector_roll_diameters_m: tuple = ()
    entry_coil_diameter_m: float | None = None
    exit_coil_diameter_m: float | None = None
    structural_modes_hz: tuple = ()
    # SPEC30 package 9: (top, bottom) when a roll set enters two backup rolls that differ; empty
    # otherwise (one backup roll of backup_roll_diameter_m, today's catalogue)
    backup_roll_diameters_m: tuple = ()
    # issue 95: rolls outside the roll gap that touch the strip or the coil, as dicts
    # {'place': 'ironing' | 'entry', 'name': text, 'diameter_m': D}. 'ironing': the ironing roll
    # on the wound strip (pitch pi*D, no forward slip); 'entry': a roll the strip turns before
    # the roll gap (pitch pi*D stretched by h_in/h_out onto the exit strip)
    outside_rolls: tuple = ()

    def validate(self):
        dw = _diameter('work_roll_diameter_m', self.work_roll_diameter_m)
        db = _diameter('backup_roll_diameter_m', self.backup_roll_diameter_m)
        if db < dw:
            raise ValueError('backup_roll_diameter_m must be >= work_roll_diameter_m (four-high)')
        pair = tuple(self.backup_roll_diameters_m)
        if pair and (len(pair) != 2 or any(_diameter('backup_roll_diameters_m', d) < dw
                                           for d in pair)):
            raise ValueError('backup_roll_diameters_m must be (top, bottom), each >= '
                             'work_roll_diameter_m')
        names = set()

        def unique(kind, label):
            key = (kind, label)
            if key in names:
                raise ValueError(f'duplicate {kind} name {label!r}')
            names.add(key)

        for g in _seq('gear_meshes', self.gear_meshes):
            _keys('gear_meshes', g, ('name', 'teeth', 'shaft_speed_ratio_to_work_roll'))
            unique('gear', _name('gear name', g['name']))
            _int('gear teeth', g['teeth'], lo=1, hi=10000)
            _num('shaft_speed_ratio_to_work_roll', g['shaft_speed_ratio_to_work_roll'],
                 positive=True, hi=1000.0)
        for b in _seq('bearings', self.bearings):
            _keys('bearings', b, ('name', 'shaft', 'elements', 'element_diameter_m',
                                  'pitch_diameter_m', 'contact_angle_rad'))
            unique('bearing', _name('bearing name', b['name']))
            if b['shaft'] not in ('work_roll', 'backup_roll'):
                raise ValueError("bearing shaft must be 'work_roll' or 'backup_roll'")
            bearing_defect_orders(b['elements'], b['element_diameter_m'], b['pitch_diameter_m'],
                                  b['contact_angle_rad'])
        for i, g in enumerate(_seq('grinder_marks', self.grinder_marks)):
            validate_grinder_mark(g, i)
        for i, d in enumerate(_seq('deflector_roll_diameters_m', self.deflector_roll_diameters_m)):
            _diameter(f'deflector_roll_diameters_m[{i}]', d)
        for i, r in enumerate(_seq('outside_rolls', self.outside_rolls)):
            _keys('outside_rolls', r, ('place', 'name', 'diameter_m'))
            if r['place'] not in OUTSIDE_ROLL_PLACES:
                raise ValueError(f'outside_rolls[{i}].place must be one of {OUTSIDE_ROLL_PLACES}')
            _name(f'outside_rolls[{i}].name', r['name'])
            _diameter(f'outside_rolls[{i}].diameter_m', r['diameter_m'])
        for label in ('entry_coil_diameter_m', 'exit_coil_diameter_m'):
            if getattr(self, label) is not None:
                _diameter(label, getattr(self, label))
        for m in _seq('structural_modes_hz', self.structural_modes_hz):
            _keys('structural_modes_hz', m, ('name', 'frequency_hz', 'family'))
            unique('mode', _name('mode name', m['name']))
            _num('mode frequency_hz', m['frequency_hz'], positive=True, hi=1e5)
            _name('mode family', m['family'])


def _entry(id_, description, kind, frequency_hz, pitch_m, law, order, group, sources,
           family=None):
    return {'id': id_, 'description': description, 'kind': kind,
            'frequency_hz': frequency_hz, 'strip_pitch_m': pitch_m, 'pitch_speed_law': law,
            'order_of_work_roll_rotation': order, 'source_group': group, 'family': family,
            'sources': list(sources)}


def source_catalogue(mill, exit_speed_m_s, forward_slip_fraction, *,
                     entry_exit_thickness_ratio=None):
    """Candidate periodic sources with frequency and strip pitch at this exit speed.

    ``entry_exit_thickness_ratio`` (h_in/h_out of this pass, optional) is needed only to put
    an entry-coil-locked source onto the exit strip; without it that entry has
    ``frequency_hz`` and ``strip_pitch_m`` set to None.
    """
    if not isinstance(mill, MillKinematics):
        raise ValueError('mill must be a MillKinematics')
    mill.validate()
    ux = _speed(exit_speed_m_s)
    f = _slip(forward_slip_fraction)
    ratio = None
    if entry_exit_thickness_ratio is not None:
        ratio = _num('entry_exit_thickness_ratio', entry_exit_thickness_ratio, lo=1.0, hi=100.0)
    dw, db = float(mill.work_roll_diameter_m), float(mill.backup_roll_diameter_m)
    vr = ux / (1 + f)
    fwr = vr / (math.pi * dw)
    fbr = vr / (math.pi * db)
    order_src = [SOURCES['kruger_2019'], SOURCES['kim_2012']]
    out = []

    def locked(id_, desc, order_wr, group, extra_sources=()):
        freq = order_wr * fwr
        out.append(_entry(id_, desc, KIND_ORDER_LOCKED, freq, ux / freq, LAW_INDEPENDENT,
                          order_wr, group, order_src + list(extra_sources)))

    locked('work_roll_1x', 'Work roll 1x rotation (eccentricity, single roll mark)', 1.0,
           'work_roll')
    locked('work_roll_2x', 'Work roll 2x rotation (ovality, spindle/coupling misalignment)',
           2.0, 'work_roll')
    # SPEC30 package 9: with two backup rolls that differ, each roll's entries (ids ending in
    # ':top' and ':bottom'); otherwise today's entries of the one backup roll
    burs = ([('', db)] if len(mill.backup_roll_diameters_m) != 2 else
            [(f':{n}', float(d)) for n, d in zip(('top', 'bottom'), mill.backup_roll_diameters_m)])
    for sfx, d in burs:
        who = 'Backup roll' if not sfx else f'{sfx[1:].capitalize()} backup roll'
        locked(f'backup_roll_1x{sfx}', f'{who} 1x rotation (eccentricity, single roll mark)',
               dw / d, 'backup_roll')
        locked(f'backup_roll_2x{sfx}', f'{who} 2x rotation (ovality)', 2 * dw / d,
               'backup_roll')
    for g in mill.gear_meshes:
        order = g['teeth'] * float(g['shaft_speed_ratio_to_work_roll'])
        locked(f"gear_mesh:{g['name'].strip()}",
               f"Gear mesh {g['name'].strip()} ({g['teeth']} teeth x shaft frequency)",
               order, 'gear_mesh')
    for b in mill.bearings:
        orders = bearing_defect_orders(b['elements'], b['element_diameter_m'],
                                       b['pitch_diameter_m'], b['contact_angle_rad'])
        label = b['name'].strip()
        for sfx, d in ([('', dw)] if b['shaft'] == 'work_roll' else burs):
            scale = dw / d
            on = '' if not sfx else f' ({sfx[1:]} backup roll)'
            for key, desc, mult in (('bpfo', 'outer-race defect (BPFO)', orders['bpfo_order']),
                                    ('bpfi', 'inner-race defect (BPFI)', orders['bpfi_order']),
                                    ('2x_bpfi', 'inner-race defect 2nd harmonic (2xBPFI)',
                                     2 * orders['bpfi_order']),
                                    ('bsf', 'rolling-element spin (BSF)', orders['bsf_order']),
                                    ('ftf', 'cage (FTF)', orders['ftf_order'])):
                locked(f'bearing:{label}:{key}{sfx}', f"{b['shaft']} bearing {label} {desc}{on}",
                       mult * scale, 'bearing',
                       [SOURCES['randall_antoni_2011'], SOURCES['innoval']])
    for i, g in enumerate(mill.grinder_marks):
        n, how, _ = grinder_mark_count(g, i)
        text = (f"{g['marks_per_circumference']} grinder/chatter marks per circumference on the "
                f"{g['roll']}" if how == 'supplied' else
                f"{n:.4g} grinder/chatter marks per circumference on the {g['roll']} ({how})")
        for sfx, d in ([('', dw)] if g['roll'] == 'work_roll' else burs):
            on = '' if not sfx else f' ({sfx[1:]} backup roll)'
            locked(f"grinder_marks:{g['roll']}:{i}{sfx}", text + on, n * (dw / d),
                   'grinder_marks')
    for i, d in enumerate(mill.deflector_roll_diameters_m):
        d = float(d)
        freq = ux / (math.pi * d)
        out.append(_entry(f'deflector_roll:{i}',
                          f'Exit-side deflector roll {i} 1x rotation (D = {d:g} m)',
                          KIND_ORDER_LOCKED, freq, math.pi * d, LAW_INDEPENDENT,
                          freq / fwr, 'deflector_roll', order_src))
    k_entry = 0
    for r in mill.outside_rolls:                # issue 95: rolls outside the roll gap
        d = float(r['diameter_m'])
        if r['place'] == 'ironing':
            freq = ux / (math.pi * d)
            out.append(_entry('ironing_roll', f'Ironing roll 1x rotation on the wound strip '
                              f'(D = {d:g} m)', KIND_ORDER_LOCKED, freq, math.pi * d,
                              LAW_INDEPENDENT, freq / fwr, 'ironing_roll',
                              [SOURCES['kim_2012'], SOURCES['gbt_26492']]))
            continue
        pitch = None if ratio is None else math.pi * d * ratio
        out.append(_entry(f'entry_roll:{k_entry}',
                          f'Entry-side roll {r["name"].strip()} 1x rotation (D = {d:g} m), pitch '
                          'stretched by h_in/h_out onto the exit strip', KIND_ORDER_LOCKED,
                          None if pitch is None else ux / pitch, pitch, LAW_INDEPENDENT,
                          None if pitch is None else (ux / pitch) / fwr, 'entry_roll',
                          [SOURCES['kim_2012'], SOURCES['gbt_26492']]))
        k_entry += 1
    if mill.exit_coil_diameter_m is not None:
        d = float(mill.exit_coil_diameter_m)
        out.append(_entry('exit_coil', 'Exit coil / mandrel 1x rotation at the current coil '
                          'diameter', KIND_COIL_LOCKED, ux / (math.pi * d), math.pi * d,
                          LAW_COIL, None, 'coil', [SOURCES['kim_2012'], SOURCES['mucsi_2018']]))
    if mill.entry_coil_diameter_m is not None:
        d = float(mill.entry_coil_diameter_m)
        pitch = None if ratio is None else math.pi * d * ratio
        out.append(_entry('entry_coil', 'Entry (pay-off) coil 1x rotation at the current coil '
                          'diameter, pitch stretched by h_in/h_out onto the exit strip',
                          KIND_COIL_LOCKED, None if pitch is None else ux / pitch, pitch,
                          LAW_COIL, None, 'coil', [SOURCES['kim_2012'], SOURCES['mucsi_2018']]))
    for m in mill.structural_modes_hz:
        freq = float(m['frequency_hz'])
        out.append(_entry(f"structural_mode:{m['name'].strip()}",
                          f"Structural mode {m['name'].strip()} ({freq:g} Hz)",
                          KIND_FIXED_FREQUENCY, freq, ux / freq, LAW_PROPORTIONAL, None,
                          'structural_mode', [SOURCES['kim_2012'], SOURCES['innoval']],
                          family=m['family'].strip()))
    return _checked(out)


MATCH_TOLERANCE_FRACTION = 0.08      # the catalogue listing's tolerance


def match_observed_pitch(catalogue, pitch_m, tolerance_fraction=MATCH_TOLERANCE_FRACTION):
    """Catalogue entries whose pitch is within tolerance of the observed pitch.

    Adds ``relative_pitch_mismatch = |p_entry - p_obs|/p_obs`` to copies of matching entries,
    sorted by it; entries with no pitch (``strip_pitch_m`` None) are skipped.
    """
    if not isinstance(catalogue, (list, tuple)):
        raise ValueError('catalogue must be a list of source_catalogue entries')
    p = _num('pitch_m', pitch_m, positive=True, hi=100.0)
    tol = _num('tolerance_fraction', tolerance_fraction, positive=True, hi=1.0, hi_open=True)
    hits = []
    for entry in catalogue:
        if not isinstance(entry, dict) or 'strip_pitch_m' not in entry or 'id' not in entry:
            raise ValueError('catalogue entries must be dicts from source_catalogue')
        if entry['strip_pitch_m'] is None:
            continue
        mismatch = abs(entry['strip_pitch_m'] - p) / p
        if mismatch <= tol:
            hit = dict(entry)
            hit['relative_pitch_mismatch'] = mismatch
            hits.append(hit)
    hits.sort(key=lambda e: e['relative_pitch_mismatch'])
    return _checked(hits)


# ------------------------------------------ a spacing against a turning part (issue 100, item 14)
# The sources whose strip spacing carries the forward slip: everything that turns with the rolls
# of the gap. A deflector, ironing or entry-side roll and a coil turn with the strip itself.
SLIP_CARRYING_GROUPS = ('work_roll', 'backup_roll', 'gear_mesh', 'bearing', 'grinder_marks')
FIT_SHARP, FIT_RANGE, FIT_NONE = 'sharp', 'within_slip_range', 'none'
FIT_RANK = {FIT_SHARP: 0, FIT_RANGE: 1, FIT_NONE: 2}
FIT_REASONS = {
    FIT_SHARP: 'within the tolerance of the expected spacing',
    FIT_RANGE: 'between the spacing without forward slip and the one with the model slip, which '
               'is not reliable here (the tolerance added at each end)',
    FIT_NONE: 'outside the tolerance'}


def spacing_fit(source, slip, pitch_m, tolerance_fraction):
    """How an observed spacing fits one turning part: the one rule of every such comparison.

    ``source``: ``strip_pitch_m`` (the spacing expected with the slip in use) and
    ``source_group`` (``SLIP_CARRYING_GROUPS`` carry the slip), as a ``source_catalogue`` entry
    has them. ``slip``: ``{'used', 'model', 'trusted'}``: the slip ``strip_pitch_m`` was formed
    with, the roll-gap model's slip, and whether that is trusted; ``'high'`` (default: the
    model's) is the upper end of the range of a slip that is not.

    Sharp: within the tolerance of ``strip_pitch_m``. Where the slip is not trusted and the
    source carries it, there is no one expected spacing and so no sharp fit (council review of
    2026-12-29, finding 3): a spacing fits within the range from zero slip to the model's slip,
    the tolerance added at both ends, the end at the model's slip counting no more than any
    other place in it. ``mismatch`` is against ``strip_pitch_m``, ``deviation`` the distance
    from the expected value or range; both are shares of the observed spacing.
    """
    p = _num('pitch_m', pitch_m, positive=True)
    tol = _num('tolerance_fraction', tolerance_fraction, positive=True, hi=1.0, hi_open=True)
    expected = source['strip_pitch_m']
    mismatch = abs(expected - p) / p
    ends = None
    if not slip['trusted'] and source['source_group'] in SLIP_CARRYING_GROUPS:
        zero = expected / (1 + slip['used'])
        ends = sorted((zero, zero * (1 + slip.get('high', slip['model']))))
    deviation = mismatch if ends is None else max(ends[0] - p, p - ends[1], 0.0) / p
    fit = FIT_NONE if deviation > tol else FIT_SHARP if ends is None else FIT_RANGE
    return _checked({'fit': fit, 'expected_pitch_m': expected, 'expected_range_m': ends,
                     'mismatch': mismatch, 'deviation': deviation, 'reason': FIT_REASONS[fit]})


def _mm_words(x_m):
    """A spacing in mm: whole from 100 mm up (thousands commas), else three figures."""
    x = x_m * 1e3
    return f'{x:,.0f} mm' if x >= 99.95 else f'{x:.3g} mm'


def _and(parts):
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


PART_WORDS = {'work_roll': 'the work roll', 'backup_roll': 'the backup roll'}
_BEARING_WORDS = {'bpfo': 'outer race', 'bpfi': 'inner race',
                  '2xbpfi': 'inner race, twice per pass of a roller', 'bsf': 'rolling element',
                  'ftf': 'cage'}


def _part_words(part):
    """A roll, or a gear, bearing or spindle source of the catalogue by its id, in words."""
    if part in PART_WORDS:
        return PART_WORDS[part]
    if part == 'work_roll_2x':
        return 'a spindle or coupling (twice per work-roll turn)'
    kind, _, rest = part.replace('2x_bpfi', '2xbpfi').replace('_', ' ').partition(':')
    if kind == 'gear mesh':
        return f'the gear mesh {rest}'
    bits = rest.split(':')
    side = f', {bits.pop()} backup roll' if bits[-1] in ('top', 'bottom') else ''
    return f'the bearing {":".join(bits[:-1])} ({_BEARING_WORDS[bits[-1]]}{side})'


_COUNT_WORDS = ('one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight')
_MARK_CAUSES = {'work_roll_borne_marks': 'the mark on a work roll',
                'backup_roll_borne_marks': 'the mark on a backup roll'}


def tie_break_words(tb):
    """One sentence on why a cause is listed before another with the same score (issue 100:
    ``order_tie_break`` of a hypothesis), '' without one."""
    if not tb:
        return ''
    n, m = (_COUNT_WORDS[int(x) - 1] if x == int(x) and 1 <= x <= 8 else f'{x:.4g}'
            for x in (tb['marks_per_turn'], tb['before_marks_per_turn']))
    return (f'Listed before {_MARK_CAUSES[tb["before"]]}, which has the same score: it needs {n} '
            f'mark{"" if n == "one" else "s"} per turn, the other {m}.')


def strip_map_range(result):
    """The predicted marks of the strip map as ranges (issue 100), None where the map has one
    predicted spacing: the cause it draws fits only between no slip and the most slip, so
    mark k lies between k times either spacing. A view of the result, page and report.

    ``bands_m``: the ranges of marks 1, 2, ... up to the end of the strip or, before it, up to
    the last that does not overlap the next drawn one; ``caption`` and ``text_alternative``."""
    sm = result.get('strip_map') or {}
    h = next((h for h in result.get('hypotheses') or []
              if h['id'] == sm.get('hypothesis_id')), None)
    sr = next((e['slip_range'] for e in (h or {}).get('evidence') or [] if e.get('slip_range')),
              None)
    if not sr or sr['fit'] != FIT_RANGE or not sm.get('strip_length_m'):
        return None
    lo, hi = sr['pitch_zero_slip_m'], sr.get('pitch_high_slip_m', sr['pitch_model_slip_m'])
    top = (f'the forward slip a producer plans with at this thickness ({_mm_words(hi)})'
           if 'high_slip' in sr else
           f'the model\'s slip ({_mm_words(hi)}, not reliable at this thickness)')
    bands, overlap, k = [], False, 1
    while k * lo <= sm['strip_length_m']:
        if k > 1 and (k - 1) * hi >= k * lo:
            overlap = True
            break
        bands.append([k * lo, k * hi])
        k += 1
    caption = f'Shaded bands: between no slip ({_mm_words(lo)}) and {top}.'
    if overlap:
        caption += (f' Only the first {len(bands)} are drawn: after that they overlap.'
                    if len(bands) > 1 else ' Only the first is drawn: after that they overlap.')
    seen = sm.get('observed_pitch_m')
    text = ((f'Measured marks every {_mm_words(seen)}. ' if seen else '')
            + 'Expected marks, counted from the first: '
            + '; '.join(f'mark {i} from {_mm_words(a)} to {_mm_words(b)}'
                        for i, (a, b) in enumerate(bands, 1)) + '. ' + caption)
    return {'range_m': [lo, hi], 'range_words': f'{_mm_words(lo)} to {_mm_words(hi)}',
            'bands_m': bands, 'caption': caption, 'text_alternative': text}


def slip_range_words(sr):
    """The sentences of an evidence item's ``slip_range`` (page and report): ``seen``, ``model``
    (the spacing without slip, the slip, the spacing with it, how the observation lies) and
    ``expects``."""
    obs = sr['observations']
    lo, mid = _mm_words(sr['pitch_zero_slip_m']), _mm_words(sr['pitch_model_slip_m'])
    plan = sr.get('high_slip')              # SPEC29 A12 fix 3: the producer's planned slip
    hi = mid if plan is None else _mm_words(sr['pitch_high_slip_m'])
    top = 'the model\'s slip' if plan is None else 'the slip a producer plans with'
    tol = f'{sr["tolerance_fraction"] * 100:g} %'
    vib = sr.get('vibration_hz')
    seen = []
    if obs:
        seen.append(('mark spacing ' if len(obs) == 1 else 'mark spacings ') + _and(
            [f'{_mm_words(o["pitch_m"])} at {o["exit_speed_m_s"] * 60:.4g} m/min' for o in obs]))
    if vib is not None:
        seen.append(f'vibration {vib:.4g} Hz')
    seen = '; '.join(seen)
    n = sr['marks_per_turn']
    part = _part_words(sr['part'])
    would = f'they would be {mid} apart'
    if sr['part'] not in PART_WORDS:
        head = (f'{part[:1].upper()}{part[1:]} would leave marks {lo} apart without slip')
    elif n == 1:
        head, would = f'One turn of {part} is {lo}', f'it would be {mid}'
    else:
        head = (f'One turn of {part} is {_mm_words(sr["circumference_m"])}, so {n:.4g} marks per '
                f'turn are {lo} apart')
    model = (f'{head}; with the model\'s forward slip ({sr["model_slip"] * 100:.0f} %, not '
             f'reliable at this thickness) {would}'
             + ('' if plan is None else f'; with the {plan * 100:.0f} % a producer plans with at '
                f'this thickness, {hi}') + '. ')
    if vib is not None:
        what, lies, are = 'What you measured', 'lies', 'is'
    elif len(obs) == 1:
        what, lies, are = 'Your spacing', 'lies', 'is'
    elif len({o['fit'] for o in obs}) == 1:
        what, lies, are = 'Your spacings', 'lie', 'are'
    else:                           # the least favourable measurement decides
        what, lies, are = 'The spacing that fits least', 'lies', 'is'
    if sr['fit'] == FIT_SHARP:
        model += (f'{what} {are} within {tol} of the spacing '
                  + ('with the model\'s slip' if sr['used_slip'] else 'without slip')
                  + ': matches.')
    elif sr['fit'] == FIT_RANGE:
        model += (f'{what} {lies} in between: partly matches.' if sr['deviation'] <= 0.005 else
                  f'{what} {lies} within {tol} of this range: partly matches.')
    else:
        model += f'{what} {lies} outside {lo} to {hi}, by more than {tol}.'
    return {'seen': seen[:1].upper() + seen[1:] + '.', 'model': model,
            'expects': f'a spacing from {lo} (no slip) to {hi} ({top}), within {tol} '
                       'at each end' + (', with the same number of marks per turn for every '
                                        'spacing' if sr['part'] in PART_WORDS else '') + '.'}


def resonance_speeds(mill, forward_slip, mode_frequency_hz):
    """Exit speed at which each order-locked source crosses a structural mode.

    Order-locked pitch is speed independent, so ``u_res = F_mode * p``; marks printed there
    have pitch ``p`` (forced/resonant fifth-octave mechanism with possible regeneration via
    backup-roll marking). Sorted by resonant speed.
    """
    fmode = _num('mode_frequency_hz', mode_frequency_hz, positive=True, hi=1e5)
    out = []
    for e in source_catalogue(mill, 1.0, forward_slip):
        # issue 95: a roll outside the roll gap marks the strip; it does not drive the stand
        if e['kind'] != KIND_ORDER_LOCKED or e['source_group'] in OUTSIDE_ROLL_GROUPS:
            continue
        speed = fmode * e['strip_pitch_m']
        out.append({'id': e['id'], 'description': e['description'],
                    'order_of_work_roll_rotation': e['order_of_work_roll_rotation'],
                    'mode_frequency_hz': fmode, 'resonant_exit_speed_m_s': speed,
                    'strip_pitch_m': e['strip_pitch_m'],
                    'within_speed_envelope': speed <= MAX_EXIT_SPEED_M_S})
    out.sort(key=lambda e: e['resonant_exit_speed_m_s'])
    return _checked(out)


# --------------------------------------------------------------------------- 2.4 material
def bending_surface_strain(thickness_m, roll_or_coil_diameter_m):
    """Outer-fibre bending strain ``t/D`` of strip wrapped on a roll/coil of diameter D."""
    t = _num('thickness_m', thickness_m, positive=True, hi=0.1)
    d = _diameter('roll_or_coil_diameter_m', roll_or_coil_diameter_m)
    if t >= d:
        raise ValueError('thickness_m must be smaller than the diameter')
    return t / d


def yield_point_bending_window(thickness_m, diameter_m, yield_stress_pa, youngs_modulus_pa,
                               luders_strain, tension_stress_pa):
    """Is bending over diameter D inside the discontinuous-yield window? (Al-Mg, O temper)."""
    eps_b = bending_surface_strain(thickness_m, diameter_m)
    t = float(thickness_m)
    e = _num('youngs_modulus_pa', youngs_modulus_pa, lo=1e9, hi=1e12)
    sy = _num('yield_stress_pa', yield_stress_pa, positive=True)
    if sy >= e:
        raise ValueError('yield_stress_pa must be far below youngs_modulus_pa')
    el = _num('luders_strain', luders_strain, nonnegative=True, hi=0.1)
    st = _num('tension_stress_pa', tension_stress_pa, nonnegative=True)
    if st >= sy:
        raise ValueError('tension_stress_pa must be below yield_stress_pa (strip would yield '
                         'in tension alone)')
    eps_y = sy / e
    onset = max(eps_y - st / e, 0.0)
    plateau_end = eps_y + el
    if eps_b < onset:
        status = 'ELASTIC_NO_YIELD'
        reasons = [f'Bending strain {eps_b:.3e} is below the yield onset {onset:.3e}.']
    elif eps_b <= plateau_end:
        status = 'IN_YIELD_POINT_WINDOW'
        reasons = [f'Bending strain {eps_b:.3e} lies between onset {onset:.3e} and the plateau '
                   f'end {plateau_end:.3e}: discontinuous yielding, kinks (coil breaks) or '
                   'Luders bands are possible if the material has a yield point.']
    else:
        status = 'BEYOND_PLATEAU_UNIFORM_YIELD'
        reasons = [f'Bending strain {eps_b:.3e} exceeds the plateau end {plateau_end:.3e}: '
                   'the outer fibre yields through the plateau (uniform yielding).']
    reasons.append('Bending strain t/D falls as gauge thins, so bending-type yield-point marks '
                   'become less likely at thinner gauge: the opposite trend to chatter.')
    return _checked({
        'status': status, 'bending_surface_strain': eps_b, 'yield_strain': eps_y,
        'onset_strain': onset, 'plateau_end_strain': plateau_end,
        'window_min_diameter_m': t / plateau_end,
        'window_max_diameter_m': None if onset == 0 else t / onset,
        'reasons': reasons,
        'flags': ['REQUIRES_YIELD_POINT_MATERIAL_SEE_LUDERS_SUSCEPTIBILITY']
                 + (['TENSION_ALONE_REACHES_YIELD_ONSET_ZERO'] if onset == 0 else []),
        'limitations': ['Elastic-perfectly-plastic outer fibre; neutral axis at mid-thickness.',
                        'Tension lowers the onset but the plateau end is kept at eps_y + eps_L '
                        'as in the project spec.',
                        'Only says whether the strain path crosses the plateau; the material '
                        'must actually show a yield point (see luders_susceptibility).'],
        'threshold_basis': 'Material constants supplied by the caller; window bounds follow '
                           'from them (no analyst threshold).',
        'sources': [SOURCES['aa_qca1'], SOURCES['de_codes_2011'], SOURCES['reynolds_patent'],
                    SOURCES['mucsi_2018']]})


def _alloy_series(alloy):
    m = re.search(r'(?<!\d)([1-8])\d{3}(?!\d)', alloy)
    return int(m.group(1)) if m else None


def hard_al_mg(alloy, magnesium_wt_pct=None):
    """Whether the tool applies the herringbone band to this alloy: 'yes', 'no' or 'not_known'.

    A 5xxx designation (any prefix or brackets around it): the magnesium entered decides (at or
    above ``MG_SUSCEPTIBLE_WT_PCT``), else the list ``HARD_AL_MG_ALLOYS``; a 5xxx alloy that is
    not listed is not known. Another four-digit designation: no, whatever its magnesium. Without
    a designation: a chemical name ("AlMg3"), else the magnesium entered, else not known."""
    text = str(alloy or '')
    m = re.search(r'(?<!\d)([1-8]\d{3})(?!\d)', text)
    mg = magnesium_wt_pct
    if m is None and mg is None:
        c = re.match(r'\s*Al\s?Mg\s?(\d+(?:[.,]\d+)?)', text, re.I)
        mg = float(c.group(1).replace(',', '.')) if c else None
    if m is not None and m.group(1)[0] != '5':
        return 'no'
    if mg is not None:
        return 'yes' if mg >= MG_SUSCEPTIBLE_WT_PCT else 'no'
    return 'yes' if m is not None and m.group(1) in HARD_AL_MG_ALLOYS else 'not_known'


# the temper answer names the delivered product, not the strip in the roll gap [JA-1, JA-2: O and
# H2x are annealed after the last pass]; said with every status that rests on it
DELIVERED_TEMPER_REASON = (
    'The temper is that of the delivered product. Foil delivered annealed or partly annealed is '
    'annealed after its last pass; in the pass it is strain hardened and has no yield point. So '
    'this item applies to marks made after that anneal (separator, slitter, leveller, customer), '
    'not to marks made in the pass. The tool cannot tell which.')
# beside the words of ``after_mill``: a zero typed for the letter O, and words that do not say
# whether the strip was only rolled (H14) or also partly annealed (H24). ``after_mill`` leaves the
# second out on purpose (L-SET-23); here they stay open
ZERO_FOR_O = '0'
SEMI_HARD_WORDS = ('semi hard', 'half hard')


def temper_state(temper):
    """What the delivered temper says of a heating after the last pass: ``'annealed'`` (O),
    ``'partly_annealed'`` (H21 to H28), ``'semi_hard'``, ``'lacquer_cured'`` (H41 to H48), or
    None. The words are those of ``after_mill``."""
    if not isinstance(temper, str):
        return None
    t = temper.strip().upper()
    if t.startswith('O') or t == ZERO_FOR_O or after_mill.is_soft(temper):
        return 'annealed'
    if re.match(r'H[ -]?2[1-8]', t) or after_mill.is_partly_annealed(temper):
        return 'partly_annealed'
    if re.match(r'H[ -]?4[1-8]', t):
        return 'lacquer_cured'
    return 'semi_hard' if ' '.join(t.casefold().replace('-', ' ').split()) in SEMI_HARD_WORDS \
        else None


def _annealed_outside_5xxx(alloy, mg, gs):
    """(status, reason) of annealed (O) strip outside 5xxx with less than 2 % magnesium, by its
    grain size. The limits are compared with a relative tolerance: 15 um typed in the app is
    1.4999999999999999e-05 m."""
    m = re.search(r'(?<!\d)([1-8]\d{3})(?!\d)', alloy)
    some_mg = (mg >= YIELD_POINT_SOME_MG_WT_PCT if mg is not None else
               m is not None and m.group(1) in SOME_MG_ALLOYS)
    if gs is None:
        return ('UNLIKELY_GRAIN_SIZE_NOT_ENTERED',
                'Annealed strip outside 5xxx: in the sources read a yield point appears only with '
                'very fine grains or subgrains; no grain size is entered. Two answers would decide '
                'it: the grain size, or the yield-point elongation from a tensile test.')
    size = f'Annealed strip outside 5xxx with grain size {gs * 1e6:.3g} um: '
    if gs < YIELD_POINT_FINE_GRAIN_M * (1 - 1e-9):
        return 'POSSIBLE_VERY_FINE_GRAIN', size + (
            'below 3 um a yield point is published for commercially pure aluminium and, in the '
            'recovered state, for Al-Fe and Al-Fe-Mn (laboratory tests).')
    if gs < YIELD_POINT_COARSE_GRAIN_M * (1 - 1e-9):
        return 'UNLIKELY_FINE_GRAIN_SOURCES_DISAGREE', size + (
            'between 3 and 15 um the published sources disagree; the one test on annealed Al-Fe-Si '
            'foil in this range (5 to 10 um) showed none. A tensile test decides.')
    size += 'from 15 um on no source read shows a yield point without magnesium '
    if some_mg:
        return 'UNLIKELY_SOME_MAGNESIUM', size + (
            '(the 15 um line is this tool\'s choice); magnesium in solution adds to the effect '
            '(from 0.5 wt% on, our reading).')
    return 'NOT_SUSCEPTIBLE_ALLOY', size + '(the 15 um line is this tool\'s choice).'


def luders_susceptibility(alloy, temper, magnesium_wt_pct=None, grain_size_m=None, *,
                          prior_cold_work_fraction=None, luders_strain=None):
    """Rule-based Type A Luders susceptibility of an aluminium sheet (no probabilities).

    A yield-point strain above zero (``luders_strain``, a tensile test) decides for any alloy and
    temper; zero may stand for "not known" and is not read. Outside 5xxx the grain size decides
    in O temper; the partly annealed tempers H21 to H28 and the lacquer-cured H41 to H48 stay open
    for every alloy (``temper_state``)."""
    alloy = _name('alloy', alloy)
    temper_raw = _name('temper', temper)
    t = temper_raw.upper()
    mg = None if magnesium_wt_pct is None else _num('magnesium_wt_pct', magnesium_wt_pct,
                                                     nonnegative=True, hi=15.0)
    gs = None if grain_size_m is None else _num('grain_size_m', grain_size_m, positive=True,
                                                 hi=5e-3)
    cw = None if prior_cold_work_fraction is None else _num(
        'prior_cold_work_fraction', prior_cold_work_fraction, nonnegative=True, hi=0.99)
    el = None if luders_strain is None else _num('luders_strain', luders_strain,
                                                 nonnegative=True, hi=0.1)
    series = _alloy_series(alloy)
    al_mg = series == 5 or (mg is not None and mg >= MG_SUSCEPTIBLE_WT_PCT)
    reasons, flags = [], []
    if series == 5 and mg is not None and mg < MG_SUSCEPTIBLE_WT_PCT:
        flags.append('LOW_MAGNESIUM_5XXX_RULE_APPLIED_BY_SERIES')
    state = temper_state(temper_raw)
    soft = state == 'annealed'
    # annealed strip outside 5xxx: by its grain size
    annealed = (_annealed_outside_5xxx(alloy, mg, gs)
                if soft and not al_mg and (series is not None or mg is not None)
                else None)
    if el:
        status = 'SUSCEPTIBLE_MEASURED'
        reasons.append(f'A yield-point elongation of {el:.4f} was entered from a tensile test: it '
                       'decides for strip in the state that was tested, whatever the alloy and '
                       'temper.')
    elif t.startswith('H') and state is None:
        status = 'NOT_SUSCEPTIBLE_COLD_WORKED'
        reasons.append(f'Temper {temper_raw} is strain hardened; cold work of about 1-2 % '
                       'removes the yield plateau.')
        if t.startswith('H111') or t.startswith('H112'):
            flags.append('LIGHT_STRAIN_HARDENING_TEMPER_VERIFY')
    elif cw is not None and cw >= COLD_WORK_SUPPRESSION_FRACTION:
        status = 'NOT_SUSCEPTIBLE_COLD_WORKED'
        reasons.append(f'Prior cold work/stretch {cw:.3f} >= 0.01 removes the yield plateau.')
    elif state == 'lacquer_cured':
        status = 'INDETERMINATE_LACQUER_CURED'
        reasons.append(f'Temper {temper_raw} is strain hardened and then heated when the lacquer is '
                       'cured, which can anneal it part of the way: the temper does not rule a '
                       'yield point out (our reading). A tensile test decides.')
        reasons.append('The lacquer is cured after the last pass: this does not apply to marks '
                       'made in the pass.')
    elif state in ('partly_annealed', 'semi_hard'):
        status = 'INDETERMINATE_PARTLY_ANNEALED'
        reasons.append((f'Temper {temper_raw} is strain hardened and partly annealed: '
                        if state == 'partly_annealed' else
                        f'Temper {temper_raw} does not say whether the strip was only rolled or '
                        'also partly annealed; if partly annealed: ')
                       + 'a stress drop at yield is published for partly annealed 3003 and 8014, '
                       'and cited for 1100 and Al-Fe sheet, so the temper does not rule it out '
                       '(for 5xxx and other alloys: our reading). A tensile test decides.')
        reasons.append(DELIVERED_TEMPER_REASON)
    elif series is None and mg is None:
        status = 'INDETERMINATE_ALLOY'
        reasons.append(f'Alloy {alloy!r} not recognised as an AA four-digit designation and no '
                       'magnesium content given.')
    elif annealed is not None:
        status = annealed[0]
        reasons += [annealed[1], DELIVERED_TEMPER_REASON]
    elif not al_mg:
        status = 'NOT_SUSCEPTIBLE_ALLOY'
        reasons.append('Not a 5xxx (Al-Mg) alloy and Mg below ~2 wt%: Type A Luders bands are '
                       'not expected.')
    elif not soft:
        status = 'INDETERMINATE_TEMPER'
        reasons.append(f'Temper {temper_raw} is neither O (annealed) nor H; the rule set does '
                       'not cover it.')
    elif gs is None:
        status = 'SUSCEPTIBLE'
        reasons.append('Annealed (O) Al-Mg: a yield plateau and Type A Luders bands are '
                       'possible; grain size unknown.')
    elif gs < FINE_GRAIN_LIMIT_M:
        status = 'SUSCEPTIBLE_FINE_GRAIN'
        reasons.append(f'Annealed Al-Mg with grain size {gs * 1e6:.1f} um < 40 um: Type A '
                       'Luders bands are strengthened.')
    else:
        status = 'SUSCEPTIBLE_WEAKENED_COARSE_GRAIN'
        reasons.append(f'Annealed Al-Mg with grain size {gs * 1e6:.1f} um >= 40 um: the Type A '
                       'yield plateau is weakened.')
        if gs > COARSE_GRAIN_RULE_LIMIT_M:
            flags.append('GRAIN_SIZE_BEYOND_STATED_40_70_UM_RULE_RANGE')
    if status in ('SUSCEPTIBLE', 'SUSCEPTIBLE_FINE_GRAIN', 'SUSCEPTIBLE_WEAKENED_COARSE_GRAIN'):
        reasons.append(DELIVERED_TEMPER_REASON)
    if status.startswith('SUSCEPTIBLE') and cw is not None and cw > 0:
        reasons.append(f'Prior cold work {cw:.3f} is below the 0.01 suppression threshold.')
    # what the new branches rest on, said on them alone
    outside_5xxx = annealed is not None and status == annealed[0]
    basis = (' Outside 5xxx: the 3 um and 15 um grain sizes and the 0.5 wt% Mg line are analyst '
             'choices, the first two near the ends of a published range that disagrees; '
             'laboratory tensile tests, several on severely deformed material.'
             if outside_5xxx else '')
    sources = ([SOURCES[k] for k in ('lloyd_1980', 'mahmudi_1994', 'mahmudi_1998', 'nijs_2008',
                                     'terada_2010', 'adachi_2019')]
               if outside_5xxx or status == 'INDETERMINATE_PARTLY_ANNEALED' else [])
    sources += [SOURCES[k] for s, k in (('UNLIKELY_FINE_GRAIN_SOURCES_DISAGREE', 'zhu_2026'),
                                        ('UNLIKELY_SOME_MAGNESIUM', 'inagaki_1998'))
                if s == status]
    return _checked({
        'status': status, 'alloy': alloy, 'alloy_series': series, 'temper': temper_raw,
        'magnesium_wt_pct': mg, 'grain_size_m': gs, 'prior_cold_work_fraction': cw,
        **({'luders_strain': el} if status == 'SUSCEPTIBLE_MEASURED' else {}),
        'reasons': reasons, 'flags': flags,
        'limitations': ['Rule-based screen for Type A (yield-point) Luders lines only; Type B '
                        '(serrated-flow) lines in Al-Mg are not covered.',
                        'Ageing, strain rate and temperature effects are not modelled.'],
        'threshold_basis': 'Mg >= 2 wt% and 1 % cold-work limits are analyst choices within '
                           'the cited ranges (Reynolds: >= 2 %; Li et al.: 1 % pre-stretch); '
                           '40 um grain limit from Choi, Jin & Kang 1998.' + basis,
        'sources': [SOURCES['choi_1998'], SOURCES['reynolds_patent'], SOURCES['li_2020'],
                    SOURCES['aa_qca1']] + sources})


def pass_reduction_vs_luders(reduction_fraction, luders_strain):
    """A rolling pass with strain far above the Luders strain cannot leave Luders bands."""
    r = _num('reduction_fraction', reduction_fraction, nonnegative=True, hi=0.95)
    el = _num('luders_strain', luders_strain, nonnegative=True, hi=0.1)
    strain = -math.log(1 - r)
    if r > LUDERS_SUPPRESSING_REDUCTION and strain > el:
        status = 'BITE_CANNOT_LEAVE_LUDERS_BANDS'
        reasons = [f'Pass thickness strain {strain:.4f} (reduction {r:.3f} > 0.02) exceeds the '
                   f'Luders strain {el:.4f}: the bite strains the whole strip through the '
                   'plateau, and the cold work suppresses later yield-point marks. Only skin '
                   'passes, levelling or bending can leave Luders bands.']
    else:
        status = 'LIGHT_REDUCTION_LUDERS_BANDS_POSSIBLE'
        reasons = [f'Reduction {r:.3f} is in the skin-pass range (<= 0.02) or its strain '
                   f'{strain:.4f} does not exceed the Luders strain {el:.4f}.']
    return _checked({
        'status': status, 'reduction_fraction': r, 'thickness_true_strain': strain,
        'luders_strain': el, 'suppressing_reduction_fraction': LUDERS_SUPPRESSING_REDUCTION,
        'reasons': reasons, 'flags': [],
        'limitations': ['Ignores entry/exit bending at deflector rolls and coilers, which is '
                        'screened separately by yield_point_bending_window.'],
        'threshold_basis': '2 % reduction from Reynolds US 4,081,294; comparison of strains is '
                           'an analyst rule.',
        'sources': [SOURCES['reynolds_patent'], SOURCES['de_codes_2011']]})


# --------------------------------------------------------------------------- 2.5 lubrication
def forward_slip_screen(forward_slip_fraction):
    """Forward-slip screen: skidding (f <= 0), marginal (f < 0.005, analyst), normal."""
    f = _slip(forward_slip_fraction)
    if f <= 0:
        status = 'SKIDDING_NEUTRAL_POINT_AT_OR_BEYOND_EXIT'
        reasons = ['Forward slip <= 0: neutral point at or beyond the exit; roll skid marks, '
                   'matt surface and loss of tension control are possible (full-film '
                   'lubrication can give negative forward slip).']
    elif f < MARGINAL_FORWARD_SLIP:
        status = 'MARGINAL_FORWARD_SLIP'
        reasons = [f'Forward slip {f:.4f} below the 0.005 analyst threshold: little friction '
                   'margin before skidding.']
    else:
        status = 'NORMAL'
        reasons = [f'Forward slip {f:.4f} >= 0.005.']
    return _checked({
        'status': status, 'forward_slip_fraction': f,
        'marginal_threshold_fraction': MARGINAL_FORWARD_SLIP,
        'threshold_basis': 'ANALYST_THRESHOLD_UNVERIFIED for the 0.005 marginal limit; the '
                           'f <= 0 skidding limit is kinematic.',
        'reasons': reasons, 'flags': [],
        'limitations': ['Forward slip from a model or from speed sensors carries their error; '
                        'small values need sensor-level accuracy.'],
        'sources': [SOURCES['reid_schey_1978']]})


def herringbone_screen(reduction_fraction, contact_length_m, observed_pitch_m=None,
                       band_applies='yes'):
    """Herringbone (periodic lubricant-film breakdown) risk and pitch-vs-contact-arc check.

    ``band_applies`` (``hard_al_mg``: 'yes', 'no' or 'not_known'): only for 'yes' is the reduction
    compared with the band; else there is no risk level, and the pitch check stands alone."""
    r = _num('reduction_fraction', reduction_fraction, positive=True, hi=0.95)
    lc = _num('contact_length_m', contact_length_m, positive=True, hi=1.0)
    p = None if observed_pitch_m is None else _num('observed_pitch_m', observed_pitch_m,
                                                    positive=True, hi=100.0)
    if band_applies not in ('yes', 'no', 'not_known'):
        raise ValueError("band_applies must be 'yes', 'no' or 'not_known'")
    if band_applies != 'yes':
        risk = None
    elif r >= HERRINGBONE_HIGH_REDUCTION:
        risk = 'HIGH'
    elif r >= HERRINGBONE_ELEVATED_REDUCTION:
        risk = 'ELEVATED'
    else:
        risk = 'LOW'
    reasons = [f'Reduction {r:.3f}: herringbone risk {risk} (onset typically ~0.40-0.45 on '
               'Al-Mg alloys with 2 % Mg or more).' if risk else
               f'Reduction {r:.3f}: not compared with the 0.40-0.45 band. The tool applies the band '
               'only to Al-Mg alloys with 2 % Mg or more. This is not a finding of no herringbone '
               'risk.']
    ratio = consistent = None
    if p is not None:
        ratio = p / lc
        consistent = 0.5 <= ratio <= 2.0
        reasons.append(f'Observed pitch / contact length = {ratio:.3f}: '
                       + ('within' if consistent else 'outside') + ' the 0.5-2 band expected '
                       'for film breakdown repeating once per arc of contact.')
    return _checked({
        'status': f'HERRINGBONE_RISK_{risk}' if risk else 'NO_COMPARISON_OTHER_ALLOY',
        'risk_level': risk, 'reduction_fraction': r,
        'contact_length_m': lc, 'observed_pitch_m': p, 'pitch_to_contact_length_ratio': ratio,
        'pitch_consistent_with_contact_length': consistent,
        'reduction_thresholds': {'elevated': HERRINGBONE_ELEVATED_REDUCTION,
                                 'high': HERRINGBONE_HIGH_REDUCTION},
        'threshold_basis': 'Reduction band 0.40-0.45 from Szucs et al. 2020 / Alcoa citing '
                           'Schey (Al-Mg alloys with 2 % Mg or more); the split into '
                           'ELEVATED/HIGH and the 0.5-2 pitch band are analyst choices.',
        'reasons': reasons, 'flags': [],
        'limitations': ['Alloy hardness, lubricant and roll roughness are not inputs; the '
                        'reduction thresholds come from Al-Mg alloys with 2 % Mg or '
                        'more.',
                        'Herringbone has a chevron pattern; check the visual morphology.'],
        'sources': [SOURCES['komori_1996'], SOURCES['szucs_2020'], SOURCES['alcoa_patent']]})


def inlet_angle_rad(entry_thickness_m, exit_thickness_m, contact_radius_m):
    """Approximate inlet (bite) angle ``theta ~ sqrt((h0-h1)/R')`` with flattened radius R'."""
    h0 = _num('entry_thickness_m', entry_thickness_m, positive=True, hi=0.1)
    h1 = _num('exit_thickness_m', exit_thickness_m, positive=True, hi=0.1)
    rc = _num('contact_radius_m', contact_radius_m, positive=True, hi=10.0)
    if h1 >= h0:
        raise ValueError('exit_thickness_m must be below entry_thickness_m')
    return math.sqrt((h0 - h1) / rc)


def inlet_film_thickness_wilson_walowit(viscosity_pa_s, pressure_viscosity_coefficient_per_pa,
                                        roll_surface_speed_m_s, strip_entry_speed_m_s,
                                        inlet_angle_rad, plane_strain_yield_pa):
    """Smooth isothermal inlet film ``h_s = 3*eta0*alpha*(U_r+U_s)/(theta*(1-exp(-alpha*Y)))``.

    Formula attributed in the project spec to Wilson & Walowit (1972) and quoted from
    memory; the result always carries FORMULA_QUOTED_FROM_MEMORY_VERIFY_BEFORE_USE.
    """
    eta = _num('viscosity_pa_s', viscosity_pa_s, positive=True, hi=10.0)
    alpha = _num('pressure_viscosity_coefficient_per_pa', pressure_viscosity_coefficient_per_pa,
                 positive=True, hi=1e-6)
    ur = _speed(roll_surface_speed_m_s, 'roll_surface_speed_m_s')
    us = _speed(strip_entry_speed_m_s, 'strip_entry_speed_m_s')
    theta = _num('inlet_angle_rad', inlet_angle_rad, positive=True, hi=0.5)
    y = _num('plane_strain_yield_pa', plane_strain_yield_pa, positive=True, hi=5e9)
    h = 3 * eta * alpha * (ur + us) / (theta * -math.expm1(-alpha * y))
    return _checked({
        'status': 'UNVERIFIED_FORMULA_ESTIMATE', 'film_thickness_m': h,
        'entrainment_speed_sum_m_s': ur + us, 'alpha_times_yield': alpha * y,
        'formula': 'h_s = 3*eta0*alpha*(U_r+U_s)/(theta*(1-exp(-alpha*Y_ps)))',
        'formula_attribution': 'Wilson & Walowit (1972) as named in the project spec; quoted '
                               'from memory, not in the verified source list',
        'reasons': ['Film thickness rises linearly with entrainment speed and viscosity.'],
        'flags': [WILSON_WALOWIT_FLAG, 'SMOOTH_ISOTHERMAL_INLET_ASSUMED'],
        'limitations': ['Smooth surfaces, isothermal Barus-viscosity inlet, no starvation, '
                        'no inlet shear heating (which thins the film at high speed).',
                        'Some textbook forms subtract the entry tension from Y in the '
                        'exponent; verify the exact form before quantitative use.'],
        'threshold_basis': 'No threshold; formula quoted from memory.',
        'sources': []})


def film_ratio_regime(film_thickness_m, roll_roughness_rq_m, strip_roughness_rq_m):
    """Film ratio ``Lambda = h/sqrt(Rq_r^2+Rq_s^2)`` and its label.

    ``< 1`` MIXED_SUBSTANTIAL_CONTACT (normal for a roll imprint), ``1-3`` MIXED_FIRST_CONTACT,
    ``> 3`` HYDRODYNAMIC [Sutcliffe 2002; BT-S9 EX]; ``in_common_industrial_window`` for
    0.01-0.5 [BT-S3 EX, BT-S9 EX]. No boundary-regime label: no source read gives a threshold.
    """
    h = _num('film_thickness_m', film_thickness_m, nonnegative=True, hi=1e-3)
    rr = _num('roll_roughness_rq_m', roll_roughness_rq_m, nonnegative=True, hi=1e-4)
    rs = _num('strip_roughness_rq_m', strip_roughness_rq_m, nonnegative=True, hi=1e-4)
    rq = math.hypot(rr, rs)
    if rq <= 0:
        raise ValueError('composite roughness must be > 0')
    lam = h / rq
    regime = _regime(lam)
    reasons = [f'Film ratio {lam:.3f}: {_REGIME_WORDS[regime]}.',
               'Film thickness rises with speed and viscosity, lowering friction; lower '
               'friction shrinks the chatter margin.']
    flags = []
    if regime == 'HYDRODYNAMIC':
        reasons.append('A thick film risks skidding (negative forward slip) and a matt '
                       'surface.')
        flags.append('THICK_FILM_SKIDDING_MATTE_RISK')
    return _checked({
        'status': f'{regime}_LUBRICATION', 'regime': regime, 'film_ratio': lam,
        'composite_roughness_rq_m': rq, 'film_thickness_m': h,
        'in_common_industrial_window': in_common_industrial_window(lam),
        'regime_boundaries': dict(REGIME_BOUNDARIES),
        'threshold_basis': 'Labels of the film ratio (Sutcliffe 2002; BT-S9 EX): below about 1 '
                           'substantial asperity contact inside the mixed regime, the normal '
                           'condition for a roll imprint; common industrial window 0.01-0.5 '
                           '(BT-S3 EX, BT-S9 EX); no boundary-regime threshold; transitions '
                           'are gradual, not sharp.',
        'reasons': reasons, 'flags': flags,
        'limitations': ['Rq-based ratio ignores roughness lay/orientation and asperity '
                        'flattening in the bite.'],
        'sources': [SOURCES['sutcliffe_2002'], SOURCES['reid_schey_1978']]})


# --------------------------------------------------------------------------- 2.6 sprays
def flat_fan_footprint_width_m(standoff_m, spray_angle_rad):
    """Flat-fan footprint width ``W = 2*s*tan(angle/2)`` at standoff s."""
    s = _num('standoff_m', standoff_m, positive=True, hi=5.0)
    a = _num('spray_angle_rad', spray_angle_rad, positive=True, hi=math.radians(170))
    return 2 * s * math.tan(a / 2)


def spray_coverage(barrel_length_m, nozzle_pitch_m, standoff_m, spray_angle_rad,
                   offset_angle_rad=0.0, blocked_nozzle_indices=(), first_nozzle_position_m=None,
                   resolution_m=0.002, footprint_width_m=None, nozzle_positions_m=None,
                   nozzle_widths_m=None):
    """Overlap count of flat fans along a header; under-covered stripes -> lengthwise bands.

    Positions are along the barrel from 0 to L. Default layout: n = floor(L/pitch) nozzles
    (at least 1) centred on the barrel. Coverage is computed exactly from fan edges;
    ``resolution_m`` is the narrowest zone reported (narrower slivers are merged away).
    SPEC29 package 9: ``nozzle_positions_m`` (strictly increasing, on the barrel) replaces the
    equal layout and ``nozzle_widths_m`` (one per nozzle, None entries: the header's width)
    gives each nozzle its own footprint; ``nozzle_pitch_m`` is then the mean spacing, and the
    overlap fraction is the smallest over the nozzles, each against the spacing it sits at.
    """
    length = _num('barrel_length_m', barrel_length_m, positive=True, hi=10.0)
    pitch = _num('nozzle_pitch_m', nozzle_pitch_m, positive=True)
    if pitch > length:
        raise ValueError('nozzle_pitch_m must not exceed barrel_length_m')
    width = flat_fan_footprint_width_m(standoff_m, spray_angle_rad)
    offset = _num('offset_angle_rad', offset_angle_rad, nonnegative=True,
                  hi=math.radians(70))
    res = _num('resolution_m', resolution_m, positive=True, hi=0.1 * length)
    if first_nozzle_position_m is None:
        count = max(1, int(math.floor(length / pitch + 1e-9)))
        first = (length - (count - 1) * pitch) / 2
    else:
        first = _num('first_nozzle_position_m', first_nozzle_position_m, nonnegative=True,
                     hi=length)
        count = int(math.floor((length - first) / pitch + 1e-9)) + 1
    positions = [first + i * pitch for i in range(count)]
    if nozzle_positions_m is not None:          # SPEC29 package 9
        positions = [_num(f'nozzle_positions_m[{i}]', x, nonnegative=True, hi=length)
                     for i, x in enumerate(nozzle_positions_m)]
        # one position is a header entered as one block of one nozzle (a valid layout)
        if not positions or any(b <= a for a, b in zip(positions, positions[1:])):
            raise ValueError('nozzle_positions_m needs strictly increasing positions')
        count = len(positions)
    if not isinstance(blocked_nozzle_indices, (tuple, list)):
        raise ValueError('blocked_nozzle_indices must be a tuple of ints')
    blocked = sorted({_int('blocked nozzle index', i, lo=0, hi=count - 1)
                      for i in blocked_nozzle_indices})
    # SPEC22: the width from the ONE property of the header (geometric unless supplied)
    from .roll_thermal import SprayHeader
    w_eff = SprayHeader(nozzle_pitch_m=pitch, standoff_m=standoff_m,
                        spray_angle_rad=spray_angle_rad, offset_angle_rad=offset,
                        spray_mean_htc_w_m2k=0.0,
                        footprint_width_m=footprint_width_m).effective_footprint_width_m
    if nozzle_positions_m is None:
        half = None
        active = [x for i, x in enumerate(positions) if i not in blocked]
    else:                                       # SPEC29 package 9: per-nozzle widths
        ws = list(nozzle_widths_m) if nozzle_widths_m is not None else [None] * count
        if len(ws) != count:
            raise ValueError('nozzle_widths_m needs one width per nozzle')
        ws = [w_eff if v is None else _num('nozzle width', v, positive=True) for v in ws]
        half = {x: wv / 2 for x, wv in zip(positions, ws)}
        active = [x for i, x in enumerate(positions) if i not in blocked]

    def hw(x):
        return w_eff / 2 if half is None else half[x]
    cuts = {0.0, length}
    for x in active:
        for edge in (x - hw(x), x + hw(x)):
            if 0 < edge < length:
                cuts.add(edge)
    cuts = sorted(cuts)
    zones = []
    for a, b in zip(cuts, cuts[1:]):
        mid = (a + b) / 2
        c = sum(1 for x in active if abs(mid - x) < hw(x))
        if zones and (zones[-1][2] == c or b - a < res):
            zones[-1][1] = b
        else:
            zones.append([a, b, c])
    if len(zones) > 1 and zones[0][1] - zones[0][0] < res:
        zones[1][0] = zones[0][0]
        zones.pop(0)
    merged = []
    for z in zones:
        if merged and merged[-1][2] == z[2]:
            merged[-1][1] = z[1]
        else:
            merged.append(z)
    weight = {}
    for a, b, c in merged:
        weight[c] = weight.get(c, 0.0) + (b - a)
    modal = max(sorted(weight), key=lambda c: weight[c])
    tol = 1e-9 * length
    blocked_x = [positions[i] for i in blocked]
    stripes = []
    for a, b, c in merged:
        # zero-coverage zones are always kept: when gaps between fans dominate the barrel the
        # modal count is 0 and a ``c >= modal`` test alone would discard every gap
        if c >= modal and c > 0:
            continue
        edge = a <= tol or b >= length - tol
        if any(x - hw(x) < b and x + hw(x) > a for x in blocked_x):
            cause = 'BLOCKED_NOZZLE'
        elif edge:
            cause = 'BARREL_EDGE'
        else:
            cause = 'NOZZLE_PATTERN'
        stripes.append({'start_m': a, 'end_m': b, 'center_m': (a + b) / 2, 'width_m': b - a,
                        'coverage_count': c,
                        'kind': 'UNCOVERED' if c == 0 else 'UNDER_COVERED',
                        'cause': cause, 'at_barrel_edge': edge})
    counts = [c for _, _, c in merged]
    interior = [s for s in stripes if not s['at_barrel_edge']]
    if any(s['coverage_count'] == 0 for s in interior):
        status = 'UNCOVERED_STRIPES_PRESENT'
    elif any(s['cause'] == 'BLOCKED_NOZZLE' for s in stripes):
        status = 'BLOCKED_NOZZLE_STRIPES_PRESENT'
    elif interior:
        status = 'PERIODIC_COVERAGE_VARIATION_AT_NOZZLE_PITCH'
    elif min(counts) == 0:
        status = 'UNCOVERED_AT_BARREL_EDGES_ONLY'
    else:
        status = 'UNIFORM_COVERAGE'
    overlap = (w_eff - pitch) / w_eff
    gaps_between_fans = w_eff < pitch
    if half is not None:                        # SPEC29 package 9: each nozzle at its spacing
        g = [b - a for a, b in zip(positions, positions[1:])]
        # a single nozzle has no neighbour: it sits at the header's spacing, as on the
        # equal-spacing path
        own = ([g[0]] + [(a + b) / 2 for a, b in zip(g, g[1:])] + [g[-1]]) if g else [pitch]
        ratios = [(2 * half[x] - sp) / (2 * half[x]) for x, sp in zip(positions, own)]
        overlap = min(ratios)
        gaps_between_fans = any(2 * half[x] < sp for x, sp in zip(positions, own))
    reasons = [f'{len(active)} of {count} nozzles active; effective footprint {w_eff:.4f} m '
               f'vs pitch {pitch:.4f} m (overlap fraction {overlap:.3f}).'
               if half is None else
               f'{len(active)} of {count} nozzles active at their entered positions; smallest '
               f'overlap fraction {overlap:.3f} (each nozzle against the spacing it sits at).']
    if interior:
        reasons.append('Under-cooled stripes give a local thermal crown and differential oil '
                       'plate-out, which can print a lengthwise band at that width position.')
    if any(s['cause'] == 'NOZZLE_PATTERN' for s in stripes):
        reasons.append('Coverage alternates between overlap and single-fan zones at the '
                       'nozzle pitch even with no blocked nozzle (cause NOZZLE_PATTERN).')
    flags = []
    if blocked:
        flags.append('BLOCKED_NOZZLES_SPECIFIED')
    if gaps_between_fans:
        flags.append('NO_NOMINAL_OVERLAP_GAPS_BETWEEN_FANS')
    return _checked({
        'status': status, 'nozzle_count': count, 'active_nozzle_count': len(active),
        'nozzle_positions_m': positions, 'blocked_nozzle_indices': blocked,
        'footprint_width_m': width, 'effective_footprint_width_m': w_eff,
        'overlap_fraction': overlap,
        **({'nozzle_footprint_widths_m': [2 * half[x] for x in positions],
            'overlap_basis': 'the smallest over the nozzles, each against the spacing it sits at '
                             '(nozzles at entered positions)'} if half is not None else {}),
        'overlap_definition_note': ('overlap (W_eff - pitch)/W_eff; the definition varies '
                                    'between sources: 10-30 % or 10-50 % of the pattern width '
                                    '[PT-T21; PT-T22; SN7; SN13]'),
        'min_coverage_count': min(counts), 'max_coverage_count': max(counts),
        'modal_coverage_count': modal, 'fully_covered': min(counts) >= 1,
        'stripes': stripes, 'resolution_m': res,
        'reasons': reasons, 'flags': flags,
        'limitations': ['Geometric footprint count only: no flow-rate distribution across '
                        'the fan, no heat-transfer coefficient, no drift or deflection.',
                        'Positions are barrel coordinates; map strip edges onto the barrel '
                        'before comparing with observed bands.'],
        'threshold_basis': 'Under-coverage is defined relative to the length-weighted modal '
                           'coverage count (analyst choice); stripe cause labels are '
                           'geometric (blocked-nozzle footprint overlap, barrel edge, else '
                           'nozzle pattern).',
        'sources': [SOURCES['lloyd_2010'], SOURCES['tucker_2006']]})


def free_thermal_radius_growth_m(roll_radius_m, expansion_coefficient_per_k,
                                 excess_temperature_k):
    """Free radial growth ``dR = alpha*R*dT``: an UPPER BOUND (no axial conduction)."""
    r = _num('roll_radius_m', roll_radius_m, positive=True, hi=5.0)
    a = _num('expansion_coefficient_per_k', expansion_coefficient_per_k, positive=True,
             hi=1e-4)
    dt = _num('excess_temperature_k', excess_temperature_k, lo=-200.0, hi=500.0)
    return a * r * dt


def local_gap_closure_fraction(radius_growth_m, exit_thickness_m):
    """Local gap closure ``2*dR/h_exit`` (both work rolls grow); rises as gauge thins."""
    dr = _num('radius_growth_m', radius_growth_m, lo=-1e-3, hi=1e-3)
    h = _num('exit_thickness_m', exit_thickness_m, positive=True, hi=0.1)
    return 2 * dr / h


def thermal_stripe_screen(roll_radius_m, expansion_coefficient_per_k, excess_temperature_k,
                          exit_thickness_m):
    """Upper-bound local gap closure from a hot (under-cooled) stripe on both work rolls."""
    dr = free_thermal_radius_growth_m(roll_radius_m, expansion_coefficient_per_k,
                                      excess_temperature_k)
    frac = local_gap_closure_fraction(dr, exit_thickness_m)
    notable = abs(frac) >= GAP_CLOSURE_NOTABLE_FRACTION
    status = 'LOCAL_GAP_EFFECT_NOT_NEGLIGIBLE' if notable else 'LOCAL_GAP_EFFECT_SMALL'
    return _checked({
        'status': status, 'radius_growth_upper_bound_m': dr,
        'local_gap_closure_fraction': frac, 'exit_thickness_m': float(exit_thickness_m),
        'notable_fraction_threshold': GAP_CLOSURE_NOTABLE_FRACTION,
        'threshold_basis': 'ANALYST_CHOICE (1e-3); even smaller local gap differences can show '
                           'as flatness defects.',
        'reasons': [f'Free-expansion radius growth {dr:.3e} m closes the local gap by '
                    f'{frac:.3e} of the exit gauge.',
                    'The same roll growth is a larger fraction of thinner strip, so spray '
                    'stripes matter more as gauge thins.'],
        'flags': ['UPPER_BOUND_FREE_EXPANSION'],
        'limitations': ['Free expansion with no axial heat conduction overestimates the growth '
                        'of a narrow hot stripe, possibly by a large factor.',
                        'Strip lateral constraint converts most of a local gap difference into '
                        'elongation (flatness) rather than a thickness band.'],
        'sources': [SOURCES['lloyd_2010'], SOURCES['tucker_2006']]})


def match_band_positions(stripes, observed_positions_m, tolerance_m):
    """Match observed lengthwise-band positions to coverage stripes (same barrel coordinate)."""
    if not isinstance(stripes, (list, tuple)):
        raise ValueError('stripes must be a list of stripe dicts')
    checked = []
    for i, s in enumerate(stripes):
        if not isinstance(s, dict) or not {'start_m', 'end_m', 'coverage_count'} <= set(s):
            raise ValueError('stripes need start_m, end_m and coverage_count')
        a = _num(f'stripes[{i}].start_m', s['start_m'])
        b = _num(f'stripes[{i}].end_m', s['end_m'])
        if b < a:
            raise ValueError(f'stripes[{i}] end_m < start_m')
        checked.append((i, a, b, s))
    if not isinstance(observed_positions_m, (list, tuple)) or not observed_positions_m:
        raise ValueError('observed_positions_m must be a nonempty list of positions')
    tol = _num('tolerance_m', tolerance_m, nonnegative=True, hi=10.0)
    matches, unmatched = [], []
    used = set()
    for k, x in enumerate(observed_positions_m):
        x = _num(f'observed_positions_m[{k}]', x)
        hits = []
        for i, a, b, s in checked:
            dist = 0.0 if a <= x <= b else min(abs(x - a), abs(x - b))
            if dist <= tol:
                hits.append({'stripe_index': i, 'distance_m': dist, 'start_m': a, 'end_m': b,
                             'coverage_count': s['coverage_count']})
                used.add(i)
        hits.sort(key=lambda h: h['distance_m'])
        matches.append({'observed_position_m': x, 'matched_stripes': hits})
        if not hits:
            unmatched.append(x)
    n = len(matches)
    if not unmatched:
        status = 'ALL_OBSERVED_POSITIONS_MATCHED'
    elif len(unmatched) == n:
        status = 'NO_OBSERVED_POSITIONS_MATCHED'
    else:
        status = 'SOME_OBSERVED_POSITIONS_MATCHED'
    return _checked({
        'status': status, 'matches': matches, 'unmatched_positions_m': unmatched,
        'unexplained_stripe_indices': [i for i, *_ in checked if i not in used],
        'tolerance_m': tol,
        'reasons': [f'{n - len(unmatched)} of {n} observed band positions lie within '
                    f'{tol:g} m of a predicted stripe.'],
        'flags': [] if stripes else ['NO_PREDICTED_STRIPES'],
        'limitations': ['Observed positions and stripes must share one barrel coordinate; '
                        'strip tracking offsets must be removed by the caller.'],
        'threshold_basis': 'Tolerance supplied by the caller.',
        'sources': [SOURCES['lloyd_2010'], SOURCES['tucker_2006']]})
