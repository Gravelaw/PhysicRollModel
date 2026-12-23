"""Issue 88, family 2: the rows of the rule-based kinds of fault, held to their word budgets.

A row shows its answers (at most 15 words each way), the short check (at most 16), the first
computed line (at most 25, with its number, where it comes from and "not a limit" where the long
text says so) and, in at most 8 words, what is our reading and not published. The full texts are
in the row's fold, from the same summary. Pinned over one run per kind, the 15 µm sticking case
and every case of issue 101 (``tests_browser.fixtures.fault_runs``). The page itself is measured
in ``tests_browser/test_rows.py``. Software verification of the interface only.
"""
import copy
import re
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_width as bw
from tests import test_band_app_issue95_kinds as kinds
from tests import test_band_app_issue95_kinds2 as kinds2
from tests_browser import fixtures

SPEAKS_WORDS, CHECK_WORDS, COMPUTED_WORDS, BASIS_WORDS = 15, 16, 25, 8
ORIGIN = re.compile(r"(?:the typical mill's|the worked example's|the starting point's)")
COUNTS = {'published': 20, 'mixed': 61, 'ours': 2}


def words(text):
    return len([w for w in text.split() if re.search(r'[A-Za-z0-9]', w)])


def results():
    """{name: the engine's result} of the fault runs, worked out once."""
    if not hasattr(results, 'made'):
        results.made = {n: bd.diagnose(fixtures.fault_case(n, kinds.PRESETS)[1])
                        for n in fixtures.fault_runs()}
    return results.made


def computed_of(case):
    return [(r['id'], r['computed']) for r in bd.diagnose(case)['fault_view']['rows']
            if r.get('computed')]


class Rows(unittest.TestCase):
    def rows(self):
        for name, result in results().items():
            for r in bpl.fault_summary(result)['fault_view']['rows']:
                yield name, r

    def test_every_kind_is_there(self):
        self.assertEqual({r['fault_kind'] for r in results().values()},
                         {k for k in bf.KIND_IDS if bf.rules_of(k)})

    def test_the_row_keeps_its_budgets(self):
        for name, r in self.rows():
            with self.subTest(run=name, row=r['id']):
                self.assertLessEqual(words(r['short_check']), CHECK_WORDS)
                self.assertLessEqual(words(r['computed_short']), COMPUTED_WORDS)
                self.assertLessEqual(words(r['basis_words']), BASIS_WORDS)
                self.assertEqual(bool(r['computed_short']), bool(r['computed_lines']))
                for side in ('speaks_for', 'speaks_against'):
                    first, full = r[side + '_first'], r[side]
                    shown = '; '.join(first['items'])
                    if first['more']:
                        shown += f'; + {first["more"]} more'
                    self.assertLessEqual(words(shown), SPEAKS_WORDS)
                    self.assertLessEqual(len(first['items']), 3)
                    self.assertEqual(first['items'], full[:len(first['items'])])
                    self.assertEqual(len(first['items']) + first['more'], len(full))
                    self.assertEqual(bool(first['items']), bool(full))

    def test_no_single_answer_is_longer_than_the_budget(self):
        for rule in bf.RULES:
            for cond in rule.supports + rule.contradicts:
                text = bf.answer_words(rule.kind, cond)
                self.assertLessEqual(words(text), SPEAKS_WORDS - 2, (rule.id, text))

    def test_long_lists_are_cut_and_counted(self):
        for items, want in ((['a b c'] * 5, (3, 2)), (['w ' * 8, 'w ' * 7], (2, 0)),
                            (['w ' * 8, 'w ' * 8], (1, 1)), (['w ' * 7, 'w ' * 7, 'w'], (3, 0)),
                            (['w ' * 7, 'w ' * 7, 'w w'], (1, 2)),
                            ([], (0, 0))):
            got = bpl._speaks_first(items)
            self.assertEqual((len(got['items']), got['more']), want)

    def test_the_full_texts_are_in_the_summary_and_drawn(self):
        for name, result in results().items():
            view = bpl.fault_summary(result)['fault_view']['rows']
            for r, x in zip(view, result['fault_view']['rows']):
                self.assertEqual((r['check'], r['mechanism'], r['note'], r['speaks_for']),
                                 (x['check'], x['mechanism'], x['note'], x['speaks_for']))
                self.assertEqual(r['sources_count'], len(x['sources']))
                for s in x['sources']:
                    self.assertIn(s['read_words'], r['read_line'])
        js = assets.APP_JS
        fold = js[js.index('function faultFold'):js.index('function faultRow')]
        for key in ('speaks_for', 'speaks_against', 'check', 'computed_lines', 'computed_note',
                    'mechanism', 'sources_line', 'note', 'read_line'):
            self.assertRegex(fold, r'\br\.' + key + r'\b')
        self.assertIn('S.openMore[key]', fold)


