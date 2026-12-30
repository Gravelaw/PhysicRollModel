"""Issue 88, family 7: "What moves it" and "How far each setting can go", held to their word budget.

A statement's first line has at most 18 words: the setting, its step in the unit it is entered in,
what it does to which margin and the side of the limit that leaves it on; its conditions are in its
fold. A caveat of the card stands once at its head, in at most two lines. No visible sentence has
over 30 words and none over 45 in a fold. A friction end has one name, a unit one spelling, and a
move of the last pass's exit gauge says that it changes the product gauge. Pinned over the five
set-up worked examples, the made set-up results and variants of the one that holds the block; the
engine's own run with a third friction end is checked in ``tests/test_speed_law.py``. That no
sentence was lost is ``tests_browser/test_nothing_lost.py``. Software verification only.
"""
import copy
import re
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_report as brep
from physicroll import reject_register as rr
from physicroll import setup_sensitivity as ss
from tests import before_a12
from tests_browser import fixtures

SETUPS = tuple(n for n, (_, way) in fixtures.DEMOS.items() if way == 'setup')
MADE = (*fixtures.THIN_DEMOS, *fixtures.BETWEEN_DEMOS, *fixtures.HEADER_FEED_DEMOS)
LINE, TAG, CAVEATS, VISIBLE, FOLD = 18, 8, 2, 30, 45
CODE = re.compile(r'\bverdict\b|\brejected\b|\b[a-z]+_[a-z_]+\b|\b[A-Z]+_[A-Z_]+\b|—|->', re.I)
# a speed in m/s, a reel or roll force in the engine's unit, a second spelling of a unit
OTHER_UNITS = re.compile(r'\d m/s(?![²2/\w])|\d MN\b|\d k?N m\b|W/m2K|W/m²K|per m/s(?![²2/\w])')
OTHER_ENDS = ('friction does not change with speed', 'friction changes as', 'load-sharing law')


def words(text):
    return len([w for w in text.split() if re.search(r'[A-Za-z0-9]', w)])


def longest(texts):
    return max(((words(s), s) for t in texts if t for s in re.split(r'(?<=[.!?]) ', t)),
               default=(0, ''))


def moves(v):
    return [(m, x) for g in v['moves'] for m in g['items'] for x in m['moved_by']]


def lines(v):
    """(first line, its tags) of every statement of the card."""
    return ([(x['short']['line'], x['short']['tags']) for _, x in moves(v)]
            + [(s['line'], s['tags']) for st in v['statements'] for a in st['already_outside']
               for s in a['short']])


def heads(v):
    """The caveat lines at the head of each of the two cards."""
    ends = [f'{st["friction_ends_heading"]} {st["friction_ends_short"]}'
            for st in v['statements'][:1] if st['friction_ends_short']]
    return [[v['moves_caveat'], *ends],
            [v['windows_caveat'] + ' ' + v['windows_ends'] + ' the friction ends above.']]


def visible(v):
    out = [t for h in heads(v) for t in h] + [t for t, _ in lines(v)]
    out += [s['first'] for st in v['statements'] for a in st['already_outside'] for s in a['short']]
    out += [v['moves_how_to_read'], v['windows_how_to_read']]
    for p in v['windows']:
        for s in p['settings']:
            out += [s['words'], s.get('now'), s.get('qualifier'), s.get('range_from'),
                    s['not_available']]
            for r in s['rows']:
                out += [r['end_words'], *((r['bar'] or {}).get(k) for k in (
                    'value_words', 'low_words', 'high_words'))]
                out += [t for d in r['directions'] for t in (d['status_words'], d['amount'],
                                                             d['ends_it'])]
    return [t for t in out if t]


def folds(v):
    out = [v['intro'], *v['moves_how_to_read_points'], *v['windows_how_to_read_points'],
           *v['speed_terms'], *v['limitations'], *(x['meaning'] for x in v['window_legend'])]
    for st in v['statements']:
        out += st['friction_ends_lines'] + [t for a in st['already_outside'] for t in a['fold']]
    out += [t for _, x in moves(v) for t in x['fold']]
    out += [t for g in v['moves'] for m in g['items'] for a in m['apart_lists']
            for t in [a['title'], *a['items']]]
    return out + [t for p in v['windows'] for ls in p['sentence_lines'] for t in ls]


