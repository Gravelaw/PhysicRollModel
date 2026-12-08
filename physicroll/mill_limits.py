"""Mill limits and pass margins (SPEC23 package 1; research plan item 1, P3 section 1.6).

Status ``RULE_CHECK_AGAINST_ENTERED_MILL_LIMITS``. Opt-in (case section ``mill_limits``): a
record of the limits a mill data sheet gives and a rule check of every pass against them. No
physics: the per-pass quantities are read from the roll-gap model the engine used for that pass
(the nominal state of ``band_diagnosis._BiteCache.state``) and from the pass rows; nothing here
changes a pass, a score or an evidence item, and no limit has a default ("absent numbers are
unknown, not unlimited", as ``operating.EquipmentLimits`` says).

Frames (L7). Force: total roll force of the pass (both sides), N. Torque: at ONE work roll, on
the roll shaft, N m. Roll mechanical power: both work rolls, at the rolls, W,
``P_roll = 2*T*V_r/R`` [D] with ``R`` the work-roll RADIUS and ``V_r = u_x/(1 + f)`` the roll
surface speed (``u_x`` strip exit speed, ``f`` forward slip, the roll gap's own slip at any
value, so power is continuous in the reduction; with ``f`` unknown ``V_r = u_x``, flag
``FORWARD_SLIP_UNKNOWN_ZERO_USED_IN_KINEMATICS``; ``|f| >= 0.5`` is used and flagged
``FORWARD_SLIP_HALF_OR_MORE_USED_IN_ROLL_SPEED``, L-BITE-04; the 0.5 limit of the roll-mark
kinematics applies to the mark spacings only). Motor power: on the motor shaft,
``P_motor = P_roll/eta`` (null efficiency: eta = 1, flag ``DRIVE_LOSSES_NOT_INCLUDED``). Reel
tension FORCE over the whole width: entry ``sigma_e*B*H``, exit ``sigma_x*B*h`` (the case's
tensions are stresses). Self-check (L9): ``P_roll`` equals the bite's dissipation minus the net
tension power, ``(plastic + friction power per width)*B - (sigma_x - sigma_e)*h*u_x*B`` of the
pass heating (``u_e*H = u_x*h``), reported per pass when the pass heating exists.

Coil (case-wide): exit coil from ``width_model.coil``, mass ``rho*pi*(R_o^2 - R_i^2)*B`` with
``rho = strip_buckling.ALUMINIUM_DENSITY_KG_M3`` [M: textbook value, not in the reports; flag
``COIL_MASS_DENSITY_FROM_MEMORY``], outer diameter ``2*R_o``, core ``2*R_i`` against the spools
(equal within ``SPOOL_MATCH_TOLERANCE_M``). Entry coil: outer diameter
``kinematics.entry_coil_diameter_m`` only (its mass needs a core the case does not give).

Statuses per check: ``WITHIN_DECLARED_LIMIT`` (a maximum: ``value <= limit``, equality within;
a minimum: ``value >= min``), ``OUTSIDE_DECLARED_LIMIT``, ``BELOW_DECLARED_MINIMUM``,
``OUTSIDE_ENTERED_POWER_CURVE`` (the speed lies outside the entered curve, never extrapolated),
``FITS_A_DECLARED_SPOOL`` / ``NO_MATCHING_SPOOL``, and the not-evaluated words
``NOT_EVALUATED_LIMIT_NOT_ENTERED``, ``NOT_EVALUATED_NO_BITE``,
``NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN`` (negative torque; the word of
``operating.assess_pass_operating_plan``), ``NOT_EVALUATED_NO_MODEL`` (bending without
``width_model.roll_stack``; tilt without the full-length roll stack, SPEC23 package 7),
``NOT_EVALUATED_ROLL_STACK_UNDECIDED`` (SPEC23 package 3: with the roll stack, a feedback level
whose bending search or state gave no value), ``NOT_EVALUATED_ENTRY_COIL_MASS_UNKNOWN`` and
``NOT_EVALUATED_COIL_NOT_ENTERED``. With the roll stack (``stack_rows``) the bending row is the
bending for a flat low-order profile per feedback level against the entered range, and the case
pass gains ``screw_load_from_roll_stack_n`` per level against the maximum force; such a row
carries ``levels`` and combines them without choosing one (outside when a level is outside,
within when every level is within, otherwise undecided); its own margin is empty. The screw
load is that of the state that applies (SPEC23 package 7): the full-length state's total of both
screws when a tilt, an entry wedge or an off-centre strip makes the full-length model apply (per
side beside it, not checked: no limit per screw exists), not checked with the reason when that
state was not formed (never the half model's load in its place), else the half model's; each
row says so in ``basis`` and per level in ``load_from``. The bending row reads the half model's
search, which the full-length model does not have; with the full-length model applying its text
names it the symmetric reference. Margins: ``limit - value`` for a maximum, ``value - min``
for a minimum, the fraction of the limit only when the limit is above zero (a zero minimum gives
``margin_fraction_status: MINIMUM_IS_ZERO``, L1, L2).
"""
from dataclasses import asdict
import math

from .operating import EquipmentLimits
from .strip_buckling import ALUMINIUM_DENSITY_KG_M3

STATUS = 'RULE_CHECK_AGAINST_ENTERED_MILL_LIMITS'
SPOOL_MATCH_TOLERANCE_M = 1e-6   # [D, SPEC23: analyst choice] core equals a spool within this
POWER_BALANCE_TOLERANCE = 1e-4   # [D, SPEC23: analyst choice] relative, the L9 self-check

SHARED_FIELDS = ('max_separating_force_n', 'max_torque_per_work_roll_nm',
                 'max_roll_mechanical_power_w', 'max_roll_surface_speed_m_s')
MAX_KEYS = SHARED_FIELDS + ('max_exit_speed_m_s', 'max_entry_thickness_m',
                            'min_exit_thickness_m', 'max_coil_mass_kg',
                            'max_coil_outer_diameter_m')
RANGE_KEYS = ('entry_reel_tension_range_n', 'exit_reel_tension_range_n',
              'bending_force_range_n_per_chock', 'screw_position_difference_range_m',
              'work_roll_diameter_range_m', 'backup_roll_diameter_range_m',
              'strip_width_range_m')
# SPEC25 package 5: the two reel drives (null or a record; absent = null), read by the reel
# budget of the set-up check's along-coil block (``reel_budget``)
REEL_DRIVE_KEYS = ('entry_reel_drive', 'exit_reel_drive')
KEYS = MAX_KEYS + RANGE_KEYS + ('main_drive_power_curve', 'drive_efficiency',
                                'spool_diameters_m', 'provenance') + REEL_DRIVE_KEYS
