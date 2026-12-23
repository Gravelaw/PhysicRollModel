"""SPEC28 package 9: the interactive tables (T1 to T11) and the set-up view choice, in a browser.

For each table every control its row of ``band_plain.RESULT_CONTROLS`` lists works by mouse and
by keyboard; sorting orders by the typed value of the summary, not by its words; a filter leaves
only rows of that kind; a downloaded CSV equals the CSV built here from the summary (R4); copy
works with and without a clipboard; the state survives a redraw and reopening the run; no page
scrolls sideways at 1366 or 390 px. The view choice ("Pass by pass", "The whole route", "Both")
asked in the run bar of the set-up path and changed on the result is kept for the run (after a
reload too), starts no run and is absent from a run stored before it (which opens as "Both"). The
pinned pass is shared between the whole route and the pass tabs. Dropping one control id from
``RESULT_CONTROLS`` hides that control and no other. Screenshots of every state the package
review asks for are written to ``BAND_TABLE_SHOTS`` (default: the browser out folder).
"""
import csv
import io
import json
import os
from pathlib import Path
import shutil

from physicroll import band_plain as bpl

from tests_browser.base import BrowserCase, OUT, VIEWPORTS

SHOTS = Path(os.environ.get('BAND_TABLE_SHOTS') or OUT)
NO_CLIPBOARD = "Object.defineProperty(navigator, 'clipboard', {value: undefined, configurable: true});"
OLD_RUN = '0' * 31 + '1'          # a set-up run stored before package 9 (summary revision 2)
OLDER_RUN = '0' * 31 + '2'        # ... and one stored before package 8 (no route matrix)


def shot(page, name, full_page=False, at=None):
    """A screenshot of the window; ``at``: scroll that element to just below the result bar."""
    SHOTS.mkdir(parents=True, exist_ok=True)
    if at:
        page.evaluate("""s => { const e = document.querySelector(s); if (!e) { return; }
            window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 64); }""", at)
    page.screenshot(path=str(SHOTS / f'{name}.png'), full_page=full_page)


def control_listed(cid, table):
    return any(c['id'] == cid and table in c['tables'] for c in bpl.RESULT_CONTROLS)


def row_share(r):
    n = r.get('num') or {}
    lo, hi = n.get('share_lo'), n.get('share_hi')
    if lo is not None and hi is not None:
        return min(lo, hi)
    return lo if lo is not None else hi


def stable_sort(items, key, desc=False):
    """The page's sortBy: numbers first (ascending, or descending), the rest after in order."""
    with_v = [(i, x, key(x)) for i, x in enumerate(items)]
    nums = [t for t in with_v if isinstance(t[2], (int, float))]
    rest = [t for t in with_v if not isinstance(t[2], (int, float))]
    nums.sort(key=lambda t: (-t[2] if desc else t[2], t[0]))
    return [t[1] for t in nums + rest]


def read_csv(download):
    data = Path(download.path()).read_bytes()
    assert data.startswith(b'\xef\xbb\xbf'), 'no byte-order mark'
    text = data.decode('utf-8-sig')
    assert '\r\n' in text
    return list(csv.reader(io.StringIO(text)))


