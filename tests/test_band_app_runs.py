"""Connection and runs of the band app (SPEC28 package 4): one run per start request, the time a
running run has taken in the run list, deleting a run, the run list limit with the total, the
code of a refused session token and the app's icon.

The engine is a fake that answers with a committed result (``tests.test_band_app.fake_engine``)
or a gate a test holds (``tests_browser.fixtures.GateEngine``), so no physics is computed here.
Software verification of the local interface only.
"""
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest
from unittest import mock

from physicroll import band_app
from tests.test_band_app import Client, EXAMPLES, FAST_PRESET, fake_engine
from tests_browser.fixtures import GateEngine


def make_meta(root, run_id, created, status='done', base=None, name=None):
    """A stored run of the smallest form the run store reads (``meta.json`` only)."""
    folder = Path(root) / run_id
    folder.mkdir()
    meta = {'id': run_id, 'created': created, 'status': status, 'profile': 'quick',
            'profile_label': 'Quick', 'name': name or f'run {run_id[:6]}', 'elapsed_s': 1.0,
            'base_run_id': base, 'changes': [], 'leaders': [], 'trust': None, 'error': None,
            'way_in': 'causes', 'summary_error': 'no summary in this test'}
    (folder / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')
    (folder / 'report.html').write_text('<p>report</p>', encoding='utf-8')
    return meta


def hexid(i):
    return f'{i:032x}'


class Server:
    """One app on a scratch runs folder (start, stop, start again on the same folder)."""

    def __init__(self, root, engine):
        self.root, self.engine = Path(root), engine
        self.server = self.thread = self.client = None

    def start(self):
        self.server = band_app.make_server(self.root, 0, worked_examples=EXAMPLES,
                                           engine=self.engine, quiet=True)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = Client(self.server)
        return self

    def stop(self):
        if self.server is None:
            return
        self.server.shutdown()
        self.thread.join(timeout=30)
        self.server.server_close()
        self.server.store.stop()
        self.server = None


class RunsCase(unittest.TestCase):
    engine = staticmethod(fake_engine)

    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix='band-app-runs-'))
        self.root = self.base / 'runs'
        self.root.mkdir()
        self.prepare()
        self.app = Server(self.root, self.engine).start()

    def prepare(self):
        """Hook: stored runs before the app starts."""

    def tearDown(self):
        self.app.stop()
        shutil.rmtree(self.base, ignore_errors=True)

    @property
    def client(self):
        return self.app.client

    @property
    def store(self):
        return self.app.server.store

    def meta_preset(self, pid=FAST_PRESET):
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)
        return next(p for p in meta['presets'] if p['id'] == pid)

    def start_body(self, **extra):
        p = self.meta_preset()
        return dict({'preset': p['id'], 'answers': p['answers'], 'profile': 'quick'}, **extra)

    def wait(self, run_id, timeout=60):
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            st, out = self.client.json('GET', f'/api/runs/{run_id}')
            self.assertEqual(st, 200)
            if out['run']['status'] not in ('queued', 'running'):
                return out['run']
            time.sleep(0.02)
        self.fail(f'run {run_id} did not finish')


