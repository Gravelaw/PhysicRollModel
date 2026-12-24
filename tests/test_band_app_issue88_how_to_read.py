"""Issue 88, family 4: the "how to read" texts of the results, held to their word budget.

The text that is always visible has at most 25 words and says how to read what stands in front of
the reader. Where that cannot name every mark, the fold directly under it ("How to read this")
lists them all, one fact per line. Pinned over the eleven worked examples, the made set-up results
and one run per rule-based kind; the texts written in the page's own script are read from it. The
drawn page is measured in ``tests_browser/test_how_to_read.py``. Software verification of the
interface only.
"""
import re
import unittest

from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from tests.test_band_app_issue88_first_screen import results
from tests_browser import fixtures

MADE = (*fixtures.THIN_DEMOS, *fixtures.BETWEEN_DEMOS, *fixtures.HEADER_FEED_DEMOS)
HOW_WORDS, POINT_WORDS = 25, 45
BAD = re.compile(r'\b(?:verdict|rejected)\b|\b[a-z]+_[a-z_]+\b|\b[A-Z]+_[A-Z_]+\b|—|→', re.I)
# the paragraphs of before (commit 70c9ab0) that a short text and a fold stand for now
BEFORE = {
    'setup': ('Each line compares one model value of the pass with one limit. The bar is the '
              'margin as a share of the limit: to the right of the middle line the room left, to '
              'the left how far the value is past it (a "›" marks more than the whole limit). Two '
              'estimates are drawn together as one bar from the one to the other. Hover, tap or '
              'tab to a bar for the value, the limit and where it comes from.'),
    'moves': ('For each margin at risk, the settings that move it most, each for the smaller step '
              'of the run with the other settings held. The arrow and the bar say what raising '
              'the setting by that step does: up and to the right more room to the limit, down '
              'and to the left less; bars compare the settings of one margin.'),
    'windows': ('One setting at a time, the others held. The grey track is the range searched, '
                'the black tick the setting now. Solid to where a margin is used up (end mark), '
                'solid to the end of the range when none is used up there, light where it is used '
                'up by an amount not known; nothing is drawn where there is no window.'),
    'timeline': ('The exit strip speed against the time from the start of threading. Points are '
                 'the phase boundaries of the table; between them the speed is a straight line '
                 '(constant acceleration). Start and End show the start and the end magnified, '
                 'each with its own time axis; on paper they are printed under the whole coil.'),
    'crown': ('One line per estimate of the roll model: the bending that keeps the strip flat, at '
              'each time the roll stack was re-solved. The dashed line is the end of the bender '
              'range you entered, where it is in sight; the small panel below is the roll crown. '
              'Each friction end has its own chart; an end that is not formed is named, not '
              'drawn.'),
    'tail': ('The exit gauge change at a held screw position as the entry tension falls from its '
             'run value (right) to zero (left), one line per gauge response; dotted: the gauge '
             'budget\'s linear estimate; the dashed line: the product\'s thickness tolerance.'),
    'states': ('Rows: the settings and values that recur from state to state; columns: the states '
               'of the coil, threading to the heel. A grey cell: the tool has no model of it (the '
               'reason is in its tooltip). "Not applicable": the setting does not belong to that '
               'state; a blank cell: the record gives no value of it there. Where you entered '
               'your recipe values, yours stand beside the tool\'s with a mark: inside or outside '
               'the window the tool computes, or set beside its value with no window. A '
               'comparison, not a verdict.')}
POINTS = {'setup': bpl.SETUP_HOW_POINTS, 'moves': bpl.MOVES_HOW_POINTS,
          'windows': bpl.WINDOWS_HOW_POINTS, 'states': bpl.RECIPE_STATES_POINTS,
          **bpl.AC_CHART_POINTS}


def words(text):
    return len([w for w in text.split() if re.search(r'[A-Za-z0-9]', w)])


def bare(text):
    return {w.strip('".,:;()\'') for w in text.lower().split()} - {''}


def how_texts(obj, at=''):
    """(path, text, points or None) of every "how to read" text of a summary."""
    if isinstance(obj, list):
        for i, x in enumerate(obj):
            yield from how_texts(x, f'{at}[{i}]')
    elif isinstance(obj, dict):
        for k, x in obj.items():
            if k.endswith('how_to_read'):
                pts = obj.get(k + '_points')
                for sub in (x if isinstance(x, dict) else {None: x}):
                    yield (f'{at}.{k}.{sub}', x if sub is None else x[sub],
                           pts if sub is None or pts is None else pts[sub])
            elif not k.endswith('how_to_read_points'):
                yield from how_texts(x, f'{at}.{k}')


