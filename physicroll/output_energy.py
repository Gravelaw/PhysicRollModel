"""Output, drive energy and the head and tail off-gauge length (issue 95 rank 7, items C1 and C2):
``setup_check.output_energy`` and ``setup_check.off_gauge_length``.

Computed figures set beside the set-up check, no limit and no verdict: both blocks are formed after
everything that reads the rows of the table, each in its own guard, and nothing reads them (no
tally, headline, closest margin, flag, sensitivity run or recipe).

**Output and drive energy** (``section``), per checked pass and for the route [derived in
plant-gaps-changes-breaks-yield.md, topic 3]; ``rho`` the density, ``w`` the width, ``h`` the exit
thickness, ``u`` the pass's exit speed, ``m`` the coil mass::

    strip length out  L = m / (rho w h);   with a coil timeline: the strip it rolls
    rolling time      t = L / u;           with a coil timeline: its total time
    output            m / t;               with the handling time t_h entered also m / (t + t_h)
    mill drive        P_motor / (rho w h u)          per tonne of strip, at the pass's speed
    rewind reel       (exit tension force * u) / (rho w h u) = exit tension / rho

``P_motor`` is the motor power of the mill-limit check (``mill_limits.passes[]``), so it needs the
mill's data sheet; the reel forces are those of the same check. The braking power of the unwind
reel, ``entry tension / rho``, is given beside and is not taken off: whether a drive feeds it back
is not known. With friction held the energy per tonne does not depend on the speed (the roll power
is proportional to it), so thread and ramps change the time and not the energy.

The coil: the entry coil of the first coil timeline that is computed (``setup_check.along_coil``),
else the wound coil of the case (``mill_limits.coil_quantities``), the same mass on every pass.
Without either no coil is invented: the time is per kilometre of strip and the length reads not
assessed. The route adds the times and the energies of its checked passes; with one of them
missing, the route's figure is not assessed.

``setup_check.handling`` (optional; kept in the validated case only when a value is entered)::

    {"time_s": <0..1e5>, "provenance": "<text>"}

**Head and tail off-gauge length** (``off_gauge_section``), per pass of the along-coil block: the
exit strip of the threading (with the tension coming on), the two ramps and the tail over which the
thickness change of the speed states (``speed_states``: the roll gap at each speed as if steady,
the screw at its run position) is larger than the product's thickness tolerance, ``int v dt`` over
those states. Between two computed speeds the change is taken as a straight line
(``coil_states.interpolate``), and a ramp from ``u1`` to ``u2`` at the rate ``a`` holds
``(u2^2 - u1^2) / (2 a)`` of strip. Per friction end of the block, and as a range over its two gauge
responses. Strip rolled at a speed where the roll-gap model gives no state is counted apart, never
as inside or outside. No gauge loop acts in it.
"""
import math

from . import band_process as bproc
from . import value_origin as vorigin
from .strip_buckling import ALUMINIUM_DENSITY_KG_M3

STATUS = 'COMPUTED_FIGURES_NOT_LIMITS'
TITLE = 'Output and drive energy'
STATEMENT = 'Computed figures, no limits: not counted in the marks above.'
J_PER_KWH = 3.6e6
TIE_REL = 1e-9                   # a change at the tolerance is within it (as setup_check.TIE_REL)
# the note's round range for a foil plant's total [plant-gaps-changes-breaks-yield.md, item C1],
# from the figures of ``ENERGY_SOURCES``
PLANT_TOTAL_KWH_PER_T = (1000.0, 2000.0)
DRIVES_ONLY = ('Energy at the drives only, not the plant\'s energy: published totals of foil plants '
               'are about 1000 to 2000 kWh per tonne. At foil gauge the friction power is '
               'overstated.')
FOIL_POWER = 'The mill drive therefore reads high on {passes} (foil gauge).'
NO_EFFICIENCY = ('No drive efficiency is entered, so drive and bearing losses are not in the mill '
                 'drive.')
WITH_EFFICIENCY = 'The mill drive includes the losses of the drive efficiency you entered, {eta}.'
NO_DATA_SHEET = ('the tool computes the drive power only with a limit from the mill\'s data sheet '
                 'entered')
NO_COIL = 'the coil size is not entered'
HANDLING_MAX_S = 1.0e5
HANDLING_KEYS = ('time_s',)
TIME_FROM = ('ALONG_THE_COIL_TIMELINE', 'LENGTH_OVER_SPEED')

