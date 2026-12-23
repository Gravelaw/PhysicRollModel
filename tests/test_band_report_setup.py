"""SPEC24 package 9: the set-up part of the HTML report, rendered from the committed demo result
(no engine run; well under 30 s).

What is checked: every row status renders its words and its colour class from the same status
(L17); every window status renders its own words, none of which reads as a clean window; a
setting with two friction ends renders both ends by name, below the once-per-pass sentence on
the ends; bars agree with their labels; no engine token, no forbidden word and no verdict in the
part's text; the roll model's internal estimate names only inside the provenance lines; the
budget row carries its condition; a result without the section renders as before.
"""
import copy
import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

from physicroll import band_report as brep
from physicroll import reject_register as rr
from physicroll.band_plain import FORBIDDEN

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
OLDER = ('battery-foil-demo', 'bearing-order-demo', 'lengthwise-bands-demo', 'mill-data-demo',
         'realistic-header-demo', 'thin-gauge-chatter-demo')
ENGINE_TOKEN = re.compile(r'\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b|\b[a-z]+(?:_[a-z0-9]+)+\b'
                          r'|\b[a-z_]+\.[a-z_]+\b')
NULLS = re.compile(r'\b(None|n/a|null|nan)\b')
VERDICTS = re.compile(r'\b(pass/fail|OK to run|OK|safe|will be rejected|will not be rejected)\b')
R = {}


def demo():
    if 'r' not in R:
        R['r'] = json.loads((ART / 'setup-check-demo.result.json').read_text(encoding='utf-8'))
        R['html'] = brep.render_band_report(R['r'])
    return R['r'], R['html']


def part(html):
    """The set-up part whole: what stands before the appendices, then what stands in them
    (issue 88)."""
    return ''.join(re.findall(r'<section class="sc">.*?</section>', html, re.S))


class _Text(HTMLParser):
    """The visible text of a fragment, split into the provenance lines and the rest."""
    VOID = ('br', 'col', 'path', 'rect', 'circle', 'img', 'input', 'meta')

    def __init__(self):
        super().__init__()
        self.stack, self.text, self.prov = [], [], []

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        cls = (dict(attrs).get('class') or '').split()
        self.stack.append(bool('prov' in cls or (self.stack and self.stack[-1])))

    def handle_endtag(self, tag):
        if tag not in self.VOID:
            self.stack.pop()

    def handle_data(self, data):
        (self.prov if self.stack and self.stack[-1] else self.text).append(data)


def texts(fragment):
    p = _Text()
    p.feed(fragment)
    return ' '.join(p.text), ' '.join(p.prov)


def row(status, **kw):
    r = {'status': status, 'class_id': 'mill_force', 'group': 'pass_and_mill',
         'plain_name': 'Roll force against the mill\'s maximum', 'value': 1.0e6,
         'value_unit': 'N', 'limit': 2.0e6, 'limit_unit': 'N', 'limit_kind': 'maximum',
         'limit_origin': 'entered', 'margin': 1.0e6, 'margin_fraction': 0.5,
         'limit_source': {'standard': 'the data sheet', 'sources': [], 'read_tag': 'entered'},
         'sentence': f'A sentence for {status}.', 'reason': ''}
    r.update(kw)
    return r


