"""Issue 88, family 5: the computed blocks of the results, held to their word budget.

A computed block shows what the model computed: the add-on cards, "Thinner or thicker",
"Temperature", and on the set-up result the strip break indicators, output and drive energy, the
surface for coating, "Along the coil", the proposed passes, "Between the passes" and the doubled
pass. Each has at most two caveat lines above its table or chart, no visible sentence over 30
words and no sentence over 45 in its folds; it says what it was computed from, and that it
changes nothing where that is so. Pinned over the eleven worked examples, the made set-up results
and one run per rule-based kind. The drawn page is measured in the browser tests; that no sentence
was lost is ``tests_browser/test_nothing_lost.py``. Software verification of the interface only.
"""
import copy
import json
import re
import unittest
from unittest import mock

from physicroll import band_app_assets as assets
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from tests.test_band_app_issue88_first_screen import results
from tests_browser import fixtures

MADE = (*fixtures.THIN_DEMOS, *fixtures.BETWEEN_DEMOS, *fixtures.HEADER_FEED_DEMOS)
CAVEATS, VISIBLE, FOLD = 2, 30, 45
CODE = re.compile(r'\bverdict\b|\brejected\b|\b[a-z]+_[a-z_]+\b|\b[A-Z]+_[A-Z_]+\b|—|->', re.I)
SI = re.compile(r'\d m/s(?![²2/\w])|\d MN\b|\d k?N m\b|\bMW\b')
FROM = ('typical values', 'your values', 'your logged force')


def words(text):
    return len([w for w in text.split() if re.search(r'[A-Za-z0-9]', w)])


def longest(texts):
    return max(((words(s), s) for t in texts if t for s in re.split(r'(?<=[.!?]) ', t)),
               default=(0, ''))


def card_block(c):
    # above the chart: what the block says (the takeaway) and the line on where it comes from
    return (c['id'], [c.get('basis')], [c['takeaway'], c.get('basis'), c['how_to_read'],
                                        c.get('caveat'), *(c.get('meaning') or [])],
            [*c['details'], *c['text_alternative']])


def band_blocks(s):
    for c in s.get('addon_cards') or []:
        if not c.get('left_out'):
            yield card_block(c)
    g, t = s['gauge_view'], s['temperature_view']
    if g.get('available') and len(g['passes']) > 1:
        yield ('gauge', [g['basis']], [g['direction_short'] or g['direction_text'], g['basis']],
               g['direction_more'])
    if t.get('available'):
        yield 'temperature', [t['basis']], [t['basis'], t['caveat']], []


