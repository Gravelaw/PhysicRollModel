"""Issue 97: the 3D view, at the laptop size of the guide images (1366 x 900) and at 1920 x 1080.

Off by default: no canvas, no request for the 3D library, and turning it on and off again leaves
step 3 and the cause result as they were (the same DOM, the charts' own drawing aside). On: step
3 "Your mill" shows the mill drawn (a canvas with pixels that are not all the background); a
place selected opens its question groups in the form and lists them; the cause result has the
card "On the mill" right after the headline, the best-fitting cause's place highlighted, the
bands on the strip, and selecting another cause moves the highlight; Pause stops the motion and
reduced motion starts without it. The bands are labelled at the positions of the result; the card
stays in view while the shortlist is read (above it at 1366, beside it at 1920, where step 3 has
the model beside the questions); the three fixed views, the fold of the part colours, the one
label outside its part and the rolls the strip turns are checked the same way. Without WebGL the toggle says one sentence and nothing else
changes. The state is read from the panel's data attributes, never from pixels (apart from the
one "not blank" check). Headless Chromium draws WebGL in software (SwiftShader); no flag needed.
"""
from physicroll import band_plain as bpl

from tests_browser.base import BrowserCase

SIZE = {'width': 1366, 'height': 900}
WIDE = {'width': 1920, 'height': 1080}
EXAMPLE = 'example_battery_foil'
DEMO = 'battery-foil-demo'
# the #app DOM without what ECharts draws (its element ids are new on every drawing) and without
# the focus mark the result's first opening puts on its headline (any redraw of a result drops it)
DOM_JS = """() => { const c = document.getElementById('app').cloneNode(true);
  c.querySelectorAll('.ecchart').forEach(e => { e.innerHTML = ''; e.removeAttribute('_echarts_instance_'); });
  c.querySelectorAll('.headline .text[tabindex]').forEach(e => e.removeAttribute('tabindex'));
  return c.innerHTML; }"""
# share of the canvas pixels that differ from its corner pixel (the background)
PIXELS_JS = """() => { const cv = document.querySelector('.m3d canvas'); if (!cv) return -1;
  const t = document.createElement('canvas'); t.width = cv.width; t.height = cv.height;
  const g = t.getContext('2d'); g.drawImage(cv, 0, 0);
  const d = g.getImageData(0, 0, t.width, t.height).data; let n = 0;
  for (let i = 0; i < d.length; i += 4) {
    if (Math.abs(d[i] - d[0]) + Math.abs(d[i + 1] - d[1]) + Math.abs(d[i + 2] - d[2]) > 24) n++; }
  return n / (d.length / 4); }"""
NO_WEBGL = """(() => { const g = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (k, o) {
    return /webgl/.test(String(k)) ? null : g.call(this, k, o); }; })();"""