class RowStatusTests(unittest.TestCase):
    KIND = {'WITHIN_LIMIT': 'within', 'WITHIN_FOR_EVERY_ESTIMATE': 'within',
            'OUTSIDE_LIMIT': 'outside', 'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside',
            'DEPENDS_ON_THE_ESTIMATE': 'depends', 'DEPENDS_ON_THE_FRICTION_RANGE': 'depends'}

    def test_every_status_renders_its_words_and_colour_from_the_same_status(self):
        for st in rr.ROW_STATUSES:
            x = row(st)
            html = brep._sc_row_html(x, {}, 'P1', {})
            kind, words = brep.sc_status_words(x)
            want = self.KIND.get(st, 'not_assessed' if st in brep.SC_NOT_ASSESSED
                                 else 'no_comparison')
            self.assertEqual(kind, want, st)
            self.assertIn(f'<tr class="r-{kind} rm">', html, st)
            m = re.search(r'<span class="st k-(\w+)"><svg[^>]*>.*?</svg>([^<]*)</span>', html)
            self.assertEqual(m.group(1), kind, st)
            self.assertEqual(brep._e(words), m.group(2), st)
            self.assertTrue(m.group(2).startswith(brep._e(brep.SETUP_STATUS_WORDS[st])), st)
            t, _ = texts(html)
            self.assertIsNone(NULLS.search(t), st)

    def test_close_is_amber_with_its_words_and_at_the_limit_is_said(self):
        x = row('WITHIN_LIMIT', margin=0.05e6, margin_fraction=0.025)
        self.assertEqual(brep.sc_status_words(x),
                         ('close', 'within the limit, less than 10 % of the limit left'))
        x = row('WITHIN_LIMIT', margin=0.0, margin_fraction=0.0)
        self.assertEqual(brep.sc_status_words(x)[1],
                         'within the limit: at the limit, which counts as within it')
        x = row('WITHIN_FOR_EVERY_ESTIMATE', margin_fraction=0.5,
                margin_fraction_range=[0.05, 0.5])
        self.assertEqual(brep.sc_status_kind(x), 'close')

    def test_demo_rows_colour_and_words_agree(self):
        r, html = demo()
        p = part(html)
        rows = re.findall(r'<tr class="r-(\w+) rm">(.*?)</tr>', p)
        self.assertGreater(len(rows), 100)
        for kind, body in rows:
            m = re.search(r'<span class="st k-(\w+)">', body)
            self.assertEqual(m.group(1), kind)
        every = [x for q in r['setup_check']['passes'] for x in q['rows']]
        for x in every:
            kind, words = brep.sc_status_words(x)
            self.assertIn(f'<span class="st k-{kind}">', p)
            self.assertIn(brep._e(words), p)

    def test_a_reason_code_never_reaches_the_page(self):
        x = row('NOT_ASSESSABLE', reason='NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT', value=None,
                sentence='Chatter on F2: not assessable: the onset lies above 849 Hz. More.')
        cond = brep._sc_condition(x, {}, 'P1')
        self.assertEqual(cond, 'the onset lies above 849 Hz')


class DemoPartTests(unittest.TestCase):
    def test_first_screen_has_the_answer(self):
        r, html = demo()
        p = part(html)
        sc = r['setup_check']
        top = p[:p.index('</div>', p.index('<div class="top">'))]
        self.assertIn(brep._e(brep.SC_STATEMENT), top)
        self.assertEqual(top.count('<li>'), len(sc['passes']))
        for q in sc['passes']:
            self.assertIn(brep._e(q['pass_name']), top)
        self.assertIn('at a held screw position, no gauge control credited', top)
        self.assertLess(p.index('<div class="top">'), p.index('<details class="pass"'))
        opened = re.findall(r'<details class="pass"( open)?>', p)
        self.assertEqual(opened, [''] * (len(sc['passes']) - 1) + [' open'])

    def test_text_has_no_engine_token_forbidden_word_verdict_or_internal_name(self):
        _, html = demo()
        text, prov = texts(part(html))
        self.assertEqual(ENGINE_TOKEN.findall(text), [])
        for w in FORBIDDEN:
            self.assertNotIn(w, text.lower(), w)
        self.assertIsNone(VERDICTS.search(text))
        self.assertIsNone(NULLS.search(text))
        for w in ('pointwise', 'kernel', 'material.product'):
            self.assertNotIn(w, text, w)
        self.assertIn('pointwise level of the roll model', prov)
        self.assertIn('kernel level of the roll model', prov)
        for m in re.finditer(r'([\d.]+) % of the limit', text):
            self.assertLessEqual(float(m.group(1)), 100.0)

    def test_plain_names_of_the_estimates(self):
        r, html = demo()
        names = r['setup_check']['passes'][-1]['estimate_names']
        self.assertEqual(set(names), {'pointwise', 'kernel'})
        t = brep.sc_plain('303 kN per chock for the pointwise level of the roll model and 306 kN '
                          'per chock for the kernel level of the roll model', names)
        self.assertEqual(t, f'303 kN per chock {names["pointwise"]} and 306 kN per chock '
                            f'{names["kernel"]}')
        self.assertIn(brep._e(names['kernel']), part(html))

    def test_budget_row_carries_its_condition_and_margins_read_cleanly(self):
        r, html = demo()
        sc = r['setup_check']
        f2 = {x['class_id']: x for x in sc['passes'][-1]['rows']}
        cond = brep._sc_condition(f2['thickness'], sc, sc['passes'][-1]['label'])
        self.assertTrue(cond.startswith('at a held screw position, no gauge control credited'))
        # issue 88: these rows of the demo are not compared, so the margin words are read from
        # rows judged here with the demo's own values
        from physicroll import setup_check
        def judged(row, kind):
            return dict(row, **setup_check.judge([{'name': '', 'value': row['value'],
                                                   'limit': row['limit']}], kind))
        self.assertEqual([brep._sc_margin(f2[c]) for c in ('herringbone', 'skidding')], ['', ''])
        self.assertEqual(brep._sc_margin(judged(f2['herringbone'], 'maximum')),
                         'none: at the limit')
        s3 = {x['class_id']: x for x in sc['passes'][2]['rows']}
        self.assertIn('percentage points', brep._sc_margin(judged(s3['herringbone'], 'maximum')))
        self.assertEqual(brep._sc_margin(judged(f2['skidding'], 'minimum')),
                         'room 30.3 percentage points')
        cell = brep._sc_limit_cell(f2['mill_force'])
        self.assertEqual(re.sub('<[^>]+>', '', cell).count('entered'), 1)


