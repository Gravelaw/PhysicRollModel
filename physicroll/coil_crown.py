"""Along the coil, part 4 (SPEC25 package 6): roll crown and bending along the coil.

Per pass of ``setup_check.along_coil.passes`` and per friction end of its speed states
(``coil_states``: friction held, the tool's unfitted placeholder law, the load-sharing law when
it is entered, the law you entered) whose heat is defined over the whole timeline:

1. **Heat history.** Thermal segments from the coil timeline: threading and tension coming on
   at the thread speed, each ramp in ``RAMP_SEGMENTS`` parts each at its middle speed, the run,
   the tail at the tail speed. The bite heat per width and the roll's share of it at each of
   these speeds are SOLVED at that speed through the speed states' own helper
   (``coil_states.PassStates.heat``: the end's friction, the pass's roll-gap model, the
   engine's heating row and ``band_width.thermal_heat_inputs``); nothing is interpolated
   between the speed states' grid speeds (SPEC25 A6 (f); the measured interpolation error is in
   the basis). The strip position, coolant and nozzle levels of the case with the healthy header
   (every nozzle at 1, as the roll stack's ``healthy_radius_growth_m``).
2. **Transient.** ``roll_thermal.simulate`` on the width section's grid, step and ends
   (``band_width._Thermal``: ``kw`` and ``numerics``), from a roll at the coolant temperature
   (``roll_start: 'cold'``) or from the steady state at run heat (``'steady'``); record times
   every ``RECORD_STEP_S`` inside the threading, tension coming on, ramps and tail, every
   ``RUN_RECORD_STEP_S`` in the run, and at every phase boundary.
3. **Stack times.** The phase boundaries and the first recorded times at which the crown has
   moved by a further ``1/STACK_FRACTION`` of its range over the coil since the last stack time.
4. **Stack.** ``band_roll_stack.along_history`` at the stack times, both levels, the base state
   with the centre gauge held at the run gauge (the reading "if the gauge is held at the run
   gauge" of the speed states, SPEC25 A6 (b)), the bending for a flat low-order profile with the
   section's held quantity and its range rule.
5. **Force.** With friction held the strip law is the run state's at every speed (exact:
   speed does not reach the roll gap). At a law end the strip law at each stack time is the
   bite derived at that time's speed at the end's friction, with the run gauges (the reading
   "if the gauge is held at the run gauge"): force, strip stiffness and bite half-length of that
   bite (``law_bites``; the package text's approximation, the run state's stiffness and
   half-length kept, measured 8 to 9 kN per chock off at the test fixture's thread speed of
   5 m/s and 13 to 23 kN at 4 m/s, above its 1 kN).
   The feedback stiffness of each level is the run state's (C5) throughout.

Bending against the bender range (the set-up table's rule, SPEC24 A9 (h)): a search found
inside the entered range is within it, with the room to its nearer end; a search that ends
beyond the entered range is outside it by an amount not known; beyond the roll model's own
search range (no range entered) there is no value and no limit. Margins only against an entered
range; kiss changes as intervals between consecutive stack times, never a root (L3).

Cost (measured, hand-back of package 6): the transient and the stack run in the set-up check's
spawn pool, the transients one job per pass and end, the stack one job per pass, end and level
(``setup_check.run_jobs``).

Errors (L6): each pass, end and level fails alone; a refused state is never filled from another
end (L15); a level whose base state did not converge reads not assessed at that time."""
import json
import math

from . import band_process as bproc
from . import coil_course as cc
from . import setup_check as sc

RAMP_SEGMENTS = 10          # [D, SPEC25: analyst choice] parts of each ramp (section 0 item 4)
RECORD_STEP_S = 5.0         # [D, SPEC25: analyst choice] records inside threading, ramps, tail
RUN_RECORD_STEP_S = 30.0    # [D, SPEC25: analyst choice] records in the run
STACK_FRACTION = 8          # [D, SPEC25: analyst choice] a stack time per eighth of the crown range
LEVELS = ('pointwise', 'kernel')
PASS_STATUSES = ('COMPUTED', 'NOT_ASSESSABLE', 'NOT_COMPUTED_NO_TIMELINE',
                 'NOT_COMPUTED_NO_STATE', 'NOT_A_CHECKED_PASS', 'FAILED')
END_STATUSES = ('COMPUTED', 'NOT_FORMED_BITE_REFUSED_AT_LOW_SPEED',
                'NOT_FORMED_OUTSIDE_LAW_RANGE', 'NOT_FORMED_HEAT_NOT_AVAILABLE', 'FAILED')
ROW_STATUSES = ('WITHIN_RANGE', 'OUTSIDE_AMOUNT_NOT_KNOWN', 'NO_RANGE_ENTERED',
                'NOT_ASSESSABLE')
SUMMARY_STATUSES = ('WITHIN_RANGE_THROUGHOUT', 'OUTSIDE_RANGE_AT_SOME_TIME',
                    'NOT_ASSESSED_AT_SOME_TIME', 'NO_RANGE_ENTERED', 'NOT_DEFINED')
BEYOND = ('BEYOND_MAXIMUM_BENDING', 'BEYOND_MINIMUM_BENDING')
TIME_SENTENCE = ('The roll temperature is a time simulation; the roll gap at each speed is '
                 'solved as if steady.')
HELD_SENTENCE = ('The roll stack at each time holds the centre gauge at the run gauge (the '
                 'reading "if the gauge is held at the run gauge"); the bending for a flat strip '
                 'holds what the roll model holds when an actuator moves ({held}).')
HEAT_SENTENCE = ('The bite heat of each part of the coil is solved at its own speed (each ramp in '
                 '{n} parts, each at its middle speed); nothing is read between the speeds of the '
                 'speed states.')
