"""The recipe record (SPEC27 package 4): per checked pass one run row, and per state of the coil a
table of set-points and expected values, ASSEMBLED from what the set-up check and its along-coil
block already return. No new physics: 72 of the 86 cells of the worked example (the along-coil
demo's F2; its run state is the 15 cells of the run row) are read from existing result paths,
six are formed here from values already computed (one formula, a
difference of two rows, an interval of stack times, a second roll start of the crown part, the
reel arithmetic at another rate), and eight are fixed "no model" cells. A screening record from a
screening model, never a set-up for a mill.

Result keys (added to ``setup_check.recipe`` by ``add_to_block``, called last by
``setup_check.recipe_block`` in its own guard, L6):

- ``passes[]``: one run row per checked pass (SPEC27 section T.1): gauges, reduction, run speed,
  tensions (stress and reel force), flow stress and friction with their sources, expected roll
  force, motor power, roll speed, strip exit temperature, bending for a flat strip, the two
  marking tiers and the weakest margin of the pass, each a cell; what binds each proposed value
  (``binds``, L27) from the pass search when the passes were proposed, else "entered".
- ``states.<label>`` for the passes of the along-coil block: the cells of section T.2, state by
  state (``STATES``), each ``{id, state, quantity_id, plain_name, unit, value | by_end, by_level,
  by_response, limit, limit_kind, limit_origin, limit_words, margin, spread, status, reason,
  source, build, plant, comparison_status, sentence}``.

A cell has exactly one source (L30): ``source`` is the result path its value was read from (a
path into the result of ``band_diagnosis.diagnose``, read by ``resolve_path``; a dict of paths
for a value of several parts; per friction end in ``by_end``), the helper of this module that
formed it, or the reason of a "no model" cell. ``build``: ``TODAY`` read, ``NEW`` formed here,
``NO_MODEL`` fixed. Statuses (``STATUSES``): ``COMPUTED``; ``NEEDS_INPUT`` (the input named with
its key, never a default, L20); ``NO_MODEL`` (the reason); ``NO_VALUE_AT_ANY_END`` (the model
exists and refuses at every friction end, the reasons named); ``NOT_COMPUTED`` (the part of the
result the cell is read from was not formed or failed: never a clean result). Per friction end
``COMPUTED`` or ``REFUSED`` with the end's plain reason; a refused end is never filled from
another end (L15). ``spread`` is ``{min, max, ends, ends_refused}`` over the friction ends that
gave a value: the ends are named, it is never a range of "the" value (SPEC24 A10).

What rests on the tool's unfitted placeholder friction law: every value at that end (named with
the end's words in every sentence). Not resting on it: the run rows (at the reference speed every
end gives the case friction), the timeline, trigger and heel (kinematics), the reel cells
(tension and inertia) and every value at the friction-held end.

``plant`` and ``comparison_status`` (SPEC27 package 5): null in a cell or run row the plant's own
values (``setup_check.recipe.plant``, ``validate_plant``) do not reach; else ``plant`` is the
list of the plant's values aimed at it, each beside the tool's value (per friction end, level
and response where the tool's value has them), the difference (``compare``), the window from an
entered or published limit where one exists and a status (``COMPARISON_STATUSES``), and
``comparison_status`` the list of those statuses in the same order. The block
``setup_check.recipe.comparison`` (``comparison``) holds every comparison of the run: the run rows
of the plant's route (``plant.route: 'entered'``) matched pass by pass with the proposed passes
(or, in "check my passes" mode, with the computed values of the same passes) and every plant
cell. A comparison, never a verdict (L29): a plant value outside a window reads "outside the
window the tool computes from <limit>", one without a window "no window: compared with the
<proposed or computed> value only"; a plant value never replaces a value of the tool, never
enters ``inputs`` or the effective case.

Frames and units: SI (m, s, N, Pa, W, K); a force of the bending per chock; a reel torque at the
motor shaft (``reel_budget``'s frame); a gauge change as a fraction of the gauge. NOT modelled
here: anything the source blocks do not model (register L-RECIPE-07, L-RECIPE-08)."""
import copy
import json
import math

from . import band_process as bproc
from . import exit_temperature
from . import setup_check as sc

KEYS = ('passes', 'states', 'record')
STATUSES = ('COMPUTED', 'NEEDS_INPUT', 'NO_MODEL', 'NO_VALUE_AT_ANY_END', 'NOT_COMPUTED')
END_STATUSES = ('COMPUTED', 'REFUSED')
BUILDS = ('TODAY', 'NEW', 'NO_MODEL')
ROLL_STARTS = ('as_entered', 'both')
STOP_TIME_MAX_S = 120.0
# a speed state's ``heat_reason`` without the oil inputs (``coil_states.PassStates.state``)
OIL_INPUTS_NEEDED = 'needs the oil inputs (tribology)'
ROOTS = ('setup_check.', 'thermal_check.', 'inputs.', 'schedule_sweep.', 'process.')
FRACTION_90 = 0.9               # the share of the bending move the time is asked for (T.2)

# (id, plain words, the coil_course phase the state reads, where one exists)
STATES = (
    ('threading', 'threading', 'threading'),
    ('tension_on', 'tension coming on', 'tension_on'),
    ('ramp_up', 'speeding up', 'ramp_up'),
    ('reach_run', 'reaching the run speed (the hand-over to the run)', 'ramp_up'),
    ('run', 'the run at speed', 'steady'),
    ('slow_down', 'the slow-down trigger (the hand-over to slowing down)', 'deceleration'),
    ('ramp_down', 'slowing down', 'deceleration'),
    ('quick_stop', 'a quick stop', None),
    ('tail', 'the tail', 'tailout'),
    ('heel', 'the heel left on the entry spool', 'heel'),
)
STATE_WORDS = {s: w for s, w, _ in STATES}

# section T.1: the run row of a pass (id, plain name, unit)
RUN_ROWS = (
    ('gauges', 'entry and exit gauge', 'm'),
    ('reduction', 'reduction', 'fraction'),
    ('exit_speed', 'run speed (exit strip)', 'm/s'),
    ('entry_tension', 'entry tension and unwind reel force', 'Pa, N'),
    ('exit_tension', 'exit tension and rewind reel force', 'Pa, N'),
    ('flow_stress', 'mean flow stress', 'Pa'),
    ('friction', 'friction', '1'),
    ('roll_force', 'expected roll force', 'N'),
    ('motor_power', 'main drive motor power', 'W'),
    ('roll_speed', 'roll surface speed', 'm/s'),
    ('strip_exit_temperature', 'strip exit temperature', 'K'),
    ('bending_hot', 'bending for a flat strip, hot roll', 'N per chock'),
    ('model_range', 'roll-gap model inside its range (only marks)', ''),
    ('herringbone', 'reduction against the herringbone band', 'fraction'),
    ('weakest', 'the closest margin of the pass in the set-up table', ''),
)

_REEL_SIDES = (('unwind', 'entry'), ('rewind', 'exit'))


def _reel_cells(state, phase, points, errors):
    out = []
    for pt in points:
        for side, _ in _REEL_SIDES:
            out.append((state, 'reel_torque', side, pt, f'{side} reel motor torque', 'N m',
                        'TODAY', phase))
            if errors:
                out.append((state, 'tension_error', side, pt,
                            f'{side} tension error without inertia compensation', 'N', 'TODAY',
                            phase))
    return out


# section T.2: (state, quantity_id, side, point, plain name, unit, build, phase)
CELLS = (
    ('threading', 'thread_speed', None, None, 'strip speed while threading', 'm/s', 'TODAY',
     None),
    ('threading', 'thread_time_length', None, None, 'time and exit length of threading', 's, m',
     'TODAY', None),
    ('threading', 'thread_tensions', None, None, 'tensions while threading', 'Pa', 'NO_MODEL',
     None),
    ('threading', 'head_gauge', None, None, 'gauge of the strip head at thread speed',
     'fraction', 'NO_MODEL', None),
    ('threading', 'draw_in_max_draft', None, None,
     'largest draft drawn in through a closed gap (friction squared times the roll radius)', 'm',
     'NEW', None),
    ('threading', 'screw_move', None, None,
     'screw move from the run position that holds the gauge', 'm', 'TODAY', None),
    ('threading', 'roll_force', None, None, 'expected roll force, gauge held', 'N', 'TODAY',
     None),
    ('threading', 'gauge_change_held_screw', None, None,
     'exit gauge change if the screw stays at its run position', 'fraction', 'TODAY', None),
    ('threading', 'strip_exit_temperature', None, None, 'strip exit temperature', 'K', 'TODAY',
     None),
    ('threading', 'main_drive_power', None, None, 'main drive motor power', 'W', 'TODAY', None),
    ('threading', 'bending_cold', None, None, 'bending for a flat strip, cold roll',
     'N per chock', 'TODAY', None),
    ('threading', 'bending_warm', None, None, 'bending for a flat strip, warm roll',
     'N per chock', 'NEW', None),
    ('threading', 'crown', None, None, 'thermal crown of the work roll at the end of threading',
     'm', 'TODAY', None),
    ('threading', 'roll_contact', None, None, 'force of the work rolls touching outside the strip',
     'N', 'TODAY', None),
    ('threading', 'coolant', None, None, 'coolant and spray setting (every state)', '',
     'NO_MODEL', None),
    ('tension_on', 'tension_on_time', None, None, 'time with tension coming on', 's', 'TODAY',
     None),
    ('tension_on', 'wraps_before_tension', None, None, 'laps on the rewind before tension',
     'wraps', 'NO_MODEL', None),
    ('tension_on', 'span_build_up', None, None, 'tension build-up in the spans', 's',
     'NO_MODEL', None),
    ('tension_on', 'entry_reel_force', None, None, 'set entry tension reached, as unwind reel force',
     'N', 'TODAY', None),
    ('tension_on', 'exit_reel_force', None, None, 'set exit tension reached, as rewind reel force',
     'N', 'TODAY', None),
) + tuple(_reel_cells('tension_on', 'tension_on', ('end',), False)) + (
    ('ramp_up', 'ramp_rate', None, None, 'speed-up rate, time and exit length', 'm/s², s, m',
     'TODAY', None),
    ('ramp_up', 'screw_schedule', None, None, 'screw move against speed', 'm', 'TODAY', None),
    ('ramp_up', 'largest_force', None, None, 'largest roll force during the ramp', 'N', 'TODAY',
     None),
    ('ramp_up', 'gauge_error_tension', None, None, 'gauge error left by the tension error',
     'fraction', 'TODAY', None),
    ('ramp_up', 'gauge_loop', None, None, 'the gauge loop through the ramp', '', 'NO_MODEL',
     None),
    ('ramp_up', 'bending_cold', None, None, 'bending for a flat strip at the end of speeding up',
     'N per chock', 'TODAY', None),
) + tuple(_reel_cells('ramp_up', 'ramp_up', ('start', 'end'), True)) + (
    ('reach_run', 'run_reached_time', None, None, 'time the run speed is reached', 's', 'TODAY',
     None),
    ('reach_run', 'crown_share', None, None,
     'thermal crown when the run speed is reached, share of steady', 'fraction', 'TODAY', None),
    ('reach_run', 'bending_move_to_hot', None, None,
     'bending move from reaching the run speed to the hot roll', 'N per chock', 'NEW', None),
    ('reach_run', 'time_to_90_percent_bending', None, None,
     'time until the bending has moved 90 % of the way to the hot roll', 's', 'NEW', None),
    ('reach_run', 'screw_move', None, None, 'screw move at the run speed', 'm', 'TODAY', None),
    ('reach_run', 'roll_force', None, None, 'roll force at the run speed', 'N', 'TODAY', None),
) + tuple(('run', rid, None, None, name, unit, 'TODAY', None) for rid, name, unit in RUN_ROWS) + (
    ('run', 'crown_run_end', None, None, 'thermal crown at the end of the run', 'm', 'TODAY',
     None),
    ('run', 'bending_warm', None, None, 'bending for a flat strip, warm roll', 'N per chock',
     'NEW', None),
    ('slow_down', 'trigger_radius', None, None, 'entry coil radius at the slow-down trigger', 'm',
     'TODAY', None),
    ('slow_down', 'trigger_time', None, None, 'time of the slow-down trigger', 's', 'TODAY',
     None),
    ('slow_down', 'bending_hot', None, None, 'bending for a flat strip at the trigger',
     'N per chock', 'TODAY', None),
    ('ramp_down', 'ramp_rate', None, None, 'slow-down rate, time and exit length', 'm/s², s, m',
     'TODAY', None),
    ('ramp_down', 'screw_schedule', None, None,
     'screw move against speed (the speed-up states in reverse order)', 'm', 'TODAY', None),
    ('ramp_down', 'bending_hot', None, None, 'bending for a flat strip at the end of slowing down',
     'N per chock', 'TODAY', None),
) + tuple(_reel_cells('ramp_down', 'deceleration', ('start', 'end'), True)) + (
    ('quick_stop', 'quick_stop', None, None,
     'reel torque and tension error at the stop rate', 'N m, N', 'NEW', None),
    ('tail', 'tail_speed_length', None, None, 'tail speed and length', 'm/s, m', 'TODAY', None),
    ('tail', 'tail_force', None, None, 'roll force at no entry tension, gauge held', 'N',
     'TODAY', None),
    ('tail', 'tail_screw_move', None, None, 'screw move at no entry tension, gauge held', 'm',
     'TODAY', None),
    ('tail', 'tail_gauge_change', None, None, 'gauge change at no entry tension, screw held',
     'fraction', 'TODAY', None),
    ('tail', 'tail_tolerance', None, None, 'where the tail leaves the thickness tolerance', '',
     'TODAY', None),
    ('tail', 'trough_threshold', None, None,
     'entry-span trough threshold, share of its run value', 'fraction', 'TODAY', None),
    ('tail', 'tail_pinching', None, None, 'tail pinching, fold-over, the tail through the gap',
     '', 'NO_MODEL', None),
    ('tail', 'press_board', None, None, 'press board before tension is lost', '', 'NO_MODEL',
     None),
) + tuple(_reel_cells('tail', 'tailout', ('end',), False)) + (
    ('heel', 'heel_wraps', None, None, 'laps left on the entry spool', 'wraps', 'TODAY', None),
    ('heel', 'heel_length', None, None, 'heel length (entry strip; exit-gauge equivalent)', 'm',
     'TODAY', None),
)


def cell_id(state, qid, side=None, point=None):
    return '.'.join(x for x in (state, qid, side, point) if x)


CELL_IDS = tuple(cell_id(c[0], c[1], c[2], c[3]) for c in CELLS)
_SPEC = {cell_id(c[0], c[1], c[2], c[3]): c for c in CELLS}

# L30: the fixed "no model" cells, each with its reason and source; never filled whatever is
# entered. ``status`` 'NEEDS_INPUT' where the value is plant practice no input of the tool takes
NO_MODEL_CELLS = {
    'threading.thread_tensions': {
        'status': 'NO_MODEL',
        'reason': 'the head runs without tension until it is on the reel, and the roll gap at no '
                  'entry and no exit tension is not solved (the tail estimate drops the entry '
                  'tension only)',
        'source': '[derived in SPEC27]'},
    'threading.head_gauge': {
        'status': 'NO_MODEL',
        'reason': 'not buildable without plant data: the foil roll-gap models stop at the '
                  'friction of thread speed',
        'source': '[TR judgement]'},
    'threading.coolant': {
        'status': 'NO_MODEL',
        'reason': 'no model of the tool proposes a coolant or spray setting per state; the spray '
                  'header is held as entered in every state (the flatness loop, where entered, '
                  'gives steady zone levels of the run only)',
        'source': 'no model'},
    'tension_on.wraps_before_tension': {
        'status': 'NO_MODEL',
        'reason': 'plant practice the tool has no model for (no model of how the first laps hold): '
                  'about 1.5 laps with a gripper and 2 to 3 under a belt wrapper in the '
                  'sources; no input of the tool sets it, and the plant\'s own value can be '
                  'entered with the plant\'s recipe values (setup_check.recipe.plant), where it '
                  'is shown and not compared',
        'source': '[TR 1.1 (e)]'},
    'tension_on.span_build_up': {
        'status': 'NO_MODEL',
        'reason': 'the build-up of tension in the spans and the first laps needs a transient of '
                  'the span, reel and roll gap, a new solver: planned later',
        'source': '[TR rank 7]'},
    'ramp_up.gauge_loop': {
        'status': 'NO_MODEL',
        'reason': 'the gauge loop with a delay that changes with speed needs a new solver: '
                  'planned later',
        'source': '[TR rank 8]'},
    'tail.tail_pinching': {
        'status': 'NO_MODEL',
        'reason': 'not buildable without plant data: no pinching or fold-over model for cold '
                  'strip or foil exists',
        'source': '[TR judgement]'},
    'tail.press_board': {
        'status': 'NO_MODEL',
        'reason': 'plant practice, not modelled',
        'source': '[TR 1.3 (c)]'},
}
NEW_CELLS = ('threading.draw_in_max_draft', 'threading.bending_warm',
             'reach_run.bending_move_to_hot', 'reach_run.time_to_90_percent_bending',
             'run.bending_warm', 'quick_stop.quick_stop')

STATUS_WORDS = {'COMPUTED': 'computed', 'NEEDS_INPUT': 'needs this input',
                'NO_MODEL': 'no model', 'NO_VALUE_AT_ANY_END': 'no value at any friction end',
                'NOT_COMPUTED': 'not computed'}
ORIGIN_WORDS = {'entered': 'entered', 'published': 'published', 'computed':
                'computed by the tool', 'catalogue': 'published', 'the pass': 'the pass itself'}
KEY_WORDS = {'gap_open': 'with the gap open',
             'rolls_touch': 'with the work rolls touching outside the strip',
             'rolls_touch_other': 'with the work rolls touching, the other estimate',
             'pointwise': 'pointwise level', 'kernel': 'kernel level',
             'entry_thickness_m': 'entry', 'exit_thickness_m': 'exit',
             'stress_pa': 'stress', 'reel_force_n': 'reel force',
             'duration_s': 'time', 'exit_length_m': 'exit length', 'rate_m_s2': 'rate',
             'speed_m_s': 'speed', 'entry_length_m': 'entry strip',
             'unwind': 'unwind', 'rewind': 'rewind', 'start': 'at the start',
             'end': 'at the end',
             'torque_motor_shaft_n_m': 'motor torque',
             'tension_error_without_compensation_n': 'tension error without compensation',
             'without_compensation': 'without inertia compensation',
             'with_compensation': 'with inertia compensation'}
MODEL_RANGE_WORDS = {'INSIDE_MODEL_RANGE': 'inside the roll-gap model\'s range',
                     'OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL':
                         'outside the roll-gap model\'s range: the result is doubtful'}
UNIT_OF = {'duration_s': 's', 'exit_length_m': 'length', 'rate_m_s2': 'm/s²', 'speed_m_s': 'm/s',
           'entry_thickness_m': 'm', 'exit_thickness_m': 'm', 'stress_pa': 'Pa',
           'reel_force_n': 'N', 'entry_length_m': 'length', 'torque_motor_shaft_n_m': 'N m',
           'tension_error_without_compensation_n': 'N'}
ENTERED_BINDS = {'by': 'entered', 'what': 'your value (the route you entered)',
                 'origin': 'entered'}
