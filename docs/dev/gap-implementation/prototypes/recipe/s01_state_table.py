"""SPEC27 prototype (b): one pass's state table, thread to heel, assembled ONLY from what the set-up
check and its along-coil block already return (coil_course timeline, coil_states speed states,
reel_budget reels, coil_crown crown, coil_tail tail, the set-up check's own rows), so that the
brief can say exactly which cells are computed today, which need new code and which have no
model. NOT a recipe for a mill: every number is a screening value on synthetic data.

Two sources:
  demo  the committed along-coil demo result (battery-foil worked example, pass F2 30 -> 18 um,
        artifacts/band_diagnosis/along-coil-demo.result.json): no engine run;
  live  the mill-data scenario's case pass F1 (50 -> 30 um at 13 m/s, the research's P4R 5.2
        case) with the demo's along-coil inputs, run here once through the set-up path
        (diagnose(path='setup', lean=True), per_pass 'case_pass_only'); the slimmed result is
        kept beside as s01_live_F1.result.json and reused on a second call.

Each cell: state, quantity, value (per friction end where the result has ends), the limit with
its origin and the margin, the user status (computed / needs this input / no model) and the
build class (TODAY: read from <path>; NEW: what new code forms it; NO_MODEL: why). A small
synthetic "plant recipe" is compared cell by cell (the verification mechanics, package 5).

usage: PYTHONPATH=/home/user/PhysicRollModel:. python3.12 -B s01_state_table.py [demo|live|both]
"""
import copy
import json
import os
import sys
import time

import rc_common as rc
from rc_common import bd

OUT = os.path.join(rc.HERE, 's01_state_table')
LIVE = os.path.join(rc.HERE, 's01_live_F1.result.json')

STATES = (
    ('threading', 'Threading', 'threading'),
    ('tension_on', 'Tension coming on', 'tension_on'),
    ('ramp_up', 'Speeding up', 'ramp_up'),
    ('reach_run', 'Reaching run speed (hand-over to the run)', 'ramp_up'),
    ('run', 'Run at speed', 'steady'),
    ('slow_down', 'Slow-down trigger (hand-over to slowing down)', 'deceleration'),
    ('ramp_down', 'Slowing down', 'deceleration'),
    ('quick_stop', 'Quick or emergency stop', None),
    ('tail', 'Tail', 'tailout'),
    ('heel', 'Heel left on the entry spool', 'heel'),
)


def g(d, *keys, default=None):
    for k in keys:
        if isinstance(d, dict) and k in d:
            d = d[k]
        elif isinstance(d, list) and isinstance(k, int) and -len(d) <= k < len(d):
            d = d[k]
        else:
            return default
    return d


def cell(state, qty, unit, status, build, value=None, by_end=None, limit=None, origin=None,
         margin=None, note='', source=''):
    return {'state': state, 'quantity': qty, 'unit': unit, 'value': value, 'by_end': by_end,
            'limit': limit, 'limit_origin': origin, 'margin': margin, 'status': status,
            'build': build, 'note': note, 'source': source}


def phase(tl, name):
    return next((p for p in tl['phases'] if p['phase'] == name), None)


def speed_state(ss, end, u):
    return next((s for s in ss['states'].get(end, []) if abs(s['exit_speed_m_s'] - u) < 1e-9),
                None)


def ends_of(ss, u, fn):
    out = {}
    for e in ss['ends']:
        s = speed_state(ss, e, u)
        if s is None:
            continue
        out[e] = fn(s) if s['status'] == 'COMPUTED' else 'refused: ' + s.get('reason', '')[:90]
    return out


def crown_rows(cr, end='friction_held', level='pointwise'):
    return g(cr, 'by_end', end, 'levels', level, 'rows', default=[]) or []


def crown_at(cr, phase_name, point, level='pointwise'):
    return next((r for r in crown_rows(cr, level=level)
                 if r['phase'] == phase_name and r['point'] == point), None)


def reel_point(rl, side, ph, point):
    return next((p for p in g(rl, 'reels', side, 'points', default=[])
                 if p['phase'] == ph and p['point'] == point), None)


