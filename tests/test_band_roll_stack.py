"""The roll stack in the engine, ``width.roll_stack`` (SPEC23 package 3): validation, the worked
numbers at function level on the mill-data demo pass (default and quick numerics), every status
of the kiss stiffness, the bending search and the three kiss onsets on hand cases, the identity
of the change helper, the couplings (crown rows, foil block, mill limits) and one coarse
``diagnose`` with and one without the input (additive, hypotheses identical)."""
import copy
import json
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

from physicroll import band_roll_stack as brs
from physicroll import band_width as bw
from physicroll import mill_limits as ml
from physicroll import roll_stack as rs
from physicroll.band_diagnosis import diagnose, validate_case
from physicroll.band_plain import FLAGS, FORBIDDEN
from physicroll.band_report import render_band_report
from tests import before_a12
from tests import run_time
from tests.run_time import Reference
from tests.json_close import first_difference
from tests.test_band_lengthwise import COARSE

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = before_a12.path('mill_data')
BAD_TOKENS = re.compile(r'\bNone\b|\bnull\b|n/a')
QUICK = {'body_slice_m': 0.04, 'edge_zone_m': 0.06, 'edge_slice_m': 0.02,
         'overhang_slice_m': 0.02}


def _raw():
    return json.loads(SCEN.read_text(encoding='utf-8'))


def _art(name):
    if name == 'mill-data-demo':            # the pass the numbers here were made with
        return before_a12.result(name)
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


def _inputs(rs_override=None, case_override=None, kernel=True):
    """(case, w, sp, steady, wc, bite) of the mill-data demo pass, from the committed artifact
    (its thermal state, width coupling and bite) and the validated scenario."""
    raw = _raw()
    if rs_override is not None:
        raw['width_model']['roll_stack'].update(rs_override)
    if case_override:
        case_override(raw)
    case = validate_case(raw)
    art = _art('mill-data-demo')
    bite = SimpleNamespace(**art['bite'])
    w = case['width_model']
    sp = bw.shape_params(case, bite, w)
    if not kernel:
        sp['kernel_inputs'] = None
    return (case, w, sp, art['width']['thermal_steady'], art['width']['shape']['width_coupling'],
            bite)


def _section(rs_override=None, case_override=None, kernel=True):
    return brs.section(*_inputs(rs_override, case_override, kernel))


class ValidationTests(unittest.TestCase):
    def bad(self, change, text):
        raw = _raw()
        change(raw['width_model']['roll_stack'])
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_messages_name_the_key(self):
        p = 'width_model.roll_stack.'
        self.bad(lambda r: r.update(bearing_centre_distance_m=1.5),
                 p + 'bearing_centre_distance_m must be > the backup barrel')
        self.bad(lambda r: r.update(bending_centre_distance_m=1.4),
                 p + 'bending_centre_distance_m must be >= the work barrel')
        self.bad(lambda r: r.update(work_barrel_length_m=1.1), 'wider than a roll barrel')
        self.bad(lambda r: r.update(backup_roll_diameter_m=2.5),
                 p + 'backup_roll_diameter_m must be <= 2.0')
        self.bad(lambda r: r.update(bending_reaction='bearing'), p + 'bending_reaction')
        self.bad(lambda r: r.update(bending_n_per_chock=6e6), p + 'bending_n_per_chock')
        self.bad(lambda r: r.update(held_when_actuator_moves='speed'),
                 p + 'held_when_actuator_moves')
        self.bad(lambda r: r.update(include_thermal_camber=1), p + 'include_thermal_camber')
        self.bad(lambda r: r.update(provenance=' '), p + 'provenance')
        self.bad(lambda r: r.update(numerics=dict(QUICK, body_slice_m=0.5)),
                 p + 'numerics.body_slice_m must be <= 0.1')
        self.bad(lambda r: r.update(work_roll_ground_camber={'form': 'parabolic',
                                                             'radius_amplitude_m': 1e-3}),
                 p + 'work_roll_ground_camber.radius_amplitude_m')
        self.bad(lambda r: r.update(work_roll_ground_camber={'form': 'profile',
                                                             'x_m': [0.0, 0.9],
                                                             'radius_deviation_m': [0, 0]}),
                 p + 'work_roll_ground_camber.x_m')
        self.bad(lambda r: r.update(backup_roll_ground_camber={'form': 'roll_ground_profile'}),
                 'work roll only')
        self.bad(lambda r: r.update(work_roll_ground_camber={'form': 'roll_ground_profile'}),
                 'needs width_model.roll_ground_profile')
        self.bad(lambda r: r.update(extra=1), 'unknown keys')
        self.bad(lambda r: r.pop('provenance'), 'missing keys')

    def test_absent_is_null_and_defaults_fill(self):
        raw = _raw()
        del raw['width_model']['roll_stack']
        self.assertIsNone(validate_case(raw)['width_model']['roll_stack'])
        raw = _raw()
        raw['width_model']['roll_stack'] = {'bearing_centre_distance_m': 2.2,
                                            'bending_centre_distance_m': 2.0,
                                            'provenance': 'x'}
        v = validate_case(raw)['width_model']['roll_stack']
        self.assertEqual((v['bending_reaction'], v['bending_n_per_chock'],
                          v['include_thermal_camber'], v['held_when_actuator_moves']),
                         ('housing', 0.0, True, None))


