"""Along the coil, part 1 (SPEC25 package 2): the coil timeline.

Per pass of ``setup_check.along_coil.passes``, the phases a coil goes through, from what the user
enters about how a coil is run: threading at thread speed, tension coming on at thread speed, the
ramp up to the run speed, the run, the slow-down, the tail at tail speed and the heel left on the
entry spool. Per phase its start and end time, duration, length of exit and entry strip, share of
the exit length and of the time, start and end exit speed and start and end radius of the entry
and exit coils; per pass the radius of the entry coil at which the slow-down must start.

Kinematics only, no physics [derived in SPEC25 from TR 1.3 (a)]. Lengths and speeds are of the
EXIT strip unless a key says ``entry``. With ``R_u``, ``r_u`` the entry coil and core radius,
``r_c`` the exit core radius, ``H``, ``h`` the entry and exit gauge, ``u_th``, ``u_run``, ``u_t``
the thread, run and tail exit speeds::

    L_entry_total = pi (R_u^2 - r_u^2) / H             entry strip on the spool (no packing factor)
    L_exit_total  = L_entry_total H / h                 mass balance, width unchanged
    L_heel_entry  = 2 pi N (r_u + N H / 2)              N wraps on the entry core
    t_ramp = (u_run - u_th) / a_up  (or entered),  L_ramp = (u_run + u_th) t_ramp / 2
    L_slow = (u_run^2 - u_t^2) / (2 a_dn)  (or (u_run + u_t) t_dn / 2)
    L_run  = L_exit_total - L_heel_entry H/h - L_thread - u_th t_on - L_ramp - L_slow - L_tail
    trigger: L_rem = (L_slow + L_tail) h/H + L_heel_entry,   R_trigger = sqrt(r_u^2 + H L_rem/pi)
    exit coil after the pass: R_c = sqrt(r_c^2 + h L_wound / pi),
                              L_wound = L_exit_total - L_heel_entry H/h

``L_run < 0`` gives the triangular profile (``RUN_SPEED_NOT_REACHED``): the ramps meet at the peak
speed ``u_peak^2 = (2 D + u_th^2/a_up + u_t^2/a_dn) / (1/a_up + 1/a_dn)`` with ``D`` the exit
length left for the two ramps [derived in SPEC25]; a ramp entered as a time is taken at the rate
that time gives at the run speed. Multi-pass: the coil mass is that of the first pass's entry coil;
each later pass's entry coil is the previous pass's exit coil wound on the entered entry core
(lengths from mass; trimming ignored) [derived in SPEC25].

No default stands for a mill value (L20): a missing input gives ``NOT_COMPUTED_NEEDS_INPUT`` with
the plain name and the key of each missing value. The only fallbacks are the brief's: the entry
coil radius from ``kinematics.entry_coil_diameter_m`` for the pass under study, and the core radii
from ``foil_gauge_control.reels``; the basis says when one was used. Nothing is divided by a value
that can be zero: every divisor is a validated positive input or a gauge checked above zero.

Errors (L6): the block is formed inside its own guard (``setup_check._along_coil``) and each pass
inside its own; an error is the block's or the pass's ``FAILED`` status, never the table's."""
import json
import math

from . import band_process as bproc
from . import setup_check as sc

STATUS = 'ALONG_THE_COIL_SCREENING_NOT_A_VERDICT'
WHERE = 'setup_check.along_coil'
KEYS = ('passes', 'thread_speed_m_s', 'thread_length_m', 'tension_on_time_s',
        'ramp_up_m_s2', 'ramp_down_m_s2', 'ramp_up_time_s', 'ramp_down_time_s',
        'tail_speed_m_s', 'tail_length_m', 'heel_wraps', 'entry_coil_radius_m',
        'entry_core_radius_m', 'exit_core_radius_m', 'roll_start',
        'inertia_compensation_error_fraction', 'bearing_oil_film', 'provenance')
# SPEC30: optional keys kept in the validated case only when entered (R3); apart from KEYS, the
# keys every validated block carries (the app asks a question for each of KEYS)
OPTIONAL_KEYS = ('packing',                               # SPEC30 package 3
                 'idle_rolls',                            # SPEC30 package 4
                 'standstill_s', 'coolant_during_standstill')   # SPEC30 package 5
PASS_CHOICES = ('last_checked', 'all')
ROLL_STARTS = ('cold', 'steady', 'after_standstill')     # SPEC30 package 5: the third
# SPEC30 package 5: a coil after a standstill of the mill, from one minute to a week [brief's
# input table]; whether the sprays ran decides the answer, so it has no default (H7)
STANDSTILL_RANGE_S = (60.0, 604800.0)
STANDSTILL_COOLANT = ('on', 'off')
# key: (low, low included, high, words) of the brief's input table; every range is closed above
RANGES = {
    'thread_speed_m_s': (0.0, False, 5.0, 'a speed above 0 and at most 5 m/s'),
    'thread_length_m': (0.0, False, 1000.0, 'a length above 0 and at most 1000 m'),
    'tension_on_time_s': (0.0, True, 600.0, 'a time from 0 to 600 s'),
    'ramp_up_m_s2': (0.0, False, 10.0, 'an acceleration above 0 and at most 10 m/s2'),
    'ramp_down_m_s2': (0.0, False, 10.0, 'a deceleration above 0 and at most 10 m/s2'),
    'ramp_up_time_s': (0.0, False, 1000.0, 'a time above 0 and at most 1000 s'),
    'ramp_down_time_s': (0.0, False, 1000.0, 'a time above 0 and at most 1000 s'),
    'tail_speed_m_s': (0.0, False, 5.0, 'a speed above 0 and at most 5 m/s'),
    'tail_length_m': (0.0, True, 5000.0, 'a length from 0 to 5000 m'),
    'heel_wraps': (0.0, True, 1000.0, 'a number of wraps from 0 to 1000'),
    'inertia_compensation_error_fraction': (0.0, True, 1.0, 'a share from 0 to 1'),
}
RADII = ('entry_coil_radius_m', 'entry_core_radius_m', 'exit_core_radius_m')
# SPEC30 package 3: a coil that is not solid. One of three forms (never two), with provenance;
# kept in the validated case only when entered (R3). Ranges are the brief's input table.
PACKING_KEYS = ('packing_factor', 'lap_gap_m', 'weighed_coil', 'provenance')
PACKING_FORMS = ('packing_factor', 'lap_gap_m', 'weighed_coil')
PACKING_FACTOR_RANGE = (0.5, 1.0)        # (0.5, 1]: below 0.5 not credible [SPEC30 package 3]
LAP_GAP_MAX_M = 1e-5                     # (0, 1e-5] m [SPEC30 package 3]
# the tool's density of aluminium (strip_buckling.ALUMINIUM_DENSITY_KG_M3, a value from memory,
# flag COIL_MASS_DENSITY_FROM_MEMORY of the mill-limit check)
PACKING_SENTENCE = ('Packing as you entered it: the coil holds metal and the gap between its '
                    'laps; its packing factor (metal volume over coil volume) is {basis}. The '
                    'strip in the spans and trimming are not subtracted between passes.')
