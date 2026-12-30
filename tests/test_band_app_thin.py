"""The guided app at thin gauges and for a doubled pass (SPEC29 package 18).

The recipe's "Product gauge" against the floors by kind of last pass (refused, covered with a
mark, the kind of last pass asked for first); the set-up result of a thin pass (the model row's
floor and roll-gap line, the force records line, the fold "At two friction values" with the
not-used reason and Stone's minimum gauge as context, the gauge-noise line) and of a doubled
last pass (the part "The doubled pass, estimated as one strip of twice the gauge" with its rule
rows, the recipe's doubled row after the proposal and its pinhole lines); the spray coefficient's
reference bands; the flags of the engine's blocks in plain words. The pinned counts of the
cause-finding path and the two cards of the front page are unchanged.

From fixtures, no engine run: the two results of ``tests/fixtures/thin`` (made by the engine
from its own test fixtures, ``make_fixtures.py``) and the committed demos. Software
verification of the interface only.
"""
import copy
import gzip
import json
import re
import unittest

from physicroll import band_plain as bpl
from physicroll import limitations as lim
from physicroll import thin_gauge as tg
from tests.test_band_app import EXAMPLES, ROOT
from tests.test_band_app_recipe import plain_problems
from tests.test_band_app_setup import (CAUSES_ASK_FIRST, CAUSES_COUNTS, CAUSES_GROUP_QUESTIONS,
                                       CAUSES_STEPS)

THIN = ROOT / 'tests' / 'fixtures' / 'thin'
ARTIFACTS = ROOT / 'artifacts' / 'band_diagnosis'
_CACHE = {}
NUMBER = re.compile(r'\d+(?:\.\d+)?\s?(?:kN/mm|MN|kN m|N m|kW|µm)')


def fixture(name):
    if name not in _CACHE:
        with gzip.open(THIN / f'{name}.result.json.gz', 'rt', encoding='utf-8') as f:
            r = json.load(f)
        r['path'] = 'setup'
        _CACHE[name] = r
    return copy.deepcopy(_CACHE[name])


def summary(name):
    key = 'summary:' + name
    if key not in _CACHE:
        _CACHE[key] = bpl.setup_summary(fixture(name))
    return copy.deepcopy(_CACHE[key])


