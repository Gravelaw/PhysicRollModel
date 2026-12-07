"""SPEC28 package 9 (A4, A5): the set-up view preference and the result controls as data.

The set-up view ("Pass by pass", "The whole route (all passes)", "Both") is a display choice
only: it lives in its own table (``band_plain.DISPLAY_QUESTIONS``), is sent as ``display`` beside
the answers, is kept as ``view_pref`` in the run's ``meta.json`` (and beside the answers in
``answers.json``) and never reaches the case: the three choices give the same case and the same
engine call. A run stored without it reads as "both" on the page. ``POST /api/runs/<id>/view``
changes it on the result (any status, no engine run). The cause-finding path's pinned counts and
the length of ``meta.questions`` are unchanged; the data sheet never carries the choice.

``RESULT_CONTROLS``: every control names tables of ``RESULT_TABLES``; the page reads the list
from ``meta.result_controls`` (the browser tests drop rows and see the control go). The
comparison of two cause-finding runs (``POST /api/compare``). ``room_share`` of "How far each
setting can go" (summary revision 3). Software verification of the interface only; no engine run.
"""
import copy
import json
import math
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest

from physicroll import band_app
from physicroll import band_app_assets as assets
from physicroll import band_plain as bpl
from physicroll import band_sheet as bsheet
from tests.test_band_app import Client, EXAMPLES
from tests.test_band_app_setup import (CAUSES_ASK_FIRST, CAUSES_COUNTS, CAUSES_GROUP_QUESTIONS,
                                       setup_engine)
from tests_browser import fixtures

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_LENGTH = len(bpl.QUESTIONS)


class RecordingEngine:
    """The set-up engine stand-in that records every case it is called with."""

    def __init__(self):
        self.cases = []
        self.lock = threading.Lock()

    def __call__(self, case, path='diagnosis'):
        with self.lock:
            self.cases.append(copy.deepcopy(case))
        return setup_engine(case, path)


class Server:
    def __init__(self, engine, root=None):
        self.root = Path(root or tempfile.mkdtemp(prefix='band-view-pref-'))
        self.server = band_app.make_server(self.root, 0, worked_examples=EXAMPLES,
                                           engine=engine, quiet=True)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = Client(self.server)

    def stop(self):
        self.server.shutdown()
        self.thread.join(timeout=30)
        self.server.server_close()
        self.server.store.stop()

    def wait(self, run_id, timeout=120):
        t0 = time.time()
        while time.time() - t0 < timeout:
            st, out = self.client.json('GET', f'/api/runs/{run_id}')
            if out['run']['status'] in ('done', 'failed', 'cancelled'):
                return out
            time.sleep(0.03)
        raise AssertionError(f'run {run_id} did not finish')


def setup_body(meta, **extra):
    info = next(p for p in meta['presets'] if p['id'] == 'example_setup_check')
    return dict({'preset': 'example_setup_check',
                 'answers': dict(copy.deepcopy(info['answers']), way_in='setup')}, **extra)


