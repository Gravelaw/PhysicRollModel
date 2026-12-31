"""SPEC27 package 4: the recipe record (``physicroll.recipe_record``).

Built from the committed along-coil demo (``artifacts/band_diagnosis/along-coil-demo.result
.json`` and its case); no engine run. The record reads values only: each value read from the
result (build TODAY) is checked against its source path, the new values (build NEW) against
their helpers, and the cells with no model against their fixed text.
"""
import copy
import json
import re
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_process as bproc
from physicroll import reel_budget as rb
from physicroll import recipe_record as rr
from physicroll import recipe_search as rs
from physicroll import setup_check as sc

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / 'artifacts' / 'band_diagnosis' / 'along-coil-demo.result.json'
SCEN = ROOT / 'scenarios' / 'band_diagnosis_along_coil.json'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
HELD, LAW = 'friction_held', 'placeholder_law'
# no engine token, no empty word
BAD = re.compile(r'\b(n/a|None|null|nan|inf|NaN)\b|\b[A-Z]{2,}_[A-Z_]+\b|_m_s\b|_n_m\b')
KEY = re.compile(r'\b[a-z_0-9]+(?:\.[a-z_0-9]+)+\b')
D = {}


def rc(**kw):
    return dict({'states_for': 'last', 'roll_starts': 'as_entered', 'stop_time_s': None}, **kw)


def build(result=None, case=None, along=None, **kw):
    result = D['result'] if result is None else result
    case = D['case'] if case is None else case
    along = result['setup_check']['along_coil'] if along is None else along
    ctx = kw.pop('_ctx', None)
    return rr.record(case, result, D['checked'], result['setup_check']['passes'], along,
                     rc(**kw), ctx=ctx)


def cells_of(states, label=F2):
    return {c['id']: c for c in states[label]['cells']}


def setUpModule():
    with open(RESULT, encoding='utf-8') as fh:
        D['result'] = json.load(fh)
    D['case'] = bd.validate_case(bd.load_case(SCEN))
    D['checked'] = sc.route(D['case'], D['case']['setup_check'])[0]
    D['plain'] = build()
    D['stop'] = build(stop_time_s=75.0)


def resolved(cell, result):
    out = []
    for v, src, off in rr.sourced(cell):
        got = rr.resolve_path(result, src)
        out.append((v, got + off if off else got, src))
    return out


class TableTest(unittest.TestCase):
    def test_every_cell_of_the_table_for_F2(self):
        passes, states, rec = D['stop']
        self.assertEqual(list(states), [F2])
        ids = [c['id'] for c in states[F2]['cells']]
        self.assertEqual(ids, list(rr.CELL_IDS))
        self.assertEqual(states[F2]['order'], [s for s, _, _ in rr.STATES])
        for c in states[F2]['cells']:
            self.assertIn(c['status'], rr.STATUSES)
            self.assertIn(c['build'], rr.BUILDS)
            self.assertIsNone(c['plant'])
            self.assertIsNone(c['comparison_status'])
            if c['by_end']:
                for e, x in c['by_end'].items():
                    self.assertIn(x['status'], rr.END_STATUSES, c['id'])

    def test_counts(self):
        _, states, _ = D['stop']
        n = states[F2]['counts']
        self.assertEqual(n['cells'], 86)
        self.assertEqual(n['by_status'], {'COMPUTED': 76, 'NEEDS_INPUT': 2, 'NO_MODEL': 8})
        self.assertEqual(n['by_build'], {'TODAY': 72, 'NEW': 6, 'NO_MODEL': 8})
        _, states, _ = D['plain']
        self.assertEqual(states[F2]['counts']['by_status'],
                         {'COMPUTED': 75, 'NEEDS_INPUT': 3, 'NO_MODEL': 8})
        self.assertEqual(rr.counts([]), {'cells': 0, 'by_status': {}, 'by_build': {}})

    def test_run_rows(self):
        passes, states, rec = D['stop']
        self.assertEqual([p['label'] for p in passes], [p['label'] for p in D['checked']])
        for p in passes:
            self.assertEqual([c['id'] for c in p['rows']],
                             [f'run.{rid}' for rid, _, _ in rr.RUN_ROWS])
            self.assertIsNone(p['plant'])
            self.assertIsNone(p['comparison_status'])
            self.assertFalse(p['proposed'])
        # the run state of the table is the run row of its pass
        run = [c for c in states[F2]['cells'] if c['state'] == 'run']
        self.assertEqual([c['id'] for c in run[:len(rr.RUN_ROWS)]],
                         [c['id'] for c in passes[-1]['rows']])
        self.assertEqual(rec['status'], 'COMPUTED')
        self.assertEqual(rec['stop_time_s'], 75.0)

    def test_today_values_equal_their_source(self):
        passes, states, _ = D['stop']
        pairs = 0
        for c in states[F2]['cells'] + [c for p in passes for c in p['rows']]:
            got = resolved(c, D['result'])
            if c['build'] == 'TODAY' and c['status'] == 'COMPUTED':
                self.assertTrue(got, c['id'])
            for v, want, src in got:
                self.assertEqual(v, want, f'{c["id"]}: {src}')
                pairs += 1
        self.assertGreater(pairs, 150)

    def test_path_grammar(self):
        doc = {'a': {'b c': [{'k': 1, 'v': 'x'}, {'k': 2, 'v': 'y'}]}, 'l': [5, 6]}
        self.assertEqual(rr.resolve_path(doc, 'a["b c"][{"k": 2}].v'), 'y')
        self.assertEqual(rr.resolve_path(doc, 'l[1]'), 6)
        self.assertTrue(rr.is_path('setup_check.passes[0].rows'))
        self.assertFalse(rr.is_path('setup_check.passes.<end>'))
        self.assertFalse(rr.is_path('recipe_record.quick_stop'))


