"""SPEC28 package 10 (steps 1 and 2): the charts on ECharts and their one interaction layer.

The checks of 10.5 for the families moved so far, at both sizes: "Along the coil" (the speed
timeline, crown and bending, the tail), the proposed passes, "Thinner or thicker", the temperature
and the card types with passes. Each chart: its container's label and ECharts' aria description are
the description's own sentence (never "This is a chart about"); no animation; every point drawn is
a point of the description (``getOption()``, L17); from its one Tab stop the arrow keys reach every
point and the read-out says the point's ``tip``; a hover shows the ``tip``; print emulation draws
every chart as SVG with no button or read-out showing; no sideways scrolling at 390 px; no request
leaves 127.0.0.1. Then the layer: the pinned pass across instances and the set-up table T1 (and the
proposed passes' rows T7), a hidden series kept over a redraw, zoom in time (no wheel zoom), rows of
the "Along the coil" tables and their chart points marking each other, the read-out of lines that
lie on one another, export (PNG, SVG, CSV), and the one line when the chart library is missing.
Every wait is a condition wait. Screenshots go to ``<out>/charts``.
"""
import csv
import io
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

from physicroll import band_app
from physicroll import band_plain as bpl

from tests_browser import fixtures
from tests_browser.base import BrowserCase, OUT, VIEWPORTS

SHOTS = OUT / 'charts'
FAMILY_DEMOS = ('along-coil-demo', 'recipe-demo', 'battery-foil-demo', 'mill-data-demo')
MOVED_CARD_TYPES = ('bars', 'pass_levels', 'records', 'route_friction', 'cycle', 'shares', 'loads',
                    'zones', 'width_lines', 'width_band', 'step_response', 'valve_map', 'range')
WIDTH_TYPES = ('zones', 'width_lines', 'width_band')


def control_listed(cid, family):
    return any(c['id'] == cid and family in c.get('charts', ()) for c in bpl.RESULT_CONTROLS)


def _path(obj, path):
    for k in path or ():
        obj = obj[k]
    return obj


def desc_points(desc, ser):
    """The points of a series as the adapter reads them: its own or the chart's list it names."""
    if 'points' in ser:
        return ser['points']
    return _path(desc, ser.get('points_from')) if ser.get('points_from') else []


def charts_of(summary):
    """[(chart id, family, description or list of descriptions)] of the moved charts of a result,
    in the order the page draws them."""
    out = []
    rv = summary.get('setup_recipe_view') or {}
    if rv.get('available') and rv.get('chart'):
        out.append(('recipe', 'recipe', rv['chart']))
    for p in (summary.get('along_coil_view') or {}).get('passes') or []:
        ch = p['charts']
        if ch.get('timeline'):
            out.append((ch['timeline']['chart_id'], 'along_coil', ch['timeline']))
        for e in ch.get('crown') or []:
            if e.get('drawn'):
                out.append((e['chart_id'], 'along_coil', e))
        for e in ch.get('tail') or []:
            if e.get('drawn'):
                out.append((e['chart_id'], 'along_coil', e))
    pv = summary.get('pass_view_charts') or {}
    gv = summary.get('gauge_view') or {}
    if pv.get('gauge') and gv.get('available') and len(gv.get('passes') or []) > 1:
        out.append(('gauge', 'pass_views', pv['gauge']))
    if pv.get('temperature') and (summary.get('temperature_view') or {}).get('available'):
        out.append(('temperature', 'pass_views', pv['temperature']))
    for card in summary.get('addon_cards') or []:
        if card.get('chart_description') and (card.get('chart') or {}).get('type') in \
                MOVED_CARD_TYPES:
            out.append((card['chart_description']['chart_id'], 'cards', card))
    return out


def label_of(cid, desc):
    if cid == 'gauge':
        return ' '.join(d['description'] for d in desc)
    if isinstance(desc, dict) and 'chart_description' in desc:
        return desc['chart_description']['description']
    return desc['description']


def tips_of(desc):
    """{tip: (series id, x, y, pass id)} of a description (a card's: its chart_description)."""
    descs = desc if isinstance(desc, list) else [desc.get('chart_description', desc)]
    out = {}
    for d in descs:
        for s in d['series']:
            for q in desc_points(d, s):
                if q.get('tip'):
                    out.setdefault(q['tip'], (s['id'], q.get('x'), q.get('y'), q.get('pass_id'),
                                              d))
    return out


# ------------------------------------------------------------------ page scripts
DRAWN_JS = """() => Array.from(document.querySelectorAll('.ecchart')).filter(e => e.getClientRects().length)
  .every(e => e.getAttribute('data-ec') === 'drawn')"""
OPTION_JS = """(id) => {
  const el = document.querySelector('.ecchart[data-chart-id="' + id + '"]');
  const inst = el && echarts.getInstanceByDom(el);
  if (!inst) { return null; }
  const o = inst.getOption();
  const aria = Array.isArray(o.aria) ? o.aria[0] : o.aria;
  return {animation: o.animation, aria: aria && aria.label ? aria.label.description : null,
    label: el.getAttribute('aria-label'), ariaEnabled: !!(aria && aria.enabled),
    zoom: (o.dataZoom || []).map(z => [z.startValue, z.endValue, z.zoomOnMouseWheel]),
    xcats: (o.xAxis || []).map(a => a.data || null), xmag: (o.xAxis || []).map(a => a.type),
    series: o.series.map(s => ({id: s.id, type: s.type, data: (s.data || []).map(d => d && d.value !== undefined ? {value: d.value, tip: d.tip || '', pid: d.pid || null} : {value: d, tip: ''})}))}; }"""
READOUT_JS = "(id) => (document.getElementById('ecr-' + id) || {}).textContent || ''"
TOOLTIP_JS = """(id) => {
  const el = document.querySelector('.ecchart[data-chart-id="' + id + '"]');
  const tips = Array.from(el.querySelectorAll(':scope > div')).slice(1)
    .filter(d => getComputedStyle(d).display !== 'none' && getComputedStyle(d).visibility !== 'hidden' && d.innerText.trim());
  return tips.length ? tips[tips.length - 1].innerText.trim() : null; }"""
