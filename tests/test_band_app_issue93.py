"""Issue 93: inputs that broke the band app.

1. The full report of a set-up check with "Your recipe values": the record leaves the reel force
   out of a pass's tension cell when that pass's reel-tension row has no check value (limit not
   entered, or not known whether the last pass is doubled); the report then shows the stress
   alone (``band_report._rc_tension``) instead of failing.
2. and 3. A nozzle spacing of 0 crashed the check (a division by zero in the engine's validation)
   and one of a fraction of a millimetre hung it (the coverage screen's time grows with the square
   of the nozzle count). The check refuses a spacing below ``band_plain.MIN_NOZZLE_SPACING_M`` and
   more than ``band_plain.MAX_NOZZLE_COUNT`` nozzles, quickly and in plain words: the answer, a
   block of the rows, the coverage check's copy and an opened case file. An arithmetic error of
   the engine's validation gets the app's plain refusal, never an exception.
4. A flow stress above the engine's pass check (``band_products.MAX_FLOW_STRESS_PA``, the pass
   and the route) and a mill modulus of 0 (``chatter.StandModel``) are refused by the check.

Every starting point on both ways in still passes the check. No engine run except the smallest
real case of item 1 (one quick set-up check, a few seconds).
"""
import copy
import json
import re
import time
import unittest
from pathlib import Path
from unittest import mock

from physicroll import band_app
from physicroll import band_diagnosis as bd
from physicroll import band_plain as bpl
from physicroll import band_products as bprod
from physicroll import band_report as brep
from physicroll import chatter
from physicroll import recipe_record as rr
from tests.test_band_app import EXAMPLES
from tests.test_band_app_issue73 import RAW

ROOT = Path(__file__).resolve().parents[1]
PRESETS = {p['id']: p for p in bpl.presets(EXAMPLES)}
PRODUCT = {'sheet_mill': 'can_body_stock'}
QUICK_S = 2.0                      # a refusal comes back at once; generous for a slow machine
SPACING_TEXT = 'Distance between nozzles: {} mm is too low. Enter 5 mm or more.'
FILE_SPACING_TEXT = ('Distance between nozzles: the file holds {} m, which is too low. The file must '
                     'hold 0.005 m or more.')
TENSION_IDS = ('run.entry_tension', 'run.exit_tension')


def answers(pid='foil_mill', way='causes', **values):
    """The starting point's answers with ``values`` typed by the person (marked estimated, as
    the page marks a typed mill value)."""
    a = bpl.answers_from_case(PRESETS[pid]['case'])
    a['way_in'] = way
    if way == 'setup' and a['values'].get('product') is None:
        a['values']['product'] = PRODUCT.get(pid, 'household_foil')
    a['values'].update(values)
    for qid in values:
        q = bpl.QUESTION_BY_ID.get(qid)
        if q is not None and q.origin_tracked:
            a.setdefault('origins', {})[qid] = 'estimated'
    return a


def check(pid='foil_mill', way='causes', a=None, **values):
    """(question, step, text) of the check's refusal, or None when accepted."""
    try:
        band_app.RunStore.check(a or answers(pid, way, **values), PRESETS[pid])
    except band_app.RequestError as exc:
        return exc.question, exc.step, exc.text
    return None


def assert_plain(test, text):
    test.assertIsNone(RAW.search(text), text)
    for word in bpl.FORBIDDEN:
        test.assertNotIn(word.lower(), text.lower())


class TimedTest(unittest.TestCase):
    def refused(self, want_q, want_text, pid='foil_mill', way='causes', a=None, **values):
        t = time.monotonic()
        got = check(pid, way, a, **values)
        self.assertLess(time.monotonic() - t, QUICK_S)
        self.assertIsNotNone(got, f'{pid} {way} {values} was accepted')
        self.assertEqual((got[0], got[2]), (want_q, want_text))
        assert_plain(self, got[2])
        return got


# ======================================================================================== 1
def _strip_reel_force(x):
    """The block as the record writes it for a pass whose reel-tension rows have no check value:
    the tension cells without ``reel_force_n``."""
    if isinstance(x, list):
        for y in x:
            _strip_reel_force(y)
    elif isinstance(x, dict):
        if x.get('id') in TENSION_IDS and isinstance(x.get('value'), dict):
            x['value'].pop('reel_force_n', None)
            if isinstance(x.get('source'), dict):
                x['source'].pop('reel_force_n', None)
        for y in x.values():
            _strip_reel_force(y)