class NoModelTest(unittest.TestCase):
    def test_fixed_cells(self):
        _, states, rec = D['stop']
        cells = cells_of(states)
        for k, nm in rr.NO_MODEL_CELLS.items():
            c = cells[k]
            self.assertEqual((c['status'], c['reason'], c['source'], c['build']),
                             (nm['status'], nm['reason'], nm['source'], 'NO_MODEL'), k)
        # plant practice: no model, and no input is asked for that the tool cannot take
        c = cells['tension_on.wraps_before_tension']
        self.assertEqual(c['status'], 'NO_MODEL')
        self.assertIn('setup_check.recipe.plant', c['reason'])
        self.assertNotIn('needs', c['sentence'])
        self.assertEqual(rec['no_model_cells'], rr.NO_MODEL_CELLS)

    def test_the_same_whatever_is_entered(self):
        case = copy.deepcopy(D['case'])
        lim = case.setdefault('mill_limits', {}) or {}
        case['mill_limits'] = lim
        for side in ('entry', 'exit'):
            lim[f'{side}_reel_drive'] = dict(lim.get(f'{side}_reel_drive') or {},
                                             max_motor_torque_n_m=500.0)
        _, states, _ = build(case=case, stop_time_s=25.0)
        cells = cells_of(states)
        base = cells_of(D['stop'][1])
        for k in rr.NO_MODEL_CELLS:
            self.assertEqual(cells[k], base[k], k)
        # the entered torque limit reaches the quick stop
        self.assertIsNotNone(cells['quick_stop.quick_stop']['margin'])