PACKING_BASIS = (
    'A coil that is not solid [derived in SPEC30]: the entry strip on the spool is '
    'phi pi (R^2 - r^2) / H with the packing factor phi of the entry coil; the entry coil '
    'radius after a length x of exit strip is sqrt(R^2 - h x / (phi_in pi)), the exit coil '
    'radius sqrt(r_c^2 + h x / (phi_out pi)) with phi of the exit coil; the slow-down starts '
    'at sqrt(r^2 + H L_left / (phi_in pi)); the heel of N wraps holds 2 pi N (r + N H / '
    '(2 phi_in)) of entry strip, its radius growing by H / phi a wrap [D, SPEC30: analyst '
    'choice]. The reel inertia and the exit coil mass of the mill limits take phi of their '
    'coil.')
# keys read by later parts of the block (SPEC25 packages 4 to 6), validated and kept here
LATER_KEYS = ('roll_start', 'inertia_compensation_error_fraction')

PHASES = ('threading', 'tension_on', 'ramp_up', 'steady', 'deceleration', 'tailout', 'heel')
PHASE_WORDS = {'threading': 'threading', 'tension_on': 'tension coming on',
               'ramp_up': 'speeding up', 'steady': 'run at speed',
               'deceleration': 'slowing down', 'tailout': 'tail',
               'heel': 'heel (left on the entry spool, not rolled)'}
PASS_STATUSES = ('COMPUTED', 'RUN_SPEED_NOT_REACHED', 'NOT_COMPUTED_NEEDS_INPUT',
                 'NOT_COMPUTED_SPEED_ABOVE_RUN', 'NOT_COMPUTED_COIL_TOO_SHORT',
                 'NOT_A_CHECKED_PASS', 'FAILED')
TIMELINE_STATUSES = ('COMPUTED', 'RUN_SPEED_NOT_REACHED')
FLAG = 'ALONG_COIL_CHECKED'

NAMES = {
    'thread_speed_m_s': 'the strip speed while threading',
    'thread_length_m': 'the strip length run at thread speed before tension comes on',
    'tension_on_time_s': 'the time at thread speed while tension builds',
    'ramp_up': 'the speed-up ramp, as a rate or a time',
    'ramp_down': 'the slow-down ramp, as a rate or a time',
    'ramp_up_m_s2': 'the speed-up rate', 'ramp_up_time_s': 'the speed-up time',
    'ramp_down_m_s2': 'the slow-down rate', 'ramp_down_time_s': 'the slow-down time',
    'tail_speed_m_s': 'the strip speed at the tail',
    'tail_length_m': 'the strip length run at tail speed',
    'heel_wraps': 'the number of wraps left on the entry spool',
    'entry_coil_radius_m': 'the entry coil radius',
    'entry_core_radius_m': 'the entry spool core radius',
    'exit_core_radius_m': 'the exit spool core radius',
}
UNITS = {'thread_speed_m_s': 'm/s', 'thread_length_m': 'm', 'tension_on_time_s': 's',
         'ramp_up_m_s2': 'm/s2', 'ramp_down_m_s2': 'm/s2', 'ramp_up_time_s': 's',
         'ramp_down_time_s': 's', 'tail_speed_m_s': 'm/s', 'tail_length_m': 'm',
         'heel_wraps': 'wraps', 'entry_coil_radius_m': 'm', 'entry_core_radius_m': 'm',
         'exit_core_radius_m': 'm'}

RAMP_SENTENCE = ('Ramps are taken as constant acceleration; a foil mill\'s ramp is set inside '
                 'its gauge loop, which the tool does not model.')
STATEMENT = ('Times and lengths that follow from the speeds, ramps and coil sizes entered: '
             'kinematics only, not a record of the mill.')
OUT_OF_SCOPE = (
    'Not computed: the gauge of the strip head at thread speed on foil. It is not buildable '
    'without plant data: the foil roll-gap models stop at the friction of thread speed.',
    'Not computed: tail pinching and fold-over. It is not buildable without plant data: no '
    'pinching model for cold strip exists.',
    'Planned later: a time simulation of the strip span between reel and roll gap, and a gauge '
    'loop whose delay changes with speed.',
)
BASIS = (
    'Kinematics only, no physics [derived in SPEC25 from TR 1.3 (a)]: lengths and speeds are of '
    'the exit strip unless a key says entry. The entry strip on the spool is pi (R^2 - r^2) / H '
    'with no packing factor (the wraps are taken as solid metal), the exit strip follows from the '
    'mass balance at unchanged width, L_exit = L_entry H / h.',
    'Phases: threading (the thread length at the thread speed), tension coming on (the entered '
    'time at the thread speed), speeding up, the run at the pass\'s exit speed, slowing down, the '
    'tail (the tail length at the tail speed) and the heel (N wraps on the entry core, '
    '2 pi N (r + N H / 2) of entry strip, left on the spool and not rolled; its length in the '
    'phase list is given at the exit gauge for the mass balance, with no time and no speed).',
    'Ramps: constant acceleration of the exit strip from the rate entered, or from the time '
    'entered over the speed change of the run [SPEC25 open point O3]. A coil too short to reach '
    'the run speed is ramped up and down at those rates to the speed where the two ramps meet '
    '[derived in SPEC25]; a ramp entered as a time is then taken at the rate it gives at the run '
    'speed.',
    'Slow-down: it starts when the entry strip left on the spool is the strip of the slow-down '
    'and the tail at the entry gauge plus the heel; the entry coil radius then is '
    'sqrt(r^2 + H L_left / pi).',
    'Exit coil: every metre of exit strip rolled is counted as wound (the strip in the spans is '
    'not subtracted); its radius is sqrt(r_c^2 + h L_wound / pi).',
    'The run speed of a pass is its exit speed in the schedule; for the pass under study the '
    'case pass\'s exit speed.',
    'Several passes: the coil mass is that of the first pass\'s entry coil; each later pass\'s '
    'entry coil is the previous pass\'s exit coil wound on the entered entry core (lengths from '
    'mass; trimming ignored) [derived in SPEC25]. The checked passes between two passes of the '
    'block are followed for the mass and not shown.',
    'No value stands in for a missing mill value: the only values taken from another input are '
    'the entry coil radius of the pass under study (half of kinematics.entry_coil_diameter_m) and '
    'the core radii (foil_gauge_control.reels), each said below when used.',
)
LIMITATIONS = (
    'The timeline is kinematics with a prescribed ramp shape (constant acceleration): no S-curve '
    'and no ramp limited by the tension or the gauge loop; nothing of the strip, the rolls or '
    'the reels is solved along it.',
    'A coil wound with air between the wraps holds less strip than computed here (no packing '
    'factor); trimming and strip lost at threading are not subtracted between passes.',
    'The gauge of the strip head at thread speed and tail pinching are not modelled; a time '
    'simulation of the span between reel and roll gap and a speed-dependent gauge loop delay '
    'are planned later.',
)
OUT_OF_SCOPE_BASIS = ('Out of scope [TR "The judgement, phase by phase"]: the head gauge at '
                      'thread speed on foil and tail pinching or fold-over are not buildable '
                      'without plant data (the foil roll-gap models stop at thread-speed '
                      'friction, L-BITE-11; no pinching model for cold strip exists); the '
                      'span-reel-gap time simulation (TR rank 7) and the gauge loop with '
                      'speed-dependent delay (TR rank 8) are planned later.')


