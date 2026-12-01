"""SPEC23 package 4: the roll stack's outputs in the flatness loop and the gauge section.

A. The bender as a computed actuator of the spray loop (``width_model.flatness_control.
bending_from_roll_stack``): validation, the actuator's influence against package 3's pointwise
vector and against a direct re-solved stack step, the sign and the limits about the bending in
use on a synthetic short-roll loop, no authority = the loop without it (exactly), and the loop on
the mill-data demo pass (battery-foil pass, full numerics) with ``low_order_removed: 1``.
B. The roll stack's kiss stiffness beside the foil gauge sensitivities
(``foil_gauge_control.with_roll_stack``): the frame (mean gauge), the factor against the load
share, the statuses, the entered value keeping every main result, and the corrected
``foil_regime_note`` of the levers and gauge-control sections."""
import copy
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_roll_stack as brs
from physicroll import band_width as bw
from physicroll import foil_gauge as fg
from physicroll import roll_stack as rs
from physicroll.band_plain import FLAGS, FORBIDDEN
from physicroll.limitations import FLAG_REGISTER
from tests import run_time
from tests.run_time import Reference
from tests.json_close import first_difference
from tests.test_band_flatness_loop import _section as short_section, _short
from tests.test_band_lengthwise import COARSE

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
BAD_TOKENS = re.compile(r'\bNone\b|\bnull\b|n/a|\bnan\b')
QUICK = {'body_slice_m': 0.04, 'edge_zone_m': 0.06, 'edge_slice_m': 0.02,
         'overhang_slice_m': 0.02}
RANGE = [-250e3, 400e3]
STACK = {'bearing_centre_distance_m': 2.2, 'bending_centre_distance_m': 2.0,
         'provenance': 'unit test'}


def _json(path):
    return json.loads(path.read_text(encoding='utf-8'))


MILL = _json(ART / 'mill-data-demo.result.json')
STACK_SEC = MILL['width']['roll_stack']


def _mill_raw():
    return _json(ROOT / 'scenarios' / 'band_diagnosis_mill_data.json')


# ============================================================================= A: loop
def _fake_stack(zone_per_kn, status='COMPUTED', j0=0.0, onset=None, kernel=None):
    """A ``width.roll_stack`` dict with a given pointwise influence (per kN per chock)."""
    def level(z):
        return {'bending_influence': {'status': status,
                                      'per_kn_per_chock': {'zone_i_units': list(z)}},
                'kiss_onset': {'bending': onset or {'status': 'GAP_OPEN_THROUGHOUT_RANGE'}}}
    return {'status': rs.STATUS, 'bending_in_use_n_per_chock': j0,
            'levels': {'pointwise': level(zone_per_kn),
                       'kernel': level(kernel if kernel is not None else zone_per_kn)}}


CEN = [0.025 + 0.05 * j - 0.25 for j in range(10)]
PAR = [(x / 0.25) ** 2 for x in CEN]
PAR = [v - sum(PAR) / len(PAR) for v in PAR]           # zero mean: the roll-mean removal keeps it


def _short_bending(j0=0.0, rng=None, **fc):
    raw = _short(**fc)
    raw['width_model']['flatness_control']['bending_from_roll_stack'] = True
    raw['width_model']['roll_stack'] = dict(STACK, bending_n_per_chock=j0)
    raw['mill_limits'] = {'bending_force_range_n_per_chock': rng or RANGE,
                          'provenance': 'unit test'}
    return raw


def _resolver(factor, kiss_end=0.0):
    """A stand-in for ``band_roll_stack.resolve_bending`` on the synthetic stack: the zone
    change is ``factor`` times the straight-line one (1: exact, the tangent holds)."""
    def resolve(dj):
        return {'status': 'COMPUTED', 'held': 'screw_load', 'delta_n_per_chock': dj,
                'zone_change_means': [factor * dj / 1e3 * v for v in PAR],
                'kiss_force_start_n': 0.0, 'kiss_force_end_n': kiss_end,
                'kiss_length_per_side_start_m': 0.0, 'kiss_length_per_side_end_m': 0.0}
    return resolve


def _run_short(raw, stack, resolve=None):
    case = bd.validate_case(raw)
    w = case['width_model']
    sp = bw.shape_params(case, None, w, None, supplied=w['shape_inputs'])
    th = bw._Thermal(case, w, w['bite_heat_per_width_w_m'], w['roll_heat_fraction_per_roll'])
    healthy, actual = th.steady([1.0] * th.count), th.steady(th.levels)
    return bw.flatness_control_section(case, w, th, sp, healthy, actual, roll_stack=stack,
                                       bending_resolve=resolve)


