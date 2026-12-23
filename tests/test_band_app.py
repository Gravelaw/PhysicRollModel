"""Tests of the band app server (SPEC16 Part 2): loopback bind, request guards, headers, the
run queue, variants and the run store on disk.

Software verification of the local interface only; the screening it runs is not validated
against plant data.
"""
import http.client
import json
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest
from unittest import mock

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll.app_name import APP_NAME, ORIGIN, ORIGIN_MARK

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = band_app.load_worked_examples(ROOT / 'scenarios')
FAST_PRESET = 'example_bearing_order'     # the fastest demo: no width model, no route


class Client:
    def __init__(self, server, host=None):
        self.port = server.server_port
        self.token = server.token
        self.host = host or f'127.0.0.1:{self.port}'

    def request(self, method, path, body=None, *, token=True, headers=None, raw=None,
                ctype='application/json', pause_s=0.0):
        """One request on a fresh connection, always closed (also when it fails), so no
        socket is left for the garbage collector. ``pause_s`` waits between the headers and
        the body (a slow client: the server must not answer before reading the body)."""
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=120)
        try:
            return self._request(conn, method, path, body, token, headers, raw, ctype, pause_s)
        finally:
            conn.close()

    def _request(self, conn, method, path, body, token, headers, raw, ctype, pause_s):
        h = {'Host': self.host}
        if token:
            h[band_app.TOKEN_HEADER] = self.token if token is True else token
        data = raw
        if body is not None:
            data = json.dumps(body).encode()
        if data is not None:
            h['Content-Type'] = ctype
            h['Content-Length'] = str(len(data))
        h.update(headers or {})
        conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        for k, v in h.items():
            conn.putheader(k, v)
        if pause_s:
            conn.endheaders()
            time.sleep(pause_s)
            if data is not None:
                conn.send(data)
        else:
            conn.endheaders(data)
        resp = conn.getresponse()
        payload = resp.read()
        return resp, payload

    def json(self, method, path, body=None, **kw):
        resp, payload = self.request(method, path, body, **kw)
        return resp.status, json.loads(payload.decode())


class ServerCase(unittest.TestCase):
    engine = None

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='band-app-test-'))
        self.start()

    def start(self):
        self.server = band_app.make_server(self.tmp, 0, worked_examples=EXAMPLES,
                                           engine=self.engine, quiet=True)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = Client(self.server)

    def stop(self):
        self.server.shutdown()
        self.thread.join(timeout=30)
        self.server.server_close()
        self.server.store.stop()

    def tearDown(self):
        self.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def wait(self, run_id, timeout=240):
        t0 = time.time()
        seen = []
        while time.time() - t0 < timeout:
            st, out = self.client.json('GET', f'/api/runs/{run_id}')
            self.assertEqual(st, 200)
            s = out['run']['status']
            if not seen or seen[-1] != s:
                seen.append(s)
            if s in ('done', 'failed', 'cancelled'):
                return out, seen
            time.sleep(0.05)
        self.fail(f'run {run_id} did not finish: {seen}')


def fake_engine(case):
    """A stand-in for the engine with the real result shape (the committed bearing demo
    result), so the guard tests do not spend seconds in the physics."""
    r = json.loads((ROOT / 'artifacts' / 'band_diagnosis'
                    / 'bearing-order-demo.result.json').read_text())
    r['inputs'] = bd.validate_case(case)
    r['case_name'] = case['name']
    time.sleep(0.2)
    return r


