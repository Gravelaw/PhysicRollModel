"""SPEC27 package 6: the part "Recipe" of the set-up report, rendered from the committed recipe demo
(``artifacts/band_diagnosis/recipe-demo.result.json``; no engine run, well under 20 s).

What is checked: the not-a-verdict statement opens the part; the proposed passes, the recipe at a
glance (one row per family of the settings that recur across the states, the ten states as
columns, "not applicable" where a family does not belong to a state), the list of every cell per
state, the plant's values beside the tool's and the out-of-scope list are there and read the record's own
values and words; every cell status and every comparison status renders its words and its mark
from the same status (L17); a refused friction end reads "no value" and is never filled from the
other end (L15); no engine token, no empty word, no verdict in the part's text, an input key only
in parentheses after a plain name; a result without the recipe renders exactly as before (the
part and its style are the only difference, and every other committed report has neither).
"""
import copy
import json
import re
import unittest
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from physicroll import band_process as bproc
from physicroll import band_report as brep
from physicroll import bite_tribology as bt
from physicroll import recipe_record as rr
from physicroll.band_plain import FORBIDDEN
from tests import before_a12

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
CODE = re.compile(r'\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b')
KEY_PATH = re.compile(r'\b[a-z_0-9]+(?:\.[a-z_0-9]+)+\b')
NULLS = re.compile(r'\b(None|n/a|null|nan|NaN|inf)\b')
VERDICTS = re.compile(r'\b(pass/fail|OK to run|OK|safe|will be rejected|will not be rejected|'
                      r'acceptable|unacceptable|approved|wrong|should|correct|use the proposal)\b',
                      re.IGNORECASE)
R = {}


def demo():
    if 'r' not in R:
        R['r'] = json.loads((ART / 'recipe-demo.result.json').read_text(encoding='utf-8'))
    return copy.deepcopy(R['r'])


def page(r=None):
    if r is None:
        if 'html' not in R:
            R['html'] = brep.render_band_report(demo())
        return R['html']
    return brep.render_band_report(r)


def part(html):
    a = html.index('<div class="rcp">')
    return html[a:html.index('<details class="how"><summary>How to read this part', a)]


def block(r):
    return r['setup_check']['recipe']


class _Text(HTMLParser):
    """The visible text of a fragment (attributes, such as a hover reason, are not text)."""

    def __init__(self):
        super().__init__()
        self.text = []

    def handle_data(self, data):
        self.text.append(data)


def text(fragment):
    p = _Text()
    p.feed(fragment)
    return re.sub(r'\s+', ' ', ' '.join(p.text).replace(' ', ' '))


def cell_text(fragment):
    return text(fragment).strip()


def matrix(html):
    """(heads, {row name: [cell html per state]}) of the recipe at a glance (a row of one cell
    for every state holds that one cell)."""
    t = html[html.index('<table class="rcg">'):]
    t = t[:t.index('</table>')]
    heads = re.findall(r'<th scope="col"[^>]*>(.*?)</th>', t)
    rows = {}
    for tr in re.findall(r'<tr>(<th scope="row">.*?)</tr>', t, flags=re.S):
        name = re.match(r'<th scope="row">(.*?)(?:<span|</th>)', tr).group(1)
        rows[unescape(name)] = re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S)
    return heads, rows


def tds(html):
    """{row name: [td opening tag per state]} of the recipe at a glance."""
    t = html[html.index('<table class="rcg">'):]
    t = t[:t.index('</table>')]
    out = {}
    for tr in re.findall(r'<tr>(<th scope="row">.*?)</tr>', t, flags=re.S):
        name = re.match(r'<th scope="row">(.*?)(?:<span|</th>)', tr).group(1)
        out[unescape(name)] = re.findall(r'<td[^>]*>', tr)
    return out


def cells_of(st):
    return [c for c in st['cells'] if c['quantity_id'] != 'weakest']


