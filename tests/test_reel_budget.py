"""Reel torque and tension budget through the ramps (SPEC25 package 5), without the engine.

The arithmetic is tested on its own (the worked numbers of SPEC25 section 0 item 6, the frames,
the signs, the statuses); the block is formed again from the committed along-coil demo's own
timeline, speed states and gauge budget (no engine: the demo's state is read, L9), once as the
demo enters it (no reel drive: the "not checked: needs ..." rows) and once with full drives (the
fixture). Tolerances: the closed forms to 1e-9 relative (the same arithmetic in another order);
the printed worked numbers to their printed figures; the block formed again against the
committed one through ``tests/json_close`` (another process, the same arithmetic)."""
import copy
import json
import math
import re
import unittest
from pathlib import Path
from types import SimpleNamespace

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import foil_gauge
from physicroll import mill_dynamics as md
from physicroll import mill_limits as ml
from physicroll import reel_budget as rb
from physicroll import setup_check as sc
from tests.json_close import first_difference

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = ROOT / 'scenarios' / 'band_diagnosis_along_coil.json'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
REL = 1e-9
RHO, B, CORE, JM = 2700.0, 1.2, 0.15, 50.0
FE, FX = 38e6 * B * 30e-6, 42e6 * B * 18e-6          # F2 set tensions, N (1368, 907.2)
DRIVE = {'gear_ratio': 1.0, 'motor_inertia_kg_m2': 50.0, 'max_motor_torque_n_m': 400.0,
         'min_motor_torque_n_m': 50.0, 'max_motor_power_w': 30e3,
         'max_motor_speed_rad_s': 100.0, 'loss_torque_static_n_m': 5.0,
         'loss_torque_per_rad_s': 0.05, 'inertia_compensation': 'on',
         'provenance': 'unit test fixture, not a mill'}
SCREAM = re.compile(r'\b[A-Z]{2,}_[A-Z_]+\b')
VERDICT = re.compile(r'\b(OK|safe|will be rejected|will not be rejected)\b'
                     r'|\b(pass|strip) (passes|fails)\b')
R = {}


def j_closed(R_, N=1.0, jm=JM):
    return N * N * jm + 0.5 * math.pi * RHO * B * (R_ ** 4 - CORE ** 4)


def demo():
    if 'demo' not in R:
        R['demo'] = json.loads((ART / 'along-coil-demo.result.json').read_text('utf-8'))
    return R['demo']


def raw_case():
    """The demo's scenario as written (``bd.load_case`` validates it: a validated reel record
    already says whether its gear ratio was entered)."""
    return json.loads(SCEN.read_text(encoding='utf-8'))


def demo_case(reel_gear=None, **drives):
    """The demo's scenario, validated, with reel drives and (``reel_gear``, side -> N) a gear
    ratio entered in the raw reel record of the gauge loop."""
    c = raw_case()
    for k, v in drives.items():
        c['mill_limits'][k] = v
    for side, n in (reel_gear or {}).items():
        c['foil_gauge_control']['reels'][side]['gear_ratio'] = n
    return bd.validate_case(c)


NEITHER = {'entry_reel_drive': None, 'exit_reel_drive': None}     # no drive record


def light_ctx(result, case):
    """The parts of the set-up table's context the reels read, from a result (no engine)."""
    s = result['setup_check']
    g = s['gauge_tolerance']
    return SimpleNamespace(case=case, sc=case['setup_check'], product_id=s['product']['id'],
                           gauge=g, gauge_by_label={e['label']: e for e in g['passes']},
                           flat_classes=s['flatness']['classes'])


def form(case, result=None, label=F2):
    """``reels`` of one pass formed again from a result's timeline, speed states and gauge
    budget."""
    result = result or demo()
    ent = result['setup_check']['along_coil']['passes'][label]
    checked = [p for p in sc.route(case, case['setup_check'])[0]]
    p = next(x for x in checked if x['label'] == label)
    return rb.pass_reels(case, p, ent['timeline'], ent['speed_states'],
                         light_ctx(result, case), label == checked[-1]['label'])


def full():
    if 'full' not in R:
        R['full'] = form(demo_case(entry_reel_drive=dict(DRIVE, max_motor_torque_n_m=900.0),
                                   exit_reel_drive=dict(DRIVE)))
    return R['full']


def point(reel, phase, at):
    return next(p for p in reel['points'] if p['phase'] == phase and p['point'] == at)