class ValidationTests(unittest.TestCase):
    def err(self, raw):
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(raw)
        return str(cm.exception)

    def test_messages(self):
        p = 'width_model.flatness_control.bending_from_roll_stack'
        raw = _short_bending()
        raw['width_model']['flatness_control']['bending_from_roll_stack'] = 1
        self.assertIn(p + ' must be true or false', self.err(raw))
        raw = _short_bending()
        raw['width_model']['roll_stack'] = None
        self.assertIn(p + ' needs width_model.roll_stack', self.err(raw))
        raw = _short_bending()
        raw['mill_limits']['bending_force_range_n_per_chock'] = None
        self.assertIn('bending_from_roll_stack needs mill_limits.bending_force_range_n_per_chock:'
                      ' the controller must know the bending range', self.err(raw))
        raw = _short_bending()
        raw['mill_limits'] = None
        self.assertIn('the controller must know the bending range', self.err(raw))
        raw = _short_bending(j0=500e3)
        self.assertIn('lies outside mill_limits.bending_force_range_n_per_chock', self.err(raw))
        raw = _short_bending(supplied_actuators=[{'name': 'bending', 'influence_i_units_per_unit':
                                                  [1.0] * 10, 'minimum': -1, 'maximum': 1}])
        self.assertIn('an actuator named "bending" cannot be supplied', self.err(raw))

    def test_default_false_and_absent(self):
        raw = _short()
        self.assertFalse(bd.validate_case(raw)['width_model']['flatness_control'][
            'bending_from_roll_stack'])
        raw['width_model']['flatness_control']['bending_from_roll_stack'] = None
        self.assertFalse(bd.validate_case(raw)['width_model']['flatness_control'][
            'bending_from_roll_stack'])