class GuardTest(ServerCase):
    engine = staticmethod(fake_engine)

    def test_loopback_bind(self):
        self.assertEqual(self.server.server_address[0], '127.0.0.1')

    def test_page_assets_and_headers(self):
        for path, ctype in (('/', 'text/html'), ('/app.js', 'text/javascript'),
                            ('/app.css', 'text/css')):
            resp, body = self.client.request('GET', path, token=False)
            self.assertEqual(resp.status, 200, path)
            self.assertTrue(resp.getheader('Content-Type').startswith(ctype))
            csp = resp.getheader('Content-Security-Policy')
            for part in ("default-src 'self'", "script-src 'self'", "'unsafe-inline'"):
                self.assertIn(part, csp)
            self.assertEqual(resp.getheader('X-Content-Type-Options'), 'nosniff')
            self.assertEqual(resp.getheader('Cache-Control'), 'no-store')
            self.assertEqual(resp.getheader('Referrer-Policy'), 'no-referrer')
            text = body.decode()
            if path == '/':
                # the one address in the page: the text of the generator line, never loaded
                mark = f'content="{APP_NAME} {ORIGIN} {ORIGIN_MARK}">'
                self.assertEqual(text.count(mark), 1)
                text = text.replace(mark, '')
            self.assertNotIn('http://', text, path)
            self.assertNotIn('https://', text, path)
            if path == '/':
                self.assertNotIn('<script>', text)       # no inline script
                self.assertIn(self.server.token, text)
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)
        self.assertNotIn(self.server.token, json.dumps(meta))
        self.assertEqual(len(meta['questions']), len(bpl.QUESTIONS))
        self.assertTrue(meta['worked_examples_available'])

    def test_wrong_host_and_origin_refused(self):
        for host in ('evil.example:80', f'127.0.0.1:{self.server.server_port + 1}',
                     f'example.com:{self.server.server_port}'):
            c = Client(self.server, host=host)
            resp, _ = c.request('GET', '/')
            self.assertEqual(resp.status, 403, host)
            resp, _ = c.request('GET', '/api/meta')
            self.assertEqual(resp.status, 403, host)
        resp, _ = Client(self.server, host=f'localhost:{self.server.server_port}').request(
            'GET', '/api/meta')
        self.assertEqual(resp.status, 200)
        resp, _ = self.client.request('POST', '/api/case/check', {'preset': 'foil_mill'},
                                      headers={'Origin': 'http://evil.example'})
        self.assertEqual(resp.status, 403)

    def test_token_required(self):
        for tok in (False, 'wrong-token'):
            st, out = self.client.json('GET', '/api/meta', token=tok)
            self.assertEqual(st, 403)
            st, out = self.client.json('POST', '/api/runs', {'preset': FAST_PRESET},
                                       token=tok)
            self.assertEqual(st, 403)
            self.assertEqual(out['error']['code'], 'token')
            self.assertIn('Reload the page', out['error']['text'])

    def test_body_limits_and_json_only(self):
        # (i) just over the limit: always a clean 413 with the plain message, also when the
        # client sends the body only after a pause (the server reads it before answering)
        big = b'{"a": "' + b'x' * (band_app.MAX_BODY_BYTES + 10) + b'"}'
        for pause in (0.0, 0.3):
            resp, payload = self.client.request('POST', '/api/case/check', raw=big,
                                                pause_s=pause)
            self.assertEqual(resp.status, 413)
            self.assertIn('too large', json.loads(payload)['error']['text'])
            self.assertEqual(resp.getheader('Connection'), 'close')
        # (ii) far over the drain bound: a 413 or a closed connection are both accepted, and
        # the server keeps serving
        huge = b'x' * (band_app.DRAIN_LIMIT_BYTES * 2)
        try:
            resp, _ = self.client.request('POST', '/api/case/check', raw=huge)
            self.assertEqual(resp.status, 413)
        except OSError:                               # reset or broken pipe: accepted here
            pass
        self.assertEqual(self.client.request('GET', '/app.css', token=False)[0].status, 200)
        resp, _ = self.client.request('POST', '/api/case/check', raw=b'preset=foil_mill',
                                      ctype='application/x-www-form-urlencoded')
        self.assertEqual(resp.status, 415)
        resp, _ = self.client.request('POST', '/api/case/check', raw=b'preset=foil_mill',
                                      ctype='application/x-www-form-urlencoded')
        self.assertEqual(resp.status, 415)
        resp, body = self.client.request('POST', '/api/case/check', raw=b'{not json')
        self.assertEqual(resp.status, 400)
        self.assertEqual(json.loads(body)['error']['text'], band_app.REQUEST_TEXT)
        resp, _ = self.client.request('POST', '/api/case/check', raw=b'[1, 2]')
        self.assertEqual(resp.status, 400)

    def test_early_refusals_read_the_body_first(self):
        # a refused request (wrong host, no token, unknown route) with a body sent after a
        # pause gets its refusal, never a reset connection
        body = {'preset': 'foil_mill', 'pad': 'x' * 200000}
        for client, kw, status in ((Client(self.server, host='evil.example:80'), {}, 403),
                                   (self.client, {'token': False}, 403),
                                   (self.client, {}, 404)):
            path = '/api/nothing-here' if status == 404 else '/api/case/check'
            resp, _ = client.request('POST', path, body, pause_s=0.2, **kw)
            self.assertEqual(resp.status, status)

    def test_body_shorter_than_declared_does_not_block_the_server(self):
        import socket
        # (iii) a client declares a length, sends nothing and closes; another sends half
        for sent in (b'', b'{"preset": '):
            s_ = socket.create_connection(('127.0.0.1', self.server.server_port), timeout=5)
            try:
                s_.sendall(b'POST /api/case/check HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n'
                           b'Content-Type: application/json\r\nContent-Length: 5000\r\n\r\n'
                           % self.server.server_port + sent)
            finally:
                s_.close()
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)

    def test_bad_and_path_like_run_ids(self):
        for rid in ('abc', '0' * 31, 'G' * 32, '..%2F..%2Fetc', '%2e%2e', '0' * 32,
                    'A' * 32, '0' * 33):
            st, out = self.client.json('GET', f'/api/runs/{rid}')
            self.assertEqual(st, 404, rid)
            st, _ = self.client.json('GET', f'/api/runs/{rid}/case.json')
            self.assertEqual(st, 404, rid)
        st, _ = self.client.json('GET', '/api/runs/../../etc/passwd')
        self.assertIn(st, (403, 404))
        st, _ = self.client.json('GET', f'/api/runs/{"0" * 32}/meta.json')
        self.assertEqual(st, 404)          # only the listed files are served

    def test_case_check_maps_errors_to_questions(self):
        st, out = self.client.json('POST', '/api/case/check', {
            'preset': 'foil_mill', 'answers': {'values': {'exit_gauge': 80.0}}})
        self.assertEqual(st, 400)                     # entry gauge of the foil mill: 50 um
        self.assertEqual(out['error']['question'], 'exit_gauge')
        self.assertNotIn('Traceback', json.dumps(out))
        st, out = self.client.json('POST', '/api/case/check', {
            'preset': 'foil_mill', 'answers': {'values': {'exit_gauge': 18.0,
                                                           'entry_gauge': 30.0}}})
        self.assertEqual(st, 200)
        self.assertEqual(out['case']['pass']['exit_thickness_m'], 1.8e-05)
        self.assertEqual(len(out['model']['header']['nozzles']), 28)
        st, out = self.client.json('POST', '/api/case/check', {'preset': '../../etc'})
        self.assertEqual(st, 400)
        self.assertEqual(out['error']['question'], 'preset')

    def test_open_case_file_is_validated_not_stored(self):
        case = json.loads((ROOT / 'scenarios' / 'band_diagnosis_template.json').read_text())
        st, out = self.client.json('POST', '/api/case/open', {'case_file': case})
        self.assertEqual(st, 200)
        self.assertEqual(out['answers']['values']['exit_gauge'], 210.0)
        bad = dict(case, pass_={})
        st, out = self.client.json('POST', '/api/case/open', {'case_file': bad})
        self.assertEqual(st, 400)
        self.assertEqual(out['error']['text'], band_app.FILE_REFUSED + bpl.FILE_UNUSED_TEXT)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_product_defaults(self):
        st, out = self.client.json('POST', '/api/product-defaults',
                                   {'product': 'household_foil', 'exit_thickness_m': 10e-6})
        self.assertEqual(st, 200)
        self.assertEqual(out['values']['exit_gauge'], 10.0)
        st, out = self.client.json('POST', '/api/product-defaults', {'product': 'cheese'})
        self.assertEqual(st, 400)

    def test_run_queue_cancel_variant_and_restart(self):
        body = {'preset': FAST_PRESET, 'profile': 'quick', 'answers': {'values': {}}}
        ids = [self.client.json('POST', '/api/runs', body)[1]['id'] for _ in range(3)]
        st, out = self.client.json('POST', f'/api/runs/{ids[2]}/cancel', {})
        self.assertEqual(st, 200)
        self.assertEqual(out['run']['status'], 'cancelled')
        first, seen = self.wait(ids[0])
        self.assertEqual(first['run']['status'], 'done')
        self.assertEqual(seen[-1], 'done')
        self.assertTrue(set(seen) <= {'queued', 'running', 'done'})
        self.assertEqual(self.wait(ids[2])[0]['run']['status'], 'cancelled')
        self.assertEqual(self.wait(ids[1])[0]['run']['status'], 'done')
        st, out = self.client.json('POST', f'/api/runs/{ids[0]}/cancel', {})
        self.assertEqual(st, 409)
        st, out = self.client.json('POST', f'/api/runs/{ids[0]}/variant', {
            'changes': {'exit_speed': 400.0}})
        self.assertEqual(st, 202)
        var, _ = self.wait(out['id'])
        self.assertEqual(var['run']['base_run_id'], ids[0])
        self.assertEqual(var['run']['changes'], ['Exit speed'])
        self.assertIn('compared_with_base', var['summary'])
        # interface review package 2 (finding 3): the one line the page shows above the
        # shortlist after an update
        self.assertEqual(var['summary']['compared_with_base']['line'],
                         bpl.change_line(first['summary'], var['summary']))
        case = self.client.json('GET', f'/api/runs/{out["id"]}/case.json')[1]
        self.assertEqual(case['pass']['exit_speed_m_s'], 400.0 / 60)
        st, out2 = self.client.json('POST', f'/api/runs/{ids[0]}/rerun', {'profile': 'detailed'})
        self.assertEqual(st, 202)
        rerun, _ = self.wait(out2['id'])
        self.assertEqual(rerun['run']['profile'], 'detailed')
        self.assertEqual(rerun['run']['base_run_id'], ids[0])
        self.stop()
        self.start()                                  # a new session on the same folder
        st, listing = self.client.json('GET', '/api/runs')
        self.assertEqual(st, 200)
        got = {r['id']: r for r in listing['runs']}
        self.assertEqual(set(got), set(ids) | {out['id'], out2['id']})
        self.assertEqual(got[out['id']]['base_run_id'], ids[0])