# frames (L22): gear ratio = motor speed / reel speed; inertia, torques and speed at the MOTOR
# shaft; loss torque M_loss = M_s + k w_motor at the motor shaft [TR-ABBAN VP]
DRIVE_KEYS = ('gear_ratio', 'motor_inertia_kg_m2', 'max_motor_torque_n_m',
              'min_motor_torque_n_m', 'max_motor_power_w', 'max_motor_speed_rad_s',
              'loss_torque_static_n_m', 'loss_torque_per_rad_s', 'inertia_compensation',
              'provenance')
DRIVE_POSITIVE = ('gear_ratio', 'max_motor_torque_n_m', 'max_motor_power_w',
                  'max_motor_speed_rad_s')
DRIVE_NONNEGATIVE = ('motor_inertia_kg_m2', 'min_motor_torque_n_m', 'loss_torque_static_n_m',
                     'loss_torque_per_rad_s')
DRIVE_WORDS = {'gear_ratio': 'a gear ratio (motor speed over reel speed) above 0',
               'max_motor_torque_n_m': 'a torque above 0 N m at the motor shaft',
               'max_motor_power_w': 'a power above 0 W',
               'max_motor_speed_rad_s': 'a speed above 0 rad/s at the motor shaft',
               'motor_inertia_kg_m2': 'an inertia of 0 kg m2 or more at the motor shaft',
               'min_motor_torque_n_m': 'a torque of 0 N m or more at the motor shaft',
               'loss_torque_static_n_m': 'a torque of 0 N m or more at the motor shaft',
               'loss_torque_per_rad_s': ('a torque per motor speed of 0 N m s/rad or more at '
                                         'the motor shaft')}
COMPENSATION = ('on', 'off')

WITHIN = 'WITHIN_DECLARED_LIMIT'
OUTSIDE = 'OUTSIDE_DECLARED_LIMIT'
BELOW = 'BELOW_DECLARED_MINIMUM'
OUTSIDE_CURVE = 'OUTSIDE_ENTERED_POWER_CURVE'
FITS = 'FITS_A_DECLARED_SPOOL'
NO_SPOOL = 'NO_MATCHING_SPOOL'
NOT_ENTERED = 'NOT_EVALUATED_LIMIT_NOT_ENTERED'
NO_BITE = 'NOT_EVALUATED_NO_BITE'
REGENERATIVE = 'NOT_EVALUATED_REGENERATIVE_LIMIT_UNKNOWN'
NO_MODEL = 'NOT_EVALUATED_NO_MODEL'
ENTRY_MASS_UNKNOWN = 'NOT_EVALUATED_ENTRY_COIL_MASS_UNKNOWN'
COIL_NOT_ENTERED = 'NOT_EVALUATED_COIL_NOT_ENTERED'
SEARCH_UNDECIDED = 'NOT_EVALUATED_ROLL_STACK_UNDECIDED'     # SPEC23 package 3
CHECK_STATUSES = (WITHIN, OUTSIDE, BELOW, OUTSIDE_CURVE, FITS, NO_SPOOL, NOT_ENTERED, NO_BITE,
                  REGENERATIVE, NO_MODEL, ENTRY_MASS_UNKNOWN, COIL_NOT_ENTERED, SEARCH_UNDECIDED)
STACK_LEVELS = ('pointwise', 'kernel')   # the roll stack's two feedback levels, both shown
EVALUATED_WITHIN = (WITHIN, FITS)
NOT_MET = (OUTSIDE, BELOW, NO_SPOOL)
PASS_STATUSES = ('SOME_OUTSIDE', 'ALL_EVALUATED_WITHIN', 'WITHIN_WHERE_EVALUATED',
                 'NONE_EVALUATED')

CHECKED_FLAG = 'MILL_LIMITS_CHECKED'
EXCEEDED_FLAG = 'MILL_LIMIT_EXCEEDED_IN_A_PASS'
REEL_BELOW_FLAG = 'REEL_TENSION_BELOW_MINIMUM_IN_A_PASS'
CASE_WIDE_FLAG = 'MILL_LIMIT_NOT_MET_CASE_WIDE'
DRIVE_LOSS_FLAG = 'DRIVE_LOSSES_NOT_INCLUDED'
DENSITY_FLAG = 'COIL_MASS_DENSITY_FROM_MEMORY'
LARGE_SLIP_POWER_FLAG = 'POWER_FROM_FOIL_BITE_WITH_LARGE_SLIP'
LARGE_SLIP_BITE_FLAG = 'FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL'
SLIP_UNKNOWN_FLAG = 'FORWARD_SLIP_UNKNOWN_ZERO_USED_IN_KINEMATICS'
SLIP_HALF_OR_MORE_FLAG = 'FORWARD_SLIP_HALF_OR_MORE_USED_IN_ROLL_SPEED'
# as band_diagnosis.SLIP_KINEMATICS_LIMIT (band_signatures): a slip this large is only flagged
# here; the roll speed and power use it (Phase 4 research, appendix item 1)
SLIP_KINEMATICS_LIMIT = 0.5
TOP_FLAGS = (CHECKED_FLAG, EXCEEDED_FLAG, REEL_BELOW_FLAG, CASE_WIDE_FLAG, DRIVE_LOSS_FLAG,
             DENSITY_FLAG, LARGE_SLIP_POWER_FLAG)

# engine model name of a bite (band_width.bite_model_name) -> model of _BiteCache.state
STATE_MODEL = {'hitchcock': 'hitchcock', 'experimental_mattress': 'mattress',
               'reduced_half_space': 'half_space'}

LIMITATIONS = (
    'A rule check against the limits as entered, not a model of the mill: no physics is added, '
    'and the limits are not verified (L-DATA-03).',
    'One steady speed per pass: threading, acceleration, deceleration and tail-out are not '
    'checked.',
    'Torque and power come from the roll-gap model the engine selected for the pass; at foil '
    'gauge that is the experimental foil model, whose force is an order of magnitude only and '
    'whose large forward slip overstates the friction power (L-BITE-02, L-BITE-03).',
    'The main-drive power curve is used between its entered points only; it is not '
    'extrapolated.',
    'The coil mass uses an aluminium density of 2700 kg/m3 from memory (not in the reports).')

WORDS = {'separating_force_n': 'roll force', 'force_n': 'roll force',
         'forward_slip_fraction': 'forward slip',
         'torque_per_work_roll_nm': 'torque per work roll',
         'roll_mechanical_power_w': 'roll power (both rolls)',
         'motor_power_w': 'main-drive motor power',
         'roll_surface_speed_m_s': 'roll surface speed',
         'exit_speed_m_s': 'strip exit speed',
         'entry_reel_tension_n': 'unwind reel tension',
         'exit_reel_tension_n': 'rewind reel tension',
         'work_roll_diameter_m': 'work roll diameter',
         'backup_roll_diameter_m': 'backup roll diameter',
         'strip_width_m': 'strip width',
         'entry_thickness_m': 'largest entry thickness of the pass list',
         'exit_thickness_m': 'smallest exit thickness of the pass list',
         'exit_coil_mass_kg': 'exit coil mass',
         'exit_coil_outer_diameter_m': 'exit coil outer diameter',
         'entry_coil_mass_kg': 'entry coil mass',
         'entry_coil_outer_diameter_m': 'entry coil outer diameter',
         'exit_coil_core_diameter_m': 'exit coil core diameter',
         'bending_force_n_per_chock': 'roll bending force per chock',
         'screw_load_from_roll_stack_n': 'screw load of the roll stack model',
         'screw_position_difference_m': 'screw position difference (tilt)'}


