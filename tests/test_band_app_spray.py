"""The guided app's spray header blocks, typical headers and the published stack law (SPEC29
package 19).

The rows question "Rows of the spray header per work roll" with its new optional block fields
(the owner's example, 40 nozzles: 18 at 26 mm then 22 at 35 mm, round trip answers -> case ->
answers; blank block fields give today's case bit for bit); the drawing's spacing label; the
typical-header link (only spray answers, each marked "typical (literature), not your mill's");
the stack-law choice with the published law and its valid range; the data sheet's rows block.
The pinned counts of the cause-finding path are unchanged. No engine run. Software verification
of the interface only.
"""
import copy
import json
import pathlib
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from physicroll import spray_rows as srw
from physicroll import wound_roll as wr
from tests.test_band_app import EXAMPLES
from tests.test_band_app_recipe import plain_problems
from tests.test_band_app_setup import (CAUSES_ASK_FIRST, CAUSES_COUNTS, CAUSES_GROUP_QUESTIONS)

OWNER_ROW = {'role': 'basic', 'flow_share': 100.0, 'stays_on_when_zone_closes': 'by_role',
             'coolant_temperature_k': None, 'block_counts': [18, 22],
             'block_spacings_m': [26.0, 35.0], 'side': 'entry'}
TODAY_ROWS = [{'role': 'basic', 'flow_share': 30.0, 'stays_on_when_zone_closes': 'by_role',
               'coolant_temperature_k': None},
              {'role': 'selective', 'flow_share': 70.0, 'stays_on_when_zone_closes': 'no',
               'coolant_temperature_k': 45.0}]


def preset(pid='foil_mill'):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def build(rows, pid='foil_mill', **extra):
    p = preset(pid)
    a = bpl.answers_from_case(p['case'])
    a['values'].update(spray_rows=rows, **extra)
    return bpl.case_from_answers(a, p), p


class CountsTest(unittest.TestCase):
    def test_no_new_question(self):
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s
                         and q.id not in set(bpl.SETUP_ONLY_IDS)) for s, _ in bpl.STEPS}
        # 35 / 44 / 227 (issue 95: 31 -> 35 in step 1, the history questions); 31 / 44 / 227:
        # SPEC30 package 10 moved the mill count 224 -> 225 (the other
        # backup roll's diameter), SPEC30 package 12 225 -> 227 and the group questions
        # 140 -> 142 (the header's feed; CAUSES_COUNTS of tests/test_band_app_setup.py)
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), CAUSES_ASK_FIRST)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), CAUSES_GROUP_QUESTIONS)
        names = [f.name for f in bpl.QUESTION_BY_ID['spray_rows'].fields]
        self.assertEqual(names[4:], ['block_counts', 'block_spacings_m', 'first_nozzle_position_m',
                                     'block_widths_m', 'side'])
        for f in bpl.QUESTION_BY_ID['spray_rows'].fields[4:]:
            self.assertTrue(f.optional, f.name)
            self.assertTrue(f.hint, f.name)
        self.assertIn('18 at 26 mm, then 22 at 35 mm', bpl.QUESTION_BY_ID['nozzle_pitch'].full_help)