class NewCellsTest(unittest.TestCase):
    def test_draw_in(self):
        self.assertAlmostEqual(rr.draw_in_max_draft(0.1, 0.2), 0.002)
        self.assertEqual(rr.draw_in_max_draft(0.0, 0.2), 0.0)
        c = cells_of(D['stop'][1])['threading.draw_in_max_draft']
        held = c['by_end'][HELD]
        self.assertAlmostEqual(held['value'], held['friction'] ** 2 * c['roll_radius_m'])
        self.assertAlmostEqual(held['value'], 0.022 ** 2 * 0.135)      # a 30 µm entry
        self.assertAlmostEqual(c['limit'], 12e-6)
        self.assertAlmostEqual(held['margin'], held['value'] - c['limit'])
        self.assertEqual(c['build'], 'NEW')
        self.assertNotIn('note', held)
        # the placeholder end: its own friction, and the roll gap itself refused there
        law = c['by_end'][LAW]
        self.assertEqual((law['status'], law['roll_gap_status']), ('COMPUTED', 'REFUSED'))
        self.assertIn('the roll gap itself is refused there', c['sentence'])

    def crown_rows(self, level='pointwise'):
        cr = D['result']['setup_check']['along_coil']['passes'][F2]['crown']
        return cr['by_end'][HELD]['levels'][level]['rows']

    def test_bending_move(self):
        rows = self.crown_rows()
        a = next(r for r in rows if (r['phase'], r['point']) == ('ramp_up', 'end'))
        b = next(r for r in rows if (r['phase'], r['point']) == ('steady', 'end'))
        self.assertEqual(rr.bending_difference(a, a), 0)
        v = rr.bending_move_to_hot(rows)
        self.assertEqual(v, b['bending_for_flat_n_per_chock'] - a['bending_for_flat_n_per_chock'])
        self.assertAlmostEqual(v, -40.8e3, delta=0.1e3)
        self.assertIsNone(rr.bending_move_to_hot([a]))
        c = cells_of(D['stop'][1])['reach_run.bending_move_to_hot']
        self.assertEqual(c['by_end'][HELD]['by_level']['pointwise']['value'], v)
        self.assertAlmostEqual(c['by_end'][HELD]['by_level']['kernel']['value'],
                               rr.bending_move_to_hot(self.crown_rows('kernel')))

    def test_time_to_90_percent(self):
        rows = self.crown_rows()
        t = rr.time_to_share_of_bending(rows)
        times = {r['time_s'] for r in rows}
        self.assertEqual(len(t), 2)
        self.assertLess(t[0], t[1])
        self.assertTrue(set(t) <= times)
        self.assertEqual(t, (559.4, 949.4))
        # no move: no time
        flat = [dict(r, bending_for_flat_n_per_chock=1.0) for r in rows]
        self.assertIsNone(rr.time_to_share_of_bending(flat))
        c = cells_of(D['stop'][1])['reach_run.time_to_90_percent_bending']
        self.assertEqual(c['by_end'][HELD]['by_level']['pointwise']['value']['between_s'],
                         list(t))

    def test_warm_roll_needs_the_second_start(self):
        cells = cells_of(D['stop'][1])
        for k in ('threading.bending_warm', 'run.bending_warm'):
            self.assertEqual(cells[k]['status'], 'NEEDS_INPUT', k)
            self.assertIn('roll_starts', cells[k]['reason'])

    def test_quick_stop(self):
        res = D['result']
        ent = res['setup_check']['along_coil']['passes'][F2]
        tl = ent['timeline']
        reels = ent['reels']['reels']
        c = cells_of(D['stop'][1])['quick_stop.quick_stop']
        self.assertEqual(c['status'], 'COMPUTED')
        rate = tl['run_speed_m_s'] / 75.0
        self.assertAlmostEqual(c['value']['rate_m_s2'], rate)
        r = reels['unwind']
        src = next(p for p in r['points'] if (p['phase'], p['point']) == ('deceleration',
                                                                            'start'))
        k = tl['exit_thickness_m'] / tl['entry_thickness_m']
        want = rb.reel_point('entry', r['set_tension_n'], src['coil_radius_m'],
                             tl['run_speed_m_s'] * k, -rate * k,
                             src['inertia_reel_shaft_kg_m2'], r['gear_ratio'],
                             rb.resolve(D['case'], 'entry')['loss'])
        got = c['value']['reels']['unwind']['start']
        self.assertEqual(got['torque_motor_shaft_n_m'], want['torque_motor_shaft_n_m'])
        self.assertEqual(got['tension_error_without_compensation_n'],
                         want['tension_error_without_compensation_n'])
        # the helper is the ramp-down arithmetic at another rate (identity)
        a = rr.quick_stop_point('exit', 100.0, 0.2, 5.0, 0.3, 2.0, 1.5)
        b = rb.reel_point('exit', 100.0, 0.2, 5.0, -0.3, 2.0, 1.5)
        self.assertEqual(a, b)
        # without the stop time: needs it
        c0 = cells_of(D['plain'][1])['quick_stop.quick_stop']
        self.assertEqual(c0['status'], 'NEEDS_INPUT')
        self.assertIn('stop_time_s', c0['reason'])


