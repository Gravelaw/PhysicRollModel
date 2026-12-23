"""Issue 88: nothing a user could read on a result before the shorter first screen is lost.

``tests/fixtures/page_text/before-b207915.json.gz`` holds every sentence readable on the result
pages of the eleven worked examples and of one run per rule-based kind, every fold open, as the
app drew them at commit b207915 (before the first screen was shortened). Each must still be on
the page with every fold open, or be named in ``REPEATS`` with the text that still says it.

It is a browser test because the page's text is formed in the page: the adapter's summary holds
the parts, but the joins, the units, the counts and what a fold holds are written by the page's
script, so a test on the summary would not see a part the page stopped drawing.

Made from an untouched checkout of the commit, this file copied into its ``tests_browser``:
``BAND_PAGE_TEXT_WRITE=<file> python -m unittest tests_browser.test_nothing_lost``. A later
change that rewords a sentence on purpose adds it to ``REPEATS``; the fixture is not remade.
"""
import gzip
import json
import os
from pathlib import Path
import re
import unittest

from physicroll import band_diagnosis as bd
from tests_browser import fixtures
from tests_browser.base import BrowserCase

FIXTURE = (Path(__file__).resolve().parents[1] / 'tests' / 'fixtures' / 'page_text'
           / 'before-b207915.json.gz')
# issue 88, family 2 (the rows): the results of the new kind and of the looks of issue 101, read
# before the rows were shortened (``fixtures.fault_runs``)
FIXTURE_ROWS = FIXTURE.with_name('before-3f65a2d.json.gz')
WRITE = os.environ.get('BAND_PAGE_TEXT_WRITE')
# one run per rule-based kind: the kind and the answers given (question, value of the choice)
KIND_RUNS = {
    'holes': [('particle_at_hole', 'true'), ('holes_larger', 'false'),
              ('gone_after_wr_change', 'false')],
    'edge': [('edge_fault_type', '"burr"'), ('burr_same_face', 'true'), ('edge_sides', '"one"')],
    'coil': [('coil_look', '"soft_loose"'), ('worse_at_higher_speed', 'true')],
    'thickness': [('thickness_pattern', '"regular"'), ('repeat_changes', 'false')],
    'scratch': [('scratch_look', '"short_dashes"'), ('mirror_image', 'true')],
    'spots': [('spot_look', '"black_spots"'), ('wiper_cleaning', 'true')],
    'wrinkle': [('fold_direction', '"at_angle"'), ('fold_ironed', 'true')],
    'matt_side': [('matt_look', '"two_gloss"'), ('follows_oil_applicator', 'true')],
    'after_anneal': [('anneal_look', '"stuck_laps"'), ('anneal_place', '"in_lane"')],
}
# what depends on the run and not on the result: its time and its place in the list
RUN_DEPENDENT = re.compile(r'\(\d+ s\)|\b\d\d:\d\d\b|\b20\d\d-\d\d-\d\d\b'
                           # the offer of "What moves it" is timed from how long this run took
                           r'|\broughly \d+ (?:s\b|to \d)|\bjust took \d')