class TableCase(BrowserCase):
    engine_demo = 'setup-check-demo'

    @classmethod
    def prepare_runs(cls, root, ids):
        # two set-up runs as an older app stored them: without view_pref, one with a revision-2
        # summary (no room_share, no friction_ends), one with a revision-1 summary (no route
        # matrix at all)
        src = root / ids['setup-check-demo']
        for rid, rev in ((OLD_RUN, 2), (OLDER_RUN, 1)):
            folder = root / rid
            shutil.copytree(src, folder)
            meta = json.loads((folder / 'meta.json').read_text(encoding='utf-8'))
            meta.update(id=rid, name=f'older run (revision {rev})', created='2026-01-02T00:00:00Z')
            meta.pop('view_pref', None)
            (folder / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
            s = json.loads((folder / 'summary.json').read_text(encoding='utf-8'))
            s['schema_revision'] = rev
            for p in (s.get('setup_sensitivity_view') or {}).get('windows') or []:
                for st in p['settings']:
                    (st.get('num') or {}).pop('room_share', None)
                    for r in st['rows']:
                        for d in r['directions']:
                            (d.get('num') or {}).pop('room_share', None)
            if rev == 1:
                s.pop('schema_revision')
                s['setup_view'].pop('route_matrix')
                s['setup_view'].pop('closest_by_pass')
            (folder / 'summary.json').write_text(json.dumps(s), encoding='utf-8')
        ids['older'], ids['oldest'] = OLD_RUN, OLDER_RUN

    # ------------------------------------------------------------------ helpers
    def open_tools(self, page, key):
        fold = page.locator(f'[data-tfold="{key}"]').first
        fold.scroll_into_view_if_needed()
        if not fold.evaluate('d => d.open'):
            fold.locator('summary').click()
        self.wait_js(page, f'document.querySelector(\'[data-tfold="{key}"]\').open', 5000,
                       'the tools fold opens')

    def wait_js(self, page, expression, timeout_ms, what):
        """expect_js with the expression always wrapped in a function (the page's policy
        forbids evaluating a string)."""
        self.expect_js(page, '() => (' + expression + ')', timeout_ms, what)

    def ctl(self, page, key, act, v=''):
        return page.locator(f'[data-tc="{key}"][data-act="{act}"][data-v="{v}"] >> visible=true').first

    def press(self, page, loc, key='Enter'):
        loc.focus()
        page.keyboard.press(key)

    def expect_pressed(self, page, key, act, v, pressed=True):
        sel = f'[data-tc="{key}"][data-act="{act}"][data-v="{v}"]'
        self.wait_js(page, f"(document.querySelector('{sel}') || {{}}).getAttribute && "
                             f"document.querySelector('{sel}').getAttribute('aria-pressed') === "
                             f"'{'true' if pressed else 'false'}'", 5000, f'{sel} pressed')

    def unfold(self, page, selector):
        page.evaluate("s => document.querySelectorAll(s).forEach(d => { d.open = true; })",
                      selector)

    def no_overflow(self, page):
        self.assertEqual(self.sideways_overflow(page), 0)

    def setup_view(self, demo='setup-check-demo'):
        return self.summary_of(self.ids[demo])['setup_view']


class LimitsTableTest(TableCase):
    """T1: the view choice on the result, sort, filter, pinned pass, copy and CSV."""

    def test_both_view_sort_filter_pin_desktop(self):
        v = self.setup_view()
        page = self.open_page('desktop')
        self.open_run(page, self.ids['setup-check-demo'])
        # stored before the view existed: "Both", the whole route first, today's tabs below
        self.assertEqual(page.inner_text('#setup-table h2'), 'How close each limit is')
        self.assertEqual(page.locator('input[data-setup-view="both"]').is_checked(), True)
        heads = page.locator('#setup-table h3.vhead').all_inner_texts()
        self.assertEqual(heads, ['The whole route', 'Pass by pass'])
        self.assertEqual(page.locator('#setup-table .rmat tbody tr[data-row]').count(),
                         len(v['route_matrix']['rows']))
        self.no_overflow(page)
        shot(page, 'p9-T1-controls-closed-desktop', at='#setup-table')
        # sort: closest margin over the route first, by the typed shares
        self.open_tools(page, 'limits')
        self.press(page, self.ctl(page, 'limits', 'sort', 'share'))
        self.expect_pressed(page, 'limits', 'sort', 'share')
        self.assertEqual(page.get_attribute('#setup-table .rmat thead th.c0', 'aria-sort'),
                         'ascending')
        order = page.eval_on_selector_all('#setup-table .rmat tbody tr[data-row]',
                                          'rs => rs.map(r => r.getAttribute("data-row"))')
        rows = v['route_matrix']['rows']

        def worst(i):
            vals = []
            for c in v['route_matrix']['cells'][i]:
                if not c:
                    continue
                s = [c[k] for k in ('share_lo', 'share_hi') if k in c]
                if s:
                    vals.append(min(s))
                elif c['kind'] == 'outside':
                    vals.append(-1e9)
            return min(vals) if vals else None
        expect = [rows[i]['id'] for i in stable_sort(list(range(len(rows))), worst)]
        self.assertEqual(order, expect)
        # the rows of the pass shown: one list, closest margin first
        p = next(x for x in v['passes'] if x['label'] == v['default_pass'])
        prow = [r for g in p['groups'] for r in g['rows']]
        names = page.locator('#passpanel .srow .nm').evaluate_all(
            'ns => ns.map(n => n.firstChild.textContent.trim())')
        self.assertEqual(names[:len(prow)], [r['short']['name'] for r in stable_sort(prow, row_share)])
        # filter: only rows outside (a click), in both views
        self.ctl(page, 'limits', 'filter', 'outside').click()
        self.expect_pressed(page, 'limits', 'filter', 'outside')
        kinds = page.eval_on_selector_all(
            '#setup-table .rmat tbody tr[data-row]',
            'rs => rs.map(r => Array.from(r.querySelectorAll(".cmk")).map(m => m.className))')
        self.assertTrue(kinds and all(any('k-outside' in k for k in r) for r in kinds), kinds)
        prow_kinds = page.eval_on_selector_all('#passpanel .srow', 'rs => rs.map(r => r.className)')
        self.assertTrue(prow_kinds and all('r-outside' in k for k in prow_kinds), prow_kinds)
        self.assertIn('Showing only rows outside', page.inner_text('#setup-table .tactive'))
        shot(page, 'p9-T1-sort-filter-desktop', at='#setup-table')
        # the pinned pass: a column head pins it and opens its tab; a tab moves the pin
        first = v['passes'][0]
        self.press(page, self.ctl(page, 'limits', 'pin', first['pass_id']))
        self.wait_js(page, f"document.querySelector('.ptab[data-pass=\"{first['label']}\"]')"
                             ".getAttribute('aria-selected') === 'true'", 5000, 'the tab opens')
        self.assertEqual(page.locator('#setup-table .rmat thead th.pinned').count(), 1)
        self.assertIn(first['short'], page.inner_text('#setup-table .rmat thead th.pinned'))
        self.assertIn('pinned', page.inner_text('#setup-table .pinline'))
        self.assertEqual(page.evaluate('document.activeElement.getAttribute("data-v")'),
                         first['pass_id'])                         # the focus stays
        shot(page, 'p9-T1-route-pinned-desktop', at='#setup-table .pinline')
        last = v['passes'][-1]
        page.click(f'.ptab[data-pass="{last["label"]}"]')
        self.wait_js(page, f"(document.querySelector('.rmat thead th.pinned') || {{}})"
                             f".textContent && document.querySelector('.rmat thead th.pinned')"
                             f".textContent.indexOf('{last['short']}') === 0", 5000,
                       'the tab moves the pin')
        shot(page, 'p9-T1-pinned-in-pass-view-desktop', at='#setup-table .passtabs')
        # Escape on the card unpins
        self.ctl(page, 'limits', 'pin', last['pass_id']).focus()
        page.keyboard.press('Escape')
        self.wait_js(page, "!document.querySelector('.rmat thead th.pinned')", 5000, 'unpinned')
        # the state survives a resize redraw and reopening the run
        page.set_viewport_size({'width': 1200, 'height': 900})
        page.wait_for_function("document.querySelector('[data-tc=\"limits\"][data-act=\"filter\"]"
                               "[data-v=\"outside\"]').getAttribute('aria-pressed') === 'true'")
        page.click('[data-drawer="1"]')
        page.click(f'#drawer [data-open-run="{self.ids["setup-check-demo"]}"]')
        page.wait_for_selector('#setup-table .tactive')
        self.expect_pressed(page, 'limits', 'sort', 'share')
        # "Show all" puts the table back
        page.click('#setup-table .tactive .btn.link')
        self.wait_js(page, "!document.querySelector('#setup-table .tactive')", 5000, 'cleared')

    def test_route_only_and_pass_only_and_phone(self):
        v = self.setup_view()
        rid = self.ids['setup-check-forces-demo']
        page = self.open_page('desktop')
        self.open_run(page, rid)
        n0 = len(self.runs_in_store())
        # "The whole route" only: the matrix; a column head opens its pass's rows in a fold
        page.locator('input[data-setup-view="route"]').check()
        self.wait_until(lambda: json.loads((self.root / rid / 'meta.json').read_text())
                        .get('view_pref') == 'route', what='view_pref kept')
        self.assertEqual(page.locator('#setup-table .passtabs').count(), 0)
        self.assertEqual(page.locator('#setup-table .rmat').count(), 1)
        shot(page, 'p9-T1-view-route-desktop', at='#setup-table')
        v2 = self.setup_view('setup-check-forces-demo')
        p = v2['passes'][0]
        page.click(f'[data-tc="limits"][data-act="pin"][data-v="{p["pass_id"]}"]')
        page.wait_for_selector('#setup-table details.routepass[open]')
        self.assertIn(p['pass_name'], page.inner_text('#setup-table details.routepass summary'))
        # kept after a reload; no run started
        page.reload()
        page.wait_for_selector('#setup-table')
        self.assertTrue(page.locator('input[data-setup-view="route"]').is_checked())
        self.assertEqual(len(self.runs_in_store()), n0)
        # "Pass by pass" only: today's card (its heading, the tabs, no matrix); by keyboard
        page.locator('input[data-setup-view="route"]').focus()
        page.keyboard.press('ArrowLeft')
        page.wait_for_selector('#setup-table .passtabs')
        self.assertEqual(page.inner_text('#setup-table h2'),
                         'How close each limit is, pass by pass')
        self.assertEqual(page.locator('#setup-table .rmat').count(), 0)
        self.wait_until(lambda: json.loads((self.root / rid / 'meta.json').read_text())
                        .get('view_pref') == 'pass', what='view_pref kept')
        shot(page, 'p9-T1-view-pass-desktop', at='#setup-table')
        page.locator('input[data-setup-view="pass"]').focus()
        page.keyboard.press('ArrowRight')
        page.keyboard.press('ArrowRight')
        page.wait_for_selector('#setup-table h3.vhead')
        shot(page, 'p9-T1-view-both-desktop', at='#setup-table')
        self.assertEqual(len(self.runs_in_store()), n0)
        # the phone: "Both" is two tabs; the pin is shared between them
        ph = self.open_page('phone')
        self.open_run(ph, self.ids['setup-check-demo'])
        self.assertEqual(ph.locator('#setup-table .vtab').all_inner_texts(),
                         ['The whole route', 'Pass by pass'])
        self.assertEqual(ph.locator('#setup-table .cblock').count(), len(v['route_matrix']['rows']))
        self.no_overflow(ph)
        shot(ph, 'p9-T1-view-both-phone', at='#setup-table')
        shot(ph, 'p9-T1-controls-closed-phone', at='#setup-table')
        cb = ph.locator('#setup-table .cblock').first.locator('.cmark').first
        cb.click()
        ph.wait_for_selector('#setup-table .cdet')
        shot(ph, 'p9-T1-cell-open-phone', at='#setup-table .cdet')
        tab = ph.locator('#vtab-route')
        tab.focus()
        ph.keyboard.press('ArrowRight')
        ph.wait_for_selector('#setup-table .passtabs')
        second = v['passes'][1]
        ph.click(f'.ptab[data-pass="{second["label"]}"]')
        shot(ph, 'p9-T1-pinned-in-pass-view-phone', at='#setup-table .passtabs')
        ph.click('#vtab-route')
        ph.wait_for_selector('#setup-table .cblocks')
        pinned = ph.eval_on_selector_all('#setup-table .cblock:first-child .cmark.pinned',
                                         'ms => ms.map(m => m.querySelector(".pl").textContent)')
        self.assertEqual(pinned, [second['short']])
        shot(ph, 'p9-T1-route-pinned-phone', at='#setup-table .pinline')
        self.open_tools(ph, 'limits')
        self.ctl(ph, 'limits', 'sort', 'share').click()
        self.ctl(ph, 'limits', 'filter', 'outside').click()
        self.no_overflow(ph)
        shot(ph, 'p9-T1-sort-filter-phone', at='#setup-table')
        for choice in ('route', 'pass'):
            ph.locator(f'input[data-setup-view="{choice}"]').check()
            ph.wait_for_function(f"document.querySelector('input[data-setup-view=\"{choice}\"]')"
                                 ".checked")
            self.no_overflow(ph)
            shot(ph, f'p9-T1-view-{choice}-phone', at='#setup-table')

    def test_copy_and_csv(self):
        v = self.setup_view()
        page = self.open_page('desktop')
        page.context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=self.url)
        self.open_run(page, self.ids['setup-check-demo'])
        self.open_tools(page, 'limits')
        self.press(page, self.ctl(page, 'limits', 'copy'))
        self.wait_js(page, "(document.querySelector('[data-tc=\"limits\"][data-act=\"copy\"]')"
                             ".getAttribute('data-done') || '') === 'Copied'", 5000, 'copied')
        text = page.evaluate('navigator.clipboard.readText()')
        self.assertIn(v['passes'][0]['pass_name'], text)
        r0 = v['passes'][0]['groups'][0]['rows'][0]
        self.assertIn(f'- {r0["name"]}: {r0["status_words"]}', text)
        with page.expect_download() as dl:
            self.press(page, self.ctl(page, 'limits', 'csv'))
        rows = read_csv(dl.value)
        head = ['Pass', 'Check', 'Status', 'Value', 'Value (SI)', 'Value, second estimate (SI)',
                'Value unit (SI)', 'Limit', 'Limit (SI)', 'Limit, upper (SI)', 'Limit unit (SI)',
                'Margin', 'Margin (SI)', 'Margin, second estimate (SI)', 'Margin unit (SI)',
                'Share of the limit, low (fraction)', 'Share of the limit, high (fraction)']
        expect = []

        def pair(n, one, two):
            r = n.get(two)
            return list(r) if isinstance(r, list) and len(r) == 2 else [n.get(one), None]
        lines = [(p['pass_id'], r) for p in v['passes'] for g in p['groups'] for r in g['rows']]
        lines += [('route', r) for r in v['route_rows']]
        for pid, r in lines:
            n = r.get('num') or {}
            expect.append([pid, r['name'], r['status_words'], r['value'] or '',
                           *pair(n, 'value', 'value_range'), n.get('unit', ''),
                           r['limit'] or '', *pair(n, 'limit', 'limit_range'),
                           n.get('limit_unit', ''), r['margin'] or '',
                           *pair(n, 'margin', 'margin_range'), n.get('margin_unit', ''),
                           n.get('share_lo'), n.get('share_hi')])
        self.assert_csv(rows, head, expect)

    def assert_csv(self, rows, head, expect):
        self.assertEqual(rows[0], head)
        self.assertEqual(len(rows) - 1, len(expect))
        for got, want in zip(rows[1:], expect):
            self.assertEqual(len(got), len(want), got)
            for g, w in zip(got, want):
                if isinstance(w, bool) or w is None:
                    self.assertEqual(g, '' if w is None else str(w))
                elif isinstance(w, (int, float)):
                    self.assertEqual(float(g), float(w), (got, want))
                else:
                    w = str(w)
                    self.assertEqual(g, ("'" + w) if w and w[0] in '=+-@' else w)

    def test_copy_without_a_clipboard(self):
        page = self.open_page('desktop', init_script=NO_CLIPBOARD)
        self.open_run(page, self.ids['setup-check-demo'])
        self.open_tools(page, 'limits')
        self.ctl(page, 'limits', 'copy').click()
        page.wait_for_selector('#setup-table .copybox textarea')
        sel = page.evaluate('''() => { const t = document.querySelector('.copybox textarea');
            return {focused: document.activeElement === t, all: t.selectionStart === 0 &&
                    t.selectionEnd === t.value.length && t.value.length > 100}; }''')
        self.assertEqual(sel, {'focused': True, 'all': True})
        shot(page, 'p9-T1-copy-fallback-desktop', at='#setup-table .ttools')
        page.click('.copybox [data-copy-close]')
        self.wait_js(page, "!document.querySelector('.copybox') && document.activeElement"
                             ".getAttribute('data-act') === 'copy'", 5000, 'closed, focus back')

    def test_dark_scheme(self):
        """R1: the changed screens in the dark scheme (screenshots; no sideways scroll)."""
        page = self.open_page('desktop', color_scheme='dark')
        self.open_run(page, self.ids['setup-check-demo'])
        self.open_tools(page, 'limits')
        self.ctl(page, 'limits', 'filter', 'outside').click()
        self.ctl(page, 'limits', 'pin', self.setup_view()['passes'][1]['pass_id']).click()
        self.wait_js(page, "!!document.querySelector('.rmat th.pinned')", 5000, 'pinned')
        self.no_overflow(page)
        shot(page, 'p9-T1-sort-filter-desktop-dark', at='#setup-table')
        ph = self.open_page('phone', color_scheme='dark')
        self.open_run(ph, self.ids['battery-foil-demo'])
        self.open_tools(ph, 'shortlist')
        self.ctl(ph, 'shortlist', 'sort', 'score').click()
        self.no_overflow(ph)
        shot(ph, 'p9-T9-sort-filter-phone-dark', at='#shortlist')

    def test_older_runs_open_without_the_new_controls(self):
        page = self.open_page('desktop')
        self.open_run(page, OLD_RUN)
        # no view kept: "Both"; a revision-2 summary has no room to sort by
        self.assertTrue(page.locator('input[data-setup-view="both"]').is_checked())
        self.unfold(page, '[data-tfold="windows"]')
        self.assertEqual(page.locator('[data-tc="windows"][data-act="sort"]').count(), 0)
        self.assertEqual(page.locator('[data-tc="windows"][data-act="filter"]').count(), 1)
        page2 = self.open_page('desktop')
        self.open_run(page2, OLDER_RUN)
        self.assertEqual(page2.inner_text('#setup-table h2'),
                         'How close each limit is, pass by pass')
        self.assertEqual(page2.locator('.vswitch').count(), 0)
        self.assertEqual(page2.locator('#setup-table .rmat').count(), 0)


