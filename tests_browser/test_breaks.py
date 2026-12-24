"""Issue 95 (rank 5): "Strip break indicators" on the set-up result, in the whole-route table and
under each pass, and the stock questions of step "What are you rolling?" through to the result."""
from physicroll import break_indicators as brk

from tests_browser.base import BrowserCase, VIEWPORTS

EXAMPLE = 'example_along_coil'
WIDE = {'width': 1920, 'height': 1080}
STOCK = {'stock_flatness': '12', 'stock_crown': '1.5', 'stock_trim': '10',
         'stock_trim_thickness': '0.4'}


class _WithStock:
    """The gate engine; the committed block is given the stock of the case it was sent (the
    engine's own functions, no pass solved again)."""

    def __init__(self, gate):
        self.gate = gate

    def __call__(self, case, path=None):
        r = self.gate(case, path)
        s = r['inputs']['setup_check']
        b = r['setup_check']['break_indicators']
        b['stock'] = brk._stock_block(s)
        if (s.get('stock') or {}).get('trim_thickness_m') is not None:
            by = {x['label']: x for x in r['inputs']['schedule']}
            for p in b['passes']:
                p['rows'].append(brk._trim({'src': by[p['label']]}, s['stock']))
        return r

    def __getattr__(self, name):
        return getattr(self.gate, name)


class BreakIndicators(BrowserCase):
    engine_demo = 'along-coil-demo'

    @classmethod
    def start_server(cls, port=0):
        cls.gate = _WithStock(cls.gate)
        super().start_server(port)

    def test_the_section_in_both_views(self):
        v = self.summary_of(self.ids['along-coil-demo'])['setup_view']
        b = v['break_indicators']
        for name, vp in (('desktop', 'desktop'), ('wide', WIDE)):
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.open_run(page, self.ids['along-coil-demo'])
                page.wait_for_selector('.rmat tr.bh')
                # the last group of the whole-route table: after every limit row
                order = page.eval_on_selector_all(
                    '.rmat tbody tr', 'els => els.map(e => e.dataset.row ? "l" : '
                    'e.dataset.brow ? "b" : "")')
                self.assertGreater(order.index('b'), len(order) - 1 - order[::-1].index('l'))
                self.assertEqual(page.locator('.rmat tr[data-brow]').count(), len(b['checks']))
                self.assertEqual(page.inner_text('.rmat tr.bnote td'), b['statement'])
                cells = page.eval_on_selector_all(
                    '.rmat tr[data-brow="ramp_tension_share"] .bcell',
                    'els => els.map(e => [e.innerText.trim(), '
                    'e.querySelectorAll(".lvl .on").length])')
                self.assertEqual(cells[-1], ['24 to 42.1 %', 3])
                self.assertEqual(cells[0], ['not assessed', 0])
                # no mark of the limits in the section, and no count of it in a pass's head
                self.assertEqual(page.locator('.rmat tr[data-brow] .mk, .breaks .mk, '
                                              '.breaks .st, .bfoot .mk').count(), 0)
                self.assertIn(b['source_line'], page.inner_text('.bfoot'))
                self.assertIn(b['stock']['sentence'], page.inner_text('.bfoot'))
                # its tooltip: the sentence and the strength it is compared with
                cell = page.locator('.rmat tr[data-brow="exit_tension_share"] .bcell').last
                cell.evaluate("e => e.scrollIntoView({block: 'center'})")
                cell.focus()
                page.wait_for_selector('.tip', state='visible')
                tip = page.inner_text('.tip')
                self.assertIn('23.3 % of the strip\'s flow stress', tip)
                self.assertIn('Compared with 180 MPa', tip)
                page.keyboard.press('Escape')
                page.locator('.rmat tr.bh').evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'breaks-route-{name}', full_page=False)
                # pass by pass: after the pass's other rows, its own list
                part = page.locator('.passbody .breaks')
                self.assertEqual(part.count(), 1)
                self.assertEqual(part.locator('.blist > li').count(), len(b['passes'][-1]['rows']))
                part.evaluate("e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'breaks-pass-{name}', full_page=False)
                self.assertEqual(self.sideways_overflow(page), 0)

    def test_hidden_while_one_kind_of_limit_is_shown(self):
        page = self.open_page()
        self.open_run(page, self.ids['along-coil-demo'])
        page.wait_for_selector('.rmat tr.bh')
        page.evaluate("document.querySelectorAll('#setup-table .ttools').forEach("
                      "d => { d.open = true; })")
        page.locator('[data-tc="limits"][data-act="filter"][data-v="outside"]').first.click()
        page.wait_for_selector('.rmat tr.bh', state='detached')
        self.assertEqual(page.locator('.breaks').count(), 0)

    def test_phone(self):
        page = self.open_page('phone')
        self.open_run(page, self.ids['along-coil-demo'])
        page.wait_for_selector('.breaks .bcells')
        self.assertEqual(self.sideways_overflow(page), 0)
        page.click('#vtab-pass')
        page.wait_for_selector('.passbody .breaks .blist')
        self.assertEqual(self.sideways_overflow(page), 0)

    def test_the_stock_answers_reach_the_result(self):
        for name, vp in (('desktop', VIEWPORTS['desktop']), ('wide', WIDE)):
            with self.subTest(viewport=name):
                page = self.open_page(vp)
                self.goto(page)
                page.click(f'[data-example="{EXAMPLE}"]')
                page.wait_for_selector('.progress [data-step="rolling"][aria-current="step"]')
                page.click('details[data-more="setup_targets"] > summary')
                page.wait_for_selector('#f-in-stock_crown', state='visible')
                self.assertIn('The stock and its edge trim', page.eval_on_selector_all(
                    'details[data-more="setup_targets"] .subhead',
                    'els => els.map(e => e.textContent)'))
                for q, val in STOCK.items():
                    page.fill(f'#f-in-{q}', val)
                    page.press(f'#f-in-{q}', 'Tab')
                self.expect_js(page, "document.querySelector('[data-view=\"setupline\"]')"
                                     ".textContent.includes('the stock')", 20000,
                               'the group\'s line names the stock')
                page.locator('#f-in-stock_crown').evaluate(
                    "e => e.scrollIntoView({block: 'center'})")
                self.screenshot(page, f'breaks-stock-questions-{name}', full_page=False)
                page.click('#runbtn')
                page.wait_for_selector('.result .bfoot .bstock')
                page.wait_for_load_state('networkidle')
                lines = page.eval_on_selector_all('.bfoot li[data-stock]',
                                                  'els => els.map(e => e.innerText)')
                self.assertEqual(len(lines), 3)
                self.assertIn('within the producers\' 15 I-units', lines[0])
                self.assertIn('more than the producers\' 1 % of the thickness', lines[1])
                self.assertIn('no threshold is published', lines[2])
                self.assertEqual(page.locator('.rmat tr[data-brow="trim_reduction"]').count(), 1)
                page.locator('.bfoot').evaluate("e => e.scrollIntoView({block: 'end'})")
                self.screenshot(page, f'breaks-stock-result-{name}', full_page=False)
