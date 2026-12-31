"""SPEC25 package 8: the part "Along the coil" of the HTML report, rendered from the committed
along-coil demo result (no engine run; well under 30 s).

What is checked: the first screen of the part holds the statement, the ramp sentence and per
pass at most six takeaways, each with its status as word, mark and colour from the same status;
every status of the parts renders in words; every chart point is a row of its table (L17); a
part that is not computed renders its "needs" line; the two readings never share a table row
and use one wording across the part; no internal code, forbidden word, verdict, "None" or "n/a"
in the visible text outside provenance, key paths only in parentheses after a plain name; the
other-metal clause wherever the steel benchmark is named (L21); results without the block
render without the part or its style; a set-up-path result renders the part.
"""
import copy
import json
import re
import unittest
from html import unescape as html_unescape
from html.parser import HTMLParser
from pathlib import Path

from physicroll import band_report as brep
from physicroll import benchmarks
from physicroll import coil_course as cc
from physicroll import coil_crown as ccr
from physicroll import coil_states as cs
from physicroll import coil_tail as ct
from physicroll import mill_limits as ml
from physicroll import reel_budget as rbm
from physicroll import setup_check as sc
from physicroll.band_plain import FORBIDDEN
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
CODE = re.compile(r'\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b')
KEY_PATH = re.compile(r'\b[a-z_0-9]+(?:\.[a-z_0-9]+)+\b')
NULLS = re.compile(r'\b(None|n/a|null|nan)\b')
VERDICTS = re.compile(r'\b(pass/fail|OK to run|OK|safe|will be rejected|will not be rejected|'
                      r'acceptable|unacceptable|approved)\b', re.IGNORECASE)
POINT = re.compile(r'<(?:circle|rect)[^>]*class="pt"[^>]*>')
R = {}


def demo():
    if 'r' not in R:
        # the page's parts on the demo's result before SPEC29 A12: more speeds with a state at
        # the placeholder law's friction, so every form of row and chart is there
        R['r'] = before_a12.result('along-coil-demo')
    return copy.deepcopy(R['r'])


def page(r=None):
    return brep.render_band_report(r or demo())


def part(html):
    a = html.index('<div class="acp">')
    return html[a:html.index('</section>', a)]


def ac_of(r):
    return r['setup_check']['along_coil']


def passp(r):
    return ac_of(r)['passes'][F2]


class _Text(HTMLParser):
    """The visible text of a fragment, split into the provenance lines and the rest (an SVG
    title is the chart's accessible name and counts as visible)."""
    VOID = ('br', 'col', 'path', 'rect', 'circle', 'img', 'input', 'meta', 'line', 'polyline')

    def __init__(self):
        super().__init__()
        self.stack, self.text, self.prov = [], [], []

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        cls = (dict(attrs).get('class') or '').split()
        self.stack.append(bool('prov' in cls or (self.stack and self.stack[-1])))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag not in self.VOID:
            self.stack.pop()

    def handle_data(self, data):
        (self.prov if self.stack and self.stack[-1] else self.text).append(data)


def texts(fragment):
    p = _Text()
    p.feed(fragment)
    return ' '.join(p.text), ' '.join(p.prov)


def points(svg, series):
    """[(x, y, t-or-f, v)] of the chart points of one series, from their data attributes."""
    out = []
    for m in POINT.finditer(svg):
        tag = m.group(0)
        a = dict(re.findall(r'(\w[\w-]*)="([^"]*)"', tag))
        if a.get('data-s') != series:
            continue
        x = float(a.get('cx') or float(a['x']) + 2.8)
        y = float(a.get('cy') or float(a['y']) + 2.8)
        key = a.get('data-t', a.get('data-f'))
        out.append((x, y, float(key), float(a['data-v'])))
    return out


def svgs(html):
    return re.findall(r'<svg viewBox[^>]*class="acs".*?</svg>', html, flags=re.S)


def tables_after(html, label):
    """The rows (cells as text) of the first table after a reading label."""
    i = html.index(f'<p class="lab2 rd">{label}</p>')
    j = html.index('</table>', i)
    t = html[i:j]
    head = [re.sub(r'<[^>]+>', '', h) for h in re.findall(r'<th scope="col">(.*?)</th>', t)]
    rows = [[html_unescape(re.sub(r'<[^>]+>', ' ', c).strip())
             for c in re.findall(r'<td>(.*?)</td>', tr)]
            for tr in re.findall(r'<tr>(.*?)</tr>', t)]
    return head, [r for r in rows if r]