class ViewAtInputTest(TableCase):
    """The view choice in the run bar of the set-up path: kept with the unsent answers, sent
    beside the answers, the run's view."""

    def test_view_chosen_with_the_answers(self):
        page = self.open_page('desktop')
        self.goto(page)
        page.click('[data-example="example_setup_check"]')
        page.wait_for_selector('#f-setup-view')
        self.assertEqual(page.input_value('#f-setup-view'), 'both')
        self.assertIn('Show the set-up result', page.inner_text('.runbar'))
        shot(page, 'p9-view-question-input-desktop')
        page.select_option('#f-setup-view', 'route')
        page.wait_for_timeout(400)          # the unsent answers are written 250 ms after a change
        page.reload()
        page.wait_for_selector('#f-setup-view')
        self.assertEqual(page.input_value('#f-setup-view'), 'route')
        n0 = len(self.runs_in_store())
        page.click('#runbtn')
        self.wait_until(lambda: len(self.runs_in_store()) == n0 + 1, what='one run')
        new = [m for m in self.runs_in_store() if m['id'] not in self.ids.values()][0]
        page.wait_for_selector('#setup-table .rmat', timeout=60_000)
        self.assertTrue(page.locator('input[data-setup-view="route"]').is_checked())
        meta = json.loads((self.root / new['id'] / 'meta.json').read_text())
        stored = json.loads((self.root / new['id'] / 'answers.json').read_text())
        self.assertEqual(meta['view_pref'], 'route')
        self.assertEqual(stored['display'], {'setup_view': 'route'})
        self.assertNotIn('setup_view', stored['answers']['values'])
        # the phone: the question in the run bar, no sideways scroll
        ph = self.open_page('phone')
        self.goto(ph)
        ph.click('[data-example="example_setup_check"]')
        ph.wait_for_selector('#f-setup-view')
        self.no_overflow(ph)
        shot(ph, 'p9-view-question-input-phone')
        # the cause-finding path never shows it
        ph2 = self.open_page('desktop')
        self.goto(ph2, '?way=causes&step=see')
        ph2.wait_for_selector('.runbar')
        self.assertEqual(ph2.locator('#f-setup-view').count(), 0)