class RunKindAndLeftOutTest(ServerCase):
    """UX review package 6, items 4 and 5: a run says before it runs what its depth leaves out
    of its case (the list the result then shows), and what it is beside the run it comes from
    (the same inputs again, an update, a what-if)."""
    engine = staticmethod(fake_engine)

    def test_left_out_is_known_before_the_run_and_matches_the_result(self):
        body = {'preset': FAST_PRESET, 'profile': 'quick', 'answers': {'values': {}}}
        st, out = self.client.json('POST', '/api/runs', body)
        self.assertEqual(st, 202)
        st, early = self.client.json('GET', f'/api/runs/{out["id"]}')
        left = early['run']['left_out']
        done, _ = self.wait(out['id'])
        self.assertEqual(done['summary']['profile']['left_out'], left)
        self.assertEqual(done['run']['left_out'], left)
        self.assertLessEqual(len(left), len(bpl.PROFILES['quick']['left_out']))
        st, out2 = self.client.json('POST', f'/api/runs/{out["id"]}/rerun',
                                    {'profile': 'detailed'})
        self.assertEqual(self.client.json('GET', f'/api/runs/{out2["id"]}')[1]['run']['left_out'],
                         [])
        self.wait(out2['id'])
        # the page states that count (or "up to" for a run stored before it was kept)
        from physicroll import band_app_assets as assets
        js = assets.APP_JS
        lo = js[js.index('function leftOutLine('):js.index('function renderFailed(')]
        self.assertIn("Array.isArray(run.left_out)", lo)
        self.assertIn("' parts of this case: what they are'", lo)
        self.assertIn("'up to ' + n + ' parts: what they are'", lo)

    def test_what_a_run_is_beside_its_base(self):
        body = {'preset': FAST_PRESET, 'profile': 'quick', 'answers': {'values': {}}}
        base = self.client.json('POST', '/api/runs', body)[1]['id']
        self.wait(base)
        self.assertNotIn('change_kind', self.client.json('GET', f'/api/runs/{base}')[1]['run'])
        kinds = {}
        for name, path, b in (
                ('rerun', 'rerun', {'profile': 'detailed'}),
                ('update', 'variant', {'changes': {'exit_speed': 400.0}, 'kind': 'update'}),
                ('what_if', 'variant', {'changes': {'exit_speed': 400.0}}),
                ('what_if2', 'variant', {'changes': {'exit_speed': 400.0}, 'kind': 'other'})):
            st, out = self.client.json('POST', f'/api/runs/{base}/{path}', b)
            self.assertEqual(st, 202, name)
            kinds[name] = self.wait(out['id'])[0]['run']
        self.assertEqual(kinds['rerun']['change_kind'], 'rerun')
        self.assertEqual(kinds['rerun']['changes'], ['Detailed run of the same inputs'])
        self.assertEqual(kinds['update']['change_kind'], 'update')
        self.assertEqual(kinds['what_if']['change_kind'], 'what_if')
        self.assertEqual(kinds['what_if2']['change_kind'], 'what_if')
        # the page words each as what it is, on the waiting view and in "Previous runs"
        from physicroll import band_app_assets as assets
        js = assets.APP_JS
        line = js[js.index('function runKindLine('):js.index('function renderRunning(')]
        self.assertIn("' run of the same inputs.'", line)
        self.assertIn("' run of your updated answers'", line)
        self.assertIn("' run of a what-if ('", line)
        run = js[js.index('function renderRunning('):js.index('function updateRunning(')]
        self.assertNotIn('what-if', run)
        self.assertIn("'<br>The same inputs, run again'", js)
        self.assertIn("'<br>Updated: ' + ch", js)
        self.assertIn("kind: 'update', label:", js)
        self.assertIn("kind: 'what_if', label:", js)


class PackageSixPageTest(unittest.TestCase):
    """UX review package 6, items 6 and 10."""

    def test_no_input_check_while_a_run_is_shown(self):
        from physicroll import band_app_assets as assets
        js = assets.APP_JS
        # a check that falls due while a result is shown is held (the page holds a blank form
        # until the run's answers are in place), and sent when the answers are shown again
        self.assertIn('checkTimer = setTimeout(timedCheck, 450);', js)
        self.assertIn("if (S.view === 'run') { checkTimer = null; S.checkHeld = true; return; }",
                      js)
        self.assertIn("S.view = 'run'; holdCheck();", js)
        self.assertIn('stopPoll(); resumeCheck();', js)
        # a reload restores no answer of the person's: no check of the blank form is sent
        drop = js[js.index('function dropRefused('):js.index('function givenCount(')]
        self.assertLess(drop.index('if (!ids.length) {'),
                        drop.index("api('POST', '/api/case/check'"))

    def test_front_links_name_the_examples_as_start_from_does(self):
        labels = {p['id']: p['label'] for p in bpl.presets(EXAMPLES)}
        for pid, words in bpl.FRONT_EXAMPLES[1:]:
            self.assertEqual('Worked example: ' + words, labels[pid])
        self.assertEqual(len(bpl.FRONT_EXAMPLES), 3)          # the logged-forces one: no link