# ============================================================================== validation
def _num(key, v):
    w = f'{WHERE}.{key}'
    if v is None:
        return None
    lo, lo_in, hi, words = RANGES[key]
    if (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
            or v > hi or v < lo or (v == lo and not lo_in)):
        raise ValueError(f'{w} must be {words}, or null')
    return float(v)


def _radius(key, v):
    if v is None:
        return None
    if (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
            or v <= 0):
        raise ValueError(f'{WHERE}.{key} must be a radius above 0 m, or null')
    return float(v)


def validate(v, route_labels):
    """``setup_check.along_coil`` (null = the block is not supplied). Strict keys; ``passes``
    ``'last_checked'`` (default), ``'all'`` or a list of route labels in rolling order; a ramp
    takes its rate or its time, never both; ``provenance`` required. Messages read
    "setup_check.along_coil.<key> must be ..."."""
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError(f'{WHERE} must be an object or null')
    extra = sorted(set(v) - set(KEYS) - set(OPTIONAL_KEYS))
    if extra:
        raise ValueError(f'{WHERE} has unknown keys {extra}; allowed: '
                         f'{list(KEYS) + list(OPTIONAL_KEYS)}')
    prov = v.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{WHERE}.provenance must be a non-empty text (where the values come '
                         'from)')
    out = {'provenance': prov}
    p = v.get('passes', 'last_checked')
    if p is None:
        p = 'last_checked'
    if isinstance(p, str):
        if p not in PASS_CHOICES:
            raise ValueError(f'{WHERE}.passes must be one of {list(PASS_CHOICES)} or a list of '
                             'route labels')
    elif (not isinstance(p, list) or not p or not all(isinstance(x, str) for x in p)
          or len(set(p)) != len(p)):
        raise ValueError(f'{WHERE}.passes must be one of {list(PASS_CHOICES)} or a list of '
                         'distinct route labels')
    else:
        for x in p:
            if x not in route_labels:
                raise ValueError(f'{WHERE}.passes must name passes of the route: {x!r} is not '
                                 'in the route')
        idx = [route_labels.index(x) for x in p]
        if idx != sorted(idx):
            raise ValueError(f'{WHERE}.passes must list the passes in rolling order (the '
                             'entry coil radius belongs to the first of them)')
        p = list(p)
    out['passes'] = p
    for k in RANGES:
        out[k] = _num(k, v.get(k))
    for side in ('up', 'down'):
        rate, time = f'ramp_{side}_m_s2', f'ramp_{side}_time_s'
        if out[rate] is not None and out[time] is not None:
            raise ValueError(f'{WHERE}.{rate} and {WHERE}.{time} are both entered: enter one, '
                             f'the rate or the time of the ramp')
    for k in RADII:
        out[k] = _radius(k, v.get(k))
    core = out['entry_core_radius_m']
    if (out['entry_coil_radius_m'] is not None and core is not None
            and not out['entry_coil_radius_m'] > core):
        raise ValueError(f'{WHERE}.entry_coil_radius_m must be above '
                         f'{WHERE}.entry_core_radius_m (a coil holds strip on its core)')
    rs = v.get('roll_start', 'cold')
    if rs is None:
        rs = 'cold'
    if rs not in ROLL_STARTS:
        raise ValueError(f'{WHERE}.roll_start must be one of {list(ROLL_STARTS)}')
    out['roll_start'] = rs
    st, cl = v.get('standstill_s'), v.get('coolant_during_standstill')   # SPEC30 package 5
    if rs == 'after_standstill':
        if st is None or cl is None:
            raise ValueError(f'{WHERE}.roll_start "after_standstill" needs {WHERE}.standstill_s '
                             f'(how long the mill stood, in s) and {WHERE}.'
                             'coolant_during_standstill ("on" or "off": whether the sprays ran)')
        if (isinstance(st, bool) or not isinstance(st, (int, float)) or not math.isfinite(st)
                or not STANDSTILL_RANGE_S[0] <= st <= STANDSTILL_RANGE_S[1]):
            raise ValueError(f'{WHERE}.standstill_s must be a time from 60 s (one minute) to '
                             '604800 s (one week)')
        if cl not in STANDSTILL_COOLANT:
            raise ValueError(f'{WHERE}.coolant_during_standstill must be "on" or "off"')
        out['standstill_s'] = float(st)
        out['coolant_during_standstill'] = cl
    elif st is not None or cl is not None:
        raise ValueError(f'{WHERE}.standstill_s and {WHERE}.coolant_during_standstill are read '
                         f'only with {WHERE}.roll_start "after_standstill"')
    from . import coil_states      # SPEC25 package 4 (here: coil_states imports this module)
    out['bearing_oil_film'] = coil_states.validate_film(v.get('bearing_oil_film'))
    if v.get('packing') is not None:                     # SPEC30 package 3 (R3)
        out['packing'] = validate_packing(v['packing'])
    idle = validate_idle_rolls(v.get('idle_rolls'))      # SPEC30 package 4 (R3)
    if idle is not None:
        out['idle_rolls'] = idle
    return out


IDLE_ROLL_KEYS = ('name', 'side', 'diameter_m', 'inertia_kg_m2', 'mass_kg', 'form', 'wall_m',
                  'drag_torque_n_m')
IDLE_ROLL_FORMS = ('solid', 'thin_shell', 'tube')
IDLE_ROLL_SIDES = ('entry', 'exit')
IDLE_ROLL_MAX_DIAMETER_M = 2.0           # (0, 2] m [SPEC30 package 4, input table]