def check_card(test, r):
    """Every rule of the budget on the card of the set-up result ``r``."""
    v = bpl.setup_sensitivity_view(r)
    test.assertTrue(v['available'])
    for line, tags in lines(v):
        test.assertLessEqual(words(line), LINE, line)
        for t in tags:
            test.assertLessEqual(words(t), TAG, t)
    for h in heads(v):
        test.assertLessEqual(len(h), CAVEATS)
    for texts, limit in ((visible(v), VISIBLE), (folds(v), FOLD)):
        n, text = longest(texts)
        test.assertLessEqual(n, limit, text)
        for t in texts:
            test.assertNotRegex(t, CODE)
            if 'e-folding' not in t:                     # a law of friction, asked in m/s
                test.assertNotRegex(t, OTHER_UNITS)
            for w in OTHER_ENDS:
                test.assertNotIn(w, t)
    test.assertEqual(v['end_words'], brep.SC_END_WORDS)
    sv = r['setup_check']['sensitivity']
    last = {p['label'] for p in sv['passes'] if not p.get('next_label')}
    for (m, x), raw in zip(moves(v), [x for g in ('entered_or_published', 'computed_by_the_tool')
                                      for k in sv['moves'] if k['group'] == g
                                      for x in k['moved_most_by']]):
        test.assertEqual(x['id'], raw['setting'])               # the engine's moves, in its order
        test.assertIn(x['short']['setting'], x['short']['line'])
        test.assertIn(x['short']['margin_name'], x['short']['line'])
        if raw.get('end'):                    # which friction end: in the fold, marked on the line
            test.assertIn(bpl.END_TAGS[raw['end']], x['short']['tags'])
            test.assertTrue(any(brep.SC_END_WORDS[raw['end']] in t for t in x['fold']), x['fold'])
        if raw.get('estimate'):
            test.assertTrue(any(t.startswith('Estimate: ') for t in x['fold']))
        if x['id'] == 'reduction':
            test.assertIn(bpl.CHANGES_PRODUCT if any(
                bpl.pass_id(lab) == m['pass_id'] for lab in last) else bpl.CHANGES_NEXT,
                x['short']['tags'])
    for st, raw in zip(v['statements'], sv['pass_statements']):
        for a, o in zip(st['already_outside'], raw['already_outside']):
            for s, b in zip(a['short'], o['brought_back_by']):
                test.assertEqual(b['setting'] == 'reduction',
                                 any(t.startswith('changes the ') for t in s['tags']))
                test.assertIn('not checked', s['tags'])
                test.assertEqual(bool(b['ended_first_by']), bool(s['first']))
    for p in v['windows']:
        for s in p['settings']:
            if 'tag' in s:
                test.assertEqual(s['tag'], bpl.SETTING_TAGS.get(s['id'], s['tag']))
                test.assertEqual(s['id'] == 'reduction' or s['id'] in bpl.SETTING_TAGS,
                                 bool(s['tag']))
            for d in (d for q in s['rows'] for d in q['directions']):
                line = f'{d["dir"]} {d["status_words"]} {d["amount"]}'       # a window's first line
                test.assertLessEqual(words(line), LINE, line)
    return v


def demo():
    # the page's words on the demo's result before SPEC29 A12, whose numbers are pinned here
    return dict(before_a12.result('setup-check-demo'), path='setup')


class Budget(unittest.TestCase):
    def test_every_set_up_result_with_the_block(self):
        seen = [n for n in (*SETUPS, *MADE)
                if bpl.setup_sensitivity_view(fixtures.committed(n))['available']]
        self.assertEqual(seen, ['setup-check-demo'])     # the others were run without the block
        for n in seen:
            check_card(self, fixtures.committed(n))

    def test_every_setting_and_every_margin(self):
        """The worst names: each setting of the engine's list against each class of the register
        with a margin, in the unit of that margin."""
        s = {p.name: {'name': p.name, 'words': p.words, 'unit': p.unit, 'steps_si': [
            {'Pa': 8.4e5, 'm/s': 0.2, 'W/m2K': 68.0, 'm': 3.6e-7}.get(p.unit, p.steps[0])]}
            for p in ss.SETTINGS}
        n = 0
        for c in rr.CLASSES:
            unit = {'mill_torque': 'N m', 'mill_force': 'N', 'mill_power': 'W', 'mill_speed': 'm/s',
                    'fire': 'K difference', 'bending_range': 'N per chock',
                    'roll_kiss': 'N per chock', 'reel_tension_entry': 'N', 'reel_tension_exit': 'N'
                    }.get(c.id, 'points')
            if c.id not in {x['class_id'] for p in demo()['setup_check']['passes']
                            for x in p['rows']}:
                continue
            for name, ent in s.items():
                cell = {'quantity': 'margin', 'pass_label': 'P', 'of_pass': 'P', 'class_id': c.id,
                        'setting': name, 'base_value': -1.0, 'change_per_step': [0.0123]}
                m = {'label': 'P', 'class_id': c.id, 'plain_name': c.plain_name}
                x = {'setting': name, 'change_per_step': 0.0123, 'status': 'LINEAR'}
                got = bpl._move_short({'cells': [cell]}, m, x, ent, {}, unit)
                with self.subTest(setting=name, margin=c.id):
                    self.assertLessEqual(words(got['line']), LINE, got['line'])
                    self.assertNotRegex(got['line'], OTHER_UNITS)
                    n += 1
        self.assertGreater(n, 200)