NO_CAMBER = ('the roll stack does not include the thermal camber '
             '(width_model.roll_stack.include_thermal_camber)')
START_WORDS = {'cold': 'From the cold start', 'steady': 'From a roll already at its steady '
               'run temperature',
               # SPEC30 package 5 (filled with the minutes and on or off)
               'after_standstill': 'From rolls that stood {n} min with the coolant {coolant} '
                                   'after running warm'}
# SPEC30 package 5: the sink of the standstill with the sprays off is the coolant temperature
# (the roll model has no separate air temperature) [D, SPEC30: analyst choice]
STANDSTILL_BASIS = (
    'The roll cools in the standstill with no bite heat; with the coolant off only the '
    'header\'s background coefficient (background_htc_w_m2k) cools it, toward the coolant '
    'temperature (the roll model has no separate air temperature) [D, SPEC30: analyst choice]; '
    'published: rolls need 5 to 10 coils to settle after a roll change or a long stop '
    '[P4-US121 EX], a reference.')
HELD_WORDS = {'screw_load': 'the screw load', 'screw_position': 'the screw position',
              'centre_gauge': 'the centre gauge'}
BASIS = (
    'Roll crown along the coil [SPEC25 package 6]: roll_thermal.simulate through the coil '
    'timeline on the width section\'s grid, time step and barrel ends, the healthy header '
    '(every nozzle at 1) at the case\'s strip position and coolant; threading and tension coming '
    'on at the thread speed, each ramp in 10 parts at their middle speeds, the run, the tail at '
    'the tail speed [D, SPEC25: analyst choice; refinement in section 0 item 4]; records every '
    '5 s inside threading, ramps and tail, every 30 s in the run, and at every phase boundary '
    '[D, SPEC25: analyst choice].',
    'Heat of each part: solved at that part\'s speed with the friction end\'s friction, the '
    'pass\'s roll-gap model and the engine\'s heating row; the heat per width and the roll\'s '
    'share as the width section takes them (band_width.thermal_heat_inputs); not interpolated '
    'between the speed states\' grid speeds (SPEC25 A6 (f)). With friction held the heat per '
    'width over the speed is the same at every speed to within rounding (measured: 2e-16 '
    'relative); at a law end a straight line between the grid speeds would miss it by up to '
    '0.85 % (measured on the test fixture). With roll-end heaters the strip\'s heat share at a '
    'law end does not include their heat (flagged, as in the speed states); the heaters '
    'themselves act in the transient as in the width section.',
    'Stack times: every phase boundary and the first record at which the crown has moved by a '
    'further eighth of its range over the coil since the last stack time [D, SPEC25: analyst '
    'choice; section 0 item 5].',
    'Roll stack at each stack time: band_roll_stack.along_history, the stack of the section with '
    'the transient\'s healthy radius growth as its thermal camber, the base state with the centre '
    'gauge held at the run gauge, the bending for a flat low-order profile with the section\'s '
    'held quantity over the section\'s range (the bending range you entered, else the roll '
    'model\'s own search range of -500 to +500 kN per chock); each time starts from the '
    'previous time\'s base state.',
    'Strip law of the roll stack at each stack time: with friction held the run state\'s (speed '
    'does not reach the roll gap); at a law end the bite derived at that time\'s speed at the '
    'end\'s friction with the run gauges and tensions (its force, strip stiffness and bite '
    'half-length): keeping the run state\'s stiffness and half-length with the law\'s force was '
    'measured 8 to 9 kN per chock off on the test fixture (F2 at its thread speed of 5 m/s; 13 '
    'to 23 kN at 4 m/s). The feedback '
    'stiffness of each level is the run state\'s throughout.',
    'Bending against the bender range (the set-up table\'s rule): found inside the range you '
    'entered: within it, the room to the nearer end; the search ends beyond that range: outside '
    'it by an amount not known; beyond the roll model\'s own range: no value. Whether the work '
    'rolls touch outside the strip changes between two consecutive stack times; no time inside '
    'that interval is searched.',
)
LIMITATIONS = (
    'The roll temperature is a time simulation with the bite heat of quasi-static speed states '
    'and the healthy header; no plant thermal crown against time is published to check it.',
    'The roll stack at each time is solved as if steady with the crown of that time; the '
    'feedback stiffness of each level is the run state\'s at every speed.',
)


# ============================================================================== words
def kn(v):
    return sc.q(v, 'N')


def um(v):
    return f'{sc._g(v * 1e6)} µm'


def at_words(t, phase):
    return f'{cc.time_words(t)} ({cc.PHASE_WORDS[phase]})'


def times_words(rows):
    return cc._join([at_words(r['time_s'], r['phase']) for r in rows])


# ============================================================================== timeline
def phase_at(tl, t):
    """``(phase, point, exit speed)`` at time ``t`` of a timeline: the phase whose interval
    (start, end] holds ``t`` (``threading`` at 0), ``point`` 'start', 'end' or 'inside'; the speed
    linear inside a ramp."""
    rolled = [p for p in tl['phases'] if p['rolled'] and p['duration_s'] > 0]
    ph = rolled[0]
    for p in rolled:
        if p['start_time_s'] < t <= p['end_time_s'] or (t <= p['start_time_s'] and p is ph):
            ph = p
            if t > p['start_time_s']:
                break
    t0, t1 = ph['start_time_s'], ph['end_time_s']
    point = 'start' if t <= t0 else ('end' if t >= t1 else 'inside')
    s = min(1.0, max(0.0, (t - t0) / (t1 - t0))) if t1 > t0 else 1.0
    u = ph['start_exit_speed_m_s'] + s * (ph['end_exit_speed_m_s'] - ph['start_exit_speed_m_s'])
    if point == 'end':
        u = ph['end_exit_speed_m_s']
    elif point == 'start':
        u = ph['start_exit_speed_m_s']
    return ph['phase'], point, u