def setup_row(rows, cid):
    return next((r for r in rows if r['class_id'] == cid), None)


def table(along, setup_pass, lim, label):
    """The state table of one pass: ``along`` = setup_check.along_coil.passes.<label>,
    ``setup_pass`` = setup_check.passes[label] (its rows), ``lim`` = the effective mill_limits."""
    tl, ss, rl, cr, tail = (along.get(k) for k in ('timeline', 'speed_states', 'reels', 'crown',
                                                    'tail'))
    rows = setup_pass['rows']
    cells = []
    u_th, u_run = tl['thread_speed_m_s'], tl['run_speed_m_s']
    fmax = (lim or {}).get('max_separating_force_n')
    brange = (lim or {}).get('bending_force_range_n_per_chock')
    ss_path = f'setup_check.along_coil.passes.<{label}>.speed_states'

    def force_cells(state, u):
        def f(s):
            return s['held_gauge']['force_n']
        be = ends_of(ss, u, f)
        vals = [v for v in be.values() if isinstance(v, float)]
        top = max(vals) if vals else None
        return cell(state, 'expected roll force (gauge held at the run gauge)', 'N',
                    'computed', 'TODAY', by_end=be, value=top, limit=fmax,
                    origin='entered' if fmax else None,
                    margin=None if top is None or fmax is None else fmax - top,
                    source=f'{ss_path}.states.<end>[u={u}].held_gauge.force_n')

    def screw_cells(state, u):
        def f(s):
            return s['held_gauge']['screw_move_m']['gap_open']
        return cell(state, 'screw move from the run position that holds the gauge', 'm',
                    'computed', 'TODAY', by_end=ends_of(ss, u, f),
                    note='no screw stroke limit is an input: no margin',
                    source=f'{ss_path}.states.<end>[u={u}].held_gauge.screw_move_m')

    def gauge_cells(state, u):
        def f(s):
            hs = s['held_screw']
            return {e: hs[e].get('change_fraction') for e in hs}
        return cell(state, 'exit gauge change if the screw stays at its run position', '1',
                    'computed', 'TODAY', by_end=ends_of(ss, u, f),
                    source=f'{ss_path}.states.<end>[u={u}].held_screw.<response>.change_fraction')

    def temp_cells(state, u):
        def f(s):
            return s.get('strip_exit_temperature_k')
        return cell(state, 'strip exit temperature', 'K', 'computed', 'TODAY',
                    by_end=ends_of(ss, u, f),
                    source=f'{ss_path}.states.<end>[u={u}].strip_exit_temperature_k')

    def drive_cells(state, u):
        pts = g(rl, 'main_drive', 'ends', default={}) or {}
        be = {}
        for e, lst in pts.items():
            p = next((x for x in lst if abs(x['exit_speed_m_s'] - u) < 1e-9), None)
            if p is not None:
                be[e] = (p['motor_power_w'] if p.get('state_status') == 'COMPUTED'
                         else 'refused')
        curve = (lim or {}).get('main_drive_power_curve')
        return cell(state, 'main drive motor power', 'W', 'computed', 'TODAY', by_end=be,
                    limit=curve[0]['max_motor_power_w'] if curve else None,
                    origin='entered' if curve else None,
                    source=f'setup_check.along_coil.passes.<{label}>.reels.main_drive.ends')

    def bend_cell(state, ph, point, start_word='cold roll'):
        out = {}
        for level in ('pointwise', 'kernel'):
            r = crown_at(cr, ph, point, level)
            out[level] = None if r is None else r['bending_for_flat_n_per_chock']
        r = crown_at(cr, ph, point)
        margin = None if r is None else r.get('margin_to_range_n_per_chock')
        return cell(state, f'bending for a flat strip per chock ({start_word}, '
                    f'{"cold start" if cr and cr.get("roll_start") == "cold" else "steady start"})',
                    'N per chock', 'computed' if r else 'needs this input',
                    'TODAY' if r else 'NEW', value=out, limit=brange,
                    origin='entered' if brange else None, margin=margin,
                    note='' if r else 'no stack time at this point',
                    source=f'setup_check.along_coil.passes.<{label}>.crown.by_end.friction_held'
                           f'.levels.<level>.rows[phase={ph}, point={point}]'
                           ' (the placeholder end is not formed on this pass: '
                           + str(g(cr, 'by_end', 'placeholder_law', 'status')) + ')')

    def warm_cell(state):
        return cell(state, 'bending for a flat strip per chock (warm roll: back-to-back coil)',
                    'N per chock', 'needs this input', 'NEW',
                    note='coil_crown runs one roll start per run (along_coil.roll_start); the '
                         'warm column needs the crown part run a second time with '
                         "roll_start 'steady' (about 27 s more on the demo, SPEC25 A8 (h))")

    def crown_cell(state, ph, point):
        r = crown_at(cr, ph, point)
        return cell(state, 'thermal crown of the work roll (on radius)', 'm', 'computed' if r
                    else 'needs this input', 'TODAY' if r else 'NEW',
                    value=None if r is None else r['crown_m'],
                    source=f'crown.by_end.friction_held.levels.pointwise.rows[{ph},{point}]')

    def kiss_cell(state, ph, point):
        r = crown_at(cr, ph, point)
        return cell(state, 'work rolls touching outside the strip (roll contact force)', 'N',
                    'computed' if r else 'needs this input', 'TODAY' if r else 'NEW',
                    value=None if r is None else r['kiss_force_n'],
                    note='' if r is None else ('rolls touch' if r['kiss_on'] else 'rolls apart'),
                    source=f'crown...rows[{ph},{point}].kiss_force_n')

    def reel_cells(state, ph, point):
        out = []
        for side, key in (('unwind', 'entry_reel_tension_range_n'),
                          ('rewind', 'exit_reel_tension_range_n')):
            p = reel_point(rl, side, ph, point)
            st_ = g(rl, 'reels', side, 'status')
            if p is None:
                out.append(cell(state, f'{side} reel motor torque', 'N m', 'needs this input'
                                if st_ != 'COMPUTED' else 'computed', 'TODAY',
                                note=f'reel status {st_}'))
                continue
            chk = next((c for c in p['checks'] if c['check'] == 'max_motor_torque_n_m'), {})
            out.append(cell(state, f'{side} reel motor torque (motor shaft, {ph} {point})', 'N m',
                            'computed', 'TODAY', value=p.get('torque_motor_shaft_n_m'),
                            limit=chk.get('limit'), origin='entered',
                            note=chk.get('status', ''),
                            source=f'reels.reels.{side}.points[{ph},{point}]'))
            err = p.get('tension_error_without_compensation_n')
            if err:
                out.append(cell(state, f'{side} tension error without inertia compensation '
                                f'({ph} {point})',
                                'N', 'computed', 'TODAY', value=err,
                                limit=g(rl, 'reels', side, 'set_tension_n'),
                                origin='computed',
                                note='share of the set tension; with compensation: the '
                                     'listing band or your error share',
                                source=f'reels.reels.{side}.points[{ph},{point}]'))
        return out

    # ---------------------------------------------------------------- threading
    th = phase(tl, 'threading')
    cells += [
        cell('threading', 'strip speed while threading', 'm/s', 'computed', 'TODAY',
             value=u_th, origin='entered', note='your value; one foil-mill listing threads at '
             '10-20 m/min [TR-DHM VP]; no limit is an input', source='timeline.thread_speed_m_s'),
        cell('threading', 'time and exit length of threading', 's, m', 'computed', 'TODAY',
             value=[th['duration_s'], th['exit_length_m']], source='timeline.phases[threading]'),
        cell('threading', 'tensions while threading', 'Pa', 'no model', 'NO_MODEL',
             note='the head runs without tension until it is on the reel; the roll gap at no '
                  'entry AND no exit tension is not solved (the tail estimate drops the entry '
                  'tension only)'),
        cell('threading', 'gauge of the strip head at thread speed', '1', 'no model',
             'NO_MODEL', note='not buildable without plant data [TR judgement]: the foil '
                              'roll-gap models stop at thread-speed friction (L-BITE-11)'),
        cell('threading', 'draw-in of the head through a closed gap (largest draft mu^2 R)',
             'm', 'computed', 'NEW', note='TR 1.1 (a) [from memory, textbook]; one formula; '
                                          'at foil drafts it never limits'),
        screw_cells('threading', u_th), force_cells('threading', u_th),
        gauge_cells('threading', u_th), temp_cells('threading', u_th),
        drive_cells('threading', u_th),
        bend_cell('threading', 'threading', 'start'), warm_cell('threading'),
        crown_cell('threading', 'threading', 'end'), kiss_cell('threading', 'threading', 'start'),
        cell('threading', 'coolant and spray setting', '', 'no model', 'NO_MODEL',
             note='the spray header is held as entered in every state; no model proposes a '
                  'coolant setting by state (the flatness loop, opt-in, gives steady zone '
                  'levels only)'),
    ]
    # ---------------------------------------------------------------- tension on
    to = phase(tl, 'tension_on')
    cells += [
        cell('tension_on', 'time with tension coming on at thread speed', 's', 'computed',
             'TODAY', value=to['duration_s'], origin='entered', source='timeline.phases'),
        cell('tension_on', 'wraps on the rewind before tension', 'wraps', 'needs this input',
             'NO_MODEL', note='plant practice (1.5 wraps with a gripper, 2-3 under a belt '
                              'wrapper [TR 1.1 (e)]); no model of first-wrap holding'),
        cell('tension_on', 'tension build-up in the spans (time)', 's', 'no model', 'NO_MODEL',
             note='span-reel-gap transient, TR rank 7: planned later'),
    ] + reel_cells('tension_on', 'tension_on', 'end')
    for cid, name in (('reel_tension_entry', 'entry tension as unwind reel force'),
                      ('reel_tension_exit', 'exit tension as rewind reel force')):
        r = setup_row(rows, cid)
        cells.append(cell('tension_on', name + ' (set-point reached)', 'N', 'computed', 'TODAY',
                          value=g(r, 'value'), limit=g(r, 'limit'), origin='entered',
                          margin=g(r, 'margin'), note=g(r, 'status', default=''),
                          source=f'setup_check.passes[{label}].rows[{cid}]'))
    # ---------------------------------------------------------------- ramp up
    ru = phase(tl, 'ramp_up')
    grid = ss['speeds_m_s']
    cells += [
        cell('ramp_up', 'speed-up rate; time; exit length', 'm/s2, s, m', 'computed', 'TODAY',
             value=[g(tl, 'ramps', 'up', 'rate_m_s2'), ru['duration_s'], ru['exit_length_m']],
             origin='entered', source='timeline.ramps.up'),
        cell('ramp_up', 'screw schedule against speed (move from the run position)', 'm',
             'computed', 'TODAY', by_end={e: [(u, (speed_state(ss, e, u) or {}).get(
                 'held_gauge', {}).get('screw_move_m', {}).get('gap_open')) for u in grid]
                 for e in ss['ends']},
             note='quasi-static, as if steady at each speed (L19); a gap feed-forward of this '
                  'shape is published practice [TR 1.2 (e)]', source=f'{ss_path}.states'),
        cell('ramp_up', 'largest roll force during the ramp', 'N', 'computed', 'TODAY',
             by_end={e: max([s['held_gauge']['force_n'] for s in ss['states'][e]
                             if s['status'] == 'COMPUTED'] or [0]) for e in ss['ends']},
             limit=fmax, origin='entered' if fmax else None,
             note='refused speeds are not counted; they are named', source=f'{ss_path}.states'),
        cell('ramp_up', 'gauge error left by the tension error (ramp only)', '1', 'computed',
             'TODAY', value={j['estimate']: j['value'] for j in g(
                 phase(rl['gauge_error'], 'ramp_up') if False else next(
                     (p for p in rl['gauge_error']['phases'] if p['phase'] == 'ramp_up'), {}),
                 'judged', default=[])},
             origin='published', note='against the product tolerance; during the ramp only',
             source='reels.gauge_error.phases[ramp_up]'),
        cell('ramp_up', 'gauge loop through the ramp (delay changing with speed)', '',
             'no model', 'NO_MODEL', note='TR rank 8: planned later'),
        bend_cell('ramp_up', 'ramp_up', 'end'),
    ] + reel_cells('ramp_up', 'ramp_up', 'start') + reel_cells('ramp_up', 'ramp_up', 'end')
    # ---------------------------------------------------------------- reach run speed
    cr_ramp = next((x for x in g(cr, 'by_end', 'friction_held', 'crown', 'ramps', default=[])
                    if x['phase'] == 'ramp_up'), {})
    b_end = crown_at(cr, 'ramp_up', 'end')
    b_run = crown_at(cr, 'steady', 'end')
    cells += [
        cell('reach_run', 'time when the run speed is reached', 's', 'computed', 'TODAY',
             value=ru['end_time_s'], source='timeline.phases[ramp_up].end_time_s'),
        cell('reach_run', 'thermal crown when the run speed is reached (share of steady)', '1',
             'computed', 'TODAY', value=cr_ramp.get('share_of_steady_crown'),
             source='crown.by_end.friction_held.crown.ramps[ramp_up]'),
        cell('reach_run', 'bending move from reaching run speed to the hot roll', 'N per chock',
             'computed', 'NEW', value=None if not (b_end and b_run) else
             b_run['bending_for_flat_n_per_chock'] - b_end['bending_for_flat_n_per_chock'],
             note='a difference of two rows already computed (one helper, L8)',
             source='crown rows [ramp_up,end] and [steady,end]'),
        cell('reach_run', 'time until the bending has moved 90 % of the way to the hot roll',
             's', 'computed', 'NEW', note='read from the crown rows (interval of stack times); '
                                          'no new physics'),
        screw_cells('reach_run', u_run), force_cells('reach_run', u_run),
    ]
    # ---------------------------------------------------------------- run
    for cid, name in (('mill_force', 'roll force'), ('mill_power', 'main drive power'),
                      ('mill_speed', 'roll surface speed'),
                      ('reel_tension_entry', 'entry tension as unwind reel force'),
                      ('reel_tension_exit', 'exit tension as rewind reel force'),
                      ('bending_range', 'bending for a flat strip (hot roll, steady state)'),
                      ('chatter_marks', 'chatter critical speed (a computed limit)'),
                      ('thickness', 'gauge budget against the tolerance'),
                      ('herringbone', 'reduction against the herringbone band'),
                      ('model_domain', 'roll-gap model range')):
        r = setup_row(rows, cid)
        if r is None:
            continue
        cells.append(cell('run', name, r.get('value_unit', ''), 'computed', 'TODAY',
                          value=r.get('value'), limit=r.get('limit'),
                          origin=r.get('limit_origin'), margin=r.get('margin'),
                          note=r.get('status', ''),
                          source=f'setup_check.passes[{label}].rows[{cid}]'))
    cells += [
        cell('run', 'run speed (set-point)', 'm/s', 'computed', 'TODAY', value=u_run,
             origin='entered', note='the pass speed; its window per friction end is the '
                                    'sensitivity run\'s (or the pass search\'s) speed window',
             source='timeline.run_speed_m_s'),
        crown_cell('run', 'steady', 'end'), warm_cell('run'),
    ]
    # ---------------------------------------------------------------- slow-down trigger
    tr = tl['slow_down_trigger']
    cells += [
        cell('slow_down', 'slow-down trigger: entry coil radius', 'm', 'computed', 'TODAY',
             value=tr['entry_coil_radius_m'],
             note=f'{tr["height_above_core_m"]*1e3:.2f} mm above the core, '
                  f'{tr["wraps_of_entry_strip"]:.0f} wraps', source='timeline.slow_down_trigger'),
        cell('slow_down', 'time of the trigger', 's', 'computed', 'TODAY', value=tr['time_s'],
             source='timeline.slow_down_trigger.time_s'),
        bend_cell('slow_down', 'steady', 'end', 'hot roll'),
    ]
    # ---------------------------------------------------------------- ramp down
    rd = phase(tl, 'deceleration')
    cells += [
        cell('ramp_down', 'slow-down rate; time; exit length', 'm/s2, s, m', 'computed',
             'TODAY', value=[g(tl, 'ramps', 'down', 'rate_m_s2'), rd['duration_s'],
                             rd['exit_length_m']], origin='entered', source='timeline.ramps.down'),
        cell('ramp_down', 'screw schedule against speed (as the speed-up, reversed)', 'm',
             'computed', 'TODAY', note='a quasi-static state has no memory: the same states '
                                       'as speeding up, in reverse order (P4R 5.2)',
             source=f'{ss_path}.states'),
        bend_cell('ramp_down', 'deceleration', 'end', 'hot roll'),
    ] + reel_cells('ramp_down', 'deceleration', 'start') \
        + reel_cells('ramp_down', 'deceleration', 'end')
    # ---------------------------------------------------------------- quick stop
    cells += [
        cell('quick_stop', 'stop time and the reel torque and tension error at that rate', '',
             'needs this input', 'NEW',
             note='a foil-mill listing gives 25 / 28 / 75 s for emergency / quick / normal '
                  'stops [TR-DHM VP]; the reel budget at that rate is the ramp-down code with '
                  'another rate (no new physics)'),
    ]
    # ---------------------------------------------------------------- tail
    tp = phase(tl, 'tailout')
    st0 = next((s for s in g(tail, 'states', 'friction_held', default=[])
                if s['entry_tension_fraction'] == 0.0), None)
    cells += [
        cell('tail', 'tail speed; length', 'm/s, m', 'computed', 'TODAY',
             value=[tl['tail_speed_m_s'], tp['exit_length_m']], origin='entered',
             source='timeline'),
        cell('tail', 'roll force at no entry tension (gauge held)', 'N', 'computed', 'TODAY',
             value=g(st0, 'held_gauge', 'force_n'), limit=fmax,
             origin='entered' if fmax else None, source='tail.states.friction_held[0.0]'),
        cell('tail', 'screw move at no entry tension (gauge held)', 'm', 'computed', 'TODAY',
             value=g(st0, 'held_gauge', 'screw_move_m'), source='tail.states.friction_held[0.0]'),
        cell('tail', 'gauge change at no entry tension (screw held)', '1', 'computed', 'TODAY',
             value={e: g(st0, 'held_screw', e, 'change_fraction') for e in ('gap_open',
                                                                           'rolls_touch')},
             source='tail.states.friction_held[0.0].held_screw'),
        cell('tail', 'where the tail leaves the tolerance (share of the entry tension)', '',
             'computed', 'TODAY', value={e: g(tail, 'tolerance', 'by_end', 'friction_held', e,
                                              'words') for e in ('gap_open', 'rolls_touch')},
             origin='published', source='tail.tolerance.by_end'),
        cell('tail', 'entry-span trough threshold (share of its run value)', '1', 'computed',
             'TODAY', value=[(r['entry_tension_fraction'], r.get('share_of_run_value'))
                             for r in g(tail, 'trough_threshold', 'rows', default=[])],
             source='tail.trough_threshold.rows'),
        cell('tail', 'tail pinching, fold-over, tail through the gap', '', 'no model',
             'NO_MODEL', note='not buildable without plant data [TR judgement]'),
        cell('tail', 'press board or strip press before tension is lost', '', 'no model',
             'NO_MODEL', note='plant practice [TR-US580 EX, TR-SPT15 FT]; not modelled'),
    ] + reel_cells('tail', 'tailout', 'end')
    # ---------------------------------------------------------------- heel
    coil = tl['coil']
    cells += [
        cell('heel', 'wraps left on the entry spool', 'wraps', 'computed', 'TODAY',
             value=coil['heel_wraps'], origin='entered', source='timeline.coil.heel_wraps'),
        cell('heel', 'heel length (entry strip; exit-gauge equivalent)', 'm', 'computed',
             'TODAY', value=[coil['heel_entry_length_m'], coil['heel_exit_length_m']],
             source='timeline.coil'),
    ]
    return cells