class StartOnceTest(RunsCase):
    """4.3: a start request carries a ``request_id``; a repeat starts nothing."""

    def test_repeated_request_id_starts_one_run(self):
        body = self.start_body(request_id='abcDEF012-_xyz')
        st1, one = self.client.json('POST', '/api/runs', body)
        st2, two = self.client.json('POST', '/api/runs', body)
        self.assertEqual((st1, st2), (202, 202))
        self.assertEqual(one['id'], two['id'])
        self.assertEqual(len(self.store.list()), 1)
        # another id is another run; no id at all keeps today's behaviour
        st, three = self.client.json('POST', '/api/runs', self.start_body(request_id='x' * 12))
        st, four = self.client.json('POST', '/api/runs', self.start_body())
        self.assertEqual(len({one['id'], three['id'], four['id']}), 3)
        for rid in (one['id'], three['id'], four['id']):
            self.wait(rid)

    def test_repeats_sent_at_once_start_one_run(self):
        body = self.start_body(request_id='same-id-from-two-tabs')
        out, threads = [], []
        for _ in range(4):
            t = threading.Thread(target=lambda: out.append(
                self.client.json('POST', '/api/runs', body)))
            threads.append(t)
            t.start()
        for t in threads:
            t.join(60)
        self.assertEqual([st for st, _ in out], [202] * 4)
        self.assertEqual(len({o['id'] for _, o in out}), 1)
        self.assertEqual(len(self.store.list()), 1)
        self.wait(out[0][1]['id'])

    def test_rerun_and_variant_repeats_start_one_run(self):
        st, base = self.client.json('POST', '/api/runs', self.start_body())
        self.wait(base['id'])
        for path, body in (('rerun', {'profile': 'quick', 'request_id': 'rerun-request-1'}),
                           ('variant', {'changes': {'exit_speed': 400.0}, 'kind': 'what_if',
                                        'request_id': 'variant-request-1'})):
            with self.subTest(route=path):
                n = len(self.store.list())
                st1, a = self.client.json('POST', f"/api/runs/{base['id']}/{path}", body)
                st2, b = self.client.json('POST', f"/api/runs/{base['id']}/{path}", body)
                self.assertEqual((st1, st2, a['id']), (202, 202, b['id']))
                self.assertEqual(len(self.store.list()), n + 1)
                self.wait(a['id'])

    def test_refused_start_is_not_remembered_and_bad_ids_refused(self):
        p = self.meta_preset()
        bad = {'preset': 'no such preset', 'answers': p['answers'], 'request_id': 'retry-me-1'}
        st, out = self.client.json('POST', '/api/runs', bad)
        self.assertEqual(st, 400)
        st, out = self.client.json('POST', '/api/runs', self.start_body(request_id='retry-me-1'))
        self.assertEqual(st, 202)                  # the retry with good answers starts the run
        self.wait(out['id'])
        for rid in ('short', 'x' * 65, 'a/b/c/d/e/f', 12345678, ['abcdefgh'], 'abc def gh'):
            with self.subTest(request_id=rid):
                st, out = self.client.json('POST', '/api/runs', self.start_body(request_id=rid))
                self.assertEqual(st, 400)
                self.assertEqual(out['error']['text'], band_app.REQUEST_ID_TEXT)
        self.assertEqual(len(self.store.list()), 1)

    def test_only_the_last_100_ids_are_kept(self):
        store = self.store
        for i in range(band_app.REQUESTS_KEPT + 5):
            store.start_once(f'request-{i:04d}', lambda i=i: hexid(i))
        self.assertEqual(len(store.requests), band_app.REQUESTS_KEPT)
        self.assertEqual(store.start_once('request-0104', lambda: 'new'), hexid(104))
        self.assertEqual(store.start_once('request-0000', lambda: 'new'), 'new')


class RunningMarkTest(RunsCase):
    """4.4: the run list gives a running run's time so far, as the status does."""
    engine = None

    def setUp(self):
        self.gate = GateEngine('bearing-order-demo')
        self.gate.hold()
        self.engine = self.gate
        super().setUp()

    def tearDown(self):
        self.gate.release()
        super().tearDown()

    def test_elapsed_is_a_number_in_the_list(self):
        st, out = self.client.json('POST', '/api/runs', self.start_body())
        self.assertTrue(self.gate.entered.wait(30))
        time.sleep(0.3)
        st, listed = self.client.json('GET', '/api/runs')
        run = next(r for r in listed['runs'] if r['id'] == out['id'])
        self.assertEqual(run['status'], 'running')
        self.assertIsInstance(run['elapsed_s'], (int, float))
        self.assertGreaterEqual(run['elapsed_s'], 0.3)
        self.assertNotIn('started_monotonic', run)
        st, status = self.client.json('GET', f"/api/runs/{out['id']}")
        self.assertGreaterEqual(status['run']['elapsed_s'], run['elapsed_s'])
        # 4.7: a running run cannot be deleted; a waiting one neither
        st, second = self.client.json('POST', '/api/runs', self.start_body())
        self.assertEqual(self.store.get(second['id'])['status'], 'queued')
        for rid in (out['id'], second['id']):
            st, refused = self.client.json('POST', f'/api/runs/{rid}/delete', {})
            self.assertEqual(st, 409)
            self.assertEqual(refused['error']['text'], band_app.DELETE_BUSY_TEXT)
            self.assertTrue((self.root / rid / 'meta.json').is_file())
        self.gate.release()
        for rid in (out['id'], second['id']):
            self.wait(rid)
        st, _ = self.client.json('POST', f"/api/runs/{out['id']}/delete", {})
        self.assertEqual(st, 200)