def segments(tl, n=RAMP_SEGMENTS):
    """The thermal segments of a timeline: ``[(phase, duration_s, exit speed)]``, each ramp in
    ``n`` parts at their middle speeds, phases of no duration left out."""
    out = []
    for p in tl['phases']:
        if not p['rolled'] or not p['duration_s'] > 0:
            continue
        u0, u1, d = p['start_exit_speed_m_s'], p['end_exit_speed_m_s'], p['duration_s']
        if p['phase'] in ('ramp_up', 'deceleration') and u0 != u1:
            for i in range(n):
                out.append((p['phase'], d / n, u0 + (u1 - u0) * (i + 0.5) / n))
        else:
            out.append((p['phase'], d, u0))
    return out


def record_times(tl):
    """Record times: every ``RECORD_STEP_S`` inside threading, tension on, ramps and tail, every
    ``RUN_RECORD_STEP_S`` in the run, and every phase boundary."""
    ts = {0.0}
    for p in tl['phases']:
        if not p['rolled'] or not p['duration_s'] > 0:
            continue
        t0, t1 = p['start_time_s'], p['end_time_s']
        step = RUN_RECORD_STEP_S if p['phase'] == 'steady' else RECORD_STEP_S
        k = 1
        while t0 + k * step < t1 - 1e-6:
            ts.add(t0 + k * step)
            k += 1
        ts.update((t0, t1))
    return sorted(ts)


def boundaries(tl):
    return sorted({0.0} | {p[k] for p in tl['phases'] if p['rolled'] and p['duration_s'] > 0
                           for k in ('start_time_s', 'end_time_s')})


def stack_times(times, crowns, bounds, fraction=STACK_FRACTION):
    """The phase boundaries and the first records at which the crown has moved by a further
    ``1/fraction`` of its range over the coil since the last stack time (in time order)."""
    rng = max(crowns) - min(crowns)
    chosen, last = [], None
    bset = set(bounds)
    for t, c in zip(times, crowns):
        if t in bset or last is None:
            chosen.append(t)
            last = c
        elif rng > 0 and abs(c - last) >= rng / fraction:
            chosen.append(t)
            last = c
    return chosen


# ============================================================================== jobs (pool)
def thermal(case, run_heat):
    """``(th, healthy levels, steady state)``: the width section's thermal problem of the pass at
    run heat (``band_width._Thermal``, the ONE place its grid, ends and header are formed) and
    the healthy header's steady state, as the width section forms ``healthy_radius_growth_m``."""
    from . import band_width as bw
    th = bw._Thermal(case, case['width_model'], run_heat[0], run_heat[1])
    levels = [1.0] * th.count                      # the healthy header
    return th, levels, th.steady(levels)


def transient_job(args):
    """One pass and end: the roll-temperature transient through the coil (module level, so the
    spawn pool can run it). Returns the records (time, crown) and the radius growth at each
    record, the steady state at run heat (crown and growth) and the solver's own figures."""
    from . import roll_thermal as rt
    case, segs, run_heat, roll_start, records, numerics = (
        args[k] for k in ('case', 'segments', 'run_heat', 'roll_start', 'records', 'numerics'))
    th, levels, steady = thermal(case, run_heat)
    stopped = None
    if roll_start == 'after_standstill':      # SPEC30 package 5: the standstill first
        ss = args['standstill']
        dt0 = (numerics or {}).get('time_step_s') or th.numerics['time_step_s']
        th.bite_heat, th.fraction = 0.0, run_heat[1]
        stop_levels = levels if ss['coolant'] == 'on' else [0.0] * th.count
        stopped = rt.simulate(th.roll, th.header, [th.segment(stop_levels, ss['duration_s'])],
                              initial=steady, time_step_s=dt0,
                              record_times_s=[ss['duration_s']], **th.kw)
    pieces = []
    for duration, q, f in segs:
        th.bite_heat, th.fraction = q, f
        pieces.append(th.segment(levels, duration))
    th.bite_heat, th.fraction = run_heat
    dt = (numerics or {}).get('time_step_s') or th.numerics['time_step_s']
    # the segments add up to the timeline's end to within rounding: the last record is taken
    # at the simulated end (the records keep the timeline's times)
    total = math.fsum(s.duration_s for s in pieces)
    sim = rt.simulate(th.roll, th.header, pieces,
                      initial=('uniform_coolant' if roll_start == 'cold' else
                               stopped if stopped is not None else steady),
                      time_step_s=dt, record_times_s=[min(t, total) for t in records], **th.kw)
    if len(sim['snapshots']) != len(records):
        raise ArithmeticError('the transient did not record every time asked for')
    extra = ({} if stopped is None else
             {'crown_at_end_of_standstill_m': stopped['snapshots'][-1]['thermal_crown_m']})
    return {**extra, 'z_m': list(sim['z_m']), 'strip_centre_m': th.centre,
            'times_s': list(records),
            'crowns_m': [s['thermal_crown_m'] for s in sim['snapshots']],
            'growths_m': [s['radius_growth_m'] for s in sim['snapshots']],
            'steady_crown_m': steady['thermal_crown_m'],
            'steady_growth_m': steady['radius_growth_m'],
            'relative_energy_residual': sim['relative_energy_residual'],
            'time_step_s': dt, 'internal_time_step_cap_s':
                sim['solver']['internal_time_step_cap_s'],
            'steps': sim['solver']['steps']}