class TensionWithoutReelForceTest(unittest.TestCase):
    def test_the_helper_shows_the_stress_alone(self):
        c = {'id': 'run.entry_tension', 'value': {'stress_pa': 3.0e7}}
        self.assertEqual(brep._rc_tension(c), rr._q(3.0e7, 'Pa'))
        both = {'id': 'run.entry_tension', 'value': {'stress_pa': 3.0e7, 'reel_force_n': 4.5e3}}
        self.assertEqual(brep._rc_tension(both),
                         f'{rr._q(3.0e7, "Pa")} ({rr._q(4.5e3, "N")})')     # as before

    def test_the_recipe_part_renders(self):
        r = json.loads((ROOT / 'artifacts' / 'band_diagnosis' / 'recipe-demo.result.json')
                       .read_text(encoding='utf-8'))
        block = r['setup_check']['recipe']
        passes = block['passes']
        stresses = [{c['id']: c for c in p['rows']}[i]['value']['stress_pa']
                    for p in passes for i in TENSION_IDS]
        _strip_reel_force(block)
        self.assertTrue(all('reel_force_n' not in c['value'] for p in passes
                            for c in p['rows'] if c['id'] in TENSION_IDS))
        html = brep.render_band_report(r)
        part = html[html.index('<div class="rcp">'):]
        overview = brep._rc_overview(brep._rc_ordered(passes))
        for s in stresses:
            self.assertIn(f'>{brep._e(rr._q(s, "Pa"))}<', overview)
        self.assertIn(brep._e(rr._q(stresses[0], 'Pa')), part)
        self.assertTrue(brep._recipe_part({'recipe': block}))
        for p in brep._rc_ordered(passes):
            self.assertIn(brep._e(rr._q({c['id']: c for c in p['rows']}['run.entry_tension']
                                        ['value']['stress_pa'], 'Pa')), brep._rc_run_table(p))


class SmallestRealCaseTest(unittest.TestCase):
    """The smallest case of the issue, end to end on the quick profile (one set-up check of the
    typical sheet mill, can body stock, one recipe value)."""

    def test_report_is_built(self):
        import tempfile
        from physicroll import setup_check as sc, setup_sensitivity as ss
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(sc, 'DEFAULT_WORKERS', 1), \
                mock.patch.object(ss, 'DEFAULT_WORKERS', 1):
            store = band_app.RunStore(Path(d), worked_examples=EXAMPLES, quiet=True)
            store.stop()
            a = answers('sheet_mill', 'setup', rv_thread_speed=60.0)
            preset = store.preset({'preset': 'sheet_mill'})
            case, _, _ = store.build_case(a, preset, for_run=True)
            rid = store.submit(case, a, preset, 'quick')
            store._run(rid)
            meta = store.get(rid)
            self.assertEqual(meta['status'], 'done')
            self.assertTrue(meta.get('report_available'), meta)
            html = (Path(d) / rid / 'report.html').read_text(encoding='utf-8')
            self.assertIn('<div class="rcp">', html)


