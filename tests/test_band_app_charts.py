"""SPEC28 package 10 (steps 1 and 2): the vendored chart library, its route, its packaging, the
chart controls of ``RESULT_CONTROLS``, the developer flag of the build, and the view-model fixes the
package needs (the tail tables' chart points; the screw columns' unit).

The library: the six files are in ``physicroll/_resources/vendor``; ``echarts.min.js`` holds no
``eval(`` and no ``new Function`` (the content policy stays ``script-src 'self'``); the wheel takes
them (``pyproject.toml``) and the installed-wheel check names the same six; the third-party notices
list them. The route: ``GET /vendor/echarts.min.js`` with the headers and the Host check of
``/app.js``, no token, the file's own bytes; any other name under ``/vendor/`` is 404. The page
loads it before ``app.js``. The adapter: every card type the plain layer can emit is drawn either
by the adapter or (until its step) by today's drawing (10.6, replacing the ``chartSvg`` line of
``test_band_app_route_force``)."""
import contextlib
import hashlib
import inspect
import io
import json
from pathlib import Path
import re
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from tests.test_band_app import Client, ServerCase, fake_engine
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'physicroll' / '_resources' / 'vendor'


def _load(path):
    ns = {'__name__': 'check_installed_wheel_module', '__file__': str(path)}
    exec(compile(path.read_text(encoding='utf-8'), str(path), 'exec'), ns)
    return ns


class VendoredFilesTest(unittest.TestCase):
    def test_the_six_files_and_no_eval(self):
        names = band_app.VENDOR_FILES + band_app.VENDOR_LICENCES
        self.assertEqual(sorted(p.name for p in VENDOR.iterdir() if p.is_file()), sorted(names))
        js = (VENDOR / 'echarts.min.js').read_bytes()
        self.assertNotIn(b'eval(', js)
        self.assertNotIn(b'new Function', js)
        self.assertIn(b'window.echarts=', js)
        for lic in band_app.VENDOR_LICENCES:
            self.assertGreater((VENDOR / lic).stat().st_size, 100, lic)
        self.assertIn(b'Apache License', (VENDOR / 'echarts.LICENSE').read_bytes())
        self.assertIn(b'BSD 3-Clause', (VENDOR / 'zrender.LICENSE').read_bytes())
        self.assertIn(b'Mike Bostock', (VENDOR / 'echarts.LICENSE-d3').read_bytes())

    def test_the_recipe_is_committed(self):
        pkg = json.loads((ROOT / 'packaging' / 'echarts' / 'package.json').read_text())
        self.assertEqual(pkg['devDependencies'], {'echarts': '6.1.0', 'esbuild': '0.25.0'})
        lock = json.loads((ROOT / 'packaging' / 'echarts' / 'package-lock.json').read_text())
        self.assertEqual(lock['packages']['node_modules/echarts']['version'], '6.1.0')
        self.assertEqual(lock['packages']['node_modules/esbuild']['version'], '0.25.0')
        entry = (ROOT / 'packaging' / 'echarts' / 'entry.js').read_text()
        for name in ('LineChart', 'BarChart', 'ScatterChart', 'HeatmapChart', 'CustomChart',
                     'GridComponent', 'TooltipComponent', 'LegendComponent',
                     'DataZoomComponent', 'MarkLineComponent', 'MarkAreaComponent',
                     'AriaComponent', 'VisualMapComponent', 'TitleComponent', 'SVGRenderer',
                     'window.echarts = echarts'):
            self.assertIn(name, entry)
        self.assertNotIn('CanvasRenderer', entry)
        build = (ROOT / 'packaging' / 'echarts' / 'build.py').read_text()
        for word in ("'--bundle', '--minify', '--format=iife', '--legal-comments=eof'", "'ci'",
                     '--check', 'sha256'):
            self.assertIn(word, build)
        self.assertIn('node_modules/', (ROOT / 'packaging' / 'echarts' / '.gitignore').read_text())

    def test_wheel_notices_and_installed_check(self):
        py = (ROOT / 'pyproject.toml').read_text()
        data = py[py.index('[tool.setuptools.package-data]'):]
        self.assertIn('"_resources/vendor/*"', data[:data.index('\n]')])
        ns = _load(ROOT / 'scripts' / 'check_installed_wheel.py')
        self.assertEqual(set(ns['VENDOR_FILES']),
                         set(band_app.VENDOR_FILES + band_app.VENDOR_LICENCES))
        self.assertIn('VENDOR_CHECK', inspect.getsource(ns['main']))
        notices = (ROOT / 'packaging' / 'THIRD-PARTY-NOTICES.md').read_text()
        for name in band_app.VENDOR_LICENCES + ('Apache ECharts 6.1.0', 'ZRender', 'tslib',
                                                'BSD-3-Clause', '0BSD'):
            self.assertIn(name, notices)

    def test_the_page_loads_it_before_app_js(self):
        t = assets.PAGE_TEMPLATE
        self.assertIn('<script src="/vendor/echarts.min.js" defer></script>', t)
        self.assertLess(t.index('/vendor/echarts.min.js'), t.index('/app.js'))
        # never joined into app.js (its http:// strings belong to the library only)
        self.assertNotIn('echarts.min.js', assets.APP_JS.replace('/vendor/echarts.min.js', ''))
        self.assertNotIn('http://', assets.APP_JS)


