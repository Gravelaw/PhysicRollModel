"""The contract of the band app's page (SPEC28 package 3): four JSON Schemas (Draft 2020-12)
for the calls the page uses (the plain summary of a run, ``/api/meta``, the input check, the run
status), the version rule, and the page refusing a summary it cannot read.

The schemas are data (``physicroll/_resources/schemas/band-app-*-v1.schema.json``); the app never
reads them and needs no validator. The validating tests use ``jsonschema`` where it is installed
(CI installs it) and are skipped without it, as ``tests/test_run_contract.py`` is; the version
rule's own tests (names, revisions, the page's constants) run everywhere. Software verification
of the interface only.
"""
import copy
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

try:
    from jsonschema import Draft202012Validator
except ImportError:  # The app and the standard-library tests do not require jsonschema.
    Draft202012Validator = None

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from tests.test_band_app import Client
from tests.test_band_plain import all_results
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / 'physicroll' / '_resources' / 'schemas'
NAMES = ('summary', 'meta', 'check', 'run', 'runs', 'delete',   # runs, delete: SPEC28 package 4
         'client-error',                                     # SPEC28 package 5
         'alive', 'open-folder', 'quit',                     # SPEC28 package 7 (desktop mode)
         'sheet-read',                                       # SPEC28 package 7b
         'view', 'compare')                                  # SPEC28 package 9
REVISIONS = {'summary': 17, 'meta': 7, 'check': 5, 'run': 5, 'runs': 3, 'delete': 1,
             'client-error': 1, 'alive': 1, 'open-folder': 1, 'quit': 1, 'sheet-read': 2,
             'view': 1, 'compare': 2}                     # SPEC28 package 9: summary, meta, run,
#                                                           runs; the view and compare routes;
#                                                           package 10: summary, meta;
#                                                           SPEC29 package 18: summary 5 (the
#                                                           thin and doubled views), check 3
#                                                           (the product gauge's floor mark);
#                                                           package 19: meta 5 (typical headers); issue 97: meta 6 (mill places), run 5 (stage);
#                                                           issue 88, family 9: meta 7 (help_more);
#                                                           SPEC30 package 10: summary 6 (the
#                                                           other backup roll, the flat rolls);
#                                                           package 11: summary 7 (between the
#                                                           passes), check 4 (the packing share);
#                                                           package 12: summary 8 (the one-sided
#                                                           part), check 5 (the header's feed);
#                                                           issue 95: summary 9 (what changed
#                                                           before it started); rank 2: summary
#                                                           10, run 4, runs 3 (holes and edge
#                                                           faults)
SETUP_DEMOS = {name for name, (_, way) in fixtures.DEMOS.items() if way == 'setup'}
REFUSAL = 'This run was made by another version of the app. Its report and files are below.'
NEEDS_VALIDATOR = unittest.skipIf(Draft202012Validator is None,
                                  'optional JSON Schema validator unavailable')


def load(name):
    return json.loads((SCHEMAS / f'band-app-{name}-v1.schema.json').read_text(encoding='utf-8'))


def page_reads():
    """The page's ``SUMMARY_READS`` constant (``01_core.js``), from the built script."""
    m = re.search(r"var SUMMARY_READS = (\{[^}]*\});", assets.APP_JS)
    return json.loads(m.group(1).replace("'", '"'))