class SyntheticLoopTests(unittest.TestCase):
    """Short roll (test_band_flatness_loop set-up), healthy header, a parabolic target error and
    a synthetic stack whose bending influence is that parabola."""

    K = 4.0          # I-units of the target error, in units of the influence per kN

    @classmethod
    def setUpClass(cls):
        tgt = [-cls.K * v for v in PAR]            # error = reading - target = +K * PAR
        cls.off, _ = short_section(_short(target_i_units=tgt, low_order_removed=-1))
        cls.on = _run_short(_short_bending(j0=500.0, rng=[-20e3, 20e3], target_i_units=tgt,
                                           low_order_removed=-1), _fake_stack(PAR, j0=500.0),
                            _resolver(1.0))
        cls.above = _run_short(_short_bending(j0=500.0, rng=[-20e3, 20e3], target_i_units=tgt,
                                              low_order_removed=-1),
                               _fake_stack(PAR, j0=500.0), _resolver(1.5, kiss_end=2e4))
        cls.clip = _run_short(_short_bending(j0=500.0, rng=[-1000.0, 2000.0],
                                             target_i_units=tgt, low_order_removed=-1),
                              _fake_stack(PAR, j0=500.0))
        cls.zero = _run_short(_short_bending(target_i_units=tgt, low_order_removed=-1),
                              _fake_stack([0.0] * 10))

    def test_bender_removes_the_parabola_with_the_right_sign(self):
        b = self.on['bending']
        self.assertEqual(b['status'], 'ACTUATOR_ON')
        # +1 kN per chock adds PAR to the readings: an error of +K*PAR needs -K kN per chock
        self.assertAlmostEqual(b['setting_end_n_per_chock'], -self.K * 1e3,
                               delta=0.01 * self.K * 1e3)
        self.assertAlmostEqual(b['bending_end_n_per_chock'], 500.0 - self.K * 1e3,
                               delta=0.01 * self.K * 1e3)
        self.assertLess(self.on['final']['max_abs_residual_i_units'], 0.05)
        self.assertEqual(self.on['valve_changes'], 0)
        self.assertGreater(self.off['final']['max_abs_residual_i_units'], 1.0)
        self.assertEqual(b['control_steps_at_range_limit'], 0)
        lo = b['low_order_left_to_bending_after_fit']
        self.assertAlmostEqual(lo['end']['order2_taken_by_bending_fraction'], 1.0, delta=1e-3)
        self.assertEqual(self.on['low_order']['low_order_with_bending'],
                         brs.LOW_ORDER_WITH_BENDING)
        self.assertEqual(self.on['low_order']['sentence'], bw.FC_LOW_ORDER_SENTENCE)
        self.assertNotIn('low_order_with_bending', self.off['low_order'])
        for f in (brs.FLAG_LINEARISED,):
            self.assertIn(f, self.on['flags'])
        self.assertNotIn(brs.FLAG_KISS_IN_RANGE, self.on['flags'])

    def test_tangent_check_below_and_above_the_threshold(self):
        below, above = self.on['bending'], self.above['bending']
        self.assertEqual(below['tangent_check']['status'], 'WITHIN_THRESHOLD')
        self.assertLess(below['tangent_check']['miss_fraction'], 1e-6)
        self.assertNotIn(brs.FLAG_TANGENT_MISS, self.on['flags'])
        self.assertNotIn('indicative', below['sentence'].lower())
        self.assertEqual(self.on['low_order']['low_order_with_bending'],
                         brs.LOW_ORDER_WITH_BENDING)
        tc = above['tangent_check']
        self.assertEqual(tc['status'], 'ABOVE_THRESHOLD')
        self.assertAlmostEqual(tc['miss_fraction'], 0.5 / 1.5, delta=1e-6)
        self.assertGreater(tc['miss_fraction'], brs.BENDING_TANGENT_MISS_FRACTION)
        self.assertEqual(tc['threshold_fraction'], 0.10)
        self.assertIn(brs.FLAG_TANGENT_MISS, self.above['flags'])
        self.assertIn(brs.FLAG_TANGENT_MISS, bw.FC_TOP_FLAGS)
        self.assertIn('The bending result is indicative', tc['sentence'])
        self.assertIn('Indicative only', above['sentence'])
        self.assertTrue(self.above['low_order']['low_order_with_bending'].startswith(
            brs.LOW_ORDER_WITH_BENDING + ' Indicative only'))
        self.assertAlmostEqual(tc['re_solved_order2_change_i_units'],
                               1.5 * tc['predicted_order2_change_i_units'], delta=1e-9)
        self.assertEqual((tc['kiss_force_start_n'], tc['kiss_force_end_n']), (0.0, 2e4))
        self.assertEqual(self.clip['bending']['tangent_check']['status'], 'NOT_EVALUATED')

    def test_limits_about_the_bending_in_use_and_no_silent_clamp(self):
        b = self.clip['bending']
        self.assertEqual((b['minimum_n_per_chock'], b['maximum_n_per_chock']), (-1500.0, 1500.0))
        self.assertEqual(b['bending_range_n_per_chock'], [-1000.0, 2000.0])
        self.assertEqual(b['setting_end_n_per_chock'], -1500.0)          # at the range limit
        self.assertEqual(b['bending_end_n_per_chock'], -1000.0)
        self.assertTrue(b['at_range_limit_at_end'])
        self.assertGreater(b['control_steps_at_range_limit'], 0)
        self.assertIn('outside the bending range', b['range_limit_sentence'])
        hist = b['setting_history']
        self.assertTrue(all(u <= s for s, u in zip(hist['bending_setting_n_per_chock'],
                                                   hist['unclipped_setting_n_per_chock'])))

    def test_no_authority_gives_the_loop_without_it_exactly(self):
        self.assertEqual(self.zero['bending']['status'], 'NO_AUTHORITY')
        self.assertIn('no authority', self.zero['bending']['sentence'])
        a, b = copy.deepcopy(self.zero), copy.deepcopy(self.off)
        a.pop('bending')
        self.assertEqual(b.pop('bending')['status'], 'NOT_SUPPLIED')
        self.assertIsNone(first_difference(b, a, rel_tol=0.0, abs_tol=0.0))

    def test_not_assessable_stack_runs_without_and_sentences_plain(self):
        r = _run_short(_short_bending(low_order_removed=-1),
                       {'status': 'NOT_ASSESSABLE', 'reason': 'needs the case-pass bite'})
        self.assertEqual(r['bending']['status'], 'NOT_ASSESSABLE')
        self.assertIn('ran without the bender', r['bending']['sentence'])
        r2 = _run_short(_short_bending(low_order_removed=-1),
                        _fake_stack(PAR, status='NOT_CONVERGED'))
        self.assertEqual(r2['bending']['status'], 'NOT_ASSESSABLE')
        for x in (r, r2, self.on, self.clip, self.zero):
            b = x['bending']
            for k in ('sentence', 'range_limit_sentence', 'kiss_onset_sentence', 'level_choice'):
                if b.get(k):
                    self.assertIsNone(BAD_TOKENS.search(b[k]), b[k])


