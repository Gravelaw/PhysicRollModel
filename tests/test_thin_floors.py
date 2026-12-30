"""SPEC29 package 2: the gauge floors as one table (``physicroll/thin_gauge.py``), read by the
engine, the set-up check and the recipe search; the two corrected pinhole tables. No
``diagnose``: the table, the recipe's validation and rules, the pinhole look-ups, and the
committed results for what the engine and the set-up check write."""
import copy
import json
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_products as bpr
from physicroll import limitations as lim
from physicroll import recipe_rules as rr
from physicroll import recipe_search as rs
from physicroll import setup_check as sc
from physicroll import thin_gauge as tg
from physicroll.band_plain import FLAGS as APP_FLAGS

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
UM = 1e-6
KEY = 'setup_check.recipe.final_thickness_m'


def load(name):
    return json.loads((ROOT / 'scenarios' / name).read_text(encoding='utf-8'))


def result(name):
    return json.loads((ART / name).read_text(encoding='utf-8'))


class FloorTableTest(unittest.TestCase):
    def test_levels_at_and_beside_every_threshold(self):
        cases = (('single_sheet', 8.0, 'build'), ('single_sheet', 7.999, 'cover_marked'),
                 ('single_sheet', 6.0, 'cover_marked'), ('single_sheet', 5.999, 'refuse'),
                 ('single_sheet', 20.0, 'build'), ('single_sheet', 1.0, 'refuse'),
                 ('doubled', 4.5, 'build'), ('doubled', 4.499, 'cover_marked'),
                 ('doubled', 4.0, 'cover_marked'), ('doubled', 3.999, 'refuse'),
                 ('doubled', 9.0, 'build'))
        for kind, g, want in cases:
            level, sentence, sources = tg.floor_level(g * UM, kind)
            self.assertEqual(level, want, (kind, g))
            self.assertTrue(sentence and sources, (kind, g))
            row = next(r for r in tg.FLOORS[kind] if r['level'] == want)
            self.assertEqual(sentence, row['sentence'])
            # every source names its read level (R4)
            for s in sources:
                self.assertRegex(s, r' (FT|EX|AB|VP|REC)$', s)

    def test_kind_not_known(self):
        for g in (7.999, 6.0, 5.0, 4.0):
            level, sentence, sources = tg.floor_level(g * UM, tg.NOT_KNOWN)
            self.assertEqual(level, tg.NEEDS_KIND, g)
            self.assertIn('enter whether the last pass is doubled', sentence)
            self.assertEqual(sources, ())
        self.assertEqual(tg.floor_level(8 * UM, tg.NOT_KNOWN)[0], 'build')
        self.assertEqual(tg.floor_level(3.999 * UM, tg.NOT_KNOWN)[0], 'refuse')
        with self.assertRaises(ValueError):
            tg.floor_level(8 * UM, 'tripled')
        with self.assertRaises(ValueError):
            tg.floor_level(0.0, 'single_sheet')

    def test_strip_gauge_and_reach(self):
        self.assertEqual(tg.ROLL_GAP_REACH_M, bd.BITE_FLOOR_M)
        self.assertEqual(tg.strip_gauge_m(4.0 * UM, 'doubled'), 8.0 * UM)
        self.assertEqual(tg.strip_gauge_m(4.5 * UM, 'doubled'), 9.0 * UM)
        self.assertEqual(tg.strip_gauge_m(7 * UM, 'single_sheet'), 7 * UM)
        self.assertIsNone(tg.strip_gauge_m(7 * UM, tg.NOT_KNOWN))
        self.assertEqual(tg.lowest_floor_m(), 4.0e-6)
        # the two "build to" floors are strips of 8 and 9 µm (SPEC29 scope)
        self.assertEqual(tg.strip_gauge_m(tg.floor_m('single_sheet', 'build'), 'single_sheet'),
                         8e-6)
        self.assertAlmostEqual(tg.strip_gauge_m(tg.floor_m('doubled', 'build'), 'doubled'),
                               9e-6, delta=1e-15)

    def test_record(self):
        r = tg.record(7 * UM, 'single_sheet', 'material.final_pass_doubled', 'F3')
        self.assertEqual((r['level'], r['flag'], r['kind']),
                         ('cover_marked', tg.COVERED_FLAG, 'single_sheet'))
        self.assertIn(tg.REACH_SENTENCE, r['sentence'])
        self.assertIn('trade statements', r['evidence'])
        r = tg.record(4.5 * UM, 'doubled', 'catalogue', 'D')
        self.assertEqual((r['level'], r['flag'], r['strip_gauge_m']), ('build', None, 9 * UM))
        self.assertIn(tg.DOUBLED_STRIP_SENTENCE, r['sentence'])
        r = tg.record(5 * UM, tg.NOT_KNOWN, 'catalogue', 'case pass')
        self.assertEqual((r['level'], r['flag'], r['evidence']),
                         (tg.NEEDS_KIND, tg.NEEDS_KIND_FLAG, None))
        r = tg.record(18 * UM, tg.NOT_KNOWN, 'catalogue', 'case pass')
        self.assertEqual((r['level'], r['flag']), ('build', None))
        self.assertTrue(r['evidence'])
        json.dumps(tg.table(), allow_nan=False)

    def test_bite_source(self):
        self.assertEqual(tg.bite_source('experimental_mattress')['source'],
                         tg.DEFAULT_FOIL_MODEL)
        self.assertEqual(tg.bite_source('reduced_half_space')['source'], tg.SECOND_FOIL_MODEL)
        self.assertEqual(tg.bite_source(None, 'below the 8 um floor')['source'], tg.NO_ROLL_GAP)
        self.assertEqual(tg.bite_source('hitchcock')['source'], tg.SHEET_MODEL)
        self.assertIn('not validated', tg.bite_source('reduced_half_space')['text'])

    def test_flags_are_mapped_in_the_register(self):
        doc = (ROOT / 'docs' / 'limitations.md').read_text(encoding='utf-8')
        ids = set(lim.register_ids(doc))
        index = lim.block_text(doc, 'flag-index')
        # SPEC29 package 18 gave the floor flags their words in the app's table
        # (band_plain.FLAGS) and moved them from BLOCK_FLAG_REGISTER into FLAG_REGISTER with the
        # same row; the floor records still carry them inside the blocks, never top level
        self.assertLessEqual(set(tg.FLAGS), set(lim.FLAG_REGISTER))
        self.assertLessEqual(set(tg.FLAGS), set(APP_FLAGS))
        for flag in tg.FLAGS:
            self.assertEqual(lim.FLAG_REGISTER[flag], ('L-THIN-01',))
        # a block flag stays in BLOCK_FLAG_REGISTER only while the app does not translate it
        self.assertEqual(set(lim.BLOCK_FLAG_REGISTER) & set(APP_FLAGS), set())
        for flag, rows in [(f, lim.FLAG_REGISTER[f]) for f in tg.FLAGS] + list(
                lim.BLOCK_FLAG_REGISTER.items()):
            self.assertIn(f'| `{flag}` |', index)
            if rows == lim.INFORMATIONAL:        # a flag that only informs has no register row
                continue
            for r in rows:
                self.assertIn(r, ids)
        self.assertIn('L-THIN-01', ids)