# ==================================================================================== 2, 3
class NozzleSpacingTest(TimedTest):
    def test_the_question_has_the_lower_limit(self):
        q = bpl.QUESTION_BY_ID['nozzle_pitch']
        self.assertEqual(q.lo_si, bpl.MIN_NOZZLE_SPACING_M)
        self.assertIn('coolant.nozzle_pitch_m', q.also_keys)

    def test_zero_tiny_and_negative_are_refused_quickly(self):
        for pid, way in (('example_machine_today', 'setup'), ('foil_mill', 'causes'),
                         ('foil_mill', 'setup'), ('sheet_mill', 'causes')):
            for v in (0.0, 0.05, 1.0, 4.999, -3.0):
                with self.subTest(pid=pid, way=way, v=v):
                    self.refused('nozzle_pitch', SPACING_TEXT.format(f'{v:g}'), pid, way,
                                 nozzle_pitch=v)

    def test_the_issue_s_crash_case(self):
        # the worked example of the machine as it is, its header fed from one end: the feed's
        # layout divided by the spacing before the engine's own check of it
        a = answers('example_machine_today', 'setup', nozzle_pitch=0.0)
        self.assertEqual(a['values']['spray_feed_end'], 'near')
        self.refused('nozzle_pitch', SPACING_TEXT.format(0), 'example_machine_today', 'setup', a)
        with self.assertRaises(bpl.AnswerError):
            bpl.case_from_answers(a, PRESETS['example_machine_today'])

    def test_at_the_limit_it_is_accepted(self):
        a = answers(nozzle_pitch=5.0, nozzle_levels=None, blocked_nozzles=None,
                    coverage_blocked_nozzles=None)
        t = time.monotonic()
        self.assertIsNone(check(a=a))
        self.assertLess(time.monotonic() - t, 10.0)

    def test_too_many_nozzles(self):
        text = ('The spray header would have 2000 nozzles, more than 1000. Check '
                'the distance between nozzles and the barrel length.')
        self.refused('nozzle_pitch', text, barrel_length=10000.0, nozzle_pitch=5.0,
                     nozzle_levels=None)

    def test_the_bounds_are_the_constants(self):
        self.assertEqual(bpl.MIN_NOZZLE_SPACING_M, 0.005)
        self.assertEqual(bpl.MAX_NOZZLE_COUNT, 1000)
        self.assertEqual(bpl._min_spacing_words(), '5 mm')


ROW = {'role': 'basic', 'flow_share': 100.0, 'stays_on_when_zone_closes': 'by_role',
       'coolant_temperature_k': None, 'block_counts': [18, 22], 'block_spacings_m': [26.0, 35.0],
       'side': 'entry'}


class BlockSpacingTest(TimedTest):
    def test_zero_and_tiny_block_spacings(self):
        for spacings, k in (([0.0, 35.0], 1), ([26.0, 0.05], 2), ([26.0, 4.9], 2),
                            ([-1.0, 35.0], 1)):
            with self.subTest(spacings=spacings):
                self.refused('spray_rows', 'Rows of the spray header: the nozzles of block '
                             f'{k} are too close. Enter a spacing of 5 mm or more.',
                             spray_rows=[dict(ROW, block_spacings_m=spacings)])

    def test_a_huge_block_count(self):
        self.refused('spray_rows', 'Rows of the spray header: the rows would have 1000000022 '
                     'nozzles together, more than 1000. Check the distance between '
                     'nozzles and the blocks of each row.',
                     spray_rows=[dict(ROW, block_counts=[10 ** 9, 22])])

    def test_at_the_limits_it_is_accepted(self):
        self.assertIsNone(check(spray_rows=[dict(ROW, block_spacings_m=[5.0, 5.0])]))
        self.assertIsNone(check(spray_rows=[dict(ROW, block_counts=[100, 100],
                                                 block_spacings_m=[5.0, 5.0])]))


class CaseFileTest(TimedTest):
    def _open(self, case):
        t = time.monotonic()
        with self.assertRaises(band_app.RequestError) as cm:
            band_app.RunStore.preset(None, {'preset': 'case_file', 'case_file': case})
        self.assertLess(time.monotonic() - t, QUICK_S)
        assert_plain(self, cm.exception.text)
        return cm.exception

    def test_the_coverage_check_s_copy(self):
        case = copy.deepcopy(PRESETS['foil_mill']['case'])
        case['coolant']['nozzle_pitch_m'] = 1e-5
        e = self._open(case)
        self.assertEqual((e.status, e.question, e.text),
                         (400, 'nozzle_pitch', band_app.FILE_REFUSED + FILE_SPACING_TEXT.format('0.00001')))

    def test_a_zero_spacing_with_a_feed(self):
        case = copy.deepcopy(PRESETS['example_machine_today']['case'])
        case['width_model']['spray_header']['nozzle_pitch_m'] = 0.0
        self.assertIsNotNone(case['width_model']['spray_header'].get('feed'))
        e = self._open(case)
        self.assertEqual(e.text, band_app.FILE_REFUSED + FILE_SPACING_TEXT.format('0'))

    def test_a_header_block_of_a_billion_nozzles(self):
        case = copy.deepcopy(PRESETS['foil_mill']['case'])
        hs = case['width_model']['spray_header']
        hs.pop('nozzle_pitch_m')
        hs['blocks'] = [{'count': 10 ** 9, 'spacing_m': 0.026}]
        e = self._open(case)
        self.assertEqual(e.text, 'Not opened: The spray header would have '
                         '1000000000 nozzles, more than 1000. Check the distance '
                         'between nozzles and the barrel length.')

    def test_a_tiny_block_spacing_of_a_row(self):
        case = copy.deepcopy(PRESETS['foil_mill']['case'])
        case['width_model']['spray_rows'] = {'rows': [{
            'role': 'basic', 'flow_share': 1.0, 'blocks': [{'count': 10, 'spacing_m': 1e-4}]}]}
        e = self._open(case)
        self.assertEqual((e.question, e.text), (
            'spray_rows', 'Not opened: Rows of the spray header, block 1, spacing: the file holds '
            '0.0001 m, which is too low. The file must hold 0.005 m or more.'))

    def test_answers_from_such_a_case_do_not_lay_out_the_nozzles(self):
        case = copy.deepcopy(PRESETS['foil_mill']['case'])
        case['width_model']['nozzle_levels'] = [1.0] * 28
        case['width_model']['spray_header']['nozzle_pitch_m'] = 1e-6
        t = time.monotonic()
        a = bpl.answers_from_case(case)
        self.assertLess(time.monotonic() - t, QUICK_S)
        self.assertEqual(a['values']['nozzle_pitch'], 0.001)


