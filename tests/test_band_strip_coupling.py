"""Strip coupling in full (SPEC23 package 6): the entry profile and entry flatness in the roll
stack (crown heredity out of the model), the entry-tension term of the pointwise feedback (a
third level), the lateral-flow filter in the engine (``width.shape.lateral_flow``) and the span
check of the width coupling. Function level on the mill-data demo pass (its committed thermal
state, width coupling and bite), the committed artifacts, and the report forms."""
import copy
import json
import math
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

from physicroll import band_roll_stack as brs
from physicroll import band_width as bw
from physicroll import roll_stack as rs
from physicroll import strip_shape as ss
from physicroll.band_diagnosis import validate_case
from physicroll.band_plain import FLAGS, FORBIDDEN
from physicroll.band_report import render_band_report
from physicroll.limitations import FLAG_REGISTER
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = before_a12.path('mill_data')
BAD_TOKENS = re.compile(r'\bNone\b|\bnull\b|n/a')
NEW_FLAGS = (brs.FLAG_ENTRY_KERNEL, brs.FLAG_ENTRY_TENSION, bw.LF_FLAG, bw.WC_FLAG_SPAN)
# planner, p3a/heredity.py (uniform 20 mm slices, crown centre minus the last strip slice,
# h/H taken as the reference 30/50): none, kernel, pointwise
PLANNER_ETA = {'none': 0.6258, 'kernel': 0.9837, 'pointwise': 0.9983}


def _raw():
    return json.loads(SCEN.read_text(encoding='utf-8'))


def _art(name):
    if name in ('battery-foil-demo', 'mill-data-demo'):     # the pass these numbers are of
        return before_a12.result(name)
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


MILL = _art('mill-data-demo')


def _inputs(rs_override=None, numerics=None):
    raw = _raw()
    if rs_override is not None:
        raw['width_model']['roll_stack'].update(rs_override)
    if numerics is not None:
        raw['width_model']['roll_stack']['numerics'] = numerics
    case = validate_case(raw)
    bite = SimpleNamespace(**MILL['bite'])
    w = case['width_model']
    sp = bw.shape_params(case, bite, w)
    return case, w, sp, bite


def _stack(rs_override=None, numerics=None):
    case, w, sp, bite = _inputs(rs_override, numerics)
    ctx, why = brs._setup(case, w, sp, MILL['width']['thermal_steady'], bite)
    assert ctx is not None, why
    return case, w, sp, ctx


def _level_k(name):
    return MILL['width']['roll_stack']['levels'][name]['feedback_stiffness_per_width_pa']


def _block(ctx, case, w, k_fb, k_e=0.0, name='pointwise'):
    stack, h = ctx['stack'], case['pass']['exit_thickness_m']
    base = stack.solve(k_fb, held=('centre_gauge', h))
    return brs.entry_profile_block(stack, k_fb, k_e, base, ctx['entry'], case, w, name), base