# {sentence no longer drawn: the text on the same page that still says it}
REPEATS = {
    # the title of the marks, a heading now
    'Closest to an entered or published limit, per checked pass:':
        'Closest entered or published limit, per checked pass',
    # said behind every pass, now once under the marks (and in each pass's own table)
    'friction 0.0300, as entered': 'Friction on every checked pass: 0.0300, as entered.',
    # issue 101: thickness and spots have computed lines beside their rules now
    'Published rules, no model;': 'Published rules; the computed lines decide nothing.',
    'nothing compared with plant data.': 'Nothing compared with plant data.',
    'it runs no model.': 'no model decides which cause fits.',
    # issue 101: one more look, and one more pattern, speak against these causes
    'the catalogue defines it as a dark film, so a white stain speaks against it.':
        'so a white stain or bright spots speak against it.',
    'That another pattern (head and tail, slow drift) speaks against it is our reading:':
        'That another pattern (head and tail, slow drift, irregular) speaks against it is our '
        'reading:',
    # issue 88, family 3: a set-up row's tags stand on its line, its full words in its fold
    'outside the limit for each estimate Thickness against the tolerance closest on '
    'this pass':
        'outside the limit for each estimate Thickness against the tolerance',
    'outside the limit for each estimate Thickness against the tolerance closest on '
    'this pass rests on the flow stress':
        'outside the limit for each estimate Thickness against the tolerance',
    "within the limit Drive power against the mill's maximum rests on the flow stress":
        "within the limit Drive power against the mill's maximum",
    "within the limit Roll and strip speed against the mill's maximum rests on the "
    'flow stress':
        "within the limit Roll and strip speed against the mill's maximum",
    'depends on the friction within the range your force allows Bending for a flat '
    'strip against the bending range rests on the flow stress':
        'depends on the friction within the range your force allows Bending for a '
        'flat strip against the bending range',
    'outside the limit for each estimate Work rolls touching outside the strip rests '
    'on the flow stress':
        'outside the limit for each estimate Work rolls touching outside the strip',
    'no published limit or no model':
        'no limit that applies, or no model',
    # issue 88, family 8: a run whose values a person entered is not called synthetic
    'The inputs are synthetic or typical values, not your mill\'s measured values.':
        'The mill values are typical or example values, or are not marked as your own mill\'s.',
}
# Not lost: these said that three rows are within, close to or outside a limit that does not apply
# to them. The owner decided on 2026-12-22 that they are not compared; what the page says instead.
NOT_COMPARED = {
    'outside S3 Herringbone (pass reduction against the published bands):':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'outside 260 → 133 µm (proposed) Herringbone (pass reduction against the '
    'published bands):':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'outside 133 → 68.4 µm (proposed) Herringbone (pass reduction against the '
    'published bands):':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'outside 68.4 → 35.1 µm (proposed) Herringbone (pass reduction against the '
    'published bands):':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'outside by 1.18 percentage points (2.94 % of the limit)':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'outside by 8.71 percentage points (21.8 % of the limit)':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'Outside the limit by 8.71 percentage points, 21.8 % of the limit.':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'at the limit, which counts as within it Herringbone (pass reduction against the '
    'published bands)':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'outside the limit Herringbone (pass reduction against the published bands)':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'none:':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'at the limit':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    'At the limit, which counts as within it.':
        'no comparison: the band is for hard Al-Mg alloys Herringbone (pass reduction'
        ' against the published bands)',
    '40 % against at most 40 % published':
        '40 % beside band 40 to 45 %',
    '48.7 % against at most 40 % published':
        '48.7 % beside band 40 to 45 %',
    'limit at most 40 %, published:':
        'the published onset band, 40 to 45 % reduction, is for hard Al-Mg alloys',
    'the published onset band of 0.40 to 0.45 reduction.':
        'the published onset band, 40 to 45 % reduction, is for hard Al-Mg alloys',
    "within the limit Skidding (forward slip against the screen's threshold)":
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    "within the limit Skidding (forward slip against the screen's threshold) rests on"
    ' the flow stress':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'within the limit:':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'room 30.3 percentage points':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    '30.3 percentage points.':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'room 42.7 percentage points':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    '42.7 percentage points.':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'room 28.3 to 33.8 percentage points':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'at 0.0283, within the limit, 28.3 percentage points of room;':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'at 0.0334, within the limit, 33.8 percentage points of room.':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'limit at least 0.5 %, a threshold the tool sets, not published or checked.':
        'The threshold is at least 0.5 %, a threshold the tool sets, not published or'
        ' checked.',
    '30.8 %;':
        'gives a forward slip of 30.8 %',
    '43.2 %;':
        'gives a forward slip of 43.2 %',
    'within the limit, less than 10 % of the limit left Strength and elongation':
        'no comparison: enter the tensile strength Strength and elongation',
    'room 5 MPa (2.86 % of the limit)':
        'no comparison: enter the tensile strength Strength and elongation',
    '5 MPa, 2.86 % of the limit.':
        'no comparison: enter the tensile strength Strength and elongation',
    'limit at least 175 MPa, published:':
        'the minimum is 175 MPa, published:',
    'A check of the entered value, not a computed strength.':
        'The flow stress is not a tensile strength.',
    'lowering the exit gauge of the pass by about 5.31 µm (29.5 %) (with the work '
    'rolls touching outside the strip) brings it back (linear estimate, not checked),'
    ' but the same move first uses up herringbone (pass reduction against the '
    'published bands).':
        'but the same move first uses up bending for a flat strip against the bending'
        ' range',
    'at the limit, which counts as within it Herringbone (pass reduction against the '
    'published bands) on F2 none:':
        'Unwind reel tension against its range on F2',
    'more room, 1.2 percentage points':
        'Unwind reel tension against its range on F2',
    'the exit speed, the entry tension, the exit tension, the oil inlet temperature, '
    'the work-roll bending, an added parabolic work-roll camber (on radius), the '
    "spray level (as its heat-transfer coefficient, which the header's flow exponent "
    'links to the flow), the coolant temperature, the work-roll radius (regrind), the'
    ' work-roll roughness, the strip temperature at the entry coil.':
        'Unwind reel tension against its range on F2',
    '↓ down ends here (checked) none:':
        'lowered by about 1.58 µm (8.75 %)',
    'a margin is at its limit':
        'lowered by about 1.58 µm (8.75 %)',
    'it cannot fall without using up herringbone (pass reduction against the '
    'published bands), which is at its limit at the operating point.':
        'lowered by about 1.58 µm (8.75 %)',
    'Beside it, against a limit the tool computes itself:':
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    'raising it by about 6.59 µm (36.6 %) uses up skidding (forward slip against the '
    "screen's threshold) (linear estimate).":
        'not assessed: the model overstates the forward slip Skidding (forward slip '
        "against the screen's threshold)",
    '30.8 % against at least 0.5 % threshold set by the tool':
        'gives a forward slip of 30.8 %',
    '34.3 % against at least 0.5 % threshold set by the tool':
        'gives a forward slip of 34.3 %',
    '43.2 % against at least 0.5 % threshold set by the tool':
        'gives a forward slip of 43.2 %',
    '180 MPa against at least 175 MPa published':
        '180 MPa beside at least 175 MPa published',
}
REPEATS.update(NOT_COMPARED)
# issue 88, family 4: a "how to read" paragraph is a short text now, its marks are the lines of the
# fold under it
HOW_TO_READ = {
    'The bar is the margin as a share of the limit:':
        'The bar is the margin as a share of the limit.',
    'to the right of the middle line the room left, to the left how far the value is past it '
    '(a "›" marks more than the whole limit).':
        'A "‹" or "›" at the end of a bar marks more than the whole limit.',
    'For each margin at risk, the settings that move it most, each for the smaller step of the run '
    'with the other settings held.':
        'Each setting is moved by the smaller step of the run, with the other settings held.',
    'The arrow and the bar say what raising the setting by that step does:':
        'The arrow and the bar say what raising the setting by that step does.',
    'up and to the right more room to the limit, down and to the left less;':
        'Up and to the right: more room to the limit. Down and to the left: less.',
    'bars compare the settings of one margin.': 'Bars compare the settings of one margin.',
    'Solid to where a margin is used up (end mark), solid to the end of the range when none is '
    'used up there, light where it is used up by an amount not known;':
        'Light: a margin is used up by an amount not known.',
    'nothing is drawn where there is no window.': 'Nothing is drawn where there is no window.',
    'The exit strip speed against the time from the start of threading.':
        'The line is the exit strip speed against the time from the start of threading.',
    'Points are the phase boundaries of the table;':
        'Points are the phase boundaries of the table.',
    'between them the speed is a straight line (constant acceleration).':
        'Between them the speed is a straight line (constant acceleration).',
    'Start and End show the start and the end magnified, each with its own time axis;':
        'Start and End show the start and the end magnified, each with its own time axis.',
    'on paper they are printed under the whole coil.':
        'On paper they are printed under the whole coil.',
    'The dashed line is the end of the bender range you entered, where it is in sight;':
        'The dashed line is the end of the bender range you entered, where it is in sight.',
    'the small panel below is the roll crown.': 'The small panel below is the roll crown.',
    'Each friction end has its own chart;': 'Each friction end has its own chart.',
    'an end that is not formed is named, not drawn.':
        'An end that is not formed is named, not drawn.',
    'The exit gauge change at a held screw position as the entry tension falls from its run value '
    '(right) to zero (left), one line per gauge response;':
        'The line is the exit gauge change at a held screw position as the entry tension falls '
        'from its run value (right) to zero (left).',
    "the gauge budget's linear estimate;": "Dotted: the gauge budget's linear estimate.",
    'the dashed line:': "Dashed: the product's thickness tolerance.",
    'the settings and values that recur from state to state;':
        'the settings and values that recur from state to state.',
    'columns:': 'Columns: the states of the coil, threading to the heel.',
    'the tool has no model of it (the reason is in its tooltip).':
        'the tool has no model of it. The reason is in its tooltip.',
    'the setting does not belong to that state;': 'the setting does not belong to that state.',
    'a blank cell:': 'A blank cell: the record gives no value of it there.',
    'A comparison, not a verdict.': 'This is a comparison, not a judgement of your recipe.',
    'Each pass rises from its entry dot to its exit dot;': 'A pass rises from entry to exit dot.',
    "a dashed fall is a wait you entered, cooled by the tool's own coil model (not compared with "
    'a mill).':
        'A dashed fall is a wait you entered, cooled by a model not compared with a mill.',
    'the strip seen from above with the spray header over it.':
        'The strip is seen from above, with the spray header over it.',
    'Solid bars are the bands you saw;': 'Solid bars are the bands you saw.',
    'outlined boxes with a letter are where the model puts a candidate;':
        'Outlined boxes with a letter are where the model puts a candidate.',
    'the line above shows where the roll grows.': 'The line above shows where the roll grows.',
    'each bar is one possible cause of stripes along the strip (lengthwise bands).':
        'You described stripes along the strip (lengthwise bands).',
    'each bar is one possible cause of marks across the strip (transverse marks).':
        'You described marks across the strip (transverse marks).',
    'bars left of zero do not fit.': 'bars left of zero do not.',
    'Select a bar for the details.': 'Select one for the details.',
    'one small chart per quantity, passes from thickest (left) to thinnest (right).':
        'One small chart per quantity, passes from thickest (left) to thinnest (right).',
    'Hatched passes are not credible or have no roll-gap result and are left out.':
        'Hatched passes are left out: not credible, or no roll-gap result.',
    'Change one or two values of this run and see what the model says would change.':
        'Change one or two values of this run.',
    'This is what the model says would change, not what will happen on the mill.':
        'The result is what the model says would change, not what will happen on the mill.',
    'an answer speaks for it and none against.': 'an answer for it, none against.',
    'no answer speaks to it yet.': 'no answer yet.',
    'an answer speaks against it.': 'one against.',
}
HOW_TO_READ.update({f'each row is a cause published for {k}.': f'Causes published for {k}.'
                    for k in ('holes', 'edge faults', 'a badly wound coil', 'thickness that varies',
                              'scratches or rub marks', 'spots, dirt or stains',
                              'wrinkles or creases', 'the matt side of doubled foil',
                              'faults after annealing')})
