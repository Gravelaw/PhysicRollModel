"""Along the coil, part 3 (SPEC25 package 5): reel torque and tension budget through the ramps,
and the main drive at the speeds of the speed states.

Per pass of ``setup_check.along_coil.passes`` with a coil timeline, per reel (the unwind on the
ENTRY strip, the rewind on the EXIT strip) and per phase of the timeline that has tension
(``tension_on``, ``ramp_up``, ``steady``, ``deceleration``, ``tailout``), at the phase's start and
end coil radius (the radius extremes of the phase), the torque balance of the reel
[TR-SOL08 FT eq. 11, 12; TR-ABBAN VP; derived in SPEC25 for the unwind braking frame]::

    J_reel_shaft = N^2 J_motor + 0.5 pi rho b (R^4 - r^4)
    alpha = a_strip / R      a_strip: exit strip acceleration a (rewind), a h/H (unwind)
    rewind (driving):                    M_reel = F_x R + J alpha + N M_loss(w_motor)
    unwind (braking, positive retards):  M_reel = F_e R - J alpha - N M_loss(w_motor)
    M_motor = M_reel / N,  w_motor = N v / R,  P_motor = M_reel v / R

with ``a`` > 0 speeding up and < 0 slowing down, ``N`` the gear ratio (motor speed over reel
speed), ``M_loss = M_s + k w_motor`` at the motor shaft [TR-ABBAN VP] and ``rho``
``strip_buckling.ALUMINIUM_DENSITY_KG_M3`` (flag ``COIL_MASS_DENSITY_FROM_MEMORY``). The motor
torque is the torque that sets the tension exactly while the coil speeds up or slows down (the
inertia term carried in full).

Frames (L22): every torque, inertia and speed key says ``_reel_shaft_`` or ``_motor_shaft_``; the
one conversion between them is ``shaft`` (gear ratio 1 gives equal values; tested). The reel
inertia at the reel shaft is ``N^2`` times the motor-shaft value of
``mill_dynamics.reel_inertia_kg_m2`` (the frame of ``foil_gauge.reel_side``). Strip quantities
say ``entry_strip`` or ``exit_strip``.

Tension error through a ramp, two estimates [TR 1.2 (g), derived there]: ``dF = e J a_strip /
R^2``, rewind speeding up low, unwind speeding up high, reversed when slowing down; "without
inertia compensation" ``e = 1``; "with compensation" ``e`` as entered under
``along_coil.inertia_compensation_error_fraction``, else the band one foil-mill listing states for
its tension while accelerating, ±3 % of the set tension [TR-DHM VP; P3-M2 VP]: that listing's
figure, not this mill, never a limit. ``inertia_compensation: 'off'`` on a drive shows the first
estimate only on that reel.

The gauge error the tension errors leave (per tension estimate and per gauge response of the
set-up check's gauge budget, C6): ``dh/h = e_se dF_e/F_e + e_sx dF_x/F_x`` with the signs of the
phase, the sum of magnitudes beside; the sum of magnitudes of the final checked pass is compared
with the product's thickness tolerance (``setup_check.targets_used``) during the ramp only, over
the ramp's length of strip, at the budget's held setting with no gauge control credited. It is
not added to the thickness budget and changes no row of the table.

The lowest tension a reel holds during a ramp: ``F_hold = e J |a| / R^2`` at the phase's worst
radius, computed by the tool (beside, never a headline), with the entered reel-tension minimum
beside it.

The main drive at the speeds of the speed states (package 3, per friction end, the reading "if
the gauge is held at the run gauge"): torque per work roll and motor power against
``mill_limits.max_torque_per_work_roll_nm`` and the power curve; no value between grid speeds; a
state the roll-gap model refuses is not checked at that speed. The main drive's own inertia
torque is not modelled.

No default stands for a mill value (L20): the gear ratio and the motor inertia come from the
drive record, else from ``foil_gauge_control.reels.<side>`` (the basis names it), the gear ratio
there only when it was entered (``gear_ratio_entered``; the gauge loop reads a reel without one as
a direct drive, the reel budget does not); neither: the reel reads "not computed: needs ..." and
shows only what needs neither (at the reel shaft: the tension torque, the reel speed and the
coil's own inertia torque). A limit not entered reads "not checked: needs ..." with its plain name and key; the loss
torque not entered is left out of the torque and said so.

Errors (L6): the reels of each pass are formed inside their own guard; an error is that pass's
``FAILED`` status, never the timeline's, the speed states' or the table's."""
import json
import math

from . import band_process as bproc
from . import coil_course as cc
from . import mill_limits as ml
from . import setup_check as sc
from .strip_buckling import ALUMINIUM_DENSITY_KG_M3

SIDES = ('entry', 'exit')
REEL = {'entry': 'unwind', 'exit': 'rewind'}
STRIP = {'entry': 'entry strip', 'exit': 'exit strip'}
SIGN = {'entry': -1.0, 'exit': 1.0}      # +1: the reel drives (rewind); -1: it brakes (unwind)
PHASES = ('tension_on', 'ramp_up', 'steady', 'deceleration', 'tailout')
RAMPS = ('ramp_up', 'deceleration')
POINTS = ('start', 'end')
TENSION_ESTIMATES = ('without_compensation', 'with_compensation')
GAUGE_RESPONSES = sc.GAUGE_ESTIMATES           # gap open; rolls touching, both levels
STATUS_RESPONSES = sc.STATUS_ESTIMATES         # the two the status uses (open point O8)
# the band one foil-mill listing states for its tension while accelerating, as a share of the
# set tension [TR-DHM VP; P3-M2 VP]: that listing's figure, not this mill; never a limit
LISTING_TENSION_BAND_FRACTION = 0.03
LISTING_WORDS = ('the band one foil-mill listing states for its tension while accelerating '
                 '(TR-DHM, read as a vendor page): that listing\'s figure, not this mill')
PASS_STATUSES = ('COMPUTED', 'NOT_COMPUTED_NO_TIMELINE', 'NOT_A_CHECKED_PASS', 'FAILED')
REEL_STATUSES = ('COMPUTED', 'NOT_COMPUTED_NEEDS_INPUT', 'NOT_COMPUTED_ZERO_SET_TENSION')
ROW_STATUSES = (ml.WITHIN, ml.OUTSIDE, ml.BELOW, ml.OUTSIDE_CURVE, ml.NOT_ENTERED, ml.NO_BITE,
                ml.REGENERATIVE)
EVALUATED = (ml.WITHIN, ml.OUTSIDE, ml.BELOW)
ERROR_STATUSES = ('COMPUTED', 'FROM_YOUR_ERROR_FRACTION', 'ONE_LISTING_STATED_BAND',
                  'NOT_SHOWN_COMPENSATION_OFF', 'NO_ACCELERATION')
HOLD_STATUSES = ('SET_TENSION_BELOW', 'SET_TENSION_AT_OR_ABOVE', 'NOT_FORMED_LISTING_BAND',
                 'NOT_SHOWN_COMPENSATION_OFF')
GAUGE_STATUSES = ('WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE',
                  'OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE',
                  'NOT_COMPARED_NOT_THE_FINAL_PASS', 'NOT_COMPARED_NO_TOLERANCE',
                  'NOT_COMPUTED_NO_ELASTICITIES')
PHASE_WORDS = {'tension_on': 'while tension comes on', 'ramp_up': 'while speeding up',
               'steady': 'during the run', 'deceleration': 'while slowing down',
               'tailout': 'during the tail'}
ESTIMATE_WORDS = {'without_compensation': 'without inertia compensation',
                  'with_compensation': 'with inertia compensation'}
LIMIT_WORDS = {'max_motor_torque_n_m': 'maximum torque at the motor shaft',
               'min_motor_torque_n_m': 'lowest steady torque at the motor shaft',
               'max_motor_power_w': 'maximum power',
               'max_motor_speed_rad_s': 'maximum speed at the motor shaft'}
INPUT_WORDS = {'gear_ratio': 'gear ratio (motor speed over reel speed)',
               'motor_inertia_kg_m2': 'motor inertia at the motor shaft',
               'loss_torque_static_n_m': 'static loss torque at the motor shaft',
               'loss_torque_per_rad_s': 'loss torque per motor speed at the motor shaft'}
_EXP = {'torque': -1, 'speed': 1, 'inertia': -2}