# ============================================================================= validation
class ValidationTests(unittest.TestCase):
    def bad(self, change, text, where='roll_stack'):
        raw = _raw()
        change(raw['width_model'][where] if where else raw['width_model'])
        with self.assertRaises(ValueError) as cm:
            validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_messages_name_the_key(self):
        p = 'width_model.roll_stack.'
        self.bad(lambda r: r.update(entry_profile={'form': 'parabolic', 'crown_m': 11e-6}),
                 p + 'entry_profile.crown_m must be <= 1e-05')
        self.bad(lambda r: r.update(entry_profile={'form': 'wedge'}), p + 'entry_profile must')
        self.bad(lambda r: r.update(entry_profile={'form': 'from_entry_crown'}),
                 'needs width_model.entry_crown_m')
        self.bad(lambda r: r.update(entry_profile={'form': 'profile', 'x_m': [0.0, 0.7],
                                                   'thickness_deviation_m': [0.0, 0.0]}),
                 p + 'entry_profile.x_m must be 2 to 200')
        self.bad(lambda r: r.update(entry_profile={'form': 'profile', 'x_m': [0.0, 0.5],
                                                   'thickness_deviation_m': [0.0]}),
                 'one value per position')
        self.bad(lambda r: r.update(entry_flatness_i_units={'x_m': [0.0], 'i_units': [1.0]}),
                 p + 'entry_flatness_i_units.x_m')
        self.bad(lambda r: r.update(include_entry_tension_feedback='yes'),
                 p + 'include_entry_tension_feedback must be true or false')
        self.bad(lambda w: w.update(lateral_flow={'beta': 0.0, 'provenance': 'x'}),
                 'width_model.lateral_flow.beta must be in (0, 1]', where=None)
        self.bad(lambda w: w.update(lateral_flow={'beta': 1.5, 'provenance': 'x'}),
                 'width_model.lateral_flow.beta must be in (0, 1]', where=None)
        self.bad(lambda w: w.update(lateral_flow={'beta': 0.05}), 'missing keys', where=None)
        self.bad(lambda w: w.update(lateral_flow={'beta': 0.05, 'provenance': ' '}),
                 'width_model.lateral_flow.provenance', where=None)

    def test_defaults_and_from_entry_crown(self):
        raw = _raw()
        for k in ('entry_profile', 'entry_flatness_i_units', 'include_entry_tension_feedback'):
            raw['width_model']['roll_stack'].pop(k)
        raw['width_model'].pop('lateral_flow')
        w = validate_case(raw)['width_model']
        self.assertEqual((w['roll_stack']['entry_profile'], w['roll_stack']['entry_flatness_i_units'],
                          w['roll_stack']['include_entry_tension_feedback'], w['lateral_flow']),
                         (None, None, False, None))
        raw = _raw()
        raw['width_model']['entry_crown_m'] = 1e-6
        raw['width_model']['roll_stack']['entry_profile'] = {'form': 'from_entry_crown'}
        case = validate_case(raw)
        dev, _ = brs._entry_fns(case['width_model']['roll_stack'], case['width_model'], 1.2)
        self.assertAlmostEqual(dev(0.0) - dev(0.6), 1e-6, delta=1e-18)