# ============================================================================= validation
def _is_num(x):
    return not isinstance(x, bool) and isinstance(x, (int, float)) and math.isfinite(x)


def _positive(key, x):
    if not _is_num(x):
        raise ValueError(f'mill_limits.{key} must be a finite number in SI units or null')
    if x <= 0:
        raise ValueError(f'mill_limits.{key} must be positive: a limit of zero would make every '
                         'pass fail; leave it empty if it is not known')
    return float(x)


def _range(key, x, lower):
    """``lower``: 'any' (min may be negative), 'zero' (0 <= min) or 'positive' (0 < min)."""
    rule = {'any': 'min < max', 'zero': '0 <= min < max', 'positive': '0 < min < max'}[lower]
    if (not isinstance(x, list) or len(x) != 2 or not all(_is_num(v) for v in x)):
        raise ValueError(f'mill_limits.{key} must be [min, max] with {rule} (finite numbers) '
                         'or null')
    lo, hi = float(x[0]), float(x[1])
    if not lo < hi or (lower == 'zero' and lo < 0) or (lower == 'positive' and lo <= 0):
        raise ValueError(f'mill_limits.{key} must be [min, max] with {rule}')
    return [lo, hi]


def _curve(x):
    key = 'mill_limits.main_drive_power_curve'
    if not isinstance(x, list) or not 1 <= len(x) <= 20:
        raise ValueError(f'{key} must be a list of 1 to 20 points or null')
    out = []
    for i, pt in enumerate(x):
        where = f'{key}[{i}]'
        if not isinstance(pt, dict) or set(pt) != {'roll_surface_speed_m_s',
                                                   'max_motor_power_w'}:
            raise ValueError(f'{where} must be an object with exactly roll_surface_speed_m_s '
                             'and max_motor_power_w')
        s, p = pt['roll_surface_speed_m_s'], pt['max_motor_power_w']
        if not _is_num(s) or s < 0:
            raise ValueError(f'{where}.roll_surface_speed_m_s must be a finite number >= 0')
        if not _is_num(p) or p <= 0:
            raise ValueError(f'{where}.max_motor_power_w must be positive: a power of zero '
                             'would make every pass fail; leave the curve empty if it is not '
                             'known')
        if out and not s > out[-1]['roll_surface_speed_m_s']:
            raise ValueError(f'{where}.roll_surface_speed_m_s must be above the previous '
                             "point's speed (speeds strictly increasing)")
        out.append({'roll_surface_speed_m_s': float(s), 'max_motor_power_w': float(p)})
    return out