class DemoLoopTests(unittest.TestCase):
    """The loop on the mill-data demo pass (the battery-foil pass and header, full thermal
    numerics, the committed artifact's shape inputs and roll stack) with the battery-foil
    demo's flatness control and ``low_order_removed: 1``, with and without the bender."""

    @classmethod
    def setUpClass(cls):
        foil = _json(ROOT / 'scenarios' / 'band_diagnosis_battery_foil.json')
        raw = _mill_raw()
        raw['width_model']['flatness_control'] = dict(
            foil['width_model']['flatness_control'], low_order_removed=1)
        raw['width_model']['roll_stack']['numerics'] = None
        off = copy.deepcopy(raw)
        raw['width_model']['flatness_control']['bending_from_roll_stack'] = True
        with Reference('flatness loop with the stack bending') as ref:
            cls.on, cls.ctx = cls._run(raw)
        cls.seconds = ref.record()
        cls.off, _ = cls._run(off)

    @staticmethod
    def _run(raw):
        case = bd.validate_case(raw)
        w = case['width_model']
        iu = MILL['width']['inputs_used']
        sup = {k: iu[k] for k in ('strip_stiffness_per_width_pa', 'bite_half_length_m',
                                  'exit_tension_force_sensitivity_per_width_m')}
        sp = bw.shape_params(case, None, w, None, supplied=sup)
        th = bw._Thermal(case, w, iu['bite_heat_per_width_w_m'],
                         iu['roll_heat_fraction_per_roll'])
        healthy, actual = th.steady([1.0] * th.count), th.steady(th.levels)
        bite = SimpleNamespace(**MILL['bite'])
        spb = bw.shape_params(case, bite, w)

        def resolve(dj):
            return brs.resolve_bending(case, w, spb, MILL['width']['thermal_steady'],
                                       MILL['width']['shape']['width_coupling'], bite, dj)
        return (bw.flatness_control_section(case, w, th, sp, healthy, actual,
                                            roll_stack=STACK_SEC, bending_resolve=resolve),
                (case, w))

    def test_influence_equals_package_3_pointwise_vector(self):
        b = self.on['bending']
        p3 = STACK_SEC['levels']['pointwise']['bending_influence']['per_kn_per_chock'][
            'zone_i_units']
        # no neighbour spreading on this shapemeter: the operator only removes the roll mean,
        # which is zero to round-off (the stack's zone means already have the strip mean out)
        peak = max(abs(v) for v in p3) / 1e3
        for a, x in zip(b['influence_i_units_per_n_per_chock'], p3):
            self.assertLessEqual(abs(a - x / 1e3), 1e-9 * peak)
        k3 = STACK_SEC['levels']['kernel']['bending_influence']['per_kn_per_chock'][
            'zone_i_units']
        for a, x in zip(b['other_level']['influence_i_units_per_n_per_chock'], k3):
            self.assertLessEqual(abs(a - x / 1e3), 1e-9 * max(abs(v) for v in k3) / 1e3)
        self.assertFalse(b['other_level']['used'])
        self.assertEqual(b['level_driving_the_controller'], 'pointwise')
        self.assertIn('open point O4', b['level_choice'])

    def test_flags_and_onset(self):
        b = self.on['bending']
        self.assertEqual(b['flags'], [brs.FLAG_LINEARISED, brs.FLAG_KISS_IN_RANGE,
                                      brs.FLAG_TANGENT_MISS])
        for f in b['flags']:
            self.assertIn(f, self.on['flags'])
            self.assertIn(f, bw.FC_TOP_FLAGS)
            self.assertIn(f, FLAGS)
            self.assertIn(f, FLAG_REGISTER)
        self.assertAlmostEqual(b['kiss_onset_bending']['value'], 27592.86, delta=1.0)
        self.assertIn('inside the bending range', b['kiss_onset_sentence'])
        self.assertEqual(self.off['bending']['status'], 'NOT_SUPPLIED')
        for f in brs.LOOP_FLAGS:
            self.assertNotIn(f, self.off['flags'])

    def test_loop_numbers_pinned(self):
        """The implementation's own numbers (no planner run exists for this loop)."""
        on, off, b = self.on, self.off, self.on['bending']
        lo = b['low_order_left_to_bending_after_fit']
        taken = [lo[k]['order2_taken_by_bending_fraction'] for k in ('start', 'end')]
        print(f'\n[package 4 loop] with bender: {on["status"]}, {on["valve_changes"]} valve '
              f'changes, residual {on["initial"]["max_abs_residual_i_units"]:.4g} -> '
              f'{on["final"]["max_abs_residual_i_units"]:.4g} I-units; bending change '
              f'{b["setting_start_n_per_chock"]:.5g} -> {b["setting_end_n_per_chock"]:.5g} N per '
              f'chock; order 2 taken {taken[0]:.4g} / {taken[1]:.4g} | without: '
              f'{off["status"]}, {off["valve_changes"]} changes, residual '
              f'{off["final"]["max_abs_residual_i_units"]:.4g}; {self.seconds["seconds"]:.1f} s')
        self.assertEqual(on['status'], 'SETTLED')
        self.assertEqual(on['valve_changes'], 48)
        self.assertAlmostEqual(on['last_valve_change_s'], 456.0, delta=1e-6)
        self.assertAlmostEqual(on['initial']['max_abs_residual_i_units'], 23.13, delta=0.01)
        self.assertAlmostEqual(on['final']['max_abs_residual_i_units'], 4.618, delta=0.005)
        self.assertAlmostEqual(b['setting_start_n_per_chock'], -7096.5, delta=1.0)
        self.assertAlmostEqual(b['setting_end_n_per_chock'], -27240.6, delta=1.0)
        self.assertAlmostEqual(lo['start']['before_fit_i_units'][2], -21.82, delta=0.01)
        self.assertAlmostEqual(lo['end']['after_fit_i_units'][2], -0.5037, delta=0.005)
        self.assertEqual(b['control_steps_at_range_limit'], 0)
        # record: the limit was 3 x 8 s; a ratio to a reference workload (tests/run_time.py)
        run_time.check(self, 'flatness loop with the stack bending', self.seconds)

    def test_tangent_against_a_direct_re_solved_stack_step(self):
        """L9: the influence (a +10 kN secant at the base state) against the stack re-solved at
        the same step and at the loop's end bending (where the tangent no longer holds)."""
        stack, k_fb, h_ref, held_kind = _capture_stack(_mill_raw())
        base = stack.solve(k_fb, held=('centre_gauge', h_ref))
        held = brs._held_for_moves(held_kind, base, stack, h_ref)
        infl = self.on['bending']['influence_i_units_per_n_per_chock']
        z0 = [z['i_units'] for z in rs.zone_readings(base, stack.edges, stack.xi)]
        step = stack.solve(k_fb, held=held, bend=10e3, start=base)
        z1 = [z['i_units'] for z in rs.zone_readings(step, stack.edges, stack.xi)]
        peak = max(abs(v) for v in infl)
        for a, b0, b1 in zip(infl, z0, z1):
            self.assertLessEqual(abs(a - (b1 - b0) / 10e3), 1e-6 * peak)
        dj = self.on['bending']['setting_end_n_per_chock']
        end = stack.solve(k_fb, held=held, bend=dj, start=base)
        z2 = [z['i_units'] for z in rs.zone_readings(end, stack.edges, stack.xi)]
        pred = [a * dj for a in infl]
        act = [b2 - b0 for b0, b2 in zip(z0, z2)]
        err = max(abs(p - q) for p, q in zip(pred, act)) / max(abs(q) for q in act)
        print(f'\n[package 4 tangent] at {dj / 1e3:.4g} kN per chock the tangent misses the '
              f're-solved change by {100 * err:.3g} % of its largest zone (kiss '
              f'{base["kiss_force_n"] / 1e3:.4g} -> {end["kiss_force_n"] / 1e3:.4g} kN)')
        self.assertLess(err, 0.5)
        tc = self.on['bending']['tangent_check']          # the same check, in the result
        self.assertAlmostEqual(tc['miss_fraction'], err, delta=1e-6)
        self.assertEqual(tc['status'], 'ABOVE_THRESHOLD')
        self.assertAlmostEqual(tc['kiss_force_start_n'], base['kiss_force_n'], delta=1e-6)
        self.assertAlmostEqual(tc['kiss_force_end_n'], end['kiss_force_n'], delta=1e-6)
        self.assertIn('indicative', self.on['bending']['sentence'].lower())
        self.assertIn('Indicative only', self.on['low_order']['low_order_with_bending'])