def stack_job(args):
    """One pass, end and level: ``band_roll_stack.along_history`` at the stack times (module
    level, for the spawn pool)."""
    from . import band_roll_stack as brs
    return brs.along_history(args['case'], args['case']['width_model'], args['sp'],
                             {args['level']: args['k']}, brs.Force(args['force_n']),
                             args['z_m'], args['growths'], args['strip_centre_m'],
                             per_time=args['per_time'])


# ============================================================================== one pass
class _Not(ValueError):
    def __init__(self, status, sentence):
        super().__init__(sentence)
        self.status, self.sentence = status, sentence


def _k_by_level(state):
    """{level: feedback stiffness per width} of a state's roll stack (C5); a level that is not
    computed (not defined, not converged, full-length only) is None with its reason."""
    rs_ = sc._get(state, 'width', 'roll_stack')
    out, why = {}, {}
    for k in LEVELS:
        v = (rs_.get('levels') or {}).get(k) if isinstance(rs_, dict) else None
        if isinstance(v, dict) and v.get('status') == 'COMPUTED' and \
                v.get('feedback_stiffness_per_width_pa') is not None:
            out[k] = v['feedback_stiffness_per_width_pa']
        else:
            out[k] = None
            why[k] = ((v or {}).get('reason') or 'the level is not computed on this pass'
                      if isinstance(v, dict) else 'the level is not computed on this pass')
    return out, why


def prepare(case, p, ctx, ent):
    """What one pass's jobs need: the speed states' pass context (``PassStates``), the pass's
    bite and shape parameters rebuilt from its own state (the width section's arithmetic: the
    identity test), the levels' feedback stiffness (C5) and their reasons (``_Not`` with the
    pass's status when it cannot be formed)."""
    from . import band_width as bw
    from . import coil_states as cs
    name = ent['pass_name']
    tl = ent.get('timeline') or {}
    if tl.get('status') not in cc.TIMELINE_STATUSES:
        raise _Not('NOT_COMPUTED_NO_TIMELINE', f'The roll crown along the coil of {name} is not '
                   'computed: it needs the coil timeline of the pass.')
    st = ent.get('speed_states') or {}
    if st.get('status') != 'COMPUTED':
        raise _Not('NOT_COMPUTED_NO_STATE', f'The roll crown along the coil of {name} is not '
                   'computed: it needs the speed states of the pass.')
    w = case.get('width_model')
    if not isinstance(w, dict):
        raise _Not('NOT_ASSESSABLE', f'The roll crown along the coil of {name} is not '
                   'assessable: it needs the width model (width_model).')
    rsi = w.get('roll_stack')
    if not isinstance(rsi, dict):
        raise _Not('NOT_ASSESSABLE', f'The roll crown along the coil of {name} is not '
                   'assessable: it needs the roll stack (width_model.roll_stack).')
    if not rsi.get('include_thermal_camber'):
        raise _Not('NOT_ASSESSABLE', f'The roll crown along the coil of {name} is not '
                   f'assessable: {NO_CAMBER}.')
    if p['is_case_pass'] and w.get('bite_heat_per_width_w_m') is not None:
        raise _Not('NOT_ASSESSABLE', f'The roll crown along the coil of {name} is not '
                   'assessable: the bite heat is entered for the run '
                   '(width_model.bite_heat_per_width_w_m), so it is not known at the other '
                   'speeds of the coil.')
    base, why = sc._state_of(ctx, p)
    if base is None:
        raise _Not('NOT_COMPUTED_NO_STATE', f'The roll crown along the coil of {name} is not '
                   f'computed: {why}.')
    k_lv, k_why = _k_by_level(base)
    if all(v is None for v in k_lv.values()):
        raise _Not('NOT_ASSESSABLE', f'The roll crown along the coil of {name} is not '
                   'assessable: the roll stack has no computed level on this pass ('
                   + '; '.join(dict.fromkeys(k_why.values())) + ').')
    ps = cs.PassStates(case, p, base, sc._level_words(ctx, p))
    weff = ps.case['width_model']
    if ps.case['width_model'] is None or weff.get('roll_stack') is None:
        raise _Not('NOT_ASSESSABLE', f'The roll crown along the coil of {name} is not '
                   'assessable: it needs the roll stack (width_model.roll_stack).')
    bite = ps.cache.get(ps._q(ps.src), model=ps.model)
    sp, _ = bw.shape_params_or_none(ps.case, bite, weff)
    return ps, bite, sp, k_lv, k_why


def end_heat(ps, st, end, tl, n=RAMP_SEGMENTS):
    """Per friction end: the heat of every segment, solved at its speed, or the reason the end
    is not formed (a state refused anywhere on the timeline, named by its speeds; L15)."""
    segs = segments(tl, n)
    speeds = sorted({u for _, _, u in segs} | {tl['run_speed_m_s']})
    grid = [x for x in st['states'].get(end) or []]
    bad = [x for x in grid if x['status'] != 'COMPUTED']
    solved = {} if bad else {u: ps.heat(end, u) for u in speeds}
    bad += [x for x in solved.values() if x['status'] != 'COMPUTED']
    if bad:
        kinds = {x['status'] for x in bad}
        us = sorted({x['exit_speed_m_s'] for x in bad})
        where = (cc.speed_words(us[0]) if len(us) == 1 else
                 f'{len(us)} speeds from {cc.speed_words(us[0])} to {cc.speed_words(us[-1])}')
        if 'BITE_REFUSED' in kinds:
            status = 'NOT_FORMED_BITE_REFUSED_AT_LOW_SPEED'
            why = f'the roll-gap model refuses the pass at {where}'
        elif 'OUTSIDE_LAW_RANGE' in kinds:
            status = 'NOT_FORMED_OUTSIDE_LAW_RANGE'
            why = f'the law gives no friction at {where}'
        else:
            status = 'NOT_FORMED_HEAT_NOT_AVAILABLE'
            why = (f'the bite heat is not available at {where} ('
                   + '; '.join(dict.fromkeys(x.get('reason', '') for x in bad)) + ')')
        return {'status': status, 'refused_speeds_m_s': us, 'reason': why}
    run = solved[tl['run_speed_m_s']]
    return {'status': 'COMPUTED', 'segments': segs, 'heat': solved,
            'run_heat': (run['bite_heat_per_width_w_m'], run['roll_heat_fraction_per_roll']),
            'flags': sorted({f for x in solved.values() for f in x.get('flags') or []})}


