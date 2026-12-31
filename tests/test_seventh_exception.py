"""The herringbone band in the recipe search only where it applies, and the last old engine words
renamed (owner's decision of 2026-12-24, SPEC29 amendment A9, the seventh recorded exception): the
rule for each alloy, the words, the recorded places, and a result stored before that still reads
the same on the page."""
import copy
import json
import re
import unittest
from pathlib import Path

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bp
from physicroll import band_report as brep
from physicroll import coil_course as cc
from physicroll import recipe_record as rec
from physicroll import recipe_search as rs
from physicroll import setup_check as sc
from tests.test_engine_text_corrections import ARTIFACTS, DEMOS, demo, page, shown, strings
from tests.test_verify_additive import at, changed_again, recorded_result, va

ROOT = Path(__file__).resolve().parents[1]
BAND = 'herringbone_band'
ONLY_FOR = 'the tool applies the band only to Al-Mg alloys with 2 % Mg or more (its own reading), and '
OUR_READING = 'our reading of one laboratory series'
R = {}


def recipe_rules(alloy, magnesium=None, blocking=(), final=30e-6):
    """(rules, evaluator, case) of the battery-foil example with another alloy; no solve."""
    case = json.loads((ROOT / 'scenarios/band_diagnosis_battery_foil.json').read_text('utf-8'))
    case['material']['alloy'] = alloy
    case['material']['magnesium_wt_pct'] = magnesium
    case['setup_check'] = {'product': None, 'provenance': 'test', 'recipe': {
        'mode': 'propose', 'provenance': 'test', 'blocking': list(blocking),
        'tension_share': {'entry': 0.2, 'exit': 0.23}, 'stock_thickness_m': max(50e-6, 2 * final),
        'final_thickness_m': final, 'grid_steps': 18}}
    case = bd.validate_case(case)
    checked, _, _ = sc.route(case, case['setup_check'])
    rules = rs.resolve(case, case['setup_check']['recipe'], checked)
    return rules, rs.PassEvaluator(case, rules, bd.NominalPassStates(case)), case