REPEATS.update(HOW_TO_READ)
# only in the runs of ``fixtures.fault_runs``
REPEATS_ROWS = {'each row is a cause published for laps that stick before annealing.':
                'Causes published for laps that stick before annealing.'}
# the text of each block (its own text nodes, in order), what is hidden and the drawn charts'
# hidden copies left out
BLOCKS_JS = r"""root => {
  const inline = new Set(['inline', 'inline-block', 'contents', 'inline-flex']);
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); const out = []; let n, last;
  while ((n = w.nextNode())) {
    let e = n.parentElement;
    if (!n.textContent.trim() || e.closest('script,style,template,option')) { continue; }
    if (!e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') { continue; }
    const direct = e;
    e = e.closest('svg text') || e;
    while (e !== root && !e.matches('text') && inline.has(getComputedStyle(e).display)) {
      e = e.parentElement; }
    if (last && last.block === e) {
      last.text += (last.direct === direct ? '' : ' ') + n.textContent; last.direct = direct;
    } else { last = {block: e, direct: direct, text: n.textContent}; out.push(last); }
  }
  return out.map(x => x.text); }"""


def flat(text):
    """One line, the spaces an element's edge adds before a mark or inside a bracket removed."""
    t = re.sub(r'\s+', ' ', text).strip()
    return re.sub(r'([(\[]) ', r'\1', re.sub(r' ([.,;:!?)\]])', r'\1', t))