def texts(obj, skip=('num', 'status', 'source_code', 'level', 'position', 'kind', 'id', 'role',
                     'pass_id', 'reduction_from', 'items')):
    """Every string of a view a person reads (typed values and codes left out)."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, list):
        for x in obj:
            yield from texts(x, skip)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k not in skip:
                yield from texts(v, skip)


def preset(pid):
    return next(p for p in bpl.presets(EXAMPLES) if p['id'] == pid)


def recipe_answers(p, **values):
    a = bpl.answers_from_case(p['case'])
    a['values'].update(dict(recipe_mode='propose', recipe_stock=50.0), **values)
    a['way_in'] = 'setup'
    return a


class CountsTest(unittest.TestCase):
    def test_causes_path_and_front_page_unchanged(self):
        self.assertEqual(bpl.STEPS, CAUSES_STEPS)
        setup_only = set(bpl.SETUP_ONLY_IDS)
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in setup_only)
                  for s, _ in bpl.STEPS}
        # 35 / 44 / 227 (issue 95: 31 -> 35 in step 1, the history questions); 31 / 44 / 227:
        # SPEC30 package 10 moved the mill count 224 -> 225 (the other
        # backup roll's diameter), SPEC30 package 12 225 -> 227 and the group questions
        # 140 -> 142 (the header's feed; CAUSES_COUNTS of tests/test_band_app_setup.py)
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), CAUSES_ASK_FIRST)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), CAUSES_GROUP_QUESTIONS)
        self.assertEqual(len(bpl.WAYS_IN), 2)                 # the two cards of the front page

    def test_the_doubled_question_says_how_a_doubled_pass_is_estimated(self):
        h = bpl.QUESTION_BY_ID['doubled'].help
        self.assertIn('one strip of twice the gauge', h)
        self.assertIn('an estimate', h)
        self.assertIn('Gauges are per sheet', h)
        for term in ('single sheet', 'doubled pass', 'one strip of twice the gauge',
                     'printed records'):
            self.assertIn(term, bpl.GLOSSARY)


class RecipeFloorTest(unittest.TestCase):
    """The product gauge at each floor (``thin_gauge.floor_level``): refused below 6 µm single
    sheet or 4.0 µm doubled, covered with a mark from 6 to 8 µm single sheet or 4.0 to 4.5 µm
    doubled (accepted, the mark under the field), the kind of last pass asked for first below
    8 µm when it is not known; it refused everything at 8 µm and below before."""

    def build(self, doubled, gauge, product='battery_collector_foil'):
        p = preset('foil_mill')
        a = recipe_answers(p, product=product, doubled=doubled, recipe_product_gauge=gauge)
        return bpl.case_from_answers(a, p)

    def refusal(self, doubled, gauge, product='battery_collector_foil'):
        with self.assertRaises(ValueError) as cm:
            self.build(doubled, gauge, product)
        err = bpl.plain_error(cm.exception, 'setup')
        self.assertEqual(err['question'], 'recipe_product_gauge')
        self.assertEqual(plain_problems([err['text']]), [])
        return err['text']

    def test_single_sheet(self):
        t = self.refusal(False, 5.5)
        self.assertEqual(t, 'The product gauge 5.5 µm is too low. Enter 6 µm or more (single '
                            'sheet), or answer that the last pass is rolled doubled.')
        c = self.build(False, 7.0)
        self.assertAlmostEqual(c['setup_check']['recipe']['final_thickness_m'], 7e-6)
        fl = bpl.setup_input_model(c)['recipe_floor']
        self.assertEqual(fl['level'], 'cover_marked')
        self.assertIn('7 µm single sheet: covered with a mark', fl['mark'])
        self.assertIn('roll gap reaches a strip of 8 µm', fl['mark'])
        self.assertEqual(plain_problems([fl['mark']]), [])
        fl = bpl.setup_input_model(self.build(False, 8.0))['recipe_floor']
        self.assertEqual((fl['level'], fl['mark']), ('build', ''))

    def test_doubled(self):
        t = self.refusal(True, 3.9, 'household_foil')
        self.assertEqual(t, 'The product gauge 3.9 µm is too low. Enter 4 µm or more (per '
                            'sheet, rolled doubled).')
        fl = bpl.setup_input_model(self.build(True, 4.2, 'household_foil'))['recipe_floor']
        self.assertEqual(fl['level'], 'cover_marked')
        self.assertIn('4.2 µm per sheet, rolled doubled: covered with a mark', fl['mark'])
        fl = bpl.setup_input_model(self.build(True, 4.5, 'household_foil'))['recipe_floor']
        self.assertEqual((fl['level'], fl['mark']), ('build', ''))

    def test_the_kind_first_below_8_um(self):
        # battery collector foil: the catalogue says "either"; the question left unanswered
        t = self.refusal(None, 7.0)
        self.assertEqual(t, bpl.RECIPE_FLOOR_KIND_FIRST)
        self.assertIn('first choose one sheet or a double pass', t)
        # at 8 µm and above every kind is built to: nothing asked
        self.assertEqual(bpl.setup_input_model(self.build(None, 8.0))['recipe_floor']['level'],
                         'build')


class ThinSetUpTest(unittest.TestCase):
    """The thin fixture: 25 -> 13.8 -> 8 µm single sheet, the last pass at friction 0.03."""

    def test_model_row_lines_and_the_friction_fold(self):
        v = summary('thin-setup')['setup_view']
        p = next(x for x in v['passes'] if x['pass_id'] == 'T2')
        row = next(r for g in p['groups'] for r in g['rows'] if r['class_id'] == 'model_domain')
        t = row['thin']
        self.assertIn('8 µm single sheet: inside the floors the tool is built to', t['line'])
        self.assertIn('half-space foil model (not checked', t['line'])
        self.assertIn('not credible: shown, not used', t['line'])
        self.assertIn('above the printed records for single-sheet passes', t['records']['text'])
        self.assertIn('(2 records, none with a printed width)', t['records']['text'])
        pr = t['pair']
        self.assertEqual(pr['title'], 'At two friction values')
        self.assertEqual([x['role'] for x in pr['rows']], ['pair_low', 'pair_high', 'case'])
        self.assertEqual([x['friction'] for x in pr['rows']], ['0.015', '0.02', '0.03'])
        self.assertEqual([x['mark'] for x in pr['rows']],
                         ['inside the 0.9 to 2.3 kN/mm reported for foil',
                          'not credible: shown, not used', 'not credible: shown, not used'])
        self.assertIn('The friction entered is the first thing to check.', pr['conclusion'])
        self.assertEqual(pr['not_used'], tg.FALLBACK_NOT_USED_REASON)
        self.assertIn('context, not a floor', pr['stone']['text'])
        # every number of the fold is the result's own (R4, L17)
        rows = fixture('thin-setup')['foil_regime']['thin_pass_friction_pair']['passes'][0]['rows']
        for x, r in zip(pr['rows'], rows):
            self.assertEqual(x['num']['friction'], r['friction_coefficient'])
            self.assertAlmostEqual(x['num']['value'] / r['force_per_width_n_m'], 1, delta=1e-5)
            self.assertEqual(x['force'], f'{bpl.js_sig(r["force_per_width_n_m"] / 1e6, 3)} kN/mm')
        # the pass before it: no thin line (built to, mattress foil model), its records line
        p1 = next(x for x in v['passes'] if x['pass_id'] == 'T1')
        r1 = next(r for g in p1['groups'] for r in g['rows'] if r['class_id'] == 'model_domain')
        self.assertEqual(r1['thin']['line'], '')
        self.assertIsNone(r1['thin']['pair'])
        self.assertIn('inside the printed records', r1['thin']['records']['text'])

    def test_the_noise_line_and_the_not_used_rows(self):
        v = summary('thin-setup')['setup_view']
        p = next(x for x in v['passes'] if x['pass_id'] == 'T2')
        # the thickness row of this pass is folded ("cannot say"): its noise line on the pass
        n = p['noise_apart']
        self.assertIn('Gauge noise: ±0.1 µm at two standard deviations', n['text'])
        self.assertIn('not added to the gauge budget', n['text'])
        self.assertEqual(n['num']['value'], 1e-7)
        items = [i for c in p['cannot_say'] for i in c['items']]
        self.assertTrue(any('not credible: shown, not used' in i for i in items), items)

    def test_the_noise_line_on_a_shown_thickness_row(self):
        r = json.loads((ARTIFACTS / 'setup-check-demo.result.json').read_text(encoding='utf-8'))
        r['path'] = 'setup'
        v = bpl.setup_summary(r)['setup_view']
        rows = [x for p in v['passes'] for g in p['groups'] for x in g['rows'] if x['noise']]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['class_id'], 'thickness')
        self.assertIn('11 % of the tolerance band of ±0.9 µm', rows[0]['noise']['text'])
        # a demo at 18 µm: no floor or roll-gap line on any model row (R6)
        for p in v['passes']:
            for g in p['groups']:
                for x in g['rows']:
                    if x['class_id'] == 'model_domain':
                        self.assertEqual((x['thin'] or {}).get('line', ''), '')
                        self.assertIsNone((x['thin'] or {}).get('pair'))
        self.assertIsNone(v['doubled_part'])

    def test_plain_words(self):
        v = summary('thin-setup')['setup_view']
        found = [t for p in v['passes'] for g in p['groups'] for r in g['rows']
                 for t in texts({'thin': r['thin'], 'noise': r['noise']})]
        found += [t for p in v['passes'] for t in texts([p['thin_apart'], p['noise_apart']])]
        self.assertTrue(found)
        self.assertEqual(plain_problems(found), [])


class DoubledTest(unittest.TestCase):
    """The doubled fixture: 18 -> 9 µm, then 2 x 9 -> 2 x 4.5 µm, passes proposed from 50 µm."""

    def test_the_doubled_part(self):
        d = summary('doubled-setup')['setup_view']['doubled_part']
        self.assertEqual(d['title'], 'The doubled pass, estimated as one strip of twice the gauge')
        self.assertEqual(d['gauges'], '2 × 9 → 2 × 4.5 µm per sheet, as one strip of 18 → 9 µm')
        self.assertIn('Not the headline and not counted', d['lead'])
        self.assertIn('one strip of twice the gauge: an estimate', d['tip'])
        # every number of an estimate carries the word
        for row in d['table']['rows']:
            self.assertTrue(row[1].startswith('estimate ') or row[1] == 'no estimate', row)
        self.assertTrue(d['line'].startswith('Estimate: '))
        self.assertIn('(estimate)', d['line'])
        dp = fixture('doubled-setup')['setup_check']['doubled_pass']
        for item, lr in zip(d['table']['items'], dp['limit_rows']):
            self.assertAlmostEqual(item['num']['value'] / lr['value'], 1, delta=1e-5)
        # the rule rows: the engine's status words; "needs this input" says which input
        rules = dp['rules']['rows']
        self.assertEqual([r['status_words'] for r in d['rules']],
                         [bpl.thin_plain(r['status_words']) for r in rules])
        needs = [r for r in d['rules'] if r['status'] == tg.RULE_NEEDS_INPUT]
        self.assertTrue(needs)
        for r in needs:
            self.assertTrue(r['needs'].startswith('Needs the '), r)
            self.assertIn('(case file only)', r['needs'])
        self.assertIn('need an input', d['rules_line'])
        self.assertIn('case file', d['rules_where'])
        # the pinhole band "by agreement" per sheet
        self.assertTrue(any('by agreement' in t for t in d['sheet']))

    def test_not_credible_is_not_used_only_where_the_engine_says_so(self):
        """Review of packages 18 and 19: a not-credible estimate the engine still compares with
        the limits reads "marked not credible" with why, and its compared rows say so; "shown,
        not used" only for a not-used fallback (the engine's ``not_used``)."""
        # a not-credible default-model value that is compared (the fixture as the engine made it)
        r = fixture('doubled-setup')
        e = r['setup_check']['doubled_pass']['estimate']
        self.assertEqual((e['bite_credibility'], e['not_used']), (tg.NOT_CREDIBLE, False))
        s = bpl.setup_summary(r)
        d = s['setup_view']['doubled_part']
        why = 'marked not credible: above the 0.9 to 2.3 kN/mm reported for battery-foil passes'
        self.assertIn(why[0].upper() + why[1:], d['line'])           # a sentence of its own
        self.assertNotIn('not used', d['line'])
        self.assertEqual(d['table']['rows'][0][3],
                         'estimate within the entered limit, on a force marked not credible')
        self.assertIn(why, s['setup_recipe_view']['doubled_row']['line'])
        self.assertNotIn('not used', s['setup_recipe_view']['doubled_row']['line'])
        # a not-used fallback: the engine's not_used and the rows' not-used status
        r = fixture('doubled-setup')
        dp = r['setup_check']['doubled_pass']
        dp['estimate'].update(not_used=True, not_used_reason=tg.FALLBACK_NOT_USED_REASON)
        for row in dp['limit_rows']:
            row.update(status='ESTIMATE_NOT_CREDIBLE_NOT_USED',
                       status_words='not credible: not used',
                       reason=tg.FALLBACK_NOT_USED_REASON)
        r['setup_check']['recipe']['doubled_pass']['estimate'].update(not_used=True)
        s = bpl.setup_summary(r)
        d = s['setup_view']['doubled_part']
        self.assertIn('Not credible (above the 0.9 to 2.3 kN/mm reported for battery-foil '
                      'passes): shown, not used', d['line'])
        for row in d['table']['rows']:
            self.assertTrue(row[3].startswith('not credible: not used'), row)
            self.assertNotIn('on a force marked', row[3])
        self.assertIn('shown, not used', s['setup_recipe_view']['doubled_row']['line'])

    def test_the_recipe_doubled_row_and_pinholes(self):
        rv = summary('doubled-setup')['setup_recipe_view']
        r = rv['doubled_row']
        self.assertEqual(r['title'], 'After the proposal: the doubled pass, an estimate')
        self.assertIn('Estimate 2.49 kN/mm roll force per width', r['line'])
        self.assertIn('forward slip 0.37 (estimate)', r['line'])
        self.assertEqual(r['reduction_from'], 'route')
        ph = rv['pinholes']
        # every grade of the standard by agreement: one line, not three
        self.assertEqual(len(ph['lines']), 1)
        self.assertTrue(ph['lines'][0].startswith('GB/T 3198-2020, every grade: no number at '
                                                  '4.5 µm'))
        self.assertIn('by agreement between supplier and customer', ph['lines'][0])
        self.assertEqual(ph['context']['title'], 'Context, not used by the rule')
        self.assertTrue(ph['context']['items'])

    def test_the_reduction_named_where_it_was_used(self):
        r = fixture('doubled-setup')
        rc = r['setup_check']['recipe']
        dp = rc['doubled_pass']
        for red, src, used, word in ((0.5, 'the tool\'s rule: at most 50 % for a hard doubled '
                                           'pass [LG-CN45B EX]', 'rule', 'the tool\'s rule of 50 %'),
                                     (0.4, 'entered (setup_check.recipe.doubled_reduction)',
                                      'entered', 'the value you entered, 40 %')):
            x = copy.deepcopy(rc)
            x['doubled_pass'] = dict(dp, doubled_reduction=red, doubled_reduction_from=src,
                                     entry_thickness_m=4.5e-6 / (1 - red))
            x['record'].pop('doubled_pass_row', None)
            x['doubled_pass']['estimate'] = dict(dp['estimate'],
                                                 gauge_per_sheet_entry_m=4.5e-6 / (1 - red))
            row = bpl.recipe_doubled_row(x)
            self.assertEqual(row['reduction_from'], used)
            self.assertIn(word, row['before'])
            self.assertEqual(row['num']['doubled_reduction'], red)
            self.assertEqual(plain_problems([row['before'], row['line']]), [])

    def test_plain_words(self):
        s = summary('doubled-setup')
        codes = ('num', 'status', 'kind', 'id', 'source_code', 'class_id', 'group', 'pass_id',
                 'level', 'position', 'role', 'reduction_from', 'items', 'origin')   # not text
        found = list(texts(s['setup_view']['doubled_part'], codes))
        found += list(texts([s['setup_recipe_view']['doubled_row'],
                             s['setup_recipe_view']['pinholes']]))
        self.assertEqual(plain_problems(found), [])
        for t in found:
            self.assertNotIn('SPEC29', t)
            self.assertNotIn('Part 3.1', t)