class PartBTests(unittest.TestCase):
    def test_every_window_status_renders_its_own_words(self):
        clean = brep.SC_WINDOW['NO_MARGIN_USED_UP_IN_RANGE'][1]
        seen = set()
        for st, (kind, short, long) in brep.SC_WINDOW.items():
            chip = brep._sc_wchip(st)
            self.assertIn(f'class="ws {kind}"', chip)
            self.assertIn(brep._e(short), chip)
            self.assertNotIn(short, seen - {'not established'})
            seen.add(short)
            if st != 'NO_MARGIN_USED_UP_IN_RANGE':
                self.assertNotIn(clean, short + ' ' + long)
        self.assertIn('gap of the model', brep.SC_WINDOW['NO_LINK_IN_MODEL'][2])
        s = {'unit': 'm/s', 'kind': 'rel', 'value': 10.0}
        base = {'direction': 'lower', 'value': 10.0, 'range': [5.0, 15.0]}
        words = {}
        for st in brep.SC_WINDOW:
            w = dict(base, window_status=st, linear_change=1.0,
                     check={'between': [0.5, 1.6]})
            words[st] = brep._sc_amount(w, s, {})
        self.assertEqual(words['NO_LINK_IN_MODEL'], 'no window: a gap of the model')
        self.assertEqual(words['CHECK_STATE_LOST_A_ROW'], 'not established')
        self.assertEqual(words['NOT_ESTABLISHED'], 'not established')
        self.assertTrue(words['USED_UP_AMOUNT_NOT_KNOWN'].startswith('between about 0.5 m/s'))
        self.assertTrue(words['NO_MARGIN_USED_UP_IN_RANGE'].startswith('to the range end'))
        _, html = demo()
        p = part(html)
        for st in brep.SC_WINDOW:
            self.assertIn(brep._sc_wchip(st), p)          # the legend under the table

    def test_a_setting_with_two_ends_renders_both_named_below_the_ends_sentence(self):
        r, html = demo()
        p = part(html)
        sv = r['setup_check']['sensitivity']
        fe = sv['pass_statements'][0]['friction_ends']
        i_ends = p.index('<div class="ends">')
        self.assertLess(i_ends, p.index('<h4>What moves it</h4>'))
        self.assertLess(i_ends, p.index('<table class="wt">'))
        for name in fe['settings']:
            words = next(s['words'] for s in sv['passes'][0]['settings'] if s['name'] == name)
            i = p.index(f'<tr class="set2"><th scope="row">{brep._e(words)}</th>')
            nxt = p[i:p.index('<tr class="set2">', i + 1) if '<tr class="set2">' in p[i + 1:]
                    else len(p)]
            for end in fe['ends']:
                self.assertIn(f'<th scope="row" class="endn">'
                              f'{brep._e(brep.SC_END_WORDS[end])}</th>', nxt)

    def test_window_bars_hold_only_what_the_window_holds(self):
        r, _ = demo()
        sv = r['setup_check']['sensitivity']
        settings = {s['name']: s for s in sv['passes'][0]['settings']}
        drawn = 0
        for w in sv['windows']:
            s = settings[w['setting']]
            kind, near, far = brep.sc_window_extent(w, s)
            bar = brep.sc_window_bar([w], s)
            segs = re.findall(r'data-dir="(\w+)" data-kind="(\w+)" data-to="([^"]+)"', bar)
            if kind is None:
                self.assertEqual(segs, [], w['window_status'])
                continue
            drawn += 1
            self.assertEqual(segs[0][:2], (w['direction'], kind))
            self.assertEqual(float(segs[0][2]), near)
            amount = brep._sc_amount(w, s, {})
            if kind == 'end' and w['linear_change'] == 0:
                self.assertEqual(amount, 'none: a margin is at its limit')
            elif kind == 'end':
                self.assertIn(brep._sc_change(s, abs(w['linear_change'])), amount)
                self.assertIn('class="stop"', bar)
            elif kind == 'bracket':
                self.assertIn(brep._sc_change(s, far), amount)
                self.assertEqual(segs[1][1:], ('bracket_unknown', repr(far)))
            else:
                end = w['range'][1] if w['direction'] == 'raise' else w['range'][0]
                self.assertEqual(near, abs(end - w['value']))
                self.assertIn(brep._q(end, s['unit']), amount)
        self.assertGreater(drawn, 10)

    def test_move_bars_agree_with_their_labels(self):
        r, html = demo()
        p = part(html)
        for m in r['setup_check']['sensitivity']['moves']:
            mm = m['moved_most_by']
            cmax = max(abs(x['change_per_step']) for x in mm)
            for x in mm:
                bar = brep.sc_move_bar(x['change_per_step'], cmax)
                cls = 'more' if x['change_per_step'] > 0 else 'less'
                self.assertIn(f'class="{cls}"', bar)
                self.assertIn(f'data-change="{x["change_per_step"]!r}"', bar)
                self.assertIn(bar, p)
                width = float(re.search(r'width="([\d.]+)" height', bar.split('<rect')[1])
                              .group(1))
                self.assertAlmostEqual(width, (brep.SC_MOVE_W / 2 - 4)
                                       * abs(x['change_per_step']) / cmax, delta=0.06)
        self.assertEqual(brep.sc_move_bar(0.0, 1.0), '')