class TheBandInTheSearch(unittest.TestCase):
    ALLOYS = (('AA5182', None, 'yes', ''), ('AA5052', 2.5, 'yes', ''),
              ('AA1235', None, 'no', 'AA1235 is not one'), ('AA8021', None, 'no', 'AA8021 is not'),
              ('AA3104', 1.2, 'no', 'AA3104 is not one'), ('AA5005', 0.8, 'no', 'AA5005 is not'),
              ('AA5999', None, 'not_known', 'enter its magnesium content'))

    def test_the_check_of_a_pass(self):
        for alloy, mg, applies, why in self.ALLOYS:
            with self.subTest(alloy=alloy):
                rules, ev, _ = recipe_rules(alloy, mg)
                self.assertEqual(rules['herringbone']['applies'], applies)
                c = ev.herringbone(0.487)
                self.assertEqual((c['value'], c['limit'], c['tier']), (0.487, 0.40, BAND))
                if applies == 'yes':
                    self.assertEqual((c['evaluated'], c['within']), (True, False))
                    self.assertTrue(ev.herringbone(0.39)['within'])
                    self.assertAlmostEqual(c['margin'], -0.087, delta=1e-12)
                else:
                    self.assertEqual((c['evaluated'], c['within'], c['margin'], c['status']),
                                     (False, None, None, 'NO_COMPARISON_OTHER_ALLOY'))
                    self.assertFalse(c['blocks'])
                    self.assertIn('no comparison: ' + ONLY_FOR, c['words'])
                    self.assertIn(why, c['words'])

    def test_the_tiers_of_a_search(self):
        for alloy, mg, applies, _ in self.ALLOYS:
            with self.subTest(alloy=alloy):
                asked, _, _ = recipe_rules(alloy, mg, [BAND])
                plain, _, _ = recipe_rules(alloy, mg)
                self.assertEqual(plain['blocking'], rs.DEFAULT_BLOCKING)
                self.assertEqual(BAND in asked['blocking'], applies == 'yes')
                sets = rs.tier_sets(asked['blocking'], asked['tiers'])
                self.assertEqual(sum(BAND in s for s in sets), 2 if applies == 'yes' else 0)

    def test_the_band_asked_for_stops_a_pass_only_where_it_applies(self):
        for alloy, stops in (('AA5182', True), ('AA1235', False)):
            rules, ev, _ = recipe_rules(alloy, None, [BAND])
            _, why = rs.GridSearch(ev, rules).edge(50e-6, 25e-6, rules['blocking'], ())
            self.assertEqual('herringbone' in str(why), stops, alloy)

    def test_the_row_of_the_set_up_table_and_the_search_say_the_same(self):
        for alloy, mg, applies, why in self.ALLOYS:
            got = sc.herringbone_scope({'alloy': alloy, 'magnesium_wt_pct': mg})
            self.assertEqual(got[0], applies)
            self.assertIn(why, got[1])
        row = next(r for r in demo('setup-check')['setup_check']['passes'][0]['rows']
                   if r['class_id'] == 'herringbone')
        self.assertIn(sc.herringbone_scope({'alloy': 'AA1235'})[1], row['sentence'])

    def test_what_is_said_once(self):
        def said(applies, why, asked=False, foil=True):
            return rs.herringbone_sentence({'applies': applies, 'why': why, 'asked': asked,
                                            'foil': foil})
        yes = said('yes', '')
        for part in ('our reading of one laboratory series on 5754-O at sheet gauge',
                     'for alloys other than 1100, about 45 % per pass', '55 % or more with ground',
                     "Mg or more is the tool's own step"):
            self.assertIn(part, yes)
        self.assertNotIn('On foil', yes)
        unknown = sc.herringbone_scope({'alloy': 'AA5999'})[1]
        self.assertIn('enter its magnesium content', unknown)
        for applies, why in (('no', 'AA1235 is not one'), ('not_known', unknown)):
            t = said(applies, why)
            self.assertIn('is not compared: ' + ONLY_FOR + why, t)
            self.assertIn('One patent says passes on all alloys other than 1100 are usually held to '
                          'about 45 %, and that 55 % or more with ground rolls brings herringbone; '
                          'the tool does not apply that.', t)
            self.assertIn('No comparison is not a finding of no herringbone risk. On foil, herringbone '
                          'is published as a breakdown of the oil film: with the rolling oil (its '
                          'temperature and additive level) and the heat load of the pass, and a lower '
                          'reduction is one of the published remedies. No published limit on the '
                          'reduction per pass was found for foil alloys, so the search does not judge '
                          'it.', t)
            self.assertNotIn('foil', said(applies, why, foil=False))
            self.assertNotIn('you asked for it', t)
            self.assertIn('though you asked for it', said(applies, why, True))

    def test_the_foil_sentence_is_for_a_product_of_foil_gauge(self):
        for gauge, foil in ((30e-6, True), (0.2e-3, True), (0.25e-3, False)):
            rules, _, _ = recipe_rules('AA3104', final=gauge)
            self.assertEqual(rules['herringbone']['foil'], foil, gauge)

    def test_the_band_is_nowhere_called_published(self):
        texts = [rs.TIER[BAND]['origin'], rs.TIER[BAND]['source'], rs.HERRINGBONE_BASIS,
                 rs.limit_words({'tier': BAND}), bpl.RECIPE_QUESTION_BY_ID[
                     'recipe_block_herringbone'].help_more]
        self.assertIn(OUR_READING, texts[0])
        self.assertIn(OUR_READING, texts[3])
        row = next(r for r in demo('setup-check')['setup_check']['passes'][0]['rows']
                   if r['class_id'] == 'herringbone')
        self.assertIn(OUR_READING, row['sentence'])
        self.assertIn(OUR_READING, row['limit_source']['standard'])
        judged = dict(row, status='OUTSIDE_LIMIT', margin=-0.081, margin_fraction=-0.2)
        texts += [row['sentence'], row['plain_name'], row['limit_source']['standard'],
                  sc._origin_words(row), bpl._row_short(row)['line'],
                  bpl._row_short(judged)['line'], brep.sc_origin_words(row)]
        for t in texts:
            self.assertNotIn('published', t)
        self.assertEqual(row['limit_origin'], 'published')        # the stored code did not move

    def test_the_record_says_whether_the_band_stops_a_pass(self):
        for stops in (True, False):
            sp = {'checks': [{'tier': BAND, 'blocks': stops}]}
            self.assertEqual(rec._made_to_stop(sp, BAND), stops)
            self.assertFalse(rec._made_to_stop(sp, 'model_range'))
        self.assertFalse(rec._made_to_stop(None, BAND))

    def test_the_question_says_for_which_alloys_it_acts(self):
        q = bpl.RECIPE_QUESTION_BY_ID['recipe_block_herringbone']
        self.assertIn('only for Al-Mg alloys with 2 % Mg or more', q.help)

    def test_the_band_and_the_ceiling_did_not_move(self):
        self.assertEqual(rs.bsig.HERRINGBONE_ELEVATED_REDUCTION, 0.40)
        self.assertEqual(rs.DEFAULT_MAX_REDUCTION, 0.60)