# ============================================================================= A: entry profile
class EntryProfileTests(unittest.TestCase):
    """Default numerics (the demo's layout), function level."""

    @classmethod
    def setUpClass(cls):
        cls.case, cls.w, cls.sp, cls.ctx = _stack()
        cls.eta = {}
        for name, k in (('none', 0.0), ('kernel', _level_k('kernel')),
                        ('pointwise', _level_k('pointwise'))):
            cls.eta[name] = _block(cls.ctx, cls.case, cls.w, k, name=name)[0]

    def test_heredity_rises_toward_one_with_the_feedback(self):
        e = [self.eta[n]['effective_heredity_coefficient'] for n in ('none', 'kernel',
                                                                    'pointwise')]
        self.assertTrue(0.0 < e[0] < e[1] < e[2] < 1.0, e)
        for n in ('none', 'kernel', 'pointwise'):
            self.assertEqual(self.eta[n]['status'], 'COMPUTED')

    def test_planner_values(self):
        # pinned: the implementation (25 mm from the edge, default layout, h_bar/H_bar of the
        # state in the strip row as package 2 builds it)
        pins = {'none': 0.6582172503, 'kernel': 0.9719204632, 'pointwise': 0.9911204493}
        for n, v in pins.items():
            self.assertAlmostEqual(self.eta[n]['effective_heredity_coefficient'], v, delta=1e-6)
        # the feedback levels within 2 % of the planner at 25 mm
        for n in ('kernel', 'pointwise'):
            got = self.eta[n]['effective_heredity_coefficient']
            self.assertLess(abs(got / PLANNER_ETA[n] - 1.0), 0.02)

    def test_planner_measure_reproduced_without_feedback(self):
        # the planner's measure: uniform 20 mm slices, centre minus the last strip slice
        case, w, sp, ctx = _stack(numerics={'body_slice_m': 0.02, 'edge_zone_m': 0.06,
                                            'edge_slice_m': 0.02, 'overhang_slice_m': 0.02})
        stack, h = ctx['stack'], 30e-6
        base = stack.solve(0.0, held=('centre_gauge', h))
        st = stack.solve(0.0, held=('centre_gauge', h), entry_deviation=ctx['entry'][0])
        idx = [i for i, f in enumerate(base['strip']) if f]
        d = ((st['centre_gauge_m'] - st['exit_gauge_m'][idx[-1]])
             - (base['centre_gauge_m'] - base['exit_gauge_m'][idx[-1]]))
        x_last = base['x_m'][idx[-1]]
        prop = (30.0 / 50.0) * 1e-6 * (x_last / 0.6) ** 2
        self.assertAlmostEqual(d / prop, PLANNER_ETA['none'], delta=1e-4)

    def test_identity_flat_entry(self):
        # a uniform entry deviation and no entry flatness give exactly the base state (L8)
        case, w, sp, ctx = _stack({'entry_profile': {'form': 'profile', 'x_m': [0.0, 0.6],
                                                     'thickness_deviation_m': [3e-7, 3e-7]}})
        blk, base = _block(ctx, case, w, _level_k('pointwise'))
        self.assertEqual(blk['status'], 'NO_ENTRY_CROWN')
        self.assertEqual(blk['entry_crown_25_mm_m'], 0.0)
        for k, v in blk['change'].items():
            vals = v if isinstance(v, list) else [v]
            self.assertTrue(all(x == 0.0 for x in vals if x is not None), k)
        self.assertIsNone(blk['effective_heredity_coefficient'])
        self.assertNotIn('flatness', blk['sentence'])

    def test_no_entry_crown_with_flatness_only(self):
        case, w, sp, ctx = _stack({'entry_profile': None,
                                   'entry_flatness_i_units': {'x_m': [0.0, 0.6],
                                                              'i_units': [0.0, 20.0]}},
                                  numerics={'body_slice_m': 0.04, 'edge_zone_m': 0.06,
                                            'edge_slice_m': 0.02, 'overhang_slice_m': 0.02})
        k_e = brs._entry_strain_k(sp, 'pointwise')
        blk, _ = _block(ctx, case, w, _level_k('pointwise'), k_e)
        self.assertEqual(blk['status'], 'NO_ENTRY_CROWN')
        self.assertIsNone(blk['effective_heredity_coefficient'])
        self.assertIn('with its flatness the exit crown changes by', blk['sentence'])
        self.assertEqual(blk['entry_flatness_stiffness_per_width_pa'], k_e)

    def test_nearly_linear_in_the_entry_crown_and_the_heredity_law(self):
        # twice the crown, nearly the same coefficient (the strip row's h_bar/H_bar moves with
        # the mean gauge, so it is not exactly linear); and the heredity law of the existing
        # chain with the stack's coefficient and the gap crown it implies gives the stack's
        # crown (one frame: entry crown at 25 mm, exit crown at 25 mm, h/H)
        case, w, sp, ctx = _stack({'entry_profile': {'form': 'parabolic', 'crown_m': 2e-6}})
        k = _level_k('kernel')
        blk2, base = _block(ctx, case, w, k, name='kernel')
        blk1 = self.eta['kernel']
        self.assertAlmostEqual(blk2['effective_heredity_coefficient'],
                               blk1['effective_heredity_coefficient'], delta=1e-2)
        eta = blk2['effective_heredity_coefficient']
        c_flat = rs.crown_m(base)
        her = ss.crown_heredity(c_flat / (1.0 - eta), blk2['entry_crown_25_mm_m'], 50e-6, 30e-6,
                                eta)
        self.assertAlmostEqual(her['exit_crown_m'], rs.crown_m(base) + blk2['exit_crown_change_m'],
                               delta=1e-15)
        self.assertAlmostEqual(her['proportional_crown_m'], blk2['proportional_crown_m'],
                               delta=1e-18)

    def test_entry_flatness_force_on_a_rigid_beam_stack(self):
        # K = 0, rigid beams: the strip row's force change at the gauge reached is N_x'*E*e_in
        geo = rs.StackGeometry(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, 210e9, 0.3)
        law = rs.StripLaw(1.2, 30e-6, 50e-6, 9.586e5, 7.3888e10, 3.249e10, 1.1921e-3)
        nm = rs.StackNumerics(0.04, 0.06, 0.02, 0.02)
        k_e = self.sp['exit_tension_force_sensitivity_per_width_m'] * 70e9
        strain = {'x_m': [0.0, 0.3, 0.6], 'entry_strain': [0.0, 1e-4, -2e-4]}
        a = rs.solve_stack(geo, law, numerics=nm, rigid_beams=True)
        b = rs.solve_stack(geo, law, numerics=nm, rigid_beams=True, entry_strain=strain,
                           entry_strain_stiffness_per_width_pa=k_e)
        self.assertEqual(b['status'], 'CONVERGED')
        idx = [i for i, f in enumerate(a['strip']) if f]
        for j, i in enumerate(idx):
            ds = b['strip_line_load_n_m'][j] - a['strip_line_load_n_m'][j]
            dh = b['exit_gauge_m'][i] - a['exit_gauge_m'][i]
            want = k_e * b['entry_strain'][j]
            self.assertAlmostEqual(ds + 7.3888e10 * dh, want, delta=1e-6 * law.force_per_width_n_m)
        self.assertAlmostEqual(math.fsum(v * a['dx_m'][i] for v, i in zip(b['entry_strain'], idx)),
                               0.0, delta=1e-18)
        # the exit I-units carry the entry flatness (lengths multiply, small strains add)
        iu = rs.i_units(b)
        self.assertNotEqual(iu['i_units'], rs.i_units(b, entry_flatness=[0.0] * len(idx))[
            'i_units'])

    def test_solver_identity_without_entry(self):
        geo = rs.StackGeometry(0.27, 0.75, 1.5, 1.5, 2.2, 2.0, 210e9, 0.3)
        law = rs.StripLaw(1.2, 30e-6, 50e-6, 9.586e5, 7.3888e10, 3.249e10, 1.1921e-3)
        nm = rs.StackNumerics(0.04, 0.06, 0.02, 0.02)
        a = rs.solve_stack(geo, law, numerics=nm, feedback_stiffness_per_width_pa=1e12)
        b = rs.solve_stack(geo, law, numerics=nm, feedback_stiffness_per_width_pa=1e12,
                           entry_deviation_m=lambda x: 4e-7,
                           entry_strain={'x_m': [0.0], 'entry_strain': [5e-5]},
                           entry_strain_stiffness_per_width_pa=4.4e8)
        self.assertEqual(json.dumps(a['exit_gauge_m']), json.dumps(b['exit_gauge_m']))
        self.assertEqual(a['kiss_force_n'], b['kiss_force_n'])

    def test_entry_tension_level_and_its_k(self):
        et, why = brs._entry_tension(self.sp)
        self.assertIsNone(why)
        self.assertAlmostEqual(et['feedback_stiffness_per_width_pa'] / 2.4194e13, 1.0,
                               delta=1e-4)
        ks = brs._levels_k(self.sp, MILL['width']['shape']['width_coupling'], True)
        self.assertEqual(list(ks), ['pointwise', 'kernel', brs.LEVEL_ENTRY_TENSION])
        self.assertEqual(list(brs._levels_k(self.sp, MILL['width']['shape']['width_coupling'])),
                         ['pointwise', 'kernel'])
        sp = dict(self.sp, kernel_inputs=None)
        k, reason = brs._levels_k(sp, None, True)[brs.LEVEL_ENTRY_TENSION]
        self.assertIsNone(k)
        self.assertIn('supplied shape inputs carry none', reason)