class View3D(BrowserCase):
    engine_demo = DEMO

    def _page(self, **kw):
        page = self.open_page(SIZE, **kw)
        self.lib = []
        page.on('request', lambda r: self.lib.append(r.url) if 'three.min.js' in r.url else None)
        return page

    def _step3(self, page):
        self.goto(page)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.click('.progress [data-step="mill"]')
        page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        page.wait_for_function("() => /No problems found/.test(document.getElementById('side').textContent)")

    def _toggle(self, page, on):
        if page.is_checked('#t3d') != on:
            page.click('#t3d')
        self.assertEqual(page.is_checked('#t3d'), on)

    def _ready(self, page):
        page.wait_for_selector('.m3d[data-m3d-state="ready"]')

    def test_off_by_default_same_dom(self):
        page = self._page()
        self._step3(page)
        self.assertFalse(page.is_checked('#t3d'))
        self.assertEqual(page.locator('.topbar label.t3d').inner_text().strip(), '3D view')
        self.assertEqual(page.eval_on_selector_all('.topbar button', 'els => els.map(e => e.textContent.trim())'),
                         ['New screening', 'Previous runs'])
        self.assertEqual(page.locator('canvas').count(), 0)
        self.assertEqual(page.locator('.m3d').count(), 0)
        before = page.evaluate(DOM_JS)
        self._toggle(page, True)
        self._ready(page)
        self.assertEqual(page.locator('.m3d canvas').count(), 1)
        self._toggle(page, False)
        page.wait_for_load_state('networkidle')
        self.assertEqual(page.locator('canvas').count(), 0)
        self.assertEqual(page.evaluate(DOM_JS), before)
        # the cause result: the same, with the card only while the toggle is on
        self.open_run(page, self.ids[DEMO])
        self.assertEqual(page.locator('#onmill').count(), 0)
        before = page.evaluate(DOM_JS)
        self._toggle(page, True)
        self._ready(page)
        self.assertEqual(page.locator('#onmill canvas').count(), 1)
        self._toggle(page, False)
        page.wait_for_load_state('networkidle')
        self.assertEqual(page.locator('canvas').count(), 0)
        self.assertEqual(page.locator('#onmill').count(), 0)
        self.assertEqual(page.evaluate(DOM_JS), before)
        self.screenshot(page, 'k97-result-off', full_page=False)
        self.assert_clean()

    def test_never_loaded_while_off(self):
        page = self._page()
        self._step3(page)
        self.open_run(page, self.ids[DEMO])
        self.assertEqual(self.lib, [])
        self.assertFalse(page.evaluate('() => !!window.THREE'))
        self._toggle(page, True)
        self._ready(page)
        self.assertEqual(len(self.lib), 1)
        self.assert_clean()

    def test_step3_model_and_places(self):
        page = self._page()
        self.goto(page)
        self._toggle(page, True)                       # turned on on the front screen
        self._step3(page)
        self._ready(page)
        self.assertGreater(page.evaluate(PIXELS_JS), 0.05)       # the mill is drawn
        self.assertIn('not a simulation of your mill', page.inner_text('.m3d .m3d-honest'))
        places = page.eval_on_selector_all('.m3d [data-m3d-place]', 'els => els.map(e => e.dataset.m3dPlace)')
        self.assertIn('sprays', places)
        self.assertIn('off', places)
        self.assertGreater(page.locator('.m3d-pl .m3d-mark').count(), 0)   # key values still typical
        self.screenshot(page, 'k97-step3-on', full_page=False)
        # a place: its groups open in the form and are listed beside the model
        self.assertFalse(page.evaluate("() => document.querySelector('details[data-group=\"sprays\"]').open"))
        page.click('.m3d-pl[data-m3d-place="sprays"]')
        page.wait_for_selector('.m3d[data-m3d-place="sprays"]')
        self.assertTrue(page.evaluate("() => document.querySelector('details[data-group=\"sprays\"]').open"))
        self.assertTrue(page.evaluate("() => document.querySelector('details[data-more=\"addons\"]').open"))
        self.assertTrue(page.evaluate("() => document.querySelector('details[data-more=\"mill:Spray header\"]').open"))
        self.assertEqual(page.get_attribute('.m3d-pl[data-m3d-place="sprays"]', 'aria-pressed'), 'true')
        titles = page.eval_on_selector_all('#m3d-side [data-m3d-go]', 'els => els.map(e => e.textContent)')
        self.assertIn('The spray nozzles: data sheet and where they hit the roll', titles)
        self.assertGreater(page.locator('#app .m3d-here').count(), 1)
        self.screenshot(page, 'k97-step3-place', full_page=False)
        # "Go" leads to the group in the form
        i = titles.index('The spray nozzles: data sheet and where they hit the roll')
        page.click(f'#m3d-side [data-m3d-go="{i}"]')
        self.assertTrue(page.evaluate("() => document.activeElement === document.querySelector('details[data-group=\"sprays\"] > summary')"))
        # another place moves the mark; the same place again clears it
        page.click('.m3d-pl[data-m3d-place="work_rolls"]')
        page.wait_for_selector('.m3d[data-m3d-place="work_rolls"]')
        page.click('.m3d-pl[data-m3d-place="work_rolls"]')
        page.wait_for_selector('.m3d[data-m3d-place=""]')
        self.assertEqual(page.locator('#app .m3d-here').count(), 0)
        # a click on the model selects the part under it (the stand at the centre of the view)
        box = page.locator('.m3d canvas').bounding_box()
        page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        picked = page.get_attribute('.m3d', 'data-m3d-place')
        self.assertIn(picked, [p for p in places if p != 'off'])
        self.assertEqual(page.get_attribute(f'.m3d-pl[data-m3d-place="{picked}"]', 'aria-pressed'), 'true')
        # remembered over a reload (this tab), as the set-up view is
        page.reload()
        self._ready(page)
        self.assertTrue(page.is_checked('#t3d'))
        self.assert_clean()

    def test_result_card_and_highlight(self):
        page = self._page()
        self.goto(page)
        self._toggle(page, True)
        self.open_run(page, self.ids[DEMO])
        self._ready(page)
        card = page.evaluate("() => { const c = document.getElementById('onmill'); "
                             "return {prev: !!c.previousElementSibling.querySelector('.headline'), "
                             "next: c.nextElementSibling.id}; }")
        self.assertEqual(card, {'prev': True, 'next': 'shortlist'})
        summary = self.summary_of(self.ids[DEMO])
        best = summary['shortlist_ids'][0]
        self.assertEqual(best, 'nozzle_thermal_stripe')
        st = page.evaluate("() => Object.assign({}, document.querySelector('#onmill .m3d').dataset)")
        self.assertEqual(st['m3dCause'], best)
        self.assertEqual(st['m3dPlace'], 'sprays')
        self.assertEqual(st['m3dBands'], str(len(summary['strip_view']['observed_positions_m'])))
        self.assertTrue(st['m3dNozzles'])
        self.assertEqual(st['m3dPlaying'], 'yes')
        self.assertGreater(page.evaluate(PIXELS_JS), 0.05)
        self.assertIn('Best-fitting cause', page.inner_text('#onmill .m3d-side'))
        page.evaluate("document.getElementById('onmill').scrollIntoView()")
        self.screenshot(page, 'k97-result-best', full_page=False)
        # Pause stops the motion
        page.click('#onmill [data-m3d-act="play"]')
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-playing'), 'no')
        self.assertEqual(page.inner_text('#onmill [data-m3d-act="play"]'), 'Play')
        # another cause in the shortlist moves the highlight
        page.click('#shortlist [data-cause="incoming_ridge_coil_buildup"]')
        page.wait_for_selector('#onmill .m3d[data-m3d-cause="incoming_ridge_coil_buildup"]')
        self._ready(page)
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-place'), 'unwind')
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-nozzles'), '')
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-playing'), 'no')   # still paused
        page.click('#shortlist [data-cause="grinding_feed_marks"]')
        page.wait_for_selector('#onmill .m3d[data-m3d-place="work_rolls"]')
        page.evaluate("document.getElementById('onmill').scrollIntoView()")
        self.screenshot(page, 'k97-result-other', full_page=False)
        # zoom and reset keep the state
        page.click('#onmill [data-m3d-act="in"]')
        page.click('#onmill [data-m3d-act="reset"]')
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-place'), 'work_rolls')
        self.assert_clean()

    def test_reduced_motion_starts_still(self):
        page = self._page()
        page.emulate_media(reduced_motion='reduce')
        self.goto(page)
        self._toggle(page, True)
        self.open_run(page, self.ids[DEMO])
        self._ready(page)
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-playing'), 'no')
        self.assertEqual(page.inner_text('#onmill [data-m3d-act="play"]'), 'Play')
        self.assert_clean()

    def test_without_webgl(self):
        page = self._page(init_script=NO_WEBGL)
        self._step3(page)
        before = page.evaluate(DOM_JS)
        page.click('#t3d')
        self.assertFalse(page.is_checked('#t3d'))
        self.assertTrue(page.is_disabled('#t3d'))
        self.assertEqual(page.inner_text('#t3d-no'), '3D is not available on this computer.')
        page.wait_for_load_state('networkidle')
        self.assertEqual(page.locator('canvas').count(), 0)
        self.assertEqual(page.evaluate(DOM_JS), before)
        self.assertEqual(self.lib, [])
        self.assert_clean()

    # ------------------------------------------------------------------ colours, bands, labels
    def _result(self, size=SIZE, demo=DEMO, **media):
        page = self.open_page(size)
        if media:
            page.emulate_media(**media)
        self.goto(page)
        self._toggle(page, True)
        self.open_run(page, self.ids[demo])
        self._ready(page)
        return page

    def _box(self, page, sel):
        return page.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); "
                             "return [r.left, r.top, r.right, r.bottom]; }", sel)

    def _still(self, page):
        page.wait_for_selector('.m3d[data-m3d-moving="no"]')
        page.evaluate('() => new Promise(r => requestAnimationFrame(() => r()))')

    def test_part_colours_fold(self):
        page = self._result()
        kinds = page.eval_on_selector_all('#onmill .m3d-legend li', 'els => els.map(e => e.dataset.kind)')
        self.assertEqual(kinds, [k[0] for k in bpl.MILL_PART_KINDS] + ['selected', 'band'])
        colours = page.eval_on_selector_all('#onmill .m3d-sw', 'els => els.map(e => getComputedStyle(e).backgroundColor)')
        self.assertEqual(len(set(colours)), len(colours))
        self.assertTrue(page.is_visible('#onmill .m3d-legend ul'))
        page.click('#onmill .m3d-legend > summary')
        self.assertFalse(page.is_visible('#onmill .m3d-legend ul'))
        page.click('#shortlist [data-cause="grinding_feed_marks"]')         # drawn again: still folded
        page.wait_for_selector('#onmill .m3d[data-m3d-place="work_rolls"]')
        self.assertFalse(page.is_visible('#onmill .m3d-legend ul'))
        self.assert_clean()

    def test_bands_at_their_positions(self):
        page = self._result()
        sv = self.summary_of(self.ids[DEMO])['strip_view']
        mm = [round((x - sv['strip_start_m']) * 1000) for x in sv['observed_positions_m']]
        width = (sv['strip_end_m'] - sv['strip_start_m']) * 1000
        labels = page.eval_on_selector_all('#onmill .m3d-band', 'els => els.map(e => [Number(e.dataset.mm), e.textContent])')
        self.assertEqual(sorted(x[0] for x in labels), sorted(mm))
        for v, text in labels:
            self.assertEqual(text, f'{v:,} mm')
        # the words of "Where across the width" name the same positions
        tips = ' '.join(page.eval_on_selector_all('#where .band', 'els => els.map(e => e.dataset.tip)'))
        for v in mm:
            self.assertIn(f'at {v:,} mm from the strip edge', tips)
        # seen from above each band is drawn at its share of the strip's width, the edge nearest
        # nozzle 1 at the top
        page.click('[data-m3d-view-go="above"]')
        page.wait_for_selector('.m3d[data-m3d-view="above"][data-m3d-moving="no"]')
        self._still(page)
        got = page.evaluate("""() => { const m = document.querySelector('#onmill .m3d');
          return {edges: m.dataset.m3dStripEdges.split(' ').map(p => Number(p.split(',')[1])),
            bands: Array.from(m.querySelectorAll('.m3d-band')).map(e => [Number(e.dataset.mm), Number(e.dataset.y)])}; }""")
        top, bottom = got['edges']
        self.assertGreater(bottom - top, 20)
        for v, y in got['bands']:
            self.assertAlmostEqual((y - top) / (bottom - top), v / width, delta=0.03)
        self.assert_clean()

    def test_one_label_outside_its_part(self):
        page = self._result()
        for view in ('whole', 'stand', 'above'):
            page.click(f'[data-m3d-view-go="{view}"]')
            page.wait_for_selector(f'.m3d[data-m3d-view="{view}"][data-m3d-moving="no"]')
            self._still(page)
            self.assertEqual(page.locator('#onmill .m3d-lab').count(), 1, view)
            got = page.evaluate("""() => { const l = document.querySelector('.m3d-lab'), s = document.querySelector('.m3d-stage');
              return {lab: [l.offsetLeft, l.offsetTop, l.offsetLeft + l.offsetWidth, l.offsetTop + l.offsetHeight],
                stage: [s.clientWidth, s.clientHeight], part: l.dataset.part.split(' ').map(p => p.split(',').map(Number)),
                bands: Array.from(document.querySelectorAll('.m3d-band')).map(b => [b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]),
                lead: document.querySelectorAll('.m3d-labels line.on').length}; }""")
            x0, y0, x1, y1 = got['lab']
            self.assertGreaterEqual(min(x0, y0), 0)
            self.assertLessEqual(x1, got['stage'][0])
            self.assertLessEqual(y1, got['stage'][1])
            self.assertEqual(got['lead'], 1)
            for a, b, c, d in got['part'] + got['bands']:       # apart from the part and the bands
                self.assertTrue(x1 <= a or x0 >= c or y1 <= b or y0 >= d, (view, got))
        self.assert_clean()

    def test_views_and_motion(self):
        page = self._result()
        panel = '#onmill .m3d'
        self.assertEqual(page.get_attribute(panel, 'data-m3d-view'), 'whole')
        self.assertEqual(page.eval_on_selector_all('[data-m3d-view-go]', 'els => els.map(e => e.textContent)'),
                         ['Whole line', 'The stand', 'From above'])
        page.click('[data-m3d-view-go="stand"]')
        page.wait_for_selector(panel + '[data-m3d-view="stand"][data-m3d-moving="no"]')
        self.assertEqual(page.get_attribute('[data-m3d-view-go="stand"]', 'aria-pressed'), 'true')
        # a turned model is none of the fixed views, stays turned when another cause is selected
        # and goes back with "Reset view"
        page.focus('#onmill canvas')
        page.keyboard.press('ArrowLeft')
        self.assertEqual(page.get_attribute(panel, 'data-m3d-view'), 'free')
        self.assertEqual(page.locator('[data-m3d-view-go][aria-pressed="true"]').count(), 0)
        page.click('#shortlist [data-cause="grinding_feed_marks"]')
        page.wait_for_selector(panel + '[data-m3d-place="work_rolls"]')
        self.assertEqual(page.get_attribute(panel, 'data-m3d-view'), 'free')
        page.click('#onmill [data-m3d-act="reset"]')
        page.wait_for_selector(panel + '[data-m3d-view="whole"][data-m3d-moving="no"]')
        # reduced motion: at once
        page = self._result(reduced_motion='reduce')
        page.click('[data-m3d-view-go="above"]')
        self.assertEqual(page.evaluate("() => { document.querySelector('[data-m3d-view-go=\"stand\"]').click(); "
                                       "const d = document.querySelector('#onmill .m3d').dataset; return [d.m3dView, d.m3dMoving]; }"),
                         ['stand', 'no'])
        self.assert_clean()

    def test_light_enough(self):
        page = self._result()
        tris, calls = map(int, page.get_attribute('#onmill .m3d', 'data-m3d-cost').split())
        self.assertLess(tris, 40000)
        self.assertLess(calls, 260)

    # ------------------------------------------------------------------ the card and the shortlist
    def test_card_stays_while_the_shortlist_is_read(self):
        page = self._result()
        page.evaluate("window.scrollTo(0, document.getElementById('onmill').getBoundingClientRect().top + scrollY - 62)")
        # the start of the shortlist is seen under the card
        first = self._box(page, '#shortlist .bar')
        self.assertLess(first[3], 900)
        causes = page.eval_on_selector_all('#shortlist .bar', 'els => els.filter(e => e.checkVisibility()).map(e => e.dataset.cause)')
        self.assertGreater(len(causes), 5)
        page.focus(f'#shortlist [data-cause="{causes[-1]}"]')
        for cause in (causes[-1], 'incoming_ridge_coil_buildup'):
            page.click(f'#shortlist [data-cause="{cause}"]')
            page.wait_for_selector(f'#onmill .m3d[data-m3d-cause="{cause}"]')
            self._ready(page)
            bar = self._box(page, '.resbar')
            card, stage = self._box(page, '#onmill'), self._box(page, '#onmill .m3d-stage')
            self.assertGreaterEqual(stage[1], bar[3] - 1)             # the whole picture is in view
            self.assertLess(card[3], 500)                             # and leaves room for the list
            detail = self._box(page, f'#detail-{cause}')
            self.assertGreaterEqual(detail[1], card[3] - 1)           # the opened cause starts below it
            self.assertLess(detail[1], 860)
            name = page.inner_text(f'#shortlist [data-cause="{cause}"] .nm b')
            self.assertEqual(page.inner_text('#onmill .m3d-side h3'), name)
            self.assertIn(name, page.inner_text('#onmill .m3d-lab.on'))
        # "Shortlist" in the bar leads to its heading, below the card
        page.click('.rb-chip[href="#shortlist"]')
        page.wait_for_timeout(100)
        self.assertGreaterEqual(self._box(page, '#shortlist h2')[1], self._box(page, '#onmill')[3] - 1)
        # past the shortlist the card is gone
        page.evaluate("document.getElementById('checknext').scrollIntoView()")
        self.assertLessEqual(self._box(page, '#onmill')[3], self._box(page, '#checknext')[1])
        self.assertLess(self._box(page, '#onmill')[1], 0)
        self.assert_clean()

    def test_wheel_scrolls_the_page_until_the_model_is_clicked(self):
        page = self._result()
        page.evaluate("window.scrollTo(0, document.getElementById('onmill').getBoundingClientRect().top + scrollY - 62)")
        y = page.evaluate('scrollY')
        b = page.locator('#onmill canvas').bounding_box()
        page.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
        page.mouse.wheel(0, 200)
        page.wait_for_function(f'() => scrollY > {y + 100}')
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-view'), 'whole')
        page.focus('#onmill canvas')
        y = page.evaluate('scrollY')
        page.mouse.wheel(0, 200)
        page.wait_for_selector('#onmill .m3d[data-m3d-view="free"]')
        self.assertEqual(page.evaluate('scrollY'), y)
        self.assert_clean()

    def test_wide_window_side_by_side(self):
        page = self._result(WIDE)
        card, short = self._box(page, '#onmill'), self._box(page, '#shortlist')
        self.assertGreater(card[0], short[2])                         # beside, not above
        self.assertAlmostEqual(card[1], short[1], delta=2)
        page.click('#shortlist [data-cause="grinding_feed_marks"]')
        page.wait_for_selector('#onmill .m3d[data-m3d-place="work_rolls"]')
        page.evaluate("document.getElementById('detail-grinding_feed_marks').scrollIntoView({block: 'start'})")
        page.wait_for_timeout(100)
        card = self._box(page, '#onmill')
        self.assertGreaterEqual(self._box(page, '#onmill .m3d-stage')[1], self._box(page, '.resbar')[3] - 1)
        self.assertLessEqual(card[3], WIDE['height'])
        self.assertEqual(self.sideways_overflow(page), 0)
        # step 3: beside the questions, still in view further down
        self._step3(page)
        self._ready(page)
        model, form = self._box(page, '.m3d'), self._box(page, '.m3dform')
        self.assertGreater(model[0], form[2])
        page.evaluate("window.scrollTo(0, document.querySelector('.m3dform').getBoundingClientRect().top + scrollY + 500)")
        page.wait_for_timeout(100)
        stage = self._box(page, '.m3d-stage')
        self.assertGreaterEqual(stage[1], 0)
        self.assertLess(stage[3], WIDE['height'])
        self.assertEqual(self.sideways_overflow(page), 0)
        self.assert_clean()

    def test_step3_on_top_at_1366(self):
        page = self._page()
        self.goto(page)
        self._toggle(page, True)
        self._step3(page)
        self._ready(page)
        page.evaluate("document.querySelector('.m3dcols').parentNode.scrollIntoView()")
        page.wait_for_timeout(100)
        model, form = self._box(page, '.m3d'), self._box(page, '.m3dform')
        self.assertLessEqual(model[3], form[1])
        runbar = self._box(page, '.runbar')
        self.assertLess(self._box(page, '#f-preset')[3], runbar[1])     # the first questions show
        self.assertLess(self._box(page, '#ownmill')[3], runbar[1])
        self.assert_clean()

    def test_result_without_bands(self):
        page = self._result(demo='bearing-order-demo')
        self.assertEqual(page.get_attribute('#onmill .m3d', 'data-m3d-bands'), '0')
        self.assertEqual(page.locator('#onmill .m3d-band').count(), 0)
        self.assertEqual(page.locator('#onmill .m3d-legend [data-kind="band"]').count(), 0)
        self.assertTrue(page.get_attribute('#onmill .m3d', 'data-m3d-place'))
        self.assert_clean()

    def test_rolls_the_strip_turns(self):
        page = self._page()
        self.goto(page)
        self._toggle(page, True)
        page.click('[data-example="example_along_coil"]')
        page.click('.progress [data-step="mill"]')
        self._ready(page)
        self.assertEqual(page.get_attribute('.m3d', 'data-m3d-idle'), 'entry: exit:')
        self.assertEqual(page.get_attribute('.m3d', 'data-m3d-lies'), '3 of 3')
        page.click('.m3d-pl[data-m3d-place="exit_rolls"]')         # leads to the question too
        titles = page.eval_on_selector_all('#m3d-side [data-m3d-go]', 'els => els.map(e => e.textContent)')
        fold = page.evaluate("() => document.getElementById('f-q-idle_rolls').closest('details').querySelector('summary').textContent.trim()")
        self.assertTrue(any(t and fold.startswith(t) for t in titles), (titles, fold))
        rows = (('exit', 250), ('entry', 180), ('exit', 400))
        for i, (side, d) in enumerate(rows):
            page.click('[data-list-add="idle_rolls"]')
            row = f'[data-list="idle_rolls"][data-row="{i}"]'
            page.select_option(row + '[data-field="side"]', side)
            page.fill(row + '[data-field="diameter_m"]', str(d))
            page.fill(row + '[data-field="inertia_kg_m2"]', '1')
            page.keyboard.press('Tab')
        page.wait_for_selector('.m3d[data-m3d-idle="entry:180 exit:250+400"]')
        # the strip still lies on every roll: the entry, flatness and exit rolls and these three
        self.assertEqual(page.get_attribute('.m3d', 'data-m3d-lies'), '6 of 6')
        self.assertIn('2 more rolls the strip turns: 250 mm, 400 mm', page.inner_text('#m3d-side'))
        page.wait_for_load_state('networkidle')
        # the check of the answers refuses a row while it is half typed, with or without the 3D view
        self.problems[:] = [p for p in self.problems if '/api/case/check' not in p]
