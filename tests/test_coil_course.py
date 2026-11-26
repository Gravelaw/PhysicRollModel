"""The coil timeline of the set-up check (SPEC25 package 2), without the engine: input validation,
the closed forms on the F2 worked numbers of the brief (section 0 item 3), the identities of the
timeline, the triangular profile of a short coil, missing and zero inputs, the mass chain over
several passes, the phase names and the plain sentences.

Software verification of the arithmetic only: nothing here compares a timeline with a mill.
Tolerances: the closed forms are evaluated here in another order than in the module, so they
agree to rounding (1e-9 relative, the brief's); sums of the phases to 1e-12 relative."""
import copy
import json
import math
import re
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import coil_course as cc
from physicroll import operating
from physicroll import setup_check as sc

ROOT = Path(__file__).resolve().parents[1]
SCEN = ROOT / 'scenarios' / 'band_diagnosis_along_coil.json'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
S3 = 'S3 0.085->0.050 mm (assumed stock route)'
BAD = re.compile(r'\b(None|null|n/a|nan|inf)\b|[A-Z]{2,}_[A-Z_]+')
VERDICT = re.compile(r'\b(OK|safe|pass(es|ed)? the|fails?|failed|will be rejected|validated)\b')
REL = 1e-9
_CASE = []


def case(**along):
    """The validated demo case with ``along_coil`` keys replaced (validated again)."""
    if not _CASE:
        _CASE.append(bd.load_case(SCEN))
    c = copy.deepcopy(_CASE[0])
    c['setup_check']['along_coil'].update(along)
    return bd.validate_case(c)


def block(**along):
    return cc.section(case(**along))


def tl_of(b, label=F2):
    return b['passes'][label]['timeline']


def phases(tl):
    return {p['phase']: p for p in tl['phases']}


def worked(H=30e-6, h=18e-6, R=0.5, r=0.15, n=10, u=10.0, uth=0.3, ut=0.3, lth=12.0, ton=20.0,
           ltail=15.0, a=None, t=None):
    """The brief's closed forms, written out again (section 0 item 3)."""
    L_in = math.pi * (R ** 2 - r ** 2) / H
    L_out = L_in * H / h
    heel = 2 * math.pi * n * (r + n * H / 2)
    if a is not None:
        t_up, t_dn = (u - uth) / a, (u - ut) / a
        L_up, L_dn = (u + uth) * t_up / 2, (u ** 2 - ut ** 2) / (2 * a)
    else:
        t_up = t_dn = t
        L_up, L_dn = (u + uth) * t / 2, (u + ut) * t / 2
    L_run = L_out - heel * H / h - lth - uth * ton - L_up - L_dn - ltail
    rem = (L_dn + ltail) * h / H + heel
    return {'L_in': L_in, 'L_out': L_out, 'heel': heel, 't_up': t_up, 't_dn': t_dn,
            'L_up': L_up, 'L_dn': L_dn, 'L_run': L_run, 't_run': L_run / u, 'rem': rem,
            'R_tr': math.sqrt(r ** 2 + H * rem / math.pi),
            'R_c': math.sqrt(r ** 2 + h * (L_out - heel * H / h) / math.pi)}