class EntryStatusTests(unittest.TestCase):
    """Every status of the entry block words its own sentence (L2)."""

    class _Fake:
        def __init__(self, status):
            self.status = status

        def solve(self, *a, **k):
            return {'status': self.status}

    def test_statuses(self):
        case, w, sp, bite = _inputs()
        entry = brs._entry_fns(w['roll_stack'], w, 1.2)
        a = brs.entry_profile_block(self._Fake('X'), 1e12, 0.0, None, entry, case, w, 'kernel')
        self.assertEqual(a['status'], 'NOT_EVALUATED_BASE_NOT_CONVERGED')
        b = brs.entry_profile_block(self._Fake('ACTIVE_SET_CYCLING'), 1e12, 0.0,
                                    {'status': 'CONVERGED'}, entry, case, w, 'kernel')
        self.assertEqual(b['status'], 'NOT_CONVERGED')
        self.assertIn('contact pattern kept switching', b['sentence'])
        for blk in (a, b):
            self.assertIn(blk['status'], brs.HEREDITY_STATUSES)
            self.assertIsNone(BAD_TOKENS.search(blk['sentence']))


# ============================================================================= C: filter
class LateralFlowSectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.w, cls.sp, _ = _inputs()
        cls.lv = MILL['width']['shape']['steady']
        cls.wc = MILL['width']['shape']['width_coupling']
        cls.sec = bw.lateral_flow_section(cls.case, cls.w, cls.lv, cls.sp, cls.wc)

    def test_parameters_from_the_case(self):
        p = self.sec['parameters']
        self.assertAlmostEqual(p['reduction'], 0.4, delta=1e-12)
        self.assertAlmostEqual(p['arc_m'], MILL['bite']['contact_length_m'], delta=1e-15)
        self.assertEqual(p['flow_stress_pa'], 175e6)
        self.assertEqual(p['beta'], 0.05)

    def test_single_cosine_rows(self):
        rows = {r['wavelength_m']: r for r in self.sec['single_cosine_band_ratio']}
        self.assertLess(abs(rows[0.05]['pointwise'] - 0.994), 0.005)
        for lam, f in ((0.30, 0.980), (0.10, 0.848), (0.05, 0.582), (0.02, 0.182)):
            self.assertAlmostEqual(rows[lam]['no_feedback'], f, delta=1e-3)
            self.assertAlmostEqual(rows[lam]['no_feedback'], rows[lam]['filter'], delta=1e-15)
        # implementation pins: the kernel called with xi*F (the planner's estimate scaled the
        # kernel stiffness with F: 0.698 / 0.944 / 0.987 / 0.999)
        for lam, v in ((0.02, 1.0739170815), (0.05, 1.0232604924), (0.10, 1.0070149656),
                       (0.30, 1.0009185540)):
            self.assertAlmostEqual(rows[lam]['kernel'], v, delta=1e-6)

    def test_kernel_with_xi_times_f_falls_faster_than_f(self):
        # K(xi) is affine in xi with a negative intercept (the slip term f_h is not scaled)
        k1 = bw._kernel(self.sp, ss.KERNEL_CLOSURE)['feedback_stiffness_per_width_pa']
        for f in (0.9, 0.5, 0.2):
            kf = bw._kernel(dict(self.sp, xi=f), ss.KERNEL_CLOSURE)[
                'feedback_stiffness_per_width_pa']
            self.assertLess(kf, k1 * f)

    def test_kernel_level_outside_its_range_on_the_demo(self):
        k = self.sec['kernel_level']
        self.assertEqual(k['status'], 'OUTSIDE_THE_KERNELS_RANGE')
        f_c = k['filter_bound']
        ok = bw._kernel(dict(self.sp, xi=f_c * 1.001), ss.KERNEL_CLOSURE)['defined']
        bad = bw._kernel(dict(self.sp, xi=f_c * 0.999), ss.KERNEL_CLOSURE)['defined']
        self.assertTrue(ok)
        self.assertFalse(bad)
        lf = self.sec['parameters']
        self.assertAlmostEqual(ss.lateral_flow_filter(k['wavelength_bound_m'], lf), f_c,
                               delta=1e-9)
        self.assertAlmostEqual(k['wavelength_bound_m'], 0.0112958, delta=1e-6)
        self.assertIn('no component is dropped', k['reason'])

    def test_linear_level_and_zero_strength(self):
        lin = self.sec['linear_feedback']
        self.assertAlmostEqual(lin['unfiltered_peak_i_units'],
                               self.lv['linear_feedback_peak_i_units'], delta=1e-12)
        self.assertAlmostEqual(lin['peak_ratio_to_unfiltered'], 0.99993027, delta=1e-6)
        # zero strength (beta 0, refused by the case, kept for the check): the kernel row
        # equals the kernel level without the filter, and the linear level the unfiltered one
        w0 = dict(self.w, lateral_flow={'beta': 0.0, 'provenance': 'check'})
        z = bw.lateral_flow_section(self.case, w0, self.lv, self.sp, self.wc)
        kl = bw._kernel_level(self.lv, self.sp, bw._kernel(self.sp, ss.KERNEL_CLOSURE)[
            'feedback_stiffness_per_width_pa'])
        self.assertEqual(z['kernel_level']['i_units'], kl['i_units'])
        self.assertEqual(z['kernel_level']['peak_i_units'], kl['peak_i_units'])
        self.assertAlmostEqual(z['linear_feedback']['peak_i_units'],
                               abs(self.lv['linear_feedback_peak_i_units']), delta=1e-9)
        for r in z['single_cosine_band_ratio']:
            for n in ('no_feedback', 'kernel', 'pointwise'):
                self.assertAlmostEqual(r[n], 1.0, delta=1e-12)

    def test_not_supplied_and_not_assessable(self):
        w = dict(self.w, lateral_flow=None)
        self.assertEqual(bw.lateral_flow_section(self.case, w, self.lv, self.sp, self.wc)[
            'status'], 'NOT_SUPPLIED')
        self.assertEqual(bw.lateral_flow_section(self.case, self.w, None, self.sp, self.wc)[
            'status'], 'NOT_ASSESSABLE')
        json.dumps(self.sec, allow_nan=False)
        for s in (self.sec['finding'], self.sec['how_to_read'], self.sec['kernel_level']['reason'],
                  *self.sec['limitations']):
            self.assertIsNone(BAD_TOKENS.search(s), s)