def setup_blocks(s):
    v, a, b, r = (s['setup_view'], s['along_coil_view'], s['between_passes_view'],
                  s['setup_recipe_view'])
    x = v['break_indicators'] or {}
    rows = [q for p in x.get('passes') or [] for q in p['rows']]
    if x:                                   # None in a fixture made before the block
        yield ('breaks', [x['statement']],
               [x['statement'], x['source_line'], x['stock']['sentence'],
                *(q['short'] or q['sentence'] for q in rows)],
               [t for q in rows for t in [*(q['sentence_lines'] if q['short'] else ()),
                                          *q['details']]])
    x = v['output_energy']
    if x:
        yield ('output', [x['statement'], x['drives_only']], [x['statement'], x['drives_only']],
               [*x['notes'], x['source_line']])
    x = v['surface_for_coating']
    if x:
        yield ('coating', [x['statement'], x['requirement'] + ' ' + x['no_prediction']],
               [x['statement'], x['requirement'], x['no_prediction'], x['answers'],
                x['roughness_first'], x['roughness_hint']],
               [*(t for m in x['lines'] for t in m['parts']), *x['notes'], x['roughness_more'],
                *x['roughness_notes'], x['roughness_reference'], x['source_line']])
    x = v['doubled_part']
    if x and not x['failed']:
        yield ('doubled', [x['lead']], [x['lead'], x['line'], x['gauges']],
               [*x['sheet'], *x['not_built'], *x['details'], x['floor'],
                *((x['records'] or {}).get('lines') or []),
                *(t for q in x['rules'] for t in q['parts'])])
    if a.get('available') and not a['failed']:
        lines = [ln for p in a['passes'] for ln in p['lines']]
        yield ('along', [a['statement'], a['ramp_sentence']],
               [a['statement'], a['ramp_sentence'], a['ends_short'],
                *(ln['fact'] or ln['text'] for ln in lines)],
               [*a['ends_lines'], *a['inputs'], *a['limitations'], a['film'],
                *(t for ln in lines for t in ln['text_lines'] + ln['sentences']),
                *(t for ln in lines for k in ln['blocks'] for t in k.get('sentences') or [])])
        x = a['off_gauge']
        if x and x['available']:
            yield ('off_gauge', [x['statement'], x['passes'][0]['short'] or x['passes'][0]['text']],
                   [x['statement'], *(p['short'] or p['text'] for p in x['passes'])],
                   [*x['notes'], *(p['text'] for p in x['passes'] if p['short'] and
                                   not p['assessed'])])
    if b.get('available') and b.get('chart'):
        yield 'between', [b['basis']], [b['sentence'], b['basis']], b['how']
    if r.get('available') and r.get('proposed'):
        d = r['doubled_row'] or {}
        yield ('recipe', [r['statement'], r['doubled']],
               [r['statement'], r['doubled'], r['sentence'], *r['more'], d.get('line'),
                d.get('before')],
               [*r['bound_lines'], *r['more_fold'], *r['doubled_lines'], *r['comparison'],
                *r['check'], *((r['pinholes'] or {}).get('lines') or []),
                *(((r['pinholes'] or {}).get('context') or {}).get('items') or [])])


def blocks(s):
    if s.get('fault_kind'):
        line = s['fault_view'].get('computed_line')
        return [('shortlist', [line], [line, *(r['computed_short'] for r in
                                               s['fault_view']['rows'])], [])] if line else []
    return list(setup_blocks(s) if s.get('way_in') == 'setup' else band_blocks(s))


def summaries():
    out = {n: bpl.plain_summary(r) for n, (r, _) in results().items()}
    out.update({n: bpl.plain_summary(copy.deepcopy(fixtures.committed(n))) for n in MADE})
    return out


class Budget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sums = summaries()
        cls.blocks = {n: blocks(s) for n, s in cls.sums.items()}

    def _each(self):
        for name, bs in self.blocks.items():
            for b in bs:
                yield name, b

    def test_every_covered_block_is_seen(self):
        seen = {b[0] for bs in self.blocks.values() for b in bs}
        self.assertLessEqual({
            'shapemeter', 'hotcold', 'friction', 'heatshare', 'loop', 'steptest', 'stepfit',
            'hotstripe', 'milllimits', 'rollstack', 'rollgap', 'transfer', 'recipe', 'gauge',
            'temperature', 'breaks', 'output', 'coating', 'doubled', 'along', 'off_gauge',
            'between', 'shortlist'}, seen)

    def test_at_most_two_caveat_lines_above_the_table(self):
        for name, (bid, caveats, _, _) in self._each():
            with self.subTest(result=name, block=bid):
                self.assertLessEqual(len([c for c in caveats if c]), CAVEATS)

    def test_no_visible_sentence_is_over_thirty_words(self):
        for name, (bid, _, visible, _) in self._each():
            with self.subTest(result=name, block=bid):
                n, text = longest(visible)
                self.assertLessEqual(n, VISIBLE, text)

    def test_no_sentence_in_a_fold_is_over_forty_five_words(self):
        for name, (bid, _, _, fold) in self._each():
            with self.subTest(result=name, block=bid):
                n, text = longest(fold)
                self.assertLessEqual(n, FOLD, text)

    def test_no_code_words_and_the_units_as_entered(self):
        for name, (bid, _, visible, fold) in self._each():
            for t in [x for x in visible + fold if x]:
                self.assertNotRegex(t, CODE)
                if 'pilot mill' not in t and 'e-folding' not in t:      # a law, asked in m/s
                    self.assertNotRegex(t, SI)