class WorkedNumbersTests(unittest.TestCase):
    """Default numerics at function level against the planner (SPEC23 package 3 table) and
    pinned against the committed mill-data artifact."""

    @classmethod
    def setUpClass(cls):
        with Reference('roll stack section, default numerics') as ref:
            cls.sec = _section()
        cls.seconds = ref.record()
        with Reference('roll stack section, quick numerics') as ref:
            cls.quick = _section({'numerics': dict(QUICK)})
        cls.quick_seconds = ref.record()

    def test_every_key_at_both_levels(self):
        sec = self.sec
        self.assertEqual(sec['status'], rs.STATUS)
        for k in ('provenance', 'geometry_used', 'numerics', 'held_when_actuator_moves',
                  'levels', 'used_by_the_evidence', 'transfer_note', 'basis', 'flags',
                  'limitations'):
            self.assertIn(k, sec)
        self.assertEqual(sec['held_when_actuator_moves'],
                         {'value': 'screw_load', 'source': 'rule: no foil_gauge_control'})
        self.assertEqual(sec['geometry_used']['backup_barrel_length_m']['value'], 1.5)
        for name in brs.LEVELS:
            lv = sec['levels'][name]
            for k in ('feedback_stiffness_per_width_pa', 'base', 'kiss_stiffness',
                      'bending_influence', 'bending_for_flat_low_order', 'kiss_onset'):
                self.assertIn(k, lv)
            self.assertEqual(lv['status'], 'COMPUTED')
        self.assertEqual(sec['numerics']['slices'], 48)
        json.dumps(sec, allow_nan=False)

    def test_planner_numbers(self):
        planner = {'pointwise': dict(k=1.4721e13, p=1206.5e3, fs=1152.1e3, fk=54.43e3,
                                     crown=0.0554e-6, ed=0.0175e-6, z23=140.5, kk=3.4370e10,
                                     kc=3.4410e10, share=0.7207, b12=0.0350, b23=-0.8250,
                                     bend=111.00e3, cam=12.034e-6, jon=27.59e3, won=1.4389),
                   'kernel': dict(k=1.4999e12, p=1228.0e3, fs=1166.9e3, fk=61.13e3,
                                  crown=0.5199e-6, ed=0.1630e-6, z23=1318.9, kk=3.5027e10,
                                  kc=3.5412e10, share=0.7168, b12=0.2344, b23=-7.2096,
                                  bend=114.04e3, cam=12.559e-6, jon=29.53e3, won=1.4424)}
        for name, pl in planner.items():
            lv = self.sec['levels'][name]
            b, ks = lv['base'], lv['kiss_stiffness']
            bi = lv['bending_influence']['per_kn_per_chock']['zone_i_units']
            got = dict(k=lv['feedback_stiffness_per_width_pa'], p=b['screw_load_n'],
                       fs=b['strip_force_n'], fk=b['kiss_force_n'], crown=b['crown_25_mm_m'],
                       ed=b['edge_drop_m'], z23=b['zone_readings'][23]['i_units'],
                       kk=ks['kiss_stiffness_mean_gauge_n_m'],
                       kc=ks['kiss_stiffness_centre_gauge_n_m'],
                       share=ks['load_share_to_strip'], b12=bi[12], b23=bi[23])
            for key, v in got.items():
                self.assertLess(abs(v / pl[key] - 1), 0.03, f'{name} {key}: {v} vs {pl[key]}')
            self.assertAlmostEqual(b['kiss_share_of_screw_load'], pl['fk'] / pl['p'], delta=0.001)
            self.assertAlmostEqual(b['kiss_length_per_side_m'], 0.13, places=9)
            bf = lv['bending_for_flat_low_order']
            self.assertEqual(bf['status'], 'FOUND')
            self.assertEqual(bf['range_source'], 'mill_limits')
            self.assertAlmostEqual(bf['bending_n_per_chock'], pl['bend'], delta=3e3)
            self.assertLessEqual(abs(bf['residual_order2_i_units']),
                                 brs.LOW_ORDER_TOLERANCE_I_UNITS)
            on = lv['kiss_onset']
            for kind, ref in (('added_camber', pl['cam']), ('bending', pl['jon']),
                              ('strip_width', pl['won'])):
                self.assertEqual(on[kind]['status'], 'FOUND')
                self.assertEqual(on[kind]['rolls_touch'], 'below')
                self.assertLess(abs(on[kind]['value'] / ref - 1), 0.02, f'{name} {kind}')
                self.assertLessEqual(abs(on[kind]['gap_at_value_m']), 1e-9)

    def test_pinned_against_the_committed_artifact(self):
        art = _art('mill-data-demo')['width']['roll_stack']
        mine = json.loads(json.dumps(self.sec))
        for d in (art, mine):
            d['numerics'].pop('full_solves', None)
        self.assertIsNone(first_difference(art, mine, rel_tol=1e-6, abs_tol=1e-12))

    def test_refinement_quick_against_default(self):
        for name in brs.LEVELS:
            d, q = self.sec['levels'][name], self.quick['levels'][name]
            self.assertLess(abs(q['base']['kiss_force_n'] / d['base']['kiss_force_n'] - 1), 0.03)
            self.assertLess(abs(q['bending_for_flat_low_order']['bending_n_per_chock']
                                - d['bending_for_flat_low_order']['bending_n_per_chock']), 1e3)
        self.assertEqual(self.quick['numerics']['slices'], 25)

    def test_budget(self):
        # planner: 5.9 s default, 0.6 s quick (record: the limits were 30 s and 6 s); the guard
        # is a ratio to a reference workload (tests/run_time.py)
        run_time.check(self, 'roll stack section, default numerics', self.seconds)
        run_time.check(self, 'roll stack section, quick numerics', self.quick_seconds)

    def test_sentences_plain(self):
        for s in brs.sentences(self.sec):
            self.assertIsNone(BAD_TOKENS.search(s), s)
            for word in FORBIDDEN:
                self.assertNotIn(word, s.lower())

    def test_frames_one_conversion(self):
        # L7: whole-mill forces; with a housing reaction the screw load is strip force + kiss
        # force + 2*J (J = 0 here)
        b = self.sec['levels']['pointwise']['base']
        self.assertAlmostEqual(b['screw_load_n'], b['strip_force_n'] + b['kiss_force_n'],
                               delta=1e-6 * b['screw_load_n'])


