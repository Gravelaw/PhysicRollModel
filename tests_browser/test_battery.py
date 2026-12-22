"""Issue 95 (rank 9): "Surface for coating" (battery foil) and "After the mill: final anneal" (an
annealed product) on the set-up result, and their questions of step "What are you rolling?", shown
only where they apply."""
from physicroll import after_mill as am
from physicroll import band_diagnosis as bd
from physicroll import setup_check as sc

from tests_browser.base import BrowserCase, VIEWPORTS

EXAMPLE = 'example_setup_check'
SIZES = (('desktop', VIEWPORTS['desktop']), ('wide', {'width': 1920, 'height': 1080}))
COATING, ANNEAL = '[data-figs="coating"]', '[data-figs="anneal"]'
OUT = '[data-figs="output"]'
FOLD = 'details[data-more="setup_targets"]'
BATTERY_Q = ('corona_treated', 'days_to_coating')
ANNEAL_Q = ('oil_end_point', 'anneal_temperature', 'anneal_time')


class _WithAfterMill:
    """The gate engine; the two blocks of the committed result are formed again for the case that
    was sent, by the engine's own functions (no pass solved again)."""

    def __init__(self, gate):
        self.gate = gate

    def __call__(self, case, path=None):
        r = self.gate(case, path)
        c = bd.validate_case(case)
        ctx = sc._Ctx.__new__(sc._Ctx)
        ctx.case, ctx.product_id = c, c['material'].get('product')
        ctx.checked = [{'src': c['schedule'][-1]}]
        for key, form in (('surface_for_coating', am.coating_section),
                          ('final_anneal', am.anneal_section)):
            r['setup_check'].pop(key, None)
            b = form(ctx, c['setup_check'])
            if b is not None:
                r['setup_check'][key] = b
        return r

    def __getattr__(self, name):
        return getattr(self.gate, name)