def sentences(blocks):
    """The sentences of the blocks, each once, without what depends on the run."""
    out = {}
    for b in blocks:
        for s in re.split(r'(?<=[.!?:;]) ', flat(b)):
            if re.search(r'[A-Za-z0-9]', s) and not RUN_DEPENDENT.search(s):
                out[s] = True
    return list(out)


class NothingLost(BrowserCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose      # the rules run in milliseconds

    @classmethod
    def prepare_runs(cls, root, ids):
        ids.update(fixtures.add_fault_runs(root))

    def _read(self, page, run_id):
        self.open_run(page, run_id)
        self.open_every_fold(page)
        return page.locator('#app').evaluate(BLOCKS_JS)

    def _kind_run(self, page, kind):
        self.goto(page)
        page.click(f'[data-way-kind="{kind}"]')
        page.wait_for_selector('#f-q-fault_kind')
        page.wait_for_load_state('networkidle')
        for q, v in KIND_RUNS[kind]:
            box = page.locator(f'#f-q-{q}')
            box.wait_for()
            if box.locator('select').count():
                values = box.locator('option').evaluate_all('xs => xs.map(x => x.value)')
                box.locator('select').select_option(v if v in values else v.strip('"'))
            else:
                page.check(f'input[data-chip="{q}"][data-v=\'{v}\']')
            page.wait_for_load_state('networkidle')
        page.click('#runbtn')
        page.wait_for_selector('.result.faultres #shortlist')
        rid = page.url.split('run=')[1].split('&')[0]
        page.evaluate('sessionStorage.clear()')
        return rid

    def _pages(self):
        for demo in fixtures.DEMOS:
            yield demo, self._read(self.open_page(), self.ids[demo])
        page = self.open_page()
        for kind in KIND_RUNS:
            yield 'kind-' + kind, self._read(page, self._kind_run(page, kind))

    def _row_pages(self):
        page = self.open_page()
        for name in fixtures.fault_runs():
            yield name, self._read(page, self.ids[name])

    def _write(self, commit, pages):
        got = {name: sentences(blocks) for name, blocks in pages}
        pool = sorted({s for x in got.values() for s in x})
        at = {s: i for i, s in enumerate(pool)}
        text = json.dumps({'commit': commit, 'sentences': pool,
                           'pages': {n: [at[s] for s in x] for n, x in got.items()}},
                          ensure_ascii=False, separators=(',', ':'))
        Path(WRITE).write_bytes(gzip.compress(text.encode('utf-8'), 9, mtime=0))
        self.skipTest('the fixture was written, nothing compared')

    def test_every_sentence_is_still_on_the_page(self):
        if WRITE:
            self._write('b207915', self._pages())
        used = self._compare(FIXTURE, [*fixtures.DEMOS, *('kind-' + k for k in KIND_RUNS)],
                             self._pages())
        self.assertEqual(set(REPEATS) - used, set())        # no entry the page does not need

    def test_every_sentence_of_the_rows_is_still_on_the_page(self):
        if WRITE:
            self._write('3f65a2d', self._row_pages())
        used = self._compare(FIXTURE_ROWS, list(fixtures.fault_runs()), self._row_pages())
        self.assertEqual(set(REPEATS_ROWS) - used, set())

    def _compare(self, fixture, names, pages):
        before = json.loads(gzip.decompress(fixture.read_bytes()).decode('utf-8'))
        self.assertEqual(list(before['pages']), names)
        used, repeats = set(), {**REPEATS, **REPEATS_ROWS}
        for name, blocks in pages:
            now = '\n'.join(flat(b) for b in blocks)
            had = [s for s in (before['sentences'][i] for i in before['pages'][name])
                   if not RUN_DEPENDENT.search(s)]
            with self.subTest(result=name):
                self.assertGreater(len(had), 50)
                gone = [s for s in had if s not in now]
                used.update(s for s in gone if s in repeats)
                self.assertEqual([s for s in gone if s not in repeats], [])
                self.assertEqual([s for s in gone if s in repeats and repeats[s] not in now], [])
        return used


if __name__ == '__main__':
    unittest.main()
