"""SPEC29 package 14: rule rows of the doubled pass; the particle context of the pinhole rule.

Each rule of ``thin_gauge.doubled_rule_rows`` inside, outside and without its value; no rule
blocks; the inputs (``setup_check.doubled_inputs``) kept only when entered; the rules inside
``setup_check.doubled_pass``; the pinhole rule's ``context`` for every product with a pinhole
table, with the 6.35 µm count only at 6 to 7 µm. No ``diagnose``; one nominal solve of the
doubled fixture. Under 10 s.
"""
import copy
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_products as bpr
from physicroll import limitations as lim
from physicroll import recipe_rules
from physicroll import setup_check as sc
from physicroll import thin_gauge as tg
from tests.test_thin_doubled import doubled_fixture

ROOT = Path(__file__).resolve().parents[1]


def src(h0=9e-6, h1=4.5e-6, speed_m_s=10.0, width_m=1.0):
    return {'entry_thickness_m': h0, 'exit_thickness_m': h1, 'exit_speed_m_s': speed_m_s,
            'width_m': width_m}


def rows_by_rule(rows):
    return {r['rule']: r for r in rows}


INPUTS = {'provenance': 'test', 'partner_sheet_entry_thickness_m': 11e-6,
          'partner_sheet_exit_thickness_m': 5.5e-6, 'sheets': 2,
          'finishing_roll_ra_m': 0.05e-6}