BASIS = (
    'The recipe record is assembled from the set-up check and its along-coil block: each value '
    'is read from the result path named in its source, or formed by one named helper from values '
    'already computed (no new physics), or is a fixed "no model" cell with its reason.',
    'Every limitation of the along-coil block holds in the state table (register L-COIL-RUN-01 '
    'to -07, L-RECIPE-07): quasi-static states, a prescribed ramp, the steel benchmark\'s clause; '
    'the run rows are the set-up table\'s own rows of each pass.',
    'The values at the end "friction from the tool\'s unfitted placeholder law" rest on an '
    'unfitted law; the run rows, the timeline, trigger and heel, the reel cells and every value '
    'with friction held do not.',
    'Not a recipe for a mill: every value is a screening value from a screening model.',
)


# SPEC27 package 6 (review): the recipe at a glance. The machine settings and expected values that
# recur across the states, one family per row: (family, row name, what the row shows where a
# state has a special form, the states the family belongs to). A state outside a family's states
# reads "not applicable" there; a state inside them with no cell of the family is left blank (the
# record gives no value of it in that state). Presentation only: no cell, value or status changes.
FAMILIES = (
    ('strip_speed', 'strip speed', 'the tail: the speed of the tail', (
        'threading', 'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down',
        'quick_stop', 'tail')),
    ('speed_change_rate', 'rate of speed change', '', ('ramp_up', 'ramp_down', 'quick_stop')),
    ('screw_move', 'screw move from the run position', 'ramps: smallest to largest over the '
     'speeds; the tail: at no entry tension, gauge held', (
         'threading', 'tension_on', 'ramp_up', 'reach_run', 'slow_down', 'ramp_down',
         'quick_stop', 'tail')),
    ('roll_force', 'roll force', 'speeding up: the largest during the ramp; the tail: at no '
     'entry tension, gauge held', (
         'threading', 'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down',
         'quick_stop', 'tail')),
    ('entry_tension', 'entry tension, as unwind reel force', '', (
        'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down', 'quick_stop',
        'tail')),
    ('exit_tension', 'exit tension, as rewind reel force', '', (
        'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down', 'quick_stop',
        'tail')),
    ('unwind_torque', 'unwind reel motor torque', 'ramps: at the start and at the end', (
        'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down', 'quick_stop',
        'tail')),
    ('rewind_torque', 'rewind reel motor torque', 'ramps: at the start and at the end', (
        'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down', 'quick_stop',
        'tail')),
    ('bending_cold', 'bending for a flat strip, cold roll', 'speeding up: at its end', (
        'threading', 'tension_on', 'ramp_up')),
    ('bending_hot', 'bending for a flat strip, hot roll', 'slowing down: at its end', (
         'reach_run', 'run', 'slow_down', 'ramp_down', 'quick_stop', 'tail')),
    ('bending_warm', 'bending for a flat strip, warm roll', '', (
        'threading', 'tension_on', 'ramp_up', 'reach_run', 'run')),
    ('main_drive_power', 'main drive motor power', '', (
        'threading', 'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down',
        'quick_stop', 'tail')),
    ('strip_exit_temperature', 'strip exit temperature', '', (
        'threading', 'tension_on', 'ramp_up', 'reach_run', 'run', 'slow_down', 'ramp_down',
        'quick_stop', 'tail')),
    ('coolant', 'coolant and spray', 'one setting for every state',
     tuple(s for s, _, _ in STATES)),
)
# the cell id of the record (``cell_id``, the cell's ``id``) -> its family; a cell is in one family
# at most, and a cell in none is shown in its state's list only
CELL_FAMILY = {
    'threading.thread_speed': 'strip_speed', 'run.exit_speed': 'strip_speed',
    'tail.tail_speed_length': 'strip_speed',
    'ramp_up.ramp_rate': 'speed_change_rate', 'ramp_down.ramp_rate': 'speed_change_rate',
    'threading.screw_move': 'screw_move', 'ramp_up.screw_schedule': 'screw_move',
    'reach_run.screw_move': 'screw_move', 'ramp_down.screw_schedule': 'screw_move',
    'tail.tail_screw_move': 'screw_move',
    'threading.roll_force': 'roll_force', 'ramp_up.largest_force': 'roll_force',
    'reach_run.roll_force': 'roll_force', 'run.roll_force': 'roll_force',
    'tail.tail_force': 'roll_force',
    'tension_on.entry_reel_force': 'entry_tension', 'run.entry_tension': 'entry_tension',
    'tension_on.exit_reel_force': 'exit_tension', 'run.exit_tension': 'exit_tension',
    'threading.bending_cold': 'bending_cold', 'ramp_up.bending_cold': 'bending_cold',
    'run.bending_hot': 'bending_hot', 'slow_down.bending_hot': 'bending_hot',
    'ramp_down.bending_hot': 'bending_hot',
    'threading.bending_warm': 'bending_warm', 'run.bending_warm': 'bending_warm',
    'threading.main_drive_power': 'main_drive_power', 'run.motor_power': 'main_drive_power',
    'threading.strip_exit_temperature': 'strip_exit_temperature',
    'run.strip_exit_temperature': 'strip_exit_temperature',
    'threading.coolant': 'coolant',
}
for _side, _fam in (('unwind', 'unwind_torque'), ('rewind', 'rewind_torque')):
    for _state, _points in (('tension_on', ('end',)), ('ramp_up', ('start', 'end')),
                            ('ramp_down', ('start', 'end')), ('tail', ('end',))):
        for _point in _points:
            CELL_FAMILY[f'{_state}.reel_torque.{_side}.{_point}'] = _fam
# the part of a cell's value a family shows (a cell whose value has several named parts)
FAMILY_PART = {'speed_change_rate': 'rate_m_s2', 'strip_speed': 'speed_m_s',
               'entry_tension': 'reel_force_n', 'exit_tension': 'reel_force_n'}
# a family whose one cell holds for every state (shown once across the states)
EVERY_STATE_FAMILIES = ('coolant',)


def cell_family(c):
    """The family of a state cell in the recipe at a glance, or None (its state's list only)."""
    return CELL_FAMILY.get(c.get('id'))


# SPEC27 package 6: the statement that opens the recipe wherever it is shown, and what the recipe
# does not cover (the scope of SPEC27, in plain words); kept in the record so that the report and
# the app read one wording
STATEMENT = ('A proposal within the limits the tool knows of, from a screening model on the values '
             'entered: not a set-up for a mill and not a verdict.')
OUT_OF_SCOPE = (
    'The gauge of the strip head at thread speed, and tail pinching or fold-over: not buildable '
    'without plant data (the foil roll-gap models stop at the friction of thread speed; no '
    'pinching model for cold strip or foil exists). They stay "no model" cells of the state '
    'table.',
    'The build-up of tension in the spans with the first laps, and the gauge loop with a delay '
    'that changes with speed: each needs a new solver and is planned later. Both are "no model" '
    'cells.',
    'The profile handed from one pass to the next: each pass is computed on its own, from the '
    'entry profile entered for it.',
    'A coolant or spray setting per state: no model of the tool proposes one; the spray header '
    'is held as entered in every state.',
    'A doubled pass and products outside the single-stand screen: the search stops at the gauge '
    'before doubling and says so.',
    'A speed term of the flow stress and a law of friction against speed for aluminium in '
    'kerosene: none exists in the sources, so the speed windows are given per friction end.',
)


# ============================================================================== paths
def _bracket_end(text, i):
    depth, in_str, esc = 0, False, False
    for j in range(i + 1, len(text)):
        c = text[j]
        if in_str:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c in '{[':
            depth += 1
        elif c in '}]':
            if depth == 0 and c == ']':
                return j
            depth -= 1
    raise ValueError(f'path {text!r}: an unclosed bracket')


def resolve_path(root, text):
    """The value at a result path of this module: names joined by dots; ``["key"]`` a dict key
    (JSON text); ``[i]`` a list index; ``[{"k": v, ...}]`` the one list item whose keys equal
    those values (KeyError when none or more than one does)."""
    i, n, cur = 0, len(text), root
    while i < n:
        c = text[i]
        if c == '.':
            i += 1
            continue
        if c == '[':
            j = _bracket_end(text, i)
            arg = json.loads(text[i + 1:j])
            if isinstance(arg, dict):
                hits = [x for x in cur if isinstance(x, dict)
                        and all(k in x and x[k] == v for k, v in arg.items())]
                if len(hits) != 1:
                    raise KeyError(f'path {text!r}: {len(hits)} items match {arg}')
                cur = hits[0]
            else:
                cur = cur[arg]
            i = j + 1
            continue
        j = i
        while j < n and text[j] not in '.[':
            j += 1
        cur = cur[text[i:j]]
        i = j
    return cur


def _key(k):
    return '[' + json.dumps(k, ensure_ascii=False) + ']'


def _sel(items, **kv):
    """(the one item of ``items`` with these key values, its path selector); the index when the
    keys do not single it out."""
    hits = [i for i, x in enumerate(items or []) if isinstance(x, dict)
            and all(k in x and x[k] == v for k, v in kv.items())]
    if not hits:
        return None, None
    if len(hits) == 1:
        return items[hits[0]], '[' + json.dumps(kv, ensure_ascii=False) + ']'
    return items[hits[0]], f'[{hits[0]}]'


def is_path(source):
    """A result path (a template naming each end, level or response with <...> is not)."""
    return isinstance(source, str) and source.startswith(ROOTS) and '<' not in source


def sourced(cell):
    """Every (value, source path, offset) pair of a cell: a dict with ``value`` and a ``source``
    path (or a dict of paths for a value of several parts), anywhere in the cell; ``offset`` a
    unit change named in ``source_offset`` (degrees Celsius to kelvin)."""
    out = []

    def walk(x):
        if isinstance(x, dict):
            v, s = x.get('value'), x.get('source')
            if v is not None and is_path(s):
                out.append((v, s, x.get('source_offset')))
            elif isinstance(v, dict) and isinstance(s, dict):
                for k, p in s.items():
                    if is_path(p) and v.get(k) is not None:
                        out.append((v[k], p, None))
            for k, y in x.items():
                if k not in ('value', 'source'):
                    walk(y)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(cell)
    return out


# ============================================================================== words
def _q(v, unit):
    if isinstance(v, bool) or v is None:
        return 'no value'
    if isinstance(v, str):
        return v
    if unit in ('', '1'):
        return sc._g(v)
    if unit == 'length':                 # a strip length: metres from 1 m up
        return f'{sc._g(v)} m' if abs(v) >= 1.0 else sc.q(v, 'm')
    return sc.q(v, unit)


def _words(v, unit=''):
    """Plain words for a value of a cell (a number, a dict of parts or a list of points)."""
    if isinstance(v, dict):
        parts = []
        for k, x in v.items():
            if k in ('source', 'source_offset', 'status'):
                continue
            parts.append(f'{KEY_WORDS.get(k, k.replace("_", " "))} '
                         f'{_words(x, UNIT_OF.get(k, unit))}')
        return ', '.join(parts)
    if isinstance(v, list):
        return ', '.join(_words(x, unit) for x in v)
    return _q(v, unit)


def _end_words(words, e):
    return (words or {}).get(e) or e.replace('_', ' ')


def _by_end_words(by_end, unit, words):
    parts = []
    for e, x in by_end.items():
        w = _end_words(words, e)
        if x['status'] == 'REFUSED':
            parts.append(f'{w}: no value ({x["reason"]})')
            continue
        if x.get('value') is not None:
            parts.append(f'{w}: {_words(x["value"], unit)}' + (
                f' ({x["note"]})' if x.get('note') else ''))
        elif x.get('by_level'):
            parts.append(f'{w}: ' + _sub_words(x['by_level'], unit))
        elif x.get('by_response'):
            parts.append(f'{w}: ' + _sub_words(x['by_response'], unit))
        elif x.get('points'):
            parts.append(f'{w}: ' + ', '.join(
                f'at {_q(p["exit_speed_m_s"], "m/s")} ' + (
                    'no value' if p['status'] != 'COMPUTED' else
                    _sub_words(p['by_response'], unit) if p.get('by_response') else
                    _words(p.get('value'), unit)) for p in x['points']))
    return '; '.join(parts)


def _kw(k):
    return ', '.join(KEY_WORDS.get(x, x.replace('_', ' ')) for x in str(k).split('.'))


def _sub_words(d, unit):
    return ', '.join(f'{_kw(k)} ' + (x['words'] if x.get('words') else
                                     _words(x.get('value'), unit))
                     for k, x in d.items() if x.get('value') is not None)


def value_words(c, end_words=None):
    """The value of a computed cell in words (per friction end, level or response where it has
    them), as its sentence says it; the report's state table shows this part alone."""
    if c.get('by_end'):
        return _by_end_words(c['by_end'], c['unit'], end_words)
    if c.get('by_level'):
        return _sub_words(c['by_level'], c['unit'])
    if c.get('by_response'):
        return _sub_words(c['by_response'], c['unit'])
    if c.get('value_words'):
        return c['value_words']
    return _words(c.get('value'), c['unit'])


def sentence(c, end_words=None):
    """One plain sentence per cell and status (L2)."""
    name = c['plain_name'][0].upper() + c['plain_name'][1:]
    head = f'{name} ({STATE_WORDS.get(c["state"], c["state"])})'
    st = c['status']
    if st == 'NO_MODEL':
        return f'{head}: no model: {c["reason"]}.'
    if st == 'NEEDS_INPUT':
        return f'{head}: needs {c["reason"]}.'
    if st == 'NOT_COMPUTED':
        return f'{head}: not computed: {c["reason"]}.'
    if st == 'NO_VALUE_AT_ANY_END':
        return f'{head}: no value at any friction end: {c["reason"]}.'
    s = f'{head}: {value_words(c, end_words)}'
    if c.get('limit_words'):
        s += f'; {c["limit_words"]}'
    if c.get('reason'):
        s += f'; {c["reason"]}'
    return s.rstrip('.') + '.'


# ============================================================================== cells
def _cell(spec_id, status='COMPUTED', **kw):
    state, qid, side, point, plain, unit, build, _ = _SPEC[spec_id]
    c = {'id': spec_id, 'state': state, 'quantity_id': qid, 'side': side, 'point': point,
         'plain_name': plain, 'unit': unit, 'value': None, 'by_end': None, 'by_level': None,
         'by_response': None, 'limit': None, 'limit_kind': None, 'limit_origin': None,
         'limit_words': '', 'margin': None, 'spread': None, 'status': status, 'reason': '',
         'source': None, 'build': build, 'plant': None, 'comparison_status': None}
    c.update(kw)
    return c


def _gated(spec_id, gate):
    """A cell whose source block is not usable: NEEDS_INPUT with the missing inputs, else
    NOT_COMPUTED with the block's own words."""
    status, reason = gate
    return _cell(spec_id, status=status, reason=reason)


def gate_of(block, what, ok=('COMPUTED',)):
    """None when ``block`` is usable; else (status, reason) for the cells read from it."""
    if not isinstance(block, dict):
        return ('NOT_COMPUTED', f'{what} is not in the result')
    st = block.get('status')
    if st in ok:
        return None
    if st == 'NOT_SUPPLIED':
        return ('NEEDS_INPUT', 'the along-coil inputs (setup_check.along_coil)')
    missing = block.get('missing') or []
    if str(st).startswith('NOT_COMPUTED_NEEDS_INPUT') and missing:
        return ('NEEDS_INPUT', '; '.join(f'{m.get("name", "")} ({m.get("key", "")})'
                                         for m in missing))
    words = block.get('sentence') or block.get('error') or block.get('reason') or ''
    return ('NOT_COMPUTED', f'{what} was not formed' + (f' ({_strip(words)})' if words else ''))


def _strip(s):
    return str(s).rstrip('.').strip()


def _lower(s):
    return s[:1].lower() + s[1:]


def no_model_cell(spec_id):
    """A fixed cell of ``NO_MODEL_CELLS`` (L30): the same whatever else is entered."""
    nm = NO_MODEL_CELLS[spec_id]
    return _cell(spec_id, status=nm['status'], reason=nm['reason'], source=nm['source'])


def _spread(by_end):
    vals = {e: x['value'] for e, x in by_end.items()
            if x['status'] == 'COMPUTED' and isinstance(x.get('value'), (int, float))}
    refused = [e for e, x in by_end.items() if x['status'] == 'REFUSED']
    if not vals:
        return {'min': None, 'max': None, 'ends': [], 'ends_refused': refused}
    return {'min': min(vals.values()), 'max': max(vals.values()), 'ends': list(vals),
            'ends_refused': refused}


def _by_end_cell(spec_id, by_end, **kw):
    """A cell over the friction ends: COMPUTED when one end gives a value, else
    NO_VALUE_AT_ANY_END with each end's reason (never filled from another end, L15)."""
    if by_end and all(x['status'] == 'REFUSED' for x in by_end.values()):
        reasons = '; '.join(f'{e.replace("_", " ")}: {x["reason"]}' for e, x in by_end.items())
        kw['reason'] = reasons + (f' ({_strip(kw["reason"])})' if kw.get('reason') else '')
        return _cell(spec_id, status='NO_VALUE_AT_ANY_END', by_end=by_end,
                     spread=_spread(by_end), **kw)
    return _cell(spec_id, by_end=by_end, spread=_spread(by_end), **kw)


def _refused(state):
    return {'status': 'REFUSED', 'reason': _strip(state.get('reason') or
                                                  'the roll-gap model gives no state here')}


def _limit_words(name, limit, unit, origin, kind='maximum', key=None):
    if limit is None:
        return (f'no {name} entered, so it is not checked' + (f': needs {key}' if key else ''))
    lw = (f'{_q(limit[0], unit)} to {_q(limit[1], unit)}' if isinstance(limit, (list, tuple))
          else _q(limit, unit))
    return f'against {name} of {lw} ({ORIGIN_WORDS.get(origin, origin)})'


def _margin_min(by_end):
    ms = [x['margin'] for x in by_end.values()
          if x['status'] == 'COMPUTED' and isinstance(x.get('margin'), (int, float))]
    return min(ms) if ms else None


# ============================================================================== the run row
def _row(entry, cid):
    return next((r for r in (entry or {}).get('rows') or [] if r.get('class_id') == cid), None)


def _p_pass(label):
    return f'setup_check.passes[{json.dumps({"label": label}, ensure_ascii=False)}]'


def _p_row(label, cid):
    return f'{_p_pass(label)}.rows[{json.dumps({"class_id": cid})}]'


def _input_path(label, is_case_alone, key):
    if is_case_alone:
        return f'inputs.pass.{key}'
    return f'inputs.schedule[{json.dumps({"label": label}, ensure_ascii=False)}].{key}'


def _entered(result, label, is_case_alone, key, value):
    """(path, words) of a route value: the input as entered when it equals the value the engine
    used, else the process models' (the work-hardening law; an estimate)."""
    try:
        if resolve_path(result, _input_path(label, is_case_alone, key)) == value:
            return _input_path(label, is_case_alone, key), 'entered'
    except (KeyError, IndexError, TypeError, ValueError):
        pass
    if key == 'mean_flow_stress_pa':
        rows = ((result.get('process') or {}).get('flow_stress') or {}).get('passes') or []
        r, s = _sel(rows, label=label)
        if r is not None and r.get('used_mean_flow_stress_pa') == value:
            return (f'process.flow_stress.passes{s}.used_mean_flow_stress_pa',
                    'the work-hardening law')
    return None, 'as the tool used it (the effective case)'