class FirstScreenTests(unittest.TestCase):
    def test_the_top_holds_the_answer(self):
        html = part(page())
        top = html[html.index('<div class="top">'):html.index('</div>',
                                                           html.index('<div class="top">'))]
        self.assertNotIn('<details', top)
        self.assertIn(brep._e(brep.AC_STATEMENT), top)
        self.assertIn(brep._e(cc.RAMP_SENTENCE), top)
        items = re.findall(r'<li>(.*?)</li>', top)
        self.assertLessEqual(len(items), 6)
        self.assertEqual(len(items), 6)
        for it, (key, kind, words) in zip(items, brep.ac_takeaways(passp(demo()))):
            self.assertIn(f'k-{kind}', it)                  # colour class
            self.assertIn(brep._SC_MARK[kind], it)           # mark
            self.assertIn(brep._e(brep.AC_KINDS[kind]), it)  # word
            self.assertIn(brep._e(brep.AC_TITLES[key]), it)
            self.assertIn(brep._e(words), it)
        t = texts(top)[0]
        self.assertIn('4090 s (68.2 min)', t)
        self.assertIn('99.4 %', t)
        self.assertIn('2.47 mm above its core', t)
        self.assertIn('lowest speed with a state is 4 m/s', t)
        self.assertIn('refused by the roll-gap model at 0.3, 1 and 2 m/s', t)
        self.assertIn('the reel drive limits are not entered', t)
        self.assertIn('computed by the tool, without inertia compensation', t)
        self.assertIn('122 % of the set tension', t)
        self.assertIn('the strip would go slack on the rewind reel', t)
        self.assertIn('45.6 kN per chock if strip tension acts strongly on the gauge', t)
        self.assertIn('leaves it between 10 % and 25 % of the entry tension', t)
        self.assertIn('61.3 kW against the main-drive power curve of 650 kW (entered) at 10 m/s',
                      t)
        self.assertIn('not checked, no limit entered: the maximum torque per work roll', t)
        # the legend names the neutral mark of the lines without a limit
        self.assertIn(brep._e(brep.AC_KIND_LEGEND['computed']), top)

    def test_kinds_of_the_demo(self):
        kinds = {k: kind for k, kind, _ in brep.ac_takeaways(passp(demo()))}
        self.assertEqual(kinds, {'timeline': 'computed', 'speed_states': 'computed',
                                 'reels': 'not_assessed', 'main_drive': 'within',
                                 'crown': 'within', 'tail': 'depends'})
        # "no comparison" stays for a comparison looked for without a limit; "computed, no
        # limit" is its own mark, never the set-up table's words
        self.assertNotEqual(brep._SC_MARK['computed'], brep._SC_MARK['no_comparison'])
        self.assertNotIn('computed', brep.SC_KINDS)
        self.assertNotIn('computed', brep.SC_KIND_LEGEND)

    def test_main_drive_line_is_its_own_and_never_covers_the_reels(self):
        p = passp(demo())
        lines = dict((k, (kind, w)) for k, kind, w in brep.ac_takeaways(p))
        self.assertIn('main drive has its own line', lines['reels'][1])
        self.assertNotIn('main-drive', lines['reels'][1])
        self.assertNotIn('reel', lines['main_drive'][1])
        md = copy.deepcopy(p['reels']['main_drive'])
        row = md['ends']['friction_held'][-1]
        c = next(x for x in row['checks'] if x['check'] == 'main_drive_power_curve')
        c.update(status=ml.OUTSIDE, margin=-1000.0, margin_fraction=-0.01)
        kind, words = brep._ac_line_main_drive(md)
        self.assertEqual(kind, 'depends')
        self.assertIn('outside by 1 kW', words)
        for rows in md['ends'].values():
            for r in rows:
                for x in r['checks']:
                    x.update(status=ml.NOT_ENTERED, margin=None, margin_fraction=None)
        kind, words = brep._ac_line_main_drive(md)
        self.assertEqual(kind, 'not_assessed')
        self.assertIn('no entered limit checked', words)
        self.assertIn('the main-drive power curve and the maximum torque per work roll', words)

    def test_parts_are_collapsed_but_the_timeline_of_the_last_pass(self):
        html = part(page())
        ds = re.findall(r'<details class="acd"( open)?><summary>(.*?)</summary>', html)
        self.assertEqual([d[1] for d in ds],
                         [brep._e(brep.AC_DETAILS[k]) for k in
                          ('timeline', 'speed_states', 'reels', 'crown', 'tail')]
                         + ['How the timeline was formed: inputs, limits and basis'])
        self.assertEqual([bool(d[0]) for d in ds], [True] + [False] * 5)

    def test_out_of_scope_closes_the_part_visible(self):
        html = part(page())
        oos = html[html.index('<div class="oos">'):]
        self.assertNotIn('<details', oos)
        for t in cc.OUT_OF_SCOPE:
            self.assertIn(brep._e(t), oos)
        self.assertEqual(len(cc.OUT_OF_SCOPE), 3)

    def test_headline_only_among_entered_reel_limits(self):
        r = demo()
        rb = passp(r)['reels']
        pt = rb['reels']['rewind']['points'][3]
        c = pt['checks'][0]
        c.update(status=ml.WITHIN, limit=400.0, margin=400.0 - c['value'],
                 margin_fraction=(400.0 - c['value']) / 400.0)
        kind, words = brep._ac_line_reels(rb)
        self.assertEqual(kind, 'within')
        self.assertIn('closest entered reel-drive limit', words)
        self.assertIn('rewind reel motor\'s maximum torque at the motor shaft', words)
        c.update(limit=300.0, margin=300.0 - c['value'], margin_fraction=(300 - c['value']) / 300)
        self.assertEqual(brep._ac_line_reels(rb)[0], 'close')
        c.update(status=ml.OUTSIDE, limit=200.0, margin=200.0 - c['value'],
                 margin_fraction=(200.0 - c['value']) / 200.0)
        kind, words = brep._ac_line_reels(rb)
        self.assertEqual(kind, 'outside')
        self.assertIn('outside by', words)


