"""Issue 95 (rank 7): "Output and drive energy" on the set-up result and the head and tail length
outside the tolerance in "Along the coil", and the handling time of step "What are you rolling?"
through to the result."""
from physicroll import output_energy as oe

from tests_browser.base import BrowserCase, VIEWPORTS

EXAMPLE = 'example_along_coil'
WIDE = {'width': 1920, 'height': 1080}
SIZES = (('desktop', VIEWPORTS['desktop']), ('wide', WIDE))
OUT = '[data-figs="output"]'
HANDLING_HEAD = 'Output with handling (t/h)'


class _WithHandling:
    """The gate engine; the committed block is given the handling time of the case it was sent
    (the engine's own functions, no pass solved again)."""

    def __init__(self, gate):
        self.gate = gate

    def __call__(self, case, path=None):
        r = self.gate(case, path)
        t = (r['inputs']['setup_check'].get('handling') or {}).get('time_s')
        if t is not None:
            b = r['setup_check']['output_energy']
            b['handling_time_s'] = t
            for p in b['passes']:
                p['output_with_handling_t_per_h'] = oe.tonnes_per_hour(
                    p['mass_rolled_kg'], p['rolling_time_s'] + t)
            b['route'] = oe._route(b['passes'], b['coil']['mass_kg'], t)
        return r

    def __getattr__(self, name):
        return getattr(self.gate, name)


class OutputAndEnergy(BrowserCase):
    engine_demo = 'along-coil-demo'

    @classmethod
    def start_server(cls, port=0):
        cls.gate = _WithHandling(cls.gate)
        super().start_server(port)

    def rows(self, page, scope):
        return page.eval_on_selector_all(
            f'{scope} .figtab tbody tr',
            'els => els.map(e => Array.from(e.children).map(c => c.innerText.trim()))')

    def fits(self, page, scope):
        """The table is inside its card and no cell is cut; numbers are right-aligned."""
        self.assertEqual(self.sideways_overflow(page), 0)
        self.assertTrue(page.eval_on_selector_all(
            f'{scope} .actabw', 'els => els.every(e => e.scrollWidth <= e.clientWidth + 1)'))
        self.assertEqual(page.eval_on_selector_all(
            f'{scope} .figtab td, {scope} .figtab thead th.fg',
            'els => [...new Set(els.map(e => getComputedStyle(e).textAlign))]'), ['right'])

    def test_the_section_of_the_route_and_the_pass(self):
        v = self.summary_of(self.ids['along-coil-demo'])['setup_view']['output_energy']
        for name, vp in SIZES:
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.open_run(page, self.ids['along-coil-demo'])
                page.wait_for_selector(f'.bfoot + {OUT}')          # after the break indicators
                route = f'.bfoot + {OUT}'
                self.assertEqual(self.rows(page, route), [r['cells'] for r in v['rows']])
                self.assertEqual(page.inner_text(f'{route} .fkey'), v['drives_only'])
                self.assertNotIn(HANDLING_HEAD, page.inner_text(route))
                # computed figures: no mark or status of the limits
                self.assertEqual(page.locator(f'{OUT} .mk, {OUT} .st, {OUT} svg').count(), 0)
                self.fits(page, route)
                page.locator(route).evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i95-output-route-{name}', full_page=False)
                one = f'.passbody {OUT}'
                self.assertEqual(self.rows(page, one), [v['rows'][-2]['cells']])
                page.locator(one).evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i95-output-pass-{name}', full_page=False)

    def test_off_gauge_in_along_the_coil(self):
        g = self.summary_of(self.ids['along-coil-demo'])['along_coil_view']['off_gauge']
        for name, vp in SIZES:
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.open_run(page, self.ids['along-coil-demo'])
                part = '#along-coil [data-figs="off-gauge"]'
                page.wait_for_selector(part)
                self.assertEqual(self.rows(page, part),
                                 [r['cells'] for r in g['passes'][0]['rows']])
                self.assertIn('if the control did not correct it', page.inner_text(part))
                self.assertEqual(page.locator(f'{part} .mk, {part} .st, {part} svg').count(), 0)
                self.fits(page, part)
                page.locator(part).evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i95-output-off-gauge-{name}', full_page=False)

    def test_hidden_while_one_kind_of_limit_is_shown(self):
        page = self.open_page()
        self.open_run(page, self.ids['along-coil-demo'])
        page.wait_for_selector(OUT)
        page.evaluate("document.querySelectorAll('#setup-table .ttools').forEach("
                      "d => { d.open = true; })")
        page.locator('[data-tc="limits"][data-act="filter"][data-v="outside"]').first.click()
        page.wait_for_selector(OUT, state='detached')

    def test_phone(self):
        page = self.open_page('phone')
        self.open_run(page, self.ids['along-coil-demo'])
        page.wait_for_selector(OUT)
        self.assertEqual(self.sideways_overflow(page), 0)
        page.locator(OUT).first.evaluate("e => e.scrollIntoView({block: 'start'})")
        self.screenshot(page, 'i95-output-phone', full_page=False)
        page.click('#vtab-pass')
        page.wait_for_selector(f'.passbody {OUT}')
        self.assertEqual(self.sideways_overflow(page), 0)

    def test_the_handling_time_reaches_the_result(self):
        for name, vp in SIZES:
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.goto(page)
                page.click(f'[data-example="{EXAMPLE}"]')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('details[data-more="setup_targets"] > summary')
                page.wait_for_selector('#f-in-handling_time', state='visible')
                self.assertIn('Between two coils', page.eval_on_selector_all(
                    'details[data-more="setup_targets"] .subhead',
                    'els => els.map(e => e.textContent)'))
                page.fill('#f-in-handling_time', '15')
                page.press('#f-in-handling_time', 'Tab')
                self.expect_js(page, "document.querySelector('[data-view=\"setupline\"]')"
                                     ".textContent.includes('the handling time')", 20000,
                               'the group\'s line names the handling time')
                page.locator('#f-in-handling_time').evaluate(
                    "e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i95-output-question-{name}', full_page=False)
                page.click('#runbtn')
                page.wait_for_selector(f'.result .bfoot + {OUT}')
                page.wait_for_load_state('networkidle')
                route = f'.bfoot + {OUT}'
                heads = page.eval_on_selector_all(f'{route} thead th',
                                                  'els => els.map(e => e.innerText)')
                i = heads.index(HANDLING_HEAD)
                got = [r[i] for r in self.rows(page, route)]
                self.assertEqual(got, ['5.72', '4.9', '3.89', '3.05', '1.67', '0.64'])
                self.fits(page, route)
                page.locator(route).evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'i95-output-route-handling-{name}', full_page=False)