def _row_value_cell(spec_id, row, path, quantity=None, name='', key=None, origin_words=None):
    """A run-row cell read from a set-up row: the value of its check of ``quantity`` (or the
    row's value), the limit, its origin (``origin_words``: said instead of its code's words) and
    the margin."""
    if row is None:
        return _cell(spec_id, status='NOT_COMPUTED',
                     reason='the set-up table has no row for it for this product')
    src = path + '.value'
    v, lim, kind, margin = row.get('value'), row.get('limit'), row.get('limit_kind'), \
        row.get('margin')
    if quantity is not None:
        c, s = _sel(row.get('checks') or [], quantity=quantity)
        if c is not None:
            v, src = c.get('value'), f'{path}.checks{s}.value'
            lim, margin = c.get('limit'), c.get('margin')
            kind = 'minimum' if c.get('check') == 'minimum' else 'maximum'
    if v is None:
        if row.get('status') == 'LIMIT_NOT_ENTERED':
            return _cell(spec_id, status='NEEDS_INPUT', check_status=row.get('status'),
                         reason='the mill data sheet (mill_limits): the set-up table reads this '
                                'value from the check of the mill limits')
        return _cell(spec_id, status='NOT_COMPUTED', check_status=row.get('status'),
                     reason=_strip(row.get('sentence_short') or row.get('sentence') or
                                   'the set-up table has no value for it'))
    unit = _SPEC[spec_id][5]
    origin = row.get('limit_origin') if lim is not None else None
    return _cell(spec_id, value=v, source=src, limit=lim, limit_kind=kind if lim is not None
                 else None, limit_origin=origin, margin=margin if lim is not None else None,
                 check_status=row.get('status'),
                 limit_words=_limit_words(name, lim, unit, origin_words or origin, kind, key))


def _made_to_stop(search_pass, tier):
    """Whether the search was asked to let this limit, one that only marks by default, stop a
    pass (the checks of its pass say so)."""
    return any(c.get('tier') == tier and c.get('blocks')
               for c in (search_pass or {}).get('checks') or [])


def run_row(result, entry, p, search_pass=None, search_path=None):
    """The run row of one checked pass (section T.1): ``entry`` the set-up check's pass
    (``setup_check.passes[]``), ``p`` the route pass (``setup_check.route``: label, src,
    row_index), ``search_pass`` the pass search's pass when the passes were proposed (with its
    result path ``search_path``)."""
    label, src = p['label'], p['src']
    alone = p.get('row_index') == 0
    cells = []
    proposed = search_pass is not None

    def sid(rid):
        return f'run.{rid}'

    def rsrc(key, value, sp_key=None):
        if proposed and sp_key is not None:
            return f'{search_path}.{sp_key}', 'proposed by the pass search'
        return _entered(result, label, alone, key, value)

    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    s0, w0 = rsrc('entry_thickness_m', h0, 'entry_thickness_m')
    s1, _ = rsrc('exit_thickness_m', h1, 'exit_thickness_m')
    cells.append(_cell(sid('gauges'), value={'entry_thickness_m': h0, 'exit_thickness_m': h1},
                       source={'entry_thickness_m': s0, 'exit_thickness_m': s1},
                       source_words=w0,
                       binds=search_pass['gauges_binds'] if proposed else dict(ENTERED_BINDS)))
    red = 1.0 - h1 / h0
    if proposed:
        cells.append(_cell(sid('reduction'), value=search_pass['reduction'],
                           source=f'{search_path}.reduction', source_words='the pass search',
                           binds=search_pass.get('reduction_binds'),
                           **_headroom(search_pass)))
    else:
        rows = (result.get('schedule_sweep') or {}).get('rows') or []
        r, s = _sel(rows, label=label)
        if r is not None and r.get('reduction_fraction') is not None:
            cells.append(_cell(sid('reduction'), value=r['reduction_fraction'],
                               source=f'schedule_sweep.rows{s}.reduction_fraction',
                               source_words='the per-pass scan of the route',
                               binds=dict(ENTERED_BINDS)))
        else:
            cells.append(_cell(sid('reduction'), value=red, source='recipe_record.run_row',
                               source_words='one minus the exit over the entry gauge',
                               binds=dict(ENTERED_BINDS)))
    u = src['exit_speed_m_s']
    su, wu = rsrc('exit_speed_m_s', u, 'exit_speed.value_m_s')
    window = (search_pass.get('exit_speed') or {}).get('window') if proposed else None
    cells.append(_cell(sid('exit_speed'), value=u, source=su, source_words=wu,
                       binds=search_pass['exit_speed']['binds'] if proposed
                       else dict(ENTERED_BINDS), window=window,
                       reason='' if window is not None else
                       'a speed window per friction end is formed for a proposed pass'))
    for side, h, rid, cid in (('entry', h0, 'entry_tension', 'reel_tension_entry'),
                              ('exit', h1, 'exit_tension', 'reel_tension_exit')):
        t = src[f'{side}_tension_pa']
        st, wt = rsrc(f'{side}_tension_pa', t, f'{side}_tension.value_pa')
        row = _row(entry, cid)
        chk, s = _sel((row or {}).get('checks') or [], quantity=f'{side}_reel_tension_n')
        val = {'stress_pa': t}
        source = {'stress_pa': st}
        kw = {}
        if chk is not None and chk.get('value') is not None:
            val['reel_force_n'] = chk['value']
            source['reel_force_n'] = f'{_p_row(label, cid)}.checks{s}.value'
            lim = row.get('limit') if row.get('status') != 'LIMIT_NOT_ENTERED' else None
            if lim is not None:
                rng = [c.get('limit') for c in row.get('checks') or []]
                kw = {'limit': rng if len(rng) == 2 and None not in rng else lim,
                      'limit_kind': 'window' if len(rng) == 2 and None not in rng
                      else row.get('limit_kind'), 'limit_origin': row.get('limit_origin'),
                      'margin': row.get('margin'), 'check_status': row.get('status')}
                kw['limit_words'] = _limit_words(
                    f'the entered {"unwind" if side == "entry" else "rewind"} tension range',
                    kw['limit'], 'N', kw['limit_origin'])
        elif proposed:
            val['reel_force_n'] = search_pass[f'{side}_tension']['reel_force_n']
            source['reel_force_n'] = f'{search_path}.{side}_tension.reel_force_n'
        if 'limit' not in kw:
            kw['limit_words'] = _limit_words(
                f'{"unwind" if side == "entry" else "rewind"} tension range',
                None, 'N', None, key=f'mill_limits.{side}_reel_tension_range_n')
        binds = search_pass[f'{side}_tension']['binds'] if proposed else dict(ENTERED_BINDS)
        cells.append(_cell(sid(rid), value=val, source=source, source_words=wt, binds=binds,
                           tension_moved=(search_pass[f'{side}_tension'].get('tension_moved')
                                          if proposed else None), **kw))
    y = src['mean_flow_stress_pa']
    sy, wy = rsrc('mean_flow_stress_pa', y, 'flow_stress.value_pa')
    cells.append(_cell(sid('flow_stress'), value=y, source=sy, source_words=wy,
                       binds=search_pass['flow_stress']['binds'] if proposed
                       else dict(ENTERED_BINDS)))
    fs = (entry or {}).get('friction_source') or {}
    if fs.get('friction_used') is not None:
        cells.append(_cell(sid('friction'), value=fs['friction_used'],
                           source=f'{_p_pass(label)}.friction_source.friction_used',
                           source_words=_strip(fs.get('words') or fs.get('source') or ''),
                           binds=search_pass['friction']['binds'] if proposed
                           else dict(ENTERED_BINDS)))
    else:
        cells.append(_cell(sid('friction'), status='NOT_COMPUTED',
                           reason='the set-up table names no friction for this pass'))
    cells.append(_row_value_cell(sid('roll_force'), _row(entry, 'mill_force'),
                                 _p_row(label, 'mill_force'), 'separating_force_n',
                                 'the mill\'s maximum roll force', 'mill_limits.'
                                 'max_separating_force_n'))
    cells.append(_row_value_cell(sid('motor_power'), _row(entry, 'mill_power'),
                                 _p_row(label, 'mill_power'), 'motor_power_w',
                                 'the main-drive power curve', 'mill_limits.'
                                 'main_drive_power_curve'))
    cells.append(_row_value_cell(sid('roll_speed'), _row(entry, 'mill_speed'),
                                 _p_row(label, 'mill_speed'), 'roll_surface_speed_m_s',
                                 'the mill\'s maximum roll surface speed', 'mill_limits.'
                                 'max_roll_surface_speed_m_s'))
    cells.append(_temperature_cell(result, entry, label))
    cells.append(_bending_row_cell(entry, label))
    mr = (entry or {}).get('model_range') or {}
    mrow = _row(entry, 'model_domain')
    if mr.get('status'):
        cells.append(_cell(sid('model_range'), value=mr['status'],
                           value_words=MODEL_RANGE_WORDS.get(mr['status'], 'not known'),
                           source=f'{_p_pass(label)}.model_range.status',
                           check_status=(mrow or {}).get('status'),
                           **({'plain_name': 'roll-gap model inside its range',
                               'limit_words': 'you let the roll-gap model\'s range stop a pass'}
                              if _made_to_stop(search_pass, 'model_range') else
                              {'tier': 'marks',
                               'limit_words': 'the roll-gap model\'s range marks a pass and does '
                                              'not stop it'}),
                           reason=_strip((mrow or {}).get('sentence_short') or '')))
    else:
        cells.append(_cell(sid('model_range'), status='NOT_COMPUTED',
                           reason='the set-up table has no model range for this pass'))
    hb = _row(entry, 'herringbone')
    c = _row_value_cell(sid('herringbone'), hb, _p_row(label, 'herringbone'), None,
                        'the herringbone band', origin_words=sc.HERRINGBONE_BASIS)
    if c['status'] == 'COMPUTED' and hb.get('status') == NOT_COMPARED:
        c.update(limit_words=c['limit_words'].replace('against ', 'beside ', 1),
                 reason=_strip((hb.get('sentence') or '').partition('; ')[2]))
    elif c['status'] == 'COMPUTED':
        stops = _made_to_stop(search_pass, 'herringbone_band')
        c.update({} if stops else {'tier': 'marks'},
                 reason='the tool applies it only to aluminium-magnesium alloys with 2 % Mg '
                        'or more; '
                        + ('you let it stop a pass' if stops else
                           'the recipe marks it, it does not stop a pass'))
    cells.append(c)
    wk = (entry or {}).get('weakest') or {}
    if wk.get('class_id'):
        wrow = _row(entry, wk['class_id']) or {}
        mf = wk.get('margin_fraction')
        cells.append(_cell(sid('weakest'), value={'class_id': wk['class_id'],
                                                   'margin_fraction': mf},
                           value_words=(f'{wrow.get("plain_name") or wk["class_id"].replace("_", " ")}'
                                        + _weakest_words(mf)),
                           source={'class_id': f'{_p_pass(label)}.weakest.class_id',
                                   'margin_fraction': f'{_p_pass(label)}.weakest.margin_fraction'},
                           reason=_strip(wk.get('sentence') or '')))
    else:
        cells.append(_cell(sid('weakest'), status='NOT_COMPUTED',
                           reason=_strip(wk.get('sentence') or 'no margin was formed')))
    for c in cells:
        c['sentence'] = sentence(c)
    return cells


def _weakest_words(mf):
    """The closest margin of a pass in words: a share of the limit only where it is at most
    100 % of the limit (SPEC24 A6 (b)); past the limit, that it is outside."""
    if mf is None:
        return ''
    if mf < 0:
        return ', outside the limit'
    if mf <= 1:
        return f', room {_q(mf, "fraction")} of the limit'
    return ''


def _headroom(sp):
    rb_ = sp.get('reduction_binds') or {}
    hr = rb_.get('headroom') if isinstance(rb_, dict) else None
    if not isinstance(hr, (int, float)):
        return {}
    return {'limit': hr, 'limit_kind': 'maximum', 'limit_origin': rb_.get('origin'),
            'margin': hr - sp['reduction'],
            'limit_words': 'the largest reduction from this entry gauge within the limits '
                           f'that stop a pass is {_q(hr, "fraction")}'}


def _coil_limit_words(row):
    """The limit of a row of the thermal check, published or entered (SPEC29 A14)."""
    hi, origin = exit_temperature.row_limit(row)
    name = ('the exit temperature limit you entered' if origin == exit_temperature.ENTERED else
            'the published coil limit' if hi == exit_temperature.LAST_PUBLISHED_C else
            'the published exit temperature limit')
    return _limit_words(name, hi + 273.15, 'K', origin)


def _temperature_cell(result, entry, label):
    rows = (result.get('thermal_check') or {}).get('strip_exit_temperatures') or []
    t, s = _sel(rows, label=label)
    if t is None or t.get('value') is None:
        return _cell('run.strip_exit_temperature', status='NOT_COMPUTED',
                     reason='the thermal check has no strip exit temperature for this pass')
    v = t['value'] + 273.15
    hi, origin = exit_temperature.row_limit(t)
    kw = {}
    if hi is not None:
        kw = {'limit': hi + 273.15, 'limit_kind': 'maximum', 'limit_origin': origin,
              'margin': hi - t['value'], 'limit_words': _coil_limit_words(t)}
        if _row(entry, 'softening_in_coil') is None:
            kw['reason'] = ('the set-up table has no coil-temperature row for this product; the '
                            'engine compares the strip exit temperature with the '
                            + ('limit you entered' if origin == exit_temperature.ENTERED else
                               'published limit'))
    else:
        kw['limit_words'] = 'no published coil limit for this product'
    return _cell('run.strip_exit_temperature', value=v,
                 source=f'thermal_check.strip_exit_temperatures{s}.value',
                 source_offset=273.15, **kw)


def _level_of(name):
    for lv in ('pointwise', 'kernel'):
        if lv in (name or ''):
            return lv
    return name


def _bending_row_cell(entry, label):
    row = _row(entry, 'bending_range')
    if row is None:
        return _cell('run.bending_hot', status='NOT_COMPUTED',
                     reason='the set-up table has no bending row for this pass')
    path = _p_row(label, 'bending_range')
    lim = row.get('limit') if row.get('status') != 'LIMIT_NOT_ENTERED' else None
    origin = row.get('limit_origin') if lim is not None else None
    kw = {'limit': lim, 'limit_kind': row.get('limit_kind') if lim is not None else None,
          'limit_origin': origin, 'margin': row.get('margin') if lim is not None else None,
          'check_status': row.get('status'),
          'limit_words': _limit_words('the entered bending range', lim, 'N per chock', origin,
                                      key='mill_limits.bending_force_range_n_per_chock')}
    est = row.get('estimates') or []
    if est:
        by = {}
        for e in est:
            if e.get('value') is None:
                continue
            _, s = _sel(est, name=e['name'])
            by[_level_of(e['name'])] = {'value': e['value'],
                                        'source': f'{path}.estimates{s}.value',
                                        'margin': e.get('margin')}
        if by:
            return _cell('run.bending_hot', by_level=by, **kw)
    if row.get('value') is None:
        return _cell('run.bending_hot', status='NOT_COMPUTED', check_status=row.get('status'),
                     reason=_strip(row.get('sentence_short') or 'no value in the set-up table'))
    return _cell('run.bending_hot', value=row['value'], source=f'{path}.value', **kw)


# ============================================================================== state cells
class _Pass:
    """What the cells of one along-coil pass read: the blocks and their paths."""

    def __init__(self, result, label, ent, entry, run_cells, case, p, rc, warm):
        self.result, self.label, self.ent, self.entry = result, label, ent, entry
        self.case, self.p, self.rc, self.warm = case, p, rc, warm
        self.run_cells = run_cells
        base = f'setup_check.along_coil.passes{_key(label)}'
        self.path = {k: f'{base}.{k}' for k in ('timeline', 'speed_states', 'reels', 'crown',
                                                 'tail')}
        self.tl = ent.get('timeline') or {}
        self.ss = ent.get('speed_states') or {}
        self.rl = ent.get('reels') or {}
        self.cr = ent.get('crown') or {}
        self.tail = ent.get('tail') or {}
        tl_gate = gate_of(self.tl, 'the coil timeline', ('COMPUTED', 'RUN_SPEED_NOT_REACHED'))
        self.gates = {'timeline': tl_gate,
                      'speed_states': tl_gate or gate_of(self.ss, 'the speed states'),
                      'reels': tl_gate or gate_of(self.rl, 'the reel budget'),
                      'crown': tl_gate or gate_of(self.cr, 'the roll crown along the coil'),
                      'tail': tl_gate or gate_of(self.tail, 'the tail estimate')}
        self.end_words = (self.ss.get('end_words') or self.tail.get('end_words')
                          or self.cr.get('end_words') or {})
        lim = (case or {}).get('mill_limits') or {}
        self.fmax = (_row(entry, 'mill_force') or {}).get('limit') \
            if (_row(entry, 'mill_force') or {}).get('status') != 'LIMIT_NOT_ENTERED' else None
        if self.fmax is None:
            self.fmax = lim.get('max_separating_force_n')

    def phase(self, name):
        ph, s = _sel(self.tl.get('phases') or [], phase=name)
        return ph, None if s is None else f'{self.path["timeline"]}.phases{s}'


def _speed_state(ctx, e, u):
    st = ((ctx.ss.get('states') or {}).get(e)) or []
    s, sel = _sel(st, exit_speed_m_s=u)
    return s, None if sel is None else f'{ctx.path["speed_states"]}.states.{e}{sel}'


def _ends_at(ctx, u, read):
    """Per friction end of the speed states at speed ``u``: ``read(state, path)`` gives the
    end's entry, or a refused end with its reason."""
    out = {}
    for e in ctx.ss.get('ends') or []:
        s, path = _speed_state(ctx, e, u)
        if s is None:
            continue
        out[e] = read(s, path) if s.get('status') == 'COMPUTED' else _refused(s)
    return out


def _force_limit(ctx, by_end, name):
    if ctx.fmax is None:
        return {'limit_words': _limit_words(name, None, 'N', None,
                                            key='mill_limits.max_separating_force_n')}
    for x in by_end.values():
        if x['status'] == 'COMPUTED' and isinstance(x.get('value'), (int, float)):
            x['margin'] = ctx.fmax - x['value']
    return {'limit': ctx.fmax, 'limit_kind': 'maximum', 'limit_origin': 'entered',
            'margin': _margin_min(by_end),
            'limit_words': _limit_words(name, ctx.fmax, 'N', 'entered')}


def _held_gauge_reason(ctx):
    return cs_words(ctx)[0]


def cs_words(ctx):
    """The two readings of the speed states, kept apart (``coil_states.HELD_GAUGE_WORDS``,
    ``HELD_SCREW_WORDS`` as the block states them)."""
    from . import coil_states as cs
    return (ctx.ss.get('held_gauge_words') or cs.HELD_GAUGE_WORDS,
            ctx.ss.get('held_screw_words') or cs.HELD_SCREW_WORDS['position'])