def validate_idle_rolls(v):
    """``setup_check.along_coil.idle_rolls`` (SPEC30 package 4): ``{'rolls': [...],
    'provenance'}``, each roll with ``name``, ``side`` ('entry' or 'exit'), ``diameter_m`` and
    either ``inertia_kg_m2`` or ``mass_kg`` with ``form`` (a 'tube' with ``wall_m``), and an
    optional ``drag_torque_n_m``. None, or an empty list of rolls, is no roll (None)."""
    w = f'{WHERE}.idle_rolls'
    if v is None:
        return None
    if not isinstance(v, dict) or sorted(set(v) - {'rolls', 'provenance'}):
        raise ValueError(f'{w} must be an object with rolls (a list) and provenance, or null')
    rolls = v.get('rolls')
    if rolls is None or rolls == []:
        return None
    if not isinstance(rolls, list) or len(rolls) > 20:
        raise ValueError(f'{w}.rolls must be a list of at most 20 rolls')
    prov = v.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{w}.provenance must be a non-empty text (where the roll data come '
                         'from)')
    out = []
    for i, r in enumerate(rolls):
        wi = f'{w}.rolls[{i}]'
        if not isinstance(r, dict):
            raise ValueError(f'{wi} must be an object')
        extra = sorted(set(r) - set(IDLE_ROLL_KEYS))
        if extra:
            raise ValueError(f'{wi} has unknown keys {extra}; allowed: {list(IDLE_ROLL_KEYS)}')
        name = r.get('name')
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f'{wi}.name must be a non-empty text (for example "deflector '
                             'roll")')
        if r.get('side') not in IDLE_ROLL_SIDES:
            raise ValueError(f'{wi}.side must be "entry" (between the unwind and the roll gap) '
                             'or "exit" (between the roll gap and the rewind)')

        def num(key, lo, hi, words, lo_in=False, hi_in=True):
            x = r.get(key)
            if (isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
                    or x < lo or x > hi or (x == lo and not lo_in) or (x == hi and not hi_in)):
                raise ValueError(f'{wi}.{key} must be {words}')
            return float(x)
        d = num('diameter_m', 0.0, IDLE_ROLL_MAX_DIAMETER_M, 'a diameter above 0 and at most 2 m')
        roll = {'name': name, 'side': r['side'], 'diameter_m': d}
        has_j = r.get('inertia_kg_m2') is not None
        has_m = r.get('mass_kg') is not None or r.get('form') is not None
        if has_j and has_m:
            raise ValueError(f'{wi}: inertia_kg_m2 and mass_kg with form are both given: give '
                             'one, the inertia or the mass with its form')
        if not has_j and not has_m:
            raise ValueError(f'{wi} needs inertia_kg_m2, or mass_kg with form ("solid", '
                             '"thin_shell" or "tube")')
        if has_j:
            roll['inertia_kg_m2'] = num('inertia_kg_m2', 0.0, math.inf, 'an inertia above 0 '
                                        'kg m²')
            if r.get('wall_m') is not None:
                raise ValueError(f'{wi}.wall_m is read only with mass_kg and form "tube"')
        else:
            roll['mass_kg'] = num('mass_kg', 0.0, math.inf, 'a mass above 0 kg')
            if r.get('form') not in IDLE_ROLL_FORMS:
                raise ValueError(f'{wi}.form must be one of {list(IDLE_ROLL_FORMS)}')
            roll['form'] = r['form']
            if r['form'] == 'tube':
                if r.get('wall_m') is None:
                    raise ValueError(f'{wi}.wall_m is needed for a tube (the wall thickness)')
                roll['wall_m'] = num('wall_m', 0.0, d / 2.0, 'a wall above 0 and below the '
                                     'roll\'s radius', hi_in=False)
            elif r.get('wall_m') is not None:
                raise ValueError(f'{wi}.wall_m is read only for the form "tube"')
        if r.get('drag_torque_n_m') is not None:
            roll['drag_torque_n_m'] = num('drag_torque_n_m', 0.0, math.inf,
                                          'a torque of 0 N m or more, or null', lo_in=True)
        out.append(roll)
    return {'rolls': out, 'provenance': prov}


def validate_packing(pk):
    """``setup_check.along_coil.packing`` (SPEC30 package 3): one of ``packing_factor``,
    ``lap_gap_m`` or ``weighed_coil``, and ``provenance``. The weighed coil's factor is checked
    against the case width by ``check_packing``."""
    w = f'{WHERE}.packing'
    if not isinstance(pk, dict):
        raise ValueError(f'{w} must be an object or null')
    extra = sorted(set(pk) - set(PACKING_KEYS))
    if extra:
        raise ValueError(f'{w} has unknown keys {extra}; allowed: {list(PACKING_KEYS)}')
    prov = pk.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{w}.provenance must be a non-empty text (where the value comes from)')
    given = [k for k in PACKING_FORMS if pk.get(k) is not None]
    if len(given) != 1:
        raise ValueError(f'{w} must give one of {list(PACKING_FORMS)}, never two'
                         + (f' (given: {given})' if given else ''))
    k = given[0]
    x = pk[k]

    def num(key, v, lo, lo_in, hi, words):
        if (isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                or v > hi or v < lo or (v == lo and not lo_in)):
            raise ValueError(f'{w}.{key} must be {words}')
        return float(v)
    out = {'provenance': prov}
    if k == 'packing_factor':
        out[k] = num(k, x, PACKING_FACTOR_RANGE[0], False, PACKING_FACTOR_RANGE[1],
                     'a share above 0.5 and at most 1 (metal volume over coil volume)')
    elif k == 'lap_gap_m':
        out[k] = num(k, x, 0.0, False, LAP_GAP_MAX_M, 'a gap above 0 and at most 1e-05 m')
    else:
        if not isinstance(x, dict) or sorted(x) != ['inner_diameter_m', 'mass_kg',
                                                    'outer_diameter_m']:
            raise ValueError(f'{w}.weighed_coil must be an object with mass_kg, '
                             'outer_diameter_m and inner_diameter_m')
        m = num('weighed_coil.mass_kg', x['mass_kg'], 0.0, False, math.inf, 'a mass above 0 kg')
        do = num('weighed_coil.outer_diameter_m', x['outer_diameter_m'], 0.0, False, math.inf,
                 'a diameter above 0 m')
        di = num('weighed_coil.inner_diameter_m', x['inner_diameter_m'], 0.0, False, math.inf,
                 'a diameter above 0 m')
        if not do > di:
            raise ValueError(f'{w}.weighed_coil.outer_diameter_m must be above its '
                             'inner_diameter_m')
        out[k] = {'mass_kg': m, 'outer_diameter_m': do, 'inner_diameter_m': di}
    return out