class SetupTablesTest(TableCase):
    """T5 and T6 (the second step of the set-up check), T3, T4 and T7 (the recipe and "Along the
    coil")."""

    def test_windows_and_moves(self):
        sv = self.summary_of(self.ids['setup-check-demo'])['setup_sensitivity_view']
        for vp in VIEWPORTS:
            page = self.open_page(vp)
            self.open_run(page, self.ids['setup-check-demo'])
            page.locator('#setup-windows').scroll_into_view_if_needed()
            shot(page, f'p9-T5-controls-closed-{vp}', at='[data-table="windows"]')
            self.open_tools(page, 'windows')
            p = sv['windows'][0]
            self.press(page, self.ctl(page, 'windows', 'sort', 'room'))
            self.expect_pressed(page, 'windows', 'sort', 'room')
            heads = page.locator('#setup-windows .wset .wsh b').all_inner_texts()
            want = [s['words'][:1].upper() + s['words'][1:]
                    for s in stable_sort(p['settings'], lambda s: (s.get('num') or {}).get('room_share'))]
            self.assertEqual(heads, want)
            self.press(page, self.ctl(page, 'windows', 'filter', 'inside'), ' ')
            self.expect_pressed(page, 'windows', 'filter', 'inside')
            inside = [s for s in p['settings'] if any(d['num'].get('kind') in ('end', 'bracket')
                                                      for r in s['rows'] for d in r['directions'])]
            self.assertEqual(page.locator('#setup-windows .wset').count(), len(inside))
            ends = sorted({r['end'] for s in p['settings'] for r in s['rows'] if r.get('end')})
            self.ctl(page, 'windows', 'end', ends[0]).click()
            self.expect_pressed(page, 'windows', 'end', ends[0])
            self.assertEqual(page.locator('#setup-windows .wset .endname').count(),
                             sum(1 for s in inside if s['two_ends']))
            self.no_overflow(page)
            page.locator('[data-tfold="windows"]').scroll_into_view_if_needed()
            shot(page, f'p9-T5-sort-filter-{vp}', at='[data-table="windows"]')
            # T6: by effect, and one setting
            page.locator('#setup-moves').scroll_into_view_if_needed()
            shot(page, f'p9-T6-controls-closed-{vp}', at='[data-table="moves"]')
            self.open_tools(page, 'moves')
            self.press(page, self.ctl(page, 'moves', 'msort', 'more'))
            self.expect_pressed(page, 'moves', 'msort', 'more')
            m = sv['moves'][0]['items'][0]
            got = page.locator('#setup-moves .mv').first.locator('.mvw b').evaluate_all(
                'bs => bs.filter((b, i) => i % 2 === 0).map(b => b.textContent)')
            want = [x['setting'] for x in stable_sort(m['moved_by'], lambda x: x['num']['change'], True)]
            self.assertEqual(got, want)
            sid = m['moved_by'][0]['id']
            self.ctl(page, 'moves', 'setting', sid).click()
            self.expect_pressed(page, 'moves', 'setting', sid)
            settings = page.locator('#setup-moves .mvl li .mvw b:first-of-type').all_inner_texts()
            self.assertTrue(settings and set(settings) == {m['moved_by'][0]['setting']}, settings)
            self.no_overflow(page)
            page.locator('[data-tfold="moves"]').scroll_into_view_if_needed()
            shot(page, f'p9-T6-sort-filter-{vp}', at='[data-table="moves"]')

    def test_recipe_states_along_and_proposed(self):
        s = self.summary_of(self.ids['recipe-demo'])
        rs = s['along_coil_view']['recipe_states']
        for vp in VIEWPORTS:
            page = self.open_page(vp)
            page.context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=self.url)
            self.open_run(page, self.ids['recipe-demo'])
            self.unfold(page, '#recipe-states')
            page.locator('#recipe-states').scroll_into_view_if_needed()
            shot(page, f'p9-T3-controls-closed-{vp}', at='[data-table="recipe_states"]')
            self.open_tools(page, 'recipe_states')
            # filter: rows where my value differs from the tool's (typed values)
            self.press(page, self.ctl(page, 'recipe_states', 'filter', 'differs'), ' ')
            self.expect_pressed(page, 'recipe_states', 'filter', 'differs')

            def differs(c):
                if not c or not isinstance(c.get('plant_value'), (int, float)) or not c.get('values'):
                    return False
                pv = c['plant_value']
                return not any(x.get('value') == pv if 'value' in x else
                               x['range'][0] <= pv <= x['range'][1] for x in c['values'])
            want = [r['id'] for r in rs['rows'] if any(differs(c) for c in (
                [r['every_state']] if r.get('every_state') else r['cells'].values()))]
            if vp == 'desktop':
                got = page.eval_on_selector_all('.rctab tbody tr[data-row]',
                                                'rs => rs.map(r => r.getAttribute("data-row"))')
                self.assertEqual(got, want)
            # the friction-end switch replaces "+1"
            end = rs['friction_ends'][1]['end']
            self.press(page, self.ctl(page, 'recipe_states', 'end', end))
            self.expect_pressed(page, 'recipe_states', 'end', end)
            self.assertEqual(page.locator('.rctab .rcmore').count(), 0)
            # pin a state; "Copy" copies it
            col = rs['columns'][4]['id']
            self.press(page, self.ctl(page, 'recipe_states', 'pinstate', col))
            self.expect_pressed(page, 'recipe_states', 'pinstate', col)
            self.assertGreater(page.locator(f'.rc-pin[data-col="{col}"]').count(), 0)
            self.ctl(page, 'recipe_states', 'copy').click()
            self.wait_js(page, "(document.querySelector('[data-tc=\"recipe_states\"][data-act="
                                 "\"copy\"]').getAttribute('data-done') || '') === 'Copied'",
                           5000, 'copied')
            text = page.evaluate('navigator.clipboard.readText()')
            self.assertIn(rs['columns'][4]['words'], text.splitlines()[1])
            self.assertEqual(len(text.splitlines()[1].split('\t')), 2)
            self.no_overflow(page)
            page.locator('[data-tfold="recipe_states"]').scroll_into_view_if_needed()
            shot(page, f'p9-T3-sort-filter-{vp}', at='[data-table="recipe_states"]')
            # T7: what binds, sorted by the exit gauge; CSV
            self.unfold(page, '[data-more="rc_binds"]')
            binds = s['setup_recipe_view']['details']['binds']
            page.locator('[data-table="proposed_passes"]').scroll_into_view_if_needed()
            shot(page, f'p9-T7-controls-closed-{vp}', at='[data-table="proposed_passes"]')
            if vp == 'phone':
                self.open_tools(page, 'proposed_passes')
            self.press(page, self.ctl(page, 'proposed_passes', 'sort', 'gauge'))
            self.wait_js(page, "Array.from(document.querySelectorAll('[data-tc=\"proposed_passes\"]"
                               "[data-act=\"sort\"][data-v=\"gauge\"]')).every(b => b.getAttribute("
                               "'aria-pressed') === 'true')", 5000, 'sorted by gauge')
            order = page.eval_on_selector_all('[data-table="proposed_passes"] tbody tr',
                                              'rs => rs.map(r => r.getAttribute("data-pass-id"))')
            items = stable_sort(binds['items'], lambda it: it['exit_thickness_m'])
            self.assertEqual(order, [it['pass_id'] for it in items])
            self.open_tools(page, 'proposed_passes')
            shot(page, f'p9-T7-sort-filter-{vp}', at='[data-table="proposed_passes"]')
            with page.expect_download() as dl:
                self.ctl(page, 'proposed_passes', 'csv').click()
            idx = [binds['items'].index(it) for it in items]
            expect = [binds['rows'][i] + [it['pass_id'], it['entry_thickness_m'],
                                          it['exit_thickness_m'], it['reduction'],
                                          it['reduction_limit']]
                      for i, it in zip(idx, items)]
            LimitsTableTest.assert_csv(self, read_csv(dl.value), binds['head'] + [
                'Pass id', 'Entry gauge (m)', 'Exit gauge (m)', 'Reduction (fraction)',
                'Largest reduction allowed (fraction)'], expect)
            self.no_overflow(page)

    def test_along_tables(self):
        s = self.summary_of(self.ids['along-coil-demo'])
        tab = None
        for line in s['along_coil_view']['passes'][0]['lines']:
            for b in line['blocks']:
                t = b.get('table')
                if t and t.get('items') and len({it.get('end') for it in t['items']} - {None}) > 1:
                    tab = tab or t
        self.assertIsNotNone(tab)
        key = f'along_tables:{tab["id"]}'
        for vp in VIEWPORTS:
            page = self.open_page(vp)
            self.open_run(page, self.ids['along-coil-demo'])
            block = page.locator(f'[data-table="{key}"]')
            self.unfold(page, '#along-coil details.acdet, #along-coil details.actd')
            block.scroll_into_view_if_needed()
            shot(page, f'p9-T4-controls-closed-{vp}', at=f'[data-table="{key}"]')
            self.open_tools(page, key)
            end = tab['items'][-1]['end']
            self.press(page, self.ctl(page, key, 'end', end))
            self.expect_pressed(page, key, 'end', end)
            idx = [i for i, it in enumerate(tab['items']) if it.get('end') == end]
            rows = block.locator('tbody tr').evaluate_all(
                'rs => rs.map(r => r.getAttribute("data-point"))')
            self.assertEqual(rows, [f'{tab["id"]}:{tab["items"][i]["id"]}' for i in idx])
            self.no_overflow(page)
            shot(page, f'p9-T4-sort-filter-{vp}', at=f'[data-table="{key}"]')
            with page.expect_download() as dl:
                self.press(page, self.ctl(page, key, 'csv'))
            head = []
            for j, c in enumerate(tab['columns']):
                head.append(tab['head'][j])
                if c['unit']:
                    head += [tab['head'][j] + ' (SI)', tab['head'][j] + ': unit (SI)']
            expect = []
            for i in idx:
                line = []
                for j, c in enumerate(tab['columns']):
                    cell = tab['items'][i]['cells'][j]
                    line.append(tab['rows'][i][j])
                    if c['unit']:
                        line += [cell.get('value') if cell else None, cell['unit'] if cell else '']
                expect.append(line)
            rows_csv = read_csv(dl.value)
            if vp == 'desktop':          # the file as a text editor shows it
                text = Path(dl.value.path()).read_bytes().decode('utf-8-sig')
                view = self.open_page('desktop')
                view.set_content('<pre style="font:13px/1.4 monospace;margin:12px;white-space:pre">'
                                 + text.replace('&', '&amp;').replace('<', '&lt;') + '</pre>')
                shot(view, 'p9-csv-as-text-desktop')
            LimitsTableTest.assert_csv(self, rows_csv, head, expect)


