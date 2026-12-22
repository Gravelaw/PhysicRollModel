"""The coil timeline inside the set-up check (SPEC25 package 2), through the engine: one coarse
set-up run of the set-up check demo cut to F1 and F2 with ``setup_check.along_coil`` entered for
both passes; the block in the result equals the block formed directly from the case (L9); the
table is the same with and without the block, and a fault on either side leaves the other
standing (L6); the committed demos carry the block (along-coil demo) or not (set-up demo); the
report and the guided app read a result with the block.

Engine fixture: the set-up check demo with the coarse numerics of ``tests/test_band_lengthwise.py``,
the quick roll-stack slices of ``tests/test_band_roll_stack.py``, 64 bite cells, no gauge control
or drive section, the schedule cut to F1 and F2, F2 the pass under study, the other pass read
"computed for the pass under study only" (no sub-state), no sensitivity run. One run; every other
test re-forms the section from the captured arguments or reads committed artifacts.

Tolerances: exact equality where the two sides run the same arithmetic (the block formed in the
run and formed again from the same case; the table formed again); the committed demo against a
block formed from its scenario through ``tests/json_close`` (another process, same arithmetic)."""
import copy
import json
import re
import time
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_process as bproc
from physicroll import band_report as brep
from physicroll import coil_course as cc
from physicroll import coil_crown as cr
from physicroll import coil_states as cs
from physicroll import coil_tail as ct
from physicroll import reel_budget as rb
from physicroll import setup_check as sc
from tests.json_close import first_difference
from tests.test_band_app import ServerCase
from tests.test_band_lengthwise import COARSE
from tests.test_band_plain import engine_token_problems
from tests.test_band_roll_stack import QUICK
from tests import run_time
from tests.run_time import Reference

# apart from the table: the block itself, the flags, the strip break indicators, which read
# the block for one of their rows (checked on its own below), and the two computed blocks of
# issue 95 rank 7: the strip outside the tolerance at head and tail is formed from the block,
# and the rolling time of its pass comes from its timeline
APART = ('along_coil', 'flags', 'break_indicators', 'output_energy', 'off_gauge_length')

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts' / 'band_diagnosis'
SCEN = ROOT / 'scenarios' / 'band_diagnosis_along_coil.json'
F1 = 'F1 0.050->0.030 mm (plant pass 1; 30 um assumed)'
F2 = 'F2 0.030->0.018 mm (plant pass 2, final)'
# measured on the development machine (4 cores, Python 3.13) with two demo runs beside it: the
# run 7.6 s (record; R11 set a budget of three times that, 25 s, which a busy shared runner can
# miss with nothing changed). The guard is a ratio
# to a reference workload, not seconds: tests/run_time.py, GUARDS['along-coil run'].
R = {}


def fixture():
    c = bd.load_case(SCEN)
    c['width_model']['numerics'] = dict(COARSE)
    c['width_model']['roll_stack']['numerics'] = dict(QUICK)
    c['model_options']['cells'] = 64
    c['gauge_control'] = c['drive'] = None
    c['schedule'] = [s for s in c['schedule'] if s['label'] in (F1, F2)]
    c['setup_check'].update(route_labels=None, per_pass='case_pass_only', sensitivity=None)
    c['setup_check']['along_coil']['passes'] = [F1, F2]
    return c


def setUpModule():
    calls = []
    orig = sc.section

    def capture(case, result, gauge_forces=None):
        out = orig(case, result, gauge_forces=gauge_forces)
        calls.append((copy.deepcopy(case), result, gauge_forces, copy.deepcopy(out)))
        return out
    # the roll crown along the coil (SPEC25 package 6) and the tail (package 7) are left out of
    # this run: their own modules (tests/test_coil_crown*.py, tests/test_coil_tail.py) run them
    with mock.patch.object(sc, 'section', capture), \
            mock.patch.object(cr, 'add_to_block', lambda block, *a: block), \
            mock.patch.object(ct, 'add_to_block', lambda block, *a: block), \
            Reference('along-coil run') as ref:
        res = bd.diagnose(fixture(), path='setup')
    R['run'] = ref.record()
    R['result'] = json.loads(bd.result_json(res))
    R['case'], R['main'], R['forces'], R['section'] = calls[0]