# ============================================================================= D: span check
class SpanCheckTests(unittest.TestCase):
    def test_demo_spans_stand_and_a_short_span_flags(self):
        sp = {'strip_width_m': 1.2}
        ok = bw.span_check(0.31, sp, {'entry_span_length_m': 3.0, 'exit_span_length_m': 3.0})
        self.assertEqual(ok['flags'], [])
        low = [r for r in ok['rows'] if r['wavelength'] == 'low_order_shape'][0]
        self.assertAlmostEqual(low['kappa_l'], 2 * math.pi / 2.4 * 3.0, delta=1e-12)
        self.assertAlmostEqual(low['kappa_l'], 7.85, delta=0.01)
        short = bw.span_check(0.31, sp, {'entry_span_length_m': 3.0, 'exit_span_length_m': 0.5})
        self.assertEqual(short['flags'], [bw.WC_FLAG_SPAN])
        st = {(r['span'], r['wavelength']): r['status'] for r in short['rows']}
        self.assertEqual(st[('exit_span_length_m', 'low_order_shape')],
                         'SHORTER_THAN_DEVELOPMENT_LENGTH')
        self.assertEqual(st[('exit_span_length_m', 'largest_band')], 'HALF_INFINITE_SPAN_STANDS')
        self.assertIn('not built', short['sentence'])
        nob = bw.span_check(None, sp, {'entry_span_length_m': 3.0, 'exit_span_length_m': 3.0})
        self.assertEqual({r['status'] for r in nob['rows'] if r['wavelength'] == 'largest_band'},
                         {'NO_BAND'})
        for s in (ok, short, nob):
            self.assertIsNone(BAD_TOKENS.search(s['sentence']))

    def test_width_coupling_flags_a_short_span(self):
        case, w, sp, _ = _inputs()
        wc = bw.width_coupling_section(MILL['width']['shape']['steady'], sp, w,
                                       {'entry_span_length_m': 0.4, 'exit_span_length_m': 3.0})
        self.assertIn(bw.WC_FLAG_SPAN, wc['flags'])
        self.assertIn(bw.WC_FLAG_SPAN, bw.WC_TOP_FLAGS)
        et = wc['pointwise_with_entry_tension']
        self.assertAlmostEqual(et['feedback_stiffness_per_width_pa'] / 2.4194e13, 1.0, delta=1e-4)