PIXEL_JS = """([id, si, di]) => {
  const el = document.querySelector('.ecchart[data-chart-id="' + id + '"]');
  const inst = echarts.getInstanceByDom(el), o = inst.getOption(), s = o.series[si], d = s.data[di];
  const v = d.value !== undefined ? d.value : d, r = el.getBoundingClientRect();
  if (s.type === 'custom' && v.length > 2 && typeof v[2] === 'number') {
    // a span: the middle of the drawn shape (a zone's bar between 0 and its reading; a valve's
    // span in its row; a row's span at its offset from the row's middle)
    const xq = v[0] + (v[2] - v[0]) * 0.3, m = inst.convertToPixel({seriesIndex: si}, [xq, v[1]]);
    if (s.id === 's:level' || typeof v[1] !== 'number') { return [r.left + m[0], r.top + m[1] + (s.id !== 's:level' && v.length > 4 ? v[4] : 0)]; }
    const z = inst.convertToPixel({seriesIndex: si}, [xq, 0]);
    return [r.left + m[0], r.top + (v[4] === 1 ? z[1] : (m[1] + z[1]) / 2)];
  }
  const p = inst.convertToPixel({seriesIndex: si}, v);
  return [r.left + p[0], r.top + p[1]]; }"""


class ChartCase(BrowserCase):
    """One page per check; the charts drawn by scrolling each into view (lazy drawing)."""

    def open_result(self, demo, vp='desktop', scheme='light'):
        page = self.open_page(vp, scheme)
        self.watch_requests(page)
        self.open_run(page, self.ids[demo])
        self.draw_all(page)
        return page

    def watch_requests(self, page):
        self.off_host = []

        def seen(req):
            host = urlsplit(req.url).hostname
            if req.url.startswith(('data:', 'blob:')):
                return
            if host != '127.0.0.1':
                self.off_host.append(req.url)
        page.on('request', seen)

    def draw_all(self, page, open_folds=True):
        if open_folds:      # the add-on sections and the folds charts sit in
            page.evaluate("document.querySelectorAll('#app details.addon-section:not([open])')"
                          ".forEach(d => { d.open = true; })")
        # each chart shown is scrolled into view in turn (queried afresh each time: a redraw of
        # the result meanwhile is no matter), so that the lazy drawing draws it
        page.evaluate("""async () => {
          for (let i = 0; ; i++) {
            const els = Array.from(document.querySelectorAll('.ecchart')).filter(e => e.getClientRects().length);
            if (i >= els.length) { break; }
            els[i].scrollIntoView({block: 'center'});
            await new Promise(r => requestAnimationFrame(() => setTimeout(r, 40)));
          } }""")
        self.expect_js(page, DRAWN_JS, 10_000, 'every chart shown is drawn')

    def resize_redraw(self, page, width):
        """A change of the window's width past 40 px draws the result again (07_events.js):
        wait until the new drawing is on the page, then draw its charts."""
        page.evaluate("document.querySelector('.result').setAttribute('data-before-resize', '1')")
        page.set_viewport_size({'width': width, 'height': 900})
        self.expect_js(page, "() => !!document.querySelector('.result') && "
                             "!document.querySelector('.result[data-before-resize]')", 10_000,
                       'the result drawn again')
        self.draw_all(page)

    def option(self, page, cid):
        return page.evaluate(OPTION_JS, cid)

    def chart(self, page, cid):
        loc = page.locator(f'.ecchart[data-chart-id="{cid}"]')
        self.expect_js(page, f"() => !!document.querySelector('.ecchart[data-chart-id=\"{cid}\"]')",
                       10_000, f'{cid} on the page')
        page.evaluate("id => document.querySelector('.ecchart[data-chart-id=\"' + id + '\"]')"
                      ".scrollIntoView({block: 'center'})", cid)
        self.expect_js(page, f"(document.querySelector('.ecchart[data-chart-id=\"{cid}\"]') || {{}})"
                             f".getAttribute && document.querySelector('.ecchart[data-chart-id=\"{cid}\"]')"
                             ".getAttribute('data-ec') === 'drawn'", 10_000, f'{cid} drawn')
        return loc

    def readout_is(self, page, cid, tip, what):
        self.expect_js(page, f"(document.getElementById('ecr-{cid}') || {{}}).textContent && "
                             f"document.getElementById('ecr-{cid}').textContent.startsWith({json.dumps(tip)})",
                       5000, what)

    def shot(self, page, name, sel=None):
        SHOTS.mkdir(parents=True, exist_ok=True)
        if sel and page.locator(sel).count():
            page.locator(sel).first.screenshot(path=str(SHOTS / f'{name}.png'))
        else:
            page.screenshot(path=str(SHOTS / f'{name}.png'))