class SlowDownTest(unittest.TestCase):
    """The slow-down screw schedule ends at the timeline's tail speed, which is entered apart
    from the thread speed the speed grid starts at."""

    def schedule(self, tail=None):
        res = D['result']
        if tail is not None:
            res = copy.deepcopy(res)
            res['setup_check']['along_coil']['passes'][F2]['timeline']['tail_speed_m_s'] = tail
        c = cells_of(build(result=res, stop_time_s=75.0)[1])['ramp_down.screw_schedule']
        speeds = {e: [p['exit_speed_m_s'] for p in x['points']] for e, x in c['by_end'].items()
                  if x['status'] == 'COMPUTED'}
        return c, speeds

    def check_plain(self, c):
        from physicroll import band_plain as bpl
        for t in (c['sentence'], bpl.rc_plain(c['sentence'])):
            self.assertIsNone(BAD.search(KEY.sub('', t)), t)
            self.assertNotIn('tail_speed', t)

    def test_tail_equal_to_thread_leaves_the_cell_as_it_was(self):
        tl = D['result']['setup_check']['along_coil']['passes'][F2]['timeline']
        self.assertEqual(tl['tail_speed_m_s'], tl['thread_speed_m_s'])
        c = cells_of(D['stop'][1])['ramp_down.screw_schedule']
        self.assertEqual(self.schedule(tl['thread_speed_m_s'])[0], c)
        self.assertEqual(c['reason'], 'quasi-static: a state has no memory, so slowing down '
                                      'passes the speed-up states in reverse order')
        grid = D['result']['setup_check']['along_coil']['passes'][F2]['speed_states'][
            'speeds_m_s']
        self.assertEqual(self.schedule()[1][HELD], grid[::-1])

    def test_tail_above_thread_lists_the_states_down_to_it(self):
        c, speeds = self.schedule(1.0)          # thread speed 0.3 m/s, grid 0.3, 1, 2, ...
        self.assertEqual(speeds[HELD], [10.0, 8.0, 6.0, 4.0, 2.0, 1.0])
        self.assertIn('the slow-down ends at the tail speed of 1 m/s', c['reason'])
        self.assertIn('ends at the tail speed of 1 m/s', c['sentence'])
        self.check_plain(c)
        # between grid speeds: the states at or above it
        c, speeds = self.schedule(1.5)
        self.assertEqual(speeds[HELD], [10.0, 8.0, 6.0, 4.0, 2.0])
        self.assertIn('ends at the tail speed of 1.5 m/s', c['sentence'])

    def test_tail_below_thread_says_no_state_is_computed(self):
        c, speeds = self.schedule(0.15)
        grid = D['result']['setup_check']['along_coil']['passes'][F2]['speed_states'][
            'speeds_m_s']
        self.assertEqual(speeds[HELD], grid[::-1])          # the list kept, nothing invented
        self.assertIn('the slow-down ends at the tail speed of 0.15 m/s, below the thread '
                      'speed of 0.3 m/s: no state is computed between the two', c['sentence'])
        self.check_plain(c)


def _edited(edit):
    res = copy.deepcopy(D['result'])
    edit(res['setup_check']['along_coil']['passes'][F2])
    states = build(result=res, stop_time_s=75.0)[1]
    return cells_of(states), states