class CauseTablesTest(TableCase):
    """T2 (the limits grid of the mill data sheet), T9, T10, T11."""

    def test_limits_grid(self):
        s = self.summary_of(self.ids['mill-data-demo'])
        c = next(x['chart'] for x in s['addon_cards'] if (x.get('chart') or {}).get('type') == 'limits_grid')
        for vp in VIEWPORTS:
            page = self.open_page(vp)
            self.open_run(page, self.ids['mill-data-demo'])
            self.unfold(page, '#app details')
            block = page.locator('[data-table="limits_grid"]')
            block.scroll_into_view_if_needed()
            shot(page, f'p9-T2-controls-closed-{vp}', at='[data-table="limits_grid"]')
            self.open_tools(page, 'limits_grid')
            self.press(page, self.ctl(page, 'limits_grid', 'sort', 'worst'))
            self.expect_pressed(page, 'limits_grid', 'sort', 'worst')
            self.press(page, self.ctl(page, 'limits_grid', 'filter', 'outside'), ' ')
            self.expect_pressed(page, 'limits_grid', 'filter', 'outside')
            col = c['columns'][0]['id']
            box = page.locator(f'input[data-tc="limits_grid"][data-act="col"][data-v="{col}"]')
            box.focus()
            page.keyboard.press(' ')
            self.wait_js(page, f"!document.querySelector('input[data-tc=\"limits_grid\"]"
                                 f"[data-v=\"{col}\"]').checked", 5000, 'the column hidden')
            self.assertIn('1 limit hidden', page.inner_text('[data-table="limits_grid"] .tactive'))
            self.no_overflow(page)
            shot(page, f'p9-T2-sort-filter-{vp}', at='[data-table="limits_grid"]')
            if vp == 'phone':
                shot(page, 'p9-T2-columns-chooser-phone', at='[data-table="limits_grid"]')
            else:
                shot(page, 'p9-T2-columns-chooser-desktop', at='[data-table="limits_grid"]')
            with page.expect_download() as dl:
                self.ctl(page, 'limits_grid', 'csv').click()
            rows = [r for r in c['rows'] if any(x['class'] == 'outside' for x in r['cells'])]
            rows = stable_sort(rows, lambda r: r.get('worst_share'))
            cols = c['columns'][1:]
            words = {'within': 'within', 'close': 'close', 'outside': 'outside',
                     'not_checked': 'not checked', 'none': 'not formed'}
            head = ['Pass', 'Worst share of the limits (fraction)']
            for cc in cols:
                head += [cc['label'] + ': status', cc['label'] + ': share of the limit (fraction)']
            expect = []
            for r in rows:
                line = [r['pass_id'] or r['label'], r.get('worst_share')]
                for x in r['cells'][1:]:
                    line += [words[x['class']], x.get('share')]
                expect.append(line)
            LimitsTableTest.assert_csv(self, read_csv(dl.value), head, expect)

    def test_shortlist_notes_checks(self):
        sid = self.ids['battery-foil-demo']
        s = self.summary_of(sid)
        by = {c['id']: c for c in s['causes']}
        for vp in VIEWPORTS:
            page = self.open_page(vp)
            page.context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=self.url)
            self.open_run(page, sid)
            page.locator('#shortlist').scroll_into_view_if_needed()
            shot(page, f'p9-T9-controls-closed-{vp}', at='#shortlist')
            self.open_tools(page, 'shortlist')
            self.press(page, self.ctl(page, 'shortlist', 'sort', 'open'))
            self.expect_pressed(page, 'shortlist', 'sort', 'open')
            got = page.eval_on_selector_all('[data-table="shortlist"] .bar[data-cause]',
                                            'bs => bs.map(b => b.getAttribute("data-cause"))')
            ids = [i for i in s['shortlist_ids'] if i in by]
            self.assertEqual(got, stable_sort(ids, lambda i: by[i]['sort']['open_questions'], True))
            stand = by[ids[-1]]['standing']
            self.press(page, self.ctl(page, 'shortlist', 'filter', stand), ' ')
            self.expect_pressed(page, 'shortlist', 'filter', stand)
            got = page.eval_on_selector_all('[data-table="shortlist"] .bar[data-cause]',
                                            'bs => bs.map(b => b.getAttribute("data-cause"))')
            self.assertTrue(got and all(by[i]['standing'] == stand for i in got))
            self.assertEqual(len(got), sum(1 for i in ids if by[i]['standing'] == stand))
            self.ctl(page, 'shortlist', 'copy').click()
            self.wait_js(page, "(document.querySelector('[data-tc=\"shortlist\"][data-act="
                                 "\"copy\"]').getAttribute('data-done') || '') === 'Copied'",
                           5000, 'copied')
            text = page.evaluate('navigator.clipboard.readText()')
            top = by[got[0]]                  # issue 101: the plant's words stand after the name
            also = f' (also called: {top["also_called"]})' if top.get('also_called') else ''
            self.assertIn(f'1. {top["name"]}{also}: {top["standing_words"]}', text)
            self.no_overflow(page)
            page.locator('[data-tfold="shortlist"]').scroll_into_view_if_needed()
            shot(page, f'p9-T9-sort-filter-{vp}', at='#shortlist')
            # T11: open or answered
            page.locator('#checknext').scroll_into_view_if_needed()
            shot(page, f'p9-T11-controls-closed-{vp}', at='#checknext')
            self.open_tools(page, 'next_checks')
            self.press(page, self.ctl(page, 'next_checks', 'cfilter', 'answered'))
            self.expect_pressed(page, 'next_checks', 'cfilter', 'answered')
            n_ans = sum(1 for c in s['check_rows'] if c['answered'])
            self.assertEqual(page.locator('#checknext .checklist li.answered').count(), n_ans)
            self.assertEqual(page.locator('#checknext .checklist').first.locator('li').count(), n_ans)
            self.no_overflow(page)
            shot(page, f'p9-T11-sort-filter-{vp}', at='#checknext')
            # T10: search and "asks for something"
            page.locator('#trust').scroll_into_view_if_needed()
            shot(page, f'p9-T10-controls-closed-{vp}', at='#trust')
            self.open_tools(page, 'notes')
            ns = s['notes_screen']
            notes = ns['shown'] + ns['folded']
            self.press(page, self.ctl(page, 'notes', 'filter', 'asks'), ' ')
            self.expect_pressed(page, 'notes', 'filter', 'asks')
            asks = [n for n in notes if n['asks_for_input']]
            self.assertEqual(page.locator('[data-tbody="notes"] .flags > li').count(), len(asks))
            word = asks[0]['text'].split()[2]
            page.fill('#ts-notes', word)
            self.wait_js(page, "document.activeElement.id === 'ts-notes'", 5000, 'focus kept')
            hit = [n for n in asks if word.lower() in ' '.join(
                [n['text'], n.get('what_to_do') or '', *n.get('items', [])]).lower()]
            self.wait_js(page, f"document.querySelectorAll('[data-tbody=\"notes\"] .flags > li')"
                                 f".length === {len(hit)}", 5000, 'the search')
            self.no_overflow(page)
            shot(page, f'p9-T10-sort-filter-{vp}', at='#trust')