class WorkedNumbersTests(unittest.TestCase):
    """SPEC25 section 0 item 6 (r01): F2 at 0.5 m/s2, motor 50 kg m2 at the motor shaft, gear
    ratio 1, cores 0.15 m, 2700 kg/m3, 1.2 m."""

    def test_rewind_at_0_45_m(self):
        J = rb.reel_inertia_reel_shaft_kg_m2(JM, 1.0, B, 0.45, CORE)
        self.assertAlmostEqual(J, j_closed(0.45), delta=REL * J)
        pt = rb.reel_point('exit', FX, 0.45, 10.0, 0.5, J, 1.0)
        self.assertEqual(round(J, 1), 256.1)
        self.assertEqual(round(pt['tension_torque_reel_shaft_n_m'], 1), 408.2)
        self.assertEqual(round(pt['inertia_torque_reel_shaft_n_m'], 1), 284.6)
        df = pt['tension_error_without_compensation_n']
        self.assertAlmostEqual(df, -j_closed(0.45) * 0.5 / 0.45 ** 2, delta=REL * abs(df))
        self.assertEqual(round(-df), 632)
        self.assertEqual(round(100 * -df / FX), 70)
        self.assertAlmostEqual(pt['torque_reel_shaft_n_m'], FX * 0.45 + J * 0.5 / 0.45,
                               delta=REL * pt['torque_reel_shaft_n_m'])

    def test_rewind_at_the_bare_core(self):
        J = rb.reel_inertia_reel_shaft_kg_m2(JM, 1.0, B, CORE, CORE)
        self.assertEqual(J, JM)
        pt = rb.reel_point('exit', FX, CORE, 10.0, 0.5, J, 1.0)
        df = -pt['tension_error_without_compensation_n']
        self.assertEqual(round(df), 1111)
        self.assertEqual(round(100 * df / FX), 122)

    def test_unwind_at_0_5_m(self):
        J = rb.reel_inertia_reel_shaft_kg_m2(JM, 1.0, B, 0.5, CORE)
        a_entry = 0.5 * 18.0 / 30.0
        pt = rb.reel_point('entry', FE, 0.5, 10.0 * 18 / 30, a_entry, J, 1.0)
        self.assertEqual(round(pt['inertia_torque_reel_shaft_n_m'], 1), 219.3)
        self.assertEqual(round(pt['tension_torque_reel_shaft_n_m'], 1), 684.0)
        df = pt['tension_error_without_compensation_n']
        self.assertEqual(round(df), 439)
        self.assertEqual(round(100 * df / FE), 32)
        # unwind braking: the inertia part reduces the braking torque while speeding up
        self.assertAlmostEqual(pt['torque_reel_shaft_n_m'], FE * 0.5 - J * a_entry / 0.5,
                               delta=REL * pt['torque_reel_shaft_n_m'])


class FrameTests(unittest.TestCase):
    """L22: one conversion between the frames; gear ratio 1 gives equal values; N^2 for
    inertia."""

    def test_identity_at_gear_ratio_one(self):
        for q in ('torque', 'speed', 'inertia'):
            for to in ('motor', 'reel'):
                self.assertEqual(rb.shaft(123.4, q, 1.0, to), 123.4)

    def test_gear_ratio_relations(self):
        N = 3.0
        self.assertAlmostEqual(rb.shaft(90.0, 'torque', N, 'motor'), 30.0, delta=1e-12)
        self.assertAlmostEqual(rb.shaft(10.0, 'speed', N, 'motor'), 30.0, delta=1e-12)
        self.assertAlmostEqual(rb.shaft(90.0, 'inertia', N, 'motor'), 10.0, delta=1e-12)
        for q in ('torque', 'speed', 'inertia'):
            x = rb.shaft(rb.shaft(7.0, q, N, 'motor'), q, N, 'reel')
            self.assertAlmostEqual(x, 7.0, delta=1e-12)
        with self.assertRaises(ValueError):
            rb.shaft(1.0, 'torque', N, 'roll')

    def test_inertia_against_mill_dynamics_and_the_gauge_loop(self):
        """L9: N^2 times mill_dynamics' motor-shaft value; the value foil_gauge.reel_side
        carries in its reel-shaft frame."""
        for N in (1.0, 2.5):
            J = rb.reel_inertia_reel_shaft_kg_m2(JM, N, B, 0.4, CORE)
            jm = md.reel_inertia_kg_m2(JM, RHO, B, 0.4, CORE, N)
            self.assertAlmostEqual(J, N * N * jm, delta=REL * J)
            self.assertAlmostEqual(J, j_closed(0.4, N), delta=REL * J)
            via = foil_gauge.reel_inertia_kg_m2(JM, RHO, B, 0.4, CORE, N) * N ** 2
            self.assertAlmostEqual(J, via, delta=REL * J)
        # zero motor inertia (mill_dynamics refuses it): the coil term alone
        J0 = rb.reel_inertia_reel_shaft_kg_m2(0.0, 2.0, B, 0.4, CORE)
        self.assertAlmostEqual(J0, j_closed(0.4, 2.0, 0.0), delta=REL * J0)

    def test_motor_frame_of_a_point(self):
        N = 2.0
        J = rb.reel_inertia_reel_shaft_kg_m2(JM, N, B, 0.3, CORE)
        pt = rb.reel_point('exit', FX, 0.3, 5.0, 0.5, J, N, loss=(4.0, 0.1))
        self.assertAlmostEqual(pt['speed_motor_shaft_rad_s'], N * 5.0 / 0.3, delta=1e-12)
        self.assertAlmostEqual(pt['torque_motor_shaft_n_m'], pt['torque_reel_shaft_n_m'] / N,
                               delta=1e-12)
        self.assertAlmostEqual(pt['loss_torque_reel_shaft_n_m'],
                               N * (4.0 + 0.1 * pt['speed_motor_shaft_rad_s']), delta=1e-12)
        self.assertAlmostEqual(pt['motor_power_w'],
                               pt['torque_motor_shaft_n_m'] * pt['speed_motor_shaft_rad_s'],
                               delta=1e-9 * pt['motor_power_w'])
        for k in pt:
            if 'torque' in k or 'inertia' in k or 'speed' in k:
                self.assertTrue('_reel_shaft_' in k or '_motor_shaft_' in k, k)