class VendorRouteTest(ServerCase):
    engine = staticmethod(fake_engine)

    def test_served_like_app_js(self):
        resp, body = self.client.request('GET', '/vendor/echarts.min.js', token=False)
        self.assertEqual(resp.status, 200)
        self.assertEqual(body, (VENDOR / 'echarts.min.js').read_bytes())
        self.assertEqual(resp.getheader('Content-Type'), 'text/javascript; charset=utf-8')
        ref, _ = self.client.request('GET', '/app.js', token=False)
        for h in ('Content-Security-Policy', 'X-Content-Type-Options', 'Cache-Control',
                  'Referrer-Policy', 'X-Frame-Options'):
            self.assertEqual(resp.getheader(h), ref.getheader(h), h)
        self.assertEqual(hashlib.sha256(body).hexdigest(),
                         hashlib.sha256((VENDOR / 'echarts.min.js').read_bytes()).hexdigest())

    def test_host_check_and_only_the_one_name(self):
        for host in ('evil.example:80', f'127.0.0.1:{self.server.server_port + 1}'):
            resp, _ = Client(self.server, host=host).request('GET', '/vendor/echarts.min.js',
                                                              token=False)
            self.assertEqual(resp.status, 403, host)
        for path in ('/vendor/echarts.js', '/vendor/echarts.LICENSE', '/vendor/',
                     '/vendor/../app.js', '/vendor/echarts.min.js/x', '/vendor/%2e%2e/app.js',
                     '/vendor/ECHARTS.MIN.JS'):
            resp, _ = self.client.request('GET', path, token=False)
            self.assertEqual(resp.status, 404, path)

    def test_vendor_file_by_fixed_names_only(self):
        with self.assertRaises(ValueError):
            band_app.vendor_file('../band_app.py')
        self.assertEqual(band_app.vendor_file('echarts.min.js')[:20],
                         (VENDOR / 'echarts.min.js').read_bytes()[:20])


class FlagRemovedTest(unittest.TestCase):
    """SPEC28 10.7, step 5: the developer flag ``--charts svg`` and ``meta.chart_engine`` are gone;
    the meta carries the chart families and each control's families."""

    def store(self):
        s = band_app.RunStore.__new__(band_app.RunStore)
        s.presets = {p['id']: p for p in bpl.presets(fixtures.worked_examples())}
        return s

    def test_no_flag(self):
        meta = band_app.page_meta(self.store())
        self.assertNotIn('chart_engine', meta)
        self.assertFalse(hasattr(band_app, 'CHART_ENGINES'))
        self.assertNotIn('chart_engine', inspect.signature(band_app.make_server).parameters)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            band_app.main(['--runs-dir', str(ROOT / 'nonexistent-never-created'), '--charts', 'svg'])
        self.assertFalse((ROOT / 'nonexistent-never-created').exists())
        self.assertNotIn('chart_engine', assets.APP_JS)
        self.assertEqual([c['id'] for c in meta['result_charts']], list(bpl.RESULT_CHART_IDS))
        for c in meta['result_controls']:
            self.assertEqual(c.get('charts'), next(x for x in bpl.RESULT_CONTROLS
                                                   if x['id'] == c['id']).get('charts'))