class ValidationTests(unittest.TestCase):
    ROUTE = [S3, F1, F2]
    GOOD = {'provenance': 'test'}

    def v(self, **kw):
        return cc.validate(dict(self.GOOD, **kw), self.ROUTE)

    def test_null_is_not_supplied(self):
        self.assertIsNone(cc.validate(None, self.ROUTE))
        c = case()
        c['setup_check']['along_coil'] = None
        self.assertEqual(sc.along_coil_block(c)['status'], 'NOT_SUPPLIED')
        self.assertEqual(sc.along_coil_block(c)['reason'],
                         'setup_check.along_coil is null or absent')

    def test_defaults_and_normalisation(self):
        out = self.v()
        self.assertEqual(out['passes'], 'last_checked')
        self.assertEqual(out['roll_start'], 'cold')
        for k in cc.RANGES:
            self.assertIsNone(out[k])
        self.assertEqual(sorted(out), sorted(cc.KEYS))
        self.assertIsInstance(self.v(heel_wraps=10)['heel_wraps'], float)

    def test_zero_and_out_of_range_refused_naming_the_key(self):
        for k in ('thread_speed_m_s', 'thread_length_m', 'ramp_up_m_s2', 'ramp_down_m_s2',
                  'ramp_up_time_s', 'ramp_down_time_s', 'tail_speed_m_s',
                  'entry_coil_radius_m', 'entry_core_radius_m', 'exit_core_radius_m'):
            with self.assertRaisesRegex(ValueError, rf'^setup_check\.along_coil\.{k} must be'):
                self.v(**{k: 0})
        for k, bad in (('thread_speed_m_s', 5.01), ('thread_length_m', 1000.5),
                       ('tension_on_time_s', -1), ('tension_on_time_s', 601),
                       ('ramp_up_m_s2', 10.5), ('ramp_up_time_s', 1001),
                       ('tail_length_m', -0.1), ('tail_length_m', 5001), ('heel_wraps', -1),
                       ('heel_wraps', 1001), ('inertia_compensation_error_fraction', 1.5),
                       ('thread_speed_m_s', True), ('thread_speed_m_s', 'fast'),
                       ('thread_speed_m_s', float('nan'))):
            with self.assertRaisesRegex(ValueError, rf'^setup_check\.along_coil\.{k} must be'):
                self.v(**{k: bad})
        for k in ('tension_on_time_s', 'tail_length_m', 'heel_wraps',
                  'inertia_compensation_error_fraction'):
            self.assertEqual(self.v(**{k: 0})[k], 0.0)

    def test_rate_and_time_of_one_ramp_refused_naming_both(self):
        for side in ('up', 'down'):
            with self.assertRaises(ValueError) as cm:
                self.v(**{f'ramp_{side}_m_s2': 0.5, f'ramp_{side}_time_s': 20})
            msg = str(cm.exception)
            self.assertIn(f'setup_check.along_coil.ramp_{side}_m_s2', msg)
            self.assertIn(f'setup_check.along_coil.ramp_{side}_time_s', msg)
        out = self.v(ramp_up_m_s2=0.5, ramp_down_time_s=30)     # one of each: accepted
        self.assertEqual((out['ramp_up_m_s2'], out['ramp_down_time_s']), (0.5, 30.0))

    def test_strict_keys_and_texts(self):
        with self.assertRaisesRegex(ValueError, 'unknown keys'):
            self.v(thread_speed=0.3)
        with self.assertRaisesRegex(ValueError, r'along_coil\.provenance must be'):
            cc.validate({}, self.ROUTE)
        with self.assertRaisesRegex(ValueError, r'along_coil\.provenance must be'):
            self.v(provenance='  ')
        with self.assertRaisesRegex(ValueError, 'must be an object or null'):
            cc.validate([], self.ROUTE)
        with self.assertRaisesRegex(ValueError, r'along_coil\.roll_start must be'):
            self.v(roll_start='warm')
        # SPEC25 package 4: the bearing film is validated (tests/test_coil_states.py)
        with self.assertRaisesRegex(ValueError, r'along_coil\.bearing_oil_film\.provenance'):
            self.v(bearing_oil_film={'form': 'saturating'})
        with self.assertRaisesRegex(ValueError, r'entry_coil_radius_m must be above'):
            self.v(entry_coil_radius_m=0.15, entry_core_radius_m=0.15)

    def test_passes(self):
        self.assertEqual(self.v(passes='all')['passes'], 'all')
        self.assertEqual(self.v(passes=[F1, F2])['passes'], [F1, F2])
        for bad, words in (('every', 'must be one of'), ([], 'distinct route labels'),
                           ([F2, F2], 'distinct route labels'), (['X'], 'not in the route'),
                           ([F2, F1], 'rolling order')):
            with self.assertRaisesRegex(ValueError, words):
                self.v(passes=bad)

    def test_case_validation_carries_the_block(self):
        c = case()
        self.assertEqual(c['setup_check']['along_coil']['passes'], [F2])
        raw = bd.load_case(ROOT / 'scenarios' / 'band_diagnosis_setup_check.json')
        self.assertIsNone(bd.validate_case(raw)['setup_check']['along_coil'])
        raw['setup_check']['along_coil'] = {'provenance': 'x', 'ramp_up_m_s2': 1,
                                            'ramp_up_time_s': 2}
        with self.assertRaisesRegex(ValueError, 'are both entered'):
            bd.validate_case(raw)