class _Captured(Exception):
    pass


def _capture_stack(raw):
    """The ``_Stack`` of the mill-data demo pass as ``band_roll_stack.section`` builds it
    (default numerics), captured before any level is solved."""
    case = bd.validate_case(raw)
    bite = SimpleNamespace(**MILL['bite'])
    w = case['width_model']
    sp = bw.shape_params(case, bite, w)
    got = {}
    orig = brs._level

    def spy(stack, k_fb, h_ref, held_kind, *a):
        got['v'] = (stack, k_fb, h_ref, held_kind)
        raise _Captured()
    brs._level = spy
    try:
        brs.section(case, w, sp, MILL['width']['thermal_steady'],
                    MILL['width']['shape']['width_coupling'], bite)
    except _Captured:
        pass
    finally:
        brs._level = orig
    return got['v']


# ============================================================================= B: gauge
FGC = {'gap_mode': 'constant_force', 'gauge_distance_m': 1.5, 'gauge_time_constant_s': 0.01,
       'tension_loop_bandwidth_hz': 5.0, 'tension_trim_limit_fraction': 0.1,
       'provenance': 'unit test'}


def _forces():
    b = MILL['bite']
    return {'h': b['dforce_dexit_thickness_n_m'], 'h_in': b['dforce_dentry_thickness_n_m'],
            's_e': b['dforce_dentry_tension_m2'], 's_x': b['dforce_dexit_tension_m2'],
            'mu': 1.0e5, 'Y': 1.0e-3}


def _beside(stack=STACK_SEC, entered=None, modulus=0.0):
    p = MILL['inputs']['pass']
    return fg.roll_stack_beside(stack, _forces(), modulus, 'constant_force', entered,
                                p['entry_thickness_m'], p['exit_thickness_m'],
                                p['friction_coefficient'], p['mean_flow_stress_pa'])