BASIS = (
    'Reel torque balance per pass, reel and phase with tension, at the phase\'s start and end '
    'coil radius [TR-SOL08 FT eq. 11, 12; TR-ABBAN VP; derived in SPEC25 for the unwind braking '
    'frame]: rewind (driving) M_reel = F_x R + J a/R + N M_loss; unwind (braking, positive '
    'retards) M_reel = F_e R - J a h/H / R - N M_loss; J at the reel shaft N^2 J_motor + '
    '0.5 pi rho b (R^4 - r^4) with rho 2700 kg/m3 [M: textbook value, not in the reports]; '
    'motor torque M_reel / N, motor speed N v / R, motor power M_reel v / R; a > 0 speeding up, '
    '< 0 slowing down, the constant acceleration of the timeline.',
    'The motor torque is the torque that holds the set tension while the coil speeds up or slows '
    'down (the inertia term carried in full); the coil radii are the timeline\'s, not the coil '
    'radius of the gauge loop\'s reel record.',
    'Tension error through a ramp [TR 1.2 (g), derived there]: dF = e J a_strip / R^2, the rewind '
    'tension low and the unwind tension high while speeding up, reversed while slowing down; '
    'without inertia compensation e = 1; with compensation e as you entered it '
    '(setup_check.along_coil.inertia_compensation_error_fraction), else ±3 % of the set '
    'tension, the band one foil-mill listing states for its tension while accelerating '
    '[TR-DHM VP; P3-M2 VP]: that listing\'s figure, not this mill, never a limit.',
    'Gauge error left by the tension errors: dh/h = e_se dF_e/F_e + e_sx dF_x/F_x with the '
    'relative gauge elasticities to the entry and exit tension of the set-up check\'s gauge '
    'budget (each gauge response), the signs of the phase, and the sum of magnitudes beside; the '
    'sum of magnitudes is compared with the product\'s thickness tolerance on the final checked '
    'pass during the ramp only, over the ramp\'s exit strip, at the budget\'s held setting with '
    'no gauge control credited. It is not added to the thickness budget.',
    'Lowest tension held during a ramp: F_hold = e J |a| / R^2 at the phase\'s worst radius, '
    'computed by the tool (shown beside the entered reel-tension minimum, never as a limit you '
    'entered); with the listing\'s band the error scales with the set tension, so it sets no '
    'lowest tension.',
    'Main drive at the speeds of the speed states (each speed as if steady, the reading "if the '
    'gauge is held at the run gauge"), per friction end: torque per work roll and motor power '
    'against the entered maximum torque and power curve (the mill-limit rules); no value between '
    'the grid speeds; a state the roll-gap model refuses is not checked at that speed. The main '
    'drive\'s own inertia torque is not modelled.',
)
LIMITATIONS = (
    'The reel torque is a quasi-static balance at constant acceleration: no tension controller, '
    'no bridle, no span dynamics and no torque ripple are modelled; the inertia comes from the '
    'coil geometry (no packing factor) and the drive data you enter.',
    'The tension errors are two estimates, not a record of a tension controller: without '
    'compensation the full inertia force, with compensation your error share or one listing\'s '
    'stated band; the gauge error they leave holds the screw and credits no gauge control.',
)
MAIN_INERTIA = ('The main drive\'s own inertia torque while speeding up or slowing down is not '
                'modelled: the mill limits hold no roll or motor inertia of the main drive.')
NO_INTERPOLATION = ('The main drive is checked at the speeds of the speed states only; values '
                    'between them are not interpolated.')


# ============================================================================== frames
def shaft(value, quantity, gear_ratio, to):
    """The one conversion between the reel and the motor shaft (L22): torque ``M_motor = M_reel /
    N``, speed ``w_motor = N w_reel``, inertia ``J_motor = J_reel / N^2`` (``to`` 'motor'), and
    back (``to`` 'reel'); N = motor speed / reel speed."""
    k = _EXP[quantity]
    if to == 'motor':
        return value * gear_ratio ** k
    if to == 'reel':
        return value / gear_ratio ** k
    raise ValueError(f'shaft must be "motor" or "reel", not {to!r}')


def reel_inertia_reel_shaft_kg_m2(motor_inertia_motor_shaft_kg_m2, gear_ratio, width_m,
                                  coil_radius_m, core_radius_m,
                                  density_kg_m3=ALUMINIUM_DENSITY_KG_M3, packing_factor=None):
    """``N^2 J_motor + 0.5 pi rho b (R^4 - r^4)`` at the reel shaft: ``mill_dynamics.
    reel_inertia_kg_m2`` (motor shaft) times ``N^2``. A motor inertia of zero (which that helper
    refuses) gives the coil term alone, the same formula. ``packing_factor`` (SPEC30 package 3):
    None is today's expression; a factor multiplies the coil term."""
    from . import foil_gauge
    if packing_factor is not None:
        jm = (shaft(motor_inertia_motor_shaft_kg_m2, 'inertia', gear_ratio, 'reel')
              if motor_inertia_motor_shaft_kg_m2 > 0 else 0.0)
        return jm + coil_inertia_reel_shaft_kg_m2(width_m, coil_radius_m, core_radius_m,
                                                  density_kg_m3, packing_factor)
    if motor_inertia_motor_shaft_kg_m2 > 0:
        j = foil_gauge.reel_inertia_kg_m2(motor_inertia_motor_shaft_kg_m2, density_kg_m3,
                                          width_m, coil_radius_m, core_radius_m, gear_ratio)
        return shaft(j, 'inertia', gear_ratio, 'reel')
    return 0.5 * math.pi * density_kg_m3 * width_m * (coil_radius_m ** 4 - core_radius_m ** 4)


def reel_point(side, tension_n, coil_radius_m, strip_speed_m_s, strip_acceleration_m_s2,
               inertia_reel_shaft_kg_m2, gear_ratio, loss=None):
    """One reel at one coil radius. ``side`` 'entry' (unwind, braking) or 'exit' (rewind,
    driving); ``tension_n`` the set tension of that strip; ``strip_speed_m_s`` and
    ``strip_acceleration_m_s2`` of that strip (the entry strip: the exit values times h/H);
    ``loss`` ``(M_s, k)`` at the motor shaft, or None (left out). Pure arithmetic."""
    s = SIGN[side]
    R, J, N = coil_radius_m, inertia_reel_shaft_kg_m2, gear_ratio
    w_reel = strip_speed_m_s / R
    w_motor = shaft(w_reel, 'speed', N, 'motor')
    m_tension = tension_n * R
    m_inertia = J * strip_acceleration_m_s2 / R
    m_loss = None if loss is None else shaft(loss[0] + loss[1] * w_motor, 'torque', N, 'reel')
    m_reel = m_tension + s * (m_inertia + (m_loss or 0.0))
    df = -s * J * strip_acceleration_m_s2 / (R * R)        # e = 1: no compensation
    return {'coil_radius_m': R, 'inertia_reel_shaft_kg_m2': J,
            'speed_reel_shaft_rad_s': w_reel, 'speed_motor_shaft_rad_s': w_motor,
            'tension_torque_reel_shaft_n_m': m_tension,
            'inertia_torque_reel_shaft_n_m': m_inertia,
            'loss_torque_reel_shaft_n_m': m_loss,
            'torque_reel_shaft_n_m': m_reel,
            'torque_motor_shaft_n_m': shaft(m_reel, 'torque', N, 'motor'),
            'motor_power_w': m_reel * w_reel,
            'tension_error_without_compensation_n': df}


# ============================================================================== sources
def check_sources(fgc, lim):
    """One source for the gear ratio and the motor inertia (L20): a drive value and the gauge
    loop's reel value of the same reel must not differ when both are entered. A reel record
    without an entered gear ratio (``gear_ratio_entered`` false: the gauge loop reads it as a
    direct drive) is not compared. Raises ValueError naming both keys."""
    reels = (fgc or {}).get('reels') or {}
    for side in SIDES:
        d, r = (lim or {}).get(f'{side}_reel_drive'), reels.get(side)
        if d is None or r is None:
            continue
        for k in ('gear_ratio', 'motor_inertia_kg_m2'):
            if k == 'gear_ratio' and not r.get('gear_ratio_entered'):
                continue
            if d[k] is not None and d[k] != r[k]:
                raise ValueError(f'mill_limits.{side}_reel_drive.{k} and '
                                 f'foil_gauge_control.reels.{side}.{k} differ; enter one')


