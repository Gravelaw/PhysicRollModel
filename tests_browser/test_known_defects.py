"""Known defects of the page, pinned (SPEC28 package 2, K1 to K10).

Each test asserts the CORRECT behaviour and is marked by ``known_defect`` (an expected failure)
with the defect's id and one line of what is wrong today; only a failed assertion counts as the
expected failure (``base.known_defect``). The package named in the brief that fixes a defect
removes its mark; a fix without that reports an "unexpected success", which fails the job.
"""
import json
import re
import shutil
import unittest

from tests_browser.base import BrowserCase, known_defect

BROKEN_ID = 'b' * 32                 # K10: a copy of the battery-foil run with one broken card
BROKEN_CARD = 'friction'             # its add-on card "A friction or oil-film stripe"


def _load_example(test, page, example):
    test.goto(page)
    page.click(f'[data-example="{example}"]')
    page.wait_for_selector('.progress')
    page.wait_for_load_state('networkidle')


class ConnectionDefects(BrowserCase):
    """K1 to K6: the page and the server (fixed in package 4)."""
    engine_demo = 'battery-foil-demo'

    def _restart_on_same_port(self):
        port = self.port
        type(self).stop_server()
        type(self).start_server(port)

    # K1 ------------------------------------------------------------------------------------
    @known_defect('K1', 'a stopped app replaces the waiting view with an error box '
                  '(FS-O1, package 4)')
    def test_k1_server_stopped_mid_run_keeps_waiting_view(self):
        self.allow_failed_requests = True            # the app is stopped on purpose
        self.gate.hold()
        page = self.open_page()
        _load_example(self, page, 'example_battery_foil')
        page.click('#runbtn')
        page.wait_for_selector('#elapsed')
        self.wait_until(self.gate.entered.is_set, what='the run to start')
        try:
            type(self).stop_server()
            self.expect_js(page, """() => /trying again/i.test(document.body.innerText)
                || document.querySelector('#app .errorbox') !== null""", 15_000,
                           'a message about the stopped app')
            self.assertIsNotNone(page.query_selector('#elapsed'), 'the waiting view is gone')
            self.assertIsNone(page.query_selector('#app .errorbox'))
            self.assertRegex(page.inner_text('#app'), re.compile('trying again', re.I))
        finally:
            self.gate.release()
            if self.server is None:
                type(self).start_server(self.port)

    # K2 ------------------------------------------------------------------------------------
    @known_defect('K2', 'after a restart the old token is refused and the drawer says '
                  '"No runs yet" (FS-O2, package 4)')
    def test_k2_restarted_server_page_takes_new_token(self):
        self.allow_refusal(403, r'^/api/')           # the stale token is refused once
        page = self.open_page()
        self.goto(page)
        page.wait_for_load_state('networkidle')
        page.evaluate('window.__beforeRestart = true')
        self._restart_on_same_port()
        page.click('[data-drawer="1"]')
        page.wait_for_load_state('networkidle')
        if page.evaluate('window.__beforeRestart !== true'):   # the page reloaded itself
            page.wait_for_selector('.topbar')
            page.click('[data-drawer="1"]')
            page.wait_for_load_state('networkidle')
        self.expect_js(page, "document.querySelector('#drawer h2, dialog h2') !== null", 10_000,
                       'the "Previous runs" list')
        n = len(self.runs_in_store())
        self.assertEqual(page.locator('[data-open-run]').count(), n,
                         page.inner_text('body')[-400:])

    # K3 ------------------------------------------------------------------------------------
    @known_defect('K3', 'two clicks in one instant start two runs '
                  '(FS-O4, package 4)')
    def test_k3_two_clicks_on_run_start_one_run(self):
        self.gate.hold()
        before = {m['id'] for m in self.runs_in_store()}
        page = self.open_page()
        _load_example(self, page, 'example_battery_foil')
        posts = []
        page.on('request', lambda r: r.method == 'POST' and r.url.endswith('/api/runs')
                and posts.append(r.url))
        page.evaluate("() => { const b = document.getElementById('runbtn'); "
                      "b.click(); b.click(); }")
        page.wait_for_selector('#elapsed')
        page.wait_for_load_state('networkidle')
        new = [m for m in self.runs_in_store() if m['id'] not in before]
        self.assertEqual((len(posts), len(new)), (1, 1))

    # K4 ------------------------------------------------------------------------------------
    @known_defect('K4', '"Check a set-up" sends a check the server refuses with 400 '
                  '(FS-O7, package 4)')
    def test_k4_no_refused_request_on_the_setup_path(self):
        refused = []
        page = self.open_page()
        page.on('response', lambda r: r.status >= 400 and '/api/' in r.url
                and refused.append(f'{r.status} {r.url}'))
        self.goto(page)
        page.click('[data-way="setup"]')
        page.wait_for_selector('.progress')
        page.wait_for_load_state('networkidle')
        page.reload()
        page.wait_for_selector('.progress')
        page.wait_for_load_state('networkidle')
        self.assertEqual(refused, [])

    # K5 ------------------------------------------------------------------------------------
    @known_defect('K5', 'right after a load the mark reads "running, 0 s" '
                  '(FS-O8, package 4)')
    def test_k5_mark_shows_real_elapsed_time_after_load(self):
        self.gate.hold()
        page = self.open_page()
        _load_example(self, page, 'example_battery_foil')
        page.click('#runbtn')
        page.wait_for_selector('#elapsed')
        self.wait_until(self.gate.entered.is_set, what='the run to start')
        run = next(m for m in self.runs_in_store() if m['status'] == 'running')
        self.wait_until(lambda: (self.server.store.get(run['id'])['elapsed_s'] or 0) >= 3,
                        what='the run to have run for 3 s')
        # a new page on the front screen: the first text the mark shows is recorded
        fresh = self.open_page(init_script="""
            window.__marks = [];
            new MutationObserver(() => {
              const m = document.querySelector('.topbar .runmark');
              if (m && m.textContent && window.__marks[window.__marks.length - 1] !== m.textContent) {
                window.__marks.push(m.textContent); }
            }).observe(document, {subtree: true, childList: true, characterData: true});""")
        self.goto(fresh)
        self.expect_js(fresh, 'window.__marks.length > 0', 10_000, 'the running mark')
        first = fresh.evaluate('window.__marks[0]')
        m = re.search(r'running, (\d+) s', first)
        self.assertIsNotNone(m, first)
        self.assertGreaterEqual(int(m.group(1)), 3, f'first mark after the load: {first!r}')

    # K6 ------------------------------------------------------------------------------------
    @known_defect('K6', 'a request the app holds has no time limit; the page waits silently '
                  '(FS-I1, package 4)')
    def test_k6_held_request_gives_a_message(self):
        self.allow_failed_requests = True            # the held request is given up by the page
        rid = self.ids['bearing-order-demo']
        self.hold_route(rf'^/api/runs/{rid}$')
        page = self.open_page()
        self.goto(page, '?run=' + rid)
        # 4.6: 15 s for a poll; the page must then say that the app does not answer
        self.expect_js(page, "/does not answer|not answering/i.test(document.body.innerText)",
                       25_000, 'a message that the app does not answer')