ENERGY_SOURCES = (
    {'id': 'PG-EAA18', 'use': 'foil production in Europe, 2014 data: 1173 kWh of purchased '
     'electricity per tonne, 2793 kWh per tonne with the fuels'},
    {'id': 'PG-EAA25', 'use': 'foil stock and foil in Europe, 2022 data: 1523 kWh of electricity '
     'per tonne'},
    {'id': 'PG-GB21351', 'use': 'the limits of a Chinese standard for foil below 0.01 mm, all '
     'energy carriers: 976, 1221 and 1871 kWh per tonne (grades 1 to 3)'},
    {'id': 'PG-YUN20', 'use': 'one foil plant: 1749 kWh per tonne, against 1200 at the plant it '
     'compares itself with (unverified)'})
BASIS = (
    'Strip length out = coil mass / (density x width x exit thickness), density 2700 kg/m3; where '
    '"Along the coil" ran for the pass, the strip its timeline rolls (the laps left on the spool '
    'taken off).',
    'Rolling time = strip length out / the pass\'s speed; where "Along the coil" ran for the pass, '
    'its timeline with threading, the speed changes and the tail.',
    'Output = the mass rolled / the rolling time; with handling, / (the rolling time + the '
    'handling time you entered), once per pass.',
    'Mill drive per tonne = the motor power of the mill-limit check at the pass\'s speed / the '
    'mass rolled per second. With friction held it is the same at every speed.',
    'Rewind reel per tonne = the exit tension force x the strip speed / the mass rolled per '
    'second = the exit tension / the density. The braking power of the unwind reel is given beside '
    'and not taken off.',
    'Whole route: the strip length out of the last checked pass, the rolling times added, the '
    'mass of a coil over that time, the energies per tonne added.')
LIMITATIONS = (
    'Drive energy only: not in it are the annealing, the oil and coolant pumps, the fume and oil '
    'cleaning, slitting, the losses of the reel drives and the energy of scrap rolled. The '
    'published plant totals count them, so the two are not like for like.',
    'At foil gauge the roll-gap model has a large forward slip, which overstates the friction '
    'power, but on the one published foil pass with a measured torque the model gives less than '
    'was measured: the mill drive may be too high or too low there.',
    'The coil mass is taken the same on every pass: edge trim, strip lost at the head and tail and '
    'breaks are not taken off. The rolling time has no stops, and the output none but the handling '
    'time you enter.')

OG_STATUS = STATUS
OG_TITLE = 'Head and tail outside the thickness tolerance'
OG_STATEMENT = ('Computed figures, if the control did not correct it: the tool has no gauge '
                'control over time, and {held}. No limit, and not counted anywhere.')
OG_LAW = ('It rests on how friction changes with speed, and the tool\'s law for that is not '
          'fitted to a plant.')
OG_LAW_ENTERED = ('It rests on how friction changes with speed; the tool\'s own law for that is '
                  'not fitted to a plant.')
OG_HELD = ('With friction held, speed does not reach the roll gap, so the thickness does not '
           'change.')
OG_NO_STATE = ('No thickness: at those speeds the roll-gap model gives no result, so that strip '
               'is counted neither inside nor outside.')
OG_PHASES = (('threading', 'Threading', ('threading', 'tension_on')),
             ('ramp_up', 'Speeding up', ('ramp_up',)),
             ('ramp_down', 'Slowing down', ('deceleration',)),
             ('tail', 'Tail', ('tailout',)))
OG_PHASE_IDS = tuple(p[0] for p in OG_PHASES)
OG_PUBLISHED = (
    {'id': 'one_foil_stock_coil', 'source': 'TM-LC20', 'off_gauge_m': 49.5, 'coil_m': 20677.0,
     'share': [49.5 / 20677.0, 49.5 / 20677.0],
     'sentence': 'one foil-stock coil rolled with thickness control, 49.5 m of 20 677 m '
                 '(0.24 %)'},
    {'id': 'steel_tandem_mill', 'source': 'PG-AND81', 'off_gauge_m': None, 'coil_m': None,
     'share': [0.005, 0.007],
     'sentence': 'a six-stand steel mill with thickness control, 0.5 to 0.7 % of the coil'})
OG_SOURCES = (
    {'id': 'TM-LC20', 'use': 'one foil-stock pass, 0.152 to 0.128 mm: 49.5 m outside the tolerance '
     'of 20 677 m, above 150 m/min, with 46 m ramps; a supplier\'s page'},
    {'id': 'PG-AND81', 'use': 'steel, a six-stand tandem mill with thickness control: 0.5 to '
     '0.7 % of the hot coil at head and tail; a carry-over from steel'})
OG_BASIS = (
    'Outside = the thickness change of the speed states of "Along the coil" at that speed, the '
    'screw at its run position, is larger than the tolerance; a change at the tolerance is within '
    'it. A range covers the two gauge responses (roll gap open, work rolls touching).',
    'Between two computed speeds the change is a straight line; a ramp from u1 to u2 at the rate a '
    'holds (u2^2 - u1^2) / (2 a) of strip. Threading includes the time the tension comes on. The '
    'run is at the run thickness by definition, so it adds nothing.',
    'Per cent = of the strip the timeline rolls (the laps left on the spool taken off).')