class RecipeFloorTest(unittest.TestCase):
    """The recipe's product gauge by kind of last pass (validation and rules, no search)."""

    @classmethod
    def setUpClass(cls):
        cls.case = load('band_diagnosis_battery_foil.json')

    def rules(self, final, doubled=False, schedule=None):
        case = copy.deepcopy(self.case)
        case['material']['final_pass_doubled'] = doubled
        if schedule is not None:
            case['schedule'] = schedule
        case['setup_check'] = {'product': None, 'provenance': 'test',
                               'recipe': {'mode': 'propose', 'provenance': 'test',
                                          'final_thickness_m': final,
                                          'tension_share': {'entry': 0.2, 'exit': 0.23}}}
        eff = bd.validate_case(case)
        passes, _, _ = sc.route(eff, eff['setup_check'])
        return rs.resolve(eff, eff['setup_check']['recipe'], passes)

    def floor_lines(self, rules):
        return [(w, k) for w, k in rules['missing']
                if k in (KEY, 'material.final_pass_doubled', 'schedule')]

    def test_single_sheet(self):
        self.assertEqual(self.floor_lines(self.rules(8e-6)), [])            # closed at 8 µm
        lines = self.floor_lines(self.rules(7e-6))
        self.assertEqual(len(lines), 1)
        self.assertIn('covered with a mark, not proposed: the roll gap reaches 8 µm', lines[0][0])
        self.assertEqual(lines[0][1], KEY)
        lines = self.floor_lines(self.rules(5.5e-6))
        self.assertEqual(len(lines), 1)
        self.assertIn(tg.FLOORS['single_sheet'][0]['sentence'], lines[0][0])

    def test_kind_not_known_asks_for_it(self):
        lines = self.floor_lines(self.rules(7e-6, doubled=None))
        self.assertEqual([k for _, k in lines], ['material.final_pass_doubled'])
        self.assertIn('enter whether the last pass is doubled', lines[0][0])
        self.assertEqual(self.floor_lines(self.rules(12e-6, doubled=None)), [])

    def test_doubled_with_a_route_that_ends_with_the_doubled_pass(self):
        rows = [r for r in self.case['schedule'] if not r['label'].startswith('ALT')]
        last = rows[-1]
        p = dict(copy.deepcopy(last), label='P 18 -> 9 um', entry_thickness_m=18e-6,
                 exit_thickness_m=9e-6)
        d = dict(copy.deepcopy(last), label='D 2 x 9 -> 2 x 4.5 um (doubled)',
                 entry_thickness_m=9e-6, exit_thickness_m=4.5e-6)
        rules = self.rules(4.5e-6, doubled=True, schedule=rows + [p, d])
        self.assertEqual(self.floor_lines(rules), [])
        self.assertEqual(rules['final'][0], 9e-6)           # the gauge before doubling
        # 2 x 4.2 µm: covered with a mark, said in the doubled block's sentence
        d2 = dict(d, exit_thickness_m=4.2e-6)
        rules = self.rules(4.2e-6, doubled=True, schedule=rows + [p, d2])
        self.assertEqual(self.floor_lines(rules), [])
        self.assertIn('covered with a mark', rules['doubled']['sentence'])
        self.assertIn(tg.FLOORS['doubled'][1]['sentence'], rules['doubled']['sentence'])

    def test_below_four_micron_refused_for_any_kind(self):
        for doubled in (False, True, None):
            with self.assertRaises(ValueError) as cm:
                self.rules(3.9e-6, doubled=doubled)
            self.assertIn('final_thickness_m must be in [4e-06, 0.01)', str(cm.exception))
            self.assertIn('not reported as a product of a foil mill', str(cm.exception))