class BlocksTest(unittest.TestCase):
    def test_the_owners_example_both_ways(self):
        c, p = build([OWNER_ROW])
        row = c['width_model']['spray_rows']['rows'][0]
        self.assertEqual(row['blocks'], [{'count': 18, 'spacing_m': 0.026},
                                         {'count': 22, 'spacing_m': 0.035}])
        self.assertEqual(row['side'], 'entry')
        self.assertNotIn('first_nozzle_position_m', row)
        v = bd.validate_case(copy.deepcopy(c))
        lay = v['width_model']['spray_rows']['rows'][0]['layout']
        self.assertEqual(lay['nozzle_count'], 40)
        self.assertEqual(lay['words'], '18 at 26 mm, 22 at 35 mm')
        back = bpl.answers_from_case(c)['values']['spray_rows']
        self.assertEqual(back, [dict(OWNER_ROW)])
        a = bpl.answers_from_case(c)
        self.assertEqual(bpl.case_from_answers(a, p)['width_model']['spray_rows'],
                         c['width_model']['spray_rows'])
        # a first nozzle and pattern widths per block
        r2 = dict(OWNER_ROW, first_nozzle_position_m=100.0, block_widths_m=[40.0, 60.0])
        c2, _ = build([r2])
        b = c2['width_model']['spray_rows']['rows'][0]
        self.assertEqual(b['first_nozzle_position_m'], 0.1)
        self.assertEqual([x['footprint_width_m'] for x in b['blocks']], [0.04, 0.06])
        self.assertEqual(bpl.answers_from_case(c2)['values']['spray_rows'], [r2])
        # the drawing's spacing label reads the blocks
        d = bpl.drawing_model(c, p)
        self.assertEqual(d['header']['spacing_words'], 'spacing 18 at 26 mm, 22 at 35 mm')
        self.assertEqual(len(d['header']['nozzles']), 40)
        self.assertEqual(d['spray_rows']['rows'][0]['layout_words'], '18 at 26 mm, 22 at 35 mm')

    def test_blank_block_fields_give_todays_case(self):
        today, p = build(copy.deepcopy(TODAY_ROWS))
        blank = [dict(r, block_counts=[], block_spacings_m=[], first_nozzle_position_m=None,
                      block_widths_m=[], side='not_stated') for r in TODAY_ROWS]
        nulls = [dict(r, block_counts=None, block_spacings_m=None, block_widths_m=None,
                      side=None) for r in TODAY_ROWS]
        for rows in (blank, nulls):
            c, _ = build(rows)
            self.assertEqual(json.dumps(c, sort_keys=True), json.dumps(today, sort_keys=True))
        self.assertEqual(bpl.answers_from_case(today)['values']['spray_rows'], TODAY_ROWS)
        d = bpl.drawing_model(today, p)
        self.assertEqual(d['header']['spacing_words'], 'spacing 52 mm')

    def test_refusals_point_to_the_rows(self):
        for row, word in ((dict(OWNER_ROW, block_spacings_m=[26.0]), 'one spacing for each block'),
                          (dict(OWNER_ROW, block_counts=[0, 22]), 'whole number'),
                          (dict(OWNER_ROW, block_widths_m=[40.0]), 'one width for each block'),
                          (dict(OWNER_ROW, block_counts=None, block_spacings_m=None,
                                block_widths_m=[40.0]), 'without blocks')):
            with self.subTest(row=row):
                with self.assertRaises(ValueError) as cm:
                    build([row])
                err = bpl.plain_error(cm.exception, 'causes')
                self.assertEqual(err['question'], 'spray_rows')
                self.assertIn(word, err['text'])
                self.assertEqual(plain_problems([err['text']]), [])


class TypicalHeaderTest(unittest.TestCase):
    def test_fills_only_spray_answers_and_marks_their_origin(self):
        th = bpl.typical_headers()
        self.assertEqual([t['id'] for t in th], ['foil_mill', 'four_high_cold'])
        self.assertEqual([t['words'] for t in th], ['a foil mill', 'a four-high cold mill'])
        spray = {q.id for q in bpl.QUESTIONS if q.group == 'Spray header'} | {'spray_rows'}
        for t in th:
            with self.subTest(header=t['id']):
                self.assertLessEqual(set(t['values']), spray)
                self.assertEqual(t['origin_words'], 'typical (literature), not your mill\'s')
                self.assertNotIn('spray_htc', t['values'])        # never the coefficient
                self.assertEqual(plain_problems([t['label'], t['note']] + list(t['where'].values())), [])
                p = preset()
                a = bpl.answers_from_case(p['case'])
                a['values'].update(t['values'])
                # the page fills them as the person's estimate, marked typical
                a['origins'].update({k: 'estimated' for k in t['values']
                                     if bpl.QUESTION_BY_ID[k].origin_tracked})
                c = bpl.case_from_answers(a, p)
                h = c['width_model']['spray_header']
                self.assertAlmostEqual(h['nozzle_pitch_m'], 0.052)
                self.assertAlmostEqual(h['standoff_m'], 0.13)
                # every other answer as before
                base = bpl.case_from_answers(bpl.answers_from_case(p['case']), p)
                for k in ('pass', 'material', 'mill_limits', 'tribology'):
                    self.assertEqual(c.get(k), base.get(k), k)
        rows = th[1]['values']['spray_rows']
        self.assertEqual([(r['role'], r['flow_share'], r['side']) for r in rows],
                         [('selective', 50.0, 'entry'), ('selective', 50.0, 'entry')])
        self.assertIsNone(th[0]['values']['spray_rows'])
        js = assets.APP_JS
        self.assertIn('data-typical-header', js)
        self.assertIn('function fillTypicalHeader', js)