# ============================================================================= artifacts
class ArtifactTests(unittest.TestCase):
    def test_mill_data_demo(self):
        sec = MILL['width']['roll_stack']
        self.assertEqual(set(sec['levels']), {'pointwise', 'kernel', brs.LEVEL_ENTRY_TENSION})
        pins = {'pointwise': 0.9911204493, 'kernel': 0.9719204632,
                brs.LEVEL_ENTRY_TENSION: 0.9920034074}
        for n, v in pins.items():
            we = sec['levels'][n]['with_entry_profile']
            self.assertEqual(we['status'], 'COMPUTED')
            self.assertAlmostEqual(we['effective_heredity_coefficient'], v, delta=1e-6)
            self.assertIsNone(BAD_TOKENS.search(we['sentence']))
        self.assertAlmostEqual(sec['levels'][brs.LEVEL_ENTRY_TENSION][
            'feedback_stiffness_per_width_pa'] / 2.4194e13, 1.0, delta=1e-4)
        self.assertIn(brs.FLAG_ENTRY_TENSION, MILL['flags'])
        self.assertIn(bw.LF_FLAG, MILL['flags'])
        self.assertEqual(MILL['width']['shape']['lateral_flow']['status'], bw.LF_STATUS)
        for s in brs.sentences(sec):
            self.assertIsNone(BAD_TOKENS.search(s), s)

    def test_other_demos_gain_only_not_supplied_entries(self):
        for name in ('battery-foil-demo', 'lengthwise-bands-demo', 'realistic-header-demo'):
            r = _art(name)
            self.assertIsNone(r['inputs']['width_model']['lateral_flow'])
            self.assertEqual(r['width']['shape']['lateral_flow']['status'], 'NOT_SUPPLIED')
            wc = r['width']['shape']['width_coupling']
            self.assertEqual(wc['pointwise_with_entry_tension']['status'], 'COMPUTED')
            self.assertEqual(wc['span_check']['flags'], [])
            for f in NEW_FLAGS:
                self.assertNotIn(f, r['flags'])

    def test_flags_have_plain_sentences_and_register_rows(self):
        for f in NEW_FLAGS:
            self.assertIn(f, FLAGS)
            self.assertIn(f, FLAG_REGISTER)
            for word in FORBIDDEN:
                self.assertNotIn(word, FLAGS[f][0].lower())


