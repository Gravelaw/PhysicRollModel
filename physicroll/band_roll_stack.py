"""The roll stack in the engine: ``width.roll_stack`` at both feedback levels (SPEC23 package 3).

Opt-in (``width_model.roll_stack``), evidence-neutral: nothing here feeds a band state, an
onset, a screen, the bite, the thermal model or an evidence item; the stack is reported BESIDE
the shape chain. ``band_width.roll_stack_section`` calls ``section`` after the width-coupling
block; an error inside it is this section's own ``FAILED`` status (L6) and never aborts
``diagnose``. Solver: ``physicroll.roll_stack`` (status ``UNVALIDATED_ROLL_STACK_SCREENING``).
Sources: the Phase 3 research report
``docs/research/band-screening-2026-11/phase3-roll-stack-and-closed-gap.md`` sections 1.1, 1.2
(ids ``P3-...``, tags as printed there) and SPEC23 package 3.

Frames (L7). ``x`` along the barrel from the MILL centre (m); the thermal model's ``z`` runs from
the barrel end, ``x = z - L/2`` with ``L = width_model.roll.barrel_length_m``. Cambers are radius
deviations of ONE roll (positive = larger roll). Gauges, crown and edge drop are on the gauge
(both rolls). Forces are whole-mill (both sides of the half model): screw load ``P``, strip
force, kiss force. Bending ``J`` is PER CHOCK, positive opens the gap at the barrel ends. Line
loads are N/m per unit length of one roll. Stiffnesses per width are Pa (force per width per
gauge); the kiss stiffness is N/m (whole kiss force per metre of gauge).

Both feedback levels are always computed and shown; neither is chosen [SPEC23 owner's
decision]: ``pointwise`` ``K = N_x'*E_strip*xi/h`` (the shape chain's
``tension_feedback_stiffness_per_width_pa``) [form: P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19;
P3-MAS83 FT flow chart] and ``kernel`` (the ``no_lateral_velocity`` closure of
``width.shape.width_coupling``) [D, re-derived in SPEC19]. A level whose ``K`` is not defined is
``NOT_DEFINED`` with its reason; the other level still runs.

Per level: (1) the base state at the case exit gauge (held: centre gauge); (2) the kiss
stiffness from a re-solved state at +1 % screw load (A4: never one linear step); (3) the bending
influence from a re-solved state at +10 kN per chock under the held quantity; (4) the bending at
which the order-2 coefficient of the zone readings is zero (Illinois on full warm-started solves,
bracket verified first, refined value decides, L3); (5) the kiss onset as an added work-roll
camber, a bending and a strip width on the open-gap model (``kiss=False``), each its own
search. Every search has its own status; "not found in range" is never a physical verdict.

SPEC23 package 6 (options; default off, the result of package 3 unchanged): (6) the entry
profile and entry flatness of the incoming strip (``entry_profile``, ``entry_flatness_i_units``):
per level the state with them (``with_entry_profile``), the exit crown change against the
flat-entry base state (one helper, L8), the proportional crown ``(h/H)*C_H`` and the effective
heredity coefficient; (7) the entry-tension term of the pointwise feedback
(``include_entry_tension_feedback``): a third level ``pointwise_with_entry_tension``, ``K =
(N_x' + N_e')*E*xi/h`` [derived from P3-OGA91 FT eq. 19], BESIDE the two (they are not
replaced). Frames: the entry deviation is a THICKNESS deviation of the incoming strip (both
sides, like the gauge) from the strip centre, taken relative to its width-weighted mean over the
strip slices; the entry crown is centre minus 25 mm from the edge on the same slice operator as
the exit crown; the entry flatness is in I-units, longer fibre positive, mean removed by width.
"""
from dataclasses import replace
import math

from . import roll_stack as rs
from . import strip_shape as ss
from .band_process import (SECTION_ERRORS, failed, keys, not_computed_setup, not_supplied,
                           num)
from .flatness_control import low_order_basis, remove_low_order

WHERE = 'width_model.roll_stack'
REQUIRED = ('bearing_centre_distance_m', 'bending_centre_distance_m', 'provenance')
OPTIONAL = ('work_barrel_length_m', 'backup_barrel_length_m', 'backup_roll_diameter_m',
            'bending_reaction', 'bending_n_per_chock', 'work_roll_ground_camber',
            'backup_roll_ground_camber', 'include_thermal_camber', 'held_when_actuator_moves',
            'numerics',
            # SPEC23 package 6
            'entry_profile', 'entry_flatness_i_units', 'include_entry_tension_feedback',
            # SPEC23 package 7
            'screw_position_difference_m', 'entry_wedge_m')
ENTRY_FORMS = ('parabolic', 'from_entry_crown', 'profile')
ENTRY_CROWN_FRACTION = 0.2               # SPEC23 package 6: |C_H| <= 0.2*H (input range)
LEVEL_ENTRY_TENSION = 'pointwise_with_entry_tension'
NUMERICS_KEYS = ('body_slice_m', 'edge_zone_m', 'edge_slice_m', 'overhang_slice_m')
CAMBER_FORMS = ('parabolic', 'profile', 'roll_ground_profile')
# SPEC30 package 2: a result made with flat rolls says so (information: no number, status or
# score reads it). The size "20 µm on the radius: bending −37 %" is the idealisations audit's
# run R4 (IA item 2); the published crowns are a reference, never a fill-in (SPEC30 O2):
# roll-grinding.md, RG1 FT, RG2 VP, RG3 VP.
CAMBER_KEYS = ('work_roll_ground_camber', 'backup_roll_ground_camber')
FLAT_ROLLS_SENTENCE = (
    'Made with flat rolls: no ground camber is entered for the work rolls or the backup rolls, '
    'so the rolls are taken as ground flat. A ground camber moves the bending for a flat strip, '
    'the roll kiss and the flatness much more than most other inputs (20 µm on the radius: '
    'bending −37 % in one worked example); enter the camber from the grinding card.')
FLAT_ROLL_SENTENCES = {
    'work_roll_ground_camber': 'The backup rolls are taken as ground flat: no ground camber is '
                               'entered for them.',
    'backup_roll_ground_camber': 'The work rolls are taken as ground flat: no ground camber is '
                                 'entered for them.'}
FLAT_ROLLS_SHORT = 'made with flat rolls (no ground camber entered)'
PUBLISHED_CROWNS = {
    'text': ('Published work-roll crowns (basis, diameter or radius, not stated): 40 to 90 µm by '
             'pass, 80 to 90 µm on finishing passes [RG1 FT]; 40 then 60 for a battery-foil '
             'route [RG2 VP, unit printed as per mille]; 90 and 120 µm on the diameter on a '
             '1600 mm face [RG3 VP]. Read on the diameter, 20 to 45 µm on the radius. A '
             'reference, not your rolls.'),
    'sources': [{'id': 'RG1', 'read': 'FT'}, {'id': 'RG2', 'read': 'VP'},
                {'id': 'RG3', 'read': 'VP'}],
    'note': 'docs/research/band-screening-2026-11/roll-grinding.md',
    'use': 'reference only: shown beside the result, never used and never filled in'}


def ground_camber(rsi):
    """``cambers.ground_camber`` (SPEC30 package 2): which ground cambers ``rsi`` (the roll-stack
    inputs) enters, the flat-rolls sentence when none or one is entered, and the published
    crowns as a reference."""
    which = [k for k in CAMBER_KEYS if (rsi or {}).get(k) is not None]
    if not which:
        sentence = FLAT_ROLLS_SENTENCE
    elif len(which) == 1:
        sentence = FLAT_ROLL_SENTENCES[which[0]]
    else:
        sentence = None
    return {'entered': bool(which), 'which': which, 'sentence': sentence,
            'published_crowns': dict(PUBLISHED_CROWNS,
                                     sources=[dict(s) for s in PUBLISHED_CROWNS['sources']])}


def camber_basis(rsi):
    """``camber_basis`` of a set-up row that read the roll stack (SPEC30 package 2), or None
    when a ground camber is entered."""
    if any((rsi or {}).get(k) is not None for k in CAMBER_KEYS):
        return None
    return {'entered': False, 'sentence': FLAT_ROLLS_SHORT}
LEVELS = ('pointwise', 'kernel')
CENTRED_TOLERANCE_M = 1e-9               # as SPEC23 R.4: strip centre equals L/2 within 1e-9 m
PROFILE_MAX_POINTS = 300                 # as band_width.HISTORY_MAX_POINTS

KISS_STIFFNESS_STEP_FRACTION = 0.01      # [D, SPEC23: analyst choice, step size] of the screw load
BENDING_INFLUENCE_STEP_N_PER_CHOCK = 10e3   # [D, SPEC23: analyst choice, step size]
# [D, SPEC23: analyst choice; covers the listed -250 / +400 kN per side [P3-M1 VP] and the in-use
# +608 / -157 kN per chock of P3-IHI09 Table 2 (garbled in the extraction, assignment to a mill
# uncertain), P3 1.6]
BENDING_SEARCH_RANGE_N_PER_CHOCK = (-500e3, 500e3)  # [D, SPEC23: analyst choice] default range
BENDING_SEARCH_TOLERANCE_N = 10.0        # [D, SPEC23: analyst choice] bracket width per chock
LOW_ORDER_TOLERANCE_I_UNITS = 0.01       # [D, SPEC23: analyst choice] |c2| that counts as zero
SEARCH_MAX_EVALUATIONS = 40              # [D, SPEC23: analyst choice] full solves per search
ONSET_GAP_TOLERANCE_M = 1e-10            # [D, SPEC23: analyst choice] |g| that counts as zero
ONSET_CAMBER_RANGE_M = (-200e-6, 200e-6)  # [D, SPEC23: analyst choice] added radius camber
ONSET_CAMBER_TOLERANCE_M = 1e-9          # [D, SPEC23: analyst choice]
ONSET_BENDING_TOLERANCE_N = 1.0          # [D, SPEC23: analyst choice] per chock
ONSET_WIDTH_TOLERANCE_M = 1e-4           # [D, SPEC23: analyst choice]
ONSET_WIDTH_LOWER_FRACTION = 0.5         # [D, SPEC23: analyst choice] of the strip width
ONSET_WIDTH_OVERHANG_SLICES = 4          # [D, SPEC23: analyst choice] two slices per side kept
NO_GAUGE_CHANGE_M = 1e-15                # L1: a mean-gauge change below this forms no stiffness
LOW_ORDER = 2

STATUS = rs.STATUS
FLAG_COMPUTED = 'ROLL_STACK_COMPUTED'
FLAG_KISS = 'ROLL_KISS_IN_STACK_MODEL'
FLAG_BENDING_OUTSIDE = 'BENDING_FOR_FLAT_STRIP_OUTSIDE_BENDING_RANGE'
FLAG_RANGE_DEFAULT = 'BENDING_SEARCH_RANGE_NOT_ENTERED'
FLAG_NOT_CONVERGED = 'ROLL_STACK_NOT_CONVERGED'
FLAG_OUTSIDE_LAW = 'ROLL_STACK_OUTSIDE_LINEAR_STRIP_LAW'
FLAG_SET_CHANGED = 'KISS_SET_CHANGED_WITHIN_STEP'
FLAG_ENTRY_KERNEL = 'ENTRY_FLATNESS_POINTWISE_AT_KERNEL_LEVEL'     # SPEC23 package 6
FLAG_ENTRY_TENSION = 'ENTRY_TENSION_FEEDBACK_LEVEL_REPORTED'      # SPEC23 package 6
TOP_FLAGS = (FLAG_COMPUTED, FLAG_KISS, FLAG_BENDING_OUTSIDE, FLAG_RANGE_DEFAULT,
             FLAG_NOT_CONVERGED, FLAG_OUTSIDE_LAW, FLAG_SET_CHANGED, FLAG_ENTRY_KERNEL,
             FLAG_ENTRY_TENSION)
ENTRY_FRAME = ('entry deviation: thickness of the incoming strip (both sides) from the strip '
               'centre, taken relative to its width-weighted mean over the strip slices; entry '
               'flatness: I-units of the incoming strip, longer fibre positive, mean removed by '
               'width; crowns: centre minus 25 mm from the edge, same slice operator at entry '
               'and exit')
ENTRY_LIMITATIONS = (
    'The entry profile and entry flatness pass through the linear strip law (the bite\'s '
    'tangent); the kernel level applies the entry flatness in its pointwise form (its entry '
    'span assumes a flat incoming strip).',
    'The entry-tension level is a third level beside the two; it does not replace the '
    'pointwise level.')
_BASE_STATE = '_base_state'
HEREDITY_STATUSES = ('COMPUTED', 'NO_ENTRY_CROWN', 'NOT_CONVERGED',
                     'NOT_EVALUATED_BASE_NOT_CONVERGED')

STEP_STATUSES = ('COMPUTED', 'OPEN_GAP', 'KISS_SET_CHANGED_WITHIN_STEP',
                 'NOT_DEFINED_NO_GAUGE_CHANGE', 'NOT_CONVERGED', 'ZERO_STEP',
                 'NOT_EVALUATED_BASE_NOT_CONVERGED')
BENDING_STATUSES = ('FOUND', 'BEYOND_MAXIMUM_BENDING', 'BEYOND_MINIMUM_BENDING',
                    'NOT_FOUND_IN_RANGE', 'NOT_CONVERGED', 'NOT_EVALUATED_BASE_NOT_CONVERGED')
ONSET_STATUSES = ('FOUND', 'ROLLS_TOUCH_THROUGHOUT_RANGE', 'GAP_OPEN_THROUGHOUT_RANGE',
                  'NOT_CONVERGED', 'NOT_EVALUATED_RANGE_EMPTY',
                  'NOT_EVALUATED_BASE_NOT_CONVERGED')
ONSET_KINDS = ('added_camber', 'bending', 'strip_width')

USED_BY_THE_EVIDENCE = ('nothing: every band state, onset, screen and evidence item uses the '
                        'shape chain; the stack is reported beside it')
TRANSFER_NOTE = ('the local transfer of a narrow roll stripe is the shape chain\'s; the stack '
                 'changes it by 2-3.5 % in the body of the strip and up to 5 % near the edge at '
                 'either level (P3 finding 1, re-checked), far less than the ten-fold spread '
                 'between the two feedback levels, which stays')
LEVEL_READING = ('the pointwise level is the published mill models\' form; the kernel level is '
                 'this tool\'s second estimate; the truth for low-order shape is not known')
BASIS = (
    'Solver: physicroll.roll_stack (symmetric four-high slit-beam stack with the roll kiss in '
    'one active-set solver) [P3 1.1, 1.2; SPEC23 package 2].',
    'Strip law linear about the case bite: p_ref = F/B, Q = -dF/dh/B, Q_in = dF/dH/B of the '
    'case-pass bite (supplied shape inputs replace Q and the bite half-length).',
    'Feedback levels: pointwise K = N_x\'*E_strip*xi/h [form: P3-IHI09 FT eq. 17; P3-OGA91 FT '
    'eq. 19; P3-MAS83 FT flow chart]; kernel K of the no_lateral_velocity closure [D, '
    're-derived in SPEC19]. Both shown; neither chosen.',
    'Cambers: ground camber as entered plus, when included, the symmetric part about the strip '
    'centre of the healthy-header steady radius growth (never the striped one).',
    'Base state held at the case exit gauge (centre gauge, even quadratic through the first '
    'two slice centres [derived in SPEC23]).',
    'Kiss stiffness -dF_kiss/dh_mean (and against the centre gauge) from a re-solved state at '
    '+1 % screw load, bending unchanged [D, SPEC23: analyst choice, step size].',
    'Bending influence from a re-solved state at +10 kN per chock under the held quantity '
    '[D, SPEC23: analyst choice, step size].',
    'Bending for a flat low-order profile: Illinois method on full warm-started solves, '
    'bracket verified first, stop at a bracket below 10 N per chock or |c2| <= 0.01 I-units, '
    'at most 40 solves [D, SPEC23: analyst choices]; low-order coefficients from '
    'flatness_control.low_order_basis (weighted Gram-Schmidt).',
    'Kiss onset on the open-gap model: g = smallest gap outside the strip with the kiss '
    'switched off; Illinois on a verified bracket, |g| <= 1e-10 m or the bracket below its '
    'tolerance; added parabolic camber in [-200, 200] um on radius (1e-9 m), bending over the '
    'bending search range (1 N), strip width from half the strip to the shorter barrel less '
    'four overhang slices (1e-4 m) [D, SPEC23: analyst choices].',
    'Gauges at slice centres only, linear between them; crown = centre gauge minus the gauge '
    '25 mm from the edge [D, SPEC23: analyst choice; C25-type, from memory]; edge drop = gauge '
    'at 115 mm minus gauge at 15 mm from the edge [P3-WEI23 EX].')
ENTRY_BASIS = (
    'Entry profile and entry flatness in the strip rows [derived in SPEC23]: s_i = p_ref - '
    'Q*(h_i - h_ref) + Q_in*(H_i - H_bar) - K*[(h_i - h_bar) - (h_bar/H_bar)*(H_i - H_bar)] + '
    "K_e*e_in,i, K_e = N_x'*E_strip ((N_x' + N_e')*E_strip with the entry-tension term); lengths "
    'multiply, small strains add: eps_i = e_in,i + xi*((H_i - H_bar)/H_bar - (h_i - '
    'h_bar)/h_bar). At the kernel level the entry-flatness term is not derived (the kernel\'s '
    'entry span assumes a flat incoming strip, K5): it is applied in its pointwise form there.',
    'Effective heredity coefficient = exit crown change (state with the entry profile minus '
    'the flat-entry base state, held at the case exit gauge, one helper) / proportional crown '
    '(h/H)*C_H, C_H the entry crown 25 mm from the edge on the same slice operator; not formed '
    'without an entry crown (NO_ENTRY_CROWN).',
    "Entry-tension level: K = (N_x' + N_e')*E*xi/h, N_e' = -dF/dsigma_e/B of the case bite "
    '[derived from P3-OGA91 FT eq. 19, which takes the same strain on both sides]; reported '
    'beside the two levels, never in place of one.')
LIMITATIONS = tuple(rs.LIMITATIONS) + (
    'One pass: the case pass only; the cambers are as entered (flat when not entered).',
    'The thermal camber is that of a healthy header; the stripes stay with the shape chain.',
    'The held quantity is an input and changes every sensitivity (P3 open decision 4).',
    'Nothing feeds back into the bite, the thermal model or the shape chain.')

SOLVER_WORDS = {'ACTIVE_SET_CYCLING': 'the contact pattern kept switching',
                'NOT_CONVERGED_ITERATION_LIMIT': 'the iteration limit was reached',
                'SINGULAR_SYSTEM': 'the equations became singular'}
HELD_WORDS = {'screw_load': 'the screw load', 'screw_position': 'the screw position',
              'centre_gauge': 'the centre gauge'}


# ============================================================================= validation
def _camber(where, c, half_length_m, work, roll_ground_profile):
    if c is None:
        return None
    if not isinstance(c, dict) or c.get('form') not in CAMBER_FORMS:
        raise ValueError(f'{where} must be null or an object with form "parabolic", "profile" '
                         'or "roll_ground_profile"')
    form = c['form']
    if form == 'parabolic':
        keys(where, c, ('form', 'radius_amplitude_m'))
        return {'form': form, 'radius_amplitude_m': num(f'{where}.radius_amplitude_m',
                                                        c['radius_amplitude_m'], lo=-5e-4,
                                                        hi=5e-4)}
    if form == 'profile':
        keys(where, c, ('form', 'x_m', 'radius_deviation_m'))
        xs, ys = c['x_m'], c['radius_deviation_m']
        msg = (f'{where}.x_m must be 2 to 200 strictly increasing positions in [0, '
               f'{half_length_m:.6g}] m (from the mill centre to the barrel end)')
        if not isinstance(xs, list) or not 2 <= len(xs) <= 200:
            raise ValueError(msg)
        xs = [num(f'{where}.x_m[{i}]', v) for i, v in enumerate(xs)]
        if any(b <= a for a, b in zip(xs, xs[1:])) or xs[0] < 0 or \
                xs[-1] > half_length_m + 1e-12:
            raise ValueError(msg)
        if not isinstance(ys, list) or len(ys) != len(xs):
            raise ValueError(f'{where}.radius_deviation_m must give one value per position')
        ys = [num(f'{where}.radius_deviation_m[{i}]', v, lo=-5e-4, hi=5e-4)
              for i, v in enumerate(ys)]
        return {'form': form, 'x_m': xs, 'radius_deviation_m': ys}
    keys(where, c, ('form',))
    if not work:
        raise ValueError(f'{where}.form "roll_ground_profile" is for the work roll only')
    if roll_ground_profile is None:
        raise ValueError(f'{where}.form "roll_ground_profile" needs '
                         'width_model.roll_ground_profile')
    return {'form': form}