class StackLawTest(unittest.TestCase):
    def test_the_published_law_with_its_range(self):
        q = bpl.QUESTION_BY_ID['stack_law_kind']
        self.assertIn(('published_law', 'The published law for 13 µm foil (one measurement)'),
                      q.choices)
        self.assertIn('valid from 0.4 to 3.8 MPa', q.full_help)
        self.assertIn('one measurement', q.full_help)
        p = preset()
        a = bpl.answers_from_case(p['case'])
        a['values']['stack_law_kind'] = 'published_law'      # the engine's kind 'published'
        c = bpl.case_from_answers(a, p)
        self.assertEqual(c['width_model']['coil_winding']['radial_law'],
                         {'kind': 'published', 'name': wr.OND20_LAW})
        self.assertEqual(bpl.answers_from_case(c)['values']['stack_law_kind'], 'published_law')


class SheetTest(unittest.TestCase):
    def test_the_rows_block_carries_the_new_fields(self):
        p = preset()
        sheet = bs.make('causes', p, None, ['sprays'], {'values': {}},
                        tool_version='physicroll test', made='2026-12-06')
        r = next(x for x in sheet['rows'] if x['id'] == 'spray_rows')
        names = [f['name'] for f in r['fields']]
        for n in ('block_counts', 'block_spacings_m', 'first_nozzle_position_m',
                  'block_widths_m', 'side'):
            self.assertIn(n, names)
        hints = {f['name']: f['hint'] for f in r['fields']}
        self.assertIn('Blank', hints['block_counts'])
        self.assertIn('"Not stated": the default', hints['side'])
        f = {x.name: x for x in bpl.QUESTION_BY_ID['spray_rows'].fields}
        self.assertEqual(bs.parse_field(f['block_counts'], '18; 22'), [18, 22])
        self.assertEqual(bs.parse_field(f['block_spacings_m'], '26; 35'), [26, 35])
        self.assertEqual(bs.parse_field(f['side'], 'Entry side'), 'entry')


class BlockFlagNotesTest(unittest.TestCase):
    def test_layout_and_stack_flags_join_the_notes_in_words(self):
        root = pathlib.Path(bpl.__file__).resolve().parents[1]
        with open(root / 'artifacts' / 'band_diagnosis' / 'battery-foil-demo.result.json',
                  encoding='utf-8') as f:
            r = json.load(f)
        before = bpl.plain_summary(copy.deepcopy(r))['flags_plain']
        r['width']['thermal_steady']['spray_layout'] = {'flags': [srw.LAYOUT_FLAG,
                                                                  srw.LAYOUT_SPACING_FLAG]}
        r['width']['coil_winding'] = {'flags': [wr.FLAG_STACK_PUBLISHED]}
        after = bpl.plain_summary(r)['flags_plain']
        new = [x for x in after if x not in before]
        self.assertEqual([x['flag'] for x in new], [srw.LAYOUT_FLAG, srw.LAYOUT_SPACING_FLAG,
                                                    wr.FLAG_STACK_PUBLISHED])
        for x in new:
            self.assertTrue(x['described'])
            self.assertEqual(x['text'], bpl.FLAGS[x['flag']][0])


if __name__ == '__main__':
    unittest.main()