class Origin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sums = summaries()

    def test_a_block_says_what_it_was_computed_from(self):
        for name, s in self.sums.items():
            for bid, caveats, _, _ in blocks(s):
                if bid in ('coating', 'recipe', 'shortlist'):
                    continue          # published figures; the lines of a rule say it themselves
                with self.subTest(result=name, block=bid):
                    self.assertTrue(any(f in ' '.join(c for c in caveats if c) for f in FROM))

    def test_only_a_card_the_scores_do_not_read_says_it_changes_nothing(self):
        for s in self.sums.values():
            for c in s.get('addon_cards') or []:
                self.assertEqual(bpl.NO_CHANGE_SHORTLIST in c.get('basis', ''),
                                 c['id'] in bpl.CARDS_BESIDE_THE_SHORTLIST
                                 and not c.get('left_out'))
                self.assertNotIn(c['id'], () if c['id'] in bpl.CARDS_BESIDE_THE_SHORTLIST else
                                 ('milllimits',))

    def test_the_origin_follows_the_answers(self):
        case = fixtures.committed('mill-data-demo')['inputs']
        self.assertEqual(bpl.computed_from(case), 'typical values')
        org = bpl.value_origins(case)
        keys = sorted(org)
        for own, want in ((keys, 'your values'), (keys[:3], 'your values and typical ones')):
            with mock.patch.object(bpl, 'value_origins', lambda c, own=own: {
                    k: 'measured' if k in own else 'preset' for k in org}):
                self.assertEqual(bpl.computed_from(case), want)
        with mock.patch.object(bpl, 'value_origins', lambda c: {k: 'preset' for k in org}):
            # a mill's own case without a note: nobody marked its values, so nothing is said
            self.assertEqual(bpl.computed_from(dict(case, synthetic=False)), '')
        with mock.patch.object(bpl, 'value_origins', lambda c: {}):
            self.assertEqual(bpl.computed_from(case), '')

    def test_a_logged_force_is_named(self):
        r = fixtures.committed('setup-check-forces-demo')
        self.assertIn('your logged force', bpl.setup_origin(r))
        self.assertNotIn('logged', bpl.setup_origin(fixtures.committed('setup-check-demo')))


def beside_case(entries):
    """The mill-data example on a coarse grid; with ``entries``, every group of step 3 whose card
    says that it changes nothing in the shortlist is filled in as well."""
    c = json.loads((fixtures.SCENARIOS / 'band_diagnosis_mill_data.json').read_text('utf-8'))
    along = json.loads((fixtures.SCENARIOS / 'band_diagnosis_along_coil.json').read_text('utf-8'))
    foil = json.loads((fixtures.SCENARIOS / 'band_diagnosis_battery_foil.json').read_text('utf-8'))
    w, meas, limits, rules = (c['width_model'], c['measurement'], c['mill_limits'],
                              c['recipe_checks'])
    temperature = w['strip_temperature']
    c.update(measurement=None, mill_limits=None, recipe_checks=None, schedule=[])
    c['model_options']['thermal_sensitivity'] = 'off'
    w.update(strip_temperature=None, roll_stack=None, lateral_flow=None, local_coupling=None,
             numerics={'axial_cell_m': 0.02, 'radial_cells': 6, 'time_step_s': 5.0})
    if entries:
        c['measurement'] = {
            'shapemeter': dict(meas['shapemeter'], neighbour_spreading_fraction=0.1,
                               resolution_i_units=5.0),
            'thickness_gauge': {'spot_length_m': 0.5, 'time_constant_s': 0.05,
                                'provenance': 'test'},
            'pass_records': [{'label': 'r', 'separating_force_n': 3.0e6,
                              'forward_slip_fraction': 0.03, 'provenance': 'test'}]}
        c.update(mill_limits=dict(limits, max_separating_force_n=1e6),
                 recipe_checks=dict(rules, coil_temperature_k=370.0),
                 foil_gauge_control=dict(along['foil_gauge_control'], gauge_time_constant_s=None))
        w.update(strip_temperature=temperature,
                 zone_step_test=foil['width_model']['zone_step_test'],
                 flatness_control=dict(foil['width_model']['flatness_control'], horizon_s=600.0),
                 coil_thermal=along['width_model']['coil_thermal'],
                 coil_winding={'radial_law': {'kind': 'ratio_of_hoop_modulus', 'ratio': 100},
                               'layers': 40, 'provenance': 'test',
                               'ironing_roll': {'load_per_width_n_m': 500.0, 'diameter_m': 0.2,
                                                'traction_coefficient': 0.1}})
    return c


