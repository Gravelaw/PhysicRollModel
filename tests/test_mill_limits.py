"""Mill limits and pass margins (SPEC23 package 1): validation, the shared EquipmentLimits record,
the rule checks on hand tables, the mill-data demo's numbers and power balance, plain sentences,
and that the section is additive (one coarse diagnose with and one without the record)."""
import copy
import json
from pathlib import Path
import re
import unittest

from physicroll import mill_limits as ml
from physicroll.band_diagnosis import diagnose, validate_case
from physicroll.band_plain import FLAGS, FORBIDDEN
from physicroll.band_report import render_band_report
from physicroll.operating import EquipmentLimits
from tests.json_close import first_difference
from tests.test_band_lengthwise import LONG, TRIBOLOGY, v2

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = ROOT / 'scenarios'
BAD_TOKENS = re.compile(r'\bNone\b|\bnull\b|n/a')
DEMO = json.loads((SCEN / 'band_diagnosis_mill_data.json').read_text(encoding='utf-8'))[
    'mill_limits']

FULL = {'provenance': 'unit test record', 'max_separating_force_n': 5e6,
        'max_torque_per_work_roll_nm': 2e4, 'max_roll_mechanical_power_w': 1e6,
        'main_drive_power_curve': [{'roll_surface_speed_m_s': 2.0, 'max_motor_power_w': 4e5},
                                   {'roll_surface_speed_m_s': 12.0, 'max_motor_power_w': 9e5}],
        'drive_efficiency': 0.9, 'max_roll_surface_speed_m_s': 20.0, 'max_exit_speed_m_s': 22.0,
        'entry_reel_tension_range_n': [0.0, 6e4], 'exit_reel_tension_range_n': [1e3, 6e4],
        'bending_force_range_n_per_chock': [-2e5, 3e5],
        'screw_position_difference_range_m': [-1e-3, 1e-3],
        'work_roll_diameter_range_m': [0.3, 0.45], 'backup_roll_diameter_range_m': [1.0, 1.3],
        'strip_width_range_m': [0.8, 1.6], 'max_entry_thickness_m': 2e-3,
        'min_exit_thickness_m': 1e-4, 'max_coil_mass_kg': 2e4,
        'max_coil_outer_diameter_m': 2.0, 'spool_diameters_m': [0.3, 0.6]}

# a derived-bite pass with one schedule row (the coarse numerics of tests.test_band_v2_sections)
SCHEDULE_ROW = {'label': 'P0', 'entry_thickness_m': 0.9e-3, 'exit_thickness_m': 0.6e-3,
                'mean_flow_stress_pa': 230e6, 'friction_coefficient': 0.05,
                'entry_tension_pa': 20e6, 'exit_tension_pa': 25e6, 'exit_speed_m_s': 7.0}


def _case(limits, override=False):
    c = v2(override=override, **LONG)
    c['tribology'] = dict(TRIBOLOGY)
    c['schedule'] = [dict(SCHEDULE_ROW)]
    c['kinematics']['entry_coil_diameter_m'] = 1.6
    if limits is not None:
        c['mill_limits'] = copy.deepcopy(limits)
    return c