class FailingEngineTest(ServerCase):
    calls = []

    @staticmethod
    def engine(case):
        FailingEngineTest.calls.append(case['name'])
        if 'boom' in case['name']:
            raise RuntimeError('internal detail that must not reach the page')
        if 'domain' in case['name']:
            raise ValueError('pass.exit_thickness_m must be below pass.entry_thickness_m')
        return fake_engine(case)

    def test_failures_are_plain_and_the_queue_survives(self):
        def submit(name):
            return self.client.json('POST', '/api/runs', {
                'preset': FAST_PRESET, 'answers': {'name': name, 'values': {}}})[1]['id']
        a, b, c = submit('boom'), submit('domain'), submit('fine')
        out, _ = self.wait(a)
        self.assertEqual(out['run']['status'], 'failed')
        text = json.dumps(out)
        self.assertNotIn('Traceback', text)
        self.assertNotIn('internal detail', text)
        self.assertIn('internal error', out['run']['error']['text'])
        out, _ = self.wait(b)
        self.assertEqual(out['run']['status'], 'failed')
        self.assertEqual(out['run']['error']['question'], 'exit_gauge')
        self.assertIn('is not below the entry gauge', out['run']['error']['text'])
        self.assertNotIn('pass.exit_thickness_m', out['run']['error']['text'])   # plain words
        out, _ = self.wait(c)
        self.assertEqual(out['run']['status'], 'done')


class DisappearingClientTest(ServerCase):
    engine = staticmethod(fake_engine)

    def test_client_that_disconnects_does_not_stop_the_server(self):
        import socket
        for payload in (b'POST /api/runs HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n'
                        b'Content-Length: 500\r\nContent-Type: application/json\r\n\r\n{"a',
                        b'GET /api/meta HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n'):
            s = socket.create_connection(('127.0.0.1', self.server.server_port), timeout=5)
            s.sendall(payload.replace(b'%d', str(self.server.server_port).encode()))
            s.close()
        rid = self.client.json('POST', '/api/runs', {'preset': FAST_PRESET})[1]['id']
        self.assertEqual(self.wait(rid)[0]['run']['status'], 'done')


class RealEngineTest(ServerCase):
    """One quick run of the fastest demo through the real engine."""

    def test_quick_run_writes_every_file(self):
        rid = self.client.json('POST', '/api/runs', {
            'preset': FAST_PRESET, 'profile': 'quick',
            'answers': bpl.answers_from_case(
                next(p for p in bpl.presets(EXAMPLES) if p['id'] == FAST_PRESET)['case'])}
        )[1]['id']
        out, seen = self.wait(rid)
        self.assertEqual(out['run']['status'], 'done', out['run'].get('error'))
        self.assertIn('running', seen)
        for name in ('answers.json', 'case.json', 'result.json', 'report.html',
                     'summary.json', 'meta.json'):
            self.assertTrue((self.tmp / rid / name).is_file(), name)
        s = out['summary']
        self.assertEqual(s['profile']['id'], 'quick')
        self.assertEqual(s['causes'][0]['id'], 'order_locked_drive_or_bearing_excitation')
        resp, body = self.client.request('GET', f'/api/runs/{rid}/report.html')
        self.assertEqual(resp.status, 200)
        self.assertNotIn(b'<script', body.lower())
        self.assertIn("default-src 'none'", resp.getheader('Content-Security-Policy'))
        meta = json.loads((self.tmp / rid / 'meta.json').read_text())
        self.assertEqual(meta['engine']['case_schema'], bd.CASE_SCHEMA_V2)


class ResultPagePackage2Test(unittest.TestCase):
    """Interface review package 2 (docs/dev/gap-implementation/ux-review-2026-11.md, findings
    1, 2, 3, 10, A6, A8) on the built page; checked in the browser at 1366 and 390 px wide
    (screenshots of the package)."""

    def test_the_page_code(self):
        from physicroll import band_app_assets as assets
        js, css = assets.APP_JS, assets.APP_CSS
        res = js[js.index('function renderResult('):js.index('function animateBars(')]
        # finding 1: the sticky bar first on both results, its chips for the cards present
        self.assertIn("'<div class=\"wrap result\">' + resultBar(bar, run)", res)
        for card in ("id=\"shortlist\"", "id=\"where\"", "id=\"checknext\"", "id=\"trust\""):
            self.assertIn(card, res)
        bar = js[js.index('function resultBar('):js.index('function gaugeTable(')]
        self.assertIn('data-back-input="1">Change the answers</button>', bar)
        self.assertIn('data-jump="', bar)
        self.assertIn('>Report</button>', bar)
        jump = js[js.index('function jumpTo('):js.index('function rerenderResult(')]
        self.assertIn("sec.scrollIntoView({block: 'start'});", jump)
        self.assertIn('hd.focus({preventScroll: true});', jump)
        self.assertIn('scroll-margin-top:70px', css)
        self.assertIn('.rb-chips{display:flex;align-items:center;gap:.4rem;flex:1 1 auto;'
                      'min-width:0;overflow-x:auto;', css)
        self.assertIn('height:44px;min-height:44px', css)
        # on a phone the trust panel follows the shortlist
        self.assertLess(res.index("id=\"shortlist\""), res.index('trust-phone'))
        self.assertIn('.trustwrap.trust-top{display:none}.trust-phone{display:block}', css)
        # finding 10: the notice of a reopened run leads back to its result
        self.assertIn('S.bannerBack = {id: runId, text: S.banner};', js)
        self.assertIn('>Back to the result</button>', js)
        # finding 2: the notes that ask for something, the rest under one fold line
        notes = js[js.index('function notesHtml('):js.index('function resultBar(')]
        self.assertIn("'><summary>' + esc(ns.fold_line) + '</summary>", notes)
        self.assertIn('details.notesfold:not([open])>*:not(summary){display:block!important}',
                      css)
        # finding 3: update and discard inside the opened block; landing on the shortlist
        inline = js[js.index('function inlineQs('):js.index('function trustBox(')]
        self.assertIn("(drawn.length ? pendingBar() : '')", inline)
        self.assertIn('>Discard</button>', inline)
        self.assertIn("S.afterUpdate = r.data.id; openRun(r.data.id);", js)
        self.assertIn("if (S.afterUpdate === run.id && document.getElementById('shortlist'))", js)
        self.assertNotIn('pendingBar() + \'</section>\'', res)
        # A8 and issue 88: a check without a question says so on its row, "More you can add (N)"
        # folded
        checks = js[js.index('function nextChecks('):js.index('function whatIfCard(')]
        self.assertIn('No question in the form: note what you find.', checks)
        self.assertLess(js.index('which(rest, false)'), js.index('which(head, true)'))
        self.assertIn("<summary>More you can add (' + mg.length + ')</summary>", js)
        # review round 2: the fold's two groups; the chip strip fades while more chips follow
        self.assertIn("[['Ask for something', ns.folded_action], ['No action needed', "
                      "ns.folded_quiet]]", notes)
        self.assertIn("c.classList.toggle('more', c.scrollWidth - c.clientWidth - c.scrollLeft "
                      "> 2)", js)
        self.assertIn('.rb-chips.more{-webkit-mask-image:linear-gradient(to right,#000 '
                      'calc(100% - 36px),transparent);', css)
        # A6: the first sentence bold, the rest in normal weight
        self.assertIn("'<p class=\"hrest\">' + esc(sum.headline.rest)", res)



