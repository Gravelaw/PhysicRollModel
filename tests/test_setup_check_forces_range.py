"""SPEC26 package 2 review: the friction range the logged force allows, row by row.

Split out of ``tests/test_setup_check_forces.py`` at the end of SPEC27 (section E item 1: a
module above 50 s is split; every test kept unchanged). The engine fixture, its two runs and the
helpers stay in that module; ``setUpModule`` is imported from it, so this module runs the same
two runs once more for itself.
"""
import copy
import json
import unittest
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_process as bp
from physicroll import band_report as brep
from physicroll import setup_check as sc
from tests.test_setup_check_forces import MU, R, by_code, clean, fixture, kind
from tests.test_setup_check_forces import setUpModule  # noqa: F401  (the shared engine runs)


class FrictionRangeRowsTest(unittest.TestCase):
    """The review's rule: a row's status is stated only where it holds over the friction range
    the logged force allows; each touching pass is computed once more at the lower end."""

    def test_f1_no_row_changes_status(self):
        p = by_code(R['result'])['F1']
        rc = p['friction_source']['roll_contact']
        self.assertTrue(rc['rows_at_both_ends'])
        self.assertEqual(rc['lower_state']['status'], 'COMPUTED')
        self.assertEqual(rc['lower_state']['friction'], rc['lower_friction'])
        self.assertNotIn('STATUS_DIFFERS_BETWEEN_THE_ENDS', rc['row_counts'])
        for r in p['rows']:
            low, up = (e['row'] for e in r['friction_range']['ends'])
            self.assertEqual(r['status'], up['status'], r['class_id'])
            self.assertEqual(kind(low['status']), kind(up['status']), r['class_id'])

    def test_f2_rows_that_change_status_say_so(self):
        p = by_code(R['result'])['F2']
        changed = [r for r in p['rows']
                   if r['friction_range']['status'] == 'STATUS_DIFFERS_BETWEEN_THE_ENDS']
        self.assertTrue(changed)
        lo, hi = (p['friction_source']['roll_contact'][k]
                  for k in ('lower_friction', 'upper_friction'))
        for r in p['rows']:
            low, up = (e['row'] for e in r['friction_range']['ends'])
            differ = (low['status'] in sc._SIDE and up['status'] in sc._SIDE
                      and kind(low['status']) != kind(up['status']))
            self.assertEqual(r['status'] == sc.RANGE_STATUS, differ, r['class_id'])
        for r in changed:
            self.assertNotIn(r['status'], sc.OUTSIDE_STATUSES)
            self.assertIn('depends on the friction within the range your logged force allows',
                          r['sentence'])
            self.assertIn(f'at {sc._g(lo)}, ', r['sentence'])
            self.assertIn(f'at {sc._g(hi)}, ', r['sentence'])
            clean(self, r['sentence'])
        html = brep.render_band_report(R['result'])
        self.assertIn(brep.SETUP_STATUS_WORDS[sc.RANGE_STATUS], html)
        self.assertIn('or on the friction within the range your logged roll force allows', html)
        words = p['friction_source']['words']
        self.assertIn(f'computed at both ends of the range, at {sc._g(lo)} and at {sc._g(hi)}',
                      words)
        self.assertIn('Computed at', words.split('both ends of the range')[1])
        self.assertIn('the route rows', words)
        self.assertNotIn(f'The rows of this pass were computed at {sc._g(hi)}.', words)

    def test_the_lower_end_fails_or_does_not_converge(self):
        """A failed lower-end state (F1) and one whose kernel level did not converge (F2):
        the rows that come from the state read not established over the friction range with
        that end's reason, never the upper end's status alone."""
        orig = sc.lower_end_states

        def broken(subs, workers):
            out = orig(subs, workers)
            out[0] = {'status': 'FAILED', 'reason': 'per-pass state: stated failure'}
            out[1] = copy.deepcopy(out[1])
            out[1]['state']['width']['roll_stack']['levels']['kernel']['status'] = \
                'BASE_NOT_CONVERGED'
            return out
        with mock.patch.object(sc, 'lower_end_states', broken):
            res = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(R['case']),
                                                        path='setup')))
        for code, why in (('F1', 'stated failure'), ('F2', 'did not converge')):
            p = by_code(res)[code]
            rc = p['friction_source']['roll_contact']
            self.assertFalse(rc['rows_at_both_ends'])
            self.assertIn(why, rc['lower_state']['reason'])
            self.assertIn('not established over the friction range', p['friction_source']['words'])
            base = {r['class_id']: r for r in by_code(R['result'])[code]['rows']}
            for r in p['rows']:
                fr = r['friction_range']
                up = fr['ends'][1]['row']['status']
                if fr['status'] == 'DOES_NOT_DEPEND_ON_FRICTION' or fr.get('kept'):
                    self.assertEqual(r['status'], up)
                    continue
                self.assertEqual(r['status'], 'NOT_ASSESSABLE', r['class_id'])
                self.assertIn(why, r['reason'])
                self.assertIn('not established over the friction range', r['sentence'])
                self.assertEqual(up, base[r['class_id']]['friction_range']['ends'][1]['row']
                                 ['status'])
        self.assertNotIn(sc.RANGE_STATUS, json.dumps(res['setup_check']['passes']))

    def test_merge_on_stated_rows(self):
        up = {'class_id': 'mill_force', 'plain_name': 'Roll force', 'pass_name': 'F2',
              'status': 'WITHIN_LIMIT', 'value': 2.0e6, 'value_unit': 'N', 'limit': 5.0e6,
              'limit_unit': 'N', 'limit_kind': 'maximum', 'margin': 3.0e6,
              'margin_fraction': 0.6, 'margin_range': None, 'margin_fraction_range': None,
              'sentence': 'Roll force on F2: 2 MN.'}
        same = sc.merge_friction_ends(up, dict(up), 0.028, 0.033)
        self.assertEqual(same['friction_range']['status'], 'SAME_STATUS_AT_BOTH_ENDS')
        self.assertEqual(same['status'], 'WITHIN_LIMIT')
        low = dict(up, value=1.6e6, margin=3.4e6, margin_fraction=0.68)
        m = sc.merge_friction_ends(up, low, 0.028, 0.033)
        self.assertEqual(m['friction_range']['value_words'], '1.6 to 2 MN over the friction range')
        self.assertEqual((m['margin'], m['margin_range']), (3.0e6, [3.0e6, 3.4e6]))
        out = dict(up, status='OUTSIDE_LIMIT', value=6e6, margin=-1e6, margin_fraction=-0.2)
        d = sc.merge_friction_ends(out, low, 0.028, 0.033)
        self.assertEqual(d['status'], sc.RANGE_STATUS)
        self.assertEqual(d['margin_fraction'], -0.2)
        self.assertIn('at 0.028, within the limit, 3.4 MN of room (68 % of the limit); at '
                      '0.033, outside the limit, by 1 MN', d['sentence'])
        na = sc.merge_friction_ends(up, None, 0.028, 0.033, 'the pass could not be computed')
        self.assertEqual((na['status'], na['friction_range']['status']),
                         ('NOT_ASSESSABLE', 'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE'))
        kept = sc.merge_friction_ends(dict(up, class_id='flatness', status='NO_MODEL'), None,
                                      0.028, 0.033, 'x')
        self.assertEqual(kept['status'], 'NO_MODEL')
        held = sc.merge_friction_ends(dict(up, class_id='herringbone'), None, 0.028, 0.033, 'x')
        self.assertEqual(held['friction_range']['status'], 'DOES_NOT_DEPEND_ON_FRICTION')

    def test_merge_without_a_lower_end(self):
        """``roll_contact`` found no lower friction (``lo`` None, as ``friction_range_rows``
        passes it): a row that rests on the friction reads not established over the friction
        range with the reason, no range is formed from the missing number (it raised a
        TypeError before, and the whole set-up check read FAILED); the others keep theirs."""
        up = {'class_id': 'mill_force', 'plain_name': 'Roll force', 'pass_name': 'F2',
              'status': 'WITHIN_LIMIT', 'value': 2.0e6, 'value_unit': 'N', 'limit': 5.0e6,
              'limit_unit': 'N', 'limit_kind': 'maximum', 'margin': 3.0e6,
              'margin_fraction': 0.6, 'sentence': 'Roll force on F2: 2 MN.'}
        why = 'no lower end of the friction range was found'
        for reason in (why, None):
            na = sc.merge_friction_ends(up, None, None, 0.033, reason)
            fr = na['friction_range']
            self.assertEqual((na['status'], fr['status']),
                             ('NOT_ASSESSABLE', 'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE'))
            self.assertEqual(na['sentence'], 'Roll force on F2: not established over the '
                             f'friction range your force allows: {why}.')
            self.assertIsNone(fr['lower_friction'])
            self.assertIsNone(fr['ends'][0]['row'])
            clean(self, na['sentence'])
        kept = sc.merge_friction_ends(dict(up, class_id='flatness', status='NO_MODEL'), None,
                                      None, 0.033, why)
        self.assertEqual((kept['status'], kept['friction_range']['reason']), ('NO_MODEL', why))
        held = sc.merge_friction_ends(dict(up, class_id='herringbone'), None, None, 0.033, why)
        self.assertEqual((held['status'], held['friction_range']['status']),
                         ('WITHIN_LIMIT', 'DOES_NOT_DEPEND_ON_FRICTION'))

    def test_no_lower_end_in_reach(self):
        """End to end: the fixture with the friction the model accepts starting at the friction
        the forces were made with, so the upper end (above it) is found and the lower end
        (below it) is out of the model's reach. The set-up check is computed; each touching
        pass's rows that rest on the friction read not established over the friction range,
        the others keep their status; the report and the app's view are built."""
        from physicroll import band_plain as bpl
        with mock.patch.object(bp, 'IDENT_BRACKET', (MU, bp.IDENT_BRACKET[1])):
            res = json.loads(bd.result_json(bd.diagnose(copy.deepcopy(R['case']),
                                                        path='setup')))
        self.assertEqual(res['setup_check']['status'], R['result']['setup_check']['status'])
        why = 'no lower end of the friction range was found'
        for code, p in by_code(res).items():
            rc = p['friction_source']['roll_contact']
            self.assertEqual(rc['status'], 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', code)
            self.assertIsNone(rc['lower_friction'], code)
            self.assertEqual(rc['lower_back_out']['status'], 'BELOW_MODEL_REACH', code)
            self.assertEqual(rc['lower_state'], {'status': 'NOT_ESTABLISHED', 'reason': why,
                                                 'friction': None,
                                                 'force_n': rc['lower_force_n']})
            words = p['friction_source']['words']
            self.assertIn('no lower end was found', words)
            self.assertIn('read not established over the friction range', words)
            clean(self, words)
            n = 0
            for r in p['rows']:
                fr = r['friction_range']
                up = fr['ends'][1]['row']['status']
                if fr['status'] == 'DOES_NOT_DEPEND_ON_FRICTION' or fr.get('kept'):
                    self.assertEqual(r['status'], up, r['class_id'])
                    continue
                n += 1
                self.assertEqual((r['status'], fr['status']),
                                 ('NOT_ASSESSABLE', 'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE'))
                self.assertIn(why, r['sentence'])
                clean(self, r['sentence'])
            self.assertGreater(n, 0, code)
        html = brep.render_band_report(res)
        self.assertIn('not established over the friction range', html)
        part = html[html.index('<section class="sc">'):]
        self.assertNotIn('None', part[:part.index('</section>')])
        self.assertNotIn('None', json.dumps(bpl.setup_view(res)))

    def test_the_headline_orders_a_range_row_by_its_smaller_room(self):
        """Ordered as a row that depends on an estimate: by its smaller room (the end outside
        first), and named in its own words, never as "outside"."""
        base = {'limit_origin': 'entered', 'label': 'F2', 'class_id': 'mill_force',
                'margin_fraction_status': 'COMPUTED'}
        rows = [dict(base, status='WITHIN_LIMIT', margin_fraction=0.05, sentence='within.'),
                dict(base, status=sc.RANGE_STATUS, class_id='mill_power',
                     margin_fraction=-0.2, sentence='Drive power on F2: depends on the '
                     'friction within the range your logged force allows.')]
        w = sc._weakest(rows)
        self.assertEqual(w['class_id'], 'mill_power')
        self.assertIn('depends on the friction', w['sentence'])
        self.assertNotIn('Outside', w['sentence'])


if __name__ == '__main__':
    unittest.main()