class Beside(unittest.TestCase):
    """The sentence "It changes nothing in the shortlist." against the engine: one case run
    without and with the entries of every group whose card says it. It holds the whole
    ``hypotheses`` list (order, scores, standings, evidence texts) equal for this one case and these
    entries; it does not prove it for every value of them."""

    def test_the_entries_of_these_cards_change_no_cause(self):
        without, with_ = (bd.diagnose(beside_case(e)) for e in (False, True))
        cards = [{c['id'] for c in bpl.plain_summary(r)['addon_cards']} for r in (without, with_)]
        self.assertEqual(bpl.CARDS_BESIDE_THE_SHORTLIST & cards[0], set())
        self.assertLessEqual(bpl.CARDS_BESIDE_THE_SHORTLIST, cards[1])    # each one was tried
        self.assertEqual(without['hypotheses'], with_['hypotheses'])
        self.assertEqual(without['leading_hypotheses'], with_['leading_hypotheses'])


class Units(unittest.TestCase):
    def test_the_same_numbers_in_the_units_asked(self):
        for text, want in (
                ('at 10 m/s (600 m/min), 90 % left', 'at 600 m/min, 90 % left'),
                ('refused at 0.3, 1 and 2 m/s.', 'refused at 18, 60 and 120 m/min.'),
                ('roll force 1.84 MN over 2310 kN/mm', 'roll force 1840 kN over 2310 kN/mm'),
                ('the unwind tension would rise by 0.431 kN', 'the unwind tension would rise by '
                                                              '431 N'),
                ('the unwind reel, 303 kN per chock', 'the unwind reel, 303 kN per chock'),
                ('torque per work roll 541 N m to 661 N m', 'torque per work roll 0.541 to 0.661 '
                                                            'kN·m'),
                ('brakes with 468 N m', 'brakes with 468 N·m'),
                ('ramps at 0.5 m/s²', 'ramps at 0.5 m/s²'),
                ('e-folding speed 0.736 to 1.98 m/s', 'e-folding speed 0.736 to 1.98 m/s')):
            with self.subTest(text=text):
                self.assertEqual(bpl.entered_units(text), want)

    def test_the_typed_values_keep_their_units(self):
        r = fixtures.committed('along-coil-demo')
        v = bpl.along_coil_view(r)
        typed = json.dumps([[b.get('table', {}).get('items') for b in ln['blocks']]
                            for p in v['passes'] for ln in p['lines'] if ln['blocks']])
        self.assertIn('"m/s"', typed)


class Folds(unittest.TestCase):
    def test_no_word_is_lost_in_a_cut(self):
        text = ('One two three (a; b, c) four; five six seven eight: nine ten eleven, twelve '
                'thirteen fourteen fifteen (sixteen seventeen). Short one.')
        for limit in (3, 5, 8, 45):
            with self.subTest(limit=limit):
                self.assertEqual(' '.join(bpl.fold_items(text, limit)), text)
        self.assertEqual(bpl.fold_items(text), [text])
        self.assertEqual(bpl.fold_items(''), [])

    def test_the_page_draws_the_short_lines_and_their_folds(self):
        for key in ('card.basis', 'gv.direction_more', 'l.text_lines', 'v.ends_short',
                    'b.roughness_first', 'v.bound_lines', 'v.doubled_lines', 'v.more_fold',
                    'fv.computed_line', 'r.short || r.sentence', 'p.short || p.text'):
            with self.subTest(key=key):
                self.assertIn(key, assets.APP_JS)


if __name__ == '__main__':
    unittest.main()