def slow_engine(case):
    """The stand-in engine, slow enough for a test to see a run while it runs."""
    time.sleep(0.8)
    return fake_engine(case)


class WaitingPackage3Test(ServerCase):
    """Interface review package 3 (finding 4, A10): the expected time of a run comes from the
    app's own records of earlier runs of the same kind and depth; a re-run of a worked example
    carries the value it changed."""
    engine = staticmethod(slow_engine)

    def running_status(self, run_id):
        for _ in range(400):
            st, out = self.client.json('GET', f'/api/runs/{run_id}')
            if out['run']['status'] in ('queued', 'running'):
                return out
            time.sleep(0.01)
        self.fail('the run was never seen waiting or running')

    def test_expected_time_from_the_last_run_of_the_same_kind(self):
        body = {'preset': FAST_PRESET, 'profile': 'quick', 'answers': {'values': {}}}
        first = self.client.json('POST', '/api/runs', body)[1]['id']
        out = self.running_status(first)
        self.assertEqual(out['estimate'], bpl.wait_estimate())
        self.assertEqual(out['estimate']['text'], 'First run of this kind: no estimate yet.')
        self.assertIsNone(out['estimate']['full_s'])
        done, _ = self.wait(first)
        self.assertNotIn('estimate', done)                   # only while it waits or runs
        took = done['run']['elapsed_s']
        second = self.client.json('POST', '/api/runs', body)[1]['id']
        out = self.running_status(second)
        self.assertEqual(out['estimate'], bpl.wait_estimate(took, 'last'))
        self.assertEqual(out['estimate']['full_s'], took)
        self.assertTrue(out['estimate']['text'].endswith(' on the last run of this kind.'))
        self.assertEqual(out['estimate']['late'], 'Taking longer than last time.')
        self.wait(second)
        # another depth is another kind: no estimate from the quick runs
        third = self.client.json('POST', '/api/runs', dict(body, profile='detailed'))[1]['id']
        self.assertIsNone(self.running_status(third)['estimate']['full_s'])
        self.wait(third)
        # the second step of a set-up check with no earlier one: its offer's own estimate
        meta = {'id': 'x' * 32, 'way_in': 'setup', 'kind': 'sensitivity', 'profile': 'quick',
                'along_coil': False, 'estimate': {'seconds': [75.0, 240.0]}}
        est = self.server.store.estimate(meta)
        self.assertEqual(est['full_s'], 240.0)
        self.assertEqual(est['text'], 'Roughly 75 s to 4 minutes, estimated from the time the '
                                      'table took.')
        # the key of "the same kind"
        kind = band_app.RunStore.kind_of
        self.assertNotEqual(kind(dict(meta, kind=None)), kind(meta))
        self.assertNotEqual(kind(dict(meta, kind=None, along_coil=True)),
                            kind(dict(meta, kind=None)))
        self.assertEqual(kind({'profile': 'quick', 'along_coil': True}),
                         kind({'profile': 'quick', 'way_in': 'causes'}))

    def test_a_rerun_of_an_example_names_the_changed_value(self):
        st, meta = self.client.json('GET', '/api/meta')
        info = next(p for p in meta['presets'] if p['id'] == FAST_PRESET)
        values = dict(info['answers']['values'], exit_speed=700.0)
        body = {'preset': FAST_PRESET, 'profile': 'quick',
                'answers': {'values': values, 'origins': {'exit_speed': 'estimated'},
                            'name': info['label']}}
        a = self.client.json('POST', '/api/runs', body)[1]['id']
        b = self.client.json('POST', '/api/runs', dict(body, answers=dict(
            body['answers'], name='coil 4711')))[1]['id']
        c = self.client.json('POST', '/api/runs', {'preset': FAST_PRESET, 'profile': 'quick',
                                                   'answers': {'values': {},
                                                               'name': info['label']}})[1]['id']
        runs = {r['id']: r for r in self.client.json('GET', '/api/runs')[1]['runs']}
        self.assertEqual(runs[a]['name_change'], 'exit speed 700 m/min')
        self.assertEqual(runs[a]['name'], info['label'])          # the case's name is kept
        self.assertNotIn('name_change', runs[b])                  # a name of their own
        self.assertNotIn('name_change', runs[c])                  # nothing changed
        for i in (a, b, c):
            self.wait(i)

    def test_change_words(self):
        ex = {'values': {'exit_speed': 600.0, 'strip_width': 1200.0, 'orientation': 'longitudinal'}}
        self.assertIsNone(bpl.example_change_words(ex, {'values': dict(ex['values'])}))
        self.assertEqual(bpl.example_change_words(ex, {'values': {'strip_width': 1100.0}}),
                         'strip width 1100 mm')
        self.assertEqual(bpl.example_change_words(
            ex, {'values': {'strip_width': 1100.0, 'exit_speed': 650}}),
            'exit speed 650 m/min, strip width 1100 mm')
        # three changes, or a choice (its wording is a question): the app cannot say it shortly
        self.assertIsNone(bpl.example_change_words(
            ex, {'values': {'strip_width': 1.0, 'exit_speed': 2.0, 'entry_gauge': 3.0}}))
        self.assertIsNone(bpl.example_change_words(ex, {'values': {'orientation': 'transverse'}}))