class QuickStopBrakingTest(unittest.TestCase):
    """A reel that brakes in a quick stop (negative motor torque) is not checked against the
    entered maximum, a driving limit (the reel budget's rule); a driving reel keeps its margin."""

    def stop(self, unwind=None, rewind=1000.0):
        case = copy.deepcopy(D['case'])
        case['mill_limits']['entry_reel_drive']['max_motor_torque_n_m'] = unwind
        case['mill_limits']['exit_reel_drive']['max_motor_torque_n_m'] = rewind
        return cells_of(build(case=case, stop_time_s=1.0)[1])['quick_stop.quick_stop']

    def test_a_braking_point_has_no_margin(self):
        c = self.stop()
        rw = c['value']['reels']['rewind']
        for at in ('start', 'end'):
            self.assertLess(rw[at]['torque_motor_shaft_n_m'], 0)
            self.assertIsNone(rw[at]['torque_margin_n_m'])
            self.assertEqual(rw[at]['torque_not_checked'], rb._regen_words(
                'exit', rw[at]['torque_motor_shaft_n_m']))
        self.assertIsNone(c['margin'])
        self.assertEqual(c['limit_words'], 'the entered torque limit of a reel motor is a '
                                           'driving limit, not checked where that reel brakes')
        self.assertIn('rewind at the trigger: not checked: the rewind would have to brake, not '
                      'drive, here (torque -6.83 kN m at the motor shaft); a limit for that is '
                      'not known', c['sentence'])
        self.assertIsNone(BAD.search(KEY.sub('', c['sentence'])), c['sentence'])

    def test_a_driving_point_keeps_its_margin(self):
        c = self.stop(unwind=1000.0)
        uw = c['value']['reels']['unwind']
        for at in ('start', 'end'):
            self.assertGreater(uw[at]['torque_motor_shaft_n_m'], 0)
            self.assertEqual(uw[at]['torque_margin_n_m'],
                             1000.0 - uw[at]['torque_motor_shaft_n_m'])
            self.assertIsNone(uw[at]['torque_not_checked'])
        self.assertEqual(c['margin'], min(uw[at]['torque_margin_n_m'] for at in uw))
        self.assertLess(c['margin'], 0)
        self.assertEqual(c['limit_words'], 'against the entered torque limits of the reel motors')
        self.assertIn('rewind when stopped: not checked', c['sentence'])


class HeatTest(unittest.TestCase):
    """A computed state whose heating is not available has a force and no temperature: the
    temperature cell says why, never a computed cell with no value."""

    def no_heat(self, reason):
        def edit(ent):
            for st in ent['speed_states']['states'].values():
                for s in st:
                    if s.get('status') == 'COMPUTED':
                        for k in ('strip_exit_temperature_k', 'strip_temperature_rise_k',
                                  'bite_heat_per_width_w_m', 'strip_heat_fraction'):
                            s.pop(k, None)
                        s.update(heat_status='NOT_AVAILABLE', heat_reason=reason)
        return _edited(edit)

    def test_without_the_oil_inputs(self):
        from physicroll import band_plain as bpl
        cells, states = self.no_heat(rr.OIL_INPUTS_NEEDED)
        c = cells['threading.strip_exit_temperature']
        self.assertEqual(c['status'], 'NEEDS_INPUT')
        self.assertEqual(c['by_end'][HELD], {'status': 'REFUSED',
                                             'reason': rr.OIL_INPUTS_NEEDED})
        self.assertEqual(c['by_end'][LAW]['status'], 'REFUSED')       # the roll gap refuses
        self.assertIsNone(c['margin'])
        self.assertTrue(c['sentence'].startswith(
            'Strip exit temperature (threading): needs the oil inputs (tribology); friction '
            'from the tool\'s unfitted placeholder law: no value ('), c['sentence'])
        app = bpl.rc_plain(c['sentence'])
        self.assertIn('needs the rolling-oil inputs ("Rolling oil" in Your mill)', app)
        self.assertNotIn('tribology', app)
        self.assertEqual(states[F2]['counts']['by_status'],
                         {'COMPUTED': 75, 'NEEDS_INPUT': 3, 'NO_MODEL': 8})

    def test_heating_refused(self):
        cells, _ = self.no_heat('the heating needs a film thickness above zero')
        c = cells['threading.strip_exit_temperature']
        self.assertEqual(c['status'], 'NO_VALUE_AT_ANY_END')
        self.assertEqual(c['by_end'][HELD]['reason'], 'the heating of the roll gap is refused '
                                                      'here: the heating needs a film thickness '
                                                      'above zero')
        self.assertIn('no value at any friction end', c['sentence'])
        self.assertIsNone(BAD.search(KEY.sub('', c['sentence'])), c['sentence'])

    def test_no_gauge_response(self):
        def edit(ent):
            for st in ent['speed_states']['states'].values():
                for s in st:
                    for x in (s.get('held_screw') or {}).values():
                        x.update(status='NOT_FOUND', change_fraction=None,
                                 reason='No gauge was found')
        cells, _ = _edited(edit)
        c = cells['threading.gauge_change_held_screw']
        self.assertEqual(c['by_end'][HELD], {
            'status': 'REFUSED', 'reason': 'with the gap open: no gauge was found; with the '
                                           'work rolls touching outside the strip: no gauge '
                                           'was found'})
        self.assertIn('no value at any friction end', c['sentence'])