class AfterTheMill(BrowserCase):
    engine_demo = 'setup-check-demo'

    @classmethod
    def start_server(cls, port=0):
        cls.gate = _WithAfterMill(cls.gate)
        super().start_server(port)

    def step_two(self, page):
        self.goto(page)
        page.click(f'[data-example="{EXAMPLE}"]')
        page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
        page.click(f'{FOLD} > summary')
        page.wait_for_selector('#f-in-handling_time', state='visible')

    def asked(self, page):
        return [q for q in BATTERY_Q + ANNEAL_Q
                if page.locator(f'[data-aftermill] [data-q="{q}"]').count()]

    def no_marks_and_fits(self, page, part):
        self.assertEqual(page.locator(f'{part} .mk, {part} .st, {part} svg').count(), 0)
        self.assertEqual(self.sideways_overflow(page), 0)
        self.assertTrue(page.eval_on_selector_all(
            f'{part}, {part} *', 'els => els.filter(e => e.offsetParent)'
            '.every(e => e.scrollWidth <= e.clientWidth + 1 || '
            'getComputedStyle(e).display === "inline")'))

    def shoot(self, page, selector, name, block='center'):
        page.locator(selector).first.evaluate(
            "(e, b) => e.scrollIntoView({block: b})", block)
        self.screenshot(page, f'i95-battery-{name}', full_page=False)

    def test_battery_foil(self):
        v = self.summary_of(self.ids['setup-check-demo'])['setup_view']['surface_for_coating']
        for name, vp in SIZES:
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.open_run(page, self.ids['setup-check-demo'])
                page.wait_for_selector(f'{OUT} + {COATING}')
                text = page.inner_text(f'{OUT} + {COATING}')
                self.assertIn(v['requirement'], text)
                self.assertIn(am.NO_PREDICTION, text)
                self.assertIn('Test pens of three makes read differently', text)
                self.assertIn('not a requirement', text)
                self.assertIn(v['roughness'], text)
                self.assertEqual(page.locator(f'{OUT} + {COATING} li[data-line]').count(),
                                 len(am.MOVERS))
                self.assertEqual(page.locator(ANNEAL).count(), 0)      # hard foil
                self.no_marks_and_fits(page, COATING)
                self.shoot(page, f'{OUT} + {COATING}', f'coating-{name}')

    def test_hidden_while_one_kind_of_limit_is_shown(self):
        page = self.open_page()
        self.open_run(page, self.ids['setup-check-demo'])
        page.wait_for_selector(COATING)
        page.evaluate("document.querySelectorAll('#setup-table .ttools').forEach("
                      "d => { d.open = true; })")
        page.locator('[data-tc="limits"][data-act="filter"][data-v="outside"]').first.click()
        page.wait_for_selector(COATING, state='detached')

    def test_phone(self):
        page = self.open_page('phone')
        self.open_run(page, self.ids['setup-check-demo'])
        page.wait_for_selector(COATING)
        self.no_marks_and_fits(page, COATING)
        page.click('#vtab-pass')
        page.wait_for_selector(f'.passbody {COATING}')
        self.assertEqual(self.sideways_overflow(page), 0)

    def test_the_battery_answers_reach_the_result(self):
        for name, vp in SIZES:
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.step_two(page)
                self.assertEqual(self.asked(page), list(BATTERY_Q))
                self.assertIn('Before coating', page.eval_on_selector_all(
                    f'{FOLD} .subhead', 'els => els.map(e => e.textContent)'))
                page.locator('[data-q="corona_treated"] label', has_text='No').first.click()
                page.fill('#f-in-days_to_coating', '0')
                page.press('#f-in-days_to_coating', 'Tab')
                self.expect_js(page, "document.querySelector('[data-view=\"setupline\"]')"
                                     ".textContent.includes('before coating')", 20000,
                               'the group\'s line names what follows')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.shoot(page, '[data-aftermill]', f'questions-coating-{name}')
                page.click('#runbtn')
                page.wait_for_selector(f'.result {OUT} + {COATING}')
                page.wait_for_load_state('networkidle')
                part = f'{OUT} + {COATING}'
                self.assertEqual(
                    page.eval_on_selector_all(f'{part} li[data-line]',
                                              'els => els.map(e => e.dataset.line)'),
                    ['additive', 'vacuum', 'carry_over'])
                self.assertIn('no corona treatment', page.inner_text(part))
                self.shoot(page, part, f'coating-answers-{name}')

    def test_an_annealed_product(self):
        for name, vp in SIZES:
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.step_two(page)
                page.select_option('#f-in-product', '"household_foil"')
                page.wait_for_selector('[data-aftermill]', state='attached')
                # the temper is still the starting point's, and household foil has the soft one only
                self.assertEqual(self.asked(page), list(ANNEAL_Q))
                page.fill('#f-in-temper', 'H19')
                page.press('#f-in-temper', 'Tab')
                self.expect_js(page, "!document.querySelector('[data-aftermill] [data-q]')", 20000,
                               'a hard temper asks nothing more')
                page.fill('#f-in-temper', 'O')
                page.press('#f-in-temper', 'Tab')
                self.expect_js(page, "document.querySelectorAll('[data-aftermill] [data-q]')"
                                     ".length === 3", 20000, 'temper O asks for the anneal')
                self.assertEqual(self.asked(page), list(ANNEAL_Q))
                for q, x in zip(ANNEAL_Q, ('260', '250', '12')):
                    page.fill(f'#f-in-{q}', x)
                page.press('#f-in-anneal_time', 'Tab')
                self.expect_js(page, "document.querySelector('[data-view=\"setupline\"]')"
                                     ".textContent.includes('the final anneal')", 20000,
                               'the group\'s line names the final anneal')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.shoot(page, '[data-aftermill]', f'questions-anneal-{name}')
                page.click('.nextbtn')
                page.wait_for_selector('.progress [data-step="mill"][aria-current="step"]')
                page.click('details[data-more="mill:Rolling oil"] > summary')
                page.fill('#f-in-strip_roughness', '0.25')      # a value of one's own is needed
                page.press('#f-in-strip_roughness', 'Tab')
                page.click('#runbtn')
                part = f'{OUT} + {ANNEAL}'
                page.wait_for_selector(f'.result {part}')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.locator(COATING).count(), 0)
                text = page.inner_text(part)
                for words in (am.ANNEAL_CAVEAT, 'at least 16 hours, at most 576 hours',
                              '250 °C is below the 260 °C', '12 hours is shorter than'):
                    self.assertIn(words, text)
                self.no_marks_and_fits(page, part)
                self.shoot(page, part, f'anneal-{name}')