class DeleteTest(RunsCase):
    """4.7: delete one run; only its folder goes; refused ids; the store forgets it."""

    def prepare(self):
        self.done = make_meta(self.root, hexid(0xa1), '2026-01-01T00:00:01+00:00')['id']
        self.child = make_meta(self.root, hexid(0xa2), '2026-01-01T00:00:02+00:00',
                               base=self.done)['id']
        self.failed = make_meta(self.root, hexid(0xa3), '2026-01-01T00:00:03+00:00',
                                status='failed')['id']
        self.left = make_meta(self.root, hexid(0xa4), '2026-01-01T00:00:04+00:00',
                              status='running')['id']        # interrupted at start
        # a folder beside the runs folder, and one in it with a name that is not a run id
        self.beside = self.base / self.done
        self.beside.mkdir()
        (self.beside / 'keep.txt').write_text('beside the runs folder', encoding='utf-8')
        self.other = self.root / 'notes'
        self.other.mkdir()
        (self.other / 'keep.txt').write_text('not a run', encoding='utf-8')

    def test_delete_removes_only_its_folder_and_survives_a_restart(self):
        st, out = self.client.json('POST', f'/api/runs/{self.done}/delete', {})
        self.assertEqual((st, out), (200, {'ok': True, 'id': self.done}))
        self.assertFalse((self.root / self.done).exists())
        self.assertEqual(sorted(p.name for p in self.root.iterdir()),
                         sorted([self.child, self.failed, self.left, 'notes']))
        self.assertTrue((self.beside / 'keep.txt').is_file())
        self.assertTrue((self.other / 'keep.txt').is_file())
        st, out = self.client.json('GET', f'/api/runs/{self.done}')
        self.assertEqual(st, 404)
        st, out = self.client.json('GET', f'/api/runs/{self.done}/report.html')
        self.assertEqual(st, 404)
        st, listed = self.client.json('GET', '/api/runs')
        ids = [r['id'] for r in listed['runs']]
        self.assertNotIn(self.done, ids)
        self.assertEqual(listed['total'], 3)
        # the run made from it stays, marked; its own files are untouched
        child = next(r for r in listed['runs'] if r['id'] == self.child)
        self.assertTrue(child['base_deleted'])
        self.assertTrue(self.store.get(self.child)['base_deleted'])
        # failed and interrupted runs can be deleted too
        for rid in (self.failed, self.left):
            self.assertIn(self.store.get(rid)['status'], ('failed', 'interrupted'))
            st, _ = self.client.json('POST', f'/api/runs/{rid}/delete', {})
            self.assertEqual(st, 200)
        # a restarted app does not list them
        self.app.stop()
        self.app.start()
        st, listed = self.client.json('GET', '/api/runs')
        self.assertEqual([r['id'] for r in listed['runs']], [self.child])
        self.assertEqual(listed['total'], 1)

    def test_bad_ids_are_refused_and_nothing_is_removed(self):
        before = sorted(p.name for p in self.root.iterdir())
        for rid in ('notes', '..', self.done.upper(), self.done + '0', self.done[:-1],
                    '%2e%2e', hexid(9), '%20' + self.done):
            with self.subTest(run_id=rid):
                st, out = self.client.json('POST', f'/api/runs/{rid}/delete', {})
                self.assertEqual(st, 404)
        st, out = self.client.json('POST', '/api/runs/../' + self.done + '/delete', {})
        self.assertIn(st, (403, 404))
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), before)
        self.assertTrue((self.beside / 'keep.txt').is_file())
        with self.assertRaises(band_app.RequestError):
            self.store.delete('../' + self.done)

    def test_delete_has_the_same_guards_as_every_writing_route(self):
        rid = self.done
        for kw, status in (({'token': False}, 403), ({'token': 'stale'}, 403),
                           ({'raw': b'{}', 'ctype': 'text/plain'}, 415),
                           ({'headers': {'Origin': 'http://evil.example'}}, 403)):
            with self.subTest(**{k: str(v) for k, v in kw.items()}):
                body = None if 'raw' in kw else {}
                resp, payload = self.client.request('POST', f'/api/runs/{rid}/delete', body, **kw)
                self.assertEqual(resp.status, status)
        resp, _ = Client(self.app.server, host='evil.example:80').request(
            'POST', f'/api/runs/{rid}/delete', {})
        self.assertEqual(resp.status, 403)
        resp, _ = self.client.request('GET', f'/api/runs/{rid}/delete')
        self.assertEqual(resp.status, 404)            # a GET deletes nothing
        self.assertTrue((self.root / rid / 'meta.json').is_file())

    def test_a_folder_in_use_is_refused_and_kept(self):
        with mock.patch.object(Path, 'rename', side_effect=PermissionError('in use')):
            st, out = self.client.json('POST', f'/api/runs/{self.done}/delete', {})
        self.assertEqual(st, 409)
        self.assertEqual(out['error']['text'], band_app.DELETE_IN_USE_TEXT)
        self.assertTrue((self.root / self.done / 'meta.json').is_file())
        self.assertEqual(self.store.get(self.done)['status'], 'done')

    def test_a_half_removed_delete_is_finished_at_the_next_start(self):
        with mock.patch.object(shutil, 'rmtree', side_effect=OSError('busy')):
            st, _ = self.client.json('POST', f'/api/runs/{self.done}/delete', {})
        self.assertEqual(st, 200)
        trash = [p for p in self.root.iterdir() if p.name.startswith(band_app.TRASH_PREFIX)]
        self.assertEqual(len(trash), 1)
        self.app.stop()
        self.app.start()
        self.assertEqual([p for p in self.root.iterdir()
                          if p.name.startswith(band_app.TRASH_PREFIX)], [])
        self.assertNotIn(self.done, [r['id'] for r in self.store.list()])

    @unittest.skipIf(os.name == 'nt', 'symbolic links need extra rights on Windows')
    def test_a_linked_run_folder_is_unlinked_not_followed(self):
        target = self.base / 'elsewhere'
        target.mkdir()
        make_meta(target, hexid(7), '2026-01-01T00:00:07+00:00')
        os.symlink(target / hexid(7), self.root / hexid(7))
        self.app.stop()
        self.app.start()
        self.assertEqual(self.store.get(hexid(7))['status'], 'done')
        st, _ = self.client.json('POST', f'/api/runs/{hexid(7)}/delete', {})
        self.assertEqual(st, 200)
        self.assertFalse(os.path.lexists(self.root / hexid(7)))
        self.assertTrue((target / hexid(7) / 'meta.json').is_file())   # the target stays
        self.assertEqual([p for p in self.root.iterdir()
                          if p.name.startswith(band_app.TRASH_PREFIX)], [])