def _screw_cell(ctx, spec_id, u):
    if ctx.gates['speed_states']:
        return _gated(spec_id, ctx.gates['speed_states'])

    def read(s, path):
        sm = s['held_gauge']['screw_move_m']
        if isinstance(sm, dict):
            return {'status': 'COMPUTED', 'by_response': {
                k: {'value': v, 'source': f'{path}.held_gauge.screw_move_m.{k}'}
                for k, v in sm.items() if v is not None}}
        return {'status': 'COMPUTED', 'value': sm, 'source': f'{path}.held_gauge.screw_move_m'}
    by = _ends_at(ctx, u, read)
    c = _by_end_cell(spec_id, by, reading=cs_words(ctx)[0],
                     source=f'{ctx.path["speed_states"]}.states.<end>'
                            f'[exit_speed_m_s {u}].held_gauge.screw_move_m',
                     limit_words='no screw stroke limit is an input, so no margin')
    c['spread'] = _resp_spread(by, 'gap_open')
    return c


def _resp_spread(by_end, resp):
    flat = {e: ({'status': x['status'], 'value': ((x.get('by_response') or {}).get(resp) or {})
                 .get('value')} if x['status'] == 'COMPUTED' else x) for e, x in by_end.items()}
    sp = _spread(flat)
    sp['of'] = KEY_WORDS.get(resp, resp)
    return sp


def _force_cell(ctx, spec_id, u, name='the mill\'s maximum roll force'):
    if ctx.gates['speed_states']:
        return _gated(spec_id, ctx.gates['speed_states'])

    def read(s, path):
        return {'status': 'COMPUTED', 'value': s['held_gauge']['force_n'],
                'source': f'{path}.held_gauge.force_n'}
    by = _ends_at(ctx, u, read)
    return _by_end_cell(spec_id, by, reading=cs_words(ctx)[0],
                        source=f'{ctx.path["speed_states"]}.states.<end>[exit_speed_m_s {u}]'
                               '.held_gauge.force_n', **_force_limit(ctx, by, name))


def _held_screw_read(s, path):
    """The exit gauge change of a computed state per gauge response; with no response giving
    one, the end has no value and says why (each response's own reason)."""
    hs = s.get('held_screw') or {}
    by = {k: {'value': x['change_fraction'], 'source': f'{path}.held_screw.{k}.change_fraction'}
          for k, x in hs.items() if isinstance(x, dict) and x.get('change_fraction') is not None}
    if by:
        return {'status': 'COMPUTED', 'by_response': by}
    why = '; '.join(f'{KEY_WORDS.get(k, k.replace("_", " "))}: '
                    f'{_lower(_strip(x.get("reason") or "no gauge found"))}'
                    for k, x in hs.items() if isinstance(x, dict))
    return {'status': 'REFUSED', 'reason': why or 'no gauge response is formed at this state'}


def _gauge_change_cell(ctx, spec_id, u):
    if ctx.gates['speed_states']:
        return _gated(spec_id, ctx.gates['speed_states'])

    by = _ends_at(ctx, u, _held_screw_read)
    c = _by_end_cell(spec_id, by, reading=cs_words(ctx)[1],
                     source=f'{ctx.path["speed_states"]}.states.<end>[exit_speed_m_s {u}]'
                            '.held_screw.<response>.change_fraction')
    c['spread'] = _resp_spread(by, 'gap_open')
    return c


def _coil_limit_row(ctx):
    rows = (ctx.result.get('thermal_check') or {}).get('strip_exit_temperatures') or []
    return _sel(rows, label=ctx.label)[0]


def _temperature_state_cell(ctx, spec_id, u):
    if ctx.gates['speed_states']:
        return _gated(spec_id, ctx.gates['speed_states'])

    needs = []

    def read(s, path):
        # the heating of a computed state has its own status: without the oil inputs, or with
        # the heating refused, the state has a force and no temperature
        if s.get('heat_status') != 'COMPUTED' or s.get('strip_exit_temperature_k') is None:
            why = _strip(s.get('heat_reason') or 'the heating of the roll gap is not computed')
            if why == OIL_INPUTS_NEEDED:
                needs.append(why)
                return {'status': 'REFUSED', 'reason': why}
            return {'status': 'REFUSED', 'reason': 'the heating of the roll gap is refused '
                                                   'here: ' + _lower(why)}
        return {'status': 'COMPUTED', 'value': s['strip_exit_temperature_k'],
                'source': f'{path}.strip_exit_temperature_k'}
    by = _ends_at(ctx, u, read)
    if needs and by and all(x['status'] == 'REFUSED' for x in by.values()):
        # the oil inputs are what stops every end that has a state: an input to enter
        others = {e: x for e, x in by.items() if x['reason'] != OIL_INPUTS_NEEDED}
        return _cell(spec_id, status='NEEDS_INPUT', by_end=by, spread=_spread(by),
                     reason=OIL_INPUTS_NEEDED[len('needs '):] + (
                         '; ' + _by_end_words(others, 'K', ctx.end_words) if others else ''),
                     source=f'{ctx.path["speed_states"]}.states.<end>'
                            f'[exit_speed_m_s {u}].heat_reason')
    row = _coil_limit_row(ctx)
    hi, origin = exit_temperature.row_limit(row)
    lim = None if hi is None else hi + 273.15
    kw = {'limit_words': 'no published coil limit for this product'}
    if lim is not None:
        for x in by.values():
            if x['status'] == 'COMPUTED' and isinstance(x.get('value'), (int, float)):
                x['margin'] = lim - x['value']
        kw = {'limit': lim, 'limit_kind': 'maximum', 'limit_origin': origin,
              'margin': _margin_min(by), 'limit_words': _coil_limit_words(row)}
    return _by_end_cell(spec_id, by, source=f'{ctx.path["speed_states"]}.states.<end>'
                                             f'[exit_speed_m_s {u}].strip_exit_temperature_k',
                        **kw)


def _main_drive_cell(ctx, spec_id, u):
    if ctx.gates['reels']:
        return _gated(spec_id, ctx.gates['reels'])
    md = ctx.rl.get('main_drive') or {}
    by = {}
    limit = None
    for e, pts in (md.get('ends') or {}).items():
        pt, s = _sel(pts, exit_speed_m_s=u)
        if pt is None:
            continue
        path = f'{ctx.path["reels"]}.main_drive.ends.{e}{s}'
        if pt.get('state_status') != 'COMPUTED':
            st, _ = _speed_state(ctx, e, u)
            by[e] = _refused(st or {})
            continue
        chk = next((c for c in pt.get('checks') or [] if c.get('check') ==
                    'main_drive_power_curve'), {})
        by[e] = {'status': 'COMPUTED', 'value': pt['motor_power_w'],
                 'source': f'{path}.motor_power_w', 'margin': chk.get('margin')}
        if chk.get('limit') is not None:
            limit = chk['limit']
    kw = ({'limit': limit, 'limit_kind': 'maximum', 'limit_origin': 'entered',
           'margin': _margin_min(by),
           'limit_words': _limit_words('the main-drive power curve', limit, 'W', 'entered')}
          if limit is not None else
          {'limit_words': _limit_words('main-drive power curve', None, 'W', None,
                                       key='mill_limits.main_drive_power_curve')})
    return _by_end_cell(spec_id, by, source=f'{ctx.path["reels"]}.main_drive.ends.<end>'
                                             f'[exit_speed_m_s {u}].motor_power_w', **kw)


# ---- crown
def crown_for(ctx, start):
    """(crown block, its path, how it was formed) for a roll start ('cold' or 'steady'): the
    along-coil block's when it ran that start, the second run of ``recipe.roll_starts`` 'both'
    otherwise; (None, None, reason) when neither."""
    entered = ctx.cr.get('roll_start') or ((ctx.case or {}).get('setup_check') or {}).get(
        'along_coil', {}).get('roll_start')
    if entered == start:
        return ctx.cr, ctx.path['crown'], 'TODAY'
    if ctx.warm is not None and ctx.warm.get('roll_start') == start:
        return ctx.warm, f'setup_check.recipe.states{_key(ctx.label)}.second_roll_start', 'NEW'
    return None, None, None


def _crown_row(cr, path, end, level, phase, point):
    rows = ((((cr.get('by_end') or {}).get(end) or {}).get('levels') or {}).get(level) or {})\
        .get('rows') or []
    r, s = _sel(rows, phase=phase, point=point)
    return r, None if s is None else (f'{path}.by_end.{end}.levels.{level}.rows{s}')


def _bending_cell(ctx, spec_id, phase, point, start=None, gate_words=None):
    """Bending for a flat strip at a crown row, per friction end and level of the roll model
    (each row's own margin to the entered range)."""
    if ctx.gates['crown']:
        return _gated(spec_id, ctx.gates['crown'])
    start = start or (ctx.cr.get('roll_start') or 'cold')
    cr, path, how = crown_for(ctx, start)
    if cr is None:
        return _cell(spec_id, status='NEEDS_INPUT', reason=gate_words or (
            'a second roll start (setup_check.recipe.roll_starts "both"): the crown part runs '
            'one roll start per run'))
    if cr.get('status') != 'COMPUTED':
        return _gated(spec_id, gate_of(cr, 'the roll crown of the second roll start'))
    by = {}
    for e in cr.get('ends') or []:
        be = (cr.get('by_end') or {}).get(e) or {}
        if be.get('status') != 'COMPUTED':
            by[e] = {'status': 'REFUSED', 'reason': _strip(be.get('reason') or
                                                           'not formed at this end')}
            continue
        lv = {}
        for level in cr.get('levels') or []:
            r, rp = _crown_row(cr, path, e, level, phase, point)
            if r is None or r.get('bending_for_flat_n_per_chock') is None:
                continue
            lv[level] = {'value': r['bending_for_flat_n_per_chock'],
                         'source': f'{rp}.bending_for_flat_n_per_chock',
                         'margin': r.get('margin_to_range_n_per_chock')}
        by[e] = ({'status': 'COMPUTED', 'by_level': lv} if lv else
                 {'status': 'REFUSED', 'reason': 'no crown row at this point'})
    rng = cr.get('range_n_per_chock')
    origin = 'entered' if rng is not None and cr.get('range_source') == 'mill_limits' else (
        'published' if rng is not None else None)
    ms = [x['margin'] for b in by.values() if b['status'] == 'COMPUTED'
          for x in b['by_level'].values() if isinstance(x.get('margin'), (int, float))]
    flat = {e: ({'status': 'COMPUTED', 'value': (b['by_level'].get('pointwise') or {})
                 .get('value')} if b['status'] == 'COMPUTED' else b) for e, b in by.items()}
    c = _by_end_cell(spec_id, by, roll_start=start,
                     source=f'{path}.by_end.<end>.levels.<level>.rows[{phase}, {point}]',
                     limit=rng, limit_kind='window' if rng else None, limit_origin=origin,
                     margin=min(ms) if ms else None,
                     limit_words=_limit_words('the entered bending range', rng, 'N per chock',
                                              origin, key='mill_limits.'
                                              'bending_force_range_n_per_chock'))
    sp = _spread(flat)
    sp['of'] = KEY_WORDS['pointwise']
    c['spread'] = sp
    if how == 'NEW':
        c['source_words'] = 'the crown part run a second time with this roll start'
    return c


def _crown_value_cell(ctx, spec_id, phase, point, field, level_dep=False):
    if ctx.gates['crown']:
        return _gated(spec_id, ctx.gates['crown'])
    cr, path = ctx.cr, ctx.path['crown']
    by = {}
    for e in cr.get('ends') or []:
        be = (cr.get('by_end') or {}).get(e) or {}
        if be.get('status') != 'COMPUTED':
            by[e] = {'status': 'REFUSED', 'reason': _strip(be.get('reason') or
                                                           'not formed at this end')}
            continue
        if level_dep:
            lv = {}
            for level in cr.get('levels') or []:
                r, rp = _crown_row(cr, path, e, level, phase, point)
                if r is not None and r.get(field) is not None:
                    lv[level] = {'value': r[field], 'source': f'{rp}.{field}'}
            by[e] = {'status': 'COMPUTED', 'by_level': lv} if lv else \
                {'status': 'REFUSED', 'reason': 'no crown row at this point'}
        else:
            r, rp = _crown_row(cr, path, e, (cr.get('levels') or ['pointwise'])[0], phase,
                               point)
            by[e] = ({'status': 'COMPUTED', 'value': r[field], 'source': f'{rp}.{field}'}
                     if r is not None else {'status': 'REFUSED',
                                            'reason': 'no crown row at this point'})
    return _by_end_cell(spec_id, by, roll_start=cr.get('roll_start'),
                        source=f'{path}.by_end.<end>.levels.<level>.rows[{phase}, {point}]'
                               f'.{field}')


def bending_move_to_hot(rows):
    """``bending_move_to_hot`` (NEW, one helper, L8): the bending for a flat strip at the end
    of the run minus at the end of speeding up, from one level's crown rows; None where either
    row is missing. The same row twice gives 0 (identity)."""
    a = next((r for r in rows if r['phase'] == 'ramp_up' and r['point'] == 'end'), None)
    b = next((r for r in rows if r['phase'] == 'steady' and r['point'] == 'end'), None)
    if a is None or b is None or a.get('bending_for_flat_n_per_chock') is None \
            or b.get('bending_for_flat_n_per_chock') is None:
        return None
    return bending_difference(a, b)


def bending_difference(row_from, row_to):
    return row_to['bending_for_flat_n_per_chock'] - row_from['bending_for_flat_n_per_chock']


def time_to_share_of_bending(rows, share=FRACTION_90):
    """``time_to_90_percent_bending`` (NEW): the stack times between which the bending, from
    its value at the end of speeding up, first reaches ``share`` of its move to the end of the
    run: (t_before, t_at_or_after) in seconds from the start of the coil, never interpolated
    (L18; the crown records the stack at each eighth of its range). None when the move is zero
    or a row is missing."""
    a = next((r for r in rows if r['phase'] == 'ramp_up' and r['point'] == 'end'), None)
    b = next((r for r in rows if r['phase'] == 'steady' and r['point'] == 'end'), None)
    if a is None or b is None:
        return None
    total = bending_difference(a, b)
    if total == 0:
        return None
    path = sorted((r for r in rows if a['time_s'] <= r['time_s'] <= b['time_s']
                   and r.get('bending_for_flat_n_per_chock') is not None),
                  key=lambda r: r['time_s'])
    prev = None
    for r in path:
        moved = (r['bending_for_flat_n_per_chock'] - a['bending_for_flat_n_per_chock']) / total
        if moved >= share and prev is not None:
            return prev['time_s'], r['time_s']
        prev = r
    return None


def _move_cells(ctx):
    out = []
    for spec_id in ('reach_run.bending_move_to_hot', 'reach_run.time_to_90_percent_bending'):
        if ctx.gates['crown']:
            out.append(_gated(spec_id, ctx.gates['crown']))
            continue
        cr = ctx.cr
        by = {}
        for e in cr.get('ends') or []:
            be = (cr.get('by_end') or {}).get(e) or {}
            if be.get('status') != 'COMPUTED':
                by[e] = {'status': 'REFUSED', 'reason': _strip(be.get('reason') or
                                                               'not formed at this end')}
                continue
            lv = {}
            for level in cr.get('levels') or []:
                rows = ((be.get('levels') or {}).get(level) or {}).get('rows') or []
                if spec_id.endswith('bending_move_to_hot'):
                    v = bending_move_to_hot(rows)
                    if v is not None:
                        lv[level] = {'value': v}
                else:
                    iv = time_to_share_of_bending(rows)
                    t_run = next((r['time_s'] for r in rows if r['phase'] == 'ramp_up'
                                  and r['point'] == 'end'), None)
                    if iv is not None:
                        lv[level] = {'value': {'between_s': list(iv),
                                               'after_reaching_run_s': [iv[0] - t_run,
                                                                        iv[1] - t_run]},
                                     'words': f'between {_q(iv[0] - t_run, "s")} and '
                                              f'{_q(iv[1] - t_run, "s")} after reaching the '
                                              f'run speed ({_q(iv[0], "s")} to '
                                              f'{_q(iv[1], "s")} from the start of the coil)'}
            by[e] = ({'status': 'COMPUTED', 'by_level': lv} if lv else
                     {'status': 'REFUSED', 'reason': 'the bending does not move at this end'})
        if spec_id.endswith('bending_move_to_hot'):
            flat = {e: ({'status': 'COMPUTED', 'value': (b['by_level'].get('pointwise') or {})
                         .get('value')} if b['status'] == 'COMPUTED' else b)
                    for e, b in by.items()}
            c = _by_end_cell(spec_id, by, source='recipe_record.bending_move_to_hot',
                             roll_start=cr.get('roll_start'),
                             reason='the end of the run minus the end of speeding up, from the '
                                    'crown rows of one level')
            sp = _spread(flat)
            sp['of'] = KEY_WORDS['pointwise']
            c['spread'] = sp
        else:
            c = _by_end_cell(spec_id, by, source='recipe_record.time_to_share_of_bending',
                             roll_start=cr.get('roll_start'),
                             reason='an interval between two stack times of the crown, never '
                                    'interpolated')
        out.append(c)
    return out


def _warm_cell(ctx, spec_id, phase, point):
    """The warm roll (``roll_start`` 'steady') beside the cold (O10)."""
    return _bending_cell(ctx, spec_id, phase, point, start='steady')


# ---- reels
def _reel_cell(ctx, spec_id):
    state, qid, side, point, _, _, _, phase = _SPEC[spec_id]
    if ctx.gates['reels']:
        return _gated(spec_id, ctx.gates['reels'])
    reel = (ctx.rl.get('reels') or {}).get(side) or {}
    g = gate_of(reel, f'the {side} reel')
    if g:
        return _gated(spec_id, g)
    pt, s = _sel(reel.get('points') or [], phase=phase, point=point)
    if pt is None:
        return _cell(spec_id, status='NOT_COMPUTED', reason=f'the {side} reel has no point here')
    path = f'{ctx.path["reels"]}.reels.{side}.points{s}'
    if qid == 'reel_torque':
        chk = next((c for c in pt.get('checks') or [] if c.get('check') ==
                    'max_motor_torque_n_m'), {})
        lim = chk.get('limit')
        kw = ({'limit': lim, 'limit_kind': 'maximum', 'limit_origin': 'entered',
               'margin': chk.get('margin'), 'check_status': chk.get('status'),
               'limit_words': _limit_words(f'the {side} reel motor\'s maximum torque', lim,
                                           'N m', 'entered')}
              if lim is not None else
              {'check_status': chk.get('status'),
               'limit_words': _lower(_strip(chk.get('sentence') or
                                            'no torque limit entered'))})
        return _cell(spec_id, value=pt['torque_motor_shaft_n_m'],
                     source=f'{path}.torque_motor_shaft_n_m', **kw)
    err = pt.get('tension_error_without_compensation_n')
    f = reel.get('set_tension_n')
    kw = {}
    if f is not None and err is not None:
        kw = {'limit': f, 'limit_kind': 'maximum', 'limit_origin': 'computed',
              'margin': f - abs(err),
              'limit_words': f'against the set tension of {_q(f, "N")} (computed by the tool: '
                             'an error larger than the set tension would let the strip go '
                             'slack)'}
    return _cell(spec_id, value=err, source=f'{path}.tension_error_without_compensation_n',
                 **kw)