class TheRecipeExample(unittest.TestCase):
    def test_no_mark_and_the_count_without_the_band(self):
        s = demo('recipe')['setup_check']['recipe']['search']
        self.assertEqual(s['marking'], ['model_range'])
        # SPEC29 A12: six passes, the last one marked by the roll-gap model's reported range only
        self.assertEqual([p['marks_outside'] for p in s['passes']],
                         [[]] * 5 + [["the roll-gap model's reported range of 0.9 to 2.3 kN/mm "
                                      "(the model's range)"]])
        self.assertEqual([(c['blocking'], c['passes'], c['marks_outside'])
                          for c in s['counts_by_tiers']],
                         [(list(rs.DEFAULT_BLOCKING), 6, 1),
                          (list(rs.DEFAULT_BLOCKING) + ['model_range'], 6, 0)])
        self.assertEqual(sum(ONLY_FOR in t for t in s['sentences']), 1)

    def test_the_record_and_your_values(self):
        block = demo('recipe')['setup_check']['recipe']
        for p in block['passes']:
            c = next(c for c in p['rows'] if c['quantity_id'] == 'herringbone')
            self.assertNotIn('tier', c)
            self.assertIsNone(c['margin'])
            self.assertIn('AA1235 is not one', c['sentence'])
            self.assertIsNone(rec._cell_window(c, None)[0])
        for row in block['comparison']['run_rows']:
            for e in row['entries']:
                if e['row'] == 'herringbone':
                    self.assertIsNone(e['window'])


# an old text of a stored result -> the engine's text now: one wording on the page
SAME_ON_THE_PAGE = {
    'substantial asperity contact (Lambda < 1)':
        'substantial asperity contact (oil film ÷ roughness below 1)',
    'hydrodynamic (Lambda > 3)': 'hydrodynamic (oil film ÷ roughness above 3)',
    'Lambda = 0.38 (tribology inlet film at the operating point)':
        'oil film ÷ roughness = 0.38 (tribology inlet film at the operating point)',
    'both strip faces run against a work roll (no matte sheet-to-sheet face)':
        'both strip faces run against a work roll (no matt sheet-to-sheet face)',
    'UACJ sells 10 µm 8021 as bright/matte': 'UACJ sells 10 µm 8021 as bright/matt',
    'matte surface and loss of tension': 'matt surface and loss of tension',
    'Outside a marking tier (it marks, it does not block): the model range.':
        'Outside a limit that only marks (it does not stop a pass): the model range.',
    'Closest to a blocking limit: pass 4, the coil limit.':
        'Closest to a limit that stops a pass: pass 4, the coil limit.',
    'the limits the tool knows of (the blocking tiers), from':
        'the limits the tool knows of (the limits that stop a pass), from',
    'the grid route with the largest smallest margin of the blocking tiers (equal reductions are '
    'outside a blocking limit)':
        'the grid route with the largest smallest margin of the limits that stop a pass (equal '
        'reductions are outside one of them)',
    'outside the window (a marking tier: it marks, it does not block);':
        'outside the window (a limit that only marks: it does not stop a pass);',
    'Reduction against the herringbone band (marks, does not block)':
        'Reduction against the herringbone band',
    '(71.9 wraps of the entry strip), at 4020 s': '(71.9 laps of the entry strip), at 4020 s',
    'your value 5 wraps; the proposed value 10 wraps, difference -5 wraps':
        'your value 5 laps; the proposed value 10 laps, difference -5 laps',
    'roll-gap model inside its range (marks, does not block)':
        'roll-gap model inside its range (only marks)',
    "the roll-gap model's range marks a pass and does not block it":
        "the roll-gap model's range marks a pass and does not stop it",
    '4 marks outside a marking tier on the proposed passes (each pass says which); a marking tier '
    'does not block.':
        'On the proposed passes, 4 values lie outside a limit that only marks and does not stop a '
        'pass (each pass says which).',
    'Fewest passes, the entered mill limits and the published product limit blocking: 4.':
        'Fewest passes, the entered mill limits and the published product limit stopping a pass: 4.',
    'A step, wrap or mandrel feature repeats': 'A step, a lap or a mandrel feature repeats',
    # the herringbone band is the tool's reading, not a published limit
    'Herringbone (pass reduction against the published bands) on S1: 48.1 %; no comparison: the '
    'published onset band, 40 to 45 % reduction, is for Al-Mg alloys with 2 % Mg or more, and '
    'AA1235 is not one.':
        "Herringbone (pass reduction against the tool's band) on S1: 48.1 %; no comparison: the onset "
        'band, 40 to 45 % reduction (our reading of one laboratory series), is applied only to Al-Mg '
        'alloys with 2 % Mg or more, and AA1235 is not one.',
    'limit at most 40 %, published: the published onset band of 0.40 to 0.45 reduction.':
        'limit at most 40 %, the onset band of 0.40 to 0.45 reduction, our reading of one laboratory '
        'series.',
    'against the published herringbone band of 40 % (published)':
        'against the herringbone band of 40 % (our reading of one laboratory series)',
    'Wraps left on the entry spool': 'Laps left on the entry spool',
    'Wraps on the rewind before tension': 'Laps on the rewind before tension',
    'air between the wraps holds less strip': 'air between the laps holds less strip',
    'the radius grows by H / phi a wrap [D]': 'the radius grows by H / phi a lap [D]',
    'no model of first-wrap holding): about 1.5 wraps with a gripper':
        'no model of how the first laps hold): about 1.5 laps with a gripper',
    'stacks up wrap by wrap in the coil': 'stacks up lap by lap in the coil',
    'false (fixed to the mother coil, not the mill)':
        'false (fixed to the incoming coil, not the mill)',
    'worse toward the outer laps and follows the mother coil.':
        'worse toward the outer laps and follows the incoming coil.'}
