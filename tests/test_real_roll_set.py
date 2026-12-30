"""SPEC30 package 9: the rolls in the mill today; two backup rolls in the mark rules.

Three quick diagnosis runs of the realistic-header worked example with the audit's R16
observation (transverse marks once per revolution of a 0.72 m backup roll, seen at 10 and
13 m/s), at most three at once in a spawn pool: one backup-roll diameter of 0.75 m (today), a
roll set of 0.75 / 0.72 m (the kinematics then carry their mean, one source) and a roll set of
two equal rolls. Pinned against the planner's prototype [RM 3]
(``prototypes/real-machine/real_machine.out``): 0.75 m alone contradicts with a mismatch of
4.17 % and scores 3; with both rolls tested the bottom roll supports with 0.00 % and the score is
8 (both changed since, with the foil model's slip no longer taken as exact); no other score moves; the leading three are the same. An equal pair gives the result without
a roll set except the echo. Validation without the engine. Without a roll set nothing changes:
every committed result regenerates byte for byte (hand back of package 9)."""
import copy
import json
import multiprocessing
from pathlib import Path
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_signatures as bs
from physicroll.band_plain import apply_profile

ROOT = Path(__file__).resolve().parents[1]
SECOND_BUR_M = 0.72
ROLL_SET = {'backup_roll_diameters_m': [0.75, 0.72], 'work_roll_diameters_m': None,
            'ground_on': '2026-12-01', 'provenance': 'test: synthetic, not a mill'}


def _raw():
    return json.loads((ROOT / 'scenarios' / 'band_diagnosis_realistic_header.json')
                      .read_text(encoding='utf-8'))


def _r16(c):
    """The audit's R16 observation: marks once per revolution of a 0.72 m backup roll."""
    r = json.loads((ROOT / 'artifacts' / 'band_diagnosis' / 'realistic-header-demo.result.json')
                   .read_text(encoding='utf-8'))
    h = next(x for x in r['hypotheses'] if x['id'] == 'backup_roll_borne_marks')
    pitch = (h['model_prediction']['pitch_one_mark_m'] * SECOND_BUR_M
             / h['model_prediction']['roll_diameter_m'])
    o = c['observation']
    o.update({'orientation': 'transverse', 'faces': 'one', 'first_seen': 'bite_exit',
              'band_positions_across_width_m': [],
              'pitch_observations': [{'exit_speed_m_s': 10.0, 'pitch_m': pitch},
                                     {'exit_speed_m_s': 13.0, 'pitch_m': pitch}],
              'disappears_after_work_roll_change': False})
    for k in ('lengthwise_continuity', 'intermittent_duration_s', 'positions_repeat_across_coils',
              'positions_change_after_work_roll_change', 'changes_with_coolant_zone_switching',
              'appearance', 'visible_only_after_tension_release',
              'changes_after_roll_wiper_cleaning', 'tracks_speed_changes'):
        o[k] = None
    return c


def _cases():
    one = _r16(_raw())
    two = copy.deepcopy(one)
    two['roll_set'] = copy.deepcopy(ROLL_SET)
    two['kinematics']['backup_roll_diameter_m'] = 0.735          # the mean (one source)
    same = copy.deepcopy(one)
    same['roll_set'] = dict(copy.deepcopy(ROLL_SET), backup_roll_diameters_m=[0.75, 0.75])
    return {'one': one, 'two': two, 'same': same}


def _run(item):
    name, case = item
    from physicroll import band_diagnosis as bd_
    from physicroll.band_plain import apply_profile as ap
    case, _ = ap(case, 'quick')
    return name, json.loads(bd_.result_json(bd_.diagnose(copy.deepcopy(case))))


def _bur(r):
    h = next(x for x in r['hypotheses'] if x['id'] == 'backup_roll_borne_marks')
    mark = next(e for e in h['evidence'] if e['criterion'].startswith('pitch = pi*D_b'))
    return h, mark


class TwoBackupRolls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = multiprocessing.get_context('spawn')
        with ctx.Pool(3) as pool:
            cls.r = dict(pool.map(_run, list(_cases().items())))

    def test_pins(self):
        h, mark = _bur(self.r['one'])
        # issue 100 (item 14): between no slip and the model's slip, which is not reliable here
        self.assertEqual((mark['verdict'], mark['weight']), ('SUPPORTS', 'weak'))
        self.assertIn('mismatch 4.17%', mark['observed'])
        self.assertEqual(h['score'], 6)
        h, mark = _bur(self.r['two'])
        # council review of 2026-12-29 (finding 3): with a slip that is not reliable the spacing
        # lies in the range of both rolls and cannot tell them apart (with a slip that is, it can:
        # ``test_council_findings``)
        self.assertEqual((mark['verdict'], mark['weight']), ('SUPPORTS', 'weak'))
        self.assertIn('(the top backup roll, D 0.75 m)', mark['criterion'])
        self.assertEqual(h['score'], 6)
        pr = h['model_prediction']
        self.assertEqual(pr['roll_used'], 'top')
        self.assertEqual([(x['roll'], x['verdict'], x['fit']) for x in pr['per_roll']],
                         [('top', 'SUPPORTS', 'within_slip_range'),
                          ('bottom', 'SUPPORTS', 'within_slip_range')])

    def test_no_other_score_moves(self):
        a = {h['id']: h['score'] for h in self.r['one']['hypotheses']}
        b = {h['id']: h['score'] for h in self.r['two']['hypotheses']}
        moved = {k: (a[k], b[k]) for k in a if a[k] != b[k]}
        self.assertEqual(moved, {})
        self.assertEqual([h['id'] for h in self.r['one']['hypotheses'][:3]],
                         [h['id'] for h in self.r['two']['hypotheses'][:3]])

    def test_result_block(self):
        rs = self.r['two']['roll_set']
        self.assertEqual(rs['mean_backup_roll_diameter_m'], 0.735)
        self.assertEqual([m['mark'] for m in rs['marks']], [bd.BACKUP_PAIR_MARK])
        self.assertAlmostEqual(rs['equal_compliance_backup_roll_diameter_m'] / 0.735 - 1,
                               -0.00104, delta=0.00001)
        self.assertIn('the mark rules test each roll', ' '.join(rs['sentences']))
        self.assertNotIn('roll_set', self.r['one'])

    def test_equal_pair_is_today(self):
        a, b = copy.deepcopy(self.r['one']), copy.deepcopy(self.r['same'])
        b.pop('roll_set')
        b['inputs'].pop('roll_set')
        self.assertEqual(a, b)


