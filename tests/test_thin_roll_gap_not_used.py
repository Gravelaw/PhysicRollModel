"""SPEC29 package 11, ruling B: a roll gap from the thin-pass fallback that is marked not
credible is shown with its marks and not used. Moved out of ``tests/test_thin_roll_gap.py``
unchanged (the module ran above 50 s): one full set-up run of that module's two-pass fixture,
about 35 s.
"""
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import thin_gauge as tg

from tests.test_thin_roll_gap import two_pass_fixture


class NotCredibleFallbackNotUsed(unittest.TestCase):
    """SPEC29 package 11, ruling B: a roll gap from the thin-pass fallback that is marked not
    credible is shown with its marks and not used by the mill-limit check, the thermal check,
    the set-up check's rows of that pass and the recipe search (before the package such a pass
    had no roll gap at all). One full set-up run of the two-pass fixture (13.8 -> 8 µm at
    friction 0.03, 15.5 kN/mm) on the set-up demo's mill, which has a mill force limit."""

    @classmethod
    def setUpClass(cls):
        c = two_pass_fixture()
        c['setup_check']['recipe'] = None
        cls.r = bd.diagnose(c, path='setup')

    def test_the_fallback_is_shown_and_listed_not_used(self):
        r = self.r
        self.assertIn(bp.HALF_SPACE_FLAG, r['bite']['flags'])
        self.assertEqual(r['case_bite_credibility']['mark'], bd.CREDIBILITY_OUTSIDE)
        nu = {x['label']: x['reason'] for x in r['foil_regime']['thin_fallback_not_used']}
        self.assertEqual(nu, {'case pass': tg.FALLBACK_NOT_USED_REASON,
                              'T2 0.0138->0.008 mm': tg.FALLBACK_NOT_USED_REASON})

    def test_mill_limit_check_reads_no_roll_gap(self):
        ml = self.r['mill_limits']
        for p in ml['passes']:
            if p['label'] in ('case pass', 'T2 0.0138->0.008 mm'):
                self.assertEqual(p['bite_status'], 'NO_BITE')
                self.assertEqual(p['no_bite_reason'], tg.FALLBACK_NOT_USED_REASON)
                self.assertIsNone(p['force_n'])
                for c in p['checks']:
                    if c['quantity'] in ('separating_force_n', 'torque_per_work_roll_nm',
                                         'roll_mechanical_power_w', 'motor_power_w'):
                        self.assertNotIn(c['status'], ('WITHIN_DECLARED_LIMIT',
                                                       'OUTSIDE_DECLARED_LIMIT'))
                        if c.get('limit') is not None:      # an entered limit: the reason
                            self.assertIn(tg.FALLBACK_NOT_USED_REASON, c['reason'])
        for x in ml['summary']:
            self.assertNotEqual(x['pass'], 'T2 0.0138->0.008 mm')

    def test_thermal_check_reads_no_temperature(self):
        for t in self.r['thermal_check']['strip_exit_temperatures']:
            if t['label'] in ('case pass', 'T2 0.0138->0.008 mm'):
                self.assertIsNone(t['value'])
                self.assertEqual(t['verdict'], 'NOT_ASSESSABLE')
                self.assertEqual(t['reason'], tg.FALLBACK_NOT_USED_REASON)

    def test_set_up_rows_of_the_pass_read_not_used(self):
        s = self.r['setup_check']
        p = next(x for x in s['passes'] if x['label'] == 'T2 0.0138->0.008 mm')
        rows = {x['class_id']: x for x in p['rows']}
        seen = 0
        for cid in ('mill_force', 'mill_torque', 'mill_power', 'chatter', 'fire'):
            if cid in rows:
                seen += 1
                self.assertEqual(rows[cid]['status'], 'NOT_ASSESSABLE', cid)
                self.assertEqual(rows[cid]['reason'], tg.FALLBACK_NOT_USED_REASON, cid)
                self.assertIsNone(rows[cid].get('margin'), cid)
        self.assertGreaterEqual(seen, 3)
        for x in p['rows']:
            if x['class_id'] in ('mill_force', 'mill_torque', 'mill_power', 'chatter'):
                self.assertNotIn(x['status'], ('WITHIN_LIMIT', 'OUTSIDE_LIMIT'))

    def test_recipe_search_reads_no_roll_gap(self):
        from physicroll import recipe_search as rs
        eff = bd.validate_case(two_pass_fixture())
        ev = rs.PassEvaluator(eff, {'friction': {'value': 0.03}, 'friction_source': 'x',
                                    'mill_limits': eff['mill_limits'], 'eta': 1.0,
                                    'blocking': []}, friction_factor=1.0)
        ev.mu = 0.03
        src = dict(eff['pass'])
        out = ev.evaluate(None, None, src=src)
        self.assertEqual(out['refused'], tg.FALLBACK_NOT_USED_REASON)
        self.assertFalse([c for c in out['checks'] if c.get('tier') == 'entered_mill_limits'
                          and c.get('status') in ('WITHIN_LIMIT', 'OUTSIDE_LIMIT')])


if __name__ == '__main__':
    unittest.main()