class _Stub(brs._Stack):
    """A stack whose solve returns crafted states (for the rare branches)."""

    def __init__(self, real, states):
        self.__dict__.update(real.__dict__)
        self.queue = list(states)

    def solve(self, *a, **k):
        self.solves += 1
        st = self.queue.pop(0) if len(self.queue) > 1 else self.queue[0]
        self.statuses.append(st['status'])
        return st


def _hand_stack(numerics=QUICK, **over):
    case, w, sp, steady, wc, bite = _inputs({'numerics': dict(numerics), **over})
    rsi = w['roll_stack']
    geom, _ = brs._geometry(case, w, rsi)
    p = case['pass']
    law = rs.StripLaw(p['width_m'], p['exit_thickness_m'], p['entry_thickness_m'],
                      bite.separating_force_n / p['width_m'], sp['strip_stiffness_per_width_pa'],
                      0.0, sp['bite_half_length_m'])
    zs, gs, c0 = steady['z_m'], steady['healthy_radius_growth_m'], steady['strip_centre_m']
    work = brs._sum_fns([brs._camber_fn(rsi['work_roll_ground_camber'], 0.75, w),
                         lambda x: 0.5 * (brs._interp(zs, gs, c0 + x)
                                          + brs._interp(zs, gs, c0 - x))])
    st = brs._Stack(geom, law, rs.StackNumerics(**numerics), work, None, 0.0,
                    case['stand']['housing_stiffness_n_m'], sp['xi'], brs._zone_edges_x(case, w))
    k = brs._levels_k(sp, wc)['pointwise'][0]
    return st, k, p['exit_thickness_m']