def quick_stop_point(side, set_tension_n, coil_radius_m, strip_speed_m_s, rate_m_s2,
                     inertia_reel_shaft_kg_m2, gear_ratio, loss=None):
    """One reel at a stop rate: ``reel_budget.reel_point`` with the strip deceleration
    ``-rate`` (the ramp-down arithmetic at another rate; no new physics)."""
    from . import reel_budget as rb
    return rb.reel_point(side, set_tension_n, coil_radius_m, strip_speed_m_s, -rate_m_s2,
                         inertia_reel_shaft_kg_m2, gear_ratio, loss)


def quick_stop(case, tl, rl, stop_time_s):
    """``quick_stop`` (NEW): per reel, at the radii of the slow-down (its start: the trigger,
    at the run speed; its end, stopped), the motor torque and the tension error without
    compensation at the rate ``run speed / stop_time_s`` (``reel_budget.reel_point``), with the
    entered torque limit. The radii of the normal slow-down are taken (a stop from the trigger);
    the change of radius over the stop's own length is not."""
    from . import reel_budget as rb
    u_run = tl['run_speed_m_s']
    rate = u_run / stop_time_s
    H, h = tl['entry_thickness_m'], tl['exit_thickness_m']
    out = {}
    for name, side in _REEL_SIDES:
        reel = (rl.get('reels') or {}).get(name) or {}
        res = rb.resolve(case, side)
        k = h / H if side == 'entry' else 1.0
        drive = res['drive'] or {}
        pts = {}
        for at in ('start', 'end'):
            src, _ = _sel(reel.get('points') or [], phase='deceleration', point=at)
            if src is None:
                continue
            v = u_run * k if at == 'start' else 0.0
            pt = quick_stop_point(side, reel['set_tension_n'], src['coil_radius_m'], v, rate * k,
                                  src['inertia_reel_shaft_kg_m2'], reel['gear_ratio'],
                                  res['loss'])
            lim = drive.get('max_motor_torque_n_m')
            m = regen = None
            if lim is not None and pt['torque_motor_shaft_n_m'] < 0:
                # the reel brakes: the entered maximum is a driving limit, the limit the other
                # way is not an input (the reel budget's rule, reel_budget._checks)
                regen = rb._regen_words(side, pt['torque_motor_shaft_n_m'])
            elif lim is not None:
                m, _, _, _ = sc.margin_of(pt['torque_motor_shaft_n_m'], lim, 'maximum')
            pts[at] = {'torque_motor_shaft_n_m': pt['torque_motor_shaft_n_m'],
                       'tension_error_without_compensation_n':
                           pt['tension_error_without_compensation_n'],
                       'coil_radius_m': src['coil_radius_m'], 'strip_speed_m_s': v,
                       'strip_deceleration_m_s2': rate * k,
                       'torque_limit_n_m': lim, 'torque_margin_n_m': m,
                       'torque_not_checked': regen,
                       'tension_margin_n': reel['set_tension_n']
                       - abs(pt['tension_error_without_compensation_n'])}
            idle = rb._idle(case)
            if rb._side_has(idle, side):           # SPEC30 package 4 (added key)
                pts[at]['idle_rolls'] = rb.idle_at_gap(side, reel['set_tension_n'],
                                                       rb.idle_roll_terms(idle['rolls'], side,
                                                                          -rate * k))
        out[name] = pts
    return {'rate_m_s2': rate, 'stop_time_s': stop_time_s, 'reels': out}


def _quick_stop_cell(ctx):
    spec_id = 'quick_stop.quick_stop'
    t = (ctx.rc or {}).get('stop_time_s')
    if t is None:
        return _cell(spec_id, status='NEEDS_INPUT',
                     reason='the stop time (setup_check.recipe.stop_time_s, more than 0 and up '
                            'to 120 s; one foil-mill listing gives 25, 28 and 75 s for its '
                            'emergency, quick and normal stops)')
    g = ctx.gates['reels']
    if g:
        return _gated(spec_id, g)
    for name, _ in _REEL_SIDES:
        g = gate_of((ctx.rl.get('reels') or {}).get(name), f'the {name} reel')
        if g:
            return _gated(spec_id, g)
    v = quick_stop(ctx.case, ctx.tl, ctx.rl, t)
    ms = [p['torque_margin_n_m'] for r in v['reels'].values() for p in r.values()
          if p['torque_margin_n_m'] is not None]
    braking = [f'{name} {"at the trigger" if at == "start" else "when stopped"}: '
               f'{_lower(_strip(x["torque_not_checked"]))}'
               for name, pts in v['reels'].items() for at, x in pts.items()
               if x.get('torque_not_checked')]
    tm = [p['tension_margin_n'] for r in v['reels'].values() for p in r.values()]
    parts = []
    for name, pts in v['reels'].items():
        for at, x in pts.items():
            parts.append(f'{name} {"at the trigger" if at == "start" else "when stopped"}: '
                         f'motor torque {_q(x["torque_motor_shaft_n_m"], "N m")}, tension error '
                         f'{_q(x["tension_error_without_compensation_n"], "N")}')
    return _cell(spec_id, value=v, source='recipe_record.quick_stop',
                 value_words='; '.join(parts),
                 margin=min(ms) if ms else None, tension_margin_n=min(tm) if tm else None,
                 limit_words=('against the entered torque limits of the reel motors' if ms
                              else 'the entered torque limit of a reel motor is a driving '
                                   'limit, not checked where that reel brakes' if braking
                              else 'no reel motor torque limit entered, so the torque is not '
                                   'checked'),
                 reason=f'at {_q(v["rate_m_s2"], "m/s²")} (the run speed over the stop time of '
                        f'{_q(t, "s")}), at the radii of the slow-down; the tension error is '
                        'compared with the set tension' + ''.join(f'; {b}' for b in braking))


# ---- the table
def _phase_cell(ctx, spec_id, phase, fields, unit_keys=None):
    if ctx.gates['timeline']:
        return _gated(spec_id, ctx.gates['timeline'])
    ph, path = ctx.phase(phase)
    if ph is None:
        return _cell(spec_id, status='NOT_COMPUTED',
                     reason=f'the coil timeline has no phase of {phase.replace("_", " ")}')
    return _cell(spec_id, value={k: ph[f] for k, f in fields.items()},
                 source={k: f'{path}.{f}' for k, f in fields.items()})


def _tl_value(ctx, spec_id, key_path, origin=None):
    if ctx.gates['timeline']:
        return _gated(spec_id, ctx.gates['timeline'])
    try:
        v = resolve_path(ctx.tl, key_path)
    except (KeyError, IndexError, TypeError):
        return _cell(spec_id, status='NOT_COMPUTED', reason='the coil timeline has no value')
    return _cell(spec_id, value=v, source=f'{ctx.path["timeline"]}.{key_path}',
                 limit_origin=None, source_words=origin or '')


def _ramp_cell(ctx, spec_id, ramp, phase):
    if ctx.gates['timeline']:
        return _gated(spec_id, ctx.gates['timeline'])
    ph, path = ctx.phase(phase)
    r = (ctx.tl.get('ramps') or {}).get(ramp)
    if ph is None or r is None:
        return _cell(spec_id, status='NOT_COMPUTED', reason='the coil timeline has no ramp')
    return _cell(spec_id, value={'rate_m_s2': r['rate_m_s2'], 'duration_s': ph['duration_s'],
                                 'exit_length_m': ph['exit_length_m']},
                 source={'rate_m_s2': f'{ctx.path["timeline"]}.ramps.{ramp}.rate_m_s2',
                         'duration_s': f'{path}.duration_s',
                         'exit_length_m': f'{path}.exit_length_m'},
                 source_words=r.get('from') or '')


def _peak(ctx):
    """The peak exit speed of a coil too short to reach the run speed (the timeline's
    ``RUN_SPEED_NOT_REACHED``); None when the run speed is reached."""
    if ctx.tl.get('status') != 'RUN_SPEED_NOT_REACHED':
        return None
    return ctx.tl.get('peak_exit_speed_m_s')


def _peak_words(ctx, peak):
    return (f'the coil is too short to reach the run speed of '
            f'{_q(ctx.tl.get("run_speed_m_s"), "m/s")} with these ramps: it peaks at '
            f'{_q(peak, "m/s")}')


def _up_to_peak(speeds, peak):
    return [u for u in speeds if u <= peak or math.isclose(u, peak, rel_tol=1e-9,
                                                            abs_tol=1e-12)]


def _peak_note(ctx, peak):
    return (f'{_peak_words(ctx, peak)}, so the states above it are not listed (none is computed '
            'at the peak itself)')


def _schedule_cell(ctx, spec_id, reverse=False):
    if ctx.gates['speed_states']:
        return _gated(spec_id, ctx.gates['speed_states'])
    speeds = list(ctx.ss.get('speeds_m_s') or [])
    reason = ('quasi-static: a state has no memory, so slowing down passes the speed-up states '
              'in reverse order' if reverse else 'quasi-static: as if steady at each speed')
    peak = _peak(ctx)
    if peak is not None and speeds:
        # the speed-up ends and the slow-down starts at the peak, below the run speed
        speeds = _up_to_peak(speeds, peak)
        reason += '; ' + _peak_note(ctx, peak)
    if reverse:
        speeds = speeds[::-1]
        # the slow-down ends at the timeline's tail speed, entered apart from the thread speed
        # the grid starts at: only the states down to it, and where none is computed, said so
        u_t = ctx.tl.get('tail_speed_m_s')
        if speeds and isinstance(u_t, (int, float)) and \
                not math.isclose(u_t, speeds[-1], rel_tol=1e-9, abs_tol=1e-12):
            if u_t > speeds[-1]:
                speeds = [u for u in speeds if u >= u_t or math.isclose(
                    u, u_t, rel_tol=1e-9, abs_tol=1e-12)]
                reason += (f'; the slow-down ends at the tail speed of {_q(u_t, "m/s")}, so the '
                           'states below it are not listed')
            else:
                reason += (f'; the slow-down ends at the tail speed of {_q(u_t, "m/s")}, below '
                           f'the thread speed of {_q(speeds[-1], "m/s")}: no state is computed '
                           'between the two')
    by = {}
    for e in ctx.ss.get('ends') or []:
        pts = []
        for u in speeds:
            s, path = _speed_state(ctx, e, u)
            if s is None:
                continue
            if s.get('status') != 'COMPUTED':
                pts.append(dict(_refused(s), exit_speed_m_s=u))
                continue
            sm = s['held_gauge']['screw_move_m']
            if isinstance(sm, dict):
                pts.append({'exit_speed_m_s': u, 'status': 'COMPUTED',
                            'by_response': {k: {'value': v, 'source':
                                                f'{path}.held_gauge.screw_move_m.{k}'}
                                            for k, v in sm.items() if v is not None}})
            else:
                pts.append({'exit_speed_m_s': u, 'status': 'COMPUTED', 'value': sm,
                            'source': f'{path}.held_gauge.screw_move_m'})
        by[e] = ({'status': 'COMPUTED', 'points': pts}
                 if any(p['status'] == 'COMPUTED' for p in pts)
                 else {'status': 'REFUSED', 'reason': '; '.join(
                     dict.fromkeys(p.get('reason', '') for p in pts)) or 'no state'})
    c = _by_end_cell(spec_id, by, reading=cs_words(ctx)[0],
                     source=f'{ctx.path["speed_states"]}.states.<end>[every speed]'
                            '.held_gauge.screw_move_m',
                     limit_words='no screw stroke limit is an input, so no margin',
                     reason=reason)
    c['spread'] = None
    return c


def _largest_force_cell(ctx):
    spec_id = 'ramp_up.largest_force'
    if ctx.gates['speed_states']:
        return _gated(spec_id, ctx.gates['speed_states'])
    by = {}
    peak = _peak(ctx)
    for e in ctx.ss.get('ends') or []:
        st = (ctx.ss.get('states') or {}).get(e) or []
        if peak is not None:
            st = [s for s in st if _up_to_peak([s['exit_speed_m_s']], peak)]
        ok = [s for s in st if s.get('status') == 'COMPUTED']
        refused = [s['exit_speed_m_s'] for s in st if s.get('status') != 'COMPUTED']
        if not ok:
            by[e] = {'status': 'REFUSED', 'reason': _strip(
                (st[0].get('reason') if st else '') or 'no state') + ' at every speed'}
            continue
        top = max(ok, key=lambda s: s['held_gauge']['force_n'])
        _, path = _speed_state(ctx, e, top['exit_speed_m_s'])
        by[e] = {'status': 'COMPUTED', 'value': top['held_gauge']['force_n'],
                 'source': f'{path}.held_gauge.force_n',
                 'at_speed_m_s': top['exit_speed_m_s'], 'refused_speeds_m_s': refused}
    c = _by_end_cell(spec_id, by, reading=cs_words(ctx)[0],
                     source=f'{ctx.path["speed_states"]}.states.<end>[the largest]'
                            '.held_gauge.force_n',
                     **_force_limit(ctx, by, 'the mill\'s maximum roll force'))
    named = {e: x['refused_speeds_m_s'] for e, x in by.items() if x.get('refused_speeds_m_s')}
    if named:
        c['reason'] = 'refused speeds are not counted, they are named: ' + '; '.join(
            f'{_end_words(ctx.end_words, e)} at {", ".join(_q(u, "m/s") for u in v)}'
            for e, v in named.items())
    if peak is not None and c['status'] in ('COMPUTED', 'NO_VALUE_AT_ANY_END'):
        c['reason'] = '; '.join(x for x in (c['reason'], _peak_note(ctx, peak)) if x)
    return c


def _gauge_error_cell(ctx):
    spec_id = 'ramp_up.gauge_error_tension'
    if ctx.gates['reels']:
        return _gated(spec_id, ctx.gates['reels'])
    ge = ctx.rl.get('gauge_error') or {}
    g = gate_of(ge, 'the gauge error of the reels')
    if g:
        return _gated(spec_id, g)
    ph, s = _sel(ge.get('phases') or [], phase='ramp_up')
    if ph is None:
        return _cell(spec_id, status='NOT_COMPUTED', reason='no gauge error while speeding up')
    path = f'{ctx.path["reels"]}.gauge_error.phases{s}'
    by = {}
    for j in ph.get('judged') or []:
        _, js = _sel(ph['judged'], estimate=j['estimate'])
        by[j['estimate']] = {'value': j['value'],
                                                'source': f'{path}.judged{js}.value',
                                                'within': j.get('within')}
    tol = (ge.get('tolerance') or {}).get('limit_fraction')
    return _cell(spec_id, by_response=by, limit=tol, limit_kind='maximum' if tol else None,
                 limit_origin='published' if tol else None,
                 limit_words=(_limit_words('the product\'s thickness tolerance', tol, 'fraction',
                                           'published') if tol else
                              'no thickness tolerance to compare with'),
                 reason=_strip(ph.get('condition') or ''))


def _tail_state(ctx, e, frac=0.0):
    st = ((ctx.tail.get('states') or {}).get(e)) or []
    s, sel = _sel(st, entry_tension_fraction=frac)
    return s, None if sel is None else f'{ctx.path["tail"]}.states.{e}{sel}'


def _tail_cell(ctx, spec_id, read, **kw):
    if ctx.gates['tail']:
        return _gated(spec_id, ctx.gates['tail'])
    by = {}
    for e in ctx.tail.get('ends') or []:
        s, path = _tail_state(ctx, e)
        if s is None:
            continue
        by[e] = read(s, path) if s.get('status') == 'COMPUTED' else _refused(s)
    return _by_end_cell(spec_id, by, **kw)


def _tail_cells(ctx):
    out = []
    if ctx.gates['timeline']:
        out.append(_gated('tail.tail_speed_length', ctx.gates['timeline']))
    else:
        ph, path = ctx.phase('tailout')
        out.append(_cell('tail.tail_speed_length',
                         value={'speed_m_s': ctx.tl.get('tail_speed_m_s'),
                                'exit_length_m': (ph or {}).get('exit_length_m')},
                         source={'speed_m_s': f'{ctx.path["timeline"]}.tail_speed_m_s',
                                 'exit_length_m': f'{path}.exit_length_m'}))
    held_g, held_s = (ctx.tail.get('held_gauge_words') or cs_words(ctx)[0],
                      ctx.tail.get('held_screw_words') or cs_words(ctx)[1])

    def force(s, path):
        return {'status': 'COMPUTED', 'value': s['held_gauge']['force_n'],
                'source': f'{path}.held_gauge.force_n'}
    c = _tail_cell(ctx, 'tail.tail_force', force, reading=held_g,
                   source=f'{ctx.path["tail"]}.states.<end>[no entry tension]'
                          '.held_gauge.force_n')
    if c['status'] == 'COMPUTED':
        c.update(_force_limit(ctx, c['by_end'], 'the mill\'s maximum roll force'))
    out.append(c)

    def screw(s, path):
        return {'status': 'COMPUTED', 'value': s['held_gauge']['screw_move_m'],
                'source': f'{path}.held_gauge.screw_move_m'}
    out.append(_tail_cell(ctx, 'tail.tail_screw_move', screw, reading=held_g,
                          source=f'{ctx.path["tail"]}.states.<end>[no entry tension]'
                                 '.held_gauge.screw_move_m',
                          limit_words='no screw stroke limit is an input, so no margin'))

    c = _tail_cell(ctx, 'tail.tail_gauge_change', _held_screw_read, reading=held_s,
                   source=f'{ctx.path["tail"]}.states.<end>[no entry tension]'
                          '.held_screw.<response>.change_fraction')
    if c.get('by_end'):
        c['spread'] = _resp_spread(c['by_end'], 'gap_open')
    out.append(c)
    # where the tail leaves the tolerance, per end and response
    if ctx.gates['tail']:
        out.append(_gated('tail.tail_tolerance', ctx.gates['tail']))
    else:
        tol = ctx.tail.get('tolerance') or {}
        by = {}
        for e, d in (tol.get('by_end') or {}).items():
            rs_ = {k: {'value': x['words'], 'source': f'{ctx.path["tail"]}.tolerance.by_end.'
                                                     f'{e}.{k}.words',
                       'interval_fractions': x.get('interval_fractions')}
                   for k, x in d.items() if isinstance(x, dict) and x.get('words')}
            # an estimate without a second response is no state refused (coil_tail's sentence)
            every_refused = all(str(x.get('status')) == 'NOT_FORMED_EVERY_STATE_REFUSED'
                                for x in d.values() if isinstance(x, dict)
                                and x.get('status') != 'NOT_FORMED_NO_SECOND_RESPONSE')
            by[e] = ({'status': 'REFUSED', 'reason': 'every state of the tail is refused at '
                                                     'this end'} if every_refused else
                     {'status': 'COMPUTED', 'by_response': rs_})
        lf = tol.get('limit_fraction')
        out.append(_by_end_cell('tail.tail_tolerance', by, reading=held_s,
                                source=f'{ctx.path["tail"]}.tolerance.by_end.<end>.<response>'
                                       '.words',
                                limit=lf, limit_kind='maximum' if lf else None,
                                limit_origin='published' if lf else None,
                                limit_words=(_limit_words('the product\'s thickness tolerance',
                                                          lf, 'fraction', 'published') if lf
                                             else 'no thickness tolerance to compare with')))
        out[-1]['spread'] = None
    if ctx.gates['tail']:
        out.append(_gated('tail.trough_threshold', ctx.gates['tail']))
    else:
        rows = (ctx.tail.get('trough_threshold') or {}).get('rows') or []
        pts = []
        for r in rows:
            _, s = _sel(rows, entry_tension_fraction=r['entry_tension_fraction'])
            pts.append({'entry_tension_fraction': r['entry_tension_fraction'],
                        'value': r.get('share_of_run_value'),
                        'source': f'{ctx.path["tail"]}.trough_threshold.rows{s}'
                                  '.share_of_run_value'})
        out.append(_cell('tail.trough_threshold', value={
            f'at {_q(p["entry_tension_fraction"], "fraction")} of the entry tension':
                p['value'] for p in pts}, points=pts,
            source=f'{ctx.path["tail"]}.trough_threshold.rows[<each>].share_of_run_value'))
    out += [no_model_cell('tail.tail_pinching'), no_model_cell('tail.press_board')]
    out += [_reel_cell(ctx, cell_id('tail', 'reel_torque', side, 'end'))
            for side, _ in _REEL_SIDES]
    return out