# ------------------------------------------------------------------------------- verification
# A synthetic "plant recipe" for the demo pass, to show the comparison mechanics (package 5):
# NOT a mill's values.
PLANT = {
    ('threading', 'strip speed while threading'): 0.25,
    ('ramp_up', 'speed-up rate; time; exit length'): 0.4,
    ('threading', 'screw move from the run position that holds the gauge'): -0.0004,
    ('run', 'run speed (set-point)'): 10.0,
    ('run', 'exit tension as rewind reel force'): 1900.0,
    ('threading', 'bending for a flat strip per chock (cold roll, cold start)'): 300e3,
    ('slow_down', 'slow-down trigger: entry coil radius'): 0.153,
    ('heel', 'wraps left on the entry spool'): 5,
}


def compare(cells):
    out = []
    for c in cells:
        key = (c['state'], c['quantity'])
        if key not in PLANT:
            continue
        pv = PLANT[key]
        prop = c['value']
        if isinstance(prop, list):
            prop = prop[0]
        if isinstance(prop, dict):
            prop = prop.get('pointwise', next(iter(prop.values()), None))
        if prop is None and c['by_end']:
            prop = c['by_end'].get('friction_held')
        lim = c['limit']
        if isinstance(lim, list) and len(lim) == 2 and all(isinstance(x, (int, float))
                                                          for x in lim):
            window, inside = lim, lim[0] <= pv <= lim[1]
        elif isinstance(lim, (int, float)) and c['limit_origin'] in ('entered', 'published'):
            window, inside = lim, (pv >= lim if 'minimum' in str(c['note']).lower() or
                                   c['quantity'].startswith('exit tension') else pv <= lim)
        else:
            window, inside = None, None
        out.append({'state': c['state'], 'quantity': c['quantity'], 'plant': pv,
                    'proposed': prop,
                    'difference': None if not isinstance(prop, (int, float)) else pv - prop,
                    'window': window,
                    'plant_inside_window': inside,
                    'words': ('no window: compared with the proposed value only' if inside is None
                              else 'inside the window' if inside else 'outside the window')})
    return out


