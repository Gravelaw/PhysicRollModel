"""Issue 65, defect 2: the set-up table's reasons for a strip off the barrel centre.

With the strip off the centre the roll stack solves only its full-length model (level status
``FULL_LENGTH_ONLY``); the rows the table reads from the symmetric half model (flatness, the
bending for a flat strip, the roll kiss, the strip-edge tension) are not computed. Their reason
says so, instead of "no bending in the range the roll model searches gives a flat strip", "gave
no low-order profile" or "gave no roll-contact state" (no search was made). The table does not
read the full-length state. One engine run of the set-up fixture with the strip 10 mm off the
centre. Software verification of the wording only.
"""
import json
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import setup_check as sc
from tests.test_setup_check import fixture

OFFSET_M = 0.010
ROWS = ('Flatness', 'Bending range', 'Roll kiss', 'Strip-edge tension')
OLD = ('no bending in the range the roll model searches gives a flat strip',
       'the roll stack gave no low-order profile for this pass',
       'the roll stack gave no roll-contact state for this pass',
       'no edge tension was computed')
R = {}


def setUpModule():
    c = fixture()
    w = c['width_model']
    w['strip_centre_m'] = w['roll']['barrel_length_m'] / 2 + OFFSET_M
    R['result'] = json.loads(bd.result_json(bd.diagnose(c, path='diagnosis')))


class OffCentreReasonTest(unittest.TestCase):
    def setUp(self):
        self.r = R['result']
        self.case_pass = next(p for p in self.r['setup_check']['passes'] if p['is_case_pass'])

    def row(self, name):
        return next(x for x in self.case_pass['rows'] if x['name'] == name)

    def test_the_roll_stack_solves_the_full_length_model_only(self):
        lv = self.r['width']['roll_stack']['levels']
        self.assertTrue(lv)
        self.assertTrue(all(v['status'] == sc.OFF_CENTRE_LEVEL for v in lv.values()))

    def test_the_rows_say_they_are_not_computed(self):
        for name in ROWS:
            x = self.row(name)
            self.assertEqual(x['status'], 'NOT_ASSESSABLE', name)
            self.assertEqual(x['reason'], sc.OFF_CENTRE_ROW_REASON, name)
        for w in self.row('Bending range')['estimates_without_value']:
            self.assertEqual(w['words'], sc.OFF_CENTRE_ROW_REASON)
        text = json.dumps(self.r['setup_check'])
        for old in OLD:
            self.assertNotIn(old, text)

    def test_the_reason_in_plain_words(self):
        r = sc.OFF_CENTRE_ROW_REASON
        self.assertIn('does not run on the barrel centre', r)
        self.assertIn('not computed', r)
        self.assertIn('full-length roll model', r)
        self.assertNotIn('_', r)
        # the set-up view shows it as the row's reason ("Flatness: the strip does not ...")
        view = json.dumps(bpl.setup_view(self.r), ensure_ascii=False)
        self.assertTrue('Flatness: ' + r in view)
        self.assertTrue('Bending for a flat strip against the bending range: ' + r in view)
        for old in OLD:
            self.assertFalse(old in view, old)

    def test_the_table_does_not_read_the_full_length_state(self):
        for name in ROWS:
            x = self.row(name)
            self.assertIsNone(x.get('value'), name)
            self.assertIsNone(x.get('margin'), name)

    def test_a_centred_level_is_not_off_centre(self):
        self.assertFalse(sc._off_centre(None))
        self.assertFalse(sc._off_centre({}))
        self.assertFalse(sc._off_centre({'pointwise': {'status': 'COMPUTED'},
                                         'kernel': {'status': sc.OFF_CENTRE_LEVEL}}))
        self.assertTrue(sc._off_centre({'pointwise': {'status': sc.OFF_CENTRE_LEVEL}}))


if __name__ == '__main__':
    unittest.main()