def draw_in_max_draft(friction, roll_radius_m):
    """``draw_in_max_draft`` (NEW): the largest draft a closed gap draws in, mu^2 R [TR 1.1 (a),
    from memory, textbook]."""
    return friction * friction * roll_radius_m


def _draw_in_cell(ctx):
    spec_id = 'threading.draw_in_max_draft'
    if ctx.gates['speed_states']:
        return _gated(spec_id, ctx.gates['speed_states'])
    src = ctx.p['src'] if ctx.p else {}
    radius = src.get('work_roll_radius_m') or ((ctx.case or {}).get('pass') or {}).get(
        'work_roll_radius_m')
    if radius is None:
        return _cell(spec_id, status='NEEDS_INPUT', reason='the work roll radius '
                                                          '(pass.work_roll_radius_m)')
    # the pass's gauges (the timeline's where the set-up table did not finish: the same pass)
    g = src if 'entry_thickness_m' in src else ctx.tl
    draft = g['entry_thickness_m'] - g['exit_thickness_m']
    u = ctx.tl.get('thread_speed_m_s')
    by = {}
    for e in ctx.ss.get('ends') or []:
        s, path = _speed_state(ctx, e, u)
        if s is None or s.get('friction_coefficient') is None:
            continue
        v = draw_in_max_draft(s['friction_coefficient'], radius)
        by[e] = {'status': 'COMPUTED', 'value': v, 'friction': s['friction_coefficient'],
                 'margin': v - draft}
        if s.get('status') != 'COMPUTED':
            # the end's own friction at thread speed; the roll gap there gives no state
            by[e]['roll_gap_status'] = 'REFUSED'
            by[e]['note'] = ('from this end\'s own friction at thread speed; the roll gap itself '
                             'is refused there: ' + _lower(_strip(s.get('reason') or
                                                                 'no state at this speed')))
    return _by_end_cell(spec_id, by, source='recipe_record.draw_in_max_draft', limit=draft,
                        limit_kind='minimum', limit_origin='the pass', margin=_margin_min(by),
                        limit_words=f'against the pass\'s draft of {_q(draft, "m")}',
                        roll_radius_m=radius,
                        reason='at foil drafts the head is laid through an open gap')


# a coil too short to reach the run speed (the timeline's RUN_SPEED_NOT_REACHED): the cells that
# are the state at the run speed are not what this coil does; the set-points of the run and the
# cells of the coil's own course at the peak keep their values with a mark in their words
_AT_RUN_SPEED = ('reach_run.run_reached_time', 'reach_run.screw_move', 'reach_run.roll_force')
_AT_THE_PEAK = ('reach_run.crown_share', 'reach_run.bending_move_to_hot',
                'reach_run.time_to_90_percent_bending', 'run.crown_run_end', 'run.bending_warm')


def _short_coil(ctx, c, peak):
    words = _peak_words(ctx, peak)
    if c['status'] in ('NEEDS_INPUT', 'NO_MODEL'):
        return c
    if c['id'] in _AT_RUN_SPEED:
        if c['status'] != 'COMPUTED':
            return c
        ph, _ = ctx.phase('ramp_up')
        at = f' at {_q(ph["end_time_s"], "s")}, the end of speeding up' if ph else ''
        return _cell(c['id'], status='NOT_COMPUTED', reason=words + at + (
            '' if c['id'] == 'reach_run.run_reached_time' else
            '; the state at the run speed is not what this coil does'))
    if c['id'] in _AT_THE_PEAK:
        note = (words + ', so the run has no length and "reaching the run speed" is the end of '
                'speeding up, at the peak')
    elif c['state'] == 'run':
        note = (f'set for the run speed of {_q(ctx.tl.get("run_speed_m_s"), "m/s")}, which this '
                f'coil does not reach: it peaks at {_q(peak, "m/s")}')
    elif c['id'] == 'quick_stop.quick_stop':
        note = words + '; the stop is taken from the run speed all the same'
    else:
        return c
    return dict(c, reason='; '.join(x for x in (_strip(c.get('reason') or ''), note) if x))


def state_table(ctx):
    """Every cell of section T.2 for one along-coil pass, in the order of ``CELLS``."""
    u_th = ctx.tl.get('thread_speed_m_s')
    u_run = ctx.tl.get('run_speed_m_s')
    nm = no_model_cell
    cells = [
        _tl_value(ctx, 'threading.thread_speed', 'thread_speed_m_s', 'entered'),
        _phase_cell(ctx, 'threading.thread_time_length', 'threading',
                    {'duration_s': 'duration_s', 'exit_length_m': 'exit_length_m'}),
        nm('threading.thread_tensions'), nm('threading.head_gauge'), _draw_in_cell(ctx),
        _screw_cell(ctx, 'threading.screw_move', u_th),
        _force_cell(ctx, 'threading.roll_force', u_th),
        _gauge_change_cell(ctx, 'threading.gauge_change_held_screw', u_th),
        _temperature_state_cell(ctx, 'threading.strip_exit_temperature', u_th),
        _main_drive_cell(ctx, 'threading.main_drive_power', u_th),
        _bending_cell(ctx, 'threading.bending_cold', 'threading', 'start', start='cold'),
        _warm_cell(ctx, 'threading.bending_warm', 'threading', 'start'),
        _crown_value_cell(ctx, 'threading.crown', 'threading', 'end', 'crown_m'),
        _crown_value_cell(ctx, 'threading.roll_contact', 'threading', 'start', 'kiss_force_n',
                          level_dep=True),
        nm('threading.coolant'),
    ]
    to = _phase_cell(ctx, 'tension_on.tension_on_time', 'tension_on',
                     {'duration_s': 'duration_s'})
    if to['status'] == 'COMPUTED':
        to.update(value=to['value']['duration_s'], source=to['source']['duration_s'])
    cells += [to, nm('tension_on.wraps_before_tension'), nm('tension_on.span_build_up')]
    for rid, cid in (('entry_reel_force', 'reel_tension_entry'),
                     ('exit_reel_force', 'reel_tension_exit')):
        run = next((c for c in ctx.run_cells if c['quantity_id'] == rid.split('_')[0]
                    + '_tension'), None)
        c = _row_value_cell(f'tension_on.{rid}', _row(ctx.entry, cid), _p_row(ctx.label, cid),
                            f'{rid.split("_")[0]}_reel_tension_n',
                            f'the entered {"unwind" if rid.startswith("entry") else "rewind"} '
                            'tension range')
        if run is not None and run.get('limit') is not None and c['status'] == 'COMPUTED':
            c.update(limit=run['limit'], limit_kind=run['limit_kind'],
                     limit_origin=run['limit_origin'], margin=run['margin'],
                     limit_words=run['limit_words'])
        cells.append(c)
    cells += [_reel_cell(ctx, cell_id('tension_on', 'reel_torque', side, 'end'))
              for side, _ in _REEL_SIDES]
    cells += [
        _ramp_cell(ctx, 'ramp_up.ramp_rate', 'up', 'ramp_up'),
        _schedule_cell(ctx, 'ramp_up.screw_schedule'),
        _largest_force_cell(ctx),
        _gauge_error_cell(ctx),
        nm('ramp_up.gauge_loop'),
        _bending_cell(ctx, 'ramp_up.bending_cold', 'ramp_up', 'end', start='cold'),
    ]
    cells += [_reel_cell(ctx, i) for i in CELL_IDS
              if i.startswith('ramp_up.reel_torque') or i.startswith('ramp_up.tension_error')]
    # reach run
    rr_ = _phase_cell(ctx, 'reach_run.run_reached_time', 'ramp_up', {'t': 'end_time_s'})
    if rr_['status'] == 'COMPUTED':
        rr_.update(value=rr_['value']['t'], source=rr_['source']['t'])
    cells.append(rr_)
    if ctx.gates['crown']:
        cells.append(_gated('reach_run.crown_share', ctx.gates['crown']))
    else:
        by = {}
        for e in ctx.cr.get('ends') or []:
            be = (ctx.cr.get('by_end') or {}).get(e) or {}
            if be.get('status') != 'COMPUTED':
                by[e] = {'status': 'REFUSED', 'reason': _strip(be.get('reason') or '')}
                continue
            x, s = _sel((be.get('crown') or {}).get('ramps') or [], phase='ramp_up')
            if x is not None:
                by[e] = {'status': 'COMPUTED', 'value': x.get('share_of_steady_crown'),
                         'source': f'{ctx.path["crown"]}.by_end.{e}.crown.ramps{s}'
                                   '.share_of_steady_crown'}
        cells.append(_by_end_cell('reach_run.crown_share', by, roll_start=ctx.cr.get(
            'roll_start'), source=f'{ctx.path["crown"]}.by_end.<end>.crown.ramps[ramp_up]'
                                  '.share_of_steady_crown'))
    cells += _move_cells(ctx)
    cells += [_screw_cell(ctx, 'reach_run.screw_move', u_run),
              _force_cell(ctx, 'reach_run.roll_force', u_run)]
    # run: the run row of the pass (T.1), then the crown at the end of the run and the warm roll
    for c in ctx.run_cells:
        cells.append(dict(copy.deepcopy(c), id=f'run.{c["quantity_id"]}', state='run'))
    cells += [_crown_value_cell(ctx, 'run.crown_run_end', 'steady', 'end', 'crown_m'),
              _warm_cell(ctx, 'run.bending_warm', 'steady', 'end')]
    # slow-down trigger
    tr = ctx.tl.get('slow_down_trigger') or {}
    c = _tl_value(ctx, 'slow_down.trigger_radius', 'slow_down_trigger.entry_coil_radius_m')
    if c['status'] == 'COMPUTED' and tr:
        c.update(height_above_core_m=tr.get('height_above_core_m'),
                 wraps_of_entry_strip=tr.get('wraps_of_entry_strip'),
                 reason=f'{_q(tr.get("height_above_core_m"), "m")} above the core, '
                        f'{sc._g(tr.get("wraps_of_entry_strip"))} laps of entry strip')
    cells += [c, _tl_value(ctx, 'slow_down.trigger_time', 'slow_down_trigger.time_s'),
              _bending_cell(ctx, 'slow_down.bending_hot', 'steady', 'end')]
    # ramp down
    cells += [_ramp_cell(ctx, 'ramp_down.ramp_rate', 'down', 'deceleration'),
              _schedule_cell(ctx, 'ramp_down.screw_schedule', reverse=True),
              _bending_cell(ctx, 'ramp_down.bending_hot', 'deceleration', 'end')]
    cells += [_reel_cell(ctx, i) for i in CELL_IDS
              if i.startswith('ramp_down.reel_torque') or i.startswith('ramp_down.tension_error')]
    cells.append(_quick_stop_cell(ctx))
    cells += _tail_cells(ctx)
    c = _tl_value(ctx, 'heel.heel_wraps', 'coil.heel_wraps', 'entered')
    cells.append(c)
    if ctx.gates['timeline']:
        cells.append(_gated('heel.heel_length', ctx.gates['timeline']))
    else:
        coil = ctx.tl.get('coil') or {}
        cells.append(_cell('heel.heel_length', value={
            'entry_length_m': coil.get('heel_entry_length_m'),
            'exit_length_m': coil.get('heel_exit_length_m')},
            source={'entry_length_m': f'{ctx.path["timeline"]}.coil.heel_entry_length_m',
                    'exit_length_m': f'{ctx.path["timeline"]}.coil.heel_exit_length_m'}))
    peak = _peak(ctx)
    if peak is not None:
        cells = [_short_coil(ctx, c, peak) for c in cells]
    for c in cells:
        if c['id'] in NO_MODEL_CELLS:
            c.update(no_model_cell(c['id']))      # L30: whatever else is entered
        c['sentence'] = sentence(c, ctx.end_words)
    order = {i: k for k, i in enumerate(CELL_IDS)}
    if [c['id'] for c in cells] != sorted((c['id'] for c in cells), key=order.get):
        raise ValueError('the state table is not in the order of the recipe table')
    return cells


def counts(cells):
    out = {'cells': len(cells), 'by_status': {}, 'by_build': {}}
    for c in cells:
        out['by_status'][c['status']] = out['by_status'].get(c['status'], 0) + 1
        out['by_build'][c['build']] = out['by_build'].get(c['build'], 0) + 1
    return out


# ============================================================================== the block
def record(case, result, checked, out_passes, along_coil, rc, search=None, ctx=None):
    """(passes, states, record) of the recipe: ``checked`` the checked route passes,
    ``out_passes`` the set-up check's passes (None where the table did not finish),
    ``along_coil`` the along-coil block, ``rc`` the validated ``setup_check.recipe``,
    ``search`` the search block when its passes are the checked route, ``ctx`` the set-up
    check's context (for the second roll start)."""
    by_label = {p['label']: p for p in out_passes or []}
    sp_by = {}
    if search is not None:
        from . import recipe_search as rs
        for p in search.get('passes') or []:
            sp_by[rs.proposed_label(p['pass'], p)] = p
    passes = []
    run_by = {}
    for p in checked or []:
        entry = by_label.get(p['label'])
        sp = sp_by.get(p['label'])
        sp_path = None if sp is None else (
            f'setup_check.recipe.search.passes[{json.dumps({"pass": sp["pass"]})}]')
        if entry is None:
            cells = [_cell(f'run.{rid}', status='NOT_COMPUTED',
                           reason='the set-up table did not finish') for rid, _, _ in RUN_ROWS]
            for c in cells:
                c['sentence'] = sentence(c)
        else:
            cells = run_row(result, entry, p, sp, sp_path)
        run_by[p['label']] = cells
        passes.append({'label': p['label'],
                       'pass_name': (entry or {}).get('pass_name') or sc.pass_name(
                           p['label'], p['src'], p.get('is_case_pass')),
                       'proposed': sp is not None, 'rows': cells,
                       'plant': None, 'comparison_status': None,
                       'counts': counts(cells)})
    states = {}
    ac = along_coil or {}
    p_by = {p['label']: p for p in checked or []}
    for label, ent in (ac.get('passes') or {}).items():
        warm = None
        if rc.get('roll_starts') == 'both' and label in p_by and ctx is not None:
            warm = _second_roll_start(case, p_by[label], ctx, ent)
        c = _Pass(result, label, ent, by_label.get(label), run_by.get(label) or [], case,
                  p_by.get(label), rc, warm)
        if not c.run_cells:
            c.run_cells = [dict(_cell(f'run.{rid}', status='NOT_COMPUTED',
                                      reason='not a checked pass of the set-up table'))
                           for rid, _, _ in RUN_ROWS]
        cells = state_table(c)
        entry = {'label': label, 'pass_name': ent.get('pass_name') or label,
                 'order': [s for s, _, _ in STATES], 'state_words': dict(STATE_WORDS),
                 'end_words': dict(c.end_words), 'cells': cells, 'counts': counts(cells)}
        if warm is not None:
            entry['second_roll_start'] = warm
            if ((ent.get('crown') or {}).get('roll_start') == 'after_standstill'):
                # SPEC30 package 5 (added key): the record reruns the cold start
                entry['second_roll_start_words'] = ('the start you entered (after a standstill), '
                                                    'and the other end (the cold start)')
        states[label] = entry
    rec = {'status': 'COMPUTED', 'basis': list(BASIS),
           'states_for': rc.get('states_for'), 'roll_starts': rc.get('roll_starts'),
           'stop_time_s': rc.get('stop_time_s'),
           'no_model_cells': {k: dict(v) for k, v in NO_MODEL_CELLS.items()},
           'sentences': record_sentences(passes, states, ac),
           'statement': STATEMENT, 'out_of_scope': list(OUT_OF_SCOPE)}
    if search is not None and (case.get('setup_check') or {}).get('between_passes') is not None:
        # SPEC30 package 6 (added key, O12): the proposal is not chained
        from . import between_passes
        rec['waits_words'] = between_passes.PROPOSAL_WORDS
    return passes, states, rec


def _second_roll_start(case, p, ctx, ent):
    """The crown part run a second time with the other roll start (``recipe.roll_starts``
    'both', O10); its own FAILED status on an error (L6)."""
    from . import coil_crown
    entered = (ent.get('crown') or {}).get('roll_start') or 'cold'
    other = 'steady' if entered == 'cold' else 'cold'
    try:
        workers = sc.workers_to_use(case['setup_check'], 2 * len(coil_crown.LEVELS))
        return coil_crown.pass_crown(case, p, ctx, ent, other, workers)
    except bproc.SECTION_ERRORS as exc:
        if getattr(exc, 'status', None) and getattr(exc, 'sentence', None):
            # the crown's own "not computed" (a ValueError carrying its status and sentence)
            return {'status': exc.status, 'roll_start': other, 'sentence': exc.sentence}
        return dict(bproc.failed('the second roll start of the crown', exc), roll_start=other)


def record_sentences(passes, states, ac):
    out = []
    if passes:
        out.append(f'The recipe record has one run row for each of the {len(passes)} checked '
                   'passes, read from the set-up table' + (
                       ' and, for a proposed pass, what bound each value in the search.'
                       if any(p['proposed'] for p in passes) else '.'))
    if states:
        for label, s in states.items():
            n = s['counts']['by_status']
            out.append(f'The state table of {s["pass_name"]}, threading to the heel: '
                       f'{s["counts"]["cells"]} cells, {n.get("COMPUTED", 0)} computed, '
                       f'{n.get("NEEDS_INPUT", 0)} needing an input, {n.get("NO_MODEL", 0)} '
                       'with no model' + (f', {n["NO_VALUE_AT_ANY_END"]} with no value at any '
                                          'friction end' if n.get('NO_VALUE_AT_ANY_END') else '')
                       + (f', {n["NOT_COMPUTED"]} not computed' if n.get('NOT_COMPUTED')
                          else '') + '.')
    elif (ac or {}).get('not_supplied', True):
        out.append('No state table: it needs the along-coil inputs (setup_check.along_coil).')
    else:
        out.append('No state table: the along-coil block has no pass.')
    out.append(BASIS[3])
    return out