def summarise(cells, log):
    from collections import Counter
    cnt = Counter(c['build'] for c in cells)
    log(f'  cells: {len(cells)}; build class {dict(cnt)}; user status '
        f'{dict(Counter(c["status"] for c in cells))}')
    for s, words, _ in STATES:
        cs = [c for c in cells if c['state'] == s]
        log(f'  -- {s} ({words}): {len(cs)} cells')
        for c in cs:
            v = c['value'] if c['value'] is not None else c['by_end']
            vs = json.dumps(v, default=str)
            if len(vs) > 150:
                vs = vs[:147] + '...'
            log(f'     [{c["build"]:8s}|{c["status"]:16s}] {c["quantity"][:70]:70s} {vs}'
                + (f'  limit {c["limit"]} ({c["limit_origin"]})' if c['limit'] is not None else '')
                + (f'  margin {c["margin"]:.4g}' if isinstance(c['margin'], (int, float)) else ''))


def markdown(cells, path, title):
    lines = [f'# {title}', '', '| state | quantity | value (per end where there are ends) | '
             'limit (origin) | status | build | source / note |', '|---|---|---|---|---|---|---|']
    for c in cells:
        v = c['value'] if c['value'] is not None else c['by_end']
        vs = json.dumps(v, default=lambda x: str(x))
        if len(vs) > 180:
            vs = vs[:177] + '...'
        lim = '' if c['limit'] is None else f'{c["limit"]} ({c["limit_origin"]})'
        lines.append(f'| {c["state"]} | {c["quantity"]} | {vs.replace("|", "/")} | {lim} | '
                     f'{c["status"]} | {c["build"]} | {(c["source"] or c["note"])[:160]} |')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def live_case():
    c = rc.load('band_diagnosis_along_coil.json')
    md = rc.load('band_diagnosis_mill_data.json')
    f1 = next(r for r in c['schedule'] if r['label'].startswith('F1'))
    for k in ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
              'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s'):
        c['pass'][k] = f1[k]
    assert c['pass']['exit_thickness_m'] == md['pass']['exit_thickness_m']
    sc = c['setup_check']
    sc['route_labels'] = [r['label'] for r in c['schedule'][:4]]
    sc['per_pass'] = 'case_pass_only'
    sc['sensitivity'] = None
    sc['along_coil']['passes'] = [f1['label']]
    c['name'] = 'spec27_s01_live_F1'
    return c