class FamiliesTest(ChartCase):
    """10.5 per family, both sizes: words, points, keyboard, tooltips, print, phone, no request off
    this computer."""

    def check_points(self, page, cid, desc):
        """L17: every point drawn is a point of the description; every point of a shown series
        with a tip is drawn."""
        opt = self.option(page, cid)
        self.assertIsNotNone(opt, cid)
        want = tips_of(desc)
        drawn = {}
        cats = [c for c in opt['xcats'] if c]
        for s in opt['series']:
            if str(s['id']).startswith(('aux:', 'ecframe', 'ecpin')):
                continue
            for d in s['data']:
                if d['tip']:
                    drawn[d['tip']] = d['value']
        for tip, val in drawn.items():
            if tip not in want:              # a hatched band's reason: a line of its list
                ds = desc if isinstance(desc, list) else [desc]
                self.assertTrue(any(tip in (d.get('text_alternative') or {}).get('lines', [])
                                    for d in ds), (cid, tip))
                continue
            sid, x, y, pid, d = want[tip]
            xa = d.get('x_axis') or {}
            if isinstance(xa.get('categories'), list):
                self.assertEqual(xa['categories'][val[0]]['pass_id'], pid, (cid, tip))
            elif isinstance(x, (int, float)) and xa.get('magnitude'):
                self.assertAlmostEqual(val[0], abs(x), places=9, msg=(cid, tip))
            elif isinstance(x, (int, float)) and xa.get('clip'):
                self.assertAlmostEqual(val[0], max(xa['min'], min(xa['max'], x)), places=9)
            elif isinstance(x, (int, float)):
                self.assertAlmostEqual(val[0], x, places=9, msg=(cid, tip))
            if (d.get('y_axis') or {}).get('categories') is True:
                self.assertEqual(val[1], y, (cid, tip))
            elif isinstance(y, (int, float)) and d.get('chart_id') != 'card-loads':
                self.assertAlmostEqual(val[1], y, places=9, msg=(cid, tip))
        missing = [t for t, w in want.items() if t not in drawn and (
            isinstance(w[2], (int, float)) or isinstance(w[2], str))]
        self.assertEqual(missing, [], cid)
        return opt

    def walk_keys(self, page, cid):
        """From the chart's Tab stop the arrow keys reach every point of every line, and the
        read-out starts with the point's tip. Returns the tips read."""
        loc = self.chart(page, cid)
        loc.focus()
        opt = self.option(page, cid)
        lines = [s for s in opt['series'] if str(s['id']).startswith(('s:', 'q:'))
                 and any(d['tip'] for d in s['data'])]
        seen = []
        for k, s in enumerate(lines):
            items = [d['tip'] for d in s['data'] if d['tip'] and d['value'][1] is not None]
            if k:
                page.keyboard.press('ArrowDown')
            page.keyboard.press('Home')
            self.readout_is(page, cid, items[0], f'{cid}: the first point of line {k}')
            seen.append(items[0])
            for tip in items[1:]:
                page.keyboard.press('ArrowRight')
                self.readout_is(page, cid, tip, f'{cid}: the read-out says "{tip}"')
                seen.append(tip)
        page.keyboard.press('Escape')
        self.expect_js(page, f"!(document.getElementById('ecr-{cid}') || {{}}).textContent",
                       5000, 'Escape leaves the read-out')
        return seen

    def hover_three(self, page, cid):
        """Three points a pointer can reach on their own (no other point within 14 px): the
        hover shows the point's tip (its first line; a line lying on it is listed after it)."""
        opt = self.option(page, cid)
        self.chart(page, cid)
        pts = [(si, di, d['tip'], s['type'] + ('-h' if isinstance(d['value'][1], str) else ''))
               for si, s in enumerate(opt['series'])
               if str(s['id']).startswith(('s:', 'q:'))
               for di, d in enumerate(s['data']) if d['tip'] and d['value'][1] is not None]
        at = {p[:2]: page.evaluate(PIXEL_JS, [cid, p[0], p[1]]) for p in pts}
        alone = [p for p in pts if all(abs(at[p[:2]][0] - at[q[:2]][0]) +
                                       abs(at[p[:2]][1] - at[q[:2]][1]) >= 14
                                       for q in pts if q[:2] != p[:2])] or pts
        picks = [alone[0], alone[len(alone) // 2], alone[-1]] if len(alone) >= 3 else alone
        for si, di, tip, kind in picks:
            xy = at[(si, di)]
            # a bar is pointed at inside its end (a bar from the axis: below its top, or left of
            # its right end when it lies along a row)
            page.mouse.move(xy[0] - (5 if kind == 'bar-h' else 0), xy[1] + (5 if kind == 'bar' else 0))
            self.expect_js(page, f"() => {{ const t = ({TOOLTIP_JS})({json.dumps(cid)}); "
                                 f"return !!t && t.split('\\n')[0] === {json.dumps(tip)}; }}", 5000,
                           f'{cid}: the tooltip says "{tip}"')
            page.mouse.move(2, 2)

    def test_families_both_sizes(self):
        for demo in FAMILY_DEMOS:
            summary = self.summary_of(self.ids[demo])
            charts = charts_of(summary)
            self.assertTrue(charts, demo)
            for vp in VIEWPORTS:
                with self.subTest(demo=demo, viewport=vp):
                    page = self.open_result(demo, vp)
                    html = page.content()
                    self.assertNotIn('This is a chart about', html)
                    walked = set()
                    for cid, fam, desc in charts:
                        self.chart(page, cid)
                        opt = self.check_points(page, cid, desc)
                        self.assertIs(opt['animation'], False, cid)
                        self.assertTrue(opt['ariaEnabled'], cid)
                        self.assertEqual(opt['label'], label_of(cid, desc), cid)
                        self.assertEqual(opt['aria'], label_of(cid, desc), cid)
                        for z in opt['zoom']:
                            self.assertFalse(z[2], f'{cid}: the wheel never zooms')
                        kind = cid.split('-')[2] if cid.startswith('along-') else cid
                        if kind not in walked and control_listed('readout', fam):
                            walked.add(kind)
                            self.walk_keys(page, cid)
                        if vp == 'desktop':
                            self.hover_three(page, cid)
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.assertEqual(self.off_host, [])
                    self.shot(page, f'families-{demo}-{vp}', '.result')
                    page.context.close()
                    self.contexts.remove(page.context)

    def test_print_every_chart_is_svg_without_controls(self):
        for demo in ('along-coil-demo', 'recipe-demo', 'battery-foil-demo', 'mill-data-demo'):
            with self.subTest(demo=demo):
                page = self.open_page('desktop')
                self.open_run(page, self.ids[demo])
                page.evaluate("document.querySelectorAll('#app details.addon-section:not([open])')"
                              ".forEach(d => { d.open = true; })")
                page.emulate_media(media='print')
                page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
                info = page.evaluate("""() => Array.from(document.querySelectorAll('.ecchart'))
                  .filter(e => e.closest('.noprint') === null && e.getClientRects().length).map(e => ({
                    id: e.getAttribute('data-chart-id'), svg: !!e.querySelector('svg'),
                    canvas: !!e.querySelector('canvas'), marks: e.querySelectorAll('svg path, svg circle, svg rect').length}))""")
                shown = page.evaluate("""() => Array.from(document.querySelectorAll('.ecbar, .ecread, .ectools, .ecpin, .ecchart button'))
                  .filter(e => e.getClientRects().length && getComputedStyle(e).display !== 'none').length""")
                self.assertEqual(shown, 0, 'a button or read-out shows in print')
                for c in info:
                    self.assertTrue(c['svg'] and not c['canvas'], c)
                    self.assertGreater(c['marks'], 10, f'{c["id"]} is blank')
                self.shot(page, f'print-{demo}')
                page.evaluate("window.dispatchEvent(new Event('afterprint'))")
                page.emulate_media(media='screen')
        # the set-up results print their charts; the cause path's pass views are screen-only
        # cards today (noprint) and stay so


class LayerTest(ChartCase):
    """The interaction layer: pinned pass, series on and off, zoom, rows and points, export."""

    def test_pinned_pass_across_charts_and_tables(self):
        # the cause path: a click on a pass in the temperature chart pins it in every pass chart
        page = self.open_result('battery-foil-demo')
        if not control_listed('pin_pass', 'pass_views'):
            self.skipTest('pin_pass is not listed for the pass views')
        opt = self.option(page, 'temperature')
        si, di = next((si, di) for si, s in enumerate(opt['series'])
                      if str(s['id']).startswith('s:') for di, d in enumerate(s['data'])
                      if d['pid'] == 'F1')
        self.chart(page, 'temperature')
        xy = page.evaluate(PIXEL_JS, ['temperature', si, di])
        page.mouse.click(xy[0], xy[1] + 6)
        for cid in ('temperature', 'gauge', 'card-friction', 'card-heatshare'):
            self.expect_js(page, f"() => {{ const el = document.querySelector('.ecchart[data-chart-id=\"{cid}\"]');"
                                 f" const i = el && echarts.getInstanceByDom(el); return !!i && i.getOption().series.some(s => String(s.id).startsWith('ecpin')); }}",
                           5000, f'{cid} marks the pinned pass')
        self.assertIn('Pinned', page.inner_text('[data-ec-pin="temperature"]'))
        self.shot(page, 'pinned-gauge', '[data-ecfig="gauge"]')
        # it survives a redraw of the result (a resize past 40 px redraws it)
        self.resize_redraw(page, 1200)
        self.expect_js(page, "() => { const el = document.querySelector('.ecchart[data-chart-id=\"gauge\"]');"
                             " return echarts.getInstanceByDom(el).getOption().series.some(s => String(s.id).startsWith('ecpin')); }",
                       5000, 'the pin survives a redraw')
        # Escape on a pass chart clears it
        self.chart(page, 'temperature').focus()
        page.keyboard.press('Escape')
        self.expect_js(page, "!document.querySelector('[data-ec-pin=\"temperature\"]').textContent.trim()",
                       5000, 'Escape unpins')
        # the set-up path: T1's pin marks the proposed passes' step and their row (T7)
        page = self.open_result('recipe-demo')
        sv = self.summary_of(self.ids['recipe-demo'])['setup_view']
        pid = sv['passes'][1]['pass_id']
        head = page.locator(f'[data-tc="limits"][data-act="pin"][data-v="{pid}"] >> visible=true').first
        head.scroll_into_view_if_needed()
        head.click()
        self.expect_js(page, "() => { const el = document.querySelector('.ecchart[data-chart-id=\"recipe\"]');"
                             " return echarts.getInstanceByDom(el).getOption().series[0].markArea.data.length > 0; }",
                       5000, 'the proposed-passes chart marks the pinned step')
        self.chart(page, 'recipe')
        self.assertIn('Pinned', page.inner_text('[data-ec-pin="recipe"]'))
        page.evaluate("document.querySelectorAll('#recipe-passes details').forEach(d => { d.open = true; })")
        self.expect_js(page, f"!!document.querySelector('tr.pinned[data-pass-id=\"{pid}\"]')", 5000,
                       'the T7 row of the pinned pass is marked')
        self.shot(page, 'pinned-recipe', '[data-ecfig="recipe"]')
        # a click on another step in the chart pins that pass in T1 too
        opt = self.option(page, 'recipe')
        si = next(i for i, s in enumerate(opt['series']) if s['id'] == 's:proposal')
        other = sv['passes'][2]['pass_id']
        di = next(i for i, d in enumerate(opt['series'][si]['data']) if d['pid'] == other)
        xy = page.evaluate(PIXEL_JS, ['recipe', si, di])
        page.mouse.click(xy[0], xy[1])
        self.expect_js(page, f"!!document.querySelector('.rmat th.pinned [data-v=\"{other}\"], [data-tc=\"limits\"][data-act=\"pin\"][data-v=\"{other}\"][aria-pressed=\"true\"]')"
                             f" || (document.querySelector('[data-table=\"limits\"]') || {{}}).textContent.indexOf('Pinned') >= 0",
                       5000, 'T1 shows the pass pinned from the chart')
        page.locator('[data-ec="unpin"]').first.click()
        self.expect_js(page, "!document.querySelector('tr.pinned')", 5000, 'Unpin clears the rows')

    def test_series_toggle_survives_a_redraw(self):
        if not control_listed('series_toggle', 'along_coil'):
            self.skipTest('series_toggle is not listed')
        page = self.open_result('along-coil-demo')
        summary = self.summary_of(self.ids['along-coil-demo'])
        crown = next(c for c in charts_of(summary) if '-crown-' in c[0])
        cid, sid = crown[0], crown[2]['series'][1]['id']
        btn = page.locator(f'[data-ec="ser"][data-ec-id="{cid}"][data-ec-v="{sid}"]')
        btn.scroll_into_view_if_needed()
        btn.click()
        self.assertEqual(btn.get_attribute('aria-pressed'), 'false')
        gone = (f"() => {{ const el = document.querySelector('.ecchart[data-chart-id=\"{cid}\"]');"
                f" const i = el && echarts.getInstanceByDom(el); return !!i && !i.getOption().series.some(s => s.id === 's:{sid}'); }}")
        self.expect_js(page, gone, 5000, 'the series is hidden')
        self.shot(page, 'series-hidden', f'[data-ecfig="{cid}"]')
        self.resize_redraw(page, 1200)                               # a redraw of the result
        self.expect_js(page, gone, 5000, 'still hidden after the redraw')
        self.assertEqual(page.locator(f'[data-ec="ser"][data-ec-id="{cid}"][data-ec-v="{sid}"]')
                         .get_attribute('aria-pressed'), 'false')
        # pressed again (keyboard): shown
        b = page.locator(f'[data-ec="ser"][data-ec-id="{cid}"][data-ec-v="{sid}"]')
        b.focus()
        page.keyboard.press('Enter')
        self.expect_js(page, gone.replace('!i.getOption()', 'i.getOption()'), 5000, 'shown again')

    def test_zoom_presets_and_no_wheel_zoom(self):
        if not control_listed('zoom', 'along_coil'):
            self.skipTest('zoom is not listed')
        page = self.open_result('along-coil-demo')
        summary = self.summary_of(self.ids['along-coil-demo'])
        tl = next(c for c in charts_of(summary) if c[0].endswith('-timeline'))[2]
        cid, start = tl['chart_id'], tl['zoom_presets'][0]
        self.chart(page, cid)
        before = self.option(page, cid)['zoom'][0]
        box = page.locator(f'.ecchart[data-chart-id="{cid}"]').bounding_box()
        page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        y0 = page.evaluate('window.scrollY')
        page.mouse.wheel(0, 300)
        self.expect_js(page, f'window.scrollY > {y0}', 5000, 'the wheel scrolls the page')
        self.assertEqual(self.option(page, cid)['zoom'][0][:2], before[:2], 'the wheel never zooms')
        btn = page.locator(f'[data-ec="zoom"][data-ec-id="{cid}"][data-ec-v="preset:start"]')
        btn.scroll_into_view_if_needed()
        btn.click()
        self.expect_js(page, f"() => {{ const z = echarts.getInstanceByDom(document.querySelector('.ecchart[data-chart-id=\"{cid}\"]')).getOption().dataZoom[0];"
                             f" return Math.abs(z.startValue - {start['from']}) < 1e-9 && Math.abs(z.endValue - {start['to']}) < 1e-9; }}",
                       5000, 'the "Start" preset shows the magnified start')
        self.assertEqual(btn.get_attribute('aria-pressed'), 'true')
        self.shot(page, 'zoom-start', f'[data-ecfig="{cid}"]')
        page.locator(f'[data-ec="zoom"][data-ec-id="{cid}"][data-ec-v="in"]').click()
        z = self.option(page, cid)['zoom'][0]
        self.assertLess(z[1] - z[0], start['to'] - start['from'])
        page.locator(f'[data-ec="zoom"][data-ec-id="{cid}"][data-ec-v="all"]').click()
        self.expect_js(page, f"() => {{ const z = echarts.getInstanceByDom(document.querySelector('.ecchart[data-chart-id=\"{cid}\"]')).getOption().dataZoom[0];"
                             f" return Math.abs(z.startValue - 0) < 1e-9 && Math.abs(z.endValue - {tl['x_axis']['max']}) < 1e-6; }}",
                       5000, '"Whole coil" shows the whole coil')

    def test_rows_and_points_mark_each_other(self):
        page = self.open_result('along-coil-demo')
        summary = self.summary_of(self.ids['along-coil-demo'])
        tables = [b['table'] for p in summary['along_coil_view']['passes'] for ln in p['lines']
                  for b in ln['blocks'] if (b.get('table') or {}).get('chart_points')]
        page.evaluate("document.querySelectorAll('#along-coil details').forEach(d => { d.open = true; })")
        self.draw_all(page, open_folds=False)
        for t in tables:
            cp = t['chart_points']
            if 'chart_id' in cp:
                crown = next(c for c in charts_of(summary) if c[0] == cp['chart_id'])[2]
                lv = next(x for x in crown['levels'] if x['id'] == cp['series'])
                i = next(i for i, q in enumerate(lv['points']) if q['y'] is not None)
                cid, tip = cp['chart_id'], lv['points'][i]['tip']
                row = page.locator(f'tr[data-point="{t["id"]}:{t["items"][i]["id"]}"]')
            else:
                i = next(i for i, it in enumerate(t['items']) if it['end'] == 'friction_held' and
                         0 < cp['x'][i] < 100)
                cid = cp['chart_ids'][t['items'][i]['end']]
                tail = next(c for c in charts_of(summary) if c[0] == cid)[2]
                tip = next(q['tip'] for r in tail['responses'] for q in r['points']
                           if q['x'] == cp['x'][i])
                row = page.locator(f'tr[data-point="{t["id"]}:{t["items"][i]["id"]}"]')
            with self.subTest(table=t['id']):
                row.scroll_into_view_if_needed()
                y0 = page.evaluate('window.scrollY')
                row.hover()
                self.expect_js(page, f"() => {{ const t = ({TOOLTIP_JS})({json.dumps(cid)}); return !!t && t.split('\\n').indexOf({json.dumps(tip)}) >= 0; }}",
                               5000, f'the row marks its point in {cid}')
                self.assertEqual(page.evaluate('window.scrollY'), y0, 'no scrolling jump')
                page.mouse.move(2, 2)
        # the reverse: pointing at a crown point marks its rows
        t = next(t for t in tables if 'chart_id' in t['chart_points'])
        cid = t['chart_points']['chart_id']
        opt = self.option(page, cid)
        si = next(i for i, s in enumerate(opt['series']) if s['id'] == 's:' + t['chart_points']['series'])
        di = next(i for i, d in enumerate(opt['series'][si]['data']) if d['tip'] and d['value'][1] is not None)
        self.chart(page, cid)
        xy = page.evaluate(PIXEL_JS, [cid, si, di])
        page.mouse.move(xy[0], xy[1])
        self.expect_js(page, f"!!document.querySelector('tr.ecmark[data-point=\"{t['id']}:{t['items'][di]['id']}\"]')",
                       5000, 'the point marks its row')

    def test_recipe_steps_and_hatch_reasons(self):
        """10.6, replacing the checks of ``recipeChart`` and ``tempSvg`` in the unit tests: the
        proposed-passes card draws both step lines with their end labels; the passes of the
        temperature chart are in the description's order (thickest first, made in Python); a
        hatched pass of "Thinner or thicker" says its reason in its tooltip and in the list."""
        page = self.open_result('recipe-demo')
        chart = self.summary_of(self.ids['recipe-demo'])['setup_recipe_view']['chart']
        opt = self.option(page, 'recipe')
        steps = [s for s in opt['series'] if s['id'] in ('s:proposal', 's:plant')]
        self.assertEqual(len(steps), len(chart['series']))
        labels = page.evaluate("""() => echarts.getInstanceByDom(document.querySelector('.ecchart[data-chart-id="recipe"]'))
          .getOption().series.filter(s => s.endLabel && s.endLabel.show).map(s => s.endLabel.formatter)""")
        self.assertEqual(sorted(x.replace('\n', ' ') for x in labels),
                         sorted(s['end_label'] for s in chart['series']))
        step = page.evaluate("""() => echarts.getInstanceByDom(document.querySelector('.ecchart[data-chart-id="recipe"]'))
          .getOption().series.filter(s => s.id === 's:proposal')[0].step""")
        self.assertEqual(step, 'end')
        page = self.open_result('battery-foil-demo')
        summary = self.summary_of(self.ids['battery-foil-demo'])
        temp = summary['pass_view_charts']['temperature']
        opt = self.option(page, 'temperature')
        cats = [c for c in opt['xcats'] if c][0]
        want = [(c['pass_id'] + '\n' if re.fullmatch(r'[A-Z]{1,4}\d{1,2}', c['pass_id'] or '')
                 else '') + c['label'] for c in temp['x_axis']['categories']]
        self.assertEqual(cats, want)
        gauge = summary['pass_view_charts']['gauge']
        hatched = gauge[0]['hatched']
        self.assertTrue(hatched)
        reason = gauge[0]['text_alternative']['lines'][0]
        self.assertIn(hatched[0]['words'], reason)
        opt = self.option(page, 'gauge')
        si = next(i for i, s in enumerate(opt['series']) if s['type'] == 'bar' and s['data'] and
                  s['data'][0]['tip'] == reason)
        self.chart(page, 'gauge')
        xy = page.evaluate(PIXEL_JS, ['gauge', si, 0])
        page.mouse.move(xy[0], xy[1] + 20)
        self.expect_js(page, f"() => {{ const t = ({TOOLTIP_JS})('gauge'); return t === {json.dumps(reason)}; }}",
                       5000, 'the hatched pass says its reason')
        page.locator('[data-eclist="gauge"] > summary').click()
        self.assertIn(reason, page.inner_text('[data-eclist="gauge"]'))

    def test_shared_readout_of_the_time_charts(self):
        """Pointing at a time of the crown chart draws a line at that time on the speed timeline
        of the same pass (linked by the time, never by point number)."""
        page = self.open_result('along-coil-demo')
        summary = self.summary_of(self.ids['along-coil-demo'])
        tl = next(c for c in charts_of(summary) if c[0].endswith('-timeline'))[0]
        cid = next(c for c in charts_of(summary) if '-crown-' in c[0])[0]
        count = ("document.querySelectorAll('.ecchart[data-chart-id=\"" + tl +
                 "\"] svg path').length")
        self.chart(page, tl)
        self.chart(page, cid)
        before = page.evaluate('() => ' + count)
        opt = self.option(page, cid)
        si = next(i for i, s in enumerate(opt['series']) if str(s['id']).startswith('s:'))
        di = next(i for i, d in enumerate(opt['series'][si]['data']) if d['tip'] and
                  d['value'][1] is not None and d['value'][0] > 500)
        xy = page.evaluate(PIXEL_JS, [cid, si, di])
        page.mouse.move(xy[0], xy[1])
        self.expect_js(page, f'() => {count} > {before}', 5000,
                       'the timeline shows a line at the time pointed at')
        line_x = page.evaluate("""([tl, x]) => {
          const el = document.querySelector('.ecchart[data-chart-id="' + tl + '"]');
          return echarts.getInstanceByDom(el).convertToPixel({xAxisIndex: 0}, x); }""",
                               [tl, opt['series'][si]['data'][di]['value'][0]])
        xs = page.evaluate("""(tl) => Array.from(document.querySelectorAll('.ecchart[data-chart-id="' + tl + '"] svg path'))
          .map(p => p.getAttribute('d') || '').filter(d => /^M\\s*[\\d.]+\\s+[\\d.]+\\s*L\\s*[\\d.]+\\s+[\\d.]+$/.test(d.trim()))
          .map(d => d.trim().split(/[ML\\s]+/).filter(Boolean).map(Number)).filter(v => Math.abs(v[0] - v[2]) < 0.6).map(v => v[0])""", tl)
        self.assertTrue(any(abs(x - line_x) < 1.5 for x in xs), (line_x, xs[:20]))
        page.mouse.move(2, 2)
        self.expect_js(page, f'() => {count} <= {before}', 5000, 'the line goes with the pointer')

    def test_readout_lists_lines_that_lie_together(self):
        page = self.open_result('along-coil-demo')
        summary = self.summary_of(self.ids['along-coil-demo'])
        cid, _, crown = next(c for c in charts_of(summary) if '-crown-' in c[0])
        a, b = crown['levels'][0]['points'], crown['levels'][1]['points']
        k = next(i for i, (p, q) in enumerate(zip(a, b)) if p['y'] is not None and q['y'] is not None)
        self.chart(page, cid).focus()
        page.keyboard.press('Home')
        for _ in range(k):
            page.keyboard.press('ArrowRight')
        self.readout_is(page, cid, a[k]['tip'], 'the read-out at that time')
        text = page.evaluate(READOUT_JS, cid)
        self.assertIn(b[k]['tip'], text, 'the other estimate at the same time is read out too')
        self.shot(page, 'readout-crown', f'[data-ecfig="{cid}"]')

    def test_export_png_svg_csv(self):
        page = self.open_result('recipe-demo')
        self.chart(page, 'recipe')
        fold = page.locator('[data-ecfig="recipe"] .ectools')
        fold.locator('summary').click()
        got = {}
        for kind in ('png', 'svg', 'csv'):
            if not control_listed('export_' + kind, 'recipe'):
                continue
            with page.expect_download() as dl:
                page.locator(f'[data-ec="save"][data-ec-id="recipe"][data-ec-v="{kind}"]').click()
            got[kind] = Path(dl.value.path()).read_bytes()
            self.assertTrue(dl.value.suggested_filename.endswith('.' + kind))
        if 'png' in got:
            self.assertTrue(got['png'].startswith(b'\x89PNG\r\n\x1a\n'))
            self.assertGreater(len(got['png']), 5000)
        if 'svg' in got:
            self.assertIn(b'<svg', got['svg'][:200])
        if 'csv' in got:
            self.assertTrue(got['csv'].startswith(b'\xef\xbb\xbf'))
            rows = list(csv.reader(io.StringIO(got['csv'].decode('utf-8-sig'))))
            chart = self.summary_of(self.ids['recipe-demo'])['setup_recipe_view']['chart']
            tips = [q['tip'] for s in chart['series'] for q in s['points']]
            self.assertEqual([r[4] for r in rows[1:]], tips)
            for r, q in zip(rows[1:], [q for s in chart['series'] for q in s['points']]):
                self.assertAlmostEqual(float(r[2]), q['y'], places=6)      # R4: the summary's own


EXTRA_ID = 'b' * 31 + '4'


STRIP_EDGES_JS = """(id) => {
  const el = document.querySelector('.ecchart[data-chart-id="' + id + '"]'), inst = echarts.getInstanceByDom(el);
  const sv = document.querySelector('.result svg[data-barrel]'), rs = sv.getBoundingClientRect(), k = rs.width / sv.viewBox.baseVal.width;
  const ml = +sv.getAttribute('data-ml'), sx = +sv.getAttribute('data-sx'), edge = +sv.getAttribute('data-edge'), w = +sv.getAttribute('data-width');
  const re = el.getBoundingClientRect(), o = inst.getOption(), sw = w * 1000;
  const ruler = [...sv.querySelectorAll('text.softtext')].map(t => t.textContent).filter(t => /^\\d+$/.test(t)).map(Number);
  return {ruler: ruler, labels: o.xAxis[0].axisLabel.customValues, strip: [rs.left + (ml + edge * sx) * k, rs.left + (ml + (edge + w) * sx) * k],
          chart: [re.left + inst.convertToPixel({xAxisIndex: 0}, 0), re.left + inst.convertToPixel({xAxisIndex: 0}, sw)]}; }"""


class WidthAndTimeCardsTest(ChartCase):
    """Steps 3 and 4: the width charts on the strip drawing's scale and their shared pointer with
    the strip drawing, and the valve map's rectangles."""

    def width_cards(self, demo):
        return [c for c in self.summary_of(self.ids[demo])['addon_cards']
                if (c.get('chart') or {}).get('type') in WIDTH_TYPES]

    def test_width_charts_on_the_strip_scale(self):
        for demo in ('battery-foil-demo', 'mill-data-demo', 'realistic-header-demo'):
            cards = self.width_cards(demo)
            self.assertTrue(cards, demo)
            for vp in VIEWPORTS:
                with self.subTest(demo=demo, viewport=vp):
                    page = self.open_result(demo, vp)
                    page.evaluate("document.querySelector('.result svg[data-barrel]').scrollIntoView({block: 'center'})")
                    for card in cards:
                        cid = card['chart_description']['chart_id']
                        self.chart(page, cid)
                        e = page.evaluate(STRIP_EDGES_JS, cid)
                        for a, b in zip(e['strip'], e['chart']):
                            self.assertLessEqual(abs(a - b), 1.0, (cid, e))
                        # the same numbers along the width as the drawing's ruler at this size
                        self.assertEqual(e['labels'], e['ruler'], (cid, e))
                    page.context.close()
                    self.contexts.remove(page.context)

    def test_width_pointer_both_ways(self):
        page = self.open_result('battery-foil-demo')
        cards = self.width_cards('battery-foil-demo')
        ids = [c['chart_description']['chart_id'] for c in cards]
        # pointing at a width chart: a line at that width on the strip drawing
        cid = ids[0]
        self.chart(page, cid)
        box = page.locator(f'.ecchart[data-chart-id="{cid}"]').bounding_box()
        mm = page.evaluate("""([id, x]) => { const el = document.querySelector('.ecchart[data-chart-id="' + id + '"]');
          const inst = echarts.getInstanceByDom(el); return inst.convertFromPixel({xAxisIndex: 0}, x); }""", [cid, box['width'] / 2])
        page.mouse.move(box['x'] + box['width'] / 2, box['y'] + 120)
        self.expect_js(page, "() => !!document.querySelector('.result svg[data-barrel] line.ecwline')", 5000,
                       'the strip drawing shows the line')
        got = float(page.get_attribute('.result svg[data-barrel] line.ecwline', 'data-mm'))
        self.assertLess(abs(got - mm), 5.0)
        page.mouse.move(2, 2)
        self.expect_js(page, "() => !document.querySelector('.result svg[data-barrel] line.ecwline')", 5000,
                       'the line goes with the pointer')
        # pointing at the strip drawing: the pointer line on every width chart, at that width
        sv = page.locator('.result svg[data-barrel]').first
        sv.scroll_into_view_if_needed()
        count = {i: page.evaluate("(id) => document.querySelectorAll('.ecchart[data-chart-id=\"' + id + '\"] svg path').length", i) for i in ids}
        sb = sv.bounding_box()
        page.mouse.move(sb['x'] + sb['width'] * 0.45, sb['y'] + sb['height'] * 0.7)
        for i in ids:
            self.expect_js(page, f"() => document.querySelectorAll('.ecchart[data-chart-id=\"{i}\"] svg path').length > {count[i]}",
                           5000, f'{i} shows the pointer line')
        self.shot(page, 'width-pointer-from-strip', '#where')

    def test_valve_map_rectangles_are_the_spans(self):
        summary = self.summary_of(self.ids['battery-foil-demo'])
        card = next(c for c in summary['addon_cards'] if (c.get('chart') or {}).get('type') == 'valve_map')
        d = card['chart_description']
        spans = next(s for s in d['series'] if s['id'] == 'level')['points']
        page = self.open_result('battery-foil-demo')
        cid = d['chart_id']
        self.chart(page, cid)
        data = page.evaluate("""(id) => { const o = echarts.getInstanceByDom(document.querySelector('.ecchart[data-chart-id="' + id + '"]')).getOption();
          return o.series.filter(s => s.id === 's:level')[0].data.map(d => d.value); }""", cid)
        self.assertEqual(len(data), len(spans))
        for v, q in zip(data, spans):
            self.assertEqual(v[:4], [q['x'], q['y'], q['x2'], q['value']])
        # every span is drawn: a filled rectangle and its outline each
        rects = page.evaluate("(id) => document.querySelectorAll('.ecchart[data-chart-id=\"' + id + '\"] svg path').length", cid)
        self.assertGreaterEqual(rects, 2 * len(spans))
        # the blocked valves say so on their row (the card's own flags)
        dead = [i + 1 for i, x in enumerate(card['chart'].get('no_authority') or []) if x]
        text = page.evaluate("(id) => Array.from(document.querySelectorAll('.ecchart[data-chart-id=\"' + id + '\"] svg text')).map(t => t.textContent).join('|')", cid)
        self.assertEqual(text.count('no authority (blocked)'), len(dead))


class MoreCardTypesTest(ChartCase):
    """The card types no committed demo carries (``bars``, ``records``, ``route_friction``,
    ``cycle``): cards made by band_plain from small hand-made views, in a stored run of the
    battery-foil demo; the checks of 10.5 at both sizes."""

    @classmethod
    def prepare_runs(cls, root, ids):
        src, dst = root / ids['battery-foil-demo'], root / EXTRA_ID
        shutil.copytree(src, dst)
        meta = json.loads((dst / 'meta.json').read_text(encoding='utf-8'))
        meta.update(id=EXTRA_ID, name='four more chart types')
        (dst / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
        summary = json.loads((dst / 'summary.json').read_text(encoding='utf-8'))
        fixtures.add_extra_type_cards(summary, fixtures.committed('battery-foil-demo'))
        (dst / 'summary.json').write_text(json.dumps(summary), encoding='utf-8')
        ids['extra'] = EXTRA_ID

    def test_four_more_card_types(self):
        summary = self.summary_of(EXTRA_ID)
        cards = [c for c in summary['addon_cards']
                 if (c.get('chart') or {}).get('type') in fixtures.EXTRA_CARD_TYPES]
        self.assertEqual(sorted(c['chart']['type'] for c in cards),
                         sorted(fixtures.EXTRA_CARD_TYPES))
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.watch_requests(page)
                self.open_run(page, EXTRA_ID)
                self.draw_all(page)
                for card in cards:
                    cid = card['chart_description']['chart_id']
                    self.chart(page, cid)
                    opt = FamiliesTest.check_points(self, page, cid, card)
                    self.assertIs(opt['animation'], False)
                    self.assertEqual(opt['label'], card['chart_description']['description'])
                    FamiliesTest.walk_keys(self, page, cid)
                    if vp == 'desktop':
                        FamiliesTest.hover_three(self, page, cid)
                    self.shot(page, f'more-{card["chart"]["type"]}-{vp}', f'[data-ecfig="{cid}"]')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.assertEqual(self.off_host, [])
                page.context.close()
                self.contexts.remove(page.context)


class MissingLibraryTest(ChartCase):
    """10.2: a damaged install without the chart library: one line, every list open, the rest of
    the result works."""

    def test_missing_library(self):
        # the app's own answer for a file it does not have (as a damaged install would answer)
        self.allow_refusal(404, r'^/vendor/echarts\.min\.js$')
        # the browser's own words for a script answered with an error page (not the app's)
        self.allow_script_errors = True
        self.allow_failed_requests = True           # the browser drops the refused script
        errors = []
        kept = band_app.VENDOR_FILES
        band_app.VENDOR_FILES = ()
        self.addCleanup(setattr, band_app, 'VENDOR_FILES', kept)
        for demo in ('along-coil-demo', 'battery-foil-demo'):
            for vp in VIEWPORTS:
                with self.subTest(demo=demo, viewport=vp):
                    page = self.open_page(vp)
                    page.on('pageerror', lambda exc: errors.append(str(exc)))
                    page.on('requestfailed', lambda req: errors.append('failed: ' + req.url)
                            if not req.url.endswith('/vendor/echarts.min.js') else None)
                    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and
                            'vendor/echarts.min.js' not in m.text and
                            not m.text.startswith('Failed to load resource') else None)
                    self.open_run(page, self.ids[demo])
                    self.assertEqual(page.locator('.ecmissing').count(), 1)
                    self.assertEqual(page.inner_text('.ecmissing'),
                                     'Charts could not be drawn: the chart library is missing. '
                                     'Reinstall the app.')
                    self.assertEqual(page.locator('.ecchart').count(), 0)
                    closed = page.evaluate("Array.from(document.querySelectorAll('.eclist, [data-ec-cardlist]'))"
                                           ".filter(d => !d.open).length")
                    self.assertEqual(closed, 0, 'every "chart as a list" is open')
                    self.assertGreater(page.locator('.eclist, [data-ec-cardlist]').count(), 0)
                    self.assertEqual(page.locator('#app .partfail').count(), 0)
                    self.assertEqual(self.sideways_overflow(page), 0)
                    self.shot(page, f'missing-{demo}-{vp}')
                    self.assertEqual(errors, [], 'no script error but the missing file')
                    page.context.close()
                    self.contexts.remove(page.context)


if __name__ == '__main__':
    import unittest
    unittest.main()