class GaugeBesideTests(unittest.TestCase):
    def test_worked_numbers_and_the_load_share(self):
        r = _beside()
        self.assertEqual(r['status'], 'COMPUTED')
        self.assertEqual(r['compared_with'], 'zero')
        pw, kn = r['levels']['pointwise'], r['levels']['kernel']
        # planner (p3a/engine_pins.py): 3.437e10 / 3.503e10 N/m, factor 0.7207
        self.assertAlmostEqual(pw['kiss_stiffness_n_m'] / 3.437e10, 1.0, delta=0.03)
        self.assertAlmostEqual(kn['kiss_stiffness_n_m'] / 3.503e10, 1.0, delta=0.03)
        self.assertAlmostEqual(pw['kiss_stiffness_n_m'], 34369708079.4876, delta=1.0)
        self.assertEqual(pw['kiss_stiffness_centre_gauge_n_m'], 34410240300.008644)
        main = fg.gauge_sensitivities(_forces(), 0.0, None)
        for lv in (pw, kn):
            f = lv['factor_against_main_sensitivities']
            self.assertAlmostEqual(f, lv['load_share_to_strip'], delta=1e-3)       # L9
            self.assertAlmostEqual(lv['sensitivities']['dh_dentry_tension_m_per_pa'],
                                   f * main['dh_dentry_tension_m_per_pa'],
                                   delta=1e-12 * abs(main['dh_dentry_tension_m_per_pa']))
        self.assertAlmostEqual(pw['factor_against_main_sensitivities'], 0.7207, delta=1e-3)
        # planner: dh/ds_e -5.4948e-14 -> -3.960e-14 m/Pa (battery-foil case pass, M_eff = 0)
        self.assertAlmostEqual(main['dh_dentry_tension_m_per_pa'] / -5.4948e-14, 1.0, delta=0.03)
        self.assertAlmostEqual(pw['sensitivities']['dh_dentry_tension_m_per_pa'] / -3.960e-14,
                               1.0, delta=0.03)
        self.assertIn('percent', pw['sensitivities'])
        self.assertEqual(r['flags'], [fg.FLAG_KISS_BESIDE])
        self.assertEqual(pw['kiss_stiffness_basis'],
                         '-dF_kiss/dh_mean from a +1 % screw-load step of the stack')

    def test_frame_mean_gauge(self):
        """L7: K_kiss*dh_mean equals -dF_kiss for a stack state with kiss and a screw-load
        step; the centre-gauge value differs (printed beside)."""
        stack, k_fb, h_ref, _ = _capture_stack(_mill_raw())
        base = stack.solve(k_fb, held=('centre_gauge', h_ref))
        ks = brs.kiss_stiffness(stack, k_fb, base, h_ref)
        self.assertEqual(ks['status'], 'COMPUTED')
        self.assertGreater(base['kiss_force_n'], 0.0)
        ch = ks['change']
        k = ks['kiss_stiffness_mean_gauge_n_m']
        self.assertLessEqual(abs(k * ch['mean_gauge_m'] + ch['kiss_force_n']),
                             1e-9 * abs(ch['kiss_force_n']))
        self.assertNotAlmostEqual(k, ks['kiss_stiffness_centre_gauge_n_m'], delta=1e7)

    def test_entered_ratio_and_entered_zero(self):
        r = _beside(entered=2e10)
        pw = r['levels']['pointwise']
        self.assertEqual(pw['compared_with'], 'entered')
        self.assertEqual(pw['ratio_status'], 'COMPUTED')
        self.assertAlmostEqual(pw['ratio_stack_to_entered'], pw['kiss_stiffness_n_m'] / 2e10)
        z = _beside(entered=0.0)['levels']['pointwise']
        self.assertEqual((z['ratio_status'], z['ratio_stack_to_entered']), ('ENTERED_ZERO', None))
        self.assertEqual(z['compared_with'], 'entered')

    def test_statuses(self):
        st = copy.deepcopy(STACK_SEC)
        st['levels']['pointwise']['kiss_stiffness'] = {
            'status': 'OPEN_GAP', 'kiss_stiffness_mean_gauge_n_m': 0.0,
            'kiss_stiffness_centre_gauge_n_m': 0.0, 'load_share_to_strip': 1.0,
            'sentence': 'x'}
        st['levels']['kernel'] = {'status': 'NOT_DEFINED', 'reason': 'supplied shape inputs',
                                  'feedback_stiffness_per_width_pa': None}
        r = _beside(st)
        pw, kn = r['levels']['pointwise'], r['levels']['kernel']
        self.assertEqual(pw['status'], 'OPEN_GAP')
        self.assertEqual(pw['kiss_stiffness_n_m'], 0.0)
        self.assertIn('the gap stays open in the stack: no kiss stiffness', pw['sentence'])
        self.assertEqual(pw['sensitivities']['dh_dentry_tension_m_per_pa'],
                         fg.gauge_sensitivities(_forces(), 0.0, 0.0)['dh_dentry_tension_m_per_pa'])
        self.assertEqual(kn['status'], 'NOT_AVAILABLE')
        self.assertIsNone(kn['sensitivities'])
        st['levels']['pointwise']['kiss_stiffness'] = {
            'status': 'NOT_CONVERGED', 'kiss_stiffness_mean_gauge_n_m': None,
            'load_share_to_strip': None, 'sentence': 'The roll stack did not converge.'}
        r2 = _beside(st)
        self.assertEqual(r2['status'], 'NOT_FORMED')
        self.assertEqual(r2['flags'], [])
        st = copy.deepcopy(STACK_SEC)
        st['levels']['pointwise']['kiss_stiffness']['status'] = 'KISS_SET_CHANGED_WITHIN_STEP'
        r3 = _beside(st)
        self.assertIn(fg.FLAG_KISS_SET_CHANGED, r3['flags'])
        self.assertIn('changing contact', r3['levels']['pointwise']['sentence'])
        self.assertEqual(_beside(None)['status'], 'NOT_SUPPLIED')
        self.assertEqual(_beside({'status': 'FAILED', 'error': 'roll_stack: x'})['status'],
                         'NOT_ASSESSABLE')
        for x in (r, r2, r3, _beside(), _beside(entered=0.0)):
            for lv in x['levels'].values():
                self.assertIsNone(BAD_TOKENS.search(lv['sentence']), lv['sentence'])

    def test_flag_sentences_and_register(self):
        for f in (fg.FLAG_KISS_BESIDE, brs.FLAG_LINEARISED, brs.FLAG_KISS_IN_RANGE):
            self.assertIn(f, FLAG_REGISTER)
            text = ' '.join(FLAGS[f]).lower()
            for word in FORBIDDEN:
                self.assertNotIn(word.lower(), text, (f, word))
        self.assertEqual(FLAGS[fg.FLAG_KISS_BESIDE][0],
                         'A kiss stiffness from the roll stack is shown beside the gauge '
                         'sensitivities; they still use the value entered or zero.')