class ChartControlsTest(unittest.TestCase):
    def test_chart_controls_are_listed(self):
        by = {c['id']: c for c in bpl.RESULT_CONTROLS}
        for cid in ('readout', 'series_toggle', 'zoom', 'export_png', 'export_svg',
                    'export_csv'):
            with self.subTest(control=cid):
                self.assertEqual(by[cid]['tables'], [])
                self.assertTrue(by[cid]['charts'])
                self.assertLessEqual(set(by[cid]['charts']), set(bpl.RESULT_CHART_IDS))
                self.assertIn("'" + cid + "'", assets.APP_JS)
        self.assertEqual(by['zoom']['charts'], ['along_coil', 'cards'])   # step 4: time cards
        self.assertIn('charts', by['pin_pass'])
        self.assertEqual(by['pin_pass']['tables'], ['limits'])


class AdapterCoversCardTypesTest(unittest.TestCase):
    """10.6 (replacing the ``chartSvg`` line of ``test_band_app_route_force``): every card type
    the plain layer can emit is drawn by the adapter (``EC_CARD_TYPES``), except the limits grid,
    which stays hand-drawn (``chartSvg``, O25)."""

    def test_every_card_type_is_drawn(self):
        emitted = set(re.findall(r"t == '(\w+)'", inspect.getsource(bpl._card_series)))
        self.assertIn('route_friction', emitted)
        js = assets.APP_JS
        m = re.search(r"var EC_CARD_TYPES = \[([^\]]*)\]", js)
        adapter = set(re.findall(r"'(\w+)'", m.group(1)))
        cut = js[js.index('function chartSvg('):]
        old = set(re.findall(r"if \(c\.type === '(\w+)'\)", cut[:cut.index('\n  }\n')]))
        self.assertEqual(old, {'limits_grid'})
        self.assertEqual(emitted - adapter, {'limits_grid'})
        self.assertLessEqual(adapter, emitted)


class OldDrawingsRemovedTest(unittest.TestCase):
    """SPEC28 10.7, step 5: no replaced drawing function is left in the built script; the drawings
    that stay hand-drawn are still there."""

    REMOVED = ('multiples', 'tempSvg', 'recipeChart', 'timelineChart', 'speedPanel', 'crownChart',
               'crownMag', 'tailChart', 'widthLines', 'widthBand', 'shapemeterSvg', 'stepResponse',
               'valveMap', 'rangeChart', 'barsChart', 'passLevels', 'recordsChart',
               'routeFrictionChart', 'cycleChart', 'sharesChart', 'loadsChart', 'ecSide')
    KEPT = ('limitsGrid', 'barsHtml', 'marginBar', 'moveBar', 'windowBar', 'endsHtml', 'drawStrip',
            'stripResult', 'alongSvg')

    def test_removed_and_kept(self):
        js = assets.APP_JS
        for name in self.REMOVED:
            self.assertIsNone(re.search(r'function ' + name + r'\(', js), name)
            self.assertIsNone(re.search(r'(?<![\w.\'])' + name + r'\(', js), name)
        for name in self.KEPT:
            self.assertIn('function ' + name + '(', js, name)