class PinholeTablesTest(unittest.TestCase):
    def setUp(self):
        t = {x['standard']: x for x in bpr.PINHOLE_LIMITS}
        self.gb3198, self.gb33143 = t['GB/T 3198-2020'], t['GB/T 33143-2022']

    def look(self, table, g):
        band, rows = rr.pinhole_lookup(table, g * UM)
        return rows[-1]['status'], rows[-1]['limit_per_m2'], band and band['label']

    def test_gbt3198_from_the_standard(self):
        self.assertEqual(self.gb3198['read_tag'], 'EX')
        self.assertIn('TF-GB3198 EX', self.gb3198['read_note'])
        self.assertEqual(self.look(self.gb3198, 6.5), (rr.LIMIT_FOUND, 1000, 'above 6.0 to 6.5 µm'))
        self.assertEqual(self.look(self.gb3198, 6.2), (rr.LIMIT_FOUND, 1000, 'above 6.0 to 6.5 µm'))
        self.assertEqual(self.look(self.gb3198, 6.0), (rr.LIMIT_FOUND, 1500, '6.0 µm'))
        self.assertEqual(self.look(self.gb3198, 7.0), (rr.LIMIT_FOUND, 500, 'above 6.5 to 7 µm'))
        self.assertEqual(self.look(self.gb3198, 15), (rr.LIMIT_FOUND, 50, 'above 12 to 18 µm'))
        self.assertEqual(self.look(self.gb3198, 19), (rr.LIMIT_FOUND, 30, 'above 18 to 20 µm'))
        band, rows = rr.pinhole_lookup(self.gb3198, 6.5 * UM)
        self.assertEqual([r['limit_per_m2'] for r in rows], [400, 600, 1000])
        band, rows = rr.pinhole_lookup(self.gb3198, 5 * UM)
        self.assertEqual({r['status'] for r in rows}, {rr.BY_AGREEMENT})
        self.assertEqual({r['limit_per_m2'] for r in rows}, {None})
        self.assertIn('by agreement', rows[0]['sentence'])
        self.assertIn('No limit is assumed', rows[0]['sentence'])
        self.assertEqual(self.look(self.gb3198, 3.9)[0], rr.NOT_COVERED)

    def test_gbt33143_starts_at_8_um(self):
        self.assertEqual(self.look(self.gb33143, 7)[0], rr.NOT_COVERED)
        self.assertEqual(self.look(self.gb33143, 8), (rr.LIMIT_FOUND, 30, '8-10 µm'))
        self.assertEqual(self.gb33143['uncovered'][0],
                         'below 8 µm (the standard\'s scope starts at 8 µm [BF-S1])')