def law_bites(ps, end, speeds):
    """At a law end, per stack time the strip law of the roll gap at that time's speed: the
    bite derived at the end's friction there (the pass's roll-gap model) and its shape
    parameters (``band_width.shape_params_or_none``), as the pool carries them. Measured on the
    test fixture (F2 at its thread speed of 5 m/s; at 4 m/s, the lowest speed the placeholder law
    has a state): keeping the run state's strip stiffness and bite half-length with the law's
    force moves the bending for a flat strip by 8.2 / -8.6 kN per chock (13.4 / -22.9 kN) at the
    two levels, above the 1 kN of SPEC25 package 6 item 5, so the bite is derived at every stack
    time. A speed the roll gap refuses: the end's not-formed record."""
    from . import band_roll_stack as brs
    from . import band_width as bw
    done, out = {}, []
    for u in speeds:
        if u not in done:
            first, solved = ps.solve(end, u)
            bite = None
            if solved is not None:
                try:
                    bite = ps.cache.get(ps._q(solved['src']), model=ps.model)
                except ValueError:
                    bite = None
            if bite is None:
                return {'status': ('NOT_FORMED_OUTSIDE_LAW_RANGE'
                                   if first.get('status') == 'OUTSIDE_LAW_RANGE'
                                   else 'NOT_FORMED_BITE_REFUSED_AT_LOW_SPEED'),
                        'refused_speeds_m_s': [u],
                        'reason': f'the roll-gap model refuses the pass at {cc.speed_words(u)}'}
            sp, _ = bw.shape_params_or_none(ps.case, bite, ps.case['width_model'])
            done[u] = {'sp': sp, 'bite': brs.Force(bite.separating_force_n)}
        out.append(done[u])
    return out


def _row(tl, t, crown, lv_row, brange, bsrc):
    phase, point, u = phase_at(tl, t)
    base = lv_row['base']
    bf = lv_row['bending_for_flat_low_order']
    conv = lv_row['converged']
    kiss = base.get('kiss_force_n') if conv else None
    out = {'time_s': t, 'phase': phase, 'point': point, 'exit_speed_m_s': u, 'crown_m': crown,
           'kiss_force_n': kiss, 'kiss_on': None if kiss is None else kiss > 0.0,
           'kiss_length_per_side_m': base.get('kiss_length_per_side_m') if conv else None,
           'bending_for_flat_n_per_chock': None, 'bending_search_status': bf.get('status'),
           'margin_to_range_n_per_chock': None, 'nearer_end': None}
    if bf.get('status') == 'FOUND':
        j = bf['bending_n_per_chock']
        out['bending_for_flat_n_per_chock'] = j
        if bsrc == 'mill_limits':
            lo, hi = brange
            m_lo, m_hi = j - lo, hi - j
            out.update(bending_status='WITHIN_RANGE', margin_to_range_n_per_chock=min(m_lo, m_hi),
                       nearer_end='lower' if m_lo < m_hi else 'upper')
        else:
            out['bending_status'] = 'NO_RANGE_ENTERED'
    elif bf.get('status') in BEYOND and bsrc == 'mill_limits':
        out['bending_status'] = 'OUTSIDE_AMOUNT_NOT_KNOWN'
        out['nearer_end'] = 'upper' if bf['status'] == 'BEYOND_MAXIMUM_BENDING' else 'lower'
    else:
        out['bending_status'] = 'NOT_ASSESSABLE'
        out['reason'] = (bf.get('sentence') or 'the bending for a flat strip was not found')
    return out


def _bending_words(r):
    if r['bending_status'] == 'OUTSIDE_AMOUNT_NOT_KNOWN':
        return ('above the bender range by an amount not known' if r['nearer_end'] == 'upper'
                else 'below the bender range by an amount not known')
    if r['bending_for_flat_n_per_chock'] is None:
        return 'not found'
    return f'{kn(r["bending_for_flat_n_per_chock"])} per chock'