def timeline_only(ac):
    """The block without what SPEC25 packages 3 to 7 add (the speed states, the reels, the
    roll crown and the tail, their sentences and the bearing-film sentence): the part
    ``coil_course.section`` forms from the case."""
    ac = copy.deepcopy(ac)
    extra = (set(cs.all_sentences(ac)) | set(rb.all_sentences(ac)) | set(cr.all_sentences(ac))
             | set(ct.all_sentences(ac)) | {ac.pop('bearing_film_sentence', None)})
    for p in ac['passes'].values():
        p.pop('speed_states', None)
        p.pop('reels', None)
        p.pop('crown', None)
        p.pop('tail', None)
    ac['sentences'] = [t for t in ac['sentences'] if t not in extra]
    return ac


def demo(name):
    return json.loads((ART / f'{name}.result.json').read_text(encoding='utf-8'))


class EngineBlockTests(unittest.TestCase):
    def test_run_time(self):
        run_time.check(self, 'along-coil run', R['run'])

    def test_block_in_the_result_is_the_block_of_the_case(self):
        ac = R['result']['setup_check']['along_coil']
        self.assertEqual(ac['status'], cc.STATUS)
        self.assertEqual(ac['pass_labels'], [F1, F2])
        direct = json.loads(json.dumps(cc.section(R['case'])))
        self.assertEqual(timeline_only(ac), direct)
        for lab in (F1, F2):
            self.assertEqual(ac['passes'][lab]['status'], 'COMPUTED')
        # F2 is the case pass: its run speed is the case pass's exit speed
        self.assertEqual(ac['passes'][F2]['timeline']['run_speed_m_s'],
                         R['case']['pass']['exit_speed_m_s'])
        self.assertEqual(ac['passes'][F1]['timeline']['run_speed_m_s'], 13.0)

    def test_flag_reaches_the_section_and_the_result(self):
        self.assertIn('ALONG_COIL_CHECKED', R['result']['setup_check']['flags'])
        self.assertIn('ALONG_COIL_CHECKED', R['result']['flags'])
        self.assertIn('ALONG_COIL_CHECKED', sc.TOP_FLAGS)

    def only_the_speed_change_row_differs(self, with_block, other):
        """The strip break indicators (issue 95) read the block for one row, the highest
        tension in a speed change; every other row of theirs is the same without it."""
        def rows(section, ramp):
            out = copy.deepcopy(section['break_indicators'])
            for p in out['passes']:
                p['rows'] = [r for r in p['rows'] if (r['id'] == 'ramp_tension_share') == ramp]
            return json.dumps(out, sort_keys=True)
        self.assertEqual(rows(with_block, False), rows(other, False))
        self.assertNotEqual(rows(with_block, True), rows(other, True))
        # without the block there is no strip outside the tolerance to count
        self.assertNotEqual(with_block['off_gauge_length'], other['off_gauge_length'])
        self.assertFalse(other['off_gauge_length'].get('passes'))

    def test_the_table_is_the_same_without_the_block(self):
        case = copy.deepcopy(R['case'])
        case['setup_check']['along_coil'] = None
        without = sc.section(case, R['main'], gauge_forces=R['forces'])
        self.assertEqual(without['along_coil'], bproc.not_supplied(
            'setup_check.along_coil is null or absent'))
        a = {k: v for k, v in R['section'].items() if k not in APART}
        b = {k: v for k, v in without.items() if k not in APART}
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.only_the_speed_change_row_differs(R['section'], without)
        self.assertEqual([f for f in R['section']['flags'] if f != 'ALONG_COIL_CHECKED'],
                         without['flags'])

    def test_a_fault_in_the_block_leaves_the_table(self):
        with mock.patch.object(cc, 'section', side_effect=ArithmeticError('broken')):
            out = sc.section(copy.deepcopy(R['case']), R['main'], gauge_forces=R['forces'])
        self.assertEqual(out['along_coil']['status'], 'FAILED')
        self.assertEqual(out['along_coil']['error'], 'setup_check.along_coil: broken')
        a = {k: v for k, v in R['section'].items() if k not in APART}
        b = {k: v for k, v in out.items() if k not in APART}
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.only_the_speed_change_row_differs(R['section'], out)
        html = brep._setup_check_block(dict(R['result'], setup_check=out))
        self.assertIn('Along the coil', html)
        self.assertIn('broken', html)

    def test_a_fault_in_the_table_leaves_the_block(self):
        with mock.patch.object(sc, 'gauge_block', side_effect=KeyError('gauge')):
            out = bd._setup_check(copy.deepcopy(R['case']), R['main'], R['forces'])
        self.assertEqual(out['status'], 'FAILED')
        self.assertEqual(timeline_only(json.loads(json.dumps(out['along_coil']))),
                         timeline_only(R['result']['setup_check']['along_coil']))
        # SPEC25 package 3: without the table's states the speed states read not computed
        st = out['along_coil']['passes'][F2]['speed_states']
        self.assertEqual(st['status'], 'NOT_COMPUTED_NO_STATE')
        self.assertIn('the set-up table did not finish', st['sentence'])
        html = brep._setup_check_block(dict(R['result'], setup_check=out))
        self.assertIn('Along the coil', html)
        self.assertIn('F2, 30 → 18 µm', html)

    def test_report_renders_the_block_once(self):
        html = brep.render_band_report(R['result'])
        self.assertEqual(html.count('<h3>Along the coil</h3>'), 1)
        text = re.sub(r'<[^>]+>', ' ', html[html.index('<h3>Along the coil</h3>'):])
        text = text[:text.index('Not covered along the coil')]
        self.assertIsNone(re.search(r'\b[A-Z]{2,}_[A-Z_]+\b|\bNone\b|\bn/a\b', text))