def resolve(case, side):
    """The drive values of one reel, where each comes from, and the missing ones."""
    lim = case.get('mill_limits') or {}
    drive = lim.get(f'{side}_reel_drive')
    reel = ((case.get('foil_gauge_control') or {}).get('reels') or {}).get(side)
    vals, src, missing = {}, {}, []
    for k in ('gear_ratio', 'motor_inertia_kg_m2'):
        if drive is not None and drive[k] is not None:
            vals[k], src[k] = drive[k], f'mill_limits.{side}_reel_drive.{k}'
        elif reel is not None and reel.get(k) is not None and (
                k != 'gear_ratio' or reel.get('gear_ratio_entered')):
            # the reel record's gear ratio only when it was entered there (that record reads a
            # reel without one as a direct drive; no default stands for a mill value, L20)
            vals[k], src[k] = reel[k], f'foil_gauge_control.reels.{side}.{k}'
        else:
            vals[k] = None
            missing.append({'key': f'mill_limits.{side}_reel_drive.{k} or '
                                   f'foil_gauge_control.reels.{side}.{k}',
                            'name': f'the {REEL[side]} reel\'s {INPUT_WORDS[k]}'})
    direct = (reel is not None and not reel.get('gear_ratio_entered')
              and src.get('gear_ratio', '').startswith('mill_limits'))
    loss_keys = ('loss_torque_static_n_m', 'loss_torque_per_rad_s')
    gone = [k for k in loss_keys if drive is None or drive[k] is None]
    loss = None if gone else (drive[loss_keys[0]], drive[loss_keys[1]])
    return {'drive': drive, 'values': vals, 'sources': src, 'missing': missing, 'loss': loss,
            'gauge_loop_reads_direct_drive': direct,
            'loss_missing': [{'key': f'mill_limits.{side}_reel_drive.{k}',
                              'name': f'the {REEL[side]} reel\'s {INPUT_WORDS[k]}'}
                             for k in gone],
            'compensation': None if drive is None else drive['inertia_compensation']}


# ============================================================================== rows
def _limit_row(side, check, value, unit, limit, kind, regen=None):
    """One reel-drive value against one entered limit (mill-limit vocabulary)."""
    key = f'mill_limits.{side}_reel_drive.{check}'
    what = f'the {REEL[side]} reel motor\'s {LIMIT_WORDS[check]}'
    row = {'check': check, 'kind': kind, 'value': value, 'unit': unit, 'limit': limit,
           'limit_key': key, 'limit_origin': 'entered', 'margin': None,
           'margin_fraction': None}
    if limit is None:
        row.update(status=ml.NOT_ENTERED, sentence=f'Not checked: needs {what} ({key}).')
        return row
    if regen is not None:
        row.update(status=ml.REGENERATIVE, sentence=regen)
        return row
    m, f, _, ref = sc.margin_of(value, limit, kind)
    within = sc.is_within(m, ref)
    row.update(margin=m, margin_fraction=f,
               status=ml.WITHIN if within else (ml.OUTSIDE if kind == 'maximum' else ml.BELOW))
    # a zero limit forms no share (``margin_of`` gives None): the absolute margin only
    share = '' if f is None else f' ({sc.q(abs(f), "fraction")} of it)'
    room = (f'{sc.q(abs(m), unit)}{share} '
            f'{"below" if kind == "maximum" else "above"} it' if within else
            f'{"above" if kind == "maximum" else "below"} it by {sc.q(abs(m), unit)}')
    row['sentence'] = (f'{sc.q(value, unit)} against {what} of {sc.q(limit, unit)} you entered '
                       f'({key}): {"within the limit" if within else "outside the limit"}, '
                       f'{room}.')
    return row


def _regen_words(side, m_motor):
    act = 'drive, not brake' if side == 'entry' else 'brake, not drive'
    return (f'Not checked: the {REEL[side]} would have to {act}, here (torque '
            f'{sc.q(m_motor, "N m")} at the motor shaft); a limit for that is not known.')


def _checks(side, pt, drive):
    d = drive or {}
    regen = _regen_words(side, pt['torque_motor_shaft_n_m']) \
        if pt['torque_motor_shaft_n_m'] < 0 else None
    return [_limit_row(side, 'max_motor_torque_n_m', pt['torque_motor_shaft_n_m'], 'N m',
                       d.get('max_motor_torque_n_m'), 'maximum', regen),
            _limit_row(side, 'min_motor_torque_n_m', pt['torque_motor_shaft_n_m'], 'N m',
                       d.get('min_motor_torque_n_m'), 'minimum', regen),
            _limit_row(side, 'max_motor_power_w', pt['motor_power_w'], 'W',
                       d.get('max_motor_power_w'), 'maximum', regen),
            _limit_row(side, 'max_motor_speed_rad_s', pt['speed_motor_shaft_rad_s'], 'rad/s',
                       d.get('max_motor_speed_rad_s'), 'maximum')]


# ============================================================================== one reel
def _error_with(side, pt, F, a_side, e_entered, comp):
    """The tension error "with compensation" at one point of a ramp."""
    if comp == 'off':
        return {'status': 'NOT_SHOWN_COMPENSATION_OFF', 'tension_error_n': None,
                'share_of_set_tension': None}
    if e_entered is not None:
        df = e_entered * pt['tension_error_without_compensation_n']
        return {'status': 'FROM_YOUR_ERROR_FRACTION', 'error_fraction': e_entered,
                'tension_error_n': df, 'share_of_set_tension': df / F}
    return {'status': 'ONE_LISTING_STATED_BAND', 'tension_error_n': None,
            'tension_error_magnitude_n': LISTING_TENSION_BAND_FRACTION * F,
            'share_of_set_tension': None,
            'share_magnitude_of_set_tension': LISTING_TENSION_BAND_FRACTION}


def reel(case, side, tl, F, b, e_entered):
    """The reel of one side over the phases of one timeline ``tl`` (set tension ``F`` of that
    strip, strip width ``b``)."""
    rs = resolve(case, side)
    lim = case.get('mill_limits') or {}
    rng = lim.get(f'{side}_reel_tension_range_n')
    out = {'side': side, 'reel': REEL[side], 'strip': STRIP[side],
           'set_tension_n': F, 'set_tension_frame': STRIP[side],
           'gear_ratio': rs['values']['gear_ratio'],
           'motor_inertia_motor_shaft_kg_m2': rs['values']['motor_inertia_kg_m2'],
           'sources': rs['sources'], 'drive_entered': rs['drive'] is not None,
           'gauge_loop_reads_direct_drive': rs['gauge_loop_reads_direct_drive'],
           'inertia_compensation': rs['compensation'],
           'loss_torque': ('INCLUDED' if rs['loss'] is not None else 'NOT_INCLUDED_NEEDS_INPUT'),
           'loss_missing': rs['loss_missing'],
           'core_radius_m': tl['coil'][f'{side}_core_radius_m'],
           'entered_tension_minimum_n': None if rng is None else rng[0]}
    name = f'the {REEL[side]} reel'
    if rs['missing']:
        s = (f'The torque of {name} is not computed: it needs '
             f'{cc.missing_words(rs["missing"])}.')
        part = without_drive(side, tl, F, b)
        if _side_has(_idle(case), side):                     # SPEC30 package 4 (added key)
            for q in part:
                q['idle_rolls'] = idle_at_gap(side, F, idle_roll_terms(
                    _idle(case)['rolls'], side,
                    q[f'{STRIP[side].replace(" ", "_")}_acceleration_m_s2']))
        return dict(out, status='NOT_COMPUTED_NEEDS_INPUT', missing=rs['missing'],
                    points_without_drive=part, sentence=s,
                    sentences=[s, _without_drive_sentence(side, part)])
    if not F > 0:
        s = (f'The torque budget of {name} is not computed: the set tension of the '
             f'{STRIP[side]} is zero, so no share of it can be formed.')
        return dict(out, status='NOT_COMPUTED_ZERO_SET_TENSION', sentence=s, sentences=[s])
    N, Jm = rs['values']['gear_ratio'], rs['values']['motor_inertia_kg_m2']
    H, h = tl['entry_thickness_m'], tl['exit_thickness_m']
    k = h / H if side == 'entry' else 1.0
    r = tl['coil'][f'{side}_core_radius_m']
    rate = {'ramp_up': tl['ramps']['up']['rate_m_s2'],
            'deceleration': -tl['ramps']['down']['rate_m_s2']}
    points, holds = [], []
    for ph in tl['phases']:
        if ph['phase'] not in PHASES:
            continue
        a_exit = rate.get(ph['phase'], 0.0)
        a_side = a_exit * k
        for at in POINTS:
            R = ph[f'{at}_{side}_coil_radius_m']
            v = ph[f'{at}_exit_speed_m_s'] * k
            J = reel_inertia_reel_shaft_kg_m2(Jm, N, b, R, r, packing_factor=_phi(tl, side))
            pt = reel_point(side, F, R, v, a_side, J, N, rs['loss'])
            pt.update(phase=ph['phase'], point=at, **{
                f'{STRIP[side].replace(" ", "_")}_speed_m_s': v,
                f'{STRIP[side].replace(" ", "_")}_acceleration_m_s2': a_side})
            pt['checks'] = _checks(side, pt, rs['drive'])
            if _side_has(_idle(case), side):                 # SPEC30 package 4 (added key)
                pt['idle_rolls'] = idle_at_gap(side, F, idle_roll_terms(
                    _idle(case)['rolls'], side, a_side))
            if ph['phase'] in RAMPS:
                df = pt['tension_error_without_compensation_n']
                pt['tension_error'] = {
                    'without_compensation': {'status': 'COMPUTED', 'tension_error_n': df,
                                             'share_of_set_tension': df / F},
                    'with_compensation': _error_with(side, pt, F, a_side, e_entered,
                                                     rs['compensation'])}
                pt['lowest_holdable_tension_n'] = abs(df)
            points.append(pt)
        if ph['phase'] in RAMPS:
            holds += _holds(side, ph, [p for p in points if p['phase'] == ph['phase']], F,
                            e_entered, rs['compensation'], out['entered_tension_minimum_n'])
    out.update(status='COMPUTED', points=points, lowest_holdable_tension=holds)
    out['weakest'] = _weakest(points)
    out['sentences'] = _reel_sentences(out, tl)
    out['sentence'] = out['sentences'][0]
    return out