class Meaning(unittest.TestCase):
    def test_the_side_of_the_limit_is_the_margin_and_its_change(self):
        def side(*bc):
            return bpl._side_after([{'status': 'LINEAR', 'base_value': b, 'change_per_step': [c]}
                                    for b, c in bc])
        self.assertEqual(side((-2.0, 1.0)), 'still outside')
        self.assertEqual(side((-2.0, 3.0)), 'now inside')
        self.assertEqual(side((2.0, -1.0)), 'still inside')
        self.assertEqual(side((2.0, -3.0)), 'now outside')
        self.assertEqual(side((-2.0, 3.0), (-9.0, 3.0)), 'depends on the estimate')
        self.assertEqual(side((2.0, None)), '')                  # nothing is made up
        self.assertEqual(side(), '')

    def test_a_move_of_the_exit_gauge_names_what_it_changes(self):
        v = bpl.setup_sensitivity_view(demo())
        (a, _) = v['statements'][0]['already_outside']
        self.assertEqual(a['short'][0]['line'], 'Lowering the exit gauge by 5.31 µm brings '
                         'thickness inside its limit for one of two estimates.')
        self.assertEqual(a['short'][0]['tags'], ['changes the product gauge', 'not checked'])
        self.assertEqual(a['short'][0]['first'],
                         'Before that it uses up the room for bending, after 1.58 µm.')
        r = demo()                             # a pass before the last: the next pass's entry gauge
        for p in r['setup_check']['sensitivity']['passes']:
            p['next_label'] = 'another pass'
        v = check_card(self, r)
        self.assertEqual({t for _, x in moves(v) if x['id'] == 'reduction'
                          for t in x['short']['tags']}, {'changes the gauge into the next pass'})

    def test_a_margin_no_setting_brings_back(self):
        a = bpl.setup_sensitivity_view(demo())['statements'][0]['already_outside'][1]
        self.assertEqual([s['line'] for s in a['short']], [
            'No single setting brings rewind reel tension inside its limit within the range '
            'searched.'])

    def test_not_linear_is_said_on_the_line(self):
        r = demo()
        r['setup_check']['sensitivity']['moves'][0]['moved_most_by'][1]['status'] = 'NONLINEAR'
        self.assertIn('not linear', moves(bpl.setup_sensitivity_view(r))[1][1]['short']['tags'])

    def test_not_established_has_one_meaning(self):
        r = demo()
        sv = r['setup_check']['sensitivity']
        for w, st in zip(sv['windows'], ('CHECK_STATE_LOST_A_ROW', 'NOT_ESTABLISHED')):
            w['window_status'] = st
        v = check_card(self, r)
        names = [x['words'] for x in v['window_legend']]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), len(brep.SC_WINDOW))
        got = {d['status']: (d['status_words'], d['amount']) for p in v['windows']
               for s in p['settings'] for q in s['rows'] for d in q['directions']}
        self.assertEqual(got['CHECK_STATE_LOST_A_ROW'],
                         ('a limit drops out', 'how far is not known'))
        self.assertEqual(got['NOT_ESTABLISHED'], ('not established', ''))

    def test_the_settings_that_do_not_move_a_margin_are_the_engines(self):
        r = demo()
        v, sv = bpl.setup_sensitivity_view(r), r['setup_check']['sensitivity']
        said = {s['name']: s['words'] for p in sv['passes'] for s in p['settings']}
        raw = {m['class_id']: [[said[k] for k in m[q]] for q in (
            'not_linked_in_the_model', 'no_effect_at_this_point') if m[q]] for m in sv['moves']}
        for g in v['moves']:
            for m in g['items']:
                self.assertEqual([a['items'] for a in m['apart_lists']], raw[m['id']])

    def test_no_number_changed(self):
        """The typed values of the moves and the windows are the block's own, in its units."""
        r = demo()
        before = copy.deepcopy(r)
        v = bpl.setup_sensitivity_view(r)
        self.assertEqual(r, before)
        speed = next(s for s in v['windows'][0]['settings'] if s['id'] == 'exit_speed')
        self.assertEqual((speed['now'], speed['num']['value'], speed['num']['unit']),
                         ('600 m/min', 10.0, 'm/s'))
        spray = next(s for s in v['windows'][0]['settings'] if s['id'] == 'spray_level')
        self.assertEqual((spray['now'], spray['num']['unit']), ('3400 W/(m²·K)', 'W/m2K'))

    def test_the_friction_reads_as_on_the_rest_of_the_page(self):
        s = bpl.setup_summary(demo(), case=demo()['inputs'])
        box = ' '.join(s['setup_sensitivity_view']['statements'][0]['friction_ends_lines'])
        self.assertIn('is your value 0.0300;', box)
        self.assertIn('0.0300', s['setup_view']['friction_line'])


class Page(unittest.TestCase):
    def test_the_page_draws_the_short_forms_and_still_an_older_summary(self):
        js = assets.APP_JS
        for t in ('st.friction_ends_short', 'st.friction_ends_lines', 'sv.moves_caveat',
                  'sv.windows_caveat', 'sv.windows_ends', 'x.fold', 'a.fold', 'm.apart_lists',
                  'p.sentence_lines', 's.tag', 's.first',
                  # a summary stored before revision 14 has none of them
                  'esc(sv.intro)', 'esc(a.how)', 'esc(x.note)', "m.apart.join('; ')"):
            self.assertIn(t, js)


if __name__ == '__main__':
    unittest.main()
