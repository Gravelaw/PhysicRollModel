"""The bounds that catch a unit slip in the friction, the mill modulus, the reel tensions, the roll
bending, the shares in per cent and the flow stress (``plausible.BOUNDS``): each just inside and
just outside, and nothing the project ships is refused."""

import copy
import json
import unittest
from pathlib import Path

from physicroll import band_plain as bpl
from physicroll import band_sheet as bs
from physicroll import plausible
from tests.test_band_app import EXAMPLES

ROOT = Path(__file__).resolve().parents[1]
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
NEW = ('friction', 'mill_modulus', 'reel_tension', 'roll_bending', 'drive_efficiency',
       'strip_heat_share', 'roll_heat_share', 'flow_stress')
BOUND = {b.id: b for b in plausible.BOUNDS}

# question, lowest and highest value in the form's unit
EDGES = (('friction', 0.001, 0.5), ('stretch_modulus', 100.0, 20000.0),
         ('rs_bending_in_use', -3000.0, 3000.0), ('ml_drive_efficiency', 1.5, 100.0),
         ('strip_heat_share', 1.5, 100.0), ('roll_heat_fraction', 0.6, 100.0),
         ('flow_stress', 10.0, None))

SLIPS = (
    ('friction', 3, 'Friction coefficient in the roll gap: 3 is higher than any friction in a roll '
     'gap. Did you mean 3 % (0.03)?'),
    ('stretch_modulus', 2.5, 'Mill modulus of the whole stand: 2.5 kN/mm is softer than any '
     'rolling stand. Did you mean 2.5 MN/mm (2500 kN/mm)?'),
    ('stretch_modulus', 2500000, 'Mill modulus of the whole stand: 2500000 kN/mm is stiffer than '
     'any rolling stand. Did you mean 2500000 N/mm (2500 kN/mm)?'),
    ('ml_unwind_range', [3, 4], 'Unwind reel: lowest and highest steady tension: 3 N is less than '
     'any mill reel holds. Did you mean 3 kN (3000 N)?'),
    ('rs_bending_in_use', 40000, 'Work-roll bending in use on this pass: 40000 kN per chock is more '
     'than any bending cylinder gives. Did you mean 40000 N per chock (40 kN per chock)?'),
    ('ml_drive_efficiency', 0.9, 'Efficiency of the main drive (motor to roll): 0.9 % is less than '
     'any drive passes on. Did you mean 0.9 as a fraction (90 %)?'),
    ('strip_heat_share', 0.2, 'Share of the roll-gap heat that stays in the strip: 0.2 % is less '
     'heat than any strip keeps. Did you mean 0.2 as a fraction (20 %)?'),
    ('roll_heat_fraction', 0.4, 'Share of the roll-gap heat into each work roll: 0.4 % is less '
     'heat than any work roll takes. Did you mean 0.4 as a fraction (40 %)?'),
    ('flow_stress', 0.17, 'Mean flow stress in the pass: 0.17 MPa is softer than any aluminium '
     'strip. Did you mean 0.17 GPa (170 MPa)?'))


def said(qid, value, pid='example_mill_data'):
    p = PRESETS[pid]
    a = bpl.answers_from_case(p['case'])
    a['values'][qid], a['origins'][qid] = value, 'estimated'
    try:
        bpl.case_from_answers(a, p)
    except ValueError as e:
        return bpl.plain_error(e)['text']
    return ''