class StatusWordTests(unittest.TestCase):
    """Every status of the parts renders in words, never as its code."""

    def assertWords(self, text):
        self.assertIsNone(CODE.search(text), text)
        self.assertIsNone(NULLS.search(text), text)
        self.assertTrue(text.strip())

    def test_crown_summary_and_row_statuses(self):
        for st in ccr.SUMMARY_STATUSES:
            cr = copy.deepcopy(passp(demo())['crown'])
            for lv in cr['by_end']['friction_held']['levels'].values():
                lv['summary']['status'] = st
            kind, words = brep._ac_line_crown(cr)
            self.assertWords(words)
            if st == 'WITHIN_RANGE_THROUGHOUT':
                self.assertEqual(kind, 'within')
            elif st == 'OUTSIDE_RANGE_AT_SOME_TIME':
                self.assertEqual(kind, 'outside')
                self.assertIn('amount not known', words)
            else:
                self.assertEqual(kind, 'not_assessed')
                self.assertIn(brep.AC_CROWN_LEVEL_WORDS[st], words)
        row = passp(demo())['crown']['by_end']['friction_held']['levels']['pointwise']['rows'][0]
        for st in ccr.ROW_STATUSES:
            x = dict(row, bending_status=st)
            if st != 'WITHIN_RANGE':
                x['bending_for_flat_n_per_chock'] = None
            self.assertWords(' '.join(re.sub(r'<[^>]+>', '', c) for c in brep._crown_cells(x)))
        for st in ccr.END_STATUSES[1:]:
            cr = copy.deepcopy(passp(demo())['crown'])
            cr['by_end']['friction_held'] = {'status': st, 'reason': 'a reason in words'}
            kind, words = brep._ac_line_crown(cr)
            self.assertEqual(kind, 'not_assessed')
            self.assertIn('not formed (a reason in words)', words)

    def test_tail_compare_statuses(self):
        for st in ct.COMPARE_STATUSES:
            tl = copy.deepcopy(passp(demo())['tail'])
            tl['tolerance']['status'] = st
            kind, words = brep._ac_line_tail(tl)
            self.assertWords(words)
            self.assertEqual(kind, {'WITHIN_LIMIT': 'within',
                                    'WITHIN_FOR_EVERY_ESTIMATE': 'within',
                                    'OUTSIDE_LIMIT': 'outside',
                                    'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside',
                                    'DEPENDS_ON_THE_ESTIMATE': 'depends'}.get(st,
                                                                              'no_comparison'))
            if st.startswith('NOT_COMPARED'):
                self.assertIn(brep.AC_TAIL_NOT_COMPARED[st], words)
                self.assertIn('3.71 % thicker with the gap open', words)

    def test_tension_and_state_statuses(self):
        # the words are the speed states' own sentence (coil_states.tension_sentence)
        for st in cs.TENSION_STATUSES:
            t = {'status': st, 'entry_tension_pa': 4e7 if st == 'FOUND' else None,
                 'reason': '' if st == 'FOUND' else 'a reason in words',
                 'entry_tension_change_fraction': 0.05, 'entry_reel_force_n': 1400.0,
                 'reel_status': 'WITHIN_ENTERED_RANGE'}
            words = cs.tension_sentence(t, 3.8e7)
            self.assertWords(words)
            self.assertIn('hold both the gauge and the screw at their run values', words)
            if st != 'FOUND':
                self.assertIn('a reason in words', words)
            self.assertEqual(brep._ac_tension_words(
                {'entry_tension_to_hold_gauge_and_screw': dict(t, sentence=words)}), words)
        t['status'] = 'FOUND'
        for st in cs.REEL_STATUSES:
            t['reel_status'] = st
            self.assertIn(cs.REEL_RANGE_WORDS[st], cs.tension_sentence(t, 3.8e7))
        for xs in passp(demo())['speed_states']['states'].values():
            for x in xs:
                h = x.get('entry_tension_to_hold_gauge_and_screw')
                if h:
                    self.assertEqual(h['sentence'], cs.tension_sentence(
                        h, passp(demo())['speed_states']['run_state']['entry_tension_pa']))
        st = copy.deepcopy(passp(demo())['speed_states'])
        xs = st['states']['placeholder_law']
        for i, k in enumerate(('OUTSIDE_LAW_RANGE', 'FAILED')):
            xs[i]['status'] = k
        xs[2]['status'] = 'COMPUTED'
        xs[2]['friction_coefficient'] = None
        html = brep._speed_states_block(st)
        t = texts(html)[0]
        self.assertWords(t)
        for k in ('OUTSIDE_LAW_RANGE', 'FAILED', 'NO_FRICTION'):
            self.assertIn(brep.AC_STATE_WORDS[k], t)
            self.assertIn(brep.AC_STATE_WORDS[k], brep._ac_line_states(st)[1])

    def test_reel_statuses(self):
        pt = copy.deepcopy(passp(demo())['reels']['reels']['rewind']['points'][3])
        for st in rbm.ROW_STATUSES:
            checks = [dict(c, status=st, limit=100.0, margin=-5.0, margin_fraction=0.2)
                      for c in pt['checks']]
            self.assertWords(brep._reel_limits_cell(checks))
        for st in rbm.ERROR_STATUSES:
            p = copy.deepcopy(pt)
            te = p['tension_error']['without_compensation']
            te['status'] = st
            if st in ('ONE_LISTING_STATED_BAND',):
                te['tension_error_magnitude_n'] = 27.0
            self.assertWords(brep._reel_error_cell(p, 'without_compensation'))
        rb = passp(demo())['reels']
        html = brep._reels_block(rb)
        for ph in rb['gauge_error']['phases']:
            self.assertIn(brep._e(ph['status_words']), html)
        self.assertWords(texts(html)[0])

    def test_reel_gauge_error_reads_its_direction(self):
        """The engine's signed fraction is the gauge elasticity times the signed tension error:
        more entry tension (unwind speeding up, +32.1 %) leaves a thinner strip, as the tail's
        less entry tension leaves a thicker one."""
        rb = passp(demo())['reels']
        pt = rb['reels']['unwind']['points'][2]
        self.assertEqual((pt['phase'], pt['point']), ('ramp_up', 'start'))
        g = pt['gauge_error_left']['without_compensation']['gap_open']
        self.assertLess(g['signed_fraction'], 0)
        self.assertGreater(pt['tension_error']['without_compensation']['tension_error_n'], 0)
        cell = brep._reel_error_cell(pt, 'without_compensation')
        self.assertIn('gauge 1.37 % thinner / 0.94 % thinner', cell)
        self.assertIn('up to 0.128 % either way', brep._reel_error_cell(pt, 'with_compensation'))
        self.assertEqual(brep.reel_gauge_words(0.02, 0.02), '2 % thicker')
        html = brep._reels_block(rb)
        self.assertNotRegex(texts(html)[0], r'gauge [+-]\d')
        self.assertIn('a sum of magnitudes', html)

    def test_trough_and_tail_states(self):
        tl = copy.deepcopy(passp(demo())['tail'])
        tl['trough_threshold']['rows'][2]['status'] = 'NOT_ASSESSABLE'
        tl['trough_threshold']['rows'] = [r for r in tl['trough_threshold']['rows']
                                          if r['status'] != 'NOT_ASSESSABLE']
        x = tl['states']['friction_held'][2]
        x['status'] = 'OUTSIDE_LAW_RANGE'
        html = brep._tail_block(tl)
        t = texts(html)[0]
        self.assertWords(t)
        self.assertIn('not assessed', t)
        self.assertIn('no threshold (no tension)', t)
        self.assertIn('not computed: no friction from the law here', t)
        self.assertIn('not computed: refused by the roll-gap model at every tension', t)

    def test_timeline_statuses(self):
        for st in cc.PASS_STATUSES:
            tl = copy.deepcopy(passp(demo())['timeline'])
            tl['status'] = st
            if st not in cc.TIMELINE_STATUSES:
                tl = {'status': st, 'sentence': f'Not computed: needs the thing ({st.lower()}).'}
            kind, words = brep._ac_line_timeline(tl)
            self.assertWords(words.replace(st.lower(), 'x'))
            self.assertEqual(kind, 'computed' if st in cc.TIMELINE_STATUSES
                             else 'not_assessed')