class WorkedNumbersTests(unittest.TestCase):
    """Section 0 item 3: F2, 30 -> 18 um at 10 m/s; entry coil 0.5 m on a 0.15 m core, thread
    12 m at 0.3 m/s, 20 s of tension coming on, tail 15 m at 0.3 m/s, heel 10 wraps."""

    def check(self, tl, w):
        ph = phases(tl)
        for got, want in ((tl['coil']['entry_length_m'], w['L_in']),
                          (tl['coil']['exit_length_m'], w['L_out']),
                          (tl['coil']['heel_entry_length_m'], w['heel']),
                          (ph['ramp_up']['duration_s'], w['t_up']),
                          (ph['ramp_up']['exit_length_m'], w['L_up']),
                          (ph['deceleration']['duration_s'], w['t_dn']),
                          (ph['deceleration']['exit_length_m'], w['L_dn']),
                          (ph['steady']['exit_length_m'], w['L_run']),
                          (ph['steady']['duration_s'], w['t_run']),
                          (tl['slow_down_trigger']['entry_length_left_m'], w['rem']),
                          (tl['slow_down_trigger']['entry_coil_radius_m'], w['R_tr']),
                          (tl['coil']['exit_coil_radius_after_m'], w['R_c'])):
            self.assertLess(abs(got - want), REL * abs(want), (got, want))

    def test_rate_ramp(self):
        tl = tl_of(block())
        self.assertEqual(tl['status'], 'COMPUTED')
        self.check(tl, worked(a=0.5))
        ph = phases(tl)
        # the brief's printed numbers at their printed precision
        self.assertAlmostEqual(tl['coil']['exit_length_m'] / 1e3, 39.71, places=2)
        self.assertAlmostEqual(ph['ramp_up']['duration_s'], 19.4, places=9)
        self.assertAlmostEqual(ph['ramp_up']['exit_length_m'], 99.9, places=1)
        self.assertAlmostEqual(ph['steady']['duration_s'], 3946, places=0)
        self.assertAlmostEqual(ph['steady']['exit_length_m'] / 1e3, 39.46, places=2)
        tr = tl['slow_down_trigger']
        self.assertAlmostEqual(tr['height_above_core_m'] * 1e3, 2.47, places=2)
        self.assertEqual(round(tr['wraps_of_entry_strip']), 82)
        self.assertAlmostEqual(tl['coil']['heel_entry_length_m'], 9.4, places=1)
        shares = (ph['threading']['exit_length_share'] + ph['tension_on']['exit_length_share'],
                  ph['ramp_up']['exit_length_share'] + ph['deceleration']['exit_length_share'],
                  ph['tailout']['exit_length_share'])
        # the brief prints these over the rolled strip (heel left out); here over the coil
        self.assertEqual([round(100 * x, 3) for x in shares], [0.045, 0.503, 0.038])
        wound = tl['coil']['wound_exit_length_m']
        self.assertAlmostEqual(100 * ph['steady']['exit_length_m'] / wound, 99.41, places=2)

    def test_time_ramp(self):
        tl = tl_of(block(ramp_up_m_s2=None, ramp_down_m_s2=None, ramp_up_time_s=75,
                         ramp_down_time_s=75))
        self.check(tl, worked(t=75.0))
        ph = phases(tl)
        self.assertAlmostEqual(ph['ramp_up']['exit_length_m'], 386, places=0)
        self.assertAlmostEqual(ph['steady']['duration_s'], 3889, places=0)
        self.assertAlmostEqual(tl['slow_down_trigger']['height_above_core_m'] * 1e3, 7.76,
                               places=2)
        self.assertEqual(round(tl['slow_down_trigger']['wraps_of_entry_strip']), 259)
        self.assertEqual(tl['ramps']['up']['from'], 'time entered')
        self.assertAlmostEqual(tl['ramps']['up']['rate_m_s2'], 9.7 / 75, places=12)