def _positions(where, xs, half_width_m):
    msg = (f'{where}.x_m must be 2 to 200 strictly increasing positions in [0, '
           f'{half_width_m:.6g}] m (from the strip centre to the strip edge)')
    if not isinstance(xs, list) or not 2 <= len(xs) <= 200:
        raise ValueError(msg)
    xs = [num(f'{where}.x_m[{i}]', v) for i, v in enumerate(xs)]
    if any(b <= a for a, b in zip(xs, xs[1:])) or xs[0] < 0 or xs[-1] > half_width_m + 1e-12:
        raise ValueError(msg)
    return xs


def _entry_profile(where, e, entry_thickness_m, half_width_m, entry_crown_m):
    """SPEC23 package 6: the entry thickness profile (from the strip centre)."""
    if e is None:
        return None
    if not isinstance(e, dict) or e.get('form') not in ENTRY_FORMS:
        raise ValueError(f'{where} must be null or an object with form "parabolic", '
                         '"from_entry_crown" or "profile"')
    big = ENTRY_CROWN_FRACTION * entry_thickness_m
    words = (f' (centre minus edge of the incoming strip, within +/- 0.2 x the entry gauge '
             f'{entry_thickness_m:.6g} m)')
    form = e['form']
    if form == 'parabolic':
        keys(where, e, ('form', 'crown_m'))
        return {'form': form, 'crown_m': num(f'{where}.crown_m', e['crown_m'], lo=-big, hi=big)}
    if form == 'from_entry_crown':
        keys(where, e, ('form',))
        if entry_crown_m is None:
            raise ValueError(f'{where}.form "from_entry_crown" needs width_model.entry_crown_m')
        if abs(entry_crown_m) > big:
            raise ValueError(f'{where}: width_model.entry_crown_m must be within +/- 0.2 x the '
                             f'entry gauge for the roll stack' + words)
        return {'form': form}
    keys(where, e, ('form', 'x_m', 'thickness_deviation_m'))
    xs = _positions(where, e['x_m'], half_width_m)
    ys = e['thickness_deviation_m']
    if not isinstance(ys, list) or len(ys) != len(xs):
        raise ValueError(f'{where}.thickness_deviation_m must give one value per position')
    ys = [num(f'{where}.thickness_deviation_m[{i}]', v, lo=-big, hi=big)
          for i, v in enumerate(ys)]
    return {'form': form, 'x_m': xs, 'thickness_deviation_m': ys}


def _entry_flatness(where, e, half_width_m):
    if e is None:
        return None
    keys(where, e, ('x_m', 'i_units'))
    xs = _positions(where, e['x_m'], half_width_m)
    ys = e['i_units']
    if not isinstance(ys, list) or len(ys) != len(xs):
        raise ValueError(f'{where}.i_units must give one value per position')
    return {'x_m': xs, 'i_units': [num(f'{where}.i_units[{i}]', v) for i, v in enumerate(ys)]}


def validate(section, roll_barrel_m, strip_width_m, roll_ground_profile=None,
             entry_thickness_m=None, entry_crown_m=None, strip_centre_m=None):
    """Strictly validate ``width_model.roll_stack``; returns a normalised copy with every key
    (absent = the stated default). Messages name the key: "width_model.roll_stack.<key> must
    be ...". ``entry_thickness_m`` (the case pass) and ``entry_crown_m`` (``width_model``) are
    needed by the entry profile only (SPEC23 package 6); ``strip_centre_m`` (``width_model``,
    barrel coordinate) by the off-centre check of package 7: a strip edge outside the shorter
    barrel is refused by name."""
    if section is None:
        return None
    keys(WHERE, section, REQUIRED, OPTIONAL)
    p = WHERE + '.'

    def opt_len(key, default):
        v = section.get(key)
        if v is None:
            return None, default
        v = num(p + key, v, positive=True, hi=10.0)
        return v, v

    wb, lw = opt_len('work_barrel_length_m', roll_barrel_m)
    bb, lb = opt_len('backup_barrel_length_m', lw)
    bd = section.get('backup_roll_diameter_m')
    if bd is not None:
        bd = num(p + 'backup_roll_diameter_m', bd, positive=True, hi=2.0)
    ls = num(p + 'bearing_centre_distance_m', section['bearing_centre_distance_m'],
             positive=True, hi=10.0)
    if ls <= lb:
        raise ValueError(f'{p}bearing_centre_distance_m must be > the backup barrel length '
                         f'({lb:.6g} m): the bearing centres lie outside the barrel')
    lj = num(p + 'bending_centre_distance_m', section['bending_centre_distance_m'],
             positive=True, hi=10.0)
    if lj < lw:
        raise ValueError(f'{p}bending_centre_distance_m must be >= the work barrel length '
                         f'({lw:.6g} m): the bending centres lie outside the barrel')
    if strip_width_m > min(lw, lb):
        raise ValueError(f'{p}work_barrel_length_m / backup_barrel_length_m: the strip '
                         f'({strip_width_m:.6g} m) is wider than a roll barrel')
    react = section.get('bending_reaction', 'housing')
    if react is None:
        react = 'housing'
    if react not in rs.BENDING_REACTIONS:
        raise ValueError(f'{p}bending_reaction must be "housing" or "backup_chock"')
    jb = section.get('bending_n_per_chock', 0.0)
    jb = 0.0 if jb is None else num(p + 'bending_n_per_chock', jb, lo=-5e6, hi=5e6)
    inc = section.get('include_thermal_camber', True)
    if inc is None:
        inc = True
    if not isinstance(inc, bool):
        raise ValueError(f'{p}include_thermal_camber must be true or false')
    held = section.get('held_when_actuator_moves')
    if held is not None and held not in rs.HELD:
        raise ValueError(f'{p}held_when_actuator_moves must be null or one of '
                         + ', '.join(rs.HELD))
    nm = section.get('numerics')
    if nm is not None:
        keys(p + 'numerics', nm, NUMERICS_KEYS)
        nm = {k: num(f'{p}numerics.{k}', nm[k], lo=0.002, hi=0.1) for k in NUMERICS_KEYS}
        if nm['edge_zone_m'] >= strip_width_m / 2:
            raise ValueError(f'{p}numerics.edge_zone_m must be below half the strip width')
    prov = section['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{p}provenance must be a nonempty text (where the roll data come '
                         'from)')
    ep = section.get('entry_profile')
    if ep is not None and entry_thickness_m is None:
        raise ValueError(f'{p}entry_profile needs the entry gauge of the case pass')
    ep = _entry_profile(p + 'entry_profile', ep, entry_thickness_m, strip_width_m / 2,
                        entry_crown_m)
    ef = _entry_flatness(p + 'entry_flatness_i_units', section.get('entry_flatness_i_units'),
                         strip_width_m / 2)
    iet = section.get('include_entry_tension_feedback', False)
    if iet is None:
        iet = False
    if not isinstance(iet, bool):
        raise ValueError(f'{p}include_entry_tension_feedback must be true or false')
    tilt = section.get('screw_position_difference_m')                 # SPEC23 package 7
    tilt = 0.0 if tilt is None else num(p + 'screw_position_difference_m', tilt,
                                        lo=-TILT_INPUT_LIMIT_M, hi=TILT_INPUT_LIMIT_M)
    wedge = section.get('entry_wedge_m')
    if wedge is not None and wedge != 0 and entry_thickness_m is None:
        raise ValueError(f'{p}entry_wedge_m needs the entry gauge of the case pass')
    big = ENTRY_WEDGE_FRACTION * (entry_thickness_m or 0.0)
    wedge = 0.0 if wedge is None else num(p + 'entry_wedge_m', wedge)
    if abs(wedge) > big:
        raise ValueError(f'{p}entry_wedge_m must be within +/- 0.2 x the entry gauge '
                         f'(+/- {big:.6g} m; entry thickness at the far strip edge minus the '
                         'near edge)')
    if strip_centre_m is not None:
        half_c = min(lw, lb) / 2.0
        off = strip_centre_m - roll_barrel_m / 2.0
        if abs(off) + strip_width_m / 2.0 > half_c + rs.BREAKPOINT_MERGE_M:
            raise ValueError(
                f'width_model.strip_centre_m: a strip edge leaves the roll barrel for the roll '
                f'stack (the strip runs from {off - strip_width_m / 2:.6g} to '
                f'{off + strip_width_m / 2:.6g} m from the mill centre; the shorter barrel '
                f'from {-half_c:.6g} to {half_c:.6g} m)')
    return {'bearing_centre_distance_m': ls, 'bending_centre_distance_m': lj,
            'work_barrel_length_m': wb, 'backup_barrel_length_m': bb,
            'backup_roll_diameter_m': bd, 'bending_reaction': react,
            'bending_n_per_chock': jb,
            'work_roll_ground_camber': _camber(p + 'work_roll_ground_camber',
                                               section.get('work_roll_ground_camber'),
                                               lw / 2, True, roll_ground_profile),
            'backup_roll_ground_camber': _camber(p + 'backup_roll_ground_camber',
                                                 section.get('backup_roll_ground_camber'),
                                                 lb / 2, False, roll_ground_profile),
            'include_thermal_camber': inc, 'held_when_actuator_moves': held,
            'numerics': nm, 'provenance': prov, 'entry_profile': ep,
            'entry_flatness_i_units': ef, 'include_entry_tension_feedback': iet,
            'screw_position_difference_m': tilt, 'entry_wedge_m': wedge}


# ============================================================================= helpers
def not_assessable(reason):
    return {'status': 'NOT_ASSESSABLE', 'not_supplied': False, 'reason': reason}