class ListLimitTest(RunsCase):
    """4.7 (O10): the newest 100 runs with the total; ``?limit=`` up to 1000; the status
    poll and the expected time do not copy every record."""
    N = 140

    def prepare(self):
        for i in range(self.N):
            make_meta(self.root, hexid(i + 1), f'2026-01-01T00:{i // 60:02d}:{i % 60:02d}+00:00')

    def test_limit_and_total(self):
        st, out = self.client.json('GET', '/api/runs')
        self.assertEqual(st, 200)
        self.assertEqual((len(out['runs']), out['total']), (band_app.RUNS_LISTED, self.N))
        self.assertEqual(out['runs'][0]['id'], hexid(self.N))            # newest first
        self.assertEqual(out['runs'][-1]['id'], hexid(self.N - band_app.RUNS_LISTED + 1))
        for query, n in (('?limit=1', 1), ('?limit=5', 5), ('?limit=1000', self.N),
                         ('?limit=5000', self.N)):
            st, out = self.client.json('GET', '/api/runs' + query)
            self.assertEqual((st, len(out['runs']), out['total']), (200, n, self.N), query)
        for query in ('?limit=0', '?limit=-3', '?limit=abc', '?limit=1.5', '?limit=',
                      '?limit=2&limit=3', '?limit=99999999999'):
            st, out = self.client.json('GET', '/api/runs' + query)
            self.assertEqual(st, 400, query)
            self.assertEqual(out['error']['text'], band_app.LIMIT_TEXT)

    def test_status_and_estimate_copy_one_record(self):
        rid = hexid(3)
        calls = []
        real = band_app.copy.deepcopy

        def counting(x, *a, **k):
            calls.append(1)
            return real(x, *a, **k)
        with mock.patch.object(band_app.copy, 'deepcopy', counting):
            st, out = self.client.json('GET', f'/api/runs/{rid}')
            self.store.estimate(dict(self.store.get(rid), id=hexid(999)))
        self.assertEqual(st, 200)
        self.assertLessEqual(len(calls), 2)