class SignTests(unittest.TestCase):
    def test_signs_per_phase(self):
        J = j_closed(0.3)
        up = {s: rb.reel_point(s, 1000.0, 0.3, 5.0, 0.5, J, 1.0) for s in rb.SIDES}
        dn = {s: rb.reel_point(s, 1000.0, 0.3, 5.0, -0.5, J, 1.0) for s in rb.SIDES}
        st = {s: rb.reel_point(s, 1000.0, 0.3, 5.0, 0.0, J, 1.0) for s in rb.SIDES}
        self.assertLess(up['exit']['tension_error_without_compensation_n'], 0)   # rewind low
        self.assertGreater(up['entry']['tension_error_without_compensation_n'], 0)  # unwind high
        self.assertGreater(dn['exit']['tension_error_without_compensation_n'], 0)
        self.assertLess(dn['entry']['tension_error_without_compensation_n'], 0)
        self.assertGreater(up['exit']['torque_reel_shaft_n_m'], 300.0)
        self.assertLess(up['entry']['torque_reel_shaft_n_m'], 300.0)
        for s in rb.SIDES:
            self.assertEqual(st[s]['torque_reel_shaft_n_m'], 300.0)
            self.assertEqual(st[s]['tension_error_without_compensation_n'], 0.0)

    def test_the_timeline_phases_carry_their_signs(self):
        rw, uw = full()['reels']['rewind'], full()['reels']['unwind']
        self.assertGreater(point(rw, 'ramp_up', 'start')['inertia_torque_reel_shaft_n_m'], 0)
        self.assertLess(point(rw, 'deceleration', 'end')['inertia_torque_reel_shaft_n_m'], 0)
        e = point(uw, 'ramp_up', 'start')['tension_error']['without_compensation']
        self.assertGreater(e['tension_error_n'], 0)
        self.assertEqual(point(rw, 'steady', 'start')['inertia_torque_reel_shaft_n_m'], 0.0)
        self.assertNotIn('tension_error', point(rw, 'steady', 'start'))
        self.assertEqual([p['phase'] for p in rw['points']][::2], list(rb.PHASES))

    def test_regenerative_unwind(self):
        J = j_closed(0.5)
        pt = rb.reel_point('entry', 50.0, 0.5, 6.0, 0.3, J, 1.0)
        self.assertLess(pt['torque_motor_shaft_n_m'], 0)
        rows = rb._checks('entry', pt, DRIVE)
        self.assertEqual([c['status'] for c in rows[:3]], [ml.REGENERATIVE] * 3)
        self.assertIn('the unwind would have to drive, not brake, here', rows[0]['sentence'])
        self.assertEqual(rows[3]['status'], ml.WITHIN)