class ArithmeticErrorTest(unittest.TestCase):
    def test_validation_s_division_by_zero_gets_the_plain_refusal(self):
        p = PRESETS['foil_mill']
        for err in (ZeroDivisionError('float division by zero'), OverflowError('math range')):
            with self.subTest(err=err), mock.patch.object(bd, 'validate_case', side_effect=err):
                with self.assertRaises(band_app.RequestError) as cm:
                    band_app.RunStore.check(answers(), p)
                self.assertEqual((cm.exception.status, cm.exception.text),
                                 (400, bpl.ARITHMETIC_TEXT))
                with self.assertRaises(band_app.RequestError):
                    band_app.RunStore.build_case(answers(), p, for_run=True)
                self.assertEqual(band_app.RunStore.reconcile(answers(), p)[1:], ([], {}))
        assert_plain(self, bpl.ARITHMETIC_TEXT)
        self.assertEqual(bpl.plain_error(ZeroDivisionError('float division by zero'))['text'],
                         bpl.ARITHMETIC_TEXT)

    def test_a_case_file_with_an_arithmetic_error(self):
        with mock.patch.object(bd, 'validate_case', side_effect=ZeroDivisionError('x')):
            with self.assertRaises(band_app.RequestError) as cm:
                band_app.RunStore.preset(None, {'preset': 'case_file',
                                                'case_file': PRESETS['foil_mill']['case']})
        self.assertEqual(cm.exception.text, band_app.FILE_REFUSED + bpl.FILE_ARITHMETIC_TEXT)


# ======================================================================================== 4
class FlowStressTest(TimedTest):
    TEXT = 'Mean flow stress in the pass: {} MPa is too high. Enter at most 2000 MPa.'

    def test_the_limit_is_the_engine_s(self):
        q = bpl.QUESTION_BY_ID['flow_stress']
        self.assertIs(q.hi_si, bprod.MAX_FLOW_STRESS_PA)
        self.assertEqual(bpl.from_si(bprod.MAX_FLOW_STRESS_PA, 'mpa'), 2000.0)
        bprod.check_pass('household_foil', 5e-5, 3e-5, mean_flow_stress_pa=bprod.MAX_FLOW_STRESS_PA)
        with self.assertRaises(ValueError):
            bprod.check_pass('household_foil', 5e-5, 3e-5,
                             mean_flow_stress_pa=bprod.MAX_FLOW_STRESS_PA * (1 + 1e-9))

    def test_at_and_beyond(self):
        self.assertIsNone(check('example_battery_foil', 'causes', flow_stress=2000.0))
        for v in (2000.001, 175000.0):
            with self.subTest(v=v):
                self.refused('flow_stress', self.TEXT.format(f'{v:.10g}'), 'example_battery_foil', 'causes',
                             flow_stress=v)
                self.refused('flow_stress', self.TEXT.format(f'{v:.10g}'), 'example_setup_check', 'setup',
                             flow_stress=v)

    def test_a_route_row(self):
        a = answers('example_setup_check', 'setup')
        label = a['values']['route'][0]['label']
        for v, ok in ((2000.0, True), (2000.001, False), (175000.0, False), (0.0, False)):
            with self.subTest(v=v):
                b = copy.deepcopy(a)
                b['values']['route'][0]['mean_flow_stress_pa'] = v
                b['origins']['route'] = 'estimated'
                if ok:
                    self.assertIsNone(check('example_setup_check', 'setup', b))
                    continue
                self.refused('route', f'The passes of the route, in rolling order, pass '
                             f'"{label}", flow stress: {v:.10g} MPa is too '
                             f'{"high" if v else "low"}. Enter more than 0 and at most 2000 MPa.', 'example_setup_check', 'setup', b)