class Validation(unittest.TestCase):
    def bad(self, change, text):
        raw = _raw()
        raw['roll_set'] = copy.deepcopy(ROLL_SET)
        raw['kinematics']['backup_roll_diameter_m'] = 0.735
        change(raw)
        with self.assertRaises(ValueError) as cm:
            bd.validate_case(raw)
        self.assertIn(text, str(cm.exception))

    def test_one_source(self):
        self.bad(lambda c: c['kinematics'].update(backup_roll_diameter_m=0.75),
                 'roll_set gives 0.735 m for kinematics.backup_roll_diameter_m')
        self.bad(lambda c: c['roll_set'].update(work_roll_diameters_m=[0.27, 0.28]),
                 'for pass.work_roll_radius_m')
        self.bad(lambda c: c['roll_set'].update(backup_roll_diameters_m=[0.75]),
                 '[top, bottom]')
        self.bad(lambda c: c['roll_set'].update(ground_on='first of December'), 'ISO date')
        self.bad(lambda c: c['roll_set'].pop('provenance'), 'missing keys')
        self.bad(lambda c: c['roll_set'].update(backup_roll_diameters_m=[0.2, 0.2]),
                 'at least the larger work roll')

    def test_kept_only_when_entered(self):
        self.assertNotIn('roll_set', bd.validate_case(_raw()))
        raw = _raw()
        raw['roll_set'] = {'backup_roll_diameters_m': [0.75, 0.75], 'provenance': 'p'}
        v = bd.validate_case(raw)
        self.assertEqual(v['roll_set'], {'work_roll_diameters_m': None,
                                         'backup_roll_diameters_m': [0.75, 0.75],
                                         'provenance': 'p'})

    def test_work_pair_mark(self):
        for gap_um, marked in ((60, True), (40, False)):
            raw = _raw()
            w = [0.27, 0.27 + gap_um * 1e-6]
            raw['roll_set'] = {'work_roll_diameters_m': w,
                               'backup_roll_diameters_m': [0.75, 0.75], 'provenance': 'p'}
            raw['pass']['work_roll_radius_m'] = (w[0] + w[1]) / 4
            v = bd.validate_case(raw)
            marks = [m['mark'] for m in bd.roll_set_block(v)['marks']]
            self.assertEqual(bd.WORK_PAIR_MARK in marks, marked, gap_um)

    def test_mill_limit_rows(self):
        from physicroll import mill_limits as ml
        raw = _raw()
        raw['roll_set'] = copy.deepcopy(ROLL_SET)
        raw['kinematics']['backup_roll_diameter_m'] = 0.735
        v = bd.validate_case(raw)
        lim = {k: None for k in ml.KEYS}
        lim.update(work_roll_diameter_range_m=[0.2, 0.3], backup_roll_diameter_range_m=[0.73, 0.8])
        rows = ml.case_wide_checks(v, lim, ml.coil_quantities(v))
        bur = [r for r in rows if r['quantity'] == 'backup_roll_diameter_m']
        self.assertEqual([(r['roll'], r['check'], r['value']) for r in bur],
                         [('top', 'minimum', 0.75), ('top', 'maximum', 0.75),
                          ('bottom', 'minimum', 0.72), ('bottom', 'maximum', 0.72)])
        self.assertTrue(bur[2]['reason'].startswith('The bottom roll. '))
        self.assertEqual(len([r for r in rows if r['quantity'] == 'work_roll_diameter_m']), 2)

    def test_catalogue(self):
        raw = _raw()
        raw['roll_set'] = copy.deepcopy(ROLL_SET)
        raw['kinematics']['backup_roll_diameter_m'] = 0.735
        v = bd.validate_case(raw)
        ids = [e['id'] for e in bs.source_catalogue(bd._mill(v), 10.0, 0.1)]
        self.assertIn('backup_roll_1x:top', ids)
        self.assertIn('backup_roll_1x:bottom', ids)
        self.assertNotIn('backup_roll_1x', ids)
        ids = [e['id'] for e in bs.source_catalogue(bd._mill(bd.validate_case(_raw())), 10.0,
                                                    0.1)]
        self.assertIn('backup_roll_1x', ids)


if __name__ == '__main__':
    unittest.main()