class StatusTests(unittest.TestCase):
    """Every status of the kiss stiffness (2), the bending search (4) and the onsets (5); each
    with its own sentence and none with n/a, None or null (L2, L3)."""

    @classmethod
    def setUpClass(cls):
        cls.st, cls.k, cls.h = _hand_stack()
        cls.base = cls.st.solve(cls.k, held=('centre_gauge', cls.h))

    def keep(self, d):
        self.assertIn('sentence', d)
        self.assertIsNone(BAD_TOKENS.search(d['sentence']), d['sentence'])
        for word in FORBIDDEN:
            self.assertNotIn(word, d['sentence'].lower())
        return d

    def crafted(self, **kw):
        s = copy.deepcopy(self.base)
        s.update(kw)
        return s

    def test_kiss_stiffness_statuses(self):
        ks = self.keep(brs.kiss_stiffness(self.st, self.k, self.base, self.h))
        self.assertIn(ks['status'], ('COMPUTED', 'KISS_SET_CHANGED_WITHIN_STEP'))
        # open gap: a cambered work roll keeps the rolls apart; zero is a number, not null
        st, k, h = _hand_stack(work_roll_ground_camber={'form': 'parabolic',
                                                        'radius_amplitude_m': 60e-6})
        b = st.solve(k, held=('centre_gauge', h))
        ks = self.keep(brs.kiss_stiffness(st, k, b, h))
        self.assertEqual(ks['status'], 'OPEN_GAP')
        self.assertEqual(ks['kiss_stiffness_mean_gauge_n_m'], 0.0)
        # the kiss length changes within the step (crafted second state)
        kiss = list(self.base['contact']['kiss'])
        kiss[kiss.index(True)] = False
        up = self.crafted(contact={'wr_bur': self.base['contact']['wr_bur'], 'kiss': kiss},
                          screw_load_n=1.01 * self.base['screw_load_n'],
                          mean_gauge_m=self.base['mean_gauge_m'] - 1e-9,
                          centre_gauge_m=self.base['centre_gauge_m'] - 1e-9,
                          kiss_force_n=self.base['kiss_force_n'] + 100.0)
        ks = self.keep(brs.kiss_stiffness(_Stub(self.st, [up]), self.k, self.base, self.h))
        self.assertEqual(ks['status'], 'KISS_SET_CHANGED_WITHIN_STEP')
        self.assertAlmostEqual(ks['kiss_stiffness_mean_gauge_n_m'], 1e11, delta=1e6)
        # no gauge change (L1): no stiffness formed from it
        same = self.crafted(screw_load_n=1.01 * self.base['screw_load_n'],
                            kiss_force_n=self.base['kiss_force_n'] + 1.0)
        ks = self.keep(brs.kiss_stiffness(_Stub(self.st, [same]), self.k, self.base, self.h))
        self.assertEqual(ks['status'], 'NOT_DEFINED_NO_GAUGE_CHANGE')
        self.assertIsNone(ks['kiss_stiffness_mean_gauge_n_m'])
        # the step state does not converge; the base does not converge
        bad = self.crafted(status='ACTIVE_SET_CYCLING')
        ks = self.keep(brs.kiss_stiffness(_Stub(self.st, [bad]), self.k, self.base, self.h))
        self.assertEqual(ks['status'], 'NOT_CONVERGED')
        ks = self.keep(brs.kiss_stiffness(self.st, self.k, bad, self.h))
        self.assertEqual(ks['status'], 'NOT_EVALUATED_BASE_NOT_CONVERGED')

    def test_bending_influence_identity_and_statuses(self):
        held = ('screw_load', self.base['screw_load_n'])
        ch = brs._state_change(self.base, self.base, self.st)       # L8 identity
        self.assertTrue(all(v == 0.0 for v in ch['slice_i_units']))
        self.assertTrue(all(v == 0.0 for v in ch['zone_i_units'] if v is not None))
        self.assertEqual((ch['crown_25_mm_m'], ch['kiss_force_n']), (0.0, 0.0))
        z = self.keep(brs.bending_influence(self.st, self.k, self.base, held, step_n=0.0))
        self.assertEqual(z['status'], 'ZERO_STEP')
        pk = z['per_kn_per_chock']
        self.assertTrue(all(v == 0.0 for v in pk['slice_i_units'] + pk['low_order_i_units']))
        self.assertEqual(pk['kiss_force_n'], 0.0)
        bi = self.keep(brs.bending_influence(self.st, self.k, self.base, held))
        self.assertIn(bi['status'], ('COMPUTED', 'KISS_SET_CHANGED_WITHIN_STEP'))
        # positive bending opens the barrel ends: less kiss force (L7 sign)
        self.assertLess(bi['per_kn_per_chock']['kiss_force_n'], 0.0)
        bad = self.crafted(status='SINGULAR_SYSTEM')
        bi = self.keep(brs.bending_influence(_Stub(self.st, [bad]), self.k, self.base, held))
        self.assertEqual(bi['status'], 'NOT_CONVERGED')

    def test_bending_search_statuses(self):
        held = ('screw_load', self.base['screw_load_n'])
        f = self.keep(brs.bending_for_flat(self.st, self.k, self.base, held, (-250e3, 400e3),
                                           'mill_limits'))
        self.assertEqual(f['status'], 'FOUND')
        j = f['bending_n_per_chock']
        # bracket check (L3): the root outside the range gives a status, never a value
        f = self.keep(brs.bending_for_flat(self.st, self.k, self.base, held, (-50e3, 50e3),
                                           'mill_limits'))
        self.assertEqual((f['status'], f['bending_n_per_chock']),
                         ('BEYOND_MAXIMUM_BENDING', None))
        f = self.keep(brs.bending_for_flat(self.st, self.k, self.base, held,
                                           (j + 20e3, j + 200e3), 'mill_limits'))
        self.assertEqual((f['status'], f['bending_n_per_chock']),
                         ('BEYOND_MINIMUM_BENDING', None))

        class Flat(_Stub):
            def c2(self, state):
                return 1.0
        f = self.keep(brs.bending_for_flat(Flat(self.st, [self.base]), self.k, self.base, held,
                                           (-1e3, 1e3), 'mill_limits'))
        self.assertEqual(f['status'], 'NOT_FOUND_IN_RANGE')

        class Slow(_Stub):
            def c2(self, state):
                return state['bending_n_per_chock'] ** 3

            def solve(self, *a, **k):
                s = dict(self.queue[0], bending_n_per_chock=k['bend'])
                self.statuses.append(s['status'])
                return s
        f = self.keep(brs.bending_for_flat(Slow(self.st, [self.base]), self.k, self.base, held,
                                           (-1e5, 3e5), 'mill_limits'))
        self.assertEqual(f['status'], 'NOT_CONVERGED')
        self.assertEqual(f['evaluations'], brs.SEARCH_MAX_EVALUATIONS)
        bad = self.crafted(status='NOT_CONVERGED_ITERATION_LIMIT')
        f = self.keep(brs.bending_for_flat(_Stub(self.st, [bad]), self.k, self.base, held,
                                           (-1e3, 1e3), 'mill_limits'))
        self.assertEqual(f['status'], 'NOT_CONVERGED')
        f = self.keep(brs.bending_for_flat(self.st, self.k, bad, held, (-1e3, 1e3),
                                           'mill_limits'))
        self.assertEqual(f['status'], 'NOT_EVALUATED_BASE_NOT_CONVERGED')

    def test_onset_statuses(self):
        on = brs.kiss_onset(self.st, self.k, self.h, (-50e3, -10e3), 1.5, 1.5)
        self.assertEqual(on['bending']['status'], 'ROLLS_TOUCH_THROUGHOUT_RANGE')
        self.assertIsNone(on['bending']['value'])
        self.assertEqual(on['added_camber']['status'], 'FOUND')
        # quick numerics: the widest strip searched is 1.5 - 4 x 0.02 = 1.42 m, below the onset
        # width of about 1.44 m, so the rolls touch over the whole width range
        self.assertEqual(on['strip_width']['range'][1], 1.5 - 4 * 0.02)
        self.assertEqual(on['strip_width']['status'], 'ROLLS_TOUCH_THROUGHOUT_RANGE')
        for k in brs.ONSET_KINDS:
            self.keep(on[k])
        on = brs.kiss_onset(self.st, self.k, self.h, (100e3, 400e3), 1.5, 1.5)
        self.assertEqual(self.keep(on['bending'])['status'], 'GAP_OPEN_THROUGHOUT_RANGE')
        # an empty width range (barrels shorter than the strip's half) and a failed solve
        r = brs._onset_search('strip_width', lambda b: (1.0, None), 1.0, 0.9, 1e-4, 'm',
                              'strip width')
        self.assertEqual(self.keep(r)['status'], 'NOT_EVALUATED_RANGE_EMPTY')
        bad = self.crafted(status='ACTIVE_SET_CYCLING')
        r = brs._onset_search('bending', lambda j: (None, bad), -1e3, 1e3, 1.0, 'N per chock',
                              'bending per chock')
        self.assertEqual(self.keep(r)['status'], 'NOT_CONVERGED')
        r = brs._onset_search('bending', lambda j: (j ** 3 + 1.0, None), -1e3, 1e3, 1e-30,
                              'N per chock', 'bending per chock')
        self.assertIn(self.keep(r)['status'], ('FOUND', 'NOT_CONVERGED'))
        on = brs.kiss_onset(_Stub(self.st, [bad]), self.k, self.h, (-1e3, 1e3), 1.5, 1.5)
        for k in brs.ONSET_KINDS:
            self.assertEqual(self.keep(on[k])['status'], 'NOT_EVALUATED_BASE_NOT_CONVERGED')