class VersionRule(unittest.TestCase):
    """Runs without jsonschema: the names and revisions agree everywhere."""

    def test_schema_files_are_json_with_the_rule(self):
        for name in NAMES:
            with self.subTest(name=name):
                s = load(name)
                self.assertEqual(s['$schema'], 'https://json-schema.org/draft/2020-12/schema')
                self.assertTrue(s['$id'].endswith(f'/band-app-{name}-v1.schema.json'))
                self.assertIsInstance(s['x-schema-revision'], int)
                self.assertIn('adding a key raises the revision by one', s['description'])
                self.assertIn('makes a new name', s['description'])
                self.assertEqual(s['x-schema-revision'], REVISIONS[name])

    def test_summary_name_and_revision_agree(self):
        s = load('summary')
        self.assertEqual(s['properties']['schema']['const'], bpl.SCHEMA)
        self.assertEqual(s['x-schema-revision'], bpl.SCHEMA_REVISION)
        self.assertEqual(page_reads(), {bpl.SCHEMA: bpl.SCHEMA_REVISION})
        self.assertIn(REFUSAL, assets.APP_JS)

    def test_every_summary_carries_name_and_revision(self):
        for name, r in all_results().items():
            if name in SETUP_DEMOS:
                r['path'] = 'setup'
            with self.subTest(result=name):
                out = bpl.plain_summary(r)
                self.assertEqual((out['schema'], out['schema_revision']),
                                 (bpl.SCHEMA, bpl.SCHEMA_REVISION))

    def test_page_reads_a_summary_by_name_and_revision(self):
        """``summaryReadable`` of the built page, run by Node (skipped without it)."""
        node = shutil.which('node')
        if node is None:
            self.skipTest('node is not installed')
        js = assets.APP_JS
        code = js[js.index('var SUMMARY_READS = '):js.index('function api(')]
        cases = [({'schema': bpl.SCHEMA}, True),                        # stored before rev. 1
                 ({'schema': bpl.SCHEMA, 'schema_revision': 1}, True),
                 ({'schema': bpl.SCHEMA, 'schema_revision': 2}, True),    # SPEC28 package 8
                 ({'schema': bpl.SCHEMA, 'schema_revision': 3}, True),    # SPEC28 package 9
                 ({'schema': bpl.SCHEMA, 'schema_revision': 4}, True),    # SPEC28 package 10
                 ({'schema': bpl.SCHEMA, 'schema_revision': 5}, True),    # SPEC29 package 18
                 ({'schema': bpl.SCHEMA, 'schema_revision': 6}, True),    # SPEC30 package 10
                 ({'schema': bpl.SCHEMA, 'schema_revision': 7}, True),    # SPEC30 package 11
                 ({'schema': bpl.SCHEMA, 'schema_revision': 8}, True),    # SPEC30 package 12
                 ({'schema': bpl.SCHEMA, 'schema_revision': 9}, True),    # issue 95
                 ({'schema': bpl.SCHEMA, 'schema_revision': 10}, True),   # issue 95, rank 2
                 ({'schema': bpl.SCHEMA, 'schema_revision': 11}, True),   # issue 88, family 3
                 ({'schema': bpl.SCHEMA, 'schema_revision': 12}, True),   # issue 88, family 4
                 ({'schema': bpl.SCHEMA, 'schema_revision': 13}, True),   # issue 88, family 5
                 ({'schema': bpl.SCHEMA, 'schema_revision': 14}, True),   # issue 88, family 7
                 ({'schema': bpl.SCHEMA, 'schema_revision': 15}, True),   # issue 88, family 6
                 ({'schema': bpl.SCHEMA, 'schema_revision': 16}, True),   # issue 88, family 10
                 ({'schema': bpl.SCHEMA, 'schema_revision': 17}, True),   # the council review
                 ({'schema': bpl.SCHEMA, 'schema_revision': 18}, False),  # a newer app's
                 ({'schema': bpl.SCHEMA, 'schema_revision': 0}, False),
                 ({'schema': bpl.SCHEMA, 'schema_revision': 1.5}, False),
                 ({'schema': bpl.SCHEMA, 'schema_revision': None}, False),
                 ({'schema': bpl.SCHEMA, 'schema_revision': '1'}, False),
                 ({'schema': 'physicroll.band_plain.v9', 'schema_revision': 1}, False),
                 ({'schema': 'constructor'}, False), ({'schema': '__proto__'}, False),
                 ({}, False), (None, False), ([], False)]
        script = code + 'console.log(JSON.stringify(%s.map(summaryReadable)));' % json.dumps(
            [c for c, _ in cases])
        out = subprocess.run([node, '-e', script], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [ok for _, ok in cases])