class StatusTests(unittest.TestCase):
    def test_demo_reels_with_the_assumed_direct_drive(self):
        """The demo enters both reel drives with gear ratio 1 only (a direct drive assumed so
        that the reel rows can be shown): the motor inertia comes from the reel record, every
        limit reads not checked, the loss torque is not included."""
        r = demo()['setup_check']['along_coil']['passes'][F2]['reels']
        self.assertEqual(r['status'], 'COMPUTED')
        for name, side in (('unwind', 'entry'), ('rewind', 'exit')):
            x = r['reels'][name]
            self.assertEqual(x['status'], 'COMPUTED')
            self.assertEqual(x['gear_ratio'], 1.0)
            self.assertEqual(x['sources']['gear_ratio'], f'mill_limits.{side}_reel_drive.'
                                                         'gear_ratio')
            self.assertEqual(x['sources']['motor_inertia_kg_m2'],
                             f'foil_gauge_control.reels.{side}.motor_inertia_kg_m2')
            self.assertTrue(x['gauge_loop_reads_direct_drive'])
            self.assertEqual({c['status'] for p in x['points'] for c in p['checks']},
                             {ml.NOT_ENTERED})
            self.assertEqual(x['points'][0]['checks'][0]['sentence'], (
                f'Not checked: needs the {name} reel motor\'s maximum torque at the motor shaft '
                f'(mill_limits.{side}_reel_drive.max_motor_torque_n_m).'))
            self.assertEqual(x['loss_torque'], 'NOT_INCLUDED_NEEDS_INPUT')
            self.assertIsNone(x['weakest'])
            self.assertTrue(any(f'mill_limits.{side}_reel_drive.gear_ratio (1); the gauge loop '
                                f'reads foil_gauge_control.reels.{side}, which enters no gear '
                                'ratio, as a direct drive (1)' in t for t in r['basis']))
        e = point(r['reels']['rewind'], 'ramp_up', 'start')['tension_error'][
            'without_compensation']
        self.assertEqual(round(-e['tension_error_n']), 1107)
        self.assertEqual(round(100 * -e['share_of_set_tension']), 122)
        self.assertEqual(r['gauge_error']['status'], 'COMPUTED')

    def test_reel_shaft_parts_without_the_drive_are_honest(self):
        """With no gear ratio entered the reel shows only reel-shaft parts without the motor,
        equal to those of a full computation at any gear ratio."""
        r = form(demo_case(**NEITHER))
        for name in ('unwind', 'rewind'):
            x = r['reels'][name]
            self.assertEqual(x['status'], 'NOT_COMPUTED_NEEDS_INPUT')
            self.assertNotIn('points', x)
            for p in x['points_without_drive']:
                self.assertFalse(any('motor' in k for k in p), p)
            self.assertIn('not shown', x['sentences'][1])
        self.assertEqual(r['gauge_error']['status'], 'NOT_COMPUTED_NO_ELASTICITIES')
        self.assertEqual(r['main_drive']['status'], 'COMPUTED')
        x = r['reels']['rewind']
        for n in (1.0, 3.0):
            y = form(demo_case(exit_reel_drive=dict(DRIVE, gear_ratio=n),
                               entry_reel_drive=dict(DRIVE, gear_ratio=n)))['reels']['rewind']
            for a, b in zip(x['points_without_drive'], y['points']):
                self.assertEqual(a['tension_torque_reel_shaft_n_m'],
                                 b['tension_torque_reel_shaft_n_m'])
                self.assertEqual(a['speed_reel_shaft_rad_s'], b['speed_reel_shaft_rad_s'])
                coil = b['inertia_reel_shaft_kg_m2'] - n * n * JM
                self.assertAlmostEqual(a['coil_inertia_reel_shaft_kg_m2'], coil,
                                       delta=1e-9 * max(coil, 1.0))

    def test_gear_ratio_in_the_reel_record_only(self):
        c = demo_case(reel_gear={'entry': 1.0, 'exit': 1.0}, **NEITHER)
        for side in ('entry', 'exit'):
            self.assertTrue(c['foil_gauge_control']['reels'][side]['gear_ratio_entered'])
        x = form(c)['reels']['rewind']
        self.assertEqual(x['status'], 'COMPUTED')
        self.assertEqual(x['sources']['gear_ratio'], 'foil_gauge_control.reels.exit.gear_ratio')
        self.assertEqual({c_['status'] for p in x['points'] for c_ in p['checks']},
                         {ml.NOT_ENTERED})
        self.assertEqual(x['points'][0]['checks'][0]['sentence'],
                         'Not checked: needs the rewind reel motor\'s maximum torque at the motor '
                         'shaft (mill_limits.exit_reel_drive.max_motor_torque_n_m).')
        self.assertEqual(x['loss_torque'], 'NOT_INCLUDED_NEEDS_INPUT')
        self.assertIsNone(x['weakest'])
        # the bare core while speeding up, as SPEC25 section 0 item 6
        e = point(x, 'ramp_up', 'start')['tension_error']['without_compensation']
        self.assertEqual(round(-e['tension_error_n']), 1107)

    def test_gear_ratio_in_the_drive_record_only(self):
        c = demo_case(exit_reel_drive=dict(DRIVE, gear_ratio=2.0, motor_inertia_kg_m2=None),
                      entry_reel_drive=None)
        self.assertFalse(c['foil_gauge_control']['reels']['exit']['gear_ratio_entered'])
        self.assertEqual(c['foil_gauge_control']['reels']['exit']['gear_ratio'], 1.0)
        r = form(c)
        x = r['reels']['rewind']
        self.assertEqual(x['status'], 'COMPUTED')
        self.assertEqual(x['gear_ratio'], 2.0)
        self.assertEqual(x['sources']['gear_ratio'], 'mill_limits.exit_reel_drive.gear_ratio')
        self.assertEqual(x['sources']['motor_inertia_kg_m2'],
                         'foil_gauge_control.reels.exit.motor_inertia_kg_m2')
        self.assertTrue(any('reads foil_gauge_control.reels.exit, which enters no gear ratio, '
                            'as a direct drive (1)' in t for t in r['basis']))
        self.assertEqual(r['reels']['unwind']['status'], 'NOT_COMPUTED_NEEDS_INPUT')

    def test_gear_ratio_entered_in_neither_and_no_reel_record(self):
        c = demo_case(**NEITHER)
        c['foil_gauge_control'] = None
        r = form(c)
        for name, side in (('unwind', 'entry'), ('rewind', 'exit')):
            x = r['reels'][name]
            self.assertEqual(x['status'], 'NOT_COMPUTED_NEEDS_INPUT')
            self.assertIn(f'mill_limits.{side}_reel_drive.gear_ratio or foil_gauge_control.'
                          f'reels.{side}.gear_ratio', x['sentence'])
            self.assertIn(f'mill_limits.{side}_reel_drive.motor_inertia_kg_m2', x['sentence'])
            self.assertIn('gear ratio (motor speed over reel speed)', x['sentence'])
        c2 = demo_case(exit_reel_drive=dict(DRIVE, max_motor_power_w=None), entry_reel_drive=None)
        c2['foil_gauge_control'] = None
        x = form(c2)['reels']['rewind']
        self.assertEqual(x['status'], 'COMPUTED')
        st = {c_['check']: c_['status'] for c_ in x['points'][0]['checks']}
        self.assertEqual(st['max_motor_power_w'], ml.NOT_ENTERED)
        self.assertTrue(any('needs the rewind reel motor\'s maximum power (mill_limits.'
                            'exit_reel_drive.max_motor_power_w)' in t for t in x['sentences']))

    def test_gear_ratio_in_both(self):
        raw = raw_case()
        raw['foil_gauge_control']['reels']['exit']['gear_ratio'] = 1.0
        raw['mill_limits']['exit_reel_drive'] = dict(DRIVE)            # equal: one source
        bd.validate_case(raw)
        raw['mill_limits']['exit_reel_drive'] = dict(DRIVE, gear_ratio=2.0)
        with self.assertRaisesRegex(ValueError, 'mill_limits.exit_reel_drive.gear_ratio and '
                                    'foil_gauge_control.reels.exit.gear_ratio differ; enter one'):
            bd.validate_case(raw)
        raw['mill_limits']['exit_reel_drive'] = dict(DRIVE, motor_inertia_kg_m2=60.0)
        with self.assertRaisesRegex(ValueError, 'motor_inertia_kg_m2 differ; enter one'):
            bd.validate_case(raw)
        del raw['foil_gauge_control']['reels']['exit']['gear_ratio']   # not entered: accepted
        raw['mill_limits']['exit_reel_drive'] = dict(DRIVE, gear_ratio=2.0)
        bd.validate_case(raw)

    def test_gear_ratio_entered_survives_validation_again(self):
        """The engine validates a validated case again: the key keeps its answer."""
        for gear in (None, {'exit': 1.0}):
            c = demo_case(reel_gear=gear)
            again = bd.validate_case(copy.deepcopy(c))
            self.assertEqual(again['foil_gauge_control'], c['foil_gauge_control'])
        bad = raw_case()
        bad['foil_gauge_control']['reels']['exit'].update(gear_ratio=2.0,
                                                         gear_ratio_entered=False)
        with self.assertRaisesRegex(ValueError, 'gear_ratio_entered must be true or false'):
            bd.validate_case(bad)

    def test_drive_validation(self):
        w = 'mill_limits.exit_reel_drive'
        for k, bad, words in (('gear_ratio', 0.0, 'a gear ratio (motor speed over reel speed) above 0'), ('max_motor_torque_n_m', -1.0, ''),
                              ('motor_inertia_kg_m2', -1.0, 'an inertia of 0 kg m2 or more'),
                              ('loss_torque_per_rad_s', True, ''),
                              ('max_motor_speed_rad_s', float('inf'), '')):
            with self.assertRaisesRegex(ValueError, re.escape(f'{w}.{k} must be ' + words)):
                ml.reel_drive('exit_reel_drive', dict(DRIVE, **{k: bad}))
        with self.assertRaisesRegex(ValueError, 'min_motor_torque_n_m must be below'):
            ml.reel_drive('exit_reel_drive', dict(DRIVE, min_motor_torque_n_m=500.0))
        with self.assertRaisesRegex(ValueError, 'inertia_compensation must be one of'):
            ml.reel_drive('exit_reel_drive', dict(DRIVE, inertia_compensation='yes'))
        with self.assertRaisesRegex(ValueError, 'unknown keys'):
            ml.reel_drive('exit_reel_drive', dict(DRIVE, ramp=1))
        with self.assertRaisesRegex(ValueError, 'provenance must be a nonempty text'):
            ml.reel_drive('exit_reel_drive', {'gear_ratio': 1.0})
        out = ml.reel_drive('exit_reel_drive', {'provenance': 'p'})
        self.assertEqual(list(out), list(ml.DRIVE_KEYS))
        self.assertTrue(all(out[k] is None for k in ml.DRIVE_KEYS if k != 'provenance'))
        v = ml.validate({'provenance': 'p'})
        self.assertIsNone(v['entry_reel_drive'])
        self.assertIsNone(v['exit_reel_drive'])

    def test_zero_error_share(self):
        c = demo_case(reel_gear={'entry': 1.0, 'exit': 1.0})
        c['setup_check']['along_coil']['inertia_compensation_error_fraction'] = 0.0
        r = form(c)
        for x in r['reels'].values():
            for p in x['points']:
                if 'tension_error' in p:
                    e = p['tension_error']['with_compensation']
                    self.assertEqual(e['status'], 'FROM_YOUR_ERROR_FRACTION')
                    self.assertEqual(abs(e['tension_error_n']), 0.0)
            for h in x['lowest_holdable_tension']:
                if h['estimate'] == 'with_compensation':
                    self.assertEqual(h['tension_n'], 0.0)
                    self.assertEqual(h['status'], 'SET_TENSION_AT_OR_ABOVE')
        for ph in r['gauge_error']['phases']:
            for v in ph['values']['with_compensation'].values():
                self.assertEqual(v['magnitude_sum_fraction'], 0.0)

    def test_bare_core_set_tension_below(self):
        """The demo's rewind at speed-up starts on the bare core: the inertia error alone is
        larger than the set tension (the fixture's drives)."""
        x = full()['reels']['rewind']
        h = next(h for h in x['lowest_holdable_tension']
                 if h['phase'] == 'ramp_up' and h['estimate'] == 'without_compensation')
        self.assertEqual(h['status'], 'SET_TENSION_BELOW')
        self.assertEqual(h['limit_origin'], 'computed')
        self.assertAlmostEqual(h['at_coil_radius_m'], CORE, delta=1e-3)
        self.assertIn('the strip would go slack on the rewind reel while speeding up',
                      h['sentence'])
        self.assertIn('computed by the tool', h['sentence'])
        w = next(h for h in x['lowest_holdable_tension']
                 if h['phase'] == 'ramp_up' and h['estimate'] == 'with_compensation')
        self.assertEqual(w['status'], 'NOT_FORMED_LISTING_BAND')

    def test_compensation_off(self):
        c = demo_case(exit_reel_drive=dict(DRIVE, inertia_compensation='off'),
                      entry_reel_drive=dict(DRIVE, max_motor_torque_n_m=900.0,
                                            inertia_compensation='off'))
        r = form(c)
        x = r['reels']['rewind']
        e = point(x, 'ramp_up', 'start')['tension_error']['with_compensation']
        self.assertEqual(e['status'], 'NOT_SHOWN_COMPENSATION_OFF')
        self.assertTrue(any('has no inertia compensation' in t for t in x['sentences']))
        self.assertEqual(r['gauge_error']['estimates'], ['without_compensation'])
        self.assertIn('neither reel drive has it', r['gauge_error']['sentences'][-1])