class ViewModelFixesTest(unittest.TestCase):
    """Package 8 fixes found by package 10."""

    @classmethod
    def setUpClass(cls):
        cls.summaries = {n: bpl.setup_summary(fixtures.committed(n))
                         for n in ('along-coil-demo', 'recipe-demo')}

    def tables(self):
        for name, s in self.summaries.items():
            for p in s['along_coil_view']['passes']:
                for ln in p['lines']:
                    for b in ln['blocks']:
                        if (b.get('table') or {}).get('columns'):
                            yield name, p, b['table']

    def test_every_cell_has_its_columns_unit(self):
        """A typed cell carries its column's unit: the screw columns ("Exit gauge …", fraction)
        carry the gauge change, never the roll force (in newtons) beside it."""
        n = 0
        for name, p, t in self.tables():
            for j, col in enumerate(t['columns']):
                for it in t['items']:
                    c = it['cells'][j]
                    if c is not None and col['unit'] is not None:
                        self.assertEqual(c['unit'], col['unit'], (name, t['id'], col['id']))
                        n += 1
        self.assertGreater(n, 100)

    def test_screw_cells_are_the_engines_gauge_change(self):
        from physicroll import coil_tail as ct
        r = fixtures.committed('along-coil-demo')
        engine = next(iter(r['setup_check']['along_coil']['passes'].values()))['tail']
        s = self.summaries['along-coil-demo']
        t = next(t for _, _, t in self.tables() if t['id'].endswith('tail-held-screw'))
        states = [x for e in engine['ends'] for x in engine['states'][e]]
        self.assertEqual(len(states), len(t['items']))
        seen_same = 0
        for it, x, row in zip(t['items'], states, t['rows']):
            for k, est in enumerate(ct.ESTIMATES):
                g = (x.get('held_screw') or {}).get(est) or {}
                cell = it['cells'][2 + k]
                if g.get('status') != 'COMPUTED':
                    self.assertIsNone(cell)
                    continue
                self.assertEqual(cell, {'value': bpl.r6(g['change_fraction']), 'unit': 'fraction'})
                if 'the same as' in row[2 + k]:
                    seen_same += 1
        self.assertGreater(seen_same, 0, 'a "the same as in the run" cell is checked')
        self.assertIsNotNone(s)

    def test_tail_tables_name_their_chart_points(self):
        for name, p, t in self.tables():
            if 'tail-held' not in t['id']:
                continue
            cp = t['chart_points']
            self.assertEqual(set(cp['chart_ids']), {it['end'] for it in t['items']})
            for end, cid in cp['chart_ids'].items():
                self.assertIn(cid, [c['chart_id'] for c in p['charts']['tail']])
            self.assertEqual(len(cp['x']), len(t['items']))
            for it, x in zip(t['items'], cp['x']):
                chart = next(c for c in p['charts']['tail']
                             if c['chart_id'] == cp['chart_ids'][it['end']])
                if not chart.get('drawn'):
                    continue
                xs = {q['x'] for r in chart['responses'] for q in r['points']}
                computed = it['cells'][2] is not None
                self.assertEqual(x in xs, computed, (name, t['id'], it['id']))

    def test_chart_words_made_in_python(self):
        """Review of package 10: the crown chart's presets are the description's windows (the same
        at every size), with the hint words of both time charts; every phase has its words; a
        linear estimate goes on and off with its response; the key lines of the tail and of the
        hatched passes are words of the description."""
        ch = self.summaries['along-coil-demo']['along_coil_view']['passes'][0]['charts']
        self.assertEqual(ch['timeline']['zoom_hint'], 'Start: the first 100 s. End: the last 100 s.')
        crown = next(c for c in ch['crown'] if c.get('drawn'))
        self.assertEqual([p['id'] for p in crown['zoom_presets']], ['start', 'end'])
        times = sorted({q['t'] for lv in crown['levels'] for q in lv['points'] if q['v'] is not None})
        self.assertEqual([(bpl.r6(a), bpl.r6(b)) for a, b, _ in bpl.crowd_windows(times, crown['t_end'])],
                         [(p['from'], p['to']) for p in crown['zoom_presets']])
        self.assertTrue(crown['zoom_hint'].startswith('Start: 0 to '))
        for ph in ch['timeline']['phases'] + crown['phases']:
            self.assertTrue(ph['tip'].startswith(ph['name'] + ': '))
        tail = next(c for c in ch['tail'] if c.get('drawn'))
        lin = [x for x in tail['series'] if x['id'].endswith('-linear')]
        self.assertTrue(lin)
        for x in lin:
            self.assertEqual(x['toggle_with'], x['id'][:-len('-linear')])
        self.assertEqual([k['id'] for k in tail['key_notes']], ['linear', 'tolerance'])
        gauge = bpl.plain_summary(fixtures.committed('battery-foil-demo'))['pass_view_charts']['gauge']
        self.assertEqual(gauge[0]['key_notes'][0]['words'], 'Hatched pass: not credible, left out')

    def test_the_summary_is_revision_4(self):
        # revision 4 since SPEC28 package 10; SPEC29 package 18 raised it to 5 (added keys only:
        # the thin and doubled views, the spray bands), so a summary of this app is 4 or newer
        for s in self.summaries.values():
            self.assertGreaterEqual(s['schema_revision'], 4)
            self.assertEqual(s['schema_revision'], bpl.SCHEMA_REVISION)


if __name__ == '__main__':
    unittest.main()