RAW_TOKENS = re.compile(r'\b(ACTUATOR_ON|NO_AUTHORITY|NOT_ASSESSABLE|ABOVE_THRESHOLD|'
                        r'WITHIN_THRESHOLD|NOT_EVALUATED|ENTERED_ZERO|OPEN_GAP|NOT_FORMED|'
                        r'NOT_AVAILABLE|KISS_SET_CHANGED_WITHIN_STEP|COMPUTED)\b')


def _text(html):
    return re.sub(r'<[^>]+>', ' ', html)


class _ReportRender:
    """The two blocks of package 4 in the HTML report, for every status they can take (run as
    tests of SyntheticLoopTests, whose loops they render)."""

    def check(self, html, must):
        self.assertIn(must, html)
        t = _text(html)
        self.assertIsNone(BAD_TOKENS.search(t), t)
        self.assertIsNone(RAW_TOKENS.search(t), t)

    def test_loop_bending_block_every_status(self):
        from physicroll.band_report import _flatness_loop_block, _loop_bending_block
        na = _run_short(_short_bending(low_order_removed=-1),
                        {'status': 'NOT_ASSESSABLE', 'reason': 'needs the case-pass bite'})
        for r, must in ((self.on, 'within the threshold'),
                        (self.above, 'the bending result is indicative'),
                        (self.clip, 'outside the bending range'),
                        (self.zero, 'no authority'), (na, 'ran without the bender')):
            html = _loop_bending_block(r['bending'])
            self.check(html, must)
            self.assertIn('pointwise level', html)
            self.assertIn('kernel level', html)
        self.assertEqual(_loop_bending_block(self.off['bending']), '')
        full = _flatness_loop_block({'width': {'flatness_control': self.above}})
        self.assertIn('The bender as a computed actuator', full)
        self.assertIn('Indicative only', full)
        self.assertNotIn('The bender as a computed actuator',
                         _flatness_loop_block({'width': {'flatness_control': self.off}}))

    def test_kiss_beside_block_every_status(self):
        from physicroll.band_report import _kiss_beside_block
        st = copy.deepcopy(STACK_SEC)
        st['levels']['pointwise']['kiss_stiffness']['status'] = 'OPEN_GAP'
        st['levels']['kernel'] = {'status': 'NOT_DEFINED', 'reason': 'supplied shape inputs'}
        st2 = copy.deepcopy(STACK_SEC)
        st2['levels']['pointwise']['kiss_stiffness'].update(
            status='NOT_CONVERGED', kiss_stiffness_mean_gauge_n_m=None, load_share_to_strip=None,
            sentence='The roll stack did not converge after a 1 % rise of the screw load.')
        st2['levels']['kernel']['kiss_stiffness']['status'] = 'KISS_SET_CHANGED_WITHIN_STEP'
        for wb, must in ((_beside(), 'pointwise level (published form)'),
                         (_beside(entered=2e10), 'entered value'),
                         (_beside(entered=0.0), 'the entered value is zero'),
                         (_beside(st), 'the gap stays open in the stack'),
                         (_beside(st2), 'computed over a changing contact'),
                         (_beside({'status': 'FAILED', 'error': 'roll_stack: x'}),
                          'not assessable')):
            self.check(_kiss_beside_block(wb), must)
        self.assertEqual(_kiss_beside_block(_beside(None)), '')