def level_summary(rows, brange, bsrc, run_end_t):
    """The summary over the coil of one level's rows: status in words with the times named,
    the bending at the start and at the end of the run, its change over the coil, the smallest
    room to either end of the range with its time, the kiss changes as intervals."""
    found = [r for r in rows if r['bending_for_flat_n_per_chock'] is not None]
    outside = [r for r in rows if r['bending_status'] == 'OUTSIDE_AMOUNT_NOT_KNOWN']
    missing = [r for r in rows if r['bending_status'] == 'NOT_ASSESSABLE']
    if outside:
        status = 'OUTSIDE_RANGE_AT_SOME_TIME'
    elif missing:
        status = 'NOT_ASSESSED_AT_SOME_TIME'
    elif bsrc != 'mill_limits':
        status = 'NO_RANGE_ENTERED'
    else:
        status = 'WITHIN_RANGE_THROUGHOUT'
    out = {'status': status, 'run_end_time_s': run_end_t,
           'outside_times_s': [r['time_s'] for r in outside],
           'not_assessed_times_s': [r['time_s'] for r in missing]}
    first = rows[0] if rows else None
    end = next((r for r in rows if r['time_s'] == run_end_t), None)
    out['bending_at_start_n_per_chock'] = first['bending_for_flat_n_per_chock'] if first else None
    out['bending_at_run_end_n_per_chock'] = end['bending_for_flat_n_per_chock'] if end else None
    if found:
        js = [r['bending_for_flat_n_per_chock'] for r in found]
        out['bending_change_over_coil_n_per_chock'] = max(js) - min(js)
        if bsrc == 'mill_limits':
            out['change_share_of_range'] = (max(js) - min(js)) / (brange[1] - brange[0])
    room = [r for r in rows if r['margin_to_range_n_per_chock'] is not None]
    if room:
        c = min(room, key=lambda r: (r['margin_to_range_n_per_chock'], r['time_s']))
        out['closest_approach'] = {'margin_n_per_chock': c['margin_to_range_n_per_chock'],
                                   'time_s': c['time_s'], 'phase': c['phase'],
                                   'nearer_end': c['nearer_end']}
    trans = []
    for a, b in zip(rows, rows[1:]):
        if a['kiss_on'] is None or b['kiss_on'] is None or a['kiss_on'] == b['kiss_on']:
            continue
        trans.append({'change': 'start_touching' if b['kiss_on'] else 'stop_touching',
                      'from_time_s': a['time_s'], 'to_time_s': b['time_s'],
                      'from_phase': a['phase'], 'to_phase': b['phase']})
    out['kiss_transitions'] = trans
    ks = [r['kiss_on'] for r in rows if r['kiss_on'] is not None]
    out['kiss'] = ('ALWAYS_TOUCHING' if ks and all(ks) else 'NEVER_TOUCHING' if ks and not any(ks)
                   else 'CHANGES' if ks else 'NOT_KNOWN')
    return out


def _level_sentences(lv, names, brange, bsrc, start):
    nm = names.get(lv['level'], lv['level'])
    s = lv['summary']
    rows = lv['rows']
    lead = f'{nm[:1].upper()}{nm[1:]}'
    out = []
    j0, j1 = s['bending_at_start_n_per_chock'], s['bending_at_run_end_n_per_chock']
    rng_words = (f'the bender range you entered, {kn(brange[0])} to {kn(brange[1])} per chock'
                 if bsrc == 'mill_limits' else None)
    end = next((r for r in rows if r['time_s'] == s['run_end_time_s']), rows[-1])
    if j0 is not None and j1 is not None:
        t = (f'{lead}, {start[:1].lower()}{start[1:]} to the end of the run the bending that '
             f'keeps the low-order flatness flat moves from {kn(j0)} to {kn(j1)} per chock')
        if rng_words:
            t += f' ({sc._g(100 * abs(j1 - j0) / (brange[1] - brange[0]))} % of {rng_words})'
        out.append(t + '.')
    else:
        out.append(f'{lead}, the bending that keeps the low-order flatness flat is '
                   f'{_bending_words(rows[0])} at the start and {_bending_words(end)} at the end '
                   'of the run.')
    if s.get('closest_approach'):
        c = s['closest_approach']
        out.append(f'{lead}, its closest approach to the {c["nearer_end"]} end of the bender '
                   f'range is {kn(c["margin_n_per_chock"])} per chock, at '
                   f'{at_words(c["time_s"], c["phase"])}'
                   + (' (among the times with a value).' if s['status'] ==
                      'OUTSIDE_RANGE_AT_SOME_TIME' else '.'))
    if s['status'] == 'OUTSIDE_RANGE_AT_SOME_TIME':
        xs = [r for r in rows if r['bending_status'] == 'OUTSIDE_AMOUNT_NOT_KNOWN']
        out.append(f'{lead}, the bending for a flat strip lies outside the bender range by an '
                   f'amount not known at {times_words(xs)}: the search ends at the end of the '
                   'range you entered.')
    if s['status'] == 'NOT_ASSESSED_AT_SOME_TIME':
        xs = [r for r in rows if r['bending_status'] == 'NOT_ASSESSABLE']
        out.append(f'{lead}, the bending for a flat strip is not found at {times_words(xs)} ('
                   + '; '.join(dict.fromkeys(x.get('reason', '') for x in xs)) + ').')
    if s['status'] == 'WITHIN_RANGE_THROUGHOUT':
        out.append(f'{lead}, the bending for a flat strip stays within {rng_words}, at every '
                   'time computed.')
    if s['status'] == 'NO_RANGE_ENTERED':
        out.append(f'{lead}, no bender range is entered (mill_limits.bending_force_range_n_per_'
                   'chock), so the bending is shown without a limit.')
    if s['kiss'] == 'ALWAYS_TOUCHING':
        out.append(f'{lead}, the work rolls touch outside the strip at every time computed.')
    elif s['kiss'] == 'NEVER_TOUCHING':
        out.append(f'{lead}, the work rolls do not touch outside the strip at any time computed.')
    for k in s['kiss_transitions']:
        verb = 'start' if k['change'] == 'start_touching' else 'stop'
        out.append(f'{lead}, the work rolls {verb} touching outside the strip between '
                   f'{at_words(k["from_time_s"], k["from_phase"])} and '
                   f'{at_words(k["to_time_s"], k["to_phase"])}.')
    return out