class ChartTests(unittest.TestCase):
    """L17: every chart point is a row of its table, at the place its axes give."""

    def assertMonotone(self, pts):
        xs = [p[0] for p in pts]
        self.assertEqual(xs, sorted(xs))
        by_v = sorted(pts, key=lambda p: p[3])
        self.assertEqual([p[1] for p in by_v], sorted((p[1] for p in by_v), reverse=True))

    def test_timeline_points_are_the_phase_boundaries(self):
        tl = passp(demo())['timeline']
        html = brep._ac_timeline_svg(tl)
        rolled = [ph for ph in tl['phases'] if ph['rolled']]
        rows = [(rolled[0]['start_time_s'], rolled[0]['start_exit_speed_m_s'])] + [
            (ph['end_time_s'], ph['end_exit_speed_m_s']) for ph in rolled]
        whole = points(html, 'whole')
        self.assertEqual([(p[2], p[3]) for p in whole], rows)
        self.assertMonotone(whole)
        (a0, a1), (b0, b1) = brep.ac_windows(tl)
        self.assertEqual([(p[2], p[3]) for p in points(html, 'start')],
                         [x for x in rows if a0 <= x[0] <= a1])
        self.assertEqual([(p[2], p[3]) for p in points(html, 'end')],
                         [x for x in rows if b0 <= x[0] <= b1])
        self.assertGreaterEqual(len(points(html, 'start')), 4)
        self.assertGreaterEqual(len(points(html, 'end')), 3)
        # the magnified panels are named as such, each with its own time axis
        self.assertIn('Start, magnified: the first 100 s', html)
        self.assertIn('End, magnified: the last 100 s', html)
        self.assertEqual(html.count('time from the start of threading, s'), 3)
        self.assertEqual(len(svgs(html)), 3)

    def test_bending_and_crown_points_are_the_rows(self):
        cr = passp(demo())['crown']
        e = cr['by_end']['friction_held']
        fig = brep._crown_svg(e, cr['estimate_names'], passp(demo())['timeline'],
                              cr['range_n_per_chock'])
        for lvl in ccr.LEVELS:
            rows = [(r['time_s'], r['bending_for_flat_n_per_chock'])
                    for r in e['levels'][lvl]['rows'] if r['bending_for_flat_n_per_chock']
                    is not None]
            got = points(fig, lvl)
            self.assertEqual([(p[2], p[3]) for p in got], rows)
            self.assertEqual(len(got), 14)
            self.assertIn(f'bending for a flat strip, {cr["estimate_names"][lvl]}', fig)
        rows = [(r['time_s'], r['crown_m']) for r in e['levels']['pointwise']['rows']]
        self.assertEqual([(p[2], p[3]) for p in points(fig, 'crown')], rows)
        line = re.search(r'class="crl" points="([^"]*)"', fig).group(1)
        self.assertEqual(len(line.split()), len(e['records']['times_s']))
        # A8 (i): the upper end in sight is drawn, the lower end stated with its distance
        self.assertIn('upper end of the bender range, 400 kN', fig)
        self.assertIn('Lower end of the bender range, -250 kN per chock: 553 kN below the '
                      'lowest point, off the chart.', fig)
        self.assertEqual(fig.count('class="rg"'), 1)

    def test_range_view(self):
        span, drawn, stated = brep.ac_range_view(300.0, 360.0, [-250.0, 400.0])
        self.assertEqual(drawn, [('upper', 400.0)])
        self.assertEqual(stated, [('lower', -250.0, 550.0)])
        self.assertLess(span[0], 300.0)
        self.assertGreater(span[1], 400.0)
        span, drawn, stated = brep.ac_range_view(300.0, 360.0, [250.0, 500.0])
        self.assertEqual(drawn, [('lower', 250.0)])
        self.assertEqual(stated, [('upper', 500.0, 140.0)])
        self.assertEqual(brep.ac_range_view(1.0, 2.0, None)[1:], ([], []))

    def test_tail_points_are_the_rows(self):
        tl = passp(demo())['tail']
        fig = brep._ac_tail_svg(tl, 'friction_held')
        for r in ct.ESTIMATES:
            rows = sorted((x['entry_tension_fraction'], x['held_screw'][r]['change_fraction'])
                          for x in tl['states']['friction_held'])
            got = points(fig, r)
            self.assertEqual([(p[2], p[3]) for p in got], rows)
            self.assertMonotone([(p[0], p[1], p[2], p[3]) for p in got])
            lin = re.search(rf'class="lin-{r}" points="([^"]*)"', fig).group(1)
            self.assertEqual(len(lin.split()), len(tl['linear']['rows']))
        self.assertIn('thickness tolerance, +3 %', fig)
        self.assertEqual(brep._ac_tail_svg(tl, 'placeholder_law'), '')
        html = brep._tail_block(tl)
        self.assertIn('not drawn, refused by the roll-gap model at every tension', html)

    def test_no_band_over_ends_and_an_end_not_formed_is_named(self):
        html = part(page())
        self.assertNotIn('band', ' '.join(re.findall(r'aria-label="([^"]*)"', html)))
        crown = brep._crown_block(passp(demo())['crown'], passp(demo())['timeline'])
        self.assertIn('Not formed, not drawn: the roll-gap model refuses the pass at 3 speeds',
                      crown)
        self.assertEqual(len(svgs(crown)), 1)

    def test_charts_use_no_script_or_external_asset(self):
        html = part(page())
        self.assertNotIn('<script', html)
        self.assertNotIn('href=', html)
        self.assertNotIn('src=', html)