OLD = re.compile(r'Lambda [<>=] ?\d|\bmatte\b(?!-side)|\bmarking tier|\bblocking (?:tiers|limit)|'
                 r'(?<!outer )(?<!strip )\bwraps\b|\bwrap by wrap\b|first-wrap|'
                 r'\bfixed to the mother coil|follows the mother coil\.$', re.I)
# looked up as a string, or a unit code of the input
LEFT = ('worse toward outer wraps', 'wraps')
SOURCE = 'Reid & Schey (1978)'                               # what a cited paper is about


class TheRenamedWords(unittest.TestCase):
    def test_no_old_word_in_the_worked_examples(self):
        for n in DEMOS:
            result = {k: v for k, v in demo(n).items() if k != 'inputs'}       # the case's notes
            for t in set(strings(result)):
                if t not in LEFT and SOURCE not in t:
                    self.assertIsNone(OLD.search(t), f'{n}: {t}')

    def test_the_unit_code_stays_and_its_words_are_laps(self):
        self.assertEqual(cc.UNITS['heel_wraps'], 'wraps')
        self.assertEqual((sc.q(10, 'wraps'), rec._q(10, 'wraps')), ('10 laps', '10 laps'))

    def test_wetting_tension_in_the_catalogue(self):
        text = bp.render_reference_markdown()
        self.assertIn('| Wetting tension | Set mainly by oil carried out', text)
        self.assertNotRegex(text, r'bright/matte|Wettability \(dyne\)|dyne level|dyne ≥')

    def test_a_stored_text_reads_as_the_new_one(self):
        for old, new in SAME_ON_THE_PAGE.items():
            with self.subTest(old=old):
                self.assertNotEqual(old, new)
                for words in (page, bpl.rc_plain):
                    self.assertEqual(words(old), words(new))
                for a, b in bpl._ENGINE_NAMES:                  # nothing to change in the new one
                    self.assertEqual(a.sub(b, new), new)

    def test_a_cast_streak_keeps_the_mother_coil(self):
        for t in ('The streak follows the mother coil.', 'next coil of the same mother coil'):
            self.assertIn('mother coil', page(t))
        # the verb is not a lap of the coil
        for t in ('List every roll the strip wraps.', 'the foil wraps the roll',
                  'content near one end wraps to the other'):
            self.assertEqual(page(t), t)

    def test_the_summary_of_a_result_with_the_old_texts(self):
        """Worked examples with the renamed texts put back as they were stored."""
        back = (('oil film ÷ roughness below 1', 'Lambda < 1'),
                ('oil film ÷ roughness above 3', 'Lambda > 3'),
                ('oil film ÷ roughness = ', 'Lambda = '), ('bright/matt', 'bright/matte'),
                ('no matt sheet', 'no matte sheet'), ('lap by lap', 'wrap by wrap'),
                ('fixed to the incoming coil', 'fixed to the mother coil'),
                ('follows the incoming coil.', 'follows the mother coil.'),
                (' laps of the entry strip', ' wraps of the entry strip'),
                (' laps stay on the spool', ' wraps stay on the spool'),
                ('air between the laps', 'air between the wraps'),
                ('laps left on the', 'wraps left on the'),
                ('Laps left on the', 'Wraps left on the'),
                ('laps on the rewind', 'wraps on the rewind'),
                ('Laps on the rewind', 'Wraps on the rewind'),
                ('the limits that stop a pass)', 'the blocking tiers)'),
                ('Closest to a limit that stops a pass:', 'Closest to a blocking limit:'))
        used = set()
        for name in ('along-coil', 'recipe'):
            text = json.dumps(demo(name), ensure_ascii=False)
            for a, b in back:
                if a in text:
                    used.add(a)
                    text = text.replace(a, b)
            for make in (bpl.setup_summary, bpl.plain_summary, bpl.recipe_view):
                a, b = (shown(json.loads(json.dumps(make(copy.deepcopy(r)))))
                        for r in (json.loads(text), demo(name)))
                self.assertEqual(a, b, (name, make.__name__))
        self.assertEqual({a for a, _ in back} - used, set())