class FirstScreenTests(unittest.TestCase):
    def test_statement_first(self):
        p = part(page())
        self.assertTrue(p.startswith('<div class="rcp"><h3>Recipe</h3><div class="top">'
                                     f'<p class="stmt">{brep._e(rr.STATEMENT)}</p>'))
        self.assertEqual(block(demo())['record']['statement'], rr.STATEMENT)

    def test_the_part_comes_first_in_the_set_up_part(self):
        html = page()
        sc = html.index('<section class="sc">', html.index('<div class="appendices">'))
        self.assertEqual(html.index('<div class="rcp">'), html.index('</h2>', sc) + 5)
        self.assertLess(html.index('<div class="rcp">'), html.index('<div class="acp">'))
        self.assertEqual(html.count('<div class="rcp">'), 1)

    def test_the_search_words_are_the_block_s(self):
        p = part(page())
        top = p[:p.index('</div>')]
        for t in block(demo())['search']['sentences']:
            self.assertIn(brep._e(t), top)
        self.assertNotIn('<details', top)

    def test_out_of_scope_list(self):
        p = part(page())
        oos = p[p.index('<div class="oos">'):]
        self.assertIn('Not covered by the recipe', oos)
        for t in rr.OUT_OF_SCOPE:
            self.assertIn(brep._e(t), oos)
        self.assertEqual(block(demo())['record']['out_of_scope'], list(rr.OUT_OF_SCOPE))