class DisplayTableTest(unittest.TestCase):
    """The display question is a table of its own; nothing of the question tables moves."""

    def test_its_own_table(self):
        self.assertEqual([q['id'] for q in bpl.DISPLAY_QUESTIONS], ['setup_view'])
        q = bpl.DISPLAY_QUESTION_BY_ID['setup_view']
        self.assertEqual(q['wording'], 'Show the set-up result')
        self.assertEqual([c['label'] for c in q['choices']],
                         ['Pass by pass', 'The whole route (all passes)', 'Both'])
        self.assertEqual(q['default'], 'both')
        self.assertNotIn('setup_view', bpl.QUESTION_BY_ID)
        self.assertNotIn('setup_view', bpl.RECIPE_QUESTION_BY_ID)

    def test_pinned_counts_and_meta_questions_unchanged(self):
        new = {q.id for q in bpl.SETUP_QUESTIONS} | {q.id for q in bpl.SETUP_MILL_QUESTIONS}
        counts = {s: sum(1 for q in bpl.QUESTIONS if q.step == s and q.id not in new)
                  for s, _ in bpl.STEPS}
        self.assertEqual(counts, CAUSES_COUNTS)
        self.assertEqual(sum(1 for q in bpl.QUESTIONS if q.ask_first), CAUSES_ASK_FIRST)
        self.assertEqual(sum(len(g[3]) for g in bpl.ADDON_GROUPS), CAUSES_GROUP_QUESTIONS)
        store = band_app.RunStore.__new__(band_app.RunStore)
        store.presets = {p['id']: p for p in bpl.presets(EXAMPLES)}
        meta = band_app.page_meta(store)
        self.assertEqual(len(meta['questions']), QUESTIONS_LENGTH)
        self.assertNotIn('setup_view', [q['id'] for q in meta['questions']])
        self.assertEqual(meta['display_questions'][0]['id'], 'setup_view')
        self.assertEqual([t['id'] for t in meta['result_tables']], list(bpl.RESULT_TABLE_IDS))
        self.assertEqual([c['id'] for c in meta['result_controls']],
                         [c['id'] for c in bpl.RESULT_CONTROLS])

    def test_display_choice(self):
        self.assertIsNone(bpl.display_choice(None))
        self.assertIsNone(bpl.display_choice({}))
        for v in bpl.SETUP_VIEWS:
            self.assertEqual(bpl.display_choice({'setup_view': v}), v)
        for bad in ({'setup_view': 'all'}, {'setup_view': 1}, {'other': 'both'}, 'both', [1]):
            with self.assertRaises(ValueError):
                bpl.display_choice(bad)

    def test_the_data_sheet_never_carries_it(self):
        p = next(x for x in bpl.presets(EXAMPLES) if x['id'] == 'example_setup_check')
        answers = dict(bpl.answers_from_case(p['case']), way_in='setup')
        sheet = bsheet.make('setup', p, answers['values'].get('product'), ['all'], answers)
        ids = {r.get('id') for r in sheet['rows']}
        self.assertNotIn('setup_view', ids)
        self.assertNotIn('setup_view', bsheet.to_json(sheet).decode('utf-8'))
        # a sheet that names it anyway: not used (an id the sheet does not know)
        data = json.loads(bsheet.to_json(sheet).decode('utf-8'))
        rows = data['rows'] if isinstance(data, dict) and 'rows' in data else None
        if rows is not None:
            extra = copy.deepcopy(rows[0])
            extra.update(id='setup_view', value='route')
            for k in [k for k in extra if k not in ('id', 'value')]:
                extra.pop(k)
            rows.append(extra)
            review = bsheet.judge(bsheet.read(json.dumps(data).encode('utf-8')), answers, p,
                                  'setup')
            self.assertNotIn('setup_view', [x['id'] for x in review['accepted']])
            self.assertIn('setup_view', [x['id'] for x in review['unused']])

    def test_page_reads_the_tables(self):
        js = assets.APP_JS
        self.assertIn('M.result_controls', js)
        self.assertIn('M.display_questions', js)
        # every control id of the list is one the page knows how to draw
        for c in bpl.RESULT_CONTROLS:
            self.assertIn("'" + c['id'] + "'", js, c['id'])


class ControlsTableTest(unittest.TestCase):
    def test_every_control_names_known_tables(self):
        ids = set(bpl.RESULT_TABLE_IDS)
        # SPEC30 package 11: T12, the passes of "Between the passes"
        self.assertEqual(len(bpl.RESULT_TABLES), 12)
        self.assertEqual([t[1] for t in bpl.RESULT_TABLES], [f'T{i}' for i in range(1, 13)])
        charts = set(bpl.RESULT_CHART_IDS)
        for c in bpl.RESULT_CONTROLS:
            with self.subTest(control=c['id']):
                self.assertRegex(c['id'], r'^[a-z][a-z0-9_]*$')
                # SPEC28 package 10: a chart control names chart families instead of tables
                self.assertTrue(c['tables'] or c.get('charts'))
                self.assertLessEqual(set(c['tables']), ids)
                self.assertLessEqual(set(c.get('charts', ())), charts)
                self.assertTrue(c['words'])
        # the ids of the brief's list that packages 9 and 10 draw
        self.assertEqual({c['id'] for c in bpl.RESULT_CONTROLS},
                         {'route_view', 'sort', 'filter_status', 'search', 'columns', 'pin_pass',
                          'pin_state', 'end_switch', 'copy', 'csv', 'compare_two',
                          'readout', 'series_toggle', 'zoom', 'export_png', 'export_svg',
                          'export_csv'})