class FixtureTests(unittest.TestCase):
    """Full drives entered on the demo's own state."""

    def test_limits_checked_and_headline_among_entered(self):
        x = full()['reels']['rewind']
        sts = {c['status'] for p in x['points'] for c in p['checks']}
        self.assertTrue(sts <= {ml.WITHIN, ml.OUTSIDE, ml.BELOW})
        self.assertEqual(x['loss_torque'], 'INCLUDED')
        w = x['weakest']
        self.assertIsNotNone(w)
        self.assertEqual(min(c['margin_fraction'] for p in x['points'] for c in p['checks']),
                         w['margin_fraction'])
        # the computed lowest tension is never the headline
        self.assertNotIn('lowest', w['check'])

    def test_gauge_error_identity_by_hand(self):
        """dh/h = e_se dF_e/F_e + e_sx dF_x/F_x with the budget's own elasticities."""
        r = full()
        g = {e['label']: e for e in demo()['setup_check']['gauge_tolerance']['passes']}[F2]
        for ph in r['gauge_error']['phases']:
            for resp in rb.GAUGE_RESPONSES:
                el = g['elasticities'][resp]
                v = ph['values']['without_compensation'][resp]
                at = v['point']
                sh = {s: point(r['reels'][rb.REEL[s]], ph['phase'], at)['tension_error'][
                    'without_compensation']['share_of_set_tension'] for s in rb.SIDES}
                want = el['entry_tension'] * sh['entry'] + el['exit_tension'] * sh['exit']
                self.assertAlmostEqual(v['signed_fraction'], want, delta=1e-12)
                mag = abs(el['entry_tension'] * sh['entry']) + abs(el['exit_tension']
                                                                   * sh['exit'])
                self.assertAlmostEqual(v['magnitude_sum_fraction'], mag, delta=1e-12)
                c = ph['values']['with_compensation'][resp]
                self.assertIsNone(c['signed_fraction'])
                self.assertAlmostEqual(c['magnitude_sum_fraction'], 0.03 * (
                    abs(el['entry_tension']) + abs(el['exit_tension'])), delta=1e-12)

    def test_tolerance_condition_carried(self):
        ge = full()['gauge_error']
        self.assertEqual(ge['tolerance']['value'], 0.03)
        self.assertEqual(ge['tolerance']['unit'], 'fraction')
        self.assertTrue(ge['not_in_the_thickness_budget'])
        for ph in ge['phases']:
            self.assertTrue(ph['status_words'].startswith('during the ramp only, over '))
            self.assertIn(ph['status'], rb.GAUGE_STATUSES)
            self.assertIn(' m of strip', ph['status_words'])
        for t in ge['sentences']:
            if 'outside' in t:
                self.assertIn('During the ramp only', t)

    def test_not_compared_on_an_earlier_pass(self):
        r = full()
        ent = demo()['setup_check']['along_coil']['passes'][F2]
        c = demo_case(entry_reel_drive=dict(DRIVE, max_motor_torque_n_m=900.0),
                      exit_reel_drive=dict(DRIVE))
        p = next(x for x in sc.route(c, c['setup_check'])[0] if x['label'] == F2)
        o = rb.pass_reels(c, p, ent['timeline'], ent['speed_states'], light_ctx(demo(), c),
                          False)
        self.assertTrue(all(ph['status'] == 'NOT_COMPARED_NOT_THE_FINAL_PASS'
                            for ph in o['gauge_error']['phases']))
        self.assertEqual(r['gauge_error']['phases'][0]['values'],
                         o['gauge_error']['phases'][0]['values'])