class MillModulusTest(TimedTest):
    TEXT = 'Housing stiffness of one half stack: {:g} kN/mm is too low. Enter more than 0 kN/mm.'

    def test_at_and_beyond(self):
        for v in (0.0, -1.0):
            with self.subTest(v=v):
                self.refused('mill_modulus', self.TEXT.format(v), 'example_setup_check', 'setup',
                             mill_modulus=v)
                self.refused('mill_modulus', self.TEXT.format(v), 'foil_mill', 'causes', mill_modulus=v)
        self.assertIsNone(check('example_setup_check', 'setup', mill_modulus=1e-6))

    def test_the_limit_is_the_engine_s(self):
        stand = dict(work_roll_mass_kg=1.0, backup_roll_mass_kg=1.0,
                     work_backup_contact_stiffness_n_m=1.0, work_backup_damping_n_s_m=0.0,
                     housing_damping_n_s_m=0.0)
        q = bpl.QUESTION_BY_ID['mill_modulus']
        chatter.StandModel(housing_stiffness_n_m=q.lo_si, **stand).validate()
        with self.assertRaises(ValueError):
            chatter.StandModel(housing_stiffness_n_m=0.0, **stand).validate()


LOWEST = {'roll_contact_stiffness': 100, 'wr_mass': 5, 'bur_mass': 20}      # ``plausible``


class OtherStandValuesTest(TimedTest):
    """The stand model refuses a mass or a stiffness of 0 as it refuses a mill modulus of 0: the
    check says so under the question instead of letting the run fail."""
    TEXTS = {'roll_contact_stiffness': 'Work-roll to backup-roll contact stiffness: {:g} '
                                       'kN/mm is too low. Enter more than 0 kN/mm.',
             'wr_mass': 'Work-roll assembly mass: {:g} kg is too low. Enter more than 0 kg.',
             'bur_mass': 'Backup-roll assembly mass: {:g} kg is too low. Enter more than 0 kg.'}

    def test_zero_and_negative_are_refused(self):
        for qid, text in self.TEXTS.items():
            for v in (0.0, -1.0):
                with self.subTest(qid=qid, v=v):
                    self.refused(qid, text.format(v), 'example_setup_check', 'setup', **{qid: v})
                    self.refused(qid, text.format(v), 'foil_mill', 'causes', **{qid: v})
            # above zero, up to the bound of a slip of the unit (council review, finding 11)
            self.assertIsNone(check('example_setup_check', 'setup', **{qid: LOWEST[qid]}))

    def test_the_limits_are_the_engine_s(self):
        good = dict(work_roll_mass_kg=1.0, backup_roll_mass_kg=1.0,
                    work_backup_contact_stiffness_n_m=1.0, housing_stiffness_n_m=1.0,
                    damping_ratio=0.03)
        chatter.StandModel.from_modal_damping(**good)
        for key in ('work_roll_mass_kg', 'backup_roll_mass_kg',
                    'work_backup_contact_stiffness_n_m'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                chatter.StandModel.from_modal_damping(**dict(good, **{key: 0.0}))


class EveryStartingPointTest(unittest.TestCase):
    def test_both_ways_in_pass_the_check(self):
        self.assertEqual(len(PRESETS), 13)
        for pid in PRESETS:
            for way in ('causes', 'setup'):
                with self.subTest(pid=pid, way=way):
                    self.assertIsNone(check(pid, way))
                    case = bpl.case_from_answers(answers(pid, way), PRESETS[pid])
                    self.assertIsNone(bpl.spray_bounds_problem(case))
                    self.assertIsNone(bpl.spray_bounds_problem(PRESETS[pid]['case']))


if __name__ == '__main__':
    unittest.main()