def doubled_row(dp):
    """The row of the doubled pass after the proposal (SPEC29 package 12): the gauges per sheet
    and as one strip, the estimate's force, slip and model, the floor, the sentence."""
    e = dp['estimate']
    return {'label': e.get('label'), 'after_the_proposal': True, 'status': e.get('status'),
            'flag': e.get('flag'),
            'gauge_per_sheet_entry_m': e.get('gauge_per_sheet_entry_m'),
            'gauge_per_sheet_exit_m': e.get('gauge_per_sheet_exit_m'),
            'strip_entry_thickness_m': e.get('strip_entry_thickness_m'),
            'strip_exit_thickness_m': e.get('strip_exit_thickness_m'),
            'force_per_width_n_m': e.get('force_per_width_n_m'),
            'forward_slip_fraction': e.get('forward_slip_fraction'),
            'model': e.get('model'), 'floor_level': (e.get('floor') or {}).get('level'),
            'gauge_before_doubling_from': dp.get('gauge_before_doubling_from')
            or 'the entry gauge of the doubled pass of your route',
            'sentence': e.get('sentence') or e.get('error')}


def add_to_block(block, case, result, checked, out_passes, along_coil, ctx=None):
    """Add ``passes``, ``states`` and ``record`` to the recipe block (in place); an error is
    their FAILED status, the block stands (L6)."""
    if not isinstance(block, dict) or block.get('status') in ('FAILED', 'NOT_SUPPLIED'):
        return block
    rc = (case.get('setup_check') or {}).get('recipe') or {}
    search = None
    if block.get('proposal_checked'):
        search = block.get('search')
    try:
        passes, states, rec = record(case, result or {}, checked, out_passes, along_coil, rc,
                                     search, ctx)
        dp = block.get('doubled_pass')
        if isinstance(rec, dict) and isinstance(dp, dict) and isinstance(dp.get('estimate'),
                                                                         dict):
            # SPEC29 package 12 (added key): the doubled pass as a row after the proposal, an
            # estimate; no count or status of the record reads it
            rec['doubled_pass_row'] = doubled_row(dp)
        out = {'passes': passes, 'states': states, 'record': rec}
        json.dumps(out, allow_nan=False)
    except bproc.SECTION_ERRORS as exc:
        err = bproc.failed('setup_check.recipe record', exc)
        out = {'passes': err, 'states': err, 'record': err}
    block.update(out)
    # SPEC27 package 5: the plant's own values beside the tool's, in its own guard (L6)
    try:
        comp, writes = comparison(block, case, result or {}, checked, rc)
        json.dumps(comp, allow_nan=False)
    except bproc.SECTION_ERRORS as exc:
        comp, writes = bproc.failed('setup_check.recipe comparison', exc), []
    for target, entry in writes:
        target.setdefault('plant', None)
        if target['plant'] is None:
            target['plant'], target['comparison_status'] = [], []
        target['plant'].append(entry)
        target['comparison_status'].append(entry['status'])
    if comp.get('status') == 'COMPUTED':
        rows = {r['label']: r for r in comp['run_rows'] if r.get('plant_pass') and r['label']}
        for p in block['passes'] if isinstance(block.get('passes'), list) else []:
            r = rows.get(p['label'])
            if r is not None:
                p['plant'] = {'label': r['plant_pass'],
                              'matched_by': comp['passes']['matched_by']}
                p['comparison_status'] = dict(r['counts'])
    block[COMPARISON_KEY] = comp
    return block


# ============================================================================== the plant's values
COMPARISON_KEY = 'comparison'
COMPARISON_STATUSES = ('INSIDE_WINDOW', 'OUTSIDE_WINDOW', 'NO_WINDOW_COMPARED_WITH_THE_PROPOSAL',
                       'NOT_COMPARED_NO_MODEL', 'NOT_COMPARED_NO_VALUE')
PLANT_KEYS = ('route', 'cells', 'provenance')
PLANT_CELL_KEYS = ('pass', 'state', 'quantity_id', 'value', 'unit', 'provenance')
MAX_PLANT_CELLS = 200
LAST = 'last'
# a cell whose value has several parts: the plant names one part (quantity_id "<id>.<part>"),
# each with its SI unit and the unit its words are printed in
PARTS = {
    'threading.thread_time_length': (('duration_s', 's', 's'), ('exit_length_m', 'm', 'length')),
    'ramp_up.ramp_rate': (('rate_m_s2', 'm/s²', 'm/s²'), ('duration_s', 's', 's'),
                          ('exit_length_m', 'm', 'length')),
    'ramp_down.ramp_rate': (('rate_m_s2', 'm/s²', 'm/s²'), ('duration_s', 's', 's'),
                            ('exit_length_m', 'm', 'length')),
    'tail.tail_speed_length': (('speed_m_s', 'm/s', 'm/s'), ('exit_length_m', 'm', 'length')),
    'heel.heel_length': (('entry_length_m', 'm', 'length'), ('exit_length_m', 'm', 'length')),
    'run.gauges': (('entry_thickness_m', 'm', 'm'), ('exit_thickness_m', 'm', 'm')),
    'run.entry_tension': (('stress_pa', 'Pa', 'Pa'), ('reel_force_n', 'N', 'N')),
    'run.exit_tension': (('stress_pa', 'Pa', 'Pa'), ('reel_force_n', 'N', 'N')),
}
# the part of a cell of several parts its limit is stated in (the reel range is a reel force)
WINDOW_PART = {'run.entry_tension': 'reel_force_n', 'run.exit_tension': 'reel_force_n'}
# cells with no single value to set beside a plant value
NOT_COMPARABLE = {
    'ramp_up.screw_schedule': 'a list of screw moves over the speeds of the ramp',
    'ramp_down.screw_schedule': 'a list of screw moves over the speeds of the ramp',
    'reach_run.time_to_90_percent_bending': 'an interval between two times of the roll stack',
    'run.model_range': 'whether the roll-gap model is inside its range, not a value',
    'run.weakest': 'the closest margin of the set-up table, not a value',
    'quick_stop.quick_stop': 'torques and tension errors per reel at the trigger and when stopped',
    'tail.tail_tolerance': 'a share of the entry tension stated in words',
    'tail.trough_threshold': 'a list of shares at several entry tensions',
}
NOT_COMPARED = 'NO_COMPARISON_OTHER_ALLOY'      # the herringbone band, of another alloy
# a limit of the cell that is not a window for a plant value: the tool's own headroom of the
# reduction (computed by the search) and the pass's draft (a reference of the formula)
NO_WINDOW_CELLS = ('run.reduction', 'threading.draw_in_max_draft')
# a tolerance: the window is the plus-minus band of the limit
SYMMETRIC_CELLS = ('ramp_up.gauge_error_tension',)
WINDOW_ORIGINS = ('entered', 'published')
# the run rows of a plant route (route 'entered'): (row id, part, the route value's key);
# the expected values of a plant pass come from the search's evaluation of the entered route
RUN_COMPARE = (
    ('gauges', 'entry_thickness_m', 'entry_thickness_m'),
    ('gauges', 'exit_thickness_m', 'exit_thickness_m'),
    ('reduction', None, None),
    ('exit_speed', None, 'exit_speed_m_s'),
    ('entry_tension', 'stress_pa', 'entry_tension_pa'),
    ('entry_tension', 'reel_force_n', 'entry_tension_pa'),
    ('exit_tension', 'stress_pa', 'exit_tension_pa'),
    ('exit_tension', 'reel_force_n', 'exit_tension_pa'),
    ('flow_stress', None, 'mean_flow_stress_pa'),
    ('friction', None, 'friction_coefficient'),
    ('roll_force', None, 'force_n'),
    ('motor_power', None, 'motor_power_w'),
    ('strip_exit_temperature', None, 'strip_exit_temperature_k'),
    ('herringbone', None, None),
)
EXPECTED_ROWS = ('roll_force', 'motor_power', 'strip_exit_temperature')
# the tier checks of the search (``search.entered_route[].checks``) that judge a run row
RUN_TIER_CHECKS = {
    'exit_speed': ('exit_speed_m_s.maximum',),
    ('entry_tension', 'reel_force_n'): ('entry_reel_tension_n.minimum',
                                        'entry_reel_tension_n.maximum'),
    ('exit_tension', 'reel_force_n'): ('exit_reel_tension_n.minimum',
                                       'exit_reel_tension_n.maximum'),
    'roll_force': ('separating_force_n.maximum',),
    'motor_power': ('motor_power_w.power_curve',),
    'strip_exit_temperature': ('strip_exit_temperature',),
    'herringbone': ('reduction',),
}
AGAINST_WORDS = {'proposal': 'the proposed value', 'computed': 'the computed value'}
COMPARISON_BASIS = (
    'A comparison, not a verdict (L29): your values are shown beside the tool\'s, with the window '
    'the tool computes from an entered or published limit where one exists. A value outside a '
    'window is outside the window the tool computes, nothing more; none of your values is '
    'changed, replaced or written into the inputs.',
    'The difference is your value minus the tool\'s (recipe_record.compare): exactly 0 where the '
    'two are equal.',
    'Where the tool\'s value depends on the friction it is given per friction end (friction '
    'held; the tool\'s unfitted placeholder law; an entered law), each end with its own value and '
    'difference, never as a range; an end the roll gap refuses reads "no value at this end" and '
    'is never filled from another end.',
    'A cell with no model shows your value and compares nothing; a cell where the tool has no '
    'value (every end refused, an input missing, a part not formed) shows your value with the '
    'reason.',
    'Units: each value of yours carries the SI unit of its cell (checked when the case is read: '
    'a value in another unit is refused naming both units).',
)


def compare(plant, tool):
    """The one helper of a comparison (L8): your value minus the tool's, in the cell's unit;
    exactly 0 when they are equal."""
    return plant - tool


def _plant_targets():
    """{"<state>.<quantity_id>": (cell id, part, SI unit, unit of the words)} of every cell a
    plant value may name."""
    out = {}
    for cid in CELL_IDS:
        unit = _SPEC[cid][5]
        if cid in NOT_COMPARABLE:
            continue
        if cid in PARTS:
            for part, u, words in PARTS[cid]:
                out[f'{cid}.{part}'] = (cid, part, u, words)
        else:
            out[cid] = (cid, None, unit, unit)
    return out


PLANT_TARGETS = _plant_targets()


def _cells_words(state):
    ids = [k[len(state) + 1:] for k in PLANT_TARGETS if k.startswith(state + '.')]
    return ', '.join(ids)


def validate_plant(plant, case=None):
    """``setup_check.recipe.plant`` (null or an object; strict keys). ``case``: the validated
    case so far (its schedule names the passes a plant value may name). Messages read
    "setup_check.recipe.plant.<key> must be ..."."""
    if plant is None:
        return None
    k0 = 'setup_check.recipe.plant'
    if not isinstance(plant, dict):
        raise ValueError(f'{k0} must be null or an object {{route, cells, provenance}}')
    extra = sorted(set(plant) - set(PLANT_KEYS))
    if extra:
        raise ValueError(f'{k0} has unknown keys {extra}; allowed: {list(PLANT_KEYS)}')
    prov = plant.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{k0}.provenance must be a non-empty text (where the values come from: '
                         'a recipe sheet, a log)')
    route = plant.get('route')
    if route not in (None, 'entered'):
        raise ValueError(f'{k0}.route must be "entered" (the route you entered is the plant\'s '
                         'run set-points) or null')
    cells = plant.get('cells')
    if cells is None:
        cells = []
    if not isinstance(cells, list) or len(cells) > MAX_PLANT_CELLS:
        raise ValueError(f'{k0}.cells must be a list of 0 to {MAX_PLANT_CELLS} objects '
                         f'{{{", ".join(PLANT_CELL_KEYS)}}}')
    if route is None and not cells:
        raise ValueError(f'{k0} must give route "entered" or at least one cell: there is nothing '
                         'to compare')
    labels = None
    if case is not None:
        labels = [r['label'] for r in case.get('schedule') or []] or [sc.CASE_PASS_LABEL]
    states = [s for s, _, _ in STATES]
    out, seen = [], set()
    for i, c in enumerate(cells):
        k = f'{k0}.cells[{i}]'
        if not isinstance(c, dict):
            raise ValueError(f'{k} must be an object {{{", ".join(PLANT_CELL_KEYS)}}}')
        missing = [x for x in PLANT_CELL_KEYS if x not in c]
        extra = sorted(set(c) - set(PLANT_CELL_KEYS))
        if missing or extra:
            raise ValueError(f'{k} must have exactly the keys {list(PLANT_CELL_KEYS)}'
                             + (f' (missing {missing})' if missing else '')
                             + (f' (unknown {extra})' if extra else ''))
        p = c['pass']
        if not isinstance(p, str) or not p.strip():
            raise ValueError(f'{k}.pass must be a pass label of the route or "last"')
        if labels is not None and p != LAST and p not in labels:
            raise ValueError(f'{k}.pass must be a pass label of the route or "last": {p!r} is not '
                             'a schedule label')
        st = c['state']
        if st not in states:
            raise ValueError(f'{k}.state must be one of {states}')
        qid = c['quantity_id']
        if not isinstance(qid, str) or f'{st}.{qid}' not in PLANT_TARGETS:
            cid = f'{st}.{qid}' if isinstance(qid, str) else None
            if cid in NOT_COMPARABLE:
                why = (f'the cell {cid} has no single value to set beside yours ('
                       f'{NOT_COMPARABLE[cid]})')
            elif cid in PARTS:
                why = (f'the cell {cid} has several parts: name one of '
                       + ', '.join(f'{qid}.{x} ({u})' for x, u, _ in PARTS[cid]))
            else:
                why = f'the cells of {st} are {_cells_words(st)}'
            raise ValueError(f'{k}.quantity_id must name a cell of the recipe table '
                             f'(section T.2): {qid!r} is not one of {st}; {why}')
        cid, part, unit, _ = PLANT_TARGETS[f'{st}.{qid}']
        u = c['unit']
        if u != unit:
            raise ValueError(f'{k}.unit must be the SI unit of {st}.{qid}, {unit!r}'
                             + (' (no unit)' if unit == '' else '') + f': {u!r} was given; '
                             'convert the value to the cell\'s unit')
        v = c['value']
        if isinstance(v, str) and unit == '' and v.strip():
            pass                        # a setting in words (a cell with no unit and no model)
        elif isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f'{k}.value must be a number'
                             + (f' in {unit}' if unit else
                                ' or a text (the cell has no unit)'))
        cp = c['provenance']
        if not isinstance(cp, str) or not cp.strip():
            raise ValueError(f'{k}.provenance must be a non-empty text')
        key = (p, f'{st}.{qid}')
        if key in seen:
            raise ValueError(f'{k} repeats the value of {st}.{qid} for the pass {p!r}')
        seen.add(key)
        out.append({'pass': p, 'state': st, 'quantity_id': qid,
                    'value': v if isinstance(v, str) else float(v), 'unit': u,
                    'provenance': cp})
    return {'route': route, 'cells': out, 'provenance': prov}


# ---- pass matching
def match_passes(plant, tool):
    """Pass matching (``plant``, ``tool``: lists of (label, entry m, exit m) in rolling order):
    by order when the counts agree, else by the nearest exit gauge (log distance), one to one,
    the nearest pair first (ties: the earlier tool pass, then the earlier plant pass). Returns
    ({tool label: plant label}, how, unmatched plant labels, unmatched tool labels)."""
    if len(plant) == len(tool):
        return ({t[0]: p[0] for t, p in zip(tool, plant)}, 'by_order', [], [])
    pairs = sorted((abs(math.log(t[2] / p[2])), i, j) for i, t in enumerate(tool)
                   for j, p in enumerate(plant))
    used_t, used_p, out = set(), set(), {}
    for _, i, j in pairs:
        if i in used_t or j in used_p:
            continue
        used_t.add(i)
        used_p.add(j)
        out[tool[i][0]] = plant[j][0]
    return (out, 'by_nearest_exit_gauge', [p[0] for j, p in enumerate(plant) if j not in used_p],
            [t[0] for i, t in enumerate(tool) if i not in used_t])


# ---- windows
def _cell_window(c, part):
    """The window of a tool cell for a plant value of ``part``: from the cell's limit when its
    origin is entered or published; None otherwise (with the reason)."""
    if c is None or c.get('limit') is None:
        return None, 'the tool has no entered or published limit for this value'
    if c.get('check_status') == NOT_COMPARED:
        return None, c['reason']
    if c['id'] in NO_WINDOW_CELLS or c.get('limit_origin') not in WINDOW_ORIGINS:
        return None, ('the limit beside it is computed by the tool, not entered or published '
                      f'({_strip(_lower(c.get("limit_words") or ""))})'.replace(' ()', ''))
    if c['id'] in WINDOW_PART and part != WINDOW_PART[c['id']]:
        return None, 'the entered range is a reel force; this part is not judged against it'
    lim, kind = c['limit'], c.get('limit_kind') or 'maximum'
    if isinstance(lim, (list, tuple)):
        kind = 'window'
    elif c['id'] in SYMMETRIC_CELLS:
        lim, kind = [-abs(lim), abs(lim)], 'window'
    words = _strip(c.get('limit_words') or '')
    if words.startswith('against '):
        words = words[len('against '):]
    return {'limits': [{'limit': lim, 'kind': kind, 'origin': c['limit_origin'], 'words': words,
                        'marks': c.get('tier') == 'marks', 'unit': c['unit']}]}, ''


def _judge(value, lim):
    """(within, margin) of a plant value against one limit (``setup_check.margin_of`` and
    ``judge``; a published temperature maximum by the catalogue's one rule)."""
    e = {'name': 'plant', 'value': value, 'limit': lim['limit']}
    if lim.get('unit') == 'K' and lim['kind'] == 'maximum' and lim['origin'] == 'published':
        e.update(value=value - 273.15, limit=lim['limit'] - 273.15,
                 published_temperature_max=True)
    j = sc.judge([e], lim['kind'])
    return j['status'] == 'WITHIN_LIMIT', j['margin']


def _window_status(value, window):
    """(status, margin, outside limits) of a plant value against a window."""
    outs, ms = [], []
    for lim in window['limits']:
        within, m = _judge(value, lim)
        lim['plant_within'], lim['plant_margin'] = within, m
        ms.append(m)
        if not within:
            outs.append(lim)
    return ('OUTSIDE_WINDOW' if outs else 'INSIDE_WINDOW'), min(ms), outs


# ---- the tool's readings of a cell
def _numbers(x, part):
    """[(sub, value)] of one value holder: a value (or its part), or per level or response."""
    v = x.get('value')
    if v is not None:
        if part is not None and isinstance(v, dict):
            v = v.get(part)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return [(None, v)]
        return []
    for k in ('by_level', 'by_response'):
        if x.get(k):
            return [(s, y['value']) for s, y in x[k].items()
                    if isinstance(y.get('value'), (int, float))
                    and not isinstance(y.get('value'), bool)]
    return []