class Package3PageTest(unittest.TestCase):
    """Interface review package 3 (findings 4, 5, 10; A2, A10, A11, D2) on the built page;
    checked in the browser at 1366 and 390 px wide (screenshots of the package)."""

    def test_meta_front_examples(self):
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = {p['id']: p for p in bpl.presets(EXAMPLES)}
        meta = band_app.page_meta(store)
        self.assertEqual([(x['id'], x['way_in']) for x in meta['front_examples']],
                         [('example_battery_foil', 'causes'), ('example_setup_check', 'setup'),
                          ('example_along_coil', 'setup')])
        self.assertEqual(meta['front_examples_lead'], 'or look at a worked example:')
        store.presets = {p['id']: p for p in bpl.presets({})}       # a wheel: no examples
        self.assertEqual(band_app.page_meta(store)['front_examples'], [])

    def test_the_page_code(self):
        from physicroll import band_app_assets as assets
        js, css = assets.APP_JS, assets.APP_CSS
        # finding 4: the expected time is the server's, never a figure written in the page
        run = js[js.index('function renderRunning('):js.index('function renderFailed(')]
        self.assertNotRegex(run, r'\d+ to \d+ seconds|about \d+ ?s')
        self.assertIn('est.full_s', run)
        self.assertIn('Math.min(el_ / full, 1) * 0.94', run)          # never full while it runs
        self.assertIn('est.late', run)
        self.assertNotIn('class="stages"', run)                       # no pretend step list
        self.assertIn('<details class="lofold small"><summary>A quick run leaves out ', run)
        self.assertNotIn('This quick run leaves out', js)
        # the mark on "Previous runs", "Done - " in the title, the notice; announced politely
        self.assertIn('<span class="runmark" hidden></span>', js)
        # package 4, fix A2: the mark and the waiting view's counter read one clock
        self.assertIn("txt = 'running, ' + runSeconds(run.id) + ' s'", js)
        self.assertIn("document.title = (S.doneRun ? 'Done - ' : '') + TITLE_WAY[", js)
        self.assertIn("note.setAttribute('aria-live', 'polite')", js)
        self.assertIn('id="runmark-live" aria-live="polite"', js)
        self.assertIn("(d.ok ? 'Open the result' : 'Open it')", js)
        note = js[js.index('function showNote('):js.index('function hideNote(')]
        self.assertNotIn('.focus(', note)                             # never takes the focus
        # the second step lands at "What moves the closest limits"
        self.assertIn("run.kind === 'sensitivity' && document.getElementById('setup-moves')) "
                      "{ window.scrollTo(0, 0); jumpTo('setup-moves'); }", js)
        # finding 5: the line under the cards (buttons, no input), the select, asked first
        front = js[js.index('function renderFront()'):js.index('function presetsOfWay()')]
        self.assertIn('frontExamples()', front)
        self.assertIn('data-example="', front)
        mill = js[js.index('function stepMill()'):js.index('function sideText()')]
        self.assertIn('<label for="f-preset" class="w">Start from:</label>', mill)
        self.assertIn('<option value="__file">Open a case file…</option>', mill)
        self.assertNotIn('class="preset"', mill)
        self.assertIn("askFirst('This replaces ' + answersWord(n) + ' you gave.'", js)
        self.assertEqual(js.count("(n ? askFirst('This replaces '"), 3)  # select, file, link
        self.assertIn("showModal()", js)
        self.assertIn("dlg.setAttribute('role', 'alertdialog')", js)
        self.assertIn("ret.focus({preventScroll: true})", js)         # the focus goes back
        # finding 10: history entries, the address, session storage only and always guarded
        for st in ("histSet({screen: 'front'})", "histSet({screen: 'step', way: way(), step: "
                   "S.step})", "histSet({screen: 'run', id: id})"):
            self.assertIn(st, js)
        self.assertIn("window.addEventListener('popstate'", js)
        self.assertNotIn('localStorage', js)
        self.assertEqual(js.count('sessionStorage'), 3)
        for fn in ('function ssGet()', 'function ssSet(obj)', 'function ssDel()'):
            body = js[js.index(fn):js.index('\n', js.index(fn) + len(fn) + 2) + 200]
            self.assertIn('try {', body.split('\n')[0] + body.split('\n')[1])
        # a restored answer goes through the server's check; one it refuses is dropped
        self.assertIn('function dropRefused(ids, info, n)', js)
        self.assertIn("if (!q || !shapeOk(q, v)) { info.dropped.push(", js)
        self.assertIn("'Start a new screening? This clears '", js)
        # A2, A11, D2, A10
        self.assertIn('No problems found.', js)
        self.assertIn('Before the answer marked in red:', js)
        self.assertNotIn('The tool accepts these inputs.', js)
        self.assertIn('class="btn primary nextbtn" data-step="', js)
        self.assertIn("'<button type=\"button\" class=\"btn' + (i < ids.length - 1 ? '' : "
                      "' primary') + '\" id=\"runbtn\"", js)
        self.assertIn('data-goto="\' + esc(firstBad) + \'">Fix the answer marked in red'
                      '</button> before running.', js)
        self.assertIn('<span class="stepbad" hidden>', js)
        self.assertIn("if (diff === 0) { return 'today ' + hm; }", js)
        self.assertNotIn(" UTC · ", js)
        self.assertIn("(r.name_change ? ' (' + esc(r.name_change) + ')' : '')", js)
        # tap size on the phone and the dark theme come from the shared tokens
        self.assertIn('.front-ex .exlink{min-height:40px', css)
        self.assertIn('.startline select{min-height:40px', css)
        self.assertIn('dialog.ask{background:var(--card);color:var(--ink)', css)



# sha256 of the canonical JSON of the case the server builds from the same answers, computed at
# commit 859ca56 (before interface review package 4): the new input controls change how answers
# are entered, never the case they build
CASES_BEFORE_PACKAGE4 = {
    ('example_battery_foil', 'as is'): 'cfb02a742ee12cb0e54dba937c6855a1c023b22a6bcc3eb3c82814bf27c382c3',
    ('example_battery_foil', 'edited'): '0cb02a4e7e83da9b664eed279433c1ea3adf5c74051149401d4ed4c5c4b2222d',
    ('example_setup_check', 'as is'): 'ad29b49769960eb71e6abc40acaeeaead081230e28051df0283fc47ca66a704d',
    ('example_setup_check', 'edited'): '1493d448e03fee5b1c6b365819d519bb36cf8f9c534616458fb1e5e94640e036',
    ('example_along_coil', 'as is'): '591f008c719886ddc8b8b381e4eb452233a96afec660ff5f628d3acf38eba16a',
    ('example_along_coil', 'edited'): '4c5875ad5deb78941aaf65f6e43391ac53632422df0bc4ef38bd13c4d6537428'}


