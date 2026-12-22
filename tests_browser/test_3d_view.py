"""Issue 97: the 3D view (a prototype), at the laptop size of the guide images (1366 x 900).

Off by default: no canvas, no request for the 3D library, and turning it on and off again leaves
step 3 and the cause result as they were (the same DOM, the charts' own drawing aside). On: step
3 "Your mill" shows the mill drawn (a canvas with pixels that are not all the background); a
place selected opens its question groups in the form and lists them; the cause result has the
card "On the mill" right after the headline, the best-fitting cause's place highlighted, the
bands on the strip, and selecting another cause moves the highlight; Pause stops the motion and
reduced motion starts without it. Without WebGL the toggle says one sentence and nothing else
changes. The state is read from the panel's data attributes, never from pixels (apart from the
one "not blank" check). Headless Chromium draws WebGL in software (SwiftShader); no flag needed.
"""
from tests_browser.base import BrowserCase

SIZE = {'width': 1366, 'height': 900}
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
