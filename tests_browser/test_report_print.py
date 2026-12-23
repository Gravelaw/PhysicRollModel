"""Issue 88, family 8: "Print a one-page summary" is one A4 page for every type of result.

Each worked example and one run per rule-based kind is opened on the page, the button is pressed and
what the browser would print is measured as an A4 PDF, in the machine's font and in the two fonts
an office computer is likely to fall back to."""
import json
import os
from pathlib import Path
import re
import unittest

from physicroll import report_front as front
from physicroll.band_report import render_band_report

from tests_browser import fixtures
from tests_browser.base import BrowserCase

# in place of the print dialog: how often it was asked for
COUNT = '() => { window.printed = 0; window.print = () => { window.printed += 1; }; }'
FONTS = ('', 'DejaVu Sans', 'Liberation Sans')


def pdf_pages(data):
    return len(re.findall(rb'/Type\s*/Page\b(?!s)', data))


class OnePageSummary(BrowserCase):
    @classmethod
    def prepare_runs(cls, root, ids):
        cls.faults = fixtures.add_fault_runs(root)
        ids.update(cls.faults)

    def printed(self, page):
        # the page's policy refuses evaluated strings, so ``wait_for_function`` cannot be used
        for _ in range(100):
            if page.evaluate('window.printed'):
                break
            page.wait_for_timeout(50)
        self.assertEqual(page.evaluate('window.printed'), 1)

    def test_it_is_one_a4_page_of_every_result(self):
        page = self.open_page()
        for name in [*fixtures.DEMOS, *self.faults]:
            self.open_run(page, self.ids[name])
            for font in FONTS:
                with self.subTest(name=name, font=font or 'system'):
                    page.evaluate(COUNT)
                    page.click('[data-print]')
                    self.printed(page)
                    self.assertEqual(page.locator('.onepage h1').count(), 1)
                    page.evaluate("""f => { let s = document.getElementById('tfont');
                        if (!s) { s = document.createElement('style'); s.id = 'tfont';
                                  document.head.appendChild(s); }
                        s.textContent = f ? `*{font-family:"${f}"!important}` : ''; }""", font)
                    data = page.pdf(format='A4', print_background=True)
                    self.assertEqual(pdf_pages(data), 1)
                    self.keep(name, font, data)
                    # the page is as it was once the print is done (the browser's own event)
                    self.assertEqual(page.locator('.onepage').count(), 0)
            page.evaluate("document.getElementById('tfont').textContent = ''")

    def keep(self, name, font, data):
        out = os.environ.get('BAND_BROWSER_OUT')
        if out and not font:
            (Path(out) / f'one-page-{name}.pdf').write_bytes(data)

    def test_an_old_report_prints_the_page_as_it_is(self):
        page = self.open_page()
        self.open_run(page, self.ids['bearing-order-demo'])
        page.route('**/report.html', lambda r: r.fulfill(
            content_type='text/html', body='<html><body><h1>Old</h1></body></html>'))
        page.evaluate(COUNT)
        page.click('[data-print]')
        self.printed(page)
        self.assertEqual(page.locator('.onepage').count(), 0)

    def test_the_report_of_a_run_has_its_date_and_version(self):
        page = self.open_page()
        meta = json.loads((self.root / self.ids['holes'] / 'meta.json').read_text('utf-8'))
        page.set_content((self.root / self.ids['holes'] / 'report.html').read_text('utf-8'))
        text = page.inner_text('.repfront')
        self.assertIn(front.run_date(meta['created']), text)
        self.assertIn(meta['engine']['package'].replace('source checkout', 'a source checkout'),
                      text)
        self.assertNotIn(front.NO_DATE, text)
        self.assertNotIn('synthetic', text)

    def test_a_set_up_report_has_at_most_six_pages_before_its_appendices(self):
        page = self.open_page()
        for name in (n for n, (_, way) in fixtures.DEMOS.items() if way == 'setup'):
            html = render_band_report(fixtures.committed(name))
            for font in FONTS:
                with self.subTest(name=name, font=font or 'system'):
                    page.set_content(html.replace(
                        '</head>', '<style>.appendices{display:none!important}'
                        + (f'*{{font-family:"{font}"!important}}' if font else '')
                        + '</style></head>'))
                    self.assertLessEqual(
                        pdf_pages(page.pdf(format='A4', print_background=True)), 6)