class WithoutTheSectionTests(unittest.TestCase):
    def test_older_demos_render_without_the_part_or_its_style(self):
        for name in OLDER:
            r = json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))
            html = brep.render_band_report(r)
            self.assertNotIn('<section class="sc">', html, name)
            self.assertNotIn('--ok-bg', html, name)
            bare = {k: v for k, v in r.items() if k != 'setup_check'}
            self.assertEqual(html, brep.render_band_report(bare), name)

    def test_a_failed_or_absent_section(self):
        self.assertEqual(brep._setup_check_block({}), '')
        self.assertEqual(brep._setup_check_block({'setup_check': {'not_supplied': True}}), '')
        out = brep._setup_check_block({'setup_check': {'status': 'FAILED', 'error': 'boom'}})
        self.assertIn('failed: boom', out)
        r, _ = demo()
        r2 = copy.deepcopy(r)
        r2['setup_check']['sensitivity'] = {'not_supplied': True}
        self.assertNotIn('Part B', brep._setup_check_block(r2))


CAPS_TOKEN = re.compile(r'\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b')


class NoCodeOnThePageTests(unittest.TestCase):
    """No status or reason code reaches the visible text of the part, for any class or status
    (the provenance lines aside)."""

    def test_demo_part(self):
        _, html = demo()
        text, _ = texts(part(html))
        self.assertEqual(CAPS_TOKEN.findall(text), [])

    def test_every_status_with_a_code_as_its_reason(self):
        r, _ = demo()
        sec = copy.deepcopy(r['setup_check'])
        for p in sec['passes']:
            for x, st in zip(p['rows'], list(rr.ROW_STATUSES) * 3):
                x['status'] = st
                x['reason'] = 'SOME_ENGINE_CODE'
        html = brep._setup_check_block({'setup_check': sec})
        text, _ = texts(html)
        self.assertEqual(CAPS_TOKEN.findall(text), [])

    def test_every_window_status(self):
        r, _ = demo()
        sec = copy.deepcopy(r['setup_check'])
        ws = sec['sensitivity']['windows']
        for w, st in zip(ws, list(brep.SC_WINDOW) * 5):
            w['window_status'] = st
        text, _ = texts(brep._setup_check_block({'setup_check': sec}))
        self.assertEqual(CAPS_TOKEN.findall(text), [])