class NotComputedTests(unittest.TestCase):
    """A part that is not computed renders its "needs" line (cases edited from the demo)."""

    def test_each_part_not_computed(self):
        r = demo()
        p = passp(r)
        lines = {
            'speed_states': 'The speed states of F2 are not computed: needs the thread speed '
                            '(setup_check.along_coil.thread_speed_m_s).',
            'crown': 'The roll crown along the coil of F2 is not assessable: needs the bite '
                     'heat at other speeds.',
            'tail': 'The tail of F2 is not computed: needs the run entry tension.',
            'reels': 'The reels of F2 are not computed: needs the coil timeline.'}
        for k, t in lines.items():
            p[k] = {'status': {'speed_states': 'NOT_COMPUTED_NEEDS_INPUT',
                               'crown': 'NOT_ASSESSABLE', 'tail': 'NOT_COMPUTED_NO_ENTRY_TENSION',
                               'reels': 'NOT_COMPUTED_NO_TIMELINE'}[k], 'sentence': t}
        html = part(page(r))
        top = html[html.index('<div class="top">'):html.index('<details')]
        for k, t in lines.items():
            self.assertIn(brep._e(t), top)
            self.assertNotIn(brep._e(brep.AC_DETAILS[k]) + '</summary>', html)
        kinds = {k: kind for k, kind, _ in brep.ac_takeaways(p)}
        self.assertEqual({k: kinds[k] for k in lines}, {k: 'not_assessed' for k in lines})
        self.assertIn(brep._e(brep.AC_DETAILS['timeline']), html)

    def test_timeline_not_computed(self):
        r = demo()
        p = passp(r)
        t = ('Not computed: needs the strip speed while threading '
             '(setup_check.along_coil.thread_speed_m_s).')
        for k in ('speed_states', 'reels', 'crown', 'tail'):
            p.pop(k)
        p['timeline'] = {'status': 'NOT_COMPUTED_NEEDS_INPUT', 'sentence': t}
        html = part(page(r))
        self.assertIn(brep._e(t), html)
        self.assertEqual(len(re.findall(r'<li>', html[:html.index('</ul>')])), 1)
        self.assertNotIn(brep._e(brep.AC_DETAILS['timeline']), html)
        self.assertIsNone(CODE.search(texts(html)[0]))

    def test_a_reel_not_computed_shows_its_needs_line_and_the_reel_shaft_values(self):
        r = demo()
        rb = passp(r)['reels']
        rw = rb['reels']['rewind']
        need = ('The rewind reel is not computed: needs the rewind reel\'s gear ratio, motor '
                'speed over reel speed (mill_limits.exit_reel_drive.gear_ratio).')
        pwd = [{'phase': x['phase'], 'point': x['point'], 'coil_radius_m': x['coil_radius_m'],
                'speed_reel_shaft_rad_s': x['speed_reel_shaft_rad_s'],
                'tension_torque_reel_shaft_n_m': x['tension_torque_reel_shaft_n_m'],
                'coil_inertia_torque_reel_shaft_n_m': x['inertia_torque_reel_shaft_n_m']}
               for x in rw['points']]
        rb['reels']['rewind'] = {'status': 'NOT_COMPUTED_NEEDS_INPUT', 'strip': rw['strip'],
                                 'side': rw['side'], 'sentence': need,
                                 'sentences': [need, 'Another line.'],
                                 'points_without_drive': pwd}
        html = brep._reels_block(rb)
        sec = html[html.index('Rewind reel'):html.index('Both reels')]
        self.assertIn(brep._e(need), sec)
        self.assertIn('own inertia torque at the reel shaft (no motor in it)', sec)
        self.assertNotIn('Motor torque at the motor shaft', sec)
        kind, words = brep._ac_line_reels(rb)
        self.assertIn(need.rstrip('.'), words)
        # the plain name comes before the key path
        self.assertLess(words.index('gear ratio'), words.index('mill_limits.exit_reel_drive'))