def check_packing(sc_valid, width_model, width_m):
    """Case-level rules of ``setup_check.along_coil.packing`` (SPEC30 package 3): a weighed
    coil gives a factor in (0.5, 1] at the case width; a lap gap entered here and the coil
    cooling's gap (``width_model.coil_thermal.interlayer_gap_m``) must not differ (R5: one
    source per number). Raises ValueError naming both keys."""
    pk = (((sc_valid or {}).get('along_coil')) or {}).get('packing')
    if pk is None:
        return
    if pk.get('weighed_coil') is not None:
        wc = pk['weighed_coil']
        phi = weighed_factor(wc, width_m)
        if phi > 1.0:
            raise ValueError(f'{WHERE}.packing.weighed_coil: the coil weighs more than a solid '
                             'coil of these sizes: check the mass, the diameters and the width '
                             f'(pass.width_m); a solid coil would weigh {sc._g(wc["mass_kg"] / phi)} '
                             'kg')
        if not phi > PACKING_FACTOR_RANGE[0]:
            raise ValueError(f'{WHERE}.packing.weighed_coil gives a packing factor of '
                             f'{sc._g(phi)}, not credible (at most half of the coil metal): '
                             'check the mass, the diameters and the width (pass.width_m)')
    ct = (width_model or {}).get('coil_thermal')
    g = (ct or {}).get('interlayer_gap_m')
    if pk.get('lap_gap_m') is not None and g is not None and g != pk['lap_gap_m']:
        raise ValueError(f'{WHERE}.packing.lap_gap_m and width_model.coil_thermal.'
                         'interlayer_gap_m differ; enter one gap between the laps')


def weighed_factor(wc, width_m):
    """phi = m / (rho pi (R^2 - r^2) b) of a weighed coil [derived in SPEC30]; rho the tool's
    2700 kg/m3 (``strip_buckling.ALUMINIUM_DENSITY_KG_M3``, a value from memory)."""
    from .strip_buckling import ALUMINIUM_DENSITY_KG_M3
    R, r = wc['outer_diameter_m'] / 2.0, wc['inner_diameter_m'] / 2.0
    return wc['mass_kg'] / (ALUMINIUM_DENSITY_KG_M3 * math.pi * (R * R - r * r) * width_m)


def packing_factor(packing, h, width_m=None):
    """(phi, basis words) of a coil wound at gauge ``h`` (SPEC30 package 3): the entered
    factor (the same for every coil), h / (h + g) for a lap gap g (a thinner coil packs less),
    or a weighed coil's m / (rho pi (R^2 - r^2) b), taken for every coil of the block."""
    if packing.get('packing_factor') is not None:
        phi = packing['packing_factor']
        return phi, (f'the value you entered, {sc._g(phi)}, for every coil')
    if packing.get('lap_gap_m') is not None:
        g = packing['lap_gap_m']
        return h / (h + g), (f'h / (h + g) with the gap between the laps you entered, '
                             f'{sc.q(g, "m")}, at the gauge the coil is wound at')
    from .strip_buckling import ALUMINIUM_DENSITY_KG_M3
    wc = packing['weighed_coil']
    phi = weighed_factor(wc, width_m)
    return phi, (f'm / (rho pi (R^2 - r^2) b) of the coil you weighed ({sc._g(wc["mass_kg"])} '
                 f'kg on {sc.q(wc["outer_diameter_m"], "m")} and '
                 f'{sc.q(wc["inner_diameter_m"], "m")}, width {sc.q(width_m, "m")}), with '
                 f'{sc._g(ALUMINIUM_DENSITY_KG_M3)} kg/m³ for aluminium (the tool\'s value, '
                 'from memory), taken for every coil of the block')


# ============================================================================== words
def length_words(x):
    return f'{sc._g(x)} m'


def time_words(t):
    """Seconds, with minutes beside above two minutes."""
    return f'{sc._g(t)} s ({sc._g(t / 60.0)} min)' if t > 120.0 else f'{sc._g(t)} s'


def speed_words(u):
    """m/s with m/min beside (the plant reads m/min)."""
    return f'{sc._g(u)} m/s ({sc._g(u * 60.0)} m/min)'


def _join(items):
    items = list(items)
    if len(items) <= 1:
        return ''.join(items)
    return ', '.join(items[:-1]) + ' and ' + items[-1]


def missing_words(missing):
    return _join(f'{m["name"]} ({m["key"]})' for m in missing)


# ============================================================================== inputs
def resolve(ac, case, first_is_case_pass):
    """The values the timeline uses, where each comes from, and the missing ones (L20)."""
    reels = ((case.get('foil_gauge_control') or {}).get('reels') or {})
    vals, used, missing, notes = {}, [], [], []

    def use(key, value, source):
        vals[key] = value
        used.append({'key': f'{WHERE}.{key}' if source == 'entered' else source,
                     'name': NAMES.get(key, key), 'value': value, 'unit': UNITS.get(key, ''),
                     'source': source, 'for': key})

    for k in ('thread_speed_m_s', 'thread_length_m', 'tension_on_time_s', 'tail_speed_m_s',
              'tail_length_m', 'heel_wraps'):
        if ac[k] is None:
            vals[k] = None
            missing.append({'key': f'{WHERE}.{k}', 'name': NAMES[k]})
        else:
            use(k, ac[k], 'entered')
    for side in ('up', 'down'):
        rate, time = f'ramp_{side}_m_s2', f'ramp_{side}_time_s'
        if ac[rate] is not None:
            vals[f'ramp_{side}'] = ('rate', ac[rate])
            use(rate, ac[rate], 'entered')
        elif ac[time] is not None:
            vals[f'ramp_{side}'] = ('time', ac[time])
            use(time, ac[time], 'entered')
        else:
            vals[f'ramp_{side}'] = None
            missing.append({'key': f'{WHERE}.{rate} or {WHERE}.{time}',
                            'name': NAMES[f'ramp_{side}']})
    for side in ('entry', 'exit'):
        k = f'{side}_core_radius_m'
        reel = reels.get(side) if isinstance(reels, dict) else None
        if ac[k] is not None:
            use(k, ac[k], 'entered')
        elif reel is not None and reel.get('core_radius_m') is not None:
            src = f'foil_gauge_control.reels.{side}.core_radius_m'
            use(k, reel['core_radius_m'], src)
            notes.append(f'The {side} core radius is {src}, since {WHERE}.{k} is null.')
        else:
            vals[k] = None
            missing.append({'key': f'{WHERE}.{k}', 'name': NAMES[k]})
    k = 'entry_coil_radius_m'
    d = (case.get('kinematics') or {}).get('entry_coil_diameter_m')
    if ac[k] is not None:
        use(k, ac[k], 'entered')
    elif first_is_case_pass and d is not None:
        use(k, d / 2.0, 'kinematics.entry_coil_diameter_m / 2')
        notes.append(f'The entry coil radius is half of kinematics.entry_coil_diameter_m (the '
                     f'coil entered for the pass under study), since {WHERE}.{k} is null.')
    else:
        vals[k] = None
        missing.append({'key': f'{WHERE}.{k}', 'name': NAMES[k] + (
            ' of the first pass of the block (the coil diameter under the pass\'s kinematics '
            'is the pass under study\'s)' if d is not None else '')})
    return vals, used, missing, notes