def _readings(c, part, plant):
    """The tool's values of a cell beside a plant value: per friction end (a refused end named
    with its reason, never filled), per level or response."""
    out = []
    if c.get('by_end'):
        for e, x in c['by_end'].items():
            if x.get('status') == 'REFUSED':
                out.append({'end': e, 'sub': None, 'status': 'REFUSED', 'tool': None,
                            'difference': None, 'reason': x.get('reason') or ''})
                continue
            nums = _numbers(x, part)
            if not nums:
                out.append({'end': e, 'sub': None, 'status': 'REFUSED', 'tool': None,
                            'difference': None, 'reason': 'no value at this end'})
            for sub, v in nums:
                out.append({'end': e, 'sub': sub, 'status': 'COMPUTED', 'tool': v,
                            'difference': None if isinstance(plant, str) else compare(plant, v),
                            'reason': ''})
        return out
    for sub, v in _numbers(c, part):
        out.append({'end': None, 'sub': sub, 'status': 'COMPUTED', 'tool': v,
                    'difference': None if isinstance(plant, str) else compare(plant, v),
                    'reason': ''})
    return out


def _tool_source(c, part):
    s = c.get('source')
    if isinstance(s, dict) and part is not None:
        return s.get(part)
    return s


# ---- one comparison
def _entry(name, state, label, plant_label, against, value, unit, words_unit, provenance,
           source, cell, part, window=None, no_window='', unmatched=False):
    """One plant value beside the tool's (a run row or a cell). ``unmatched``: a run row of a
    pass of yours with no proposed pass matched to it, judged against the search's tiers alone
    (``window``) with no value of the tool beside it."""
    e = {'name': name, 'state': state, 'label': label, 'plant_pass': plant_label,
         'cell_id': None if cell is None else cell['id'], 'part': part, 'value': value,
         'unit': unit, 'provenance': provenance, 'source': source, 'against': against,
         'tool_status': None if cell is None else cell['status'],
         'tool_source': None if cell is None else _tool_source(cell, part),
         'readings': [], 'window': None, 'margin': None, 'reason': '', 'words_unit': words_unit}
    if unmatched and window is not None and not isinstance(value, str):
        st, m, _ = _window_status(value, window)
        e.update(status=st, window=window, margin=m,
                 reason='no proposed pass is matched to this pass of yours')
        return e
    if cell is None:
        e.update(status='NOT_COMPARED_NO_VALUE', reason=no_window or 'the tool has no such value')
        return e
    if cell['status'] == 'NO_MODEL':
        e.update(status='NOT_COMPARED_NO_MODEL', reason=cell.get('reason') or '')
        return e
    if cell['status'] != 'COMPUTED':
        e.update(status='NOT_COMPARED_NO_VALUE',
                 reason=f'{STATUS_WORDS.get(cell["status"], cell["status"])}: '
                        f'{_strip(cell.get("reason") or "")}')
        return e
    e['readings'] = _readings(cell, part, value)
    if not any(r['status'] == 'COMPUTED' for r in e['readings']):
        e.update(status='NOT_COMPARED_NO_VALUE', reason='no value at any friction end: '
                 + '; '.join(f'{r["end"].replace("_", " ")}: {_strip(r["reason"])}'
                             for r in e['readings']))
        return e
    if window is None:
        window, why = _cell_window(cell, part)
        no_window = no_window or why
    if window is None or isinstance(value, str):
        e.update(status='NO_WINDOW_COMPARED_WITH_THE_PROPOSAL',
                 reason=no_window or 'the tool has no entered or published limit for this value')
        return e
    st, m, _ = _window_status(value, window)
    e.update(status=st, window=window, margin=m)
    return e


def _difference_words(d, plant, tool, unit):
    """A difference in words; one at rounding level (within ``setup_check.TIE_REL`` of the
    values) is said so, never printed as a number (L11, L17)."""
    if d == 0:
        return 'difference 0'
    if abs(d) <= sc.TIE_REL * max(abs(plant), abs(tool)):
        return 'no difference beyond rounding'
    return f'difference {_q(d, sc._diff_unit(unit))}'


def _rd_words(r, end_words, unit, against, plant=None):
    head = ''
    if r['end'] is not None:
        head = _end_words(end_words, r['end']) + ': '
    if r['status'] != 'COMPUTED':
        return head + f'no value at this end ({_strip(r["reason"])})'
    sub = f'{_kw(r["sub"])} ' if r['sub'] else ''
    d = r['difference']
    dw = '' if d is None else ', ' + _difference_words(d, plant, r['tool'], unit)
    return f'{head}{sub}{against} {_q(r["tool"], unit)}{dw}'


def entry_sentence(e, end_words=None):
    """One plain sentence per comparison status (L2, L29): never "wrong", never a verdict."""
    name = e['name'][0].upper() + e['name'][1:]
    head = (f'{name} ({STATE_WORDS.get(e["state"], e["state"])}), your pass '
            f'{e["plant_pass"] or LAST}')
    if e['against'] == 'proposal' and e['label']:
        head += f' beside {e["label"]}'
    unit = e['words_unit']
    yours = f'your value {_q(e["value"], unit)}'
    against = AGAINST_WORDS[e['against']]
    st = e['status']
    if st == 'NOT_COMPARED_NO_MODEL':
        return (f'{head}: {yours} is shown; the tool has no model for this '
                f'({_strip(e["reason"])}), so nothing is compared.')
    if st == 'NOT_COMPARED_NO_VALUE':
        return (f'{head}: {yours} is shown; the tool has no value to compare it with '
                f'({_strip(e["reason"])}).')
    rd = '; '.join(_rd_words(r, end_words, unit, against, e['value']) for r in e['readings']) \
        or _strip(e['reason'])
    if st == 'NO_WINDOW_COMPARED_WITH_THE_PROPOSAL':
        return (f'{head}: {yours}; no window: compared with {against} only ({rd}); '
                f'{_strip(e["reason"])}.')
    lims = e['window']['limits']
    if st == 'INSIDE_WINDOW':
        w = ' and '.join(x['words'] for x in lims)
        return f'{head}: {yours} is inside the window the tool computes from {w}; {rd}.'
    outs = [x for x in lims if not x['plant_within']]
    w = ' and '.join(x['words'] for x in outs)
    marks = (' (a limit that only marks: it does not stop a pass)'
             if outs and all(x['marks'] for x in outs) else '')
    return f'{head}: {yours} is outside the window the tool computes from {w}{marks}; {rd}.'


# ---- the block
def _record_cells(block):
    """{label: {cell id: cell}} of the record: the run rows of every checked pass (the run
    state) and the state tables; the run state's copies in a state table are written too."""
    out = {}
    for p in block.get('passes') if isinstance(block.get('passes'), list) else []:
        out.setdefault(p['label'], {}).update({c['id']: [c] for c in p['rows']})
    states = block.get('states') if isinstance(block.get('states'), dict) else {}
    for label, s in states.items():
        d = out.setdefault(label, {})
        for c in s.get('cells') or []:
            d.setdefault(c['id'], []).append(c)
    return out


def _route_of_plant(block, checked, against):
    """The plant's route: (label, src) of each pass. In a checked propose run the route you
    entered (``recipe.entered_route``); else the route the set-up check checks."""
    if against == 'proposal':
        rows = (block.get('entered_route') or {}).get('rows') or []
        return [(r['label'], r) for r in rows]
    return [(p['label'], p['src']) for p in checked or []]


def _plant_pass_paths(block, against, label, key, alone):
    if against == 'proposal':
        return (f'setup_check.recipe.entered_route.rows'
                f'[{json.dumps({"label": label}, ensure_ascii=False)}].{key}')
    return _input_path(label, alone, key)


def comparison(block, case, result, checked, rc):
    """``setup_check.recipe.comparison`` and the writes of each plant value into the record
    (a list of (target cell or pass, entry)); ``rc`` the validated ``setup_check.recipe``."""
    plant = rc.get('plant')
    if plant is None:
        return bproc.not_supplied('setup_check.recipe.plant is null or absent'), []
    against = 'proposal' if (rc.get('mode') == 'propose' and block.get('proposal_checked')) \
        else 'computed'
    cells_by = _record_cells(block)
    tool_passes = block.get('passes') if isinstance(block.get('passes'), list) else []
    plant_route = _route_of_plant(block, checked, against)
    width = (case.get('pass') or {}).get('width_m')
    alone = {p['label']: p.get('row_index') == 0 for p in checked or []}

    def gauges_of(label):
        g = (cells_by.get(label, {}).get('run.gauges') or [{}])[0].get('value') or {}
        return g.get('entry_thickness_m'), g.get('exit_thickness_m')
    tool_list = [(p['label'],) + gauges_of(p['label']) for p in tool_passes]
    plant_list = [(lab, s['entry_thickness_m'], s['exit_thickness_m']) for lab, s in plant_route]
    if against == 'proposal':
        tool_ok = [t for t in tool_list if t[2] is not None]
        mapping, how, un_p, un_t = match_passes(plant_list, tool_ok)
        un_t += [t[0] for t in tool_list if t[2] is None]
    else:
        mapping = {t[0]: t[0] for t in tool_list if t[0] in dict(plant_route)}
        how = 'the_same_passes'
        un_p = [p[0] for p in plant_list if p[0] not in mapping.values()]
        un_t = [t[0] for t in tool_list if t[0] not in mapping]
    to_tool = {v: k for k, v in mapping.items()}
    src_of = dict(plant_route)
    names = {p['label']: p.get('pass_name') or p['label'] for p in tool_passes}
    er = {r['label']: r for r in ((block.get('search') or {}).get('entered_route') or [])}
    end_words = {}
    for s in (block.get('states') or {}).values() if isinstance(block.get('states'), dict) \
            else []:
        end_words.update(s.get('end_words') or {})
    writes, run_rows = [], []
    # the run rows of the plant's route
    if plant['route'] == 'entered':
        # each tool pass with the plant pass matched to it; then, in a propose run, each pass
        # of yours left over, against the search's tiers alone (no proposed pass beside it)
        pairs = [(p['label'], mapping.get(p['label'])) for p in tool_passes]
        if against == 'proposal':
            pairs += [(None, pl) for pl in un_p]
        for tl, pl in pairs:
            row = {'label': tl, 'pass_name': names.get(tl, pl), 'plant_pass': pl,
                   'entries': []}
            if pl is None:
                row['sentence'] = f'{names[tl]}: no pass of your route is matched to it.'
                run_rows.append(row)
                continue
            src = src_of[pl]
            e_row = er.get(pl) or {}
            for rid, part, key in RUN_COMPARE:
                if rid in EXPECTED_ROWS and against != 'proposal':
                    continue                    # computed from your set-points: no own value
                cid = f'run.{rid}'
                cell = (cells_by.get(tl, {}).get(cid) or [None])[0]
                spec = _SPEC[cid]
                unit, wu = spec[5], spec[5]
                if part is not None:
                    _, unit, wu = next(x for x in PARTS[cid] if x[0] == part)
                h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
                srcp = None
                if rid in ('reduction', 'herringbone'):
                    v = 1.0 - h1 / h0
                    srcp = 'one minus the exit over the entry gauge of your pass'
                elif rid in EXPECTED_ROWS:
                    v = e_row.get(key)
                    srcp = (f'setup_check.recipe.search.entered_route'
                            f'[{json.dumps({"label": pl}, ensure_ascii=False)}].{key}')
                elif part == 'reel_force_n':
                    side = rid.split('_')[0]
                    chk = next((c for c in e_row.get('checks') or []
                                if c['check'].startswith(f'{side}_reel_tension_n')
                                and c.get('value') is not None), None)
                    if chk is not None:
                        v = chk['value']
                        srcp = (f'setup_check.recipe.search.entered_route'
                                f'[{json.dumps({"label": pl}, ensure_ascii=False)}].checks'
                                f'[{json.dumps({"check": chk["check"]})}].value')
                    else:
                        h = h0 if side == 'entry' else h1
                        v = src[key] * width * h
                        srcp = 'your tension times the strip width and the gauge'
                else:
                    v = src[key] if key in src else None
                    srcp = _plant_pass_paths(block, against, pl, key, alone.get(pl, False))
                if v is None:
                    continue
                win, why = None, ''
                if against == 'proposal':
                    win, why = _tier_window(e_row, rid, part, block)
                if tl is None and win is None:
                    continue                    # nothing to set it beside
                name = spec[4] + (f', {KEY_WORDS.get(part, part)}' if part else '')
                ent = _entry(name, 'run', tl, pl, against, v, unit, wu,
                             plant['provenance'], srcp, cell, part, window=win,
                             no_window=why, unmatched=tl is None)
                ent['row'] = rid
                ent['sentence'] = entry_sentence(ent, end_words)
                row['entries'].append(ent)
                for tgt in cells_by.get(tl, {}).get(cid) or []:
                    writes.append((tgt, ent))
            n = {}
            for x in row['entries']:
                n[x['status']] = n.get(x['status'], 0) + 1
            row['counts'] = n
            counted = ', '.join(f'{k} {STATUS_PLAIN[s]}' for s, k in n.items())
            if tl is None:
                row['sentence'] = (f'Your pass {pl}, with no proposed pass matched to it, '
                                   'against the search\'s tiers alone: '
                                   + (counted or 'no tier evaluated') + '.')
            else:
                row['sentence'] = f'{names[tl]} beside your pass {pl}: {counted}.'
            run_rows.append(row)
    # the plant's cells
    cells_out = []
    last_plant = plant_list[-1][0] if plant_list else None
    for i, pc in enumerate(plant['cells']):
        pl = last_plant if pc['pass'] == LAST else pc['pass']
        tid = f'{pc["state"]}.{pc["quantity_id"]}'
        cid, part, unit, wu = PLANT_TARGETS[tid]
        label = to_tool.get(pl)
        cell, why = None, ''
        if pl not in src_of:
            why = (f'your pass {pc["pass"]} is not a checked pass of the route (a pass left out '
                   'of the route or a doubled last pass is not checked)')
        elif label is None:
            why = (f'no {"proposed" if against == "proposal" else "checked"} pass is matched to '
                   f'your pass {pl}')
        else:
            got = cells_by.get(label, {}).get(cid)
            if got:
                cell = got[0]
            elif pc['state'] != 'run':
                why = (f'the state table is formed for the passes of the along-coil block only '
                       f'(setup_check.recipe.states_for, setup_check.along_coil); '
                       f'{names.get(label, label)} has none')
            else:
                why = 'the recipe record has no run row for this pass'
        name = _SPEC[cid][4] + (f', {KEY_WORDS.get(part, part)}' if part else '')
        ent = _entry(name, pc['state'], label, pl, against, pc['value'], unit, wu,
                     pc['provenance'], f'setup_check.recipe.plant.cells[{i}].value', cell, part,
                     no_window=why)
        ent['plant_cell'] = i
        ent['sentence'] = entry_sentence(ent, end_words)
        cells_out.append(ent)
        if label is not None:
            for tgt in cells_by.get(label, {}).get(cid) or []:
                writes.append((tgt, ent))
    counts = {}
    for x in [y for r in run_rows for y in r['entries']] + cells_out:
        counts[x['status']] = counts.get(x['status'], 0) + 1
    out = {'status': 'COMPUTED', 'not_supplied': False, 'against': against,
           'against_words': AGAINST_WORDS[against], 'route': plant['route'],
           'provenance': plant['provenance'],
           'passes': {'plant': [p[0] for p in plant_list], 'tool': [t[0] for t in tool_list],
                      'matched': [{'tool': t[0], 'plant': mapping[t[0]]} for t in tool_list
                                  if t[0] in mapping],
                      'matched_by': how, 'unmatched_plant': un_p, 'unmatched_tool': un_t},
           'run_rows': run_rows, 'cells': cells_out, 'counts': counts,
           'basis': list(COMPARISON_BASIS)}
    out['full_check'] = _full_check(against, rc)
    out['sentences'] = _comparison_sentences(out, names)
    return out, writes


STATUS_PLAIN = {'INSIDE_WINDOW': 'inside the window the tool computes',
                'OUTSIDE_WINDOW': 'outside the window the tool computes',
                'NO_WINDOW_COMPARED_WITH_THE_PROPOSAL': 'with no window',
                'NOT_COMPARED_NO_MODEL': 'shown with no model to compare',
                'NOT_COMPARED_NO_VALUE': 'shown with no value of the tool to compare'}


def _tier_window(e_row, rid, part, block):
    """The window of a plant run row in a propose run: the search's tiers on your pass
    (``search.entered_route[].checks``, 2.4), each evaluated check a limit of the window."""
    names = RUN_TIER_CHECKS.get((rid, part)) or RUN_TIER_CHECKS.get(rid)
    if not names:
        return None, 'the search has no tier for this value'
    if not e_row:
        return None, 'the search did not evaluate your pass'
    marking = set((block.get('search') or {}).get('marking') or [])
    lims, why = [], []
    mill = not set(names) & {'strip_exit_temperature', 'reduction'}
    for c in e_row.get('checks') or []:
        if c['check'] == 'mill_limits' and mill:
            why.append(_strip(c.get('words') or ''))
            continue
        if c['check'] not in names:
            continue
        if not c.get('evaluated'):
            why.append(_strip(c.get('words') or ''))
            continue
        unit = c.get('unit') or ''
        lim = c['limit']
        kind = c['limit_kind']
        if kind == 'power_curve':
            kind = 'maximum'
        lims.append({'limit': lim, 'kind': kind, 'origin': c.get('origin'),
                     'words': c.get('limit_words') or _strip(c.get('words') or ''),
                     'marks': c['tier'] in marking, 'unit': 'K' if unit == 'K' else unit,
                     'tier': c['tier'], 'tier_within': c.get('within')})
    if not lims:
        return None, ('; '.join(dict.fromkeys(why)) if why else
                      'the search has no entered or published limit for this value on your pass')
    return {'limits': lims}, ''


def _full_check(against, rc):
    if against == 'proposal':
        return {'status': 'AT_THE_SEARCH_LEVEL',
                'sentence': ('Your route is evaluated here at the search\'s level only (nominal '
                             'roll-gap solves with the search\'s tiers). A full check of your '
                             'route is one more run with "Use my passes" '
                             '(setup_check.recipe.mode "check_entered") and the same answers; '
                             'the app offers it.')}
    if rc.get('mode') == 'propose':
        return {'status': 'CHECKED_IN_THIS_RESULT',
                'sentence': ('No proposal was checked in this result, so the set-up check here '
                             'is of your route: your values are compared with the values it '
                             'computes for your passes.')}
    return {'status': 'CHECKED_IN_THIS_RESULT',
            'sentence': ('Your route is the route the set-up check checks in this result: your '
                         'values are compared with the values it computes for your passes.')}


def _comparison_sentences(out, names):
    s = []
    ps = out['passes']
    if out['against'] == 'proposal' and out['route'] == 'entered':
        n_p, n_t = len(ps['plant']), len(ps['tool'])
        if n_p != n_t:
            s.append(f'Your route has {n_p} passes and the proposal {n_t}: the passes are '
                     'matched by the nearest exit gauge, one to one'
                     + (f'; not matched: your {", ".join(ps["unmatched_plant"])}'
                        if ps['unmatched_plant'] else '') + '.')
        else:
            s.append(f'Your route and the proposal both have {n_t} passes: matched in order.')
    c = out['counts']
    if c:
        s.append('Your values beside the tool\'s: ' + ', '.join(
            f'{n} {STATUS_PLAIN[k]}' for k, n in c.items()) + ' (a comparison, not a verdict).')
    else:
        s.append('No value of yours reached a run row or a cell of the record.')
    s.append(out['full_check']['sentence'])
    return s