class IdentityTests(unittest.TestCase):
    def cases(self):
        return [tl_of(block()),
                tl_of(block(ramp_up_m_s2=None, ramp_up_time_s=75, tail_length_m=0,
                            heel_wraps=0, tension_on_time_s=0)),
                tl_of(block(entry_coil_radius_m=0.152))]        # triangular

    def test_sums_and_mass(self):
        for tl in self.cases():
            L = tl['coil']['exit_length_m']
            self.assertLess(abs(math.fsum(p['exit_length_m'] for p in tl['phases']) - L),
                            1e-12 * L)
            self.assertLess(abs(math.fsum(p['duration_s'] for p in tl['phases'])
                                - tl['total_time_s']), 1e-12 * tl['total_time_s'])
            self.assertLess(abs(math.fsum(p['exit_length_share'] for p in tl['phases']) - 1),
                            1e-12)
            self.assertLess(abs(math.fsum(p['time_share'] for p in tl['phases']) - 1), 1e-12)
            H, h = tl['entry_thickness_m'], tl['exit_thickness_m']
            for p in tl['phases']:
                self.assertLess(abs(p['entry_length_m'] * H - p['exit_length_m'] * h),
                                1e-12 * p['exit_length_m'] * h + 1e-30)
            for a, b in zip(tl['phases'], tl['phases'][1:]):        # contiguous in time
                self.assertEqual(a['end_time_s'], b['start_time_s'])
                if b['rolled']:
                    self.assertEqual(a['end_exit_speed_m_s'], b['start_exit_speed_m_s'])

    def test_trigger_is_the_entry_coil_at_the_slow_down_and_above_the_heel(self):
        for tl in self.cases():
            tr = tl['slow_down_trigger']
            dec = phases(tl)['deceleration']
            self.assertLess(abs(dec['start_entry_coil_radius_m'] - tr['entry_coil_radius_m']),
                            1e-12)
            self.assertEqual(dec['start_time_s'], tr['time_s'])
            # TRIGGER_BELOW_HEEL cannot occur: the strip left includes the heel
            self.assertGreaterEqual(tr['entry_coil_radius_m'], tr['heel_radius_m'])
            c = tl['coil']
            heel_r = c['entry_core_radius_m'] + c['heel_wraps'] * tl['entry_thickness_m']
            self.assertLess(abs(tr['heel_radius_m'] - heel_r), 1e-15)
            heel = phases(tl)['heel']
            self.assertLess(abs(heel['start_entry_coil_radius_m'] - tr['heel_radius_m']), 1e-12)
            tail = phases(tl)['tailout']
            self.assertLess(abs(tail['end_entry_coil_radius_m'] - tr['heel_radius_m']), 1e-12)
            self.assertEqual(phases(tl)['threading']['start_entry_coil_radius_m'],
                             c['entry_coil_radius_m'])
            self.assertEqual(phases(tl)['threading']['start_exit_coil_radius_m'],
                             c['exit_core_radius_m'])

    def test_phase_names_against_operating(self):
        self.assertEqual([p['phase'] for p in tl_of(block())['phases']], list(cc.PHASES))
        for ph in cc.PHASES:
            if ph in ('tension_on', 'heel'):
                self.assertNotIn(ph, operating.PHASES)
            else:
                self.assertIn(ph, operating.PHASES)