class ValidationTests(unittest.TestCase):
    def bad(self, key, value, text):
        sec = dict(FULL)
        sec[key] = value
        with self.assertRaises(ValueError) as cm:
            ml.validate(sec)
        self.assertIn(text, str(cm.exception))
        self.assertTrue(str(cm.exception).startswith('mill_limits'))

    def test_every_key_refused_with_its_name(self):
        for k in ml.MAX_KEYS:
            self.bad(k, 0.0, f'mill_limits.{k} must be positive: a limit of zero would make '
                             'every pass fail')
            self.bad(k, -1.0, f'mill_limits.{k} must be positive')
            self.bad(k, True, f'mill_limits.{k} must be a finite number')
            self.bad(k, 'x', f'mill_limits.{k} must be a finite number')
        for k in ml.RANGE_KEYS:
            self.bad(k, [2.0, 1.0], f'mill_limits.{k} must be [min, max]')
            self.bad(k, [1.0], f'mill_limits.{k} must be [min, max]')
            self.bad(k, [1.0, float('inf')], f'mill_limits.{k} must be [min, max]')
        for k in ('entry_reel_tension_range_n', 'exit_reel_tension_range_n'):
            self.bad(k, [-1.0, 5.0], '0 <= min < max')
            self.bad(k, [0.0, 0.0], '0 <= min < max')
        for k in ('work_roll_diameter_range_m', 'backup_roll_diameter_range_m',
                  'strip_width_range_m'):
            self.bad(k, [0.0, 1.0], '0 < min < max')
        self.bad('drive_efficiency', 0.0, 'mill_limits.drive_efficiency must be in (0, 1]')
        self.bad('drive_efficiency', 1.2, 'mill_limits.drive_efficiency must be in (0, 1]')
        self.bad('spool_diameters_m', [], 'mill_limits.spool_diameters_m must be a list of 1 to 6')
        self.bad('spool_diameters_m', [0.3] * 7, 'mill_limits.spool_diameters_m')
        self.bad('spool_diameters_m', [0.0], 'mill_limits.spool_diameters_m')
        self.bad('provenance', ' ', 'mill_limits.provenance must be a nonempty text')
        self.bad('main_drive_power_curve', [], 'mill_limits.main_drive_power_curve must be a list')
        self.bad('main_drive_power_curve', [{'roll_surface_speed_m_s': 1.0}],
                 'mill_limits.main_drive_power_curve[0] must be an object with exactly')
        pts = [{'roll_surface_speed_m_s': 5.0, 'max_motor_power_w': 1e5},
               {'roll_surface_speed_m_s': 5.0, 'max_motor_power_w': 2e5}]
        self.bad('main_drive_power_curve', pts,
                 'main_drive_power_curve[1].roll_surface_speed_m_s must be above the previous')
        self.bad('main_drive_power_curve',
                 [{'roll_surface_speed_m_s': 5.0, 'max_motor_power_w': 0.0}],
                 'main_drive_power_curve[0].max_motor_power_w must be positive')
        self.bad('main_drive_power_curve',
                 [{'roll_surface_speed_m_s': -1.0, 'max_motor_power_w': 1e5}],
                 'roll_surface_speed_m_s must be a finite number >= 0')
        with self.assertRaises(ValueError) as cm:
            ml.validate({'max_separating_force_n': 1e6})
        self.assertIn("missing keys ['provenance']", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            ml.validate(dict(FULL, max_force=1.0))
        self.assertIn("unknown keys ['max_force']", str(cm.exception))

    def test_zero_minimum_accepted_and_absent_is_null(self):
        out = ml.validate({'provenance': 'p', 'exit_reel_tension_range_n': [0, 10]})
        self.assertEqual(out['exit_reel_tension_range_n'], [0.0, 10.0])
        self.assertEqual(sorted(out), sorted(ml.KEYS))
        self.assertTrue(all(out[k] is None for k in ml.KEYS
                            if k not in ('provenance', 'exit_reel_tension_range_n')))
        self.assertEqual(ml.validate({'provenance': 'p', 'bending_force_range_n_per_chock':
                                      [-5.0, -1.0]})['bending_force_range_n_per_chock'],
                         [-5.0, -1.0])

    def test_case_validation_carries_the_key(self):
        c = validate_case(_case(None))
        self.assertIsNone(c['mill_limits'])
        c = validate_case(_case(FULL))
        self.assertEqual(c['mill_limits']['max_separating_force_n'], 5e6)
        v1 = json.loads((SCEN / 'band_diagnosis_thin_gauge_chatter.json').read_text('utf-8'))
        self.assertIsNone(validate_case(v1)['mill_limits'])
        with self.assertRaises(ValueError) as cm:
            validate_case(dict(v1, mill_limits=dict(FULL)))
        self.assertIn('mill_limits', str(cm.exception))

    def test_equipment_limits_shares_six_values(self):
        e = ml.equipment_limits(ml.validate(FULL))
        self.assertIsInstance(e, EquipmentLimits)
        e.validate()
        self.assertEqual((e.max_separating_force_n, e.max_torque_per_work_roll_nm,
                          e.max_roll_mechanical_power_w, e.max_roll_surface_speed_m_s,
                          e.max_entry_reel_tension_n, e.max_exit_reel_tension_n),
                         (5e6, 2e4, 1e6, 20.0, 6e4, 6e4))
        e = ml.equipment_limits(ml.validate({'provenance': 'p'}))
        self.assertIsNone(e.max_entry_reel_tension_n)
        self.assertEqual(e.provenance, 'p')


def _states(q):
    return {'force_n': 1e6, 'forward_slip_fraction': 0.05, 'torque_per_work_roll_nm': q,
            'flags': []}


def _hand_case(limits, coil=True, entry_coil=1.5):
    p = {'entry_thickness_m': 1e-3, 'exit_thickness_m': 0.6e-3, 'width_m': 1.2,
         'work_roll_radius_m': 0.2, 'mean_flow_stress_pa': 2e8, 'friction_coefficient': 0.05,
         'entry_tension_pa': 20e6, 'exit_tension_pa': 25e6, 'exit_speed_m_s': 10.0}
    return {'pass': p, 'schedule': [dict(p, label='S1', exit_speed_m_s=30.0)],
            'kinematics': {'backup_roll_diameter_m': 1.1, 'entry_coil_diameter_m': entry_coil},
            'width_model': ({'coil': {'inner_radius_m': 0.15, 'outer_radius_m': 0.8}}
                            if coil else None),
            'mill_limits': ml.validate(limits)}


class CheckTests(unittest.TestCase):
    def test_equality_is_within_and_margins(self):
        r = ml.check_maximum('separating_force_n', 5e6, 'N', 5e6)
        self.assertEqual((r['status'], r['margin'], r['margin_fraction']), (ml.WITHIN, 0.0, 0.0))
        r = ml.check_maximum('separating_force_n', 6e6, 'N', 5e6)
        self.assertEqual(r['status'], ml.OUTSIDE)
        self.assertAlmostEqual(r['margin_fraction'], -0.2)
        r = ml.check_minimum('exit_reel_tension_n', 1e3, 'N', 1e3)
        self.assertEqual((r['status'], r['margin']), (ml.WITHIN, 0.0))
        r = ml.check_minimum('exit_reel_tension_n', 900.0, 'N', 1e3)
        self.assertEqual(r['status'], ml.BELOW)
        self.assertAlmostEqual(r['margin_fraction'], -0.1)

    def test_zero_minimum_gives_no_fraction(self):
        r = ml.check_minimum('entry_reel_tension_n', 0.0, 'N', 0.0)
        self.assertEqual(r['status'], ml.WITHIN)
        self.assertIsNone(r['margin_fraction'])
        self.assertEqual(r['margin_fraction_status'], 'MINIMUM_IS_ZERO')
        self.assertEqual(r['margin'], 0.0)
        self.assertNotIn('margin_fraction_status',
                         ml.check_minimum('entry_reel_tension_n', 5.0, 'N', 1.0))

    def test_power_curve_not_extrapolated(self):
        curve = ml.validate(FULL)['main_drive_power_curve']
        self.assertEqual(ml.curve_power(curve, 7.0), (6.5e5, None))
        self.assertEqual(ml.curve_power(curve, 2.0), (4e5, None))
        self.assertEqual(ml.curve_power(curve, 12.0), (9e5, None))
        for v, side in ((1.0, 'below'), (13.0, 'above')):
            r = ml.check_power_curve(1e5, v, curve)
            self.assertEqual(r['status'], ml.OUTSIDE_CURVE, side)
            self.assertIsNone(r['limit'])
            self.assertIn('2 m/s to 12 m/s', r['reason'])
            self.assertIn('not extrapolated', r['reason'])
        one = [{'roll_surface_speed_m_s': 25.0, 'max_motor_power_w': 6.5e5}]
        self.assertEqual(ml.curve_power(one, 0.0), (6.5e5, None))
        self.assertEqual(ml.curve_power(one, 25.0), (6.5e5, None))
        self.assertIsNone(ml.curve_power(one, 25.1)[0])
        r = ml.check_power_curve(7e5, 10.0, one)
        self.assertEqual((r['status'], r['check'], r['limit']), (ml.OUTSIDE, 'power_curve',
                                                                  6.5e5))

    def test_regenerative_torque_and_pass_without_bite(self):
        case = _hand_case(FULL)
        states = [('case pass', case['pass'], _states(-500.0), 'hitchcock', None),
                  ('S1', case['schedule'][0], None, None, 'slab evaluation failed')]
        sec = ml.section(case, states, {})
        regen, nob = sec['passes']
        st = {c['quantity'] + '.' + c['check']: c['status'] for c in regen['checks']}
        for k in ('torque_per_work_roll_nm.maximum', 'roll_mechanical_power_w.maximum',
                  'motor_power_w.power_curve'):
            self.assertEqual(st[k], ml.REGENERATIVE)
        self.assertEqual(st['separating_force_n.maximum'], ml.WITHIN)
        self.assertLess(regen['roll_mechanical_power_w'], 0)
        self.assertAlmostEqual(regen['motor_power_w'], regen['roll_mechanical_power_w'] / 0.9)
        st = {c['quantity'] + '.' + c['check']: c for c in nob['checks']}
        for k in ('separating_force_n.maximum', 'torque_per_work_roll_nm.maximum',
                  'roll_mechanical_power_w.maximum', 'motor_power_w.power_curve'):
            self.assertEqual(st[k]['status'], ml.NO_BITE)
            self.assertIn('slab evaluation failed', st[k]['reason'])
        # without a slip the roll speed is the exit speed (L-BITE-04), and it is checked
        self.assertEqual(nob['roll_surface_speed_m_s'], 30.0)
        self.assertIn(ml.SLIP_UNKNOWN_FLAG, nob['flags'])
        self.assertEqual(st['roll_surface_speed_m_s.maximum']['status'], ml.OUTSIDE)
        self.assertEqual(st['exit_speed_m_s.maximum']['status'], ml.OUTSIDE)
        self.assertEqual(nob['pass_status'], 'SOME_OUTSIDE')
        self.assertEqual(nob['bite_status'], 'NO_BITE')
        self.assertIn(ml.EXCEEDED_FLAG, sec['flags'])
        self.assertNotIn(ml.DRIVE_LOSS_FLAG, sec['flags'])
        json.dumps(sec, allow_nan=False)

    def test_large_slip_uses_the_roll_gap_slip(self):
        # Phase 4 research, appendix item 1: power is torque times the roll speed of the roll
        # gap's own slip at any value; a slip of 0.5 or more is only flagged (L-BITE-04)
        case = _hand_case(FULL)
        st = dict(_states(500.0), forward_slip_fraction=0.6,
                  flags=[ml.LARGE_SLIP_BITE_FLAG])
        sec = ml.section(case, [('case pass', case['pass'], st, 'experimental_mattress',
                                 None)], {})
        x = sec['passes'][0]
        self.assertAlmostEqual(x['roll_surface_speed_m_s'], 10.0 / 1.6)
        self.assertEqual(sorted(x['flags']),
                         sorted([ml.SLIP_HALF_OR_MORE_FLAG, ml.LARGE_SLIP_POWER_FLAG]))
        self.assertIn(ml.LARGE_SLIP_POWER_FLAG, sec['flags'])
        self.assertNotIn(ml.SLIP_HALF_OR_MORE_FLAG, sec['flags'])   # a per-pass flag
        self.assertAlmostEqual(x['roll_mechanical_power_w'], 2 * 500.0 * (10.0 / 1.6) / 0.2)
        self.assertIn(ml.SLIP_HALF_OR_MORE_FLAG, FLAGS)
        for s in FLAGS[ml.SLIP_HALF_OR_MORE_FLAG]:
            self.assertIsNone(BAD_TOKENS.search(s))
        # just below 0.5: the same formula, no flag
        q, fl = ml.pass_quantities(case, case['pass'], dict(st, forward_slip_fraction=0.4999),
                                   1.0)
        self.assertAlmostEqual(q['roll_surface_speed_m_s'], 10.0 / 1.4999)
        self.assertNotIn(ml.SLIP_HALF_OR_MORE_FLAG, fl)
        # L1: a slip of -1 or less gives no positive roll speed and is refused by name
        with self.assertRaises(ValueError) as cm:
            ml.pass_quantities(case, case['pass'], dict(st, forward_slip_fraction=-1.0), 1.0)
        self.assertIn('no positive roll surface speed', str(cm.exception))

    def test_power_continuous_where_the_slip_crosses_half(self):
        # Phase 4 research, appendix item 1 (prototypes/phase4-research/repo/
        # p13_slip_half_power_step.py): 41.6 um entry, friction 0.04, the experimental mattress
        # model of the mill-data demo; before the correction the roll power stepped up by the
        # factor 1 + slip (about 1.5) between 49.7 % and 49.8 % reduction
        from physicroll import band_diagnosis as bd
        case = validate_case(json.loads((SCEN / 'band_diagnosis_mill_data.json').read_text(
            encoding='utf-8')))
        cache, p = bd._BiteCache(case), case['pass']
        h0, y = 41.6e-6, 178e6
        rows = []
        for red in (0.495, 0.497, 0.498, 0.500):
            src = {'entry_thickness_m': h0, 'exit_thickness_m': h0 * (1 - red),
                   'mean_flow_stress_pa': y, 'friction_coefficient': 0.04,
                   'entry_tension_pa': 0.20 * y, 'exit_tension_pa': 0.23 * y,
                   'exit_speed_m_s': 13.0}
            st = cache.state(bd.BitePass(h0, src['exit_thickness_m'], p['width_m'],
                                         p['work_roll_radius_m'], y, 0.04,
                                         src['entry_tension_pa'], src['exit_tension_pa']),
                             'mattress')
            q, fl = ml.pass_quantities(case, src, st, 1.0)
            rows.append((st['forward_slip_fraction'], q['roll_mechanical_power_w'],
                         q['motor_power_w'], q['roll_surface_speed_m_s'], fl))
        slips = [r[0] for r in rows]
        self.assertLess(slips[1], 0.5)
        self.assertGreaterEqual(slips[2], 0.5)
        for (f, *_, fl) in rows:
            self.assertEqual(ml.SLIP_HALF_OR_MORE_FLAG in fl, f >= 0.5)
        for a, b in zip(rows, rows[1:]):
            for k in (1, 2):
                self.assertLess(abs(b[k] / a[k] - 1), 0.02)
            self.assertLess(abs(b[3] / a[3] - 1), 0.02)

    def test_case_wide_coil_and_statuses(self):
        case = _hand_case(dict(FULL, spool_diameters_m=[0.3 + 2e-7, 0.6]))
        sec = ml.section(case, [('case pass', case['pass'], _states(1e3), 'hitchcock', None)],
                         {})
        cw = {c['quantity'] + '.' + c['check']: c for c in sec['case_wide']['checks']}
        mass = 2700.0 * 3.141592653589793 * (0.8 ** 2 - 0.15 ** 2) * 1.2
        self.assertAlmostEqual(sec['case_wide']['coil']['exit_coil_mass_kg'], mass)
        self.assertEqual(cw['exit_coil_mass_kg.maximum']['status'], ml.WITHIN)
        self.assertEqual(cw['exit_coil_core_diameter_m.spool']['status'], ml.FITS)
        self.assertEqual(cw['entry_coil_mass_kg.maximum']['status'], ml.ENTRY_MASS_UNKNOWN)
        self.assertEqual(cw['bending_force_n_per_chock.range']['status'], ml.NO_MODEL)
        self.assertIn('needs width_model.roll_stack', cw['bending_force_n_per_chock.range'][
            'reason'])
        self.assertEqual(cw['work_roll_diameter_m.minimum']['status'], ml.WITHIN)
        self.assertEqual(cw['backup_roll_diameter_m.minimum']['status'], ml.WITHIN)
        self.assertIn(ml.DENSITY_FLAG, sec['flags'])
        self.assertEqual(sec['case_wide']['status'], 'WITHIN_WHERE_EVALUATED')
        case = _hand_case(dict(FULL, spool_diameters_m=[0.5], work_roll_diameter_range_m=[0.5,
                                                                                         0.6]))
        sec = ml.section(case, [], {})
        cw = {c['quantity'] + '.' + c['check']: c for c in sec['case_wide']['checks']}
        self.assertEqual(cw['exit_coil_core_diameter_m.spool']['status'], ml.NO_SPOOL)
        self.assertEqual(cw['work_roll_diameter_m.minimum']['status'], ml.BELOW)
        self.assertIn(ml.CASE_WIDE_FLAG, sec['flags'])
        self.assertEqual(sec['case_wide']['status'], 'SOME_OUTSIDE')
        sec = ml.section(_hand_case(FULL, coil=False, entry_coil=None), [], {})
        cw = {c['quantity'] + '.' + c['check']: c for c in sec['case_wide']['checks']}
        for k in ('exit_coil_mass_kg.maximum', 'exit_coil_outer_diameter_m.maximum',
                  'entry_coil_outer_diameter_m.maximum', 'exit_coil_core_diameter_m.spool'):
            self.assertEqual(cw[k]['status'], ml.COIL_NOT_ENTERED, k)
        self.assertNotIn(ml.DENSITY_FLAG, sec['flags'])

    def test_pass_status_words(self):
        w = {'status': ml.WITHIN}
        self.assertEqual(ml.pass_status([w, w]), 'ALL_EVALUATED_WITHIN')
        self.assertEqual(ml.pass_status([w, {'status': ml.NOT_ENTERED}]),
                         'WITHIN_WHERE_EVALUATED')
        self.assertEqual(ml.pass_status([{'status': ml.NOT_ENTERED}]), 'NONE_EVALUATED')
        self.assertEqual(ml.pass_status([w, {'status': ml.BELOW}]), 'SOME_OUTSIDE')
        sec = ml.section(_hand_case({'provenance': 'p'}), [], {})
        self.assertEqual(sec['case_wide']['status'], 'NONE_EVALUATED')
        self.assertIn(ml.DRIVE_LOSS_FLAG, sec['flags'])

    def test_sentences_for_every_status_are_plain(self):
        seen, texts = set(), []
        for limits, cw_kw in ((FULL, {}), ({'provenance': 'p'}, {}),
                              (dict(FULL, spool_diameters_m=[0.5]), {'coil': False}),
                              (dict(FULL, spool_diameters_m=[0.5]), {})):
            case = _hand_case(limits, **cw_kw)
            states = [('case pass', case['pass'], _states(-5.0), 'hitchcock', None),
                      ('S1', case['schedule'][0], None, 'supplied', 'supplied values')]
            sec = ml.section(case, states, {})
            json.dumps(sec, allow_nan=False)
            for x in sec['passes']:
                seen.update(c['status'] for c in x['checks'])
            seen.update(c['status'] for c in sec['case_wide']['checks'])
            texts += ml.all_sentences(sec)
        curve = ml.validate(FULL)['main_drive_power_curve']
        undecided = {'status': 'COMPUTED', 'bending': {
            'status': 'NOT_FOUND_IN_RANGE',
            'sentence': 'No bending in the range searched takes out the order-2 flatness.'}}
        extra = [ml.check_power_curve(1.0, 50.0, curve),
                 ml.check_minimum('exit_reel_tension_n', 1.0, 'N', 2.0),
                 ml.check_minimum('entry_reel_tension_n', 0.0, 'N', 0.0),
                 # SPEC23 package 3: the roll stack's bending row when no level decides
                 ml.bending_row([-1e5, 1e5], {'pointwise': undecided, 'kernel': undecided})]
        seen.update(c['status'] for c in extra)
        texts += [c['reason'] for c in extra]
        self.assertEqual(sorted(seen), sorted(ml.CHECK_STATUSES))
        for t in texts:
            self.assertIsNone(BAD_TOKENS.search(t), t)
            self.assertFalse(any(w in t.lower() for w in FORBIDDEN), t)

    def test_flag_sentences(self):
        for f in ml.TOP_FLAGS:
            self.assertIn(f, FLAGS)
            for t in FLAGS[f]:
                self.assertFalse(any(w in t.lower() for w in FORBIDDEN), t)


class MillDataDemoTests(unittest.TestCase):
    """The committed mill-data demo (regenerated by the band CLI; reading it is cheap)."""
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((ART / 'mill-data-demo.result.json').read_text(encoding='utf-8'))
        cls.m = cls.r['mill_limits']

    def test_planner_table(self):
        # SPEC23 package 1, worked numbers (p3a/limits.py): force kN, torque N m, slip, V_r
        # m/s, P_roll kW, entry / exit reel N; the case pass equals F1
        table = {'case pass': (1150.3, 633.1, 0.1896, 10.928, 102.50, 2100, 1440),
                 'S1': (851.1, 1807.8, 0.0453, 9.089, 243.41, 9360, 5670),
                 'S2': (734.7, 899.8, 0.0664, 9.846, 131.26, 5184, 3774),
                 'S3': (883.7, 814.8, 0.0934, 10.518, 126.96, 3468, 2340),
                 'F1': (1150.3, 633.1, 0.1896, 10.928, 102.50, 2100, 1440),
                 'F2': (1843.3, 541.3, 0.3079, 7.646, 61.32, 1368, 907),
                 'ALT1': (1785.2, 940.6, 0.3148, 9.887, 137.78, 2100, 1200),
                 'ALT2': (7425.3, 496.6, 0.4219, 7.033, 51.74, 1140, 605)}
        self.assertEqual(len(self.m['passes']), 8)
        for x in self.m['passes']:
            want = table[x['label'].split(' ')[0] if x['label'] != 'case pass' else 'case pass']
            got = (x['force_n'] / 1e3, x['torque_per_work_roll_nm'], x['forward_slip_fraction'],
                   x['roll_surface_speed_m_s'], x['roll_mechanical_power_w'] / 1e3,
                   x['entry_reel_tension_n'], x['exit_reel_tension_n'])
            for g, w in zip(got, want):
                # the planner's values are rounded: within half a unit of their last digit
                digits = len(str(w).split('.')[1]) if isinstance(w, float) else 0
                self.assertLessEqual(abs(g - w), 0.5 * 10 ** -digits + 1e-9,
                                     (x['label'], g, w))
        # Phase 4 research, appendix item 4: the exit coil wound from the 1.0 m entry coil on
        # the same 0.3 m core (pi*(0.5^2 - 0.15^2)*1.2*2700 kg)
        self.assertAlmostEqual(self.m['case_wide']['coil']['exit_coil_mass_kg'], 2315.67, 1)
        self.assertEqual(self.m['case_wide']['coil']['exit_coil_outer_diameter_m'], 1.0)
        self.assertEqual(self.m['case_wide']['coil']['entry_coil_outer_diameter_m'], 1.0)
        self.assertEqual(self.m['case_wide']['coil']['exit_coil_core_diameter_m'], 0.3)

    def test_demo_statuses(self):
        st = {}
        for x in self.m['passes']:
            name = x['label'].split(' ')[0]
            for c in x['checks']:
                if c['status'] not in (ml.WITHIN, ml.NOT_ENTERED):
                    st[(name, c['quantity'], c['check'])] = c['status']
        want = {('ALT2', 'separating_force_n', 'maximum'): ml.OUTSIDE}
        for p in ('case', 'F1', 'F2', 'ALT1', 'ALT2'):
            want[(p, 'exit_reel_tension_n', 'minimum')] = ml.BELOW
        for p in ('S1', 'S2'):
            want[(p, 'entry_reel_tension_n', 'maximum')] = ml.OUTSIDE
            want[(p, 'exit_reel_tension_n', 'maximum')] = ml.OUTSIDE
        self.assertEqual(st, want)
        force = next(c for c in self.m['passes'][-1]['checks']
                     if c['quantity'] == 'separating_force_n')
        self.assertAlmostEqual(force['margin'] / 1e3, -1455.3, 1)
        self.assertEqual(sorted(self.m['flags']), sorted(
            [ml.CHECKED_FLAG, ml.EXCEEDED_FLAG, ml.REEL_BELOW_FLAG, ml.DRIVE_LOSS_FLAG,
             ml.DENSITY_FLAG, ml.LARGE_SLIP_POWER_FLAG]))
        for f in self.m['flags']:
            self.assertIn(f, self.r['flags'])
        cw = {c['quantity'] + '.' + c['check']: c['status'] for c in
              self.m['case_wide']['checks']}
        # SPEC23 package 3: the demo carries width_model.roll_stack, so the bending row is the
        # bending for a flat low-order profile per level against the range (was NO_MODEL)
        self.assertEqual(cw['bending_force_n_per_chock.range'], ml.WITHIN)
        self.assertEqual(cw['work_roll_diameter_m.maximum'], ml.WITHIN)
        self.assertEqual(self.m['equipment_limits']['max_exit_reel_tension_n'], 2485.0)

    def test_power_balance_identity(self):
        heat = self.r['process']['heating']
        rows = {x['label']: x for x in [heat['operating']] + heat['schedule']}
        b = self.r['inputs']['pass']['width_m']
        srcs = dict([('case pass', self.r['inputs']['pass'])]
                    + [(s['label'], s) for s in self.r['inputs']['schedule']])
        for x in self.m['passes']:
            h, s = rows[x['label']], srcs[x['label']]
            ref = ((h['plastic_power_per_width_w_m'] + h['friction_power_per_width_w_m']) * b
                   - (s['exit_tension_pa'] * s['exit_thickness_m'] * s['exit_speed_m_s']
                      - s['entry_tension_pa'] * s['entry_thickness_m']
                      * s['exit_speed_m_s'] * s['exit_thickness_m'] / s['entry_thickness_m'])
                   * b)
            self.assertLess(abs(x['roll_mechanical_power_w'] / ref - 1), 1e-4, x['label'])
            self.assertEqual(x['power_balance']['status'], 'AGREES_WITHIN_TOLERANCE')

    def test_report_block(self):
        html = (ART / 'mill-data-demo.report.html').read_text(encoding='utf-8')
        i = html.index('<h3>Mill limits</h3>')
        block = html[i:html.index('</section>', i)]
        self.assertIn('BELOW THE MINIMUM', block)
        self.assertIn('ABOVE THE LIMIT', block)
        self.assertNotIn('n/a', block)
        for t in ml.all_sentences(self.m):
            self.assertIsNone(BAD_TOKENS.search(t), t)

    def test_v1_results_carry_the_entry_and_render_the_same(self):
        for name in ('thin-gauge-chatter-demo', 'bearing-order-demo'):
            r = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
            self.assertEqual(r['case_schema'], 'physicroll.band_case.v1')
            self.assertEqual(r['mill_limits']['status'], 'NOT_SUPPLIED')
            self.assertIsNone(r['inputs']['mill_limits'])
            old = copy.deepcopy(r)
            del old['mill_limits'], old['inputs']['mill_limits']
            # the committed page is unchanged by this package (git); rendering the loaded
            # result with and without the entry gives the same page
            html = (ART / f'{name}.report.html').read_text(encoding='utf-8')
            self.assertNotIn('Mill limits', html)
            self.assertEqual(render_band_report(r), render_band_report(old), name)


class AdditiveTests(unittest.TestCase):
    """One coarse diagnose with the record and one without (derived bites, one schedule pass)."""
    @classmethod
    def setUpClass(cls):
        cls.without = diagnose(_case(None))
        cls.with_ = diagnose(_case(FULL))
        cls.supplied = diagnose(_case(FULL, override=True))

    def test_only_the_new_entry_and_its_flags_differ(self):
        a, b = self.without, self.with_
        self.assertEqual(a['mill_limits']['status'], 'NOT_SUPPLIED')
        self.assertEqual(b['mill_limits']['status'], ml.STATUS)
        self.assertEqual(sorted(set(a) ^ set(b)), [])
        for k in a:
            if k in ('inputs', 'mill_limits', 'flags'):
                continue
            self.assertIsNone(first_difference(a[k], b[k]), k)
        self.assertEqual(sorted(set(b['flags']) - set(a['flags'])),
                         sorted(f for f in b['mill_limits']['flags'] if f in ml.TOP_FLAGS))
        self.assertEqual(sorted(set(a['flags']) - set(b['flags'])), [])
        self.assertEqual([(h['id'], h['score'], h['standing'], h['rank'])
                          for h in a['hypotheses']],
                         [(h['id'], h['score'], h['standing'], h['rank'])
                          for h in b['hypotheses']])
        self.assertEqual(a['bite_derivations'], b['bite_derivations'])
        json.dumps(b, allow_nan=False)

    def test_derived_passes_and_power_balance(self):
        m = self.with_['mill_limits']
        self.assertEqual([x['label'] for x in m['passes']], ['case pass', 'P0'])
        for x in m['passes']:
            self.assertEqual(x['bite_model'], 'hitchcock')
            self.assertEqual(x['bite_status'], 'NOMINAL_STATE_READ')
            self.assertEqual(x['power_balance']['status'], 'AGREES_WITHIN_TOLERANCE')
        case_force = self.with_['bite']['separating_force_n']
        self.assertAlmostEqual(m['passes'][0]['force_n'] / case_force, 1.0, places=6)
        sweep = self.with_['schedule_sweep']['rows'][0]['separating_force_n']
        self.assertAlmostEqual(m['passes'][1]['force_n'] / sweep, 1.0, places=6)

    def test_supplied_bite_is_not_read(self):
        m = self.supplied['mill_limits']
        case = m['passes'][0]
        self.assertEqual(case['bite_model'], 'supplied')
        self.assertIsNone(case['force_n'])
        self.assertIn('carries no torque', case['no_bite_reason'])
        st = {c['quantity']: c['status'] for c in case['checks'] if c['check'] != 'minimum'}
        self.assertEqual(st['separating_force_n'], ml.NO_BITE)
        self.assertEqual(st['torque_per_work_roll_nm'], ml.NO_BITE)
        self.assertEqual(m['passes'][1]['bite_status'], 'NOMINAL_STATE_READ')

    def test_failure_stays_in_the_section(self):
        from physicroll import band_diagnosis as bd
        r = copy.deepcopy(self.with_)
        r['schedule_sweep'] = None
        bad = bd._mill_limits(dict(validate_case(_case(FULL)), mill_limits={'broken': 1}),
                              r, None, 'no bite', None)
        self.assertEqual(bad['status'], 'FAILED')
        self.assertTrue(bad['error'].startswith('mill_limits:'))


if __name__ == '__main__':
    unittest.main()