def _interp(xs, ys, x):
    """Linear interpolation, constant beyond the first and last point."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    return ys[lo] + (ys[hi] - ys[lo]) * (x - xs[lo]) / (xs[hi] - xs[lo])


def _camber_fn(spec, half_length_m, w):
    """``x -> radius deviation`` (m, one roll, from the mill centre) of an entered camber."""
    if spec is None:
        return None
    if spec['form'] == 'parabolic':
        a = spec['radius_amplitude_m']
        return lambda x: a * (1.0 - (x / half_length_m) ** 2)
    if spec['form'] == 'profile':
        xs, ys = spec['x_m'], spec['radius_deviation_m']
        return lambda x: _interp(xs, ys, abs(x))
    rp = w['roll_ground_profile']
    zs, ds = rp['positions_m'], rp['radius_deviation_m']
    c = w['roll']['barrel_length_m'] / 2
    return lambda x: 0.5 * (_interp(zs, ds, c + x) + _interp(zs, ds, c - x))


def _sum_fns(fns):
    fns = [f for f in fns if f is not None]
    if not fns:
        return None
    if len(fns) == 1:
        return fns[0]
    return lambda x: math.fsum(f(x) for f in fns)


def _thin(values):
    n = len(values)
    if n <= PROFILE_MAX_POINTS:
        return list(values)
    step = math.ceil(n / PROFILE_MAX_POINTS)
    out = list(values[::step])
    if (n - 1) % step:
        out.append(values[-1])
    return out


def _converged(state):
    return state['status'] in rs.CONVERGED_STATUSES


def _solver_words(state):
    return SOLVER_WORDS.get(state['status'], state['status'].lower().replace('_', ' '))


def _kiss_on(state):
    return any(state['contact']['kiss']) and state['kiss_force_n'] > 0.0


def _kN(v):
    return f'{v / 1e3:.4g} kN'


def _um(v):
    return f'{v * 1e6:.4g} um'


# display steps of the full-length sentences (lesson 11): a tilt below 0.01 um and a wedge on
# the gauge below 0.001 um are zero in words; nothing is printed finer (display rules only)
TILT_WORD_STEP_M = 0.01e-6
# SPEC30 package 7: a header whose healthy growth differs from its mirror about the strip centre
# by more than this anywhere on the strip switches the full-length model on (the tilt-word step)
ONE_SIDED_GROWTH_M = 1e-8     # [D, SPEC30: analyst choice] TILT_WORD_STEP_M, 0.01 µm
# a thousandth of the display step; below it the difference is rounding (a symmetric entered
# header stores 0.0 with no place, not the rounding of its positions)
MIRROR_ROUNDING_M = 1e-11     # [D, SPEC30: analyst choice] ONE_SIDED_GROWTH_M / 1000
WEDGE_WORD_STEP_M = 0.001e-6


def _um_step(v, step_m):
    """``v`` in um at 4 significant figures, never finer than ``step_m`` (a power of ten), and
    '0 um' (no signed zero) below it."""
    if abs(v) < step_m:
        return '0 um'
    dec = max(0, round(-math.log10(step_m * 1e6)))
    text = f'{v * 1e6:.4g}'
    if 'e' in text or ('.' in text and len(text.split('.')[1]) > dec):
        text = f'{round(v * 1e6, dec):.{dec}f}'
        text = text.rstrip('0').rstrip('.') if '.' in text else text
    return text + ' um'


class _Stack:
    """One geometry, strip law, layout and camber set; counts solves and their statuses."""

    def __init__(self, geom, law, nm, work, backup, bend, k_h, xi, zone_edges_x):
        self.geom, self.law, self.nm = geom, law, nm
        self.work, self.backup, self.bend = work, backup, bend
        self.k_h, self.xi, self.edges = k_h, xi, zone_edges_x
        self.statuses = []
        self.solves = 0

    def solve(self, k_fb, *, held, bend=None, kiss=True, start=None, added=None, width=None,
              entry_deviation=None, entry_strain=None, k_e=0.0):
        strip = self.law if width is None else replace(self.law, width_m=width)
        wc = self.work if added is None else _sum_fns([self.work, added])
        r = rs.solve_stack(self.geom, strip, feedback_stiffness_per_width_pa=k_fb,
                           bending_n_per_chock=self.bend if bend is None else bend,
                           work_roll_camber=wc, backup_roll_camber=self.backup, held=held,
                           kiss=kiss, start=start, numerics=self.nm,
                           entry_deviation_m=entry_deviation, entry_strain=entry_strain,
                           entry_strain_stiffness_per_width_pa=k_e)
        self.solves += 1
        self.statuses.append(r['status'])
        return r

    # ----------------------------------------------------------------- readings of a state
    def readings(self, state):
        """Zone readings (with a shapemeter) or None, slice I-units, and the low-order
        coefficients (order 0..2) of the zone readings or of the slice profile."""
        iu = rs.i_units(state, self.xi)
        if self.edges is not None:
            zr = rs.zone_readings(state, self.edges, self.xi)
            cent = [(z['zone_lo_m'] + z['zone_hi_m']) / 2 for z in zr]
            wts = [z['covered_width_m'] / (z['zone_hi_m'] - z['zone_lo_m']) for z in zr]
            vals = [z['i_units'] if z['status'] == 'ON_STRIP' else 0.0 for z in zr]
            basis_kind = 'zone_readings'
        else:
            zr = None
            xs = iu['x_m']
            mw = math.fsum(iu['weights']) / len(iu['weights'])
            cent = [-x for x in reversed(xs)] + list(xs)
            wts = [w / mw for w in reversed(iu['weights'])] + [w / mw for w in iu['weights']]
            vals = list(reversed(iu['i_units'])) + list(iu['i_units'])
            basis_kind = 'slices_width_weighted'
        bas = low_order_basis(cent, wts, LOW_ORDER)
        coef = [math.fsum(w * v * b for w, v, b in zip(wts, vals, bk)) for bk in bas]
        # SPEC24 package 6: the largest magnitude of the low-order profile itself
        # (sum_k c_k b_k) over the zones or slices it was fitted on (weight > 0)
        prof = [math.fsum(c * bk[j] for c, bk in zip(coef, bas)) for j in range(len(cent))]
        peak = max((abs(v) for v, w in zip(prof, wts) if w > 0), default=None)
        return zr, iu, {'basis': basis_kind, 'order': LOW_ORDER,
                        'coefficients_i_units': coef, 'peak_abs_i_units': peak}

    def c2(self, state):
        return self.readings(state)[2]['coefficients_i_units'][LOW_ORDER]


def _gap_outside(state):
    """Smallest roll-surface gap outside the strip (m); negative: the rolls would overlap."""
    return min(h for h, f in zip(state['exit_gauge_m'], state['strip']) if not f)


def _edge_drop(state):
    try:
        return rs.edge_drop_m(state), 'COMPUTED'
    except ValueError:
        return None, 'NOT_DEFINED_STRIP_NARROWER_THAN_230_MM'


def _base_summary(stack, state):
    p = state['screw_load_n']
    if not p > 0.0:
        raise ArithmeticError('the roll stack returned a screw load that is not positive; the '
                              'strip law makes it positive, so the state is not usable')
    zr, iu, low = stack.readings(state)
    gauge = state['exit_gauge_m']
    s_all, it_s, it_k = [], iter(state['strip_line_load_n_m']), iter(state['kiss_line_load_n_m'])
    for f in state['strip']:
        s_all.append(next(it_s) if f else next(it_k))
    ed, ed_status = _edge_drop(state)
    out = {
        'status': state['status'], 'range_status': state['range_status'],
        'iterations': state['iterations'], 'residual': state['residual'],
        'held': state['held'], 'bending_n_per_chock': state['bending_n_per_chock'],
        'screw_load_n': p, 'strip_force_n': state['strip_force_n'],
        'kiss_force_n': state['kiss_force_n'],
        'kiss_share_of_screw_load': state['kiss_force_n'] / p,
        'kiss_length_per_side_m': state['kiss_length_per_side_m'],
        'centre_gauge_m': state['centre_gauge_m'], 'mean_gauge_m': state['mean_gauge_m'],
        'crown_25_mm_m': rs.crown_m(state), 'edge_drop_m': ed, 'edge_drop_status': ed_status,
        'profile': {'x_m': _thin(state['x_m']), 'dx_m': _thin(state['dx_m']),
                    'on_strip': _thin(state['strip']), 'exit_gauge_m': _thin(gauge),
                    'gap_side_line_load_n_m': _thin(s_all),
                    'backup_line_load_n_m': _thin(state['backup_line_load_n_m']),
                    'kiss_contact': _thin(state['contact']['kiss']),
                    'note': 'gauge at slice centres (outside the strip: the roll-surface gap); '
                            'gap-side line load = strip force per width under the strip, kiss '
                            'force per length outside it'},
        'i_units': {'x_m': _thin(iu['x_m']), 'i_units': _thin(iu['i_units'])},
        'edge_slice_i_units': iu['i_units'][-1],
        'zone_readings': (zr if zr is not None else
                          not_supplied('no measurement.shapemeter: the low-order part uses the '
                                       'slice profile, weighted by slice width')),
        'low_order': low, 'solver_flags': list(state['flags'])}
    return out


def _state_change(a, b, stack):
    """Change b - a of the readings of two states (ONE helper, L8): slice I-units, zone
    readings (None for a zone off the strip), crown, kiss force, centre and mean gauge."""
    za, ia, la = stack.readings(a)
    zb, ib, lb = stack.readings(b)
    zones = None
    if za is not None:
        zones = [None if (p['status'] != 'ON_STRIP' or q['status'] != 'ON_STRIP')
                 else q['i_units'] - p['i_units'] for p, q in zip(za, zb)]
    return {'slice_i_units': [v - u for u, v in zip(ia['i_units'], ib['i_units'])],
            'zone_i_units': zones,
            'low_order_i_units': [v - u for u, v in zip(la['coefficients_i_units'],
                                                        lb['coefficients_i_units'])],
            'crown_25_mm_m': rs.crown_m(b) - rs.crown_m(a),
            'kiss_force_n': b['kiss_force_n'] - a['kiss_force_n'],
            'strip_force_n': b['strip_force_n'] - a['strip_force_n'],
            'screw_load_n': b['screw_load_n'] - a['screw_load_n'],
            'centre_gauge_m': b['centre_gauge_m'] - a['centre_gauge_m'],
            'mean_gauge_m': b['mean_gauge_m'] - a['mean_gauge_m']}


def _held_for_moves(kind, base, stack, h_ref):
    if kind == 'screw_load':
        return ('screw_load', base['screw_load_n'])
    if kind == 'centre_gauge':
        return ('centre_gauge', h_ref)
    return ('screw_position', (rs.screw_position_of(base, stack.k_h), stack.k_h))


def _not_evaluated(statuses_word, sentence):
    return {'status': statuses_word, 'sentence': sentence}


BASE_FAILED_SENTENCE = ('Not formed: the roll stack did not converge at the case pass, so no '
                        'sensitivity or search was run on it.')


# ============================================================================= steps
def kiss_stiffness(stack, k_fb, base, h_ref):
    """Kiss stiffness from a re-solved state at +1 % screw load, bending unchanged (A4)."""
    if not _converged(base):
        return _not_evaluated('NOT_EVALUATED_BASE_NOT_CONVERGED', BASE_FAILED_SENTENCE)
    p0 = base['screw_load_n']
    up = stack.solve(k_fb, held=('screw_load', (1.0 + KISS_STIFFNESS_STEP_FRACTION) * p0),
                     start=base)
    out = {'screw_load_step_fraction': KISS_STIFFNESS_STEP_FRACTION,
           'held': 'screw_load', 'kiss_stiffness_mean_gauge_n_m': None,
           'kiss_stiffness_centre_gauge_n_m': None, 'load_share_to_strip': None,
           'step_state_status': up['status']}
    if not _converged(up):
        out['status'] = 'NOT_CONVERGED'
        out['sentence'] = (f'The roll stack did not converge after a 1 % rise of the screw load '
                           f'({_solver_words(up)}), so no kiss stiffness is given.')
        return out
    ch = _state_change(base, up, stack)
    share = ch['strip_force_n'] / ch['screw_load_n']
    out['load_share_to_strip'] = share
    out['change'] = {k: ch[k] for k in ('kiss_force_n', 'strip_force_n', 'screw_load_n',
                                        'centre_gauge_m', 'mean_gauge_m')}
    if not _kiss_on(base) and not _kiss_on(up):
        out.update(status='OPEN_GAP', kiss_stiffness_mean_gauge_n_m=0.0,
                   kiss_stiffness_centre_gauge_n_m=0.0)
        out['sentence'] = ('The work rolls do not touch outside the strip before or after a '
                           '1 % rise of the screw load, so the kiss stiffness is zero; '
                           f'{100 * share:.4g} % of the load step reaches the strip.')
        return out
    if abs(ch['mean_gauge_m']) < NO_GAUGE_CHANGE_M:
        out['status'] = 'NOT_DEFINED_NO_GAUGE_CHANGE'
        out['sentence'] = ('The mean gauge did not move with a 1 % rise of the screw load, so '
                           'no kiss stiffness is formed from it.')
        return out
    km = -ch['kiss_force_n'] / ch['mean_gauge_m']
    kc = (-ch['kiss_force_n'] / ch['centre_gauge_m']
          if abs(ch['centre_gauge_m']) >= NO_GAUGE_CHANGE_M else None)
    out['kiss_stiffness_mean_gauge_n_m'] = km
    out['kiss_stiffness_centre_gauge_n_m'] = kc
    tail = ('' if kc is None else f' ({kc:.4g} N/m against the centre gauge)')
    text = (f'kiss stiffness {km:.4g} N/m against the mean gauge{tail}; {100 * share:.4g} % of '
            'the load step reaches the strip.')
    if base['contact']['kiss'] != up['contact']['kiss']:
        out['status'] = 'KISS_SET_CHANGED_WITHIN_STEP'
        out['sentence'] = ('The touching length outside the strip changed within a 1 % rise of '
                           'the screw load, so this is a mean over a changing contact: ' + text)
    else:
        out['status'] = 'COMPUTED'
        out['sentence'] = 'A 1 % rise of the screw load gives a ' + text
    return out


def bending_influence(stack, k_fb, base, held, step_n=BENDING_INFLUENCE_STEP_N_PER_CHOCK):
    """Influence per kN per chock from a re-solved state at ``J_in + step`` under ``held``.
    A zero step is a stated branch: no second state, every change exactly zero (L1, L8)."""
    if not _converged(base):
        return _not_evaluated('NOT_EVALUATED_BASE_NOT_CONVERGED', BASE_FAILED_SENTENCE)
    j0 = base['bending_n_per_chock']
    if step_n == 0.0:
        other, scale = base, 0.0
    else:
        other = stack.solve(k_fb, held=held, bend=j0 + step_n, start=base)
        scale = 1e3 / step_n
    out = {'step_n_per_chock': step_n, 'held': held[0], 'step_state_status': other['status']}
    if not _converged(other):
        out['status'] = 'NOT_CONVERGED'
        out['sentence'] = (f'The roll stack did not converge with {_kN(step_n)} more bending per '
                           f'chock ({_solver_words(other)}), so no bending influence is given.')
        return out
    ch = _state_change(base, other, stack)

    def per(v):
        return None if v is None else v * scale
    out['per_kn_per_chock'] = {
        'slice_i_units': [per(v) for v in ch['slice_i_units']],
        'zone_i_units': None if ch['zone_i_units'] is None else [per(v) for v in
                                                                 ch['zone_i_units']],
        'low_order_i_units': [per(v) for v in ch['low_order_i_units']],
        'crown_25_mm_m': per(ch['crown_25_mm_m']), 'kiss_force_n': per(ch['kiss_force_n']),
        'centre_gauge_m': per(ch['centre_gauge_m'])}
    if ch['zone_i_units'] is None:
        out['per_kn_per_chock']['zone_note'] = ('no measurement.shapemeter: the slice '
                                                'I-units carry the influence')
    pk = out['per_kn_per_chock']
    text = (f'per kN per chock of bending the crown moves by {_um(pk["crown_25_mm_m"])}, the '
            f'kiss force by {pk["kiss_force_n"]:.4g} N and the order-2 flatness by '
            f'{pk["low_order_i_units"][LOW_ORDER]:.4g} I-units (held: '
            f'{HELD_WORDS[held[0]]}).')
    if step_n == 0.0:
        out['status'] = 'ZERO_STEP'
        out['sentence'] = 'A zero bending step changes nothing: every influence is zero.'
    elif not _kiss_on(base) and not _kiss_on(other):
        out['status'] = 'OPEN_GAP'
        out['sentence'] = 'With the work rolls apart outside the strip, ' + text
    elif base['contact']['kiss'] != other['contact']['kiss']:
        out['status'] = 'KISS_SET_CHANGED_WITHIN_STEP'
        out['sentence'] = ('The touching length outside the strip changed within the bending '
                           'step, so this is a mean over a changing contact: ' + text)
    else:
        out['status'] = 'COMPUTED'
        out['sentence'] = 'With the work rolls touching outside the strip, ' + text
    return out


def _illinois(f, lo, hi, xtol, ftol, max_eval=SEARCH_MAX_EVALUATIONS):
    """Illinois method on a bracket verified first (L3). ``f(x)`` returns ``(value, state)``
    with ``value`` None when the full solve did not converge. Returns a dict with ``status``
    (FOUND, SAME_SIGN, NOT_CONVERGED, EVALUATION_FAILED), the refined ``x`` and its ``fx``
    (from the full solve at ``x``), the end values and the number of evaluations."""
    n = 0
    flo, slo = f(lo)
    n += 1
    if flo is None:
        return {'status': 'EVALUATION_FAILED', 'at': lo, 'state': slo, 'evaluations': n}
    fhi, shi = f(hi)
    n += 1
    if fhi is None:
        return {'status': 'EVALUATION_FAILED', 'at': hi, 'state': shi, 'evaluations': n}
    base = {'f_lo': flo, 'f_hi': fhi}
    if flo == 0.0:
        return dict(base, status='FOUND', x=lo, fx=0.0, state=slo, evaluations=n)
    if fhi == 0.0:
        return dict(base, status='FOUND', x=hi, fx=0.0, state=shi, evaluations=n)
    if (flo > 0) == (fhi > 0):
        return dict(base, status='SAME_SIGN', evaluations=n)
    a, b, fa, fb = lo, hi, flo, fhi
    side = 0
    x = fx = sx = None
    while n < max_eval:
        x = (a * fb - b * fa) / (fb - fa)
        fx, sx = f(x)
        n += 1
        if fx is None:
            return dict(base, status='EVALUATION_FAILED', at=x, state=sx, evaluations=n)
        if abs(fx) <= ftol or fx == 0.0:
            return dict(base, status='FOUND', x=x, fx=fx, state=sx, evaluations=n)
        if (fx > 0) == (fb > 0):
            b, fb = x, fx
            if side == -1:
                fa /= 2.0
            side = -1
        else:
            a, fa = x, fx
            if side == +1:
                fb /= 2.0
            side = +1
        if b - a <= xtol:
            return dict(base, status='FOUND', x=x, fx=fx, state=sx, evaluations=n)
    return dict(base, status='NOT_CONVERGED', x=x, fx=fx, state=sx, evaluations=n)


def bending_for_flat(stack, k_fb, base, held, rng, range_source):
    """Bending at which the order-2 coefficient of the zone readings (or of the slice
    profile) is zero, held quantity as given, over ``rng``."""
    lo, hi = rng
    out = {'range_n_per_chock': [lo, hi], 'range_source': range_source, 'held': held[0],
           'bending_n_per_chock': None}
    if not _converged(base):
        out.update(_not_evaluated('NOT_EVALUATED_BASE_NOT_CONVERGED', BASE_FAILED_SENTENCE))
        return out

    def f(j):
        st = stack.solve(k_fb, held=held, bend=j, start=base)
        return (stack.c2(st) if _converged(st) else None), st
    r = _illinois(f, lo, hi, BENDING_SEARCH_TOLERANCE_N, LOW_ORDER_TOLERANCE_I_UNITS)
    out['evaluations'] = r['evaluations']
    rtext = f'{_kN(lo)} to {_kN(hi)} per chock'
    if r['status'] == 'EVALUATION_FAILED':
        out['status'] = 'NOT_CONVERGED'
        out['sentence'] = (f'Not found: the roll stack did not converge at a bending of '
                           f'{_kN(r["at"])} per chock ({_solver_words(r["state"])}).')
        return out
    out['order2_at_minimum_i_units'] = r['f_lo']
    out['order2_at_maximum_i_units'] = r['f_hi']
    if r['status'] == 'SAME_SIGN':
        if abs(r['f_hi']) < abs(r['f_lo']):
            out['status'] = 'BEYOND_MAXIMUM_BENDING'
            out['sentence'] = (f'The bending that would take out the order-2 flatness lies above '
                               f'the range searched ({rtext}): even the largest bending leaves '
                               f'{r["f_hi"]:.4g} I-units of it.')
        elif abs(r['f_lo']) < abs(r['f_hi']):
            out['status'] = 'BEYOND_MINIMUM_BENDING'
            out['sentence'] = (f'The bending that would take out the order-2 flatness lies below '
                               f'the range searched ({rtext}): even the smallest bending leaves '
                               f'{r["f_lo"]:.4g} I-units of it.')
        else:
            out['status'] = 'NOT_FOUND_IN_RANGE'
            out['sentence'] = (f'No bending in the range searched ({rtext}) takes out the '
                               'order-2 flatness, and neither end of the range comes closer.')
        return out
    if r['status'] == 'NOT_CONVERGED':
        out['status'] = 'NOT_CONVERGED'
        out['last_bending_n_per_chock'] = r['x']
        out['sentence'] = (f'The search for the bending that takes out the order-2 flatness did '
                           f'not settle within {SEARCH_MAX_EVALUATIONS} solves (last at '
                           f'{_kN(r["x"])} per chock).')
        return out
    st = r['state']
    zr, iu, low = stack.readings(st)
    edge = None
    if zr is not None:
        on = [z for z in zr if z['status'] == 'ON_STRIP']
        edge = on[-1]['i_units'] if on else None
    out.update(status='FOUND', bending_n_per_chock=r['x'], residual_order2_i_units=r['fx'],
               kiss_force_n=st['kiss_force_n'], edge_zone_reading_i_units=edge,
               edge_slice_i_units=iu['i_units'][-1], centre_gauge_m=st['centre_gauge_m'],
               low_order=low)
    where = ('zone reading at the strip edge' if edge is not None else 'slice reading at the '
             'strip edge')
    left = edge if edge is not None else iu['i_units'][-1]
    out['sentence'] = (f'A bending of {_kN(r["x"])} per chock takes out the order-2 flatness '
                       f'(held: {HELD_WORDS[held[0]]}); the kiss force is then '
                       f'{_kN(st["kiss_force_n"])} and the {where} keeps {left:.4g} I-units, '
                       'the part order 2 does not remove.')
    return out


def kiss_onset(stack, k_fb, h_ref, bending_range, lw, lb, kinds=ONSET_KINDS):
    """Kiss onset as an added work-roll camber, a bending and a strip width on the open-gap
    model (kiss switched off), held at the case exit gauge (centre gauge). Never a gauge.

    ``kinds`` (SPEC24 package 3): the searches run; a kind left out (the lean set-up path keeps
    only the bending) reads ``not_supplied`` with the set-up-path reason. The searches are
    independent (each starts from the base state or afresh), so the ones run are unchanged."""
    held = ('centre_gauge', h_ref)
    base = stack.solve(k_fb, held=held, kiss=False)
    out = {'model': 'open gap (kiss switched off), held at the case exit gauge',
           'gap_definition': 'smallest roll-surface gap outside the strip; negative: the work '
                             'rolls would overlap',
           'base_status': base['status']}
    if not _converged(base):
        for k in ONSET_KINDS:
            out[k] = _not_evaluated('NOT_EVALUATED_BASE_NOT_CONVERGED',
                                    'Not searched: the open-gap roll stack did not converge at '
                                    'the case pass.')
        return out
    out['gap_at_case_pass_m'] = _gap_outside(base)
    half = lw / 2.0
    b0 = stack.law.width_m
    ov = stack.nm.overhang_slice_m

    def g_camber(a):
        st = stack.solve(k_fb, held=held, kiss=False, start=base,
                         added=lambda x: a * (1.0 - (x / half) ** 2))
        return (_gap_outside(st) if _converged(st) else None), st

    def g_bend(j):
        st = stack.solve(k_fb, held=held, kiss=False, start=base, bend=j)
        return (_gap_outside(st) if _converged(st) else None), st

    def g_width(b):
        st = stack.solve(k_fb, held=held, kiss=False, width=b)
        return (_gap_outside(st) if _converged(st) else None), st
    wlo, whi = ONSET_WIDTH_LOWER_FRACTION * b0, min(lw, lb) - ONSET_WIDTH_OVERHANG_SLICES * ov
    specs = (('added_camber', g_camber, ONSET_CAMBER_RANGE_M, ONSET_CAMBER_TOLERANCE_M,
              'm', 'added parabolic work-roll camber (radius, centre minus barrel end)'),
             ('bending', g_bend, tuple(bending_range), ONSET_BENDING_TOLERANCE_N,
              'N per chock', 'bending per chock'),
             ('strip_width', g_width, (wlo, whi), ONSET_WIDTH_TOLERANCE_M, 'm',
              'strip width (same line load)'))
    for kind, g, (lo, hi), tol, unit, what in specs:
        out[kind] = (_onset_search(kind, g, lo, hi, tol, unit, what) if kind in kinds
                     else not_computed_setup())
    return out


def _onset_row(on, kind):
    """One onset of ``foil_regime.roll_kiss``; a search the lean set-up path left out keeps its
    not-computed marker (status and reason; SPEC24 package 3)."""
    o = on.get(kind) or {}
    if o == not_computed_setup():
        return dict(o)
    return {x: o.get(x) for x in ('status', 'value', 'unit', 'range', 'rolls_touch', 'sentence')}


def _fmt(v, unit):
    if unit == 'N per chock':
        return f'{_kN(v)} per chock'
    if unit == 'm' and abs(v) < 1e-3:
        return _um(v)
    return f'{v:.4g} m'


def _onset_search(kind, g, lo, hi, tol, unit, what):
    out = {'quantity': what, 'unit': unit, 'range': [lo, hi], 'tolerance': tol, 'value': None}
    if not lo < hi:
        out['status'] = 'NOT_EVALUATED_RANGE_EMPTY'
        out['sentence'] = (f'Not searched: the range of the {what} is empty '
                           f'({_fmt(lo, unit)} to {_fmt(hi, unit)}).')
        return out
    r = _illinois(g, lo, hi, tol, ONSET_GAP_TOLERANCE_M)
    out['evaluations'] = r['evaluations']
    rtext = f'{_fmt(lo, unit)} to {_fmt(hi, unit)}'
    if r['status'] == 'EVALUATION_FAILED':
        out['status'] = 'NOT_CONVERGED'
        out['sentence'] = (f'Not found: the open-gap roll stack did not converge at a {what} of '
                           f'{_fmt(r["at"], unit)} ({_solver_words(r["state"])}).')
        return out
    out['gap_at_range_start_m'], out['gap_at_range_end_m'] = r['f_lo'], r['f_hi']
    if r['status'] == 'SAME_SIGN':
        if r['f_lo'] < 0:
            out['status'] = 'ROLLS_TOUCH_THROUGHOUT_RANGE'
            out['sentence'] = (f'The work rolls touch outside the strip over the whole range of '
                               f'the {what} searched ({rtext}).')
        else:
            out['status'] = 'GAP_OPEN_THROUGHOUT_RANGE'
            out['sentence'] = (f'The work rolls stay apart outside the strip over the whole '
                               f'range of the {what} searched ({rtext}).')
        return out
    if r['status'] == 'NOT_CONVERGED':
        out['status'] = 'NOT_CONVERGED'
        out['last_value'] = r['x']
        out['sentence'] = (f'The search for the onset {what} did not settle within '
                           f'{SEARCH_MAX_EVALUATIONS} solves (last at {_fmt(r["x"], unit)}).')
        return out
    side = 'below' if r['f_lo'] < 0 else 'above'
    out.update(status='FOUND', value=r['x'], gap_at_value_m=r['fx'], rolls_touch=side)
    out['sentence'] = (f'The work rolls touch outside the strip when the {what} is {side} '
                       f'{_fmt(r["x"], unit)} and stay apart on the other side (range searched '
                       f'{rtext}).')
    return out


# ============================================================================= section
def _geometry(case, w, rsi):
    p, st = case['pass'], case['stand']
    dw = 2.0 * p['work_roll_radius_m']
    db = rsi['backup_roll_diameter_m']
    db_from = WHERE + '.backup_roll_diameter_m'
    if db is None:
        db, db_from = case['kinematics']['backup_roll_diameter_m'], \
            'kinematics.backup_roll_diameter_m'
    lw = rsi['work_barrel_length_m']
    lw_from = WHERE + '.work_barrel_length_m'
    if lw is None:
        lw, lw_from = w['roll']['barrel_length_m'], 'width_model.roll.barrel_length_m'
    lb = rsi['backup_barrel_length_m']
    lb_from = WHERE + '.backup_barrel_length_m'
    if lb is None:
        lb, lb_from = lw, 'the work barrel length (' + lw_from + ')'
    g = rs.StackGeometry(
        work_roll_diameter_m=dw, backup_roll_diameter_m=db, work_barrel_length_m=lw,
        backup_barrel_length_m=lb, bearing_centre_distance_m=rsi['bearing_centre_distance_m'],
        bending_centre_distance_m=rsi['bending_centre_distance_m'],
        youngs_modulus_pa=st['roll_youngs_modulus_pa'], poisson_ratio=st['roll_poisson_ratio'],
        bending_reaction=rsi['bending_reaction']).validate()
    used = {'work_roll_diameter_m': {'value': dw, 'from': 'pass.work_roll_radius_m (x 2)'},
            'backup_roll_diameter_m': {'value': db, 'from': db_from},
            'work_barrel_length_m': {'value': lw, 'from': lw_from},
            'backup_barrel_length_m': {'value': lb, 'from': lb_from},
            'bearing_centre_distance_m': {'value': g.bearing_centre_distance_m,
                                          'from': WHERE + '.bearing_centre_distance_m'},
            'bending_centre_distance_m': {'value': g.bending_centre_distance_m,
                                          'from': WHERE + '.bending_centre_distance_m'},
            'roll_youngs_modulus_pa': {'value': g.youngs_modulus_pa,
                                       'from': 'stand.roll_youngs_modulus_pa'},
            'roll_poisson_ratio': {'value': g.poisson_ratio, 'from': 'stand.roll_poisson_ratio'},
            'bending_reaction': {'value': g.bending_reaction, 'from': WHERE + '.bending_reaction'},
            'housing_stiffness_n_m': {'value': st['housing_stiffness_n_m'],
                                      'from': 'stand.housing_stiffness_n_m (half stack: force on '
                                              'the upper pair per unit bearing displacement)'},
            'strip_width_m': {'value': p['width_m'], 'from': 'pass.width_m'}}
    return g, used


def _zone_edges_x(case, w):
    sm = (case.get('measurement') or {}).get('shapemeter')
    if sm is None:
        return None
    from .band_sensors import zone_edges        # lazy: band_sensors imports band_width
    length = w['roll']['barrel_length_m']
    centre = w['strip_centre_m'] if w['strip_centre_m'] is not None else length / 2
    if sm['centre_m'] is not None:
        centre = sm['centre_m']
    edges = zone_edges(centre, sm['zone_width_m'], sm['zone_count'], sm['edge_zone_width_m'],
                       sm['edge_zone_count_per_side'])
    return [e - length / 2 for e in edges]


def _entry_tension(sp):
    """``strip_shape.pointwise_feedback_with_entry_tension`` of the case pass, or (None,
    reason) when the entry-tension sensitivity is not available."""
    ki = sp.get('kernel_inputs')
    if ki is None:
        return None, ('the entry-tension term needs the entry-tension sensitivity of a derived '
                      'case-pass bite; supplied shape inputs carry none')
    try:
        return ss.pointwise_feedback_with_entry_tension(
            sp['exit_tension_force_sensitivity_per_width_m'],
            ki['entry_tension_force_sensitivity_per_width_m'], sp['exit_thickness_m'],
            sp['strip_youngs_modulus_pa'], sp['xi']), None
    except ValueError as exc:
        return None, f'the entry-tension term is not defined: {exc}'


def _entry_strain_k(sp, name):
    """``K_e`` (Pa) of the entry-flatness term of a level: ``N_x'*E_strip`` at the pointwise
    level and, in its pointwise form, at the kernel level; ``(N_x' + N_e')*E_strip`` at the
    entry-tension level."""
    if name == LEVEL_ENTRY_TENSION:
        et, _ = _entry_tension(sp)
        return et['entry_flatness_stiffness_per_width_pa']
    return sp['exit_tension_force_sensitivity_per_width_m'] * sp['strip_youngs_modulus_pa']


def _levels_k(sp, wc, entry_tension=False):
    """{level: (K or None, reason or None)}; the third level only with the entry-tension
    option (SPEC23 package 6)."""
    nx = sp['exit_tension_force_sensitivity_per_width_m']
    out = {}
    try:
        _, kp = ss._feedback(nx, sp['exit_thickness_m'], sp['strip_youngs_modulus_pa'],
                             sp['xi'])
        out['pointwise'] = (kp, None)
    except ValueError as exc:
        out['pointwise'] = (None, f'the pointwise feedback is not defined: {exc}')
    if sp.get('kernel_inputs') is None:
        out['kernel'] = (None, 'the kernel level needs the slip sensitivities of a derived '
                               'case-pass bite; supplied shape inputs carry none')
    elif not isinstance(wc, dict) or not wc.get('closures'):
        out['kernel'] = (None, 'the width-coupling kernel was not computed ('
                         + str((wc or {}).get('reason') or (wc or {}).get('error')
                               or 'no steady flatness profile') + ')')
    else:
        c = wc['closures'][0]
        k = c.get('feedback_stiffness_per_width_pa')
        if not c.get('defined') or k is None:
            out['kernel'] = (None, 'the kernel level\'s feedback is not defined ('
                             + str(c.get('reason') or 'no steady answer') + ')')
        elif k < 0:
            out['kernel'] = (None, 'the kernel level\'s feedback is negative, which the stack\'s '
                                   'strip law does not take')
        else:
            out['kernel'] = (k, None)
    if entry_tension:
        et, why = _entry_tension(sp)
        out[LEVEL_ENTRY_TENSION] = ((et['feedback_stiffness_per_width_pa'], None)
                                    if et is not None else (None, why))
    return out


def _setup(case, w, sp, steady, bite, allow_off_centre=False):
    """The stack of the case pass as ``section`` uses it: ``(None, reason section)`` when it
    cannot be built, else ``(context, None)`` with ``stack``, ``geom``, ``used``, ``rsi``,
    ``nm``, ``held_kind``, ``held_src`` and ``offset_m`` (strip centre from the mill centre).
    An off-centre strip is refused unless ``allow_off_centre`` (the section: the full-length
    model of package 7 takes it; the loop's tangent check needs the half model)."""
    rsi = w.get('roll_stack')
    if rsi is None:
        return None, not_supplied('width_model.roll_stack is null or absent')
    length = w['roll']['barrel_length_m']
    offset = 0.0
    if w['strip_centre_m'] is not None and abs(w['strip_centre_m'] - length / 2) > \
            CENTRED_TOLERANCE_M:
        offset = w['strip_centre_m'] - length / 2
        if not allow_off_centre:
            return None, not_assessable('the half model of the roll stack needs the strip on '
                                        'the mill centre')
    if sp is None:
        return None, not_assessable('needs the shape parameters of the case pass (no bite and '
                                    'no width_model.shape_inputs)')
    if bite is None:
        return None, not_assessable('needs the case-pass bite force (supplied shape inputs '
                                    'give no line load)')
    if rsi['include_thermal_camber'] and (not isinstance(steady, dict)
                                          or 'healthy_radius_growth_m' not in steady):
        return None, not_assessable('include_thermal_camber needs the steady roll thermal '
                                    'state (width.thermal_steady)')
    p = case['pass']
    geom, used = _geometry(case, w, rsi)
    b = p['width_m']
    q_in = sp.get('entry_force_sensitivity_per_width_pa') or 0.0
    law = rs.StripLaw(width_m=b, exit_thickness_m=p['exit_thickness_m'],
                      entry_thickness_m=p['entry_thickness_m'],
                      force_per_width_n_m=bite.separating_force_n / b,
                      stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
                      entry_stiffness_per_width_pa=q_in,
                      bite_half_length_m=sp['bite_half_length_m']).validate()
    nmi = rsi['numerics']
    nm = rs.StackNumerics() if nmi is None else rs.StackNumerics(**nmi)
    nm.validate()
    lw, lb = geom.work_barrel_length_m, geom.backup_barrel_length_m
    work_fns = [_camber_fn(rsi['work_roll_ground_camber'], lw / 2, w)]
    if rsi['include_thermal_camber']:
        zs, gs, c0 = steady['z_m'], steady['healthy_radius_growth_m'], steady['strip_centre_m']
        work_fns.append(lambda x: 0.5 * (_interp(zs, gs, c0 + x) + _interp(zs, gs, c0 - x)))
    work = _sum_fns(work_fns)
    backup = _camber_fn(rsi['backup_roll_ground_camber'], lb / 2, w)
    k_h = case['stand']['housing_stiffness_n_m']
    stack = _Stack(geom, law, nm, work, backup, rsi['bending_n_per_chock'], k_h, sp['xi'],
                   _zone_edges_x(case, w))
    held_kind = rsi['held_when_actuator_moves']
    if held_kind is not None:
        held_src = 'entered'
    else:
        fgc = case.get('foil_gauge_control')
        if fgc is not None and fgc.get('gap_mode') == 'position':
            held_kind = 'screw_position'
            held_src = 'rule: foil_gauge_control.gap_mode is "position"'
        else:
            held_kind = 'screw_load'
            held_src = ('rule: foil_gauge_control.gap_mode is not "position"'
                        if fgc is not None else 'rule: no foil_gauge_control')
    entry = _entry_fns(rsi, w, b)
    return {'stack': stack, 'geom': geom, 'used': used, 'rsi': rsi, 'nm': nm, 'nmi': nmi,
            'held_kind': held_kind, 'held_src': held_src, 'lw': lw, 'lb': lb,
            'entry': entry, 'offset_m': offset, 'law': law, 'backup': backup,
            'steady': steady}, None


def roll_set_basis(case):
    """SPEC30 package 9: the sentence of a roll set whose two backup rolls differ (the stack is
    symmetric top to bottom and takes their mean; open point O8); [] otherwise."""
    rs = case.get('roll_set')
    if rs is None or rs['backup_roll_diameters_m'][0] == rs['backup_roll_diameters_m'][1]:
        return []
    a, b = rs['backup_roll_diameters_m']
    m = (a + b) / 2
    eq = math.sqrt(math.sqrt(2.0 / (1.0 / (a * a * a * a) + 1.0 / (b * b * b * b))))
    return [f'Top and bottom backup rolls {a * 1e3:.4g} and {b * 1e3:.4g} mm: the symmetric '
            f'stack takes their mean, {m * 1e3:.4g} mm (the equal-compliance diameter differs by '
            f'{(eq / m - 1) * 100:+.3f} %).']


def mirror_difference(steady):
    """(largest |g(z) - g(2 c - z)|, z) of the healthy radius growth g of
    ``width.thermal_steady`` over the strip, c the strip centre (SPEC30 package 7); (0.0, None)
    without a strip node, or when the largest difference is below ``MIRROR_ROUNDING_M``
    (rounding of a symmetric header's entered positions, not a one-sided header)."""
    zs, gs, c = steady['z_m'], steady['healthy_radius_growth_m'], steady['strip_centre_m']
    a0, a1 = steady['strip_start_m'], steady['strip_end_m']
    best, at = 0.0, None
    for z, g in zip(zs, gs):
        if a0 <= z <= a1:
            d = abs(g - _interp(zs, gs, 2 * c - z))
            if d > best:
                best, at = d, z
    if best < MIRROR_ROUNDING_M:
        return 0.0, None
    return best, at


def _entry_fns(rsi, w, width_m):
    """(entry thickness deviation ``x -> m`` or None, entry strain ``x -> strain`` or None)
    from the strip centre (= the mill centre: the strip is centred). SPEC23 package 6."""
    ep, ef = rsi.get('entry_profile'), rsi.get('entry_flatness_i_units')
    dev = None
    if ep is not None:
        half = width_m / 2.0
        if ep['form'] in ('parabolic', 'from_entry_crown'):
            c = ep['crown_m'] if ep['form'] == 'parabolic' else w['entry_crown_m']
            dev = (lambda x, c=c: c * (1.0 - (x / half) ** 2))
        else:
            xs, ys = ep['x_m'], ep['thickness_deviation_m']
            dev = (lambda x: _interp(xs, ys, abs(x)))
    strain = None
    if ef is not None:
        xs, iu = ef['x_m'], ef['i_units']
        strain = (lambda x: ss.I_UNIT * _interp(xs, iu, abs(x)))
    return dev, strain


def section(case, w, sp, steady, wc, bite, onset_kinds=ONSET_KINDS):
    """``width.roll_stack`` (see the module docstring). ``sp``: the shape parameters of the case
    pass; ``steady``: ``width.thermal_steady`` (or None); ``wc``: ``width.shape.width_coupling``
    (or None); ``bite``: the case-pass bite (or None). ``onset_kinds``: the kiss-onset searches
    run (all by default; the lean set-up path keeps the bending only, SPEC24 package 3)."""
    ctx, why = _setup(case, w, sp, steady, bite, allow_off_centre=True)
    if ctx is None:
        return why
    stack, geom, used, rsi, nm, nmi = (ctx[k] for k in ('stack', 'geom', 'used', 'rsi', 'nm',
                                                        'nmi'))
    fstack = _full_stack(ctx, case, w)                                # SPEC23 package 7
    ectx = edge_context(case, w, sp)                                  # SPEC23 package 8
    fstack.edge_ctx = ectx
    off_centre = ctx['offset_m'] != 0.0
    held_kind, held_src, lw, lb = ctx['held_kind'], ctx['held_src'], ctx['lw'], ctx['lb']
    p = case['pass']
    ml = case.get('mill_limits') or {}
    flags = [FLAG_COMPUTED]
    if ml.get('bending_force_range_n_per_chock') is not None:
        brange, bsrc = list(ml['bending_force_range_n_per_chock']), 'mill_limits'
    else:
        brange, bsrc = list(BENDING_SEARCH_RANGE_N_PER_CHOCK), 'default_search_range'
        flags.append(FLAG_RANGE_DEFAULT)
    h_ref = p['exit_thickness_m']
    levels = {}
    entry_dev, entry_strain = ctx['entry']
    has_entry = entry_dev is not None or entry_strain is not None
    iet = bool(rsi.get('include_entry_tension_feedback'))
    for name, (k_fb, reason) in _levels_k(sp, wc, iet).items():
        if k_fb is None:
            levels[name] = {'status': 'NOT_DEFINED', 'reason': reason,
                            'feedback_stiffness_per_width_pa': None}
            if has_entry:
                levels[name]['with_entry_profile'] = not_assessable(
                    f'the {name} level is not defined ({reason})')
            levels[name]['full_length'] = (
                not_assessable(f'the {name} level is not defined ({reason})')
                if fstack.applies else not_supplied(HALF_MODEL_APPLIES))
            levels[name]['edge_tension'] = not_assessable(
                f'the {name} level is not defined ({reason})')
            continue
        try:
            if off_centre:
                levels[name] = {'status': 'FULL_LENGTH_ONLY', 'feedback_stiffness_per_width_pa':
                                k_fb, 'reason': OFF_CENTRE_REASON,
                                'edge_tension': not_assessable(EDGE_OFF_CENTRE_REASON)}
                if has_entry:
                    levels[name]['with_entry_profile'] = not_assessable(OFF_CENTRE_REASON)
                else:
                    levels[name]['with_entry_profile'] = not_supplied(
                        'no width_model.roll_stack.entry_profile or entry_flatness_i_units: the '
                        'incoming strip is flat')
            else:
                levels[name] = _level(stack, k_fb, h_ref, held_kind, brange, bsrc, lw, lb,
                                      onset_kinds)
                base_state = levels[name].pop(_BASE_STATE, None)
                levels[name]['edge_tension'] = edge_tension(base_state, stack.xi, ectx, 'half')
                levels[name]['with_entry_profile'] = (
                    entry_profile_block(stack, k_fb, _entry_strain_k(sp, name), base_state,
                                        ctx['entry'], case, w, name)
                    if has_entry else
                    not_supplied('no width_model.roll_stack.entry_profile or '
                                 'entry_flatness_i_units: the incoming strip is flat'))
        except SECTION_ERRORS as exc:
            levels[name] = dict(failed(f'roll_stack.levels.{name}', exc),
                                feedback_stiffness_per_width_pa=k_fb)
        levels[name]['full_length'] = full_length_level(fstack, k_fb, name, sp, h_ref, ml)
    if entry_strain is not None and (levels.get('kernel') or {}).get('status') == 'COMPUTED':
        flags.append(FLAG_ENTRY_KERNEL)
    if iet:
        flags.append(FLAG_ENTRY_TENSION)
    for lv in levels.values():
        base = lv.get('base') or {}
        # the pass's kiss, strip-law range and edge come from the state that applies: with the
        # full-length model applying, from full_length_flags only (the half base is then the
        # symmetric reference of the searches, not the pass)
        if not fstack.applies and base.get('kiss_force_n', 0.0) > 0.0:
            flags.append(FLAG_KISS)
        if not fstack.applies and base.get('range_status') not in (None, 'INSIDE'):
            flags.append(FLAG_OUTSIDE_LAW)
        bf = lv.get('bending_for_flat_low_order') or {}
        if bf.get('status') in ('BEYOND_MAXIMUM_BENDING', 'BEYOND_MINIMUM_BENDING'):
            flags.append(FLAG_BENDING_OUTSIDE)
        for k in ('kiss_stiffness', 'bending_influence'):
            if (lv.get(k) or {}).get('status') == 'KISS_SET_CHANGED_WITHIN_STEP':
                flags.append(FLAG_SET_CHANGED)
        for f in base.get('solver_flags') or []:
            flags.append(f)
        flags += full_length_flags(lv.get('full_length'))
        if not fstack.applies:
            flags += edge_flags(lv.get('edge_tension'))
        flags += edge_flags((lv.get('full_length') or {}).get('edge_tension'))
    if any(s not in rs.CONVERGED_STATUSES for s in stack.statuses):
        flags.append(FLAG_NOT_CONVERGED)
        flags.append('STACK_NOT_CONVERGED')
    if 'CONVERGED_WITH_DAMPED_STEPS' in stack.statuses:
        flags.append('STACK_CONVERGED_WITH_DAMPED_STEPS')
    numerics = {k: getattr(nm, k) for k in NUMERICS_KEYS}
    numerics.update({'source': 'entered' if nmi is not None else 'StackNumerics defaults',
                     'slices': None, 'full_solves': stack.solves})
    for lv in levels.values():
        if isinstance(lv.get('base'), dict):
            numerics['slices'] = len(lv['base']['profile']['x_m'])
            break
    return {'status': STATUS, 'not_supplied': False, 'provenance': rsi['provenance'],
            'geometry_used': used, 'numerics': numerics,
            'held_when_actuator_moves': {'value': held_kind, 'source': held_src},
            'cambers': {'work_roll_ground_camber': rsi['work_roll_ground_camber'],
                        'backup_roll_ground_camber': rsi['backup_roll_ground_camber'],
                        'include_thermal_camber': rsi['include_thermal_camber'],
                        'thermal_camber_basis': (
                            'healthy-header steady radius growth of width.thermal_steady, '
                            'symmetric part about the strip centre' if
                            rsi['include_thermal_camber'] else 'not included'),
                        # SPEC30 package 2 (added key)
                        'ground_camber': ground_camber(rsi)},
            'bending_in_use_n_per_chock': rsi['bending_n_per_chock'],
            'levels': levels, 'how_to_read_the_levels': LEVEL_READING,
            'used_by_the_evidence': USED_BY_THE_EVIDENCE, 'transfer_note': TRANSFER_NOTE,
            'basis': list(BASIS) + (list(ENTRY_BASIS) if (has_entry or iet) else [])
            + roll_set_basis(case)
            + (list(FULL_BASIS) if fstack.applies else []),
            'flags': sorted(set(flags)),
            'limitations': list(LIMITATIONS) + (list(ENTRY_LIMITATIONS)
                                                if (has_entry or iet) else [])
            + (list(FULL_LIMITATIONS) if fstack.applies else []) + list(EDGE_LIMITATIONS),
            # SPEC23 package 6 (additive keys)
            'entry_inputs': {'entry_profile': rsi.get('entry_profile'),
                             'entry_flatness_i_units': rsi.get('entry_flatness_i_units'),
                             'frame': ENTRY_FRAME},
            'entry_tension_feedback': _entry_tension_block(sp, iet),
            # SPEC23 package 7 (additive keys)
            'full_length_inputs': fstack.inputs_block()}


def _level(stack, k_fb, h_ref, held_kind, brange, bsrc, lw, lb, onset_kinds=ONSET_KINDS):
    base = stack.solve(k_fb, held=('centre_gauge', h_ref))
    out = {'status': 'COMPUTED' if _converged(base) else 'BASE_NOT_CONVERGED',
           'feedback_stiffness_per_width_pa': k_fb, 'base': _base_summary(stack, base)}
    if not _converged(base):
        out['reason'] = (f'the roll stack did not converge at the case pass '
                         f'({_solver_words(base)})')
    out['kiss_stiffness'] = kiss_stiffness(stack, k_fb, base, h_ref)
    held = _held_for_moves(held_kind, base, stack, h_ref)
    out['bending_influence'] = bending_influence(stack, k_fb, base, held)
    out['bending_for_flat_low_order'] = bending_for_flat(stack, k_fb, base, held, brange, bsrc)
    out['kiss_onset'] = kiss_onset(stack, k_fb, h_ref, brange, lw, lb, onset_kinds)
    out[_BASE_STATE] = base          # the solver state, for package 6; removed by section
    return out


# ============================================================================= SPEC25 package 6
ALONG_LEVELS = LEVELS          # both levels always (SPEC23 decision); the third level of the
# entry-tension option is the section's own and is not followed along the coil


class Force:
    """The bite as ``_setup`` reads it, the roll force only (SPEC25 package 6: what the spawn
    pool carries of a bite)."""

    def __init__(self, force_n):
        self.separating_force_n = force_n


def bending_range(case):
    """The range the bending search runs over and its source, the section's rule: the bending
    range of the mill data sheet when entered, else the roll model's own search range."""
    ml = case.get('mill_limits') or {}
    if ml.get('bending_force_range_n_per_chock') is not None:
        return list(ml['bending_force_range_n_per_chock']), 'mill_limits'
    return list(BENDING_SEARCH_RANGE_N_PER_CHOCK), 'default_search_range'


def along_history(case, w, sp, k_by_level, bite, z_m, growth_profiles, strip_centre_m,
                  per_time=None, warm_start=True):
    """The roll stack along the coil (SPEC25 package 6): per level of ``k_by_level`` (``{level:
    feedback stiffness per width [Pa] or None}``) and per thermal radius growth of
    ``growth_profiles`` (each on ``z_m``, the healthy header's growth at one time of the
    roll-temperature transient), the stack of ``section`` built by ``_setup`` with that growth as
    its thermal camber, the base state with the centre gauge held at the case exit gauge, the
    held quantity of the section (``_held_for_moves``) and the bending for a flat low-order
    profile against the section's range (``bending_range``). ``per_time``: per profile
    ``{'sp', 'bite'}``, the strip law of the roll gap at that time (a law end: the bite derived
    at the speed of that time and its shape parameters), else ``sp`` and ``bite`` at every
    time; the feedback stiffness of each level is ``k_by_level``'s throughout. ``warm_start``:
    each base state starts from the previous time's (not the first). With one profile and
    ``sp`` and ``bite`` of the section, this is ``section``'s arithmetic exactly (the identity of
    SPEC25 package 6).

    Returns ``{'status': 'COMPUTED', 'range_n_per_chock', 'range_source', 'held', 'levels':
    {level: {'status', 'reason', 'feedback_stiffness_per_width_pa', 'rows': [...]}}}`` with per
    row the base summary (kiss force and length, crown at 25 mm, low-order coefficients,
    solver status) and the bending search (status, value, sentence), or the reason ``_setup``
    gives (``NOT_ASSESSABLE`` / ``NOT_SUPPLIED``)."""
    if not w.get('roll_stack'):
        return not_supplied('width_model.roll_stack is null or absent')
    if not w['roll_stack']['include_thermal_camber']:
        return not_assessable('the roll stack does not include the thermal camber '
                              '(width_model.roll_stack.include_thermal_camber)')
    brange, bsrc = bending_range(case)
    h_ref = case['pass']['exit_thickness_m']
    out = {'status': 'COMPUTED', 'not_supplied': False, 'range_n_per_chock': brange,
           'range_source': bsrc, 'held': None, 'held_source': None, 'levels': {}}
    stacks = []
    for i, g in enumerate(growth_profiles):
        steady = {'z_m': z_m, 'healthy_radius_growth_m': g, 'strip_centre_m': strip_centre_m}
        sp_i, b = (sp, bite) if per_time is None else (per_time[i]['sp'], per_time[i]['bite'])
        ctx, why = _setup(case, w, sp_i, steady, b)
        if ctx is None:
            return why
        stacks.append(ctx)
    if stacks:
        out['held'], out['held_source'] = stacks[0]['held_kind'], stacks[0]['held_src']
    for name in ALONG_LEVELS:
        k_fb = (k_by_level or {}).get(name)
        lv = {'status': 'COMPUTED', 'feedback_stiffness_per_width_pa': k_fb, 'rows': []}
        out['levels'][name] = lv
        if k_fb is None:
            lv.update(status='NOT_DEFINED', reason='the level is not defined on this pass')
            continue
        prev = None
        for ctx in stacks:
            stack = ctx['stack']
            n0 = stack.solves
            base = stack.solve(k_fb, held=('centre_gauge', h_ref),
                               start=prev if warm_start else None)
            row = {'converged': _converged(base),
                   'base': {k: v for k, v in _base_summary(stack, base).items()
                            if k in ALONG_BASE_KEYS}}
            if _converged(base):
                held = _held_for_moves(ctx['held_kind'], base, stack, h_ref)
                bf = bending_for_flat(stack, k_fb, base, held, brange, bsrc)
                row['bending_for_flat_low_order'] = {k: v for k, v in bf.items()
                                                     if k in ALONG_BENDING_KEYS}
                prev = base
            else:
                row['bending_for_flat_low_order'] = dict(
                    _not_evaluated('NOT_EVALUATED_BASE_NOT_CONVERGED', BASE_FAILED_SENTENCE),
                    range_n_per_chock=brange, range_source=bsrc, bending_n_per_chock=None)
            row['solves'] = stack.solves - n0
            lv['rows'].append(row)
    return out


ALONG_BASE_KEYS = ('status', 'range_status', 'held', 'bending_n_per_chock', 'screw_load_n',
                   'strip_force_n', 'kiss_force_n', 'kiss_length_per_side_m', 'centre_gauge_m',
                   'mean_gauge_m', 'crown_25_mm_m', 'low_order', 'solver_flags')
ALONG_BENDING_KEYS = ('status', 'range_n_per_chock', 'range_source', 'held',
                      'bending_n_per_chock', 'evaluations', 'order2_at_minimum_i_units',
                      'order2_at_maximum_i_units', 'residual_order2_i_units', 'kiss_force_n',
                      'centre_gauge_m', 'last_bending_n_per_chock', 'sentence')


# ============================================================================= package 6: entry
def entry_crown_m(state, edge_distance_m=rs.CROWN_EDGE_DISTANCE_M):
    """Entry crown of a state's entry deviation (m, centre minus ``edge_distance_m`` inside the
    strip edge) on the SAME slice operator as the exit crown (``roll_stack.crown_m``): the even
    quadratic through the first two slice centres at the centre, linear interpolation between
    slice centres at the edge distance (L7: one frame at entry and exit)."""
    xs = [x for x, f in zip(state['x_m'], state['strip']) if f]
    dev = state['entry_deviation_m']
    w1, w2 = rs.even_quadratic_weights(xs[0], xs[1])
    half = state['strip_width_m'] / 2.0
    return w1 * dev[0] + w2 * dev[1] - _interp(xs, dev, half - edge_distance_m)


def entry_profile_block(stack, k_fb, k_e, base, entry, case, w, name):
    """``levels.<level>.with_entry_profile`` (SPEC23 package 6): the base state of the level
    re-solved with the entry profile and entry flatness (cold start, the same held centre
    gauge, so that a flat entry gives exactly the base state), its change against the
    flat-entry base (``_state_change``, one helper, L8), the proportional crown ``(h/H)*C_H``
    and the effective heredity coefficient (not formed without an entry crown, L1)."""
    p = case['pass']
    h, big = p['exit_thickness_m'], p['entry_thickness_m']
    dev_fn, strain_fn = entry
    out = {'entry_flatness_stiffness_per_width_pa': k_e if strain_fn is not None else None,
           'entered_heredity_coefficient': w.get('heredity_coefficient'),
           'exit_crown_change_m': None, 'proportional_crown_m': None,
           'effective_heredity_coefficient': None}
    if strain_fn is not None and name == 'kernel':
        out['entry_flatness_form'] = ('pointwise form N_x\'*E_strip*e_in at the kernel level '
                                      '(not derived for the kernel: its entry span assumes a '
                                      'flat incoming strip)')
    if base is None or not _converged(base):
        out.update(status='NOT_EVALUATED_BASE_NOT_CONVERGED', sentence=BASE_FAILED_SENTENCE)
        return out
    st = stack.solve(k_fb, held=('centre_gauge', h), entry_deviation=dev_fn,
                     entry_strain=strain_fn, k_e=k_e if strain_fn is not None else 0.0)
    out['state_status'] = st['status']
    if not _converged(st):
        out.update(status='NOT_CONVERGED', sentence=(
            'The roll stack did not converge with the entry profile of the incoming strip ('
            + _solver_words(st) + '), so no crown change is given.'))
        return out
    out['state'] = _base_summary(stack, st)
    ch = _state_change(base, st, stack)
    out['change'] = ch
    c_in = entry_crown_m(st)
    prop = (h / big) * c_in
    out.update(entry_crown_25_mm_m=c_in, exit_crown_change_m=ch['crown_25_mm_m'],
               proportional_crown_m=prop)
    if abs(c_in) < NO_GAUGE_CHANGE_M:
        out['status'] = 'NO_ENTRY_CROWN'
        out['sentence'] = ('The incoming strip has no crown 25 mm from the edge, so no heredity '
                           'coefficient is formed'
                           + (f'; with its flatness the exit crown changes by '
                              f'{_um(ch["crown_25_mm_m"])}.' if strain_fn is not None else '.'))
        return out
    eta = ch['crown_25_mm_m'] / prop
    out.update(status='COMPUTED', effective_heredity_coefficient=eta)
    entered = w.get('heredity_coefficient')
    tail = ('' if entered is None else
            f' The entered heredity coefficient is {entered:.4g}.')
    out['sentence'] = (f'An entry crown of {_um(c_in)} changes the exit crown by '
                       f'{_um(ch["crown_25_mm_m"])} against {_um(prop)} for a strip that keeps '
                       f'its relative crown: effective heredity coefficient {eta:.4g} at this '
                       'level (1 keeps the relative crown, 0 imposes the roll gap).' + tail)
    return out


def _entry_tension_block(sp, included):
    if not included:
        return not_supplied('width_model.roll_stack.include_entry_tension_feedback is false')
    et, why = _entry_tension(sp)
    if et is None:
        return {'status': 'NOT_DEFINED', 'not_supplied': False, 'reason': why}
    return dict(et, status='COMPUTED', not_supplied=False, level=LEVEL_ENTRY_TENSION,
                note=('a third level beside the pointwise and the kernel level; the two '
                      'levels of the owner\'s decision are not replaced'))


# ============================================================================= couplings
def crown_rows(sec, crown, case, w):
    """``width.shape.crown`` keys from the stack (beside; nothing replaced)."""
    if not isinstance(sec, dict) or sec.get('status') != STATUS:
        reason = (sec or {}).get('reason') or (sec or {}).get('error') or \
            'width_model.roll_stack is null or absent'
        ns = (not_supplied(reason) if (sec or {}).get('not_supplied', True)
              else not_assessable(f'width.roll_stack is not available ({reason})'))
        return {'gap_crown_from_roll_stack': ns, 'heredity_with_roll_stack': dict(ns)}
    p = case['pass']
    h0, h1, width = p['entry_thickness_m'], p['exit_thickness_m'], p['width_m']
    gap = {}
    her = {}
    healthy = crown.get('healthy_thermal_crown_m') if isinstance(crown, dict) else None
    for name in LEVELS:
        lv = sec['levels'].get(name) or {}
        base = lv.get('base')
        if not isinstance(base, dict):
            gap[name] = {'status': lv.get('status'), 'reason': lv.get('reason')
                         or lv.get('error'), 'crown_25_mm_m': None, 'used': False}
            her[name] = dict(gap[name])
            continue
        c = base['crown_25_mm_m']
        gap[name] = {'status': 'COMPUTED', 'crown_25_mm_m': c, 'used': False,
                     'basis': 'the stack\'s exit crown with a flat entry strip (centre gauge '
                              'minus the gauge 25 mm from the edge, both rolls)'}
        if w['gap_crown_m'] is not None:
            if healthy is not None:
                gap[name]['difference_to_supplied_m'] = c - (w['gap_crown_m'] - 2 * healthy)
                gap[name]['difference_basis'] = ('stack crown minus (supplied gap crown - 2 x '
                                                 'healthy thermal crown), the existing gap-crown '
                                                 'rule')
            else:
                gap[name]['difference_to_supplied_m'] = None
                gap[name]['difference_status'] = 'NOT_DEFINED_NO_HEALTHY_THERMAL_CROWN'
        if w['entry_crown_m'] is None or w['heredity_coefficient'] is None:
            her[name] = {'status': 'NOT_SUPPLIED', 'reason': 'entry_crown_m and '
                         'heredity_coefficient are both needed'}
            continue
        hr = ss.crown_heredity(c, w['entry_crown_m'], h0, h1, w['heredity_coefficient'])
        cl = ss.classify_crown_change(w['entry_crown_m'], h0, hr['exit_crown_m'], h1, width)
        her[name] = {'status': 'EVALUATED', 'gap_crown_used_m': c, 'used': False,
                     'heredity': {k: hr[k] for k in ('exit_crown_m', 'proportional_crown_m',
                                                     'heredity_coefficient',
                                                     'relative_crown_change',
                                                     'relative_crown_change_i_units')},
                     'classification': {k: cl[k] for k in ('status', 'relative_crown_change',
                                                           'relative_crown_change_i_units')}}
    out = {'gap_crown_from_roll_stack': {'status': 'COMPUTED', 'levels': gap,
                                         'note': 'beside the supplied gap crown; the '
                                                 'heredity and classification above use the '
                                                 'supplied value only'},
           'heredity_with_roll_stack': {'status': 'COMPUTED', 'levels': her}}
    if any(full_length_applies(sec['levels'].get(n)) for n in LEVELS):
        # SPEC23 package 7: one crown per pass exists in the half model only; with a tilt or
        # wedge it is the symmetric reference (the full-length state gives a crown per edge)
        for blk in out.values():
            blk['model'] = 'half'
            blk['model_note'] = ('The crown here is from the symmetric half model, without '
                                 'the entered tilt, entry wedge or strip offset (one crown for '
                                 'both edges); the full-length state, the one that applies, '
                                 'gives the crown at each strip edge in the roll stack\'s '
                                 'full-length block.')
    return out


KISS_ONSET_BASIS = ('Whether the work rolls touch outside the strip depends on the ground '
                    'camber, the bending and the strip width, not on the gauge alone; the '
                    '50-200 um range above is a trade-source statement (P3 1.2). '
                    'width_model.roll_stack computes it for the entered mill.')


def roll_kiss_block(sec):
    """``foil_regime.roll_kiss``: per level kiss force, share, length and the three onsets."""
    if not isinstance(sec, dict) or sec.get('not_supplied', False) or sec.get('status') is None:
        return not_supplied('width_model.roll_stack is null or absent')
    if sec.get('status') != STATUS:
        return {'status': sec.get('status'), 'not_supplied': False,
                'reason': sec.get('reason') or sec.get('error')}
    out = {'status': STATUS, 'not_supplied': False, 'levels': {}}
    for name in LEVELS:
        lv = sec['levels'].get(name) or {}
        base = lv.get('base')
        if full_length_applies(lv):                                  # SPEC23 package 7
            out['levels'][name] = _roll_kiss_full(lv)
            continue
        if not isinstance(base, dict):
            out['levels'][name] = {'status': lv.get('status'),
                                   'reason': lv.get('reason') or lv.get('error')}
            continue
        on = lv.get('kiss_onset') or {}
        ks = lv.get('kiss_stiffness') or {}
        share = ks.get('load_share_to_strip')
        if share is not None:
            load_text = (f'At this level {100 * share:.3g} % of a 1 % load step reaches the strip '
                         'in the roll stack model; the rest goes into the roll kiss.'
                         if base['kiss_force_n'] > 0.0 else
                         f'At this level the work rolls do not touch outside the strip in the '
                         f'roll stack model, and {100 * share:.3g} % of a 1 % load step reaches '
                         'the strip.')
        else:
            load_text = ('At this level the share of a load step that reaches the strip was not '
                         'formed: ' + (ks.get('sentence') or 'the roll stack gave no value.'))
        out['levels'][name] = {
            'load_step_to_strip_sentence': load_text,
            'status': lv['status'], 'kiss_force_n': base['kiss_force_n'],
            'kiss_share_of_screw_load': base['kiss_share_of_screw_load'],
            'kiss_length_per_side_m': base['kiss_length_per_side_m'],
            'onsets': {k: _onset_row(on, k) for k in ONSET_KINDS}}
    out['transfer_sentence'] = (
        'With the roll stack the local transfer of a narrow roll stripe changes by a few per cent '
        '(2 to 3.5 % in the body of the strip, up to 5 % near the edge, at either level '
        '[computed, P3 finding 1 re-run in SPEC23 section 0]); the transfer itself stays the '
        'shape chain\'s.')
    return out


def full_length_applies(lv):
    """True when the full-length model is the one that applies to this level (a tilt, an entry
    wedge or an off-centre strip; SPEC23 package 7): its ``full_length`` block is supplied,
    whatever its status (computed, not converged, not assessable or failed)."""
    fl = (lv or {}).get('full_length')
    return isinstance(fl, dict) and not fl.get('not_supplied', True)


def operating_state(lv):
    """``(model, state, reason)`` of one level: the state the mill runs in. With the full-length
    model applying it is ``full_length.state`` when that converged, else ``('full_length', None,
    reason)``: the half model's base is NEVER used in its place (L2, L6). Otherwise the half
    model's ``base`` (``('half', None, reason)`` without one)."""
    lv = lv or {}
    if full_length_applies(lv):
        fl = lv['full_length']
        st = fl.get('state')
        if fl.get('status') == 'COMPUTED' and isinstance(st, dict) and \
                st.get('status') in rs.CONVERGED_STATUSES:
            return 'full_length', st, None
        if fl.get('status') == 'COMPUTED' and isinstance(st, dict):
            why = fl.get('state_sentence') or 'the full-length roll stack did not converge'
        else:
            why = (fl.get('reason') or fl.get('error') or
                   f'the full-length roll stack gave no state ({fl.get("status")})')
        return 'full_length', None, why
    base = lv.get('base')
    if isinstance(base, dict):
        return 'half', base, None
    return 'half', None, lv.get('reason') or lv.get('error')


HALF_MODEL_REFERENCE = ('from the symmetric half model, without the entered tilt, entry wedge or '
                        'strip offset (the full-length model forms no such value)')


def _first_upper(text):
    return text[:1].upper() + text[1:]


def _roll_kiss_full(lv):
    """One level of ``foil_regime.roll_kiss`` when the full-length model applies: the kiss of
    the full-length state (total and per side), never the half model's base in its place; the
    load-step share and the onsets exist in the half model only and are named as its symmetric
    reference (absent with an off-centre strip, where the half model is not formed)."""
    model, st, why = operating_state(lv)
    on = lv.get('kiss_onset') or {}
    ks = lv.get('kiss_stiffness') or {}
    share = ks.get('load_share_to_strip')
    row = {'status': lv.get('status'), 'model': model,
           'onsets': {k: _onset_row(on, k) for k in ONSET_KINDS},
           'half_model_reference': ('the load-step share and the onsets are '
                                    + HALF_MODEL_REFERENCE)}
    if st is None:
        row.update(state_status='NOT_FORMED', reason=why, kiss_force_n=None,
                   load_step_to_strip_sentence=(
                       'At this level the full-length roll stack gave no state, so no kiss is '
                       'given: ' + str(why).rstrip('.') + '.'))
        return row
    kiss = st['kiss_force_n']
    row.update(state_status=st['status'], kiss_force_n=kiss,
               kiss_force_near_side_n=st['kiss_force_near_side_n'],
               kiss_force_far_side_n=st['kiss_force_far_side_n'],
               kiss_share_of_screw_load=kiss / st['screw_load_n'],
               kiss_length_near_side_m=st['kiss_length_near_side_m'],
               kiss_length_far_side_m=st['kiss_length_far_side_m'])
    text = f'In the full-length state at this level {_kiss_words(st)}.'
    if share is not None:
        text += (f' In the symmetric half model, without the entered tilt, entry wedge or strip '
                 f'offset, {100 * share:.3g} % of a 1 % load step reaches the strip; the '
                 'full-length model forms no load-step share.')
    else:
        text += (' The share of a load step that reaches the strip is formed by the half model '
                 'only, and it was not formed here: '
                 + str(ks.get('sentence') or lv.get('reason')
                       or 'the roll stack gave no value').rstrip('.') + '.')
    row['load_step_to_strip_sentence'] = text
    return row


def mill_limit_rows(sec):
    """Per level: (bending for a flat low-order profile row inputs, the screw load of the state
    that applies) or the level's reason, for ``mill_limits``. The screw load is the full-length
    state's whenever the full-length model applies (total of both screws, and per side), never
    the half model's in its place; the bending for a flat low-order profile exists in the half
    model only and is marked as its symmetric reference then."""
    out = {}
    for name in LEVELS:
        lv = ((sec or {}).get('levels') or {}).get(name) or {}
        base = lv.get('base') if isinstance(lv.get('base'), dict) else None
        fl = lv.get('full_length')
        computed = isinstance(fl, dict) and fl.get('status') in FULL_STATUSES
        model, st, why = operating_state(lv)
        full = model == 'full_length'
        if full and st is not None:
            load_why = None
        elif full:
            load_why = ('the full-length roll stack applies (a tilt, an entry wedge or an '
                        'off-centre strip) and gave no state: ' + str(why).rstrip('.')
                        + '; the half model\'s screw load is not used in its place')
        elif base is not None and base.get('status') not in rs.CONVERGED_STATUSES:
            # an unconverged base is never checked against a limit (L2, L12)
            load_why = (f'the roll model did not converge for this level '
                        f'({_solver_words(base)}), '
                        'so its screw load is not checked')
        else:
            load_why = lv.get('reason') or lv.get('error')
        half_ok = base is not None and base.get('status') in rs.CONVERGED_STATUSES
        out[name] = {'status': lv.get('status'), 'reason': lv.get('reason') or lv.get('error'),
                     'bending': lv.get('bending_for_flat_low_order'),
                     'bending_model': 'half',
                     'full_length_applies': full,
                     # the operating state's total screw load (both screws); per side with the
                     # full-length model (SPEC23 package 7: the two screws differ with a tilt)
                     'screw_load_model': model,
                     'screw_load_n': ((None if st is None else st['screw_load_n']) if full
                                      else (base['screw_load_n'] if half_ok else None)),
                     'screw_load_near_side_n': st['screw_load_near_side_n'] if full and st
                     else None,
                     'screw_load_far_side_n': st['screw_load_far_side_n'] if full and st
                     else None,
                     'screw_load_reason': load_why,
                     'base_status': None if base is None else base['status'],
                     # SPEC23 package 7: the tilt for a level strip of the full-length model
                     'tilt': fl.get('tilt_for_level_strip') if computed else None,
                     'full_length_status': (fl or {}).get('status') if isinstance(fl, dict)
                     else None,
                     'full_length_reason': ((fl or {}).get('reason') or (fl or {}).get('error'))
                     if isinstance(fl, dict) else None}
    return out


# ============================================================================= package 4: loop
# SPEC23 package 4: the bender as a computed actuator of the spray loop (opt-in,
# width_model.flatness_control.bending_from_roll_stack). One level must drive the controller:
# both levels are computed and shown, but the loop's spray readings use the pointwise transfer,
# so the pointwise bending influence drives it and the kernel level's is reported beside it.
LOOP_BENDING_LEVEL = 'pointwise'         # [D, SPEC23: analyst choice; open point O4]
FLAG_LINEARISED = 'BENDING_INFLUENCE_LINEARISED_AT_BASE_STATE'
FLAG_KISS_IN_RANGE = 'KISS_CHANGES_WITHIN_BENDING_RANGE'
LOOP_FLAGS = (FLAG_LINEARISED, FLAG_KISS_IN_RANGE,
              'BENDING_RESULT_INDICATIVE_ROLL_CONTACT_CHANGED')
LOOP_LEVEL_CHOICE = (
    'One level must drive the controller: the loop\'s spray readings use the pointwise '
    'transfer, so the pointwise bending influence is the actuator [D, SPEC23: analyst choice; '
    'open point O4]; the kernel level\'s influence is shown beside it and not used.')
LOOP_FRAME = ('bending per chock (N), positive opens the gap at the barrel ends (the roll '
              'stack\'s convention); the setting is the change from the bending in use, and the '
              'influence is the change of the shapemeter readings per N per chock')
LOOP_INFLUENCE_BASIS = (
    'width.roll_stack.levels.<level>.bending_influence.per_kn_per_chock.zone_i_units divided by '
    '1000 (per N per chock), passed through the loop\'s shapemeter operator (roll-mean removal '
    'and neighbour spreading of band_sensors.readings, the zone coverage of the loop); zones '
    'off the strip read zero. A tangent at the base state from one re-solved state at +10 kN '
    'per chock [D, SPEC23: analyst choice, step size].')
LOOP_SETTING_CONVENTION = (
    'step 2 of the control law subtracts setting x influence from the zone error, so the '
    'controller\'s setting is minus the bending change; the controller\'s limits are the bending '
    'range mirrored about the bending in use, and every bending reported here is the change '
    '(or the bending itself), not the controller\'s setting')
# [D, SPEC23: analyst choice] relative miss of the tangent against the re-solved stack at the
# loop's end bending above which the bending result is called indicative (no source gives one;
# a tenth of the largest zone change, the coordinator's default)
BENDING_TANGENT_MISS_FRACTION = 0.10      # [D, SPEC23: analyst choice]
FLAG_TANGENT_MISS = 'BENDING_RESULT_INDICATIVE_ROLL_CONTACT_CHANGED'
LOOP_HALF_MODEL_NOTE = (
    'The bender\'s effect is taken from the symmetric half model: the entered tilt and entry '
    'wedge are not in it (the full-length model forms no bending influence, and the loop has no '
    'tilt actuator, open point O4); with an off-centre strip the half model is not formed and '
    'the loop runs without the bender.')
LOW_ORDER_WITH_BENDING = ('The bender takes this part as far as its range allows; the tilt is '
                          'not modelled.')


def _level_influence(sec, name, to_readings):
    """(per-N influence through the shapemeter operator, the level's influence block, reason):
    the vector is None with a plain reason when the level gives none."""
    lv = ((sec or {}).get('levels') or {}).get(name) or {}
    bi = lv.get('bending_influence')
    if not isinstance(bi, dict):
        return None, None, (f'the {name} level of the roll stack is not available ('
                            + str(lv.get('reason') or lv.get('error') or lv.get('status')
                                  or 'not computed') + ')')
    pk = bi.get('per_kn_per_chock')
    if bi.get('status') not in ('COMPUTED', 'OPEN_GAP', 'KISS_SET_CHANGED_WITHIN_STEP') or \
            not isinstance(pk, dict):
        return None, bi, (bi.get('sentence') or f'the {name} level gave no bending influence')
    zones = pk.get('zone_i_units')
    if zones is None:
        return None, bi, ('the roll stack gave no zone readings (no measurement.shapemeter in '
                          'the stack)')
    means = [None if v is None else v / 1e3 for v in zones]
    r = to_readings(means)
    if r is None:
        return None, bi, ('the roll stack\'s zones do not match the loop\'s shapemeter zones')
    return [0.0 if v is None else v for v in r], bi, None


def loop_bending(sec, bending_range, to_readings, weights):
    """The bending actuator of the spray loop (SPEC23 package 4). ``sec``: ``width.roll_stack``;
    ``bending_range``: ``mill_limits.bending_force_range_n_per_chock`` (N per chock);
    ``to_readings(zone_means)``: the loop's shapemeter operator on zone means per N per chock
    (None when the zone count does not match); ``weights``: the loop's zone weights.

    Returns ``(actuator or None, block)``. The actuator is ``{'name': 'bending',
    'influence_i_units_per_unit' (per N per chock), 'minimum', 'maximum'}`` about the bending in
    use; it is None (the loop runs without it, unchanged) when the pointwise influence is not
    available or has no authority over the weighted zones: never a singular fit (L1)."""
    lo, hi = float(bending_range[0]), float(bending_range[1])
    j0 = float((sec or {}).get('bending_in_use_n_per_chock') or 0.0)
    block = {'status': None, 'level_driving_the_controller': LOOP_BENDING_LEVEL,
             'level_choice': LOOP_LEVEL_CHOICE, 'frame': LOOP_FRAME,
             'influence_basis': LOOP_INFLUENCE_BASIS,
             'bending_in_use_n_per_chock': j0, 'bending_range_n_per_chock': [lo, hi],
             'range_source': 'mill_limits.bending_force_range_n_per_chock',
             'minimum_n_per_chock': lo - j0, 'maximum_n_per_chock': hi - j0, 'flags': []}
    if not isinstance(sec, dict) or sec.get('status') != STATUS:
        why = ((sec or {}).get('reason') or (sec or {}).get('error')
               or 'width_model.roll_stack is null or absent')
        block.update(status='NOT_ASSESSABLE', influence_i_units_per_n_per_chock=None,
                     sentence=('The loop ran without the bender: width.roll_stack is not '
                               f'available ({why}).'))
        return None, block
    if any(full_length_applies(lv) for lv in (sec.get('levels') or {}).values()):
        # SPEC23 package 7: the bending influence exists in the half model only; with the
        # full-length model applying it is the symmetric reference, and says so
        block['influence_model'] = 'half'
        block['influence_model_note'] = LOOP_HALF_MODEL_NOTE
    infl, bi, reason = _level_influence(sec, LOOP_BENDING_LEVEL, to_readings)
    kinfl, kbi, kreason = _level_influence(sec, 'kernel', to_readings)
    block['other_level'] = {
        'level': 'kernel', 'used': False,
        'influence_i_units_per_n_per_chock': kinfl,
        'influence_status': (kbi or {}).get('status'),
        'reason': kreason,
        'note': 'what the kernel level\'s influence would have been; not used by the loop'}
    block['stack_influence_status'] = (bi or {}).get('status')
    block['influence_i_units_per_n_per_chock'] = infl
    if infl is None:
        block.update(status='NOT_ASSESSABLE',
                     sentence=f'The loop ran without the bender: {reason}')
        return None, block
    if kinfl is not None:
        num_ = math.fsum(w * a * b for w, a, b in zip(weights, infl, kinfl))
        den_ = math.fsum(w * a * a for w, a in zip(weights, infl))
        block['other_level']['weighted_ratio_to_used'] = num_ / den_ if den_ > 0 else None
    if not any(w > 0 and v != 0.0 for w, v in zip(weights, infl)):
        block.update(status='NO_AUTHORITY',
                     sentence=('The loop ran without the bender: in the roll stack the bending '
                               'does not change any shapemeter zone over the strip, so it has no '
                               'authority here.'))
        return None, block
    flags = [FLAG_LINEARISED]
    lv = sec['levels'][LOOP_BENDING_LEVEL]
    onset = (lv.get('kiss_onset') or {}).get('bending') or {}
    block['kiss_onset_bending'] = {k: onset.get(k) for k in ('status', 'value', 'unit',
                                                            'rolls_touch', 'sentence')}
    if onset.get('status') == 'FOUND' and lo <= onset['value'] <= hi:
        flags.append(FLAG_KISS_IN_RANGE)
        block['kiss_onset_sentence'] = (
            f'The work rolls start or stop touching outside the strip at a bending of '
            f'{_kN(onset["value"])} per chock, inside the bending range: there the bending '
            'influence changes, and the loop\'s tangent is not valid across it.')
    block.update(status='ACTUATOR_ON', flags=flags,
                 linearisation=('the influence is the tangent at the base state (the case '
                                'pass with the bending in use); it is not updated as the '
                                'bending moves'))
    # frame of the reused interface (L7): step 2 of the law subtracts setting x influence from
    # the error (flatness_control.fit_supplied_actuators), so its setting is MINUS the bending
    # change that has the influence; the limits are mirrored and the result reports the change
    act = {'name': 'bending', 'influence_i_units_per_unit': list(infl),
           'minimum': -(hi - j0), 'maximum': -(lo - j0)}
    block['controller_setting_convention'] = LOOP_SETTING_CONVENTION
    return act, block


def resolve_bending(case, w, sp, steady, wc, bite, delta_n_per_chock,
                    level=LOOP_BENDING_LEVEL):
    """The stack of the case pass re-solved at the bending in use plus ``delta_n_per_chock``
    (per chock) under the held quantity of ``section``, against its base state: the change of
    the zone means (I-units, None off the strip) and the kiss force at both states. For the
    loop's tangent check (SPEC23 package 4); A4: a re-solved state, never a linear step."""
    ctx, why = _setup(case, w, sp, steady, bite)
    if ctx is None:
        return {'status': 'NOT_AVAILABLE', 'reason': why.get('reason')}
    k_fb, reason = _levels_k(sp, wc)[level]
    if k_fb is None:
        return {'status': 'NOT_AVAILABLE', 'reason': reason}
    stack, h_ref = ctx['stack'], case['pass']['exit_thickness_m']
    if stack.edges is None:
        return {'status': 'NOT_AVAILABLE', 'reason': 'no measurement.shapemeter'}
    base = stack.solve(k_fb, held=('centre_gauge', h_ref))
    if not _converged(base):
        return {'status': 'NOT_CONVERGED', 'reason': 'the roll stack did not converge at the '
                                                     'case pass (' + _solver_words(base) + ')'}
    held = _held_for_moves(ctx['held_kind'], base, stack, h_ref)
    end = stack.solve(k_fb, held=held, bend=base['bending_n_per_chock'] + delta_n_per_chock,
                      start=base)
    if not _converged(end):
        return {'status': 'NOT_CONVERGED', 'reason': 'the roll stack did not converge at the '
                                                     'end bending (' + _solver_words(end) + ')'}
    zb = rs.zone_readings(base, stack.edges, stack.xi)
    ze = rs.zone_readings(end, stack.edges, stack.xi)
    return {'status': 'COMPUTED', 'level': level, 'held': held[0],
            'delta_n_per_chock': delta_n_per_chock,
            'zone_change_means': [None if (a['i_units'] is None or b['i_units'] is None)
                                  else b['i_units'] - a['i_units'] for a, b in zip(zb, ze)],
            'kiss_force_start_n': base['kiss_force_n'], 'kiss_force_end_n': end['kiss_force_n'],
            'kiss_length_per_side_start_m': base['kiss_length_per_side_m'],
            'kiss_length_per_side_end_m': end['kiss_length_per_side_m']}


def tangent_check(resolved, influence, delta_n_per_chock, to_readings, weights, basis):
    """``bending.tangent_check``: the loop's linear prediction ``delta x influence`` against the
    re-solved stack (``resolve_bending``) at the loop's end bending, both through the loop's
    shapemeter operator. ``miss`` = largest |predicted - re-solved| over the weighted zones over
    the largest |re-solved|; above ``BENDING_TANGENT_MISS_FRACTION`` the flag
    ``BENDING_RESULT_INDICATIVE_ROLL_CONTACT_CHANGED`` is set."""
    out = {'threshold_fraction': BENDING_TANGENT_MISS_FRACTION,
           'threshold_basis': '[D, SPEC23: analyst choice] a tenth of the largest zone change',
           'bending_change_n_per_chock': delta_n_per_chock, 'flags': []}
    if resolved is None:
        out.update(status='NOT_EVALUATED', sentence=(
            'The bender\'s straight-line effect was not checked against the recomputed roll '
            'stack (no stack solver was passed to the loop).'))
        return out
    if resolved.get('status') != 'COMPUTED':
        out.update(status=resolved.get('status') or 'NOT_AVAILABLE', sentence=(
            'The bender\'s straight-line effect could not be checked against the recomputed roll '
            'stack: ' + str(resolved.get('reason') or 'no state') + '.'))
        return out
    act = to_readings(resolved['zone_change_means'])
    act = [0.0 if v is None else v for v in act]
    pred = [a * delta_n_per_chock for a in influence]
    on = [j for j, wt in enumerate(weights) if wt > 0]
    big = max((abs(act[j]) for j in on), default=0.0)
    out.update({'predicted_zone_change_i_units': pred, 're_solved_zone_change_i_units': act,
                'kiss_force_start_n': resolved['kiss_force_start_n'],
                'kiss_force_end_n': resolved['kiss_force_end_n'],
                'kiss_length_per_side_start_m': resolved['kiss_length_per_side_start_m'],
                'kiss_length_per_side_end_m': resolved['kiss_length_per_side_end_m'],
                'held': resolved['held']})
    if len(basis) > 2:
        out['predicted_order2_change_i_units'] = remove_low_order(pred, basis, weights)[1][2]
        out['re_solved_order2_change_i_units'] = remove_low_order(act, basis, weights)[1][2]
    kiss = (f'the kiss force goes from {_kN(resolved["kiss_force_start_n"])} to '
            f'{_kN(resolved["kiss_force_end_n"])}')
    if delta_n_per_chock == 0.0 or big == 0.0:
        out.update(status='NO_BENDING_CHANGE', miss_fraction=0.0, sentence=(
            'The loop ends at the bending in use, so the straight-line effect of the bender is '
            'exact there.'))
        return out
    miss = max(abs(pred[j] - act[j]) for j in on) / big
    out['miss_fraction'] = miss
    words = (f'At the bending the loop ends at ({_kN(delta_n_per_chock)} per chock from the '
             f'bending in use) the bender\'s straight-line effect misses the recomputed roll '
             f'stack by {100 * miss:.3g} % of the largest zone change; {kiss}.')
    if miss > BENDING_TANGENT_MISS_FRACTION:
        out.update(status='ABOVE_THRESHOLD', flags=[FLAG_TANGENT_MISS], sentence=(
            words + ' The bending result is indicative: the roll contact changed along the '
                    'way, and the loop used the bender\'s effect at the start.'))
    else:
        out.update(status='WITHIN_THRESHOLD', sentence=(
            words + f' That is within the {100 * BENDING_TANGENT_MISS_FRACTION:.3g} % this tool '
                    'accepts for the straight-line effect.'))
    return out


def sentences(sec):
    """Every sentence of the section a plant reader may see (for the L2 tests)."""
    out = [sec.get('used_by_the_evidence'), sec.get('transfer_note'),
           sec.get('how_to_read_the_levels'), sec.get('reason')]
    for lv in (sec.get('levels') or {}).values():
        out.append(lv.get('reason'))
        for k in ('kiss_stiffness', 'bending_influence', 'bending_for_flat_low_order'):
            out.append((lv.get(k) or {}).get('sentence'))
        on = lv.get('kiss_onset') or {}
        for k in ONSET_KINDS:
            out.append((on.get(k) or {}).get('sentence'))
        we = lv.get('with_entry_profile') or {}
        out += [we.get('sentence'), we.get('reason')]
        out += full_length_sentences(lv.get('full_length'))
        out += edge_sentences(lv.get('edge_tension'))
        out += edge_sentences((lv.get('full_length') or {}).get('edge_tension'))
    out += list(sec.get('limitations') or [])
    return [s for s in out if s]


# ============================================================================= package 7: full
# SPEC23 package 7: tilt, entry wedge and an off-centre strip need the full-length model
# (``roll_stack.solve_full_stack``); it runs only when one of them is entered, otherwise the half
# model applies and ``levels.<level>.full_length`` is not supplied. Frames (L7): mill coordinate
# ``x = z - L/2`` (``z`` the barrel coordinate of the width model); NEAR side ``x < 0`` (the barrel
# end ``z = 0``), FAR side ``x > 0``; the tool does not know which side is the drive side. The
# screw position difference (tilt) is ``S_far - S_near`` of the upper roll pair (the model's
# screw positions; the lower pair mirrors, so the roll gap at the bearing centres opens by the
# difference at the far side and closes by it at the near side), counted from the base state
# (gauge at the strip centre at the case exit gauge with equal screw loads per side); positive
# opens the gap at the far end. Screw loads are per side (backup chock); their sum is the screw
# load. The entry wedge is the entry thickness at the far strip edge minus the near edge, linear
# across the strip, through the entry-deviation path of package 6.
TILT_INPUT_LIMIT_M = 5e-4                # SPEC23 package 7: input range of the tilt
ENTRY_WEDGE_FRACTION = 0.2               # SPEC23 package 7: |wedge| <= 0.2*H (input range)
SIDE_STIFFNESS_SHARE = 0.5               # [D, SPEC23: analyst choice] k_side = K_h/2 per side
TILT_STEP_M = 10e-6                      # [D, SPEC23: analyst choice, step size] tilt influence
TILT_SEARCH_RANGE_M = (-200e-6, 200e-6)  # [D, SPEC23: analyst choice] default tilt search range
# the bracket width of the tilt search: the onset camber tolerance of package 3 reused (a roll
# position on the same micron scale; the brief gives none for the tilt) [D, SPEC23: analyst choice]
TILT_SEARCH_TOLERANCE_M = ONSET_CAMBER_TOLERANCE_M
FLAG_FULL = 'ROLL_STACK_FULL_LENGTH'
FLAG_TILT_OUTSIDE = 'TILT_FOR_LEVEL_STRIP_OUTSIDE_TILT_RANGE'
FLAG_ONE_SIDE = 'KISS_ON_ONE_SIDE_ONLY'
TOP_FLAGS = TOP_FLAGS + (FLAG_FULL, FLAG_TILT_OUTSIDE, FLAG_ONE_SIDE)
FULL_STATUSES = ('COMPUTED', 'BASE_NOT_CONVERGED')
TILT_INFLUENCE_STATUSES = ('COMPUTED', 'KISS_SET_CHANGED_WITHIN_STEP', 'NOT_CONVERGED',
                           'NOT_EVALUATED_STATE_NOT_CONVERGED')
TILT_STATUSES = ('FOUND', 'BEYOND_MAXIMUM_TILT', 'BEYOND_MINIMUM_TILT', 'NOT_FOUND_IN_RANGE',
                 'NOT_CONVERGED', 'NOT_EVALUATED_BASE_NOT_CONVERGED')
OFF_CENTRE_REASON = ('the strip is off the mill centre, so the half model (kiss stiffness, '
                     'bending influence and search, kiss onsets, heredity) does not apply; the '
                     'full-length state is in full_length')
ONE_SIDED_WORDS = ('the header cools one side of the strip more (its healthy roll growth differs '
                   'from its mirror about the strip centre by more than 0.01 µm), so the roll '
                   'stack is solved over the full barrel length')
HALF_MODEL_APPLIES = ('no tilt, no entry wedge and the strip on the mill centre: the half model '
                      'applies (the full-length model gives the same state)')
FULL_FRAME = (
    'mill coordinate x from the mill centre (x = z - L/2); near side x < 0 (barrel end z = 0), '
    'far side x > 0 (the tool does not know which is the drive side); screw position '
    'difference = S_far - S_near of the upper roll pair (the lower pair mirrors it: the roll gap '
    'at the bearing centres opens by the difference at the far side and closes by it at the '
    'near side), counted from the base state (equal screw loads per side at the case exit '
    'gauge at the strip centre), positive opens the gap at the far end; screw loads per side '
    '(backup chock), their sum is the screw load; entry wedge = entry thickness at the far '
    'strip edge minus the near edge')
FULL_BASIS = (
    'Full-length model (roll_stack.solve_full_stack): translation and rotation per roll, force '
    'and moment balance per roll, the cantilever influence from the mill centre for the loads '
    'on the same side [derived in SPEC23 package 7].',
    'Base state: gauge at the strip centre held at the case exit gauge, equal screw loads per '
    'side; then the tilt and the entry wedge applied with the base state\'s screw positions '
    'held (a tilt is a change of the screw positions), housing stiffness per side K_h/2 [D, '
    'SPEC23: analyst choice].',
    'Cambers over the whole barrel: the healthy-header steady radius growth as computed (it '
    'moves with the strip; not made symmetric) plus the ground camber as entered.',
    'Tilt influence from a re-solved state at +10 um of screw position difference [D, SPEC23: '
    'analyst choice, step size]; tilt for a level strip: Illinois on full warm-started solves '
    'over the entered tilt range or -200 to +200 um [D, SPEC23: analyst choice], bracket '
    'verified first, stop at |order-1| <= 0.01 I-units or a bracket below 1e-9 m.')
FULL_LIMITATIONS = (
    'Top and bottom roll pairs alike (pass-line symmetry; open point O11); no roll shifting or '
    'crossing.',
    'The flatness loop has no tilt actuator (open point O4).',
    'The zero of the tilt is the base state (equal screw loads), not a mill\'s levelling.')


def _camber_fn_full(spec, half_length_m, w):
    """``x -> radius deviation`` over the whole barrel (mill coordinate): the entered parabolic
    and profile forms are symmetric about the mill centre; the roll ground profile is read as
    measured (not made symmetric)."""
    if spec is None or spec['form'] != 'roll_ground_profile':
        return _camber_fn(spec, half_length_m, w)
    rp = w['roll_ground_profile']
    zs, ds = rp['positions_m'], rp['radius_deviation_m']
    c = w['roll']['barrel_length_m'] / 2
    return lambda x: _interp(zs, ds, c + x)


class _FullStack:
    """The full-length stack of the case pass (one geometry, law, layout, camber set, strip
    centre, tilt and wedge); its solves are counted in the half stack's statuses."""

    def __init__(self, ctx, case, w):
        rsi = ctx['rsi']
        self.half = ctx['stack']
        self.geom, self.law, self.nm = ctx['geom'], ctx['law'], ctx['nm']
        self.offset = ctx['offset_m']
        self.tilt = rsi.get('screw_position_difference_m') or 0.0
        self.wedge = rsi.get('entry_wedge_m') or 0.0
        # SPEC30 package 7: a one-sided header (healthy growth off its mirror by more than
        # ONE_SIDED_GROWTH_M on the strip) switches the full-length model on too
        # (not read with a strip off centre: its growth is one-sided about the strip centre
        # whatever the header, and the full-length model applies already)
        self.mirror = (mirror_difference(ctx['steady']) if rsi['include_thermal_camber']
                       and self.offset == 0.0 and isinstance(ctx.get('steady'), dict)
                       else (0.0, None))
        self.one_sided = self.mirror[0] > ONE_SIDED_GROWTH_M
        self.applies = (self.offset != 0.0 or self.tilt != 0.0 or self.wedge != 0.0
                        or self.one_sided)
        self.k_side = SIDE_STIFFNESS_SHARE * case['stand']['housing_stiffness_n_m']
        self.bend = rsi['bending_n_per_chock']
        lw = ctx['lw']
        fns = [_camber_fn_full(rsi['work_roll_ground_camber'], lw / 2, w)]
        if rsi['include_thermal_camber']:
            st = ctx['steady']
            zs, gs = st['z_m'], st['healthy_radius_growth_m']
            c = w['roll']['barrel_length_m'] / 2
            fns.append(lambda x: _interp(zs, gs, c + x))
        self.work = _sum_fns(fns)
        self.backup = ctx['backup']
        dev, strain = ctx['entry']
        xc, b = self.offset, self.law.width_m
        self.dev = None if dev is None else (lambda x: dev(abs(x - xc)))
        self.strain = None if strain is None else (lambda x: strain(abs(x - xc)))
        wedge = self.wedge
        self.dev_wedge = self.dev if wedge == 0.0 else _sum_fns(
            [self.dev, lambda x: wedge * (x - xc) / b])
        self.xi, self.edges = self.half.xi, self.half.edges
        self.edge_ctx = None          # SPEC23 package 8: set by section (edge_context)

    def reasons(self):
        """Why the full-length model applies (SPEC30 package 7): 'tilt', 'wedge',
        'off_centre', 'one_sided_header'."""
        return ([k for k, on in (('tilt', self.tilt != 0.0), ('wedge', self.wedge != 0.0),
                                 ('off_centre', self.offset != 0.0),
                                 ('one_sided_header', self.one_sided)) if on])

    def inputs_block(self):
        out = {'model_used': 'full_length' if self.applies else 'half',
               'strip_centre_offset_m': self.offset,
               'screw_position_difference_m': self.tilt, 'entry_wedge_m': self.wedge,
               'side_stiffness_n_m': self.k_side, 'frame': FULL_FRAME,
               'reason': None if self.applies else HALF_MODEL_APPLIES}
        if self.applies:            # SPEC30 package 7 (added keys, the full-length model only)
            out['reason_full_length'] = self.reasons()
            if self.one_sided:
                out['one_sided_header'] = {
                    'largest_mirror_difference_m': float(f'{self.mirror[0]:.5g}'),
                    'at_m': self.mirror[1], 'threshold_m': ONE_SIDED_GROWTH_M,
                    'sentence': ONE_SIDED_WORDS}
        return out

    def solve(self, k_fb, k_e, *, held, wedge=True, start=None):
        r = rs.solve_full_stack(
            self.geom, self.law, strip_centre_m=self.offset, feedback_stiffness_per_width_pa=k_fb,
            bending_n_per_chock=self.bend, work_roll_camber=self.work,
            backup_roll_camber=self.backup, held=held,
            entry_deviation_m=self.dev_wedge if wedge else self.dev, start=start,
            numerics=self.nm, entry_strain=self.strain,
            entry_strain_stiffness_per_width_pa=k_e if self.strain is not None else 0.0)
        self.half.solves += 1
        self.half.statuses.append(r['status'])
        return r

    def tilted(self, k_fb, k_e, s0, d, start):
        """The state at a screw position difference ``d`` from the base (positions held)."""
        return self.solve(k_fb, k_e, held=('screw_position', ((s0[0] - d / 2.0, s0[1] + d / 2.0),
                                                              self.k_side)), start=start)

    def readings(self, state):
        """Zone readings (no mirror) or None, slice I-units and the low-order coefficients of
        the zone readings (or of the slice profile, weighted by slice width)."""
        iu = rs.i_units(state, self.xi)
        if self.edges is not None:
            zr = rs.full_zone_readings(state, self.edges, self.xi)
            cent = [(z['zone_lo_m'] + z['zone_hi_m']) / 2 for z in zr]
            wts = [z['covered_width_m'] / (z['zone_hi_m'] - z['zone_lo_m']) for z in zr]
            vals = [z['i_units'] if z['status'] == 'ON_STRIP' else 0.0 for z in zr]
            kind = 'zone_readings'
        else:
            zr = None
            mw = math.fsum(iu['weights']) / len(iu['weights'])
            cent, wts, vals = list(iu['x_m']), [v / mw for v in iu['weights']], list(
                iu['i_units'])
            kind = 'slices_width_weighted'
        bas = low_order_basis(cent, wts, LOW_ORDER)
        if len(bas) < 2:
            raise ValueError('the shapemeter covers fewer than two zones on the strip, so the '
                             'order-1 (tilt) part of the flatness is not defined')
        coef = [math.fsum(w_ * v * b for w_, v, b in zip(wts, vals, bk)) for bk in bas]
        return zr, iu, {'basis': kind, 'order': LOW_ORDER, 'coefficients_i_units': coef,
                        'order1_sign': 'positive: longer fibres toward the far side'}

    def c1(self, state):
        return self.readings(state)[2]['coefficients_i_units'][1]


def _full_stack(ctx, case, w):
    return _FullStack(ctx, case, w)


def _gauge_or_none(state, x):
    try:
        return rs.full_gauge_at(state, x)
    except ValueError:
        return None


def full_summary(fs, state):
    """The readings of one full-length state (gauges by position, both sides)."""
    lo, hi = state['strip_edges_m']
    hc = state['centre_gauge_m']
    zr, iu, low = fs.readings(state)
    s_all, it_s, it_k = [], iter(state['strip_line_load_n_m']), iter(state['kiss_line_load_n_m'])
    for f in state['strip']:
        s_all.append(next(it_s) if f else next(it_k))
    wide = state['strip_width_m'] > 2 * rs.EDGE_DROP_FAR_M
    gat = (lambda x: rs.full_gauge_at(state, x))
    s_near, s_far = rs.full_screw_positions(state, fs.k_side)
    return {
        'status': state['status'], 'range_status': state['range_status'],
        'iterations': state['iterations'], 'residual': state['residual'],
        'held': state['held'], 'screw_load_n': state['screw_load_n'],
        'screw_load_near_side_n': state['screw_load_near_side_n'],
        'screw_load_far_side_n': state['screw_load_far_side_n'],
        'screw_position_near_m': s_near, 'screw_position_far_m': s_far,
        'screw_position_difference_absolute_m': s_far - s_near,
        'strip_force_n': state['strip_force_n'], 'kiss_force_n': state['kiss_force_n'],
        'kiss_force_near_side_n': state['kiss_force_near_side_n'],
        'kiss_force_far_side_n': state['kiss_force_far_side_n'],
        'kiss_length_near_side_m': state['kiss_length_near_side_m'],
        'kiss_length_far_side_m': state['kiss_length_far_side_m'],
        'centre_gauge_m': hc, 'mean_gauge_m': state['mean_gauge_m'],
        'exit_wedge_m': state['exit_wedge_m'],
        'crown_25_mm_near_m': hc - gat(lo + rs.CROWN_EDGE_DISTANCE_M),
        'crown_25_mm_far_m': hc - gat(hi - rs.CROWN_EDGE_DISTANCE_M),
        'edge_drop_near_m': (gat(lo + rs.EDGE_DROP_FAR_M) - gat(lo + rs.EDGE_DROP_NEAR_M)
                             if wide else None),
        'edge_drop_far_m': (gat(hi - rs.EDGE_DROP_FAR_M) - gat(hi - rs.EDGE_DROP_NEAR_M)
                            if wide else None),
        'edge_drop_status': 'COMPUTED' if wide else 'NOT_DEFINED_STRIP_NARROWER_THAN_230_MM',
        'work_roll_rotation_rad': state['theta_w_rad'], 'rigid_body': state['rigid_body'],
        'profile': {'x_m': _thin(state['x_m']), 'dx_m': _thin(state['dx_m']),
                    'on_strip': _thin(state['strip']),
                    'exit_gauge_m': _thin(state['exit_gauge_m']),
                    'gap_side_line_load_n_m': _thin(s_all),
                    'backup_line_load_n_m': _thin(state['backup_line_load_n_m']),
                    'kiss_contact': _thin(state['contact']['kiss']),
                    'note': 'mill coordinate; gauge at slice centres (outside the strip: the '
                            'roll-surface gap)'},
        'i_units': {'x_m': _thin(iu['x_m']), 'i_units': _thin(iu['i_units'])},
        'edge_slice_i_units_near': iu['i_units'][0], 'edge_slice_i_units_far': iu['i_units'][-1],
        'zone_readings': (zr if zr is not None else
                          not_supplied('no measurement.shapemeter: the low-order part uses the '
                                       'slice profile, weighted by slice width')),
        'low_order': low, 'solver_flags': list(state['flags'])}


def full_change(fs, a, b):
    """Change b - a of the readings of two full-length states (ONE helper, L8)."""
    za, ia, la = fs.readings(a)
    zb, ib, lb = fs.readings(b)
    zones = None
    if za is not None:
        zones = [None if (p['status'] != 'ON_STRIP' or q['status'] != 'ON_STRIP')
                 else q['i_units'] - p['i_units'] for p, q in zip(za, zb)]
    out = {'slice_i_units': [v - u for u, v in zip(ia['i_units'], ib['i_units'])],
           'zone_i_units': zones,
           'low_order_i_units': [v - u for u, v in zip(la['coefficients_i_units'],
                                                       lb['coefficients_i_units'])]}
    for k in ('kiss_force_near_side_n', 'kiss_force_far_side_n', 'kiss_force_n',
              'screw_load_near_side_n', 'screw_load_far_side_n', 'screw_load_n',
              'exit_wedge_m', 'centre_gauge_m', 'mean_gauge_m', 'strip_force_n'):
        out[k] = b[k] - a[k]
    return out


def _kiss_sides(state):
    n, f = state['kiss_force_near_side_n'], state['kiss_force_far_side_n']
    return n > 0.0, f > 0.0


def _kiss_words(state):
    n, f = _kiss_sides(state)
    if n and f:
        return (f'the work rolls touch on both sides of the strip '
                f'({_kN(state["kiss_force_near_side_n"])} near, '
                f'{_kN(state["kiss_force_far_side_n"])} far)')
    if n or f:
        side, v = (('near', state['kiss_force_near_side_n']) if n else
                   ('far', state['kiss_force_far_side_n']))
        return f'the work rolls touch on the {side} side of the strip only ({_kN(v)})'
    return 'the work rolls do not touch outside the strip'


def tilt_influence(fs, k_fb, k_e, s0, d0, state):
    """Influence per um of screw position difference from a re-solved state at ``d0 +
    TILT_STEP_M`` with the screw positions held (A4: never one linear step)."""
    out = {'step_m': TILT_STEP_M, 'held': 'screw_position'}
    if not _converged(state):
        out.update(status='NOT_EVALUATED_STATE_NOT_CONVERGED',
                   sentence='Not formed: the roll stack did not converge with the entered tilt.')
        return out
    other = fs.tilted(k_fb, k_e, s0, d0 + TILT_STEP_M, state)
    out['step_state_status'] = other['status']
    if not _converged(other):
        out.update(status='NOT_CONVERGED', sentence=(
            f'The roll stack did not converge with {_um(TILT_STEP_M)} more screw position '
            f'difference ({_solver_words(other)}), so no tilt influence is given.'))
        return out
    ch = full_change(fs, state, other)
    scale = 1.0 / (TILT_STEP_M * 1e6)

    def per(v):
        return None if v is None else v * scale
    pu = {'slice_i_units': [per(v) for v in ch['slice_i_units']],
          'zone_i_units': None if ch['zone_i_units'] is None else [per(v) for v in
                                                                   ch['zone_i_units']],
          'low_order_i_units': [per(v) for v in ch['low_order_i_units']]}
    for k in ('kiss_force_near_side_n', 'kiss_force_far_side_n', 'screw_load_near_side_n',
              'screw_load_far_side_n', 'exit_wedge_m', 'centre_gauge_m'):
        pu[k] = per(ch[k])
    if ch['zone_i_units'] is None:
        pu['zone_note'] = 'no measurement.shapemeter: the slice I-units carry the influence'
    out['per_um'] = pu
    text = (f'per um of screw position difference the order-1 (tilt) flatness moves by '
            f'{pu["low_order_i_units"][1]:.4g} I-units, the exit wedge by '
            f'{_um(pu["exit_wedge_m"])} and the kiss force by '
            f'{pu["kiss_force_near_side_n"]:.4g} N near and {pu["kiss_force_far_side_n"]:.4g} N '
            'far (screw positions held).')
    if state['contact']['kiss'] != other['contact']['kiss']:
        out['status'] = 'KISS_SET_CHANGED_WITHIN_STEP'
        out['sentence'] = ('The touching length outside the strip changed within the tilt step, '
                           'so this is a mean over a changing contact: ' + text)
    else:
        out['status'] = 'COMPUTED'
        out['sentence'] = 'From the entered tilt, ' + text
    return out


def tilt_for_level_strip(fs, k_fb, k_e, s0, base, rng, range_source):
    """Screw position difference (from the base state) at which the order-1 coefficient of the
    zone readings (or of the slice profile) is zero, screw positions held, the entry wedge in."""
    lo, hi = rng
    out = {'range_m': [lo, hi], 'range_source': range_source, 'held': 'screw_position',
           'screw_position_difference_m': None}
    if not _converged(base):
        out.update(_not_evaluated('NOT_EVALUATED_BASE_NOT_CONVERGED', BASE_FAILED_SENTENCE))
        return out

    def f(d):
        st = fs.tilted(k_fb, k_e, s0, d, base)
        return (fs.c1(st) if _converged(st) else None), st
    r = _illinois(f, lo, hi, TILT_SEARCH_TOLERANCE_M, LOW_ORDER_TOLERANCE_I_UNITS)
    out['evaluations'] = r['evaluations']
    rtext = f'{_um(lo)} to {_um(hi)}'
    if r['status'] == 'EVALUATION_FAILED':
        out['status'] = 'NOT_CONVERGED'
        out['sentence'] = (f'Not found: the roll stack did not converge at a screw position '
                           f'difference of {_um(r["at"])} ({_solver_words(r["state"])}).')
        return out
    out['order1_at_minimum_i_units'] = r['f_lo']
    out['order1_at_maximum_i_units'] = r['f_hi']
    if r['status'] == 'SAME_SIGN':
        if abs(r['f_hi']) < abs(r['f_lo']):
            out['status'] = 'BEYOND_MAXIMUM_TILT'
            out['sentence'] = (f'The tilt that would level the strip lies above the range '
                               f'searched ({rtext}): even the largest tilt leaves '
                               f'{r["f_hi"]:.4g} I-units of order-1 flatness.')
        elif abs(r['f_lo']) < abs(r['f_hi']):
            out['status'] = 'BEYOND_MINIMUM_TILT'
            out['sentence'] = (f'The tilt that would level the strip lies below the range '
                               f'searched ({rtext}): even the smallest tilt leaves '
                               f'{r["f_lo"]:.4g} I-units of order-1 flatness.')
        else:
            out['status'] = 'NOT_FOUND_IN_RANGE'
            out['sentence'] = (f'No tilt in the range searched ({rtext}) levels the strip, and '
                               'neither end of the range comes closer.')
        return out
    if r['status'] == 'NOT_CONVERGED':
        out['status'] = 'NOT_CONVERGED'
        out['last_screw_position_difference_m'] = r['x']
        out['sentence'] = (f'The search for the tilt that levels the strip did not settle within '
                           f'{SEARCH_MAX_EVALUATIONS} solves (last at {_um(r["x"])}).')
        return out
    st = r['state']
    out.update(status='FOUND', screw_position_difference_m=r['x'],
               residual_order1_i_units=r['fx'],
               change_from_entered_tilt_m=r['x'] - fs.tilt,
               kiss_force_near_side_n=st['kiss_force_near_side_n'],
               kiss_force_far_side_n=st['kiss_force_far_side_n'],
               exit_wedge_m=st['exit_wedge_m'], low_order=fs.readings(st)[2])
    lead = (f'A screw position difference of {_um_step(r["x"], TILT_WORD_STEP_M)} (far minus '
            'near, from the base state) takes out the order-1 flatness (screw positions held)'
            if abs(r['x']) >= TILT_WORD_STEP_M else
            f'The base state is level: the screw position difference that takes out the order-1 '
            f'flatness is below {_um(TILT_WORD_STEP_M)} (screw positions held)')
    out['sentence'] = (f'{lead}; then {_kiss_words(st)} and the exit wedge is '
                       f'{_um_step(st["exit_wedge_m"], WEDGE_WORD_STEP_M)}.')
    return out


def full_length_level(fs, k_fb, name, sp, h_ref, ml):
    """``levels.<level>.full_length`` (SPEC23 package 7); not supplied when the half model
    applies; an error is this block's own ``FAILED`` and never discards the level (L6)."""
    if not fs.applies:
        return not_supplied(HALF_MODEL_APPLIES)
    try:
        return _full_length_level(fs, k_fb, name, sp, h_ref, ml)
    except SECTION_ERRORS as exc:
        return failed(f'roll_stack.levels.{name}.full_length', exc)


def _full_length_level(fs, k_fb, name, sp, h_ref, ml):
    k_e = _entry_strain_k(sp, name)
    base = fs.solve(k_fb, k_e, held=('centre_gauge', h_ref), wedge=False)
    out = {'status': 'COMPUTED' if _converged(base) else 'BASE_NOT_CONVERGED',
           'not_supplied': False, 'model': 'full_length', 'frame': FULL_FRAME,
           'inputs': fs.inputs_block(), 'base': full_summary(fs, base),
           'numerics': {'slices': len(base['x_m']), 'strip_slices': sum(base['strip'])}}
    rng = (ml or {}).get('screw_position_difference_range_m')
    rng, src = (list(rng), 'mill_limits') if rng is not None else (
        list(TILT_SEARCH_RANGE_M), 'default_search_range')
    if not _converged(base):
        out['reason'] = (f'the full-length roll stack did not converge at the case pass '
                         f'({_solver_words(base)})')
        out['tilt_influence'] = _not_evaluated('NOT_EVALUATED_STATE_NOT_CONVERGED',
                                               BASE_FAILED_SENTENCE)
        out['tilt_for_level_strip'] = dict(
            _not_evaluated('NOT_EVALUATED_BASE_NOT_CONVERGED', BASE_FAILED_SENTENCE),
            range_m=rng, range_source=src, screw_position_difference_m=None)
        out['edge_tension'] = _full_edge(fs, base)
        return out
    s0 = rs.full_screw_positions(base, fs.k_side)
    out['base_screw_positions_m'] = list(s0)
    if fs.tilt == 0.0 and fs.wedge == 0.0:
        state = base
    else:
        state = fs.tilted(k_fb, k_e, s0, fs.tilt, base)
    out['state'] = full_summary(fs, state)
    out['state_is_base'] = state is base
    out['change_from_base'] = (None if state is base else
                               {k: v for k, v in full_change(fs, base, state).items()
                                if k not in ('slice_i_units',)})
    out['state_sentence'] = (
        f'With the entered tilt ({_um(fs.tilt)}), entry wedge ({_um(fs.wedge)}) and strip '
        f'centre ({fs.offset * 1e3:.4g} mm from the mill centre), {_kiss_words(state)}; the '
        f'screw loads are {_kN(state["screw_load_near_side_n"])} near and '
        f'{_kN(state["screw_load_far_side_n"])} far and the exit wedge is '
        f'{_um_step(state["exit_wedge_m"], WEDGE_WORD_STEP_M)} (far edge minus near edge).'
        if _converged(state) else
        f'The roll stack did not converge with the entered tilt and wedge '
        f'({_solver_words(state)}); the state is shown with its status.')
    out['tilt_influence'] = tilt_influence(fs, k_fb, k_e, s0, fs.tilt, state)
    out['tilt_for_level_strip'] = tilt_for_level_strip(fs, k_fb, k_e, s0, base, rng, src)
    out['edge_tension'] = _full_edge(fs, state)                            # package 8
    return out


def _full_edge(fs, state):
    if fs.edge_ctx is None:
        return not_assessable('the edge reading needs the strip modulus and exit tension of the '
                              'case pass')
    return edge_tension(state, fs.xi, fs.edge_ctx, 'full_length')


def full_length_flags(fl):
    """Top flags of one level's ``full_length`` block."""
    if not isinstance(fl, dict) or fl.get('not_supplied', True) or \
            fl.get('status') not in FULL_STATUSES:
        return []
    flags = [FLAG_FULL]
    st = fl.get('state') or fl.get('base') or {}
    if st.get('kiss_force_n', 0.0) > 0.0:
        flags.append(FLAG_KISS)
    if (st.get('kiss_force_near_side_n', 0.0) > 0.0) != (st.get('kiss_force_far_side_n', 0.0)
                                                          > 0.0):
        flags.append(FLAG_ONE_SIDE)
    if st.get('range_status') not in (None, 'INSIDE'):
        flags.append(FLAG_OUTSIDE_LAW)
    if (fl.get('tilt_for_level_strip') or {}).get('status') in ('BEYOND_MAXIMUM_TILT',
                                                                'BEYOND_MINIMUM_TILT'):
        flags.append(FLAG_TILT_OUTSIDE)
    if (fl.get('tilt_influence') or {}).get('status') == 'KISS_SET_CHANGED_WITHIN_STEP':
        flags.append(FLAG_SET_CHANGED)
    return flags + list(st.get('solver_flags') or [])


def full_length_sentences(fl):
    if not isinstance(fl, dict):
        return []
    return [fl.get('state_sentence'), fl.get('reason'),
            (fl.get('tilt_influence') or {}).get('sentence'),
            (fl.get('tilt_for_level_strip') or {}).get('sentence')]


# ============================================================================= package 8: edges
# SPEC23 package 8 (G7): the edge tension indicator of each level. Per strip edge the
# width-weighted MEAN over the last 25 mm of the strip (L5: weighted by the part of each slice
# inside the band) of the stack's I-units, of the pointwise exit tension deviation
# ``dsigma = -E_strip*1e-5*I`` (Pa; longer fibres carry less tension) and of the line load over
# the centre line load. Frame (L7): mill coordinate; the half model's two edges are mirror images
# (one computed, the near edge reported as its mirror); the full-length model reads both. The
# centre line load is the linear interpolation at the strip centre in both models (the half
# model: the first slice's value, the mirror slices beside the centre carrying the same load), so
# the two models agree on a centred strip (L9). A level's tension is the pointwise form at every
# level (the kernel level too).
EDGE_MEAN_WIDTH_M = 0.025   # [D, SPEC23: analyst choice] mean width at each edge (EDGE_BASIS)
PSI_PA = 6894.757293168               # one pound-force per square inch in Pa (exact definition)
EP199_TIGHT_EDGE_PA = 1000 * PSI_PA   # "in excess of 1000 psi" above the body [P3-EP199 EX]
EP199_HEATED_EDGE_PA = 500 * PSI_PA   # "approximately 500 psi or less", heated [P3-EP199 EX]
EDGE_STATUSES = ('TIGHT_EDGE', 'TIGHT_EDGE_ABOVE_ENTERED_LIMIT', 'EDGE_AT_MEAN_TENSION',
                 'LOOSE_EDGE', 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL',
                 'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL')
EDGE_BLOCK_STATUSES = ('COMPUTED', 'NOT_EVALUATED_BASE_NOT_CONVERGED',
                       'NOT_DEFINED_STRIP_NARROWER_THAN_50_MM')
EDGE_LIMIT_STATUSES = ('NO_LIMIT_ENTERED', 'WITHIN_ENTERED_LIMIT', 'ABOVE_ENTERED_LIMIT',
                       'NOT_APPLICABLE_EDGE_NOT_TIGHT', 'NOT_APPLICABLE_OUTSIDE_LINEAR_MODEL')
EDGE_TENSION_STATUSES = ('COMPUTED', 'OUTSIDE_LINEAR_MODEL')
FLAG_EDGE_ABOVE = 'STRIP_EDGE_TIGHT_ABOVE_LIMIT'
FLAG_EDGE_SLACK = 'STRIP_EDGE_SLACK_OUTSIDE_LINEAR_MODEL'
FLAG_EDGE_TIGHT_OUT = 'STRIP_EDGE_TIGHT_OUTSIDE_LINEAR_MODEL'      # SPEC24 package 5 review
TOP_FLAGS = TOP_FLAGS + (FLAG_EDGE_ABOVE, FLAG_EDGE_SLACK, FLAG_EDGE_TIGHT_OUT)
EDGE_CONTEXT = ('Context, never a default: one patent reports edge zones of a cold mill tight by '
                '"in excess of 1000 psi" (6.9 MPa) above the body, and "approximately 500 psi or '
                'less" (3.4 MPa) with induction heating of the roll at the strip edges [P3-EP199 '
                'EX]; no other published edge tension or edge-heater power was found.')
EDGE_FRAME = ('mean over the last 25 mm of the strip at each edge (near: toward the barrel end '
              'z = 0, x < 0; far: toward z = L, x > 0), weighted by the part of each slice inside '
              'that band; tension deviation = -E_strip x 1e-5 x I-units (pointwise form at every '
              'level), positive = tighter than the mean exit tension; line load over the line '
              'load at the strip centre; the limit is the largest edge tension ABOVE the mean '
              'exit tension the plant accepts, as entered')
EDGE_BASIS = (
    'Edge indicator [SPEC23 package 8]: width-weighted mean over the last 25 mm of the strip '
    '[D, SPEC23: analyst choice; a point value at the edge does not converge with the slice '
    'width (169.7 / 178.8 / 157.1 I-units 5 mm from the edge at 10 / 5 / 2.5 mm edge slices, '
    'p3a/edge.py), the 25 mm mean does].',
    'Tension deviation in the pointwise form, -E_strip x 1e-5 x I [P3-IHI09 FT eq. 17]; the '
    'edge is reported as slack, outside the linear model, when the deviation reaches minus the '
    'mean exit tension (the edge would carry no tension) [L12].',
    'The edge is reported as tight beyond the linear model when the mean exit tension plus the '
    'deviation reaches the mean flow stress of the pass (the edge fibres would yield, which the '
    'elastic strip law cannot describe) [L12; SPEC24 package 5 review].')
EDGE_LIMITATIONS = (
    'Edge indicator: no lateral metal flow, and the edge is where the metal flows [SS-S21], so '
    'the edge values are upper values.',
    'Edge indicator: the uniform-patch half-space has a singularity at the strip edge; the 25 mm '
    'mean is used because a value at the edge does not settle with the slice width.',
    'Edge indicator: the tension is the pointwise form at the kernel level too.')


def _band_mean(xs, dxs, vals, lo, hi):
    """Mean of ``vals`` over ``[lo, hi]`` weighted by the length of each slice inside it (L5)."""
    parts = []
    for x, d, v in zip(xs, dxs, vals):
        ov = min(hi, x + d / 2.0) - max(lo, x - d / 2.0)
        if ov > 0.0:
            parts.append((ov, v))
    cover = math.fsum(p for p, _ in parts)
    return math.fsum(p * v for p, v in parts) / cover


def edge_context(case, w, sp):
    """The inputs of the edge indicator: strip modulus, mean exit tension, entered limit."""
    re_ = w.get('roll_ends') or {}
    lim = re_.get('edge_tension_limit_pa')
    return {'strip_youngs_modulus_pa': sp['strip_youngs_modulus_pa'],
            'mean_exit_tension_pa': case['pass']['exit_tension_pa'],
            'edge_tension_limit_pa': lim,
            'mean_flow_stress_pa': case['pass']['mean_flow_stress_pa'],
            'limit_source': ('width_model.roll_ends.edge_tension_limit_pa' if lim is not None
                             else 'not entered (no default)')}


def _mpa(v):
    return f'{v / 1e6:.4g} MPa'


def _edge_entry(side, band, mean_i, ratio, ctx, mirror, label=None):
    e_mod, sig, lim = (ctx['strip_youngs_modulus_pa'], ctx['mean_exit_tension_pa'],
                       ctx['edge_tension_limit_pa'])
    ds = -e_mod * ss.I_UNIT * mean_i
    slack_i = sig / (e_mod * ss.I_UNIT)
    out = {'side': side, 'band_m': list(band), 'mean_i_units': mean_i,
           'line_load_over_centre': ratio, 'slack_bound_i_units': slack_i,
           'mirror_of_far_edge': mirror}
    where = f'Over the last 25 mm at {label or "the " + side + " edge"}'
    load = f'the line load there is {ratio:.4g} times the centre value'
    k_f = ctx.get('mean_flow_stress_pa')
    if ds > 0.0 and k_f is not None and sig + ds >= k_f:
        # the tight side of the linear law's range (as the slack side below): the edge would
        # carry the flow stress or more, i.e. yield; no tension is given (L12)
        out.update(tension_deviation_pa=None, tension_deviation_status='OUTSIDE_LINEAR_MODEL',
                   tight_bound_i_units=(k_f - sig) / (e_mod * ss.I_UNIT))
        st, ls = 'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL', 'NOT_APPLICABLE_OUTSIDE_LINEAR_MODEL'
        text = (f'{where} the fibres come out shorter than the mean by {-mean_i:.4g} I-units in '
                f'the linear model, beyond the {out["tight_bound_i_units"]:.4g} I-units at which '
                f'the edge would carry the flow stress of the pass ({_mpa(k_f)}, mean exit '
                f'tension {_mpa(sig)}): the edge would yield, which this model cannot describe, '
                f'so no edge tension is given; {load}.')
        out.update(status=st, limit_status=ls, sentence=text)
        return out
    if ds > 0.0:
        out.update(tension_deviation_pa=ds, tension_deviation_status='COMPUTED')
        if lim is None:
            st, ls = 'TIGHT_EDGE', 'NO_LIMIT_ENTERED'
            judged = 'no edge tension limit was entered, so it is reported and not judged'
        elif ds > lim:
            st, ls = 'TIGHT_EDGE_ABOVE_ENTERED_LIMIT', 'ABOVE_ENTERED_LIMIT'
            judged = f'that is above the entered limit of {_mpa(lim)}'
        else:
            st, ls = 'TIGHT_EDGE', 'WITHIN_ENTERED_LIMIT'
            judged = f'that is within the entered limit of {_mpa(lim)}'
        text = (f'{where} the strip is tight: {_mpa(ds)} above the mean exit tension '
                f'({-mean_i:.4g} I-units); {judged}; {load}.')
    elif ds <= -sig:
        out.update(tension_deviation_pa=None, tension_deviation_status='OUTSIDE_LINEAR_MODEL')
        st, ls = 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL', 'NOT_APPLICABLE_EDGE_NOT_TIGHT'
        text = (f'{where} the fibres come out longer than the mean by {mean_i:.4g} I-units in '
                f'the linear model, beyond the {slack_i:.4g} I-units at which the edge would '
                f'carry no tension (mean exit tension {_mpa(sig)}): the edge would be slack, '
                f'which this model cannot describe, so no edge tension is given; {load}.')
    elif ds == 0.0:
        out.update(tension_deviation_pa=0.0, tension_deviation_status='COMPUTED')
        st, ls = 'EDGE_AT_MEAN_TENSION', 'NOT_APPLICABLE_EDGE_NOT_TIGHT'
        text = f'{where} the strip carries the mean exit tension; {load}.'
    else:
        out.update(tension_deviation_pa=ds, tension_deviation_status='COMPUTED')
        st, ls = 'LOOSE_EDGE', 'NOT_APPLICABLE_EDGE_NOT_TIGHT'
        text = (f'{where} the strip is loose: {_mpa(-ds)} below the mean exit tension of '
                f'{_mpa(sig)} ({mean_i:.4g} I-units); {load}.')
    out.update(status=st, limit_status=ls, sentence=text)
    return out


def edge_tension(state, xi, ctx, model):
    """``edge_tension`` of one stack state (``model``: 'half' or 'full_length')."""
    out = {'model': model, 'mean_width_m': EDGE_MEAN_WIDTH_M,
           'strip_youngs_modulus_pa': ctx['strip_youngs_modulus_pa'],
           'mean_exit_tension_pa': ctx['mean_exit_tension_pa'],
           'edge_tension_limit_pa': ctx['edge_tension_limit_pa'],
           'limit_source': ctx['limit_source'], 'context': EDGE_CONTEXT, 'frame': EDGE_FRAME,
           'basis': list(EDGE_BASIS)}
    if not _converged(state):
        out.update(status='NOT_EVALUATED_BASE_NOT_CONVERGED', edges=None, sentence=(
            'Not formed: the roll stack did not converge, so no edge reading is given.'))
        return out
    if state['strip_width_m'] < 2.0 * EDGE_MEAN_WIDTH_M:
        out.update(status='NOT_DEFINED_STRIP_NARROWER_THAN_50_MM', edges=None, sentence=(
            'Not formed: the strip is narrower than two 25 mm edge bands.'))
        return out
    iu = rs.i_units(state, xi)
    xs, dxs, vals = iu['x_m'], iu['weights'], iu['i_units']
    loads = state['strip_line_load_n_m']
    out['range_status'] = state['range_status']
    if model == 'half':
        half = state['strip_width_m'] / 2.0
        s_c = loads[0]           # linear between the mirror slices at +-x_1: the first value
        band = (half - EDGE_MEAN_WIDTH_M, half)
        mean_i = _band_mean(xs, dxs, vals, *band)
        ratio = _band_mean(xs, dxs, loads, *band) / s_c
        label = 'each edge (mirror images in the half model)'
        far = _edge_entry('far', band, mean_i, ratio, ctx, False, label)
        near = _edge_entry('near', (-band[1], -band[0]), mean_i, ratio, ctx, True, label)
    else:
        lo, hi = state['strip_edges_m']
        s_c = _interp(xs, loads, state['strip_centre_m'])
        bn, bf = (lo, lo + EDGE_MEAN_WIDTH_M), (hi - EDGE_MEAN_WIDTH_M, hi)
        near = _edge_entry('near', bn, _band_mean(xs, dxs, vals, *bn),
                           _band_mean(xs, dxs, loads, *bn) / s_c, ctx, False)
        far = _edge_entry('far', bf, _band_mean(xs, dxs, vals, *bf),
                          _band_mean(xs, dxs, loads, *bf) / s_c, ctx, False)
    out['centre_line_load_n_m'] = s_c
    out['edges'] = {'near': near, 'far': far}
    out['status'] = 'COMPUTED'
    out['sentence'] = (far['sentence'] if model == 'half' else
                       near['sentence'] + ' ' + far['sentence'])
    return out


def edge_flags(block):
    """Top flags of one ``edge_tension`` block."""
    if not isinstance(block, dict) or block.get('status') != 'COMPUTED':
        return []
    sts = {e['status'] for e in block['edges'].values()}
    out = []
    if 'TIGHT_EDGE_ABOVE_ENTERED_LIMIT' in sts:
        out.append(FLAG_EDGE_ABOVE)
    if 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL' in sts:
        out.append(FLAG_EDGE_SLACK)
    if 'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL' in sts:
        out.append(FLAG_EDGE_TIGHT_OUT)
    return out


EDGE_OFF_CENTRE_REASON = ('the strip is off the mill centre, so the half model does not apply; the '
                          'edge reading is in full_length.edge_tension')


def edge_sentences(block):
    """Every sentence of one ``edge_tension`` block (for the L2 tests and the report)."""
    if not isinstance(block, dict):
        return []
    out = [block.get('sentence'), block.get('reason'), block.get('context')]
    for e in (block.get('edges') or {}).values():
        out.append(e.get('sentence'))
    return [x for x in out if x]