class Rules(unittest.TestCase):
    def test_every_row_is_a_rule_that_never_blocks(self):
        for inputs in (None, tg.validate_doubled_inputs(INPUTS)):
            for temper in ('H18', 'O', None):
                rows = tg.doubled_rule_rows(src(), temper, inputs)
                self.assertEqual([r['rule'] for r in rows],
                                 ['reduction_hard_pack', 'reduction_published', 'speed',
                                  'finishing_roll_roughness', 'entry_gauge_mismatch',
                                  'partner_sheet', 'sheets', 'width', 'matt_side_roughness'])
                for r in rows:
                    self.assertEqual(r['kind'], tg.RULE_KIND)
                    self.assertIs(r['blocks'], False)
                    self.assertIn(r['status'], tg.RULE_STATUSES)
                    self.assertTrue(r['source'])
                    self.assertTrue(r['sentence'].endswith('.'), r['sentence'])
                json.dumps(rows)

    def test_reduction(self):
        r = rows_by_rule(tg.doubled_rule_rows(src(9e-6, 4.5e-6), 'H18'))
        self.assertEqual(r['reduction_hard_pack']['status'], tg.RULE_INSIDE)      # 50 %
        self.assertEqual(r['reduction_published']['status'], tg.RULE_INSIDE)
        r = rows_by_rule(tg.doubled_rule_rows(src(13.8e-6, 5e-6), 'H19'))      # 64 %
        self.assertEqual(r['reduction_hard_pack']['status'], tg.RULE_OUTSIDE)
        self.assertEqual(r['reduction_published']['status'], tg.RULE_OUTSIDE)
        r = rows_by_rule(tg.doubled_rule_rows(src(12e-6, 6.5e-6), 'O'))        # 46 %
        self.assertEqual(r['reduction_hard_pack']['status'], tg.RULE_NOT_APPLICABLE)
        self.assertEqual(r['reduction_published']['status'], tg.RULE_OUTSIDE)
        self.assertIn('[LG-CN45B EX]', r['reduction_hard_pack']['sentence'])

    def test_speed(self):
        for v, st in ((10.0, tg.RULE_INSIDE), (5.0, tg.RULE_OUTSIDE), (15.0, tg.RULE_OUTSIDE),
                      (None, tg.RULE_NEEDS_INPUT)):
            r = rows_by_rule(tg.doubled_rule_rows(src(speed_m_s=v), 'H18'))['speed']
            self.assertEqual(r['status'], st, v)
        self.assertIn('600 m/min', rows_by_rule(tg.doubled_rule_rows(src(), 'H18'))['speed']
                      ['sentence'])

    def test_finishing_roll_roughness(self):
        def row(ra, h1=4.5e-6):
            inp = None if ra is None else tg.validate_doubled_inputs(
                {'provenance': 'x', 'finishing_roll_ra_m': ra})
            return rows_by_rule(tg.doubled_rule_rows(src(h1=h1), 'H18', inp))[
                'finishing_roll_roughness']
        self.assertEqual(row(0.05e-6)['status'], tg.RULE_INSIDE)
        self.assertEqual(row(0.09e-6)['status'], tg.RULE_OUTSIDE)
        self.assertEqual(row(None)['status'], tg.RULE_NEEDS_INPUT)
        self.assertEqual(row(None)['input'], 'setup_check.doubled_inputs.finishing_roll_ra_m')
        self.assertEqual(row(0.09e-6, h1=7e-6)['status'], tg.RULE_NOT_APPLICABLE)
        self.assertIn('arithmetic mean height', row(None)['sentence'])

    def test_partner_sheet_and_mismatch(self):
        def rows(**inp):
            v = tg.validate_doubled_inputs(dict({'provenance': 'x'}, **inp)) if inp else None
            return rows_by_rule(tg.doubled_rule_rows(src(12e-6, 4.5e-6), 'H18', v))
        r = rows(partner_sheet_entry_thickness_m=14e-6, partner_sheet_exit_thickness_m=5.5e-6)
        self.assertEqual(r['partner_sheet']['status'], tg.RULE_INSIDE)
        self.assertEqual(r['entry_gauge_mismatch']['status'], tg.RULE_NO_LIMIT)
        self.assertAlmostEqual(r['entry_gauge_mismatch']['value'], 2 / 12)
        r = rows(partner_sheet_exit_thickness_m=7e-6)
        self.assertEqual(r['partner_sheet']['status'], tg.RULE_OUTSIDE)
        self.assertEqual(r['entry_gauge_mismatch']['status'], tg.RULE_NEEDS_INPUT)
        r = rows()
        self.assertEqual(r['partner_sheet']['status'], tg.RULE_NEEDS_INPUT)
        # the rule is for the partner of a 4.5 µm sheet: not applicable at 6 µm per sheet
        r = rows_by_rule(tg.doubled_rule_rows(src(13e-6, 6e-6), 'H18'))
        self.assertEqual(r['partner_sheet']['status'], tg.RULE_NOT_APPLICABLE)

    def test_sheets_and_width(self):
        v = tg.validate_doubled_inputs({'provenance': 'x', 'sheets': 4})
        r = rows_by_rule(tg.doubled_rule_rows(src(), 'H18', v))
        self.assertEqual(r['sheets']['status'], tg.RULE_REFUSED)
        self.assertIn('the published route to 4.0 µm', r['sheets']['sentence'])
        self.assertEqual(rows_by_rule(tg.doubled_rule_rows(src(), 'H18'))['sheets']['status'],
                         tg.RULE_INSIDE)
        for w, st, words in ((1.0, tg.RULE_INSIDE, 'within the standard'),
                             (1.2, tg.RULE_INSIDE, 'within the vendors'),
                             (1.5, tg.RULE_OUTSIDE, 'wider than any published'),
                             (None, tg.RULE_NEEDS_INPUT, 'not entered')):
            r = rows_by_rule(tg.doubled_rule_rows(src(width_m=w), 'H18'))['width']
            self.assertEqual(r['status'], st, w)
            self.assertIn(words, r['sentence'])
        r = rows_by_rule(tg.doubled_rule_rows(src(10e-6, 5e-6, width_m=1.6), 'H18'))['width']
        self.assertEqual(r['status'], tg.RULE_NOT_APPLICABLE)

    def test_matt_side_is_a_reference(self):
        r = rows_by_rule(tg.doubled_rule_rows(src(), 'H18'))['matt_side_roughness']
        self.assertEqual(r['status'], tg.RULE_REFERENCE)
        self.assertEqual(r['published'], {'low': 0.45e-6, 'high': 0.62e-6})
        self.assertIn('[TF-EP136 EX]', r['sentence'])

    def test_flag_only_when_outside(self):
        self.assertEqual(tg.doubled_rules(src(), 'H18')['flags'], [])
        self.assertEqual(tg.doubled_rules(src(speed_m_s=20.0), 'H18')['flags'], [tg.RULE_FLAG])
        # SPEC29 package 18: translated by the app now, so in FLAG_REGISTER (moved from
        # BLOCK_FLAG_REGISTER with the same row)
        self.assertEqual(lim.FLAG_REGISTER[tg.RULE_FLAG], ('L-THIN-07',))
        self.assertNotIn(tg.RULE_FLAG, lim.BLOCK_FLAG_REGISTER)
        doc = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        self.assertIn('| L-THIN-07 |', doc)
        self.assertIn(f'| `{tg.RULE_FLAG}` |', lim.block_text(doc, 'flag-index'))