OG_LIMITATIONS = (
    'Each speed is taken as if steady: no gauge control over time, no operator, no delay. A mill '
    'with its control on should have less strip outside than the speed law alone gives.',
    'The friction-against-speed law is not fitted to a plant, and the friction ends are two model '
    'assumptions: a mill can lie outside both.',
    'Only the change with speed is in it: not the falling entry tension at the tail, the tension '
    'errors of the reels, the warming of the rolls or the stock\'s own thickness variation, each '
    'of which has its own row.')


# ============================================================================== validation
def validate_handling(v):
    """``setup_check.handling``: null (or no value given) gives None; else the time and its
    provenance. Raises ValueError."""
    w = 'setup_check.handling'
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError(f'{w} must be an object or null')
    extra = sorted(set(v) - set(HANDLING_KEYS) - {'provenance'})
    if extra:
        raise ValueError(f'{w} has unknown keys {extra}; allowed: '
                         f'{list(HANDLING_KEYS) + ["provenance"]}')
    t = v.get('time_s')
    if t is None:
        return None
    if not bproc._is_num(t) or not 0 <= t <= HANDLING_MAX_S:
        raise ValueError(f'{w}.time_s must be null or a time from 0 to {HANDLING_MAX_S:.0f} s')
    p = v.get('provenance')
    if not isinstance(p, str) or not p.strip():
        raise ValueError(f'{w}.provenance must be given (a non-empty text)')
    return {'time_s': float(t), 'provenance': p}


# ============================================================================== arithmetic
def strip_length_m(mass_kg, width_m, thickness_m, density_kg_m3=ALUMINIUM_DENSITY_KG_M3):
    return mass_kg / (density_kg_m3 * width_m * thickness_m)


def mass_flow_kg_s(width_m, thickness_m, speed_m_s, density_kg_m3=ALUMINIUM_DENSITY_KG_M3):
    return density_kg_m3 * width_m * thickness_m * speed_m_s


def tonnes_per_hour(mass_kg, time_s):
    return mass_kg / 1000.0 / (time_s / 3600.0)


def kwh_per_tonne(power_w, flow_kg_s):
    return power_w / flow_kg_s / J_PER_KWH * 1000.0


def _join(xs):
    xs = list(xs)
    return ''.join(xs) if len(xs) < 2 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def _short(p):
    """The pass's code ('F2'), else its name."""
    from . import setup_check as sc
    code = (p['label'] or '').split(' ')[0]
    return code if sc._PASS_CODE.match(code) else sc.route_pass_name(p)


# ============================================================================== the coil
def _timeline(along, label):
    from . import coil_course as cc
    from . import setup_check as sc
    ent = ((along or {}).get('passes') or {}).get(label) if sc._usable(along) else None
    tl = (ent or {}).get('timeline') or {}
    return tl if tl.get('status') in cc.TIMELINE_STATUSES else None


COIL_KEYS = ('width_model.coil.inner_radius_m', 'width_model.coil.outer_radius_m')


def coil_mass(case, checked, along):
    """``{'mass_kg', 'from', 'words'}`` of the coil on every pass, or None values when no coil
    size is known."""
    from . import mill_limits as ml
    w = case['pass']['width_m']
    for p in checked:
        tl = _timeline(along, p['label'])
        if tl is not None:
            m = (ALUMINIUM_DENSITY_KG_M3 * w * tl['exit_thickness_m']
                 * tl['coil']['exit_length_m'])
            return {'mass_kg': m, 'from': 'setup_check.along_coil',
                    'words': f'the entry coil of {_short(p)} under "How a coil is run"'}
    m = ml.coil_quantities(case)['exit_coil_mass_kg']
    if m is not None and m > 0:
        typical = vorigin.not_given(case, COIL_KEYS)          # issue 100: said truthfully
        return {'mass_kg': m, 'from': 'width_model.coil', 'words': (
            f'{vorigin.whose(case)} wound coil, not one you entered' if len(typical) == 2 else
            f'the wound coil, of which one radius is {vorigin.whose(case)}, not yours' if typical
            else 'the wound coil you entered')}
    return {'mass_kg': None, 'from': None, 'words': ''}