class CommittedResultsTest(unittest.TestCase):
    """What the engine and the set-up check write, read from the committed results."""

    def test_foil_block(self):
        for name in ('battery-foil-demo', 'setup-check-demo', 'recipe-demo'):
            fr = result(f'{name}.result.json')['foil_regime']
            gf = fr['gauge_floor']
            self.assertEqual((gf['pass'], gf['kind'], gf['kind_from'], gf['level'], gf['flag']),
                             ('case pass', 'single_sheet', 'material.final_pass_doubled',
                              'build', None), name)
            self.assertEqual(gf['sentence'], tg.FLOORS['single_sheet'][2]['sentence'])
            # the half-space foil model where the sheet model stops (SPEC29 A12 fix 2)
            self.assertEqual(gf['bite_source']['source'], tg.SECOND_FOIL_MODEL)
            for x in fr['schedule_bites']:
                want = (tg.SHEET_MODEL if x['bite_model'] == 'hitchcock'
                        else tg.SECOND_FOIL_MODEL)
                self.assertEqual(x['bite_source']['source'], want, (name, x['label']))
            for x in fr['extended_bite_domain']['passes']:
                self.assertEqual(x['bite_source']['source'], tg.SECOND_FOIL_MODEL)

    def test_setup_model_rows(self):
        s = result('setup-check-demo.result.json')['setup_check']
        labels = s['route']['checked_labels']
        for p in s['passes']:
            row = next(r for r in p['rows'] if r['class_id'] == 'model_domain')
            gf = row['gauge_floor']
            self.assertEqual((gf['pass'], gf['level'], gf['kind']),
                             (p['label'], 'build', 'single_sheet'))
            self.assertEqual(gf['kind_from'], 'material.final_pass_doubled'
                             if p['label'] == labels[-1] else 'not the last pass of the route')


if __name__ == '__main__':
    unittest.main()