class InputStepsPackage4Test(unittest.TestCase):
    """Interface review package 4 (finding 6; A1, A3, A5, D1, D3, E1, E6) and the three fixes
    to package 3; checked in the browser at 1366 and 390 px wide (screenshots of the package)."""

    def test_the_same_answers_build_the_same_case(self):
        import hashlib
        presets = {p['id']: p for p in bpl.presets(EXAMPLES)}
        for (pid, variant), digest in CASES_BEFORE_PACKAGE4.items():
            with self.subTest(example=pid, variant=variant):
                p = presets[pid]
                a = bpl.answers_from_case(p['case'])
                a['way_in'] = p['way_in']
                if variant == 'edited':           # an edit, and two values marked measured
                    a['values']['exit_speed'] = 650.0
                    a['origins']['exit_speed'] = 'estimated'
                    a['origins']['friction'] = 'measured'
                    a['values']['entry_tension'] = 40.0
                    a['origins']['entry_tension'] = 'measured'
                case, _, _ = band_app.RunStore.build_case(a, p)
                got = hashlib.sha256(json.dumps(case, sort_keys=True, separators=(',', ':'))
                                     .encode()).hexdigest()
                self.assertEqual(got, digest)

    def test_short_messages_name_the_field_once(self):
        p = next(x for x in bpl.presets(EXAMPLES) if x['id'] == 'foil_mill')
        values = bpl.answers_from_case(p['case'])['values']

        def err(changes, way=None):
            with self.assertRaises(ValueError) as cm:
                bpl.case_from_answers({'values': dict(changes)}, p)
            return bpl.plain_error(cm.exception, way, dict(values, **changes))

        e = err({'exit_gauge': 80.0})
        self.assertEqual(e['question'], 'exit_gauge')
        self.assertEqual(e['text'], 'Exit gauge of the pass where the bands show: 80 µm is not '
                                    'below the entry gauge (50 µm). Check both.')
        self.assertEqual(err({'exit_gauge': 80.0}, 'setup')['text'],
                         'Exit gauge of the pass under study: 80 µm is not below the entry '
                         'gauge (50 µm). Check both.')
        self.assertEqual(err({'entry_tension': -5.0})['text'],
                         'Entry tension (stress): -5 MPa is too low. Enter 0 MPa or more.')
        self.assertEqual(err({'exit_gauge': 0.0})['text'],
                         'Exit gauge of the pass where the bands show: 0 µm is too low. Enter more '
                         'than 0 µm.')
        self.assertEqual(err({'band_width': -2.0})['text'],
                         '"How wide is one band across the strip?": -2 mm is too low. Enter more '
                         'than 0 mm.')
        # a threshold in the field's own unit, not in the engine's
        self.assertEqual(err({'youngs_modulus': 0.5})['text'],
                         'Elastic modulus of the strip: 0.5 GPa is too low. Enter 1 GPa or more.')
        for changes in ({'exit_gauge': 80.0}, {'entry_tension': -5.0}, {'friction': -0.1}):
            t = err(changes)['text']
            self.assertNotIn('>=', t)
            self.assertEqual(t.count(bpl.QUESTION_BY_ID[next(iter(changes))].wording), 1, t)
        # without the other answer's value the sentence leaves it out; another engine message
        # that starts with the field names it once too (second audit of issue 73)
        with self.assertRaises(ValueError) as cm:
            bpl.case_from_answers({'values': {'exit_gauge': 80.0}}, p)
        self.assertTrue(bpl.plain_error(cm.exception)['text'].endswith(
            'the value is not below the entry gauge. Check both.'))
        self.assertEqual(bpl.plain_error(
            ValueError('pass.width_m must be a finite number'))['text'],
            'Strip width: this is not a number. Enter a number in mm.')
        # issue 73: an engine range in SI is said in the field's own unit
        self.assertEqual(bpl.plain_error(
            ValueError('pass.width_m must be finite in (0, 10] m'))['text'],
            'Strip width: the value is outside the range. Enter more than 0 and at most 10000 mm.')

    def test_server_check_names_the_other_value(self):
        server = band_app.make_server(tempfile.mkdtemp(prefix='band-app-test-'), 0,
                                      worked_examples=EXAMPLES, engine=fake_engine, quiet=True)
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            st, out = Client(server).json('POST', '/api/case/check', {
                'preset': 'foil_mill', 'answers': {'values': {'exit_gauge': 60.0}}})
            self.assertEqual(st, 400)
            self.assertEqual(out['error']['question'], 'exit_gauge')
            self.assertTrue(out['error']['text'].endswith(
                '60 µm is not below the entry gauge (50 µm). Check both.'), out['error']['text'])
        finally:
            server.shutdown()
            th.join(timeout=30)
            server.server_close()
            server.store.stop()
            shutil.rmtree(server.store.root, ignore_errors=True)

    def test_yes_no_help_sentence_said_once(self):
        """A1: the sentence the three chips already say is gone from every help that says
        something else; it stays only where it is the whole help (a help is required). The
        question counts are those pinned in tests.test_band_app_setup."""
        left = sorted(q.id for q in bpl.QUESTIONS if 'Answer yes, no, or leave it' in q.help)
        self.assertEqual(left, ['hardening_use', 'incoming_once_per_turn', 'thermal_correction',
                                'worse_at_higher_speed', 'worse_at_thinner_gauge'])
        for qid in left:
            self.assertEqual(bpl.QUESTION_BY_ID[qid].help, bpl.YESNO_HELP.strip())
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), 29)

    def test_the_page_code(self):
        from physicroll import band_app_assets as assets
        js, css = assets.APP_JS, assets.APP_CSS
        # finding 6: one origin control in place of the three radios, same stored origins
        self.assertNotIn('data-origin=', js)
        self.assertNotIn("['preset', 'Left at the typical value']", js)
        self.assertIn("var PROV_WORD = {preset: 'typical', estimated: 'estimated', "
                      "measured: 'measured'};", js)
        self.assertIn("'Where this value comes from: ' + PROV_WORD[o]", js)
        self.assertIn('unitText(q) + provHtml(q, ctx)', js)          # at the right of the unit
        tog = js[js.index('function toggleProv('):js.index('function resetProv(')]
        self.assertIn("else { S.provBack[id] = o; n = 'measured'; }", tog)
        self.assertIn('S.answers.origins[id] = n; S.touched[id] = true;', tog)
        reset = js[js.index('function resetProv('):js.index('function alertBox(')]
        self.assertIn("S.answers.values[id] = clone(pv(id)); S.answers.origins[id] = 'preset';",
                      reset)
        self.assertIn('data-prov-reset="', js)
        self.assertEqual(js.count('class="provhelp'), 1)
        # an origin changed without the value counts as an answer given (package 3's count)
        given = js[js.index('function givenCount('):js.index('// ---', js.index(
            'function givenCount('))]
        self.assertIn('oa === ob', given)
        self.assertIn('.prov{display:inline-flex;align-items:center;min-height:32px', css)
        self.assertIn('.prov{min-height:40px', css)
        # two across: pairs by entry/exit (unwind/rewind) and by the explicit table
        self.assertIn("var m = /(^|_)entry(_|$)/.exec(id);", js)
        self.assertIn('.qpair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr)',
                      css)
        self.assertIn('.qpair{grid-template-columns:minmax(0,1fr)}', css)
        self.assertIn("qsHtml(qs, sub) + '</details>'", js)
        # "More details": one closed fold per sub-group, its state in its line
        self.assertIn("h += moreGroups('rolling', rest);", js)
        self.assertIn("h += moreGroups('mill', rest);", js)
        self.assertIn("' of ' + n + ' changed'", js)
        self.assertIn("(typ ? (n === 1 ? ', typical' : ', all typical') : ', none given')", js)
        # A3: an empty list is only its "Add" button and the hint
        lst = js[js.index('function listEditor('):js.index('function routeEstimate(')]
        self.assertLess(lst.index('if (!rows.length) { return add +'), lst.index('<thead>'))
        # E1: the input drawing is one tab stop with arrow keys inside, Escape leaves
        self.assertIn("tabindex=\"' + (k === rvOn ? '0' : '-1') + '\"", js)
        self.assertIn('function leaveDrawing(svg)', js)
        self.assertIn("if (e.key === 'Escape') { leaveDrawing(t.closest('svg'));", js)
        # D3, E6, A5, and the front-screen list on a phone (fix A1)
        self.assertIn('.typical{margin-top:.5rem', css)
        self.assertIn('.sum .btn.link{display:inline-flex;align-items:center;min-height:40px}',
                      css)
        self.assertIn('.routeedit td.lname{grid-column:1/-1;min-width:0}', css)
        # package 6 fix: on a phone one link per line, no separators
        self.assertIn('.front-ex{flex-direction:column;align-items:flex-start}\n'
                      '.front-ex .exlist{flex:none;width:100%}\n'
                      '.front-ex .exrow{flex-direction:column;align-items:flex-start;'
                      'margin-left:0}\n.front-ex .exitem::before{display:none}', css)
        # wider: each link carries its own separator, drawn before it; the one of a link that
        # starts a line falls in the list's clipped margin, so no line starts or ends with a dot
        front = js[js.index('function frontExamples()'):js.index('function presetsOfWay()')]
        self.assertIn('<span class="exitem"><button type="button" class="btn link exlink"', front)
        self.assertNotIn('class="dot"', front)
        self.assertIn(".front-ex .exlist{flex:1 1 18rem;min-width:0;overflow-x:clip}", css)
        self.assertIn(".front-ex .exrow{display:flex;flex-wrap:wrap;align-items:center;"
                      "margin-left:-1.4em}", css)
        self.assertIn(".front-ex .exitem::before{content:'·';content:'·' / '';flex:none;"
                      "width:1.4em;", css)
        # fix A3: "Back to the run" while it runs, "Back to the result" once it is done
        self.assertIn("(S.active[S.bannerBack.id] ? '>Back to the run</button>' : "
                      "'>Back to the result</button>')", js)
        self.assertIn("b.textContent = 'Back to the result';", js)
        # fix A2: the counter of the waiting view reads the mark's clock
        self.assertIn("var rs = runSeconds(run.id);", js)