# ============================================================================== one pass
def _power(ctx, p, op):
    """(row of the mill-limit check, [motor power, low and high], reason) of a pass."""
    from . import setup_check as sc
    why = sc.thin_not_used(ctx, p)
    if why:
        return None, None, 'the roll-gap model gave no usable result for this pass'
    ml = ctx.result.get('mill_limits')
    if not sc._usable(ml):
        return None, None, NO_DATA_SHEET
    row = sc._by_label(ml.get('passes'), p)
    pw = (row or {}).get('motor_power_w')
    if not bproc._is_num(pw):
        return None, None, 'the roll-gap model gave no drive power for this pass'
    if pw < 0:
        return None, None, 'the strip tension drives the rolls on this pass'
    ends = [pw]
    # a friction range from a logged force: the drive-power row holds the power at both ends
    mine = next((r for r in op['rows'] if r['class_id'] == 'mill_power'), None) or {}
    by = {e['end']: (e.get('row') or {}).get('value')
          for e in (mine.get('friction_range') or {}).get('ends') or []}
    lo, up = by.get('lower'), by.get('upper')
    if bproc._is_num(lo) and bproc._is_num(up) and up > 0 and lo >= 0:
        ends.append(pw * lo / up)
    return row, [min(ends), max(ends)], ''


def _pass(ctx, p, op, along, mass, handling_s):
    from . import coil_course as cc
    from . import setup_check as sc
    from . import mill_limits as ml
    h, w = p['src']['exit_thickness_m'], ctx.case['pass']['width_m']
    u = cc._run_speed(ctx.case, p)
    tl = _timeline(along, p['label'])
    out = {'label': p['label'], 'pass_name': sc.route_pass_name(p), 'short': _short(p),
           'exit_speed_m_s': u, 'time_from': TIME_FROM[0 if tl is not None else 1],
           'strip_length_out_m': None, 'mass_rolled_kg': None, 'rolling_time_s': None,
           'rolling_time_s_per_km': 1000.0 / u, 'output_t_per_h': None,
           'output_with_handling_t_per_h': None}
    if tl is not None:
        L, t = tl['coil']['wound_exit_length_m'], tl['total_time_s']
        out['rolling_time_s_per_km'] = t / L * 1000.0
    elif mass is not None:
        L = strip_length_m(mass, w, h)
        t = L / u
    else:
        L = t = None
        out['output_t_per_h'] = mass_flow_kg_s(w, h, u) * 3.6
    if L is not None:
        m = ALUMINIUM_DENSITY_KG_M3 * w * h * L
        out.update(strip_length_out_m=L, mass_rolled_kg=m, rolling_time_s=t,
                   output_t_per_h=tonnes_per_hour(m, t))
        if handling_s is not None:
            out['output_with_handling_t_per_h'] = tonnes_per_hour(m, t + handling_s)
    row, power, why = _power(ctx, p, op)
    e = {'status': 'NOT_ASSESSED', 'reason': why, 'motor_power_w': None,
         'mill_drive_kwh_per_t': None, 'rewind_reel_kwh_per_t': None,
         'unwind_reel_braking_kwh_per_t': None, 'together_kwh_per_t': None}
    if power is not None:
        v = row['exit_speed_m_s']               # the speed the power is computed at
        flow = mass_flow_kg_s(w, h, v)
        mill = [kwh_per_tonne(x, flow) for x in power]
        rewind = kwh_per_tonne(row['exit_reel_tension_n'] * v, flow)
        unwind = kwh_per_tonne(row['entry_reel_tension_n'] * v * h
                               / p['src']['entry_thickness_m'], flow)
        e.update(status='COMPUTED', motor_power_w=power, mill_drive_kwh_per_t=mill,
                 rewind_reel_kwh_per_t=rewind, unwind_reel_braking_kwh_per_t=unwind,
                 together_kwh_per_t=[x + rewind for x in mill],
                 upper_estimate=ml.LARGE_SLIP_POWER_FLAG in (row.get('flags') or []),
                 doubtful=op['model_range']['status'] == sc.MODEL_RANGE[1])
    out['energy'] = e
    return out