class TokenAndIconTest(RunsCase):

    def test_refused_token_carries_its_code(self):
        for method, path, body in (('GET', '/api/meta', None), ('GET', '/api/runs', None),
                                   ('POST', '/api/case/check', {}),
                                   ('POST', '/api/runs', {})):
            for token in (False, 'stale'):
                with self.subTest(path=path, token=token):
                    st, out = self.client.json(method, path, body, token=token)
                    self.assertEqual(st, 403)
                    self.assertEqual(out['error']['code'], 'token')
                    self.assertEqual(out['error']['text'], band_app.TOKEN_TEXT)
        # a wrong host is refused without the code (no reload can fix it)
        st, out = Client(self.app.server, host='evil.example:80').json('GET', '/api/meta')
        self.assertEqual(st, 403)
        self.assertNotIn('code', out['error'])
        # other refusals carry no code
        st, out = self.client.json('GET', f'/api/runs/{hexid(5)}')
        self.assertEqual(st, 404)
        self.assertNotIn('code', out['error'])

    def test_icon(self):
        for method in ('GET', 'HEAD'):
            resp, body = self.client.request(method, '/favicon.ico', token=False)
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.getheader('Content-Type'), 'image/x-icon')
            self.assertEqual(resp.getheader('Cache-Control'), band_app.ICON_CACHE)
            self.assertEqual(resp.getheader('X-Content-Type-Options'), 'nosniff')
            if method == 'GET':
                self.assertEqual(body[:4], b'\x00\x00\x01\x00')        # an icon file
                self.assertEqual(body, band_app.ICON_PATH.read_bytes())
                self.assertLess(len(body), 16384)
        resp, _ = Client(self.app.server, host='evil.example:80').request(
            'GET', '/favicon.ico', token=False)
        self.assertEqual(resp.status, 403)
        # the other pages keep their no-store rule
        resp, _ = self.client.request('GET', '/', token=False)
        self.assertEqual(resp.getheader('Cache-Control'), 'no-store')

    def test_icon_ships_with_the_package(self):
        root = Path(band_app.__file__).resolve().parents[1]
        text = (root / 'pyproject.toml').read_text(encoding='utf-8')
        self.assertIn('"_resources/app/*.ico"', text)
        self.assertEqual(band_app.ICON_PATH.parent.parent.name, '_resources')


if __name__ == '__main__':
    unittest.main()
