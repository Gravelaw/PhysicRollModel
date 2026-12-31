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
one "not blank" check). Package 2: the card on a set-up result (the class SetupOnTheMill). Headless Chromium draws WebGL in software (SwiftShader); no flag needed.
Package 3 (the class OverlaysOnTheMill): the control "Show", the numbers drawn against the summary's.
Package 7 (the class ComputedValues): "Computed values", the arrows and plates against the list and the summary.
Package 4 (the class StepsAndFaults): the picture in steps 1 and 2, the card on holes and edge faults.
"""
import json
from pathlib import Path
import shutil

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from physicroll import band_width as bw

from tests_browser import fixtures
from tests_browser.base import BrowserCase
from tests_browser.test_rows import FONT_JS, FONTS, HAS_FONT_JS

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

    def test_without_webgl_from_the_front_page(self):
        # the switch kept from before (a browser whose WebGL went away) says so too; the page works
        page = self._page(init_script=NO_WEBGL)
        self.goto(page)
        page.click('#t3d')
        self.assertEqual(page.inner_text('#t3d-no'), '3D is not available on this computer.')
        self.assertFalse(page.is_checked('#t3d'))
        self.screenshot(page, 'k97-no-webgl', full_page=False)
        page.click('[data-way-kind="scratch"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_selector('#f-q-scratch_look')
        self.assertTrue(page.is_checked("input[data-chip='fault_kind'][data-v='\"scratch\"']"))
        page.wait_for_function("() => Object.keys(sessionStorage).length > 0")
        page.wait_for_timeout(600)
        page.evaluate("""() => Object.keys(sessionStorage).forEach(k => {
            try { const o = JSON.parse(sessionStorage[k]);
              if (o && typeof o === 'object' && 'values' in o) { o.view3d = true; sessionStorage[k] = JSON.stringify(o); }
            } catch (e) { /* another entry */ } })""")
        page.reload()
        page.wait_for_selector('#t3d-no:not([hidden])')
        self.assertFalse(page.is_checked('#t3d'))
        self.assertTrue(page.is_disabled('#t3d'))
        page.wait_for_selector('#f-q-scratch_look')
        self.open_run(page, self.ids[DEMO])
        self.assertEqual(page.locator('#onmill, .m3d, canvas').count(), 0)
        self.assertGreater(page.locator('#shortlist').count(), 0)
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


def expected_status(sv, label):
    """{place: kind} of a pass, worked out from the summary the page is sent: a part takes the
    worst kind among its rows (``band_plain.MILL_ROW_PLACES`` and ``MILL_ROW_KINDS``)."""
    order = [k[0] for k in bpl.MILL_ROW_KINDS]
    p = next(x for x in sv['passes'] if x['label'] == label)
    rows = [r for g in p['groups'] for r in g['rows']]
    if p['is_last']:
        rows += sv['route_rows']
    out = {}
    for r in rows:
        for place in bpl.MILL_ROW_PLACES[r['id']]:
            if r['kind'] in order and place != bpl.MILL_PLACE_OFF:
                out[place] = min(out.get(place, r['kind']), r['kind'], key=order.index)
    return out


SETUP = 'along-coil-demo'
M3D = '#onmill .m3d'


class SetupOnTheMill(BrowserCase):
    """Package 2: "Check a set-up" on the model."""
    engine_demo = SETUP

    def _open(self, size=SIZE, demo=SETUP, on=True, **media):
        page = self.open_page(size)
        if media:
            page.emulate_media(**media)
        self.goto(page)
        if on:
            page.set_checked('#t3d', True)
        self.open_run(page, self.ids[demo])
        if on:
            page.wait_for_selector(f'{M3D}[data-m3d-state="ready"]', timeout=60000)
        self.view = self.summary_of(self.ids[demo])
        return page

    def _status(self, page):
        got = page.get_attribute(M3D, 'data-m3ds-status')
        return dict(x.split(':') for x in got.split())

    def _num(self, page, name):
        return float(page.get_attribute(M3D, 'data-m3ds-' + name))

    def _seek(self, page, v):
        page.evaluate("""v => { const e = document.getElementById('m3ds-time'); e.value = v;
            e.dispatchEvent(new Event('input', {bubbles: true})); }""", v)

    def _box(self, page, sel):
        return page.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); "
                             "return [r.left, r.top, r.right, r.bottom]; }", sel)

    def test_off_changes_nothing(self):
        page = self._open(on=False)
        page.wait_for_selector('#setup-table')
        # (the first opening's focus mark on the headline goes with any redraw, as in DOM_JS)
        off = page.evaluate(DOM_JS).replace('<h2 tabindex="-1">', '<h2>')
        for word in ('m3d', 'onmill'):
            self.assertNotIn(word, off)
        page.set_checked('#t3d', True)
        page.wait_for_selector(f'{M3D}[data-m3d-state="ready"]', timeout=60000)
        self.assertEqual(page.evaluate("document.querySelector('.setup-top').closest('.firstscreen').nextElementSibling.id"), 'onmill')
        page.set_checked('#t3d', False)
        page.wait_for_selector('#onmill', state='detached')
        self.assertEqual(page.evaluate(DOM_JS), off)
        self.assertEqual(page.locator('.m3ds-now').count(), 0)
        self.assert_clean()

    def test_pass_and_status_match_the_table(self):
        page = self._open()
        sv = self.view['setup_view']
        self.assertEqual(page.get_attribute(M3D, 'data-m3ds-pass'), sv['default_pass'])
        self.assertEqual(self._status(page), expected_status(sv, sv['default_pass']))
        seen = set()
        for i, p in enumerate(sv['passes']):
            page.locator('.m3ds-bar [data-m3ds-pass]').nth(i).click()       # card -> table
            self.assertEqual(page.get_attribute('.ptab[aria-selected="true"]', 'data-pass'), p['label'])
            self.assertEqual(page.get_attribute(M3D, 'data-m3ds-pass'), p['label'])
            self.assertEqual(page.locator('.m3ds-bar [aria-pressed="true"][data-m3ds-pass]').count(), 1)
            st = expected_status(sv, p['label'])
            self.assertEqual(self._status(page), st)
            seen |= set(st.values())
            # and the rows drawn in the table say the same
            rows = page.eval_on_selector_all('#passpanel .srow', """els => els.map(e => [e.dataset.m3dsRow,
                [...e.classList].find(c => /^r-(outside|close|depends|within|state|no_comparison|not_assessed)$/
                                       .test(c)).slice(2)])""")
            # issue 88: a row that is not compared is drawn and colours no part
            loose = {rid for rid, kind in rows if kind in ('no_comparison', 'not_assessed')}
            self.assertIn('herringbone', loose)
            self.assertFalse({'no_comparison', 'not_assessed'} & set(st.values()))
            for rid, kind in [x for x in rows if x[0] not in loose]:
                for place in bpl.MILL_ROW_PLACES[rid]:
                    if place != bpl.MILL_PLACE_OFF:
                        order = [k[0] for k in bpl.MILL_ROW_KINDS]
                        self.assertLessEqual(order.index(st[place]), order.index(kind), (rid, place))
            # a mark on every part that is not within its limits and in sight, in its own kind
            for place, kind in page.eval_on_selector_all('.m3d-stat', 'els => els.map(e => [e.dataset.for, e.dataset.kind])'):
                self.assertEqual(st[place], kind)
        self.assertEqual(seen, {'outside', 'close', 'within', 'depends'})
        # a row with its own word (L-SET-26) never colours a part red
        self.assertEqual({r['kind'] for p in sv['passes'] for g in p['groups'] for r in g['rows']
                          if r['id'] in ('roll_kiss', 'chatter_marks')}, {'state', 'depends'})
        page.click('.ptab >> nth=0')                                        # table -> card
        page.wait_for_selector(f'{M3D}[data-m3d-state="ready"]')
        self.assertEqual(page.get_attribute(M3D, 'data-m3ds-pass'), sv['passes'][0]['label'])
        self.assertEqual(self._status(page), expected_status(sv, sv['passes'][0]['label']))
        self.assert_clean()

    def test_break_indicators_colour_nothing(self):
        # rules of thumb, not limits: the parts keep the status of the limit rows whatever they say
        page = self._open()
        sv = self.view['setup_view']
        self.assertTrue(sv['break_indicators']['available'])
        self.assertGreater(page.locator('[data-brow]').count(), 0)
        self.assertEqual(page.locator('[data-brow][data-m3ds-row], [data-brow] [data-m3ds-row]').count(), 0)
        for i, p in enumerate(sv['passes']):
            page.locator('.m3ds-bar [data-m3ds-pass]').nth(i).click()
            self.assertEqual(self._status(page), expected_status(sv, p['label']))
        page.click('#m3d-side [data-m3d-place="unwind"]')
        text = page.inner_text('#m3d-side')
        for c in sv['break_indicators']['checks']:
            self.assertNotIn(c['name'], text)
        before = page.get_attribute(M3D, 'data-m3d-place')
        page.locator('#passpanel [data-brow]').first.click()         # nor does one light a part
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), before)
        self.assert_clean()

    def test_a_part_lists_its_rows(self):
        page = self._open()
        sv = self.view['setup_view']
        page.click('#m3d-side [data-m3d-place="work_rolls"]')
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), 'work_rolls')
        want = {rid for rid, pl in bpl.MILL_ROW_PLACES.items() if 'work_rolls' in pl}
        got = page.eval_on_selector_all('#m3d-side [data-m3ds-of]', 'els => els.map(e => [e.dataset.m3dsOf, e.dataset.kind])')
        rows = {r['id']: r for g in sv['passes'][-1]['groups'] for r in g['rows']}
        self.assertEqual({r for r, _ in got}, {r for r in rows if r in want})
        for rid, kind in got:
            self.assertEqual(rows[rid]['kind'], kind)
            self.assertIn(rows[rid]['value'], page.inner_text(f'#m3d-side [data-m3ds-of="{rid}"]'))
        # the worst first; the rolls touching outside the strip carry no pass or fail (L-SET-26)
        order = [k[0] for k in bpl.MILL_ROW_KINDS]
        ranks = [order.index(k) for _, k in got if k in order]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(dict(got)['roll_kiss'], 'state')
        self.assertEqual(set(page.eval_on_selector_all('.srow.m3ds-here', 'els => els.map(e => e.dataset.m3dsRow)')),
                         {r for r, _ in got})
        # a row of the panel leads to the row of the table, clear of the card
        page.click('#m3d-side [data-m3ds-go="mill_speed"]')
        page.wait_for_timeout(200)
        row = self._box(page, '.srow[data-m3ds-row="mill_speed"]')
        self.assertGreaterEqual(row[1], self._box(page, '#onmill')[3] - 1)
        self.assertLess(row[3], SIZE['height'])
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), 'work_rolls')
        # a row of the table lights its part
        page.click('.srow[data-m3ds-row="reel_tension_entry"] .nm')
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), 'unwind')
        page.focus('.srow[data-m3ds-row="mill_power"] .s2')
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), 'drive')
        # a row that is no part of the mill: said so, nothing lit
        page.click('.srow[data-m3ds-row="model_domain"] .nm')
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), '')
        self.assertEqual(page.inner_text('#m3d-side h3'), bpl.MILL_PLACE_OFF_LABEL)
        page.click('#m3d-side [data-m3ds-act="back"]')
        self.assertGreater(page.locator('#m3d-side [data-m3ds-part-of]').count(), 5)
        self.assert_clean()

    def test_legend_and_colours_by_part(self):
        page = self._open()
        kinds = "els => els.map(e => e.dataset.kind)"
        self.assertEqual(page.eval_on_selector_all('#onmill .m3d-legend li', kinds),
                         [k[0] for k in bpl.MILL_ROW_KINDS] + [bpl.MILL_NEUTRAL[0], 'selected'])
        marks = "els => els.map(e => e.dataset.for + ' ' + e.dataset.kind).sort()"
        want = sorted(f'{p} {k}' for p, k in self._status(page).items() if k in ('outside', 'close', 'depends'))
        self.assertGreater(len(want), 1)
        self.assertEqual(page.eval_on_selector_all('.m3d-stat', marks), want)
        page.click('[data-m3ds-by="part"]')
        self.assertEqual(page.eval_on_selector_all('#onmill .m3d-legend li', kinds),
                         [k[0] for k in bpl.MILL_PART_KINDS] + ['selected'])
        self.assertEqual(page.locator('.m3d-stat').count(), 0)
        page.click('[data-m3ds-by="limit"]')
        self.assertEqual(page.eval_on_selector_all('.m3d-stat', marks), want)
        honest = page.inner_text('#onmill .m3d-honest')
        self.assertIn('not a simulation of your mill', honest)
        self.assertIn('not a verdict on the product', honest)
        self.assert_clean()

    def test_the_coil_played(self):
        page = self._open()
        c = self.view['along_coil_view']['passes'][0]['coils']
        ph = c['phases']
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-playing'), 'no')    # nothing by itself
        self._seek(page, 0)
        self.assertEqual(page.get_attribute(M3D, 'data-m3ds-phase'), 'threading')
        self.assertAlmostEqual(self._num(page, 'unwind'), ph[0]['unwind0'], places=3)
        self.assertAlmostEqual(self._num(page, 'rewind'), ph[0]['rewind0'], places=3)
        lines = "els => els.map(e => e.dataset.m3dsLineOf)"
        self.assertNotIn('tail', page.eval_on_selector_all('[data-m3ds-line-of]', lines))
        self._seek(page, 500)
        self.assertEqual(page.get_attribute(M3D, 'data-m3ds-phase'), 'steady')
        mid = self._num(page, 'unwind'), self._num(page, 'rewind')
        self.assertTrue(ph[-1]['unwind1'] < mid[0] < ph[0]['unwind0'])
        # the strip that left one coil is on the other: the areas of the two coils add up
        total = ph[0]['unwind0'] ** 2 + ph[0]['rewind0'] ** 2
        self.assertAlmostEqual(mid[0] ** 2 + mid[1] ** 2, total, places=2)
        self.assertEqual(self._num(page, 'speed'), max(x['v1'] for x in ph))
        side = page.inner_text('#m3d-side')
        for word in ('Run at speed', '%.2f m across' % (2 * mid[0]), '%.2f m across' % (2 * mid[1]),
                     'm/min', 'compressed'):
            self.assertIn(word, side)
        self._seek(page, 1000)
        self.assertEqual(page.get_attribute(M3D, 'data-m3ds-phase'), 'tailout')
        self.assertAlmostEqual(self._num(page, 'unwind'), ph[-1]['unwind1'], places=3)
        self.assertAlmostEqual(self._num(page, 'rewind'), ph[-1]['rewind1'], places=3)
        self.assertIn('tail', page.eval_on_selector_all('[data-m3ds-line-of]', lines))
        # the marker on the chart moves with the slider, a click on the chart moves the slider
        chart = '[data-chart-id="along-0-timeline"]'
        page.evaluate("s => document.querySelector(s).scrollIntoView({block: 'center'})", chart)
        page.wait_for_selector(f'{chart} .m3ds-now')
        self._seek(page, 400)
        a = page.evaluate("s => parseFloat(document.querySelector(s + ' .m3ds-now').style.left)", chart)
        t0 = self._num(page, 'time')
        self._seek(page, 600)
        b = page.evaluate("s => parseFloat(document.querySelector(s + ' .m3ds-now').style.left)", chart)
        t1 = self._num(page, 'time')
        self.assertGreater(b, a + 50)
        page.click(chart, position={'x': (a + b) / 2, 'y': 120})
        self.assertAlmostEqual(self._num(page, 'time'), (t0 + t1) / 2, delta=(t1 - t0) * 0.03)
        self.assertAlmostEqual(float(page.input_value('#m3ds-time')), 500, delta=6)
        # another pass has no coil to play, and says which has
        page.locator('.m3ds-bar [data-m3ds-pass]').first.click()
        self.assertEqual(page.locator('#m3ds-time').count(), 0)
        self.assertFalse(page.is_visible(f'{chart} .m3ds-now'))
        page.click('.m3ds-play [data-m3ds-pass]')
        self.assertEqual(page.locator('#m3ds-time').count(), 1)
        self.assert_clean()

    def test_play_and_pause(self):
        for motion in ('no-preference', 'reduce'):
            page = self._open(reduced_motion=motion)
            page.wait_for_timeout(400)
            self.assertEqual(page.get_attribute(M3D, 'data-m3d-playing'), 'no')
            t = page.get_attribute(M3D, 'data-m3ds-time')
            page.wait_for_timeout(300)
            self.assertEqual(page.get_attribute(M3D, 'data-m3ds-time'), t)
            self._seek(page, 700)
            self.assertNotEqual(page.get_attribute(M3D, 'data-m3ds-time'), t)
        self._seek(page, 0)
        page.click('.m3ds-play [data-m3d-act="play"]')
        self.assertEqual(page.inner_text('.m3ds-play [data-m3d-act="play"]'), 'Pause')
        # well into the run: just after the start the unwind coil still rounds to its full size
        self.expect_js(page, "Number(document.getElementById('m3ds-time').value) > 300", 40000, 'the coil played')
        page.click('.m3ds-play [data-m3d-act="play"]')
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-playing'), 'no')
        v = page.input_value('#m3ds-time')
        page.wait_for_timeout(300)
        self.assertEqual(page.input_value('#m3ds-time'), v)
        self.assertLess(self._num(page, 'unwind'), 0.5)
        self.assert_clean()

    def test_layout(self):
        for size in (SIZE, WIDE):
            page = self._open(size)
            for step in ('.m3ds-bar [data-m3ds-pass] >> nth=2', '#m3d-side [data-m3d-place="gap"]'):
                page.click(step)
                self.assertEqual(self.sideways_overflow(page), 0)
                out = page.evaluate("""() => { const c = document.getElementById('onmill').getBoundingClientRect();
                    return [...document.querySelectorAll('#onmill button, #onmill p, #onmill li, #onmill input')].filter(e => {
                      const r = e.getBoundingClientRect(); return r.width && (r.left < c.left - 1 || r.right > c.right + 1); }).map(e => e.outerHTML.slice(0, 80)); }""")
                self.assertEqual(out, [])
            page.evaluate("document.querySelector('#passpanel .srow:last-child').scrollIntoView()")
            page.wait_for_timeout(100)
            card, stage, table = (self._box(page, s) for s in ('#onmill', '#onmill .m3d-stage', '#setup-table'))
            self.assertGreaterEqual(stage[1], self._box(page, '.resbar')[3] - 1)
            self.assertLessEqual(card[3], size['height'])
            if size is SIZE:
                self.assertLess(card[3], 500)                       # above the table, with room for it
            else:
                self.assertGreaterEqual(card[0], table[2])          # beside it
            page.close()

    def test_light_enough(self):
        page = self._open()
        tris, calls = map(int, page.get_attribute(M3D, 'data-m3d-cost').split())
        self.assertLess(tris, 40000)
        self.assertLess(calls, 260)

    def test_without_the_coil(self):
        page = self._open(demo='setup-check-demo')
        self.assertEqual(page.inner_text('.m3ds-play').strip(), '')
        self.assertEqual(self._status(page), expected_status(self.view['setup_view'], self.view['setup_view']['default_pass']))
        self.assert_clean()


def make_run(root, ids, demo, new, name, change):
    """A stored run copied under the id ``new``, its summary changed by ``change(summary)``."""
    src, dst = root / ids[demo], root / new
    shutil.copytree(src, dst)
    for file, edit in (('meta.json', lambda m: m.update(id=new, name=name)), ('summary.json', change)):
        data = json.loads((dst / file).read_text(encoding='utf-8'))
        edit(data)
        (dst / file).write_text(json.dumps(data), encoding='utf-8')
    ids[new] = new


OLD_SETUP, OLD_CAUSE, DEPENDS, ROLL_MARKS = ('c' * 31 + str(i) for i in range(4))
MID = {'width': 1600, 'height': 900}
NEGATIVE, WOUND = ('d' * 31 + str(i) for i in range(2))
ON_A_RANGE = 'e' * 32
ARTIFACTS = Path(__file__).resolve().parents[1] / 'artifacts' / 'band_diagnosis'
CAUSE_IDS, SETUP_IDS = ['', 'values', 'heat', 'flat', 'marks'], ['', 'values', 'flat', 'chatter']


class OverlaysOnTheMill(BrowserCase):
    """Package 3: what the model computed, drawn on the mill ("Show"), and three fixes of the card."""
    engine_demo = SETUP

    @classmethod
    def prepare_runs(cls, root, ids):
        def old_setup(s):
            for p in s['setup_view']['passes']:
                del p['mill3d'], p['mill_values']
            for p in s['along_coil_view']['passes']:
                del p['coils']

        def depends(s):          # the touching rolls of F2 within: its bending range is then the worst
            for g in s['setup_view']['passes'][-1]['groups']:
                for r in g['rows']:
                    if r['id'] == 'roll_kiss':
                        r['kind'] = 'within'

        def roll_marks(s):
            s['strip_view']['mill3d']['marks'].update(cause='work_roll_borne_marks', cause_name='Work-roll marks', source='',
                                             place='work_rolls', pitch_m=0.468, marks_per_turn=2)
        make_run(root, ids, SETUP, OLD_SETUP, 'stored before the coil sizes', old_setup)
        make_run(root, ids, DEMO, OLD_CAUSE, 'stored before the overlays', 
                 lambda s: (s['strip_view'].pop('mill3d'), s['strip_view'].pop('mill_values')))
        make_run(root, ids, 'setup-check-forces-demo', DEPENDS, 'depends on the estimate', depends)
        make_run(root, ids, 'bearing-order-demo', ROLL_MARKS, 'marks of a work roll', roll_marks)

        def on_a_range(s):       # issue 100: what the plain layer gives where the slip is not reliable
            roll_marks(s)
            s['strip_view']['mill3d']['marks'].update(pitch_m=0.93, observed_pitch_m=0.93, marks_per_turn=1,
                                                      range_m=[0.848, 1.009], range_words='848 mm to 1,009 mm')
        make_run(root, ids, 'bearing-order-demo', ON_A_RANGE, 'marks that fit on a range', on_a_range)

    def _open(self, demo, size=SIZE, **media):
        page = self.open_page(size)
        if media:
            page.emulate_media(**media)
        self.goto(page)
        page.set_checked('#t3d', True)
        self.open_run(page, self.ids[demo])
        page.wait_for_selector(f'{M3D}[data-m3d-state="ready"]', timeout=60000)
        self.view = self.summary_of(self.ids[demo])
        return page

    _box = SetupOnTheMill._box

    def _show(self, page, oid):
        page.click(f'{M3D} [data-m3dv="{oid}"]')
        page.wait_for_selector(f'{M3D}[data-m3dv-on="{oid}"][data-m3d-moving="no"]')

    def _num(self, page, name):
        return float(page.get_attribute(M3D, 'data-m3dv-' + name))

    def _offered(self, page):
        got = page.eval_on_selector_all(f'{M3D} [data-m3dv]', "els => els.map(e => [e.dataset.m3dv, e.getAttribute('aria-disabled') !== 'true'])")
        return [x[0] for x in got], [x[0] for x in got if x[0] and x[1]]

    def _one(self, page, oid):
        """Exactly this overlay is on: its button, its key, its panel, with the scale in both."""
        self.assertEqual(page.eval_on_selector_all(f'{M3D} [data-m3dv][aria-pressed="true"]', 'els => els.map(e => e.dataset.m3dv)'), [oid])
        self.assertEqual(page.eval_on_selector_all('[data-m3dv-panel]', 'els => els.map(e => e.dataset.m3dvPanel)'), [oid] if oid else [])
        self.assertEqual(page.is_visible('.m3d-key'), bool(oid))
        if oid:
            self.assertIn(bpl.MILL_VIEW_WORDS['show_model'], page.inner_text('[data-m3dv-panel]'))
            tris, calls = map(int, page.get_attribute(M3D, 'data-m3d-cost').split())
            self.assertLess(tris, 40000)
            self.assertLess(calls, 260)

    def test_offered_where_the_result_has_the_numbers(self):
        for demo, ids, on in ((DEMO, CAUSE_IDS, ['values', 'heat', 'flat']), ('bearing-order-demo', CAUSE_IDS, ['values', 'marks']),
                              ('thin-gauge-chatter-demo', CAUSE_IDS, ['values']), (SETUP, SETUP_IDS, ['values', 'flat']),
                              ('setup-check-demo', SETUP_IDS, ['values', 'flat'])):
            page = self._open(demo)
            self.assertEqual(self._offered(page), (ids, on), demo)
            self._one(page, '')                                             # nothing by itself
            for oid in ids[1:]:
                if oid not in on:                                           # the reason instead
                    b = f'{M3D} [data-m3dv="{oid}"]'
                    page.click(b, force=True)               # (Playwright waits for aria-disabled)
                    self.assertEqual(page.get_attribute(M3D, 'data-m3dv-on'), '')
                    self.assertIn(page.get_attribute(b, 'title'), page.inner_text('[data-m3dv-panel]'))
                    page.click(b, force=True)
                    self.assertEqual(page.locator('[data-m3dv-panel]').count(), 0)
            page.close()

    def test_heat_and_band_of_a_spray_cause(self):
        page = self._open(DEMO)
        v = self.view['strip_view']['mill3d']
        base = page.get_attribute(M3D, 'data-m3d-cost')
        self._show(page, 'heat')
        rise = [a - b for a, b in zip(v['heat']['surface_temperature_k'], v['heat']['healthy_surface_temperature_k'])]
        self.assertAlmostEqual(self._num(page, 'max'), max(rise), places=9)
        self.assertEqual(self._num(page, 'at'), v['heat']['z_m'][rise.index(max(rise))])
        self._one(page, 'heat')
        for text in (page.inner_text('.m3d-key'), page.inner_text('[data-m3dv-panel]')):
            self.assertIn('%.3g K' % max(rise), text)
        weak = [n for n in self.view['strip_view']['nozzles'] if n['state'] != 'healthy']
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-nozzles'), ','.join(str(n['number']) for n in weak))
        tags = page.eval_on_selector_all('.m3dv-tag', 'els => els.map(e => e.textContent)')
        self.assertIn(f'Nozzle {weak[0]["number"]}: {round(weak[0]["level"] * 100)} %', tags)
        # one at a time
        self._show(page, 'flat')
        iu = v['flat']['i_units']
        self.assertEqual((self._num(page, 'max'), self._num(page, 'min')), (max(iu), min(iu)))
        self.assertEqual(self._num(page, 'at'), v['flat']['z_m'][iu.index(max(iu))])
        self._one(page, 'flat')
        scale = f'10 I-units drawn {round(self._num(page, "per10") * 1000)} mm high'
        for sel in ('.m3d-key', '[data-m3dv-panel]'):
            self.assertIn(scale, page.inner_text(sel))
        # it stays while another cause is selected, whose name follows in the panel
        page.click('#shortlist [data-cause="grinding_feed_marks"]')
        page.wait_for_selector(f'{M3D}[data-m3d-cause="grinding_feed_marks"][data-m3dv-on="flat"]')
        self._one(page, 'flat')
        self._show(page, '')
        self._one(page, '')
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-cost'), base)
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-view'), 'whole')

    def test_marks_at_their_spacing(self):
        page = self._open('bearing-order-demo')
        m = self.view['strip_view']['mill3d']['marks']
        page.click('#shortlist [data-cause="grinding_feed_marks"], #shortlist [data-cause="herringbone_lubricant_film_breakdown"]')
        self._show(page, 'marks')
        self.assertEqual(self._num(page, 'pitch'), m['pitch_m'])
        self.assertAlmostEqual(self._num(page, 'gap'), m['pitch_m'] * self._num(page, 'every'), places=9)
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), m['place'])   # the part they fit
        self.assertIn(m['cause_name'], page.inner_text('.m3d-lab.on'))
        self._one(page, 'marks')
        for sel in ('.m3d-key', '[data-m3dv-panel]'):
            self.assertIn('to scale along the strip, every 4th mark drawn', page.inner_text(sel))
        # a roll's own marks: round the roll as well
        page = self._open(ROLL_MARKS)
        self._show(page, 'marks')
        self.assertEqual(self._num(page, 'round'), 2)
        self.assertEqual(self._num(page, 'every'), 1)
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-place'), 'work_rolls')
        self._show(page, '')
        self._one(page, '')

    def test_marks_on_a_range_are_drawn_as_entered(self):
        page = self._open(ON_A_RANGE)
        self._show(page, 'marks')
        self.assertEqual(self._num(page, 'pitch'), 0.93)
        self.assertEqual(page.get_attribute(M3D, 'data-m3dv-range'), '848 mm to 1,009 mm')
        for sel in ('.m3d-key', '[data-m3dv-panel]'):
            text = page.inner_text(sel)
            self.assertIn('848 mm to 1,009 mm', text)
            self.assertIn('as you entered' if sel == '.m3d-key' else 'at the spacing you entered', text)
            self.assertNotIn('Model spacing', text)

    def test_flatness_waves_of_a_pass(self):
        page = self._open(SETUP)
        p = self.view['setup_view']['passes'][-1]
        es = p['mill3d']['flat']['estimates']
        big = max(es, key=lambda e: max(e['i_units']))
        self._show(page, 'flat')
        self.assertEqual((self._num(page, 'max'), self._num(page, 'min')), (max(big['i_units']), min(big['i_units'])))
        self.assertEqual(page.get_attribute(M3D, 'data-m3dv-name'), 'Loose edges')
        self._one(page, 'flat')
        text = page.inner_text('[data-m3dv-panel]')
        for e in es:
            self.assertIn('+%.3g' % max(e['i_units']), text)
            self.assertIn(e['name'], text)
        for sel in ('.m3d-key', '[data-m3dv-panel]'):
            self.assertIn('I-units drawn 10 mm high', page.inner_text(sel))
        self.assertIn(bpl.MILL_VIEW_WORDS['waves_scale'], text)
        # another pass has no shape across the width: said so, with the way to the one that has
        page.locator('.m3ds-bar [data-m3ds-pass]').first.click()
        self.assertEqual(page.get_attribute(M3D, 'data-m3dv-on'), '')
        page.click(f'{M3D} [data-m3dv="flat"]', force=True)
        page.click('[data-m3dv-panel] [data-m3ds-pass]')
        self.assertEqual(page.get_attribute(M3D, 'data-m3ds-pass'), p['label'])
        # the coil plays with it on; a part selected still lists its rows
        self._show(page, 'flat')
        SetupOnTheMill._seek(self, page, 900)
        self.assertEqual(page.get_attribute(M3D, 'data-m3dv-on'), 'flat')
        page.click('.srow[data-m3ds-row="mill_speed"] .nm')
        self.assertGreater(page.locator('[data-m3ds-of]').count(), 0)

    def test_chatter(self):
        for motion in ('no-preference', 'reduce'):
            page = self._open(SETUP, reduced_motion=motion)
            sv = self.view['setup_view']
            for i, p in enumerate(sv['passes']):
                page.locator('.m3ds-bar [data-m3ds-pass]').nth(i).click()
                rows = [r for g in p['groups'] for r in g['rows'] if r['id'] == 'chatter_marks']
                self.assertEqual('chatter' in self._offered(page)[1], bool(rows) and
                                 rows[0]['status'] in ('OUTSIDE_FOR_EVERY_ESTIMATE',
                                                       'DEPENDS_ON_THE_ESTIMATE'))
            page.locator('.m3ds-bar [data-m3ds-pass]').first.click()
            self._show(page, 'chatter')
            self._one(page, 'chatter')
            row = next(r for g in sv['passes'][0]['groups'] for r in g['rows'] if r['id'] == 'chatter_marks')
            text = page.inner_text('[data-m3dv-panel]')
            for word in (row['value'], row['limit'], '201 to 202 Hz', bpl.MILL_VIEW_WORDS['chatter_scale']):
                self.assertIn(word, text)
            self.assertIn(row['value'], page.inner_text('.m3d-key'))
            self.assertEqual(page.get_attribute(M3D, 'data-m3dv-hz').split(' '),
                             [repr(x) for x in sv['passes'][0]['mill3d']['chatter']['frequencies_hz']])
            self.assertEqual(page.get_attribute(M3D, 'data-m3d-playing'), 'no')       # not the coil
            if motion == 'reduce':
                self.assertEqual(page.get_attribute(M3D, 'data-m3dv-shake'), 'no')
                self.assertEqual(page.get_attribute(M3D, 'data-m3dv-still'), 'yes')
                page.wait_for_timeout(400)
                self.assertIsNone(page.get_attribute(M3D, 'data-m3dv-open'))
                self.assertIn('outlined', text)
            else:
                self.assertIn('about 130 times slower', text)
                self.assertIn('much larger', page.inner_text('.m3d-key'))
                a = page.get_attribute(M3D, 'data-m3dv-open')
                self.expect_js(page, "document.querySelector('%s').dataset.m3dvOpen !== '%s'" % (M3D, a), 15000, 'the shake')
                self._show(page, '')
                page.wait_for_timeout(300)
                self.assertIsNone(page.get_attribute(M3D, 'data-m3dv-open'))
            page.close()

    def test_stored_by_an_earlier_version(self):
        page = self._open(OLD_SETUP)
        self.assertEqual(page.inner_text('.m3ds-play').strip(), bpl.MILL_VIEW_WORDS['no_coils'])
        self.assertEqual(page.locator('#m3ds-time').count(), 0)
        self.assertEqual(page.locator('.m3ds-play button').count(), 0)
        self.assertEqual(self._offered(page), (SETUP_IDS, []))
        page.click(f'{M3D} [data-m3dv="flat"]', force=True)
        self.assertIn(bpl.MILL_VIEW_WORDS['show_old'], page.inner_text('[data-m3dv-panel]'))
        page = self._open(OLD_CAUSE)
        self.assertEqual(self._offered(page), (CAUSE_IDS, []))
        self.assertEqual(page.get_attribute(f'{M3D} [data-m3dv="heat"]', 'title'), bpl.MILL_VIEW_WORDS['show_old'])

    def test_depends_is_striped(self):
        for scheme in ('light', 'dark'):
            page = self._open(DEPENDS, color_scheme=scheme)
            self.assertIn('gauge:depends', page.get_attribute(M3D, 'data-m3ds-status'))
            self.assertEqual(page.get_attribute(M3D, 'data-m3ds-striped'), 'gauge')
            look = page.eval_on_selector_all('#onmill .m3d-legend li', """els => els.map(e => { const s = getComputedStyle(e.querySelector('.m3d-sw'));
                return [e.dataset.kind, s.backgroundColor + s.backgroundImage]; })""")
            self.assertEqual(len({x[1] for x in look}), len(look), look)            # no two swatches alike
            self.assertEqual([k for k, s in look if 'gradient' in s], ['depends'])
            page.evaluate("() => { const r = document.querySelector('#setup-table').getBoundingClientRect(); window.scrollTo(0, r.top + scrollY + 100); }")
            page.wait_for_timeout(200)
            self.screenshot(page, f'k97-striped-{scheme}', full_page=False)
            page.close()

    def test_nothing_overflows(self):
        for size in (SIZE, MID, WIDE):
            for demo, table, ids in ((DEMO, '#shortlist', ('heat', 'flat')), ('bearing-order-demo', '#shortlist', ('marks',)),
                                     (SETUP, '#setup-table', ('flat', 'chatter'))):
                page = self._open(demo, size)
                for oid in ('',) + ids:
                    if oid == 'chatter':
                        page.locator('.m3ds-bar [data-m3ds-pass]').first.click()
                    self._show(page, oid)
                    self.assertEqual(self.sideways_overflow(page), 0)
                    out = page.evaluate("""() => { const c = document.getElementById('onmill').getBoundingClientRect();
                        return [...document.querySelectorAll('#onmill button, #onmill p, #onmill li, #onmill dd, #onmill input')].filter(e => {
                          const r = e.getBoundingClientRect(); return r.width && (r.left < c.left - 1 || r.right > c.right + 1); }).map(e => e.outerHTML.slice(0, 80)); }""")
                    self.assertEqual(out, [])
                    page.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); window.scrollTo(0, r.top + scrollY + 100); }", table)
                    page.wait_for_timeout(100)
                    card, stage, side, bar = (self._box(page, s) for s in ('#onmill', '#onmill .m3d-stage', '#m3d-side', '.resbar'))
                    self.assertGreaterEqual(stage[1], bar[3] - 1, (size, demo, oid))
                    self.assertLessEqual(card[3], size['height'], (size, demo, oid))
                    honest = self._box(page, '#onmill .m3d-honest')
                    self.assertLessEqual(max(side[3], honest[3]), card[3], (size, demo, oid))   # nothing out of the card
                    if size is not SIZE:                                    # beside the table, the picture a useful size
                        self.assertGreaterEqual(card[0], self._box(page, table)[2])
                        self.assertGreaterEqual(stage[3] - stage[1], 200)
                        self.assertGreaterEqual(side[3] - side[1], 100)
                    if oid:                                                 # the key clear of the buttons
                        key, tools = self._box(page, '.m3d-key'), self._box(page, '.m3d-tools')
                        self.assertTrue(key[2] <= tools[0] or key[3] <= tools[1], (key, tools))
                        self.assertLessEqual(key[3], stage[3])
                page.close()


class ComputedValues(BrowserCase):
    """"Computed values": the numbers of the pass as arrows and plates where they act, and as a list."""
    engine_demo = SETUP

    @classmethod
    def prepare_runs(cls, root, ids):
        def negative(s):            # the last pass with a strip that leaves slower than the roll
            r = json.loads((ARTIFACTS / 'setup-check-demo.result.json').read_text(encoding='utf-8'))
            own, v2 = r['setup_check']['passes'][-1], r['inputs']['pass']['exit_speed_m_s']
            sweep = next(x for x in r['schedule_sweep']['rows'] if x['label'] == own['label'])
            sweep.update(forward_slip_fraction=-0.06, bite_flags=[])
            r['bite'].update(forward_slip_fraction=-0.06, flags=[])
            for m in r['mill_limits']['passes']:
                if m['label'] in ('case pass', own['label']):
                    m.update(forward_slip_fraction=-0.06, roll_surface_speed_m_s=v2 / 0.94, flags=[])
            s['setup_view']['passes'][-1]['mill_values'] = bpl._mill_values(r, own)

        def coil(s):
            r = json.loads((ARTIFACTS / 'setup-check-demo.result.json').read_text(encoding='utf-8'))
            r['width']['coil_winding'] = {
                'status': bw.CW_STATUS, 'radius_m': [0.1, 0.2, 0.3], 'per_lane': [{'centre_m': 0.6}],
                'pressure_pa': [[2.4e6, 1.7e6, 2e4]]}
            s['setup_view']['passes'][-1]['mill_values'] = bpl._mill_values(r, r['setup_check']['passes'][-1])
        make_run(root, ids, 'setup-check-demo', NEGATIVE, 'a negative slip', negative)
        make_run(root, ids, 'setup-check-demo', WOUND, 'a wound coil', coil)
        ids.update(fixtures.add_fault_runs(root))

    _open, _box, _num = OverlaysOnTheMill._open, SetupOnTheMill._box, OverlaysOnTheMill._num

    def _values(self, demo, *a, **k):
        page = self._open(demo, *a, **k)
        OverlaysOnTheMill._show(self, page, 'values')
        return page

    def _attr(self, page, name):
        return page.get_attribute(M3D, 'data-m3dv-' + name)

    def _still(self, page):
        page.wait_for_selector(f'{M3D}[data-m3d-moving="no"]')

    def _listed(self, page):
        return page.eval_on_selector_all('#m3d-side [data-m3dval]', "els => els.map(e => [e.dataset.m3dval, e.querySelector('b').textContent])")

    def _plates(self, page):
        """The plates lie apart, inside the picture and off its buttons; their texts by quantity."""
        got = page.eval_on_selector_all('.m3dval-tag', """els => els.map(e => { const r = e.getBoundingClientRect();
            return [e.dataset.m3dvalTag, e.textContent, r.left, r.top, r.right, r.bottom, e.scrollWidth - e.clientWidth]; })""")
        stage, tools = self._box(page, '#onmill .m3d-stage'), self._box(page, '.m3d-tools')
        boxes = [g[2:6] for g in got] + [tools]
        for i, a in enumerate(boxes):
            self.assertTrue(a[0] >= stage[0] and a[1] >= stage[1] and a[2] <= stage[2] and a[3] <= stage[3], (i, got))
            for b in boxes[:i]:
                self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], (a, b, got))
        self.assertEqual([g for g in got if g[6] > 1], [])                  # each text fits its plate
        return {g[0]: g[1] for g in got}

    def test_arrows_and_the_list_say_the_same(self):
        shown = [k for k, q in bpl.MILL_VALUES.items() if q['shown']]
        for demo in ('setup-check-demo', DEMO):
            page = self._values(demo)
            sv = self.view.get('setup_view')
            mv = sv['passes'][-1]['mill_values'] if demo != DEMO else self.view['strip_view']['mill_values']
            self.assertEqual([x[0] for x in self._listed(page)], [v['id'] for v in mv['values']])
            self.assertEqual(self._attr(page, 'drawn').split(' '), shown)
            self.assertEqual(self._num(page, 'arrows'), 8)                  # force two; the others one each
            self.assertEqual(self._attr(page, 'turned'), '')
            self.assertLessEqual(set(self._plates(page)), set(shown))
            text = page.inner_text('#m3d-side')
            for m in mv['missing']:
                self.assertIn(bpl.MILL_VALUES[m['id']]['name'].lower(), text.lower())
                self.assertIn(m['reason'], text)
            self.assertEqual(text.count(bpl.MILL_VIEW_WORDS['values_note']), 1)
            force = next(v['value'] for v in mv['values'] if v['id'] == 'roll_force')
            self.assertEqual(dict(self._listed(page))['roll_force'], '%.3g MN' % (force / 1e6))
            tris, calls = map(int, page.get_attribute(M3D, 'data-m3d-cost').split())
            self.assertLess(tris, 40000)
            self.assertLess(calls, 260)
            self.assert_clean()
            page.close()

    def test_a_line_and_its_arrow(self):
        page = self._values('setup-check-demo')
        base = self._num(page, 'arrows')
        more = {'roll_torque': 2, 'stand_vibration': 2}
        for qid, _ in self._listed(page):
            page.focus(f'#m3d-side [data-m3dval="{qid}"]')                  # by the keyboard
            page.keyboard.press('Enter')
            self._still(page)
            self.assertEqual(self._attr(page, 'sel'), qid)
            self.assertIn(qid, self._attr(page, 'drawn').split(' '))
            self.assertEqual(self._num(page, 'arrows'), base + more.get(qid, 0), qid)
            self.assertEqual(page.eval_on_selector_all('#m3d-side [data-m3dval][aria-pressed="true"]', 'els => els.map(e => e.dataset.m3dval)'), [qid])
            self.assertEqual(page.evaluate('document.activeElement.dataset.m3dval'), qid)
            self.assertIn(bpl.MILL_VALUES[qid]['look'], page.inner_text('#m3d-side'))
            self.assertEqual(page.eval_on_selector_all('.m3dval-tag.on', 'els => els.map(e => e.dataset.m3dvalTag)'), [qid])
            self.assertIn(qid, self._plates(page))
        page.click('#m3d-side [data-m3dval="stand_vibration"]')             # again: nothing selected
        self.assertEqual((self._attr(page, 'sel'), self._num(page, 'arrows')), ('', base))
        self._still(page)
        # the plate, then the arrow itself in the picture, selects its line
        page.click('.m3dval-tag[data-m3dval-tag="tension_entry"]')
        self.assertEqual(page.get_attribute('#m3d-side [data-m3dval="tension_entry"]', 'aria-pressed'), 'true')
        page.click('.m3dval-tag[data-m3dval-tag="tension_entry"]')
        self.assertEqual(self._attr(page, 'sel'), '')
        page.locator('.m3ds-bar [data-m3ds-pass]').first.click()
        self._still(page)
        at = page.eval_on_selector_all('#onmill .m3d-stage svg circle', 'els => els.map(e => { const r = e.getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; })')
        hit = set()
        for x, y in at:
            page.mouse.click(x, y)
            hit.add(self._attr(page, 'sel'))
        self.assertLessEqual({'roll_force', 'tension_entry', 'speed_exit'}, hit)
        self.assert_clean()

    def test_the_pass_changes_the_values(self):
        page = self._values('setup-check-demo')
        passes, seen = self.view['setup_view']['passes'], set()
        for i, p in enumerate(passes):
            page.locator('.m3ds-bar [data-m3ds-pass]').nth(i).click()
            got = dict(self._listed(page))
            self.assertEqual(set(got), {v['id'] for v in p['mill_values']['values']})
            seen.add((got['roll_force'], got['speed_exit'], got['tension_entry']))
            self._plates(page)
        self.assertEqual(len(seen), len(passes))
        # one scale for the route: the legend names the pass with the longest arrow
        top = max(passes, key=lambda p: p['mill_values']['values'][0]['value'])
        self.assertIn(top['label'].split(' ')[0], page.inner_text('[data-m3dval-kind="force"]'))
        self.assertIn(bpl.MILL_VIEW_WORDS['values_scale_note'], page.inner_text('.m3dval-scale'))

    def test_a_negative_slip(self):
        page = self._values(NEGATIVE)
        side = page.inner_text('#m3d-side')
        text = bpl.MILL_VALUE_HINTS['slip_negative']['text']
        self.assertEqual(self._attr(page, 'hints'), 'slip_negative')
        self.assertLess(side.index(text), side.index('Roll force'))         # first
        self.assertEqual(self._attr(page, 'turned'), 'forward_slip')
        self.assertIn('\u22126 %', self._plates(page)['forward_slip'])
        page.click('.m3dval-hints summary')
        for word in (bpl.MILL_VALUE_HINTS['slip_negative']['why'], bpl.MILL_VIEW_WORDS['values_hint']):
            self.assertIn(word, page.inner_text('.m3dval-hints'))

    def test_the_pressure_in_the_coil(self):
        page = self._values(WOUND)
        base = self._num(page, 'arrows')
        page.click('#m3d-side [data-m3dval="coil_pressure"]')
        self._still(page)
        self.assertEqual(self._num(page, 'arrows'), base + 9)               # three at each radius
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-view'), 'coil')
        for word in ('Core 2.4 MPa', 'middle 1.7 MPa', 'outside 0.02 MPa'):
            self.assertIn(word, page.inner_text('#m3d-side'))

    def test_the_pressure_between_laps_that_stick(self):
        page = self._values('stuck_laps-15um')
        res = json.loads((self.root / self.ids['stuck_laps-15um'] / 'result.json').read_text(encoding='utf-8'))
        line = next(r['computed'] for r in res['fault_view']['rows'] if r['id'] == 'wound_too_tight')
        self._still(page)
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-view'), 'coil')
        self.assertEqual(self._num(page, 'arrows'), 6)                      # three at the core, three in the middle
        got = page.eval_on_selector_all('.m3dval-tag', 'els => els.map(e => e.textContent)')
        for name, key in (('Core', 'core_pressure_pa'), ('Middle', 'body_pressure_pa')):
            self.assertIn(f'{name} {line[key] / 1e6:.3g} MPa', got)
        self.assertIn('Not a limit', page.inner_text('#m3d-side'))
        # the air between the laps: a plate, no arrow
        page.click('#m3d-side [data-m3dval="lap_air"]')
        self._still(page)
        self.assertEqual(self._num(page, 'arrows'), 0)
        # a cause chosen in the list puts the values away
        page.click('[data-m3df="heavy_oil"]')
        page.wait_for_selector(f'{M3D}[data-m3dv-on=""][data-m3d-cause="heavy_oil"]')

    def test_the_answers_of_the_exit_gauge(self):
        page = self._values('thickness')
        self._still(page)
        listed = [x[0] for x in self._listed(page)]
        self.assertTrue(listed and set(listed) <= set(bpl.MILL_GAUGE_ANSWERS), listed)
        for qid in listed:
            if page.get_attribute(f'#m3d-side [data-m3dval="{qid}"]', 'aria-pressed') != 'true':
                page.click(f'#m3d-side [data-m3dval="{qid}"]')
            self._still(page)
            self.assertEqual(self._num(page, 'arrows'), 0, qid)
        self.assertLessEqual(self.sideways_overflow(page), 0)

    def test_not_reliable_is_said_and_plates_lie_apart(self):
        for size in (SIZE, WIDE):
            for scheme in ('light', 'dark'):
                page = self._values('setup-check-demo', size, color_scheme=scheme)
                self.assertIn('not reliable', self._plates(page)['forward_slip'])
                self.assertEqual(page.locator('.m3dval-tag.faint').count(), 1)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.assertLessEqual(self._box(page, '#onmill')[3] - self._box(page, '#onmill')[1], size['height'] - 60)
                page.locator('.m3ds-bar [data-m3ds-pass]').first.click()
                self._plates(page)
                page.close()

    def test_play_the_route(self):
        page = self._values('setup-check-demo')
        button, name = '[data-m3dval-route]', lambda: page.get_attribute(M3D, 'data-m3ds-pass')
        labels = [p['label'] for p in self.view['setup_view']['passes']]
        self.assertEqual(page.inner_text(button), bpl.MILL_VIEW_WORDS['route_play'])
        page.click(button)
        self.assertEqual(name(), labels[0])
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-route'), 'yes')
        self.assertEqual(page.inner_text(button), bpl.MILL_VIEW_WORDS['route_stop'])
        page.wait_for_selector(f'{M3D}[data-m3ds-pass="{labels[1]}"]', timeout=15000)
        page.click(button)
        self.assertEqual(page.get_attribute(M3D, 'data-m3d-route'), 'no')
        at = name()
        page.wait_for_timeout(3000)
        self.assertEqual(name(), at)
        page.close()
        # reduced motion: it goes by hand only
        page = self._values('setup-check-demo', reduced_motion='reduce')
        self.assertEqual(page.inner_text(button), bpl.MILL_VIEW_WORDS['route_next'])
        for want in labels[:2]:
            page.click(button)
            self.assertEqual(name(), want)
        page.wait_for_timeout(3000)
        self.assertEqual(name(), labels[1])
        self.assert_clean()


# the tags of the rows that are in more than one piece, or that take more than one line without
# starting at the beginning of a line (sizes relative to the tag's own font size, not in pixels)
TAG_BROKEN_JS = """() => Array.from(document.querySelectorAll('#shortlist .faultrows .basis')).filter(t => {
    const size = parseFloat(getComputedStyle(t).fontSize), box = t.getBoundingClientRect();
    const head = t.parentElement, start = head.getBoundingClientRect().left + parseFloat(getComputedStyle(head).paddingLeft);
    return t.getClientRects().length !== 1 || (box.height > 2 * size && box.left - start > size);
  }).map(t => t.textContent)"""


class StepsAndFaults(BrowserCase):
    """Package 4: the mill in steps 1 and 2, and on the result of holes and edge faults."""

    engine_demo = 'bearing-order-demo'
    CHIP = 'input[data-chip="{}"][data-v=\'{}\']'
    PITCH = '[data-list="pitch_observations"][data-field="{}"]'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose          # the rules of the fault kinds run at once

    def _data(self, page):
        return page.evaluate("() => Object.assign({}, document.querySelector('.m3d').dataset)")

    def _ready(self, page):
        page.wait_for_selector('.m3d[data-m3d-state="ready"]')

    def _step1(self, size=SIZE):
        page = self.open_page(size)
        self.goto(page)
        page.set_checked('#t3d', True)
        page.click('[data-way="causes"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        self._ready(page)
        page.mouse.move(2, size['height'] // 2)        # no question under the pointer
        return page

    def _go(self, page, step):
        page.click(f'.progress [data-step="{step}"]')
        page.wait_for_selector(f'.m3d[data-m3d="{step}"][data-m3d-state="ready"]')
        page.wait_for_load_state('networkidle')

    def _chip(self, page, qid, v):
        if page.locator(f'select[data-select="{qid}"]').count():     # many answers: a list, not chips
            page.select_option(f'select[data-select="{qid}"]', value=v)
        else:
            page.check(self.CHIP.format(qid, v))
        page.wait_for_load_state('networkidle')

    def _pick(self, page, i):
        page.check(f'.picks input >> nth={i}')
        page.wait_for_load_state('networkidle')

    def _spacing(self, page, speed, mm):
        self.allow_refusal(400, 'api/case/check')      # a row of the list with one of its two numbers
        page.click('[data-list-add="pitch_observations"]')
        page.fill(self.PITCH.format('exit_speed_m_s'), str(speed))
        page.fill(self.PITCH.format('pitch_m'), str(mm))

    def _band(self, page, mm):
        page.fill('#bp-new', str(mm))
        page.click('[data-band-add]')
        page.wait_for_load_state('networkidle')

    def test_step1_draws_what_is_seen(self):
        page = self._step1()
        self.assertEqual(self._data(page)['m3dqSeen'], '')
        self.assertIn('nothing is computed yet', page.inner_text('#m3d-side'))
        self.assertIn('not a simulation of your mill', page.inner_text('.m3d .m3d-honest'))
        self._pick(page, 0)                            # stripes along the strip
        page.wait_for_selector('.m3d[data-m3dq-seen="along"]')
        self._band(page, 300)
        page.wait_for_selector('.m3d[data-m3d-bands="1"]')
        self._band(page, 860)
        page.wait_for_selector('.m3d[data-m3d-bands="2"][data-m3dq-seen=""]')
        self.assertEqual(sorted(page.locator('.m3d-band').all_inner_texts()), ['300 mm', '860 mm'])
        self.assertIn('wider than to scale', page.inner_text('#m3d-side'))
        self._pick(page, 1)                            # marks across: no spacing yet, and it says so
        page.wait_for_selector('.m3d[data-m3dq-seen="across"][data-m3d-bands="0"]')
        self.assertNotIn('m3dqSPitch', self._data(page))
        self.assertIn('means nothing yet', page.inner_text('#m3d-side'))
        self._spacing(page, 600, 320)
        page.wait_for_selector('.m3d[data-m3dq-s-pitch="0.32"]')
        self.assertIn('320 mm at 600 m/min', page.inner_text('#m3d-side'))
        page.fill(self.PITCH.format('pitch_m'), '25')
        page.wait_for_selector('.m3d[data-m3dq-s-pitch="0.025"]')
        st = self._data(page)
        self.assertAlmostEqual(float(st['m3dqSGap']), 0.025 * int(st['m3dqSEvery']))
        # the faces
        self.assertEqual(st['m3dqSFaces'], '1')
        self._chip(page, 'faces', '"both"')
        page.wait_for_selector('.m3d[data-m3dq-s-faces="2"]')
        self.assertIn('Faces\nboth', page.inner_text('#m3d-side'))

    def test_a_question_lights_its_place(self):
        page = self._step1()
        self._pick(page, 0)
        for qid, places in (('zone_switching', 'sprays'), ('only_after_release', 'rewind'),
                            ('positions_move_after_wr_change', 'work_rolls')):
            page.focus(f'#f-q-{qid} input')
            page.wait_for_selector(f'.m3d[data-m3dq-for="{qid}"][data-m3dq-places="{places}"][data-m3d-place="{places}"]')
            label = next(p['label'] for p in bpl.mill_places()['places'] if p['id'] == places)
            self.assertEqual(page.locator('.m3d-lab.on').inner_text(), label)
            # above the questions the picture stays in sight and does not cover the one answered
            pic, q = page.locator('.m3dq').bounding_box(), page.locator(f'#f-q-{qid} label.chip').first.bounding_box()
            self.assertGreaterEqual(pic['y'], -1)
            self.assertGreaterEqual(q['y'], pic['y'] + pic['height'] - 1, qid)
        # the pointer goes before the focus, and the focus is back when it leaves
        page.locator('#f-q-zone_switching .lab, #f-q-zone_switching label.chip').first.hover()
        page.wait_for_selector('.m3d[data-m3dq-for="zone_switching"]')
        page.mouse.move(2, 450)
        page.wait_for_selector('.m3d[data-m3dq-for="positions_move_after_wr_change"]')
        # a pointer at rest does not win over the focus when the page moves under it; moved again, even
        # within the question it came to rest on, it does
        q = page.locator('#f-q-zone_switching label.chip').first
        q.hover()
        page.wait_for_selector('.m3d[data-m3dq-for="zone_switching"]')
        page.focus('#f-q-only_after_release input')
        page.wait_for_selector('.m3d[data-m3dq-for="only_after_release"]')
        b = q.bounding_box()
        page.evaluate("() => { window.moves = 0; document.addEventListener('mouseover', () => { window.moves++; }, true); }")
        page.evaluate("scrollBy({top: 200, behavior: 'instant'})")
        page.wait_for_function('() => window.moves > 0')            # another element is under the pointer
        page.evaluate("scrollBy({top: -200, behavior: 'instant'})")
        page.wait_for_function("() => document.querySelector('#f-q-zone_switching label.chip').matches(':hover')")
        self.assertEqual(self._data(page)['m3dqFor'], 'only_after_release')
        page.mouse.move(b['x'] + b['width'] / 2 + 3, b['y'] + b['height'] / 2)
        page.wait_for_selector('.m3d[data-m3dq-for="zone_switching"]')
        page.mouse.move(2, 450)
        # a question of more than one place, and one that is not on the mill
        for qid in ('after_narrower_coil', 'changed_before'):
            loc = page.locator(f'#f-q-{qid} input').first
            page.evaluate("document.querySelectorAll('.m3dform details').forEach(d => { d.open = true; })")
            loc.focus()
            want = ' '.join(p for p in bpl.MILL_STEP_QUESTION_PLACES[qid] if p != bpl.MILL_PLACE_OFF)
            page.wait_for_selector(f'.m3d[data-m3dq-for="{qid}"][data-m3dq-places="{want}"]')
        self.assertEqual(self._data(page)['m3dPlace'], '')

    def test_step2_follows_the_numbers(self):
        page = self._step1()
        self._go(page, 'rolling')
        st = self._data(page)
        tags = page.locator('.m3d-band').all_inner_texts()
        self.assertTrue(any(t.startswith('Entry ') for t in tags), tags)
        self.assertTrue(any(t.endswith('% thinner') for t in tags), tags)
        self.assertTrue(any('m/min' in t for t in tags), tags)
        page.fill('#f-in-strip_width', '900')          # typed, not left yet
        page.wait_for_selector('.m3d[data-m3dq-width="900"][data-m3dq-places="strip"]')
        self.assertNotEqual(st['m3dqWidth'], '900')
        self.assertTrue(page.evaluate("() => document.activeElement.id === 'f-in-strip_width'"))
        page.fill('#f-in-exit_gauge', '25')
        page.wait_for_function("() => /25 µm, too thin to draw/.test(document.getElementById('m3d-side').textContent)")
        value = page.evaluate("() => Array.from(document.querySelectorAll('#f-in-product option')).map(o => o.value).filter(Boolean)[2]")
        page.select_option('#f-in-product', value)
        page.wait_for_load_state('networkidle')
        name = page.evaluate("() => { const s = document.getElementById('f-in-product'); return s.options[s.selectedIndex].text; }")
        self._ready(page)
        self.assertIn(name, page.inner_text('#m3d-side'))

    def test_one_scene_for_the_page(self):
        page = self._step1()
        first = self._data(page)
        page.evaluate("() => { document.querySelector('.m3d canvas').mine = 1; }")
        for step in ('rolling', 'mill', 'see', 'rolling'):
            self._go(page, step)
            st = self._data(page)
            self.assertEqual((st['m3dScenes'], st['m3dBuilds']), (first['m3dScenes'], first['m3dBuilds']), step)
            self.assertTrue(page.evaluate("() => document.querySelector('.m3d canvas').mine === 1"), step)
            tri, calls = map(int, st['m3dCost'].split())
            self.assertLess(tri, 40000)
            self.assertLess(calls, 260)
        self.assertEqual(first['m3dScenes'], '1')
        page.fill('#f-in-strip_width', '950')          # another size: the model again, not the renderer
        page.wait_for_selector('.m3d[data-m3dq-width="950"]')
        st = self._data(page)
        self.assertEqual((st['m3dScenes'], int(st['m3dBuilds'])), ('1', int(first['m3dBuilds']) + 1))

    def test_first_question_in_sight_and_the_fold(self):
        page = self._step1()
        bar = page.locator('.runbar').bounding_box()['y']
        for step, sel in (('see', '#f-q-fault_kind'), ('rolling', '#f-in-product')):
            self._go(page, step)
            page.evaluate('() => scrollTo(0, 0)')
            b = page.locator(sel).bounding_box()
            self.assertLessEqual(b['y'] + b['height'], bar, step)
        # folded away: one line, remembered over a step and a reload, nothing drawn meanwhile
        page.click('[data-m3dq-fold]')
        page.wait_for_selector('.m3dq.shut [data-m3dq-fold][aria-expanded="false"]')
        self.assertFalse(page.locator('.m3dq .m3d-stage').is_visible())
        page.click('.progress [data-step="see"]')
        page.wait_for_selector('.m3dq.shut[data-m3d="see"][data-m3d-state="shut"]')
        page.wait_for_timeout(600)
        page.reload()
        page.wait_for_selector('.m3dq.shut')
        self.assertLess(page.locator('.m3dq').bounding_box()['height'], 50)
        page.click('[data-m3dq-fold]')
        self._ready(page)
        self.assertTrue(page.locator('.m3dq .m3d-stage').is_visible())

    def test_nothing_overflows(self):
        for size in (SIZE, {'width': 1600, 'height': 900}, WIDE):
            page = self._step1(size)
            self._pick(page, 0)
            self._band(page, 300)
            for step in ('see', 'rolling'):
                self._go(page, step)
                self.assertLessEqual(self.sideways_overflow(page), 0, (size, step))
                pic, form = (page.locator(x).bounding_box() for x in ('.m3dq', '.m3dform'))
                if size['width'] < 1600:
                    self.assertGreaterEqual(form['y'], pic['y'] + pic['height'] - 1)
                else:
                    self.assertGreaterEqual(pic['x'], form['x'] + form['width'])
                    self.assertLess(abs(pic['y'] - form['y']), 40)
                self.assertTrue(page.evaluate("() => { const s = document.getElementById('m3d-side'); return s.scrollWidth <= s.clientWidth + 1; }"), (size, step))
                page.evaluate('() => scrollTo(0, 0)')
            page.close()

    def _fault(self, page, kind, answers, spacing=None):
        self._chip(page, 'fault_kind', f'"{kind}"')
        if spacing:
            self._spacing(page, *spacing)
        for qid, v in answers:
            self._chip(page, qid, v)
        page.click('#runbtn')
        page.wait_for_selector('.result.faultres #shortlist')
        self._ready(page)

    def _every_cause(self, page, kind, own=()):
        own = dict(own)
        labels = {p['id']: p['label'] for p in bpl.mill_places()['places'] + [bpl.mill_places()['off']]}
        ids = page.eval_on_selector_all('[data-m3df]', 'els => els.map(e => e.dataset.m3df)')
        self.assertEqual(sorted(ids), sorted(r.id for r in bf.rules_of(kind)))
        for cid in ids:
            page.click(f'[data-m3df="{cid}"]')
            place = own.get(cid, bpl.MILL_FAULT_CAUSE_PLACES[cid])
            lit = '' if place == bpl.MILL_PLACE_OFF else place
            page.wait_for_selector(f'.m3d[data-m3d-cause="{cid}"][data-m3df-at="{place}"][data-m3d-place="{lit}"]')
            self.assertEqual(page.get_attribute(f'[data-m3df="{cid}"]', 'aria-pressed'), 'true')
            self.assertEqual(page.locator('[data-m3df][aria-pressed="true"]').count(), 1)
            self.assertIn(labels[place], page.inner_text('#m3d-side'))

    def test_holes(self):
        page = self._step1()
        self._fault(page, 'holes', [('holes_larger', 'true')], (600, 850))
        self.assertEqual(self._data(page)['m3dqSeen'], 'holes')
        self._every_cause(page, 'holes')
        view = self.summary_of(page.url.split('run=')[1].split('&')[0])['fault_view']['mill3d']['marks']
        page.click('[data-m3dv="marks"]')
        page.wait_for_selector(f'.m3d[data-m3dv-on="marks"][data-m3d-place="{view["place"]}"][data-m3d-cause="{view["cause"]}"]')
        self._plain_first(page, view)
        self.assertLessEqual(self.sideways_overflow(page), 0)
        page.set_checked('#t3d', False)                # off: the rows as they were
        self.assertEqual(page.locator('[data-m3df], #onmill').count(), 0)
        self.assertGreater(page.locator('#shortlist li[data-fault] .hname > strong').count(), 0)

    def _plain_first(self, page, view):
        text = page.inner_text('#m3d-side')
        self.assertTrue(view['source_plain'] and view['source'])
        self.assertIn('The model\'s name for it: ' + view['source'], text)
        self.assertLess(text.index(view['source_plain']), text.index(view['source']))

    def test_edge_faults(self):
        page = self._step1()
        self._fault(page, 'edge', [('edge_fault_type', '"cracks"'), ('edge_sides', '"one"')])
        st = self._data(page)
        self.assertEqual((st['m3dqSeen'], st['m3dqSEdges']), ('edges', '1'))
        self.assertEqual(page.locator('[data-m3dv]').count(), 0)       # no spacing to draw for this kind
        self._every_cause(page, 'edge')
        self.assertLessEqual(self.sideways_overflow(page), 0)

    def _from_front(self, kind, size=SIZE):
        page = self.open_page(size)
        self.goto(page)
        page.set_checked('#t3d', True)
        page.click(f'[data-way-kind="{kind}"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        self._ready(page)
        page.mouse.move(2, size['height'] // 2)
        return page

    def test_a_kind_from_the_front_page(self):
        for kind, (draw, _, _) in bpl.MILL_FAULT_KINDS.items():
            page = self._from_front(kind)
            seen = '' if draw == 'none' else draw
            page.wait_for_selector(f'.m3d[data-m3d="see"][data-m3dq-seen="{seen}"]')
            text = page.inner_text('#m3d-side')
            self.assertIn(bf.KIND_SHORT[kind], text)
            self.assertIn(bpl.MILL_FAULT_NOTES.get(kind, ''), text)
            self.assertIn('not a simulation of your mill', page.inner_text('.m3d .m3d-honest'))
            self.assertTrue(page.is_checked(self.CHIP.format('fault_kind', f'"{kind}"')))
            self.assertLessEqual(self.sideways_overflow(page), 0, kind)
            page.wait_for_timeout(600)                 # the switch is kept over a reload
            page.reload()
            self._ready(page)
            self.assertTrue(page.is_checked('#t3d'))
            page.close()

    def test_an_answer_changes_the_drawing(self):
        for kind, (qid, shapes) in bpl.MILL_FAULT_SHAPES.items():
            page = self._from_front(kind)
            draw = bpl.MILL_FAULT_KINDS[kind][0]
            page.wait_for_selector(f'.m3d[data-m3dq-seen="{draw}"]:not([data-m3dq-s-shape])')
            for v, shape in shapes.items():
                self._chip(page, qid, f'"{v}"')
                page.wait_for_selector(f'.m3d[data-m3dq-seen="{draw}"][data-m3dq-s-shape="{shape}"]')
            page.close()

    def test_the_later_kinds(self):
        for kind, answers in (('coil', [('coil_look', '"tower"')]),
                              ('thickness', [('thickness_pattern', '"drift"')]),
                              ('scratch', [('scratch_look', '"short_dashes"')]),
                              ('spots', [('spot_look', '"dark_film"')]),
                              ('wrinkle', [('fold_direction', '"at_angle"')]),
                              ('matt_side', [('matt_look', '"bright_spots"')]),
                              ('after_anneal', [('anneal_look', '"stuck_laps"')])):
            page = self._from_front(kind)
            self._fault(page, kind, answers)
            draw = bpl.MILL_FAULT_KINDS[kind][0]
            self.assertEqual(self._data(page)['m3dqSeen'], '' if draw == 'none' else draw)
            self._every_cause(page, kind)
            text = page.inner_text('#m3d-side')
            self.assertIn(bpl.MILL_FAULT_NOTES[kind], text)
            self.assertIn('the place shown is our reading, not computed', text)
            self.assertLessEqual(self.sideways_overflow(page), 0, kind)
            page.close()

    def test_scratches_at_a_roll_pitch(self):
        page = self._from_front('scratch')
        self._fault(page, 'scratch', [], (600, 850))
        view = self.summary_of(page.url.split('run=')[1].split('&')[0])['fault_view']['mill3d']['marks']
        self.assertTrue(view['available'], view)
        page.click('[data-m3dv="marks"]')
        page.wait_for_selector(f'.m3d[data-m3dv-on="marks"][data-m3d-place="{view["place"]}"][data-m3d-cause="dirty_roll"]')
        self._plain_first(page, view)

    def test_laps_that_stick_end_to_end(self):
        page = self._from_front('stuck_laps')
        page.wait_for_selector('.m3d[data-m3dq-seen="rings"]:not([data-m3dq-s-shape])')
        for v, shape in bpl.MILL_FAULT_SHAPES['stuck_laps'][1].items():
            self._chip(page, 'stuck_where', f'"{v}"')
            page.wait_for_selector(f'.m3d[data-m3dq-s-shape="{shape}"]')
        # each question of the kind marks its place
        for qid in ('stuck_what', 'stuck_where', 'parts_cleanly'):
            self.assertEqual(bpl.MILL_STEP_QUESTION_PLACES[qid], ('rewind',))
        page.hover('[data-q="stuck_where"]')
        page.wait_for_selector('.m3d-pl.on[data-m3d-place="rewind"], .m3d[data-m3d-place="rewind"]')
        self._chip(page, 'doubled', 'true')                        # asked for a doubled pass only
        self._chip(page, 'stuck_what', '"pack_sheets"')            # a pack: nothing on the coil
        page.wait_for_selector('.m3d[data-m3dq-seen=""]')
        self.assertIn(bpl.MILL_FAULT_ANSWERS['stuck_laps'][1]['pack_sheets'][2], page.inner_text('#m3d-side'))
        self._chip(page, 'stuck_what', '"coil_laps"')
        page.wait_for_selector('.m3d[data-m3dq-seen="rings"]')
        self._chip(page, 'stuck_where', '"in_lane"')
        page.click('#runbtn')                                      # the rules run at once: no waiting picture
        page.wait_for_selector('.result.faultres #shortlist')
        self._ready(page)
        self.assertEqual(self._data(page)['m3dqSShape'], 'coil_lane')
        self._every_cause(page, 'stuck_laps')
        self.assertEqual(page.locator('.rowmore[open]').count(), 0)       # no fold forced open
        self.assertLessEqual(self.sideways_overflow(page), 0)

    def test_bright_spots(self):
        page = self._from_front('spots')
        self._chip(page, 'spot_look', '"bright_spots"')       # the spacing is asked for these only
        self._fault(page, 'spots', [], (600, 850))
        self.assertEqual(self._data(page)['m3dqSeen'], 'dots')
        view = self.summary_of(page.url.split('run=')[1].split('&')[0])['fault_view']['mill3d']['marks']
        self.assertTrue(view['available'], view)
        self._every_cause(page, 'spots', {'bright_roll_print': view['place']})
        page.click('[data-m3dv="marks"]')
        page.wait_for_selector(f'.m3d[data-m3dv-on="marks"][data-m3d-cause="bright_roll_print"][data-m3d-place="{view["place"]}"]')
        page.click('[data-m3df="bright_stock"]')               # another cause: its own place, no overlay left
        page.wait_for_selector('.m3d[data-m3dv-on=""][data-m3d-cause="bright_stock"][data-m3d-place="unwind"]')

    def test_from_scratches_to_the_bands(self):
        page = self._from_front('scratch')
        self._chip(page, 'scratch_look', '"continuous_line"')
        page.wait_for_selector('.m3d[data-m3dq-seen="scratches"][data-m3dq-s-shape="line"]')
        self._chip(page, 'line_felt', 'false')
        page.click('.kindroute button')
        page.wait_for_selector('.m3d[data-m3dq-seen=""]:not([data-m3dq-s-shape])')
        self.assertEqual(page.locator('input[data-chip="fault_kind"]:checked').count(), 1)
        self.assertFalse(page.is_checked(self.CHIP.format('fault_kind', '"scratch"')))
        text = page.inner_text('#m3d-side')
        self.assertNotIn('scratches', text)
        self.assertIn('Pick the direction of the marks', text)
        self._pick(page, 0)                            # and the picture goes on from there
        page.wait_for_selector('.m3d[data-m3dq-seen="along"]')

    def test_open_rows_beside_the_card(self):
        for w, beside in ((1366, False), (1600, True), (1920, True), (2560, True)):
            page = self._from_front('stuck_laps', {'width': w, 'height': 1000})
            self._fault(page, 'stuck_laps', [('stuck_where', '"in_lane"')])
            folds = page.locator('#shortlist li[data-fault] .rowmore > summary')
            folds.nth(0).click()
            folds.nth(1).click()
            self._ready(page)
            was = page.eval_on_selector_all('#shortlist .rowmore[open]', 'e => e.map(x => x.dataset.more)')
            self.assertEqual(len(was), 2)
            cid = page.eval_on_selector_all('[data-m3df]', 'e => e.map(x => x.dataset.m3df)')[2]
            page.click(f'[data-m3df="{cid}"]')
            page.wait_for_selector(f'.m3d[data-m3d-cause="{cid}"]')
            self.assertEqual(page.eval_on_selector_all('#shortlist .rowmore[open]',
                                                       'e => e.map(x => x.dataset.more)'), was)
            a, b = (page.eval_on_selector(s, 'e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.width]; }')
                    for s in ('#shortlist', '#onmill'))
            self.assertEqual(a[1] <= b[0], beside, w)
            self.assertGreater(b[2], 600, w)
            # nothing of a row runs over its neighbour or out of the card
            self.assertEqual(page.evaluate("""() => Array.from(document.querySelectorAll('#shortlist li[data-fault]')).filter(li =>
                li.scrollWidth > li.clientWidth + 1).map(li => li.dataset.fault)"""), [], w)
            self.assertLessEqual(self.sideways_overflow(page), 0, w)
            # a tag ("Our reading: ...") is not broken in two beside the name: it goes to the next line
            # whole, and takes two lines only where it has a line to itself and is still too long for
            # it. The page uses the machine's own font, so this is measured in named fonts as well
            for font in [''] + [f for f in FONTS if page.evaluate(HAS_FONT_JS, f)]:
                page.evaluate(FONT_JS, font)
                self.assertEqual(page.evaluate(TAG_BROKEN_JS), [], (w, font or 'the font of this machine'))
            page.close()

    def test_plain_words_before_the_models_name(self):
        page = self.open_page(SIZE)
        self.goto(page)
        page.set_checked('#t3d', True)
        self.open_run(page, self.ids['bearing-order-demo'])
        self._ready(page)
        page.click('[data-m3dv="marks"]')
        page.wait_for_selector('.m3d[data-m3dv-on="marks"]')
        view = self.summary_of(self.ids['bearing-order-demo'])['strip_view']['mill3d']['marks']
        self.assertIn('a work-roll bearing, inner ring', view['source_plain'])
        self._plain_first(page, view)


# where on the picture a part can be pressed: the middle of the longest run of points over it
PART_JS = """place => { const cv = document.querySelector('.m3d canvas'), r = cv.getBoundingClientRect(); let best = null, n = 0;
  for (let y = r.top + 6; y < r.bottom - 40; y += 5) { let from = null;
    for (let x = r.left + 6; x < r.right - 6; x += 5) {
      const top = document.elementFromPoint(x, y) === cv;
      if (top) cv.dispatchEvent(new PointerEvent('pointermove', {clientX: x, clientY: y, bubbles: true}));
      const l = top && cv.style.cursor === 'pointer' && document.querySelector('.m3d-lab[data-for="' + place + '"]');
      if (l) { if (from === null) from = x; if (x - from >= n) { n = x - from; best = [(x + from) / 2, y]; } } else { from = null; } } }
  cv.dispatchEvent(new PointerEvent('pointerleave')); return best; }"""
# the first question of the place chosen: is it in the room between the view and the run bar?
FIRST_JS = """sel => { const n = document.querySelector(sel); if (!n) return null;
  const v = document.querySelector('.m3d').getBoundingClientRect(), f = document.querySelector('.m3dform').getBoundingClientRect();
  const r = n.getBoundingClientRect(), above = v.left < f.right;
  return {top: r.top, head: Math.min(r.bottom, r.top + 120), from: above ? v.bottom : 0, view: v.top,
    to: document.querySelector('.runbar').getBoundingClientRect().top, id: n.dataset.q || n.dataset.group,
    open: !n.closest('details:not([open])') && (n.tagName !== 'DETAILS' || n.open)}; }"""
SETTLED_JS = """() => new Promise(done => { let y = -1, since = 0; const t0 = performance.now(), look = () => {
  const now = performance.now(); if (scrollY !== y) { y = scrollY; since = now; }
  if (now - t0 > 1100 && now - since > 250) done(true); else setTimeout(look, 40); }; look(); })"""
# every marked block shown: the bar at its left edge (from its shadows) against the text and the fields in
# it, whether the bar is cut off, and how far the text moves with the mark
BAR_JS = """() => Array.from(document.querySelectorAll('.m3d-here')).filter(n => n.checkVisibility()).map(n => {
  const cs = getComputedStyle(n), r = n.getBoundingClientRect(), orange = getComputedStyle(document.querySelector('.m3d-pl.on')).borderTopColor;
  const walk = () => { const w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT), out = []; while (w.nextNode()) {
      const t = w.currentNode, g = document.createRange(); if (!t.data.trim() || t.parentElement.closest('.sr')) continue;
      g.selectNodeContents(t); const b = g.getBoundingClientRect(); if (b.width > 1) out.push([b.left, t.data.trim().slice(0, 30)]); }
    n.querySelectorAll('input,select,textarea,button').forEach(f => { const b = f.getBoundingClientRect();
      if (b.width > 1 && getComputedStyle(f).opacity !== '0' && !f.closest('.sr')) out.push([b.left, f.tagName + ' ' + f.id]); });
    return out; };
  const shadows = cs.boxShadow.split(/,(?![^(]*\\))/).map(s => ({c: s.match(/rgba?\\([^)]*\\)/)[0], x: parseFloat(s.replace(/rgba?\\([^)]*\\)/, '')), inset: /inset/.test(s)}));
  const bar = shadows.find(s => s.c === orange), over = shadows.find(s => !s.inset && s !== bar);
  if (!bar) return {id: n.id, bar: null};
  const left = bar.inset ? r.left + parseFloat(cs.borderLeftWidth) : r.left + bar.x;
  const right = bar.inset ? left + bar.x : r.left + (over ? over.x : 0);
  let cut = left < 0; for (let a = n.parentElement; a; a = a.parentElement)
    if (getComputedStyle(a).overflowX !== 'visible' && a !== document.body && a !== document.documentElement && a.getBoundingClientRect().left > left) cut = true;
  const at = walk(), first = at.reduce((a, b) => b[0] < a[0] ? b : a); n.classList.remove('m3d-here');
  const moved = walk().reduce((m, b, i) => Math.max(m, Math.abs(b[0] - at[i][0])), 0); n.classList.add('m3d-here');
  return {id: n.dataset.q || n.dataset.group || n.dataset.more || n.className, tag: n.tagName, frame: parseFloat(cs.borderLeftWidth) > 0, left, right, first, cut, moved}; })"""
# the WebGL pictures made and the frames of the 3D view still asked for
COUNT_JS = """(() => { window.gl = new Set(); window.frames3d = new Map();
  const g = HTMLCanvasElement.prototype.getContext, rq = window.requestAnimationFrame, cx = window.cancelAnimationFrame;
  HTMLCanvasElement.prototype.getContext = function (k, o) {
    if (/webgl/.test(String(k))) window.gl.add(this); return g.call(this, k, o); };
  window.requestAnimationFrame = f => { const id = rq.call(window, t => { window.frames3d.delete(id); f(t); });
    if (/m3d/.test(String(f))) window.frames3d.set(id, 1); return id; };
  window.cancelAnimationFrame = id => { window.frames3d.delete(id); cx.call(window, id); }; })();"""


class ChooseAndWait(BrowserCase):
    """Package 6: a part chosen brings the form to its questions, a question shows its part, and the
    mill runs while a run is computed."""

    engine_demo = DEMO

    def _step(self, step, size=SIZE, example=EXAMPLE, reduced=False):
        page = self.open_page(size)
        if reduced:
            page.emulate_media(reduced_motion='reduce')
        self.goto(page)
        page.set_checked('#t3d', True)
        page.click(f'[data-example="{example}"]')
        page.wait_for_selector('.progress')
        page.click(f'.progress [data-step="{step}"]')
        page.wait_for_selector(f'.m3d[data-m3d="{step}"][data-m3d-state="ready"]')
        page.wait_for_load_state('networkidle')
        self._settled(page)
        return page

    def _settled(self, page):
        page.evaluate(SETTLED_JS)          # also past the one correction after a group opened

    def _tag(self, page, place):
        return page.locator(f'.m3d-places [data-m3d-place="{place}"]')

    def _marked(self, page):
        return page.eval_on_selector_all('.m3d-places [aria-pressed="true"]', 'e => e.map(x => x.dataset.m3dPlace)')

    def _arrived(self, page, what, sel='.m3d-here'):
        """The first question of the place is open and in sight, with the view beside or above it."""
        self._settled(page)
        f = page.evaluate(FIRST_JS, sel)
        self.assertIsNotNone(f, what)
        self.assertTrue(f['open'], (what, f))
        self.assertGreaterEqual(f['top'], f['from'] - 1, (what, f))
        self.assertLessEqual(f['head'], f['to'] + 1, (what, f))
        self.assertGreater(f['view'], -60, (what, f))
        return f

    # ------------------------------------------------------------------ the part, then the form
    def test_a_tag_brings_the_form(self):
        for size in (SIZE, {'width': 1536, 'height': 730}, WIDE, {'width': 2560, 'height': 1440}):
            page = self._step('mill', size)
            what = f'{size["width"]} flatness roll'
            self._tag(page, 'shapemeter').click()
            page.wait_for_selector('.m3d[data-m3d-place="shapemeter"]')
            self.assertEqual(self._arrived(page, what)['id'], 'flatness_roll')
            self.assertGreater(page.evaluate('scrollY'), 1000)
            self.assertEqual(page.evaluate('document.activeElement.dataset.m3dPlace'), 'shapemeter')
            self.assertTrue(page.locator('body > [aria-live]', has_text='The form is at: A flatness roll').count(), what)
            # pointing at another tag moves nothing; the same tag again clears it, and the form stays
            y = page.evaluate('scrollY')
            self._tag(page, 'gauge').hover()
            self._tag(page, 'shapemeter').click()
            page.wait_for_selector('.m3d[data-m3d-place=""]')
            self._settled(page)
            self.assertEqual(page.evaluate('scrollY'), y, what)
            page.close()
        self.assert_clean()

    def test_the_mark_covers_no_text(self):
        """The orange bar at a marked block stands clear of its first letters and fields, in every step,
        and marking a block moves none of its text."""
        kinds = set()
        for size in (SIZE, WIDE, {'width': 2560, 'height': 1440}):
            page = self._step('see', size)
            for step in ('see', 'rolling', 'mill'):
                if step != 'see':
                    page.click(f'.progress [data-step="{step}"]')
                    page.wait_for_selector(f'.m3d[data-m3d="{step}"][data-m3d-state="ready"]')
                    page.wait_for_load_state('networkidle')
                for place in page.eval_on_selector_all('.m3d-places [data-m3d-place]', 'e => e.map(x => x.dataset.m3dPlace)'):
                    self._tag(page, place).evaluate('b => b.click()')
                    blocks = page.evaluate(BAR_JS)
                    self.assertTrue(blocks, (step, place))
                    for b in blocks:
                        what = (size['width'], step, place, b)
                        self.assertIsNotNone(b.get('left'), what)
                        self.assertAlmostEqual(b['right'] - b['left'], 4, delta=0.1, msg=str(what))
                        self.assertGreaterEqual(b['first'][0], b['right'] + 3, what)
                        self.assertLess(b['moved'], 0.1, what)
                        self.assertFalse(b['cut'], what)
                        kinds.add((step == 'mill', b['tag'], b['frame']))
            page.close()
        # a question by itself, a framed fold, and a group of the list without a frame
        self.assertLessEqual({(True, 'DIV', False), (True, 'DETAILS', True), (True, 'DETAILS', False), (False, 'DIV', False)}, kinds)
        self.assert_clean()

    def test_the_part_in_the_picture_brings_the_form(self):
        page = self._step('mill')
        at = page.evaluate(PART_JS, 'unwind')
        page.mouse.click(*at)
        page.wait_for_selector('.m3d[data-m3d-place="unwind"]')
        first = next(q.id for q in bpl.QUESTIONS if bpl.MILL_QUESTION_PLACES.get(q.id) == 'unwind' and q.step == 'mill')
        self._arrived(page, 'unwind', f'#f-q-{first}')
        self.assertEqual(self._marked(page), ['unwind'])
        self.assertFalse(page.evaluate("() => !!document.activeElement.closest('.m3dform')"))
        self.assert_clean()

    def test_steps_1_and_2(self):
        page = self._step('see')
        for step in ('see', 'rolling'):
            if step == 'rolling':
                page.click('.progress [data-step="rolling"]')
                page.wait_for_selector('.m3d[data-m3d="rolling"][data-m3d-state="ready"]')
                self._settled(page)
            tags = page.eval_on_selector_all('.m3d-places [data-m3d-place]', 'e => e.map(x => x.dataset.m3dPlace)')
            self.assertGreater(len(tags), 3, step)
            self.assertEqual(tags, [p for p in [*bpl.MILL_PLACE_IDS, 'off'] if p in tags])
            for place in (tags[0], 'strip', 'off'):
                self._tag(page, place).click()
                page.wait_for_function("p => document.querySelector('.m3d-places [aria-pressed=\"true\"]')?.dataset.m3dPlace === p", arg=place)
                self._arrived(page, (step, place))
                self.assertEqual(page.evaluate('document.activeElement.dataset.m3dPlace'), place)
                self.assertGreater(page.locator('#m3d-side [data-m3d-go]').count(), 0)
            # a part of the picture this step asks nothing about: said so, and the form is left alone
            self.assertNotIn('drive', tags)
            y, at = page.evaluate('scrollY'), page.evaluate(PART_JS, 'drive')
            page.mouse.click(*at)
            page.wait_for_function("() => /No question of this place/.test(document.getElementById('m3d-side').textContent)")
            self._settled(page)
            self.assertEqual(page.evaluate('scrollY'), y, step)
            self.assertIn('Main drive', page.inner_text('#m3d-side h3'))
        self.assert_clean()

    def test_a_low_or_narrow_window_is_not_scrolled(self):
        # the view would leave the window with the form: the links of the panel lead there instead
        page = self._step('mill', {'width': 1366, 'height': 600})
        y = page.evaluate('scrollY')
        self._tag(page, 'shapemeter').click()
        page.wait_for_selector('.m3d[data-m3d-place="shapemeter"]')
        self._settled(page)
        self.assertLess(abs(page.evaluate('scrollY') - y), 400)
        self.assertGreater(page.locator('#m3d-side [data-m3d-go]').count(), 0)
        self.assertLess(page.evaluate("document.querySelector('.m3d-stage').getBoundingClientRect().top"), 600)
        self.assert_clean()

    def test_reduced_motion(self):
        page = self._step('mill', reduced=True)
        page.evaluate("""() => { const by = window.scrollBy; window.how = [];
          window.scrollBy = function (o) { window.how.push(o.behavior); return by.call(window, o); }; }""")
        self._tag(page, 'shapemeter').click()
        self._arrived(page, 'reduced')
        self.assertEqual(set(page.evaluate('window.how')), {'auto'})
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.m3d-here>summary')).animationName"), 'none')
        # the mill of the waiting view stands still, its parts lit
        rid = self._start(page)
        self._stage(page, rid, 'width')
        self.assertEqual(page.get_attribute('.m3dw .m3d', 'data-m3d-playing'), 'no')
        self.assertEqual(page.get_attribute('.m3dw .m3d', 'data-m3dw-places'), 'sprays work_rolls strip')
        self.assert_clean()

    # ------------------------------------------------------------------ the question, then the part
    def test_a_question_shows_its_part(self):
        page = self._step('mill')
        f = page.locator('#f-in-friction')
        f.scroll_into_view_if_needed()
        self._settled(page)
        y = page.evaluate('scrollY')
        f.click()
        page.wait_for_selector('.m3d[data-m3d-place="gap"]')
        self.assertEqual(self._marked(page), ['gap'])
        self.assertEqual(page.inner_text('#m3d-side h3'), 'Roll gap and gap cylinders')
        page.keyboard.press('Control+a')
        page.keyboard.type('0.045')
        page.keyboard.press('ArrowLeft')
        page.wait_for_timeout(500)
        page.keyboard.type('1')
        self.assertEqual(f.input_value(), '0.0415')
        self.assertEqual(page.evaluate('document.activeElement.id'), 'f-in-friction')
        self.assertEqual(page.evaluate('scrollY'), y)
        # a question of a fold, by its group; one that is not on the mill; the title of a fold
        page.focus('#casename')
        page.wait_for_selector('.m3d[data-m3d-place="off"]')
        self.assertEqual(self._marked(page), ['off'])
        page.focus('details[data-more="mill:Rolling oil"] > summary')
        page.wait_for_selector('.m3d[data-m3d-place="oil"]')
        self.assertFalse(page.evaluate("document.querySelector('details[data-more=\"mill:Rolling oil\"]').open"))
        # the links of the panel go through the list of the place chosen without changing it
        self._tag(page, 'exit_rolls').click()
        for i in range(page.locator('#m3d-side [data-m3d-go]').count()):
            page.locator('#m3d-side [data-m3d-go]').nth(i).click()
            page.wait_for_timeout(250)
            self.assertEqual(self._marked(page), ['exit_rolls'])
            self.assertTrue(page.evaluate("() => !!document.activeElement.closest('.m3dform')"))
        self.assert_clean()

    def test_quick_tabbing_changes_the_picture_once(self):
        page = self._step('mill')
        page.focus('#f-in-wr_diameter')
        page.wait_for_selector('.m3d[data-m3d-place="work_rolls"]')
        page.evaluate("""() => { window.places = []; new MutationObserver(() => window.places.push(document.querySelector('.m3d').dataset.m3dPlace))
          .observe(document.querySelector('.m3d'), {attributes: true, attributeFilter: ['data-m3d-place']});
          ['friction', 'stretch_modulus', 'exit_span', 'nozzle_pitch'].forEach(q => document.getElementById('f-in-' + q).focus({preventScroll: true})); }""")
        page.wait_for_selector('.m3d[data-m3d-place="sprays"]')
        self.assertEqual(set(page.evaluate('window.places')), {'sprays'})
        self.assert_clean()

    def test_steps_1_and_2_show_the_part(self):
        page = self._step('rolling')
        page.focus('#f-in-strip_width')
        page.wait_for_function("() => document.querySelector('.m3d-places [aria-pressed=\"true\"]')?.dataset.m3dPlace === 'strip'")
        self.assertEqual(page.inner_text('#m3d-side h3 >> nth=0'), 'The strip')
        y = page.evaluate('scrollY')
        page.fill('#f-in-strip_width', '900')
        page.wait_for_selector('.m3d[data-m3dq-width="900"]')
        self.assertEqual(page.evaluate('document.activeElement.id'), 'f-in-strip_width')
        self.assertEqual(page.evaluate('scrollY'), y)
        page.focus('#f-in-product')
        page.wait_for_function("() => document.querySelector('.m3d-places [aria-pressed=\"true\"]')?.dataset.m3dPlace === 'off'")
        self.assertEqual(page.get_attribute('.m3d', 'data-m3d-place'), '')      # nothing lit
        self.assert_clean()

    # ------------------------------------------------------------------ the mill while a run computes
    def _start(self, page):
        self.gate.hold()
        if not page.locator('#runbtn').count():
            page.click('.progress li:last-child [data-step]')
        page.click('#runbtn')
        page.wait_for_selector('#elapsed')
        store = self.server.store
        self.wait_until(lambda: any(m['status'] == 'running' for m in store.list()), what='the run started')
        return next(m['id'] for m in store.list() if m['status'] == 'running')

    def _stage(self, page, rid, stage):
        self.server.store._reached(rid, stage)
        page.wait_for_selector(f'.m3dw .m3d[data-m3d-state="ready"][data-m3dw-stage="{stage}"]')

    def test_the_mill_runs_while_the_tool_computes(self):
        page = self._step('mill')
        rid = self._start(page)
        # the steps at once, the picture only after a moment; nothing beside it moves
        names = page.locator('.m3dw-steps li > span:last-child').all_inner_texts()
        self.assertEqual([n.split('\n')[0] for n in names], list(bpl_stage_names(self.server.store, rid)))
        self.assertEqual(page.locator('.m3d').count(), 0)
        back = page.locator('[data-back-input]').bounding_box()
        self._stage(page, rid, 'gap')
        self.assertEqual(page.locator('[data-back-input]').bounding_box(), back)
        self.assertEqual(page.get_attribute('.m3dw .m3d', 'data-m3d-playing'), 'yes')
        self.assertGreater(page.evaluate(PIXELS_JS), 0.05)
        for stage in ('gap', 'width', 'scores'):
            self._stage(page, rid, stage)
            places, line = bpl.MILL_STAGES[stage]
            d = page.evaluate("() => Object.assign({}, document.querySelector('.m3d').dataset)")
            self.assertEqual(d['m3dwPlaces'].split(), [p for p in places if p != 'off'])
            self.assertEqual(d['m3dPlace'], '' if places == ('off',) else places[0])
            self.assertEqual(page.inner_text('.m3dw-line'), line)
            self.assertEqual(page.get_attribute('.m3dw-steps [aria-current="step"]', 'data-stage'), stage)
            # nothing of a result: no band, no weak nozzle, no colour by a limit
            self.assertEqual((d.get('m3dBands', '0'), d.get('m3dNozzles', '')), ('0', ''))
            self.assertIn('No result yet', page.inner_text('.m3dw-note'))
            self.assertIn('The motion is only illustrative', page.inner_text('.m3dw .m3d-honest'))
        # turned off meanwhile: today's view, and on again
        page.click('#t3d')
        self.assertEqual(page.locator('.m3dw, canvas, .m3d').count(), 0)
        page.wait_for_selector('#elapsed')
        page.click('#t3d')
        self._stage(page, rid, 'scores')
        self.gate.release()
        page.wait_for_selector('#onmill .m3d[data-m3d-state="ready"]')
        self.assertEqual(page.locator('canvas').count(), page.locator('.m3d canvas, .ecchart canvas').count())
        self.assertEqual(page.locator('.m3d canvas').count(), 1)
        self.assert_clean()

    def test_waiting_view_unchanged_with_the_switch_off(self):
        """Every tag and class of the waiting view with the switch off, as before the package, also
        after the switch was on."""
        page = self.open_page(SIZE)
        self.goto(page)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress')
        rid = self._start(page)
        self._reach_wait(page, rid)
        clean = """() => { const c = document.getElementById('app').cloneNode(true);
          c.querySelectorAll('#elapsed,.waitbar,.wb-text').forEach(e => { e.textContent = ''; }); return c.innerHTML; }"""
        before = page.evaluate(clean)
        self.assertNotIn('m3d', before)
        self.assertTrue(before.startswith('<div class="wrap"><section class="card running"><div class="runhead">'), before[:120])
        self.assertEqual(page.locator('.running li[data-stage], .running ol, canvas').count(), 0)
        page.click('#t3d')
        page.wait_for_selector('.m3dw .m3d[data-m3d-state="ready"]')
        page.click('#t3d')
        self.assertEqual(page.evaluate(clean), before)
        self.assert_clean()

    def _reach_wait(self, page, rid):
        self.server.store._reached(rid, 'width')
        page.wait_for_function("() => parseInt(document.getElementById('elapsed').textContent, 10) >= 3")

    def test_ten_runs_one_picture(self):
        page = self.open_page(SIZE, init_script=COUNT_JS)
        self.goto(page)
        page.set_checked('#t3d', True)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress')
        for i in range(10):
            rid = self._start(page)
            if i == 0:
                made = page.evaluate('window.gl.size')      # the picture's own, and the check for WebGL
            if i in (0, 9):                            # two of them long enough for the picture
                self._stage(page, rid, 'width')
            self.gate.release()
            page.wait_for_selector('#onmill .m3d[data-m3d-state="ready"]')
            self.assertLessEqual(page.locator('.m3d canvas').count(), 1)
            self.assertLessEqual(page.evaluate('window.frames3d.size'), 2)
            page.click('#onmill [data-m3d-act="play"]')
            page.wait_for_timeout(120)
            self.assertEqual(page.evaluate('window.frames3d.size'), 0)
            page.click('#onmill [data-m3d-act="play"]')
            if i < 9:
                page.click('.rb-back')
                page.wait_for_selector('.progress')
        self.assertLessEqual(page.evaluate('window.gl.size'), max(made, 2))
        self.assert_clean()


def bpl_stage_names(store, rid):
    return [s['name'] for s in store.stage(store.get(rid))['list']]