def _route(passes, mass, handling_s):
    """The whole route: the times and the energies of its passes added; a figure that one pass
    lacks is not assessed, with the passes named."""
    out = {'strip_length_out_m': passes[-1]['strip_length_out_m'], 'rolling_time_s': None,
           'mass_rolled_kg': passes[-1]['mass_rolled_kg'],
           'output_t_per_h': None, 'output_with_handling_t_per_h': None}
    if mass is not None:
        t = math.fsum(p['rolling_time_s'] for p in passes)
        m = out['mass_rolled_kg']
        out.update(rolling_time_s=t, output_t_per_h=tonnes_per_hour(m, t))
        if handling_s is not None:
            out['output_with_handling_t_per_h'] = tonnes_per_hour(m, t + len(passes) * handling_s)
    else:                                       # per tonne the hours of the passes add
        out['output_t_per_h'] = 1.0 / math.fsum(1.0 / p['output_t_per_h'] for p in passes)
    lack = [p['short'] for p in passes if p['energy']['status'] != 'COMPUTED']
    e = {'status': 'NOT_ASSESSED', 'reason': f'not assessed on {_join(lack)}' if lack else '',
         'mill_drive_kwh_per_t': None, 'rewind_reel_kwh_per_t': None,
         'unwind_reel_braking_kwh_per_t': None, 'together_kwh_per_t': None}
    if not lack:
        es = [p['energy'] for p in passes]
        e.update({k: math.fsum(x[k] for x in es) for k in ('rewind_reel_kwh_per_t',
                                                     'unwind_reel_braking_kwh_per_t')},
                 status='COMPUTED',
                 **{k: [math.fsum(x[k][i] if len(x[k]) > 1 else x[k][0] for x in es) for i in (0, 1)]
                    for k in ('mill_drive_kwh_per_t', 'together_kwh_per_t')})
    out['energy'] = e
    return out


def _time_sentence(passes):
    a = [p['short'] for p in passes if p['time_from'] == TIME_FROM[0]]
    plain = 'the strip length out over the pass\'s speed'
    if not a:
        return f'Rolling time: {plain}, without threading, speed changes or a tail.'
    head = f'Rolling time on {_join(a)}: from "Along the coil", with threading, the speed ' \
           'changes and the tail'
    return head + ('.' if len(a) == len(passes) else f'; on the other passes: {plain}.')


def _mass_words(kg):
    from .setup_check import _g
    return f'{_g(kg)} kg'


def section(ctx, sc_, out_passes, along_coil):
    """``setup_check.output_energy`` (see the module's docstring). ``ctx``: the table's context;
    ``sc_``: the validated ``setup_check``; ``out_passes``: the finished passes with their rows
    (read, never changed); ``along_coil``: the finished along-coil block."""
    from . import setup_check as sc
    base = {'status': STATUS, 'not_supplied': False, 'title': TITLE, 'statement': STATEMENT,
            'counted_in_the_table': False, 'drives_only': DRIVES_ONLY,
            'published_plant_total_kwh_per_t': list(PLANT_TOTAL_KWH_PER_T)}
    handling = (sc_.get('handling') or {}).get('time_s')
    coil = coil_mass(ctx.case, ctx.checked, along_coil)
    mass = coil['mass_kg']
    passes = [_pass(ctx, p, op, along_coil, mass, handling)
              for op, p in zip(out_passes, ctx.checked)]
    notes = []
    high = [p['short'] for p in passes if p['energy'].get('upper_estimate')]
    if high:
        notes.append(FOIL_POWER.format(passes=_join(high)))
    ml = ctx.result.get('mill_limits')
    if any(p['energy']['status'] == 'COMPUTED' for p in passes):
        eta = (ctx.case.get('mill_limits') or {}).get('drive_efficiency')
        notes.append(NO_EFFICIENCY if eta is None else
                     WITH_EFFICIENCY.format(eta=sc.q(ml['drive_efficiency_used'], 'fraction')))
        un = [p['energy']['unwind_reel_braking_kwh_per_t'] for p in passes
              if p['energy']['status'] == 'COMPUTED']
        lo, hi = sc._g(min(un)), sc._g(max(un))
        notes.append('The unwind reel brakes: '
                     + (f'{lo}' if lo == hi else f'{lo} to {hi}')
                     + ' kWh per tonne on a pass, not taken off (some drives feed it back).')
    doubt = [p['short'] for p in passes if p['energy'].get('doubtful')]
    if doubt:
        notes.append(f'Doubtful on {_join(doubt)}: the roll-gap model is outside its range there.')
    ranged = [p['short'] for p in passes if p['energy']['mill_drive_kwh_per_t']
              and p['energy']['mill_drive_kwh_per_t'][0] != p['energy']['mill_drive_kwh_per_t'][1]]
    if ranged:
        notes.append(f'The range on {_join(ranged)} covers the friction your logged force allows.')
    whys = {}
    for p in passes:
        if p['energy']['status'] != 'COMPUTED':
            whys.setdefault(p['energy']['reason'], []).append(p['short'])
    for why, names in whys.items():
        notes.append('Drive energy not assessed' + ('' if len(names) == len(passes) else
                                                    f' on {_join(names)}') + f': {why}.')
    if mass is not None:
        notes.append(f'Coil: {_mass_words(mass)} on every pass, from {coil["words"]}.')
        notes.append(_time_sentence(passes))
    else:
        notes.append(f'Strip length out and time per coil not assessed: {NO_COIL}. The rolling '
                     'time is per kilometre of strip out.')
    if handling is not None:
        notes.append(f'With handling: {sc._g(handling / 60.0)} min between coils, as you entered, '
                     'once per pass.' if mass is not None else
                     f'Output with handling not assessed: {NO_COIL}.')
    if getattr(ctx, 'doubled', None) == 'yes':
        notes.append('The doubled last pass is not in it.')
    return dict(base, coil=coil, density_kg_m3=ALUMINIUM_DENSITY_KG_M3, handling_time_s=handling,
                passes=passes, route=_route(passes, mass, handling) if passes else None,
                notes=notes, sources=[dict(x) for x in ENERGY_SOURCES], basis=list(BASIS),
                limitations=list(LIMITATIONS))