@NEEDS_VALIDATOR
class Contract(unittest.TestCase):
    """The ten committed demos through the app's own run store (as the browser fixtures are
    made), served by the app; every call the page makes validates."""

    @classmethod
    def setUpClass(cls):
        cls.v = {}
        for name in NAMES:
            schema = load(name)
            Draft202012Validator.check_schema(schema)
            cls.v[name] = Draft202012Validator(schema)
        cls.root = Path(tempfile.mkdtemp(prefix='band-app-schema-'))
        cls.ids = fixtures.build_runs(cls.root)
        cls.gate = fixtures.GateEngine('bearing-order-demo')
        cls.gate.release()
        cls.server = band_app.make_server(cls.root, 0, worked_examples=fixtures.worked_examples(),
                                          engine=cls.gate, quiet=True)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.client = Client(cls.server)

    @classmethod
    def tearDownClass(cls):
        cls.gate.release()
        cls.server.shutdown()
        cls.thread.join(timeout=30)
        cls.server.server_close()
        cls.server.store.stop()
        shutil.rmtree(cls.root, ignore_errors=True)

    def valid(self, name, data):
        errors = sorted(self.v[name].iter_errors(data), key=lambda e: list(e.absolute_path))
        self.assertEqual([f'{list(e.absolute_path)}: {e.message[:200]}' for e in errors], [])

    def invalid(self, name, data, why):
        self.assertFalse(self.v[name].is_valid(data), why)

    def status(self, run_id):
        st, out = self.client.json('GET', f'/api/runs/{run_id}')
        self.assertEqual(st, 200)
        return out

    def wait(self, run_id, timeout=60):
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            out = self.status(run_id)
            if out['run']['status'] not in ('queued', 'running'):
                return out
            time.sleep(0.02)
        self.fail(f'run {run_id} did not finish')

    # ------------------------------------------------------------------ summary
    def test_stored_demo_runs_and_their_summaries_validate(self):
        for demo in fixtures.DEMOS:
            with self.subTest(demo=demo):
                out = self.status(self.ids[demo])
                self.assertEqual(out['run']['status'], 'done')
                self.valid('run', out)
                self.valid('summary', out['summary'])
                self.assertIn('profile', out['summary'])          # the run store's key
                self.assertEqual(demo in SETUP_DEMOS, 'sensitivity_offer' in out['summary'])

    def test_dry_run_like_and_sensor_results_validate(self):
        for name, r in all_results().items():
            if name in SETUP_DEMOS:
                r['path'] = 'setup'
            with self.subTest(result=name):
                self.valid('summary', bpl.plain_summary(r))

    def test_a_variant_summary_with_its_comparison_validates(self):
        st, out = self.client.json('POST', f"/api/runs/{self.ids['bearing-order-demo']}/rerun",
                                   {'profile': 'quick'})
        self.assertEqual(st, 202)
        done = self.wait(out['id'])
        self.assertIsInstance(done['summary']['compared_with_base'], dict)
        self.valid('run', done)
        self.valid('summary', done['summary'])

    def test_view_and_compare_replies_validate(self):
        """SPEC28 package 9: the set-up view kept on a run (and the run record with it), two
        cause-finding runs compared, and their refusals."""
        rid = self.ids['setup-check-demo']
        st, out = self.client.json('POST', f'/api/runs/{rid}/view', {'setup_view': 'route'})
        self.assertEqual(st, 200)
        self.valid('view', out)
        self.valid('run', self.status(rid))
        self.assertEqual(self.status(rid)['run']['view_pref'], 'route')
        st, runs = self.client.json('GET', '/api/runs')
        self.valid('runs', runs)
        st, bad = self.client.json('POST', f'/api/runs/{rid}/view', {'setup_view': 'all'})
        self.assertEqual(st, 400)
        self.valid('view', bad)
        self.invalid('view', {'ok': True, 'id': rid, 'view_pref': 'all'}, 'another view')
        pair = [self.ids['bearing-order-demo'], self.ids['thin-gauge-chatter-demo']]
        st, out = self.client.json('POST', '/api/compare', {'runs': pair})
        self.assertEqual(st, 200)
        self.valid('compare', out)
        st, bad = self.client.json('POST', '/api/compare', {'runs': [pair[0], rid]})
        self.assertEqual(st, 409)
        self.valid('compare', bad)
        self.invalid('compare', {'ok': True, 'runs': pair[:1], 'comparison': out['comparison']},
                     'one run')

    def test_the_summary_schema_bites(self):
        cause = self.status(self.ids['bearing-order-demo'])['summary']
        setup = self.status(self.ids['setup-check-demo'])['summary']
        schema = load('summary')
        for label, good, required in (
                # issue 95 (rank 2): the band summary's keys are the branch without fault_kind
                ('causes', cause, schema['required'] + schema['else']['else']['required']),
                ('setup', setup, schema['required'] + schema['then']['required'])):
            for key in required:
                with self.subTest(path=label, missing=key):
                    bad = copy.deepcopy(good)
                    del bad[key]
                    self.invalid('summary', bad, f'a {label} summary without {key!r}')
            with self.subTest(path=label, case='retyped'):
                bad = copy.deepcopy(good)
                bad['headline'] = bad['headline']['text']
                self.invalid('summary', bad, 'a retyped key')
            with self.subTest(path=label, case='unknown top-level key'):
                self.invalid('summary', dict(good, not_in_the_schema=1),
                             'a top-level key the schema does not name')
            with self.subTest(path=label, case='another name'):
                self.invalid('summary', dict(good, schema='physicroll.band_plain.v9'), 'v9')
            with self.subTest(path=label, case='stored before the revision existed'):
                old = copy.deepcopy(good)
                del old['schema_revision']
                self.valid('summary', old)
            with self.subTest(path=label, case='a key added inside a view'):
                view = 'gauge_view' if label == 'causes' else 'setup_view'
                more = copy.deepcopy(good)
                more[view]['added_later'] = [1, 2]
                self.valid('summary', more)
                del more[view]['available']
                self.invalid('summary', more, 'a view without "available"')
        # a schema that lost one required key no longer catches the summary missing it
        loose = copy.deepcopy(schema)
        loose['required'].remove('headline')
        bad = copy.deepcopy(cause)
        del bad['headline']
        self.assertTrue(Draft202012Validator(loose).is_valid(bad))

    # ------------------------------------------------------------------ meta
    def test_meta_validates(self):
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)
        self.valid('meta', meta)
        desktop = band_app.page_meta(self.server.store, {
            'version': '0', 'build': None, 'data_folder_name': 'PhysicRoll',
            'window': 'browser', 'other': 'not passed on'})
        self.valid('meta', desktop)
        for key in ('questions', 'presets', 'ways_in'):
            with self.subTest(missing=key):
                bad = dict(meta)
                del bad[key]
                self.invalid('meta', bad, f'meta without {key!r}')
        self.invalid('meta', dict(meta, weak_nozzle_level='0.5'), 'a retyped key')

    # ------------------------------------------------------------------ check
    def test_check_replies_validate(self):
        preset = 'example_bearing_order'
        st, meta = self.client.json('GET', '/api/meta')
        answers = next(p for p in meta['presets'] if p['id'] == preset)['answers']
        st, ok = self.client.json('POST', '/api/case/check', {'preset': preset,
                                                              'answers': answers})
        self.assertEqual(st, 200)
        self.valid('check', ok)
        st, refused = self.client.json('POST', '/api/case/check', {'preset': 'no such preset',
                                                                   'answers': answers})
        self.assertEqual(st, 400)
        self.valid('check', refused)
        bad = dict(ok)
        del bad['model_key']
        self.invalid('check', bad, 'a check reply without its model key')

    # ------------------------------------------------------------------ run status
    def test_failed_and_interrupted_runs_validate(self):
        for key in ('failed', 'interrupted'):
            with self.subTest(run=key):
                out = self.status(self.ids[key])
                self.assertEqual(out['run']['status'], key)
                self.valid('run', out)

    def test_waiting_and_done_status_validate(self):
        st, meta = self.client.json('GET', '/api/meta')
        p = next(x for x in meta['presets'] if x['id'] == 'example_bearing_order')
        self.gate.hold()
        try:
            st, out = self.client.json('POST', '/api/runs', {
                'preset': p['id'], 'answers': p['answers'], 'profile': 'quick'})
            self.assertEqual(st, 202)
            self.assertTrue(self.gate.entered.wait(30))
            waiting = self.status(out['id'])
            self.assertEqual(waiting['run']['status'], 'running')
            self.valid('run', waiting)
            self.invalid('run', {k: v for k, v in waiting.items() if k != 'estimate'},
                         'a waiting run without its expected time')
            self.assertEqual(waiting['stage']['index'], 0)
            self.invalid('run', {k: v for k, v in waiting.items() if k != 'stage'},
                         'a waiting run without its stages')
        finally:
            self.gate.release()
        done = self.wait(out['id'])
        self.valid('run', done)
        self.valid('summary', done['summary'])
        self.invalid('run', dict(done, estimate={'text': 'x'}), 'a done run with an estimate')
        self.invalid('run', dict(done, stage=None), 'a done run with stages')
        bad = copy.deepcopy(done)
        bad['run']['id'] = '../x'
        self.invalid('run', bad, 'a run id that is not 32 hex digits')

    # ------------------------------------------------------------------ SPEC28 package 4
    def test_meta_revision_2_product_required(self):
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(meta['setup_words']['product_required'], bpl.PRODUCT_REQUIRED_TEXT)
        self.valid('meta', meta)
        self.invalid('meta', dict(meta, setup_words=dict(meta['setup_words'],
                                                          product_required=1)), 'retyped')

    def test_run_list_validates(self):
        st, out = self.client.json('GET', '/api/runs')
        self.assertEqual(st, 200)
        self.valid('runs', out)
        self.assertGreaterEqual(out['total'], len(fixtures.DEMOS) + 2)
        st, one = self.client.json('GET', '/api/runs?limit=1')
        self.valid('runs', one)
        self.assertEqual((len(one['runs']), one['total']), (1, out['total']))
        for key in ('runs', 'total'):
            self.invalid('runs', {k: v for k, v in out.items() if k != key}, f'without {key}')
        self.invalid('runs', dict(out, total='3'), 'a retyped total')

    def test_delete_and_token_refusals_validate(self):
        st, out = self.client.json('POST', f"/api/runs/{self.ids['bearing-order-demo']}/rerun",
                                   {'profile': 'quick'})
        made = self.wait(out['id'])['run']
        self.assertFalse(made['base_deleted'])
        self.valid('run', self.status(made['id']))
        st, gone = self.client.json('POST', f"/api/runs/{made['id']}/delete", {})
        self.assertEqual(st, 200)
        self.valid('delete', gone)
        st, again = self.client.json('POST', f"/api/runs/{made['id']}/delete", {})
        self.assertEqual(st, 404)
        self.valid('delete', again)
        st, refused = self.client.json('POST', f"/api/runs/{made['id']}/delete", {},
                                       token='stale')
        self.assertEqual((st, refused['error']['code']), (403, 'token'))
        self.valid('delete', refused)
        self.valid('check', refused)
        self.invalid('delete', {'ok': True, 'id': '../x'}, 'a bad id')
        self.invalid('check', {'error': {'text': 'x', 'code': 'other'}}, 'an unknown code')

    # ------------------------------------------------------------------ SPEC28 package 5
    def test_client_error_replies_validate(self):
        st, out = self.client.json('POST', '/api/client-error',
                                   {'kind': 'part', 'message': 'x', 'part': 'The shortlist'})
        self.assertEqual((st, out), (200, {'logged': True}))
        self.valid('client-error', out)
        st, bad = self.client.json('POST', '/api/client-error', {'kind': 'part', 'message': 'x',
                                                                 'answers': {}})
        self.assertEqual(st, 400)
        self.valid('client-error', bad)
        st, refused = self.client.json('POST', '/api/client-error', {'kind': 'error',
                                                                     'message': 'x'},
                                       token='stale')
        self.assertEqual(st, 403)
        self.valid('client-error', refused)
        self.invalid('client-error', {'logged': 'yes'}, 'a retyped logged')
        self.invalid('client-error', {'logged': True, 'answers': {}}, 'an added key')

    # ------------------------------------------------------------------ SPEC28 package 7b
    def test_sheet_read_replies_validate(self):
        import base64
        answers = {'values': {}, 'way_in': 'causes'}
        resp, data = self.client.request('POST', '/api/sheet/make', {
            'preset': 'foil_mill', 'answers': answers, 'groups': [], 'form': 'json'})
        self.assertEqual(resp.status, 200)
        sheet = json.loads(data)
        for r in sheet['rows']:
            r['value'] = {'exit_speed': '700', 'friction': '0,03',
                          'strip_width': '1,500'}.get(r['id'], r['value'])
        sheet['rows'].append({'id': 'old_question', 'value': '1'})
        sheet['rows'].append({'id': 'disturbance_friction', 'value': '5'})   # the set-up path's
        body = {'preset': 'foil_mill', 'answers': answers,
                'file': base64.b64encode(json.dumps(sheet).encode()).decode()}
        st, out = self.client.json('POST', '/api/sheet/read', body)
        self.assertEqual(st, 200)
        self.valid('sheet-read', out)
        self.assertEqual(out['counts']['look'], 1)
        self.assertEqual(out['counts']['unused'], 2)
        st, bad = self.client.json('POST', '/api/sheet/read', dict(body, file='bm90IGEgc2hlZXQ='))
        self.assertEqual(st, 400)
        self.valid('sheet-read', bad)
        self.invalid('sheet-read', dict(out, counts=dict(out['counts'], read='3')), 'retyped')
        self.invalid('sheet-read', dict(out, extra=1), 'an added key')