class BoundsTest(unittest.TestCase):
    def test_each_edge_just_inside_and_just_outside(self):
        for qid, lo, hi in EDGES:
            b = BOUND[plausible.BY_KEY[bpl.QUESTION_BY_ID[qid].key].id]
            for edge, out in ((lo, -1), (hi, 1)):
                if edge is None:
                    continue
                step = abs(edge) * 1e-3
                words = b.low if out < 0 else b.high
                with self.subTest(qid=qid, edge=edge):
                    self.assertNotIn(words, said(qid, edge - out * step))
                    self.assertNotIn(words, said(qid, edge))
                    if not (qid in ('ml_drive_efficiency', 'strip_heat_share',
                                    'roll_heat_fraction') and out > 0):
                        self.assertIn(words, said(qid, edge + out * step))
                    else:                   # above 100 %: refused, in whichever words come first
                        self.assertTrue(said(qid, edge + out * step))

    def test_the_reel_tensions(self):
        for qid in ('ml_unwind_range', 'ml_rewind_range'):
            self.assertEqual(said(qid, [20.0, 500000.0]), '')
            # thin narrow foil: 6 µm by 300 mm at 25 MPa is 45 N (the metallurgy review)
            self.assertEqual(said(qid, [45.0, 2000.0]), '')
            self.assertIn('less than any mill reel holds', said(qid, [19.9, 5000.0]))
            self.assertIn('more than any mill reel pulls', said(qid, [500.0, 500100.0]))

    def test_the_likely_unit_is_named(self):
        for qid, value, text in SLIPS:
            with self.subTest(qid=qid, value=value):
                self.assertEqual(said(qid, value), text)

    def test_the_same_in_a_data_sheet(self):
        p = PRESETS['example_mill_data']
        groups = [g for g, _ in bs.group_choices('causes')]
        for qid, value, text in SLIPS:
            if isinstance(value, list):
                continue
            with self.subTest(qid=qid):
                s = bs.make('causes', p, groups=groups, tool_version='test')
                row = next(r for r in s['rows'] if r['id'] == qid)
                row['value'], row['origin'] = str(value), 'measured'
                rv = bs.judge(bs.read(bs.to_json(s)),
                              dict(bpl.answers_from_case(p['case']), way_in='causes'), p, 'causes')
                self.assertNotIn(qid, [a['id'] for a in rv['accepted']])
                self.assertIn(text.split(': ', 1)[1].split('. ')[0], json.dumps(
                    rv, ensure_ascii=False))

    def test_the_same_in_an_opened_file(self):
        base = PRESETS['example_mill_data']['case']
        for path, value, words in (
                (('pass', 'friction_coefficient'), 4.0, BOUND['friction'].high),
                (('schedule', 0, 'mean_flow_stress_pa'), 170.0, BOUND['flow_stress'].low),
                (('mill_limits', 'drive_efficiency'), 0.009, BOUND['drive_efficiency'].low),
                (('mill_limits', 'bending_force_range_n_per_chock', 0), -4e6,
                 BOUND['roll_bending'].low)):
            with self.subTest(path=path):
                case = copy.deepcopy(base)
                at = case
                for k in path[:-1]:
                    at = at[k]
                at[path[-1]] = value
                with self.assertRaises(ValueError) as cm:
                    bpl.check_plausible_case(case)
                self.assertIn(words, bpl.plain_error(cm.exception)['text'])

    def test_a_flow_stress_above_keeps_the_form_s_own_words(self):
        self.assertEqual(BOUND['flow_stress'].high, '')
        self.assertIn('is too high. Enter at most 2000 MPa.', said('flow_stress', 2001.0))

    def test_zero_and_negative_bending_are_real(self):
        for v in (0.0, -400.0, 400.0):
            self.assertEqual(said('rs_bending_in_use', v), '')

    def test_the_new_ones_have_a_reason(self):
        for i in NEW:
            self.assertGreater(len(BOUND[i].reason), 30)

    def test_everything_shipped_is_inside(self):
        n = 0
        for path in sorted((ROOT / 'scenarios').glob('*.json')) + sorted(
                (ROOT / 'tests').rglob('*.json')) + sorted(
                (ROOT / 'artifacts' / 'band_diagnosis').glob('*.result.json')):
            case = json.loads(path.read_text(encoding='utf-8'))
            case = case.get('inputs', case) if isinstance(case, dict) else None
            if isinstance(case, dict) and 'pass' in case and 'schedule' in case:
                with self.subTest(path=path.name):
                    bpl.check_plausible_case(case)
                    n += 1
        self.assertGreaterEqual(n, 21)
        for p in PRESETS.values():
            with self.subTest(preset=p['id']):
                bpl.case_from_answers(bpl.answers_from_case(p['case']), p)


if __name__ == '__main__':
    unittest.main()
