"""P4: connection and runs (SPEC28 package 4), beyond the pinned defects K1 to K6.

The page while the app does not answer (a run going, the front screen) and after it is back;
deleting a run from "Previous runs" and from its result, the question asked on the page first,
the rules (no delete while a run waits or runs; a run made from a deleted one; a deleted run
still open in another tab); the run list capped at 100 with the total; a request that ran into
its time limit; the set-up path's first step before and after a product is chosen. Screenshots
``p4-*`` at both sizes.
"""
import json
import re
import shutil
import unittest

from physicroll import band_plain as bpl
from tests_browser.base import BrowserCase, VIEWPORTS

EXAMPLE = 'example_battery_foil'
NEW_TARGETS = ('#drawer [data-del-ask]', '.delask button', '#delslot button', '[data-runs-retry]',
               '#connbar button', '[data-reload]')
TARGET_SIZES_JS = """(sel) => Array.from(document.querySelectorAll(sel))
  .filter(e => e.getClientRects().length)
  .map(e => { const r = e.getBoundingClientRect();
              return {h: Math.round(r.height), w: Math.round(r.width),
                      primary: e.classList.contains('primary') || e.classList.contains('danger'),
                      text: e.textContent.trim().slice(0, 30)}; })"""


def _load_example(test, page, example=EXAMPLE):
    test.goto(page)
    page.click(f'[data-example="{example}"]')
    page.wait_for_selector('.progress')
    page.wait_for_load_state('networkidle')


class ConnectionView(BrowserCase):
    """4.1, 4.2, 4.6: the page while the app does not answer, and after it is back."""
    engine_demo = 'battery-foil-demo'

    def restart(self, make_interrupted=None):
        port = self.port
        type(self).stop_server()
        if make_interrupted:              # a hard stop: the run is left "running" on disk
            path = self.root / make_interrupted / 'meta.json'
            meta = json.loads(path.read_text(encoding='utf-8'))
            meta.update(status='running', elapsed_s=None)
            for k in ('finished', 'summary_error', 'report_available', 'headline'):
                meta.pop(k, None)
            path.write_text(json.dumps(meta), encoding='utf-8')
        type(self).start_server(port)

    def tearDown(self):
        if self.server is None:
            type(self).start_server(self.port)
        super().tearDown()

    def test_p4_waiting_view_and_mark_while_the_app_does_not_answer(self):
        self.allow_failed_requests = True            # the app is stopped on purpose
        self.allow_refusal(403, r'^/api/')           # the restarted app refuses the old token once
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                _load_example(self, page)
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                self.wait_until(self.gate.entered.is_set, what='the run to start')
                run_id = next(m['id'] for m in self.runs_in_store() if m['status'] == 'running')
                type(self).stop_server()
                self.expect_js(page, "!document.getElementById('run-conn').hidden", 10_000,
                               'the line of the waiting view')
                self.assertIsNotNone(page.query_selector('#elapsed'))
                self.assertIsNone(page.query_selector('#app .errorbox'))
                self.assertEqual(page.inner_text('#run-conn'), 'The app does not answer. Trying '
                                 'again… If you closed the app, start it again.')
                self.assertTrue(page.locator('#connbar').is_hidden())   # said once, in the view
                self.assertEqual(page.inner_text('.topbar .runmark'), 'not answering')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p4-down-running-{vp}', full_page=False)
                # the app is started again after a hard stop: the page reloads itself once and
                # shows the run as interrupted
                self.restart(make_interrupted=run_id)
                self.expect_js(page, "/This run was interrupted/.test(document.body.innerText)",
                               40_000, 'the interrupted view after the restart')
                page.wait_for_load_state('networkidle')
                self.assertTrue(page.locator('#connbar').is_hidden())
                self.assertIn(f'run={run_id}', page.url)
                self.screenshot(page, f'p4-back-interrupted-{vp}', full_page=False)

    def test_p4_front_screen_while_the_app_does_not_answer_and_back(self):
        self.allow_failed_requests = True            # the app is stopped on purpose
        self.allow_refusal(403, r'^/api/')           # the restarted app refuses the old token once
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                self.gate.hold()
                page = self.open_page(vp)
                _load_example(self, page)
                page.click('#runbtn')
                page.wait_for_selector('#elapsed')
                self.wait_until(self.gate.entered.is_set, what='the run to start')
                page.evaluate('window.__stale = true')     # gone once the page has reloaded
                page.click('[data-new="1"]')
                page.wait_for_selector('[data-way]')
                self.expect_js(page, "/running, \\d+ s/.test(document.querySelector("
                                     "'.topbar .runmark').textContent)", 10_000, 'the mark')
                type(self).stop_server()
                self.expect_js(page, "!document.getElementById('connbar').hidden", 10_000,
                               'the bar')
                self.assertEqual(page.inner_text('.topbar .runmark'), 'not answering')
                self.assertEqual(page.locator('#app [data-way]').count(), 2)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p4-down-front-{vp}', full_page=False)
                type(self).start_server(self.port)
                # the restarted app: the page reloads itself once and carries on
                self.expect_js(page, """() => { const b = document.getElementById('connbar');
                    return !!b && b.hidden && !!document.querySelector('#app [data-way]')
                      && !window.__stale; }""", 40_000, 'the front screen after the restart')
                page.wait_for_load_state('networkidle')
                self.screenshot(page, f'p4-back-front-{vp}', full_page=False)

    def test_p4_a_start_without_answer_is_sent_again_with_its_id(self):
        """4.3 with 4.6: a start the app holds past its time limit is sent again with the same
        request id; the app starts one run."""
        self.allow_failed_requests = True            # the held start is given up by the page
        before = {m['id'] for m in self.runs_in_store()}
        self.gate.hold()
        page = self.open_page()
        _load_example(self, page)
        ids = []
        page.on('request', lambda r: r.method == 'POST' and r.url.endswith('/api/runs')
                and ids.append(json.loads(r.post_data)['request_id']))
        hold = self.hold_route(r'^/api/runs$')
        page.click('#runbtn')
        self.expect_js(page, "/does not answer/.test(document.getElementById('runmsg')"
                             ".textContent)", 30_000, 'the run bar line')
        self.assertTrue(page.locator('#runbtn').is_disabled())
        hold.set()
        page.wait_for_selector('#elapsed', timeout=40_000)
        page.wait_for_load_state('networkidle')
        new = [m for m in self.runs_in_store() if m['id'] not in before]
        self.assertGreaterEqual(len(ids), 2)
        self.assertEqual(len(set(ids)), 1)
        self.assertEqual(len(new), 1)
        self.gate.release()
        self.wait_idle_store()

    def test_p4_request_past_its_time_limit(self):
        self.allow_failed_requests = True
        rid = self.ids['battery-foil-demo']
        self.hold_route(rf'^/api/runs/{rid}$')
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page, '?run=' + rid)
                self.expect_js(page, "/does not answer/.test(document.body.innerText)", 25_000,
                               'the message')
                self.assertEqual(page.inner_text('#run-title'), 'Opening the run')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p4-time-limit-{vp}', full_page=False)
                page.close()