def coil_inertia_reel_shaft_kg_m2(width_m, coil_radius_m, core_radius_m,
                                  density_kg_m3=ALUMINIUM_DENSITY_KG_M3, packing_factor=None):
    """The coil's own inertia at the reel shaft, 0.5 pi rho b (R^4 - r^4): no gear ratio and
    no motor in it; times ``packing_factor`` when one is given (SPEC30 package 3)."""
    j = 0.5 * math.pi * density_kg_m3 * width_m * (coil_radius_m ** 4 - core_radius_m ** 4)
    return j if packing_factor is None else packing_factor * j


# ============================================================================== idle rolls
# SPEC30 package 4: the rolls the strip turns between a reel and the roll gap. The balance of a
# roll across its wrap, dT = (J / R^2) a + M_drag / R [ID-SHE07 EX eq. 13; ID-LYN17 EX eq. 5;
# drag ID-DOB97 AB; spin-down J x deceleration ID-WAL AB, ID-WALT VP]; J thin shell m R^2,
# solid m R^2 / 2, tube m (R^2 + (R - t)^2) / 2 [derived in SPEC30]. No default: a missing drag
# torque leaves the drag term out, said.
IDLE_STATEMENT = ('The rolls the strip turns between the reel and the roll gap: a screening '
                  'estimate from the roll data you entered, not compared with a mill.')
IDLE_BASIS = (
    'Across a roll the strip turns the tension changes by dT = (J / R^2) a + M_drag / R, J the '
    'roll\'s inertia about its axis, R its radius, a the strip acceleration there and M_drag the '
    'drag torque of its bearings and seals [ID-SHE07 EX eq. 13; ID-LYN17 EX eq. 5; drag ID-DOB97 '
    'AB; a drag torque from a spin-down test is J times the deceleration, ID-WAL AB, ID-WALT '
    'VP]. The sources are on web handling in general, not on foil mills.',
    'J from the mass and form you entered [derived in SPEC30]: thin shell m R^2, solid roll '
    'm R^2 / 2, tube m (R^2 + (R - t)^2) / 2 with t the wall; or the inertia you entered.',
    'Exit side (between the roll gap and the rewind): the tension at the roll gap is the rewind '
    'tension minus the sum of the terms; entry side (between the unwind and the roll gap): the '
    'unwind tension plus the sum, with the entry strip\'s acceleration (h / H times the exit '
    'strip\'s). The inertia term changes sign with the acceleration (speeding up lowers the exit '
    'tension at the roll gap and raises the entry one); the drag always opposes the strip\'s '
    'motion, so it lowers the exit tension at the roll gap and raises the entry one at every '
    'speed.',
    'The gauge error it leaves while the speed changes: dh/h = e_s dF / F with the gauge '
    'elasticity e_s to that tension of the set-up check\'s gauge budget, each gauge response; '
    'not added to the thickness budget and no gauge control credited (as the coil\'s own '
    'inertia error above).',
    'List every roll the strip wraps between the roll gap and the place where the tension is '
    'made or measured: with the tension made by the reel\'s torque, every roll between the reel '
    'and the roll gap; with a tension-measuring roll, only the rolls between that roll and the '
    'roll gap. The deflector diameters of kinematics.deflector_roll_diameters_m (for the mark '
    'rules) are not read here.')
IDLE_LIMITATION = ('The rolls the strip turns are taken from the roll data you entered; a '
                   'tension measured at a roll and a tension controller are not modelled.')
IDLE_STEADY_SENTENCE = ('a steady offset of the tension at the roll gap from the tension the '
                        'reel makes; a tension control that measures the tension at a roll '
                        'after these rolls removes it')


def idle_roll_inertia(roll):
    """(J in kg m², basis words) of one entered roll the strip turns (SPEC30 package 4)."""
    R = roll['diameter_m'] / 2.0
    if roll.get('inertia_kg_m2') is not None:
        return roll['inertia_kg_m2'], 'the inertia you entered'
    m, form = roll['mass_kg'], roll['form']
    if form == 'thin_shell':
        return m * R * R, 'a thin shell, m R²'
    if form == 'solid':
        return m * R * R / 2.0, 'a solid roll, m R² / 2'
    t = roll['wall_m']
    return m * (R * R + (R - t) ** 2) / 2.0, 'a tube, m (R² + (R − t)²) / 2'


def idle_roll_terms(rolls, side, a_side):
    """The rolls of ``side`` at the strip acceleration ``a_side`` of that strip: per roll
    ``{'name', 'j_over_r2_kg', 'inertia_term_n', 'drag_term_n', 'basis'}`` (``inertia_term_n``
    = J/R² a; ``drag_term_n`` = M_drag / R, None without a drag torque) and their sums."""
    out, drag_out = [], []
    for r in rolls or []:
        if r['side'] != side:
            continue
        R = r['diameter_m'] / 2.0
        j, how = idle_roll_inertia(r)
        jr2 = j / (R * R)
        drag = None if r.get('drag_torque_n_m') is None else r['drag_torque_n_m'] / R
        if drag is None:
            drag_out.append(r['name'])
        out.append({'name': r['name'], 'diameter_m': r['diameter_m'], 'inertia_kg_m2': j,
                    'j_over_r2_kg': jr2, 'inertia_term_n': jr2 * a_side, 'drag_term_n': drag,
                    'basis': f'J from {how}' + ('' if drag is not None else
                                                 '; no drag torque entered: left out')})
    return {'rolls': out, 'inertia_sum_n': math.fsum(x['inertia_term_n'] for x in out),
            'drag_sum_n': math.fsum(x['drag_term_n'] for x in out
                                    if x['drag_term_n'] is not None),
            'drag_left_out': drag_out}


def idle_at_gap(side, F, terms):
    """The tension at the roll gap with the rolls of one side (SPEC30 package 4): exit
    F - sum(J/R² a) - sum(M/R); entry F + sum(J/R² a) + sum(M/R)."""
    s = -1.0 if side == 'exit' else 1.0
    diff = s * (terms['inertia_sum_n'] + terms['drag_sum_n'])
    return {'terms': terms, 'tension_at_roll_gap_n': F + diff, 'difference_n': diff,
            'share_of_set_tension': diff / F if F > 0 else None}


def _idle(case):
    return (((case.get('setup_check') or {}).get('along_coil')) or {}).get('idle_rolls')


def _side_has(idle, side):
    return idle is not None and any(r['side'] == side for r in idle['rolls'])