class SprayBandsAndFlagsTest(unittest.TestCase):
    def test_spray_bands_basis_first(self):
        r = json.loads((ARTIFACTS / 'battery-foil-demo.result.json').read_text(encoding='utf-8'))
        sb = bpl.plain_summary(r)['spray_bands']
        self.assertTrue(sb['basis'].startswith('Your coefficient is a mean around the work roll'))
        self.assertEqual([b['position'] for b in sb['bands']],
                         ['inside the reference band', 'not compared: needs the wetted arc'])
        self.assertIn('not compared on the directly sprayed patch', sb['line'])
        self.assertEqual(plain_problems(list(texts(sb))), [])
        self.assertEqual(sb['bands'][0]['num']['low'], 1000.0)
        # the set-up summary carries them too
        self.assertIsNotNone(bpl.setup_summary(fixture('thin-setup'))['spray_bands'])

    def test_every_block_flag_has_words_and_moved_register(self):
        from physicroll.bite_tribology import ANNEAL_FLAGS
        from physicroll.spray_rows import LAYOUT_FLAGS
        from physicroll.wound_roll import STACK_LAW_FLAGS
        block = (set(tg.FLAGS) | set(tg.THIN_PASS_FLAGS) | set(tg.ONE_STRIP_FLAGS)
                 | set(tg.DOUBLED_RULE_FLAGS) | set(ANNEAL_FLAGS) | set(LAYOUT_FLAGS)
                 | set(STACK_LAW_FLAGS))
        self.assertEqual(len(block), 12)
        for f in block:
            self.assertIn(f, bpl.FLAGS)
            self.assertIn(f, lim.FLAG_REGISTER)
            self.assertEqual(plain_problems(list(bpl.FLAGS[f])), [])
        self.assertEqual(lim.BLOCK_FLAG_REGISTER, {})

    def test_the_two_reworded_flags(self):
        t = bpl.FLAGS['RADIAL_STACK_LAW_IS_AN_INPUT_NO_ALUMINIUM_DATA_FOUND'][0]
        self.assertIn('One measured law for oily aluminium foil is published', t)
        self.assertNotIn('no measured value', t)
        t = bpl.FLAGS['FLOW_STRESS_RATE_TEMPERATURE_FACTOR_APPLIED'][0]
        # the metallurgy review of 2026-12-23: only one of the two sources is that far off
        self.assertIn('a third to a seventh of it', t)
        self.assertIn('gives 0.017 and 0.031', t)
        self.assertNotIn('stops five decades', t)


if __name__ == '__main__':
    unittest.main()