class SectionCasesTests(unittest.TestCase):
    def test_kernel_not_defined_with_supplied_shape_inputs(self):
        sec = _section({'numerics': dict(QUICK)}, kernel=False)
        self.assertEqual(sec['levels']['kernel']['status'], 'NOT_DEFINED')
        self.assertIn('supplied shape inputs', sec['levels']['kernel']['reason'])
        self.assertEqual(sec['levels']['pointwise']['status'], 'COMPUTED')

    def test_not_assessable_off_centre_and_without_bite(self):
        case, w, sp, steady, wc, bite = _inputs({'numerics': dict(QUICK)})
        w2 = dict(w, strip_centre_m=0.8)
        # SPEC23 package 7: the section takes an off-centre strip (full-length model, tested in
        # tests/test_band_roll_stack_full.py); the half model alone (the loop's tangent check)
        # still needs the strip on the mill centre
        ctx, why = brs._setup(case, w2, sp, steady, bite)
        self.assertIsNone(ctx)
        self.assertEqual(why['status'], 'NOT_ASSESSABLE')
        self.assertIn('strip on the mill centre', why['reason'])
        self.assertEqual(brs.resolve_bending(case, w2, sp, steady, wc, bite, 1e3)['status'],
                         'NOT_AVAILABLE')
        sec = brs.section(case, w, sp, steady, wc, None)
        self.assertEqual(sec['status'], 'NOT_ASSESSABLE')
        self.assertIn('needs the case-pass bite force', sec['reason'])
        sec = brs.section(case, w, sp, None, wc, bite)
        self.assertIn('include_thermal_camber needs', sec['reason'])
        self.assertEqual(bw.roll_stack_section(case, dict(w, roll_stack=None), sp, steady, wc,
                                               bite)['status'], 'NOT_SUPPLIED')

    def test_failure_is_the_sections_own_status(self):
        case, w, sp, steady, wc, bite = _inputs({'numerics': dict(QUICK)})
        sec = bw.roll_stack_section(case, w, dict(sp, strip_stiffness_per_width_pa=-1.0),
                                    steady, wc, bite)
        self.assertEqual(sec['status'], 'FAILED')
        self.assertIn('roll_stack', sec['error'])

    def test_held_quantity_from_the_foil_gauge_section(self):
        case, w, sp, steady, wc, bite = _inputs({'numerics': dict(QUICK)})
        case = dict(case, foil_gauge_control={'gap_mode': 'position'})
        sec = brs.section(case, w, sp, steady, wc, bite)
        self.assertEqual(sec['held_when_actuator_moves']['value'], 'screw_position')
        self.assertIn('"position"', sec['held_when_actuator_moves']['source'])
        bf = sec['levels']['pointwise']['bending_for_flat_low_order']
        self.assertEqual(bf['held'], 'screw_position')
        self.assertEqual(bf['status'], 'FOUND')
        # entered value wins
        sec = _section({'numerics': dict(QUICK), 'held_when_actuator_moves': 'centre_gauge'})
        self.assertEqual(sec['held_when_actuator_moves'], {'value': 'centre_gauge',
                                                           'source': 'entered'})

    def test_default_bending_range_without_mill_limits(self):
        sec = _section({'numerics': dict(QUICK)}, lambda raw: raw.pop('mill_limits'))
        bf = sec['levels']['kernel']['bending_for_flat_low_order']
        self.assertEqual((bf['range_source'], bf['range_n_per_chock']),
                         ('default_search_range', [-500e3, 500e3]))
        self.assertIn(brs.FLAG_RANGE_DEFAULT, sec['flags'])

    def test_crown_rows_with_a_supplied_gap_crown(self):
        case, w, sp, steady, wc, bite = _inputs(
            {'numerics': dict(QUICK)},
            lambda raw: raw['width_model'].update(gap_crown_m=2e-6, entry_crown_m=1e-6,
                                                  heredity_coefficient=0.9))
        sec = brs.section(case, w, sp, steady, wc, bite)
        crown = bw._crown(case, w, steady['healthy_thermal_crown_m'])
        before = copy.deepcopy(crown)
        crown.update(brs.crown_rows(sec, crown, case, w))
        for k in before:
            self.assertEqual(crown[k], before[k])       # heredity, classification unchanged
        for name in brs.LEVELS:
            g = crown['gap_crown_from_roll_stack']['levels'][name]
            self.assertFalse(g['used'])
            self.assertAlmostEqual(
                g['difference_to_supplied_m'],
                g['crown_25_mm_m'] - (2e-6 - 2 * steady['healthy_thermal_crown_m']), places=15)
            h = crown['heredity_with_roll_stack']['levels'][name]
            self.assertEqual(h['status'], 'EVALUATED')
            self.assertEqual(h['gap_crown_used_m'], g['crown_25_mm_m'])

    def test_flag_sentences_and_register(self):
        from physicroll.limitations import FLAG_REGISTER
        for f in brs.TOP_FLAGS + rs.FLAGS:
            self.assertIn(f, FLAGS)
            self.assertIn(f, FLAG_REGISTER)
            for word in FORBIDDEN:
                self.assertNotIn(word, FLAGS[f][0].lower())