class ShortCoilTest(unittest.TestCase):
    """A coil too short to reach the run speed (it peaks at 5.33 m/s below the 10 m/s run
    speed): the state at the run speed is not what the coil does."""
    PEAK = 5.33

    def short(self):
        def edit(ent):
            ent['timeline'].update(status='RUN_SPEED_NOT_REACHED',
                                   peak_exit_speed_m_s=self.PEAK)
        return _edited(edit)[0]

    def points(self, c):
        return [p['exit_speed_m_s'] for p in c['by_end'][HELD]['points']]

    def test_the_cells_of_a_short_coil(self):
        from physicroll import band_plain as bpl
        cells = self.short()
        peak = 'the coil is too short to reach the run speed of 10 m/s with these ramps: it ' \
               'peaks at 5.33 m/s'
        t_up = next(p for p in D['result']['setup_check']['along_coil']['passes'][F2][
            'timeline']['phases'] if p['phase'] == 'ramp_up')['end_time_s']
        c = cells['reach_run.run_reached_time']
        self.assertEqual((c['status'], c['value']), ('NOT_COMPUTED', None))
        self.assertEqual(c['reason'], f'{peak} at {rr._q(t_up, "s")}, the end of speeding up')
        for i in ('reach_run.screw_move', 'reach_run.roll_force'):
            self.assertEqual(cells[i]['status'], 'NOT_COMPUTED', i)
            self.assertIn(peak, cells[i]['sentence'])
        self.assertEqual(self.points(cells['ramp_up.screw_schedule']), [0.3, 1.0, 2.0, 4.0])
        self.assertEqual(self.points(cells['ramp_down.screw_schedule']), [4.0, 2.0, 1.0, 0.3])
        for i in ('ramp_up.screw_schedule', 'ramp_down.screw_schedule', 'ramp_up.largest_force'):
            self.assertIn(peak + ', so the states above it are not listed', cells[i]['sentence'])
        self.assertLessEqual(cells['ramp_up.largest_force']['by_end'][HELD]['at_speed_m_s'],
                             self.PEAK)
        for i in ('reach_run.crown_share', 'reach_run.bending_move_to_hot', 'run.crown_run_end'):
            self.assertEqual(cells[i]['status'], 'COMPUTED', i)
            self.assertIn('the run has no length', cells[i]['sentence'])
        self.assertIn('set for the run speed of 10 m/s, which this coil does not reach: it '
                      'peaks at 5.33 m/s', cells['run.roll_force']['sentence'])
        self.assertIn('the stop is taken from the run speed',
                      cells['quick_stop.quick_stop']['sentence'])
        for c in cells.values():
            for t in (c['sentence'], bpl.rc_plain(c['sentence'])):
                self.assertIsNone(BAD.search(KEY.sub('', t)), t)

    def test_a_coil_that_reaches_the_run_speed_is_unchanged(self):
        self.assertEqual(D['result']['setup_check']['along_coil']['passes'][F2]['timeline'][
            'status'], 'COMPUTED')
        cells = cells_of(D['stop'][1])
        self.assertEqual(cells['reach_run.run_reached_time']['status'], 'COMPUTED')
        self.assertEqual(self.points(cells['ramp_up.screw_schedule']),
                         [0.3, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0])
        for c in cells.values():
            self.assertNotIn('too short', c['sentence'])
            self.assertNotIn('the run has no length', c['sentence'])