class ShortCoilAndEdgeTests(unittest.TestCase):
    def test_triangular_profile(self):
        tl = tl_of(block(entry_coil_radius_m=0.152))
        self.assertEqual(tl['status'], 'RUN_SPEED_NOT_REACHED')
        w = worked(R=0.152, a=0.5)
        D = w['L_out'] - w['heel'] * 30 / 18 - 12 - 6 - 15
        peak = math.sqrt((2 * D + 0.09 / 0.5 + 0.09 / 0.5) / (2 / 0.5))
        self.assertLess(abs(tl['peak_exit_speed_m_s'] - peak), REL * peak)
        ph = phases(tl)
        self.assertEqual(ph['steady']['exit_length_m'], 0.0)
        self.assertEqual(ph['ramp_up']['end_exit_speed_m_s'], tl['peak_exit_speed_m_s'])
        self.assertLess(tl['peak_exit_speed_m_s'], 10.0)
        s = tl['sentences'][0]
        self.assertIn('too short to reach the run speed of 10 m/s (600 m/min) with these ramps; '
                      f'it peaks at {sc._g(peak)} m/s', s)

    def test_triangular_with_ramp_times_uses_the_rate_at_run_speed(self):
        tl = tl_of(block(entry_coil_radius_m=0.152, ramp_up_m_s2=None, ramp_down_m_s2=None,
                         ramp_up_time_s=19.4, ramp_down_time_s=19.4))
        ref = tl_of(block(entry_coil_radius_m=0.152))
        self.assertAlmostEqual(tl['peak_exit_speed_m_s'], ref['peak_exit_speed_m_s'], places=12)

    def test_coil_too_short(self):
        for r, words in ((0.1503, 'heel hold more strip'), (0.1505, 'too short for threading')):
            tl = tl_of(block(entry_coil_radius_m=r))
            self.assertEqual(tl['status'], 'NOT_COMPUTED_COIL_TOO_SHORT', r)
            self.assertIn(words, tl['sentence'])

    def test_direct_calls(self):
        c = case()
        p = next(x for x in cc._checked(c) if x['label'] == F2)
        vals, _, missing, _ = cc.resolve(c['setup_check']['along_coil'], c, True)
        self.assertEqual(missing, [])
        coil = {'entry_coil_radius_m': 0.5, 'entry_core_radius_m': 0.15,
                'exit_core_radius_m': 0.15}
        tl = cc.timeline({'label': F2, 'src': p['src'], 'run_speed_m_s': 0.2}, vals, coil)
        self.assertEqual(tl['status'], 'NOT_COMPUTED_SPEED_ABOVE_RUN')
        self.assertIn('the thread speed of 0.3 m/s (18 m/min) is above its run speed of '
                      '0.2 m/s (12 m/min)', tl['sentence'])
        # thread speed equal to the run speed: a rate ramp has no length, a time ramp runs at
        # the run speed for its time (rate zero); a short coil then cannot ramp (no division)
        tl = cc.timeline({'label': F2, 'src': p['src'], 'run_speed_m_s': 0.3}, vals, coil)
        self.assertEqual(phases(tl)['ramp_up']['duration_s'], 0.0)
        v2 = dict(vals, ramp_up=('time', 10.0))
        tl = cc.timeline({'label': F2, 'src': p['src'], 'run_speed_m_s': 0.3}, v2, coil)
        self.assertEqual(tl['ramps']['up']['rate_m_s2'], 0.0)
        self.assertAlmostEqual(phases(tl)['ramp_up']['exit_length_m'], 3.0, places=12)
        tl = cc.timeline({'label': F2, 'src': p['src'], 'run_speed_m_s': 0.3}, v2,
                         dict(coil, entry_coil_radius_m=0.1504))
        self.assertEqual(tl['status'], 'NOT_COMPUTED_COIL_TOO_SHORT')
        with self.assertRaisesRegex(ValueError, 'gauges'):
            cc.timeline({'label': F2, 'src': dict(p['src'], exit_thickness_m=0.0),
                         'run_speed_m_s': 10.0}, vals, coil)


class MissingInputTests(unittest.TestCase):
    def test_each_missing_value_is_named(self):
        for k in ('thread_speed_m_s', 'thread_length_m', 'tension_on_time_s', 'tail_speed_m_s',
                  'tail_length_m', 'heel_wraps', 'entry_coil_radius_m'):
            b = block(**{k: None}) if k != 'entry_coil_radius_m' else None
            if b is None:
                c = case(entry_coil_radius_m=None)
                c['kinematics']['entry_coil_diameter_m'] = None
                b = cc.section(c)
            tl = tl_of(b)
            self.assertEqual(tl['status'], 'NOT_COMPUTED_NEEDS_INPUT', k)
            self.assertEqual([m['key'] for m in tl['missing']], [f'setup_check.along_coil.{k}'])
            self.assertEqual(tl['sentence'],
                             f'The coil timeline of F2, 30 → 18 µm is not computed: it needs '
                             f'{cc.NAMES[k]} (setup_check.along_coil.{k}).')
            self.assertNotIn(cc.FLAG, b['flags'])

    def test_ramp_and_cores_missing(self):
        c = case(ramp_up_m_s2=None, entry_core_radius_m=None, exit_core_radius_m=None)
        c['foil_gauge_control'] = None
        tl = tl_of(cc.section(c))
        keys = [m['key'] for m in tl['missing']]
        self.assertEqual(keys, ['setup_check.along_coil.ramp_up_m_s2 or '
                                'setup_check.along_coil.ramp_up_time_s',
                                'setup_check.along_coil.entry_core_radius_m',
                                'setup_check.along_coil.exit_core_radius_m'])
        self.assertIn('the speed-up ramp, as a rate or a time (setup_check.along_coil.'
                      'ramp_up_m_s2 or setup_check.along_coil.ramp_up_time_s), the entry spool '
                      'core radius (setup_check.along_coil.entry_core_radius_m) and the exit '
                      'spool core radius', tl['sentence'])

    def test_named_fallbacks_and_their_basis(self):
        b = block(entry_coil_radius_m=None, entry_core_radius_m=None, exit_core_radius_m=None)
        tl = tl_of(b)
        self.assertEqual(tl['status'], 'COMPUTED')
        self.assertEqual(tl['coil']['entry_coil_radius_m'], 0.5)    # 1.0 m diameter / 2
        self.assertEqual(tl['coil']['entry_core_radius_m'], 0.15)   # the reels' cores
        src = {u['for']: u['source'] for u in b['inputs_used']}
        self.assertEqual(src['entry_coil_radius_m'], 'kinematics.entry_coil_diameter_m / 2')
        self.assertEqual(src['entry_core_radius_m'], 'foil_gauge_control.reels.entry.core_radius_m')
        self.assertEqual(src['exit_core_radius_m'], 'foil_gauge_control.reels.exit.core_radius_m')
        notes = [x for x in b['basis'] if 'since setup_check.along_coil' in x]
        self.assertEqual(len(notes), 3)
        self.assertFalse([x for x in block()['basis'] if 'since setup_check.along_coil' in x])

    def test_kinematics_coil_only_for_the_pass_under_study(self):
        b = block(passes=[F1, F2], entry_coil_radius_m=None)        # F1 is not the case pass
        for lab in (F1, F2):
            self.assertEqual(tl_of(b, lab)['status'], 'NOT_COMPUTED_NEEDS_INPUT')
        self.assertIn('first pass of the block', tl_of(b, F1)['missing'][0]['name'])