# ============================================================================== timeline
def _ramp(spec, du):
    """(rate, time, how) of a ramp over the speed change ``du`` >= 0: from the rate entered, or
    from the time entered (rate du / t, which is zero for no speed change)."""
    kind, x = spec
    if kind == 'rate':
        return x, du / x, 'rate entered'
    return du / x, x, 'time entered'


def _not(status, sentence, **extra):
    return dict({'status': status, 'sentence': sentence, 'sentences': [sentence]}, **extra)


def timeline(pass_row, inputs, coil, packing=None):
    """The timeline of one pass. ``pass_row``: ``{'label', 'src', 'run_speed_m_s'}`` (``src``
    the route's pass with its gauges); ``inputs``: the values of ``resolve``; ``coil``:
    ``{'entry_coil_radius_m', 'entry_core_radius_m', 'exit_core_radius_m'}``; ``packing``
    (SPEC30 package 3): None for a solid coil (today's expressions, unchanged), else
    ``{'entry', 'exit', 'basis', 'provenance'}`` with phi of the entry and the exit coil."""
    name = sc.pass_name(pass_row['label'], pass_row['src'], pass_row.get('is_case_pass'))
    H = pass_row['src']['entry_thickness_m']
    h = pass_row['src']['exit_thickness_m']
    if not (H > 0 and h > 0):
        raise ValueError(f'the gauges of {name} must be above zero')
    u = pass_row['run_speed_m_s']
    u_th, u_t = inputs['thread_speed_m_s'], inputs['tail_speed_m_s']
    if u_th > u or u_t > u:
        which = (f'the thread speed of {speed_words(u_th)}' if u_th > u
                 else f'the tail speed of {speed_words(u_t)}')
        return _not('NOT_COMPUTED_SPEED_ABOVE_RUN',
                    f'The coil timeline of {name} is not computed: {which} is above its run '
                    f'speed of {speed_words(u)}.')
    R_u, r_u = coil['entry_coil_radius_m'], coil['entry_core_radius_m']
    r_c = coil['exit_core_radius_m']
    if not R_u > r_u:
        return _not('NOT_COMPUTED_COIL_TOO_SHORT',
                    f'The coil timeline of {name} is not computed: its entry coil radius of '
                    f'{sc.q(R_u, "m")} is not above the entry core radius of {sc.q(r_u, "m")}, '
                    'so the coil holds no strip.')
    n = inputs['heel_wraps']
    if packing is None:
        L_in = math.pi * (R_u * R_u - r_u * r_u) / H
        heel_in = 2.0 * math.pi * n * (r_u + n * H / 2.0)
    else:                                                   # SPEC30 package 3
        p_in, p_out = packing['entry'], packing['exit']
        L_in = p_in * math.pi * (R_u * R_u - r_u * r_u) / H
        heel_in = 2.0 * math.pi * n * (r_u + n * H / (2.0 * p_in))
    L_out = L_in * H / h
    heel_out = heel_in * H / h
    if heel_in > L_in:
        return _not('NOT_COMPUTED_COIL_TOO_SHORT',
                    f'The coil timeline of {name} is not computed: the {sc._g(n)} wraps of the '
                    f'heel hold more strip ({length_words(heel_in)} at entry) than the coil '
                    f'({length_words(L_in)}).')
    L_th, t_on, L_tail = inputs['thread_length_m'], inputs['tension_on_time_s'], \
        inputs['tail_length_m']
    a_up, t_up, how_up = _ramp(inputs['ramp_up'], u - u_th)
    a_dn, t_dn, how_dn = _ramp(inputs['ramp_down'], u - u_t)
    L_up = (u + u_th) * t_up / 2.0
    L_dn = (u + u_t) * t_dn / 2.0
    fixed = L_out - heel_out - L_th - u_th * t_on - L_tail     # left for ramps and run
    L_run = fixed - L_up - L_dn
    status, peak, u_top = 'COMPUTED', None, u
    if L_run < 0:
        if not (a_up > 0 and a_dn > 0):
            return _not('NOT_COMPUTED_COIL_TOO_SHORT',
                        f'The coil timeline of {name} is not computed: the coil is too short '
                        'for threading, tension, the ramps and the tail at these speeds.')
        p2 = (2.0 * fixed + u_th * u_th / a_up + u_t * u_t / a_dn) / (1.0 / a_up + 1.0 / a_dn)
        if not p2 >= max(u_th, u_t) ** 2:
            return _not('NOT_COMPUTED_COIL_TOO_SHORT',
                        f'The coil timeline of {name} is not computed: the coil is too short '
                        'for threading, tension, the ramps and the tail at these speeds.')
        peak = u_top = math.sqrt(p2)
        status = 'RUN_SPEED_NOT_REACHED'
        t_up, t_dn = (u_top - u_th) / a_up, (u_top - u_t) / a_dn
        L_up = (u_top + u_th) * t_up / 2.0
        L_dn = (u_top + u_t) * t_dn / 2.0
        L_run = 0.0
    t_run = L_run / u
    rows = [('threading', L_th, L_th / u_th, u_th, u_th),
            ('tension_on', u_th * t_on, t_on, u_th, u_th),
            ('ramp_up', L_up, t_up, u_th, u_top),
            ('steady', L_run, t_run, u_top, u_top),
            ('deceleration', L_dn, t_dn, u_top, u_t),
            ('tailout', L_tail, L_tail / u_t, u_t, u_t)]
    total_t = math.fsum(r[2] for r in rows)
    phases, x, t = [], 0.0, 0.0

    def r_entry(xo):            # entry coil after xo of exit strip rolled
        if packing is not None:
            return math.sqrt(R_u * R_u - h * xo / (p_in * math.pi))
        return math.sqrt(R_u * R_u - h * xo / math.pi)    # >= r_u + N H: the heel stays

    def r_exit(xo):
        if packing is not None:
            return math.sqrt(r_c * r_c + h * xo / (p_out * math.pi))
        return math.sqrt(r_c * r_c + h * xo / math.pi)

    for ph, L, dt, u0, u1 in rows:
        phases.append(_phase(ph, True, t, dt, L, h / H, L_out, total_t, u0, u1,
                             r_entry(x), r_entry(x + L), r_exit(x), r_exit(x + L)))
        x, t = x + L, t + dt
    R_heel = r_u + n * H if packing is None else r_u + n * H / p_in
    R_end = r_exit(L_out - heel_out)
    phases.append(_phase('heel', False, total_t, 0.0, heel_out, h / H, L_out, total_t, 0.0,
                         0.0, R_heel, R_heel, R_end, R_end))
    rem_in = (L_dn + L_tail) * h / H + heel_in
    R_tr = (math.sqrt(r_u * r_u + H * rem_in / math.pi) if packing is None
            else math.sqrt(r_u * r_u + H * rem_in / (p_in * math.pi)))
    t_tr = phases[PHASES.index('deceleration')]['start_time_s']
    trigger = {'entry_coil_radius_m': R_tr, 'height_above_core_m': R_tr - r_u,
               'wraps_of_entry_strip': (R_tr - r_u) / H, 'entry_length_left_m': rem_in,
               'exit_length_left_to_tail_end_m': L_dn + L_tail, 'time_s': t_tr,
               'heel_radius_m': R_heel}
    out = {'status': status, 'label': pass_row['label'], 'pass_name': name,
           'entry_thickness_m': H, 'exit_thickness_m': h, 'run_speed_m_s': u,
           'peak_exit_speed_m_s': peak, 'thread_speed_m_s': u_th, 'tail_speed_m_s': u_t,
           'coil': {'entry_coil_radius_m': R_u, 'entry_core_radius_m': r_u,
                    'exit_core_radius_m': r_c, 'entry_length_m': L_in, 'exit_length_m': L_out,
                    'heel_wraps': n, 'heel_entry_length_m': heel_in,
                    'heel_exit_length_m': heel_out, 'wound_exit_length_m': L_out - heel_out,
                    'exit_coil_radius_after_m': R_end},
           'ramps': {'up': {'rate_m_s2': a_up, 'time_s': t_up, 'exit_length_m': L_up,
                            'from': how_up},
                     'down': {'rate_m_s2': a_dn, 'time_s': t_dn, 'exit_length_m': L_dn,
                              'from': how_dn}},
           'phases': phases, 'total_time_s': total_t, 'slow_down_trigger': trigger}
    if packing is not None:                                 # SPEC30 package 3 (added keys)
        out['coil']['packing'] = dict(packing)
        out['coil']['solid_exit_length_m'] = math.pi * (R_u * R_u - r_u * r_u) / h
    out['sentences'] = _sentences(out, name)
    out['sentence'] = out['sentences'][0]
    return out