for _name in ('check', 'test_loop_bending_block_every_status',
              'test_kiss_beside_block_every_status'):
    setattr(SyntheticLoopTests, _name, getattr(_ReportRender, _name))


class EngineTests(unittest.TestCase):
    """One coarse diagnose of the mill-data scenario with foil gauge control (an entered kiss
    stiffness) and the stack, one without the stack."""

    @classmethod
    def setUpClass(cls):
        raw = _mill_raw()
        raw['width_model']['numerics'] = dict(COARSE)
        raw['width_model']['roll_stack']['numerics'] = dict(QUICK)
        raw['schedule'] = []
        raw['foil_gauge_control'] = dict(FGC, kiss_stiffness_n_m=2e10)
        with Reference('foil gauge control with the kiss stiffness') as ref:
            cls.on = bd.diagnose(raw)
        cls.seconds = ref.record()
        off = copy.deepcopy(raw)
        del off['width_model']['roll_stack']
        cls.off = bd.diagnose(off)

    def test_entered_value_keeps_the_main_results(self):
        on = copy.deepcopy(self.on['foil_gauge_control'])
        off = copy.deepcopy(self.off['foil_gauge_control'])
        self.assertEqual(on['with_roll_stack']['status'], 'COMPUTED')
        self.assertEqual(off['with_roll_stack']['status'], 'NOT_SUPPLIED')
        self.assertEqual(on['with_roll_stack']['compared_with'], 'entered')
        self.assertIn(fg.FLAG_KISS_BESIDE, self.on['flags'])
        self.assertNotIn(fg.FLAG_KISS_BESIDE, self.off['flags'])
        for d in (on, off):
            d.pop('with_roll_stack')
            d.pop('foil_regime_note')          # points to the stack's share when it exists
            d['flags'] = [f for f in d['flags'] if f not in (fg.FLAG_KISS_BESIDE,
                                                             fg.FLAG_KISS_SET_CHANGED)]
        self.assertIsNone(first_difference(off, on, rel_tol=0.0, abs_tol=0.0))
        self.assertEqual(on['sensitivities']['kiss_stiffness_n_m'], 2e10)
        # record: the limit was 3 x 12 s; a ratio to a reference workload (tests/run_time.py)
        run_time.check(self, 'foil gauge control with the kiss stiffness', self.seconds)

    def test_report_renders_the_beside_block(self):
        from physicroll.band_report import render_band_report
        html = render_band_report(self.on)
        self.assertIn('Kiss stiffness from the roll stack, beside', html)
        self.assertNotIn('Kiss stiffness from the roll stack, beside',
                         render_band_report(self.off))
        fg_note = self.on['foil_gauge_control']['foil_regime_note']
        self.assertIn('the limit of a long, hard kiss, not the rule', fg_note)
        self.assertIn('% at the pointwise level', fg_note)
        self.assertNotIn('%', self.off['foil_gauge_control']['foil_regime_note'])

    def test_foil_regime_note_corrected(self):
        for r, stack in ((self.on, True), (self.off, False)):
            for key in ('levers', 'gauge_control'):
                note = r[key]['foil_regime_note']
                self.assertTrue(note.startswith('OPEN ROLL GAP ASSUMED'))
                self.assertIn('Trade sources state that in closed gap the load is no longer a '
                              'gauge actuator [V S8, S16, S17]', note)
                self.assertIn('the limit of a long, hard kiss, not the rule', note)
                self.assertIn('P3-MAS83 Fig. 18 [FT]', note)
                self.assertIsNone(BAD_TOKENS.search(note))
                general = note.split(' For this case')[0]
                self.assertNotIn('%', general.replace('1 % load', ''))
                if stack:
                    for name in brs.LEVELS:
                        share = self.on['width']['roll_stack']['levels'][name][
                            'kiss_stiffness']['load_share_to_strip']
                        self.assertIn(f'{100 * share:.3g} % at the {name} level', note)
                else:
                    self.assertNotIn('%', note)
                    self.assertIn('width_model.roll_stack computes it', note)
        self.assertEqual(bd.open_gap_note({'status': 'NOT_SUPPLIED'}),
                         bd.OPEN_GAP_NOTE + bd.OPEN_GAP_NOTE_NO_STACK)


if __name__ == '__main__':
    unittest.main()