def validate(section):
    """Strictly validate a ``mill_limits`` section; returns a normalised copy with every key
    (absent = null = unknown, never unlimited). ValueError naming the key."""
    if not isinstance(section, dict):
        raise ValueError('mill_limits must be a JSON object or null')
    unknown = sorted(set(section) - set(KEYS))
    missing = [] if 'provenance' in section else ['provenance']
    if unknown or missing:
        raise ValueError(f'mill_limits: missing keys {missing}, unknown keys {unknown}')
    prov = section['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError('mill_limits.provenance must be a nonempty text (where the limits '
                         'come from)')
    out = {'provenance': prov}
    for k in MAX_KEYS:
        v = section.get(k)
        out[k] = None if v is None else _positive(k, v)
    lower = {'entry_reel_tension_range_n': 'zero', 'exit_reel_tension_range_n': 'zero',
             'bending_force_range_n_per_chock': 'any',
             'screw_position_difference_range_m': 'any'}
    for k in RANGE_KEYS:
        v = section.get(k)
        out[k] = None if v is None else _range(k, v, lower.get(k, 'positive'))
    c = section.get('main_drive_power_curve')
    out['main_drive_power_curve'] = None if c is None else _curve(c)
    e = section.get('drive_efficiency')
    if e is not None and (not _is_num(e) or not 0 < e <= 1):
        raise ValueError('mill_limits.drive_efficiency must be in (0, 1] or null')
    out['drive_efficiency'] = None if e is None else float(e)
    sp = section.get('spool_diameters_m')
    if sp is not None:
        if (not isinstance(sp, list) or not 1 <= len(sp) <= 6
                or not all(_is_num(v) and v > 0 for v in sp)):
            raise ValueError('mill_limits.spool_diameters_m must be a list of 1 to 6 positive '
                             'diameters or null')
        sp = [float(v) for v in sp]
    out['spool_diameters_m'] = sp
    for k in REEL_DRIVE_KEYS:
        out[k] = reel_drive(k, section.get(k))
    equipment_limits(out)                 # the shared record validates too
    return out


def reel_drive(key, v):
    """``mill_limits.entry_reel_drive`` / ``exit_reel_drive`` (SPEC25 package 5): null, or a
    record with every key optional but ``provenance`` (absent = null = not known, never a
    default). Messages read "mill_limits.<key>.<field> must be ..."."""
    w = f'mill_limits.{key}'
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError(f'{w} must be an object or null')
    extra = sorted(set(v) - set(DRIVE_KEYS))
    if extra:
        raise ValueError(f'{w} has unknown keys {extra}; allowed: {list(DRIVE_KEYS)}')
    prov = v.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{w}.provenance must be a nonempty text (where the drive data come '
                         'from)')
    out = {'provenance': prov}
    for k in DRIVE_POSITIVE + DRIVE_NONNEGATIVE:
        x = v.get(k)
        if x is not None and (not _is_num(x) or x < 0 or (k in DRIVE_POSITIVE and x == 0)):
            raise ValueError(f'{w}.{k} must be {DRIVE_WORDS[k]}, or null')
        out[k] = None if x is None else float(x)
    lo, hi = out['min_motor_torque_n_m'], out['max_motor_torque_n_m']
    if lo is not None and hi is not None and not lo < hi:
        raise ValueError(f'{w}.min_motor_torque_n_m must be below {w}.max_motor_torque_n_m')
    c = v.get('inertia_compensation')
    if c is not None and c not in COMPENSATION:
        raise ValueError(f'{w}.inertia_compensation must be one of {list(COMPENSATION)}, or '
                         'null')
    out['inertia_compensation'] = c
    return {k: out[k] for k in DRIVE_KEYS}


def equipment_limits(section):
    """``operating.EquipmentLimits`` from the six shared fields (same names, units, meaning;
    the reel maxima are the upper ends of the reel tension ranges), validated."""
    def top(key):
        r = section.get(key)
        return None if r is None else r[1]
    lim = EquipmentLimits(
        provenance=section['provenance'],
        **{k: section.get(k) for k in SHARED_FIELDS},
        max_entry_reel_tension_n=top('entry_reel_tension_range_n'),
        max_exit_reel_tension_n=top('exit_reel_tension_range_n'))
    lim.validate()
    return lim


# ============================================================================= text helpers
_SCALES = {'N': ((1e6, 'MN'), (1e3, 'kN')), 'W': ((1e6, 'MW'), (1e3, 'kW')),
           'N m': ((1e3, 'kN m'),), 'N per chock': ((1e3, 'kN per chock'),)}


def fmt(value, unit):
    """A value with its unit to 4 significant digits (L11), scaled for reading."""
    if unit == 'm':
        a = abs(value)
        if a < 1e-3:
            return f'{value * 1e6:.4g} um'
        if a < 1.0:
            return f'{value * 1e3:.4g} mm'
        return f'{value:.4g} m'
    for scale, name in _SCALES.get(unit, ()):
        if abs(value) >= scale:
            return f'{value / scale:.4g} {name}'
    return f'{value:.4g} {unit}' if unit else f'{value:.4g}'


def _word(quantity):
    return WORDS.get(quantity, quantity.replace('_', ' '))


def _row(quantity, check, value, unit, limit, status, reason, margin=None, fraction=None,
         fraction_status=None):
    row = {'quantity': quantity, 'check': check, 'value': value, 'unit': unit, 'limit': limit,
           'status': status, 'margin': margin, 'margin_fraction': fraction, 'reason': reason}
    if fraction_status is not None:
        row['margin_fraction_status'] = fraction_status
    return row


def check_maximum(quantity, value, unit, limit, *, not_evaluated=None):
    """One row against an entered maximum; ``not_evaluated`` = (status, reason) when the value
    cannot be checked (only used once a limit is entered)."""
    w = _word(quantity)
    if limit is None:
        return _row(quantity, 'maximum', value, unit, None, NOT_ENTERED,
                    f'No maximum {w} was entered, so it was not checked (an empty limit is '
                    'unknown, not unlimited).')
    if not_evaluated is not None:
        return _row(quantity, 'maximum', value, unit, limit, *not_evaluated)
    margin = limit - value
    frac = margin / limit                      # limit > 0 by validation
    if value <= limit:                         # equality is within (deterministic tie, L11)
        return _row(quantity, 'maximum', value, unit, limit, WITHIN,
                    f'The {w}, {fmt(value, unit)}, is within the entered maximum of '
                    f'{fmt(limit, unit)} (margin {fmt(margin, unit)}, {100 * frac:.3g} % of '
                    'the limit).', margin, frac)
    return _row(quantity, 'maximum', value, unit, limit, OUTSIDE,
                f'The {w}, {fmt(value, unit)}, is above the entered maximum of '
                f'{fmt(limit, unit)} by {fmt(-margin, unit)}.', margin, frac)


def check_minimum(quantity, value, unit, minimum, *, not_evaluated=None):
    w = _word(quantity)
    if minimum is None:
        return _row(quantity, 'minimum', value, unit, None, NOT_ENTERED,
                    f'No minimum {w} was entered, so it was not checked (an empty limit is '
                    'unknown, not unlimited).')
    if not_evaluated is not None:
        return _row(quantity, 'minimum', value, unit, minimum, *not_evaluated)
    margin = value - minimum
    frac, fstat = (margin / minimum, None) if minimum > 0 else (None, 'MINIMUM_IS_ZERO')
    pct = (f', {100 * frac:.3g} % of the minimum' if frac is not None
           else '; the minimum is zero, so no fraction of it is formed')
    if value >= minimum:
        return _row(quantity, 'minimum', value, unit, minimum, WITHIN,
                    f'The {w}, {fmt(value, unit)}, is at or above the entered minimum of '
                    f'{fmt(minimum, unit)} (margin {fmt(margin, unit)}{pct}).',
                    margin, frac, fstat)
    return _row(quantity, 'minimum', value, unit, minimum, BELOW,
                f'The {w}, {fmt(value, unit)}, is below the entered minimum of '
                f'{fmt(minimum, unit)} by {fmt(-margin, unit)}.', margin, frac, fstat)


def curve_power(curve, speed):
    """(power, None) on the entered curve at ``speed`` (linear between points; one point = that
    power from 0 up to its speed), or (None, (lo, hi)) when ``speed`` is outside it."""
    s = [p['roll_surface_speed_m_s'] for p in curve]
    w = [p['max_motor_power_w'] for p in curve]
    lo, hi = (0.0, s[0]) if len(curve) == 1 else (s[0], s[-1])
    if not lo <= speed <= hi:
        return None, (lo, hi)
    if len(curve) == 1:
        return w[0], None
    for i in range(1, len(s)):
        if speed <= s[i]:
            t = (speed - s[i - 1]) / (s[i] - s[i - 1])
            return w[i - 1] + t * (w[i] - w[i - 1]), None
    return w[-1], None


def check_power_curve(motor_power, speed, curve, *, not_evaluated=None):
    q, unit = 'motor_power_w', 'W'
    if curve is None:
        return _row(q, 'power_curve', motor_power, unit, None, NOT_ENTERED,
                    'No main-drive power curve was entered, so the motor power was not checked '
                    'against speed (an empty limit is unknown, not unlimited).')
    if not_evaluated is not None:
        return _row(q, 'power_curve', motor_power, unit, None, *not_evaluated)
    limit, rng = curve_power(curve, speed)
    if limit is None:
        return _row(q, 'power_curve', motor_power, unit, None, OUTSIDE_CURVE,
                    f'Not checked: the roll surface speed, {fmt(speed, "m/s")}, is outside the '
                    f'entered power curve ({fmt(rng[0], "m/s")} to {fmt(rng[1], "m/s")}); the '
                    'curve is not extrapolated.')
    row = check_maximum(q, motor_power, unit, limit)
    row['check'] = 'power_curve'
    row['curve_speed_m_s'] = speed
    return row


def pass_status(checks):
    sts = [c['status'] for c in checks]
    if any(s in NOT_MET for s in sts):
        return 'SOME_OUTSIDE'
    if sts and all(s in EVALUATED_WITHIN for s in sts):
        return 'ALL_EVALUATED_WITHIN'
    if any(s in EVALUATED_WITHIN for s in sts):
        return 'WITHIN_WHERE_EVALUATED'
    return 'NONE_EVALUATED'


# ============================================================================= per pass
def _no_bite(reason):
    return (NO_BITE, f'Not checked: the pass has no roll-gap result to read it from ({reason}).')


def pass_quantities(case, src, state, eta):
    """Per-pass quantities from a nominal bite state (or None). Returns (dict, flags)."""
    p = case['pass']
    width, radius = p['width_m'], p['work_roll_radius_m']
    u_x = src['exit_speed_m_s']
    flags = []
    f = None if state is None else state.get('forward_slip_fraction')
    if f is None:
        v_r = u_x
        flags.append(SLIP_UNKNOWN_FLAG)
    elif 1 + f <= 0:
        # L1: no bite model gives this (BiteResponse refuses a slip of -0.5 or less); refused
        raise ValueError(f'the forward slip of the roll-gap result, {f:.4g}, gives no positive '
                         'roll surface speed (1 + slip must be above zero)')
    else:
        # the roll gap's own slip at any value: torque times roll speed is the roll power, and
        # the 0.5 limit belongs to the roll-mark spacings, not to power (L-BITE-04)
        v_r = u_x / (1 + f)
        if abs(f) >= SLIP_KINEMATICS_LIMIT:
            flags.append(SLIP_HALF_OR_MORE_FLAG)
    torque = None if state is None else state.get('torque_per_work_roll_nm')
    p_roll = None if torque is None else 2 * torque * v_r / radius
    q = {'force_n': None if state is None else state['force_n'],
         'forward_slip_fraction': f, 'torque_per_work_roll_nm': torque,
         'exit_speed_m_s': u_x, 'roll_surface_speed_m_s': v_r,
         'roll_mechanical_power_w': p_roll,
         'motor_power_w': None if p_roll is None else p_roll / eta,
         'entry_reel_tension_n': src['entry_tension_pa'] * width * src['entry_thickness_m'],
         'exit_reel_tension_n': src['exit_tension_pa'] * width * src['exit_thickness_m']}
    if state is not None and LARGE_SLIP_BITE_FLAG in (state.get('flags') or []):
        flags.append(LARGE_SLIP_POWER_FLAG)
    return q, flags


def power_balance(case, src, q, heat_row):
    """L9 self-check: roll power against the bite's dissipation minus the net tension power."""
    if q['roll_mechanical_power_w'] is None:
        return {'status': 'NOT_AVAILABLE', 'reason': 'no roll power for this pass'}
    if not isinstance(heat_row, dict) or heat_row.get('rejected') or \
            heat_row.get('plastic_power_per_width_w_m') is None:
        return {'status': 'NOT_AVAILABLE', 'reason': 'no pass heating row for this pass '
                                                     '(needs tribology and a roll-gap result)'}
    b = case['pass']['width_m']
    diss = (heat_row['plastic_power_per_width_w_m']
            + heat_row['friction_power_per_width_w_m']) * b
    tension = (src['exit_tension_pa'] - src['entry_tension_pa']) * src['exit_thickness_m'] \
        * src['exit_speed_m_s'] * b
    ref = diss - tension
    rel = (q['roll_mechanical_power_w'] - ref) / abs(ref) if ref != 0 else None
    if rel is None:
        return {'status': 'NOT_AVAILABLE',
                'reason': 'the dissipation minus the tension power is zero',
                'dissipation_minus_tension_power_w': ref}
    ok = abs(rel) <= POWER_BALANCE_TOLERANCE
    return {'status': 'AGREES_WITHIN_TOLERANCE' if ok else 'DIFFERS_BEYOND_TOLERANCE',
            'dissipation_minus_tension_power_w': ref, 'relative_difference': rel,
            'tolerance': POWER_BALANCE_TOLERANCE}


def pass_checks(lim, q, bite_reason, regenerative):
    nb = None if bite_reason is None else _no_bite(bite_reason)
    regen = (REGENERATIVE, 'Not checked: the torque is negative (the rolls take power from the '
                           'strip); the entered limits are for driving, and a limit for '
                           'braking is not known.')
    torque_ne = nb if nb else (regen if regenerative else None)
    if nb is None and q['torque_per_work_roll_nm'] is None:
        torque_ne = (NO_BITE, 'Not checked: the roll-gap model returned no torque for this '
                              'pass.')
    rows = [
        check_maximum('separating_force_n', q['force_n'], 'N',
                      lim['max_separating_force_n'], not_evaluated=nb),
        check_maximum('torque_per_work_roll_nm', q['torque_per_work_roll_nm'], 'N m',
                      lim['max_torque_per_work_roll_nm'], not_evaluated=torque_ne),
        check_maximum('roll_mechanical_power_w', q['roll_mechanical_power_w'], 'W',
                      lim['max_roll_mechanical_power_w'], not_evaluated=torque_ne),
        check_power_curve(q['motor_power_w'], q['roll_surface_speed_m_s'],
                          lim['main_drive_power_curve'], not_evaluated=torque_ne),
        check_maximum('roll_surface_speed_m_s', q['roll_surface_speed_m_s'], 'm/s',
                      lim['max_roll_surface_speed_m_s']),
        check_maximum('exit_speed_m_s', q['exit_speed_m_s'], 'm/s', lim['max_exit_speed_m_s'])]
    for side in ('entry', 'exit'):
        rng = lim[f'{side}_reel_tension_range_n']
        qk = f'{side}_reel_tension_n'
        rows.append(check_minimum(qk, q[qk], 'N', None if rng is None else rng[0]))
        rows.append(check_maximum(qk, q[qk], 'N', None if rng is None else rng[1]))
    return rows


# ============================================================================= case-wide
def _range_rows(quantity, value, unit, rng):
    return [check_minimum(quantity, value, unit, None if rng is None else rng[0]),
            check_maximum(quantity, value, unit, None if rng is None else rng[1])]


def _no_model_row(quantity, unit, rng, needs):
    w = _word(quantity)
    if rng is None:
        return _row(quantity, 'range', None, unit, None, NOT_ENTERED,
                    f'No {w} range was entered, so it was not checked.')
    row = _row(quantity, 'range', None, unit, None, NO_MODEL,
               f'Not checked yet: the {w} needs {needs}, which the tool does not have yet.')
    row['range'] = list(rng)
    return row


def coil_quantities(case):
    """Exit coil from width_model.coil (mass, outer and core diameter) and the entry coil's
    outer diameter; None where the case does not give it."""
    coil = (case.get('width_model') or {}).get('coil')
    out = {'exit_coil_mass_kg': None, 'exit_coil_outer_diameter_m': None,
           'exit_coil_core_diameter_m': None,
           'entry_coil_outer_diameter_m': case['kinematics'].get('entry_coil_diameter_m'),
           'density_kg_m3': None}
    if coil is not None:
        ri, ro = coil['inner_radius_m'], coil['outer_radius_m']
        out.update(exit_coil_mass_kg=(ALUMINIUM_DENSITY_KG_M3 * math.pi * (ro ** 2 - ri ** 2)
                                      * case['pass']['width_m']),
                   exit_coil_outer_diameter_m=2 * ro, exit_coil_core_diameter_m=2 * ri,
                   density_kg_m3=ALUMINIUM_DENSITY_KG_M3)
        pk = (((case.get('setup_check') or {}).get('along_coil')) or {}).get('packing')
        if pk is not None:                   # SPEC30 package 3: the exit coil is not solid
            from . import coil_course
            phi, _ = coil_course.packing_factor(pk, case['pass']['exit_thickness_m'],
                                                case['pass']['width_m'])
            out['exit_coil_mass_kg'] = phi * out['exit_coil_mass_kg']
            out['packing_factor'] = phi
    return out


def case_wide_checks(case, lim, coil, stack_rows=None):
    p = case['pass']
    passes = [p] + list(case['schedule'])
    rs = case.get('roll_set')
    if rs is None:
        rows = _range_rows('work_roll_diameter_m', 2 * p['work_roll_radius_m'], 'm',
                           lim['work_roll_diameter_range_m'])
        rows += _range_rows('backup_roll_diameter_m', case['kinematics']['backup_roll_diameter_m'],
                            'm', lim['backup_roll_diameter_range_m'])
    else:
        # SPEC30 package 9: both rolls of each pair entered in the roll set against the range
        # (two rows where there is one without it; each row names its roll)
        rows = []
        for q, pair, one, rng in (
                ('work_roll_diameter_m', rs.get('work_roll_diameters_m'),
                 2 * p['work_roll_radius_m'], lim['work_roll_diameter_range_m']),
                ('backup_roll_diameter_m', rs['backup_roll_diameters_m'], None,
                 lim['backup_roll_diameter_range_m'])):
            if pair is None:
                rows += _range_rows(q, one, 'm', rng)
                continue
            for name, d in zip(('top', 'bottom'), pair):
                for r in _range_rows(q, d, 'm', rng):
                    r['roll'] = name
                    r['reason'] = f'The {name} roll. ' + r['reason']
                    rows.append(r)
    rows += _range_rows('strip_width_m', p['width_m'], 'm', lim['strip_width_range_m'])
    rows.append(check_maximum('entry_thickness_m',
                              max(x['entry_thickness_m'] for x in passes), 'm',
                              lim['max_entry_thickness_m']))
    rows.append(check_minimum('exit_thickness_m', min(x['exit_thickness_m'] for x in passes),
                              'm', lim['min_exit_thickness_m']))
    no_coil = (COIL_NOT_ENTERED, 'Not checked: the case has no exit coil (width_model.coil, '
                                 'inner and outer radius).')
    exit_ne = no_coil if coil['exit_coil_mass_kg'] is None else None
    rows.append(check_maximum('exit_coil_mass_kg', coil['exit_coil_mass_kg'], 'kg',
                              lim['max_coil_mass_kg'], not_evaluated=exit_ne))
    if coil.get('packing_factor') is not None:          # SPEC30 package 3 (added key)
        rows[-1]['packing_factor'] = coil['packing_factor']
    rows.append(check_maximum('exit_coil_outer_diameter_m', coil['exit_coil_outer_diameter_m'],
                              'm', lim['max_coil_outer_diameter_m'], not_evaluated=exit_ne))
    ent = coil['entry_coil_outer_diameter_m']
    rows.append(check_maximum(
        'entry_coil_outer_diameter_m', ent, 'm', lim['max_coil_outer_diameter_m'],
        not_evaluated=None if ent is not None else (
            COIL_NOT_ENTERED, 'Not checked: the case gives no entry coil diameter.')))
    rows.append(check_maximum(
        'entry_coil_mass_kg', None, 'kg', lim['max_coil_mass_kg'],
        not_evaluated=(ENTRY_MASS_UNKNOWN, 'Not checked: the entry coil mass needs its core '
                                           'diameter, which the case does not give.')))
    rows.append(spool_check(coil['exit_coil_core_diameter_m'], lim['spool_diameters_m']))
    if stack_rows is None or lim['bending_force_range_n_per_chock'] is None:
        rows.append(_no_model_row('bending_force_n_per_chock', 'N per chock',
                                  lim['bending_force_range_n_per_chock'],
                                  'width_model.roll_stack (the roll stack model)'))
    else:
        rows.append(bending_row(lim['bending_force_range_n_per_chock'], stack_rows))
    rows.append(tilt_row(lim['screw_position_difference_range_m'], stack_rows))
    return rows


def spool_check(core, spools):
    q = 'exit_coil_core_diameter_m'
    if spools is None:
        return _row(q, 'spool', core, 'm', None, NOT_ENTERED,
                    'No spool diameters were entered, so the coil core was not checked.')
    if core is None:
        row = _row(q, 'spool', None, 'm', None, COIL_NOT_ENTERED,
                   'Not checked: the case has no exit coil (width_model.coil, inner and outer '
                   'radius).')
    else:
        best = min(spools, key=lambda d: (abs(d - core), d))
        fit = abs(best - core) <= SPOOL_MATCH_TOLERANCE_M
        text = ', '.join(fmt(d, 'm') for d in spools)
        row = _row(q, 'spool', core, 'm', best, FITS if fit else NO_SPOOL,
                   (f'The exit coil core, {fmt(core, "m")}, fits the entered spool of '
                    f'{fmt(best, "m")}.' if fit else
                    f'The exit coil core, {fmt(core, "m")}, matches none of the entered spools '
                    f'({text}).'),
                   margin=None)
    row['spools_m'] = list(spools)
    return row


# ============================================================================= roll stack rows
def _combined(quantity, check, unit, limit, levels, words):
    """One row whose status combines the per-level rows of the roll stack without choosing a
    level: outside when a level is outside, within when every level is within, otherwise not
    decided. The margins are per level (``levels``); the row's own margin is empty."""
    sts = [lv['status'] for lv in levels.values()]
    if any(x in NOT_MET for x in sts):
        status = OUTSIDE
    elif all(x == WITHIN for x in sts):
        status = WITHIN
    else:
        status = SEARCH_UNDECIDED
    reason = ' '.join(f'{name.capitalize()} level: {levels[name]["reason"]}'
                      for name in STACK_LEVELS if name in levels)
    row = _row(quantity, check, None, unit, limit, status, f'{words} {reason}')
    row['levels'] = levels
    return row


BENDING_HALF_REFERENCE = ('this is the symmetric half model\'s value, without the entered tilt, '
                          'entry wedge or strip offset: the full-length model has no bending '
                          'search')
BENDING_BASIS_HALF = ('Bending from the half (symmetric) roll stack model, the model that applies '
                      '(no tilt, entry wedge or off-centre strip).')
BENDING_BASIS_FULL = ('Bending from the half (symmetric) roll stack model as a symmetric '
                      'reference: the full-length model applies (a tilt, an entry wedge or an '
                      'off-centre strip) but has no bending search, so the tilt, wedge and strip '
                      'offset are not in this value; with an off-centre strip the half model is '
                      'not formed and the row is not decided.')


def bending_row(rng, stack_rows):
    """The bending row from the roll stack: per level the bending for a flat low-order profile
    against the entered range (the search ran over that range)."""
    lo, hi = rng
    levels = {}
    for name in STACK_LEVELS:
        d = stack_rows.get(name) or {}
        bf = d.get('bending') if isinstance(d.get('bending'), dict) else {}
        st = bf.get('status')
        if st == 'FOUND':
            j = bf['bending_n_per_chock']
            margin = min(j - lo, hi - j)
            ok = lo <= j <= hi
            levels[name] = {'status': WITHIN if ok else OUTSIDE, 'value': j, 'margin': margin,
                            'nearer_end': 'minimum' if j - lo <= hi - j else 'maximum',
                            'reason': (f'the bending for a flat low-order profile, '
                                       f'{fmt(j, "N per chock")}, is inside the entered range '
                                       f'{fmt(lo, "N per chock")} to {fmt(hi, "N per chock")} '
                                       f'(margin {fmt(margin, "N per chock")} to the nearer '
                                       'end).')}
        elif st in ('BEYOND_MAXIMUM_BENDING', 'BEYOND_MINIMUM_BENDING'):
            end = 'maximum' if st == 'BEYOND_MAXIMUM_BENDING' else 'minimum'
            at = fmt(hi if end == 'maximum' else lo, 'N per chock')
            levels[name] = {'status': OUTSIDE, 'value': None, 'margin': None,
                            'reason': f'the bending for a flat low-order profile lies beyond the '
                                      f'entered {end} ({at}).'}
        else:
            words = bf.get('sentence') or d.get('reason') or 'the roll stack gave no value.'
            levels[name] = {'status': SEARCH_UNDECIDED, 'value': None, 'margin': None,
                            'reason': 'not decided: ' + words[0].lower() + words[1:]}
        levels[name]['search_status'] = st
        if d.get('full_length_applies'):
            levels[name]['reason'] = (levels[name]['reason'].rstrip('.') + '; '
                                      + BENDING_HALF_REFERENCE + '.')
    full = any((stack_rows.get(n) or {}).get('full_length_applies') for n in STACK_LEVELS)
    row = _combined('bending_force_n_per_chock', 'range', 'N per chock', None, levels,
                    'Roll stack, the bending that would take out the order-2 flatness:')
    row['range'] = list(rng)
    row['basis'] = BENDING_BASIS_FULL if full else BENDING_BASIS_HALF
    return row


TILT_NO_MODEL = ('Not checked: the tilt that levels the strip needs the full-length roll stack '
                 'model, which runs only with width_model.roll_stack and a tilt, an entry wedge '
                 'or an off-centre strip; without them the half model applies.')
TILT_FRAME = ('screw position difference = far side minus near side of the upper roll pair '
              '(the model\'s screw positions; the lower pair mirrors it), counted from the base '
              'state of equal screw loads per side; the entered range is read in this frame')


def tilt_row(rng, stack_rows):
    """SPEC23 package 7: the tilt row. Without a range: not entered; with a range and the
    full-length model (some level carries ``tilt``): per level the tilt for a level strip
    against the range (combined without choosing a level); otherwise ``NOT_EVALUATED_NO_MODEL``
    with the reason."""
    q, unit = 'screw_position_difference_m', 'm'
    if rng is None:
        return _no_model_row(q, unit, None, '')
    if not stack_rows or not any(isinstance((stack_rows.get(n) or {}).get('tilt'), dict)
                                 or (stack_rows.get(n) or {}).get('full_length_applies')
                                 for n in STACK_LEVELS):
        row = _row(q, 'range', None, unit, None, NO_MODEL, TILT_NO_MODEL)
        row['range'] = list(rng)
        return row
    lo, hi = rng
    levels = {}
    for name in STACK_LEVELS:
        d = stack_rows.get(name) or {}
        tf = d.get('tilt') if isinstance(d.get('tilt'), dict) else {}
        st = tf.get('status')
        if st == 'FOUND':
            v = tf['screw_position_difference_m']
            margin = min(v - lo, hi - v)
            ok = lo <= v <= hi
            levels[name] = {'status': WITHIN if ok else OUTSIDE, 'value': v, 'margin': margin,
                            'nearer_end': 'minimum' if v - lo <= hi - v else 'maximum',
                            'reason': (f'the tilt that levels the strip, {fmt(v, "m")}, is '
                                       f'inside the entered range {fmt(lo, "m")} to '
                                       f'{fmt(hi, "m")} (margin {fmt(margin, "m")} to the '
                                       'nearer end).')}
        elif st in ('BEYOND_MAXIMUM_TILT', 'BEYOND_MINIMUM_TILT'):
            end = 'maximum' if st == 'BEYOND_MAXIMUM_TILT' else 'minimum'
            at = fmt(hi if end == 'maximum' else lo, 'm')
            levels[name] = {'status': OUTSIDE, 'value': None, 'margin': None,
                            'reason': f'the tilt that levels the strip lies beyond the entered '
                                      f'{end} ({at}).'}
        else:
            words = (tf.get('sentence') or d.get('full_length_reason') or d.get('reason')
                     or 'the full-length roll stack gave no value.')
            levels[name] = {'status': SEARCH_UNDECIDED, 'value': None, 'margin': None,
                            'reason': 'not decided: ' + words[0].lower() + words[1:]}
        levels[name]['search_status'] = st
    row = _combined(q, 'range', unit, None, levels,
                    'Roll stack (full length), the tilt that would take out the order-1 '
                    'flatness:')
    row['range'] = list(rng)
    row['frame'] = TILT_FRAME
    return row


SCREW_LOAD_BASIS_HALF = (
    'Load from the half (symmetric) roll stack model, the model that applies (no tilt, entry '
    'wedge or off-centre strip): the screw load of its base state, the total of both screws, '
    'against the entered maximum roll force, which a data sheet gives as the largest total '
    'rolling force of the stand.')
SCREW_LOAD_BASIS_FULL = (
    'Load from the full-length roll stack state with the entered tilt, entry wedge and strip '
    'position, the model that applies (SPEC23 package 7): its total screw load (both screws) '
    'against the entered maximum roll force, which a data sheet gives as the largest total '
    'rolling force of the stand. The two screw loads differ with a tilt; they are given per side '
    'and not checked, as the mill record has no limit per screw. Where that state was not '
    'formed the level is not checked: the half model\'s load is not used in its place.')


def screw_load_row(limit, stack_rows):
    """Per level the screw load of the roll stack state that applies against the entered maximum
    force: the full-length state's total (both screws) when the full-length model applies (a
    tilt, an entry wedge or an off-centre strip; not checked, with the reason, when that state
    was not formed), else the half model's base state."""
    q, unit = 'screw_load_from_roll_stack_n', 'N'
    if limit is None:
        return check_maximum(q, None, unit, None)
    levels = {}
    full = any((stack_rows.get(n) or {}).get('screw_load_model') == 'full_length'
               for n in STACK_LEVELS)
    for name in STACK_LEVELS:
        d = stack_rows.get(name) or {}
        v = d.get('screw_load_n')
        model = d.get('screw_load_model') or 'half'
        if v is None:
            why = str(d.get('screw_load_reason') or d.get('reason')
                      or 'the roll stack gave no state')
            levels[name] = {'status': SEARCH_UNDECIDED, 'value': None, 'margin': None,
                            'reason': 'not checked: ' + why + '.', 'load_from': model}
            continue
        r = check_maximum(q, v, unit, limit)
        levels[name] = {k: r[k] for k in ('status', 'value', 'margin', 'margin_fraction')}
        levels[name]['load_from'] = model
        text = r['reason'][0].lower() + r['reason'][1:]
        if model == 'full_length':
            near, far = d.get('screw_load_near_side_n'), d.get('screw_load_far_side_n')
            levels[name]['screw_load_near_side_n'] = near
            levels[name]['screw_load_far_side_n'] = far
            text = ('full-length state (the model that applies), total of both screws: ' + text
                    + (f' Per screw {fmt(near, unit)} near side and {fmt(far, unit)} far side '
                       '(the mill record has no limit per screw, so these are not checked).'
                       if near is not None and far is not None else ''))
        levels[name]['reason'] = text
    row = _combined(q, 'maximum', unit, limit, levels,
                    'Roll stack screw load (beside the roll force of the bite)'
                    + (', full-length model:' if full else ':'))
    row['load_from'] = 'full_length' if full else 'half'
    row['basis'] = SCREW_LOAD_BASIS_FULL if full else SCREW_LOAD_BASIS_HALF
    return row


# ============================================================================= section
def _summary(passes):
    best = {}
    for x in passes:
        for c in x['checks']:
            if c['margin'] is None:
                continue
            key = (c['quantity'], c['check'])
            if key not in best or c['margin'] < best[key]['tightest_margin']:
                best[key] = {'quantity': c['quantity'], 'check': c['check'], 'unit': c['unit'],
                             'tightest_margin': c['margin'],
                             'margin_fraction': c['margin_fraction'], 'pass': x['label'],
                             'status': c['status']}
    return [best[k] for k in sorted(best)]


def section(case, pass_states, heat_rows, stack_rows=None):
    """The ``mill_limits`` result. ``pass_states``: [(label, src, state or None, model name or
    None, reason or None)] for the case pass and every schedule pass (``reason`` says why there
    is no state); ``heat_rows``: label -> the pass heating row (or absent). ``stack_rows``
    (SPEC23 package 3, ``band_roll_stack.mill_limit_rows``): per feedback level the roll
    stack's bending for a flat low-order profile and base screw load, or None without the
    stack; then the bending row is a real check and the case pass gains the screw-load row."""
    lim = case['mill_limits']
    eta = lim['drive_efficiency'] if lim['drive_efficiency'] is not None else 1.0
    flags = [CHECKED_FLAG]
    if lim['drive_efficiency'] is None:
        flags.append(DRIVE_LOSS_FLAG)
    passes = []
    for label, src, state, model, reason in pass_states:
        q, pflags = pass_quantities(case, src, state, eta)
        torque = q['torque_per_work_roll_nm']
        checks = pass_checks(lim, q, reason if state is None else None,
                             torque is not None and torque < 0)
        if stack_rows is not None and label == 'case pass':
            checks.append(screw_load_row(lim['max_separating_force_n'], stack_rows))
        row = {'label': label, 'bite_model': model,
               'bite_status': 'NOMINAL_STATE_READ' if state is not None else 'NO_BITE',
               **q, 'checks': checks, 'pass_status': pass_status(checks),
               'flags': pflags,
               'power_balance': power_balance(case, src, q, heat_rows.get(label))}
        if state is None:
            row['no_bite_reason'] = reason
        passes.append(row)
        if any(c['status'] == OUTSIDE for c in checks):
            flags.append(EXCEEDED_FLAG)
        if any(c['status'] == BELOW and c['quantity'].endswith('reel_tension_n')
               for c in checks):
            flags.append(REEL_BELOW_FLAG)
        if LARGE_SLIP_POWER_FLAG in pflags:
            flags.append(LARGE_SLIP_POWER_FLAG)
    coil = coil_quantities(case)
    if coil['exit_coil_mass_kg'] is not None:
        flags.append(DENSITY_FLAG)
    cw = case_wide_checks(case, lim, coil, stack_rows)
    if any(c['status'] in NOT_MET for c in cw):
        flags.append(CASE_WIDE_FLAG)
    basis = [
        'Per pass: the nominal state of the roll-gap model the engine used for that pass '
        '(force, forward slip, torque per work roll); no other model.',
        'Roll surface speed V_r = u_x/(1 + f) with the roll gap\'s own slip at any value (a '
        'slip of 0.5 or more is used and flagged); with f unknown, V_r = u_x (L-BITE-04).',
        'Roll power P_roll = 2*T*V_r/R, both work rolls, at the rolls [D]; motor power '
        'P_roll/efficiency (efficiency 1 when not entered).',
        'Reel tension forces: entry tension stress * width * entry thickness, exit tension '
        'stress * width * exit thickness (whole width).',
        'Exit coil mass rho*pi*(R_o^2 - R_i^2)*width, rho 2700 kg/m3 [M: textbook value, not in '
        'the reports]; core diameter against the spools within 1e-6 m [D, SPEC23].',
        'Power curve: linear between the entered points, not extrapolated; one point gives that '
        'power from 0 up to its speed.',
        'Self-check: P_roll against the dissipation minus the net tension power of the pass '
        'heating, relative tolerance 1e-4 [D, SPEC23].']
    return {'status': STATUS, 'not_supplied': False, 'provenance': lim['provenance'],
            'drive_efficiency_used': eta, 'passes': passes,
            'case_wide': {'checks': cw, 'status': pass_status(cw),
                          'coil': coil},
            'summary': _summary(passes),
            'equipment_limits': asdict(equipment_limits(lim)),
            'basis': basis, 'flags': sorted(set(flags)), 'limitations': list(LIMITATIONS)}


def all_sentences(sec):
    """Every sentence of the section a plant reader may see (for the L2 tests)."""
    out = []
    for x in sec.get('passes') or []:
        out += [c['reason'] for c in x['checks']]
        out += [c['basis'] for c in x['checks'] if c.get('basis')]
        if x.get('no_bite_reason'):
            out.append(x['no_bite_reason'])
    cw = (sec.get('case_wide') or {}).get('checks') or []
    out += [c['reason'] for c in cw]
    out += [c['basis'] for c in cw if c.get('basis')]
    out += list(sec.get('limitations') or [])
    return out