class CommittedDemoTests(unittest.TestCase):
    def test_along_coil_demo(self):
        r = demo('along-coil-demo')
        ac = r['setup_check']['along_coil']
        self.assertIsNone(first_difference(timeline_only(ac), json.loads(json.dumps(
            cc.section(bd.validate_case(bd.load_case(SCEN)))))))
        self.assertEqual(r['setup_check']['sensitivity']['status'], 'NOT_SUPPLIED')
        self.assertIn('ALONG_COIL_CHECKED', r['flags'])
        tl = ac['passes'][F2]['timeline']
        self.assertEqual(tl['status'], 'COMPUTED')
        self.assertAlmostEqual(tl['slow_down_trigger']['height_above_core_m'] * 1e3, 2.47,
                               places=2)
        html = (ART / 'along-coil-demo.report.html').read_text(encoding='utf-8')
        self.assertIn('<h3>Along the coil</h3>', html)
        self.assertIn('152 mm', html)

    def test_setup_demo_without_the_block(self):
        r = demo('setup-check-demo')
        self.assertIsNone(r['inputs']['setup_check']['along_coil'])
        self.assertEqual(r['setup_check']['along_coil'], bproc.not_supplied(
            'setup_check.along_coil is null or absent'))
        self.assertNotIn('ALONG_COIL_CHECKED', r['flags'])
        html = (ART / 'setup-check-demo.report.html').read_text(encoding='utf-8')
        # no part of its own in the report; the strip break indicators name it as what
        # one of their rows needs
        self.assertNotIn('<h3>Along the coil</h3>', html)

    def test_scenario_is_the_setup_demo_plus_the_block_and_two_reel_drives(self):
        """The along-coil scenario is the set-up demo's plus the block and, beside it, exactly
        the two reel drives that enter gear ratio 1 (a direct drive assumed so that the reel
        rows can be shown, SPEC25 package 5) and nothing else."""
        a = json.loads(SCEN.read_text(encoding='utf-8'))
        b = json.loads((ROOT / 'scenarios' / 'band_diagnosis_setup_check.json')
                       .read_text(encoding='utf-8'))
        for x in (a, b):
            for k in ('name', 'provenance', 'notes'):
                x.pop(k)
        drives = {k: a['mill_limits'].pop(k) for k in ('entry_reel_drive', 'exit_reel_drive')}
        self.assertFalse({'entry_reel_drive', 'exit_reel_drive'} & set(b['mill_limits']))
        for d in drives.values():
            self.assertEqual(d['gear_ratio'], 1.0)
            self.assertTrue(all(v is None for k, v in d.items()
                                if k not in ('gear_ratio', 'provenance')))
            self.assertIn('a direct drive (gear ratio 1) is assumed for both reels',
                          d['provenance'])
            self.assertIn('not a mill', d['provenance'])
        al = a['setup_check'].pop('along_coil')
        self.assertIsNone(a['setup_check'].pop('sensitivity'))
        b['setup_check'].pop('sensitivity')
        self.assertEqual(a, b)
        self.assertEqual(al['passes'], [F2])
        self.assertIn('not this mill', al['provenance'])