def _phase(ph, rolled, t0, dt, L, h_over_H, L_out, total_t, u0, u1, re0, re1, rx0, rx1):
    return {'phase': ph, 'words': PHASE_WORDS[ph], 'rolled': rolled,
            'start_time_s': t0, 'end_time_s': t0 + dt, 'duration_s': dt,
            'exit_length_m': L, 'entry_length_m': L * h_over_H,
            'exit_length_share': L / L_out, 'time_share': dt / total_t,
            'start_exit_speed_m_s': u0, 'end_exit_speed_m_s': u1,
            'start_entry_coil_radius_m': re0, 'end_entry_coil_radius_m': re1,
            'start_exit_coil_radius_m': rx0, 'end_exit_coil_radius_m': rx1}


def _sentences(tl, name):
    ph = {p['phase']: p for p in tl['phases']}
    c, tr, rp = tl['coil'], tl['slow_down_trigger'], tl['ramps']
    u, u_th, u_t = tl['run_speed_m_s'], tl['thread_speed_m_s'], tl['tail_speed_m_s']
    out = []
    if tl['status'] == 'RUN_SPEED_NOT_REACHED':
        out.append(f'On {name}, the coil is too short to reach the run speed of '
                   f'{speed_words(u)} with these ramps; it peaks at '
                   f'{speed_words(tl["peak_exit_speed_m_s"])}.')
    else:
        out.append(f'On {name}, the coil holds {length_words(c["exit_length_m"])} '
                   f'of exit strip ({length_words(c["entry_length_m"])} at entry) and takes '
                   f'{time_words(tl["total_time_s"])} from threading to the end of the tail; '
                   f'{sc._g(100 * ph["steady"]["exit_length_share"])} % of it is rolled at the '
                   f'run speed of {speed_words(u)}.')
    top = tl['peak_exit_speed_m_s'] or u
    out.append(f'Speeding up from {speed_words(u_th)} to {speed_words(top)} takes '
               f'{time_words(rp["up"]["time_s"])} and {length_words(rp["up"]["exit_length_m"])} '
               f'of strip; slowing down to {speed_words(u_t)} takes '
               f'{time_words(rp["down"]["time_s"])} and '
               f'{length_words(rp["down"]["exit_length_m"])}.')
    out.append(f'The slow-down starts when the entry coil is down to a radius of '
               f'{sc.q(tr["entry_coil_radius_m"], "m")}, {sc.q(tr["height_above_core_m"], "m")} '
               f'above the core ({sc._g(tr["wraps_of_entry_strip"])} wraps of the entry strip), '
               f'at {time_words(tr["time_s"])}; then '
               f'{length_words(tr["exit_length_left_to_tail_end_m"])} of exit strip remain to '
               f'the end of the tail and {sc._g(c["heel_wraps"])} wraps stay on the spool.')
    out.append(f'On {name}, the exit coil ends at a radius of '
               f'{sc.q(c["exit_coil_radius_after_m"], "m")} on its '
               f'{sc.q(c["exit_core_radius_m"], "m")} core.')
    return out


# ============================================================================== block
def _checked(case):
    """The checked passes of the set-up check (as ``setup_check.section``)."""
    from . import reject_register as rr
    s = case['setup_check']
    pid = s['product'] or case['material'].get('product')
    doubled, _ = rr.last_pass_doubled(pid, case)
    passes, _, _ = sc.route(case, s)
    return passes[:-1] if doubled == 'yes' else list(passes)


def _run_speed(case, p):
    return (case['pass']['exit_speed_m_s'] if p['is_case_pass']
            else p['src']['exit_speed_m_s'])