class KissAndNoNumberRowsTests(unittest.TestCase):
    def test_kiss_row_reads_as_what_it_compares(self):
        r, html = demo()
        f2 = {x['class_id']: x for x in r['setup_check']['passes'][-1]['rows']}
        k = f2['roll_kiss']
        self.assertEqual(brep._sc_value(k), 'bending in use: 0 kN per chock')
        self.assertEqual(brep._sc_limit(k), 'the rolls clear above 241 to 244 kN per chock')
        self.assertEqual(brep._sc_margin(k), '241 to 244 kN per chock short')
        self.assertIn('computed by the tool', brep._sc_limit_cell(k))
        p = part(html)
        for x in [y for q in r['setup_check']['passes'] for y in q['rows']
                  if y['class_id'] == 'roll_kiss']:
            self.assertNotIn('of the limit', brep._sc_margin(x))
        i = p.index('Work rolls touching outside the strip on ', p.index('<h4>What moves it'))
        head = p[i:p.index('</th>', i)]                  # the "what moves it" heading
        self.assertIn('241 to 244 kN per chock short', head)
        self.assertNotIn('% of the limit', head)

    def test_a_check_without_a_number(self):
        r, _ = demo()
        f2 = {x['class_id']: x for x in r['setup_check']['passes'][-1]['rows']}
        m = f2['model_domain']
        self.assertEqual(brep._sc_value_cell(m), 'inside its range')
        self.assertIn('a check without a number', brep._sc_limit_cell(m))
        self.assertIn('needs your value', brep._sc_value_cell(f2['off_gauge_speed_change']))


class SetupPathReportTest(unittest.TestCase):
    """SPEC24 package 10 review: a result of the set-up path (as the app's set-up check runs
    it, one quick run of the typical foil mill with collector foil) renders a report: the
    sections the set-up path does not compute are left out and one line near the top says
    so, the set-up part comes first, no internal code in the visible text of the top and the
    set-up part, and no marker of a skipped section anywhere."""

    def test_set_up_path_result_renders(self):
        from physicroll import band_app, band_diagnosis as bd, band_plain as bpl
        from physicroll import band_process as bproc
        p = next(x for x in bpl.presets(band_app.load_worked_examples())
                 if x['id'] == 'foil_mill')
        a = bpl.answers_from_case(p['case'])
        a['values'].update(product='battery_collector_foil', doubled=False)
        a['way_in'] = 'setup'
        case, _ = bpl.apply_profile(bpl.case_from_answers(a, p), 'quick')
        r = bd.diagnose(case, path='setup')
        self.assertEqual(r['path'], 'setup')
        html = brep.render_band_report(r)
        self.assertIn(brep.SETUP_PATH_LEFT_OUT, html)
        self.assertLess(html.index(brep.SETUP_PATH_LEFT_OUT), html.index('<section class="sc">'))
        for left_out in ('The causes that fit best', 'What to check next', 'How much roll run-out'):
            self.assertNotIn(left_out, html)
        top = html[:html.index('<section class="sc">')]
        txt = texts(top[top.index('<body>'):])[0] + ' ' + texts(part(html))[0]
        self.assertEqual(ENGINE_TOKEN.findall(txt), [])
        self.assertIsNone(NULLS.search(txt))
        body = html[html.index('<body>'):]
        everything = re.sub(r'<[^>]+>', ' ', re.sub(r'<style.*?</style>', '', body, flags=re.S))
        self.assertNotIn(bproc.SETUP_PATH_REASON, everything)
        self.assertNotIn('NOT_COMPUTED', everything)


if __name__ == '__main__':
    unittest.main()