def _crown_summary(tl, rec, steady_crown):
    """Crown at the start, at the end of the run and at the end of each ramp (as a share of the
    run's steady crown)."""
    times, crowns = rec['times_s'], rec['crowns_m']
    by_t = dict(zip(times, crowns))
    ph = {p['phase']: p for p in tl['phases']}
    out = {'crown_at_start_m': crowns[0], 'steady_crown_at_run_heat_m': steady_crown,
           'largest_crown_m': max(crowns),
           'crown_at_run_end_m': by_t.get(ph['steady']['end_time_s']),
           'ramps': []}
    for name in ('ramp_up', 'deceleration'):
        t = ph[name]['end_time_s']
        if ph[name]['duration_s'] > 0 and t in by_t:
            out['ramps'].append({'phase': name, 'time_s': t, 'crown_m': by_t[t],
                                 'share_of_steady_crown': (by_t[t] / steady_crown
                                                           if steady_crown else None)})
    return out


def pass_crown(case, p, ctx, ent, roll_start, workers=None):
    """``crown`` of one pass (see the module docstring); ``workers``: the processes of the pool
    (one: in this process)."""
    name = ent['pass_name']
    tl = ent['timeline']
    ps, bite, sp, k_lv, k_why = prepare(case, p, ctx, ent)
    st = ent['speed_states']
    n = RAMP_SEGMENTS
    ends = list(st['ends'])
    heats = {e: end_heat(ps, st, e, tl, n) for e in ends}
    formed = [e for e in ends if heats[e]['status'] == 'COMPUTED']
    records = record_times(tl)
    ac = (case.get('setup_check') or {}).get('along_coil') or {}
    stand = ({'duration_s': ac['standstill_s'], 'coolant': ac['coolant_during_standstill']}
             if roll_start == 'after_standstill' else None)          # SPEC30 package 5
    t_jobs = [{'case': ps.case, 'roll_start': roll_start, 'records': records, 'numerics': None,
               **({} if stand is None else {'standstill': stand}),
               'run_heat': heats[e]['run_heat'],
               'segments': [(d, heats[e]['heat'][u]['bite_heat_per_width_w_m'],
                             heats[e]['heat'][u]['roll_heat_fraction_per_roll'])
                            for _, d, u in heats[e]['segments']]} for e in formed]
    trans = sc.run_jobs(transient_job, t_jobs, workers or 1)
    bounds = boundaries(tl)
    brange, bsrc = _range(ps.case)
    f_run = ps.f_run
    s_jobs, plan = [], []
    out_ends = {}
    for e, tr in zip(formed, trans):
        times = stack_times(tr['times_s'], tr['crowns_m'], bounds)
        idx = [tr['times_s'].index(t) for t in times]
        per_time = None
        if e == 'friction_held':
            forces = [f_run] * len(times)
        else:
            per_time = law_bites(ps, e, [phase_at(tl, t)[2] for t in times])
            if isinstance(per_time, dict):          # refused at the speed of a stack time
                heats[e] = per_time
                continue
            forces = [x['bite'].separating_force_n for x in per_time]
        out_ends[e] = {'times': times, 'idx': idx, 'transient': tr, 'forces': forces}
        for lvl in LEVELS:
            if k_lv[lvl] is None:
                continue
            plan.append((e, lvl))
            s_jobs.append({'case': ps.case, 'sp': sp, 'level': lvl, 'k': k_lv[lvl],
                           'force_n': f_run, 'per_time': per_time,
                           'z_m': tr['z_m'], 'growths': [tr['growths_m'][i] for i in idx],
                           'strip_centre_m': tr['strip_centre_m']})
    stacks = sc.run_jobs(stack_job, s_jobs, workers or 1)
    by = dict(zip(plan, stacks))
    lvl_names = sc._level_words(ctx, p)
    start = START_WORDS[roll_start]
    if stand is not None:
        start = start.format(n=sc._g(stand['duration_s'] / 60.0), coolant=stand['coolant'])
    run_end_t = next(x['end_time_s'] for x in tl['phases'] if x['phase'] == 'steady')
    result_ends, sentences = {}, [f'Roll crown and bending along the coil of {name}: '
                                  f'{TIME_SENTENCE}']
    held = None
    for e in ends:
        h = heats[e]
        words = _end_words(e)
        if h['status'] != 'COMPUTED':
            result_ends[e] = {'status': h['status'], 'refused_speeds_m_s':
                              h.get('refused_speeds_m_s'), 'reason': h['reason']}
            sentences.append(f'With {words}: not formed, {h["reason"]}; no other end\'s heat is '
                             'used in its place.')
            continue
        oe = out_ends[e]
        tr = oe['transient']
        cr = _crown_summary(tl, tr, tr['steady_crown_m'])
        levels = {}
        for lvl in LEVELS:
            if (e, lvl) not in by:
                levels[lvl] = {'level': lvl, 'status': 'NOT_DEFINED', 'reason': k_why.get(lvl),
                               'rows': []}
                continue
            res = by[(e, lvl)]
            if res.get('status') != 'COMPUTED':
                levels[lvl] = {'level': lvl, 'status': 'NOT_ASSESSABLE',
                               'reason': res.get('reason') or res.get('error') or '',
                               'rows': []}
                continue
            held = res['held']
            lr = res['levels'][lvl]
            rows = [_row(tl, t, tr['crowns_m'][i], r, brange, bsrc)
                    for t, i, r in zip(oe['times'], oe['idx'], lr['rows'])]
            for r, f in zip(rows, oe['forces']):
                r['roll_force_n'] = f
            levels[lvl] = {'level': lvl, 'status': 'COMPUTED',
                           'feedback_stiffness_per_width_pa':
                               lr['feedback_stiffness_per_width_pa'],
                           'rows': rows,
                           'roll_stack_solves': sum(r['solves'] for r in lr['rows']),
                           'summary': level_summary(rows, brange, bsrc, run_end_t)}
        c0, c1 = cr['crown_at_start_m'], cr['crown_at_run_end_m']
        t = (f'With {words}: {start[:1].lower()}{start[1:]} to the end of the run the roll '
             f'{"warms and its crown grows" if c1 >= c0 else "cools and its crown falls"} from '
             f'{um(c0)} to {um(c1)} (its steady crown at run heat '
             f'{um(cr["steady_crown_at_run_heat_m"])})')
        ramps = [f'{sc.q(x["share_of_steady_crown"], "fraction")} of it at the end of '
                 f'{cc.PHASE_WORDS[x["phase"]]}' for x in cr['ramps']
                 if x['share_of_steady_crown'] is not None]
        sentences.append(t + ('; ' + ' and '.join(ramps) if ramps else '') + '.')
        for lvl in LEVELS:
            lv = levels[lvl]
            if lv['status'] == 'COMPUTED':
                sentences += _level_sentences(lv, lvl_names, brange, bsrc, start)
            else:
                nm = lvl_names.get(lvl, lvl)
                sentences.append(f'{nm[:1].upper()}{nm[1:]}, the roll stack is not assessed '
                                 f'along the coil: {lv["reason"]}.')
        result_ends[e] = {'status': 'COMPUTED', 'crown': cr, 'levels': levels,
                          'stack_times_s': oe['times'],
                          'record_count': len(tr['times_s']),
                          'records': {'times_s': tr['times_s'], 'crowns_m': tr['crowns_m']},
                          'heat_history': [{'phase': ph_, 'duration_s': d, 'exit_speed_m_s': u,
                                            'bite_heat_per_width_w_m':
                                                h['heat'][u]['bite_heat_per_width_w_m'],
                                            'roll_heat_fraction_per_roll':
                                                h['heat'][u]['roll_heat_fraction_per_roll']}
                                           for ph_, d, u in h['segments']],
                          'run_heat': {'bite_heat_per_width_w_m': h['run_heat'][0],
                                       'roll_heat_fraction_per_roll': h['run_heat'][1]},
                          'flags': h['flags'],
                          'transient': {k: tr[k] for k in ('relative_energy_residual',
                                                           'time_step_s',
                                                           'internal_time_step_cap_s', 'steps')}}
        if 'crown_at_end_of_standstill_m' in tr:            # SPEC30 package 5 (added key)
            result_ends[e]['crown_at_end_of_standstill_m'] = tr['crown_at_end_of_standstill_m']
    if any(x['status'] == 'COMPUTED' for x in result_ends.values()):
        sentences.insert(1, HEAT_SENTENCE.format(n=n))
        if held is not None:
            sentences.insert(1, HELD_SENTENCE.format(held=HELD_WORDS.get(held, held)))
    out = {'status': 'COMPUTED', 'label': p['label'], 'pass_name': name,
           'roll_start': roll_start, 'ends': ends, 'end_words': {e: _end_words(e) for e in ends},
           'levels': list(LEVELS), 'estimate_names': lvl_names,
           'range_n_per_chock': brange, 'range_source': bsrc,
           'held_when_actuator_moves': held,
           'ramp_segments': n, 'stack_fraction': STACK_FRACTION,
           'by_end': result_ends,
           'basis': list(BASIS), 'limitations': list(LIMITATIONS), 'sentences': sentences}
    if stand is not None:                                   # SPEC30 package 5 (added keys)
        out['standstill'] = {
            'duration_s': stand['duration_s'], 'coolant': stand['coolant'],
            'crown_at_end_of_standstill_m': {
                e: result_ends[e]['crown_at_end_of_standstill_m'] for e in ends
                if 'crown_at_end_of_standstill_m' in result_ends.get(e, {})},
            'basis': STANDSTILL_BASIS, 'start_words': start}
        out['basis'].append(STANDSTILL_BASIS)
    # SPEC30 package 2 (added key): the ground cambers of the roll stack the crown rows read
    from . import band_roll_stack as brs
    out['ground_camber'] = brs.ground_camber((case.get('width_model') or {}).get('roll_stack'))
    return out