# ============================================================================== off gauge
def _changes(states, key, estimate):
    """[(speed, thickness change or None)] of one friction end and gauge response."""
    out = []
    for s in states:
        g = (s.get(key) or {}).get(estimate) or {}
        ok = s.get('status') == 'COMPUTED' and g.get('status') == 'COMPUTED'
        out.append((s['exit_speed_m_s'], g['change_fraction'] if ok else None))
    return sorted(out, key=lambda x: x[0])


def change_at(points, u):
    """The change at speed ``u``: the computed state there, else the straight line between the
    two around it; None where one of them is missing."""
    for v, d in points:
        if v == u:
            return d
    for (a, da), (b, db) in zip(points, points[1:]):
        if a < u < b and da is not None and db is not None:
            return da + (u - a) / (b - a) * (db - da)
    return None


def _over(d, tol):
    return abs(d) > tol * (1.0 + TIE_REL)


def ramp_lengths(points, tol, u0, u1, rate):
    """(outside, no thickness) in metres of exit strip of a ramp between two speeds at constant
    ``rate``: ``int v dt`` over the speeds whose change is over ``tol``, and over those with no
    computed change."""
    lo, hi = min(u0, u1), max(u0, u1)
    if not hi > lo:
        return 0.0, 0.0

    def strip(a, b):
        return (b * b - a * a) / (2.0 * rate)
    out = known = 0.0
    for (a, da), (b, db) in zip(points, points[1:]):
        x, y = max(a, lo), min(b, hi)
        if da is None or db is None or not y > x:
            continue
        known += strip(x, y)
        cuts = {x, y}
        if db != da:
            for t in (tol, -tol):
                c = a + (t - da) / (db - da) * (b - a)
                if x < c < y:
                    cuts.add(c)
        cuts = sorted(cuts)
        for c, e in zip(cuts, cuts[1:]):
            mid = da + ((c + e) / 2.0 - a) / (b - a) * (db - da)
            if _over(mid, tol):
                out += strip(c, e)
    return out, max(strip(lo, hi) - known, 0.0)


def _phase_lengths(tl, points, tol):
    """{phase id: (outside, no thickness)} of one timeline for one friction end and response."""
    ph = {x['phase']: x for x in tl['phases']}
    out = {}
    for pid, _, names in OG_PHASES:
        o = n = 0.0
        for name in names:
            x = ph[name]
            u0, u1, L = x['start_exit_speed_m_s'], x['end_exit_speed_m_s'], x['exit_length_m']
            if u0 == u1:
                d = change_at(points, u0)
                if d is None:
                    n += L
                elif _over(d, tol):
                    o += L
            else:
                side = 'up' if name == 'ramp_up' else 'down'
                a, b = ramp_lengths(points, tol, u0, u1, tl['ramps'][side]['rate_m_s2'])
                o, n = o + a, n + b
        out[pid] = (o, n)
    return out


def _tolerance_words(tol):
    from . import setup_check as sc
    head = f'±{sc.q(tol["limit_fraction"], "fraction")}'
    if tol.get('origin') == 'entered':
        return f'{head}, the tolerance you entered'
    if tol.get('standard_default'):
        return (f'{head}, {sc._plain_std(tol["name"])}, the class the standard supplies unless '
                'the order names a tighter one; you entered no tolerance')
    return (f'{head}, the tightest published class that applies '
            f'({sc._plain_std(tol["name"])})'
            + (', which you marked as your target' if tol.get('origin') == 'catalogue_confirmed'
               else '; you entered no tolerance'))