class EndsTest(unittest.TestCase):
    def test_refused_end_named_never_filled(self):
        cells = cells_of(D['stop'][1])
        c = cells['threading.roll_force']
        self.assertEqual(c['status'], 'COMPUTED')
        law = c['by_end'][LAW]
        self.assertEqual(law['status'], 'REFUSED')
        self.assertNotIn('value', law)
        self.assertTrue(law['reason'])
        self.assertEqual(c['spread']['ends_refused'], [LAW])
        self.assertEqual(c['spread']['ends'], [HELD])
        self.assertIn('placeholder', c['sentence'])

    def test_no_value_at_any_end(self):
        res = copy.deepcopy(D['result'])
        ss = res['setup_check']['along_coil']['passes'][F2]['speed_states']
        for e, st in ss['states'].items():
            for s in st:
                s['status'] = 'BITE_REFUSED'
                s['reason'] = 'the roll-gap model refuses the pass at this speed'
        _, states, _ = build(result=res, stop_time_s=75.0)
        c = cells_of(states)['threading.roll_force']
        self.assertEqual(c['status'], 'NO_VALUE_AT_ANY_END')
        self.assertTrue(all(x['status'] == 'REFUSED' for x in c['by_end'].values()))
        self.assertNotIn('value', c['by_end'][HELD])
        self.assertIsNone(c['spread']['min'])
        self.assertIn('no value at any friction end', c['sentence'])
        self.assertIn('NO_VALUE_AT_ANY_END', states[F2]['counts']['by_status'])
        for c in states[F2]['cells']:
            self.assertIsNone(BAD.search(KEY.sub('', c['sentence'])), c['sentence'])


class WordsTest(unittest.TestCase):
    def test_sentences_are_plain(self):
        for out in (D['stop'], D['plain']):
            passes, states, rec = out
            texts = [c['sentence'] for c in states[F2]['cells']]
            texts += [c['sentence'] for p in passes for c in p['rows']]
            texts += rec['sentences']
            for t in texts:
                # an input named by its key (setup_check.recipe.stop_time_s) is not a token
                self.assertIsNone(BAD.search(KEY.sub('', t)), t)
                self.assertTrue(t.endswith('.'), t)

    def test_placeholder_end_named(self):
        cells = cells_of(D['stop'][1])
        c = cells['threading.roll_force']
        words = D['stop'][1][F2]['end_words'][LAW]
        self.assertIn('placeholder', words)
        self.assertIn(words.split(' (')[0], c['sentence'])


class InputTest(unittest.TestCase):
    def test_validate(self):
        out = rs.validate({'provenance': 't'})
        self.assertEqual((out['roll_starts'], out['stop_time_s']), ('as_entered', None))
        out = rs.validate({'provenance': 't', 'roll_starts': 'both', 'stop_time_s': 25})
        self.assertEqual((out['roll_starts'], out['stop_time_s']), ('both', 25.0))
        self.assertEqual(rs.validate({'provenance': 't', 'stop_time_s': 120})['stop_time_s'],
                         120.0)
        for bad, words in ((dict(roll_starts='warm'), 'roll_starts must be one of'),
                           (dict(stop_time_s=0), 'stop_time_s must be'),
                           (dict(stop_time_s=121), 'stop_time_s must be'),
                           (dict(stop_time_s='x'), 'stop_time_s must be a number'),
                           (dict(stop_time_s=True), 'stop_time_s must be a number')):
            with self.assertRaises(ValueError) as cm:
                rs.validate(dict({'provenance': 't'}, **bad))
            self.assertIn(f'setup_check.recipe.{words}', str(cm.exception))


class SecondStartTest(unittest.TestCase):
    def stub(self, *a, **k):
        cr = copy.deepcopy(D['result']['setup_check']['along_coil']['passes'][F2]['crown'])
        cr['roll_start'] = a[4]
        return cr

    def test_both_starts(self):
        with mock.patch('physicroll.coil_crown.pass_crown', side_effect=self.stub) as m:
            _, states, rec = build(stop_time_s=75.0, roll_starts='both', _ctx=object())
        self.assertEqual(m.call_count, 1)
        self.assertEqual(m.call_args[0][4], 'steady')
        self.assertEqual(rec['roll_starts'], 'both')
        self.assertEqual(states[F2]['second_roll_start']['roll_start'], 'steady')
        cells = cells_of(states)
        for k in ('threading.bending_warm', 'run.bending_warm'):
            c = cells[k]
            self.assertEqual(c['status'], 'COMPUTED', k)
            self.assertEqual(c['roll_start'], 'steady')
            self.assertIn('second_roll_start', c['source'])
        # the stub repeats the cold crown, so the warm values are the cold ones
        self.assertEqual(cells['threading.bending_warm']['spread'],
                         cells['threading.bending_cold']['spread'])

    def test_failed_second_start_stands_alone(self):
        with mock.patch('physicroll.coil_crown.pass_crown', side_effect=ValueError('boom')):
            _, states, _ = build(stop_time_s=75.0, roll_starts='both', _ctx=object())
        self.assertEqual(states[F2]['second_roll_start']['status'], 'FAILED')
        c = cells_of(states)['threading.bending_warm']
        self.assertEqual(c['status'], 'NOT_COMPUTED')
        self.assertEqual(cells_of(states)['threading.bending_cold']['status'], 'COMPUTED')