class RoomShareTest(unittest.TestCase):
    """Revision 3: ``room_share`` of each direction is its bar's room over the range searched
    that way; a setting's is the smallest of its rows."""

    def test_room_share(self):
        r = fixtures.committed('setup-check-demo')
        s = bpl.plain_summary(r, r['inputs'])
        self.assertGreaterEqual(s['schema_revision'], 3)   # package 10 raised it to 4
        seen = 0
        for p in s['setup_sensitivity_view']['windows']:
            for st in p['settings']:
                rooms = []
                for row in st['rows']:
                    b = row['bar']
                    for d in row['directions']:
                        n = d['num']
                        if 'room_share' not in n:
                            self.assertIsNone(d['segment'])
                            continue
                        half = (b['high'] - b['value']) if d['dir'] == 'up' else \
                            (b['value'] - b['low'])
                        self.assertTrue(math.isclose(n['room_share'], n['near'] / half,
                                                     rel_tol=2e-5), (st['id'], d))
                        if n['kind'] == 'free':
                            self.assertAlmostEqual(n['room_share'], 1.0, places=5)
                        rooms.append(n['room_share'])
                        seen += 1
                if rooms:
                    self.assertEqual(st['num']['room_share'], min(rooms))
                else:
                    self.assertNotIn('room_share', st['num'])
        self.assertGreater(seen, 10)


class ViewPrefStoreTest(unittest.TestCase):
    """The three choices give the same case and the same engine call; ``view_pref`` is written
    and read; the view route."""

    def setUp(self):
        self.engine = RecordingEngine()
        self.app = Server(self.engine)
        self.client = self.app.client
        st, self.meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)

    def tearDown(self):
        self.app.stop()
        shutil.rmtree(self.app.root, ignore_errors=True)

    def start(self, **extra):
        st, out = self.client.json('POST', '/api/runs', setup_body(self.meta, **extra))
        self.assertEqual(st, 202, out)
        return out['id'], self.app.wait(out['id'])

    def test_same_case_for_every_choice(self):
        ids = {}
        for v in (None, 'pass', 'route', 'both'):
            extra = {} if v is None else {'display': {'setup_view': v}}
            rid, done = self.start(**extra)
            ids[v] = rid
            self.assertEqual(done['run']['status'], 'done')
            if v is None:
                self.assertNotIn('view_pref', done['run'])
            else:
                self.assertEqual(done['run']['view_pref'], v)
        cases = [json.loads((self.app.root / ids[v] / 'case.json').read_text()) for v in ids]
        self.assertTrue(all(c == cases[0] for c in cases))
        self.assertEqual(len(self.engine.cases), 4)
        self.assertTrue(all(c == self.engine.cases[0] for c in self.engine.cases))
        for v, rid in ids.items():
            stored = json.loads((self.app.root / rid / 'answers.json').read_text())
            self.assertNotIn('setup_view', stored['answers']['values'])
            self.assertNotIn('display', stored['answers'])
            meta = json.loads((self.app.root / rid / 'meta.json').read_text())
            if v is None:
                self.assertNotIn('display', stored)
                self.assertNotIn('view_pref', meta)
            else:
                self.assertEqual(stored['display'], {'setup_view': v})
                self.assertEqual(meta['view_pref'], v)
        # the reopened answers carry the view beside them
        st, ro = self.client.json('GET', f'/api/runs/{ids["route"]}/reopen')
        self.assertEqual((st, ro['display']), (200, {'setup_view': 'route'}))
        st, ro = self.client.json('GET', f'/api/runs/{ids[None]}/reopen')
        self.assertNotIn('display', ro)

    def test_bad_display_is_refused(self):
        for bad in ({'setup_view': 'all'}, {'setup_view': 3}, 'route', {'x': 'route'}):
            st, out = self.client.json('POST', '/api/runs',
                                       setup_body(self.meta, display=bad))
            self.assertEqual(st, 400, bad)
            self.assertEqual(out['error']['text'], band_app.VIEW_TEXT)
        self.assertEqual(self.engine.cases, [])

    def test_view_route(self):
        rid, _ = self.start(display={'setup_view': 'pass'})
        st, out = self.client.json('POST', f'/api/runs/{rid}/view', {'setup_view': 'route'})
        self.assertEqual((st, out), (200, {'ok': True, 'id': rid, 'view_pref': 'route'}))
        self.assertEqual(json.loads((self.app.root / rid / 'meta.json').read_text())
                         ['view_pref'], 'route')
        self.assertEqual(self.client.json('GET', f'/api/runs/{rid}')[1]['run']['view_pref'],
                         'route')
        self.assertEqual(len(self.engine.cases), 1)          # no engine run
        for body in ({'setup_view': 'all'}, {'setup_view': None}, {},
                     {'setup_view': 'route', 'more': 1}):
            st, out = self.client.json('POST', f'/api/runs/{rid}/view', body)
            self.assertEqual(st, 400, body)
        st, _ = self.client.json('POST', '/api/runs/' + 'a' * 32 + '/view', {'setup_view': 'both'})
        self.assertEqual(st, 404)
        st, _ = self.client.json('POST', '/api/runs/not-an-id/view', {'setup_view': 'both'})
        self.assertEqual(st, 404)
        st, _ = self.client.json('POST', f'/api/runs/{rid}/view', {'setup_view': 'both'},
                                 token='wrong')
        self.assertEqual(st, 403)
        # kept over a restart of the app
        self.app.stop()
        self.app = Server(self.engine, self.app.root)
        self.client = self.app.client
        self.assertEqual(self.client.json('GET', f'/api/runs/{rid}')[1]['run']['view_pref'],
                         'route')
        # a rerun and the second step keep the view of the run they come from
        st, out = self.client.json('POST', f'/api/runs/{rid}/rerun', {'profile': 'quick'})
        self.assertEqual(st, 202)
        self.assertEqual(self.app.wait(out['id'])['run']['view_pref'], 'route')
        st, out = self.client.json('POST', f'/api/runs/{rid}/sensitivity',
                                   {'display': {'setup_view': 'both'}})
        self.assertEqual(st, 202)
        self.assertEqual(self.app.wait(out['id'])['run']['view_pref'], 'both')

    def test_a_running_run_is_accepted(self):
        gate = threading.Event()
        inner = self.engine

        def held(case, path='diagnosis'):
            gate.wait(30)
            return inner(case, path)
        self.app.server.store.engine = held
        st, out = self.client.json('POST', '/api/runs', setup_body(self.meta))
        self.assertEqual(st, 202)
        rid = out['id']
        try:
            st, out = self.client.json('POST', f'/api/runs/{rid}/view', {'setup_view': 'pass'})
            self.assertEqual((st, out['view_pref']), (200, 'pass'))
        finally:
            gate.set()
        done = self.app.wait(rid)
        self.assertEqual((done['run']['status'], done['run']['view_pref']), ('done', 'pass'))

    def test_a_cause_finding_run_is_refused(self):
        info = next(p for p in self.meta['presets'] if p['id'] == 'example_bearing_order')
        self.app.server.store.engine = lambda case, path='diagnosis': json.loads(
            (ROOT / 'artifacts' / 'band_diagnosis' / 'bearing-order-demo.result.json')
            .read_text())
        st, out = self.client.json('POST', '/api/runs', {
            'preset': 'example_bearing_order', 'answers': dict(info['answers'], way_in='causes'),
            'display': {'setup_view': 'route'}})
        self.assertEqual(st, 202)
        done = self.app.wait(out['id'])
        self.assertNotIn('view_pref', done['run'])
        st, out = self.client.json('POST', f'/api/runs/{out["id"]}/view', {'setup_view': 'both'})
        self.assertEqual((st, out['error']['text']), (409, band_app.VIEW_NOT_SETUP_TEXT))