def _og_pass(ctx, p, ent):
    from . import coil_course as cc
    from . import coil_states as cs
    from . import reel_budget as rb
    from . import setup_check as sc
    out = {'label': p['label'], 'pass_name': sc.route_pass_name(p), 'short': _short(p),
           'status': 'NOT_ASSESSED', 'reason': '', 'tolerance': None, 'tolerance_words': '',
           'strip_rolled_m': None, 'phases': [], 'ends': [], 'sentence': ''}

    def no(why):
        out.update(reason=why, sentence=f'{out["pass_name"]}: not assessed: {why}.')
        return out
    tl, st = ent.get('timeline') or {}, ent.get('speed_states') or {}
    if tl.get('status') not in cc.TIMELINE_STATUSES:
        return no('the coil timeline of this pass is not computed')
    if not sc._is_last(ctx, p):
        return no('the product\'s tolerance applies to the finished strip, not to this pass')
    if ctx.doubled == 'yes':
        return no('the product\'s tolerance applies to the foil after the doubled last pass, '
                  'which the tool does not model')
    if st.get('status') != 'COMPUTED':
        return no('the roll gap at each speed is not computed for this pass')
    film = st.get('bearing_film') == 'ENTERED'
    if list(st['ends']) == ['friction_held'] and not film:
        return no('it needs the oil and friction inputs, which give the friction against speed')
    tol = rb._tolerance(ctx, tl['exit_thickness_m'])
    if tol is None:
        return no('no thickness tolerance of the product can be compared on this pass; enter '
                  'yours')
    f = tol['limit_fraction']
    ph = {x['phase']: x for x in tl['phases']}
    rolled = tl['coil']['wound_exit_length_m']
    key = 'held_screw_with_bearing_film' if film else 'held_screw'
    ends = []
    for e in st['ends']:
        by = {}
        for est in cs.ESTIMATES:
            pts = _changes(st['states'][e], key, est)
            if any(d is not None for _, d in pts):
                by[est] = _phase_lengths(tl, pts, f)
        if not by:
            ends.append({'end': e, 'words': st['end_words'][e], 'status': 'NOT_ASSESSED',
                         'reason': 'the roll-gap model gives no result at any speed'})
            continue
        tot = {est: [math.fsum(v[i] for v in x.values()) for i in (0, 1)] for est, x in by.items()}

        def rng(vs):
            return [min(vs), max(vs)]
        # no thickness: the strip for which neither response has one. Where one response has a
        # result it is in the range outside, so the two never add to more than the strip there
        ends.append({
            'end': e, 'words': st['end_words'][e], 'status': 'COMPUTED', 'reason': '',
            'phases': [{'id': pid, 'outside_m': rng([x[pid][0] for x in by.values()]),
                        'no_thickness_m': min(x[pid][1] for x in by.values())}
                       for pid in OG_PHASE_IDS],
            'outside_m': rng([t[0] for t in tot.values()]),
            'outside_share': rng([t[0] / rolled for t in tot.values()]),
            'no_thickness_m': min(t[1] for t in tot.values()),
            'no_thickness_share': min(t[1] for t in tot.values()) / rolled,
            'by_response': {est: {'outside_m': t[0], 'no_thickness_m': t[1]}
                            for est, t in tot.items()}})
    if not any(x['status'] == 'COMPUTED' for x in ends):
        return no('the roll-gap model gives no result at any speed')
    out.update(status='COMPUTED', tolerance=tol, tolerance_words=_tolerance_words(tol),
               strip_rolled_m=rolled, held_words=st['held_screw_words'],
               phases=[{'id': pid, 'words': words,
                        'exit_length_m': math.fsum(ph[n]['exit_length_m'] for n in names)}
                       for pid, words, names in OG_PHASES], ends=ends)
    bits = []
    for x in ends:
        if x['status'] != 'COMPUTED':
            bits.append(f'{x["words"]}, not assessed')
            continue
        m, s = (_range_words(x['outside_m']), _range_words([100 * v for v in x['outside_share']]))
        bits.append(f'{x["words"]}, {m} m of strip ({s} % of the coil)'
                    + (f', and for {sc._g(x["no_thickness_m"])} m more the tool has no thickness'
                       if x['no_thickness_m'] > 0 else ''))
    out['sentence'] = (f'{out["pass_name"]}, outside ±{sc.q(f, "fraction")} at the head and tail: '
                       'with ' + '; with '.join(bits) + '.')
    return out


def _range_words(v):
    from .setup_check import _g
    a, b = _g(v[0]), _g(v[1])
    return a if a == b else f'{a} to {b}'