def idle_block(idle, tl, tensions, elasticities, reels):
    """``reels.idle_rolls`` of one pass (SPEC30 package 4): per ramp and side the difference
    of the tension at the roll gap from the reel's set tension, the gauge error it leaves per
    gauge response (``elasticities``: the set-up check's, or None) with the coil's own inertia
    error beside (``reels``: {side: reel}); the steady run's drag; the sentences."""
    H, h = tl['entry_thickness_m'], tl['exit_thickness_m']
    rate = {'ramp_up': tl['ramps']['up']['rate_m_s2'],
            'deceleration': -tl['ramps']['down']['rate_m_s2']}
    rolls = []
    for r in idle['rolls']:
        j, how = idle_roll_inertia(r)
        R = r['diameter_m'] / 2.0
        rolls.append(dict(r, inertia_used_kg_m2=j, inertia_from=how,
                          j_over_r2_kg=j / (R * R)))
    ramps, sentences = {}, [IDLE_STATEMENT]
    for ph in RAMPS:
        sides = {}
        for side in SIDES:
            if not _side_has(idle, side):
                continue
            k = h / H if side == 'entry' else 1.0
            a = rate[ph] * k
            F = tensions[side]
            g = idle_at_gap(side, F, idle_roll_terms(idle['rolls'], side, a))
            g['strip_acceleration_m_s2'] = a
            g['set_tension_n'] = F
            ge = {}
            for resp in GAUGE_RESPONSES:
                e = ((elasticities or {}).get(resp) or {}).get(f'{side}_tension')
                if e is None or not F > 0:
                    continue
                rolls_part = e * g['difference_n'] / F
                coil = None
                rl = reels.get(side) or {}
                if rl.get('status') == 'COMPUTED':
                    pts = [p for p in rl['points'] if p['phase'] == ph]
                    if pts:
                        worst = max(pts, key=lambda p: abs(
                            p['tension_error_without_compensation_n']))
                        coil = e * worst['tension_error_without_compensation_n'] / F
                ge[resp] = {'elasticity': e, 'fraction': rolls_part,
                            'coil_inertia_without_compensation_fraction': coil,
                            'sum_of_magnitudes_fraction': (
                                None if coil is None else abs(rolls_part) + abs(coil))}
            g['gauge_error'] = ge
            sides[side] = g
        ramps[ph] = sides
    steady = {}
    for side in SIDES:
        if not _side_has(idle, side):
            continue
        g = idle_at_gap(side, tensions[side], idle_roll_terms(idle['rolls'], side, 0.0))
        g['sentence'] = IDLE_STEADY_SENTENCE
        steady[side] = g
    names = {'entry': ('the entry strip', 'the unwind'), 'exit': ('the exit strip', 'the rewind')}
    for ph in RAMPS:
        for side, g in ramps[ph].items():
            strip, reel_w = names[side]
            d = g['difference_n']
            more = 'more' if d > 0 else 'less'
            gap = (g['gauge_error'].get('gap_open') or {}).get('fraction')
            t = (f'{PHASE_WORDS[ph][:1].upper()}{PHASE_WORDS[ph][1:]}, {strip} at the roll gap '
                 f'carries {sc.q(abs(d), "N")} {more} than {reel_w} makes '
                 f'({sc.q(abs(g["share_of_set_tension"]), "fraction")} of the set tension)')
            if gap is not None:
                t += f', {sc.q(abs(gap), "fraction")} of the gauge with the gap open'
            sentences.append(t + '.')
    for side, g in steady.items():
        strip, reel_w = names[side]
        if g['terms']['drag_sum_n'] > 0:
            sentences.append(f'During the run, {strip} at the roll gap carries '
                             f'{sc.q(abs(g["difference_n"]), "N")} '
                             f'{"more" if g["difference_n"] > 0 else "less"} than {reel_w} makes '
                             f'({sc.q(abs(g["share_of_set_tension"]), "fraction")} of the set '
                             f'tension) from the drag of its rolls: {IDLE_STEADY_SENTENCE}.')
        left = g['terms']['drag_left_out']
        if left:
            sentences.append(f'No drag torque is entered for {cc._join(left)}: the drag of '
                             'those rolls is left out.')
    return {'status': 'COMPUTED', 'statement': IDLE_STATEMENT, 'provenance': idle['provenance'],
            'rolls': rolls, 'ramps': ramps, 'steady': steady, 'basis': list(IDLE_BASIS),
            'not_in_the_thickness_budget': True, 'sentences': sentences}


def _phi(tl, side):
    """phi of the coil on the reel of ``side`` (SPEC30 package 3), None for a solid coil."""
    pk = (tl.get('coil') or {}).get('packing')
    return None if pk is None else pk[side]


def without_drive(side, tl, F, b):
    """What a reel shows without its gear ratio or motor inertia: per phase and point, at the
    REEL shaft, the tension torque F R, the reel speed v / R, the coil's own inertia and the
    coil's own inertia torque J_coil a / R. Nothing at the motor shaft, no total torque, no
    tension error and no lowest tension held: each of those needs the motor's inertia seen at
    the reel shaft, N^2 J_motor."""
    H, h = tl['entry_thickness_m'], tl['exit_thickness_m']
    k = h / H if side == 'entry' else 1.0
    r = tl['coil'][f'{side}_core_radius_m']
    rate = {'ramp_up': tl['ramps']['up']['rate_m_s2'],
            'deceleration': -tl['ramps']['down']['rate_m_s2']}
    out = []
    for ph in tl['phases']:
        if ph['phase'] not in PHASES:
            continue
        a = rate.get(ph['phase'], 0.0) * k
        for at in POINTS:
            R = ph[f'{at}_{side}_coil_radius_m']
            v = ph[f'{at}_exit_speed_m_s'] * k
            jc = coil_inertia_reel_shaft_kg_m2(b, R, r, packing_factor=_phi(tl, side))
            out.append({'phase': ph['phase'], 'point': at, 'coil_radius_m': R,
                        f'{STRIP[side].replace(" ", "_")}_speed_m_s': v,
                        f'{STRIP[side].replace(" ", "_")}_acceleration_m_s2': a,
                        'speed_reel_shaft_rad_s': v / R,
                        'tension_torque_reel_shaft_n_m': F * R,
                        'coil_inertia_reel_shaft_kg_m2': jc,
                        'coil_inertia_torque_reel_shaft_n_m': jc * a / R})
    return out


def _without_drive_sentence(side, part):
    rw = REEL[side]
    ramp = [p for p in part if p['phase'] in RAMPS]
    big = max(ramp, key=lambda p: abs(p['coil_inertia_torque_reel_shaft_n_m'])) if ramp else None
    t = (f'Shown for the {rw} reel without them, at the reel shaft only: the tension torque '
         f'({sc.q(min(p["tension_torque_reel_shaft_n_m"] for p in part), "N m")} to '
         f'{sc.q(max(p["tension_torque_reel_shaft_n_m"] for p in part), "N m")})')
    if big is not None:
        t += (f' and the coil\'s own inertia torque (up to '
              f'{sc.q(abs(big["coil_inertia_torque_reel_shaft_n_m"]), "N m")} '
              f'{PHASE_WORDS[big["phase"]]}, at a coil radius of '
              f'{sc.q(big["coil_radius_m"], "m")})')
    return (t + '. The motor\'s inertia seen at the reel shaft, the motor torque, power and '
            'speed, the tension error and the lowest tension held need the gear ratio and the '
            'motor inertia, so they are not shown.')


def _holds(side, ph, pts, F, e_entered, comp, minimum):
    worst = max(pts, key=lambda p: p['lowest_holdable_tension_n'])
    base = abs(worst['tension_error_without_compensation_n'])
    out = []
    for est in TENSION_ESTIMATES:
        row = {'phase': ph['phase'], 'estimate': est, 'limit_origin': 'computed',
               'at_coil_radius_m': worst['coil_radius_m'], 'set_tension_n': F,
               'entered_tension_minimum_n': minimum, 'tension_n': None}
        if est == 'with_compensation' and comp == 'off':
            row['status'] = 'NOT_SHOWN_COMPENSATION_OFF'
        elif est == 'with_compensation' and e_entered is None:
            row['status'] = 'NOT_FORMED_LISTING_BAND'
        else:
            e = 1.0 if est == 'without_compensation' else e_entered
            fh = e * base
            row.update(tension_n=fh, error_fraction=e,
                       status='SET_TENSION_BELOW' if F < fh else 'SET_TENSION_AT_OR_ABOVE',
                       error_lowers_tension=worst['tension_error_without_compensation_n'] < 0)
        row['sentence'] = _hold_sentence(side, row)
        out.append(row)
    return out


def _hold_sentence(side, row):
    rw, st, ph = REEL[side], row['status'], PHASE_WORDS[row['phase']]
    lead = f'Lowest {rw} tension ({STRIP[side]}) held {ph}, {ESTIMATE_WORDS[row["estimate"]]}'
    if st == 'NOT_SHOWN_COMPENSATION_OFF':
        return (f'{lead}: not shown, since you entered that the {rw} reel drive has no inertia '
                'compensation.')
    if st == 'NOT_FORMED_LISTING_BAND':
        return (f'{lead}: not formed: the listing\'s band, ±3 % of the set tension, is a share '
                'of the set tension, so it sets no lowest tension; enter your own error share '
                '(setup_check.along_coil.inertia_compensation_error_fraction) to form one.')
    mn = row['entered_tension_minimum_n']
    beside = (f' The entered minimum of the {rw} tension is {sc.q(mn, "N")} '
              f'(mill_limits.{side}_reel_tension_range_n).' if mn is not None else
              f' No minimum of the {rw} tension is entered (mill_limits.{side}_reel_tension_'
              'range_n).')
    t = (f'{lead}: {sc.q(row["tension_n"], "N")} at a coil radius of '
         f'{sc.q(row["at_coil_radius_m"], "m")}, computed by the tool from the coil\'s inertia '
         f'(not a limit you entered); the set tension is {sc.q(row["set_tension_n"], "N")}')
    if st == 'SET_TENSION_BELOW':
        what = (f'the strip would go slack on the {rw} reel {ph}' if row['error_lowers_tension']
                else f'the {rw} tension would more than double {ph}')
        t += (f', below it: the inertia error alone would be larger than the set tension: '
              f'{what}.')
    else:
        t += ', at or above it.'
    return t + beside