# ============================================================================= report
SECTION = 'Sideways metal flow in the roll gap (option'      # the report's heading


class ReportTests(unittest.TestCase):
    def test_new_blocks_render(self):
        html = render_band_report(MILL)
        for text in ('Sideways metal flow in the roll gap', 'Span check',
                     'entry-tension term', 'effective heredity coefficient',
                     'pointwise with the entry-tension term (option)'):
            self.assertIn(text, html)
        self.assertIsNone(re.search(r'\bnan\b|\binf\b', html, re.IGNORECASE))

    def test_every_status_renders_without_internal_tokens(self):
        r = copy.deepcopy(MILL)
        lv = r['width']['roll_stack']['levels']
        lv['kernel']['with_entry_profile'] = {
            'status': 'NO_ENTRY_CROWN', 'entry_crown_25_mm_m': 0.0, 'exit_crown_change_m': 0.0,
            'proportional_crown_m': 0.0, 'effective_heredity_coefficient': None,
            'sentence': 'The incoming strip has no crown 25 mm from the edge, so no heredity '
                        'coefficient is formed.'}
        lv[brs.LEVEL_ENTRY_TENSION] = {'status': 'NOT_DEFINED', 'reason': 'not available here',
                                       'feedback_stiffness_per_width_pa': None}
        r['width']['shape']['lateral_flow']['kernel_level'] = {
            'status': 'NOT_DEFINED', 'reason': 'the kernel level itself has no linear steady '
                                               'state'}
        for row in r['width']['shape']['lateral_flow']['single_cosine_band_ratio']:
            row['kernel'] = None
        html = render_band_report(r)
        # the section's own heading: the question of the same name is in "What was entered"
        at = html.find(SECTION)
        self.assertGreater(at, 0)
        block = html[at:at + 4000]
        self.assertIsNone(BAD_TOKENS.search(block))
        stack = html[html.find('incoming strip: entry crown'):]
        stack = stack[:stack.find('</table>')]
        self.assertIn('no entry crown', stack)
        self.assertIsNone(BAD_TOKENS.search(stack))
        r['width']['shape']['lateral_flow'] = {'status': 'FAILED', 'error': 'x'}
        self.assertIn('Lateral-flow filter', render_band_report(r))
        r['width']['shape']['lateral_flow'] = {'status': 'NOT_SUPPLIED', 'not_supplied': True}
        self.assertNotIn(SECTION, render_band_report(r))


if __name__ == '__main__':
    unittest.main()