class BlockTest(unittest.TestCase):
    def test_add_to_block(self):
        res = D['result']
        case = copy.deepcopy(D['case'])
        case['setup_check']['recipe'] = rs.validate({'provenance': 't', 'stop_time_s': 75})
        args = (case, res, D['checked'], res['setup_check']['passes'],
                res['setup_check']['along_coil'])
        block = rr.add_to_block({'status': rs.STATUS}, *args)
        self.assertEqual(set(rr.KEYS) <= set(block), True)
        self.assertEqual(block['states'][F2]['counts'], D['stop'][1][F2]['counts'])
        json.dumps(block, allow_nan=False)
        for st in ('FAILED', 'NOT_SUPPLIED'):
            self.assertEqual(rr.add_to_block({'status': st}, *args), {'status': st})
        with mock.patch.object(rr, 'record', side_effect=ValueError('boom')):
            block = rr.add_to_block({'status': rs.STATUS}, *args)
        self.assertEqual(block['status'], rs.STATUS)
        for k in rr.KEYS:
            self.assertEqual(block[k]['status'], bproc.failed('x', ValueError())['status'])

    def test_the_table_fails_in_a_propose_run(self):
        """``band_diagnosis._setup_check``: the set-up table fails in a propose run; the recipe
        block keeps its search and its record reads the along-coil block formed on that path
        (no run rows: the table did not finish)."""
        res = D['result']
        eff = copy.deepcopy(D['case'])
        eff['setup_check']['recipe'] = dict(rs.validate({'provenance': 't', 'stop_time_s': 75}),
                                            _proposal={'stub': True})
        along = res['setup_check']['along_coil']
        with mock.patch.object(sc, 'section', side_effect=ValueError('table fault')), \
                mock.patch.object(sc, 'along_coil_block', return_value=along) as ac, \
                mock.patch.object(rs, 'section', return_value={'status': rs.STATUS}):
            out = bd._setup_check(eff, res)
        ac.assert_called_once_with(eff)
        self.assertEqual(out['status'], 'FAILED')
        self.assertIs(out['along_coil'], along)
        rb = out['recipe']
        self.assertEqual(rb['status'], rs.STATUS)
        self.assertEqual(rb['passes'], [])
        self.assertEqual(rb['record']['status'], 'COMPUTED')
        cells = cells_of(rb['states'])
        self.assertEqual(list(cells), list(rr.CELL_IDS))
        run = [c for c in cells.values() if c['id'].startswith('run.')
               and c['id'] not in ('run.crown_run_end', 'run.bending_warm')]
        self.assertTrue(run and all(c['status'] == 'NOT_COMPUTED' for c in run))
        # what does not need the table is still read from the along-coil block
        self.assertEqual(cells['threading.bending_cold']['by_end'],
                         cells_of(D['stop'][1])['threading.bending_cold']['by_end'])
        self.assertEqual(cells['quick_stop.quick_stop']['status'], 'COMPUTED')

    def test_no_along_coil(self):
        res = D['result']
        passes, states, rec = rr.record(D['case'], res, D['checked'],
                                        res['setup_check']['passes'],
                                        bproc.not_supplied('absent'), rc())
        self.assertEqual(states, {})
        self.assertEqual(len(passes), len(D['checked']))
        self.assertIn('needs the along-coil inputs', ' '.join(rec['sentences']))


if __name__ == '__main__':
    unittest.main()