class Inputs(unittest.TestCase):
    def test_validation(self):
        v = tg.validate_doubled_inputs(INPUTS)
        self.assertEqual(v['sheets'], 2)
        for bad in ({'sheets': 1}, {'sheets': 7}, {'sheets': 2.0}, {'finishing_roll_ra_m': 0},
                    {'partner_sheet_entry_thickness_m': 5e-6,
                     'partner_sheet_exit_thickness_m': 6e-6}, {'other': 1}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tg.validate_doubled_inputs(dict({'provenance': 'x'}, **bad))
        with self.assertRaises(ValueError):
            tg.validate_doubled_inputs({'sheets': 2})

    def test_kept_only_when_entered(self):
        c = doubled_fixture()
        self.assertNotIn('doubled_inputs', bd.validate_case(c)['setup_check'])
        c['setup_check']['doubled_inputs'] = dict(INPUTS)
        self.assertEqual(bd.validate_case(c)['setup_check']['doubled_inputs']['sheets'], 2)


class InTheSetUpCheck(unittest.TestCase):
    def test_block_carries_the_rules(self):
        c = doubled_fixture()
        c['setup_check']['doubled_inputs'] = {'provenance': 'test',
                                              'finishing_roll_ra_m': 0.1e-6}
        case = bd.validate_case(c)
        passes, _, _ = sc.route(case, case['setup_check'])
        d = sc.doubled_pass_block(case, passes[-1], 'the catalogue')
        self.assertEqual(d['status'], tg.ESTIMATE)
        rules = rows_by_rule(d['rules']['rows'])
        # 2 x 13.8 -> 2 x 6.5 µm: 53 % reduction; a roll rougher than published
        self.assertEqual(rules['reduction_published']['status'], tg.RULE_INSIDE)
        self.assertEqual(rules['finishing_roll_roughness']['status'], tg.RULE_OUTSIDE)
        self.assertIn(tg.RULE_FLAG, d['flags'])
        self.assertIn(tg.ESTIMATE_FLAG, d['flags'])
        self.assertFalse(d['headline'])
        self.assertFalse(d['counted'])
        json.dumps(d)

    def test_more_than_two_sheets_refuses_the_estimate(self):
        c = doubled_fixture()
        c['setup_check']['doubled_inputs'] = {'provenance': 'test', 'sheets': 4}
        case = bd.validate_case(c)
        passes, _, _ = sc.route(case, case['setup_check'])
        d = sc.doubled_pass_block(case, passes[-1], 'the catalogue')
        self.assertEqual(d['estimate']['status'], 'NOT_MODELLED_MORE_THAN_TWO_SHEETS')
        self.assertEqual({r['status'] for r in d['limit_rows']}, {'ESTIMATE_NOT_AVAILABLE'})
        self.assertEqual(rows_by_rule(d['rules']['rows'])['sheets']['status'], tg.RULE_REFUSED)

    def test_report_shows_the_rules(self):
        from physicroll.band_report import _doubled_pass_part
        case = bd.validate_case(doubled_fixture())
        passes, _, _ = sc.route(case, case['setup_check'])
        html = _doubled_pass_part(sc.doubled_pass_block(case, passes[-1], 'the catalogue'))
        self.assertIn('Published practice of the doubled pass', html)
        self.assertIn('needs this input', html)


def pin_case(product, gauge_m):
    p = {'exit_thickness_m': gauge_m}
    return {'material': {'product': product}, 'pass': p, 'schedule': []}


RC = {'pinhole_standard': None, 'final_gauge_m': None, 'pinhole_grade': None}


class PinholeContext(unittest.TestCase):
    def test_every_product_with_a_table_has_the_context(self):
        n = 0
        for pid in bpr.product_ids():
            out = recipe_rules.pinholes(pin_case(pid, 12e-6), RC)
            if out['standards']:
                n += 1
                ctx = out['context']
                self.assertEqual(ctx['use'], recipe_rules.PINHOLE_CONTEXT_USE)
                texts = [x['text'] for x in ctx['items']]
                self.assertEqual(texts[0], bpr.PINHOLE_CONTEXT[0].text)     # quoted unchanged
                self.assertIn('not for thin foil', texts[1])
                self.assertIn('55 x 83 µm', texts[1])
                self.assertNotIn('55 to 83', ctx['sentence'])
                self.assertEqual(len(texts), 2)          # no 6.35 µm count at 12 µm
            else:
                self.assertNotIn('context', out)
        self.assertGreater(n, 0)

    def test_reference_count_at_6_to_7_um(self):
        pid = 'converter_foil'
        for h, has in ((6e-6, True), (6.35e-6, True), (7e-6, True), (5.9e-6, False),
                       (7.1e-6, False)):
            items = recipe_rules.pinholes(pin_case(pid, h), RC)['context']['items']
            self.assertEqual(any(x['topic'] == 'reference_count' for x in items), has, h)
        items = recipe_rules.pinholes(pin_case(pid, 6.35e-6), RC)['context']['items']
        cnt = items[-1]
        self.assertEqual((cnt['sources'], cnt['count_per_m2']), (['PK-S3'], 1000.0))

    def test_context_does_not_change_the_rule(self):
        out = recipe_rules.pinholes(pin_case('battery_collector_foil', 12e-6), RC)
        base = copy.deepcopy(out)
        base.pop('context')
        self.assertEqual(set(out) - set(base), {'context'})
        self.assertNotIn('context', json.dumps(base['standards']))


if __name__ == '__main__':
    unittest.main()