class ReadingTests(unittest.TestCase):
    """A6 (b), A9: the two readings in their own tables, one wording across the part."""

    def test_speed_states_readings_never_share_a_row(self):
        st = passp(demo())['speed_states']
        html = brep._speed_states_block(st)
        gh, grows = tables_after(html, brep._e(brep._cap(cs.HELD_GAUGE_WORDS)))
        sh, srows = tables_after(html, brep._e(brep._cap(st['held_screw_words'])))
        self.assertEqual(gh, ['Exit speed', 'Friction end', 'Friction', 'Roll force',
                              'Screw move'])
        self.assertTrue(all(h.startswith(('Exit speed', 'Friction end', 'Exit gauge'))
                            for h in sh))
        xs = {cc.speed_words(x['exit_speed_m_s']): x for x in st['states']['placeholder_law']
              if x['status'] == 'COMPUTED'}
        n = 0
        for g in grows:
            x = xs.get(g[0])
            if x is None or not g[1].startswith('friction from'):
                continue
            self.assertEqual(g[3], sc.q(x['held_gauge']['force_n'], 'N'))
            s = next(row for row in srows if row[0] == g[0] and row[1] == g[1])
            for cell, e in zip(s[2:], cs.ESTIMATES):
                h = x['held_screw'][e]
                self.assertIn(f'roll force {sc.q(h["force_n"], "N")}', cell)
                if h['change_fraction'] > 1e-3:
                    self.assertNotIn(g[3], cell)
                    self.assertNotIn(cs.change_words(h['change_fraction']), ' '.join(g))
                    n += 1
        self.assertEqual(n, 6)

    def test_tail_readings_never_share_a_row_and_one_wording(self):
        tl = passp(demo())['tail']
        html = brep._tail_block(tl)
        gh, grows = tables_after(html, brep._e(brep._cap(cs.HELD_GAUGE_WORDS)))
        sh, srows = tables_after(html, brep._e(brep._cap(tl['held_screw_words'])))
        self.assertNotIn('Exit gauge', ' '.join(gh))
        self.assertNotIn('Screw move', ' '.join(sh))
        for x in tl['states']['friction_held']:
            share = ct.share_words(x['entry_tension_fraction'])
            g = next(row for row in grows if row[0] == share and row[1] == 'friction held')
            s = next(row for row in srows if row[0] == share and row[1] == 'friction held')
            for e in ct.ESTIMATES:
                self.assertNotIn(ct.change_words(x['held_screw'][e]['change_fraction']),
                                 ' '.join(g))
        # one wording of the held-gauge reading across the part, from both modules' results
        self.assertEqual(tl['held_gauge_words'], cs.HELD_GAUGE_WORDS)
        self.assertEqual(passp(demo())['speed_states']['held_gauge_words'], cs.HELD_GAUGE_WORDS)
        t = texts(part(page()))[0]
        self.assertNotIn('product gauge', t)
        self.assertGreaterEqual(t.count(brep._cap(cs.HELD_GAUGE_WORDS)), 2)
        self.assertIn('if the screw stays at its run position', t)

    def test_entry_tension_to_hold_both_is_labelled_as_exactly_that(self):
        st = passp(demo())['speed_states']
        html = brep._speed_states_block(st)
        head, rows = tables_after(
            html, 'The entry tension that would hold both the gauge and the screw at their run '
                  'values')
        self.assertEqual(head, ['Exit speed', 'Friction end', 'Entry tension'])
        cells = [r[2] for r in rows]
        self.assertIn('An entry tension of 38 MPa (the run value) would hold both the gauge and '
                      'the screw at their run values; its reel force of 1.37 kN is within the '
                      'unwind tension range you entered (1.12 kN to 4.36 kN).', cells)
        self.assertIn('An entry tension of 105 MPa (+177 % against the run\'s 38 MPa) would hold '
                      'both the gauge and the screw at their run values; its reel force of '
                      '3.79 kN is within the unwind tension range you entered (1.12 kN to '
                      '4.36 kN).', cells)
        self.assertEqual(sum(c.startswith('The entry tension that would hold both the gauge and '
                                          'the screw at their run values is not found: the '
                                          'roll-gap model refuses') for c in cells), 2)