def page_texts():
    """The "how to read" texts written in the script of the result pages, each branch of a
    condition on its own; a part the script fills in counts as one word."""
    js = assets.APP_JS
    js = js[js.index('function renderRunning('):]
    out = []
    for m in re.finditer(r'<p class="howto">(.*?)</p>|howTo\(\'([^\']+)\'', js):
        text = m.group(1) or m.group(2)
        for pick in (1, 2):
            t = re.sub(r"' \+ \([^?]*\? '([^']*)' : '([^']*)'\) \+ '",
                       lambda c, pick=pick: c.group(pick), text)
            out.append(re.sub(r"' \+ .*? \+ '", 'X', t))
    return out


class HowToRead(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.sums = {n: bpl.plain_summary(r) for n, (r, _) in results().items()}
        cls.sums.update({n: bpl.setup_summary(fixtures.committed(n)) for n in MADE})

    def test_every_text_keeps_the_budget(self):
        self.assertEqual(bpl.HOW_WORDS, HOW_WORDS)
        seen = {}
        for name, s in self.sums.items():
            for at, text, points in how_texts(s):
                seen.setdefault(re.sub(r'\[\d+\]', '[]', at), set()).add(bool(points))
                with self.subTest(result=name, at=at, text=text):
                    self.assertLessEqual(words(text), HOW_WORDS)
                    self.assertGreater(words(text), 3)
                    self.assertIsNone(BAD.search(text))
        # the seven texts that have a fold, and no other
        self.assertEqual({k for k, v in seen.items() if v == {True}}, {
            '.setup_view.how_to_read.None', '.setup_sensitivity_view.moves_how_to_read.None',
            '.setup_sensitivity_view.windows_how_to_read.None',
            '.along_coil_view.recipe_states.how_to_read.None',
            *(f'.along_coil_view.how_to_read.{k}' for k in ('timeline', 'crown', 'tail'))})
        self.assertGreater(len(seen), 10)

    def test_the_texts_of_the_page_itself(self):
        texts = page_texts()
        self.assertGreater(len(texts), 20)
        for t in texts:
            if t.startswith('A flatness roll, a gauge, a scan'):
                continue                    # step 3 of the questions, not a result
            with self.subTest(text=t):
                self.assertLessEqual(words(t), HOW_WORDS)
                self.assertIsNone(BAD.search(t))
        self.assertLessEqual(words(bpl.MILL_VIEW_WORDS['values_how']), HOW_WORDS)

    def test_the_points_say_all_that_the_paragraph_said(self):
        self.assertEqual(set(BEFORE), set(POINTS))
        # "verdict" is not said to the reader (rule 9); the joins of the old sentences
        joins = {'verdict', 'when', 'and', 'it', 'none', 'with'}
        for k, points in POINTS.items():
            with self.subTest(text=k):
                self.assertGreater(len(points), 3)
                self.assertEqual(bare(bpl.mill_words(BEFORE[k])) - bare(' '.join(points)) - joins, set())
                for p in points:
                    self.assertLessEqual(words(p), POINT_WORDS)
                    self.assertIsNone(BAD.search(p), p)

    def test_the_page_draws_the_fold_under_the_text(self):
        js = assets.APP_JS
        for call in ('howTo(v.how_to_read, v.how_to_read_points,',
                     'howTo(sv.moves_how_to_read, sv.moves_how_to_read_points,',
                     'howTo(sv.windows_how_to_read, sv.windows_how_to_read_points,',
                     *(f'howTo(v.how_to_read.{k}, (v.how_to_read_points || {{}}).{k},'
                       for k in ('timeline', 'crown', 'tail')),
                     'howTo(v.how_to_read, pts && pts.concat(v.ends_key || []),'):
            self.assertIn(call, js)

    def test_the_caveat_of_the_rows_has_its_own_line(self):
        self.assertNotIn('screening model', bpl.SETUP_HOW_TO_READ)
        self.assertIn('<p class="small soft rowscav">\' + esc(v.rows_caveat)', assets.APP_JS)


if __name__ == '__main__':
    unittest.main()