class MultiPassTests(unittest.TestCase):
    def test_mass_chain_over_two_passes(self):
        b = block(passes=[F1, F2])
        self.assertEqual(b['pass_labels'], [F1, F2])
        t1, t2 = tl_of(b, F1), tl_of(b, F2)
        self.assertEqual(t1['coil']['entry_coil_radius_m'], 0.5)
        r_u, h1 = 0.15, t1['exit_thickness_m']
        R2 = math.sqrt(r_u ** 2 + h1 * t1['coil']['wound_exit_length_m'] / math.pi)
        self.assertLess(abs(t2['coil']['entry_coil_radius_m'] - R2), 1e-15)
        # lengths from mass: the next pass's entry strip is the strip this pass wound
        self.assertLess(abs(t2['coil']['entry_length_m'] - t1['coil']['wound_exit_length_m']),
                        1e-9 * t2['coil']['entry_length_m'])
        mass = lambda t: t['coil']['entry_length_m'] * t['entry_thickness_m']
        self.assertLess(abs(mass(t2) - (mass(t1) - t1['coil']['heel_entry_length_m']
                                        * t1['entry_thickness_m'])), 1e-12 * mass(t1))
        self.assertIn('Several passes', ' '.join(b['basis']))

    def test_a_pass_between_is_followed_not_shown(self):
        b = block(passes=[S3, F2], entry_coil_radius_m=0.5)
        self.assertEqual(b['pass_labels'], [S3, F2])
        ref = block(passes=[S3, F1, F2], entry_coil_radius_m=0.5)
        self.assertEqual(tl_of(b, F2), tl_of(ref, F2))
        self.assertNotEqual(tl_of(b, F2)['coil']['entry_coil_radius_m'], 0.5)

    def test_all_and_last_checked(self):
        b = block(passes='all', entry_coil_radius_m=0.5)
        self.assertEqual(len(b['passes']), 5)
        self.assertEqual(block(passes='last_checked')['pass_labels'], [F2])

    def test_doubled_last_pass_is_not_a_checked_pass(self):
        c = case(passes=[F1, F2], entry_coil_radius_m=0.5)
        checked = [p for p in cc._checked(c) if p['label'] != F2]
        b = cc.section(c, checked)
        self.assertEqual(b['passes'][F2]['status'], 'NOT_A_CHECKED_PASS')
        self.assertEqual(tl_of(b, F1)['status'], 'COMPUTED')
        b = cc.section(case(), checked)                              # last checked is F1 now
        self.assertEqual(b['passes'][F2]['status'], 'NOT_A_CHECKED_PASS')
        b = cc.section(case(passes='last_checked'), [])
        self.assertEqual(b['passes'], {})
        self.assertIn('No pass is left to check, so no pass has a coil timeline.',
                      b['sentences'])