class CompareTest(unittest.TestCase):
    """Two finished cause-finding runs compared, older first; anything else refused."""

    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix='band-compare-'))
        cls.ids = fixtures.build_runs(cls.root)
        cls.app = Server(fixtures.GateEngine(), cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_compare(self):
        c = self.app.client
        a, b = self.ids['bearing-order-demo'], self.ids['thin-gauge-chatter-demo']
        st, out = c.json('POST', '/api/compare', {'runs': [b, a]})
        self.assertEqual(st, 200, out)
        metas = {i: json.loads((self.root / i / 'meta.json').read_text()) for i in (a, b)}
        older, newer = sorted((b, a), key=lambda i: metas[i]['created'])   # ties: as sent
        self.assertEqual(out['runs'], [older, newer])
        sums = [json.loads((self.root / i / 'summary.json').read_text()) for i in out['runs']]
        self.assertEqual(out['comparison'], json.loads(json.dumps(
            bpl.compare_summaries(sums[0], sums[1]))))
        for body, code in (({'runs': [a]}, 400), ({'runs': [a, a]}, 400), ({'runs': 'x'}, 400),
                           ({'runs': [a, b], 'x': 1}, 400),
                           ({'runs': [a, self.ids['setup-check-demo']]}, 409),
                           ({'runs': [a, self.ids['failed']]}, 409),
                           ({'runs': [a, 'b' * 32]}, 404)):
            st, out = c.json('POST', '/api/compare', body)
            self.assertEqual(st, code, body)
            self.assertIn('text', out['error'])


if __name__ == '__main__':
    unittest.main()