class MainDriveTests(unittest.TestCase):
    def test_grid_speeds_only_and_refused_states(self):
        st = demo()['setup_check']['along_coil']['passes'][F2]['speed_states']
        md_ = demo()['setup_check']['along_coil']['passes'][F2]['reels']['main_drive']
        for end, rows in md_['ends'].items():
            self.assertEqual([r['exit_speed_m_s'] for r in rows], st['speeds_m_s'])
            for r, x in zip(rows, st['states'][end]):
                if x['status'] != 'COMPUTED':
                    self.assertEqual([c['status'] for c in r['checks']], [ml.NO_BITE] * 2)
                    self.assertEqual(r['checks'][0]['sentence'], 'Not checked at this speed: '
                                     'the roll-gap model refuses the pass.')
                    self.assertIsNone(r['torque_per_work_roll_nm'])
                else:
                    self.assertEqual(r['torque_per_work_roll_nm'], x['torque_per_work_roll_nm'])
                    self.assertEqual(r['checks'][0]['status'], ml.NOT_ENTERED)
                    self.assertEqual(r['checks'][1]['status'], ml.WITHIN)
        self.assertIn(rb.MAIN_INERTIA, md_['sentences'])
        self.assertIn(rb.NO_INTERPOLATION, md_['sentences'])
        self.assertIn('if the gauge is held at the run gauge', md_['sentences'][0])