class OriginGuardPr12Test(unittest.TestCase):
    """Pull request 12 review: (1) the page never leaves origin "preset" on a value other than
    the starting point's (the case takes the typical value for "preset", so the run would compute
    with a number the field does not show); (2) an answer that another answer sets (alloy_stated,
    set by the alloy or the temper) is touched, saved and restored like any answer. Walked in the
    browser before and after (the review's scripts and logs)."""

    def test_origin_preset_takes_the_typical_value(self):
        """Why the guard is needed: the same answers with "preset" compute at the typical
        value, with "estimated" (what the page now leaves after measured, edit, undo) at 900."""
        p = next(x for x in bpl.presets(EXAMPLES) if x['id'] == 'foil_mill')
        typical = bpl.answers_from_case(p['case'])['values']['exit_speed']
        self.assertNotEqual(typical, 900.0)
        speed = {}
        for origin in ('preset', 'estimated', 'measured'):
            case = bpl.case_from_answers({'values': {'exit_speed': 900.0},
                                          'origins': {'exit_speed': origin}}, p)
            speed[origin] = case['pass']['exit_speed_m_s'] * 60
        self.assertAlmostEqual(speed['preset'], typical)
        self.assertAlmostEqual(speed['estimated'], 900.0)
        self.assertAlmostEqual(speed['measured'], 900.0)

    def test_the_page_code(self):
        from physicroll import band_app_assets as assets
        js = assets.APP_JS
        guard = js[js.index('function originFor('):js.index('function setVal(')]
        self.assertIn("return o === 'preset' && Q[id] && Q[id].origin_tracked && "
                      "!same(val(id), pv(id)) ? 'estimated' : o;", guard)
        # finding 1: undoing "measured" goes through the guard; an edit forgets what "measured"
        # replaced; a restored origin goes through the guard
        tog = js[js.index('function toggleProv('):js.index('function resetProv(')]
        self.assertLess(tog.index('n = originFor(id, n);'), tog.index('S.answers.origins[id] = n;'))
        set_val = js[js.index('function setVal('):js.index('function family(')]
        self.assertIn('if (S.provBack) { delete S.provBack[id]; }', set_val)
        restore = js[js.index('function restoreUnsent('):js.index('function dropRefused(')]
        self.assertIn('S.answers.origins[k] = originFor(k, ', restore)
        # a typical mill keeps only the person's own values of steps 1 and 2 (not a "preset")
        keep = js[js.index('function setPreset('):js.index('function cycleNozzle(')]
        self.assertIn("!(Q[k].origin_tracked && (S.answers.origins[k] || 'preset') === 'preset')",
                      keep)
        # "Change the answers": a stored "preset" shows the value that run computed with
        reopen = js[js.index('function reopenRun('):js.index('function renderSummaryError(')]
        self.assertIn("=== 'preset' && !same(val(k), pv(k))) { S.answers.values[k] = "
                      "clone(pv(k)); }", reopen)
        # finding 2: alloy_stated is touched where the alloy or temper sets it, saved with the
        # answers, not counted as one more answer given, and restored as set by another answer
        self.assertIn('S.touched.alloy_stated = true;', set_val)
        persist = js[js.index('function persistNow('):js.index('function shapeOk(')]
        self.assertIn('dependent: Object.keys(S.dependent || {})', persist)
        self.assertIn('flow_estimated: pfe === true || pfe === false ? pfe : null', persist)
        given = js[js.index('function givenCount('):js.index('// ---', js.index(
            'function givenCount('))]
        self.assertIn('if (!Q[k] || (S.dependent && S.dependent[k])) { return; }', given)
        self.assertIn("(Array.isArray(saved.dependent) ? saved.dependent : []).forEach(", restore)


if __name__ == '__main__':
    unittest.main()