class ProposedPassesTests(unittest.TestCase):
    def test_overview_reads_the_run_rows(self):
        p = part(page())
        t = p[p.index('<table class="rco rck">'):]
        t = t[:t.index('</table>')]
        rows = re.findall(r'<tr>(<td.*?)</tr>', t)
        passes = block(demo())['passes']
        self.assertEqual(len(rows), len(passes))
        self.assertEqual(len(passes), 4)          # 6 before SPEC29 A14
        for tr, ps in zip(rows, passes):
            cells = [cell_text(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', tr)]
            by = {c['id']: c for c in ps['rows']}
            self.assertTrue(cells[0].startswith(ps['label'].split(' ')[0]))
            self.assertEqual(cells[2], rr.value_words(by['run.reduction']))
            self.assertEqual(cells[6], rr.value_words(by['run.roll_force']))
            self.assertEqual(cells[8], rr.value_words(by['run.strip_exit_temperature']))
            g = by['run.gauges']['value']
            self.assertEqual(cells[1], f'{rr._q(g["entry_thickness_m"], "m")} → '
                                       f'{rr._q(g["exit_thickness_m"], "m")}')

    def test_each_proposed_value_names_what_set_it(self):
        """L27: a proposed gauge, speed or tension shows what bound it."""
        p = part(page())
        for ps, sp in zip(block(demo())['passes'], block(demo())['search']['passes']):
            for c in ps['rows']:
                b = c.get('binds')
                if b and c['quantity_id'] != 'weakest':
                    self.assertIn(brep._e(b['what'][:1].upper() + b['what'][1:]), p)
            for t in sp['sentences']:
                self.assertIn(brep._e(t), p)

    def test_room_and_status_agree(self):
        """The chip of a run row and the room beside it come from the same margin: a tension
        moved onto a reel end reads at the limit, as "close"."""
        p = part(page())
        self.assertIn('none: at the limit', p)
        i = p.index('none: at the limit')
        row = p[i:p.index('</tr>', i)]
        self.assertIn('k-close', row)
        self.assertIn('at the limit, which counts as within it', row)


class FamilyMappingTests(unittest.TestCase):
    """The families of the recipe at a glance are data of the record (for the app as well)."""

    def test_every_mapped_cell_is_a_cell_of_the_record_in_a_state_of_its_family(self):
        fams = {f: states for f, _, _, states in rr.FAMILIES}
        self.assertEqual(len(fams), len(rr.FAMILIES))
        spec = {rr.cell_id(c[0], c[1], c[2], c[3]): c for c in rr.CELLS}
        self.assertEqual(len(spec), len(rr.CELLS))          # one id per cell
        for cid, fam in rr.CELL_FAMILY.items():
            self.assertIn(cid, spec)
            self.assertIn(fam, fams)
            self.assertIn(spec[cid][0], fams[fam], cid)
        for fam in list(rr.FAMILY_PART) + list(rr.EVERY_STATE_FAMILIES):
            self.assertIn(fam, fams)

    def test_no_cell_in_two_families(self):
        """A cell id maps to one family (a dict cannot hold two); the families are told apart
        by id alone, and the weakest margin and the state-specific cells are in none."""
        st = next(iter(block(demo())['states'].values()))
        ids = [c['id'] for c in st['cells']]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIsNone(rr.cell_family({'id': 'run.weakest'}))
        self.assertIsNone(rr.cell_family({'id': 'tail.tail_pinching'}))

    def test_every_family_row_has_two_states_filled_on_the_demo(self):
        st = next(iter(block(demo())['states'].values()))
        got = {}
        for c in cells_of(st):
            f = rr.cell_family(c)
            if f:
                got.setdefault(f, set()).add(c['state'])
        for f, _, _, states in rr.FAMILIES:
            n = len(states) if f in rr.EVERY_STATE_FAMILIES else len(got.get(f, ()))
            self.assertGreaterEqual(n, 2, f)


class StateTableTests(unittest.TestCase):
    def test_states_as_columns_in_order(self):
        heads, rows = matrix(part(page()))
        self.assertEqual(len(heads), 1 + len(rr.STATES))
        self.assertEqual([unescape(h).lower() for h in heads[1:]],
                         [brep.RC_STATE_SHORT[s] for s, _, _ in rr.STATES])
        for name, cells in rows.items():
            self.assertEqual(len(cells), 1 if name == 'Coolant and spray' else len(rr.STATES))

    def test_one_row_per_family_in_order(self):
        _, rows = matrix(part(page()))
        self.assertEqual(list(rows), [brep._rc_cap(n) for _, n, _, _ in rr.FAMILIES])
        self.assertLessEqual(len(rows), 14)

    def test_each_glance_cell_is_its_family_s_value_not_applicable_or_blank(self):
        st = next(iter(block(demo())['states'].values()))
        order = [s for s, _, _ in rr.STATES]
        got = {}
        for c in cells_of(st):
            f = rr.cell_family(c)
            if f:
                got.setdefault(f, {}).setdefault(c['state'], []).append(c)
        rows, opens = matrix(part(page()))[1], tds(part(page()))
        n_na = 0
        for f, name, _, states in rr.FAMILIES:
            if f in rr.EVERY_STATE_FAMILIES:
                self.assertIn(f'colspan="{len(order)}"', opens[brep._rc_cap(name)][0])
                continue
            for s, h, tag in zip(order, rows[brep._rc_cap(name)], opens[brep._rc_cap(name)]):
                with self.subTest(family=f, state=s):
                    if s not in states:
                        n_na += 1
                        self.assertIn('class="na"', tag)
                        self.assertEqual(cell_text(h), 'not applicable')
                    elif s not in got[f]:
                        self.assertIn('class="nc"', tag)
                        self.assertEqual(cell_text(h), '')
                    else:
                        self.assertTrue(cell_text(h))
                        self.assertNotIn('not applicable', cell_text(h))
        self.assertGreater(n_na, 10)
        self.assertIn('not applicable</span>: the setting does not belong to that state',
                      part(page()))

    def test_values_read_from_the_record(self):
        st = next(iter(block(demo())['states'].values()))
        by = {c['id']: c for c in st['cells']}
        _, rows = matrix(part(page()))
        order = [s for s, _, _ in rr.STATES]
        at = {s: i for i, s in enumerate(order)}
        self.assertEqual(cell_text(rows['Strip speed'][at['threading']]),
                         rr._q(by['threading.thread_speed']['value'], 'm/s'))
        self.assertEqual(cell_text(rows['Strip speed'][at['tail']]),
                         rr._q(by['tail.tail_speed_length']['value']['speed_m_s'], 'm/s'))
        self.assertEqual(cell_text(rows['Rate of speed change'][at['ramp_up']]),
                         rr._q(by['ramp_up.ramp_rate']['value']['rate_m_s2'], 'm/s²'))
        self.assertEqual(cell_text(rows['Entry tension, as unwind reel force'][at['run']]),
                         rr._q(by['run.entry_tension']['value']['reel_force_n'], 'N'))
        force = cell_text(rows['Roll force'][at['threading']])
        held = by['threading.roll_force']['by_end']['friction_held']['value']
        self.assertTrue(force.startswith(f'held: {rr._q(held, "N")}'), force)
        torque = cell_text(rows['Unwind reel motor torque'][at['ramp_up']])
        v = {p: rr._q(by[f'ramp_up.reel_torque.unwind.{p}']['value'], 'N m')
             for p in ('start', 'end')}
        if v['start'] == v['end']:                       # said once
            self.assertIn(f'start and end: {v["start"]}', torque)
        else:
            for point in v:
                self.assertIn(f'{point}: {v[point]}', torque)
        self.assertIn('at the start and at the end', part(page()))
        pts = [c for c in st['cells'] if c['id'] == 'ramp_up.largest_force']
        self.assertTrue(pts)
        self.assertIn('the largest during the ramp', part(page()))

    def test_every_cell_once_in_the_lists(self):
        st = next(iter(block(demo())['states'].values()))
        p = part(page())
        shown = cells_of(st)
        self.assertEqual(len(st['cells']), 86)
        lst = p[p.index('<div class="rcl">'):]
        lst = lst[:lst.index('<details class="acd">')]
        self.assertEqual(lst.count('<li>'), len(shown))
        for c in shown:
            self.assertIn(brep._e(brep._rc_cap(c['plain_name'])), lst)
        summaries = re.findall(r'<details class="rcl-s"( open)?>', lst)
        self.assertEqual(summaries[0], ' open')
        self.assertEqual(summaries[1:], [''] * (len(summaries) - 1))
        self.assertEqual(len(summaries), len({c['state'] for c in shown}))
        for c in st['cells']:
            self.assertIn(brep._e(c['sentence']), p)
        self.assertIn(f'Every cell in words, with its limit and reason ({len(st["cells"])})', p)
        self.assertLess(p.index('<table class="rcg">'), p.index('<div class="rcl">'))

    def test_a_refused_end_is_never_filled(self):
        """L15: an end the roll-gap model refuses reads "no value" (in the lists with its reason
        as the hover text), never a number of the other end beside its name."""
        p = part(page())
        lst = p[p.index('<div class="rcl">'):]
        refused = 0
        for m in re.finditer(r'<span class="rf" title="([^"]*)">([^<]*)</span>', lst):
            refused += 1
            self.assertTrue(m.group(1))
            self.assertTrue(m.group(2).endswith(': no value'), m.group(2))
        self.assertGreater(refused, 10)
        _, rows = matrix(p)
        c = rows['Roll force'][0]
        self.assertIn('placeholder law: no value', cell_text(c))
        self.assertIn('<span class="ln rf">', c)

    def test_every_cell_status_renders_its_words_and_mark(self):
        st = next(iter(block(demo())['states'].values()))
        for status in rr.STATUSES:
            c = dict(st['cells'][0], status=status, reason='a stated reason', by_end=None)
            for h in (brep._rc_cell_html(c, st['end_words']),
                      brep._rc_glance_cell(c, 'strip_speed')):
                kind = brep.RC_CELL_KIND[status]
                if status == 'COMPUTED':
                    self.assertEqual(cell_text(h), '0.3 m/s')
                    continue
                self.assertIn(rr.STATUS_WORDS[status], cell_text(h))
                self.assertIn(brep._SC_MARK[kind], h)
                self.assertIn('title="a stated reason"', h)
        for k in rr.STATUSES:
            self.assertIn(k, brep.RC_CELL_KIND)

    def test_demo_cells_have_the_mark_of_their_status(self):
        st = next(iter(block(demo())['states'].values()))
        n = st['counts']['by_status']
        p = part(page())
        fam = [c for c in cells_of(st) if rr.cell_family(c)]
        self.assertEqual(len(re.findall(r'<td[^>]*class="c-no_comparison"', p)),
                         sum(c['status'] == 'NO_MODEL' for c in fam))
        self.assertEqual(len(re.findall(r'<td[^>]*class="c-not_assessed"', p)),
                         sum(c['status'] == 'NEEDS_INPUT' for c in fam))
        lst = p[p.index('<div class="rcl">'):]
        self.assertEqual(lst.count(rr.STATUS_WORDS['NO_MODEL'] + '</span>'), n['NO_MODEL'])
        self.assertEqual(lst.count(rr.STATUS_WORDS['NEEDS_INPUT'] + '</span>'),
                         n['NEEDS_INPUT'])
        for k, v in n.items():
            self.assertIn(f'{v} {rr.STATUS_WORDS[k]}', p)

    def test_an_entered_or_published_limit_heads_its_row(self):
        p = part(page())
        _, rows = matrix(p)
        t = p[p.index('<table class="rcg">'):]
        self.assertIn('The mill&#x27;s maximum roll force of 5.97 MN (entered)', t)
        self.assertIn('The published coil limit of 80 °C (published)', t)
        # a limit the tool computes itself (the set tension of a reel) does not head a row
        heads = re.findall(r'<th scope="row">(.*?)</th>', p)
        self.assertFalse([h for h in heads if 'computed by the tool' in h])


class FrictionCurveRefusalTests(unittest.TestCase):
    """A pass under study whose forward slip lies outside the range the friction-against-speed
    curve is formed for (the demo's last proposed pass, 0.432) has the curve refused with its own
    status and reason, never FAILED; its readers take no slope from it."""

    def test_the_limit_is_the_curve_s_own_range(self):
        lim = bt.CURVE_FORWARD_SLIP_LIMIT
        self.assertEqual(lim, 0.4)
        lub, fin, clo = bproc.tribology_objects(demo()['inputs']['tribology'])
        kw = dict(exit_speeds_m_s=[1.0, 10.0], entry_thickness_m=30e-6, exit_thickness_m=18e-6,
                  contact_radius_m=0.135, plane_strain_yield_pa=2e8, back_tension_pa=3e7,
                  inlet_temperature_k=313.15, thermal_correction=False)
        with self.assertRaisesRegex(ValueError, 'forward_slip_fraction must be <='):
            bt.friction_speed_curve(lub, fin, clo, forward_slip_fraction=lim + 0.01, **kw)
        x = bproc.friction_curve_not_formed(0.432)
        self.assertEqual(x['status'], 'NOT_ASSESSABLE')
        self.assertFalse(x['not_supplied'])
        self.assertEqual(x['forward_slip_range'], [-lim, lim])
        self.assertIn('0.432', x['reason'])
        self.assertIn('-0.4 to 0.4', x['reason'])

    def test_the_demo_reads_not_assessable_with_its_reason(self):
        r = before_a12.result('recipe-demo')     # the mattress model's forward slip of 0.4
        fc = r['process']['friction_speed_curve']
        self.assertEqual(fc['status'], 'NOT_ASSESSABLE')
        self.assertAlmostEqual(fc['forward_slip_fraction'], r['bite']['forward_slip_fraction'])
        self.assertGreater(abs(fc['forward_slip_fraction']), bt.CURVE_FORWARD_SLIP_LIMIT)
        self.assertNotIn('points', fc)
        speed = r['foil_gauge_control']['speed']
        self.assertIsNone(speed['dh_du_m_per_m_s'])
        self.assertEqual(speed['reason'], 'not formed: ' + fc['reason'])
        self.assertIn('Friction-speed curve not assessable: ' + brep._e(fc['reason']),
                      brep.render_band_report(r))
        # with the half-space model the slip is inside the curve's range
        fc = demo()['process']['friction_speed_curve']
        self.assertLess(abs(fc['forward_slip_fraction']), bt.CURVE_FORWARD_SLIP_LIMIT)
        self.assertIn('points', fc)


class ComparisonTests(unittest.TestCase):
    def test_the_eight_cells(self):
        cmp_ = block(demo())['comparison']
        self.assertEqual(len(cmp_['cells']), 8)
        self.assertEqual([e['status'] for e in cmp_['cells']],
                         ['INSIDE_WINDOW'] * 2 + ['NO_WINDOW_COMPARED_WITH_THE_PROPOSAL'] * 6)
        p = part(page())
        t = p[p.index('<table class="rcc rck">'):]
        t = t[:t.index('</table>')]
        rows = re.findall(r'<tr>(<td.*?)</tr>', t, flags=re.S)
        self.assertEqual(len(rows), 8)
        for tr, e in zip(rows, cmp_['cells']):
            cells = re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S)
            self.assertEqual(cell_text(cells[1]), rr._q(e['value'], e['words_unit']))
            self.assertIn(rr.STATUS_PLAIN[e['status']], cell_text(cells[3]))
            self.assertIn(f'k-{brep.RC_CMP_KIND[e["status"]]}', cells[3])

    def test_every_comparison_status_renders(self):
        e0 = block(demo())['comparison']['cells'][0]
        for st in rr.COMPARISON_STATUSES:
            e = dict(e0, status=st, reason='a stated reason')
            if st == 'OUTSIDE_WINDOW':
                e['window'] = {'limits': [dict(x, plant_within=False)
                                          for x in e0['window']['limits']]}
            h = brep._rc_cmp_status(e)
            self.assertIn(brep._e(rr.STATUS_PLAIN[st]), h)
            self.assertIn(f'k-{brep.RC_CMP_KIND[st]}', h)
            if st in ('INSIDE_WINDOW', 'OUTSIDE_WINDOW'):
                self.assertIn('from the entered bending range', h)
            else:
                self.assertIn('a stated reason', h)

    def test_run_rows_and_sentences(self):
        cmp_ = block(demo())['comparison']
        p = part(page())
        for t in cmp_['sentences']:
            self.assertIn(brep._e(t), p)
        for r in cmp_['run_rows']:
            self.assertIn(f'<summary>{brep._e(r["sentence"])}</summary>', p)

    def test_no_comparison_no_table(self):
        r = demo()
        block(r)['comparison'] = {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                                  'reason': 'setup_check.recipe.plant is null or absent'}
        p = part(page(r))
        self.assertNotIn('Your recipe values', p)
        self.assertNotIn('<table class="rcc', p)


class TextTests(unittest.TestCase):
    def test_visible_text_is_plain(self):
        for r in (demo(), dict(demo(), path='setup')):
            t = text(part(page(r)))
            self.assertIsNone(CODE.search(t), CODE.search(t))
            self.assertIsNone(NULLS.search(t), NULLS.search(t))
            self.assertIsNone(VERDICTS.search(t), VERDICTS.search(t))
            low = t.lower()
            for w in FORBIDDEN:
                self.assertNotIn(w, low)

    def test_key_paths_only_in_parentheses_after_a_plain_name(self):
        t = text(part(page()))
        for m in KEY_PATH.finditer(t):
            if re.fullmatch(r'[\d.]+', m.group(0)):
                continue
            before = t[:m.start()]
            self.assertGreater(before.count('('), before.count(')'), m.group(0))
            opened = before.rindex('(')
            self.assertTrue(re.search(r'[a-z]{3,}', t[max(0, opened - 80):opened]))

    def test_no_share_of_a_limit_above_100_percent(self):
        t = text(part(page()))
        for m in re.finditer(r'(-?[\d.]+) % of the limit', t):
            self.assertLessEqual(abs(float(m.group(1))), 100.0, m.group(0))


class StatesOfTheBlockTests(unittest.TestCase):
    def test_failed_and_not_supplied(self):
        r = demo()
        block(r).clear()
        block(r).update({'status': 'FAILED', 'error': 'broken'})
        p = part(page(r))
        self.assertIn(brep._e(rr.STATEMENT), p)
        self.assertIn('failed: broken', p)
        self.assertNotIn('<table', p)
        r = demo()
        block(r)['states'] = {'status': 'FAILED', 'error': 'no table'}
        block(r)['passes'] = {'status': 'FAILED', 'error': 'no rows'}
        p = part(page(r))
        self.assertIn('The state table: failed: no table', p)
        self.assertIn('The run rows of the passes: failed: no rows', p)

    def test_search_not_proposed(self):
        r = demo()
        s = block(r)['search']
        s.update(status='NOT_FOUND_ON_THE_GRID', passes=[],
                 sentences=['No route of at most 8 passes was found on a grid of 36 steps.'])
        for p in block(r)['passes']:
            p['proposed'] = False
        html = part(page(r))
        self.assertIn('No route of at most 8 passes was found', html)
        self.assertIn('<h4>The passes</h4>', html)

    def test_check_entered_mode_has_no_search(self):
        r = demo()
        block(r)['search'] = {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                              'reason': 'the pass search runs with setup_check.recipe.mode '
                                        '"propose"'}
        html = part(page(r))
        self.assertIn(brep._e(rr.STATEMENT), html)
        self.assertNotIn('not supplied', html[:html.index('</div>')])


class WithoutTheRecipeTests(unittest.TestCase):
    def test_absent_and_not_supplied_render_as_before(self):
        """Without the recipe the page is the page with the recipe less the part and its style:
        nothing else moves."""
        r = demo()
        with_part = page(r)
        r['setup_check']['recipe'] = {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                                      'reason': 'setup_check.recipe is null or absent'}
        a = page(r)
        del r['setup_check']['recipe']
        self.assertEqual(a, page(r))
        self.assertNotIn(brep.CSS6, a)
        self.assertNotIn('<div class="rcp">', a)
        self.assertEqual(a, with_part.replace(brep.CSS6, '').replace(part(with_part), ''))

    def test_other_committed_reports_have_no_part_or_style(self):
        for f in sorted(ART.glob('*.result.json')):
            if f.name.startswith(('recipe-demo', 'product-survey')):
                continue
            r = json.loads(f.read_text(encoding='utf-8'))
            html = brep.render_band_report(r)
            self.assertNotIn('<div class="rcp">', html, f.name)
            self.assertNotIn(brep.CSS6, html, f.name)

    def test_committed_report_is_the_rendered_result(self):
        html = (ART / 'recipe-demo.report.html').read_text(encoding='utf-8')
        self.assertEqual(part(html), part(page()))
        self.assertIn(brep.CSS6, html)

    def test_set_up_path_result_renders_the_part(self):
        r = demo()
        r['path'] = 'setup'
        html = brep.render_band_report(r)
        self.assertIn('<h1>Set-up check</h1>', html)
        self.assertEqual(part(html), part(page()))
        self.assertIn(brep.CSS6, html)


if __name__ == '__main__':
    unittest.main()