def run_live(log):
    if os.path.exists(LIVE):
        with open(LIVE, encoding='utf-8') as f:
            d = json.load(f)
        log(f'  live result reused from {os.path.basename(LIVE)} (computed in {d["cpu_s"]:.1f} s '
            f'CPU, {d["wall_s"]:.1f} s wall)')
        return d
    case = live_case()
    t, w = time.process_time(), time.time()
    res = bd.diagnose(copy.deepcopy(case), path='setup', lean=True)
    res = json.loads(bd.result_json(res))
    d = {'cpu_s': time.process_time() - t, 'wall_s': time.time() - w,
         'note': 'CPU of the main process only; four cores were busy with another batch',
         'setup_check': {'passes': res['setup_check']['passes'],
                         'along_coil': res['setup_check']['along_coil']},
         'mill_limits_inputs': res['inputs'].get('mill_limits')}
    rc.dump(LIVE, d)
    log(f'  live run: {d["cpu_s"]:.1f} s CPU, {d["wall_s"]:.1f} s wall')
    return d


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else 'both'
    log = rc.Tee(OUT + ('' if which == 'both' else '_' + which) + '.out')
    out = {}
    if which in ('demo', 'both'):
        r = json.load(open(os.path.join(rc.REPO, 'artifacts/band_diagnosis/'
                                                 'along-coil-demo.result.json'), encoding='utf-8'))
        label = r['setup_check']['along_coil']['pass_labels'][0]
        along = r['setup_check']['along_coil']['passes'][label]
        sp = next(p for p in r['setup_check']['passes'] if p['label'] == label)
        lim = rc.effective(rc.load('band_diagnosis_along_coil.json'))['mill_limits']
        log('=== demo: battery-foil worked example, along-coil demo, pass ' + label)
        cells = table(along, sp, lim, label)
        summarise(cells, log)
        cmp_ = compare(cells)
        log('  verification against a SYNTHETIC plant recipe (mechanics only):')
        for x in cmp_:
            log(f'     {x["state"]:10s} {x["quantity"][:55]:55s} plant {x["plant"]} proposed '
                f'{x["proposed"]} window {x["window"]}: {x["words"]}')
        markdown(cells, OUT + '_demo_F2.md', 'State table, battery-foil worked example, F2 '
                 '(assembled from the committed along-coil demo result)')
        out['demo'] = {'label': label, 'cells': cells, 'verification': cmp_}
    if which in ('live', 'both'):
        log('=== live: mill-data scenario, case pass F1 with the demo\'s along-coil inputs')
        d = run_live(log)
        ac = d['setup_check']['along_coil']
        label = ac['pass_labels'][0]
        along = ac['passes'][label]
        sp = next(p for p in d['setup_check']['passes'] if p['label'] == label
                  or p['is_case_pass'])
        lim = rc.effective(rc.load('band_diagnosis_along_coil.json'))['mill_limits']
        cells = table(along, sp, lim, label)
        summarise(cells, log)
        markdown(cells, OUT + '_live_F1.md', 'State table, mill-data scenario, F1 (live set-up '
                 'path run)')
        out['live'] = {'label': label, 'cells': cells, 'cpu_s': d['cpu_s'], 'wall_s': d['wall_s']}
    rc.dump(OUT + ('' if which == 'both' else '_' + which) + '.json', out)


if __name__ == '__main__':
    main()