class DeleteRuns(BrowserCase):
    """4.7 (O11): delete one run, after a question on the page itself."""

    @classmethod
    def prepare_runs(cls, root, ids):
        # a what-if made from the bearing-order run (its base is deleted in a test)
        src, dst = root / ids['bearing-order-demo'], root / ('c' * 32)
        shutil.copytree(src, dst)
        meta = json.loads((dst / 'meta.json').read_text(encoding='utf-8'))
        meta.update(id='c' * 32, name='what-if made from the bearing run',
                    base_run_id=ids['bearing-order-demo'], change_kind='what_if',
                    changes=['Exit speed'], created='2030-01-01T00:00:00+00:00')
        (dst / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
        summary = json.loads((dst / 'summary.json').read_text(encoding='utf-8'))
        summary['compared_with_base'] = dict(bpl.compare_summaries(summary, summary),
                                             base_run_id=ids['bearing-order-demo'])
        (dst / 'summary.json').write_text(json.dumps(summary), encoding='utf-8')
        ids['child'] = 'c' * 32
        for i, demo in enumerate(('lengthwise-bands-demo', 'thin-gauge-chatter-demo',
                                  'mill-data-demo', 'realistic-header-demo')):
            rid = f'{i + 1:x}' * 32
            shutil.copytree(root / ids[demo], root / rid)
            meta = json.loads((root / rid / 'meta.json').read_text(encoding='utf-8'))
            meta.update(id=rid, name=f'copy {i + 1} of {demo}')
            (root / rid / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
            ids[f'copy{i + 1}'] = rid

    def open_drawer(self, page):
        page.click('[data-drawer="1"]')
        page.wait_for_selector('#drawer [data-open-run]')

    def test_p4_delete_from_previous_runs(self):
        for n, vp in enumerate(VIEWPORTS):
            with self.subTest(viewport=vp):
                rid = self.ids[f'copy{n + 1}']
                name = next(m['name'] for m in self.runs_in_store() if m['id'] == rid)
                page = self.open_page(vp)
                self.goto(page)
                self.open_drawer(page)
                total = page.locator('#drawer [data-open-run]').count()
                # every finished run has a delete button; it is reached by the keyboard
                self.assertEqual(page.locator('#drawer [data-del-ask]').count(), total)
                page.focus(f'#drawer [data-del-ask="{rid}"]')
                page.keyboard.press('Enter')
                page.wait_for_selector('.delask')
                q = page.inner_text('.delask p')
                self.assertEqual(q, f'Delete the run "{name}"? Its folder is removed from this '
                                    'computer. This cannot be undone.')
                self.assertEqual(page.evaluate("document.activeElement.dataset.delKeep"), '1')
                # Escape keeps the run and gives the focus back to its delete button
                page.keyboard.press('Escape')
                self.assertEqual(page.locator('.delask').count(), 0)
                self.assertEqual(page.evaluate("document.activeElement.dataset.delAsk"), rid)
                self.assertTrue((self.root / rid).is_dir())
                self.assertTrue(page.locator('#drawer').is_visible())
                page.keyboard.press('Enter')
                page.wait_for_selector('.delask')
                sizes = page.evaluate(TARGET_SIZES_JS, ', '.join(NEW_TARGETS))
                self.check_sizes(sizes, vp)
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p4-delete-question-{vp}', full_page=False)
                page.click('.delask [data-del-yes]')
                page.wait_for_selector('#deldone')
                self.assertEqual(page.inner_text('#deldone'), f'Deleted the run "{name}".')
                self.assertEqual(page.evaluate('document.activeElement.id'), 'deldone')
                page.wait_for_load_state('networkidle')
                self.assertEqual(page.locator(f'#drawer [data-open-run="{rid}"]').count(), 0)
                self.assertEqual(page.locator('#drawer [data-open-run]').count(), total - 1)
                self.assertFalse((self.root / rid).exists())
                self.assertNotIn(rid, [m['id'] for m in self.runs_in_store()])
                self.screenshot(page, f'p4-delete-done-{vp}', full_page=False)

    def check_sizes(self, sizes, vp):
        self.assertTrue(sizes)
        for s in sizes:
            self.assertGreaterEqual(s['h'], 32, s)
            self.assertGreaterEqual(s['w'], 32, s)
            if vp == 'phone' and s['primary']:
                self.assertGreaterEqual(s['h'], 44, s)

    def test_p4_delete_from_its_result_and_the_other_tab(self):
        rid = self.ids['copy3']
        other = self.open_page('phone')
        self.open_run(other, rid)                   # the same run open in another tab
        other.wait_for_selector('.result')
        page = self.open_page()
        self.open_run(page, rid)
        page.click('[data-del-ask]')
        page.wait_for_selector('#delslot .delask')
        self.screenshot(page, 'p4-delete-result-question-desktop', full_page=False)
        page.click('#delslot [data-del-yes]')
        page.wait_for_selector('#gone-h')
        self.assertEqual(page.inner_text('#gone-h'), 'The run was deleted')
        self.assertFalse((self.root / rid).exists())
        # the other tab still shows the result; its next action says the run is gone
        self.allow_refusal(404, rf'^/api/runs/{rid}(/.*)?$')
        self.assertEqual(other.locator('.result').count(), 1)
        other.click('.takeaway [data-download="case.json"]')
        other.wait_for_selector('#gone-h')
        self.assertEqual(other.inner_text('#gone-h'), 'This run is no longer here')
        self.assertEqual(self.sideways_overflow(other), 0)
        self.screenshot(other, 'p4-gone-other-tab-phone', full_page=False)
        # its address opens the same message
        third = self.open_page()
        self.goto(third, '?run=' + rid)
        third.wait_for_selector('#gone-h')

    def test_p4_a_run_made_from_a_deleted_run(self):
        base, child = self.ids['bearing-order-demo'], self.ids['child']
        page = self.open_page()
        self.goto(page)
        self.open_drawer(page)
        page.click(f'#drawer [data-del-ask="{base}"]')
        page.click('.delask [data-del-yes]')
        page.wait_for_selector('#deldone')
        page.wait_for_load_state('networkidle')
        item = page.inner_text(f'#drawer [data-open-run="{child}"]')
        self.assertIn('Made from a deleted run', item)
        page.click(f'#drawer [data-open-run="{child}"]')
        page.wait_for_selector('.result .headline')
        page.wait_for_load_state('networkidle')        # no request for the deleted run
        self.assertEqual(page.locator(f'[data-open-run="{base}"]').count(), 0)
        self.assertIn('Made from a run that was deleted since', page.inner_text('#app'))

    def test_p4_a_running_run_has_no_delete_button(self):
        self.gate.hold()
        page = self.open_page()
        _load_example(self, page)
        page.click('#runbtn')
        page.wait_for_selector('#elapsed')
        self.wait_until(self.gate.entered.is_set, what='the run to start')
        run_id = next(m['id'] for m in self.runs_in_store() if m['status'] == 'running')
        self.open_drawer(page)
        self.assertEqual(page.locator(f'#drawer [data-open-run="{run_id}"]').count(), 1)
        self.assertEqual(page.locator(f'#drawer [data-del-ask="{run_id}"]').count(), 0)
        self.assertEqual(page.locator('#app [data-del-ask]').count(), 0)   # the waiting view
        self.gate.release()

    def test_p4_list_that_could_not_be_read(self):
        self.allow_refusal(500, r'^/api/runs$')
        page = self.open_page('phone')
        self.goto(page)
        page.route('**/api/runs', lambda route: route.fulfill(
            status=500, content_type='application/json', body='{"error": {"text": "x"}}'))
        page.click('[data-drawer="1"]')
        page.wait_for_selector('#drawer .runsbad')
        self.assertNotIn('No runs yet', page.inner_text('#drawer'))
        self.assertIn('The run list could not be read.', page.inner_text('#drawer'))
        self.check_sizes(page.evaluate(TARGET_SIZES_JS, '[data-runs-retry]'), 'phone')
        page.unroute('**/api/runs')
        page.click('[data-runs-retry]')
        page.wait_for_selector('#drawer [data-open-run]')


class ManyRuns(BrowserCase):
    """4.7 (O10): more than 100 runs: the newest 100 and the total."""
    EXTRA = 140

    @classmethod
    def prepare_runs(cls, root, ids):
        src = root / ids['bearing-order-demo']
        meta = json.loads((src / 'meta.json').read_text(encoding='utf-8'))
        for i in range(cls.EXTRA):
            rid = f'{i + 1:032x}'
            (root / rid).mkdir()
            (root / rid / 'meta.json').write_text(json.dumps(dict(
                meta, id=rid, name=f'stored run {i + 1}',
                created=f'2025-06-{1 + i // 24:02d}T{i % 24:02d}:00:00+00:00')), encoding='utf-8')

    def test_p4_list_capped_with_total(self):
        total = len(self.runs_in_store())
        self.assertGreater(total, 100)
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                page = self.open_page(vp)
                self.goto(page)
                page.click('[data-drawer="1"]')
                page.wait_for_selector('#drawer [data-open-run]')
                self.assertEqual(page.locator('#drawer [data-open-run]').count(), 100)
                self.assertEqual(page.inner_text('#drawer .runcount'),
                                 f'100 of {total} runs shown; the others are in the runs folder.')
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p4-many-runs-{vp}', full_page=False)


class SetupFirstStep(BrowserCase):
    """4.5: the set-up path's first step before and after a product is chosen."""
    engine_demo = 'setup-check-demo'

    def test_p4_check_waits_for_the_product(self):
        for vp in VIEWPORTS:
            with self.subTest(viewport=vp):
                checks = []
                page = self.open_page(vp)
                page.on('request', lambda r: r.url.endswith('/api/case/check')
                        and checks.append(r.post_data))
                self.goto(page)
                page.wait_for_load_state('networkidle')
                n0 = len(checks)                   # the front screen's own check
                page.click('[data-way="setup"]')
                page.wait_for_selector('.progress')
                page.wait_for_load_state('networkidle')
                self.assertEqual(len(checks), n0, 'a check went before the product')
                text = page.inner_text('#app')
                self.assertNotRegex(text, re.compile('not accepted', re.I))
                self.assertEqual(self.sideways_overflow(page), 0)
                self.screenshot(page, f'p4-setup-step1-before-{vp}', full_page=False)
                sel = page.locator('select[data-select="product"]')
                value = sel.evaluate("s => Array.from(s.options).map(o => o.value)"
                                     ".find(v => v && v !== 'null')")
                with page.expect_response(lambda r: r.url.endswith('/api/case/check')) as got:
                    sel.select_option(value)
                self.assertEqual(got.value.status, 200)       # the first check, accepted
                page.wait_for_load_state('networkidle')
                self.assertEqual(len(checks), n0 + 1)
                self.screenshot(page, f'p4-setup-step1-after-{vp}', full_page=False)


if __name__ == '__main__':
    unittest.main()
