"""Issue 95 (rank 2): "What kind of fault is it?" in the browser, holes and edge faults.

From the front page into "Find causes" (the typical mill): step 1 starts with one line of three
choices; picking "Holes" hides the band questions (the pictures, the strip drawing) and shows the
questions of holes; three answers, a run (the real engine: a hole or edge case runs no band
screening, only the published rules), and the result: the headline names the one cause that fits
best, the shortlist is rows (no score bars) with their standing, the answers for and against and
the check, "What to check next" lists the checks of the causes still open or fitting, no source
id on the page, trust Low. The same for "Edge faults". Choosing "Bands" again brings the band
questions back. No sideways scrolling at 1366 x 900 (the laptop view, the one reviewed).
Screenshots ``i95-kinds-*``.
"""
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from tests_browser.base import BrowserCase

VP = 'desktop'
KIND = 'input[data-chip="fault_kind"][data-v=\'{}\']'
CHIP = 'input[data-chip="{}"][data-v=\'{}\']'
TOP = "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }"


class FaultKinds(BrowserCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose      # the rules run in milliseconds

    def _step1(self):
        page = self.open_page(VP)
        self.goto(page)
        page.click('[data-way="causes"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        page.wait_for_selector('#f-q-fault_kind')
        self.assertEqual(page.locator('#f-q-fault_kind label.chip').all_inner_texts(),
                         [lab for _, lab in bf.KINDS])
        self.assertTrue(page.locator(KIND.format('null')).is_checked())      # bands
        self.assertEqual(page.locator('.picks').count(), 1)
        return page

    def _pick(self, page, kind):
        page.check(KIND.format(f'"{kind}"'))
        page.wait_for_selector(f'{KIND.format(chr(34) + kind + chr(34))}:checked')
        page.wait_for_load_state('networkidle')
        self.assertEqual(page.locator('.picks').count(), 0, 'band pictures hidden')
        self.assertEqual(page.locator('[data-q="band_positions"]').count(), 0)
        self.assertEqual(page.locator('[data-q="orientation"]').count(), 0)

    def _answer(self, page, qid, value):
        page.check(CHIP.format(qid, value))
        page.wait_for_load_state('networkidle')

    def _run(self, page):
        page.click('#runbtn')
        page.wait_for_selector('.result.faultres #shortlist')
        page.wait_for_load_state('networkidle')
        return page.url.split('run=')[1].split('&')[0]

    def _check_result(self, page, rid, best):
        s = self.summary_of(rid)
        rows = s['fault_view']['rows']
        self.assertEqual(s['fault_view']['best_id'], best)
        head = page.inner_text('.result .headline .text')
        self.assertEqual(head, f'What you entered fits best with: {bf.RULE_BY_ID[best].name}.')
        self.assertIn('not a model and not a finding', page.inner_text('.result .headline'))
        self.assertIn('Trust level: Low', page.inner_text('.result .headline'))
        card = page.locator('.result #shortlist')
        items = card.locator('li[data-fault]')
        self.assertEqual(items.count(), len(rows))
        self.assertEqual(card.locator('.fill, .bar').count(), 0, 'no score bars')
        for i, r in enumerate(rows):
            li = items.nth(i)
            self.assertEqual(li.get_attribute('data-fault'), r['id'])
            self.assertEqual(li.get_attribute('data-standing'), r['standing'])
            text = li.inner_text()
            for part in [r['name'], r['standing_words'], r['check'], 'published source']:
                self.assertIn(part, text)
            for x in r['speaks_for'] + r['speaks_against']:
                self.assertIn(x, text)
        page_text = page.inner_text('#app')
        for r in bf.rules_of(s['fault_kind']):
            for sid, _ in r.sources:
                self.assertNotIn(sid, page_text)
        checks = page.inner_text('.result #checknext')
        for r in rows:
            self.assertEqual(checks.count(r['check']), 0 if r['standing'] == 'does_not_fit'
                             else 1, r['check'])
        for absent in ('#where', '.stripcard', '#sec-coil'):
            self.assertEqual(page.locator(absent).count(), 0, absent)
        self.assertEqual(self.sideways_overflow(page), 0)

    def test_holes(self):
        page = self._step1()
        self.screenshot(page, 'i95-kinds-step1-bands', full_page=False)
        self._pick(page, 'holes')
        for qid in ('pitch_observations', 'gone_after_wr_change', 'worse_at_thinner_gauge',
                    'particle_at_hole', 'holes_larger'):
            self.assertEqual(page.locator(f'#f-q-{qid}').count(), 1, qid)
        self.assertEqual(page.locator('#f-q-holes_both_sheets').count(), 0)   # not doubled
        self.assertEqual(page.inner_text('#f-q-gone_after_wr_change label.w'),
                         'Did the holes disappear after a work-roll change?')
        self._answer(page, 'particle_at_hole', 'true')
        self._answer(page, 'holes_larger', 'false')
        self._answer(page, 'gone_after_wr_change', 'false')
        self.assertIn('questions about holes still unknown', page.inner_text('#side'))
        self.assertEqual(page.locator('#app .q.bad').count(), 0)
        self.assertEqual(self.sideways_overflow(page), 0)
        page.locator('#f-q-fault_kind').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-step1-holes', full_page=False)
        rid = self._run(page)
        self._check_result(page, rid, 'inclusion')
        self.screenshot(page, 'i95-kinds-result-holes', full_page=False)
        page.locator('.result #shortlist').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-result-holes-rows', full_page=False)
        page.locator('.result #checknext').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-result-holes-checks', full_page=False)
        self.screenshot(page, 'i95-kinds-result-holes-full', full_page=True)
        # the runs drawer names the kind; "Change the answers" keeps it, and bands brings the
        # band questions back
        page.click('[data-drawer="1"]')
        page.wait_for_selector('#drawer [data-open-run]')
        self.assertIn('holes ·', page.inner_text('#drawer'))
        page.click('#drawer [data-drawer="0"]')
        page.click('.resbar [data-back-input="1"]')
        page.wait_for_selector('#f-q-particle_at_hole')
        self.assertTrue(page.locator(CHIP.format('particle_at_hole', 'true')).is_checked())
        if page.locator('.progress [data-step="see"][aria-current="step"]').count() == 0:
            page.click('.progress [data-step="see"]')
        page.check(KIND.format('null'))
        page.wait_for_selector('.picks')
        self.assertEqual(page.locator('#f-q-particle_at_hole').count(), 0)

    def test_edge_faults(self):
        page = self._step1()
        self._pick(page, 'edge')
        for qid in ('edge_fault_type', 'edge_sides', 'edge_trimmed', 'only_after_release'):
            self.assertEqual(page.locator(f'#f-q-{qid}').count(), 1, qid)
        self.assertEqual(page.locator('#f-q-burr_same_face').count(), 0)     # burr not chosen
        self._answer(page, 'edge_fault_type', '"burr"')
        page.wait_for_selector('#f-q-burr_same_face')
        self._answer(page, 'burr_same_face', 'true')
        self._answer(page, 'edge_sides', '"one"')
        self.assertEqual(self.sideways_overflow(page), 0)
        page.locator('#f-q-fault_kind').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-step1-edge', full_page=False)
        rid = self._run(page)
        self._check_result(page, rid, 'burr_knife')
        self.screenshot(page, 'i95-kinds-result-edge', full_page=False)
        page.locator('.result #shortlist').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-result-edge-rows', full_page=False)
        self.screenshot(page, 'i95-kinds-result-edge-full', full_page=True)


if __name__ == '__main__':
    unittest.main()