def _end_words(e):
    from . import coil_states as cs
    return cs.END_WORDS[e]


def _range(case):
    from . import band_roll_stack as brs
    return brs.bending_range(case)


def _not(status, sentence):
    return {'status': status, 'sentence': sentence, 'sentences': [sentence]}


def add_to_block(block, case, checked, ctx):
    """Add ``crown`` beside the speed states to every pass of the along-coil block (in
    place)."""
    ac = (case.get('setup_check') or {}).get('along_coil') or {}
    by_label = {p['label']: p for p in checked or []}
    workers = None
    if ctx is not None:
        workers = sc.workers_to_use(case['setup_check'], 2 * len(LEVELS))
    for lab, ent in (block.get('passes') or {}).items():
        p = by_label.get(lab)
        name = ent['pass_name']
        try:
            if p is None:
                r = _not('NOT_A_CHECKED_PASS', f'{name} is not a checked pass, so it has no roll '
                         'crown along the coil.')
            elif ctx is None:
                r = _not('NOT_COMPUTED_NO_STATE', f'The roll crown along the coil of {name} is '
                         'not computed: the set-up table did not finish.')
            else:
                r = pass_crown(case, p, ctx, ent, ac.get('roll_start') or 'cold', workers)
        except _Not as exc:
            r = _not(exc.status, exc.sentence)
        except bproc.SECTION_ERRORS as exc:
            r = dict(bproc.failed(f'{cc.WHERE} roll crown of {name}', exc), sentences=[],
                     sentence='')
        ent['crown'] = r
        block['sentences'] = list(block.get('sentences') or []) + list(r.get('sentences') or [])
    json.dumps(block, allow_nan=False)
    return block


def all_sentences(block):
    """Every plain sentence of the crown part of a block (for the wording tests)."""
    out = []
    for p in (block or {}).get('passes', {}).values():
        out += (p.get('crown') or {}).get('sentences') or []
    return out