def section(case, checked=None):
    """``setup_check.along_coil`` for the effective case ``case``; ``checked``: the checked
    passes of the set-up check (formed here when None)."""
    ac = (case.get('setup_check') or {}).get('along_coil')
    if ac is None:
        return bproc.not_supplied(f'{WHERE} is null or absent')
    if checked is None:
        checked = _checked(case)
    labels = [p['label'] for p in checked]
    by_label = {p['label']: p for p in checked}
    sel = ac['passes']
    if sel == 'last_checked':
        chosen = labels[-1:]
    elif sel == 'all':
        chosen = list(labels)
    else:
        chosen = list(sel)
    in_route = [x for x in chosen if x in by_label]
    first = by_label[in_route[0]] if in_route else None
    vals, used, missing, notes = resolve(ac, case, bool(first and first['is_case_pass']))
    passes, sentences = {}, [STATEMENT, RAMP_SENTENCE]
    chain = labels[labels.index(in_route[0]):labels.index(in_route[-1]) + 1] if in_route else []
    radius = vals.get('entry_coil_radius_m')
    pk = ac.get('packing')                                   # SPEC30 package 3
    for lab in chain:
        p = by_label[lab]
        name = sc.pass_name(lab, p['src'], p.get('is_case_pass'))
        if missing:
            tl = _not('NOT_COMPUTED_NEEDS_INPUT', f'The coil timeline of {name} is not '
                      f'computed: it needs {missing_words(missing)}.', missing=list(missing))
        elif radius is None:
            tl = _not('NOT_COMPUTED_COIL_TOO_SHORT',
                      f'The coil timeline of {name} is not computed: the coil left from the '
                      'pass before it is used up by the heel.')
        else:
            row = {'label': lab, 'src': p['src'], 'run_speed_m_s': _run_speed(case, p)}
            coil = {'entry_coil_radius_m': radius,
                    'entry_core_radius_m': vals['entry_core_radius_m'],
                    'exit_core_radius_m': vals['exit_core_radius_m']}
            try:
                tl = timeline(row, vals, coil, _packing_of(pk, p, case))
            except bproc.SECTION_ERRORS as exc:
                tl = dict(bproc.failed(f'{WHERE} of {name}', exc), sentences=[], sentence='')
        radius = (_next_radius(vals, p, radius, _packing_of(pk, p, case)) if not missing
                  else None)
        if lab in chosen:
            passes[lab] = {'label': lab, 'pass_name': name, 'status': tl['status'],
                           'timeline': tl}
            sentences += tl.get('sentences') or []
    for lab in chosen:
        if lab not in by_label:
            s = (f'The pass {lab} is not a checked pass (the doubled last pass is not '
                 'checked), so it has no coil timeline.')
            passes[lab] = {'label': lab, 'pass_name': lab, 'status': 'NOT_A_CHECKED_PASS',
                           'timeline': _not('NOT_A_CHECKED_PASS', s)}
            sentences.append(s)
    if not chosen:
        sentences.append('No pass is left to check, so no pass has a coil timeline.')
    order = [x for x in labels + chosen if x in passes]
    passes = {k: passes[k] for k in dict.fromkeys(order)}
    computed = [k for k, v in passes.items() if v['status'] in TIMELINE_STATUSES]
    later = [WHERE + '.' + k for k in LATER_KEYS if v_entered(ac, k)]
    basis = (list(BASIS) + notes + [OUT_OF_SCOPE_BASIS]
             + ([PACKING_BASIS, 'The packing factor used: ' + _packing_of(pk, by_label[in_route[0]],
                                                                    case)['basis']
                 + f' (provenance: {pk["provenance"]}).'] if pk is not None and in_route else [])
             + ([f'Kept for a later part of this block and not used by the timeline: '
                 f'{", ".join(later)}.'] if later else []))
    out = {'status': STATUS, 'not_supplied': False, 'pass_choice': sel,
           'pass_labels': list(passes), 'passes': passes,
           'inputs_used': used, 'missing': missing, 'roll_start': ac['roll_start'],
           'provenance': ac['provenance'], 'basis': basis,
           'flags': [FLAG] if computed else [], 'limitations': _limitations(pk, case),
           'ramp_sentence': RAMP_SENTENCE, 'statement': STATEMENT,
           'sentences': sentences, 'out_of_scope': list(OUT_OF_SCOPE)}
    json.dumps(out, allow_nan=False)
    return out


def _packing_of(pk, p, case):
    """The packing of one pass's coils (SPEC30 package 3), or None (solid, today): phi of the
    entry coil at the pass's entry gauge and of the exit coil at its exit gauge."""
    if pk is None:
        return None
    b = case['pass']['width_m']
    H, h = p['src']['entry_thickness_m'], p['src']['exit_thickness_m']
    p_in, basis = packing_factor(pk, H, b)
    p_out, _ = packing_factor(pk, h, b)
    return {'entry': p_in, 'exit': p_out, 'basis': basis, 'provenance': pk['provenance']}


def _limitations(pk, case):
    """The block's limitations; with packing entered the "no packing factor" sentence is
    replaced in the output (the constant keeps its text for the results without it)."""
    if pk is None:
        return list(LIMITATIONS)
    _, basis = packing_factor(pk, case['pass']['exit_thickness_m'], case['pass']['width_m'])
    return [LIMITATIONS[0], PACKING_SENTENCE.format(basis=basis)] + list(LIMITATIONS[2:])


def v_entered(ac, k):
    """A key read by a later part: the roll start counts as entered when it is not the
    default."""
    return ac[k] is not None and not (k == 'roll_start' and ac[k] == 'cold')


def _next_radius(vals, p, radius, packing=None):
    """The entry coil of the next pass: this pass's exit coil, by mass, wound on the entry core
    (None when the heel takes the whole coil). With ``packing`` (SPEC30 package 3) each coil
    takes its own phi: this pass's entry coil phi_in, the next pass's entry coil (wound at this
    pass's exit gauge) phi_out."""
    if radius is None:
        return None
    H, h = p['src']['entry_thickness_m'], p['src']['exit_thickness_m']
    r_u, n = vals['entry_core_radius_m'], vals['heel_wraps']
    if not (H > 0 and h > 0) or not radius > r_u:
        return None
    if packing is None:
        L_in = math.pi * (radius * radius - r_u * r_u) / H
        heel_in = 2.0 * math.pi * n * (r_u + n * H / 2.0)
    else:
        L_in = packing['entry'] * math.pi * (radius * radius - r_u * r_u) / H
        heel_in = 2.0 * math.pi * n * (r_u + n * H / (2.0 * packing['entry']))
    wound = (L_in - heel_in) * H / h
    if not wound > 0:
        return None
    if packing is None:
        return math.sqrt(r_u * r_u + h * wound / math.pi)
    return math.sqrt(r_u * r_u + h * wound / (packing['exit'] * math.pi))


def all_sentences(block):
    """Every plain sentence of the block (for the wording tests)."""
    if not isinstance(block, dict) or block.get('not_supplied') or block.get('status') == 'FAILED':
        return []
    out = list(block.get('sentences') or []) + list(block.get('out_of_scope') or [])
    out += list(block.get('limitations') or [])
    for p in (block.get('passes') or {}).values():
        out += p['timeline'].get('sentences') or []
    return out