def _weakest(points):
    best = None
    for p in points:
        for c in p['checks']:
            if c['status'] in EVALUATED and c['margin_fraction'] is not None:
                key = c['margin_fraction']
                if best is None or key < best[0]:
                    best = (key, p, c)
    if best is None:
        return None
    _, p, c = best
    return {'phase': p['phase'], 'point': p['point'], 'coil_radius_m': p['coil_radius_m'],
            'check': c['check'], 'status': c['status'], 'margin_fraction': c['margin_fraction'],
            'sentence': c['sentence']}


def _signed(x, unit):
    return f'{"-" if x < 0 else "+"} {sc.q(abs(x), unit)}'


def parts(pt, side):
    """The parts of the torque at the reel shaft, each as it adds to the torque the reel
    motor gives (driving on the rewind, braking on the unwind): (tension, inertia, loss)."""
    s = SIGN[side]
    loss = pt['loss_torque_reel_shaft_n_m']
    return (pt['tension_torque_reel_shaft_n_m'], s * pt['inertia_torque_reel_shaft_n_m'],
            None if loss is None else s * loss)


def torque_words(pt, side):
    """The motor torque at the motor shaft with its parts at the reel shaft."""
    t, i, loss = parts(pt, side)
    p = (f'tension {sc.q(t, "N m")}, inertia {_signed(i, "N m")}'
         + (f', loss {_signed(loss, "N m")}' if loss is not None else ', loss not included'))
    return (f'{sc.q(pt["torque_motor_shaft_n_m"], "N m")} at the motor shaft ({p}, at the '
            'reel shaft)')


def _reel_sentences(o, tl):
    side, rw = o['side'], o['reel']
    src = o['sources']
    out = [f'The {rw} reel ({o["strip"]}, set tension {sc.q(o["set_tension_n"], "N")}): gear '
           f'ratio {sc._g(o["gear_ratio"])} (motor speed over reel speed, from '
           f'{src["gear_ratio"]}), motor inertia '
           f'{sc._g(o["motor_inertia_motor_shaft_kg_m2"])} kg m² at the motor shaft (from '
           f'{src["motor_inertia_kg_m2"]}); the coil radii are the timeline\'s.']
    if o['loss_torque'] != 'INCLUDED':
        out.append(f'The {rw} reel drive\'s loss torque is not included: it needs '
                   f'{cc.missing_words(o["loss_missing"])}.')
    for ph in RAMPS:
        pts = [p for p in o['points'] if p['phase'] == ph]
        if not pts:
            continue
        big = max(pts, key=lambda p: abs(p['torque_motor_shaft_n_m']))
        err = max(pts, key=lambda p: abs(p['tension_error_without_compensation_n']))
        e1 = err['tension_error']['without_compensation']
        e2 = err['tension_error']['with_compensation']
        move = 'drop' if e1['tension_error_n'] < 0 else 'rise'
        verb = 'drives with' if side == 'exit' else 'brakes with'
        t = (f'{PHASE_WORDS[ph][:1].upper()}{PHASE_WORDS[ph][1:]}, the {rw} reel motor {verb} '
             f'up to {torque_words(big, side)} at a coil radius of '
             f'{sc.q(big["coil_radius_m"], "m")}. Without inertia compensation the {rw} '
             f'tension ({o["strip"]}) would {move} by up to '
             f'{sc.q(abs(e1["tension_error_n"]), "N")} '
             f'({sc.q(abs(e1["share_of_set_tension"]), "fraction")} of the set tension) at a '
             f'coil radius of {sc.q(err["coil_radius_m"], "m")}')
        if e2['status'] == 'FROM_YOUR_ERROR_FRACTION':
            t += (f'; with the compensation error share you entered '
                  f'({sc.q(e2["error_fraction"], "fraction")}), by '
                  f'{sc.q(abs(e2["tension_error_n"]), "N")}.')
        elif e2['status'] == 'ONE_LISTING_STATED_BAND':
            t += (f'; with compensation, ±{sc.q(e2["tension_error_magnitude_n"], "N")} '
                  f'(±3 % of the set tension), {LISTING_WORDS}.')
        else:
            t += (f'; with compensation: not shown, since you entered that the {rw} reel drive '
                  'has no inertia compensation.')
        out.append(t)
    out += [h['sentence'] for h in o['lowest_holdable_tension']]
    d = o['drive_entered']
    if not d:
        out.append(f'The {rw} reel drive\'s limits are not checked: no drive is entered; they '
                   f'need the {rw} reel motor\'s maximum torque, lowest steady torque, maximum '
                   f'power and maximum speed (mill_limits.{side}_reel_drive).')
    else:
        missing = sorted({c['check'] for p in o['points'] for c in p['checks']
                          if c['status'] == ml.NOT_ENTERED})
        if missing:
            out.append(f'Not checked on the {rw} reel: needs ' + cc._join(
                f'the {rw} reel motor\'s {LIMIT_WORDS[k]} (mill_limits.{side}_reel_drive.{k})'
                for k in missing) + '.')
        if o['weakest'] is not None:
            w = o['weakest']
            out.append(f'Closest to a limit you entered on the {rw} reel: '
                       f'{PHASE_WORDS[w["phase"]]}, at a coil radius of '
                       f'{sc.q(w["coil_radius_m"], "m")}, {w["sentence"][:1].lower()}'
                       f'{w["sentence"][1:]}')
        regen = [p for p in o['points'] if any(c['status'] == ml.REGENERATIVE
                                               for c in p['checks'])]
        if regen:
            out.append(regen[0]['checks'][0]['sentence'] + ' (' + cc._join(sorted(
                {PHASE_WORDS[p['phase']] for p in regen})) + ')')
    return out


# ============================================================================== gauge error
def _tolerance(ctx, h):
    """The thickness tolerance compared on the final checked pass (the class the standard
    supplies where it names one and the order names none, else the tightest that applies)
    (``setup_check.targets_used``), as a share of the gauge; None without one."""
    width = ctx.case['pass']['width_m']
    used = [t for t in sc.targets_used(ctx) if t['class'] == 'thickness']
    best = None
    # the classes in the order of targets_used; each judged by the table's own rule of where a
    # class applies (``_class_status``), also when the thickness row itself was not assessable
    for c, t in zip(sc._thickness_classes(ctx), used):
        if (t['name'] != c['name'] or t['value'] is None
                or sc._class_status(c, h, width) != 'COMPARED'):
            continue
        f = sc._limit_fraction(c, h)
        if best is None or f < best[0]:
            best = (f, t)
    return None if best is None else dict(best[1], status='COMPARED', limit_fraction=best[0])


def _shares(r, pt, est):
    """(signed share or None, magnitude) of the set tension at one point of one reel."""
    te = pt['tension_error'][est]
    if te['status'] == 'NOT_SHOWN_COMPENSATION_OFF':
        te = pt['tension_error']['without_compensation']     # this reel has no compensation
    if te['status'] == 'ONE_LISTING_STATED_BAND':
        return None, te['share_magnitude_of_set_tension']
    return te['share_of_set_tension'], abs(te['share_of_set_tension'])