class RunsDrawerTest(TableCase):
    """T8: search, filters, two cause-finding runs compared; delete and the dialog still work."""

    def test_search_filter_compare_delete(self):
        for vp in VIEWPORTS:
            page = self.open_page(vp)
            self.goto(page)
            page.click('[data-drawer="1"]')
            page.wait_for_selector('#drawer [data-table="runs"]')
            shot(page, f'p9-T8-controls-closed-{vp}')
            self.open_tools(page, 'runs')
            page.fill('#ts-runs', 'bearing')
            self.wait_js(page, "document.querySelectorAll('#drawer [data-open-run]').length "
                                 "=== 1 && document.activeElement.id === 'ts-runs'", 5000,
                           'one run found, focus kept')
            page.fill('#ts-runs', '')
            self.press(page, self.ctl(page, 'runs', 'way', 'setup'))
            self.expect_pressed(page, 'runs', 'way', 'setup')
            setups = [m for m in self.runs_in_store() if m.get('way_in') == 'setup']
            self.assertEqual(page.locator('#drawer .runitem').count(), len(setups))
            self.ctl(page, 'runs', 'way', '').click()
            self.ctl(page, 'runs', 'rstatus', 'failed').click()
            self.expect_pressed(page, 'runs', 'rstatus', 'failed')
            self.assertEqual(page.locator('#drawer .runitem').count(), 1)
            shot(page, f'p9-T8-sort-filter-{vp}')
            self.ctl(page, 'runs', 'rstatus', '').click()
            # compare two runs of the cause-finding path (with a search and a filter on)
            page.fill('#ts-runs', 'demo')
            self.ctl(page, 'runs', 'way', 'causes').click()
            self.expect_pressed(page, 'runs', 'way', 'causes')
            self.press(page, self.ctl(page, 'runs', 'comparing', '1'))
            a, b = self.ids['bearing-order-demo'], self.ids['thin-gauge-chatter-demo']
            for rid in (a, b):
                box = page.locator(f'#drawer input[data-tpick="runs"][value="{rid}"]')
                box.focus()
                page.keyboard.press(' ')
                self.wait_js(page, f"document.querySelector('#drawer input[data-tpick=\"runs\"]"
                                     f"[value=\"{rid}\"]').checked", 5000, 'picked')
            self.assertEqual(page.locator('#drawer input[data-tpick]:not(:checked):not([disabled])').count(), 0)
            shot(page, f'p9-T8-two-selected-{vp}')
            self.ctl(page, 'runs', 'compare').click()
            page.wait_for_selector('dialog.cmpdlg[open]')
            self.assertIn('Two runs compared', page.inner_text('dialog.cmpdlg'))
            self.no_overflow(page)
            shot(page, f'p9-T8-comparison-{vp}')
            page.keyboard.press('Escape')
            self.wait_js(page, "!document.querySelector('dialog.cmpdlg') && "
                                 "document.getElementById('drawer').open", 5000,
                           'the comparison closes, the drawer stays')
            self.assertEqual(page.evaluate('document.activeElement.getAttribute("data-act")'),
                             'compare')
            # delete still works in the filtered drawer
            if vp == 'phone':
                victim = self.ids['failed']
                page.fill('#ts-runs', 'failed')
                page.click(f'#drawer [data-del-ask="{victim}"]')
                page.click('#drawer [data-del-yes]')
                page.wait_for_selector('#deldone')
                self.wait_until(lambda: not (self.root / victim).exists(), what='deleted')
            page.keyboard.press('Escape')
            self.wait_js(page, "!document.getElementById('drawer')", 5000, 'drawer closed')