class EngineTests(unittest.TestCase):
    """One coarse diagnose of the mill-data scenario with the stack (quick numerics) and one
    without it (coarse thermal numerics, no schedule)."""

    @classmethod
    def setUpClass(cls):
        raw = _raw()
        raw['width_model']['numerics'] = dict(COARSE)
        raw['width_model']['roll_stack']['numerics'] = dict(QUICK)
        raw['schedule'] = []
        cls.case = raw
        with Reference('diagnose with the roll stack, quick numerics') as ref:
            cls.on = diagnose(raw)
        cls.seconds = ref.record()
        off = copy.deepcopy(raw)
        del off['width_model']['roll_stack']
        cls.off = diagnose(off)

    def test_section_and_couplings_present(self):
        sec = self.on['width']['roll_stack']
        self.assertEqual(sec['status'], rs.STATUS)
        for f in (brs.FLAG_COMPUTED, brs.FLAG_KISS):
            self.assertIn(f, self.on['flags'])
        fr = self.on['foil_regime']
        self.assertEqual(fr['kiss_onset_basis'], brs.KISS_ONSET_BASIS)
        self.assertEqual(set(fr['roll_kiss']['levels']), set(brs.LEVELS))
        # the general implication and the case's kiss block read together (no percentage in
        # the general sentence; the case's shares in the block)
        imp = fr['implications'][0]
        self.assertIn('limit of a long, hard kiss', imp)
        self.assertIn('P3-MAS83 Fig. 18 [FT]', imp)
        self.assertNotIn('%', imp)
        for name in brs.LEVELS:
            share = sec['levels'][name]['kiss_stiffness']['load_share_to_strip']
            text = fr['roll_kiss']['levels'][name]['load_step_to_strip_sentence']
            self.assertIn(f'{100 * share:.3g} %', text)
            self.assertIsNone(BAD_TOKENS.search(text))
        self.assertIn('2 to 3.5 %', fr['roll_kiss']['transfer_sentence'])
        crown = self.on['width']['shape']['crown']
        self.assertEqual(crown['gap_crown_from_roll_stack']['status'], 'COMPUTED')
        # record: the limit was 3 x 15 s; a ratio to a reference workload (tests/run_time.py)
        run_time.check(self, 'diagnose with the roll stack, quick numerics', self.seconds)

    def test_mill_limit_rows_per_level(self):
        mls = self.on['mill_limits']
        row = [c for c in mls['case_wide']['checks']
               if c['quantity'] == 'bending_force_n_per_chock'][0]
        self.assertEqual(set(row['levels']), set(brs.LEVELS))
        self.assertEqual(row['status'], ml.WITHIN)
        for lv in row['levels'].values():
            self.assertEqual(lv['status'], ml.WITHIN)
            self.assertGreater(lv['margin'], 0.0)
        sl = mls['passes'][0]['checks'][-1]
        self.assertEqual(sl['quantity'], 'screw_load_from_roll_stack_n')
        self.assertEqual(set(sl['levels']), set(brs.LEVELS))
        for s in ml.all_sentences(mls):
            self.assertIsNone(BAD_TOKENS.search(s), s)
        off = [c for c in self.off['mill_limits']['case_wide']['checks']
               if c['quantity'] == 'bending_force_n_per_chock'][0]
        self.assertEqual(off['status'], ml.NO_MODEL)

    def test_without_the_key_everything_else_equal(self):
        on, off = copy.deepcopy(self.on), copy.deepcopy(self.off)
        self.assertEqual(off['width']['roll_stack']['status'], 'NOT_SUPPLIED')
        self.assertEqual(off['foil_regime']['roll_kiss']['status'], 'NOT_SUPPLIED')
        self.assertEqual(off['foil_regime']['kiss_onset_basis'], brs.KISS_ONSET_BASIS)
        for r in (on, off):
            r.pop('inputs')
            r['width'].pop('roll_stack')
            for k in ('gap_crown_from_roll_stack', 'heredity_with_roll_stack'):
                r['width']['shape']['crown'].pop(k)
            r['foil_regime'].pop('roll_kiss')
            r['mill_limits']['case_wide']['checks'] = [
                c for c in r['mill_limits']['case_wide']['checks']
                if c['quantity'] != 'bending_force_n_per_chock']
            r['mill_limits']['passes'][0]['checks'] = [
                c for c in r['mill_limits']['passes'][0]['checks']
                if c['quantity'] != 'screw_load_from_roll_stack_n']
            r['flags'] = [f for f in r['flags'] if f not in brs.TOP_FLAGS]
            for key in ('levers', 'gauge_control'):    # SPEC23 package 4: the note points to
                r[key].pop('foil_regime_note')         # the stack's load-step share
        self.assertIsNone(first_difference(off, on, rel_tol=0.0, abs_tol=0.0))
        hyp = [(h['id'], h['score'], h['standing'], h['rank']) for h in self.on['hypotheses']]
        self.assertEqual(hyp, [(h['id'], h['score'], h['standing'], h['rank'])
                               for h in self.off['hypotheses']])
        self.assertEqual(self.on['leading_hypotheses'], self.off['leading_hypotheses'])

    def test_report_renders_both_levels_without_nan(self):
        html = render_band_report(self.on)
        self.assertIn('What the rolls do', html)
        self.assertIn('pointwise level (published form)', html)
        self.assertIn('kernel level (second estimate)', html)
        self.assertIsNone(re.search(r'\bnan\b|\binf\b', html, re.IGNORECASE))
        self.assertNotIn('What the rolls do', render_band_report(self.off))


class DemoArtifactTests(unittest.TestCase):
    def test_foil_case_without_the_stack(self):
        fr = _art('battery-foil-demo')['foil_regime']
        self.assertEqual(fr['kiss_onset_basis'], brs.KISS_ONSET_BASIS)
        self.assertEqual(fr['roll_kiss']['status'], 'NOT_SUPPLIED')
        self.assertTrue(fr['implications'][0].startswith('Trade sources state that in closed '
                                                         'gap the load is no longer'))
        self.assertNotIn('only bends the rolls and changes flatness; the gauge',
                         ' '.join(fr['implications']))
        self.assertEqual(_art('battery-foil-demo')['width']['roll_stack']['status'],
                         'NOT_SUPPLIED')


if __name__ == '__main__':
    unittest.main()