def gauge_error(ctx, p, tl, reels, is_final):
    """The gauge error the tension errors of both reels leave, per ramp, tension estimate and
    gauge response; compared with the product's thickness tolerance on the final checked pass
    during the ramp only."""
    g = (getattr(ctx, 'gauge_by_label', None) or {}).get(p['label']) if ctx else None
    if not g or g.get('status') != 'COMPUTED' or not all(
            reels[s]['status'] == 'COMPUTED' for s in SIDES):
        why = ('the reels are not computed' if g and g.get('status') == 'COMPUTED'
               else 'the gauge elasticities of this pass are not computed')
        s = f'The gauge error the reel tension errors leave is not computed: {why}.'
        return {'status': 'NOT_COMPUTED_NO_ELASTICITIES', 'sentence': s, 'sentences': [s]}
    el = g['elasticities']
    names = sc._estimate_names(ctx)
    held = ctx.gauge.get('held') or sc.GAP_MODE_WORDS['position']
    tol = _tolerance(ctx, tl['exit_thickness_m']) if is_final else None
    both_off = all(reels[s]['inertia_compensation'] == 'off' for s in SIDES)
    ests = ('without_compensation',) if both_off else TENSION_ESTIMATES
    phases = []
    for ph in RAMPS:
        L = next(x['exit_length_m'] for x in tl['phases'] if x['phase'] == ph)
        cond = (f'during the ramp only, over {cc.length_words(L)} of strip, at {held}, no gauge '
                'control credited')
        values = {}
        for est in ests:
            for resp in GAUGE_RESPONSES:
                e = el.get(resp)
                if e is None:
                    continue
                best = None
                for at in POINTS:
                    sh = {}
                    es, ex = e['entry_tension'], e['exit_tension']
                    for s, el_s in (('entry', es), ('exit', ex)):
                        pt = next(x for x in reels[s]['points']
                                  if x['phase'] == ph and x['point'] == at)
                        sh[s] = _shares(reels[s], pt, est)
                        # this reel's own part of the gauge error at this point (the table)
                        pt.setdefault('gauge_error_left', {}).setdefault(est, {})[resp] = {
                            'signed_fraction': None if sh[s][0] is None else el_s * sh[s][0],
                            'magnitude_fraction': abs(el_s) * sh[s][1]}
                    mag = abs(es) * sh['entry'][1] + abs(ex) * sh['exit'][1]
                    signed = (None if sh['entry'][0] is None or sh['exit'][0] is None
                              else es * sh['entry'][0] + ex * sh['exit'][0])
                    if best is None or mag > best['magnitude_sum_fraction']:
                        best = {'point': at, 'magnitude_sum_fraction': mag,
                                'signed_fraction': signed,
                                'entry_tension_elasticity': es,
                                'exit_tension_elasticity': ex}
                values.setdefault(est, {})[resp] = best
        row = {'phase': ph, 'exit_length_m': L, 'condition': cond, 'values': values}
        _judge(row, tol, names, is_final)
        phases.append(row)
    out = {'status': 'COMPUTED', 'tolerance': tol, 'held': held, 'phases': phases,
           'not_in_the_thickness_budget': True,
           'estimates': list(ests)}
    out['sentences'] = [_gauge_sentence(row, tol, names, p, ests) for row in phases]
    if both_off:
        out['sentences'].append('The gauge error with inertia compensation is not shown: you '
                                'entered that neither reel drive has it.')
    out['sentence'] = out['sentences'][0]
    return out


def _judge(row, tol, names, is_final):
    if not is_final:
        row.update(status='NOT_COMPARED_NOT_THE_FINAL_PASS',
                   status_words=f'{row["condition"]}: not compared (not the final pass)')
        return
    if tol is None:
        row.update(status='NOT_COMPARED_NO_TOLERANCE',
                   status_words=f'{row["condition"]}: not compared (no thickness tolerance '
                                'is compared on this pass)')
        return
    est = [{'name': f'{ESTIMATE_WORDS[t]}, {names[r]}', 'estimate': f'{t}.{r}',
            'value': v[r]['magnitude_sum_fraction'], 'limit': tol['limit_fraction']}
           for t, v in row['values'].items() for r in STATUS_RESPONSES if r in v]
    j = sc.judge(est, 'maximum')
    words = {'WITHIN_LIMIT': 'within the tolerance', 'OUTSIDE_LIMIT': 'outside the tolerance',
             'WITHIN_FOR_EVERY_ESTIMATE': 'within the tolerance for every estimate',
             'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside the tolerance for every estimate',
             'DEPENDS_ON_THE_ESTIMATE': ('within the tolerance for some estimates and outside '
                                         'for others')}
    row.update(status=j['status'], margin_fraction=j['margin_fraction'],
               judged=[{k: e[k] for k in ('estimate', 'value', 'within')}
                       for e in (j['estimates'] or est)] if j['estimates'] else
               [{'estimate': est[0]['estimate'], 'value': est[0]['value'],
                 'within': j['status'] == 'WITHIN_LIMIT'}],
               status_words=f'{row["condition"]}: {words[j["status"]]}')


def _gauge_sentence(row, tol, names, p, ests):
    v = row['values']
    parts = []
    for t in ests:
        vals = [f'{sc.q(v[t][r]["magnitude_sum_fraction"], "fraction")} {names[r]}'
                for r in STATUS_RESPONSES if r in v.get(t, {})]
        parts.append(f'up to {cc._join(vals)} {ESTIMATE_WORDS[t]}')
    t = (f'{row["condition"][:1].upper()}{row["condition"][1:]}, {PHASE_WORDS[row["phase"]]}: '
         f'the tension errors of both reels would leave the exit gauge of '
         f'{sc.route_pass_name(p)} off by ' + ', and '.join(parts)
         + ' (the two reels\' parts added at their worst)')
    if 'with_compensation' in ests:
        t += ('; with compensation each reel takes the error share you entered, or where you '
              f'entered no share {LISTING_WORDS}')
    if row['status'] == 'NOT_COMPARED_NOT_THE_FINAL_PASS':
        return t + '. It is not compared with the product\'s tolerance: this is not the final pass.'
    if row['status'] == 'NOT_COMPARED_NO_TOLERANCE':
        return t + ('. It is not compared: no thickness tolerance of the product is compared on '
                    'this pass.')
    return (t + f'. Against the product\'s thickness tolerance of ±'
            f'{sc.q(tol["limit_fraction"], "fraction")} ({sc._plain_std(tol["name"])}): '
            f'{row["status_words"]}. This is not added to the thickness budget of the table.')


# ============================================================================== main drive
def _main_row(check, value, unit, limit, key, what, state, regen=False, curve=None, speed=None):
    """One main-drive value at one speed state against the entered maximum ``limit``, or, for
    the power, against the entered ``curve`` at the state's roll surface speed."""
    row = {'check': check, 'value': value, 'unit': unit, 'limit': limit, 'limit_key': key,
           'limit_origin': 'entered', 'margin': None, 'margin_fraction': None}
    if state['status'] != 'COMPUTED':
        why = ('the roll-gap model refuses the pass' if state['status'] == 'BITE_REFUSED'
               else 'the friction law has no value here')
        return dict(row, status=ml.NO_BITE, sentence=f'Not checked at this speed: {why}.')
    if check == 'main_drive_power_curve':
        if curve is None:
            return dict(row, status=ml.NOT_ENTERED,
                        sentence=f'Not checked: needs {what} ({key}).')
        limit, rng = ml.curve_power(curve, speed)
        row['limit'] = limit
        if limit is None:
            return dict(row, status=ml.OUTSIDE_CURVE,
                        sentence=(f'Not checked: the roll surface speed of {sc.q(speed, "m/s")} '
                                  f'is outside the power curve you entered ({sc.q(rng[0], "m/s")}'
                                  f' to {sc.q(rng[1], "m/s")}); the curve is not extrapolated.'))
    elif limit is None:
        return dict(row, status=ml.NOT_ENTERED, sentence=f'Not checked: needs {what} ({key}).')
    if regen:
        return dict(row, status=ml.REGENERATIVE,
                    sentence=('Not checked: the torque is negative (the rolls take power from '
                              'the strip); a limit for braking is not known.'))
    m, f, _, ref = sc.margin_of(value, limit, 'maximum')
    within = sc.is_within(m, ref)
    return dict(row, margin=m, margin_fraction=f, status=ml.WITHIN if within else ml.OUTSIDE,
                sentence=(f'{sc.q(value, unit)} against {what} of {sc.q(limit, unit)} '
                          f'({key}): ' + (f'within the limit, {sc.q(m, unit)}'
                                          + ('' if f is None else f' ({sc.q(f, "fraction")})')
                                          + ' below it.' if within else
                                          f'outside the limit, above it by '
                                          f'{sc.q(-m, unit)}.')))


def main_drive(case, st):
    """The main drive at the speeds of the speed states ``st`` (per friction end)."""
    if not isinstance(st, dict) or st.get('status') != 'COMPUTED':
        s = 'The main drive through the ramps is not checked: the speed states are not computed.'
        return {'status': 'NOT_COMPUTED_NO_SPEED_STATES', 'sentence': s, 'sentences': [s]}
    lim = case.get('mill_limits') or {}
    tmax, curve = lim.get('max_torque_per_work_roll_nm'), lim.get('main_drive_power_curve')
    ends = {}
    for end in st['ends']:
        rows = []
        for x in st['states'][end]:
            regen = x.get('torque_per_work_roll_nm') is not None and \
                x['torque_per_work_roll_nm'] < 0
            rows.append({
                'exit_speed_m_s': x['exit_speed_m_s'], 'state_status': x['status'],
                'torque_per_work_roll_nm': x.get('torque_per_work_roll_nm'),
                'motor_power_w': x.get('motor_power_w'),
                'roll_surface_speed_m_s': x.get('roll_surface_speed_m_s'),
                'checks': [
                    _main_row('max_torque_per_work_roll_nm', x.get('torque_per_work_roll_nm'),
                              'N m', tmax, 'mill_limits.max_torque_per_work_roll_nm',
                              'the main drive\'s maximum torque per work roll', x, regen),
                    _main_row('main_drive_power_curve', x.get('motor_power_w'), 'W', None,
                              'mill_limits.main_drive_power_curve',
                              'the main-drive power curve', x, regen, curve=curve,
                              speed=x.get('roll_surface_speed_m_s'))]})
        ends[end] = rows
    out = {'status': 'COMPUTED', 'reading': st.get('held_gauge_words'), 'ends': ends,
           'end_words': dict(st.get('end_words') or {}), 'speeds_m_s': list(st['speeds_m_s'])}
    out['sentences'] = _main_sentences(out, tmax, curve)
    out['sentence'] = out['sentences'][0]
    return out