class TextTests(unittest.TestCase):
    def test_visible_text_is_plain(self):
        for r in (demo(), dict(demo(), path='setup')):
            html = part(page(r))
            text, prov = texts(html)
            self.assertIsNone(CODE.search(text), CODE.search(text))
            self.assertIsNone(NULLS.search(text))
            self.assertIsNone(VERDICTS.search(text), VERDICTS.search(text))
            low = text.lower()
            for w in FORBIDDEN:
                self.assertNotIn(w, low)
            self.assertTrue(prov)

    def test_key_paths_only_in_parentheses_after_a_plain_name(self):
        text = texts(part(page()))[0]
        for m in KEY_PATH.finditer(text):
            if re.fullmatch(r'[\d.]+', m.group(0)):
                continue
            before = text[:m.start()]
            self.assertGreater(before.count('('), before.count(')'), m.group(0))
            opened = before.rindex('(')
            self.assertGreater(m.start() - opened, 0)
            self.assertTrue(re.search(r'[a-z]{3,}', text[max(0, opened - 80):opened]))

    def test_clause_wherever_the_steel_benchmark_is_named(self):
        text = texts(part(page()))[0]
        sents = re.split(r'(?<=\.)\s', text)
        named = [s for s in sents if re.search(r'steel|pilot mill|TR-BOE20', s)]
        self.assertTrue(named)
        for i, s in enumerate(sents):
            if re.search(r'steel|pilot mill|TR-BOE20', s):
                self.assertIn(benchmarks.OTHER_METAL_CLAUSE, ' '.join(sents[i:i + 2]))
        top = part(page())
        top = top[top.index('<div class="top">'):top.index('<details')]
        self.assertIn(brep._e(benchmarks.steel_law_sentence()), top)
        # where a speed law is named, so is the steel sentence (once per part)
        self.assertIn('placeholder law', texts(top)[0])


