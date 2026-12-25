"""Issue 88, family 11: a refusal, the waiting screen and "Previous runs" as they are drawn.

A refusal stands on the page as the server wrote it: what is wrong with the value and the limit in
the unit of the field, then what to do. The budgets of every refusal are in
``tests/test_band_app_issue88_refusals.py``; here the page is read. Laptop view only."""
import json
import re
import unittest

from tests_browser.base import BrowserCase
from tests_browser import fixtures

CODE = re.compile(r'\b(?:verdict|rejected)\b|\b[a-z]+_[a-z_]+\b|—|→')


def count(text):
    """Words; the dot between the parts of a line is not one."""
    return len([w for w in text.split() if w != '·'])


class Refusals(BrowserCase):

    def _step(self, page, name):
        page.click('.nextbtn')
        page.wait_for_selector(f'.progress [data-step="{name}"][aria-current="step"]')
        page.wait_for_load_state('networkidle')

    def _type(self, page, qid, value):
        """Type a value; what the server answered to the check it starts."""
        def mine(r):                             # not the answer to an earlier check
            return r.url.endswith('/api/case/check') and \
                r.request.post_data_json['answers']['values'].get(qid) == float(value)
        with page.expect_response(mine) as got:
            page.fill(f'#f-in-{qid}', value)
            page.locator(f'#f-in-{qid}').blur()
        page.wait_for_load_state('networkidle')
        return got.value.json()

    def _told(self, page, qid, value, want):
        said = self._type(page, qid, value)['error']
        self.assertEqual((said['question'], said['text']), (qid, want))
        self.expect_js(page, "() => { const e = document.querySelector('#f-q-" + qid + " .err');"
                       " return !!e && e.textContent.indexOf(" + json.dumps(want) + ") >= 0; }",
                       20_000, 'the refusal under its question, as the server wrote it')
        self.assertEqual(self.sideways_overflow(page), 0)
        page.locator(f'#f-q-{qid} .err').evaluate("e => e.scrollIntoView({block: 'center'})")
        self.screenshot(page, f'i88-refusal-{qid}', full_page=False)

    def test_the_two_stiffnesses_of_the_stand(self):
        """The mill modulus of the whole stand: refused beside a contact stiffness it does not fit,
        else the housing stiffness that follows is said; giving one sets the other back."""
        self.allow_refusal(400, r'^/api/case/check$')
        page = self.open_page()
        self.goto(page)
        page.click('[data-example="example_battery_foil"]')
        page.wait_for_selector('.progress')
        self._step(page, 'rolling')
        self._step(page, 'mill')
        self.assertEqual(page.input_value('#f-in-stretch_modulus'), '2308')
        self._told(page, 'stretch_modulus', '12000', 'Mill modulus of the whole stand: 12000 kN/mm '
                   'is too high beside the work-roll to backup-roll contact stiffness of 20000 kN/mm '
                   '(the starting point\'s value). Enter less than 10000 kN/mm, or enter your own '
                   'contact stiffness.')
        self._type(page, 'stretch_modulus', '2500')
        if not page.locator('#f-in-mill_modulus').is_visible():
            page.click('details[data-more="mill:Rolls and stand"] > summary')
        page.wait_for_selector('#f-in-mill_modulus')

        def line(qid, text):
            self.expect_js(page, "() => document.querySelector('#f-q-" + qid + "').innerText"
                           ".indexOf(" + json.dumps(text) + ") >= 0", 20_000, text)
        line('mill_modulus', 'Used: 6667 kN/mm, worked out from the mill modulus you entered.')
        page.locator('#f-q-mill_modulus').evaluate("e => e.scrollIntoView({block: 'center'})")
        self.screenshot(page, 'stand-stiffnesses', full_page=False)
        self._type(page, 'mill_modulus', '7000')
        self.assertEqual(page.input_value('#f-in-stretch_modulus'), '2308')
        line('stretch_modulus', 'Used: 2593 kN/mm, worked out from the housing stiffness you '
                                'entered.')
        self.assertNotIn('worked out', page.inner_text('#f-q-mill_modulus'))
        self.assertEqual(page.locator('#app .q.bad').count(), 0)
        self.assertEqual(self.sideways_overflow(page), 0)

    def test_a_refusal_stands_under_its_question_as_written(self):
        self.allow_refusal(400, r'^/api/case/check$')
        page = self.open_page()
        self.goto(page)
        page.click('[data-example="example_battery_foil"]')
        page.wait_for_selector('.progress')
        self._step(page, 'rolling')
        entry = page.input_value('#f-in-entry_gauge')
        self._told(page, 'exit_gauge', '90', 'Exit gauge of the pass where the bands show: 90 µm '
                      f'is not below the entry gauge ({entry} µm). Check both.')
        # the panel beside the form names the same question
        self.assertIn('One answer needs a look: Exit gauge of the pass where the bands show',
                      page.inner_text('#side'))
        self.assertNotIn('error', self._type(page, 'exit_gauge', '18'))
        self._told(page, 'exit_speed', '9000', 'Exit speed: 9000 m/min is faster than any mill '
                      'runs. Check the unit, then enter 0.1 to 5000 m/min.')
        self.assertNotIn('error', self._type(page, 'exit_speed', '300'))
        self.assertEqual(page.locator('#app .q.bad').count(), 0)

    def test_the_waiting_screen(self):
        page = self.open_page()
        self.goto(page)
        page.click('[data-example="example_battery_foil"]')
        page.wait_for_selector('.progress')
        self._step(page, 'rolling')
        self._step(page, 'mill')
        self.gate.hold()
        try:
            page.click('#runbtn')
            page.wait_for_selector('#elapsed')
            page.wait_for_function("() => document.querySelector('#wb-text').textContent !== ''")
            self.assertRegex(page.inner_text('#wb-text'),
                             r'no estimate yet|on the last run of this kind')
            said = page.locator('.running p:visible, .running h2').all_inner_texts()
            self.assertGreaterEqual(len(said), 4)
            for text in said:
                self.assertIsNone(CODE.search(text), text)
                for s in re.split(r'(?<=[.!?]) ', text):
                    self.assertLessEqual(count(s), 20, s)
            self.screenshot(page, 'i88-waiting', full_page=False)
        finally:
            self.gate.release()
            self.wait_idle_store()
        page.wait_for_selector('.result')
        page.wait_for_load_state('networkidle')

    def test_a_line_of_previous_runs(self):
        """Every fixture run, the eleven examples among them: what was run, when, the result."""
        page = self.open_page()
        self.goto(page)
        page.click('[data-drawer="1"]')
        page.wait_for_selector('#drawer .runitem')
        lines = page.locator('#drawer .runitem > .small').all_inner_texts()
        self.assertGreaterEqual(len(lines), len(fixtures.DEMOS))
        for line in lines:
            with self.subTest(line=line):
                first = line.split('\n')[0]
                self.assertLessEqual(count(first), 18)
                self.assertIsNone(CODE.search(first))
                self.assertRegex(first, r'^(Set-up check|Cause of )')
                self.assertEqual(first.count(' · '), 2)
        self.screenshot(page, 'i88-previous-runs', full_page=False)


if __name__ == '__main__':
    unittest.main()