class Basis(unittest.TestCase):
    def test_every_rule_has_a_basis(self):
        got = {r.id: bf.basis_of(r.id) for r in bf.RULES}
        for rid, (kind, said) in got.items():
            with self.subTest(rule=rid):
                self.assertIn(kind, COUNTS)
                self.assertEqual(kind == 'published', said == '')
                self.assertLessEqual(words(said), BASIS_WORDS)
                self.assertTrue(not said or said.startswith('Our reading'))
        self.assertEqual({k: sum(1 for v in got.values() if v[0] == k) for k in COUNTS}, COUNTS)
        self.assertLessEqual(set(bf.PARTLY_OURS) | set(bf.OURS), set(bf.RULE_BY_ID))
        self.assertFalse(set(bf.PARTLY_OURS) & set(bf.OURS))

    def test_the_basis_says_what_the_note_says(self):
        """A note that says "our reading" has the tag; a tag without those words in its note
        rests on a note that says how the source was read."""
        for r in bf.RULES:
            ours = bf.basis_of(r.id)[0] != 'published'
            with self.subTest(rule=r.id):
                if 'our reading' in r.note.lower():
                    self.assertTrue(ours)
                elif ours:
                    self.assertRegex(r.note, r'\bis read (?:here|from)\b')

    def test_the_tag_is_on_the_row(self):
        for result in results().values():
            for r in bpl.fault_summary(result)['fault_view']['rows']:
                self.assertEqual((r['basis'], r['basis_words']), bf.basis_of(r['id']))
        self.assertIn('data-basis', assets.APP_JS)


class ComputedShort(unittest.TestCase):
    def check(self, name, comp):
        short, full = comp['short'], ' '.join(comp['lines'] + [comp.get('note', '')])
        with self.subTest(row=name, short=short):
            self.assertLessEqual(words(short), COMPUTED_WORDS)
            self.assertRegex(short, r'\d')
            self.assertTrue(short.endswith('.') and not short.endswith('..'))
            return short, full

    def test_number_origin_and_not_a_limit(self):
        seen = set()
        for name, result in results().items():
            for r in result['fault_view']['rows']:
                if not r.get('computed'):
                    continue
                short, full = self.check((name, r['id']), r['computed'])
                seen.add(r['id'])
                with self.subTest(run=name, row=r['id'], short=short):
                    whose = ORIGIN.search(' '.join(r['computed']['lines']))
                    if whose:
                        self.assertIn('from ' + whose.group() + ' values', short)
                    if (re.search('not a limit', full)
                            and r['computed']['kind'] not in ('roll_pitch', 'coil_pitch')):
                        self.assertIn('not a limit', short)
        self.assertGreaterEqual(seen, {
            'air_wound_in', 'roll_eccentricity', 'coil_locked', 'speed_effect', 'slow_drift',
            'incoming', 'wound_too_tight', 'lap_slip_damage', 'bright_lap_contact', 'heavy_oil',
            'oil_starved', 'span_troughs'})

    def test_each_number_of_the_short_line_is_in_the_long_one(self):
        """No number changes: every number of a first line stands in the full text."""
        for name, result in results().items():
            for r in result['fault_view']['rows']:
                if r.get('computed'):
                    full = ' '.join(r['computed']['lines'] + [r['computed'].get('note', '')])
                    for n in re.findall(r'\d+(?:\.\d+)?', r['computed']['short']):
                        self.assertRegex(full, r'(?<![\d.])' + re.escape(n) + r'(?![\d])',
                                         (name, r['id'], r['computed']['short']))

    def test_spacings_that_fit_one_two_and_no_roll(self):
        for kind, rid in (('holes', 'roll_hole'), ('thickness', 'roll_eccentricity')):
            for pitches in ([0.785], [0.785, 2.5], [0.0123, 0.785], [1.0053]):
                case = kinds.case_of(fault_kind=kind)
                case['observation']['pitch_observations'] = [
                    {'exit_speed_m_s': 5.0, 'pitch_m': p} for p in pitches]
                comp = dict(computed_of(case))[rid]
                short, _ = self.check(rid, comp)
                self.assertIn("from the typical mill's values", short)
                self.assertEqual('more below' in short, len(pitches) > 1)
                # a roll out of round is a work or a backup roll: a spacing that fits neither says so
                self.assertEqual('neither work nor backup roll' in short,
                                 'fits neither the work roll nor' in comp['lines'][
                                     1 if pitches[0] == 0.0123 else 0])

    def test_coil_repeat(self):
        for pitches in ([1.6], [1.6, 0.7], [0.7]):
            case = kinds.case_of(fault_kind='thickness')
            case['observation']['pitch_observations'] = [
                {'exit_speed_m_s': 5.0, 'pitch_m': p} for p in pitches]
            short, _ = self.check('coil_locked', bf.coil_pitch(case))
            self.assertIn("coil size", short)

    def test_winding(self):
        case = kinds2.case_of(fault_kind='coil')
        maker = next(c for c in vars(kinds2).values() if isinstance(c, type)
                     and hasattr(c, 'test_hoop_compression_is_the_sections_own'))()
        for kw in ({}, kinds2.NIP):
            case = maker.case(stack_law_kind='published_law', **kw)
            w = bw.coil_beside_fault(case)
            short, _ = self.check('hoop', bf.coil_hoop(w, case))
            self.assertIn('MPa', short)
            self.assertIn('not a limit', short)
            self.check('air', bf.coil_air(w, case))

    def test_an_entered_sideways_stress(self):
        case = kinds.case_of(fault_kind='wrinkle')
        spans = bw.spans_beside_fault(case)
        for value, said in ((-1e4, 'below'), (-9e4, 'at or above')):
            rows = copy.deepcopy(spans)
            hit = rows['entry_span']
            hit['lateral_compressive_stress_pa'] = value
            comp = bf.span_troughs(rows, case)
            short, _ = self.check('spans', comp)
            self.assertIn(said, short)

    def test_the_route(self):
        case = bpl.case_from_answers(
            kinds.answers('example_battery_foil', fault_kind='edge'),
            kinds.PRESETS['example_battery_foil'])
        short, _ = self.check('ductility', dict(computed_of(case))['ductility'])
        self.assertIn('no crack limit is published', short)


if __name__ == '__main__':
    unittest.main()