def along_engine(case, path='diagnosis'):
    """The engine as the app's set-up path sees it, from the committed along-coil demo, so the
    store test spends no time in the physics."""
    r = demo('along-coil-demo')
    r['path'] = 'setup'
    time.sleep(0.05)
    return r


class AppTests(ServerCase):
    engine = staticmethod(along_engine)

    def test_summaries_read_a_result_with_the_block(self):
        for r in (R['result'], dict(demo('along-coil-demo'), path='setup')):
            s = bpl.plain_summary(r)
            self.assertEqual(s['way_in'], 'setup')
            self.assertTrue(s['setup_view']['available'])
            json.dumps(s, allow_nan=False)
            found = [(k, t) for k, t in _texts(s)]
            self.assertEqual(engine_token_problems(found), [])
        s = bpl.plain_summary(demo('along-coil-demo'))      # the full path: causes summary
        self.assertIn('causes', s)
        json.dumps(s, allow_nan=False)
        self.assertIn(bpl.FLAGS['ALONG_COIL_CHECKED'][0], json.dumps(s, ensure_ascii=False))

    def test_answers_from_the_along_coil_case(self):
        a = bpl.answers_from_case(bd.load_case(SCEN))
        self.assertIn('values', a)

    def test_set_up_run_page(self):
        st, meta = self.client.json('GET', '/api/meta')
        self.assertEqual(st, 200)
        info = next(p for p in meta['presets'] if p['id'] == 'example_setup_check')
        answers = dict(info['answers'], way_in='setup')
        st, out = self.client.json('POST', '/api/runs', {'preset': 'example_setup_check',
                                                         'answers': answers})
        self.assertEqual(st, 202)
        done, _ = self.wait(out['id'])
        self.assertEqual(done['run']['status'], 'done')
        self.assertIsNone(done['run'].get('summary_error'))
        self.assertTrue(done['run']['report_available'])
        s = done['summary']
        self.assertEqual(s['way_in'], 'setup')
        self.assertTrue(s['setup_view']['available'])
        st, res = self.client.json('GET', f'/api/runs/{out["id"]}/result.json')
        self.assertEqual(st, 200)
        self.assertEqual(res['setup_check']['along_coil']['status'], cc.STATUS)
        resp, body = self.client.request('GET', f'/api/runs/{out["id"]}/report.html')
        self.assertEqual(resp.status, 200)
        self.assertIn('<h3>Along the coil</h3>', body.decode('utf-8'))


def _texts(obj, key=None):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += _texts(v, k)
    elif isinstance(obj, list):
        for v in obj:
            out += _texts(v, key)
    elif isinstance(obj, str) and key in ('text', 'sentence', 'sentences', 'words', 'reason',
                                          'details', 'statement', 'how_to_read'):
        out.append((key, obj))
    return out


if __name__ == '__main__':
    unittest.main()