class BlockAndWordsTests(unittest.TestCase):
    def all_blocks(self):
        c = case(entry_coil_radius_m=None)
        c['kinematics']['entry_coil_diameter_m'] = None
        failed = case()
        with mock.patch.object(cc, 'timeline', side_effect=ZeroDivisionError('x')):
            fb = cc.section(failed)
        return [block(), block(passes='all', entry_coil_radius_m=0.5),
                block(entry_coil_radius_m=0.152), block(entry_coil_radius_m=0.1503),
                cc.section(c), fb, cc.section(case(), [])]

    def test_block_keys_status_and_json(self):
        b = block()
        self.assertEqual(b['status'], 'ALONG_THE_COIL_SCREENING_NOT_A_VERDICT')
        self.assertEqual(sorted(b), sorted(
            ('status', 'not_supplied', 'pass_choice', 'pass_labels', 'passes', 'inputs_used',
             'missing', 'roll_start', 'provenance', 'basis', 'flags', 'limitations',
             'ramp_sentence', 'statement', 'sentences', 'out_of_scope')))
        self.assertEqual(b['flags'], ['ALONG_COIL_CHECKED'])
        self.assertIn('ALONG_COIL_CHECKED', bpl.FLAGS)
        self.assertEqual(sorted(b['passes'][F2]), ['label', 'pass_name', 'status', 'timeline'])
        self.assertEqual(b['sentences'].count(cc.RAMP_SENTENCE), 1)
        self.assertEqual(len(b['out_of_scope']), 3)
        for blk in self.all_blocks():
            json.dumps(blk, allow_nan=False)
            for p in blk['passes'].values():
                self.assertIn(p['status'], cc.PASS_STATUSES)

    def test_a_failed_pass_stays_alone(self):
        b = self.all_blocks()[5]
        self.assertEqual(b['passes'][F2]['status'], 'FAILED')
        self.assertEqual(b['passes'][F2]['timeline']['error'],
                         'setup_check.along_coil of F2, 30 → 18 µm: x')
        with mock.patch.object(cc, 'section', side_effect=KeyError('k')):
            out = sc.along_coil_block(case())
        self.assertEqual(out['status'], 'FAILED')
        self.assertIn('setup_check.along_coil', out['error'])

    def test_sentences_plain(self):
        for blk in self.all_blocks():
            for t in cc.all_sentences(blk):
                self.assertIsNone(BAD.search(t), t)
                self.assertIsNone(VERDICT.search(t), t)
                low = t.lower()
                for w in bpl.FORBIDDEN:
                    self.assertNotIn(w, low, t)
                for num in re.findall(r'(?<![\w.])\d+(?:\.\d+)?', t):
                    digits = num.replace('.', '').lstrip('0')
                    self.assertLessEqual(len(digits.rstrip('0') if '.' not in num else digits),
                                         3, (num, t))
        for t in bpl.FLAGS['ALONG_COIL_CHECKED']:
            self.assertIsNone(BAD.search(t))

    def test_words(self):
        self.assertEqual(cc.time_words(120), '120 s')
        self.assertEqual(cc.time_words(3945.77), '3950 s (65.8 min)')
        self.assertEqual(cc.speed_words(0.3), '0.3 m/s (18 m/min)')
        self.assertEqual(cc.length_words(39706.2), '39700 m')

    def test_report_block(self):
        for blk in self.all_blocks():
            h = brep._along_coil_block(blk)
            self.assertIn('Along the coil', h)
            text = re.sub(r'<[^>]+>', ' ', h)
            self.assertIsNone(BAD.search(text))
        h = brep._along_coil_block(block())
        for t in cc.OUT_OF_SCOPE:
            self.assertIn(brep._e(t), h)
        self.assertIn(brep._e(cc.RAMP_SENTENCE), h)
        self.assertIn('152 mm', h)                                # the trigger radius
        self.assertEqual(h.count('<tr>'), 1 + len(cc.PHASES))
        self.assertEqual(brep._along_coil_block(None), '')
        self.assertEqual(brep._along_coil_block({'status': 'NOT_SUPPLIED',
                                                 'not_supplied': True}), '')


if __name__ == '__main__':
    unittest.main()