def off_gauge_section(ctx, along_coil):
    """``setup_check.off_gauge_length``: only beside a computed along-coil block (see the
    module's docstring)."""
    from . import setup_check as sc
    if not isinstance(along_coil, dict) or along_coil.get('not_supplied'):
        return bproc.not_supplied('setup_check.along_coil is null or absent')
    base = {'status': OG_STATUS, 'not_supplied': False, 'title': OG_TITLE,
            'counted_in_the_table': False}
    by = {p['label']: p for p in ctx.checked}
    passes = [_og_pass(ctx, by[lab], ent)
              for lab, ent in (along_coil.get('passes') or {}).items() if lab in by] \
        if sc._usable(along_coil) else []
    done = [p for p in passes if p['status'] == 'COMPUTED']
    held = done[0]['held_words'][len('if '):] if done else 'the screw stays at its run position'
    held = held.replace('stays', 'is taken to stay')
    laws = {e['end'] for p in done for e in p['ends']}
    notes = []
    if done:
        notes.append(OG_LAW if laws <= {'friction_held', 'placeholder_law'} else OG_LAW_ENTERED)
        if any(e['end'] == 'friction_held' and e.get('outside_m') == [0.0, 0.0]
               for p in done for e in p['ends']):
            notes.append(OG_HELD)
        if any((e.get('no_thickness_m') or 0) > 0 for p in done for e in p['ends']):
            notes.append(OG_NO_STATE)
        notes.append('Published beside it: ' + '; '.join(x['sentence'] for x in OG_PUBLISHED)
                     + '.')
    return dict(base, statement=OG_STATEMENT.format(held=held), passes=passes, notes=notes,
                published=[dict(x) for x in OG_PUBLISHED] if done else [],
                sources=[dict(x) for x in OG_SOURCES] if done else [], basis=list(OG_BASIS),
                limitations=list(OG_LIMITATIONS))


# ============================================================================== the tables
ROUTE_NAME = 'Whole route'
OG_FIRST_HEAD = 'Length of strip'


def energy_table(b):
    """The table of the page and the report from a computed ``output_energy`` block:
    ``{'head': [..], 'rows': [{'id', 'cells'}]}``, the first cell the pass, every other a number
    with its unit in the head; the last row the whole route (more than one pass only)."""
    from .setup_check import _g
    coil = b['coil']['mass_kg'] is not None
    handling = coil and b['handling_time_s'] is not None
    head = ['Pass'] + (['Strip length out (m)', 'Rolling time (min)'] if coil else
                       ['Rolling time (min per km)'])
    head += ['Output while rolling (t/h)'] + (['Output with handling (t/h)'] if handling else [])
    head += ['Mill drive (kWh/t)', 'Rewind reel (kWh/t)', 'Together (kWh/t)']

    def minutes(s):
        return '-' if s is None else _g(s / 60.0)

    def row(name, rid, p):
        e = p['energy']
        cells = [name]
        if coil:
            cells += [_g(p['strip_length_out_m']), minutes(p['rolling_time_s'])]
        else:
            cells += [minutes(p.get('rolling_time_s_per_km'))]
        cells += [_g(p['output_t_per_h'])]
        if handling:
            cells += [_g(p['output_with_handling_t_per_h'])]
        if e['status'] == 'COMPUTED':
            cells += [_range_words(e['mill_drive_kwh_per_t']), _g(e['rewind_reel_kwh_per_t']),
                      _range_words(e['together_kwh_per_t'])]
        else:
            cells += ['not assessed'] * 3
        return {'id': rid, 'cells': cells}
    rows = [row(p['short'], p['label'], p) for p in b['passes']]
    if len(rows) > 1:
        rows.append(row(ROUTE_NAME, 'route', b['route']))
    return {'head': head, 'rows': rows}


def off_gauge_table(p):
    """The table of one computed pass of ``off_gauge_length``: the strip rolled in each part of
    the coil, then per friction end the metres outside the tolerance."""
    from .setup_check import _g
    lack = any((e.get('no_thickness_m') or 0) > 0 for e in p['ends'])
    head = [OG_FIRST_HEAD] + [f'{x["words"]} (m)' for x in p['phases']] + [
        'Total (m)', 'Of the coil (%)'] + (['No thickness (m)'] if lack else [])
    total = math.fsum(x['exit_length_m'] for x in p['phases'])
    rows = [{'id': 'rolled', 'cells': ['Rolled']
             + [_g(x['exit_length_m']) for x in p['phases']]
             + [_g(total), _g(100.0 * total / p['strip_rolled_m'])] + (['-'] if lack else [])}]
    for e in p['ends']:
        cells = [f'Outside, {e["words"]}']
        if e['status'] == 'COMPUTED':
            long = {x['id']: x['exit_length_m'] for x in p['phases']}
            cells += ['no thickness' if long[x['id']] > 0 and
                      x['no_thickness_m'] >= long[x['id']] * (1.0 - TIE_REL)
                      else _range_words(x['outside_m']) for x in e['phases']]
            cells += [_range_words(e['outside_m']),
                      _range_words([100.0 * v for v in e['outside_share']])]
            cells += [_g(e['no_thickness_m'])] if lack else []
        else:
            cells += ['not assessed'] * (len(head) - 1)
        rows.append({'id': e['end'], 'cells': cells})
    return {'head': head, 'rows': rows}