class ZeroLimitTests(unittest.TestCase):
    """Review: a reel drive entered with a zero lowest steady torque (``mill_limits`` accepts
    it) forms no share of the limit: the row gives the absolute margin, ``margin_fraction``
    stays null, and the pass's reels, the report and the app read it (before: TypeError, the
    pass's reels FAILED)."""
    ONLY_MIN = dict(DRIVE, min_motor_torque_n_m=0.0, max_motor_torque_n_m=None,
                    max_motor_power_w=None, max_motor_speed_rad_s=None)

    def mins(self, r):
        return [c for p in r['reels']['unwind']['points'] for c in p['checks']
                if c['check'] == 'min_motor_torque_n_m']

    def test_zero_lowest_torque(self):
        zero = form(demo_case(entry_reel_drive=dict(DRIVE, min_motor_torque_n_m=0.0),
                              exit_reel_drive=dict(DRIVE)))
        self.assertEqual(zero['status'], 'COMPUTED')
        self.assertEqual(zero['reels']['unwind']['status'], 'COMPUTED')
        rows = [c for c in self.mins(zero) if c['status'] != ml.REGENERATIVE]
        self.assertTrue(rows)
        for c in rows:
            self.assertEqual((c['status'], c['limit'], c['margin_fraction']),
                             (ml.WITHIN, 0.0, None))
            self.assertEqual(c['margin'], c['value'])
            self.assertTrue(c['sentence'].endswith(
                f'within the limit, {sc.q(c["value"], "N m")} above it.'), c['sentence'])
            self.assertNotIn('%', c['sentence'])
            self.assertNotIn('of it', c['sentence'])
        # every other row as with a positive lowest torque (that one keeps its share)
        pos = form(demo_case(entry_reel_drive=dict(DRIVE), exit_reel_drive=dict(DRIVE)))
        for a, b in zip(zero['reels']['unwind']['points'], pos['reels']['unwind']['points']):
            self.assertEqual([c for c in a['checks'] if c['check'] != 'min_motor_torque_n_m'],
                             [c for c in b['checks'] if c['check'] != 'min_motor_torque_n_m'])
        self.assertEqual(zero['reels']['rewind'], pos['reels']['rewind'])
        self.assertEqual(zero['gauge_error'], pos['gauge_error'])
        p = [c for c in self.mins(pos) if c['status'] == ml.WITHIN][0]
        self.assertIsNotNone(p['margin_fraction'])
        self.assertIn(' of it) above it.', p['sentence'])
        # the report part and the app view
        pt = next(p for p in zero['reels']['unwind']['points']
                  if self.mins({'reels': {'unwind': {'points': [p]}}})[0]['status'] == ml.WITHIN)
        c = self.mins({'reels': {'unwind': {'points': [pt]}}})[0]
        cell = brep._reel_limits_cell(pt['checks'])
        self.assertIn(f'lowest steady torque: within, {sc.q(c["margin"], "N m")} left', cell)
        self.assertNotIn('lowest steady torque: within, no value', cell)
        html = brep._reels_block(zero)
        self.assertIn(cell.split(';')[0] if ';' in cell else cell, html.replace('&#x27;', "'"))
        res = copy.deepcopy(demo())
        res['setup_check']['along_coil']['passes'][F2]['reels'] = json.loads(json.dumps(zero))
        v = bpl.along_coil_view(res)
        self.assertTrue(v['available'])
        self.assertFalse(v['failed'])
        self.assertIn('lowest steady torque: within, ', json.dumps(v))

    def test_the_takeaway_of_a_zero_limit_alone(self):
        """With only the zero lowest torque entered the closest reel-drive limit is that row: its
        line gives the absolute margin (no share of a zero limit)."""
        r = form(demo_case(entry_reel_drive=dict(self.ONLY_MIN), exit_reel_drive=None))
        self.assertEqual(r['status'], 'COMPUTED')
        kind, text = brep._ac_line_reels(r)
        self.assertIn('lowest steady torque at the motor shaft', text)
        self.assertRegex(text, r'\d N m left')
        self.assertNotIn('of it left', text)
        self.assertIsNone(re.search(r'\bNone\b|no value', text))