class DroppedControlTest(TableCase):
    """Dropping one control's row hides that control and no other (A5)."""

    PAGES = {'route_view': ('setup-check-demo', 'input[data-setup-view]'),
             'sort': ('setup-check-demo', '[data-tc="limits"][data-act="sort"]'),
             'filter_status': ('setup-check-demo', '[data-tc="limits"][data-act="filter"]'),
             'search': ('battery-foil-demo', '[data-tsearch="notes"]'),
             'columns': ('mill-data-demo', '[data-tc="limits_grid"][data-act="col"]'),
             'pin_pass': ('setup-check-demo', '[data-tc="limits"][data-act="pin"]'),
             'pin_state': ('recipe-demo', '[data-tc="recipe_states"][data-act="pinstate"]'),
             'end_switch': ('setup-check-demo', '[data-tc="windows"][data-act="end"]'),
             'copy': ('setup-check-demo', '[data-tc="limits"][data-act="copy"]'),
             'csv': ('setup-check-demo', '[data-tc="limits"][data-act="csv"]'),
             'compare_two': (None, '[data-tc="runs"][data-act="comparing"]'),
             # SPEC28 package 10: the chart controls
             'readout': ('recipe-demo', '.ecread'),
             'series_toggle': ('recipe-demo', '[data-ec="ser"]'),
             'zoom': ('along-coil-demo', '[data-ec="zoom"]'),
             'export_png': ('recipe-demo', '[data-ec="save"][data-ec-v="png"]'),
             'export_svg': ('recipe-demo', '[data-ec="save"][data-ec-v="svg"]'),
             'export_csv': ('recipe-demo', '[data-ec="save"][data-ec-v="csv"]')}
    OTHERS = {'setup-check-demo': ('[data-tc="limits"][data-act="sort"]', 'input[data-setup-view]',
                                   '[data-tc="limits"][data-act="csv"]'),
              'battery-foil-demo': ('[data-tc="shortlist"][data-act="sort"]',),
              'mill-data-demo': ('[data-tc="limits_grid"][data-act="sort"]',),
              'recipe-demo': ('[data-tc="recipe_states"][data-act="copy"]', '.ecread',
                              '[data-ec="save"][data-ec-v="csv"]', '[data-ec="ser"]'),
              'along-coil-demo': ('[data-tc="limits"][data-act="sort"]', '.ecread',
                                  '[data-ec="save"][data-ec-v="png"]'),
              None: ('[data-tsearch="runs"]',)}

    def test_each_control_can_be_dropped(self):
        kept = bpl.RESULT_CONTROLS
        self.assertEqual({c['id'] for c in kept}, set(self.PAGES))
        try:
            for c in kept:
                with self.subTest(control=c['id']):
                    demo, sel = self.PAGES[c['id']]
                    for dropped in (False, True):
                        bpl.RESULT_CONTROLS = tuple(x for x in kept if not dropped or x['id'] != c['id'])
                        page = self.open_page('desktop')
                        if demo is None:
                            self.goto(page)
                            page.click('[data-drawer="1"]')
                            page.wait_for_selector('#drawer [data-table="runs"]')
                        else:
                            self.open_run(page, self.ids[demo])
                            self.unfold(page, '#app details')
                        n = page.locator(sel).count()
                        self.assertEqual(n == 0, dropped, (c['id'], dropped, n))
                        others = [o for o in self.OTHERS[demo] if o != sel and not (
                            dropped and o.startswith(f'[data-tc="limits"][data-act="{c["id"]}"'))]
                        if dropped and c['id'] == 'route_view':
                            others = [o for o in others if 'setup-view' not in o]
                        for o in others:
                            self.assertGreater(page.locator(o).count(), 0, (c['id'], o))
                        page.context.close()
                        self.contexts.remove(page.context)
        finally:
            bpl.RESULT_CONTROLS = kept