def _main_sentences(o, tmax, curve):
    out = [f'The main drive at each speed of the speed states, as if steady, '
           f'{o["reading"]}: the torque per work roll and the motor power against the limits '
           'you entered.']
    if tmax is None:
        out.append('The torque per work roll is not checked: needs the main drive\'s maximum '
                   'torque per work roll (mill_limits.max_torque_per_work_roll_nm).')
    if curve is None:
        out.append('The motor power is not checked: needs the main-drive power curve '
                   '(mill_limits.main_drive_power_curve).')
    for end, rows in o['ends'].items():
        words = o['end_words'].get(end, end)
        refused = [r for r in rows if r['state_status'] != 'COMPUTED']
        done = [r for r in rows if r['state_status'] == 'COMPUTED']
        t = f'With {words}:'
        if refused:
            t += (' not checked at ' + cc._join(cc.speed_words(r['exit_speed_m_s'])
                                                 for r in refused)
                  + ': the roll-gap model refuses the pass there' + (';' if done else '.'))
        if done:
            tq = [r['torque_per_work_roll_nm'] for r in done]
            pw = [r['motor_power_w'] for r in done]
            lo, hi = done[0], done[-1]
            t += (f' torque per work roll {sc.q(min(tq), "N m")} to {sc.q(max(tq), "N m")}'
                  if min(tq) != max(tq) else f' torque per work roll {sc.q(tq[0], "N m")}')
            t += (f', motor power {sc.q(pw[0], "W")} at {cc.speed_words(lo["exit_speed_m_s"])} '
                  f'to {sc.q(pw[-1], "W")} at {cc.speed_words(hi["exit_speed_m_s"])}')
            ev = [(c, r) for r in done for c in r['checks'] if c['status'] in EVALUATED]
            out_ = [(c, r) for c, r in ev if c['status'] == ml.OUTSIDE]
            other = [(c, r) for r in done for c in r['checks']
                     if c['status'] in (ml.OUTSIDE_CURVE, ml.REGENERATIVE)]
            if out_:
                t += ('; outside an entered limit at ' + cc._join(
                    cc.speed_words(r['exit_speed_m_s']) for _, r in out_) + ': '
                      + out_[0][0]['sentence'][:1].lower() + out_[0][0]['sentence'][1:-1])
            elif ev:
                c, r = min(ev, key=lambda cr: (cr[0]['margin_fraction'] if cr[0][
                    'margin_fraction'] is not None else math.inf))
                t += (f'; within the limits entered at every speed checked, closest at '
                      f'{cc.speed_words(r["exit_speed_m_s"])}: {c["sentence"][:1].lower()}'
                      f'{c["sentence"][1:-1]}')
            if other:
                t += '; ' + other[0][0]['sentence'][:1].lower() + other[0][0]['sentence'][1:-1]
            t += '.'
        out.append(t)
    out += [NO_INTERPOLATION, MAIN_INERTIA]
    return out


# ============================================================================== block
def _tensions(case, p):
    src = case['pass'] if p['is_case_pass'] else p['src']
    b = case['pass']['width_m']
    return (src['entry_tension_pa'] * b * src['entry_thickness_m'],
            src['exit_tension_pa'] * b * src['exit_thickness_m'], b)


def pass_reels(case, p, tl, st, ctx, is_final):
    """``reels`` of one pass: both reels over the timeline ``tl``, the gauge error they leave
    and the main drive at the speed states ``st``."""
    name = sc.pass_name(p['label'], p['src'], p.get('is_case_pass'))
    ac = case['setup_check']['along_coil']
    Fe, Fx, b = _tensions(case, p)
    e_entered = ac.get('inertia_compensation_error_fraction')
    reels = {REEL[s]: reel(case, s, tl, F, b, e_entered)
             for s, F in (('entry', Fe), ('exit', Fx))}
    by_side = {s: reels[REEL[s]] for s in SIDES}
    ge = gauge_error(ctx, p, tl, by_side, is_final)
    md = main_drive(case, st)
    out = {'status': 'COMPUTED', 'label': p['label'], 'pass_name': name,
           'phases': list(PHASES), 'reels': reels, 'gauge_error': ge, 'main_drive': md,
           'density_kg_m3': ALUMINIUM_DENSITY_KG_M3, 'flags': [ml.DENSITY_FLAG],
           'basis': list(BASIS), 'limitations': list(LIMITATIONS)}
    idle = _idle(case)
    if idle is not None:                                     # SPEC30 package 4 (added key)
        g = (getattr(ctx, 'gauge_by_label', None) or {}).get(p['label']) if ctx else None
        el = g.get('elasticities') if g and g.get('status') == 'COMPUTED' else None
        out['idle_rolls'] = idle_block(idle, tl, {'entry': Fe, 'exit': Fx}, el, by_side)
        out['limitations'][0] = out['limitations'][0] + ' ' + IDLE_LIMITATION
    if (tl.get('coil') or {}).get('packing') is not None:     # SPEC30 package 3 (output only)
        out['limitations'][0] = out['limitations'][0].replace(
            '(no packing factor)', '(times the packing factor you entered for each coil)')
    for s in SIDES:
        if by_side[s]['sources'].get('gear_ratio', '').startswith('foil_gauge_control'):
            out['basis'].append(f'The {REEL[s]} reel\'s gear ratio and motor inertia are the '
                                f'values entered in foil_gauge_control.reels.{s} (the gauge '
                                f'loop\'s reel record), since mill_limits.{s}_reel_drive does '
                                'not enter them.')
        if by_side[s].get('gauge_loop_reads_direct_drive'):
            out['basis'].append(f'The {REEL[s]} reel\'s gear ratio is mill_limits.{s}_reel_'
                                f'drive.gear_ratio ({sc._g(by_side[s]["gear_ratio"])}); the gauge '
                                f'loop reads foil_gauge_control.reels.{s}, which enters no gear '
                                'ratio, as a direct drive (1).')
    out['sentences'] = ([f'Reels of {name}, through the phases of its coil timeline:']
                        + reels['unwind']['sentences'] + reels['rewind']['sentences']
                        + ge['sentences'] + md['sentences']
                        + ((out.get('idle_rolls') or {}).get('sentences') or []))
    return out


def add_to_block(block, case, checked, ctx):
    """Add ``reels`` beside ``timeline`` and ``speed_states`` to every pass of the along-coil
    block (in place)."""
    by_label = {p['label']: p for p in checked or []}
    last = checked[-1]['label'] if checked else None
    for lab, ent in (block.get('passes') or {}).items():
        p = by_label.get(lab)
        name = ent['pass_name']
        tl = ent.get('timeline') or {}
        try:
            if p is None:
                r = _not('NOT_A_CHECKED_PASS', f'{name} is not a checked pass, so it has no '
                         'reel budget.')
            elif tl.get('status') not in cc.TIMELINE_STATUSES:
                r = _not('NOT_COMPUTED_NO_TIMELINE', f'The reel budget of {name} is not '
                         'computed: it needs the coil timeline of the pass.')
            else:
                r = pass_reels(case, p, tl, ent.get('speed_states'), ctx, lab == last)
        except bproc.SECTION_ERRORS as exc:
            r = dict(bproc.failed(f'{cc.WHERE} reels of {name}', exc), sentences=[],
                     sentence='')
        ent['reels'] = r
        block['sentences'] = list(block.get('sentences') or []) + list(r.get('sentences') or [])
    json.dumps(block, allow_nan=False)
    return block


def _not(status, sentence):
    return {'status': status, 'sentence': sentence, 'sentences': [sentence]}


def all_sentences(block):
    """Every plain sentence of the reels of a block (for the wording tests)."""
    out = []
    for p in (block or {}).get('passes', {}).values():
        r = p.get('reels') or {}
        out += r.get('sentences') or []
        for x in (r.get('reels') or {}).values():
            out += x.get('sentences') or []
            for pt in x.get('points') or []:
                out += [c['sentence'] for c in pt['checks']]
            out += [h['sentence'] for h in x.get('lowest_holdable_tension') or []]
        for rows in ((r.get('main_drive') or {}).get('ends') or {}).values():
            for row in rows:
                out += [c['sentence'] for c in row['checks']]
        for ph in (r.get('gauge_error') or {}).get('phases') or []:
            out.append(ph['status_words'])
    return out