class TheRecordedPlaces(unittest.TestCase):
    # what the band reached in the recipe example, beside its own cells, entries and checks
    A = re.compile(r'\.setup_check\.recipe\.(?:search\.|comparison\.|limitations\[2\]|passes\[|'
                   r'states\.P4[^\[]*\.cells\[55\]\.)')

    @classmethod
    def setUpClass(cls):
        cls.fifth, cls.sixth, cls.seventh, *cls.later = va.recorded_blocks()

    def test_each_place_holds_the_recorded_value(self):
        self.assertEqual(set(self.seventh), {f'{n}-demo.result.json' for n in DEMOS}
                         | {'product-survey.result.json'})
        not_words = set()
        for name, paths in self.seventh.items():
            committed, later = recorded_result(name, self.later)
            for path, (before, after) in paths.items():
                self.assertNotEqual(before, after)
                if changed_again(name, path, after, later):
                    continue
                if after is None:
                    self.assertRaises((KeyError, IndexError), at, committed, path)
                    not_words.add((name, path))
                    continue
                value = at(committed, path.removesuffix(' (list)'))
                self.assertEqual(va.digest(value), after, path)
                if not isinstance(value, str):
                    not_words.add((name, path))
                for earlier in (self.sixth, self.fifth):
                    if path in earlier.get(name, {}):
                        self.assertEqual(earlier[name][path][1], before, path)
                        break
        # a value that is no text changed only where the herringbone band of the search stood
        self.assertEqual({n for n, _ in not_words}, {'recipe-demo.result.json'})
        for _, path in not_words:
            self.assertRegex(path, self.A)

    def test_the_group_no_longer_called_published(self):
        groups = json.loads(va.EXCEPTIONS.read_text(encoding='utf-8'))['seventh_groups']
        (name, files), = groups.items()
        self.assertEqual(name, 'the herringbone band is no longer called published')
        for f, paths in files.items():
            committed = json.loads((ARTIFACTS / f).read_text(encoding='utf-8'))
            self.assertLessEqual(set(paths), set(self.seventh[f]))
            for path in paths:
                t = at(committed, path)
                self.assertIsInstance(t, str)
                self.assertNotRegex(t, r'published (?:onset )?bands?\b|published 0\.40')

    def test_the_reports_say_the_new_words(self):
        for n in DEMOS:
            t = (ARTIFACTS / f'{n}-demo.report.html').read_text(encoding='utf-8')
            for old in ('Lambda &lt; 1', 'marking tier', 'blocking tier', 'wrap by wrap',
                        'bright/matte'):
                self.assertNotIn(old, t, n)
        self.assertIn('AA1235 is not one', (ARTIFACTS / 'recipe-demo.report.html')
                      .read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