class BlockTests(unittest.TestCase):
    def test_committed_demo_equals_the_block_formed_again(self):
        """L9: the reels in the committed demo against the reels formed from its own state."""
        got = json.loads(json.dumps(form(demo_case())))
        want = demo()['setup_check']['along_coil']['passes'][F2]['reels']
        self.assertIsNone(first_difference(got, want))

    def test_wording(self):
        texts = rb.all_sentences(demo()['setup_check']['along_coil'])
        texts += rb.all_sentences({'passes': {F2: {'reels': full()}}})
        texts += rb.all_sentences({'passes': {F2: {'reels': form(demo_case(**NEITHER))}}})
        self.assertTrue(texts)
        for t in texts:
            self.assertIsNone(SCREAM.search(t), t)
            self.assertIsNone(VERDICT.search(t), t)
            self.assertIsNone(re.search(r'\bNone\b|\bn/a\b|\bnan\b|-0\b', t), t)
            low = t.lower()
            for w in bpl.FORBIDDEN + ('none', 'null', 'nan', 'n/a'):
                self.assertNotIn(w, low.replace('nonempty', ''), t)
        joined = ' '.join(texts)
        self.assertIn('that listing\'s figure, not this mill', joined)
        self.assertIn('TR-DHM', joined)
        self.assertEqual(rb.LISTING_TENSION_BAND_FRACTION, 0.03)

    def test_block_sentences_and_report(self):
        ac = demo()['setup_check']['along_coil']
        self.assertTrue(set(demo()['setup_check']['along_coil']['passes'][F2]['reels'][
            'sentences']) <= set(ac['sentences']))
        html = brep._reels_block(ac['passes'][F2]['reels'])
        self.assertIn('Rewind reel (exit strip)', html)
        self.assertIn('Motor torque at the motor shaft', html)
        self.assertIn('Against the product', html)
        self.assertIn('Not checked against the drive&#x27;s limits (none entered)', html)
        html0 = brep._reels_block(form(demo_case(**NEITHER)))
        self.assertIn('own inertia torque at the reel shaft (no motor in it)', html0)
        self.assertNotIn('Motor torque at the motor shaft', html0)
        html2 = brep._reels_block(full())
        self.assertIn('maximum torque: ', html2)
        self.assertEqual(brep._reels_block(None), '')
        page = (ART / 'along-coil-demo.report.html').read_text('utf-8')
        self.assertIn(html, page)

    def test_failure_is_the_pass_own_status(self):
        block = copy.deepcopy(demo()['setup_check']['along_coil'])
        case = demo_case()
        checked = sc.route(case, case['setup_check'])[0]
        bad = dict(block['passes'][F2]['timeline'], ramps=None)
        block['passes'][F2]['timeline'] = bad
        rb.add_to_block(block, case, checked, None)
        self.assertEqual(block['passes'][F2]['reels']['status'], 'FAILED')


if __name__ == '__main__':
    unittest.main()