class AccessDefects(BrowserCase):
    """K7 to K10: access and robustness (fixed in package 5)."""

    @classmethod
    def prepare_runs(cls, root, ids):
        src = root / ids['battery-foil-demo']
        dst = root / BROKEN_ID
        shutil.copytree(src, dst)
        meta = json.loads((dst / 'meta.json').read_text(encoding='utf-8'))
        meta.update(id=BROKEN_ID, name='broken card fixture run')
        (dst / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
        summary = json.loads((dst / 'summary.json').read_text(encoding='utf-8'))
        card = next(c for c in summary['addon_cards'] if c['id'] == BROKEN_CARD)
        del card['details']                           # the card's renderer reads its length
        (dst / 'summary.json').write_text(json.dumps(summary), encoding='utf-8')
        ids['broken'] = BROKEN_ID

    # K7 ------------------------------------------------------------------------------------
    @known_defect('K7', '"Previous runs" is an <aside>, not a modal dialog; Tab leaves it '
                  '(FS-O9, package 5)')
    def test_k7_drawer_is_a_modal_dialog_keeping_focus(self):
        page = self.open_page()
        self.goto(page)
        page.click('[data-drawer="1"]')
        page.wait_for_selector('[data-open-run]')
        modal = page.evaluate("""() => {
            const h = Array.from(document.querySelectorAll('h2'))
              .find(x => x.textContent.trim() === 'Previous runs');
            const d = h && h.closest('dialog, [role=dialog], aside');
            if (!d) { return false; }
            return d.matches(':modal') || (d.getAttribute('role') === 'dialog'
                                           && d.getAttribute('aria-modal') === 'true'); }""")
        self.assertTrue(modal, 'the drawer is not a modal dialog')
        n = page.locator('[data-open-run]').count() + 3
        for _ in range(n):
            page.keyboard.press('Tab')
            inside = page.evaluate("""() => !!document.activeElement.closest(
                'dialog[open], [role=dialog]')""")
            self.assertTrue(inside, 'Tab left the dialog')

    # K8 ------------------------------------------------------------------------------------
    @known_defect('K8', 'there is no skip link: the first tab stop is a control of the page '
                  '(FS-O12, package 5)')
    def test_k8_skip_link_is_first_tab_stop(self):
        page = self.open_page()
        self.goto(page)
        page.wait_for_selector('[data-way]')
        page.keyboard.press('Tab')
        first = page.evaluate("""() => { const a = document.activeElement;
            return {tag: a.tagName, text: a.textContent.trim(), href: a.getAttribute('href')}; }""")
        self.assertEqual(first['tag'], 'A', first)
        self.assertRegex(first['text'], re.compile('skip', re.I))
        page.keyboard.press('Enter')
        inside = page.evaluate("""() => { const app = document.getElementById('app');
            return app.contains(document.activeElement); }""")
        self.assertTrue(inside, 'the focus did not move to the content')

    # K9 ------------------------------------------------------------------------------------
    @known_defect('K9', 'at 390 px many controls are smaller than 32 x 32 px '
                  '(FS-O10, package 5)')
    def test_k9_phone_targets_at_least_32px(self):
        small = {}
        for demo in ('along-coil-demo', 'recipe-demo'):
            page = self.open_page('phone')
            self.open_run(page, self.ids[demo])
            self.open_every_fold(page)
            found = page.evaluate(SMALL_TARGETS_JS, 32)
            if found:
                small[demo] = found
        self.assertEqual(small, {}, json.dumps(
            {k: {'count': len(v), 'first': v[:8]} for k, v in small.items()}, indent=1))

    # K10 -----------------------------------------------------------------------------------
    @known_defect('K10', 'one broken card throws and the whole result stays blank '
                  '(FS-I2, package 5)')
    def test_k10_one_broken_card_costs_one_card(self):
        self.allow_script_errors = True               # the card is broken on purpose
        good = self.summary_of(self.ids['battery-foil-demo'])
        titles = [c['title'] for c in good['addon_cards'] if c['id'] != BROKEN_CARD]
        page = self.open_page()
        self.goto(page, '?run=' + BROKEN_ID)
        page.wait_for_load_state('networkidle')
        heads = self.headings(page)
        for t in ['The shortlist', 'What to check next', 'How far to trust this'] + titles:
            self.assertIn(t, heads)
        self.assertRegex(page.inner_text('#app'), re.compile('could not be drawn', re.I))


# the visible controls smaller than the size given (CSS pixels): buttons, links, fold summaries,
# tabs, form fields (a choice chip by its label) and focusable chart marks
SMALL_TARGETS_JS = """(min) => {
  const sel = 'button, a[href], summary, [role=tab], input, select, textarea, [tabindex]';
  const out = [];
  for (const el of document.querySelectorAll('#app ' + sel.split(', ').join(', #app '))) {
    if (el.disabled || el.getAttribute('tabindex') === '-1' && !el.closest('svg')) { continue; }
    if (el.tagName === 'INPUT' && el.type === 'hidden') { continue; }
    let box = el;
    if (el.tagName === 'INPUT' && (el.type === 'radio' || el.type === 'checkbox')) {
      box = el.closest('label') || el; }
    if (el.tagName !== 'svg' && el.closest('svg') && !el.hasAttribute('tabindex')) { continue; }
    const r = box.getBoundingClientRect();
    const st = getComputedStyle(box);
    if (!r.width || !r.height || st.visibility === 'hidden' || st.display === 'none') { continue; }
    if (r.width < min || r.height < min) {
      out.push(`${el.tagName.toLowerCase()}${el.className && typeof el.className === 'string'
        ? '.' + el.className.trim().split(/\\s+/).join('.') : ''} ${Math.round(r.width)}x${Math.round(r.height)}`
        + ` "${(el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 40)}"`); }
  }
  return out; }"""


if __name__ == '__main__':
    unittest.main()