class TodaysDemoTests(unittest.TestCase):
    def test_the_top_of_the_committed_result(self):
        r = json.loads((ART / 'along-coil-demo.result.json').read_text(encoding='utf-8'))
        t = texts(part(page(r)))[0]
        self.assertIn('lowest speed with a state is 4 m/s', t)
        self.assertIn('refused by the roll-gap model at 0.3, 1 and 2 m/s', t)
        self.assertIn('against the ±5 % tolerance', t)
        self.assertIn('with the gap open, the gauge leaves it between 10 % and 25 % of the entry '
                      'tension', t)
        self.assertIn('56.7 kW against the main-drive power curve of 650 kW (entered)', t)


class WithoutTheBlockTests(unittest.TestCase):
    def test_results_without_the_block_have_no_part_or_style(self):
        for f in sorted(ART.glob('*.result.json')):
            # SPEC30 package 13: the machine-today example carries the block too
            if f.name.startswith(('along-coil', 'recipe-demo', 'product-survey',
                                  'machine-today')):
                continue
            r = json.loads(f.read_text(encoding='utf-8'))
            html = brep.render_band_report(r)
            self.assertNotIn('<div class="acp">', html)
            self.assertNotIn(brep.CSS5, html)

    def test_absent_and_not_supplied_render_the_same(self):
        r = demo()
        r['setup_check']['along_coil'] = {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                                          'reason': 'setup_check.along_coil is null or absent'}
        a = brep.render_band_report(r)
        del r['setup_check']['along_coil']
        self.assertEqual(a, brep.render_band_report(r))
        self.assertNotIn(brep.CSS5, a)
        self.assertIn(brep.CSS4, a)

    def test_the_part_and_its_style_with_the_block(self):
        html = page()
        self.assertEqual(html.count('<div class="acp">'), 1)
        self.assertIn(brep.CSS5, html)
        self.assertLess(html.index('Set-up check: the closest limits'),
                        html.index('<div class="acp">'))

    def test_failed_block_is_one_line(self):
        r = demo()
        r['setup_check']['along_coil'] = {'status': 'FAILED', 'error': 'broken'}
        html = part(page(r))
        self.assertIn('failed: broken', html)
        self.assertNotIn('<details', html)

    def test_set_up_path_result_renders_the_part(self):
        r = demo()
        r['path'] = 'setup'
        html = brep.render_band_report(r)
        self.assertTrue(html.startswith('<!doctype html>'))
        self.assertIn('<h1>Set-up check</h1>', html)
        self.assertEqual(html.count('<div class="acp">'), 1)
        self.assertIn(brep.CSS5, html)
        self.assertEqual(part(html), part(page()))


if __name__ == '__main__':
    unittest.main()