@NEEDS_VALIDATOR
class DesktopContract(unittest.TestCase):
    """SPEC28 package 7: the desktop-mode routes the page calls (heartbeat, open a folder,
    quit), served by the app in desktop mode with a recorder in place of the file manager."""

    def setUp(self):
        self.v = {n: Draft202012Validator(load(n)) for n in ('alive', 'open-folder', 'quit')}
        self.root = Path(tempfile.mkdtemp(prefix='band-app-schema-desktop-'))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.opened = []
        self.server = band_app.make_server(
            self.root / 'runs', 0, worked_examples={}, quiet=True,
            desktop={'version': '0', 'build': None, 'data_folder_name': 'PhysicRoll',
                     'window': 'none', 'logs_folder': self.root, 'open_folder':
                     self.opened.append})
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = Client(self.server)

        def stop():
            self.server.shutdown()
            self.thread.join(timeout=30)
            self.server.server_close()
            self.server.store.stop()
        self.addCleanup(stop)

    def valid(self, name, data):
        self.assertEqual([e.message for e in self.v[name].iter_errors(data)], [])

    def test_desktop_replies_validate(self):
        st, out = self.client.json('POST', '/api/alive', {})
        self.assertEqual(st, 200)
        self.valid('alive', out)
        st, out = self.client.json('POST', '/api/open-folder', {'which': 'logs'})
        self.assertEqual(st, 200)
        self.valid('open-folder', out)
        st, bad = self.client.json('POST', '/api/open-folder', {'which': 'C:/'})
        self.assertEqual(st, 400)
        self.valid('open-folder', bad)
        self.assertFalse(self.v['open-folder'].is_valid({'ok': True, 'which': 'C:/'}))
        self.assertFalse(self.v['alive'].is_valid({'ok': True, 'more': 1}))
        st, refused = self.client.json('POST', '/api/alive', {}, token='stale')
        self.assertEqual(st, 403)
        self.valid('alive', refused)
        st, out = self.client.json('POST', '/api/quit', {})
        self.assertEqual(st, 200)
        self.valid('quit', out)
        self.assertFalse(self.v['quit'].is_valid({'ok': True, 'unfinished_runs': -1}))


if __name__ == '__main__':
    unittest.main()
